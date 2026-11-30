"""The generic check of declared outputs (workflow.md § 2.1): the read, translate and observe kinds'
check, run after their program in their environment:

    python check_outputs.py RETURNED CHECKED OUTPUTS [OUTPUT ...]

RETURNED is the `returned` document the program wrote — what each function returned, held or
refused by the one check of a typed value or of a standard form, with why. It passes a run whose
command exited 0 (`FEMKIT_COMMAND_STATUS`, jobs.md § 4, block 13), whose RETURNED holds no refusal,
and which left every OUTPUT; it writes its two records (`documents.judged`), failing with the
program's reason otherwise. It exits 0 when it passed, otherwise 1, its last line the reason.

A program run in the stage's job with `documents.py` beside it (framework.md § 1).
"""

import os
import sys

import documents


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        return stop("usage: python check_outputs.py RETURNED CHECKED OUTPUTS [OUTPUT ...]", 2)
    returned, checked, outputs, *files = argv
    status = documents.command_status()
    try:
        refused = documents.read(returned, "returned")["refused"] if os.path.exists(returned) else None
    except documents.Malformed as exc:
        refused = [{"what": os.path.basename(returned), "why": str(exc)}]
    problems = [f"the program exited {status}"] if status else []
    if refused is None:
        problems.append(f"the program wrote no {os.path.basename(returned)}")
    problems += [f"{r['what']}: {r['why']}" for r in refused or ()]
    problems += [f"it wrote no {f}" for f in files if not os.path.exists(f)] if not problems else []
    reason = "; ".join(problems) or None
    documents.judged(checked, outputs, reason, files)
    return 0 if reason is None else stop(reason)


def stop(reason: str, status: int = 1) -> int:
    sys.stdout.flush()
    print(reason, file=sys.stderr, flush=True)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
