"""The web tier (testing.md § 1): run inside the web environment, which holds flask, through its own
activation — the manager's own `run` of the runner, as testing.md § 4.1 writes it — so the hook its
browser step left points Playwright at the browser in its
prefix; its browser tests skip, naming `femkit env install web --with-dev-tools`, where the developer
tools are not there (testing.md § 4.1; envs.md § 4.1). A server a test starts is stopped when the
test ends, pass or fail, and no worker ends with one of its tests' servers still running
(testing.md § 2.2)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from femkit.core import dirs

# The tripwires hold here as in the basic tier: a web test reaches no manager, scheduler or solver,
# nor the Node.js a build runs (testing.md § 2.1).
from tests.kit import installed, servers_under, stop, tripwire_dir, tripwires  # noqa: F401


@pytest.fixture(autouse=True)
def web_environment():
    """The `web` environment as an install and a validate leave it, in the test's own data
    folder, its Python the one this tier runs on — the web environment's own."""
    f = installed("web", outcomes=[])
    (f.prefix / "bin").mkdir()
    (f.prefix / "bin" / "python").symlink_to(sys.executable)
    return f


@pytest.fixture(autouse=True)
def servers_stopped(tmp_path):
    """Every server the test started stopped when it ends, pass or fail — under a home in its folder,
    or the home it gives femkit as it ends, a shorter one a socket's path needs: the one finalizer,
    never a line after a test's assertions, which a failure skips, nor a copy of it in a test
    (testing.md § 2.2)."""
    yield
    given = os.environ.get(dirs.rule().variable)
    found = servers_under(tmp_path) + (servers_under(Path(given)) if given else [])
    stop(sorted({s.who.pid: s for s in found}.values(), key=lambda s: not s.supervisor))


@pytest.fixture(scope="session", autouse=True)
def no_server_outlives_its_worker(tmp_path_factory):
    """No worker ends with a server of its tests' homes still running (testing.md § 2.2): each one
    found under the worker's own temporary folder is stopped, and fails the run in teardown, named
    by its process, its home — its test's folder — and its command."""
    yield
    left = servers_under(tmp_path_factory.getbasetemp())
    stop(left)
    if left:
        raise AssertionError("a test left a web server running: " + "; ".join(
            f"process {s.who.pid}, home {s.home}: {s.command}" for s in left))
