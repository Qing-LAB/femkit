"""A converter's check (mesh.md §§ 2, 3; geometry.md § 5.1; workflow.md § 2.1), run after its conversion in the
environment that provides it:

    python check_report.py HANDED REPORT GROUPS CHECKED OUTPUTS [MESH]

HANDED is the `handed` document: the groups the conversion hands, the levels at which its converter
keeps a piece two of them share, `keeps_shared`, and the converter; REPORT the report its program
wrote, a `report` document; GROUPS the built geometry's `groups` document, from the run the mesh it
converted was made from; MESH the engine's mesh it wrote, a file or a folder, given where it writes
one. It holds the report to the handed groups by the one rule of a mesh's groups (`mesh_report.held`).
With them, it holds its converter's `keeps_shared`: where two groups it hands share a piece, by the
one reading of it (`mesh_report.sharing`), at a level `keeps_shared` leaves out, it fails,
`shared-not-kept`, naming both groups, the piece as a message calls it by its level
(`documents.called`), and the converter — whatever the order the
script named them in, and whether or not a study uses them, since the engine would hold them wrong
(geometry.md § 5.1, item 3). A group the one rule fails too is named once, by this. It names no
engine of its own: every converter's check is this one.

It writes its two records (`documents.judged`): passed, each of MESH's files — a folder's file by
file, by its path from the run — and REPORT recorded; failed, with its code and its sentence: two
groups sharing a piece it does not keep, `shared-not-kept`; each group that does not hold, `not-held`;
a MESH or REPORT not there, `not-written`; a command that did not exit 0, `command-exited`
(`FEMKIT_COMMAND_STATUS`, jobs.md § 4, block 12). It exits 0 when it passed, otherwise 1, its last
line the reason; a document not of its shape fails it, `malformed`, exit 2; a call of other
arguments exits 2, writing nothing.

A program run in the stage's job with `documents.py`, `mesh_report.py` and the message renderer,
`sentence.py`, travelling with it (framework.md § 1): the standard library and those alone.
"""

import argparse
import os
import sys

from femkit.core.sentence import say
from femkit.programs import documents, mesh_report

#: The code of two groups a converter hands sharing a piece at a level it does not keep a shared
#: piece at (geometry.md § 5.1, item 3).
SHARED_NOT_KEPT = "shared-not-kept"


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="check_report.py", description="a converter's check (mesh.md § 3)")
    for name in ("handed", "report", "groups", "checked", "outputs"):
        p.add_argument(name)
    p.add_argument("mesh", nargs="?")
    args = p.parse_args(argv)
    status = documents.command_status()
    if status:
        reason = (documents.COMMAND_EXITED, say("the conversion exited {status}", status=status))
        documents.judged(args.checked, args.outputs, reason, [])
        return documents.stop(reason[1])
    try:
        handed = documents.read(args.handed, documents.HANDED)
        report = documents.read(args.report, documents.REPORT)
        built = documents.read(args.groups, documents.GROUPS)
    except documents.Malformed as exc:
        documents.judged(args.checked, args.outputs, (documents.MALFORMED, exc.sentence), [])
        return documents.stop(exc.sentence, 2)
    frame, kept = handed["dimension"], set(handed["keeps_shared"])
    problems, named = [], set()
    for (first, second), shared in mesh_report.sharing(built, handed["groups"]).items():
        lost = sorted({d for d, _ in shared if documents.placed(d, frame) not in kept}, reverse=True)
        if lost:
            problems.append((SHARED_NOT_KEPT, say(
                "{first} and {second} share {piece}, which {tool} does not keep in both: the engine would hold "
                "one of them wrong there", first=first, second=second, piece=documents.called(lost[0], frame),
                tool=handed["tool"])))
            named |= {first, second}
    found = mesh_report.held(report, handed["groups"], "the engine's mesh")
    problems += [(documents.NOT_HELD, found[name]) for name in sorted(found) if name not in named]
    mesh = [args.mesh] if args.mesh is not None else []
    problems += [(documents.NOT_WRITTEN, say("the conversion wrote no {file}", file=os.path.basename(m)))
                 for m in mesh if not documents.files_of(m)]
    reason = documents.reason_of(problems)
    documents.judged(args.checked, args.outputs, reason, [*mesh, args.report])
    return 0 if reason is None else documents.stop(reason[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
