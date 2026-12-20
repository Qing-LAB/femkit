"""`serve start`, `foreground`, `status`, `restart`, `stop` (web.md § 4): each but `status` offered on
the command line alone, since run from the page it would stop, replace or hold the very server the
page talks to (api.md § 2, `surfaces`)."""

from __future__ import annotations

import errno
import json
import os
import secrets
import signal
import socket
import stat
import sys
import threading
import time
from pathlib import Path
from typing import Sequence

from pydantic import Field

from femkit.config import settings
from femkit.config.probe import place
from femkit.core import actions, commandline, dirs, locks, paths, persist, process, reports, text, view
from femkit.core.errors import PlanStale, Refused, UsageError
from femkit.core.operations import CLI_ALONE, Context, Outcome, Plan, Result, Step, operation, run_steps
from femkit.core.persist import open_private, private_dir
from femkit.core.process import GRACE, TAIL_LINES, Identity, end, start_detached, tail
from femkit.core.schema import DefinitionError, Model
from femkit.core.sentence import Sentence, count, number_text, say
from femkit.definitions import catalogue
from femkit.envs import manager, start
from femkit.server import build, health, protocol, startup, supervisor
from femkit.server.protocol import LOOPBACK, Listen
from femkit.server.state import (ANSWER, ANSWERED, ATTACH, CLEAN, DETACH, GONE, LISTEN, NEW_CHILD, RESTART, STOP,
                                 TOKEN, does, facts, machine, require)
from femkit.config.requests import CONFIG_SHOW
from femkit.server.requests import (DEFAULT_PORT, SERVE_FOREGROUND, SERVE_RESTART, SERVE_START, SERVE_STATUS,
                                    SERVE_STOP, ServeRequest, ServeStatusRequest, TargetRequest)

ANSWER_WAIT = 30.0     # seconds a start or a restart waits for the child to answer
ASKED = 2.0            # seconds one look at whether the child answers waits for its answer, within ANSWER_WAIT
STOP_WAIT = GRACE + 5.0   # seconds `stop` waits for the supervisor to end: its grace with its child, and 5 s more


# ------------------------------------------------------------------ requests

def _socket_here(ctx: Context) -> bool:
    """Whether the server listens on a Unix socket where neither is asked: what the place this
    process runs declares, `socket` in femkit/data/where.toml — a cluster's login node (web.md § 4)."""
    return catalogue.where(ctx)[place(catalogue.schedulers(ctx), ctx.env).where].socket


def _target(req: TargetRequest | ServeStatusRequest, ctx: Context) -> Listen:
    """The server a request names: on the socket, or on its port (its schema refuses both); naming
    neither, the one a start naming neither makes here (`_listen`, web.md § 4)."""
    if req.socket:
        return Listen.unix()
    if req.port is not None:
        return Listen(port=req.port)
    return Listen.unix() if _socket_here(ctx) else Listen(port=DEFAULT_PORT)


def _holds(ctx: Context, listen: Listen) -> tuple[str, list[dict]]:
    """What the server's locks' files say holds them, and what ends the hold — the `stop` of the
    running server's state, as its table gives it (api.md § 2.3) — as its JSON (core.md § 5):
    written by `serve start` and handed to the supervisor, which writes it."""
    m = machine(ctx)
    return (f"the web server on {listen.describe()}",
            [a.model_dump(mode="json") for a in m.next(m.states.running, facts(listen.name), "stop")])


def _listen(req: ServeRequest, ctx: Context, verb: actions.Verb) -> Listen:
    """Where ``verb``, `serve start` or `serve foreground`, listens: a Unix socket when asked, or,
    unless TCP is asked, where the place this process runs declares it (`_socket_here`, web.md § 4).
    A port stated beside `--socket` its schema refuses; one stated there without `--tcp` is refused
    here, offering ``verb`` again over TCP."""
    if req.socket or (_socket_here(ctx) and not req.tcp):
        if req.port is not None:  # a port stated is never dropped
            raise UsageError(say("the server would listen on a Unix socket here, not on port {port}", port=req.port),
                             (actions.command(verb, tcp=True, port=req.port), actions.command(verb, socket=True)),
                             code="port-without-tcp", subject="port")
        return Listen.unix()
    return Listen(port=req.port or DEFAULT_PORT)


# ------------------------------------------------------------------ what start refuses

SERVER = "server"   # the server's child, by its name in programs.toml: its module (envs.md § 5)


def _child(ctx: Context):
    """The server's child as `programs.toml` declares it: its module."""
    from femkit.envs import inside
    return inside.program(ctx, SERVER)


def _child_environment(ctx: Context) -> str:
    """The environment the server's child runs in, as the run layer's table says, `web` (jobs.md
    § 1.3)."""
    from femkit.definitions import catalogue
    return catalogue.program_environment(ctx, SERVER)


def _uses(ctx: Context) -> tuple[str, ...]:
    """The environments a running server uses, each held shared for as long as it runs (web.md § 4):
    the web environment, which runs its child, and the control environment, which runs its
    supervisor — its subject the control environment's name (envs.md § 8.2)."""
    from femkit.envs import layout
    return (layout.subject(_child_environment(ctx)), dirs.CONTROL)


def web_python(ctx: Context) -> str:
    """The Python of the environment the server's child runs in, `web`; refused where that
    environment's state does not allow its use, with that state's own next steps (web.md § 4;
    envs.md § 2.2)."""
    from femkit.envs import layout
    from femkit.envs.state import usable
    return str(layout.python(usable(ctx, _child_environment(ctx), "the web server").prefix))


def _entering(ctx: Context, config: settings.UserConfig) -> str:
    """The lines that enter the web environment, as one text: the person's activation, its preamble
    then its command, taken by the one way every place takes them, `Manager.entry`, with the manager
    in use (web.md § 4; envs.md §§ 5.4, 5.5). Refused while an activation key is unset, as every step
    needing a setting is (`settings.unset_refusal`); refused where the manager's kind has no form of
    the command (`manager.unusable`, envs.md § 3.8)."""
    if unset := settings.unstated(config, settings.ACTIVATION):   # the keys a run script enters by too
        raise settings.unset_refusal(unset, say("{key} is unset: the web server enters its environment the way you "
                                                "enter one", key=unset[0]))
    return "\n".join(manager.resolve(ctx).entry(ctx, _child_environment(ctx), config.activation.preamble or (),
                                                config.activation.command).lines)


def _why(exc: Exception):
    """Why a file does not load, as a sentence's part: a declared file's problems, or the system's
    own words for one that cannot be read."""
    return exc.sentence if isinstance(exc, DefinitionError) else Sentence.plain(exc.strerror or type(exc).__name__)


def _preflight(listen: Listen, ctx: Context) -> str:
    """Everything `start` refuses, refused before it detaches (web.md § 4): first what a fresh
    child meets first, config.toml, which everything after it reads; then each declared file the
    child loads before it serves (`startup`) — the project layout, and the page's declaration the
    registry handed this domain at femkit's start (web.md § 8.1); then the environment it runs in,
    and how it enters it. Returns the lines that enter it (`_entering`)."""
    try:
        config = settings.load(ctx, fresh=True).config
    except (DefinitionError, OSError) as exc:
        raise Refused(say("{file} does not load, so the server could not start: {why}", file=settings.FILE_NAME,
                          why=_why(exc)),
                      (actions.command(CONFIG_SHOW),), code="config-does-not-load",
                      subject=settings.FILE_NAME) from None
    for declared in startup.registered():
        try:
            declared.load(ctx)
        except DefinitionError as exc:
            raise Refused(say("{what} does not load, so the server could not start: {why}", what=say(declared.what),
                              why=exc.sentence), declared.next,
                          code=declared.code, subject=exc.file) from None
    web_python(ctx)
    enter = _entering(ctx, config)
    private_dir(dirs.runtime_dir(), make=False)   # made by the apply, never by a plan
    if listen.socket and len(listen.socket.encode()) > protocol.SOCKET_PATH_MAX:
        raise UsageError(say("the socket's path is longer than a Unix socket's {most}: {socket}; give femkit's home a "
                             "shorter path", most=say(count(protocol.SOCKET_PATH_MAX, "byte")),
                             socket=Path(listen.socket)),
                         (dirs.home_step("femkit's home, at a shorter path"),),
                         code="socket-path-too-long", subject=listen.socket)
    return enter


def _clear_left_socket(path: Path) -> None:
    """A socket file no server answers on — its server ended without removing it — is
    removed; one a program answers on, or a file that is not a socket, is refused."""
    if not path.exists() and not path.is_symlink():
        return
    if not stat.S_ISSOCK(path.lstat().st_mode):
        raise Refused(say("{path} is in the way and is not a socket; remove it, or give femkit another home",
                          path=path),
                      code="not-a-socket", subject=str(path))
    probe = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        probe.connect(str(path))
    except (ConnectionRefusedError, FileNotFoundError):
        persist.remove(path)
        return
    finally:
        probe.close()
    raise Refused(say("{path} is held by another program", path=path), (actions.command(SERVE_STATUS),),
                  code="address-held",
                  subject=str(path))


def _bind(listen: Listen) -> socket.socket:
    """The listening socket, opened once: the supervisor hands it to each child, so the address
    is never free between two children."""
    if listen.socket:
        _clear_left_socket(Path(listen.socket))
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        old = os.umask(0o177)  # 0600 from the moment it exists
        try:
            sock.bind(listen.socket)
        except OSError as exc:
            sock.close()
            raise Refused(say("{socket} cannot be listened on: {why}", socket=Path(listen.socket),
                              why=Sentence.plain(exc.strerror or "")), code="cannot-listen",
                          subject=listen.socket) from None
        finally:
            os.umask(old)
    else:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.bind((LOOPBACK, listen.port))
        except OSError as exc:
            sock.close()
            if exc.errno == errno.EADDRINUSE:
                raise Refused(say("{address} is held by another program", address=listen.describe()),
                              (actions.shell(f"ss -ltnp 'sport = :{listen.port}'", note="which one"),
                               actions.command(SERVE_START, note="another port",
                                               fills=[actions.Fill(field="port", label="another port")])),
                              code="address-held", subject=listen.describe()) from None
            raise
    sock.listen(socket.SOMAXCONN)
    sock.set_inheritable(True)
    return sock


def _write_token(listen: Listen) -> str:
    """A new token. Written under the server's lock, so one left there is an ended server's —
    one it could not remove — and is replaced."""
    token = secrets.token_urlsafe(protocol.TOKEN_BYTES)
    persist.remove(protocol.token_file(listen.name))
    with open_private(protocol.token_file(listen.name), "x") as fh:  # exclusively, never through a link
        fh.write(token)
    return token


def _read_token(name: str) -> str | None:
    """The server's token; None when its file is gone — a stop may remove it as this reads."""
    try:
        held = persist.read_text(protocol.token_file(name))
    except OSError:
        return None
    return held.strip() if held is not None else None


def address(listen: Listen, token: str) -> str:
    port = listen.port or DEFAULT_PORT    # a socket's: the local port its forwarding line names
    return f"http://{LOOPBACK}:{port}/#{protocol.TOKEN}={token}"


def forwarding(listen: Listen) -> str | None:
    if not listen.socket:
        return None
    return f"ssh -o ExitOnForwardFailure=yes -L {LOOPBACK}:{DEFAULT_PORT}:{listen.socket} {dirs.host()}"


def _end_stale(f) -> list[str]:
    """A stale server's leftovers: a child it names that still runs is ended, the files removed."""
    said = []
    if f.pidfile is not None and f.pidfile.child is not None and f.pidfile.child.alive():
        end(f.pidfile.child, group=True)   # a child leads its own group, as every child femkit starts
        said.append(f"ended its web process, still running, pid {f.pidfile.child.pid}")
    listen = f.pidfile.listen if f.pidfile else Listen.named(f.name)
    supervisor.remove_files(listen)
    return said


def _wait_answer(listen: Listen, token: str, alive, *, previous: Identity | None = None) -> tuple[bool, str]:
    """Until the child answers as this server — a child other than ``previous`` — the
    supervisor ends, or ANSWER_WAIT runs out."""
    deadline = time.monotonic() + ANSWER_WAIT
    said = "it has not answered"
    while time.monotonic() < deadline:
        if not alive():
            return False, "the supervisor ended"
        current = protocol.read_pidfile(protocol.pidfile(listen.name))
        if current is not None and current.child is not None and current.child != previous:
            ok, said = health.ask(listen, token, timeout=ASKED)
            if ok:
                return True, said
        time.sleep(protocol.TICK)
    return False, f"{said}, after {number_text(ANSWER_WAIT, "s")}"


# ------------------------------------------------------------------ results

def _serving(listen: str, forwarding: actions.Action | None, address: str) -> list:
    """What a person reads once a server answers: where it listens; for a socket, the line to
    run on their own machine, an action as every command to run is; the address to open."""
    blocks: list = [view.Text(text=reports.line(SERVE_START, "serving", listen=Sentence.plain(listen)))]
    if forwarding:
        blocks.append(view.Next(label=reports.line(SERVE_START, "forward"), actions=[forwarding]))
    return blocks + [view.Text(text=reports.line(SERVE_START, "open", address=Sentence.plain(address)))]


class ServeOutcome(Outcome):
    listen: str | None = Field(default=None, description="where it listens")
    address: str | None = Field(default=None, description="the address to open, with its token")
    forwarding: actions.Action | None = Field(default=None, description="for a socket: the line to run on your own "
                                                                        "machine")
    server_log: str | None = Field(default=None, description="the server's log")

    @property
    def report(self) -> view.Report:
        blocks: list = []
        if self.status == "failed":
            blocks += [view.Text(text=line) for line in self.plan.text(brief=True).splitlines()]
        if self.address and self.status == "done":
            blocks += _serving(self.listen or "", self.forwarding, self.address)
        said = self.server_log or (self.log if self.status == "failed" else None)   # the page not brought up to
        if said:                                                                     # date: that step's log
            blocks.append(view.Text(text=str(say(commandline.declared().words.log, path=Path(said)))))
        return view.Report(blocks=blocks)


def _forwarding(listen: Listen) -> actions.Action | None:
    """For a socket, the line to run on the person's own machine, as every step a person runs is."""
    line = forwarding(listen)
    return actions.shell(line) if line else None


def _outcome(plan: Plan, status: str, where: Path, listen: Listen, token: str | None,
             brought: Sequence[Outcome] = ()) -> ServeOutcome:
    """What a start, a foreground run, a restart or a stop ends with. Where the step that brings the
    page up to date did not finish (``brought``, its outcome; a stop has none), the plan stopped there
    — nothing started, or the running server left alone (web.md § 4) — and the outcome shows that
    step's log, with what it found; otherwise the server's log."""
    if brought and not brought[0].ok():
        return ServeOutcome(plan=plan, status="failed", log=brought[0].log, listen=listen.describe(),
                            issues=brought[0].issues)
    return ServeOutcome(plan=plan, status=status, log=str(where), listen=listen.describe(),
                        address=address(listen, token) if token else None, forwarding=_forwarding(listen),
                        server_log=str(protocol.log_file(listen.name)))


# ------------------------------------------------------------------ start and foreground

def _start_basis(req: ServeRequest, ctx: Context, verb: actions.Verb) -> dict:
    """Where ``verb`` would listen, that server's state, and the state of the environment it runs
    in: what a start rests on."""
    from femkit.envs.state import observe
    listen, environment = _listen(req, ctx, verb), _child_environment(ctx)
    return {"state": machine(ctx).observe(facts(listen.name)).value, "listen": listen.as_json(),
            environment: observe(ctx, environment)[1].value}


def _start_plan(req: ServeRequest, ctx: Context, detached: bool) -> Plan:
    listen = _listen(req, ctx, SERVE_START if detached else SERVE_FOREGROUND)
    f = facts(listen.name)
    m = machine(ctx)
    state = m.observe(f)
    require(ctx, f, state, "start")
    enter = _preflight(listen, ctx)
    done = does(ctx, f, state)     # what its table gives the state: the page brought up to date, a stale one cleaned
    held, steps = build.ahead(ctx, done)
    steps = [*steps, *([_step(m, f, CLEAN)] if CLEAN in done else [])]
    if LISTEN not in done:
        return Plan(subjects=(protocol.subject(listen.name),), holds=held, steps=tuple(steps))
    steps += [_step(m, f, LISTEN), _step(m, f, TOKEN)]
    uses = _uses(ctx)
    child = {"python": web_python(ctx), "module": _child(ctx).module, "enter": enter}
    if detached:
        shown = supervisor.argv(sys.executable, child["python"], child["module"], enter, listen,
                                {"socket": "<socket>", "lock": "<lock>", "use": [f"<{s}>" for s in uses]},
                                json.dumps(_holds(ctx, listen)), catalogue.units(ctx).megabytes(req.log_max_mb),
                                req.log_keep)
        steps += [_step(m, f, DETACH, shown), _step(m, f, ANSWER)]
        return Plan(subjects=(protocol.subject(listen.name),), shared=uses, holds=held, steps=tuple(steps))
    steps += [_step(m, f, ATTACH, supervisor.child_argv(enter, child["python"], child["module"], listen, "<socket>",
                                                         "<this process>"))]
    return Plan(subjects=(protocol.subject(listen.name),), shared=uses, holds={**held, "child": child},
                steps=tuple(steps))


def _step(m, f, task: str, argv=None) -> Step:
    """The plan's step that does the server's task ``task``, by its name, its sentence the table's
    (web.md § 4; core.md § 7)."""
    return Step(id=task, describe=str(m.said(task, f)), argv=tuple(argv) if argv is not None else None)


def _started(plan: Plan) -> tuple[Listen, object]:
    """Where it listens, as the plan rested on it, and its facts read by the start that holds its lock."""
    listen = Listen.from_json(plan.basis["listen"])
    return listen, facts(listen.name)


@operation(SERVE_START, result=ServeOutcome, subject="plan", surfaces=CLI_ALONE)
class ServeStart:
    """Start the page's server in the background, first bringing the page and the generated files up to
    date. Prints the address to open, with its token."""

    def plan(self, req: ServeRequest, ctx: Context) -> Plan:
        return _start_plan(req, ctx, detached=True)

    def observe(self, req: ServeRequest, ctx: Context) -> dict:
        return _start_basis(req, ctx, SERVE_START)

    def apply(self, plan: Plan, ctx: Context, observer) -> ServeOutcome:
        # the runner holds the server's lock (subject "plan")
        listen, f = _started(plan)
        held: dict = {}
        brought: list[Outcome] = []

        def do(step: Step, where: Path):
            if build.brings(step):    # the page first, where it is not up to date; failed, nothing starts
                return build.bring(step, plan, ctx, observer, brought)
            if step.id == CLEAN:
                for line in _end_stale(f):
                    observer.note(line)
            elif step.id == LISTEN:
                private_dir(dirs.runtime_dir())
                held["socket"] = _bind(listen)
            elif step.id == TOKEN:
                held["token"] = _write_token(listen)
            elif step.id == DETACH:
                sock, lock_fd = held["socket"], locks.held_fd(protocol.subject(listen.name))
                use_fds = {f"<{s}>": locks.held_fd(s) for s in plan.shared}
                fds = {"<socket>": str(sock.fileno()), "<lock>": str(lock_fd), **{k: str(v) for k, v in use_fds.items()}}
                argv = [fds.get(a, a) for a in step.argv]   # the plan's command, its descriptors now known
                held["supervisor"] = start_detached(argv, keep_fds=(sock.fileno(), lock_fd, *use_fds.values()),
                                                    env=dirs.femkit_env(start.clean(ctx)), cwd=paths.checkout(),
                                                    log=protocol.supervisor_log(listen.name))
                sock.close()  # the supervisor holds it now
            elif step.id == ANSWER:
                ok, said = _wait_answer(listen, held["token"], held["supervisor"].alive)
                observer.note(said)
                if not ok:
                    for log in (protocol.supervisor_log(listen.name), protocol.log_file(listen.name)):
                        for line in (tail(log, TAIL_LINES) if log.exists() else []):
                            observer.note(f"  {line}")
                    return "failed", protocol.log_file(listen.name)
            return "done", None

        try:
            status, where = run_steps(plan, ctx, observer, do)
        finally:
            if "socket" in held and held["socket"].fileno() >= 0:
                held["socket"].close()
                if "supervisor" not in held:
                    supervisor.remove_files(listen)
        return _outcome(plan, status, where, listen, held.get("token") if status == "done" else None, brought)


@operation(SERVE_FOREGROUND, result=ServeOutcome, subject="plan", surfaces=CLI_ALONE)
class ServeForeground:
    """Run the page's server in this terminal, bringing the page up to date first as `serve start` does.
    Ctrl-C stops it; `serve status`, `restart` and `stop` work on it from another terminal."""

    def plan(self, req: ServeRequest, ctx: Context) -> Plan:
        return _start_plan(req, ctx, detached=False)

    def observe(self, req: ServeRequest, ctx: Context) -> dict:
        return _start_basis(req, ctx, SERVE_FOREGROUND)

    def apply(self, plan: Plan, ctx: Context, observer) -> ServeOutcome:
        req = ServeRequest.model_validate(plan.request)
        # the runner holds the server's lock (subject "plan") for as long as the supervisor runs
        listen, f = _started(plan)
        held: dict = {}
        brought: list[Outcome] = []

        def announce(child: Identity) -> None:
            def wait() -> None:
                ok, said = _wait_answer(listen, held["token"], lambda: True)
                if ok:   # the report `start` ends with, written as every report is (web.md § 7.6)
                    served = view.Report(blocks=_serving(listen.describe(), _forwarding(listen),
                                                         address(listen, held["token"])))
                    for line in text.report(served).splitlines():
                        observer.note(line)
            threading.Thread(target=wait, daemon=True).start()

        def do(step: Step, where: Path):
            if build.brings(step):    # the page first, where it is not up to date; failed, nothing starts
                return build.bring(step, plan, ctx, observer, brought)
            if step.id == CLEAN:
                for line in _end_stale(f):
                    observer.note(line)
            elif step.id == LISTEN:
                private_dir(dirs.runtime_dir())
                held["socket"] = _bind(listen)
            elif step.id == TOKEN:
                held["token"] = _write_token(listen)
            elif step.id == ATTACH:
                for subject in (protocol.subject(listen.name), *plan.shared):  # the runner's holds, named as the server
                    locks.adopt(locks.held_fd(subject), *_holds(ctx, listen))
                child = plan.holds["child"]                                     # the child the plan showed
                code = supervisor.supervise(listen, held["socket"].fileno(), child["python"], child["module"],
                                            child["enter"], start.clean(ctx),
                                            log_max_bytes=catalogue.units(ctx).megabytes(req.log_max_mb),
                                            log_keep=req.log_keep, echo=sys.stdout.buffer,
                                            on_child=announce)
                return ("done" if code == 0 else "failed"), protocol.log_file(listen.name)
            return "done", None

        try:
            status, where = run_steps(plan, ctx, observer, do)
        finally:
            if "socket" in held:
                held["socket"].close()
            supervisor.remove_files(listen)
        return _outcome(plan, status, where, listen, None, brought)


# ------------------------------------------------------------------ restart and stop

def _child_locks(f, force: bool, verb: actions.Verb) -> None:
    """Refused while the child holds an operation's lock, unless forced, naming each."""
    child = f.pidfile.child if f.pidfile else None
    if child is None or force or not child.alive():   # a process ID alone names no child: its start time too
        return
    own = protocol.subject(f.name)  # the kernel names the process that took a lock; the server's was taken by `start`
    held = sorted(s for s, pid in locks.holders().items() if pid == child.pid and s != own)
    if held:
        raise Refused(say("a command started from the page is running ({held}) and would stop with it", held=held),
                      (actions.command(verb, force=True, **protocol.target(f.name)),), code="operation-running",
                      subject=f.name)


def _signal(f, sig: int) -> Identity:
    """Signal the supervisor the pidfile names, only when it is that process (core.md § 8)."""
    who = f.pidfile.supervisor
    if not process.signal(who, sig):
        raise PlanStale(say("the server ended since the plan was made; plan again"), (actions.command(SERVE_STATUS),),
                        code="supervisor-ended", subject=f.name)
    return who


@operation(SERVE_RESTART, result=ServeOutcome, surfaces=CLI_ALONE)
class ServeRestart:
    """Restart the server, keeping its address and token, first bringing the page and the generated
    files up to date. A change to femkit's code takes effect then."""

    def plan(self, req: TargetRequest, ctx: Context) -> Plan:
        name = _target(req, ctx).name
        f = facts(name)
        m = machine(ctx)
        state = m.observe(f)
        require(ctx, f, state, "restart")
        done = does(ctx, f, state)                   # what its table gives the state
        if NEW_CHILD not in done:
            return Plan()
        _preflight(f.pidfile.listen, ctx)
        _child_locks(f, req.force, SERVE_RESTART)
        held, bringing = build.ahead(ctx, done)
        return Plan(holds=held, steps=(*bringing, _step(m, f, NEW_CHILD), _step(m, f, ANSWERED)))

    def observe(self, req: TargetRequest, ctx: Context) -> dict:
        """The supervisor the pidfile names: the one a restart signals."""
        f = facts(_target(req, ctx).name)
        return {"supervisor": f.pidfile.supervisor.as_json() if f.pidfile else None}

    def apply(self, plan: Plan, ctx: Context, observer) -> ServeOutcome:
        req = TargetRequest.model_validate(plan.request)
        f = facts(_target(req, ctx).name)
        _child_locks(f, req.force, SERVE_RESTART)  # again: the page may have started one since the plan
        listen, token, held = f.pidfile.listen, _read_token(f.name), {}
        brought: list[Outcome] = []

        def do(step: Step, where: Path):
            if build.brings(step):    # the page first; failed, the running server is left alone
                return build.bring(step, plan, ctx, observer, brought)
            if step.id == NEW_CHILD:
                held["supervisor"] = _signal(f, signal.SIGHUP)
            elif step.id == ANSWERED:
                ok, said = _wait_answer(listen, token or "", held["supervisor"].alive, previous=f.pidfile.child)
                observer.note(said)
                return ("done" if ok else "failed"), protocol.log_file(listen.name)
            return "done", None

        status, where = run_steps(plan, ctx, observer, do)
        return _outcome(plan, status, where, listen, token if status == "done" else None, brought)


@operation(SERVE_STOP, result=ServeOutcome, subject="plan", surfaces=CLI_ALONE)
class ServeStop:
    """Stop the server. Its token, and its socket if it has one, are removed."""

    def plan(self, req: TargetRequest, ctx: Context) -> Plan:
        name = _target(req, ctx).name
        f = facts(name)
        m = machine(ctx)
        state = m.observe(f)
        require(ctx, f, state, "stop")
        done = does(ctx, f, state)    # what its table gives the state: nothing, a stale one's files, a stop
        if CLEAN in done:
            return Plan(subjects=(protocol.subject(name),),   # free since its supervisor ended: held while cleaning
                        steps=(_step(m, f, CLEAN),))
        steps: tuple[Step, ...] = ()
        if STOP in done:
            _child_locks(f, req.force, SERVE_STOP)
            steps = (_step(m, f, STOP), _step(m, f, GONE))
        return Plan(steps=steps)   # the running supervisor holds the server's lock

    def observe(self, req: TargetRequest, ctx: Context) -> dict:
        """The server's state: what a stop does depends on it — read under the lock it holds on a
        stale server as under none (core.md § 5)."""
        return {"state": machine(ctx).observe(facts(_target(req, ctx).name)).value}

    def apply(self, plan: Plan, ctx: Context, observer) -> ServeOutcome:
        req = TargetRequest.model_validate(plan.request)
        name = _target(req, ctx).name
        f = facts(name)
        listen = f.pidfile.listen if f.pidfile else Listen.named(name)
        if any(s.id == STOP for s in plan.steps):
            _child_locks(f, req.force, SERVE_STOP)  # again: the page may have started one since the plan

        def do(step: Step, where: Path):
            if step.id == CLEAN:
                for line in _end_stale(f):
                    observer.note(line)
            elif step.id == STOP:
                _signal(f, signal.SIGTERM)
            elif step.id == GONE:
                # Ended, and its lock free: each seen, since the kernel frees the lock as the process
                # exits, a moment before it has ended (web.md § 4).
                def going() -> bool:
                    return locks.is_held(protocol.subject(name)) or f.pidfile.supervisor.alive()
                deadline = time.monotonic() + STOP_WAIT
                while going() and time.monotonic() < deadline:
                    time.sleep(protocol.TICK)
                if going():
                    end(f.pidfile.supervisor, grace=0)   # alone: in a terminal it may share a group with others
                    if f.pidfile.child:
                        end(f.pidfile.child, grace=0, group=True)
                    supervisor.remove_files(listen)
                    observer.note("it did not end in time: killed")
            return "done", None

        status, where = run_steps(plan, ctx, observer, do)
        return _outcome(plan, status, where, listen, None)


# ------------------------------------------------------------------ status

class ServerRow(Model):
    name: str = Field(description="the port, or `sock`")
    host: str = Field(description="the host it was started on")
    state: str = Field(description="its state", json_schema_extra={"doc": "web.md § 4"})
    listen: str | None = Field(default=None, description="where it listens")
    supervisor: int | None = Field(default=None, description="the server's process ID")
    child: int | None = Field(default=None, description="its web process's ID")
    foreground: bool = Field(default=False, description="run by `serve foreground` in a terminal")
    answers: bool | None = Field(default=None, description="whether it answers; unknown unless it runs")
    said: str = Field(default="", description="what it answered when asked")
    log: str = Field(description="the server's log")


class StatusResult(Result):
    servers: list[ServerRow] = Field(default_factory=list)
    address: str | None = Field(default=None, description="for one server named, running: the address to open, "
                                                           "with its token")
    next: list[actions.Action] = Field(default_factory=list, description="for each server up but not answering: the "
                                       "line that writes its stacks to its stacks log, and its restart")

    @property
    def report(self) -> view.Report:
        if not self.servers:
            return view.Report(blocks=[view.Text(text=reports.line(SERVE_STATUS, "none"))])
        rows = [{"listen": s.listen or s.name,
                 "state": s.state + (" (foreground)" if s.foreground else ""),
                 "supervisor": (f"pid {s.supervisor}" + (f", web process {s.child}" if s.child else ""))
                 if s.supervisor else "",
                 "answers": "" if s.answers is None else "answers" if s.answers else f"NOT ANSWERING: {s.said}"}
                for s in self.servers]
        blocks: list = [view.Table.of(ServerRow, rows, "listen", "state", "supervisor", "answers")]
        if self.address:
            blocks.append(view.Text(text=reports.line(SERVE_START, "open", address=Sentence.plain(self.address))))
        if self.next:
            blocks.append(view.Next(label=reports.line(SERVE_STATUS, "not_answering"), actions=self.next))
        return view.Report(blocks=blocks)


def _not_answering(ctx: Context, servers: list[ServerRow]) -> list[actions.Action]:
    """For each server up and not answering: the line that dumps its child's stacks into the stacks
    log, and its restart, as its state's table gives it (web.md § 4)."""
    m, steps = machine(ctx), []
    for s in servers:
        if s.answers is False:
            f = facts(s.name)
            steps += [actions.shell(f"kill -USR1 {s.child}")] if s.child else []
            restart = m.allowed(m.observe(f)).get(RESTART)
            steps += [restart.next(f)] if restart is not None else []
    return steps


def _row(ctx: Context, name: str) -> ServerRow:
    f = facts(name)
    m = machine(ctx)
    state = m.observe(f)
    p = f.pidfile
    row = ServerRow(name=name, host=p.host if p else dirs.host(), state=state.value,
                    listen=p.listen.describe() + (f" on {p.host}" if state is m.states.elsewhere else "") if p else None,
                    supervisor=p.supervisor.pid if p else None,
                    child=p.child.pid if p and p.child else None,
                    foreground=bool(p and p.foreground), log=str(protocol.log_file(name)))
    if state is m.states.running and p is not None:
        token = _read_token(name)
        ok, said = health.ask(p.listen, token or "") if token else (False, "its token file is gone")
        row = row.model_copy(update={"answers": ok, "said": said})
    return row


@operation(SERVE_STATUS, result=StatusResult)
def serve_status(req: ServeStatusRequest, ctx: Context) -> StatusResult:
    """Show your servers here: is each up, and does it answer. Name one with --port or --socket
    to print its address, with its token, too."""
    if req.port is not None or req.socket:
        name = _target(req, ctx).name
        row = _row(ctx, name)
        token = _read_token(name) if row.answers else None
        p = protocol.read_pidfile(protocol.pidfile(name))
        return StatusResult(servers=[row], address=address(p.listen, token) if token and p else None,
                            next=_not_answering(ctx, [row]))
    rows = [_row(ctx, n) for n in protocol.named()]
    return StatusResult(servers=rows, next=_not_answering(ctx, rows))
