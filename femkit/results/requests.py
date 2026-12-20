"""The results domain's request models (models.md § 11.1): every input its operations take, apart
from the code that runs them, so a next step can name one without importing that code (web.md
§ 7.2)."""

from __future__ import annotations

from typing import Any

from pydantic import Field

from femkit.core.actions import Verb
from femkit.core.commandline import ARGUMENT
from femkit.jobs.requests import machine
from femkit.models.requests import StudyRequest, engine


def case() -> Any:
    """The one argument naming the case `result show` shows alone and `result compare` compares alone,
    declared once for both (models.md § 11.1): a case by its ID or a unique start of it; none, every
    case. Its second argument, after the study (api.md § 4.1)."""
    return Field(default=None, description="one case, by its ID or a unique start of it; default: every case",
                 json_schema_extra=ARGUMENT)


class ResultShowRequest(StudyRequest):
    """A study's results in one engine, for one machine: every case's, or one case's (models.md
    § 11.1). The study is its first argument (api.md § 4.1)."""

    engine: str | None = engine("the engine whose results to show", context="engine")
    case: str | None = case()
    machine: str | None = machine("the machine the stages were prepared for", doc="models.md § 11.1",
                                  context="machine")


RESULT_SHOW = Verb("result.show", ResultShowRequest, on_machine=False, effect="reads", manual="7-run-a-study.md")


class ResultCompareRequest(StudyRequest):
    """One study's two engines' solves compared, case by case, for one machine: every case's, or one
    case's (models.md § 11.1). The study is its first argument (api.md § 4.1); the engines, A then B,
    `--engine A --engine B`."""

    engine: list[str] | None = engine("the two engines to compare, A then B", pair=True)
    case: str | None = case()
    machine: str | None = machine("the machine the stages were prepared for", doc="models.md § 11.1",
                                  context="machine")


RESULT_COMPARE = Verb("result.compare", ResultCompareRequest, on_machine=False, effect="reads",
                      manual="7-run-a-study.md")
