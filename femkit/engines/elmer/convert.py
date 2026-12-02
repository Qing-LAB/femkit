"""ElmerGrid's conversion (geometry.md § 8): the block of Elmer's plan that makes Elmer's mesh from
Gmsh's, and writes its report, inside Elmer's environment:

    python convert.py MESH HANDED RANKS OUT REPORT

MESH is the mesh stage's mesh, Gmsh's MSH 2.2 text format; HANDED a `handed` document, the groups
the conversion hands Elmer — its bodies and faces; RANKS a `ranks` document, the solve's rank count.
It writes MESH with those groups alone, `elmer.msh`, beside OUT, runs `ElmerGrid 14 2 elmer.msh -out
OUT`, and, where the solve runs on more than one rank, cuts OUT in place, `ElmerGrid 2 2 OUT -metis
RANKS`, which keeps `mesh.names` (measured 2026-11-28). Then femkit's report step reads each handed
group's number from OUT's `mesh.names` — Gmsh's physical tag, as ElmerGrid keeps it — counts its
elements in OUT's `mesh.elements` (a body) or `mesh.boundary` (a face), measures each over its own
shape through all its nodes in `mesh.nodes` (`measure`; geometry.md §§ 5, 8), and writes REPORT, a
`report` document. Its check holds the report to the region map (`stages/check_report.py`).

Why only bodies and faces (measured 2026-11-25, ElmerGrid of Elmer 26.2): ElmerGrid drops a point
group's name, and in 3-D an edge or a point group makes it read the mesh as 2-D and drop every body's
and face's name. OUT is named without a dot, since ElmerGrid cuts an output name at its first dot.

A program run in the meshing job with `documents.py` and `process.py` beside it (framework.md
§ 1): it imports the standard library, what the `elmer` environment holds — meshio and NumPy —
`documents`, and `process`, through which it starts ElmerGrid. It exits 0 when every handed group
is in `mesh.names`; otherwise 1, its last line the reason. A group holding an element of a type the
report does not measure has its measure not measured, null in the report and said so in the run's
log, and the conversion goes on. A malformed call exits 2.
"""

import os
import re
import sys

import meshio
import numpy

import documents
import process

#: The two parts of ElmerGrid's `mesh.names`, by the comment line that opens each.
PARTS = {"names for bodies": "bodies", "names for boundaries": "boundaries"}
NAME = re.compile(r"^\$\s*(.+?)\s*=\s*(\d+)\s*$")
#: The mesh ElmerGrid is given, beside OUT: MESH with the handed groups alone.
HANDED = "elmer.msh"
#: Each Elmer element type the report measures, by its type code — its family × 100 + its nodes —
#: with its reference shape and each node's place there, in Elmer's order (Elmer's element
#: definitions): the corners, then, for a second-order one, the middle of each edge — 510's edges
#: 1-2, 2-3, 3-1, 1-4, 2-4, 3-4. Kept by ElmerGrid, measured (geometry.md § 8): every first-order
#: shape, and 203, 306 and 510; a group holding any other type has its measure not measured.
SQUARE = ((0, 0), (1, 0), (1, 1), (0, 1))
TYPES = {
    202: ("line", ((0,), (1,))),
    203: ("line", ((0,), (1,), (0.5,))),
    303: ("triangle", ((0, 0), (1, 0), (0, 1))),
    306: ("triangle", ((0, 0), (1, 0), (0, 1), (0.5, 0), (0.5, 0.5), (0, 0.5))),
    404: ("square", SQUARE),
    504: ("tetrahedron", ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))),
    510: ("tetrahedron", ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (0.5, 0, 0), (0.5, 0.5, 0), (0, 0.5, 0),
                          (0, 0, 0.5), (0.5, 0, 0.5), (0, 0.5, 0.5))),
    605: ("pyramid", (*((x, y, 0) for x, y in SQUARE), (0, 0, 1))),
    706: ("wedge", ((0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (0, 1, 1))),
    808: ("cube", (*((x, y, 0) for x, y in SQUARE), *((x, y, 1) for x, y in SQUARE))),
}
#: Gauss-Legendre points along each direction of the unit cube a reference shape is reached from,
#: by the shape's dimension: a volume's Jacobian is a polynomial these integrate exactly; a length's
#: and an area's in space, a root, to 1e-12 relative for a quarter circle in one second-order edge.
GAUSS = {1: 12, 2: 10, 3: 6}


def handed(mesh: str, groups: dict, path: str) -> None:
    """MESH with only the elements of ``groups``, written whole to ``path`` as MSH 2.2 text."""
    msh = meshio.read(mesh, file_format="gmsh")
    tags = {(int(dim), int(tag)) for name, (tag, dim) in msh.field_data.items() if name in groups}
    cells, data = [], {key: [] for key in msh.cell_data}
    for i, block in enumerate(msh.cells):
        keep = numpy.isin(msh.cell_data["gmsh:physical"][i], [t for d, t in tags if d == block.dim])
        if keep.any():
            cells.append(meshio.CellBlock(block.type, block.data[keep]))
            for key, values in data.items():
                values.append(msh.cell_data[key][i][keep])
    part = f"{path}.part"
    meshio.write(part, meshio.Mesh(msh.points, cells, cell_data=data,
                                   field_data={n: v for n, v in msh.field_data.items() if n in groups}),
                 file_format="gmsh22", binary=False)
    os.replace(part, path)


def names(names_file: str) -> dict[str, dict[str, int]]:
    """Each name ElmerGrid wrote, with its number, in each part of `mesh.names`."""
    found: dict[str, dict[str, int]] = {part: {} for part in PARTS.values()}
    part = None
    with open(names_file, encoding="utf-8") as f:
        for line in f:
            if line.startswith("!"):
                part = next((p for opening, p in PARTS.items() if opening in line), None)
            elif part and (match := NAME.match(line.strip())):
                found[part][match.group(1)] = int(match.group(2))
    return found


def _monomials(shape: str, nodes: int, x):
    """The polynomials a Lagrange element of ``shape`` with ``nodes`` nodes spans, at the reference
    points ``x`` (q × d): each, and its gradient (q × m, q × m × d) — the pyramid's base alone, which
    its map lifts to its apex (`_reference`)."""
    one, zero = numpy.ones(len(x)), numpy.zeros(len(x))
    c = [x[:, i] for i in range(x.shape[1])]
    if shape in ("line",):
        powers = [(k,) for k in range(nodes)]
    elif shape in ("triangle", "tetrahedron"):
        d = x.shape[1]
        degree = 1 if nodes == d + 1 else 2
        powers = [p for p in numpy.ndindex(*(degree + 1,) * d) if sum(p) <= degree]
    elif shape == "wedge":
        powers = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (0, 1, 1)]
    else:                                   # square, cube, the pyramid's base: each coordinate to 0 or 1
        powers = list(numpy.ndindex(*(2,) * x.shape[1]))
    value = numpy.stack([numpy.prod([c[i] ** p[i] for i in range(len(p))], axis=0) * one for p in powers], axis=1)
    grad = numpy.stack([numpy.stack([(p[j] * c[j] ** max(p[j] - 1, 0) if p[j] else zero)
                                     * numpy.prod([c[i] ** p[i] for i in range(len(p)) if i != j], axis=0)
                                     for j in range(len(p))], axis=1) for p in powers], axis=1)
    return value, grad


def _shape(shape: str, nodes, x):
    """The Lagrange shape functions of an element whose nodes lie at ``nodes`` on its reference
    shape, and their gradients, at the reference points ``x``."""
    places = numpy.array(nodes, dtype=float)
    basis = numpy.linalg.inv(_monomials(shape, len(places), places)[0])
    value, grad = _monomials(shape, len(places), x)
    return value @ basis, numpy.einsum("qmd,mn->qnd", grad, basis)


def _reference(shape: str):
    """Points and weights covering ``shape``'s reference element, from Gauss-Legendre points on the
    unit cube of its dimension, collapsed onto a triangle, a tetrahedron or a wedge's base (the
    weight carrying the collapse); the pyramid's are the cube's, its map lifting its base."""
    d = {"line": 1, "triangle": 2, "square": 2}.get(shape, 3)
    g, w = numpy.polynomial.legendre.leggauss(GAUSS[d])
    g, w = (g + 1) / 2, w / 2
    u = numpy.array(list(numpy.ndindex(*(GAUSS[d],) * d)))
    x, weight = g[u], numpy.prod(w[u], axis=1)
    if shape in ("triangle", "wedge"):
        x = numpy.column_stack([x[:, 0], x[:, 1] * (1 - x[:, 0]), *([x[:, 2]] if d == 3 else [])])
        weight = weight * (1 - g[u[:, 0]])
    elif shape == "tetrahedron":
        a, b, c = x[:, 0], x[:, 1], x[:, 2]
        x = numpy.column_stack([a, b * (1 - a), c * (1 - a) * (1 - b)])
        weight = weight * (1 - a) ** 2 * (1 - b)
    return x, weight


_REFERENCE: dict[int, tuple] = {}


def measure(code: int, points) -> float | None:
    """An element's measure over its own shape (geometry.md § 5): the map from its reference shape
    through all its nodes, its Jacobian's measure — a length, an area, a volume, in a space of any
    dimension at or above its own — integrated at Gauss points; a second-order element along its
    curve. None for a type the report does not measure (`TYPES`)."""
    if code not in TYPES:
        return None
    shape, nodes = TYPES[code]
    p = numpy.array(points, dtype=float)
    if code not in _REFERENCE:              # each type's points, weights and shape functions, once
        x, weight = _reference(shape)
        places = [place[:2] for place in nodes[:4]] if shape == "pyramid" else nodes
        _REFERENCE[code] = (x, weight, *_shape("square" if shape == "pyramid" else shape, places,
                                               x[:, :2] if shape == "pyramid" else x))
    x, weight, n, dn = _REFERENCE[code]
    if shape == "pyramid":                  # the base's bilinear map, lifted straight to the apex
        base, apex, h = n @ p[:4], p[4], x[:, 2:3]
        jac = numpy.stack([(1 - h) * numpy.einsum("qn,nk->qk", dn[:, :, 0], p[:4]),
                           (1 - h) * numpy.einsum("qn,nk->qk", dn[:, :, 1], p[:4]), apex - base], axis=2)
    else:
        jac = numpy.einsum("qnd,nk->qkd", dn, p)
    gram = numpy.einsum("qkd,qke->qde", jac, jac)
    return float(numpy.sum(weight * numpy.sqrt(numpy.abs(numpy.linalg.det(gram)))))


def report(out: str, groups: dict, dimension: int) -> tuple[dict, dict[str, list[int]]]:
    """Each handed group's regions, elements and measure in Elmer's mesh (geometry.md § 8) — not
    measured, null, for a group holding an element of a type the report does not measure; and each
    such group, with those types."""
    found = names(os.path.join(out, "mesh.names"))
    nodes = {}
    with open(os.path.join(out, "mesh.nodes"), encoding="utf-8") as f:
        for line in f:
            w = line.split()
            nodes[int(w[0])] = (float(w[2]), float(w[3]), float(w[4]))
    tally: dict[tuple, list] = {}
    for name, first in (("mesh.elements", 3), ("mesh.boundary", 5)):
        with open(os.path.join(out, name), encoding="utf-8") as f:
            for line in f:
                w = [int(v) for v in line.split()]
                tag, code = w[1], w[first - 1]
                held = tally.setdefault((name, tag), [0, 0.0, set()])
                held[0] += 1
                found_measure = measure(code, [nodes[n] for n in w[first:first + code % 100]])
                if found_measure is None:
                    held[2].add(code)
                else:
                    held[1] += found_measure
    out_groups, unmeasured = {}, {}
    for group, d in groups.items():
        part, file = ("bodies", "mesh.elements") if d == dimension else ("boundaries", "mesh.boundary")
        number = found[part].get(group)
        if number is None:
            continue
        elements, held, codes = tally.get((file, number), [0, 0.0, set()])
        out_groups[group] = {"dimension": d, "regions": [number], "elements": elements,
                             "measure": None if codes else held}
        if codes:
            unmeasured[group] = sorted(codes)
    return documents.make("report", dimension=dimension, groups=out_groups), unmeasured


def main(argv: list[str]) -> int:
    if len(argv) != 5:
        return documents.stop("usage: python convert.py MESH HANDED RANKS OUT REPORT", 2)
    mesh, handed_file, ranks_file, out, report_file = argv
    if "." in os.path.basename(out):
        return documents.stop(f"{out}: ElmerGrid cuts an output name at its first dot; name it without one", 2)
    try:
        doc = documents.read(handed_file, "handed")
        ranks = documents.read(ranks_file, "ranks")["ranks"]
    except documents.Malformed as exc:
        return documents.stop(str(exc), 2)
    groups, dimension = doc["groups"], doc["dimension"]
    given = os.path.join(os.path.dirname(os.path.abspath(out)), HANDED)
    handed(mesh, groups, given)
    # No time limit of its own: the run's wall time bounds it, and `job cancel` stops it.
    for command in (["ElmerGrid", "14", "2", given, "-out", out],
                    *([["ElmerGrid", "2", "2", out, "-metis", str(ranks)]] if ranks > 1 else [])):
        result = process.run(command)
        print(result.stdout, result.stderr, sep="", end="", flush=True)   # into the run's log
        if not result.ok:
            return documents.stop(f"{' '.join(command[:3])} exited with {result.returncode}")
    return reported(out, groups, dimension, report_file)


def reported(out: str, groups: dict, dimension: int, report_file: str) -> int:
    """The report of Elmer's mesh in the folder ``out`` written to ``report_file``, and the status
    the conversion exits with: 0, a group holding an element of a type the report does not measure
    said not measured in the run's log, never a stop; 1, its last line the reason, where ElmerGrid
    wrote no `mesh.names` or did not keep a handed group's name there."""
    if not os.path.isfile(os.path.join(out, "mesh.names")):
        return documents.stop(f"ElmerGrid wrote no {os.path.join(out, 'mesh.names')}")
    written, unmeasured = report(out, groups, dimension)
    lost = sorted(set(groups) - set(written["groups"]))
    if lost:
        return documents.stop(f"ElmerGrid did not keep the name of {', '.join(f'`{n}`' for n in lost)} in "
                              f"{os.path.join(out, 'mesh.names')}")
    for group, codes in unmeasured.items():   # into the run's log: said, and the conversion goes on
        print(f"`{group}`: its measure is not measured — it holds Elmer's element type "
              f"{', '.join(map(str, codes))}, which the report does not measure", flush=True)
    documents.write(report_file, "report", written)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
