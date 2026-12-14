"""What a read rests on, observed as it runs (api.md § 2.4).

`recorded()` notes what the block reads, for the thread it runs in alone — a read answered at the same
time in another thread records its own. It takes the interpreter's own audit events, the ones a test
counts reads by (testing.md § 2.1): `open`, where it opens to read, and `os.scandir` and `os.listdir`.
At each, before the read goes on, it notes a file opened with its time and its size, or that it is not
there; a folder listed with its time; and the folder that holds each file opened, with its time, so a
file that comes beside one opened is seen by its folder. Everything outside code is noted. A module
Python imports is code, loaded once and held, so an event the import system raises is left out.

Each is noted with its inode too, so a file replaced whole by a rename is a change. A path noted as
not there carries the time of its nearest folder that is there, so a path made later, at any depth,
is a change. A file system stamps a write with its coarse clock's tick, so one noted within one tick
of its time — the kernel's tick, asked of the kernel — is unsure: a check of it never stands.

What no event shows is added by the one place that reads it: a path looked at without opening it, by
`looked`, and a moment past which an answer changes by the clock alone, by `until`. A read that starts
a process, or asks the kernel whether a lock is held (`unseen`), rests on what no event here shows:
such a read gives no tag.

`RestsOn.still()` says whether all of it still stands, by times, sizes and inodes alone and the
clock: it opens no file and lists no folder. The audit hook is installed at the first recording, never at import
(core.md § 1); an audit hook is never removed, and the one hook serves every thread.
"""

from __future__ import annotations

import functools
import os
import sys
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Iterator

from femkit.core import clock, persist
from femkit.core.paths import nearest_existing

#: The audit event by which a file is opened, and those by which a folder is listed.
OPENS = "open"
LISTINGS = frozenset({"os.scandir", "os.listdir"})
#: The audit events by which a process starts another: what that process reads, no event here shows.
STARTS = frozenset({"subprocess.Popen", "os.posix_spawn", "os.exec", "os.spawn", "os.system", "os.fork",
                    "os.forkpty"})
#: The flags of an `open` that writes: such an open is no reading.
WRITES = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND
#: The import system's own modules, frozen or not: an event raised in their code loads a module, code.
IMPORTING = frozenset({"_frozen_importlib", "_frozen_importlib_external", "importlib._bootstrap",
                       "importlib._bootstrap_external", "zipimport"})

#: The kernel's coarse real-time clock, whose tick a file system stamps a write's time by: its number in
#: `linux/time.h`, `CLOCK_REALTIME_COARSE`, which Python's `time` does not name (api.md § 2.4).
COARSE = getattr(time, "CLOCK_REALTIME_COARSE", 5)

#: A file's or a folder's time, in nanoseconds, its size and its inode, as they were seen; none: not there.
Seen = tuple[int, int, int] | None


def _seen(path: str) -> Seen:
    try:
        held = os.stat(path)
    except OSError:
        return None
    return held.st_mtime_ns, held.st_size, held.st_ino


@functools.cache
def _tick() -> int:
    """The coarse clock's tick, in nanoseconds, asked of the kernel once, at the first noting."""
    return round(time.clock_getres(COARSE) * 1e9)


@dataclass
class RestsOn:
    """What one read rested on: each file it opened, or a reader looked at, with its time, its size and
    its inode as they were — none where it was not there; each folder it listed, or that holds a file it
    opened, or is the nearest there to a path not there, likewise; each moment past which its answer
    changes by the clock alone; whether one of them was noted within one tick of its time (`unsure`);
    and whether it rested on what no event here shows — a process it started, a lock asked (`unseen`)."""

    files: dict[str, Seen] = field(default_factory=dict)
    folders: dict[str, Seen] = field(default_factory=dict)
    moments: list[datetime] = field(default_factory=list)
    unseen: bool = False
    unsure: bool = False

    def opened(self, path: str) -> None:
        """A file opened to read, and the folder that holds it, each noted the first time."""
        self._noted(self.files, path)
        self.listed(os.path.dirname(path))

    def listed(self, path: str) -> None:
        """A folder listed, noted the first time."""
        self._noted(self.folders, path)

    def _noted(self, kept: dict[str, Seen], path: str) -> None:
        """``path`` noted in ``kept`` the first time, as it is now: not there — and then its nearest
        folder that is there, so a path made later at any depth is a change — or its time, size and
        inode, the whole unsure where that time lies within one tick of this moment (api.md § 2.4)."""
        if path in kept:
            return
        at = time.time_ns()
        kept[path] = seen = _seen(path)
        if seen is None:
            there = nearest_existing(Path(path).parent)
            if there is not None:
                self.listed(str(there))
        elif abs(at - seen[0]) <= _tick():
            self.unsure = True

    def still(self) -> bool:
        """Whether all the read rested on still stands: none of it unsure, every file and folder as it
        was — one gone, or come where none was, or replaced whole, is a change — and the clock short of
        each moment. By times, sizes and inodes alone: no file opened, no folder listed."""
        return (not self.unsure
                and all(_seen(p) == was for p, was in self.files.items())
                and all(_seen(p) == was for p, was in self.folders.items())
                and (not self.moments or clock.now() < min(self.moments)))

    def tag(self, operation: str, request: dict) -> str | None:
        """The tag of the answer a read of ``operation`` for ``request`` gave, resting on this (web.md
        § 1): the digest of the operation, its request and all it rested on, so two reads of an
        unchanged world give one tag; none where the read rested on what no event shows."""
        if self.unseen:
            return None
        files, folders = ({p: list(seen) if seen is not None else None for p, seen in held.items()}
                          for held in (self.files, self.folders))
        moments = sorted(m.isoformat() for m in self.moments)
        return persist.canonical_sha256({"operation": operation, "request": request, "files": files,
                                         "folders": folders, "moments": moments})


#: Each thread's recordings open, the innermost last: a thread records its own reads alone.
_THREAD = threading.local()
_HOOKED: list[bool] = []
_HOOKING = threading.Lock()


def _open() -> list[RestsOn]:
    return getattr(_THREAD, "open", None) or []


def _path(given) -> str | None:
    """A path an event names, made absolute; none for what is no path, a descriptor."""
    if given is None:
        return os.path.abspath(".")                    # a folder listed with no path names the working one
    if isinstance(given, (str, bytes, os.PathLike)):
        return os.path.abspath(os.fsdecode(given))
    return None


def _audited(event: str, args: tuple) -> None:
    if event != OPENS and event not in LISTINGS and event not in STARTS:
        return
    held = _open()
    if not held:
        return
    try:
        if event in STARTS:
            for r in held:
                r.unseen = True
            return
        if sys._getframe(1).f_globals.get("__name__") in IMPORTING:     # a module loaded: code
            return
        if event == OPENS and isinstance(args[2], int) and args[2] & WRITES:
            return
        at = _path(args[0])
        if at is None:
            return
        for r in held:
            if event == OPENS:
                r.opened(at)
            else:
                r.listed(at)
    except Exception:          # never into the call it audits: a read not noted is one no tag vouches for
        for r in held:
            r.unseen = True


def _hooked() -> None:
    with _HOOKING:
        if not _HOOKED:
            sys.addaudithook(_audited)
            _HOOKED.append(True)


@contextmanager
def recorded() -> Iterator[RestsOn]:
    """What the block reads, for this thread alone, as the interpreter's audit events report it: each
    file opened to read and each folder listed, with their times and sizes, noted before the read goes
    on (api.md § 2.4)."""
    _hooked()
    rests = RestsOn()
    held = getattr(_THREAD, "open", None)
    if held is None:
        held = _THREAD.open = []
    held.append(rests)
    try:
        yield rests
    finally:
        held.remove(rests)


def looked(path: Path) -> None:
    """A path a reader decided by its time or its size, or by whether it is there, looked at without
    opening it: added to what each read this thread records rests on, as it is now — not there, where
    it is not (api.md § 2.4)."""
    at = os.path.abspath(path)
    for r in _open():
        r._noted(r.files, at)


def unseen() -> None:
    """The read this thread records rests on what no event shows — the kernel's answer whether a lock
    is held: it gives no tag (api.md § 2.4)."""
    for r in _open():
        r.unseen = True


def until(moment: datetime) -> None:
    """A moment past which an answer changes by the clock alone: added to what each read this thread
    records rests on (api.md § 2.4)."""
    for r in _open():
        r.moments.append(moment)
