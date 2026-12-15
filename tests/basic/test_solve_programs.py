"""The programs a solve of an engine whose input is a program runs with (translation.md § 12): the run's
messages, written and read by the reporting module; the layout of the case's tables, by which an
engine's parser's write places each section and spells each value and its library finds them; and
femkit's main loop, run with an engine of the test's own. Each driven through its own functions,
with no solver."""

from __future__ import annotations

import math
import os
import subprocess
import sys
import tomllib
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from femkit.core import clock
from femkit.engines import reporting
from femkit.engines.program import main, tables
from tests import kit


def test_each_message_is_one_line_with_its_kind_and_moment_as_the_event_logs_write_them(tmp_path):
    """Fails if a record of the run's messages lacks its `kind`, or its moment, `time`, as femkit's
    event logs write it; if a step's record does not hold the seconds the step before it took, the
    end's those of the last step; or a value used is held otherwise than as text by its section and
    key (translation.md § 12.4: "each record's `kind`, the moment it was written, then its fields. A
    step's record holds the seconds the step before it took"; `values`: "each spelled as the tables
    spell it")."""
    file = str(tmp_path / "messages.jsonl")
    reporting.start("ngsolve", file)
    reporting.step("mesh")
    reporting.values([("case", "scaling", "0.001")])
    reporting.step("potential: solve")
    reporting.iteration(1, 0.5, solve="potential")
    reporting.converged(True, solve="potential")
    reporting.norm(6.86, solve="potential")
    reporting.done()
    with pytest.raises(TypeError):
        reporting.values([("case", "scaling", 0.001)])        # a number, not the tables' spelling of it
    held = reporting.records(file)
    assert [r["kind"] for r in held] == ["start", "step", "values", "step", "iteration", "converged", "norm", "done"]
    assert all(clock.stamp(datetime.fromisoformat(r["time"])) == r["time"] for r in held)
    assert held[0]["engine"] == "ngsolve" and held[0]["schema"] == reporting.SCHEMA
    assert held[1]["seconds"] is None and held[3]["seconds"] >= 0 and held[7]["seconds"] >= 0
    assert held[2]["values"] == [{"section": "case", "key": "scaling", "value": "0.001"}]
    assert reporting.steps(held) == [{"name": "mesh", "time": held[3]["seconds"]},
                                     {"name": "potential: solve", "time": held[7]["seconds"]}]
    assert {k: held[4][k] for k in ("solve", "n", "residual")} == {"solve": "potential", "n": 1, "residual": 0.5}
    assert held[5]["converged"] is True and held[6]["norm"] == 6.86


def test_a_last_line_cut_short_is_dropped_and_every_complete_record_kept(tmp_path):
    """Fails if the reader of the run's messages breaks on, or returns, a last line a run stopped
    while writing it; drops a complete record; reads a run that wrote no file as anything but none;
    or reads messages of another schema as its own (translation.md § 12.4: "A last line cut short, by a
    run stopped while writing it, is dropped")."""
    file = tmp_path / "messages.jsonl"
    reporting.start("ngsolve", str(file))
    reporting.step("mesh")
    reporting.step("potential: parts")
    with open(file, "a", encoding="utf-8") as f:
        f.write('{"kind": "values", "time": "2026-12-09T10:00:00+00:00", "val')    # the run stopped mid-line
    held = reporting.records(str(file))
    assert [r["kind"] for r in held] == ["start", "step", "step"]
    assert [s["name"] for s in reporting.steps(held)] == ["mesh", "potential: parts"]
    assert reporting.steps(held)[-1]["time"] is None                               # left running
    assert reporting.records(str(tmp_path / "none.jsonl")) == []
    file.write_text(file.read_text().replace(f'"schema": {reporting.SCHEMA}', f'"schema": {reporting.SCHEMA + 1}'))
    with pytest.raises(ValueError, match="schema"):
        reporting.records(str(file))


# ------------------------------------------------------------------ the tables' layout

NAMES = {"step": "potential", "physics": "electrostatics"}


def test_each_section_lies_at_its_level_and_each_value_reads_back_as_the_tables_spell_it():
    """Fails if a section's heading is not where translation.md § 12.1 places it at its level, or a value
    or a group's name the tables spell — a number written back exactly, a truth, a text with quotes,
    a backslash, a line break or letters beyond ASCII, a list, a table — does not read back through
    Python's `tomllib` as the same value at the same place, or the library's readers of the layout
    do not find it there (translation.md § 12.1: the layout is "the one home of the tables'
    sections, the level each lies at"; `[case]`, `[constants]`, `[steps.<step>]`,
    `[steps.<step>.numerics]`, `[steps.<step>.<physics>]`,
    `[steps.<step>.<physics>.<section>.<group>]`; "the value's `used` key,
    `steps.potential.electrostatics.fixed.right :: value`")."""
    assert [tables.heading("case"), tables.heading("constants"), tables.heading("step", "potential"),
            tables.heading("numerics", "potential"), tables.heading("physics", **NAMES),
            tables.heading("fixed", **NAMES, group="right")] == [
        "case", "constants", "steps.potential", "steps.potential.numerics", "steps.potential.electrostatics",
        "steps.potential.electrostatics.fixed.right"]
    values = [1.0, 1e-12, 8.8541878188e-12, -2.5e300, 0.1 + 0.2, 7, -3, True, False, "h1ho",
              'a "quoted" \\ word\nand a\ttab', "ünïcödé", [1, "x", 2.5], {"a": 1.5, "b c": "d"}, math.inf, -math.inf]
    groups = ["right", "a.b", "my group", 'quo"ted']
    text = []
    for i, group in enumerate(groups):
        text += [f"[{tables.heading('coefficient', **NAMES, group=group)}]",
                 *(f"k{j} = {tables.spell(v)}" for j, v in enumerate(values)), ""]
    text += [f"[{tables.heading('constants')}]", f"nan = {tables.spell(math.nan)}", ""]
    case = tomllib.loads("\n".join(text))
    for group in groups:
        found = tables.groups(case, "coefficient", NAMES["step"], NAMES["physics"])[group]
        assert found == {f"k{j}": v for j, v in enumerate(values)}, group
    assert math.isnan(tables.table(case, "constants")["nan"])
    with pytest.raises(ValueError, match="group"):
        tables.path("fixed", **NAMES)


# ------------------------------------------------------------------ the main loop

#: A case's tables, as the layout places them: one step, whose one physics, named `field` by the
#: person, is of the formulation `electrostatics`.
CASE = """\
[case]
steps = ["potential"]

[steps.potential]
kind = "stationary"
physics = ["field"]

[steps.potential.field]
formulation = "electrostatics"
"""


class _Library:
    """An engine's library of the test's own: the five functions the main loop calls, reading the
    tables by their layout, each solve and export kept for the test to read."""

    def __init__(self) -> None:
        self.solved: list[tuple[str, list]] = []
        self.exported: dict | None = None

    def load(self, path: str) -> dict:
        return tomllib.loads(Path(path).read_text(encoding="utf-8"))

    def mesh(self, case: dict) -> str:
        return "the mesh"

    def setting(self, case: dict, step, physics, key: str):
        level = tables.CASE if step is None else tables.STEP if physics is None else tables.PHYSICS
        return tables.table(case, level, step, physics)[key]

    def solve(self, case: dict, step: str, mesh, parts: list) -> dict:
        self.solved.append((step, parts))
        return {"potential": parts[0]}

    def export(self, case: dict, mesh, fields: dict) -> None:
        self.exported = fields


def test_the_main_loop_runs_the_engine_handed_and_takes_each_physics_parts_from_its_formulations_module(tmp_path):
    """Fails if femkit's main loop, handed an engine's name and what the engine brings, its library
    and the finder of its modules, each by the name of its formulation, opens the run's messages
    under another engine's name; takes a physics' parts from a module found by the physics' own name
    rather than by the formulation the tables name for it; does not solve the step by the library's
    one call with those parts and export the fields it returned, ending with `done`; or, where the
    finder finds no module of that formulation, does not end the run with its error recorded, exit
    1, nothing exported (translation.md § 12.2: "The entry hands it the engine's name, the engine's
    library, and its modules, each by the name of its formulation"; "An exception that ends it is
    recorded by `error()`, and the run fails"; § 12.3: "The main loop finds it by the formulation the
    tables name for the physics, among the modules the engine's solve entry handed it, never by the
    physics' own name")."""
    (tmp_path / "tables.toml").write_text(CASE, encoding="utf-8")
    module = SimpleNamespace(parts=lambda case, step, physics, mesh, fields: [f"{physics}'s part on {mesh}"])
    library, messages = _Library(), str(tmp_path / "messages.jsonl")
    assert main.main("an engine of the test's own", lambda: (library, {"electrostatics": module}.__getitem__),
                     [str(tmp_path / "tables.toml"), messages]) == 0
    held = reporting.records(messages)
    assert (held[0]["engine"], held[-1]["kind"]) == ("an engine of the test's own", "done")
    assert library.solved == [("potential", ["field's part on the mesh"])]
    assert library.exported == {"potential": "field's part on the mesh"}

    library = _Library()
    assert main.main("an engine of the test's own", lambda: (library, {"field": module}.__getitem__),
                     [str(tmp_path / "tables.toml"), messages]) == 1
    held = reporting.records(messages)
    assert held[-1]["kind"] == "error" and "electrostatics" in held[-1]["message"]
    assert library.solved == [] and library.exported is None


def test_a_solve_entry_whose_modules_fail_to_import_ends_its_run_with_that_error_recorded(tmp_path):
    """Fails if NGSolve's solve entry, started from femkit's zip as a run starts it, where NGSolve's
    own module fails to import — as on a machine whose libraries it cannot load, here a stand-in that
    refuses to load — ends otherwise than with exit 1 and the run's messages, opened under the
    engine's name, ending with an error record in the import error's own words (translation.md
    § 12.2: "An exception that ends it is recorded by `error()`, and the run fails"; § 12.4:
    `error(message)`, "The main loop records it when an exception ends the run")."""
    refusing = tmp_path / "stand-in" / "ngsolve"
    refusing.mkdir(parents=True)
    (refusing / "__init__.py").write_text('raise ImportError("libngsolve.so: cannot open shared object file")\n',
                                         encoding="utf-8")
    work = tmp_path / "run"
    work.mkdir()
    (work / "tables.toml").write_text(CASE, encoding="utf-8")
    path = os.pathsep.join(p for p in (str(tmp_path / "stand-in"), os.environ.get("PYTHONPATH")) if p)
    ran = subprocess.run([sys.executable, *kit.staged("ngsolve/solve.py", work), "tables.toml", "messages.jsonl"],
                         cwd=work, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": path})
    held = reporting.records(str(work / "messages.jsonl"))
    assert ran.returncode == 1, ran.stderr
    assert [(r["kind"], r.get("engine")) for r in held[:1]] == [("start", "ngsolve")], ran.stderr
    assert held[-1]["kind"] == "error" and "libngsolve.so: cannot open shared object file" in held[-1]["message"]
