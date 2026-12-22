"""The commands that read a study's stages on a machine, or write them (workflow.md § 7; jobs.md §§ 1.2,
3), each reading both layers, so each lies in the run layer (framework.md § 7.1): `study flow`, a
study's workflow graph for one engine, the design layer's, the run facts of the machine's run folder
laid over it (`flow`), live while a job or a run of it goes (`_live`); `study prep`, the one step
between a written study and its launch; `case show`; and `project save`, of the page alone, a file
written exactly as the person typed it, its plan the change's impact — the design layer's comparisons
(`workflow.impact`), each line said here with the run facts it reads: a built geometry's promise
(`_promise`), each study's workflow in each engine its run folders hold stages of, whether a replaced
stage's finished run is no longer used (`_workflow`), and a job still running a stage the change
replaces (`_jobs`). Each opens the project once — `study prep`'s basis once more (`_basis`) — by its
path from the projects root or by the folder the command runs in (projects.md § 1). An operation's
docstring is its command's help, in the person's words.

`study prep`'s steps — definitions, cases, stages, each solve's input, machine, jobs — are one
table, `PREP`, stated once, in the chain's order (framework.md § 7.3): its plan runs each in order,
each deciding within what the ones before it fixed, every folder's preparation planned in memory
(jobs.md § 3), so every refusal comes before anything is written; its plan holds a step for each
thing it writes, and its apply writes each by the step of the table that planned it. Its plan rests
on facts read and never computed, its basis (`_basis`): the files the study uses, its held-back
record, its run folder's states and the machine's record — so one changed before its apply refuses
the apply. The stages need no machine: only folder writing, the jobs step, waits for it,
and a refusal of the machine step refuses prep, writing nothing. What it does to a stage is the
stage table's own tasks (jobs.md § 5.5); the study's jobs — the geometry job and one for each
case — and each job's request, its resources by § 1.2's one rule and the line it ends with, are
folder writing's (`writing`): this module conducts them. The engine that solves is the request's,
`--engine`, required and checked first (`chosen.engine`). Its outcome names the machine first,
lists the folders of the machine's run folder the study's files no longer make, and its next steps
are both ways to run each job whose state allows a launch, by the one function that composes them
(`following`).

The project's computed definitions are computed by prep's first step, which keeps their values for
its study, `computed/<study>/definitions.nc`, each run once per plan by what it rests on (models.md
§ 3); `study flow` takes them as prep keeps them, and a case resting on one not kept in sync waits
for prep, said as a finding.
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping

from pydantic import Field

from femkit.core import actions, persist, reports, states, text, view
from femkit.core.errors import Refusal, Refused, UsageError
from femkit.core.issues import Issue
from femkit.core.operations import PAGE_ALONE, Context, Outcome, Plan, Result, Step, operation, run_steps
from femkit.core.schema import DefinitionError, Model, render
from femkit.core.sentence import Sentence, count, number_text, numeral, say, spoken
from femkit.definitions import catalogue
from femkit.programs.engines import form
from femkit.programs import documents
from femkit.geometry.steps import GROUPS, built, unheld
from femkit.jobs import flow, folder, folders, launch, layout, prepare, runs, stages, writing
from femkit.jobs.request import JobRequest, NextStep
from femkit.jobs.script import JobStage
from femkit.jobs.requests import (CASE_SHOW, JOB_LAUNCH, STUDY_FLOW, STUDY_PREP, CaseShowRequest,
                                  PrepRequest, StagesRequest)
from femkit.materials.assign import GROUP
from femkit.models import axes, cases, definitions, scripts
from femkit.models.check import named_study, opened_of, study_of
from femkit.models.parts import contract
from femkit.models import study
from femkit.models import inputs
from femkit.projects import door, names
from femkit.projects.addresses import Address, Job, Stage
from femkit.projects.checking import Checking
from femkit.projects.project import Library, Project
from femkit.projects.requests import PROJECT_SAVE, SaveRequest
from femkit.workflow import chosen, graph, held_back, identity, impact
from femkit.workflow.requests import CASE_LIST

#: The code of a stage that cannot be read: its `stage.json` (workflow.md §§ 4, 7).
UNREADABLE = "unreadable"


def _recorded(ctx: Context, rf: folder.RunFolder, stage_folder: Path, kind: str) -> tuple[identity.StageFile | None, Issue | None]:
    """The record of the stage of ``kind`` in ``stage_folder``, as its `stage.json` says, read once by its
    opened run folder ``rf`` (workflow.md § 4); where it says nothing that reads — no such file, one
    that does not read in the shape femkit writes, or one naming another kind than its folder's — a
    finding naming that file instead, so no stage is passed over unsaid."""
    file = identity.file(ctx, stage_folder)
    held = rf.record(stage_folder)
    if held.reads and held.value.kind == kind:
        return held.value, None
    why = (say("is not there") if not held.there else held.problem if not held.reads
           else say("names the stage kind {named}, in a {kind} stage's folder", named=held.value.kind,
                    kind=spoken(kind)))
    return None, Issue(severity="warning", code=UNREADABLE, subject=str(file),
                       sentence=say("{file} {why}, so the stage in {folder} cannot be read", file=Path(file), why=why,
                                    folder=Path(stage_folder)))


def _unread(ctx: Context, rf: folder.RunFolder, placed: Mapping[str, writing.Placed]) -> dict[str, Issue]:
    """A finding for each stage ``placed`` places whose folder is there, in the machine's run
    folder ``rf``, and whose `stage.json` does not read (workflow.md § 4), by the stage's address."""
    return {a: issue for a, pl in placed.items() if pl.folder.is_dir()
            for issue in [_recorded(ctx, rf, pl.folder, pl.stage.kind)[1]] if issue is not None}


@dataclass(frozen=True)
class FoundStage:
    """A stage of a study as a run folder holds it (workflow.md § 4): the machine whose run folder
    holds it, its kind, its ID, its folder, its record and its state."""

    machine: str
    kind: str
    id: str
    folder: Path
    held: identity.StageFile
    seen: states.Seen

    @property
    def key(self) -> tuple[str, str, str]:
        return self.machine, self.kind, self.id


def _stages(ctx: Context, rf: folder.RunFolder, unread: list[Issue]) -> list[FoundStage]:
    """A study's stages as its opened run folder ``rf`` holds them (workflow.md § 4): each found by the
    layout's form and its `stage.json`, read by its model — never by forming an ID — with its record
    and its state, seen by the run folder. A folder whose `stage.json` does not read adds its finding
    to ``unread``."""
    out = []
    for (kind, id_), stage_folder in sorted(rf.stages().items()):
        held, issue = _recorded(ctx, rf, stage_folder, kind)
        if held is None:
            unread.append(issue)
            continue
        out.append(FoundStage(rf.machine, kind, id_, folder=stage_folder, held=held, seen=rf.stage(stage_folder)))
    return out


def _case_stages(ctx: Context, staged: list[FoundStage], case: cases.Case,
                 writer: Any = None, whole: frozenset[str] = frozenset()) -> list[FoundStage]:
    """Of a study's stages, each a case's (workflow.md § 4): those fed its values — by their records,
    since no record names a case's ID, a solve's writer input among them, as ``writer`` gives it for
    the case at each set of its loop (`identity.of_case`), ``whole`` each definition declared an `int`
    — in each machine's run folder, in the study's order."""
    by = {f.key: f.held.record for f in staged}
    mine = identity.of_case(by, case, catalogue.units(ctx), lambda key, t: (key[0], t.kind, t.id), writer, whole)
    return [f for f in staged if f.key in mine]


# ------------------------------------------------------------------ a study's stages

class FlowResult(Result):
    project: str = Field(description="the project, by its path under the projects root")
    study: str = Field(description="the study, by its name")
    machine: str | None = Field(default=None, description="the machine whose run folder's facts are laid over the "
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
    next: list[actions.Action] = Field(default_factory=list, description="the next steps its stages allow",
                                       json_schema_extra={"doc": "workflow.md § 6"})
    heading: str = Field(default="", description="the heading its next steps stand under")

    @property
    def report(self) -> view.Report:
        nodes = self.graph.nodes
        cases_ = [b for b in self.graph.boxes if b.kind == view.CASE]
        counted = dict(study=self.study, stages=say(count(len(nodes), "stage")),
                       cases=say(count(len(cases_), "case")))
        return view.Report(blocks=[
            view.Text(text=reports.line(STUDY_FLOW, "counted_on", machine=self.machine, **counted)
                      if self.machine is not None else reports.line(STUDY_FLOW, "counted", **counted)),
            self.graph,
            *(view.Text(text=line) for line in flow.unused_said(flow.Unused(
                stages=[Path(f) for f in self.unused_stages], jobs=[Path(f) for f in self.unused_jobs]))),
            *([view.Next(label=self.heading, actions=self.next)] if self.next else [])])


@operation(STUDY_FLOW, result=FlowResult)
def study_flow(req: StagesRequest, ctx: Context) -> FlowResult:
    """Show a study's stages in one engine. For the machine, each stage's state, folder and next
    step, a finished stage's outputs, and the folders the study no longer makes. Changes nothing
    but the record of an ended job."""
    opened, c, part, (derived,), waits = chosen.flowed(req, ctx, STUDY_FLOW)
    issues = [*derived.issues, *([waits] if waits else [])]
    try:
        t = prepare.machine(req, ctx, opened, part.address.name, STUDY_FLOW)
    except Refusal as exc:
        if not prepare.machine_step(exc):
            raise
        t = None
        issues.append(door.finding_of(opened, exc, "warning", say("no machine's runs are shown: {why}",
                                                                   why=exc.sentence)))
    found, live = flow.Unused(), False
    if t is None:
        drawn = graph.graph(ctx, c, derived)
    else:
        placed, planned, seen = flow.on_machine(ctx, c, derived, t)
        rf = flow.opened(ctx, derived, t)
        made_now, unopened = flow.outputs(ctx, derived, t, seen)
        found = flow.unused(ctx, derived, placed, t, [j.folder for j in planned])
        issues += [*_unread(ctx, rf, placed).values(), *unopened, *[i for i in (rf.held_unread(),) if i is not None]]
        drawn, jobs = _job_boxes(ctx, rf, flow.drawn(ctx, c, derived, placed, t, seen, made_now), planned,
                                 flow.other(opened, t))
        live = _live(jobs, seen)
    steps = {a.command: a for n in drawn.nodes for a in n.actions}       # each step once, with its table's words
    return FlowResult(project=opened.project.name, study=req.study, machine=t.name if t is not None else None,
                      graph=drawn, unused_stages=[str(f) for f in found.stages],
                      unused_jobs=[str(f) for f in found.jobs], next=list(steps.values()),
                      heading=stages.machine(ctx).heading or "", issues=issues, live=live)


def _job_boxes(ctx: Context, rf: folder.RunFolder, drawn: view.Graph, planned: list[writing.PlannedJob],
               machine: actions.OtherMachine | None) -> tuple[view.Graph, list[states.Seen]]:
    """Each box of the graph as the job it is (jobs.md § 1.2: "A study's jobs are the boxes of its
    graph"): the job that holds its stages, both made by the one rule of where a stage lies
    (`graph.boxed`), so the job holding its first stage — its state's word and its next steps, the line
    it ends with among them once every stage finished, by the one function the job commands give them
    by (`writing.job_steps`), as ``machine`` takes them; the box keeping what a person calls it, the
    same with a machine or without (web.md § 7.6) — seen once by the opened run folder ``rf``, its
    stages as it saw them; a job prep has not written yet, from its stages as placed; a box holding no
    stage is left as it is. Beside the graph, each box's job as seen."""
    holder = flow.job_of(planned)
    jobs: list[states.Seen] = []

    def placed(b: view.Box) -> view.Box:
        job = holder.get(b.members[0]) if b.members else None
        if job is None:
            return b
        seen = rf.job(job.folder, [p.folder for p in job.stages], job.name)
        jobs.append(seen)
        return b.model_copy(update={"state": seen.state.value, "shows": seen.word,
                                    "actions": writing.job_steps(ctx, job.folder, seen, machine)})
    return drawn.model_copy(update={"boxes": [placed(b) for b in drawn.boxes]}), jobs


def _live(jobs: list[states.Seen], seen: Mapping[str, states.Seen]) -> bool:
    """Whether what `study flow` draws may change with no action of the page's (api.md § 2.3), from its
    run facts, never by a state's name: a job of its drawing goes, asked here by the one test of a job
    going — its newest start and that start's end record or cut-off record, as the opened run folder saw
    each box's job; one started on another host whose start has neither cannot be asked — or a run of
    one of its stages has started, not ended and not passed its wall, by the run's own records, as a
    stage run by hand does (`RunFacts.going`; jobs.md §§ 5.1, 5.2)."""
    return any(j.facts.going.going is True for j in jobs) or \
        any(s.facts.newest is not None and s.facts.newest.facts.going for s in seen.values())


# ------------------------------------------------------------------ study prep

#: The code of prep's refusal of a study whose name has a step that is the machine's: its run folder
#: would lie inside another study's (projects.md § 5).
MACHINE_IN_NAME = "machine-in-name"
#: The codes of the notes prep says of what an engine does not take of what a study asks, on each
#: solve they concern, never a refusal (models.md § 7): a key of the mesh recipe the route's mesher
#: does not take, or takes another way; several ranks for an engine whose input is a program, each
#: rank solving it whole; a line the engine writes by a row no run has checked (translation.md § 5); a
#: line its row writes another way, and one its row leaves out.
RECIPE_NOT_TAKEN, WHOLE_ON_EACH_RANK, NOT_CHECKED = "recipe-not-taken", "whole-on-each-rank", "not-checked"
APPROXIMATED, LEFT_OUT = "approximated", "left-out"
#: What prep says of a key of the mesh recipe the study's recipe states, by its row's outcome on a
#: mesher of the engine's route, where the mesher does not take it as written (models.md § 7;
#: translation.md § 6.5): taken another way, or left out, each with the row's note.
RECIPE_NOTED = {form.APPROXIMATED: "{engine} takes this recipe's {key} another way: {note}. It concerns {concerns}",
                form.LEFT_OUT: "{engine} meshes without this recipe's {key}: {note}. It concerns {concerns}"}
#: The warning of a line the engine cannot take, which holds back the solves it concerns (models.md
#: § 7; workflow.md § 6): one for each such line, its subject the line's origin.
MATCH_OPEN = "match-open"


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
    """One of the study's jobs as prep leaves it (jobs.md § 1.2; workflow.md § 7): its folder, its
    stages and its resources; whether prep writes it, or leaves it, a job going."""

    job: str = Field(description="the job, by its folder", json_schema_extra={"doc": "jobs.md § 1.2"})
    stages: int = Field(default=0, description="how many stages it holds")
    resources: str = Field(default="", description="what it asks: its counts, its wall and its memory")
    written: str = Field(default="", description="what prep does to it: writes it, or leaves a job going")


class PrepOutcome(Outcome):
    project: str = Field(default="", description="the project, by its path under the projects root")
    study: str = Field(default="", description="the study, by its name")
    engine: str | None = Field(default=None, description="the engine the study is prepped for",
                               json_schema_extra={"doc": "workflow.md § 7"})
    machine: str | None = Field(default=None, description="the machine the stages were prepared for",
                               json_schema_extra={"doc": "workflow.md § 7"})
    added: list[str] = Field(default_factory=list, description="each case written, or to write, by its ID")
    kept: list[str] = Field(default_factory=list, description="each case it makes that was written already")
    points: dict[str, str] = Field(default_factory=dict, description="each case it makes, by its ID, with its axis "
                                                                     "values")
    values: list[PrepValue] = Field(default_factory=list, description="the computed definitions at each set of "
                                    "constants the study's sweep reaches", json_schema_extra={"doc": "models.md § 3"})
    stages: list[PrepRow] = Field(default_factory=list, description="each case's stages in the engine, each with "
                                                                    "its state, what was done to it and its folder")
    jobs: list[PrepJob] = Field(default_factory=list, description="each of the study's jobs, with its stages and "
                                                                  "its resources, and what prep does to it")
    inputs: list[PrepInput] = Field(default_factory=list, description="each solve's input: the first case's whole, "
                                    "with each value's origin, and for the others what differs", json_schema_extra={"doc": "models.md § 9.6"})
    next: list[actions.Action] = Field(default_factory=list, description="the next steps: both ways to run each job "
                                       "whose state allows a launch, here or on the machine prepared for; else `study "
                                       "flow`",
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
        written = [j for j in self.jobs if j.written]
        planned = self.status == "planned"
        now = "to write" if planned else "now"
        counted = dict(study=self.study, cases=say(count(len(self.added), "case")), kept=numeral(len(self.kept)))
        head = (reports.line(STUDY_PREP, "planned" if planned else "written", **counted) if self.machine is None
                else reports.line(STUDY_PREP, "planned_on" if planned else "written_on", machine=self.machine,
                                  stages=say(count(len(self.stages), "stage")),
                                  jobs=say(count(len(written), "job")), **counted))
        blocks: list[Any] = [view.Text(text=head)]
        if self.standing:
            blocks.append(view.Text(text=reports.line(STUDY_PREP, "standing", engine=self.engine,
                                                      standing=Sentence.plain("; ".join(self.standing)))))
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
            blocks.append(view.Table.of(PrepJob, [{"job": text.path(j.job), "stages": str(j.stages),
                                                   "resources": j.resources, "written": j.written}
                                                  for j in self.jobs],
                                        "job", "stages", "resources", "written"))
        for i in self.inputs:
            named = dict(stage=Sentence.plain(i.stage), file=i.file)
            if not i.against:
                blocks += [view.Text(text=reports.line(STUDY_PREP, "input", **named)), view.Code(text=i.text)]
            elif i.differs:
                blocks += [view.Text(text=reports.line(STUDY_PREP, "differs", against=Sentence.plain(i.against),
                                                       **named)), view.Code(text="\n".join(i.differs))]
            else:
                blocks.append(view.Text(text=reports.line(STUDY_PREP, "same", against=Sentence.plain(i.against),
                                                          **named)))
        blocks += [view.Text(text=line) for line in flow.unused_said(flow.Unused(
            stages=[Path(f) for f in self.unused_stages], jobs=[Path(f) for f in self.unused_jobs]))]
        if self.next:
            blocks.append(view.Next(label=self.heading, actions=self.next))
        return view.Report(blocks=blocks)


@dataclass
class JobPlan:
    """One of the study's jobs as prep plans it (jobs.md §§ 1.2, 3): the job, its request and what
    prep writes into its folder — none for a job going, which prep leaves — whether its folder is new,
    and whether what prep writes differs from what it holds."""

    job: writing.PlannedJob
    request: JobRequest | None
    writing: prepare.Writing | None
    new: bool
    changed: bool


Row = tuple[graph.Made, states.Seen, list[str]]   # a stage, seen, and the tasks prep does to it


@dataclass
class Prep:
    """What `study prep` decides (workflow.md § 7), each step reading what the ones before it fixed
    and adding its own answer: the request; the project, its check frame, the study and every
    finding; the values at each point of the sweep; the cases it makes, those written, and those it
    writes in place of a case whose materials' data changed; its stages for the engine alone; each
    solve's input; the machine; each stage observed in the machine's run folder with the tasks prep
    does to it, what it writes into each folder it writes or prepares, and the request and files of
    each it writes whole; the study's jobs, each with what prep writes into it; the folders of the
    run folder the study no longer makes; and every finding it carries."""

    req: PrepRequest
    opened: door.Opened
    c: Checking
    part: door.ProjectPart
    found: list[Issue]
    computing: definitions.Computing | None = None
    valued: list[cases.Valued] = field(default_factory=list)
    made: list[cases.MadeCase] = field(default_factory=list)
    written: dict[str, cases.Case | str] = field(default_factory=dict)
    renewed: dict[str, tuple[str, list[cases.Filled]]] = field(default_factory=dict)
    machine: prepare.ChosenMachine | None = None
    placed: dict[str, writing.Placed] = field(default_factory=dict)   # each stage placed on the machine
    rows: list[Row] = field(default_factory=list)
    derived: Any = None
    inputs: dict[str, Any] = field(default_factory=dict)
    planned: list[writing.PlannedJob] = field(default_factory=list)
    writings: dict[Path, prepare.Writing] = field(default_factory=dict)
    refreshes: dict[Path, prepare.Refreshing] = field(default_factory=dict)   # each finished stage's programs
    requests: dict[Path, JobRequest] = field(default_factory=dict)
    files: dict[Path, dict[str, bytes]] = field(default_factory=dict)
    jobs: dict[str, JobPlan] = field(default_factory=dict)
    unused: flow.Unused = field(default_factory=flow.Unused)
    issues: list[Issue] = field(default_factory=list)
    holding: dict[str, Issue] = field(default_factory=dict)        # each line held back, by its origin: its warning
    held_back: dict[str, tuple[list[str], list[str]]] = field(default_factory=dict)   # each solve held back, by its
                                                                   # address: the lines, by origin; the other engines

    def folders(self) -> list[Path]:
        """Every folder it writes or prepares: each stage's, each finished stage's whose programs it
        refreshes, and each job's it writes."""
        return list(dict.fromkeys([*self.writings, *self.refreshes,
                                   *(j.job.folder for j in self.jobs.values() if j.writing)]))


def _writes(does: list[str]) -> bool:
    """Whether prep writes into a stage's folder (workflow.md § 7: "a step for each thing it
    writes"): it writes it, or prepares it."""
    return bool({stages.WRITE, stages.PREPARE} & set(does))


def _step_definitions(p: Prep, ctx: Context) -> None:
    """Prep's first step (workflow.md § 7): the study ready to make cases — refused while a part it
    uses does not load or has a finding — and every value resolved and validated at every point of
    its sweep, its computed definitions computed in `model_prep` at each distinct set of the
    constants, once per plan (models.md § 3): refused, `has-findings`, at a definition that does
    not compute, its file and line said; where `model_prep`'s state does not allow its use, by its
    one check, with that state's own next steps (envs.md § 2.2)."""
    cases.ready(ctx, p.c, p.part, p.found)
    d = definitions.declared(p.opened, ctx)
    computed = definitions.study_axes(p.opened, d, p.req.study)          # each axis its function computes
    p.computing = definitions.Computing(
        ctx, p.opened, d, study=p.req.study, axes=computed,
        units={key: axes.si_unit(p.c, axes.target(p.c, p.part, key)) or "1" for key in computed},
        known={key: list(p.c.axes[f]) for key, f in computed.items() if f in p.c.axes})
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

    def said(values: dict, definition_names: list[str]) -> str:
        return ", ".join(f"{n} = {definitions.shown(units, d, n, values[n])}" for n in definition_names)

    return [PrepValue(at=said(v, varies), values=said(v, list(d.order))) for v in ran.values]


def _definitions_steps(p: Prep, ctx: Context) -> list[tuple[str, str]]:
    """One step where the study's kept values are not those just computed (models.md § 3): their
    file written whole, every value said in its declared unit; none for a project with no computed
    definition, or values kept as they are."""
    computed = _computed(p, ctx)
    held = definitions.Keeping(ctx, p.opened, p.computing.d, p.req.study).kept()
    if not computed or held is not None and held.digest() == _kept_digest(p, ctx):
        return []
    return [(p.req.study, f"write {door.definitions_file(p.opened, p.req.study)}: "
                          + "; ".join(f"at {v.at}: {v.values}" if v.at else v.values for v in computed))]


def _kept_digest(p: Prep, ctx: Context) -> str:
    """The digest of the values the plan computed, as kept values are compared (models.md § 3)."""
    ran = p.computing.ran
    return definitions.kept_digest(ran.values, definitions.attributes(ctx, p.computing.d, p.req.study,
                                                                      p.computing.axes), ran.axes)


def _write_definitions(p: Prep, ctx: Context, key: str) -> None:
    """The study's kept values, written whole from what the plan computed (models.md § 3)."""
    door.copy_output(p.opened, door.definitions_file(p.opened, p.req.study), p.computing.ran.file)


def _step_cases(p: Prep, ctx: Context) -> None:
    """Its second: each case the study makes now, every value final; those written already; and
    each it writes in place of one whose materials' data changed (models.md § 5.3)."""
    p.made, waits = cases.made(p.c, p.part, p.valued)
    if waits:
        raise inputs.Defect(f"{count(len(waits), 'point')} of {p.req.study} wait for computed values its "
                             "definitions step computed — femkit's defect")
    p.written = cases.written(p.opened).get(p.req.study, {})
    p.renewed = cases.renewed(p.c, p.part, p.written, {m.id for m in p.made})


def _step_stages(p: Prep, ctx: Context) -> None:
    """Its third: the study's stages for the engine alone, with no machine, every case as the cases
    step fixed it (`graph.derive`; workflow.md §§ 3, 4); each solve a line of whose case the match gives
    `unsupported` held back, with the other engines that can solve its case (`graph.elsewhere`), and
    one warning, `match-open`, for each such line (`_holding`); and the notes on the other solves of
    what the engine does not take of what the study asks (`_notes`)."""
    p.derived = graph.derive(ctx, p.opened, p.c, p.part, p.made, p.req.engine, p.found)
    for s in p.derived.stages.values():
        lines = list(dict.fromkeys(m.line.origin for one in s.matched or () for m in one.unsupported))
        if lines:
            p.held_back[s.address] = (lines, graph.elsewhere(ctx, p.c, p.derived, s))
    p.holding = _holding(p)
    rel = door.held_back_file(p.opened.layout, p.req.study)
    unread = held_back.unreadable(p.opened.project.path(rel), held_back.read(p.opened.project.path(rel)))
    p.issues += [*p.derived.issues, *_notes(p, ctx), *([unread.model_copy(update={"sentence": say(
        "{said}; this prep writes it anew", said=unread.sentence)})] if unread is not None else [])]


def _holding(p: Prep) -> dict[str, Issue]:
    """One warning, `match-open`, for each line the match gives `unsupported`, by its origin (models.md
    § 7): its subject the line's origin, its message the line, its row's reason and each solve it holds
    back; its next steps the held-back solves', laid on at the jobs step (`_step_jobs`)."""
    why: dict[str, Sentence] = {}
    ids: dict[str, list[str]] = {}
    for address, (lines, _) in p.held_back.items():
        s = p.derived.stages[address]
        for one in s.matched:
            for m in one.unsupported:
                why.setdefault(m.line.origin, m.why)
        for origin in lines:
            ids.setdefault(origin, []).append(s.id)
    study_name = p.req.study
    return {origin: door.finding(p.opened, p.opened.layout.address(origin), code=MATCH_OPEN, severity="warning",
                                 sentence=say("{engine} cannot take {line}: {why}. It holds back {concerns}",
                                              engine=p.req.engine, line=origin, why=why[origin], concerns=say(
                                                  "{count} of {study} ({solves})", count=say(count(len(found),
                                                                                                    "solve")),
                                                  study=study_name, solves=[cases.short(i) for i in found])))
            for origin, found in ids.items()}


def _decided(p: Prep) -> dict[str, held_back.HeldStage]:
    """What prep holds back in its engine, by each stage's ID (workflow.md § 6): its record, the
    warnings that hold it back, and the other engines that can solve its case."""
    return {p.derived.stages[a].id: held_back.HeldStage(record=p.derived.stages[a].record,
                                                       findings=[p.holding[o] for o in lines], solvers=others)
            for a, (lines, others) in p.held_back.items()}


def _held_record(p: Prep) -> tuple[str, dict, bool]:
    """The study's held-back record as prep writes it (workflow.md § 6), from the project's folder:
    its file, its data — every other engine's entry kept, this engine's as prep decided them — and
    whether that differs from what is there."""
    rel = door.held_back_file(p.opened.layout, p.req.study)
    held = held_back.read(p.opened.project.path(rel))
    was = held_back.stages_of(held)
    now = held_back.data(held_back.kept(was, p.req.engine, _decided(p)))
    return rel, now, now != held_back.data(was) or (held.there and not held.reads)


def _held_steps(p: Prep, ctx: Context) -> list[tuple[str, str]]:
    """One step where the held-back record differs from what prep would write (workflow.md § 7, step
    3): its file written whole."""
    rel, now, differs = _held_record(p)
    return [("held_back", f"write {rel}: {count(len(p.held_back), 'stage')} held back in {p.req.engine}, "
                          f"{count(len(now['stages']), 'stage')} in all")] if differs else []


def _write_held(p: Prep, ctx: Context, key: str) -> None:
    """The study's held-back record, written whole (workflow.md § 6)."""
    rel, now, _ = _held_record(p)
    door.write_output(p.opened, rel, now)


def _notes(p: Prep, ctx: Context) -> list[Issue]:
    """What the engine does not take of what the study asks, each a note on the solves it concerns,
    never a refusal (models.md § 7): each key of the mesh recipe a mesh stage's outcomes name taken
    another way, `approximated`, or left out, `left_out` (`identity.outcomes`), with its mesher's row's
    note (`RECIPE_NOTED`; translation.md § 6.5); and,
    for an engine whose input is a program — its parser names its solve entry — a study whose
    solve asks more than one rank, the main loop running whole on each, so each rank solves the
    whole problem and writes the same files; each line a solve writes by a row of the engine's
    map no run has checked, by the row's map key and its level or choice, written all the same
    (translation.md § 5: "not checked by a run on `<engine>` yet"); and each line the match gives a
    row `approximated` or `left_out`, by its origin, with its row's note — each as the match found it
    (`identity.outcomes`, `inputs.noted`)."""
    solves = [s for s in p.derived.stages.values() if s.writer_input is not None and s.address not in p.held_back]
    if not solves:
        return []
    engine, study_name = p.req.engine, p.req.study
    concerns = say("{count} of {study} ({solves})", count=say(count(len(solves), "solve")), study=study_name,
                   solves=[cases.short(s.id) for s in solves])
    out: list[Issue] = []
    recipe = study.cites(p.c.opened, "mesh", p.part.data.mesh)
    definition = p.c.engines[engine]
    noted: dict[str, Sentence] = {}
    for s in p.derived.stages.values():
        if s.record.tool is None or s.record.tool.recipe is None:      # no mesh stage: no recipe key
            continue
        rows = p.c.tools[s.declared.tool][s.tool].recipe
        o = identity.outcomes(s.record, definition)
        for key in (k for k in rows if k in (*o.approximated, *o.left_out)):
            noted.setdefault(key, say(RECIPE_NOTED[rows[key].outcome], engine=engine, key=key,
                                      note=Sentence.plain(rows[key].note), concerns=concerns))
    out += [door.finding(p.opened, Address(recipe.address.kind, recipe.address.name, (key,)), code=RECIPE_NOT_TAKEN,
                         severity="info", sentence=said) for key, said in noted.items()]
    kind = definition.route.solve.kind
    ranks = writing.table(ctx, p.opened, p.part, kind).ranks
    if definition.parser.solve is not None and ranks > 1:
        table = catalogue.tools(ctx).kinds[kind].resources
        out.append(door.finding(p.opened, Address(p.part.address.kind, study_name, (*table.split("."), "ranks")),
                                code=WHOLE_ON_EACH_RANK, severity="info",
                                sentence=say("{engine} runs femkit's main loop whole on each of the {ranks} asked: "
                                             "each rank solves the whole problem and writes the same files. It "
                                             "concerns {concerns}", engine=engine, ranks=say(count(ranks, "rank")),
                                             concerns=concerns)))
    def solves_of(found: dict[Any, list[str]]) -> dict[Any, Sentence]:
        return {line: say("{count} of {study} ({solves})", count=say(count(len(ids), "solve")), study=study_name,
                          solves=[cases.short(i) for i in ids]) for line, ids in found.items()}

    def gathered(find: Callable[[graph.Made], list]) -> dict[Any, list[str]]:
        found: dict[Any, list[str]] = {}
        for s in solves:
            for line in find(s):
                found.setdefault(line, [])
                if s.id not in found[line]:
                    found[line].append(s.id)
        return found

    at_study = Address(p.part.address.kind, study_name)
    for (key, at), said in solves_of(gathered(lambda s: identity.outcomes(s.record, definition).unchecked)).items():
        out.append(door.finding(p.opened, at_study, code=NOT_CHECKED, severity="info",
                                sentence=say("{key}, {at}: {note}. It concerns {concerns}", key=key, at=at,
                                             note=inputs.not_checked(engine), concerns=said) if at is not None else
                                say("{key}: {note}. It concerns {concerns}", key=key, note=inputs.not_checked(engine),
                                    concerns=said)))
    for code, outcome, words in ((APPROXIMATED, form.APPROXIMATED, "{origin} is written another way in {engine}: "
                                                                   "{note}. It concerns {concerns}"),
                                 (LEFT_OUT, form.LEFT_OUT, "{origin} is not written in {engine}: {note}. It concerns "
                                                           "{concerns}")):
        for (origin, note), said in solves_of(gathered(
                lambda s, o=outcome: [n for m in s.matched for n in inputs.noted(m, o)])).items():
            out.append(door.finding(p.opened, at_study, code=code, severity="info",
                                    sentence=say(words, origin=origin, engine=engine, note=Sentence.plain(note),
                                                 concerns=said)))
    return out


def _input(p: Prep, ctx: Context, s: graph.Made) -> list[writing.SolveInput]:
    """A solve's input, in prep's plan (models.md § 9.1): one for each set of its case's loop, in
    order — one where it has none — its engine's parser's write handed the lines the match gave at
    that set — run here once for each, and nowhere else (workflow.md § 4) — its form rendered by
    femkit and checked against femkit's own list."""
    definition = p.c.engines[p.req.engine]
    out = []
    for one in s.writer_input:
        f = definition.parser_module.write(one)
        rendered = inputs.render(f, one)
        inputs.check(one, f, rendered, definition)
        out.append(writing.SolveInput(form=f, rendered=rendered))
    return out


def _step_inputs(p: Prep, ctx: Context) -> None:
    """Its fourth: each solve's input, made in the plan (`_input`), with no machine (workflow.md
    § 7) — none for a solve held back, whose grammar never runs (models.md § 7)."""
    for s in p.derived.stages.values():
        if s.writer_input is not None and s.address not in p.held_back:
            p.inputs[s.address] = _input(p, ctx, s)


def _step_machine(p: Prep, ctx: Context) -> None:
    """Its fifth: the machine and its run folder, chosen as every reader of run facts chooses it
    (`prepare.machine`; jobs.md §§ 1, 3, step 2), and checked — the study's name has no step that is
    the machine's (projects.md § 5), its run folder keeps no copy of another machine's record
    (`machine-differs`, jobs.md § 1), and its record loads, is not stale, states its activation,
    names a manager kind femkit has. A refusal refuses prep, which writes nothing (workflow.md § 7)."""
    t = prepare.choose(ctx, p.req.machine, lambda name: chosen.again(p.req, p.opened, STUDY_PREP, machine=name),
                       folder.of_study(ctx, p.opened, p.req.study))
    if t.name in names.steps(p.req.study):
        raise Refused(say("the study {study} has a step named {machine}, the machine it is prepared for: its run "
                          "folder would lie inside another study's; rename the study", study=p.req.study,
                          machine=t.name), code=MACHINE_IN_NAME,
                      subject=str(Address(p.part.address.kind, p.req.study)))
    prepare.held_to(ctx, p.opened, p.req.study, t)
    prepare.record_checked(ctx, t)
    p.machine = t


def _disk(stage_folder: Path, input_names: list[str]) -> dict[str, bytes]:
    """Each input of a folder there, by its name, as it lies: what its `prepared.json` records the
    SHA-256 of; a folder's by each file under it."""
    out: dict[str, bytes] = {}
    for name in input_names:
        path = stage_folder / name
        if path.is_dir():
            out |= {str(f.relative_to(stage_folder)): persist.read_bytes(f) for f in sorted(path.rglob("*")) if f.is_file()}
        elif path.is_file():
            out[name] = persist.read_bytes(path)
    return out


def _step_jobs(p: Prep, ctx: Context) -> None:
    """Its sixth, folder writing, the one step that needs the machine (workflow.md § 7; jobs.md §§ 1.1,
    1.2, 3): the stages on the machine (`flow.on_machine`) — each placed, its environment and its folder
    in the machine's run folder; the study's jobs, the geometry job and one for each case; each stage
    observed, its job the one that holds it — with the tasks the stage table gives each stage's state,
    each where its guard holds (`stages.tasks`) — its folder written whole where it has none, its
    prepared files where they differ from those this prep writes — each planned in memory
    (`prepare.stage`); a finished stage's programs and its run script refreshed where they differ from
    femkit's code now (`prepare.refresh`, § 3); a stage whose `stage.json` does not read left as it
    is, with no task, and named as a warning (`unreadable`); the folders of the run folder the study's
    files no longer make
    (`flow.unused`); then each job written again whole from the study as it stands — its request, its
    resources by § 1.2's one rule and the line it ends with (`writing.holds`, `writing.next_of`), its
    `job.sh` — but one going, which prep leaves and names (§ 1.2). So every refusal of a folder's
    preparation comes before anything is written."""
    derived = p.derived
    held_solves = {a: (tuple(p.holding[o] for o in lines), tuple(others))
                 for a, (lines, others) in p.held_back.items()}
    p.placed, p.planned, seen = flow.on_machine(ctx, p.c, derived, p.machine, held_solves)
    rf = flow.opened(ctx, derived, p.machine)
    kind = prepare.kind_of(ctx, p.machine)
    if kind.commands:
        p.issues.append(Issue(severity="info", code="no-header", subject=p.req.study,
                              sentence=say("submitting to {kind} is not built yet: {submit} is written without its "
                                           "scheduler's header", kind=p.machine.record.scheduler.kind,
                                           submit=layout.read_once(ctx).name("submit"))))
    holder = flow.job_of(p.planned)
    unread = _unread(ctx, rf, p.placed)
    for s in derived.stages.values():                # a stage after every stage it takes from
        now, stage_folder = seen[s.address], p.placed[s.address].folder
        if s.address in unread:                      # left as it is, named in the plan (workflow.md § 7)
            p.rows.append((s, now, []))
            continue
        does = stages.tasks(ctx, now, changed=True)
        if _writes(does):
            req, files = writing.folder_of(ctx, p.placed[s.address], p.placed,
                                           writing.table(ctx, p.opened, p.part, s.kind), p.req.engine,
                                           p.inputs.get(s.address), p.inputs, p.opened)
            input_files = files if not now.facts.there else _disk(stage_folder, req.inputs)
            w, issues = prepare.stage(ctx, p.machine, kind, stage_folder, s.address, req, input_files, holder[s.address].folder)
            does = stages.tasks(ctx, now, changed=not now.facts.there or prepare.changed(ctx, w))
            if stages.WRITE in does:
                p.requests[stage_folder], p.files[stage_folder] = req, files
            if _writes(does):
                p.writings[stage_folder] = w
                p.issues += issues
        elif stages.REFRESH in does:            # finished: its programs and run script alone (jobs.md § 3)
            r = prepare.refresh(ctx, p.machine, kind, rf, stage_folder)
            does = stages.tasks(ctx, now, changed=r is not None and prepare.refreshes(ctx, r))
            if stages.REFRESH in does:
                p.refreshes[stage_folder] = r
        p.rows.append((s, now, does))
    p.issues += unread.values()
    for origin, issue in p.holding.items():          # each line's warning, its next steps the held solves'
        steps = {a.command: a for address, (lines, _) in p.held_back.items() if origin in lines
                 for a in (flow.there(p.opened, p.machine, n) for n in seen[address].next)}
        p.issues.append(issue.model_copy(update={"next": tuple(steps.values())}))
    p.unused = flow.unused(ctx, derived, p.placed, p.machine, [j.folder for j in p.planned])
    p.issues += made_anew(ctx, derived, rf, p.made, cases.written(p.opened).get(p.req.study, {}),
                          p.unused.stages, [s for s, _, does in p.rows if stages.WRITE in does])
    case_jobs = _case_jobs(p, ctx, rf)
    for j in p.planned:
        if j.folder.is_dir() and folder.going(ctx, j.folder).holds:
            p.jobs[j.name] = JobPlan(job=j, request=None, writing=None, new=False, changed=False)
            continue
        resources = writing.holds(ctx, p.opened, p.part, j)
        steps = writing.next_of(ctx, p.opened, p.req.study, p.machine.name, j, case_jobs)
        req = writing.job_request(ctx, j, resources, steps)
        w, issues = prepare.job(ctx, p.machine, kind, j.folder, j.name, req, _job_stages(j, p.placed, p.held_back),
                                writing.lines(ctx, steps))
        p.issues += issues
        new = not j.folder.is_dir()
        p.jobs[j.name] = JobPlan(job=j, request=req, writing=w, new=new, changed=new or prepare.changed(ctx, w))
    p.issues = prepare.once(p.issues)


def _case_jobs(p: Prep, ctx: Context, rf: folder.RunFolder) -> list[Path]:
    """The case jobs the geometry job ends with the launch of (jobs.md § 1.2): each job of the study's
    current cases in the machine's run folder that holds a stage taking from one of the geometry job's
    stages — every prepped engine's, each job folder there named by a current case and an engine that
    can solve the study, its stages read from its folder — never a job of a case the study no longer
    makes, nor one whose stages take from another geometry stage, which an edit made anew."""
    geometry = {pl.folder.resolve() for j in p.planned if j.engine is None for pl in j.stages}
    job_names = {writing.job_name(p.c, p.part, m, e) for m in p.made for e in p.derived.engines}
    found = {j.folder for j in p.planned if j.engine is not None}
    for name, job_folder in rf.jobs().items():
        if name not in job_names or job_folder in found:
            continue
        try:
            took = launch.taken_from(rf, job_folder)
        except DefinitionError:
            continue
        if geometry & set(took):
            found.add(job_folder)
    return sorted(found)


def _job_stages(j: writing.PlannedJob, placed: Mapping[str, writing.Placed], held: Mapping[str, Any]
                ) -> list[JobStage]:
    """The stages of a job as its script runs them (jobs.md § 4.2): each stage's folder, its label,
    the folder of each stage it takes from, each from the job's folder, and whether prep holds it
    back, ``held``, so it has no folder and is not run."""
    out = []
    for pl in j.stages:
        s = pl.stage
        took = dict.fromkeys(folders.from_here(j.folder, placed[i.first.address].folder) for i in s.takes.values())
        out.append(JobStage(folder=folders.from_here(j.folder, pl.folder), label=f"{s.kind} {cases.short(s.id)}",
                            takes=tuple(took), held_back=s.address in held))
    return out


def made_anew(ctx: Context, derived: graph.Derived, rf: folder.RunFolder, made: list[cases.MadeCase],
              written: Mapping[str, cases.Case | str], unused: list[Path], new: list[graph.Made]) -> list[Issue]:
    """Prep's plan's line of each stage of ``new`` it makes anew in place of a stage folder of the
    machine's run folder ``rf`` no current case uses, of ``unused`` — paired as a save's impact pairs one,
    by kind, engine and a case point they share — naming each entry of its record that differs, and
    whether that folder's finished run is no longer used, by the one reader of "finished" (workflow.md
    §§ 4, 7; jobs.md § 5.2). An old stage's points are those of the study's ``written`` cases it is fed
    the values of, by its record, as `case show` finds a case's stages (`identity.of_case`, § 4); a new
    stage's, those of the cases ``made`` it serves now."""
    study_name = derived.study.address.name
    held: dict[tuple[str, str], tuple[Path, identity.Record]] = {}
    for (kind, sid), stage_folder in rf.stages().items():
        found = rf.record(stage_folder)
        if found.reads:
            held[(kind, sid)] = (stage_folder, found.value.record)

    def point(case: cases.Case) -> str:
        """A case's point as it holds it, each value exact, as one text: the same point, the same text."""
        return persist.canonical_sha256(case.model_dump(mode="json")["point"])

    records = {k: record for k, (_, record) in held.items()}
    units = catalogue.units(ctx)
    points: dict[tuple[str, str], set[str]] = {k: set() for k in held}
    writer = graph.writer_of(ctx, derived.opened, derived.study)
    whole = definitions.declared(derived.opened, ctx).whole
    for c in written.values():
        if not isinstance(c, str):
            for k in identity.of_case(records, c, units, lambda key, t: (t.kind, t.id), writer, whole):
                points[k].add(point(c))
    now = {m.id: point(m.case) for m in made}
    serves: dict[str, set[str]] = {}
    for case_id, members in derived.cases:
        for member in members:
            serves.setdefault(member, set()).add(now.get(case_id, case_id))
    gone = {f.resolve() for f in unused}
    old = sorted((k, stage_folder, record) for k, (stage_folder, record) in held.items() if stage_folder.resolve() in gone)
    out: list[Issue] = []
    for s in new:
        pair = next(((k, stage_folder, record) for k, stage_folder, record in old if k[0] == s.kind
                     and record.engine == s.record.engine and points[k] & serves.get(s.address, set())), None)
        if pair is not None:
            (kind, sid), stage_folder, record = pair
            out.append(anew(s, Replaced(str(Stage(study_name, kind, sid)), sid, record,
                                        rf.finished(stage_folder) is not None)))
    return out


def _case_steps(p: Prep, ctx: Context) -> list[tuple[str, str]]:
    """One step for each case the study makes and has not written, each with its values."""
    return [(m.id, cases.described(p.opened, p.req.study, m, p.renewed)) for m in p.made if m.id not in p.written]


def _stage_steps(p: Prep, ctx: Context) -> list[tuple[str, str]]:
    """One step for each stage it writes, prepares or refreshes the programs of, its state and what
    prep does to it, in the stage table's sentences (jobs.md § 5.5; workflow.md § 7); a stage it uses
    as it is, or leaves, has none."""
    writes = (stages.WRITE, stages.PREPARE, stages.REFRESH)
    return [(s.address, f"{s.kind} {cases.short(s.id)}… {now.state.value}: "
             + ", ".join(stages.said(ctx, v) for v in does if v in writes))
            for s, now, does in p.rows if set(writes) & set(does)]


def _job_steps(p: Prep, ctx: Context) -> list[tuple[str, str]]:
    """One step for each job it writes, new or changed: its folder written whole again, its start
    records and its log kept (jobs.md § 1.2)."""
    return [(name, f"write the job {name} in {text.path(j.job.folder.parent)}, its "
                   f"{count(len(j.job.stages), 'stage')} for {p.machine.name}")
            for name, j in p.jobs.items() if j.writing is not None and j.changed]


def _write_case(p: Prep, ctx: Context, key: str) -> None:
    cases.write(p.opened, p.req.study, next(m for m in p.made if m.id == key))


def _write_stage(p: Prep, ctx: Context, key: str) -> None:
    """A stage's folder, by its tasks (jobs.md § 5.5): written whole with its prepared files where it
    has none; its prepared files committed where they differ; a finished stage's programs refreshed
    (§ 3)."""
    s, _, does = next(row for row in p.rows if row[0].address == key)
    stage_folder = p.placed[s.address].folder
    if stages.WRITE in does:
        folders.write(ctx, stage_folder, p.requests[stage_folder], p.files[stage_folder], prepared=prepare.files_of(ctx, p.writings[stage_folder]))
    elif stages.PREPARE in does:
        prepare.commit(ctx, p.writings[stage_folder])
    else:
        prepare.commit_refresh(ctx, p.refreshes[stage_folder])


def _write_job(p: Prep, ctx: Context, key: str) -> None:
    """A job's folder, written whole: a new one by its one writer, one there by its commit — its start
    records and its log kept (jobs.md §§ 1.1, 1.2)."""
    j = p.jobs[key]
    if j.new:
        folders.write(ctx, j.job.folder, j.request, {}, prepared=prepare.files_of(ctx, j.writing))
    else:
        prepare.commit(ctx, j.writing)


def _folder_steps(p: Prep, ctx: Context) -> list[tuple[str, str]]:
    """The jobs step's steps: one for each stage folder it writes or prepares, then one for each job
    folder it writes (workflow.md § 7, step 6)."""
    return [*_stage_steps(p, ctx), *_job_steps(p, ctx)]


def _write_folder(p: Prep, ctx: Context, key: str) -> None:
    """What the jobs step writes for one of its steps: a job's folder by its name, else a stage's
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
    PrepStep("stages", decides=_step_stages, steps=_held_steps, writes=_write_held),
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


def _next(p: Prep, ctx: Context) -> tuple[str, list[actions.Action]]:
    """What `study prep`'s outcome offers next, once its machine step went on, and the sentence it is
    headed by (workflow.md § 7): the one function that gives each of the study's jobs' next steps
    (`following`)."""
    return following(ctx, p.opened, p.machine, p.planned, p.req)


def following(ctx: Context, opened: door.Opened, t: prepare.ChosenMachine, planned: list[writing.PlannedJob], req: StagesRequest
              ) -> tuple[str, list[actions.Action]]:
    """The next steps of a study's jobs on one machine, read from their states alone (workflow.md
    § 7; jobs.md §§ 1.2, 5.5): both ways to run each job whose state allows a launch (`ways`), its
    folder as the machine takes it — never a launch the machine cannot make (`prepare.launches`) —
    each as the machine takes it (`flow.there`); a job whose first stage waits on another job's, that
    job's next steps; with no job
    left to launch and every job finished, the closing step, the run layer's `[closing]`; otherwise
    `study flow`."""
    now = ctx.fresh()                      # read as the folders are now, after what was written
    m, words = stages.job_machine(now), layout.read_once(ctx).next
    rf = folder.opened(now, opened, req.study, t.name, req.engine)
    can, steps, finished = prepare.launches(ctx, t), [], []
    for j in planned:
        if not j.folder.is_dir():
            continue
        seen = rf.job(j.folder)
        f, state = seen.facts, seen.state
        finished.append(state is m.states.finished)
        if stages.LAUNCH in m.allowed(state):
            launch_action = flow.there(opened, t, actions.command(JOB_LAUNCH, job=str(j.folder)))
            steps += writing.ways(ctx, NextStep(operation=JOB_LAUNCH.name, request=launch_action.call.request),
                                  t.here) if can else []
        elif state is not m.states.finished:
            steps += [a for a in m.next(state, f) if a.call is None or a.call.operation != JOB_LAUNCH.name or can]
    once: dict[str, actions.Action] = {}
    for a in steps:                        # each once, as the machine takes it, first given: a launch with its ways
        there = flow.there(opened, t, a)
        once.setdefault(there.command, there)
    if once:
        return words.launch, list(once.values())
    if finished and all(finished):
        engine = next((j.engine for j in planned if j.engine is not None), req.engine)
        closing = layout.read_once(ctx).closing
        values = {"project": opened.project.name, "study": req.study, "engine": engine, "machine": t.name}
        return closing.heading, [actions.command(actions.verb(closing.operation), label=closing.describe,
                                                 **{k: render(v, values) for k, v in closing.request.items()})]
    return words.stages, [chosen.again(req, opened, STUDY_FLOW)]


def _basis(req: PrepRequest, ctx: Context) -> dict:
    """What `study prep`'s plan rests on, its basis (workflow.md § 7; api.md § 3), read and never
    computed — no process started, no input writer called, nothing of femkit's own code or shipped
    definitions (ADR 0036) — each fact keyed by the file or folder it is about, so a stale apply names
    it: each file of the parts the study uses (`study.used`; models.md § 5.3) and of each observables
    part reading it (`graph.readers`) — a part's own file and each its folder holds (`door.digests`),
    and each zip module its script imports — by its SHA-256 as the door read it, which covers what the
    kept values rest on (models.md § 3); the held-back record the plan reads, by its SHA-256
    (workflow.md § 6); and, for the machine prep chooses (`prepare.choose`) — none where none can be
    chosen, which the plan refuses — its record by its SHA-256, and, of the engine prep prepares and
    of the geometry the engines share, each stage of the study's run folder for it, its state as it
    lies, and whether each job there goes, by the one test of a job going, which needs no request
    (jobs.md § 5.1): a stage's engine read from its record — one whose record does not read, and a job
    whose request does not read, held all the same — never computed, so another engine's run ending
    makes no apply stale (the person, 2026-12-17). Refused as the plan is where the project or the
    study is not there. Read before the plan, in the plan's own context: the opened run folder holds a
    stage as it lies apart from the stage prep places (`RunFolder.stage`)."""
    opened = opened_of(req, ctx)
    part = named_study(opened, req.study)
    parts = [part, *(p for _, p in study.used(opened, part)), *graph.readers(opened, part)] \
        if part.data is not None else [part]
    basis: dict[str, Any] = {}
    for p in parts:
        basis |= door.digests(opened, p)
        basis |= {z: opened.sha256[z] for z in scripts.zips(opened, p)}
    held_file = door.held_back_file(opened.layout, req.study)
    basis[held_file] = door.sha256_of(opened, held_file)
    try:
        t = prepare.choose(ctx, req.machine, lambda name: chosen.again(req, opened, STUDY_PREP, machine=name),
                           folder.of_study(ctx, opened, req.study))
    except Refusal:
        return basis
    rf = folder.opened(ctx, opened, req.study, t.name, req.engine)

    def prepared_here(stage_folder: Path) -> bool:
        """Whether a stage folder is of the engine prep prepares, or of the geometry the engines share,
        by its record; one whose record does not read, held."""
        held = rf.record(stage_folder)
        return not held.reads or held.value.record.engine in (None, req.engine)

    basis[str(t.copy)] = persist.sha256(t.copy)
    basis |= {str(f): rf.stage(f).state.value for f in rf.stages().values() if prepared_here(f)}
    basis |= {str(f): folder.going(ctx, f).holds for f in rf.jobs().values()
              if rf.asked(f) is None or any(prepared_here(s) for s in rf.members(f))}
    return basis


@operation(STUDY_PREP, result=PrepOutcome, subject="plan")
class StudyPrep:
    """Turn a study into its cases, stages and jobs for one machine: the geometry job, and one job
    for each case, each run by `job launch` or `bash job.sh`. Stages already made are reused;
    folders no longer made are listed and kept."""

    def observe(self, req: PrepRequest, ctx: Context) -> dict:
        """The facts its plan rests on, read and never computed (`_basis`): so a file the study uses,
        or a state of its run folder, changed between the plan and its apply refuses the apply (api.md
        § 3)."""
        return _basis(req, ctx)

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
        its next steps are read from the jobs' folders once they are written, so the preview offers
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
             steps: list[actions.Action] | None = None) -> PrepOutcome:
    """What prep decided, as its outcome (workflow.md § 7) — the one builder of it, for the plan's
    preview, `planned`, and the apply alike: the engine it was given, the cases, each with its values, the computed
    definitions' values, each stage with what prep does to it and its folder, each job with its
    stages and its resources; the cases and jobs written — or, planned, to write — only where no step failed."""
    done = status != "failed"
    return PrepOutcome(
        plan=plan, status=status, log=log, project=p.opened.project.name, study=p.req.study, engine=p.req.engine,
        machine=p.machine.name if p.machine else None,
        added=[m.id for m in p.made if m.id not in p.written] if done else [],
        kept=[m.id for m in p.made if m.id in p.written],
        points={m.id: cases.at_point(m.point) for m in p.made}, values=_computed(p, ctx),
        stages=[PrepRow(stage=s.address, shows=stages.machine(ctx).word(now.state) or "",
                        state=now.state.value, does=does, folder=str(p.placed[s.address].folder),
                        describe=[stages.said(ctx, v) for v in does])
                for s, now, does in p.rows],
        jobs=[PrepJob(job=str(j.job.folder), stages=len(j.job.stages),
                      resources=_resources(j.writing.prepared.resources) if j.writing is not None else "",
                      written=("writes it" if j.changed else "as it is") if j.writing is not None
                      else "a job going: left as it is")
              for j in p.jobs.values()] if done else [],
        inputs=_inputs(p), next=steps or [], heading=heading, standing=_standing(p, ctx),
        unused_stages=[str(f) for f in p.unused.stages], unused_jobs=[str(f) for f in p.unused.jobs])


def _inputs(p: Prep) -> list[PrepInput]:
    """Each solve's input prep writes, each file as rendered (models.md § 9.6; ADR 0027 decision
    16): the first solve's whole; each other's, and each other set's of a loop, what differs from
    the first's file of its name, line by line (workflow.md § 7)."""
    out: list[PrepInput] = []
    first: dict[str, tuple[str, str]] = {}
    written = {s.address for s, _, does in p.rows if stages.WRITE in does}
    sets = {s.address: s.sets for s in p.derived.stages.values()} if p.derived is not None else {}
    for address, held in [(a, g) for a, g in p.inputs.items() if a in written]:
        for n, given in zip(sets.get(address) or [None], held):
            for name, r in given.rendered.items():
                name = f"{n}/{name}" if n else name
                base = name.rpartition("/")[2]
                if base not in first:
                    first[base] = (address, r.text)
                    out.append(PrepInput(stage=address, file=name, text=r.text))
                    continue
                against, held_text = first[base]
                differs = [line for line in difflib.unified_diff(held_text.splitlines(), r.text.splitlines(),
                                                                 lineterm="", n=0)
                           if not line.startswith(("---", "+++", "@@"))]
                out.append(PrepInput(stage=address, file=name, against=against, differs=differs))
    return out


def _resources(r: Any) -> str:
    """A job's resources in words: its counts, its wall and its memory, where stated."""
    said = [f"{r.ranks} × {r.threads}", count(r.gpus, "GPU")]
    said += [f"wall {r.wall}"] if r.wall else []
    said += [f"memory {r.memory}"] if r.memory else []
    return ", ".join(said)


def _standing(p: Prep, ctx: Context) -> list[str]:
    """What each kind of the study's stages stands at, from their states alone, each said by the
    stage table's word for it, and the job that holds them (workflow.md § 7; ADR 0027 decision 16):
    `1 geometry stage: 1 needs update, in job geometry; 3 mesh stages: 3 waiting, each in its case's
    job`."""
    word = stages.machine(ctx).word
    holder = flow.job_of(p.planned)
    out = []
    for kind in catalogue.stages(ctx).ordered():
        mine = [(s, now) for s, now, _ in p.rows if s.kind == kind]
        if not mine:
            continue
        held: dict[str, int] = {}
        for _, now in mine:
            held[word(now.state)] = held.get(word(now.state), 0) + 1
        named = list(dict.fromkeys(holder[s.address].name for s, _ in mine if s.address in holder))
        where = (f", in job {named[0]}" if len(named) == 1 else ", each in its case's job" if named else "")
        out.append(f"{count(len(mine), kind + ' stage')}: " + ", ".join(f"{n} {w}" for w, n in held.items())
                   + where)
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
        said = {"planned": "planned", "done": "saved"}.get(self.status, "not_saved")
        return view.Report(blocks=[view.Text(text=reports.line(PROJECT_SAVE, said, file=Path(self.file)))])


@dataclass(frozen=True)
class Saving:
    """What a save writes (projects.md § 7): the project, where the file lies — the project, or the
    global library holding a part it names — the file's address, and the project as it is."""

    project: Project
    home: Project | Library
    address: Address
    opened: door.Opened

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
        door.unchanged(ctx, s.home, s.address, req.sha256, s.opened)
        subjects = [s.project.subject, *([s.home.subject] if s.home is not s.project else [])]
        return Plan(subjects=tuple(subjects), issues=_impact(ctx, s, req.text),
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


#: Each code of a save's line that reads the run layer, by the comparison that says it (workflow.md
#: § 10): a built geometry's promise; a stage made anew, made impossible or no longer needed; a study's
#: stages not compared; a job still running a stage the change replaces.
PROMISE_NOT_HELD = "promise-not-held"
MADE_ANEW, MADE_IMPOSSIBLE, NO_LONGER_NEEDED = "made-anew", "made-impossible", "no-longer-needed"
NOT_COMPARED, JOB_GOING = "not-compared", "job-going"


def _impact(ctx: Context, s: Saving, typed: str) -> list[Issue]:
    """Every line of the impact of saving ``typed`` as the file ``s`` names (workflow.md § 10), in the
    table's order: the design layer's comparisons (`workflow.impact`) — the file, the project's
    findings — then each finished geometry's promise, each study's cases and each study's workflow,
    each in every engine its run folders hold stages of, then each job still going that runs a stage
    the change replaces or drops."""
    before, after = impact.sides(ctx, s.opened, s.address, typed)
    lines = [*impact.findings(ctx, before, after, s.address), *_promise(ctx, s.opened, after, s.address)]
    pairs = impact.paired(before, after)
    for was, now in pairs:
        lines += impact.study_cases(ctx, before, after, was, now)
    dropped: list[tuple[str, graph.Made]] = []
    for was, now in pairs:
        found, gone = _workflow(ctx, s.opened, before, after, was, now)
        lines += found
        dropped += [(now.address.name, o) for o in gone]
    return [*lines, *_jobs(ctx, s.opened, dropped)]


def _held(ctx: Context, opened: door.Opened, study_name: str) -> list[tuple[folder.RunFolder, str, str, Path]]:
    """Each stage folder of a study, in each machine's run folder, opened once (jobs.md § 1): its run
    folder, its kind, its ID and its folder, found by the layout's forms."""
    return [(rf, kind, sid, stage_folder) for rf in folder.of_study(ctx, opened, study_name).values()
            for (kind, sid), stage_folder in sorted(rf.stages().items())]


def _geometry(ctx: Context) -> str:
    """The kind of the stage that builds a case's geometry: the one whose outputs give the built
    geometry's groups, the artifact type the geometry's reading takes (`GROUPS`;
    workflow.md § 2.1)."""
    return next(name for name, kind in catalogue.stages(ctx).kinds.items()
                if GROUPS in kind.stated_outputs().values())


def _promise(ctx: Context, opened: door.Opened, after: impact.Side, address: Address) -> list[Issue]:
    """Each group the saved contract promises that a finished geometry stage of a study pairing it
    holds not, as that stage's newest finished run's `groups.json` says (geometry.md § 7) — each
    stage found by its `stage.json`, whichever machine's run folder of the project as it is,
    ``opened``, holds it (workflow.md § 4), its newest finished run by the one reader of "finished"
    (jobs.md § 5.2)."""
    holder = after.opened.part(address)
    k = contract(after.opened, holder)
    if k is None:
        return []
    first = _geometry(ctx)
    keys = after.opened.layout.objects[GROUP].keys
    out: list[Issue] = []
    for name, part in sorted(after.studies().items()):
        if part.data is None or study.cites(after.c.opened, "component", part.data.component) is not holder:
            continue
        for rf, kind, sid, stage_folder in _held(ctx, opened, name):
            if kind != first or not rf.record(stage_folder).reads:
                continue
            done = rf.finished(stage_folder)
            observed = built(ctx, done.run) if done is not None else None
            for group in unheld(k.groups, observed) if observed is not None else ():
                out.append(door.finding(
                    after.opened, Address(holder.address.kind, holder.address.name, (*keys, group)),
                    code=PROMISE_NOT_HELD, severity="warning",
                    sentence=say("the geometry built for {study} ({stage}) holds no group {group} of dimension "
                                 "{dimension}: the next geometry built shows whether the script makes it", study=name,
                                 stage=cases.short(sid), group=group, dimension=k.groups[group]),
                    next=after.prep(ctx, part)))
    return out


def _engines(ctx: Context, after: impact.Side, held: list[tuple[folder.RunFolder, str, str, Path]]) -> list[str]:
    """Each engine whose stages a study has, in any machine's run folder, ``held``, as each
    `stage.json` names it (workflow.md § 4) — one of the engines that have a route."""
    found = []
    for rf, _, _, stage_folder in held:
        record_ = rf.record(stage_folder)
        engine = record_.value.record.engine if record_.reads else None
        if engine is not None and engine not in found and engine in after.c.engines:
            found.append(engine)
    return found


def _stage_prep(ctx: Context, project: str, study_name: str, engine: str) -> tuple[actions.Action, ...]:
    """What a stage keyed by ``engine`` allows while it has no folder, the stage table's row for its
    state — the study's prep carrying the engine, for no machine, as a save names none (jobs.md
    § 5.5)."""
    f = stages.StageFacts(project=project, study=study_name, machine=None, folder=Path(), there=False,
                               stage=study_name, engine=engine)
    m = stages.machine(ctx)
    return m.next(m.observe(f), f)


def _workflow(ctx: Context, opened: door.Opened, before: impact.Side, after: impact.Side, was: door.ProjectPart,
              now: door.ProjectPart) -> tuple[list[Issue], list[graph.Made]]:
    """A study's workflow on both sides (workflow.md §§ 3, 10), for each engine whose stages it has
    in any machine's run folder of the project as it is, ``opened``, compared by the design layer
    (`impact.compared`): where its stages
    cannot form on either side, that one reason, `not-compared`, and no stage compared; else each
    stage made anew, `made-anew`, with the one it replaces and whether that one's finished run, in
    any machine's run folder, is no longer used; each one no longer the study's that none replaces,
    made impossible where its mesh has no input (§ 2.2), `made-impossible`, else no longer needed,
    `no-longer-needed`; and the stages replaced or dropped, for the jobs going."""
    name = now.address.name
    out: list[Issue] = []
    dropped: list[graph.Made] = []
    held = _held(ctx, opened, name)
    for engine in _engines(ctx, after, held):
        found = impact.compared(ctx, before, after, was, now, engine)
        if isinstance(found, Refusal):
            out.append(door.finding(after.opened, now.address, code=NOT_COMPARED, severity="info",
                                    sentence=say("the stages of {study} in {engine} are not compared: {why}", study=name,
                                                 engine=engine, why=found.sentence),
                                    next=found.next))
            continue
        prep = _stage_prep(ctx, after.opened.project.name, name, engine)

        def finished(s: graph.Made) -> bool:
            """Whether the stage's newest run finished, in any machine's run folder of the study, by
            the one reader of "finished" (jobs.md § 5.2)."""
            return any(rf.finished(stage_folder) is not None
                       for rf, kind, sid, stage_folder in held if (kind, sid) == (s.kind, s.id))

        for s, old in found.anew:
            out.append(anew(s, Replaced(old.address, old.id, old.record, finished(old)) if old is not None else None,
                            *prep))
        for o in found.gone:
            if found.impossible is not None:
                out.append(_stage_line(o.address, MADE_IMPOSSIBLE, "warning",
                                       say("the {kind} {stage} is made impossible: {why}", kind=spoken(o.kind),
                                           stage=cases.short(o.id), why=found.impossible.sentence), *after.check(ctx)))
            else:
                out.append(_stage_line(o.address, NO_LONGER_NEEDED, "info",
                                       say("the {kind} {stage} is no longer needed by any case of {study}{kept}",
                                           kind=spoken(o.kind), stage=cases.short(o.id), study=name,
                                           kept=say(", its finished run kept" if finished(o) else "")), *prep))
        dropped += found.dropped
    return out, dropped


@dataclass(frozen=True)
class Replaced:
    """The stage a stage made anew replaces (workflow.md § 4): its address, its ID, its record, and
    whether its finished run is no longer used."""

    address: str
    id: str
    record: identity.Record
    finished: bool


def anew(s: graph.Made, replaced: Replaced | None, *next_: actions.Action) -> Issue:
    """The line of a stage made anew, `made-anew` (workflow.md §§ 4, 10): about the stage it replaces,
    where it replaces one, naming each entry of its record that differs, in the words its field
    declares (`identity.differs`); about itself otherwise — what a save's impact and prep's plan
    both say."""
    what = say("the {kind} {stage} is made anew", kind=spoken(s.kind), stage=cases.short(s.id))
    if replaced is not None:
        why = identity.differs(replaced.record, s.record, s.declared.documents)
        what = say("{what}, in place of {old}{changed}{unused}", what=what, old=cases.short(replaced.id),
                   changed=say(": {entries} changed", entries=why) if why else say(""),
                   unused=say("; its finished run is no longer used" if replaced.finished else ""))
    return _stage_line(replaced.address if replaced is not None else s.address, MADE_ANEW, "info", what, *next_)


def _stage_line(subject: str, code: str, severity: str, sentence: Sentence, *next_: actions.Action) -> Issue:
    """A line about a stage, by its address: the stage diagram marks it there (web.md § 2.4)."""
    return Issue(severity=severity, code=code, subject=subject, sentence=sentence, next=next_)


def _jobs(ctx: Context, opened: door.Opened, dropped: list[tuple[str, graph.Made]]) -> list[Issue]:
    """Each job still going that holds a stage the change replaces or drops, its folder in any
    machine's run folder of the study, by the one test of a job going (jobs.md §§ 5.1, 5.5): it runs on
    with what it was given, and its result serves no case of the study as changed — with what the job
    table's `running` row allows, its `job cancel` (workflow.md § 10)."""
    out, said = [], set()
    held = {name: _held(ctx, opened, name) for name in {n for n, _ in dropped}}
    m = stages.job_machine(ctx)
    for name, s in dropped:
        for rf, kind, sid, stage_folder in held[name]:
            if (kind, sid) != (s.kind, s.id):
                continue
            job = rf.holder(stage_folder)
            at = door.job_at(ctx, job) if job is not None else None     # its machine and its name
            if at is None or job in said or not folder.going(ctx, job).holds:
                continue
            said.add(job)
            seen = rf.job(job)
            out.append(Issue(severity="warning", code=JOB_GOING, subject=str(Job(name, *at)),
                             sentence=say("the job {job} is still running the {kind} {stage} as it was given; its "
                                          "result serves no case of {study} once changed", job=at[1],
                                          kind=spoken(s.kind), stage=cases.short(s.id), study=name),
                             next=m.next(seen.state, seen.facts, "cancel") if seen.state is m.states.running else ()))
    return out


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
    prepared: str = Field(description="what it was prepared with: its environment, and for a solve, "
                                      "its input's files", json_schema_extra={"doc": "workflow.md § 7"})
    install: runs.RunInstall | None = Field(default=None, description="the install of its environment its newest "
                                                                      "run entered, from that run's start record; "
                                                                      "empty where no run recorded one",
                                            json_schema_extra={"doc": "workflow.md § 7"})
    outcomes: identity.Outcomes = Field(default_factory=identity.Outcomes, description="for a solve or a mesh stage, "
                                        "what its lines became, from its record", json_schema_extra={"doc": "models.md § 10.1"})
    folder: str = Field(default="", description="its folder; none for a stage held back, which has none")


#: The columns of `case show`'s table of stages: each stage's outcomes and its install, said in words
#: by its report (`identity.outcomes_said`, `documents.install_said`), the fields that hold them apart
#: left to `--json` and the page.
SHOWN = ("stage", "engine", "shows", "state", "outcomes", "prepared", "install", "folder")


class CaseShow(Result):
    project: str = Field(description="the project, by its path under the projects root")
    study: str = Field(description="the case's study")
    case: str = Field(description="the case, by its ID")
    point: str = Field(default="", description="its axis values")
    stages: list[ShownStage] = Field(default_factory=list, description="each stage of the case, in each engine")
    runs: list[ShownRun] = Field(default_factory=list, description="each run of each stage, what it read and how it "
                                                                   "ended")
    next: list[actions.Action] = Field(default_factory=list, description="the next steps its stages allow",
                                       json_schema_extra={"doc": "workflow.md § 6"})
    heading: str = Field(default="", description="the heading its next steps stand under")

    @property
    def report(self) -> view.Report:
        return view.Report(blocks=[
            view.Text(text=reports.line(CASE_SHOW, "case", case=self.case, study=self.study,
                                        point=Sentence.plain(self.point),
                                        stages=say(count(len(self.stages), "stage")))),
            view.Table.of(ShownStage, [{**s.model_dump(include=set(SHOWN) - {"outcomes", "install"}),
                                        "outcomes": identity.outcomes_said(s.outcomes, s.engine or None),
                                        "install": _install_said(s.install) if s.install is not None else None,
                                        "folder": text.path(s.folder) if s.folder else ""}
                                       for s in self.stages], *SHOWN),
            *([view.Table.of(ShownRun, [r.model_dump() for r in self.runs], "stage", "run", "shows", "state", "words",
                             "read", "outcome")] if self.runs else []),
            *([view.Next(label=self.heading, actions=self.next)] if self.next else [])])


def _short(kind: str, id_: str) -> str:
    return f"{kind} {cases.short(id_)}"


def _install_said(install: runs.RunInstall) -> Sentence:
    """An install as `case show`'s cell says it: by its one sentence (`documents.install_said`), each
    SHA-256 of it shortened as a table's cell shortens every one (`cases.short`)."""
    held = install.model_dump(mode="json", by_alias=True)
    digests = {"install_fingerprint": install.install_fingerprint, "lock_sha256": install.lock_sha256}
    return documents.install_said(held | {k: cases.short(v) for k, v in digests.items() if v is not None})


def _run_outcome(ctx: Context, run: Path) -> str:
    """A solve run's run-status record in words (models.md § 9.1): its outcome, whether it
    converged, each result norm; nothing for a run that holds none."""
    held = flow.run_status(ctx, run)
    if not held.there:
        return ""
    if not held.reads:
        return f"its run-status record {held.problem}"
    said = [held.value.outcome, f"{catalogue.stages(ctx).shown.converged}: {flow.converged(held)}"]
    said += [f"result norm of {s} {number_text(n)}" for s, n in held.value.norm.items()]
    return ", ".join(filter(None, said))


@operation(CASE_SHOW, result=CaseShow)
def case_show(req: CaseShowRequest, ctx: Context) -> CaseShow:
    """Show one case in full, stage by stage and run by run, on one machine. Each stage with its state
    and what it was prepared with; each run with what it read and how it ended. Changes nothing but
    the record of an ended run."""
    opened = opened_of(req, ctx)
    written = cases.written(opened)
    found = [(study_name, case_id) for study_name, held in written.items() if req.study in (None, study_name)
             for case_id in held if case_id.startswith(req.case)]
    if not found:
        raise UsageError(say("no case written for {study} has an ID starting {case}",
                             study=req.study if req.study else say("any study"), case=req.case),
                         (actions.command(CASE_LIST, project=opened.project.name),), code="no-such-case",
                         subject=req.case)
    if len(found) > 1:
        raise UsageError(say("{case} matches {count}: give more of its ID, or its study", case=req.case,
                             count=say(count(len(found), "case"))), tuple(actions.command(CASE_SHOW, project=opened.project.name, case=cid,
                                                    study=s) for s, cid in found),
                         code="case-ambiguous", subject=req.case)
    (study_name, case_id), = found
    t = prepare.machine(req, ctx, opened, study_name, CASE_SHOW)
    rf = folder.opened(ctx, opened, study_name, t.name)
    unread: list[Issue] = []
    order = list(catalogue.stages(ctx).kinds)
    shown_stages, runs_, steps = [], [], {}
    held = written[study_name][case_id]
    part = opened.parts.get(str(Address(opened.layout.kind_of(study.KEY), study_name)))
    writer = graph.writer_of(ctx, opened, part) if part is not None and part.data is not None else None
    found_ = _stages(ctx, rf, unread)
    unread += [i for i in (rf.held_unread(),) if i is not None]
    there = {f.id for f in found_}
    for sid, h in sorted(rf.held_back().items()):      # a stage held back has no folder: its record is kept there
        if sid not in there:
            stage_folder = door.stage_folder(opened, study_name, t.name, h.record.kind, sid)
            found_.append(FoundStage(rf.machine, h.record.kind, sid, folder=stage_folder,
                                     held=identity.StageFile(schema=identity.SHAPE, record=h.record),
                                     seen=rf.stage(stage_folder)))
    chain = sorted(_case_stages(ctx, found_, held, writer, definitions.declared(opened, ctx).whole)
                   if not isinstance(held, str) else [], key=lambda f: (f.machine, order.index(f.kind)))
    engines = catalogue.engines(ctx)
    for f in chain:
        made = f.held
        held = rf.made_with(f.folder) if f.seen.facts.there else None
        prepared = [f"on {held.machine}, in {held.environment}" if held is not None else f"on {f.machine}"]
        if held is not None and made.record.documents.writer_input:
            input_files = {n: h for n, h in held.files.items() if n not in _prepared_files(ctx)}
            prepared.append("its input " + ", ".join(f"{n} {cases.short(h)}" for n, h in input_files.items()))
        o = identity.outcomes(made.record, engines.get(made.record.engine))
        newest = rf.newest(f.folder) if f.seen.facts.there else None
        started = newest.facts.started if newest is not None else None    # its newest run's own start record
        shown_stages.append(ShownStage(stage=_short(made.kind, f.id), engine=made.record.engine or "",
                                 shows=f.seen.word or "", state=f.seen.state.value,
                                 prepared="; ".join(prepared), install=started.install if started else None,
                                 outcomes=o, folder=str(f.folder) if f.seen.facts.there else ""))
        mine = [flow.there(opened, t, n) for n in f.seen.next]
        steps |= {a.command: a for a in mine if a.command not in steps}   # as the machine takes each (jobs.md § 1)
        unread += flow.held_findings(f.seen, mine)                     # what holds it back (workflow.md § 6)
        for r in rf.runs(f.folder) if f.seen.facts.there else []:   # each run, seen once by the run folder
            observed_ = rf.run(r)
            runs_.append(ShownRun(stage=_short(made.kind, f.id), run=r.name, shows=observed_.shows,
                                  state=observed_.state.value,
                                  words=observed_.words, read=flow.read_in_words(ctx, r),
                                  outcome=_run_outcome(ctx, r)))
    held = written[study_name][case_id]
    part = opened.parts.get(str(Address(opened.layout.kind_of(study.KEY), study_name)))
    point = held if isinstance(held, str) else cases.at_point(
        cases.point_shown(Checking.of(opened, ctx, definitions.defined(opened, ctx, compute=False)), part,
                          held.point) if part is not None and part.data is not None
        else {k: cases.shown(v, catalogue.units(ctx)) for k, v in held.point.items()})
    return CaseShow(project=opened.project.name, study=study_name, case=case_id, point=point, stages=shown_stages,
                    runs=runs_, next=list(steps.values()),
                    heading=stages.machine(ctx).heading or "", issues=unread)


def _prepared_files(ctx: Context) -> set[str]:
    """The names of the files a stage folder's `prepared.json` records beside its inputs: the run
    script, femkit's zip and the machine's record (jobs.md § 3, step 7)."""
    files = layout.read_once(ctx)
    return {files.name("script"), files.name("zip"), files.name("machine")}
