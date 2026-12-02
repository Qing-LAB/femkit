"""The developer tools: an environment's opt-in records — test tooling a plain install leaves out —
taken only with `--with-dev-tools`, their presence read off disk, said by `env list` and `doctor`
and never counted against ready (definitions.md § 4.1; envs.md §§ 3.1, 4.1, 4.4, 6; ADR 0030).

Nothing is installed: the stand-in manager records each command and the variables it was handed,
and runs none of them (tests/basic/conftest.py)."""

from __future__ import annotations

import shlex
import subprocess
from pathlib import Path

import pytest

from tests import kit
from tests.kit import apply, ctx, installed, planned, refused, rewrite, run, workstation  # noqa: F401 -- a fixture
from femkit.core.errors import Refused, UsageError
from femkit.core.schema import DefinitionError, validate
from femkit.definitions import catalogue
from femkit.definitions.models import EnvironmentDefinition, ProcessStart
from femkit.envs import fingerprints, layout

WEB = "web"   # the environment the web tier runs in, whose definition declares the developer tools


def steps(**request) -> list[str]:
    """The steps `env install` plans, each by its id within its environment."""
    return [s.id.split("/", 1)[1] for s in planned("env.install", **request)[1].steps]


def holding(prefix: Path, *packages: str) -> None:
    """``prefix`` holding each pip package of ``packages`` as pip leaves one: its `*.dist-info` in the
    prefix's `site-packages`, its name as pip spells the folder."""
    for name in packages:
        (prefix / "lib" / "python3.12" / "site-packages" / f"{name.replace('-', '_')}-1.0.dist-info").mkdir(parents=True)


#: The browser's step, by its words, as `env list` and doctor name it (envs.md § 6).
BROWSER = "python -m playwright install chromium"


def browser(prefix: Path) -> None:
    """``prefix`` holding a browser as Playwright leaves one whole: its folder, of whichever revision,
    marked `INSTALLATION_COMPLETE` (definitions.md § 4.1)."""
    mark = prefix / "share" / "ms-playwright" / "chromium-1255" / "INSTALLATION_COMPLETE"
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.write_text("")


def test_a_plain_install_leaves_the_opt_in_records_out_of_its_solve_and_its_fingerprint(manager):
    """Fails if a plain install of the web environment takes its test tooling — in its create's solve,
    or by a step of its own — if its plan does not name what it leaves out with the flag that puts it
    back, or if an opt-in record enters the install fingerprint, so declaring one would make every
    installed environment `outdated` (definitions.md § 4.1; envs.md §§ 2, 4.1)."""
    plan = planned("env.install", names=[WEB])[1]
    create = next(s for s in plan.steps if s.id == f"{WEB}/create")
    assert not {"playwright", "pytest-playwright"} & set(create.argv)
    assert not [s for s in plan.steps if "dev-tools" in s.id]
    (left,) = [i for i in plan.issues if i.code == "opt-in-left-out"]
    assert "playwright" in left.message and [n.call.request for n in left.next] == \
        [{"names": [WEB], "with_dev_tools": True}]
    c = ctx()
    web, control = catalogue.environments(c)[WEB], catalogue.control(c)
    plain = web.model_copy(update={"packages": web.packages.plain, "steps": []})
    assert web.opted_in and not plain.opted_in
    assert fingerprints.install(web, control, None, "conda") == fingerprints.install(plain, control, None, "conda")


def test_with_dev_tools_a_build_takes_the_tooling_after_its_audit_and_before_its_manifest(manager):
    """Fails if `env install web --with-dev-tools` on an environment not made yet leaves its test tooling
    out, takes it after the manifest — the commit point — or before the audit, installs a pip package by
    anything but the environment's own pip through the manager's `run`, or runs the browser's step by
    other words than its definition's (envs.md § 4.1)."""
    plan = planned("env.install", names=[WEB], with_dev_tools=True)[1]
    ids = [s.id.split("/", 1)[1] for s in plan.steps]
    assert ids.index("audit") < ids.index("dev-tools-pip") < ids.index("dev-tools-step:1") < ids.index("manifest")
    assert not [i for i in plan.issues if i.code == "opt-in-left-out"]
    pip = next(s for s in plan.steps if s.id == f"{WEB}/dev-tools-pip").argv
    assert pip[1:5] == ("run", "--no-capture-output", "-n", "femkit-web") and \
        pip[5:] == (*catalogue.programs(ctx())["pip"].command, "playwright", "pytest-playwright")
    step = next(s for s in plan.steps if s.id == f"{WEB}/dev-tools-step:1").argv
    assert step[5:] == ("python", "-m", "playwright", "install", "chromium")


def test_with_dev_tools_an_installed_environment_takes_only_what_it_lacks_as_it_stands(manager):
    """Fails if `--with-dev-tools` on a ready web environment removes, creates, validates or writes its
    manifest again, or installs a package its prefix already holds; or if, every opt-in package there,
    it does anything at all (envs.md § 4.1: "a `ready` environment asked `install --with-dev-tools` does
    the `dev-tools` task alone, as it stands"; "Nothing absent, the task does nothing")."""
    f = installed(WEB, outcomes=[])                                 # ready: it declares no check
    holding(f.prefix, "playwright")
    plan = planned("env.install", names=[WEB], with_dev_tools=True)[1]
    assert [s.id.split("/", 1)[1] for s in plan.steps] == ["dev-tools-pip", "dev-tools-step:1"]
    assert plan.steps[0].argv[-1] == "pytest-playwright" and "playwright" not in plan.steps[0].argv
    holding(f.prefix, "pytest-playwright")
    browser(f.prefix)
    assert steps(names=[WEB], with_dev_tools=True) == []
    rebuilt = steps(names=[WEB], with_dev_tools=True, clean=True)  # made anew: every item missing from it
    assert rebuilt[:2] == ["discard-lock", "remove"] and \
        rebuilt[-4:] == ["dev-tools-pip", "dev-tools-step:1", "manifest", "validate"]


def test_the_opt_in_pip_install_sets_the_persons_own_pip_settings_aside(manager):
    """Fails if the environment's own pip installs the opt-in packages reading the person's own pip
    settings — their configuration file, an index mirror in it — rather than in pip's own isolated
    mode, as their conda settings are set aside (the person, 2026-12-01: "Ignore both"); or keeps a
    cache, which an isolated pip, ignoring the prefix's cache variable, would keep in their home
    (envs.md § 4.4)."""
    installed(WEB, outcomes=[])                                                   # ready
    (pip,) = [s for s in planned("env.install", names=[WEB], with_dev_tools=True)[1].steps
              if s.id.endswith("/dev-tools-pip")]
    words = list(pip.argv)
    at = words.index("install")
    assert words[at - 2:at] == ["-m", "pip"]
    assert {"--isolated", "--no-cache-dir"} <= set(words[at + 1:])


def test_with_dev_tools_an_environment_declaring_none_is_refused_and_all_takes_each_that_does(manager):
    """Fails if `--with-dev-tools` naming an environment that declares no opt-in record is not refused
    before anything runs, naming those that declare some; or if `--all --with-dev-tools` is refused, or
    gives a default environment, which declares none, anything a plain install would not (envs.md § 4.1)."""
    with refused(UsageError, "no-opt-in", "gmsh") as caught:
        planned("env.install", names=["gmsh", WEB], with_dev_tools=True)
    assert [n.call.request for n in caught.value.next] == [{"names": [WEB], "with_dev_tools": True}]
    apply("config.set", key="launch.mpi", value=["mpirun", "-np", "{ranks}"])   # the engines' toolchains run MPI
    assert steps(all=True, with_dev_tools=True) == steps(all=True)


def test_all_with_dev_tools_says_which_environments_it_takes_none_for(manager):
    """Fails if `--all --with-dev-tools`, whose default environments declare no opt-in record, takes
    nothing and says nothing: its plan names those it takes none for, in the words the refusal of one
    named uses, with the command that takes each environment's that declares some (envs.md § 4.1)."""
    apply("config.set", key="launch.mpi", value=["mpirun", "-np", "{ranks}"])
    (note,) = [i for i in planned("env.install", all=True, with_dev_tools=True)[1].issues if i.code == "no-opt-in"]
    defaults = sorted(n for n, e in catalogue.environments(ctx()).items() if e.default)
    assert note.severity == "info" and all(n in note.message for n in defaults)
    assert [n.call.request for n in note.next] == [{"names": [WEB], "with_dev_tools": True}]
    assert not [i for i in planned("env.install", all=True)[1].issues if i.code == "no-opt-in"]


def test_opt_in_presence_is_read_off_disk_said_with_its_command_and_never_changes_the_state(manager):
    """Fails if whether each opt-in package is in the prefix is not read off disk — pip's `*.dist-info`
    by its normalised name — if `env list` does not say which are absent with `env install web
    --with-dev-tools`, or if an absent one makes the environment less than ready (envs.md §§ 3.1, 6)."""
    f = installed(WEB, outcomes=[])
    listed = run("env.list")
    row = {r.name: r for r in listed.rows}[WEB]
    assert row.state == "ready" and row.opt_in == {"playwright": False, "pytest-playwright": False, BROWSER: False}
    (said,) = [i for i in listed.issues if i.code == "opt-in-absent"]
    assert [n.call.request for n in said.next] == [{"names": [WEB], "with_dev_tools": True}]
    holding(f.prefix, "playwright", "pytest-playwright")            # pytest_playwright-1.0.dist-info
    browser(f.prefix)
    listed = run("env.list")
    assert {r.name: r.opt_in for r in listed.rows}[WEB] == {"playwright": True, "pytest-playwright": True, BROWSER: True}
    assert not [i for i in listed.issues if i.code == "opt-in-absent"]


def test_doctor_says_the_absent_tooling_with_its_reason_and_never_counts_it(manager):
    """Fails if doctor has no `opt-in` row beside an installed environment declaring opt-in packages, if
    the row does not name each absent package with its reason and the command that adds them, or if it
    counts against the machine's readiness (envs.md § 6.1)."""
    installed(WEB, outcomes=[])
    found = run("doctor")
    (row,) = [r for r in found.rows if r.subject == f"{WEB} opt-in"]
    assert not row.ready and not row.counted and row.state == "absent"
    reason = next(r.opt_in for _, r in catalogue.environments(ctx())[WEB].packages.opted if r.name == "pytest-playwright")
    assert f"pytest-playwright ({reason})" in row.detail
    assert [n.call.request for n in row.next] == [{"names": [WEB], "with_dev_tools": True}]
    assert type(found)(rows=[row]).ok()                             # this row alone: the machine is ready


def test_a_browser_step_that_never_finished_is_absent_and_the_flag_runs_it_again(manager):
    """Fails if, every opt-in package in the prefix but the browser's step never finished there — it
    failed, or never ran — `env install web --with-dev-tools` plans nothing, the very command a browser
    test names when it finds no browser; or if doctor and `env list` call the tooling whole then; or
    if, Playwright's mark of a whole browser there too, the flag plans anything (definitions.md § 4.1:
    a step's `leaves`; envs.md §§ 3.1, 4.1, 6.1)."""
    f = installed(WEB, outcomes=[])
    holding(f.prefix, "playwright", "pytest-playwright")
    (f.prefix / "share" / "ms-playwright" / "chromium-1255").mkdir(parents=True)  # a download cut short
    assert steps(names=[WEB], with_dev_tools=True) == ["dev-tools-step:1"]
    (row,) = [r for r in run("doctor").rows if r.subject == f"{WEB} opt-in"]
    assert row.state == "absent" and BROWSER in row.detail and not row.counted
    assert {r.name: r.opt_in for r in run("env.list").rows}[WEB][BROWSER] is False
    browser(f.prefix)
    assert steps(names=[WEB], with_dev_tools=True) == []
    (row,) = [r for r in run("doctor").rows if r.subject == f"{WEB} opt-in"]
    assert row.state == "present"


def test_the_tooling_is_installed_inside_the_prefix_its_step_run_with_its_hook_written_there(manager, tmp_path):
    """Fails if the dev-tools task's pip install or step runs with a temporary folder or a cache outside
    the prefix; if the step does not run with its hook's variable naming the prefix's own
    `share/ms-playwright`, so the browser would land in the person's `~/.cache`; if its hook is not
    written where the manager runs hooks on entering the environment, naming the prefix by the variable
    the activation sets, so it holds whenever the environment is entered; or if the manifest is written
    again (definitions.md § 4.1; envs.md §§ 4.1, 4.4)."""
    f = installed(WEB, outcomes=[])
    manifest = layout.manifest_file(f.prefix).read_bytes()
    outcome = apply("env.install", names=[WEB], with_dev_tools=True)
    assert outcome.ok(), outcome.text()
    calls = list(zip(manager.read_text().splitlines(), kit.calls_env(manager)))
    (pip,) = [env for line, env in calls if " python -m pip install " in line and line.endswith(" playwright pytest-playwright")]
    (browser,) = [env for line, env in calls if line.endswith("python -m playwright install chromium")]
    for env in (pip, browser):
        assert {k: env[k] for k in ("TMPDIR", "PIP_CACHE_DIR", "npm_config_cache")} == {
            "TMPDIR": f"{f.prefix}/var/tmp", "PIP_CACHE_DIR": f"{f.prefix}/var/cache/pip",
            "npm_config_cache": f"{f.prefix}/var/cache/npm"}
        assert (f.prefix / "var" / "tmp").is_dir()
    assert browser["PLAYWRIGHT_BROWSERS_PATH"] == f"{f.prefix}/share/ms-playwright"
    hook = f.prefix / "etc" / "conda" / "activate.d" / "femkit-step-1.sh"
    moved = tmp_path / "moved env"                                  # as an activation of a moved prefix sets it
    sourced = subprocess.run(["bash", "-c", f'. {shlex.quote(str(hook))}; printf %s "$PLAYWRIGHT_BROWSERS_PATH"'],
                             env={"CONDA_PREFIX": str(moved)}, capture_output=True, text=True, check=True)
    assert sourced.stdout == f"{moved}/share/ms-playwright"
    assert layout.manifest_file(f.prefix).read_bytes() == manifest


def test_every_install_step_inside_the_prefix_runs_with_its_folders_there(manager, tmp_path):
    """Fails if a step of an install run inside a prefix — the version command, here — runs with the
    person's temporary folder or caches, not the prefix's own, declared once in process.toml for every
    such step (envs.md § 4.4)."""
    from femkit.envs import install
    f = installed(WEB)
    t = install.target(ctx(), WEB)
    step = next(s for s in install.plan_steps(t) if s.id == "manifest")
    install.run_step(t, step, tmp_path / "logs")
    ran = [env for line, env in zip(manager.read_text().splitlines(), kit.calls_env(manager))
           if line.startswith("run ")]
    assert ran and ran[0]["TMPDIR"] == f"{f.prefix}/var/tmp" and ran[0]["PIP_CACHE_DIR"] == f"{f.prefix}/var/cache/pip"


def test_an_opt_in_conda_package_is_delivered_by_the_managers_install_and_read_from_its_record(manager,
                                                                                               definitions):
    """Fails if an opt-in conda package is solved with a create, is not delivered by the manager's own
    `install` into the prefix as it stands from the declared channels, or is read as absent while
    `conda-meta/` holds its record (definitions.md § 4.1; envs.md §§ 3.1, 4.1)."""
    rewrite(definitions / "environments" / "web.toml", 'conda = ["flask>=3,<4", "nodejs=22.23.5"]',
            'conda = ["flask>=3,<4", "nodejs=22.23.5", { spec = "xvfb-run=1", opt_in = "test tooling: a display" }]')
    built = planned("env.install", names=[WEB], with_dev_tools=True)[1]
    assert not [a for s in built.steps if s.id == f"{WEB}/create" for a in s.argv if a.startswith("xvfb")]
    conda = next(s for s in built.steps if s.id == f"{WEB}/dev-tools-conda").argv
    assert conda[1:3] == ("install", "-y") and conda[-1] == "xvfb-run=1" and "--override-channels" in conda
    f = installed(WEB, outcomes=[])
    outcome = apply("env.install", names=[WEB], with_dev_tools=True)
    assert outcome.ok(), outcome.text()
    (delivered,) = [line for line in manager.read_text().splitlines() if line.startswith("install ")]
    assert delivered.split()[-1] == "xvfb-run=1" and "--override-channels" in delivered.split()
    (f.prefix / "conda-meta" / "xvfb-run-1.0-h0_0.json").write_text("{}")
    assert {r.name: r.opt_in for r in run("env.list").rows}[WEB]["xvfb-run"] is True


def test_an_opt_in_step_leaving_a_hook_is_refused_where_the_manager_kind_declares_no_place_for_one(manager,
                                                                                                   monkeypatch):
    """Fails if, under a manager whose kind declares no folder of activation hooks — mamba's, not
    measured — a step leaving a hook is planned, so its browser would land outside the prefix whenever
    the environment is entered, instead of refused before anything runs (definitions.md § 6)."""
    mamba = manager.parent / "stand-in" / "mamba"
    mamba.symlink_to(manager.parent / "stand-in" / "conda")
    monkeypatch.setenv("FEMKIT_ENV_MANAGER", str(mamba))
    with refused(Refused, "no-hooks", WEB):
        planned("env.install", names=[WEB], with_dev_tools=True)


def test_bootstrap_with_dev_tools_installs_each_environment_declaring_them_with_them(manager, workstation):
    """Fails if `env bootstrap --with-dev-tools` leaves out the web environment, which bootstrap otherwise
    never installs, or installs it without its tooling; or if a plain bootstrap installs it
    (envs.md § 6.2)."""
    given = {"cuda_architectures": ["80"], "mpi": ["mpirun", "-np", "{ranks}"], "no_preamble": True,
             "command": "source activate"}
    plain = planned("env.bootstrap", **given)[1]
    assert f"install:{WEB}" not in [s.id for s in plain.steps]
    plan = planned("env.bootstrap", **given, with_dev_tools=True)[1]
    assert f"install:{WEB}" in [s.id for s in plan.steps]
    assert [s["id"] for s in plan.holds["installs"][WEB]["steps"] if "dev-tools" in s["id"]] == \
        [f"{WEB}/dev-tools-pip", f"{WEB}/dev-tools-step:1"]


@pytest.mark.parametrize("change, at", [
    ({"packages": {"pip": ["requests"]}}, "packages.pip"),
    ({"steps": [{"argv": ["true"]}]}, "steps[0]"),
    ({"steps": [{"argv": ["true"], "hook": {"X": "{home}/x"}, "opt_in": "t"}]}, "steps[0].hook"),
    ({"steps": [{"argv": ["true"], "opt_in": "t"}]}, "steps[0]"),
    ({"steps": [{"argv": ["true"], "leaves": "../done", "opt_in": "t"}]}, "steps[0].leaves"),
], ids=["a pip package not opt-in", "a step not opt-in", "a hook naming more than the prefix",
        "a step leaving nothing to read", "a step leaving a file outside the prefix"])
def test_a_record_a_plain_install_would_take_outside_the_solve_does_not_load(change, at):
    """Fails if an environment loads that lists a pip package not opt-in, or a step not opt-in — what a
    plain install never does: femkit installs nothing with pip and runs no step but test tooling's — a
    hook naming anything but the prefix, or a step without the file inside the prefix it leaves, by
    which whether it ran is read (definitions.md § 4.1)."""
    data = {"version": "1", "version_command": ["true"], "description": "a tool", **change}
    with pytest.raises(DefinitionError) as caught:
        validate(EnvironmentDefinition, data, "tool.toml")
    assert at in [path for path, _ in caught.value.problems], caught.value.problems


@pytest.mark.parametrize("outside", ["/tmp/{prefix}", "{prefix}/../shared", "{prefix}"])
def test_a_step_variable_outside_the_prefix_does_not_load(outside):
    """Fails if process.toml's step variables load naming a folder outside the prefix — elsewhere, out of
    it by `..`, or the prefix itself — which removing the environment would not remove (envs.md § 4.4)."""
    data = {"path": "/usr/bin", "passes": ["HOME"], "removes": [], "function": "BASH_FUNC_{name}%%",
            "step_variables": {"TMPDIR": outside}}
    with pytest.raises(DefinitionError) as caught:
        validate(ProcessStart, data, "process.toml")
    assert "step_variables" in [path for path, _ in caught.value.problems], caught.value.problems
