"""The reading of a case's observables, `result show`'s and `result compare`'s one reader (models.md
§§ 10.1, 11.1), and the pairing of two engines' readings of a study's cases, `result compare`'s: what
the results' operations stand on, below them, so the operations module serves the surfaces alone
(framework.md § 5).

A case's observables are its observe stage's newest finished run's file, `observables.nc`, read by
the one reader of the one store (`persist.read_record`) on the one typed model of a stored variable
(`typed.StoredFile`), `Observed`. Each observe stage of a case is found by the study's workflow graph
in an engine: the stages that bring a part reading the study, by the layout's reading relation, each
output it gives read by the one reader, and the solve each reads, the stage it takes from that gives
the run-status record `stages.toml` declares — its outcomes as its record holds them
(`identity.outcomes`) and whether it converged, in the run layer's one word for it. A stage not
finished is held with its state alone; a file that does not read, with the finding that says why,
`unreadable` (models.md § 13). Two engines' readings are paired by the case's ID and the part, in the
first engine's order: one study, one case, two engines' solves, never two studies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar, Iterable, Iterator, Literal, Mapping, Sequence

from pydantic import Field

from femkit.core import persist, states
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import Model
from femkit.core.sentence import say
from femkit.definitions import catalogue
from femkit.jobs import flow, prepare, stages as stage_state
from femkit.jobs.writing import Placed
from femkit.models import cases
from femkit.models.observables import OBSERVED
from femkit.models.typed import StoredFile
from femkit.projects.checking import Checking
from femkit.projects.door import Opened
from femkit.workflow import identity
from femkit.workflow.graph import Derived, Made


class ObservedAttributes(Model):
    """What a case's observables' file says of itself (models.md §§ 3, 10.1): its shape and its
    provenance."""

    schema_: Literal[OBSERVED] = Field(alias="schema", description="the shape of the file",
                                             json_schema_extra={"doc": "models.md § 2"})
    study: str = Field(description="the study")
    point: str = Field(description="the case's point: its values of the axes that make cases, never its ID")
    engine: str = Field(description="the engine whose solve it reads")
    part: str = Field(description="the observables part, by its address")
    script_sha256: str = Field(description="the SHA-256 of the part's `observe.py`, the script that computed it")


class Observed(StoredFile):
    """`observables.nc`, a case's observables, read by the one reader on the one typed model of a
    stored variable (models.md §§ 3, 10.1): each observable, and each coordinate of the dimensions it
    lies over, by its name — every dimension of an observable with a coordinate along it."""

    EVERY_DIMENSION: ClassVar[bool] = True

    attributes: ObservedAttributes


def unreadable(stage: Made, file: Path, why: Any) -> Issue:
    """The finding that a file a result reads does not read, `unreadable`, at the observe stage that
    read it (models.md § 13): the file, and why — its reader's reason, ``why``; none where it is not
    there."""
    return Issue(severity="warning", code="unreadable", subject=str(stage.address),
                 sentence=say("{file} does not read: {why}", file=file, why=why or say("it is not there")))


@dataclass(frozen=True)
class Reading:
    """One observe stage of one case in one engine, as the one reader reads it (models.md § 11.1):
    what `result show` shows and `result compare` pairs. The case; its stage; how it is seen; for a
    finished one, its newest run, its solve's outcomes as its record holds them, whether its solve
    converged, and each output it gives, read by the one reader on its typed model — or, where one
    does not read, the finding that says why, `unreadable` (models.md § 13)."""

    case: cases.MadeCase
    stage: Made
    now: states.Seen
    run: Path | None = None
    outcomes: identity.Outcomes = field(default_factory=identity.Outcomes)
    converged: str = ""
    held: tuple[Observed | Issue, ...] = ()


def readings(ctx: Context, opened: Opened, c: Checking, derived: Derived, seen: Mapping[str, states.Seen],
             named: Iterable[cases.MadeCase]) -> Iterator[Reading]:
    """Each observe stage of each case of ``named``, in their order, each case's in the order its
    parts read the study, in ``derived``'s engine, each seen as ``seen`` holds it: the stages that bring
    a part reading the study, by the layout's reading relation — `result show`'s and `result
    compare`'s one reader (module docstring)."""
    artifacts, status = catalogue.artifacts(ctx), catalogue.stages(ctx).status
    reading = {k for k, kind in opened.layout.kinds.items() if kind.reads is not None}
    for m in named:
        observes = [s for s in derived.stages.values() if s.case_id == m.id and s.part is not None
                    and s.part.address.kind in reading]
        for s in observes:
            now = seen[s.address]
            if not stage_state.finished(now):
                yield Reading(case=m, stage=s, now=now)
                continue
            run = now.facts.newest.run
            solve = next((i.source for i in s.takes.values() if status in i.source.gives.values()), None)
            converged = _converged(ctx, seen[solve.address]) if solve is not None else flow.NOT_REPORTED
            o = identity.outcomes(solve.record, c.engines[derived.engine]) if solve is not None else identity.Outcomes()
            held: list[Observed | Issue] = []
            for ty in s.gives.values():
                file = run / artifacts[ty].file
                found = persist.read_record(file, Observed)
                held.append(found.value if found.reads else unreadable(s, file, found.problem))
            yield Reading(case=m, stage=s, now=now, run=run, outcomes=o, converged=converged, held=tuple(held))


def _converged(ctx: Context, seen: states.Seen) -> flow.Converged:
    """Whether a solve's solver converged, from its newest run's run-status record, in the run
    layer's one word for it (`flow.Converged`); `not solved` where its newest run did not finish."""
    if not stage_state.finished(seen):
        return flow.NOT_SOLVED
    return flow.run_converged(ctx, seen.facts.newest) or flow.NOT_REPORTED


@dataclass(frozen=True)
class Paired:
    """Two engines' readings of a study's cases, paired (models.md § 11.1): where each stage of
    either lies in the machine's run folder, by its address; and, for each case by its ID, each of its
    observe stages read in A, the engine named first, beside the same stage read in B, in A's order."""

    placed: Mapping[str, Placed]
    cases: Mapping[str, list[tuple[Reading, Reading]]]


def paired(ctx: Context, opened: Opened, c: Checking, derived: Sequence[Derived], t: prepare.ChosenMachine,
           named: Sequence[cases.MadeCase]) -> Paired:
    """The cases ``named``, each read in the two engines of ``derived``, A's then B's, on the machine
    ``t`` (`flow.on_machine`), and paired by the case's ID and the part each stage brings (module
    docstring)."""
    placed: dict[str, Placed] = {}
    read: list[dict[tuple[str, str], Reading]] = []
    for d in derived:
        where, _, seen = flow.on_machine(ctx, c, d, t)
        placed |= where
        read.append({(r.case.id, str(r.stage.part.address)): r for r in readings(ctx, opened, c, d, seen, named)})
    a, b = read
    return Paired(placed=placed, cases={m.id: [(mine, b[key]) for key, mine in a.items() if key[0] == m.id]
                                        for m in named})
