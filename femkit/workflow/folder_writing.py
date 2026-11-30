"""Folder writing (workflow.md §§ 5, 7): a stage becomes a calculation folder by its kind's slots,
each filled from its source, and the context its kind lists — nothing else reaches it — its request
and its files, which `study prep` writes through the jobs domain's one writer of a calculation folder
(`jobs.folders.write`, jobs.md § 1.1) at the path the door forms (`door.stage_folder`, projects.md
§ 6); and a study's stages become its jobs — each kind's stages a batch of the job its kind rides,
the batches of a job holding several kinds a sequence, each launch folder named by its batch or its
job's sequence, the engine where its kind is keyed by one, the study and the first number none of
the job's folders takes (`job`).

Its request: the command and `before` and the check rendered from the kind's filled slots with the
core's one grammar (`render_arguments`, core.md § 2.1), `{python}` left the run's own (jobs.md § 2),
each femkit program by its file's name in the folder; the programs they name that are femkit's, by
their paths; `one_process` as the kind says; the documents it is handed, the files of the part it
brings and, for a solve, every file of its input as femkit rendered it, as its inputs; the outputs
it gives, a check handed each it does not name after its arguments; a share for each input,
read where the stage before it made it, `placed` and `through` as its kind declares — a program
that takes its shares by role handed each as `ROLE={share:FILE}`; and the resources of the job it
lies in, as the study states them (§ 5): a stage inside a meshing or an observe job that job's
queue, wall and memory, one rank, its cores as threads, no GPU; a solve, the solve job's own
counts. Beside the request, the documents and `stage.json`, what it is made from (§ 4) and, for a
solve, what it was prepared for (models.md § 9.4).

Each document a stage is handed is built from the listed context alone, by its kind
(`femkit/engines/stages/documents.py`, `BUILDERS`) — the very documents a stage's identity holds.
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable, Mapping

from femkit.core import persist
from femkit.core.operations import Context
from femkit.core.schema import LENGTH, render_arguments
from femkit.core.units import Units
from femkit.definitions import catalogue
from femkit.definitions.stages import StageKind, file_of, ran
from femkit.engines import form as forms
from femkit.engines.stages import documents
from femkit.geometry import steps as geometry_steps
from femkit.jobs import folders, layout, runs
from femkit.jobs.request import PYTHON, SHARE, JobRequest, Resources
from femkit.models import cases
from femkit.models import inputs as solving
from femkit.projects import door, names
from femkit.projects.door import Opened
from femkit.workflow import identity

if False:   # the graph's stage, read by its fields alone
    from femkit.workflow.graph import Made


@dataclass(frozen=True)
class Handing:
    """What building a stage's documents reads beside the stage: the unit table, the vocabulary of
    places, the artifact types and the programs."""

    units: Units
    places: Mapping[str, Any]


def resources(job: Resources) -> Resources:
    """A stage inside a meshing or an observe job (workflow.md § 5): the job's queue, wall and
    memory, one rank, the job's cores — its ranks × threads — as its threads, and no GPU."""
    return Resources(ranks=1, threads=job.cores, gpus=0, **job.shared())


def within(kind: StageKind, job: Resources) -> Resources:
    """What a stage of ``kind`` inside a job holding ``job`` states: a kind of one process, as a
    stage inside a meshing or an observe job; a solve, the job's own counts (workflow.md § 5)."""
    return resources(job) if kind.one_process else job


def restated(ctx: Context, s: "Made", job: Resources) -> JobRequest | None:
    """The request of the stage ``s``, whose folder is there, stated again with what a stage inside
    a job holding ``job`` holds, where its folder's request states other resources (workflow.md § 5);
    None where it states those already."""
    held = within(s.declared, job)
    return folders.restated(ctx, s.folder, held) if runs.request_of(ctx, s.folder).resources != held else None


def _number(held: cases.Exact | None) -> float | None:
    return float(cases.quantity(held).value) if held is not None else None


def _length(held: cases.Exact, unit: str, units: Units) -> float:
    return float(units.convert(cases.quantity(held), unit))


def _frame(s: "Made") -> tuple[int, str, dict[str, int]]:
    component = s.case.component
    return (int(Fraction(component.frame.dimension)), component.frame.unit,
            {g: int(Fraction(d)) for g, d in component.groups.items()})


def _inputs(s: "Made", h: Handing) -> dict:
    dimension, unit, _ = _frame(s)
    values = {}
    for name, held in s.case.component.inputs.items():
        q = cases.quantity(held)
        values[name] = _length(held, unit, h.units) if q.dimension == LENGTH else float(q.value)
    return documents.make("inputs", definitions=values)


def _contract(s: "Made", h: Handing) -> dict:
    dimension, _, groups = _frame(s)
    symmetry = s.case.component.frame.symmetry
    mesh = s.part.data.outputs.mesh if s.part is not None else None
    return documents.make("contract", dimension=dimension, axis=symmetry.axis if symmetry is not None else None,
                          groups=groups, mesh=mesh.order if mesh is not None else None)


def _places(s: "Made", h: Handing) -> dict:
    return documents.make("places", places={
        name: {"dimension": {str(k): v for k, v in p.dimension.items()}, "bodies": p.bodies, "side": p.side}
        for name, p in h.places.items()})


def _recipe(s: "Made", h: Handing) -> dict:
    dimension, unit, groups = _frame(s)
    recipe = s.case.mesh
    return documents.make("recipe", dimension=dimension, groups=groups, size=_length(recipe.size, unit, h.units),
                          order=int(Fraction(recipe.order)), tolerance=_number(recipe.tolerance),
                          growth=_number(recipe.growth), quality=_number(recipe.quality),
                          sizes={g: _length(v, unit, h.units) for g, v in recipe.sizes.items()})


def _handed(s: "Made", h: Handing) -> dict:
    """The groups a conversion hands its engine (geometry.md § 8): each promised group every place of
    which, as far as its dimension tells, is one its converter hands."""
    dimension, _, groups = _frame(s)
    return documents.make("handed", dimension=dimension,
                          groups=geometry_steps.handed(s.declaration, h.places, dimension, groups))


def _ranks(s: "Made", h: Handing) -> dict:
    """The solve's rank count, where the converter cuts the engine's mesh for it; 1 where it does not
    (geometry.md § 8; workflow.md § 4)."""
    return documents.make("ranks", ranks=s.extra.get("ranks", 1) if getattr(s.declaration, "partitions", False) else 1)


def _names(s: "Made", h: Handing) -> dict:
    """Each group name the solve's input uses (models.md § 9.1), from what its write is handed."""
    return documents.make("names", names=sorted(g.name for g in s.handed.groups))


def _read(s: "Made", h: Handing) -> dict:
    return documents.make("read", field=s.extra["field"], unit=s.extra["unit"], dimension=_frame(s)[0],
                          form=s.extra["form"], status=s.extra["status"], attributes=s.extra["attributes"])


def _observe(s: "Made", h: Handing) -> dict:
    return documents.make("observe", **s.extra["observe"])


#: Each document a stage may be handed and its identity holds, by its kind (`documents.SHAPES`):
#: what builds it. The solve's `parameters` comes from the form its write returns, built by prep.
BUILDERS: dict[str, Callable[["Made", Handing], dict]] = {
    "inputs": _inputs, "contract": _contract, "places": _places, "recipe": _recipe, "handed": _handed,
    "ranks": _ranks, "names": _names, "read": _read, "observe": _observe}


@dataclass(frozen=True)
class Input:
    """A solve's input, as prep rendered it from its engine's parser's form (models.md § 9.1)."""

    form: forms.Form
    rendered: dict[str, solving.Rendered]


def folder_of(ctx: Context, s: "Made", job: Resources, given: Input | None = None) -> tuple[JobRequest, dict[str, bytes]]:
    """The calculation folder of the stage ``s`` inside a job holding ``job`` (workflow.md § 5): its
    request, and every file beside it, by its name there."""
    kind, artifacts = s.declared, catalogue.artifacts(ctx)
    registry, files_ = catalogue.programs(ctx), layout.read_once(ctx)
    recorded = files_.documents()           # each record a stage's run holds, by the document it holds
    docs = dict(kind.documents)
    built = {d: persist.json_text(s.documents[d]).encode("utf-8") for d in docs if d in s.documents}
    if given is not None and "parameters" in docs:
        built["parameters"] = persist.json_text(documents.make("parameters", rows=forms.rows(given.form))).encode()
    values: dict[str, str | None] = {PYTHON: "{" + PYTHON + "}", **docs, **recorded, "log": files_.name("log")}
    values |= {role: artifacts[ty].file for role, ty in s.gives.items()}
    values |= {role: None for role, asked in s.asked.items() if not asked}
    share_of = {role: "{" + f"{SHARE}:{artifacts[i.type].file}" + "}" for role, i in s.takes.items()}
    values |= share_of

    def rendered(template: list[str] | None) -> list[str] | None:
        if template is None:
            return None
        out = render_arguments(template, values)
        if len(out) > 1 and out[1] in registry:
            out[1] = file_of(out[1])
        return out

    if given is not None:
        command = list(given.form.command)
    else:
        command = rendered(s.program)
        if any(i.source == "solve" for i in kind.stated_inputs().values()):
            command += [f"{role}={share_of[role]}" for role in s.takes]   # its shares by role: a read, an observe
    check = rendered(s.check)
    named_roles = {p for a in s.check for p in _names_in(a)}     # a check is handed each output it does not name
    check += [artifacts[ty].file for role, ty in s.gives.items() if role not in named_roles]
    files = {name: built[d] for d, name in docs.items() if d in built}
    files |= s.brings
    if given is not None:
        files |= {name: r.text.encode("utf-8") for name, r in given.rendered.items()}
    named = [ran(t) for t in (s.program, s.check, s.before) if t and len(t) > 1 and ran(t) in registry]
    request = JobRequest(
        name=f"{s.kind}-{cases.short(s.id)}", environment=s.environment, command=command,
        inputs=sorted(files), resources=within(s.declared, job), programs=sorted(set(named)),
        one_process=kind.one_process, outputs=[artifacts[ty].file for ty in s.gives.values()],
        before=rendered(s.before), check=check,
        shares=[{"folder": folders.from_here(s.folder, i.source.folder), "file": artifacts[i.type].file,
                 "placed": i.placed, "through": [folders.from_here(s.folder, x.folder) for x in i.through]}
                for i in s.takes.values()])
    prepared = None
    if given is not None:
        prepared = {"study": s.study.address.name if s.study is not None else None,
                    "input": {name: persist.digest(r.text) for name, r in given.rendered.items()},
                    "command": list(given.form.command), "writes": list(given.form.writes),
                    "units": s.extra.get("units", {}), "scaling": s.handed.scaling.value}
    return request, {**files, **identity.kept(ctx, s.made, prepared)}


def _names_in(argument: str) -> set[str]:
    from femkit.core.schema import parsed
    return {p.name for p in parsed(argument)}


# ------------------------------------------------------------------ a study's stages into its jobs

def launch_folder(opened: Opened, study: str, name: str, engine: str | None, number: int) -> Path:
    """A launch folder of the study, as the door forms it, named `<name>-[<engine>-]<study>-NNN` by
    the last step of the study's name (workflow.md § 7)."""
    mid = f"{engine}-" if engine else ""
    return door.launch_folder(opened, study, f"{name}-{mid}{names.last(study)}-{number:03d}")


def job(opened: Opened, study: str, stages: list["Made"], kinds: list[str], batch_of: Mapping[str, str],
        keyed: Mapping[str, bool], sequence: str, engine: str, resources: Resources
        ) -> tuple[Path, dict[Path, JobRequest]]:
    """One of the study's jobs (workflow.md §§ 5, 7): a batch of each of its kinds' stages it places,
    in `stages.toml`'s order, and, where it holds several kinds' batches, their sequence — each
    launch folder numbered by the first number none of them takes yet, its request stating the job's
    ``resources``; the folder that is the job, and each launch folder's request."""
    batches = {k: [s for s in stages if s.kind == k] for k in kinds}
    batches = {k: members for k, members in batches.items() if members}
    several = len(batches) > 1
    any_keyed = any(keyed[k] for k in batches)

    def folders_at(n: int) -> list[Path]:
        out = [launch_folder(opened, study, batch_of[k], engine if keyed[k] else None, n) for k in batches]
        return out + ([launch_folder(opened, study, sequence, engine if any_keyed else None, n)] if several else [])

    number = 1
    while any(f.exists() for f in folders_at(number)):
        number += 1
    launches: dict[Path, JobRequest] = {}
    for k, members in batches.items():
        folder = launch_folder(opened, study, batch_of[k], engine if keyed[k] else None, number)
        launches[folder] = JobRequest(name=folder.name, resources=resources,
                                      members=[folders.from_here(folder, s.folder) for s in members])
    if not several:
        (whole,) = launches
        return whole, launches
    whole = launch_folder(opened, study, sequence, engine if any_keyed else None, number)
    launches[whole] = JobRequest(name=whole.name, resources=resources,
                                 sequence=[folders.from_here(whole, f) for f in launches])
    return whole, launches
