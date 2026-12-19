"""`result show` and `result compare` (models.md §§ 10.1, 11.1): a study's observables in one
engine, and its solves in two engines compared case by case, read back from each case's observe
stage's newest finished run by the one reader of the one store (`persist.read_record`), on the one
typed model of a stored variable (`typed.StoredFile`) — one reader of a case's observe stages in an
engine, `readings`, which both share. Each outcome is data: each number read exactly by the one rule
of a number the store holds and converted by the one conversion between two units (`Units.between`;
core.md §§ 11, 12) — an observable's value in the unit models.md § 3 shows it in, a complex one
`[real, imaginary]`; a coordinate of an array in the unit it was declared in; the case's point, each
axis's value with its axis's unit — each a number beside its unit, or a name; its solve's outcomes
as its record holds them (`identity.outcomes`; models.md § 10.1), and whether its solve converged.
Only its report writes them, each number by the one writer of a number (`sentence.number_text`), the
outcomes by the one function that says them (`identity.outcomes_said`), each column named by data
(`view.column`) its help one of the operation's own lines. The fields both commands' rows hold are
each declared once, on a model the rows build on; the cases each shows are chosen by one selection,
`_cases`, every case or the one `CASE` names; and the table of the cases with no result yet is
written by one function, `_waiting`.

`result show`: for one case, a row for each observable, and an array as a table of its own, a column
for each coordinate along each dimension — a dimension's own, or each axis of a group stepping
together — and one for its value, the whole array; for every case, a row for each case, its point
and each observable a column named by it, an array said by the dimensions it lies over, with a next
step that shows it. `result compare`: each case's two solves paired by its ID, in the study's order —
for each observable, A's value and B's, A the engine named first, A − B, and |A − B| / max(|A|,
|B|), 0 where both are 0, a complex value's by its modulus, a count's difference whole; an array
point by point where both hold the same coordinates, its largest difference in size held with its
sign and its point — for one case every point kept, for every case a next step comparing it alone —
and named, never compared, where they differ; and each side's outcomes, whether its solve
converged, and its mesh: each group the parts' scripts read (the one static reader,
`scripts.groups_read`) with its elements as the engine's mesh report its observe run took holds
them, or, where that report does not read, the finding that says why. It judges nothing. Its
stages are found by the study's workflow graph in each engine, through the workflow's one public
way (`chosen.flowed`), the cases made once for every engine named, in the run folder of the machine
chosen as prep chooses it (`--machine`, `jobs.prepare.machine`): the stages that bring a part
reading the study, by the layout's reading relation, each output it gives read by the one reader,
and the solve each reads, the stage it takes from that gives the run-status record `stages.toml`
declares. A case the engine has not solved, or whose observe stage has not run, is named with its
stage's state, never shown empty or compared; one whose observables do not read with the finding
that says why, `unreadable`.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar, Iterable, Iterator, Literal, Mapping

from pydantic import Field

from femkit.core import persist, reports, states, text, view
from femkit.core.errors import UsageError
from femkit.core.issues import Issue
from femkit.core.operations import Context, Result, operation
from femkit.core.schema import Measure, Model
from femkit.core.sentence import number_text, say, stored
from femkit.definitions import catalogue
from femkit.definitions.stages import document
from femkit.engines.person import values as store
from femkit.engines.stages import documents
from femkit.models import cases, inputs, scripts
from femkit.models.observables import OBSERVED
from femkit.models.typed import INT, ONE, StoredFile
from femkit.projects.checking import Checking
from femkit.projects.door import Opened
from femkit.results.requests import RESULT_COMPARE, RESULT_SHOW, ResultCompareRequest, ResultShowRequest
from femkit.jobs import flow, prepare, runs, stages as stage_state
from femkit.jobs.requests import STUDY_FLOW
from femkit.jobs.writing import Placed
from femkit.workflow import chosen, identity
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


#: A number as a result holds it: a real one as itself, a complex one its real and imaginary parts.
Number = int | float | list[float]


class AxisValue(Model):
    """An axis's value as a case's point holds it, as data (models.md § 11.1): a number with the unit
    its axis is written in."""

    value: Number = Field(description="the number; a complex one its real and imaginary parts, `[real, imaginary]`")
    unit: str = Field(description="the unit it is in; `1` for a plain number")


# ------------------------------------------------------------------ the fields both commands' rows hold, each once

class OfCase(Model):
    """A row of one case (models.md § 11.1): the case, by its ID."""

    case: str = Field(description="the case, by its ID", json_schema_extra={"doc": "models.md § 5.3"})


class AtPoint(OfCase):
    """A row of one case at its point (models.md § 11.1): its axis values, as data."""

    point: dict[str, AxisValue | str] = Field(default_factory=dict, description="its axis values: each a number with "
                                             "the unit its axis is written in, or a name")


class OfObservable(Model):
    """A row of one observable (models.md § 11.1): its name, the unit its values are in, and, for an
    array, the dimensions it lies over."""

    observable: str = Field(default="", description="the observable, by its name")
    unit: str = Field(default="", description="the unit its values are in: the first of the study's display units of "
                                              "their dimension, else its SI unit", json_schema_extra={"doc": "models.md § 3"})
    dimensions: list[str] = Field(default_factory=list, description="for an array, the dimensions it lies over, in "
                                                                    "their order")


class OfArray(OfObservable):
    """An array observable's coordinates, each with the unit it was declared in (models.md § 11.1)."""

    units: dict[str, str] = Field(default_factory=dict, description="for an array, each of its coordinates, a column, "
                                  "in the dimensions' order, with the unit it was declared in: a dimension's own, or "
                                  "each axis of a group stepping together", json_schema_extra={"doc": "models.md § 11.1"})


class OfSolve(Model):
    """What a solve says beside its results (models.md §§ 9.1, 10.1): its outcomes, and whether it
    converged."""

    outcomes: identity.Outcomes = Field(default_factory=identity.Outcomes, description="what its solve's lines became, "
                                        "from its record", json_schema_extra={"doc": "translation.md § 5"})
    converged: str = Field(default="", description="whether its solve converged, as the engine says",
                           json_schema_extra={"doc": "models.md § 9.1"})


class Unread(Model):
    """Where a file a result reads does not read, the finding that says why (models.md § 13)."""

    finding: Issue | None = Field(default=None, description="where a file it reads does not read — a case's "
                                  "observables, a mesh report — the finding that says why",
                                  json_schema_extra={"doc": "models.md § 13"})


class NoResult(Unread):
    """A case with no result yet (models.md § 11.1): its observe stage's word and state."""

    shows: str = Field(default="", description="for a case with no result yet, its observe stage's word, as its "
                                               "card shows it", json_schema_extra={"doc": "web.md § 7.6"})
    state: str = Field(default="", description="for a case with no result yet, its observe stage's state")


class AtCoordinates(Model):
    """One point of an array, as data (models.md § 11.1): each of its coordinates — a dimension's
    own, or each axis of a group stepping together."""

    coordinates: dict[str, int | float | str] = Field(description="each of its coordinates, by its name: a number in "
                                                      "the unit it was declared in, or a name",
                                                      json_schema_extra={"doc": "models.md § 11.1",
                                                                         reports.COLUMN: "coordinate"})


class StudyResults(Result):
    """What `result show` and `result compare` both answer (models.md § 11.1): the project, the study,
    the case named alone, and the next steps."""

    project: str = Field(description="the project, by its path under the projects root")
    study: str = Field(description="the study, by its name")
    case: str | None = Field(default=None, description="the case alone, as you named it; none: every case",
                             json_schema_extra={"doc": "models.md § 11.1"})
    next: list[view.Action] = Field(default_factory=list, description="the next steps: each case holding an array, "
                                    "alone and whole; the study's stages in each engine")


# ------------------------------------------------------------------ result show (models.md § 11.1)

class ResultRow(NoResult, OfSolve, OfObservable, AtPoint):
    """One observable of one case, or a case with no result yet (models.md § 11.1)."""

    value: Number | None = Field(default=None, description="its value, a number in its unit, a complex one "
                                 "`[real, imaginary]`; for an array, the dimensions it lies over",
                                 json_schema_extra={"doc": "models.md § 11.1", reports.COLUMN: "observable"})


class ResultPoint(AtCoordinates):
    """One point of an array, as data (models.md § 11.1): its coordinates and its value."""

    value: Number = Field(description="the array's value at the point, a number in its unit, a complex one "
                                      "`[real, imaginary]`", json_schema_extra={"doc": "models.md § 11.1"})


class ResultArray(OfArray, OfCase):
    """One array-valued observable of one case, whole (models.md § 11.1)."""

    points: list[ResultPoint] = Field(default_factory=list, description="every point: its coordinates and its value")


class ResultShow(StudyResults):
    engine: str = Field(description="the engine whose results are shown")
    rows: list[ResultRow] = Field(default_factory=list, description="each observable of each case, or why a case has "
                                                                    "none yet")
    arrays: list[ResultArray] = Field(default_factory=list, description="for one case, each array observable whole, "
                                      "in a table of its own", json_schema_extra={"doc": "models.md § 11.1"})

    @property
    def report(self) -> view.Report:
        """For one case, a row for each of its observables; for every case, a row for each case,
        each observable a column named by it (models.md § 11.1); then each array whole, a column for
        each coordinate and one for its value; then each case with no result yet, with its stage's
        state, or the finding that says why its observables do not read — each number written by the
        one writer of a number, each outcome by the one function that says them."""
        shown = [r for r in self.rows if r.observable]
        waiting = [r for r in self.rows if not r.observable]
        blocks: list[Any] = [view.Text(text=reports.line(RESULT_SHOW, "results", study=self.study, engine=self.engine,
                                                         cases=say(text.count(len({r.case for r in shown}), "case"))))]
        if shown and self.case is not None:
            columns = ("case", "point", "observable", "value", "outcomes", "converged")
            blocks.append(view.Table.of(ResultRow, [{**self._cells(r), "observable": r.observable,
                                                     "value": _value(r)} for r in shown], *columns))
        elif shown:
            blocks.append(self._by_case(shown))
        for a in self.arrays:
            blocks.append(view.Text(text=reports.line(RESULT_SHOW, "array", observable=a.observable,
                                                      case=cases.short(a.case), over=a.dimensions)))
            columns = [view.column(ResultPoint, "coordinates", name=n, operation=RESULT_SHOW, unit=u)
                       for n, u in a.units.items()]
            blocks.append(view.Table.over(
                [*columns, view.column(ResultPoint, "value")],
                [{**{col.key: _number(p.coordinates[n], u) for col, (n, u) in zip(columns, a.units.items())},
                  "value": _number(p.value, a.unit)} for p in a.points]))
        if waiting:
            blocks.append(_waiting(waiting))
        if self.next:
            blocks.append(view.Next(label=reports.line(RESULT_SHOW, "more"), actions=self.next))
        return view.Report(blocks=blocks)

    def _cells(self, r: ResultRow) -> dict[str, Any]:
        """A row's case, point, outcomes and whether it converged, as its report hands them to its
        table's cells (`view.cell`)."""
        return {"case": cases.short(r.case), "point": _point(r.point),
                "outcomes": identity.outcomes_said(r.outcomes, self.engine), "converged": r.converged}

    def _by_case(self, rows: list[ResultRow]) -> view.Table:
        """Every case's observables (models.md § 11.1): a row for each case — its ID, its point, each
        observable's value in a column of its own, named by it, in the reading order, an array said by
        the dimensions it lies over — and its solve's outcomes and whether it converged."""
        observed = {n: view.column(ResultRow, "value", name=n, operation=RESULT_SHOW, unit=u)
                    for n, u in {r.observable: r.unit for r in rows}.items()}
        held: dict[str, dict[str, str]] = {}
        for r in rows:
            held.setdefault(r.case, self._cells(r))[observed[r.observable].key] = _value(r)
        return view.Table.over([view.column(ResultRow, "case"), view.column(ResultRow, "point"), *observed.values(),
                                view.column(ResultRow, "outcomes"), view.column(ResultRow, "converged")],
                               held.values())


def _number(value: Number | str, unit: str) -> str:
    """A number a result holds, by the one writer of a number, with its unit (core.md § 12): a complex
    one, held `[real, imaginary]`, as `1.5 - 0.25i V`; a name as itself."""
    if isinstance(value, str):
        return value
    return number_text(complex(*value) if isinstance(value, list) else value, unit)


def _value(r: ResultRow) -> Any:
    """A row's value as its report hands it to its cell (`view.cell`): a number in its unit; an
    array, the dimensions it lies over, its own line's sentence."""
    if r.dimensions:
        return reports.said(RESULT_SHOW, "over", dimensions=r.dimensions)
    return _number(r.value, r.unit) if r.value is not None else ""


def _waiting(rows: list[Any], *more: str) -> view.Table:
    """Each case with no result yet — not solved, its observe stage not run, or its observables not
    reading — as `result show` and `result compare` both say it, one table (models.md § 11.1): its
    ID, its point, ``more`` of its row's fields — `result compare`'s engine — its observe stage's word
    and state, and, where one does not read, the finding that says why, a column of its own. Each
    row a model holding a case at its point with no result (`AtPoint`, `NoResult`)."""
    found = any(r.finding for r in rows)
    return view.Table.of(type(rows[0]), [{"case": cases.short(r.case), "point": _point(r.point),
                                          **{k: getattr(r, k) for k in more}, "shows": r.shows, "state": r.state,
                                          **({"finding": _said(r)} if found else {})} for r in rows],
                         "case", "point", *more, "shows", "state", *(["finding"] if found else []))


def _said(r: Unread) -> Any:
    """A row's finding as its report hands it to its cell (`view.cell`): its sentence; none where it
    has none."""
    return r.finding.sentence if r.finding else None


def _point(point: dict[str, AxisValue | str]) -> str:
    """A case's point as every command says it (`cases.at_point`), each axis's value written by the
    one writer of a number with its axis's unit, a name as itself."""
    return cases.at_point({k: v if isinstance(v, str) else _number(v.value, v.unit) for k, v in point.items()})


def _axis_value(held: Any) -> AxisValue | str:
    """An axis's value as a case's point holds it, as data (models.md § 11.1): a number with the unit
    its axis is written in, `1` where it states none; a name as itself."""
    if isinstance(held, str):
        return held
    number = held.value if isinstance(held, Measure) else held
    return AxisValue(value=number if isinstance(number, int) else float(number),
                    unit=held.unit if isinstance(held, Measure) else ONE)


def _held(c, value: Any, attributes: dict[str, str], unit: str) -> Number:
    """A number the store holds, by its `attributes`, as a result holds it in ``unit``
    (`Units.between`), keeping its declared type: an `int`, a count in `1`, as the whole number it is
    (models.md § 3); a complex one its real and imaginary parts."""
    if attributes[store.DECLARED_TYPE] == INT:
        return int(stored(value))
    found = c.units.between(value, attributes[store.UNITS], unit)
    return [found.real, found.imag] if isinstance(found, complex) else found


def _shown_in(c, attributes: dict[str, str], display) -> tuple[str, str, str]:
    """A value's unit in the store, its `units`; the unit it was declared in; and the unit it shows in
    (models.md § 3, "Shown to a person"): the first of the study's display units that measures its
    dimension, else its canonical unit as `coherent` spells it from its declared unit."""
    held, declared = attributes[store.UNITS], attributes[store.DECLARED_UNIT]
    return held, declared, c.units.displayed(c.units.unit(declared).dimension, display, declared)


def _array(c, case_id: str, name: str, found: Observed, display) -> ResultArray:
    """An array-valued observable whole (models.md § 11.1), as data: each point's coordinates — along
    each dimension, by the store's one rule (`StoredFile.along`), its own, or each axis of a group
    stepping together, in the order `[together]` lists them — each a number in the unit it was
    declared in, or a name as itself; and its value, a number in the unit models.md § 3 shows it in;
    each column's unit beside it. Each number read and converted by `Units.between`."""
    variable = found.variables[name]
    _, _, unit = _shown_in(c, variable.attributes, display)
    columns: list[list[tuple[str, list]]] = []      # each dimension's columns: each coordinate with its values
    units: dict[str, str] = {}
    for along in found.along(name):
        columns.append([])
        for n in along:
            coordinate = found.variables[n].attributes
            units[n] = coordinate[store.DECLARED_UNIT]
            columns[-1].append((n, [v if isinstance(v, str) else c.units.between(v, coordinate[store.UNITS], units[n])
                                    for v in found.variables[n].values]))
    points = []
    for index in itertools.product(*(range(len(cs[0][1])) for cs in columns)):
        value: Any = variable.values
        for i in index:
            value = value[i]
        points.append(ResultPoint(coordinates={n: values[i] for cs, i in zip(columns, index) for n, values in cs},
                                  value=_held(c, value, variable.attributes, unit)))
    return ResultArray(case=case_id, observable=name, dimensions=variable.dimensions, units=units, unit=unit,
                       points=points)


def _cases(req: ResultShowRequest | ResultCompareRequest, made: list[cases.MadeCase]) -> list[cases.MadeCase]:
    """The cases a result holds, the one selection `result show` and `result compare` share (models.md
    § 11.1): every case the study makes now, in its order; or, where ``req`` names one, `CASE`, the
    cases whose ID starts with it — refused, `UsageError` · `no-such-case`, where none does."""
    named = [m for m in made if req.case is None or m.id.startswith(req.case)]
    if req.case is not None and not named:
        raise UsageError(say("no case of {study} has an ID starting {case}", study=req.study, case=req.case),
                         code="no-such-case", subject=req.case)
    return named


def _unreadable(stage: Made, file: Path, why: Any) -> Issue:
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
                held.append(found.value if found.reads else _unreadable(s, file, found.problem))
            yield Reading(case=m, stage=s, now=now, run=run, outcomes=o, converged=converged, held=tuple(held))


@operation(RESULT_SHOW, result=ResultShow)
def result_show(req: ResultShowRequest, ctx: Context) -> ResultShow:
    """Show a study's observables in one engine. Every case's, or one's with its arrays whole, in
    the study's display units, with whether it converged; a case with no result yet shows its
    state. Changes nothing but the record of an ended job."""
    opened, c, part, (derived,), _ = chosen.flowed(req, ctx, RESULT_SHOW)
    t = prepare.machine(req, ctx, opened, req.study, RESULT_SHOW)
    _, _, seen = flow.on_machine(ctx, c, derived, t)
    named = _cases(req, derived.made)
    rows: list[ResultRow] = []
    arrays: list[ResultArray] = []
    alone: dict[str, view.Action] = {}
    display = part.data.display
    for r in readings(ctx, opened, c, derived, seen, named):
        m = r.case
        point = {k: _axis_value(v) for k, v in m.point.items()}
        if r.run is None:
            rows.append(ResultRow(case=m.id, point=point, shows=r.now.word or "", state=r.now.state.value))
            continue
        for held in r.held:
            if isinstance(held, Issue):
                rows.append(ResultRow(case=m.id, point=point, finding=held))
                continue
            for name, variable in held.values_of().items():
                _, _, unit = _shown_in(c, variable.attributes, display)
                if variable.dimensions:
                    rows.append(ResultRow(case=m.id, point=point, observable=name, unit=unit,
                                          dimensions=variable.dimensions, outcomes=r.outcomes, converged=r.converged))
                    if req.case is not None:
                        arrays.append(_array(c, m.id, name, held, display))
                    else:
                        alone.setdefault(m.id, view.command(RESULT_SHOW, project=opened.project.name,
                                                            study=req.study, engine=req.engine, case=m.id,
                                                            machine=t.name))
                    continue
                rows.append(ResultRow(case=m.id, point=point, observable=name, unit=unit,
                                      value=_held(c, variable.values, variable.attributes, unit),
                                      outcomes=r.outcomes, converged=r.converged))
    return ResultShow(project=opened.project.name, study=req.study, engine=req.engine, case=req.case, rows=rows,
                      arrays=arrays,
                      next=[*alone.values(), view.command(STUDY_FLOW, project=opened.project.name, study=req.study,
                                                          engine=req.engine, machine=t.name)])


def _converged(ctx: Context, seen: states.Seen) -> flow.Converged:
    """Whether a solve's solver converged, from its newest run's run-status record, in the run
    layer's one word for it (`flow.Converged`); `not solved` where its newest run did not finish."""
    if not stage_state.finished(seen):
        return flow.NOT_SOLVED
    return flow.run_converged(ctx, seen.facts.newest) or flow.NOT_REPORTED


# ------------------------------------------------------------------ result compare (models.md § 11.1)

class Paired(Model):
    """A value compared in the two engines (models.md § 11.1): A's value and B's, A the engine named
    first, A − B and its relative size."""

    a: Number | None = Field(default=None, description="A's value, a number in its unit, a complex one `[real, "
                             "imaginary]`; A is the engine named first; none for an array, its points holding it",
                             json_schema_extra={"doc": "models.md § 11.1", reports.COLUMN: "engine"})
    b: Number | None = Field(default=None, description="B's value, a number in its unit, a complex one `[real, "
                             "imaginary]`; none for an array, its points holding it",
                             json_schema_extra={"doc": "models.md § 11.1", reports.COLUMN: "engine"})
    difference: Number | None = Field(default=None, description="A − B, in its unit, a count's a whole number; for an "
                                      "array, its largest difference")
    relative: float | None = Field(default=None, title="relative size", description="|A − B| / max(|A|, |B|), a "
                                   "complex value's by its modulus; 0 where both are 0",
                                   json_schema_extra={"doc": "models.md § 11.1"})


class OfEngine(Model):
    """A row of one of the two engines compared (models.md § 11.1)."""

    engine: str = Field(description="the engine, of the two compared")


class ComparedPoint(Paired, AtCoordinates):
    """One point of an array compared where both engines hold the same coordinates (models.md
    § 11.1): its coordinates, as `result show` holds them, and A's value there, B's, A − B and its
    relative size."""


class ComparedValue(Paired, OfArray, AtPoint):
    """One observable of one case, compared in the two engines (models.md § 11.1): A's value and B's,
    A − B and its relative size; for an array, its largest difference, and, for one case, every point
    — or, where the engines' coordinates differ, the array named, never compared."""

    points: list[ComparedPoint] = Field(default_factory=list, description="for an array compared for one case, every "
                                                                          "point")
    largest: ComparedPoint | None = Field(default=None, description="for an array compared, its point of the largest "
                                          "difference in size, held with its sign",
                                          json_schema_extra={"doc": "models.md § 11.1"})
    differs: bool = Field(default=False, description="for an array, whether the two engines hold it at different "
                                                     "coordinates: then it is named, never compared")


class ComparedSolve(Unread, OfSolve, OfEngine, OfCase):
    """One engine's solve of a compared case, beside the difference (models.md § 11.1): its outcomes,
    whether it converged and its mesh — or, where its mesh report does not read, the finding that
    says why. Its truncation is none until a study states one, and none is said as nothing."""

    mesh: dict[str, int] = Field(default_factory=dict, description="each group the parts' scripts read, with its "
                                 "elements as the engine's mesh report holds them",
                                 json_schema_extra={"doc": "models.md § 11.1", reports.COLUMN: "group"})


class NotCompared(NoResult, OfEngine, AtPoint):
    """A case one engine has not solved, or whose observe stage has not run there, named with that
    stage's state; or one whose observables do not read there, with the finding that says why
    (models.md §§ 10.1, 11.1, 13)."""


class ResultCompare(StudyResults):
    engines: tuple[str, str] = Field(description="the two engines compared, A then B, as named")
    values: list[ComparedValue] = Field(default_factory=list, description="each observable of each case both engines "
                                        "have solved, in the study's order",
                                        json_schema_extra={"doc": "models.md § 11.1"})
    solves: list[ComparedSolve] = Field(default_factory=list, description="each engine's solve of each case compared, "
                                        "A's then B's")
    named: list[NotCompared] = Field(default_factory=list, description="each case not compared, with the engine it "
                                     "has no result in and why", json_schema_extra={"doc": "models.md § 10.1"})

    @property
    def report(self) -> view.Report:
        """A row for each observable of each case compared — A's value and B's, each in a column named
        by its engine, A − B and its relative size, an array said by the dimensions it lies over, its
        largest difference in place of A − B, or that its coordinates differ; then each array compared,
        its largest difference and its point, and, for one case, the whole array, a column for each
        coordinate, then A, B and A − B; then each engine's solve of each case, with its outcomes,
        whether it converged and each group's elements, a column named by the group, or the finding
        that says why its mesh report does not read; then each case not compared, as `result show`
        says each case with no result yet (`_waiting`), with its engine (models.md § 11.1) — each
        number written by the one writer of a number, each outcome by the one function that says
        them."""
        a, b = self.engines
        compared = say(text.count(len({v.case for v in self.values}), "case"))
        blocks: list[Any] = [view.Text(text=reports.line(RESULT_COMPARE, "compared", study=self.study, a=a, b=b,
                                                         cases=compared))]
        if self.values:
            sides = [view.column(ComparedValue, side, name=e, operation=RESULT_COMPARE)
                     for side, e in (("a", a), ("b", b))]
            blocks.append(view.Table.over(
                [*(view.column(ComparedValue, k) for k in ("case", "point", "observable")), *sides,
                 view.column(ComparedValue, "difference"), view.column(ComparedValue, "relative")],
                [{"case": cases.short(v.case), "point": _point(v.point), "observable": v.observable,
                  sides[0].key: _side(v, v.a), sides[1].key: _side(v, v.b), **_apart(v)} for v in self.values]))
        for v in self.values:
            if v.largest is None:
                continue
            blocks.append(view.Text(text=reports.line(RESULT_COMPARE, "array", observable=v.observable,
                                                      case=cases.short(v.case), over=v.dimensions,
                                                      largest=_number(v.largest.difference, v.unit),
                                                      at=_at(v.largest, v.units))))
            if not v.points:
                continue
            columns = [view.column(ComparedPoint, "coordinates", name=n, operation=RESULT_COMPARE, unit=u)
                       for n, u in v.units.items()]
            sides = [view.column(ComparedPoint, side, name=e, operation=RESULT_COMPARE)
                     for side, e in (("a", a), ("b", b))]
            blocks.append(view.Table.over(
                [*columns, *sides, view.column(ComparedPoint, "difference")],
                [{**{col.key: _number(p.coordinates[n], u) for col, (n, u) in zip(columns, v.units.items())},
                  sides[0].key: _number(p.a, v.unit), sides[1].key: _number(p.b, v.unit),
                  "difference": _number(p.difference, v.unit)} for p in v.points]))
        if self.solves:
            groups = {g: view.column(ComparedSolve, "mesh", name=g, operation=RESULT_COMPARE)
                      for g in dict.fromkeys(g for s in self.solves for g in s.mesh)}
            found = any(s.finding for s in self.solves)
            blocks.append(view.Text(text=reports.line(RESULT_COMPARE, "solves")))
            blocks.append(view.Table.over(
                [*(view.column(ComparedSolve, k) for k in ("case", "engine", "outcomes", "converged")),
                 *groups.values(), *([view.column(ComparedSolve, "finding")] if found else [])],
                [{"case": cases.short(s.case), "engine": s.engine,
                  "outcomes": identity.outcomes_said(s.outcomes, s.engine), "converged": s.converged,
                  **{col.key: _number(s.mesh[g], ONE) for g, col in groups.items() if g in s.mesh},
                  **({"finding": _said(s)} if found else {})}
                 for s in self.solves]))
        if self.named:
            blocks.append(view.Text(text=reports.line(RESULT_COMPARE, "named")))
            blocks.append(_waiting(self.named, "engine"))
        if self.next:
            blocks.append(view.Next(label=reports.line(RESULT_SHOW, "more"), actions=self.next))
        return view.Report(blocks=blocks)


def _side(v: ComparedValue, value: Number | None) -> Any:
    """One engine's value of a compared row as its report hands it to its cell (`view.cell`): a number
    in its unit; an array, the dimensions it lies over, `result show`'s own line for it."""
    if v.dimensions:
        return reports.said(RESULT_SHOW, "over", dimensions=v.dimensions)
    return _number(value, v.unit) if value is not None else ""


def _apart(v: ComparedValue) -> dict[str, Any]:
    """A compared row's difference and relative size as its report hands them to their cells: a
    value's own; an array's largest difference; for an array whose coordinates differ, that they
    differ (models.md § 11.1)."""
    if v.differs:
        return {"difference": reports.said(RESULT_COMPARE, "differ"), "relative": ""}
    held = v.largest if v.dimensions else v
    if held is None or held.difference is None:
        return {"difference": "", "relative": ""}
    return {"difference": _number(held.difference, v.unit), "relative": _number(held.relative, ONE)}


def _at(p: ComparedPoint, units: dict[str, str]) -> str:
    """The point of an array's largest difference, as every command says a point (`cases.at_point`):
    each coordinate by the one writer of a number in the unit it was declared in, a name as itself."""
    return cases.at_point({n: _number(p.coordinates[n], u) for n, u in units.items()})


def _complex(n: Number) -> complex:
    """A number a result holds as Python's own, a complex one held `[real, imaginary]`."""
    return complex(*n) if isinstance(n, list) else n


def _minus(a: Number, b: Number) -> Number:
    """A − B, held as a result holds a number (models.md § 11.1): a complex one `[real, imaginary]`,
    where either is complex; two counts' a whole number."""
    if isinstance(a, list) or isinstance(b, list):
        d = _complex(a) - _complex(b)
        return [d.real, d.imag]
    return a - b


def _relative(a: Number, b: Number) -> float:
    """|A − B| / max(|A|, |B|), a complex value's by its modulus; 0 where A and B are both 0: they
    agree exactly (models.md § 11.1)."""
    largest = max(abs(_complex(a)), abs(_complex(b)))
    return abs(_complex(_minus(a, b))) / largest if largest else 0.0


def _compared(c: Checking, case_id: str, point: dict[str, AxisValue | str], pair: tuple[Reading, Reading],
              display, whole: bool) -> list[ComparedValue]:
    """Each observable of one case's two finished readings, A's then B's, compared (models.md § 11.1),
    in A's reading order: each value in the unit A's is shown in, read and converted as `result show`
    reads it (`_held`); an array by `result show`'s own reading of it whole (`_array`), compared point
    by point where both hold the same dimensions and coordinates, each in its declared unit — its
    largest difference the largest in size, the first where two are, and, ``whole`` — one case
    named — every point kept — else named, `differs`."""
    first, second = ({n: (h, v) for h in r.held if isinstance(h, Observed) for n, v in h.values_of().items()}
                     for r in pair)
    out: list[ComparedValue] = []
    for name, (found, variable) in first.items():
        _, _, unit = _shown_in(c, variable.attributes, display)
        other, theirs = second.get(name, (None, None))
        row = {"case": case_id, "point": point, "observable": name, "unit": unit}
        if variable.dimensions:
            mine = _array(c, case_id, name, found, display)
            held = _array(c, case_id, name, other, display) if other is not None else None
            if held is None or (held.dimensions, held.units, [p.coordinates for p in held.points]) != \
                    (mine.dimensions, mine.units, [p.coordinates for p in mine.points]):
                out.append(ComparedValue(**row, dimensions=variable.dimensions, differs=held is not None))
                continue
            points = [ComparedPoint(coordinates=p.coordinates, a=p.value, b=q.value,
                                    difference=_minus(p.value, q.value), relative=_relative(p.value, q.value))
                      for p, q in zip(mine.points, held.points)]
            out.append(ComparedValue(**row, dimensions=variable.dimensions, units=mine.units,
                                     points=points if whole else [],
                                     largest=max(points, key=lambda p: abs(_complex(p.difference)), default=None)))
            continue
        a = _held(c, variable.values, variable.attributes, unit)
        b = _held(c, theirs.values, theirs.attributes, unit) if theirs is not None else None
        out.append(ComparedValue(**row, a=a, b=b, **({"difference": _minus(a, b), "relative": _relative(a, b)}
                                                     if b is not None else {})))
    return out


def _mesh(ctx: Context, r: Reading, placed: Mapping[str, Placed], groups: list[str]
          ) -> tuple[dict[str, int], Issue | None]:
    """A side's mesh (models.md § 11.1): each of ``groups`` the engine's mesh report holds, with its
    elements there — the report the observe run of ``r`` took, the one its solve's run took, as the
    run's record of what it took names it (`runs.shared`), the share whose run lies in the folder of
    the stage its report comes from, the route's last mesh stage (`runs.came_from`), read by its one
    model; none where it takes none. Where that record does not read or names no report, or the
    report does not read or is not there, no mesh and the finding that says why, `unreadable`
    (models.md § 13) — never an empty mesh unsaid."""
    taken = r.stage.takes.get(inputs.REPORT)
    if not groups or taken is None or r.run is None:
        return {}, None
    source = placed[taken.source.address].folder.resolve()
    file = catalogue.artifacts(ctx)[taken.type].file
    record = runs.shared(ctx, r.run)
    if not record.reads:
        return {}, _unreadable(r.stage, runs.shared_file(ctx, r.run), record.problem)
    path = next((p for s in record.value.shares if s.file == file
                 for run, p in [runs.came_from(r.run, s)] if run.parent == source), None)
    if path is None:
        return {}, _unreadable(r.stage, runs.shared_file(ctx, r.run), say("it names no {file}", file=file))
    report = persist.read_record(path, document(documents.REPORT))
    if not report.reads:
        return {}, _unreadable(r.stage, path, report.problem)
    return {g: report.value.groups[g].elements for g in groups if g in report.value.groups}, None


@operation(RESULT_COMPARE, result=ResultCompare)
def result_compare(req: ResultCompareRequest, ctx: Context) -> ResultCompare:
    """Compare a study's solves in two engines, case by case: each value in both, their difference
    and its relative size, each solve's outcomes and mesh; one case with its arrays whole. Changes
    nothing but the record of an ended job."""
    opened, c, part, derived, _ = chosen.flowed(req, ctx, RESULT_COMPARE)
    t = prepare.machine(req, ctx, opened, req.study, RESULT_COMPARE)
    named_cases = _cases(req, derived[0].made)
    display = part.data.display
    placed: dict[str, Placed] = {}
    read: dict[str, dict[tuple[str, str], Reading]] = {}
    for d in derived:
        where, _, seen = flow.on_machine(ctx, c, d, t)
        placed |= where
        read[d.engine] = {(r.case.id, str(r.stage.part.address)): r
                          for r in readings(ctx, opened, c, d, seen, named_cases)}
    a, b = engines = (derived[0].engine, derived[1].engine)
    values: list[ComparedValue] = []
    solves: list[ComparedSolve] = []
    named: list[NotCompared] = []
    alone: dict[str, view.Action] = {}
    for m in named_cases:
        point = {k: _axis_value(v) for k, v in m.point.items()}
        compared: list[tuple[Reading, Reading]] = []
        for key, mine in read[a].items():
            if key[0] != m.id:
                continue
            pair = (mine, read[b][key])
            lacking = [NotCompared(case=m.id, point=point, engine=e, shows=r.now.word or "", state=r.now.state.value)
                       for e, r in zip(engines, pair) if r.run is None]
            lacking += [NotCompared(case=m.id, point=point, engine=e, finding=h)
                        for e, r in zip(engines, pair) for h in r.held if isinstance(h, Issue)]
            if lacking:
                named += lacking
                continue
            compared.append(pair)
            values += _compared(c, m.id, point, pair, display, whole=req.case is not None)
        if req.case is None and any(v.case == m.id and v.dimensions and not v.differs for v in values):
            alone[m.id] = view.command(RESULT_COMPARE, project=opened.project.name, study=req.study,
                                       engine=list(engines), case=m.id, machine=t.name)
        if compared:
            groups = list(dict.fromkeys(g for mine, _ in compared
                                        for g in scripts.groups_read(opened, mine.stage.part)))
            for e, r in zip(engines, compared[0]):
                mesh, finding = _mesh(ctx, r, placed, groups)
                solves.append(ComparedSolve(case=m.id, engine=e, outcomes=r.outcomes, converged=r.converged,
                                            mesh=mesh, finding=finding))
    return ResultCompare(project=opened.project.name, study=req.study, case=req.case, engines=engines,
                         values=values, solves=solves, named=named,
                         next=[*alone.values(), *(view.command(STUDY_FLOW, project=opened.project.name,
                                                               study=req.study, engine=e, machine=t.name)
                                                  for e in engines)])
