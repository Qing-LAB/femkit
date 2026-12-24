"""The monitor beside every run (jobs.md § 4.3), the earlier tool's, copied: started by the run
script on the environment's own python, at nice 19, watching the run script's own process; it
observes, and never decides.

    python monitor.py --watch-pid PID --cores N [--gpus N] [--in-job] [--interval S]
                      --log RUN_LOG --writes MONITOR_LOG --util UTIL_CSV --ended ENDED --checked CHECKED
                      [--started STARTED --outputs OUTPUTS --before BEFORE]
                      [--zip ZIP --parser PARSER --messages MESSAGES --progress PROGRESS --reading READING
                       [--loop femkit|engine --sets NAME ... [--index SETS]]]

A program run in a job (framework.md § 1): the standard library, and `process`, `clock`, the
message renderer, `sentence`, and the documents, which travel with every program, and the run of
sets' program beside it, `sets`, only — it is the instrument that reports a failure, so it must load
where the environment's own packages do not; a solve's parser it runs, as the solve's check does, by
the parser's one command line, never imports (framework.md § 1.1). It
writes each moment as femkit writes one, by `clock` (core.md § 1), and a value in a sentence as
femkit says one, by `sentence` (core.md § 12): a check's verdict, written as its sentence, is read
back whole; every process it starts goes through `process`. Every name it reads or writes is given
by the run script, which the catalogue of a run's files names them for (jobs.md § 1.1). The words of
its closing record and the job's clock's variables are the documents' (`CLOSED`, `JOB_STARTED`,
`WALL`), which femkit's control process reads there.

It wakes every 10 seconds, reads what the run's log gained, and samples what the run uses against
what the job holds, never the node: inside a scheduler's job (`--in-job`), the job's own control
group and the cores its affinity mask holds; a run here, the run script's process tree and the cores
the run uses (`--cores`). It writes `monitor.log`, one line per record — `[MACHINE]`,
`[MONITOR] start`, `[STATUS]` when the log grew or, for a solve, where it is moved, and, inside a
scheduler's job, `[WALL]` once when the wall cannot be counted and once when it is near, then the
closing `[MONITOR] job ended`, `[STATUS]` with the run's records as they stand, `[UTIL-SUMMARY]` and
`[UTIL-BASIS]` — and `util.csv`, a row when a reading moved by a tenth of its last or 300 seconds
passed. It stops on SIGTERM, or when the watched process is gone. Its start, and any error loading
it, go to its standard error, which the run script appends to the run's log.

**A solve** (`--parser`): each wake its log, its messages or, for a loop, a set's changed, it runs
the parser's reading pass on what they gained (`parsing.py`'s `progress` command), which reads on
from where its record of its reading, `reading.json` (`--reading`), says it stopped and writes it
anew, and takes where the solve is from that record — the run's own; for a run of
sets, the set underway, the one `sets.word` reads running, else the last set that ended, one whose
`ended.json` is there, by when it was written; for a loop the engine runs, each set its engine
began, the set underway the first not ended, else the last that ended, each as the pass reads it;
the run's own before any set began — and, where it moved, writes a `[STATUS]` saying it,
in the documents' words (`documents.where_said`, `counted_said`), and its record, `progress.json`,
whole (`PROGRESS`).
It counts the job's wall inside a scheduler's job alone, as the earlier tool counts none for a run
here: there its `[STATUS]` lines end with the time left, and it warns once, on a `[WALL]` line and
in its record, where the time left falls below what the sets left need at the pace of the sets it
timed, or, for a run with no set timed, below the longest solver phase it timed (`Pace`), asked at
every wake: each solver phase by its own clock, each set by its own records, over the sets this run
computed — for a run of sets from its `started.json` to its `ended.json`, never one its index,
`sets.json` (`--index`), names taken over; for a loop the engine runs, from its messages' first
record to the one that ended it, as the pass reads them. A pass that does not run, or leaves a
record that does not read, it says once, that wake saying what the log gained, and reads again at
the next wake its files changed. As it closes, after its closing lines, it reads once more, so a
short run leaves its record.
"""

import argparse
import json
import os
import signal
import socket
import sys
import time
from datetime import datetime, timezone
from typing import NamedTuple

from femkit.core import clock, process
from femkit.core.sentence import Sentence, count, lines, say
from femkit.programs import documents
from femkit.programs.stages import sets

INTERVAL = 10.0    # seconds between two wakes
KEEPALIVE = 300.0  # a util.csv row at least this often
MOVED = 0.1        # a reading moved: by this fraction of its last written value
STOPS = (signal.SIGTERM, signal.SIGINT, signal.SIGHUP)
LAST_LINE = 200                  # characters of the log's last line a [STATUS] quotes
GPU_QUERY = ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"]
#: How long a reading pass may take on a wake, in seconds: a parser reads what a run's log and
#: messages gained since its last pass (jobs.md § 4.3); chosen, not measured.
PASS_TIMEOUT = 30.0
#: How long the reading pass as it closes may take, in seconds: half of what the run script's exit trap
#: waits for the monitor (jobs.md § 4, block 5), so it ends within it.
CLOSING_PASS = documents.MONITOR_CLOSE / 2


class Stopped(Exception):
    """A signal that stops the monitor, by its name."""


def human(seconds: float) -> str:
    s = int(round(seconds))
    return f"{s // 3600}h {s % 3600 // 60:02d}m" if s >= 3600 else f"{s // 60}m {s % 60:02d}s"


class Log:
    """`monitor.log`: one line per record, `[<time>] [<TAG>] …`, each flushed as it is written."""

    def __init__(self, path: str) -> None:
        self.file = open(path, "a", encoding="utf-8")

    def say(self, tag: str, text: str) -> None:
        self.file.write(f"[{clock.stamp()}] [{tag}] {text}\n")
        self.file.flush()


# ------------------------------------------------------------------ what the job holds, and uses

def _stat(pid: int) -> list[str] | None:
    try:
        with open(f"/proc/{pid}/stat") as fh:
            return fh.read().rpartition(")")[2].split()
    except OSError:
        return None


def tree(root: int, leave_out: int) -> list[int]:
    """The process ``root`` and every descendant of it now, but ``leave_out`` — the monitor."""
    children: dict[int, list[int]] = {}
    for entry in os.scandir("/proc"):
        if entry.name.isdigit() and (fields := _stat(int(entry.name))) is not None:
            children.setdefault(int(fields[1]), []).append(int(entry.name))
    found, todo = [], [root]
    while todo:
        pid = todo.pop()
        if pid == leave_out:
            continue
        found.append(pid)
        todo += children.get(pid, [])
    return found


def cpu_of(pids: list[int]) -> float:
    """The CPU time the processes have used, with their reaped children's, in seconds."""
    total = 0
    for pid in pids:
        fields = _stat(pid)
        if fields is not None:
            total += sum(int(fields[i]) for i in (11, 12, 13, 14))   # utime, stime, cutime, cstime
    return total / os.sysconf("SC_CLK_TCK")


def pss_of(pids: list[int]) -> float:
    """The memory the processes use, each page shared among them counted once (PSS), in bytes."""
    total = 0
    for pid in pids:
        try:
            with open(f"/proc/{pid}/smaps_rollup") as fh:
                for line in fh:
                    if line.startswith("Pss:"):
                        total += int(line.split()[1]) * 1024
                        break
        except OSError:
            pass
    return float(total)


def cgroup() -> str | None:
    """This process's control group's folder, on the unified hierarchy; None where there is none."""
    try:
        with open("/proc/self/cgroup") as fh:
            for line in fh:
                if line.startswith("0::"):
                    folder = "/sys/fs/cgroup" + line.strip()[3:]
                    return folder if os.path.isfile(os.path.join(folder, "cpu.stat")) else None
    except OSError:
        pass
    return None


def read_number(path: str) -> float | None:
    try:
        with open(path) as fh:
            text = fh.read().strip()
    except OSError:
        return None
    return float(text) if text.isdigit() else None


class Basis:
    """What every percentage is a fraction of, fixed once, when the monitor starts (jobs.md § 4.3)."""

    def __init__(self, args: argparse.Namespace) -> None:
        self.watch, self.me = args.watch_pid, os.getpid()
        self.group = cgroup() if args.in_job else None
        affinity = len(os.sched_getaffinity(0)) if args.in_job else None
        self.cores = affinity or args.cores
        self.cores_from = "the job's affinity mask" if affinity else "the cores the run uses, as the run script says"
        self.limit = read_number(os.path.join(self.group, "memory.max")) if self.group else None

    def cpu(self) -> float:
        if self.group:
            with open(os.path.join(self.group, "cpu.stat")) as fh:
                usage = next((line.split()[1] for line in fh if line.startswith("usage_usec")), "0")
            return int(usage) / 1e6
        return cpu_of(tree(self.watch, self.me))

    def memory(self) -> float:
        if self.group:
            return read_number(os.path.join(self.group, "memory.current")) or 0.0
        return pss_of(tree(self.watch, self.me))

    def said(self) -> str:
        where = f"the job's control group, {self.group}" if self.group else "the run script's process tree"
        limit = f"limit {self.limit / 2 ** 30:.1f} GB" if self.limit else "limit not stated"
        memory = "the control group's" if self.group else "proportional set size"
        return f"cpu% of {self.cores} core(s) [{self.cores_from}]; cpu time [{where}]; mem [{memory}]; {limit}"


# ------------------------------------------------------------------ the records

def machine(args: argparse.Namespace) -> str:
    """The node, its cores, memory and GPUs — the GPUs asked of the driver only for a run that asks
    for some: a CPU run on a GPU node holds none of them."""
    memory = "unknown"
    try:
        with open("/proc/meminfo") as fh:
            kb = next(int(line.split()[1]) for line in fh if line.startswith("MemTotal:"))
        memory = f"{kb / 2 ** 20:.1f}"
    except (OSError, StopIteration, ValueError):
        pass
    gpus = "not asked for"
    if args.gpus:
        found = process.run(GPU_QUERY, timeout=30)
        gpus = "; ".join(line.strip() for line in found.stdout.splitlines() if line.strip()) if found.ok \
            else f"unknown ({GPU_QUERY[0]} exit {found.returncode})"
    return f"node={socket.gethostname()} cores={os.cpu_count()} mem_gb={memory} gpus={gpus}"


def wall() -> tuple[float | None, Sentence | None]:
    """When the job's wall falls, inside a scheduler's job, from `FEMKIT_JOB_STARTED` and
    `FEMKIT_WALL_S`; or why it cannot be counted. No wall stated: nothing to count, and nothing said."""
    stated, start = os.environ.get(documents.WALL), os.environ.get(documents.JOB_STARTED)
    if not stated:
        return None, None
    if not stated.isdigit():
        return None, say("{variable} is {value}, not a number of seconds", variable=documents.WALL, value=stated)
    if not (start or "").isdigit():
        return None, say("{variable} is {value}, not the job's start in epoch seconds", variable=documents.JOB_STARTED,
                         value=start)
    return int(start) + int(stated), None


def left(falls: float | None) -> str:
    """What is left of the job's wall, as a [STATUS] line says it; nothing when none is counted."""
    return "" if falls is None else f" | time limit: {human(max(0.0, falls - time.time()))} left"


def records(args: argparse.Namespace) -> str:
    """The run's records as they stand: how the command ended, and the check's verdict — never a
    state of the monitor's own: the run's state is the run door's (jobs.md § 5.2)."""
    said = []
    for name, describe in ((args.ended, _ended), (args.checked, _checked)):
        try:
            with open(name, encoding="utf-8") as fh:
                said.append(describe(name, json.load(fh)))
        except FileNotFoundError:
            said.append(f"no {name}")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            said.append(f"{name} does not read: {exc}")
    return "; ".join(said)


def _ended(name: str, held: dict) -> str:
    """`ended.json` as it stands: its status, and its reason's sentence where it has one (jobs.md
    § 5.1)."""
    said = _said(held.get("reason"))
    return f"{name}: exit {held['status']}" + (f", {said}" if said else "")


def _checked(name: str, held: dict) -> str:
    """`checked.json` as it stands: passed, or its reason's sentence (jobs.md § 5.1)."""
    return f"{name}: " + ("passed" if held["passed"] else f"did not hold, {_said(held.get('reason'))}")


def _said(reason):
    """A record's reason, a code and its sentence (jobs.md § 5.1): its sentence, whole; none where it
    has none. A reason of another shape does not read (`records`)."""
    return None if reason is None else Sentence.of(reason["sentence"])


# ------------------------------------------------------------------ where a solve is (jobs.md § 4.3)

def _stamp(path: str) -> tuple[int, int] | None:
    """A file's size and its time, what a reading rests on; None where it is not there."""
    try:
        held = os.stat(path)
    except OSError:
        return None
    return held.st_size, held.st_mtime_ns


def _took(entry: dict) -> float | None:
    """The seconds a folder's run took, from when it began to when it ended, as the reading pass read
    them from its records; none where either is not read."""
    began, ended = (clock.from_stamp(entry[k]) if entry[k] is not None else None for k in ("began_at", "ended_at"))
    return (ended - began).total_seconds() if began is not None and ended is not None else None


class Read(NamedTuple):
    """What one reading of a solve gives: where it is, as `progress.json` holds it but its time, wall
    and warning; the sets that ended; how many sets are done; and each set this run computed that
    ended, by its name, with the seconds it took by its own records."""

    where: dict
    ended: set[str]
    done: int
    times: dict[str, float]


class Solve:
    """Where a solve is, read through its parser's reading pass, which the monitor runs by the
    parser's one command line (jobs.md § 4.3): for a run, its own folder's; for a run of sets, the set
    underway's, each set's word read by `sets.word`, else the last set's that ended, its `ended.json`
    there, by when it was written; for a loop the engine runs, the set underway's, the first its
    engine began that has not ended, else the last set's that ended, each set's end as the pass reads
    it; the run's own before any set began. Each set this run computed that ended is timed by its own
    records: a run of sets' from when its `started.json` was written to when its `ended.json` was,
    none that its index names taken over, and none before its index is written; a loop the engine
    runs' from its messages' first record to the one that ended it, as the pass reads them."""

    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.names = list(args.sets or ())
        self.records = {k: getattr(args, k) for k in sets.WORD_RECORDS}
        self.seen: tuple | None = None          # what its last reading rested on
        self.why: Sentence | None = None        # why its last pass did not run
        self.told = False                       # whether that was said: once, until a pass reads again

    def watched(self) -> tuple:
        """What a reading rests on: the run's log and messages, and each set's — a run of sets' records
        with them."""
        a = self.args
        files = [a.log, a.messages]
        for name in self.names:
            files += [os.path.join(name, a.log), os.path.join(name, a.messages)]
            if a.loop == documents.RUN_OF_SETS:
                files += [os.path.join(name, f) for f in self.records.values() if f]
        return tuple(_stamp(f) for f in files)

    def read(self, timeout: float) -> Read | None:
        """Where the solve is; None where the pass did not run or its record does not read, why
        held in ``why``."""
        a, ended, done, underway, times = self.args, [], 0, None, {}
        if a.loop == documents.RUN_OF_SETS:
            words = {n: sets.word(n, **self.records)[0] for n in self.names}
            end = {n: _stamp(os.path.join(n, self.records["ended"])) for n in self.names}
            start = {n: _stamp(os.path.join(n, self.records["started"])) for n in self.names}
            # each set that ended, by when its end was written: one taken over keeps its earlier run's time
            ended = sorted((n for n in self.names if end[n] is not None), key=lambda n: end[n][1])
            done = sum(w == documents.SET_DONE for w in words.values())
            underway = next((n for n, w in words.items() if w == documents.SET_RUNNING), None)
            index = sets.record(a.index, documents.SETS) if a.index else None
            computed = {s["name"] for s in index["sets"] if s["taken_from"] is None} if index is not None else set()
            times = {n: (end[n][1] - start[n][1]) / 1e9 for n in ended if n in computed and start[n] is not None}
            at = underway or (ended[-1] if ended else None)
            found = self._reading([at or "."], timeout)
        elif a.loop == documents.OWN_LOOP:
            began = [n for n in self.names if os.path.exists(os.path.join(n, a.messages))]
            found = self._reading(began or ["."], timeout)
            if found is not None:
                ended = [n for n in began if found[n]["ended"]]
                done = sum(found[n]["ended_well"] for n in began)
                underway = next((n for n in began if n not in ended), None)
                times = {n: took for n in ended if (took := _took(found[n])) is not None}
            at = underway or (ended[-1] if ended else None)
        else:
            at, found = None, self._reading(["."], timeout)
        if found is None:
            return None
        subject = found[at or "."]
        return Read({**{k: subject[k] for k in documents.WHERE}, "set": at}, set(ended), done, times)

    def _reading(self, folders: list[str], timeout: float) -> dict[str, dict] | None:
        """The parser's reading pass over each of ``folders``, run from the run's zip on this python, as
        the check runs its status (models.md § 9.1): each read on from where the monitor's record of its
        reading, `reading.json`, says it stopped, and the record written anew, then read here, by its
        folder; None where it did not run or the record does not read, why held in ``why``."""
        a = self.args
        ran = process.run([sys.executable, a.zip, a.parser, "progress", a.log, a.messages, a.reading, *folders],
                          timeout=timeout)
        try:
            if not ran.ok:
                said = (ran.stderr.strip().splitlines() or [""])[-1]
                raise ValueError(say("{parser} progress exited {status}: {said}", parser=a.parser,
                                     status=ran.returncode, said=Sentence.plain(said)))
            held = documents.read(a.reading, documents.READING)
        except ValueError as exc:          # a record that does not read too, `documents.Malformed`
            self.why = documents.said(exc)
            return None
        return {e["folder"]: e for e in held["folders"]}


class Pace:
    """What the monitor measures of a solve's pace (jobs.md § 4.3): each solver phase by its own
    clock, from the end of one to the end of the next, the first from its start, the longest kept,
    as the earlier tool times its steps; each set by its own records, as the reading gives them
    (`Read.times`), as the earlier tool times its points; and the one warning when the wall is
    near."""

    def __init__(self, started: float) -> None:
        self.phase_mark = started
        self.at: tuple = (None, 0)                # the set read, and its solver phases done
        self.longest: float | None = None
        self.phases = 0                            # how many phases it timed
        self.times: dict[str, float] = {}          # each timed set's seconds
        self.ended = 0                             # how many sets ended

    def moved(self, read: Read, now: float) -> None:
        """A reading at ``now``: a solver phase ended where the set's done rose; the sets timed, and
        how many ended, as the reading gives them."""
        at = (read.where["set"], read.where["phases_done"])
        if at[0] == self.at[0] and at[1] > self.at[1]:
            took = now - self.phase_mark
            self.longest = took if self.longest is None else max(self.longest, took)
            self.phases += 1
        if at != self.at:
            self.phase_mark = now
        self.at = at
        self.times, self.ended = read.times, len(read.ended)

    def warning(self, left_s: float, of: int) -> Sentence | None:
        """The warning, where the wall is near: for a loop it timed sets of, where the sets left need
        more than ``left_s`` at their pace; otherwise where ``left_s`` falls below the longest solver
        phase."""
        left_said = say(human(max(0.0, left_s)))
        if of and self.times:
            remaining, each = of - self.ended, sum(self.times.values()) / len(self.times)
            if remaining and left_s < remaining * each:
                return say("{left} left before the time limit; the {sets} left need about {need} at {each} each, "
                           "so the run may not finish before it", left=left_said, sets=say(count(remaining, "set")),
                           need=say(human(remaining * each)), each=say(human(each)))
            return None
        if self.longest is not None and left_s < self.longest:
            phases = say("the one solver phase so far") if self.phases == 1 else \
                say("the longest of {phases} so far", phases=say(count(self.phases, "solver phase")))
            return say("{left} left before the time limit; {phases} took {took}, so the solver phase underway may "
                       "not finish before it", left=left_said, phases=phases, took=say(human(self.longest)))
        return None


def write_progress(args: argparse.Namespace, where: dict, wall_at: str | None, warning: Sentence | None) -> None:
    """The monitor's record, `progress.json`, written whole through the documents module (jobs.md § 4.3)."""
    documents.write(args.progress, documents.PROGRESS, documents.make(
        documents.PROGRESS, time=clock.stamp(), **where, wall=wall_at,
        warning=warning.data() if warning is not None else None))


def uses(pct: float, mem: float, falls: float | None) -> str:
    """What a `[STATUS]` line ends with: what the run uses, and the time left."""
    return f" | cpu {pct:.0f}% mem {mem:.3f} GB{left(falls)}"


def where_line(read: Read, of: int, falls: float | None, pct: float, mem: float) -> str:
    """A `[STATUS]` line of a solve: where it is, in the documents' words; for a loop of ``of`` sets,
    how many are done; what it uses; the time left (jobs.md § 4.3)."""
    held = [documents.where_said(read.where)]
    if of:
        held.append(documents.counted_said({documents.IN_ALL: of, documents.SET_DONE: read.done}))
    return f"{lines(held, '; ')}{uses(pct, mem, falls)}"


def alive(pid: int, start: str | None) -> bool:
    """Whether the watched process runs still: the same ID and start time, never a zombie."""
    fields = _stat(pid)
    return fields is not None and fields[0] not in ("Z", "X") and fields[19] == start


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="monitor.py")
    parser.add_argument("--watch-pid", type=int, required=True)
    parser.add_argument("--cores", type=int, required=True)
    parser.add_argument("--gpus", type=int, default=0)
    parser.add_argument("--in-job", action="store_true")
    parser.add_argument("--interval", type=float, default=INTERVAL)
    for name in ("--log", "--writes", "--util", "--ended", "--checked"):
        parser.add_argument(name, required=True)
    for name in ("--started", "--outputs", "--before", "--zip", "--parser", "--messages", "--progress", "--reading",
                 "--index"):
        parser.add_argument(name)
    parser.add_argument("--loop", choices=documents.LOOPS)
    parser.add_argument("--sets", nargs="+")
    args = parser.parse_args(argv)

    def stop(number, frame):
        raise Stopped(signal.Signals(number).name)

    for sig in STOPS:               # first: from here on a stop is answered with its closing lines
        signal.signal(sig, stop)
    closing, readings, log, basis, falls = None, [], None, None, None
    solve = Solve(args) if args.parser else None
    where: dict | None = None                       # where the solve is, as last written
    wall_at, warned, pct, mem = None, None, 0.0, 0.0
    try:
        print(f"femkit: monitor: started, process {os.getpid()}", file=sys.stderr, flush=True)
        first = _stat(args.watch_pid)
        watched = first[19] if first else None     # its start time: a later process given its ID is not it
        basis = Basis(args)
        new = not os.path.exists(args.util)
        util = open(args.util, "a", encoding="utf-8")
        if new:
            util.write("epoch,iso,cpu_pct,mem_gb\n")
            util.flush()
        last_row: list = []                  # its time, cpu %, memory
        position = os.path.getsize(args.log) if os.path.exists(args.log) else 0
        falls, why = wall() if args.in_job else (None, None)    # a wall a scheduler holds the job to
        held, memory = machine(args), basis.memory()
        # The run script stops it once its log is there; a stop is held back until the log holds its
        # start, so even a run that ends at once leaves the machine line and the start before the end.
        signal.pthread_sigmask(signal.SIG_BLOCK, STOPS)
        log = Log(args.writes)
        log.say("MACHINE", held)
        log.say("MONITOR", f"start (interval={args.interval:g}s watch_pid={args.watch_pid}) "
                           f"mem {memory / 2 ** 30:.3f} GB")
        signal.pthread_sigmask(signal.SIG_UNBLOCK, STOPS)
        if why:
            log.say("WALL", f"the wall cannot be counted: {why}")
        if falls is not None:
            wall_at = clock.stamp(datetime.fromtimestamp(falls, timezone.utc))
        pace = Pace(time.monotonic())
        previous = (time.monotonic(), basis.cpu())
        while True:
            time.sleep(args.interval)
            if not alive(args.watch_pid, watched):
                closing = f"watched pid {args.watch_pid} gone"
                break
            t, cpu = time.monotonic(), basis.cpu()
            pct = 100 * (cpu - previous[1]) / max(1e-9, (t - previous[0]) * basis.cores)
            previous, mem = (t, cpu), basis.memory() / 2 ** 30
            readings.append(pct)
            moment = time.time()
            if not last_row or moment - last_row[0] >= KEEPALIVE or any(
                    abs(v - w) > MOVED * max(abs(w), 1e-9) for v, w in ((pct, last_row[1]), (mem, last_row[2]))):
                util.write(f"{int(moment)},{clock.stamp()},{pct:.1f},{mem:.3f}\n")
                util.flush()
                last_row = [moment, pct, mem]
            size = os.path.getsize(args.log) if os.path.exists(args.log) else 0
            unread = solve is None                 # what the log gained is said: no solve, or one not read
            if solve is not None:
                seen = solve.watched()
                if seen != solve.seen:
                    solve.seen, read = seen, solve.read(PASS_TIMEOUT)
                    if read is None:
                        unread = True
                        if not solve.told:
                            log.say("STATUS", f"where the solve is cannot be read: {solve.why}")
                            solve.told = True
                    else:
                        solve.told = False
                        pace.moved(read, time.monotonic())
                        if read.where != where:
                            where = read.where
                            write_progress(args, where, wall_at, warned)
                            log.say("STATUS", where_line(read, len(solve.names), falls, pct, mem))
                if wall_at is not None and warned is None and where is not None:
                    warned = pace.warning(falls - time.time(), len(solve.names))
                    if warned is not None:
                        log.say("WALL", str(warned))
                        write_progress(args, where, wall_at, warned)
            if unread and size > position:
                with open(args.log, "rb") as fh:
                    fh.seek(position)
                    gained = fh.read(size - position).decode("utf-8", "replace").splitlines()
                last = next((line for line in reversed(gained) if line.strip()), "")
                log.say("STATUS", f"the log gained {len(gained)} line(s), the last: {last[:LAST_LINE]}"
                                  f"{uses(pct, mem, falls)}")
            position = max(position, size)
    except Stopped as exc:
        closing = f"stopped by {exc}"
    for sig in STOPS:
        signal.signal(sig, signal.SIG_IGN)   # its closing lines are written whole
    if log is None:
        log = Log(args.writes)
    log.say("MONITOR", f"job ended ({closing})")
    log.say("STATUS", records(args) + left(falls))
    if readings:
        log.say("UTIL-SUMMARY", f"cpu mean={sum(readings) / len(readings):.0f}% "
                                f"({min(readings):.0f}-{max(readings):.0f})")
    else:
        log.say("UTIL-SUMMARY", "no reading: the run ended before the first wake")
    log.say("UTIL-BASIS", basis.said() if basis is not None else "no basis: stopped before it was read")
    if solve is not None and basis is not None and solve.watched() != solve.seen:
        read = solve.read(CLOSING_PASS)         # once more, last, so a run shorter than its interval leaves its record
        if read is not None and read.where != where:
            write_progress(args, read.where, wall_at, warned)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
