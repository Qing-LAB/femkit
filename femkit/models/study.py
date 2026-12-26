"""A study, `studies/<s>.toml` (models.md § 5.1): it pairs a component with the physics of its
steps and a mesh recipe, and holds everything that is not the physics, with the resources of the
jobs that solve it and that make its geometries and meshes — the `models.study` part schema and
its check: its own rules, and its pairing, read from the contracts before anything runs
(projects.md § 3, geometry.md § 3).

A study is the problem's design and names no engine: the engine that solves it is chosen when it
is solved, `study prep --engine` (ADR 0025 decision 1). Which engines can solve it — those with a route
to its mesh (`solvers`) — is a fact `project check` shows, and `study list` and `study prep --engine`
read alike (models.md §§ 5.1, 11.1; workflow.md § 2.2).

What the pairing finds wrong is said once, in the file that needs changing, at the key that names
what is wrong (models.md § 5.1): a group the component does not promise at the physics' or the
recipe's key that names it; a condition or a source on a group of a level its kind does not stand
on at the physics' key that names the group; a meaning the physics lacks at its `meaning`; an axis
of revolution the component lacks at its frame; a property a material lacks at the material's; a
body the physics reads that the component assigns no material at the component's `assign`. A part
the study uses that does not load says so on itself; what the study pairs with it is checked once
it loads. A body a physics holds — a condition whose kind fixes the unknown itself, standing on a
body (`physics.held`, models.md § 4.3) — reads no property, so none of the material findings is
made there (materials.md § 6).

Its findings:
- on the study, at its key: `bad-unit` (error), at `display`: a unit the unit table does not read;
  `unsupported-kind` (error), at `steps.<s>.kind`: choices, the step kinds the formulation
  supports; `wrong-element` (error), at `numerics.element.family`: a family that builds another
  function space than the unknown of a formulation its steps solve — the families that build it,
  its choices (models.md § 6.4); `not-built` (error), at `steps.<s>`: each step after the first,
  several steps in one study not built yet; `reserved-name` (error), at `steps.<s>.physics`: a
  physics named as a key the tables' layout gives a step, whatever engine solves it (translation.md
  § 4); `no-such-step` (error), at `steps.<s>.takes_from.<what>`:
  a step it takes from that is not another of the study's — the others, with the quantity, its
  choices; `no-such-quantity` (error), there: a quantity the step's formulation does not derive, its
  choices those it does; `step-circle` (error), at `steps.<s>.takes_from`: steps taking from each
  other in a circle (models.md § 4.5); the axes' (`axes.py`); each name it cites that names no part
  (`parts.cited`) — the step kind and the element family each whether or not its component is there;
  where an engine's own options go (`_own`): `no-such-tool` (error), at a table named after no
  engine that takes them — those that do, its choices (`checking.tool_tables`); `no-such-place` (error), at
  `<engine>.<place>`: a place the engine has none of — its sections, or its library's calls, its
  choices; `group-needed` (error), at an entry of a section written for each group that is no
  group's table; `no-group-here` (error), at a table in any other place;
- on the paired parts, at their keys: `not-promised` (error), at the physics', the recipe's or the
  study's key naming a group the component does not promise — a group of an engine's own options
  among them — the groups it promises its choices;
  `wrong-level` (error), at the physics' `conditions.<group>` or `sources.<name>.on`: a condition or
  a source on a group of a level its kind does not stand on — said once for the physics, naming each
  study where it is wrong with its component, the groups each such component promises at a level the
  kind stands on its choices (`levels`, a check of the physics);
  `no-meaning` (error), at the physics' `meaning.<d>`: nothing stated for the component's
  dimension — the formulation's meanings for it, its choices; `no-axis` (error), at the
  component's `frame.symmetry.axis`: an axisymmetric physics paired with a frame stating no axis
  of revolution — the axes, its choices;
  `property-missing` (error), at the material's `properties.<p>`: a property a formulation reads,
  held neither under it nor under an equivalent form of it; at the component's
  `assign.<group>.datasets.<p>`, a dataset a step takes that no case can take yet (materials.md
  § 6): `form-unconverted` (error), one held under an equivalent form, which no case converts
  yet — the datasets held under the property itself its choices; `dataset-varies` (error), one
  that varies with a variable the step's kind does not supply, or, under a kind that supplies
  none, a `value` whose range is not `all` — naming the step and the variable, and what would be
  right, the datasets the material holds that would do its choices.
"""

from __future__ import annotations

import re
from typing import Annotated, Any, Iterator, Literal, Union

from pydantic import Field, field_validator, model_validator

from femkit.core.help import explained
from femkit.core.issues import Issue
from femkit.core.schema import (DeclaredKey, Model, Number, as_quantity, as_reference, closed, closest, field_extras,
                                meant, whole, written_keys)
from femkit.core.units import MEMORY_LETTERS, UnitError
from femkit.core.sentence import Sentence, lines, one_of, say, spoken
from femkit.definitions.formulations import FAMILIES, Family, FormulationDefinition, building, spoken_space
from femkit.definitions.engines import mesh_route
from femkit.programs.engines.program import tables
from femkit.geometry.component import AXISYMMETRIC, Component, Symmetry
from femkit.materials.assign import ASSIGNMENT, DATASETS, PROPERTY
from femkit.materials.material import ValueDataset, varies_with
from femkit.models import axes
from femkit.models.parts import SIZE, Contract, cited, contract, datasets, material, objects
from femkit.models import physics
from femkit.projects import door
from femkit.projects.addresses import Address
from femkit.projects.checking import Checking, Registration, tool_keys, tool_tables
from femkit.projects.names import STEP
from femkit.projects.schemas import VERSION, Options, PartFile, ToolOptions, ToolOptionValue

StepName = Annotated[str, Field(pattern=whole(STEP))]   # a step's name: one step of the name rule

#: An engine's own options at one place of its — a section of its input, or a call of femkit's library
#: for it — each entry as written; in a section written for each group, a table named after a group,
#: of that group's entries (models.md § 5.1).
Placed = dict[str, Union[ToolOptionValue, Options]]
#: An engine's own options, by each place of its they go in.
EngineOptions = dict[str, Placed]


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
STUDY_SECTION = "3-write-each-part.md#a-study--studiesnametoml"
TOGETHER_SECTION = "5-studies-and-cases.md#axes-that-step-together--together"
SOLVER_SECTION = "7-run-a-study.md#when-a-solve-fails-or-does-not-converge"


class PhysicsStep(Model):
    """One step: the physics it solves and the kind of calculation, after any step it takes from
    (models.md §§ 4.2, 4.5)."""

    physics: str = as_reference("the physics it solves, by name", "physics")
    kind: str = Field(description="the kind of calculation, one its physics supports",
                      json_schema_extra={"doc": "models.md § 4.2"})
    takes_from: dict[str, str] = Field(default_factory=dict, description="what it takes from an earlier step, each as "
                                       "`step.quantity`; not built yet, as a study solves one step")


class Element(Model):
    """The finite element (models.md § 6.4)."""

    family: Family = Field(description="the element family", json_schema_extra={"doc": "models.md § 6.4"})
    degree: int = Field(ge=1, description="its polynomial degree, 1 or more")


class Solver(Model):
    """The linear solver (models.md § 5.1)."""

    kind: Literal["direct", "iterative"] = Field(description="how the linear system is solved, exactly or to a "
                                                             "tolerance",
                                                 json_schema_extra={"manual": SOLVER_SECTION})
    tolerance: Number | None = Field(default=None, gt=0, description="the relative tolerance an iterative solver "
                                                                     "stops at: a plain number; required with "
                                                                     "`iterative`",
                                     json_schema_extra={"manual": SOLVER_SECTION})

    @model_validator(mode="after")
    def _tolerance(self) -> "Solver":
        if (self.kind == "iterative") != (self.tolerance is not None):
            raise ValueError(say("an {iterative} solver needs a {tolerance}, and a {direct} one takes none",
                                 iterative="iterative", tolerance="tolerance", direct="direct"))
        return self


class Numerics(Model):
    """How the equations are discretized and solved, the same in every environment, the mesh apart
    (models.md § 6.4)."""

    element: Element = Field(description="the finite element")
    solver: Solver = Field(description="the linear solver")


class Axis(Model):
    """One axis: its values and the one unit they are in, or the function of `definitions.py` that
    returns them, in SI (models.md § 5.1)."""

    values: list[Number | str] | None = Field(default=None, min_length=1,
                                              description="its values, in order: numbers in its `unit`, or, for a "
                                                          "material's dataset, dataset names; else set `function`")
    function: str | None = Field(default=None, description="else the function in `definitions.py` that returns its "
                                                           "values, a list of plain numbers in SI; it takes no `unit`",
                                 json_schema_extra={"doc": "models.md § 3"})
    unit: str | None = as_quantity("the unit of its values, where what it varies has one", "unit", default=None)

    @model_validator(mode="after")
    def _values_or_function(self) -> "Axis":
        if (self.values is None) == (self.function is None):
            raise ValueError(say("an axis states one of {values} and {function}", values="values",
                                 function="function"))
        if self.function is not None and self.unit is not None:
            raise ValueError(say("an axis whose {function} computes its values states no {unit}: they are in SI",
                                 function="function", unit="unit"))
        return self


class Together(Model):
    """A group of axes that step together (models.md § 5.1): the n-th case takes each one's n-th
    value."""

    axes: list[str] = Field(min_length=2, description="the axes that step together: two or more, with as many "
                                                      "values each")


# ------------------------------------------------------------------ a job's resources

WALL = re.compile(r"(\d+-)?\d{1,2}:\d{2}:\d{2}")   # [D-]HH:MM:SS: never two parts, which a scheduler reads as MM:SS
#: A request's memory: a whole number with its letter, the unit table's binary multiple of the byte
#: it means, as a scheduler counts memory (`MEMORY_LETTERS`; jobs.md § 2) — a bare one is megabytes to
#: SLURM.
MEMORY = re.compile(rf"[1-9]\d*[{''.join(MEMORY_LETTERS)}]")
#: Those letters as a help says them, the choices set apart item by item (core.md § 12).
LETTERS = str(say("{letters}", letters=one_of(MEMORY_LETTERS)))


#: The roles a `[resources]` field declares on itself (jobs.md § 2), each read where it says, never
#: a list of names written again: `job`, the job's alone — its wall, memory and queue, which its
#: request states and a stage's inside it does not (jobs.md § 1.2); `scheduler`, read only on a
#: machine with a scheduler — said not read on one without; `queue`, one of the two that name the
#: machine's queue, refused on their own where it is not stated. A study's resource table is the
#: person's, the study schema's type, which the run layer reads (framework.md § 7.1).
JOB, SCHEDULER, QUEUE = "job", "scheduler", "queue"
ROLES = "roles"   # the field's annotation that holds them


def _roles(*roles: str) -> dict:
    return {ROLES: list(roles)}


class Resources(Model):
    """What each stage of a table's kinds asks for one set of its case's loop; nothing about a
    machine. A job asks what its stages ask together (jobs.md §§ 1.2, 2)."""

    ranks: int = Field(ge=1, description="MPI ranks")
    threads: int = Field(ge=1, description="threads per rank")
    gpus: int = Field(ge=0, description="GPUs per node; 0 for none")
    wall: str | None = Field(default=None, description="the time one stage needs for one set, `[D-]HH:MM:SS`; its "
                                                       "job asks the sum",
                             json_schema_extra=_roles(JOB))
    memory: str | None = Field(default=None, description=f"memory per node, a whole number with {LETTERS}; "
                                                         "used on a machine with a scheduler",
                               json_schema_extra=_roles(JOB, SCHEDULER))
    partition: str | None = Field(default=None, description="the queue, on a machine with a scheduler",
                                  json_schema_extra=_roles(JOB, SCHEDULER, QUEUE))
    qos: str | None = Field(default=None, description="the quality of service, where the machine has one",
                            json_schema_extra=_roles(JOB, SCHEDULER, QUEUE))

    @classmethod
    def holding(cls, role: str) -> tuple[str, ...]:
        """Each field that declares ``role``, in the model's order (jobs.md § 2)."""
        return tuple(name for name, f in cls.model_fields.items() if role in field_extras(f).get(ROLES, ()))

    def of_job(self) -> dict[str, str | None]:
        """Each field the job's request alone states, with its value here: its wall, memory and queue
        (jobs.md § 1.2)."""
        return {name: getattr(self, name) for name in self.holding(JOB)}

    @field_validator("wall")
    @classmethod
    def _wall(cls, value: str | None) -> str | None:
        if value is not None and not WALL.fullmatch(value):
            raise ValueError(say("{value} is not {form} (at least three parts: {short} would be four minutes and thirty "
                                 "seconds)", value=value, form="[D-]HH:MM:SS", short="04:30"))
        return value

    @field_validator("memory")
    @classmethod
    def _memory(cls, value: str | None) -> str | None:
        if value is not None and not MEMORY.fullmatch(value):
            raise ValueError(say("{value} is not a whole number with {letters} ({example})", value=value,
                                 letters=one_of(MEMORY_LETTERS), example="16G"))
        return value

    @property
    def cores(self) -> int:
        """The cores it uses: its ranks times the threads of each."""
        return self.ranks * self.threads


class Solve(Model):
    """What belongs to the solve, whatever engine solves it (models.md § 5.1): what each solve asks.
    An engine's own options go in the study's table named after it (`Study`); its customizations and
    truncations, under its name here, `[solve.<engine>]`, as each is built."""

    resources: Resources = Field(description="what each solve and its read ask, for one set of the case's loop",
                                 json_schema_extra={"doc": "jobs.md § 1.2"})


class Meshing(Model):
    """What each geometry, mesh and conversion stage of the study asks (models.md § 5.1; jobs.md
    § 1.2): its resources alone, nothing of an engine's."""

    resources: Resources = Field(description="what each geometry, mesh and conversion asks",
                                 json_schema_extra={"doc": "jobs.md § 1.2"})


class Observe(Model):
    """What each observe and translate stage of the study asks, in each engine (models.md § 5.1;
    jobs.md § 1.2): its resources alone."""

    resources: Resources = Field(description="what each observe and translate stage asks, for one set of the "
                                 "case's loop",
                                 json_schema_extra={"doc": "jobs.md § 1.2"})


class Study(PartFile, ToolOptions):
    """`studies/<s>.toml`: a component paired with the physics of its steps and a mesh recipe;
    what varies; what belongs to its solve, whatever engine solves it; what each kind of its
    stages asks; and, beside them, a table named after an engine of that engine's own options, by
    each place of its, which the engine that solves takes alone (models.md § 5.1). The engine is
    chosen when it is solved."""

    __pydantic_extra__: dict[str, EngineOptions] = Field(init=False)
    OPTIONS_ROW = ("<engine>", "an engine's own options, under its name, a table for each place of the engine's "
                               "they go in, by its own names, handed to that engine alone as you write them")

    schema_: Literal[3] = Field(alias="schema", description=VERSION,
                                json_schema_extra={"doc": "models.md § 2"})
    component: str = as_reference("the component it solves, by name", "component")
    mesh: str = as_reference("the mesh recipe it uses, by name; each engine meshes it its own way", "mesh")
    display: list[str] = as_quantity("the units to show values in, the first of each dimension; others in SI "
                                     "units, angles in degrees", "unit", default_factory=list)
    steps: dict[StepName, PhysicsStep] = Field(min_length=1, description="its steps, by name: each solves a physics as a kind "
                                        "of calculation; one step per study for now",
                                        json_schema_extra={"doc": "models.md § 4.5", "manual": STUDY_SECTION})
    numerics: Numerics = Field(description="how the equations are discretized and solved, whatever the engine",
                               json_schema_extra={"doc": "models.md § 6.4"})
    axes: dict[str, Axis] = Field(default_factory=dict, description="what varies, each axis by what it varies; one the "
                                  "geometry or mesh takes makes cases, others loop in each case",
                                  json_schema_extra={"doc": "models.md § 5.1", "manual": STUDY_SECTION})
    together: dict[StepName, Together] = Field(default_factory=dict, description="groups of axes that step together, by "
                                               "name: the n-th case takes each one's n-th value",
                                               json_schema_extra={"doc": "models.md § 5.1", "manual": TOGETHER_SECTION})
    solve: Solve = Field(description="what the solve needs, whatever the engine: what each solve asks",
                         json_schema_extra={"doc": "models.md § 5.1", "manual": STUDY_SECTION})
    meshing: Meshing = Field(description="the geometry, mesh and conversion stages: what each asks",
                             json_schema_extra={"doc": "models.md § 5.1", "manual": STUDY_SECTION})
    observe: Observe | None = Field(default=None, description="the observe and translate stages: what each asks; "
                                    "needed where an observables part reads the study",
                                    json_schema_extra={"doc": "models.md § 5.1", "manual": STUDY_SECTION})


#: The study's object type its steps are, by the name the layout declares it under; the layout's
#: declaration names its table (`layout.objects[...]`), as it does its axes' (`axes.AXIS`).
STEP_TYPE = "step"


def _stated(c: Checking, text: str) -> list[DeclaredKey]:
    """The keys a study's text holds that a declaration states, not its schema (core.md § 2; web.md
    § 8.3): each step's `kind`, one of the step kinds the formulations support (models.md § 4.2), the
    page's help of it linking its field's own place in the manual, where it has one
    (`explained`) — for each step the text writes, set or shown commented out, in the table the
    layout declares its steps in."""
    supported = tuple(dict.fromkeys(k for f in c.formulations.values() for k in f.kinds))
    field = PhysicsStep.model_fields["kind"]
    steps = c.opened.layout.objects[STEP_TYPE].keys
    named = sorted({p[len(steps)] for p in written_keys(text) if len(p) > len(steps) and p[:len(steps)] == steps})
    return [*(DeclaredKey((*steps, step, "kind"), field.description, values=supported, required=field.is_required(),
                          manual=explained(field)) for step in named),
            *tool_keys(engine_tables(c))]


def taking(c: Checking) -> dict[str, Any]:
    """Each engine that takes its own options from a study, by its name, as its one loader returns it:
    those whose `engine.toml` states its table's help, `options` (models.md § 5.1)."""
    return {name: e for name, e in c.engines.items() if e.declared.options}


def engine_tables(c: Checking) -> dict[str, str]:
    """Each engine that takes its own options from a study (`taking`), with the help of its table: the
    tools the one check of the tables and the page's keys of them are handed (`tool_tables`,
    `tool_keys`)."""
    return {name: e.declared.options for name, e in taking(c).items()}


def named(opened: door.Opened, field: str, name: str, model: type[Model] = Study) -> door.ProjectPart | None:
    """The part ``name`` names in the project ``opened``, through ``model``'s ``field`` and its `ref`,
    loaded or not; None for one the project lacks — its own finding says why."""
    return opened.parts.get(str(Address(field_extras(model.model_fields[field])["ref"], name)))


def cites(opened: door.Opened, field: str, name: str, model: type[Model] = Study) -> door.ProjectPart | None:
    """The loaded part ``name`` names in the project ``opened``, through ``model``'s ``field`` and its
    `ref`; None for one the project lacks or that does not load — its own finding says why."""
    found = named(opened, field, name, model)
    return found if found is not None and found.data is not None else None


def used(opened: door.Opened, study: door.ProjectPart) -> list[tuple[tuple[str, ...], door.ProjectPart]]:
    """Every part ``study`` uses in the project ``opened``, loaded or not, with the key of the study
    naming it: the project file, at none; its component, its steps' physics and its recipe; and the
    materials its component assigns — the project's own, or the global library's — at `component`
    (models.md § 5.3; materials.md § 4) — never an observables part reading it (models.md § 5.2). Read
    from the opened project alone, so what reads files and runs no check — prep's basis — takes it too
    (workflow.md § 7)."""
    data: Study = study.data
    holder = named(opened, "component", data.component)
    steps = opened.layout.objects[STEP_TYPE].keys
    found = [((), opened.parts.get(opened.layout.project_kind)),
             (("component",), holder), (("mesh",), named(opened, "mesh", data.mesh)),
             *(((*steps, n, "physics"), named(opened, "physics", s.physics, PhysicsStep))
               for n, s in data.steps.items())]
    k = contract(opened, holder) if holder is not None else None
    for assigned in k.assign.values() if k else ():
        held = door.named(opened, opened.layout.objects[PROPERTY].part, assigned.material) \
            if assigned.material else None
        found.append((("component",), held))
    return [(keys, p) for keys, p in found if p is not None]


def readers(opened: door.Opened, study: door.ProjectPart) -> list[door.ProjectPart]:
    """Each part whose reading relation, as the layout declares it, names ``study`` (workflow.md
    § 2.1, `per = reader`), in the reading order — an observables part reading it among them, which
    is no part it uses (`used`; models.md § 5.2): what brings the stages of a kind `per` reader, what
    prep's basis holds the files of beside the parts the study uses (workflow.md § 7), and whose error
    refuses its prep as a used part's does (`cases.broken`; projects.md § 8). Read from the opened
    project alone; a part that does not load names no study, so none is among them."""
    out = []
    for kind_name, kind in opened.layout.kinds.items():
        if kind.reads is None:
            continue
        for part in opened.parts.values():
            if part.address.kind == kind_name and part.data is not None \
                    and study.address.name in getattr(part.data, kind.reads, ()):
                out.append(part)
    return out


def unloaded_readers(opened: door.Opened) -> list[door.ProjectPart]:
    """Each part of a kind whose reading relation the layout declares (workflow.md § 2.1) whose file
    does not load: it names the studies it reads in that file, so no study can tell it is not among
    them (models.md § 5.2: "An observables part whose file does not load names no study it reads,
    since it names them in that file. So prep of every study is refused while it does not load").
    Read from the opened project alone."""
    return [p for p in opened.parts.values()
            if p.data is None and opened.layout.kinds[p.address.kind].reads is not None]


def check(c: Checking, part: door.ProjectPart) -> Iterator[Issue]:
    """The study's own rules, then its pairing (models.md § 5.1, projects.md § 3)."""
    data: Study = part.data
    yield from cited(c, part)
    for unit in data.display:
        try:
            c.units.unit(unit)
        except UnitError as exc:
            yield c.issue(part, "display", code="bad-unit", label=unit,
                          sentence=say("the display unit {unit} does not read: {why}", unit=unit, why=exc.sentence))
    yield from _kinds(c, part, data)
    yield from _elements(c, part, data)
    yield from _takes(c, part, data)
    yield from axes.check(c, part)
    yield from _own(c, part, data)
    yield from _pairing(c, part, data)


def _own(c: Checking, part: door.ProjectPart, data: Study) -> Iterator[Issue]:
    """Where each engine's own options the study states go (models.md § 5.1), the one check of them:
    a table named after an engine that takes them (`tool_tables`), each of its tables a place of that
    engine's — a section of its input, a call of femkit's library for it — and, in a section written
    for each group, each entry a table named after a group, in any other none. What they hold, femkit
    never reads: the engine is the judge of its own names and values."""
    takes = taking(c)
    yield from tool_tables(c, part, engine_tables(c), "engine")
    for engine, places in data.options.items():
        e = takes.get(engine)
        if e is None:
            continue
        for place, entries in places.items():
            if place not in e.places:
                yield c.issue(part, engine, place, code="no-such-place", choices=closest(place, list(e.places)),
                              sentence=say("{engine} takes its own options in {places}, not in {place}{meant}",
                                           engine=engine, places=list(e.places), place=place,
                                           meant=meant(place, list(e.places))))
                continue
            grouped = e.grouped(place)
            for key, value in entries.items():
                if grouped and not isinstance(value, dict):
                    yield c.issue(part, engine, place, key, code="group-needed",
                                  sentence=say("{engine} writes {place} for each group: put {key} in the table of its "
                                               "group, {table}", engine=engine, place=place, key=key,
                                               table=f"[{engine}.{place}.<group>]"))
                elif not grouped and isinstance(value, dict):
                    yield c.issue(part, engine, place, key, code="no-group-here",
                                  sentence=say("{engine} writes {place} for no group: write the entries of {key} in "
                                               "{table} itself", engine=engine, place=place, key=key,
                                               table=f"[{engine}.{place}]"))


def formulation(c: Checking, step: PhysicsStep) -> tuple[physics.Physics | None, FormulationDefinition | None]:
    """A step's physics, loaded, and its formulation; None where either is missing."""
    p = cites(c.opened, "physics", step.physics, PhysicsStep)
    return (p.data, c.formulations.get(p.data.formulation)) if p is not None else (None, None)


def _kinds(c: Checking, part: door.ProjectPart, data: Study) -> Iterator[Issue]:
    """Each step's kind, one its physics' formulation supports (models.md § 4.2) — whatever the
    component it is paired with; each step after the first, `not-built`: a study solves one step
    until several in one study are built (models.md § 5.1); and each step's physics named as none of
    the keys the tables' layout gives a step, `reserved-name`, whatever engine solves it
    (translation.md § 4)."""
    steps = c.opened.layout.objects[STEP_TYPE].keys
    first = next(iter(data.steps))
    for name in list(data.steps)[1:]:
        yield c.issue(part, *steps, name, code="not-built",
                      sentence=say("{name} is a second step beside {first}: a study solves one step, as several "
                                   "steps in one study are not built yet", name=name, first=first))
    for name, step in data.steps.items():
        if step.physics in tables.taken:
            yield c.issue(part, *steps, name, "physics", code="reserved-name", label=step.physics,
                          sentence=say("{name} names a step's own entry in the input femkit writes, as {taken} "
                                       "do: give the physics another name", name=step.physics,
                                       taken=sorted(tables.taken)))
        step_physics, f = formulation(c, step)
        if f is not None and step.kind not in f.kinds:
            yield c.issue(part, *c.opened.layout.objects[STEP_TYPE].keys, name, "kind", code="unsupported-kind",
                          choices=closest(step.kind, f.kinds),
                          sentence=say("{formulation} does not support the {kind} kind of calculation",
                                       formulation=step_physics.formulation, kind=step.kind))


def _elements(c: Checking, part: door.ProjectPart, data: Study) -> Iterator[Issue]:
    """The element family builds the function space of the unknown of each formulation the steps
    solve (models.md § 6.4) — whatever the component it is paired with: one that builds another,
    `wrong-element`, at the study's `numerics.element.family`, once, the families that build that
    space its choices."""
    family = data.numerics.element.family
    for step in data.steps.values():
        step_physics, f = formulation(c, step)
        if f is not None and FAMILIES[family].name != f.unknown.space:
            yield c.issue(part, "numerics", "element", "family", code="wrong-element", label=family,
                          choices=building(f.unknown.space),
                          sentence=say("a {family} element builds {space}; {formulation} solves for its {unknown} in "
                                       "{its}", family=family, space=Sentence.plain(FAMILIES[family].plain),
                                       formulation=step_physics.formulation, unknown=spoken(f.unknown.name),
                                       its=Sentence.plain(spoken_space(f.unknown.space))))
            return


def _takes(c: Checking, part: door.ProjectPart, data: Study) -> Iterator[Issue]:
    """Each hand-off between steps: the step taken from is another of the study's, and derives the
    quantity; no steps take from each other in a circle (models.md § 4.5)."""
    after: dict[str, list[str]] = {}
    steps = c.opened.layout.objects[STEP_TYPE].keys
    for name, step in data.steps.items():
        after[name] = []
        for what, given in step.takes_from.items():
            source, _, quantity = given.partition(".")
            if source not in data.steps or source == name:
                others = [s for s in data.steps if s != name]
                yield c.issue(part, *steps, name, "takes_from", what, code="no-such-step", label=source,
                              choices=closest(given, [f"{s}.{quantity}" for s in others]),
                              sentence=say("{source} is no other step of this study: {others}", source=source,
                                           others=others or say("it has none")))
                continue
            after[name].append(source)
            f = formulation(c, data.steps[source])[1]
            if f is not None and quantity not in f.derived:
                yield c.issue(part, *steps, name, "takes_from", what, code="no-such-quantity",
                              choices=closest(given, [f"{source}.{q}" for q in f.derived]),
                              sentence=say("the step {source} derives no {quantity}{meant}", source=source,
                                           quantity=quantity, meant=meant(quantity, f.derived)))
    walking: list[str] = []
    done: set[str] = set()

    def visit(name: str) -> Iterator[Issue]:
        if name in done:
            return
        if name in walking:
            circle = [*walking[walking.index(name):], name]
            done.update(circle)
            yield c.issue(part, *steps, circle[0], "takes_from", code="step-circle",
                          sentence=say("the steps {circle} take from each other in a circle",
                                       circle=lines((say("{step}", step=n) for n in circle), " → ")))
            return
        walking.append(name)
        for source in after[name]:
            yield from visit(source)
        walking.pop()
        done.add(name)

    for name in data.steps:
        yield from visit(name)


def _pairing(c: Checking, part: door.ProjectPart, data: Study) -> Iterator[Issue]:
    """The component, physics and recipe the study pairs, read from the contract
    (projects.md § 3): every group they name is one the component promises — said at the key
    naming it, in its own file."""
    holder = cites(c.opened, "component", data.component)
    k = contract(c.opened, holder) if holder is not None else None
    if k is None:
        return
    pairs = say("the study {study} pairs", study=part.address.name)
    read: list[tuple[physics.Physics, FormulationDefinition]] = []
    for step in data.steps.values():
        p = cites(c.opened, "physics", step.physics, PhysicsStep)
        f = c.formulations.get(p.data.formulation) if p is not None else None
        if f is None:
            continue
        step_physics: physics.Physics = p.data
        read.append((step_physics, f))
        here = say("{pairs} this physics with the component {component}", pairs=pairs, component=k.part.address.name)
        dimension = str(k.dimension)
        if k.dimension is not None and dimension not in step_physics.meaning:
            yield c.issue(p, "meaning", dimension, code="no-meaning", choices=f.meanings.get(dimension, []),
                          sentence=say("{here}, which is {frame}: say under {meaning} what {frame} means for "
                                       "{formulation}", here=here, frame=Sentence.plain(f"{dimension}-D"),
                                       meaning="meaning", formulation=step_physics.formulation))
        elif step_physics.meaning.get(dimension) == AXISYMMETRIC and k.axis is None:
            yield c.issue(holder, "frame", "symmetry", "axis", code="no-axis",
                          choices=closed(Symmetry.model_fields["axis"].annotation),
                          sentence=say("{pairs} this component with the physics {physics}, axisymmetric in {frame}: "
                                       "name in the frame the axis the drawing turns about", pairs=pairs,
                                       physics=step.physics, frame=Sentence.plain(f"{dimension}-D")))
        for table in physics.TABLES:
            for key, entry in getattr(step_physics, table).items():
                at, group = ((table, key), key) if table == "conditions" else ((table, key, "on"), entry.on)
                yield from _promised(c, p, at, k, group, here)
    recipe = cites(c.opened, "mesh", data.mesh)
    for group in objects(c.opened, recipe, SIZE) if recipe is not None else {}:
        yield from _promised(c, recipe, ("sizes", group), k, group,
                             say("{pairs} this recipe with the component {component}", pairs=pairs,
                                 component=k.part.address.name))
    for engine, places in data.options.items():          # a group an engine's own options name
        e = taking(c).get(engine)
        for place, entries in places.items():
            if e is None or place not in e.places or not e.grouped(place) or not isinstance(entries, dict):
                continue
            for group in (g for g, held in entries.items() if isinstance(held, dict)):
                yield from _promised(c, part, (engine, place, group), k, group,
                                     say("{pairs} the component {component}", pairs=pairs,
                                         component=k.part.address.name))
    yield from _filled(c, part, k, read)
    yield from _varies(c, part, data, k)


def pairing(c: Checking) -> Iterator[tuple[door.ProjectPart, Contract]]:
    """Each study of the project that loads, in the order of their names, with the contract of the
    component it pairs where that loads and states its dimension — what a check said once for a
    physics or a component over every study reads (models.md § 5.1)."""
    for study in sorted((p for p in c.opened.parts.values() if isinstance(p.data, Study)),
                        key=lambda p: p.address.name):
        holder = cites(c.opened, "component", study.data.component)
        k = contract(c.opened, holder) if holder is not None else None
        if k is not None and k.dimension is not None:          # else the study's own findings say why
            yield study, k


def _levels(c: Checking, part: door.ProjectPart) -> Iterator[Issue]:
    """Each condition and source of the physics ``part`` on a group the component of a study pairing
    it promises at a level its kind does not stand on (models.md §§ 4.3, 5.1): said once, `wrong-level`,
    at the physics' key naming the group, naming each study where it is wrong with its component, where
    the kind stands and what the group is, each called as a message calls a group — the groups every
    such component promises at a level the kind stands on its choices. A group a component does not
    promise is the study's own finding, `not-promised`; a kind the formulation lacks the physics'; a
    group of a dimension its frame holds none of, the component's, `impossible-dimension`."""
    data: physics.Physics = part.data
    f = c.formulations.get(data.formulation)
    if f is None:
        return
    paired = [(study, k) for study, k in pairing(c)
              if any(cites(c.opened, "physics", step.physics, PhysicsStep) is part
                     for step in study.data.steps.values())]
    for table, _ in physics.TABLES.items():
        allowed = physics.kinds(f, table)
        for name, entry in getattr(data, table).items():
            spec = allowed.get(entry.kind)
            group = name if table == "conditions" else entry.on
            at = (table, name) if table == "conditions" else (table, name, "on")
            if spec is None:
                continue
            wrong: dict[str, tuple[Contract, list[str]]] = {}
            for study, k in paired:              # a group of no level: the component's own finding names it
                level = physics.level(k.groups[group], k.dimension) if group in k.groups else None
                if level is not None and level not in spec.levels:
                    wrong.setdefault(str(k.part.address), (k, []))[1].append(study.address.name)
            if not wrong:
                continue
            lacking = list(wrong.values())
            would = [g for g in lacking[0][0].groups
                     if all(g in k.groups and physics.level(k.groups[g], k.dimension) in spec.levels
                            for k, _ in lacking)]
            pairs = lines((say("{the} {studies} {pair} this physics with the component {component}",
                               the=say("the study" if len(studies) == 1 else "the studies"),
                               studies=studies[0] if len(studies) == 1 else studies,
                               pair=say("pairs" if len(studies) == 1 else "pair"), component=k.part.address.name)
                           for k, studies in lacking), "; ")
            where = list(dict.fromkeys(w for k, _ in lacking for w in physics.standing(spec, k.dimension)))
            what = list(dict.fromkeys(physics.called(k.groups[group], k.dimension) for k, _ in lacking))
            yield c.issue(part, *at, code="wrong-level", label=group, choices=closest(group, would),
                          sentence=say("{pairs}: {kind} stands on {where}; {group} is {what}", pairs=pairs,
                                       kind=entry.kind, where=one_of(where), group=group, what=one_of(what)))


def _promised(c: Checking, holder: door.ProjectPart, at: tuple[str, ...], k: Contract, group: str,
              here: Sentence) -> Iterator[Issue]:
    """``group``, named at ``at`` of ``holder``, is a group the component promises (geometry.md
    § 5): one it does not, `not-promised`, the groups it promises its choices."""
    if group not in k.groups:
        would = list(k.groups)
        yield c.issue(holder, *at, code="not-promised", label=group, choices=closest(group, would),
                      sentence=say("{here}, which promises no group {group}{meant}", here=here, group=group,
                                   meant=meant(group, would)))


def reads(read: list[tuple[physics.Physics, FormulationDefinition]], k: Contract, group: str) -> list[str]:
    """The properties the steps' physics, ``read``, each with its formulation, read in ``group`` of
    ``k``'s component, in their order: each its formulation reads, but where the physics holds the
    group, which reads none there (`physics.held`; materials.md § 6)."""
    return sorted({p for step_physics, f in read if group not in physics.held(step_physics.conditions, f, k.groups,
                                                                                 k.dimension)
                   for p in f.properties})


def _filled(c: Checking, part: door.ProjectPart, k: Contract,
            read: list[tuple[physics.Physics, FormulationDefinition]]) -> Iterator[Issue]:
    """Each material the component assigns — the project's own, or the global library's, as its
    name finds it (materials.md § 4) — provides every property the steps' formulations read in the
    group it fills (`reads`), held under it or under an equivalent form of it (§ 1): said at the
    material's own key, in its own file; one found nowhere is the component's own finding
    (`materials/assign.py`). A body the physics holds reads none (§ 6)."""
    for group, assigned in k.assign.items():
        m = material(c.opened, assigned.material) if assigned.material is not None else None
        if m is None:
            continue
        held = datasets(c, m)
        for prop in reads(read, k, group):
            if not held.get(prop):
                yield c.issue(m, "properties", prop, code="property-missing", label=prop,
                              sentence=say("the study {study} reads the {property} of this material, which fills "
                                           "{group} in {component}: it holds no {property}, nor a form of it",
                                           study=part.address.name, property=spoken(prop), group=group,
                                           component=k.part.address.name))


def _varies(c: Checking, part: door.ProjectPart, data: Study, k: Contract) -> Iterator[Issue]:
    """Each dataset a step would take that no case can take yet (materials.md § 6) — the dataset the
    assignment names, or the one the property has, and each one an axis of the study names in its
    place — an error at the component's `assign.<group>.datasets.<property>`:
    - `form-unconverted`, said once: one held under an equivalent form of the property the
      formulation reads, which no case converts yet (plan § 4, M9) — what would be right, a
      dataset held under the property itself, its choices;
    - `dataset-varies`: one that varies with a variable the step's kind does not supply — a table
      or a model under a `stationary` step, which supplies none — or, under a kind that supplies
      none, a `value` whose range is not `all`, which holds only where its range says, never at
      zero frequency (material-data.md § 7); naming the step and the variable, saying what would
      be right — under a kind that supplies none, a `value` of the property at zero frequency, its
      range `all` — the datasets the material holds that would do its choices, and, where no kind
      femkit declares supplies that variable, that none does yet.
    What a kind supplies is its declaration's (`femkit/data/step_kinds.toml`). A body the step's physics
    holds reads no property, so none is said there (§ 6)."""
    assign = c.opened.layout.objects[ASSIGNMENT].keys
    by_axes: dict[tuple[str, str], list[str]] = {}
    for key, axis in data.axes.items():
        found = axes.target(c, part, key)
        if isinstance(found, axes.Varied) and found.how == "dataset" and found.address.part == k.part.address:
            by_axes.setdefault((found.address.path[-3], found.address.path[-1]), []).extend(
                map(str, axis.values or ()))
    anywhere = {v for kind in c.step_kinds.values() for v in _supplied(c, kind.supplies)}
    said: set[tuple[str, str, str]] = set()
    for name, step in data.steps.items():
        (step_physics, f), kind = formulation(c, step), c.step_kinds.get(step.kind)
        if f is None or kind is None:
            continue
        holds = physics.held(step_physics.conditions, f, k.groups, k.dimension)
        supplied = _supplied(c, kind.supplies)
        solves = say("the step {step} of {study} is a {kind} calculation, which {supplies}", step=name,
                     study=part.address.name, kind=spoken(step.kind),
                     supplies=say("supplies {variables}", variables=_variables(kind.supplies)) if kind.supplies
                     else say("supplies no variable"))
        for group, assigned in k.assign.items():
            m = material(c.opened, assigned.material) if assigned.material is not None else None
            held = datasets(c, m) if m is not None and group not in holds else {}
            for prop in f.properties if group not in holds else ():
                named = held.get(prop, {})
                taken = [assigned.datasets.get(prop) or (next(iter(named)) if len(named) == 1 else None),
                         *by_axes.get((group, prop), [])]
                at = (*assign, group, DATASETS, prop)
                for dataset in dict.fromkeys(d for d in taken if d in named):
                    answer = named[dataset]
                    of = say("the dataset {dataset} of {material}", dataset=dataset, material=assigned.material)
                    if answer.form != prop and (group, prop, dataset) not in said:
                        said.add((group, prop, dataset))
                        yield c.issue(k.part, *at, code="form-unconverted", label=dataset,
                                      choices=[d for d, a in named.items() if a.form == prop],
                                      sentence=say("{of} is held as the {form}, which femkit does not convert yet to "
                                                   "the {property} the study {study} reads: use a dataset of the "
                                                   "{property} itself", of=of, form=spoken(answer.form),
                                                   property=spoken(prop), study=part.address.name))
                    variable = varies_with(answer.data, c.dispersion)
                    if variable is not None and variable not in supplied:
                        why = say("{of} varies with the {variable}", of=of, variable=spoken(variable))
                        yet = say("") if variable in anywhere else \
                            say("; no step femkit has yet supplies the {variable}", variable=spoken(variable))
                    elif variable is None and not supplied and isinstance(answer.data, ValueDataset) \
                            and answer.data.range not in (None, "all"):
                        why = say("{of} is a value that holds only over its range, never at zero frequency", of=of)
                        yet = say("") if anywhere else say("; no step femkit has yet supplies a variable")
                    else:
                        continue
                    yield c.issue(k.part, *at, code="dataset-varies", label=dataset,
                                  choices=[d for d, a in named.items()
                                           if a.form == prop and _holds(c, a.data, supplied)],
                                  sentence=say("{solves}, and {why}: {would}{yet}", solves=solves, why=why,
                                               would=_would(kind.supplies, prop), yet=yet))


def _would(supplies: list[str], prop: str) -> Sentence:
    """What would hold under a step supplying ``supplies`` (materials.md § 6), a sentence's part."""
    if not supplies:
        return say("use a {value} of the {property} at zero frequency, its range {all}", value="value",
                   property=spoken(prop), all="all")
    return say("use a dataset of the {property} that varies with {variables}, or with none", property=spoken(prop),
               variables=_variables(supplies))


def _supplied(c: Checking, variables: list[str]) -> set[str]:
    """Every form of each variable in ``variables`` — the wavelength, the frequency and the photon
    energy each state one spectral position (materials.md § 2)."""
    return {form for v in variables if v in c.dispersion.variables for form in c.dispersion.forms(v)}


def _holds(c: Checking, dataset: Any, supplied: set[str]) -> bool:
    """Whether a dataset holds under a step supplying ``supplied``: it varies with one of them, or
    with none — and, under a step supplying none, it is a value whose range is `all` (§ 6)."""
    variable = varies_with(dataset, c.dispersion)
    if variable is not None:
        return variable in supplied
    return bool(supplied) or not isinstance(dataset, ValueDataset) or dataset.range == "all"


def _variables(variables: list[str]) -> list[Sentence]:
    """Variables in a sentence, a list's items: `the wavelength`, `the wavelength and the
    frequency`."""
    return [say("the {variable}", variable=spoken(v)) for v in variables]


# ------------------------------------------------------------------ the engines that can solve it

def mesh_given(contract: Component) -> bool:
    """Whether a case's mesh is the component's script's own, as its contract declares one: the
    route to the mesh of an engine it takes (geometry.md § 3; mesh.md § 3)."""
    return contract.outputs.mesh is not None


def solvers(c: Checking, study: door.ProjectPart) -> list[str] | None:
    """The engines that can solve ``study`` (models.md § 5.1): each engine with a route to its case's
    mesh — from the geometry, or from the mesh its component's script writes, where its contract
    declares one; an engine with no route to the script's own mesh makes none of it (definitions.md
    § 4) — by name; None where that cannot be told, its component not loading, its own finding. The
    one rule the workflow's prep reads."""
    holder = cites(c.opened, "component", study.data.component)
    if holder is None or not isinstance(holder.data, Component):
        return None
    return [engine for engine in sorted(c.engines)
            if mesh_route(c.engines[engine].route, mesh_given(holder.data)) is not None]


KEY = "models.study"   # the key the layout names this schema by (projects.md § 4)
REGISTERS = Registration(schemas={KEY: Study}, checks={KEY: check, physics.KEY: _levels}, keys={KEY: _stated})
