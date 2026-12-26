"""What a script of the person's reads under `defs` (translation.md §§ 9, 10): the one tree of
femkit's names, the one list of every name, the check of each chain a script reads, and the values
each stage that runs a script is handed.

- **The names** (`tables`): of a study — the names of femkit's tables under `defs` for it, the layout's
  `[defs] tables`, each a table of names down to a value, a `Leaf` holding what declares it: `frame`,
  each length definition, in the component frame's unit; each table femkit's keys declare (`[defs]
  keys`: constants, materials, conditions, sources, numerics), read from `keys.toml` as the load
  check reads it — a material by its name alone (`material_name`), a condition or a source with its
  schema's fields and its kind's declared parameters, at its group's level; `groups`, each group its
  component promises, by the component's schema; `mesh`, each setting of the mesh recipe, by the
  recipe's schema; `engine`, the same for every engine, each table whose values it was given (`[defs]
  given`). Each table holds first femkit's own names that no other declaration states, which the
  layout's `[defs] names` declares under any of its tables (`_fixed`). A name whose declaration the
  check refuses is none of them. The one builder of these names, which the list of them builds on
  (translation.md § 10).
- **The list** (`listed`): every name under `defs` on that tree — the project's definitions, each
  length again under `frame` in each component's frame's unit, and a study's names — each with what
  it holds, its unit (`units.coherent`; each engine's for what an engine was given, as the match gives
  it, `inputs.given_in`), the scripts that can read it
  (`scripts.refusal`) and its sentence; what `project defs` prints, `project stubs` writes as a
  Python stub (`stub`), and a script's file carries as its keys on the page (`keys_of`).
- **The check** (`check`, `script`): each chain of names a script reads (`scripts.chains`), held to
  where each name can be read and to each study's names (`scripts.held_to`): with the static reader's
  own faults, the check of a component's `geometry.py` — registered for the component's schema — of
  `observe.py`, which the observables part's check runs, and of a translator's `translate.py`, held
  to the studies it serves, with its one function, `translate`, taking one argument (`translator`;
  workflow.md § 2.4) — registered for the translator's schema; a function femkit calls, an
  observable's or a translator's, held to that by one check (`called`). A zip module named as a module a run
  already holds, `reserved-name` at the zip (`scripts.reserved`), registered for the project file.
- **The values** (`valued`, `engine`, `chosen`): a case's values at one set, by the same names, femkit's
  own names the layout's `[defs] names` declares among them, each from the one reading of it — each
  definition by its declared type, in SI, a complex one `{"complex": [real, imaginary]}`; a length in
  the frame's unit, the nearest double to its exact value (`Units.nearest`); a material's property as the match
  resolves it (`inputs.valued`); each value of a case a number in SI, a word as itself — and what its
  engine was given, each value as the engine was given it, in its row's unit with its row's sign, each
  group's and each line's section the heading of the input's section holding it; and of those, the
  names a script reads alone: its stage's values document, and what its record holds (workflow.md
  § 4). A value no single number stands for there — a material's table or model, one material with two
  values in the case, two materials of one name — is `NoSingleValue`, which prep refuses where a script
  reads it, `no-single-value`, naming the chain (`no_single_value`).
"""

from __future__ import annotations

import keyword
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Iterable, Iterator, Literal, Mapping, get_args, get_origin

from pydantic import BaseModel, Field

from femkit.core import python, schema, view
from femkit.core.issues import Issue
from femkit.core.sentence import Sentence, say
from femkit.core.units import Units
from femkit.programs.engines import form
from femkit.programs.engines.program.tables import laid
from femkit.programs.documents import ENGINE, FRAME
from femkit.definitions import engines
from femkit.geometry import component
from femkit.geometry.recipe import Recipe
from femkit.models import cases, inputs, physics, project, scripts, translators
from femkit.models.parts import contract
from femkit.models.study import cites, formulation, mesh_given, reads
from femkit.projects.checking import DEFINITION, Checking, Registration, at_line
from femkit.projects.door import ProjectPart, comment
from femkit.projects.layout import DEFINITIONS, HOLDS
from femkit.projects.names import bare, last
from femkit.projects.schemas import PartFile, registered

#: What a name holds, each by the layout's word (`HOLDS`): a number of its type, a word, a list, a table;
#: and the word for each JSON schema type, the first the table gives it.
INT, FLOAT, COMPLEX, WORD, LIST, TABLE = HOLDS
BY_JSON = {json: word for word, (json, _) in reversed(list(HOLDS.items()))}
#: The table of the groups under `defs`, its names — each group's dimension and the material filling it,
#: which the component's fields declare, and the names the layout's `[defs] names` declares, which
#: `valued` builds — and those fields (translation.md § 9).
GROUPS, DIMENSION, MATERIAL, NAME, ASSIGN = "groups", "dimension", "material", "name", "assign"
#: The table of the mesh recipe's settings under `defs` (translation.md § 9).
MESH = "mesh"
#: A plain number's unit, as the unit table writes it (core.md § 11).
PLAIN = "1"


@dataclass(frozen=True)
class NoSingleValue:
    """A value no single number stands for at a case and set, with why: refused where a script reads it
    (module docstring)."""

    why: Sentence


def material_name(name: str) -> str:
    """A material as `defs.materials` names it: its own name alone, its library's `GLOBAL/` and its
    grouping folder left out (translation.md § 9)."""
    return last(bare(name))


# ------------------------------------------------------------------ femkit's names, for a study

@dataclass(frozen=True)
class Leaf:
    """A name holding a value, at the end of a chain, with what declares it (module docstring): what it
    holds; its declaration's sentence; the unit its declaration writes, and its dimension — none for a
    word, a list or a table; and, for a value an engine is given, its map key, of its formulation, at
    the levels of the groups it stands on."""

    holds: str
    sentence: str | None = None
    unit: str | None = None
    dimension: Any = None
    key: str | None = None
    formulation: str | None = None
    levels: tuple[str | None, ...] = ()


@dataclass(frozen=True)
class Studied:
    """What a study's names are read from: its component's contract, none where it does not load; each
    step's physics with its formulation; its mesh recipe, none where it does not load."""

    k: Any
    read: list[tuple[Any, Any]]
    recipe: ProjectPart | None


def studied(c: Checking, study: ProjectPart) -> Studied:
    """The parts ``study`` pairs, as its names are read from them (`Studied`)."""
    data = study.data
    holder = cites(c.opened, "component", data.component)
    return Studied(k=contract(c.opened, holder) if holder is not None else None,
                   read=[(step_physics, f) for step in data.steps.values() for step_physics, f in [formulation(c, step)]
                         if step_physics is not None and f is not None],
                   recipe=cites(c.opened, "mesh", data.mesh))


def tables(c: Checking, study: ProjectPart) -> dict[str, Any]:
    """The names of femkit's tables under `defs` for ``study`` (module docstring), each a table of
    names down to a value, a `Leaf`, in the layout's order: `frame`, each length definition; each table
    femkit's keys declare (the layout's `[defs] keys`), read as the load check reads `keys.toml`
    (`_declared_table`); `groups`, each group the component promises, its dimension and its material,
    by the component's schema; `mesh`, each setting of the mesh recipe, a keyed one by each key the
    study's recipe gives it, by the recipe's schema; `engine`, each table whose values the engine is
    given (`[defs] given`), a copy of femkit's own, its values alone. Each holds first femkit's own
    names that no other declaration states, those the layout's `[defs] names` declares under it
    (`_fixed`). A name whose declaration the check refuses — a kind its formulation lacks, a parameter
    it does not list, a group the component does not promise — is none of them: the check says why."""
    layout = c.opened.layout
    st = studied(c, study)
    k = st.k
    promised = dict(k.groups) if k is not None else {}
    out: dict[str, Any] = {}
    for table in layout.defs.tables:
        if table == FRAME:
            out[table] = {n: Leaf(COMPLEX if n in c.complex else FLOAT, dimension=schema.LENGTH)
                          for n, d in c.dimensions.items() if d == schema.LENGTH}
        elif table in layout.defs.keys:
            key = layout.defs.keys[table]
            out[table] = _declared_table(c, st, key, c.keys[key], promised)
        elif table == GROUPS:
            out[table] = {g: {name: _schema_leaf(component.Component, path) for name, path in
                              ((DIMENSION, (GROUPS, g)), (MATERIAL, (ASSIGN, g, MATERIAL)))} for g in promised}
        elif table == MESH:
            held = st.recipe.data if st.recipe is not None else None
            out[table] = {name: {g: _schema_leaf(Recipe, (name, g)) for g in (getattr(held, name, None) or {})}
                          if _keyed(Recipe.model_fields[name].annotation) else _schema_leaf(Recipe, (name,))
                          for name in settings(Recipe)}
    if ENGINE in layout.defs.tables:
        out[ENGINE] = {table: held for table in layout.defs.given if (held := _given_only(out.get(table, {})))}
    own = _fixed(layout.defs, promised)
    return {table: laid(own.get(table, {}), out.get(table, {})) for table in layout.defs.tables
            if table in out or table in own}


def _declared_table(c: Checking, st: Studied, key: str, t: Any, promised: Mapping[str, Any]) -> dict[str, Any]:
    """The names of a table femkit's keys declare, the table of keys ``key`` (translation.md § 4), read
    as the load check reads it: a formulation's entries through `engines.declared` — each entry a name;
    a property under each material filling a group the physics reads it in (`reads`), at the
    levels of those groups; a kind with parameters, each of the physics' entries of it, by its own name,
    its schema's fields and its kind's declared parameters, at its group's level — or a part's schema
    fields by `engines.schema_keys`."""
    k = st.k
    frame = k.dimension if k is not None else None

    def level(group: str) -> str | None:
        return physics.level(promised[group], frame) if group in promised and frame is not None else None

    out: dict[str, Any] = {}
    if t.declared == "schema":
        model = registered()[t.part]
        for name in engines.schema_keys(key, model, t.field, (), PartFile.model_fields):
            *at, last_ = name.split(".")[1:]
            _put(out, (*at, last_), _schema_leaf(model, (*([t.field] if t.field else []), *at, last_)))
        return out
    for step_physics, f in st.read:
        declared = engines.declared({key: t}, f, c.properties)
        if not t.group:                                      # an entry of the formulation's, by its name
            for name, held in declared.items():
                out[name.split(".", 1)[1]] = _key_leaf(c, held, step_physics.formulation)
        elif t.unit == "property":                           # under each material filling a group read
            for group, a in (k.assign.items() if k is not None else ()):
                for prop in reads(st.read, k, group):
                    held = declared.get(f"{key}.{prop}")
                    if a.material and held is not None:
                        at = out.setdefault(material_name(a.material), {})
                        was = at.get(prop)
                        at[prop] = _key_leaf(c, held, step_physics.formulation,
                                             (*(was.levels if was is not None else ()), level(group)),
                                             complex_=f.properties[prop].complex)
        else:                                                # each of the physics' entries of a kind
            for name, entry in getattr(step_physics, t.field).items():
                group = getattr(entry, "on", None) or name
                kind = f"{key}.{entry.kind}"
                given = {n.rsplit(".", 1)[1]: held for n, held in declared.items() if n.startswith(kind + ".")}
                if group not in promised or not (given or kind in declared):
                    continue                                 # the check says why: not promised, no such kind
                model = type(entry)
                out[name] = {**{f: _schema_leaf(type(step_physics), (t.field, name, f)) for f in model.model_fields},
                             **{p: _key_leaf(c, held, step_physics.formulation, (level(group),)) for p, held in given.items()}}
    return out


def settings(model: type) -> tuple[str, ...]:
    """A part schema's own settings: its fields, but those every part's file has — the mesh recipe's,
    under `mesh` (translation.md § 9)."""
    return tuple(f for f in model.model_fields if f not in PartFile.model_fields)


def _put(tree: dict, path: tuple[str, ...], leaf: Leaf) -> None:
    """``leaf`` at ``path`` in ``tree``, each table on the way made."""
    for name in path[:-1]:
        tree = tree.setdefault(name, {})
    tree[path[-1]] = leaf


def _key_leaf(c: Checking, held: Any, formulation: str, levels: tuple[str | None, ...] = (), *,
              complex_: bool = False) -> Leaf:
    """A name a map key declares (`engines.Key`): a number, complex where its formulation allows it,
    ``complex_``, in its declared unit, its sentence its declaration's, its map key, of ``formulation``,
    at ``levels``."""
    dimension = c.units.unit(held.unit).dimension if held.unit is not None else None
    return Leaf(COMPLEX if complex_ else FLOAT, held.said, held.unit, dimension, held.name, formulation, levels)


def _schema_leaf(model: type, path: tuple[str, ...]) -> Leaf:
    """A name a schema field declares, at ``path`` of ``model`` (`_field_at`): what it holds and its
    dimension as a script reads it — a quantity a real number in its dimension, where one is fixed; else
    by its fragment's type — and its sentence, its field's help. A path no field declares is femkit's
    defect, never a read's."""
    field = _field_at(model, path)
    if field is None:
        raise inputs.Defect(f"no field of {model.__name__} declares {'.'.join(path)} — femkit's defect")
    kind = schema.field_extras(field).get("quantity")
    if kind in schema.QUANTITIES:
        return Leaf(FLOAT, schema.described(field), dimension=schema.QUANTITIES[kind].dimension)
    fragment = schema.fragment(model, path)
    held = fragment.get("type")
    if held is None and fragment.get("enum"):
        held = "integer" if all(isinstance(v, int) for v in fragment["enum"]) else "string"
    return Leaf(BY_JSON.get(held, FLOAT), schema.described(field))


def _fixed(declared: Any, promised: Mapping[str, Any]) -> dict[str, Any]:
    """femkit's own names under its tables, as the layout declares them, ``declared`` (`[defs] names`),
    each under the table its chain's first step names, each `*` a group of ``promised``: the one reading
    of them, the tree's, the values' and the engine's values'."""
    out: dict[str, Any] = {}
    for pattern, named in declared.names.items():
        for path in _expanded(pattern.split("."), promised):
            _put(out, path, Leaf(named.type, named.sentence))
    return out


def _built_for(table: str, names: Iterable[str], built: Iterable[str]) -> list[str]:
    """Of femkit's own names the layout declares in ``table`` (`[defs] names`, `_fixed`), ``names``, in its
    order: each one a value is built for, ``built``. A name it declares that no value is built for is
    femkit's defect: the one check of it, for every table holding such names."""
    names, built = list(names), set(built)
    lacking = [n for n in names if n not in built]
    if lacking:
        raise inputs.Defect(f"the layout declares {lacking} under {table}, which no value is built for — "
                            "femkit's defect")
    return names


def _expanded(steps: list[str], promised: Mapping[str, Any]) -> list[tuple[str, ...]]:
    """Each path ``steps`` stands for, each `*` a group of ``promised``."""
    paths: list[tuple[str, ...]] = [()]
    for step in steps:
        paths = [(*p, g) for p in paths for g in (promised if step == "*" else [step])]
    return paths


def _given_only(tree: Any) -> Any:
    """Of a table of femkit's, what an engine is given of it: each value a map key declares, its schema's
    fields left out; a table left holding none, none."""
    if isinstance(tree, Leaf):
        return tree if tree.key is not None else None
    out = {n: held for n, v in tree.items() if (held := _given_only(v))}
    return out or None


# ------------------------------------------------------------------ the one list of the names

class Name(schema.Model):
    """One name under `defs`, as the one list of them gives it (translation.md § 10): its chain, what it
    holds, its unit, the scripts that can read it, and its sentence."""

    name: str = Field(description="its chain under `defs`, as a script reads it after `defs.`: `frame.side`")
    type: Literal[tuple(HOLDS)] = Field(description="what it holds: a number of its type (`int`, `float`, "
                                                    "`complex`), a `word`, a `list`, or a `table` of names")
    unit: str | None = Field(default=None, description="its unit, the same wherever it is read — the one its "
                                                       "declaration writes where that is a coherent SI unit, else "
                                                       "the SI unit of its dimension; none for a word, a list or a "
                                                       "table, and where it differs by component or by engine")
    units: dict[str, str] = Field(default_factory=dict, description="its unit by the component whose frame it is in, "
                                                                    "or by the engine that was given it")
    dimension: dict[str, int] | None = Field(default=None, description="its dimension, base unit to power; none for "
                                                                       "a word, a list or a table")
    scripts: list[str] = Field(default_factory=list, description="the scripts that can read it, by their files")
    sentence: str = Field(description="what it is, in one plain sentence")


def listed(c: Checking, study: ProjectPart | None = None) -> list[Name]:
    """The one list of the names under `defs` (translation.md § 10), built on the one tree (`tables`):
    each definition of the project's, `defs.<name>`, in SI; each length of them under `frame`, in each
    component's frame's unit; and, for ``study``, the names of its physics, its materials, its groups,
    its mesh, its numerics and what an engine is given — each value an engine is given once, with each
    engine's unit, as the match gives it (`inputs.given_in`), at the first level of its groups where the
    engine's map writes it. Each with what it holds, its unit (`units.coherent`), the scripts that can
    read it, as the layout declares where each name can be read (`scripts.refusal`), and its sentence:
    a definition's the comment above it in the project file, a key's or a field's its declaration's."""
    layout = c.opened.layout
    said = layout.defs.said
    project_part = c.opened.parts.get(layout.project_kind)
    declared = project_part.data.definitions if project_part is not None and project_part.data is not None else {}
    keyed = layout.objects[DEFINITION].keys

    def readers(table: str, dimension: Any = None, complex_: bool = False) -> list[str]:
        return [f for f, r in layout.defs.scripts.items()
                if scripts.refusal(r, table, dimension=dimension, complex_=complex_) is None]

    own = {n: comment(c.opened, project_part, (*keyed, n)) or said.definition for n in declared}
    out = [Name(name=n, type=d.type, unit=c.units.coherent(d.unit, c.dimensions[n]) if n in c.dimensions else None,
                dimension=dict(c.dimensions[n]) if n in c.dimensions else None,
                scripts=readers(DEFINITIONS, c.dimensions.get(n), n in c.complex), sentence=own[n])
           for n, d in declared.items()]
    out += [Name(name=f"{FRAME}.{n}", type=d.type, units=frames_of(c), dimension=dict(schema.LENGTH),
                 scripts=readers(FRAME, schema.LENGTH, n in c.complex), sentence=f"{own[n]}, {said.frame}")
            for n, d in declared.items() if c.dimensions.get(n) == schema.LENGTH]
    if study is None or study.data is None:
        return out
    st = studied(c, study)
    kept = _kept(c, st)
    frame = st.k.frame.unit if st.k is not None and st.k.frame is not None else None
    tree = tables(c, study)
    for chain, leaf in _leaves({t: v for t, v in tree.items() if t != FRAME}):
        unit = c.units.coherent(leaf.unit, leaf.dimension) if leaf.dimension is not None else None
        given = chain.startswith(f"{ENGINE}.") and leaf.key is not None
        out.append(Name(name=chain, type=leaf.holds, unit=None if given else unit,
                        units=_given(c, leaf, unit, kept, frame) if given else {},
                        dimension=dict(leaf.dimension) if leaf.dimension is not None else None,
                        scripts=readers(chain.split(".")[0]),
                        sentence=f"{leaf.sentence}, {said.given}" if given else leaf.sentence or chain))
    return out


def _kept(c: Checking, st: Studied) -> dict[str, list[str]]:
    """The levels of group the route each engine's mesh takes for the study's component keeps, by the
    engine (`inputs.kept_in`); none for a component that does not load."""
    k = st.k
    if k is None or not isinstance(k.part.data, component.Component) or k.dimension is None:
        return {}
    return {name: inputs.kept_in(e, mesh_given(k.part.data), k.dimension, c.stages, c.tools)
            for name, e in c.engines.items()}


def _given(c: Checking, leaf: Leaf, si: str | None, kept: Mapping[str, list[str]], frame: str | None
           ) -> dict[str, str]:
    """Each engine's unit of a value it is given, by the engine: what the match gives it in for the
    study's component, drawn in ``frame``, at the first level of the value's groups where the engine's
    map writes a line of it (`inputs.given_in`); an engine that writes none, none."""
    out: dict[str, str] = {}
    for name, e in sorted(c.engines.items()):
        for level in leaf.levels or (None,):
            unit = inputs.given_in(e, leaf.formulation, leaf.key, level, kept.get(name, ()), si, c.units, frame)
            if unit is not None:
                out[name] = unit
                break
    return out


def frames_of(c: Checking) -> dict[str, str]:
    """Each component of the project, by its name, with its frame's unit: what a length under `frame`
    is in, for the geometry script of each (translation.md § 9)."""
    kind = c.opened.layout.kind_of(component.KEY)
    out: dict[str, str] = {}
    for part in sorted(c.opened.parts.values(), key=lambda p: p.address.name or ""):
        k = contract(c.opened, part) if part.address.kind == kind and part.data is not None else None
        if k is not None and k.frame is not None:
            out[part.address.name] = k.frame.unit
    return out


def _leaves(tree: Mapping[str, Any], at: str = "") -> list[tuple[str, Leaf]]:
    """Each chain of ``tree`` down to a value, with its `Leaf`, in its order; a table holding no name,
    none."""
    out: list[tuple[str, Leaf]] = []
    for name, held in tree.items():
        chain = f"{at}.{name}" if at else name
        out += _leaves(held, chain) if isinstance(held, dict) else [(chain, held)]
    return out


def _field_at(model: type, path: tuple[str, ...]) -> Any:
    """The schema field of ``model`` at ``path``: a table whose keys a person chooses stepped through by
    its key into its values' model, or, where the path ends at the key or its values hold no model, the
    table's own field; none where no field is there."""
    field, steps = None, list(path)
    while steps:
        step = steps.pop(0)
        if field is not None:
            if _keyed(field.annotation):
                inner = _model_in(get_args(_dict_of(field.annotation))[1])
                if inner is None or not steps:
                    return field
                model, step = inner, steps.pop(0)
            else:
                inner = _model_in(field.annotation)
                if inner is None:
                    return field
                model = inner
        field = model.model_fields.get(step) or next(
            (f for f in model.model_fields.values() if f.alias == step), None)
        if field is None:
            return None
    return field


def _dict_of(annotation: Any) -> Any:
    """The table type ``annotation`` is, an optional one's too."""
    if get_origin(annotation) is dict:
        return annotation
    return next((d for a in get_args(annotation) if (d := _dict_of(a)) is not None), None)


def _keyed(annotation: Any) -> bool:
    """Whether ``annotation`` is a table whose keys a person chooses, an optional one's too."""
    return _dict_of(annotation) is not None


def _model_in(annotation: Any) -> type | None:
    """The schema model ``annotation`` holds, an optional one's too; none for any other value."""
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        return annotation
    return next((m for a in get_args(annotation) if (m := _model_in(a)) is not None), None)


#: The package and the module every script of the person's imports, by their paths from `femkit/`:
#: what `project stubs` writes into the project, under `project/`, beside the stub (translation.md § 9).
STUB_PROGRAMS = ("programs/runners/project/__init__.py", "programs/runners/project/definitions.py")


def unit_said(name: Name, component_name: str | None = None) -> str | None:
    """A name's unit as a person reads it beside the name: the one unit, or each component's — only
    ``component_name``'s where it is one's — or each engine's, beside its name; none for a word, a list, a
    table or a plain number, whose unit is `1`."""
    units = {component_name: name.units[component_name]} if component_name in name.units else name.units
    said = name.unit or ", ".join(f"{u} ({who})" for who, u in units.items() if u != PLAIN)
    return said if said and said != PLAIN else None


def said_of(name: Name, component_name: str | None = None) -> str:
    """A name's one sentence as a person reads it beside the name: its sentence, its unit (`unit_said`)
    and the scripts that can read it."""
    read = ", ".join(name.scripts) or "no script"
    return f"{schema.help_text(name.sentence, unit=unit_said(name, component_name))}. Read by {read}."


def stub(names: Iterable[Name]) -> str:
    """The Python stub of `project.definitions` (translation.md § 10): each name of ``names`` declared
    with its type, each of femkit's tables a class of the names under it, each name followed by its
    sentence (`said_of`) — what an editor that reads Python stub files completes `defs.` names from. A
    name that is no Python identifier is left out: no chain can read it."""
    tree: dict[str, Any] = {}
    for n in names:
        steps = n.name.split(".")
        if not all(x.isidentifier() and not keyword.iskeyword(x) for x in steps):
            continue
        at = tree
        for x in steps[:-1]:
            at = at.setdefault(x, {})
            if not isinstance(at, dict):
                break
        else:
            at.setdefault(steps[-1], n)
    lines = ['"""project.definitions: the names your scripts read under `defs`, as `femkit project defs` lists',
             'them. Written by `femkit project stubs`; written again each time."""', ""]

    def table(held: dict, path: tuple[str, ...], indent: str) -> list[str]:
        out: list[str] = []
        for x, value in held.items():
            if isinstance(value, dict):
                cls = "_" + "_".join((*path, x))
                out += ["", f"{indent}class {cls}:", *table(value, (*path, x), indent + "    "),
                        f"{indent}{x}: {cls}", ""]
            else:
                out += [f"{indent}{x}: {HOLDS[value.type][1]}", f'{indent}"""{_quoted(said_of(value))}"""']
        return out or [f"{indent}..."]

    return "\n".join([*lines, *table(tree, (), "")]) + "\n"


def _quoted(text: str) -> str:
    """``text`` as it stands inside a docstring: its backslashes and its quotes kept as written."""
    return text.replace("\\", "\\\\").replace('"', '\\"')


def keys_of(names: Iterable[Name], script: str, units: Units, component_name: str | None = None,
            manual: str | None = None) -> list[view.Field]:
    """The keys a script's file carries (web.md §§ 7.6, 8.3): each name of ``names`` the script ``script``
    can read, its frame the component's ``component_name`` alone where it is one's, and each table above a
    name — what its editor offers after `defs.` and shows on hover — each built by the one builder of a
    key (`view.Field.named`): its label as a script writes it, `defs.<chain>`; its fragment's type, its
    unit where it is one, and its dimension's; and its sentence with its unit, ``manual`` the manual's
    place of the names (translation.md § 10)."""
    out: dict[str, view.Field] = {}
    for n in names:
        if script not in n.scripts:
            continue
        steps = n.name.split(".")
        for i in range(1, len(steps)):
            table = ".".join(steps[:i])
            out.setdefault(table, view.Field.named(table, f"{scripts.ALIAS}.{table}", None, manual,
                                                   HOLDS[TABLE][0], None, None, units))
        said = unit_said(n, component_name)
        one = n.unit or (said if component_name in n.units else None)
        out[n.name] = view.Field.named(n.name, f"{scripts.ALIAS}.{n.name}",
                                       schema.help_text(n.sentence, unit=said), manual, HOLDS[n.type][0],
                                       one, tuple((k, v) for k, v in n.dimension.items()) if n.dimension else None,
                                       units)
    return list(out.values())


# ------------------------------------------------------------------ the check of a script's reads

def check(c: Checking, found: scripts.Script, read: list[ProjectPart]) -> Iterator[Issue]:
    """Each chain ``found`` reads, held to where each name can be read and to what each of the studies
    ``read`` names (module docstring), at its line: the one check (`scripts.held_to`), handed the check
    frame's definitions and each study's names."""
    named = [(study.address.name, tables(c, study)) for study in read if study.data is not None]
    yield from scripts.held_to(c.opened, found, defined={*c.dimensions, *c.unresolved, *c.complex},
                               dimensions=c.dimensions, complexes=c.complex, known=c.known, named=named)


def script(c: Checking, part: ProjectPart, read: list[ProjectPart]):
    """A part's script — a component's `geometry.py`, an observables part's `observe.py`, a translator's
    `translate.py` (geometry.md § 2; models.md § 5.2; workflow.md § 2.4; translation.md § 9) — read by
    the one static reader, allowed what its environment provides, its project's packages and own
    modules, and, where the layout lets it, the standard library and the modules of femkit's its row
    names: each of its faults, and each chain it reads held to where each name can be read and to the
    studies ``read``; it gives the script as read, none where it is not there. A generator: its
    findings, then the script."""
    project_part = c.opened.parts.get(c.opened.layout.project_kind)
    running = c.running.get(part.address.kind)
    packages = project.modules(project_part.data) if running is not None and project_part is not None \
        and project_part.data is not None else []
    found = scripts.read(c.opened, part, modules=[*(running.modules if running is not None else ()), *packages],
                         beyond=project.adding if running is not None else None)
    if found is None:
        return None                                            # the door says it is missing
    yield from scripts.faults(c.opened, found)
    yield from check(c, found, read)
    return found


def _component(c: Checking, part: ProjectPart) -> Iterator[Issue]:
    """A component's `geometry.py`: its script's check (`script`), reading no study."""
    yield from script(c, part, [])


def translator(c: Checking, part: ProjectPart) -> Iterator[Issue]:
    """A translator's `translate.py` (workflow.md § 2.4): its script's check (`script`), what it reads
    held to the studies it serves (`translators.served`); then its one function, `translate`, there,
    taking one argument, `source` (`scripts.called`) — at the script and the function's line, as the static
    reader's faults are."""
    found = yield from script(c, part, translators.served(c.opened, part))
    if found is None:
        return                                                # the door says it is missing
    wrong = scripts.called(found.written.functions, found.held.name, translators.FUNCTION, 1,
                           say("a translator's function takes one, {source}", source="source"), found.written.faults)
    if wrong is not None:
        yield at_line(c.opened, found.held, python.Fault(wrong.line, wrong.code, wrong.sentence))


def _reserved(c: Checking, part: ProjectPart) -> Iterator[Issue]:
    """Each zip module of the project's own named as a module a run already holds (`scripts.reserved`)."""
    yield from scripts.reserved(c.opened)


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
    whose groups give two values, or each property of two materials sharing a name, `NoSingleValue`."""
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
                held[prop] = NoSingleValue(say("the material {material} has two values of {property} in this case, in "
                                          "two groups", material=name, property=prop))
            else:
                held.setdefault(prop, value)
    for name, materials in full.items():
        if len(materials) > 1:
            first, second, *_ = sorted(materials)
            why = say("two materials of the case are named {name}: {first} and {second}", name=name, first=first,
                      second=second)
            out[name] = {prop: NoSingleValue(why) for prop in out[name]}
    return out


def valued(case: cases.Case, definitions: Mapping[str, Any], exact: Mapping[str, Any], dimensions: Mapping[str, Any],
           units: Units, formulations: Mapping[str, Any], declared: Any) -> dict[str, Any]:
    """A case's values at one set by their names under `defs` (module docstring): ``definitions``, each
    definition's value there as a function reads it, by its declared type in SI, ``exact`` each one's
    exact quantity; ``dimensions``, each definition's unit's dimension; femkit's tables but `engine`,
    each group's own names those the layout declares, ``declared`` (`[defs] names`, `_fixed`)."""
    out: dict[str, Any] = {n: plain(v) if isinstance(v, (int, float, complex)) and not isinstance(v, bool) else
                           NoSingleValue(say("{name} is no whole, real or complex number at this case", name=n))
                           for n, v in definitions.items()}
    out[FRAME] = {n: units.nearest(q, case.component.frame.unit) for n, q in exact.items()
                  if dimensions.get(n) == schema.LENGTH and n in definitions}
    formulation = {s.physics.formulation for s in case.steps.values()}
    out["constants"] = {n: units.nearest(q := units.measure(k.value), units.si(q.dimension)) for f in sorted(formulation)
                        if f in formulations for n, k in formulations[f].constants.items()}
    out["materials"] = _materials(case, {g: {p: _property(ds, g, p) for p, ds in a.properties.items()}
                                         for g, a in case.component.assign.items() if a.properties})
    own = _fixed(declared, case.component.groups).get(GROUPS, {})
    out[GROUPS] = {}
    for g, d in case.component.groups.items():
        built = {NAME: g}
        out[GROUPS][g] = {**{n: built[n] for n in _built_for(GROUPS, own.get(g, {}), built)},
                          DIMENSION: int(Fraction(d)), MATERIAL: material_name(case.component.assign[g].material)
                          if g in case.component.assign else None}
    out["conditions"], out["sources"] = {}, {}
    for step in case.steps.values():
        for g, cond in step.physics.conditions.items():
            out["conditions"][g] = {"kind": cond.kind, **{p: number(v) for p, v in (cond.model_extra or {}).items()}}
        for n, src in step.physics.sources.items():
            out["sources"][n] = {"kind": src.kind, "on": src.on,
                                 **{p: number(v) for p, v in (src.model_extra or {}).items()}}
    recipe = case.mesh.model_dump(mode="json", by_alias=True)
    out[MESH] = {key: number(recipe[key]) for key in settings(type(case.mesh)) if key in recipe}
    out["numerics"] = number(case.numerics.model_dump(mode="json"))
    return out


def _property(dataset: Any, group: str, prop: str) -> Any:
    """A property's value in ``group`` as the match resolves it (`inputs.valued`), in SI; `NoSingleValue`
    where it gives no single value there."""
    q = inputs.valued(dataset)
    return float(q.value) if q is not None else NoSingleValue(
        say("the {property} of {group} is a table or a model, which gives no single value at this case",
            property=prop, group=group))


#: The value's kind a line hands for a material's property, by the handle grammar (`inputs.handle`):
#: by its group, which `defs.engine.materials` gathers under the group's material (`_materials`).
BY_GROUP = "material"


def engine(name: str, units: Mapping[str, str], writer_input: form.WriterInput | None, made: form.Form | None,
           case: cases.Case, declared: Any) -> dict[str, Any]:
    """What ``name``, an engine, was given at one set (module docstring), by the names the layout
    declares under `engine`, ``declared`` (`[defs] names`, `[defs] given`): its name, its units, each
    group's section, the heading of the section of its input ``made`` that names it — `regions` the run
    adds, from the mesh's report — each line of its input, with the heading of the section holding it;
    and each table whose values it is given, each value as ``writer_input`` holds it, in its row's unit with
    its row's sign. Of a solve held back, which no input was written for, its name and units alone
    (workflow.md § 4). A name the layout declares that no value is built for is femkit's defect."""
    built: dict[str, Any] = {"name": name, "units": dict(units)}
    if writer_input is not None:
        built["groups"] = {g: {"section": heading(made, [inputs.handle("group", g)])} for g in case.component.groups}
        built["lines"] = [{"origin": line.address, "group": line.group,
                           "section": heading(made, [v.handle for v in line.spelled]), "keyword": line.row.keyword,
                           "value": signed(line.values[0].value, line.row.sign) if len(line.values) == 1 else
                           [signed(v.value, line.row.sign) for v in line.values]} for line in writer_input.lines]
    own = _built_for(ENGINE, _fixed(declared, case.component.groups).get(ENGINE, {}),
                     ("name", "units", "groups", "lines"))
    out = {n: built[n] for n in own if n in built}
    if writer_input is None:
        return out
    tables = {kind: table for table, kind in declared.given.items()}
    given: dict[str, dict[str, Any]] = {table: {} for table in declared.given}
    by_group: dict[str, dict[str, Any]] = {}
    for line in writer_input.lines:
        for v in line.values if line.made != form.PLACEHOLDER else ():   # a held body's: nothing of the case
            kind, *names = inputs.handled(v.handle)
            if kind not in tables:
                continue
            value = signed(v.value, line.row.sign)
            if kind == BY_GROUP:
                by_group.setdefault(names[0], {})[names[1]] = value
            elif len(names) > 1:
                given[tables[kind]].setdefault(names[0], {})[names[1]] = value
            else:
                given[tables[kind]][names[0]] = value
    if BY_GROUP in tables:
        given[tables[BY_GROUP]] = _materials(case, by_group)
    return {**out, **given}


def signed(value: Any, sign: int | None) -> Any:
    """A value as the engine was given it (translation.md § 9): in its row's unit, as handed, with its
    row's sign, which the engine's grammar writes it with; a word as itself."""
    if sign is not None and isinstance(value, (int, float, complex)) and not isinstance(value, bool):
        value = value * sign
    return plain(value)


def heading(made: form.Form | None, handles: Iterable[str]) -> str | None:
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


def no_single_value(values: Mapping[str, Any], at: str = "") -> list[tuple[str, Sentence]]:
    """Each value of ``values`` no single number stands for (`NoSingleValue`), by its chain, with why."""
    out: list[tuple[str, Sentence]] = []
    for name, held in values.items():
        chain = f"{at}.{name}" if at else name
        if isinstance(held, NoSingleValue):
            out.append((chain, held.why))
        elif isinstance(held, dict):
            out += no_single_value(held, chain)
    return out


REGISTERS = Registration(checks={component.KEY: _component, project.KEY: _reserved, translators.KEY: translator})
