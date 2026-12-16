"""The form of an engine's input (models.md § 9.1; framework.md § 5): what an engine's parser's
`write` is handed, and what it returns — the one home of their schema — with the markers of what
femkit renders into an input.

**What it is handed** (`Handed`) is one fixed set of facts, the same for every engine, which the
framework builds: every value of the case converted into the units the engine's definition
declares, each a `Value` with its handle — the name the writer spells it by — and its origin, the
field that states it and the definition it names, or the engine's declared default and why it
holds. The writer reads what it needs and leaves the rest unread.

**What it returns** (`Form`): each file of its input as its members in order — a `Section`, its
heading, the handed values its heading spells, where an engine's input names a group by its
section's heading, and its entries, each `Entry` the line spelling handed values by their handles —
one, or several where one line of the engine's spells several — or a fixed line of the engine's
syntax that spells none; or a `Block`, text no entry says — with the file's
comment marker, its indent and the line that closes a section; the command; the artifact types this
solve writes, of those its engine's definition declares; each parameter's row — its name in the
engine, its default and what the case asks; and what it refuses, each element by its address and
why, a sentence made by the message renderer, its values kept apart (core.md § 12). "Nothing" is an
answer: an empty slot, never a slot left out.

The renderer is femkit's (`femkit/models/inputs.py`); this module holds the markers it writes —
the word before an origin (`ORIGIN`) and the parameters block's fences (`PARAMETERS`) — which the
dry run reads them by (jobs.md § 4, block 9). The one speller of a field's formula by an engine's
syntax table joins with the formula (plan § 4, T, slice 4).

Standard library only: it lies beside an engine's parser in a job, and femkit's own process imports
it as `femkit.engines.form` (framework.md § 1).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields, is_dataclass
from typing import TYPE_CHECKING, Any, Union

if TYPE_CHECKING:                        # the type of a refused element's why, never imported here
    from femkit.core.sentence import Sentence

#: The shape of what a writer is handed and returns (models.md § 2).
SCHEMA = 6
#: The word femkit writes before each value's origin, in the comment directly above the line that
#: spells it (models.md § 9.1).
ORIGIN = "from"
#: The fences of the parameters block femkit renders at a file's end.
PARAMETERS = ("femkit parameters: each one's default, and what the case asks", "end of femkit parameters")
#: What a section of an engine's input is written for (translation.md § 6.4): the case, each step,
#: each physics or each group — the one closed list, held here with the form of an engine's input,
#: which the map's schema model and the tables' layout read. It is never called a level, which is a
#: group's.
CASE, STEP, PHYSICS, GROUP = "case", "step", "physics", "group"
WRITTEN_FOR = (CASE, STEP, PHYSICS, GROUP)

Number = Union[int, float, complex, bool, str]


@dataclass(frozen=True)
class Value:
    """One value femkit hands a writer: its handle, its value in the engine's units, the unit it is
    in, and its origin, in femkit's words."""

    handle: str
    value: Number
    unit: str
    origin: str


@dataclass(frozen=True)
class Group:
    """A group the case names: its name, which the engine resolves to its own numbers when it runs,
    and its dimension — the frame's for a body, any less for a boundary (geometry.md § 7)."""

    name: str
    dimension: int
    value: Value                 # its name as a handed value, with the address naming it
    kept: bool                   # whether the engine's mesh keeps it: the conversion that makes it hands it


@dataclass(frozen=True)
class Condition:
    """A condition or a source the physics states on a group: its kind and its parameters."""

    group: str
    kind: str
    values: dict[str, Value] = field(default_factory=dict)


@dataclass(frozen=True)
class Translation:
    """How one parameter of a condition or source kind, one material property or one constant
    reaches the engine's input from femkit's convention, as the engine's definition declares it: the
    keyword that holds it, the sign femkit's value takes there (`1` or `-1`), the unit the keyword
    takes, which femkit has converted the value into, and the section of the engine's input its line
    goes in, where the definition declares its sections (translation.md § 6.2)."""

    keyword: str
    sign: int
    unit: str
    section: str | None = None


@dataclass(frozen=True)
class Word:
    """How one of femkit's words — a dimension's meaning, a step's kind, an element — reaches the
    engine's input, as the engine's definition declares it: the keyword that holds it, the engine's
    own word, as its input writes it, and the section its line goes in, where the definition
    declares its sections."""

    keyword: str
    word: str
    section: str | None = None


@dataclass(frozen=True)
class Place:
    """Where the line of one of the engine's declared defaults goes, where its definition says it:
    the section of its input and the keyword (translation.md § 6.3)."""

    section: str | None
    keyword: str | None


@dataclass(frozen=True)
class Handed:
    """What an engine's parser's write is handed (models.md § 9.1)."""

    formulation: str
    unknown: str                         # the formulation's declared name of its field: `potential`
    step_name: str                       # the study's step the solve solves, by its name: `potential`
    physics_name: str                    # the physics part that step solves, by its name: `electrostatics`
    step: Value                          # the step's kind: `stationary`
    dimension: int
    meaning: Value                       # what the dimension means for the formulation
    scaling: Value                       # the coordinates' scaling, the frame's unit to the engine's length unit
    mesh: Value                          # the name the solve's run reads its mesh by
    groups: tuple[Group, ...]
    materials: dict[str, dict[str, Value]]    # each assigned group's properties, by the property list's name;
    #   in a body the physics holds, each one's placeholder its engine's map states
    conditions: tuple[Condition, ...]
    sources: tuple[Condition, ...]
    numerics: dict[str, Value]           # the element's family and degree, each; the solver's kind and tolerance
    constants: dict[str, Value]
    defaults: dict[str, Value]           # each parameter no field states: the engine's declared default
    statements: dict[str, Value]         # what the study states under the engine's name
    writes: dict[str, Value] = field(default_factory=dict)   # each artifact type a solve of the formulation
    #   may write, by its type: its file, as artifacts.toml declares it, which the writer names its outputs by
    translation: dict[str, dict[str, dict[str, Translation]]] = field(default_factory=dict)   # each condition
    #   and source kind the engine takes, by its name, then by each level of group its line is written at:
    #   each parameter's row of the engine's map there
    properties: dict[str, Translation] = field(default_factory=dict)   # each material property the engine
    #   takes, by the property list's name: its row of the engine's definition's table
    constant_rows: dict[str, Translation] = field(default_factory=dict)   # each constant the engine takes,
    #   by the formulation's name: its row
    meanings: dict[str, Word] = field(default_factory=dict)   # each dimension's meaning it takes: its row
    steps: dict[str, Word] = field(default_factory=dict)      # each step kind it takes: its row
    elements: dict[str, dict[int, Word]] = field(default_factory=dict)   # each element family it writes, by
    #   each degree: its row
    default_rows: dict[str, Place] = field(default_factory=dict)   # each default, by its name: where its line
    #   goes, where the definition says it
    sections: dict[str, str] = field(default_factory=dict)   # its input's sections, the closed list, in their
    #   order, each with what it is written for, one of `WRITTEN_FOR` (translation.md § 6.4)
    schema: int = SCHEMA

    def values(self) -> list[Value]:
        """Every value handed, each spelled by an entry or refused by name (models.md § 9.1)."""
        out = [self.step, self.meaning, self.scaling, self.mesh, *(g.value for g in self.groups)]
        out += [v for props in self.materials.values() for v in props.values()]
        out += [v for c in (*self.conditions, *self.sources) for v in c.values.values()]
        out += [*self.numerics.values(), *self.constants.values(), *self.defaults.values(),
                *self.statements.values(), *self.writes.values()]
        return out


@dataclass(frozen=True)
class Entry:
    """A line of a section: the handed values it spells, by their handles — one, or several where
    one line of the engine's spells several — or none, for a fixed line of the engine's syntax."""

    line: str
    handles: tuple[str, ...] = ()


@dataclass(frozen=True)
class Section:
    """A section of a file: its heading, its entries, and the handed values its heading spells, by
    their handles — a group's name, where the engine's input names a group in a heading — whose
    origin femkit writes directly above the heading, as above an entry's line."""

    heading: str
    entries: tuple[Entry, ...]
    handles: tuple[str, ...] = ()


@dataclass(frozen=True)
class Block:
    """Text no entry says, written as it is; it adds no line to the check's list."""

    text: str


@dataclass(frozen=True)
class File:
    """One file of an input: its members in order, the engine's comment marker, the indent of an
    entry and the line that closes a section."""

    members: tuple[Union[Section, Block], ...]
    comment: str
    indent: str = "  "
    close: str | None = None


@dataclass(frozen=True)
class Row:
    """One parameter as asked (the earlier tool's effective parameters): its handle, the section
    and keyword the engine names it by, its default and what the case asks."""

    handle: str
    section: str
    keyword: str
    default: str | None
    asked: str


@dataclass(frozen=True)
class Form:
    """What an engine's parser's write returns (models.md § 9.1)."""

    files: dict[str, File]
    command: tuple[str, ...]
    writes: tuple[str, ...]
    parameters: tuple[Row, ...] = ()
    refused: tuple[tuple[str, Sentence], ...] = ()
    schema: int = SCHEMA


def rows(form: Form) -> list[dict]:
    """The form's parameters as the `parameters` document holds them, for the solve's check."""
    return [asdict(r) for r in form.parameters]


#: The fields of what a writer is handed that a solve's record holds none of (workflow.md § 4): the
#: words femkit writes beside each value — its origin, a default's reason — and the schema of this
#: module. Fields of femkit's dataclasses, never a key of a table, which may be a name of the person's.
UNRECORDED = {(Value, "origin"), (Handed, "schema")}


def recorded(handed: Handed) -> dict:
    """The writer input as a solve's record holds it (workflow.md § 4; models.md § 9.4): every field
    of ``handed``, each value with its handle, its value and its unit — never a sentence femkit
    writes beside it, nor this module's schema, which are femkit's own, so rewording a sentence
    makes no solve anew. Every key of every table is kept, whatever it is named."""
    def kept(held: Any) -> Any:
        if is_dataclass(held) and not isinstance(held, type):
            return {f.name: kept(getattr(held, f.name)) for f in fields(held)
                    if (type(held), f.name) not in UNRECORDED}
        if isinstance(held, dict):
            return {str(k): kept(v) for k, v in held.items()}       # as JSON keys them
        if isinstance(held, (list, tuple)):
            return [kept(v) for v in held]
        return held

    return kept(handed)
