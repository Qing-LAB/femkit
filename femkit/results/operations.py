"""`result show` (models.md §§ 10.1, 11.1): a study's observables in one engine, read back from each
case's observe stage's newest finished run by the one reader of the one store
(`persist.read_record`), each with its value in the study's display units, its fidelity and whether
its solve converged — a column of its own: a number as itself, a complex one as its real and
imaginary parts in the one unit, and, for one case, an array as a table of its own, a column for
each dimension's coordinate and one for its value, the whole array; for every case, a row for each
case, its point and each observable a column, an array named with the case that shows it. Its
stages are found for a machine as prep finds them (`--target`), by the study's workflow graph in
the engine, through the workflow's one public way (`workflow.flowed`): the stages that bring a part
reading the study, by the layout's reading relation, each output it gives read by the one reader,
and the solve each reads, the stage it takes from that gives the run-status record `stages.toml`
declares. A case the engine
has not solved, or whose observe stage has not run, is named with its stage's state, never shown
empty.

Before the match is built (plan § 4, T, slice 5) every solve's fidelity is `not matched`
(`workflow.NOT_MATCHED`).
"""

from __future__ import annotations

import itertools
from fractions import Fraction
from typing import Any, Literal

from pydantic import Field

from femkit.core import persist, text, view
from femkit.core.errors import UsageError
from femkit.core.operations import Context, Result, operation
from femkit.core.schema import Model
from femkit.core.units import Quantity
from femkit.definitions import catalogue
from femkit.models import cases
from femkit.results.requests import RESULT_SHOW, ShowRequest
from femkit.workflow import graph, operations as workflow, state
from femkit.workflow.requests import STUDY_FLOW


class ObservedAttributes(Model):
    """What a case's observables' file says of itself (models.md §§ 3, 10.1): its shape and its
    provenance."""

    schema_: Literal[graph.OBSERVED] = Field(alias="schema", description="the shape of the file",
                                             json_schema_extra={"doc": "models.md § 2"})
    study: str = Field(description="the study")
    case: str = Field(description="the case, by its ID")
    engine: str = Field(description="the engine whose solve it reads")
    environment: str = Field(description="the environment its script ran in")
    part: str = Field(description="the observables part, by its address")
    script_sha256: str = Field(description="the SHA-256 of the part's `observe.py`, the script that computed it")


class ObservedVariable(Model):
    dimensions: list[str] = Field(description="the dimensions its value lies over; none for one number")
    attributes: dict[str, str] = Field(description="its metadata: an observable's `units`, `declared_unit`, "
                                                   "`long_name` and `declared_type`; a coordinate's `units`")
    values: Any = Field(description="its value — an observable's in SI, a coordinate's in its unit")


class Observed(Model):
    """`observables.nc`, a case's observables, read by the one reader (models.md § 10.1): each
    observable, and each coordinate of the dimensions an array lies over, by its name."""

    attributes: ObservedAttributes
    variables: dict[str, ObservedVariable]


#: The attribute an observable carries in the store, and a dimension's coordinate does not
#: (`engines/person/values.py`, `write`).
DECLARED = "declared_unit"


class ResultRow(Model):
    case: str = Field(description="the case, by its ID", json_schema_extra={"doc": "models.md § 5.3"})
    point: str = Field(default="", description="its axis values")
    observable: str = Field(default="", description="the observable, by its name")
    value: str = Field(default="", description="its value, in the study's display units: a complex one its real and "
                                               "imaginary parts in the one unit; an array, the dimensions it lies over",
                       json_schema_extra={"doc": "models.md § 11.1"})
    fidelity: str = Field(default="", description="how faithful its solve is: `not matched` until the match is "
                                                  "built", json_schema_extra={"doc": "models.md § 10.1"})
    converged: str = Field(default="", description="whether its solve's solver converged, as the engine says",
                           json_schema_extra={"doc": "models.md § 9.1"})
    state: str = Field(default="", description="for a case with no result yet, its observe stage's state")


class ResultPoint(Model):
    value: str = Field(description="the array's value at the point, in the study's display units",
                       json_schema_extra={"doc": "models.md § 11.1"})


class ResultArray(Model):
    """One array-valued observable of one case, whole (models.md § 11.1)."""

    case: str = Field(description="the case, by its ID")
    observable: str = Field(description="the observable, by its name")
    units: dict[str, str] = Field(description="each dimension it lies over, in order, with its coordinate's unit")
    points: list[dict[str, str]] = Field(default_factory=list, description="each point: each dimension's coordinate "
                                         "in its unit, and its value, `value` — every point, never a sample")


class ResultShow(Result):
    project: str = Field(description="the project, by its path from the projects root")
    study: str = Field(description="the study, by its name")
    engine: str = Field(description="the engine whose solves' results are shown")
    case: str | None = Field(default=None, description="the case shown alone, as it was named: its ID or a prefix of "
                                                       "it; none: every case",
                             json_schema_extra={"doc": "models.md § 11.1"})
    rows: list[ResultRow] = Field(default_factory=list, description="each observable of each case, or why a case has "
                                                                    "none yet")
    arrays: list[ResultArray] = Field(default_factory=list, description="for one case, each array-valued observable "
                                      "whole, a table of its own", json_schema_extra={"doc": "models.md § 11.1"})
    next: list[view.Action] = Field(default_factory=list, description="what to do next: each case holding an array, "
                                    "shown alone; the study's stages")

    @property
    def report(self) -> view.Report:
        """For one case, a row for each of its observables; for every case, a row for each case,
        each observable a column (models.md § 11.1: "Without a case, a row for each case of the
        study the engine has solved, its axis values and each number-valued observable a column");
        then each array whole, and each case with no result yet, with its stage's state."""
        shown = [r for r in self.rows if r.observable]
        waiting = [r for r in self.rows if not r.observable]
        blocks: list[Any] = [view.Text(text=f"{self.study} in {self.engine}: "
                                            f"{text.count(len({r.case for r in shown}), 'case')} with results")]
        if shown and self.case is not None:
            blocks.append(view.Table.of(ResultRow, [{**r.model_dump(exclude={"state"}), "case": cases.short(r.case)}
                                                    for r in shown],
                                        "case", "point", "observable", "value", "fidelity", "converged"))
        elif shown:
            blocks.append(_by_case(shown))
        for a in self.arrays:
            blocks.append(view.Text(text=f"{a.observable} of {cases.short(a.case)}, over {', '.join(a.units)}"))
            blocks.append(view.Table.over(
                [*(view.Column(key=d, label=d, help=view.Help.of(f"its coordinate along {d}, in {unit}",
                                                                  "models.md § 11.1")) for d, unit in a.units.items()),
                 view.column(ResultPoint, "value")], a.points))
        if waiting:
            blocks.append(view.Table.of(ResultRow, [{"case": cases.short(r.case), "point": r.point, "state": r.state}
                                                    for r in waiting], "case", "point", "state"))
        if self.next:
            blocks.append(view.Next(label="to see more", actions=self.next))
        return view.Report(blocks=blocks)


#: What a column of an observable is keyed by in the table of every case, before its name, so no
#: observable's name takes the key of the case's own columns.
OBSERVABLE = "observable:"


def _by_case(rows: list[ResultRow]) -> view.Table:
    """Every case's observables (models.md § 11.1): a row for each case — its ID, its point, each
    observable's value in a column of its own, in the reading order, an array said by the dimensions
    it lies over, and its solve's fidelity and whether it converged."""
    names = list(dict.fromkeys(r.observable for r in rows))
    held: dict[str, dict[str, str]] = {}
    for r in rows:
        row = held.setdefault(r.case, {"case": cases.short(r.case), "point": r.point, "fidelity": r.fidelity,
                                       "converged": r.converged})
        row[OBSERVABLE + r.observable] = r.value
    columns = [view.column(ResultRow, "case"), view.column(ResultRow, "point"),
               *(view.Column(key=OBSERVABLE + n, label=n, help=view.Help.of(
                   f"the observable {n}, in the study's display units", "models.md § 11.1")) for n in names),
               view.column(ResultRow, "fidelity"), view.column(ResultRow, "converged")]
    return view.Table.over(columns, held.values())


def _number(c, value: Any, dimension, display) -> str:
    """One value of an observable, held in SI, as a person reads it in the study's display units
    (core.md § 11): a complex one its real and imaginary parts in the one unit."""
    def said(x: float) -> str:
        return c.units.shown(Quantity(Fraction(repr(float(x))), dimension), display)
    if not isinstance(value, complex):
        return said(value)
    real, imag = said(value.real), said(value.imag)
    number, _, unit = real.partition(" ")
    part = imag.partition(" ")[0]
    sign, part = ("-", part[1:]) if part.startswith("-") else ("+", part)
    return f"{number} {sign} {part}i" + (f" {unit}" if unit else "")


def _array(c, case_id: str, name: str, held: ObservedVariable, found: dict[str, ObservedVariable],
           display) -> ResultArray:
    """An array-valued observable whole (models.md § 11.1): each point's coordinate along each
    dimension, in its unit, and its value in the study's display units."""
    dimension = c.units.unit(held.attributes.get(DECLARED, "1")).dimension
    axes = [found[d].values if d in found else list(range(_length(held.values, i)))
            for i, d in enumerate(held.dimensions)]
    units = {d: found[d].attributes.get("units", "1") if d in found else "1" for d in held.dimensions}
    points = []
    for index in itertools.product(*(range(len(a)) for a in axes)):
        value: Any = held.values
        for i in index:
            value = value[i]
        points.append({**{d: f"{axes[k][i]!r} {units[d]}".removesuffix(" 1")
                          for k, (d, i) in enumerate(zip(held.dimensions, index))},
                       "value": _number(c, value, dimension, display)})
    return ResultArray(case=case_id, observable=name, units=units, points=points)


def _length(values: Any, depth: int) -> int:
    for _ in range(depth):
        values = values[0]
    return len(values)


@operation(RESULT_SHOW, result=ResultShow)
def result_show(req: ShowRequest, ctx: Context) -> ResultShow:
    """Show a study's observables in the engine --engine names: every case's, or one case's — each
    value in the study's display units, its fidelity and whether its solve converged, an array
    whole for one case; a case with no result yet named with its observe stage's state. Changes
    nothing but what reading a run writes once: that its job is over."""
    opened, c, part, made, t, _ = workflow.flowed(req, ctx, RESULT_SHOW)
    derived = graph.derive(ctx, opened, c, part, made, t, req.engine)
    seen = graph.observed(ctx, derived, req.target)
    chosen = [m for m in made if req.case is None or m.id.startswith(req.case)]
    if req.case is not None and not chosen:
        raise UsageError(f"no case of {req.study} has an ID starting {req.case}", code="no-such-case",
                         subject=req.case)
    artifacts, status = catalogue.artifacts(ctx), catalogue.stages(ctx).status
    reading = {k for k, kind in opened.layout.kinds.items() if kind.reads is not None}
    rows: list[ResultRow] = []
    arrays: list[ResultArray] = []
    alone: dict[str, view.Action] = {}
    display = part.data.display
    for m in chosen:
        point = cases.at_point(m.point) or "the one point"
        observes = [s for s in derived.stages.values() if s.case_id == m.id and s.part is not None
                    and s.part.address.kind in reading]
        for s in observes:
            now = seen[s.address]
            if not state.finished(ctx, now):
                rows.append(ResultRow(case=m.id, point=point, state=now.state.value))
                continue
            run = now.facts.calculation.newest.run
            solve = next((i.source for i in s.takes.values() if status in i.source.gives.values()), None)
            converged = _converged(ctx, seen[solve.address]) if solve is not None else "not reported"
            for ty in s.gives.values():
                held = persist.read_record(run / artifacts[ty].file, Observed)
                if not held.reads:
                    rows.append(ResultRow(case=m.id, point=point, state=f"its observables do not read: {held.problem}"))
                    continue
                found = held.value.variables
                for name, variable in found.items():
                    if DECLARED not in variable.attributes:           # a dimension's coordinate
                        continue
                    if variable.dimensions:
                        value = f"an array over {', '.join(variable.dimensions)}"
                        if req.case is not None:
                            arrays.append(_array(c, m.id, name, variable, found, display))
                        else:
                            alone.setdefault(m.id, view.command(RESULT_SHOW, project=opened.project.name,
                                                                study=req.study, engine=req.engine, case=m.id,
                                                                target=req.target))
                    else:
                        dimension = c.units.unit(variable.attributes[DECLARED]).dimension
                        value = _number(c, variable.values, dimension, display)
                    rows.append(ResultRow(case=m.id, point=point, observable=name, value=value,
                                          fidelity=workflow.NOT_MATCHED, converged=converged))
    return ResultShow(project=opened.project.name, study=req.study, engine=req.engine, case=req.case, rows=rows,
                      arrays=arrays,
                      next=[*alone.values(), view.command(STUDY_FLOW, project=opened.project.name, study=req.study,
                                                          engine=req.engine, target=req.target)])


def _converged(ctx: Context, seen: state.Seen) -> str:
    """Whether a solve's solver converged, from its newest run's run-status record, in the
    workflow's one word for it (`workflow.converged`); `not solved` where its newest run did not
    finish."""
    if not state.finished(ctx, seen):
        return "not solved"
    return workflow.converged(workflow.run_status(ctx, seen.facts.calculation.newest.run))
