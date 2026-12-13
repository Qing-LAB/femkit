"""The solve's names check (models.md § 9.1; workflow.md § 2.1), run in the solve's run before the
engine starts (`before`, jobs.md § 4, block 12):

    python check_names.py NAMES REPORT

NAMES is the `names` document folder writing wrote from what the engine's parser's write was
handed — each group name the input uses; REPORT the engine's mesh report the solve shares, each
handed group by its name. It passes, exit 0, when every name is among the report's; otherwise it
exits 1, its last line naming each missing, and the run stops before the engine starts — since
both engines drop a section whose name their mesh lacks without a word (measured 2026-11-28). A
document not of its shape exits 2.

A program run in the stage's job with `documents.py` and the message renderer, `sentence.py`, beside
it (framework.md § 1).
"""

import sys

import documents
from sentence import say


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        return documents.stop(say("usage: {usage}", usage="python check_names.py NAMES REPORT"), 2)
    try:
        names = documents.read(argv[0], documents.NAMES)["names"]
        report = documents.read(argv[1], documents.REPORT)
    except documents.Malformed as exc:
        return documents.stop(exc.sentence, 2)
    missing = sorted(set(names) - set(report["groups"]))
    if missing:
        return documents.stop(say("the input names {groups}, which the mesh lacks: the engine would silently ignore "
                                  "each", groups=missing))
    print(say("every group name the input uses is the mesh's: {groups}", groups=sorted(names)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
