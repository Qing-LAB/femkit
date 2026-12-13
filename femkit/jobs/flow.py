"""A study's stages on one machine (jobs.md §§ 1, 1.2, 5.5; workflow.md §§ 3, 7, 8): the run layer laid
over the design layer's graph, which it reads and never changes (framework.md § 7.1).

Each stage placed on the machine (`on`): the environment its tool runs in, as the run layer's table
says, and its folder in the machine's run folder, `runs/<study>/<machine>/<kind>/<id>/` — the run
layer's own object, the design layer's stage holding neither (framework.md § 7.1); the study's jobs
there (`writing.jobs_of`), each stage observed by the stage table, its job the one that
holds it, a stage it takes from in another job waited on until it finished (`observed`) — the three
in their one order (`on_machine`), which `study flow`, `study prep` and `result show` read; each
output a stage's newest finished run holds, with the line that opens it (`outputs`); the stage and
job folders the study no longer makes (`unused`); each card's run part — its state, word, actions
and its run's facts, after the design facts the card holds — laid over the design layer's graph
document (`drawn`); and the machine a step is for, where it is not this one (`located`, `there`).
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Literal, Mapping, get_args

from femkit.core import persist, text, view
from femkit.core.errors import Refusal
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import DefinitionError, render_arguments
from femkit.core.sentence import lines, say
from femkit.core.view import Fact, Graph
from femkit.definitions import catalogue
from femkit.definitions.stages import document
from femkit.engines.stages import documents
from femkit.jobs import prepare, runs, stages, writing
from femkit.jobs.prepare import ChosenMachine
from femkit.projects import door
from femkit.projects.checking import Checking
from femkit.projects.door import Opened
from femkit.workflow import graph as designed, identity
from femkit.workflow.graph import Derived
from femkit.jobs.writing import Placed


def on(ctx: Context, derived: Derived, t: ChosenMachine) -> dict[str, Placed]:
    """Each stage placed on the machine ``t``, by its address, in the order derived (framework.md
    § 7.1): the environment its tool runs in, by the run layer's table (`writing.environment`; jobs.md
    § 1.3), and its folder in the machine's run folder, `runs/<study>/<machine>/<kind>/<id>/` (§ 1),
    as the door forms it — never a change to a stage or its record."""
    return {s.address: Placed(stage=s, environment=writing.environment(ctx, s, derived.engine),
                              folder=door.stage_folder(derived.opened, derived.study.address.name, t.name, s.kind,
                                                       s.id))
            for s in derived.stages.values()}


def job_of(planned: list[writing.PlannedJob]) -> dict[str, writing.PlannedJob]:
    """The job that holds each stage, by the stage's address."""
    return {p.stage.address: j for j in planned for p in j.stages}


def observed(ctx: Context, derived: Derived, placed: Mapping[str, Placed], planned: list[writing.PlannedJob],
             machine: str | None) -> dict[str, stages.Seen]:
    """Each stage observed (jobs.md § 5.5), by its address, in the order derived — a stage after
    every stage it takes from, each it takes from in another job waited on until it finished — in
    its folder, as ``placed`` places it, its job the one that holds it; ``machine`` the machine its
    next steps name."""
    holder = job_of(planned)
    out: dict[str, stages.Seen] = {}
    for s in derived.stages.values():
        sources = list({i.source.address: i.source for i in s.takes.values()}.values())
        mine = holder.get(s.address)
        out[s.address] = stages.observe(
            ctx, s.address, placed[s.address].folder, project=derived.opened.project.name, study=derived.study.address.name,
            machine=machine, engine=derived.engine, engines=derived.engines,
            takes_from=[out[x.address] for x in sources if holder.get(x.address) is not mine],
            job=mine.folder if mine is not None else None)
    return out


def on_machine(ctx: Context, c: Checking, derived: Derived, t: ChosenMachine, machine: str | None
               ) -> tuple[dict[str, Placed], list[writing.PlannedJob], dict[str, stages.Seen]]:
    """The study's stages on the machine ``t`` (jobs.md §§ 1, 1.2, 5.5), in their one order: each
    placed (`on`); the study's jobs in its run folder, each holding its stages (`writing.jobs_of`);
    and each stage observed, its job the one that holds it (`observed`), ``machine`` the machine its
    next steps name — what `study flow`, `study prep` and `result show` each read."""
    placed = on(ctx, derived, t)
    planned = writing.jobs_of(ctx, derived.opened, c, derived, placed, t.name)
    return placed, planned, observed(ctx, derived, placed, planned, machine)


def jobs_seen(ctx: Context, planned: list[writing.PlannedJob]) -> dict[str, tuple[stages.JobFacts, Any] | None]:
    """Each of the study's jobs, by its name, as its folder reads now — its facts and its state; none
    for a job not written yet."""
    return {j.name: stages.observe_job(ctx, j.folder) if j.folder.is_dir() else None for j in planned}


# ------------------------------------------------------------------ a step on the machine's own

def located(opened: Opened, t: ChosenMachine, path: Path) -> str:
    """A folder or a file of the project as a line on the machine names it: on this machine, by its
    full path (jobs.md § 1); on another, by its path from the project's folder, which that line is
    typed in, as the project forms it (workflow.md § 7)."""
    return str(path) if t.here or not Path(path).is_relative_to(opened.project.folder) \
        else opened.project.relative(Path(path))


def there(opened: Opened, t: ChosenMachine, action: view.Action) -> view.Action:
    """A next step as the machine takes it (workflow.md § 7; web.md § 7.2), by the core's one way
    (`view.at`)."""
    return view.at(action, None if t.here else view.OtherMachine(t.name, opened.project.folder))


# ------------------------------------------------------------------ the outputs, opened

@dataclass(frozen=True)
class StageOutput:
    """A stage's output as its newest finished run holds it (workflow.md § 8): its file, and the
    lines that open it."""

    file: Path
    actions: list[view.Action]


def outputs(ctx: Context, derived: Derived, t: ChosenMachine, seen: Mapping[str, stages.Seen]
            ) -> tuple[dict[tuple[str, str], StageOutput], list[Issue]]:
    """Each output a stage's newest finished run holds, by the stage's address and the output's
    role (workflow.md § 8): its file, opened as its artifact type says; where the record cannot
    enter that environment, the file alone, and why as a finding, once."""
    artifacts = catalogue.artifacts(ctx)
    out: dict[tuple[str, str], StageOutput] = {}
    said: dict[tuple, Issue] = {}
    for s in derived.stages.values():
        now = seen[s.address]
        run = now.facts.newest.run if stages.finished(ctx, now) else None
        for role, ty in s.gives.items() if run is not None else ():
            if s.sets and (s.handed is not None or artifacts[ty].form is not None):
                continue                        # one file for each set of its case's loop, none for the run
            a, file, actions = artifacts[ty], run / artifacts[ty].file, []
            if a.opened is not None:
                tools = catalogue.tools(ctx)
                env = tools.environment(tools.meshers[a.opened.tool], derived.engine)
                try:
                    entry = prepare.target_environment(ctx, t.name, t.record, env).entry
                except Refusal as exc:
                    said.setdefault((exc.code, exc.subject), door.finding_of(
                        derived.opened, exc, "warning",
                        say("the outputs made in {env} are shown without the command that opens them: {why}", env=env,
                            why=exc.sentence)))
                else:
                    actions = [there(derived.opened, t, view.shell(" && ".join([*entry.lines, shlex.join(
                        render_arguments(a.opened.command, {"file": located(derived.opened, t, file)}))])))]
            out[(s.address, role)] = StageOutput(file=file, actions=actions)
    return out, list(said.values())


# ------------------------------------------------------------------ the folders no longer made

@dataclass(frozen=True)
class Unused:
    """The folders of a study's run folder for one machine that its current files no longer make,
    for one engine (workflow.md § 4; jobs.md § 1.2): each stage folder no current case uses — of the
    engine, of no engine, or whose record does not read, so its engine cannot be told — and each job
    folder holding no stage the study still makes, of the engine or of none. femkit removes none of
    them."""

    stages: list[Path] = field(default_factory=list)
    jobs: list[Path] = field(default_factory=list)


def unused(ctx: Context, derived: Derived, placed: Mapping[str, Placed], t: ChosenMachine,
           planned: Iterable[Path]) -> Unused:
    """The folders of the machine ``t``'s run folder that the study's current files no longer make,
    for its engine (`Unused`), each current stage's folder as ``placed`` places it: never a job
    folder of the study's jobs, ``planned``, which prep writes again whole with the stages the study
    makes now."""
    opened, study = derived.opened, derived.study.address.name
    current = {p.folder.resolve() for p in placed.values()}
    made = {Path(f).resolve() for f in planned}
    engine_of: dict[Path, str | None] = {}
    found: list[Path] = []
    for (_, kind, _), folder in sorted(door.stages(opened, study, t.name).items()):
        held = identity.read(ctx, folder)
        engine_of[folder.resolve()] = held.value.record.engine if held.reads else None
        if folder.resolve() not in current and engine_of[folder.resolve()] in (None, derived.engine):
            found.append(folder)
    jobs: list[Path] = []
    for _, job in sorted(door.jobs(opened, study, t.name).items()):
        if job.resolve() in made:
            continue
        try:
            req = runs.request_of(ctx, job)
        except DefinitionError:
            continue
        held = [(job / s).resolve() for s in req.stages or ()]
        if not (set(held) & current) and all(engine_of.get(f) in (None, derived.engine) for f in held):
            jobs.append(job)
    return Unused(stages=found, jobs=jobs)


def unused_said(found: Unused) -> list[str]:
    """The folders no longer made, as a person reads them, each sentence formed by the message
    renderer (core.md § 12): one line for the stage folders, one for the job folders, each folder by
    its path; none where there are none (workflow.md § 7)."""
    said = []
    if found.stages:
        said.append(say("{count} no current case uses, kept: {folders}",
                        count=say(text.count(len(found.stages), "stage folder")), folders=found.stages))
    if found.jobs:
        said.append(say("{count} holding no stage the study still makes, kept: {folders}",
                        count=say(text.count(len(found.jobs), "job folder")), folders=found.jobs))
    return [str(s) for s in said]


# ------------------------------------------------------------------ a card's run part

def facts(ctx: Context, placed: Placed, shown: Any, seen: stages.Seen) -> list[Fact]:
    """What a person reads of a stage's run part (web.md § 7.6), the one builder of it: the
    environment its tool runs in and its folder, as ``placed`` places it, for a solve whether its
    newest run converged, which run its newest run took of each stage it takes from, and a run of
    sets' count, each by the label ``shown`` — `stages.toml`'s — gives it."""
    said = newest_said(ctx, seen)
    return [Fact(label=shown.environment, value=placed.environment),
            Fact(label=shown.folder, value=text.path(placed.folder)),
            *(Fact(label=getattr(shown, key), value=value) for key in ("converged", "read", "sets")
              if (value := said.get(key)))]


def newest_said(ctx: Context, seen: stages.Seen) -> dict[str, str]:
    """What a stage's newest run read, and, for a solve's — one holding a run-status record —
    whether its solver converged, in words (workflow.md § 7; models.md § 9.1); nothing for a stage
    with no run."""
    newest = seen.facts.newest
    if newest is None:
        return {}
    counted = runs.count(ctx, newest.run)
    return {"read": read_in_words(ctx, newest.run), "converged": run_converged(ctx, newest.run),
            "sets": runs.counted_words(counted) if counted else ""}


#: Whether a solve's solver converged, in the one word every command shows it by (models.md § 9.1, a
#: column of its own): a closed list, its one home — `yes`, each of its solves did; `no`, one did
#: not; `not reported`, the engine said nothing of one, or its record does not read; `not solved`,
#: its newest run did not finish.
Converged = Literal["yes", "no", "not reported", "not solved"]
YES, NO, NOT_REPORTED, NOT_SOLVED = get_args(Converged)


def run_converged(ctx: Context, run: Path) -> Converged | Literal[""]:
    """Whether a solve run's solver converged, in the one word every command shows it by
    (`converged`): from its run-status record — for a run of sets, each set's, `no` where one did
    not, `yes` where each did (jobs.md § 5.6) — nothing for a run that holds none."""
    try:
        names = runs.request_of(ctx, run).sets
    except DefinitionError:    # a request that does not read: its run's own words say why
        names = None
    held = [run_status(ctx, run / n) for n in names] if names else [run_status(ctx, run)]
    if not any(h.there for h in held):
        return ""
    said = [converged(h) for h in held]
    return NO if NO in said else YES if all(s == YES for s in said) else NOT_REPORTED


def read_in_words(ctx: Context, run: Path) -> str:
    """What a run took, from its record of what it took, read by its one model through the run door,
    in words the message renderer forms (jobs.md § 5.1; core.md § 12): for each file, one sentence —
    the file, the stage and the run it was taken from, each stage by its kind and its ID's first
    digits (`stages.label`), and whether `--from` named it or which run's record led to it; nothing for
    a run that takes nothing."""
    held = runs.shared(ctx, run)
    said = []
    for s in held.value.shares if held.reads else []:
        source = (run / s.run).resolve()
        led = (run.parent / s.through).resolve() if s.through else None
        how = (say("as `--from` named it") if s.named
               else say("through {stage}'s {run}", stage=stages.label(ctx, led.parent), run=led.name)
               if led is not None else say("its newest"))
        said.append(say("{file} from {stage} {run}, {how}", file=s.file, stage=stages.label(ctx, source.parent),
                        run=source.name, how=how))
    return str(lines(said, "; ")) if said else ""


def run_status(ctx: Context, run: Path) -> persist.Read:
    """A solve's run-status record in its run, read by its one model (models.md § 9.1): the artifact
    type `stages.toml` declares it by, `status`."""
    file = catalogue.artifacts(ctx)[catalogue.stages(ctx).status].file
    return persist.read_record(run / file, document(documents.STATUS))


def converged(held: persist.Read) -> Converged:
    """Whether a solve's solver converged, from its run-status record, in the one word every
    command shows it by (models.md § 9.1, a column of its own): `no` where one of its solves did
    not, `yes` where each did, `not reported` where the engine said nothing of one, or the record
    does not read."""
    found = list(held.value.converged.values()) if held.reads else []
    return NO if False in found else YES if found and all(found) else NOT_REPORTED


def drawn(ctx: Context, c: Checking, derived: Derived, placed: Mapping[str, Placed], t: ChosenMachine,
          seen: Mapping[str, stages.Seen], made: Mapping[tuple[str, str], StageOutput]) -> Graph:
    """The design layer's graph document (`workflow.graph.graph`), each card's run part laid over it
    from the machine's run facts (web.md § 7.6): its state, its word and its actions, its run's facts
    after the design facts it holds, never mixed with them — each stage as ``placed`` places it — and
    each output port's file in its newest finished run with the lines that open it."""
    g = designed.graph(ctx, c, derived)
    m, shown = stages.machine(ctx), catalogue.stages(ctx).shown
    nodes = []
    for node in g.nodes:
        now = seen[node.address]
        ports = [p.model_copy(update={"file": str(o.file), "actions": o.actions})
                 if p.side == "out" and (o := made.get((node.address, p.name))) is not None else p for p in node.ports]
        nodes.append(node.model_copy(update={
            "state": now.state.value, "shows": m.word(now.state), "ports": ports,
            "actions": [there(derived.opened, t, a) for a in stages.next_steps(ctx, now)],
            "facts": [*node.facts, *facts(ctx, placed[node.address], shown, now)]}))
    return g.model_copy(update={"nodes": nodes})
