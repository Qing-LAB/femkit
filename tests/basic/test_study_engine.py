"""A study is the problem's design and names no engine; its observables come after it (ADR 0025;
models.md §§ 2, 5.1, 5.2, 11; projects.md § 4): a file writing `engine` not loading; a tool's own
options in a table named after no tool that takes them, or an engine's in a place it has not or beside
its groups, a finding; a recipe's key a mesher's table could hold, one finding at its key; the engines
that can solve a study shown as a fact, and alone offered as the engine its prep asks for; a part's
file stating another shape not loading; a mesh recipe writing `mesher` not loading;
the observables part — a folder, its file and its script read without running it, ranked after
the studies it reads, the wire from each study to it; and an error in it holding back nothing a
study makes. On copies of the templates."""

from __future__ import annotations

import pytest

from femkit.core.errors import Refused
from femkit.core.sentence import toml_line
from tests import kit
from tests.kit import laplace, this_machine  # noqa: F401 -- fixtures

STUDY = "studies/potential_distribution.toml"
PART = "observables/midpoint_potential"


def checked(name: str = "laplace_square"):
    """`project check` of the project ``name``."""
    return kit.run("project.check", project=name)


def at(result, code: str, file: str | None = None, key: str | None = None) -> list:
    """The findings of ``code``, at ``file`` and ``key`` where given."""
    return [i for i in result.issues if i.code == code and (file is None or i.file == file)
            and (key is None or i.key == key)]


def state(result, part: str) -> str:
    """A part's state, as `project check`'s table gives it."""
    return {r.part: r.state for r in result.parts}[part]


# ------------------------------------------------------------------ a study names no engine

@pytest.mark.parametrize("file, old, key, part", [
    (STUDY, 'component = "square"', "engine", "study:potential_distribution"),
    ("mesh/uniform.toml", "schema = 3", "mesher", "mesh:uniform"),
], ids=["a study's engine", "a recipe's mesher"])
def test_a_study_or_recipe_naming_who_solves_or_meshes_does_not_load_its_finding_at_the_key(laplace, file, old, key,
                                                                                           part):
    """Fails if a study's file that writes `engine`, or a recipe's that writes `mesher`, loads, or is
    not one finding at that key: neither names who solves or meshes, chosen at prep (models.md § 5.1:
    "A study's file that writes `engine` does not load: it is an unknown key, with the finding at
    it"; mesh.md § 1: "A file that writes `mesher` does not load: it is an unknown key, refused
    at the key"; ADR 0025 decision 1)."""
    kit.rewrite(laplace / file, old, f'{old}\n{key} = "elmer"')
    assert at(checked(), "unloadable", file, key)
    assert kit.opened(laplace).parts[part].data is None


def test_an_engines_own_options_in_a_section_it_has_not_are_a_finding_at_the_key_naming_its_sections(laplace):
    """Fails if `[elmer.solvr]` in a study is not one finding at `elmer.solvr` naming each section of
    Elmer's input, `solver` its closest choice (models.md § 5.1: "a place the engine has not,
    `no-such-place`, naming the places it has")."""
    with (laplace / STUDY).open("a") as f:
        f.write('\n[elmer.solvr]\n"Linear System Max Iterations" = 500\n')
    (found,) = at(checked(), "no-such-place", STUDY, "elmer.solvr")
    sections = kit.shipped("engines")["elmer"].sections
    assert found.choices[0] == '"solver"' and len(found.choices) == len(sections)


RECIPE = "mesh/uniform.toml"


@pytest.mark.parametrize("file, table, key, tool", [
    (RECIPE, '[gmhs]\n"Mesh.Algorithm" = 6', "gmhs", "gmsh"),
    (STUDY, '[elmr.solver]\n"Linear System Max Iterations" = 500', "elmr", "elmer"),
], ids=["a recipe's", "a study's"])
def test_a_table_of_own_options_named_after_no_tool_that_takes_them_is_one_finding_at_it(laplace, file, table, key,
                                                                                        tool):
    """Fails if a table of a tool's own options named after no tool that takes them, in a recipe or a
    study, is not one finding at its key, `no-such-tool`, the closest tool its first choice (models.md
    § 13: "a table of a tool's own options, in a mesh recipe or a study, named after no tool that
    takes them"; mesh.md § 1: "A table named after no mesher that takes options is a finding at its
    key")."""
    with (laplace / file).open("a") as f:
        f.write(f"\n{table}\n")
    (found,) = at(checked(), "no-such-tool", file)
    assert found.key == key and found.choices[0] == toml_line(tool), (found.key, found.choices)


@pytest.mark.parametrize("table, code, key", [
    ('[elmer.boundary_condition]\n"Target Boundaries" = 1', "group-needed",
     'elmer.boundary_condition."Target Boundaries"'),
    ('[elmer.solver.left]\n"Linear System Max Iterations" = 500', "no-group-here", "elmer.solver.left"),
], ids=["a group's section", "a section of no group"])
def test_an_engines_option_beside_its_sections_groups_is_one_finding_at_it(laplace, table, code, key):
    """Fails if an entry of a section Elmer writes for each group that is no group's table, or a group's
    table in a section it writes for no group, is not one finding at its key (models.md § 5.1: "an
    entry of a place written for each group that is no group's table, `group-needed`; and a group's
    table in any other place, `no-group-here`")."""
    with (laplace / STUDY).open("a") as f:
        f.write(f"\n{table}\n")
    assert [i.key for i in at(checked(), code, STUDY)] == [key]


def test_a_misspelt_recipe_key_a_meshers_table_could_hold_is_one_finding_at_it_naming_the_key(laplace):
    """Fails if `szie` beside a missing `size` in a recipe, whose value a mesher's table could hold, is
    not one finding at `szie` naming `size` (core.md § 2: "where it most nearly spells a missing key
    beside it: `szie = 0.1`, or `szie = {value = 0.1, unit = "m"}` beside a missing `size`, is no key
    here")."""
    kit.rewrite(laplace / RECIPE, 'size = {value = 0.1, unit = "m"}', 'szie = {value = 0.1, unit = "m"}')
    (found,) = at(checked(), "unloadable", RECIPE)
    assert found.key == "szie" and found.choices[0] == "size", (found.key, found.choices)


def test_a_meshers_option_whose_dotted_name_toml_reads_as_a_table_is_one_finding_at_it(laplace):
    """Fails if `Mesh.Algorithm = 6`, unquoted in a recipe's `[gmsh]`, which TOML reads as a table
    `Mesh`, is not one finding at `gmsh.Mesh`, the key its file writes (core.md § 2: "a wrong value
    inside it is one problem at the key its file writes")."""
    with (laplace / RECIPE).open("a") as f:
        f.write("\n[gmsh]\nMesh.Algorithm = 6\n")
    (found,) = at(checked(), "unloadable", RECIPE)
    assert found.key == "gmsh.Mesh", found.key


def test_the_engines_that_can_solve_a_study_are_a_fact_of_project_check_and_study_list(laplace, definitions):
    """Fails if `project check` and `study list` do not show, for each study, the engines that can
    solve it — each an engine with a route to the study's mesh: with NGSolve's route from a
    component's own mesh left out, Elmer alone for a component writing its own — or if an engine that
    cannot is a finding, since no engine is chosen in the file (models.md §§ 5.1, 11.1; workflow.md
    § 2.2; definitions.md § 4)."""
    def engines():
        rows = {r.part: r for r in checked().parts}
        listed = {s.name: s for s in kit.run("study.list", project="laplace_square").studies}
        return rows["study:potential_distribution"].engines, listed["potential_distribution"].engines

    assert engines() == (["elmer", "ngsolve"], ["elmer", "ngsolve"])
    kit.elmer_alone(laplace, definitions)
    assert engines() == (["elmer"], ["elmer"])
    assert not at(checked(), "no-input")
    assert {r.part: r.state for r in checked().parts}["study:potential_distribution"] != "errors"


def test_the_prep_a_study_offers_asks_for_one_of_the_engines_that_can_solve_it(laplace, this_machine, definitions):
    """Fails if the `study prep` a study's state offers — the part's next step in `project check`,
    `study list` and the graph, as the page's prepare action — does not ask for the engine that solves
    it, a fill of the request's `engine` which may be left unset, its choices the engines that can
    solve the study, by the one rule `study.solvers` — Elmer alone, for a component writing its own
    mesh with NGSolve's route from one left out — never every engine femkit declares, which the
    command line would refuse (workflow.md § 7:
    "its choices are the engines that can solve the study, by the one rule `solvers` … So the page offers
    no engine that the command line would refuse"; core.md § 7; web.md § 7.2)."""
    def offered() -> list[list[str] | None]:
        (prep,) = checked().next
        (listed,) = kit.run("study.list", project="laplace_square").next
        node = next(n for n in kit.run("project.graph", project="laplace_square").graph.nodes
                    if n.address == "study:potential_distribution")
        out = []
        for action in (prep, listed, *node.actions):
            (fill,) = action.fills
            assert action.call.operation == "study.prep" and (fill.field, fill.required) == ("engine", False)
            out.append(next((s["enum"] for s in [fill.json_schema, *fill.json_schema.get("anyOf", ())]
                             if "enum" in s), None))
        return out

    assert offered() == [["elmer", "ngsolve"]] * 3
    kit.elmer_alone(laplace, definitions)
    assert offered() == [["elmer"]] * 3


# ------------------------------------------------------------------ the shapes

def test_a_part_file_stating_another_shape_is_one_finding_at_schema_naming_the_one_femkit_reads(laplace):
    """Fails if a study's file stating an earlier shape than its kind's — `schema = 2`, before its
    shape lost keys — loads, or is not one finding at `schema` whose right value is the shape femkit
    reads (models.md § 2: "A file stating another number does not load. It gets the finding every
    file that does not match its schema gets, at `schema`, naming the number femkit reads")."""
    kit.rewrite(laplace / STUDY, "schema = 3", "schema = 2")
    (found,) = at(checked(), "unloadable", STUDY, "schema")
    assert (found.right, found.choices) == ("3", ())


# ------------------------------------------------------------------ the observables part

OBSERVABLES, SCRIPT = f"{PART}/observables.toml", f"{PART}/observe.py"


@pytest.mark.parametrize("file, old, new, code, where", [
    (OBSERVABLES, 'studies = ["potential_distribution"]', 'studies = ["potential_distribution", "nowhere"]',
     "no-such-part", (OBSERVABLES, "studies")),
    (OBSERVABLES, 'function = "potential_centre"', 'function = "potential_corner"', "no-such-function",
     (OBSERVABLES, "observables.potential_centre.function")),
    (SCRIPT, "def potential_centre(case):", "def potential_centre(case, where):", "takes-arguments",
     (OBSERVABLES, "observables.potential_centre.function")),
    (OBSERVABLES, 'unit = "V"', 'unit = "Volt"', "bad-unit", (OBSERVABLES, "observables.potential_centre.unit")),
    (OBSERVABLES, 'type = "float"', 'type = "int"', "bad-unit", (OBSERVABLES, "observables.potential_centre.unit")),
    (SCRIPT, "def potential_centre(case):", "THRESHOLD = 1\n\n\ndef potential_centre(case):", "top-level",
     (SCRIPT, None)),
])
def test_an_observables_part_is_checked_before_anything_runs(laplace, file, old, new, code, where):
    """Fails if an observables part naming a study the project lacks, an observable whose function
    `observe.py` lacks or that takes other than one argument, whose unit does not read or an `int`'s
    that is not `1`, or an `observe.py` running a statement at its top level, is not a finding at its
    key or line — `observe.py` read without running it (models.md § 5.2: "a study `studies` names that
    the project does not have"; "a `function` that `observe.py` lacks, or one that does not take one
    argument"; "a `type` or `unit` a typed value could not have"; "A statement at its top level that
    is neither an import nor a function is a finding"; § 3: "an `int` takes `"1"` alone")."""
    kit.rewrite(laplace / file, old, new)
    assert at(checked(), code, *where), [(i.code, i.file, i.key) for i in checked().issues]


#: A second observable over `x`, in a unit other than `potential_centre`'s; and an axis of the case's
#: loop, the bias, which only the solve reads, beside `potential_centre` over a dimension of its name.
SECOND = ('# dims = { x = "m" }', 'dims = { x = "nm" }\n\n[observables.second]\nfunction = "potential_centre"\n'
                                  'type = "float"\nunit = "V"\ndims = { x = "um" }')
LOOPED = ('[axes."mesh:uniform:size"]', '[axes."project:definitions.bias"]\nvalues = [0.5, 1]\nunit = "V"\n\n'
                                       '[axes."mesh:uniform:size"]')


@pytest.mark.parametrize("edits, code, key", [
    ([(OBSERVABLES, *SECOND)], "dimension-two-units", "observables.second.dims.x"),
    ([(STUDY, *LOOPED), (OBSERVABLES, '# dims = { x = "m" }', 'dims = { bias = "V" }')], "dimension-of-loop",
     "observables.potential_centre.dims.bias"),
], ids=["two-units", "of-the-loop"])
def test_a_dimension_of_an_observables_part_has_one_unit_and_is_none_of_a_loops(laplace, edits, code, key):
    """Fails if `project check` lets a dimension two observables of one part lie over take two units,
    or an observable's `dims` name a dimension of the loop of a study its part reads, rather than
    saying each as an error at the later observable's `dims.<dimension>` (models.md § 5.2: "a later
    observable whose `dims` gives a dimension another unit than an earlier one gave it is an error,
    `dimension-two-units`"; "a `dims` dimension named as a loop dimension of a study the part reads is
    an error too, `dimension-of-loop`"). The first names the earlier unit as its right value."""
    for file, old, new in edits:
        kit.rewrite(laplace / file, old, new)
    (found,) = at(checked(), code, OBSERVABLES, key)
    assert found.severity == "error"
    if code == "dimension-two-units":
        assert found.right == toml_line("nm")             # as the file writes it


GEOMETRY = "components/square/geometry.py"


@pytest.mark.parametrize("script, before, femkit", [
    (SCRIPT, "def potential_centre(case):", True),
    (GEOMETRY, "import gmsh\n", False),
], ids=["observe.py", "geometry.py"])
def test_a_script_may_import_what_its_environment_provides_its_project_declares_and_the_standard_library(
        laplace, script, before, femkit):
    """Fails if a script of the person's — `observe.py` or a component's `geometry.py` — may import a
    module neither its environment provides, nor a package its project lists, nor a zip module of its
    project's `modules/` folder holds, nor Python's standard library — a finding at its line — or may
    not import one of them: one its project lists, by the name the project states it is imported by;
    a module a zip module holds; any module of the standard library (models.md §§ 2, 5.2; geometry.md
    § 2: "An import of anything else is `bad-import`, a finding of `project check` at its line";
    ADR 0037 decision 3, amended by the person, 2026-12-16); or may not import femkit's store and
    comparison by their full names where translation.md § 9 lets it, `observe.py` and never
    `geometry.py`, or may import any other module of femkit's (translation.md § 9: "An import of any
    other module of femkit's is `bad-import` at its line")."""
    imports = ("import skimage\nimport example_tool\nimport json\nimport itertools\nimport shapes\n"
               "import femkit.programs.compare as compare\nfrom femkit.programs import store\n"
               "from femkit.programs import documents\nimport femkit.results.readings as readings\n")
    kit.rewrite(laplace / script, before, imports + before)
    line = (laplace / script).read_text().splitlines().index("import skimage") + 1
    refused = {(script, line + 7), (script, line + 8)} | (set() if femkit else {(script, line + 5), (script, line + 6)})
    assert {(i.file, i.line) for i in at(checked(), "bad-import")} == {
        (script, line), (script, line + 1), (script, line + 4)} | refused
    kit.zip_module(laplace, "shapes", {"shapes.py": "SQUARE = 4\n"})
    kit.packages_listed(laplace, '[{ conda = "scikit-image", module = "skimage" }, '
                                 '{ pip = "example-tool", module = "example_tool" }]')
    assert {(i.file, i.line) for i in at(checked(), "bad-import")} == refused


def test_a_forbidden_import_in_observe_py_says_what_would_be_right(laplace):
    """Fails if an import `observe.py` may not make is not a finding at its line that says what would
    be right — its package named in the project file's one `packages` list, with the line to write —
    or a module of Python's own standard library `definitions.py` may not import, which no package
    brings, or a package for a script whose environment takes no project's packages,
    `definitions.py`, is told so (models.md §§ 2, 3, 5.2; core.md § 10: a finding says what would be
    right); or if a module of femkit's it may not import is told to be added as a package
    (translation.md § 9: "and names no package to add: no project lists femkit")."""
    kit.rewrite(laplace / SCRIPT, "def potential_centre(case):",
                "import skimage.filters\nimport femkit.results.readings\n\n\ndef potential_centre(case):")
    found, femkit = sorted(at(checked(), "bad-import", SCRIPT), key=lambda i: i.line)
    assert 'packages = ["skimage"]' in kit.apart(found.sentence)
    assert not [s for s in kit.apart(femkit.sentence) if "packages" in s]
    kit.rewrite(laplace / "definitions.py", "import numpy as np", "import numpy as np\nimport skimage\nimport os")
    others = at(checked(), "bad-import", "definitions.py")
    assert len(others) == 2 and not [s for i in others for s in kit.apart(i.sentence) if "packages" in s]


def test_two_parts_reading_one_study_name_an_observable_once(laplace):
    """Fails if two observables parts reading one study that give an observable the same name are
    not one finding, at the later part's observable in the reading order (models.md § 5.2)."""
    import shutil
    shutil.copytree(laplace / PART, laplace / "observables" / "second")
    (found,) = at(checked(), "observable-twice")
    assert (found.file, found.key) == ("observables/second/observables.toml", "observables.potential_centre")


def test_an_observables_part_comes_after_the_studies_it_reads(laplace):
    """Fails if an observables part does not come after the studies it reads in the chain's order —
    an error of its own said after a study's, the studies checked first — and in the reading order —
    `project check`'s table, the graph's nodes — so a person reads it where the work puts it
    (projects.md § 4; ADR 0025)."""
    kit.rewrite(laplace / OBSERVABLES, 'unit = "V"', 'unit = "Volt"')
    kit.rewrite(laplace / STUDY, 'display = ["m", "V", "V/m"]', 'display = ["Vx"]')
    assert [i.file for i in checked().issues if i.code == "bad-unit"] == [STUDY, OBSERVABLES]
    rows = [r.part for r in checked().parts]
    assert rows.index("observables:midpoint_potential") > rows.index("study:potential_distribution")
    nodes = [n.address for n in kit.run("project.graph", project="laplace_square").graph.nodes if n.family == "part"]
    assert nodes.index("observables:midpoint_potential") > nodes.index("study:potential_distribution")


def test_the_wire_runs_from_each_study_into_the_observables_part_that_reads_it(laplace):
    """Fails if the graph's wire between a study and the observables part reading it does not run
    from the study to the part, by the data itself — the part's `studies` naming it (models.md
    § 11.2; web.md § 2.2)."""
    graph = kit.run("project.graph", project="laplace_square").graph
    wired = {(w.source, w.target, w.target_port) for w in graph.wires if w.target == "observables:midpoint_potential"}
    assert ("study:potential_distribution", "observables:midpoint_potential", "studies") in wired


def test_an_error_in_an_observables_part_holds_back_no_study_it_reads(laplace, this_machine):
    """Fails if an error in an observables part stops `study prep` making the cases of a study it
    reads and every other stage — it is no part a study uses — or prep makes its observe stages, or
    says no warning `part-errors` naming it as what holds them back (models.md §§ 5.2, 5.3;
    workflow.md §§ 6, 7)."""
    kit.rewrite(laplace / f"{PART}/observables.toml", 'unit = "V"', 'unit = "Volt"')
    assert at(checked(), "bad-unit")
    outcome = kit.apply("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    assert len(outcome.added) == 3
    kinds = {r.stage.split("/")[1] for r in outcome.stages}
    assert {"geometry", "mesh", "solve", "read"} <= kinds and "observe" not in kinds
    assert [(i.severity, i.subject) for i in outcome.issues if i.code == "part-errors"] == [
        ("warning", "observables:midpoint_potential")]


def test_a_finding_in_observe_py_is_its_parts(laplace):
    """Fails if a finding in an observables part's `observe.py` — an import it may not make — is not
    counted by the part's state, which reads `errors`, and held by its node in the graph: a file of
    a part, `<part>@<file>`, is the part's (projects.md §§ 5, 8; core.md § 10)."""
    kit.rewrite(laplace / SCRIPT, "def potential_centre(case):", "import skimage\n\n\ndef potential_centre(case):")
    result = checked()
    (found,) = at(result, "bad-import", SCRIPT)
    assert found.subject == "observables:midpoint_potential@observe.py"
    assert state(result, "observables:midpoint_potential") == "errors"
    graph = kit.run("project.graph", project="laplace_square").graph
    (node,) = [n for n in graph.nodes if n.address == "observables:midpoint_potential"]
    assert [i.code for i in node.issues] == ["bad-import"]


def test_an_observables_check_is_one_finding_per_line_and_code_naming_every_study_it_reads(laplace):
    """Fails if a group `observe.py` reads under `defs` that the component of the studies the part
    reads does not promise — two studies — is said more than once at its line, or its one message
    does not name each study (core.md § 10: "One problem is one finding. A check says it once per key
    and code"; translation.md § 9: "Each names every study where the chain names nothing"; models.md
    § 5.2; the person, 2026-11-27)."""
    (laplace / "studies" / "second.toml").write_text((laplace / STUDY).read_text())
    for file in ("project.toml", OBSERVABLES):
        kit.rewrite(laplace / file, 'studies = ["potential_distribution"]',
                    'studies = ["potential_distribution", "second"]')
    kit.rewrite(laplace / SCRIPT, "    centre = defs.side / 2",
                "    centre = defs.side / 2 + defs.groups.top.dimension")
    line = next(n for n, text in enumerate((laplace / SCRIPT).read_text().splitlines(), 1)
                if "defs.groups.top.dimension" in text)
    (found,) = at(checked(), "not-promised", SCRIPT)
    assert found.line == line and found.severity == "error"
    assert {"potential_distribution", "second"} <= set(kit.apart(found.sentence))


def test_a_second_step_is_refused_until_steps_are_built(laplace, this_machine):
    """Fails if a study holding a second step is not an error at its steps, so `study prep` refuses
    it (models.md § 5.1: "A study holds one step
    until several are built …: each step after the first is an error, `not-built`, at its key, and
    the error refuses prep")."""
    kit.rewrite(laplace / STUDY, "[numerics]", '[steps.again]\nphysics = "electrostatics"\nkind = "stationary"\n\n'
                                               "[numerics]")
    (found,) = at(checked(), "not-built", STUDY, "steps.again")
    assert found.severity == "error"
    with kit.refused(Refused, "has-findings"):
        kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
