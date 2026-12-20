"""The models domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code (web.md § 7.2)."""

from __future__ import annotations

import itertools
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

from femkit.core.actions import Verb
from femkit.core.commandline import ARGUMENT, spelling
from femkit.core.errors import UsageError
from femkit.core.schema import none_of
from femkit.core.sentence import say
from femkit.projects.requests import ProjectRequest

if TYPE_CHECKING:
    from femkit.core.operations import Context


#: The code of the refusal of a command that names who solves and names no engine: every such
#: command refuses it one way, the field's (models.md § 11.1).
ENGINE_UNCHOSEN = "engine-unchosen"
#: The code of the refusal of a name no engine's folder declares (models.md § 11.1).
NO_SUCH_ENGINE = "no-such-engine"
#: The code of the refusal of a command comparing two engines' solves that names one engine twice
#: (models.md §§ 11.1, 13).
SAME_ENGINE = "same-engine"
#: How many engines a command comparing two engines' solves names, `result compare`: a list of the
#: field of this length, each engine once (models.md § 11.1).
PAIR = 2


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
ENGINE_SECTION = "5-studies-and-cases.md#the-engine-that-solves-them----engine"
GRAPH_SECTION = "4-check-it.md#the-project-as-a-graph--project-graph"
DEFS_SECTION = "3-write-each-part.md#the-names-your-scripts-read--project-defs-and-project-stubs"


def engine(description: str = "the engine that solves the study", *, pair: bool = False, **extra) -> Any:
    """The one request field every command that names who solves takes (models.md § 11.1; ADR 0027
    decision 14): its help, its choices — the catalogue's engines — and what its absence means,
    declared with it once. Required, and unset in the model, so a command naming none is refused
    one way, `engine-unchosen`, with each way of completing it from the engines that can solve the
    study as a next step (`completions`, `unchosen`), never as any missing field is; a name no
    engine's folder declares is refused by `unknown`, `no-such-engine`. Given ``pair``, the field of
    a command comparing two engines' solves, held in a list: at most `PAIR` engines, each required
    and different, one named twice refused by `same`, `same-engine`. Its place in the manual: the
    section on the engine."""
    extras = {"doc": "models.md § 11.1", "choices": "engines", "manual": ENGINE_SECTION, **extra}
    return Field(default=None, description=f"{description} (required)", json_schema_extra=extras,
                 **({"max_length": PAIR} if pair else {}))


def taken(request: type[BaseModel]) -> int:
    """How many engines ``request``'s field names, as its declaration says (`engine`): `PAIR` for a list
    of the field, one otherwise (models.md § 11.1)."""
    return PAIR if spelling("engine", request.model_fields["engine"]).many else 1


def named(value: str | list[str] | None) -> list[str]:
    """The engines a request's field holds, ``value``, in the order they were named: none, one, or a
    list of them."""
    return [] if value is None else [value] if isinstance(value, str) else list(value)


def completions(request: type[BaseModel], value: str | list[str] | None, can: list[str]) -> list[str | list[str]]:
    """Each way of completing ``request``'s engine field from the engines ``can``, those that can solve
    the study in the order their definitions list them (models.md § 11.1): for a field of one engine,
    each of them; for a list of the field, each pair of different engines — each engine named in
    ``value`` that can solve the study kept in the place it was named, the first time it was named,
    each other place filled from the engines of ``can`` not named, in their order — none where none is
    left to fill a place: a lone `ngsolve`, `[ngsolve, elmer]`; `[elmr, ngsolve]`, `[elmer,
    ngsolve]`; none named, each pair in ``can``'s order."""
    if taken(request) == 1:
        return list(can)
    given = named(value)
    places: list[str | None] = []
    for e in (given + [None] * PAIR)[:PAIR]:
        places.append(e if e in can and e not in places else None)
    left = [e for e in can if e not in given]
    out = []
    for filling in itertools.combinations(left, places.count(None)):
        fill = iter(filling)
        out.append([e if e is not None else next(fill) for e in places])
    return out


def unchosen(study: str, request: type[BaseModel], steps: tuple, can: list[str]) -> UsageError:
    """The refusal of a command that names who solves and names no engine, or, for a list of the
    field, fewer than `PAIR` (models.md § 11.1), its option as the command line spells the
    ``request``'s field: ``steps``, each way of completing the field (`completions`) — for a list of
    the field where fewer than two engines, ``can``, can solve the study, none, one sentence naming
    those that can, or none."""
    option = spelling("engine", request.model_fields["engine"]).flag
    if taken(request) == 1:
        sentence = say("no engine is named for the study {study}: choose the one that solves it with {option}",
                       study=study, option=option)
    elif len(can) < PAIR:
        sentence = say("a comparison takes two engines, and the study {study} can be solved by {engines}",
                       study=study, engines=list(can))
    else:
        sentence = say("two engines are not named for the study {study}: choose the two to compare with {option}",
                       study=study, option=option)
    return UsageError(sentence, steps, code=ENGINE_UNCHOSEN, subject=study)


def same(name: str, request: type[BaseModel], steps: tuple) -> UsageError:
    """The refusal of a list of the engine field naming the engine ``name`` twice (models.md §§ 11.1,
    13), so an engine is never compared with itself, at its option as the command line spells the
    ``request``'s field: ``steps``, each way of completing the field (`completions`)."""
    option = spelling("engine", request.model_fields["engine"]).flag
    return UsageError(say("{option} names {engine} twice: a comparison takes two different engines", option=option,
                          engine=name), steps, code=SAME_ENGINE, subject=option)


def unknown(name: str, request: type[BaseModel], steps: tuple, ctx: "Context") -> UsageError:
    """The refusal of `--engine` naming an engine no engine's folder declares (models.md § 11.1):
    the one sentence for a name none of the engine field's choices (`schema.none_of`), of the
    ``request`` that holds it, with the one closest it may mean among the engines ``ctx``'s
    definitions declare; ``steps``, the command again with each way of completing the field from the
    engines that can solve the study (`completions`) — for a list of the field, each engine named
    that can solve it kept in the place it was named, `--engine elmr --engine ngsolve` offered back as
    `--engine elmer --engine ngsolve` — the engines named there, never in the sentence again."""
    return UsageError(none_of(name, request, "engine", ctx), steps, code=NO_SUCH_ENGINE, subject=name)


class GraphRequest(ProjectRequest):
    """A project as a graph (models.md § 11.2)."""

    study: str | None = Field(default=None, description="a study, to wire each group its parts name from the component "
                                                        "that promises it",
                              json_schema_extra={"context": "study", "manual": GRAPH_SECTION})
    mermaid: bool = Field(default=False, description="print the graph as Mermaid text instead of tables",
                          json_schema_extra={"manual": GRAPH_SECTION})


class DefsRequest(ProjectRequest):
    """The names a project's scripts read under `defs` (translation.md § 10)."""

    study: str | None = Field(default=None, description="a study, to add the names of its physics, its materials, its "
                                                        "groups, its mesh, its numerics and its engine",
                              json_schema_extra={"context": "study", "manual": DEFS_SECTION})


class StudyRequest(ProjectRequest):
    """One study of a project."""

    study: str = Field(description="the study, by its name", json_schema_extra={**ARGUMENT, "context": "study"})


# ------------------------------------------------------------------ the operations these requests are for
#
# `project check` and `project graph` run the one check (models.md § 11.1) and read no stage, so
# both are implemented in this domain (`femkit/models/operations.py`), as are `project defs` and
# `project stubs`, which read the one list of the names under `defs` (translation.md § 10); `project
# check`'s verb stands
# beside its request, the projects domain's one request of a project (`femkit/projects/requests.py`),
# so `project new` and `material import`, below this domain, name it as their next step.

PROJECT_GRAPH = Verb("project.graph", GraphRequest, on_machine=False, effect="reads", manual="4-check-it.md")
STUDY_LIST = Verb("study.list", ProjectRequest, on_machine=False, effect="reads", manual="5-studies-and-cases.md")
PROJECT_DEFS = Verb("project.defs", DefsRequest, on_machine=False, effect="reads", manual="3-write-each-part.md")
PROJECT_STUBS = Verb("project.stubs", ProjectRequest, on_machine=False, effect="changes", manual="3-write-each-part.md")
