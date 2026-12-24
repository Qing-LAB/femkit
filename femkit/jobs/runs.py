"""femkit's one reader of a run's and a job's records (jobs.md §§ 5.1–5.3, 5.6): a run's records, each
read once by its one model — its own copy of its request and of `prepared.json` among them; the
facts gathered from them; its state by the rules `femkit/data/states/run.toml` declares; whether it
finished, by the one reader of "finished" over those records; a set's state by `set.toml`'s; and
the job's word, asked once and written once. Beside it, the one test of a job going (`job_going`):
a job folder's newest start record, and that start's end record or cut-off record — and, before a
launch's start record is written, the address the launch wrote.

Every reader of a run's state reads it here, through the opened run folder (`jobs/folder.py`), which
holds each run once observed — `job status`, `job list`, a launch, and every reader above. A run
with no `ended.json`, started on this host, is asked whether it still goes — by
its start record, `started.json`, its address: host, process ID, start time and boot ID — and a run
found over is written into as `gone.json`, under its stage folder's lock taken for that write alone,
so the run reads `failed` from then on wherever the folder is copied. A lock held, or a disk that
refuses the write, is said on the run's words, never a crash. A run started on another host is not
asked, and reads as its files say.

A job is read so too. Its newest start with its end record, which `job.sh` writes as it ends, or its
cut-off record has ended, on every host, and no process is asked. A start with neither, made on this
host, is asked by its process; found gone, it is cut off, and its cut-off record is written once,
`gone-NNN.json`, under the job folder's lock taken for that write alone. One made on another host
cannot be asked from here, and may go until its start plus its wall has passed: past it, it has
ended, and nothing is written of it. A run's word and a start's cut-off record are written by one
function (`_gone`).
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import Field

from femkit.core import clock, dirs, persist, process, reading, schema, states
from femkit.core.errors import Busy
from femkit.core.locks import subject_lock
from femkit.core.operations import Context
from femkit.core.sentence import Sentence, say, spoken
from femkit.definitions import catalogue
from femkit.programs.stages import finished
from femkit.programs.documents import (BEFORE, CHECKED, ENDED, IN_ALL, INSTALL, OUTPUTS, OWN_LOOP, PROGRESS, SETS,
                                       SHARED, STATUS, counted_said, progress_said)
from femkit.programs.engines import parsing
from femkit.programs.documents import CLOSED
from femkit.definitions.stages import document
from femkit.jobs import folders, layout
from femkit.jobs.request import JobRequest, context


# ------------------------------------------------------------------ the records (jobs.md § 5.1)

class RunJob(schema.Model):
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


#: The install of its environment a run entered, as the opener hands it back and `started.json` holds
#: it, in the shape of the stage programs' document it is (jobs.md §§ 4, block 8; 4.1; 5.1).
RunInstall = document(INSTALL)


class RunStarted(schema.Model):
    """`started.json`, written by the run script, its first write and the run's address (jobs.md § 4,
    block 3): when, the host, its process, its start time and the boot; with a scheduler, the job ID
    and the cluster; the wall it was told; every value the scheduler granted as its variable held it;
    and the install of its environment it entered (block 8). A job's start record, `start-NNN.json`,
    written by `job.sh`, holds the same but the install, and whether it was launched with `--cold`
    (§ 4.2)."""

    time: str = Field(description="when it started")
    host: str = Field(description="the host it runs on")
    pid: int | None = Field(default=None, description="its script's process ID")
    start: int | None = Field(default=None, description="its script's start time, in clock ticks since boot")
    boot: str | None = Field(default=None, description="the kernel's boot ID")
    id: str | None = Field(default=None, description="the scheduler's job ID")
    cluster: str | None = Field(default=None, description="the scheduler's cluster, its machine's identity")
    wall: str | None = Field(default=None, description="the wall it was told, in seconds")
    job_start: int | None = Field(default=None, description="a run's alone, started by a job: the number of the job's "
                                                            "start it runs in",
                                  json_schema_extra={"doc": "jobs.md §§ 4.2, 5.1"})
    ranks: str | None = Field(default=None, description="the ranks granted")
    cores_per_rank: str | None = Field(default=None, description="the cores per rank granted")
    cores_on_node: str | None = Field(default=None, description="the cores on the node granted")
    gpus: str | None = Field(default=None, description="the GPUs granted")
    nodes: str | None = Field(default=None, description="the nodes granted")
    gpu_model: str | None = Field(default=None, description="the GPU model the driver reports; no count")
    install: RunInstall | None = Field(default=None, description="a run's alone: the install of its environment it "
                                                                 "entered, as the prefix's manifest gives it — its "
                                                                 "install fingerprint, its lock's SHA-256 and the "
                                                                 "version its command stated — or why none was read; "
                                                                 "kept for you, never compared",
                                       json_schema_extra={"doc": "jobs.md §§ 4, 5.1"})
    cold: bool = Field(default=False, description="a job's start alone: launched with `--cold`, so it runs every "
                                                  "stage anew, its finished ones included",
                       json_schema_extra={"doc": "jobs.md §§ 4.2, 5.5"})

    def address(self) -> RunJob | None:
        """Where to ask whether it still goes: its process on its host; none where it names none."""
        if self.pid is None or self.start is None or self.boot is None:
            return None
        return RunJob(host=self.host, pid=self.pid, start=self.start, boot=self.boot)

    @property
    def told(self) -> int | None:
        """The wall it was told, in seconds; none where it names none."""
        return int(self.wall) if self.wall and self.wall.isdigit() else None

    @property
    def walled(self) -> datetime | None:
        """The moment its wall passes, counted from its start: its time and the wall it was told — a
        job's start, read where its process cannot be asked (jobs.md § 5.1, rule 4); none where it was
        told none, or its time is no moment."""
        began = clock.from_stamp(self.time)
        return began + timedelta(seconds=self.told) if began is not None and self.told is not None else None


class JobEnded(schema.Model):
    """`end-NNN.json`, a job's end record, written once by `job.sh`'s exit trap as one start of the job
    ends, named by that start's number (jobs.md §§ 4.2, 5.1): when, the status it exited with, and the
    stop signal that ended it. It names no stage. Read or not, it says the job ended."""

    time: str = Field(description="when the job ended")
    status: int = Field(description="the status job.sh exited with, or that of a line of its own that failed under "
                                    "strict mode")
    signal: str | None = Field(default=None, description="the stop signal that ended it, by its name, such as `TERM`; "
                                                         "null where none did")


class Gone(schema.Model):
    """A start found over with no end of its own, written once by the first reader that finds it so
    (jobs.md §§ 4.2, 5.1): a run's `gone.json`, the job's word, with no `ended.json`; a job's
    `gone-NNN.json`, its cut-off record, for a start with no end record, written on the job's own
    host."""

    time: str = Field(description="when it was asked")
    where: str = Field(description="the machine it was asked on")
    found: str = Field(description="what it found")


class Cancelled(schema.Model):
    """`cancel.json`, written by `job cancel` once its signal was sent (jobs.md § 5.4)."""

    time: str = Field(description="when the signal was sent")


#: `ended.json`, written by the run script: how the command ended, or why the script stopped before
#: its end — never on a stop signal — its reason a code and its sentence (jobs.md §§ 4, 5.1), in the
#: shape of the stage programs' document it is, which the one reader of "finished" reads too.
RunEnded = document(ENDED)
#: Each record a run's facts read that its run script and its readers write, by its role in the
#: catalogue: its model.
RECORDS: dict[str, type[schema.Model]] = {"started": RunStarted, "ended": RunEnded, "gone": Gone, "cancel": Cancelled}
#: `progress.json`, where a solve is, written by its monitor (jobs.md § 4.3): in the shape of the stage
#: programs' document it is.
RunProgress = document(PROGRESS)
#: Each record a stage's check writes, the verdict of the program its request runs before its
#: command, and its monitor's record, by the stage programs' document it holds — named there once,
#: `documents.RECORDS` — its file the one the catalogue says holds it (jobs.md § 5.1): its model.
CHECKS: dict[str, type[schema.Model]] = {CHECKED: document(CHECKED), OUTPUTS: document(OUTPUTS), BEFORE: document(BEFORE),
                                         PROGRESS: RunProgress}


def write(file: Path, record: schema.Model) -> Path:
    """A record, written whole by its one writer."""
    return persist.write_json(file, record.model_dump(mode="json", by_alias=True))


def request_of(ctx: Context, folder: Path) -> JobRequest:
    """A request — a stage folder's, a job folder's, a run's own copy — by the one reader, its names
    held to the catalogue's (jobs.md § 2); a `DefinitionError` when it does not load."""
    return schema.load_toml(folder / layout.read_once(ctx).name("request"), JobRequest, context(layout.reserved(ctx)))


# ------------------------------------------------------------------ a stage folder's runs

def runs(ctx: Context, folder: Path) -> list[Path]:
    """Every run of the folder, oldest first; the folder, looked at for whether it is there, added to
    what the read rests on (api.md § 2.4)."""
    reading.looked(folder)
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


# ------------------------------------------------------------------ a job going (jobs.md §§ 4.2, 5.1)

@dataclass(frozen=True)
class Going:
    """A job's start, as the one test of a job going read it: its folder; its newest start record's
    file, and the record where it reads — neither for a launch whose start record is not written yet;
    whether the job still goes — True, False, or None where it was started on another host and has
    no end record or cut-off record, its wall not passed, which cannot be asked from here (jobs.md
    §§ 5.1, 5.4); whether that
    start has ended by its own end record or its cut-off record; what writing its cut-off record met,
    where it could not be written, to be said; and the process it was asked by: its start record's
    address, or, before that is written, the launch's."""

    folder: Path
    file: Path | None
    started: RunStarted | None
    going: bool | None
    ended: bool = False
    asked: str | None = None
    job: RunJob | None = None

    @property
    def holds(self) -> bool:
        """Whether the job holds its stages: it goes, or was started on another host and may."""
        return self.going is not False

    @property
    def cold(self) -> bool:
        """Whether the start going was launched with `--cold`, which runs its finished stages again."""
        return self.started is not None and self.started.cold


def starts(ctx: Context, folder: Path) -> list[Path]:
    """Every start record of the job folder ``folder``, by its number, oldest first; none where it has
    none — the folder listed, and, looked at for whether it is there, added to what the read rests on
    (api.md § 2.4)."""
    files = layout.read_once(ctx)
    reading.looked(folder)
    found = [(n, p) for p in (folder.iterdir() if folder.is_dir() else ())
             if (n := files.number("start", p.name)) is not None]
    return [p for _, p in sorted(found)]


def newest_start(ctx: Context, folder: Path) -> Path | None:
    """The newest start record of the job folder ``folder``, by its number; none where it has none."""
    found = starts(ctx, folder)
    return found[-1] if found else None


def _ends(ctx: Context, start: Path) -> tuple[Path, Path]:
    """The two records that end the job's start ``start``, beside it, NNN its number: its end record,
    `end-NNN.json`, and its cut-off record, `gone-NNN.json` (jobs.md §§ 4.2, 5.1)."""
    files = layout.read_once(ctx)
    number = files.number("start", start.name)
    return start.parent / files.numbered("end", number), start.parent / files.numbered("job_gone", number)


def ended(ctx: Context, start: Path) -> bool:
    """Whether the job's start ``start`` has ended by its own records (jobs.md § 5.1, rule 1): its end
    record or its cut-off record — each opened by its name, there or not, so a read rests on it (api.md
    § 2.4); read or not, either says so."""
    end, cut = _ends(ctx, start)
    return schema.read_record(end, JobEnded).there or schema.read_record(cut, Gone).there


def job_going(ctx: Context, folder: Path, launch: RunJob | None = None) -> Going:
    """The one test of a job going (jobs.md § 5.1), wherever one is asked — a stage `in_job`, a job
    `running`, prep, `job cancel`, `job list`, and the jobs going under a folder: the job folder
    ``folder``'s newest start record, by its number, and that start's end record or cut-off record;
    and ``launch``, the process the address a launch wrote names, where one names this folder (§ 5.4).
    Until a start record names that process, the job goes by the address: its process asked on its
    host — gone, the start records answer — and one launched on another host may go. Past that, the
    first rule that holds answers: (1) the start has its end record or its cut-off record, read or not
    — the job has ended, and no process is asked; (2) no start record, or one that does not read —
    none goes; (3) started on this host — its process asked by its address, and, found gone with no
    end record, its cut-off record written once (`_gone`); (4) started on another host — it cannot be
    asked from here, and may go until its start plus its wall has passed: past it, it has ended, and
    nothing is written of it; before it, the read rests on that moment (api.md § 2.4)."""
    found = starts(ctx, folder)
    file = found[-1] if found else None
    held = schema.read_record(file, RunStarted) if file is not None else schema.Read(False)
    started = held.value if held.reads else None
    if launch is not None and not _names(found, started, launch):     # its start record not written yet
        if launch.host != dirs.host():
            return Going(folder, None, None, None, job=launch)
        if launch.identity().alive():
            return Going(folder, None, None, True, job=launch)
    if file is None:
        return Going(folder, None, None, False)
    address = started.address() if started is not None else None
    how = start_ended(ctx, file, started)
    if how is StartEnd.RECORD:
        return Going(folder, file, started, False, ended=True, job=address)
    if address is None:
        return Going(folder, file, started, False)
    if address.host != dirs.host():
        return Going(folder, file, started, False if how is StartEnd.WALL else None, job=address)
    if address.identity().alive():
        return Going(folder, file, started, True, job=address)
    end, cut = _ends(ctx, file)
    _, _, asked = _gone(folder, cut, (end,), address, ctx.now())
    return Going(folder, file, started, False, ended=True, asked=asked, job=address)


def _names(found: list[Path], newest: RunStarted | None, job: RunJob) -> bool:
    """Whether a start record of ``found``, oldest first, names the process ``job``, as a launch's
    address names it (jobs.md § 5.4): the newest, ``newest`` as read already, first."""
    if newest is not None and newest.address() == job:
        return True
    return any((held := schema.read_record(s, RunStarted)).reads and held.value.address() == job
               for s in reversed(found[:-1]))


def past_wall(ctx: Context, started: RunStarted) -> bool:
    """Whether a job's start, read where its process cannot be asked, has passed its stated wall
    (jobs.md § 5.1, rule 4): its start plus the wall its record holds is behind now. Before that
    moment the read rests on it (api.md § 2.4); a start with no wall never passes one."""
    at = started.walled
    if at is not None and ctx.now() > at:
        return True
    if at is not None:
        reading.until(at)
    return False


class StartEnd(Enum):
    """How a job's start has ended by what any host can read (jobs.md § 5.1, rules 1 and 4)."""

    RECORD = "its end record or its cut-off record"
    WALL = "started on another host, its stated wall passed"


def start_ended(ctx: Context, start: Path, started: RunStarted | None) -> StartEnd | None:
    """How the job's start ``start`` — ``started``, its record as read — has ended by what any host
    can read, the one test of a job going's rules 1 and 4 over one start (jobs.md § 5.1): by its end
    record or its cut-off record, read or not; or, started on another host, by its stated wall passed
    (`past_wall`). None while it may go, or must be asked on its own host. The test of a job going
    asks it of the job's newest start; a run read from another host, of the start it ran in (§ 5.2,
    rule 3). Read once in an invocation for each start."""
    def read() -> StartEnd | None:
        if ended(ctx, start):
            return StartEnd.RECORD
        if started is not None and started.host != dirs.host() and past_wall(ctx, started):
            return StartEnd.WALL
        return None
    return ctx.cached(f"job start ended {start.resolve()}", read)


def _gone(lock: Path, file: Path, ends: tuple[Path, ...], job: RunJob, now: datetime) -> tuple[Gone, bool, str | None]:
    """A start found over — its process ``job`` found gone on its own host, with no end of its own —
    written once as ``file``: a run's `gone.json`, the job's word, or a job's start's `gone-NNN.json`,
    its cut-off record (jobs.md §§ 4.2, 5.1). It is written under the lock of the folder ``lock``,
    taken for that write alone, unless ``file`` or one of ``ends`` — the run's `ended.json`, the
    start's end record — was written since, looked at again under the lock. The record; whether this
    look wrote it; and what the write could not do, in the message renderer's words (core.md § 12), to
    be said: the start has ended all the same."""
    gone = Gone(time=clock.stamp(now), where=dirs.host(), found=f"its process {job.pid} on {job.host} has ended")
    try:
        with subject_lock(subject(lock)):
            if any(p.exists() for p in (*ends, file)):
                return gone, False, None
            write(file, gone)
            return gone, True, None
    except Busy as exc:
        why = exc.sentence
    except OSError as exc:
        why = Sentence.plain(exc.strerror or str(exc))
    return gone, False, str(say("{file} is not written: {why}", file=file, why=why))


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
    records: dict[str, schema.Read] = field(default_factory=dict)
    request: JobRequest | None = None         # its own copy of its request, read once; none where it does not read
    prepared: schema.Read = field(default_factory=lambda: schema.Read(False))   # its copy of prepared.json
    closed: bool = False                      # the monitor's closing record is in monitor.log
    newest_write: float | None = None         # its newest own write, in seconds since the epoch
    asked: str | None = None                  # what asking for the job's word met that could not be written
    stage_job: str | None = None              # its job folder as its stage folder names it, where its own copy names none
    job_ended: StartEnd | None = None         # started on another host, how the start of its job it ran in ended

    def __getitem__(self, role: str) -> schema.Read:
        return self.records[role]

    @property
    def check_stated(self) -> bool:
        """Its own request states a check — or does not read, which cannot say it states none."""
        return self.request is None or self.request.check is not None

    @property
    def outputs_exact(self) -> bool:
        """Its `outputs.json` reads and records exactly the outputs its own request lists, a folder by
        the files under it, one at least — by the one reader of "finished"'s own rule of it
        (`finished.exactly`; jobs.md § 5.2, rule 1); false where either does not read."""
        held = self[OUTPUTS]
        return self.request is not None and held.reads and \
            finished.exactly(finished.of_sets(self.request.outputs, self.request.sets), held.value.files)

    @property
    def finished(self) -> bool:
        """Whether the run finished, by the one reader of "finished" over its records as read here
        (jobs.md § 5.2): what every reader of femkit asks of a run, and nothing else."""
        def plain(role: str) -> dict | None:
            held = self[role]
            return held.value.model_dump(mode="json", by_alias=True) if held.reads else None

        if self.request is None:
            return False
        return finished.holds(self.request.model_dump(mode="json"), plain("ended"), plain(CHECKED), plain(OUTPUTS))

    @property
    def started(self) -> RunStarted | None:
        return self["started"].value

    @property
    def going(self) -> bool:
        """Whether the run has started and not ended, by its own records: `started.json` there, neither
        `ended.json` nor the job's word — its `gone.json`, or, read from another host, the start of its
        job it ran in ended (`job_ended`) — and its wall not passed (`wall_passed`): a run started by
        hand with `bash run.sh` among them (api.md § 2.3; jobs.md §§ 5.1, 5.2, rules 3 and 5)."""
        return (self["started"].there and not self["ended"].there and not self["gone"].there
                and self.job_ended is None and not self.wall_passed)

    @property
    def wall_at(self) -> datetime | None:
        """The moment its wall passes: its newest own write, and the wall it was told after it (jobs.md
        § 5.2, rule 5); none where it was told none, or wrote nothing of its own."""
        held = self.started
        seconds = held.told if held is not None else None
        if seconds is None or self.newest_write is None:
            return None
        return datetime.fromtimestamp(self.newest_write + seconds, timezone.utc)

    @property
    def wall_passed(self) -> bool:
        """Started with a wall, and its newest own write older than that wall (jobs.md § 5.2, rule
        5): a job cannot run past it, so a run silent that long is over."""
        at = self.wall_at
        return at is not None and self.now > at

    @property
    def job(self) -> str | None:
        """The job folder that holds the run's stage, by its full path, as the run's own copy of
        `prepared.json` names it, from the stage folder — or, for a run stopped before its opener
        copied that record, as its stage folder's names it (`stage_job`); none where neither names one
        (jobs.md §§ 3, step 7; 4.1)."""
        held = self.prepared
        return str((self.run.parent / held.value.job).resolve()) if held.reads and held.value.job else self.stage_job


BINDING = states.Binding("run", {
    "ended_ok": lambda f: f["ended"].reads and f["ended"].value.status == 0,
    "ended_not_ok": lambda f: f["ended"].there and not (f["ended"].reads and f["ended"].value.status == 0),
    "checked_passed": lambda f: f[CHECKED].reads and f[CHECKED].value.passed,
    "checked_not_passed": lambda f: f[CHECKED].there and not (f[CHECKED].reads and f[CHECKED].value.passed),
    "checked": lambda f: f[CHECKED].there,
    "check_stated": lambda f: f.check_stated,
    "outputs_exact": lambda f: f.outputs_exact,
    "job_over": lambda f: f["gone"].there or f.job_ended is not None,
    "monitor_closed": lambda f: f.closed,
    "wall_passed": lambda f: f.wall_passed,
}, values={"dir": lambda f: str(f.run.parent), "job": lambda f: f.job},   # its stage folder; the job holding it
   reads=frozenset({"running", "finished", "failed"}),
   drawn=True)


def machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/run.toml` declares, bound to these facts (jobs.md § 5.2)."""
    return catalogue.machine(ctx, BINDING)


def _records(files: layout.RunCatalogue, run: Path) -> dict[str, schema.Read]:
    return {**{role: schema.read_record(run / files.name(role), model) for role, model in RECORDS.items()},
            **{kind: schema.read_record(run / files.record(kind), model) for kind, model in CHECKS.items()}}


def _request(ctx: Context, run: Path) -> JobRequest | None:
    """A run's own copy of its request, by the one reader; none where it does not read."""
    try:
        return request_of(ctx, run)
    except schema.DefinitionError:
        return None


def _closed(files: layout.RunCatalogue, run: Path) -> bool:
    held = persist.read_text(run / files.name("monitor_log"))
    return held is not None and any(CLOSED in line for line in held.splitlines())


def _newest_write(files: layout.RunCatalogue, run: Path) -> float | None:
    """The newest of the run's own writes, each by its name in the catalogue (jobs.md § 5.2, rule 5):
    each file looked at where it lies, the run's folder never listed — and, looked at without being
    opened, added to what the read rests on (api.md § 2.4)."""
    times = []
    for name in files.own():
        reading.looked(run / name)
        if (run / name).is_file():
            times.append((run / name).stat().st_mtime)
    return max(times) if times else None


def facts(ctx: Context, run: Path, here: str, now: datetime) -> RunFacts:
    """What is observed of ``run`` from its files alone, each read once."""
    files = layout.read_once(ctx)
    f = RunFacts(run=run, here=here, now=now, files=files, records=_records(files, run), request=_request(ctx, run),
                 prepared=schema.read_record(run / files.name("prepared"), folders.Prepared),
                 closed=_closed(files, run), newest_write=_newest_write(files, run))
    if not (f.prepared.reads and f.prepared.value.job):       # stopped before its opener copied it (§ 4.1)
        stage = schema.read_record(run.parent / files.name("prepared"), folders.Prepared)
        f.stage_job = str((run.parent / stage.value.job).resolve()) if stage.reads and stage.value.job else None
    held, job = f.started, f.job
    if held is not None and held.host != here and held.job_start is not None and job is not None:
        start = Path(job) / files.numbered("start", held.job_start)                       # § 5.2, rule 3
        f.job_ended = start_ended(ctx, start, schema.read_record(start, RunStarted).value)
    return f


def ask(ctx: Context, f: RunFacts) -> RunFacts:
    """The job's word, asked once and written once (jobs.md § 5.1): for a run with no `ended.json`
    and no word yet, started on this host, whether it still goes, by its start record's address; a
    run found over is written into as `gone.json`, under its stage folder's lock taken for that
    write alone (`_gone`). What the write could not do is kept, to be said; the word holds all the
    same."""
    started_ = f.started
    job = started_.address() if started_ is not None else None
    if f["ended"].there or f["gone"].there or job is None or job.host != f.here:
        return f
    if job.identity().alive():
        return f
    gone, written, f.asked = _gone(f.run.parent, f.run / f.files.name("gone"), (f.run / f.files.name("ended"),),
                                   job, f.now)
    if f.asked is None and not written:
        return facts(ctx, f.run, f.here, f.now)                # it ended meanwhile: its records as they are now
    return _with_word(f, gone)


def _with_word(f: RunFacts, gone: Gone) -> RunFacts:
    """The facts, with the job's word held as read: as written, or as it could not be written."""
    return replace(f, records={**f.records, "gone": schema.Read(True, gone)})


@dataclass(frozen=True)
class RunSeen:
    """One run as every reader shows it: its state, its card's word for it, its words, whether it
    finished, by the one reader of "finished", whether it goes, and, for a loop, its count."""

    run: Path
    state: Enum
    words: str
    facts: RunFacts
    shows: str = ""     # its state's word, as its card shows it, by the machine it was observed by (web.md § 7.6)
    sets: dict[str, int] = field(default_factory=dict)   # a loop's count: how many, and of each word
    running: bool = False                                # whether its state is running (jobs.md § 5.2)

    @property
    def progress(self) -> schema.Model | None:
        """Where a solve is or got to, its monitor's record as it reads (jobs.md § 4.3); none where its
        monitor wrote none, or it does not read."""
        held = self.facts[PROGRESS]
        return held.value if held.reads else None

    @property
    def finished(self) -> bool:
        return self.facts.finished


def observe(ctx: Context, run: Path) -> RunSeen:
    """A run's state and its words, its records read once and the job's word asked and written once
    (jobs.md §§ 5.1, 5.2) — for a loop, its count among them (`count`, § 5.6). The opened run
    folder asks it once for each run, and holds what it saw."""
    f = ask(ctx, facts(ctx, run, dirs.host(), ctx.now()))
    if f.going and f.wall_at is not None:
        reading.until(f.wall_at)              # past it, rule 5 holds by the clock alone (api.md § 2.4)
    m = machine(ctx)
    state = m.observe(f)
    running = state is m.states.running
    counted = count(ctx, f, over=not running)
    said = words(f, state, m)
    if counted:
        said = "; ".join(filter(None, [said, str(counted_said(counted))]))
    return RunSeen(run=run, state=state, words=said, facts=f, shows=m.word(state) or "", sets=counted, running=running)


# ------------------------------------------------------------------ a set of a loop (jobs.md § 5.6)

@dataclass(frozen=True)
class SetFacts:
    """What is observed of one set of a loop, in its folder of the run (jobs.md § 5.6): whether it
    passed, ended not ok, ended and started — for a run of sets, by its records, as any run's; for a
    loop the engine runs, by its run-status record, or, where the run's check has not written it, by
    its messages (`set_facts`) — and whether the run it lies in is over (§ 5.2)."""

    passed: bool
    ended_not_ok: bool
    ended: bool
    started: bool
    run_over: bool = False


SET = states.Binding("set", {
    "passed": lambda f: f.passed,
    "ended_not_ok": lambda f: f.ended_not_ok,
    "ended": lambda f: f.ended,
    "started": lambda f: f.started,
    "run_over": lambda f: f.run_over,
}, reads=frozenset({"done", "failed", "not_done", "running", "not_run"}))


def set_machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/set.toml` declares, bound to these facts (jobs.md § 5.6)."""
    return catalogue.machine(ctx, SET)


def set_facts(ctx: Context, folder: Path, request: JobRequest | None = None, over: bool = False) -> SetFacts:
    """What is observed of the set whose folder of the run is ``folder``, of the run whose request is
    ``request``, over where ``over`` (jobs.md § 5.6): for a run of sets, it passed where it ran,
    exiting 0, and its check passed, its outputs recorded; it ended not ok where its `ended.json`
    holds another status, or does not read; it ended where that is there, and started where its
    `started.json` is. For a loop the engine runs, by its run-status record where the run's check
    wrote it: it passed where the record does not say the set failed, ended not ok where it says so or
    does not read; else by its messages, through the request's parser's reading pass
    (`set_reading`): passed where they reached their end without an error, ended not ok where they
    hold an error or do not read, ended where either, started where they are there."""
    files = layout.read_once(ctx)
    if request is not None and request.loop == OWN_LOOP:
        held = run_status(ctx, folder)
        if held.there:
            passed = held.reads and held.value.outcome != parsing.FAILED
            return SetFacts(passed=passed, ended_not_ok=not passed, ended=True, started=True, run_over=over)
        messages = folder / files.name("messages")
        reading.looked(messages)
        if not messages.is_file():
            return SetFacts(passed=False, ended_not_ok=False, ended=False, started=False, run_over=over)
        found = set_reading(ctx, request, folder, files)
        return SetFacts(passed=found.ended_well, ended_not_ok=found.ended and not found.ended_well, ended=found.ended,
                        started=True, run_over=over)
    r = _records(files, folder)
    ran = r["ended"].reads and r["ended"].value.status == 0
    return SetFacts(passed=ran and r[CHECKED].reads and r[CHECKED].value.passed and r[OUTPUTS].reads,
                    ended_not_ok=r["ended"].there and not ran, ended=r["ended"].there, started=r["started"].there,
                    run_over=over)


def set_reading(ctx: Context, request: JobRequest, folder: Path, files: layout.RunCatalogue) -> parsing.Reading:
    """A set of a loop the engine runs as far as its log and its messages go, by the reading pass of the
    parser the run's request names, the monitor's, read through the one reading of a folder
    (`parsing.reading_of`; models.md § 9.1; jobs.md § 5.6). A parser no engine declares reads no end."""
    engine = next((e for e in catalogue.engines(ctx).values() if e.parser.path == request.parser), None)
    if engine is None:
        return parsing.Reading()
    text = [persist.read_bytes(folder / files.name(role)) for role in ("log", "messages")]
    log, messages = (b.decode("utf-8", "replace") if b is not None else None for b in text)
    return parsing.reading_of(engine.parser_module, log or "", messages)


def set_word(ctx: Context, folder: Path, request: JobRequest | None = None, over: bool = False) -> Enum:
    """A set's state, by `set.toml`'s rows over what is observed of it in its folder ``folder``, of the
    run whose request is ``request``, over where ``over`` (`set_facts`; jobs.md § 5.6): the state a
    person reads as its word."""
    return set_machine(ctx).observe(set_facts(ctx, folder, request, over))


def run_status(ctx: Context, run: Path) -> schema.Read:
    """A solve's run-status record in its run, or in a set's folder of it, read by its one model
    (models.md § 9.1): the artifact type `stages.toml` declares it by, `status`."""
    file = catalogue.artifacts(ctx)[catalogue.stages(ctx).status].file
    return schema.read_record(run / file, document(STATUS))


def count(ctx: Context, f: RunFacts, over: bool = False) -> dict[str, int]:
    """A loop's count (jobs.md § 5.6), from its run's facts ``f``, the run over where ``over``: how many
    sets, how many are done, how many of those were taken over, and how many have each other word,
    each word where a set has it — every set's word by `set.toml`'s rows (`set_word`), whichever way
    its loop runs; none for a run that runs no loop."""
    run, names = f.run, f.request.sets if f.request is not None else None
    if not names:
        return {}
    m, files = set_machine(ctx), layout.read_once(ctx)
    index = schema.read_record(run / files.record(SETS), document(SETS))
    taken = {s.name for s in index.value.sets if s.taken_from} if index.reads else set()
    held = [set_word(ctx, run / n, f.request, over) for n in names]
    done = m.states.done
    out = {IN_ALL: len(names), str(spoken(done.value)): held.count(done)}
    taken_done = len(taken & {n for n, w in zip(names, held) if w is done})
    if taken_done:
        out["taken over"] = taken_done
    return out | {str(spoken(w.value)): held.count(w) for w in m.states if w is not done and held.count(w)}


def words(f: RunFacts, state: Enum, m: states.Machine) -> str:
    """What a person reads beside a run's state (jobs.md § 5.2): for `running`, the moment it last
    wrote, never how long ago, so an answer held stays true until it writes again; for `finished`,
    each warning its check recorded beside it — a solve that did not converge, `not-converged` (§ 2);
    for `failed`, the evidence that says so — how it ended, its verdict, the job's word, the monitor's
    closing record — with *cancelled* where its records say so."""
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


def held_sentence(held: schema.Model) -> Sentence:
    """A sentence a stage's program wrote into a record of its run (`documents.SENTENCE`), as its
    model reads it, back whole: its template and its values (core.md § 12)."""
    return Sentence.of(held.model_dump(by_alias=True))


def _said(reason: schema.Model | None) -> Sentence:
    """A verdict's reason, a code and its sentence (`documents.CODED`), as a person reads it: its
    sentence whole; none given said so."""
    return held_sentence(reason.sentence) if reason is not None else say("no reason given")


def _running(f: RunFacts) -> str:
    """A running run's words: the moment it last wrote, a moment to the second, as femkit writes one,
    formed by the message renderer by its type (core.md §§ 1, 12); for a solve, where it is, from its
    monitor's record, in the documents' words (jobs.md §§ 4.3, 5.2, rule 6)."""
    said = "running"
    if f.newest_write is not None:
        wrote = datetime.fromtimestamp(f.newest_write, timezone.utc).replace(microsecond=0)
        said = str(say("running, last wrote at {moment}", moment=wrote))
    if (held := f[PROGRESS]).reads:
        said += f"; {progress_said(held.value.model_dump(mode='json'))}"
    started_ = f.started
    if started_ is not None and started_.host != f.here:
        said += f"; started on {started_.host}: ask on that machine"
    return said


def _failed(f: RunFacts) -> list[str]:
    """The evidence that a run failed, in the order of evidence: how it ended; the verdict of what ran
    before its command, where that stopped it (jobs.md § 2, `before`); its check's verdict."""
    out: list[str] = []
    ended, before, checked = f["ended"], f[BEFORE], f[CHECKED]
    if ended.there and not ended.reads:
        out.append(f"{f.files.name('ended')} {ended.problem}")
    elif ended.reads:
        e = ended.value
        out.append(f"exit {e.status}" + (f": {held_sentence(e.reason.sentence)}" if e.reason else ""))
    if before.there and not before.reads:
        out.append(f"{f.files.record(BEFORE)} {before.problem}")
    elif before.reads and not before.value.passed:
        out.append(str(say("what ran before its command did not hold: {reason}", reason=_said(before.value.reason))))
    if checked.there and not checked.reads:
        out.append(f"{f.files.record(CHECKED)} {checked.problem}")
    elif checked.reads and not checked.value.passed:
        out.append(str(say("its check did not hold: {reason}", reason=_said(checked.value.reason))))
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
    elif f.job_ended is not None:
        said = {StartEnd.RECORD: "its job ended", StartEnd.WALL: "its job's time limit passed"}
        out.append(f"{early}: {said[f.job_ended]}")
    elif f.closed:
        out.append(f"{early}: no exit recorded")
    else:
        out.append(f"{early}: nothing was written for longer than its time limit")
    if cancelled:
        out.append("cancelled")
    return out


def shared_file(ctx: Context, run: Path) -> Path:
    """Where a run's record of what it shared lies, `shared.json`, by the run's layout (jobs.md § 5.1):
    what `shared` reads, and what a finding names where it does not read."""
    return run / layout.read_once(ctx).record(SHARED)


def shared(ctx: Context, run: Path) -> schema.Read:
    """A run's record of what it shared, `shared.json` — each share, the run it was read in and how
    that run was found — read by its one model through the run door (jobs.md § 5.1): there or not,
    and why it does not read."""
    return schema.read_record(shared_file(ctx, run), document(SHARED))


def came_from(run: Path, share: Any) -> tuple[Path, Path]:
    """Where a share of ``run``'s record of what it shared came from (jobs.md § 5.1): the run it was
    read in, by its full path — its `run`, by its path from ``run`` — and its file there. The one
    reading of a share's source: `case show` says it in words (`flow.read_in_words`), and `result
    compare` reads a side's mesh report by it (models.md § 11.1)."""
    source = (run / share.run).resolve()
    return source, source / share.file


def output(run: Path, name: str) -> Path:
    """Where the output ``name`` a request lists lies in ``run``, by its name there (jobs.md § 2)."""
    return run / name
