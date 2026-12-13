"""The toolchain: declared by each environment, proven before any source is fetched, and every
command in a prefix confined to it (envs.md §§ 3.3, 4.1, 5).

The program that runs inside an environment is exercised in the field tier
(tests/field/test_toolchain_on_this_machine.py); here, femkit's side: the plan, the confinement, the judgement.
"""

from __future__ import annotations

import json
import re
import tomllib

import pytest

from tests import kit
from tests.kit import apply, ctx, made, planned, rewrite
from femkit.core import dirs
from femkit.definitions.catalogue import load_environments, load_tools
from femkit.engines.toolchain import LANGUAGES
from femkit.envs import checks, install, layout, toolchain


def test_each_engine_environments_create_solves_its_own_toolchain_and_its_libraries_as_its_mpis_build(manager):
    """Fails if what an environment with builds hands the manager to create lacks its toolchain's
    packages — its compilers, sysroot or build tools would come from wherever the solver or the host
    chose — or its Fortran runtime held below the next major of the compiler its recipe pins, so a
    library built by a newer compiler ships module files this one refuses and the build dies at its
    `use` line; or, on MPI, lacks that MPI, or solves a library its recipe takes as the MPI's build
    as another build, or names it twice: a serial library beside the MPI runs serially (envs.md
    § 3.3: "its packages, its Fortran limit (below), and, on MPI, the MPI and the libraries taken as
    its build"; "`gfortran_linux-64=14.4` gives `libgfortran5<15`")."""
    apply("config.set", key="build.cuda_architectures", value=["80"])        # what a CUDA build is compiled for
    root = ctx().definitions
    built = [name for name, env in load_environments(root).items() if env.builds]
    assert built
    for name in built:
        made_from = load_tools(root).gpus().get(name, name)       # a GPU environment's file is its engine's
        declared = tomllib.loads((root / "environments" / f"{made_from}.toml").read_text())
        chain = declared["toolchain"]
        (create,) = [list(s.argv) for s in planned("env.install", names=[name])[1].steps if s.id == f"{name}/create"]
        assert set(chain["packages"]) <= set(create), name
        if "fortran" in chain:
            compiler, runtime = chain["fortran"]["compiler"], chain["fortran"]["runtime"]
            pin = next(p for p in chain["packages"] if p.startswith(f"{compiler}="))
            assert f"{runtime}<{int(pin.split('=')[1].split('.')[0]) + 1}" in create, name
        if "mpi" in chain:
            assert set(chain["mpi"]["packages"]) <= set(create), name
            for library in declared["packages"].get("mpi", []):
                assert [a for a in create if re.split(r"[=<>!~ ]", a, maxsplit=1)[0] == library] == \
                    [f"{library}=*={chain['mpi']['build']}"], (name, library)


def test_the_toolchain_is_proven_before_any_source_is_fetched(manager):
    """Fails if the toolchain check is missing from an install, or comes after a download
    (envs.md § 3.3: "Proven before any source is fetched"; § 4.1)."""
    ids = [s.id.split("/", 1)[1] for s in planned("env.install", names=["elmer"])[1].steps]
    assert ids.index("forbid") < ids.index("toolchain") < min(i for i, s in enumerate(ids) if s.startswith("fetch:"))


def test_the_toolchain_check_runs_its_two_ranks_by_the_environments_launch_line(manager, definitions, tmp_path):
    """Fails if the toolchain step of an environment on MPI asks its program to run the MPI programs
    with anything but the launch line of the MPI its definition declares now, on two ranks, or with
    wrappers other than that MPI's: a launch line changed in the definition, and a check that does not
    follow it (envs.md § 3.3: "a program built with each wrapper runs on two ranks, started by the
    launch line"; § 4.1)."""
    file = definitions / "environments" / "ngsolve.toml"
    rewrite(file, 'launch = ["mpirun", "-np", "{ranks}"]', 'launch = ["mpirun", "--bind-to", "none", "-np", "{ranks}"]')
    made("ngsolve")                                                  # as its create left it
    t = install.target(ctx(), "ngsolve")
    step = next(s for s in install.plan_steps(t, discard_lock=True) if s.id == "toolchain")
    install.run_step(t, step, tmp_path / "logs")                     # the stand-in runs nothing: no report
    asked = json.loads((layout.toolchain_dir(t.prefix) / "spec.json").read_text())
    assert asked["launcher"] == ["mpirun", "--bind-to", "none", "-np", "2"]
    assert asked["mpi"] == tomllib.loads(file.read_text())["toolchain"]["mpi"]["wrappers"]


INSIDE = ("toolchain", "configure", "compile", "install", "audit", "manifest")  # step kinds run in the prefix
OWN = ("toolchain", "audit", "check")   # each runs a program of femkit's there


def test_every_command_in_the_prefix_sees_none_of_the_shells_build_settings(manager_doing, monkeypatch, tmp_path):
    """Fails if a command femkit runs inside the prefix — the toolchain check, configure, compile,
    install, the audit, the version probe, a check — or the manager's own create sees anything of
    the shell femkit was typed in but what the clean start passes — another active environment,
    outside Python, injected libraries, an outside compiler or package root — or loses the person's
    own; if a command in the prefix enters it other than by the manager's own `run`, by the
    environment's name; if a program of femkit's there has any Python path but the checkout; or if
    an install's step there runs with a temporary folder outside the prefix, which removing the
    environment would not remove (envs.md § 5: every process femkit starts for an environment
    "begins from a clean start"; § 5.1: step variables "declared once, for every such step"; § 5.2;
    § 5.5)."""
    log = manager_doing('  "env list") @LISTS@ ;;\n  "info --json") @FOLDERS@ ;;\n'   # where its environments are,
                        '  "config --show-sources") @SETTINGS@ ;;\n'                # as it keeps them; the settings it read
                        '  *) exit 1 ;;')                                           # each command fails at once
    kit.polluted(monkeypatch)
    made("ngsolve")                                                  # as its create left it
    t = install.target(ctx(), "ngsolve")
    env = t.env

    def seen(run) -> list[tuple[list[str], dict[str, str]]]:
        """Each call the manager took while ``run`` ran — its words and the variables it was handed."""
        before = len(log.read_text().splitlines()) if log.exists() else 0
        run()
        return [(line.split(), handed) for line, handed in
                list(zip(log.read_text().splitlines(), kit.calls_env(log)))[before:]]

    steps = install.plan_steps(t, discard_lock=True)
    confined = {s.id: seen(lambda: install.run_step(t, s, tmp_path / "logs"))
                for s in steps if s.id.split(":")[0] in INSIDE}
    work = tmp_path / "check"
    work.mkdir()
    r = checks.runner(ctx(), "ngsolve", env)
    confined["check"] = seen(lambda: checks.run_check(r, env.checks[0], checks.steps(r, env.checks[:1])[0].argv,
                                                      work))   # as validate runs one
    ran = {i: [(argv, handed) for argv, handed in calls if argv[0] == "run"] for i, calls in confined.items()}
    assert {i.split(":")[0] for i, inside in ran.items() if inside} == {*INSIDE, "check"}  # every kind ran something
    for step_id, inside in ran.items():
        kind = step_id.split(":")[0]
        for argv, handed in inside:
            assert argv[:4] == ["run", "--no-capture-output", "-n", "femkit-ngsolve"], (step_id, argv)
            assert kit.kept(handed) and not kit.leaked(handed), (step_id, kit.leaked(handed))
            assert kind not in OWN or handed["PYTHONPATH"] == str(dirs.checkout()), step_id
            assert kind == "check" or handed["TMPDIR"] == f"{t.prefix}/var/tmp", step_id
    create = next(s for s in steps if s.id == "create")            # the manager's own command, from the same start
    created = [handed for argv, handed in seen(lambda: install.run_step(t, create, tmp_path / "logs"))
               if argv[0] == "create"]
    assert created and all(kit.kept(handed) and not kit.leaked(handed) for handed in created)


def _report(prefix) -> dict:
    """A report in the program's own format: everything inside the prefix, and working."""
    works = {"compiled": True, "ran": True, "error": ""}
    return {"tools": {"cmake": str(prefix / "bin" / "cmake")},
            "compilers": {"c": {"variable": "CC", "value": "cc", "command": str(prefix / "bin" / "cc"),
                                "version": "cc 14.4.0", **works}},
            "mpi": {"c": {"wrapper": "mpicc", "command": str(prefix / "bin" / "mpicc"), **works}},
            "launcher": str(prefix / "bin" / "mpirun")}


BROKEN = {  # what the toolchain check exists to catch
    "a build tool from the host": lambda r: r["tools"].update(cmake="/usr/bin/cmake"),
    "the host's compiler": lambda r: r["compilers"]["c"].update(command="/usr/bin/cc"),
    "a compiler that is not found": lambda r: r["compilers"]["c"].update(command=None),
    "no compiler set": lambda r: r["compilers"]["c"].update(value="", command=None),
    "a program that does not run here": lambda r: r["compilers"]["c"].update(
        ran=False, error="CPU ISA level is lower than required"),
    "a program that does not link": lambda r: r["compilers"]["c"].update(
        compiled=False, ran=False, error="cannot find -lgfortran"),
    "the host's MPI wrapper": lambda r: r["mpi"]["c"].update(command="/usr/bin/mpicc"),
    "an MPI program that does not run on two ranks": lambda r: r["mpi"]["c"].update(
        ran=False, error="orted: not found"),
    "the host's launcher": lambda r: r.update(launcher="/usr/bin/mpirun"),
    "a launcher that is not found": lambda r: r.update(launcher=None),
}


@pytest.mark.parametrize("broken", BROKEN.values(), ids=BROKEN.keys())
def test_the_toolchain_is_not_proven_by_anything_outside_the_prefix_or_a_program_that_does_not_run(tmp_path,
                                                                                                    broken):
    """Fails if a build tool, compiler, MPI wrapper or launcher outside the prefix, or a trivial
    program that does not build or run, passes the toolchain check (envs.md § 3.3)."""
    report = _report(tmp_path)
    assert not toolchain.judge(report, tmp_path).problems
    broken(report)
    assert toolchain.judge(report, tmp_path).problems


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_program_that_cannot_start_is_a_finding_not_a_crash(tmp_path, monkeypatch, language):
    """Fails if a compiler the kernel cannot run, for any language a toolchain may name, or a
    launcher not on the confined PATH, crashes the toolchain program — losing every finding
    already made — instead of being reported as a program that does not build or run
    (envs.md § 4.1, envs.md § 3.3)."""
    from femkit.engines import toolchain as program
    broken = tmp_path / "cc"
    broken.write_text("#!/no/such/interpreter\n")
    builds = tmp_path / "mpiwrapper"                     # an MPI wrapper that builds anything
    builds.write_text("#!/bin/sh\nexit 0\n")
    for script in (broken, builds):
        script.chmod(0o755)
    monkeypatch.setenv("CC", str(broken))
    work = tmp_path / "work"
    work.mkdir()
    report = program.check({"compilers": {language: "CC"}, "mpi": {language: str(builds)},
                            "launcher": [str(tmp_path / "no-such-launcher"), "-np", "2"], "tools": []}, work)
    assert not report["compilers"][language]["compiled"] and report["compilers"][language]["error"]
    mpi = report["mpi"][language]
    assert mpi["compiled"] and not mpi["ran"] and mpi["error"] and report["launcher"] is None

