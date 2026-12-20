"""NGSolve's reading of a component's own mesh (geometry.md § 8): the conversion `readgmsh`, the
block of NGSolve's route that writes the report of the mesh the component's script wrote, inside
NGSolve's environment:

    python convert.py MESH HANDED REPORT

MESH is the pass-through's mesh, Gmsh's MSH 2.2 text format; HANDED a `handed` document, the groups
the conversion hands NGSolve, of every level its converter `keeps`. The program reads MESH by
Netgen's own reader of Gmsh's mesh, `ReadGmsh`, as NGSolve's solve reads it when it runs, and writes
REPORT, a `report` document: each handed group NGSolve holds, with its region, its own name, and
its elements there, by NGSolve's one count (`netgen_regions.tally`). It writes no mesh of its own:
`ReadGmsh` keeps every group's name, and a mesh it read saved as Netgen's `.vol` crashed the process
(measured 2026-11-28). Its converter gives MESH on through its run, and the solve takes that very
file (workflow.md § 2.3). Its check holds the report to the handed groups, and refuses two of them
sharing a piece, which `ReadGmsh` names after one of them alone (`stages/check_report.py`,
geometry.md § 7.1).

`ReadGmsh` prints its own reminder into the run's log, `WARNING: Physical groups detected - Be
sure to define them for every geometrical entity.`, of every mesh with named groups (measured
2026-12-17).

A program run in a case's job, in its conversion stage, with `documents.py`, `netgen_regions.py`,
`mesh_report.py` and the message renderer, `sentence.py`, travelling with it (framework.md § 1): it imports the
standard library, Netgen's and NGSolve's Python modules, and those. It exits 0 when it wrote the
report; 1, its last line the reason, when MESH is not there or NGSolve does not read it; 2 for a
malformed call or document. A handed group NGSolve holds no region of is left out of the report,
and the conversion's check names it (`check_report.py`, geometry.md § 8).
"""

import os
import sys

import ngsolve
from netgen.read_gmsh import ReadGmsh

from femkit.core.sentence import Sentence, say
from femkit.programs import documents, mesh_report, netgen_regions

USAGE = "python convert.py MESH HANDED REPORT"


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        return documents.stop(say("usage: {usage}", usage=USAGE), 2)
    mesh, handed_file, report_file = argv
    try:
        handed = documents.read(handed_file, documents.HANDED)
    except documents.Malformed as exc:
        return documents.stop(exc.sentence, 2)
    if not os.path.isfile(mesh):
        return documents.stop(say("there is no mesh at {file}", file=mesh))
    try:
        read = ngsolve.Mesh(ReadGmsh(mesh))
    except Exception as exc:
        return documents.stop(say("NGSolve does not read {file}: {why}", file=os.path.basename(mesh),
                                  why=Sentence.plain(str(exc))))
    found = netgen_regions.tally(read, handed["dimension"], handed["groups"])
    mesh_report.write(report_file, {name: {"regions": regions, "elements": elements}
                                for name, (regions, elements) in found.items()})
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
