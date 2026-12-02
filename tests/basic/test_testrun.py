"""The test runner and its progress log (testing.md § 4.8).

Logs in the runner's own record format are fair input: the format is femkit's.
The rules only a live run shows run a real pytest session through the plugin, or
through the runner itself: in process, its progress folder in the test's own
folder; or as a process of its own, copied with its plugin into a folder of the
test's own, where it keeps its log.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.kit import wait_until
from tools import testrun

REPO = Path(testrun.REPO)


def write_log(path: Path, records: list[dict]) -> Path:
    path.write_text("".join(json.dumps(r) + "\n" for r in records))
    return path


def dead_pid() -> int:
    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    return p.pid


def start(run="r1", pid=None, code="c0"):
    return {"event": "start", "run": run, "pid": pid if pid is not None else dead_pid(),
            "time": 100.0, "code": code, "asked": []}


def rec(nodeid, outcome="passed", run="r1", reason="", duration=0.0):
    return {"event": "test", "run": run, "nodeid": nodeid, "outcome": outcome, "reason": reason,
            "duration": duration, "time": 101.0}


COLLECTED = {"event": "collected", "run": "r1", "n": 2, "time": 100.5}


def done(status=0, run="r1"):
    return {"event": "done", "run": run, "exitstatus": status, "time": 102.0}


# --- one test per row of the state table (§ 4.4) --------------------------------

@pytest.mark.parametrize("records, state", [
    ([], "no-data"),
    ([rec("a"), done()], "unusable"),                                  # cut under a writer: no start
    ([start(), rec("a"), done()], "unusable"),                         # collection never finished
    ([start(), COLLECTED, rec("a"), rec("b", run="r2"), done()], "interleaved"),
    ([start(), COLLECTED, rec("a"), done(1)], "partial"),
    ([start(), COLLECTED, rec("a"), rec("b"), done(1)], "unexplained"),   # a canary fired
    ([start(), COLLECTED, rec("a"), rec("b"), done()], "done"),
    ([start(), COLLECTED, rec("a")], "abandoned"),                     # the writer is gone
], ids=["no-data", "no-start", "no-collected", "interleaved", "partial", "unexplained", "done", "abandoned"])
def test_each_state_is_observed_from_the_log(tmp_path, records, state):
    """Fails if any row of the tier run's state table reads wrong — above all, a count printed
    as a result from a log that is not one complete run (testing.md § 4.4)."""
    path = tmp_path / "b.jsonl"
    if records:
        write_log(path, records)
    assert testrun.summarise("b", str(path))["state"] == state


def test_a_live_writer_is_running_until_its_log_falls_silent(tmp_path):
    """Fails if a live run reads as dead, or a log silent past the limit still reads as
    running because its pid was reused (testing.md § 4.4)."""
    collecting = write_log(tmp_path / "c.jsonl", [start(pid=os.getpid())])
    assert testrun.summarise("c", str(collecting))["state"] == "running"         # still collecting
    path = write_log(tmp_path / "b.jsonl", [start(pid=os.getpid()), COLLECTED, rec("a")])
    assert testrun.summarise("b", str(path))["state"] == "running"
    later = time.time() + testrun.SILENCE_LIMIT + 1
    assert testrun.summarise("b", str(path), now=later)["state"] == "abandoned"


def test_a_hung_test_reads_stalled_and_is_named_while_its_run_holds_the_lock(tmp_path):
    """Fails if a run whose test hangs — its lock still held, its log silent past the limit — reads
    as `abandoned`, "the writer is gone", or if the test it hangs in is not named; or if a run whose
    lock is free still reads alive past the limit (testing.md § 4.4: `stalled`, "In flight")."""
    path = write_log(tmp_path / "b.jsonl", [
        start(pid=os.getpid()), COLLECTED,
        {"event": "begin", "run": "r1", "nodeid": "t.py::quick", "time": 100.6}, rec("t.py::quick"),
        {"event": "begin", "run": "r1", "nodeid": "t.py::hangs", "time": 101.5}])
    lock = testrun.acquire_lock("b", str(tmp_path))
    later = time.time() + testrun.SILENCE_LIMIT + 1
    try:
        s = testrun.summarise("b", str(path))
        assert s["state"] == "running" and [n for n, _ in s["in_flight"]] == ["t.py::hangs"]
        s = testrun.summarise("b", str(path), now=later)
        assert s["state"] == "stalled", s
        assert [n for n, _ in s["in_flight"]] == ["t.py::hangs"]
    finally:
        lock.close()
    assert testrun.summarise("b", str(path), now=later)["state"] == "abandoned"


def test_counting_rules():
    """Fails if a teardown failure counts as a second test, a collection failure is not a
    failure, or a skip or expected failure counts as a pass (testing.md § 4.4)."""
    records = [start(), {**COLLECTED, "n": 3},
               rec("a"), rec("a [teardown]", "failed"),
               {"event": "collect", "run": "r1", "nodeid": "t_broken.py", "outcome": "failed", "reason": "ImportError"},
               rec("b", "skipped", reason="no GPU"), rec("c", "xfailed", reason="known"), done(1)]
    path = Path(os.environ["FEMKIT_HOME"]) / "b.jsonl"
    s = testrun.summarise("b", str(write_log(path, records)))
    assert s["ran"] == 3
    assert (s["passed"], s["failed"], s["skipped"], s["xfailed"]) == (1, 2, 1, 1)
    assert s["state"] == "done"
    assert dict(s["not_run"]) == {"no GPU": 1, "known": 1}


def test_a_done_of_other_or_unknown_code_is_not_todays_result(tmp_path):
    """Fails if a finished run of different code reads as a result about this code
    (testing.md § 4.5)."""
    s = testrun.summarise("b", str(write_log(tmp_path / "b.jsonl", [start(code="old"), COLLECTED, rec("a"), rec("b"), done()])))
    assert testrun.code_verdict(s, "new") == "other"
    assert testrun.code_verdict(s, None) == "unknown"
    assert testrun.code_verdict(s, "old") is None


def test_which_code_a_run_is_of_is_what_the_files_hold(tmp_path):
    """Fails if a commit makes a run read as of other code, or an edit, a new file or a removed one
    does not, or a file git ignores counts as code — a run's own files would make it stale
    (testing.md § 4.5)."""
    def git(*words):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *words],
                       cwd=tmp_path, check=True, capture_output=True)
    (tmp_path / ".gitignore").write_text("ignored\n")
    (tmp_path / "kept.py").write_text("one\n")
    git("init", "-q")
    begun = testrun.code_now(str(tmp_path))
    git("add", ".")
    git("commit", "-qm", "one")
    assert testrun.code_now(str(tmp_path)) == begun
    (tmp_path / "ignored").write_text("a run's own\n")
    assert testrun.code_now(str(tmp_path)) == begun
    (tmp_path / "kept.py").write_text("two\n")
    assert testrun.code_now(str(tmp_path)) != begun
    (tmp_path / "kept.py").write_text("one\n")
    assert testrun.code_now(str(tmp_path)) == begun
    (tmp_path / "new.py").write_text("")
    assert testrun.code_now(str(tmp_path)) != begun
    (tmp_path / "new.py").unlink()
    (tmp_path / "kept.py").unlink()
    assert testrun.code_now(str(tmp_path)) != begun


@pytest.mark.parametrize("records", [
    [rec("a"), done(1)],                                          # unusable: no start
    [start(), COLLECTED, rec("a"), done(1)],                      # partial
    [start(), COLLECTED, rec("a"), rec("b"), {**done(), "lost": 1}],
], ids=["unusable", "partial", "lost"])
def test_status_prints_no_result_for_a_log_that_holds_none(tmp_path, monkeypatch, capsys, records):
    """Fails if `status` prints a line that reads as a verdict — a pass count — for a log that is not
    one complete run, or exits zero for it (testing.md § 4.4: "counts printed as a result? no")."""
    monkeypatch.setattr(testrun, "PROGRESS_DIR", str(tmp_path))
    write_log(tmp_path / "basic.jsonl", records)
    assert testrun.main(["status", "basic"]) == 1
    said = capsys.readouterr().out
    assert "pass " not in said and "NOT A SUITE RESULT" in said.upper(), said


def test_a_second_run_of_a_tier_run_is_refused_and_touches_nothing(tmp_path, monkeypatch):
    """Fails if two runs of one tier run can hold its lock together, or if a refused run moves or
    writes the log of the run that holds it (testing.md § 4.3)."""
    held = testrun.acquire_lock("basic", str(tmp_path))
    assert held is not None
    assert testrun.acquire_lock("basic", str(tmp_path)) is None
    held.close()
    assert testrun.acquire_lock("basic", str(tmp_path)) is not None
    progress = in_process(tmp_path, monkeypatch)
    progress.mkdir()
    log = write_log(progress / "custom.jsonl", [start(pid=os.getpid()), COLLECTED, rec("a")])
    before = log.read_text()
    holder = testrun.acquire_lock("custom", str(progress))
    try:
        assert testrun.main(["run", str(a_suite(tmp_path, {"test_a.py": "def test_a():\n    pass\n"}))]) == 2
    finally:
        holder.close()
    assert log.read_text() == before and not (progress / "history").exists()


# --- live runs through the plugin -------------------------------------------------

def pytest_session(tmp_path: Path, files: dict[str, str], log: Path, *extra: str) -> int:
    project = tmp_path / "project"
    project.mkdir(exist_ok=True)
    for name, text in files.items():
        (project / name).write_text(text)
    env = {**os.environ, "PYTHONPATH": str(REPO)}
    return subprocess.run(
        [sys.executable, "-m", "pytest", str(project), "-p", "tools.progress_plugin",
         f"--progress-file={log}", "-p", "no:cacheprovider", "-q", *extra],
        cwd=project, env=env, capture_output=True, text=True, timeout=120,
    ).returncode


def test_a_log_is_emptied_only_after_a_finished_run(tmp_path):
    """Fails if a new run wipes the records of a run that did not finish (testing.md § 4.2)."""
    log = write_log(tmp_path / "b.jsonl", [start(run="killed"), COLLECTED, rec("old")])
    pytest_session(tmp_path, {"test_one.py": "def test_x():\n    pass\n"}, log)
    runs = [r["run"] for r in testrun.read_records(str(log)) if r["event"] == "start"]
    assert runs[0] == "killed" and len(runs) == 2
    pytest_session(tmp_path, {"test_one.py": "def test_x():\n    pass\n"}, log)
    starts = [r for r in testrun.read_records(str(log)) if r["event"] == "start"]
    assert len(starts) == 1  # the previous run reached `done`, so its log was emptied


@pytest.mark.parametrize("scope, extra", [("function", ()), ("session", ("-n", "2"))],
                         ids=["a-test's-fixture", "a-session-fixture-in-each-worker"])
def test_a_teardown_failure_is_recorded(tmp_path, scope, extra):
    """Fails if a failure in teardown — where the session canaries fire, once in each worker of a
    spread run — leaves no record (testing.md § 4.2)."""
    files = {"test_t.py": (
        "import pytest\n"
        f"@pytest.fixture(scope='{scope}')\n"
        "def breaks_after():\n    yield\n    raise RuntimeError('teardown')\n"
        "def test_x(breaks_after):\n    pass\n")}
    log = tmp_path / "b.jsonl"
    pytest_session(tmp_path, files, log, *extra)
    s = testrun.summarise("b", str(log))
    assert s["failed"] == 1 and s["ran"] == 1 and s["state"] == "done"


@pytest.mark.parametrize("tb", ["long", "short"])
def test_a_failures_reason_is_its_exception_and_message(tmp_path, tb):
    """Fails if a failure's recorded reason is not the exception and its message — the first of
    pytest's `E` lines, `AssertionError: run-0/` — but whatever line its text ends on (an
    explanation's `+ where …`, a file and line), or if a failure with no `E` line records nothing
    (testing.md § 4.2: "A failure's `reason`")."""
    files = {"test_r.py": ("import pytest\n"
                           "def run_number(name):\n    return None\n"
                           "def test_named():\n    assert run_number('run-0'.rstrip('/')) == 1, 'run-0/'\n"
                           "def test_plain():\n    pytest.fail('said in plain words', pytrace=False)\n")}
    log = tmp_path / "b.jsonl"
    pytest_session(tmp_path, files, log, f"--tb={tb}")
    reasons = dict(testrun.summarise("b", str(log))["failed_ids"])
    assert reasons == {"test_r.py::test_named": "AssertionError: run-0/",
                       "test_r.py::test_plain": "said in plain words"}, reasons


def test_a_spread_run_reads_as_one_run(tmp_path):
    """Fails if workers write their own generations, or IDs keep xdist's group suffix
    (testing.md § 4.2, § 4.6)."""
    files = {f"test_{i}.py": "import pytest\n@pytest.mark.xdist_group('g')\ndef test_x():\n    pass\n"
             for i in range(4)}
    log = tmp_path / "b.jsonl"
    pytest_session(tmp_path, files, log, "-n", "2", "--dist", "loadgroup")
    s = testrun.summarise("b", str(log))
    assert s["state"] == "done" and s["ran"] == 4
    assert all("@" not in r["nodeid"] for r in testrun.read_records(str(log)) if r["event"] in ("test", "begin"))


def test_a_dead_worker_leaves_the_run_partial(tmp_path):
    """Fails if a run whose worker died reads as done (testing.md § 4.6)."""
    files = {"test_a.py": "import os\ndef test_dies():\n    os._exit(3)\n",
             "test_b.py": "def test_1():\n    pass\ndef test_2():\n    pass\n"}
    log = tmp_path / "b.jsonl"
    pytest_session(tmp_path, files, log, "-n", "1", "--max-worker-restart", "0")
    s = testrun.summarise("b", str(log))
    assert s["state"] == "partial" and s["failed"] == 1


def test_a_record_that_cannot_be_written_is_counted_and_the_run_reads_unusable(tmp_path):
    """Fails if records the plugin could not write — here its log turns into a full device for two
    of them, then comes back — vanish without a word, so the run reads `partial`, "stopped after 2
    of 3", when it never stopped (testing.md § 4.2: "A record that cannot be written is counted")."""
    log = tmp_path / "b.jsonl"
    files = {"test_full.py": (
        f"import os\nLOG = {str(log)!r}\n"
        "def test_1():\n    pass\n"
        "def test_2():\n    os.replace(LOG, LOG + '.kept'); os.symlink('/dev/full', LOG)\n"
        "def test_3():\n    os.remove(LOG); os.replace(LOG + '.kept', LOG)\n")}
    assert pytest_session(tmp_path, files, log) == 0
    s = testrun.summarise("b", str(log))
    assert (s["state"], s["lost"]) == ("unusable", 2), s
    assert "2 record(s)" in s["why"]


def test_rerunning_failures_with_none_recorded_runs_nothing(tmp_path, monkeypatch):
    """Fails if `run lf` with no recorded failure runs every test, as pytest's own
    --last-failed would (testing.md § 4.7)."""
    monkeypatch.setattr(testrun, "REPO", str(tmp_path))
    monkeypatch.setattr(testrun, "PROGRESS_DIR", str(tmp_path / ".test-progress"))
    assert testrun.main(["run", "lf"]) == 0
    assert not (tmp_path / ".test-progress").exists()


def test_field_and_engine_run_in_one_process_even_in_part():
    """Fails if field or engine tests — whole or a hand-picked part — are spread over
    workers, so two installs or calculations compete (testing.md § 4.6)."""
    assert testrun.select("field", [], 8)[2] == 1
    assert testrun.select("tests/engine/test_x.py", [], 8) == (["tests/engine/test_x.py"], "custom", 1)
    assert testrun.select("basic", [], 8)[2] == 8


def test_a_set_of_single_tests_runs_in_one_process_unless_workers_are_given(monkeypatch):
    """Fails if a set naming only single tests is spread over workers whose start-up costs more than
    the spread saves — measured: one test, 3.7 s in one process, 7.5 s over three — or if a file, or
    an asked worker count, no longer spreads (testing.md § 4.6)."""
    monkeypatch.setattr(testrun.os, "cpu_count", lambda: 4)
    assert testrun.select("tests/basic/test_x.py::test_a", ["tests/basic/test_y.py::test_b"], None)[2] == 1
    assert testrun.select("tests/basic/test_x.py::test_a", [], 3)[2] == 3
    assert testrun.select("tests/basic/test_x.py", ["tests/basic/test_y.py::test_b"], None)[2] == 3
    assert testrun.select("basic", [], None)[2] == 3


#: The person's own server, as the home canary meets it: a process the run did not start, writing
#: its log into the home, a line at a time, until its input closes.
SERVER_WRITING = """
import sys, time
with open(sys.argv[1], "a") as log:
    print("up", flush=True)
    while not sys.stdin.closed and sys.stdin.readline():
        log.write("a line\\n")
        log.flush()
"""


def test_the_home_canary_tells_a_tests_writes_from_the_persons(tmp_path):
    """Fails if what a test's process does inside the person's home — a folder made, a file written,
    one moved in, one removed — or a femkit it starts with that home goes unseen, or if what the
    person's own server writes there meanwhile, its log, is counted against the run (testing.md
    § 2.2: "Told by the writer, never guessed from the home's contents")."""
    from femkit.core import dirs
    from tests import kit
    account = tmp_path / "account"
    home = account / dirs.rule().default                                # their home where FEMKIT_HOME is unset
    (home / "state" / "logs").mkdir(parents=True)
    log = home / "state" / "logs" / "serve-8000.log"
    server = subprocess.Popen([sys.executable, "-c", SERVER_WRITING, str(log)], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, text=True)          # theirs: started before the run watches
    assert server.stdout.readline().strip() == "up"
    outside = tmp_path / "outside.toml"
    try:
        with kit.writes_into(home) as reached:
            for _ in range(3):                                           # their server writes, meanwhile
                server.stdin.write("go\n")
                server.stdin.flush()
            assert wait_until(lambda: log.read_text().count("a line") == 3)
            assert reached == []
            outside.write_text("x")                                      # the test's own folder: not theirs
            (tmp_path / "its-own-home").mkdir()
            subprocess.run([sys.executable, "-c", "pass"], env={**os.environ, "FEMKIT_HOME": str(tmp_path)},
                           check=True)
            assert reached == []
            (home / "config").mkdir()
            (home / "config" / "config.toml").write_text("x")
            os.rename(outside, home / "config" / "moved.toml")
            (home / "config" / "moved.toml").unlink()
            subprocess.run([sys.executable, "-c", "pass"], env={**os.environ, "FEMKIT_HOME": str(home)}, check=True)
            unset = {k: v for k, v in os.environ.items() if k != "FEMKIT_HOME"}
            subprocess.run([sys.executable, "-c", "pass"], env={**unset, "HOME": str(account)}, check=True)
    finally:
        server.stdin.close()
        server.wait()
    said = [line.split(" ")[0] for line in reached]
    assert said == ["os.mkdir", "open", "os.rename", "os.remove", "subprocess.Popen", "subprocess.Popen"], reached
    assert str(home / "config" / "config.toml") in reached[1] and all(str(home) in r for r in reached[-2:])


def test_the_kit_refuses_outside_a_test(monkeypatch):
    """Fails if the test kit runs an operation from a script of one's own, outside a test's
    isolation, where femkit's directories are the person's own (testing.md § 2.1)."""
    from tests import kit
    monkeypatch.delenv("PYTEST_CURRENT_TEST")
    with pytest.raises(RuntimeError, match="only inside a test"):
        kit.ctx()
    with pytest.raises(RuntimeError, match="only inside a test"):
        kit.apply("config.set", key="paths.projects", value=["/nowhere"])


def test_every_runs_log_and_console_text_are_kept_in_history_when_the_tier_runs_again(tmp_path):
    """Fails if a tier run's log or console text — finished or not — is left to be overwritten by
    the next run instead of moved into `history/` under the moment its first run started, or if a
    kept run's name is reused for either file (testing.md § 4.2: "Every run's record is kept"; the
    person, 2026-11-29: "don't want to lose log of tests")."""
    log = tmp_path / "basic.jsonl"
    log.write_text('{"event": "start", "time": 0, "run": "r"}\n{"event": "done", "exitstatus": 0, "run": "r"}\n')
    (tmp_path / "basic.out").write_text("the console text\n")
    kept = testrun.keep_previous("basic", str(tmp_path))
    assert sorted(Path(p).name for p in kept) == ["basic-19700101T000000Z.jsonl", "basic-19700101T000000Z.out"]
    assert not log.exists() and (tmp_path / "history" / "basic-19700101T000000Z.out").read_text() == "the console text\n"
    unfinished = '{"event": "start", "time": 0, "run": "s"}\n{"event": "test", "outcome": "passed", "run": "s"}\n'
    log.write_text(unfinished)
    (tmp_path / "history" / "basic-19700101T000000Z-2.out").write_text("an earlier run's text, its log lost\n")
    assert [Path(p).name for p in testrun.keep_previous("basic", str(tmp_path))] == ["basic-19700101T000000Z-3.jsonl"]
    assert (tmp_path / "history" / "basic-19700101T000000Z-3.jsonl").read_text() == unfinished
    assert (tmp_path / "history" / "basic-19700101T000000Z-2.out").read_text() == "an earlier run's text, its log lost\n"


@pytest.mark.parametrize("cores, workers", [(1, 1), (2, 1), (4, 3), (16, 8), (None, 1)])
def test_basic_spreads_over_every_core_but_one_at_most_eight(monkeypatch, cores, workers):
    """Fails if the default worker count is not every core but one, at most 8, and at least one
    (testing.md § 4.6; the person, 2026-11-29: "i don't want to waste time on waiting on tests")."""
    monkeypatch.setattr(testrun.os, "cpu_count", lambda: cores)
    assert testrun.default_workers() == workers


# --- live runs through the runner ---------------------------------------------------

def in_process(tmp_path: Path, monkeypatch) -> Path:
    """The runner called in this process keeps its logs in the test's own folder."""
    progress = tmp_path / "progress"
    monkeypatch.setattr(testrun, "PROGRESS_DIR", str(progress))
    return progress


def a_suite(tmp_path: Path, files: dict[str, str], name: str = "suite") -> Path:
    """Test files of the test's own, outside `tests/`, with a `pytest.ini` of their own: pytest's
    root and its cache are the suite's, and no conftest.py of femkit's is loaded."""
    suite = tmp_path / name
    suite.mkdir()
    (suite / "pytest.ini").write_text("[pytest]\n")
    for file, text in files.items():
        (suite / file).write_text(text)
    return suite


def a_runner(tmp_path: Path) -> Path:
    """The runner and its plugin copied into a folder of the test's own — run there, they keep their
    log and lock under it, as they do under the checkout."""
    repo = tmp_path / "repo"
    (repo / "tools").mkdir(parents=True)
    for name in ("__init__.py", "testrun.py", "progress_plugin.py"):
        shutil.copy(REPO / "tools" / name, repo / "tools" / name)
    return repo


def started(repo: Path, *words: str, **popen) -> subprocess.Popen:
    """The copied runner, run in one process — as a process of its own."""
    return subprocess.Popen([sys.executable, str(repo / "tools" / "testrun.py"), "run", "--workers", "1", *words],
                            cwd=repo, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, **popen)


#: A test that waits until the test opens its gate, so a run can be caught while it goes.
GATED = ("import pathlib, time\n"
         "def test_a():\n    pass\n"
         "def test_b():\n"
         "    while not pathlib.Path({gate!r}).exists():\n        time.sleep(0.05)\n")


def begun(log: Path, nodeid_end: str) -> bool:
    return any(r.get("event") == "begin" and r["nodeid"].endswith(nodeid_end) for r in testrun.read_records(str(log)))


def gone(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    return False


def test_a_session_the_runner_did_not_start_is_refused_before_femkit_loads():
    """Fails if pytest started by hand on femkit's suite runs at all — before femkit is imported and
    the person's manager asked, which a tripwire would catch here — or refuses without naming the
    runner's command for what was asked (testing.md § 4.1; the person, 2026-11-29: "make sure our
    test will always stay with this script rather than using handcrafted test code")."""
    env = {k: v for k, v in os.environ.items() if k != testrun.MARK}
    p = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--co", "-q",
                        "tests/basic/test_units.py"], cwd=REPO, env=env, capture_output=True, text=True, timeout=120)
    assert p.returncode == 4, p.stdout + p.stderr
    assert "python tools/testrun.py run tests/basic/test_units.py -- -p no:cacheprovider --co -q" in p.stderr
    assert "test_units.py::" not in p.stdout


def test_the_runner_marks_the_session_it_starts(tmp_path, monkeypatch):
    """Fails if the pytest the runner starts lacks the mark the suite's conftest.py admits it by, so
    every run through the runner would be refused (testing.md § 4.1)."""
    monkeypatch.delenv(testrun.MARK)
    in_process(tmp_path, monkeypatch)
    suite = a_suite(tmp_path, {"test_mark.py": f"import os\ndef test_marked():\n    assert os.environ.get({testrun.MARK!r})\n"})
    assert testrun.main(["run", str(suite), "--workers", "1"]) == 0
    assert testrun.summarise("custom", testrun.progress_path("custom"))["state"] == "done"


def test_a_runner_killed_alone_keeps_its_tier_run_locked_until_pytest_ends(tmp_path):
    """Fails if a runner killed on its own frees its tier run's lock while its pytest still runs —
    a second run would start beside it and the edit guard would see no run (testing.md § 4.3:
    "The lock lives as long as the run")."""
    repo, gate = a_runner(tmp_path), tmp_path / "gate"
    suite = a_suite(tmp_path, {"test_g.py": GATED.format(gate=str(gate))})
    log, lock = repo / ".test-progress" / "custom.jsonl", repo / ".test-progress" / "custom.lock"
    runner, pid = started(repo, str(suite)), None
    try:
        assert wait_until(lambda: begun(log, "test_b"), timeout=60)
        pid = next(r["pid"] for r in testrun.read_records(str(log)) if r["event"] == "start")
        runner.kill()
        runner.wait()
        assert testrun.lock_held(str(lock)) is True
        second = started(repo, str(suite))
        assert second.wait(timeout=60) == 2 and "already running" in second.stderr.read()
        gate.touch()
        assert wait_until(lambda: gone(pid), timeout=60)
        assert testrun.lock_held(str(lock)) is False
    finally:
        gate.touch()
        if pid and not gone(pid):
            os.kill(pid, signal.SIGKILL)


def test_a_runner_told_to_stop_stops_pytest_and_the_run_reads_partial(tmp_path):
    """Fails if a runner sent a terminate signal dies and leaves its pytest running on with no one
    reading it, instead of passing one interrupt on — pytest then stops the test going, prints its
    summary and writes `done` — so the run reads `partial`, interrupted (testing.md § 4.3)."""
    repo, gate = a_runner(tmp_path), tmp_path / "gate"
    suite = a_suite(tmp_path, {"test_g.py": GATED.format(gate=str(gate))})
    log = repo / ".test-progress" / "custom.jsonl"
    runner, pid = started(repo, str(suite)), None
    try:
        assert wait_until(lambda: begun(log, "test_b"), timeout=60)
        pid = next(r["pid"] for r in testrun.read_records(str(log)) if r["event"] == "start")
        runner.terminate()
        assert runner.wait(timeout=60) == 2
        s = testrun.summarise("custom", str(log))
        assert (s["state"], s["ran"], s["collected"]) == ("partial", 1, 2), s
        assert "interrupted" in s["why"]
        assert "KeyboardInterrupt" in Path(testrun.console_path(str(log))).read_text()
    finally:
        gate.touch()
        if pid and not gone(pid):
            os.kill(pid, signal.SIGKILL)


def test_pytest_killed_under_a_live_runner_is_closed_by_the_runner(tmp_path, monkeypatch):
    """Fails if pytest killed outright — no `done` of its own — leaves its run unclosed under a runner
    that saw it die, so it reads `abandoned`, a fragment of unknown end, instead of `partial`, killed
    by the signal named (testing.md § 4.2: "The runner closes its run")."""
    in_process(tmp_path, monkeypatch)
    suite = a_suite(tmp_path, {"test_k.py": ("import os, signal\ndef test_a():\n    pass\n"
                                             "def test_killed():\n    os.kill(os.getpid(), signal.SIGKILL)\n"
                                             "def test_c():\n    pass\n")})
    assert testrun.main(["run", str(suite), "--workers", "1"]) == 128 + signal.SIGKILL
    s = testrun.summarise("custom", testrun.progress_path("custom"))
    assert (s["state"], s["ran"], s["collected"]) == ("partial", 1, 3), s
    assert f"killed by signal {int(signal.SIGKILL)}" in s["why"]


def test_a_session_stopped_before_its_plugin_starts_reads_unusable_naming_its_exit(tmp_path, monkeypatch):
    """Fails if a pytest that stops before its plugin starts — here a conftest.py that refuses, as
    femkit's own refuses a session the runner did not start — leaves no log, so `status` reads the
    tier run as having no data, or reads it as anything but `unusable` with pytest's exit named
    (testing.md § 4.2: "a `start` where pytest wrote none")."""
    in_process(tmp_path, monkeypatch)
    suite = a_suite(tmp_path, {"conftest.py": "raise SystemExit(4)\n", "test_x.py": "def test_x():\n    pass\n"})
    assert testrun.main(["run", str(suite), "--workers", "1"]) == 4
    s = testrun.summarise("custom", testrun.progress_path("custom"))
    assert s["state"] == "unusable" and "exit 4" in s["why"] and "custom.out" in s["why"], s


def test_a_file_that_fails_to_collect_leaves_the_run_partial_naming_the_file(tmp_path, monkeypatch, capsys):
    """Fails if a one-process run that a broken file stopped before any test reads as anything but
    `partial`, with the collection named as the cause and the file, with its error, among the
    failures — or if the runner ends on pytest's console text instead of what the log says, each
    failure with its recorded reason, the log's path, and the next step (testing.md §§ 4, 4.4)."""
    progress = in_process(tmp_path, monkeypatch)
    suite = a_suite(tmp_path, {"test_ok.py": "def test_ok():\n    pass\n", "test_broken.py": "import no_such_module\n"})
    assert testrun.main(["run", str(suite), "--workers", "1"]) == 2
    s = testrun.summarise("custom", testrun.progress_path("custom"))
    assert (s["state"], s["ran"], s["collected"]) == ("partial", 0, 1), s
    assert "failed to collect" in s["why"]
    assert any(n == "test_broken.py" and "no_such_module" in why for n, why in s["failed_ids"]), s
    ending = capsys.readouterr().out.split("[testrun] what the log says:\n")[1]
    assert ending.startswith("[custom] PARTIAL: not a suite result"), ending
    assert f"log: {progress / 'custom.jsonl'}" in ending
    assert "FAIL test_broken.py\n         -> " in ending and "no_such_module" in ending
    assert ending.rstrip().endswith("after a fix: python tools/testrun.py run lf")


def test_one_run_at_a_time_per_checkout(tmp_path, monkeypatch, capsys):
    """Fails if a second run of any tier run starts in a checkout where a run is going — two runs
    share its cores, and the slower one's evidence suffers — instead of being refused, naming the
    run going (testing.md § 4.3: "One run at a time per checkout")."""
    progress = in_process(tmp_path, monkeypatch)
    progress.mkdir()
    write_log(progress / "basic.jsonl", [start(pid=os.getpid()), COLLECTED])
    going = [testrun.acquire_lock(testrun.CHECKOUT, str(progress)), testrun.acquire_lock("basic", str(progress))]
    try:
        assert testrun.main(["run", str(a_suite(tmp_path, {"test_a.py": "def test_a():\n    pass\n"}))]) == 2
    finally:
        for held in going:
            held.close()
    said = capsys.readouterr().err
    assert "already running in this checkout (basic)" in said and "one run at a time" in said, said
    assert not (progress / "custom.jsonl").exists()


def test_a_whole_tier_is_not_run_twice_on_the_same_code(tmp_path):
    """Fails if a whole tier runs again on the very code its last finished run was of — a second
    full run that can tell nothing new — or if a change, or `--again`, does not let it run (testing.md
    § 4: "never two full runs back to back")."""
    repo = a_runner(tmp_path)
    (repo / "tests" / "basic").mkdir(parents=True)
    (repo / "tests" / "basic" / "test_x.py").write_text("def test_x():\n    pass\n")
    (repo / "pytest.ini").write_text("[pytest]\n")
    (repo / ".gitignore").write_text(".test-progress/\n__pycache__/\n.pytest_cache/\n")
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)

    def run(*words):
        p = started(repo, "basic", *words)
        out, err = p.communicate(timeout=120)
        return p.returncode, err

    assert run()[0] == 0
    rc, err = run()
    assert rc == 2 and "finished on this very code" in err, err
    assert run("--again")[0] == 0
    (repo / "tests" / "basic" / "test_x.py").write_text("def test_x():\n    assert True\n")
    assert run()[0] == 0


def test_a_console_and_log_that_cannot_be_written_never_stop_the_run(tmp_path):
    """Fails if the runner dies when its console text or its log cannot be written — every file it
    writes is held at size 0 here, as on a full disk — instead of relaying the run to the end,
    returning pytest's exit and saying what it could not keep (testing.md § 4.2: "The full text").
    pytest itself is told to write no file of its own — no captured output, no cache — so that the
    run it relays can pass under the same limit."""
    import resource
    repo = a_runner(tmp_path)
    suite = a_suite(tmp_path, {"test_a.py": "def test_a():\n    pass\n"})

    def full():
        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))

    runner = started(repo, str(suite), "--", "-s", "-p", "no:cacheprovider", preexec_fn=full)
    out, err = runner.communicate(timeout=120)
    assert runner.returncode == 0, out + err
    assert "1 passed" in out
    assert "console text could not be kept" in err and "progress log could not be kept" in err


def test_a_history_entry_that_cannot_be_made_refuses_the_run(tmp_path, monkeypatch):
    """Fails if a run whose predecessor's log cannot be moved into `history/` runs anyway and writes
    over it (testing.md § 4.2: "When the move fails ... the run is refused")."""
    progress = in_process(tmp_path, monkeypatch)
    progress.mkdir()
    (progress / "history").write_text("a file where the folder would be\n")
    log = write_log(progress / "custom.jsonl", [start(), COLLECTED, rec("a"), rec("b"), done()])
    (progress / "custom.out").write_text("its console text\n")
    before = log.read_text()
    assert testrun.main(["run", str(a_suite(tmp_path, {"test_a.py": "def test_a():\n    pass\n"}))]) == 2
    assert log.read_text() == before and (progress / "custom.out").read_text() == "its console text\n"


def test_a_killed_runs_log_and_console_text_are_kept_whole_by_the_next_run(tmp_path, monkeypatch):
    """Fails if the run after one that was killed — its runner and pytest gone, no `done` — writes
    over its console text, or keeps its log anywhere but whole in `history/` (testing.md § 4.2)."""
    progress = in_process(tmp_path, monkeypatch)
    progress.mkdir()
    log = write_log(progress / "custom.jsonl", [start(), COLLECTED, rec("a")])
    killed = log.read_text()
    (progress / "custom.out").write_text("the killed run's traceback\n")
    assert testrun.main(["run", str(a_suite(tmp_path, {"test_a.py": "def test_a():\n    pass\n"})), "--workers", "1"]) == 0
    [(name, kept)] = testrun.kept_runs(str(progress))
    assert Path(kept).read_text() == killed
    assert Path(testrun.console_path(kept)).read_text() == "the killed run's traceback\n"
    assert testrun.summarise(name, kept)["state"] == "abandoned"
    assert testrun.summarise("custom", str(log))["state"] == "done"


def test_a_spread_run_carries_plain_ids_into_pytests_last_failed_list(tmp_path, monkeypatch):
    """Fails if a failure in a grouped file reaches pytest's last-failed list with xdist's `@group`
    suffix, which no collected test matches, so `run lf` reruns every test (testing.md § 4.6: "IDs
    are plain everywhere")."""
    in_process(tmp_path, monkeypatch)
    suite = a_suite(tmp_path, {"test_g.py": ("import pytest\npytestmark = pytest.mark.xdist_group('g')\n"
                                             "def test_ok():\n    pass\ndef test_bad():\n    assert False\n"),
                               "test_h.py": "def test_free():\n    pass\n"})
    assert testrun.main(["run", str(suite), "--workers", "2"]) == 1
    s = testrun.summarise("custom", testrun.progress_path("custom"))
    assert (s["state"], s["ran"], s["failed"]) == ("done", 3, 1), s
    lastfailed = json.loads((suite / ".pytest_cache" / "v" / "cache" / "lastfailed").read_text())
    assert set(lastfailed) == {"test_g.py::test_bad"}


def test_a_spread_run_starts_the_tests_that_tell_most_first(tmp_path, monkeypatch):
    """Fails if a spread run is not handed out in the order of § 4.6 — the last run's failures first,
    then tests with no record, then the slowest, a group as one in its own order — from each test's
    most recent record in the kept logs, written once for every worker (testing.md § 4.6; the
    person, 2026-11-29: "i don't want to waste time on waiting on tests")."""
    progress = in_process(tmp_path, monkeypatch)
    (progress / "history").mkdir(parents=True)
    old = [start(), {**COLLECTED, "n": 6}, rec("test_o.py::test_failed", "failed", duration=0.1),
           rec("test_o.py::test_slow", duration=9.0), rec("test_o.py::test_fast", "failed", duration=0.1),
           rec("test_o.py::test_g1", duration=1.0), rec("test_o.py::test_g2", duration=3.0), done(1)]
    write_log(progress / "history" / "custom-19700101T000000Z.jsonl", old)
    write_log(progress / "basic.jsonl", [{**r, "time": 200.0} for r in             # newer: its records win
                                         [start(), COLLECTED, rec("test_o.py::test_fast", duration=0.2),
                                          rec("test_o.py::test_slow", duration=5.0), done()]])
    assert testrun.recorded(str(progress)) == {
        "failed": ["test_o.py::test_failed"],
        "durations": {"test_o.py::test_failed": 0.1, "test_o.py::test_slow": 5.0, "test_o.py::test_fast": 0.2,
                      "test_o.py::test_g1": 1.0, "test_o.py::test_g2": 3.0}}
    suite = a_suite(tmp_path, {"test_o.py": (
        "import pytest\n"
        "def test_fast():\n    pass\n"
        "@pytest.mark.xdist_group('g')\ndef test_g1():\n    pass\n"
        "@pytest.mark.xdist_group('g')\ndef test_g2():\n    pass\n"
        "def test_new():\n    pass\n"
        "def test_slow():\n    pass\n"
        "def test_failed():\n    pass\n")})
    assert testrun.main(["run", str(suite), "--workers", "2"]) == 0
    order = progress / "custom.order.json"
    assert json.loads(order.read_text())["failed"] == ["test_o.py::test_failed"]
    log = tmp_path / "ordered.jsonl"                     # one process reading that file: the order, seen whole
    subprocess.run([sys.executable, "-m", "pytest", str(suite), "-p", "tools.progress_plugin", f"--progress-file={log}",
                    f"--progress-order={order}", "-p", "no:cacheprovider", "-q"],
                   cwd=suite, env={**os.environ, "PYTHONPATH": str(REPO)}, capture_output=True, timeout=120)
    assert [r["nodeid"].split("::")[1] for r in testrun.read_records(str(log)) if r["event"] == "begin"] == [
        "test_failed", "test_new", "test_slow", "test_g1", "test_g2", "test_fast"]


def test_pytests_own_options_follow_the_selection_as_given(tmp_path, monkeypatch):
    """Fails if pytest's own options after `--` are moved among the paths — `-k` then takes the next
    option as its expression — or a run given them is logged under a tier's name (testing.md § 4.1)."""
    in_process(tmp_path, monkeypatch)
    suite = a_suite(tmp_path, {"test_s.py": "def test_a():\n    pass\ndef test_b():\n    pass\ndef test_c():\n    pass\n"})
    assert testrun.main(["run", str(suite), "--workers", "1", "--", "-k", "test_a or test_b", "-x"]) == 0
    s = testrun.summarise("custom", testrun.progress_path("custom"))
    assert (s["state"], s["ran"], s["collected"]) == ("done", 2, 2), s
    assert testrun.select("basic", [], 3, ["-k", "x"])[1] == "custom"


def test_status_names_the_slowest_tests_and_reads_every_kept_run(tmp_path, monkeypatch, capsys):
    """Fails if `status` does not name a finished run's slowest tests, its log, its console text and
    its kept runs — what a report cites — or `status --history` does not read each kept run as
    `status` reads a log (testing.md §§ 4, 4.2, 4.4)."""
    monkeypatch.setattr(testrun, "PROGRESS_DIR", str(tmp_path))
    write_log(tmp_path / "basic.jsonl", [start(), COLLECTED, rec("t.py::quick", duration=0.1),
                                         rec("t.py::slow", duration=42.0), done()])
    (tmp_path / "history").mkdir()
    write_log(tmp_path / "history" / "basic-19700101T000000Z.jsonl", [start(), COLLECTED, rec("a")])
    testrun.main(["status", "basic"])
    said = capsys.readouterr().out
    assert "slowest: 42.0s t.py::slow" in said
    assert (f"log: {tmp_path / 'basic.jsonl'}  console text: {tmp_path / 'basic.out'}  "
            f"kept runs: 1 in {tmp_path / 'history'}") in said
    assert testrun.main(["status", "--history"]) == 0
    assert "[basic-19700101T000000Z] abandoned | 1/2 ran" in capsys.readouterr().out
