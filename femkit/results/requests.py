"""The results domain's request models (models.md § 11.1): every input its operations take, apart
from the code that runs them, so a next step can name one without importing that code (web.md
§ 7.2)."""

from __future__ import annotations

from pydantic import Field

from femkit.core.commandline import ARGUMENT
from femkit.core.view import Verb
from femkit.jobs.requests import target
from femkit.models.requests import engine
from femkit.projects.requests import ProjectRequest


class ShowRequest(ProjectRequest):
    """A study's results in one engine, for one machine: every case's, or one case's (models.md
    § 11.1)."""

    study: str = Field(description="the study, by its name", json_schema_extra={"context": "study"})
    engine: str = engine("the engine whose solves' results are shown, by name", context="engine")
    case: str | None = Field(default=None, description="one case, by its ID or a unique prefix of it; unset, every "
                                                       "case", json_schema_extra=ARGUMENT)
    target: str | None = target("the machine record the study's stages were prepared for", doc="models.md § 11.1",
                                context="target")


RESULT_SHOW = Verb("result.show", ShowRequest, on_machine=False, effect="reads")
