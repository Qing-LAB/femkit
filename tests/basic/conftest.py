"""The basic tier (testing.md § 1): behind the tripwires (§ 2.1, tests/kit.py), with a stand-in
package manager for a test that needs one."""

from __future__ import annotations

import shlex
import sys
from pathlib import Path

import pytest

from tests.kit import REACHED, answering, manager_root, tripwire_dir, tripwire_text, tripwires  # noqa: F401


@pytest.fixture
def tripwire_script(tripwire_dir) -> str:
    """A tripwire's text, for a test that places one of its own."""
    return tripwire_text(tripwire_dir / REACHED)


# A stand-in manager: it records each call, and every variable each call was handed — a line
# `----` before each call's `env` — keeps its environments where a manager does, `<root>/envs/<name>`
# (`kit.manager_root`), lists them — as JSON for femkit, plain for the install script — says where it
# keeps them and which of the person's settings it read (`kit.answering`), makes one a create names,
# with a `python` that records how it was called,
# the Python path it was given and every variable it began with (the install script's forward, the
# `femkit` command), and removes one;
# `running_manager`'s also runs what it is asked to run in an environment. Apart from its list of
# environments it prints nothing, so no manager output is typed in; the real managers run the same
# forms in the field tier. Its own settings are written into it, as a real manager's are its
# installation: femkit hands each command a clean start (envs.md § 5), and a stand-in that read
# its log path from the variables would lose it. It is bash, as its python is, so the shell functions
# it is handed reach what it records — another shell drops them.
STAND_IN = r"""#!/bin/bash
printf '%s\n' "$*" >> @LOG@
printf '%s\n' ---- >> @LOG@.env
env >> @LOG@.env
case "$1 $2" in
RUN_LINE
  "env list") if [ "${3-}" = --json ]; then @LISTS@
              else @LISTING@
              fi ;;
  "info --json") @FOLDERS@ ;;
  "config --show-sources") @SETTINGS@ ;;
  "shell.bash hook") @HOOK@ ;;
  "create -y") prefix=@ROOT@/envs/"$4"; mkdir -p "$prefix/conda-meta" "$prefix/bin"
                printf '#!/bin/bash\necho "python $*" >> %s\necho "${PYTHONPATH-unset} ${PYTHONNOUSERSITE-unset}" >> %s.python\nenv > %s.python.env\n' \
                  @LOG@ @LOG@ @LOG@ > "$prefix/bin/python"
                chmod +x "$prefix/bin/python" ;;
  "env remove") rm -rf @ROOT@/envs/"$5" ;;
  "remove --all") rm -rf @ROOT@/envs/"$5" ;;
esac
exit 0
"""


# run COMMAND in the environment NAME: as an activation would, put the environment's own interpreter
# (here, the test process's) on PATH — after the tripwires, so a command run in an environment that
# reaches an outside program still fails the test instead of finding the host's copy on the system
# PATH of the clean start.
RUNS = '  "run --no-capture-output") shift 4; PATH=@TRIPWIRES@:@ACTIVATION@:"$PATH" exec "$@" ;;'


def _stand_in(tmp_path, monkeypatch, tripwires: Path, runs: bool, case: str = "") -> Path:
    fake = tmp_path / "stand-in" / "conda"
    fake.parent.mkdir(exist_ok=True)
    log = tmp_path / "manager.log"
    script = STAND_IN.replace("RUN_LINE\n", (RUNS + "\n" if runs else "") + (case + "\n" if case else ""))
    fake.write_text(answering(script).replace("@LOG@", shlex.quote(str(log)))
                    .replace("@TRIPWIRES@", shlex.quote(str(tripwires)))
                    .replace("@ACTIVATION@", shlex.quote(str(Path(sys.executable).parent))))
    fake.chmod(0o755)
    monkeypatch.setenv("FEMKIT_ENV_MANAGER", str(fake))
    return log


@pytest.fixture
def manager(tmp_path, monkeypatch, tripwire_dir):
    """FEMKIT_ENV_MANAGER pointing at the stand-in; returns the file its calls go to."""
    return _stand_in(tmp_path, monkeypatch, tripwire_dir, runs=False)


@pytest.fixture
def manager_doing(tmp_path, monkeypatch, tripwire_dir):
    """The stand-in with one case of the test's own before its others — a shell `case` line:
    what a command did to the machine besides, as another shell working meanwhile would."""
    return lambda case, runs=False: _stand_in(tmp_path, monkeypatch, tripwire_dir, runs=runs, case=case)


@pytest.fixture
def running_manager(tmp_path, monkeypatch, tripwire_dir):
    """The stand-in, also running each command it is asked to run in a prefix."""
    return _stand_in(tmp_path, monkeypatch, tripwire_dir, runs=True)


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
CHECK_PROGRAM = "stages/environment_check.py"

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
