"""Each maker's next steps (framework.md § 5; api.md § 6; jobs.md § 1.1): the operation that writes
launch folders — `study prep`, the workflow's; `formulation verify`, the results domain's — states
its one function of next steps in its module's `MAKERS`, each a `MakerSteps`, which femkit's start
hands here (`provide`, from the registry), keyed by the operation a launch folder's `maker.json`
names. So `job launch`, `job status`, `job list` and a `done` launch folder end with the steps its
maker gives now (`after`), read from the states of what the job made, the jobs domain importing no
maker and no launch folder storing an answer. A maker's refusal is said, a warning carrying its
code, subject and steps, never swallowed into no steps.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from femkit.core import view
from femkit.core.errors import Refusal
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.jobs import folders


@dataclass(frozen=True)
class MakerSteps:
    """One maker's next steps, as its module's `MAKERS` declares them: the operation a launch
    folder's `maker.json` names, by its registered name, and its one function of next steps —
    given the context and the action `maker.json` holds, the steps that follow the job now."""

    operation: str
    steps: Callable[[Context, view.Action], list[view.Action]]


#: Each maker's next steps, by its operation's name, as femkit's start handed them (`provide`).
_MAKERS: dict[str, MakerSteps] = {}


def provide(makers: Iterable[MakerSteps]) -> None:
    """Hand the jobs domain every maker's next steps, at femkit's start (api.md § 6); providing
    them again replaces them. Two of one operation are a defect."""
    found: dict[str, MakerSteps] = {}
    for m in makers:
        if m.operation in found:
            raise RuntimeError(f"the operation {m.operation!r} has two makers of launch folders")
        found[m.operation] = m
    _MAKERS.clear()
    _MAKERS.update(found)


def after(ctx: Context, folder: Path) -> tuple[list[view.Action], list[Issue]]:
    """A launch folder's next steps at its job's end (jobs.md § 1.1): those its maker gives now —
    the maker of the operation its `maker.json` names — and, where the maker refuses, that refusal
    as a warning, its code, subject and steps kept; none where `maker.json` names no operation
    with a maker, or does not read — `job status` says so (`maker-unknown`)."""
    action = folders.maker(ctx, folder).action
    m = _MAKERS.get(action.call.operation) if action is not None and action.call is not None else None
    if m is None:
        return [], []
    try:
        return m.steps(ctx, action), []
    except Refusal as exc:
        return [], [Issue.of(exc, "warning", f"what follows the job of {folder} cannot be said now: {exc}")]
