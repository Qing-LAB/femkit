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


@pytest.mark.parametrize("module", ["json", "project", "binding"],
                         ids=["the standard library's", "the module every script imports", "a runner's of femkit's"])
def test_a_zip_module_named_as_one_a_run_already_holds_is_a_finding_at_the_zip(laplace, module):
    """Fails if a module of a zip of yours named as one a run of a script already holds — a module of
    Python's standard library, `project`, or a module of femkit's a runner carries — which the run
    would import in its place, is not one error at the zip, `reserved-name`, naming the module by its
    path inside the zip (models.md § 2)."""
    kit.zip_module(laplace, "mine", {f"{module}.py": "X = 1\n"})
    found = [(i.code, kit.apart(i.sentence, "member")) for i in checked().issues if i.file == "modules/mine.zip"]
    assert found == [("reserved-name", [f"{module}.py"])]


def test_femkits_names_under_defs_for_a_study_are_the_layouts_tables(laplace):
    """Fails if the names of femkit's tables under `defs` for a study, as the one builder gives them, are
    not the layout's `[defs] tables`, in its order: one tree, which the check, the values and the list
    read (translation.md § 9; framework.md § 5)."""
    ctx = kit.ctx()
    opened = kit.opened(laplace)
    c = checking.Checking.of(opened, ctx, definitions.defined(opened, ctx, compute=False))
    (study,) = [p for p in opened.parts.values() if p.address.kind == "study"]
    assert list(defs.tables(c, study)) == list(opened.layout.defs.tables)
