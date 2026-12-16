"""`result show`'s report as a person reads it (models.md § 11.1): every case's results a row for each
case, its observables columns, and one case's a row for each observable. Its values — a complex one,
an array whole — are tested through the operation itself, in tests/basic/test_jobs.py."""

from __future__ import annotations

from femkit.core import view
from femkit.results import operations as results
from femkit.workflow import identity


def test_every_cases_results_are_a_row_for_each_case_its_observables_columns_and_one_cases_a_row_for_each():
    """Fails if `result show` without a case shows a row for each observable of each case, rather than
    a row for each case — its point, each observable a column of its own in the reading order, its
    fidelity and whether its solve converged — or, for one case, anything but a row for each of its
    observables (models.md § 11.1: "For one case, it shows a row for each observable"; "Without a
    case, it shows a row for each case of the study the engine has solved: its axis values, and each
    number-valued observable as a column")."""
    a, b = "a" * 64, "b" * 64
    rows = [results.ResultRow(case=c, point=point, observable=name, value=value, outcomes=identity.Outcomes(worst="unproven"), said="unproven",
                              converged="yes")
            for c, point in ((a, "mesh:uniform:size = 0.1 m"), (b, "mesh:uniform:size = 0.05 m"))
            for name, value in (("potential_centre", "0.5 V"), ("field_centre", "1 V/m"))]
    every = results.ResultShow(project="p", study="s", engine="elmer", rows=rows).report
    (table,) = [x for x in every.blocks if isinstance(x, view.Table)]
    assert [col.label for col in table.columns] == ["case", "point", "potential_centre", "field_centre", "outcomes",
                                                    "converged"]
    assert [[row.get(col.key) for col in table.columns] for row in table.rows] == [
        ["a" * 12, "mesh:uniform:size = 0.1 m", "0.5 V", "1 V/m", "unproven", "yes"],
        ["b" * 12, "mesh:uniform:size = 0.05 m", "0.5 V", "1 V/m", "unproven", "yes"]]
    one = results.ResultShow(project="p", study="s", engine="elmer", case="aaaa", rows=rows[:2]).report
    (table,) = [x for x in one.blocks if isinstance(x, view.Table)]
    assert [row["observable"] for row in table.rows] == ["potential_centre", "field_centre"]
