"""The generic check runner and `env validate` (envs.md §§ 4.1, 6.2, 6.5).

The checks here are real programs run through the stand-in manager, which runs what it is given, in
a stand-in environment whose python runs each check's own program in the place of the program of
femkit's it names by its key (`stand_in_checks`); a GPU check program stands in for a CUDA one. The
engines' own check programs and readers run against real solvers in the engine tier.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tomllib

import pytest
from pydantic import ValidationError

from pathlib import Path

from tests.basic.conftest import CHECK_PROGRAM
from tests.kit import apply, ctx, installed, planned, refused
from femkit.core.errors import Refused, UsageError
from femkit.core.operations import SilentObserver
from femkit.definitions.models import Agreement, Check, Expectation
from femkit.engines import Output, junit
from femkit.core.schema import render
from femkit.core import dirs
from femkit.definitions.catalogue import load_environments, load_managers, load_tools
from femkit.envs import checks, layout, state as state_module
from femkit.core.persist import read_record, write_toml
from femkit.envs.records import CheckOutcome, ChecksRecord
from femkit.envs.state import facts, observe

DEFINITION = "ngsolve"  # thread_variables NGS_NUM_THREADS, fixed_variables OMP_NUM_THREADS = "1"
NAME = load_tools(dirs.definitions()).engines[DEFINITION].gpu  # its GPU environment: it runs CPU and device checks alike

# A check program for femkit: reports what it was started with, the value it is given, and the
# engine it ran — the version the environment pins (envs.md § 6.4).
PROGRAM = ("import os, sys; from femkit.engines import summary; summary.write(sys.argv[1], dict("
           "threads=int(os.environ['NGS_NUM_THREADS']), omp=int(os.environ['OMP_NUM_THREADS']), "
           "ranks=int(os.environ.get('RANKS', '1')), nousersite=int(os.environ.get('PYTHONNOUSERSITE', '0')), "
           "value=float(sys.argv[2])), VERSIONS)")
#: Each check's own program, by its ID, as the helpers below write it: what the stand-in environment
#: runs in the place of the program the check names (`stand_in_checks`).
TEXTS: dict[str, str] = {}


def ran_by(id_: str, text: str, *arguments: str, **fields) -> Check:
    """A command check naming a program of femkit's by its key, whose own program, ``text``, runs in
    its place, handed its `{work}` and ``arguments``."""
    TEXTS[id_] = text
    return Check(id=id_, kind="command", timeout=60, read="summary", run=["python", CHECK_PROGRAM, "{work}", *arguments],
                 **fields)


def versions(**stated: str) -> str:
    """The versions a check program states it ran, as its text writes them — `dict(...)`, since
    braces in a check's command are its placeholders: the engine at its pinned version, unless
    stated."""
    stated = stated or {DEFINITION: load_environments(ctx().definitions)[NAME].version}
    return "dict(" + ", ".join(f"{name}={version!r}" for name, version in stated.items()) + ")"


def program(id_: str, value: float = 1.0, **fields) -> Check:
    return ran_by(id_, PROGRAM.replace("VERSIONS", versions()), str(value), **fields)


@pytest.fixture
def given(give_checks, stand_in_checks):
    """Give a definition these checks, in the test's own copy, each check's own program written
    where the stand-in environment runs it (`stand_in_checks`)."""
    _, write = stand_in_checks

    def give(name: str, declared_checks: list[Check], agreements: dict | None = None) -> None:
        for c in declared_checks:
            write(c.id, TEXTS[c.id])
        give_checks(name, declared_checks, agreements)
    return give


@pytest.fixture
def declared(definitions, given):
    """Give the definition these checks, in the test's own copy, and its environment installed
    and unchecked; its toolchain's launch line, in that copy, one that starts nothing else."""
    recipe = definitions / "environments" / f"{DEFINITION}.toml"
    data = tomllib.loads(recipe.read_text())
    chain = data["toolchain"]
    write_toml(recipe, {**data, "toolchain": {**chain, "mpi": {**chain["mpi"], "launch": ["env", "RANKS={ranks}"]}}})

    def declare(*declared_checks: Check, agreements: dict | None = None, name: str = NAME):
        given(DEFINITION, list(declared_checks), agreements)
        return installed(name)
    return declare


def validate(name: str = NAME, **fields):
    return apply("env.validate", name=name, **fields)


def recorded() -> dict[str, CheckOutcome]:
    record = read_record(layout.checks_file(facts(ctx(), NAME).prefix), ChecksRecord).value
    return {o.id: o for o in record.outcomes}


def test_a_check_runs_in_its_environment_with_its_threads_ranks_and_fixed_variables(declared, stand_in_checks):
    """Fails if a check does not run through the manager in its environment, by its name, or misses its thread
    variables, the fixed ones, the launcher for several ranks, or runs with the user's own
    site-packages on (envs.md § 6.2)."""
    f = declared(program("serial"), program("threaded", threads=2), program("mpi", ranks=2))
    outcome = validate()
    assert outcome.ok() and outcome.state == "ready"
    got = recorded()
    assert {i: o.outcome for i, o in got.items()} == {"serial": "passed", "threaded": "passed", "mpi": "passed"}
    assert [(o.quantities["ranks"], o.quantities["threads"]) for o in got.values()] == [(1, 1), (1, 2), (2, 1)]
    assert all(o.quantities["omp"] == 1 and o.quantities["nousersite"] == 1 for o in got.values())
    conda = load_managers(ctx().definitions)["conda"]
    run_form = " ".join(render(a, {"exe": "", "name": "femkit-" + NAME}) for a in conda.run[1:])
    ran = [line for line in stand_in_checks[0].read_text().splitlines() if line.startswith(run_form.split()[0] + " ")]
    assert len(ran) == len(got) and all(line.startswith(run_form + " ") for line in ran)   # each check, in the prefix


def stating(id_: str, stated: str, quantities: str = "dict(value=1.0)", **fields) -> Check:
    """A check whose program reports ``quantities`` and states the versions ``stated``, each a
    Python dict's text."""
    return ran_by(id_, f"import sys; from femkit.engines import summary; "
                       f"summary.write(sys.argv[1], {quantities}, {stated})", **fields)


def test_the_runner_holds_the_ranks_and_threads_a_check_reports_to_its_own(declared):
    """Fails if a check whose reader reports other ranks or threads than the check's own passes,
    or one on several ranks passes with none reported — its outcome would not prove that what
    was asked ran — or if `expect` may state them beside the check's own (envs.md § 6.3;
    framework.md § 4)."""
    declared(program("as-asked", ranks=2, threads=2),
             stating("other-threads", versions(), "dict(threads=1)", threads=2),
             stating("unreported", versions(), "dict(value=1.0)", ranks=2),
             stating("serial-unreported", versions()))
    validate()
    assert {i: o.outcome for i, o in recorded().items()} == {
        "as-asked": "passed", "other-threads": "failed", "unreported": "failed", "serial-unreported": "passed"}
    with pytest.raises(ValidationError):
        program("stated", ranks=2, expect={"ranks": Expectation(equals=2)})


def test_every_check_runs_and_a_failed_one_makes_the_environment_failing(declared):
    """Fails if a failed check stops the rest — leaving the environment unchecked instead of
    failing — a missing quantity counts as met, or a check that ran another version of the
    engine than the pinned one, or states none, passes (envs.md §§ 6.3, 6.4, 6.5)."""
    declared(program("too-big", value=2.0, expect={"value": Expectation(max=1.0)}),
             program("missing", expect={"absent": Expectation(min=0)}),
             stating("other-version", versions(ngsolve="0.0")),
             stating("no-version", "dict(netgen='6.2.2606')"),
             program("fine", expect={"value": Expectation(max=1.0)}))
    outcome = validate()
    assert not outcome.ok() and outcome.state == "failing"
    assert {i: o.outcome for i, o in recorded().items()} == {
        "too-big": "failed", "missing": "failed", "other-version": "failed", "no-version": "failed", "fine": "passed"}


def test_a_tool_environments_check_states_the_version_of_the_tool_by_its_name(given):
    """Fails if a tool environment's check — which runs no engine — passes stating no version of
    its tool, or another than the one the environment pins: the version is keyed by the
    environment's own name (envs.md §§ 3.6, 6.4)."""
    pinned = load_environments(ctx().definitions)["web"].version
    given("web", [stating("right", versions(web=pinned)), stating("wrong", versions(web="v0")),
                  stating("none", versions(node=pinned))])
    installed("web")
    validate("web")
    record = read_record(layout.checks_file(facts(ctx(), "web").prefix), ChecksRecord).value
    assert {o.id: o.outcome for o in record.outcomes} == {"right": "passed", "wrong": "failed", "none": "failed"}


# A GPU check program for femkit: fails, as a CUDA program does, where no GPU is allocated.
GPU_PROGRAM = ("import os, sys; from femkit.engines import summary\n"
               "if not os.environ.get('CUDA_VISIBLE_DEVICES'): sys.exit('no CUDA device is visible')\n"
               "summary.write(sys.argv[1], dict(value=1.0), VERSIONS)")


def gpu_program(id_: str, **fields) -> Check:
    return ran_by(id_, GPU_PROGRAM.replace("VERSIONS", versions()), device=True, **fields)


def test_validate_runs_the_gpu_checks_only_when_asked_and_reports_what_the_machine_did(declared, monkeypatch):
    """Fails if a plain validate runs a GPU check the user did not ask for, if a GPU check that
    was asked for is skipped rather than run, or if its failure where no GPU is allocated is
    not its own failure in the result — or makes a CPU environment unusable (envs.md § 6.5)."""
    declared(program("cpu"), gpu_program("gpu"))
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)
    outcome = validate()
    assert outcome.ok() and outcome.state == "ready" and outcome.gpu == "not-run"
    assert set(recorded()) == {"cpu"}
    outcome = validate(gpu=True)
    assert not outcome.ok() and outcome.state == "ready" and outcome.gpu == "failed"
    assert recorded()["gpu"].reason == "exited with 1"
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "0")
    assert validate(gpu=True).gpu == "passed"


def test_each_validate_keeps_the_outcomes_of_the_checks_it_did_not_run(declared, monkeypatch):
    """Fails if `validate --gpu` drops the CPU outcomes it did not rerun — the environment then
    unchecked — or judges an agreement against a stale reference; or if a plain validate drops
    the GPU outcomes (envs.md § 6.5)."""
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "0")
    declared(program("cpu-only"), program("reference", agree="pair"), gpu_program("gpu", agree="pair"),
             agreements={"pair": Agreement(quantity="value", rtol=1e-9)})
    validate()
    first = recorded()
    validate(gpu=True)
    after = recorded()
    assert after["cpu-only"] == first["cpu-only"] and after["reference"].log != first["reference"].log
    assert observe(ctx(), NAME)[1] == "ready"
    validate()
    assert recorded()["gpu"] == after["gpu"] and facts(ctx(), NAME).gpu == "passed"


def test_a_reference_that_fails_later_fails_the_gpu_result_kept_with_it(declared, monkeypatch, tmp_path):
    """Fails if a GPU outcome kept from an earlier `validate --gpu` stays passed after its CPU
    reference fails, or if `validate --gpu` that leaves the environment failing — through a
    reference it ran again — says only that the GPU path failed (envs.md §§ 6.3, 6.5)."""
    broken = tmp_path / "reference-broken"  # a flag file: a check sees no variable of the invocation (envs.md § 5)
    reference = ran_by("reference", "import os, sys; from femkit.engines import summary\n"
                       f"if os.path.exists({str(broken)!r}): sys.exit('broken')\n"
                       f"summary.write(sys.argv[1], dict(value=1.0), {versions()})", agree="pair")
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "0")
    declared(reference, gpu_program("gpu", agree="pair"), agreements={"pair": Agreement(quantity="value", rtol=1e-9)})
    validate()
    assert validate(gpu=True).gpu == "passed"
    broken.touch()
    outcome = validate()
    assert outcome.state == "failing" and outcome.gpu == "failed"
    assert [i.code for i in outcome.issues] == ["not-ready", "check-failed"]
    outcome = validate(gpu=True)
    assert sorted(i.code for i in outcome.issues) == ["check-failed", "check-failed", "gpu-not-qualified", "not-ready"]


@pytest.mark.parametrize("members, results, failed", [
    ({"a": False, "b": False}, {"a": 1.0, "b": 1.0 + 1e-6}, {"a", "b"}),                   # CPU only: every member
    ({"a": False, "g": True}, {"a": 1.0, "g": 1.0 + 1e-6}, {"g"}),                         # the device side is charged
    ({"a": False, "g": True}, {"a": None, "g": 1.0}, {"a", "g"}),                          # reference failed: device too
    ({"a": False, "b": False}, {"a": [1.0, 2.0], "b": [1.0]}, {"a", "b"}),                 # cannot be compared
    ({"a": False, "b": False}, {"a": [1.0, 2.0], "b": [1.0, 2.0 + 1e-12]}, set()),          # within rtol
    ({"a": False, "b": False, "c": False}, {"a": 1.0, "b": 1.0 + 8e-10, "c": 1.0 - 8e-10}, {"a", "b", "c"}),  # pairs
], ids=["cpu-group", "device-group", "lost-reference", "list-lengths", "agree", "every-pair"])
def test_a_disagreement_fails_the_members_the_contract_charges(members, results, failed):
    """Fails if an agreement group misjudges values, or charges a disagreement to the wrong
    members (envs.md § 6.3). A result of None is a check that failed on its own."""
    env = state_module.definition(ctx(), NAME).model_copy(update={
        "checks": [Check(id=i, kind="command", timeout=60, run=["python", CHECK_PROGRAM], read="summary", agree="g1",
                         device=d) for i, d in members.items()],
        "agreements": {"g1": Agreement(quantity="q", rtol=1e-9)}})
    outcomes = {i: CheckOutcome(id=i, outcome="failed") if v is None else CheckOutcome(id=i, outcome="passed", quantities={"q": v})
                for i, v in results.items()}
    judged = checks.agree(env, outcomes)
    assert {i for i, o in judged.items() if o.outcome == "failed"} == failed


def test_validate_gpu_is_refused_without_current_cpu_results(declared):
    """Fails if `validate --gpu` runs on an unchecked environment, recording GPU results that
    cannot qualify it and reporting no GPU qualification at all (envs.md § 6.5)."""
    declared(program("cpu"), gpu_program("gpu"))
    with refused(Refused, "not-allowed", NAME):
        validate(gpu=True)


def test_validate_gpu_is_refused_where_no_gpu_check_is_declared(declared):
    """Fails if `validate --gpu` on an environment that declares no GPU check runs and reports
    success, as if its GPU path were qualified, or on a CPU environment does not name its CUDA
    environment — before its first validate too, not after sending the person through a CPU
    one (envs.md §§ 3.5, 6.5); or if it offers a validate the environment's state refuses — its CUDA
    environment's, or its own, while that one is not installed — rather than what that state allows
    towards it, its install (envs.md § 2.2; api.md § 2.3)."""
    declared(program("cpu"), name=DEFINITION)
    for when in ("before its first validate", "once validated"):
        with refused(UsageError, "no-gpu-check", DEFINITION) as caught:
            validate(DEFINITION, gpu=True)
        assert [(a.call.operation, a.call.request) for a in caught.value.next] == [
            ("env.install", {"names": [NAME]})], when       # its CUDA environment not installed: its install
        validate(DEFINITION)
    installed(NAME)
    validate(NAME)                                           # ready
    with refused(UsageError, "no-gpu-check", DEFINITION) as caught:
        validate(DEFINITION, gpu=True)
    assert [(a.call.operation, a.call.request) for a in caught.value.next] == [
        ("env.validate", {"name": NAME, "gpu": True})]
    with refused(UsageError, "no-gpu-check", "gmsh") as caught:   # no CUDA build, and not installed
        validate("gmsh", gpu=True)
    assert [(a.call.operation, a.call.request) for a in caught.value.next] == [("env.install", {"names": ["gmsh"]})]


@pytest.mark.parametrize("value, ready", [(1.0, True), (2.0, False)], ids=["passes", "fails"])
def test_an_unchecked_environment_installs_by_validating(declared, value, ready):
    """Fails if `install` on an installed, unchecked environment does anything but validate,
    does not run it, runs a GPU check nobody asked for, or succeeds when it leaves the
    environment failing — without one finding for the check that failed, its log the file the
    person opens (envs.md §§ 2.2, 4.1, 6.5; core.md § 10)."""
    declared(program("cpu", value=value, expect={"value": Expectation(max=1.0)}), gpu_program("gpu"))
    op, plan, c = planned("env.install", names=[NAME])
    assert [s.id for s in plan.steps] == [f"{NAME}/validate"]
    result = op.apply(plan, c)
    assert result.ok() is ready
    assert result.environments[0].state == ("ready" if ready else "failing")
    assert ready or [(i.code, i.subject, i.file) for i in result.issues] == [
        ("not-ready", NAME, None), ("check-failed", NAME, recorded()["cpu"].log)]
    assert set(recorded()) == {"cpu"}


class Recorder(SilentObserver):
    """What a surface is told: each operation's name and step count, and each step's start
    and end, in order."""

    def __init__(self):
        self.said = []

    def operation_start(self, plan, where):
        self.said.append(("start", plan.operation, len(plan.steps)))

    def step_start(self, step, index, total):
        self.said.append(("step", step.id, index, total))

    def step_end(self, step, outcome, log):
        self.said.append(("end", step.id, outcome))

    def operation_end(self, plan, status):
        self.said.append(("stop", plan.operation))


def test_install_numbers_its_validate_as_its_last_step_with_the_checks_run_under_it(declared):
    """Fails if an install runs a different number of steps than its plan shows, or runs its
    validate anywhere but inside its own last step (envs.md § 4.1; api.md § 4.4)."""
    declared(program("cpu", value=2.0, expect={"value": Expectation(max=1.0)}))
    seen = Recorder()
    op, plan, c = planned("env.install", names=[NAME])
    result = op.apply(plan, c, seen)
    n = len(plan.steps)
    assert seen.said[0] == ("start", "env.install", n)
    assert seen.said[1] == ("step", "validate", n, n) and seen.said[2] == ("start", "env.validate", 2)
    assert seen.said[-3:] == [("stop", "env.validate"), ("end", "validate", "done"), ("stop", "env.install")]
    assert result.environments[0].state == "failing" and not result.ok()  # done, not ready


def report(folder: Path, nodes: list[str]) -> Output:
    """What the runner hands the JUnit reader of a check naming ``nodes``: the report in ``folder``."""
    return Output(written=lambda pattern: {p.name: p.read_bytes() for p in folder.glob(pattern)}, ranks=1, threads=1,
                  product=DEFINITION, version="", tests=tuple(nodes))


def _junit(tmp_path, body: str, nodes: list[str]) -> dict:
    """Run real pytest on a real test file; read its real JUnit report."""
    tests = tmp_path / "src" / "tests"
    tests.mkdir(parents=True)
    (tests / "test_x.py").write_text(body)
    subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "junit_family=xunit2",
                    "--rootdir", str(tests), "--junitxml", str(tmp_path / junit.FILE),
                    *[str(tests / n.split("/")[-1]) for n in nodes]],
                   cwd=tmp_path, capture_output=True, env={**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"})
    return junit.read(report(tmp_path, nodes))


def test_the_junit_reader_passes_only_exactly_the_named_tests_all_passing(tmp_path):
    """Fails if a skipped, missing or extra upstream test counts as passed, or if one written inside a
    class is judged failed though it passed — pytest's report names it `module.Class::test`, as the
    reader must (envs.md § 6.4 `junit`: "exactly the named tests, once each, none failed, errored or
    skipped")."""
    body = "import pytest\ndef test_a(): pass\ndef test_b(): pass\n@pytest.mark.skip\ndef test_s(): pass\n"
    named = ["tests/test_x.py::test_a", "tests/test_x.py::test_b"]
    assert _junit(tmp_path / "1", body, named) == {"tests": 2, "passed": 2}
    with pytest.raises(ValueError):
        _junit(tmp_path / "2", body, named + ["tests/test_x.py::test_s"])
    with pytest.raises(ValueError):
        junit.read(report(tmp_path / "1", named[:1]))
    in_a_class = "class TestC:\n    def test_m(self): pass\n"
    assert _junit(tmp_path / "3", in_a_class, ["tests/test_x.py::TestC::test_m"]) == {"tests": 1, "passed": 1}



def test_validate_runs_the_commands_its_plan_shows(declared, stand_in_checks):
    """Fails if `env validate` runs a check's command other than its plan's — built again when
    it runs — beyond the check's own folder, known only then; or if the plan shows the command
    without the launcher a check on several ranks runs under (api.md § 3, envs.md § 6.2)."""
    import re
    declared(program("serial"), program("spread", ranks=2))
    op, shown, c = planned("env.validate", name=NAME)
    commands = {s.id.split(":", 1)[1]: list(s.argv) for s in shown.steps if s.argv}
    assert set(commands) == {"serial", "spread"} and "RANKS=2" in commands["spread"]   # the launcher, in the plan
    op.apply(shown, c)
    calls = stand_in_checks[0].read_text().splitlines()        # each call to the manager: its arguments
    for check, argv in commands.items():
        pattern = re.escape(" ".join(argv[1:])).replace(re.escape(checks.WORK), r"(\S+)")
        hits = [m for line in calls if (m := re.fullmatch(pattern, line))]
        assert len(hits) == 1 and {Path(w).name for w in hits[0].groups()} == {check}, (check, calls)
