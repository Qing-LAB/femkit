"""The models domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code (web.md § 7.2)."""

from __future__ import annotations

from typing import Any, Sequence

from pydantic import Field

from femkit.core.commandline import ARGUMENT
from femkit.core.errors import UsageError
from femkit.core.schema import meant
from femkit.core.view import Verb
from femkit.core.words import quoted
from femkit.projects.requests import ProjectRequest


#: The code of the refusal of a command that names who solves and names no engine where one is
#: required — prep and `study flow`, every stage instance being an engine's (models.md § 11.1).
ENGINE_UNCHOSEN = "engine-unchosen"
#: The code of the refusal of a name no engine environment declares (models.md § 11.1).
NO_SUCH_ENGINE = "no-such-engine"


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
ENGINE_SECTION = "5-studies-and-cases.md#the-engine-that-solves-them----engine"
GRAPH_SECTION = "4-check-it.md#the-project-as-a-graph--project-graph"


def engine(description: str = "the engine that solves the study", *,
           unchosen: bool = False, **extra) -> Any:
    """The one request field every command that names who solves takes (models.md § 11.1; ADR 0027
    decision 14): its help, its choices — the catalogue's engines — and what its absence means,
    declared with it. Required either way: by default with no default value, its absence refused as
    any missing field is (api.md § 4.1) — `result show`; ``unchosen``, unset in the model so the
    command refuses its absence itself, `engine-unchosen`, with each engine that can solve the study
    as a next step (`unchosen`) — prep and `study flow`. A name no engine environment declares is
    refused by `unknown`, `no-such-engine`. Its place in the manual: the section on the engine."""
    extras = {"doc": "models.md § 11.1", "choices": "engines", "manual": ENGINE_SECTION, **extra}
    if unchosen:
        return Field(default=None, description=f"{description} (required)", json_schema_extra=extras)
    return Field(description=description, json_schema_extra=extras)


def unchosen(study: str, steps: tuple) -> UsageError:
    """The refusal of a command whose request declares its engine `unchosen` and names none
    (models.md § 11.1): ``steps``, the command again with each engine that can solve the study."""
    return UsageError(f"no engine is named for the study {study}: choose the one that solves it with --engine", steps,
                      code=ENGINE_UNCHOSEN, subject=study)


def unknown(name: str, known: Sequence[str], steps: tuple) -> UsageError:
    """The refusal of `--engine` naming an engine no engine environment declares (models.md § 11.1),
    with the one closest it may mean; ``known``, the catalogue's engines, and ``steps``, the command
    again with each engine that can solve the study."""
    return UsageError(f"{quoted(name)} is not an engine; the engines: {', '.join(known)}" + meant(name, list(known)), steps,
                      code=NO_SUCH_ENGINE, subject=name)


class GraphRequest(ProjectRequest):
    """A project as a graph (models.md § 11.2)."""

    study: str | None = Field(default=None, description="a study, to wire each group its parts name from the component "
                                                        "that promises it",
                              json_schema_extra={"context": "study", "manual": GRAPH_SECTION})
    mermaid: bool = Field(default=False, description="print the graph as Mermaid text instead of tables",
                          json_schema_extra={"manual": GRAPH_SECTION})


class StudyRequest(ProjectRequest):
    """One study of a project."""

    study: str = Field(description="the study, by its name", json_schema_extra={**ARGUMENT, "context": "study"})


# ------------------------------------------------------------------ the operations these requests are for
#
# `project check` and `project graph` run the one check (models.md § 11.1) and read no stage, so
# both are implemented in this domain (`femkit/models/operations.py`); `project check`'s verb stands
# beside its request, the projects domain's one request of a project (`femkit/projects/requests.py`),
# so `project new` and `material import`, below this domain, name it as their next step.

PROJECT_GRAPH = Verb("project.graph", GraphRequest, on_machine=False, effect="reads", manual="4-check-it.md")
STUDY_LIST = Verb("study.list", ProjectRequest, on_machine=False, effect="reads", manual="5-studies-and-cases.md")
