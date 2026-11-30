"""ElmerGrid's conversion (geometry.md § 8): the block of Elmer's plan that makes Elmer's mesh from
Gmsh's, and writes its report, inside Elmer's environment:

    python convert.py MESH HANDED RANKS OUT REPORT

MESH is the mesh stage's mesh, Gmsh's MSH 2.2 text format; HANDED a `handed` document, the groups
the conversion hands Elmer — its bodies and faces; RANKS a `ranks` document, the solve's rank count.
It writes MESH with those groups alone, `elmer.msh`, beside OUT, runs `ElmerGrid 14 2 elmer.msh -out
OUT`, and, where the solve runs on more than one rank, cuts OUT in place, `ElmerGrid 2 2 OUT -metis
RANKS`, which keeps `mesh.names` (measured 2026-11-28). Then femkit's report step reads each handed
group's number from OUT's `mesh.names` — Gmsh's physical tag, as ElmerGrid keeps it — counts its
elements in OUT's `mesh.elements` (a body) or `mesh.boundary` (a face) and measures them by their
corner nodes in `mesh.nodes`, and writes REPORT, a `report` document. Its check holds the report to
the region map (`stages/check_report.py`).

Why only bodies and faces (measured 2026-11-25, ElmerGrid of Elmer 26.2): ElmerGrid drops a point
group's name, and in 3-D an edge or a point group makes it read the mesh as 2-D and drop every body's
and face's name. OUT is named without a dot, since ElmerGrid cuts an output name at its first dot.
A second-order element is measured by its corner nodes, straight: a curved boundary's measure in
the report is its chords' (not built: the measure along the curve).

A program run in the meshing job with `documents.py` and `process.py` beside it (framework.md
§ 1): it imports the standard library, what the `elmer` environment holds — meshio and NumPy —
`documents`, and `process`, through which it starts ElmerGrid. It exits 0 when every handed group
is in `mesh.names`; otherwise 1, its last line the reason. A malformed call exits 2.
"""

import math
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
#: Each Elmer element type by the number of its corner nodes (Elmer's type code: family × 100 + nodes).
CORNERS = {1: 1, 2: 2, 3: 3, 4: 4, 5: 4, 7: 5, 8: 8}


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


def _measure(points: list[tuple[float, float, float]]) -> float:
    """An element's measure by its corner nodes: a segment's length, a polygon's area, a
    tetrahedron's volume."""
    p = numpy.array(points)
    if len(p) == 2:
        return float(numpy.linalg.norm(p[1] - p[0]))
    if len(p) in (3, 4) and numpy.linalg.matrix_rank(p - p[0]) <= 2:
        total = 0.0
        for k in range(1, len(p) - 1):
            total += 0.5 * float(numpy.linalg.norm(numpy.cross(p[k] - p[0], p[k + 1] - p[0])))
        return total
    if len(p) == 4:
        return abs(float(numpy.dot(p[1] - p[0], numpy.cross(p[2] - p[0], p[3] - p[0])))) / 6.0
    return math.nan


def report(out: str, groups: dict, dimension: int) -> dict:
    """Each handed group's regions, elements and measure in Elmer's mesh (geometry.md § 8)."""
    found = names(os.path.join(out, "mesh.names"))
    nodes = {}
    with open(os.path.join(out, "mesh.nodes"), encoding="utf-8") as f:
        for line in f:
            w = line.split()
            nodes[int(w[0])] = (float(w[2]), float(w[3]), float(w[4]))
    tally: dict[int, list] = {}
    for name, first in (("mesh.elements", 3), ("mesh.boundary", 5)):
        with open(os.path.join(out, name), encoding="utf-8") as f:
            for line in f:
                w = [int(v) for v in line.split()]
                tag, code = w[1], w[first - 1]
                corners = w[first:first + CORNERS.get(code // 100, code % 100)]
                held = tally.setdefault((name, tag), [0, 0.0])
                held[0] += 1
                held[1] += _measure([nodes[n] for n in corners])
    out_groups = {}
    for group, d in groups.items():
        part, file = ("bodies", "mesh.elements") if d == dimension else ("boundaries", "mesh.boundary")
        number = found[part].get(group)
        if number is None:
            continue
        elements, measure = tally.get((file, number), [0, 0.0])
        out_groups[group] = {"dimension": d, "regions": [number], "elements": elements, "measure": measure}
    return documents.make("report", dimension=dimension, groups=out_groups)


def main(argv: list[str]) -> int:
    if len(argv) != 5:
        return stop("usage: python convert.py MESH HANDED RANKS OUT REPORT", 2)
    mesh, handed_file, ranks_file, out, report_file = argv
    if "." in os.path.basename(out):
        return stop(f"{out}: ElmerGrid cuts an output name at its first dot; name it without one", 2)
    try:
        doc = documents.read(handed_file, "handed")
        ranks = documents.read(ranks_file, "ranks")["ranks"]
    except documents.Malformed as exc:
        return stop(str(exc), 2)
    groups, dimension = doc["groups"], doc["dimension"]
    given = os.path.join(os.path.dirname(os.path.abspath(out)), HANDED)
    handed(mesh, groups, given)
    # No time limit of its own: the run's wall time bounds it, and `job cancel` stops it.
    for command in (["ElmerGrid", "14", "2", given, "-out", out],
                    *([["ElmerGrid", "2", "2", out, "-metis", str(ranks)]] if ranks > 1 else [])):
        result = process.run(command)
        print(result.stdout, result.stderr, sep="", end="", flush=True)   # into the run's log
        if not result.ok:
            return stop(f"{' '.join(command[:3])} exited with {result.returncode}")
    if not os.path.isfile(os.path.join(out, "mesh.names")):
        return stop(f"ElmerGrid wrote no {os.path.join(out, 'mesh.names')}")
    written = report(out, groups, dimension)
    lost = sorted(set(groups) - set(written["groups"]))
    if lost:
        return stop(f"ElmerGrid did not keep the name of {', '.join(f'`{n}`' for n in lost)} in "
                    f"{os.path.join(out, 'mesh.names')}")
    documents.write(report_file, "report", written)
    return 0


def stop(reason: str, status: int = 1) -> int:
    """The reason, as the last line of the program's output."""
    sys.stdout.flush()
    print(reason, file=sys.stderr, flush=True)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
