"""The mesh stage's check (geometry.md § 5; workflow.md §§ 2.1, 2.3), one program for every mesher, run
after it in the environment that provides it:

    python check_mesh.py RECIPE REGIONS CHECKED OUTPUTS MESH [REPORT] [--log LOG] [--gave-up=START]…

A program run in the stage's job with `documents.py`, `mesh_report.py` and the message renderer,
`sentence.py`, travelling with it (framework.md § 1):
it imports the standard library and those alone, so it runs in every mesher's environment and opens
no mesh. The mesher listed its groups, in its own library, in the region map.

RECIPE is the `recipe` document the stage was handed, which names the promised groups; REGIONS
the mesher's region map, a `regions` document; MESH the mesh it maps; REPORT, given where the
mesher makes the engine's mesh, the report it wrote of it, a `report` document (geometry.md § 8).
The check holds the region map, and the report where given, to the promised groups by the one rule
of a mesh's groups (`mesh_report.held`), and writes its two records (`documents.judged`): its verdict,
CHECKED, a `checked` document, and, when it passed, OUTPUTS, an `outputs` document holding the
SHA-256 of REGIONS, of MESH and of REPORT where given (jobs.md § 2).

LOG, given where the mesher states the words its tool writes when it gave up meshing and still
returned (`gave_up`), is the run's log, which holds every program's output; each START, handed
after the check the mesher declares, is the start of one such line (workflow.md § 2.3). Where LOG
holds a line that starts so, the mesher gave up: the check fails with those lines, whole, as its
reason, `gave-up`, first among its reasons, and records no output. That holds whatever the mesher
exited, so a tool that gave up and then raised, or died, is read by its own words too (geometry.md
§ 8). femkit judges no mesh: it reads the tool's own report of what it did.

It refuses the mesh when a promised group is missing from the region map or the report, is there at
another dimension than its promised one, or holds no element, naming each such group once. It also
refuses a MESH or a REPORT that is not there. It does not judge the mesh's elements: the mesher does
that (geometry.md § 5).

It exits 0 when it passed, otherwise 1, its last line the reason, its code `gave-up`, `not-held`, or
`not-written` for a file not there (`documents.py`); a LOG that does not open fails it, `unreadable`,
before any other reason. A document not of its shape fails it, `malformed`, exit 2; where the
mesher also gave up, its words come first, and it exits 1. A call of other arguments exits 2,
writing nothing. What a recipe's value may be is `project check`'s (geometry.md § 6); this program checks
only the documents' shapes.
"""

import argparse
import os
import sys

from femkit.core.sentence import Sentence, say
from femkit.programs import documents, mesh_report

#: The code of a mesh whose tool wrote, in the run's log, that it gave up meshing (geometry.md § 8).
GAVE_UP = "gave-up"


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="check_mesh.py", description="the mesh stage's check (geometry.md § 5)")
    for name in ("recipe", "regions", "checked", "outputs", "mesh"):
        p.add_argument(name)
    p.add_argument("report", nargs="?")
    p.add_argument("--log")
    p.add_argument(documents.GAVE_UP_OPTION, action="append", default=[], dest="starts")
    args = p.parse_args(argv)
    report_file = [args.report] if args.report is not None else []
    stopped = gave_up(args.log, args.starts) if args.log is not None else []
    missing = [(documents.NOT_WRITTEN, say("the mesher wrote no {file}", file=os.path.basename(f)))
               for f in (args.mesh, *report_file) if not os.path.isfile(f)]
    try:
        recipe = documents.read(args.recipe, documents.RECIPE)
        regions = documents.read(args.regions, documents.REGIONS)
        report = [documents.read(f, documents.REPORT) for f in report_file if os.path.isfile(f)]
    except documents.Malformed as exc:
        reason = documents.reason_of([*stopped, (documents.MALFORMED, exc.sentence)])
        documents.judged(args.checked, args.outputs, reason, [])
        return documents.stop(reason[1], 2 if reason[0] == documents.MALFORMED else 1)
    promised = recipe["groups"]
    # One reason for each group, the region map's first: the report is of the same mesh.
    problems = {**{n: why for r in report for n, why in mesh_report.held(r, promised, "the engine's mesh").items()},
                **mesh_report.held(regions, promised, "the mesh")}
    reason = documents.reason_of([*stopped, *((documents.NOT_HELD, problems[n]) for n in sorted(problems)), *missing])
    documents.judged(args.checked, args.outputs, reason, [args.regions, args.mesh, *report_file])
    return 0 if reason is None else documents.stop(reason[1])


def gave_up(log: str, starts: list[str]) -> "list[tuple[str, Sentence]]":
    """The problem of a mesher that gave up, by the lines of the run's log ``log`` that start with one
    of ``starts``, each whole, in their order (workflow.md § 2.3): none where none does; `unreadable`
    where the log does not open. A line is read as far as it decodes: the log holds every program's
    output, in whatever bytes it wrote."""
    if not starts:
        return []
    try:
        with open(log, encoding="utf-8", errors="replace") as f:
            said = [line.rstrip("\r\n") for line in f if line.startswith(tuple(starts))]
    except OSError as exc:
        return [(documents.UNREADABLE, say("the run's log {file} does not open: {why}", file=os.path.basename(log),
                                           why=Sentence.plain(str(exc))))]
    return [(GAVE_UP, say("the mesher wrote that it gave up: {lines}", lines=said))] if said else []


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
