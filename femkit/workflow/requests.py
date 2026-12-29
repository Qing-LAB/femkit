"""The workflow domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code. The commands that
read a study's run facts — `study prep`, `study flow`, `case show` — are the run
layer's, `femkit/jobs/requests.py`."""

from __future__ import annotations

from femkit.core.actions import Verb
from femkit.projects.requests import ProjectRequest


# ------------------------------------------------------------------ the operations these requests are for

CASE_LIST = Verb("case.list", ProjectRequest, on_machine=False, effect="reads", manual="5-studies-and-cases.md")
