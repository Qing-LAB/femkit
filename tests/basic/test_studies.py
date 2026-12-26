"""A study's cases (models.md § 5.3): one `case.json` per axis point, complete and exact, in the
study's own folder, named by the SHA-256 of its canonical JSON — so two spellings of one value are
one case of the study, and two studies never share one; refused while a part the study uses does
not load or has a finding; listed
under the study that made them, with whether `study prep` can make each study's cases now and why
not. On copies of the templates."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from tests import kit
from tests.kit import laplace, slab, this_machine, translated  # noqa: F401 -- fixtures
from femkit.core.errors import Refused, UsageError
from femkit.definitions import catalogue
from femkit.models import cases
from femkit.core.schema import described
from femkit.models.study import Axis
from femkit.projects import door

#: The Laplace study's one axis as its template writes it, each key under its help (`described`).
AXIS = (f'[axes."mesh:uniform:size"]\n# {described(Axis.model_fields["values"])}\nvalues = [0.1, 0.05, 0.025]\n'
        f'# {described(Axis.model_fields["unit"])}\nunit = "m"\n')
LEFT = 'value = {value = 0, unit = "V"}'             # the Laplace physics' left side's potential
#: Chapter 4's misspelt group: `layer_energies`' script naming the group `lower`, which the slab's
#: component promises not, so that part has an error and `layer_potentials` none.
MISSPELT = ("observables/layer_energies/observe.py", "defs.groups.low.name", "defs.groups.lower.name")
#: `layer_potentials`' list of the studies it reads, its bracket left open: a part that does not load.
UNCLOSED = ("observables/layer_potentials/observables.toml", 'studies = ["potential_distribution"]',
            'studies = ["potential_distribution"')
#: The small test project's `line`, which serves the study through `field`, its function taking two
#: arguments: an error on a translator (`kit.translators`).
TAKES_TWO = ("translators/line/translate.py", "def translate(source):", "def translate(source, extra):")
#: The small test project's `spare` giving a form the study needs, beside `line`, which gives it first: an
#: error, `chain-twice`; or giving femkit's `form/nodes`, beside every read: an error, `reserved-name`.
SPARE_TWICE, SPARE_NODES = (("translators/spare/translator.toml", '"form/spare"', f'"{form}"')
                            for form in ("form/along_line", "form/nodes"))


def by_name(result) -> dict:
    """A listing's studies — `case list`'s, `study list`'s — by their names."""
    return {s.name: s for s in result.studies}


def written(folder: Path, study: str = "potential_distribution") -> dict[str, dict]:
    """Every case.json in the study's folder of the project's cases/, by the folder it is in."""
    return {p.parent.name: json.loads(p.read_text())
            for p in sorted((folder / "cases" / study).glob("*/case.json"))}


def prepped(name: str = "laplace_square", study: str = "potential_distribution"):
    """`study prep` of the study for Elmer, on the machine `this_machine` records: its cases, its
    stages and its solves' inputs written (workflow.md § 7)."""
    return kit.apply("study.prep", engine="elmer", project=name, study=study)


def test_prep_writes_one_complete_case_per_point_named_by_its_content(laplace, this_machine):
    """Fails if `study prep` does not write the Laplace study's three cases in the study's own
    folder, each `case.json` in the shape models.md § 5.3 states — every quantity exact, every
    other number its exact text, every default written, nothing of the study's own beyond its
    numerics and each engine's own options — under the SHA-256 of its canonical JSON; or writes one
    again (models.md § 5.3)."""
    outcome = prepped()
    cases_there = written(laplace)
    assert outcome.ok() and sorted(outcome.added) == sorted(cases_there) and len(cases_there) == 3
    assert sorted(p.relative_to(laplace).as_posix() for p in (laplace / "cases").rglob("case.json")) == sorted(
        door.case_file(kit.opened(laplace), "potential_distribution", i) for i in cases_there)
    for name, data in cases_there.items():
        canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        assert hashlib.sha256(canonical).hexdigest() == name
        assert sorted(data) == ["component", "loop", "mesh", "numerics", "options", "point", "schema", "steps"]
        assert data["loop"] == [] and data["options"] == {}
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


def test_one_length_in_two_units_gives_one_case(tmp_path, this_machine):
    """Fails if a length an axis gives in nanometres and the same length another gives in
    micrometres make two cases — a value held as it is spelled, or read through a binary float
    (models.md § 2: "`{value = 500, unit = "nm"}` and `{value = 0.5, unit = "µm"}` give the same
    ID"; core.md § 11)."""
    made = []
    for name, values, unit in (("a", "[500]", "nm"), ("b", "[0.5]", "µm")):
        folder = kit.copy_template(tmp_path / "projects", "laplace_square", name)
        kit.rewrite(folder / "studies" / "potential_distribution.toml", AXIS,
                    f'[axes."project:definitions.side"]\nvalues = {values}\nunit = "{unit}"\n')
        made.append(prepped(name).added)
    assert made[0] == made[1] and len(made[0]) == 1


def test_two_studies_of_one_content_each_write_their_own_cases(laplace, this_machine):
    """Fails if two studies whose cases have the same content share a case folder, or if
    prepping one keeps, rather than writes, a case the other wrote (models.md § 5.3: "femkit never
    shares a case between studies, so two studies of the same content each write their own")."""
    (laplace / "studies" / "again.toml").write_text((laplace / "studies" / "potential_distribution.toml").read_text())
    kit.rewrite(laplace / "project.toml", 'studies = ["potential_distribution"]',
                'studies = ["potential_distribution", "again"]')
    first, second = prepped(study="potential_distribution"), prepped(study="again")
    assert len(first.added) == len(second.added) == 3 and second.kept == []
    assert sorted(written(laplace, "potential_distribution")) == sorted(written(laplace, "again")) \
        == sorted(first.added)
    listed = {s.name: sorted(c.id for c in s.written) for s in kit.run("case.list", project="laplace_square").studies}
    assert listed == {"again": sorted(second.added), "potential_distribution": sorted(first.added)}


def test_a_number_written_two_ways_gives_one_case_and_an_observable_none(tmp_path, this_machine):
    """Fails if a number's spelling — `0.5` or `5e-1`, a material's `1` or `1.0` —
    changes a case's ID, if adding an observable does, or if a material's value does not
    (models.md § 5.3: "So adding an observable changes no case ID"; "So `-1` and `-1.0` are one
    value"; a material's value is among "The quantities")."""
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


@pytest.mark.parametrize("project, file, old, new, code, subject", [
    ("laplace", "physics/electrostatics.toml", 'kind = "insulating"', 'kind = "grounded"', "has-findings",
     "physics:electrostatics"),
    ("laplace", "project.toml", 'studies = ["potential_distribution"]', "studies = []", "not-named",
     "study:potential_distribution"),
    ("laplace", "physics/electrostatics.toml", LEFT, LEFT.removesuffix('"}'), "unloadable", "physics:electrostatics"),
    ("laplace", "project.toml", "[definitions]\n", "[definitions\n", "unloadable", "project"),
    ("slab", *MISSPELT, "has-findings", kit.ENERGIES),
    ("slab", *UNCLOSED, "unloadable", kit.POTENTIALS),
    ("translated", *TAKES_TWO, "has-findings", "translator:line"),
    ("translated", *SPARE_TWICE, "has-findings", "translator:spare"),
    ("translated", *SPARE_NODES, "has-findings", "translator:spare"),
], ids=["a physics' finding", "the study not named", "a physics not loading", "the project file not loading",
        "an observables part reading it with an error", "an observables part not loading",
        "a translator serving it through another, with an error", "a second translator giving a form it needs",
        "a translator giving femkit's form/nodes"])
def test_a_study_with_findings_or_not_named_is_refused_and_nothing_is_written(request, project, file, old, new,
                                                                              code, subject, this_machine):
    """Fails if `study prep` writes cases, or fails otherwise than by a refusal naming the part,
    while a part the study uses, an observables part that reads it, or a translator serving it through
    another, or giving a form it needs beside another, has an error, or the project file does not name
    the study; or if a part that does not load, the project file and an observables part among them, is
    refused otherwise than the one way the door refuses one (models.md § 5.3: "Prep is refused, naming
    the part, while a part the study uses does not load, or `project check` has an error on one";
    workflow.md § 7: "a part the study uses, an observables part that reads it, or a translator of the
    project's that serves it (§ 2.4), has an error"; § 2.4: "It serves each study read by an
    observables part that takes the form it gives"; models.md § 5.2: "An observables part whose file
    does not load names no study it reads, since it names them in that file. So prep of every study
    is refused while it does not load"; projects.md
    § 3: "A component or study that the project file does not name is a finding: it is inert, and
    never loaded into a case"; models.md § 13: "`UsageError` · `unloadable`, the door's one
    refusal")."""
    folder = request.getfixturevalue(project)
    kit.rewrite(folder / file, old, new)
    with kit.refused(UsageError if code == "unloadable" else Refused, code, subject):
        prepped(folder.name)
    assert not (folder / "cases").exists()


@pytest.mark.parametrize("project, file, old, new, part, broken", [
    ("laplace", "physics/electrostatics.toml", LEFT, LEFT.removesuffix('"}'), "physics:electrostatics", "unloadable"),
    ("laplace", "physics/electrostatics.toml", 'kind = "insulating"', 'kind = "grounded"', "physics:electrostatics",
     "errors"),
    ("slab", *UNCLOSED, kit.POTENTIALS, "unloadable"),
    ("translated", *TAKES_TWO, "translator:line", "errors"),
], ids=["a physics with an unclosed quote", "a physics with an error", "an observables part not loading",
        "a translator serving it through another, with an error"])
def test_a_study_using_a_part_with_a_problem_needs_attention_naming_it_until_it_is_fixed(request, project, file,
                                                                                         old, new, part, broken):
    """Fails if a study using a part that does not load or has an error, or whose project holds an
    observables part that does not load, does not read *needs attention*, in a state of its own, while
    that part keeps its own state and its error; if `study list` and `case list` say `study prep` can
    make its cases, or say nothing of why not; if the study's card carries the part's error, or its
    state offers `study prep`; or if fixing the part does not give the study its own state back, with
    its prep (models.md § 5.1: "A study that uses a broken part reads *needs attention*, and offers no
    prep"; projects.md § 8: "`uses_errors`: it is a study, and a part it uses, an observables part
    that reads it, or a translator of the project's that serves it, has an error on it"; models.md
    § 5.2: "Each such study reads *needs attention*
    meanwhile"; "An observables part whose file does not load names no study it reads"; projects.md § 8: "The error
    stays on the part that has it, on that part's own card, and the study carries no copy of it. Once
    the part is fixed, the study is in its own state again")."""
    folder = request.getfixturevalue(project)
    name, study = folder.name, "study:potential_distribution"
    text = (folder / file).read_text()
    kit.rewrite(folder / file, old, new)
    for verb in ("study.list", "case.list"):
        assert [(s.name, s.makes, bool(s.why)) for s in kit.run(verb, project=name).studies] == [
            ("potential_distribution", False, True)]
    rows = {p.part: (p.state, p.shows) for p in kit.run("project.check", project=name).parts}
    assert (rows[part], rows[study]) == ((broken, "needs attention"), ("uses_errors", "needs attention"))
    nodes = {n.address: n for n in kit.run("project.graph", project=name).graph.nodes}
    assert len(nodes[study].facts) == 1
    assert nodes[study].issues == [] and nodes[study].actions == []
    assert any(i.severity == "error" for n in nodes.values() if n.address == part or n.part == part
               for i in n.issues)
    (folder / file).write_text(text)
    checked = kit.run("project.check", project=name)
    assert {p.part: p.state for p in checked.parts}[study] == "complete"
    assert [a.call.request["study"] for a in checked.next] == ["potential_distribution"]


def test_case_list_shows_each_studys_cases_their_point_and_a_study_whose_cases_prep_cannot_make(laplace, this_machine):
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


def test_case_list_orders_a_studys_cases_by_their_point_as_the_study_lists_it(laplace, this_machine):
    """Fails if `case list` orders a study's cases otherwise than by their point — axis by axis as
    the study declares its axes, each value where the study lists it, neither by ID nor by value —
    those the study makes now first, then those it no longer makes in that order, a value it no
    longer lists after those it does, by its value (models.md § 5.3)."""
    size, side = "mesh:uniform:size", "project:definitions.side"
    study = laplace / "studies" / "potential_distribution.toml"
    kit.rewrite(study, f'[axes."{size}"]',                             # declared first, though it sorts last
                f'[axes."{side}"]\nvalues = [2, 1]\nunit = "m"\n\n[axes."{size}"]')
    kit.rewrite(study, "[0.1, 0.05, 0.025]", "[0.05, 0.1, 0.025]")
    prepped()

    def listed() -> list[tuple[str, str, bool]]:
        held = by_name(kit.run("case.list", project="laplace_square"))["potential_distribution"]
        return [(c.point[side], c.point[size], c.made) for c in held.written]

    points = [(b, s) for b in ("2 m", "1 m") for s in ("0.05 m", "0.1 m", "0.025 m")]
    assert listed() == [(b, s, True) for b, s in points]
    kit.rewrite(laplace / "mesh" / "uniform.toml", "# growth = 0.5", "growth = 0.5")   # each point anew
    prepped()
    assert listed() == [(b, s, True) for b, s in points] + [(b, s, False) for b, s in points]
    kit.rewrite(study, "[0.05, 0.1, 0.025]", "[0.2, 0.05]")
    no_longer = ("0.05 m", "0.025 m", "0.025 m", "0.1 m", "0.1 m")    # listed first; the others by value
    assert listed() == [(b, "0.05 m", True) for b in ("2 m", "1 m")] + [
        (b, s, False) for b in ("2 m", "1 m") for s in no_longer]


def test_an_axis_value_out_of_its_recipes_range_is_a_finding_and_prep_makes_nothing(laplace, this_machine):
    """Fails if an axis giving a recipe's size a value its recipe's own rules refuse — 0 m — passes
    `project check` and `study prep`, to fail only once the mesh step runs (models.md § 5.1: a
    recipe's value "checked again by its own rules at that key"; mesh.md § 1)."""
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


def test_axes_that_step_together_make_as_many_cases_as_each_has_values_crossed_as_one(laplace, this_machine):
    """Fails if two axes a group steps together are crossed — nine cases where the n-th case takes
    each one's n-th value — or the group is not crossed as one axis with the others, at its first
    axis's place in the cases' order, which `case list` shows; the bias, which only the solve is
    handed, making cases with the side the script reads (models.md § 5.1: "An axis that steps
    together with one that makes cases makes cases too"; § 5.3)."""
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
def test_a_group_breaking_its_rule_is_a_finding_at_its_key_and_prep_makes_nothing(laplace, text, code, this_machine):
    """Fails if a group of axes stepping together that names an address no axis of the study has,
    an axis an earlier group names, or axes holding different numbers of values is not an error at
    the group's key, `together.<name>`, which `study prep` refuses (models.md §§ 5.1, 13)."""
    step_together(laplace, text)
    found = [(i.code, i.key) for i in kit.run("project.check", project="laplace_square").issues if i.code == code]
    assert found and found[0][1].startswith("together.")
    with kit.refused(Refused, "has-findings"):
        prepped()


# ------------------------------------------------------------------ an axis's values and its unit (models.md § 5.1)

def test_an_axis_states_its_values_as_plain_numbers_and_its_unit_once(laplace, this_machine):
    """Fails if an axis's values — plain numbers, its `unit` stated once — do not reach each case
    exactly in what it varies: a recipe's size in its unit, in its point and its recipe alike, 100
    and 100.0 one case; a definition in its unit's dimension, a dimensionless numerics field as
    itself and a dataset by its name, none of which the geometry or the mesh is handed, each in the
    case's loop's sets, in order; or if `case list` does not show each size with its axis's unit
    beside how many sets its case's loop holds (models.md § 5.1: "Its values are plain numbers, with
    its `unit` stated once on the axis"; "Every other axis is its case's loop";
    "femkit converts the values to what the varied field reads"; § 5.3: "So `-1` and `-1.0` are one
    value"; core.md § 11)."""
    kit.rewrite(laplace / "studies" / "potential_distribution.toml",
                f'values = [0.1, 0.05, 0.025]\n# {described(Axis.model_fields["unit"])}\nunit = "m"',
                'values = [100, 100.0, 50]\nunit = "mm"\n\n[axes."project:definitions.bias"]\n'
                'values = [1, 2.5]\nunit = "kV"\n\n[axes."study:potential_distribution:numerics.element.degree"]\n'
                'values = [1]\n\n[axes."component:square:assign.domain.datasets.relative_permittivity"]\n'
                'values = ["definition"]\n')
    assert not [i for i in kit.run("project.check", project="laplace_square").issues
                if i.severity == "error" and i.file == "studies/potential_distribution.toml"]
    assert len(prepped().added) == 2
    degree, dataset = ("study:potential_distribution:numerics.element.degree",
                       "component:square:assign.domain.datasets.relative_permittivity")
    held = sorted((d["point"]["mesh:uniform:size"]["value"], d["mesh"]["size"]["value"], d["numerics"]["element"]["degree"],
                   [(s["project:definitions.bias"]["value"], s[degree], s[dataset]) for s in d["loop"]])
                  for d in written(laplace).values())
    assert held == [(size, size, "1", [("1000", "1", "definition"), ("2500", "1", "definition")])
                    for size in ("1/10", "1/20")]
    listed = by_name(kit.run("case.list", project="laplace_square"))["potential_distribution"].written
    assert [(w.point["mesh:uniform:size"], w.sets) for w in listed] == [("100 mm", 2), ("50 mm", 2)]


@pytest.mark.parametrize("axis, right", [
    ('values = [0.1, 0.05, 0.025]\nunit = "V"\n', '"m"'),                           # one of another dimension
    ('values = ["0.1 m"]\nunit = "m"\n', None),                                     # a text, never a quantity
], ids=["a unit of another dimension", "a value written as text"])
def test_an_axis_whose_unit_or_value_does_not_fit_what_it_varies_is_a_finding_at_its_key(laplace, axis, right):
    """Fails if an axis varying a length states a unit of another dimension — or gives a value as a
    text — and `project check` does not say so at its key, the unit what it varies is written in its
    right value (models.md § 5.1: a recipe's value is "compared with the dimension of what the key
    holds now"; core.md § 11: "No quantity is written as a text"; "A text where a quantity belongs
    is a finding"). Neither code, `bad-axis-unit` nor `bad-axis-value`, is in models.md § 13's table
    yet."""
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


def test_a_refusal_on_findings_carries_every_finding_it_rests_on(laplace, this_machine):
    """Fails if `study prep`, refused while parts its study uses have findings, carries only the first
    of them, or none, so the person learns of them one at a time (core.md § 9: `Refusal.issues`, "the
    findings it rests on")."""
    kit.rewrite(laplace / "physics/electrostatics.toml", 'kind = "insulating"', 'kind = "grounded"')
    kit.rewrite(laplace / "studies" / "potential_distribution.toml", "values = [0.1, 0.05, 0.025]", "values = [0.1, 0]")
    errors = [i for i in kit.run("project.check", project="laplace_square").issues if i.severity == "error"]
    with kit.refused(Refused, "has-findings") as caught:
        prepped()
    assert len({i.subject.split(":")[1] for i in errors}) == 2 and list(caught.value.issues) == errors
