"""`study prep`'s definitions step and its readers, against the person's installed `model_prep`
(models.md § 3; workflow.md §§ 3, 7, 10; testing.md § 1): the definitions' program writes a
study's kept values through the one store's writer, by xarray, which only `model_prep` holds — so
these run in the engine tier, on the person's word, in the person's own named environments. Each
test keeps its own six directories, and a record of this machine of its own listing the environments
the study's stages run in — `gmsh`, the engine's, `postprocess` — each with a fingerprint of the
test's, as a probe writes it; no stage runs. A run of the program is told by femkit's cache, where each run's values
are kept by the SHA-256 of what they rest on (models.md § 3): a file there not written again is a
run not made again."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime
from fractions import Fraction
from pathlib import Path

import pytest

from tests import kit
from femkit.config import settings
from femkit.core import clock, dirs, persist
from femkit.core.errors import PlanStale
from femkit.jobs import record

FINGERPRINT = "f" * 64
#: The engine these tests prepare the study for: prep and `study flow` take one (models.md § 11.1).
ENGINE = "elmer"
#: The environments the study's stages run in for it, as the machine record lists them.
STAGED = ("gmsh", ENGINE, "postprocess")
HALF = ('\n[definitions.half]\ntype = "float"\nfunction = "half"\nunit = "m"\n',
        "\n\ndef half():\n    return defs.side / 2\n")
SIDE_AXIS = '[axes."project:definitions.side"]\nvalues = [1, 2, 3]\nunit = "m"\n'


@pytest.fixture
def laplace(tmp_path) -> Path:
    """A copy of the Laplace template given a computed definition its script reads, `half`, its study
    swept over the side it is computed from; this machine's configuration and a record of it of
    the test's own."""
    kit.apply("config.init", no_preamble=True, command="conda activate", cuda_architectures=["80"])
    config = settings.load(kit.ctx(), fresh=True).config
    r = kit.a_record(identity=dirs.host(), scheduler={"kind": "local"}, partitions={}, queues=[],
                     manager={"kind": "conda", "path": "/x/bin/conda", "version": "26.7", "root": "/x",
                              "platform": "linux-64", "run_enters": True},
                     environments={e: kit.listed_as("ready", install_fingerprint=FINGERPRINT) for e in STAGED},
                     settings=record.settings_now(config).model_dump(exclude_none=True))
    record.write(record.path("local"), r)
    folder = kit.copy_template(tmp_path / "projects", "laplace_square")
    with open(folder / "project.toml", "a") as f:
        f.write(HALF[0])
    with open(folder / "definitions.py", "a") as f:
        f.write(HALF[1])
    kit.rewrite(folder / "components" / "square" / "geometry.py", "    side = defs.frame.side\n",
                "    side = defs.frame.side + 0 * defs.frame.half\n")
    study = folder / "studies" / "potential_distribution.toml"
    text = study.read_text()
    start = text.index('[axes."mesh:uniform:size"]')
    study.write_text(text[:start] + SIDE_AXIS + text[text.index("\n\n", start):])
    return folder


def runs_kept() -> dict[str, int]:
    """Each run of the definitions' program femkit's cache keeps, by its file, with when it was
    written: one written again is a run made again."""
    cache = dirs.folder("definitions")
    return {p.name: p.stat().st_mtime_ns for p in cache.glob("*.nc")} if cache.is_dir() else {}


def test_prep_computes_its_definitions_at_every_point_once_and_keeps_them_whole(laplace):
    """Fails if prep's definitions step does not compute each computed definition at every distinct
    set of the constants its sweep gives — every point of its cases and every set of their loops,
    six for three sides and two biases — in one run per plan — its preview and its apply, and a
    later one, reading femkit's cache — or does not write `computed/<study>/definitions.nc` whole
    with every value, each read back by the one store's reader, its plan one step, and when they were computed,
    `date_created`, a moment as femkit writes one; if a case does not hold the value it got, its
    script's input among them; or if a second prep writes the values again though nothing they rest
    on changed — the moment they were computed none of it (models.md § 3: "That step keeps their
    values for its study"; "Prep computes every point of the study's cases and every set of their
    loops"; "when they were computed, `date_created` … None of it is ever compared";
    "A plan runs them once, cached in femkit's cache by what they rest on"; "Each case records the
    values it got. That record is the one source of a case's values, a geometry script's included";
    § 5.3: a case holds of its component "the values its script reads, as femkit's static reader finds
    them";
    workflow.md § 7)."""
    from femkit.models import definitions
    with open(laplace / "studies" / "potential_distribution.toml", "a") as f:   # the bias, each case's loop
        f.write('\n[axes."project:definitions.bias"]\nvalues = [1, 2]\nunit = "V"\n')
    op, plan, c = kit.planned("study.prep", project="laplace_square", study="potential_distribution", engine=ENGINE)
    assert len([s for s in plan.steps if s.id.startswith("definitions:")]) == 1
    ran = runs_kept()
    assert ran
    op.apply(plan, c)
    assert runs_kept() == ran
    held = persist.read_record(laplace / "computed" / "potential_distribution" / "definitions.nc", definitions.KeptValues)
    assert held.reads, held.problem
    values = held.value.entries()
    assert [v["half"] for v in values] == [0.5, 0.5, 1.0, 1.0, 1.5, 1.5]
    assert [(v["side"], v["bias"]) for v in values] == [(s, b) for s in (1.0, 2.0, 3.0) for b in (1.0, 2.0)]
    created = held.value.attributes.created
    assert clock.stamp(datetime.fromisoformat(created)) == created
    inputs = [json.loads(f.read_text())["component"]["inputs"]["half"]
              for f in (laplace / "cases" / "potential_distribution").glob("*/case.json")]
    assert sorted(Fraction(h["value"]) for h in inputs) == [Fraction(1, 2), 1, Fraction(3, 2)]
    again = kit.planned("study.prep", project="laplace_square", study="potential_distribution", engine=ENGINE)[1]
    assert not [s for s in again.steps if s.id.startswith("definitions:")] and runs_kept() == ran


def test_a_changed_definitions_py_makes_the_apply_stale_and_the_apply_computes_nothing(laplace):
    """Fails if `definitions.py` changed between `study prep`'s plan and its apply does not refuse the
    apply as stale, `PlanStale`, before anything is written, or the apply runs the definitions again
    to find out (api.md § 3: "`observe` never runs either of them"; workflow.md § 7). Its basis holds
    the file by its SHA-256, read without running it; femkit's cache keeps each run of the definitions'
    program, so a run made again is seen there."""
    op, plan, c = kit.planned("study.prep", project="laplace_square", study="potential_distribution", engine=ENGINE)
    ran = runs_kept()
    kit.rewrite(laplace / "definitions.py", "return defs.side / 2", "return defs.side / 4")
    with kit.refused(PlanStale, "basis-changed"):
        op.apply(plan, c)
    assert runs_kept() == ran
    assert not (laplace / "computed").exists() and not (laplace / "cases").exists()


def test_kept_values_rest_on_each_zip_module_definitions_py_imports(laplace):
    """Fails if the study's kept values, computed by a function of `definitions.py` that calls a module
    of the project's own zip module, still read as in sync once that module changes — so prep would
    use the old values without saying so — or prep does not compute them again, the new value reaching
    the cases (models.md § 3: what the kept values rest on, "the SHA-256 of `definitions.py`, the script
    that computed them, said once, and of each zip module of the project's it imports"; "a stale file
    is never used silently"; § 2: a zip module of `modules/`)."""
    from femkit.models import definitions
    kit.zip_module(laplace, "helpers", {"helpers.py": "def halved(x):\n    return x / 2\n"})
    kit.rewrite(laplace / "definitions.py", "import numpy as np\n", "import numpy as np\nimport helpers\n")
    kit.rewrite(laplace / "definitions.py", "return defs.side / 2", "return helpers.halved(defs.side)")
    kept = laplace / "computed" / "potential_distribution" / "definitions.nc"

    def halves() -> list[float]:
        held = persist.read_record(kept, definitions.KeptValues)
        assert held.reads, held.problem
        return [v["half"] for v in held.value.entries()]

    kit.apply("study.prep", project="laplace_square", study="potential_distribution", engine=ENGINE)
    assert halves() == [0.5, 1.0, 1.5]
    kit.zip_module(laplace, "helpers", {"helpers.py": "def halved(x):\n    return x / 4\n"})
    plan = kit.planned("study.prep", project="laplace_square", study="potential_distribution", engine=ENGINE)[1]
    assert [s for s in plan.steps if s.id.startswith("definitions:")]
    kit.apply("study.prep", project="laplace_square", study="potential_distribution", engine=ENGINE)
    assert halves() == [0.25, 0.5, 0.75]
    inputs = [json.loads(f.read_text())["component"]["inputs"]["half"]
              for f in (laplace / "cases" / "potential_distribution").glob("*/case.json")]
    assert {Fraction(1, 4), Fraction(1, 2), Fraction(3, 4)} <= {Fraction(h["value"]) for h in inputs}


def test_readers_take_computed_values_kept_in_sync_and_otherwise_the_cases_wait(laplace):
    """Fails if `study flow`, `case list` or `study list` runs a function, takes a computed value
    whose kept SHA-256s are not those of now, or makes a case resting on one not kept without a
    finding saying its stages wait for `study prep` — never a value used silently; or if a second
    `study prep`, the definitions unchanged, computes them again (models.md § 3: "Every other reader
    takes a computed value from the kept values, where those are in sync"; workflow.md § 3; the
    person, 2026-12-04: "kept values recompute only when definitions change")."""
    def flow():
        return kit.run("study.flow", project="laplace_square", study="potential_distribution", engine=ENGINE)

    before = flow()
    assert [i.code for i in before.issues if i.code == "not-kept"] == ["not-kept"] and not before.graph.nodes
    assert "not-kept" in {i.code for i in kit.run("study.list", project="laplace_square").issues}
    assert runs_kept() == {}
    kit.apply("study.prep", project="laplace_square", study="potential_distribution", engine=ENGINE)
    ran = runs_kept()
    after = flow()
    assert not [i for i in after.issues if i.code == "not-kept"]
    assert len([b for b in after.graph.boxes if b.kind == "case"]) == 3
    listed = {s.name: s for s in kit.run("case.list", project="laplace_square").studies}["potential_distribution"]
    assert len(listed.written) == 3
    again = kit.planned("study.prep", project="laplace_square", study="potential_distribution", engine=ENGINE)[1]
    assert not [s for s in again.steps if s.id.startswith("definitions:")] and runs_kept() == ran
    kit.rewrite(laplace / "definitions.py", "return defs.side / 2", "return defs.side * 0.5")
    assert [i.code for i in flow().issues if i.code == "not-kept"] == ["not-kept"]
    assert runs_kept() == ran


def test_a_saves_plan_names_the_computed_definitions_the_change_computes_again_and_runs_none(laplace):
    """Fails if a change to what a study's kept computed values rest on — the `[definitions]` table
    — does not name, before it writes, the computed definitions the next `study prep` computes again
    and the cases that wait for it, or runs a function of `definitions.py` to find out (workflow.md
    § 10, "Quick": "It runs no tool: no script, no mesher, no solver, and no function of
    `definitions.py`. It takes the computed values as they are kept, and names those the change will
    compute again"; models.md § 3)."""
    kit.apply("study.prep", project="laplace_square", study="potential_distribution", engine=ENGINE)
    ran = runs_kept()
    held = (laplace / "project.toml").read_text()
    at = held.index("value = 1", held.index("[definitions.bias]"))
    typed = held[:at] + "value = 2" + held[at + len("value = 1"):]
    sha = hashlib.sha256((laplace / "project.toml").read_bytes()).hexdigest()
    plan = kit.planned("project.save", project="laplace_square", address="project", text=typed, sha256=sha)[1]
    (again,) = [i for i in plan.issues if i.code == "computed-again"]
    assert (again.severity, again.file, again.key) == ("info", "project.toml", "definitions.half")
    assert [(i.code, i.file) for i in plan.issues if i.code in ("cases-wait", "cases-no-longer-made")] == [
        ("cases-wait", "studies/potential_distribution.toml")]
    assert runs_kept() == ran


#: A mesh size axis whose values a function of `definitions.py` returns, in SI (models.md §§ 3, 5.1).
SIZES = ('[axes."mesh:uniform:size"]\nfunction = "sizes"\n',
         "\n\ndef sizes():\n    return [defs.side / 10, defs.side / 20]\n")


def test_an_axis_takes_its_values_from_its_function(laplace):
    """Fails if an axis naming a `function` of `definitions.py` in place of its values does not load,
    or does not make a case at each value the function returns, from the constants as written, each
    in SI as the function returned it — the side's tenth and twentieth, 1/10 m and 1/20 m exactly —
    or if those values are not kept with the computed definitions, the axis by its address along a
    dimension of its own (models.md § 5.1: "In place of `values`, an axis may state `function`: the
    name of the function in the project's `definitions.py` that returns them, as a list of plain
    numbers in SI, computed at prep"; § 3: "An axis's values from its `function` are kept with
    them, each axis by its address, a variable along a dimension of its own, in SI")."""
    from femkit.models import definitions
    study = laplace / "studies" / "potential_distribution.toml"
    text = study.read_text()
    start = text.index(SIDE_AXIS)
    study.write_text(text[:start] + SIZES[0] + text[start + len(SIDE_AXIS):])
    with open(laplace / "definitions.py", "a") as f:
        f.write(SIZES[1])
    assert not [i for i in kit.run("project.check", project="laplace_square").issues if i.severity == "error"]
    outcome = kit.apply("study.prep", project="laplace_square", study="potential_distribution", engine=ENGINE)
    assert outcome.ok() and len(outcome.added) == 2
    held = sorted(Fraction(json.loads(f.read_text())["point"]["mesh:uniform:size"]["value"])
                  for f in (laplace / "cases" / "potential_distribution").glob("*/case.json"))
    assert held == [Fraction(1, 20), Fraction(1, 10)]
    kept = persist.read_record(laplace / "computed" / "potential_distribution" / "definitions.nc",
                               definitions.KeptValues)
    assert kept.reads, kept.problem
    assert kept.value.axes() == {"mesh:uniform:size": [0.1, 0.05]}
