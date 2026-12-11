"""ElmerGrid's conversion (geometry.md § 8): the block of Elmer's plan that makes Elmer's mesh from
Gmsh's, and writes its report, inside Elmer's environment:

    python convert.py MESH HANDED RANKS OUT REPORT

MESH is the mesh stage's mesh, Gmsh's MSH 2.2 text format; HANDED a `handed` document, the groups
the conversion hands Elmer, by the dimensions its converter's `hands` declares; RANKS a `ranks` document, the solve's rank count.
It writes MESH with those groups alone, `elmer.msh`, beside OUT, runs `ElmerGrid 14 2 elmer.msh -out
OUT`, and, where the solve runs on more than one rank, cuts OUT in place, `ElmerGrid 2 2 OUT -metis
RANKS`, which keeps `mesh.names` (measured 2026-11-28). Then femkit's report step reads each handed
group's number from OUT's `mesh.names` — Gmsh's physical tag, as ElmerGrid keeps it — counts its
elements in OUT's `mesh.elements` (a body) or `mesh.boundary` (a face), and writes REPORT, a
`report` document (geometry.md § 8). Its check holds every handed group to be in the report
(`stages/check_report.py`).

Why only bodies and faces (measured 2026-11-25, ElmerGrid of Elmer 26.2): ElmerGrid drops a point
group's name, and in 3-D an edge or a point group makes it read the mesh as 2-D and drop every body's
and face's name. OUT is named without a dot, since ElmerGrid cuts an output name at its first dot.

A program run in the meshing job with `documents.py`, `process.py`, `report.py` and the message
renderer, `sentence.py`, beside it (framework.md § 1): it imports the standard library, what the
`elmer` environment holds — meshio and NumPy — `documents`, `process`, through which it starts
ElmerGrid, `report`, the one writer of a report, and `sentence`, by which it says its stop. It exits 0 when it wrote the report;
1, its last line the reason, when ElmerGrid failed or wrote no `mesh.names`; 2 for a malformed call.
A handed group whose name ElmerGrid did not keep is left out of the report, and the conversion's
check names it (`check_report.py`, geometry.md § 8).
"""

import os
import re
import sys

import meshio
import numpy

import documents
import process
import report as reports
from sentence import command_words, say

#: The two parts of ElmerGrid's `mesh.names`, by the comment line that opens each.
PARTS = {"names for bodies": "bodies", "names for boundaries": "boundaries"}
#: Where a group's number and its elements lie in Elmer's mesh, by where its input puts the group
#: (`documents.placed`): its part of `mesh.names`, and the file that lists its elements.
HELD = {"body": ("bodies", "mesh.elements"), "boundary": ("boundaries", "mesh.boundary")}
NAME = re.compile(r"^\$\s*(.+?)\s*=\s*(\d+)\s*$")
#: The mesh ElmerGrid is given, beside OUT: MESH with the handed groups alone.
HANDED = "elmer.msh"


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


def report(out: str, groups: dict, dimension: int) -> dict:
    """Each handed group's regions and elements in Elmer's mesh (geometry.md § 8), as a report
    holds them."""
    found = names(os.path.join(out, "mesh.names"))
    tally: dict[tuple, int] = {}
    for _, name in HELD.values():
        with open(os.path.join(out, name), encoding="utf-8") as f:
            for line in f:
                key = (name, int(line.split()[1]))
                tally[key] = tally.get(key, 0) + 1
    out_groups = {}
    for group, d in groups.items():
        part, file = HELD[documents.placed(d, dimension)]
        number = found[part].get(group)
        if number is not None:
            out_groups[group] = {"regions": [number], "elements": tally.get((file, number), 0)}
    return out_groups


def main(argv: list[str]) -> int:
    if len(argv) != 5:
        return documents.stop(say("usage: {usage}", usage="python convert.py MESH HANDED RANKS OUT REPORT"), 2)
    mesh, handed_file, ranks_file, out, report_file = argv
    if "." in os.path.basename(out):
        return documents.stop(say("{file}: ElmerGrid cuts an output name at its first dot; name it without one",
                                  file=out), 2)
    try:
        doc = documents.read(handed_file, "handed")
        ranks = documents.read(ranks_file, "ranks")["ranks"]
    except documents.Malformed as exc:
        return documents.stop(exc.sentence, 2)
    groups, dimension = doc["groups"], doc["dimension"]
    given = os.path.join(os.path.dirname(os.path.abspath(out)), HANDED)
    handed(mesh, groups, given)
    # No time limit of its own: the run's wall time bounds it, and `job cancel` stops it.
    for command in (["ElmerGrid", "14", "2", given, "-out", out],
                    *([["ElmerGrid", "2", "2", out, "-metis", str(ranks)]] if ranks > 1 else [])):
        result = process.run(command)
        print(result.stdout, result.stderr, sep="", end="", flush=True)   # into the run's log
        if not result.ok:
            return documents.stop(say("{command} exited with {status}", command=command_words(command[:3]),
                                      status=result.returncode))
    return reported(out, groups, dimension, report_file)


def reported(out: str, groups: dict, dimension: int, report_file: str) -> int:
    """The report of Elmer's mesh in the folder ``out`` written to ``report_file``, and the status
    the conversion exits with: 0; or 1, its last line the reason, where ElmerGrid wrote no
    `mesh.names`. A handed group ElmerGrid kept no name of is left out of the report, and the
    conversion's check, the one check of a report (`report.held`), names it."""
    if not os.path.isfile(os.path.join(out, "mesh.names")):
        return documents.stop(say("ElmerGrid wrote no {file}", file=os.path.join(out, "mesh.names")))
    reports.write(report_file, report(out, groups, dimension))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
