"""The form of an engine's input (models.md § 9.1; framework.md § 5): what an engine's parser's
`write` is handed, and what it returns — the one home of their schema — with the markers of what
femkit renders into an input.

**What it is handed** (`WriterInput`), the writer input, is one fixed set of facts, the same for every
engine, which the match builds from a case and the engine's map (models.md § 6.2; translation.md
§ 2): the case's steps in their order, each with its physics, a list; the frame's dimension; each
group the lines name, with its dimension and its level; the artifact types its solve writes; the
engine's sections, each with what it is written for, which its grammar places each line by; its
lines, in the order the match gives them; and the engine's own options your study states under its
name (`Option`), each with its place, its group where it is a group's, its name and its value, handed
as written, which the grammar places its own way; and, for a loop the engine runs, each set (`Set`) by
its name, with its lines whose values differ from the first set's, each value's handle the set's own,
which the grammar places under the set's name. A line (`Line`) is one value of the case, a fixed line
or a default, with the row of the engine's map it is written by (`MapRow`): its section, its keyword
or its word, its sign, its unit and its hook, or, for a line the engine lacks, why (`lacks`). Each
value it spells is a `Value` with its handle — the name the writer spells it by — converted into its
row's unit, and its origin, the field that states it and the definition it names, or the engine's
default and why it holds; a fixed line's origin is empty, since it states nothing of the case. Where
it is written — for the case, its step, its physics or its group — is the line's step, physics and
group, placed by what its row's section is written for. The writer reads what it needs and decides
nothing.

**What it returns** (`Form`): each file of its input as its members in order — a `Section`, its
heading, the handed values its heading spells, where an engine's input names a group by its
section's heading, and its entries, each `Entry` the line spelling handed values by their handles —
one, or several where one line of the engine's spells several; an option of yours, with the handles
of femkit's line it stands in place of — a line of the grammar's own, which
spells no handed value: a section's number, a link from one section to another, a key of the
tables' layout; or a `Block`, text no entry says — with the file's comment marker, its indent and
the line that closes a section; the command; the artifact types this solve writes, of those its
engine's map declares; and each parameter's row — its name in the engine, its default and what the
case asks. "Nothing" is an answer: an empty slot, never a slot left out. It refuses nothing: the
match held back a solve with a line the engine lacks before the grammar ran (translation.md § 7).

The renderer is femkit's (`femkit/models/inputs.py`); this module holds the markers it writes —
the word before an origin (`ORIGIN`) and the parameters block's fences (`PARAMETERS`) — which the
dry run reads them by (jobs.md § 4, block 8). The one speller of a field's formula by an engine's
syntax table joins with the formula (plan § 4, T, slice 4).

Standard library only: it travels with an engine's parser in a job, and the parser and femkit's own
process import it by one name, `femkit.programs.engines.form` (framework.md §§ 1, 1.1).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields, is_dataclass
from typing import Any, Union

#: The shape of what a writer is handed and returns (models.md § 2).
SCHEMA = 10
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
#: What makes a line (models.md § 9.1): a row of the engine's map, one of its defaults, one of its
#: fixed lines (translation.md §§ 6.2, 6.3), or the placeholder a property's `body` row states for a
#: body the physics holds, where the property is unspecified (translation.md § 6.2, `unspecified`).
ROW, DEFAULT, FIXED, PLACEHOLDER = "row", "default", "fixed", "placeholder"
#: The code of a line the engine lacks, and of a value femkit cannot hand it (translation.md § 5;
#: models.md § 7).
UNSUPPORTED = "unsupported"

Number = Union[int, float, complex, bool, str, tuple[Union[bool, int, float, str], ...]]


@dataclass(frozen=True)
class Value:
    """One value femkit hands a writer: its handle, its value in its row's unit, the unit it is in,
    and its origin, in femkit's words — empty for a fixed line's, which states nothing of the case."""

    handle: str
    value: Number
    unit: str
    origin: str


@dataclass(frozen=True)
class Physics:
    """One physics of a step: its name, as your study names it, its formulation, and the
    formulation's declared name of its field, its unknown: `potential`."""

    name: str
    formulation: str
    unknown: str


@dataclass(frozen=True)
class Step:
    """One step of the case, by its name, with its physics, a list (models.md § 5.1)."""

    name: str
    physics: tuple[Physics, ...]


@dataclass(frozen=True)
class Group:
    """A group the lines name: its name, which the engine resolves to its own numbers when it runs,
    its dimension and its level, one of the four read from it (translation.md § 4; geometry.md
    § 5)."""

    name: str
    dimension: int
    level: str
    value: Value                 # its name as a handed value, with the address naming it


@dataclass(frozen=True)
class MapRow:
    """What a line takes of the row of the engine's map it is written by, or of its fixed line or
    default (translation.md §§ 6.2, 6.3): the section of the engine's input its line goes in; the
    engine's keyword; the engine's own word; the sign femkit's value takes there (`1` or `-1`) and the
    unit it is converted into; the parser's function that spells it, where data cannot; for a line
    the engine lacks, why (`lacks`), and no section; and its level or its choice, as the map keys the
    row — none for a key of one row, a fixed line or a default — so a record names the row it was
    written by (translation.md § 5)."""

    at: str | None = None
    section: str | None = None
    keyword: str | None = None
    word: str | None = None
    sign: int | None = None
    unit: str | None = None
    hook: str | None = None
    lacks: str | None = None


@dataclass(frozen=True)
class Line:
    """One line of the writer input (models.md § 9.1): its map key — a default's `defaults.<name>`,
    a fixed line's `fixed` — what makes it (`ROW`, `DEFAULT` or `FIXED`), its row, the values it
    spells, each by its handle, and the values of lines whose row writes nothing of its own that it
    says for them, since it holds for their choice — each origin written in turn above it, those
    first; where it is written: its step, its physics and its group, each none where its section
    is written for none; and, for a line of yours, its origin by its address, the field that states it,
    never words — what a message and a solve's outcomes name it by (translation.md § 4)."""

    key: str
    made: str
    row: MapRow
    values: tuple[Value, ...] = ()
    said: tuple[Value, ...] = ()
    group: str | None = None
    step: str | None = None
    physics: str | None = None
    address: str | None = None

    @property
    def spelled(self) -> tuple[Value, ...]:
        """Every value its line spells, in the order their origins are written above it."""
        return (*self.said, *self.values)


@dataclass(frozen=True)
class Option:
    """One of the engine's own options, as your study states it under the engine's name (models.md
    § 5.1; translation.md § 7): the place it goes — a section of the engine's input, or a call of
    femkit's library for it — its name, the engine's own, and its value as written, with its handle
    and its origin, the study's key; and the group it is for, in a section written for each group."""

    place: str
    name: str
    value: Value
    group: str | None = None


@dataclass(frozen=True)
class Set:
    """One set of a loop the engine runs (models.md § 9.1, "Where it says `engine`"): its name, and
    its lines whose values differ from the first set's, each value's handle the set's own, so the
    writer spells each under the set's name. It holds no option: an option is handed as written, and
    no axis varies it (models.md § 13, `bad-axis`), so every set's are the first set's."""

    name: str
    lines: tuple[Line, ...] = ()


@dataclass(frozen=True)
class WriterInput:
    """What an engine's parser's write is handed (models.md § 9.1). Its lines hold a line the engine
    lacks too, so a held-back solve's record holds it (translation.md § 5); the grammar is never
    handed one, since its solve is held back (§ 7). For a loop the engine runs, its lines and options
    are the first set's, and its sets each set's lines that differ from them."""

    steps: tuple[Step, ...]
    dimension: int
    groups: tuple[Group, ...]
    lines: tuple[Line, ...]
    writes: tuple[str, ...]              # the artifact types the solve writes, as its engine's map declares them
    sections: dict[str, str]             # its input's sections, the closed list, in their order, each with what it
    #   is written for, one of `WRITTEN_FOR` (translation.md § 6.4): the grammar's, never part of a solve's record
    options: tuple[Option, ...] = ()     # the engine's own options, by place, group and name
    sets: tuple[Set, ...] = ()           # a loop the engine runs: each set, in order (models.md § 9.1)
    schema: int = SCHEMA

    def values(self) -> list[Value]:
        """Every value handed, each spelled by an entry (models.md § 9.1)."""
        return [*(g.value for g in self.groups), *(v for line in self.lines for v in line.spelled),
                *(o.value for o in self.options),
                *(v for s in self.sets for line in s.lines for v in line.spelled)]


@dataclass(frozen=True)
class Entry:
    """A line of a section: the handed values it spells, by their handles — one, or several where
    one line of the engine's spells several; or a line of the grammar's own, `own`, which spells none —
    a section's number, a link from one section to another, a key of the tables' layout (translation.md
    § 7). An option of yours that stands in place of femkit's line of the same keyword holds that
    line's handles too, `replaces`: written in its stead, so spelled by it."""

    line: str = ""
    handles: tuple[str, ...] = ()
    own: bool = False
    replaces: tuple[str, ...] = ()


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
    and keyword the engine names it by, its default, and what the case asks — nothing for a held
    body's placeholder (models.md § 9.1)."""

    handle: str
    section: str
    keyword: str
    default: str | None
    asked: str | None


@dataclass(frozen=True)
class Form:
    """What an engine's parser's write returns (models.md § 9.1)."""

    files: dict[str, File]
    command: tuple[str, ...]
    writes: tuple[str, ...]
    parameters: tuple[Row, ...] = ()
    schema: int = SCHEMA


def rows(form: Form) -> list[dict]:
    """The form's parameters as the `parameters` document holds them, for the solve's check."""
    return [asdict(r) for r in form.parameters]


def spelled(line: Line, hooks: Any, spell: Any) -> list[tuple[str, str, tuple[str, ...]]]:
    """The entries a written line makes, each its keyword, its text and the handles it spells: its
    row's hook, the function of that name ``hooks`` holds, where its row names one (translation.md
    § 6.2); else its row's keyword with what ``spell`` writes of the line — the grammar's one way, for
    every engine."""
    if line.row.hook is not None:
        return getattr(hooks, line.row.hook)(line)
    return [(line.row.keyword, spell(line), tuple(v.handle for v in line.spelled))]


def parameter(line: Line, handles: tuple[str, ...], section: str, keyword: str, text: str) -> Row:
    """The parameters row of an entry ``line`` makes (translation.md § 7; models.md § 9.1), by the
    first of its line's own values it spells: a default's and a fixed line's value its default and what
    the case asks; a held body's placeholder its default, and nothing asked."""
    own = {v.handle for v in line.values}
    given = line.made in (DEFAULT, FIXED, PLACEHOLDER)
    return Row(handle=next((h for h in handles if h in own), handles[0]), section=section, keyword=keyword,
               default=text if given else None, asked=None if line.made == PLACEHOLDER else text)


def placed(line: Line, written_for: str) -> tuple[str | None, ...]:
    """Where a line goes in a section written for ``written_for`` (translation.md § 6.4): nothing more
    for the case; its step; its step and its physics; its step, its physics and its group."""
    return {CASE: (), STEP: (line.step,), PHYSICS: (line.step, line.physics),
            GROUP: (line.step, line.physics, line.group)}[written_for]


#: The fields of what a writer is handed that a solve's record holds none of (workflow.md § 4; models.md
#: § 9.4): the words femkit writes beside each value — its origin, a default's reason — the engine's
#: sections, which are its grammar's; the sets of a loop the engine runs, which prep composes from
#: each set's own writer input, the record holding each whole; and the schema of this module. Fields
#: of femkit's dataclasses, never a key of a table, which may be a name of the person's.
UNRECORDED = {(Value, "origin"), (WriterInput, "sections"), (WriterInput, "sets"), (WriterInput, "schema")}


def recorded(writer_input: WriterInput) -> dict:
    """The writer input as a solve's record holds it (workflow.md § 4; models.md § 9.4): every field
    of ``writer_input``, each value with its handle, its value and its unit, each line with its row,
    and a line the engine lacks with its row's reason, which only a held-back solve holds — never a
    sentence femkit writes beside them, nor this module's schema, which are femkit's own, so rewording
    a sentence makes no solve anew. Every key of every table is kept, whatever it is named."""
    def kept(held: Any) -> Any:
        if is_dataclass(held) and not isinstance(held, type):
            return {f.name: kept(getattr(held, f.name)) for f in fields(held)
                    if (type(held), f.name) not in UNRECORDED}
        if isinstance(held, dict):
            return {str(k): kept(v) for k, v in held.items()}       # as JSON keys them
        if isinstance(held, (list, tuple)):
            return [kept(v) for v in held]
        return held

    return kept(writer_input)
