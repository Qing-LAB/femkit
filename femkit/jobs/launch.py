"""Launching a job (jobs.md § 5), and cancelling one (§ 5.4), on a machine without a scheduler; a
scheduler's submission, query and cancel are plan § 4, M4.

A job is the unit you launch (§ 5.3): `job launch JOB` names a job folder, asks the job's state
table what its launch does there — refused in its state's words where it allows none — and starts
the job's own script, `job.sh`, from the clean start (envs.md § 5.1), which passes femkit's own
variables: in the background, in a session of its own, or waited on, in the launch's own process
group. It fills no run: each stage's run script opens its own run, and the opener links what it
takes (§§ 4, 4.1). `--wall` restates the job's wall for this launch alone, as `FEMKIT_WALL_S` in
`job.sh`'s environment; `--from RUN` and `--cold` are passed on to `job.sh`. Then the launch writes
the job's address (§ 5.4). Everything is decided first (`launching`, `cancelling`) and done after,
so a refusal leaves every folder as it was.
"""

from __future__ import annotations

import signal
from dataclasses import dataclass, field
from pathlib import Path

from femkit.core import actions, clock, dirs, process, states
from femkit.core.commandline import spelling
from femkit.core.errors import Refused, UsageError
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.sentence import say
from femkit.definitions import catalogue
from femkit.envs import start as clean_start
from femkit.programs.documents import WALL
from femkit.jobs import addresses, folder as run_folder, layout, record, runs, script, stages
from femkit.jobs.addresses import How
from femkit.jobs.folder import RunFolder
from femkit.jobs.prepare import record_steps, sends
from femkit.jobs.record import LOCAL
from femkit.jobs.request import JobRequest, wall_seconds
from femkit.jobs.requests import JOB_LIST, JOB_STATUS, CancelRequest, LaunchRequest
from femkit.jobs.runs import RunJob

#: How long a launch waited on and stopped at its terminal waits for the job to close: twice the
#: run script's own wait for its monitor (jobs.md § 5).
CLOSE = 2 * script.MONITOR_CLOSE


def requested(ctx: Context, named: str, job: bool = True) -> tuple[Path, JobRequest, RunFolder]:
    """The folder ``named`` names, its request and its opened run folder (jobs.md § 1): a job's
    folder, where ``job`` asks one, else a stage's or a job's; refused, `no-request`, where there is
    none there — for a job, a stage's folder among them: a stage is launched by its job (jobs.md §§ 5,
    5.3, 5.4). The one refusal of a folder with no request, which `job launch`, `job cancel` and `job
    status` share."""
    folder = Path(named).resolve()
    files = layout.read_once(ctx)
    rf = run_folder.of(ctx, folder)
    req = rf.request(folder) if (folder / files.name("request")).is_file() else None
    if req is None or (job and not req.is_job):
        what = say("a job's") if job else say("a stage's or a job's")
        raise UsageError(say("{named} holds no {request} of {what} folder", named=named, request=files.name("request"),
                             what=what), (actions.command(JOB_LIST),), code="no-request", subject=named)
    return folder, req, rf


@dataclass
class Launching:
    """What a launch starts: the job's folder and request, and what it passes on to `job.sh` — the
    wall restated, the run `--from` names, `--cold`."""

    folder: Path
    named: str
    request: JobRequest
    wall: str | None = None
    frm: Path | None = None
    cold: bool = False
    warnings: list[Issue] = field(default_factory=list)


def taken_from(rf: RunFolder, folder: Path) -> list[Path]:
    """Each stage folder the job in ``folder`` takes from, by its full path: the first folder each share
    of each of its stages takes from (jobs.md § 2), each request as its opened run folder ``rf`` read
    it; a `DefinitionError` where one does not load."""
    out: list[Path] = []
    for s in rf.request(folder).stages or ():
        stage = (folder / s).resolve()
        held = rf.request(stage)
        for share in held.shares:
            first = (stage / share.first).resolve()
            if first not in out:
                out.append(first)
    return out


def launching(ctx: Context, req: LaunchRequest) -> Launching:
    """What `job launch` starts for the job ``req.job`` (jobs.md § 5), refused whole before anything
    is written: no job folder there; a state whose table allows no launch — with `--cold`, none with
    it, a job every stage of which finished allowing one — in its own words; a
    scheduler femkit does not know, or one it cannot submit to yet; another machine's job; `--from`
    naming no run of a stage the job takes from — one not finished is a warning."""
    folder, prepared, rf = requested(ctx, req.job)
    seen = rf.job(folder)
    m = stages.job_machine(ctx)                   # with --cold, a job every stage of which finished launches too
    m.require(seen.state, stages.COLD if req.cold and stages.COLD in m.allowed(seen.state) else stages.LAUNCH,
              seen.facts, req.job)
    copy = rf.copy_of(folder)
    if not isinstance(copy, record.MachineRecord):    # none there, or one that does not load: said as it reads
        copy = record.read(folder / layout.read_once(ctx).name("machine"))
    kind = catalogue.schedulers(ctx).get(copy.scheduler.kind)
    if kind is None:
        raise UsageError(say("{named} is prepared for a machine whose scheduler {kind} femkit does not know",
                             named=req.job, kind=copy.scheduler.kind), code="no-such-kind",
                         subject=copy.scheduler.kind)
    if not sends(kind):
        if req.foreground:
            foreground = spelling("foreground", LaunchRequest.model_fields["foreground"]).flag
            raise UsageError(say("{named} is prepared for a machine with a scheduler: {foreground} cannot wait for "
                                 "its job", named=req.job, foreground=foreground),
                             code="foreground-scheduler", subject=foreground)
        raise Refused(say("{named} is prepared for a machine with the scheduler {kind}: submitting to a scheduler is "
                          "not built yet", named=req.job, kind=copy.scheduler.kind),
                      code="not-built", subject=req.job)
    if not record.of_this_machine(copy):
        local = record.own()
        this = say("this is {identity}", identity=record.shown(local.identity)) if local is not None else \
            say("this machine has no record of its own that loads")
        raise Refused(say("{named} is prepared for the machine {identity}; {this}", named=req.job,
                          identity=record.shown(copy.identity), this=this),
                      record_steps(ctx, LOCAL) if local is None else (), code="not-this-machine", subject=req.job)
    out = Launching(folder=folder, named=req.job, request=prepared, wall=req.wall, cold=req.cold)
    if req.run is not None:
        frm, option = Path(req.run).resolve(), spelling("run", LaunchRequest.model_fields["run"]).flag
        taken = taken_from(rf, folder)
        if frm.parent not in taken:
            raise UsageError(say("{run} is not a run of a stage {named} takes from", run=req.run, named=req.job),
                             tuple(actions.command(JOB_STATUS, dir=str(t)) for t in taken), code="from-not-taken",
                             subject=option)
        out.frm = frm
        named = run_folder.of(ctx, frm.parent).run(frm)
        if not named.finished:                       # the one reader of "finished" (jobs.md § 5.2)
            out.warnings.append(Issue(severity="warning", code="from-unfinished", subject=option,
                                      sentence=say("{run} is {state}, not finished: its files are taken as it is",
                                                   run=frm, state=named.state.value)))
    return out


# ------------------------------------------------------------------ doing it

def argv(ctx: Context, l: Launching) -> list[str]:
    """What a launch starts: the job's script, in its folder, with what it passes on."""
    return ["bash", layout.read_once(ctx).name("job_script"), *(["--from", str(l.frm)] if l.frm else []),
            *(["--cold"] if l.cold else [])]


def environment(ctx: Context, l: Launching) -> dict[str, str]:
    """What `job.sh` is started in: the clean start (envs.md § 5.1), which passes femkit's own
    variables, with the wall restated for this launch alone, `FEMKIT_WALL_S` (jobs.md § 5)."""
    env = clean_start.clean(ctx)
    if l.wall is not None:
        env[WALL] = str(wall_seconds(l.wall))
    return env


@dataclass
class LaunchStarted:
    """What a launch started, and the address it wrote."""

    job: RunJob
    child: process.Child | None           # the job waited on; None in the background
    address: str


def start(ctx: Context, l: Launching, foreground: bool) -> LaunchStarted:
    """The job's script started in its folder — in the background in a session of its own, or waited
    on in this launch's own process group — then the job's address (jobs.md § 5.4)."""
    child = None
    if foreground:
        child = process.Child.start(argv(ctx, l), env=environment(ctx, l), cwd=l.folder, own_group=False)
        identity = child.identity
    else:
        identity = process.start_detached(argv(ctx, l), env=environment(ctx, l), cwd=l.folder)
    own = RunJob.of(dirs.host(), identity)
    a = addresses.JobAddress(id=own.id, how=How.waited_on if foreground else How.background, host=own.host, job=own,
                             folder=str(l.folder), time=clock.stamp(ctx.now()))
    addresses.write(a)
    return LaunchStarted(job=own, child=child, address=a.id)


def waited(ctx: Context, s: LaunchStarted, folder: Path) -> tuple[Context, states.Seen, bool, bool]:
    """A job waited on, to its end: the context it was read in, the job seen once, by its opened run
    folder in that context, whether it closed, and whether every stage finished. Stopped at its
    terminal, it waits up to twice the run script's 10 seconds for the job to close; a job not
    closed by then keeps its address for `job list` (jobs.md § 5)."""
    closed = True
    try:
        s.child.wait()
    except KeyboardInterrupt:
        try:
            closed = s.child.wait(CLOSE) is not None
        except KeyboardInterrupt:
            closed = False
    now = ctx.fresh()
    seen = run_folder.of(now, folder).job(folder)
    if closed:
        addresses.remove(s.address)
    return now, seen, closed, seen.facts.all_finished


# ------------------------------------------------------------------ cancel (jobs.md § 5.4)

@dataclass
class Cancelling:
    """The job a cancel stops: its folder, its newest start record's process, whether it goes, and
    the runs of its stages that have not ended."""

    folder: Path
    job: RunJob
    going: bool
    runs: list[Path]


def cancelling(ctx: Context, req: CancelRequest) -> Cancelling:
    """The job the job folder ``req.job`` names, by the one test of a job going (jobs.md §§ 5.1,
    5.4): its newest start record, or, before that is written, the address its launch wrote. Refused
    for no job folder there; a job not going, in its state's words — one whose newest start has its
    end record or its cut-off record among them, wherever it was started, or, started on another host,
    whose wall has passed; one started on another host, whose newest start has neither, its wall not
    passed; one waited on, stopped at its terminal; a start record that does
    not read; a process that is not the one its start record names."""
    folder, request, rf = requested(ctx, req.job)
    g = run_folder.going(ctx, folder)
    if g.file is not None and g.started is None and not g.ended:
        raise Refused(say("{file} does not read", file=g.file), code="unreadable", subject=str(g.file))
    if g.going is None:
        raise Refused(say("{job} was started on {host}: cancel it there", job=req.job, host=g.job.host),
                      code="other-host", subject=g.job.host)
    seen = rf.job(folder)
    if not g.going:
        raise stages.job_machine(ctx).refusal(seen.state, seen.facts, req.job, "job cancel")
    job = g.job
    held = addresses.of_folder(folder)
    if held is not None and held.how is How.waited_on and held.job.identity() == job.identity():
        raise Refused(say("{job} runs in the foreground of a terminal: stop it there with {keys}", job=req.job,
                          keys="Ctrl-C"), code="waited-on", subject=req.job)
    now = process.identify(job.pid)
    if now is not None and now != job.identity():
        raise Refused(say("process {pid} is not the one {job} started: that job has ended", pid=job.pid, job=req.job),
                      (actions.command(JOB_STATUS, dir=req.job),), code="not-the-job", subject=req.job)
    running = runs.machine(ctx).states.running
    going_runs = [s.facts.newest.run for s in seen.facts.stages if s.facts.newest is not None
                  and s.facts.newest.state is running]
    return Cancelling(folder=folder, job=job, going=True, runs=going_runs)


def cancel(ctx: Context, c: Cancelling) -> bool:
    """One SIGTERM to the job's process group, through the core's one signal for a run launched
    earlier; then `cancel.json` into each run of its stages that has not ended. False when it had
    ended."""
    if not process.signal(c.job.identity(), signal.SIGTERM, group=True):
        return False
    when, files = runs.Cancelled(time=clock.stamp(ctx.now())), layout.read_once(ctx)
    for run in c.runs:
        if run.is_dir() and not (run / files.name("ended")).exists():
            runs.write(run / files.name("cancel"), when)
    return True
