"""The basic tier (testing.md § 1): behind the tripwires (§ 2.1, tests/kit.py), with a stand-in
package manager for a test that needs one (tests/kit.py), after the files femkit generates in the
checkout were written once, as the person's own command writes them."""

from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
import tempfile

import pytest

from femkit.core import dirs
from tests.kit import (CHECKOUT, REACHED, RUNS, manager, manager_doing, manager_root,  # noqa: F401
                       running_manager, tripwire_dir, tripwire_text, tripwires)

#: The longest `schema docs` may take before the tier, in seconds: it renders every file in a few.
GENERATING = 300


def _schema_docs(home: str, *words: str) -> subprocess.CompletedProcess:
    """`femkit schema docs` with ``words``, as the person types it: the control environment's own
    `python`, isolated, the checkout its working folder, under ``home``."""
    return subprocess.run([sys.executable, "-I", "femkit/__main__.py", "schema", "docs", *words], cwd=CHECKOUT,
                          env={**os.environ, dirs.rule().variable: home}, capture_output=True, text=True,
                          timeout=GENERATING)


def pytest_configure(config):
    """The files femkit generates in the checkout written before the tier's first test, so no test
    writes there: one that applies `env bootstrap` or `web build` with the shipped definitions finds
    them current (testing.md § 2.1). `schema docs` is asked for its plan once, on the controller
    alone — never in a worker — under a home of its own, a temporary folder removed after, so it reads
    nothing of the person's home. Where the plan writes a file git keeps — the install script's data,
    stale (envs.md § 8) — the tier does not start, and says so; otherwise the plan is applied, writing
    only files git never keeps. Where either fails, the tier does not run."""
    if hasattr(config, "workerinput"):
        return
    with tempfile.TemporaryDirectory(prefix="femkit-schema-docs-") as home:
        asked = _schema_docs(home, "--dry-run", "--json")
        if asked.returncode != 0:
            raise pytest.UsageError(f"`femkit schema docs --dry-run` failed before the basic tier:\n{asked.stdout}"
                                    f"{asked.stderr}")
        files = [step["id"] for step in json.loads(asked.stdout)["plan"]["steps"]]
        ignored = subprocess.run(["git", "check-ignore", "--stdin"], cwd=CHECKOUT, capture_output=True, text=True,
                                 input="".join(f"{name}\n" for name in files), timeout=30).stdout.split()
        kept = [name for name in files if name not in ignored]
        if kept:
            raise pytest.UsageError(f"{', '.join(kept)} differs from what femkit's declarations give now: run "
                                    "`femkit schema docs` of this checkout, and commit what it writes")
        done = _schema_docs(home, "--yes") if files else None
    if done is not None and done.returncode != 0:
        raise pytest.UsageError("`femkit schema docs` failed before the basic tier, so its tests would write into "
                                f"the checkout:\n{done.stdout}{done.stderr}")


@pytest.fixture
def tripwire_script(tripwire_dir) -> str:
    """A tripwire's text, for a test that places one of its own."""
    return tripwire_text(tripwire_dir / REACHED)


@pytest.fixture
def give_checks(definitions):
    """Give a shipped definition these checks and agreements, in the test's own copy of the
    definitions, written as its file holds them: what its two environments then load."""
    import tomllib
    from femkit.core.persist import write_toml

    def give(name: str, checks: list, agreements: dict | None = None) -> None:
        path = definitions / "environments" / f"{name}.toml"
        data = tomllib.loads(path.read_text())
        data["checks"] = [c.model_dump(mode="json", exclude_defaults=True) for c in checks]
        data["agreements"] = {k: a.model_dump(mode="json", exclude_defaults=True) for k, a in (agreements or {}).items()}
        write_toml(path, data)
    return give


#: The program a check of a test's own names, by its key in `programs.toml` (envs.md § 5.2): any of
#: the registry's — in the stand-in environment of `stand_in_checks`, the test's own program of the
#: check runs in its place.
CHECK_PROGRAM = "programs/stages/environment_check.py"

# The python of a stand-in environment whose checks are a test's own: asked to run one of femkit's
# programs as femkit starts one, `-P -m <module> WORK …`, it runs in its place the test's own
# program of the check whose folder WORK is — the file named after it, the check's ID — with the
# same arguments and variables; anything else as it is asked.
STAND_IN_PYTHON = """#!/bin/bash
if [ "$1 $2" = "-P -m" ]; then shift 3; exec @PYTHON@ @PROGRAMS@/"$(basename "$1")".py "$@"; fi
exec @PYTHON@ "$@"
"""


@pytest.fixture
def stand_in_checks(manager_doing, tmp_path):
    """The stand-in manager, running what it is asked to run in an environment, as `running_manager`
    does, where the environment's python is `STAND_IN_PYTHON`: a check names a program of femkit's by
    its key, `CHECK_PROGRAM`, and its own program runs in that program's place — the check runner is
    the same whatever a program computes (envs.md §§ 6.2, 6.4). Returns the manager's log, and a
    function that writes the program of the check of an ID from its text."""
    programs, bin_ = tmp_path / "check-programs", tmp_path / "stand-in-environment-bin"
    programs.mkdir()
    bin_.mkdir()
    (bin_ / "python").write_text(STAND_IN_PYTHON.replace("@PYTHON@", shlex.quote(sys.executable))
                                 .replace("@PROGRAMS@", shlex.quote(str(programs))))
    (bin_ / "python").chmod(0o755)
    log = manager_doing(RUNS.replace("PATH=@TRIPWIRES@", f"PATH={shlex.quote(str(bin_))}:@TRIPWIRES@"))

    def program(check_id: str, text: str) -> None:
        (programs / f"{check_id}.py").write_text(text)
    return log, program
