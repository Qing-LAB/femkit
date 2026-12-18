"""`result show` (models.md §§ 10.1, 11.1): a study's observables in one engine, read back from each
case's observe stage's newest finished run by the one reader of the one store
(`persist.read_record`), on the one typed model of a stored variable (`typed.StoredFile`). Its
outcome is data: each number read exactly by the one rule of a number the store holds and converted
by the one conversion between two units (`Units.between`; core.md §§ 11, 12) — an observable's value
in the unit models.md § 3 shows it in, a complex one `[real, imaginary]`; a coordinate of an array
in the unit it was declared in; the case's point, each axis's value with its axis's unit — each a
number beside its unit, or a name; its solve's outcomes as its record holds them
(`identity.outcomes`; models.md § 10.1), and whether its solve converged. Only its report writes
them, each number by the one writer of a number (`sentence.number_text`), the outcomes by the one
function that says them (`identity.outcomes_said`): for one case, a row for each observable, and an
array as a table of its own, a column for each coordinate along each dimension — a dimension's own,
or each axis of a group stepping together — each named by data (`view.column`), and one for its
value, the whole array; for every case, a row for each case, its point and each observable a column
named by it, an array said by the dimensions it lies over, with a next step that shows it. Its
stages are found by the study's workflow graph in the engine, through the workflow's one public way
(`chosen.flowed`), in the run folder of the machine chosen as prep chooses it (`--machine`,
`jobs.prepare.machine`): the stages that bring a part reading the study, by the layout's reading
relation, each output it gives read by the one reader, and the solve each reads, the stage it takes
from that gives the run-status record `stages.toml` declares. A case the engine has not solved, or
whose observe stage has not run, is named with its stage's state, never shown empty; one whose
observables do not read with the finding that says why, `unreadable`.
"""

from __future__ import annotations

import itertools
from typing import Any, ClassVar, Literal

from pydantic import Field

from femkit.core import persist, reports, states, text, view
from femkit.core.errors import UsageError
from femkit.core.issues import Issue
from femkit.core.operations import Context, Result, operation
from femkit.core.schema import Measure, Model
from femkit.core.sentence import number_text, say, stored
from femkit.definitions import catalogue
from femkit.engines.person import values as store
from femkit.models import cases
from femkit.models.observables import OBSERVED
from femkit.models.typed import INT, ONE, StoredFile
from femkit.results.requests import RESULT_SHOW, ResultShowRequest
from femkit.jobs import flow, prepare, stages as stage_state
from femkit.jobs.requests import STUDY_FLOW
from femkit.workflow import chosen, identity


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


class ResultRow(Model):
    case: str = Field(description="the case, by its ID", json_schema_extra={"doc": "models.md § 5.3"})
    point: dict[str, AxisValue | str] = Field(default_factory=dict, description="its axis values: each a number with "
                                             "the unit its axis is written in, or a name")
    observable: str = Field(default="", description="the observable, by its name")
    value: Number | None = Field(default=None, description="its value, a number in its unit, a complex one "
                                 "`[real, imaginary]`; for an array, the dimensions it lies over",
                                 json_schema_extra={"doc": "models.md § 11.1", reports.COLUMN: "observable"})
    unit: str = Field(default="", description="the unit its value is in: the first of the study's display units of "
                                              "its dimension, else its SI unit", json_schema_extra={"doc": "models.md § 3"})
    dimensions: list[str] = Field(default_factory=list, description="for an array, the dimensions it lies over, in "
                                                                    "their order")
    outcomes: identity.Outcomes = Field(default_factory=identity.Outcomes, description="what its solve's lines became, "
                                        "from its record", json_schema_extra={"doc": "translation.md § 5"})
    converged: str = Field(default="", description="whether its solve converged, as the engine says",
                           json_schema_extra={"doc": "models.md § 9.1"})
    shows: str = Field(default="", description="for a case with no result yet, its observe stage's word, as its "
                                               "card shows it", json_schema_extra={"doc": "web.md § 7.6"})
    state: str = Field(default="", description="for a case with no result yet, its observe stage's state")
    finding: Issue | None = Field(default=None, description="for a case whose observables do not read, the finding "
                                                            "that says why", json_schema_extra={"doc": "models.md § 13"})


class ResultPoint(Model):
    """One point of an array, as data (models.md § 11.1): each of its coordinates — a dimension's
    own, or each axis of a group stepping together — and its value."""

    coordinates: dict[str, int | float | str] = Field(description="each of its coordinates, by its name: a number in "
                                                      "the unit it was declared in, or a name",
                                                      json_schema_extra={"doc": "models.md § 11.1",
                                                                         reports.COLUMN: "coordinate"})
    value: Number = Field(description="the array's value at the point, a number in its unit, a complex one "
                                      "`[real, imaginary]`", json_schema_extra={"doc": "models.md § 11.1"})


class ResultArray(Model):
    """One array-valued observable of one case, whole (models.md § 11.1)."""

    case: str = Field(description="the case, by its ID")
    observable: str = Field(description="the observable, by its name")
    dimensions: list[str] = Field(description="the dimensions it lies over, in their order")
    units: dict[str, str] = Field(description="each of its coordinates, a column, in the dimensions' order, with the "
                                              "unit it was declared in: a dimension's own, or each axis of a group "
                                              "stepping together", json_schema_extra={"doc": "models.md § 11.1"})
    unit: str = Field(description="the unit of its values: the first of the study's display units of their "
                                  "dimension, else its SI unit", json_schema_extra={"doc": "models.md § 3"})
    points: list[ResultPoint] = Field(default_factory=list, description="every point: its coordinates and its value")


class ResultShow(Result):
    project: str = Field(description="the project, by its path under the projects root")
    study: str = Field(description="the study, by its name")
    engine: str = Field(description="the engine whose results are shown")
    case: str | None = Field(default=None, description="the case shown alone, as you named it; none: every case",
                             json_schema_extra={"doc": "models.md § 11.1"})
    rows: list[ResultRow] = Field(default_factory=list, description="each observable of each case, or why a case has "
                                                                    "none yet")
    arrays: list[ResultArray] = Field(default_factory=list, description="for one case, each array observable whole, "
                                      "in a table of its own", json_schema_extra={"doc": "models.md § 11.1"})
    next: list[view.Action] = Field(default_factory=list, description="the next steps: each case with an array, shown "
                                    "alone; the study's stages")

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
            found = any(r.finding for r in waiting)
            blocks.append(view.Table.of(ResultRow, [{"case": cases.short(r.case), "point": _point(r.point),
                                                     "shows": r.shows, "state": r.state,
                                                     **({"finding": r.finding.sentence if r.finding else None}
                                                        if found else {})} for r in waiting],
                                        "case", "point", "shows", "state", *(["finding"] if found else [])))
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


@operation(RESULT_SHOW, result=ResultShow)
def result_show(req: ResultShowRequest, ctx: Context) -> ResultShow:
    """Show a study's observables in one engine. Every case's, or one's with its arrays whole, in
    the study's display units, with whether it converged; a case with no result yet shows its
    state. Changes nothing but the record of an ended job."""
    opened, c, part, derived, _ = chosen.flowed(req, ctx, RESULT_SHOW)
    t = prepare.machine(req, ctx, opened, req.study, RESULT_SHOW)
    _, _, seen = flow.on_machine(ctx, c, derived, t)
    named = [m for m in derived.made if req.case is None or m.id.startswith(req.case)]
    if req.case is not None and not named:
        raise UsageError(say("no case of {study} has an ID starting {case}", study=req.study, case=req.case),
                         code="no-such-case", subject=req.case)
    artifacts, status = catalogue.artifacts(ctx), catalogue.stages(ctx).status
    reading = {k for k, kind in opened.layout.kinds.items() if kind.reads is not None}
    rows: list[ResultRow] = []
    arrays: list[ResultArray] = []
    alone: dict[str, view.Action] = {}
    display = part.data.display
    for m in named:
        point = {k: _axis_value(v) for k, v in m.point.items()}
        observes = [s for s in derived.stages.values() if s.case_id == m.id and s.part is not None
                    and s.part.address.kind in reading]
        for s in observes:
            now = seen[s.address]
            if not stage_state.finished(now):
                rows.append(ResultRow(case=m.id, point=point, shows=now.word or "", state=now.state.value))
                continue
            run = now.facts.newest.run
            solve = next((i.source for i in s.takes.values() if status in i.source.gives.values()), None)
            converged = _converged(ctx, seen[solve.address]) if solve is not None else flow.NOT_REPORTED
            o = identity.outcomes(solve.record, c.engines[req.engine]) if solve is not None else identity.Outcomes()
            for ty in s.gives.values():
                file = run / artifacts[ty].file
                held = persist.read_record(file, Observed)
                if not held.reads:
                    rows.append(ResultRow(case=m.id, point=point, finding=Issue(
                        severity="warning", code="unreadable", subject=str(s.address),
                        sentence=say("{file} does not read: {why}", file=file, why=held.problem))))
                    continue
                for name, variable in held.value.values_of().items():
                    _, _, unit = _shown_in(c, variable.attributes, display)
                    if variable.dimensions:
                        rows.append(ResultRow(case=m.id, point=point, observable=name, unit=unit,
                                              dimensions=variable.dimensions, outcomes=o, converged=converged))
                        if req.case is not None:
                            arrays.append(_array(c, m.id, name, held.value, display))
                        else:
                            alone.setdefault(m.id, view.command(RESULT_SHOW, project=opened.project.name,
                                                                study=req.study, engine=req.engine, case=m.id,
                                                                machine=t.name))
                        continue
                    rows.append(ResultRow(case=m.id, point=point, observable=name, unit=unit,
                                          value=_held(c, variable.values, variable.attributes, unit),
                                          outcomes=o, converged=converged))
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
