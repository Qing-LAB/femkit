"""A converter's check (geometry.md §§ 5, 8; workflow.md § 2.1), run after its conversion in the
environment that provides it:

    python check_report.py HANDED REPORT CHECKED OUTPUTS MESH

HANDED is the `handed` document, the groups the conversion hands; REPORT the report its program
wrote, a `report` document; MESH the engine's mesh it wrote, a file or a folder. It holds the
report to the handed groups by the one rule of a mesh's groups (`report.held`), and
writes its two records (`documents.judged`): passed, each of MESH's files — a folder's file by file,
by its path from the run — and REPORT recorded; failed, naming each group that does not hold, or a
MESH or REPORT not there, or a command that did not exit 0 (`FEMKIT_COMMAND_STATUS`, jobs.md § 4,
block 13). It exits 0 when it passed, otherwise 1, its last line the reason; a document not of its
shape fails it, exit 2.

A program run in the stage's job with `documents.py`, `report.py` and the message renderer,
`sentence.py`, beside it (framework.md § 1): the standard library and those alone.
"""

import os
import sys

import documents
import report as reports
from sentence import say

USAGE = say("usage: {usage}", usage="python check_report.py HANDED REPORT CHECKED OUTPUTS MESH")


def main(argv: list[str]) -> int:
    if len(argv) != 5:
        return documents.stop(USAGE, 2)
    handed_file, report_file, checked, outputs, mesh = argv
    status = documents.command_status()
    if status:
        reason = say("the conversion exited {status}", status=status)
        documents.judged(checked, outputs, reason, [])
        return documents.stop(reason)
    try:
        handed = documents.read(handed_file, documents.HANDED)
        report = documents.read(report_file, documents.REPORT)
    except documents.Malformed as exc:
        documents.judged(checked, outputs, exc.sentence, [])
        return documents.stop(exc.sentence, 2)
    problems = list(reports.held(report, handed["groups"], "the engine's mesh").values())
    files = documents.files_of(mesh)
    if not files:
        problems.append(say("the conversion wrote no {file}", file=os.path.basename(mesh)))
    reason = documents.reason_of(problems)
    documents.judged(checked, outputs, reason, [*files, report_file])
    return 0 if reason is None else documents.stop(reason)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
