"""`femkit/data/stages.toml` and `femkit/data/artifacts.toml` (workflow.md §§ 2.1, 2.2): femkit's
building blocks — the stage kinds a case's stages are instances of — the conceptual steps they
realise, the filler types that fill them, a study's jobs, and the typed artifacts that flow between
stages.

An artifact type is named `<what>/<form>` — `geometry/xao`, `mesh/elmer` — and declares its file's
path in a run, its format in words, whether that file is a folder (`folder`), where femkit opens it,
the environment and the command, and, for a standard form, what the one check of a standard form
holds it to (`form`).

A stage kind states each of its **slots** once — `environment`, `inputs`, `outputs`, `program`,
`check` — or names its **source** (`Sourced`, of the closed list `SOURCES`): its filler's
declaration, the last block of its engine's plan, its engine's form, the form of the solve it takes
from, or the part it brings. An input role states its artifact type, or its source; `placed` where
its program reads the share by a fixed name, and `takes_from` the role of another input whose run it
takes from — its shape and the folders that lead to that run are derived, never stated
(workflow.md § 2.1). A kind states its documents, the part it brings, `per` — how many stages it
makes, of the closed list `PER` — and `job` and `batch`, the job it rides and its batch there. A
program or a check runs `{python}`, then a femkit program by its path in `programs.toml` — or the
file the part it brings holds, or a placeholder naming a program its filler type gives (`{parser}`)
— and its arguments; `before`, where a kind has one, runs the same way before its program. What
its argument lists may name by a placeholder is one closed list, `placeholders`, beside its own
documents, its roles and the programs its filler gives — read by this load check and by folder
writing alike (workflow.md § 2.1).

The conceptual steps (`steps`) each state the kinds that realise them for every engine, or that the
engine's plan realises them. A filler type states how one is chosen (`plan`, `request`, `chain`),
the field of its declaration each slot comes from — for every kind it fills, or per kind — the
kinds whose stages run in the environment its declaration is (`own`), the programs it gives a
kind's argument list by a placeholder (`programs`), and whether an engine fills it. Each job states the study's table its
resources are read from, by the field the study's schema declares, which `schema check` holds to
that schema (definitions.md § 2.3), and its sequence's name. `closing` names, as data, the step a
study's last job ends with.

Their models live here, with the shipped definitions' others, since the catalogue that loads them
sits below the `workflow` package that reads them (framework.md § 1).
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import Annotated, Any, Iterable, Literal, Mapping

from pydantic import ConfigDict, Field, RootModel, ValidationInfo, model_validator

from femkit.core.schema import Model, check_arguments, refuse, templated, whole
from femkit.core.sentence import Sentence, parsed, say

#: An artifact type's name: what it is, its category, then its form (workflow.md § 2.2).
TYPE = re.compile(r"([a-z]+)/[a-z0-9][a-z0-9.-]*")
ArtifactType = Annotated[str, Field(pattern=whole(TYPE.pattern))]


def category(name: str) -> str:
    """The category of the artifact type ``name``: what it is, the name before its `/` — what gives its
    wires their colour on the page (web.md § 8.1)."""
    return TYPE.fullmatch(name).group(1)
#: A role: the name a program and its check call one of their files by.
ROLE = r"[a-z][a-z0-9_]*"
Role = Annotated[str, Field(pattern=whole(ROLE))]
#: A file's name in a stage's folder: no folder, never hidden.
FILE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]*")
#: An artifact's path in a run: steps of a file's name, the first never hidden.
PATH = re.compile(rf"{FILE.pattern}(?:/{FILE.pattern})*")
#: What every program and check of a stage may name beside its own files: the environment's own
#: `python` (jobs.md § 4, block 9).
PYTHON = "python"
#: The closed list of a slot's sources (workflow.md § 2.1).
SOURCES = ("filler", "plan", "form", "solve", "brings")
Source = Literal["filler", "plan", "form", "solve", "brings"]
#: The sources that hand an input role several files, each by its own role within it — the solve's
#: outputs, the files of the part a stage brings — so the role names no one file, and no placeholder.
SEVERAL = ("solve", "brings")
#: The closed list of what a kind's stages are each one of (workflow.md § 2.1).
PER = Literal["case", "engine", "reader", "translator"]
#: The slots of a kind, each stated once or sourced (workflow.md § 2.1).
SLOTS = ("environment", "inputs", "outputs", "program", "check")


class ArtifactView(Model):
    """How an artifact is opened: the environment its command runs in, and the command."""

    environment: str = Field(description="the environment the command runs in, by name")
    command: list[str] = Field(min_length=1, description="the command, `{file}` the artifact's file",
                               json_schema_extra={"placeholders": ["file"]})


class StandardForm(Model):
    """What the one check of a standard form holds a dataset to (workflow.md § 2.4)."""

    over: str = Field(description="the dimension each field lies over")
    coordinates: dict[str, str] = Field(description="each coordinate it always holds, with its unit")
    optional: dict[str, str] = Field(default_factory=dict, description="each coordinate it holds where the solve's "
                                                                       "frame has it, with its unit")
    groups: str = Field(description="the coordinate of the groups' names")
    membership: str = Field(description="the variable over the dimension and the groups saying whether each lies in "
                                        "each group")


class Artifact(Model):
    """One artifact type (workflow.md § 2.2): what flows between stages."""

    file: str = Field(description="its file's path in the run of the stage that writes it")
    format: str = Field(description="its format, in words")
    says: str = Field(description="what a person calls it, in a few words: what the page's legend says a wire "
                                   "carrying it carries", json_schema_extra={"doc": "web.md § 8.1"})
    folder: bool = Field(default=False, description="whether its file is a folder, recorded file by file and shared "
                                                    "so; an input of it is of shape `many`",
                         json_schema_extra={"doc": "workflow.md § 2.2"})
    opened: ArtifactView | None = Field(default=None, description="how femkit opens it; none for a document femkit reads, "
                                                            "or one whose opening is not measured yet")
    form: StandardForm | None = Field(default=None, description="for a standard form, what its check holds it to", json_schema_extra={"doc": "workflow.md § 2.4"})


class ArtifactList(RootModel[dict[ArtifactType, Artifact]]):
    """`artifacts.toml`: each artifact type by its name, `<what>/<form>`. Where each is opened is a
    check between files, `opened`, which its validation context may give: its `environments`, the
    environments' names."""

    model_config = ConfigDict(frozen=True)

    @model_validator(mode="after")
    def _references(self, info: ValidationInfo) -> "ArtifactList":
        problems: list[tuple[tuple, Sentence]] = []
        for name, artifact in self.root.items():
            if not PATH.fullmatch(artifact.file):
                problems.append(((name, "file"), say("{file} is no path in a run: steps of letters, digits, {marks}, "
                                                     "none hidden", file=artifact.file, marks=_marks())))
            if artifact.opened is None:
                continue
            try:
                check_arguments(artifact.opened.command, frozenset({"file"}))
            except ValueError as exc:
                problems.append(((name, "opened", "command"), exc.args[0]))
        environments = (info.context or {}).get("environments")
        refuse("ArtifactList", problems + (opened(self.root, environments) if environments is not None else []))
        return self


def _marks() -> Sentence:
    """The marks a file's name may hold beside letters and digits, as a sentence lists them."""
    return say("{marks}", marks=[".", "_", "-"])


def opened(artifacts: dict[str, Artifact], environments) -> list[tuple[tuple, Sentence]]:
    """Each artifact type opened in an environment none of ``environments`` is, at its key: a check
    between `artifacts.toml` and the environments (definitions.md § 2.2)."""
    names = set(environments)
    return [((name, "opened", "environment"), say("{environment} is no environment (they are: {environments})",
                                                  environment=a.opened.environment, environments=sorted(names)))
            for name, a in artifacts.items() if a.opened is not None and a.opened.environment not in names]


class Sourced(Model):
    """A slot a kind names the source of, rather than stating it (workflow.md § 2.1)."""

    source: Source = Field(description="where it comes from: `filler`, its filler; `plan`, the engine's route; "
                                       "`form`, the engine's form; `solve`; or `brings`")


class InputRole(Model):
    """One input role of a kind (workflow.md § 2.1): its artifact type, or its source; whether its
    program reads it by a fixed name; the role whose run it takes from."""

    type: ArtifactType | None = Field(default=None, description="its artifact type, stated by the kind")
    source: Source | None = Field(default=None, description="where it comes from, where the kind states no type")
    placed: bool = Field(default=False, description="its program reads the share by a fixed name: a link of its "
                                                    "artifact's file name in the run", json_schema_extra={
                                                        "doc": "jobs.md § 2"})
    takes_from: Role | None = Field(default=None, description="the input role whose run it takes from, never its "
                                                              "own stage's newest run")

    @model_validator(mode="after")
    def _one(self) -> "InputRole":
        if (self.type is None) == (self.source is None):
            refuse("InputRole", [((), say("an input role states its artifact type or names its source: one of the "
                                          "two"))])
        return self


class ConceptualStep(Model):
    """A conceptual step (workflow.md § 2.1): the kinds that realise it for every engine, or the
    engine's plan."""

    kinds: list[str] | None = Field(default=None, description="the kinds that realise it for every engine, in order")
    plan: bool = Field(default=False, description="whether the chosen engine's plan realises it, naming its blocks "
                                                  "or its kind", json_schema_extra={"doc": "definitions.md § 4"})

    @model_validator(mode="after")
    def _one(self) -> "ConceptualStep":
        if (self.kinds is not None) == self.plan:
            refuse("ConceptualStep", [((), say("a step names the kinds that realise it, or is left to the plan: one of "
                                               "the two"))])
        return self


class ToolType(Model):
    """A filler type (workflow.md § 2.1): how one is chosen, the field of its declaration each slot
    is filled from, the kinds whose stages run in the environment its declaration is, the programs
    it gives and whether an engine fills it."""

    rule: Literal["plan", "request", "chain"] = Field(description="how one is chosen: the engine's plan names it, "
                                                                  "a command's option names it, or its types join "
                                                                  "a chain")
    declarations: str = Field(description="which shipped definitions hold its entries, by their name in the "
                                          "catalogue: `meshers`, `converters`, `environments`", json_schema_extra={"doc": "definitions.md § 2.1"})
    engine: bool = Field(default=False, description="whether an engine fills it: its kind may take its form")
    slots: dict[str, str] = Field(default_factory=dict, description="each slot it fills for every kind, with the "
                                                                    "field of its entry that fills it")
    kinds: dict[str, dict[str, str]] = Field(default_factory=dict, description="each slot it fills for one kind, "
                                             "by the kind, where one filler type fills several kinds differently")
    own: list[str] = Field(default_factory=list, description="the kinds whose stages run in the environment its "
                                                             "declaration is — the requested engine's, as the "
                                                             "catalogue resolves it — rather than one a field names",
                           json_schema_extra={"doc": "workflow.md § 2.1"})
    programs: dict[str, str] = Field(default_factory=dict, description="each program it gives a kind's argument "
                                                                       "list, by the placeholder naming it there, with "
                                                                       "the field of its declaration naming its path")
    stage_parts: list[str] = Field(description="the parts of its declaration a stage it fills is made from, each a "
                                   "field of it; an empty list: none, the stage holding its filler by its name alone",
                                   json_schema_extra={"doc": "workflow.md §§ 2.1, 4"})

    def slot(self, kind: str, slot: str) -> str | None:
        """The field of its declaration that fills ``slot`` of ``kind``; None where it fills none."""
        return self.kinds.get(kind, {}).get(slot, self.slots.get(slot))

    @model_validator(mode="after")
    def _own(self) -> "ToolType":
        if self.own and self.declarations != "environments":
            refuse("ToolType", [(("own",), say("a kind runs in the environment its filler's declaration is only where "
                                               "its declarations are {environments}", environments="environments"))])
        problems = [(("own",), say("{kind} runs in its filler's own environment and in the one a field names: one of "
                                   "the two", kind=kind)) for kind in self.own if self.slot(kind, "environment") is not None]
        refuse("ToolType", problems)
        return self


class StageKind(Model):
    """One kind of stage (workflow.md § 2.1): each slot stated or sourced, its documents, the part it
    brings, how many stages it makes, the job it rides."""

    description: str = Field(description="what the stage does, in one sentence")
    filled_by: str | None = Field(default=None, description="the filler type that fills it, where one does",
                                  json_schema_extra={"doc": "workflow.md § 2.1"})
    environment: str | Sourced | None = Field(default=None, description="the environment it runs in, by its name, "
                                              "or its source", json_schema_extra={"doc": "workflow.md § 2.1"})
    documents: dict[str, str] = Field(default_factory=dict, description="the documents femkit writes for it, each by "
                                      "its kind, with its file's name in the stage's folder")
    brings: str | None = Field(default=None, description="the part kind whose fixed files a stage of it gets in "
                                                         "its folder; none for one that brings none", json_schema_extra={
                                                             "doc": "workflow.md § 2.1"})
    section: str = Field(description="the section of the project layout it is made from: its stages' cards wear that "
                                     "section's colour and shape, which a stage's node gives",
                         json_schema_extra={"doc": "web.md § 7.6"})
    per: list[PER] = Field(min_length=1, description="what each of its stages is one of: `case`, `engine`, `reader`, "
                                                     "`translator`", json_schema_extra={"doc": "workflow.md § 2.1"})
    job: str = Field(pattern=whole(ROLE), description="the study's job its stages ride",
                     json_schema_extra={"doc": "workflow.md § 5"})
    batch: str = Field(pattern=whole(ROLE), description="the name of its batch in that job",
                       json_schema_extra={"doc": "workflow.md § 5"})
    inputs: dict[Role, InputRole] | Sourced | None = Field(default=None, description="what it reads from the stages "
                                                           "before it, by role, or its source")
    outputs: dict[Role, ArtifactType] | Sourced | None = Field(default=None, description="what it always writes, by "
                                                               "role, or its source")
    asked: dict[Role, ArtifactType] = Field(default_factory=dict, description="what it writes only when asked: "
                                                                              "when a later stage reads it, or the "
                                                                              "component's `[outputs]` names it")
    program: list[str] | Sourced | None = Field(default=None, description="its program: `{python}`, the program it "
                                                "runs and its arguments, or its source")
    check: list[str] | Sourced | None = Field(default=None, description="its check, which writes the run's "
                                                                        "verdict, `{checked}`, and each output's "
                                                                        "SHA-256, `{outputs}`; or its source")
    before: list[str] | None = Field(default=None, description="what runs before its program in the run, which must "
                                                               "pass for the program to run: the solve's names check",
                                     json_schema_extra={"doc": "jobs.md § 2"})
    one_process: bool = Field(default=False, description="whether it runs as one process, `ranks = 1`, whatever its "
                              "job holds", json_schema_extra={"doc": "jobs.md § 1.1"})
    by_role: bool = Field(default=False, description="whether its program is handed each share by its role, "
                          "`ROLE={share:FILE}`, after its arguments: a read's and an observe stage's, whose shares "
                          "are as many as their solve writes", json_schema_extra={"doc": "workflow.md § 2.1"})

    def sourced(self, slot: str) -> str | None:
        """The source ``slot`` names, or None where the kind states it."""
        value = getattr(self, slot)
        return value.source if isinstance(value, Sourced) else None

    def stated_inputs(self) -> dict[str, InputRole]:
        """Its input roles, where it states them by role; none where it names their source whole."""
        return self.inputs if isinstance(self.inputs, dict) else {}

    def stated_outputs(self) -> dict[str, str]:
        return self.outputs if isinstance(self.outputs, dict) else {}


class JobKind(Model):
    """One of a study's jobs (workflow.md § 5): the study's table its resources are read from, and
    its sequence's name."""

    resources: str = Field(description="the study's table its resources are read from, by the field the study's "
                                       "schema declares — `meshing.resources`", json_schema_extra={
                                           "doc": "workflow.md § 5"})
    sequence: str = Field(pattern=whole(ROLE), description="the name of its sequence, where it holds several kinds' "
                                                           "batches, before `-<engine>-<study>-NNN`")


class Closing(Model):
    """The step a study's last job ends with, as data (workflow.md § 5)."""

    operation: str = Field(description="the command, by its registered name")
    request: dict[str, templated("project", "study", "engine")] = Field(
        default_factory=dict, description="the command's values, each a placeholder of the study's: `{project}`, "
                                          "`{study}`, `{engine}`")
    describe: str = Field(description="what the step says")
    heading: str = Field(description="the heading it stands under, once every observable is computed")


class Offered(Model):
    """What `study prep` offers next, and the words it says it in (workflow.md § 7)."""

    launch: str = Field(description="the heading of the launch of each job not launched yet")
    here: str = Field(description="what such a launch says where it runs on this machine")
    background: str = Field(description="what such a launch says of how it runs")
    stages: str = Field(description="the heading of the study's stages, offered where no launch is")


class CardWords(Model):
    """What a node's card says of it in the flowchart, in the person's words (workflow.md § 3; web.md
    § 7.6): the label of each fact a stage's card shows, and the tag of the stages several cases
    share; the label of each fact a part's shows — a study's, a definition's, the project's."""

    environment: str = Field(description="the label of the environment it runs in")
    folder: str = Field(description="the label of its calculation folder")
    converged: str = Field(description="the label of whether its newest run's solver converged, for a solve")
    read: str = Field(description="the label of the run its newest run read of each stage it takes from")
    shared: templated("cases") = Field(description="the tag of a stage several cases share, `{cases}` how many")
    makes: str = Field(description="the label of how many cases `study prep` makes now of a study, or why it cannot")
    value: str = Field(description="the label of a definition's value")
    description: str = Field(description="the label of the project's description, its banner's")


class Stages(Model):
    """`stages.toml`: the file a stage's folder keeps what it is made from in; the conceptual steps;
    the filler types; each stage kind by its name — the name its folders are formed by
    (projects.md § 2) — each job; the closing step; and the words its stages are said in. Its validation context may hold
    `environments`, `artifacts` (the artifact types' names), `programs` (femkit's programs a stage
    runs, by their paths), `documents` (the kinds of document a stage may be handed), `types` (each
    type of shipped definition with its model), `parts` (each part kind of the project layout with
    the files every part of it holds by a fixed name) and `operations` (each registered operation's
    request model by its name, as `schema check` gives them): given, what each kind names is one of
    them, each filler type's declarations a type and each part a stage is made from a field of its
    model, and the closing step's operation one whose request has each field it fills."""

    stage_record: str = Field(pattern=whole(FILE.pattern), description="the file where a stage's folder keeps "
                              "its record, whose SHA-256 with the record's shape is the stage's ID",
                              json_schema_extra={"doc": "workflow.md § 4"})
    status: ArtifactType = Field(description="the file type of the run-status record a solve's check writes, one "
                                             "shape for every engine",
                                 json_schema_extra={"doc": "models.md § 9.1"})
    placeholders: list[Annotated[str, Field(pattern=whole(ROLE))]] = Field(
        description="what a stage's commands may name by a placeholder beside its kind's documents, its roles and "
                    "the programs its tool gives: `python`, the environment's own python, and each record of its "
                    "run, by its name in the run's catalogue of files", json_schema_extra={"doc": "workflow.md § 2.1"})
    steps: dict[Annotated[str, Field(pattern=whole(ROLE))], ConceptualStep] = Field(
        description="the conceptual steps, in their order", json_schema_extra={"doc": "workflow.md § 2.1"})
    fillers: dict[Annotated[str, Field(pattern=whole(ROLE))], ToolType] = Field(
        description="each filler type by its name", json_schema_extra={"doc": "workflow.md § 2.1"})
    kinds: dict[Annotated[str, Field(pattern=whole(ROLE))], StageKind] = Field(
        description="each stage kind by its name, the name its folders are formed by",
        json_schema_extra={"doc": "workflow.md § 2.1"})
    jobs: dict[Annotated[str, Field(pattern=whole(ROLE))], JobKind] = Field(
        description="each job a study's stages ride", json_schema_extra={"doc": "workflow.md § 5"})
    closing: Closing = Field(description="the step a study's last job ends with", json_schema_extra={
        "doc": "workflow.md § 5"})
    next: Offered = Field(description="what `study prep` offers next, in its words", json_schema_extra={
        "doc": "workflow.md § 7"})
    shown: CardWords = Field(description="what a stage's card says of it, in its words", json_schema_extra={
        "doc": "workflow.md § 3"})

    @model_validator(mode="after")
    def _whole(self, info: ValidationInfo) -> "Stages":
        context = info.context or {}
        problems: list[tuple[tuple, Sentence]] = []
        planned = self.planned()
        if PYTHON not in self.placeholders:
            problems.append((("placeholders",), say("{python}, the environment's own python every program runs on, is "
                                                    "not among them", python=PYTHON)))
        problems += [(("placeholders",), say("{name} is named twice", name=p)) for p in sorted(set(self.placeholders))
                     if self.placeholders.count(p) > 1]
        types = context.get("types")
        problems += [(("fillers", name, "declarations"), say("{declarations} is no type of shipped definition (they "
                                                             "are: {types})", declarations=f.declarations,
                                                             types=sorted(types)))
                     for name, f in self.fillers.items() if types is not None and f.declarations not in types]
        for name, f in self.fillers.items():          # each part a stage is made from a field of its declarations
            model = types.get(f.declarations) if types is not None else None
            problems += [(("fillers", name, "stage_parts"), say("{part} is no field of an entry of {declarations}",
                                                                part=p, declarations=f.declarations))
                         for p in f.stage_parts if model is not None and p not in model.model_fields]
        plans = context.get("plans")                  # the parts of an engine's plan, each a step it is left
        problems += [(("steps", name), say("{name} is left to the engine's plan, which has no part of that name (its "
                                           "parts are: {parts})", name=name, parts=sorted(plans)))
                     for name, step in self.steps.items() if plans is not None and step.plan and name not in plans]
        problems += [(("steps",), say("an engine's plan holds {name}, which no step leaves to it", name=name))
                     for name in sorted(plans or ()) if not (name in self.steps and self.steps[name].plan)]
        for name, step in self.steps.items():
            problems += [(("steps", name, "kinds"), say("{kind} is no kind `stages.toml` declares", kind=k))
                         for k in step.kinds or () if k not in self.kinds]
        for name, kind in self.kinds.items():
            problems += [(("kinds", name, *at), why)
                         for at, why in _kind_problems(name, kind, self, name in planned, context)]
        for job in {k.job for k in self.kinds.values()} - set(self.jobs):
            problems.append((("jobs",), say("{job} is a kind's job, and no {jobs} declares it", job=job, jobs="[jobs]")))
        given: set[str] = set()                  # each kind taking only from kinds before it (workflow.md § 7)
        for name, kind in self.kinds.items():
            problems += [(("kinds", name, "inputs", r), say("{type} is given by no kind declared before it: a job runs "
                                                            "its batches in the kinds' order", type=i.type))
                         for r, i in kind.stated_inputs().items()
                         if i.type is not None and i.takes_from is None and i.type not in given]
            given |= {*kind.stated_outputs().values(), *kind.asked.values()}
        batches = [(k.job, k.batch) for k in self.kinds.values()]
        problems += [(("kinds", name, "batch"), say("{batch} is another kind's batch in {job} too", batch=kind.batch,
                                                    job=kind.job))
                     for name, kind in self.kinds.items() if batches.count((kind.job, kind.batch)) > 1]
        refuse("Stages", problems + self.references(context))
        return self

    def references(self, context: Mapping[str, Any]) -> list[tuple[tuple, Sentence]]:
        """What it names of other files, against what ``context`` gives — each check left out where
        it gives none (definitions.md §§ 2.2, 2.3): the `environments`, the `artifacts`' types and
        femkit's `programs` a stage runs, as the catalogue loaded them; the project layout's `parts`,
        each with the files every part of it holds by a fixed name, and the registered `operations`,
        each with its request model, as `schema check` gives them."""
        problems: list[tuple[tuple, Sentence]] = []
        artifacts, operations = context.get("artifacts"), context.get("operations")
        if artifacts is not None and self.status not in artifacts:
            problems.append((("status",), _no_type(self.status)))
        for name, kind in self.kinds.items():
            problems += [(("kinds", name, *at), why) for at, why in _kind_references(kind, self, context)]
        if operations is not None:               # the closing step, as a state table's action is (core.md § 7)
            request = operations.get(self.closing.operation)
            problems += [(("closing", "operation"), say("{operation} is no registered operation",
                                                        operation=self.closing.operation))] \
                if request is None else \
                [(("closing", "request", key), say("{operation}'s request has no field {key}",
                                                   operation=self.closing.operation, key=key))
                 for key in self.closing.request if key not in request.model_fields]
        return problems

    def planned(self) -> set[str]:
        """The kinds no step realises for every engine: those the engine's plan composes."""
        every = {k for s in self.steps.values() for k in s.kinds or ()}
        return set(self.kinds) - every

    def ordered(self) -> list[str]:
        """The kinds in the order a study's stages come in — each step's own, the plan's in the
        order `stages.toml` declares them — so a stage comes after every stage it takes from."""
        return list(self.kinds)


def _no_type(name: str) -> Sentence:
    """An artifact type `artifacts.toml` does not declare."""
    return say("{type} is no artifact type `artifacts.toml` declares", type=name)


def _source_on(source: str, on: str) -> Sentence:
    """A source on a kind it cannot be on: `{source}` and what the kind lacks."""
    return say("a {source} source on a kind {on}", source=source, on=say(on))


def _kind_problems(name: str, kind: StageKind, whole_: Stages, planned: bool,
                   context: dict) -> list[tuple[tuple, Sentence]]:
    """What is wrong with one stage kind, each at its key (workflow.md § 2.1; definitions.md § 2.2)."""
    problems: list[tuple[tuple, Sentence]] = []
    filler = whole_.fillers.get(kind.filled_by) if kind.filled_by is not None else None
    if kind.filled_by is not None and filler is None:
        problems.append((("filled_by",), say("{filler} is no filler type `stages.toml` declares", filler=kind.filled_by)))
    for slot in SLOTS:
        value = getattr(kind, slot)
        if value is None and slot not in ("check",):
            problems.append(((slot,), say("a slot is stated or names its source: this one is neither")))
        if value is None and slot == "check":
            problems.append(((slot,), say("every kind's check is a program, stated or sourced")))
    sources = {slot: kind.sourced(slot) for slot in SLOTS}
    sources |= {f"inputs.{r}": i.source for r, i in kind.stated_inputs().items() if i.source is not None}
    for at, source in sources.items():
        key = tuple(at.split("."))
        if source == "filler" and filler is None:
            problems.append((key, _source_on("filler", "no filler type fills")))
        if source == "filler" and filler is not None and filler.slot(name, key[0]) is None \
                and not (key[0] == "environment" and name in filler.own):
            problems.append((key, say("its filler type {filler} maps no field of its declaration to {slot}",
                                      filler=kind.filled_by, slot=key[0])))
        if source == "plan" and not planned:
            problems.append((key, _source_on("plan", "no conceptual step leaves to the engine's plan")))
        if source == "form" and not (filler is not None and filler.engine):
            problems.append((key, _source_on("form", "no engine fills")))
        if source == "brings" and kind.brings is None:
            problems.append((key, _source_on("brings", "that brings no part")))
    roles = kind.stated_inputs()
    problems += [(("inputs", r, "takes_from"), say("{role} is no input role of the kind", role=i.takes_from))
                 for r, i in roles.items() if i.takes_from is not None and i.takes_from not in roles]
    documents = context.get("documents")
    problems += [(("documents", d), say("{file} is no file's name in a run: letters, digits, {marks}, in no folder and "
                                        "not hidden", file=f, marks=_marks()))
                 for d, f in kind.documents.items() if not FILE.fullmatch(f)]
    if documents is not None and set(kind.documents) - documents:
        problems.append((("documents",), say("{named}: no document a stage is handed (they are: {documents})",
                                             named=sorted(set(kind.documents) - documents),
                                             documents=sorted(documents))))
    for field in ("program", "check", "before"):
        template = getattr(kind, field)
        if isinstance(template, list) and (why := arguments_problem(template)) is not None:
            problems.append(((field,), why))
    problems += _placeholder_problems(kind, set(filler.programs) if filler is not None else set(), whole_.placeholders)
    return problems


def _kind_references(kind: StageKind, whole_: "Stages", context: Mapping[str, Any]) -> list[tuple[tuple, Sentence]]:
    """What one stage kind names of other files, against what ``context`` gives, each at its key
    (definitions.md §§ 2.2, 2.3): its environment; the part it brings, among the layout's; each artifact
    type it names; and each program it runs, femkit's, a file the part it brings holds, or one its
    filler type gives — judged only where it is known which: a kind that brings a part, once the
    layout is given."""
    problems: list[tuple[tuple, Sentence]] = []
    filler = whole_.fillers.get(kind.filled_by) if kind.filled_by is not None else None
    roles = kind.stated_inputs()
    environments, artifacts = context.get("environments"), context.get("artifacts")
    programs, parts = context.get("programs"), context.get("parts")
    if environments is not None and isinstance(kind.environment, str) and kind.environment not in environments:
        problems.append((("environment",), say("{environment} is no environment", environment=kind.environment)))
    if parts is not None and kind.brings is not None and kind.brings not in parts:
        problems.append((("brings",), say("{part} is no part kind of the project layout (they are: {parts})",
                                          part=kind.brings, parts=sorted(parts))))
    typed = [(("inputs", r, "type"), i.type) for r, i in roles.items() if i.type is not None]
    typed += [(("outputs", r), t) for r, t in kind.stated_outputs().items()]
    typed += [(("asked", r), t) for r, t in kind.asked.items()]
    problems += [(at, _no_type(t)) for at, t in typed if artifacts is not None and t not in artifacts]
    gives = set(filler.programs) if filler is not None else set()
    for field in ("program", "check", "before"):
        template = getattr(kind, field)
        if not isinstance(template, list) or programs is None or arguments_problem(template) is not None:
            continue
        runs = ran(template)
        own = set(parts.get(kind.brings, ())) if parts is not None and kind.brings is not None and field == "program" \
            else set()
        unknown = field == "program" and kind.brings is not None and parts is None   # the layout's, given by schema check
        if not (is_placeholder(runs) and runs[1:-1] in gives) and runs not in programs and runs not in own \
                and not unknown:
            problems.append(((field,), say("{program} is none of femkit's programs in `programs.toml`, nor a file every "
                                           "{part} holds", program=runs, part=kind.brings) if own else
                             say("{program} is none of femkit's programs in `programs.toml`", program=runs)))
    return problems


def _placeholder_problems(kind: StageKind, gives: set[str], fixed: list[str]) -> list[tuple[tuple, Sentence]]:
    """Each name two sources of placeholders give — a role named like a document or a name of the
    closed list ``fixed`` (`stages.toml`'s `placeholders`), a document named like one of those, a
    program its filler gives named like any of them — so one placeholder would name two; and, in
    each argument list the kind states, each placeholder naming none of them — checked where the
    kind states its roles — one it writes only when asked named as always handed, or one always
    written named as one it may lack (workflow.md § 2.1; definitions.md § 2.2)."""
    problems: list[tuple[tuple, Sentence]] = []
    taken = reserved(fixed, kind.documents)
    problems += [(("documents", d), say("{name} would name a placeholder of {placeholders} as well as this document",
                                        name="{%s}" % d, placeholders="placeholders"))
                 for d in kind.documents if d in fixed]
    roles = {**{("inputs", r): r for r in kind.stated_inputs()}, **{("outputs", r): r for r in kind.stated_outputs()},
             **{("asked", r): r for r in kind.asked}}
    several = {("inputs", r) for r, i in kind.stated_inputs().items() if i.source in SEVERAL}
    problems += [(at, say("{name} would name a document or a record of the run as well as this file",
                          name="{%s}" % r))
                 for at, r in roles.items() if r in taken and at not in several]
    problems += [(("filled_by",), say("{name}, a program its filler gives, would name a document, a role or a "
                                      "placeholder of {placeholders} as well", name="{%s}" % g,
                                      placeholders="placeholders"))
                 for g in sorted(gives & {*taken, *roles.values()})]
    known = isinstance(kind.inputs, dict) and isinstance(kind.outputs, dict)
    names = {*taken, *roles.values(), *gives}
    always = set(kind.stated_outputs())
    for field in ("program", "check", "before"):
        template = getattr(kind, field)
        if not isinstance(template, list):
            continue
        for p in (p for argument in template for p in parsed(argument)):
            if known and p.name not in names:
                problems.append(((field,), say("{name} names none of the kind's files, documents or records",
                                               name="{%s}" % p.name)))
            elif p.name in kind.asked and not p.optional:
                problems.append(((field,), say("{name} is written only when asked: {asked}", name="{%s}" % p.name,
                                               asked="{%s?}" % p.name)))
            elif p.name in always and p.optional:
                problems.append(((field,), say("{name} is always written: {always}", name="{%s?}" % p.name,
                                               always="{%s}" % p.name)))
    return problems


#: Where a stage's argument list names the program it runs: after `{python}`, the environment's own
#: python (workflow.md § 2.1; jobs.md § 4, block 9).
RUNS = 1


def ran(template: list[str]) -> str:
    """The program a stage's program or check runs: what its argument list names after `{python}` —
    a path in `programs.toml`, a file the part it brings holds, or a placeholder its filler gives."""
    return template[RUNS]


def is_placeholder(word: str) -> bool:
    return word.startswith("{") and word.endswith("}")


def file_of(path: str) -> str:
    """A program's file's name in a folder: its path's last step (workflow.md § 2.1)."""
    return PurePosixPath(path).name


def reserved(fixed: Iterable[str], documents: Iterable[str]) -> set[str]:
    """The names no role may take, since its placeholder names another file: those of the closed
    list ``fixed`` — `stages.toml`'s `placeholders`, `{python}` and the records a run writes — and
    the documents a stage is handed (workflow.md § 2.1)."""
    return {*fixed, *documents}


def arguments_problem(template: list[str], run: bool = True) -> Sentence | None:
    """Why an argument list is not one a stage runs, or None: with ``run``, `{python}`, then a
    program, then its arguments; each placeholder a whole argument with no argument of its own."""
    try:
        check_arguments(template, frozenset({p.name for a in template for p in parsed(a)}))
    except ValueError as exc:
        return exc.args[0]
    if run and (len(template) <= RUNS or template[0] != "{" + PYTHON + "}"):
        return say("a stage's program runs on its environment's own python: {python}, then the program it runs",
                   python="{%s}" % PYTHON)
    for argument in template[RUNS + 1:] if run else template:
        for p in parsed(argument):
            if p.argument is not None or p.span != (0, len(argument)):
                return say("{argument}: a placeholder is a whole argument, with no argument of its own",
                           argument=argument)
            if not re.fullmatch(ROLE, p.name):
                return say("{argument}: {name} is no role", argument=argument, name="{%s}" % p.name)
    return None
