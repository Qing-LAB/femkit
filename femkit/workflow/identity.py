"""A stage's record (workflow.md § 4; ADR 0036, as ADR 0037 decision 1 amends it): what it is made
from — `stage.json`, its model `StageFile`, written and read here alone (`kept`, `read`), by the name
the workflow's own declaration gives it, `stages.toml`'s `stage_record` (`named`), beside a stage
folder's request (jobs.md § 1.1), in whichever folder the run layer hands (`file`, `read`) — and its
ID, the SHA-256 of
the record and its shape number, as canonical JSON (core.md § 4): a record of another shape is never
at a stage's ID, and is invalid as every file is (conventions § 2).

**A stage is made from what it depends on, and nothing else, by one rule for every kind**: its
kind; each stage it takes an input from, by the role of that input; its documents, each with its
whole content — a solve's writer input among them, without a sentence of femkit's (`form.recorded`);
its tool — its name and the SHA-256, as a value, of the parts of its declaration it reads, the
formats it reads and writes, an engine held by its name alone (`tool`); the files it brings, each by
its SHA-256; for a kind keyed by the engine, the engine. No field is one kind's alone. Each part is
kept by its name, never folded into another.

**Never how it runs**: no environment, no machine, no process count, thread or GPU — the run
layer's (jobs.md). Never femkit's code, how the environment is installed, a whole plan, or a part
of a declaration the stage does not read: each file of femkit's code its folder runs is recorded
with its copy, by the prepare that copies it, in `prepared.json` (jobs.md § 3).

**Its documents** are built here, each by its kind (`BUILDERS`, the kinds a stage may be handed,
`documents.STAGE_DOCUMENTS`), from the stage as the graph derives it and the context its kind lists
alone (workflow.md § 5) — the very documents folder writing writes into its folder.
"""

from __future__ import annotations

import dataclasses
import types
from fractions import Fraction
from functools import cache
from pathlib import Path
from typing import Any, Callable, Literal, Mapping, Union, get_args, get_origin, get_type_hints

from pydantic import Field, create_model, model_serializer

from femkit.core import actions, persist
from femkit.core.operations import Context
from femkit.core.schema import LENGTH, Measure, Model, Read, read_record
from femkit.core.sentence import Sentence, file_number, lines, say
from femkit.core.units import Quantity, Units
from femkit.definitions import catalogue
from femkit.definitions.stages import document
from femkit.core.errors import Refused
from femkit.programs.engines import form
from femkit.programs import store
from femkit.programs import documents
from femkit.geometry import steps
from femkit.models import cases, defs, inputs, scripts
from femkit.models.observables import OBSERVABLE, OBSERVED
from femkit.models.typed import ONE
from femkit.projects import door
from femkit.projects.addresses import Address

#: The shape `stage.json` is written in (models.md § 2): a file of another reads `unreadable`, never as
#: a stage (workflow.md § 4) — part of a stage's ID, so raising it makes every stage anew once.
SHAPE = 12


#: The key of a field's words in the person's terms, where a stage made anew names what differs
#: (workflow.md §§ 4, 10): a sentence of femkit's own, `{name}` the name of the entry — a file, a
#: document's file, a stage's kind — set apart by the message renderer (core.md § 12).
SAID = "said"


def _said(words: str) -> dict:
    return {SAID: words}


class Took(Model):
    """A stage another takes an input from: its kind and its ID, what its address is formed by."""

    kind: str = Field(description="its stage kind")
    id: str = Field(description="its ID")


class _Held(Model):
    """A table of what one stage has, each field where it has it: written with the fields it has
    alone, so a field it lacks is no key of its file — the same bytes, the same ID."""

    @model_serializer(mode="wrap")
    def _present(self, handler):
        return {k: v for k, v in handler(self).items() if v is not None}


#: The parts of a tool's declaration a stage reads, and is made from: the formats it reads and writes
#: — never its description, its basis or the programs it runs, which are femkit's code (workflow.md
#: § 4).
TOOL_PARTS = ("reads", "writes")


class StageTool(_Held):
    """A stage's tool (workflow.md §§ 2.1, 4): its declaration's name, and the SHA-256 of the parts of
    its declaration it reads, the formats it reads and writes — none for an engine, held by its name
    alone; for a mesher, each key of the mesh recipe with its row's outcome (translation.md §§ 5, 6.5),
    never the row's words."""

    name: str = Field(description="its declaration, by its name")
    sha256: str | None = Field(default=None, description="the SHA-256, as canonical JSON, of the formats it reads "
                               "and writes; none for an engine, held by its name alone")
    recipe: dict[str, str] | None = Field(default=None, description="for a mesher, each key of the mesh recipe with "
                                          "its row's outcome", json_schema_extra={"doc": "translation.md § 6.5"})


#: The document a solve's record holds of what its engine's write is handed (workflow.md § 4): the
#: writer input, without a sentence of femkit's (`form.recorded`).
WRITER_INPUT = "writer_input"


@cache
def recorded(shape: Any) -> Any:
    """The type a stage's record holds a part of the writer input by, derived from its one home,
    `form.WriterInput` (models.md § 9.1), as `form.recorded` writes it: a dataclass its model, every field
    but those the record holds none of (`form.UNRECORDED`); a tuple a list; a table each value so
    derived; a union each of its types but `complex`, which no handed value is; any other type
    itself — so each key of `stage.json` is typed."""
    if dataclasses.is_dataclass(shape):
        hints = get_type_hints(shape)
        fields = {f.name: (recorded(hints[f.name]), ...) for f in dataclasses.fields(shape)
                  if (shape, f.name) not in form.UNRECORDED}
        name = form.WriterInput.__name__ + ("" if shape is form.WriterInput else shape.__name__)
        return create_model(name, __base__=Model, __doc__=f"Of a solve's writer input, as its record holds it: "
                                                        f"`{shape.__name__}` (`femkit/programs/engines/form.py`).",
                            **fields)
    held, args = get_origin(shape), get_args(shape)
    if held is tuple:
        return list[recorded(args[0])]
    if held is dict:
        return dict[args[0], recorded(args[1])]
    if held is Union or held is types.UnionType:
        return Union[tuple(recorded(a) for a in args if a is not complex)]
    return shape

#: Each document a stage's record holds, by its kind — every kind a stage may be handed
#: (`documents.STAGE_DOCUMENTS`), each by its one model (`stages.document`), and a solve's writer
#: input, in the shape its one home declares (`femkit/programs/engines/form.py`): what a stage's record holds
#: of each, its whole content.
Documents = create_model(
    "Documents", __base__=_Held,
    __doc__="Each document of a stage's record, by its kind, with its whole content, in the shape the stage "
            "programs' documents declare (`femkit/programs/documents.py`), and a solve's writer input in "
            "the shape `femkit/programs/engines/form.py` declares",
    **{kind: (document(kind) | None, Field(default=None, description=f"its `{kind}` document"))
       for kind in documents.STAGE_DOCUMENTS},
    **{WRITER_INPUT: (list[recorded(form.WriterInput)] | None, Field(
        default=None, description="for a solve, its writer input at each set of its case's loop, in order — one where "
                                  "it has none: every value its engine's write is handed, with its handle and its "
                                  "unit, and no sentence of femkit's",
        json_schema_extra=_said("the values femkit hands the engine")))})


class Record(Model):
    """A stage's record, what it is made from (workflow.md § 4), by the one rule for every kind: a
    field a kind has nothing for is empty, never a field of one kind's alone; nothing of how it
    runs."""

    kind: str = Field(description="its stage kind",
                      json_schema_extra={"doc": "workflow.md § 2.1", **_said("its kind")})
    takes_from: dict[str, Took] = Field(description="each input it reads from a stage before it, by the role its "
                                                    "program calls it: the stage that writes it",
                                        json_schema_extra=_said("the {name} stage it reads"))
    documents: Documents = Field(description="each document femkit writes for it, by its kind, with its whole "
                                             "content", json_schema_extra=_said("the {name} femkit writes for it"))
    tool: StageTool | None = Field(description="its tool, where it is not its own kind: its name and the SHA-256 of "
                                               "the parts of its declaration it reads",
                                   json_schema_extra=_said("its tool ({name})"))
    brings: dict[str, str] = Field(description="each file of the part it brings, by its name, with its SHA-256",
                                   json_schema_extra=_said("your file {name}"))
    engine: str | None = Field(description="the engine, for a kind keyed by it", json_schema_extra=_said("the engine"))


class StageFile(Model):
    """`stage.json`: the stage's record, `record`, whose canonical SHA-256 with the record's shape is
    its ID (workflow.md § 4). What a folder was prepared for is its `prepared.json`, the run layer's
    one record of it (jobs.md § 3)."""

    schema_: Literal[SHAPE] = Field(alias="schema", description="the shape of this file, raised when it changes — "
                                    "part of the stage's ID, so raising it makes every stage anew",
                                    json_schema_extra={"doc": "models.md § 2"})
    record: Record = Field(description="what it is made from, whose canonical SHA-256 with the shape is its ID")

    @property
    def kind(self) -> str:
        return self.record.kind

    @property
    def takes_from(self) -> dict[str, Took]:
        return self.record.takes_from


def tool(name: str, declaration: Any) -> StageTool:
    """A stage's tool, as its record holds it (workflow.md § 4): its name, and the SHA-256, as
    canonical JSON, of the parts of its ``declaration`` it reads, `TOOL_PARTS` — none for a
    declaration that declares none of them, an engine's, held by its name alone; for a mesher, each key
    of the mesh recipe with its row's outcome (translation.md § 5)."""
    parts = [p for p in TOOL_PARTS if p in type(declaration).model_fields]
    if not parts:
        return StageTool(name=name)
    held = declaration.model_dump(mode="json", by_alias=True)
    rows = getattr(declaration, "recipe", None)
    return StageTool(name=name, sha256=persist.canonical_sha256({p: held[p] for p in parts}),
                     recipe={k: r.outcome for k, r in rows.items()} if rows is not None else None)


def made(kind: str, takes_from: dict[str, Took] | None = None, *, stage_documents: dict[str, Any] | None = None,
         tool: StageTool | None = None, brings: dict[str, bytes] | None = None,
         engine: str | None = None) -> Record:
    """The record of a stage of ``kind``, by the one rule (workflow.md § 4): each file it brings by its
    SHA-256; never its case's ID, nor anything of where or how it runs."""
    return Record(kind=kind, takes_from=takes_from or {}, documents=stage_documents or {}, tool=tool,
                  brings={name: persist.digest(data) for name, data in sorted((brings or {}).items())},
                  engine=engine)


def _held(record: Record) -> dict[str, Any]:
    return record.model_dump(mode="json", by_alias=True)


def identity(record: Record) -> str:
    """A stage's ID: the SHA-256 of the canonical JSON of its record and the record's shape (core.md
    § 4; workflow.md § 4)."""
    return persist.canonical_sha256({"schema": SHAPE, "record": _held(record)})


def _words(model: type[Model], field: str) -> str:
    return (model.model_fields[field].json_schema_extra or {})[SAID]


def _entry(words: str, name: Any) -> Sentence:
    """An entry of a stage's record in the person's words (`SAID`), its name set apart where they
    name it."""
    return say(words, name=name) if "{name}" in words else say(words)


def differs(old: Record, new: Record, files: Mapping[str, str]) -> list[Sentence]:
    """Each entry of a stage's record that differs between ``old`` and the ``new`` stage that
    replaces it, in the person's words, each its field's own (`SAID`; workflow.md §§ 4, 10): `your
    file geometry.py`, `the recipe.json femkit writes for it` — a document by its file in the
    stage's folder, ``files`` — `the mesh stage it reads`, `the values femkit hands the engine`;
    each name in them set apart (core.md § 12)."""
    was, now = _held(old), _held(new)
    named_ = {"takes_from": lambda role, m: m.takes_from[role].kind, "documents": lambda kind, m: files.get(kind, kind),
              "brings": lambda name, m: name}
    out: list[Sentence] = []
    for key in Record.model_fields:
        a, b = was.get(key), now.get(key)
        if a == b:
            continue
        if key in named_:
            a, b = a or {}, b or {}
            for name in sorted({*a, *b}):
                if a.get(name) == b.get(name):
                    continue
                own = (Documents.model_fields[name].json_schema_extra or {}).get(SAID) if key == "documents" else None
                out.append(say(own) if own else
                           _entry(_words(Record, key), named_[key](name, new if name in b else old)))
        else:
            held = getattr(new, key)
            out.append(_entry(_words(Record, key), held.name if isinstance(held, StageTool) else held))
    return list(dict.fromkeys(out))


def named(ctx: Context) -> str:
    """The name of the file a stage's folder keeps what it is made from in, `stage.json`, as the
    workflow declares it (`stages.toml`'s `stage_record`; workflow.md § 4)."""
    return catalogue.stages(ctx).stage_record


def kept(ctx: Context, record: Record) -> dict[str, bytes]:
    """`stage.json`, as its folder keeps it — the stage's record to the jobs domain's one writer
    (jobs.md § 1.1)."""
    held = StageFile(schema=SHAPE, record=record)
    return {named(ctx): persist.json_text(held.model_dump(mode="json", by_alias=True)).encode("utf-8")}


def file(ctx: Context, folder) -> Path:
    """Where the stage in ``folder`` keeps its record, `stage.json`, beside its request (jobs.md
    § 1.1)."""
    return Path(folder) / named(ctx)


def read(ctx: Context, folder) -> Read:
    """The record of the stage in ``folder``, as its `stage.json` says, in whichever machine's run
    folder it lies (workflow.md § 4): there or not, and, where it does not read in the shape femkit
    writes, why — a file stating another shape does not load (models.md § 2)."""
    return read_record(file(ctx, folder), StageFile)


def programs_in(templates: list[list[str] | None], programs: Mapping[str, Any]) -> list[str]:
    """The femkit programs ``templates`` run, by their paths: each argument of each femkit's one table
    of its programs holds (jobs.md § 1.1) — wherever it stands in its argument list."""
    return sorted({a for template in templates if template for a in template if a in programs})


# ------------------------------------------------------------------ its documents

@dataclasses.dataclass(frozen=True)
class Handing:
    """What building a stage's documents reads beside the stage (workflow.md § 5): the unit table;
    the artifact types; the programs; the artifact type of the run-status record (`stages.toml`'s
    `status`); the study's formulation, and every formulation by its name; each definition's unit's
    dimension, and each declared an `int`; the project as opened — the part a stage brings, its files and its text, what its
    script reads; and the project's check, as its folder's state allows it (`projects.state.checking`):
    the next step of a refusal here."""

    units: Units
    artifacts: Mapping[str, Any]
    programs: Mapping[str, Any]
    status: str
    formulation: Any
    opened: door.Opened
    check: tuple[actions.Action, ...]
    formulations: Mapping[str, Any] = dataclasses.field(default_factory=dict)
    dimensions: Mapping[str, Any] = dataclasses.field(default_factory=dict)
    whole: frozenset[str] = frozenset()       # each definition declared an `int`, handed as a whole number


def _number(held: cases.Exact | None) -> float | None:
    return float(cases.quantity(held).value) if held is not None else None


def _length(held: cases.Exact, unit: str, units: Units) -> float:
    """A length a case holds in a frame of ``unit``, as the nearest double to its exact value, by the
    one step that turns an exact value into a double (`Units.nearest`; geometry.md § 2)."""
    return units.nearest(cases.quantity(held), unit)


def _frame(s: Any) -> tuple[int, str, dict[str, int]]:
    component = s.case.component
    return (int(Fraction(component.frame.dimension)), component.frame.unit,
            {g: int(Fraction(d)) for g, d in component.groups.items()})


def _provenance(s: Any, h: Handing) -> dict[str, Any]:
    """What a file a stage's run writes says it applies to (models.md § 3), of what the stage is
    made from, as data: the study, the case's point — its values of the axes that make cases, each as
    the case holds it, by its axis's address (`documents.POINT`), never its ID, which its loop
    changes, and never spelt, which is femkit's code and its attributes document's (`attributes_of`)
    — and the engine; never where it runs, which its run says (workflow.md § 4)."""
    point = {k: v.model_dump(mode="json") if isinstance(v, cases.Exact) else v for k, v in s.case.point.items()}
    return {"study": s.study.address.name, "point": point, "engine": s.engine}


def _inputs(s: Any, h: Handing) -> dict:
    """The geometry's (geometry.md § 2; translation.md § 9): each value its script reads, by its name
    under `defs` — a length under `frame`, in the frame's unit, a double; an angle in degrees, a number
    as itself, each by its declared type, an `int` a whole number — what its stage's values document is
    derived from (workflow.md § 4). Read from the case and the declared types alone, as `fed` reads it."""
    dimension, unit, _ = _frame(s)
    values: dict[str, Any] = {}
    whole = getattr(h, "whole", frozenset())
    for name, held in s.case.component.inputs.items():
        q = cases.quantity(held)
        if q.dimension == LENGTH:
            values.setdefault(documents.FRAME, {})[name] = _length(held, unit, h.units)
        else:
            values[name] = int(q.value) if name in whole else h.units.nearest(q, h.units.si(q.dimension))
    return documents.make(documents.INPUTS, defs=values)


def _contract(s: Any, h: Handing) -> dict:
    dimension, _, groups = _frame(s)
    mesh = s.part.data.outputs.mesh if s.part is not None else None
    return documents.make(documents.CONTRACT, dimension=dimension, groups=groups,
                          mesh=mesh.order if mesh is not None else None)


def _recipe(s: Any, h: Handing) -> dict:
    dimension, unit, groups = _frame(s)
    recipe = s.case.mesh
    return documents.make(documents.RECIPE, dimension=dimension, groups=groups,
                          size=_length(recipe.size, unit, h.units), order=int(Fraction(recipe.order)),
                          growth=_number(recipe.growth),
                          sizes={g: _length(v, unit, h.units) for g, v in recipe.sizes.items()})


def _handed(s: Any, h: Handing) -> dict:
    """What a conversion is handed (geometry.md §§ 7.1, 8): each promised group of a dimension its
    converter hands, the levels at which its converter keeps a piece two of them share in each, and the
    converter, by its name."""
    dimension, _, groups = _frame(s)
    return documents.make(documents.HANDED, dimension=dimension,
                          groups=steps.handed(s.declaration, dimension, groups),
                          keeps_shared=s.declaration.kept_shared(dimension), tool=s.tool)


def _read(s: Any, h: Handing) -> dict:
    """The read's (workflow.md § 2.4): the formulation's field and its unit, the standard form the
    stage gives, the role it is handed the run-status record under, and its file's provenance."""
    artifact_form = next(h.artifacts[ty].form for ty in s.gives.values() if h.artifacts[ty].form is not None)
    return documents.make(documents.READ, field=h.formulation.unknown.name, unit=h.formulation.unknown.unit,
                          dimension=_frame(s)[0], form=artifact_form.model_dump(mode="json"),
                          status=next(r for r, i in s.takes.items() if i.type == h.status),
                          attributes=_provenance(s, h))


def solve_of(s: Any) -> Any:
    """The solve a stage takes its form's outputs from (workflow.md § 2.1): the one lookup, which an
    observe stage's documents and its values document both take."""
    return next(i.source for i in s.takes.values() if i.source.declared.sourced("outputs") == "form")


def handed_whole(values: Mapping[str, Any], s: Any, layout: Any, check: tuple[actions.Action, ...]) -> None:
    """Refused, `no-single-value`, where a value a stage's script reads has no single number at its case —
    a definition that is an array, a material's table or model, one material with two values, two
    materials of one name (`defs.NoSingleValue`) — naming the chain, its subject the script (models.md
    § 13; translation.md § 9)."""
    lacking = defs.no_single_value(values)
    if not lacking:
        return
    chain, why = lacking[0]
    part = s.part
    raise Refused(say("{script} of {part} reads {read}, which has no single value at a case of {study}: {why}",
                      script=layout.script(part.address.kind), part=part.address.name,
                      read=f"{scripts.ALIAS}.{chain}", study=s.study.address.name, why=why),
                  check, code=NO_SINGLE_VALUE,
                  subject=str(Address(part.address.kind, part.address.name, file=layout.script(part.address.kind))))


def _observe(s: Any, h: Handing) -> dict:
    """An observe stage's (models.md § 10.1): what its part declares (workflow.md § 4) — each
    observable with its function, its declared type and unit, and the unit each of its `dims` is
    declared in; each set of the case's loop — one, unnamed, where it has none — with the values there
    its script reads under `defs` but those its engine was given, which its values document derives
    from its solve's (translation.md § 9; workflow.md § 4) — the definitions its chains read by the one
    answer (`scripts.definitions_read`), each by its declared type, refused at prep where one cannot
    be handed (`handed_whole`); the loop's dimensions, each coordinate with its values in SI and the
    unit its axis is written in (`_loop`); the solve's folder, and the file's provenance — the study,
    the case's point and the engine, held once (workflow.md § 4), and the part. Never the one store's
    spelling of them — a unit's SI spelling, a description, an attribute's name — femkit's code,
    which its attributes document is derived with (`attributes_of`); never the part's script, which
    the stage holds once, in `brings`, and its program is handed by `{part_script}`, as the
    geometry's is, nor the script's SHA-256, which its program adds from the script it ran; never its
    program's time limit, which femkit's zip hands its run, nor the name of its run's record of what
    it took, a run fact its program is handed as a placeholder, `{shared}` (workflow.md §§ 2.1, 4;
    framework.md § 7.1)."""
    part, units = s.part, h.units
    observables = {name: {"function": o.function, "type": o.type, "unit": o.unit, "dims": dict(o.dims), "line": None}
                   for name, o in part.data.observables.items()}
    read = [c for c in scripts.chains(h.opened, part) if c.split(".")[0] != documents.ENGINE]
    taken = scripts.definitions_read(read, h.opened.layout.defs.tables,
                                     [n for n, d in h.dimensions.items() if d == LENGTH])
    made = s.made_case
    sets = [{"name": one.name, "defs": defs.chosen(defs.valued(
        one.case, {n: v for n, v in one.definitions.items() if n in taken}, one.exact, h.dimensions, units,
        h.formulations), read)} for one in made.sets]
    for one in sets:
        handed_whole(one["defs"], s, h.opened.layout, h.check)
    solve = solve_of(s)
    return documents.make(documents.OBSERVE, observables=observables, sets=sets, loop=_loop(made, h),
                          solve=f"{solve.kind}/{solve.id}",
                          attributes={**_provenance(s, h), "part": str(part.address)})


def attributes_of(s: Any, opened: door.Opened, units: Units) -> dict:
    """A read's or an observe stage's attributes document (workflow.md § 4; models.md § 3), derived
    when prep writes its folder from its documents, which its record holds, its case's point and, for
    an observe stage, its part's file, which its record holds by its SHA-256: the attributes the one
    store writes on the file — the study, the case's point as its study writes it, each value in its
    file's form (`sentence.file_number`), and the engine; an observe stage's its shape and its part —
    on each observable — its `units`, its SI unit spelt by `coherent`, its `declared_unit`, and its
    `long_name`, the comment above its table, else its name — and on each coordinate, of its `dims`
    and of the loop's, its `units` and its `declared_unit`, each table by the store's names
    (`values`). So a change to how femkit spells them makes no stage anew."""
    observe = s.documents.get(documents.OBSERVE)
    given = (observe or s.documents[documents.READ])["attributes"]
    point = cases.at_point({k: v if isinstance(v, str) else file_number(v.value, v.unit) if isinstance(v, Measure)
                            else file_number(v) for k, v in s.made_case.point.items()})
    file = {"study": given["study"], "point": point, "engine": given["engine"]}
    if observe is None:
        return documents.make(documents.ATTRIBUTES, file=file, variables={}, coordinates={})
    table = opened.layout.objects[OBSERVABLE].keys

    def unit_of(declared: str) -> dict[str, str]:
        return {store.UNITS: units.coherent(declared, units.unit(declared).dimension), store.DECLARED_UNIT: declared}

    variables = {name: {**unit_of(o["unit"]), store.LONG_NAME: door.comment(opened, s.part, (*table, name)) or name}
                 for name, o in observe["observables"].items()}
    coordinates = {c["name"]: unit_of(c["unit"]) for d in observe["loop"] for c in d["coordinates"]}
    coordinates |= {d: unit_of(u) for o in observe["observables"].values() for d, u in o["dims"].items()}
    return documents.make(documents.ATTRIBUTES, file={store.SCHEMA: OBSERVED, **file, "part": given["part"]},
                          variables=variables, coordinates=coordinates)


def _loop(made: cases.MadeCase, h: Handing) -> list[dict]:
    """The dimensions of a case's loop, in order (models.md § 10.1): each loop axis one, named as a
    case's label names it, its values in SI its coordinate; a group stepping together one, named by
    the group, each of its axes a coordinate on it, in the order `[together]` lists them — each value
    as its set's table holds it, a quantity in SI, a number as itself, a dataset by its name — each
    coordinate with the unit its axis is written in (models.md § 3)."""
    out = []
    written = made.sets[0].point if made.sets else {}
    for dimension, coordinates in made.dims:
        positions = list(dict.fromkeys(tuple(_coordinate(row[a], getattr(written.get(a), "unit", None), h)
                                        for _, a in coordinates) for row in made.case.loop))
        out.append({"dimension": dimension, "coordinates": [
            {"name": name, "values": [position[i][0] for position in positions], "unit": positions[0][i][1]}
            for i, (name, _) in enumerate(coordinates)]})
    return out


def _coordinate(held: Any, unit: str | None, h: Handing) -> tuple[Any, str]:
    """A loop axis's value as a coordinate holds it, with the unit it is declared in (models.md § 3):
    a quantity in SI, the nearest double to its exact value (`Units.nearest`), declared in the unit its
    axis is written in — for an axis that states none, the SI unit of what it varies its point holds,
    spelt by `coherent` (`axes.si_unit`); a number's exact text a number, a name as itself, each in
    `1`."""
    q = cases.quantity(held)
    if q is not None:
        return h.units.nearest(q, h.units.si(q.dimension)), unit
    try:
        return h.units.nearest(Quantity(Fraction(str(held))), ONE), ONE
    except (ValueError, ZeroDivisionError):
        return str(held), ONE


#: The code of prep's refusal of a definition a script reads that cannot be handed to it.
NO_SINGLE_VALUE = "no-single-value"


#: Each document a stage may be handed and its record holds, by its name
#: (`documents.STAGE_DOCUMENTS`): what builds it. The solve's `parameters` comes from the form its
#: write returns, built by prep, and its `on_groups` from its writer input, by folder writing: each
#: derived from its writer input, so its record holds neither (workflow.md § 4).
BUILDERS: dict[str, Callable[[Any, Handing], dict]] = {
    documents.INPUTS: _inputs, documents.CONTRACT: _contract, documents.RECIPE: _recipe, documents.HANDED: _handed,
    documents.READ: _read, documents.OBSERVE: _observe}

#: The documents a case's geometry and its mesh are handed, by their names (workflow.md § 4): the
#: component's inputs and the mesh recipe. An axis that makes cases changes one of them
#: (`axes.changes`), and they tell one case's stages from another's (`fed`, `of_case`).
FED = (documents.INPUTS, documents.RECIPE)


def built(s: Any, h: Handing) -> dict[str, Any]:
    """The documents of the stage ``s``'s record — as the graph derives it — each by its kind, built
    from its listed context alone (workflow.md § 5): each its kind declares that a builder builds,
    and, for a stage an engine's write is handed for, its writer input (`form.recorded`)."""
    out = {d: BUILDERS[d](s, h) for d in s.declared.documents if d in BUILDERS}
    return out | ({WRITER_INPUT: [form.recorded(h) for h in s.writer_input]} if s.writer_input is not None else {})


# ------------------------------------------------------------------ a case's stages, by their records

def fed(case: cases.Case, units: Units, whole: frozenset[str] = frozenset()) -> dict[str, dict]:
    """The documents ``case``'s geometry and mesh are handed (`FED`), each built from the case
    alone — and ``whole``, each definition declared an `int` — as their builders build them: the values
    that tell one case's stages from another's (models.md § 5.1), never its ID, which no record holds
    (workflow.md § 4)."""
    s, h = types.SimpleNamespace(case=case), types.SimpleNamespace(units=units, whole=whole)
    return {kind: BUILDERS[kind](s, h) for kind in FED}


def of_case(records: Mapping[Any, Record], case: cases.Case, units: Units,
            took: Callable[[Any, Took], Any], writer: Callable[[Record, cases.Case], Any] | None = None,
            whole: frozenset[str] = frozenset()) -> set[Any]:
    """The stages of ``records`` that are ``case``'s (workflow.md § 4: "A case's stages are those whose
    values of what they are fed are the case's"): each whose own documents and those of every stage
    it takes from, each in turn, hold each of `FED`, each as the case's own — its geometry's, its
    mesh's, and every stage after its mesh — and whose solve's writer input, and that of every solve
    it takes from, is the one ``writer`` gives for the case at every set of its loop, as its record
    holds it — so a solve on the same mesh with another loop is another case's — with every stage
    they take from. ``took`` gives the key of the stage a record takes from, by its `Took`."""
    own = {k: persist.canonical_sha256(v) for k, v in fed(case, units, whole).items()}
    memo: dict[Any, tuple[dict[str, set[str]], bool] | None] = {}

    def held(key: Any) -> tuple[dict[str, set[str]], bool]:
        if memo.get(key) is None:
            memo[key] = ({}, False)          # a stage taking from itself, through a broken record, ends here
            record = records.get(key)
            found: dict[str, set[str]] = {}
            fed_its = True
            if record is not None:
                docs = record.documents.model_dump(mode="json", by_alias=True)   # as its builder made it
                for kind in FED:
                    if docs.get(kind) is not None:
                        found.setdefault(kind, set()).add(persist.canonical_sha256(docs[kind]))
                if writer is not None and docs.get(WRITER_INPUT) is not None:
                    fed_its = writer(record, case) == docs[WRITER_INPUT]
                for t in record.takes_from.values():
                    sums, ok = held(took(key, t))
                    fed_its = fed_its and ok
                    for kind, held_sums in sums.items():
                        found.setdefault(kind, set()).update(held_sums)
            memo[key] = (found, fed_its)
        return memo[key]

    mine = {k for k in records if held(k)[1] and held(k)[0].keys() == own.keys()
            and all(held(k)[0][d] == {own[d]} for d in own)}
    out, todo = set(mine), list(mine)
    while todo:
        key = todo.pop()
        record = records.get(key)
        for t in record.takes_from.values() if record is not None else ():
            k = took(key, t)
            if k in records and k not in out:
                out.add(k)
                todo.append(k)
    return out


# ------------------------------------------------------------------ what its lines became

#: The one order a stage's worst is the latest of (models.md § 10.1): a row's outcomes, a
#: customization's, and a proof's want — `unproven`, every solve's until a proof covers it
#: (plan § 4, T, slice 5).
UNPROVEN = "unproven"
WORST = (form.EXACT, form.APPROXIMATED, form.LEFT_OUT, "customized", UNPROVEN, "custom-input", form.UNSUPPORTED)


class Outcomes(Model):
    """What a stage's lines became, as its record holds them (translation.md § 5; models.md § 10.1): its
    worst, the latest of `WORST` its lines reach — none for a stage of no line — each line left out,
    approximated or `unsupported`, by its origin, or a recipe's key by its name; and each line written
    by a row no run has checked, by its map key and its level or choice — none for a key of one row.
    The one shape `case show` and `result show` carry them in, and a stage's card says (`outcomes_said`)."""

    worst: str | None = Field(default=None, description="its worst line's outcome, in one order: exact, approximated, "
                              "left out, customized, unproven, custom input, unsupported",
                              json_schema_extra={"doc": "models.md § 10.1"})
    left_out: list[str] = Field(default_factory=list, description="each line left out, by its origin; for a mesh "
                                                                  "stage, each key of its recipe")
    approximated: list[str] = Field(default_factory=list, description="each line written another way")
    unsupported: list[str] = Field(default_factory=list, description="each line its engine cannot take, by its origin")
    unchecked: list[tuple[str, str | None]] = Field(default_factory=list, description="each line written by a row no "
                                                    "run has checked: its map key, and its level or choice")


def outcomes(record: Record, engine: Any) -> Outcomes:
    """What the stage of ``record`` says of its lines, read from its record alone, and from the map of
    ``engine`` — its one loader's answer — for whether a row is checked, which no record holds
    (translation.md § 5; models.md § 10.1): a solve's — each line of its writer input at every set, its
    worst at least `unproven`, no proof being built; a mesh stage's — each key of its recipe its document
    states, by its mesher's row's outcome, which no proof covers; none for any other."""
    if record.tool is not None and record.tool.recipe is not None and record.documents.recipe is not None:
        recipe = record.documents.recipe.model_dump(mode="json")
        stated = {k: o for k, o in record.tool.recipe.items() if recipe.get(k) not in (None, {}, [])}
        said = lambda o: [k for k, x in stated.items() if x == o]
        return Outcomes(worst=max([form.EXACT, *stated.values()], key=WORST.index),
                        left_out=said(form.LEFT_OUT), approximated=said(form.APPROXIMATED))
    written = record.documents.writer_input
    if not written:
        return Outcomes()
    held = [h.model_dump(mode="json") for h in written]
    lines = [line for h in held for line in h["lines"]]
    formulations = list(dict.fromkeys(p["formulation"] for h in held for s in h["steps"] for p in s["physics"]))
    by = lambda o: list(dict.fromkeys(line["address"] for line in lines if line["row"]["outcome"] == o
                                      and line["address"] is not None))
    unchecked = list(dict.fromkeys(
        (line["key"], line["row"]["at"]) for line in lines
        if line["made"] == form.ROW and line["row"]["outcome"] in form.WRITTEN and engine is not None
        and (r := engine.row(formulations, line["key"], line["row"]["at"])) is not None and r.checked is None))
    reached = [line["row"]["outcome"] for line in lines]
    return Outcomes(worst=max([UNPROVEN, *reached], key=WORST.index), left_out=by(form.LEFT_OUT),
                    approximated=by(form.APPROXIMATED), unsupported=by(form.UNSUPPORTED), unchecked=unchecked)


def outcomes_said(o: Outcomes, engine: str | None) -> Sentence:
    """A stage's outcomes in words, the one way `case show`, `result show` and a stage's card say them
    (translation.md § 5; models.md § 10.1; web.md § 7.6), a sentence formed by the message renderer,
    which each surface draws: its worst, with each line `unsupported`; each line left out; each
    written another way; and each written by a row no run has checked, with the note of such a row;
    an empty one for a stage of no line."""
    if o.worst is None:
        return Sentence.plain("")
    out = [say("{worst}: {lines}", worst=Sentence.plain(o.worst), lines=o.unsupported) if o.unsupported
           else Sentence.plain(o.worst)]
    out += [say("left out: {lines}", lines=o.left_out)] if o.left_out else []
    out += [say("written another way: {lines}", lines=o.approximated)] if o.approximated else []
    out += [say("{rows}: {note}", rows=[f"{key} at {at}" if at else key for key, at in o.unchecked],
                note=inputs.not_checked(engine))] if o.unchecked else []
    return lines(out, "; ")
