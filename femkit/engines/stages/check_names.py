"""The solve's names check (models.md § 9.1; workflow.md § 2.1), run in the solve's run before the
engine starts (`before`, jobs.md § 4, block 12):

    python check_names.py NAMES REPORT

NAMES is the `names` document folder writing wrote from what the engine's parser's write was
handed — each group name the input uses; REPORT the engine's mesh report the solve shares, each
handed group by its name. It passes, exit 0, when every name is among the report's; otherwise it
exits 1, its last line naming each missing, and the run stops before the engine starts — since
both engines drop a section whose name their mesh lacks without a word (measured 2026-11-28). A
document not of its shape exits 2.

A program run in the stage's job with `documents.py` beside it (framework.md § 1).
"""

import sys

import documents


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        return stop("usage: python check_names.py NAMES REPORT", 2)
    try:
        names = documents.read(argv[0], "names")["names"]
        report = documents.read(argv[1], "report")
    except documents.Malformed as exc:
        return stop(str(exc), 2)
    missing = sorted(set(names) - set(report["groups"]))
    if missing:
        return stop(f"the input names {', '.join(f'`{n}`' for n in missing)}, which the mesh it reads lacks: the engine "
                    "would drop each without a word")
    print(f"every group name the input uses is the mesh's: {', '.join(sorted(names))}", flush=True)
    return 0


def stop(reason: str, status: int = 1) -> int:
    sys.stdout.flush()
    print(reason, file=sys.stderr, flush=True)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
