"""A study's cases (models.md § 5.3): one `case.json` per axis point, complete and exact, in the
study's own folder, named by the SHA-256 of its canonical JSON — so two spellings of one value are
one case of the study, and two studies never share one; a typed model in every key, as what a
stage keeps of it is; refused while a part the study uses does not load or has a finding; listed
under the study that made them, with whether `study prep` can make each study's cases now and why
not. On copies of the templates."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from tests import kit
from tests.kit import laplace  # noqa: F401 -- a fixture
from femkit.core.errors import Refused, UsageError
from femkit.definitions import catalogue
from femkit.core import view
from femkit.models import cases
from femkit.core.schema import described
from femkit.projects import state as part_state
from femkit.models.study import Axis
from femkit.projects import door
from femkit.workflow.identity import MadeFrom

#: The Laplace study's one axis as its template writes it, each key under its help (`described`).
AXIS = (f'[axes."mesh:uniform:size"]\n# {described(Axis.model_fields["values"])}\nvalues = [0.1, 0.05, 0.025]\n'
        f'# {described(Axis.model_fields["unit"])}\nunit = "m"\n')
SIZE = 'size = {value = 0.1, unit = "m"}'           # the Laplace recipe's size
LEFT = 'value = {value = 0, unit = "V"}'             # the Laplace physics' left side's potential


def by_name(result) -> dict:
    """A listing's studies — `case list`'s, `study list`'s — by their names."""
    return {s.name: s for s in result.studies}


def written(folder: Path, study: str = "potential_distribution") -> dict[str, dict]:
    """Every case.json in the study's folder of the project's cases/, by the folder it is in."""
    return {p.parent.name: json.loads(p.read_text())
            for p in sorted((folder / "cases" / study).glob("*/case.json"))}


def prepped(name: str = "laplace_square", study: str = "potential_distribution"):
    """`study prep` of the study, on a machine with no record: its cases written, its stages left
    waiting for one (workflow.md § 7)."""
    return kit.apply("study.prep", engine="elmer", project=name, study=study)


def test_prep_writes_one_complete_case_per_point_named_by_its_content(laplace):
    """Fails if `study prep` does not write the Laplace study's three cases in the study's own
    folder, each `case.json` in the shape models.md § 5.3 states — every quantity exact, every
    other number its exact text, every default written, nothing of the study's own beyond its
    numerics — under the SHA-256 of its canonical JSON; or writes one again (models.md § 5.3)."""
    outcome = prepped()
    cases_there = written(laplace)
    assert outcome.ok() and sorted(outcome.added) == sorted(cases_there) and len(cases_there) == 3
    assert sorted(p.relative_to(laplace).as_posix() for p in (laplace / "cases").rglob("case.json")) == sorted(
        door.case_file(kit.opened(laplace), "potential_distribution", i) for i in cases_there)
    for name, data in cases_there.items():
        canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        assert hashlib.sha256(canonical).hexdigest() == name
        assert sorted(data) == ["component", "mesh", "numerics", "point", "schema", "steps"]
        assert door.read_record(kit.opened(laplace),
                                door.case_file(kit.opened(laplace), "potential_distribution", name),
                                cases.Case).value.schema_ == cases.SHAPE
    assert len({json.dumps(d["point"]) for d in cases_there.values()}) == 3
    one = next(iter(cases_there.values()))
    assert one["numerics"] == {"element": {"family": "lagrange", "degree": "1"},
                               "solver": {"kind": "direct", "tolerance": None}}
    assert one["component"]["inputs"] == {"side": {"value": "1", "dimension": {"length": 1}}}
    assert one["steps"]["potential"]["physics"]["conditions"]["right"] == {
        "kind": "potential", "value": {"value": "1", "dimension": {"current": -1, "length": 2, "mass": 1, "time": -3}}}
    assert one["steps"]["potential"]["physics"]["meaning"] == "per unit depth"
    assert one["component"]["assign"]["domain"]["properties"]["relative_permittivity"] == {
        "dataset": "definition", "data": {"value": {"value": "1", "dimension": {}}, "convention": "real",
                                          "source": "the definition of vacuum: its permittivity is the vacuum "
                                                    "electric permittivity ε0 itself, so its relative permittivity "
                                                    "is exactly 1",
                                          "range": "all", "temperature": None, "uncertainty": None}}
    again = prepped()
    assert again.added == [] and sorted(again.kept) == sorted(cases_there)


@pytest.mark.parametrize("values, cases_made", [
    ('[500, 500.0]', 1),        # two spellings of one length: one case
    ('[500, 600]', 2),          # two lengths: two
])
def test_two_spellings_of_one_value_give_one_case(laplace, values, cases_made):
    """Fails if 500 and 500.0 nm give two cases of one study — a value read through a binary float,
    or held as it is spelled — or two different lengths give one (models.md § 5.3: "500 nm" and
    "0.5 µm" give the same ID)."""
    kit.rewrite(laplace / "studies" / "potential_distribution.toml", AXIS,
                f'[axes."project:definitions.side"]\nvalues = {values}\nunit = "nm"\n')
    assert len(prepped().added) == cases_made == len(written(laplace))


def test_one_length_in_two_units_gives_one_case(tmp_path):
    """Fails if a length an axis gives in nanometres and the same length another gives in
    micrometres make two cases — a value held as it is spelled, or read through a binary float
    (models.md § 5.3: "500 nm" and "0.5 µm" give the same ID; core.md § 11)."""
    made = []
    for name, values, unit in (("a", "[500]", "nm"), ("b", "[0.5]", "µm")):
        folder = kit.copy_template(tmp_path / "projects", "laplace_square", name)
        kit.rewrite(folder / "studies" / "potential_distribution.toml", AXIS,
                    f'[axes."project:definitions.side"]\nvalues = {values}\nunit = "{unit}"\n')
        made.append(prepped(name).added)
    assert made[0] == made[1] and len(made[0]) == 1


def test_two_studies_of_one_content_each_write_their_own_cases(laplace):
    """Fails if two studies whose cases have the same content share a case folder, or if
    prepping one keeps, rather than writes, a case the other wrote (models.md § 5.3: each
    study's cases are its own; nothing is shared between studies)."""
    (laplace / "studies" / "again.toml").write_text((laplace / "studies" / "potential_distribution.toml").read_text())
    kit.rewrite(laplace / "project.toml", 'studies = ["potential_distribution"]',
                'studies = ["potential_distribution", "again"]')
    first, second = prepped(study="potential_distribution"), prepped(study="again")
    assert len(first.added) == len(second.added) == 3 and second.kept == []
    assert sorted(written(laplace, "potential_distribution")) == sorted(written(laplace, "again")) \
        == sorted(first.added)
    listed = {s.name: sorted(c.id for c in s.written) for s in kit.run("case.list", project="laplace_square").studies}
    assert listed == {"again": sorted(second.added), "potential_distribution": sorted(first.added)}


def test_a_number_written_two_ways_gives_one_case_and_an_observable_none(tmp_path):
    """Fails if a number's spelling — `0.5` or `5e-1`, a material's `1` or `1.0` —
    changes a case's ID, if adding an observable does, or if a material's value does not
    (models.md § 5.3: "Every quantity — … a material's value or range, a mesh size — is written as
    {value, dimension}"; § 5.2: an observables part enters no case)."""
    a = kit.copy_template(tmp_path / "projects", "laplace_square", "a")
    b = kit.copy_template(tmp_path / "projects", "laplace_square", "b")
    kit.rewrite(a / "mesh" / "uniform.toml", "# growth = 0.5", "growth = 0.5")
    kit.rewrite(b / "mesh" / "uniform.toml", "# growth = 0.5", "growth = 5e-1")
    kit.rewrite(b / "materials" / "vacuum" / "material.toml", "value = 1", "value = 1.0")
    kit.rewrite(b / "observables" / "midpoint_potential" / "observables.toml", "[observables.potential_centre]\n",
                '[observables.field]\nfunction = "field"\ntype = "float"\nunit = "V/m"\n\n'
                '[observables.potential_centre]\n')
    with (b / "observables" / "midpoint_potential" / "observe.py").open("a") as f:
        f.write("\n\ndef field(case):\n    return 0.0\n")
    assert sorted(prepped("a").added) == sorted(prepped("b").added)
    kit.rewrite(b / "materials" / "vacuum" / "material.toml", "value = 1.0", "value = 2")
    changed = prepped("b").added
    assert len(changed) == 3 and set(changed).isdisjoint(written(a))


@pytest.mark.parametrize("file, old, new, code, subject", [
    ("physics/electrostatics.toml", 'kind = "insulating"', 'kind = "grounded"', "has-findings",
     "physics:electrostatics"),
    ("studies/potential_distribution.toml", AXIS, AXIS + '\n[axes."project:definitions.nowhere"]\nvalues = [1, 2]\n',
     "has-findings", "study:potential_distribution"),
    ("project.toml", 'studies = ["potential_distribution"]', "studies = []", "not-named",
     "study:potential_distribution"),
    ("project.toml", 'components = ["square"]', "components = []", "not-named", "component:square"),
    ("physics/electrostatics.toml", LEFT, LEFT.removesuffix('"}'), "unloadable", "physics:electrostatics"),
    ("mesh/uniform.toml", SIZE, SIZE.replace("size", "sise", 1), "unloadable", "mesh:uniform"),
    ("project.toml", "[definitions]\n", "[definitions\n", "unloadable", "project"),
], ids=["a physics' finding", "the study's own finding", "the study not named", "its component not named",
        "a physics not loading", "a recipe not loading", "the project file not loading"])
def test_a_study_with_findings_or_not_named_is_refused_and_nothing_is_written(laplace, file, old, new, code,
                                                                              subject):
    """Fails if `study prep` writes cases, or fails otherwise than by a refusal naming the part,
    while a part the study uses does not load or has a finding — an axis keyed by nothing an axis
    may vary among them — or while the project file does not name the study or its
    component, or says so by the command `study prep` replaced (models.md § 5.3; projects.md § 3:
    "inert, never loaded into a case"); or if a part that does not load is refused otherwise than
    the one way the door refuses one, `UsageError` `unloadable` (projects.md § 6)."""
    kit.rewrite(laplace / file, old, new)
    with kit.refused(UsageError if code == "unloadable" else Refused, code, subject) as caught:
        prepped()
    assert not (laplace / "cases").exists()
    said = [str(caught.value), *(i.message for i in kit.run("project.check", project="laplace_square").issues)]
    assert not [s for s in said if "expand" in s]


@pytest.mark.parametrize("file, old, new, broken, why", [
    ("physics/electrostatics.toml", LEFT, LEFT.removesuffix('"}'), "unloadable",
     "`physics:electrostatics` does not load"),
    ("mesh/uniform.toml", SIZE, SIZE.replace("size", "sise", 1), "unloadable", "`mesh:uniform` does not load"),
    ("physics/electrostatics.toml", 'kind = "insulating"', 'kind = "grounded"', "errors",
     "`study:potential_distribution` uses `physics:electrostatics`, which has a problem"),
], ids=["a physics with an unclosed quote", "a recipe with a misspelled key", "a physics with an error"])
def test_a_study_using_a_part_with_a_problem_needs_attention_naming_it_until_it_is_fixed(laplace, file, old, new,
                                                                                         broken, why):
    """Fails if a study using a part that does not load or has an error does not read *needs
    attention*, in a state of its own, while that part keeps its own state and its error; if `study
    list`, `case list` and the study's card in the graph do not say, in one line, that `study prep`
    cannot make its cases, naming that part by its address — never by its kind's name, which reads
    as many for a kind named in the plural; if the study's card carries the part's error, or its
    state offers `study prep`; or if fixing the part does not give the study its own state back,
    with its prep (the person, 2026-12-03: a study that uses a broken part reads "needs attention",
    with one line naming the part, and offers no prep; the error stays on the part; models.md
    §§ 5.1, 11.1: "A part the study uses that does not load says so on itself"; projects.md §§ 5,
    8)."""
    study, part = "study:potential_distribution", why.split("`")[-2]
    text = (laplace / file).read_text()
    kit.rewrite(laplace / file, old, new)
    for verb in ("study.list", "case.list"):
        assert [(s.name, s.makes, s.why) for s in kit.run(verb, project="laplace_square").studies] == [
            ("potential_distribution", False, why)]
    rows = {p.part: (p.state, p.shows) for p in kit.run("project.check", project="laplace_square").parts}
    assert (rows[part], rows[study]) == ((broken, "needs attention"), ("uses_errors", "needs attention"))
    nodes = {n.address: n for n in kit.run("project.graph", project="laplace_square").graph.nodes}
    assert [f.value for f in nodes[study].facts] == [why] and nodes[study].issues == []
    assert any(i.severity == "error" for n in nodes.values() if n.address == part or n.part == part
               for i in n.issues)
    m = catalogue.machine(kit.ctx(), part_state.BINDING)
    held = part_state.PartFacts(loads=True, errors=0, project="laplace_square", uses_errors=True,
                                prepares="potential_distribution", engines=("elmer",))
    assert m.next(m.observe(held), held) == () and nodes[study].actions == []
    (laplace / file).write_text(text)
    checked = kit.run("project.check", project="laplace_square")
    assert {p.part: p.state for p in checked.parts}[study] == "complete"
    assert [a.call.request["study"] for a in checked.next] == ["potential_distribution"]


def test_case_list_shows_each_studys_cases_their_point_and_a_study_whose_cases_prep_cannot_make(laplace):
    """Fails if `case list` does not show each written case under its study, with its point and
    whether the study makes it now — one it no longer makes kept, with its point as its file holds
    it, exactly, its decimal where it has one, so the same value reads the same — or a study whose
    cases `study prep` cannot make now, and why (models.md § 5.3, § 11.1; core.md § 11)."""
    prepped()
    study = by_name(kit.run("case.list", project="laplace_square"))["potential_distribution"]
    assert (study.name, study.makes, study.cases) == ("potential_distribution", True, 3)
    assert sorted((c.point["mesh:uniform:size"], c.made) for c in study.written) == [
        (v, True) for v in ("0.025 m", "0.05 m", "0.1 m")]
    kit.rewrite(laplace / "studies" / "potential_distribution.toml", 'mesh = "uniform"', 'mesh = "fine"')
    study = by_name(kit.run("case.list", project="laplace_square"))["potential_distribution"]
    units = catalogue.units(kit.ctx())
    assert sorted((c.id, c.point, c.made) for c in study.written) == [
        (i, {k: cases.shown(v, units) for k, v in cases.Case.model_validate(d).point.items()}, False)
        for i, d in written(laplace).items()]
    assert sorted(c.point["mesh:uniform:size"] for c in study.written) == ["0.025 m", "0.05 m", "0.1 m"]
    assert (study.name, study.makes, study.cases) == ("potential_distribution", False, 0) and study.why
    assert [(s.name, s.makes) for s in kit.run("study.list", project="laplace_square").studies] == [
        ("potential_distribution", False)]
    for verb in ("study.list", "case.list"):     # said by what `study prep` can do, never by a command withdrawn
        assert "expand" not in kit.run(verb, project="laplace_square").text()


def test_case_list_orders_a_studys_cases_by_their_point_as_the_study_lists_it(laplace):
    """Fails if `case list` orders a study's cases otherwise than by their point — axis by axis as
    the study declares its axes, each value where the study lists it, neither by ID nor by value —
    those the study makes now first, then those it no longer makes in that order, a value it no
    longer lists after those it does, by its value (models.md § 5.3)."""
    size, degree = "mesh:uniform:size", "study:potential_distribution:numerics.element.degree"
    study = laplace / "studies" / "potential_distribution.toml"
    kit.rewrite(study, f'[axes."{size}"]',                             # declared first, though it sorts last
                f'[axes."{degree}"]\nvalues = [2, 1]\n\n[axes."{size}"]')
    kit.rewrite(study, "[0.1, 0.05, 0.025]", "[0.05, 0.1, 0.025]")
    prepped()

    def listed() -> list[tuple[str, str, bool]]:
        held = by_name(kit.run("case.list", project="laplace_square"))["potential_distribution"]
        return [(c.point[degree], c.point[size], c.made) for c in held.written]

    points = [(d, s) for d in ("2", "1") for s in ("0.05 m", "0.1 m", "0.025 m")]
    assert listed() == [(d, s, True) for d, s in points]
    kit.rewrite(laplace / "mesh" / "uniform.toml", "# growth = 0.5", "growth = 0.5")   # each point anew
    prepped()
    assert listed() == [(d, s, True) for d, s in points] + [(d, s, False) for d, s in points]
    kit.rewrite(study, "[0.05, 0.1, 0.025]", "[0.2, 0.05]")
    no_longer = ("0.05 m", "0.025 m", "0.025 m", "0.1 m", "0.1 m")    # listed first; the others by value
    assert listed() == [(d, "0.05 m", True) for d in ("2", "1")] + [(d, s, False) for d in ("2", "1")
                                                                    for s in no_longer]


def test_a_recipe_value_an_axis_varies_is_exact_in_the_case_and_in_its_dimension(laplace):
    """Fails if a value of the recipe an axis varies, a number in the axis's unit, is not read in
    the dimension of the value it replaces, or the case holds it — in its point and its recipe —
    as it is spelled rather than exactly: 100 and 100.0 mm one case, 0.1 m (models.md §§ 5.1,
    5.3)."""
    study = laplace / "studies" / "potential_distribution.toml"
    kit.rewrite(study, "values = [0.1, 0.05, 0.025]", "values = [100, 100.0, 50]")
    kit.rewrite(study, 'unit = "m"\n\n# groups', 'unit = "mm"\n\n# groups')
    assert not [i for i in kit.run("project.check", project="laplace_square").issues if i.severity == "error"]
    assert len(prepped().added) == 2
    tenth = {"value": "1/10", "dimension": {"length": 1}}
    assert any(d["point"] == {"mesh:uniform:size": tenth} and d["mesh"]["size"] == tenth
               for d in written(laplace).values())



def test_an_axis_value_out_of_its_recipes_range_is_a_finding_and_prep_makes_nothing(laplace):
    """Fails if an axis giving a recipe's size a value its recipe's own rules refuse — 0 m — passes
    `project check` and `study prep`, to fail only once the mesh step runs (models.md § 5.1: a
    recipe's value "checked again by its own rules at that key"; geometry.md § 6)."""
    kit.rewrite(laplace / "studies" / "potential_distribution.toml", "values = [0.1, 0.05, 0.025]", "values = [0.1, 0]")
    issues = kit.run("project.check", project="laplace_square").issues
    assert [(i.code, i.label) for i in issues if i.severity == "error"] == [("bad-axis-value", "0 m")]
    with kit.refused(Refused, "has-findings", "study:potential_distribution"):
        prepped()


def test_femkit_reads_and_writes_its_outputs_only_in_a_folder_the_layout_says_it_writes(laplace):
    """Fails if the door reads or writes one of femkit's own outputs outside the folders the
    layout declares femkit writes — over a file the person wrote — or writes one otherwise than
    whole, as JSON (projects.md §§ 6, 7: "only this package ... opens a project's file, or writes
    one"; "No file the person wrote")."""
    opened = kit.opened(laplace)
    assert door.read_output(opened, "cases/x/case.json") is None
    door.write_output(opened, "cases/x/case.json", {"b": 1, "a": [2]})
    assert json.loads((laplace / "cases" / "x" / "case.json").read_text()) == {"a": [2], "b": 1}
    assert json.loads(door.read_output(opened, "cases/x/case.json")) == {"a": [2], "b": 1}
    before = kit.tree(laplace)
    for relative in ("physics/electrostatics.toml", "custom/x", "cases"):
        with kit.refused(UsageError, "not-femkits", relative):
            door.write_output(opened, relative, {})
        with kit.refused(UsageError, "not-femkits", relative):
            door.read_output(opened, relative)
    assert kit.tree(laplace) == before


# ------------------------------------------------------------------ axes that step together (models.md § 5.1)

#: Two axes the Laplace study steps together, three values each: the side as built and the bias it
#: was measured at.
TOGETHER = ('[axes."project:definitions.side"]\nvalues = [1, 2, 3]\nunit = "m"\n\n'
            '[axes."project:definitions.bias"]\nvalues = [1, 2, 3]\nunit = "V"\n\n'
            '[together.samples]\naxes = ["project:definitions.side", "project:definitions.bias"]\n')


def step_together(folder: Path, text: str = TOGETHER) -> None:
    """The Laplace study's mesh axis taken out, and ``text`` — two axes stepping together — written
    in its place."""
    study = folder / "studies" / "potential_distribution.toml"
    held = study.read_text()
    start = held.index('[axes."mesh:uniform:size"]')
    study.write_text(held[:start] + text + held[held.index("\n\n", start):])


def test_axes_that_step_together_make_as_many_cases_as_each_has_values_crossed_as_one(laplace):
    """Fails if two axes a group steps together are crossed — nine cases where the n-th case takes
    each one's n-th value — or the group is not crossed as one axis with the others, at its first
    axis's place in the cases' order, which `case list` shows (models.md §§ 5.1, 5.3)."""
    step_together(laplace, TOGETHER.replace("[together", '[axes."mesh:uniform:size"]\nvalues = [0.1, 0.2]\n'
                                                     'unit = "m"\n\n[together'))
    assert not [i for i in kit.run("project.check", project="laplace_square").issues if i.severity == "error"]
    prepped()
    points = sorted((p["project:definitions.side"]["value"], p["project:definitions.bias"]["value"])
                    for p in (case["point"] for case in written(laplace).values()))
    assert points == [("1", "1"), ("1", "1"), ("2", "2"), ("2", "2"), ("3", "3"), ("3", "3")]
    listed = by_name(kit.run("case.list", project="laplace_square"))["potential_distribution"].written
    assert [(w.point["project:definitions.side"], w.point["mesh:uniform:size"]) for w in listed] == [
        ("1 m", "0.1 m"), ("1 m", "0.2 m"), ("2 m", "0.1 m"), ("2 m", "0.2 m"), ("3 m", "0.1 m"), ("3 m", "0.2 m")]


@pytest.mark.parametrize("text, code", [
    (TOGETHER.replace('axes = ["project:definitions.side", "project:definitions.bias"]',
                      'axes = ["project:definitions.side", "project:definitions.gap"]'), "together-unknown"),
    (TOGETHER + '\n[together.again]\naxes = ["project:definitions.bias", "project:definitions.side"]\n',
     "together-twice"),
    (TOGETHER.replace('values = [1, 2, 3]\nunit = "V"', 'values = [1, 2]\nunit = "V"'), "together-lengths"),
], ids=["an address no axis has", "an axis in two groups", "different numbers of values"])
def test_a_group_breaking_its_rule_is_a_finding_at_its_key_and_prep_makes_nothing(laplace, text, code):
    """Fails if a group of axes stepping together that names an address no axis of the study has,
    an axis an earlier group names, or axes holding different numbers of values is not an error at
    the group's key, `together.<name>`, which `study prep` refuses (models.md §§ 5.1, 13)."""
    step_together(laplace, text)
    found = [(i.code, i.key) for i in kit.run("project.check", project="laplace_square").issues if i.code == code]
    assert found and found[0][1].startswith("together.")
    with kit.refused(Refused, "has-findings"):
        prepped()


# ------------------------------------------------------------------ an axis's values and its unit (models.md § 5.1)

def test_an_axis_states_its_values_as_plain_numbers_and_its_unit_once(laplace):
    """Fails if an axis's values — plain numbers, its `unit` stated once — do not reach each case
    exactly in what it varies: a recipe's size in its unit, a definition in its unit's dimension,
    a dimensionless numerics field as itself, a dataset by its name; or if `case list` does not
    show each value with its axis's unit (models.md § 5.1: "its values plain numbers and its
    `unit` stated once on the axis"; core.md § 11)."""
    kit.rewrite(laplace / "studies" / "potential_distribution.toml",
                f'values = [0.1, 0.05, 0.025]\n# {described(Axis.model_fields["unit"])}\nunit = "m"',
                'values = [100, 50]\nunit = "mm"\n\n[axes."project:definitions.bias"]\n'
                'values = [1, 2.5]\nunit = "kV"\n\n[axes."study:potential_distribution:numerics.element.degree"]\n'
                'values = [2]\n\n[axes."component:square:assign.domain.datasets.relative_permittivity"]\n'
                'values = ["definition"]\n')
    assert not [i for i in kit.run("project.check", project="laplace_square").issues
                if i.severity == "error" and i.file == "studies/potential_distribution.toml"]
    prepped()
    held = sorted((d["point"]["mesh:uniform:size"]["value"], d["mesh"]["size"]["value"],
                   d["point"]["project:definitions.bias"]["value"],
                   d["steps"]["potential"]["physics"]["conditions"]["right"]["value"]["value"],
                   d["numerics"]["element"]["degree"],
                   d["point"]["study:potential_distribution:numerics.element.degree"],
                   d["point"]["component:square:assign.domain.datasets.relative_permittivity"])
                  for d in written(laplace).values())
    assert held == [(size, size, bias, bias, "2", "2", "definition")
                    for size in ("1/10", "1/20") for bias in ("1000", "2500")]
    listed = by_name(kit.run("case.list", project="laplace_square"))["potential_distribution"].written
    assert [(w.point["mesh:uniform:size"], w.point["project:definitions.bias"]) for w in listed] == [
        ("100 mm", "1 kV"), ("100 mm", "2.5 kV"), ("50 mm", "1 kV"), ("50 mm", "2.5 kV")]


@pytest.mark.parametrize("axis, right", [
    ('values = [0.1, 0.05, 0.025]\n', '"m"'),                                       # none where a length is varied
    ('values = [0.1, 0.05, 0.025]\nunit = "V"\n', '"m"'),                           # one of another dimension
    ('values = [0.1, 0.05, 0.025]\nunit = "furlong"\n', '"m"'),                     # one that does not read
    ('values = ["0.1 m"]\nunit = "m"\n', None),                                     # a text, never a quantity
], ids=["no unit", "a unit of another dimension", "a unit that does not read", "a value written as text"])
def test_an_axis_whose_unit_or_value_does_not_fit_what_it_varies_is_a_finding_at_its_key(laplace, axis, right):
    """Fails if an axis varying a length states no unit, one of another dimension or one that does
    not read — or gives a value as a text — and `project check` does not say so at its key, the
    unit what it varies is written in its right value (models.md § 5.1: "an axis over a
    definition in a unit of its dimension, over a dataset its names, over a dimensionless field
    plain numbers with no unit"; core.md § 11: no quantity is written as a text)."""
    study = laplace / "studies" / "potential_distribution.toml"
    text = study.read_text()
    start = text.index("values = [0.1")
    study.write_text(text[:start] + axis + text[text.index('unit = "m"\n', start) + len('unit = "m"\n'):])
    issues = [i for i in kit.run("project.check", project="laplace_square").issues if i.severity == "error"]
    if right is None:
        assert [(i.code, i.key) for i in issues] == [("bad-axis-value", 'axes."mesh:uniform:size".values')]
    else:
        assert [(i.code, i.key, i.right) for i in issues] == [
            ("bad-axis-unit", 'axes."mesh:uniform:size".unit', right)]


@pytest.mark.parametrize("axis", [
    '[axes."component:square:assign.domain.datasets.relative_permittivity"]\nvalues = ["definition"]\nunit = "m"\n',
    '[axes."study:potential_distribution:numerics.element.degree"]\nvalues = [1, 2]\nunit = "m"\n',
], ids=["over a dataset", "over a dimensionless field"])
def test_an_axis_over_what_has_no_unit_states_none(laplace, axis):
    """Fails if an axis over a dataset, or over a field with no dimension, states a unit and
    `project check` takes it (models.md § 5.1: "over a dataset its names, over a dimensionless
    field plain numbers with no unit")."""
    kit.rewrite(laplace / "studies" / "potential_distribution.toml", "[solve]\n", axis + "\n[solve]\n")
    issues = [i for i in kit.run("project.check", project="laplace_square").issues
              if i.severity == "error" and i.file == "studies/potential_distribution.toml"]
    assert [(i.code, i.key) for i in issues] == [("bad-axis-unit", f'axes."{axis[7:axis.index("]") - 1]}".unit')]


#: Each template's cases, as `study prep` wrote them before every quantity was written in the one
#: form — written as quantities in text, their axis values as text — each the SHA-256 of its
#: canonical JSON with its script's digest left out, which changed only as each script reads its
#: inputs as `definitions` (geometry.md §§ 2, 3); taken again at `case.json`'s second shape, its
#: step `potential` taking from others under `takes_from` and its mesh holding the recipe's mesher,
#: the content of the cases changed (models.md § 5.3); and taken again once the recipe named no
#: mesher, its mesh holding none — the one change, each case's earlier ID that of its content with
#: `mesher = "gmsh"` put back (ADR 0027; geometry.md § 6); and taken again once the layered
#: capacitor's template was named so, its materials' `source` naming it — the one change, its
#: case's earlier ID that of its content with the earlier name put back; and taken again once its
#: materials' dataset was named by what it is, `constant` — the one change, its case's earlier ID,
#: 0e7ad8f7…, that of its content with the dataset's earlier name put back; and taken again once
#: that dataset was named by its source, `demo_value` — the one change again, its earlier ID
#: 230d3b1c…; and taken again once the recipe's `tolerance` and `quality` were removed (ADR 0033)
#: — the one change, each case's earlier ID that of its content with `tolerance = 1e-9` and
#: `quality` unset put back (earlier ba9827e0…, bb71a2cd…, cbd144ec…, and 098b51c9…).
BEFORE = {
    ("laplace_square", "potential_distribution"): [
        "048026fb67024586b2b713476d8a1f1a60b4fc40999bb3e8842ffc0884125832",
        "72dbd5ff76f953b638c780f5caf6b092ae5eaa245cfa123d6401867c8844a61b",
        "9d5782940e16b151c90dc8ba5b009601891c29ba2f34f781385b0d9816c39110"],
    ("layered_capacitor", "potential_distribution"): [
        "013e9203bcd5142a4e7b91de566d89792fbd55a1a11f0628a97a724f9b46c398"],
}


@pytest.mark.parametrize("template, study", sorted(BEFORE))
def test_each_templates_cases_hold_the_values_they_held_before_the_one_quantity_form(tmp_path, template, study):
    """Fails if a template's cases, its quantities now written in the one form, differ in any value
    from those it made when they were written as text — the same exact numbers, the same
    dimensions, every default (models.md § 5.3: "Every value in exact form"; core.md § 11, "One
    quantity form")."""
    folder = kit.copy_template(tmp_path / "projects", template)
    kit.apply("study.prep", engine="elmer", project=template, study=study)
    content = []
    for name, data in written(folder, study).items():
        data["component"]["files"].pop("geometry.py")
        content.append(cases.case_id(cases.Case.model_validate(data)))
    assert sorted(content) == BEFORE[(template, study)]


#: Each template's cases as `study prep` wrote them before `case.json` was read through a typed model
#: of its component, steps, mesh, numerics and point: the SHA-256 of each one's canonical JSON —
#: taken again at `case.json`'s second shape, once the recipe named no mesher, once the layered
#: capacitor's template was named so — its script naming it too — once its materials' dataset
#: was named `constant`, its earlier ID af26deb0…, as `BEFORE` was, once each template's
#: geometry.py said its words plainly, the script's SHA-256 a file of the case (earlier ea745c0f…),
#: once that dataset was named by its source, `demo_value` (earlier 03296444…), and once each
#: template's geometry.py named its chapter of the manual in its opening paragraph (earlier
#: 035f75f7… and 2c06234c…), and once the recipe's `tolerance` and `quality` were removed, as
#: `BEFORE` was (earlier 42f65a5a…, 5aed0951…, 95b249fe…, and d2525aae…).
TYPED = {
    ("laplace_square", "potential_distribution"): [
        "0b8dd2b3491932a5a10cc9eee7391e60aa45c070242b6155afc55687dbe63db6",
        "57da87ceddc0a3db846603395219dccb7c4e6468700367d5b7bf183881b95a02",
        "698ef93242b059841167393535e4b6b9b96d429015ee95b7f7f24f19c864f0e2"],
    ("layered_capacitor", "potential_distribution"): [
        "d7471b542492bfae5e471ffefd8ebe773d347a84b9cef9b5db6155e4f51187fe"],
}


@pytest.mark.parametrize("template, study", sorted(TYPED))
def test_each_templates_case_ids_are_those_written_before_the_case_was_a_typed_model(tmp_path, template, study):
    """Fails if a template's cases, written through `case.json`'s typed model, are not the very
    cases written before it — their canonical JSON changed by a change of femkit's own and not of
    the case's content, so every case written before reads as no longer made and its
    preparations `orphaned` (models.md § 5.3: "the case ID is the SHA-256 of `case.json`'s
    canonical JSON"; "`case.json` is a typed model")."""
    kit.copy_template(tmp_path / "projects", template)
    assert sorted(kit.apply("study.prep", engine="elmer", project=template, study=study).added) == TYPED[(template, study)]


#: What a JSON schema node states that types its value: without one of these, it takes any value.
TYPED_BY = {"type", "$ref", "anyOf", "oneOf", "allOf", "enum", "const"}


def untyped(node: dict, at: str = "") -> list[str]:
    """Each place a model's JSON schema takes any value — a value of no type of its own, or a
    table whose keys may hold anything — by its path."""
    found = [] if TYPED_BY & set(node) else [at or "<the file>"]
    found += [f"{at}.*"] if node.get("additionalProperties") is True else []
    for key, inner in node.get("properties", {}).items():
        found += untyped(inner, f"{at}.{key}")
    for name, inner in node.get("$defs", {}).items():
        found += untyped(inner, name)
    for key in ("items", "additionalProperties"):
        found += untyped(node[key], f"{at}[]") if isinstance(node.get(key), dict) else []
    for inner in [*node.get("anyOf", []), *node.get("oneOf", []), *node.get("allOf", [])]:
        found += untyped(inner, at)
    return found


@pytest.mark.parametrize("model", ["case", "stage"])
def test_case_json_and_what_a_stage_is_made_from_of_it_are_typed_in_every_key(model):
    """Fails if a key of `case.json` — of its component, steps, mesh, numerics or point — or of the
    component and recipe a stage's `stage.json` keeps of a case is held by no field of a model: a
    table read back by its keys' names, which takes a misspelled key, and which its reference page
    cannot document (models.md § 5.3: "`case.json` is a typed model — its component, steps, mesh,
    numerics and point each a model of their own, which its writer, the workflow's readers, a
    stage's `stage.json` and the reference page read"; workflow.md § 4)."""
    assert untyped({"case": cases.Case, "stage": MadeFrom}[model].model_json_schema()) == []


def test_a_projects_next_steps_are_its_parts_states_prep_for_each_study_whose_cases_it_can_make(laplace):
    """Fails if `project check`, `study list`, `case list` and the project's graph do not offer
    `study prep` for each study whose cases prep can make — the step the part's state table gives,
    never one a result writes — or offer it for a study whose cases prep cannot make, a part it uses
    having a finding (projects.md § 8: "a project whose parts are `complete` offers `study prep` for
    each study whose cases prep can make; `project check`, `study list`, … `case list` … fill their
    `next` from those rows")."""
    def offered() -> dict[str, list]:
        results = {name: kit.run(name, project="laplace_square") for name in ("project.check", "study.list",
                                                                              "case.list")}
        assert all(b.label == part_state.heading(kit.ctx()) for r in results.values() for b in r.report.blocks if isinstance(b, view.Next))
        steps = {name: r.next for name, r in results.items()}
        steps["project.graph"] = [a for n in kit.run("project.graph", project="laplace_square").graph.nodes
                                  for a in n.actions]
        return {name: [(a.call.operation, a.call.request) for a in held] for name, held in steps.items()}

    names = ("project.check", "study.list", "case.list", "project.graph")
    assert offered() == dict.fromkeys(names, [("study.prep", {"project": "laplace_square", "study": s})
                                              for s in ("potential_distribution",)])
    kit.rewrite(laplace / "physics/electrostatics.toml", 'kind = "insulating"', 'kind = "grounded"')
    assert offered() == dict.fromkeys(names, [])


def test_a_refusal_on_findings_carries_every_finding_it_rests_on(laplace):
    """Fails if `study prep`, refused while parts its study uses have findings, carries only the first
    of them, or none, so the person learns of them one at a time (core.md § 9: `Refusal.issues`, "the
    findings it rests on")."""
    kit.rewrite(laplace / "physics/electrostatics.toml", 'kind = "insulating"', 'kind = "grounded"')
    kit.rewrite(laplace / "studies" / "potential_distribution.toml", "values = [0.1, 0.05, 0.025]", "values = [0.1, 0]")
    errors = [i for i in kit.run("project.check", project="laplace_square").issues if i.severity == "error"]
    with kit.refused(Refused, "has-findings") as caught:
        prepped()
    assert len({i.subject.split(":")[1] for i in errors}) == 2 and list(caught.value.issues) == errors
