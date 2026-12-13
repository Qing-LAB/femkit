"""The reader of one run (jobs.md §§ 5.1–5.3, 5.6): a run's records, each read once by its one model —
its own copy of its request and of `prepared.json` among them; the facts gathered from them; its
state by the rules `femkit/data/states/run.toml` declares; whether it finished, by the one reader of
"finished" over those records; a set's state by `set.toml`'s; and the job's word, asked once and
written once.

Every reader of a run's state reads it here, through the opened run folder (`jobs/folder.py`), which
holds each run once observed — `job status`, `job list`, a launch, and every reader above. A run
with no `ended.json`, started on this host, is asked whether it still goes — by
its start record, `started.json`, its address: host, process ID, start time and boot ID — and a run
found over is written into as `gone.json`, under its stage folder's lock taken for that write alone,
so the run reads `failed` from then on wherever the folder is copied. A lock held, or a disk that
refuses the write, is said on the run's words, never a crash. A run started on another host is not
asked, and reads as its files say.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import Enum
from pathlib import Path

from pydantic import Field

from femkit.core import clock, dirs, persist, process, states, text
from femkit.core.errors import Busy
from femkit.core.locks import subject_lock
from femkit.core.operations import Context
from femkit.core.schema import DefinitionError, Model, load_toml
from femkit.core.sentence import Sentence, say, spoken
from femkit.definitions import catalogue
from femkit.engines.stages import documents
from femkit.engines.stages import finished as reader
from femkit.engines.stages.documents import CHECKED, ENDED, OUTPUTS, SHARED
from femkit.engines.stages.monitor import CLOSED
from femkit.definitions.stages import document as model
from femkit.jobs import folders, layout
from femkit.jobs.request import JobRequest, context


# ------------------------------------------------------------------ the records (jobs.md § 5.1)

class RunJob(Model):
    """A process a record names, by its address: on a machine without a scheduler, a job's script or
    a run's (jobs.md §§ 5.1, 5.4)."""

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


class RunStarted(Model):
    """`started.json`, written by the run script, its first write and the run's address (jobs.md § 4,
    block 4): when, the host, its process, its start time and the boot; with a scheduler, the job ID
    and the cluster; the wall it was told; every value the scheduler granted as its variable held it.
    A job's start record, `start-NNN.json`, written by `job.sh`, holds the same, and whether it was
    launched with `--cold` (§ 4.2)."""

    time: str = Field(description="when it started")
    host: str = Field(description="the host it runs on")
    pid: int | None = Field(default=None, description="its script's process ID")
    start: int | None = Field(default=None, description="its script's start time, in clock ticks since boot")
    boot: str | None = Field(default=None, description="the kernel's boot ID")
    id: str | None = Field(default=None, description="the scheduler's job ID")
    cluster: str | None = Field(default=None, description="the scheduler's cluster, its machine's identity")
    wall: str | None = Field(default=None, description="the wall it was told, in seconds")
    ranks: str | None = Field(default=None, description="the ranks granted")
    cores_per_rank: str | None = Field(default=None, description="the cores per rank granted")
    cores_on_node: str | None = Field(default=None, description="the cores on the node granted")
    gpus: str | None = Field(default=None, description="the GPUs granted")
    nodes: str | None = Field(default=None, description="the nodes granted")
    gpu_model: str | None = Field(default=None, description="the GPU model the driver reports; no count")
    cold: bool = Field(default=False, description="a job's start alone: launched with `--cold`, so it runs every "
                                                  "stage anew, its finished ones included",
                       json_schema_extra={"doc": "jobs.md §§ 4.2, 5.5"})

    def address(self) -> RunJob | None:
        """Where to ask whether it still goes: its process on its host; none where it names none."""
        if self.pid is None or self.start is None or self.boot is None:
            return None
        return RunJob(host=self.host, pid=self.pid, start=self.start, boot=self.boot)


class Gone(Model):
    """`gone.json`, the job's word, written once by the first reader that finds the job over
    with no `ended.json` (jobs.md § 5.1)."""

    time: str = Field(description="when it was asked")
    where: str = Field(description="the machine it was asked on")
    found: str = Field(description="what it found")


class Cancelled(Model):
    """`cancel.json`, written by `job cancel` once its signal was sent (jobs.md § 5.4)."""

    time: str = Field(description="when the signal was sent")


#: `ended.json`, written by the run script: how the command ended, or why the script stopped before
#: its end — never on a stop signal — its reason a code and its sentence (jobs.md §§ 4, 5.1), in the
#: shape of the stage programs' document it is, which the one reader of "finished" reads too.
RunEnded = model(ENDED)
#: Each record a run's facts read that its run script and its readers write, by its role in the
#: catalogue: its model.
RECORDS: dict[str, type[Model]] = {"started": RunStarted, "ended": RunEnded, "gone": Gone, "cancel": Cancelled}
#: Each record a stage's check writes, by the stage programs' document it holds — named there once,
#: `documents.RECORDS` — its file the one the catalogue says holds it (jobs.md § 5.1): its model.
CHECKS: dict[str, type[Model]] = {CHECKED: model(CHECKED), OUTPUTS: model(OUTPUTS)}


def write(file: Path, record: Model) -> Path:
    """A record, written whole by its one writer."""
    return persist.write_json(file, record.model_dump(mode="json", by_alias=True))


def request_of(ctx: Context, folder: Path) -> JobRequest:
    """A request — a stage folder's, a job folder's, a run's own copy — by the one reader, its names
    held to the catalogue's (jobs.md § 2); a `DefinitionError` when it does not load."""
    return load_toml(folder / layout.read_once(ctx).name("request"), JobRequest, context(layout.reserved(ctx)))


# ------------------------------------------------------------------ a stage folder's runs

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
    """The lock of a stage folder or a job folder, wherever it lies (jobs.md § 5; core.md § 5):
    `job-` and the first 16 hexadecimal digits of the SHA-256 of its resolved path."""
    return "job-" + persist.digest(str(Path(folder).resolve()))[:16]


# ------------------------------------------------------------------ facts and the state machine

@dataclass
class RunFacts:
    """What is observed of one run, each record read once: its records, its own copy of its request —
    none where it does not read — and of `prepared.json`, the job's word, and its own newest
    write."""

    run: Path
    here: str                                 # this machine's identity
    now: datetime
    files: layout.RunCatalogue                   # what each record of it is named
    records: dict[str, persist.Read] = field(default_factory=dict)
    request: JobRequest | None = None         # its own copy of its request, read once; none where it does not read
    prepared: persist.Read = field(default_factory=lambda: persist.Read(False))   # its copy of prepared.json
    closed: bool = False                      # the monitor's closing record is in monitor.log
    newest_write: float | None = None         # its newest own write, in seconds since the epoch
    asked: str | None = None                  # what asking for the job's word met that could not be written

    def __getitem__(self, role: str) -> persist.Read:
        return self.records[role]

    @property
    def check_stated(self) -> bool:
        """Its own request states a check — or does not read, which cannot say it states none."""
        return self.request is None or self.request.check is not None

    @property
    def outputs_exact(self) -> bool:
        """Its `outputs.json` reads and records exactly the outputs its own request lists, a folder by
        the files under it, one at least — by the one reader of "finished"'s own rule of it
        (`reader.exactly`; jobs.md § 5.2, rule 1); false where either does not read."""
        held = self[OUTPUTS]
        return self.request is not None and held.reads and \
            reader.exactly(reader.of_sets(self.request.outputs, self.request.sets), held.value.files)

    @property
    def finished(self) -> bool:
        """Whether the run finished, by the one reader of "finished" over its records as read here
        (jobs.md § 5.2): what every reader of femkit asks of a run, and nothing else."""
        def plain(role: str) -> dict | None:
            held = self[role]
            return held.value.model_dump(mode="json", by_alias=True) if held.reads else None

        if self.request is None:
            return False
        return reader.holds(self.request.model_dump(mode="json"), plain("ended"), plain(CHECKED), plain(OUTPUTS))

    @property
    def started(self) -> RunStarted | None:
        return self["started"].value

    @property
    def going(self) -> bool:
        """Whether the run has started and not ended, by its own records: `started.json` there, neither
        `ended.json` nor the job's word, `gone.json`, and its wall not passed (`wall_passed`) — a run
        started by hand with `bash run.sh` among them (api.md § 2.3; jobs.md §§ 5.1, 5.2, rule 5)."""
        return self["started"].there and not self["ended"].there and not self["gone"].there and not self.wall_passed

    @property
    def wall_passed(self) -> bool:
        """Started with a wall, and its newest own write older than that wall (jobs.md § 5.2, rule
        5): a job cannot run past it, so a run silent that long is over."""
        held = self.started
        seconds = int(held.wall) if held is not None and held.wall and held.wall.isdigit() else None
        if seconds is None or self.newest_write is None:
            return False
        return self.now.timestamp() - self.newest_write > seconds

    @property
    def job(self) -> str | None:
        """The job folder that holds the run's stage, by its full path, as the run's own copy of
        `prepared.json` names it, from the stage folder; none where it names none (jobs.md § 3, step
        7)."""
        held = self.prepared
        return str((self.run.parent / held.value.job).resolve()) if held.reads and held.value.job else None


BINDING = states.Binding("run", {
    "ended_ok": lambda f: f["ended"].reads and f["ended"].value.status == 0,
    "ended_not_ok": lambda f: f["ended"].there and not (f["ended"].reads and f["ended"].value.status == 0),
    "checked_passed": lambda f: f[CHECKED].reads and f[CHECKED].value.passed,
    "checked_not_passed": lambda f: f[CHECKED].there and not (f[CHECKED].reads and f[CHECKED].value.passed),
    "checked": lambda f: f[CHECKED].there,
    "check_stated": lambda f: f.check_stated,
    "outputs_exact": lambda f: f.outputs_exact,
    "job_over": lambda f: f["gone"].there,
    "monitor_closed": lambda f: f.closed,
    "wall_passed": lambda f: f.wall_passed,
}, values={"dir": lambda f: str(f.run.parent), "job": lambda f: f.job},   # its stage folder; the job holding it
   reads=frozenset({"running", "finished", "failed"}),
   drawn=True)


def machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/run.toml` declares, bound to these facts (jobs.md § 5.2)."""
    return catalogue.machine(ctx, BINDING)


def _records(files: layout.RunCatalogue, run: Path) -> dict[str, persist.Read]:
    return {**{role: persist.read_record(run / files.name(role), model) for role, model in RECORDS.items()},
            **{kind: persist.read_record(run / files.record(kind), model) for kind, model in CHECKS.items()}}


def _request(ctx: Context, run: Path) -> JobRequest | None:
    """A run's own copy of its request, by the one reader; none where it does not read."""
    try:
        return request_of(ctx, run)
    except DefinitionError:
        return None


def _closed(files: layout.RunCatalogue, run: Path) -> bool:
    held = persist.read_text(run / files.name("monitor_log"))
    return held is not None and any(CLOSED in line for line in held.splitlines())


def _newest_write(files: layout.RunCatalogue, run: Path) -> float | None:
    """The newest of the run's own writes, each by its name in the catalogue (jobs.md § 5.2, rule 5):
    each file looked at where it lies, the run's folder never listed."""
    times = [(run / name).stat().st_mtime for name in files.own() if (run / name).is_file()]
    return max(times) if times else None


def facts(ctx: Context, run: Path, here: str, now: datetime) -> RunFacts:
    """What is observed of ``run`` from its files alone, each read once."""
    files = layout.read_once(ctx)
    return RunFacts(run=run, here=here, now=now, files=files, records=_records(files, run), request=_request(ctx, run),
                    prepared=persist.read_record(run / files.name("prepared"), folders.Prepared),
                    closed=_closed(files, run), newest_write=_newest_write(files, run))


def ask(ctx: Context, f: RunFacts) -> RunFacts:
    """The job's word, asked once and written once (jobs.md § 5.1): for a run with no `ended.json`
    and no word yet, started on this host, whether it still goes, by its start record's address; a
    run found over is written into as `gone.json`, under its stage folder's lock taken for that
    write alone. What the write could not do is kept, to be said; the word holds all the same."""
    started_ = f.started
    job = started_.address() if started_ is not None else None
    if f["ended"].there or f["gone"].there or job is None or job.host != f.here:
        return f
    if job.identity().alive():
        return f
    found = f"its process {job.pid} on {job.host} has ended"
    gone = Gone(time=clock.stamp(f.now), where=f.here, found=found)
    written = False
    try:
        with subject_lock(subject(f.run.parent)):
            if not (f.run / f.files.name("ended")).exists():   # looked at again under the lock: written since?
                write(f.run / f.files.name("gone"), gone)
                written = True
    except Busy as exc:
        f.asked = f"the job's word is not written: {exc}"
    except OSError as exc:
        f.asked = f"the job's word is not written: {exc.strerror or exc}"
    if f.asked is None and not written:
        return facts(ctx, f.run, f.here, f.now)                # it ended meanwhile: its records as they are now
    return _with_word(f, gone)


def _with_word(f: RunFacts, gone: Gone) -> RunFacts:
    """The facts, with the job's word held as read: as written, or as it could not be written."""
    return replace(f, records={**f.records, "gone": persist.Read(True, gone)})


@dataclass(frozen=True)
class RunSeen:
    """One run as every reader shows it: its state, its card's word for it, its words, whether it
    finished, by the one reader of "finished", and, for a run of sets, its count."""

    run: Path
    state: Enum
    words: str
    facts: RunFacts
    shows: str = ""     # its state's word, as its card shows it, by the machine it was observed by (web.md § 7.6)
    sets: dict[str, int] = field(default_factory=dict)   # a run of sets' count: how many, and of each word

    @property
    def finished(self) -> bool:
        return self.facts.finished


def observe(ctx: Context, run: Path) -> RunSeen:
    """A run's state and its words, its records read once and the job's word asked and written once
    (jobs.md §§ 5.1, 5.2) — for a run of sets, its count among them (`count`, § 5.6). The opened run
    folder asks it once for each run, and holds what it saw."""
    f = ask(ctx, facts(ctx, run, dirs.host(), ctx.now()))
    m = machine(ctx)
    state = m.observe(f)
    counted = count(ctx, f)
    said = words(f, state, m)
    if counted:
        said = "; ".join(filter(None, [said, counted_words(counted)]))
    return RunSeen(run=run, state=state, words=said, facts=f, shows=m.word(state) or "", sets=counted)


# ------------------------------------------------------------------ a set of a run of sets (jobs.md § 5.6)

@dataclass(frozen=True)
class SetFacts:
    """What is observed of one set of a run of sets: its records in its folder of the run."""

    records: dict[str, persist.Read]

    def __getitem__(self, role: str) -> persist.Read:
        return self.records[role]


SET = states.Binding("set", {
    "passed": lambda f: f["ended"].reads and f["ended"].value.status == 0 and f[CHECKED].reads
    and f[CHECKED].value.passed and f[OUTPUTS].reads,
    "ended_not_ok": lambda f: f["ended"].there and not (f["ended"].reads and f["ended"].value.status == 0),
    "ended": lambda f: f["ended"].there,
    "started": lambda f: f["started"].there,
}, reads=frozenset({"done", "failed", "not_done", "running", "not_run"}))


def set_machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/set.toml` declares, bound to these facts (jobs.md § 5.6)."""
    return catalogue.machine(ctx, SET)


def set_word(ctx: Context, folder: Path) -> Enum:
    """A set's state, by `set.toml`'s rows over the records in its folder ``folder`` (jobs.md § 5.6):
    the state a person reads as its word."""
    files = layout.read_once(ctx)
    return set_machine(ctx).observe(SetFacts(_records(files, folder)))


def count(ctx: Context, f: RunFacts) -> dict[str, int]:
    """A run of sets' count (jobs.md § 5.6), from its facts ``f``: how many sets, how many are done, how
    many of those were taken over, and how many have each other word, each word where a set has it —
    every set's word by `set.toml`'s rows (`set_word`); none for a run that is no run of sets."""
    run, names = f.run, f.request.sets if f.request is not None else None
    if not names:
        return {}
    m, files = set_machine(ctx), layout.read_once(ctx)
    index = persist.read_record(run / files.record(documents.SETS), model(documents.SETS))
    taken = {s.name for s in index.value.sets if s.taken_from} if index.reads else set()
    held = [set_word(ctx, run / n) for n in names]
    done = m.states.done
    out = {"sets": len(names), str(spoken(done.value)): held.count(done)}
    taken_done = len(taken & {n for n, w in zip(names, held) if w is done})
    if taken_done:
        out["taken over"] = taken_done
    return out | {str(spoken(w.value)): held.count(w) for w in m.states if w is not done and held.count(w)}


def counted_words(counted: dict[str, int]) -> str:
    """A run of sets' count in words, as every reader shows it (jobs.md § 5.6): *7 of 12 sets done,
    3 taken over, 1 failed, 2 not run, 1 not done*."""
    first = next(w for w in counted if w != "sets")
    said = [f"{counted[first]} of {counted['sets']} sets {first}"]
    return ", ".join(said + [f"{n} {w}" for w, n in counted.items() if w not in ("sets", first)])


def words(f: RunFacts, state: Enum, m: states.Machine) -> str:
    """What a person reads beside a run's state (jobs.md § 5.2): for `running`, how long since it last
    wrote; for `finished`, each warning its check recorded beside it — a solve that did not converge,
    `not-converged` (§ 2); for `failed`, the evidence that says so — how it ended, its verdict, the
    job's word, the monitor's closing record — with *cancelled* where its records say so."""
    out: list[str] = []
    if state is m.states.running:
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
    started_ = f.started
    if started_ is not None and started_.host != f.here:
        said += f"; started on {started_.host}: ask on that machine"
    return said


def _failed(f: RunFacts) -> list[str]:
    """The evidence that a run failed, in the order of evidence."""
    out: list[str] = []
    ended, checked = f["ended"], f[CHECKED]
    if ended.there and not ended.reads:
        out.append(f"{f.files.name('ended')} {ended.problem}")
    elif ended.reads:
        e = ended.value
        out.append(f"exit {e.status}" + (f": {held_sentence(e.reason.sentence)}" if e.reason else ""))
    if checked.there and not checked.reads:
        out.append(f"{f.files.record(CHECKED)} {checked.problem}")
    elif checked.reads and not checked.value.passed:
        reason = checked.value.reason
        out.append(str(say("its check did not hold: {reason}",
                           reason=held_sentence(reason) if reason is not None else say("no reason given"))))
    elif ended.reads and ended.value.status == 0 and f.check_stated and not checked.there:
        out.append("its check stopped before its verdict")
    elif checked.reads and checked.value.passed and not f.outputs_exact:
        held = f[OUTPUTS]
        out.append(f"{f.files.record(OUTPUTS)} {held.problem}" if held.there and not held.reads else
                   f"its {f.files.record(OUTPUTS)} records other outputs than its request lists" if held.reads else
                   f"its check passed and wrote no {f.files.record(OUTPUTS)}")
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


def shared(ctx: Context, run: Path) -> persist.Read:
    """A run's record of what it shared, `shared.json` — each share, the run it was read in and how
    that run was found — read by its one model through the run door (jobs.md § 5.1): there or not,
    and why it does not read."""
    return persist.read_record(run / layout.read_once(ctx).record(SHARED), model(SHARED))


def output(run: Path, name: str) -> Path:
    """Where the output ``name`` a request lists lies in ``run``, by its name there (jobs.md § 2)."""
    return run / name
