"""`project check` over the parts the models package owns (models.md §§ 3, 5, 11.1; projects.md
§ 3): each part's own rules, its formulation's, and each study's pairing read from the contracts —
every finding at the file and key the person opens, with what would be right. On copies of the
templates."""

from __future__ import annotations

import pytest

from tests import kit
from tests.kit import laplace  # noqa: F401 -- a fixture
from femkit.core.schema import described
from femkit.definitions import catalogue
from femkit.models.study import Axis
from femkit.projects import door

CONDITIONS = ('"potential"', '"insulating"', '"surface_charge"', '"normal_flux"', '"interface"')
VALUES = "values = [0.1, 0.05, 0.025]\n"            # the Laplace study's one axis's values, then its unit
#: The Laplace study's one axis's values and unit, after which an axis is added.
AXIS = VALUES + f'# {described(Axis.model_fields["unit"])}\nunit = "m"\n'
SIZE = 'size = {value = 0.1, unit = "m"}'           # the Laplace recipe's size
LEFT = 'value = {value = 0, unit = "V"}'             # the Laplace physics' left side's potential
STEP = 'kind = "stationary"\n'                        # the Laplace study's one step's last key


def check(tmp_path, template: str, file: str, old: str, new: str):
    """``template`` copied, ``file`` of it changed, and checked."""
    folder = kit.copy_template(tmp_path / "projects", template)
    kit.rewrite(folder / file, old, new)
    return kit.run("project.check", project=template).issues


def found(issues) -> list[tuple]:
    return [(i.code, i.subject, i.file, i.key, i.right, i.choices) for i in issues]


@pytest.mark.parametrize("template, file, old, new, finding", [
    # a physics: its formulation, its meanings, each condition's kind and the parameters it lists
    ("laplace_square", "physics/electrostatics.toml", 'formulation = "electrostatics"', 'formulation = "magnetics"',
     ("no-such-formulation", "physics:electrostatics:formulation", "formulation", None, ('"electrostatics"',))),
    ("laplace_square", "physics/electrostatics.toml", '2 = "per unit depth"', '2 = "flat"',
     ("no-such-meaning", "physics:electrostatics:meaning.2", "meaning.2", None, ('"per unit depth"', '"axisymmetric"'))),
    ("laplace_square", "physics/electrostatics.toml", '2 = "per unit depth"', '4 = "per unit depth"',
     ("no-such-dimension", "physics:electrostatics:meaning.4", "meaning.4", None, ('"2"', '"3"'))),
    ("laplace_square", "physics/electrostatics.toml", 'kind = "insulating"', 'kind = "grounded"',
     ("no-such-kind", "physics:electrostatics:conditions.sides.kind", "conditions.sides.kind", None, CONDITIONS)),
    ("laplace_square", "physics/electrostatics.toml", 'kind = "insulating"', 'kind = "insulating"\ncharge = "1 C"',
     ("unknown-parameter", "physics:electrostatics:conditions.sides.charge", "conditions.sides.charge", None, ())),
    ("laplace_square", "physics/electrostatics.toml", 'value = "bias"', "",
     ("missing-parameter", "physics:electrostatics:conditions.right.value", "conditions.right.value", None, ())),
    ("laplace_square", "physics/electrostatics.toml", 'value = {value = 0, unit = "V"}', 'value = {value = 0, unit = "m"}',
     ("wrong-dimension", "physics:electrostatics:conditions.left.value", "conditions.left.value", None, ())),
    ("laplace_square", "physics/electrostatics.toml", 'value = "bias"', 'value = "bias * nothing"',
     ("bad-quantity", "physics:electrostatics:conditions.right.value", "conditions.right.value", None, ())),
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
    its formulation's is not one finding with its code, at its file and key, with the one value
    that would be right or the choices (models.md §§ 3, 5.2; projects.md § 3; core.md § 10)."""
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
        "a definition misspelled", "a definition of another dimension", "a size naming a potential",
        "a number with no unit", "a range naming a definition"])
def test_a_quantity_is_written_in_the_one_form_and_a_text_is_a_finding_saying_the_table(tmp_path, template, file,
                                                                                        old, new, finding):
    """Fails if a quantity written as a text is read rather than a finding naming the table to
    write; if a definition's name a field may cite is not checked to exist and to be of the
    field's dimension; or if a plain number where a unit belongs is not a finding offering the
    table in the unit the field is stated in (core.md § 11: "a field with a dimension holds a
    table `{value = <number>, unit = "<unit>"}` … or, where the field may cite one, a
    definition's name, its dimension checked against the field's … a text where a quantity
    belongs is a finding saying the table to write")."""
    code, subject, key, right, choices = finding
    assert (code, subject, file, key, right, choices) in found(check(tmp_path, template, file, old, new))


@pytest.mark.parametrize("template, file, old, new, key", [
    ("layered_capacitor", "observables/layer_energies/observables.toml", 'function = "energy_low"',
     'function = "energy_low"\nunits = "J/m"', "observables.energy_low.units"),       # a typed value's key
    ("laplace_square", "studies/potential_distribution.toml", "[steps.potential]", "[steps.Solve]",
     "steps.Solve"),                                                    # a table's key
    ("laplace_square", "studies/potential_distribution.toml", VALUES, "values = [[1]]\n",
     'axes."mesh:uniform:size".values[0]'),                              # a quoted key; no member of a union fits
    ("layered_capacitor", "materials/dielectric_2/material.toml", "value = 4", "value = [4]",
     "properties.relative_permittivity.demo_value.value"),
], ids=["an observable's key", "a table's key", "a quoted key, no member fitting", "a material's value"])
def test_a_part_that_does_not_load_is_one_finding_at_each_key_its_file_writes(tmp_path, template, file, old, new,
                                                                               key):
    """Fails if a part that does not load is not one finding at each key that is wrong, written as
    its file writes it — no mark of the validator's own, a union's member (`int`,
    `literal['all']`, a discriminator's tag) or `[key]`, in it; a key TOML quotes, quoted — or
    if the members of a union that each refuse a value are several findings at one key (core.md
    §§ 2, 10: "the key in that file, its dotted path")."""
    issues = check(tmp_path, template, file, old, new)
    assert [(i.code, i.file, i.key) for i in issues if i.code == "unloadable"] == [("unloadable", file, key)]


@pytest.mark.parametrize("file, old, new, key, right, choices", [
    ("mesh/uniform.toml", SIZE, 'szie = {value = 0.1, unit = "m"}', "szie", None, ("size", "sizes")),
    ("studies/potential_distribution.toml", 'family = "lagrange"', 'family = "lagrnge"', "numerics.element.family", None,
     ('"lagrange"', '"nedelec"')),
    ("mesh/uniform.toml", "schema = 2", "schema = 3", "schema", "2", ()),
    ("mesh/uniform.toml", "order = 1", "order = 3", "order", None, ("1", "2")),
    ("studies/potential_distribution.toml", 'family = "lagrange"', "", "numerics.element", None, ()),
], ids=["a misspelled key", "a misspelled value", "the one value that is right", "a value outside its list",
        "a missing key"])
def test_a_part_that_does_not_load_says_at_the_key_what_would_be_right(laplace, file, old, new, key, right, choices):
    """Fails if a part that does not load is not one finding at the key the person wrote wrong,
    with what would be right: a misspelled key at itself, not also a missing one, with the keys
    its table may still take, the closest first; a value outside its list with those values, the
    closest first, or the one that is right; a missing key at its table; or if its sentence names
    its file again, which the finding carries once (models.md § 13: "an unknown key | the key |
    the schema's key"; core.md §§ 2, 10)."""
    kit.rewrite(laplace / file, old, new)
    issues = [i for i in kit.run("project.check", project="laplace_square").issues if i.code == "unloadable"]
    assert [(i.file, i.key, i.right) for i in issues] == [(file, key, right)]
    assert issues[0].choices[:len(choices)] == choices and file not in issues[0].message


@pytest.mark.parametrize("old, new, finding", [
    ('mesh = "uniform"', 'mesh = "fine"',
     ("no-such-part", "study:potential_distribution:mesh", "mesh", None, ('"uniform"',))),
    ('display = ["m", "V", "V/m"]', 'display = ["m", "Vx"]',
     ("bad-unit", "study:potential_distribution:display", "display", None, ())),
    (STEP, 'kind = "frequency"\n',
     ("unsupported-kind", "study:potential_distribution:steps.potential.kind", "steps.potential.kind", None,
      ('"stationary"',))),
    # steps taking from each other (models.md § 4.5)
    (STEP, STEP + 'takes_from = { charge_density = "nowhere.potential" }\n',
     ("no-such-step", "study:potential_distribution:steps.potential.takes_from.charge_density",
      "steps.potential.takes_from.charge_density", None, ())),
    (STEP, STEP + 'takes_from = { a = "again.heat" }\n\n[steps.again]\nphysics = "electrostatics"\n' + STEP,
     ("no-such-quantity", "study:potential_distribution:steps.potential.takes_from.a", "steps.potential.takes_from.a",
      None,
      ('"again.potential"', '"again.electric_field"', '"again.displacement"', '"again.energy_density"'))),
    (STEP, STEP + 'takes_from = { a = "again.potential" }\n\n[steps.again]\nphysics = "electrostatics"\n' + STEP
     + 'takes_from = { b = "potential.potential" }\n',
     ("step-circle", "study:potential_distribution:steps.potential.takes_from", "steps.potential.takes_from", None, ())),
    # axes, each by the address of what it varies, and their crossing (models.md § 5.1)
    ('[axes."mesh:uniform:size"]', '[axes."mesh:uniform:nowhere"]',
     ("bad-axis", 'study:potential_distribution:axes."mesh:uniform:nowhere"', 'axes."mesh:uniform:nowhere"', None, ())),
    ('[axes."mesh:uniform:size"]', '[axes.bias]',                    # no address: the one it most likely means
     ("bad-axis", "study:potential_distribution:axes.bias", "axes.bias", '"project:definitions.bias"', ())),
    (AXIS, AXIS + '\n[axes."project:definitions.side"]\nclass = "numerical convergence"\nvalues = [1, "1 V"]\n'
                  'unit = "m"\n',
     ("bad-axis-value", 'study:potential_distribution:axes."project:definitions.side".values',
      'axes."project:definitions.side".values', None, ())),
    (AXIS, AXIS + '\n[axes."study:potential_distribution:numerics.element.degree"]\nclass = "numerical convergence"\n'
                  'values = [1, 0]\n',
     ("bad-axis-value", 'study:potential_distribution:axes."study:potential_distribution:numerics.element.degree".values',
      'axes."study:potential_distribution:numerics.element.degree".values', None, ())),
    (AXIS, AXIS + '\n[axes."component:square:assign.domain.datasets.relative_permittivity"]\nclass = '
                  '"numerical convergence"\nvalues = ["definition", "other"]\n',
     ("bad-axis-value",
      'study:potential_distribution:axes."component:square:assign.domain.datasets.relative_permittivity".values',
      'axes."component:square:assign.domain.datasets.relative_permittivity".values', None, ('"definition"',))),
    (AXIS, AXIS + '\n[axes."project:definitions.bias"]\nclass = "physical sweep"\nvalues = [1, 2]\nunit = "V"\n',
     ("crossing-missing", "study:potential_distribution:crossing", "crossing", None, ())),
    (AXIS, AXIS + '\n[axes."project:definitions.bias"]\nclass = "physical sweep"\nvalues = [1, 2]\nunit = "V"\n\n'
                  '[crossing]\naxes = ["mesh:uniform:size"]\nreason = "at every bias"\n',
     ("crossing-incomplete", "study:potential_distribution:crossing.axes", "crossing.axes",
      '["mesh:uniform:size", "project:definitions.bias"]', ())),
])
def test_a_study_breaking_its_own_rule_is_a_finding_at_its_key(tmp_path, old, new, finding):
    """Fails if a study naming a part the project lacks or a unit that does not read, asking a kind
    its formulation does not support, taking from a step that is not there, a quantity it does
    not derive or in a circle, or with an axis that does not resolve, whose value its target
    refuses, or crossed with another class without a whole `[crossing]`, is not that finding at
    the study's key (models.md §§ 4.5, 5.1)."""
    code, subject, key, right, choices = finding
    assert (code, subject, "studies/potential_distribution.toml", key, right, choices) in found(
        check(tmp_path, "laplace_square", "studies/potential_distribution.toml", old, new))


FACES = ('"left"', '"right"', '"sides"')   # the square's groups that may be an outer boundary


@pytest.mark.parametrize("old, new, finding, meant", [
    ("[conditions.sides]", "[conditions.side]",
     ("not-promised", "physics:electrostatics:conditions.side", "conditions.side", "side", FACES), "sides"),
    ("[conditions.sides]", "[conditions.top]",
     ("not-promised", "physics:electrostatics:conditions.top", "conditions.top", "top", FACES), None),
    ('kind = "insulating"\n', 'kind = "insulating"\n\n[conditions.domain]\nkind = "insulating"\n',
     ("wrong-place", "physics:electrostatics:conditions.domain", "conditions.domain", "domain", FACES), None),
    ('kind = "insulating"\n',
     'kind = "insulating"\n\n[sources.charge]\nkind = "charge_density"\non = "left"\n'
     'value = {value = 1, unit = "C/m^3"}\n',
     ("wrong-place", "physics:electrostatics:sources.charge.on", "sources.charge.on", "left", ('"domain"',)), None),
    ('2 = "per unit depth"', '3 = "full"',
     ("no-meaning", "physics:electrostatics:meaning.2", "meaning.2", None, ('"per unit depth"', '"axisymmetric"')),
     None),
], ids=["a misspelled group", "a group not promised", "a condition on a body", "a source on a face",
        "no meaning for the dimension"])
def test_what_the_pairing_finds_in_a_physics_is_said_once_at_the_physics_key(tmp_path, old, new, finding, meant):
    """Fails if a physics a study pairs with a component that does not promise a group it names,
    whose group cannot be the place its condition or source stands on, or which states no meaning
    for the component's dimension, is not one finding at the physics' key that names it — the
    groups or meanings that would do its choices, the closest group offered in its message — or
    is said on the study as well, so the physics shows complete (models.md § 5.1: "said once, in
    the file that needs changing, at the key that names what is wrong"; geometry.md § 7)."""
    folder = kit.copy_template(tmp_path / "projects", "laplace_square")
    kit.rewrite(folder / "physics" / "electrostatics.toml", old, new)
    result = kit.run("project.check", project="laplace_square")
    code, subject, key, label, choices = finding
    assert [(i.code, i.subject, i.file, i.key, i.label, i.choices) for i in result.issues if i.severity == "error"] == [
        (code, subject, "physics/electrostatics.toml", key, label, choices)]
    assert (f"did you mean `{meant}`?" in result.issues[0].message) == (meant is not None)
    states = {p.part: p.state for p in result.parts}
    assert states["physics:electrostatics"] == "errors" and states["study:potential_distribution"] != "errors"


MESH, STUDY, PROJECT = "mesh/uniform.toml", "studies/potential_distribution.toml", "project.toml"
VACUUM = "materials/vacuum/material.toml"
SIDE = '[axes."project:definitions.side"]\nclass = "numerical convergence"\nvalues = '
DEGREE = '[axes."study:potential_distribution:numerics.element.degree"]\nclass = "numerical convergence"\nvalues = '
DATASET = ('[axes."component:square:assign.domain.datasets.relative_permittivity"]\nclass = "numerical convergence"\n'
           'values = ')


@pytest.mark.parametrize("changes, wrong", [
    # a recipe's value: the key it varies holds a value that does not read; another key does not;
    # the recipe does not load
    ([(MESH, SIZE, 'size = {value = 0.1, unit = "furlong"}')], []),
    ([(MESH, SIZE, "size = 0.1")], []),
    ([(MESH, "tolerance = 1e-9", 'tolerance = "1 furlong"'), (STUDY, "0.05, ", '"1 V", ')], ["1 V"]),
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


@pytest.mark.parametrize("template, component, groups", [
    ("laplace_square", "square", "`left`, `right` and `sides` are each an outer boundary"),
    ("layered_capacitor", "slab",
     "`left`, `right` and `sides` are each an outer boundary, and `middle` an interface,"),
])
def test_what_only_the_built_geometry_can_tell_is_one_note_on_the_study(tmp_path, template, component, groups):
    """Fails if a condition on a face — which may be an outer boundary, an interface or an
    embedded face until the geometry exists — is checked as fitting, or as not, rather than said
    to be not checked yet; if that is said other than once for the study, naming its groups and
    their places in the person's words; or if the study's state does not say so (projects.md §§ 6, 8;
    geometry.md § 7; models.md § 5.1)."""
    kit.copy_template(tmp_path / "projects", template)
    result = kit.run("project.check", project=template)
    assert [(i.code, i.severity, i.file, i.key, i.message) for i in result.issues] == [
        (door.UNCHECKED, "info", "studies/potential_distribution.toml", "component",
         f"whether {groups} is checked once the geometry of `{component}` is built")]
    assert {p.part: p.state for p in result.parts}["study:potential_distribution"] == "unchecked" and result.ok()


ERRORS_FIRST = ('[[rules]]\nstate = "errors"\nwhen = "errors"\n\n'
                '[[rules]]\nstate = "unchecked"\nwhen = "unchecked"\n')
UNCHECKED_FIRST = ('[[rules]]\nstate = "unchecked"\nwhen = "unchecked"\n\n'
                   '[[rules]]\nstate = "errors"\nwhen = "errors"\n')


def test_each_parts_state_is_observed_by_the_rules_its_table_declares(definitions, tmp_path):
    """Fails if `project check` gives a part's state otherwise than by the first rule that holds
    of those `femkit/data/states/part.toml` declares, in their order: a study with an error and
    what cannot be checked yet is `errors` by the shipped table, and `unchecked` once a table
    of the test's own puts that rule first (projects.md § 8: "observed ... by the rules
    `femkit/data/states/part.toml` declares, in this order"; core.md § 7)."""
    folder = kit.copy_template(tmp_path / "projects", "laplace_square")
    kit.rewrite(folder / "studies" / "potential_distribution.toml", 'display = ["m", "V", "V/m"]', 'display = ["Vx"]')

    def states() -> dict[str, str]:
        return {p.part: p.state for p in kit.run("project.check", project="laplace_square").parts}

    assert (states()["study:potential_distribution"], states()["physics:electrostatics"]) == ("errors", "complete")
    kit.rewrite(definitions / "states" / "part.toml", ERRORS_FIRST, UNCHECKED_FIRST)
    assert (states()["study:potential_distribution"], states()["physics:electrostatics"]) == ("unchecked", "complete")


@pytest.mark.parametrize("file, old, new, subject, right, choices", [
    ("mesh/uniform.toml", SIZE, 'size = "sied"', "mesh:uniform:size", '"side"', ()),
    ("mesh/uniform.toml", SIZE, 'size = "breadth"', "mesh:uniform:size", None, ('"side"',)),
], ids=["close to one", "close to none"])
def test_a_misspelled_definition_is_said_one_way_with_the_one_it_most_likely_means(tmp_path, file, old, new, subject,
                                                                                  right, choices):
    """Fails if a name that names no definition, where a value may name one, is said otherwise than
    one way: the name once; "did you mean" the definition closest to it, as its right value; with
    none close, the definitions of the value's dimension its choices — never `bias`, a potential,
    for a size (core.md § 11: "a definition's name, its dimension checked against the field's";
    models.md § 3)."""
    (finding,) = [i for i in check(tmp_path, "laplace_square", file, old, new) if i.subject == subject]
    assert (finding.code, finding.right, finding.choices) == ("bad-quantity", right, choices)
    assert finding.message.count(new.split('"')[1]) == 1
    assert ("did you mean `side`?" in finding.message) == (right is not None)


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


def test_a_broken_part_is_a_finding_and_every_other_part_is_still_checked(tmp_path):
    """Fails if a part that does not load stops the others being read and checked, or its finding
    does not name its file and key, each in the chain's order — by rank, then the kind's place,
    then name (models.md
    § 11.1: "A part that does not load ... is a finding on it, and every other part is still
    read"; projects.md § 4)."""
    folder = kit.copy_template(tmp_path / "projects", "laplace_square")
    kit.rewrite(folder / "physics" / "electrostatics.toml", LEFT, "value = [")
    kit.rewrite(folder / "observables" / "midpoint_potential" / "observables.toml", 'unit = "V"', 'unit = "Vx"')
    result = kit.run("project.check", project="laplace_square")
    assert [(i.code, i.file) for i in result.issues if i.severity == "error"] == [
        ("unloadable", "physics/electrostatics.toml"), ("bad-unit", "observables/midpoint_potential/observables.toml")]
    assert {p.part: p.state for p in result.parts}["physics:electrostatics"] == "unloadable" and not result.ok()


def test_a_project_file_that_does_not_load_is_its_own_finding_alone(tmp_path):
    """Fails if, while the project file does not load, a part using a definition — a physics'
    value, an observable's point, a recipe's size — has a finding of its own about it: what the
    definitions hold is not known, and the project file's own finding says why (models.md § 3;
    projects.md § 6: "nothing for one using a parameter that does not resolve, whose own finding
    says why")."""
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
    to be not named (projects.md § 3: "a name with no file is a finding with its fix"; core.md § 10)."""
    issues = check(tmp_path, "laplace_square", "project.toml", 'studies = ["potential_distribution"]',
                   'studies = ["potential_distributon"]')
    assert [(i.code, i.key, i.right, i.choices) for i in issues if i.severity != "info"] == [
        ("no-such-part", "studies", '["potential_distribution"]', ())]
    assert issues[0].message.endswith("did you mean `potential_distribution`?")


def test_a_step_taking_from_no_other_step_offers_the_others_as_its_choices(tmp_path):
    """Fails if a step taking from a step the study does not have is not a finding whose choices
    are the study's other steps, each with the quantity it names (core.md § 10: "where several
    would do … they are `choices`"; models.md § 4.5)."""
    issues = check(tmp_path, "laplace_square", "studies/potential_distribution.toml", STEP,
                   STEP + 'takes_from = { charge_density = "solv.potential" }\n\n[steps.other]\nphysics = "electrostatics"\n'
                   + STEP + '\n[steps.third]\nphysics = "electrostatics"\n' + STEP)
    assert [(i.code, i.key, i.choices) for i in issues if i.code == "no-such-step"] == [
        ("no-such-step", "steps.potential.takes_from.charge_density", ('"other.potential"', '"third.potential"'))]


def test_a_step_kind_its_formulation_does_not_support_is_a_finding_whatever_the_component(tmp_path):
    """Fails if a step asking a kind its physics' formulation does not support is a finding only
    while the study's component is there to pair: the kind is the step's and the physics' alone
    (models.md § 4.2)."""
    folder = kit.copy_template(tmp_path / "projects", "laplace_square")
    kit.rewrite(folder / "studies" / "potential_distribution.toml", STEP, 'kind = "frequency"\n')
    kit.rewrite(folder / "studies" / "potential_distribution.toml", 'component = "square"', 'component = "round"')
    issues = kit.run("project.check", project="laplace_square").issues
    assert "component" in [i.key for i in issues if i.code == "no-such-part"]
    assert [(i.key, i.choices) for i in issues if i.code == "unsupported-kind"] == [
        ("steps.potential.kind", ('"stationary"',))]
