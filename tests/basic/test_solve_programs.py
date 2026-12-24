"""The programs a solve of an engine whose input is a program runs with (translation.md § 12): the run's
messages, written and read by the reporting module; the layout of the case's tables, by which an
engine's parser's write places each section and spells each value and its library finds them; and
femkit's main loop, run with an engine of the test's own. Each driven through its own functions,
with no solver."""

from __future__ import annotations

import json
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
from femkit.programs.engines import reporting
from femkit.programs.engines.program import main, tables
from tests import kit
from tests.kit import laplace, sleeper, this_machine  # noqa: F401 -- fixtures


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
    assert held[-1]["kind"] == "error"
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
    ran = subprocess.run([sys.executable, *kit.staged("programs/engines/ngsolve/solve.py", work), "tables.toml",
                          "messages.jsonl"], cwd=work, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": path})
    held = reporting.records(str(work / "messages.jsonl"))
    assert ran.returncode == 1, ran.stderr
    assert [(r["kind"], r.get("engine")) for r in held[:1]] == [("start", "ngsolve")], ran.stderr
    assert held[-1]["kind"] == "error" and "libngsolve.so: cannot open shared object file" in held[-1]["message"]


# ------------------------------------------------------------------ a loop the engine runs (translation.md § 12.2)

#: Two axes that make no case, in place of the Laplace study's mesh sizes: the bias and the element's
#: degree, each with two values, which the case's loop crosses into four sets (models.md § 5.1).
CROSSED = ('[axes."project:definitions.bias"]\nvalues = [1, 2]\nunit = "V"\n\n'
           '[axes."study:potential_distribution:numerics.element.degree"]\nvalues = [1, 2]')
#: The point at which the test's own library raises: 1 V at degree 2, the set `RAISED`.
RAISES = (1.0, 2)
#: Each set of `CROSSED`, named by its values (jobs.md § 5.6), with the right side's value and the
#: element's degree it is solved at; `RAISED`, the one at `RAISES`.
AT = {"bias-1V-degree-1": (1.0, 1), "bias-2V-degree-1": (2.0, 1), "bias-1V-degree-2": (1.0, 2),
      "bias-2V-degree-2": (2.0, 2)}
RAISED = "bias-1V-degree-2"


class _Looped(_Library):
    """An engine's library of the test's own for a loop: its solve reads the right side's held value and
    the element's degree from the tables it is handed, reports the value as the library of NGSolve does,
    and raises at `RAISES`; its export writes the pair it solved into the file `[case]` names, where the
    run stands, making no folder. Its `mesh` reports `[case]`'s geometry order once, in the run's own
    messages before the sets, as femkit's library for NGSolve reports a mesh read as it is."""

    def mesh(self, case: dict) -> str:
        held = tables.table(case, tables.CASE)
        reporting.values([(tables.heading(tables.CASE), tables.GEOMETRY_ORDER,
                           tables.spell(held[tables.GEOMETRY_ORDER]))])
        return "the mesh"

    def solve(self, case: dict, step: str, mesh, parts: list) -> dict:
        (physics,) = case["steps"][step]["physics"]
        section = tables.heading(tables.FIXED, step, physics, "right")
        value = tables.groups(case, tables.FIXED, step, physics)["right"][tables.VALUE]
        reporting.values([(section, tables.VALUE, tables.spell(value))])
        degree = tables.table(case, tables.NUMERICS, step)[tables.DEGREE]
        if (value, degree) == RAISES:
            raise ValueError("the test's own library raises at 1 V, degree 2")
        return {"potential": [value, degree]}

    def export(self, case: dict, mesh, fields: dict) -> None:
        Path(self.setting(case, None, None, tables.EXPORT)).write_text(json.dumps(fields["potential"]))


def _looped_run(laplace: Path, process: kit.Identity | None = None) -> tuple[int, Path, Path, list[str]]:
    """The Laplace study, its loop `CROSSED`, prepped for NGSolve; its solve's next run made as its
    opener makes it — the request, `prepared.json` and the prepared files copied in — with a start
    record naming ``process`` on this host, else the test's own, as the run script writes it (jobs.md
    § 4, block 3), and femkit's main loop run there on its tables with the test's own library: its
    exit, the solve's stage folder, the run, and the sets its tables name."""
    from femkit.core import dirs, process as processes
    from femkit.jobs import runs
    from femkit.programs import documents
    study = laplace / "studies" / "potential_distribution.toml"
    text = study.read_text()
    start = text.index('[axes."mesh:uniform:size"]')
    study.write_text(text[:start] + CROSSED + text[text.index("\n\n", start):])
    kit.apply("study.prep", project="laplace_square", study="potential_distribution", engine="ngsolve")
    (solve,) = [n for n in kit.run("study.flow", project="laplace_square", study="potential_distribution",
                                   engine="ngsolve").graph.nodes if n.kind == "solve"]
    folder = kit.folder_of(solve)
    run, names = kit.opened_run(folder), kit.files()
    for name in runs.request_of(kit.ctx(), folder).inputs:
        placed = run / documents.copied_in_run(name)
        placed.parent.mkdir(parents=True, exist_ok=True)
        placed.write_bytes((folder / name).read_bytes())
    who = process or processes.identify(os.getpid())
    runs.write(run / names.name("started"), runs.RunStarted(time=clock.stamp(), host=dirs.host(), pid=who.pid,
                                                            start=who.start, boot=who.boot))
    sets = tomllib.loads((run / "tables.toml").read_text())["case"]["sets"]
    module = SimpleNamespace(parts=lambda case, step, physics, mesh, fields: [])
    with kit.inside_folder(run):
        exit = main.main("an engine of the test's own", lambda: (_Looped(), {"electrostatics": module}.__getitem__),
                         ["tables.toml", "messages.jsonl"])
    return exit, folder, run, sets


def test_the_main_loop_solves_each_set_of_a_loop_the_engine_runs_at_its_own_values_into_its_own_folder(
        laplace, this_machine):
    """Fails if femkit's main loop, on tables prep wrote for a loop the engine runs, solves a set at
    another set's values, exports a set's fields outside that set's own folder, or stops at a set whose
    steps raise instead of going on and failing the run (translation.md § 12.2: "lays that set's entries
    over the tables … exports the fields into the set's own folder"; "A set whose steps raise ends that
    set … The run fails where any set failed"; models.md § 9.1, "Where it says `engine`": "The one form
    holds every set")."""
    exit, _, run, names = _looped_run(laplace)
    assert exit == 1
    exported = {n: tuple(json.loads((run / n / "nodes.npz").read_text())) for n in names
                if (run / n / "nodes.npz").exists()}
    assert exported == {n: at for n, at in AT.items() if n != RAISED}


def test_the_status_of_a_loop_the_engine_runs_gives_each_set_its_record_and_fails_the_run_naming_the_set(
        laplace, this_machine):
    """Fails if the status of a loop the engine runs, run as the solve's check from femkit's zip, does
    not give each set a record of its own in its folder, with that set's outcome, reason and values
    used, or does not fail the run naming the failed set in a run of sets' words (translation.md
    § 12.5: "it gives a record for each set, from that set's messages, with the values the run's own
    report for every set, its mesh's, in the set's folder, and the run's own from the run's, which
    fails where a set is short of done, said in the words of a run of sets"; models.md § 9.1; jobs.md
    § 5.6); or if a set's record lacks a value the run's own messages report for every set, as the
    mesh's geometry order (models.md § 9.1: "from that set's messages and the values it used")."""
    from femkit.core.sentence import Sentence
    from femkit.jobs import runs
    from femkit.programs import documents
    from femkit.programs.engines import parsing
    exit, folder, run, names = _looped_run(laplace)
    check = runs.request_of(kit.ctx(), folder).check
    parser = check[2]
    ran = subprocess.run([sys.executable, *kit.staged(parser, run), *check[3:]], cwd=run, capture_output=True,
                         text=True, env={**os.environ, documents.COMMAND_STATUS: str(exit)})
    assert ran.returncode == 0, ran.stderr
    assert documents.read(str(run / "status.json"), "status")["outcome"] == parsing.FAILED
    held = {n: documents.read(str(run / n / "status.json"), "status") for n in names}
    right = parsing.used("steps.potential.electrostatics.fixed.right", "value")
    assert {n: r["outcome"] for n, r in held.items()} == \
        {n: parsing.FAILED if n == RAISED else parsing.FINISHED for n in AT}
    assert "the test's own library raises" in str(Sentence.of(held[RAISED]["reason"]))
    assert {n: r["used"][right] for n, r in held.items()} == {n: tables.spell(value) for n, (value, _) in AT.items()}
    order = parsing.used(tables.heading(tables.CASE), tables.GEOMETRY_ORDER)
    asked = tables.spell(tomllib.loads((run / "tables.toml").read_text())["case"][tables.GEOMETRY_ORDER])
    assert {n: r["used"].get(order) for n, r in held.items()} == {n: asked for n in names}
    checked = documents.read(str(run / "checked.json"), documents.CHECKED)
    assert not checked["passed"]
    assert kit.apart(Sentence.of(checked["reason"]["sentence"]), "set", "word") == [RAISED, "failed"]


@pytest.mark.parametrize("then", ["stopped", "checked"])
def test_a_set_of_a_loop_the_engine_runs_reads_as_its_messages_say_until_the_runs_check_writes_its_record(
        laplace, this_machine, sleeper, then):
    """Fails if a set of a loop the engine runs reads otherwise than its messages say until the run's
    check writes its record — done where they reached their end without an error, failed where they
    hold one, running while the run goes and failed once it is over — or otherwise than that record once
    written, a set that finished without its output failed (jobs.md § 5.6: "a set the engine finished
    reads done before the run's check"; "no set of a run that is over reads running"; the person,
    2026-12-23: "done, your recommendation, go ahead")."""
    from femkit.core.sentence import Sentence
    from femkit.jobs import runs
    from femkit.programs import documents
    exit, folder, run, names = _looped_run(laplace, sleeper.identity)
    cut, missing = [n for n in names if n != RAISED][:2]
    messages = run / cut / kit.files().name("messages")
    messages.write_text("".join(messages.read_text().splitlines(keepends=True)[:-1]))  # as a set underway leaves them
    (run / missing / "nodes.npz").unlink()                                              # its export not written

    def counted() -> dict[str, int]:
        (row,) = kit.run("job.status", dir=str(folder)).runs
        return row.sets

    assert counted() == {"sets": 4, "done": 2, "failed": 1, "running": 1}
    if then == "stopped":                                  # what `job cancel` leaves: its record, the run ended
        runs.write(run / kit.files().name("cancel"), runs.Cancelled(time=clock.stamp()))
        sleeper.end()
        assert counted() == {"sets": 4, "done": 2, "failed": 2}
    else:                                                  # the run's check, from the zip, as block 12 runs it
        check = runs.request_of(kit.ctx(), folder).check
        ran = subprocess.run([sys.executable, *kit.staged(check[2], run), *check[3:]], cwd=run, capture_output=True,
                             text=True, env={**os.environ, documents.COMMAND_STATUS: str(exit)})
        assert ran.returncode == 0, ran.stderr
        assert counted() == {"sets": 4, "done": 1, "failed": 3}
        checked = documents.read(str(run / kit.files().record("checked")), documents.CHECKED)
        named, word = kit.apart(Sentence.of(checked["reason"]["sentence"]), "set", "word")
        assert (named, word) == (cut, "failed")
        # the run door's word for the set the check names, by the same rows (framework.md § 5)
        assert runs.set_word(kit.ctx(), run / named, runs.request_of(kit.ctx(), run)).value == word
