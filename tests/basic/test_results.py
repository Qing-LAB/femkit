"""`result show`'s values as a person reads them (models.md § 11.1): a number in the study's display
units, a complex one as its real and imaginary parts in the one unit, and an array, for one case, a
table of its own, a column for each dimension's coordinate in its unit and one for its value, every
point of it — each read from the one store's model of a case's observables."""

from __future__ import annotations

from types import SimpleNamespace

from tests.kit import ctx
from femkit.core import view
from femkit.definitions import catalogue
from femkit.results import operations as results


def test_a_complex_value_is_its_real_and_imaginary_parts_in_one_display_unit_and_an_array_a_table_whole():
    """Fails if `result show` writes a complex value otherwise than its real and imaginary parts in
    the study's one display unit — in SI, or each part with a unit of its own — or an array for one
    case otherwise than a table of its own: a column for each dimension's coordinate, in its unit,
    and one for its value in the study's display units, every point (models.md § 11.1: "A complex
    number shows as its real and imaginary parts, in the one unit. An array over the case's own
    dimensions shows as a table of its own under the row: a column for each dimension's coordinate,
    in its unit, and one for the value. It is the whole array, never a sample of it")."""
    units = catalogue.units(ctx())
    c = SimpleNamespace(units=units)
    volt = units.unit("V").dimension
    assert results._number(c, complex(0.0015, -0.00025), volt, ("mV",)) == "1.5 - 0.25i mV"
    assert results._number(c, 0.0015, volt, ("mV",)) == "1.5 mV"
    held = results.ObservedVariable(dimensions=["x", "y"], values=[[0.001, 0.002], [0.003, 0.004]],
                                    attributes={"units": "V", results.DECLARED: "V", "long_name": "u",
                                                "declared_type": "float"})
    found = {"x": results.ObservedVariable(dimensions=["x"], values=[0.0, 0.5], attributes={"units": "mm"}),
             "y": results.ObservedVariable(dimensions=["y"], values=[1.0, 2.0], attributes={"units": "mm"}),
             "u": held}
    array = results._array(c, "c" * 64, "u", held, found, ("mV",))
    assert array.units == {"x": "mm", "y": "mm"}
    assert array.points == [{"x": "0.0 mm", "y": "1.0 mm", "value": "1 mV"}, {"x": "0.0 mm", "y": "2.0 mm", "value": "2 mV"},
                            {"x": "0.5 mm", "y": "1.0 mm", "value": "3 mV"}, {"x": "0.5 mm", "y": "2.0 mm", "value": "4 mV"}]
    shown = results.ResultShow(project="p", study="s", engine="elmer", arrays=[array]).report
    (table,) = [b for b in shown.blocks if isinstance(b, view.Table)]
    assert [col.key for col in table.columns] == ["x", "y", "value"] and len(table.rows) == 4


def test_every_cases_results_are_a_row_for_each_case_its_observables_columns_and_one_cases_a_row_for_each():
    """Fails if `result show` without a case shows a row for each observable of each case, rather than
    a row for each case — its point, each observable a column of its own in the reading order, its
    fidelity and whether its solve converged — or, for one case, anything but a row for each of its
    observables (models.md § 11.1: "For one case, it shows a row for each observable"; "Without a
    case, it shows a row for each case of the study the engine has solved: its axis values, and each
    number-valued observable as a column")."""
    a, b = "a" * 64, "b" * 64
    rows = [results.ResultRow(case=c, point=point, observable=name, value=value, fidelity="not matched",
                              converged="yes")
            for c, point in ((a, "mesh:uniform:size = 0.1 m"), (b, "mesh:uniform:size = 0.05 m"))
            for name, value in (("potential_centre", "0.5 V"), ("field_centre", "1 V/m"))]
    every = results.ResultShow(project="p", study="s", engine="elmer", rows=rows).report
    (table,) = [x for x in every.blocks if isinstance(x, view.Table)]
    assert [col.label for col in table.columns] == ["case", "point", "potential_centre", "field_centre", "fidelity",
                                                    "converged"]
    assert [[row.get(col.key) for col in table.columns] for row in table.rows] == [
        ["a" * 12, "mesh:uniform:size = 0.1 m", "0.5 V", "1 V/m", "not matched", "yes"],
        ["b" * 12, "mesh:uniform:size = 0.05 m", "0.5 V", "1 V/m", "not matched", "yes"]]
    one = results.ResultShow(project="p", study="s", engine="elmer", case="aaaa", rows=rows[:2]).report
    (table,) = [x for x in one.blocks if isinstance(x, view.Table)]
    assert [row["observable"] for row in table.rows] == ["potential_centre", "field_centre"]
