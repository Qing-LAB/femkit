"""What a command on one study's stages chooses, before anything else (workflow.md § 7): the engine
that solves the study (`engine`), or the two whose solves `result compare` compares, refused one way
where the request names none, or fewer than it takes, `engine-unchosen`, where it names one no
engine declares, `no-such-engine`, and where it names one twice, `same-engine`, the field's own
refusals (models.md § 11.1), each with the command again with each way of completing the field from
the engines that can solve the study; and the study's stages in each engine named, with no machine
(`flowed`) — the design layer's, which `study prep`, `study flow`, `result show` and `result compare`
share. The machine whose run folder holds their folders is the run layer's choice
(`jobs.prepare.machine`). A library module: the operations module serves the surfaces alone (api.md
§ 2)."""

from __future__ import annotations

from typing import Any

from femkit.core import actions
from femkit.core.errors import Refused
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.sentence import say
from femkit.models import requests as engine_field
from femkit.models import study
from femkit.models.check import kept, study_of
from femkit.projects import door
from femkit.projects.addresses import Address
from femkit.projects.checking import Checking
from femkit.projects.door import Opened, ProjectPart
from femkit.workflow import graph


def again(req: Any, opened: Opened, verb: actions.Verb, **more: Any) -> actions.Action:
    """A command of the study, typed again — each value of the request the command takes, the
    project by its name, and what a refusal names in ``more``."""
    held = {name: getattr(req, name) for name in verb.request.model_fields if name in type(req).model_fields}
    return actions.command(verb, **{**held, "project": opened.project.name, **more})


def engine(req: Any, ctx: Context, opened: Opened, c: Checking, part: ProjectPart, verb: actions.Verb) -> list[str]:
    """The engines the request names, before anything else (workflow.md §§ 2.2, 7), for the command
    ``verb``, in the order named: one, or the two a list of the field takes (`requests.taken`).
    Refused, each refusal written once, with the field: where one is a name no engine's folder
    declares, with the one closest it may mean among those ``ctx``'s definitions declare
    (`requests.unknown`); where one is named twice (`requests.same`); where it names none, or fewer
    than it takes, one way in every command that names who solves (`requests.unchosen`); `Refused` ·
    `has-findings`, carrying the error `no-input` at the study's `mesh`, where an engine's plan makes
    no mesh at a geometry order of the study's cases (`study.solvers`) — each refusal's next steps
    ``verb`` with each way of completing the field from the engines that can solve the study
    (`requests.completions`)."""
    named, address = engine_field.named(req.engine), part.address
    can = study.solvers(c, part)
    able = sorted(c.engines) if can is None else can
    steps = tuple(again(req, opened, verb, engine=e) for e in engine_field.completions(verb.request, named, able))
    unknown = next((e for e in named if e not in c.engines), None)
    if unknown is not None:
        raise engine_field.unknown(unknown, verb.request, steps, ctx)
    twice = next((e for e in named if named.count(e) > 1), None)
    if twice is not None:
        raise engine_field.same(twice, verb.request, steps)
    if len(named) < engine_field.taken(verb.request):
        raise engine_field.unchosen(address.name, verb.request, steps, able)
    for e in named:
        if can is not None and e not in can:
            why = graph.taking(c, part, e)
            mesh = Address(address.kind, address.name, ("mesh",))
            raise Refused(say("the engine {engine} cannot make the mesh the study {study} asks for", engine=e,
                              study=address.name), steps, code="has-findings", subject=str(mesh),
                          issues=[door.finding(opened, mesh, code=graph.NO_INPUT, sentence=why)])
    return named


def flowed(req: Any, ctx: Context, verb: actions.Verb
           ) -> tuple[Opened, Checking, ProjectPart, list[graph.Derived], Issue | None]:
    """For the command ``verb`` and its request ``req`` — a study and the engines named as `study
    flow` names one, `result show`'s and `result compare`'s among them: the project, its check frame,
    the study, its stages in each engine named, in the order named, with no machine (`graph.formed`)
    — the cases it makes now, each computed definition as prep keeps it — and what the cases resting
    on a computed value not kept in sync say: their stages wait for prep's definitions step (models.md
    § 3) — the engines checked first (`engine`), every refusal's next steps the caller's command typed
    again; refused, the one reason the stages cannot form, as the cases or the stages refuse it,
    unchanged (workflow.md §§ 3, 7)."""
    opened, c, part, found = study_of(req, ctx)
    named = engine(req, ctx, opened, c, part, verb)
    derived, waits = graph.formed(ctx, opened, c, part, found, kept(ctx, opened, req.study), named)
    return opened, c, part, derived, waits
