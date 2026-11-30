"""The pytest plugin that writes a tier run's progress log (testing.md § 4.2).

One record per result, and one as each test begins, written at once, so the
log is current while the run goes. A log is emptied only when its last record
is `done`; otherwise the new run appends its own `start` after it, so a live
or killed run's records are never wiped. A record that cannot be written is
counted, and `done` carries the count. A run spread over xdist workers has one
writer: the process the runner started. Workers stay silent; their results are
relayed to it, their IDs made plain before anything reads them, and each
orders its collection from the one file the runner wrote (§ 4.6).
"""

from __future__ import annotations

import json
import os
import time

import pytest

from tools.testrun import code_now

_STATE = {"path": None, "run": None, "collected": False, "lost": 0, "cut": False}


def pytest_addoption(parser):
    parser.addoption("--progress-file", action="store", default=None, help="the tier run's progress log")
    parser.addoption("--progress-run", action="store", default=None, help="the run's ID, given by the runner")
    parser.addoption("--progress-order", action="store", default=None,
                     help="the recorded failures and durations a spread run is ordered by (testing.md § 4.6)")


def _write(record: dict) -> None:
    path = _STATE["path"]
    if not path:
        return
    record["run"] = _STATE["run"]
    record.setdefault("time", time.time())
    # After a write that failed, a newline first: the failed one may have left half a line.
    text = ("\n" if _STATE["cut"] else "") + json.dumps(record) + "\n"
    try:
        with open(path, "a") as fh:
            fh.write(text)
        _STATE["cut"] = False
    except OSError:
        _STATE["lost"] += 1   # logging never stops a run; `done` says how much is missing
        _STATE["cut"] = True


def _previous_run_finished(path: str) -> bool:
    try:
        with open(path) as fh:
            last = None
            for line in fh:
                if line.strip():
                    last = line
    except OSError:
        return True
    if last is None:
        return True
    try:
        return json.loads(last).get("event") == "done"
    except json.JSONDecodeError:
        return False


def pytest_configure(config):
    if hasattr(config, "workerinput"):
        return  # a worker is not a writer
    path = config.getoption("--progress-file")
    if not path:
        return
    run = config.getoption("--progress-run") or f"{os.getpid()}-{time.time_ns()}"
    _STATE.update(path=path, run=run, collected=False, lost=0, cut=False)
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        if _previous_run_finished(path):
            open(path, "w").close()
    except OSError:
        pass  # the writes below count what is lost
    _write({"event": "start", "pid": os.getpid(), "code": code_now(),
            "asked": [str(a) for a in config.args]})


def _collected(n: int) -> None:
    if not _STATE["collected"]:
        _STATE["collected"] = True
        _write({"event": "collected", "n": n})


def pytest_collection_finish(session):
    if not hasattr(session.config, "workerinput"):
        _collected(len(session.items))


@pytest.hookimpl(optionalhook=True)
def pytest_xdist_node_collection_finished(node, ids):
    # Every worker collects the whole run and xdist refuses workers that
    # disagree, so the first worker's count is the run's.
    _collected(len(ids))


def plain(nodeid: str) -> str:
    """The ID without xdist's `@group` suffix, which pytest does not accept back (§ 4.6).

    The suffix follows the whole ID; an `@` inside a parameter ID (`test_x[a@b]`)
    is followed by its closing bracket and stays.
    """
    head, at, tail = nodeid.rpartition("@")
    return head if at and not any(c in tail for c in "[]:") else nodeid


def ordered(items: list, recorded: dict) -> list:
    """The tests that tell most first (§ 4.6): those whose last record failed, then those with no
    record, then the rest, slowest first. A group (`xdist_group`) is placed as one, by its tests'
    total time, its tests in their order; ties keep the collection's order."""
    failed, durations = set(recorded.get("failed", ())), recorded.get("durations", {})
    units: dict[tuple, list] = {}
    for item in items:
        mark = item.get_closest_marker("xdist_group")
        group = (mark.args[0] if mark.args else mark.kwargs.get("name", "default")) if mark else None
        units.setdefault(("group", group) if mark else ("test", item.nodeid), []).append(item)

    def rank(unit: list) -> tuple:
        ids = [plain(item.nodeid) for item in unit]
        if any(n in failed for n in ids):
            return (0, 0.0)
        if any(n not in durations for n in ids):
            return (1, 0.0)
        return (2, -sum(durations[n] or 0.0 for n in ids))

    return [item for unit in sorted(units.values(), key=rank) for item in unit]


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(session, config, items):
    # Every worker reads the one file the runner wrote before the run, so all agree on the order.
    path = config.getoption("--progress-order")
    if not path:
        return
    try:
        with open(path) as fh:
            recorded = json.load(fh)
    except (OSError, ValueError):
        return
    items[:] = ordered(items, recorded)


def _reason(report) -> str:
    """The first of pytest's `E` lines — the exception and its message — else the last line (§ 4.2)."""
    lines = [ln for ln in (report.longreprtext or "").splitlines() if ln.strip()]
    errors = [ln[1:].strip() for ln in lines if ln.startswith("E ")]
    return (errors[0] if errors else lines[-1] if lines else "")[:300]


def _outcome_and_reason(report) -> tuple[str, str]:
    if report.outcome == "failed":
        return "failed", _reason(report)
    if report.outcome == "skipped" and hasattr(report, "wasxfail"):
        return "xfailed", str(report.wasxfail)[:300]
    if report.outcome == "skipped":
        longrepr = report.longrepr
        said = longrepr[2] if isinstance(longrepr, tuple) else str(longrepr)
        return "skipped", said.removeprefix("Skipped: ")[:300]
    return report.outcome, ""


def pytest_runtest_logstart(nodeid, location):
    _write({"event": "begin", "nodeid": plain(nodeid)})


def pytest_collectreport(report):
    # a file that fails to import, or skips itself whole: its tests never exist
    if report.failed or report.skipped:
        outcome, reason = _outcome_and_reason(report)
        _write({"event": "collect", "nodeid": plain(report.nodeid), "outcome": outcome, "reason": reason})


@pytest.hookimpl(tryfirst=True)
def pytest_runtest_logreport(report):
    # A result relayed from a worker carries `node`; its ID loses xdist's group suffix here, first,
    # so the terminal's summary and pytest's last-failed list read it plain too (§ 4.6).
    if getattr(report, "node", None) is not None:
        report.nodeid = plain(report.nodeid)
    # The call of every test; a setup that failed or skipped; a teardown that
    # failed (where the session canaries fire); and a worker crash, which xdist
    # reports under none of the three phases.
    is_call = report.when == "call"
    is_setup_end = report.when == "setup" and report.outcome in ("failed", "skipped")
    is_teardown_failure = report.when == "teardown" and report.outcome == "failed"
    is_crash = report.when not in ("setup", "call", "teardown")
    if not (is_call or is_setup_end or is_teardown_failure or is_crash):
        return
    outcome, reason = _outcome_and_reason(report)
    nodeid = report.nodeid + (" [teardown]" if is_teardown_failure else "")
    _write({"event": "test", "nodeid": nodeid, "outcome": outcome,
            "duration": round(getattr(report, "duration", 0.0), 2), "reason": reason})


def pytest_sessionfinish(session, exitstatus):
    if not hasattr(session.config, "workerinput"):
        _write({"event": "done", "exitstatus": int(exitstatus), **({"lost": _STATE["lost"]} if _STATE["lost"] else {})})
