"""A study's stages on one machine (jobs.md §§ 1, 1.2, 5.5; workflow.md §§ 3, 7, 8): the run layer laid
over the design layer's graph, which it reads and never changes (framework.md § 7.1).

Each stage placed on the machine (`on`): the environment its tool runs in, as the run layer's table
says, and its folder in the machine's run folder, `runs/<study>/<machine>/<kind>/<id>/` — the run
layer's own object, the design layer's stage holding neither (framework.md § 7.1); the study's jobs
there (`writing.jobs_of`); each stage seen through the opened run folder, the one gatherer of a
stage's facts (`jobs/folder.py`), a stage prep has not written yet placed where prep would write it
(`observed`) — the three in their one order (`on_machine`), which `study flow`, `study prep` and
`result show` read; each
output a stage's newest finished run holds, with the line that opens it (`outputs`); the stage and
job folders the study no longer makes (`unused`); each card's run part — its state, word, actions,
its run's facts apart from the design facts the card holds, and the line that opens its folder —
laid over the design layer's graph document (`drawn`); and the machine a step is for, where it is
not this one (`located`, `other`, `there`).
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Literal, Mapping, get_args

from femkit.core import persist, reports, states, text, view
from femkit.core.errors import Refusal
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import render_arguments
from femkit.core.sentence import Sentence, lines, say
from femkit.core.view import Fact, Graph
from femkit.definitions import catalogue
from femkit.definitions.stages import document
from femkit.engines.stages import documents
from femkit.jobs import folder as run_folder, prepare, runs, stages, writing
from femkit.jobs.folder import Placement, RunFolder
from femkit.jobs.prepare import ChosenMachine
from femkit.jobs.requests import STUDY_FLOW
from femkit.projects import door
from femkit.projects.checking import Checking
from femkit.projects.door import Opened
from femkit.workflow import graph as designed
from femkit.workflow.graph import Derived
from femkit.jobs.writing import Placed
from femkit.models import inputs as solving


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


def opened(ctx: Context, derived: Derived, t: ChosenMachine) -> RunFolder:
    """The study's run folder on the machine ``t``, opened once in the invocation (jobs.md § 1), with
    the engine the command was asked, which a stage keyed by none carries in its next steps."""
    return run_folder.opened(ctx, derived.opened, derived.study.address.name, t.name, derived.engine)


def observed(ctx: Context, derived: Derived, placed: Mapping[str, Placed], planned: list[writing.PlannedJob],
             t: ChosenMachine, held_back: Mapping[str, tuple[tuple, tuple[str, ...]]] | None = None
             ) -> dict[str, states.Seen]:
    """Each stage seen through the machine's opened run folder (jobs.md §§ 1, 5.5), by its address, in
    the order derived — a stage after every stage it takes from — in its folder, as ``placed`` places
    it, each read from the run folder itself; a stage prep has not written yet placed where prep
    would write it: its job the one that holds it, and each stage it takes from in another job. At
    prep, ``held_back``: what prep's own match holds each stage back by, with the other engines that can
    solve its case, by its address, in place of the held-back record it writes (workflow.md § 6);
    for every other reader, none: that record."""
    holder, rf = job_of(planned), opened(ctx, derived, t)
    out: dict[str, states.Seen] = {}
    for s in derived.stages.values():
        sources = list({i.source.address: i.source for i in s.takes.values()}.values())
        mine = holder.get(s.address)
        others = tuple(placed[x.address].folder for x in sources if holder.get(x.address) is not mine)
        placement = Placement(address=s.address, engine=s.record.engine, job=mine.folder if mine is not None else None,
                              sources=others, takes=tuple(placed[x.address].folder for x in sources),
                              **({} if held_back is None else dict(zip(("held_back", "solvers"),
                                                                   held_back.get(s.address, ((), ()))))))
        out[s.address] = rf.stage(placed[s.address].folder, placement)
    return out


def on_machine(ctx: Context, c: Checking, derived: Derived, t: ChosenMachine,
               held_back: Mapping[str, tuple[tuple, tuple[str, ...]]] | None = None
               ) -> tuple[dict[str, Placed], list[writing.PlannedJob], dict[str, states.Seen]]:
    """The study's stages on the machine ``t`` (jobs.md §§ 1, 1.2, 5.5), in their one order: each
    placed (`on`); the study's jobs in its run folder, each holding its stages (`writing.jobs_of`);
    and each stage seen, its job the one that holds it (`observed`) — what `study flow`, `study prep`
    and `result show` each read — at prep, ``held_back``, what prep holds back (`observed`)."""
    placed = on(ctx, derived, t)
    planned = writing.jobs_of(ctx, derived.opened, c, derived, placed, t.name)
    return placed, planned, observed(ctx, derived, placed, planned, t, held_back)


# ------------------------------------------------------------------ a step on the machine's own

def located(opened: Opened, t: ChosenMachine, path: Path) -> str:
    """A folder or a file of the project as a line on the machine names it: on this machine, by its
    full path (jobs.md § 1); on another, by its path from the project's folder, which that line is
    typed in, as the project forms it (workflow.md § 7)."""
    return str(path) if t.here or not Path(path).is_relative_to(opened.project.folder) \
        else opened.project.relative(Path(path))


def other(opened: Opened, t: ChosenMachine) -> view.OtherMachine | None:
    """The machine ``t`` as a step for it is made (workflow.md § 7; web.md § 7.2): none for this one;
    another by its name, its lines typed in the project's folder there."""
    return None if t.here else view.OtherMachine(t.name, opened.project.folder)


def there(opened: Opened, t: ChosenMachine, action: view.Action) -> view.Action:
    """A next step as the machine takes it (workflow.md § 7; web.md § 7.2), by the core's one way
    (`view.at`)."""
    return view.at(action, other(opened, t))


# ------------------------------------------------------------------ the outputs, opened

@dataclass(frozen=True)
class StageOutput:
    """A stage's output as its newest finished run holds it (workflow.md § 8): its file, and the
    lines that open it."""

    file: Path
    actions: list[view.Action]


def outputs(ctx: Context, derived: Derived, t: ChosenMachine, seen: Mapping[str, states.Seen]
            ) -> tuple[dict[tuple[str, str], StageOutput], list[Issue]]:
    """Each output a stage's newest finished run holds, by the stage's address and the output's
    role (workflow.md § 8): its file, opened as its artifact type says; where the record cannot
    enter that environment, the file alone, and why as a finding, once."""
    artifacts = catalogue.artifacts(ctx)
    out: dict[tuple[str, str], StageOutput] = {}
    said: dict[tuple, Issue] = {}
    for s in derived.stages.values():
        now = seen[s.address]
        run = now.facts.newest.run if stages.finished(now) else None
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
    rf = opened(ctx, derived, t)
    current = {p.folder.resolve() for p in placed.values()}
    made = {Path(f).resolve() for f in planned}
    engine_of: dict[Path, str | None] = {}
    found: list[Path] = []
    for _, folder in sorted(rf.stages().items()):
        held = rf.record(folder)
        engine_of[folder.resolve()] = held.value.record.engine if held.reads else None
        if folder.resolve() not in current and engine_of[folder.resolve()] in (None, derived.engine):
            found.append(folder)
    jobs: list[Path] = []
    for _, job in sorted(rf.jobs().items()):
        req = rf.asked(job)
        if job.resolve() in made or req is None:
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
        said.append(reports.line(STUDY_FLOW, "unused_stages", count=say(text.count(len(found.stages), "stage folder")),
                                 folders=found.stages))
    if found.jobs:
        said.append(reports.line(STUDY_FLOW, "unused_jobs", count=say(text.count(len(found.jobs), "job folder")),
                                 folders=found.jobs))
    return said


# ------------------------------------------------------------------ a card's run part

def facts(ctx: Context, placed: Placed, shown: Any, seen: states.Seen,
          named: Callable[[Path], Any] | None = None) -> list[Fact]:
    """What a person reads of a stage's run part (web.md § 7.6), the one builder of it: the
    environment its tool runs in, as ``placed`` places it, for a solve whether its newest run
    converged, which run its newest run took of each stage it takes from — each stage as ``named``
    calls its folder — and a run of sets' count, each by the label ``shown`` — `stages.toml`'s — gives
    it. Its folder is no fact: the line that opens it is (`drawn`)."""
    said = newest_said(ctx, seen, named)
    return [Fact(label=shown.environment, value=placed.environment),
            *(Fact(label=getattr(shown, key), value=value) for key in ("converged", "read", "sets")
              if (value := said.get(key)))]


def newest_said(ctx: Context, seen: states.Seen, named: Callable[[Path], Any] | None = None) -> dict[str, str]:
    """What a stage's newest run read, each stage as ``named`` calls its folder, and, for a solve's — one
    holding a run-status record — whether its solver converged, in words (workflow.md § 7; models.md
    § 9.1); nothing for a stage with no run."""
    newest = seen.facts.newest
    if newest is None:
        return {}
    return {"read": read_in_words(ctx, newest.run, named), "converged": run_converged(ctx, newest),
            "sets": runs.counted_words(newest.sets) if newest.sets else ""}


#: Whether a solve's solver converged, in the one word every command shows it by (models.md § 9.1, a
#: column of its own): a closed list, its one home — `yes`, each of its solves did; `no`, one did
#: not; `not reported`, the engine said nothing of one, or its record does not read; `not solved`,
#: its newest run did not finish.
Converged = Literal["yes", "no", "not reported", "not solved"]
YES, NO, NOT_REPORTED, NOT_SOLVED = get_args(Converged)


def run_converged(ctx: Context, seen: runs.RunSeen) -> Converged | Literal[""]:
    """Whether a solve run's solver converged, in the one word every command shows it by
    (`converged`): from its run-status record — for a run of sets, each set's, `no` where one did
    not, `yes` where each did (jobs.md § 5.6) — nothing for a run that holds none. A run whose request
    does not read has its own words say why."""
    run, req = seen.run, seen.facts.request
    names = req.sets if req is not None else None
    held = [run_status(ctx, run / n) for n in names] if names else [run_status(ctx, run)]
    if not any(h.there for h in held):
        return ""
    said = [converged(h) for h in held]
    return NO if NO in said else YES if all(s == YES for s in said) else NOT_REPORTED


def read_in_words(ctx: Context, run: Path, named: Callable[[Path], Any] | None = None) -> str:
    """What a run took, from its record of what it took, read by its one model through the run door,
    in words the message renderer forms (jobs.md § 5.1; core.md § 12): for each file, one sentence —
    the file, the stage and the run it was taken from, each stage as ``named`` calls its folder — on
    the page as any text but its card calls it (web.md § 7.6) — else by its kind and its ID's first digits,
    as a command takes it back (`stages.label`), and whether `--from` named it or which run's record
    led to it; nothing for a run that takes nothing."""
    held = runs.shared(ctx, run)
    called = named or (lambda folder: stages.label(ctx, folder))
    said = []
    for s in held.value.shares if held.reads else []:
        source = (run / s.run).resolve()
        led = (run.parent / s.through).resolve() if s.through else None
        how = (say("as `--from` named it") if s.named
               else say("through {stage}'s {run}", stage=called(led.parent), run=led.name)
               if led is not None else say("its newest"))
        said.append(say("{file} from {stage} {run}, {how}", file=s.file, stage=called(source.parent),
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


def outcomes_said(o: Any, engine: str | None) -> str:
    """A stage's outcomes as a person reads them in a table's cell (translation.md § 5; models.md
    § 10.1), each sentence formed by the message renderer: its worst, with each line `unsupported`; each
    line left out; each written another way; and each written by a row no run has checked, with the
    note of such a row; nothing for a stage of no line."""
    if o.worst is None:
        return ""
    said = [say("{worst}: {lines}", worst=Sentence.plain(o.worst), lines=o.unsupported) if o.unsupported
            else Sentence.plain(o.worst)]
    said += [say("left out: {lines}", lines=o.left_out)] if o.left_out else []
    said += [say("written another way: {lines}", lines=o.approximated)] if o.approximated else []
    said += [say("{rows}: {note}", rows=[f"{key} at {at}" if at else key for key, at in o.unchecked],
                 note=solving.not_checked(engine))] if o.unchecked else []
    return str(lines(said, "; "))


def held_findings(seen: states.Seen, actions: list[view.Action]) -> list[Issue]:
    """The findings that hold a stage back, as the held-back record keeps them, each with the stage's
    next steps, ``actions`` (workflow.md § 6; jobs.md § 5.5, row 1): what a card and `case show` carry
    of it, the line and its row's reason; none for a stage not held back."""
    return [f.model_copy(update={"next": tuple(actions)}) for f in seen.facts.held_back]


def drawn(ctx: Context, c: Checking, derived: Derived, placed: Mapping[str, Placed], t: ChosenMachine,
          seen: Mapping[str, states.Seen], made: Mapping[tuple[str, str], StageOutput]) -> Graph:
    """The design layer's graph document (`workflow.graph.graph`), each card's run part laid over it
    from the machine's run facts (web.md § 7.6): its state, its word and its actions; for a stage held
    back, the findings that hold it back, each with its next steps (workflow.md § 6); its run's facts,
    in `run`, never mixed with the design facts its card holds — a stage it read as any text but its
    card calls it (`workflow.graph.named`), one the study no longer makes by its kind — and, where its folder
    is there, the line that opens it, `opens`, written for the machine (`other`) — each stage as
    ``placed`` places it — and each output port's file in its newest finished run with the lines that
    open it."""
    g = designed.graph(ctx, c, derived)
    shown = catalogue.stages(ctx).shown
    of_job = designed.named(ctx, c, derived)
    called = {placed[a].folder.resolve(): said for a, said in of_job.items()}

    def named(folder: Path) -> str:
        at = door.stage_at(ctx, folder)
        return called.get(folder.resolve()) or (at[1] if at is not None else folder.name)

    nodes = []
    for node in g.nodes:
        now = seen[node.address]
        ports = [p.model_copy(update={"file": str(o.file), "actions": o.actions})
                 if p.side == "out" and (o := made.get((node.address, p.name))) is not None else p for p in node.ports]
        actions = [there(derived.opened, t, a) for a in now.next]
        nodes.append(node.model_copy(update={
            "state": now.state.value, "shows": now.word, "ports": ports, "actions": actions,
            "issues": [*node.issues, *held_findings(now, actions)],
            "run": facts(ctx, placed[node.address], shown, now, named),
            "opens": view.entering(located(derived.opened, t, placed[node.address].folder), other(derived.opened, t))
            if now.facts.there else None}))
    return g.model_copy(update={"nodes": nodes})
