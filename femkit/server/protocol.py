"""What the supervisor, its child and the `serve` verbs agree on (web.md § 4).

The supervisor imports this module, so it imports only the standard library and
the core's file and process building blocks: a change that breaks the web
application or a domain must leave the supervisor running.
"""

from __future__ import annotations

import functools
import gzip
import typing
from dataclasses import dataclass, fields
from pathlib import Path

from femkit.core import clock, dirs
from femkit.core.persist import move, open_private, read_bytes, remove, write_json
from femkit.core.process import Identity

SOCKET_NAME = "sock"          # <name> of a server on a Unix socket; a TCP server's is its port
LOOPBACK = "127.0.0.1"        # printed and bound as this, never `localhost` (web.md § 5)
SOCKET_PATH_MAX = 107         # bytes a Unix socket's path may hold, its terminating NUL aside
FLAP_WINDOW = 30.0            # two deaths by a signal within this many seconds: the supervisor gives up
HEALTH_ROUTE = "/api/health"  # what `start` and `status` ask; it needs no token, and an answer is never logged
TICK = 0.2                    # seconds between two looks at what a process waits on — a signal's ask, a child's
                              # answer, a run's start, a growing event log: a person sees no delay
TOKEN_BYTES = 32              # random bytes in a token, from the operating system's secure source (web.md § 5)

# The grammar the page speaks to the server, each part's one home (web.md § 8.1): the bundle carries
# it to the page, `serve start` and the web adapter write and read it.
TOKEN = "token"               # the token's key in the address's fragment: `#token=<token>` (web.md § 5)
AUTHORIZATION = "Authorization"   # the header every request carries the token in,
SCHEME = "Bearer"             # as `Authorization: Bearer <token>`
STREAM = "application/x-ndjson"   # the media type of a streamed answer, one JSON document a line (web.md § 1)
TAG = "ETag"                  # the header a read's answer carries its tag in, the tag of what it rested on,
CHECK = "If-None-Match"       # and the header a read sent to be checked carries it back in (web.md § 1);
UNCHANGED = 304               # the status that says all it rested on still stands: the answer held stands, no body

#: What a server's files' names begin with, each `serve-<name>` and its kind's suffix, and its log's
#: sources, `[serve-<source>]` (web.md § 4): the one pattern of them, which each path below and `serve
#: status`'s listing of the servers read.
PREFIX = "serve-"
PIDFILE = ".pid"


def target(name: str) -> dict:
    """How a request names the server called ``name``: its port, or its socket."""
    return {"socket": True} if name == SOCKET_NAME else {"port": int(name)}


def subject(name: str) -> str:
    """The server's lock subject (core.md § 5): host-keyed, as its runtime folder is."""
    return f"server-{dirs.host()}-{name}"


def pidfile(name: str) -> Path:
    return dirs.runtime_dir() / f"{PREFIX}{name}{PIDFILE}"


def named() -> list[str]:
    """The name of each server whose pidfile lies in this home's runtime folder, sorted: what `serve
    status` lists."""
    runtime = dirs.runtime_dir()
    found = runtime.glob(f"{PREFIX}*{PIDFILE}") if runtime.is_dir() else ()
    return sorted(p.name[len(PREFIX):-len(PIDFILE)] for p in found)


def token_file(name: str) -> Path:
    return dirs.runtime_dir() / f"{PREFIX}{name}.token"


def socket_path() -> Path:
    return dirs.runtime_dir() / f"{PREFIX}{SOCKET_NAME}.sock"


def log_file(name: str) -> Path:
    return dirs.folder("logs") / f"{PREFIX}{name}.log"


def supervisor_log(name: str) -> Path:
    """The detached supervisor's own output: what it says before or outside the server's log
    (a traceback, an import that failed)."""
    return dirs.folder("logs") / f"{PREFIX}{name}.supervisor.log"


def stacks_log(name: str) -> Path:
    return dirs.folder("logs") / f"{PREFIX}{name}.stacks.log"


# ------------------------------------------------------------------ the pidfile

@dataclass(frozen=True)
class Listen:
    """Where a server listens: TCP on the loopback address and a port, or a Unix socket."""

    port: int | None = None
    socket: str | None = None

    @classmethod
    def unix(cls) -> "Listen":
        """On femkit's Unix socket."""
        return cls(socket=str(socket_path()))

    @classmethod
    def named(cls, name: str) -> "Listen":
        """The server called ``name``, as `name` writes it: on the socket, or on that port."""
        return cls.unix() if name == SOCKET_NAME else cls(port=int(name))

    @property
    def name(self) -> str:
        return SOCKET_NAME if self.socket else str(self.port)

    def describe(self) -> str:
        return self.socket if self.socket else f"{LOOPBACK}:{self.port}"

    def as_json(self) -> dict:
        return {"socket": self.socket} if self.socket else {"port": self.port}

    @classmethod
    def from_json(cls, data: dict) -> "Listen":
        return cls(socket=data["socket"]) if data.get("socket") else cls(port=int(data["port"]))


#: The pidfile's shape, which it states as `schema`, raised when it changes (core.md § 4).
SHAPE = 1


@dataclass(frozen=True)
class Pidfile:
    """`serve-<name>.pid`: written by the supervisor at its start and at each child it starts,
    stating its shape — a dataclass, since the supervisor writes it with no model (web.md § 4)."""

    supervisor: Identity
    child: Identity | None
    host: str
    listen: Listen
    foreground: bool

    def as_json(self) -> dict:
        return {"schema": SHAPE, "supervisor": self.supervisor.as_json(),
                "child": self.child.as_json() if self.child else None,
                "host": self.host, "listen": self.listen.as_json(), "foreground": self.foreground}

    def write(self) -> Path:
        return write_json(pidfile(self.listen.name), self.as_json(), private=True)


@functools.cache
def _shape() -> type:
    """The pidfile's model, made from `Pidfile`'s own fields and its shape when it is read — in the
    control process: the supervisor, which writes it, holds no model of it (web.md § 4)."""
    # here, not at the top: the supervisor imports this module, and holds no model (web.md § 4)
    from pydantic import Field, create_model
    from femkit.core.schema import Model
    hints = typing.get_type_hints(Pidfile)
    return create_model("PidfileShape", __base__=Model, schema_=(typing.Literal[SHAPE], Field(alias="schema")),
                        **{f.name: (hints[f.name], ...) for f in fields(Pidfile)})


def read_pidfile(path: Path) -> Pidfile | None:
    """The pidfile at ``path``, by the one reader of a file femkit writes (`schema.read_record`,
    core.md § 4); None when it is absent or does not read as one — one stating another shape, or
    none, among them."""
    from femkit.core.schema import read_record  # here, not at the top: the supervisor imports this module (web.md § 4)
    held = read_record(path, _shape()).value
    return None if held is None else Pidfile(**{f.name: getattr(held, f.name) for f in fields(Pidfile)})


# ------------------------------------------------------------- respawn policy

def child_exit_action(code: int, *, asked: bool) -> str:
    """What the supervisor does when its child exits with ``code``: ``"respawn"`` after a
    death by a signal it did not send, or a restart it was asked for; ``"exit"`` otherwise —
    a child that exits by itself, with an error or not, cannot serve, and is not respawned."""
    if asked or code < 0:
        return "respawn"
    return "exit"


def flapping(deaths: list[float], now: float) -> bool:
    """Two deaths by a signal within FLAP_WINDOW seconds: respawning would be a loop."""
    return len([t for t in deaths if now - t <= FLAP_WINDOW]) >= 2


# -------------------------------------------------------------------- the log

def event_line(source: str, message: str) -> str:
    """One line of the server's log: `[serve-<source>] <time> <message>`, its moment as femkit
    writes one (core/clock.py); every writer of the log — the supervisor, the child — builds it here."""
    return f"[{PREFIX}{source}] {clock.stamp()} {message}\n"


def told(source: str, message: str) -> None:
    """``message`` said by the server's child, into the server's log: each of its lines — a
    traceback's among them — an event line of its own (web.md § 4), on the child's output, which its
    supervisor writes there. The one way the child writes its log."""
    print("".join(event_line(source, line) for line in message.splitlines() or [""]), end="", flush=True)


class LogRoll:
    """The server's log: appended by one writer, 0600; over ``max_bytes`` it is compressed
    to `<log>.1.gz`, older archives each renamed one place up, and only ``keep`` archives
    are kept."""

    def __init__(self, path: Path, *, max_bytes: int, keep: int) -> None:
        self.path, self.max_bytes, self.keep = Path(path), int(max_bytes), int(keep)
        self._fh = open_private(self.path, "ab")

    def write(self, data: bytes) -> None:
        if not data:
            return
        self._fh.write(data)
        self._fh.flush()
        if self._fh.tell() >= self.max_bytes:
            self._rotate()

    def _archive(self, i: int) -> Path:
        return self.path.with_name(f"{self.path.name}.{i}.gz")

    def _rotate(self) -> None:
        """The oldest archive gone, each other renamed one place up — never read and written
        again, so a rotation copies no archive, and one interrupted leaves each whole — the log
        compressed into the first, and the log begun again; each file through the core
        (core.md § 4)."""
        self._fh.close()
        if self.keep > 0:
            remove(self._archive(self.keep))
            for i in range(self.keep - 1, 0, -1):
                if self._archive(i).is_file():
                    move(self._archive(i), self._archive(i + 1))
            _put(self._archive(1), gzip.compress(read_bytes(self.path) or b""))
        self._fh = open_private(self.path, "wb")

    def close(self) -> None:
        self._fh.close()


def _put(path: Path, data: bytes) -> None:
    """``data`` as the whole of ``path``, readable by this account alone."""
    with open_private(path, "wb") as fh:
        fh.write(data)
