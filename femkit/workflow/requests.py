"""The workflow domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code (web.md § 7.2)."""

from __future__ import annotations

from pydantic import Field

from femkit.core.commandline import ARGUMENT
from femkit.core.view import Verb
from femkit.jobs.requests import target
from femkit.models.requests import StudyRequest, engine
from femkit.projects.requests import ProjectRequest


class StagesRequest(StudyRequest):
    """One study's stages, for one engine and one machine: the engine whose plan composes them, and
    the machine whose run folder holds their folders, which no stage is made from (workflow.md
    §§ 4, 7; jobs.md § 1) — femkit's own options, never a value of the calculation (api.md § 4). The
    engine is required: every stage instance is an engine's translation's, so a command naming none
    is refused, `engine-unchosen`."""

    target: str | None = target("the machine the stages are prepared for", doc="workflow.md § 7",
                                context="target")
    engine: str | None = engine(context="engine")


class PrepRequest(StagesRequest):
    """One study's prep, for one machine and the engine that solves it (workflow.md § 7): which
    party solves — the person's decision, never a value of the calculation (api.md § 4; ADR 0025
    decision 1)."""


class CaseShowRequest(ProjectRequest):
    """One case in full (workflow.md § 7): by its ID or a unique prefix of it; its study where that
    prefix names cases of several."""

    case: str = Field(description="the case, by its ID or a unique start of it", json_schema_extra=ARGUMENT)
    study: str | None = Field(default=None, description="the case's study, where that start matches cases of several "
                                                        "studies", json_schema_extra={"context": "study"})


# ------------------------------------------------------------------ the operations these requests are for

CASE_LIST = Verb("case.list", ProjectRequest, on_machine=False, effect="reads", manual="5-studies-and-cases.md")
STUDY_FLOW = Verb("study.flow", StagesRequest, on_machine=False, effect="reads", manual="7-run-a-study.md")
STUDY_PREP = Verb("study.prep", PrepRequest, on_machine=False, effect="changes", manual="5-studies-and-cases.md")
CASE_SHOW = Verb("case.show", CaseShowRequest, on_machine=False, effect="reads", manual="7-run-a-study.md")
