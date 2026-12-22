"""The mesh stage's check (mesh.md § 2; workflow.md § 2.1), one program for every mesher, run
after it in the environment that provides it:

    python check_mesh.py RECIPE REGIONS CHECKED OUTPUTS MESH [REPORT]

A program run in the stage's job with `documents.py`, `mesh_report.py` and the message renderer,
`sentence.py`, travelling with it (framework.md § 1):
it imports the standard library and those alone, so it runs in every mesher's environment and opens
no mesh. The mesher listed its groups, in its own library, in the region map.

RECIPE is the `recipe` document the stage was handed, which names the promised groups; REGIONS
the mesher's region map, a `regions` document; MESH the mesh it maps; REPORT, given where the
mesher makes the engine's mesh, the report it wrote of it, a `report` document (mesh.md § 3).
The check holds the region map, and the report where given, to the promised groups by the one rule
of a mesh's groups (`mesh_report.held`), and writes its two records (`documents.judged`): its verdict,
CHECKED, a `checked` document, and, when it passed, OUTPUTS, an `outputs` document holding the
SHA-256 of REGIONS, of MESH and of REPORT where given (jobs.md § 2).

It refuses the mesh when a promised group is missing from the region map or the report, is there at
another dimension than its promised one, or holds no element, naming each such group once. It also
refuses a MESH or a REPORT that is not there. It does not judge the mesh's elements: the mesher does
that (mesh.md § 2).

It exits 0 when it passed, otherwise 1, its last line the reason, its code `not-held`, or
`not-written` for a file not there (`documents.py`). A document not of its shape fails it,
`malformed`, exit 2. A call of other arguments exits 2, writing nothing. What a recipe's value may
be is `project check`'s (mesh.md § 1); this program checks only the documents' shapes.
"""

import argparse
import os
import sys

from femkit.core.sentence import say
from femkit.programs import documents, mesh_report


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="check_mesh.py", description="the mesh stage's check (mesh.md § 2)")
    for name in ("recipe", "regions", "checked", "outputs", "mesh"):
        p.add_argument(name)
    p.add_argument("report", nargs="?")
    args = p.parse_args(argv)
    report_file = [args.report] if args.report is not None else []
    missing = [(documents.NOT_WRITTEN, say("the mesher wrote no {file}", file=os.path.basename(f)))
               for f in (args.mesh, *report_file) if not os.path.isfile(f)]
    try:
        recipe = documents.read(args.recipe, documents.RECIPE)
        regions = documents.read(args.regions, documents.REGIONS)
        report = [documents.read(f, documents.REPORT) for f in report_file if os.path.isfile(f)]
    except documents.Malformed as exc:
        documents.judged(args.checked, args.outputs, (documents.MALFORMED, exc.sentence), [])
        return documents.stop(exc.sentence, 2)
    promised = recipe["groups"]
    # One reason for each group, the region map's first: the report is of the same mesh.
    problems = {**{n: why for r in report for n, why in mesh_report.held(r, promised, "the engine's mesh").items()},
                **mesh_report.held(regions, promised, "the mesh")}
    reason = documents.reason_of([*((documents.NOT_HELD, problems[n]) for n in sorted(problems)), *missing])
    documents.judged(args.checked, args.outputs, reason, [args.regions, args.mesh, *report_file])
    return 0 if reason is None else documents.stop(reason[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
