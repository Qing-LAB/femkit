"""A stage's state, and a job's (jobs.md § 5.5): observed, never stored, by the rules
`femkit/data/states/stage.toml` and `job.toml` declare over the facts gathered and named here.

**A stage** in one machine's run folder: its own states first — a job going holds it, its newest
run did not finish or the job was launched `--cold`, and it has not started its run (`in_job`); a
stage it takes from, in another job, has no finished newest run (`waits`); no `prepared.json` that
reads (`prepared`); no run (`ran`); its newest run finished, and prep refreshed its programs since
(`refreshed`, jobs.md § 3) — and past them its newest run's state, as the run door observes it (`runs.observe`, § 5.2), with that table's actions and
words: `stage.toml` is past `run` (core.md § 7), and the facts handed it are the newest run's. A job
going is asked through the job's word, by the job's newest start record (`going`, § 5.1). A
stage's facts are gathered from its folder alone — its request names what it takes from, its
`prepared.json` the job that holds it — or, for a stage with no folder yet, from what the design
layer derives (`observe`'s ``takes_from``).

What `study prep` does to a stage is the stage table's own `[tasks]`, each with its sentence
(`said`): `WRITE` its folder, `PREPARE` it, `USE` it, `REFRESH` its programs, `LEAVE` it to the job
going that holds it —
the tasks `[does]` gives its state, each where its guard holds over its facts, prep's `changed`
among them. A stage's values — its project, study, machine and engine — are read from its facts;
a waiting stage's next steps are the stage it waits on's (`[next_from.waiting]`, `source`); a stage
prepared and not run, its job's — the next steps of the first stage of its job, before it, that has
not finished (`[next_from.not_run]`, `ahead`), and, where it is that first stage, its job's launch —
so it never offers a launch its job refuses (§ 5.5, row 5).

**A job**: going, by its newest start record (`going`); every stage of it finished (`all_finished`);
past them, the state of its first stage, in its order, that has not finished — `job.toml` is past
`stage`, its facts that stage's. `job launch` asks its table what a launch does there (§ 5): a
launch is allowed where the state allows it, and refused in the state's own words otherwise.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from pathlib import Path
from typing import Iterable, Sequence

from femkit.core import persist, states
from femkit.core.operations import Context
from femkit.core.schema import DefinitionError
from femkit.definitions import catalogue
from femkit.jobs import addresses, folders, layout, record, runs
from femkit.models import cases
from femkit.projects import door, state as project_state
from femkit.jobs.request import JobRequest
from femkit.jobs.runs import RunStarted

#: What `study prep` does to a stage that the code does by name, as the stage table's `[tasks]`
#: names them (jobs.md § 5.5): write its folder, prepare it, use it, refresh its programs, leave it to
#: its job — each checked when the table loads.
WRITE, PREPARE, USE, REFRESH, LEAVE = "write", "prepare", "use", "refresh", "leave"
#: The subject a waiting stage's next steps are read from, as the stage table names it
#: (`[next_from.waiting]`): the stage it waits on.
SOURCE = "source"
#: The subject a stage prepared and not run takes its next steps from, as the stage table names it
#: (`[next_from.not_run]`): the first stage of its job, before it, that has not finished — whose
#: next steps are its job's (jobs.md § 5.5, row 5).
AHEAD = "ahead"
#: The action of a job's or a stage's state that allows its job launched (jobs.md § 5); the action
#: of a job's state that allows it launched with `--cold` alone, every stage anew (§ 5); and a job's
#: status, which `job list` gives a job waited on, stopped at its terminal (§ 5.4).
LAUNCH, COLD, STATUS = "launch", "cold", "status"


# ------------------------------------------------------------------ a job going (jobs.md §§ 4.2, 5.1)

@dataclass(frozen=True)
class Going:
    """A job's newest start record, as read: its file, the record where it reads, and whether the job
    still goes — True, False, or None where it was started on another host, which cannot be asked
    from here (jobs.md § 5.4)."""

    folder: Path
    file: Path | None
    started: RunStarted | None
    going: bool | None

    @property
    def holds(self) -> bool:
        """Whether the job holds its stages: it goes, or was started on another host and may."""
        return self.going is not False

    @property
    def cold(self) -> bool:
        """Whether the start going was launched with `--cold`, which runs its finished stages again."""
        return self.started is not None and self.started.cold


def newest_start(ctx: Context, folder: Path) -> Path | None:
    """The newest start record of the job folder ``folder``, by its number; none where it has none."""
    files = layout.read_once(ctx)
    found = [(n, p) for p in (folder.iterdir() if folder.is_dir() else ())
             if (n := files.number("start", p.name)) is not None]
    return max(found)[1] if found else None


def going(ctx: Context, folder: Path) -> Going:
    """Whether the job in ``folder`` still goes (jobs.md § 5.1, the job's word): its newest start
    record's address asked — a job here by its process (host, process ID, start time, boot ID); one
    started on another host cannot be asked from here, and holds what it holds. The one test of a job
    going, wherever one is asked: a stage `in_job`, a job `running`, `job cancel`, and whether a job
    goes under a folder (`under`). A start record that does not read names no job going."""
    file = newest_start(ctx, folder)
    held = persist.read_record(file, RunStarted) if file is not None else None
    if held is None or not held.reads:
        return Going(folder, file, None, False)
    started: RunStarted = held.value
    address = started.address()
    if address is None:
        return Going(folder, file, started, False)
    if address.host != record.host_identity():
        return Going(folder, file, started, None)
    return Going(folder, file, started, address.identity().alive())


def under(ctx: Context, top: Path) -> list[Going]:
    """Each job going under the folder ``top`` — a project, a demo — started by `job launch` or by
    hand, one started on another host among them, which cannot be asked from here: the newest start
    record of each job folder under it, read by the job's word (`going`). The one containment test
    (jobs.md § 5.4): what a project folder's `in_job`, a rename and a save's impact read."""
    files = layout.read_once(ctx)
    name = files.name("job_script")
    found = sorted({p.parent for p in Path(top).rglob(name)}) if Path(top).is_dir() else []
    return [g for g in (going(ctx, f) for f in found) if g.holds]


# ------------------------------------------------------------------ a stage (jobs.md § 5.5)

@dataclass(frozen=True)
class StageFacts:
    """What is observed of one stage in one machine's run folder: its study's project, its study and
    the machine — what its next steps take — the engines that can solve its study, which its prep
    may name, where they are told, and the engine whose stage it is; its folder and whether it is
    there; how a refusal names it; the job folder that holds it; whether its `prepared.json` reads;
    its newest run's facts, the job's word asked; each stage it takes from, in another job, that has
    no finished newest run; the first stage of its job, before it, that has not finished (`ahead`);
    whether a job going holds it and has not started its run; whether prep refreshed its programs
    since its newest run finished; and, as `study prep` observes it, whether its prepared files
    differ from those prep writes."""

    project: str | None
    study: str | None
    machine: str | None
    folder: Path
    there: bool
    stage: str
    job: Path | None = None
    prepared: bool = False
    newest: runs.RunSeen | None = None
    waits_on: tuple["Seen", ...] = ()
    ahead: "Seen | None" = None
    in_job: bool = False
    refreshed: bool = False
    changed: bool = True
    engines: tuple[str, ...] | None = None
    engine: str | None = None


@dataclass(frozen=True)
class Seen:
    """One stage observed: its address, its facts and its state — its own, or its newest run's."""

    address: str
    facts: StageFacts
    state: Enum


BINDING = states.Binding("stage", {
    "in_job": lambda f: f.in_job,
    "waits": lambda f: bool(f.waits_on),
    "prepared": lambda f: f.prepared,
    "ran": lambda f: f.newest is not None,
    "refreshed": lambda f: f.refreshed,
    "folder": lambda f: f.there,
    "changed": lambda f: f.changed,
}, values={"project": lambda f: f.project, "study": lambda f: f.study, "machine": lambda f: f.machine,
           "engine": lambda f: f.engine, "job": lambda f: str(f.job) if f.job is not None else None,
           "stage": lambda f: f.stage, "source": lambda f: f.waits_on[0].address if f.waits_on else None},
   choices={"engine": lambda f: f.engines}, reads=frozenset({"in_job", "waiting", "to_prep", "not_run"}),
   acts=frozenset({LAUNCH}), tasks=frozenset({WRITE, PREPARE, USE, REFRESH, LEAVE}), drawn=True,
   past=runs.BINDING, hands=lambda f: f.newest.facts,
   subjects={SOURCE: lambda f: f.waits_on[0].facts if f.waits_on else None,
             AHEAD: lambda f: f.ahead.facts if f.ahead is not None else None})


def machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/stage.toml` declares, bound to these facts (jobs.md § 5.5)."""
    return catalogue.machine(ctx, BINDING)


def finished(ctx: Context, seen: Seen) -> bool:
    """Whether a stage's newest run finished, by the one reader of "finished" (jobs.md § 5.2): what a
    stage taking from it waits on, and what a job keeps."""
    newest = seen.facts.newest
    return newest is not None and runs.finished(ctx, newest.run)


def holder(ctx: Context, folder: Path) -> Path | None:
    """The job folder that holds the stage in ``folder``, as its `prepared.json` names it (jobs.md
    § 3, step 7); none where it names none."""
    held = folders.prepared(ctx, folder)
    return folders.at(folder, held.value.job) if held.reads and held.value.job else None


def held_by(ctx: Context, job: Path | None, newest: runs.RunSeen | None) -> bool:
    """Whether a job going holds a stage and has not started its run (jobs.md § 5.5, row 1): the job
    ``job`` goes — or was started on another host and may — the stage's newest run, ``newest``, did
    not finish, or the job was launched `--cold`, which runs it again, and that run, if there is one,
    started before the job's newest start. A finished stage is kept, never held (§ 4.2)."""
    if job is None:
        return False
    g = going(ctx, job)
    if not g.holds or (newest is not None and not g.cold and runs.finished(ctx, newest.run)):
        return False
    started = newest.facts.started if newest is not None else None
    return started is None or g.started is None or started.time < g.started.time


def refreshed(ctx: Context, folder: Path, newest: runs.RunSeen | None) -> bool:
    """Whether the stage in ``folder`` was refreshed since its newest run, ``newest``, finished
    (jobs.md §§ 3, 5.5, row 6): that run finished, by the one reader of "finished", and its folder's
    `prepared.json` records femkit's programs at other serials than that run's copy of it — what a run
    of it would run, once its job is launched with `--cold`."""
    if newest is None or not runs.finished(ctx, newest.run):
        return False
    held, ran = folders.prepared(ctx, folder), folders.prepared(ctx, newest.run)
    if not (held.reads and ran.reads):
        return False
    return ({p: c.serial for p, c in held.value.copied.items()} != {p: c.serial for p, c in ran.value.copied.items()})


def observe(ctx: Context, address: str, folder: Path, *, project: str | None, study: str | None,
            machine: str | None, takes_from: Iterable[Seen] = (), engines: Sequence[str] | None = None,
            engine: str | None = None, job: Path | None = None) -> Seen:
    """A stage's facts and its state, by the stage table's rules (jobs.md § 5.5) — its newest run read
    through the run door, which writes a job's word it finds (§ 5.1) — given what is observed of each
    stage it takes from in another job, ``takes_from``, each it waits on until it finished; the job
    folder that holds it, ``job``, where its `prepared.json` names none yet; and the engines that can
    solve its study, ``engines``, where its next steps are offered."""
    there = folder.is_dir()
    newest = runs.newest(ctx, folder) if there else None
    held = holder(ctx, folder) if there else None
    job = held if held is not None else job
    f = StageFacts(project=project, study=study, machine=machine, folder=folder, there=there, stage=address,
                   job=job, prepared=there and folders.prepared(ctx, folder).reads, newest=newest,
                   waits_on=tuple(s for s in takes_from if not finished(ctx, s)),
                   ahead=ahead(ctx, folder, job) if there else None,
                   in_job=held_by(ctx, job, newest), refreshed=there and refreshed(ctx, folder, newest),
                   engines=tuple(engines) if engines is not None else None,
                   engine=engine)
    return Seen(address=address, facts=f, state=machine_of(ctx).observe(f))


machine_of = machine


def ahead(ctx: Context, folder: Path, job: Path | None) -> Seen | None:
    """The first stage of the job in ``job``, before the stage in ``folder`` in its order, whose newest
    run has not finished, observed from its folder alone — whose next steps are the job's, where the
    stage in ``folder`` is prepared and not run (jobs.md § 5.5, row 5); none where every stage before
    it finished, or its job's request does not read."""
    if job is None or not job.is_dir():
        return None
    try:
        req = runs.request_of(ctx, job)
    except DefinitionError:
        return None
    me = folder.resolve()
    for s in req.stages or ():
        other = folders.at(job, s)
        if other.resolve() == me:
            return None
        if runs.newest_finished(ctx, other) is None:
            return from_folder(ctx, other, req, job)
    return None


def next_steps(ctx: Context, seen: Seen) -> tuple:
    """A stage's next steps (jobs.md § 5.5): what its state allows — a waiting stage's, the stage it
    waits on's, as the table declares it."""
    return machine(ctx).next(seen.state, seen.facts)


def tasks(ctx: Context, seen: Seen, changed: bool) -> list[str]:
    """What `study prep` does to a stage (jobs.md § 5.5): the tasks the stage table's `[does]` gives
    its state, each where its guard holds over its facts as prep observes them — ``changed``, its
    prepared files differ from those prep writes, or are not there."""
    m = machine(ctx)
    return list(m.does(seen.state, replace(seen.facts, changed=changed)))


def said(ctx: Context, task: str) -> str:
    """What `study prep` does to a stage, ``task``, in the stage table's own sentence (§ 5.5)."""
    return machine(ctx).tasks[task]


# ------------------------------------------------------------------ a stage seen from its folder alone

def from_folder(ctx: Context, folder: Path, job: JobRequest | None = None, job_folder: Path | None = None,
                address: str | None = None, project: str | None = None, study: str | None = None,
                engine: str | None = None) -> Seen:
    """A stage observed from its folder alone, as `job status`, `job launch`, `job list` and `case show`
    read it: what it takes from is its request's shares, each stage it takes from in another job —
    one not among the stages of its job, ``job``, the request of the job folder ``job_folder``, or,
    given neither, of the job its `prepared.json` names — observed in turn; the machine its run
    folder's path names."""
    try:
        req = runs.request_of(ctx, folder)
    except DefinitionError:
        req = None
    if job_folder is None:
        job_folder = holder(ctx, folder) if folder.is_dir() else None
    if job is None and job_folder is not None:
        try:
            job = runs.request_of(ctx, job_folder)
        except DefinitionError:
            job = None
    own = {folders.at(job_folder, s).resolve() for s in job.stages} if job is not None and job.stages else set()
    others: list[Seen] = []
    for share in req.shares if req is not None else ():
        first = folders.at(folder, share.first)
        if first.resolve() in own or any(o.facts.folder == first for o in others):
            continue
        others.append(from_folder(ctx, first))
    at = door.stage_at(ctx, folder)
    return observe(ctx, address or label(ctx, folder), folder, project=project, study=study,
                   machine=at[0] if at is not None else None, takes_from=others, job=job_folder, engine=engine)


def label(ctx: Context, folder: Path) -> str:
    """How a stage folder is named where its address is not to hand: its kind and the first digits of
    its ID (`cases.short`), as the door reads them from its folder (`door.stage_at`), `mesh
    77b0c4d2e1f3…`; the folder's own name, for a folder that is no stage's."""
    at = door.stage_at(ctx, folder)
    return f"{at[1]} {cases.short(at[2])}…" if at is not None else folder.name


# ------------------------------------------------------------------ a job (jobs.md § 5.5)

@dataclass(frozen=True)
class JobFacts:
    """What is observed of one job: its folder and its name; its request; its newest start record and
    whether the job goes; each of its stages, in its order, observed; and the first of them that has
    not finished, whose facts the stage table reads past the job's own states."""

    folder: Path
    name: str
    request: JobRequest | None
    going: Going
    stages: tuple[Seen, ...]
    first: Seen | None

    @property
    def all_finished(self) -> bool:
        return self.request is not None and self.first is None


JOB = states.Binding("job", {
    "going": lambda f: f.going.holds,
    "all_finished": lambda f: f.all_finished,
}, values={"folder": lambda f: str(f.folder), "job": lambda f: f.name},
   reads=frozenset({"running", "finished"}), acts=frozenset({COLD, STATUS}), drawn=True,
   past=BINDING, hands=lambda f: f.first.facts if f.first is not None else None)


def job_machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/job.toml` declares, bound to these facts (jobs.md § 5.5)."""
    return catalogue.machine(ctx, JOB)


def job_facts(ctx: Context, folder: Path) -> JobFacts:
    """A job's facts, read from its folder alone: its request, its newest start record asked by the
    job's word, and each of its stages, observed from its folder (`from_folder`)."""
    try:
        req = runs.request_of(ctx, folder)
    except DefinitionError:
        req = None
    seen = tuple(from_folder(ctx, folders.at(folder, s), req, folder) for s in (req.stages or [])) if req else ()
    first = next((s for s in seen if not finished(ctx, s)), None)
    return JobFacts(folder=folder, name=req.name if req is not None else folder.name, request=req,
                    going=going(ctx, folder), stages=seen, first=first)


def observe_job(ctx: Context, folder: Path) -> tuple[JobFacts, Enum]:
    """A job's facts and its state (jobs.md § 5.5)."""
    f = job_facts(ctx, folder)
    return f, job_machine(ctx).observe(f)


# ------------------------------------------------------------------ what the design layer is handed

def for_projects() -> project_state.JobsAnswer:
    """The run layer's answers the projects domain is handed at femkit's start through the registry
    (framework.md § 7.1; jobs.md § 5.4): each job going under a folder, the one containment test
    (`under`), one started on another host with that host; the addresses of the jobs launched from
    this machine under a folder, by their IDs; and those addresses moved with it."""
    def going_in(ctx: Context, top: Path) -> list:
        return [project_state.JobIn(str(g.folder), None if g.going is not None else g.started.host,
                                    tuple(str(r) for r in runs_going(ctx, g.folder)))
                for g in under(ctx, top)]

    return project_state.JobsAnswer(going=going_in, under=lambda top: [a.id for a in addresses.under(top)],
                                    moved=addresses.moved)


def runs_going(ctx: Context, job: Path) -> list[Path]:
    """Each run of a job's stages that has started and not ended: the newest run of each of its
    stages holding `started.json` and no `ended.json`, from its files alone."""
    files = layout.read_once(ctx)
    try:
        req = runs.request_of(ctx, job)
    except DefinitionError:
        return []
    out = []
    for s in req.stages or ():
        found = runs.runs(ctx, folders.at(job, s))
        if found and (found[-1] / files.name("started")).exists() and not (found[-1] / files.name("ended")).exists():
            out.append(found[-1])
    return out

