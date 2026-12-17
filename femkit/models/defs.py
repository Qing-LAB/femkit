"""What a script of the person's reads under `defs` (translation.md § 9): the one tree of femkit's
names, the check of each chain a script reads, and the values each stage that runs a script is handed.

- **The names** (`tables`): of a study — the names of femkit's tables under `defs` for it, the layout's
  `[defs] tables`, each a table of names down to a value (`LEAF`): `frame`, each length definition, in
  the component frame's unit; `constants`, its formulations'; `materials`, each material its component
  assigns to a group its physics reads a property in, by its name alone (`material_name`), with each
  property read there; `groups`, each group its component promises, its `dimension` and its
  `material`; `conditions` and `sources`, its physics', each with its `kind` — a source its group, `on`
  — and its parameters; `mesh`, the keys of the recipe's schema, `sizes` by group; `numerics`, its
  numerics' tables; `engine`, the same for every engine — its `name`, its `units`, each line of its
  input, `lines`, each group's `regions` and `section`, and each value it was given of the conditions,
  the sources, the materials and the constants. The one builder of these names, which the list of
  them offered while the person edits builds on (translation.md § 10).
- **The check** (`check`, `script`): each chain of names a script reads (`scripts.chains`), held to
  where each name can be read and to each study's names (`scripts.held_to`): with the static reader's
  own faults, the check of a component's `geometry.py` — registered for the component's schema — and
  of `observe.py`, which the observables part's check runs. A zip module named as a module a run
  already holds, `reserved-name` at the zip (`scripts.reserved`), registered for the project file.
- **The values** (`valued`, `engine`, `chosen`): a case's values at one set, by the same names — each
  definition by its declared type, in SI, a complex one `{"complex": [real, imaginary]}`; a length in
  the frame's unit from its exact value (`cases.length_in`); a material's property as the match
  resolves it (`inputs.valued`); each value of a case a number in SI, a word as itself — and what its
  engine was given, each value as the engine was given it, in its row's unit with its row's sign, each
  group's and each line's section the heading of the input's section holding it; and of those, the
  names a script reads alone: its stage's values document, and what its record holds (workflow.md
  § 4). A value no single number stands for there — a material's table or model, one material with two
  values in the case, two materials of one name — is `Unhanded`, which prep refuses where a script
  reads it, `not-handed`, naming the chain (`unhanded`).
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Iterable, Iterator, Mapping

from femkit.core.issues import Issue
from femkit.core.schema import LENGTH
from femkit.core.sentence import Sentence, say
from femkit.core.units import Units
from femkit.engines import form as forms
from femkit.engines.stages.documents import ENGINE, FRAME
from femkit.geometry.component import KEY as COMPONENT
from femkit.geometry.recipe import Recipe
from femkit.models import cases, inputs, project as projects, scripts, study as studies
from femkit.models.parts import contract
from femkit.projects.checking import Checking, Registration
from femkit.projects.door import ProjectPart
from femkit.projects.names import bare, last
from femkit.projects.schemas import PartFile

#: A name holding a value, at the end of a chain (module docstring).
LEAF = None
#: The keys of a mesh recipe under `defs.mesh`: its schema's own, never the part file's.
MESH = tuple(f for f in Recipe.model_fields if f not in PartFile.model_fields)


@dataclass(frozen=True)
class Unhanded:
    """A value no single number stands for at a case and set, with why: refused where a script reads it
    (module docstring)."""

    why: Sentence


def material_name(name: str) -> str:
    """A material as `defs.materials` names it: its own name alone, its library's `GLOBAL/` and its
    grouping folder left out (translation.md § 9)."""
    return last(bare(name))


# ------------------------------------------------------------------ femkit's names, for a study

def tables(c: Checking, study: ProjectPart) -> dict[str, Any]:
    """The names of femkit's tables under `defs` for ``study`` (module docstring), down to a value,
    `LEAF`; what a part the study cannot read yet holds, none."""
    data = study.data
    holder = studies.cites(c, "component", data.component)
    k = contract(c.opened, holder) if holder is not None else None
    read = [(physics, f) for step in data.steps.values() for physics, f in [studies.formulation(c, step)]
            if physics is not None and f is not None]
    recipe = studies.cites(c, "mesh", data.mesh)
    groups = dict(k.groups) if k is not None else {}
    materials: dict[str, dict] = {}
    for group, a in (k.assign.items() if k is not None else ()):
        props = studies.reads(read, k, group)
        if a.material and props:
            materials.setdefault(material_name(a.material), {}).update(dict.fromkeys(props, LEAF))
    conditions = {g: {"kind": LEAF, **dict.fromkeys(cond.model_extra or {}, LEAF)}
                  for physics, _ in read for g, cond in physics.conditions.items()}
    sources = {n: {"kind": LEAF, "on": LEAF, **dict.fromkeys(src.model_extra or {}, LEAF)}
               for physics, _ in read for n, src in physics.sources.items()}
    constants = {n: LEAF for _, f in read for n in f.constants}
    sizes = dict.fromkeys(recipe.data.sizes if recipe is not None else (), LEAF)
    return {
        FRAME: {n: LEAF for n, d in c.dimensions.items() if d == LENGTH},
        "constants": constants,
        "materials": materials,
        "groups": {g: {"dimension": LEAF, "material": LEAF} for g in groups},
        "conditions": conditions,
        "sources": sources,
        "mesh": {key: sizes if key == "sizes" else LEAF for key in MESH},
        "numerics": {t: dict.fromkeys(v, LEAF) if isinstance(v, dict) else LEAF
                     for t, v in data.numerics.model_dump(mode="json").items()},
        ENGINE: {"name": LEAF, "units": LEAF, "lines": LEAF,
                 "groups": {g: {"regions": LEAF, "section": LEAF} for g in groups},
                 "conditions": {g: {p: LEAF for p in v if p != "kind"} for g, v in conditions.items()},
                 "sources": {n: {p: LEAF for p in v if p not in ("kind", "on")} for n, v in sources.items()},
                 "materials": materials, "constants": constants},
    }


# ------------------------------------------------------------------ the check of a script's reads

def check(c: Checking, found: scripts.Script, read: list[ProjectPart]) -> Iterator[Issue]:
    """Each chain ``found`` reads, held to where each name can be read and to what each of the studies
    ``read`` names (module docstring), at its line: the one check (`scripts.held_to`), handed the check
    frame's definitions and each study's names."""
    named = [(study.address.name, tables(c, study)) for study in read if study.data is not None]
    yield from scripts.held_to(c.opened, found, defined={*c.dimensions, *c.unresolved, *c.complex},
                               dimensions=c.dimensions, complexes=c.complex, known=c.known, named=named)


def script(c: Checking, part: ProjectPart, read: list[ProjectPart]):
    """A part's script — a component's `geometry.py`, an observables part's `observe.py` (geometry.md
    § 2; models.md § 5.2; translation.md § 9) — read by the one static reader, allowed what its
    environment provides, its project's packages and own modules, and the standard library where the
    layout lets it: each of its faults, and each chain it reads held to where each name can be read and
    to the studies ``read``; it gives the script as read, none where it is not there. A generator: its
    findings, then the script."""
    project = c.opened.parts.get(c.opened.layout.project_kind)
    running = c.running.get(part.address.kind)
    packages = projects.modules(project.data) if running is not None and project is not None \
        and project.data is not None else []
    found = scripts.read(c.opened, part, modules=[*(running.modules if running is not None else ()), *packages],
                         beyond=projects.adding if running is not None else None)
    if found is None:
        return None                                            # the door says it is missing
    yield from scripts.faults(c.opened, found)
    yield from check(c, found, read)
    return found


def _component(c: Checking, part: ProjectPart) -> Iterator[Issue]:
    """A component's `geometry.py`: its script's check (`script`), reading no study."""
    yield from script(c, part, [])


def _reserved(c: Checking, part: ProjectPart) -> Iterator[Issue]:
    """Each zip module of the project's own named as a module a run already holds (`scripts.reserved`):
    the modules of femkit's each runner of a script carries, as the run layer answers them."""
    yield from scripts.reserved(c.opened, {n for r in c.running.values() for n in r.held})


# ------------------------------------------------------------------ the values a stage is handed

def number(held: Any) -> Any:
    """A value of a case as a script reads it (module docstring): a quantity in SI; a number's exact
    text a number; a word as itself; a table and a list each of its values."""
    if isinstance(held, cases.Exact):
        return float(cases.quantity(held).value)
    if isinstance(held, dict):
        if set(held) == {"value", "dimension"}:
            return float(Fraction(held["value"]))
        return {k: number(v) for k, v in held.items()}
    if isinstance(held, (list, tuple)):
        return [number(v) for v in held]
    if isinstance(held, str):
        try:
            whole = Fraction(held)
        except (ValueError, ZeroDivisionError):
            return held
        return int(whole) if whole.denominator == 1 and "." not in held else float(whole)
    return plain(held)


def plain(value: Any) -> Any:
    """A value of the person's as the values document holds it: a complex number
    `{"complex": [real, imaginary]}`; any other as it is."""
    if isinstance(value, complex):
        return {"complex": [value.real, value.imag]}
    if isinstance(value, tuple):
        return [plain(v) for v in value]
    return value


def _materials(case: cases.Case, of: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """The materials under `defs.materials`, or under `defs.engine.materials`, by their names alone
    (`material_name`): each group's properties, ``of`` it, under its material's name; a property
    whose groups give two values, or each property of two materials sharing a name, `Unhanded`."""
    out: dict[str, dict[str, Any]] = {}
    full: dict[str, set[str]] = {}
    for group, a in sorted(case.component.assign.items()):
        if group not in of:
            continue
        name = material_name(a.material)
        full.setdefault(name, set()).add(a.material)
        held = out.setdefault(name, {})
        for prop, value in of[group].items():
            if prop in held and held[prop] != value:
                held[prop] = Unhanded(say("the material {material} has two values of {property} in this case, in "
                                          "two groups", material=name, property=prop))
            else:
                held.setdefault(prop, value)
    for name, materials in full.items():
        if len(materials) > 1:
            first, second, *_ = sorted(materials)
            why = say("two materials of the case are named {name}: {first} and {second}", name=name, first=first,
                      second=second)
            out[name] = {prop: Unhanded(why) for prop in out[name]}
    return out


def valued(case: cases.Case, definitions: Mapping[str, Any], exact: Mapping[str, Any], dimensions: Mapping[str, Any],
           units: Units, formulations: Mapping[str, Any]) -> dict[str, Any]:
    """A case's values at one set by their names under `defs` (module docstring): ``definitions``, each
    definition's value there as a function reads it, by its declared type in SI, ``exact`` each one's
    exact quantity; ``dimensions``, each definition's unit's dimension; femkit's tables but `engine`."""
    out: dict[str, Any] = {n: plain(v) if isinstance(v, (int, float, complex)) and not isinstance(v, bool) else
                           Unhanded(say("{name} is no whole, real or complex number at this case", name=n))
                           for n, v in definitions.items()}
    out[FRAME] = {n: cases.length_in(q, case.component.frame.unit, units) for n, q in exact.items()
                  if dimensions.get(n) == LENGTH and n in definitions}
    formulation = {s.physics.formulation for s in case.steps.values()}
    out["constants"] = {n: float(units.measure(k.value).value) for f in sorted(formulation)
                        if f in formulations for n, k in formulations[f].constants.items()}
    out["materials"] = _materials(case, {g: {p: _property(ds, g, p) for p, ds in a.properties.items()}
                                         for g, a in case.component.assign.items() if a.properties})
    out["groups"] = {g: {"dimension": int(Fraction(d)),
                         "material": material_name(case.component.assign[g].material)
                         if g in case.component.assign else None}
                     for g, d in case.component.groups.items()}
    out["conditions"], out["sources"] = {}, {}
    for step in case.steps.values():
        for g, cond in step.physics.conditions.items():
            out["conditions"][g] = {"kind": cond.kind, **{p: number(v) for p, v in (cond.model_extra or {}).items()}}
        for n, src in step.physics.sources.items():
            out["sources"][n] = {"kind": src.kind, "on": src.on,
                                 **{p: number(v) for p, v in (src.model_extra or {}).items()}}
    recipe = case.mesh.model_dump(mode="json", by_alias=True)
    out["mesh"] = {key: number(recipe[key]) for key in MESH if key in recipe}
    out["numerics"] = number(case.numerics.model_dump(mode="json"))
    return out


def _property(dataset: Any, group: str, prop: str) -> Any:
    """A property's value in ``group`` as the match resolves it (`inputs.valued`), in SI; `Unhanded`
    where it gives no single value there."""
    q = inputs.valued(dataset)
    return float(q.value) if q is not None else Unhanded(
        say("the {property} of {group} is a table or a model, which gives no single value at this case",
            property=prop, group=group))


def engine(name: str, units: Mapping[str, str], handed: forms.Handed | None, made: forms.Form | None,
           case: cases.Case) -> dict[str, Any]:
    """What ``name``, an engine, was given at one set (module docstring): its name, its units, each
    group's section, the heading of the section of its input ``made`` that names it — `regions` the run
    adds, from the mesh's report — each value of the conditions, the sources, the materials and the
    constants as ``handed`` holds it, in its row's unit with its row's sign, and each line of its input,
    with the heading of the section holding it; of a solve held back, which no input was written for,
    its name and units alone (workflow.md § 4)."""
    out: dict[str, Any] = {"name": name, "units": dict(units)}
    if handed is None:
        return out
    out["groups"] = {g: {"section": heading(made, [inputs.handle("group", g)])} for g in case.component.groups}
    out["conditions"], out["sources"], out["constants"] = {}, {}, {}
    properties: dict[str, dict[str, Any]] = {}
    for line in handed.lines:
        for v in line.values if line.made != forms.PLACEHOLDER else ():   # a held body's: nothing of the case
            kind, *names = inputs.handled(v.handle)
            given = signed(v.value, line.row.sign)
            if kind == "condition":
                out["conditions"].setdefault(names[0], {})[names[1]] = given
            elif kind == "source":
                out["sources"].setdefault(names[0], {})[names[1]] = given
            elif kind == "material":
                properties.setdefault(names[0], {})[names[1]] = given
            elif kind == "constant":
                out["constants"][names[0]] = given
    out["materials"] = _materials(case, properties)
    out["lines"] = [{"origin": line.address, "group": line.group,
                     "section": heading(made, [v.handle for v in line.spelled]), "keyword": line.row.keyword,
                     "value": signed(line.values[0].value, line.row.sign) if len(line.values) == 1 else
                     [signed(v.value, line.row.sign) for v in line.values],
                     "translation": line.row.outcome, "note": line.row.note} for line in handed.lines]
    return out


def signed(value: Any, sign: int | None) -> Any:
    """A value as the engine was given it (translation.md § 9): in its row's unit, as handed, with its
    row's sign, which the engine's grammar writes it with; a word as itself."""
    if sign is not None and isinstance(value, (int, float, complex)) and not isinstance(value, bool):
        value = value * sign
    return plain(value)


def heading(made: forms.Form | None, handles: Iterable[str]) -> str | None:
    """The heading of the section of the input ``made`` whose heading or one of whose entries spells one
    of ``handles``: what names a group in the engine's input, and where a line stands; none where no
    section does."""
    wanted = set(handles)
    for file in (made.files.values() if made is not None else ()):
        for member in file.members:
            spells = {*getattr(member, "handles", ()), *(h for e in getattr(member, "entries", ()) for h in e.handles)}
            if spells & wanted:
                return member.heading
    return None


def chosen(values: Mapping[str, Any], read: Iterable[str]) -> dict[str, Any]:
    """Of ``values``, the names a script reads alone, ``read``, each a chain: a table whole where it
    reads the table, a value where its chain reaches one; a name its chain names that ``values`` lacks
    left out, so its read fails at once, naming it (translation.md § 9)."""
    out: dict[str, Any] = {}
    for chain in read:
        names, held, into = chain.split("."), values, out
        for i, name in enumerate(names):
            if not isinstance(held, dict) or name not in held or held.keys() == {"complex"}:
                break
            last_ = i == len(names) - 1 or not isinstance(held[name], dict) or held[name].keys() == {"complex"}
            if last_:
                into[name] = held[name]
                break
            held = held[name]
            into = into.setdefault(name, {})
    return out


def unhanded(values: Mapping[str, Any], at: str = "") -> list[tuple[str, Sentence]]:
    """Each value of ``values`` no single number stands for (`Unhanded`), by its chain, with why."""
    out: list[tuple[str, Sentence]] = []
    for name, held in values.items():
        chain = f"{at}.{name}" if at else name
        if isinstance(held, Unhanded):
            out.append((chain, held.why))
        elif isinstance(held, dict):
            out += unhanded(held, chain)
    return out


REGISTERS = Registration(checks={COMPONENT: _component, projects.KEY: _reserved})
