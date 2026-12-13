"""The results domain's request models (models.md § 11.1): every input its operations take, apart
from the code that runs them, so a next step can name one without importing that code (web.md
§ 7.2)."""

from __future__ import annotations

from pydantic import Field

from femkit.core.commandline import ARGUMENT
from femkit.core.view import Verb
from femkit.jobs.requests import machine
from femkit.models.requests import StudyRequest, engine


class ResultShowRequest(StudyRequest):
    """A study's results in one engine, for one machine: every case's, or one case's (models.md
    § 11.1). The study is its first argument (api.md § 4.1)."""

    engine: str | None = engine("the engine whose results to show", context="engine")
    case: str | None = Field(default=None, description="one case, by its ID or a unique start of it; default: every "
                                                       "case", json_schema_extra=ARGUMENT)
    machine: str | None = machine("the machine the stages were prepared for", doc="models.md § 11.1",
                                  context="machine")


RESULT_SHOW = Verb("result.show", ResultShowRequest, on_machine=False, effect="reads", manual="7-run-a-study.md")
