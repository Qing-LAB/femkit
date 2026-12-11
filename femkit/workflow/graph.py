"""A study's workflow graph (workflow.md § 3): derived for one engine, with no machine, from the
opened project, the cases the study makes now — written by `study prep` or not, so a change shows at
once — the declared stage kinds, the engine's plan, its meshers, converters and parser; never
stored. It is the design layer's view (workflow.md § 1), drawn only for an engine. Deriving it
gives one of two answers: the stages, or why they cannot form — a `Refusal`, the one reason every
reader says (`formed`). A machine enters only when its run facts are laid over the stages (`on`):
each stage's folder in that machine's run folder, `runs/<study>/<machine>/` (jobs.md § 1).

For each case, `stages.toml`'s conceptual steps in their order (workflow.md § 2): each realised by
the kinds it names for every engine, or by the blocks the engine's plan composes for it — the route
of blocks for the case's mesh, from the geometry or from the mesh the component's script writes,
and the kind its solve names (`meshers.blocks`). Each kind's stages are as many as its `per` makes
(`case`; `engine`; `reader`, one for each part of the kind it brings whose reading relation, as the
layout declares it, names the study). What fills a kind is chosen by its filler type's rule
(`CHOSEN`): `plan`, the block names it; `request`, the request names the engine — its declaration
where its filler type's declarations lie. Each slot is filled from its declared source, each by one
generic function, never a kind's, filler's or engine's name — `_environment`, `_inputs`, `_outputs`,
`_program`, `_check`: stated by the kind; `filler`, the filler's declaration by the field its type
maps the slot to; `plan`, the stage before it, the last block of the route, by the role's name;
`form`, its engine's — the files its engine's definition declares a solve of its formulation
writes, and the run-status record its check writes, never its parser's write, which prep alone runs
(workflow.md § 4); `solve`, the files the solve it takes from gives; `brings`, the standard forms
the part it brings declares it takes (`forms`). An input that `takes_from` another takes from the
runs that input's stage took from, back to the stage that writes its type.

Each stage's record is the one rule's (`identity.made`; ADR 0036, as ADR 0037 decision 1 amends
it): its kind, what it takes from, its documents — built by identity's builders (`identity.built`),
the very documents folder writing hands it, a solve's writer input among them — its filler
(`identity.filler`), what it brings, a solve's case until checklist item 14b, and its engine; never
where it runs, nor femkit's code, whose versions its folder's prepare records with each copy
(jobs.md § 3). The environment its tool runs in, by its name, is the run layer's, carried beside
the stage for its request and never in its record; the run's preparation resolves the `-cuda` one
where the GPUs it states ask one (jobs.md § 3, step 4).

Each stage is a node of the vocabulary's one graph document (web.md § 7.6), of the family `stage` —
its address, kind, typed ports, `record`, the parts and stages its record names and its study — a
solve's physics and component among them, the parts what its engine's writer is handed is read
from — and, for a kind keyed by the engine, the engine; with a machine chosen, its run part: its
state, word and actions, and its facts — the environment it runs in, its folder, a solve's
convergence and the run its newest run took of each stage it takes from — built by one function
(`facts`), each by the label `stages.toml`'s `shown` gives it; each output port with the file the
stage's newest finished run holds and the lines that open it (`outputs`, workflow.md § 8); a wire
joins each output to the input it feeds; each case is a box of the stages it alone needs, and the
stages several cases share lie in a box of their own, its tag `shown`'s too.

Whether the engine's plan realises the study's mesh at each geometry order of its cases is asked
when an engine is chosen (`taking`, the models' one rule `study.takes`; workflow.md § 2.2).

A step for another machine's target of an operation that acts on the machine it runs on — `job
launch` of a job — and the line that opens an output carry that machine (`Action.on`, web.md § 7.2):
`there` sets it, giving each field the request's model declares names a folder or a file, by its
path from the project's folder (`located`); `study prep`, `study flow` and `job prepare` run here
for any target, and stay operations (workflow.md § 7; jobs.md § 1).

The stage folders of the machine's run folder no current case uses, and the launch folders holding
no stage the study still makes, are listed for the engine, and femkit removes none (`unused`,
workflow.md § 4).
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Mapping

from femkit.core import persist, text, view
from femkit.core.errors import Refusal, Unstated
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import field_extras, render, render_arguments
from femkit.core.sentence import Sentence, say
from femkit.core.view import CASE, IN, OUT, SHARED, STAGE, Box, Fact, Graph, GraphNode, GraphPort, Wire
from femkit.definitions import catalogue
from femkit.definitions.meshers import EngineRoute, blocks, route
from femkit.definitions.stages import PYTHON, ConceptualStep, ToolType, StageKind, Stages, is_placeholder
from femkit.engines import parsing
from femkit.jobs import folders, layout, prepare, runs
from femkit.jobs.request import Resources
from femkit.models import cases, inputs as solving, study as studies
from femkit.models.parts import called
from femkit.projects import door, state as part_state
from femkit.projects.addresses import Stage as StageAddress
from femkit.projects.checking import Checking
from femkit.projects.door import Opened, ProjectPart
from femkit.workflow import identity, state

NO_INPUT = "no-input"   # the study's mesh no block of the engine's plan makes (workflow.md § 2.2)
#: A solve's fidelity while no match exists for it (models.md § 10.1): the one home of its words,
#: `case show`'s and `result show`'s.
NOT_MATCHED = "not matched"


# ------------------------------------------------------------------ the engine's plan for the mesh

def taking(c: Checking, study: ProjectPart, engine: str) -> Sentence:
    """Why ``engine`` cannot take the mesh the study's recipe asks for, in the words its refusal at
    the study's `mesh` says it (workflow.md § 2.2)."""
    if engine not in c.plans:
        return say("the engine {engine} declares no plan for the mesh yet", engine=engine)
    holder = studies.cites(c, "component", study.data.component)
    recipe = studies.cites(c, "mesh", study.data.mesh)
    if holder is None or recipe is None:
        return say("the engine {engine} cannot take this recipe's mesh", engine=engine)
    if route(c.plans[engine], studies.given(holder.data)) is None:
        return say("the plan of {engine} has no route for a mesh the component's script writes", engine=engine)
    missing = [o for o in studies.orders(c, study, recipe) if not studies.takes(c, c.plans[engine], holder.data, o)]
    return (say("the plan of {engine} makes no mesh at geometry order {orders}", engine=engine, orders=missing)
            if missing else say("the engine {engine} cannot take this recipe's mesh", engine=engine))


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


@dataclass
class Made:
    """One stage, as the graph derives it: its kind and its slots filled; its record and its ID; its
    folder, once a machine is chosen (`on`); the outputs it gives and the inputs it takes; what the
    person brings to it; its case, and every definition's value at its point; the parts and stages
    its record names; its engine, and what fills it; the environment its tool runs in, the run
    layer's."""

    kind: str
    declared: StageKind
    environment: str
    program: list[str] | None
    check: list[str]
    before: list[str] | None
    record: identity.Record
    id: str
    address: str
    folder: Path | None
    gives: dict[str, str]                                     # each output it gives, by role: its type
    asked: dict[str, bool]                                    # each output it gives only when asked: given?
    takes: dict[str, Input] = field(default_factory=dict)     # each input, by role
    brings: dict[str, bytes] = field(default_factory=dict)    # what the person brings, copied in by its name
    documents: dict[str, Any] = field(default_factory=dict)   # each document it is handed, by its kind
    case: cases.Case | None = None
    case_id: str | None = None
    values: dict[str, Any] = field(default_factory=dict)       # every definition's value at its case's point
    parts: list[str] = field(default_factory=list)              # the parts and stages its record names
    engine: str | None = None
    filler: str | None = None
    handed: Any = None                                         # for a kind an engine fills: what its write is handed
    part: ProjectPart | None = None                                   # the part it brings
    study: ProjectPart | None = None
    declaration: Any = None                                    # its filler's declaration, where one fills it
    extra: dict = field(default_factory=dict)                  # what its documents read beside its case: the
                                                               # solve's rank count a partitioning converter cuts for
    programs: dict[str, str] = field(default_factory=dict)     # each program its filler gives, by its placeholder:
                                                               # its folder holds each (workflow.md § 2.1)

    @property
    def takes_from(self) -> dict[str, tuple[str, "Made", str]]:
        """Each input by role: its type, the stage that feeds it and that stage's output role."""
        return {r: (i.type, i.source, i.role) for r, i in self.takes.items()}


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
    target: prepare.ChosenMachine | None = None


#: The role an output a solve writes takes, by its artifact type — its form's part, each `-` or `.`
#: an `_` — the API's one rule (workflow.md § 2.1).
role_of = parsing.role_of


@dataclass(frozen=True)
class Filling:
    """What fills a stage (workflow.md § 2.1): its filler type, by its name and its declaration in
    `stages.toml`; the filler's name, and its declaration."""

    type: str
    filler: ToolType
    name: str
    declaration: Any


@dataclass
class Context_:
    """What deriving a study's stages reads beside the project: the stage declarations; the engine,
    the environment it resolves to, its definition and its plan; the artifact types; the programs;
    and each type of shipped definition a filler type's declarations lie in, by its name
    (definitions.md § 2.2)."""

    stages: Stages
    engine: str
    environment: str
    definition: Any
    plan: EngineRoute
    artifacts: Mapping[str, Any]
    programs: Mapping[str, Any]
    declared: Callable[[str], Mapping[str, Any]]

    def filling(self, kind: StageKind, block: str | None) -> Filling | None:
        """What fills a stage of ``kind`` — chosen by its filler type's rule, its declaration where
        that type's declarations lie — none for a kind no filler fills."""
        if kind.filled_by is None:
            return None
        f = self.stages.fillers[kind.filled_by]
        name, key = CHOSEN[f.rule](self, block)
        return Filling(type=kind.filled_by, filler=f, name=name, declaration=self.declared(f.declarations)[key])


#: How a filler is chosen, by each filler type's rule (workflow.md § 2.1), each by one generic
#: function, given the block of the engine's plan that names it: its name, and its declaration's
#: — `plan`, the block names it; `request`, the request names the engine, which the catalogue
#: resolves to the environment whose definition declares it. `chain` joins with the output
#: translators (plan § 4, T).
CHOSEN: dict[str, Callable[[Context_, str | None], tuple[str, str]]] = {
    "plan": lambda k, block: (block, block),
    "request": lambda k, block: (k.engine, k.environment),
}


def _field(declaration: Any, path: str) -> Any:
    held = declaration
    for step in path.split("."):
        held = getattr(held, step)
    return held


def _from_filler(kind_name: str, filling: Filling, slot: str) -> Any:
    """A slot its kind names its filler as the source of: the field of the filler's declaration
    its filler type maps the slot to (workflow.md § 2.1)."""
    return _field(filling.declaration, filling.filler.slot(kind_name, slot))


def _gives(filling: Filling | None) -> dict[str, str]:
    """Each program its filler type gives a stage's argument lists, by the placeholder naming it —
    `{parser}`, and `{solve}`, the main loop of an engine whose input is a program — with its path,
    the field of its declaration its filler type names; none its declaration leaves out
    (workflow.md § 2.1)."""
    if filling is None:
        return {}
    found = {name: _field(filling.declaration, f) for name, f in filling.filler.programs.items()}
    return {name: path for name, path in found.items() if path is not None}


def _given(template: list[str] | None, filling: Filling | None) -> list[str] | None:
    """A template each of whose arguments that is a placeholder its filler type gives a program for
    — `{parser}` — stands as that program's path, wherever it stands."""
    if template is None or filling is None:
        return template
    programs = _gives(filling)
    return [programs[a[1:-1]] if is_placeholder(a) and a[1:-1] in programs else a for a in template]


def _environment(k: Context_, kind_name: str, kind: StageKind, filling: Filling | None) -> str:
    """The environment a stage of ``kind`` runs in, by its slot's source: the kind's own; or its
    filler's — the environment its filler's declaration is, the engine's as the catalogue resolves
    it, for a kind its filler type lists in `own` (framework.md § 5); else the one the field its
    filler type maps names."""
    if kind.sourced("environment") is None:
        return kind.environment
    if kind_name in filling.filler.own:
        return k.environment
    return _field(filling.declaration, filling.filler.slot(kind_name, "environment"))


def _program(kind_name: str, kind: StageKind, filling: Filling | None) -> list[str] | None:
    """A stage's program, by its slot's source: the kind's own — its program given by its filler
    type where it names one by a placeholder; its filler's program and arguments; none where it is
    its engine's form's command, which prep's write gives (models.md § 9.1), and which names the
    programs its filler gives by their placeholders (`Made.programs`)."""
    source = kind.sourced("program")
    if source == "filler":
        return ["{" + PYTHON + "}", _from_filler(kind_name, filling, "program"), *filling.declaration.arguments]
    return None if source == "form" else _given(kind.program, filling)


def _check(kind_name: str, kind: StageKind, filling: Filling | None) -> list[str]:
    """A stage's check, by its slot's source: the kind's own, its program given by its filler type
    where it names one by a placeholder; or its filler's."""
    if kind.sourced("check") == "filler":
        return list(_from_filler(kind_name, filling, "check"))
    return _given(kind.check, filling)


def _blocks(k: Context_, name: str, step: ConceptualStep,
            given: bool) -> tuple[list[tuple[str, str | None]], bool]:
    """The blocks that realise the conceptual step ``name``, each a kind with the block's name of
    its filler: its own kinds for every engine; or those the engine's plan composes for it — and
    whether they realise the study's mesh recipe (`meshers.blocks`; definitions.md § 4)."""
    return blocks(k.plan, name, given) if step.plan else ([(kind, None) for kind in step.kinds], False)


def _read_after(k: Context_, given: bool) -> set[str]:
    """The artifact types the blocks of the engine's plan read through their filler: what a stage
    before them gives only when asked is asked where one of them does."""
    out: set[str] = set()
    for name, step in k.stages.steps.items():
        for kind_name, block in _blocks(k, name, step, given)[0] if step.plan else ():
            kind = k.stages.kinds[kind_name]
            if kind.sourced("inputs") == "filler":
                out |= set(_from_filler(kind_name, k.filling(kind, block), "inputs").values())
    return out


def _brought(c: Checking, study: ProjectPart, kind: StageKind, readers: list[ProjectPart]) -> list[ProjectPart | None]:
    """The part each stage of ``kind`` brings (workflow.md § 2.1): one for each part whose reading
    relation names the study, for a kind `per` reader; else the part of the kind it brings the
    study cites, by the study's field that refers to that kind; none for a kind that brings none."""
    if "reader" in kind.per:
        return readers
    if kind.brings is None:
        return [None]
    citing = next(n for n, f in studies.Study.model_fields.items() if field_extras(f).get("ref") == kind.brings)
    return [studies.cites(c, citing, getattr(study.data, citing))]


def _inputs(k: Context_, kind_name: str, kind: StageKind, filling: Filling | None, chain: list["Made"],
            part: ProjectPart | None) -> dict[str, Input]:
    """Each input of a stage, by role, from its source (workflow.md § 2.1): its filler's — each
    artifact its declaration reads, from the latest stage before it that gives its type; or the
    kind's roles, each from its own source — `plan`, the stage before it, the last block of the
    route or the geometry, by the role's name; `solve`, each file the solve it takes from gives;
    `brings`, each standard form the part it brings declares it takes (`forms`), where a stage
    before it gives it — or by its type, from the latest stage before it that gives it, taking from
    the run of the stage another of its inputs comes from where the role says so (`takes_from`)."""
    def find(type_: str) -> tuple[Made, str] | None:
        for s in reversed(chain):
            for role, ty in s.gives.items():
                if ty == type_:
                    return s, role
        return None

    if kind.sourced("inputs") == "filler":
        out = {}
        for role, ty in _from_filler(kind_name, filling, "inputs").items():
            source, out_role = find(ty)
            out[role] = Input(type=ty, source=source, role=out_role)
        return out
    out, fed = {}, {}
    for role, inp in sorted(kind.stated_inputs().items(), key=lambda held: held[1].takes_from is not None):
        if inp.source == "plan":
            out[role] = Input(type=chain[-1].gives[role], source=chain[-1], role=role, placed=inp.placed)
            fed[role] = chain[-1]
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


def _outputs(k: Context_, kind_name: str, kind: StageKind, filling: Filling | None, handed: Any,
             part: ProjectPart | None, read_after: set[str]) -> tuple[dict[str, str], dict[str, bool]]:
    """Each output a stage gives, by role, and each it gives only when asked with whether it is
    (workflow.md § 2.1): its filler's, what its declaration writes; its form's — each artifact
    type its engine's definition declares a solve of its formulation writes, as it is handed them,
    and the run-status record its check writes (`stages.toml`'s `status`, models.md § 9.1), no
    input written; or the kind's own, and each it gives when asked that the part it brings declares
    under `[outputs]` by its role, or that a block after it reads."""
    source = kind.sourced("outputs")
    if source == "filler":
        return dict(_from_filler(kind_name, filling, "outputs")), {}
    if source == "form":
        return {role_of(t): t for t in (*handed.writes, k.stages.status)}, {}
    declared = getattr(part.data, "outputs", None) if part is not None else None
    fields_ = type(declared).model_fields if declared is not None else {}
    asks = {role: getattr(declared, role) is not None if role in fields_ else ty in read_after
            for role, ty in kind.asked.items()}
    return {**kind.stated_outputs(), **{r: ty for r, ty in kind.asked.items() if asks[r]}}, asks


def job_resources(ctx: Context, opened: Opened, study: ProjectPart, stages: Stages, job: str) -> Resources:
    """The resources ``study`` states for one of its jobs, read from the table `stages.toml`'s
    `[jobs]` names by the field the study's schema declares — the one reader of them (workflow.md
    § 5); refused, `Unstated` · `resource-unstated`, where the study states none."""
    table = stages.jobs[job].resources
    held: Any = study.data
    for step in table.split("."):
        held = getattr(held, step, None) if held is not None else None
    if held is None:
        raise Unstated(say("the study {study} has no {table}: add it, with the resources of its {job} job",
                           study=study.address.name, table=f"[{table}]", job=job),
                       tuple(part_state.checking(ctx, opened.project.root, opened.layout, opened.project)),
                       code="resource-unstated", subject=table)
    return held


def derive(ctx: Context, opened: Opened, c: Checking, study: ProjectPart, made_now: list[cases.MadeCase],
           engine: str, found: list[Issue]) -> Derived:
    """The stages the cases ``study`` makes now need — written by `study prep` or not — for the
    engine ``engine`` alone, with no machine (workflow.md §§ 3, 4): for each case, `stages.toml`'s
    conceptual steps in order, each by the kinds that realise it for every engine or the blocks the
    engine's plan composes for it, each kind's stages as its `per` makes them, each slot from its
    declared source — no engine's input written, which prep alone writes (workflow.md § 4); refused,
    the one reason why they cannot form, where a part of them cannot be made. A part reading the
    study with an error among ``found``, every finding of the one check, brings no stage: its own
    are held back, a warning `part-errors` each (`_held_back`; workflow.md § 6)."""
    env_name = c.engines[engine]
    k = Context_(stages=catalogue.stages(ctx), engine=engine, environment=env_name,
                 definition=catalogue.environments(ctx)[env_name], plan=c.plans[engine],
                 artifacts=catalogue.artifacts(ctx), programs=catalogue.programs(ctx),
                 declared=lambda kind: catalogue.declared(ctx, kind))
    units = catalogue.units(ctx)
    component = studies.cites(c, "component", study.data.component)
    recipe = studies.cites(c, "mesh", study.data.mesh)
    given = studies.given(component.data)
    physics = _physics(c, study)
    formulation = c.formulations[physics.data.formulation]
    origins = solving.Origins(study=study, physics=physics, component=component)
    handing = identity.Handing(units=units, artifacts=k.artifacts, programs=k.programs,
                               status=k.stages.status, shared=layout.read_once(ctx).name("shared"),
                               formulation=formulation, opened=opened,
                               check=tuple(part_state.checking(ctx, opened.project.root, opened.layout, opened.project)))
    readers, read_after = _readers(opened, study), _read_after(k, given)
    held = [r for r in readers if part_state.errors(opened, r, found)]
    readers = [r for r in readers if r not in held]
    origin = [str(physics.address), str(component.address)]   # what a solve's writer is handed is read from
    jobs: dict[str, Resources] = {}
    stages: dict[str, Made] = {}
    order: list[tuple[str, list[str]]] = []

    def job(name: str) -> Resources:
        if name not in jobs:
            jobs[name] = job_resources(ctx, opened, study, k.stages, name)
        return jobs[name]

    def stage(m: cases.MadeCase, chain: list[Made], kind_name: str, kind: StageKind, block: str | None,
              part: ProjectPart | None, realises: bool) -> Made:
        filling = k.filling(kind, block)
        takes = _inputs(k, kind_name, kind, filling, chain, part)
        handed = None
        extra: dict = {}
        if kind.sourced("outputs") == "form":     # an engine fills it: what its parser's write is handed, unwritten
            role, mesh = next((r, i) for r, i in takes.items() if i.placed)
            handed = solving.handed(m.case, origins, formulation, k.definition, units, k.artifacts,
                                    mesh=(k.artifacts[mesh.type].file, role), kept=identity.mesh_keeps(mesh.source))
        gives, asked = _outputs(k, kind_name, kind, filling, handed, part, read_after)
        environment = _environment(k, kind_name, kind, filling)
        if getattr(filling.declaration if filling is not None else None, "partitions", False):
            extra["ranks"] = job(k.stages.kinds[k.plan.solve.kind].job).ranks
        parts = [*dict.fromkeys(i.source.address for i in takes.values()),
                 *([str(part.address)] if part is not None else []),
                 *([str(recipe.address)] if realises else []), *(origin if handed is not None else []),
                 str(study.address)]
        brings = {h.name: h.data for h in opened.held_by(part.address).values()} \
            if part is not None and kind.brings is not None else {}
        probe = Made(kind=kind_name, declared=kind, environment=environment,
                     program=_program(kind_name, kind, filling), check=_check(kind_name, kind, filling),
                     before=kind.before, record=None, id="", address="", folder=None, gives=gives, asked=asked,
                     takes=takes, brings=brings, case=m.case, case_id=m.id, values=m.definitions,
                     parts=list(dict.fromkeys(parts)), engine=engine if "engine" in kind.per else None,
                     filler=filling.name if filling is not None else None, handed=handed, part=part,
                     study=study, declaration=filling.declaration if filling is not None else None, extra=extra,
                     programs=_gives(filling))
        probe.documents = identity.built(probe, handing)
        took = {r: identity.Took(kind=i.source.kind, id=i.source.id) for r, i in takes.items()}
        record = identity.made(kind_name, took, documents=probe.documents,
                               filler=identity.filler(filling.type, filling.name, filling.declaration,
                                                      filling.filler.stage_parts) if filling is not None else None,
                               brings=brings, case=m.id if handed is not None else None, engine=probe.engine)
        sid = identity.identity(record)
        address = str(StageAddress(study.address.name, kind_name, sid))
        if address not in stages:
            probe.record, probe.id, probe.address = record, sid, address
            stages[address] = probe
        return stages[address]

    for m in made_now:
        chain: list[Made] = []               # this case's stages so far, in order
        for name, step in k.stages.steps.items():
            kinds, realises = _blocks(k, name, step, given)
            for kind_name, block in kinds:
                kind = k.stages.kinds[kind_name]
                for part in _brought(c, study, kind, readers):
                    chain.append(stage(m, chain, kind_name, kind, block, part, realises))
        order.append((m.id, list(dict.fromkeys(s.address for s in chain))))
    return Derived(opened=opened, study=study, engine=engine, stages=stages, cases=order,
                   issues=[_held_back(ctx, opened, r, study) for r in held], engines=studies.solvers(c, study),
                   made=list(made_now))


#: The warning of a part that reads a study and has an error: its own stages of the study are held
#: back, every other stage made (workflow.md §§ 6, 7; models.md § 5.2).
PART_ERRORS = "part-errors"


def _held_back(ctx: Context, opened: Opened, part: ProjectPart, study: ProjectPart) -> Issue:
    """The warning `part-errors` of ``part``, which reads ``study`` and has an error: what holds its
    stages of the study back, its next step `project check` (workflow.md § 7)."""
    return door.finding(opened, part.address, code=PART_ERRORS, severity="warning",
                        sentence=say("{part} has errors, so its stages of {study} are held back until they are fixed",
                                     part=called(part.address), study=study.address.name),
                        next=part_state.checking(ctx, opened.project.root, opened.layout, opened.project))


def formed(ctx: Context, opened: Opened, c: Checking, study: ProjectPart, found: list[Issue], source: Any,
           engine: str) -> tuple[Derived, Issue | None]:
    """A study's stages in ``engine``, as every reader but prep forms them (workflow.md § 3): the
    cases it makes now, each computed definition as ``source`` keeps it, then its stages — and what
    the cases resting on a computed value not kept say; or why its stages cannot form, the one
    reason, a `Refusal` raised as the cases or the stages refuse it, which every reader says the
    same way: prep and `study flow` refuse with it, a job's next steps are its next steps, a save's
    impact says it and compares no stage."""
    made, waits = cases.makes(ctx, c, study, found, source)
    return derive(ctx, opened, c, study, made, engine, found), cases.waiting(c, study, waits)


def on(ctx: Context, derived: Derived, t: prepare.ChosenMachine) -> Derived:
    """The run facts of the machine ``t`` laid over ``derived`` (workflow.md §§ 3, 9): each stage's
    folder in its run folder, `runs/<study>/<machine>/<kind>/<id>/` (jobs.md § 1) — never a change
    to a stage or its record."""
    for s in derived.stages.values():
        s.folder = door.stage_folder(derived.opened, derived.study.address.name, t.name, s.kind, s.id)
    derived.target = t
    return derived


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


def _physics(c: Checking, study: ProjectPart) -> ProjectPart:
    (step,) = study.data.steps.values()
    return studies.cites(c, "physics", step.physics, studies.PhysicsStep)


def _readers(opened: Opened, study: ProjectPart) -> list[ProjectPart]:
    """Each part whose reading relation, as the layout declares it, names the study (workflow.md
    § 2.1, `per = reader`), in the reading order."""
    out = []
    for kind_name, kind in opened.layout.kinds.items():
        if kind.reads is None:
            continue
        for part in opened.parts.values():
            if part.address.kind == kind_name and part.data is not None \
                    and study.address.name in getattr(part.data, kind.reads, ()):
                out.append(part)
    return out


def observed(ctx: Context, derived: Derived, target: str | None) -> dict[str, state.Seen]:
    """Each stage observed (workflow.md § 6), by its address, in the order derived — a stage after
    every stage it takes from: one of another job's kind it waits on until it finished, one of its
    own job's kind until it finished unless placed before it in the job that holds it — in the run
    folder of the machine laid over it (`on`), ``target`` the machine its next steps name."""
    out: dict[str, state.Seen] = {}
    for s in derived.stages.values():
        sources = list({i.source.address: i.source for i in s.takes.values()}.values())
        out[s.address] = state.observe(ctx, s.address, s.folder, project=derived.opened.project.name,
                                       study=derived.study.address.name, target=target, engine=derived.engine,
                                       takes_from=[out[x.address] for x in sources if x.declared.job != s.declared.job],
                                       along=[out[x.address] for x in sources if x.declared.job == s.declared.job],
                                       engines=derived.engines)
    return out


# ------------------------------------------------------------------ a step on the target's machine

def located(opened: Opened, t: prepare.ChosenMachine, path: Path) -> str:
    """A folder or a file of the project as a line on the target's machine names it: on this
    machine, by its full path (jobs.md § 1); on another, by its path from the project's folder,
    which that line is typed in, as the project forms it (workflow.md § 7)."""
    return str(path) if t.here or not Path(path).is_relative_to(opened.project.folder) \
        else opened.project.relative(Path(path))


def there(opened: Opened, t: prepare.ChosenMachine, action: view.Action) -> view.Action:
    """A next step as the target's machine takes it (workflow.md § 7; web.md § 7.2), by the core's
    one way (`view.at`)."""
    return view.at(action, None if t.here else view.OtherMachine(t.name, opened.project.folder))


# ------------------------------------------------------------------ the outputs, opened

@dataclass(frozen=True)
class StageOutput:
    """A stage's output as its newest finished run holds it (workflow.md § 8): its file, and the
    lines that open it."""

    file: Path
    actions: list[view.Action]


def outputs(ctx: Context, derived: Derived, seen: Mapping[str, state.Seen]
            ) -> tuple[dict[tuple[str, str], StageOutput], list[Issue]]:
    """Each output a stage's newest finished run holds, by the stage's address and the output's
    role (workflow.md § 8): its file, opened as its artifact type says; where the record cannot
    enter that environment, the file alone, and why as a finding, once."""
    artifacts, t = catalogue.artifacts(ctx), derived.target
    out: dict[tuple[str, str], StageOutput] = {}
    said: dict[tuple, Issue] = {}
    for s in derived.stages.values():
        now = seen[s.address]
        run = now.facts.calculation.newest.run if state.finished(ctx, now) else None
        for role, ty in s.gives.items() if run is not None else ():
            a, file, actions = artifacts[ty], runs.output(run, artifacts[ty].file), []
            if a.opened is not None:
                env = a.opened.environment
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
    engine, of no engine, or whose record does not read, so its engine cannot be told — and each
    launch folder holding no stage the study still makes, of the engine or of none. femkit removes
    none of them."""

    stages: list[Path] = field(default_factory=list)
    jobs: list[Path] = field(default_factory=list)


def unused(ctx: Context, derived: Derived) -> Unused:
    """The folders of the run folder of the machine laid over ``derived`` (`on`) that its study's
    current files no longer make, for its engine (`Unused`)."""
    opened, study, t = derived.opened, derived.study.address.name, derived.target
    current = {s.folder.resolve() for s in derived.stages.values()}
    engine_of: dict[Path, str | None] = {}
    stages: list[Path] = []
    for (_, kind, _), folder in sorted(door.stages(opened, study, t.name).items()):
        held = identity.read(ctx, folder)
        engine_of[folder.resolve()] = held.value.record.engine if held.reads else None
        if folder.resolve() not in current and engine_of[folder.resolve()] in (None, derived.engine):
            stages.append(folder)
    jobs: list[Path] = []
    for _, launch in sorted(door.launches(opened, study, t.name).items()):
        held = [f.resolve() for f in folders.tree(ctx, launch)[1:]]
        if not (set(held) & current) and all(engine_of.get(f) in (None, derived.engine) for f in held):
            jobs.append(launch)
    return Unused(stages=stages, jobs=jobs)


def unused_said(found: Unused) -> list[str]:
    """The folders no longer made, as a person reads them: one line for the stage folders, one for
    the job folders, each by its full path; none where there are none (workflow.md § 7)."""
    lines = []
    if found.stages:
        lines.append(f"{text.count(len(found.stages), 'stage folder')} no current case uses, kept: "
                     + ", ".join(text.path(f) for f in found.stages))
    if found.jobs:
        lines.append(f"{text.count(len(found.jobs), 'job folder')} holding no stage the study still makes, kept: "
                     + ", ".join(text.path(f) for f in found.jobs))
    return lines


# ------------------------------------------------------------------ the graph document

def _boxes(derived: Derived, shown: Any) -> list[Box]:
    """Each case a box of the stages it alone needs, and the stages several cases share in a box of
    their own for each set of cases they serve, its tag ``shown``'s (web.md § 7.6)."""
    study = derived.study.address.name
    address = {case_id: door.case_file(derived.opened, study, case_id) for case_id, _ in derived.cases}
    serving: dict[str, list[str]] = {}
    for case_id, members in derived.cases:
        for m in members:
            serving.setdefault(m, []).append(address[case_id])
    boxes = [Box(address=address[case_id], label=cases.short(case_id), kind=CASE,
                 members=[m for m in members if len(serving[m]) == 1]) for case_id, members in derived.cases]
    shared: dict[tuple[str, ...], list[str]] = {}
    for m, served in serving.items():
        if len(served) > 1:
            shared.setdefault(tuple(served), []).append(m)
    return [*boxes, *(Box(address="+".join(served), label=render(shown.shared, {"cases": str(len(served))}),
                          kind=SHARED, members=members, serves=list(served)) for served, members in shared.items())]


def facts(ctx: Context, s: Made, shown: Any, seen: state.Seen | None) -> list[Fact]:
    """What a person reads of a stage (web.md § 7.6), the one builder of a stage card's facts: its
    design facts, which its node's record, kind and engine say — none here — then, with a machine's
    run facts laid over it, its run part: the environment its tool runs in, its folder, for a solve
    whether its newest run converged, and which run its newest run took of each stage it takes
    from, each by the label ``shown`` — `stages.toml`'s — gives it; none without a machine."""
    if seen is None:
        return []
    said = newest_said(ctx, seen)
    return [Fact(label=shown.environment, value=s.environment), Fact(label=shown.folder, value=text.path(s.folder)),
            *(Fact(label=getattr(shown, key), value=value) for key in ("converged", "read")
              if (value := said.get(key)))]


def newest_said(ctx: Context, seen: state.Seen) -> dict[str, str]:
    """What a stage's newest run read, and, for a solve's — one holding a run-status record —
    whether its solver converged, in words (workflow.md § 7; models.md § 9.1); nothing for a stage
    with no run."""
    newest = seen.facts.calculation.newest if seen.facts.calculation is not None else None
    if newest is None:
        return {}
    held = run_status(ctx, newest.run)
    return {"read": read_in_words(ctx, newest.run), "converged": converged(held) if held.there else ""}


#: The stage programs' document a solve's run-status record is (`documents.py`, `status`).
STATUS = "status"


def read_in_words(ctx: Context, run: Path) -> str:
    """What a run read, from its record of what it shared, read by its one model through the run
    door, in words (jobs.md § 5.1): each share's file, the run it was read in, and whether `--from`
    named it or which run's record led to it; nothing for a run that shares nothing."""
    held = runs.shared(ctx, run)
    said = []
    for s in held.value.shares if held.reads else []:
        source = (run / s.run).resolve()
        how = "as `--from` named it" if s.named else (f"through {Path(s.through).parent.name[:12]}…'s "
                                                      f"{Path(s.through).name}" if s.through else "its newest")
        said.append(f"{s.file} from {source.parent.parent.name} {source.parent.name[:12]}… {source.name}, {how}")
    return "; ".join(said)


def run_status(ctx: Context, run: Path) -> persist.Read:
    """A solve's run-status record in its run, read by its one model through the run door
    (models.md § 9.1): the artifact type `stages.toml` declares it by, `status`."""
    file = catalogue.artifacts(ctx)[catalogue.stages(ctx).status].file
    return persist.read_record(runs.output(run, file), runs.model(STATUS))


def converged(held: persist.Read) -> str:
    """Whether a solve's solver converged, from its run-status record, in the one word every
    command shows it by (models.md § 9.1, a column of its own): `no` where one of its solves did
    not, `yes` where each did, `not reported` where the engine said nothing of one, or the record
    does not read."""
    found = list(held.value.converged.values()) if held.reads else []
    return "no" if False in found else "yes" if found and all(found) else "not reported"


def graph(ctx: Context, derived: Derived, seen: Mapping[str, state.Seen] | None,
          made: Mapping[tuple[str, str], StageOutput]) -> Graph:
    """The workflow graph's document (web.md § 7.6; workflow.md § 3): its stages drawn with no
    machine, and, where ``seen`` gives a machine's run facts, each card's run part."""
    m, declared = state.machine(ctx), catalogue.stages(ctx)
    shown = declared.shown
    feeds: dict[tuple[str, str], list[str]] = {}
    wires = []
    for s in derived.stages.values():
        for role, i in s.takes.items():
            feeds.setdefault((i.source.address, i.role), []).append(s.address)
            wires.append(Wire(source=i.source.address, source_port=i.role, target=s.address, target_port=role,
                              type=i.type))
    nodes = []
    for s in derived.stages.values():
        now = seen.get(s.address) if seen is not None else None
        ports = [GraphPort(name=role, side=IN, accepts=[i.type], many=False, names=[i.source.address])
                 for role, i in s.takes.items()]
        for role, ty in s.gives.items():
            o = made.get((s.address, role))
            ports.append(GraphPort(name=role, side=OUT, accepts=[ty], many=False,
                                   names=feeds.get((s.address, role), []), file=str(o.file) if o else None,
                                   actions=o.actions if o else []))
        run = {} if now is None else {
            "state": now.state.value, "shows": m.word(now.state),
            "actions": [there(derived.opened, derived.target, a) for a in state.next_steps(ctx, now)]}
        nodes.append(GraphNode(address=s.address, family=STAGE, kind=s.kind, type=s.filler, label=s.kind,
                               section=declared.kinds[s.kind].section,   # its card wears it (web.md § 7.6)
                               ports=ports, record=s.parts, engine=s.engine, facts=facts(ctx, s, shown, now), **run))
    return Graph(nodes=nodes, wires=wires, boxes=_boxes(derived, shown))
