"""What the domains above the jobs domain hand it at femkit's start (framework.md § 5; api.md § 6;
jobs.md § 1.1), in one declared shape, `HandDown`, as a part module's `Registration` is: each module
of the registry's `HANDING` declares its `HANDS`, filled only with what it has —

- `makers`: each maker's next steps, a `MakerSteps` — the operation that writes launch folders,
  `study prep`, the workflow's; `formulation verify`, the results domain's — keyed by the operation
  a launch folder's `maker.json` names, so `job launch`, `job status`, `job list` and a `done`
  launch folder end with the steps its maker gives now (`folders.after`), read from the states of
  what the job made, the jobs domain importing no maker and no launch folder storing an answer;
- `places`: what a launch folder's own place gives the action its `maker.json` holds without its
  project — the project it lies in, found through the door (`FolderPlace`), the `projects` domain's — so a
  project renamed, removed and restored, or a demo replaced, keeps its jobs' next steps;
- `setup`: the step a machine's setup ends with, `project demos`, the `projects` domain's, which
  `env bootstrap` ends with (envs.md § 7.3).

The registry hands every module's at once (`provide`), each time one is registered; this module
holds them, the jobs domain's one place for what it is handed.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable

from femkit.core import view
from femkit.core.operations import Context


@dataclass(frozen=True)
class MakerSteps:
    """One maker's next steps, as its module's `HANDS` declares them: the operation a launch
    folder's `maker.json` names, by its registered name, and its one function of next steps —
    given the context and the action `maker.json` holds, the steps that follow the job now."""

    operation: str
    steps: Callable[[Context, view.Action], list[view.Action]]


@dataclass(frozen=True)
class FolderPlace:
    """What a folder's own place gives a request, as the domain that knows where it lies declares it
    in its module's `HANDS`: given the context and a folder, the values its place names — the
    project a launch folder lies in, by its name — none where it lies in none (jobs.md § 1.1)."""

    values: Callable[[Context, Path], dict[str, Any]]


@dataclass(frozen=True)
class HandDown:
    """What one module hands the jobs domain at femkit's start (api.md § 6) — one shape, which a
    module of the registry's `HANDING` declares as `HANDS`, filled only with what it has: its makers'
    next steps (`makers`), what a launch folder's place gives its maker's action (`places`), and the
    step a machine's setup ends with (`setup`)."""

    makers: tuple[MakerSteps, ...] = ()
    places: tuple[FolderPlace, ...] = ()
    setup: tuple[view.Action, ...] = ()


#: Everything the jobs domain was handed, every module's together, as femkit's start handed it.
_HANDED: list[HandDown] = [HandDown()]


def provide(handed: Iterable[HandDown]) -> None:
    """Hand the jobs domain what every module hands it, together (api.md § 6), replacing what was
    handed before. Two makers of one operation, or two places, are a defect."""
    makers: dict[str, MakerSteps] = {}
    places: list[FolderPlace] = []
    setup: list[view.Action] = []
    for hands in handed:
        for m in hands.makers:
            if m.operation in makers:
                raise RuntimeError(f"the operation {m.operation!r} has two makers of launch folders")
            makers[m.operation] = m
        places += hands.places
        setup += hands.setup
    if len(places) > 1:
        raise RuntimeError(f"{len(places)} domains say where a folder lies, not one")
    _HANDED[:] = [HandDown(tuple(makers.values()), tuple(places), tuple(setup))]


def steps_of(operation: str) -> MakerSteps | None:
    """The next steps of the maker of ``operation``, as femkit's start handed them; none where no
    maker writes launch folders by it."""
    return next((m for m in _HANDED[0].makers if m.operation == operation), None)


def place() -> FolderPlace | None:
    """What a launch folder's own place gives its maker's action — the project it lies in — as
    femkit's start handed it; none before it."""
    return next(iter(_HANDED[0].places), None)


def setup() -> list[view.Action]:
    """The step a machine's setup ends with — `project demos` — as femkit's start handed it
    (envs.md § 7.3); none before it."""
    return list(_HANDED[0].setup)
