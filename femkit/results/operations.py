"""`result show` and `result compare` (models.md §§ 10.1, 11.1): a study's observables in one
engine, and its solves in two engines compared case by case, read back from each case's observe
stage's newest finished run by the one reader of a case's observe stages in an engine, which both
share, and two engines' readings paired by it (`readings`), the comparison itself the one function
of two files of the store (`compare.compare`). Each outcome is data: each number read exactly by the
one rule of a number the store holds and converted by the one conversion between two units
(`Units.between`; core.md §§ 11, 12) — an observable's value in the unit models.md § 3 shows it in, a complex one
`[real, imaginary]`; a coordinate of an array in the unit it was declared in; the case's point, each
axis's value with its axis's unit — each a number beside its unit, or a name; and whether its solve
converged. Only its report writes them, each number by the one writer of a number
(`sentence.number_text`), each column named by data (`view.column`) its help one of the operation's
own lines. The fields both commands' rows hold are
each declared once, on a model the rows build on; the cases each shows are chosen by one selection,
`_cases`, every case or the one `CASE` names; and the table of the observe stages that gave no
values is written by one function, `_waiting`.

`result show`: for one case, a row for each observable, and an array as a table of its own, a column
for each coordinate along each dimension — a dimension's own, or each axis of a group stepping
together — and one for its value, the whole array; for every case, a row for each case, its point
and each observable a column named by it, an array said by the dimensions it lies over, with a next
step that shows it. `result compare`: each case's two solves paired by its ID, in the study's order —
for each observable, A's value and B's, A the engine named first, A − B, and |A − B| / max(|A|,
|B|), 0 where both are 0, a complex value's by its modulus, a count's difference whole — A − B
exact, from the two numbers the store holds, converted into the shown unit once; an array point by
point where both hold the same coordinates, its largest difference in size held with its sign and
its point — for one case every point kept, for every case a next step comparing it alone — and
named, never compared, where they differ; and whether each side's solve converged, and its mesh: each group the parts' scripts read (the one static reader, `scripts.groups_read`)
with its elements as the engine's mesh report its observe run took holds them, or, where that report
does not read, the finding that says why. It judges nothing. Its stages are found by the study's
workflow graph in each engine, through the workflow's one public way (`chosen.flowed`), the cases
made once for every engine named, in the run folder of the machine chosen as prep chooses it
(`--machine`, `jobs.prepare.machine`). Each observe stage that gave no values — one not finished,
as when the engine has not solved its case — is a row of its own, naming its observables part, with
its state, never shown empty or compared; one whose observables do not read, with the finding that
says why, `unreadable`. In `result compare`, that part's observables are not compared for that
case, and every other part's are.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any, Mapping

from pydantic import Field

from femkit.core import actions, reports, view
from femkit.core.errors import UsageError
from femkit.core.issues import Issue
from femkit.core.operations import Context, Result, operation
from femkit.core.schema import Measure, Model, read_record
from femkit.core.sentence import count, number_text, say, stored
from femkit.definitions import catalogue
from femkit.definitions.stages import document
from femkit.programs import compare, documents, store
from femkit.models import cases, inputs, scripts
from femkit.models.typed import INT, ONE
from femkit.projects.checking import Checking
from femkit.results.readings import Observed, Reading, paired, readings, unreadable
from femkit.results.requests import RESULT_COMPARE, RESULT_SHOW, ResultCompareRequest, ResultShowRequest
from femkit.jobs import flow, prepare, runs
from femkit.jobs.requests import STUDY_FLOW
from femkit.jobs.writing import Placed
from femkit.workflow import chosen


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
    """What a solve says beside its results (models.md §§ 9.1, 10.1): whether it converged."""

    converged: str = Field(default="", description="whether its solve converged, as the engine says",
                           json_schema_extra={"doc": "models.md § 9.1"})


class Unread(Model):
    """Where a file a result reads does not read, the finding that says why (models.md § 13)."""

    finding: Issue | None = Field(default=None, description="where a file it reads does not read — a case's "
                                  "observables, a mesh report — the finding that says why",
                                  json_schema_extra={"doc": "models.md § 13"})


class NoResult(Unread):
    """An observe stage of a case that gave no values (models.md § 11.1): its observables part, and its
    word and state."""

    part: str = Field(default="", description="for an observe stage that gave no values, its observables part, by its "
                                              "address", json_schema_extra={"doc": "projects.md § 5"})
    shows: str = Field(default="", description="for an observe stage that gave no values, its word, as its card shows "
                                               "it", json_schema_extra={"doc": "web.md § 7.6"})
    state: str = Field(default="", description="for an observe stage that gave no values, its state")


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
    next: list[actions.Action] = Field(default_factory=list, description="the next steps: each case holding an array, "
                                       "alone and whole; the study's stages in each engine")


# ------------------------------------------------------------------ result show (models.md § 11.1)

class ResultRow(NoResult, OfSolve, OfObservable, AtPoint):
    """One observable of one case, or an observe stage of a case that gave no values (models.md § 11.1)."""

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
    rows: list[ResultRow] = Field(default_factory=list, description="each observable of each case, and each observe "
                                                                    "stage of a case that gave no values, and why")
    arrays: list[ResultArray] = Field(default_factory=list, description="for one case, each array observable whole, "
                                      "in a table of its own", json_schema_extra={"doc": "models.md § 11.1"})

    @property
    def report(self) -> view.Report:
        """For one case, a row for each of its observables; for every case, a row for each case,
        each observable a column named by it (models.md § 11.1); then each array whole, a column for
        each coordinate and one for its value; then each observe stage that gave no values, with its
        observables part and its state, or the finding that says why its observables do not read —
        each number written by the one writer of a number."""
        shown = [r for r in self.rows if r.observable]
        waiting = [r for r in self.rows if not r.observable]
        blocks: list[Any] = [view.Text(text=reports.line(RESULT_SHOW, "results", study=self.study, engine=self.engine,
                                                         cases=say(count(len({r.case for r in shown}), "case"))))]
        if shown and self.case is not None:
            columns = ("case", "point", "observable", "value", "converged")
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
        """A row's case, point and whether it converged, as its report hands them to its table's cells
        (`view.cell`)."""
        return {"case": cases.short(r.case), "point": _point(r.point), "converged": r.converged}

    def _by_case(self, rows: list[ResultRow]) -> view.Table:
        """Every case's observables (models.md § 11.1): a row for each case — its ID, its point, each
        observable's value in a column of its own, named by it, in the reading order, an array said by
        the dimensions it lies over — and whether its solve converged."""
        observed = {n: view.column(ResultRow, "value", name=n, operation=RESULT_SHOW, unit=u)
                    for n, u in {r.observable: r.unit for r in rows}.items()}
        held: dict[str, dict[str, str]] = {}
        for r in rows:
            held.setdefault(r.case, self._cells(r))[observed[r.observable].key] = _value(r)
        return view.Table.over([view.column(ResultRow, "case"), view.column(ResultRow, "point"), *observed.values(),
                                view.column(ResultRow, "converged")],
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
    """Each observe stage that gave no values — not finished, as when its case is not solved, or its
    observables not reading — a row of its own, as `result show` and `result compare` both say it,
    one table (models.md § 11.1): its case's ID, its point, ``more`` of its row's fields — `result
    compare`'s engine — its observables part, its word and state, and, where one does not read, the
    finding that says why, a column of its own. Each row a model holding a case at its point with no
    result (`AtPoint`, `NoResult`)."""
    found = any(r.finding for r in rows)
    return view.Table.of(type(rows[0]), [{"case": cases.short(r.case), "point": _point(r.point),
                                          **{k: getattr(r, k) for k in more}, "part": r.part, "shows": r.shows,
                                          "state": r.state, **({"finding": _said(r)} if found else {})} for r in rows],
                         "case", "point", *more, "part", "shows", "state", *(["finding"] if found else []))


def _gave_none(r: Reading) -> list[dict[str, Any]]:
    """The fields of each row an observe stage gives where it gave no values (models.md § 11.1), the
    one maker of them both commands' rows read (`NoResult`, `Unread`): its observables part, with its
    word and state where it has not finished; or, for each of its files whose observables do not read,
    the finding that says why. None where it gave values."""
    observables = str(r.stage.part.address)
    if r.run is None:
        return [{"part": observables, "shows": r.now.word or "", "state": r.now.state.value}]
    return [{"part": observables, "finding": h} for h in r.held if isinstance(h, Issue)]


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


def _held(c, value: Any, attributes: Mapping[str, str], unit: str, whole: bool | None = None) -> Number:
    """A number the store holds, by its `attributes` — or an exact one, A − B of two it holds
    (`compare.compare`) — as a result holds it in ``unit`` (`Units.between`, once), keeping its
    declared type: an `int`, a count in `1`, as the whole number it is (models.md § 3), ``whole``
    saying so of a difference; a complex one its real and imaginary parts."""
    if attributes[store.DECLARED_TYPE] == INT if whole is None else whole:
        return int(value if isinstance(value, Fraction) else stored(value))
    found = c.units.between(value, attributes[store.UNITS], unit)
    return [found.real, found.imag] if isinstance(found, complex) else found


def _shown_in(c, attributes: dict[str, str], display) -> tuple[str, str, str]:
    """A value's unit in the store, its `units`; the unit it was declared in; and the unit it shows in
    (models.md § 3, "Shown to a person"): the first of the study's display units that measures its
    dimension, else its canonical unit as `coherent` spells it from its declared unit."""
    held, declared = attributes[store.UNITS], attributes[store.DECLARED_UNIT]
    return held, declared, c.units.displayed(c.units.unit(declared).dimension, display, declared)


def _array(c, case_id: str, name: str, found: Observed, display) -> ResultArray:
    """An array-valued observable whole (models.md § 11.1), as data: each point, by the store's one walk
    (`store.points`), with its coordinates — along each dimension, by the store's one rule
    (`StoredFile.along`), its own, or each axis of a group stepping together, in the order `[together]`
    lists them — each a number in the unit it was declared in, or a name as itself (`_coordinates`);
    and its value, a number in the unit models.md § 3 shows it in; each column's unit beside it. Each
    number read and converted by `Units.between`."""
    variable = found.variables[name]
    _, _, unit = _shown_in(c, variable.attributes, display)
    along = [{n: found.variables[n].values for n in names} for names in found.along(name)]
    units = {n: found.variables[n].attributes[store.DECLARED_UNIT] for there in along for n in there}
    points = [ResultPoint(coordinates=_coordinates(c, found, at), value=_held(c, value, variable.attributes, unit))
              for at, value in store.points(variable.values, along)]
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


@operation(RESULT_SHOW, result=ResultShow)
def result_show(req: ResultShowRequest, ctx: Context) -> ResultShow:
    """Show a study's observables in one engine. Every case's, or one's with its arrays whole, in
    the study's display units, with whether it converged; each observables part of a case with no
    result yet shows its state. Changes nothing but the record of an ended job."""
    opened, c, part, (derived,), _ = chosen.flowed(req, ctx, RESULT_SHOW)
    t = prepare.machine(req, ctx, opened, req.study, RESULT_SHOW)
    _, _, seen = flow.on_machine(ctx, c, derived, t)
    named = _cases(req, derived.made)
    rows: list[ResultRow] = []
    arrays: list[ResultArray] = []
    alone: dict[str, actions.Action] = {}
    display = part.data.display
    for r in readings(ctx, opened, c, derived, seen, named):
        m = r.case
        point = {k: _axis_value(v) for k, v in m.point.items()}
        rows += [ResultRow(case=m.id, point=point, **f) for f in _gave_none(r)]
        for held in r.held:
            if isinstance(held, Issue):
                continue
            for name, variable in held.values_of().items():
                _, _, unit = _shown_in(c, variable.attributes, display)
                if variable.dimensions:
                    rows.append(ResultRow(case=m.id, point=point, observable=name, unit=unit,
                                          dimensions=variable.dimensions, converged=r.converged))
                    if req.case is not None:
                        arrays.append(_array(c, m.id, name, held, display))
                    else:
                        alone.setdefault(m.id, actions.command(RESULT_SHOW, project=opened.project.name,
                                                               study=req.study, engine=req.engine, case=m.id,
                                                               machine=t.name))
                    continue
                rows.append(ResultRow(case=m.id, point=point, observable=name, unit=unit,
                                      value=_held(c, variable.values, variable.attributes, unit),
                                      converged=r.converged))
    return ResultShow(project=opened.project.name, study=req.study, engine=req.engine, case=req.case, rows=rows,
                      arrays=arrays,
                      next=[*alone.values(), actions.command(STUDY_FLOW, project=opened.project.name, study=req.study,
                                                             engine=req.engine, machine=t.name)])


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
    """One engine's solve of a compared case, beside the difference (models.md § 11.1): whether it
    converged and its mesh — or, where its mesh report does not read, the finding that says why. Its truncation is none until a study states one, and none is said as nothing."""

    mesh: dict[str, int] = Field(default_factory=dict, description="each group the parts' scripts read, with its "
                                 "elements as the engine's mesh report holds them",
                                 json_schema_extra={"doc": "models.md § 11.1", reports.COLUMN: "group"})


class NotCompared(NoResult, OfEngine, AtPoint):
    """An observe stage of a case that gave no values in one engine — not finished there, as when the
    engine has not solved the case — named with its observables part and its state; or one whose
    observables do not read there, with the finding that says why (models.md §§ 10.1, 11.1, 13)."""


class ResultCompare(StudyResults):
    engines: tuple[str, str] = Field(description="the two engines compared, A then B, as named")
    values: list[ComparedValue] = Field(default_factory=list, description="each observable of each case both engines "
                                        "have solved, in the study's order",
                                        json_schema_extra={"doc": "models.md § 11.1"})
    solves: list[ComparedSolve] = Field(default_factory=list, description="each engine's solve of each case compared, "
                                        "A's then B's")
    named: list[NotCompared] = Field(default_factory=list, description="each observe stage that gave no values, with "
                                     "its engine, its observables part and why: its part's observables are not "
                                     "compared for its case", json_schema_extra={"doc": "models.md § 11.1"})

    @property
    def report(self) -> view.Report:
        """A row for each observable of each case compared — A's value and B's, each in a column named
        by its engine, A − B and its relative size, an array said by the dimensions it lies over, its
        largest difference in place of A − B, or that its coordinates differ; then each array compared,
        its largest difference and its point, and, for one case, the whole array, a column for each
        coordinate, then A, B and A − B; then each engine's solve of each case, with whether it
        converged and each group's elements, a column named by the group, or the finding that says
        why its mesh report does not read; then each observe stage that gave no values, as `result show`
        says each (`_waiting`), with its engine (models.md § 11.1) — each number written by the one
        writer of a number."""
        a, b = self.engines
        compared = say(count(len({v.case for v in self.values}), "case"))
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
                [*(view.column(ComparedSolve, k) for k in ("case", "engine", "converged")),
                 *groups.values(), *([view.column(ComparedSolve, "finding")] if found else [])],
                [{"case": cases.short(s.case), "engine": s.engine,
                  "converged": s.converged,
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


def _compared(c: Checking, case_id: str, point: dict[str, AxisValue | str], pair: tuple[Reading, Reading],
              display, whole: bool) -> list[ComparedValue]:
    """Each observable of one case's two finished readings, A's then B's, compared (models.md § 11.1),
    in A's reading order: each file's contents, as the store's reader gives them, handed to the one
    comparison (`compare.compare`), and what it gives held as `result show` holds a value (`_held`) —
    A, B and A − B each converted once into the unit A's is shown in, A − B from the two numbers the
    store holds, exactly; an array compared point by point where both hold the same dimensions and
    coordinates, each coordinate in its declared unit, its largest difference the largest in size,
    the first where two are, and, ``whole`` — one case named — every point kept; one whose dimensions
    or coordinates differ named, `differs`. A value only B holds is none of A's observables, and no
    row."""
    out: list[ComparedValue] = []
    for mine, theirs in zip(*(r.held for r in pair)):
        given = [mine.model_dump(by_alias=True), theirs.model_dump(by_alias=True)]
        for found in compare.compare(*given):
            if found.name not in mine.variables:
                continue
            variable = mine.variables[found.name]
            other = theirs.variables.get(found.name)
            _, _, unit = _shown_in(c, variable.attributes, display)
            row = {"case": case_id, "point": point, "observable": found.name, "unit": unit}
            if isinstance(found, compare.Mismatch):
                if variable.dimensions:
                    out.append(ComparedValue(**row, dimensions=variable.dimensions, differs=other is not None))
                else:
                    out.append(ComparedValue(**row, a=_held(c, variable.values, variable.attributes, unit),
                                             b=_held(c, other.values, other.attributes, unit)
                                             if other is not None and not other.dimensions else None))
                continue
            counted = all(v.attributes[store.DECLARED_TYPE] == INT for v in (variable, other))
            if found.value is not None:
                out.append(ComparedValue(**row, **_paired(c, found.value, variable, other, unit, counted)))
                continue
            units = {n: mine.variables[n].attributes[store.DECLARED_UNIT] for along in mine.along(found.name)
                     for n in along}
            points = [ComparedPoint(coordinates=_coordinates(c, mine, p.coordinates),
                                    **_paired(c, p, variable, other, unit, counted)) for p in found.points]
            largest = found.points.index(found.largest) if found.largest is not None else None
            out.append(ComparedValue(**row, dimensions=variable.dimensions, units=units,
                                     points=points if whole else [],
                                     largest=points[largest] if largest is not None else None))
    return out


def _paired(c: Checking, d: compare.Difference, mine: Any, theirs: Any, unit: str, counted: bool) -> dict[str, Any]:
    """One number compared, as a result holds it (models.md § 11.1): A's and B's, each by its own
    attributes, and A − B, exact, each converted once into ``unit`` (`_held`), a count's difference a
    whole number where both are counts; and the relative size."""
    return {"a": _held(c, d.a, mine.attributes, unit), "b": _held(c, d.b, theirs.attributes, unit),
            "difference": _held(c, d.difference, mine.attributes, unit, whole=counted),
            "relative": float(d.relative)}


def _coordinates(c: Checking, found: Observed, held: Mapping[str, Any]) -> dict[str, Any]:
    """A point's coordinates as `result show` holds them (`_array`): each a number in the unit it was
    declared in (`Units.between`), or a name as itself."""
    return {n: v if isinstance(v, str) else c.units.between(v, found.variables[n].attributes[store.UNITS],
                                                            found.variables[n].attributes[store.DECLARED_UNIT])
            for n, v in held.items()}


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
        return {}, unreadable(r.stage, runs.shared_file(ctx, r.run), record.problem)
    path = next((p for s in record.value.shares if s.file == file
                 for run, p in [runs.came_from(r.run, s)] if run.parent == source), None)
    if path is None:
        return {}, unreadable(r.stage, runs.shared_file(ctx, r.run), say("it names no {file}", file=file))
    report = read_record(path, document(documents.REPORT))
    if not report.reads:
        return {}, unreadable(r.stage, path, report.problem)
    return {g: report.value.groups[g].elements for g in groups if g in report.value.groups}, None


@operation(RESULT_COMPARE, result=ResultCompare)
def result_compare(req: ResultCompareRequest, ctx: Context) -> ResultCompare:
    """Compare a study's solves in two engines, case by case: each value in both, their difference
    and its relative size, whether each solve converged and its mesh; one case with its arrays whole. Changes
    nothing but the record of an ended job."""
    opened, c, part, derived, _ = chosen.flowed(req, ctx, RESULT_COMPARE)
    t = prepare.machine(req, ctx, opened, req.study, RESULT_COMPARE)
    named_cases = _cases(req, derived[0].made)
    display = part.data.display
    both = paired(ctx, opened, c, derived, t, named_cases)
    engines = (derived[0].engine, derived[1].engine)
    values: list[ComparedValue] = []
    solves: list[ComparedSolve] = []
    named: list[NotCompared] = []
    alone: dict[str, actions.Action] = {}
    for m in named_cases:
        point = {k: _axis_value(v) for k, v in m.point.items()}
        compared: list[tuple[Reading, Reading]] = []
        for pair in both.cases[m.id]:
            lacking = [NotCompared(case=m.id, point=point, engine=e, **f) for e, r in zip(engines, pair)
                       for f in _gave_none(r)]
            if lacking:
                named += lacking
                continue
            compared.append(pair)
            values += _compared(c, m.id, point, pair, display, whole=req.case is not None)
        if req.case is None and any(v.case == m.id and v.dimensions and not v.differs for v in values):
            alone[m.id] = actions.command(RESULT_COMPARE, project=opened.project.name, study=req.study,
                                          engine=list(engines), case=m.id, machine=t.name)
        if compared:
            groups = list(dict.fromkeys(g for mine, _ in compared
                                        for g in scripts.groups_read(opened, mine.stage.part)))
            for e, r in zip(engines, compared[0]):
                mesh, finding = _mesh(ctx, r, both.placed, groups)
                solves.append(ComparedSolve(case=m.id, engine=e, converged=r.converged,
                                            mesh=mesh, finding=finding))
    return ResultCompare(project=opened.project.name, study=req.study, case=req.case, engines=engines,
                         values=values, solves=solves, named=named,
                         next=[*alone.values(), *(actions.command(STUDY_FLOW, project=opened.project.name,
                                                                  study=req.study, engine=e, machine=t.name)
                                                  for e in engines)])
