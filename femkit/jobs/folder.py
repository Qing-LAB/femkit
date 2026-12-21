"""The opened run folder (jobs.md § 1; framework.md § 5): the run door, one object for each study's
run folder on one machine an invocation reads, held in its context (api.md § 2.4) — the run layer's
view, as the opened project is the design layer's.

It is opened from the opened project with a study and a machine (`opened`), at the run folder the
door forms, or from a folder alone (`of`), as the job commands name one and as a run folder copied
with no project is read: the machine then read from the folder's path, and the study known where a
project holds the folder. Opened either way, it is the same object. A study's run folders, one for
each machine whose run folder the layout's forms find, are `of_study`.

It finds its stage folders and its job folders by the layout's forms (`door.held_in`), and never
walks the project. It reads each request, each `stage.json`, each `prepared.json`, each copy of the
machine's record and each run once, when first asked — a run through the reader of one run,
`jobs/runs.py` — and holds each state once observed, in the one shape every view gives
(`states.Seen`; core.md § 7). It is the one gatherer of a stage's facts (jobs.md § 5.5): from the run
folder itself — the machine from its path, the job from the stage's `prepared.json`, the engine from
its `stage.json`, a stage keyed by none carrying the engine the command was asked, and whether the
study's held-back record holds it back, read once (workflow.md § 6) — or, for a stage
prep has not written yet, from the stage as the design layer derives it, placed where prep would
write it (`Placement`). Whether a job still goes is asked once for each job folder (`going`), of the
one test of a job going, in the reader of a run's and a job's records (`runs.job_going`): its newest
start and that start's end record or cut-off record, and a launch's address until its start record is
written — wherever one is asked: a stage `in_job`, a job `running`, prep, `job cancel`, and the jobs
going under a folder (`under`), found by the layout's job form in its `runs/` and in each old copy
under `replaced/`.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Sequence

from femkit.core import dirs, reading, states
from femkit.core.errors import Refusal
from femkit.core.operations import Context
from femkit.core.schema import DefinitionError, Read
from femkit.jobs import addresses, folders, layout, record, runs, stages
from femkit.jobs.request import JobRequest
from femkit.projects import door, location
from femkit.projects.addresses import Job, Stage
from femkit.projects.layout import read_once
from femkit.projects.state import JobIn, JobsAnswer
from femkit.core.issues import Issue
from femkit.workflow import held_back, identity


def _key(folder: Path) -> Path:
    """A folder as the run folder holds it, however it was named: its path, normalised."""
    return Path(os.path.normpath(folder))


# ------------------------------------------------------------------ a job going (jobs.md §§ 4.2, 5.1)

def going(ctx: Context, folder: Path) -> runs.Going:
    """Whether the job in ``folder`` still goes, by the one test of a job going in the reader of a
    run's and a job's records (`runs.job_going`; jobs.md § 5.1): its newest start and that start's end
    record or cut-off record, and the address the newest launch of it from this home wrote, which it
    goes by until its start record is written — asked once for each job folder in an invocation,
    however often it is asked: a stage `in_job`, a job `running`, prep, `job cancel`, and the jobs
    going under a folder (`under`). The addresses are read once in the invocation."""
    def asked() -> runs.Going:
        launch = addresses.of_folder(folder, ctx.cached("job addresses", addresses.listing))
        return runs.job_going(ctx, folder, launch.job if launch is not None else None)

    return ctx.cached(f"job going {Path(folder).resolve()}", asked)


def under(ctx: Context, top: Path) -> list[runs.Going]:
    """Each job going under the folder ``top`` — a project, a demo — started by `job launch` or by
    hand, one started on another host among them, whose newest start has no end record or cut-off
    record, its wall not passed, which cannot be asked from here: each job folder the layout's job
    form finds there, in its
    `runs/` and in each old copy under `replaced/` (`copies`), whatever study it names, by the one test
    of a job going (`going`) — one whose newest start has its end record holds nothing, on any host.
    The one containment test (jobs.md § 5.4): what a project folder's `in_job`, a rename and a save's
    impact read."""
    found = door.found_by(Path(top), read_once(ctx), "job", copies=True)["job"]
    return [g for g in (going(ctx, folder) for _, folder in sorted(found, key=lambda f: f[1])) if g.holds]


# ------------------------------------------------------------------ a stage placed by the design layer

@dataclass(frozen=True)
class Placement:
    """A stage as the design layer derives it, placed where prep would write it (framework.md § 7.1):
    its address, the engine its record names, the job folder prep would put it in, the folder of
    each stage it takes from in another job, and the environment its job uses of its tool's family
    (jobs.md § 1.3) — what a stage prep has not written yet is gathered from (jobs.md § 1); the
    folder of every stage it takes from, in any job; and, at prep alone, what
    prep's own match holds it back by and the other engines that can solve its case, in place of the
    held-back record prep writes (workflow.md § 6): none, read from that record."""

    address: str
    engine: str | None
    job: Path | None
    sources: tuple[Path, ...] = ()
    takes: tuple[Path, ...] = ()
    held_back: tuple | None = None
    solvers: tuple[str, ...] = ()
    environment: str | None = None


# ------------------------------------------------------------------ the opened run folder

@dataclass
class RunFolder:
    """One study's run folder on one machine, opened once in an invocation (jobs.md § 1): its folder,
    its machine, read from its path; its study and its project, where a project holds it; the engine
    the command was asked, which a stage keyed by none carries in its next steps; and everything it
    read and saw, each once."""

    ctx: Context
    folder: Path
    machine: str | None
    study: str | None
    project: str | None
    engine: str | None = None
    held_file: Path | None = None
    _held: dict[tuple[str, Path], Any] = field(default_factory=dict, repr=False)
    _found: dict[str, dict[tuple[str, ...], Path]] | None = field(default=None, repr=False)

    def _once(self, what: str, folder: Path, read: Callable[[], Any]) -> Any:
        key = (what, _key(folder))
        if key not in self._held:
            self._held[key] = read()
        return self._held[key]

    # what it holds, by the forms

    def found(self) -> dict[str, dict[tuple[str, ...], Path]]:
        if self._found is None:
            self._found = door.held_in(self.ctx, self.folder)
        return self._found

    def stages(self) -> dict[tuple[str, str], Path]:
        """Each stage folder it holds, by its kind and its ID, found by the layout's form."""
        return dict(self.found()["stage"])

    def jobs(self) -> dict[str, Path]:
        """Each job folder it holds, by its name, found by the layout's form."""
        return {name: f for (name,), f in self.found()["job"].items()}

    # each record, read once

    def request(self, folder: Path) -> JobRequest:
        """A stage's or a job's request, by the one reader (`runs.request_of`), read once; a
        `DefinitionError` where it does not load, as often as it is asked."""
        held = self._once("request", folder, lambda: _reading(lambda: runs.request_of(self.ctx, folder)))
        if isinstance(held, DefinitionError):
            raise held
        return held

    def asked(self, folder: Path) -> JobRequest | None:
        """A stage's or a job's request where it reads; none otherwise."""
        try:
            return self.request(folder)
        except DefinitionError:
            return None

    def record(self, folder: Path) -> Read:
        """A stage's record, `stage.json`, read once (workflow.md § 4)."""
        return self._once("record", folder, lambda: identity.read(self.ctx, folder))

    def prepared(self, folder: Path) -> Read:
        """A folder's `prepared.json`, read once (jobs.md § 3)."""
        return self._once("prepared", folder, lambda: folders.prepared(self.ctx, folder))

    def copy_of(self, folder: Path) -> record.MachineRecord | DefinitionError | None:
        """A folder's copy of its machine's record, read once: the record, why it does not load, or
        none where the folder holds none (jobs.md § 1) — looked at for whether it is there, added to what
        the read rests on (api.md § 2.4)."""
        def read() -> record.MachineRecord | DefinitionError | None:
            file = folder / layout.read_once(self.ctx).name("machine")
            reading.looked(file)
            return _reading(lambda: record.read(file)) if file.is_file() else None
        return self._once("copy", folder, read)

    def copy(self) -> tuple[Path, record.MachineRecord | DefinitionError] | None:
        """The run folder's copy of its machine's record: its first folder's that holds one — its stage
        folders, then its job folders — with that folder's copy (jobs.md § 1); none where none holds
        one."""
        for folder in [*(f for _, f in sorted(self.stages().items())), *(f for _, f in sorted(self.jobs().items()))]:
            held = self.copy_of(folder)
            if held is not None:
                return folder, held
        return None

    def held_record(self):
        """The study's held-back record, read once (workflow.md § 6); none where the run folder is
        opened with no study."""
        file = self.held_file
        return self._once("held back", file, lambda: held_back.read(file)) if file is not None else None

    def held_back(self) -> dict[str, held_back.HeldStage]:
        """Each stage the study's held-back record holds back, by its ID; none where there is no record,
        or it does not read (`held_unread`)."""
        held = self.held_record()
        return held_back.stages_of(held) if held is not None else {}

    def held_unread(self) -> Issue | None:
        """The warning of a held-back record that does not read, at its file (workflow.md § 6)."""
        held = self.held_record()
        return held_back.unreadable(self.held_file, held) if held is not None else None

    # its runs, each observed once

    def runs(self, folder: Path) -> list[Path]:
        """Every run of a stage folder, oldest first, its folder listed once."""
        return self._once("runs", folder, lambda: runs.runs(self.ctx, folder))

    def run(self, run: Path) -> runs.RunSeen:
        """A run, observed once by the reader of one run, the job's word asked and written once (jobs.md
        §§ 5.1, 5.2)."""
        return self._once("run", run, lambda: runs.observe(self.ctx, run))

    def newest(self, folder: Path) -> runs.RunSeen | None:
        """A stage folder's newest run, observed; none where it has none."""
        found = self.runs(folder)
        return self.run(found[-1]) if found else None

    def finished(self, folder: Path) -> runs.RunSeen | None:
        """A stage folder's newest run where it finished, by the one reader of "finished" (jobs.md
        § 5.2): what a stage taking from it reads; none where it has none, or it did not finish."""
        newest = self.newest(folder)
        return newest if newest is not None and newest.finished else None

    def made_with(self, folder: Path) -> folders.Prepared | None:
        """What a stage folder's outputs were made with, or will be (jobs.md § 3; workflow.md § 7): the
        copy of `prepared.json` its newest run holds where that run finished — a folder prepared again
        since changes nothing of what its outputs were made with — its own otherwise, what its next
        run takes; none where that does not read."""
        done = self.finished(folder)
        held = done.facts.prepared if done is not None else self.prepared(folder)
        return held.value if held.reads else None

    # the one gatherer of a stage's facts

    def holder(self, folder: Path, placement: Placement | None = None) -> Path | None:
        """The job folder that holds the stage in ``folder``: as its `prepared.json` names it (jobs.md
        § 3, step 7); where that names none, the job prep places it in; else the job of the run folder
        whose request lists it."""
        held = self.prepared(folder)
        if held.reads and held.value.job:
            return folders.at(folder, held.value.job)
        if placement is not None and placement.job is not None:
            return placement.job
        me = _key(folder)
        return next((job for _, job in sorted(self.jobs().items()) if me in self.members(job)), None)

    def members(self, job: Path) -> list[Path]:
        """The stage folders a job's request lists, in its order; none where it does not read."""
        req = self.asked(job)
        return [_key(folders.at(job, s)) for s in (req.stages or ())] if req is not None else []

    def address(self, folder: Path) -> str:
        """A stage's address, `stage:<study>/<kind>/<id>`, where the study is known (projects.md § 5);
        else its kind and its ID's first digits, as a folder alone names it (`stages.label`)."""
        at = door.stage_at(self.ctx, folder)
        if at is not None and self.study is not None:
            return str(Stage(self.study, at[1], at[2]))
        return stages.label(self.ctx, folder)

    def stage(self, folder: Path, placement: Placement | None = None) -> states.Seen:
        """A stage, seen once (jobs.md § 5.5): its facts gathered from the run folder itself — or, for a
        stage prep has not written yet, from ``placement``, where the design layer places it — and its
        state, word and next steps by the stage table. A stage seen as placed is held apart from one
        seen as it lies, since a placement answers otherwise — at prep, by prep's own match — so one
        invocation reads both: prep's basis, each stage as it lies, and its plan, each as it places
        it (workflow.md § 7). Asked with no placement, a stage the invocation placed answers as
        placed: a stage taking from it reads what prep decided of it."""
        if placement is not None:
            return self._once("placed", folder, lambda: self._stage(folder, placement))
        placed = self._held.get(("placed", _key(folder)))
        return placed if placed is not None else self._once("stage", folder, lambda: self._stage(folder, None))

    def _stage(self, folder: Path, placement: Placement | None) -> states.Seen:
        reading.looked(folder)                 # whether prep has written it, added to what the read rests on
        there = folder.is_dir()
        newest = self.newest(folder) if there else None
        job = self.holder(folder, placement) if there else placement.job if placement is not None else None
        own = self.record(folder) if there else None
        engine = own.value.record.engine if own is not None and own.reads else \
            placement.engine if placement is not None else None
        readable = there and self.asked(folder) is not None
        sources = self._sources(folder, job) if readable else placement.sources if placement is not None else ()
        takes = self._takes(folder) if readable else placement.takes if placement is not None else ()
        prepared = self.prepared(folder) if there else Read(False)
        made = self.made_with(folder) if there else None      # what its outputs were made with, or will be
        environment = made.environment if made is not None else \
            placement.environment if placement is not None and not there else None
        if placement is not None and placement.held_back is not None:
            held, solvers = placement.held_back, placement.solvers
        else:
            at = door.stage_at(self.ctx, folder)
            entry = self.held_back().get(at[2]) if at is not None else None
            held, solvers = (tuple(entry.findings), tuple(entry.solvers)) if entry is not None else ((), ())
        stopped = [s for s in (self.stage(x) for x in takes) if s.facts.held_back]   # held back first (§ 5.5)
        waiting = [s for s in (self.stage(x) for x in sources) if not stages.finished(s) and s not in stopped]
        f = stages.StageFacts(project=self.project, study=self.study, machine=self.machine, folder=folder, there=there,
                       stage=placement.address if placement is not None else self.address(folder), job=job,
                       prepared=prepared.reads, newest=newest,
                       waits_on=(*stopped, *waiting),
                       ahead=self._ahead(folder, job) if there else None, in_job=self._in_job_of(job, newest),
                       refreshed=self._refreshed(prepared, newest),
                       engine=engine if engine is not None else self.engine, held_back=held, solvers=solvers,
                       environment=environment)
        return stages.machine(self.ctx).seen(f.stage, f)

    def _sources(self, folder: Path, job: Path | None) -> tuple[Path, ...]:
        """Each stage the stage in ``folder`` takes from in another job, by its folder: the stage folder
        that made each file its request shares, but those its own job holds (jobs.md §§ 2, 5.5)."""
        own = set(self.members(job)) if job is not None else set()
        found = dict.fromkeys(_key(folders.at(folder, share.folder)) for share in self.request(folder).shares)
        return tuple(f for f in found if f not in own)

    def _takes(self, folder: Path) -> tuple[Path, ...]:
        """Each stage the stage in ``folder`` takes from, in any job, by its folder: the stage folder that
        made each file its request shares (jobs.md § 2) — what a stage held back holds it waiting on
        (§ 5.5, row 3)."""
        return tuple(dict.fromkeys(_key(folders.at(folder, share.folder)) for share in self.request(folder).shares))

    def _ahead(self, folder: Path, job: Path | None) -> states.Seen | None:
        """The first stage of its job, before the stage in ``folder`` in its order, whose newest run has
        not finished — whose next steps are the job's, where the stage is prepared and not run (jobs.md
        § 5.5, row 5); none where every stage before it finished, or its job's request does not read."""
        me = _key(folder)
        for other in self.members(job) if job is not None and job.is_dir() else ():
            if other == me:
                return None
            if self.finished(other) is None:
                return self.stage(other)
        return None

    def _in_job_of(self, job: Path | None, newest: runs.RunSeen | None) -> bool:
        """Whether a job going holds the stage and has not started its run (jobs.md § 5.5, row 2): the
        job goes — or was started on another host and may — its newest run did not finish, or the job
        was launched `--cold`, which runs it again, and that run, if there is one, started before the
        job's newest start: it names an earlier start of the job (`job_start`), or, a run that names
        none, it started before it. A finished stage is kept, never held (§ 4.2)."""
        if job is None:
            return False
        g = going(self.ctx, job)
        if not g.holds or (newest is not None and not g.cold and newest.finished):
            return False
        started = newest.facts.started if newest is not None else None
        if started is None or g.started is None:
            return True
        if started.job_start is not None and g.file is not None:
            return started.job_start < layout.read_once(self.ctx).number("start", g.file.name)
        return started.time < g.started.time

    def _refreshed(self, prepared: Read, newest: runs.RunSeen | None) -> bool:
        """Whether prep refreshed the stage's programs since its newest run finished (jobs.md §§ 3, 5.5,
        row 6): its folder's `prepared.json` records another SHA-256 of femkit's zip, or of the run
        script that runs it, than that run's copy of it — the two a refresh writes together."""
        if newest is None or not newest.finished:
            return False
        ran = newest.facts.prepared
        if not (prepared.reads and ran.reads):
            return False
        names = layout.read_once(self.ctx)
        return any(prepared.value.files.get(n) != ran.value.files.get(n) for n in (names.name("zip"),
                                                                                  names.name("script")))

    # a job

    def job(self, folder: Path, placed: Sequence[Path] = (), name: str | None = None) -> states.Seen:
        """A job, seen once (jobs.md § 5.5): its request, its newest start and that start's end
        record or cut-off record, asked by the one test of a job going, and each of its stages, seen;
        for a job prep has not written yet, or whose request does not read, its stages as placed,
        ``placed``, and its name, ``name`` — no request, and going as the one test answers for its
        folder, which needs none: a job prep has not written has no start; one going is `running`;
        any other is in the state of its first stage not finished, or of its last where each
        finished."""
        return self._once("job", folder, lambda: self._job(folder, placed, name))

    def _job(self, folder: Path, placed: Sequence[Path], name: str | None) -> states.Seen:
        req = self.asked(folder)
        if req is not None:
            seen = tuple(self.stage(f) for f in self.members(folder))
            first = next((s for s in seen if not stages.finished(s)), None)
            f = stages.JobFacts(folder=folder, name=req.name, request=req, going=going(self.ctx, folder), stages=seen,
                         first=first)
        else:          # not written yet, or its request does not read: it goes by its start records (jobs.md § 5.1)
            seen = tuple(self.stage(p) for p in placed)
            first = next((s for s in seen if not stages.finished(s)), seen[-1] if seen else None)
            f = stages.JobFacts(folder=folder, name=name or folder.name, request=None, going=going(self.ctx, folder),
                         stages=seen, first=first)
        address = str(Job(self.study, self.machine, f.name)) if self.study and self.machine else str(folder)
        return stages.job_machine(self.ctx).seen(address, f)


def _reading(read: Callable[[], Any]) -> Any:
    """What ``read`` gives, or the `DefinitionError` it raised: a record held as it read, or as it
    does not."""
    try:
        return read()
    except DefinitionError as exc:
        return exc


# ------------------------------------------------------------------ opening one

def opened(ctx: Context, project: door.Opened, study: str, machine: str, engine: str | None = None) -> RunFolder:
    """The study's run folder for ``machine`` in the opened project, `runs/<study>/<machine>/`, as the
    door forms it (`door.run_folder`), opened once in the invocation; ``engine``, the engine the
    command was asked (jobs.md § 1)."""
    folder = door.run_folder(project, study, machine)
    held = ctx.cached(f"run folder {folder.resolve()}",
                      lambda: RunFolder(ctx, folder, machine, study, project.project.name,
                                        held_file=project.project.path(door.held_back_file(project.layout, study))))
    if held.engine is None:
        held.engine = engine
    return held


def of(ctx: Context, folder: Path) -> RunFolder:
    """The run folder a stage's or a job's folder ``folder`` lies in, opened from the folder alone, as
    the job commands name one and as a run folder copied with no project is read (jobs.md § 1): its
    machine read from its path, by the layout's forms (`door.run_folder_at`); its study and its
    project known where a project holds the folder (`door.study_at`). A folder that is no stage's or
    job's is read as one of a run folder of no machine."""
    at = door.run_folder_at(ctx, folder)
    run_folder, machine = at if at is not None else (Path(folder).parent, None)

    def made() -> RunFolder:
        try:
            project = location.locate(ctx, None, run_folder)
        except Refusal:                                    # no projects root here, or the folder lies in none
            return RunFolder(ctx, run_folder, machine, None, None)
        laid = read_once(ctx)
        study = door.study_at(project, laid, run_folder) if machine is not None else None
        return RunFolder(ctx, run_folder, machine, study, project.name if study is not None else None,
                         held_file=project.path(door.held_back_file(laid, study)) if study is not None else None)

    return ctx.cached(f"run folder {run_folder.resolve()}", made)


def of_study(ctx: Context, project: door.Opened, study: str) -> dict[str, RunFolder]:
    """Each run folder of the study the project holds, by its machine's name: each machine whose run
    folder the layout's forms find a stage or a job folder in (jobs.md § 1)."""
    found = door.found_by(project.project.folder, project.layout, "stage", "job", study=study)
    out: dict[str, RunFolder] = {}
    for what, held in found.items():
        for steps, _ in held:
            out.setdefault(steps["machine"], opened(ctx, project, study, steps["machine"]))
    return dict(sorted(out.items()))


# ------------------------------------------------------------------ what the design layer is handed

def for_projects() -> JobsAnswer:
    """The run layer's answers the projects domain is handed at femkit's start through the registry
    (framework.md § 7.1; jobs.md § 5.4): each job going under a folder, the one containment test
    (`under`), one started on another host with that host; the addresses of the jobs launched from
    this machine under a folder, by their IDs; and those addresses moved with it."""
    def going_in(ctx: Context, top: Path) -> list:
        return [JobIn(str(g.folder), None if g.going is not None else g.job.host,
                                    tuple(str(r) for r in runs_going(ctx, g.folder)))
                for g in under(ctx, top)]

    return JobsAnswer(going=going_in, under=lambda top: [a.id for a in addresses.under(top)],
                                    moved=addresses.moved)


def runs_going(ctx: Context, job: Path) -> list[Path]:
    """Each run of a job's stages that has started and not ended: the newest run of each of its
    stages, by its own records, read and never asked (`RunFacts.going`)."""
    rf = of(ctx, job)
    out = []
    for stage in rf.members(job):
        found = rf.runs(stage)
        if found and runs.facts(ctx, found[-1], dirs.host(), ctx.now()).going:
            out.append(found[-1])
    return out
