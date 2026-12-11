"""What a command on one study's stages chooses, before anything else (workflow.md § 7): the engine
that solves the study (`engine`), refused one way where the request names none, `engine-unchosen`,
and where it names one no engine declares, `no-such-engine`, the field's own refusals (models.md
§ 11.1), each with the command again with each engine that can solve the study; the study's stages
in that engine, with no machine (`flowed`); and the machine whose run folder holds their folders,
chosen as prep chooses it, its run folder held to it (`machine`) — what `study prep`, `study flow`
and `result show` share. A library module: the operations module serves the surfaces alone (api.md
§ 2)."""

from __future__ import annotations

from typing import Any

from femkit.core import view
from femkit.core.errors import Refusal, Refused, Unstated
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.sentence import say
from femkit.jobs import prepare
from femkit.models import requests as engine_field
from femkit.models import study
from femkit.models.check import kept, study_of
from femkit.projects import door
from femkit.projects.addresses import Address
from femkit.projects.checking import Checking
from femkit.projects.door import Opened, ProjectPart
from femkit.workflow import graph


def again(req: Any, opened: Opened, verb: view.Verb, **more: Any) -> view.Action:
    """A command of the study, typed again — each value of the request the command takes, the
    project by its name, and what a refusal names in ``more``."""
    held = {name: getattr(req, name) for name in verb.request.model_fields if name in type(req).model_fields}
    return view.command(verb, **{**held, "project": opened.project.name, **more})


def engine(req: Any, ctx: Context, opened: Opened, c: Checking, part: ProjectPart, verb: view.Verb) -> None:
    """The engine the request names, before anything else (workflow.md §§ 2.2, 7), for the command
    ``verb``: refused where it names none, one way in every command that names who solves
    (`requests.unchosen`) — and where no engine environment declares it, with the one
    closest it may mean among those ``ctx``'s definitions declare (`requests.unknown`), each refusal
    written once, with the field; `Refused` ·
    `has-findings`, carrying the error `no-input` at the study's `mesh`, where its plan makes no mesh
    at a geometry order of the study's cases (`study.solvers`) — each refusal's next steps ``verb``
    with each engine that can solve the study."""
    named, address = req.engine, part.address
    can = study.solvers(c, part)
    known = sorted(c.engines)
    steps = tuple(again(req, opened, verb, engine=e) for e in (known if can is None else can))
    if named is None:
        raise engine_field.unchosen(address.name, steps)
    if named not in c.engines:
        raise engine_field.unknown(named, verb.request, steps, ctx)
    if can is not None and named not in can:
        why = graph.taking(c, part, named)
        mesh = Address(address.kind, address.name, ("mesh",))
        raise Refused(say("the engine {engine} cannot make the mesh the study {study} asks for", engine=named,
                          study=address.name), steps, code="has-findings", subject=str(mesh),
                      issues=[door.finding(opened, mesh, code=graph.NO_INPUT, sentence=why)])


def flowed(req: Any, ctx: Context, verb: view.Verb) -> tuple[Opened, Checking, ProjectPart, graph.Derived, Issue | None]:
    """For the command ``verb`` and its request ``req`` — a study and the engine named as `study
    flow` names them, `result show`'s and a job's maker's among them: the project, its check frame,
    the study, its stages in that engine with no machine (`graph.formed`) — the cases it makes now,
    each computed definition as prep keeps it — and what the cases resting on a computed value not
    kept in sync say: their stages wait for prep's definitions step (models.md § 3) — the engine
    checked first (`engine`), every refusal's next steps the caller's command typed again; refused,
    the one reason the stages cannot form, as the cases or the stages refuse it, unchanged
    (workflow.md §§ 3, 7)."""
    opened, c, part, found = study_of(req, ctx)
    engine(req, ctx, opened, c, part, verb)
    derived, waits = graph.formed(ctx, opened, c, part, found, kept(ctx, opened, req.study), req.engine)
    return opened, c, part, derived, waits


#: The refusals of prep's machine step, each by its kind and its code — each code exported by the
#: code that raises it (workflow.md § 7; core.md § 9): another machine's record there and none named,
#: no record of this machine, this machine's record stale, a run folder whose copy of its machine's
#: record is another machine's (jobs.md §§ 1, 3). Each refuses prep, writing nothing; `study flow`
#: carries it as a warning and draws the stages all the same. A `--target` naming no record, the
#: person's slip, `UsageError` · `no-record`, is none of them.
MACHINE_STEP: frozenset[tuple[type[Refusal], str]] = frozenset({
    (Unstated, prepare.TARGET_UNCHOSEN), (Unstated, prepare.NO_RECORD), (Refused, prepare.STALE),
    (Refused, prepare.MACHINE_DIFFERS)})


def machine_step(exc: Refusal) -> bool:
    """Whether ``exc`` is a refusal of prep's machine step (`MACHINE_STEP`), by its kind and code."""
    return any(isinstance(exc, kind) and exc.code == code for kind, code in MACHINE_STEP)


def machine(req: Any, ctx: Context, opened: Opened, study_name: str, verb: view.Verb) -> prepare.ChosenMachine:
    """The machine the request names, chosen as prep chooses it (jobs.md § 3, step 2), each refusal's
    next step ``verb`` typed again with each record, and its run folder held to it (`held_to`)."""
    t = prepare.choose(ctx, req.target, lambda name: again(req, opened, verb, target=name))
    held_to(ctx, opened, study_name, t)
    return t


def held_to(ctx: Context, opened: Opened, study_name: str, t: prepare.ChosenMachine) -> None:
    """Refused, `machine-differs`, naming both, where the study's run folder for the machine ``t``
    keeps a copy of another machine's record in any of its folders (jobs.md § 1)."""
    prepare.same_machine(ctx, t, door.run_folder(opened, study_name, t.name),
                         [*door.stages(opened, study_name, t.name).values(),
                          *door.launches(opened, study_name, t.name).values()])
