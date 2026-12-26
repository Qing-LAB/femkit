"""femkit's programs for the person's Python inside the environments that hold xarray (models.md § 3;
framework.md § 5; testing.md § 1): the one store's writer, through xarray in `model_prep`, its file
read back by the one reader in the control process; the one check of an array a function returns,
in `postprocess`; and `project check` computing a project's definitions through them."""

from __future__ import annotations

import json
import tomllib
from datetime import datetime
from fractions import Fraction
from pathlib import Path

import pytest

from femkit.core import clock, persist, schema
from femkit.core.sentence import Sentence
from femkit.core.units import Quantity
from femkit.programs.runners import definitions as program
from femkit.models import definitions
from femkit.models.translators import FUNCTION, TranslatorPart
from femkit.programs import documents
from femkit.projects import checking
from tests import kit

CHECKOUT = Path(__file__).resolve().parents[2]

FILE = """import math
import numpy as np
import project.definitions as defs


def half():
    return defs.gap / 2


def doubled():
    return defs.amplitude * 2


def count():
    return np.int64(defs.layers * 3)
"""

SPEC = {"gap": {"type": "float", "attributes": {"units": "m", "declared_unit": "nm", "long_name": "the gap"}},
        "layers": {"type": "int", "attributes": {"units": "1", "declared_unit": "1", "long_name": "layers"}},
        "amplitude": {"type": "complex", "attributes": {"units": "V/m", "declared_unit": "V/m",
                                                        "long_name": "amplitude"}},
        "half": {"type": "float", "attributes": {"units": "m", "declared_unit": "nm", "long_name": "half the gap"},
                 "function": "half", "line": 6, "needs": []},
        "doubled": {"type": "complex", "attributes": {"units": "V/m", "declared_unit": "V/m", "long_name": "doubled"},
                    "function": "doubled", "line": 10, "needs": []},
        "count": {"type": "int", "attributes": {"units": "1", "declared_unit": "1", "long_name": "count"},
                  "function": "count", "line": 14, "needs": []}}
ATTRIBUTES = {"study": "potential_distribution", "axes": "{}", "script_sha256": "a" * 64,
              "modules_sha256": "d" * 64, "definitions_sha256": "b" * 64, "environment": "model_prep",
              "fingerprint": "c" * 64}


def test_the_program_keeps_each_set_through_the_one_store_with_its_metadata(tmp_path):
    """Fails if femkit's program in `model_prep` does not keep, along `set`, one variable per
    constant and per computed definition of its declared type — a complex one by netCDF4's
    convention — its values in SI with the attributes its document hands it, one table by the
    store's names, `units` spelt as `coherent` spells it, and its declared type, and the file's
    `schema` and provenance as its attributes, read back by the one reader; or if the same values
    written again do not read back the same (models.md § 3: "One store for every declared output
    femkit keeps"; "It has one writer, through xarray"; "A document that hands the writer a variable
    hands each variable's attributes, and each coordinate's, as one table keyed by those names";
    "The kept values"). What is
    compared is what the reader gives back, never the file's bytes: the netCDF library writes bytes
    of its own, the moment it made the complex type among them — and never when the values were
    computed, provenance alone."""
    sets = [{"gap": 1e-8, "layers": 2, "amplitude": [1.0, 0.5]}, {"gap": 3e-8, "layers": 5, "amplitude": [0.0, -1.0]}]
    (tmp_path / "definitions.py").write_text(FILE)
    (tmp_path / "document.json").write_text(json.dumps(program.document(
        "definitions.py", SPEC, ["half", "doubled", "count"], sets, ATTRIBUTES, axes={}, written=sets[0])))
    argv = ["python", "-P", "-m", program.__name__, "document.json", "values.nc"]
    ran = kit.inside("model_prep", argv, tmp_path, checkout=True)
    assert ran.ok, ran.stdout
    first = schema.read_record(tmp_path / "values.nc", definitions.KeptValues)
    assert first.reads, first.problem
    assert kit.inside("model_prep", argv, tmp_path, checkout=True).ok
    held = schema.read_record(tmp_path / "values.nc", definitions.KeptValues)
    assert held.reads, held.problem
    assert held.value.digest() == first.value.digest() and held.value.variables == first.value.variables
    assert all(clock.stamp(datetime.fromisoformat(f.value.attributes.created)) == f.value.attributes.created
               for f in (first, held))                                        # when, as femkit writes a moment
    assert held.value.entries() == [
        {"gap": 1e-8, "layers": 2, "amplitude": 1 + 0.5j, "half": 5e-9, "doubled": 2 + 1j, "count": 6},
        {"gap": 3e-8, "layers": 5, "amplitude": -1j, "half": 1.5e-8, "doubled": -2j, "count": 15}]
    assert held.value.rests_on() == definitions.RestsOn.model_validate(
        {k: ATTRIBUTES[k] for k in definitions.RestsOn.model_fields})
    assert held.value.attributes.fingerprint == ATTRIBUTES["fingerprint"]          # provenance, kept
    assert {n: v.attributes for n, v in held.value.variables.items()} == {
        n: {**s["attributes"], "declared_type": s["type"]} for n, s in SPEC.items()}


ARRAY = """
import sys, numpy, xarray
from femkit.programs import store
line = xarray.DataArray(numpy.array([1.0, 2.0]), dims=("x",), coords={"x": [0.0, 1e-9]})
plane = xarray.DataArray(numpy.array([[1.0, 2.0], [3.0, 4.0]]), dims=("x", "y"), coords={"x": [0.0, 1e-9], "y": [0.5, 1.0]})
said = {}
for name, value, dims in [("kept", line, {"x": "nm"}), ("other dims", line, {"y": "nm"}),
                          ("no coordinate", xarray.DataArray(numpy.array([1.0]), dims=("x",)), {"x": "nm"}),
                          ("not finite", line * numpy.inf, {"x": "nm"}), ("a number", 1.0, {"x": "nm"}),
                          ("an array where a number is declared", line, None),
                          ("a coordinate not declared", plane.sel(y=0.5), {"x": "nm"})]:
    try:
        store.checked("float", value, 3, dims)
        said[name] = "kept"
    except store.Failed as exc:
        said[name] = {"line": exc.line, "why": exc.reason.data()}
print(__import__("json").dumps(said))
"""


def test_an_array_returned_is_held_to_its_declared_dimensions_each_with_a_coordinate_every_value_finite(tmp_path):
    """Fails if the one check of a typed value keeps an array not over exactly the dimensions its
    declaration names, one without a coordinate for each, one holding a coordinate its declaration
    does not name — `y`, which xarray keeps after `.sel(y=0.5)` — at the line it is handed, one
    holding a value that is not finite, a number where an array is declared, or an array where a
    number is (models.md § 3: "One check holds what a function returns to its declaration: its type,
    its dimensions by name, a coordinate for each and no other, and every value finite. A coordinate
    the declaration does not name is refused at the function's line, naming it")."""
    result = kit.inside("postprocess", ["python", "-P", "-c", ARRAY], tmp_path, checkout=True)
    assert result.ok, result.stdout
    said = json.loads(result.stdout.strip().splitlines()[-1])
    assert said["kept"] == "kept"
    assert all(said[n] != "kept" for n in said if n != "kept"), said
    other = said["a coordinate not declared"]
    assert other["line"] == 3
    assert "y" in [p["text"] for pieces in other["why"]["values"].values() for p in pieces if p["apart"]]


COMPUTED = ('[definitions.half]\ntype = "float"\nfunction = "half"\nunit = "m"\n',
            "def half():\n    return defs.side / 2\n")
#: Computed definitions reading numpy and scipy, each in its order, a numpy integer for an `int` and a
#: complex one among them.
WITH_LIBRARIES = ('\n[definitions.circle]\ntype = "float"\nfunction = "circle"\nunit = "m"\n\n'
                  '[definitions.root]\ntype = "float"\nfunction = "root"\nunit = "m"\n\n'
                  '[definitions.turns]\ntype = "int"\nfunction = "turns"\nunit = "1"\n\n'
                  '[definitions.phase]\ntype = "complex"\nfunction = "phase"\nunit = "V"\n',
                  "\n\ndef circle():\n    return constants.pi * defs.side\n\n\n"
                  "def root():\n    return float(np.sqrt(defs.circle * defs.side / constants.pi))\n\n\n"
                  "def turns():\n    return np.int64(defs.side * 3)\n\n\n"
                  "def phase():\n    return defs.bias * np.exp(1j * constants.pi / 2)\n")


def define(project: Path, table: str = "", functions: str = "") -> None:
    with open(project / "project.toml", "a", encoding="utf-8") as f:
        f.write("\n" + table)
    with open(project / "definitions.py", "a", encoding="utf-8") as f:
        f.write("\n" + functions)


def test_project_check_computes_each_function_and_says_a_failure_at_its_key_with_its_file_and_line(tmp_path):
    """Fails if `project check` does not run a project's computed definitions in `model_prep`, their
    functions reading numpy and scipy — a value its function returns reaching every check that reads
    it, each of its type in SI as returned, read back as its shortest decimal, π as 3.141592653589793
    and never its double's whole binary expansion, a whole number for an `int` the count it holds, a
    complex one held to its value — or says a failure otherwise than as a finding at the definition's key
    with its file and line — an axis's `function` among them, at its key — or writes anything into
    the project (models.md § 3: "They run in
    `project check`, which computes and validates them and writes nothing"; "femkit reads it back
    exactly by the one rule of a number the store holds, as its shortest decimal"; "each of these is a
    finding at the definition's key, or at the axis's `function`, with its file and line said";
    `model_prep` "holds
    numpy, scipy, the netCDF4 library and xarray")."""
    laplace = kit.copy_template(tmp_path / "projects", "laplace_square")
    define(laplace, COMPUTED[0] + '\n[definitions.count]\ntype = "int"\nfunction = "count"\nunit = "1"\n'
           + WITH_LIBRARIES[0], COMPUTED[1] + "\n\ndef count():\n    return 4.0\n" + WITH_LIBRARIES[1])
    kit.rewrite(laplace / "definitions.py", "return defs.side / 2", "return defs.side / 2 - 1")
    kit.rewrite(laplace / "mesh" / "uniform.toml", 'size = {value = 0.1, unit = "m"}', 'size = "half"')
    before = kit.tree(laplace)
    found = [(i.code, i.file, i.key) for i in kit.run("project.check", project=laplace.name).issues]
    assert ("out-of-range", "mesh/uniform.toml", "size") in found       # 1/2 m - 1 m: the computed value used
    assert kit.tree(laplace) == before
    opened = kit.opened(laplace)
    c = checking.Checking.of(opened, kit.ctx(), definitions.defined(opened, kit.ctx(), compute=True))
    assert c.definitions["count"] == Quantity(Fraction(4))
    assert c.definitions["circle"].value == Fraction("3.141592653589793") and c.definitions["root"].value == 1
    assert c.definitions["turns"].value == 3
    d = definitions.declared(opened, kit.ctx())
    (computed,) = definitions.Computing(kit.ctx(), opened, d).run([d.constants()]).values
    assert computed["phase"] == pytest.approx(1j * float(d.exact["bias"].value), rel=1e-12)
    kit.rewrite(laplace / "definitions.py", "return defs.side / 2 - 1", "return defs.side / 0")
    (failure,) = [i for i in kit.run("project.check", project=laplace.name).issues if i.code == "function-failed"]
    line = (laplace / "definitions.py").read_text().splitlines().index("    return defs.side / 0") + 1
    assert (failure.file, failure.key) == ("project.toml", "definitions.half")
    said = failure.sentence.values
    assert "ZeroDivisionError" in kit.apart(failure.sentence, "reason")
    assert (kit.apart(failure.sentence, "file"), "".join(p.text for p in said["line"])) == (["definitions.py"],
                                                                                         f", line {line}")
    study = laplace / "studies" / "potential_distribution.toml"           # an axis whose function raises
    text = study.read_text()
    start = text.index("values = [0.1, 0.05, 0.025]")
    study.write_text(text[:start] + 'function = "sizes"\n' + text[text.index('unit = "m"\n', start) + 11:])
    with open(laplace / "definitions.py", "a") as f:
        f.write("\n\ndef sizes():\n    raise ValueError(\"no sizes\")\n")
    line = (laplace / "definitions.py").read_text().splitlines().index('    raise ValueError("no sizes")') + 1
    (failure,) = [i for i in kit.run("project.check", project=laplace.name).issues
                  if i.code == "function-failed" and i.file == "studies/potential_distribution.toml"]
    assert failure.key == 'axes."mesh:uniform:size".function'
    assert "ValueError" in kit.apart(failure.sentence, "why")
    assert (kit.apart(failure.sentence, "file"), "".join(p.text for p in failure.sentence.values["line"])) == (
        ["definitions.py"], f", line {line}")


#: The person's `observe.py`: two observables, each an array over `x`, along which they hold different
#: coordinates.
TWO_SETS = """import xarray


def a(case):
    return xarray.DataArray([1.0, 2.0], dims=("x",), coords={"x": [0.0, 1e-9]})


def b(case):
    return xarray.DataArray([1.0, 2.0], dims=("x",), coords={"x": [0.0, 2e-9]})
"""


def test_two_observables_with_different_coordinates_along_one_dimension_are_refused_before_anything_is_written(
        tmp_path):
    """Fails if femkit's observe program, started from femkit's zip in `postprocess` as a run starts
    it, writes a part's observables when two of them lie over one dimension with different
    coordinates along it — as xarray, left to itself, joins them and fills the gaps with NaN — or
    records the refusal otherwise than in its run's `returned`, naming both observables and the
    dimension (models.md § 5.2: "two observables returned with different coordinates along one
    dimension are refused. The refusal is recorded in the run's `returned`, naming both observables
    and the dimension ... The writer is never handed such arrays")."""
    started = kit.staged("programs/runners/observing.py", tmp_path)
    (tmp_path / "observe.py").write_text(TWO_SETS)
    held = {"a": {"function": "a", "type": "float", "unit": "V", "dims": {"x": "nm"}, "line": None},
            "b": {"function": "b", "type": "float", "unit": "V", "dims": {"x": "nm"}, "line": None}}
    for file, kind, fields in (
            ("observe.json", documents.OBSERVE, dict(
                observables=held, sets=[{"name": None, "defs": {}}], loop=[], solve="solve/x",
                attributes={"study": "s", "point": {}, "engine": "elmer", "part": "observables:p"})),
            ("attributes.json", documents.ATTRIBUTES, dict(
                file={"schema": 3, "study": "s", "point": "", "engine": "elmer", "part": "observables:p"},
                variables={n: {"units": "V", "declared_unit": "V", "long_name": n} for n in held},
                coordinates={"x": {"units": "m", "declared_unit": "nm"}})),
            ("values.json", documents.DEFS, dict(sets=[{"name": None, "defs": {}}])),
            ("shared.json", documents.SHARED, dict(shares=[]))):
        persist.write_json(tmp_path / file, documents.make(kind, **fields))
    ran = kit.inside("postprocess", ["python", *started, "observe.py", "observe.json", "attributes.json", "values.json",
                                     "values.nc", "returned.json", "shared.json"], tmp_path)
    assert ran.ok, ran.stdout
    (refused,) = documents.read(str(tmp_path / "returned.json"), documents.RETURNED)["refused"]
    named = Sentence.of(refused["why"]).values
    assert sorted(p.text for k in ("observable", "other") for p in named[k]) == ["a", "b"]
    assert [p.text for p in named["dimension"]] == ["x"]
    assert not (tmp_path / "values.nc").exists()


#: The unit square's four corners as `form/nodes` holds them, the potential `x` volts, each corner in the
#: groups `left` or `right` — written inside `postprocess`, which holds xarray (workflow.md § 2.2).
CORNERS = """import numpy, xarray
x, y = numpy.array([0.0, 1.0, 0.0, 1.0]), numpy.array([0.0, 0.0, 1.0, 1.0])
xarray.Dataset({"potential": ("node", x.copy(), {"units": "V"}),
                "in_group": (("node", "group"), numpy.array([[x0 == 0.0, x0 == 1.0] for x0 in x]))},
               coords={"x": ("node", x, {"units": "m"}), "y": ("node", y, {"units": "m"}),
                       "group": ("group", ["left", "right"])}).to_netcdf("nodes.nc")
"""
#: The small test project's `line` (`kit.translators`), its result each way not of its form: a variable
#: missing, the potential in mV, a value that is not finite, a variable of text, a complex variable.
NOT_ITS_FORM = [('{"potential": ("point"', '{"phi": ("point"'),
                ('potential, {"units": "V"}', 'potential, {"units": "mV"}'),
                ("    return xarray.Dataset(", "    potential[0] = numpy.nan\n    return xarray.Dataset("),
                ('potential, {"units": "V"}', 'potential.astype(str), {"units": "V"}'),
                ('potential, {"units": "V"}', 'potential * (1 + 0j), {"units": "V"}')]


@pytest.mark.parametrize("old, new", NOT_ITS_FORM, ids=["a variable missing", "its units mV", "a NaN",
                                                        "a variable of text", "a complex variable"])
def test_a_translators_result_not_holding_to_its_declared_form_fails_its_run_naming_the_translator_and_the_case(
        tmp_path, old, new):
    """Fails if femkit's translator runner writes a result that does not hold to the `form` its `gives` row
    declares, or ends without its `returned` on one its check cannot read, rather than refusing it in its
    run's `returned` naming the translator and the case — the translator once, as what is refused, as the
    observe program names the observable (workflow.md § 2.4: "What does not match, what the check or the
    store cannot read or write, an exception, or a call past the time limit fails its run, naming the
    translator and the case. Every set's form is written, or none")."""
    started = kit.staged("programs/runners/translating.py", tmp_path)
    takes, gives, file, format_, says, variable, unit, script = kit.TRANSLATORS["line"]
    row = TranslatorPart.model_validate(tomllib.loads(f'schema = 1\ntakes = ["{takes}"]\n' + kit.FORM_ROW.format(
        type=gives, file=file, format=format_, says=says, variable=variable, unit=unit))).gives[gives]
    (tmp_path / "translate.py").write_text(script)
    kit.rewrite(tmp_path / "translate.py", old, new)
    (tmp_path / "corners.py").write_text(CORNERS)
    assert kit.inside("postprocess", ["python", "corners.py"], tmp_path).ok
    sets = [{"name": None, "defs": {"side": 1.0}}]
    provenance = {"study": "potential_distribution", "engine": "elmer", "part": "translator:line"}
    for name, kind, fields in (
            ("translate.json", documents.TRANSLATE, dict(function=FUNCTION, form=row.form.model_dump(mode="json"),
                                                         file=row.file, sets=sets,
                                                         attributes={**provenance, "point": {}})),
            ("attributes.json", documents.ATTRIBUTES, dict(file={**provenance, "point": "size-0.1m"}, variables={},
                                                           coordinates={})),
            ("values.json", documents.DEFS, dict(sets=sets))):
        persist.write_json(tmp_path / name, documents.make(kind, **fields))
    ran = kit.inside("postprocess", ["python", *started, "translate.py", "translate.json", "attributes.json",
                                     "values.json", "returned.json", "forms.form/nodes=nodes.nc"], tmp_path)
    assert ran.ok, ran.stdout
    (refused,) = documents.read(str(tmp_path / "returned.json"), documents.RETURNED)["refused"]
    named = Sentence.of(refused["why"]).values
    assert refused["what"] == "translator:line"
    assert [[p.text for p in named[k]] for k in ("study", "point")] == [["potential_distribution"], ["size-0.1m"]]
    assert not (tmp_path / row.file).exists()
