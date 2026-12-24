"""The reading pass and the status of a run of femkit's main loop (translation.md § 12.5; models.md
§ 9.1), a module of femkit's one program package, shared by every engine whose input is a program:
its parser names them as its own `progress` and `status`, so the monitor and the solve's check run
them through `parsing.py`'s one command line.

Its reading pass, `progress`, reads the run's messages as far as they go, from where its last pass
stopped, which the main loop and the engine's library wrote through the reporting module: each step
with its seconds, none for the one underway; the same steps as its solver phases, the step an
error ended not done; each value used, by its section and key; each solve's norm, iterations and
convergence where they were reported; the run's error; whether it reached its end; when it began
and when it ended, by its records' times. Its status is that pass over the whole run ended, by
`parsing.ended`, into the run-status record: the run's error as its reason; a run whose messages
never reach their end failed, stopped before it.

Standard library only: in a run it travels with the parser that names it, with `parsing.py`, the
reporting module and the message renderer (framework.md § 1).
"""

from __future__ import annotations

from femkit.core.sentence import Sentence, say
from femkit.programs.engines import parsing, reporting


def progress(run: "parsing.Run", carry: dict | None = None) -> "parsing.Reading":
    """A run of the main loop as far as its messages go, from where its last pass stopped (models.md
    § 9.1): its reading pass. It carries on the step its messages left running, whose seconds a later
    record holds and whose solve an iteration that names none is of."""
    held = run.messages
    used, iterations, converged, norm = {}, [], {}, {}
    errors, done, ended_at, running = [], False, None, (carry or {}).get("running")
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
        if kind in (reporting.ERROR, reporting.DONE) and ended_at is None:
            ended_at = r.get("time")
    steps = reporting.steps(held, (carry or {}).get("running"))
    phases = reporting.steps(held, (carry or {}).get("running"), ended_by=(reporting.STEP, reporting.DONE))
    left = steps[-1]["name"] if steps and steps[-1]["time"] is None else None
    return parsing.Reading(steps=steps, phases=phases, iterations=iterations,
                           iteration=iterations[-1] if iterations else None, converged=converged, used=used, norm=norm,
                           error=errors[0] if errors else None, done=done,
                           began_at=held[0].get("time") if held else None, ended_at=ended_at, carry={"running": left})


def status(run: "parsing.Run") -> dict:
    """The run-status record of a run of the main loop from its messages and its exit (models.md
    § 9.1): its reading pass, ended with its exit."""
    found = progress(run)
    exited = say(", and it exited {status}", status=run.exit) if run.exit not in (0, None) else say("")
    if not run.messages:
        stopped = say("the main loop wrote no messages{exited}", exited=exited)
    elif not found.done:
        stopped = say("the run stopped before its end, during {step}{exited}",
                      step=found.underway or say("its start"), exited=exited)
    else:
        stopped = None
    return parsing.ended(run, found, stopped,
                         say("the main loop reached its end, but its command exited {status}", status=run.exit))
