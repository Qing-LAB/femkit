"""Cases (models.md § 5.3): the component, the steps' physics, the materials' data, the mesh
recipe, the numerics, each engine's own options the study states, one point of the axes that make
cases, and its loop — the sets of every other axis's values — each resolved, every quantity in its
exact form and every other number as its exact text, a tool's own options as written. Each study's
cases are its own, in its own folder,
`cases/<study>/<id>/case.json`, where the door forms it, the ID the SHA-256 of the case's canonical
JSON, by which `study prep` of the same study knows a case it wrote already; nothing is shared or
compared between studies. `study prep` writes one for each point it lacks; it is refused while a
part the study uses, or an observables part, does not load, or `project check` has an error on one
the study uses, on one reading it or on a translator serving it (`stopping`).

`case.json` is a typed model, `Case`: its component, steps, mesh, numerics, point and loop each a
model of its own, and each engine's own options as written, which its writer (`build`) and every
reader — the workflow's, a stage's `stage.json`, the format page — read by its fields, never as a table by its keys' names. A part's value in a
case is the model of it in a case (`in_case`), derived from the part's own schema, so each of its
fields is declared once, there: every quantity an `Exact`, every other number its exact text,
every field written.

Which axes make cases is the one rule `axes.makes_cases` reads (models.md § 5.1); every other axis
is each case's loop. A case's parts are resolved at the first set of its loop; each set's table holds
each loop axis's value, each definition computed from it, and each value of the case's parts the
loop varies, by its key path in the case — so a case's part at any set is read from `case.json`
alone (`at_set`), and a case whose loop changed is a new case (models.md § 5.3).

What `study prep`'s first two steps decide is here, each a function of its own, which `makes`
runs in one for every other reader — the cases a study makes now (workflow.md § 7): its
definitions step — the study ready to make cases (`ready`) and every value resolved and validated
at every point of its sweep, the computed definitions computed (`values`, models.md § 3) — and its
cases step, each case built from them (`made`), with the words its plan says each case it writes in
(`described`). Every other reader takes a computed value as `study prep` keeps it, where it is kept
in sync: a case resting on one not at hand at its point waits for `study prep` (`Waits`), said in
one finding (`waiting`), never made from a value used silently.

A case holds each assigned group's material by its name in its library, never `GLOBAL/`, and the
data of each dataset it used, never where it was found (materials.md § 6): a case written before a
material's data changed is told by comparing what it holds with what its material holds now
(`held_now`, `now`) — shown by `case list`, and by the plan of `study prep` for each case it
writes in its place (`renewed`)."""

from __future__ import annotations

import types
from dataclasses import dataclass, field, replace
from decimal import Decimal
from fractions import Fraction
from typing import Annotated, Any, Iterable, Literal, Union, get_args, get_origin

from pydantic import BaseModel, ConfigDict, Field, create_model

from femkit.core import actions, persist
from femkit.core.operations import Context
from femkit.core.errors import Refusal, Refused, Unstated
from femkit.core.issues import Issue
from femkit.core.schema import LENGTH, QUANTITIES, Measure, Model, field_extras, key_path, names_in, parse_text
from femkit.core.sentence import Sentence, count, say, spoken
from femkit.core.units import Quantity, UnitError, Units
from femkit.geometry.component import Frame
from femkit.geometry.recipe import Recipe
from femkit.materials.assign import PROPERTY
from femkit.materials.material import FORMS
from femkit.models import axes, definitions, scripts, translators
from femkit.models.parts import (Contract, Parameterized, called, contract, datasets, material, quantities,
                                 table)
from femkit.models.physics import Physics
from femkit.models.study import (EngineOptions, Numerics, PhysicsStep, Study, cites, reads, readers, unloaded_readers,
                                  used)
from femkit.projects import door, names, state
from femkit.projects.addresses import Address
from femkit.projects.checking import DEFINITION, Checking
from femkit.projects.schemas import UNLOADABLE, PartFile, ToolOptions


# ------------------------------------------------------------------ the exact form

class Exact(Model):
    """A quantity as a case holds it (models.md § 5.3): its exact value in its dimension's
    canonical units, and that dimension (core.md § 11), so two spellings of one value are one."""

    value: str = Field(description="its exact value in its dimension's canonical units: a whole number, or `p/q`")
    dimension: dict[str, int] = Field(description="its dimension: each base quantity by its name, with its power; "
                                                  "none for a plain number")


def exact(q: Quantity | list) -> Exact | list:
    """A quantity as a case holds it: its exact value in canonical units, and its dimension — each
    of a point's, a line's or a range's, a list of them."""
    if isinstance(q, list):
        return [exact(each) for each in q]
    return Exact(value=str(q.value), dimension=dict(q.dimension))


def quantity(held: Any) -> Quantity | None:
    """A value as a case holds it, read back (models.md § 5.3): an `Exact`, as the exact quantity it
    is in canonical units; None for any other value — a number's exact text, a name. The one reader
    of a case's quantities, the inverse of `exact`."""
    if not isinstance(held, Exact):
        return None
    return Quantity(Fraction(held.value), tuple(sorted(held.dimension.items())))


def plain(tree: Any) -> Any:
    """Every number in one form, its exact text: `-1`, `-1.0` and a degree of `2` alike."""
    if isinstance(tree, dict):
        return {k: plain(v) for k, v in tree.items()}
    if isinstance(tree, (list, tuple)):
        return [plain(v) for v in tree]
    if isinstance(tree, (int, Decimal, Fraction)) and not isinstance(tree, bool):
        return str(Fraction(tree))
    return tree


# ------------------------------------------------------------------ a part's value in a case

class _Parameters(Model):
    """A model in a case whose keys beyond its fields are the parameters its kind lists, each an
    `Exact` (`Parameterized`)."""

    model_config = ConfigDict(extra="allow", frozen=True)
    __pydantic_extra__: dict[str, Exact] = Field(init=False)


#: Each part's model in a case, by the part's model: one each (`in_case`).
_IN_CASE: dict[type[BaseModel], type[Model]] = {}

#: What a field of a part keeps in its model in a case, beside its description: where it is
#: documented, and what it names (core.md § 2).
_KEPT = ("doc", "ref")


def in_case(model: type[BaseModel], **fields: Any) -> type[Model]:
    """The model of a part's value as a case holds it (`content`; models.md § 5.3), named
    `Case<its name>`, derived from the part's own, so every field it holds is declared there alone:
    each field but its file's shape (`PartFile`), required, since a case writes every default; a
    quantity of a kind read as one (`QUANTITIES`) an `Exact` — a range's a list of them — beside
    any closed value the field allows; every other number its exact text; a model, its own model in
    a case; a table's values and a list's items, theirs; each parameter a
    declaration lists for its kind (`Parameterized`), an `Exact`; each tool's own options
    (`ToolOptions`), as written. Its fields keep their
    descriptions, their `doc` and their `ref`. ``fields``, each `(annotation, Field(...))`, are the
    fields a case states in place of the part's — a physics' `meaning`, for the case's frame
    alone — given where the model in a case is declared, once: one model in a case per part's."""
    if model in _IN_CASE:
        if fields:
            raise TypeError(f"the model of {model.__name__} in a case is declared already")
        return _IN_CASE[model]
    own = PartFile.model_fields if issubclass(model, PartFile) else {}
    made: dict[str, Any] = {}
    for name, f in model.model_fields.items():
        if name in own:
            continue
        kind = field_extras(f).get("quantity")
        kept = {k: v for k, v in field_extras(f).items() if k in _KEPT}
        made[name] = (_in_case(f.annotation, kind is not None and QUANTITIES[kind].reads == "quantity"),
                      Field(alias=f.alias, description=f.description, json_schema_extra=kept or None))
    listed, tools = issubclass(model, Parameterized), issubclass(model, ToolOptions)
    doc = " ".join((model.__doc__ or "").split())
    _IN_CASE[model] = create_model(
        f"Case{model.__name__}", __base__=_Parameters if listed else ToolOptions if tools else Model,
        __module__=__name__, **{**made, **fields},
        __doc__=f"{doc} As a case holds it (models.md § 5.3): every quantity exact, every other number its exact "
                "text, every field written" + ("; each key beyond its fields a parameter its kind lists, an "
                                               "`Exact`." if listed else "; each tool's own options as written."
                                               if tools else "."))
    return _IN_CASE[model]


def _in_case(annotation: Any, measured: bool) -> Any:
    """What a value of ``annotation`` is in a case (`in_case`), ``measured`` where its field is a
    quantity read as one."""
    origin, args = get_origin(annotation), get_args(annotation)
    if origin is Annotated:
        return _in_case(args[0], measured)
    if origin in (Union, types.UnionType):
        return Union[tuple(dict.fromkeys(_in_case(a, measured) for a in args))]
    if origin is Literal:
        return Literal[tuple(dict.fromkeys(plain(v) for v in args))]
    if origin is dict:
        return dict[args[0], _in_case(args[1], measured)]
    if origin in (list, tuple):
        return list[_in_case(args[0], measured)]
    if annotation is type(None):
        return annotation
    if measured:
        return _measured(annotation.__pydantic_generic_metadata__["args"][0]) \
            if isinstance(annotation, type) and issubclass(annotation, Measure) else Exact
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return in_case(annotation)
    return str if annotation in (int, Decimal, Fraction) else annotation


def _measured(value: Any) -> Any:
    """What a `{value, unit}` of numbers ``value`` is in a case: an `Exact`; for a list of them — a
    range — a list of those."""
    return list[_measured(get_args(value)[0])] if get_origin(value) is list else Exact


#: The models in a case of the parts a case holds (models.md § 5.3): the component's frame, the mesh
#: recipe, the numerics, a step and its physics, and each form of a dataset.
CaseFrame = in_case(Frame)
CaseRecipe = in_case(Recipe)
CaseNumerics = in_case(Numerics)
CasePhysics = in_case(Physics, meaning=(str | None, Field(
    description="what the component's dimension means for its formulation, as the physics states it for that "
                "dimension alone; none where it states none", json_schema_extra={"doc": "models.md § 3"})))
CaseStep = in_case(PhysicsStep, physics=(CasePhysics, Field(
    description="the physics it solves, resolved: every condition's and source's parameters exact")))
CaseData = Union[tuple(in_case(form) for form in FORMS.values())]


class Drawing(Model):
    """The component as its geometry script draws it, in a case (models.md § 5.3): all of the
    case's component but its assignment — what a geometry stage is made from of it (workflow.md
    § 4)."""

    frame: CaseFrame = Field(description="its frame: its dimension and its unit, and, for an axisymmetric physics, "
                                         "the axis it is revolved about", json_schema_extra={"doc": "geometry.md § 3"})
    inputs: dict[str, Exact] = Field(description="the value of each definition its script reads, by the "
                                                 "definition's name, as femkit's static reader finds its reads",
                                     json_schema_extra={"doc": "translation.md § 9"})
    files: dict[str, str] = Field(description="each of its files — its script's among them — by its name, with its "
                                              "SHA-256")
    groups: dict[str, str] = Field(description="each group it promises, with its dimension")


class CaseDataset(Model):
    """One property's dataset in a case (materials.md § 6): its name in its material, and its data,
    worked out for the case — never where it was found."""

    dataset: str = Field(description="the dataset, by its name in its material")
    data: CaseData = Field(description="its data: a value, a table or a dispersion model, every quantity exact",
                           json_schema_extra={"doc": "materials.md § 3"})


class CaseAssignment(Model):
    """One group's material in a case (materials.md §§ 4, 6): by its name in its library, never
    `GLOBAL/`, so one material written either way is one case, with the dataset of every property
    the steps' physics read."""

    material: str = Field(description="the material, by its name in its library")
    properties: dict[str, CaseDataset] = Field(description="each property the steps' physics read, by its name in "
                                                           "the property list: the dataset the case uses")


class CaseComponent(Drawing):
    """The component in a case (models.md § 5.3): its frame, the values its script reads, as femkit's
    static reader finds its reads, each of its files with its SHA-256 — its script's among them — its promised groups,
    and each assigned group's material with the dataset of every property the steps' physics
    read."""

    assign: dict[str, CaseAssignment] = Field(description="each assigned group's material, by the group")

    def drawing(self) -> Drawing:
        """All of it but its assignment, as its script draws it (`Drawing`)."""
        return Drawing(**{name: getattr(self, name) for name in Drawing.model_fields})


#: The shape `case.json` is written in (models.md § 2): a case of another reads as one whose file does
#: not load.
SHAPE = 4

#: A value a set's table holds (models.md § 5.3): a quantity exact; a name, or a number's exact text,
#: as itself; none; or a list of them, a value of the case's parts held whole.
SetValue = Union[Exact, str, None, list[Any]]
#: The parts of a case its loop may vary, each by its key path's first key (`at_set`).
PARTS = ("component", "steps", "mesh", "numerics")


class Case(Model):
    """`cases/<study>/<id>/case.json` (models.md § 5.3): one resolved case of one study, every quantity
    `{"value": "<p/q>", "dimension": {"<base>": <power>}}` in its dimension's canonical units and
    every other number its exact text."""

    schema_: Literal[SHAPE] = Field(alias="schema", description="the shape this file is written in, raised when it "
                                                                "changes")
    component: CaseComponent = Field(description="the component: what its script draws, and each assigned group's "
                                                  "material")
    steps: dict[str, CaseStep] = Field(description="each step by its name: its kind, its physics resolved — the "
                                                   "meaning of the component's dimension alone — and what it takes")
    mesh: CaseRecipe = Field(description="the mesh recipe, resolved, every default written",
                             json_schema_extra={"doc": "mesh.md § 1"})
    numerics: CaseNumerics = Field(description="the numerics, every default written")
    options: dict[str, EngineOptions] = Field(description="each engine's own options the study states under the "
                                                         "engine's name, as written; none where it states none",
                                              json_schema_extra={"doc": "models.md § 5.1"})
    point: dict[str, Exact | str] = Field(description="each address of an axis that makes cases, and its value: a "
                                                      "quantity exact; a dataset's name, or a plain number's exact "
                                                      "text, as itself")
    loop: list[dict[str, SetValue]] = Field(description="its sets, in their order: each a table of each loop axis's "
                                                        "address to its value, each definition computed from it by "
                                                        "its address, and each value of its parts the loop varies, by "
                                                        "its key path in the case; none where every axis makes cases",
                                            json_schema_extra={"doc": "models.md § 5.3"})


def geometry_order(case: Case) -> int:
    """The geometry order of a case's mesh recipe, a whole number, from the exact text the case holds
    it as (mesh.md § 1): what the mesh stage is handed, and the solve where the recipe makes its
    mesh (translation.md § 4)."""
    return int(Fraction(case.mesh.order))


def case_id(case: Case) -> str:
    """A case's ID: the SHA-256 of its canonical JSON — keys sorted, no whitespace, UTF-8
    (models.md § 5.3)."""
    return persist.canonical_sha256(_json(case))


#: How many hexadecimal digits of an ID a person reads where the whole would crowd a line (`short`).
SHORT = 12


def short(id: str) -> str:
    """An ID — a case's, or a stage's, each a SHA-256 — as a person reads it where the whole would
    crowd a line: a table's cell, a box's label, a plan's step: its first `SHORT` hexadecimal
    digits (models.md § 5.3)."""
    return id[:SHORT]


def _json(case: Case) -> dict:
    """``case`` as its file holds it."""
    return case.model_dump(mode="json", by_alias=True)


class Waits(Exception):
    """A case's value resting on computed definitions whose values are not at hand at its point —
    not kept in sync (models.md § 3): their names."""

    def __init__(self, waited_on: Any):
        super().__init__(", ".join(waited_on))
        self.names = tuple(waited_on)


def content(value: BaseModel, definition_values: dict[str, Quantity], units: Units, where: Address,
            waits: frozenset[str] = frozenset(), **stated: Any) -> Model:
    """A part's value as a case holds it, its model in a case (`in_case`): every field, defaults
    too; each quantity its schema writes in its exact form — read with the case's definitions
    where its kind may cite one, alone where it names none (core.md §§ 2, 11) — a unit's text as
    written; every other number its exact text; ``stated``, the fields its model in a case states
    in place of the part's. A part's file shape is its own, never the case's. A tool's own options
    (`ToolOptions`) as written, each value its own type. One naming a definition of ``waits`` is not
    made: `Waits`, naming it."""
    own = value.options if isinstance(value, ToolOptions) else {}
    tree = plain(value.model_dump(mode="python", by_alias=True, exclude=set(own)))
    for at, kind, written in quantities(value):
        if QUANTITIES[kind].reads == "unit":
            continue
        node = tree
        for key in at[:-1]:
            node = node[key]
        node[at[-1]] = exact(_read(written, definition_values if QUANTITIES[kind].cites else None, units,
                                   Address(where.kind, where.name, tuple(map(str, at))), waits))
    for name, f in (PartFile.model_fields.items() if isinstance(value, PartFile) else ()):
        tree.pop(f.alias or name)
    return in_case(type(value)).model_validate({**tree, **own, **stated})


def _read(given: Any, definition_values: dict[str, Quantity] | None, units: Units, where: Address,
          waits: frozenset[str] = frozenset()) -> Any:
    """A value written in the one quantity form, exactly, by the units' one reader — with
    ``definition_values``, a definition's name, as the field's whole value; one naming a definition of
    ``waits``, `Waits`."""
    waiting = [n for n in names_in(given) if n in waits] if definition_values is not None else []
    if waiting:
        raise Waits(waiting)
    try:
        return units.measure(given, definition_values)
    except UnitError as exc:
        raise Refused(say("{where} does not read at this point: {why}", where=str(where), why=exc.sentence),
                      code="bad-quantity", subject=str(where)) from None


# ------------------------------------------------------------------ one case

def build(c: Checking, study: door.ProjectPart, point: dict[str, Any], applied: axes.Applied) -> Case:
    """The case ``study`` makes at ``point`` (models.md § 5.3) — every axis's value — its axis point
    applied, every value resolved at it, ``applied``; its point every axis's, its loop none, until
    `made` sorts them; `Waits` where a value rests on a computed definition not at hand there."""
    data: Study = study.data
    definition_values, units, waits = applied.definitions, c.units, applied.waits
    holder = cites(c.opened, "component", data.component)
    k = contract(c.opened, holder)
    steps, read = {}, []
    for name, step in data.steps.items():
        p = cites(c.opened, "physics", step.physics, type(step))
        physics, f = p.data, c.formulations[p.data.formulation]
        read.append((physics, f))
        steps[name] = content(step, definition_values, units, study.address, waits, physics=content(
            physics, definition_values, units, p.address, waits, meaning=physics.meaning.get(str(k.dimension))))
    recipe = cites(c.opened, "mesh", data.mesh)
    changed = applied.parts.get(str(study.address))
    return Case(schema=SHAPE, component=_component(c, k, applied, read),
                steps=steps,
                mesh=content(applied.parts.get(str(recipe.address), recipe.data), definition_values, units, recipe.address, waits),
                numerics=content((changed or data).numerics, definition_values, units, study.address, waits),
                options=data.options,
                point={key: _value(c, study, key, value, applied) for key, value in point.items()}, loop=[])


def _value(c: Checking, study: door.ProjectPart, key: str, value: Any, applied: axes.Applied) -> Exact | str:
    """An axis's value as a case holds it: a quantity in its exact form — a definition's in SI,
    exactly; a name or a number as its exact text."""
    found = axes.target(c, study, key)
    if found.how == "definition":
        return exact(applied.definitions[found.address.path[-1]])
    kind = QUANTITIES.get(found.quantity) if found.quantity is not None else None
    if kind is not None and kind.reads != "unit":
        return exact(_read(value, None, c.units, found.address, applied.waits))
    return plain(value)


def _component(c: Checking, k: Contract, applied: axes.Applied, read: list[tuple[Physics, Any]]) -> CaseComponent:
    """The component as a case holds it: its frame, its inputs' values, its files' digests, its
    groups, and each assigned group's material — the project's own, or the global library's, as its
    name finds it (materials.md § 4) — by its name in its library, never `GLOBAL/`, so one material
    written either way is one case, with the dataset of every property the steps' physics, ``read``,
    each with its formulation, read in its group (§ 6; `study.reads`) — none in a body a physics
    holds, so a change to that material's data makes no new case — never where it was found; a
    dataset its assignment leaves to choose among several is unstated. A material found nowhere, or
    that does not load, has refused the cases already: the component's finding, or its own
    (`makes`); one held under an equivalent form is refused, `Refused`, until a case converts it
    (plan § 4, M9) — `project check` has said so at the assignment (`study.py`)."""
    where = k.part.address
    inputs = {}
    lengths = [n for n, q in applied.definitions.items() if q.dimension == LENGTH]
    for name in scripts.definitions_read(k.inputs, c.opened.layout.defs.tables, lengths):
        if name in applied.waits:
            raise Waits([name])
        if name not in applied.definitions:
            raise Unstated(say("{where} reads the definition {name}, whose value is not at hand at this point",
                               where=str(where), name=name),
                           code="definition-unresolved",
                           subject=str(Address(where.kind, where.name, file=c.opened.layout.script(where.kind))))
        inputs[name] = exact(applied.definitions[name])
    assign = {}
    for group, assigned in k.assign.items():
        held = material(c.opened, assigned.material)
        sets, properties = datasets(c, held), {}
        for prop in reads(read, k, group):
            named = sets.get(prop, {})
            chosen = applied.datasets.get((group, prop)) or assigned.datasets.get(prop) or (
                next(iter(named)) if len(named) == 1 else None)
            if chosen not in named:
                raise Unstated(say("{group}'s material {material} holds {sets} for {property}: name one in the "
                                   "assignment's {datasets}", group=group, material=assigned.material,
                                   sets=list(named) or say("no dataset"), property=prop, datasets="datasets"),
                               code="dataset-unstated", subject=f"{where}:assign.{group}.datasets.{prop}")
            if named[chosen].form != prop:
                raise Refused(say("{group}'s dataset {dataset} is held as {form}, which femkit does not convert yet to "
                                  "the {property} read: use a dataset of the {property} itself", group=group,
                                  dataset=chosen, form=named[chosen].form, property=prop),
                              code="form-unconverted", subject=f"{where}:assign.{group}.datasets.{prop}")
            properties[prop] = CaseDataset(dataset=chosen, data=content(named[chosen].data, applied.definitions,
                                                                        c.units, held.address))
        assign[group] = CaseAssignment(material=names.bare(held.address.name), properties=properties)
    return CaseComponent(frame=content(k.frame, applied.definitions, c.units, where), inputs=inputs,
                         files={h.name: h.sha256 for h in c.opened.held_by(where).values()},
                         groups={g: str(d) for g, d in k.groups.items()}, assign=assign)


# ------------------------------------------------------------------ a study's cases

@dataclass(frozen=True)
class MadeSet:
    """One set of a case's loop (models.md § 5.3; jobs.md § 5.6): its name, by its values (`axes.label`)
    — none for a case with no loop, which is one set; its loop axes' values as the study writes them;
    the case at it (`at_set`); and every definition's value there as a function reads it."""

    name: str | None
    point: dict[str, Any]
    case: Case
    definitions: dict[str, definitions.Plain] = field(default_factory=dict)
    exact: dict[str, Quantity] = field(default_factory=dict)       # each real definition there, exactly, in SI


@dataclass(frozen=True)
class MadeCase:
    """One case a study makes: its ID, its point as the study writes it — the axes that make cases —
    the case, every definition's value at its first set as a function reads it — a plain number of
    its declared type, in SI: what an observable taking a definition is handed (models.md § 5.2),
    never a part of the case — and each set of its loop, one where it has none."""

    id: str
    point: dict[str, Any]
    case: Case
    definitions: dict[str, definitions.Plain] = field(default_factory=dict)
    sets: tuple[MadeSet, ...] = ()
    dims: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = ()   # each dimension of its loop, in order: its
    #   name, and each coordinate on it by its name with the axis it is (models.md § 10.1)


@dataclass(frozen=True)
class Valued:
    """One point of a study's sweep — every axis — as the study writes it, every value resolved at
    it, and every definition's value there as a function reads it; or, ``axis``, the computed axis
    whose values are not at hand, for which every point waits."""

    point: dict[str, Any]
    applied: axes.Applied
    plain: dict[str, definitions.Plain] = field(default_factory=dict)
    axis: str | None = None


def makes(ctx: Context, c: Checking, study: door.ProjectPart, issues: list[Issue], source: definitions.Values
          ) -> tuple[list[MadeCase], list[Valued]]:
    """Every case ``study`` makes, one per axis point — two spellings of one point are one case
    (models.md § 5.3) — as `study prep`'s first two steps decide them (`ready`, `values`,
    `made`), the computed definitions taken from ``source``; refused as they refuse. Beside them,
    each point whose case waits for a computed value not at hand there."""
    ready(ctx, c, study, issues)
    return made(c, study, values(c, study, source))


def readable(ctx: Context, c: Checking, study: door.ProjectPart) -> door.ProjectPart:
    """``study``, loaded; refused, `unloadable`, where its file does not load (`door.loaded`), its
    next step `project check`, as the project folder's state allows it (`projects.state.checking`)."""
    return door.loaded(c.opened, study, state.checking(ctx, c.opened.project.root, c.opened.layout,
                                                            c.opened.project, c.opened))


#: The code of the refusal of a study while an error stands on it, on a part it uses, on one reading it or
#: on a translator serving it (projects.md § 8).
HAS_FINDINGS = "has-findings"


def _findings(c: Checking, study: door.ProjectPart, errors: list[Issue], again: tuple[actions.Action, ...]) -> None:
    """Refused, `has-findings`, naming the part the first of ``errors`` counts for, while any stands —
    every finding it rests on carried, shown before its sentence (core.md § 9). Its sentence is the
    one line a study's card shows of why `study prep` cannot make its cases: where that part is one
    the study uses, one reading it (`readers`), or a translator serving it (`translators.serving`), it
    names that part, whose own card holds the error (projects.md § 8)."""
    if errors:
        first = c.opened.owner(errors[0].subject)
        how = _how(c.opened, first, study)
        said = (say("{study} has errors to fix", study=called(study.address)) if first is study
                else say("{study} is read by {part}, which has a problem", study=called(study.address),
                         part=called(first.address)) if how == READS
                else say("{study} is read through {part}, which has a problem", study=called(study.address),
                         part=called(first.address)) if how == SERVES
                else say("{study} uses {part}, which has a problem", study=called(study.address),
                         part=called(first.address)))
        raise Refused(said, again, code=HAS_FINDINGS, subject=str(first.address), issues=errors)


def on_its_card(c: Checking, study: door.ProjectPart, refused: Refusal) -> Sentence:
    """Why `study prep` cannot make ``study``'s cases, as its card says it in one line (projects.md
    § 8): a part it uses, one reading it (`readers`) or a translator serving it (`translators.serving`)
    that has an error, or a part that does not load, named by its kind and its name, as a card names a
    part — `uses the physics `electrostatics`, which has a problem`, `is read by the observables
    `layer_energies`, which has a problem`, `is read through the translator `along_line`, which has a
    problem`, `the physics `electrostatics` does not load` — the command line's refusal naming it by its
    address, which a command takes back; its own error said of it; any other reason as its refusal
    says it."""
    part = c.opened.parts.get(refused.subject or "")
    if part is study and refused.code == HAS_FINDINGS:
        return say("it has errors to fix")
    if part is None or part.address.name is None or refused.code not in (HAS_FINDINGS, UNLOADABLE):
        return refused.sentence
    if part.data is None:
        return say("the {kind} {name} does not load", kind=spoken(part.address.kind), name=part.address.name)
    how = _how(c.opened, part, study)
    if how == READS:
        return say("is read by the {kind} {name}, which has a problem", kind=spoken(part.address.kind),
                   name=part.address.name)
    if how == SERVES:
        return say("is read through the {kind} {name}, which has a problem", kind=spoken(part.address.kind),
                   name=part.address.name)
    return say("uses the {kind} {name}, which has a problem", kind=spoken(part.address.kind), name=part.address.name)


#: How a part stops a study (`stopping`): the study uses it; it reads the study; it is a translator
#: serving the study; it reads studies and its file does not load.
USES, READS, SERVES, UNLOADED = "uses", "reads", "serves", "unloaded"


def stopping(opened: door.Opened, study: door.ProjectPart) -> list[tuple[str, door.ProjectPart]]:
    """The parts whose error, or file not loading, stops ``study`` (models.md §§ 5.2, 5.3; projects.md
    § 8; workflow.md § 2.4), each with how it does (`USES`, …), in this order: those it uses (`used`),
    each observables part reading it (`readers`), each translator of the project's serving it
    (`translators.serving`), and each part reading studies that does not load, whose studies cannot be
    told (`unloaded_readers`). Any other part is named by the studies that use it, so one that does
    not load stops those studies alone; a translator that does not load gives no form, so the part
    taking what it would give has an error of its own. The one list `broken`, `ready`, the words a
    refusal says a part in and prep's basis all read."""
    return [*((USES, p) for _, p in used(opened, study)), *((READS, p) for p in readers(opened, study)),
            *((SERVES, t) for t in translators.serving(opened, study)),
            *((UNLOADED, p) for p in unloaded_readers(opened))]


def _how(opened: door.Opened, part: door.ProjectPart, study: door.ProjectPart) -> str | None:
    """How ``part`` stops ``study``, as `stopping` finds it, so a sentence names the part by it."""
    return next((how for how, p in stopping(opened, study) if p.address == part.address), None)


def broken(c: Checking, study: door.ProjectPart, issues: list[Issue]) -> list[Issue]:
    """The errors on the parts that stop ``study`` (`stopping`), each part's by the one predicate
    (`projects.state.errors`) — a file that does not load has one, the door's finding — each once:
    what puts the study in its state `uses_errors` and refuses its prep (projects.md § 8)."""
    found = {id(i): i for _, p in stopping(c.opened, study) for i in state.errors(c.opened, p, issues)}
    return list(found.values())


def ready(ctx: Context, c: Checking, study: door.ProjectPart, issues: list[Issue]) -> None:
    """Refused, naming the part, while a part that stops ``study`` (`stopping`) does not load, while
    ``study`` or one of those parts has an error (`broken`) — by the one predicate
    (`projects.state.errors`); a warning or a note stops nothing — and while the project file does not
    name the study or its component: inert, never made into a case (models.md §§ 5.2, 5.3; projects.md
    §§ 3, 8)."""
    again = tuple(state.checking(ctx, c.opened.project.root, c.opened.layout, c.opened.project, c.opened))
    for _, p in stopping(c.opened, study):
        door.loaded(c.opened, p, again)
    counted = {id(i) for i in (*state.errors(c.opened, study, issues), *broken(c, study, issues))}
    _findings(c, study, [i for i in issues if id(i) in counted], again)
    project = c.opened.parts[c.opened.layout.project_kind].data
    component = field_extras(Study.model_fields["component"])["ref"]
    for kind, name, named in ((study.address.kind, study.address.name, project.studies),
                              (component, study.data.component, project.components)):
        if name not in named:
            raise Refused(say("the project file does not list the {kind} {name}, so `study prep` makes no case of it",
                              kind=spoken(kind), name=name), again, code="not-named", subject=str(Address(kind, name)))


def values(c: Checking, study: door.ProjectPart, source: definitions.Values) -> list[Valued]:
    """Every point of ``study``'s sweep, in its order, with every value resolved at it — the
    constants an axis sets put in place, and each computed definition as ``source`` gives it for
    that set of constants, computed in `model_prep` or as kept (models.md § 3) — what `study
    prep`'s definitions step decides (workflow.md § 7). A computed definition ``source`` holds
    no value of at a point waits there."""
    d = source.d
    given = axes.given_values(c, study, source.axis)
    if isinstance(given, str):                 # a computed axis's values not at hand: every point waits
        return [Valued({}, axes.Applied({}, {}, {}), axis=given)]
    points = axes.points(study, given)
    applied = [axes.apply(c, study, point) for point in points]
    computed = source.at([d.constants(a.constants) for a in applied])
    out = []
    for point, a, got in zip(points, applied, computed):
        known = {**d.exact, **a.constants, **(definitions.quantities(d, got) if got is not None else {})}
        out.append(Valued(point, replace(a, definitions=known, waits=frozenset(d.order) if got is None
                                         else frozenset()), {**d.constants(a.constants), **(got or {})}))
    return out


def made(c: Checking, study: door.ProjectPart, valued: list[Valued]) -> tuple[list[MadeCase], list[Valued]]:
    """Every case ``study`` makes — one per point of the axes that make cases (`axes.makes_cases`),
    each with its loop, the sets of every other axis's values, in the cases' order; two spellings of
    one point are one case, and of one set one set (models.md §§ 5.1, 5.3) — what `study prep`'s
    cases step decides (workflow.md § 7); and each point whose case rests on a computed definition
    not at hand there, which waits, with every other point of its case."""
    dims = axes.loop(c, study)
    looping = [a for _, coordinates in dims for _, a in coordinates]
    making = [a for unit in axes.crossed(study) for a in unit if a not in looping]
    groups: dict[str, list[tuple[Valued, Case]]] = {}
    held_back: dict[str, list[Valued]] = {}
    waiting: list[Valued] = []

    def grouped(v: Valued) -> str:
        """The key of the case a point is a set of: its values of the axes that make cases, exactly."""
        held = {k: _value(c, study, k, v.point[k], v.applied) for k in making}
        return persist.canonical_sha256({k: x.model_dump(mode="json") if isinstance(x, Exact) else x
                                         for k, x in held.items()})

    for v in valued:
        if v.axis is not None:
            waiting.append(v)
            continue
        try:
            case = build(c, study, v.point, v.applied)
        except Waits as exc:
            v = replace(v, applied=replace(v.applied, waits=frozenset(exc.names)))
            held_back.setdefault(grouped(v), []).append(v)
            continue
        groups.setdefault(grouped(v), []).append((v, case))
    found: dict[str, MadeCase] = {}
    for key, members in groups.items():
        if key in held_back:                  # a set of its loop waits: so does the case
            waiting += [v for v, _ in members] + held_back.pop(key)
            continue
        case = _looped(c, study, members, making, looping)
        found.setdefault(case_id(case[0]), MadeCase(case_id(case[0]), {k: members[0][0].point[k] for k in making},
                                                    case[0], dict(members[0][0].plain), case[1],
                                                    dims if case[0].loop else ()))
    waiting += [v for held in held_back.values() for v in held]
    return list(found.values()), waiting


def _looped(c: Checking, study: door.ProjectPart, members: list[tuple[Valued, Case]], making: list[str],
            looping: list[str]) -> tuple[Case, tuple[MadeSet, ...]]:
    """One case, from every point of its loop (``members``, in order): its parts at its first set,
    its point the axes that make cases, and its loop — each distinct set once, in order — each set's
    table holding each loop axis's value, each definition computed from it, and each value of its
    parts the loop varies (models.md § 5.3); with each set, made (`MadeSet`)."""
    first = members[0][1]
    point = {k: first.point[k] for k in making}
    if not looping:
        case = first.model_copy(update={"point": point, "loop": []})
        return case, (MadeSet(None, {}, case, dict(members[0][0].plain), dict(members[0][0].applied.definitions)),)
    distinct: dict[str, tuple[Valued, Case]] = {}
    for v, built in members:
        distinct.setdefault(persist.canonical_sha256(_json(built)["point"]), (v, built))
    held = list(distinct.values())
    leaves = [_leaves({k: _json(built)[k] for k in PARTS}) for _, built in held]
    varied = sorted({k for one in leaves for k in one if any(other.get(k) != one.get(k) for other in leaves)})
    loop_definitions = {axes.target(c, study, a).address.path[-1] for a in looping
                        if axes.target(c, study, a).how == "definition"}
    resting = [n for n, read in c.reads.items() if set(read) & loop_definitions]
    project = str(c.opened.layout.project_kind)
    table = c.opened.layout.objects[DEFINITION].keys
    loop = []
    for (v, built), one in zip(held, leaves):
        row: dict[str, Any] = {a: _json(built)["point"][a] for a in looping}
        row |= {str(Address(project, None, (*table, n))): exact(v.applied.definitions[n]).model_dump(mode="json")
                for n in resting if n in v.applied.definitions}
        row |= {k: one.get(k) for k in varied}
        loop.append(row)
    case = Case.model_validate({**_json(first), "point": {k: _json(first)["point"][k] for k in making}, "loop": loop})
    return case, tuple(MadeSet(axes.label(c, study, {a: v.point[a] for a in looping}),
                               {a: v.point[a] for a in looping}, at_set(case, n), dict(v.plain),
                               dict(v.applied.definitions))
                       for n, (v, _) in enumerate(held))


def _leaves(tree: Any, at: tuple[str, ...] = ()) -> dict[str, Any]:
    """Every value of a case's parts as its file holds them, by its key path (`key_path`): a table's
    each key in turn; a quantity's exact form, a list and any other value whole."""
    if isinstance(tree, dict) and set(tree) != {"value", "dimension"}:
        return {k: v for key, inner in tree.items() for k, v in _leaves(inner, (*at, str(key))).items()}
    return {key_path(at): tree}


def at_set(case: Case, n: int) -> Case:
    """``case`` at the ``n``-th set of its loop (models.md § 5.3): each value of its parts the set's
    table holds, by its key path, put in place — read from `case.json` alone; the case itself where it
    has no loop."""
    if not case.loop:
        return case
    tree = _json(case)
    for key, value in case.loop[n].items():
        path = _path(key)
        if path is None:
            continue                         # a loop axis's or a definition's address
        node = tree
        for step in path[:-1]:
            node = node[step]
        node[path[-1]] = value.model_dump(mode="json") if isinstance(value, Exact) else value
    return Case.model_validate(tree)


def _path(key: str) -> tuple[str, ...] | None:
    """A key path of a case's parts, as `key_path` writes it, read back as a dotted key by the core's
    one TOML reader (`schema.parse_text`, core.md § 2); None for a key no part's path is — an
    address."""
    if not any(key.startswith(f"{part}.") for part in PARTS):
        return None
    held, path = parse_text(f"{key} = 0", key), []
    while isinstance(held, dict):
        (step, held), = held.items()
        path.append(step)
    return tuple(path)


def waiting(c: Checking, study: door.ProjectPart, waits: list[Valued]) -> Issue | None:
    """What the cases of ``study`` that wait say (models.md § 3; workflow.md § 3): one finding,
    `not-kept`, at the first computed definition they rest on — or the axis whose function computes
    their values — naming how many points wait and on what — their values computed and kept by `study
    prep`; none where none waits."""
    if not waits:
        return None
    axis = next((w.axis for w in waits if w.axis is not None), None)
    if axis is not None:
        return door.finding(c.opened, Address(study.address.kind, study.address.name,
                                              (*c.opened.layout.objects[axes.AXIS].keys, axis, "function")),
                            code="not-kept", severity="info",
                            sentence=say("the cases of {study} take the values of {axis} from {function}, computed by "
                                         "{file}: their stages wait until `study prep` computes them",
                                         study=called(study.address), axis=axis,
                                         function=study.data.axes[axis].function, file=c.opened.layout.script(c.opened.layout.project_kind)))
    waited_on = sorted({n for v in waits for n in v.applied.waits})
    kind = c.opened.layout.project_kind
    keys = c.opened.layout.objects[DEFINITION].keys
    return door.finding(c.opened, Address(kind, None, (*keys, waited_on[0])), code="not-kept", severity="info",
                        sentence=say("the cases of {study} at {points} rest on {names}, computed by {file}: their "
                                     "stages wait until `study prep` computes them", study=called(study.address),
                                     points=say(count(len(waits), "point")), names=waited_on, file=c.opened.layout.script(c.opened.layout.project_kind)))


# ------------------------------------------------------------------ the cases written

def written(opened: door.Opened) -> dict[str, dict[str, Case | str]]:
    """Every case written in the project, by its study, then by its ID: its `case.json` as loaded,
    or why it does not load."""
    found: dict[str, dict[str, Case | str]] = {}
    for study, held in door.cases(opened).items():
        for case, f in held.items():
            got = door.read_record(opened, f, Case)      # the one reader of a file femkit writes (core.md § 4)
            found.setdefault(study, {})[case] = got.value if got.reads else \
                str(got.problem) if got.problem else "there is no such file"     # a row's why, its text
    return found


def write(opened: door.Opened, study: str, made: MadeCase) -> None:
    """``made``'s `case.json`, in its folder named by its ID, in its study's."""
    door.write_output(opened, door.case_file(opened, study, made.id), _json(made.case))


#: A case's point where its study has no axis, as every command says it.
NO_AXIS = "no axis"


def at_point(point: dict[str, Any]) -> str:
    """Every value of a case's point, as the study writes it — `mesh:uniform:size = 0.1 m` — or, for
    a study with no axis, `no axis`: how every command says a case's point (models.md § 5.3)."""
    return ", ".join(f"{k} = {as_written(v)}" for k, v in point.items()) or NO_AXIS


def as_written(value: Any) -> str:
    """An axis value as the study writes it, in its axis's unit where it states one, by the one
    writer of an axis's value (`axes.value_said`) — `0.1 m` — a dataset's name as itself."""
    return axes.value_said(value)


def now(c: Checking, part: door.ProjectPart | None, written: dict[str, Case | str], making: set[str]
        ) -> dict[str, tuple[list[Filled], str]]:
    """Each case of a study written and loading: each assigned group's material and dataset as the
    case holds them, where its material is found now — the global library's read where the project
    no longer names it — and, for one ``making`` lacks, how its data differs from what the material
    holds now; and the ID the case would have with that data (`held_now`; materials.md §§ 4, 6)."""
    loaded = {i: case for i, case in written.items() if not isinstance(case, str)}
    door.load_library(c.opened, c.opened.layout.objects[PROPERTY].part,
                      {names.bare(f.material) for case in loaded.values() for f in case.component.assign.values()},
                      c.units)
    out = {}
    for i, case in loaded.items():
        filled, renewed_as = held_now(c, part, case)
        out[i] = ([f if i not in making else replace(f, differs=()) for f in filled],
                  renewed_as if i not in making else i)
    return out


def renewed(c: Checking, part: door.ProjectPart, written: dict[str, Case | str], making: set[str]
            ) -> dict[str, tuple[str, list[Filled]]]:
    """Each case ``part`` makes now and has not written that takes the place of a case written
    before its materials' data changed (materials.md § 6), by its ID: the case it takes the place
    of, and each assigned group's data as that case holds it, with how it differs now."""
    return {new: (old, filled) for old, (filled, new) in now(c, part, written, making).items()
            if new != old and new in making and new not in written}


def described(opened: door.Opened, study: str, case: MadeCase, renewing: dict[str, tuple[str, list[Filled]]]) -> str:
    """What `study prep`'s plan says of a case it writes (workflow.md § 7): its file and every value
    of its point, as the study writes it — and, where it takes the place of a case written before
    its materials' data changed, that case, and how each dataset's data changed (materials.md
    § 6)."""
    file = door.case_file(opened, study, case.id).replace(case.id, short(case.id) + '…')
    said = f"write {file}: {at_point(case.point)}" + (f", its loop {count(len(case.case.loop), 'set')}"
                                                       if case.case.loop else "")
    if case.id not in renewing:
        return said
    old, filled = renewing[case.id]
    return (f"{said} — in place of {short(old)}…, its materials' data changed: "
            + "; ".join(f"{f.group}'s {f.material}, dataset {f.dataset}: {', '.join(map(str, f.differs))}"
                        for f in filled if f.differs))


class DataChange(Model):
    """One way a dataset's data in a case differs from what its material holds now (materials.md
    § 6), each value as a person reads it: `value`, `1`, `1.0006`."""

    key: str = Field(description="the dataset's key where it differs, its dotted path; empty for the dataset as a "
                                 "whole")
    case: str = Field(description="the value there as the case holds it")
    now: str = Field(description="the value there as the material holds it now; for the dataset as a whole, why "
                                 "there is none to compare")

    def __str__(self) -> str:
        return f"{self.key} {self.case} → {self.now}" if self.key else self.now


@dataclass(frozen=True)
class Filled:
    """One property of one assigned group's material, as a case holds it (materials.md §§ 4, 6):
    the group, the material by its name in its library, the property, and the dataset used with its
    source — from the case's own data, which holds it; where the material's name finds it now, by
    the name that names it exactly, none where nothing does; and how the dataset's data differs
    from what the material holds now — nothing, for a case its study makes now."""

    group: str
    material: str
    property: str
    dataset: str
    source: str | None
    found: str | None = None
    differs: tuple[DataChange, ...] = ()


def held_now(c: Checking, study: door.ProjectPart | None, case: Case) -> tuple[list[Filled], str]:
    """Each assigned group's material and each property's dataset as ``case`` holds them, each
    with where its material is found now and how the dataset's data differs from what it holds now
    (`Filled`); and the ID the case would have with each dataset's data as its material now holds
    it — its own ID, where none differs (materials.md § 6; models.md § 5.3). The material a group's
    name is now is the one ``study``'s component assigns that group now, where it is that material
    written either way, and otherwise the one the name finds, the project's own first (§ 4)."""
    out, assign = [], {}
    for group, held in sorted(case.component.assign.items()):
        part = _material_now(c, study, group, held.material)
        properties = {}
        for prop, used in sorted(held.properties.items()):
            now, why = _data_now(c, part, prop, used.dataset)
            differs = ((DataChange(key="", case="", now=why),) if why is not None
                       else tuple(_differs(used.data, now, c.units)))
            out.append(Filled(group=group, material=held.material, property=prop, dataset=used.dataset,
                              source=used.data.source, found=part.address.name if part is not None else None,
                              differs=differs))
            properties[prop] = used if now is None else used.model_copy(update={"data": now})
        assign[group] = held.model_copy(update={"properties": properties})
    return out, case_id(case.model_copy(update={"component": case.component.model_copy(update={"assign": assign})}))


def _material_now(c: Checking, study: door.ProjectPart | None, group: str, name: str) -> door.ProjectPart | None:
    """The material a case's ``name`` for ``group`` is now, loaded or not (`held_now`); None where
    neither the project nor the global library holds it."""
    kind = c.opened.layout.objects[PROPERTY].part
    holder = cites(c.opened, "component", study.data.component) \
        if study is not None and study.data is not None else None
    k = contract(c.opened, holder) if holder is not None else None
    assigned = k.assign.get(group) if k is not None else None
    if assigned is not None and assigned.material is not None and names.bare(assigned.material) == name:
        return door.named(c.opened, kind, assigned.material)
    return door.named(c.opened, kind, name)


def _data_now(c: Checking, part: door.ProjectPart | None, prop: str, dataset: str) -> tuple[Model | None, str | None]:
    """The data ``dataset`` of ``prop`` holds now in the material ``part``, as a case holds it
    (`content`); or None, and why there is none to compare."""
    if part is None:
        return None, "the material is found nowhere now"
    if part.data is None:
        return None, "the material does not load now"
    answers = datasets(c, part).get(prop, {})
    if dataset not in answers:
        return None, str(say("the material holds no dataset {dataset} of its {property} now", dataset=dataset,
                             property=Sentence.plain(prop)))
    try:
        return content(answers[dataset].data, {}, c.units, part.address), None
    except Refused as exc:
        return None, f"the dataset does not read now: {exc}"


def _keyed(value: Any) -> dict[str, Any] | None:
    """A value a case holds as its keys and their values, as its file writes them (`table`): a
    model's fields and the parameters beyond them, a table's own; None for a quantity, or any
    other value."""
    return table(value) if isinstance(value, (BaseModel, dict)) and not isinstance(value, Exact) else None


def _differs(was: Any, now: Any, units: Units, at: tuple[str, ...] = ()) -> list[DataChange]:
    """Where two datasets' data, as a case holds it, differ: each key's value, a quantity whole."""
    a, b = _keyed(was), _keyed(now)
    if a is not None and b is not None:
        return [d for k in sorted(set(a) | set(b)) for d in _differs(a.get(k), b.get(k), units, (*at, k))]
    return [] if was == now else [DataChange(key=key_path(at) or "data", case=_said(was, units),
                                             now=_said(now, units))]


def _said(value: Any, units: Units) -> str:
    """A value a case holds, as a person reads it: a quantity as `shown`, a list in brackets, a
    table in braces, none as `none`."""
    if value is None:
        return "none"
    if isinstance(value, list):
        return "[" + ", ".join(_said(v, units) for v in value) + "]"
    keyed = _keyed(value)
    if keyed is not None:
        return "{" + ", ".join(f"{k} = {_said(v, units)}" for k, v in keyed.items()) + "}"
    return shown(value, units)


def shown(value: Any, units: Units, display: Iterable[str] = (), declared: str | None = None) -> str:
    """A value a case holds, for a person (models.md § 3, "Shown to a person"): a quantity by the
    core's one formatter (`Units.shown`), in the first of ``display`` of its dimension, else in its
    canonical unit as `coherent` spells it from ``declared``, the unit it was declared in, `0.1 m`,
    `1/3 m`; any other value as an axis's value is written (`axes.value_said`), a number by the one
    writer of a number, a name as itself."""
    q = quantity(value)
    return units.shown(q, display, declared) if q is not None else axes.value_said(value)


def point_shown(c: Checking, study: door.ProjectPart, point: dict[str, Any]) -> dict[str, str]:
    """A case's point as it holds it, for a person, by the one rule of an axis's value (models.md § 3:
    "an axis's value, as its study writes it, in its axis's unit"): each value in the unit its axis is
    written in, or, for an axis that states none, in the SI unit of what it varies, spelt by
    `coherent` from the unit that is written in (`axes.dimension`) — as `case list`, `case show` and
    `result show` say it, each axis by its address (`at_point` joins them)."""
    said = {}
    for key, value in point.items():
        axis = study.data.axes.get(key) if study.data is not None else None
        found = axes.target(c, study, key) if axis is not None else None
        held = axes.dimension(c, found) if isinstance(found, axes.Varied) else None
        said[key] = shown(value, c.units, (axis.unit,) if axis is not None and axis.unit else (),
                          held[1] if held is not None else None)
    return said
