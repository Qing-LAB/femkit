"""The run door (jobs.md §§ 5.1–5.3): a run's records, each read by its one model; the facts
gathered from them; its state by the rules `femkit/data/states/run.toml` declares; and the job's
word, asked once and written once.

Every reader of a run's state reads it here — `job status`, `job list`, a launch, and every
reader above the jobs domain. A run with no `ended.json`, launched from this machine, is asked
whether its job is still going — by its process: host, process ID, start time and boot ID — and
a job found over is written into the run as `gone.json`, under its calculation folder's lock
taken for that write alone, so the run reads `failed` from then on wherever the folder is copied.
A lock held, or a disk that refuses the write, is said on the run's words, never a crash. A run
launched from another machine is not asked, and reads as its files say.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from functools import cache
from pathlib import Path
from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, Field, StrictBool, StrictInt, StrictStr, create_model

from femkit.core import clock, persist, process, states, text
from femkit.core.errors import Busy
from femkit.core.locks import subject_lock
from femkit.core.operations import Context
from femkit.core.schema import DefinitionError, Model, load_toml
from femkit.core.sentence import Sentence, say
from femkit.definitions import catalogue
from femkit.engines.stages import documents
from femkit.engines.stages.documents import CHECKED, OUTPUTS, SHARED
from femkit.engines.stages.monitor import CLOSED
from femkit.jobs import layout, record
from femkit.jobs.request import JobRequest, context, wall_seconds


# ------------------------------------------------------------------ the records (jobs.md § 5.1)

class RunJob(Model):
    """The job a run rides: on a machine without a scheduler, the process its launch started — the
    run script, or the walk of the batch or sequence it is a member or a part of."""

    host: str = Field(description="the host it runs on")
    pid: int = Field(description="its process ID")
    start: int = Field(description="its start time, in clock ticks since boot")
    boot: str = Field(description="the kernel's boot ID")

    def identity(self) -> process.Identity:
        return process.Identity(self.pid, self.start, self.boot)

    @classmethod
    def of(cls, host: str, identity: process.Identity) -> "RunJob":
        return cls(host=host, pid=identity.pid, start=identity.start, boot=identity.boot)

    @property
    def id(self) -> str:
        """How `job list` and `job cancel` name it: `<host>-<pid>` (jobs.md § 5.4)."""
        return f"{self.host}-{self.pid}"


class Launched(Model):
    """`launched.json`, written by `job launch` once the start succeeded."""

    time: str = Field(description="when it was launched")
    identity: str = Field(description="the machine it was launched from")
    job: RunJob = Field(description="the job it runs in: its run script's process, or its job's")
    wall: str | None = Field(default=None, description="the wall time a queued job was sent with; none for a run here")


class RunStarted(Model):
    """`started.json`, written by the run script, its first write (jobs.md § 4, block 4): every
    value the scheduler granted as its variable held it."""

    time: str = Field(description="when the run started")
    host: str = Field(description="the host it runs on")
    id: str | None = Field(default=None, description="the scheduler's job ID")
    ranks: str | None = Field(default=None, description="the ranks granted")
    cores_per_rank: str | None = Field(default=None, description="the cores per rank granted")
    cores_on_node: str | None = Field(default=None, description="the cores on the node granted")
    gpus: str | None = Field(default=None, description="the GPUs granted")
    nodes: str | None = Field(default=None, description="the nodes granted")
    gpu_model: str | None = Field(default=None, description="the GPU model the driver reports; no count")


class RunEnded(Model):
    """`ended.json`, written by the run script: how the command ended, or why the script stopped
    before its end — never on a stop signal (jobs.md § 4, blocks 6 and 14)."""

    status: int = Field(description="the command's exit status, or the script's own when it stopped before its end")
    time: str = Field(description="when it ended")
    reason: str | None = Field(default=None, description="why it stopped before its end; null when it did not")


#: A number a stage program's document holds: a whole number or a finite one, never a truth.
_NUMBER = Union[StrictInt, Annotated[float, Field(strict=True, allow_inf_nan=False)]]


@cache
def model(kind: str) -> type[Model]:
    """The model of the stage programs' document ``kind`` — a run's `checked.json`, `outputs.json`,
    `status.json`, `shared.json`, a geometry's `groups.json`, each document a stage is handed —
    derived from its one shape, `femkit/engines/stages/documents.py`'s `SHAPES`, the one home of its
    fields: each key of the shape a field typed as the shape types it, exactly those keys, and its
    `schema` the one its kind is written under (models.md § 2). What `persist.read_record` reads such
    a document by, and a stage's `stage.json` holds its documents by (jobs.md § 5.1; workflow.md
    § 4); the same model each time it is asked."""
    name = "".join(word.title() for word in kind.split("_"))
    return _shaped(name, {"schema": Literal[documents.schema(kind)], **documents.SHAPES[kind]},
                   str(say("The stage programs' {kind} document, in the shape `femkit/engines/stages/documents.py` "
                           "declares, the one home of its fields.", kind=kind)))


def _shaped(name: str, shape: dict, doc: str | None = None) -> type[Model]:
    """A model holding exactly the keys of an object's shape, each typed by its own shape; a key a
    model's own attribute takes held under its name with `_` added, written by its key."""
    fields: dict[str, Any] = {}
    for key, inner in shape.items():
        typed = inner if getattr(inner, "__origin__", None) is Literal else _typed(inner, name + key.title())
        held = f"{key}_" if hasattr(BaseModel, key) else key
        fields[held] = (typed, Field(alias=key) if held != key else ...)
    return create_model(name, __base__=Model, __doc__=doc or f"Of the stage programs' documents: {name}.", **fields)


def _typed(shape: Any, name: str) -> Any:
    """The type a documents' shape describes (`documents.SHAPES`): one of a tuple's shapes; null; a
    finite number; a whole number, a text, a truth; a list of one shape; an object keyed by names,
    each value of one shape (`documents.Each`); an object of exactly its keys, its own model."""
    if isinstance(shape, tuple):
        return Union[tuple(_typed(s, name) for s in shape)]
    if shape is None:
        return type(None)
    if shape is documents.NUMBER:
        return _NUMBER
    if shape in (int, str, bool):
        return {int: StrictInt, str: StrictStr, bool: StrictBool}[shape]
    if isinstance(shape, list):
        return list[_typed(shape[0], name)]
    if isinstance(shape, documents.Each):
        return dict[str, _typed(shape.shape, name)]
    if isinstance(shape, dict):
        return _shaped(name, shape)
    raise TypeError(f"{shape!r} is no shape of the stage programs' documents")


class Gone(Model):
    """`gone.json`, the job's word, written once by the first reader that finds the job over
    with no `ended.json` (jobs.md § 5.1)."""

    time: str = Field(description="when it was asked")
    where: str = Field(description="the machine it was asked on")
    found: str = Field(description="what it found")


class Cancelled(Model):
    """`cancel.json`, written by `job cancel` once its signal was sent (jobs.md § 5.4)."""

    time: str = Field(description="when the signal was sent")


#: Each record a run's facts read that its launch, its run script and its readers write, by its role in
#: the catalogue: its model.
RECORDS: dict[str, type[Model]] = {"launched": Launched, "started": RunStarted, "ended": RunEnded, "gone": Gone,
                                   "cancel": Cancelled}
#: Each record a stage's check writes, by the stage programs' document it holds — named there once,
#: `documents.RECORDS` — its file the one the catalogue says holds it (jobs.md § 5.1): its model.
CHECKS: dict[str, type[Model]] = {CHECKED: model(CHECKED), OUTPUTS: model(OUTPUTS)}


def write(file: Path, record: Model) -> Path:
    """A record, written whole by its one writer."""
    return persist.write_json(file, record.model_dump(mode="json", by_alias=True))


def request_of(ctx: Context, folder: Path) -> JobRequest:
    """A request — a calculation folder's, a launch folder's, a run's own copy — by the one
    reader, its names held to the catalogue's (jobs.md § 2); a `DefinitionError` when it does
    not load."""
    return load_toml(folder / layout.read_once(ctx).name("request"), JobRequest, context(layout.reserved(ctx)))


# ------------------------------------------------------------------ a calculation folder's runs

def runs(ctx: Context, folder: Path) -> list[Path]:
    """Every run of the folder, oldest first."""
    if not folder.is_dir():
        return []
    files = layout.read_once(ctx)
    found = [(n, p) for p in folder.iterdir() if p.is_dir() and (n := files.run_number(p.name)) is not None]
    return [p for _, p in sorted(found)]


def next_run(ctx: Context, folder: Path) -> Path:
    """Where the folder's next start goes: one past its last."""
    taken, files = runs(ctx, folder), layout.read_once(ctx)
    return folder / files.run_name(files.run_number(taken[-1].name) + 1 if taken else 1)


def subject(folder: Path) -> str:
    """The lock of a calculation or launch folder, wherever it lies (jobs.md § 5; core.md § 5):
    `job-` and the first 16 hexadecimal digits of the SHA-256 of its resolved path."""
    return "job-" + persist.digest(str(Path(folder).resolve()))[:16]


# ------------------------------------------------------------------ facts and the state machine

@dataclass
class RunFacts:
    """What is observed of one run: its records, the job's word, and its own newest write."""

    run: Path
    here: str                                 # this machine's identity
    now: datetime
    files: layout.RunCatalogue                   # what each record of it is named
    records: dict[str, persist.Read] = field(default_factory=dict)
    check_stated: bool = True                 # its own job.toml states a check, or does not read
    closed: bool = False                      # the monitor's closing record is in monitor.log
    newest_write: float | None = None         # its newest own write, in seconds since the epoch
    asked: str | None = None                  # what asking for the job's word met that could not be written

    def __getitem__(self, role: str) -> persist.Read:
        return self.records[role]

    @property
    def launched(self) -> Launched | None:
        return self["launched"].value

    @property
    def wall_passed(self) -> bool:
        """Started, sent with a wall, and its newest own write older than that wall (jobs.md
        § 5.2, rule 6): a job cannot run past it, so a run silent that long is over."""
        launched = self.launched
        seconds = wall_seconds(launched.wall) if launched is not None and launched.wall else None
        if seconds is None or not self["started"].there or self.newest_write is None:
            return False
        return self.now.timestamp() - self.newest_write > seconds


BINDING = states.Binding("run", {
    "launched_unreadable": lambda f: f["launched"].there and not f["launched"].reads,
    "launched": lambda f: f["launched"].there,
    "ended_ok": lambda f: f["ended"].reads and f["ended"].value.status == 0,
    "ended_not_ok": lambda f: f["ended"].there and not (f["ended"].reads and f["ended"].value.status == 0),
    "checked_passed": lambda f: f[CHECKED].reads and f[CHECKED].value.passed,
    "checked_not_passed": lambda f: f[CHECKED].there and not (f[CHECKED].reads and f[CHECKED].value.passed),
    "checked": lambda f: f[CHECKED].there,
    "check_stated": lambda f: f.check_stated,
    "job_over": lambda f: f["gone"].there,
    "monitor_closed": lambda f: f.closed,
    "wall_passed": lambda f: f.wall_passed,
    "started": lambda f: f["started"].there,
}, values={"dir": lambda f: str(f.run.parent)},   # the run's calculation folder
   reads=frozenset({"pending", "queued", "running", "finished", "failed", "unreadable"}),
   drawn=True)


def machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/run.toml` declares, bound to these facts (jobs.md § 5.2)."""
    return catalogue.machine(ctx, BINDING)


def _records(files: layout.RunCatalogue, run: Path) -> dict[str, persist.Read]:
    return {**{role: persist.read_record(run / files.name(role), model) for role, model in RECORDS.items()},
            **{kind: persist.read_record(run / files.record(kind), model) for kind, model in CHECKS.items()}}


def _check_stated(ctx: Context, run: Path) -> bool:
    try:
        return request_of(ctx, run).check is not None
    except DefinitionError:
        return True        # a request that does not read cannot say it states none


def _closed(files: layout.RunCatalogue, run: Path) -> bool:
    held = persist.read_text(run / files.name("monitor_log"))
    return held is not None and any(CLOSED in line for line in held.splitlines())


def _newest_write(files: layout.RunCatalogue, run: Path) -> float | None:
    own = files.own()
    times = [p.stat().st_mtime for p in run.iterdir() if p.name in own and p.is_file()] if run.is_dir() else []
    return max(times) if times else None


def facts(ctx: Context, run: Path, here: str, now: datetime) -> RunFacts:
    """What is observed of ``run`` from its files alone."""
    files = layout.read_once(ctx)
    return RunFacts(run=run, here=here, now=now, files=files, records=_records(files, run),
                    check_stated=_check_stated(ctx, run), closed=_closed(files, run),
                    newest_write=_newest_write(files, run))


def ask(ctx: Context, f: RunFacts) -> RunFacts:
    """The job's word, asked once and written once (jobs.md § 5.1): for a run with no `ended.json`
    and no word yet, launched from this machine, whether its job is still going; a job found over
    is written into the run as `gone.json`, under its calculation folder's lock taken for that
    write alone. What the write could not do is kept, to be said; the word holds all the same."""
    launched = f.launched
    if f["ended"].there or f["gone"].there or launched is None or launched.identity != f.here:
        return f
    job = launched.job
    if job.identity().alive():
        return f
    found = (f"its process {job.pid} on {job.host} has ended" if f["started"].there
             else f"its process {job.pid} on {job.host} ended before the run started")
    gone = Gone(time=clock.stamp(f.now), where=f.here, found=found)
    try:
        with subject_lock(subject(f.run.parent)):
            if not (f.run / f.files.name("ended")).exists():   # read again under the lock: written since?
                write(f.run / f.files.name("gone"), gone)
    except Busy as exc:
        f.asked = f"the job's word is not written: {exc}"
    except OSError as exc:
        f.asked = f"the job's word is not written: {exc.strerror or exc}"
    return facts(ctx, f.run, f.here, f.now) if f.asked is None else _with_word(f, gone)


def _with_word(f: RunFacts, gone: Gone) -> RunFacts:
    """The facts, with the job's word that could not be written held as read."""
    records = {**f.records, "gone": persist.Read(True, gone)}
    return RunFacts(run=f.run, here=f.here, now=f.now, files=f.files, records=records, check_stated=f.check_stated,
                    closed=f.closed, newest_write=f.newest_write, asked=f.asked)


@dataclass(frozen=True)
class RunSeen:
    """One run as every reader shows it: its state, its card's word for it, and its words."""

    run: Path
    state: Enum
    words: str
    facts: RunFacts
    shows: str = ""     # its state's word, as its card shows it, by the machine it was observed by (web.md § 7.6)


def observe(ctx: Context, run: Path) -> RunSeen:
    """A run's state and its words, the job's word asked and written once (jobs.md §§ 5.1, 5.2)."""
    f = ask(ctx, facts(ctx, run, record.host_identity(), ctx.now()))
    m = machine(ctx)
    state = m.observe(f)
    return RunSeen(run=run, state=state, words=words(f, state, m), facts=f, shows=m.word(state) or "")


def words(f: RunFacts, state: Enum, m: states.Machine) -> str:
    """What a person reads beside a run's state (jobs.md § 5.2): for `pending` and `queued`, the
    state's own sentence in its table; for `finished`, each warning its check recorded beside it — a
    solve that did not converge, `not-converged` (§ 2); for `failed`, the evidence that says so — how
    it ended, its verdict, the job's word, the monitor's closing record — with *never started* or
    *cancelled* where its records say so."""
    out: list[str] = []
    if state is m.states.unreadable:
        out.append(f"{f.files.name('launched')} {f['launched'].problem}")
    elif state in (m.states.pending, m.states.queued):
        out.append(next(r.describe for r in m.rules if r.state is state))
    elif state is m.states.running:
        out.append(_running(f))
    elif state is m.states.finished:
        out.append("ended, exit 0" + (", its check passed" if f[CHECKED].reads else ""))
        out += [f"warning {w.code}: {held_sentence(w.sentence)}"   # a run's words, its check's sentence whole
                for w in (f[CHECKED].value.warnings if f[CHECKED].reads else [])]
    else:
        out += _failed(f)
    if f.asked:
        out.append(f.asked)
    return "; ".join(out)


def held_sentence(held: Model) -> Sentence:
    """A sentence a stage's program wrote into a record of its run (`documents.SENTENCE`), as its
    model reads it, back whole: its template and its values (core.md § 12)."""
    return Sentence.of(held.model_dump(by_alias=True))


def _running(f: RunFacts) -> str:
    said = "running"
    if f.newest_write is not None:
        said += f", last wrote {text.duration(max(0.0, f.now.timestamp() - f.newest_write))} ago"
    launched = f.launched
    if launched is not None and launched.identity != f.here:
        said += f"; launched on {launched.identity}: ask on that machine"
    return said


def _failed(f: RunFacts) -> list[str]:
    """The evidence that a run failed, in the order of evidence."""
    out: list[str] = []
    ended, checked = f["ended"], f[CHECKED]
    if ended.there and not ended.reads:
        out.append(f"{f.files.name('ended')} {ended.problem}")
    elif ended.reads:
        e = ended.value
        out.append(f"exit {e.status}" + (f": {e.reason}" if e.reason else ""))
    if checked.there and not checked.reads:
        out.append(f"{f.files.record(CHECKED)} {checked.problem}")
    elif checked.reads and not checked.value.passed:
        reason = checked.value.reason
        out.append(str(say("its check did not hold: {reason}",
                           reason=held_sentence(reason) if reason is not None else say("no reason given"))))
    elif ended.reads and ended.value.status == 0 and f.check_stated and not checked.there:
        out.append("its check stopped before its verdict")
    if out:
        return out
    cancelled, early = f["cancel"].there, f.files.stop("before-end", ())   # the run script's own words (§ 4)
    if f["gone"].there:
        gone = f["gone"].value
        if not f["started"].there:
            out.append("never started" + (f": {gone.found}" if gone else ""))
        else:
            out.append(early + (f": {gone.found}" if gone else ""))
    elif f.closed:
        out.append(f"{early}: no exit recorded")
    else:
        out.append(f"{early}: nothing was written for longer than its time limit")
    if cancelled:
        out.append("cancelled")
    return out


def newest(ctx: Context, folder: Path) -> RunSeen | None:
    """The folder's newest run, observed; None when it has none."""
    found = runs(ctx, folder)
    return observe(ctx, found[-1]) if found else None


def shared(ctx: Context, run: Path) -> persist.Read:
    """A run's record of what it shared, `shared.json` — each share, the run it was read in and how
    that run was found — read by its one model through the run door (jobs.md § 5.1): there or not,
    and why it does not read."""
    return persist.read_record(run / layout.read_once(ctx).record(SHARED), model(SHARED))


def output(run: Path, name: str) -> Path:
    """Where the output ``name`` a request lists lies in ``run``, by its name there (jobs.md § 2)."""
    return run / name



