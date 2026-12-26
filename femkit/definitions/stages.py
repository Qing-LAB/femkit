"""`femkit/data/stages.toml` and `femkit/data/artifacts.toml` (workflow.md §§ 2.1, 2.2): the stage
kinds a case's stages are instances of, the phases of the flowchart they realise, and the typed
artifacts that flow between stages.

An artifact type is named `<what>/<name>` — `geometry/xao`, `mesh/elmer`, `form/along_line` — and
declares its file's path in a run, its format in words, whether that file is a folder (`folder`),
how femkit opens it, the tool and the command, and, for a standard form, of the category `form`,
what the one check of a standard form holds it to (`form`), required of it, with no folder and no
opening: the one rule of a row read by itself (`row_problems`). Where that tool runs is the run
layer's one table's (jobs.md § 1.3).
The one model of a row, `Artifact`, reads `artifacts.toml`'s and the form a translator declares
under its `gives` alike (workflow.md § 2.2).

A stage runs one **tool**, declared once: what it reads, what it writes, its program and its check
(definitions.md § 1). A stage kind states how its tool is found (`tool`): the engine chosen, `engine`;
one an engine's route names among the declarations of a type of shipped definition, `meshers` or
`converters`; or none, where the kind is its own tool. It states each of its **slots** once —
`inputs`, `outputs`, `program`, `check` — or names its **source** (`Sourced`, of the closed list
`SOURCES`): its tool's declaration, by the field the tool declares it in (`TOOL_FIELDS`: what it
reads, what it writes, its program, its check), the last stage of its engine's route, its engine's
form, the form of the solve it takes from, or the part it brings. An input role states its artifact
type, or its source; `placed` where its program reads the share by a fixed name, and `takes_from`
the role of another input whose run it takes from — its shape and the folders that lead to that run
are derived, never stated (workflow.md § 2.1). A kind states its documents, the part it brings,
`per` — how many stages it makes, of the closed list `PER`. Where it runs, its resources, whether it
runs one process and the job that holds its stages are the run layer's, never a kind's (jobs.md
§§ 1.2, 1.3). A program or a check runs `{python}`, then a
femkit program by its path in `programs.toml` — or a placeholder naming a program the engine gives
(`GIVES`: `{parser}`, `{solve}`) — and its arguments;
`before`, where a kind has one, runs the same way before its program. What its argument lists may
name by a placeholder is one closed list, `placeholders`, beside its own documents, its roles and
the programs its tool gives — read by this load check and by folder writing alike (workflow.md
§ 2.1). Among them `{part_script}`, the script of the part the kind brings, by the name the project
layout fixes for it (`Layout.script`), the one way a stage's program is handed the person's script:
a kind that brings no part, or a part with no script, names none, and no tool's line does.

The phases (`phases`) each state the kinds that realise them for every engine, or that the engine's
route realises them (`route`).

Their models live here, with the shipped definitions' others, since the catalogue that loads them
sits below the `workflow` package that reads them (framework.md § 1).
"""

from __future__ import annotations

import re
from functools import cache
from pathlib import PurePosixPath
from typing import Annotated, Any, Iterable, Literal, Mapping, Union

from pydantic import BaseModel, ConfigDict, Field, RootModel, StrictBool, StrictInt, StrictStr, ValidationInfo, create_model, model_validator

from femkit.core.schema import Model, check_arguments, refuse, templated, whole
from femkit.core.sentence import Sentence, parsed, say
from femkit.programs import documents

#: A number a stage program's document holds: a whole number or a finite one, never a truth.
_NUMBER = Union[StrictInt, Annotated[float, Field(strict=True, allow_inf_nan=False)]]


@cache
def document(kind: str) -> type[Model]:
    """The model of the stage programs' document ``kind`` — a run's `checked.json`, `outputs.json`,
    `status.json`, `shared.json`, a geometry's `groups.json`, each document a stage is handed —
    derived from its one shape, `femkit/programs/documents.py`'s `SHAPES`, the one home of its
    fields: each key of the shape a field typed as the shape types it, exactly those keys, and its
    `schema` the one its kind is written under (models.md § 2). What `schema.read_record` reads such
    a document by, and a stage's `stage.json` holds its documents by (jobs.md § 5.1; workflow.md
    § 4); the same model each time it is asked. It lies here, below both layers, since a stage's
    record holds documents and a run's records are documents (framework.md § 7.1)."""
    name = "".join(word.title() for word in kind.split("_"))
    return _shaped(name, {"schema": Literal[documents.schema(kind)], **documents.SHAPES[kind]},
                   str(say("The stage programs' {kind} document, in the shape `femkit/programs/documents.py` "
                           "declares, the one home of its fields.", kind=kind)))


def _shaped(name: str, shape: dict, doc: str | None = None) -> type[Model]:
    """A model holding exactly the keys of an object's shape, each typed by its own shape; a key a
    model's own attribute takes held under its name with `_` added, written by its key."""
    fields: dict[str, Any] = {}
    for key, inner in shape.items():
        typed = inner if getattr(inner, "__origin__", None) is Literal else _typed(inner, name + key.title())
        held = f"{key}_" if hasattr(BaseModel, key) else key
        fields[held] = (typed, Field(alias=key) if held != key else ...)
    return create_model(name, __base__=Model, __doc__=doc or f"Of the stage programs' documents: {name}.", **fields)


def _typed(shape: Any, name: str) -> Any:
    """The type a documents' shape describes (`documents.SHAPES`): one of a tuple's shapes; null; a
    finite number; any JSON value (`documents.ANY`); a whole number, a text, a truth; a list of one
    shape; an object keyed by names,
    each value of one shape (`documents.Each`); an object of exactly its keys, its own model."""
    if isinstance(shape, tuple):
        return Union[tuple(_typed(s, name) for s in shape)]
    if shape is None:
        return type(None)
    if shape is documents.NUMBER:
        return _NUMBER
    if shape is documents.ANY:
        return Any
    if shape in (int, str, bool):
        return {int: StrictInt, str: StrictStr, bool: StrictBool}[shape]
    if isinstance(shape, list):
        return list[_typed(shape[0], name)]
    if isinstance(shape, documents.Each):
        return dict[str, _typed(shape.shape, name)]
    if isinstance(shape, dict):
        return _shaped(name, shape)
    raise TypeError(f"{shape!r} is no shape of the stage programs' documents")


#: An artifact type's own name, after its category's `/`: lower-case letters, digits, dots, hyphens
#: and underscores, the first a letter or a digit (workflow.md § 2.2).
OWN = r"[a-z0-9][a-z0-9._-]*"
#: An artifact type's name: what it is, its category, then its own name (workflow.md § 2.2).
TYPE = re.compile(rf"([a-z]+)/{OWN}")
ArtifactType = Annotated[str, Field(pattern=whole(TYPE.pattern))]
#: The category of a standard form, the one store's file a read or an output translator gives
#: (workflow.md §§ 2.2, 2.4).
STANDARD = "form"
#: A standard form's type, `form/<name>`: what a translator `takes` and `gives` (workflow.md § 2.2).
FormType = Annotated[str, Field(pattern=whole(rf"{STANDARD}/{OWN}"))]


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
#: `python` (jobs.md § 4, block 8).
PYTHON = "python"
#: The run's copy of femkit's zip, from which each of femkit's programs starts, `{python} {zip}
#: <entry>` (jobs.md § 1.1; workflow.md § 2.1).
ZIP = "zip"
#: The process count prep fixed for a solve, which the cut of an engine's route alone names
#: (definitions.md § 4; workflow.md § 2.1).
RANKS = "ranks"
#: The script of the part a stage brings, by the name the project layout fixes for it
#: (`Layout.script`, projects.md § 4): what the geometry's program runs (workflow.md § 2.1). Never
#: `script`, which names a run's run script in the run layer's catalogue of files.
PART_SCRIPT = "part_script"
#: The closed list of a slot's sources (workflow.md § 2.1).
SOURCES = ("tool", "route", "form", "solve", "brings")
Source = Literal["tool", "route", "form", "solve", "brings"]
#: The sources that hand an input role several files, each by its own role within it — the solve's
#: outputs, the files of the part a stage brings — so the role names no one file, and no placeholder.
SEVERAL = ("solve", "brings")
#: The closed list of what a kind's stages are each one of (workflow.md § 2.1).
PER = Literal["case", "engine", "reader", "translator"]
#: The slots of a kind, each stated once or sourced, with the field of a tool's declaration a slot its
#: tool fills is read from — what it reads, what it writes, its program and its check, the four things
#: a tool's declaration says (workflow.md § 2.1; definitions.md § 1).
TOOL_FIELDS = {"inputs": "reads", "outputs": "writes", "program": "program", "check": "check"}
SLOTS = tuple(TOOL_FIELDS)
#: How a kind whose tool is the engine finds it: the engine the study is prepared for (workflow.md
#: § 2.1).
ENGINE = "engine"
#: The programs the engine gives a stage's commands, by the placeholder that names each: its parser,
#: and its solve entry where its input is a program, which its declaration names (workflow.md § 2.1).
PARSER = "parser"
GIVES = (PARSER, "solve")


class ArtifactView(Model):
    """How an artifact is opened: the tool its command runs with, which runs where the run layer's
    table says, and the command."""

    tool: str = Field(description="the tool it opens with: a mesher, by its name", json_schema_extra={
        "doc": "jobs.md § 1.3"})
    command: list[str] = Field(min_length=1, description="the command, `{file}` the artifact's file",
                               json_schema_extra={"placeholders": ["file"]})


class StandardForm(Model):
    """What the one check of a standard form holds a dataset to (workflow.md §§ 2.2, 2.4): the
    dimension its values lie over; its coordinates, and those it holds only where the solve's frame has
    them; its variables; and, where its values lie in groups, the coordinate of the groups' names and
    the membership, both or neither."""

    over: str = Field(description="the dimension its values lie over")
    coordinates: dict[str, str] = Field(description="each coordinate it always holds, with its unit")
    optional: dict[str, str] = Field(default_factory=dict, description="each coordinate it holds where the solve's "
                                                                       "frame has it, with its unit")
    variables: dict[str, str] = Field(default_factory=dict, description="each variable it holds, with its unit; none "
                                      "where its variables are the fields the solve wrote, each named by its "
                                      "formulation's declared name, as `form/nodes`' are")
    groups: str | None = Field(default=None, description="where its values lie in groups: the coordinate of the "
                                                         "groups' names")
    membership: str | None = Field(default=None, description="where its values lie in groups: the variable over the "
                                                             "dimension and the groups saying whether each value lies "
                                                             "in each group")

    @model_validator(mode="after")
    def _grouped(self) -> "StandardForm":
        if (self.groups is None) != (self.membership is None):
            refuse("StandardForm", [((), say("a form whose values lie in groups states {groups} and {membership}, "
                                             "both; one that does not states neither", groups="groups",
                                             membership="membership"))])
        return self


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


def row_problems(name: str, artifact: Artifact) -> list[tuple[tuple, Sentence]]:
    """What is wrong with the row of ``name`` read by itself, each at its key below the type
    (workflow.md § 2.2), the one rule of a row wherever it is declared — `artifacts.toml`, or a
    translator's `gives`: its `file` is a path in a run; the command it is opened with names no
    placeholder but `{file}`; and, a standard form's, its `form` is required, it is one file of the
    one store, so no `folder`, and a document femkit reads itself, so no `opened`."""
    problems: list[tuple[tuple, Sentence]] = []
    if not PATH.fullmatch(artifact.file):
        problems.append(((name, "file"), say("{file} is no path in a run: steps of letters, digits, {marks}, "
                                             "none hidden", file=artifact.file, marks=_marks())))
    if artifact.opened is not None:
        try:
            check_arguments(artifact.opened.command, frozenset({"file"}))
        except ValueError as exc:
            problems.append(((name, "opened", "command"), exc.args[0]))
    if category(name) != STANDARD:
        return problems
    if artifact.form is None:
        problems.append(((name,), say("a standard form states its {form}: what a dataset of it holds", form="form")))
    if artifact.folder:
        problems.append(((name, "folder"), say("a standard form is one file of the one store, never a folder")))
    if artifact.opened is not None:
        problems.append(((name, "opened"), say("a standard form is a document femkit reads itself: it states no "
                                               "{opened}", opened="opened")))
    return problems


class ArtifactList(RootModel[dict[ArtifactType, Artifact]]):
    """`artifacts.toml`: each artifact type by its name, `<what>/<name>`, each row held to its own
    rule (`row_problems`). The tool each is opened with is a check between files, `opened`, which its
    validation context may give: its `tools`, the meshers' names."""

    model_config = ConfigDict(frozen=True)

    @model_validator(mode="after")
    def _references(self, info: ValidationInfo) -> "ArtifactList":
        problems = [p for name, artifact in self.root.items() for p in row_problems(name, artifact)]
        tools = (info.context or {}).get("tools")
        refuse("ArtifactList", problems + (opened(self.root, tools) if tools is not None else []))
        return self


def _marks() -> Sentence:
    """The marks a file's name may hold beside letters and digits, as a sentence lists them."""
    return say("{marks}", marks=[".", "_", "-"])


def opened(artifacts: dict[str, Artifact], tools) -> list[tuple[tuple, Sentence]]:
    """Each artifact type opened with a tool none of ``tools`` is — the meshers, by their names — at its
    key: a check between `artifacts.toml` and the meshers (definitions.md § 2.2)."""
    names = set(tools)
    return [((name, "opened", "tool"), say("{tool} is no mesher (they are: {tools})", tool=a.opened.tool,
                                           tools=sorted(names)))
            for name, a in artifacts.items() if a.opened is not None and a.opened.tool not in names]


class Sourced(Model):
    """A slot a kind names the source of, rather than stating it (workflow.md § 2.1)."""

    source: Source = Field(description="where it comes from: `tool`, its tool's declaration; `route`, the engine's "
                                       "route; `form`, the engine's form; `solve`; or `brings`")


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


class Phase(Model):
    """A phase of the flowchart (workflow.md § 2.1): the kinds that realise it for every engine, or the
    engine's route."""

    kinds: list[str] | None = Field(default=None, description="the kinds that realise it for every engine, in order")
    route: bool = Field(default=False, description="whether the chosen engine's route realises it, naming its stages "
                                                   "or its kind", json_schema_extra={"doc": "definitions.md § 4"})

    @model_validator(mode="after")
    def _one(self) -> "Phase":
        if (self.kinds is not None) == self.route:
            refuse("Phase", [((), say("a phase names the kinds that realise it, or is left to the engine's route: one "
                                      "of the two"))])
        return self


class StageKind(Model):
    """One kind of stage (workflow.md § 2.1): how its tool is found, each slot stated or sourced, its
    documents, the part it brings, how many stages it makes."""

    description: str = Field(description="what the stage does, in one sentence")
    tool: str | None = Field(default=None, description="how its tool is found: `engine`, the engine chosen; or the "
                                                       "type of shipped definition holding the tools an engine's route "
                                                       "names for it, `meshers` or `converters`; none: the kind is its "
                                                       "own tool", json_schema_extra={"doc": "workflow.md § 2.1"})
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
    by_role: bool = Field(default=False, description="whether its program is handed each share by its role, "
                          "`ROLE={share:NAME}`, after its arguments: a read's and an observe stage's, whose shares "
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


class CardWords(Model):
    """What a card says of its node in femkit's own words, their one home (workflow.md § 2.1; web.md
    § 7.6): the label of each fact a stage's card and its inspector show, the loop's words, how many
    cases share a geometry, a solve's outcomes, and a stage as any other text says
    it; the label of each fact a part's shows — a study's, a definition's, the project's. The domain
    that builds a card reads them, below the page's declaration; both surfaces print them as given."""

    environment: str = Field(description="the label of the environment it runs in")
    converged: str = Field(description="the label of whether its newest run's solver converged, for a solve")
    read: str = Field(description="the label of the run its newest run read of each stage it takes from")
    sets: str = Field(description="the label of a loop's count, for a solve running its case's loop")
    loop: str = Field(description="the label of a case's loop on its solve: the loop's axes and how many sets it "
                                  "runs", json_schema_extra={"doc": "workflow.md § 3"})
    looped: templated("axes", "sets") = Field(description="the loop's words: its `{axes}` and how many `{sets}` it "
                                                          "runs", json_schema_extra={"doc": "workflow.md § 3"})
    shared: str = Field(description="the label of how many cases' meshes take from a geometry, where two or more do",
                        json_schema_extra={"doc": "workflow.md § 3"})
    outcomes: str = Field(description="the label of what a solve's lines became, from its record",
                          json_schema_extra={"doc": "translation.md § 5"})
    of_job: templated("stage", "job") = Field(description="a case's stage as any text but its card says it: its "
                                                          "label, `{stage}`, and its job's, `{job}`",
                                              json_schema_extra={"doc": "web.md § 7.6"})
    makes: str = Field(description="the label of how many cases `study prep` makes now of a study, or why it cannot")
    value: str = Field(description="the label of a definition's value")
    description: str = Field(description="the label of the project's description, its banner's")


class Stages(Model):
    """`stages.toml`: the file a stage's folder keeps what it is made from in; the phases;
    each stage kind by its name — the name its folders are formed by (projects.md § 2); and the
    words its stages are said in. Its validation context may hold
    `artifacts` (the artifact types' names), `programs` (femkit's programs a stage runs, by their
    paths), `documents` (the kinds of document a stage may be handed), `types` (each type of shipped
    definition with its model), `parts` (each part kind of the project layout with its script, none
    for one holding none, as the layout's one reader gives it) and `operations` (each registered
    operation's request model by its name, as `schema check` gives them): given, what each kind names
    is one of them, each kind's tool found among a type's declarations whose model declares what a
    tool says."""

    stage_record: str = Field(pattern=whole(FILE.pattern), description="the file where a stage's folder keeps "
                              "its record, whose SHA-256 with the record's shape is the stage's ID",
                              json_schema_extra={"doc": "workflow.md § 4"})
    status: ArtifactType = Field(description="the file type of the run-status record a solve's check writes, one "
                                             "shape for every engine",
                                 json_schema_extra={"doc": "models.md § 9.1"})
    placeholders: list[Annotated[str, Field(pattern=whole(ROLE))]] = Field(
        description="what a stage's commands may name by a placeholder beside its kind's documents, its roles and "
                    "the programs its tool gives: `python`, the environment's own python; each record of its "
                    "run, by its name in the run's catalogue of files; and `part_script`, the script of the part it "
                    "brings, by the name the project layout fixes for it",
        json_schema_extra={"doc": "workflow.md § 2.1"})
    phases: dict[Annotated[str, Field(pattern=whole(ROLE))], Phase] = Field(
        description="the phases of the flowchart, in their order", json_schema_extra={"doc": "workflow.md § 2.1"})
    kinds: dict[Annotated[str, Field(pattern=whole(ROLE))], StageKind] = Field(
        description="each stage kind by its name, the name its folders are formed by",
        json_schema_extra={"doc": "workflow.md § 2.1"})
    shown: CardWords = Field(description="what a stage's card says of it, in its words", json_schema_extra={
        "doc": "workflow.md § 3"})

    @model_validator(mode="after")
    def _whole(self, info: ValidationInfo) -> "Stages":
        context = info.context or {}
        problems: list[tuple[tuple, Sentence]] = []
        routed = self.routed()
        if PYTHON not in self.placeholders:
            problems.append((("placeholders",), say("{python}, the environment's own python every program runs on, is "
                                                    "not among them", python=PYTHON)))
        problems += [(("placeholders",), say("{name} is named twice", name=p)) for p in sorted(set(self.placeholders))
                     if self.placeholders.count(p) > 1]
        routes = context.get("routes")                # the parts of an engine's route, each a phase left to it
        problems += [(("phases", name), say("{name} is left to the engine's route, which has no part of that name (its "
                                            "parts are: {parts})", name=name, parts=sorted(routes)))
                     for name, phase in self.phases.items()
                     if routes is not None and phase.route and name not in routes]
        problems += [(("phases",), say("an engine's route holds {name}, which no phase leaves to it", name=name))
                     for name in sorted(routes or ()) if not (name in self.phases and self.phases[name].route)]
        for name, phase in self.phases.items():
            problems += [(("phases", name, "kinds"), say("{kind} is no kind `stages.toml` declares", kind=k))
                         for k in phase.kinds or () if k not in self.kinds]
        for name, kind in self.kinds.items():
            problems += [(("kinds", name, *at), why)
                         for at, why in _kind_problems(name, kind, self, name in routed, context)]
        given: set[str] = set()                  # each kind taking only from kinds before it (workflow.md § 7)
        for name, kind in self.kinds.items():
            problems += [(("kinds", name, "inputs", r), say("{type} is given by no kind declared before it: a case's "
                                                            "stages run in the kinds' order", type=i.type))
                         for r, i in kind.stated_inputs().items()
                         if i.type is not None and i.takes_from is None and i.type not in given]
            given |= {*kind.stated_outputs().values(), *kind.asked.values()}
        refuse("Stages", problems + self.references(context))
        return self

    def references(self, context: Mapping[str, Any]) -> list[tuple[tuple, Sentence]]:
        """What it names of other files, against what ``context`` gives — each check left out where
        it gives none (definitions.md §§ 2.2, 2.3): the `artifacts`' types and femkit's `programs` a
        stage runs, as the catalogue loaded them; the project layout's `parts`, each with its script,
        and the registered `operations`, each with its request model, as `schema check` gives
        them."""
        problems: list[tuple[tuple, Sentence]] = []
        artifacts = context.get("artifacts")
        if artifacts is not None and self.status not in artifacts:
            problems.append((("status",), _no_type(self.status)))
        for name, kind in self.kinds.items():
            problems += [(("kinds", name, *at), why) for at, why in _kind_references(kind, self, context)]
        return problems

    def routed(self) -> set[str]:
        """The kinds no phase realises for every engine: those the engine's route composes."""
        every = {k for p in self.phases.values() for k in p.kinds or ()}
        return set(self.kinds) - every

    def ordered(self) -> list[str]:
        """The kinds in the order a study's stages come in — each phase's own, the route's in the
        order `stages.toml` declares them — so a stage comes after every stage it takes from."""
        return list(self.kinds)


def _no_type(name: str) -> Sentence:
    """An artifact type `artifacts.toml` does not declare."""
    return say("{type} is no artifact type `artifacts.toml` declares", type=name)


def _source_on(source: str, on: str) -> Sentence:
    """A source on a kind it cannot be on: `{source}` and what the kind lacks."""
    return say("a {source} source on a kind {on}", source=source, on=say(on))


def tool_types(types: Mapping[str, Any]) -> list[str]:
    """The types of shipped definition whose declarations are tools, of ``types`` — each with its model,
    as the catalogue's list holds them: those whose model declares the four things a tool's
    declaration says (`TOOL_FIELDS`; definitions.md § 1)."""
    return sorted(name for name, model in types.items()
                  if model is not None and hasattr(model, "model_fields") and set(TOOL_FIELDS.values()) <= set(model.model_fields))


def _kind_problems(name: str, kind: StageKind, whole_: Stages, routed: bool,
                   context: dict) -> list[tuple[tuple, Sentence]]:
    """What is wrong with one stage kind, each at its key (workflow.md § 2.1; definitions.md § 2.2)."""
    problems: list[tuple[tuple, Sentence]] = []
    types = context.get("types")
    if kind.tool not in (None, ENGINE) and types is not None and kind.tool not in tool_types(types):
        problems.append((("tool",), say("{tool} is neither {engine} nor a type of shipped definition whose declarations "
                                        "are tools (they are: {types})", tool=kind.tool, engine=ENGINE,
                                        types=tool_types(types))))
    for slot in SLOTS:
        value = getattr(kind, slot)
        if value is None and kind.tool is None:
            problems.append(((slot,), say("a kind that is its own tool states its {slot}: a tool's declaration says what "
                                          "it reads, what it writes, its program and its check", slot=slot)))
        elif value is None and slot == "check":
            problems.append(((slot,), say("every kind's check is a program, stated or sourced")))
        elif value is None:
            problems.append(((slot,), say("a slot is stated or names its source: this one is neither")))
    sources = {slot: kind.sourced(slot) for slot in SLOTS}
    sources |= {f"inputs.{r}": i.source for r, i in kind.stated_inputs().items() if i.source is not None}
    for at, source in sources.items():
        key = tuple(at.split("."))
        if source == "tool" and kind.tool is None:
            problems.append((key, _source_on("tool", "that is its own tool")))
        if source == "tool" and kind.tool == ENGINE:
            problems.append((key, say("the engine declares none of what it reads, writes or runs: its slots come from "
                                      "its route, its form or the solve")))
        if source == "route" and not routed:
            problems.append((key, _source_on("route", "no phase leaves to the engine's route")))
        if source == "form" and kind.tool != ENGINE:
            problems.append((key, _source_on("form", "whose tool is not the engine")))
        if source == "brings" and kind.brings is None:
            problems.append((key, _source_on("brings", "that brings no part")))
    roles = kind.stated_inputs()
    problems += [(("inputs", r, "takes_from"), say("{role} is no input role of the kind", role=i.takes_from))
                 for r, i in roles.items() if i.takes_from is not None and i.takes_from not in roles]
    handed_documents = context.get("documents")
    problems += [(("documents", d), say("{file} is no file's name in a run: letters, digits, {marks}, in no folder and "
                                        "not hidden", file=f, marks=_marks()))
                 for d, f in kind.documents.items() if not FILE.fullmatch(f)]
    if handed_documents is not None and set(kind.documents) - handed_documents:
        problems.append((("documents",), say("{named}: no document a stage is handed (they are: {documents})",
                                             named=sorted(set(kind.documents) - handed_documents),
                                             documents=sorted(handed_documents))))
    for field in ("program", "check", "before"):
        template = getattr(kind, field)
        if isinstance(template, list) and (why := arguments_problem(template)) is not None:
            problems.append(((field,), why))
        if kind.brings is None and _names_part_script(template):
            problems.append(((field,), say("{name} names the script of the part it brings: it brings none",
                                           name="{%s}" % PART_SCRIPT)))
    problems += _placeholder_problems(kind, gives(kind), whole_.placeholders)
    return problems


def _names_part_script(template: list[str] | Sourced | None) -> bool:
    """Whether an argument list a kind states names `{part_script}`, the script of the part it
    brings."""
    return isinstance(template, list) and any(p.name == PART_SCRIPT for a in template for p in parsed(a))


def gives(kind: StageKind) -> set[str]:
    """The programs a stage of ``kind``'s tool gives its commands, by the placeholder that names each:
    the engine's (`GIVES`), where its tool is the engine; none otherwise (workflow.md § 2.1)."""
    return set(GIVES) if kind.tool == ENGINE else set()


def _kind_references(kind: StageKind, whole_: "Stages", context: Mapping[str, Any]) -> list[tuple[tuple, Sentence]]:
    """What one stage kind names of other files, against what ``context`` gives, each at its key
    (definitions.md §§ 2.2, 2.3): the part it brings, among the layout's `parts`; `{part_script}`
    named only where that part holds a script, as the layout's one reader gives each part kind's;
    each artifact type it names; and each program it runs, femkit's or one the engine gives."""
    problems: list[tuple[tuple, Sentence]] = []
    roles = kind.stated_inputs()
    artifacts = context.get("artifacts")
    programs, parts = context.get("programs"), context.get("parts")
    if parts is not None and kind.brings is not None and kind.brings not in parts:
        problems.append((("brings",), say("{part} is no part kind of the project layout (they are: {parts})",
                                          part=kind.brings, parts=sorted(parts))))
    elif parts is not None and kind.brings is not None and parts[kind.brings] is None:
        problems += [((field,), say("{name} names the script of the part it brings, and a {part} holds none",
                                    name="{%s}" % PART_SCRIPT, part=kind.brings))
                     for field in ("program", "check", "before") if _names_part_script(getattr(kind, field))]
    typed = [(("inputs", r, "type"), i.type) for r, i in roles.items() if i.type is not None]
    typed += [(("outputs", r), t) for r, t in kind.stated_outputs().items()]
    typed += [(("asked", r), t) for r, t in kind.asked.items()]
    problems += [(at, _no_type(t)) for at, t in typed if artifacts is not None and t not in artifacts]
    given = gives(kind)
    for field in ("program", "check", "before"):
        template = getattr(kind, field)
        if not isinstance(template, list) or programs is None or arguments_problem(template) is not None:
            continue
        runs = ran(template)
        if not (is_placeholder(runs) and runs[1:-1] in given) and runs not in programs:
            problems.append(((field,), say("{program} is none of femkit's programs in `programs.toml`", program=runs)))
    return problems


def _placeholder_problems(kind: StageKind, gives: set[str], fixed: list[str]) -> list[tuple[tuple, Sentence]]:
    """Each name two sources of placeholders give — a role named like a document or a name of the
    closed list ``fixed`` (`stages.toml`'s `placeholders`), a document named like one of those, a
    program its tool gives named like any of them — so one placeholder would name two; and, in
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
    problems += [(("tool",), say("{name}, a program its tool gives, would name a document, a role or a placeholder of "
                                 "{placeholders} as well", name="{%s}" % g, placeholders="placeholders"))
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
#: python (workflow.md § 2.1; jobs.md § 4, block 8) — after `{zip}` too, for one of femkit's (jobs.md
#: § 1.1).
RUNS = 1


def runs_at(template: list[str]) -> int:
    """Where ``template`` names the program it runs: after `{python}`, and after `{zip}`, femkit's
    zip, for one of femkit's programs (jobs.md § 1.1)."""
    return RUNS + 1 if len(template) > RUNS + 1 and template[RUNS] == "{%s}" % ZIP else RUNS


def ran(template: list[str]) -> str:
    """The program a stage's program or check runs: what its argument list names after `{python}` —
    and after `{zip}` for one of femkit's — a path in `programs.toml`, or a placeholder its tool
    gives."""
    return template[runs_at(template)]


def is_placeholder(word: str) -> bool:
    return word.startswith("{") and word.endswith("}")


def file_of(path: str) -> str:
    """A program's file's name in a folder: its path's last step (workflow.md § 2.1)."""
    return PurePosixPath(path).name


def reserved(fixed: Iterable[str], handed_documents: Iterable[str]) -> set[str]:
    """The names no role may take, since its placeholder names another file: those of the closed
    list ``fixed`` — `stages.toml`'s `placeholders`, `{python}` and the records a run writes — and
    the documents a stage is handed (workflow.md § 2.1)."""
    return {*fixed, *handed_documents}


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
    for argument in template[runs_at(template) + 1:] if run else template:
        for p in parsed(argument):
            if p.argument is not None or p.span != (0, len(argument)):
                return say("{argument}: a placeholder is a whole argument, with no argument of its own",
                           argument=argument)
            if not re.fullmatch(ROLE, p.name):
                return say("{argument}: {name} is no role", argument=argument, name="{%s}" % p.name)
    return None
