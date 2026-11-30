"""A converter's check (geometry.md §§ 5, 8; workflow.md § 2.1), run after its conversion in the
environment that provides it:

    python check_report.py RECIPE HANDED REGIONS REPORT CHECKED OUTPUTS MESH

RECIPE is the `recipe` document the stage was handed, for its tolerance; HANDED the `handed`
document, the groups the conversion hands; REGIONS the region map of the mesh it converts, shared;
REPORT the report its program wrote, a `report` document; MESH the engine's mesh it wrote, a file or
a folder. It holds the report to the region map by the one check of a report (`report.held`), and
writes its two records (`documents.judged`): passed, each of MESH's files — a folder's file by file,
by its path from the run — and REPORT recorded; failed, naming each group that does not hold, or a
MESH or REPORT not there, or a command that did not exit 0 (`FEMKIT_COMMAND_STATUS`, jobs.md § 4,
block 13). It exits 0 when it passed, otherwise 1, its last line the reason; a document not of its
shape fails it, exit 2.

A program run in the stage's job with `documents.py` and `report.py` beside it (framework.md § 1):
the standard library and those alone.
"""

import os
import sys

import documents
import report as reports

USAGE = "usage: python check_report.py RECIPE HANDED REGIONS REPORT CHECKED OUTPUTS MESH"


def main(argv: list[str]) -> int:
    if len(argv) != 7:
        return stop(USAGE, 2)
    recipe_file, handed_file, regions_file, report_file, checked, outputs, mesh = argv
    status = documents.command_status()
    if status:
        reason = f"the conversion exited {status}"
        documents.judged(checked, outputs, reason, [])
        return stop(reason)
    try:
        recipe = documents.read(recipe_file, "recipe")
        handed = documents.read(handed_file, "handed")
        regions = documents.read(regions_file, "regions")
        report = documents.read(report_file, "report")
    except documents.Malformed as exc:
        documents.judged(checked, outputs, str(exc), [])
        return stop(str(exc), 2)
    problems = reports.held(report, regions, handed["groups"], recipe["tolerance"])
    files = documents.files_of(mesh)
    if not files:
        problems.append(f"the conversion wrote no {os.path.basename(mesh)}")
    reason = "; ".join(problems) or None
    documents.judged(checked, outputs, reason, [*files, report_file])
    return 0 if reason is None else stop(reason)


def stop(reason: str, status: int = 1) -> int:
    sys.stdout.flush()
    print(reason, file=sys.stderr, flush=True)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
