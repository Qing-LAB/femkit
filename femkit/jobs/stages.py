"""A stage's state, and a job's (jobs.md § 5.5): the tables `femkit/data/states/stage.toml` and
`job.toml` bound to the facts named here, observed, never stored. The opened run folder
(`jobs/folder.py`) gathers these facts, each read once, and holds each state once observed; nothing
here reads a file.

**A stage** in one machine's run folder: its own states first — the study's held-back record names
it, or, at prep, prep holds it back: the engine prep was asked for cannot take it (`held_back`,
workflow.md § 6), its next step the study's prep, its engine asked among the other engines that can
solve its case (`Binding.choices`, `engine`); a stage it takes from is held back or blocked
(`blocked`, `stopped`), as `job.sh` leaves out every stage that takes from a held-back one, directly
or through another (§ 4.2); a job going holds it, its newest run did not finish or the job was
launched `--cold`, and it has not started its run (`in_job`); a stage it takes from, in another job,
has no finished newest run (`waits`); no `prepared.json` that reads (`prepared`); no run (`ran`);
its newest run finished, and prep refreshed its programs since (`refreshed`, jobs.md § 3) — and past
them its newest run's state, as the reader of one run observes it (`runs.observe`, § 5.2), with that
table's actions and words: `stage.toml` is past `run` (core.md § 7), and the facts handed it are the
newest run's.

What `study prep` does to a stage is the stage table's own `[tasks]`, each with its sentence
(`said`): `WRITE` its folder, `PREPARE` it, `USE` it, `REFRESH` its programs, `LEAVE` it to the job
going that holds it, `HOLD` it back, writing no folder for it — the tasks `[does]` gives its state,
each where its guard holds over its facts, prep's `changed` among them. A stage's values — its
project, study, machine and engine — are read from its facts; a blocked stage's next steps are those
of the held-back stage it is blocked by, through any blocked stage between them
(`[next_from.blocked]`: the machine follows `source`, the first held-back or blocked stage it takes
from, on to that stage's own `source`), a waiting stage's the stage's it waits on
(`[next_from.waiting]`), each `source`; a stage prepared and not run, its job's — the next steps of
its job's first open stage before it (`is_open`, `ahead`; `[next_from.not_run]`), and, where it is
that first open stage, its job's launch — so it never offers a launch its job refuses (§ 5.5, row 6).

**A job**: going, by the one test of a job going — its launch's address, until its start record is
written; past that, its newest start, with no end record or cut-off record, still going, or started on
another host and may (`runs.job_going`); every stage of it finished (`all_finished`);
past them, the state of its first open stage, in its order — not finished, neither held back nor
blocked — or, where it has none, of its first held-back or blocked stage (`first`), as `job.sh` runs
past a held-back stage and every stage that takes from it (§ 4.2): `job.toml` is past `stage`, its
facts that stage's. `job launch` asks its table what a launch does there (§ 5): a launch is allowed
where the state allows it, and refused in the state's own words otherwise.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Sequence

from femkit.core import states
from femkit.core.operations import Context
from femkit.definitions import catalogue
from femkit.jobs import runs
from femkit.models import cases
from femkit.projects import door
from femkit.jobs.request import JobRequest

#: What `study prep` does to a stage that the code does by name, as the stage table's `[tasks]`
#: names them (jobs.md § 5.5): write its folder, prepare it, use it, refresh its programs, leave it to
#: its job — each checked when the table loads.
WRITE, PREPARE, USE, REFRESH, LEAVE, HOLD = "write", "prepare", "use", "refresh", "leave", "hold"
#: The subject a blocked or a waiting stage's next steps are read from, as the stage table names it
#: (`[next_from.blocked]`, `[next_from.waiting]`): the first held-back or blocked stage it takes from,
#: else the first stage of another job it takes from that has not finished.
SOURCE = "source"
#: The subject a stage prepared and not run takes its next steps from, as the stage table names it
#: (`[next_from.not_run]`): its job's first open stage before it (`is_open`) — whose next steps are
#: its job's (jobs.md § 5.5, row 6).
AHEAD = "ahead"
#: The action of a job's or a stage's state that allows its job launched (jobs.md § 5); the action
#: of a job's state that allows it launched with `--cold` alone, every stage anew (§ 5); and a job's
#: status, which `job list` gives a job waited on, stopped at its terminal (§ 5.4).
LAUNCH, COLD, STATUS = "launch", "cold", "status"


# ------------------------------------------------------------------ a stage (jobs.md § 5.5)

@dataclass(frozen=True)
class StageFacts:
    """What is observed of one stage in one machine's run folder: its study's project, its study and
    the machine, read from the run folder's path — what its next steps take — and the engine its
    record names, or the engine the command was asked for a stage keyed by none; its folder and
    whether it is there; its address, which a refusal names it by; the job folder that holds it;
    whether its `prepared.json` reads; its newest run, seen, the job's word asked; each stage it
    takes from that is held back or blocked (`blocked_by`, `stopped`, row 2); each stage it takes
    from, in another job, that is open (`waits_on`, `is_open`, row 4); its job's first open stage
    before it (`ahead`, `is_open`); whether a job going holds it and has not started its run;
    whether prep refreshed its programs since its newest run finished; and, as `study prep` observes
    it, whether its prepared files differ from those prep writes; the findings that hold it back,
    from the held-back record or, at prep, from prep's own match (workflow.md § 6), and the other
    engines that can solve its case (jobs.md § 5.5, row 1); and the environment it runs in — what its
    outputs were made with, or will be, as its folder records it (`RunFolder.made_with`), for a stage
    prep has not written yet the one its placement names (jobs.md §§ 1, 1.3), none where neither
    reads."""

    project: str | None
    study: str | None
    machine: str | None
    folder: Path
    there: bool
    stage: str
    job: Path | None = None
    prepared: bool = False
    newest: runs.RunSeen | None = None
    blocked_by: tuple[states.Seen, ...] = ()
    waits_on: tuple[states.Seen, ...] = ()
    ahead: states.Seen | None = None
    in_job: bool = False
    refreshed: bool = False
    changed: bool = True
    engine: str | None = None
    held_back: tuple = ()
    solvers: tuple[str, ...] = ()
    environment: str | None = None


BINDING = states.Binding("stage", {
    "in_job": lambda f: f.in_job,
    "held_back": lambda f: bool(f.held_back),
    "blocked": lambda f: bool(f.blocked_by),
    "waits": lambda f: bool(f.waits_on),
    "prepared": lambda f: f.prepared,
    "ran": lambda f: f.newest is not None,
    "refreshed": lambda f: f.refreshed,
    "folder": lambda f: f.there,
    "changed": lambda f: f.changed,
}, values={"project": lambda f: f.project, "study": lambda f: f.study, "machine": lambda f: f.machine,
           "engine": lambda f: f.engine, "job": lambda f: str(f.job) if f.job is not None else None,
           "stage": lambda f: f.stage,
           "source": lambda f: s.address if (s := _source(f)) is not None else None},
   choices={"engine": lambda f: list(f.solvers)},
   reads=frozenset({"in_job", "held_back", "waiting", "to_prep", "not_run"}),
   acts=frozenset({LAUNCH}), tasks=frozenset({WRITE, PREPARE, USE, REFRESH, LEAVE, HOLD}), drawn=True,
   past=runs.BINDING, hands=lambda f: f.newest.facts,
   subjects={SOURCE: lambda f: s.facts if (s := _source(f)) is not None else None,
             AHEAD: lambda f: f.ahead.facts if f.ahead is not None else None})


def machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/stage.toml` declares, bound to these facts (jobs.md § 5.5)."""
    return catalogue.machine(ctx, BINDING)


def _source(f: StageFacts) -> states.Seen | None:
    """The stage a blocked or a waiting stage's next steps are read from (`SOURCE`): the first
    held-back or blocked stage it takes from, whose own next steps lead on to the held-back stage, else
    the first stage of another job it waits on; none for any other."""
    return next(iter((*f.blocked_by, *f.waits_on)), None)


def finished(seen: states.Seen) -> bool:
    """Whether a stage's newest run finished, by the one reader of "finished" over the records its run
    folder read (jobs.md § 5.2): what a stage taking from it waits on, and what a job keeps."""
    newest = seen.facts.newest
    return newest is not None and newest.finished


def stopped(seen: states.Seen) -> bool:
    """Whether a stage never runs in this engine: held back, or blocked by a held-back stage through
    any blocked stage between them (jobs.md § 5.5, rows 1 and 2), as `job.sh` runs past a held-back
    stage and every stage that takes from it (§ 4.2). What blocks a stage taking from it (`blocked_by`)."""
    return bool(seen.facts.held_back or seen.facts.blocked_by)


def is_open(seen: states.Seen) -> bool:
    """Whether a stage is open in its job, one its job can still run (jobs.md § 5.5, a job's open
    stages): it has not finished — so it keeps the job's row 4 from holding, a validation's stage not
    built yet — and it is not `stopped`, which `job.sh` runs past (§ 4.2). The one test of what a job's
    state reads past its own rows (`first`), what a stage prepared and not run takes its next steps
    from (`ahead`), and what a stage of another job waits on (`waits_on`)."""
    return not finished(seen) and not stopped(seen)


def first(seen: Sequence[states.Seen]) -> states.Seen | None:
    """The stage of a job, ``seen`` in its order, whose state the job reads past its own rows (jobs.md
    § 5.5): its first open stage (`is_open`); where it has none, its first stage not finished, held
    back or blocked, whose launch is refused `held-back`; none where every stage finished."""
    found = next((s for s in seen if is_open(s)), None)
    return found if found is not None else next((s for s in seen if not finished(s)), None)


def tasks(ctx: Context, seen: states.Seen, changed: bool) -> list[str]:
    """What `study prep` does to a stage (jobs.md § 5.5): the tasks the stage table's `[does]` gives
    its state, each where its guard holds over its facts as prep observes them — ``changed``, its
    prepared files differ from those prep writes, or are not there."""
    m = machine(ctx)
    return list(m.does(seen.state, replace(seen.facts, changed=changed)))


def said(ctx: Context, task: str) -> str:
    """What `study prep` does to a stage, ``task``, in the stage table's own sentence (§ 5.5)."""
    return machine(ctx).tasks[task]


def label(ctx: Context, folder: Path) -> str:
    """How a stage folder is named where its address is not to hand: its kind and the first digits of
    its ID (`cases.short`), as the door reads them from its folder (`door.stage_at`), `mesh
    77b0c4d2e1f3…`; the folder's own name, for a folder that is no stage's."""
    at = door.stage_at(ctx, folder)
    return f"{at[1]} {cases.short(at[2])}…" if at is not None else folder.name


# ------------------------------------------------------------------ a job (jobs.md § 5.5)

@dataclass(frozen=True)
class JobFacts:
    """What is observed of one job: its folder and its name; its request; its newest start, with that
    start's end record or cut-off record, and whether the job goes; each of its stages, in its order,
    observed; and the stage whose facts the stage table reads past the job's own states (`first`)."""

    folder: Path
    name: str
    request: JobRequest | None
    going: runs.Going
    stages: tuple[states.Seen, ...]
    first: states.Seen | None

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
