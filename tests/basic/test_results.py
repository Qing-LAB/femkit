"""`result show`'s report as a person reads it: every case's results a row for each case, its
observables columns, and one case's a row for each observable. Its values — a complex one, an array
whole — are tested through the operation itself, in tests/basic/test_jobs.py."""

from __future__ import annotations

from fractions import Fraction

from femkit.core import view
from femkit.results import operations as results
from tests import kit


def test_every_cases_results_are_a_row_for_each_case_its_observables_columns_and_one_cases_a_row_for_each():
    """Fails if `result show` without a case shows a row for each observable of each case, rather than
    a row for each case — each observable a column of its own named by it, in the reading order, the
    cell under it written so it reads back as that case's value — or, for one case, anything but a
    row for each of its observables."""
    a, b = "a" * 64, "b" * 64
    held = {a: {"potential_centre": 0.5, "field_centre": 1.25}, b: {"potential_centre": 12345.5, "field_centre": 2e-05}}
    units = {"potential_centre": "V", "field_centre": "V/m"}
    rows = [results.ResultRow(case=c, point={"mesh:uniform:size": results.AxisValue(value=size, unit="m")},
                              observable=name, value=held[c][name], unit=units[name],
                              converged="yes")
            for c, size in ((a, 0.1), (b, 0.05)) for name in units]
    every = results.ResultShow(project="p", study="s", engine="elmer", rows=rows).report
    (table,) = [x for x in every.blocks if isinstance(x, view.Table)]
    observed = {col.label: col.key for col in table.columns if col.label in units}
    assert list(observed) == ["potential_centre", "field_centre"]
    assert len(table.rows) == 2
    for row, case in zip(table.rows, (a, b)):
        assert {n: kit.number_read(row[key], units[n]) for n, key in observed.items()} == {
            n: Fraction(repr(v)) for n, v in held[case].items()}
    one = results.ResultShow(project="p", study="s", engine="elmer", case="aaaa", rows=rows[:2]).report
    (table,) = [x for x in one.blocks if isinstance(x, view.Table)]
    assert [row["observable"] for row in table.rows] == ["potential_centre", "field_centre"]


def test_a_cell_holds_the_text_its_report_wrote_with_no_mark_of_the_command_lines_own():
    """Fails if a cell of `result show`'s tables — an array's dimensions in its value's place, a
    case's finding that its observables do not read — holds a value set apart in the command line's
    own way, its backticks, which the page would show as they are."""
    from femkit.core.issues import Issue
    from femkit.core.sentence import say
    a = "a" * 64
    point = {"mesh:uniform:size": results.AxisValue(value=0.1, unit="m")}
    rows = [results.ResultRow(case=a, point=point, observable="profile", unit="V", dimensions=["samples", "x"],
                              converged="yes"),
            results.ResultRow(case="b" * 64, point=point, finding=Issue(
                severity="warning", code="unreadable", subject="stage:s/observe/x",
                sentence=say("{file} does not read: {why}", file="observables.nc", why=say("{name} has no units",
                                                                                          name="x"))))]
    for shown in (results.ResultShow(project="p", study="s", engine="elmer", rows=rows),
                  results.ResultShow(project="p", study="s", engine="elmer", case="aaaa", rows=rows)):
        cells = [c for b in shown.report.blocks if isinstance(b, view.Table) for row in b.rows for c in row.values()]
        assert cells and not [c for c in cells if isinstance(c, str) and "`" in c], cells
