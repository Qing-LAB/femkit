"""What a script of the person's reads under `defs` (translation.md §§ 4, 9): each chain of names it
reads held, before any job runs, to where each name can be read and to what the studies it reads name;
any other use of `defs` a finding at its line; a definition named as one of femkit's tables a finding
at the definition. On copies of the Laplace template, through `project check`."""

from __future__ import annotations

import pytest

from tests import kit
from tests.kit import laplace  # noqa: F401 -- fixtures
from femkit.models import defs
from femkit.models import definitions
from femkit.projects import checking

GEOMETRY = "components/square/geometry.py"
OBSERVE = "observables/midpoint_potential/observe.py"
READ = "    side = defs.frame.side\n"
IMPORT = "import project.definitions as defs\n"
CENTRE = "    centre = defs.side / 2"
ZIP = "modules/shapes.zip"


def checked():
    """`project check` of the Laplace copy."""
    return kit.run("project.check", project="laplace_square")


def changed(laplace, file: str, old: str, new: str, marked: str) -> int:
    """``file`` of the Laplace copy with ``old`` written ``new``: the line ``marked``, its comment aside."""
    kit.rewrite(laplace / file, old, new)
    (line,) = [i for i, text in enumerate((laplace / file).read_text().splitlines(), 1)
               if text == marked or text.startswith(marked + " ")]
    return line


def defined(laplace, **written: str) -> None:
    """The Laplace copy's project file with each definition of ``written`` added, by its name, its body
    as the file writes it."""
    with open(laplace / "project.toml", "a", encoding="utf-8") as f:
        f.write("".join(f"\n[definitions.{name}]\n{body}\n" for name, body in written.items()))


@pytest.mark.parametrize("old, new, marked", [
    (READ, '    side = getattr(defs, "frame").side\n', '    side = getattr(defs, "frame").side'),
    (READ, "    side = defs.frame.side + 0 * len(vars(defs))\n", "    side = defs.frame.side + 0 * len(vars(defs))"),
    (READ, "    side = defs.frame.side + 0 * build(defs)\n", "    side = defs.frame.side + 0 * build(defs)"),
    (READ, "    held = defs\n    side = held.frame.side\n", "    held = defs"),
    ("import project.definitions as defs\n", "import project.definitions as defs\nimport project.definitions as d\n",
     "import project.definitions as d"),
    ("import project.definitions as defs\n",
     "import project.definitions as defs\nfrom project.definitions import frame\n", "from project.definitions import frame"),
], ids=["getattr", "vars", "handed on", "another name", "imported as another name", "a name imported from it"])
def test_a_use_of_defs_that_is_no_chain_of_names_is_a_finding_at_its_line(laplace, old, new, marked):
    """Fails if a use of `defs` the static reader cannot follow — `getattr`, `vars`, `defs` handed on,
    another name for it, or a name imported from it — is not one error at its line, `defs-not-a-chain`,
    before any job runs (translation.md § 9: "Any other use of it is an error of `project check` at
    its line, `defs-not-a-chain`")."""
    line = changed(laplace, GEOMETRY, old, new, marked)
    found = [(i.code, i.severity, i.line) for i in checked().issues if i.file == GEOMETRY]
    assert found == [("defs-not-a-chain", "error", line)]


@pytest.mark.parametrize("file, old, new, marked, right", [
    (GEOMETRY, READ, "    side = defs.side\n", "    side = defs.side", "defs.frame.side"),
    (GEOMETRY, READ, "    side = defs.frame.side + 0 * len(defs.engine.name)\n",
     "    side = defs.frame.side + 0 * len(defs.engine.name)", None),
    (GEOMETRY, READ, "    side = defs.frame.side + 0 * defs.bias\n", "    side = defs.frame.side + 0 * defs.bias", None),
    ("definitions.py", "import project.definitions as defs          # femkit's: every definition, constant or "
                       "computed\n",
     "import project.definitions as defs\n\n\ndef half():\n    return defs.frame.side / 2\n",
     "    return defs.frame.side / 2", None),
], ids=["a length in SI in a geometry", "the engine in a geometry", "a voltage in a geometry",
        "the frame in definitions.py"])
def test_a_name_read_where_its_script_cannot_read_it_is_a_finding_at_its_line(laplace, file, old, new, marked,
                                                                             right):
    """Fails if a name read in a script that cannot read it — a length in metres, the engine, or a value
    of another dimension than an angle or a number, in a geometry script; the frame's lengths in
    `definitions.py` — is not one error at its line, `read-not-here`, its right value, for a length,
    `defs.frame.<name>`; or if `observe.py`, which reads every name, reading the frame and the engine
    is a finding (translation.md § 9: "Where each name can be read"; "A name read where its script
    cannot read it is an error of `project check` at its line, `read-not-here`"; "So a geometry is
    never drawn at the wrong scale")."""
    line = changed(laplace, file, old, new, marked)
    found = [(i.code, i.line, i.right) for i in checked().issues if i.file == file]
    assert found == [("read-not-here", line, right)]


def test_observe_py_reads_every_name_and_a_geometry_an_angle_or_a_number(laplace):
    """Fails if `observe.py` reading the frame and the engine, or a geometry script reading a
    definition that is a plain number as `defs.<name>`, is a finding: each reads it where the table
    of where each name can be read lets it (translation.md § 9)."""
    with open(laplace / "project.toml", "a", encoding="utf-8") as f:
        f.write('\n[definitions.layers]\ntype = "int"\nvalue = 4\nunit = "1"\n')
    kit.rewrite(laplace / OBSERVE, "    centre = defs.side / 2",
                "    centre = defs.frame.side / 2 + 0 * len(defs.engine.name)")
    kit.rewrite(laplace / GEOMETRY, READ, "    side = defs.frame.side + 0 * defs.layers\n")
    assert [i for i in checked().issues if i.file in (OBSERVE, GEOMETRY)] == []


def test_a_definition_bearing_a_name_femkit_gives_under_defs_is_a_finding_at_the_definition(laplace):
    """Fails if a definition named as one of femkit's tables under `defs`, `mesh`, is not one error at
    the definition, `reserved-name`, so `defs.mesh` would mean two things (translation.md § 4: "The
    names femkit gives under `defs` are never the name of one of your definitions. `project check`
    says so at the definition, `reserved-name`")."""
    with open(laplace / "project.toml", "a", encoding="utf-8") as f:
        f.write('\n[definitions.mesh]\ntype = "float"\nvalue = 0.1\nunit = "m"\n')
    found = [(i.code, i.severity, i.file, i.key) for i in checked().issues if i.code == "reserved-name"]
    assert found == [("reserved-name", "error", "project.toml", "definitions.mesh")]


@pytest.mark.parametrize("file, old, new, marked, code", [
    (GEOMETRY, READ, "    side = defs.frame.gap\n", "    side = defs.frame.gap", "no-such-definition"),
    (OBSERVE, CENTRE, "    centre = defs.sid / 2", "    centre = defs.sid / 2", "no-such-definition"),
    (OBSERVE, CENTRE, "    centre = defs.side / 2 + 0 * defs.materials.copper.relative_permittivity",
     "    centre = defs.side / 2 + 0 * defs.materials.copper.relative_permittivity", "no-such-name"),
    (OBSERVE, CENTRE, "    centre = defs.side / 2 + 0 * len(defs.conditions.domain.kind)",
     "    centre = defs.side / 2 + 0 * len(defs.conditions.domain.kind)", "no-such-name"),
], ids=["a length no definition is, in a geometry", "no definition, in observe.py",
        "a material no case records", "a condition the physics lacks"])
def test_a_chain_that_names_nothing_is_a_finding_at_its_line(laplace, file, old, new, marked, code):
    """Fails if a chain a script reads that names nothing — a definition the project lacks, in a
    geometry script or in `observe.py`; a material no case of the study records, or a condition its
    physics does not hold — is not one error at its line, before any job runs: `no-such-definition`
    for a definition, `no-such-name` for another name (translation.md § 9: "A chain that names nothing
    is an error of `project check` at its line, in every script")."""
    line = changed(laplace, file, old, new, marked)
    found = [(i.code, i.severity, i.line) for i in checked().issues if i.file == file]
    assert found == [(code, "error", line)]


@pytest.mark.parametrize("new, marked", [
    ("    side = defs.frame.side + 0 * defs.frame.wave.real\n", "    side = defs.frame.side + 0 * defs.frame.wave.real"),
    ("    frame = defs.frame\n    side = frame.side\n", "    frame = defs.frame"),
], ids=["by its name", "within the frame read whole"])
def test_a_complex_length_read_in_a_geometry_is_a_finding_at_its_line(laplace, new, marked):
    """Fails if a complex length a geometry script reads under `defs.frame` — by its name, or within the
    frame read whole — is not one error at its line, `read-not-here`: a geometry script reads real
    numbers alone, by the layout's `real`, one rule for what `frame` holds (translation.md § 9: "A
    geometry script reads real numbers alone: a complex definition, read as `defs.<name>`, as
    `defs.frame.<name>` or within `defs.frame` read whole, is `read-not-here`")."""
    defined(laplace, wave='type = "complex"\nvalue = [1.0, 0.5]\nunit = "m"')
    line = changed(laplace, GEOMETRY, READ, new, marked)
    found = [(i.code, i.line) for i in checked().issues if i.file == GEOMETRY]
    assert found == [("read-not-here", line)]


def test_a_module_of_your_own_is_read_as_your_file_is_and_its_findings_stand_at_its_zip(laplace):
    """Fails if a relative import in a module of a package of yours, naming a module of that package, is
    a finding; or if what that module reads is not held to the rules of the script that imports it — a
    length read in metres in a module a geometry script imports — at the zip holding it, naming the
    module's path inside it and its line (translation.md § 9: "A relative import in a module of a
    package of yours ... names a module of that package, read the same way"; "A finding there stands at
    the zip, `modules/<name>.zip`, naming the module's path inside it and its line")."""
    kit.zip_module(laplace, "shapes", {
        "shapes/__init__.py": "",
        "shapes/scale.py": "def factor():\n    return 1\n",
        "shapes/sizes.py": "from . import scale\nimport project.definitions as defs\n\n\n"
                           "def side():\n    return scale.factor() * defs.side\n"})
    kit.rewrite(laplace / GEOMETRY, IMPORT, IMPORT + "from shapes import sizes\n")
    kit.rewrite(laplace / GEOMETRY, READ, "    side = sizes.side()\n")
    found = [(i.code, i.line, kit.apart(i.sentence, "member")) for i in checked().issues
             if i.file in (GEOMETRY, ZIP)]
    assert found == [("read-not-here", 6, ["shapes/sizes.py"])]
    assert {i.file for i in checked().issues if i.code == "read-not-here"} == {ZIP}


def test_a_defs_of_your_own_is_yours(laplace):
    """Fails if a name `defs` that is not femkit's module — a function's own argument in a script that
    imports the module, or a variable of a module of yours that does not import it — is read as
    femkit's: a chain naming no definition, or a use that is no chain (translation.md § 9: "It is
    femkit's module only in a file that imports it so: in a file that does not, or where a function
    takes or sets its own `defs`, the name is yours")."""
    kit.zip_module(laplace, "shapes", {"shapes.py": "class Settings:\n    scale = 2\n\n\ndefs = Settings()\n\n\n"
                                                    "def twice(value):\n    return defs.scale * value\n"})
    kit.rewrite(laplace / GEOMETRY, IMPORT, IMPORT + "import shapes\n")
    kit.rewrite(laplace / GEOMETRY, READ, "    side = shapes.twice(defs.frame.side) / 2\n")
    with open(laplace / GEOMETRY, "a", encoding="utf-8") as f:
        f.write("\n\ndef scaled(defs):\n    return defs.length * 2\n")
    assert [(i.code, i.file) for i in checked().issues if i.file in (GEOMETRY, ZIP)] == []


def test_a_circle_of_computed_definitions_through_a_module_of_your_own_is_a_finding(laplace):
    """Fails if two computed definitions whose functions read each other through a function of a module
    of your own `definitions.py` calls are not a circle, `definition-circle`: the reads of a function
    follow its calls into your modules, so the order of computed definitions does too (translation.md
    § 9: "A function of the file that calls a function of your module reads what that function reads,
    so the order of computed definitions and their circles follow those calls")."""
    kit.zip_module(laplace, "helpers", {"helpers.py": "import project.definitions as defs\n\n\n"
                                                      "def of_b():\n    return defs.b\n"})
    defined(laplace, a='type = "float"\nfunction = "a"\nunit = "1"', b='type = "float"\nfunction = "b"\nunit = "1"')
    with open(laplace / "definitions.py", "a", encoding="utf-8") as f:
        f.write("import helpers\n\n\ndef a():\n    return helpers.of_b()\n\n\ndef b():\n    return defs.a\n")
    circles = [i.key for i in checked().issues if i.code == "definition-circle"]
    assert len(circles) == 1 and circles[0] in ("definitions.a", "definitions.b")


@pytest.mark.parametrize("module, held", [("json", True), ("project", True), ("femkit", True), ("binding", False)],
                         ids=["the standard library's", "the module every script imports", "femkit's package",
                              "a name inside femkit's package"])
def test_a_zip_module_named_as_one_a_run_already_holds_is_a_finding_at_the_zip(laplace, module, held):
    """Fails if a module of a zip of yours named as one a run of a script already holds — a module of
    Python's standard library, `project`, or femkit's package, `femkit` — which the run would import
    in its place, is not one error at the zip, `reserved-name`, naming the module by its path inside
    the zip; or if a module named as one inside femkit's package, which a run holds by no such name, is
    one (models.md § 2: "a module of Python's standard library, `project`, or femkit's package,
    `femkit`. Every module of femkit's a run carries lies inside `femkit`, so no other name is
    held")."""
    kit.zip_module(laplace, "mine", {f"{module}.py": "X = 1\n"})
    found = [(i.code, kit.apart(i.sentence, "member")) for i in checked().issues if i.file == "modules/mine.zip"]
    assert found == ([("reserved-name", [f"{module}.py"])] if held else [])


def test_femkits_names_under_defs_for_a_study_are_the_layouts_tables(laplace):
    """Fails if the names of femkit's tables under `defs` for a study, as the one builder gives them, are
    not the layout's `[defs] tables`, in its order, the names under `engine` the layout's `[defs] names`
    there and the tables of femkit's whose values the engine is given, `[defs] given`: one tree, which the
    check, the values and the list read (translation.md § 9; framework.md § 5)."""
    ctx = kit.ctx()
    opened = kit.opened(laplace)
    c = checking.Checking.of(opened, ctx, definitions.defined(opened, ctx, compute=False))
    (study,) = [p for p in opened.parts.values() if p.address.kind == "study"]
    tree = defs.tables(c, study)
    assert list(tree) == list(opened.layout.defs.tables)
    declared = opened.layout.defs
    own = list(dict.fromkeys(steps[1] for steps in (p.split(".") for p in declared.names) if steps[0] == "engine"))
    assert list(tree["engine"]) == own + [t for t in declared.given if t in tree["engine"]]
    assert set(declared.given) <= set(tree)                             # each a table of femkit's own


# ------------------------------------------------------------------ the names offered while you edit

def _listed(project: str = "laplace_square", **study: str) -> tuple[dict, list]:
    """`project defs` of the project: each name it lists, by its chain under `defs`, and its findings."""
    listed = kit.run("project.defs", project=project, **study)
    return {n.name: n for n in listed.names}, listed.issues


def test_project_defs_gives_each_name_with_its_type_its_unit_and_the_scripts_that_can_read_it(laplace):
    """Fails if `project defs` does not give each name under `defs` with its type, its unit — a frame's
    length in each component's own unit, a value the engine was given once, with each engine's unit —
    the scripts that can read it as the layout declares them, and a sentence; or if, without a study, it
    lists a study's names, or does not say by an `info` finding, `study-unchosen`, that a study adds them,
    its next step `project defs` with the study asked (translation.md § 10)."""
    kit.rewrite(laplace / "components" / "square" / "component.toml", 'unit = "m"', 'unit = "cm"')
    defined(laplace, small='type = "float"\nvalue = 1\nunit = "mV"')
    names, issues = _listed()
    side, frame, bias = names["side"], names["frame.side"], names["bias"]
    assert (side.type, side.unit, side.scripts) == ("float", "m", ["definitions.py", "observe.py", "translate.py"])
    assert (frame.type, frame.units, frame.scripts) == ("float", {"square": "cm"},
                                                        ["geometry.py", "observe.py", "translate.py"])
    assert (bias.type, bias.unit, bias.scripts) == ("float", "V", ["definitions.py", "observe.py", "translate.py"])
    assert names["small"].unit == "V"              # its declared unit, its prefix dropped: coherent (core.md § 11)
    assert set(names) == {"side", "bias", "small", "frame.side"}         # nothing a study adds
    assert all(n.sentence for n in names.values())
    (said,) = [i for i in issues if i.code == "study-unchosen"]
    (step,) = said.next
    assert said.severity == "info"
    assert (step.call.operation, [f.field for f in step.fills]) == ("project.defs", ["study"])

    names, issues = _listed(study="potential_distribution")
    assert not [i for i in issues if i.code == "study-unchosen"]
    right = names["conditions.right.value"]
    assert (right.type, right.unit, right.scripts) == ("float", "V", ["observe.py", "translate.py"])
    assert {"mesh.size", "numerics.element.family", "materials.vacuum.relative_permittivity", "groups.left.dimension",
            "engine.name", "engine.groups.left.regions"} <= set(names)
    given = names["engine.conditions.right.value"]
    assert given.units == {"elmer": "V", "ngsolve": "V"}                # once, each engine's unit
    assert {n.name for n in names.values() if n.name.startswith("engine.")} == \
           {n.name for n in names.values() if n.scripts == ["observe.py"] and n.name.startswith("engine.")}


def _keys(graph, node: str, file: str) -> set[str]:
    """The names a node's file of the project's graph carries as its keys: each key but the tables above
    them, whose chains lead on to another key."""
    (held,) = [f for n in graph.nodes if n.address == node for f in n.files if f.address == f"{node}@{file}"]
    keys = {k.key for k in held.keys}
    return {k for k in keys if not any(other.startswith(k + ".") for other in keys)}


def test_each_scripts_file_carries_as_its_keys_the_names_that_script_can_read(laplace):
    """Fails if a script's file on the project's graph does not carry, as its own keys, the names under
    `defs` that script can read, from the one list — a geometry script its component's frame and an
    angle or a number, never a length in metres, a voltage or the engine; `observe.py` every name, for
    the study in view — or if a part's own file stops holding its node's keys (web.md §§ 7.6, 8.3;
    translation.md § 10)."""
    names, _ = _listed(study="potential_distribution")
    graph = kit.run("project.graph", project="laplace_square", study="potential_distribution").graph
    geometry = _keys(graph, "component:square", "geometry.py")
    assert geometry == {n for n, held in names.items() if "geometry.py" in held.scripts} == {"frame.side"}
    observe = _keys(graph, "observables:midpoint_potential", "observe.py")
    assert observe == {n for n, held in names.items() if "observe.py" in held.scripts} == set(names)
    (square,) = [n for n in graph.nodes if n.address == "component:square"]
    (own,) = [f for f in square.files if f.address == "component:square"]
    assert square.keys and not own.keys                                  # a part file's keys stay its node's
    bare = kit.run("project.graph", project="laplace_square").graph
    assert _keys(bare, "component:square", "geometry.py") == {"frame.side"}  # its own frame, no study in view


def test_the_list_leaves_out_what_the_check_refuses_and_says_it_at_the_check(laplace):
    """Fails if a study whose physics names a kind its formulation lacks, a parameter its kind does not
    list or a group its component does not promise breaks `project graph` or `project defs`, or lists a
    name for any of them, rather than leaving each out for `project check` to say (translation.md § 10:
    the list is built from the declarations, the check says what the files break)."""
    physics = laplace / "physics" / "electrostatics.toml"
    kit.rewrite(physics, 'kind = "insulating"', 'kind = "insulatng"')
    kit.rewrite(physics, 'value = {value = 0, unit = "V"}', 'value = {value = 0, unit = "V"}\nstrength = 1')
    with open(physics, "a", encoding="utf-8") as f:
        f.write('\n[conditions.top]\nkind = "potential"\nvalue = {value = 0, unit = "V"}\n')
    study = {"study": "potential_distribution"}
    assert kit.run("project.graph", project="laplace_square", **study).graph.nodes
    names, _ = _listed(**study)
    assert not {n for n in names if n.split(".")[1:2] in (["sides"], ["top"]) and n.startswith(("conditions",
                                                                                              "engine.conditions"))}
    assert "conditions.left.strength" not in names and "conditions.left.value" in names
    codes = {i.code for i in checked().issues}
    assert {"no-such-kind", "unknown-parameter", "not-promised"} <= codes


def test_a_materials_engine_unit_is_read_where_the_physics_reads_it(laplace):
    """Fails if what an engine is given of a material's property is listed with no unit for that engine
    because the material fills a face first, where the engine's map writes no line of it: each engine's
    unit is the one the match gives it in, at a group where its map writes the value (translation.md
    § 10; `inputs.given_in`)."""
    kit.rewrite(laplace / "components" / "square" / "component.toml", "[assign.domain]",
                '[assign.left]\nmaterial = "vacuum"\n\n[assign.domain]')
    names, _ = _listed(study="potential_distribution")
    assert set(names["engine.materials.vacuum.relative_permittivity"].units) == {"elmer", "ngsolve"}
