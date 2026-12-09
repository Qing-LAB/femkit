#!/usr/bin/env python
"""Run a test tier with a live progress log, and say what the log supports.

    python tools/testrun.py run basic                  # the default tier, over the cores
    python tools/testrun.py run web                    # inside the web environment, where `femkit web test` starts it: testing.md § 4.1
    python tools/testrun.py run field                  # this machine's manager and scheduler
    python tools/testrun.py run engine                 # installed engines, on the person's word
    python tools/testrun.py run tests/basic/test_x.py  # a targeted set: the tier run `custom`
    python tools/testrun.py run tests/basic/test_x.py::test_y   # one test, likewise
    python tools/testrun.py run tests/basic -- -k words -x      # pytest's own options after `--`
    python tools/testrun.py run lf                     # only the last run's failures
    python tools/testrun.py run basic --again          # a tier again on unchanged code: the machine changed
    python tools/testrun.py status [TIER_RUN] [--fails]  # what each tier run's log supports saying
    python tools/testrun.py status --history [TIER_RUN]  # every kept run, one line each
    python tools/testrun.py failed TIER_RUN            # failed test IDs, to pass back to pytest

A tier run is what one log and one lock are kept for: a tier, `custom` (a targeted set, or any run
given pytest's own options) or `lf`; one run goes at a time in a checkout. The runner enters no
environment: it runs where it is started — the control environment, or, for the web tier, the web
environment, where `femkit web test` starts it through the manager's own `run` (or that `run`
typed by hand, where femkit itself cannot start), so its activation, and the hook the developer
tools' browser step left, apply to the tests. femkit's suite runs only
through this runner: it marks the pytest it starts with `FEMKIT_TESTRUN`, and tests/conftest.py
refuses a session without it. The discipline it holds is docs/contracts/testing.md § 4.

The contract is docs/contracts/testing.md § 4. This file and its plugin use
the standard library and pytest only, and import nothing from femkit: the
instrument that reports femkit's failures must keep working when femkit is
broken.
"""

from __future__ import annotations

import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import shlex
import signal
import subprocess
import sys
import time
from collections import Counter
from contextlib import contextmanager
from datetime import datetime

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRESS_DIR = os.path.join(REPO, ".test-progress")

TIERS = {"basic": "tests/basic", "web": "tests/web", "field": "tests/field", "engine": "tests/engine"}
ONE_PROCESS = {"field", "engine"}  # no two installs or calculations compete (§ 4.6)

#: A log silent this long belongs to a run that is not writing any more, or, its lock held, to a
#: run that hangs (§ 4.4).
SILENCE_LIMIT = 30 * 60

#: A tier run's states that are not a suite result (§ 4.4).
UNTRUSTED = {"unusable", "interleaved", "partial", "unexplained", "stalled", "abandoned"}

#: Set on the pytest process the runner starts, the run's ID; tests/conftest.py refuses a session
#: without it (§ 4.1). femkit never reads it.
MARK = "FEMKIT_TESTRUN"

HISTORY = "history"   # the folder under the progress folder every run's log is kept in (§ 4.2)
CHECKOUT = "checkout"  # the lock every run holds for the whole checkout: one run at a time (§ 4.3)


def refusal(asked: list[str]) -> str:
    """What a pytest session the runner did not start prints before it stops (§ 4.1): the runner's
    command for what was asked — its paths as targets, its options after `--` — and the others."""
    paths = [a for a in asked if not a.startswith("-") and os.path.exists(a.split("::", 1)[0])]
    options = [a for a in asked if a not in paths]
    words = ["python", "tools/testrun.py", "run", *(paths or ["basic"]), *(["--", *options] if options else [])]
    return ("refused: femkit's tests run only through its runner, which keeps every run's log and spreads\n"
            "the tests over the cores (docs/contracts/testing.md § 4.1). From the repository root, in the\n"
            "tier's environment, what you asked is:\n"
            f"    {' '.join(shlex.quote(w) for w in words)}\n"
            "and then:\n"
            "    python tools/testrun.py status --fails\n")


# ------------------------------------------------------------------ the code

def code_now(repo: str | None = None) -> str | None:
    """Digest of every file git would keep — tracked, and untracked but not
    ignored — by name and bytes, a link by its target; None where git cannot
    list them. The person's git settings are left out (§ 4.5)."""
    repo = repo or REPO
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
    try:
        listed = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
            cwd=repo, env=env, capture_output=True, timeout=60, check=True,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    digest = hashlib.sha256()
    for name in sorted(set(listed.split(b"\0")) - {b""}):
        path = os.path.join(repo, os.fsdecode(name))
        if os.path.islink(path):
            digest.update(name + b"\0" + os.fsencode(os.readlink(path)))
        elif os.path.isfile(path):
            digest.update(name + b"\0")
            with open(path, "rb") as fh:
                for block in iter(lambda: fh.read(1 << 20), b""):
                    digest.update(block)
    return digest.hexdigest()


# ------------------------------------------------------------------ paths, the lock and the history

def default_workers() -> int:
    """Every core but one, at most 8 (§ 4.6)."""
    return min(8, max(1, (os.cpu_count() or 1) - 1))


def progress_path(tier_run: str, root: str | None = None) -> str:
    return os.path.join(root or PROGRESS_DIR, f"{tier_run}.jsonl")


def _lock_path(tier_run: str, root: str | None = None) -> str:
    return os.path.join(root or PROGRESS_DIR, f"{tier_run}.lock")


def _order_path(tier_run: str, root: str | None = None) -> str:
    return os.path.join(root or PROGRESS_DIR, f"{tier_run}.order.json")


def console_path(log: str) -> str:
    """The console text kept beside a log (§ 4.2)."""
    return os.path.splitext(log)[0] + ".out"


def acquire_lock(tier_run: str, root: str | None = None):
    """An exclusive flock for the tier run, or None when another run holds it (§ 4.3).

    The kernel releases it however the process ends, so there is nothing stale
    to detect. The pid written inside only lets a refusal name the holder.
    """
    os.makedirs(root or PROGRESS_DIR, exist_ok=True)
    fh = open(_lock_path(tier_run, root), "a+")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    try:
        fh.seek(0)
        fh.truncate()
        fh.write(str(os.getpid()))
        fh.flush()
    except OSError:
        pass   # a full disk: the lock holds all the same; only a refusal cannot name its holder
    return fh


def _lock_holder(tier_run: str, root: str | None = None) -> int | None:
    try:
        text = open(_lock_path(tier_run, root)).read().strip()
        return int(text) if text else None
    except (OSError, ValueError):
        return None


def held_locks() -> set[tuple[int, int, int]] | None:
    """Every lock the kernel holds now, as (major, minor, inode); None where it keeps no such table."""
    try:
        with open("/proc/locks") as fh:
            rows = fh.read().splitlines()
    except OSError:
        return None
    held = set()
    for row in rows:
        parts = row.split()
        if len(parts) > 5 and parts[1] in ("FLOCK", "POSIX", "OFDLCK"):   # a waiter's row reads `->` there
            try:
                major, minor, inode = parts[5].split(":")
                held.add((int(major, 16), int(minor, 16), int(inode)))
            except ValueError:
                continue
    return held


def lock_held(path: str) -> bool | None:
    """Whether the lock file at ``path`` is held now, read from the kernel's table, never by taking
    it — a probe that took it could refuse a run starting then (§ 4.3); None where it cannot be said."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    held = held_locks()
    if held is None:
        return None
    return (os.major(st.st_dev), os.minor(st.st_dev), st.st_ino) in held


def _first_start(path: str) -> float | None:
    """The time of the log's first `start` record, None where it holds none."""
    for record in read_records(path):
        if record.get("event") == "start":
            return record.get("time")
    return None


def keep_previous(tier_run: str, root: str | None = None) -> list[str]:
    """Move the tier run's log and its console text into `history/`, finished or not, named by the
    moment its first run started, never over a name already taken (§ 4.2). Called holding the tier
    run's lock, so no run of it is writing them. Raises OSError where they cannot be moved: the run
    is then refused, so nothing writes over them. Returns the paths kept."""
    log = progress_path(tier_run, root)
    sources = [(src, suffix) for src, suffix in ((log, ".jsonl"), (console_path(log), ".out")) if os.path.isfile(src)]
    if not sources:
        return []
    started = _first_start(log) if os.path.isfile(log) else None
    if started is None:
        started = os.path.getmtime(sources[0][0])
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(started))
    folder = os.path.join(root or PROGRESS_DIR, HISTORY)
    os.makedirs(folder, exist_ok=True)
    base, n = os.path.join(folder, f"{tier_run}-{stamp}"), 1
    while any(os.path.lexists(base + suffix) for suffix in (".jsonl", ".out")):
        n += 1
        base = os.path.join(folder, f"{tier_run}-{stamp}-{n}")
    kept = []
    for src, suffix in sources:
        os.replace(src, base + suffix)
        kept.append(base + suffix)
    return kept


#: A kept run's name: the tier run, the moment its first run started, and a count after a name taken.
_KEPT = re.compile(r"^(?P<tier_run>.+)-(?P<stamp>\d{8}T\d{6}Z)(?:-(?P<n>\d+))?\.jsonl$")


def kept_runs(root: str | None = None, tier_run: str | None = None) -> list[tuple[str, str]]:
    """(name, path) of every kept log, oldest first; only ``tier_run``'s where one is named."""
    folder = os.path.join(root or PROGRESS_DIR, HISTORY)
    try:
        names = os.listdir(folder)
    except OSError:
        return []
    found = []
    for name in names:
        m = _KEPT.match(name)
        if m and (tier_run is None or m["tier_run"] == tier_run):
            found.append(((m["stamp"], int(m["n"] or 1), m["tier_run"]), name[:-6], os.path.join(folder, name)))
    return [(name, path) for _, name, path in sorted(found)]


def recorded(root: str | None = None) -> dict:
    """Each test's most recent record in the kept logs — each tier run's current log and its newest
    kept run (§ 4.6): the IDs whose last record failed, and each test's last duration."""
    root = root or PROGRESS_DIR
    newest = {}
    for name, path in kept_runs(root):
        newest[_KEPT.match(os.path.basename(path))["tier_run"]] = path      # oldest first: the last wins
    try:
        current = [os.path.join(root, f) for f in os.listdir(root) if f.endswith(".jsonl")]
    except OSError:
        current = []
    last, durations = {}, {}
    for path in [*newest.values(), *current]:
        for r in read_records(path):
            if r.get("event") != "test" or "nodeid" not in r:
                continue
            nodeid, when = r["nodeid"].removesuffix(" [teardown]"), r.get("time", 0)
            if nodeid not in last or when >= last[nodeid][0]:
                last[nodeid] = (when, r.get("outcome"))
            if not r["nodeid"].endswith(" [teardown]") and when >= durations.get(nodeid, (-1, 0))[0]:
                durations[nodeid] = (when, r.get("duration", 0.0))
    return {"failed": sorted(n for n, (_, outcome) in last.items() if outcome == "failed"),
            "durations": {n: d for n, (_, d) in durations.items()}}


def write_order(tier_run: str, root: str | None = None) -> str | None:
    """The spread run's order, written once under the lock for every worker to read (§ 4.6); None,
    said, where it cannot be written: the run then keeps pytest's collection order."""
    path = _order_path(tier_run, root)
    try:
        with open(path + ".tmp", "w") as fh:
            json.dump(recorded(root), fh)
        os.replace(path + ".tmp", path)
    except OSError as exc:
        print(f"[testrun] the order could not be written ({exc}); the run keeps pytest's collection order",
              file=sys.stderr)
        return None
    return path


# ------------------------------------------------------------------ reading a log

def read_records(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    out = []
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue  # a half-written line: a live read, or a run killed or out of space mid-write
            if isinstance(record, dict):
                out.append(record)
    return out


def _writer_is_alive(start: dict, path: str, now: float) -> bool:
    """A missing process settles it; a live pid does not (pids are reused), so
    the log's own clock decides (§ 4.4)."""
    pid = start.get("pid")
    if isinstance(pid, int):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except OSError:
            pass
    try:
        return now - os.path.getmtime(path) < SILENCE_LIMIT
    except OSError:
        return False


def _life(start: dict, path: str, now: float) -> str:
    """`alive`, `silent` — its lock held and its log silent past the limit — or `gone` (§ 4.4)."""
    if lock_held(os.path.splitext(path)[0] + ".lock"):
        try:
            quiet = now - os.path.getmtime(path)
        except OSError:
            quiet = 0.0
        return "silent" if quiet >= SILENCE_LIMIT else "alive"
    return "alive" if _writer_is_alive(start, path, now) else "gone"


def _ended_by(rc: int) -> str:
    return f"killed by signal {-rc}" if rc < 0 else f"exit {rc}"


def summarise(tier_run: str, path: str, now: float | None = None) -> dict:
    """What the log's last generation supports saying: one closed table (§ 4.4)."""
    now = time.time() if now is None else now
    records = read_records(path)
    if not records:
        return {"tier_run": tier_run, "state": "no-data", "path": path}
    starts = [i for i, r in enumerate(records) if r.get("event") == "start"]
    if not starts:
        return {"tier_run": tier_run, "state": "unusable", "path": path,
                "why": "no `start` record: the log was cut under a writer; what is left is a fragment"}
    gen = records[starts[-1]:]
    run_id = gen[0].get("run")
    strays = {r.get("run") for r in gen} - {run_id}
    collected = next((r.get("n") for r in gen if r.get("event") == "collected"), None)
    done = next((r for r in gen if r.get("event") == "done"), None)
    tests = [r for r in gen if r.get("event") == "test" and "nodeid" in r]
    results = [r for r in gen if r.get("event") in ("test", "collect") and "nodeid" in r]
    counts = Counter(r.get("outcome") for r in results)
    # `ran` counts distinct tests, not records: a teardown failure or a crash
    # reported against a test that already has a record is not a second test.
    ran = len({r["nodeid"] for r in tests if not r["nodeid"].endswith(" [teardown]")})
    start_t = gen[0].get("time", 0)
    last_t = max((r.get("time", start_t) for r in gen), default=start_t)
    ended = {r["nodeid"] for r in tests}
    begun = {r["nodeid"]: r.get("time", start_t) for r in gen if r.get("event") == "begin" and "nodeid" in r}
    in_flight = sorted(((n, round(now - t)) for n, t in begun.items() if n not in ended), key=lambda x: -x[1])
    out = console_path(path)
    rc = done.get("exitstatus") if done else None
    lost = done.get("lost", 0) if done else 0
    broken = [r for r in results if r.get("event") == "collect" and r.get("outcome") == "failed"]
    life = None if done else _life(gen[0], path, now)
    silent = round((now - last_t) / 60)

    if collected is None and life in ("alive", "silent"):
        state, why = ("running", "collecting the tests") if life == "alive" else (
            "stalled", f"collecting the tests, and silent for {silent} min while the run's lock is held")
    elif collected is None and done and gen[0].get("by") == "runner":
        state, why = "unusable", (
            f"pytest wrote no record and ended ({_ended_by(rc)}): it stopped before its plugin started — a "
            f"conftest.py that refused or failed to import, a usage error — or its log could not be written; "
            f"read {out}")
    elif collected is None and done:
        state, why = "unusable", f"pytest ended before its tests were collected ({_ended_by(rc)}); read {out}"
    elif collected is None:
        state, why = "unusable", "no `collected` record: collection never finished, so there is no total"
    elif strays:
        state, why = "interleaved", f"records from {len(strays) + 1} runs share this generation"
    elif done and lost:
        state, why = "unusable", (
            f"{lost} record(s) of this run could not be written (a full disk?): its counts are short; read {out}")
    elif done and ran < collected:
        cause = (f"{len(broken)} file(s) failed to collect, so pytest ran none ({_ended_by(rc)})" if broken and not ran
                 else "interrupted (exit 2)" if rc == 2 else _ended_by(rc))
        state, why = "partial", f"the run stopped after {ran} of {collected} tests: {cause}"
    elif done and rc != 0 and counts["failed"] == 0:
        state, why = "unexplained", (
            f"pytest exited {rc} with no failure recorded: a canary, an internal or a plugin error; read {out}")
    elif done:
        state, why = "done", None
    elif life == "alive":
        state, why = "running", None
    elif life == "silent":
        state, why = "stalled", (
            f"no record for {silent} min while the run's lock is held: a test hangs, or runs past the "
            f"{SILENCE_LIMIT // 60}-minute limit")
    else:
        state, why = "abandoned", f"no `done` record and the writer is gone after {ran} tests: a fragment"

    return {
        "tier_run": tier_run, "state": state, "why": why, "run": run_id, "path": path,
        "exitstatus": rc, "collected": collected, "ran": ran, "lost": lost,
        "passed": counts["passed"], "failed": counts["failed"],
        "skipped": counts["skipped"], "xfailed": counts["xfailed"],
        "not_run": Counter(r.get("reason") or "no reason given" for r in results
                           if r.get("outcome") in ("skipped", "xfailed")),
        "elapsed": round(last_t - start_t, 1), "ran_at": start_t,
        "code": gen[0].get("code"), "asked": gen[0].get("asked") or [],
        "failed_ids": [(r["nodeid"], r.get("reason", "")) for r in results if r.get("outcome") == "failed"],
        "in_flight": in_flight,
        "slowest": [(r["nodeid"], r.get("duration", 0.0))
                    for r in sorted(tests, key=lambda r: -(r.get("duration") or 0.0))[:3]],
    }


def code_verdict(summary: dict, code: str | None) -> str | None:
    """For a `done`: None when it is about this code; `other` or `unknown` otherwise (§ 4.5)."""
    if summary["state"] != "done":
        return None
    if summary["code"] is None or code is None:
        return "unknown"
    return "other" if summary["code"] != code else None


# ------------------------------------------------------------------ commands

def _inside(target: str, tier_dir: str) -> bool:
    path = os.path.normpath(os.path.join(REPO, target.split("::", 1)[0]))
    tier = os.path.normpath(os.path.join(REPO, tier_dir))
    return path == tier or path.startswith(tier + os.sep)


def _last_failed_names_a_file() -> bool:
    path = os.path.join(REPO, ".pytest_cache", "v", "cache", "lastfailed")
    try:
        with open(path) as fh:
            ids = json.load(fh)
    except (OSError, ValueError):
        return False
    return any(os.path.isfile(os.path.join(REPO, nid.split("::", 1)[0])) for nid in ids)


def select(asked: str, targets: list[str], workers: int | None,
           options: list[str] = ()) -> tuple[list[str], str, int]:
    """(pytest selection, tier run, workers) for what was asked (§ 4.3, § 4.6); ``workers`` None where
    none was given. pytest's own options make any run the tier run `custom`, and follow the selection
    as given."""
    if asked == "lf":
        return ["tests", "--last-failed", "--last-failed-no-failures", "none"], "custom" if options else "lf", 1
    if asked in TIERS and not targets:
        return [TIERS[asked]], "custom" if options else asked, 1 if asked in ONE_PROCESS else workers or default_workers()
    # A part of a tier, or any targeted set, is the tier run `custom`, ordered by
    # directory so a subdirectory's conftest binds every file in it.
    sel = sorted(list(targets) if asked in TIERS else [asked, *targets], key=lambda s: (os.path.dirname(s), s))
    if any(_inside(s, TIERS[t]) for s in sel for t in ONE_PROCESS):
        workers = 1  # a part of field or engine is still one process
    elif workers is None and all("::" in s for s in sel):
        workers = 1  # single tests: the workers' start-up outweighs the spread
    return sel, "custom", workers or default_workers()


@contextmanager
def _passing_on(proc: subprocess.Popen):
    """The runner's interrupt, terminate and hang-up, passed on to pytest's process group: the first
    as one interrupt, which pytest ends cleanly, writing its summary and `done`; any later one as a
    kill (§ 4.3). Outside the main thread no handler can be set, and nothing is passed on."""
    sent = []

    def forward(signum, frame):
        try:
            os.killpg(proc.pid, signal.SIGKILL if sent else signal.SIGINT)
        except OSError:
            pass
        sent.append(signum)

    before = {}
    try:
        for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            before[s] = signal.signal(s, forward)
    except ValueError:
        pass
    try:
        yield
    finally:
        for s, handler in before.items():
            signal.signal(s, handler)


def _relay(stream, console) -> dict[str, OSError]:
    """Each line of pytest's output to the terminal and the console text; a place that cannot be
    written any more is dropped and the run goes on (§ 4.2). Returns what could not be kept."""
    unkept: dict[str, OSError] = {}
    for line in stream:
        for what, sink in (("terminal output", sys.stdout), ("console text", console)):
            if sink is None or what in unkept:
                continue
            try:
                sink.write(line)
                sink.flush()
            except OSError as exc:
                unkept[what] = exc
                if sink is sys.stdout:
                    sys.stdout = open(os.devnull, "w")   # the terminal is gone: nothing more is said there
    return unkept


def close_run(log: str, run: str, rc: int, launched: float, asked: list[str]) -> str | None:
    """Append what pytest did not write of its run: a `start` where it wrote none, and `done` with its
    exit status, negative where a signal killed it (§ 4.2). Returns why it could not, or None."""
    mine = [r for r in read_records(log) if r.get("run") == run]
    if any(r.get("event") == "done" for r in mine):
        return None
    records = []
    if not any(r.get("event") == "start" for r in mine):
        records.append({"event": "start", "run": run, "time": launched, "pid": None, "code": None,
                        "asked": asked, "by": "runner"})
    records.append({"event": "done", "run": run, "time": time.time(), "exitstatus": rc, "by": "runner"})
    try:
        with open(log, "a") as fh:   # a newline first: a killed writer may have left half a line
            fh.write("\n" + "".join(json.dumps(r) + "\n" for r in records))
    except OSError as exc:
        return str(exc)
    return None


def cmd_run(args) -> int:
    if args.asked == "lf" and not _last_failed_names_a_file():
        print("[testrun] lf: the last-failed list names no test file here; nothing to rerun.")
        return 0
    sel, tier_run, workers = select(args.asked, args.targets, args.workers, args.options)
    if workers > 1 and importlib.util.find_spec("xdist") is None:
        print("[testrun] refused: spreading the run needs pytest-xdist; use --workers 1", file=sys.stderr)
        return 2

    checkout = acquire_lock(CHECKOUT)
    if checkout is None and not args.force:
        going = [t for t in _known_tier_runs() if lock_held(_lock_path(t))]
        print(f"[testrun] refused: a run is already running in this checkout "
              f"({', '.join(going) or f'pid {_lock_holder(CHECKOUT)}'}): one run at a time per checkout; work in "
              f"parallel goes in a worktree of its own (testing.md § 4.3).", file=sys.stderr)
        print(f"[testrun]   watch it: python tools/testrun.py status {' '.join(going[:1])}".rstrip(), file=sys.stderr)
        return 2
    lock = acquire_lock(tier_run)
    if lock is None or checkout is None:
        holder = _lock_holder(tier_run)
        who = f" (pid {holder})" if holder and lock is None else ""
        if not args.force:
            print(f"[testrun] refused: the tier run {tier_run!r} is already running{who}.", file=sys.stderr)
            print(f"[testrun]   watch it: python tools/testrun.py status {tier_run}", file=sys.stderr)
            return 2
        print(f"[testrun] --force: a {tier_run} run alongside the one going{who}; what they share reads "
              f"interleaved.", file=sys.stderr)

    prog = progress_path(tier_run)
    if lock is not None and args.asked in TIERS and not args.targets and not args.options and not args.again:
        last = summarise(tier_run, prog)
        if last["state"] == "done" and last.get("code") and last["code"] == code_now():
            print(f"[testrun] refused: the last {tier_run} run, {_started(last)}, finished on this very code, so "
                  f"its result stands: python tools/testrun.py status {tier_run} --fails. Run the tests of what "
                  f"you change, or `run lf` after a fix; `--again` runs the tier anyway, when the machine or an "
                  f"environment changed and the code did not (testing.md § 4).", file=sys.stderr)
            return 2
    order = None
    if lock is not None:
        try:
            kept = keep_previous(tier_run)
        except OSError as exc:
            print(f"[testrun] refused: the last {tier_run} run's log could not be kept in "
                  f"{os.path.join(PROGRESS_DIR, HISTORY)} ({exc}); nothing ran, so nothing of it was written over.",
                  file=sys.stderr)
            return 2
        for path in kept:
            print(f"[testrun] the last run's record kept: {path}", flush=True)
        if workers > 1:
            order = write_order(tier_run)
    run = f"{os.getpid()}-{time.time_ns()}"
    cmd = [sys.executable, "-m", "pytest", *sel, *args.options, "-p", "tools.progress_plugin",
           f"--progress-file={prog}", f"--progress-run={run}", "-q", "-rfE", "--tb=short"]
    if order:
        cmd.append(f"--progress-order={order}")
    if workers > 1:
        cmd += ["-n", str(workers), "--dist", "loadgroup", "--max-worker-restart", "0"]
    print(f"[testrun] tier run={tier_run} workers={workers} progress={prog}", flush=True)
    print("[testrun] " + " ".join(cmd), flush=True)

    # The full console text of the run holding the lock (§ 4.2), and the terminal too.
    console, unkept = None, {}
    if lock is not None:
        try:
            console = open(console_path(prog), "w")
        except OSError as exc:
            unkept["console text"] = exc
    launched = time.time()
    try:
        # Its own process group, so the runner alone decides what reaches it (§ 4.3); the lock handed
        # on, so a runner killed alone leaves the tier run locked while pytest lives.
        proc = subprocess.Popen(cmd, cwd=REPO, env={**os.environ, MARK: run}, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, start_new_session=True,
                                pass_fds=tuple(held.fileno() for held in (checkout, lock) if held is not None))
        with _passing_on(proc):
            unkept.update(_relay(proc.stdout, console))
            rc = proc.wait()
    finally:
        if console is not None:
            try:
                console.close()
            except OSError as exc:
                unkept.setdefault("console text", exc)
    if lock is not None:
        problem = close_run(prog, run, rc, launched, [*sel, *args.options])
        if problem:
            unkept["progress log"] = OSError(problem)
    for what, exc in unkept.items():
        print(f"[testrun] the {what} could not be kept in full: {exc}", file=sys.stderr)
    # The run's result as its log has it — never as the console text shows it (§ 4).
    s = summarise(tier_run, prog)
    print("[testrun] what the log says:", flush=True)
    _show(tier_run, s, code_now(), fails=True)
    if s.get("failed"):
        print("[testrun] after a fix: python tools/testrun.py run lf", flush=True)
    return rc if rc >= 0 else 128 - rc


def _known_tier_runs() -> list[str]:
    if not os.path.isdir(PROGRESS_DIR):
        return []
    return sorted(f[:-6] for f in os.listdir(PROGRESS_DIR) if f.endswith(".jsonl"))


def _started(s: dict) -> str:
    return f"started {datetime.fromtimestamp(s['ran_at']):%Y-%m-%d %H:%M}"


def _history(tier_run: str | None) -> int:
    kept = kept_runs(None, tier_run)
    if not kept:
        print(f"no kept runs under {os.path.join(PROGRESS_DIR, HISTORY)} yet")
        return 0
    for name, path in kept:
        s = summarise(name, path)
        if s["state"] in ("no-data", "unusable") and "ran" not in s:
            print(f"[{name}] {s['state']}")
            continue
        exit_note = f" (exit {s['exitstatus']})" if s["exitstatus"] is not None else ""
        print(f"[{name}] {s['state']}{exit_note} | {s['ran']}/{s['collected']} ran | FAIL {s['failed']} | "
              f"{s['elapsed']}s | {_started(s)}")
    return 0


def cmd_status(args) -> int:
    if args.history:
        return _history(args.tier_run)
    tier_runs = [args.tier_run] if args.tier_run else _known_tier_runs()
    if not tier_runs:
        print("no progress logs under .test-progress/ yet")
        return 0
    code = code_now()
    untrusted = False
    for b in tier_runs:
        untrusted |= _show(b, summarise(b, progress_path(b)), code, args.fails)
    return 1 if untrusted else 0


def _show(b: str, s: dict, code: str | None, fails: bool) -> bool:
    """One tier run's reading, as `status` prints it and `run` ends with it (§ 4.4); True where it
    cannot be trusted."""
    if s["state"] == "no-data":
        print(f"[{b}] no data")
        return False
    verdict = code_verdict(s, code)
    if s["state"] in UNTRUSTED:
        # no count is printed as a result for these states (§ 4.4)
        print(f"[{b}] {s['state'].upper()}: not a suite result")
        print(f"      {s['why']}")
    elif s["state"] == "running":
        so_far = s["why"] if s["collected"] is None else f"{s['ran']}/{s['collected']} so far, {s['failed']} failed"
        print(f"[{b}] running | {so_far} | {_started(s)}")
    else:
        label = {"other": "done, ON OTHER CODE", "unknown": "done, ON UNKNOWN CODE"}.get(verdict, s["state"])
        exit_note = f" (exit {s['exitstatus']})" if s["exitstatus"] is not None else ""
        print(f"[{b}] {label}{exit_note} | {s['ran']}/{s['collected']} ran | pass {s['passed']}  "
              f"FAIL {s['failed']}  skip {s['skipped']}  xfail {s['xfailed']} | {s['elapsed']}s | "
              f"{_started(s)}")
        if s["why"]:
            print(f"      {s['why']}")
        if verdict == "other":
            print("      the checkout changed since this run: its numbers are not about this code")
        elif verdict == "unknown":
            print("      which code this run was of cannot be said")
        if b == "custom" and s["asked"]:
            print(f"      a part, not a tier: {' '.join(s['asked'][:6])}")
        for reason, n in s["not_run"].most_common():
            print(f"      skipped or expected to fail, {n}: {reason}")
        for nodeid, seconds in s["slowest"]:
            print(f"      slowest: {seconds:.1f}s {nodeid}")
    if s["state"] in ("running", "stalled"):
        for nodeid, seconds in s.get("in_flight", [])[:8]:
            print(f"      in flight for {seconds}s: {nodeid}")
    folder = os.path.join(os.path.dirname(s["path"]), HISTORY)
    print(f"      log: {s['path']}  console text: {console_path(s['path'])}  "
          f"kept runs: {len(kept_runs(os.path.dirname(s['path']), b))} in {folder}")
    if fails:
        for nid, reason in s.get("failed_ids", []):
            print(f"    FAIL {nid}")
            if reason:
                print(f"         -> {reason}")
    return s["state"] in UNTRUSTED or verdict is not None


def cmd_failed(args) -> int:
    for nid, _ in summarise(args.tier_run, progress_path(args.tier_run)).get("failed_ids", []):
        if not nid.endswith(" [teardown]"):
            print(nid)
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    options = []
    if "--" in argv:   # pytest's own options, handed on as given (§ 4.1)
        argv, options = argv[:argv.index("--")], argv[argv.index("--") + 1:]
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    pr = sub.add_parser("run", help="run a tier or a targeted set with a live progress log")
    pr.add_argument("asked", metavar="TIER", help="basic | web | field | engine | lf | a test path")
    pr.add_argument("targets", nargs="*", help="more test paths (makes the tier run `custom`)")
    pr.add_argument("--force", action="store_true", help="run even while a run is going in this checkout")
    pr.add_argument("--again", action="store_true",
                    help="run a whole tier whose last run finished on this very code: the machine or an "
                         "environment changed, not the code")
    pr.add_argument("--workers", type=int, default=None,
                    help="processes to spread the run over (default: every core but one, at most 8; "
                         "one for single tests, `lf`, `field` and `engine`)")
    pr.set_defaults(func=cmd_run)
    ps = sub.add_parser("status", help="what each tier run's log supports saying")
    ps.add_argument("tier_run", nargs="?")
    ps.add_argument("--fails", action="store_true", help="list every failure, one line each")
    ps.add_argument("--history", action="store_true", help="every kept run, one line each")
    ps.set_defaults(func=cmd_status)
    pf = sub.add_parser("failed", help="failed test IDs, to pass back to pytest")
    pf.add_argument("tier_run")
    pf.set_defaults(func=cmd_failed)
    args = p.parse_args(argv)
    if options and args.action != "run":
        p.error("pytest's own options follow `--` after `run` only")
    args.options = options
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
