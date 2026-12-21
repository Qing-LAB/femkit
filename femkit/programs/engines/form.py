"""The form of an engine's input (models.md § 9.1; framework.md § 5): what an engine's parser's
`write` is handed, and what it returns — the one home of their schema — with the markers of what
femkit renders into an input.

**What it is handed** (`WriterInput`), the writer input, is one fixed set of facts, the same for every
engine, which the match builds from a case and the engine's map (models.md § 6.2; translation.md
§ 2): the case's steps in their order, each with its physics, a list; the frame's dimension; each
group the lines name, with its dimension and its level; the artifact types its solve writes; the
engine's sections, each with what it is written for, which its grammar places each line by; and its
lines, in the order the match gives them. A line (`Line`) is one value of the case, a fixed line
or a default, with the row of the engine's map it is written by (`MapRow`): its section, its keyword
or its word, its sign, its unit, its outcome, its note and its hook. Each value it spells is a
`Value` with its handle — the name the writer spells it by — converted into its row's unit, and its
origin, the field that states it and the definition it names, or the engine's default and why it
holds; a fixed line's origin is empty, since it states nothing of the case. Where it is written —
for the case, its step, its physics or its group — is the line's step, physics and group, placed by
what its row's section is written for. The writer reads what it needs and decides nothing.

**What it returns** (`Form`): each file of its input as its members in order — a `Section`, its
heading, the handed values its heading spells, where an engine's input names a group by its
section's heading, and its entries, each `Entry` the line spelling handed values by their handles —
one, or several where one line of the engine's spells several — a line of the grammar's own, which
spells no handed value: a section's number, a link from one section to another, a key of the
tables' layout; or a `left_out` line's note, where the line would stand; or a `Block`, text no entry
says — with the file's comment marker, its indent and the line that closes a section; the command;
the artifact types this solve writes, of those its engine's map declares; and each parameter's row —
its name in the engine, its default and what the case asks. "Nothing" is an answer: an empty slot,
never a slot left out. It refuses nothing: the match gave every line its outcome before the grammar
ran (translation.md § 7).

The renderer is femkit's (`femkit/models/inputs.py`); this module holds the markers it writes —
the word before an origin (`ORIGIN`), the words before a `left_out` line's note (`NOT_WRITTEN`) and
the parameters block's fences (`PARAMETERS`) — which the dry run reads them by (jobs.md § 4, block
8). The one speller of a field's formula by an engine's syntax table joins with the formula (plan
§ 4, T, slice 4).

Standard library only: it travels with an engine's parser in a job, and the parser and femkit's own
process import it by one name, `femkit.programs.engines.form` (framework.md §§ 1, 1.1).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, fields, is_dataclass
from typing import Any, Union

#: The shape of what a writer is handed and returns (models.md § 2).
SCHEMA = 8
#: The word femkit writes before each value's origin, in the comment directly above the line that
#: spells it (models.md § 9.1).
ORIGIN = "from"
#: The words femkit writes before a `left_out` line's note, in the comment that stands where the line
#: would (translation.md §§ 2, 7).
NOT_WRITTEN = "not written:"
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
#: What becomes of a line (translation.md § 5): the one closed list of the outcomes of every row, an
#: engine's map's and a mesher's, held here with the form of an engine's input, whose grammar writes a
#: line or its note by them, and read by the map's schema model; and those whose line is written.
EXACT, APPROXIMATED, LEFT_OUT, UNSUPPORTED = "exact", "approximated", "left_out", "unsupported"
OUTCOMES = (EXACT, APPROXIMATED, LEFT_OUT, UNSUPPORTED)
WRITTEN = (EXACT, APPROXIMATED)

Number = Union[int, float, complex, bool, str, tuple[str, ...]]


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
    § 7)."""

    name: str
    dimension: int
    level: str
    value: Value                 # its name as a handed value, with the address naming it


@dataclass(frozen=True)
class MapRow:
    """What a line takes of the row of the engine's map it is written by, or of its fixed line or
    default (translation.md §§ 6.2, 6.3): its outcome; the section of the engine's input its line goes
    in, or where its note stands; the engine's keyword; the engine's own word; the sign femkit's value
    takes there (`1` or `-1`) and the unit it is converted into; the parser's function that spells it,
    where data cannot; its note, a sentence of femkit's, which no solve's record holds; and its level
    or its choice, as the map keys the row — none for a key of one row, a fixed line or a default — so
    a record names the row it was written by (translation.md § 5)."""

    outcome: str
    at: str | None = None
    section: str | None = None
    keyword: str | None = None
    word: str | None = None
    sign: int | None = None
    unit: str | None = None
    hook: str | None = None
    note: str | None = None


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
class WriterInput:
    """What an engine's parser's write is handed (models.md § 9.1). Its lines hold an `unsupported`
    line too, so a held-back solve's record holds it (translation.md § 5); the grammar is never
    handed one, since its solve is held back (§ 7)."""

    steps: tuple[Step, ...]
    dimension: int
    groups: tuple[Group, ...]
    lines: tuple[Line, ...]
    writes: tuple[str, ...]              # the artifact types the solve writes, as its engine's map declares them
    sections: dict[str, str]             # its input's sections, the closed list, in their order, each with what it
    #   is written for, one of `WRITTEN_FOR` (translation.md § 6.4): the grammar's, never part of a solve's record
    schema: int = SCHEMA

    def values(self) -> list[Value]:
        """Every value handed, each spelled by an entry, or a `left_out` line's whose note stands where
        its line would (models.md § 9.1)."""
        return [*(g.value for g in self.groups), *(v for line in self.lines for v in line.spelled)]


@dataclass(frozen=True)
class Entry:
    """A line of a section: the handed values it spells, by their handles — one, or several where
    one line of the engine's spells several; a line of the grammar's own, `own`, which spells none —
    a section's number, a link from one section to another, a key of the tables' layout; or, given
    its `note`, a `left_out` line's note, written where the line would stand, with the line's values'
    origins above it (translation.md § 7)."""

    line: str = ""
    handles: tuple[str, ...] = ()
    own: bool = False
    note: str | None = None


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
    and keyword the engine names it by — none for a line left out, which has no keyword — its
    default, what the case asks — nothing for a held body's placeholder — and whether its line is
    written (models.md § 9.1)."""

    handle: str
    section: str
    keyword: str | None
    default: str | None
    asked: str | None
    written: bool = True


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


def written(line: Line) -> bool:
    """Whether a line is written as a line: its outcome `exact` or `approximated` (translation.md § 5)."""
    return line.row.outcome in WRITTEN


def spelled(line: Line, hooks: Any, spell: Any) -> list[tuple[str, str, tuple[str, ...]]]:
    """The entries a written line makes, each its keyword, its text and the handles it spells: its
    row's hook, the function of that name ``hooks`` holds, where its row names one (translation.md
    § 6.2); else its row's keyword with what ``spell`` writes of the line — the grammar's one way, for
    every engine."""
    if line.row.hook is not None:
        return getattr(hooks, line.row.hook)(line)
    return [(line.row.keyword, spell(line), tuple(v.handle for v in line.spelled))]


def parameter(line: Line, handles: tuple[str, ...], section: str, keyword: str | None, text: str) -> Row:
    """The parameters row of an entry ``line`` makes, or of a line left out where its note stands
    (translation.md § 7; models.md § 9.1), by the first of its line's own values it spells: a default's
    and a fixed line's value its default and what the case asks; a held body's placeholder its
    default, and nothing asked; a line left out what was asked, and not written."""
    own = {v.handle for v in line.values}
    given = line.made in (DEFAULT, FIXED, PLACEHOLDER)
    return Row(handle=next((h for h in handles if h in own), handles[0]), section=section, keyword=keyword,
               default=text if given else None, asked=None if line.made == PLACEHOLDER else text,
               written=line.row.outcome != LEFT_OUT)


def left_out(line: Line, section: str, spell: Any) -> tuple[Entry, Row | None]:
    """What a `left_out` line makes (translation.md § 7): its note where its line would stand, its values'
    origins above it, and the parameters row of what was asked, not written — ``spell`` the grammar's
    spelling of its value, ``section`` how its parameters row names its section; none for a line that
    spells no value. Every engine's grammar's one way."""
    handles = tuple(v.handle for v in line.spelled)
    return Entry(note=line.row.note, handles=handles), \
        parameter(line, handles, section, None, spell(line)) if line.values else None


def placed(line: Line, written_for: str) -> tuple[str | None, ...]:
    """Where a line goes in a section written for ``written_for`` (translation.md § 6.4): nothing more
    for the case; its step; its step and its physics; its step, its physics and its group."""
    return {CASE: (), STEP: (line.step,), PHYSICS: (line.step, line.physics),
            GROUP: (line.step, line.physics, line.group)}[written_for]


#: The fields of what a writer is handed that a solve's record holds none of (workflow.md § 4; models.md
#: § 9.4): the words femkit writes beside each value — its origin, a default's reason — a row's note,
#: the engine's sections, which are its grammar's, and the schema of this module. Fields of femkit's
#: dataclasses, never a key of a table, which may be a name of the person's.
UNRECORDED = {(Value, "origin"), (MapRow, "note"), (WriterInput, "sections"), (WriterInput, "schema")}


def recorded(writer_input: WriterInput) -> dict:
    """The writer input as a solve's record holds it (workflow.md § 4; models.md § 9.4): every field
    of ``writer_input``, each value with its handle, its value and its unit, each line with its row — never
    a sentence femkit writes beside them, nor this module's schema, which are femkit's own, so
    rewording a sentence makes no solve anew. Every key of every table is kept, whatever it is
    named."""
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
