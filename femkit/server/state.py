"""The server's state (web.md § 4): observed, never stored, by the rules
`femkit/data/states/server.toml` declares over the facts gathered and named here — its lock, its
pidfile and the processes the pidfile names. Observing starts no process and sends nothing."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from femkit.core import dirs, locks, states, text
from femkit.core.operations import Context
from femkit.core.sentence import say
from femkit.definitions import catalogue
from femkit.server import protocol
from femkit.server.protocol import Listen, Pidfile


@dataclass(frozen=True)
class ServerFacts:
    name: str
    here: str                  # this host
    locked: bool               # the server's lock is held: its supervisor, or a start, runs
    pidfile_exists: bool
    pidfile: Pidfile | None    # None when absent or unreadable

    @property
    def supervisor_alive(self) -> bool:
        return self.pidfile is not None and self.pidfile.supervisor.alive()


def facts(name: str) -> ServerFacts:
    """What is observed of the server ``name``; its lock as another process holds it — this
    process's own hold, a start applying, reads as free (core.md § 5)."""
    path = protocol.pidfile(name)
    return ServerFacts(name=name, here=dirs.host(),
                       locked=locks.is_held(protocol.subject(name)),
                       pidfile_exists=path.exists(), pidfile=protocol.read_pidfile(path))


#: The action of a running server's state that replaces its child: what `serve status` offers for
#: a server up and not answering (web.md § 4).
RESTART = "restart"
#: What femkit's code does to a server, by the names its table's `[tasks]` gives them, each a step of
#: a plan, its sentence the table's (web.md § 4): a stale server's files removed; the server started
#: — it listens, writes its token, then detaches and is waited on, or runs here; stopped and waited
#: on; its child replaced and waited on — each of `serve start`, `foreground`, `stop` and `restart`
#: doing its own of those its state lists (`CLEAN` a start's and a stop's); and the page brought up to
#: date first, a start's and a restart's, in one step holding the plan it runs: built, where it is
#: missing or older than its sources (`BUILD`, `web build`'s plan), or else the generated files that
#: differ written (`GENERATE`, `schema docs`' plan; web.md § 3).
CLEAN, LISTEN, TOKEN, DETACH, ANSWER, ATTACH = "clean", "listen", "token", "detach", "answer", "attach"
STOP, GONE, NEW_CHILD, ANSWERED = "stop", "gone", "restart", "answered"
BUILD, GENERATE = "build", "generate"

BINDING = states.Binding("server", {
    "another_host": lambda f: f.pidfile is not None and f.pidfile.host != f.here,
    "locked": lambda f: f.locked,
    "pidfile": lambda f: f.pidfile_exists,
    "supervisor_alive": lambda f: f.supervisor_alive,
}, values={  # how a request names the server: its port, or its socket — the one its name is
    "port": lambda f: protocol.target(f.name).get("port"),
    "socket": lambda f: protocol.target(f.name).get("socket"),
    # what its sentences name: where it listens, its token's file, its supervisor's process and host,
    # and the process holding its lock, as the kernel's lock table names it
    "address": lambda f: Listen.named(f.name).describe(),
    "token": lambda f: text.path(protocol.token_file(f.name)),
    "pid": lambda f: f.pidfile.supervisor.pid if f.pidfile else None,
    "host": lambda f: f.pidfile.host if f.pidfile else None,
    "holder": lambda f: locks.holders().get(protocol.subject(f.name), "not found") if f.locked else None,
}, reads=frozenset({"elsewhere", "starting", "running"}),
   acts=frozenset({"start", "stop", RESTART}),
   tasks=frozenset({CLEAN, LISTEN, TOKEN, DETACH, ANSWER, ATTACH, STOP, GONE, NEW_CHILD, ANSWERED, BUILD, GENERATE}))


def machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/server.toml` declares, bound to these facts (web.md § 4)."""
    return catalogue.machine(ctx, BINDING)


def said(ctx: Context, task: str) -> str:
    """The sentence of the server's task ``task``, its table's, where it names no value of a server:
    the step that brings the page up to date first, `BUILD` or `GENERATE` (web.md §§ 3, 4) — `serve
    start`'s, `foreground`'s and `restart`'s, and `web test`'s, which builds for no server."""
    return str(machine(ctx).said(task, None))


def does(ctx: Context, f: ServerFacts, state: Enum) -> tuple[str, ...]:
    """What femkit's code does to the server of ``f`` in ``state``: the tasks its table gives that
    state (web.md § 4; core.md § 7), of which each operation does its own."""
    return machine(ctx).does(state, f)


def require(ctx: Context, f: ServerFacts, state: Enum, action: str) -> None:
    """Refused as the state says (core.md § 7): `elsewhere` and `starting` in their table's own
    words, any other with what it allows."""
    machine(ctx).require(state, action, f, f.name, say("the server on {address}",
                                                       address=Listen.named(f.name).describe()))
