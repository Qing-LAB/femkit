"""The commands that read or make stages (workflow.md § 7), each declared here, the lowest layer
that reads stages: `case list`, a study's cases alone, whose rules stay the models' (models.md
§ 11.1); `study flow`, a study's workflow graph for one engine, drawn without a machine, the run
facts of the machine's run folder laid over it; `study prep`, the one step between a written study
and its launch; `case show`; and `project save`, of the page alone, a file written exactly as the
person typed it, its plan the change's impact (`impact`, § 10; projects.md § 7). `project check`
reads no stage, so the models declare it beside `project graph` (models.md § 11.1). Each opens the
project once, by its path from the projects root or by the folder the command runs in (projects.md
§ 1). An operation's docstring is its command's help, in the person's words.

`study prep`'s steps — definitions, cases, stages, each solve's input, machine, jobs — are one
table, `PREP`, stated once, in the chain's order (framework.md § 7.3): its plan runs each in
order, each deciding within what the ones before it fixed, every job folder's prepare planned in
memory (jobs.md § 3), so every refusal comes before anything is written; its plan holds a step for
each thing it writes, and its apply writes each by the step of the table that planned it. The
stages need no machine: only folder writing, the jobs step, waits for it, and a refusal of the
machine step refuses prep, writing nothing. What it does to a stage is the stage table's own tasks
(workflow.md § 6) — which it does, whether a stage is placed behind what it waits on, the state's
(`state.tasks`) — and whether a stage's request, or a job's, is stated again, folder writing's and
the jobs domain's (`folder_writing.restated`, `folders.restated_job`); how its stages become its
meshing jobs' batches and sequences is folder writing's (`folder_writing.job`): this module
conducts them. The engine that solves is the request's, `--engine`, which no file names and which
is required — with none, prep and `study flow` are refused, `engine-unchosen`, with each engine that
can solve the study by the models' one rule (`study.solvers`) as a next step. It is checked first —
one femkit declares, `no-such-engine`, and one whose plan realises the study's mesh, its refusal the
error `no-input` at the study's `mesh` (§ 2.2) — and its outcome names it and what each kind of its
stages stands at (`chosen.engine`, `_engine`). Its outcome names the machine first, lists the folders of
the machine's run folder the study's files no longer make, and its next steps are the launch the
state of each job not launched yet that holds the study's stages allows, as the jobs domain reads
it, its heading the outcome's.

The project's computed definitions are computed by `project check` and `project graph` — in
memory, writing nothing of the project's — and by prep's first step, which keeps their values for its study,
`computed/<study>/definitions.nc`, each run once per plan by what it rests on (models.md § 3);
`case list` and `study flow` take them as prep keeps them, and a case resting on one not kept in
sync waits for prep, said as a finding.
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable, Mapping

from pydantic import Field

from femkit.core import persist, text, view
from femkit.core.errors import Refusal, Refused, UsageError
from femkit.core.issues import Issue
from femkit.core.operations import PAGE_ALONE, Context, Outcome, Plan, Result, Step, operation, run_steps
from femkit.core.schema import Model, render
from femkit.core.sentence import Sentence, say, spoken
from femkit.definitions import catalogue
from femkit.definitions.meshers import route
from femkit.jobs import folders, makers, prepare, record, runs
from femkit.jobs.folders import Copied
from femkit.jobs.request import JobRequest, Resources
from femkit.jobs.requests import JOB_PREPARE
from femkit.models import axes, cases, definitions
from femkit.models.check import PREPS, StudyRow, checked, kept, opened_of, seen, studies, study_of
from femkit.models import study
from femkit.projects import door, names
from femkit.projects import state as part_state
from femkit.projects.addresses import Address, Stage as StageAddress
from femkit.projects.checking import Checking
from femkit.projects.door import Opened, ProjectPart
from femkit.projects.project import Library, Project
from femkit.projects.requests import ProjectRequest
from femkit.models import inputs as solving
from femkit.workflow import chosen, folder_writing, graph, identity, impact, state
from femkit.workflow.requests import CASE_LIST, CASE_SHOW, STUDY_FLOW, STUDY_PREP, CaseShowRequest, PrepRequest, StagesRequest
from femkit.projects.requests import PROJECT_SAVE, SaveRequest


# ------------------------------------------------------------------ case list

class CaseMaterial(Model):
    """One property of one assigned group's material in a case, where its material is found now,
    and how its data differs from what the material holds now (materials.md §§ 4, 6)."""

    group: str = Field(description="the group it fills")
    material: str = Field(description="the material, by name")
    found: str | None = Field(default=None, description="where the material is now: its name, `GLOBAL/<name>` "
                                                        "for your global library's; none if it is gone",
                              title="found now")
    property: str = Field(description="the property")
    dataset: str = Field(description="the dataset the case used, by its name")
    source: str | None = Field(default=None, description="the dataset's source, as the case holds it")
    changed: list[cases.DataChange] = Field(default_factory=list, description="for a case no longer made, how its "
                                            "data differs from the material's now", title="changed since",
                                            json_schema_extra={"doc": "materials.md § 6"})


class CaseRow(Model):
    id: str = Field(description="the case's ID: the SHA-256 of its content", title="case",
                    json_schema_extra={"doc": "models.md § 5.3"})
    point: dict[str, str] = Field(default_factory=dict, description="its axis values, as the study writes them; for "
                                                                    "a case no longer made, in display units or SI")
    made: bool = Field(default=False, description="whether its study makes it now; one it no longer makes is kept",
                       title="made now")
    why: str | None = Field(default=None, description="why its file does not load")
    materials: list[CaseMaterial] = Field(default_factory=list, description="each assigned group's material, with "
                                          "each property's dataset and source, and where the material is now",
                                          json_schema_extra={"doc": "materials.md § 6"})


class StudyCases(StudyRow):
    written: list[CaseRow] = Field(default_factory=list, description="every case written for the study, by its ID")


class CaseList(Result):
    project: str = Field(description="the project, by its path under the projects root")
    studies: list[StudyCases] = Field(default_factory=list, description="each study, whether `study prep` can make "
                                                                        "its cases now and, if not, why, with the "
                                                                        "cases written for it")
    next: list[view.Action] = Field(default_factory=list, description=PREPS,
                                    json_schema_extra={"doc": "projects.md § 8"})
    heading: str = Field(default="", description="the heading its next steps stand under")

    @property
    def report(self) -> view.Report:
        blocks: list[Any] = [view.Text(text=f"{self.project}: "
                                            f"{text.count(sum(len(s.written) for s in self.studies), 'case')} written")]
        for s in self.studies:
            state = f"makes {text.count(s.cases, 'case')}" if s.makes else f"`study prep` cannot make its cases: {s.why}"
            blocks.append(view.Text(text=f"{s.name}: {text.count(len(s.written), 'case')} written; {state}"))
            if s.written:
                blocks.append(view.Table.of(
                    CaseRow, [{"id": cases.short(w.id), "made": "yes" if w.made else "no",
                               "point": w.why or cases.at_point(w.point)}
                              for w in s.written], "id", "point", "made"))
            changed = [w for w in s.written if any(m.changed for m in w.materials)]
            if changed:
                verb = "holds" if len(changed) == 1 else "hold"
                blocks.append(view.Text(text=f"{text.count(len(changed), 'case')} of {s.name} no longer made {verb} "
                                             "material data that changed since; `study prep` writes new "
                                             "cases and keeps these"))
            filled = [(cases.short(w.id), m) for w in s.written for m in w.materials]
            if filled:   # each assigned group's material beside its case, by the case's ID
                blocks.append(view.Table.over(
                    [view.column(CaseRow, "id"), *(view.column(CaseMaterial, k) for k in (
                        "group", "material", "found", "property", "dataset", "source", "changed"))],
                    [{"id": case, "group": m.group, "material": m.material, "found": m.found or "nowhere",
                      "property": m.property, "dataset": m.dataset, "source": m.source or "",
                      "changed": "; ".join(map(str, m.changed))}
                     for case, m in filled]))
        if self.next:
            blocks.append(view.Next(label=self.heading, actions=self.next))
        return view.Report(blocks=blocks)


@operation(CASE_LIST, result=CaseList)
def case_list(req: ProjectRequest, ctx: Context) -> CaseList:
    """List each study's cases. Each case shows its axis values, whether the study still makes it,
    and its materials and datasets. Its stages are `study flow`'s. Changes nothing."""
    opened, c, found = checked(req, ctx)
    on_disk = cases.written(opened)
    out: list[StudyCases] = []
    unread: list[Issue] = []
    said = studies(ctx, opened, c, found)
    listed = {row.name: (row, made) for row, made, _ in said}
    unread += [w for _, _, w in said if w is not None]
    kind = opened.layout.kind_of(study.KEY)
    for name in sorted({*listed, *on_disk}):
        row, made = listed.get(name, (StudyRow(name=name, makes=False, why="no such study"), []))
        making = {m.id: m for m in made}
        part = opened.parts.get(str(Address(kind, name)))
        held_now = cases.now(c, part, on_disk.get(name, {}), set(making))
        rows = []
        for case_id, held in _in_order(part, made, on_disk.get(name, {})):
            if isinstance(held, str):
                rows.append(CaseRow(id=case_id, why=held))
                continue
            point = ({k: cases.as_written(v) for k, v in making[case_id].point.items()} if case_id in making
                     else {k: cases.shown(v, c.units, part.data.display if part is not None and part.data else ())
                           for k, v in held.point.items()})
            rows.append(CaseRow(id=case_id, made=case_id in making, point=point, materials=[
                CaseMaterial(group=f.group, material=f.material, found=f.found, property=f.property, dataset=f.dataset,
                             source=f.source, changed=list(f.differs))
                for f in held_now[case_id][0]]))
        out.append(StudyCases(**row.model_dump(), written=rows))
    return CaseList(project=opened.project.name, studies=out, issues=unread, heading=part_state.heading(ctx),
                    next=part_state.steps(seen(ctx, opened, c, found, said),
                                          [str(Address(kind, row.name)) for row, _, _ in said]))


def _recorded(ctx: Context, folder: Path, kind: str) -> tuple[identity.StageFile | None, Issue | None]:
    """The record of the stage of ``kind`` in ``folder``, as its `stage.json` says (workflow.md § 4);
    where it says nothing that reads — no such file, one that does not read in the shape femkit
    writes, or one naming another kind than its folder's — a finding naming that file instead, so
    no stage is passed over unsaid."""
    file = identity.file(ctx, folder)
    held = identity.read(ctx, folder)
    if held.reads and held.value.kind == kind:
        return held.value, None
    why = (say("is not there") if not held.there else held.problem if not held.reads
           else say("names the stage kind {named}, in a {kind} stage's folder", named=held.value.kind,
                    kind=spoken(kind)))
    return None, Issue(severity="warning", code=state.UNREADABLE, subject=str(file),
                       sentence=say("{file} {why}, so the stage in {folder} cannot be read", file=Path(file), why=why,
                                    folder=Path(folder)))


def _unread(ctx: Context, derived: graph.Derived) -> list[Issue]:
    """A finding for each stage of ``derived`` whose folder is there, in the run folder of the
    machine laid over it, and whose `stage.json` does not read (workflow.md § 4)."""
    return [issue for s in derived.stages.values() if s.folder is not None and s.folder.is_dir()
            for issue in [_recorded(ctx, s.folder, s.kind)[1]] if issue is not None]


@dataclass(frozen=True)
class FoundStage:
    """A stage of a study as a run folder holds it (workflow.md § 4): the machine whose run folder
    holds it, its kind, its ID, its folder, its record and its state."""

    machine: str
    kind: str
    id: str
    folder: Path
    held: identity.StageFile
    seen: state.Seen

    @property
    def key(self) -> tuple[str, str, str]:
        return self.machine, self.kind, self.id


def _stages(ctx: Context, opened: Opened, study_name: str, unread: list[Issue]) -> list[FoundStage]:
    """A study's stages as the run folder of each machine holds them (workflow.md § 4): each found
    by its `stage.json`, read by its model — never by forming an ID — with its record and its
    state; each observed, and listed, after every stage it takes from in its run folder, as its
    `stage.json` names them — one of another job's kind waited on until it finished, one of its own
    job's kind unless placed before it in the job that holds it (§ 6). A folder whose `stage.json`
    does not read adds its finding to ``unread``."""
    job = {k: d.job for k, d in catalogue.stages(ctx).kinds.items()}
    found: dict[tuple[str, str, str], tuple[Path, identity.StageFile]] = {}
    for key, folder in sorted(door.stages(opened, study_name).items()):
        held, issue = _recorded(ctx, folder, key[1])
        if held is not None:
            found[key] = (folder, held)
        else:
            unread.append(issue)
    seen: dict[tuple[str, str, str], state.Seen] = {}

    def observed(key: tuple[str, str, str]) -> state.Seen:
        if key not in seen:
            folder, held = found[key]
            took = [(key[0], t.kind, t.id) for t in held.takes_from.values()]
            sources = [(observed(k), k[1]) for k in dict.fromkeys(took) if k in found]
            seen[key] = state.observe(ctx, str(StageAddress(study_name, key[1], key[2])), folder,
                                      project=opened.project.name, study=study_name, target=key[0],
                                      takes_from=[s for s, k in sources if job.get(k) != job.get(held.kind)],
                                      along=[s for s, k in sources if job.get(k) == job.get(held.kind)])
        return seen[key]

    for key in found:
        observed(key)
    return [FoundStage(*key, folder=found[key][0], held=found[key][1], seen=seen[key]) for key in seen]


def _case_stages(staged: list[FoundStage], case_id: str) -> list[FoundStage]:
    """Of a study's stages, each a case's: its solves, by the case each is made from, then every
    stage they take from, each in turn, and every stage that takes from them, each in turn — in the
    same run folder, never another case's stage that takes from a stage the cases share — in the
    study's order."""
    by = {f.key: f for f in staged}
    solves = {f.key for f in staged if f.held.record.extras.case == case_id}

    def took(key: tuple[str, str, str]) -> set[tuple[str, str, str]]:
        return {(key[0], t.kind, t.id) for t in by[key].held.takes_from.values()}

    def closure(start: set, step) -> set:
        found, grew = set(start), True
        while grew:
            more = {k for k in by if k not in found and step(k, found)}
            found, grew = found | more, bool(more)
        return found

    up = closure(solves, lambda k, found: any(k in took(b) for b in found))
    down = closure(solves, lambda k, found: bool(took(k) & found))
    return [f for f in staged if f.key in up | down]


def _in_order(part: ProjectPart | None, made: list[cases.MadeCase], written: dict[str, cases.Case | str]
              ) -> list[tuple[str, cases.Case | str]]:
    """A study's written cases in the order `case list` shows them (models.md § 5.3): those the
    study makes now, then those it no longer makes, each group by its point's place in the cases'
    order (`axes.place`) — what is crossed unit by unit, a group stepping together as one, each
    step where the study makes it (`made`, in the order its points are made), a value it no longer
    makes after those, by its value — then by ID; a case whose file does not load last."""
    units = axes.crossed(part) if part is not None and part.data is not None else [
        (k,) for k in sorted({k for held in written.values() if not isinstance(held, str) for k in held.point})]
    listed = axes.steps(units, [m.case.point for m in made])

    def value(held: cases.Exact | str) -> tuple:
        """A value the study no longer lists, by its value: a quantity's or a number's, else its text."""
        q = cases.quantity(held)
        try:
            return 0, q.value if q is not None else Fraction(held)
        except (TypeError, ValueError):
            return 1, str(held)

    now = {m.id for m in made}

    def place(item: tuple[str, cases.Case | str]) -> tuple:
        case_id, held = item
        if isinstance(held, str):
            return 2, (), case_id
        return 0 if case_id in now else 1, axes.place(units, listed, held.point, value), case_id

    return sorted(written.items(), key=place)


# ------------------------------------------------------------------ a study's stages

def _maker(req: StagesRequest, opened: Opened) -> view.Action:
    """The action that writes a launch folder again, as its `maker.json` holds it: this command typed
    again, without its project, which the launch folder's own place gives it (jobs.md § 1.1) — so
    a project renamed, removed and restored, or a demo replaced, keeps its jobs' next steps."""
    held = chosen.again(req, opened, STUDY_PREP).call.request
    return view.command(STUDY_PREP, **{k: v for k, v in held.items() if k != "project"})


class FlowResult(Result):
    project: str = Field(description="the project, by its path under the projects root")
    study: str = Field(description="the study, by its name")
    target: str | None = Field(default=None, description="the machine whose run folder's facts are laid over the "
                                                          "stages; none where no machine can be read, a finding says "
                                                          "why")
    graph: view.Graph = Field(default_factory=view.Graph, description="each case's stages in a box, what flows "
                              "between them, and the files their finished runs wrote", json_schema_extra={"doc": "workflow.md § 3"})
    unused_stages: list[str] = Field(default_factory=list, description="each stage folder of the machine's run "
                                     "folder no current case uses, of this engine or none; femkit removes none",
                                     json_schema_extra={"doc": "workflow.md § 4"})
    unused_jobs: list[str] = Field(default_factory=list, description="each job folder of the machine's run folder "
                                   "holding no stage the study still makes; femkit removes none",
                                   json_schema_extra={"doc": "jobs.md § 1.2"})
    next: list[view.Action] = Field(default_factory=list, description="the next steps its stages allow",
                                    json_schema_extra={"doc": "workflow.md § 6"})
    heading: str = Field(default="", description="the heading its next steps stand under")

    @property
    def report(self) -> view.Report:
        nodes = self.graph.nodes
        cases_ = [b for b in self.graph.boxes if b.kind == view.CASE]
        head = f"{self.study}: {text.count(len(nodes), 'stage')}, {text.count(len(cases_), 'case')}"
        return view.Report(blocks=[
            view.Text(text=f"{head}, on {self.target}" if self.target is not None else head),
            self.graph,
            *(view.Text(text=line) for line in graph.unused_said(graph.Unused(
                stages=[Path(f) for f in self.unused_stages], jobs=[Path(f) for f in self.unused_jobs]))),
            *([view.Next(label=self.heading, actions=self.next)] if self.next else [])])


@operation(STUDY_FLOW, result=FlowResult)
def study_flow(req: StagesRequest, ctx: Context) -> FlowResult:
    """Show a study's stages in one engine. For the machine, each stage's state, folder and next
    step, a finished stage's outputs, and the folders the study no longer makes. Changes nothing
    but the record of an ended job."""
    opened, c, part, derived, waits = chosen.flowed(req, ctx, STUDY_FLOW)
    issues = [*derived.issues, *([waits] if waits else [])]
    try:
        t = chosen.machine(req, ctx, opened, part.address.name, STUDY_FLOW)
    except Refusal as exc:
        if not chosen.machine_step(exc):
            raise
        t = None
        issues.append(door.finding_of(opened, exc, "warning", say("no machine's runs are shown: {why}",
                                                                   why=exc.sentence)))
    seen, made_now, found = None, {}, graph.Unused()
    if t is not None:
        graph.on(ctx, derived, t)
        seen = graph.observed(ctx, derived, req.target)
        made_now, unopened = graph.outputs(ctx, derived, seen)
        found = graph.unused(ctx, derived)
        issues += [*_unread(ctx, derived), *unopened]
    drawn = graph.graph(ctx, derived, seen, made_now)
    steps = {a.command: a for n in drawn.nodes for a in n.actions}       # each step once, with its table's words
    return FlowResult(project=opened.project.name, study=req.study, target=t.name if t is not None else None,
                      graph=drawn, unused_stages=[str(f) for f in found.stages],
                      unused_jobs=[str(f) for f in found.jobs], next=list(steps.values()),
                      heading=state.machine(ctx).heading or "", issues=issues)


# ------------------------------------------------------------------ study prep

#: The code of prep's refusal of a study whose name has a step that is the machine's: its run folder
#: would lie inside another study's (projects.md § 5).
MACHINE_IN_NAME = "machine-in-name"
#: The codes of the notes prep says of what an engine does not take of what a study asks, on each
#: solve they concern, never a refusal (models.md § 7): a key of the mesh recipe the route's mesh
#: does not take; several ranks for an engine whose input is a program, each rank solving it whole.
RECIPE_NOT_TAKEN, WHOLE_ON_EACH_RANK = "recipe-not-taken", "whole-on-each-rank"


class PrepCase(Model):
    """One case `study prep` makes, as its report shows it (workflow.md § 7)."""

    id: str = Field(description="the case, by its ID", title="case", json_schema_extra={"doc": "models.md § 5.3"})
    point: str = Field(description="its axis values, as the study writes them")
    written: str = Field(description="whether it is written now, or was before")


class PrepValue(Model):
    """The project's computed definitions at one set of its constants, as `study prep` keeps them
    (models.md § 3)."""

    at: str = Field(default="", description="the constants that differ between sets, at this set; none for a single "
                                            "set")
    values: str = Field(description="every definition's value, in its unit")


class PrepRow(Model):
    stage: str = Field(description="the stage", json_schema_extra={"doc": "workflow.md § 4"})
    shows: str = Field(default="", description="its state's word, as its card shows it",
                       json_schema_extra={"doc": "web.md § 7.6"})
    state: str = Field(description="its state", json_schema_extra={"doc": "workflow.md § 6"})
    does: list[str] = Field(default_factory=list, description="what `study prep` does to it",
                            json_schema_extra={"doc": "workflow.md § 6"})
    describe: list[str] = Field(default_factory=list, description="the same, in words")
    folder: str = Field(description="its folder, for the machine prepped for",
                        json_schema_extra={"doc": "projects.md § 2"})


class PrepInput(Model):
    """One file of a solve's input as prep rendered it, shown before anything is written (models.md
    § 9.6; workflow.md § 7): the first solve's whole, and each other case's what differs from it."""

    stage: str = Field(description="the solve", json_schema_extra={"doc": "workflow.md § 4"})
    file: str = Field(description="the file of its input, by its name")
    text: str = Field(default="", description="for the first solve, the whole file, each value's origin in a "
                      "comment above it",
                      json_schema_extra={"doc": "models.md § 9.1"})
    against: str = Field(default="", description="for each other solve, the first solve, which it is compared with")
    differs: list[str] = Field(default_factory=list, description="for each other solve, the lines that differ from the "
                               "first's: `-` its line, `+` this one's")


class PrepJob(Model):
    """One job `study prep` writes, or states again (workflow.md §§ 5, 7): the sequence of its
    batches."""

    sequence: str = Field(description="the job, by its folder",
                          json_schema_extra={"doc": "jobs.md § 1.2"})
    batches: list[str] = Field(default_factory=list, description="its batches, by their folders' names")
    restated: str | None = Field(default=None, description="for a job an earlier prep wrote, how its resources "
                                                           "changed; none for a new one")




class PrepOutcome(Outcome):
    project: str = Field(default="", description="the project, by its path under the projects root")
    study: str = Field(default="", description="the study, by its name")
    engine: str | None = Field(default=None, description="the engine the study is prepped for",
                               json_schema_extra={"doc": "workflow.md § 7"})
    target: str | None = Field(default=None, description="the machine the stages were prepared for",
                               json_schema_extra={"doc": "workflow.md § 7"})
    added: list[str] = Field(default_factory=list, description="each case written, or to write, by its ID")
    kept: list[str] = Field(default_factory=list, description="each case it makes that was written already")
    points: dict[str, str] = Field(default_factory=dict, description="each case it makes, by its ID, with its axis "
                                                                     "values")
    values: list[PrepValue] = Field(default_factory=list, description="the computed definitions at each set of "
                                    "constants the study's sweep reaches", json_schema_extra={"doc": "models.md § 3"})
    stages: list[PrepRow] = Field(default_factory=list, description="each case's stages in the engine, each with "
                                                                    "its state, what was done to it and its folder")
    jobs: list[PrepJob] = Field(default_factory=list, description="each job written or updated, with its "
                                                                  "folders")
    inputs: list[PrepInput] = Field(default_factory=list, description="each solve's input: the first case's whole, "
                                    "with each value's origin, and for the others what differs", json_schema_extra={"doc": "models.md § 9.6"})
    next: list[view.Action] = Field(default_factory=list, description="the next steps: launch each job not launched "
                                    "yet, here or on the target machine; else `study flow`",
                                    json_schema_extra={"doc": "workflow.md § 7"})
    heading: str = Field(default="", description="the heading of its next steps")
    standing: list[str] = Field(default_factory=list, description="for each kind of stage: how many, in which state, "
                                "in which job",
                                json_schema_extra={"doc": "workflow.md § 7"})
    unused_stages: list[str] = Field(default_factory=list, description="each stage folder of the machine's run "
                                     "folder no current case uses, of this engine or none; femkit removes none",
                                     json_schema_extra={"doc": "workflow.md § 4"})
    unused_jobs: list[str] = Field(default_factory=list, description="each job folder of the machine's run folder "
                                   "holding no stage the study still makes; femkit removes none",
                                   json_schema_extra={"doc": "jobs.md § 1.2"})

    @property
    def report(self) -> view.Report:
        """Its first line names the machine it prepped for first (workflow.md § 7); then the engine
        and what each kind of its stages stands at, from their states alone; then every value,
        every stage with what prep does to it and its folder, every job with its folders, and the
        folders the study no longer makes — what its plan shows before anything is written, where
        the outcome is the one its plan foresees, `planned`, saying what is to write, never
        written."""
        written = [j for j in self.jobs if j.restated is None]
        said, now = ("to write", "to write") if self.status == "planned" else ("written", "now")
        head = f"{self.study}: {text.count(len(self.added), 'case')} {said}, {len(self.kept)} kept"
        if self.target is not None:
            head = (f"for {self.target}, {head}; {text.count(len(self.stages), 'stage')}, "
                    f"{text.count(len(written), 'job')} {said}")
        blocks: list[Any] = [view.Text(text=head)]
        if self.standing:
            blocks.append(view.Text(text=f"in {self.engine}: " + "; ".join(self.standing)))
        blocks += [
            view.Table.of(PrepCase, [{"id": i, "point": self.points.get(i, ""), "written": now} for i in self.added]
                          + [{"id": i, "point": self.points.get(i, ""), "written": "before"} for i in self.kept],
                          "id", "point", "written")]
        if self.values:
            blocks.append(view.Table.of(PrepValue, [v.model_dump() for v in self.values], "at", "values"))
        if self.stages:
            blocks.append(view.Table.of(PrepRow, [{"stage": r.stage, "shows": r.shows, "state": r.state,
                                                   "does": ", ".join(r.describe), "folder": text.path(r.folder)}
                                                  for r in self.stages],
                                        "stage", "shows", "state", "does", "folder"))
        if self.jobs:
            blocks.append(view.Table.of(PrepJob, [{"sequence": text.path(j.sequence),
                                                   "batches": ", ".join(j.batches), "restated": j.restated or ""}
                                                  for j in self.jobs],
                                        "sequence", "batches", "restated"))
        for i in self.inputs:
            if not i.against:
                blocks += [view.Text(text=f"the input of {i.stage}, {i.file}: each value under its origin, and its "
                                          "parameters"), view.Code(text=i.text)]
            elif i.differs:
                blocks += [view.Text(text=f"the input of {i.stage}, {i.file}: what differs from {i.against}'s"),
                           view.Code(text="\n".join(i.differs))]
            else:
                blocks.append(view.Text(text=f"the input of {i.stage}, {i.file}: no difference from {i.against}'s"))
        blocks += [view.Text(text=line) for line in graph.unused_said(graph.Unused(
            stages=[Path(f) for f in self.unused_stages], jobs=[Path(f) for f in self.unused_jobs]))]
        if self.next:
            blocks.append(view.Next(label=self.heading, actions=self.next))
        return view.Report(blocks=blocks)


def _theirs(exc: Refusal, req: StagesRequest, opened: Opened) -> Refusal:
    """A refusal of `job prepare`'s, as `study prep`'s (workflow.md § 7): the refusal itself — its
    kind, code, subject and reason as they are — each next step that prepares a folder this
    command, with what it names."""
    exc.next = tuple(chosen.again(req, opened, STUDY_PREP, target=a.call.request.get("target", req.target))
                     if a.call is not None and a.call.operation == JOB_PREPARE.name else a for a in exc.next)
    return exc


@dataclass
class PlannedJob:
    """One of the study's jobs, as prep plans it (workflow.md §§ 5, 7, the jobs step): its sequence's
    launch folder; each launch folder's request it writes — the batches', then the
    sequence's — or, for a job a prep before wrote and not launched yet, each it states again, with
    each member's, and how its resources differ from the study's statement of its meshing job; and
    its prepare, planned in memory with every folder it prepares (jobs.md § 3)."""

    sequence: Path
    launches: dict[Path, JobRequest]
    preparation: prepare.Preparation
    members: dict[Path, JobRequest] = field(default_factory=dict)
    differs: str | None = None                # None: a job this prep writes


Row = tuple[graph.Made, state.Seen, list[str]]   # a stage, observed, and the tasks prep does to it


@dataclass
class Prep:
    """What `study prep` decides (workflow.md § 7), each step reading what the ones before it fixed
    and adding its own answer: the request; the project, its check frame, the study and every
    finding; the values at each point of the sweep; the cases it makes, those written, and those
    it writes in place of a case whose materials' data changed; its stages for the engine alone;
    each solve's input; the machine; each job's resources, as the study states them for it
    (workflow.md § 5); each stage observed in the machine's run folder with the tasks prep does to
    it, the request of each stage folder it writes or states again and the files of each it
    writes, how each restated one's resources change; each job it writes or states again; the
    folders of the run folder the study no longer makes; and every finding it carries."""

    req: PrepRequest
    opened: Opened
    c: Checking
    part: ProjectPart
    found: list[Issue]
    computing: definitions.Computing | None = None
    valued: list[cases.Valued] = field(default_factory=list)
    made: list[cases.MadeCase] = field(default_factory=list)
    written: dict[str, cases.Case | str] = field(default_factory=dict)
    renewed: dict[str, tuple[str, list[cases.Filled]]] = field(default_factory=dict)
    target: prepare.ChosenMachine | None = None
    rows: list[Row] = field(default_factory=list)
    derived: Any = None
    resources: dict[str, Resources] = field(default_factory=dict)
    inputs: dict[str, Any] = field(default_factory=dict)
    unwritable: dict[str, tuple[tuple[str, str], ...]] = field(default_factory=dict)   # each solve's refused
    requests: dict[Path, JobRequest] = field(default_factory=dict)
    files: dict[Path, dict[str, bytes]] = field(default_factory=dict)
    restated: dict[str, str] = field(default_factory=dict)
    jobs: dict[str, PlannedJob] = field(default_factory=dict)
    unused: graph.Unused = field(default_factory=graph.Unused)
    issues: list[Issue] = field(default_factory=list)

    def preparations(self) -> list[prepare.Preparation]:
        """Every prepare it plans: each job's — a stage it prepares is prepared with its job."""
        return [j.preparation for j in self.jobs.values()]

    def writing(self, folder: Path) -> prepare.Writing:
        """What the prepare planned for ``folder`` writes into it."""
        return next(w for p in self.preparations() for w in p.folders if w.folder == folder.resolve())

    def folders(self) -> list[Path]:
        """Every folder it writes or prepares: each stage's it writes, prepares or places, and each
        launch folder's of each job it writes or states again."""
        return list(dict.fromkeys([*(s.folder for s, _, does in self.rows if _writes(does)),
                                   *(w.folder for p in self.preparations() for w in p.folders)]))


def _writes(does: list[str]) -> bool:
    """Whether prep writes into a stage's folder on its own account (workflow.md § 7: "a step for
    each thing it writes"): it writes it, prepares it, or states its request again; a stage placed
    alone is the job's to prepare."""
    return bool({state.WRITE, state.PREPARE, state.RESTATE} & set(does))


def _alone(does: list[str]) -> bool:
    """Whether a stage is placed and neither written nor prepared on its own account — its request
    stated again, or not: what the job's prepare writes into it as a member is the job's
    (workflow.md § 6)."""
    return state.PLACE in does and not {state.WRITE, state.PREPARE} & set(does)


def _planned(p: Prep, ctx: Context, folder: Path, given: dict[Path, JobRequest]) -> prepare.Preparation:
    """A folder's prepare planned in memory for the target, on the requests ``given`` (jobs.md § 3) —
    every refusal of `job prepare`'s prep's — its findings carried."""
    try:
        planned = prepare.planned(ctx, str(folder), p.target.name, given)
    except Refusal as exc:
        raise _theirs(exc, p.req, p.opened) from None
    p.issues += planned.issues
    return planned


def _step_definitions(p: Prep, ctx: Context) -> None:
    """Prep's first step (workflow.md § 7): the study ready to make cases — refused while a part it
    uses does not load or has a finding — and every value resolved and validated at every point of
    its sweep, its computed definitions computed in `model_prep` at each distinct set of the
    constants, once per plan (models.md § 3): refused, `has-findings`, at a definition that does
    not compute, its file and line said; where `model_prep`'s state does not allow its use, by its
    one check, with that state's own next steps (envs.md § 2.2)."""
    cases.ready(ctx, p.c, p.part, p.found)
    p.computing = definitions.Computing(ctx, p.opened, definitions.declared(p.opened, ctx), study=p.req.study)
    p.valued = cases.values(p.c, p.part, p.computing)


def _computed(p: Prep, ctx: Context) -> list[PrepValue]:
    """The project's computed definitions at each set of its constants the sweep reaches, as prep
    computed them (models.md § 3): the constants that differ between the sets, and every computed
    definition, each said in its declared unit; none where it computes none."""
    ran = p.computing.ran if p.computing is not None else None
    if ran is None or ran.file is None:
        return []
    d, units = p.computing.d, catalogue.units(ctx)
    varies = [n for n in d.constants() if len({str(v[n]) for v in ran.values}) > 1]

    def said(values: dict, names: list[str]) -> str:
        return ", ".join(f"{n} = {definitions.shown(units, d, n, values[n])}" for n in names)

    return [PrepValue(at=said(v, varies), values=said(v, list(d.order))) for v in ran.values]


def _definitions_steps(p: Prep, ctx: Context) -> list[tuple[str, str]]:
    """One step where the study's kept values are not those just computed (models.md § 3): their
    file written whole, every value said in its declared unit; none for a project with no computed
    definition, or values kept as they are."""
    computed = _computed(p, ctx)
    if not computed or definitions.Keeping(ctx, p.opened, p.computing.d, p.req.study).entries() == \
            p.computing.ran.values:
        return []
    return [(p.req.study, f"write {door.definitions_file(p.opened, p.req.study)}: "
                          + "; ".join(f"at {v.at}: {v.values}" if v.at else v.values for v in computed))]


def _write_definitions(p: Prep, ctx: Context, key: str) -> None:
    """The study's kept values, written whole from what the plan computed (models.md § 3)."""
    door.copy_output(p.opened, door.definitions_file(p.opened, p.req.study), p.computing.ran.file)


def _step_cases(p: Prep, ctx: Context) -> None:
    """Its second: each case the study makes now, every value final; those written already; and
    each it writes in place of one whose materials' data changed (models.md § 5.3)."""
    p.made, waits = cases.made(p.c, p.part, p.valued)
    if waits:
        raise solving.Defect(f"{text.count(len(waits), 'point')} of {p.req.study} wait for computed values its "
                             "definitions step computed — femkit's defect")
    p.written = cases.written(p.opened).get(p.req.study, {})
    p.renewed = cases.renewed(p.c, p.part, p.written, {m.id for m in p.made})


def _step_stages(p: Prep, ctx: Context) -> None:
    """Its third: the study's stages for the engine alone, with no machine, every case as the cases
    step fixed it (`graph.derive`; workflow.md §§ 3, 4); and the notes on its solves of what the
    engine does not take of what the study asks (`_notes`)."""
    p.derived = graph.derive(ctx, p.opened, p.c, p.part, p.made, p.req.engine, p.found)
    p.issues += [*p.derived.issues, *_notes(p, ctx)]


def _notes(p: Prep, ctx: Context) -> list[Issue]:
    """What the engine does not take of what the study asks, each a note on the solves it concerns,
    never a refusal (models.md § 7): each key of the mesh recipe the study's recipe states whose row
    on the route of the engine's plan says the route does not take it — from that declared row; and,
    for an engine whose input is a program — its parser names femkit's main loop — a study whose
    solve asks more than one rank, the main loop running whole on each, so each rank solves the
    whole problem and writes the same files."""
    solves = [s for s in p.derived.stages.values() if s.handed is not None]
    if not solves:
        return []
    engine, study_name = p.req.engine, p.req.study
    concerns = say("{count} of {study} ({solves})", count=say(text.count(len(solves), "solve")), study=study_name,
                   solves=[cases.short(s.id) for s in solves])
    out: list[Issue] = []
    recipe = study.cites(p.c, "mesh", p.part.data.mesh)
    component = study.cites(p.c, "component", p.part.data.component)
    taken = route(p.c.plans[engine], study.given(component.data))
    for key, row in (taken.recipe.items() if taken is not None and recipe is not None else ()):
        stated = getattr(recipe.data, key, None)
        if row.status == "unsupported" and stated not in (None, {}, []):
            out.append(door.finding(p.opened, Address(recipe.address.kind, recipe.address.name, (key,)),
                                    code=RECIPE_NOT_TAKEN, severity="info",
                                    sentence=say("{engine} meshes without this recipe's {key}: {setting}. It concerns "
                                                 "{concerns}", engine=engine, key=key,
                                                 setting=Sentence.plain(row.setting), concerns=concerns)))
    definition = catalogue.environments(ctx)[p.c.engines[engine]]
    declared = catalogue.stages(ctx)
    job = declared.kinds[p.c.plans[engine].solve.kind].job
    ranks = graph.job_resources(ctx, p.opened, p.part, declared, job).ranks
    if definition.parser.solve is not None and ranks > 1:
        table = declared.jobs[job].resources
        out.append(door.finding(p.opened, Address(p.part.address.kind, study_name, (*table.split("."), "ranks")),
                                code=WHOLE_ON_EACH_RANK, severity="info",
                                sentence=say("{engine} runs femkit's main loop whole on each of the {ranks} asked: "
                                             "each rank solves the whole problem and writes the same files. It "
                                             "concerns {concerns}", engine=engine, ranks=say(text.count(ranks, "rank")),
                                             concerns=concerns)))
    return out


def _input(p: Prep, ctx: Context, s: graph.Made) -> folder_writing.SolveInput | None:
    """A solve's input, in prep's plan (models.md § 9.1): its engine's parser's write handed what the
    framework built — run here once for each solve, and nowhere else (workflow.md § 4) — its form
    rendered by femkit and checked against femkit's own list; none, its refused elements kept for
    the one refusal the inputs step ends with, where its writer refuses any (§ 7)."""
    definition = catalogue.environments(ctx)[p.c.engines[p.req.engine]]
    f = solving.parser(definition).write(s.handed)
    if f.refused:
        p.unwritable[s.address] = f.refused
        return None
    rendered = solving.render(f, s.handed)
    solving.check(s.handed, f, rendered, definition)
    return folder_writing.SolveInput(form=f, rendered=rendered)


def _step_inputs(p: Prep, ctx: Context) -> None:
    """Its fourth: each solve's input, made in the plan (`_input`), with no machine (workflow.md
    § 7); refused, in one refusal, where a solve's writer cannot write an element of it."""
    for s in p.derived.stages.values():
        given = _input(p, ctx, s) if s.handed is not None else None
        if given is not None:
            p.inputs[s.address] = given
    solving.writable(p.unwritable, p.req.engine)


def _step_machine(p: Prep, ctx: Context) -> None:
    """Its fifth: the machine and its run folder, chosen as `job prepare` chooses it (jobs.md § 3,
    step 2), and checked — the study's name has no step that is the machine's (projects.md § 5), its
    run folder keeps no copy of another machine's record (`machine-differs`, jobs.md § 1), and its
    record loads, is not stale, states its activation, names a manager kind femkit has. A refusal
    refuses prep, which writes nothing (workflow.md § 7)."""
    t = prepare.choose(ctx, p.req.target, lambda name: chosen.again(p.req, p.opened, STUDY_PREP, target=name))
    if t.name in names.steps(p.req.study):
        raise Refused(say("the study {study} has a step named {machine}, the machine it is prepared for: its run "
                          "folder would lie inside another study's; rename the study", study=p.req.study,
                          machine=t.name), code=MACHINE_IN_NAME,
                      subject=str(Address(p.part.address.kind, p.req.study)))
    chosen.held_to(ctx, p.opened, p.req.study, t)
    prepare.record_checked(ctx, t)
    p.target = t


def _step_jobs(p: Prep, ctx: Context) -> None:
    """Its sixth, folder writing, the one step that needs the machine (workflow.md § 7): the stages
    laid on the machine's run folder (`graph.on`), each observed with the tasks the stage table gives
    its state, each where its guard holds (`state.tasks`, § 6); the request and the files of each it
    writes, inside the job its kind rides, as the study states it — a solve's input as the plan
    holds it; the request of each it states again; the folders of the run folder the study's files
    no longer make (`graph.unused`). Then each job a prep before wrote, not launched yet, holding a
    stage of the study, whose launch folders state other resources than the study's statement of
    that job now does, or a stage of which this step states again — each launch folder's request
    stated again, and each other member's, and the job's prepare planned again (§ 5); then each of
    the study's jobs `stages.toml` declares that holds a stage this prep places, as folder writing
    forms it — its batches, their sequence where it holds several kinds' — and each job's prepare
    planned in memory, every folder it prepares, on the requests prep holds — so every refusal of
    `job prepare` comes before anything is written, as prep's (jobs.md § 3)."""
    derived = graph.on(ctx, p.derived, p.target)
    seen = graph.observed(ctx, derived, p.req.target)
    declared = catalogue.stages(ctx)
    for job in {s.declared.job for s in derived.stages.values()}:
        p.resources[job] = graph.job_resources(ctx, p.opened, p.part, declared, job)
    for s in derived.stages.values():                # a stage after every stage it takes from
        now = seen[s.address]
        job = p.resources[s.declared.job]
        request = folder_writing.restated(ctx, s, job) \
            if now.facts.there and not state.machine(ctx).idle(now.state) else None   # idle: refused below
        does = state.tasks(ctx, now, restated=request is not None)
        if state.WRITE in does:
            p.requests[s.folder], p.files[s.folder] = folder_writing.folder_of(ctx, s, job, p.inputs.get(s.address))
        if state.RESTATE in does:
            p.restated[s.address] = _differs(runs.request_of(ctx, s.folder).resources, request.resources)
            p.requests[s.folder] = request
        p.rows.append((s, now, does))
    p.issues += _unread(ctx, derived)
    p.unused = graph.unused(ctx, derived)
    for sequence in _holding(p):
        job_name = next(s.declared.job for s, now, _ in p.rows if now.facts.calculation is not None
                        and now.facts.calculation.launch == sequence)
        job = p.resources[job_name]
        stated = folders.restated_job(ctx, sequence, job, identity.resources(job))
        tree = {f.resolve() for f in folders.tree(ctx, sequence)}
        theirs = {f: r for f, r in p.requests.items() if f.resolve() in tree}
        if not stated and not theirs:
            continue
        preparation = _planned(p, ctx, sequence, {**stated, **theirs})
        p.jobs[sequence.name] = PlannedJob(sequence=sequence,
                                    launches={f: r for f, r in stated.items() if r.walk},
                                    members={f: r for f, r in stated.items()
                                             if not r.walk and f.resolve() not in {t.resolve() for t in theirs}},
                                    preparation=preparation,
                                    differs=_differs(runs.request_of(ctx, sequence).resources, job))
    for job_name, j in declared.jobs.items():
        kinds = [k for k in declared.ordered() if declared.kinds[k].job == job_name]
        members = [s for s, _, does in p.rows if state.PLACE in does and s.kind in kinds]
        if not members:
            continue
        sequence, launches = folder_writing.job(
            p.opened, p.req.study, p.target.name, members, kinds, {k: declared.kinds[k].batch for k in kinds},
            {k: "engine" in declared.kinds[k].per for k in kinds}, j.sequence, p.req.engine, p.resources[job_name])
        p.jobs[sequence.name] = PlannedJob(sequence=sequence, launches=launches,
                                    preparation=_planned(p, ctx, sequence, {**p.requests, **launches}))


def _holding(p: Prep) -> list[Path]:
    """Each launch folder not launched yet that a stage of the study goes in, `in_launch` — a prep's
    before (jobs.md § 5.5)."""
    return list(dict.fromkeys(now.facts.calculation.launch for _, now, _ in p.rows if now.facts.in_launch))


def _case_steps(p: Prep, ctx: Context) -> list[tuple[str, str]]:
    """One step for each case the study makes and has not written, each with its values."""
    return [(m.id, cases.described(p.opened, p.req.study, m, p.renewed)) for m in p.made if m.id not in p.written]


def _stage_steps(p: Prep, ctx: Context) -> list[tuple[str, str]]:
    """One step for each stage it writes into on its own account — writing, preparing, or stating
    its request again — its state and what prep does to it, in the stage table's sentences, how
    its resources change beside them where they are stated again (workflow.md §§ 6, 7); a stage it
    uses or leaves, or places alone, has none."""
    return [(s.address, f"{s.kind} {cases.short(s.id)}… {now.state.value}: "
             + ", ".join(state.said(ctx, v) for v in does)
             + (f" ({p.restated[s.address]})" if s.address in p.restated else ""))
            for s, now, does in p.rows if _writes(does)]


def _job_steps(p: Prep, ctx: Context) -> list[tuple[str, str]]:
    """One step for each job: one a prep before wrote, its launch folders' resources stated again —
    each stage in it whose request is stated again a step of the stages step — and the job prepared
    again; one it writes, its launch folders written and prepared, with each stage it places alone."""
    return [(key, f"update the resources of {key} and its batches ({j.differs}), and prepare it again for "
                  f"{p.target.name}" if j.differs is not None else
             f"write {', '.join(f.name for f in j.launches)} in {text.path(j.sequence.parent)}, and prepare them for "
             f"{p.target.name}") for key, j in p.jobs.items()]


def _write_case(p: Prep, ctx: Context, key: str) -> None:
    cases.write(p.opened, p.req.study, next(m for m in p.made if m.id == key))


def _write_stage(p: Prep, ctx: Context, key: str) -> None:
    """A stage's folder, by its tasks (workflow.md §§ 5, 6): its request stated again where its job's
    resources changed — how it runs changes, never what it runs (jobs.md § 1.1); written whole with
    its prepared files where it has none; its prepare committed where prep prepares it, with its
    job."""
    s, _, does = next(row for row in p.rows if row[0].address == key)
    if state.RESTATE in does:
        folders.restate(ctx, s.folder, p.requests[s.folder].resources)
    if state.WRITE in does:
        folders.write(ctx, s.folder, p.requests[s.folder], p.files[s.folder],
                      prepared=prepare.files_of(ctx, p.writing(s.folder)))
    elif state.PREPARE in does:
        prepare.commit(ctx, p.writing(s.folder))


def _write_job(p: Prep, ctx: Context, key: str) -> None:
    """A job: one a prep before wrote — each launch folder's and member's request stated again, and
    every folder it prepares committed again; one it writes — each stage it places alone prepared
    as the job's member, then each launch folder written whole with its prepared files and the
    action that writes it again, this command, as its maker's (jobs.md §§ 1.1, 1.2)."""
    j = p.jobs[key]
    if j.differs is not None:
        for folder, request in [*j.members.items(), *j.launches.items()]:
            folders.restate(ctx, folder, request.resources)
        for w in j.preparation.folders:
            prepare.commit(ctx, w)
        return
    alone = {s.folder.resolve() for s, _, does in p.rows if _alone(does)}
    for w in j.preparation.folders:
        if w.folder in alone:
            prepare.commit(ctx, w)
    for folder, request in j.launches.items():
        folders.write(ctx, folder, request, {}, prepared=prepare.files_of(ctx, p.writing(folder)),
                      maker=_maker(p.req, p.opened))


def _folder_steps(p: Prep, ctx: Context) -> list[tuple[str, str]]:
    """The jobs step's steps: one for each stage folder it writes into on its own account, then one
    for each job folder (workflow.md § 7, step 6)."""
    return [*_stage_steps(p, ctx), *_job_steps(p, ctx)]


def _write_folder(p: Prep, ctx: Context, key: str) -> None:
    """What the jobs step writes for one of its steps: a job folder by its name, else a stage's
    folder by its address."""
    (_write_job if key in p.jobs else _write_stage)(p, ctx, key)


@dataclass(frozen=True)
class PrepStep:
    """One step of prep (workflow.md § 7): its name; what it decides, in the plan, within what the
    steps before it fixed; the plan's steps it adds, each by its key and its words — one for each
    thing it writes; and what apply writes for each of them."""

    name: str
    decides: Callable[[Prep, Context], None]
    steps: Callable[[Prep, Context], list[tuple[str, str]]] = lambda p, ctx: []
    writes: Callable[[Prep, Context, str], None] | None = None


#: Prep's steps, in the chain's order, stated once (workflow.md § 7; framework.md § 7.3): its plan
#: runs each, and its apply writes each plan step by the one that planned it. The stages and each
#: solve's input need no machine; only folder writing, the jobs step, waits for it.
PREP = (
    PrepStep("definitions", decides=_step_definitions, steps=_definitions_steps, writes=_write_definitions),
    PrepStep("cases", decides=_step_cases, steps=_case_steps, writes=_write_case),
    PrepStep("stages", decides=_step_stages),
    PrepStep("inputs", decides=_step_inputs),
    PrepStep("machine", decides=_step_machine),
    PrepStep("jobs", decides=_step_jobs, steps=_folder_steps, writes=_write_folder),
)


def _engine(p: Prep, ctx: Context) -> None:
    chosen.engine(p.req, ctx, p.opened, p.c, p.part, STUDY_PREP)


def prepped(req: PrepRequest, ctx: Context) -> Prep:
    """Everything `study prep` decides (workflow.md § 7), the engine it names checked first
    (`_engine`), its steps run in order — once per invocation, so its apply writes what its plan
    decided — or its refusal, which writes nothing, the machine step's among them."""
    def decided() -> Prep:
        opened, c, part, found = study_of(req, ctx, compute=True)
        p = Prep(req=req, opened=opened, c=c, part=part, found=found)
        _engine(p, ctx)
        for step in PREP:
            step.decides(p, ctx)
        return p

    return ctx.cached(f"study.prep {persist.canonical_sha256(req.model_dump(mode='json'))}", decided)


def _stated(value: Any) -> str:
    """A resource as a request states it, or `unset`."""
    return "unset" if value is None else str(value)


def _differs(held: Resources, now: Resources) -> str:
    """How the resources a request states, ``held``, differ from those it states now, each changed
    one with its value before and after."""
    return ", ".join(f"{k} {_stated(getattr(held, k))} → {_stated(getattr(now, k))}"
                     for k in Resources.model_fields if getattr(held, k) != getattr(now, k))




def _next(p: Prep, ctx: Context) -> tuple[str, list[view.Action]]:
    """What `study prep`'s outcome offers next, once its machine step went on, and the sentence it is
    headed by (workflow.md § 7): the one function that gives each of the study's jobs' next steps
    (`following`)."""
    return following(ctx, p.opened, p.derived, p.target, p.req)


def after_job(ctx: Context, action: view.Action) -> list[view.Action]:
    """A job's next steps at its end (workflow.md § 5): the next steps `study prep` would end with
    now, for the study, engine and target its `maker.json` names — read from its stages' states in
    that machine's run folder; where its stages cannot form, the one reason's own next steps."""
    req = StagesRequest.model_validate({k: v for k, v in action.call.request.items()
                                        if k in StagesRequest.model_fields})
    try:
        opened, c, part, derived, _ = chosen.flowed(req, ctx, STUDY_PREP)
    except Refusal as exc:
        return list(exc.next)
    t = chosen.machine(req, ctx, opened, part.address.name, STUDY_PREP)
    return following(ctx, opened, graph.on(ctx, derived, t), t, req)[1]


#: What this module hands the jobs domain at femkit's start, in the one shape (framework.md § 5; api.md
#: § 6): its maker of launch folders, `study prep`, whose next steps at a job's end are `after_job`'s.
HANDS = makers.HandDown(makers=(makers.MakerSteps(STUDY_PREP.name, after_job),))


def following(ctx: Context, opened: Opened, derived: graph.Derived, t: prepare.ChosenMachine, req: StagesRequest
              ) -> tuple[str, list[view.Action]]:
    """The next steps of a study's stages in one engine, read from their states alone (workflow.md
    §§ 5, 7): for each job not launched yet that holds the study's stages and one of whose stages
    waits on no other job's, the launch its launch folder's state allows, as the jobs domain reads
    it (`folders.launch_step`) — a launch takes the members whose inputs finished and names those
    it leaves out, so one failed conversion never holds back the other solves — never one the
    target cannot make (`prepare.launches`), each saying where and how it runs, as the target's
    machine takes it (`graph.there`); while every stage of a job waits, no launch of it; once every
    stage of the study's last job finished, the closing step, `stages.toml`'s `closing`; otherwise
    `study flow`."""
    now_ctx = ctx.fresh()                      # read as the folders are now, after what was written
    seen = graph.observed(now_ctx, derived, req.target)
    waits = state.machine(now_ctx).states.waiting
    held: dict[Path, list[state.Seen]] = {}
    for s in derived.stages.values():
        now = seen[s.address]
        if now.facts.in_launch:
            held.setdefault(now.facts.calculation.launch, []).append(now)
    launches, steps = prepare.launches(ctx, t), []
    for folder, members in held.items():
        if all(m.state is waits for m in members) or not launches:     # a launch takes those whose inputs finished
            continue
        f, now = folders.observe(ctx, folder)
        top = f.prepared.value.launch if f.prepared is not None and f.prepared.reads and f.prepared.value.launch \
            else None
        whole = folders.at(folder, top) if top else folder
        f, now = folders.observe(ctx, whole)
        step = folders.launch_step(ctx, now, f)
        steps += [step] if step is not None and step not in steps else []
    declared = catalogue.stages(ctx)
    words = declared.next                       # in the workflow's own words (stages.toml)
    if steps:
        how = ", ".join([words.here, words.background] if t.here else [words.background])
        said = [a.model_copy(update={"note": "; ".join(filter(None, (a.note, how)))}) for a in steps]
        return words.launch, [graph.there(opened, t, a) for a in said]
    last = list(declared.jobs)[-1]
    done = [s for s in derived.stages.values() if s.declared.job == last]
    if done and all(state.finished(now_ctx, seen[s.address]) for s in done):
        values = {"project": opened.project.name, "study": derived.study.address.name, "engine": derived.engine}
        closing = declared.closing                # its operation registered: `schema check` holds it so
        return closing.heading, [view.command(view.verb(closing.operation), label=closing.describe,
                                              **{k: render(v, values) for k, v in closing.request.items()})]
    return words.stages, [chosen.again(req, opened, STUDY_FLOW)]


def _texts(p: Prep, ctx: Context) -> str:
    """A digest of every text prep would write (workflow.md § 7: "Its basis covers every text it
    would write"): each case's, the kept values a definitions file would hold — as they are
    compared, `kept_digest`, never the moment it would be written at — each request and file of
    each folder it writes or states again, and every file each prepare it plans writes."""
    texts = {f"case {m.id}": cases.case_id(m.case) for m in p.made if m.id not in p.written}
    texts |= {"definitions": definitions.kept_digest(p.computing.ran.values, definitions.attributes(
        ctx, p.computing.d, p.req.study))} if _definitions_steps(p, ctx) else {}
    requests = {**p.requests, **{f: r for j in p.jobs.values() for f, r in [*j.launches.items(), *j.members.items()]}}
    texts |= {f"{f} request": persist.digest(folders.request_text(ctx, r)) for f, r in requests.items()}
    texts |= {f"{f}/{name}": persist.digest(data) for f, held in p.files.items() for name, data in held.items()}
    texts |= {f"{w.folder}/{name}": persist.digest(data)
              for prep_ in p.preparations() for w in prep_.folders for name, data in prepare.files_of(ctx, w).items()}
    return persist.canonical_sha256(texts)


@operation(STUDY_PREP, result=PrepOutcome, subject="plan")
class StudyPrep:
    """Turn a study into its cases, stages and jobs, on one machine. Its three jobs, meshing,
    solving and observing, each start with `job launch`. Stages already made are reused, and folders
    the study no longer makes are listed and kept."""

    def observe(self, req: PrepRequest, ctx: Context) -> dict:
        """The cases the study makes and those written, each stage and its state, each job, the
        record of the machine, and a digest of every text it would write — so a file changed between
        the plan and its apply refuses the apply (api.md § 3)."""
        p = prepped(req, ctx)
        return {"cases": sorted(m.id for m in p.made), "written": sorted(p.written),
                "stages": {s.address: now.state.value for s, now, _ in p.rows},
                "jobs": sorted(p.jobs),
                "record": persist.sha256(record.path(p.target.name)) if p.target is not None else None,
                "texts": _texts(p, ctx)}

    def plan(self, req: PrepRequest, ctx: Context) -> Plan:
        """A step for each thing prep writes, in its steps' order (workflow.md § 7): each case it
        writes, each stage it writes into on its own account with its state and what it does to it,
        each job it writes or states again — and nothing else: a prep with nothing to write has no
        step. Its subjects: the project's, and every folder's it writes or prepares, so the runner
        holds each; its findings, each prepare's among them."""
        p = prepped(req, ctx)
        steps = [Step(id=f"{s.name}:{key}", describe=said) for s in PREP for key, said in s.steps(p, ctx)]
        return Plan(subjects=tuple(dict.fromkeys([p.opened.project.subject, *(runs.subject(f) for f in p.folders())])),
                    steps=tuple(steps), issues=list(p.issues))

    def outcome(self, plan: Plan, ctx: Context) -> PrepOutcome:
        """The outcome its plan foresees, `planned` (api.md § 3): what its preview shows — every
        value, every stage with what prep does to it, used and left ones included, every folder,
        every job, each case and job to write — built as its apply builds its outcome (`_outcome`);
        its next steps are read from the launch folders once they are written, so the preview offers
        none."""
        return _outcome(prepped(PrepRequest.model_validate(plan.request), ctx), ctx, plan, "planned", None)

    def apply(self, plan: Plan, ctx: Context, observer) -> PrepOutcome:
        req = PrepRequest.model_validate(plan.request)
        p = prepped(req, ctx)
        by_name = {s.name: s for s in PREP}

        def do(step: Step, where: Path):
            name, _, key = step.id.partition(":")
            by_name[name].writes(p, ctx, key)
            return "done", None

        status, log = run_steps(plan, ctx, observer, do)
        heading, steps = _next(p, ctx) if status == "done" else ("", [])
        return _outcome(p, ctx, plan, status, str(log), heading, steps)


def _outcome(p: Prep, ctx: Context, plan: Plan, status: str, log: str | None, heading: str = "",
             steps: list[view.Action] | None = None) -> PrepOutcome:
    """What prep decided, as its outcome (workflow.md § 7) — the one builder of it, for the plan's
    preview, `planned`, and the apply alike: the engine it was given, the cases, each with its values, the computed
    definitions' values, each stage with what prep does to it and its folder, each job with its
    launch folders; the cases and jobs written — or, planned, to write — only where no step failed."""
    done = status != "failed"
    return PrepOutcome(
        plan=plan, status=status, log=log, project=p.opened.project.name, study=p.req.study, engine=p.req.engine,
        target=p.target.name if p.target else None,
        added=[m.id for m in p.made if m.id not in p.written] if done else [],
        kept=[m.id for m in p.made if m.id in p.written],
        points={m.id: cases.at_point(m.point) for m in p.made}, values=_computed(p, ctx),
        stages=[PrepRow(stage=s.address, shows=state.machine(ctx).word(now.state) or "", state=now.state.value,
                        does=does, folder=str(s.folder), describe=[state.said(ctx, v) for v in does])
                for s, now, does in p.rows],
        jobs=[PrepJob(sequence=str(j.sequence), restated=j.differs,
                      batches=[f.name for f in j.launches if f != j.sequence])
              for j in p.jobs.values()] if done else [],
        inputs=_inputs(p), next=steps or [], heading=heading, standing=_standing(p, ctx),
        unused_stages=[str(f) for f in p.unused.stages], unused_jobs=[str(f) for f in p.unused.jobs])


def _inputs(p: Prep) -> list[PrepInput]:
    """Each solve's input prep writes, each file as rendered (models.md § 9.6; ADR 0027 decision
    16): the first solve's whole; each other's, what differs from the first's file of its name,
    line by line."""
    out: list[PrepInput] = []
    first: dict[str, tuple[str, str]] = {}
    written = {s.address for s, _, does in p.rows if state.WRITE in does}
    for address, given in [(a, g) for a, g in p.inputs.items() if a in written]:
        for name, r in given.rendered.items():
            if name not in first:
                first[name] = (address, r.text)
                out.append(PrepInput(stage=address, file=name, text=r.text))
                continue
            against, held = first[name]
            differs = [line for line in difflib.unified_diff(held.splitlines(), r.text.splitlines(), lineterm="", n=0)
                       if not line.startswith(("---", "+++", "@@"))]
            out.append(PrepInput(stage=address, file=name, against=against, differs=differs))
    return out


def _standing(p: Prep, ctx: Context) -> list[str]:
    """What each kind of the study's stages stands at, from their states alone, each said by the
    stage table's word for it, and the job that holds them (workflow.md § 7; ADR 0027 decision 16):
    `3 solve stages: 3 waiting, in job solves-elmer-potential_distribution-001`."""
    word = state.machine(ctx).word
    out = []
    for kind in catalogue.stages(ctx).ordered():
        mine = [(s, now) for s, now, _ in p.rows if s.kind == kind]
        if not mine:
            continue
        held: dict[str, int] = {}
        for _, now in mine:
            held[word(now.state)] = held.get(word(now.state), 0) + 1
        named = sorted({j.sequence.name for j in p.jobs.values() if j.differs is None
                        for f in j.launches.values() for m in (f.members or [])
                        if any(m.endswith(s.id) for s, _ in mine)})
        out.append(f"{text.count(len(mine), kind + ' stage')}: " + ", ".join(f"{n} {w}" for w, n in held.items())
                   + (f", in job {', '.join(named)}" if named else ""))
    return out


# ------------------------------------------------------------------ project save

class SaveOutcome(Outcome):
    project: str = Field(default="", description="the project, by its path under the projects root")
    address: str = Field(default="", description="the file saved, as the page names it",
                         json_schema_extra={"doc": "projects.md § 5"})
    file: str = Field(default="", description="the file: its path in the project, or its full path in your global "
                                              "library")

    @property
    def report(self) -> view.Report:
        """Its one line says whether the file is saved — or, planned, is to be — exactly as typed; the
        change's impact is its findings."""
        said = {"planned": "to be saved exactly as typed", "done": "saved exactly as typed"}.get(self.status,
                                                                                                "not saved")
        return view.Report(blocks=[view.Text(text=f"{text.path(self.file)}: {said}")])


@dataclass(frozen=True)
class Saving:
    """What a save writes (projects.md § 7): the project, where the file lies — the project, or the
    global library holding a part it names — the file's address, and the project as it is."""

    project: Project
    home: Project | Library
    address: Address
    opened: Opened

    @property
    def file(self) -> str:
        """The file, as a finding names it."""
        return door.file(self.opened, self.address).path


def _saving(req: SaveRequest, ctx: Context) -> Saving:
    """The project the request names, opened once in the invocation, and the file its address names
    — refused, `bad-address`, for an address that names no file a save writes."""
    def made() -> Saving:
        opened = opened_of(req, ctx)
        address = opened.layout.address(req.address)
        home = opened.libraries[address.kind].library if door.in_library(address) else opened.project
        return Saving(opened.project, home, address, opened)

    return ctx.cached(f"project.save {req.project} {req.address}", made)


@operation(PROJECT_SAVE, result=SaveOutcome, subject="plan", surfaces=PAGE_ALONE)
class ProjectSave:
    """Save a file exactly as you typed it in the page's editor. It first shows what the change
    does: what breaks, which stages are made anew, which cases change. A file changed since you
    opened it is not saved over."""

    def observe(self, req: SaveRequest, ctx: Context) -> dict:
        """The SHA-256 of every other file of the project, as opened: a change's impact rests on them,
        so one changed between the plan and its apply refuses the apply as stale (api.md § 3); the
        file saved is held to the SHA-256 the page opened it with, `file-changed` (projects.md § 7)."""
        s = _saving(req, ctx)
        held = {**s.opened.sha256, **{f: h.sha256 for f, h in s.opened.held.items()}}
        return {"files": persist.canonical_sha256({f: sha for f, sha in held.items() if f != s.file})}

    def plan(self, req: SaveRequest, ctx: Context) -> Plan:
        """One step, the file written exactly as typed; its findings, the change's impact
        (workflow.md § 10), shown before it writes and decided by the person — never a refusal for
        what the text says; refused, `file-changed`, where the file changed since the page opened it.
        Its subjects: the project's — and a global library's, for a file of a part it holds
        (materials.md § 4)."""
        s = _saving(req, ctx)
        door.unchanged(ctx, s.home, s.address, req.sha256)
        subjects = [s.project.subject, *([s.home.subject] if s.home is not s.project else [])]
        return Plan(subjects=tuple(subjects), issues=impact.of(ctx, s.project, s.address, req.text),
                    steps=(Step(id=f"save:{req.address}", describe=f"write {text.path(s.file)} exactly as typed"),))

    def apply(self, plan: Plan, ctx: Context, observer) -> SaveOutcome:
        req = SaveRequest.model_validate(plan.request)
        s = _saving(req, ctx)

        def do(step: Step, where: Path):
            door.save_text(ctx, s.home, s.address, req.text, req.sha256)
            return "done", None

        status, log = run_steps(plan, ctx, observer, do)
        return SaveOutcome(plan=plan, status=status, log=str(log), project=s.project.name, address=req.address,
                           file=s.file)


# ------------------------------------------------------------------ case show

class ShownRun(Model):
    stage: str = Field(description="the stage, by its kind and its ID's first digits")
    run: str = Field(description="the run, by its folder's name")
    shows: str = Field(default="", description="its state's word, as its card shows it",
                       json_schema_extra={"doc": "web.md § 7.6"})
    state: str = Field(description="its state", json_schema_extra={"doc": "jobs.md § 5.2"})
    words: str = Field(default="", description="what its records say, a warning such as `not-converged` "
                                               "among them", json_schema_extra={"doc": "jobs.md § 5.2"})
    read: str = Field(default="", description="what it read: each file it took from an earlier stage, and "
                                              "from which run",
                      json_schema_extra={"doc": "jobs.md § 5.1"})
    outcome: str = Field(default="", description="for a solve, how it ended: its outcome, whether it converged, "
                                                 "its result norm",
                         json_schema_extra={"doc": "models.md § 9.1"})


class ShownStage(Model):
    stage: str = Field(description="the stage, by its kind and its ID's first digits")
    engine: str = Field(default="", description="its engine, where it has one")
    shows: str = Field(default="", description="its state's word, as its card shows it",
                       json_schema_extra={"doc": "web.md § 7.6"})
    state: str = Field(description="its state", json_schema_extra={"doc": "workflow.md § 6"})
    prepared: str = Field(description="what it was prepared with: its environment and programs, and for a solve, "
                                      "its input's files and fidelity", json_schema_extra={"doc": "workflow.md § 7"})
    folder: str = Field(description="its folder")


class CaseShow(Result):
    project: str = Field(description="the project, by its path under the projects root")
    study: str = Field(description="the case's study")
    case: str = Field(description="the case, by its ID")
    point: str = Field(default="", description="its axis values")
    stages: list[ShownStage] = Field(default_factory=list, description="each stage of the case, in each engine")
    lines: list[str] = Field(default_factory=list, description="the case's line in each engine: each program's "
                             "serial, stage by stage", json_schema_extra={"doc": "workflow.md § 7"})
    runs: list[ShownRun] = Field(default_factory=list, description="each run of each stage, what it read and how it "
                                                                   "ended")
    next: list[view.Action] = Field(default_factory=list, description="the next steps its stages allow",
                                    json_schema_extra={"doc": "workflow.md § 6"})
    heading: str = Field(default="", description="the heading its next steps stand under")

    @property
    def report(self) -> view.Report:
        return view.Report(blocks=[
            view.Text(text=f"{self.case} of {self.study}: {self.point}; {text.count(len(self.stages), 'stage')}"),
            view.Table.of(ShownStage, [{**s.model_dump(), "folder": text.path(s.folder)} for s in self.stages],
                          "stage", "engine", "shows", "state", "prepared", "folder"),
            *(view.Text(text=line) for line in self.lines),
            *([view.Table.of(ShownRun, [r.model_dump() for r in self.runs], "stage", "run", "shows", "state", "words",
                             "read", "outcome")] if self.runs else []),
            *([view.Next(label=self.heading, actions=self.next)] if self.next else [])])


def _short(kind: str, id_: str) -> str:
    return f"{kind} {cases.short(id_)}"


def _run_outcome(ctx: Context, run: Path) -> str:
    """A solve run's run-status record in words (models.md § 9.1): its outcome, whether it
    converged, each result norm; nothing for a run that holds none."""
    held = graph.run_status(ctx, run)
    if not held.there:
        return ""
    if not held.reads:
        return f"its run-status record {held.problem}"
    said = [held.value.outcome, f"converged: {graph.converged(held)}"]
    said += [f"result norm of {s} {n:.6g}" for s, n in held.value.norm.items()]
    return ", ".join(filter(None, said))


@operation(CASE_SHOW, result=CaseShow)
def case_show(req: CaseShowRequest, ctx: Context) -> CaseShow:
    """Show one case in full, stage by stage and run by run. Each stage, on each machine, with its
    state and what it was prepared with; each run with what it read and how it ended. Changes
    nothing but the record of an ended job."""
    opened = opened_of(req, ctx)
    written = cases.written(opened)
    found = [(study_name, case_id) for study_name, held in written.items() if req.study in (None, study_name)
             for case_id in held if case_id.startswith(req.case)]
    if not found:
        raise UsageError(say("no case written for {study} has an ID starting {case}",
                             study=req.study if req.study else say("any study"), case=req.case),
                         (view.command(CASE_LIST, project=opened.project.name),), code="no-such-case",
                         subject=req.case)
    if len(found) > 1:
        raise UsageError(say("{case} matches {count}: give more of its ID, or its study", case=req.case,
                             count=say(text.count(len(found), "case"))), tuple(view.command(CASE_SHOW, project=opened.project.name, case=cid,
                                                         study=s) for s, cid in found),
                         code="case-ambiguous", subject=req.case)
    (study_name, case_id), = found
    unread: list[Issue] = []
    order = list(catalogue.stages(ctx).kinds)
    stages, runs_, steps = [], [], {}
    chain = sorted(_case_stages(_stages(ctx, opened, study_name, unread), case_id),
                   key=lambda f: (f.machine, order.index(f.kind)))
    registry = catalogue.programs(ctx)
    ran: list[tuple[FoundStage, dict[str, Copied]]] = []
    for f in chain:
        made = f.held
        held = folders.made_with(ctx, f.seen.facts.calculation) if f.seen.facts.calculation is not None else None
        prepared = [f"on {held.target}, in {held.environment}" if held is not None else f"on {f.machine}"]
        copies = _runs_with(ctx, f.seen)
        ran.append((f, copies))
        if copies:
            prepared.append("femkit's files " + ", ".join(f"{name} {c.serial} of {c.date}"
                                                          for name, c in copies.items()))
        if made.prepared:
            prepared.append("its input " + ", ".join(f"{n} {h[:12]}…" for n, h in made.prepared.input.items()))
            prepared.append(f"its fidelity {graph.NOT_MATCHED}")
        stages.append(ShownStage(stage=_short(made.kind, f.id), engine=made.record.engine or "",
                                 shows=state.machine(ctx).word(f.seen.state) or "", state=f.seen.state.value,
                                 prepared="; ".join(prepared), folder=str(f.folder)))
        steps |= {a.command: a for a in state.next_steps(ctx, f.seen) if a.command not in steps}
        for r in runs.runs(ctx, f.folder) if f.seen.facts.there else []:
            observed_ = runs.observe(ctx, r)
            runs_.append(ShownRun(stage=_short(made.kind, f.id), run=r.name, shows=observed_.shows,
                                  state=observed_.state.value,
                                  words=observed_.words, read=graph.read_in_words(ctx, r),
                                  outcome=_run_outcome(ctx, r)))
    held = written[study_name][case_id]
    part = opened.parts.get(str(Address(opened.layout.kind_of(study.KEY), study_name)))
    display = part.data.display if part is not None and part.data is not None else ()
    point = held if isinstance(held, str) else cases.at_point(
        {k: cases.shown(v, catalogue.units(ctx), display) for k, v in held.point.items()})
    return CaseShow(project=opened.project.name, study=study_name, case=case_id, point=point, stages=stages,
                    lines=_lines(ran, registry), runs=runs_, next=list(steps.values()),
                    heading=state.machine(ctx).heading or "", issues=unread)


def _runs_with(ctx: Context, seen: state.Seen) -> dict[str, Copied]:
    """Each file of femkit's code a stage runs, by its name in its folder, as its folder's or its
    finished run's `prepared.json` records it (`folders.made_with`; jobs.md § 3; workflow.md § 7):
    every copy but the monitor's, which watches the run and makes nothing; none for a stage with no
    folder, or none that reads."""
    f = seen.facts.calculation
    held = folders.made_with(ctx, f) if f is not None else None
    return {name: c for name, c in (held.copied.items() if held is not None else ())
            if c.path not in prepare.watched(ctx)}


def _lines(chain: list[tuple[FoundStage, dict[str, Copied]]], registry: Mapping[str, Any]) -> list[str]:
    """The case's line in each engine, on each machine's run folder (workflow.md § 7): each stage of
    ``chain``, in its order, by its kind, with each of femkit's programs it runs by its role
    (`folders.PROGRAM_ROLES`) — its command's by its serial alone — marked where the registry's
    serial is higher now, `mesh: 1 (now 2)`, or the registry holds it no more, `(gone now)`; a
    module it runs with only where it is marked, by its file's name; a stage no engine keys, the
    geometry, in every engine's line of its machine."""
    def said(made: FoundStage, copies: dict[str, Copied]) -> str:
        words = []
        for name, c in sorted(copies.items(), key=lambda x: (x[1].role is None, folders.PROGRAM_ROLES.index(
                x[1].role) if x[1].role is not None else 0, x[0])):
            entry = registry.get(c.path)
            now = entry.version.serial if entry is not None and entry.version is not None else None
            mark = " (gone now)" if entry is None else f" (now {now})" if now is not None and now > c.serial else ""
            if c.role is not None or mark:
                label = ("" if c.role == folders.COMMAND else f"{c.role} " if c.role is not None else f"{name} ")
                words.append(f"{label}{c.serial}{mark}")
        return f"{made.kind}: {', '.join(words)}" if words else made.kind

    lines = list(dict.fromkeys((f.machine, f.held.record.engine) for f, _ in chain
                               if f.held.record.engine is not None)) \
        or list(dict.fromkeys((f.machine, None) for f, _ in chain))
    machines = {m for m, _ in lines}
    return [(f"on {machine}, " if len(machines) > 1 else "")
            + (f"in {engine}: " if engine is not None and len(lines) > 1 else "")
            + " → ".join(said(f, c) for f, c in chain
                         if f.machine == machine and f.held.record.engine in (None, engine))
            for machine, engine in lines]
