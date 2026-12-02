"""A stage's identity (workflow.md § 4): what it is made from — `stage.json`, its model `MadeFrom`,
written and read here alone (`kept`, `read`), by the name the workflow's own declaration gives it,
`stages.toml`'s `made_from` (`named`): to the jobs domain, which knows nothing of stages, it is a
maker's file of a calculation folder (jobs.md § 1.1), which that domain alone finds in a folder
(`folders.maker_file`, `file`) — and its ID, the SHA-256 of `made_from` as canonical JSON
(core.md § 4), the record's shape number no part of it.

**One rule for every kind**: a stage is made from its kind; each stage it takes an input from, by
the role of that input; its documents, each with its whole content; its filler — its type, its name
and its declaration's SHA-256 — and, for a kind the engine's plan composes, the plan's SHA-256; the
files it brings, each by its SHA-256; for a kind an engine fills, the engine's extras — what its
parser's write is handed that can change, and its writer digest; for a kind keyed by the engine, the
engine; the SHA-256 of each program its folder runs; the target's machine by its record's identity
of the host — never the record's name — and the install fingerprint of the stage's environment as
the target's record lists it. No field is one kind's alone.

Forming an ID needs the fingerprint: a record that does not list the stage's environment, or lists
its fingerprint unknown, is refused, `Unstated` · `no-fingerprint` (`NO_FINGERPRINT`), naming the
environment; its next steps, on that machine, where the record lists it not installed, what the
environment's own table gives an absent one — its install (envs.md § 3.3) — then what writes the
record — for this machine's, from the one source (`prepare.record_steps`) (workflow.md §§ 4, 7).
Which record: the one the jobs domain's one choice of a target gives (`prepare.choose`, jobs.md
§ 3, step 2), as `job prepare` chooses it.

**Its documents** are built here, each by its kind (`BUILDERS`, the stage programs' documents'
kinds, `documents.SHAPES`), from the stage as the graph derives it and the context its kind lists
alone (workflow.md § 5) — the very documents folder writing writes into its folder. And what a
stage of a kind states inside a job (`within`) is here too, since the environment its identity
holds resolves by the GPUs it asks (workflow.md §§ 4, 5).
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable, Literal, Mapping

from pydantic import Field, create_model, model_serializer

from femkit.core import persist
from femkit.core.errors import Unstated
from femkit.core.operations import Context
from femkit.core.schema import LENGTH, Model
from femkit.core.units import Units
from femkit.definitions import catalogue
from femkit.definitions.stages import StageKind
from femkit.engines.stages import documents
from femkit.envs import state as env_state
from femkit.geometry import steps as geometry_steps
from femkit.jobs import folders, prepare, record, runs
from femkit.jobs.request import Resources
from femkit.models import cases
from femkit.models.observables import OBSERVABLE, OBSERVED
from femkit.projects import door

#: The shape `stage.json` is written in (models.md § 2): a file of another reads `unreadable`, never as
#: a stage (workflow.md § 4) — no part of a stage's ID.
SHAPE = 5
#: The code of the refusal of an identity its target's record gives no fingerprint for (workflow.md
#: §§ 4, 7), exported where it is raised: a refusal `study prep`'s machine step waits on.
NO_FINGERPRINT = "no-fingerprint"


class Took(Model):
    """A stage another takes an input from: its kind and its ID, what its address is formed by."""

    kind: str = Field(description="its stage kind")
    id: str = Field(description="its ID")


class Filler(Model):
    """What fills a stage: its filler type, its declaration's name and the SHA-256 of what declares
    it (workflow.md § 2.1)."""

    type: str = Field(description="its filler type")
    name: str = Field(description="its declaration, by its name")
    sha256: str = Field(description="the SHA-256 of what declares it: its declaration's file, a translator's script "
                                    "beside it")


class _Held(Model):
    """A table of what one stage has, each field where it has it: written with the fields it has
    alone, so a field it lacks is no key of its file — the same bytes, the same ID."""

    @model_serializer(mode="wrap")
    def _present(self, handler):
        return {k: v for k, v in handler(self).items() if v is not None}


#: Each document femkit may write for a stage, by its kind — every kind of the stage programs'
#: documents (`documents.SHAPES`), each by its one model (`runs.model`): what a stage's identity
#: holds of each, its whole content.
Documents = create_model(
    "Documents", __base__=_Held,
    __doc__="Each document femkit writes for a stage, by its kind, with its whole content, in the shape the stage "
            "programs' documents declare (`femkit/engines/stages/documents.py`)",
    **{kind: (runs.model(kind) | None, Field(default=None, description=f"its `{kind}` document"))
       for kind in documents.SHAPES})


class Extras(_Held):
    """For a kind an engine fills, what its parser's write is handed that can change, and its
    writer digest (workflow.md § 4): none for any other kind. What the study states under the
    engine's name and the match it was written with join with them (plan § 4, T, M8)."""

    case: str | None = Field(default=None, description="the case's ID, its content every value final")
    handed: str | None = Field(default=None, description="the SHA-256 of the canonical JSON of what its parser's "
                                                         "write is handed")
    units: dict[str, str] | None = Field(default=None, description="the units the engine's definition declares, by "
                                                                   "base dimension: every value it is handed is "
                                                                   "converted into them")
    writer: str | None = Field(default=None, description="its writer digest: the SHA-256 of the engine's parser, the "
                                                         "form's schema and femkit's renderer")


class Prepared(Model):
    """For a solve, what it was prepared for (models.md § 9.4) — none of what it is made from again:
    the units every value was converted into are its extras' (`Extras.units`)."""

    study: str = Field(description="its study")
    input: dict[str, str] = Field(description="each file of its input as femkit rendered it, with its SHA-256")
    command: list[str] = Field(description="the command its form returns")
    writes: list[str] = Field(description="the artifact types its form says it writes")
    scaling: float = Field(description="the coordinates' scaling, the frame's unit to the engine's length unit")


class Made(Model):
    """What a stage is made from (workflow.md § 4), by the one rule for every kind: a field a kind
    has nothing for is empty, never a field of one kind's alone."""

    kind: str = Field(description="its stage kind", json_schema_extra={"doc": "workflow.md § 2.1"})
    takes_from: dict[str, Took] = Field(description="each input it reads from a stage before it, by the role its "
                                                    "program calls it: the stage that writes it")
    documents: Documents = Field(description="each document femkit writes for it, by its kind, with its whole "
                                             "content")
    filler: Filler | None = Field(description="what fills it, where a filler does")
    plan: str | None = Field(description="the SHA-256 of the engine's plan, for a kind that plan composes")
    brings: dict[str, str] = Field(description="each file of the part it brings, by its name, with its SHA-256")
    extras: Extras = Field(description="for a kind an engine fills, what its parser's write is handed that can "
                                       "change, and its writer digest")
    engine: str | None = Field(description="the engine, for a kind keyed by it")
    environment: str = Field(description="the environment it runs in")
    programs: dict[str, str] = Field(description="the SHA-256 of each program its folder runs, by its name there")
    target: str | record.Unknown = Field(description="the machine it is made for, by its record's identity of the "
                                                      "host — never the record's name",
                                          json_schema_extra={"doc": "workflow.md § 4"})
    fingerprint: str = Field(description="the install fingerprint of the environment it runs in, as that record "
                                         "lists it")


class MadeFrom(Model):
    """`stage.json`: what a stage is made from, `made_from`, whose canonical SHA-256 is its ID, and,
    for a solve, what it was prepared for, `prepared` (workflow.md § 4; models.md § 9.4)."""

    schema_: Literal[SHAPE] = Field(alias="schema", description="the shape of this file, raised when it changes — "
                                    "no part of the stage's ID", json_schema_extra={"doc": "models.md § 2"})
    made_from: Made = Field(description="what it is made from, whose canonical SHA-256 is its ID")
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


def fingerprint(ctx: Context, t: prepare.Target, environment: str) -> str:
    """The install fingerprint of ``environment`` as the target's record lists it, read through the
    record's one reader of its environments (`record.listed`); refused, `no-fingerprint`, where it
    lists none (workflow.md §§ 4, 7): its next steps, on that machine, `env install` of it where
    the record lists it not installed — not among the environments it lists, or in the state of
    one not installed — then what writes the record again; that alone where the record could not
    list its environments."""
    held = record.listed(ctx, t.record, environment)
    if held.snapshot is not None and held.snapshot.install_fingerprint is not None:
        return held.snapshot.install_fingerprint
    absent = env_state.machine(ctx).states.absent
    install = env_state.steps(ctx, environment, absent, t.machine) \
        if held.known and (held.snapshot is None or held.state is absent) else ()
    why = (f"could not list its environments ({held.why})" if not held.known
           else "does not list it" if held.snapshot is None
           else f"lists it {held.snapshot.state}, with no install fingerprint")
    written = prepare.record_steps(ctx, t.name) if t.here else (prepare.probe(ctx, t.name),)
    raise Unstated(f"the machine record {t.name} {why}, and the stages that run in {environment} need its install "
                   "fingerprint",
                   (*install, *written), code=NO_FINGERPRINT, subject=environment)


def programs(ctx: Context, named: list[str]) -> dict[str, str]:
    """The SHA-256 of each program a stage's folder runs, by its name there: each of femkit's
    programs ``named``, and the modules they run with, as the jobs domain finds and declares them
    (jobs.md § 1.1) — never the monitor that watches the run (workflow.md § 4)."""
    watching = prepare.watching(ctx)
    return {name: persist.sha256(source) for name, source in prepare.sources(ctx, named).items()
            if name not in watching}


def made(ctx: Context, kind: str, run: list[str], t: prepare.Target, environment: str,
         takes_from: dict[str, Took] | None = None, *, documents: dict[str, Any] | None = None,
         filler: Filler | None = None, plan: str | None = None, brings: dict[str, bytes] | None = None,
         extras: dict[str, Any] | None = None, engine: str | None = None) -> Made:
    """What a stage of ``kind`` is made from, by the one rule (workflow.md § 4): ``run`` naming
    femkit's programs its folder runs, by their paths; the target's machine; the install
    fingerprint of its ``environment``, as the target's record lists it."""
    return Made(kind=kind, takes_from=takes_from or {}, documents=documents or {}, filler=filler, plan=plan,
                brings={name: persist.digest(data) for name, data in sorted((brings or {}).items())},
                extras=extras or {}, engine=engine, environment=environment, programs=programs(ctx, run),
                target=t.record.identity, fingerprint=fingerprint(ctx, t, environment))


def _held(made: Made) -> dict[str, Any]:
    return made.model_dump(mode="json", by_alias=True)


def identity(made: Made) -> str:
    """A stage's ID: the SHA-256 of the canonical JSON of what it is made from (core.md § 4) — the
    record's shape no part of it."""
    return persist.canonical_sha256(_held(made))


def named(ctx: Context) -> str:
    """The name of the file a stage's folder keeps what it is made from in, `stage.json`, as the
    workflow declares it (`stages.toml`; workflow.md § 4)."""
    return catalogue.stages(ctx).made_from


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
    the vocabulary of places; the artifact types; the programs; the artifact type of the run-status
    record (`stages.toml`'s `status`); the name of a run's record of what it shared; the study's
    formulation; the engine's parser, by its path; and the project as opened — the part a stage
    brings, its files and its text."""

    units: Units
    places: Mapping[str, Any]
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
    symmetry = s.case.component.frame.symmetry
    mesh = s.part.data.outputs.mesh if s.part is not None else None
    return documents.make("contract", dimension=dimension, axis=symmetry.axis if symmetry is not None else None,
                          groups=groups, mesh=mesh.order if mesh is not None else None)


def _places(s: Any, h: Handing) -> dict:
    return documents.make("places", places={
        name: {"dimension": {str(k): v for k, v in p.dimension.items()}, "bodies": p.bodies, "side": p.side}
        for name, p in h.places.items()})


def _recipe(s: Any, h: Handing) -> dict:
    dimension, unit, groups = _frame(s)
    recipe = s.case.mesh
    return documents.make("recipe", dimension=dimension, groups=groups, size=_length(recipe.size, unit, h.units),
                          order=int(Fraction(recipe.order)), tolerance=_number(recipe.tolerance),
                          growth=_number(recipe.growth), quality=_number(recipe.quality),
                          sizes={g: _length(v, unit, h.units) for g, v in recipe.sizes.items()})


def _handed(s: Any, h: Handing) -> dict:
    """The groups a conversion hands its engine (geometry.md § 8): each promised group every place of
    which, as far as its dimension tells, is one its converter hands."""
    dimension, _, groups = _frame(s)
    return documents.make("handed", dimension=dimension,
                          groups=geometry_steps.handed(s.declaration, h.places, dimension, groups))


def _ranks(s: Any, h: Handing) -> dict:
    """The solve's rank count, where the converter cuts the engine's mesh for it; 1 where it does not
    (geometry.md § 8; workflow.md § 4)."""
    return documents.make("ranks", ranks=s.extra.get("ranks", 1) if getattr(s.declaration, "partitions", False) else 1)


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
    as the layout fixes it, its program's time limit and the file's provenance."""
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
    held = h.opened.held_by(part.address)
    (program,) = programs_in([s.declared.program], h.programs)
    return documents.make("observe", observables=observables, defs=defs, study=s.study.address.name,
                          engine=s.engine, solve=f"{solve.kind}/{solve.id}", shared=h.shared, script=script,
                          timeout=h.programs[program].timeout,
                          attributes={"schema": OBSERVED, **_provenance(s), "part": str(part.address),
                                      "script_sha256": persist.digest(held[script].data if script in held else b"")})


#: Each document a stage may be handed and its identity holds, by its kind (`documents.SHAPES`):
#: what builds it. The solve's `parameters` comes from the form its write returns, built by prep.
BUILDERS: dict[str, Callable[[Any, Handing], dict]] = {
    "inputs": _inputs, "contract": _contract, "places": _places, "recipe": _recipe, "handed": _handed,
    "ranks": _ranks, "names": _names, "read": _read, "observe": _observe}


def built(s: Any, h: Handing) -> dict[str, Any]:
    """The documents the stage ``s`` — as the graph derives it — is handed, each by its kind, built
    from its listed context alone (workflow.md § 5); those its form gives aside, which prep builds."""
    return {d: BUILDERS[d](s, h) for d in s.declared.documents if d in BUILDERS}
