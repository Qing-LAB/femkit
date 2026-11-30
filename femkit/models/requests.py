"""The models domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code (web.md § 7.2)."""

from __future__ import annotations

from typing import Any, Sequence

from pydantic import Field

from femkit.core.commandline import ARGUMENT
from femkit.core.errors import UsageError
from femkit.core.schema import Model, meant
from femkit.core.view import Verb
from femkit.projects.requests import ProjectRequest


#: The code of the refusal of a command that names who solves and names no engine where one is
#: required — prep and `study flow`, every stage instance being an engine's (models.md § 11.1).
ENGINE_UNCHOSEN = "engine-unchosen"
#: The code of the refusal of a name no engine environment declares (models.md § 11.1).
NO_SUCH_ENGINE = "no-such-engine"


def engine(description: str = "the engine that solves the study, by name — chosen here, never in the study's file, "
                              "and switched at any time", *, unchosen: bool = False, **extra) -> Any:
    """The one request field every command that names who solves takes (models.md § 11.1; ADR 0027
    decision 14): its help, its choices — the catalogue's engines — and what its absence means,
    declared with it. Required either way: by default with no default value, its absence refused as
    any missing field is (api.md § 4.1) — `result show`; ``unchosen``, unset in the model so the
    command refuses its absence itself, `engine-unchosen`, with each engine that can solve the study
    as a next step (`unchosen`) — prep and `study flow`. A name no engine environment declares is
    refused by `unknown`, `no-such-engine`."""
    extras = {"doc": "models.md § 11.1", "choices": "engines", **extra}
    if unchosen:
        return Field(default=None, description=f"{description}; required — with none, the engines that can solve "
                                               "the study are named", json_schema_extra=extras)
    return Field(description=description, json_schema_extra=extras)


def unchosen(study: str, steps: tuple) -> UsageError:
    """The refusal of a command whose request declares its engine `unchosen` and names none
    (models.md § 11.1): ``steps``, the command again with each engine that can solve the study."""
    return UsageError(f"no engine is named for the study {study}: its stages are the translation of its structure "
                      "for an engine, so the engine that solves it is named, `--engine`", steps, code=ENGINE_UNCHOSEN,
                      subject=study)


def unknown(name: str, known: Sequence[str], steps: tuple) -> UsageError:
    """The refusal of `--engine` naming an engine no engine environment declares (models.md § 11.1),
    with the one closest it may mean; ``known``, the catalogue's engines, and ``steps``, the command
    again with each engine that can solve the study."""
    return UsageError(f"`{name}` is no engine femkit solves with: {', '.join(known)}" + meant(name, list(known)), steps,
                      code=NO_SUCH_ENGINE, subject=name)


class GraphRequest(ProjectRequest):
    """A project as a graph (models.md § 11.2)."""

    study: str | None = Field(default=None, description="a study in view, by its name: each group the parts it pairs "
                                                        "name is wired from its component through its pairing; unset, "
                                                        "no group is wired", json_schema_extra={"context": "study"})
    mermaid: bool = Field(default=False, description="print the graph as Mermaid text instead of the tables, to "
                                                    "paste into a document that draws Mermaid diagrams")


class StudyRequest(ProjectRequest):
    """One study of a project."""

    study: str = Field(description="the study, by its name", json_schema_extra={**ARGUMENT, "context": "study"})


# ------------------------------------------------------------------ the operations these requests are for
#
# `project check` and `project graph` run the one check (models.md § 11.1) and read no stage, so
# both are implemented in this domain (`femkit/models/operations.py`); `project check`'s verb stands
# beside its request, the projects domain's one request of a project (`femkit/projects/requests.py`),
# so `project new` and `material import`, below this domain, name it as their next step.

PROJECT_GRAPH = Verb("project.graph", GraphRequest, on_machine=False, effect="reads")
STUDY_LIST = Verb("study.list", ProjectRequest, on_machine=False, effect="reads")
