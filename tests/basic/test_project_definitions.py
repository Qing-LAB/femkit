"""A project's definitions (models.md § 3; ADR 0021, amended by ADR 0022): `project.toml`'s
`[definitions]`, each a typed number with its unit, written as its value or computed by a function
of `definitions.py`; that file read without running it; every constant in SI, exactly; and where the
functions run — `project check`, in memory — each failure a finding at its definition's key with its
file and line. femkit's program in `model_prep` runs here on the control environment's Python, which
holds what it imports but xarray, through which the one store writes — so what it computes and
writes is the engine tier's (tests/engine/test_person.py). On copies of the Laplace template;
`model_prep` a prefix left as an install leaves it, entered by a stand-in manager that runs the
program on this Python (testing.md § 3)."""

from __future__ import annotations

import time
from fractions import Fraction
from pathlib import Path

import pytest

from tests import kit
from tests.kit import laplace  # noqa: F401 -- a fixture
from femkit.core import clock, dirs, persist, reading
from femkit.core.units import Quantity
from femkit.programs.runners import definitions as program
from femkit.programs import store
from femkit.programs.store import SCHEMA
from femkit.models import definitions
from femkit.projects import checking

METRE = (("length", 1),)


def define(project: Path, table: str = "", functions: str = "") -> None:
    """Definitions of the test's own added to a project — its project file's tables, and functions
    at the end of its `definitions.py` — as the person writes them."""
    with open(project / "project.toml", "a", encoding="utf-8") as f:
        f.write("\n" + table)
    with open(project / "definitions.py", "a", encoding="utf-8") as f:
        f.write("\n" + functions)


def check(project: str = "laplace_square"):
    """`project check`'s findings: each as (code, file, key or line)."""
    return [(i.code, i.file, i.key or i.line) for i in kit.run("project.check", project=project).issues]


def frame(folder: Path, compute: bool = False) -> checking.Checking:
    """The check frame of the project at ``folder``, its definitions resolved as `project check`
    resolves them (``compute``) or as every other reader does."""
    opened = kit.opened(folder)
    return checking.Checking.of(opened, kit.ctx(), definitions.defined(opened, kit.ctx(), compute=compute))


# ------------------------------------------------------------------ the table

@pytest.mark.parametrize("table, code, key", [
    ('[definitions.x]\ntype = "float"\nvalue = 1\nfunction = "x"\nunit = "m"\n', "value-or-function",
     "definitions.x"),
    ('[definitions.x]\ntype = "float"\nunit = "m"\n', "value-or-function", "definitions.x"),
    ('[definitions.x]\ntype = "int"\nvalue = 4.5\nunit = "1"\n', "wrong-type", "definitions.x.value"),
    ('[definitions.x]\ntype = "float"\nvalue = [1, 2]\nunit = "m"\n', "wrong-type", "definitions.x.value"),
    ('[definitions.x]\ntype = "float"\nvalue = inf\nunit = "m"\n', "wrong-type", "definitions.x.value"),
    ('[definitions.x]\ntype = "complex"\nvalue = [1]\nunit = "V"\n', "wrong-type", "definitions.x.value"),
    ('[definitions.x]\ntype = "float"\nvalue = "10 nm"\nunit = "m"\n', "wrong-type", "definitions.x.value"),
    ('[definitions.x]\ntype = "float"\nvalue = true\nunit = "m"\n', "wrong-type", "definitions.x.value"),
    ('[definitions.x]\ntype = "complex"\nvalue = "1 + 2i"\nunit = "V"\n', "wrong-type", "definitions.x.value"),
    ('[definitions.x]\ntype = "int"\nvalue = 4\nunit = "m"\n', "bad-unit", "definitions.x.unit"),
    ('[definitions.x]\ntype = "float"\nvalue = 1\nunit = "furlong"\n', "bad-unit", "definitions.x.unit"),
    ('[definitions.x]\ntype = "float"\nvalue = 1\nunit = "2 m"\n', "bad-unit", "definitions.x.unit"),
    ('[definitions.x]\ntype = "float"\nvalue = 1\nunit = "m + m"\n', "bad-unit", "definitions.x.unit"),
    ('[definitions.x]\ntype = "float"\nfunction = "nowhere"\nunit = "m"\n', "no-such-function",
     "definitions.x.function"),
], ids=["both", "neither", "an int not whole", "a float as a list", "a float not finite", "a complex not a pair",
        "a float as a quantity's text", "a float as a truth value", "a complex as text", "an int with a unit", "a unit not in the table", "a unit with a number", "a unit that is a sum",
        "a function the file lacks"])
def test_each_rule_of_a_definition_is_a_finding_at_its_key(laplace, table, code, key):
    """Fails if a definition breaking a rule checked before anything runs — both or neither of
    `value` and `function`, a value not of its type — a quantity's text, a truth value, a complex
    written as text among them — a unit outside the table or not a product of its units, an `int`'s
    unit other than `1`, a function the file lacks — is not a finding at its key in the project
    file, the project file loading all the same (models.md § 3: "Checked before anything runs.
    Each of these is a finding at the definition or at the line")."""
    define(laplace, table)
    assert (code, "project.toml", key) in check()


@pytest.mark.parametrize("kind, value", [("float", "10"), ("float", "0.5"), ("int", "4"), ("int", "4.0")])
def test_a_whole_number_is_a_float_and_a_whole_number_written_with_a_point_an_int(laplace, kind, value):
    """Fails if a whole number written for a `float`, or a whole number for an `int` — written `4`
    or `4.0`, each the number 4 — is a finding (models.md § 3: "An `int` holds a whole number. A
    `float` may be written `10`, and is a double")."""
    define(laplace, f'[definitions.x]\ntype = "{kind}"\nvalue = {value}\nunit = "1"\n')
    assert not [c for c in check() if c[2] and str(c[2]).startswith("definitions.x")]


def test_each_constant_reaches_the_parts_in_si_exactly_and_an_int_and_a_complex_as_typed(laplace):
    """Fails if a constant is not its written value in SI, exactly — a length in metres, an angle
    in degrees, read from its decimal text, never a binary float — if an `int` written `4` is not
    the count 4, or a complex one is a value a real field may name (models.md § 3: "every
    definition as a plain number of its type, in SI, an angle in degrees"; core.md § 11)."""
    define(laplace, '[definitions.gap]\ntype = "float"\nvalue = 10.1\nunit = "nm"\n\n'
                    '[definitions.tilt]\ntype = "float"\nvalue = 0.5\nunit = "deg"\n\n'
                    '[definitions.layers]\ntype = "int"\nvalue = 4\nunit = "1"\n\n'
                    '[definitions.amplitude]\ntype = "complex"\nvalue = [1, 0.5]\nunit = "V/m"\n')
    c = frame(laplace)
    assert c.definitions["gap"] == Quantity(Fraction(101, 10 ** 10), METRE)
    assert c.definitions["tilt"] == Quantity(Fraction(1, 2), (("angle", 1),))
    assert c.definitions["layers"] == Quantity(Fraction(4))
    assert c.definitions["side"] == Quantity(Fraction(1), METRE)
    assert "amplitude" in c.complex and "amplitude" not in c.definitions
    kit.rewrite(laplace / "mesh" / "uniform.toml", 'size = {value = 0.1, unit = "m"}', 'size = "amplitude"')
    assert ("bad-quantity", "mesh/uniform.toml", "size") in check()


# ------------------------------------------------------------------ definitions.py, read without running it

def test_definitions_py_is_read_without_running_it_each_fault_at_its_line(laplace, tmp_path):
    """Fails if `definitions.py` is run to be checked — a statement at its top level would leave its
    mark — or if a statement at its top level that is no import or function, an import of what
    `model_prep` does not provide, a definition's function that takes arguments, or a `defs.<name>`
    naming no definition is not a finding at the file and its line (models.md § 3: "anything at
    the file's top level but imports and functions", "an import of anything but
    `project.definitions`, `math`, `cmath` and the modules `model_prep`'s definition declares it
    provides", "and the modules of femkit's translation.md § 9 lets it import", "a `defs.<name>`
    naming no definition", "The file is read without running it"; core.md § 10, a finding's line)."""
    mark = tmp_path / "ran"
    define(laplace, '[definitions.half]\ntype = "float"\nfunction = "half"\nunit = "m"\n\n'
                    '[definitions.third]\ntype = "float"\nfunction = "third"\nunit = "m"\n',
           f"open({str(mark)!r}, 'w')\nimport os\nfrom scipy import constants as c\nimport math\n"
           "from femkit.programs import store\n\n\n"
           "def half():\n    return defs.side / 2 + defs.sied\n\n\ndef third(n):\n    return defs.side / n\n")
    lines = (laplace / "definitions.py").read_text().splitlines()
    at = {text: lines.index(text) + 1 for text in (f"open({str(mark)!r}, 'w')", "import os",
                                                   "    return defs.side / 2 + defs.sied", "def third(n):")}
    found = check()
    assert ("top-level", "definitions.py", at[f"open({str(mark)!r}, 'w')"]) in found
    assert ("bad-import", "definitions.py", at["import os"]) in found
    assert ("no-such-definition", "definitions.py", at["    return defs.side / 2 + defs.sied"]) in found
    assert ("takes-arguments", "definitions.py", at["def third(n):"]) in found
    assert [c for c, _, _ in found].count("bad-import") == 1          # scipy, math and femkit's store are allowed
    assert not mark.exists()


def test_computed_definitions_are_ordered_by_their_reads_through_each_function_called_and_a_circle_is_a_finding(
        laplace):
    """Fails if a computed definition is not computed after every one its function reads — through
    a function of the file it calls — or definitions computed from each other in a circle are not
    one finding naming the circle, at the key where it was met (models.md § 3: "The computed ones
    come in the order their reads of `defs.<name>` give"; "a circle of definitions")."""
    define(laplace, '[definitions.outer]\ntype = "float"\nfunction = "outer"\nunit = "m"\n\n'
                    '[definitions.inner]\ntype = "float"\nfunction = "inner"\nunit = "m"\n\n'
                    '[definitions.a]\ntype = "float"\nfunction = "a"\nunit = "m"\n\n'
                    '[definitions.b]\ntype = "float"\nfunction = "b"\nunit = "m"\n',
           "def helper():\n    return defs.inner * 2\n\n\ndef outer():\n    return helper()\n\n\n"
           "def inner():\n    return defs.side / 4\n\n\ndef a():\n    return defs.b\n\n\ndef b():\n    return defs.a\n")
    d = definitions.declared(kit.opened(laplace), kit.ctx())
    assert d.order == ("inner", "outer")
    circles = [i for i in check() if i[0] == "definition-circle"]
    assert circles == [("definition-circle", "project.toml", "definitions.a")]


def test_a_project_without_definitions_py_has_no_finding_for_it(laplace):
    """Fails if a project with no computed definition and no `definitions.py` has a finding for the
    missing file: the file is optional (projects.md § 2)."""
    (laplace / "definitions.py").unlink()
    assert not [i for i in check() if "definitions" in (i[1] or "") or i[0] == "missing-file"]


# ------------------------------------------------------------------ where they run: project check

COMPUTED = ('[definitions.half]\ntype = "float"\nfunction = "half"\nunit = "m"\n',
            "def half():\n    return defs.side / 2\n")


def test_a_computed_definition_checked_where_model_prep_is_not_installed_names_its_install(laplace, definitions):
    """Fails if `project check` of a project with a computed definition, where the environment its
    program runs in is not installed, does not say so in a finding naming its install, as the
    environment's table gives an absent one's next steps — or tries to run it; or if that environment
    is any but the one the run layer's table gives prep's definitions program, `model_prep`, or
    `postprocess` once its row names it (models.md § 3; envs.md § 2.2: "One check,
    `envs.state.usable`, refuses any other state with that state's own next steps"; definitions.md
    § 1: "An operation's program runs where that table says its tool runs"; jobs.md § 1.3)."""
    define(laplace, *COMPUTED)
    for environment in ("model_prep", "postprocess"):
        kit.toml_changed(definitions / "jobs" / "tools.toml",
                         lambda d: d["programs"].update(definitions=environment))
        (found,) = [i for i in kit.run("project.check", project="laplace_square").issues if i.code == "not-allowed"]
        assert found.subject == environment and found.severity == "error"
        assert {a.call.operation for a in found.next} == {"env.install"}
        assert all(a.call.request["names"] == [environment] for a in found.next)


def test_a_value_naming_a_computed_definition_not_at_hand_rests_on_its_finding(laplace):
    """Fails if a value naming a computed definition whose value is not at hand — `model_prep` not
    installed — is a finding of its own at its key, rather than resting on the one that says why
    (projects.md § 6: "A value using a definition that does not resolve gets no finding here,
    because that definition's own finding says why"; models.md § 3; core.md § 11: a quantity may be
    a definition's name)."""
    define(laplace, *COMPUTED)
    kit.rewrite(laplace / "mesh" / "uniform.toml", 'size = {value = 0.1, unit = "m"}', 'size = "half"')
    found = check()
    assert "not-allowed" in [code for code, _, _ in found]
    assert not [f for f in found if f[1] == "mesh/uniform.toml"]


@pytest.fixture
def model_prep(laplace, running_manager):
    """`model_prep` left as an install leaves it, entered by the stand-in manager, which runs what it
    is asked to on this Python — which holds numpy and netCDF4, what femkit's program imports there,
    but not scipy: the Laplace copy's `definitions.py` imports no scipy here."""
    kit.installed("model_prep", outcomes=[])   # ready: no check to run, its validate recorded
    kit.rewrite(laplace / "definitions.py", "from scipy import constants\n", "")
    return running_manager


@pytest.mark.parametrize("kind, body", [
    ("int", "    return 4.5"), ("float", "    return float('nan')"), ("float", "    return defs.side / 0"),
    ("float", "    return np.array([1.0])"),
], ids=["a float for an int", "not finite", "an exception", "an array"])
def test_a_result_not_a_finite_number_of_its_type_is_a_finding_at_its_definition_and_line(laplace, model_prep, kind,
                                                                                           body):
    """Fails if a function's result that is no finite number of its definition's type — a number
    not whole for an `int`, one not finite, an array — or an exception it raises, run where `project
    check` runs it, is not one finding at its definition's key in the project file; or if a
    definition reading the one that failed is called and reported too (models.md § 3: "When
    it runs, each of these is a finding at the file and the line: a result that is not a finite
    number of its declared type, an exception"; "each of these is a finding at the definition's
    key … with its file and line said")."""
    define(laplace, f'[definitions.bad]\ntype = "{kind}"\nfunction = "bad"\nunit = "1"\n\n'
                    '[definitions.after]\ntype = "float"\nfunction = "after"\nunit = "1"\n',
           "def bad():\n" + body + "\n\n\ndef after():\n    return defs.bad * 2\n")
    failed = [i for i in kit.run("project.check", project="laplace_square").issues if i.code == "function-failed"]
    assert [(i.key, i.file) for i in failed] == [("definitions.bad", "project.toml")]


def test_a_call_past_the_time_limit_is_a_finding_at_its_definition(definitions, laplace, model_prep):
    """Fails if a function that does not return within the time limit the declaration of femkit's
    program in `model_prep` states is not stopped there, and said as a finding at its definition's
    key (models.md § 3: "a call past the time limit"; femkit's program does its work "within the
    time limit its entry in `programs.toml` declares")."""
    kit.rewrite(definitions / "programs.toml", "timeout = 60\n", "timeout = 1\n")
    define(laplace, COMPUTED[0], "def half():\n    while True:\n        pass\n")
    started = time.monotonic()
    (failure,) = [i for i in kit.run("project.check", project="laplace_square").issues if i.code == "function-failed"]
    assert failure.key == "definitions.half"
    assert time.monotonic() - started < 30           # stopped at the declared second, far below any other limit


def test_a_definition_resting_on_a_fault_of_the_file_is_not_run(laplace, model_prep):
    """Fails if femkit runs `definitions.py` while a fault of the file — an import it may not make —
    stands: the file is checked before anything runs (models.md § 3)."""
    define(laplace, *COMPUTED)
    with open(laplace / "definitions.py", "a") as f:
        f.write("\nimport os\n")
    check()
    assert not model_prep.exists() or "run --no-capture-output" not in model_prep.read_text()


def test_a_read_resting_on_kept_values_starts_no_process_and_gives_a_tag(laplace, model_prep):
    """Fails if `project graph` of a project with a computed definition whose values femkit's cache keeps
    asks first whether `model_prep` may be used — through the manager, a process — rather than taking the
    kept values, so the page never has a tag to check that read by (api.md § 2.4: only a read run before
    femkit's cache holds the values starts a process; models.md § 3; the person, 2026-12-04: "kept values
    recompute only when definitions change"). The values are kept where a run of femkit's program keeps
    them, by what they rest on, written through netCDF4: the one store's writer, xarray, is not on this
    Python."""
    import netCDF4
    define(laplace, *COMPUTED)
    ctx, opened = kit.ctx(), kit.opened(laplace)
    d = definitions.declared(opened, ctx)
    document = definitions.Computing(ctx, opened, d).document([d.constants()])
    kept = dirs.folder("definitions") / f"{persist.canonical_sha256(document)}.nc"
    kept.parent.mkdir(parents=True, exist_ok=True)
    values = {**d.constants(), "half": d.constants()["side"] / 2}
    with netCDF4.Dataset(str(kept), "w") as ds:
        ds.createDimension(program.DIMENSION, 1)
        for name, spec in document["definitions"].items():
            v = ds.createVariable(name, "f8", (program.DIMENSION,))
            v[:] = [values[name]]
            v.setncatts({**spec["attributes"], store.DECLARED_TYPE: spec["type"]})
        ds.setncatts({SCHEMA: program.SHAPE, **document["attributes"], **definitions.provenance(ctx),
                      program.CREATED: clock.stamp()})
    with reading.recorded() as rests:
        kit.run("project.graph", project="laplace_square")
    assert rests.tag("project.graph", {"project": "laplace_square"}) is not None


def test_an_axis_sweeps_a_definition_written_as_its_value_never_a_computed_one(laplace):
    """Fails if an axis of a computed definition is not a finding at its key — what is computed
    from a swept constant is computed again by its function — or an axis of a constant is
    (models.md § 3: "An axis sweeps a constant, never a computed definition")."""
    define(laplace, *COMPUTED)
    study = laplace / "studies" / "potential_distribution.toml"
    kit.rewrite(study, '[axes."mesh:uniform:size"]', '[axes."project:definitions.half"]')
    assert ("bad-axis", "studies/potential_distribution.toml", 'axes."project:definitions.half"') in check()
    kit.rewrite(study, '[axes."project:definitions.half"]', '[axes."project:definitions.side"]')
    assert not [i for i in check() if i[1] == "studies/potential_distribution.toml" and i[0].startswith("bad-axis")]
    define(laplace, '[definitions.size]\ntype = "float"\nvalue = 1\nunit = "m"\n')   # a last key two addresses end in
    kit.rewrite(study, '[axes."project:definitions.side"]', "[axes.size]")
    (said,) = [i for i in kit.run("project.check", project="laplace_square").issues if i.code == "bad-axis"]
    assert said.right is None          # neither is the one it means, nor the next nearest, `side` (models.md § 5.1)


def test_kept_values_are_compared_by_their_values_and_what_they_rest_on_a_complex_one_too():
    """Fails if the one digest of kept values — what decides whether prep writes them again — cannot
    be taken of a `complex` value, or does not change with a value, an axis's computed values or what
    they rest on — its axes' functions among it — so a changed `definitions.py` or value would be read
    as in sync (models.md § 3: "its axes' functions among it"; "Whether the kept values are written
    again is decided by their one digest, `kept_digest`, of their values and what they rest on";
    workflow.md § 7; the person, 2026-12-04: "kept values recompute only when definitions
    change")."""
    rests = definitions.RestsOn(study="s", axes="{}", script_sha256="a" * 64, definitions_sha256="b" * 64)
    values = [{"gap": 1e-8, "layers": 2, "amplitude": 1 + 0.5j}]
    digest = definitions.kept_digest(values, rests)
    assert definitions.kept_digest([dict(values[0])], rests.model_copy()) == digest
    assert definitions.kept_digest([values[0] | {"amplitude": 1 + 0.25j}], rests) != digest
    assert definitions.kept_digest(values, rests.model_copy(update={"script_sha256": "d" * 64})) != digest
    assert definitions.kept_digest(values, rests.model_copy(update={"axes": '{"mesh:uniform:size": "sizes"}'})) \
        != digest                                       # the study's axes' functions, among what they rest on
    assert definitions.kept_digest(values, rests, {"mesh:uniform:size": [0.1, 0.05]}) != digest
