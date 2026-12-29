"""The one vocabulary of what a person reads.

Every document the page renders is built from these — a `Field`, a `Table` and its columns, a
report's blocks, a graph, and each answer of a route — from a help (core/help.py), and from the
next steps `actions` makes, each an `Action` (core/actions.py): both below this module.
"""

from __future__ import annotations

from typing import Annotated, Any, Iterable, Literal, get_args

import pydantic

from femkit.core import reports
from femkit.core.actions import Action, Effect, Fill
from femkit.core.help import Help, explained
from femkit.core.errors import Refusal
from femkit.core.issues import Issue
from femkit.core.schema import (QUANTITIES, DeclaredKey, DefinitionError, Model, described, field_extras, field_named,
                                fragment, key_path, may_hold, parse_text, titled, written_keys)
from femkit.core.units import Dimension, UnitError, Units
from femkit.core.sentence import Sentence, say, toml_line


class Field(Model):
    """One value as a person sees it, and the action that writes it: a setting, or a key a part's
    file may hold."""

    label: str = pydantic.Field(description="what it is called")
    key: str | None = pydantic.Field(default=None, description="for a key a file may hold, its path from the file's top, as "
                                                         "a finding names it (`Issue.key`)")
    required: bool = pydantic.Field(default=False, description="whether what holds it must state it")
    value: str | None = pydantic.Field(default=None, description="its value as its file writes it, in TOML; none when unset")
    json_schema: dict[str, Any] = pydantic.Field(default_factory=dict, description="the JSON schema of what it may hold, "
                                           "with a quantity's units as `units` and `unit`")
    help: Help | None = pydantic.Field(default=None, description="its sentence, and the manual's chapter that "
                                                                   "explains it")
    set: Action | None = pydantic.Field(default=None, description="the action that writes it; its value is the fill")

    @classmethod
    def keys(cls, model: type[pydantic.BaseModel], text: str | None, declared: Iterable[DeclaredKey],
             units: Units) -> list["Field"]:
        """Every key a file of ``model`` holding ``text`` may hold — the one builder of a part's
        keys: each key its schema names there (`schema.may_hold`), and each key ``declared`` states
        beside it — a formulation's, the property list's — whose statement wins where it names a key
        the schema names too, as a key's help is read (`help_findings`). Each its key path as the
        file writes it; whether it must be stated; its value as the file sets it; the loader's own
        fragment at its path (`schema.fragment`), with what its declaration adds — its values as
        `enum`, its unit — and, for a quantity of a known dimension, that dimension and the unit
        table's symbols for it; and its help: its sentence as the template's comment above it reads
        (`described`, `help_text`), and its field's own place in the manual (`explained`), or a
        declared key's — never a contract."""
        try:
            data = parse_text(text, "") if text is not None else {}
        except DefinitionError:      # not TOML: its keys as its lines show them, no value read
            data = {}
        stated = {d.path: d for d in declared}
        out: list[Field] = []
        for k in may_hold(model, written_keys(text)):
            d = stated.pop(k.path, None)
            if d is not None:
                out.append(cls._declared(model, d, units, data))
                continue
            kind = field_extras(k.field).get("quantity")
            fixed = QUANTITIES[kind].dimension if kind in QUANTITIES else None
            out.append(cls._key(model, k.path, described(k.field), explained(k.field),
                                k.field.is_required(), {}, [fixed] if fixed is not None else [], units,
                                _set(data, k.path, k.leaf)))
        return out + [cls._declared(model, d, units, data) for d in stated.values()]

    @classmethod
    def _declared(cls, model: type[pydantic.BaseModel], d: DeclaredKey, units: Units, data: dict) -> "Field":
        """A key a declaration states, as `keys` builds it: one value, unless the loader's fragment at
        its path is a table of keys — a property's datasets."""
        dimensions = []
        for unit in d.units:
            try:
                dimensions.append(units.unit(unit).dimension)
            except UnitError:
                continue                                    # the declaration's own check says why
        added = {**({"enum": list(d.values)} if d.values else {}), **({"unit": d.unit} if d.unit else {})}
        leaf = fragment(model, d.path).get("type") != "object"
        return cls._key(model, d.path, d.help(), d.manual, d.required, added, dimensions, units,
                        _set(data, d.path, leaf))

    @classmethod
    def _key(cls, model: type[pydantic.BaseModel], path: tuple[str, ...], sentence: str, manual: str | None, required: bool,
             added: dict[str, Any], dimensions: list[Dimension], units: Units, value: str | None) -> "Field":
        """One key: the loader's fragment at its path with what is ``added``, and its dimensions'."""
        return cls(label=str(path[-1]), key=key_path(path), required=required, value=value,
                   json_schema=_dimensioned({**fragment(model, path), **added}, dimensions, units),
                   help=Help.of(sentence, manual))

    @classmethod
    def named(cls, key: str, label: str, sentence: str, manual: str | None, held: str, unit: str | None,
              dimension: Dimension | None, units: Units) -> "Field":
        """A name a script reads under `defs`, as its editor offers it: its chain, ``key``; what a
        script writes, ``label``; its fragment of JSON type ``held``, with its ``unit`` and its
        ``dimension``'s, as a key's are; and its sentence."""
        return cls(label=label, key=key, required=True,
                   json_schema=_dimensioned({"type": held, **({"unit": unit} if unit else {})},
                                            [dimension] if dimension is not None else [], units),
                   help=Help.of(sentence, manual))


def _dimensioned(shape: dict[str, Any], dimensions: list[Dimension], units: Units) -> dict[str, Any]:
    """A key's fragment with its dimensions': the one dimension as `dimension`, base unit to power,
    where it has one; the unit table's symbols for them as `units`."""
    held = list(dict.fromkeys(dimensions))
    if len(held) == 1:
        shape["dimension"] = dict(held[0])
    if held:
        shape["units"] = sorted({s for d in held for s in (units.of(d) if d else ["1"])})
    return shape


def _set(data: Any, path: tuple[str, ...], leaf: bool) -> str | None:
    """The value ``data`` sets at ``path``, as its file writes it on one line — a table of keys none:
    its keys are their own; none where it sets none."""
    for key in path:
        if not isinstance(data, dict) or key not in data:
            return None
        data = data[key]
    return toml_line(data) if leaf or not isinstance(data, dict) else None


class Column(Model):
    """One column of a table: one field of its row model, or one for each name a field holds."""

    key: str = pydantic.Field(description="the rows' key it shows: its field's name; for a column named by data, the "
                                    "field's name and the name, `<key>:<name>`")
    label: str = pydantic.Field(description="its heading: its field's title, else its key, spaces for underscores; for a "
                                      "column named by data, the name")
    help: Help | None = pydantic.Field(default=None, description="what it holds: its field's description; for a "
                                                                   "column named by data, its operation's own line")


def column(model: type[pydantic.BaseModel], key: str, name: str | None = None, operation: Any = None, **values: Any) -> Column:
    """The one maker of a table's column. The column of ``model``'s field ``key``: its label the
    field's short name — the `title` its declaration gives, else its key with spaces for underscores —
    its help the field's description, naming no chapter: a table knows no command, whose help names
    its chapter; never a heading written by hand. Given ``name``, the column for that name the field
    holds many of, named by data — an observable's, a coordinate's: its label the name, its key
    `<key>:<name>`, its help the line of ``operation``'s own words in `reports.toml` the field
    declares as its columns' help (`reports.COLUMN`), filled with the name and ``values`` by the
    message renderer. A field the model lacks, one with no description, or, for a name, one declaring
    no such line, makes none."""
    found = field_named(model, key)
    if found is None:
        raise ValueError(f"{model.__name__} has no field {key!r}: a table's column is a field of its row model")
    if name is not None:
        line = field_extras(found[1]).get(reports.COLUMN)
        if line is None:
            raise ValueError(f"{model.__name__}.{key} declares no `{reports.COLUMN}` line: a column named by data takes its "
                             "help from its operation's words")
        return Column(key=f"{key}:{name}", label=name, help=Help.of(reports.line(operation, line, name=name,
                                                                                         **values)))
    described = found[1].description
    if not described:
        raise ValueError(f"{model.__name__}.{key} has no description: a column's label and help are its field's")
    label = found[1].title or titled(key, found[1])
    return Column(key=key, label=label, help=Help.of(described))


def cell(value: Any) -> "str | Action":
    """A table's cell as its report writes it: an `Action`, a row's own next step, as it is; a text
    as it is; none an empty cell; any other value by the message renderer's form of its type, set
    apart nowhere — a number by the one writer of a number, a list joined by the one joiner. No
    renderer writes a cell its own way."""
    if isinstance(value, (str, Action)):
        return value
    if value is None:
        return ""
    return "".join(p.text for p in say("{value}", value=value).pieces())


class Table(Model):
    """Rows under their columns: each column a field of a row model, `column`; a cell holds text its
    report wrote, or an `Action` — a row's own next step (`cell`)."""

    kind: Literal["table"] = "table"
    columns: list[Column] = pydantic.Field(default_factory=list)
    rows: list[dict[str, str | Action]] = pydantic.Field(default_factory=list)

    @classmethod
    def of(cls, model: type[pydantic.BaseModel], rows: Iterable[dict[str, Any]], *keys: str) -> "Table":
        """A table of rows of ``model``: a column for each of its fields ``keys`` names, in order, as
        `column` makes it; each row its cells by those keys — one naming no column is refused."""
        return cls.over([column(model, k) for k in keys], rows)

    @classmethod
    def over(cls, columns: list[Column], rows: Iterable[dict[str, Any]]) -> "Table":
        """A table under ``columns`` — each made by `column`, of one row model or of several, as a
        table of a case's stages takes the case's ID from the case — each row its cells by their keys,
        each written as a cell is (`cell`); one naming no column is refused."""
        rows, keys = list(rows), {c.key for c in columns}
        stray = sorted({k for row in rows for k in row} - keys)
        if stray:
            raise ValueError(f"a row names {', '.join(stray)}, which no column of its table shows")
        return cls(columns=columns, rows=[{k: cell(v) for k, v in row.items()} for row in rows])


class Text(Model):
    """One line a person reads."""

    kind: Literal["text"] = "text"
    text: str


class Code(Model):
    """Text a person copies as it is — a diagram's source, a file's lines: the command line
    prints it untouched, the page shows it as a block of code."""

    kind: Literal["code"] = "code"
    text: str


class Next(Model):
    """A heading and the actions under it: what a person may do next."""

    kind: Literal["next"] = "next"
    label: str
    actions: list[Action] = pydantic.Field(default_factory=list)


class Report(Model):
    """What a result shows a person, as data; its findings follow its blocks. A graph is a block
    like any other: the page draws it, the command line writes it as its tables."""

    blocks: list[Annotated[Text | Code | Table | Graph | Next, pydantic.Discriminator("kind")]] = pydantic.Field(default_factory=list)


# ------------------------------------------------------------------ the graph
#
# One document shape for every diagram the page draws — the description a person writes, the
# workflow derived from it, its execution — built by the operation that derives it and drawn by
# the one graph element. A node's issues are the vocabulary's findings, `Issue`, each naming
# its next steps by `Action`.

#: One plain word per block a diagram draws: the closed list a state table of a thing drawn as a
#: block declares its states' words in, and the page colors a block by.
Shows = Literal["up to date", "needs update", "needs attention", "waiting", "running", "failed"]
#: What a node of a diagram is: a part of a project, an object inside one, or a stage of a study's
#: workflow — its `kind` within that, as its declaration names it, so the mesh recipe (`part`,
#: `mesh`) and the mesh stage (`stage`, `mesh`) are told apart.
Family = Literal["part", "object", "stage"]
PART, OBJECT, STAGE = get_args(Family)
#: Which way a port faces: what its node reads or takes, or what it gives.
Side = Literal["in", "out"]
IN, OUT = get_args(Side)
#: What a box groups: a grouping folder, a case, the study's geometries. A case's box and the
#: study's geometries' are the study's jobs.
BoxKind = Literal["folder", "case", "shared"]
FOLDER, CASE, SHARED = get_args(BoxKind)


class NodeFile(Model):
    """A file a node opens as: its text as the file holds it and its SHA-256, read once by the door,
    which a save sends back; and, for a script, the names under `defs` it can read, its own keys."""

    address: str = pydantic.Field(description="the file, by its address: a part's own, `mesh:fine`, or a folder part's "
                                        "file, `component:bowtie@geometry.py`")
    path: str = pydantic.Field(description="the file as a finding names it: a project's by its path from the project's "
                                     "folder, a global library's in full")
    text: str | None = pydantic.Field(default=None, description="its text as the file holds it, comments kept; none where "
                                                          "it could not be read")
    sha256: str | None = pydantic.Field(default=None, description="the SHA-256 of its bytes as they were read; none where "
                                                            "it could not be read")
    save: Action | None = pydantic.Field(default=None, description="the action that saves it exactly as you typed "
                                                                     "it, `project save`; none where it cannot be "
                                                                     "saved here")
    keys: list[Field] = pydantic.Field(default_factory=list, description="for a script, the names under `defs` it can read, "
                                 "each a key its editor offers; none for a part's own file, whose keys are its "
                                 "node's")


class Fact(Model):
    """What a person reads of a node, built by the operation that draws it and drawn generically, in
    the person's own names and values: the cases a study makes now, a definition's value, a
    condition's kind, the environment a stage runs in."""

    label: str = pydantic.Field(description="what it is")
    value: str = pydantic.Field(description="what it is now")
    shows: Shows | None = pydantic.Field(default=None, description="the block word it shows, where it is a state's")


class Named(Model):
    """A node as what a person calls it, and by its address, which a press follows (`record`): a
    part by its kind and its name, a stage by its job and its label."""

    address: str = pydantic.Field(description="its address, which a press follows")
    label: str = pydantic.Field(description="what a person calls it")


class GraphPort(Model):
    """A field or an artifact a node takes or gives, typed by its declaration: a `ref`
    annotation, or an artifact type."""

    name: str = pydantic.Field(description="its key: the name a wire names it by — a group's, a key's, or a stage's role")
    label: str = pydantic.Field(default="", description="what you read of it: the group it is on, or its key's last name; "
                                                  "none for a stage's, whose wire says what flows")
    side: Side = pydantic.Field(description="`in` for what the node reads or takes; `out` for what it gives")
    accepts: list[str] = pydantic.Field(description="the types it takes or gives: `physics`, `group`, `geometry/xao`")
    names: list[str] = pydantic.Field(default_factory=list, description="what the field holds, as its file writes it: the "
                                                                  "group, the material, the definition; none for a "
                                                                  "port a wire leaves")
    file: str | None = pydantic.Field(default=None, description="for a stage's output, its file in the stage's newest "
                                                          "finished run; none before one finished")
    actions: list[Action] = pydantic.Field(default_factory=list, description="for a stage's output, the lines that "
                                     "open it; none for a file femkit opens no way")


class GraphNode(Model):
    """A part, an object inside one, or a stage, as a diagram shows it: one field list for every
    node."""

    address: str = pydantic.Field(description="its address", title="node")
    family: Family = pydantic.Field(description="what it is: a part, an object inside one, or a stage")
    kind: str = pydantic.Field(description="its kind: a part's, an object's type, or a stage's")
    type: str | None = pydantic.Field(default=None, description="its type within its kind, where its declaration has "
                                                          "one: a condition's kind, a source's")
    part: str | None = pydantic.Field(default=None, description="for an object, the address of the part holding it")
    label: str = pydantic.Field(description="what you call it: a part by its name, an object by its key, a stage by its "
                                       "kind, with what tells it apart from another of its kind in its job")
    note: str | None = pydantic.Field(default=None, description="your note on it, from its file; none for a stage")
    section: str | None = pydantic.Field(default=None, description="the section it is shown in: for a stage, the one it "
                                                             "is made from, whose look its card wears")
    state: str | None = pydantic.Field(default=None, description="for a part or a stage, its state's name, as its table "
                                                           "names it: the inspector says it beside the word")
    shows: Shows | None = pydantic.Field(default=None, description="for a part or a stage, its block's one plain word")
    ports: list[GraphPort] = pydantic.Field(default_factory=list, description="the fields or the artifacts it takes or "
                                                                        "gives, each typed")
    issues: list[Issue] = pydantic.Field(default_factory=list, description="the findings that name it", title="findings")
    files: list[NodeFile] = pydantic.Field(default_factory=list, description="for a part, its files with their text; none for an "
                                 "object or a stage")
    keys: list[Field] = pydantic.Field(default_factory=list, description="for a part, every key its file may hold, with its "
                                 "help: what the page's editor explains and offers")
    facts: list[Fact] = pydantic.Field(default_factory=list, description="what its card says of it, in your names and "
                                 "values; for a stage, what it is made from, the same on every machine")
    run: list[Fact] = pydantic.Field(default_factory=list, description="for a stage, its run part: what only the machine's "
                               "runs give — the environment it runs in, whether it converged, what its newest run "
                               "read, its sets' count; none without a machine")
    opens: Action | None = pydantic.Field(default=None, title="folder", description="for a stage on a machine, the "
                                            "line that opens its folder; none without a machine, or before prep "
                                            "writes the folder")
    record: list[Named] = pydantic.Field(default_factory=list, description="for a stage, the parts and stages its record "
                                   "names: what it is made from")
    engine: str | None = pydantic.Field(default=None, description="for a stage of a kind keyed by the engine, its engine; "
                                                            "none for every other node")
    actions: list[Action] = pydantic.Field(default_factory=list, description="its state's next steps")


class Wire(Model):
    """One reference, or one artifact flowing, of the type both ends declare, in one direction
    everywhere: from what gives or is named to what takes or names it."""

    source: str = pydantic.Field(description="the node that gives, or is named", title="from")
    source_port: str | None = pydantic.Field(default=None, description="the port it leaves by: an output, or a group a "
                                                                 "component promises; none for a whole node",
                                       title="from port")
    target: str = pydantic.Field(description="the node that takes, or names", title="to")
    target_port: str | None = pydantic.Field(default=None, description="the port it reaches: the input it feeds, or the key "
                                       "that names; none for a definition used in a value, or an axis",
                                       title="to port")
    type: str = pydantic.Field(description="what it carries: a reference's type, `definition`, a node's kind, or a file type")
    address: str | None = pydantic.Field(default=None, description="for a reference, the address of the value that names; "
                                                             "none for a file flowing", title="written at")
    key: str | None = pydantic.Field(default=None, description="for a reference, the key that names it in the naming part's "
                                                         "file")


class Box(Model):
    """A box drawn around nodes: a grouping folder, a case, the study's geometries, or a job — a box,
    since "group" names a geometry's named group. Boxes of one kind never overlap."""

    address: str = pydantic.Field(description="what it is: a folder by its path, a case by its file's, the study's "
                                        "geometries by their cases' boxes joined by `+`")
    label: str = pydantic.Field(description="what you call it: a grouping folder by its name, a case's job by its axis "
                                       "values, the study's geometries `geometry`", title="box")
    kind: BoxKind = pydantic.Field(description="what it groups")
    members: list[str] = pydantic.Field(default_factory=list, description="the nodes and boxes inside it, by their "
                                                                    "addresses")
    state: str | None = pydantic.Field(default=None, description="for a job's box: the job's state; none before prep")
    shows: Shows | None = pydantic.Field(default=None, description="for a job's box: the word its card shows")
    actions: list[Action] = pydantic.Field(default_factory=list, description="for a job's box: the job's next steps")


class Graph(Model):
    """Every diagram the page draws, one shape: a block of a report."""

    kind: Literal["graph"] = "graph"
    nodes: list[GraphNode] = pydantic.Field(default_factory=list, description="its nodes, in reading order: by section, or "
                                                                        "a workflow's by case")
    wires: list[Wire] = pydantic.Field(default_factory=list, description="its wires")
    boxes: list[Box] = pydantic.Field(default_factory=list, description="its boxes")
    heads: str | None = pydantic.Field(default=None, description="the node that heads it, by its address: listed and never "
                                                           "drawn, its facts heading what is drawn; none for a workflow")
    forms: dict[str, str] = pydantic.Field(default_factory=dict, description="each form a translator of the "
                                           "project's gives that a wire of it carries, by its type, with its words, "
                                           "its row's `says`: no file type of femkit's declaration, which knows no "
                                           "project; its colour its category's, `form`'s")


# ------------------------------------------------------------------ the routes' answers

class RefusalAnswer(Model):
    """A refusal, as `--json` prints it and a route answers it: its kind, why, and what a person
    may do instead."""

    refused: str = pydantic.Field(description="the kind of refusal, `Refused`, `PlanStale`, …")
    code: str = pydantic.Field(description="which refusal of its kind: what a script tells it apart by")
    subject: str | None = pydantic.Field(default=None, description="what it is about")
    message: str = pydantic.Field(description="why: its sentence written whole")
    sentence: Sentence = pydantic.Field(description="why, its template and its values kept apart, each value by its name")
    issues: list[Issue] = pydantic.Field(default_factory=list, description="the findings it rests on, every one, shown "
                                   "before its sentence")
    next: list[Action] = pydantic.Field(default_factory=list, description="what you may do instead")

    @classmethod
    def of(cls, exc: Refusal) -> "RefusalAnswer":
        return cls(refused=exc.kind, code=exc.code, subject=exc.subject, message=str(exc.sentence),
                   sentence=exc.sentence, issues=list(exc.issues), next=list(exc.next))


class DefectAnswer(Model):
    """An error femkit did not expect: its kind and the operation's log, never a stack trace."""

    defect: str = pydantic.Field(description="the kind of error")
    message: str = pydantic.Field(default="an error femkit did not expect: a defect, or a system it needs that is "
                                    "unavailable", description="what is said")
    log: str | None = pydantic.Field(default=None, description="the command's log, where one was written")

    @classmethod
    def of(cls, exc: BaseException) -> "DefectAnswer":
        return cls(defect=type(exc).__name__, log=getattr(exc, "femkit_log", None))


class OperationInfo(Model):
    """One operation as `GET /api/operations` lists it."""

    name: str = pydantic.Field(description="`group.verb`")
    description: str = pydantic.Field(description="its help")
    effect: Effect = pydantic.Field(description="whether it only reads, run at once, or changes or removes, "
                                                  "planned and run once you agree")
    group: str = pydantic.Field(description="its command group, `\"\"` for none")
    words: list[str] = pydantic.Field(description="its command, the words after `femkit`, as the command line spells it")
    routes: dict[str, str] = pydantic.Field(description="each route it is served at, by the route's name: its run for one "
                                                  "that reads; its plan and its apply for one that changes")
    fills: list[Fill] = pydantic.Field(default_factory=list, description="each value its form asks for")
    request: dict[str, Any] = pydantic.Field(description="its request's JSON schema")
    result: dict[str, Any] = pydantic.Field(description="its result's JSON schema")
    choices: dict[str, list[str]] = pydantic.Field(default_factory=dict, description="for each field naming a template, an "
                                             "importer or an environment, the names it takes now")


class Shown(Model):
    """What the page reads of every result: its report and its findings, whether it is live, and, for
    an outcome, how it ended and its log — every other field the result's own, carried as it is."""

    model_config = pydantic.ConfigDict(extra="allow", frozen=True)

    report: Report = pydantic.Field(description="what the command shows")
    issues: list[Issue] = pydantic.Field(default_factory=list, description="its findings")
    live: bool = pydantic.Field(default=False, description="whether what it shows may change with no action of the "
                                                     "page's: the page reads it again at an interval while it is so")
    status: Literal["done", "failed", "planned"] | None = pydantic.Field(
        default=None, description="for an outcome, how it ended; `planned` before it runs")
    log: str | None = pydantic.Field(default=None, description="for an outcome, the folder of its log")


class RunAnswer(Model):
    """A read-only operation's answer."""

    ok: bool
    result: Shown


class Ended(Model):
    """The last line of an apply's answer, or the answer of an apply that ended before starting."""

    ok: bool
    outcome: Shown


class Lines(Model):
    lines: list[str] = pydantic.Field(default_factory=list, description="a step's log's last lines")


class Proof(Model):
    proof: str = pydantic.Field(description="the server's token's HMAC of the nonce given")


class Documents(Model):
    files: list[str] = pydantic.Field(description="every document the viewer shows")


class DocumentHeading(Model):
    level: int
    text: str
    anchor: str = pydantic.Field(description="its link anchor, by GitHub's rule")


class Document(Model):
    path: str
    text: str
    headings: list[DocumentHeading]


class Image(Model):
    path: str
    type: str = pydantic.Field(description="its media type")
    data: str = pydantic.Field(description="its bytes, in base64")

