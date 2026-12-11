"""Planning an install: steps, resume, the saved lock, CMake options (envs.md §§ 3.4, 4)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

import shlex

from tests.kit import apply, ctx, installed, laplace, made, planned, refused, rewrite, run  # noqa: F401 -- a fixture
from femkit.core.errors import PlanStale, Unstated
from femkit.core.operations import Plan
from femkit.envs import layout
from femkit.envs.state import facts

NAME = "ngsolve-cuda"  # the CUDA environment: its ngsolve build is compiled for CUDA


def set_key(key: str, value: list[str]) -> None:
    apply("config.set", key=key, value=value)


def plan(**fields) -> Plan:
    return planned("env.install", names=[NAME], **fields)[1]


def ids(p: Plan) -> list[str]:
    return [s.id.split("/", 1)[1] for s in p.steps]


@pytest.fixture
def cuda():
    set_key("build.cuda_architectures", ["89"])


def test_a_cuda_build_is_refused_until_its_architectures_are_configured(manager):
    """Fails if a CUDA build is planned with no GPU architectures to target, or refused as
    anything but a setting not stated (config.md § 3.1, core.md § 9)."""
    with refused(Unstated, "setting-unset", "build.cuda_architectures"):
        plan()
    set_key("build.cuda_architectures", ["89"])
    assert ids(plan())[0] == "create"


def test_resume_skips_only_the_steps_the_last_install_finished_for_this_fingerprint(manager, cuda, definitions):
    """Fails if a failed install restarts from scratch, skips a step that did not finish, or
    resumes an install made for another fingerprint (envs.md § 2.3)."""
    apply("env.install", names=[NAME])          # created; its lock fails: the stand-in lists no package
    assert [(s.id, s.outcome) for s in run("env.log", name=NAME).steps] == [("create", "done"), ("lock", "failed")]
    resumed = ids(plan())
    assert resumed[0] == "lock" and not {"create", "remove"} & set(resumed)
    file = definitions / "environments" / "ngsolve.toml"                    # its definition changed since
    file.write_text(file.read_text().replace('"curl", "zlib",', '"curl", "zlib", "xz",', 1))
    assert ids(plan())[:2] == ["remove", "create"]


def test_the_saved_lock_is_reused_and_clean_discards_it(manager, cuda):
    """Fails if an install ignores the exact package list saved for its fingerprint, or
    --clean reuses it (envs.md §§ 4.1, 4.3)."""
    lock = layout.lock_file(NAME, facts(ctx(), NAME).install_fingerprint)
    lock.parent.mkdir(parents=True)
    lock.write_text("@EXPLICIT\n")
    create = next(s for s in plan().steps if s.id.endswith("/create"))
    assert str(lock) in create.argv
    clean = plan(clean=True)
    assert "discard-lock" in ids(clean)
    assert str(lock) not in next(s for s in clean.steps if s.id.endswith("/create")).argv


def test_declared_options_reach_cmake_typed_and_rendered(manager, cuda):
    """Fails if a declared option loses its type or placeholder, or the CUDA targets do not
    reach a CUDA build (envs.md § 3.4); or if `{prefix}` is any but the prefix the
    manager lists for the environment — `<prefix of femkit-NAME>` in a plan made before it exists
    (envs.md §§ 3.1, 4.1)."""
    argv = next(s for s in plan().steps if s.id.endswith("/configure:ngsolve")).argv
    assert f"-DNETGEN_DIR:STRING=<prefix of femkit-{NAME}>/lib/cmake/netgen" in argv
    prefix = made(NAME)                                                       # listed by the manager now
    argv = next(s for s in plan().steps if s.id.endswith("/configure:ngsolve")).argv
    assert f"-DNETGEN_DIR:STRING={prefix}/lib/cmake/netgen" in argv
    assert "-DUSE_MPI:BOOL=ON" in argv and "-DUSE_MKL:BOOL=OFF" in argv
    assert "-DCMAKE_CUDA_ARCHITECTURES:STRING=89" in argv
    netgen = next(s for s in plan().steps if s.id.endswith("/configure:netgen")).argv
    assert not any(a.startswith("-DCMAKE_CUDA_ARCHITECTURES") for a in netgen)


def test_a_second_resume_skips_what_every_earlier_attempt_finished(manager_doing, cuda, tmp_path):
    """Fails if a resume forgets the steps an earlier attempt with the same fingerprint
    finished, and restarts from create on a prefix that already holds them — or skips the
    toolchain check, which proves the machine the resume runs on (envs.md § 2.3)."""
    listed = tmp_path / "packages-listed"           # from the second attempt on, the stand-in lists a package
    manager_doing(f'  "list --explicit") [ -e {shlex.quote(str(listed))} ] && '
                  "printf '@EXPLICIT\\nhttps://conda.anaconda.org/conda-forge/linux-64/xz-5.8.1-h0_0.conda\\n' ;;")
    apply("env.install", names=[NAME])              # create done; lock fails
    listed.touch()
    apply("env.install", names=[NAME])              # lock and forbid done; the toolchain fails: nothing runs in the stand-in
    assert [s.id for s in run("env.log", name=NAME).steps if s.outcome == "done"] == ["lock", "forbid"]
    resumed = ids(plan())
    assert resumed[:2] == ["toolchain", "fetch:netgen"] and not {"create", "lock", "forbid"} & set(resumed)


def test_the_cpu_environment_installs_with_no_cuda_target_and_no_cuda_part(manager):
    """Fails if a default environment needs build.cuda_architectures, or plans a build only the
    CUDA environment has or a CUDA compile target: the CPU builds install on any machine
    (envs.md § 3.5)."""
    steps = planned("env.install", names=["ngsolve", "elmer"])[1].steps
    assert steps and not [s for s in steps if "amgx" in s.id]
    assert not [a for s in steps if s.argv for a in s.argv if a.startswith("-DCMAKE_CUDA_ARCHITECTURES")]


def test_a_step_writes_a_path_under_the_home_directory_from_tilde_and_its_command_in_full(manager, cuda, monkeypatch):
    """Fails if a step's line prints a path under the home directory in full, or if its
    command loses the full path a person pastes (api.md § 4.4)."""
    home = Path(os.environ["FEMKIT_HOME"]).parent
    monkeypatch.setenv("HOME", str(home))
    installed(NAME)                                    # where the stand-in keeps it: under the home
    steps = plan(clean=True).steps
    assert not [s.describe for s in steps if f"{home}/" in s.describe]
    assert next(s for s in steps if s.id.endswith("/remove")).describe.startswith(f"remove `femkit-{NAME}`, at `~/")
    assert f"{home}/" in " ".join(next(s for s in steps if s.id.endswith("/configure:ngsolve")).argv)


URL = "https://conda.anaconda.org/conda-forge/linux-64/zstd-1.5.7-hb78ec9c_7.conda#" + "0" * 32


def test_the_saved_lock_is_the_list_every_manager_creates_from():
    """Fails if a manager's own header reaches the saved lock: mamba 2's is not a comment, and its
    create reads it as a constraint and fails (envs.md § 4.1 `lock`: "`@EXPLICIT` and one package URL a
    line, the form every manager's `create --file` reads"). mamba 2.9.0's own header, as measured: the
    field tier's manager on this machine cannot produce it (testing.md § 2.1); conda's own export is
    held there, by tests/field/test_toolchain_on_this_machine.py."""
    from femkit.envs.install import explicit
    listing = f'List of packages in environment: "/p"\n\n{URL}\n'          # mamba 2.9.0's own header
    assert explicit(listing) == f"@EXPLICIT\n{URL}\n"


def test_a_manager_whose_version_does_not_read_leaves_no_manifest(manager_doing, tmp_path):
    """Fails if an install's manifest records a manager version that did not read — the stand-in
    prints none — instead of its step failing, its log saying why (envs.md § 4.3)."""
    from femkit.definitions.catalogue import load_environments
    from femkit.envs import install
    # web's version probe, run in its prefix, answers the definition's own version: a tool's, no manager's
    version = load_environments(ctx().definitions)["web"].version
    manager_doing(f'  "run --no-capture-output") echo {shlex.quote(version)} ;;')
    made("web")                                                     # as its create left it
    t = install.target(ctx(), "web")
    t.lock.parent.mkdir(parents=True)
    t.lock.write_text("@EXPLICIT\n")                               # as its lock step left it
    step = next(s for s in install.plan_steps(t) if s.id == "manifest")
    assert install.run_step(t, step, tmp_path / "logs")[0] == "failed"
    assert not layout.manifest_file(t.prefix).exists()


def test_an_engine_environments_version_is_what_its_declared_command_states(manager_doing, definitions, tmp_path):
    """Fails if the manifest step runs a version command of the engine's code instead of the one
    the environment's definition declares, or reads what it prints by anything but its last line
    where the engine registers no reader of its own: the manifest it writes would not hold the
    pinned version (envs.md § 3.2: "What it states is the last non-empty line it prints")."""
    import json
    from femkit.definitions.catalogue import load_environments
    from femkit.envs import install
    rewrite(definitions / "environments" / "ngsolve.toml",
            'version_command = ["python", "-c", "import ngsolve; print(ngsolve.__version__)"]',
            'version_command = ["the-version"]')
    pinned = load_environments(ctx().definitions)["ngsolve"].version
    manager_doing(f'  "run --no-capture-output") [ "${{@: -1}}" = the-version ] && '   # the declared command alone
                  f'printf "a warning\\n%s\\n" {shlex.quote(pinned)} ;;\n'
                  '  "--version ") echo "conda 26.7.1" ;;')                         # as conda 26.7.1 says its own
    made("ngsolve")                                                 # as its create left it
    t = install.target(ctx(), "ngsolve")
    t.lock.parent.mkdir(parents=True)
    t.lock.write_text("@EXPLICIT\n")
    step = next(s for s in install.plan_steps(t) if s.id == "manifest")
    assert install.run_step(t, step, tmp_path / "logs")[0] == "done"
    assert json.loads(layout.manifest_file(t.prefix).read_text())["version"] == pinned


@pytest.mark.parametrize("name, request_, left", [("web", {"with_dev_tools": True}, "ready"), ("gmsh", {}, "unchecked")],
                         ids=["developer tools", "delivery"])
def test_an_install_that_fails_on_an_installed_environment_offers_its_log(name, request_, left, manager_doing, laplace):
    """Fails if an install whose step fails on an environment already installed — web's developer
    tools' pip, leaving it ready; gmsh's delivery of a package a project adds, before its validate,
    leaving it unchecked — offers anything but `env log` for it, as a failed build does (api.md
    § 2.3: "an install that failed offers its log"; envs.md §§ 3.6, 3.7)."""
    manager_doing('  "run --no-capture-output"|"install "*) exit 1 ;;')
    installed("web", outcomes=[])                                  # web declares no check: ready
    installed("gmsh")                                              # its check not run: unchecked
    with open(laplace / "project.toml", "a", encoding="utf-8") as f:
        f.write('\n[gmsh]\npackages = ["shapely"]\n')             # what gmsh lacks: delivered first
    outcome = apply("env.install", names=[name], **request_)
    assert [(e.status, e.state) for e in outcome.environments] == [("failed", left)]
    assert [(a.call.operation, a.call.request) for a in outcome.next] == [("env.log", {"name": name})]


def test_an_install_that_ended_done_leaves_nothing_to_resume(manager):
    """Fails if an install resumes from one that ended done — its prefix broken since — and
    skips steps over what is no longer there, instead of removing it and installing again
    (envs.md § 2.3)."""
    f = installed("web")                                           # installed, its validate not yet run
    assert apply("env.install", names=["web"]).ok()                # the validate it lacked: the install ends done
    layout.manifest_file(f.prefix).unlink()                        # broken since: incomplete
    assert [s.id.split("/", 1)[1] for s in planned("env.install", names=["web"])[1].steps][:2] == ["remove", "create"]


@pytest.mark.parametrize("since", ["a lock saved", "another attempt ran"])
def test_an_install_refuses_its_plan_when_a_saved_lock_appeared_since(since, manager_doing, cuda, tmp_path):
    """Fails if an install applies after a fact its plan rests on changed meanwhile, instead of
    refusing before any step: a lock saved for its fingerprint, so it would create from what the
    plan did not show; or a resume's steps finished by another attempt, so it would run again what
    the plan said was left (api.md § 3: "When the facts differ from `plan.basis`, it refuses with
    `PlanStale`"; envs.md § 2.3)."""
    listed = tmp_path / "packages-listed"
    manager_doing(f'  "list --explicit") [ -e {shlex.quote(str(listed))} ] && '
                  "printf '@EXPLICIT\\nhttps://conda.anaconda.org/conda-forge/linux-64/xz-5.8.1-h0_0.conda\\n' ;;")
    if since == "another attempt ran":
        apply("env.install", names=[NAME])                         # create done; lock fails
    op, shown, c = planned("env.install", names=[NAME])            # from its constraints, or resumed at its lock
    if since == "a lock saved":
        lock = layout.lock_file(NAME, facts(ctx(), NAME).install_fingerprint)
        lock.parent.mkdir(parents=True)
        lock.write_text("@EXPLICIT\n")                             # another shell's install saved one
    else:
        listed.touch()
        apply("env.install", names=[NAME])                         # another shell: lock and forbid done
    with refused(PlanStale, "basis-changed"):
        op.apply(shown, c)


def test_the_audit_fails_an_environment_whose_module_does_not_import_inside_the_prefix(manager_doing, definitions):
    """Fails if a module the environment provides does not import inside its prefix and the audit
    passes it, so an install ends done that the first program needing the module fails in (envs.md
    § 4.1 `audit`: "every `provides` executable and module is found inside the prefix"). Every
    executable it provides is there — the stand-in's create makes `python` alone — so the module is
    what fails it."""
    rewrite(definitions / "environments" / "web.toml", 'executables = ["python", "node", "npm"]', 'executables = ["python"]')
    manager_doing("  \"list --explicit\") printf '@EXPLICIT\\nhttps://conda.anaconda.org/conda-forge/linux-64/xz-5.8.1-h0_0.conda\\n' ;;",
                  runs=True)                                       # its Python, run in the prefix, has no flask
    apply("env.install", names=["web"])
    assert [(s.id, s.outcome) for s in run("env.log", name="web").steps][-1] == ("audit", "failed")

