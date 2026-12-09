"""The web server (web.md § 4): it runs on the `web` environment, refuses before anything starts
what its child could not load, and says where a server it cannot reach runs."""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

import pytest

from tests.kit import apply, ctx, planned, refused, rewrite, run
from femkit import registry
from femkit.core.errors import Refused
from femkit.core import dirs
from femkit.core.process import identify
from femkit.core.schema import DefinitionError
from femkit.server import state as server_state
from femkit.server.protocol import Listen, Pidfile


@pytest.mark.parametrize("verb", ["serve.start", "serve.foreground"])
def test_the_server_is_refused_while_the_web_environment_is_not_ready(verb):
    """Fails if `start` or `foreground` plans a server while the environment its child runs on
    is not installed, instead of refusing with the install that makes it ready (web.md § 4: "refuse
    while that environment's state does not allow its use, with that state's own next steps")."""
    op = registry.operations()[verb]
    with refused(Refused, "not-allowed", "web") as caught:
        c = ctx()
        op.plan(op.request_from({}, c), c)
    assert any(n.call and n.call.request == {"names": ["web"]} for n in caught.value.next)


def free_port() -> int:
    """A loopback port no program listens on now: a plan's own, never the person's 8000."""
    import socket
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.mark.parametrize("verb", ["serve.start", "serve.foreground"])
def test_the_server_is_refused_while_the_activation_is_unset(verb):
    """Fails if `start` or `foreground` plans a server while `activation.preamble` or
    `activation.command` is unset — its child could not enter the web environment — instead of the
    refusal every step needing a setting gives, offering `config init`, which asks for them (web.md
    § 4; config.md § 3.2)."""
    from tests import kit
    from femkit.core.errors import Unstated
    kit.installed("web", outcomes=[])                                   # ready: it declares no check
    with refused(Unstated, "setting-unset", "activation.preamble") as caught:
        planned(verb, tcp=True, port=free_port())
    assert [n.call.operation for n in caught.value.next] == ["config.init"]


def test_an_activation_the_managers_kind_has_no_form_of_is_refused_offering_its_forms():
    """Fails if `serve start` plans a server whose child would enter the web environment by an
    `activation.command` the named manager's kind has no form of, instead of refusing it as `env
    bootstrap` and `job prepare` do, offering each of the kind's forms as the `config set` that
    writes it (web.md § 4; envs.md § 3.8)."""
    from tests import kit
    from femkit.core.errors import UsageError
    from femkit.envs.manager import resolve
    kit.installed("web", outcomes=[])
    apply("config.init", no_preamble=True, command="spack env activate", cuda_architectures=["80"])
    with refused(UsageError, "activation-unusable", "activation.command") as caught:
        planned("serve.start", tcp=True, port=free_port())
    forms = list(resolve(ctx()).kind.activate.forms.values())
    assert [(n.call.operation, n.call.request) for n in caught.value.next] == \
        [("config.set", {"key": "activation.command", "value": [f]}) for f in forms]


def test_the_supervisor_loads_neither_pydantic_nor_any_domain():
    """Fails if the server's supervisor — its real entry point — imports pydantic, flask, the web
    package or another domain: a change that breaks those would break the supervisor too, and the
    server would not say why it stopped (web.md § 4)."""
    import subprocess
    import sys
    ran = subprocess.run([sys.executable, "-X", "importtime", "-m", "femkit.server.supervisor", "--help"],
                         capture_output=True, text=True, timeout=60)
    assert ran.returncode == 0, ran.stderr
    loaded = {line.rsplit("|", 1)[-1].strip() for line in ran.stderr.splitlines() if line.startswith("import time:")}
    outside = sorted(m for m in loaded if m.split(".")[0] in ("pydantic", "pydantic_core", "flask")
                     or m.startswith(("femkit.web", "femkit.envs", "femkit.jobs", "femkit.config", "femkit.definitions")))
    assert loaded and not outside, outside


A_SHADOW = "raise SystemExit('the person\\'s own package was imported in femkit\\'s place')\n"


def test_femkits_own_program_imports_femkit_whatever_python_path_the_person_set(tmp_path):
    """Fails if femkit's own program — the server's supervisor, its child, a check program — started
    the one way femkit starts them, takes a module from the person's own `PYTHONPATH` in place of
    femkit's; the `femkit` command exports no path, so nothing else keeps it out (envs.md § 5.5:
    "the clean start with the checkout alone as its `PYTHONPATH`"). The same start with the
    person's environment as it is shows the shadow would be taken."""
    import subprocess
    import sys
    from femkit.core import dirs
    shadow = tmp_path / "persons" / "femkit"
    shadow.mkdir(parents=True)
    (shadow / "__init__.py").write_text(A_SHADOW)
    persons = {**os.environ, "PYTHONPATH": str(shadow.parent)}
    argv = dirs.femkit_argv(sys.executable, "femkit.server.supervisor", "--help")
    taken = subprocess.run(argv, env=persons, cwd=tmp_path, capture_output=True, text=True, timeout=60)
    assert taken.returncode != 0 and "in femkit's place" in taken.stderr
    ran = subprocess.run(argv, env=dirs.femkit_env(persons), cwd=tmp_path, capture_output=True, text=True,
                         timeout=60)
    assert ran.returncode == 0, ran.stderr


def test_the_supervisor_its_child_and_a_prefixs_check_programs_start_as_femkits_own_programs(manager):
    """Fails if the server's supervisor, its child or a check program inside a prefix is started
    otherwise than as femkit's own program — a second form beside `femkit_argv` and `femkit_env`
    (envs.md § 5.5; conventions.md § 2: one way)."""
    from femkit.core import dirs
    from femkit.envs import start
    from femkit.envs.inside import Inside
    from femkit.envs.manager import resolve
    from femkit.server import supervisor
    listen = Listen.from_json({"port": 8000})
    shown = supervisor.argv("/control/python", "/web/python", "femkit.web", "conda activate femkit-web", listen,
                            {"socket": 3, "lock": 4, "use": []}, "{}", 1, 1)
    assert shown[:4] == dirs.femkit_argv("/control/python", supervisor.MODULE)
    child = supervisor.child_argv("conda activate femkit-web", "/web/python", "femkit.web", listen, 3, 1)
    assert child[4:8] == dirs.femkit_argv("/web/python", "femkit.web")   # what the shell that entered `exec`s
    base = {"HOME": "/home/p", "PYTHONNOUSERSITE": "1"}
    assert supervisor.child_env(base) == dirs.femkit_env(base)
    inside = Inside("gmsh", "femkit-gmsh", None, resolve(ctx()))
    assert inside.variables(checkout=True) == dirs.femkit_env(start.clean(ctx()))


def test_a_project_layout_that_does_not_load_is_refused_before_the_server_starts(definitions):
    """Fails if `start` plans a server whose child could open no project, its layout not loading,
    instead of refusing at once, naming the layout and `schema check` — before it would ask for
    the environment the child runs on (web.md § 4: "it refuses before it detaches"; projects.md
    § 6)."""
    layout = definitions / "project" / "layout.toml"
    rewrite(layout, 'folder = "physics"', 'folder = "studies"')       # two kinds on one folder
    op = registry.operations()["serve.start"]
    with refused(Refused, "layout-does-not-load", str(layout)) as caught:
        c = ctx()
        op.plan(op.request_from({}, c), c)
    assert [a.call.operation for a in caught.value.next] == ["schema.check"]


def test_a_server_whose_pidfile_another_host_wrote_is_shown_with_that_host():
    """Fails if `status` shows a server another host started as if it listened here — its state
    read through the machine that observed it, never by its name's text (web.md § 4; core.md
    § 7)."""
    Pidfile(supervisor=identify(os.getpid()), child=None, host="other-host", listen=Listen(port=8000),
            foreground=False).write()
    row, = run("serve.status", port=8000).servers
    assert (row.state, row.listen) == ("elsewhere", f"{Listen(port=8000).describe()} on other-host")


def test_a_servers_pidfile_states_its_shape_and_one_stating_none_does_not_read():
    """Fails if the pidfile a server's supervisor writes does not state its shape, `schema`, or is read
    otherwise than by the one reader of a file femkit writes — one stating no shape, or another,
    read as if it were this one (core.md § 4: "Every file femkit writes states its shape (`schema`),
    and is read back by one reader")."""
    from femkit.core import persist
    from femkit.server import protocol
    written = Pidfile(supervisor=identify(os.getpid()), child=None, host="h", listen=Listen(port=8000),
                      foreground=False).write()
    held = persist.read_json(written)
    assert held["schema"] == 1 and protocol.read_pidfile(written).listen == Listen(port=8000)
    for shape in ({k: v for k, v in held.items() if k != "schema"}, {**held, "schema": 2}):
        persist.write_json(written, shape)
        assert protocol.read_pidfile(written) is None


def test_a_state_table_lacking_a_state_the_code_reads_is_refused_when_it_loads_and_by_schema_check(definitions):
    """Fails if a machine's table that loads by its own rules but lacks a state femkit's code reads
    by name — `m.states.elsewhere` — loads, so the code would first meet the lack while it runs, or
    `schema check` passes it (core.md § 7: "Closed and total, checked when the machine loads")."""
    table = definitions / "states" / "server.toml"
    for old in ('elsewhere = "', 'state = "elsewhere"', "elsewhere = []", "[actions.elsewhere]", "[refuses.elsewhere]"):
        rewrite(table, old, old.replace("elsewhere", "away"))
    with refused(DefinitionError, "definition-invalid", str(table)) as caught:
        server_state.machine(ctx())
    assert [where for where, _ in caught.value.problems] == ["states"]
    assert [(i.code, i.subject) for i in run("schema.check").issues] == [("definition-invalid", str(table))]


def test_what_stop_does_to_a_stale_server_is_the_tasks_the_table_gives_it(definitions):
    """Fails if what `serve stop` does in a state comes from femkit's code naming the state instead
    of the tasks the server's table gives it — a stale server's files removed, a child it left
    ended — so a table that gives the state another task changes nothing (core.md § 7: `[tasks]`,
    `[does]`; web.md § 4)."""
    Pidfile(identify(os.getpid()), None, dirs.host(), Listen(port=8000), False).write()   # no lock held: stale
    assert [s.id for s in planned("serve.stop", port=8000)[1].steps] == ["clean"]
    rewrite(definitions / "states" / "server.toml", 'stale = ["clean", "listen"', 'stale = ["listen"')
    assert [s.id for s in planned("serve.stop", port=8000)[1].steps] == []


def test_a_servers_plan_and_refusals_say_what_its_table_says(definitions):
    """Fails if a step of a server's plan, or a state's refusal, is said in words written in code
    rather than its table's — `[tasks]` and `[refuses]`, each placeholder the server's own value —
    so a table that says it otherwise changes nothing (core.md § 7; web.md § 4)."""
    table = definitions / "states" / "server.toml"
    rewrite(table, 'describe = "remove what an ended server left: its files, and its web process"',
            'describe = "clear what the server on {address} left"')
    rewrite(table, 'describe = "the server on {address} runs on {host}, not here: act on it there"',
            'describe = "{address} belongs to {host}"')
    written = Pidfile(identify(os.getpid()), None, dirs.host(), Listen(port=8000), False).write()  # no lock: stale
    (step,) = planned("serve.stop", port=8000)[1].steps
    assert (step.id, step.describe) == ("clean", f"clear what the server on {Listen(port=8000).describe()} left")
    Pidfile(identify(os.getpid()), None, "other-host", Listen(port=8000), False).write()
    with refused(Refused, "elsewhere", "8000") as caught:
        planned("serve.stop", port=8000)
    assert str(caught.value) == f"{Listen(port=8000).describe()} belongs to other-host" and written.exists()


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
        tmp_path, monkeypatch, tripwire_dir):
    """Fails if the web server's child, femkit's own program on the web environment's Python, does
    not enter that environment by this machine's activation — the variable the manager's activation
    sets naming its prefix — and keep, through the shell that entered it, the listening socket its
    supervisor handed it and the checkout as its import path, so `femkit.web` imports after the
    `exec`; or if it, or its supervisor, starts with anything of the shell femkit was typed in but what
    the clean start passes: injected libraries, another active environment and its folder on `PATH`,
    an outside compiler (envs.md §§ 5, 5.5; web.md § 4)."""
    from femkit.definitions import catalogue
    from femkit.envs.manager import resolve
    from tests import kit
    seen, held = tmp_path / "child.env", tmp_path / "child.fd"
    prefix = kit.installed("web", outcomes=[]).prefix                 # ready: it declares no check
    (prefix / "bin").mkdir(exist_ok=True)
    (prefix / "bin" / "python").write_text(SAYS.format(held=held, seen=seen))   # the child: says what it got
    (prefix / "bin" / "python").chmod(0o755)
    kit.stand_in_hook(tripwire_dir)
    short = Path(tempfile.mkdtemp(prefix="fk", dir="/tmp"))  # a socket's path has a length limit:
    monkeypatch.setenv("FEMKIT_HOME", str(short))             # a home at a shorter path (web.md § 4)
    try:
        kit.activation_stated()
        active, path = resolve(ctx()).kind.activate.active, catalogue.process(ctx()).path
        kit.polluted(monkeypatch)
        outcome = kit.apply("serve.start")
        assert outcome.status == "failed" and kit.wait_until(seen.exists), outcome   # the child ran, never answered
    finally:                                                  # its supervisor gone, its files with it
        kit.wait_until(lambda: not any(short.glob("run/*/serve-*.pid")))
        shutil.rmtree(short, ignore_errors=True)
    env = dict(line.split("=", 1) for line in seen.read_text().splitlines() if "=" in line)
    assert kit.kept(env) and not kit.leaked(env), kit.leaked(env)
    assert env.get(active) == str(prefix) and env["PATH"].endswith(f":{path}"), (env.get(active), env["PATH"])
    assert env["PYTHONPATH"] == str(dirs.checkout()) and held.read_text().strip() == "socket"
