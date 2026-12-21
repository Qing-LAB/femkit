"""The generic check of declared outputs (workflow.md § 2.1): the read, translate and observe kinds'
check, run after their program in their environment:

    python check_outputs.py RETURNED CHECKED OUTPUTS [OUTPUT ...]

RETURNED is the `returned` document the program wrote — what each function returned, held or
refused by the one check of a typed value or of a standard form, with why. It passes a run whose
command exited 0 (`FEMKIT_COMMAND_STATUS`, jobs.md § 4, block 12), whose RETURNED holds no refusal,
and which left every OUTPUT; it writes its two records (`documents.judged`), failing with the
program's reason otherwise — its code `command-exited`, `refused`, `malformed` or `not-written`
(`documents.py`). It exits 0 when it passed, otherwise 1, its last line the reason.

A program run in the stage's job with `documents.py` and the message renderer, `sentence.py`, travelling
with it (framework.md § 1). The refusals RETURNED holds come as sentences, whole, and the verdict keeps
each one's values.
"""

import os
import sys

from femkit.core.sentence import Sentence, say
from femkit.programs import documents


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        return documents.stop(say("usage: {usage}", usage="python check_outputs.py RETURNED CHECKED OUTPUTS "
                                                         "[OUTPUT ...]"), 2)
    returned, checked, outputs, *files = argv
    status = documents.command_status()
    try:
        refused = [(documents.REFUSED, r["what"], Sentence.of(r["why"]))
                   for r in documents.read(returned, documents.RETURNED)["refused"]] if os.path.exists(returned) else None
    except documents.Malformed as exc:
        refused = [(documents.MALFORMED, os.path.basename(returned), exc.sentence)]
    problems = [(documents.COMMAND_EXITED, say("the program exited {status}", status=status))] if status else []
    if refused is None:
        problems.append((documents.NOT_WRITTEN, say("the program wrote no {file}", file=os.path.basename(returned))))
    problems += [(code, say("{what}: {why}", what=what, why=why)) for code, what, why in refused or ()]
    problems += [(documents.NOT_WRITTEN, say("it wrote no {file}", file=f)) for f in files
                 if not os.path.exists(f)] if not problems else []
    reason = documents.reason_of(problems)
    documents.judged(checked, outputs, reason, files)
    return 0 if reason is None else documents.stop(reason[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
