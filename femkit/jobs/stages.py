"""A stage's state, and a job's (jobs.md § 5.5): the tables `femkit/data/states/stage.toml` and
`job.toml` bound to the facts named here, observed, never stored. The opened run folder
(`jobs/folder.py`) gathers these facts, each read once, and holds each state once observed; nothing
here reads a file.

**A stage** in one machine's run folder: its own states first — the study's held-back record names
it, or, at prep, prep holds it back (`held_back`, workflow.md § 6), its next step the study's prep,
its engine asked among the other engines that can solve its case (`Binding.choices`, `engine`); a job
going holds it, its newest run did not finish or the job was launched `--cold`, and it has not started
its run (`in_job`); a stage it takes from is held back, or, in another job, has no finished newest run (`waits`); no `prepared.json` that
reads (`prepared`); no run (`ran`); its newest run finished, and prep refreshed its programs since
(`refreshed`, jobs.md § 3) — and past them its newest run's state, as the reader of one run observes
it (`runs.observe`, § 5.2), with that table's actions and words: `stage.toml` is past `run` (core.md
§ 7), and the facts handed it are the newest run's.

What `study prep` does to a stage is the stage table's own `[tasks]`, each with its sentence
(`said`): `WRITE` its folder, `PREPARE` it, `USE` it, `REFRESH` its programs, `LEAVE` it to the job
going that holds it, `HOLD` it back, writing no folder for it — the tasks `[does]` gives its state, each where its guard holds over its facts,
prep's `changed` among them. A stage's values — its project, study, machine and engine — are read
from its facts; a waiting stage's next steps are the stage it waits on's (`[next_from.waiting]`,
`source`); a stage prepared and not run, its job's — the next steps of the first stage of its job,
before it, that has not finished (`[next_from.not_run]`, `ahead`), and, where it is that first stage,
its job's launch — so it never offers a launch its job refuses (§ 5.5, row 5).

**A job**: going, by the one test of a job going — its launch's address, until its start record is
written; past that, its newest start, with no end record or cut-off record, still going, or started on
another host and may (`runs.job_going`); every stage of it finished (`all_finished`);
past them, the state of its first stage, in its order, that has not finished — `job.toml` is past
`stage`, its facts that stage's. `job launch` asks its table what a launch does there (§ 5): a
launch is allowed where the state allows it, and refused in the state's own words otherwise.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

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


# ------------------------------------------------------------------ a stage (jobs.md § 5.5)

@dataclass(frozen=True)
class StageFacts:
    """What is observed of one stage in one machine's run folder: its study's project, its study and
    the machine, read from the run folder's path — what its next steps take — and the engine its
    record names, or the engine the command was asked for a stage keyed by none; its folder and
    whether it is there; its address, which a refusal names it by; the job folder that holds it;
    whether its `prepared.json` reads; its newest run, seen, the job's word asked; each stage it
    takes from, in another job, that has no finished newest run; the first stage of its job, before
    it, that has not finished (`ahead`); whether a job going holds it and has not started its run;
    whether prep refreshed its programs since its newest run finished; and, as `study prep` observes
    it, whether its prepared files differ from those prep writes; the findings that hold it back,
    from the held-back record or, at prep, from prep's own match (workflow.md § 6), and the other
    engines that can solve its case (jobs.md § 5.5, row 1); and the environment it runs in — what its
    outputs were made with, or will be, as its folder records it (`RunFolder.made_with`), for a stage
    prep has not written yet the one its placement names (jobs.md §§ 1, 1.3), none where neither
    reads. Each stage it takes from that is held back comes first among those it waits on (row 3)."""

    project: str | None
    study: str | None
    machine: str | None
    folder: Path
    there: bool
    stage: str
    job: Path | None = None
    prepared: bool = False
    newest: runs.RunSeen | None = None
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
    "waits": lambda f: bool(f.waits_on),
    "prepared": lambda f: f.prepared,
    "ran": lambda f: f.newest is not None,
    "refreshed": lambda f: f.refreshed,
    "folder": lambda f: f.there,
    "changed": lambda f: f.changed,
}, values={"project": lambda f: f.project, "study": lambda f: f.study, "machine": lambda f: f.machine,
           "engine": lambda f: f.engine, "job": lambda f: str(f.job) if f.job is not None else None,
           "stage": lambda f: f.stage, "source": lambda f: f.waits_on[0].address if f.waits_on else None},
   choices={"engine": lambda f: list(f.solvers)},
   reads=frozenset({"in_job", "held_back", "waiting", "to_prep", "not_run"}),
   acts=frozenset({LAUNCH}), tasks=frozenset({WRITE, PREPARE, USE, REFRESH, LEAVE, HOLD}), drawn=True,
   past=runs.BINDING, hands=lambda f: f.newest.facts,
   subjects={SOURCE: lambda f: f.waits_on[0].facts if f.waits_on else None,
             AHEAD: lambda f: f.ahead.facts if f.ahead is not None else None})


def machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/stage.toml` declares, bound to these facts (jobs.md § 5.5)."""
    return catalogue.machine(ctx, BINDING)


def finished(seen: states.Seen) -> bool:
    """Whether a stage's newest run finished, by the one reader of "finished" over the records its run
    folder read (jobs.md § 5.2): what a stage taking from it waits on, and what a job keeps."""
    newest = seen.facts.newest
    return newest is not None and newest.finished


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
    observed; and the first of them that has not finished, whose facts the stage table reads past the
    job's own states."""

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
