"""The models domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code (web.md § 7.2)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, Field

from femkit.core.commandline import ARGUMENT, spelling
from femkit.core.errors import UsageError
from femkit.core.schema import none_of
from femkit.core.sentence import say
from femkit.core.view import Verb
from femkit.projects.requests import ProjectRequest

if TYPE_CHECKING:
    from femkit.core.operations import Context


#: The code of the refusal of a command that names who solves and names no engine: every such
#: command refuses it one way, the field's (models.md § 11.1).
ENGINE_UNCHOSEN = "engine-unchosen"
#: The code of the refusal of a name no engine's folder declares (models.md § 11.1).
NO_SUCH_ENGINE = "no-such-engine"


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
ENGINE_SECTION = "5-studies-and-cases.md#the-engine-that-solves-them----engine"
GRAPH_SECTION = "4-check-it.md#the-project-as-a-graph--project-graph"
DEFS_SECTION = "3-write-each-part.md#the-names-your-scripts-read--project-defs-and-project-stubs"


def engine(description: str = "the engine that solves the study", **extra) -> Any:
    """The one request field every command that names who solves takes (models.md § 11.1; ADR 0027
    decision 14): its help, its choices — the catalogue's engines — and what its absence means,
    declared with it once. Required, and unset in the model, so a command naming none is refused
    one way, `engine-unchosen`, with each engine that can solve the study as a next step
    (`unchosen`), never as any missing field is; a name no engine's folder declares is refused by
    `unknown`, `no-such-engine`. Its place in the manual: the section on the engine."""
    extras = {"doc": "models.md § 11.1", "choices": "engines", "manual": ENGINE_SECTION, **extra}
    return Field(default=None, description=f"{description} (required)", json_schema_extra=extras)


def unchosen(study: str, request: type[BaseModel], steps: tuple) -> UsageError:
    """The refusal of a command that names who solves and names no engine (models.md § 11.1), its
    option as the command line spells the ``request``'s field: ``steps``, the command again with each
    engine that can solve the study."""
    return UsageError(say("no engine is named for the study {study}: choose the one that solves it with {option}",
                          study=study, option=spelling("engine", request.model_fields["engine"]).flag), steps,
                      code=ENGINE_UNCHOSEN, subject=study)


def unknown(name: str, request: type[BaseModel], steps: tuple, ctx: "Context") -> UsageError:
    """The refusal of `--engine` naming an engine no engine's folder declares (models.md § 11.1):
    the one sentence for a name none of the engine field's choices (`schema.none_of`), of the
    ``request`` that holds it, with the one closest it may mean among the engines ``ctx``'s
    definitions declare; ``steps``, the command again with each engine that can solve the study —
    the engines named there, never in the sentence again."""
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
