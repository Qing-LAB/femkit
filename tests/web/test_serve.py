"""Serving the web application: the server's state machine, its verbs and its supervisor
(web.md § 4), and every request checked (§ 5). These start real processes on a free
loopback port, with this test's own directories."""

from __future__ import annotations

import gzip
import json
import os
import signal
import socket
import stat
import sys
import time
from pathlib import Path

import pytest

from tests import kit
from tests.kit import (activation_stated, apply, ctx, free_port, hold, laplace, planned, refused, run,  # noqa: F401
                       server_started, this_machine, wait_until)
from femkit import registry
from femkit.core import clock, dirs, locks
from femkit.core.eventlog import EventLog
from femkit.core.errors import Busy, PlanStale, Refused, UsageError
from femkit.core.operations import Context, OperationAddress, operations_root
from femkit.core import view
from femkit.core.operations import Outcome
from femkit.core.view import Verb
from femkit.core.process import GRACE, Identity, end, identify, start_detached
from femkit.server import health, protocol
from femkit.server.protocol import Listen, LogRoll, Pidfile
from femkit.core.schema import Model
from pydantic import model_validator
from femkit.server.state import ServerFacts, facts, machine

HERE = socket.gethostname()


@pytest.fixture
def server():
    """A started server on a free port; the web tier's finalizer stops it after the test, whatever
    state the test left it in (testing.md § 2.2)."""
    return server_started()[0]


@pytest.fixture
def short_home(tmp_path_factory, monkeypatch) -> Path:
    """femkit's home at a path short enough for its socket (web.md § 4): a folder of the worker's
    own, given as the test's home — where the finalizer finds a server the test left (testing.md
    § 2.2) — its config.toml stating this machine's activation, as the test's first home did."""
    home = tmp_path_factory.mktemp("fk")
    monkeypatch.setenv("FEMKIT_HOME", str(home))
    activation_stated()
    return home


# ------------------------------------------------------------------ the state machine

def _pidfile(alive: bool, host: str = HERE) -> Pidfile:
    me = identify(os.getpid())
    supervisor = me if alive else Identity(me.pid, me.start + 1, me.boot)  # a recycled pid: another start time
    return Pidfile(supervisor=supervisor, child=None, host=host, listen=Listen(port=8000), foreground=False)


@pytest.mark.parametrize("locked, exists, pidfile, state", [
    (False, False, None, "stopped"),
    (False, True, "alive", "stale"),           # the lock is free: its supervisor is gone, whatever the pid says
    (False, True, None, "stale"),              # an unreadable pidfile left behind
    (True, True, "alive", "running"),
    (True, True, "recycled", "starting"),      # the pid runs, but not with the start time recorded
    (True, False, None, "starting"),
    (False, True, "elsewhere", "elsewhere"),
])
def test_the_server_state_is_observed_from_its_lock_and_pidfile(locked, exists, pidfile, state):
    """Fails if a server's state is guessed from a process ID alone, or the rules of web.md
    § 4 apply out of their order: the lock is the supervisor's liveness."""
    p = {"alive": _pidfile(True), "recycled": _pidfile(False), "elsewhere": _pidfile(True, host="other-host"),
         None: None}[pidfile]
    assert machine(ctx()).observe(ServerFacts("8000", HERE, locked, exists, p)) == state


# ------------------------------------------------------------------ the verbs, live

def test_start_serves_with_its_token_and_a_second_start_is_refused(server):
    """Fails if `start` returns before its child answers as itself, leaves the server's lock
    free, or lets a second server start on the same address (web.md § 4)."""
    name = str(server)
    f = facts(name)
    assert machine(ctx()).observe(f) == "running" and f.locked
    token = protocol.token_file(name).read_text().strip()
    assert health.ask(Listen(port=server), token)[0]
    assert not health.ask(Listen(port=server), "another token")[0]  # an impostor's proof would not match
    assert stat.S_IMODE(protocol.token_file(name).stat().st_mode) == 0o600
    with refused(Refused, "not-allowed", str(server)):
        apply("serve.start", port=server, tcp=True)


@pytest.mark.parametrize("subject", ["env-web", "control"])
def test_a_running_server_holds_its_environments_until_it_stops(server, subject):
    """Fails if the web environment, which runs the server's child, or the control environment,
    which runs its supervisor, can be changed under a running server — its supervisor not holding
    `env-web` and `control` shared — or the refusal does not offer this server's stop, or the hold
    outlives the server (web.md § 4, envs.md § 8.2, core.md § 5)."""
    with refused(Busy, "held", subject) as caught:
        locks.require_free(subject)
    assert f"the web server on 127.0.0.1:{server}" in kit.apart(caught.value.sentence, "users")   # the holder named
    assert [n.command for n in caught.value.next] == [f"femkit serve stop --port {server}"]
    assert apply("serve.stop", port=server).ok()
    locks.require_free(subject)


def test_stop_ends_both_processes_and_removes_its_files(server):
    """Fails if `stop` leaves the supervisor, the child, the pidfile or the token behind."""
    name = str(server)
    p = protocol.read_pidfile(protocol.pidfile(name))
    assert apply("serve.stop", port=server).ok()
    assert not p.supervisor.alive() and not p.child.alive()
    assert not protocol.pidfile(name).exists() and not protocol.token_file(name).exists()
    assert machine(ctx()).observe(facts(name)) == "stopped"


def test_restart_replaces_the_child_and_keeps_the_token(server):
    """Fails if `restart` does not bring up a new child, or changes the address's token."""
    name = str(server)
    before = protocol.read_pidfile(protocol.pidfile(name))
    token = protocol.token_file(name).read_text()
    assert apply("serve.restart", port=server).ok()
    after = protocol.read_pidfile(protocol.pidfile(name))
    assert after.child != before.child and after.supervisor == before.supervisor
    assert protocol.token_file(name).read_text() == token and health.ask(Listen(port=server), token.strip())[0]


def test_a_child_killed_by_a_signal_is_respawned_and_twice_in_30_s_the_supervisor_gives_up(server):
    """Fails if a killed child is not replaced, or a child dying again at once is respawned
    in a loop instead of the supervisor giving up and removing its files (web.md § 4)."""
    name = str(server)
    first = protocol.read_pidfile(protocol.pidfile(name))
    os.kill(first.child.pid, signal.SIGKILL)
    assert wait_until(lambda: (p := protocol.read_pidfile(protocol.pidfile(name))) is not None
                      and p.child not in (None, first.child))
    second = protocol.read_pidfile(protocol.pidfile(name))
    os.kill(second.child.pid, signal.SIGKILL)
    assert wait_until(lambda: not first.supervisor.alive())
    assert not protocol.pidfile(name).exists() and not protocol.token_file(name).exists()
    assert "giving up" in protocol.log_file(name).read_text()


def test_a_child_that_exits_by_itself_ends_the_supervisor_and_the_server_is_stopped(server):
    """Fails if a child exiting with an error is respawned, or leaves a supervisor serving
    nothing, or its files behind: the next child cannot load config.toml, and the server is
    then stopped, as `status` sees it (web.md § 4)."""
    from femkit.core import dirs
    name = str(server)
    p = protocol.read_pidfile(protocol.pidfile(name))
    dirs.config_dir().mkdir(parents=True, exist_ok=True)
    (dirs.config_dir() / "config.toml").write_text("[no_such_section]\nx = 1\n")
    os.kill(p.child.pid, signal.SIGKILL)  # the respawned child meets the broken file
    assert wait_until(lambda: not p.supervisor.alive())
    assert machine(ctx()).observe(facts(name)) == "stopped"
    assert not protocol.pidfile(name).exists() and not protocol.token_file(name).exists()
    log = protocol.log_file(name).read_text()
    assert "config.toml does not load" in log and "not respawned" in log


def test_a_supervisor_killed_outright_leaves_a_stale_server_its_child_ends_with(server):
    """Fails if a supervisor's death goes unobserved, or leaves its child serving: the lock is
    released by the kernel, the child ends by its parent-death signal, and `start` clears
    what was left (web.md § 4, core.md § 8)."""
    name = str(server)
    p = protocol.read_pidfile(protocol.pidfile(name))
    os.kill(p.supervisor.pid, signal.SIGKILL)
    assert wait_until(lambda: not p.child.alive())
    assert machine(ctx()).observe(facts(name)) == "stale"
    assert apply("serve.start", port=server, tcp=True).ok()
    assert machine(ctx()).observe(facts(name)) == "running"


@pytest.mark.parametrize("verb", ["serve.start", "serve.foreground"])
def test_a_port_stated_where_the_server_would_listen_on_a_socket_is_refused(verb):
    """Fails if `start` or `foreground` drops a stated port and listens on a Unix socket — the
    default on a login node, which these tests stand on — instead of refusing, offering the command
    typed again with the port over TCP, never another command (web.md § 4)."""
    with refused(UsageError, "port-without-tcp", "port") as caught:
        apply(verb, port=9000)
    offered = caught.value.next[0].call
    assert (offered.operation, offered.request) == (verb, {"tcp": True, "port": 9000})


@pytest.mark.parametrize("verb", ["serve.start", "serve.stop", "serve.status"])
def test_a_port_stated_beside_the_socket_is_refused_not_dropped(verb):
    """Fails if `--socket --port N` acts on the socket's server and drops the port stated, or is
    refused otherwise than as the request's own refusal, naming both, with no next step (web.md § 4;
    api.md § 4.1)."""
    with refused(UsageError, "options-contradict", verb) as caught:
        (run if verb == "serve.status" else apply)(verb, socket=True, port=9000)
    assert kit.apart(caught.value.sentence, "first", "second") == ["--socket", "--port"] and caught.value.next == ()


def test_a_plan_to_start_makes_nothing_not_even_the_runtime_folder():
    """Fails if planning `serve start` — `--dry-run` — makes the runtime folder: looking
    writes nothing (api.md § 3)."""
    planned("serve.start", port=free_port(), tcp=True)
    assert not dirs.folders()["run"].exists()


def test_start_refuses_its_plan_when_the_web_environment_changed_since(web_environment):
    """Fails if a start applies a plan made while the web environment it runs in was ready,
    after that environment changed: the server's steps would run, then fail (web.md § 4, api.md § 3)."""
    port = free_port()
    op, plan, c = planned("serve.start", port=port, tcp=True)
    (web_environment.prefix / ".femkit" / "manifest.json").unlink()        # another shell, meanwhile
    with refused(PlanStale, "basis-changed"):
        op.apply(plan, c)


@pytest.mark.parametrize("verb", ["serve.start", "web.test"])
def test_a_current_page_is_not_built_and_a_format_page_that_differs_is_written_first(verb, request):
    """Fails if, with the page up to date — `web test` brought it so before the tier — `serve start` or
    `web test` plans to build it, or to write a generated file, all the same; or if, where only a
    format page differs from femkit's definitions — a declaration it renders into `docs/formats/` and
    into none of the page's generated inputs, as an update that changed a key's help leaves it — the
    plan builds the page, which nothing of it changed, or does not write that page first, in a step
    of the server's task `generate` holding `schema docs`' plan, so the format pages stay old (web.md
    § 3: "otherwise, where a file `schema docs` writes still differs from what femkit's definitions
    give now, `schema docs`' plan … the format pages are written, and nothing is built"; § 12)."""
    from femkit.core.operations import Plan
    build, generate = "build", "generate"                                       # the server table's tasks
    asked = {"port": free_port(), "tcp": True} if verb == "serve.start" else {}
    current = [s.id for s in planned(verb, **asked)[1].steps]                   # the shipped definitions
    assert not {build, generate} & set(current), current
    definitions = request.getfixturevalue("definitions")
    kit.rewrite(definitions / kit.REWORDED[0], *kit.REWORDED[1:])               # one format page alone differs
    plan = planned(verb, **asked)[1]
    first, docs = plan.steps[0], planned("schema.docs")[1].steps
    held = Plan.model_validate(plan.holds.get(first.id) or {})
    assert (first.id, held.operation) == (generate, "schema.docs") and build not in {s.id for s in plan.steps}, \
        [s.id for s in plan.steps]
    assert docs and [(s.id, s.describe) for s in held.steps] == [(s.id, s.describe) for s in docs]


def test_the_supervisor_runs_as_the_plan_showed_it():
    """Fails if `serve start` runs a supervisor command other than its plan's — built again at
    apply — beyond the descriptors only the apply knows (api.md § 3)."""
    port = free_port()
    outcome = apply("serve.start", port=port, tcp=True)
    shown = next(s for s in outcome.plan.steps if s.id == "detach").argv
    p = protocol.read_pidfile(protocol.pidfile(str(port)))
    ran = [a.decode() for a in Path(f"/proc/{p.supervisor.pid}/cmdline").read_bytes().split(b"\0")[:-1]]
    differ = {a: b for a, b in zip(shown, ran) if a != b}
    assert len(ran) == len(shown) and set(differ) == {"<socket>", "<lock>", "<env-web>", "<control>"}
    assert all(b.isdigit() for b in differ.values())


def test_stop_holds_a_stale_servers_lock_while_it_cleans(server):
    """Fails if `stop` removes a stale server's files without its lock, so a `start` meanwhile
    would have its new files removed (web.md § 4)."""
    name = str(server)
    p = protocol.read_pidfile(protocol.pidfile(name))
    os.kill(p.supervisor.pid, signal.SIGKILL)
    assert wait_until(lambda: not p.child.alive())
    op, plan, c = planned("serve.stop", port=server)
    holder = hold(protocol.subject(name), "alone")                       # a start, meanwhile
    try:
        with refused(Busy, "held"):
            op.apply(plan, c)
    finally:
        holder.stdin.close()
        holder.wait()
    assert op.apply(plan, c).ok()                                        # the start gone: stop cleans under its lock
    assert not protocol.pidfile(name).exists() and machine(ctx()).observe(facts(name)) == "stopped"


def test_a_token_file_an_ended_server_left_does_not_stop_the_next_start():
    """Fails if a token file left without a pidfile — its server ended before removing it —
    makes `start` fail instead of being replaced (web.md § 4)."""
    port = free_port()
    left = protocol.token_file(str(port))
    left.parent.mkdir(parents=True, exist_ok=True)
    left.write_text("an ended server's token")
    started = apply("serve.start", port=port, tcp=True)
    assert started.ok(), started.text()
    assert left.read_text() != "an ended server's token"


def test_an_address_held_by_another_program_is_refused_before_anything_detaches():
    """Fails if `start` detaches a supervisor that cannot serve, instead of refusing in the
    terminal (web.md § 4)."""
    with socket.socket() as holder:
        holder.bind(("127.0.0.1", 0))
        holder.listen(1)
        port = holder.getsockname()[1]
        with refused(Refused, "address-held"):
            apply("serve.start", port=port, tcp=True)
    assert not protocol.pidfile(str(port)).exists() and not protocol.token_file(str(port)).exists()


def test_a_page_declaration_that_does_not_load_is_refused_before_anything_detaches(definitions):
    """Fails if `start` detaches a supervisor whose child would end at once, unable to load the
    page's declaration, instead of refusing in the terminal (web.md § 4: "it refuses before it
    detaches")."""
    declaration = definitions / "web" / "page.toml"   # the test's own copy, by the path it was given
    declaration.write_text("")                         # it declares no app and no workspace
    port = free_port()
    with refused(Refused, "page-does-not-load", str(declaration)):
        apply("serve.start", port=port, tcp=True)
    assert not protocol.pidfile(str(port)).exists() and not protocol.token_file(str(port)).exists()


def test_restart_over_a_configuration_that_does_not_load_is_refused_and_the_server_left_alone(server):
    """Fails if `restart` signals the supervisor when a fresh child could not load
    config.toml — the server would then be down (web.md § 4)."""
    from femkit.core import dirs
    (dirs.config_dir()).mkdir(parents=True, exist_ok=True)
    (dirs.config_dir() / "config.toml").write_text("[no_such_section]\nx = 1\n")
    before = protocol.read_pidfile(protocol.pidfile(str(server)))
    with refused(Refused, "config-does-not-load", "config.toml"):
        apply("serve.restart", port=server)
    assert protocol.read_pidfile(protocol.pidfile(str(server))).child == before.child


def test_stop_is_refused_while_the_child_holds_an_operation_lock_unless_forced(server):
    """Fails if `stop` would end an operation the page started without saying so; which
    locks the child holds is read from the kernel, never from a lock file (web.md § 4)."""
    import fcntl
    p = protocol.read_pidfile(protocol.pidfile(str(server)))
    path = locks.lock_path("env-demo")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_RDWR | os.O_CREAT)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        holders = locks.holders()
        assert holders.get("env-demo") == os.getpid()
        # the test process plays the child: the pidfile names it as the child
        Pidfile(supervisor=p.supervisor, child=identify(os.getpid()), host=p.host, listen=p.listen, foreground=p.foreground).write()
        with refused(Refused, "operation-running", str(server)) as caught:
            apply("serve.stop", port=server)
        assert "env-demo" in kit.apart(caught.value.sentence, "held")   # the lock it holds, named
        op, ctx = registry.operations()["serve.stop"], Context.from_process()
        Pidfile(supervisor=p.supervisor, child=p.child, host=p.host, listen=p.listen, foreground=p.foreground).write()
        planned = op.plan(op.request_from({"port": server}, ctx), ctx)  # planned while the child held nothing
        Pidfile(supervisor=p.supervisor, child=identify(os.getpid()), host=p.host, listen=p.listen, foreground=p.foreground).write()
        with refused(Refused, "operation-running", str(server)):     # and checked again when applying
            op.apply(planned, ctx)
        assert apply("serve.stop", port=server, force=True).ok()  # forced, it stops all the same
    finally:
        os.close(fd)
    assert not p.supervisor.alive()


#: A stand-in supervisor: it holds the server's lock alone, as a supervisor does, until it is asked to
#: stop; then it frees the lock and ends a moment later — the order of any process's end, where the
#: kernel frees its locks before the process has ended, drawn out here so a stop that looks at the lock
#: alone returns while it still runs.
STAND_IN = """
import fcntl, os, signal, sys, time
from femkit.core import locks
def stopped(signum, frame):
    fcntl.flock(locks.held_fd(sys.argv[1]), fcntl.LOCK_UN)
    time.sleep(float(sys.argv[2]))
    os._exit(0)
signal.signal(signal.SIGTERM, stopped)
with locks.subject_lock(sys.argv[1]):
    print("held", flush=True)
    sys.stdin.read()
"""
#: How long the stand-in lives on after freeing its lock: many times the stop's look at it.
LINGER = 1.0


@pytest.mark.parametrize("force", [False, True])
def test_stop_returns_once_the_supervisor_has_ended_not_once_its_lock_is_free(force):
    """Fails if `stop`, forced or not, returns while the supervisor still runs — its lock free, the
    process not ended yet (web.md § 4: "forced or not, returns once the supervisor has ended and its
    lock is free")."""
    import subprocess
    import sys
    from femkit.server import supervisor
    listen = Listen(port=free_port())
    stand_in = subprocess.Popen([sys.executable, "-c", STAND_IN, protocol.subject(listen.name), str(LINGER)],
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        assert stand_in.stdout.readline().strip() == "held"
        who = identify(stand_in.pid)
        Pidfile(supervisor=who, child=None, host=dirs.host(), listen=listen, foreground=False).write()
        assert machine(ctx()).observe(facts(listen.name)) == "running"
        assert apply("serve.stop", port=listen.port, force=force).ok()
        assert not who.alive()
    finally:
        stand_in.kill()
        stand_in.wait()
        supervisor.remove_files(listen)


def test_status_tells_up_from_answering(server):
    """Fails if `status` calls a server healthy because its process is up — a child that is
    alive and not answering is reported — or writes anything, its server's log included, of a
    server that answers as of one that does not: looking writes nothing (web.md § 4, api.md § 3)."""
    import http.client
    name = str(server)
    p = protocol.read_pidfile(protocol.pidfile(name))
    before = len(protocol.log_file(name).read_text())
    row = run("serve.status").servers[0]
    assert (row.state, row.answers) == ("running", True)
    # A request the log does hold, after the status: once its line is there, any line before it is too.
    token = protocol.token_file(name).read_text().strip()
    conn = http.client.HTTPConnection("127.0.0.1", server, timeout=10)
    conn.request("GET", "/api/operations", headers={"Authorization": f"Bearer {token}"})
    conn.getresponse().read()
    conn.close()
    since = lambda: protocol.log_file(name).read_text()[before:]  # noqa: E731
    assert wait_until(lambda: "GET /api/operations " in since())
    assert protocol.HEALTH_ROUTE not in since(), since()
    os.kill(p.child.pid, signal.SIGSTOP)  # up, and silent
    try:
        log = protocol.log_file(name).read_text()
        row = run("serve.status", port=server).servers[0]
        assert (row.state, row.answers) == ("running", False)
        assert protocol.log_file(name).read_text() == log
    finally:
        os.kill(p.child.pid, signal.SIGCONT)


@pytest.mark.parametrize("verb", ["serve.start", "serve.stop", "serve.restart"])
def test_a_server_another_command_is_starting_is_refused_naming_that_command(verb):
    """Fails if `start`, `stop` or `restart` meets a server whose lock another process holds,
    with no pidfile yet, and does not name that process — the person cannot tell what holds it
    (web.md § 4, the `starting` row)."""
    port = free_port()
    holder = hold(protocol.subject(str(port)), "alone")                   # a start, meanwhile
    try:
        with refused(Busy, "starting", str(port)) as caught:
            apply(verb, port=port, **({"tcp": True} if verb == "serve.start" else {}))
        assert kit.apart(caught.value.sentence, "holder") == [str(holder.pid)]
    finally:
        holder.stdin.close()
        holder.wait()


@pytest.mark.parametrize("verb", ["serve.start", "web.build"])
def test_serving_and_building_refuse_a_web_environment_not_ready_alike(web_environment, verb):
    """Fails if `serve start` or `web build` plans while the web environment is not ready, or
    the two refuse it differently: one check, offering what its state allows, as its table gives
    it (web.md §§ 3–4; envs.md § 2.2)."""
    from femkit.envs import layout
    from femkit.envs.state import observe, steps
    layout.manifest_file(web_environment.prefix).unlink()                 # no longer as an install leaves it
    c = ctx()
    state = observe(c, "web")[1]
    with refused(Refused, "not-allowed", "web") as caught:
        planned(verb, **({"port": free_port(), "tcp": True} if verb == "serve.start" else {}))
    assert [n.command for n in caught.value.next] == [n.command for n in steps(c, "web", state)]


def test_a_process_is_signalled_only_when_it_is_the_one_identified():
    """Fails if `end` signals a process ID that names another process now (core.md § 8)."""
    me = identify(os.getpid())
    recycled = Identity(me.pid, me.start + 1, me.boot)
    assert not recycled.alive() and end(recycled) is False  # it would have killed this test


# ------------------------------------------------------------------ the log

def test_the_log_is_private_capped_and_rotated(tmp_path):
    """Fails if the log can be read by others, grows without bound, keeps more archives than asked,
    or a rotation reads each older archive and writes it again instead of renaming it one place up —
    a copy costs as much as every archive kept, and one interrupted leaves an archive cut short (web.md
    § 4: "Over its size limit, the log is closed and compressed to `serve-<name>.log.1.gz`. Each older
    archive is renamed one place up, through the core …, and never read and written again. Only the
    newest few are kept")."""
    path = tmp_path / "logs" / "serve-1.log"
    roll = LogRoll(path, max_bytes=100, keep=2)
    for i in range(9):
        roll.write(f"line {i:03d} ".encode() * 10)
    first = (path.parent / "serve-1.log.1.gz").stat().st_ino            # the first archive, before the last rotation
    roll.write(b"line 009 " * 10)                                       # over the limit: rotated again
    roll.close()
    assert {stat.S_IMODE(p.stat().st_mode) for p in path.parent.iterdir()} == {0o600}   # its archives too
    assert sorted(p.name for p in path.parent.iterdir()) == ["serve-1.log", "serve-1.log.1.gz", "serve-1.log.2.gz"]
    assert gzip.decompress((path.parent / "serve-1.log.1.gz").read_bytes()).startswith(b"line 008")
    assert gzip.decompress((path.parent / "serve-1.log.2.gz").read_bytes()).startswith(b"line 006")  # shifted up
    assert (path.parent / "serve-1.log.2.gz").stat().st_ino == first     # renamed, never copied


# ------------------------------------------------------------------ every request checked

@pytest.fixture
def client():
    from femkit.web.app import create_app
    app = create_app("the-token", Listen(port=8000), operations=registry.operations(), checkout=dirs.checkout())
    return app.test_client()


AUTH = {"Authorization": "Bearer the-token", "Host": "127.0.0.1:8000"}


JSON = {**AUTH, "Content-Type": "application/json"}


@pytest.mark.parametrize("method, path, headers, body, status, code, subject", [
    ("GET", "/api/operations", {"Host": "127.0.0.1:8000"}, None, 401, "token", "Authorization"),       # no token
    ("GET", "/api/operations", {**AUTH, "Authorization": "Bearer other"}, None, 401, "token", "Authorization"),
    ("GET", "/api/operations", {**AUTH, "Host": "localhost:8000"}, None, 403, "host", "Host"),  # not the printed host
    ("GET", "/api/operations", {**AUTH, "Host": "attacker.example:8000"}, None, 403, "host", "Host"),  # rebound name
    ("POST", "/api/config/path", AUTH, "{}", 415, "content-type", "Content-Type"),           # a write that is not JSON
    ("POST", "/api/config/path", {**JSON, "Origin": "null"}, "{}", 403, "origin", "Origin"),
    ("POST", "/api/config/path", {**JSON, "Origin": "http://attacker.example"}, "{}", 403, "origin", "Origin"),
    ("POST", "/api/config/path", JSON, "x" * (1024 * 1024 + 1), 413, "size", "/api/config/path"),
    ("POST", "/api/config/path", JSON, "[]", 400, "body", "/api/config/path"),                # not one object
    ("GET", "/no/such/route", AUTH, None, 404, "route", "/no/such/route"),
    ("GET", "/api/config/path", AUTH, None, 405, "method", "/api/config/path"),              # its route takes POST
    ("POST", "/api/config/set", JSON, "{}", 405, "method", "/api/config/set"),               # it changes: plan, apply
    ("GET", "/api/health?nonce=short", {"Host": "127.0.0.1:8000"}, None, 400, "nonce", "nonce"),
    ("GET", "/", {**AUTH, "Range": "bytes=999999999-"}, None, 416, "range", "/"),            # past the page's end
    ("POST", "/api/config/path", {**JSON, "Origin": "http://127.0.0.1:8000"}, "{}", 200, None, None),
], ids=["no-token", "other-token", "localhost", "rebound-name", "not-json", "origin-null", "other-origin",
        "too-large", "not-an-object", "no-route", "wrong-method", "run-a-change", "short-nonce", "past-the-end",
        "same-origin"])
def test_every_request_is_checked_before_any_handler_runs(client, method, path, headers, body, status, code, subject):
    """Fails if a request without this server's token, naming another host, writing without
    JSON, from another origin, or over the size limit reaches an operation, or a refusal at the
    door comes without its kind, its code and what it is about (web.md § 5)."""
    response = client.open(path, method=method, headers=headers, data=body)
    assert response.status_code == status
    assert response.headers["Content-Security-Policy"].startswith("default-src 'none'")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    if code is not None:
        kind = "Refused" if status in (401, 403) else "UsageError"
        answer = response.get_json()
        assert (answer["refused"], answer["code"], answer["subject"]) == (kind, code, subject), answer


def test_an_apply_without_its_request_is_refused_never_applied_as_the_default():
    """Fails if an apply whose body holds no request, or one that is not an object, is taken
    as an empty request — an operation whose fields all have defaults would then apply them,
    unasked (web.md § 1, § 5)."""
    from femkit.web.app import create_app
    op, _ = fake_operation(runs=1)
    client = create_app("t", Listen(port=8000), operations={**registry.operations(), op.name: op},
                        checkout=dirs.checkout()).test_client()
    headers = {"Authorization": "Bearer t", "Host": "127.0.0.1:8000", "Content-Type": "application/json"}
    digest = client.post("/api/demo/multi/plan", headers=headers, data="{}").get_json()["digest"]
    for body in ({"digest": digest}, {"request": [], "digest": digest}):
        answer = client.post("/api/demo/multi/apply", headers=headers, data=json.dumps(body))
        assert answer.status_code == 400, answer.get_data(as_text=True)
        assert (answer.get_json()["code"], answer.get_json()["subject"]) == ("body", "/api/demo/multi/apply")
    assert not operations_root("demo-0").exists()                       # nothing ran


def test_the_page_declaration_is_served_in_its_own_order(client):
    """Fails if `GET /api/page` serves the groups of operations, or a table of the declaration, in
    another order than the declaration lists them — the page would band the groups in an order of
    the serializer's, not the person's order of work (web.md § 8.1: "in the order the declaration
    lists them — the person's order of work")."""
    from femkit import page
    answer = client.get("/api/page", headers=AUTH)
    assert answer.status_code == 200
    declared = page.load(registry.offered(registry.operations(), "page"), dirs.definitions())
    assert list(json.loads(answer.get_data(as_text=True))["groups"]) == list(declared.groups)   # keys as written


def test_the_server_answers_with_its_declaration_the_digest_the_bundle_built_from_it_carries(client):
    """Fails if a server that serves the declaration and schemas a bundle was built from answers another
    digest than that bundle carries — the page would say the server is older than it, and draw nothing,
    with nothing changed — the web environment's own Python writing the page's schemas otherwise than
    the control environment's `schema docs` wrote them among the ways it could (web.md § 9.1: "the
    server answers its own with the declaration (`GET /api/page`); where the two differ, the page …
    says … that the server is older than the page"). The bundle's digest is read from the checkout's
    `frontend/src/generated/bundle.json`, which `web test` writes in the control environment's process
    before the tier, or finds current (web.md § 3), never computed here, in the web environment's
    Python: that is the risk this test guards. The server's answer stands in the page's `ETag`."""
    from femkit import reference
    answer = client.get("/api/page", headers=AUTH)
    carried = json.loads(reference.bundle_file().read_text(encoding="utf-8"))["digest"]
    assert answer.headers["ETag"] == f'"{carried}"'


@pytest.mark.parametrize("on_socket", [False, True], ids=["port", "socket"])
def test_a_page_newer_than_its_server_is_given_the_line_that_restarts_that_server(on_socket):
    """Fails if the line a page newer than its server shows, to copy, names another server than the
    one that served the page — a bare `serve restart` names the server on port 8000, so a person
    whose page came from another port or the socket would restart another server, or none (web.md
    § 9.1: "`serve restart` naming the server that served the page — its port, or its socket — so
    it never restarts another"). The line is read from the answer by the header the bundle names, as
    the page reads it, and typed through the command line, whose plan for the server it names — this
    one, stopped here — refuses about that server."""
    from click.testing import CliRunner
    from femkit.cli import build
    from femkit.web.app import create_app
    listen = Listen.unix() if on_socket else Listen(port=free_port())      # never the default port, 8000
    header = _bundle()["older"]["header"]
    answer = create_app("t", listen, operations=registry.operations(), checkout=dirs.checkout()).test_client().get(
        "/api/page", headers={"Authorization": "Bearer t", "Host": f"127.0.0.1:{listen.port or 8000}"})
    line = answer.headers.get(header)
    assert line, f"the server answers no line that restarts it in {header}"
    typed = CliRunner().invoke(build(), [*line.split()[1:], "--dry-run", "--json"])
    assert json.loads(typed.stdout)["subject"] == listen.name, typed.output


def test_apply_answers_with_the_run_address_first_and_refuses_a_stale_digest(client):
    """Fails if an apply does not tell the page its operation directory before the outcome,
    or applies a plan other than the one the person saw, or refuses that without offering the same
    request planned again (web.md § 1; api.md § 3, step 3: "refuses with `PlanStale`, offering the
    same request planned again")."""
    headers = {**AUTH, "Content-Type": "application/json"}
    request = {"key": "build.cuda_architectures", "value": ["80", "90"]}   # written in the test's own config
    plan = client.post("/api/config/set/plan", headers=headers, data=json.dumps(request)).get_json()
    stale = client.post("/api/config/set/apply", headers=headers,
                        data=json.dumps({"request": request, "digest": "0" * 64}))
    assert stale.status_code == 409 and (stale.get_json()["refused"], stale.get_json()["code"]) == ("PlanStale", "plan-differs")
    assert [(a["call"]["operation"], a["call"]["request"]) for a in stale.get_json()["next"]] == [("config.set", request)]
    lines = client.post("/api/config/set/apply", headers=headers,
                        data=json.dumps({"request": request, "digest": plan["digest"]})).get_data(as_text=True).splitlines()
    first, last = json.loads(lines[0]), json.loads(lines[-1])
    assert first["operation"].startswith("config/") and last["ok"] is True
    events = client.get(f"/api/events/{first['operation']}", headers=AUTH).get_data(as_text=True).splitlines()
    assert json.loads(events[-1])["ended"] is True


def test_the_event_stream_gives_the_logs_fold_each_time_it_changes_ending_with_the_run(client):
    """Fails if the events route streams the event log's records for the page to fold, not the fold
    itself — each line the log's state as the core folds it, its steps each with how it ended or
    running — so the page would keep a second reader of the log's record kinds (core.md § 6; web.md
    § 1)."""
    from femkit.core.eventlog import LogState
    headers = {**AUTH, "Content-Type": "application/json"}
    request = {"key": "build.cuda_architectures", "value": ["80", "90"]}
    plan = client.post("/api/config/set/plan", headers=headers, data=json.dumps(request)).get_json()
    first = json.loads(client.post("/api/config/set/apply", headers=headers, data=json.dumps(
        {"request": request, "digest": plan["digest"]})).get_data(as_text=True).splitlines()[0])
    lines = client.get(f"/api/events/{first['operation']}", headers=AUTH).get_data(as_text=True).splitlines()
    states = [LogState.model_validate_json(line) for line in lines if line.strip()]
    assert states[-1].ended and states[-1].outcome == "done"
    assert [s.outcome for s in states[-1].steps] == ["done"]


def test_the_operations_carry_their_group_their_command_and_their_values_to_fill(client):
    """Fails if `GET /api/operations` does not give each operation its group, its command's words and
    each request field as a value to fill built by the one builder — so the page would parse an
    operation's name, or build a fill of its own — or, for a field whose values are declared data,
    `project new`'s source, the names declared now, so the page could offer no template to start from
    (web.md § 1: "group and command words …, its `fills` (`Fill.of`, the one builder) … `choices`: for
    each request field whose values are declared data, the names declared now"; api.md §§ 4.1, 6)."""
    from femkit.core.view import Fill
    from femkit.definitions import catalogue
    answer = {op["name"]: op for op in client.get("/api/operations", headers=AUTH).get_json()}
    new, doctor = answer["project.new"], answer["doctor"]
    assert (new["group"], new["words"], doctor["group"], doctor["words"]) == ("project", ["project", "new"], "", ["doctor"])
    ops = registry.operations()
    assert new["fills"] == [Fill.of(ops["project.new"].request, n).model_dump(mode="json")
                            for n in ops["project.new"].request.model_fields]
    assert new["choices"] == {"source": list(catalogue.templates(ctx()))}
    assert answer["config.path"]["choices"] == {}


def test_a_reads_answer_carries_its_result_whole_its_report_and_findings_typed(client):
    """Fails if a read-only operation's answer drops a field of its result, or does not carry its report
    and its findings where the page reads them (web.md § 7.7; api.md § 2.3)."""
    headers = {**AUTH, "Content-Type": "application/json"}
    answer = client.post("/api/config/path", headers=headers, data="{}").get_json()
    result = registry.operations()["config.path"].result
    assert {"report", "issues"} <= set(answer["result"]) and set(result.model_fields) <= set(answer["result"])


def test_a_reads_answer_carries_a_tag_and_that_tag_sent_back_is_answered_unchanged_while_nothing_changed(client,
                                                                                                        laplace):
    """Fails if a read's answer carries no tag, or the server, sent the tag back with nothing changed,
    answers other than 304 with no body or opens a file to say so, or answers 304 after an edit or to a
    tag it does not hold (web.md § 1)."""
    tag = _grammar()["tag"]           # its headers, and the status that says it stands, as the page reads them
    listed = {o["name"]: o for o in client.get("/api/operations", headers=AUTH).get_json()}
    route, body = listed["project.graph"]["routes"]["run"], json.dumps({"project": "laplace_square"})

    def read(sent: str | None = None):
        return client.post(route, headers={**JSON, **({tag["check"]: sent} if sent else {})}, data=body)

    kit.past_a_tick()                 # the project, written past its tick: the check may stand
    first = read()
    held = first.headers.get(tag["answer"])
    with kit.reads() as seen:
        again = read(held)
    kit.rewrite(laplace / "mesh" / "uniform.toml", "# growth = 0.5", "growth = 0.5")
    edited = read(held)
    unknown = read('W/"' + "0" * 64 + '"')
    assert (first.status_code, again.status_code, again.get_data(), seen.opened, seen.listed, edited.status_code,
            edited.headers.get(tag["answer"]) not in (None, held), unknown.status_code) == \
        (200, tag["unchanged"], b"", [], [], 200, True, 200)


def test_a_check_of_a_read_resting_on_a_process_the_server_started_does_not_stand_once_it_ended(client, laplace,
                                                                                                this_machine):
    """Fails if, a job going by a process the server started, the tag of a read resting on that process,
    sent back once the process was killed outright, is answered unchanged — ended and not yet reaped, its
    file under `/proc` keeps its time and size — or, sent back while it runs, is not (api.md § 2.4: "the
    server reaps each process it started once it ends, before every check")."""
    tag = _grammar()["tag"]
    outcome = apply("study.prep", project="laplace_square", study="potential_distribution", engine="elmer")
    job = next(Path(j.job) for j in outcome.jobs if Path(j.job).name == "geometry")
    child = start_detached([sys.executable, "-c", "import time; time.sleep(600)"])
    try:
        kit.job_going(job, process=child.pid)
        listed = {o["name"]: o for o in client.get("/api/operations", headers=AUTH).get_json()}
        route, body = listed["job.status"]["routes"]["run"], json.dumps({"dir": str(job)})

        def read(sent: str | None = None):
            return client.post(route, headers={**JSON, **({tag["check"]: sent} if sent else {})}, data=body)

        kit.past_a_tick()             # what prep and the start record wrote, past its tick
        held = read().headers.get(tag["answer"])
        running = read(held).status_code
        os.kill(child.pid, signal.SIGKILL)
        assert wait_until(lambda: identify(child.pid) is None)    # ended, and not reaped: a zombie
        ended = read(held).status_code
    finally:
        if identify(child.pid) is not None:
            os.kill(child.pid, signal.SIGKILL)
    assert (running, ended) == (tag["unchanged"], 200)


# ------------------------------------------------------------------ stopping and streams

def test_stop_is_prompt_with_an_event_stream_open(server):
    """Fails if an open event stream holds up `stop`: the child ends its streams, and the
    supervisor kills a child that has not gone within its grace (web.md § 4)."""
    import http.client
    address = OperationAddress.at("demo", clock.now())
    EventLog.of(address.folder()).append("operation-start", process=identify(os.getpid()).as_json())  # running: this test
    token = protocol.token_file(str(server)).read_text().strip()
    conn = http.client.HTTPConnection("127.0.0.1", server, timeout=30)
    conn.request("GET", f"/api/events/{address}", headers={"Authorization": f"Bearer {token}"})
    response = conn.getresponse()
    assert json.loads(response.readline())["started"] is True
    began = time.monotonic()
    assert apply("serve.stop", port=server).ok()
    assert time.monotonic() - began < GRACE + 3
    conn.close()


def test_a_child_that_does_not_end_is_killed_after_the_grace(server):
    """Fails if a child that ignores its SIGTERM (hung, or stopped) holds up `stop`: the
    supervisor sends SIGKILL after its grace (web.md § 4)."""
    p = protocol.read_pidfile(protocol.pidfile(str(server)))
    os.kill(p.child.pid, signal.SIGSTOP)  # it cannot act on SIGTERM
    began = time.monotonic()
    assert apply("serve.stop", port=server).ok()
    assert not p.child.alive() and time.monotonic() - began < GRACE + 3


class _NoInputs(Model):
    """A test operation's request with no inputs: declared once, so every toy verb that uses
    it is the same declaration (a verb's name has one request, api.md § 2.2)."""


class _Done(Outcome):
    """A test operation's outcome: every result builds its report (api.md § 2.3)."""

    @property
    def report(self) -> view.Report:
        return view.Report(blocks=[view.Text(text=f"{self.status}")])


class _BrokenRequest(Model):
    """A request that fails in reading, with an error femkit did not expect."""

    @model_validator(mode="before")
    @classmethod
    def _broken(cls, data):
        raise RuntimeError("a defect in reading the request")


def fake_operation(runs: int, step_log: bool = False):
    """A changing operation that runs ``runs`` times, as an install over several environments
    does; with ``step_log``, its step reports a log to the apply's own observer and waits."""
    import threading as _t
    from femkit.core.operations import Operation, Plan, Step, run_steps
    release = _t.Event()

    class Impl:
        def plan(self, req, ctx):
            return Plan(operation="demo.multi", request={}, steps=(Step(id="work", describe="work"),))

        def apply(self, plan, ctx, observer):
            for i in range(runs):
                def do(step, where):
                    if step_log:
                        log = where / "work.log"
                        log.write_text("first line\nsecond line\n")
                        observer.step_log(log)
                        release.wait(20)
                    return "done", None
                run_steps(plan.model_copy(update={"subjects": (f"demo-{i}",)}), ctx, observer, do)
            return _Done(plan=plan, status="done")

    return Operation(Verb("demo.multi", _NoInputs, on_machine=False, effect="changes", manual=None), _Done,
                     "a test operation", Impl()), release


def test_each_runs_start_line_carries_the_steps_it_runs_by_its_own_ids_under_their_headings():
    """Fails if an apply over several subjects does not give a start line for each run, in turn, at
    its own subject's address, and end — an install of several environments would hang holding its
    locks — or a run's start line does not carry the steps that run runs as its own plan states them
    — by the IDs its event log names, which differ from the whole plan's where an operation runs each
    subject apart, as `env install` does — each with the heading it stands under, so the page's
    progress could say neither what a step does nor whose it is (web.md § 1: "An operation over
    several subjects runs once per subject"; "the steps that run runs, as its own plan states them, by
    the IDs its event log names, each with the heading it stands under"; api.md § 3)."""
    from femkit.core.eventlog import fold
    from femkit.core.operations import Operation, Plan, Step, run_steps
    from femkit.web.app import create_app
    subjects = ("one", "two")

    class Impl:
        def plan(self, req, ctx):
            return Plan(operation="demo.headed", request={}, steps=tuple(
                Step(id=f"{s}/{i}", describe=f"do {i}", under=f"{s}: make it") for s in subjects for i in "ab"))

        def apply(self, plan, ctx, observer):   # each subject's steps as their own run, by their own IDs
            for s in subjects:
                mine = tuple(x.model_copy(update={"id": x.id.split("/", 1)[1]}) for x in plan.steps
                             if x.id.startswith(f"{s}/"))
                run_steps(plan.model_copy(update={"subjects": (f"demo-{s}",), "steps": mine}), ctx, observer,
                          lambda step, where: ("done", None))
            return _Done(plan=plan, status="done")

    op = Operation(Verb("demo.headed", _NoInputs, on_machine=False, effect="changes", manual=None), _Done,
                   "a test operation", Impl())
    client = create_app("t", Listen(port=8000), operations={**registry.operations(), op.name: op},
                        checkout=dirs.checkout()).test_client()
    headers = {"Authorization": "Bearer t", "Host": "127.0.0.1:8000", "Content-Type": "application/json"}
    digest = client.post("/api/demo/headed/plan", headers=headers, data="{}").get_json()["digest"]
    *started, ended = [json.loads(l) for l in client.post("/api/demo/headed/apply", headers=headers,
                       data=json.dumps({"request": {}, "digest": digest})).get_data(as_text=True).splitlines()]
    assert ended["ok"] is True
    assert [line["operation"].split("/")[0] for line in started] == [f"demo-{s}" for s in subjects]
    for subject, line in zip(subjects, started):
        events = fold(EventLog.of(OperationAddress.parse(*line["operation"].split("/")).folder()).events())
        assert [s["id"] for s in line["steps"]] == [s.id for s in events.steps] == ["a", "b"]
        assert [(s["describe"], s["under"]) for s in line["steps"]] == [(f"do {i}", f"{subject}: make it") for i in "ab"]


@pytest.mark.parametrize("route", ["/api/demo/broken", "/api/demo/broken/plan"], ids=["a run", "a plan"])
def test_a_defect_anywhere_in_a_route_is_answered_in_json_with_no_trace(route):
    """Fails if an error femkit did not expect — here met reading the request, before the
    operation runs — is answered as an HTML page or shows its stack trace, instead of the
    defect answer (web.md § 5)."""
    from femkit.core.operations import Operation, Plan, Result
    from femkit.web.app import create_app

    class Impl:
        def plan(self, req, ctx): return Plan()
        def run(self, req, ctx): return Result()

    changes = route.endswith("/plan")
    op = Operation(Verb("demo.broken", _BrokenRequest, on_machine=False, effect="changes" if changes else "reads",
                        manual=None),
                   Result, "a test operation", Impl())
    client = create_app("t", Listen(port=8000), operations={**registry.operations(), op.name: op},
                        checkout=dirs.checkout()).test_client()
    answer = client.post(route, headers={"Authorization": "Bearer t", "Host": "127.0.0.1:8000",
                                         "Content-Type": "application/json"}, data="{}")
    assert answer.status_code == 500 and answer.is_json and answer.get_json()["defect"] == "RuntimeError"
    assert "Traceback" not in answer.get_data(as_text=True)


def test_a_running_steps_log_is_found_while_it_runs():
    """Fails if a step that reports its log to the apply's observer leaves no `step-log` record,
    so the page's live line has nothing to show (web.md § 1, core.md § 6)."""
    import threading as _t
    from femkit.core.operations import Context as Ctx
    from femkit.web.app import create_app
    op, release = fake_operation(runs=1, step_log=True)
    client = create_app("t", Listen(port=8000), operations={**registry.operations(), op.name: op},
                        checkout=dirs.checkout()).test_client()
    auth = {"Authorization": "Bearer t", "Host": "127.0.0.1:8000"}
    c = Ctx.from_process()
    plan = op.plan(op.request_from({}, c), c)
    worker = _t.Thread(target=op.apply, args=(plan, Ctx.from_process()))
    worker.start()
    try:
        assert wait_until(lambda: any(operations_root("demo-0").glob("*/work.log")))
        at = next(operations_root("demo-0").iterdir()).name
        assert wait_until(lambda: client.get(f"/api/tail/demo-0/{at}/work", headers=auth).get_json()["lines"]
                          == ["first line", "second line"])
    finally:
        release.set()
        worker.join()


def test_a_run_on_a_subject_named_with_capitals_can_be_followed(client):
    """Fails if the event routes turn away a subject a lock may have — a machine named `Sol` —
    so the page cannot follow its run (core.md § 5, web.md § 1)."""
    address = OperationAddress.at("machine-Sol", clock.now())
    log = EventLog.of(address.folder())
    log.append("operation-start", process=identify(os.getpid()).as_json())
    log.append("step-start", step="probe")
    log.append("operation-end", outcome="done")
    lines = client.get(f"/api/events/{address}", headers=AUTH).get_data(as_text=True).splitlines()
    assert json.loads(lines[-1])["ended"] is True
    assert client.get(f"/api/tail/{address}/probe", headers=AUTH).status_code == 200


def test_unread_event_streams_hold_no_slot(client):
    """Fails if a stream answered but never read (HEAD) keeps one of the few stream slots,
    until no page can follow an operation (web.md § 5)."""
    from femkit.web.app import STREAMS
    address = OperationAddress.at("demo", clock.now())
    log = EventLog.of(address.folder())
    log.append("operation-start", process=identify(os.getpid()).as_json())
    log.append("operation-end", outcome="done")
    for _ in range(STREAMS + 2):
        client.head(f"/api/events/{address}", headers=AUTH)
    lines = client.get(f"/api/events/{address}", headers=AUTH).get_data(as_text=True).splitlines()
    assert json.loads(lines[-1])["ended"] is True


def test_an_event_stream_past_the_cap_is_refused_busy_naming_its_route(client):
    """Fails if more event streams than the cap are served at once — each holds one of the
    bounded threads — or the one refused is not `Busy`, code `streams`, about its route
    (web.md § 5)."""
    from femkit.web.app import STREAMS
    address = OperationAddress.at("demo", clock.now())
    EventLog.of(address.folder()).append("operation-start", process=identify(os.getpid()).as_json())  # running: this test
    opened = [client.get(f"/api/events/{address}", headers=AUTH, buffered=False) for _ in range(STREAMS + 1)]
    try:
        first = [json.loads(next(iter(r.response))) for r in opened]  # read: each takes its slot
        assert [line.get("started") for line in first[:STREAMS]] == [True] * STREAMS
        assert (first[-1]["refused"], first[-1]["code"], first[-1]["subject"]) == ("Busy", "streams",
                                                                                 f"/api/events/{address}")
    finally:
        for r in opened:
            r.close()


def in_process_server(timeout: float):
    """A BoundedServer on a free port in this process, configured with a short read limit."""
    import threading as _t
    from femkit.web import serving
    from femkit.web.app import create_app
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(8)
    port = listener.getsockname()[1]
    server = serving.BoundedServer(Listen(port=port), create_app("t", Listen(port=port), operations=registry.operations(),
                                                                 checkout=dirs.checkout()),
                                   listener.fileno(), threads=serving.THREADS, read_timeout=timeout)
    _t.Thread(target=server.serve_forever, daemon=True).start()
    return server, port


def test_a_request_is_read_in_bounded_time_and_a_malformed_one_answered():
    """Fails if a client sending its headers a byte at a time holds a thread past the read
    limit, if a malformed request gets no answer, or a response names the server's versions
    (web.md § 4, § 5)."""
    server, port = in_process_server(timeout=1.0)
    try:
        with socket.create_connection(("127.0.0.1", port)) as slow:
            began = time.monotonic()
            closed = False
            for ch in b"GET /api/health?nonce=0123456789 HTTP/1.1\r\nHost: 127.0.0.1\r\n":
                try:
                    slow.sendall(bytes([ch]))
                    time.sleep(0.1)
                    if slow.recv(1, socket.MSG_DONTWAIT | socket.MSG_PEEK) == b"":
                        closed = True
                        break
                except BlockingIOError:
                    continue
                except OSError:
                    closed = True
                    break
            assert closed and time.monotonic() - began < 4
        with socket.create_connection(("127.0.0.1", port)) as bad:
            bad.sendall(b"GET /x HTTP/1.1 junk\r\n\r\n")
            answer = bad.recv(4096)  # an unknown HTTP version is answered without a status line, as 0.9
            assert b"Error code: 400" in answer and b"Werkzeug" not in answer
        with socket.create_connection(("127.0.0.1", port)) as good:
            good.sendall(f"GET /api/health?nonce=0123456789 HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\n\r\n".encode())
            head = good.recv(4096).decode()
            assert "Server: femkit\r\n" in head and "Werkzeug" not in head and "Python" not in head
    finally:
        server.shutdown()
        server.close()


def test_a_runtime_folder_others_could_replace_is_refused(tmp_path):
    """Fails if a private folder is accepted below a folder anyone may write: another account
    could swap in its own and receive the token (web.md § 4, core.md § 4)."""
    from femkit.core.errors import UsageError
    from femkit.core.persist import private_dir
    open_folder = tmp_path / "open"
    open_folder.mkdir()
    open_folder.chmod(0o777)
    with refused(UsageError, "not-private", str(open_folder / "run")):
        private_dir(open_folder / "run")
    assert stat.S_IMODE(private_dir(tmp_path / "closed" / "run").stat().st_mode) == 0o700


def test_a_socket_path_too_long_is_refused_offering_femkits_home_at_a_shorter_path(tmp_path, monkeypatch):
    """Fails if `serve start` on a socket whose path, under femkit's home, is longer than a Unix
    socket's takes it — binding it would fail, or cut it — or offers anything but the step that
    shortens it: femkit's home at a shorter path, every folder deriving from it (web.md § 4)."""
    monkeypatch.setenv("FEMKIT_HOME", str(tmp_path / ("a-long-folder-name-" * 6)))
    activation_stated()                                       # in that home, as in the test's own
    with refused(UsageError, "socket-path-too-long", str(protocol.socket_path())) as caught:
        planned("serve.start", socket=True)
    (step,) = caught.value.next
    assert step.command == "export FEMKIT_HOME=PATH" and step.fills


def test_a_socket_file_left_by_an_ended_server_is_cleared_and_a_live_one_refused(short_home):
    """Fails if a socket file no server answers on blocks every later `start`, or one another
    program answers on is taken over (web.md § 4)."""
    path = protocol.socket_path()
    path.parent.mkdir(parents=True, mode=0o700)                # the runtime folder a server before made
    with socket.socket(socket.AF_UNIX) as left:
        left.bind(str(path))                                     # closed: the file stays, nothing answers
    started = apply("serve.start", socket=True)
    assert started.ok(), started.text()
    assert apply("serve.stop", socket=True).ok()
    path.unlink(missing_ok=True)
    with socket.socket(socket.AF_UNIX) as live:
        live.bind(str(path))
        live.listen(1)
        with refused(Refused, "address-held", str(path)):
            apply("serve.start", socket=True)
    assert not protocol.pidfile(protocol.SOCKET_NAME).exists()


def test_a_stop_naming_no_server_stops_the_one_a_start_naming_none_made_here(short_home):
    """Fails if, on a cluster's login node, which these tests stand on, a bare `serve stop` looks for
    a server on port 8000 while the bare `serve start` before it listens on the Unix socket — the
    manual's own pair of lines — so the server runs on (web.md § 4)."""
    started = apply("serve.start")
    assert started.ok(), started.text()
    assert protocol.pidfile(protocol.SOCKET_NAME).exists()
    assert apply("serve.stop").ok()
    assert not protocol.pidfile(protocol.SOCKET_NAME).exists()


def test_start_on_a_socket_offers_its_forwarding_line_as_an_action(short_home):
    """Fails if `serve start` on a Unix socket gives the line to run on the person's own machine — the
    forwarding line, which stops where the local port is taken rather than hand the token on — as a
    text of its own rather than as an action of its report's next steps, or gives another line: an
    action is how every surface shows a command to run (web.md § 5: "For a socket, `start` prints the
    forwarding line to run on the person's own machine"; § 7.2: "Every next step is an `Action`")."""
    from femkit.server.operations import forwarding
    started = apply("serve.start", socket=True)
    assert started.ok(), started.text()
    offered = [a for b in started.report.blocks if isinstance(b, view.Next) for a in b.actions]
    assert offered == [view.shell(forwarding(Listen.unix()))]


#: The web environment's `python` as the server's child: it says whether the descriptor after `--fd`
#: is a socket it holds, and every variable it began with, then exits.
SAYS = """#!/bin/bash
for word in "$@"; do
  [ "$last" != --fd ] || {{ [ -S "/proc/$$/fd/$word" ] && held=socket || held=none; }}
  last=$word
done
echo "$held" > {held}
env > {seen}
exit 3
"""


def test_the_servers_child_enters_the_web_environment_by_the_activation_holding_its_socket_and_nothing_else(
        web_environment, short_home, tmp_path, monkeypatch):
    """Fails if the web server's child, femkit's own program on the web environment's Python, does
    not enter that environment by this machine's activation — the variable the manager's activation
    sets naming its prefix — and keep, through the shell that entered it, the listening socket its
    supervisor handed it and the checkout as its import path, so `femkit.web` imports after the
    `exec`; or if it, or its supervisor, starts with anything of the shell femkit was typed in but what
    the clean start passes: injected libraries, another active environment and its folder on `PATH`,
    an outside compiler (envs.md §§ 5, 5.5; web.md § 4)."""
    from femkit.definitions import catalogue
    from femkit.envs.manager import resolve
    seen, held = tmp_path / "child.env", tmp_path / "child.fd"
    python = web_environment.prefix / "bin" / "python"
    python.unlink()                                         # the tier's own Python, linked: the child stands there
    python.write_text(SAYS.format(held=held, seen=seen))   # the child: says what it got
    python.chmod(0o755)
    active, path = resolve(ctx()).kind.activate.active, catalogue.process(ctx()).path
    kit.polluted(monkeypatch)
    outcome = apply("serve.start")                          # on the socket: the home is short enough for it
    assert outcome.status == "failed" and wait_until(seen.exists), outcome   # the child ran, never answered
    env = dict(line.split("=", 1) for line in seen.read_text().splitlines() if "=" in line)
    assert kit.kept(env) and not kit.leaked(env), kit.leaked(env)
    assert env.get(active) == str(web_environment.prefix) and env["PATH"].endswith(f":{path}"), \
        (env.get(active), env["PATH"])
    assert env["PYTHONPATH"] == str(dirs.checkout()) and held.read_text().strip() == "socket"


# ------------------------------------------------------------------ an upload in, a file out (web.md §§ 1, 5)

def _a_project(tmp_path) -> None:
    """A project `first` under a projects root of the test's own, and uploads up to 1 MB taken."""
    from tests import kit
    kit.set_root(tmp_path / "projects")
    apply("config.set", key="web.upload_max_mb", value=["1"])
    apply("project.new", name="first", source="laplace_square")


def test_an_uploads_apply_takes_the_file_as_its_body_its_request_and_digest_in_the_query(client, tmp_path):
    """Fails if an upload's apply does not take the file itself, streamed as its body under its own
    type, its request and digest in the query, and write it into the folder its plan names; or takes
    a body larger than `web.upload_max_mb`, which is refused 413 before any handler (web.md § 1:
    "for an operation whose request declares an `upload`, the apply's body is the file itself";
    § 5: "uploads at their own limit")."""
    from urllib.parse import urlencode
    _a_project(tmp_path)
    data = b"my notes\n"
    request = {"project": "first", "folder": "custom",
               "file": {"name": "notes.txt", "size": len(data), "sha256": persist_digest(data)}}
    plan = client.post("/api/project/upload/plan", headers=JSON, data=json.dumps(request)).get_json()
    assert "digest" in plan, plan
    query = urlencode({"request": json.dumps(request), "digest": plan["digest"]})
    answer = client.post(f"/api/project/upload/apply?{query}", headers={**AUTH, "Content-Type": "text/plain"},
                         data=data)
    lines = [json.loads(line) for line in answer.get_data(as_text=True).splitlines()]
    assert answer.status_code == 200 and lines[0]["operation"].startswith("project-first/") and lines[-1]["ok"], lines
    assert (tmp_path / "projects" / "first" / "custom" / "notes.txt").read_bytes() == data
    big = client.post(f"/api/project/upload/apply?{query}", headers={**AUTH, "Content-Type": "text/plain"},
                      data=b"x" * (1024 * 1024 + 1))   # past 1 MB, the unit table's MiB
    assert big.status_code == 413 and big.get_json()["code"] == "size"


def test_a_file_outcome_is_downloaded_once_through_its_one_time_address(client, tmp_path):
    """Fails if an apply whose outcome is a file does not carry a one-time download address, the
    address does not stream the zip, made as it is read, with its exact length without the session's
    token, writes it into femkit's home, or answers a second time (web.md § 1: `GET
    /api/download/<one-time token>`)."""
    import io
    import zipfile
    _a_project(tmp_path)
    request = {"project": "first"}
    plan = client.post("/api/project/archive/plan", headers=JSON, data=json.dumps(request)).get_json()
    lines = client.post("/api/project/archive/apply", headers=JSON,
                        data=json.dumps({"request": request, "digest": plan["digest"]})).get_data(as_text=True)
    outcome = json.loads(lines.splitlines()[-1])["outcome"]
    assert outcome["address"].startswith("/api/download/")
    got = client.get(outcome["address"], headers={"Host": AUTH["Host"]})
    assert got.status_code == 200 and int(got.headers["Content-Length"]) == outcome["size"] == len(got.data)
    assert zipfile.ZipFile(io.BytesIO(got.data)).read("first/project.toml") == \
        (tmp_path / "projects" / "first" / "project.toml").read_bytes()
    assert not [p for p in dirs.home().rglob("*") if p.suffix == ".zip"]       # written nowhere on the server
    assert client.get(outcome["address"], headers={"Host": AUTH["Host"]}).status_code == 404


def persist_digest(data: bytes) -> str:
    from femkit.core import persist
    return persist.digest(data)


# ------------------------------------------------------------------ the server's grammar, as data (plan § 4, R2)

def _bundle() -> dict:
    """What the bundle carries before any token (web.md § 8.1), as `schema docs` gives it now: git
    keeps no copy of it (web.md § 3)."""
    from femkit import page, reference
    from tests.kit import ctx
    return page.bundle(page.load(registry.offered(registry.operations(), "page"), ctx().definitions),
                       reference.page_schemas())


def _grammar() -> dict:
    """The grammar the bundle carries for the page (web.md § 8.1), as `schema docs` gives it now."""
    return _bundle()["grammar"]


def test_each_operation_is_reached_at_the_routes_its_listing_gives_and_an_apply_streams_as_the_bundle_says():
    """Fails if `GET /api/operations` does not give each operation the routes it is served at — its run
    for a read, its plan and its apply for a change — so the page would form them from its name; if one
    of those routes does not reach it; or if an apply's answer does not stream under the media type, with
    its lines told apart by the keys, and its body read by the field names, the bundle gives the page
    (web.md § 1: "It gives each operation's name, its routes …"; § 8.1)."""
    from femkit.web.app import create_app
    op, _ = fake_operation(runs=1)
    client = create_app("t", Listen(port=8000), operations={**registry.operations(), op.name: op},
                        checkout=dirs.checkout()).test_client()
    said = _grammar()
    token = {said["header"]: f"{said['scheme']} t", "Host": "127.0.0.1:8000"}
    headers = {**token, "Content-Type": "application/json"}
    listed = {o["name"]: o for o in client.get("/api/operations", headers=token).get_json()}
    for name, o in listed.items():
        assert set(o["routes"]) == ({"run"} if o["effect"] == "reads" else {"plan", "apply"}), name
    assert client.post(listed["config.path"]["routes"]["run"], headers=headers, data="{}").status_code == 200
    routes = listed[op.name]["routes"]
    digest = client.post(routes["plan"], headers=headers, data="{}").get_json()["digest"]
    answer = client.post(routes["apply"], headers=headers,
                         data=json.dumps({said["apply"]["request"]: {}, said["apply"]["digest"]: digest}))
    assert answer.mimetype == said["stream"]
    first, *_, last = [json.loads(line) for line in answer.get_data(as_text=True).splitlines()]
    assert said["lines"]["started"] in first and "ok" in last
