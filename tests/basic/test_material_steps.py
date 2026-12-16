"""A material's data under a study's steps (materials.md § 6): until a case converts a dataset or
takes it at a variable's value, a dataset held under an equivalent form, one that varies with a
variable the step does not supply, and a value whose range is not `all` under a step that supplies
none are each an error of `project check` at the assignment, saying what would be right, and
`study prep` refuses a case resting on one. A body the physics reads a property in that has no
material is an error too; a body held at a potential reads none, its engine given its map's
placeholder, and in Elmer each held body points to its own Body Force (materials.md § 6; models.md
§ 9.1). On copies of the layered capacitor template; the forms themselves and their checks are
tests/basic/test_material_forms.py's."""

from __future__ import annotations

import hashlib
import json
import tomllib
from pathlib import Path

import pytest

from tests import kit
from tests.kit import slab, this_machine  # noqa: F401 -- fixtures
from femkit.core.errors import Refused

COMPONENT = "components/slab/component.toml"
HIGH = "materials/dielectric_2/material.toml"     # the material filling the slab's `high`
LOW = "materials/dielectric_1/material.toml"      # the material filling the slab's `low`
PHYSICS = "physics/electrostatics.toml"
AT = "assign.high.datasets.relative_permittivity"  # where an assignment names the dataset the physics reads
STATED = 'convention = "real"\nsource = "a test\'s own"\n'
ROWS = "wavelength,eps\n0.5,2.25\n0.6,2.2\n"


def value(name: str, held: str = "4", form: str = "relative_permittivity", range_: str = '"all"') -> str:
    """A dataset that is a value, as a material's file writes it."""
    return f'[properties.{form}.{name}]\nvalue = {held}\n{STATED}range = {range_}\n\n'


def model(name: str) -> str:
    """A dataset that is a dispersion model, `sellmeier` in the wavelength, as a material's file writes it."""
    return (f'[properties.relative_permittivity.{name}]\nmodel = "sellmeier"\n{STATED}range = "all"\n\n'
            f'[properties.relative_permittivity.{name}.parameters]\nA = 1\n\n')


def table(name: str) -> str:
    """A dataset that is a table in the wavelength, as a material's file writes it; its file is
    `ROWS`, beside it."""
    return (f'[properties.relative_permittivity.{name}]\ntable = "{name}.csv"\n'
            f'sha256 = "{hashlib.sha256(ROWS.encode()).hexdigest()}"\ninterpolation = "linear"\n{STATED}'
            f'range = {{value = [0.5, 0.6], unit = "um"}}\n\n[properties.relative_permittivity.{name}.variable]\n'
            'name = "wavelength"\n'
            'unit = "um"\n\n')


def holding(slab: Path, *datasets: str, named: str | None = None) -> None:
    """The material filling `high` holding ``datasets`` alone, a table's file beside it, and the
    assignment of `high` naming the dataset ``named``, where one is."""
    (slab / HIGH).write_text('schema = 1\ndisplay = "Dielectric 2"\n\n' + "".join(datasets))
    (slab / "materials/dielectric_2/measured.csv").write_text(ROWS)
    text = (slab / COMPONENT).read_text()
    (slab / COMPONENT).write_text(text[:text.index("[assign.high]")] + '[assign.high]\nmaterial = "dielectric_2"\n'
                                  + (f'datasets = {{ relative_permittivity = "{named}" }}\n' if named else ""))


def at_assignment(slab: Path) -> list[tuple]:
    """Every finding `project check` makes on the component: its severity, code, key, right value
    and choices."""
    return [(i.severity, i.code, i.key, i.right, i.choices)
            for i in kit.run("project.check", project=slab.name).issues if i.file == COMPONENT]


def test_a_dataset_held_under_an_equivalent_form_is_an_error_at_the_assignment_before_prep(slab, this_machine):
    """Fails if a dataset held under an equivalent form of the property the physics reads passes
    `project check`, to be refused only by `study prep` — rather than an error `form-unconverted`
    at the assignment's `datasets.<property>`, whose choices are the datasets held as the property
    itself, what would be right — or if `study prep` writes a case resting on it, or refuses it
    as a statement missing rather than a state that does not allow it; or if a material holding
    neither the property nor a form of it is not found missing it (materials.md § 6: "A value held
    under an equivalent form is a finding of `project check` at the assignment's
    `datasets.<property>`, `form-unconverted`. The finding says what would be right: a dataset of
    the property the formulation reads. `study prep` refuses a case resting on it"; § 1: "A
    formulation that reads `relative_permittivity` takes a dataset held under an equivalent";
    core.md § 9)."""
    holding(slab, value("johnson", "2", "refractive_index"))
    assert at_assignment(slab) == [("error", "form-unconverted", AT, None, ())]
    with kit.refused(Refused, "has-findings", "component:slab"):
        kit.apply("study.prep", engine="elmer", project=slab.name, study="potential_distribution")
    assert not (slab / "cases").exists()
    holding(slab, value("constant"), value("johnson", "2", "refractive_index"), named="johnson")
    assert at_assignment(slab) == [("error", "form-unconverted", AT, None, ('"constant"',))]
    holding(slab)                                       # neither the property nor its form
    assert [(i.code, i.key) for i in kit.run("project.check", project=slab.name).issues if i.file == HIGH] == [
        ("property-missing", "properties.relative_permittivity")]


@pytest.mark.parametrize("datasets, named, choices", [
    ((table("measured"),), None, ()),
    ((model("sellmeier"),), None, ()),
    ((value("constant"), table("measured")), "measured", ('"constant"',)),
    ((value("constant", range_='{value = [400, 800], unit = "nm"}'),), None, ()),
    ((value("constant", range_='{value = [400, 800], unit = "nm"}'), value("static"), table("measured")), "constant",
     ('"static"',)),
], ids=["a table alone", "a model alone", "a table, a value beside it", "a value over a range",
        "a value over a range, beside others"])
def test_a_dataset_that_does_not_hold_under_a_stationary_step_is_an_error_naming_those_that_would(
        slab, this_machine, datasets, named, choices):
    """Fails if a dataset the stationary step would take that varies with a variable it does not
    supply — a table or a model in the wavelength — or a value whose range is not `all`, which holds
    only there and never at zero frequency, is not an error `dataset-varies` at the assignment's
    `datasets.<property>`, whose choices are the material's datasets that would hold there — a
    value of the property, its range `all`; or if `study prep` writes a case resting on it; or if a
    value whose range is `all` is a finding (materials.md § 6: "It says what would be right: a
    dataset that holds there. For a static step, that is a `value` of the property at zero
    frequency, with its range `all`"; "`study prep` refuses a case resting on such a dataset"; "A
    `value` whose range is not `all` … is refused under a static step the same way"; material-data.md
    § 7)."""
    holding(slab, *datasets, named=named)
    assert at_assignment(slab) == [("error", "dataset-varies", AT, None, choices)]
    with kit.refused(Refused, "has-findings", "component:slab"):
        kit.apply("study.prep", engine="elmer", project=slab.name, study="potential_distribution")
    assert not (slab / "cases").exists()
    holding(slab, value("constant"))
    assert at_assignment(slab) == []


def unassigning(slab: Path, group: str) -> None:
    """The slab's component assigning no material to ``group``: its `[assign.<group>]` table taken
    out."""
    text = (slab / COMPONENT).read_text()
    start = text.index(f"[assign.{group}]")
    end = text.find("\n[assign.", start + 1)
    (slab / COMPONENT).write_text(text[:start] + (text[end + 1:] if end >= 0 else ""))


def placeholder(engine: str) -> float:
    """The placeholder ``engine``'s map gives a relative permittivity unspecified in a body: its `body`
    row's `unspecified` (translation.md § 6.2)."""
    rows = dict(kit.shipped("engines")[engine].maps["electrostatics"].rows())
    return rows[("properties", "relative_permittivity", "body")].unspecified.value


@pytest.mark.parametrize("high", [
    lambda slab: None,
    lambda slab: holding(slab),
    lambda slab: holding(slab, table("measured")),
    lambda slab: unassigning(slab, "high"),
    lambda slab: holding(slab, "[properties.relative_permittivity]\n"),
], ids=["its own value", "no property", "a table in the wavelength", "no material", "a property with no dataset"])
def test_a_body_held_at_a_potential_reads_no_property_and_its_engine_gets_the_maps_placeholder(slab, this_machine,
                                                                                                high):
    """Fails if a body a physics holds at a potential — the slab's `high`, its right side's condition
    moved onto it — is held to the property its formulation reads: a finding where its material lacks
    it, holds no dataset of it, holds one only a wavelength gives, or where the body has no material
    at all; or if a case holds any dataset of its material, so its data would make a new case; or if
    its engine is not given its map's placeholder in that body alone, the other body keeping its own
    value (materials.md § 6: "none of the steps above is done for that body … each property there is
    unspecified … Where an engine's input needs a value there, its map's placeholder is written";
    models.md § 4.3; translation.md § 6.2, `unspecified`)."""
    kit.rewrite(slab / PHYSICS, "[conditions.right]", "[conditions.high]")
    held = placeholder("ngsolve")
    low = 2 if held == 1 else 1                 # the other body's own value, apart from the placeholder
    kit.rewrite(slab / LOW, "value = 1", f"value = {low}")
    high(slab)
    errors = [i for i in kit.run("project.check", project=slab.name).issues if i.severity == "error"]
    assert errors == []
    assert kit.apply("study.prep", engine="ngsolve", project=slab.name, study="potential_distribution").ok()
    (case,) = [json.loads(f.read_text()) for f in (slab / "cases" / "potential_distribution").glob("*/case.json")]
    assign = case["component"]["assign"]
    assert assign.get("high", {}).get("properties", {}) == {} and "relative_permittivity" in assign["low"]["properties"]
    (tables,) = (slab / "runs" / "potential_distribution" / "local" / "solve").glob("*/tables.toml")
    coefficient = tomllib.loads(tables.read_text())["steps"]["potential"]["electrostatics"]["coefficient"]
    assert coefficient.get("high", {}).get("relative_permittivity") == held
    assert coefficient["low"]["relative_permittivity"] == low


def test_the_parameters_list_every_line_the_engine_reads_each_as_whose_value_it_is(slab, this_machine):
    """Fails if a solve's parameters leave out a line the engine reads that is not the person's — a fixed
    line, a line left out — or say a held body's placeholder as asked rather than as the map's
    (models.md § 9.1, `parameters`: "a default and a fixed line their value as both … a line left out
    what was asked, and that it was not written; a held body's placeholder the map's value as its
    default, and nothing asked"). The slab's `high` held at 1 V, and its face `middle` filled with a
    material, which Elmer leaves out."""
    kit.rewrite(slab / PHYSICS, "[conditions.right]", "[conditions.high]")
    component = slab / COMPONENT
    component.write_text(component.read_text() + '\n[assign.middle]\nmaterial = "dielectric_1"\n')
    assert kit.apply("study.prep", engine="elmer", project=slab.name, study="potential_distribution").ok()
    (held,) = (slab / "runs" / "potential_distribution" / "local" / "solve").glob("*/parameters.json")
    rows = json.loads(held.read_text())["rows"]
    engine = kit.shipped("engines")["elmer"]
    fixed = [*engine.declared.fixed, *engine.maps["electrostatics"].fixed]
    assert sorted(r["keyword"] for r in rows if r["handle"].startswith("fixed:")) == sorted(f.keyword for f in fixed)
    (middle,) = [r for r in rows if r["handle"] == "material:middle:relative_permittivity"]
    assert (middle["written"], middle["asked"] is not None) == (False, True)
    (high,) = [r for r in rows if r["handle"] == "material:high:relative_permittivity"]
    assert (high["asked"], float(high["default"])) == (None, placeholder("elmer"))


def test_a_body_left_without_a_material_where_the_physics_reads_it_is_an_error_and_prep_refused(slab, this_machine):
    """Fails if a body the physics reads a property in, which the component assigns no material — the
    slab's `low`, `high` not held — passes `project check` and prep, to fail only in the solve, where
    femkit's library for NGSolve refuses a body with no value and what Elmer does is not measured;
    rather than one error `unassigned` at the component's `assign` naming the body, and `study prep`
    refused (materials.md § 6: "A body the component promises that it assigns no material, while the
    study's formulation reads a property there, is an error of `project check` at the component's
    `assign`, `unassigned`, naming the body … `study prep` refuses a case resting on it")."""
    unassigning(slab, "low")
    found = [i for i in kit.run("project.check", project=slab.name).issues if i.severity == "error"]
    assert [(i.code, i.file, i.key, i.label) for i in found] == [("unassigned", COMPONENT, "assign", "low")]
    assert {"low", "potential_distribution"} <= set(kit.apart(found[0].sentence))
    with kit.refused(Refused, "has-findings", "component:slab"):
        kit.apply("study.prep", engine="ngsolve", project=slab.name, study="potential_distribution")
    assert not (slab / "cases").exists()


def test_each_body_held_at_a_potential_points_to_the_body_force_holding_its_own_value_in_elmer(slab, this_machine):
    """Fails if, in the Elmer input `study prep` writes, a body held at a potential — the bowtie's two
    arms, held at +1 V and -1 V, beside a body held by nothing, which sorts before them — points by its
    `Body Force` to a section holding another body's value, or to none, or the body held by nothing
    points to one: two electrodes swapped, or one dropped, give a wrong field without a word
    (models.md § 9.1, "A body held at a potential": "Elmer, in the body's Body Force section, by the
    variable's own name, `Potential = v`"; ElmerSolver Manual § 8.1)."""
    component = slab / COMPONENT
    text = component.read_text()
    component.write_text(text[:text.index("[assign.low]")].replace("sides = 1\n", "sides = 1\ngap = 2\n")
                         + '[assign.gap]\nmaterial = "dielectric_1"\n')
    held = {"low": 1.0, "high": -1.0}
    with open(slab / PHYSICS, "a") as f:
        f.write("".join(f'\n[conditions.{body}]\nkind = "potential"\nvalue = {{value = {v}, unit = "V"}}\n'
                        for body, v in held.items()))
    assert kit.apply("study.prep", engine="elmer", project=slab.name, study="potential_distribution").ok()
    (written,) = (slab / "runs" / "potential_distribution" / "local" / "solve").glob("*/case.sif")
    sif = kit.sections(written.read_text())
    bodies = {fields["Name"].strip('"'): fields for heading, fields in sif.items()
              if heading.split()[0] == "Body" and heading.split()[-1].isdigit() and len(heading.split()) == 2}
    assert sorted(bodies) == ["gap", "high", "low"]
    pointed = {body: sif.get(f"Body Force {bodies[body].get('Body Force')}", {}).get("Potential") for body in held}
    assert pointed == {body: repr(v) for body, v in held.items()} and "Body Force" not in bodies["gap"], (
        pointed, bodies["gap"])
