"""A stage's identity (workflow.md § 4; ADR 0036): what it is made from — `stage.json`, its model
`MadeFrom`, written and read here alone (`kept`, `read`), by the name the workflow's own declaration
gives it, `stages.toml`'s `stage_record` (`named`): to the jobs domain, which knows nothing of
stages, it is a maker's file of a calculation folder (jobs.md § 1.1), which that domain alone finds
in a folder (`folders.maker_file`, `file`) — and its ID, the SHA-256 of `made_from` and the
record's shape number, as canonical JSON (core.md § 4): a record of another shape is never at a
stage's ID, and is invalid as every file is (conventions § 2).

**A stage is made from what it depends on, and nothing else, by one rule for every kind**: its
kind; each stage it takes an input from, by the role of that input; its documents, each with its
whole content; its filler — its type, its name and the SHA-256, as a value, of the parts of its
declaration its filler type names (`filler`); the files it brings, each by its SHA-256; for a solve,
what its engine's writer is handed; for a kind keyed by the engine, the engine; and where it runs —
the environment by its name, the target's machine by its record's identity of the host, never the
record's name. No field is one kind's alone. Each part is kept by its name, never folded into
another.

Never femkit's code, how the environment is installed, a whole plan, or a part of a declaration the
stage does not read: each file of femkit's code its folder runs is recorded with its copy, by the
prepare that copies it, in `prepared.json` (jobs.md § 3).

**Its documents** are built here, each by its kind (`BUILDERS`, the stage programs' documents'
kinds, `documents.SHAPES`), from the stage as the graph derives it and the context its kind lists
alone (workflow.md § 5) — the very documents folder writing writes into its folder. And what a
stage of a kind states inside a job (`within`) is here too, since the environment its identity
holds resolves by the GPUs it asks (workflow.md §§ 4, 5).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable, Literal, Mapping

from pydantic import Field, create_model, model_serializer

from femkit.core import persist
from femkit.core.operations import Context
from femkit.core.schema import LENGTH, Model
from femkit.core.units import Units
from femkit.core.words import quoted
from femkit.definitions import catalogue
from femkit.definitions.stages import StageKind
from femkit.engines.stages import documents
from femkit.geometry import steps as geometry_steps
from femkit.jobs import folders, prepare, record, runs
from femkit.jobs.request import Resources
from femkit.models import cases
from femkit.models.observables import OBSERVABLE, OBSERVED
from femkit.projects import door

#: The shape `stage.json` is written in (models.md § 2): a file of another reads `unreadable`, never as
#: a stage (workflow.md § 4) — part of a stage's ID, so raising it makes every stage anew once.
SHAPE = 7


#: The key of a field's words in the person's terms, where a stage made anew names what differs
#: (workflow.md §§ 4, 10): `{}` the name of the entry — a file, a document's file, a stage's kind.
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


class Filler(_Held):
    """What fills a stage (workflow.md §§ 2.1, 4): its filler type, its declaration's name, and the
    SHA-256 of the parts of its declaration its filler type names, `stage_parts` — none where it
    names none of them: held by its name alone."""

    type: str = Field(description="its filler type")
    name: str = Field(description="its declaration, by its name")
    sha256: str | None = Field(default=None, description="the SHA-256, as canonical JSON, of the parts of its "
                               "declaration its filler type names (`stage_parts`); none where it names none")


#: Each document femkit may write for a stage, by its kind — every kind of the stage programs'
#: documents (`documents.SHAPES`), each by its one model (`runs.model`): what a stage's identity
#: holds of each, its whole content.
Documents = create_model(
    "Documents", __base__=_Held,
    __doc__="Each document femkit writes for a stage, by its kind, with its whole content, in the shape the stage "
            "programs' documents declare (`femkit/engines/stages/documents.py`)",
    **{kind: (runs.model(kind) | None, Field(default=None, description=f"its {quoted(kind)} document"))
       for kind in documents.SHAPES})


class Extras(_Held):
    """For a solve, what its engine's writer is handed that can change (workflow.md § 4): none for
    any other kind. What the study states under the engine's name and the match it was written with
    join with them (plan § 4, T, M8)."""

    case: str | None = Field(default=None, description="the case's ID, its content every value final, until "
                                                       "checklist item 14b",
                             json_schema_extra=_said("the case's values"))
    handed: str | None = Field(default=None, description="the SHA-256 of the canonical JSON of what its engine's "
                                                         "writer is handed, each value in the unit it is handed in",
                               json_schema_extra=_said("the values femkit hands the engine"))


class Prepared(Model):
    """For a solve, what it was prepared for (models.md § 9.4) — none of what it is made from again."""

    study: str = Field(description="its study")
    input: dict[str, str] = Field(description="each file of its input as femkit rendered it, with its SHA-256")
    command: list[str] = Field(description="the command its form returns")
    writes: list[str] = Field(description="the artifact types its form says it writes")
    scaling: float = Field(description="the coordinates' scaling, the frame's unit to the engine's length unit")


class Made(Model):
    """What a stage is made from (workflow.md § 4), by the one rule for every kind: a field a kind
    has nothing for is empty, never a field of one kind's alone."""

    kind: str = Field(description="its stage kind",
                      json_schema_extra={"doc": "workflow.md § 2.1", **_said("its kind")})
    takes_from: dict[str, Took] = Field(description="each input it reads from a stage before it, by the role its "
                                                    "program calls it: the stage that writes it",
                                        json_schema_extra=_said("the {} stage it reads"))
    documents: Documents = Field(description="each document femkit writes for it, by its kind, with its whole "
                                             "content", json_schema_extra=_said("the {} femkit writes for it"))
    filler: Filler | None = Field(description="what fills it, where a filler does: its type, its name and the "
                                              "SHA-256 of the parts of its declaration it is made from",
                                  json_schema_extra=_said("what fills it ({})"))
    brings: dict[str, str] = Field(description="each file of the part it brings, by its name, with its SHA-256",
                                   json_schema_extra=_said("your file {}"))
    extras: Extras = Field(description="for a solve, what its engine's writer is handed that can change")
    engine: str | None = Field(description="the engine, for a kind keyed by it", json_schema_extra=_said("the engine"))
    environment: str = Field(description="the environment it runs in, by its name",
                             json_schema_extra=_said("the environment it runs in ({})"))
    target: str | record.Unknown = Field(description="the machine it is made for, by its record's identity of the "
                                                      "host — never the record's name",
                                          json_schema_extra={"doc": "workflow.md § 4",
                                                             **_said("the machine it is made for")})


class MadeFrom(Model):
    """`stage.json`: what a stage is made from, `made_from`, whose canonical SHA-256 with the record's
    shape is its ID; and, for a solve, what it was prepared for, `prepared` (workflow.md § 4;
    models.md § 9.4)."""

    schema_: Literal[SHAPE] = Field(alias="schema", description="the shape of this file, raised when it changes — "
                                    "part of the stage's ID, so raising it makes every stage anew",
                                    json_schema_extra={"doc": "models.md § 2"})
    made_from: Made = Field(description="what it is made from, whose canonical SHA-256 with the shape is its ID")
    prepared: Prepared | None = Field(default=None, description="for a solve, what it was prepared for: the study, "
                                      "the files of its input with their SHA-256, the command and what its form says "
                                      "it writes, the coordinates' scaling",
                                      json_schema_extra={"doc": "models.md § 9.4"})

    @property
    def kind(self) -> str:
        return self.made_from.kind

    @property
    def takes_from(self) -> dict[str, Took]:
        return self.made_from.takes_from


def filler(type_: str, name: str, declaration: Any, parts: list[str]) -> Filler:
    """What fills a stage, as its identity holds it (workflow.md § 4): its filler type, its name, and
    the SHA-256, as canonical JSON, of the ``parts`` of its ``declaration`` its filler type names
    (`stage_parts`) — none where it names none, the filler held by its name alone."""
    if not parts:
        return Filler(type=type_, name=name)
    held = declaration.model_dump(mode="json", by_alias=True)
    return Filler(type=type_, name=name, sha256=persist.canonical_sha256({p: held[p] for p in parts}))


def made(kind: str, t: prepare.Target, environment: str, takes_from: dict[str, Took] | None = None, *,
         documents: dict[str, Any] | None = None, filler: Filler | None = None,
         brings: dict[str, bytes] | None = None, case: str | None = None, handed: Any = None,
         engine: str | None = None) -> Made:
    """What a stage of ``kind`` is made from, by the one rule (workflow.md § 4): each file it brings
    by its SHA-256; for a solve, its ``case`` and what its engine's writer is ``handed``, by the
    SHA-256 of its canonical JSON; the target's machine by its record's identity of the host, and the
    ``environment`` it runs in, by its name."""
    extras = Extras(case=case, handed=persist.canonical_sha256(asdict(handed)) if handed is not None else None)
    return Made(kind=kind, takes_from=takes_from or {}, documents=documents or {}, filler=filler,
                brings={name: persist.digest(data) for name, data in sorted((brings or {}).items())},
                extras=extras, engine=engine, environment=environment, target=t.record.identity)


def _held(made: Made) -> dict[str, Any]:
    return made.model_dump(mode="json", by_alias=True)


def identity(made: Made) -> str:
    """A stage's ID: the SHA-256 of the canonical JSON of what it is made from and the shape of the
    record that holds it (core.md § 4; workflow.md § 4)."""
    return persist.canonical_sha256({"schema": SHAPE, "made_from": _held(made)})


def _words(model: type[Model], field: str) -> str:
    return (model.model_fields[field].json_schema_extra or {})[SAID]


def differs(old: Made, new: Made, files: Mapping[str, str]) -> list[str]:
    """Each entry of what a stage is made from that differs between ``old`` and the ``new`` stage
    that replaces it, in the person's words, each its field's own (`SAID`; workflow.md §§ 4, 10):
    `your file geometry.py`, `the recipe.json femkit writes for it` — a document by its file in the
    stage's folder, ``files`` — `the mesh stage it reads`."""
    was, now = _held(old), _held(new)
    named_ = {"takes_from": lambda role, m: m.takes_from[role].kind, "documents": lambda kind, m: files.get(kind, kind),
              "brings": lambda name, m: name}
    out: list[str] = []
    for key in Made.model_fields:
        a, b = was.get(key), now.get(key)
        if a == b:
            continue
        if key == "extras":
            out += [_words(Extras, k) for k in Extras.model_fields if (a or {}).get(k) != (b or {}).get(k)]
        elif key in named_:
            a, b = a or {}, b or {}
            out += [_words(Made, key).format(named_[key](name, new if name in b else old))
                    for name in sorted({*a, *b}) if a.get(name) != b.get(name)]
        else:
            held = getattr(new, key)
            out.append(_words(Made, key).format(held.name if isinstance(held, Filler) else held))
    return list(dict.fromkeys(out))


def named(ctx: Context) -> str:
    """The name of the file a stage's folder keeps what it is made from in, `stage.json`, as the
    workflow declares it (`stages.toml`'s `stage_record`; workflow.md § 4)."""
    return catalogue.stages(ctx).stage_record


def kept(ctx: Context, made: Made, prepared: dict[str, Any] | None = None) -> dict[str, bytes]:
    """`stage.json`, as its folder keeps it — a maker's file to the jobs domain's one writer (jobs.md
    § 1.1): what the stage is made from, and, for a solve, what it was prepared for."""
    held = MadeFrom(schema=SHAPE, made_from=made, prepared=prepared)
    return {named(ctx): persist.json_text(held.model_dump(mode="json", by_alias=True)).encode("utf-8")}


def file(ctx: Context, folder) -> Path:
    """Where the stage in ``folder`` keeps what it is made from, `stage.json`, as the jobs domain finds
    a maker's file (jobs.md § 1.1)."""
    return folders.maker_file(folder, named(ctx))


def read(ctx: Context, folder) -> persist.Read:
    """What the stage in ``folder`` is made from, as its `stage.json` says — whichever machine made it
    (workflow.md § 4): there or not, and, where it does not read in the shape femkit writes, why — a
    file stating another shape does not load (models.md § 2)."""
    return folders.read_made(folder, named(ctx), MadeFrom)


def programs_in(templates: list[list[str] | None], registry: Mapping[str, Any]) -> list[str]:
    """The femkit programs ``templates`` run, by their paths: each argument of each the one registry
    of programs holds (workflow.md § 2.1) — wherever it stands in its argument list."""
    return sorted({a for template in templates if template for a in template if a in registry})


# ------------------------------------------------------------------ a stage inside its job

def resources(job: Resources) -> Resources:
    """A stage inside a meshing or an observe job (workflow.md § 5): the job's queue, wall and
    memory, one rank, the job's cores — its ranks × threads — as its threads, and no GPU."""
    return Resources(ranks=1, threads=job.cores, gpus=0, **job.shared())


def within(kind: StageKind, job: Resources) -> Resources:
    """What a stage of ``kind`` inside a job holding ``job`` states: a kind of one process, as a
    stage inside a meshing or an observe job; a solve, the job's own counts (workflow.md § 5) — what
    its request states, and the GPUs its identity's environment resolves by (§ 4)."""
    return resources(job) if kind.one_process else job


# ------------------------------------------------------------------ its documents

@dataclass(frozen=True)
class Handing:
    """What building a stage's documents reads beside the stage (workflow.md § 5): the unit table;
    the artifact types; the programs; the artifact type of the run-status record (`stages.toml`'s
    `status`); the name of a run's record of what it shared; the study's formulation; the engine's
    parser, by its path; and the project as opened — the part a stage brings, its files and its
    text."""

    units: Units
    artifacts: Mapping[str, Any]
    programs: Mapping[str, Any]
    status: str
    shared: str
    formulation: Any
    parser: str
    opened: door.Opened


def _number(held: cases.Exact | None) -> float | None:
    return float(cases.quantity(held).value) if held is not None else None


def _length(held: cases.Exact, unit: str, units: Units) -> float:
    return float(units.convert(cases.quantity(held), unit))


def _frame(s: Any) -> tuple[int, str, dict[str, int]]:
    component = s.case.component
    return (int(Fraction(component.frame.dimension)), component.frame.unit,
            {g: int(Fraction(d)) for g, d in component.groups.items()})


def _provenance(s: Any) -> dict[str, str]:
    """What a file a stage's run writes says it applies to (models.md § 3): the study, the case,
    the engine and the environment it ran in."""
    return {"study": s.study.address.name, "case": s.case_id, "engine": s.engine, "environment": s.environment}


def _inputs(s: Any, h: Handing) -> dict:
    dimension, unit, _ = _frame(s)
    values = {}
    for name, held in s.case.component.inputs.items():
        q = cases.quantity(held)
        values[name] = _length(held, unit, h.units) if q.dimension == LENGTH else float(q.value)
    return documents.make("inputs", definitions=values)


def _contract(s: Any, h: Handing) -> dict:
    dimension, _, groups = _frame(s)
    mesh = s.part.data.outputs.mesh if s.part is not None else None
    return documents.make("contract", dimension=dimension, groups=groups,
                          mesh=mesh.order if mesh is not None else None)


def _recipe(s: Any, h: Handing) -> dict:
    dimension, unit, groups = _frame(s)
    recipe = s.case.mesh
    return documents.make("recipe", dimension=dimension, groups=groups, size=_length(recipe.size, unit, h.units),
                          order=int(Fraction(recipe.order)), growth=_number(recipe.growth),
                          sizes={g: _length(v, unit, h.units) for g, v in recipe.sizes.items()})


def _handed(s: Any, h: Handing) -> dict:
    """The groups a conversion hands its engine (geometry.md § 8): each promised group of a dimension
    its converter hands."""
    dimension, _, groups = _frame(s)
    return documents.make(HANDED, dimension=dimension, groups=geometry_steps.handed(s.declaration, dimension, groups))


def mesh_keeps(maker: Any) -> dict[str, int] | None:
    """The groups the engine's mesh keeps, by the stage ``maker`` that made it: those its conversion
    hands the engine, by their dimensions — its `handed` document's — or None, every group kept, where
    a stage that converts nothing made the mesh (models.md § 9.1)."""
    held = maker.documents.get(HANDED)
    return None if held is None else held["groups"]


def _ranks(s: Any, h: Handing) -> dict:
    """The solve's rank count, where the converter cuts the engine's mesh for it — the graph's one
    check of that, which hands it in ``s.extra`` — 1 where it does not (geometry.md § 8; workflow.md
    § 4)."""
    return documents.make("ranks", ranks=s.extra.get("ranks", 1))


def _names(s: Any, h: Handing) -> dict:
    """Each group name the solve's input uses (models.md § 9.1), from what its write is handed."""
    return documents.make("names", names=sorted(g.name for g in s.handed.groups))


def _read(s: Any, h: Handing) -> dict:
    """The read's (workflow.md § 2.4): the formulation's field and its unit, the standard form the
    stage gives, the role it is handed the run-status record under, and its file's provenance."""
    form = next(h.artifacts[ty].form for ty in s.gives.values() if h.artifacts[ty].form is not None)
    return documents.make("read", field=h.formulation.unknown.name, unit=h.formulation.unknown.unit,
                          dimension=_frame(s)[0], form=form.model_dump(mode="json"),
                          status=next(r for r, i in s.takes.items() if i.type == h.status),
                          attributes={**_provenance(s), "parser": h.parser})


def _observe(s: Any, h: Handing) -> dict:
    """An observe stage's (models.md § 10.1): each observable of the part it brings with its
    function, type and units, its `long_name` the comment above its table, else its name; the
    values at the case's point of the definitions they take — the case's own; the study, the
    engine, the solve's folder, the file of the run's record of what it shared, the part's script
    as the layout fixes it, its program's time limit and the file's provenance — the script's
    SHA-256 its program adds, from the script it ran, which the stage holds once, in `brings`."""
    part, units = s.part, h.units
    table = h.opened.layout.objects[OBSERVABLE].keys
    observables, taken = {}, set()
    for name, o in part.data.observables.items():
        observables[name] = {"function": o.function, "type": o.type, "units": units.si(units.unit(o.unit).dimension),
                             "declared_unit": o.unit,
                             "long_name": door.comment(h.opened, part, (*table, name)) or name,
                             "dims": {d: units.si(units.unit(u).dimension) for d, u in o.dims.items()},
                             "line": None}
        taken |= set(o.takes.definitions)
    defs = {name: float(s.values[name].value) if name in s.values else None for name in sorted(taken)}
    solve = next(i.source for i in s.takes.values() if i.source.declared.sourced("outputs") == "form")
    script = h.opened.layout.script(part.address.kind)
    (program,) = programs_in([s.declared.program], h.programs)
    return documents.make("observe", observables=observables, defs=defs, study=s.study.address.name,
                          engine=s.engine, solve=f"{solve.kind}/{solve.id}", shared=h.shared, script=script,
                          timeout=h.programs[program].timeout,
                          attributes={"schema": OBSERVED, **_provenance(s), "part": str(part.address)})


#: The document a conversion is handed: the groups it hands its engine (geometry.md § 8).
HANDED = "handed"

#: Each document a stage may be handed and its identity holds, by its kind (`documents.SHAPES`):
#: what builds it. The solve's `parameters` comes from the form its write returns, built by prep.
BUILDERS: dict[str, Callable[[Any, Handing], dict]] = {
    "inputs": _inputs, "contract": _contract, "recipe": _recipe, HANDED: _handed,
    "ranks": _ranks, "names": _names, "read": _read, "observe": _observe}


def built(s: Any, h: Handing) -> dict[str, Any]:
    """The documents the stage ``s`` — as the graph derives it — is handed, each by its kind, built
    from its listed context alone (workflow.md § 5); those its form gives aside, which prep builds."""
    return {d: BUILDERS[d](s, h) for d in s.declared.documents if d in BUILDERS}
