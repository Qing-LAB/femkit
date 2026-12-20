"""`web test`: the page's tests, run by the test runner inside the web environment (testing.md § 4.1).
Here in the web tier, which `web test` starts on the page it built first where it was missing or older
than its sources, so a `web test` planned here builds none, and its runner is what runs (web.md § 3)."""

from __future__ import annotations

import shlex

from tests.kit import apply, installed, manager_doing  # noqa: F401 -- a fixture
from femkit.core import paths

WEB = "web"   # the environment the page's tests run in, as the runner's declaration names it (programs.toml)

# What a runner prints: a line of its run, then its reading of its log; `web test` says its last lines.
RUNNER_SAID = ["[testrun] started custom", "[testrun] what the log says:", "  1 failed, 2 passed"]


def test_the_runner_starts_in_the_web_environment_from_the_checkout_and_its_last_words_are_said(
        manager_doing, tmp_path, monkeypatch):
    """Fails if `web test` starts the runner other than through the one door into the web
    environment — the manager's `run`, by the environment's name — or anywhere but the checkout's
    root, which it runs from; if it asks the runner other than `run` and the tests named; or if what
    it says at its end is other than the runner's own last lines — its reading of its log, or why it did
    not run, as every step's log's last lines are shown, so femkit writes no line of the runner's — or a
    failed run is told as done (testing.md § 4.1)."""
    seen = tmp_path / "runner.seen"
    printed = " ".join(shlex.quote(line) for line in RUNNER_SAID)
    manager_doing(f'  "run --no-capture-output") echo "$PWD" > {shlex.quote(str(seen))}; '
                  f'echo "$*" >> {shlex.quote(str(seen))}; printf "%s\\n" {printed}; exit 1 ;;')
    installed(WEB, outcomes=[])
    monkeypatch.chdir(tmp_path)                                   # femkit typed in another folder
    outcome = apply("web.test", tests=["tests/web/test_serve.py"])
    where, line = seen.read_text().splitlines()
    assert where == str(paths.checkout())
    assert line.split()[:4] == ["run", "--no-capture-output", "-n", f"femkit-{WEB}"]
    assert line.endswith("tools/testrun.py run tests/web/test_serve.py")
    assert (outcome.status, outcome.said) == ("failed", RUNNER_SAID)

