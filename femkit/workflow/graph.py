"""A study's workflow graph (workflow.md § 3): derived for one engine, with no machine, from the
opened project, the cases the study makes now — written by `study prep` or not, so a change shows at
once — the declared stage kinds, the engine's route, its meshers, converters and parser; never
stored. It is the design layer's view (workflow.md § 1), drawn only for an engine. Deriving it
gives one of two answers: the stages, or why they cannot form — a `Refusal`, the one reason every
reader says (`formed`). No machine enters here: the run layer lays a machine's run facts over the
stages (`femkit/jobs/flow.py`; framework.md § 7.1).

For each case, `stages.toml`'s phases in their order (workflow.md § 2): each realised by
the kinds it names for every engine, or by the stages the engine's route composes for it — its route
to the case's mesh, from the geometry or from the mesh the component's script writes, and the kind
its solve names (`engines.composed`). Each kind's stages are as many as its `per` makes (`case`;
`engine`; `reader`, one for each part of the kind it brings whose reading relation, as the layout
declares it, names the study). A kind's tool is found as the kind states (`Context_.tool`): the engine
the request names, its declaration its `engine.toml`, from the engine the catalogue's `engines` gives
by its name; one the stage of the engine's route names, among the declarations of the type the kind
names; or none, the kind its own tool. Each slot is filled from its declared source, each by one
generic function, never a kind's, tool's or engine's name — `_inputs`, `_outputs`, `_program`,
`_check`: stated by the kind; `tool`, the tool's declaration, by the field it declares the slot in
(`TOOL_FIELDS`); `route`, the stage before it, the last stage of the engine's route, by the
role's name, where that stage writes a file of the role or its tool `gives` one, a file it read
(`_gives_from`), taken from the run it took that file from, and not taken otherwise; `form`, its
engine's — the files its engine's map declares a solve of its formulation writes, and the
run-status record its check writes, never its parser's write, which prep alone runs
(workflow.md § 4); `solve`, the files the solve it takes from gives; `brings`, the standard forms
the part it brings declares it takes (`forms`). An input that `takes_from` another takes from the
runs that input's stage took from, back to the stage that writes its type.

Each stage's record is the one rule's (`identity.made`; ADR 0036, as ADR 0037 decision 1 amends
it): its kind, what it takes from, its documents — built by identity's builders (`identity.built`),
the very documents folder writing hands it, a solve's writer input among them — its tool
(`identity.tool`), what it brings, and its engine — never its case's ID (workflow.md § 4); never
where it runs, nor femkit's code. Where its tool runs and its folder are run facts: no stage holds
them, and nothing here reads the run layer's table of where each tool runs; the run layer places
each stage on a machine, the environment and the folder its own (`jobs.writing.Placed`;
framework.md § 7.1).

Each stage is a node of the vocabulary's one graph document (web.md § 7.6), of the family `stage` —
its address, kind, called by its kind and, where its job holds several of its kind, what tells it
apart (`_called`), typed ports that say no word, `record`, the parts and stages its record names and
its study — a solve's physics and component among them, the parts its writer input is read from —
each by what a person calls it, for a kind keyed by the engine, the engine,
and its design facts: each axis value on the first stage whose documents it changes, the loop on the
solve, how many cases share a geometry, and a solve's outcomes (`graph`). A wire
joins each output to the input it feeds. Where each stage lies is one rule (`boxed`): the study's
geometries in its one shared box, `geometry`, every other stage in its case's box, named by the
case's axis values; the boxes are the study's jobs (jobs.md § 1.2). Its run part — state, word,
actions and its run's facts — is the run layer's to lay over it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Mapping

from femkit.core.errors import Refusal
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import field_extras
from femkit.core.sentence import count, say, spoken
from femkit.core.view import CASE, IN, OUT, SHARED, STAGE, Box, Fact, Graph, GraphNode, GraphPort, Named, Wire
from femkit.definitions import catalogue
from femkit.definitions.engines import Engine, Loop, Route, composed, mesh_route, stages_kept
from femkit.definitions.stages import ENGINE, PYTHON, TOOL_FIELDS, ZIP, Phase, StageKind, Stages, is_placeholder
from femkit.programs.engines import form, parsing
from femkit.programs import documents
from femkit.models import axes, cases, inputs, scripts
from femkit.models.study import PhysicsStep, Study, cites, mesh_given, solvers
from femkit.models.parts import called
from femkit.projects import state
from femkit.projects.addresses import Address, Stage
from femkit.projects.checking import Checking
from femkit.projects.door import Opened, ProjectPart, case_file, finding
from femkit.workflow import identity

NO_INPUT = "no-input"   # the study's mesh the engine has no route to (workflow.md § 2.2)
#: The study's shared box's name, its geometries', shared by every case and every engine: its job's
#: name too, the geometry job (web.md § 7.6; jobs.md § 1.2).
GEOMETRY = "geometry"


# ------------------------------------------------------------------ the stages

@dataclass
class Input:
    """One input of a stage: its artifact type, the stage and output role that feed it, whether
    its program reads it by a fixed name, and the stages whose runs lead to the run it takes from."""

    type: str
    source: "Made"
    role: str
    placed: bool = False
    takes_from: list["Made"] = field(default_factory=list)

    @property
    def first(self) -> "Made":
        """The stage it is first taken from (jobs.md § 2): the one rule, `documents.first_taken`."""
        return documents.first_taken(self.source, self.takes_from)


@dataclass
class Made:
    """One stage, as the graph derives it: its kind and its slots filled; its record and its ID; the
    outputs it gives and the inputs it takes; what the person brings to it; its case, and every
    definition's value at its point; the parts and stages its record names; its engine, and its tool.
    It holds no run fact: where its tool runs and its folder are the run layer's (framework.md
    § 7.1)."""

    kind: str
    declared: StageKind
    program: list[str] | None
    check: list[str]
    before: list[str] | None
    record: identity.Record
    id: str
    address: str
    gives: dict[str, str]                                     # each output it gives, by role: its type
    asked: dict[str, bool]                                    # each output it gives only when asked: given?
    gives_from: dict[str, str] = field(default_factory=dict)  # each role its tool `gives`, a file it read, by
                                                              # the role it reads it by (workflow.md § 2.3)
    takes: dict[str, Input] = field(default_factory=dict)     # each input, by role
    brings: dict[str, bytes] = field(default_factory=dict)    # what the person brings, copied in by its name
    documents: dict[str, Any] = field(default_factory=dict)   # each document it is handed, by its kind
    case: cases.Case | None = None
    case_id: str | None = None
    values: dict[str, Any] = field(default_factory=dict)       # every definition's value at its case's point
    parts: list[str] = field(default_factory=list)              # the parts and stages its record names
    engine: str | None = None
    tool: str | None = None
    writer_input: list | None = None                           # for a kind whose tool is the engine: its writer
                                                               # input, at each set of its case's loop, in order
    matched: list | None = None                                # and each set matched against its engine's map: each
                                                               # line with its row and its outcome (models.md § 6.2)
    part: ProjectPart | None = None                                   # the part it brings
    study: ProjectPart | None = None
    declaration: Any = None                                    # its tool's declaration, where the kind is not its own
    programs: dict[str, str] = field(default_factory=dict)     # each program its tool gives, by its placeholder:
                                                               # its folder holds each (workflow.md § 2.1)
    cut: list[str] | None = None                               # for the route's solve, the cut its route names
    sets: list[str] | None = None                              # the sets of its case's loop, by name, for the solve
                                                               # that runs them and each stage reading it; none
                                                               # where the case has no loop (jobs.md § 5.6)
    loop: Loop | None = None                                   # for a solve of them, how its engine's route runs
                                                               # them: `femkit` or `engine` (definitions.md § 4)
    made_case: cases.MadeCase | None = None                    # its case, as the study makes it, its sets with it

    @property
    def takes_from(self) -> dict[str, tuple[str, "Made", str]]:
        """Each input by role: its type, the stage that feeds it and that stage's output role."""
        return {r: (i.type, i.source, i.role) for r, i in self.takes.items()}

    @property
    def own_loop(self) -> bool:
        """Whether its engine runs its case's loop itself, every set in one engine run (jobs.md § 5.6)."""
        return self.loop == documents.OWN_LOOP

    @property
    def each_input(self) -> list[str | None]:
        """The set each of its inputs is written for, in order (jobs.md § 5.6; models.md § 9.1): each set
        of a run of sets; one input, of no set, where its case has no loop or its engine runs it."""
        return list(self.sets) if self.sets and not self.own_loop else [None]


@dataclass
class Derived:
    """A study's stages for one engine: each by its address, in the order its cases need them — a
    stage before every stage that takes from it; each case's stages; the study's findings; the
    engines that can solve it; the cases they are made for; and, once its run facts are laid over
    them, the machine (`on`)."""

    opened: Opened
    study: ProjectPart
    engine: str
    stages: dict[str, Made]
    cases: list[tuple[str, list[str]]]
    issues: list[Issue]
    engines: list[str] | None = None
    made: list[cases.MadeCase] = field(default_factory=list)


@dataclass(frozen=True)
class Tool:
    """A stage's tool (workflow.md § 2.1): its name, and its declaration."""

    name: str
    declaration: Any


@dataclass
class Context_:
    """What deriving a study's stages reads beside the project: the stage declarations; the engine,
    as its one loader returns it, with its route; the artifact types; the programs; and each type of
    shipped definition a kind's tools lie in, by its name (definitions.md § 2.2)."""

    stages: Stages
    engine: str
    definition: Engine
    artifacts: Mapping[str, Any]
    programs: Mapping[str, Any]
    declared: Callable[[str], Mapping[str, Any]]

    @property
    def route(self) -> Route:
        """The engine's route (definitions.md § 4)."""
        return self.definition.route

    def tool(self, kind: StageKind, named: str | None) -> Tool | None:
        """A stage of ``kind``'s tool, found as the kind states it (workflow.md § 2.1): the engine the
        request names, its declaration its `engine.toml`; the one the stage of the engine's route
        names, ``named``, among the declarations of the type the kind names; none, where the kind is its
        own tool."""
        if kind.tool is None:
            return None
        if kind.tool == ENGINE:
            return Tool(name=self.engine, declaration=self.definition.declared)
        return Tool(name=named, declaration=self.declared(kind.tool)[named])


def _from_tool(tool: Tool, slot: str) -> Any:
    """A slot its kind names its tool as the source of: the field of the tool's declaration it is
    declared in (`TOOL_FIELDS`, workflow.md § 2.1)."""
    return getattr(tool.declaration, TOOL_FIELDS[slot])


def _gives(kind: StageKind, tool: Tool | None) -> dict[str, str]:
    """Each program the engine gives a stage's argument lists, by the placeholder naming it —
    `{parser}`, and `{solve}`, the solve entry of an engine whose input is a program — with its path,
    as its declaration names it; none for a kind whose tool is not the engine (workflow.md § 2.1)."""
    return tool.declaration.parser.gives() if tool is not None and kind.tool == ENGINE else {}


def _given(template: list[str] | None, programs: Mapping[str, str]) -> list[str] | None:
    """A template each of whose arguments that is a placeholder its tool gives a program for —
    `{parser}` — stands as that program's path, wherever it stands."""
    if template is None:
        return template
    return [programs[a[1:-1]] if is_placeholder(a) and a[1:-1] in programs else a for a in template]


def _program(kind: StageKind, tool: Tool | None) -> list[str] | None:
    """A stage's program, by its slot's source: the kind's own — its program given by its tool where
    it names one by a placeholder; its tool's program and arguments; none where it is its engine's
    form's command, which prep's write gives (models.md § 9.1), and which names the programs its
    tool gives by their placeholders (`Made.programs`)."""
    source = kind.sourced("program")
    if source == "tool":
        return ["{" + PYTHON + "}", "{" + ZIP + "}", _from_tool(tool, "program"), *tool.declaration.arguments]
    return None if source == "form" else _given(kind.program, _gives(kind, tool))


def _gives_from(kind: StageKind, tool: Tool | None) -> dict[str, str]:
    """Each role a stage's tool `gives`, a file it read, by the role it reads that file by, where its
    outputs are its tool's — a converter that writes no mesh of its own gives the one it read
    (workflow.md § 2.3); none otherwise."""
    return tool.declaration.gives_from() if kind.sourced("outputs") == "tool" else {}


def _check(kind: StageKind, tool: Tool | None) -> list[str]:
    """A stage's check, by its slot's source: the kind's own, its program given by its tool where it
    names one by a placeholder; or its tool's (workflow.md § 2.3)."""
    if kind.sourced("check") == "tool":
        return list(_from_tool(tool, "check"))
    return _given(kind.check, _gives(kind, tool))


def _stages(k: Context_, name: str, phase: Phase, given: bool) -> list[tuple[str, str | None]]:
    """The stages that realise the phase ``name``, each a kind with the name of the tool the route's
    stage names: its own kinds for every engine; or those the engine's route composes for it
    (`engines.composed`; definitions.md § 4)."""
    return composed(k.route, name, given) if phase.route else [(kind, None) for kind in phase.kinds]


def _read_after(k: Context_, given: bool) -> set[str]:
    """The artifact types the stages of the engine's route read through their tool: what a stage
    before them gives only when asked is asked where one of them does."""
    out: set[str] = set()
    for name, phase in k.stages.phases.items():
        for kind_name, named in _stages(k, name, phase, given) if phase.route else ():
            kind = k.stages.kinds[kind_name]
            if kind.sourced("inputs") == "tool" or any(i.source == "tool" for i in kind.stated_inputs().values()):
                out |= set(_from_tool(k.tool(kind, named), "inputs").values())
    return out


def _brought(c: Checking, study: ProjectPart, kind: StageKind, readers: list[ProjectPart]) -> list[ProjectPart | None]:
    """The part each stage of ``kind`` brings (workflow.md § 2.1): one for each part whose reading
    relation names the study, for a kind `per` reader; else the part of the kind it brings the
    study cites, by the study's field that refers to that kind; none for a kind that brings none."""
    if "reader" in kind.per:
        return readers
    if kind.brings is None:
        return [None]
    citing = next(n for n, f in Study.model_fields.items() if field_extras(f).get("ref") == kind.brings)
    return [cites(c.opened, citing, getattr(study.data, citing))]


def _inputs(k: Context_, kind: StageKind, tool: Tool | None, chain: list["Made"],
            part: ProjectPart | None) -> dict[str, Input]:
    """Each input of a stage, by role, from its source (workflow.md § 2.1): its tool's — each
    artifact its declaration reads, from the latest stage before it that gives its type; or the
    kind's roles, each from its own source — `tool`, each artifact its tool's declaration reads, by
    the name it gives it, as above; `route`, the stage before it, the last stage of the route or the
    geometry, by the role's name, where that stage writes a file of the role, or gives one it read,
    taken as it took it, from the run its own run took it from (jobs.md § 2), and no input otherwise;
    `solve`, each file the solve it takes from gives;
    `brings`, each standard form the part it brings declares it takes (`forms`), where a stage
    before it gives it — or by its type, from the latest stage before it that gives it, taking from
    the run of the stage another of its inputs comes from where the role says so (`takes_from`)."""
    def find(type_: str) -> tuple[Made, str] | None:
        for s in reversed(chain):
            for role, ty in s.gives.items():
                if ty == type_:
                    return s, role
        return None

    def read_by_tool() -> dict[str, Input]:
        out = {}
        for role, ty in _from_tool(tool, "inputs").items():
            source, out_role = find(ty)
            out[role] = Input(type=ty, source=source, role=out_role)
        return out

    if kind.sourced("inputs") == "tool":
        return read_by_tool()
    out, fed = {}, {}
    for role, inp in sorted(kind.stated_inputs().items(), key=lambda held: held[1].takes_from is not None):
        if inp.source == "tool":
            read = read_by_tool()
            out |= read
            feeding = {i.source.address for i in read.values()}
            if len(feeding) == 1:               # one stage gives every file it reads: what the others take from
                fed[role] = next(iter(read.values())).source
        elif inp.source == "route":
            last = chain[-1]
            if role in last.gives_from:   # a file it read, which it gives: taken from the run it took it from
                taken = last.takes[last.gives_from[role]]
                out[role] = Input(type=taken.type, source=taken.source, role=taken.role, placed=inp.placed,
                                  takes_from=[last, *taken.takes_from])
            elif role in last.gives:
                out[role] = Input(type=last.gives[role], source=last, role=role, placed=inp.placed)
            else:                         # neither written nor given there: not taken
                continue
            fed[role] = last
        elif inp.source == "solve":
            solve = next(s for s in reversed(chain) if s.declared.sourced("outputs") == "form")
            via = _leading(fed[inp.takes_from], solve) if inp.takes_from in fed else []
            out |= {f"{role}.{out_role}": Input(type=ty, source=solve, role=out_role, takes_from=via)
                    for out_role, ty in solve.gives.items()}
            fed[role] = via[0] if via else solve
        elif inp.source == "brings":
            feeding = set()
            for form_ in part.data.forms if part is not None else ():
                found = find(form_)
                if found is not None:
                    out[f"{role}.{form_}"] = Input(type=form_, source=found[0], role=found[1])
                    feeding.add(found[0].address)
            if len(feeding) == 1:               # one stage gives every form it takes: what the others take from
                fed[role] = next(i.source for r, i in out.items() if r.startswith(f"{role}."))
        elif (found := find(inp.type)) is not None:
            via = _leading(fed[inp.takes_from], found[0]) if inp.takes_from in fed else []
            out[role] = Input(type=inp.type, source=found[0], role=found[1], takes_from=via)
    return out


def _outputs(k: Context_, kind: StageKind, tool: Tool | None, writer_input: Any,
             part: ProjectPart | None, read_after: set[str]) -> tuple[dict[str, str], dict[str, bool]]:
    """Each output a stage gives, by role, and each it gives only when asked with whether it is
    (workflow.md § 2.1): its tool's, what its declaration writes; its form's — each artifact
    type its engine's definition declares a solve of its formulation writes, as it is handed them,
    and the run-status record its check writes (`stages.toml`'s `status`, models.md § 9.1), no
    input written; or the kind's own, and each it gives when asked that the part it brings declares
    under `[outputs]` by its role, or that a stage after it reads."""
    source = kind.sourced("outputs")
    if source == "tool":
        return dict(_from_tool(tool, "outputs")), {}
    if source == "form":
        return {parsing.role_of(t): t for t in (*writer_input.writes, k.stages.status)}, {}
    declared = getattr(part.data, "outputs", None) if part is not None else None
    fields_ = type(declared).model_fields if declared is not None else {}
    asks = {role: getattr(declared, role) is not None if role in fields_ else ty in read_after
            for role, ty in kind.asked.items()}
    return {**kind.stated_outputs(), **{r: ty for r, ty in kind.asked.items() if asks[r]}}, asks


def derive(ctx: Context, opened: Opened, c: Checking, study: ProjectPart, made_now: list[cases.MadeCase],
           engine: str, found: list[Issue]) -> Derived:
    """The stages the cases ``study`` makes now need — written by `study prep` or not — for the
    engine ``engine`` alone, with no machine (workflow.md §§ 3, 4): for each case, `stages.toml`'s
    phases in order, each by the kinds that realise it for every engine or the stages the engine's
    route composes for it, each kind's stages as its `per` makes them, each slot from its
    declared source — no engine's input written, which prep alone writes (workflow.md § 4); refused,
    the one reason why they cannot form, where a part of them cannot be made. A part reading the
    study with an error among ``found``, every finding of the one check, brings no stage: its own
    are held back, a warning `part-errors` each (`_held_back`; workflow.md § 6)."""
    k = Context_(stages=catalogue.stages(ctx), engine=engine, definition=c.engines[engine],
                 artifacts=catalogue.artifacts(ctx), programs=catalogue.programs(ctx),
                 declared=lambda kind: catalogue.declared(ctx, kind))
    units = catalogue.units(ctx)
    component = cites(c.opened, "component", study.data.component)
    recipe = cites(c.opened, "mesh", study.data.mesh)
    given = mesh_given(component.data)
    physics = _physics(c, study)
    formulation = c.formulations[next(iter(physics.values())).data.formulation]
    origins = inputs.Origins(study=study, physics=physics, component=component)
    handing = identity.Handing(units=units, artifacts=k.artifacts, programs=k.programs,
                               status=k.stages.status,
                               formulation=formulation, opened=opened,
                               check=tuple(state.checking(ctx, opened.project.root, opened.layout, opened.project, opened)),
                               formulations=c.formulations, dimensions=c.dimensions, whole=c.whole)
    reading, read_after = readers(opened, study), _read_after(k, given)
    held = [r for r in reading if state.errors(opened, r, found)]
    reading = [r for r in reading if r not in held]
    origin = [*(str(p.address) for p in physics.values()), str(component.address)]   # what a solve's writer
    #   input is read from
    stages: dict[str, Made] = {}
    order: list[tuple[str, list[str]]] = []

    def stage(m: cases.MadeCase, chain: list[Made], kind_name: str, kind: StageKind, named: str | None,
              part: ProjectPart | None) -> Made:
        tool = k.tool(kind, named)
        takes = _inputs(k, kind, tool, chain, part)
        writer_input = matched = None
        if kind.sourced("outputs") == "form":     # its tool the engine: each set of its case's loop matched against
            role, mesh = next((r, i) for r, i in takes.items() if i.placed)     # its map, and its writer input
            named = {r: (k.artifacts[takes[r].type].file, r) for r in (inputs.REPORT, inputs.SHAPES) if r in takes}
            matched = [inputs.matched(lines, k.definition, engine, units, k.artifacts,
                                       mesh=(k.artifacts[mesh.type].file, role), route=route,
                                       order=_order(component, study, one.case), report=named.get(inputs.REPORT),
                                       shapes=named.get(inputs.SHAPES))
                       for one in m.sets for lines, route in [stated_in(ctx, origins, one.case, k.definition, given)]]
            writer_input = [one.writer_input for one in matched]
        sets = [one.name for one in m.sets] if m.case.loop and (
            writer_input is not None or any(i.source.sets for i in takes.values())) else None
        gives, asked = _outputs(k, kind, tool, writer_input[0] if writer_input else None, part, read_after)
        brings = {**{h.name: h.data for h in opened.held_by(part.address).values()},
                  **scripts.carried(opened, scripts.zips(opened, part))} \
            if part is not None and kind.brings is not None else {}   # its files, each zip module its script imports
        probe = Made(kind=kind_name, declared=kind,
                     program=_program(kind, tool), check=_check(kind, tool),
                     before=kind.before, record=None, id="", address="", gives=gives, asked=asked,
                     gives_from=_gives_from(kind, tool), takes=takes, brings=brings, case=m.case, case_id=m.id,
                     values=m.definitions,
                     engine=engine if "engine" in kind.per else None,
                     tool=tool.name if tool is not None else None, writer_input=writer_input, matched=matched, part=part,
                     study=study, declaration=tool.declaration if tool is not None else None,
                     programs=_gives(kind, tool), cut=k.route.solve.cut if kind_name == k.route.solve.kind else None,
                     sets=sets, loop=k.route.solve.loop if sets and writer_input is not None else None, made_case=m)
        probe.documents = identity.built(probe, handing)
        # the parts and stages its record names: the mesh recipe where its documents hold the recipe
        probe.parts = list(dict.fromkeys([
            *(i.source.address for i in takes.values()), *([str(part.address)] if part is not None else []),
            *([str(recipe.address)] if documents.RECIPE in probe.documents else []),
            *(origin if writer_input is not None else []), str(study.address)]))
        took = {r: identity.Took(kind=i.source.kind, id=i.source.id) for r, i in takes.items()}
        record = identity.made(kind_name, took, stage_documents=probe.documents,
                               tool=identity.tool(tool.name, tool.declaration) if tool is not None else None,
                               brings=brings, engine=probe.engine)
        sid = identity.identity(record)
        address = str(Stage(study.address.name, kind_name, sid))
        if address not in stages:
            probe.record, probe.id, probe.address = record, sid, address
            stages[address] = probe
        return stages[address]

    for m in made_now:
        chain: list[Made] = []               # this case's stages so far, in order
        for name, phase in k.stages.phases.items():
            for kind_name, named in _stages(k, name, phase, given):
                kind = k.stages.kinds[kind_name]
                for part in _brought(c, study, kind, reading):
                    chain.append(stage(m, chain, kind_name, kind, named, part))
        order.append((m.id, list(dict.fromkeys(s.address for s in chain))))
    return Derived(opened=opened, study=study, engine=engine, stages=stages, cases=order,
                   issues=[_held_back(ctx, opened, r, study) for r in held], engines=solvers(c, study),
                   made=list(made_now))


#: The warning of a part that reads a study and has an error: its own stages of the study are held
#: back, every other stage made (workflow.md §§ 6, 7; models.md § 5.2).
PART_ERRORS = "part-errors"


def _held_back(ctx: Context, opened: Opened, part: ProjectPart, study: ProjectPart) -> Issue:
    """The warning `part-errors` of ``part``, which reads ``study`` and has an error: what holds its
    stages of the study back, its next step `project check` (workflow.md § 7)."""
    return finding(opened, part.address, code=PART_ERRORS, severity="warning",
                        sentence=say("{part} has errors, so its stages of {study} are held back until they are fixed",
                                     part=called(part.address), study=study.address.name),
                        next=state.checking(ctx, opened.project.root, opened.layout, opened.project, opened))


def writer_of(ctx: Context, opened: Opened, study: ProjectPart) -> Callable[[identity.Record, cases.Case], Any]:
    """What a solve's record would hold of its writer input for a case, at every set of its loop, as
    prep builds it (models.md § 9.1; workflow.md § 4): for its engine, by its name, from the case
    alone — the name its run reads its mesh by, and its mesh's report and the geometry's shapes where
    it was handed them, as the record holds them, the geometry order of the case's mesh (`_order`), and
    the groups its engine's mesh keeps, the route's — what `case show` and a save's impact find a case's
    solves by, never its ID (`identity.of_case`). None where it cannot be built from the study as it is
    now."""
    def ref(field: str) -> str:
        return field_extras(Study.model_fields[field])["ref"]

    data = study.data
    physics_ref = field_extras(PhysicsStep.model_fields["physics"])["ref"]
    component = opened.parts.get(str(Address(ref("component"), data.component))) if data else None
    physics = {s.physics: opened.parts.get(str(Address(physics_ref, s.physics))) for s in data.steps.values()} \
        if data is not None else {}
    units, artifacts, engines = catalogue.units(ctx), catalogue.artifacts(ctx), catalogue.engines(ctx)

    def writer(record: identity.Record, case: cases.Case) -> Any:
        if any(p is None or p.data is None for p in (study, component, *physics.values())) \
                or record.engine not in engines:
            return None
        written = record.documents.writer_input[0].model_dump(mode="json")
        mesh, report = inputs.own_of(written, inputs.MESH), inputs.own_of(written, inputs.REPORT)
        shapes = inputs.own_of(written, inputs.SHAPES)
        placed = next(r for r, i in catalogue.stages(ctx).kinds[record.kind].stated_inputs().items() if i.placed)
        definition = engines[record.engine]
        origins = inputs.Origins(study=study, component=component, physics=physics)
        try:
            held = [form.recorded(inputs.matched(lines, definition, record.engine, units, artifacts,
                                                  mesh=(mesh, placed), route=route, order=_order(component, study, one),
                                                  report=(report, inputs.REPORT) if report is not None else None,
                                                  shapes=(shapes, inputs.SHAPES) if shapes is not None else None
                                                  ).writer_input)
                    for n in range(max(1, len(case.loop))) for one in [cases.at_set(case, n)]
                    for lines, route in [stated_in(ctx, origins, one, definition, mesh_given(component.data))]]
        except (Refusal, KeyError, StopIteration):
            return None
        return identity.Documents(writer_input=held).model_dump(mode="json")[identity.WRITER_INPUT]

    return writer


def _order(component: ProjectPart, study: ProjectPart, case: cases.Case) -> tuple[int, Address]:
    """The geometry order of a case's mesh, with the address of the field that states it: the mesh the
    component's script writes, its contract's; else the study's recipe's, at the case (geometry.md
    § 3; mesh.md § 1) — femkit's own `order`, which a solve is handed (translation.md § 4)."""
    declared = component.data.outputs.mesh
    if declared is not None:
        return declared.order, Address(component.address.kind, component.address.name, ("outputs", "mesh", "order"))
    return cases.geometry_order(case), Address(field_extras(Study.model_fields["mesh"])["ref"], study.data.mesh,
                                               ("order",))


def stated_in(ctx: Context, origins: inputs.Origins, case: cases.Case, definition: Engine, given: bool
              ) -> tuple[inputs.Lines, list[tuple[str, str, list[str]]]]:
    """A case's lines, before any engine (`inputs.stated`), and the route its mesh takes in the engine
    of ``definition``, each stage with the levels it keeps in the case's frame (`route_of`) — what
    matching the case in an engine starts from, the one way `derive`, `writer_of` and `elsewhere`
    each start it (models.md § 6.2)."""
    lines = inputs.stated(case, origins, catalogue.formulations(ctx), catalogue.units(ctx), catalogue.keys(ctx))
    return lines, route_of(definition, given, lines.dimension, lambda kind: catalogue.declared(ctx, kind),
                           catalogue.stages(ctx))


def elsewhere(ctx: Context, c: Checking, derived: Derived, s: Made) -> list[str]:
    """The other engines that can solve the case of the solve ``s`` (jobs.md § 5.5, row 1): each of
    the study's `solvers` but its own engine whose map takes every line of the case, at each set of its
    loop — the match of the case in that engine holding nothing back (`inputs.takes_every_line`), the
    maps alone, no engine's `write` run."""
    study = derived.study
    component = cites(c.opened, "component", study.data.component)
    origins = inputs.Origins(study=study, component=component, physics=_physics(c, study))
    given = mesh_given(component.data)
    return [e for e in derived.engines or () if e != derived.engine and all(
        inputs.takes_every_line(lines, c.engines[e], e, route) for one in s.made_case.sets
        for lines, route in [stated_in(ctx, origins, one.case, c.engines[e], given)])]


def route_of(engine: Engine, given: bool, frame: int, declared: Callable[[str], Mapping[str, Any]],
             stages: Stages) -> list[tuple[str, str, list[str]]]:
    """Each stage of the route a case's mesh takes in the engine, its kind and its tool, with the
    levels of group it keeps in the case's frame (`engines.stages_kept`; translation.md § 5): those the
    match holds each line's group to, a line on a level one drops `unsupported`, its reason naming the
    stage (models.md § 9.1)."""
    return stages_kept(mesh_route(engine.route, given), stages, lambda t: declared(t) if t is not None else {}, frame)


def formed(ctx: Context, opened: Opened, c: Checking, study: ProjectPart, found: list[Issue], source: Any,
           engines: list[str]) -> tuple[list[Derived], Issue | None]:
    """A study's stages in each of ``engines``, in their order, as every reader but prep forms them
    (workflow.md § 3): the cases it makes now, made once, each computed definition as ``source`` keeps
    it, then its stages in each engine — and what the cases resting on a computed value not kept say;
    or why its stages cannot form, the one reason, a `Refusal` raised as the cases or the stages
    refuse it, which every reader says the same way: prep and `study flow` refuse with it, a job's
    next steps are its next steps, a save's impact says it and compares no stage."""
    made, waits = cases.makes(ctx, c, study, found, source)
    return [derive(ctx, opened, c, study, made, e, found) for e in engines], cases.waiting(c, study, waits)


def _leading(start: Made, target: Made) -> list[Made]:
    """The stages whose runs lead to the run an input takes from, where it takes from another's
    (jobs.md § 2): the stage that other input comes from, then each stage on the chain of what it
    took from back to — not including — ``target``."""
    path: list[Made] = []

    def walk(s: Made) -> bool:
        if s is target:
            return True
        for i in s.takes.values():
            if walk(i.source):
                path.insert(0, s)
                return True
        return False

    walk(start)
    return path


def _physics(c: Checking, study: ProjectPart) -> dict[str, ProjectPart]:
    """Each physics the study's steps name, by its name: one for each step, as your study names it."""
    return {s.physics: cites(c.opened, "physics", s.physics, PhysicsStep)
            for s in study.data.steps.values()}


def readers(opened: Opened, study: ProjectPart) -> list[ProjectPart]:
    """Each part whose reading relation, as the layout declares it, names the study (workflow.md
    § 2.1, `per = reader`), in the reading order: what brings the stages of a kind `per` reader, and
    what prep's basis holds the files of beside the parts the study uses (workflow.md § 7)."""
    out = []
    for kind_name, kind in opened.layout.kinds.items():
        if kind.reads is None:
            continue
        for part in opened.parts.values():
            if part.address.kind == kind_name and part.data is not None \
                    and study.address.name in getattr(part.data, kind.reads, ()):
                out.append(part)
    return out


# ------------------------------------------------------------------ the graph document

def boxed(derived: Derived) -> list[tuple[str | None, list[str]]]:
    """Where each stage lies, the one rule (workflow.md § 3): the study's geometries — the stages of
    the kind keyed by no engine (`per`), which name no engine — in the study's one shared box, given
    first, its case none; every other stage in the box of the first case that needs it, so no two
    boxes of one kind overlap. Each box with its stages, in the order its cases need them. The boxes
    are the study's jobs (jobs.md § 1.2): the shared box the geometry job, each case's box its job."""
    shared = [a for a, s in derived.stages.items() if s.engine is None]
    placed = set(shared)
    out: list[tuple[str | None, list[str]]] = [(None, shared)] if shared else []
    for case_id, members in derived.cases:
        mine = [m for m in members if m not in placed]
        placed |= set(mine)
        out.append((case_id, mine))
    return out


def box_label(c: Checking, derived: Derived, case_id: str | None) -> str:
    """What a person calls a box, its job's name in the run layer's words (web.md § 7.6): the study's
    geometries `geometry`; a case's box its axis values, as its label writes them, `size-0.05m`
    (`axes.label`), or, for a study whose cases no axis makes, the engine, as its one job is named
    (jobs.md § 1.2) — the same with a machine or without."""
    if case_id is None:
        return GEOMETRY
    made = next(m for m in derived.made if m.id == case_id)
    return axes.label(c, derived.study, made.point) or derived.engine


def _boxes(c: Checking, derived: Derived) -> list[Box]:
    """The graph's boxes, by the one rule of where a stage lies (`boxed`): each case a box, and the
    study's geometries in a box of kind `shared`, its address the case boxes' joined by `+`; each
    called by `box_label` (web.md § 7.6)."""
    study = derived.study.address.name
    address = {case_id: case_file(derived.opened, study, case_id) for case_id, _ in derived.cases}
    return [Box(address="+".join(address.values()) if case_id is None else address[case_id],
                label=box_label(c, derived, case_id), kind=SHARED if case_id is None else CASE, members=members)
            for case_id, members in boxed(derived)]


def _called(c: Checking, derived: Derived, boxes: list[Box]) -> dict[str, str]:
    """What a person calls each stage, by its address (web.md § 7.6): its kind; where its box holds
    several of its kind, with what its record tells it apart by, as its kind's `per` makes several —
    the part it brings, one for each part reading the study; the tool it runs, one for each
    translator; else the axis values that reach it, as a case's label writes them — `observe
    midpoint_potential`, `geometry side-1m`."""
    out = {a: s.kind for a, s in derived.stages.items()}
    for box in boxes:
        kinds = [derived.stages[a].kind for a in box.members]
        for a in box.members:
            s = derived.stages[a]
            if kinds.count(s.kind) < 2:
                continue
            if "reader" in s.declared.per and s.part is not None:
                apart = s.part.address.name
            elif "translator" in s.declared.per and s.tool is not None:
                apart = s.tool
            else:
                point = s.made_case.point if s.made_case is not None else {}
                apart = axes.label(c, derived.study, {k: v for k, v in point.items()
                                                      if axes.changes(c, derived.study, k) in s.documents})
            out[a] = f"{s.kind} {apart}" if apart else s.kind
    return out


def _facts(c: Checking, derived: Derived, shown: Any) -> dict[str, list[Fact]]:
    """Each stage's design facts, by its address (workflow.md § 3, "Where an axis enters"; web.md
    § 7.6): in each case's stages, in the order they take from each other, each of its axis values on
    the first stage whose documents hold the document that value changes (`axes.changes`), under the
    axis's short name; the loop's axes and how many sets it runs on the first stage whose
    documents hold the writer input, the solve, under the label ``shown`` gives it, said by the
    message renderer, the axes joined by its one joiner (core.md § 12); on each of the study's
    shared stages, its geometries, that two or more cases take from, how many, under ``shown``'s
    label — one a single case takes from says nothing of it; and on each solve, each line its engine
    lacks, read from its record and said by the one function `case show` says them by
    (`identity.outcomes_said`; translation.md § 5), under ``shown``'s label. Read from the
    documents, the records and the cases' chains alone, never from a kind's name; each fact once,
    where several cases share a stage."""
    study = derived.study
    keys = list(study.data.axes)
    names = axes.short_names(keys)
    enters = {key: axes.changes(c, study, key) for key in keys}
    made = {m.id: m for m in derived.made}
    out: dict[str, list[Fact]] = {}

    def first(members: list[str], document: str | None) -> str | None:
        """The first of ``members`` whose documents hold ``document``; none for no document."""
        return next((a for a in members if document in derived.stages[a].documents), None) if document else None

    for case_id, members in derived.cases:
        m = made.get(case_id)
        if m is None:
            continue
        for key, value in m.point.items():
            if (at := first(members, enters.get(key))) is not None:
                out.setdefault(at, []).append(Fact(label=names[key], value=axes.value_said(value)))
        looped = [names[k] for k in keys if k not in m.point]
        if looped and (at := first(members, identity.WRITER_INPUT)) is not None:
            sets = say(count(max(len(m.sets), 1), "set"))
            out.setdefault(at, []).append(Fact(label=shown.loop, value=str(say(shown.looped, axes=looped,
                                                                                         sets=sets))))
    shared = next((members for case_id, members in boxed(derived) if case_id is None), [])
    for a in shared:
        served = sum(a in members for _, members in derived.cases)
        if served > 1:
            out.setdefault(a, []).append(Fact(label=shown.shared, value=count(served, "case")))
    for a, s in derived.stages.items():
        if said := identity.outcomes_said(identity.outcomes(s.record)):
            out.setdefault(a, []).append(Fact(label=shown.outcomes, value=str(said)))
    return {a: list({(f.label, f.value): f for f in held}.values()) for a, held in out.items()}


def named(ctx: Context, c: Checking, derived: Derived) -> dict[str, str]:
    """What a person calls each stage in a text other than its card, by its address (web.md § 7.6): a
    case's stage by its label and its case's job, in `[shown]`'s words, `mesh of size-0.05m`; a stage of
    the study's shared box, a geometry the cases share, by its label alone — what is made from it and
    what a run read say it by."""
    shown, boxes = catalogue.stages(ctx).shown, _boxes(c, derived)
    called, job = _called(c, derived, boxes), {m: b.label for b in boxes if b.kind == CASE for m in b.members}
    return {a: str(say(shown.of_job, stage=called[a], job=job[a])) if a in job else called[a] for a in derived.stages}


def graph(ctx: Context, c: Checking, derived: Derived) -> Graph:
    """The workflow graph's document (web.md § 7.6; workflow.md § 3): its stages drawn with no
    machine — each node called by what a person calls it (`_called`), its design part, its ports, which
    say no word — a wire's colour, the legend and the wire itself say what flows — its design facts
    (`_facts`), what it is made from, each by what a person calls it, and its wires, and the boxes
    (`_boxes`). A machine's run facts are laid over it by the run layer (`jobs.flow`), which reads it and
    changes nothing of it."""
    declared = catalogue.stages(ctx)
    shown = declared.shown
    facts, boxes = _facts(c, derived, shown), _boxes(c, derived)
    called, of_job = _called(c, derived, boxes), named(ctx, c, derived)
    wires = [Wire(source=i.source.address, source_port=i.role, target=s.address, target_port=role, type=i.type)
             for s in derived.stages.values() for role, i in s.takes.items()]
    parts = {str(p.address): p for p in derived.opened.parts.values()}

    def made_from(address: str) -> Named:
        """A part or a stage a stage's record names, by what a person calls it: a stage as any text but its
        card calls it (`named`), a part by its kind and its name, as a card names a part (web.md § 7.6)."""
        part = parts.get(address)
        if address in of_job:
            return Named(address=address, label=of_job[address])
        said = say("{kind} {name}", kind=spoken(part.address.kind), name=part.address.name) \
            if part is not None and part.address.name is not None else address
        return Named(address=address, label=str(said))

    nodes = []
    for s in derived.stages.values():
        ports = [GraphPort(name=role, side=IN, accepts=[i.type]) for role, i in s.takes.items()]
        ports += [GraphPort(name=role, side=OUT, accepts=[ty]) for role, ty in s.gives.items()]
        nodes.append(GraphNode(address=s.address, family=STAGE, kind=s.kind, label=called[s.address],
                               section=declared.kinds[s.kind].section,   # its card wears it (web.md § 7.6)
                               ports=ports, facts=facts.get(s.address, []),
                               record=[made_from(a) for a in s.parts], engine=s.engine))
    return Graph(nodes=nodes, wires=wires, boxes=boxes)

