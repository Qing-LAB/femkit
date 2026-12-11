"""Folder writing (workflow.md §§ 5, 7): a stage becomes a calculation folder by its kind's slots,
each filled from its source, and the context its kind lists — nothing else reaches it — its request
and its files, which `study prep` writes through the jobs domain's one writer of a calculation folder
(`jobs.folders.write`, jobs.md § 1.1) at the path the door forms (`door.stage_folder`, projects.md
§ 6); and a study's stages become its jobs — each kind's stages a batch of the job its kind rides,
the batches of a job holding several kinds a sequence, each launch folder named by its batch or its
job's sequence, the engine where its kind is keyed by one, the study and the first number none of
the job's folders takes (`job`).

Its request: the command — a solve's its form's — and `before` and the check rendered from the
kind's filled slots with the core's one grammar (`render_arguments`, core.md § 2.1), each
placeholder one of `stages.toml`'s closed list (`placeholders`, workflow.md § 2.1) — `{python}`
left the run's own (jobs.md § 2), each record of the run by its name in the catalogue of a run's
files — or one of the kind's documents or roles, or a program its filler gives (`{solve}`); and
each femkit program — each argument the one registry of programs holds, wherever it stands — by
its file's name in the folder; the programs they name that are femkit's, a program its filler
gives among them where one names it, by their paths; `one_process` as the kind says; the documents
it is handed, the files of the part it brings and, for a solve, every file of its input as femkit rendered it, as its inputs; the outputs it gives, a check handed
each it does not name after its arguments; a share for each input, read where the stage before it
made it, `placed` and what it `takes_from` as its kind declares — a program of a kind declared
`by_role` handed each as `ROLE={share:FILE}`; and the resources of the job it lies in, as the study
states them (§ 5, `identity.within`). Beside the request, the documents and `stage.json`, its record
(§ 4) and, for a solve, what it was prepared for (models.md § 9.4).

Each document a stage is handed is the one its record holds, built by identity's builders
(`identity.built`) from the listed context alone; a solve's `parameters`, derived from its writer
input through its engine's write, is written beside them and is no part of its record.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from femkit.core import persist
from femkit.core.operations import Context
from femkit.core.schema import render_arguments
from femkit.core.sentence import parsed
from femkit.definitions import catalogue
from femkit.definitions.stages import file_of
from femkit.engines import form as forms
from femkit.engines.stages import documents
from femkit.jobs import folders, layout, runs
from femkit.jobs.request import PYTHON, SHARE, JobRequest, Resources
from femkit.models import cases
from femkit.models import inputs as solving
from femkit.projects import door, names
from femkit.projects.door import Opened
from femkit.workflow import identity
from femkit.workflow.graph import Made


def restated(ctx: Context, s: Made, job: Resources) -> JobRequest | None:
    """The request of the stage ``s``, whose folder is there, stated again with what a stage inside
    a job holding ``job`` holds, where its folder's request states other resources (workflow.md § 5);
    None where it states those already."""
    held = identity.within(s.declared, job)
    return folders.restated(ctx, s.folder, held) if runs.request_of(ctx, s.folder).resources != held else None


@dataclass(frozen=True)
class SolveInput:
    """A solve's input, as prep rendered it from its engine's parser's form (models.md § 9.1)."""

    form: forms.Form
    rendered: dict[str, solving.Rendered]


def folder_of(ctx: Context, s: Made, job: Resources, given: SolveInput | None = None) -> tuple[JobRequest, dict[str, bytes]]:
    """The calculation folder of the stage ``s`` inside a job holding ``job`` (workflow.md § 5): its
    request, and every file beside it, by its name there."""
    kind, artifacts = s.declared, catalogue.artifacts(ctx)
    registry, files_ = catalogue.programs(ctx), layout.read_once(ctx)
    docs = dict(kind.documents)
    built = {d: persist.json_text(s.documents[d]).encode("utf-8") for d in docs if d in s.documents}
    if given is not None and "parameters" in docs:
        built["parameters"] = persist.json_text(documents.make("parameters", rows=forms.rows(given.form))).encode()
    fixed = {p: "{" + p + "}" if p == PYTHON else files_.name(p) for p in catalogue.stages(ctx).placeholders}
    values: dict[str, str | None] = {**fixed, **docs, **s.programs}
    values |= {role: artifacts[ty].file for role, ty in s.gives.items()}
    values |= {role: None for role, asked in s.asked.items() if not asked}
    share_of = {role: "{" + f"{SHARE}:{artifacts[i.type].file}" + "}" for role, i in s.takes.items()}
    values |= share_of

    def rendered(template: list[str] | None) -> list[str] | None:
        """``template`` rendered, each femkit program it names by its file's name in the folder."""
        if template is None:
            return None
        return [file_of(a) if a in registry else a for a in render_arguments(template, values)]

    ran: list[str] = []                   # each program its filler gives that the form's command names
    if given is not None:
        command = rendered(list(given.form.command))
        ran = [s.programs[n] for a in given.form.command for n in _names_in(a) if n in s.programs]
    else:
        command = rendered(s.program)
        if kind.by_role:
            command += [f"{role}={share_of[role]}" for role in s.takes]
    check = rendered(s.check)
    named_roles = {p for a in s.check for p in _names_in(a)}     # a check is handed each output it does not name
    check += [artifacts[ty].file for role, ty in s.gives.items() if role not in named_roles]
    files = {name: built[d] for d, name in docs.items() if d in built}
    files |= s.brings
    if given is not None:
        files |= {name: r.text.encode("utf-8") for name, r in given.rendered.items()}
    request = JobRequest(
        name=f"{s.kind}-{cases.short(s.id)}", environment=s.environment, command=command,
        inputs=sorted(files), resources=identity.within(s.declared, job),
        programs=identity.programs_in([s.program, s.check, s.before, ran], registry),
        one_process=kind.one_process, outputs=[artifacts[ty].file for ty in s.gives.values()],
        before=rendered(s.before), check=check,
        shares=[{"folder": folders.from_here(s.folder, i.source.folder), "file": artifacts[i.type].file,
                 "placed": i.placed, "takes_from": [folders.from_here(s.folder, x.folder) for x in i.takes_from]}
                for i in s.takes.values()])
    prepared = None
    if given is not None:
        prepared = {"study": s.study.address.name if s.study is not None else None,
                    "input": {name: persist.digest(r.text) for name, r in given.rendered.items()},
                    "command": list(given.form.command), "writes": list(given.form.writes),
                    "scaling": s.handed.scaling.value}
    return request, {**files, **identity.kept(ctx, s.record, prepared)}


def _names_in(argument: str) -> set[str]:
    return {p.name for p in parsed(argument)}


# ------------------------------------------------------------------ a study's stages into its jobs

def launch_folder(opened: Opened, study: str, machine: str, name: str, engine: str | None, number: int) -> Path:
    """A launch folder of the study in ``machine``'s run folder, as the door forms it, named
    `<name>-[<engine>-]<study>-NNN` by the last step of the study's name (workflow.md § 7)."""
    mid = f"{engine}-" if engine else ""
    return door.launch_folder(opened, study, machine, f"{name}-{mid}{names.last(study)}-{number:03d}")


def job(opened: Opened, study: str, machine: str, stages: list[Made], kinds: list[str], batch_of: Mapping[str, str],
        keyed: Mapping[str, bool], sequence: str, engine: str, resources: Resources
        ) -> tuple[Path, dict[Path, JobRequest]]:
    """One of the study's jobs in ``machine``'s run folder (workflow.md §§ 5, 7): a batch of each of
    its kinds' stages it places, in `stages.toml`'s order, and, where it holds several kinds'
    batches, their sequence — each launch folder numbered by the first number none of them takes
    yet, its request stating the job's ``resources``; the folder that is the job, and each launch
    folder's request."""
    batches = {k: [s for s in stages if s.kind == k] for k in kinds}
    batches = {k: members for k, members in batches.items() if members}
    several = len(batches) > 1
    any_keyed = any(keyed[k] for k in batches)

    def folders_at(n: int) -> list[Path]:
        out = [launch_folder(opened, study, machine, batch_of[k], engine if keyed[k] else None, n) for k in batches]
        return out + ([launch_folder(opened, study, machine, sequence, engine if any_keyed else None, n)]
                      if several else [])

    number = 1
    while any(f.exists() for f in folders_at(number)):
        number += 1
    launches: dict[Path, JobRequest] = {}
    for k, members in batches.items():
        folder = launch_folder(opened, study, machine, batch_of[k], engine if keyed[k] else None, number)
        launches[folder] = JobRequest(name=folder.name, resources=resources,
                                      members=[folders.from_here(folder, s.folder) for s in members])
    if not several:
        (whole,) = launches
        return whole, launches
    whole = launch_folder(opened, study, machine, sequence, engine if any_keyed else None, number)
    launches[whole] = JobRequest(name=whole.name, resources=resources,
                                 sequence=[folders.from_here(whole, f) for f in launches])
    return whole, launches
