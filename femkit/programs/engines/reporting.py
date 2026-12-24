"""The run's messages (models.md § 9.1): how femkit's main loop for an engine whose input is a
program tells its parser what it did — the one writer and the one reader of `messages.jsonl`.

The main loop and the library for the engine call it, each call one record:

    start(engine, file)               the file's first record: the schema of its records, and the engine
    of_set(engine, file)              for a loop the engine runs, a set's own messages, started as a run's
                                      are, while its set runs; the run's own taken back after it
    step(name)                        a step begins; the one before ends, its seconds in this record
    iteration(n, residual, solve)     a solver iteration's number and residual
    converged(flag, solve)            whether a solve converged
    values(entries)                   the values the engine used: each its section, its key and its value,
                                      spelled as the tables spell it — text, as Elmer's echo is
    norm(value, solve)                a result norm
    error(sentence)                   the run ends on an error, its sentence; the step running ends with it
    done()                            the main loop reached its end; the step running ends with it

**One JSON record a line**, in the shape of femkit's event logs (core.md § 6): each record's
`kind`, the moment it was written, `time`, as those logs write it — UTC, ISO 8601, to the second,
`2026-11-24T09:30:00+00:00` — then its fields. An error's record holds its sentence written whole,
`message`, and its data, `sentence`, its template and its values (core.md § 12). A step's record
holds the seconds the step before it took, `seconds`, measured by the process's monotonic clock,
none for the first; `error` and `done`
hold the seconds of the step they end. Each record is flushed at once, so a reader sees every
record a run stopped by a signal wrote whole. The file is a record of the run, as its log is: never
a document of the documents module, which writes each document once, whole.

The reader, `records`, gives every complete record of a file, in order, and `records_of` those of
a text, as the reading pass reads what a file gained: a last line cut short, by a run stopped while
writing it, or not yet ended, is dropped, as the earlier tool drops a block with no end; none where
the run wrote no file. `steps` gives each step with the seconds it took, as the run-status record
holds them, the step a reading left running first; and, by the records it is told end a step, the
solver phases, which an error does not end done (models.md § 9.1).

Standard library only, with no import of femkit's but `clock`, how femkit writes a moment (core.md
§ 1), and the message renderer, `sentence` (core.md § 12): it travels with the main loop and every
parser in a job, and they and femkit's own process import it by one name,
`femkit.programs.engines.reporting` (framework.md §§ 1, 1.1; workflow.md § 2.1). A run of one process
writes it; with ranks (not built), the first rank alone writes.
"""

from __future__ import annotations

import json
import time
from contextlib import contextmanager
from typing import IO, Iterable, Iterator

from femkit.core import clock
from femkit.core.sentence import Sentence, say

#: The schema of the records, which the first record states.
SCHEMA = 2
#: Each record's kind, by the call that writes it.
START, STEP, ITERATION, CONVERGED, VALUES, NORM, ERROR, DONE = (
    "start", "step", "iteration", "converged", "values", "norm", "error", "done")
KINDS = (START, STEP, ITERATION, CONVERGED, VALUES, NORM, ERROR, DONE)

_out: IO[str] | None = None        # the messages being written, once `start` opened them
_since: float | None = None        # when the step running began, by the monotonic clock; none before the first


def start(engine: str, file: str) -> None:
    """Opens the run's messages, ``file``, written anew, and writes their first record: the schema of
    its records, and ``engine``."""
    global _out, _since
    if _out is not None:
        _out.close()
    _out, _since = open(file, "w", encoding="utf-8"), None
    _write(START, schema=SCHEMA, engine=engine)


@contextmanager
def of_set(engine: str, file: str) -> Iterator[None]:
    """For a loop the engine runs (translation.md § 12.4): a set's own messages, ``file``, written anew
    and started as a run's are, written to while the set runs; then closed, and the run's own taken
    back, with the step they were running."""
    global _out, _since
    held = _out, _since
    _out, _since = open(file, "w", encoding="utf-8"), None
    try:
        _write(START, schema=SCHEMA, engine=engine)
        yield
    finally:
        _out.close()
        _out, _since = held


def step(name: str) -> None:
    """A step begins, by its ``name``: the step before it ends, its seconds held in this record."""
    global _since
    _write(STEP, name=name, seconds=_ended())
    _since = time.monotonic()


def iteration(n: int, residual: float, solve: str | None = None) -> None:
    """A solver iteration of ``solve``: its number and its residual."""
    _write(ITERATION, solve=solve, n=int(n), residual=float(residual))


def converged(flag: bool, solve: str | None = None) -> None:
    """Whether ``solve`` converged."""
    _write(CONVERGED, solve=solve, converged=bool(flag))


def values(entries: Iterable[tuple[str, str, str]]) -> None:
    """The values the engine used, each ``(section, key, value)``: its section and its key in the
    tables, and the value spelled as the tables spell it — text, never a number, so what was used is
    read as what was asked is."""
    listed = [{"section": section, "key": key, "value": value} for section, key, value in entries]
    wrong = [e for e in listed if not all(isinstance(e[f], str) for f in ("section", "key", "value"))]
    if wrong:
        raise TypeError(f"a value used is reported as text, by its section and key as text: {wrong[0]!r}")
    _write(VALUES, values=listed)


def norm(value: float, solve: str | None = None) -> None:
    """A result norm of ``solve``."""
    _write(NORM, solve=solve, norm=float(value))


def error(sentence: Sentence) -> None:
    """The run ends on an error, ``sentence``, kept whole — its words and its data; the step running
    ends with it."""
    _write(ERROR, message=str(sentence), sentence=sentence.data(), seconds=_ended())


def done() -> None:
    """The main loop reached its end; the step running ends with it."""
    _write(DONE, seconds=_ended())


def _ended() -> float | None:
    """The seconds the step running took until now; none before the first step."""
    return None if _since is None else time.monotonic() - _since


def _write(kind: str, **fields) -> None:
    """One record, one line, flushed at once."""
    if _out is None:
        raise RuntimeError("the run's messages are not started: call reporting.start(engine, file) first")
    _out.write(json.dumps({"kind": kind, "time": clock.stamp(), **fields}, sort_keys=True) + "\n")
    _out.flush()


# ------------------------------------------------------------------ the reader

def records(file: str) -> list[dict]:
    """Every complete record of the run's messages ``file``, in order; none where there is no file
    (`records_of`)."""
    try:
        with open(file, encoding="utf-8", errors="replace") as f:
            held = f.read()
    except FileNotFoundError:
        return []
    return records_of(held)


def records_of(held: str) -> list[dict]:
    """Every complete record of the run's messages, their text ``held``, in order. A last line cut
    short is dropped. Refused, a ValueError: messages whose first record states another schema than
    this module's."""
    *lines, _torn = held.split("\n")          # after the last newline: a line cut short, or nothing
    out = [json.loads(line) for line in lines]
    if out and out[0].get("kind") == START and out[0].get("schema") != SCHEMA:
        raise ValueError(say("the run's messages are schema {stated}; this module reads schema {current}",
                             stated=out[0].get("schema"), current=SCHEMA))
    return out


def steps(held: list[dict], running: str | None = None,
          ended_by: tuple[str, ...] = (STEP, ERROR, DONE)) -> list[dict]:
    """Each step of the records ``held``, in order, with its ``name`` and the seconds it took,
    ``time``: those the next record of a kind ``ended_by`` holds — the next step's, the error's or the
    end's, as the run-status record times them; none for a step a stopped run left running, or one
    whose end no such record holds. Where ``held`` are the records a run gained since a reading, the
    step that reading left running, ``running``, comes first (models.md § 9.1)."""
    out: list[dict] = [{"name": running, "time": None}] if running is not None else []
    for r in held:
        if r.get("kind") in ended_by and out and out[-1]["time"] is None:
            out[-1]["time"] = r.get("seconds")
        if r.get("kind") == STEP:
            out.append({"name": r.get("name"), "time": None})
    return out
