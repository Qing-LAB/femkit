"""One door, then isolation, for every tier (testing.md §§ 4.1, 2).

A session the runner did not start is refused first, before femkit is imported or the machine
asked anything (§ 4.1). Every test runs with a home of its own, `FEMKIT_HOME` (§ 2.1). Session
canaries measure the person's real places (§ 2.2): their home, by what the run's own processes do
there, a test that reached it failing as it ends; the others fingerprinted at the start and the end
of the run, a difference failing the run in teardown, naming what changed.
"""

from __future__ import annotations

import os
import sys

from tools import testrun

if not os.environ.get(testrun.MARK):
    # pytest typed by hand, an editor's button, a script of one's own: refused, naming the runner's
    # command for what was asked. A SystemExit passes through pytest's loading of this file as itself.
    sys.stderr.write(testrun.refusal(sys.argv[1:]))
    raise SystemExit(4)

import warnings  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

from femkit.core import dirs, paths  # noqa: E402
from femkit.core.errors import Refusal  # noqa: E402
from femkit.core.operations import Context  # noqa: E402
from femkit.definitions import catalogue  # noqa: E402
from femkit.definitions.models import JsonQuery  # noqa: E402
from femkit.envs import control, manager  # noqa: E402
from tests.kit import LINK_DEFAULT, writes_into  # noqa: E402
from tools.testrun import code_now  # noqa: E402

REPO = Path(__file__).resolve().parent.parent

# The person's real home — `FEMKIT_HOME` as the shell the run starts from sets it, else its default —
# resolved once, before any isolation is set (§ 2.2).
REAL_HOME, _ = dirs.home_source()


def _asked() -> tuple[list[Path], list[Path], Path]:
    """What the person's own package manager says, asked once before any isolation (envs.md § 3.1):
    every environment of femkit's it names so, `femkit` and `femkit-<name>`, by its prefix; its list
    of environments and its package caches, which it names too (`pkgs_dirs`); and the folder of the
    person's `femkit` link, as the record in their control environment names it, else `env
    bootstrap`'s default (envs.md § 8.3). Nothing formed from where its executable lies. Where no manager is
    named here, or it does not answer, the environments and manager canaries are disarmed, and say so,
    and the link's folder is the default."""
    ctx = Context.from_process()
    try:
        m = manager.resolve(ctx)
        own = m.prefix(catalogue.managed(ctx, dirs.CONTROL))
        names = [catalogue.managed(ctx, n) for n in catalogue.environments(ctx)]
        prefixes = [p for p in (own, *(m.prefix(n) for n in names)) if p is not None]
        caches, _ = m.query(JsonQuery(argv=["{exe}", "info", "--json"], key="pkgs_dirs"))
    except Refusal as exc:
        warnings.warn(f"environments and manager canaries DISARMED: the person's manager was not asked: {exc}",
                      stacklevel=2)
        return [], [], Path.home() / LINK_DEFAULT
    link = control.link(own) if own is not None else None
    return prefixes, [Path.home() / ".conda" / "environments.txt",
                      *(Path(c) for c in (caches if isinstance(caches, list) else []))], \
        link.parent if link is not None else Path.home() / LINK_DEFAULT


REAL_ENVIRONMENTS, REAL_MANAGER, REAL_LINK_FOLDER = _asked()


# ------------------------------------------------------------------ isolation

@pytest.fixture(autouse=True)
def stays_out_of_your_home(the_run_leaves_your_machine_alone):
    """The home canary for each test (§ 2.2): what its process did inside the person's real home, or
    a femkit it started there, fails it as it ends, naming each path or command."""
    reached = the_run_leaves_your_machine_alone
    start = len(reached)
    yield
    mine = reached[start:]
    del reached[start:]
    if mine:
        raise AssertionError(f"canary: this test reached your femkit home ({REAL_HOME}): " + "; ".join(mine))


@pytest.fixture(autouse=True)
def isolated_dirs(tmp_path, monkeypatch):
    """Every test's own home, `FEMKIT_HOME` (§ 2.1): the one mechanism every run apart from the
    person's uses; nothing else differs."""
    home = tmp_path / "femkit-home"
    home.mkdir()
    monkeypatch.setenv(dirs.rule().variable, str(home))
    yield


@pytest.fixture
def definitions(tmp_path) -> Path:
    """The shipped definitions copied into the test's own folder, and every context the kit makes
    built by the one function, `Context.from_process`, with the copy (§ 2.1: "builds its context by
    the same function with that folder"): a test edits a definition there, never a function of
    femkit's, and writes only by the path returned here — never by one femkit forms, which would
    reach the shipped files. A femkit process femkit itself starts — the page's server, a job's
    walk — fills its own context from the shipped folder."""
    import shutil
    from tests import kit
    copy = tmp_path / "definitions"
    shutil.copytree(paths.definitions(), copy)
    with kit.own_definitions(copy):
        yield copy


# ------------------------------------------------------------------ canaries

def _link():
    """The folder of the person's `femkit` link: its entries, with their modification times."""
    if not REAL_LINK_FOLDER.is_dir():
        return ()
    return tuple(sorted((p.name, p.lstat().st_mtime_ns) for p in REAL_LINK_FOLDER.iterdir()))


def _environments():
    out = []
    for prefix in REAL_ENVIRONMENTS:
        for sub in ("conda-meta", ".femkit"):
            d = prefix / sub
            out.append((str(d), len(os.listdir(d)) if d.is_dir() else None,
                        d.stat().st_mtime_ns if d.exists() else None))
    return tuple(out)


def _measure(name: str, read):
    """A canary's fingerprint, or None — with a DISARMED warning — when its side cannot be read."""
    try:
        value = read()
    except OSError as exc:
        value = None
        warnings.warn(f"{name} canary DISARMED: {exc}", stacklevel=2)
    if value is None and name == "checkout":
        warnings.warn("checkout canary DISARMED: git could not list the checkout", stacklevel=2)
    return value


CANARIES = {"link": _link, "environments": _environments,
            "checkout": lambda: code_now(str(REPO)),
            "manager": lambda: tuple((str(p), p.stat().st_mtime_ns if p.exists() else None) for p in REAL_MANAGER)}


@pytest.fixture(scope="session", autouse=True)
def the_run_leaves_your_machine_alone():
    """The five canaries of § 2.2: the person's home, watched by the writer for the whole session in
    this process — each test's part failed as it ends (`stays_out_of_your_home`), the rest here — and
    their `femkit` link, their environments, the checkout and their own package manager, each
    fingerprinted before and after."""
    before = {name: _measure(name, read) for name, read in CANARIES.items()}
    with writes_into(REAL_HOME) as reached:
        yield reached
    after = {name: _measure(name, read) for name, read in CANARIES.items()}
    changed = [name for name in before if before[name] is not None and before[name] != after[name]]
    where = {"link": str(REAL_LINK_FOLDER), "environments": ", ".join(map(str, REAL_ENVIRONMENTS)),
             "checkout": str(REPO), "manager": ", ".join(map(str, REAL_MANAGER))}
    said = [f"{n} ({where[n]})" for n in changed] + ([f"home ({REAL_HOME}): " + "; ".join(reached)] if reached else [])
    if said:
        raise AssertionError("canary: the run changed " + "; ".join(said))
