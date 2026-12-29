"""The web tier: run inside the web environment, which holds flask, through its own activation — the
manager's own `run` of the runner — so the hook its browser step left points Playwright at the
browser in its
prefix; its browser tests skip, naming `femkit env install web --with-dev-tools`, where the developer
tools are not there. A server a test starts enters the stand-in `web` environment by this
machine's stand-in activation, as its child enters the person's by theirs. It is stopped when the
test ends, pass or fail, and no worker ends with one of its tests' servers still running."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from femkit.core import dirs

# The tripwires hold here as in the basic tier: a web test reaches no manager, scheduler or solver,
# nor the Node.js a build runs.
from tests.kit import (activation_stated, installed, servers_under, stand_in_hook, stop,  # noqa: F401
                       tripwire_dir, tripwires)


@pytest.fixture(autouse=True)
def web_environment(tripwires):
    """The `web` environment as an install and a validate leave it, where the stand-in manager the
    tripwires put in place keeps its environments, its Python the one this tier runs on — the web
    environment's own."""
    f = installed("web", outcomes=[])
    (f.prefix / "bin").mkdir()
    (f.prefix / "bin" / "python").symlink_to(sys.executable)
    return f


@pytest.fixture(autouse=True)
def activation(tripwires, tripwire_dir, web_environment):
    """This machine's activation, which the server's child enters the web environment by: the
    stand-in manager's hook, and config.toml stating it."""
    stand_in_hook(tripwire_dir)
    activation_stated()


@pytest.fixture(autouse=True)
def servers_stopped(tmp_path):
    """Every server the test started stopped when it ends, pass or fail — under a home in its folder,
    or the home it gives femkit as it ends, a shorter one a socket's path needs: the one finalizer,
    never a line after a test's assertions, which a failure skips, nor a copy of it in
    a test."""
    yield
    given = os.environ.get(dirs.rule().variable)
    found = servers_under(tmp_path) + (servers_under(Path(given)) if given else [])
    stop(sorted({s.who.pid: s for s in found}.values(), key=lambda s: not s.supervisor))


@pytest.fixture(scope="session", autouse=True)
def no_server_outlives_its_worker(tmp_path_factory):
    """No worker ends with a server of its tests' homes still running: each one found under the
    worker's own temporary folder is stopped, and fails the run in teardown, named by its process,
    its home — its test's folder — and its command."""
    yield
    left = servers_under(tmp_path_factory.getbasetemp())
    stop(left)
    if left:
        raise AssertionError("a test left a web server running: " + "; ".join(
            f"process {s.who.pid}, home {s.home}: {s.command}" for s in left))
