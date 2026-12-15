"""The status of a run of femkit's main loop (translation.md § 12.5; models.md § 9.1), a module of
femkit's one program package, shared by every engine whose input is a program: its parser names it
as its own `status`, so the solve's check runs it through `parsing.py`'s one command line.

It reads the run's messages, which the main loop and the engine's library wrote through the
reporting module, into the run-status record: each step with its seconds; each value used, by its
section and key; each solve's norm, iterations and convergence where they were reported; and how
the run ended, by `parsing.ended`: the run's error as its reason; a run whose messages never reach
their end failed, stopped before it.

Standard library only: in a run it lies beside the parser that names it, with `parsing.py`, the
reporting module and the message renderer (framework.md § 1).
"""

from __future__ import annotations

if __package__:                              # femkit's own process
    from femkit.core.sentence import Sentence, say
    from femkit.engines import parsing, reporting
else:                                        # in a stage's job, beside the parser that names it
    import parsing
    import reporting
    from sentence import Sentence, say


def status(run: "parsing.Run") -> dict:
    """The run-status record of a run of the main loop from its messages and its exit (models.md
    § 9.1)."""
    held = run.messages
    used, iterations, converged, norm = {}, [], {}, {}
    errors, done, running = [], False, None
    for r in held:
        kind = r.get("kind")
        if kind == reporting.STEP:
            running = r.get("name")
        elif kind == reporting.VALUES:
            used |= {parsing.used(e["section"], e["key"]): e["value"] for e in r.get("values", ())}
        elif kind == reporting.ITERATION:
            iterations.append({"solve": r.get("solve") or running, "n": r["n"], "residual": r["residual"]})
        elif kind == reporting.CONVERGED:
            converged[r.get("solve") or running] = r["converged"]
        elif kind == reporting.NORM:
            norm[r.get("solve") or running] = r["norm"]
        elif kind == reporting.ERROR:
            errors.append(Sentence.of(r["sentence"]))          # the error's own sentence, back whole
        elif kind == reporting.DONE:
            done = True
    exited = say(", and it exited {status}", status=run.exit) if run.exit not in (0, None) else say("")
    if not held:
        stopped = say("the main loop wrote no messages{exited}", exited=exited)
    elif not done:
        stopped = say("the run stopped before its end, during {step}{exited}", step=running or say("its start"),
                      exited=exited)
    else:
        stopped = None
    return parsing.ended(run, errors[0] if errors else None, stopped,
                         say("the main loop reached its end, but its command exited {status}", status=run.exit),
                         reporting.steps(held), iterations, converged, used, norm)
