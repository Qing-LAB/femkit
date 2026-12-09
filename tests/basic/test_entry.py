"""scripts/install-env.sh and its data, the control environment's states, and the `femkit` command
`env bootstrap` writes into it, links from `<bin>` and records the link of (envs.md § 8).

The `manager` fixture (tests/basic/conftest.py) is a stand-in that records each call and keeps
its environments where a manager does, the control environment `femkit` among them; the real
managers run the same forms in the field tier. Every bootstrap here links into a folder of the
test's own, by `--bin` or a home folder of the test's: the link canary watches the person's
(testing.md § 2.2).
"""

from __future__ import annotations

import itertools
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from femkit.core import dirs, locks, text
from femkit.core.errors import UsageError
from tests import kit
from tests.kit import (a_record, apply, hold, installed, laplace, planned, refused, run,
                       workstation)  # noqa: F401 -- laplace, workstation: fixtures
from femkit import registry
from femkit.config import settings
from femkit.core.schema import render
from femkit.definitions.catalogue import (control_digest, control_files, load_catalogue, load_control, load_managers,
                                          load_states)
from femkit.envs import control as control_env
from femkit.envs.control import COMMAND
from femkit.envs.manager import Manager
from femkit.envs.records import CheckOutcome

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "install-env.sh"
GIVEN = {"cuda_architectures": ["80"]}  # nothing measured (basic tier)


def install_env(*args: str, script: Path = SCRIPT) -> subprocess.CompletedProcess:
    """The install script run with ``args``, with no terminal."""
    return subprocess.run(["bash", str(script), *args], capture_output=True, text=True,
                          stdin=subprocess.DEVNULL, timeout=60)


#: How each query of the manager opens: where its environments are, where it keeps them, which of the
#: person's settings it read (envs.md §§ 3.1, 5).
QUERIES = ("env list", "info --json", "config --show-sources")


def calls(log: Path) -> list[list[str]]:
    """Each call that changed or ran something, in order: the manager's queries left out."""
    return [line.split() for line in log.read_text().splitlines() if not line.startswith(QUERIES)] \
        if log.exists() else []


def control() -> Path:
    """Where the stand-in manager keeps the control environment, `femkit` (envs.md § 3.1)."""
    return kit.manager_root() / "envs" / "femkit"


def bin_folder() -> Path:
    """The test's own folder for the `femkit` link, beside its home."""
    return Path(os.environ["FEMKIT_HOME"]).parent / "bin"


def link() -> Path:
    """The link that puts `femkit` on a shell's path, in the test's own `<bin>` (envs.md § 8.3)."""
    return bin_folder() / "femkit"


def record() -> Path:
    """Where `env bootstrap` records the link, beside the `femkit` command in the control prefix (envs.md § 8.3)."""
    return control() / ".femkit" / "control.link"


def declared(*names: str) -> list[list[str]]:
    """The conda kind's commands for the control environment, by its name `femkit`, without the
    executable: `create` assembled as femkit assembles every create — the declared channels — then
    the kind's `from_file` naming control.txt; `remove` as femkit assembles every removal."""
    root = kit.ctx().definitions
    kind = load_managers(root)["conda"]
    m = Manager(Path("/the/conda"), "conda", kind, {})
    out = []
    for name in names:
        if name == "create":
            listed = [render(a, {"file": str(control_files(root)[1])}) for a in kind.from_file]
            out.append(m.create("femkit", load_control(root).channels, listed)[1:])
        else:
            out.append(m.remove("femkit", load_control(root).channels)[1:])
    return out


def forwarded(call: list[str]) -> list[str]:
    """The femkit arguments of the control environment's `python -I <checkout>/femkit/__main__.py
    env ...` (only the stand-in control's python writes a `python` line) — the `femkit` command's
    own form, isolated, so the folder the script runs in is never on Python's import path
    (envs.md § 8.2)."""
    assert call[:4] == ["python", "-I", str(REPO / "femkit" / "__main__.py"), "env"]
    return call[4:]


def make_outdated(prefix: Path) -> None:
    (prefix / "conda-meta").mkdir(parents=True)
    (prefix / "bin").mkdir()
    (prefix / "bin" / "python").write_text("#!/bin/sh\n")
    (prefix / "bin" / "python").chmod(0o755)
    (prefix / ".femkit").mkdir()
    (prefix / ".femkit" / "control.sha256").write_text("not the hash of channels.txt and control.txt\n")


LAUNCHER = Path("bin") / "femkit"   # in the control prefix: the `femkit` command, which `<bin>/femkit` links


def commanded(prefix: Path, checkout: Path | None = REPO, linked: bool | str = True) -> None:
    """The control prefix given a `femkit` command naming ``checkout``'s, as `env bootstrap` writes
    one there — by the one filler, handing femkit the manager this test names — or none, and
    `<bin>/femkit` linking it with the record naming it, or neither; or, ``linked`` `"record only"`
    or `"link only"`, one without the other."""
    if link().is_symlink():
        link().unlink()
    if checkout is not None:
        (prefix / LAUNCHER).parent.mkdir(parents=True, exist_ok=True)
        (prefix / LAUNCHER).write_text(control_env.launcher_text(kit.ctx(), checkout, prefix / "bin" / "python",
                                                                 os.environ["FEMKIT_ENV_MANAGER"]))
        (prefix / LAUNCHER).chmod(0o755)
    if linked in (True, "link only"):
        link().parent.mkdir(parents=True, exist_ok=True)
        link().symlink_to(prefix / LAUNCHER)
    if linked in (True, "record only"):
        (prefix / ".femkit").mkdir(parents=True, exist_ok=True)
        (prefix / ".femkit" / "control.link").write_text(f"{link()}\n")


def stand(prefix: Path, environment: bool, python: int | None, stamp: str | None, command: Path | None = REPO,
          linked: bool | str = True) -> None:
    """The control prefix made to stand so: with or without conda-meta/ — without it, no environment
    the manager lists — a bin/python of this mode or none, a stamp — the one channels.txt and
    control.txt hash to, or another — and its `femkit` command and link as `commanded` gives them."""
    if prefix.exists():
        shutil.rmtree(prefix)
    prefix.mkdir(parents=True)
    if environment:
        (prefix / "conda-meta").mkdir()
    if python is not None:
        (prefix / "bin").mkdir()
        (prefix / "bin" / "python").write_text("#!/bin/sh\n")
        (prefix / "bin" / "python").chmod(python)
    if stamp is not None:
        (prefix / ".femkit").mkdir()
        own = control_digest(kit.ctx().definitions)
        (prefix / ".femkit" / "control.sha256").write_text(own if stamp == "its own" else stamp)
    commanded(prefix, command, linked)


def control_row():
    return next(r for r in run("doctor").rows if r.subject == "control environment")


def detail(state: str, at: Path | None = None) -> str:
    """Doctor's detail of the control environment in ``state``: that state's own sentence in
    femkit/data/states/control.toml, then where the link lies, as its record names ``at`` (envs.md § 7.2)."""
    said = load_states(kit.ctx().definitions)["control"].states[state]
    return f"{said}; its link: {text.path(at)}" if at else said


# ------------------------------------------------------------------ the install script (envs.md § 8)

def test_bootstrap_creates_control_by_its_name_where_the_manager_keeps_it_and_forwards_to_python(manager):
    """Fails if the script makes the control environment at a prefix of its own rather than by its
    name, `femkit`, where the manager keeps environments — so the manager would not list it, and
    femkit, asking the manager, would not find it — the script's create differs from the conda
    kind's, the stamp is not written, or a verb is not forwarded to `env` on the control
    environment's Python (envs.md §§ 3.1, 8.2)."""
    assert install_env("bootstrap", "--yes").returncode == 0
    assert calls(manager)[0] == declared("create")[0] and calls(manager)[0][:4] == ["create", "-y", "-n", "femkit"]
    assert (control() / ".femkit" / "control.sha256").read_text().strip() == control_digest(kit.ctx().definitions)
    assert forwarded(calls(manager)[1]) == ["bootstrap", "--yes"]
    assert install_env("install", "ngsolve", "--bin", "/any/folder", "--yes").returncode == 0  # the stamp made it current
    assert forwarded(calls(manager)[-1]) == ["install", "ngsolve", "--bin", "/any/folder", "--yes"]


def test_the_script_judges_the_first_three_rules_as_the_control_table_gives_them(manager):
    """Fails if the install script, which runs before femkit can, refuses a verb where
    femkit/data/states/control.toml — the rules doctor reads the control environment by — gives none
    of its first three states, absent, broken or outdated, or forwards it where it gives one; if its
    refusal names another state, or another next step than that state's row; or if these ways leave
    one of the three unseen (envs.md §§ 2.4, 8.2)."""
    prefix, seen = control(), set()
    first = [rule.state for rule in load_states(kit.ctx().definitions)["control"].rules][:3]
    ways = [None, *itertools.product((False, True), (None, 0o644, 0o755), (None, "another hash\n", "its own"))]
    for way in ways:
        if way is not None:
            stand(prefix, *way)
        row = control_row()
        ran = install_env("list", "--yes")
        lines = ran.stderr.splitlines()
        if row.state in first:
            listed = (prefix / "conda-meta").is_dir()                     # what the manager lists
            said = f"[femkit] refused: the control environment femkit is {row.state}" + (f": {prefix}" if listed else "")
            assert ran.returncode == 2 and said in lines, (way, row.state, ran.stderr)
            assert lines[lines.index("next -- instead:") + 1:] == [f"    {n}" for n in row.next], (way, ran.stderr)
        else:
            assert ran.returncode == 0 and "refused" not in ran.stderr, (way, row.state, ran.stderr)
        seen.add(row.state)
    assert set(first) < seen, seen


def test_plain_bootstrap_rebuilds_an_outdated_or_broken_control(manager):
    """Fails if a changed control.txt or a broken control environment is not rebuilt by
    plain `bootstrap`: the repair must never need --clean, which also rebuilds every engine
    environment (envs.md § 8.2)."""
    make_outdated(control())
    assert install_env("bootstrap", "--yes").returncode == 0
    assert calls(manager)[:2] == declared("remove", "create")

    manager.unlink()
    (control() / ".femkit" / "control.sha256").unlink()  # broken: no stamp
    assert install_env("bootstrap", "--yes").returncode == 0
    assert calls(manager)[:2] == declared("remove", "create")
    assert forwarded(calls(manager)[2]) == ["bootstrap", "--yes"]


def test_nothing_is_created_without_consent_or_on_a_dry_run(manager):
    """Fails if the script creates without a terminal and without --yes, or creates the
    control environment to answer --dry-run (envs.md § 8.2)."""
    assert install_env("bootstrap").returncode == 2
    assert install_env("bootstrap", "--dry-run").returncode == 2
    assert calls(manager) == [] and not control().exists()


@pytest.mark.parametrize("how", ["default", "empty", "tilde"])
def test_the_script_takes_the_control_lock_in_femkits_home(manager, monkeypatch, tmp_path, how):
    """Fails if the script takes the control environment's lock in another home than femkit's —
    so it would rebuild the control environment under a femkit running from it — when the home is
    the default under the home folder, `FEMKIT_HOME` is empty, or holds `~` (config.md § 2;
    envs.md § 8.2)."""
    prefix = control()                                          # the test's own, before its home moves
    monkeypatch.setenv("HOME", str(tmp_path / "account"))
    if how == "default":
        monkeypatch.delenv("FEMKIT_HOME")
    elif how == "empty":
        monkeypatch.setenv("FEMKIT_HOME", "")
    else:
        monkeypatch.setenv("FEMKIT_HOME", "~/femkit-home")
    make_outdated(prefix)
    holder = hold(dirs.CONTROL, "shared")                      # femkit runs from it, in the home femkit reads
    try:
        ran = install_env("bootstrap", "--yes")
    finally:
        holder.stdin.close()
        holder.wait(timeout=30)
    assert ran.returncode == 2 and calls(manager) == [], ran.stderr   # held in the same home: never removed
    assert install_env("bootstrap", "--yes").returncode == 0 and calls(manager)[:2] == declared("remove", "create")


def test_a_relative_home_is_refused_before_a_rebuild(manager, monkeypatch):
    """Fails if the script takes the control environment's lock in a home read from where the
    command runs, so two folders would hold two locks and a rebuild would go on under a femkit
    running from it (config.md § 2)."""
    make_outdated(control())
    monkeypatch.setenv("FEMKIT_HOME", "relative/home")
    ran = install_env("bootstrap", "--yes")
    assert ran.returncode == 2 and calls(manager) == [] and "femkit's home must be an absolute path" in ran.stderr
    with refused(UsageError, "not-absolute", "FEMKIT_HOME"):
        dirs.home()


def make_current(manager: Path) -> None:
    assert install_env("bootstrap", "--yes").returncode == 0
    manager.unlink()


def test_on_a_current_control_bootstrap_only_forwards_and_looking_never_rebuilds(manager):
    """Fails if bootstrap rebuilds a current control environment unasked, or
    `bootstrap --clean --dry-run` removes anything instead of only forwarding the look
    (envs.md § 8.2)."""
    make_current(manager)
    assert install_env("bootstrap", "--yes").returncode == 0
    assert [forwarded(c) for c in calls(manager)] == [["bootstrap", "--yes"]]
    manager.unlink()
    assert install_env("bootstrap", "--clean", "--dry-run").returncode == 0
    assert [forwarded(c) for c in calls(manager)] == [["bootstrap", "--clean", "--dry-run"]]


def test_a_verb_that_changes_nothing_needs_no_confirmation(manager):
    """Fails if a read-only verb is refused for want of a terminal to confirm the manager on,
    while a verb that installs still asks (envs.md § 8.1)."""
    make_current(manager)
    assert install_env("list").returncode == 0
    assert [forwarded(c) for c in calls(manager)] == [["list"]]
    assert install_env("install", "ngsolve").returncode == 2
    assert len(calls(manager)) == 1


@pytest.mark.parametrize("yes", [False, True], ids=["no terminal", "--yes"])
def test_a_named_manager_femkit_has_no_kind_for_is_listed_and_never_replaced_silently(manager, monkeypatch, yes):
    """Fails if the script drives a manager `FEMKIT_ENV_MANAGER` names that femkit has no kind file
    for — it would build the control environment with one manager's syntax and Python would then
    refuse it — or puts the one it can drive in its place unasked, or leaves it unlisted, its reason
    unsaid (envs.md § 8.1)."""
    other = manager.parent / "no-kind" / "micromamba"
    other.parent.mkdir()
    other.write_text((manager.parent / "stand-in" / "conda").read_text())  # the same stand-in, renamed
    other.chmod(0o755)
    monkeypatch.setenv("FEMKIT_ENV_MANAGER", str(other))
    monkeypatch.setenv("PATH", f"{manager.parent / 'stand-in'}:/usr/bin:/bin")   # one it can drive, in reach
    ran = install_env("bootstrap", *(("--yes",) if yes else ()))
    listed = [line.split() for line in ran.stderr.splitlines() if str(other) in line.split()]
    assert ran.returncode == 2 and calls(manager) == [] and not control().exists()
    assert listed and listed[0][0] == "-" and "no kind for micromamba" in " ".join(listed[0]), ran.stderr
    assert "FEMKIT_ENV_MANAGER names micromamba, which femkit has no kind for" in ran.stderr


def test_the_manager_on_path_wins_over_a_leftover_conda_exe(manager, monkeypatch, tmp_path):
    """Fails if MAMBA_EXE/CONDA_EXE are looked at before PATH (envs.md § 8.1): a variable
    left by an old `conda init` would beat the manager loaded in this shell."""
    stale = tmp_path / "old-install" / "conda"
    stale.parent.mkdir()
    marker = tmp_path / "stale-was-used"
    stale.write_text(f"#!/bin/sh\ntouch {marker}\nexit 97\n")
    stale.chmod(0o755)
    on_path = manager.parent / "stand-in"
    monkeypatch.delenv("FEMKIT_ENV_MANAGER")
    monkeypatch.setenv("CONDA_EXE", str(stale))
    monkeypatch.setenv("PATH", f"{on_path}:/usr/bin:/bin")
    assert install_env("bootstrap", "--yes").returncode == 0
    assert not marker.exists() and calls(manager)[0] == declared("create")[0]


def test_a_manager_named_without_a_path_is_found_on_path(manager, monkeypatch):
    """Fails if FEMKIT_ENV_MANAGER=conda, a name rather than a path, is refused instead of
    being looked up on PATH and used by its full path (envs.md § 8.1)."""
    on_path = manager.parent / "stand-in"
    monkeypatch.setenv("FEMKIT_ENV_MANAGER", "conda")
    monkeypatch.setenv("PATH", f"{on_path}:/usr/bin:/bin")
    out = install_env("bootstrap", "--yes")
    assert out.returncode == 0 and f"package manager: {on_path / 'conda'}   # found by FEMKIT_ENV_MANAGER" in out.stderr
    assert calls(manager)[0] == declared("create")[0]


def test_control_is_created_and_removed_with_the_chosen_managers_own_commands(manager, monkeypatch):
    """Fails if the script spells conda's commands whatever the manager: mamba 2 refuses conda's
    --no-default-packages, so its control environment would never be created (envs.md § 3.8)."""
    mamba = manager.parent / "stand-in" / "mamba"
    mamba.write_text((manager.parent / "stand-in" / "conda").read_text())  # the same stand-in, as mamba
    mamba.chmod(0o755)
    monkeypatch.setenv("FEMKIT_ENV_MANAGER", str(mamba))
    kind = load_managers(kit.ctx().definitions)["mamba"]
    create = [render(a, {"exe": "", "name": "femkit"}) for a in kind.create[1:]]
    create += [render(a, {"channel": c}) for c in load_control(kit.ctx().definitions).channels for a in kind.channel]
    create += [render(a, {"file": str(control_files(kit.ctx().definitions)[1])}) for a in kind.from_file]
    assert install_env("bootstrap", "--yes").returncode == 0
    assert calls(manager)[0] == create
    (control() / ".femkit" / "control.sha256").write_text("outdated\n")
    assert install_env("bootstrap", "--yes").returncode == 0
    assert [render(a, {"exe": "", "name": "femkit"}) for a in kind.remove[1:]] in calls(manager)


@pytest.mark.parametrize("held", ["shared", "alone"])
def test_the_control_environment_is_never_rebuilt_while_femkit_runs_from_it(manager, held):
    """Fails if the install script removes the control environment while another process uses
    it — holding its lock, `control`, shared, as a running web server's supervisor does, or alone —
    or if its refusal does not name the lock's file and `femkit serve status`, which shows the
    servers (envs.md § 8.2; core.md § 5: "a second is refused, never queued")."""
    make_outdated(control())
    holder = hold(dirs.CONTROL, held)
    try:
        ran = install_env("bootstrap", "--yes")
    finally:
        holder.stdin.close()
        holder.wait(timeout=30)
    lines = ran.stderr.splitlines()
    assert ran.returncode == 2 and calls(manager) == [], ran.stderr     # nothing removed, nothing run
    assert str(locks.lock_path(dirs.CONTROL)) in ran.stderr
    assert lines[lines.index("next -- instead:") + 1] == "    femkit serve status"
    assert install_env("bootstrap", "--yes").returncode == 0           # once it has ended
    assert calls(manager)[:2] == declared("remove", "create")


def test_no_manager_femkit_can_drive_says_where_a_cluster_loads_one(manager, monkeypatch, tmp_path):
    """Fails if the script, finding no manager of a kind femkit has, refuses without saying that on
    a cluster the manager's module is loaded in this shell first (envs.md § 8.1)."""
    other = tmp_path / "only" / "micromamba"
    other.parent.mkdir()
    other.write_text("#!/bin/sh\nexit 97\n")
    other.chmod(0o755)
    monkeypatch.delenv("FEMKIT_ENV_MANAGER")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))       # no usual install root holds one
    for variable in ("MAMBA_EXE", "CONDA_EXE", "CONDA_PREFIX"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("PATH", f"{other.parent}:/usr/bin:/bin")
    ran = install_env("bootstrap", "--yes")
    assert ran.returncode == 2 and "on a cluster, load the manager's module in this shell first" in ran.stderr


def test_help_before_control_exists_is_the_scripts_own_and_creates_nothing(manager):
    """Fails if `bootstrap --help` on a fresh machine refuses, or creates control to
    answer (envs.md § 8.2)."""
    assert install_env("bootstrap", "--help").returncode == 0
    assert calls(manager) == [] and not control().exists()


def test_the_scripts_manager_commands_start_clean_as_the_declared_start_and_the_person_set_it_up(
        manager, monkeypatch):
    """Fails if the install script's create, removal or listing of the manager's environments sees
    another active environment, outside Python, injected libraries or an outside toolchain, any
    `PATH` but the system's, or runs anywhere but as the person set the manager up — their home,
    their `.condarc`, their package cache, a proxy — reading the clean start otherwise than
    process.toml declares it, as femkit does (envs.md §§ 5, 8)."""
    kit.polluted(monkeypatch)
    monkeypatch.setenv("PATH", f"/outside/env/bin:{manager.parent / 'stand-in'}:/usr/bin:/bin")
    assert install_env("bootstrap", "--yes").returncode == 0
    (control() / ".femkit" / "control.sha256").write_text("outdated\n")
    assert install_env("bootstrap", "--yes").returncode == 0       # removed, and created again
    handed = [e for e, line in zip(kit.calls_env(manager), manager.read_text().splitlines())
              if not line.startswith("python ")]
    assert len(handed) >= 5                                         # listings, a create, a removal, a create
    for env in handed:
        assert kit.kept(env) and not kit.leaked(env), kit.leaked(env)
        assert env["PATH"] == "/usr/bin:/bin" and env["PYTHONNOUSERSITE"] == "1"


def test_the_control_python_is_run_isolated(manager, tmp_path, monkeypatch):
    """Fails if the script's forward runs femkit otherwise than isolated (`-I`) — the person's own
    PYTHONPATH or user site-packages would reach it, and femkit would import what they installed for
    themselves instead of its own control environment's packages (envs.md § 8.2: the `femkit`
    command's form)."""
    persons = str(tmp_path / "the-persons-packages")
    monkeypatch.setenv("PYTHONPATH", persons)
    monkeypatch.delenv("PYTHONNOUSERSITE", raising=False)
    assert install_env("bootstrap", "--yes").returncode == 0
    assert "-I" in calls(manager)[-1]


def test_the_scripts_clean_start_passes_what_a_job_of_each_scheduler_kind_sees(manager, monkeypatch):
    """Fails if the install script's own manager commands start from another clean start than
    femkit's — leaving out what a job of a scheduler kind sees, its job variables and the shell
    functions it declares, or keeping one no kind declares (envs.md §§ 5.1, 8: the clean start's
    lines in the script's data, written by `envs/start.py`). Its forward to femkit keeps the shell
    as the `femkit` command does, which that command's own test holds."""
    monkeypatch.setenv("SLURM_JOB_ID", "77")
    kit.polluted(monkeypatch)
    monkeypatch.setenv("PATH", f"{manager.parent / 'stand-in'}:/usr/bin:/bin")
    assert install_env("bootstrap", "--yes").returncode == 0
    handed = kit.calls_env(manager)
    assert len(handed) >= 2                                           # the listing and the create
    for env in handed:
        assert env.get("SLURM_JOB_ID") == "77" and kit.kept(env) and not kit.leaked(env), kit.leaked(env)


def test_the_control_environment_is_the_one_the_manager_names_femkit(manager):
    """Fails if the install script takes for the control environment a listed folder the manager
    does not name `femkit` — one made by its path elsewhere, whose last step only happens to be the
    name — instead of making the control environment by its name (envs.md §§ 3.1, 8.2)."""
    elsewhere = kit.manager_root() / "elsewhere" / "femkit"
    make_outdated(elsewhere)
    (elsewhere / ".femkit" / "control.sha256").write_text(control_digest(kit.ctx().definitions))
    ran = install_env("bootstrap", "--yes")
    assert ran.returncode == 0 and "control environment femkit: absent" in ran.stderr, ran.stderr
    assert calls(manager)[0] == declared("create")[0] and control().is_dir()


def test_the_control_environment_is_found_on_the_row_the_manager_marks_active(manager):
    """Fails if the install script reads the control environment's prefix from its row of the
    manager's plain listing by another word than the last — conda marks the active environment's row
    with `*` between its name and its prefix — so with femkit's environment active the script would
    not find it, or would make it again; or if the script's line for its state says another state than
    one of the three it judges, where all three rules pass (envs.md §§ 2.4, 8.2)."""
    assert install_env("bootstrap", "--yes").returncode == 0
    manager.unlink()
    (kit.manager_root() / "active").write_text(str(control()))
    listed = subprocess.run([os.environ["FEMKIT_ENV_MANAGER"], "env", "list"], capture_output=True, text=True,
                            timeout=60)
    assert ["femkit", "*", str(control())] in [line.split() for line in listed.stdout.splitlines()], listed.stdout
    manager.unlink()
    ran = install_env("bootstrap", "--yes")
    assert ran.returncode == 0 and [forwarded(c) for c in calls(manager)] == [["bootstrap", "--yes"]], ran.stderr
    assert f"[femkit] control environment femkit: {control()}" in ran.stderr.splitlines(), ran.stderr


def test_two_environments_the_manager_names_femkit_are_refused_naming_both(manager):
    """Fails if the install script, where the manager lists two environments named `femkit` — one in
    each folder where it keeps environments — takes either for the control environment, or refuses
    without naming both (envs.md § 8.2: "Two such rows are refused, naming both")."""
    both = [kit.manager_root() / folder / "femkit" for folder in ("envs", "second")]
    for prefix in both:
        (prefix / "conda-meta").mkdir(parents=True)
    ran = install_env("bootstrap", "--yes")
    (said,) = [line for line in ran.stderr.splitlines() if line.startswith("[femkit] refused:")]
    assert ran.returncode == 2 and calls(manager) == [], ran.stderr
    assert "two environments named femkit" in said and all(str(p) in said for p in both), said


def test_a_line_that_repeats_the_persons_command_pastes_it_as_typed(manager):
    """Fails if a line the install script prints that repeats the person's own command — the one that
    adds `--yes` where there is no terminal, and the one that recreates the control environment
    should its rebuild fail — gives an argument holding a space back as two words, or leaves out what
    the person typed (envs.md § 8.2: "Only a line that repeats the person's own command does")."""
    typed = ["bootstrap", "--activation", "source activate", "--with-dev-tools"]
    ran = install_env(*typed)                                         # no terminal to choose the manager on
    lines = ran.stderr.splitlines()
    assert ran.returncode == 2 and calls(manager) == []
    assert shlex.split(lines[lines.index("next -- instead:") + 1]) == ["bash", str(SCRIPT), *typed, "--yes"]
    make_outdated(control())
    ran = install_env(*typed, "--yes")
    lines = ran.stderr.splitlines()
    again = next(i for i, line in enumerate(lines) if line.endswith("if the create after the removal fails, run:"))
    assert shlex.split(lines[again + 1]) == ["bash", str(SCRIPT), *typed, "--yes"], ran.stderr


def test_a_rebuilt_control_environment_keeps_the_record_of_its_link(manager):
    """Fails if a rebuild — which removes the control prefix, the record with it — leaves the new
    prefix without the record of where `env bootstrap` linked the `femkit` command, so the next
    bootstrap would link it in its default folder rather than where it was (envs.md § 8.2)."""
    assert install_env("bootstrap", "--yes").returncode == 0
    commanded(control())                                            # linked, as bootstrap leaves it
    (control() / ".femkit" / "control.sha256").write_text("outdated\n")
    assert install_env("bootstrap", "--yes").returncode == 0
    assert calls(manager)[-3:-1] == declared("remove", "create")
    assert record().read_text() == f"{link()}\n"


def test_the_install_scripts_data_is_what_femkits_declarations_give_now():
    """Fails if scripts/install-env-data.sh, which the install script reads in place of femkit's
    declarations, differs from what they give now — a kind's command, a verb's effect, the clean
    start changed, and the file not written again (envs.md § 8: "a basic test fails when it is not
    what the declarations give now")."""
    registry.operations()                    # femkit's start: the verbs it reads handed first, as `schema docs` has them
    assert (REPO / control_env.SCRIPT_DATA).read_text() == control_env.script_data(kit.ctx()), \
        f"{control_env.SCRIPT_DATA} is stale: run `femkit schema docs`"


# ------------------------------------------------------------------ the `femkit` command and its link (envs.md § 8.3)

#: The script's bootstrap, by the script's absolute path in this checkout, so it pastes from any folder (envs.md § 8).
BOOTSTRAP = [f"bash {shlex.quote(str(SCRIPT))} bootstrap"]


def linked_part(outcome) -> tuple[str, str]:
    """How bootstrap's `femkit` command part ended, and what it says."""
    (row,) = [r for r in outcome.rows if r.part == COMMAND]
    return row.status, row.detail


def test_bootstrap_writes_the_femkit_command_links_it_and_refuses_a_file_of_the_persons(manager):
    """Fails if `env bootstrap` leaves a control environment without its `femkit` command, writes
    one that cannot be run or differs from femkit/data/launcher.sh filled for this checkout, the
    control environment's own Python and the manager it was handed — as doctor fills it — does not
    link it from `<bin>` or record the link beside it, writes it again where it is current, or
    replaces a file of the person's at the link; or if doctor calls a control environment ready
    while that command is missing, or names anything but the script's bootstrap for it (envs.md
    §§ 2.4, 7.2, 8.3)."""
    stand(control(), True, 0o755, "its own", command=None, linked=False)   # made, its command not yet written
    row = control_row()
    assert (row.state, row.detail, row.ready, [n.command for n in row.next]) == (
        "unlinked", detail("unlinked"), False, BOOTSTRAP)
    assert linked_part(apply("env.bootstrap", **GIVEN, bin=str(bin_folder())))[0] == "done"
    written = control() / LAUNCHER
    assert os.access(written, os.X_OK) and os.readlink(link()) == str(written)
    assert written.read_text() == control_env.launcher_text(kit.ctx(), REPO, control() / "bin" / "python",
                                                            os.environ["FEMKIT_ENV_MANAGER"])
    assert record().read_text() == f"{link()}\n"
    row = control_row()
    assert (row.state, row.detail, row.ready, row.next) == ("current", detail("current", link()), True, [])
    before = written.stat().st_mtime_ns
    assert linked_part(apply("env.bootstrap", **GIVEN))[0] == "left alone"     # no --bin: where it linked last
    assert written.stat().st_mtime_ns == before
    link().unlink()
    link().write_text("a file of the person's\n")                              # never replaced
    plan = planned("env.bootstrap", **GIVEN)[1]
    (refusal,) = [i for i in plan.issues if i.code == "not-a-link"]
    assert [(n.command, n.note) for n in refusal.next] == [
        (f"mv {shlex.quote(str(link()))} {shlex.quote(str(link()))}.yours", "then run bootstrap again")]
    status, said = linked_part(apply("env.bootstrap", **GIVEN))
    assert status == "refused" and text.path(link()) in said
    assert link().read_text() == "a file of the person's\n" and control_row().state == "unlinked"


def test_bootstrap_moves_the_link_where_bin_says_and_removes_only_its_own(manager, tmp_path):
    """Fails if a `--bin` naming another folder leaves the old link behind, removes one there that
    no longer links the command, or does not record the new place — the one home doctor and the
    next bootstrap read it from (envs.md §§ 7.2, 8.3)."""
    stand(control(), True, 0o755, "its own", command=None, linked=False)
    first, second, third = tmp_path / "first", tmp_path / "second", tmp_path / "third"
    launcher = str(control() / LAUNCHER)
    apply("env.bootstrap", **GIVEN, bin=str(first))
    assert os.readlink(first / "femkit") == launcher and record().read_text() == f"{first / 'femkit'}\n"
    apply("env.bootstrap", **GIVEN, bin=str(second))                       # moved: the old link removed
    assert not (first / "femkit").is_symlink() and os.readlink(second / "femkit") == launcher
    assert record().read_text() == f"{second / 'femkit'}\n"
    row = control_row()
    assert (row.state, row.detail) == ("current", detail("current", second / "femkit"))
    (second / "femkit").unlink()
    (second / "femkit").symlink_to(tmp_path / "a-command-of-the-persons")   # no longer femkit's
    apply("env.bootstrap", **GIVEN, bin=str(third))
    assert os.readlink(second / "femkit") == str(tmp_path / "a-command-of-the-persons")
    assert os.readlink(third / "femkit") == launcher and record().read_text() == f"{third / 'femkit'}\n"


def test_with_no_bin_and_no_record_bootstrap_links_in_its_default(manager, tmp_path, monkeypatch):
    """Fails if bootstrap, given no `--bin` and finding no record, links `femkit` anywhere but its
    default under the home folder, `~/.local/bin` — the folder the link canary watches where the
    person's control environment records none (envs.md § 8.3; testing.md § 2.2)."""
    account = tmp_path / "account"
    monkeypatch.setenv("HOME", str(account))
    stand(control(), True, 0o755, "its own", command=None, linked=False)
    apply("env.bootstrap", **GIVEN)
    default = account / kit.LINK_DEFAULT / "femkit"
    assert os.readlink(default) == str(control() / LAUNCHER) and record().read_text() == f"{default}\n"


def test_bootstrap_says_the_line_that_puts_the_links_folder_on_path_where_this_shell_lacks_it(manager, monkeypatch):
    """Fails if bootstrap, where the folder it links `femkit` from is not on this shell's PATH, does
    not say the one line that puts the folder there, for the person's ~/.bashrc — or says it where
    the folder is there (envs.md § 8.3)."""
    stand(control(), True, 0o755, "its own", command=None, linked=False)

    def said() -> list[str]:
        plan = planned("env.bootstrap", **GIVEN, bin=str(bin_folder()))[1]
        return [n.command for i in plan.issues if i.code == "not-on-path" for n in i.next]

    assert said() == [f'export PATH={shlex.quote(str(bin_folder()))}:"$PATH"']
    monkeypatch.setenv("PATH", f"{bin_folder()}{os.pathsep}{os.environ['PATH']}")
    assert said() == []


def test_bootstrap_ends_with_the_lines_that_enter_femkit_only_where_femkit_is_not_on_the_path(manager, monkeypatch):
    """Fails if bootstrap ends with the lines that enter femkit's control environment where the
    `femkit` it linked is on this shell's path — a second way in beside the command — or ends
    without them where it is not, so the person has no way in (envs.md § 7.3, the person,
    2026-12-09)."""
    stand(control(), True, 0o755, "its own", command=None, linked=False)
    entry = apply("env.bootstrap", **GIVEN, bin=str(bin_folder())).entry
    assert entry and entry[-1].call.operation == "doctor"
    monkeypatch.setenv("PATH", f"{bin_folder()}{os.pathsep}{os.environ['PATH']}")
    assert apply("env.bootstrap", **GIVEN).entry == []


def test_a_relative_bin_is_refused_before_anything_is_made(manager):
    """Fails if `--bin` naming a relative folder is taken from where bootstrap runs, so the link
    would land wherever it was typed (envs.md § 8.3; config.md § 2)."""
    stand(control(), True, 0o755, "its own", command=None, linked=False)
    with refused(UsageError, "invalid-request"):
        planned("env.bootstrap", **GIVEN, bin="relative/bin")
    assert not (control() / LAUNCHER).exists()


def test_a_shell_naming_another_manager_still_reads_the_femkit_command_as_written(manager, tmp_path, monkeypatch):
    """Fails if doctor reads the `femkit` command bootstrap wrote, handing femkit the manager it was
    handed, as missing or another checkout's once the shell names another manager in
    `FEMKIT_ENV_MANAGER` — as the manual says a person may (envs.md § 8.1; manual chapter 1) — or
    reads a command written from another checkout as this one's whatever manager it names."""
    stand(control(), True, 0o755, "its own", REPO)
    other = tmp_path / "another" / "conda"
    other.parent.mkdir()
    shutil.copy2(os.environ["FEMKIT_ENV_MANAGER"], other)
    monkeypatch.setenv("FEMKIT_ENV_MANAGER", str(other))
    assert control_row().state == "current"
    stand(control(), True, 0o755, "its own", tmp_path / "another-checkout")
    assert control_row().state == "unlinked"


def test_bootstrap_writes_the_command_again_for_the_manager_it_is_handed_now(manager, tmp_path, monkeypatch):
    """Fails if bootstrap leaves alone a `femkit` command that hands femkit another manager than the one
    this run was handed — so a manager chosen anew in the install script would never reach the
    command, though the manual says to run the script again and choose it (envs.md § 8.3: filled with
    "the manager this run was handed")."""
    stand(control(), True, 0o755, "its own", REPO)              # written for the manager the test began with
    other = tmp_path / "another" / "conda"
    other.parent.mkdir()
    shutil.copy2(os.environ["FEMKIT_ENV_MANAGER"], other)
    monkeypatch.setenv("FEMKIT_ENV_MANAGER", str(other))          # the one this run is handed
    assert linked_part(apply("env.bootstrap", **GIVEN))[0] == "done"
    python = control() / "bin" / "python"
    assert (control() / LAUNCHER).read_text() == control_env.launcher_text(kit.ctx(), REPO, python, str(other))
    assert linked_part(apply("env.bootstrap", **GIVEN))[0] == "left alone"


def test_the_femkit_command_hands_femkit_the_manager_bootstrap_was_handed_unless_the_shell_names_one(
        manager, monkeypatch):
    """Fails if the `femkit` command, typed in a shell where no manager is set up — no
    FEMKIT_ENV_MANAGER, MAMBA_EXE or CONDA_EXE — hands femkit's process no manager, or another than
    the one bootstrap was handed, by its full path; or if it puts that one in place of the one the
    shell names itself (envs.md §§ 8.1, 8.3)."""
    found = os.environ["FEMKIT_ENV_MANAGER"]
    assert install_env("bootstrap", "--yes").returncode == 0
    commanded(control())

    def handed() -> str | None:
        """The FEMKIT_ENV_MANAGER the control environment's Python ran with, as the stand-in's python
        wrote its variables down."""
        held = Path(f"{manager}.python.env").read_text().splitlines()
        return next((line.split("=", 1)[1] for line in held if line.startswith("FEMKIT_ENV_MANAGER=")), None)

    for variable in ("FEMKIT_ENV_MANAGER", "MAMBA_EXE", "CONDA_EXE"):
        monkeypatch.delenv(variable, raising=False)
    assert subprocess.run([str(link()), "env", "list"], timeout=60).returncode == 0
    assert handed() == found
    monkeypatch.setenv("FEMKIT_ENV_MANAGER", "/the/shells/own/conda")
    assert subprocess.run([str(link()), "env", "list"], timeout=60).returncode == 0
    assert handed() == "/the/shells/own/conda"


def test_the_femkit_command_runs_femkit_from_its_checkout_in_the_folder_it_is_typed_in(
        manager, laplace, tmp_path, monkeypatch):
    """Fails if the `femkit` command runs femkit on another Python than the control environment's,
    not isolated from the person's own Python path, user site-packages and the folder it is typed
    in — so a file of the person's named like a module femkit imports would be loaded in its place
    — other than in the folder it is typed in — `femkit project check` typed inside a project would
    not name that project — if it changes the environment a process femkit starts inherits — a run
    would read femkit's checkout — or does not hand femkit its arguments as typed (envs.md §§ 5.5, 8.3;
    projects.md § 1)."""
    assert install_env("bootstrap", "--yes").returncode == 0
    commanded(control())
    femkit, python = link(), control() / "bin" / "python"           # typed in a new shell: the link on its path
    persons = str(tmp_path / "the-persons-packages")
    monkeypatch.setenv("PYTHONPATH", persons)
    monkeypatch.delenv("PYTHONNOUSERSITE", raising=False)
    assert subprocess.run([str(femkit), "env", "list"], timeout=60).returncode == 0   # the stand-in's python
    assert calls(manager)[-1] == ["python", "-I", str(REPO / "femkit" / "__main__.py"), "env", "list"]

    python.write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} "$@"\n')   # a Python that runs femkit
    inside = laplace / "components"
    (inside / "click.py").write_text('raise SystemExit("the folder typed in was put on the import path")\n')
    checked = subprocess.run([str(femkit), "project", "check", "--json"], cwd=inside, capture_output=True,
                             text=True, timeout=120)
    assert json.loads(checked.stdout)["project"] == laplace.name, checked.stderr
    typed = "no such 'one'"
    named = subprocess.run([str(femkit), "project", "check", "--project", typed, "--json"], cwd=tmp_path,
                           capture_output=True, text=True, timeout=120)
    assert (named.returncode, json.loads(named.stdout)["subject"]) == (2, typed)


def test_the_femkit_command_names_its_checkout_and_refuses_once_it_is_gone(manager, tmp_path):
    """Fails if a `femkit` command whose checkout is gone runs anything, or says other than a
    refusal naming that checkout and, as its next step, the script's bootstrap run from the new
    place, in the command line's own words; or if doctor calls another checkout's command this
    one's (envs.md §§ 7.2, 8.3)."""
    old, moved = tmp_path / "old", tmp_path / "moved"
    (old / "femkit").mkdir(parents=True)
    shutil.copy2(REPO / "femkit" / "__main__.py", old / "femkit" / "__main__.py")
    stand(control(), True, 0o755, "its own", old)
    row = control_row()                                              # this test runs from another checkout
    assert (row.state, row.detail, row.ready, [n.command for n in row.next]) == (
        "unlinked", detail("unlinked", link()), False, BOOTSTRAP)
    old.rename(moved)
    gone = subprocess.run([str(control() / LAUNCHER), "doctor"], capture_output=True, text=True, timeout=60)
    assert (gone.returncode, gone.stdout, calls(manager)) == (2, "", [])
    assert gone.stderr.splitlines() == [f"[femkit] refused: the femkit checkout {old} is gone",
                                        "next -- instead, from its new place:",
                                        "    bash scripts/install-env.sh bootstrap"]


def started(log: Path) -> dict[str, str]:
    """Every variable the stand-in control environment's python began with, its last start."""
    return dict(line.split("=", 1) for line in Path(f"{log}.python.env").read_text().splitlines() if "=" in line)


def test_femkit_started_by_its_command_keeps_the_shell_but_what_changes_its_own_python(manager, monkeypatch):
    """Fails if the `femkit` command starts femkit's own Python with an injected library, or if it
    takes from femkit the shell it was typed in — its `PATH`, the module system's `module` — so
    femkit could not see the machine it probes as the person does: a scheduler's commands, the GPUs'
    tools, the loaded modules (envs.md § 5.5; process.toml's `femkit_sheds`). Every process femkit
    starts for an environment begins clean, which the one door's own tests hold."""
    assert install_env("bootstrap", "--yes").returncode == 0
    commanded(control())
    kit.polluted(monkeypatch)
    assert subprocess.run([str(link()), "env", "list"], timeout=60).returncode == 0   # the stand-in's python
    env = started(manager)
    assert "LD_PRELOAD" not in env
    assert "/outside/env/bin" in env["PATH"] and kit.kept(env), env.get("PATH")
    assert calls(manager)[-1][:2] == ["python", "-I"]



def test_a_bootstrap_with_nothing_to_do_lists_every_part_as_left_alone(manager, workstation):
    """Fails if a bootstrap that finds nothing to do — config.toml holding every key, the `femkit`
    command current, each default environment ready, this machine's record current — leaves a part
    out of its outcome, or says one other than `left alone` (envs.md § 7.3: "The outcome lists every
    part with its status")."""
    from femkit.jobs import record
    stated = {"no_preamble": True, "command": "source activate"}
    stand(control(), True, 0o755, "its own", REPO)
    apply("env.bootstrap", **GIVEN, **stated)                      # config.toml written, and the files to copy
    defaults = sorted(n for n, e in load_catalogue(kit.ctx().definitions).environments.items() if e.default)
    for name in defaults:
        checks = load_catalogue(kit.ctx().definitions).environments[name].checks
        installed(name, outcomes=[CheckOutcome(id=c.id, outcome="passed") for c in checks if not c.device])
    now = record.settings_now(settings.load(kit.ctx()).config).model_dump(exclude_none=True)
    record.write(record.path(record.LOCAL), a_record(settings=now))
    outcome = apply("env.bootstrap", **GIVEN, **stated)
    assert [(r.part, r.status) for r in outcome.rows] == [
        (part, "left alone") for part in ["config.toml", COMMAND, *defaults, "this machine's record"]]
