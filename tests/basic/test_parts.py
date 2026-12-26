"""`project check` over the parts the models package owns (models.md §§ 3, 5, 11.1; projects.md
§ 3): each part's own rules, its formulation's, and each study's pairing read from the contracts —
every finding at the file and key the person opens, with what would be right. On copies of the
templates."""

from __future__ import annotations

import shutil

import pytest

from tests import kit
from tests.kit import laplace, translated  # noqa: F401 -- fixtures
from femkit.core.schema import described
from femkit.models.study import Axis

VALUES = "values = [0.1, 0.05, 0.025]\n"            # the Laplace study's one axis's values, then its unit
#: The Laplace study's one axis's values and unit, after which an axis is added.
AXIS = VALUES + f'# {described(Axis.model_fields["unit"])}\nunit = "m"\n'
SIZE = 'size = {value = 0.1, unit = "m"}'           # the Laplace recipe's size
LEFT = 'value = {value = 0, unit = "V"}'             # the Laplace physics' left side's potential
STEP = 'kind = "stationary"\n'                        # the Laplace study's one step's last key


#: The template id of the Laplace square with the small test project's translators (`kit.translators`).
TRANSLATED = "translated"


def check(tmp_path, template: str, file: str, old: str, new: str):
    """``template`` copied — `translated`, the Laplace square with the small test project's
    translators — ``file`` of it changed, and checked."""
    name = "laplace_square" if template == TRANSLATED else template
    folder = kit.copy_template(tmp_path / "projects", name)
    if template == TRANSLATED:
        kit.translators(folder)
    kit.rewrite(folder / file, old, new)
    return kit.run("project.check", project=name).issues


def found(issues) -> list[tuple]:
    return [(i.code, i.subject, i.file, i.key, i.right, i.choices) for i in issues]


@pytest.mark.parametrize("template, file, old, new, finding", [
    # a physics: its formulation, its meanings, each condition's kind and the parameters it lists
    ("laplace_square", "physics/electrostatics.toml", 'formulation = "electrostatics"', 'formulation = "magnetics"',
     ("no-such-formulation", "physics:electrostatics:formulation", "formulation", None, ('"electrostatics"',))),
    ("laplace_square", "physics/electrostatics.toml", '2 = "per unit depth"', '2 = "flat"',
     ("no-such-meaning", "physics:electrostatics:meaning.2", "meaning.2", None, ('"axisymmetric"', '"per unit depth"'))),
    ("laplace_square", "physics/electrostatics.toml", '2 = "per unit depth"', '4 = "per unit depth"',
     ("no-such-dimension", "physics:electrostatics:meaning.4", "meaning.4", None, ('"2"', '"3"'))),
    ("laplace_square", "physics/electrostatics.toml", 'kind = "insulating"', 'kind = "interfac"',   # the nearest first
     ("no-such-kind", "physics:electrostatics:conditions.sides.kind", "conditions.sides.kind", None,
      ('"interface"', '"surface_charge"', '"potential"', '"insulating"', '"normal_flux"'))),
    ("laplace_square", "physics/electrostatics.toml", 'kind = "insulating"', 'kind = "insulating"\ncharge = "1 C"',
     ("unknown-parameter", "physics:electrostatics:conditions.sides.charge", "conditions.sides.charge", None, ())),
    ("laplace_square", "physics/electrostatics.toml", 'value = "bias"', "",
     ("missing-parameter", "physics:electrostatics:conditions.right.value", "conditions.right.value", None, ())),
    ("laplace_square", "physics/electrostatics.toml", 'value = {value = 0, unit = "V"}', 'value = {value = 0, unit = "m"}',
     ("wrong-dimension", "physics:electrostatics:conditions.left.value", "conditions.left.value", None, ())),
    ("laplace_square", "physics/electrostatics.toml", 'value = "bias"', 'value = "bias * nothing"',
     ("bad-quantity", "physics:electrostatics:conditions.right.value", "conditions.right.value", None, ())),
    # a study: a physics named as a key the tables' layout gives a step, whatever engine solves it
    ("laplace_square", "studies/potential_distribution.toml", 'physics = "electrostatics"', 'physics = "numerics"',
     ("reserved-name", "study:potential_distribution:steps.potential.physics", "steps.potential.physics", None, ())),
    # an observables part: an observable's unit
    ("laplace_square", "observables/midpoint_potential/observables.toml", 'unit = "V"', 'unit = "Vx"',
     ("bad-unit", "observables:midpoint_potential:observables.potential_centre.unit", "observables.potential_centre.unit",
      None, ())),
    # the project file: the parts it names, a part it does not
    ("laplace_square", "project.toml", 'components = ["square"]', 'components = ["square", "round"]',
     ("no-such-part", "project:components", "components", None, ('"square"',))),
    ("laplace_square", "project.toml", 'studies = ["potential_distribution"]', 'studies = []',
     ("not-named", "project:studies", "studies", '["potential_distribution"]', ())),
])
def test_a_part_breaking_its_own_rule_is_a_finding_at_its_file_and_key(tmp_path, template, file, old, new, finding):
    """Fails if a physics, an observables part or the project file breaking a rule of its own or
    its formulation's — or a study naming its step's physics by a key the tables' layout gives a step,
    `kind`, `physics`, `takes_from` or `numerics` — is not one finding with its code, at its file and
    key, with the one value that would be right or the choices (models.md §§ 3, 5.2; projects.md § 3;
    core.md § 10; translation.md § 4: "The keys the tables' layout gives a step … are never the name
    of a physics … `project check` says so at the physics, whatever engine solves it")."""
    code, subject, key, right, choices = finding
    assert (code, subject, file, key, right, choices) in found(check(tmp_path, template, file, old, new))


@pytest.mark.parametrize("template, file, old, new, finding", [
    # a text where a quantity belongs: the table to write, where it reads as a number and a unit
    ("laplace_square", "mesh/uniform.toml", SIZE, 'size = "0.1 m"',
     ("bad-quantity", "mesh:uniform:size", "size", '{value = 0.1, unit = "m"}', ())),
    ("laplace_square", "physics/electrostatics.toml", LEFT, 'value = "0 V"',
     ("bad-quantity", "physics:electrostatics:conditions.left.value", "conditions.left.value",
      '{value = 0, unit = "V"}', ())),
    ("layered_capacitor", "materials/dielectric_2/material.toml", "value = 4", 'value = "4"',
     ("bad-quantity", "material:dielectric_2:properties.relative_permittivity.demo_value.value",
      "properties.relative_permittivity.demo_value.value", "4", ())),
    # a definition's name: one the project defines, of the field's dimension
    ("laplace_square", "physics/electrostatics.toml", 'value = "bias"', 'value = "biass"',
     ("bad-quantity", "physics:electrostatics:conditions.right.value", "conditions.right.value", '"bias"', ())),
    ("laplace_square", "mesh/uniform.toml", SIZE, 'size = "breadth"',
     ("bad-quantity", "mesh:uniform:size", "size", None, ('"side"',))),
    ("laplace_square", "physics/electrostatics.toml", 'value = "bias"', 'value = "side"',
     ("wrong-dimension", "physics:electrostatics:conditions.right.value", "conditions.right.value", None, ())),
    ("laplace_square", "mesh/uniform.toml", SIZE, 'size = "bias"',
     ("wrong-dimension", "mesh:uniform:size", "size", None, ())),
    # a plain number where a unit belongs: the table it would be, in the unit the field is stated in
    ("laplace_square", "physics/electrostatics.toml", LEFT, "value = 0",
     ("wrong-dimension", "physics:electrostatics:conditions.left.value", "conditions.left.value",
      '{value = 0, unit = "V"}', ())),
    # a name among a range's numbers, where a material cites no definition
    ("laplace_square", "materials/vacuum/material.toml", 'range = "all"', 'range = {value = ["side", 2], unit = "m"}',
     ("bad-quantity", "material:vacuum:properties.relative_permittivity.definition.range",
      "properties.relative_permittivity.definition.range", None, ())),
], ids=["a recipe's size as text", "a condition's value as text", "a material's value as text",
        "a definition misspelled", "a definition close to none", "a definition of another dimension", "a size naming a potential",
        "a number with no unit", "a range naming a definition"])
def test_a_quantity_is_written_in_the_one_form_and_a_text_is_a_finding_saying_the_table(tmp_path, template, file,
                                                                                        old, new, finding):
    """Fails if a quantity written as a text is read rather than a finding naming the table to
    write; if a definition's name a field may cite is not checked to exist and to be of the
    field's dimension — a misspelled one offering the definition closest to it as its right value,
    one close to none the definitions of the value's dimension as its choices, never `bias`, a
    potential, for a size — or if a plain number where a unit belongs is not a finding offering the
    table in the unit the field is stated in (core.md § 11: "Where the field may cite one, it may
    instead hold a definition's name"; "The definition's dimension is checked against the
    field's"; "A text where a quantity belongs is a finding, which says the table to write";
    § 10: "Where several would do, they are `choices`")."""
    code, subject, key, right, choices = finding
    assert (code, subject, file, key, right, choices) in found(check(tmp_path, template, file, old, new))


@pytest.mark.parametrize("template, file, old, new, key, right, choices", [
    ("laplace_square", "mesh/uniform.toml", SIZE, 'szie = {value = 0.1, unit = "m"}', "szie", None, ("size", "sizes")),
    ("laplace_square", "studies/potential_distribution.toml", 'family = "lagrange"', 'family = "lagrnge"',
     "numerics.element.family", None, ('"lagrange"', '"nedelec"')),
    ("laplace_square", "mesh/uniform.toml", "schema = 3", "schema = 2", "schema", "3", ()),
    ("laplace_square", "mesh/uniform.toml", "order = 1", "order = 3", "order", None, ("1", "2")),
    ("laplace_square", "studies/potential_distribution.toml", 'family = "lagrange"', "", "numerics.element", None, ()),
    ("layered_capacitor", "observables/layer_energies/observables.toml", 'function = "energy_low"',
     'function = "energy_low"\nunits = "J/m"', "observables.energy_low.units", None, ()),
    ("laplace_square", "studies/potential_distribution.toml", "[steps.potential]", "[steps.Solve]", "steps.Solve",
     None, ()),
    ("laplace_square", "studies/potential_distribution.toml", VALUES, "values = [[1]]\n",
     'axes."mesh:uniform:size".values[0]', None, ()),
    ("layered_capacitor", "materials/dielectric_2/material.toml", "value = 4", "value = [4]",
     "properties.relative_permittivity.demo_value.value", None, ()),
    (TRANSLATED, "translators/line/translator.toml", 'file = "along_line.nc"', 'file = "along line.nc"',
     'gives."form/along_line".file', None, ()),
], ids=["a misspelled key", "a misspelled value", "the one value that is right", "a value outside its list",
        "a missing key", "an observable's key", "a table's key", "a quoted key, no member fitting", "a material's value",
        "a translator's form file no path in its run"])
def test_a_part_that_does_not_load_says_at_the_key_what_would_be_right(tmp_path, template, file, old, new, key, right,
                                                                       choices):
    """Fails if a part that does not load is not one finding at the key the person wrote wrong,
    written as its file writes it — no mark of the validator's own, a union's member or `[key]`, in
    it; a key TOML quotes, quoted; the members of a union that each refuse a value one finding —
    with what would be right: a misspelled key at itself, not also a missing one, with the keys its
    table may still take, the closest first; a value outside its list with those values, the
    closest first, or the one that is right; a missing key at its table; a translator's form row held
    to an artifact row's own rules (projects.md § 6: "A part that does not load gives one finding for
    each problem, at its key. Each says plainly what would be right there"; core.md §§ 2, 10;
    workflow.md § 2.2: "An artifact's `file` is its path in the run")."""
    issues = [i for i in check(tmp_path, template, file, old, new) if i.code == "unloadable"]
    assert [(i.file, i.key, i.right) for i in issues] == [(file, key, right)]
    assert issues[0].choices[:len(choices)] == choices


@pytest.mark.parametrize("old, new, finding", [
    ('mesh = "uniform"', 'mesh = "fine"',
     ("no-such-part", "study:potential_distribution:mesh", "mesh", None, ('"uniform"',))),
    ('display = ["m", "V", "V/m"]', 'display = ["m", "Vx"]',
     ("bad-unit", "study:potential_distribution:display", "display", None, ())),
    (STEP, 'kind = "frequency"\n',
     ("unsupported-kind", "study:potential_distribution:steps.potential.kind", "steps.potential.kind", None,
      ('"stationary"',))),
    # steps taking from each other (models.md § 4.5)
    (STEP, STEP + 'takes_from = { charge_density = "solv.potential" }\n\n[steps.other]\nphysics = "electrostatics"\n'
     + STEP + '\n[steps.third]\nphysics = "electrostatics"\n' + STEP,
     ("no-such-step", "study:potential_distribution:steps.potential.takes_from.charge_density",
      "steps.potential.takes_from.charge_density", None, ('"other.potential"', '"third.potential"'))),
    (STEP, STEP + 'takes_from = { a = "again.heat" }\n\n[steps.again]\nphysics = "electrostatics"\n' + STEP,
     ("no-such-quantity", "study:potential_distribution:steps.potential.takes_from.a", "steps.potential.takes_from.a",
      None,
      ('"again.potential"', '"again.displacement"', '"again.electric_field"', '"again.energy_density"'))),
    (STEP, STEP + 'takes_from = { a = "again.potential" }\n\n[steps.again]\nphysics = "electrostatics"\n' + STEP
     + 'takes_from = { b = "potential.potential" }\n',
     ("step-circle", "study:potential_distribution:steps.potential.takes_from", "steps.potential.takes_from", None, ())),
    # axes, each by the address of what it varies (models.md § 5.1)
    ('[axes."mesh:uniform:size"]', '[axes."mesh:uniform:nowhere"]',
     ("bad-axis", 'study:potential_distribution:axes."mesh:uniform:nowhere"', 'axes."mesh:uniform:nowhere"', None, ())),
    ('[axes."mesh:uniform:size"]', '[axes.bias]',                    # no address: the one it most likely means
     ("bad-axis", "study:potential_distribution:axes.bias", "axes.bias", '"project:definitions.bias"', ())),
    (AXIS, AXIS + '\n[axes."project:definitions.side"]\nvalues = [1, "1 V"]\nunit = "m"\n',
     ("bad-axis-value", 'study:potential_distribution:axes."project:definitions.side".values',
      'axes."project:definitions.side".values', None, ())),
    (AXIS, AXIS + '\n[axes."study:potential_distribution:numerics.element.degree"]\nvalues = [1, 0]\n',
     ("bad-axis-value", 'study:potential_distribution:axes."study:potential_distribution:numerics.element.degree".values',
      'axes."study:potential_distribution:numerics.element.degree".values', None, ())),
    (AXIS, AXIS + '\n[axes."component:square:assign.domain.datasets.relative_permittivity"]\n'
                  'values = ["definition", "other"]\n',
     ("bad-axis-value",
      'study:potential_distribution:axes."component:square:assign.domain.datasets.relative_permittivity".values',
      'axes."component:square:assign.domain.datasets.relative_permittivity".values', None, ('"definition"',))),
])
def test_a_study_breaking_its_own_rule_is_a_finding_at_its_key(tmp_path, old, new, finding):
    """Fails if a study naming a part the project lacks or a unit that does not read, asking a kind
    its formulation does not support, taking from a step that is not there — the study's other
    steps, each with the quantity it names, its choices — a quantity it does not derive or in a
    circle, or with an axis that does not resolve or whose value its target refuses, is not that
    finding at the study's key (models.md §§ 4.5, 5.1; core.md § 10: "Where several would do, they
    are `choices`")."""
    code, subject, key, right, choices = finding
    assert (code, subject, "studies/potential_distribution.toml", key, right, choices) in found(
        check(tmp_path, "laplace_square", "studies/potential_distribution.toml", old, new))




PHYSICS, SQUARE = "physics/electrostatics.toml", "components/square/component.toml"


@pytest.mark.parametrize("changes, finding", [
    ([(PHYSICS, "[conditions.sides]", "[conditions.side]")],
     ("not-promised", "physics:electrostatics:conditions.side", "conditions.side", "side",
      ('"sides"', '"left"', '"right"', '"domain"'))),
    ([(PHYSICS, "[conditions.sides]", "[conditions.top]")],
     ("not-promised", "physics:electrostatics:conditions.top", "conditions.top", "top",
      ('"left"', '"right"', '"domain"', '"sides"'))),
    ([(PHYSICS, 'kind = "insulating"\n',
       'kind = "insulating"\n\n[sources.charge]\nkind = "charge_density"\non = "middle"\n'
       'value = {value = 1, unit = "C/m^3"}\n')],
     ("not-promised", "physics:electrostatics:sources.charge.on", "sources.charge.on", "middle",
      ('"sides"', '"left"', '"domain"', '"right"'))),
    ([(PHYSICS, '2 = "per unit depth"', '3 = "full"')],
     ("no-meaning", "physics:electrostatics:meaning.2", "meaning.2", None, ('"per unit depth"', '"axisymmetric"'))),
    # a kind on a group of a level it does not stand on (models.md § 4.3)
    ([(PHYSICS, "[conditions.sides]", '[conditions.domain]\nkind = "insulating"\n\n[conditions.sides]')],
     ("wrong-level", "physics:electrostatics:conditions.domain", "conditions.domain", "domain",
      ('"left"', '"right"', '"sides"'))),
    ([(PHYSICS, 'kind = "insulating"\n',
       'kind = "insulating"\n\n[sources.charge]\nkind = "charge_density"\non = "left"\n'
       'value = {value = 1, unit = "C/m^3"}\n')],
     ("wrong-level", "physics:electrostatics:sources.charge.on", "sources.charge.on", "left", ('"domain"',))),
    ([(SQUARE, "sides = 1\n", "sides = 1\ncorner = 0\n"),
      (PHYSICS, "[conditions.sides]",
       '[conditions.corner]\nkind = "potential"\nvalue = {value = 0, unit = "V"}\n\n[conditions.sides]')],
     ("wrong-level", "physics:electrostatics:conditions.corner", "conditions.corner", "corner",
      ('"domain"', '"left"', '"right"', '"sides"'))),
], ids=["a misspelled group", "a group not promised", "a source on a group not promised",
        "no meaning for the dimension", "a face kind on a body", "a body kind on a face", "a potential on a point"])
def test_what_the_pairing_finds_in_a_physics_is_said_once_at_the_physics_key(tmp_path, changes, finding):
    """Fails if a physics a study pairs with a component that does not promise a group it names, or
    which states no meaning for the component's dimension, is not one finding at the physics' key
    that names it — every group the component promises, or the meanings that would do, its
    choices — or is said on the study as well, so the physics shows complete (models.md § 5.1: "The
    pairing is checked before anything runs, and said once, in the file that needs changing, at the
    key that names what is wrong"); or a condition or a source on a group of a level its kind does not
    stand on is not one `wrong-level` error at the physics' key, the component's groups at the kind's
    levels its choices (models.md §§ 4.3, 5.1)."""
    folder = kit.copy_template(tmp_path / "projects", "laplace_square")
    for file, old, new in changes:
        kit.rewrite(folder / file, old, new)
    result = kit.run("project.check", project="laplace_square")
    code, subject, key, label, choices = finding
    assert [(i.code, i.subject, i.file, i.key, i.label, set(i.choices)) for i in result.issues
            if i.severity == "error"] == [(code, subject, PHYSICS, key, label, set(choices))]
    states = {p.part: p.state for p in result.parts}
    assert states["physics:electrostatics"] == "errors" and states["study:potential_distribution"] != "errors"


def test_a_kinds_level_is_judged_by_each_studys_own_component_and_said_once(tmp_path):
    """Fails if a condition whose kind stands on a face, on a group that is a face in one study's
    component and a body in two others', is not one `wrong-level` error at the physics' key naming
    the two studies where it is wrong and their component — never the study where the group is a face
    — or is said once for each study: a physics serves several components, so a key may be right in
    one study and wrong in another, and one problem is one finding (models.md § 5.1: "It is given once
    per key and code, however many studies show it, and its one message names each study where it is
    wrong, with its component"; core.md § 10)."""
    folder = kit.copy_template(tmp_path / "projects", "laplace_square")
    strip = folder / "components" / "strip"
    shutil.copytree(folder / "components" / "square", strip)
    kit.rewrite(strip / "component.toml", "sides = 1\n", "sides = 2\n")
    study = (folder / STUDY).read_text()
    for name in ("second", "third"):
        (folder / "studies" / f"{name}.toml").write_text(study.replace('component = "square"', 'component = "strip"'))
    kit.rewrite(folder / PROJECT, 'components = ["square"]', 'components = ["square", "strip"]')
    kit.rewrite(folder / PROJECT, 'studies = ["potential_distribution"]',
                'studies = ["potential_distribution", "second", "third"]')
    (found,) = [i for i in kit.run("project.check", project="laplace_square").issues if i.code == "wrong-level"]
    assert (found.file, found.key, found.label) == (PHYSICS, "conditions.sides", "sides")
    named = set(kit.apart(found.sentence))
    assert {"second", "third", "strip"} <= named and "potential_distribution" not in named, named


MESH, STUDY, PROJECT = "mesh/uniform.toml", "studies/potential_distribution.toml", "project.toml"
VACUUM = "materials/vacuum/material.toml"
SIDE = '[axes."project:definitions.side"]\nvalues = '
DEGREE = '[axes."study:potential_distribution:numerics.element.degree"]\nvalues = '
DATASET = '[axes."component:square:assign.domain.datasets.relative_permittivity"]\nvalues = '


@pytest.mark.parametrize("changes, wrong", [
    # a recipe's value: the key it varies holds a value that does not read; another key does not;
    # the recipe does not load
    ([(MESH, SIZE, 'size = {value = 0.1, unit = "furlong"}')], []),
    ([(MESH, SIZE, "size = 0.1")], []),
    ([(MESH, "# growth = 0.5", 'growth = "1 furlong"'), (STUDY, "0.05, ", '"1 V", ')], ["1 V"]),
    ([(MESH, "order = 1", "order = 7")], []),
    # a definition: the one it varies does not read; another does not
    ([(PROJECT, 'unit = "m"', 'unit = "furlong"'), (STUDY, AXIS, AXIS + SIDE + '[1, 2]\nunit = "m"\n')], []),
    ([(PROJECT, 'unit = "V"', 'unit = "furlong"'), (STUDY, AXIS, AXIS + SIDE + '[1, "1 V"]\nunit = "m"\n')], ["1 V"]),
    # a numerics field: the study's own other key is wrong
    ([(STUDY, 'display = ["m", "V", "V/m"]', 'display = ["Vx"]'), (STUDY, AXIS, AXIS + DEGREE + "[1, 2]\n")], []),
    ([(STUDY, 'display = ["m", "V", "V/m"]', 'display = ["Vx"]'), (STUDY, AXIS, AXIS + DEGREE + "[1, 0]\n")], ["0"]),
    # a material's dataset: its material's value does not read; the material does not load
    ([(VACUUM, "value = 1", 'value = {value = 1, unit = "furlong"}'), (STUDY, AXIS, AXIS + DATASET + '["definition"]\n')],
     []),
    ([(VACUUM, 'display = "Vacuum"', "display = 1"), (STUDY, AXIS, AXIS + DATASET + '["definition"]\n')], []),
    ([(VACUUM, "value = 1", 'value = {value = 1, unit = "furlong"}'),
      (STUDY, AXIS, AXIS + DATASET + '["definition", "x"]\n')],
     ["x"]),
], ids=["recipe: its own key", "recipe: its own key, no unit", "recipe: another key", "recipe: not loading", "definition: its own",
        "definition: another", "numerics: another key", "numerics: a wrong value", "dataset: its material's value",
        "dataset: its material not loading", "dataset: a wrong one"])
def test_an_axis_is_blamed_only_for_a_value_that_fails_in_its_keys_place(tmp_path, changes, wrong):
    """Fails if an axis value is a finding because the part it varies has a finding of its own —
    its file does not load, another of its keys, or the value it holds now, does not read — which
    that part's own finding already names; or if a value that itself fails in its key's place —
    another dimension, a dataset the material does not hold, a degree below 1 — is not one; for
    every kind of axis: a definition, a recipe's value, a numerics field, a material's dataset
    (models.md § 5.1: an axis's values checked against what they vary)."""
    folder = kit.copy_template(tmp_path / "projects", "laplace_square")
    for file, old, new in changes:
        kit.rewrite(folder / file, old, new)
    issues = kit.run("project.check", project="laplace_square").issues
    assert [i.label for i in issues if i.code in ("bad-axis", "bad-axis-value") and i.file == STUDY] == wrong
    assert any(i.severity == "error" and not i.subject.startswith("study:potential_distribution:axes") for i in issues)


UNLOADABLE_FIRST = ('[[rules]]\nstate = "unloadable"\nwhen = "not loads"\n\n'
                    '[[rules]]\nstate = "errors"\nwhen = "errors"\n')
ERRORS_FIRST = ('[[rules]]\nstate = "errors"\nwhen = "errors"\n\n'
                '[[rules]]\nstate = "unloadable"\nwhen = "not loads"\n')


def test_each_parts_state_is_observed_by_the_rules_its_table_declares(definitions, tmp_path):
    """Fails if `project check` gives a part's state otherwise than by the first rule that holds
    of those `femkit/data/states/part.toml` declares, in their order: a recipe whose file does not
    load — an error on it — is `unloadable` by the shipped table, and `errors` once a table of the
    test's own puts that rule first (projects.md § 8: "It is observed by the rules that
    `femkit/data/states/part.toml` declares, in this order"; core.md § 7)."""
    folder = kit.copy_template(tmp_path / "projects", "laplace_square")
    kit.rewrite(folder / "mesh" / "uniform.toml", SIZE, "size = ")

    def states() -> dict[str, str]:
        return {p.part: p.state for p in kit.run("project.check", project="laplace_square").parts}

    assert (states()["mesh:uniform"], states()["physics:electrostatics"]) == ("unloadable", "complete")
    kit.rewrite(definitions / "states" / "part.toml", UNLOADABLE_FIRST, ERRORS_FIRST)
    assert (states()["mesh:uniform"], states()["physics:electrostatics"]) == ("errors", "complete")


def test_a_material_lacking_a_property_the_physics_reads_is_a_finding_on_the_material(tmp_path):
    """Fails if a study pairs a physics with a component whose material holds no dataset of a
    property the formulation reads, and `project check` does not say so at the material's key for
    that property (models.md §§ 3, 5.1: the materials' properties the formulation needs, said in
    the file that needs changing)."""
    folder = kit.copy_template(tmp_path / "projects", "laplace_square")
    (folder / "materials" / "vacuum" / "material.toml").write_text('schema = 1\ndisplay = "Vacuum"\n\n[properties]\n')
    issues = kit.run("project.check", project="laplace_square").issues
    assert [(i.subject, i.file, i.key) for i in issues if i.severity == "error"] == [
        ("material:vacuum:properties.relative_permittivity", "materials/vacuum/material.toml",
         "properties.relative_permittivity")]


def test_a_project_file_that_does_not_load_is_its_own_finding_alone(tmp_path):
    """Fails if, while the project file does not load, a part using a definition — a physics'
    value, an observable's point, a recipe's size — has a finding of its own about it: what the
    definitions hold is not known, and the project file's own finding says why (models.md § 3;
    projects.md § 6: "A value using a definition that does not resolve gets no finding here,
    because that definition's own finding says why")."""
    folder = kit.copy_template(tmp_path / "projects", "laplace_square")
    kit.rewrite(folder / "mesh" / "uniform.toml", SIZE, 'size = "side"')
    kit.rewrite(folder / "project.toml", "[definitions]\n", "[definitions\n")
    result = kit.run("project.check", project="laplace_square")
    assert [(i.code, i.file) for i in result.issues if i.severity != "info"] == [("unloadable", "project.toml")]
    states = {p.part: p.state for p in result.parts}
    assert {states[p] for p in ("physics:electrostatics", "observables:midpoint_potential",
                                "mesh:uniform")} == {"complete"}


def test_a_name_the_project_file_misspells_has_the_list_put_right_as_its_one_finding(tmp_path):
    """Fails if a study the project file names that has no file, close to one there, is not one
    finding whose right value is the list with the misspelling replaced — `["potential_distribution"]`,
    never `["potential_distributon", "potential_distribution"]` — or the study it means is said, besides,
    to be not named (projects.md § 3: "A name with no file is a finding with its fix"; core.md § 10)."""
    issues = check(tmp_path, "laplace_square", "project.toml", 'studies = ["potential_distribution"]',
                   'studies = ["potential_distributon"]')
    assert [(i.code, i.key, i.right, i.choices) for i in issues if i.severity != "info"] == [
        ("no-such-part", "studies", '["potential_distribution"]', ())]


@pytest.mark.parametrize("old, new, finding", [
    (STEP, 'kind = "frequency"\n', ("unsupported-kind", "steps.potential.kind", ('"stationary"',))),
    ('family = "lagrange"', 'family = "nedelec"', ("wrong-element", "numerics.element.family", ('"lagrange"',))),
], ids=["a step kind", "an element family"])
def test_a_step_kind_or_an_element_its_formulation_cannot_take_is_a_finding_whatever_the_component(
        tmp_path, old, new, finding):
    """Fails if a step asking a kind its physics' formulation does not support, or a study whose
    element family builds another function space than the formulation's unknown — a Nédélec element,
    H(curl), for electrostatics' potential in H1 — is a finding only while the study's component is
    there to pair, or offers other choices than what would do: each is the study's own, held to its
    step's formulation (models.md § 5.1: "The step kind and the element family are the study's own,
    each held to its step's formulation whether or not its component is there"; § 6.4: "A study whose
    element family builds another space than the unknown of a formulation its steps solve is an error
    of `project check`, `wrong-element`, at the study's `numerics.element.family`")."""
    folder = kit.copy_template(tmp_path / "projects", "laplace_square")
    kit.rewrite(folder / STUDY, old, new)
    kit.rewrite(folder / STUDY, 'component = "square"', 'component = "round"')
    issues = kit.run("project.check", project="laplace_square").issues
    assert "component" in [i.key for i in issues if i.code == "no-such-part"]
    code, key, choices = finding
    assert [(i.file, i.key, i.choices) for i in issues if i.code == code] == [(STUDY, key, choices)]


#: The small test project's files a translator's case rewrites (`kit.translators`).
LINE_FIELD, FIELD, SPARE = ("observables/line_field/observables.toml", "translators/field/translator.toml",
                            "translators/spare/translator.toml")
#: `line_field`'s one key naming forms, and the forms its chains reach, as a finding's choices write them.
TAKES_FORMS = ("no-such-form", "error", "observables:line_field:observables.field_centre.takes.forms", LINE_FIELD,
               "observables.field_centre.takes.forms")
REACHED = {'"form/nodes"', '"form/along_line"', '"form/field_along_line"', '"form/spare"'}


@pytest.mark.parametrize("file, old, new, expected", [
    (LINE_FIELD, 'forms = ["form/field_along_line"]', 'forms = ["form/field_along-line"]',
     [(*TAKES_FORMS, '["form/field_along_line"]', set())]),
    (FIELD, 'takes = ["form/along_line"]', 'takes = ["form/along-line"]',
     [("no-such-form", "error", "translator:field:takes", FIELD, "takes", '["form/along_line"]', set()),
      (*TAKES_FORMS, None, set())]),
    (LINE_FIELD, 'forms = ["form/field_along_line"]', 'forms = ["form/field_along-line", "form/charge"]',
     [(*TAKES_FORMS, None, REACHED)]),
    (FIELD, 'file = "field_along_line.nc"', 'file = "field along line.nc"',
     [("unloadable", "error", "translator:field", FIELD,
       'gives."form/field_along_line".file', None, set()), (*TAKES_FORMS, None, set())]),
    (SPARE, '"form/spare"', '"form/along_line"',
     [("chain-twice", "error", 'translator:spare:gives."form/along_line"', SPARE, 'gives."form/along_line"', None,
       set())]),
    (SPARE, '"form/spare"', '"form/nodes"',
     [("reserved-name", "error", 'translator:spare:gives."form/nodes"', SPARE, 'gives."form/nodes"', None, set())]),
], ids=["a part's form misspelt", "a chain broken one link up", "several forms at one key",
        "a translator that does not load", "two translators giving one form", "a form femkit declares"])
def test_a_translator_or_a_part_taking_a_form_breaking_its_chain_is_an_error_at_its_key(translated, file, old, new,
                                                                                         expected):
    """Fails if a form no chain of translators reaches from `form/nodes`, a form two translators give, or a form
    femkit declares given by a translator of the project's is not one error of `project check` at the key naming
    it — every unreached form at one key in one finding, its right value the list with each misspelt form put
    right where each has one near form reached, none for a form a translator gives whose chain is cut above it,
    nor for any while a translator does not load, which may give it, else the reached forms its choices (projects.md § 3; workflow.md § 2.4; core.md § 10: "Where one value would
    be right, it is `right`"; "A check says it once per key and code, however many values at that key show
    it")."""
    assert [i for i in kit.run("project.check", project="laplace_square").issues if i.severity == "error"] == []
    kit.rewrite(translated / file, old, new)
    issues = kit.run("project.check", project="laplace_square").issues
    assert [(i.code, i.severity, i.subject, i.file, i.key, i.right, set(i.choices)) for i in issues
            if i.severity == "error"] == expected
