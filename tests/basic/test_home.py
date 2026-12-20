"""femkit's home, `FEMKIT_HOME`, and every folder derived from it: one root (config.md § 2; core.md
§§ 3, 5).

The install script's reading of the same rule is held to this one in tests/basic/test_entry.py.
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from femkit.core import dirs, homerule, paths
from femkit.core.errors import UsageError
from femkit.core.sentence import Piece
from tests.kit import refused, run


def test_every_folder_of_femkits_derives_from_its_one_home(tmp_path, monkeypatch):
    """Fails if a folder femkit writes on its own account — settings, locks, cache, logs, a server's
    runtime files — is chosen apart from the home, so one femkit's folders could be split between two
    places again; if an empty `FEMKIT_HOME` is not taken as unset, the default not
    `~/.local/share/femkit`, or `~` not expanded (config.md § 2; ADR 0028 decision 1)."""
    def held(home: Path) -> None:
        assert dirs.home() == home
        for folder in (dirs.config_dir(), dirs.locks_dir(), dirs.cache_dir(), dirs.state_dir(),
                       dirs.runtime_dir()):
            assert folder.is_relative_to(home) and folder != home, folder
    held(Path(os.environ["FEMKIT_HOME"]))
    monkeypatch.setenv("HOME", str(tmp_path / "account"))
    monkeypatch.setenv("FEMKIT_HOME", "~/elsewhere")
    held(tmp_path / "account" / "elsewhere")
    monkeypatch.setenv("FEMKIT_HOME", "")
    held(tmp_path / "account" / ".local" / "share" / "femkit")
    assert dirs.home_source() == (tmp_path / "account" / ".local" / "share" / "femkit", "default")


def test_a_relative_home_is_refused_naming_its_variable(monkeypatch):
    """Fails if `FEMKIT_HOME` naming a relative path is taken from the folder a command runs in, so
    two commands typed in two folders would write two homes (config.md § 2: `dirs.folder_from`)."""
    monkeypatch.setenv("FEMKIT_HOME", "relative/home")
    with refused(UsageError, "not-absolute", "FEMKIT_HOME"):
        run("config.path")


@pytest.mark.parametrize("old, new, where, said", [
    ('state = "state", run = "run" }', 'state = "state" }', "folders", "run"),     # a folder of the home missing
])
def test_schema_check_holds_the_home_rule_to_its_model_at_its_key(definitions, old, new, where, said):
    """Fails if `schema check` passes a home rule that breaks its model — a folder of the home
    missing — so a command would first meet it while it reads the home (config.md § 2; core.md § 3)."""
    from tests import kit
    kit.rewrite(definitions / homerule.FILE, old, new)
    result = run("schema.check")
    found = [i.sentence.values for i in result.issues if i.code == "definition-invalid"
             and Path(i.subject) == definitions / homerule.FILE]
    assert not result.ok() and any(v["at"] == (Piece(where, True),) and Piece(said, True) in v["reason"]
                                   for v in found), found


def test_git_keeps_out_every_folder_of_a_home_pointed_into_the_checkout():
    """Fails if a folder of femkit's home, as `home.toml` names it, is not ignored by git where
    `FEMKIT_HOME` points into the checkout — a server's access token in `run/`, a lock, a setting
    or a log would become a source file (PROJECT_CONTRACT.md § 2: `.gitignore` owns "the folders
    of femkit's home as `femkit/data/home.toml` names them")."""
    import subprocess
    places = dirs.rule().folders.model_dump().values()
    found = subprocess.run(["git", "check-ignore", "--stdin", "-v", "-n"], cwd=paths.checkout(), capture_output=True,
                           text=True, input="".join(f"{place}/a-file\n" for place in places), timeout=30)
    kept_out = {line.split("\t")[1].split("/")[0] for line in found.stdout.splitlines()
                if not line.startswith("::")}
    assert kept_out == set(places), sorted(set(places) - kept_out)


def test_git_keeps_none_of_what_femkit_generates_but_the_install_scripts_data():
    """Fails if git would keep a file femkit writes again from its own source where it is used —
    a format page, one of the page's generated inputs, the built page — so a copy older than its
    source could be committed and mislead; or if it ignores the install script's data, which the
    script reads before femkit can write it, and which git alone puts on a new machine
    (testing.md § 3: "A test asks git whether it ignores every path femkit generates but the install
    script's data, so none is kept by mistake"; framework.md § 5; PROJECT_CONTRACT.md § 2)."""
    import subprocess
    from femkit import reference, registry
    from femkit.envs.control import SCRIPT_DATA
    from femkit.server import build
    from tests.kit import ctx
    registry.operations()                # femkit's start: what `schema docs` reads of the registry, handed
    written = [str(path.relative_to(paths.checkout())) for path in reference.generated(ctx())]
    asked = [*written, str((build.static_dir() / build.BUILT).relative_to(paths.checkout()))]
    found = subprocess.run(["git", "check-ignore", "--stdin", "-v", "-n"], cwd=paths.checkout(), capture_output=True,
                           text=True, input="".join(f"{path}\n" for path in asked), timeout=30)
    ignored = {line.split("\t")[1] for line in found.stdout.splitlines() if not line.startswith("::")}
    kept = str(SCRIPT_DATA)
    assert kept in written and ignored == set(asked) - {kept}, sorted(set(asked) - {kept} - ignored) or kept
