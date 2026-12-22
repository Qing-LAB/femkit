"""An engine's folder, `femkit/data/engines/<engine>/`, and femkit's keys, `femkit/data/keys.toml`
(translation.md §§ 3–8, 11; definitions.md §§ 2.2, 4): their schema models, the engine the catalogue
assembles from an engine's files, and the load check of an engine.

**femkit's keys** (`KeyTable`, translation.md § 4) are declared once, as data: for each table of map
keys — the closed list of this model, `TABLES` — where its keys are declared, a field of a formulation,
a part's schema, or femkit's own values; how a key of it stands; and where its rows lie, each
formulation's map or `engine.toml`. The load check reads them, and the match by the same two readers
(`declared`, `schema_keys`), so a new key is data alone: neither writes a key's name.

**An engine's files** are its `engine.toml` (`EngineFile`, § 6.4) — its parser, its units, how it
takes lengths, its sections where its input is a file, what every input states and none states, the
formulations it solves, its route (definitions.md § 4), its fixed lines and defaults, the rows of
femkit's own values, and where it takes your own options: the help of a study's table named after it
and, where its input is a program, the calls of femkit's library for it that take them (models.md
§ 5.1; `Engine.places`) — and its map of each formulation it solves (`FormulationMap`, § 6.1), two
types of the catalogue, each by its model, read where the catalogue's one list says they lie. The
shape of each file is its model's: the fields of a row (`Row`) and the tables of a map key (`TABLES`)
are closed lists here, and no other file lists them. Two closed lists are shared with femkit's
programs, which cannot read these models: a group's levels, held by the stage programs' documents
module; and what a section is written for, held by the form of an engine's input, whose grammar
places a line by it. Each model reads them there.

**One checked engine** (`Engine`) is assembled from its `engine.toml` and its maps (`assembled`), what
lies in its own files checked there: each formulation it lists with its map, and each map's
formulation listed; its sections — `engine.toml`'s where its input is a file, the tables' layout's
where it is a program, never both — and each row's section among them. What its files name of other
files is checked between files, once every type of definition loaded (definitions.md § 2.2): the run
layer's table gives it a family of environments (`used`); its parser and solve entry are programs, each
formulation's module in its solve entry's chain, each hook a function of its parser (`programmed`);
its route (`routed`); and its rows held to femkit's keys at every level its routes keep that a key
may stand on — a condition's or a source's kind on the levels its formulation declares (models.md
§ 4.3) — each property's `body` row stating its placeholder (`kept`, `complete`). Every reader takes
an engine from the catalogue's `engines`: its parser from it (`Engine.parser_module`), and the readers
its adapter registers (`Engine.readers`, `Engine.read_version`), each imported here alone, by the
engine's name.

Keys a part's schema declares — the study's numerics — are the models', above this domain in the
layers' order: `schema check` holds the rows of those keys to the schemas the registry hands it, an
element family that cannot build the space of the formulation's unknown with no row (`building`;
definitions.md § 2.3; translation.md § 8). At load, such a table's rows are held to their own shape,
and a `when` naming one of its keys to a choice the map itself has a row for.
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from pathlib import PurePosixPath
from types import ModuleType
from typing import Annotated, Any, Callable, Iterable, Literal, Mapping, Union

from pydantic import Discriminator, Field, RootModel, Tag, field_validator, model_validator

from femkit.core.schema import Model, allowed, classes, key_path, placeholders, refuse
from femkit.core.sentence import Sentence, say
from femkit.core.units import UnitError, Units
from femkit.definitions.formulations import FAMILIES
from femkit.definitions.programs import is_path, module_of, reached
from femkit.definitions.stages import ENGINE, GIVES, RANKS
from femkit.programs import documents
from femkit.programs.engines import form
from femkit.programs.engines.program import tables
from femkit.programs.outputs import Reader, VersionReader, last_line

# ------------------------------------------------------------------ the closed lists

#: A group's level, the stage programs' documents module's closed list (translation.md § 4).
Level = Literal[documents.LEVELS]
#: What a section of an engine's input is written for, the form's closed list (translation.md § 6.4).
WrittenFor = Literal[form.WRITTEN_FOR]
#: The choice that stands for every choice no other row of the key names (translation.md § 4).
EVERY = "*"
#: What joins the values of a choice made of two keys, in the order the key's table states them.
JOINED = "/"
#: The table of femkit's own values, of `keys.toml` and of an engine's `engine.toml` (translation.md § 4):
#: its name, and the start of each of its keys' place, `femkit.<key>`.
FEMKIT = "femkit"
#: The tables of a map key (translation.md § 4), in the order a message lists them: the closed list.
TABLES = ("constants", "properties", "conditions", "sources", "meaning", "conventions", "steps", "numerics", FEMKIT)
Table = Literal[TABLES]
#: How an engine takes lengths (translation.md § 6.4): `scaled`, the mesh in your drawn unit and the engine
#: told the factor to metres; `drawn`, every value in your drawn unit, nothing rescaled.
SCALED, DRAWN = "scaled", "drawn"
Lengths = Literal[SCALED, DRAWN]


# ------------------------------------------------------------------ femkit's keys, `keys.toml`

class KeyTable(Model):
    """One table of map keys (translation.md § 4): what you write there, where its keys are
    declared, and how a key of it stands — the one declaration the load check, the writer input and
    the names under `defs` read."""

    describe: str = Field(description="what you write there, in one plain line")
    declared: Literal["formulation", "schema", "femkit"] = Field(
        description="where its keys are declared: a field of each formulation, a part's schema, or here, femkit's "
                    "own values")
    field: str | None = Field(default=None, description="the field of the formulation, or of the part's schema, that "
                                                        "declares them; none for the schema's own fields")
    part: str | None = Field(default=None, description="for a part's schema, its key, as the layout names it: "
                                                       "`models.study`")
    key: str | None = Field(default=None, description="the name of the table's one key, where the declared list holds "
                                                      "its choices; none where the table itself is the key")
    choices: bool = Field(default=False, description="the declared list holds the choices of one key: the table's "
                                                     "`key`, or the table itself")
    parameters: bool = Field(default=False, description="each declared entry's parameters add a last part to its "
                                                        "keys: `conditions.potential.value`; an entry with none is "
                                                        "its key alone")
    group: bool = Field(default=False, description="a key of it stands on a group: a row for each level")
    levels: bool = Field(default=False, description="a key of it stands on the levels its declared entry states, its "
                                                    "`levels`, alone; else, standing on a group, on every level",
                         json_schema_extra={"doc": "models.md § 4.3"})
    unspecified: bool = Field(default=False, description="each key's `body` row states its placeholder, "
                                                         "`unspecified`: what the engine is given in a body where the "
                                                         "physics reads no property",
                              json_schema_extra={"doc": "translation.md § 6.2"})
    space: str | None = Field(default=None, description="for a part's schema: the field, by its path under the table, "
                                                        "whose word is an element family; a choice whose family cannot "
                                                        "build the space of the formulation's unknown has no row",
                              json_schema_extra={"doc": "models.md § 6.4"})
    unit: Literal["value", "property"] | None = Field(
        default=None, description="where the unit of a key with no parameter is declared: the entry's `value`'s "
                                  "unit, or the property list's, by the key's name; none for a key with no value. A "
                                  "parameter's is its own `unit`")
    joined: list[str] = Field(default_factory=list, description="for a part's schema: each key whose choice joins "
                                                                "its fields' values with `/`, in their order")
    keys: dict[str, str] = Field(default_factory=dict, description="for femkit's own values: each key, with its unit; "
                                                               "an engine has a row of each it takes",
                                 json_schema_extra={"doc": "translation.md § 4"})
    rows: Literal["map", "engine"] = Field(description="where its rows lie: each formulation's map, under the "
                                                       "table's name; or `engine.toml`, under it")

    @model_validator(mode="after")
    def _declared(self) -> "KeyTable":
        problems: list[tuple[tuple, Sentence]] = []
        if self.declared == "femkit" and not self.keys:
            problems.append((("keys",), say("femkit's own values are declared here: each key, with its unit")))
        if self.declared != "femkit" and self.keys:
            problems.append((("keys",), say("keys declared elsewhere are never listed here")))
        if self.declared == "formulation" and self.field is None:
            problems.append((("field",), say("names the formulation's field that declares the keys")))
        if self.declared == "schema" and self.part is None:
            problems.append((("part",), say("names the part's schema that declares the keys")))
        problems += [((name,), say("a key standing on a group alone has {name}", name=name))
                     for name in ("levels", "unspecified") if getattr(self, name) and not self.group]
        if self.space is not None and self.declared != "schema":
            problems.append((("space",), say("names a field of a part's schema alone")))
        refuse("KeyTable", problems)
        return self


class KeyList(RootModel[dict[Table, KeyTable]]):
    """`femkit/data/keys.toml`: each table of map keys, by its name (translation.md § 4)."""

    model_config = {"frozen": True}

    @model_validator(mode="after")
    def _every_table(self) -> "KeyList":
        """Each table of a map key declared once, none left out, and its rows where its file's model
        holds a table of rows of its name (translation.md § 4)."""
        held = {"map": FormulationMap, "engine": EngineFile}
        problems = [((), say("{table} is declared nowhere: each table of a map key is declared here", table=t))
                    for t in TABLES if t not in self.root]
        problems += [((t, "rows"), say("{file} holds no table of rows {table}", file=k.rows, table=t))
                     for t, k in self.root.items() if k.rows in held and t not in held[k.rows].model_fields]
        refuse("KeyList", problems)
        return self


@dataclass(frozen=True)
class Key:
    """One map key as femkit declares it (translation.md § 4): its name, whether it stands on a group,
    its choices — none for a key with none — and the unit of its value, none for a key with no value.
    A key whose choice joins two keys' values holds each part's words, `parts`, none for a part of an
    open list, and its choices are those words with `*` in an open part's place. A key that stands on
    a group holds the levels it may stand on, `levels`, and whether its `body` row states its
    placeholder, `unspecified` (models.md § 4.3; translation.md § 6.2)."""

    name: str
    group: bool = False
    choices: frozenset[str] | None = None
    unit: str | None = None
    parts: tuple[frozenset[str] | None, ...] | None = None
    fields: tuple[str, ...] | None = None             # where it joins parts: each part's field, in their order
    levels: tuple[str, ...] = documents.LEVELS        # where it stands on a group: the levels it may stand on
    unspecified: bool = False                         # its `body` row states its placeholder
    said: str | None = None                           # its declaration's sentence, where it states one
    own: bool = False                                 # femkit's own value: a row only in an engine that takes it

    @property
    def valued(self) -> bool:
        return self.unit is not None

    def chooses(self, choice: str) -> bool:
        """Whether ``choice`` names a choice of it, or stands for every choice no other row names:
        one of its choices, `*`, or, where it joins parts, a word of each closed part and any of an
        open one."""
        if choice == EVERY or choice in (self.choices or ()):
            return True
        held = choice.split(JOINED)
        return self.parts is not None and len(held) == len(self.parts) and all(
            word == EVERY or (word != "" if words is None else word in words) for word, words in zip(held, self.parts))


def schema_keys(table: str, model: Any, field: str | None, joined: Iterable[str],
                exclude: Iterable[str] = ()) -> dict[str, Key]:
    """Each map key of ``table`` that a part's schema declares (translation.md § 4): the model of its
    field ``field`` — or the schema ``model`` itself, its fields but ``exclude``, those every part's
    file has — each field a key, `<table>.<field>`; a field holding a model a key for each of its own
    fields in turn, or, where ``joined`` names it, one key whose choice joins its fields' values with
    `/`, in their order; a field of a closed list of values a key with those choices; any other a key
    with a value, a plain number. What `schema check` holds the rows of such a table to (definitions.md
    § 2.3), and the keys the match makes the study's numerics' lines of (translation.md § 4)."""
    joined, exclude = set(joined), set(exclude)
    out: dict[str, Key] = {}

    def walk(m: Any, prefix: str, top: bool) -> None:
        for name, f in m.model_fields.items():
            if top and name in exclude:
                continue
            key, inner = f"{prefix}.{name}", classes(f.annotation)
            if inner and name in joined:
                parts = tuple(frozenset(map(str, allowed(g.annotation))) or None
                              for g in inner[0].model_fields.values())
                out[key] = Key(key, choices=frozenset(_joined(parts)), parts=parts, fields=tuple(inner[0].model_fields))
            elif inner:
                walk(inner[0], key, False)
            elif words := allowed(f.annotation):
                out[key] = Key(key, choices=frozenset(map(str, words)))
            else:
                out[key] = Key(key, unit="1")

    walk(classes(model.model_fields[field].annotation)[0] if field else model, table, True)
    return out


def building(keys: Mapping[str, Key], table: str, t: KeyTable, space: str) -> dict[str, Key]:
    """``keys``, the keys of ``table`` a part's schema declares (`schema_keys`), each choice whose
    element family — the word of the field ``t`` names, `space` — cannot build ``space``, the space of
    the formulation's unknown, taken out: no row is held for it, and a row of it names no choice
    (models.md § 6.4; translation.md § 8). The families and the space each builds are their one list's,
    `formulations.FAMILIES`."""
    if t.space is None:
        return dict(keys)
    out = dict(keys)
    whole = f"{table}.{t.space}"
    name, _, field = whole.rpartition(".")

    def built(words: frozenset[str] | None) -> frozenset[str] | None:
        return None if words is None else frozenset(w for w in words if w in FAMILIES and FAMILIES[w].name == space)

    if whole in out and out[whole].choices is not None:                # the family a key of its own
        out[whole] = Key(whole, choices=built(out[whole].choices))
    elif name in out and out[name].fields is not None and field in out[name].fields:   # a part of a joined key
        key = out[name]
        parts = tuple(built(words) if f == field else words for f, words in zip(key.fields, key.parts))
        out[name] = Key(name, choices=frozenset(_joined(parts)), parts=parts, fields=key.fields)
    return out


def _joined(parts: tuple[frozenset[str] | None, ...]) -> list[str]:
    """Each choice of a key that joins ``parts``: each closed part's words, `*` in an open part's
    place, joined by `/`, in the parts' order."""
    combos: list[tuple[str, ...]] = [()]
    for words in parts:
        combos = [(*c, w) for c in combos for w in (sorted(words) if words is not None else [EVERY])]
    return [JOINED.join(c) for c in combos]


def declared(keys: Mapping[str, KeyTable], formulation: Any, properties: Mapping[str, Any]) -> dict[str, Key]:
    """Each map key of the tables ``keys`` holds that ``formulation`` declares, and femkit's own
    values', by its name (translation.md § 4): read from the formulation's field each table names —
    its entries' names, each entry's parameters, or the words of one key's choices — with the unit of
    each value where the table says it is declared, its declaration's sentence, the levels it may stand
    on where the table says its entries state them, and whether its `body` row states its placeholder; a table a part's schema
    declares gives none here (`schema check`'s, definitions.md § 2.3). What the load check holds an
    engine's rows to, and the keys the match makes a step's kind and a physics' meaning lines of."""
    out: dict[str, Key] = {}
    for table, t in keys.items():
        if t.declared == "femkit":
            out |= {f"{table}.{name}": Key(f"{table}.{name}", unit=unit, own=True) for name, unit in t.keys.items()}
        elif t.declared == "formulation" and t.choices:
            held = getattr(formulation, t.field)
            words = [w for ws in held.values() for w in ws] if isinstance(held, Mapping) else list(held)
            name = f"{table}.{t.key}" if t.key else table
            out[name] = Key(name, t.group, frozenset(words))
        elif t.declared == "formulation":
            held = getattr(formulation, t.field)
            for entry, spec in (held.items() if isinstance(held, Mapping) else ((e, None) for e in held)):
                given = getattr(spec, "parameters", {}) if t.parameters else {}
                stands = {"levels": tuple(spec.levels)} if t.levels else {}
                out |= {f"{table}.{entry}.{p}": Key(f"{table}.{entry}.{p}", t.group, unit=ps.unit,
                                                    unspecified=t.unspecified, said=ps.description, **stands)
                        for p, ps in given.items()}
                if not given:
                    out[f"{table}.{entry}"] = Key(f"{table}.{entry}", t.group, unit=_unit(t, entry, spec, properties),
                                                  unspecified=t.unspecified, said=_said(t, entry, spec, properties),
                                                  **stands)
    return out


def _said(t: KeyTable, entry: str, spec: Any, properties: Mapping[str, Any]) -> str | None:
    """The sentence of a key with no parameter, where its table says it is declared: its entry's, or
    the property list's, by the entry's name; none where neither states one."""
    if t.unit == "property":
        return properties[entry].description if entry in properties else None
    return getattr(spec, "description", None)


def _unit(t: KeyTable, entry: str, spec: Any, properties: Mapping[str, Any]) -> str | None:
    """The unit of the value of a key with no parameter, where its table says it is declared: its
    entry's `value`'s, or the property list's, by the entry's name; none for a key with no value."""
    if t.unit == "value":
        return spec.value.unit
    if t.unit == "property":
        return properties[entry].unit if entry in properties else None
    return None


# ------------------------------------------------------------------ a row

class Unspecified(Model):
    """A property's placeholder (translation.md § 6.2): what the engine is given in a body where the
    physics reads no property, such as a body held at a potential (models.md § 4.3; materials.md § 6) —
    its value, in its row's unit, written in its row's section for that body alone; or none, where the
    engine's input needs none — and why. No answer depends on it."""

    value: float | None = Field(default=None, description="the value written for that body alone, in the row's unit")
    none: bool = Field(default=False, description="true where the engine's input needs no value there")
    why: str = Field(min_length=1, description="why the engine's input needs a value there, or needs none, in one "
                                               "plain sentence")

    @model_validator(mode="after")
    def _one(self) -> "Unspecified":
        refuse("Unspecified", [] if (self.value is None) == self.none else [
            ((), say("states its {value}, or {none} where the engine needs none: one of them", value="value",
                     none="none = true"))])
        return self


class Row(Model):
    """One row of a map (translation.md § 6.2): what one engine does with one key, at one level of
    group or for one choice — where and how it writes the line, or, where the engine lacks it, why
    (`lacks`)."""

    section: str | None = Field(default=None, description="the section of the engine's input its line goes in, one of "
                                                          "its input's sections; for every row but one the engine "
                                                          "lacks")
    keyword: str | None = Field(default=None, min_length=1, description="the engine's keyword, the key in its section, "
                                                                        "where the line spells a value or a word")
    word: str | None = Field(default=None, min_length=1, description="the engine's own word for a choice, as the engine "
                                                                     "writes its words")
    sign: Literal[1, -1] | None = Field(default=None, description="`1`, or `-1` where the engine's keyword takes "
                                                                  "femkit's value negated; with `keyword` and a value")
    unit: str | None = Field(default=None, min_length=1, description="the unit the keyword takes, which femkit converts "
                                                                     "the value into; with `keyword` and a value")
    when: dict[str, str] = Field(default_factory=dict, description="the choice of another key this row needs, by that "
                                                                   "key's map key: `{ \"numerics.solver.kind\" = "
                                                                   "\"iterative\" }`")
    lacks: str | None = Field(default=None, min_length=1, description="where the engine lacks the line: why, in the "
                                                                      "engine's own plain words, in one sentence; the "
                                                                      "line is not written, and its solve held back")
    unspecified: Unspecified | None = Field(default=None, description="on a property's `body` row: the placeholder the "
                                            "engine is given where the property is unspecified",
                                            json_schema_extra={"doc": "translation.md § 6.2"})
    hook: str | None = Field(default=None, min_length=1, description="the name of the parser's function that spells "
                                                                     "the line, where data cannot spell it")

    @model_validator(mode="after")
    def _written(self) -> "Row":
        """What the row lacks (translation.md § 6.2): the section its line goes in, where it writes the
        line — every row but one the engine lacks, `lacks`; and its sign, its unit and its keyword
        together."""
        problems: list[tuple[tuple, Sentence]] = []
        if self.lacks is None and self.section is None:
            problems.append((("section",), say("a row names the section its line goes in, or why the engine lacks the "
                                               "line, in its {lacks}", lacks="lacks")))
        if (self.sign is None) != (self.unit is None):
            problems.append((("sign" if self.sign is None else "unit",), say("{sign} and {unit} come together, with a "
                                                                             "keyword that takes a value",
                                                                             sign="sign", unit="unit")))
        elif self.sign is not None and self.keyword is None:
            problems.append((("keyword",), say("a row with a {sign} and a {unit} names the keyword that takes its value",
                                               sign="sign", unit="unit")))
        refuse("Row", problems)
        return self

    @property
    def written(self) -> bool:
        """Whether its line is written: every row but one the engine lacks."""
        return self.lacks is None


def _which(held: Any) -> str:
    """Whether a value of a table of rows is one row — a row, or a table holding a value no table of
    rows holds, its section or its reason among them — or a table of rows, by level, choice or key
    part."""
    if isinstance(held, Row) or (isinstance(held, Mapping) and any(
            not isinstance(v, (Mapping, Row, Rows)) for v in held.values())):
        return "row"
    return "rows"


class Rows(RootModel[dict[str, Annotated[Union[Annotated[Row, Tag("row")], Annotated["Rows", Tag("rows")]],
                                         Discriminator(_which)]]]):
    """A table of a map's rows: each part of a map key after its table, then each level of group or
    choice, down to its rows (translation.md §§ 4, 6.1)."""

    model_config = {"frozen": True}

    def flat(self, at: tuple[str, ...] = ()) -> list[tuple[tuple[str, ...], Row]]:
        """Each row, with its place under the table: its key's parts, then its level or its choice."""
        out: list[tuple[tuple[str, ...], Row]] = []
        for name, held in self.root.items():
            out += [((*at, name), held)] if isinstance(held, Row) else held.flat((*at, name))
        return out


Rows.model_rebuild()


def _rows(description: str) -> Any:
    return Field(default_factory=lambda: Rows({}), description=description)


Value = Union[bool, int, float, str]


class Fixed(Model):
    """A line every input of the formulation, or of the engine, states, whatever you wrote
    (translation.md § 6.3): its section, its keyword, and its value or the engine's own word; why it
    holds, written above its line; `when` where it holds for one choice alone."""

    section: str = Field(description="the section of the engine's input it goes in")
    keyword: str = Field(min_length=1, description="the engine's keyword")
    value: Value | list[str] | None = Field(default=None, description="its value, as the grammar spells every value")
    word: str | None = Field(default=None, min_length=1, description="or the engine's own word, as it writes its words")
    when: dict[str, str] = Field(default_factory=dict, description="the choice of a key it holds for, by the key's map "
                                                                   "key; none: it always holds")
    why: str = Field(min_length=1, description="why it holds, in words, written above its line")

    @model_validator(mode="after")
    def _one(self) -> "Fixed":
        refuse(type(self).__name__, [] if (self.value is None) != (self.word is None) else [
            ((), say("states its {value} or its {word}, one of them", value="value", word="word"))])
        return self

    @property
    def stated(self) -> Any:
        """What its line spells: its value, or the engine's word."""
        return self.value if self.value is not None else self.word


class Default(Fixed):
    """A value the engine reads that no file of yours states, with why it holds (translation.md
    § 6.3): a fixed line with its reason, which the preview shows as a default."""

    value: Value | None = Field(default=None, description="its value, in the engine's units")


# ------------------------------------------------------------------ its route

class RouteStage(Model):
    """One stage of a route: a stage kind with its tool (definitions.md § 4)."""

    kind: str = Field(description="the stage kind, one the route composes, as `stages.toml` declares it")
    tool: str = Field(description="its tool, by its name among the declarations of its kind's tools: a mesher or a "
                                  "converter")


class MeshRoute(Model):
    """A route to the mesh: its stages in order, at least one (definitions.md § 4)."""

    stages: list[RouteStage] = Field(description="the stages that realise the mesh, in order: at least one")

    @model_validator(mode="after")
    def _one_stage(self) -> "MeshRoute":
        refuse("MeshRoute", [(("stages",), say("a route has at least one stage: each stage is its own, and no route "
                                               "places the mesh inside another"))] if not self.stages else [])
        return self


class MeshRoutes(Model):
    geometry: MeshRoute = Field(description="its route to a mesh from the geometry")
    given: MeshRoute | None = Field(default=None, description="its route to a mesh the component's script writes; "
                                                              "absent: a study whose component writes its own mesh is "
                                                              "refused in this engine")


class Solving(Model):
    """The solve of an engine's route (definitions.md § 4): the kind that realises it, how it runs its
    case's loop, and, for an engine that reads a mesh cut into one part per process, the cut."""

    kind: str = Field(description="the stage kind that realises the solve, one `stages.toml` declares")
    loop: Literal["femkit", "engine"] = Field(description="how it runs its case's loop: `femkit`, the engine run on "
                                              "each set in turn, a run of sets; `engine`, its own solve looping",
                                              json_schema_extra={"doc": "definitions.md § 4"})
    cut: list[str] | None = Field(default=None, min_length=1, description="the command that cuts the solve's mesh for "
                                  "the process count prep fixed, run in the solve's own run where it runs on more than "
                                  "one process; none: its mesh is read whole", json_schema_extra={"doc": "jobs.md § 4"})

    @field_validator("loop")
    @classmethod
    def _loop(cls, value: str) -> str:
        """`engine` is declared only where measured: until a solve that loops by itself is built, a
        route declaring it does not load (definitions.md § 4)."""
        if value == "engine":
            raise ValueError(say("{engine}: a solve that loops by itself is not built yet; declare {femkit}, the "
                                 "engine run on each set in turn", engine="engine", femkit="femkit"))
        return value


class Route(Model):
    """An engine's route (definitions.md § 4): its routes to the mesh, and its solve."""

    mesh: MeshRoutes = Field(description="how the engine realises the mesh")
    solve: Solving = Field(description="the solve: the kind that realises it")


def mesh_route(r: Route, given: bool) -> MeshRoute | None:
    """The route to the mesh a case takes: to a mesh the component's script writes where ``given``,
    else from the geometry (geometry.md § 3; mesh.md § 3); None where the engine has no route to a mesh the
    script writes — the one reader of a route (definitions.md § 4)."""
    return r.mesh.given if given else r.mesh.geometry


def composed(r: Route, phase: str, given: bool) -> list[tuple[str, str | None]]:
    """The stages ``r`` composes for the phase ``phase`` — the route's table of that name
    (definitions.md § 4): for the mesh, the route the case's mesh takes, each stage a kind with its
    tool, none where the engine has no such route; for the solve, its kind, its tool the engine the
    request names."""
    held = getattr(r, phase)
    if isinstance(held, MeshRoutes):
        taken = mesh_route(r, given)
        return [(s.kind, s.tool) for s in (taken.stages if taken is not None else [])]
    return [(held.kind, None)]


# ------------------------------------------------------------------ engine.toml and a formulation's map

class EngineParser(Model):
    """An engine's parser (models.md § 9.1): its path in `programs.toml`, and, for an engine whose
    input is a program, its solve entry, `solve`, which runs femkit's main loop (translation.md § 12).
    Where its read runs is the run layer's one table's (jobs.md § 1.3)."""

    path: str = Field(description="its path from femkit/, an entry of `programs.toml`")
    solve: str | None = Field(default=None, description="for an engine whose input is a program, its solve entry, "
                                                        "which runs femkit's main loop, by its path, an entry of "
                                                        "`programs.toml`; the form's command names it `{solve}`",
                              json_schema_extra={"doc": "workflow.md § 2.1"})

    def formulation(self, name: str) -> str | None:
        """The path of the module of the formulation ``name`` beside the solve entry, in its
        `formulations/` folder, the module the entry hands femkit's main loop by the formulation's
        name (translation.md §§ 11, 12.3); None for an engine whose input is no program."""
        return None if self.solve is None else str(PurePosixPath(self.solve).parent / FORMULATIONS / f"{name}.py")

    def gives(self) -> dict[str, str]:
        """Each program the engine gives its stages' commands, by the placeholder that names it
        (`stages.GIVES`, workflow.md § 2.1): `{parser}`, its parser; `{solve}`, its solve entry, where
        its input is a program — none it leaves out."""
        found = dict(zip(GIVES, (self.path, self.solve)))
        return {name: path for name, path in found.items() if path is not None}


#: The folder beside an engine's solve entry that holds one module for each formulation (translation.md
#: § 11).
FORMULATIONS = "formulations"


class EngineFile(Model):
    """`femkit/data/engines/<engine>/engine.toml`: what holds for every formulation of the engine
    (translation.md § 6.4). Its map of each formulation lies beside it, `formulations/<name>.toml`."""

    parser: EngineParser = Field(description="its parser, and its solve entry where its input is a program",
                                 json_schema_extra={"doc": "models.md § 9.1"})
    units: dict[str, str] = Field(description="the engine's unit for each base dimension")
    lengths: Lengths = Field(description="how it takes lengths: `scaled`, the mesh in your drawn unit and the engine "
                                         "told the factor to metres, each value in its row's unit; or "
                                         "`drawn`, every value in its row's unit with each metre read as your drawn "
                                         "unit, nothing rescaled", json_schema_extra={"doc": "translation.md § 6.4"})
    sections: dict[str, WrittenFor] = Field(default_factory=dict, description="where its input is a file, the closed "
                                            "list of its input's sections, in the order the input holds them, each "
                                            "with what it is written for: the case, each step, each physics or each "
                                            "group; none where its input is a program, whose sections are the tables' "
                                            "layout's", json_schema_extra={"doc": "translation.md § 6.4"})
    states: list[str] = Field(default_factory=list, description="what every input states: each value femkit hands, by "
                                                                "its handle (`mesh`, `default:<name>`), with its line")
    forbids: list[str] = Field(default_factory=list, description="the keywords no input of it states")
    formulations: list[str] = Field(min_length=1, description="the formulations it solves, each with its map beside "
                                                              "this file")
    route: Route = Field(description="its route: how the phases become its stages",
                         json_schema_extra={"doc": "definitions.md § 4"})
    fixed: list[Fixed] = Field(default_factory=list, description="the lines every input of every formulation states")
    defaults: dict[str, Default] = Field(default_factory=dict, description="the defaults of every formulation, each by "
                                                                           "its name")
    femkit: Rows = _rows("the row of each of femkit's own values, by its key's name in `keys.toml`")
    options: str | None = Field(default=None, description="the help of the study's table named after it, of its own "
                                "options, which its writer places as you write them: in one plain line; none where "
                                "it takes none", json_schema_extra={"doc": "models.md § 5.1"})
    calls: dict[str, str] = Field(default_factory=dict, description="where its input is a program, each call of "
                                  "femkit's library for it that takes your own options, by the name the study's table "
                                  "gives it: the engine's function it calls, which takes each as a keyword argument "
                                  "after femkit's own; none where its input is a file, whose own options go in its "
                                  "sections", json_schema_extra={"doc": "translation.md § 12.1"})

    @property
    def program(self) -> bool:
        """Whether its input is a program: its parser names a solve entry (translation.md § 12)."""
        return self.parser.solve is not None


class FormulationMap(Model):
    """`femkit/data/engines/<engine>/formulations/<formulation>.toml`: the engine's map of one
    formulation (translation.md § 6.1) — a row for every key of the formulation, and of `meaning`,
    `conventions`, `steps` and `numerics`, at the levels and choices the load check holds it to (§ 8);
    its fixed lines and defaults; and the files a solve of it writes. A key that stands on a group has
    a row for each level it may stand on that the engine's routes keep, a key with choices a row for
    each choice that can be built, and any other key one row, its own table."""

    schema_: Literal[1] = Field(alias="schema", description="the shape of this file",
                                json_schema_extra={"doc": "models.md § 2"})
    writes: list[str] = Field(min_length=1, description="the files a solve of it writes, by their artifact types")
    fixed: list[Fixed] = Field(default_factory=list, description="each line every input of this formulation states")
    defaults: dict[str, Default] = Field(default_factory=dict, description="each value the engine reads that no file of "
                                                                           "yours states, with why it holds")
    constants: Rows = _rows("a row for each of the formulation's constants")
    properties: Rows = _rows("a row for each material property it reads, at each level")
    conditions: Rows = _rows("a row for each condition kind's parameter, or kind with none, at each level")
    sources: Rows = _rows("a row for each source kind's parameter, at each level")
    meaning: Rows = _rows("a row for each meaning of a dimension")
    conventions: Rows = _rows("a row for each convention the formulation asks for")
    steps: Rows = _rows("a row for each step kind")
    numerics: Rows = _rows("a row for each choice of the element and the solver, and for the solver's tolerance")

    def rows(self) -> list[tuple[tuple[str, ...], Row]]:
        """Each row, with its place in the file: its table, its key's parts, then its level or choice."""
        return [((table, *at), row) for table in TABLES if table in type(self).model_fields
                for at, row in getattr(self, table).flat()]


# ------------------------------------------------------------------ one engine, loaded

@dataclass(frozen=True)
class Engine:
    """One engine, as its one loader returns it, checked (translation.md §§ 3, 8): its name, its
    `engine.toml`, its map of each formulation it solves, and its input's sections, each with what it
    is written for — `engine.toml`'s where its input is a file, the tables' layout's where it is a
    program; and what its adapter registers (`adapter`, translation.md § 11): its readers of its own
    output, each by its ID, and the reader of its version command's version."""

    name: str
    declared: EngineFile
    maps: Mapping[str, FormulationMap]
    sections: Mapping[str, str]
    readers: Mapping[str, Reader]
    read_version: VersionReader

    @property
    def route(self) -> Route:
        return self.declared.route

    @property
    def parser(self) -> EngineParser:
        return self.declared.parser

    @property
    def units(self) -> dict[str, str]:
        return self.declared.units

    @property
    def places(self) -> tuple[str, ...]:
        """Where its own options go, each by the name a study's table under its name gives it (models.md
        § 5.1): each call of femkit's library for it that takes them, where its input is a program; else
        each section of its input."""
        return tuple(self.declared.calls) if self.declared.program else tuple(self.sections)

    def grouped(self, place: str) -> bool:
        """Whether its own options at ``place`` are given for each group: a section of its input written
        for each group, where its input is a file (models.md § 5.1)."""
        return not self.declared.program and self.sections.get(place) == form.GROUP

    @property
    def parser_module(self) -> ModuleType:
        """Its parser, the module its `[parser] path` names — imported here alone (models.md § 9.1)."""
        return importlib.import_module(module_of(self.parser.path))


#: Where an engine's adapter lies, by the engine's name, as its folder in `femkit/data/engines/` declares
#: it (translation.md § 11): its readers, imported by that name alone, never found by a search.
ADAPTER = "femkit.programs.engines.{name}.readers"


def adapter(name: str) -> tuple[dict[str, Reader], VersionReader, list[tuple[str, Sentence]]]:
    """What the engine ``name``'s adapter registers (translation.md § 11): its readers, `READERS`; its
    version reader, `read_version`, or the last line where it registers none; and, where it does not
    load or registers no `READERS`, that, at its `engine.toml` — so an engine's readers load together
    with it, or its declaration fails to load."""
    module = ADAPTER.format(name=name)
    try:
        held = importlib.import_module(module)
    except ImportError as exc:
        return {}, last_line, [("", say("its readers, {module}, do not load: {why}", module=module,
                                        why=Sentence.plain(str(exc))))]
    if not isinstance(getattr(held, "READERS", None), dict):
        return {}, last_line, [("", say("its readers, {module}, register no {readers}", module=module,
                                        readers="READERS"))]
    return dict(held.READERS), getattr(held, "read_version", last_line), []


#: A file's problems, each at its key: those of an engine's `engine.toml`, by None, and of its map of a
#: formulation, by the formulation's name.
Problems = dict[str | None, list[tuple[str, Sentence]]]


def assembled(name: str, declared_: EngineFile, maps: Mapping[str, FormulationMap]) -> tuple[Engine, Problems]:
    """The engine ``name`` from its `engine.toml` and its maps, each by its formulation (translation.md
    § 3), and what is wrong within its own files: a formulation it lists with no map, or a map of a
    formulation it does not list; its sections — `engine.toml`'s where its input is a file, the
    tables' layout's where it is a program, never both; calls for your own options, where its input is
    a program alone (models.md § 5.1); and each row's, fixed line's and default's section one of them
    (translation.md §§ 6.4, 8); and its adapter, which loads with it (`adapter`)."""
    found: Problems = {}
    readers, read_version, own = adapter(name)
    own += [(f"formulations[{n}]", say("{formulation} has no map beside its {file}", formulation=f, file="engine.toml"))
           for n, f in enumerate(declared_.formulations) if f not in maps]
    for f in maps:
        if f not in declared_.formulations:
            found[f] = [("", say("its formulation, {formulation}, is none the engine's {file} lists", formulation=f,
                                 file="engine.toml"))]
    if declared_.program:
        sections: Mapping[str, str] = tables.SECTIONS
        if declared_.sections:
            own.append(("sections", say("an engine whose input is a program takes its sections from the tables' "
                                        "layout, and lists none")))
    else:
        sections = declared_.sections
        if not sections:
            own.append(("sections", say("an engine whose input is a file lists its sections, each with what it is "
                                        "written for")))
        if declared_.calls:
            own.append(("calls", say("an engine whose input is a file takes your own options in its sections, and "
                                     "lists no calls")))
    if sections:
        own += _sectioned(declared_.fixed, declared_.defaults, [((FEMKIT, *at), r) for at, r in declared_.femkit.flat()],
                          sections)
        for f, m in maps.items():
            problems = _sectioned(m.fixed, m.defaults, m.rows(), sections)
            if problems:
                found.setdefault(f, []).extend(problems)
    if own:
        found[None] = own
    return Engine(name=name, declared=declared_, maps=dict(maps), sections=dict(sections), readers=readers,
                  read_version=read_version), found


def _sectioned(fixed: list[Fixed], defaults: Mapping[str, Default], rows: Iterable[tuple[tuple[str, ...], Row]],
               sections: Mapping[str, str]) -> list[tuple[str, Sentence]]:
    """Each section a file's fixed lines, defaults and rows name that is none of the engine's
    ``sections``, at its key (translation.md § 8: "its `section` is one of its input's sections")."""
    named = [(("fixed", n), f.section) for n, f in enumerate(fixed)]
    named += [(("defaults", name), d.section) for name, d in defaults.items()]
    named += [(place, r.section) for place, r in rows]
    return [(key_path((*place, "section")), say("{section} is none of its input's sections (they are: {sections})",
                                                section=section, sections=list(sections)))
            for place, section in named if section is not None and section not in sections]


# ------------------------------------------------------------------ what its files name of other files

def used(name: str, tools: Any) -> Problems:
    """The run layer's table gives the engine ``name`` a family of environments: a map no environment
    uses is refused, at its `engine.toml` (translation.md § 8)."""
    return {} if name in tools.engines else {None: [("", say(
        "no environment runs {engine}: the run layer's table, {file}, gives it no family, so its map is one "
        "no environment uses", engine=name, file="jobs/tools.toml"))]}


def programmed(engine: Engine, programs: Mapping[str, Any]) -> Problems:
    """What the engine names of femkit's programs, by the file it is said in (definitions.md § 2.2;
    translation.md §§ 8, 11, 12.3): its parser and its solve entry each a path entry of
    `programs.toml`; the module of each formulation it lists among those its solve entry's chain
    reaches; each hook a row names a function its parser has; and, for a parser that writes its
    sections' headings (`HEADINGS`), a heading for each section its `engine.toml` declares."""
    p = engine.parser
    out: Problems = {}
    own = [(f"parser.{key}", say("{program} is none of femkit's programs in `programs.toml`", program=path))
           for key, path in (("path", p.path), ("solve", p.solve))
           if path is not None and not (is_path(path) and path in programs)]
    if p.solve is not None and p.solve in programs:
        chain = reached(programs, [p.solve])
        own += [(f"formulations[{n}]", say("its module, {module}, is none of the modules its solve entry, {entry}, "
                                           "runs with", module=p.formulation(f), entry=p.solve))
                for n, f in enumerate(engine.declared.formulations) if p.formulation(f) not in chain]
    hooked = [(None, (FEMKIT, *at), r.hook) for at, r in engine.declared.femkit.flat() if r.hook]
    hooked += [(f, at, r.hook) for f, m in engine.maps.items() for at, r in m.rows() if r.hook]
    if not any(k == "parser.path" for k, _ in own):
        parser = engine.parser_module
        for file, at, hook in hooked:
            if not callable(getattr(parser, hook, None)):
                out.setdefault(file, []).append((key_path((*at, "hook")), say("{hook} is no function of its parser, "
                                                                           "{parser}", hook=hook, parser=p.path)))
        headings = getattr(parser, "HEADINGS", None)    # a file's parser: the heading it writes for each section
        if headings is not None:
            own += [(f"sections.{name}", say("its parser, {parser}, writes no heading for {section}", parser=p.path,
                                             section=name)) for name in engine.declared.sections if name not in headings]
    if own:
        out.setdefault(None, [])[:0] = own
    return out


def routed(engine: Engine, stages: Any, tools: Callable[[str], Mapping[str, Any]]) -> Problems:
    """What is wrong with the engine's route (definitions.md §§ 2.2, 4), at its keys in
    `engine.toml`: each stage a kind the route composes, its tool among the declarations of its
    kind's tools, whose inputs the geometry or a stage before it gives by type, no kind twice in one
    route; the solve's kind one its phase can hold — one the route composes, its tool the engine —
    its cut naming the process count and the solve's inputs alone. ``tools`` gives the declarations
    of a kind's tools, by the type its kind names."""
    r = engine.route
    before: list[str] = []                       # the kinds every engine's stages begin with, before its route's
    for phase in stages.phases.values():
        if phase.route:
            break
        before += phase.kinds or []
    stated = {t for k in before for t in stages.kinds[k].stated_outputs().values()}
    asked = {t for k in before for t in stages.kinds[k].asked.values()}
    problems: list[tuple[str, Sentence]] = []
    solve = stages.kinds.get(r.solve.kind)
    if solve is None:
        problems.append(("route.solve.kind", say("{kind} is no kind `stages.toml` declares", kind=r.solve.kind)))
    elif r.solve.kind not in stages.routed() or solve.tool != ENGINE:
        problems.append(("route.solve.kind", say("{kind} is no kind the solve can hold: one the engine's route "
                                                 "composes, whose tool is the engine", kind=r.solve.kind)))
    elif r.solve.cut is not None:                # the cut names the process count and the solve's inputs alone
        named = {n for a in r.solve.cut for n, _ in placeholders(a)} - {RANKS} - set(solve.stated_inputs())
        if named:
            problems.append(("route.solve.cut", say("{names}: neither {ranks} nor an input of the solve",
                                                    names=sorted("{%s}" % n for n in named), ranks="{ranks}")))
    # What the geometry gives only when asked — the script's own mesh — counts as given on the route a
    # case takes where the script writes its own mesh alone (`mesh_route`).
    for route_name in type(r.mesh).model_fields:
        taken = getattr(r.mesh, route_name)
        if taken is None:                        # no route to a mesh the script writes
            continue
        given = stated | (asked if taken is mesh_route(r, True) else set())
        seen: set[str] = set()
        for i, s in enumerate(taken.stages):
            at = f"route.mesh.{route_name}.stages[{i}]"
            kind = stages.kinds.get(s.kind)
            if kind is None or s.kind not in stages.routed():
                problems.append((at, say("{kind} is no kind the engine's route composes", kind=s.kind)))
                continue
            if s.kind in seen:
                problems.append((at, say("the kind {kind} twice in one route", kind=s.kind)))
            seen.add(s.kind)
            decl = tools(kind.tool).get(s.tool)
            if decl is None:
                problems.append((at, say("{tool} is none of the {tools}", tool=s.tool, tools=kind.tool)))
                continue
            lacking = sorted(set(decl.reads.values()) - given)
            if lacking:
                problems.append((at, say("{tool} reads {types}, which neither the geometry nor a stage before it "
                                         "gives", tool=s.tool, types=lacking)))
            given |= set(decl.writes.values()) | {decl.reads[r] for r in decl.gives_from().values()}
    return {None: problems} if problems else {}


def stages_kept(taken: MeshRoute | None, stages: Any, tools: Callable[[str], Mapping[str, Any]], frame: int
                ) -> list[tuple[str, str, list[str]]]:
    """Each stage of a route to the mesh, ``taken``, its kind and its tool, with the levels it keeps in
    a frame of dimension ``frame`` — its tool's `keeps` for that frame, none for a tool that is none of
    its kind's (translation.md § 5; definitions.md § 4); none for no route."""
    out = []
    for s in taken.stages if taken is not None else ():
        kind = stages.kinds.get(s.kind)
        decl = tools(kind.tool).get(s.tool) if kind is not None and kind.tool is not None else None
        out.append((s.kind, s.tool, list(decl.kept(frame)) if decl is not None else []))
    return out


def common(held: list[tuple[str, str, list[str]]]) -> list[str]:
    """The levels a route keeps, from each of its stages with the levels it keeps (`stages_kept`): those
    every stage keeps, in the levels' order; none for no route (translation.md § 5; definitions.md § 4).
    The one answer the load check and the match read."""
    return [level for level in documents.LEVELS if held and all(level in levels for _, _, levels in held)]


def kept(taken: MeshRoute | None, stages: Any, tools: Callable[[str], Mapping[str, Any]], frame: int) -> list[str]:
    """The levels a route to the mesh, ``taken``, keeps in a frame of dimension ``frame`` (`common`)."""
    return common(stages_kept(taken, stages, tools, frame))


def keeps(engine: Engine, stages: Any, tools: Callable[[str], Mapping[str, Any]]) -> list[str]:
    """The levels some route of the engine keeps, in some frame — those its map has a row at for each
    key that stands on a group (translation.md § 8)."""
    routes = [r for name in type(engine.route.mesh).model_fields if (r := getattr(engine.route.mesh, name)) is not None]
    frames = {int(f) for r in routes for s in r.stages if (k := stages.kinds.get(s.kind)) is not None
              and (decl := tools(k.tool).get(s.tool) if k.tool is not None else None) is not None for f in decl.keeps}
    held = {level for r in routes for frame in frames for level in kept(r, stages, tools, frame)}
    return [level for level in documents.LEVELS if level in held]


def complete(engine: Engine, keys: Mapping[str, KeyTable], formulations: Mapping[str, Any],
             properties: Mapping[str, Any], units: Units, artifacts: Mapping[str, Any],
             levels: list[str]) -> Problems:
    """The engine's rows held to femkit's keys (translation.md § 8), by the file each problem is in:
    every key a formulation it solves declares, at every level ``levels`` holds — those some route of
    it keeps — that the key may stand on, and at every choice, has a row; each of femkit's own values
    a row where the engine takes it; every row names a key, a level its key may stand on and a choice that exist; every
    property's `body` row states its placeholder; each `when`, on every row, fixed line and default that has
    one, names a key and a choice that exist; a row's `unit` measures what its key's unit measures,
    and a written row of a key with a value names its keyword, its sign and its unit; each formulation
    it lists is one femkit declares; each artifact type its maps say a solve writes is one
    `artifacts.toml` declares. A table a part's schema declares is held to its own shape here, and its
    keys to the schema by `schema check` (definitions.md § 2.3)."""
    out: Problems = {}
    tables_of = {kind: {t: kt for t, kt in keys.items() if kt.declared == kind} for kind in ("femkit", "formulation")}
    own = [(f"formulations[{n}]", say("{formulation} is no formulation femkit declares", formulation=f))
           for n, f in enumerate(engine.declared.formulations) if f not in formulations]
    own += held_to(declared(tables_of["femkit"], None, properties),
                 [((table, *at), r) for table, k in keys.items() if k.rows == "engine"
                  for at, r in getattr(engine.declared, table).flat()], levels, units)
    whens = [(("fixed", n), f.when) for n, f in enumerate(engine.declared.fixed)]
    whens += [(("defaults", name), d.when) for name, d in engine.declared.defaults.items()]
    every: dict[str, frozenset[str] | None] = {}       # the choices of every map, which engine.toml's `when` may name
    for name, m in engine.maps.items():
        problems = [(f"writes[{n}]", say("{type} is no artifact type `artifacts.toml` declares", type=t))
                    for n, t in enumerate(m.writes) if t not in artifacts]
        f = formulations.get(name)
        if f is not None:
            held = declared(tables_of["formulation"], f, properties)
            problems += held_to(held, [(place, r) for place, r in m.rows() if place[0] in tables_of["formulation"]],
                                levels, units)
            choices = _choices(held, m, keys)
            for key, words in choices.items():
                every[key] = frozenset({*(every.get(key) or ()), *(words or ())})
            mine = [(("fixed", n), x.when) for n, x in enumerate(m.fixed)]
            mine += [(("defaults", d), x.when) for d, x in m.defaults.items()]
            mine += [(place, r.when) for place, r in m.rows()]
            problems += _whens(mine, choices)
            problems += _collisions(m.rows(), [*m.fixed, *m.defaults.values(), *engine.declared.fixed,
                                               *engine.declared.defaults.values()], choices)
        if problems:
            out[name] = problems
    own += _whens(whens, every)
    own += _collisions([((FEMKIT, *at), r) for at, r in engine.declared.femkit.flat()],
                       [*engine.declared.fixed, *engine.declared.defaults.values()], {})
    if own:
        out[None] = own
    return out


def _collisions(rows: Iterable[tuple[tuple[str, ...], "Row"]], lines: list[Fixed],
                choices: Mapping[str, frozenset[str] | None]) -> list[tuple[str, Sentence]]:
    """Each row writing the keyword a fixed line or a default of ``lines`` writes in the same section,
    at the row (translation.md § 8): two values for one keyword, the engine taking one without a word
    — unless the two can never hold for one input, a choice of one key each holds for differing: the
    row's own choice, by ``choices``, or a `when`."""
    out = []
    for place, r in rows:
        if r.section is None or r.keyword is None:
            continue
        key, last = ".".join(place[:-1]), place[-1]
        holds = {**({key: last} if last != EVERY and last in (choices.get(key) or ()) else {}), **r.when}
        for f in lines:
            apart = any(k in holds and holds[k] != v for k, v in f.when.items())
            if f.section == r.section and f.keyword.lower() == r.keyword.lower() and not apart:
                out.append((key_path(place), say("writes {keyword} in {section}, which a fixed line or a default "
                                                 "writes there too: the input would hold two values for one keyword",
                                                 keyword=r.keyword, section=r.section)))
                break
    return out


def _choices(held: Mapping[str, Key], m: FormulationMap, keys: Mapping[str, KeyTable]
             ) -> dict[str, frozenset[str] | None]:
    """Each key a `when` may name, with the choices it may name: each key the formulation declares
    with choices; and each key of a table a part's schema declares, with the choices the map's own
    rows name for it — a row's last part a choice of the key its other parts name — which `schema
    check` holds to the schema (definitions.md § 2.3)."""
    out: dict[str, frozenset[str] | None] = {name: k.choices for name, k in held.items() if k.choices is not None}
    for place, _ in m.rows():
        if keys.get(place[0]) is not None and keys[place[0]].declared == "schema" and len(place) > 2:
            key = ".".join(place[:-1])
            out[key] = frozenset({*(out.get(key) or ()), place[-1]})
    return out


def _whens(whens: Iterable[tuple[tuple, dict[str, str]]], choices: Mapping[str, frozenset[str] | None]
           ) -> list[tuple[str, Sentence]]:
    """Each `when` that names a key no row or declaration gives choices to, or a choice it has not,
    at its key (translation.md § 8)."""
    out: list[tuple[str, Sentence]] = []
    for place, when in whens:
        for key, choice in when.items():
            at = key_path((*place, "when", key))
            if key not in choices:
                out.append((at, say("{key} is no key with choices (they are: {keys})", key=key, keys=sorted(choices))))
            elif choice not in (choices[key] or ()):
                out.append((at, say("{choice} is no choice of {key} (they are: {choices})", choice=choice, key=key,
                                    choices=sorted(choices[key] or ()))))
    return out


def held_to(held: Mapping[str, Key], rows: list[tuple[tuple[str, ...], Row]], levels: list[str], units: Units
          ) -> list[tuple[str, Sentence]]:
    """The rows of ``rows`` held to the keys ``held`` declares (translation.md § 8): every key but
    femkit's own values at every level of ``levels`` it may stand on, where it stands on a group, and
    at every choice, has a row, a choice standing for every choice no other row names (`*`); every row names a key, a level
    its key may stand on and a choice that exist; a property's `body` row states its placeholder,
    and no other row does; a written row of a key with a value names its keyword, its sign and its
    unit, which measures what the key's unit measures."""
    problems: list[tuple[str, Sentence]] = []
    found: dict[str, set[str | None]] = {}
    for place, row in rows:
        key, rest = _key(held, place)
        if key is None:
            problems.append((key_path(place), say("{key} is no key femkit declares here", key=".".join(place))))
            continue
        if len(rest) > 1:
            problems.append((key_path(place), say("{key} names no level or choice of {name}", key=".".join(place),
                                               name=key.name)))
            continue
        at = rest[0] if rest else None
        if key.group and at not in documents.LEVELS:
            problems.append((key_path(place), say("{key} stands on a group: a row for each level, {levels}, not {at}",
                                               key=key.name, levels=list(documents.LEVELS), at=at or key.name)))
            continue
        if key.group and at not in key.levels:
            problems.append((key_path(place), say("{key} stands on {levels} alone, as its formulation declares: no row "
                                               "at {at}", key=key.name, levels=list(key.levels), at=at)))
            continue
        if key.unspecified and at == documents.BODY and row.unspecified is None:
            problems.append((key_path((*place, "unspecified")), say(
                "{key}'s {body} row states its placeholder, {unspecified}: what the engine is given in a body where "
                "the physics reads no property", key=key.name, body=documents.BODY, unspecified="unspecified")))
        elif row.unspecified is not None and not (key.unspecified and at == documents.BODY):
            problems.append((key_path((*place, "unspecified")), say("a property's {body} row alone states a "
                                                                 "placeholder", body=documents.BODY)))
        if key.choices is not None and (at is None or not key.chooses(at)):
            problems.append((key_path(place), say("{at} is no choice of {key} (they are: {choices})", at=at or key.name,
                                               key=key.name, choices=sorted(key.choices))))
            continue
        if not key.group and key.choices is None and at is not None:
            problems.append((key_path(place), say("{key} has one row, its own table", key=key.name)))
            continue
        found.setdefault(key.name, set()).add(at)
        if row.written and key.valued and row.hook is None:
            if row.keyword is None or row.unit is None:
                problems.append((key_path(place), say("a row written for a value names its {keyword}, {sign} and {unit}",
                                                   keyword="keyword", sign="sign", unit="unit")))
            else:
                try:
                    same = units.unit(row.unit).dimension == units.unit(key.unit).dimension
                except UnitError as exc:
                    problems.append((key_path((*place, "unit")), exc.sentence))
                    continue
                if not same:
                    problems.append((key_path((*place, "unit")), say("{unit} does not measure what {key}'s unit, {its}, "
                                                                  "measures", unit=row.unit, key=key.name,
                                                                  its=key.unit)))
    for name, key in held.items():
        have = found.get(name, set())
        if key.group:
            missing = [level for level in levels if level in key.levels and level not in have]
            problems += [(key_path((*name.split("."), level)), say("{key} has no row at the level {level}", key=name,
                                                                 level=level)) for level in missing]
        elif key.choices is not None:
            missing = [] if EVERY in have else sorted(c for c in key.choices if c not in have)
            problems += [(key_path((*name.split("."), c)), say("{key} has no row for the choice {choice}", key=name,
                                                             choice=c)) for c in missing]
        elif None not in have and not key.own:
            problems.append((key_path(tuple(name.split("."))), say("{key} has no row", key=name)))
    return problems


def _key(held: Mapping[str, Key], place: tuple[str, ...]) -> tuple[Key | None, tuple[str, ...]]:
    """The declared key a row's place names — the longest of its leading parts that is a key — and
    what follows it."""
    for n in range(len(place), 0, -1):
        key = held.get(".".join(place[:n]))
        if key is not None:
            return key, place[n:]
    return None, place
