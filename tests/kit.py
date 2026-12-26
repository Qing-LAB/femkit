"""What tests share, written once (testing.md § 3): a context for one command — the test's own definitions
in it, while it holds a copy — and the shipped definitions read where no test runs yet, an operation
called through the registry as a surface calls it, a changing one planned again later and a read one
run again later, a refusal told apart by its code, a sentence read by its values, the files this
process opens and the folders it lists counted, a lock held by another process, a process of the test's
own that sleeps until it is ended, an environment left as an install leaves it, a stand-in package
manager that records each call, a machine record, part schemas and checks of a test's own registered as
a package's are, a project opened as femkit's start leaves the door, a projects root stated, a copy of
a project template — the Laplace square and the layered capacitor as fixtures — every command of the
command line with its options, a contract or the plan cited as a text would cite it, a folder's files, a
file of a test's own changed, a case's lines as an engine's parser's fixture states them, matched
against an engine's map, an Elmer input read as its sections, a condition waited for, a tick of the
clock files are stamped by waited past, the tripwires the basic and web tiers stand behind, a web server
started on a free port and a headless browser's page, a web server a test started found by its own
process and stopped, and for the engine tier a program run inside an environment as a check runs there,
copied in as a run holds it, its reason read, a template's geometry built by its own script, a unit disk
built by a script of the test's own, and Gmsh's meshing and the mesh's check run on them. Each test file
takes these from here, never from another test file; a tier's conftest.py takes the tripwire fixtures it
applies."""

from __future__ import annotations

import dataclasses
import functools
import itertools
import os
import shlex
import socket
import stat
import subprocess
import sys
import time
import tomllib
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from pathlib import Path

import pytest
from pydantic import ConfigDict

from femkit import registry
from femkit.config.probe import GPU_QUERY, place
from femkit.core import clock, commandline, dirs, paths, reading
from femkit.core.errors import Refusal
from femkit.core.operations import Context
from femkit.core.persist import write_json, write_toml
from femkit.core.process import Identity, end, identify
from femkit.core.schema import Model
from femkit.definitions import catalogue
from femkit.envs import control, layout
from femkit.envs.records import CheckOutcome, ChecksRecord, Manifest
from femkit.envs.state import EnvFacts, facts, machine as environment_machine
from femkit.jobs.record import SCHEMA as RECORD_SCHEMA, MachineRecord
from femkit.projects import checking, door
from femkit.projects.project import Project


#: The name a test registers what it adds of its own under — part schemas, checks — beside
#: femkit's own modules' names (api.md § 6; testing.md § 2.1).
OWN = "tests"

#: The test's own copy of the definitions while it holds one (`own_definitions`, the `definitions`
#: fixture): the folder each context `ctx` makes reads; none, femkit's shipped folder (testing.md § 2.1).
_DEFINITIONS: list[Path] = []


@contextmanager
def own_definitions(folder: Path):
    """Every context the kit makes within the block built by the one function femkit's surfaces
    use, `Context.from_process`, with ``folder``, a copy of the definitions the test edits — the same
    code reading another folder (testing.md § 2.1; api.md § 2.4)."""
    _DEFINITIONS.append(folder)
    try:
        yield folder
    finally:
        _DEFINITIONS.remove(folder)


def ctx() -> Context:
    """One command's context, made as the command line makes it — with the test's own definitions
    while it holds a copy (`own_definitions`) — inside a test only, where the tier's isolation has
    given femkit a home of its own (testing.md § 2.1). Outside one, in a script of one's own, it
    would be the person's: the kit refuses before anything runs."""
    if "PYTEST_CURRENT_TEST" not in os.environ:
        raise RuntimeError("the test kit acts only inside a test: outside one, femkit's home is the "
                           "person's own configuration, records and logs (testing.md § 2.1)")
    return Context.from_process(_DEFINITIONS[-1] if _DEFINITIONS else None)


def shipped(kind: str):
    """One type of femkit's shipped definitions, by its name in the catalogue, as the two passes
    leave it (definitions.md § 2.2), read from the shipped folder itself, with no context and no
    home: for what is read where no test runs yet — a list a test is parametrized by, a constant
    of a test file — and for the tripwires every test stands behind (testing.md § 2.1)."""
    return catalogue.typed(paths.definitions(), kind)


def files():
    """The jobs catalogue of a folder's files, as one command reads it (jobs.md § 1.1)."""
    from femkit.jobs import layout
    return layout.read_once(ctx())


def folder_of(node) -> Path:
    """A stage node's stage folder, as the line that opens it enters it (`opens`, web.md § 7.6), split
    as the shell splits it: on this machine its full path; on another, its path from the project's
    folder, where that machine's line is typed. The flowchart holds the folder as that line alone
    (`jobs/flow.py`: "Its folder is no fact: the line that opens it is")."""
    return Path(shlex.split(node.opens.shell)[-1]).expanduser()


def role(one: str) -> str:
    """The path in femkit's zip of the program every run carries in the role ``one`` — the opener,
    the reader of "finished", the run of sets or the monitor: the entry of the table of programs stating it
    (workflow.md § 2.1; jobs.md § 1.1)."""
    from femkit.jobs import prepare
    return prepare.carried(ctx())[one]


def run(name: str, /, **request):
    """A read-only operation, its request given as JSON values, run as a surface runs it."""
    op = registry.operations()[name]
    c = ctx()
    return op.run(op.request_from(request, c), c)


def apply(name: str, /, **request):
    """A changing operation planned and applied in one context, as `--yes` applies it."""
    op = registry.operations()[name]
    c = ctx()
    return op.apply(op.plan(op.request_from(request, c), c), c)


def planned(name: str, /, **request):
    """A changing operation, its plan, and the one context the plan was made in — held, as the
    command line holds them while the person reads the plan; ``op.apply(plan, c)`` applies it."""
    op = registry.operations()[name]
    c = ctx()
    return op, op.plan(op.request_from(request, c), c), c


#: How much later `planned_later` plans again.
LATER = timedelta(hours=1)


def planned_later(name: str, /, **request):
    """A changing operation's plan made again later, nothing else changed: in a context made as
    `ctx` makes one, whose clock reads `LATER` on — the plan the page's apply makes again, which
    must be the plan made now (api.md § 3: "A plan holds nothing that differs between two plans of
    an unchanged world")."""
    op = registry.operations()[name]
    c = dataclasses.replace(ctx(), now=lambda: clock.now() + LATER)
    return op.plan(op.request_from(request, c), c)


def run_later(name: str, /, **request):
    """A read-only operation run again later, nothing written meanwhile: in a context made as `ctx`
    makes one, whose clock reads `LATER` on — what a full read answers while the page holds an answer
    an hour old, which must be the answer read now (api.md § 2.4: "an answer the page holds stays true
    until the run writes again"; jobs.md § 5.2, rule 6)."""
    op = registry.operations()[name]
    c = dataclasses.replace(ctx(), now=lambda: clock.now() + LATER)
    return op.run(op.request_from(request, c), c)


#: What this process reads while a test counts it (`reads`): Python's own audit events — `open`, each
#: file opened to read, and `os.scandir` and `os.listdir`, each folder listed, and the flags of an
#: `open` that writes, each named once, where femkit records what a read rests on by the same events
#: (`reading`; api.md § 2.4) — what the interpreter observes of each read, never a name of femkit's
#: replaced (testing.md § 2.1).
_COUNTING: list["Reads"] = []
_HOOKED: list[bool] = []
#: Each home this process watches (`writes_into`), with what it found this process doing there.
_WATCHING: list[tuple[tuple[str, ...], list[str]]] = []

#: The audit events by which a process changes a path, each with the positions of the paths it
#: changes among its arguments: `open` only where its flags write; a rename and a link at both ends.
CHANGES = {reading.OPENS: (0,), "os.mkdir": (0,), "os.rename": (0, 1), "os.remove": (0,), "os.rmdir": (0,),
           "os.symlink": (1,), "os.link": (1,), "os.truncate": (0,), "os.utime": (0,), "os.chmod": (0,),
           "os.chown": (0,), "os.mkfifo": (0,), "os.mknod": (0,)}
#: The audit events by which a process starts another, each with the position of the environment it
#: gives it among its arguments; none: this process's own.
STARTS = {"subprocess.Popen": 3, "os.posix_spawn": 2, "os.exec": 2, "os.spawn": 3, "os.system": None}


def _inside(path, home: str) -> bool:
    if not isinstance(path, (str, bytes, os.PathLike)):
        return False                                   # a descriptor: a file already open
    at = os.path.abspath(os.fsdecode(path))
    return at == home or at.startswith(home + os.sep)


def home_of(env) -> Path | None:
    """The home femkit takes in a process started with ``env`` (config.md § 2): `FEMKIT_HOME`, `~`
    its `HOME`; else its default under `HOME`; none where neither is there."""
    env = {os.fsdecode(k): os.fsdecode(v) for k, v in env.items()}
    rule = dirs.rule()
    named, folder = env.get(rule.variable, ""), env.get("HOME", "")
    if named:
        return Path(folder + named[1:] if named.startswith("~") else named)
    return Path(folder) / rule.default if folder else None


def _audited(event: str, args: tuple) -> None:
    if _COUNTING and args and isinstance(args[0], (str, bytes, os.PathLike)):
        if event == reading.OPENS and not (isinstance(args[2], int) and args[2] & reading.WRITES):
            _COUNTING[-1].opened.append(Path(os.path.abspath(os.fsdecode(args[0]))))
        elif event in reading.LISTINGS:
            _COUNTING[-1].listed.append(Path(os.path.abspath(os.fsdecode(args[0]))))
    if _WATCHING and (event in CHANGES or event in STARTS):
        try:
            _watched(event, args)
        except Exception as exc:          # never into the call it audits: said as what it found
            for _, found in _WATCHING:
                found.append(f"{event}: not read ({exc!r})")


def _watched(event: str, args: tuple) -> None:
    """What ``event`` does inside each home watched (`writes_into`), added to what that watch found."""
    if event in CHANGES:
        if event == reading.OPENS and not (isinstance(args[2], int) and args[2] & reading.WRITES):
            return                         # a reading
        for homes, found in _WATCHING:
            found += [f"{event} {os.fsdecode(args[i])}" for i in CHANGES[event]
                      if any(_inside(args[i], h) for h in homes)]
        return
    given = os.environ if STARTS[event] is None or args[STARTS[event]] is None else args[STARTS[event]]
    started = home_of(given)
    for homes, found in _WATCHING:
        if started is not None and any(_inside(started, h) for h in homes):
            found.append(f"{event} with femkit's home {started}: {args[0] if event == 'os.system' else args[1]}")


def _hooked() -> None:
    if not _HOOKED:                       # one hook for the process: an audit hook is never removed
        sys.addaudithook(_audited)
        _HOOKED.append(True)


@dataclass
class Reads:
    """What this process read within a block (`reads`), each in order: every file it opened to read,
    and every folder it listed, each by its full path."""

    opened: list[Path] = dataclasses.field(default_factory=list)
    listed: list[Path] = dataclasses.field(default_factory=list)


@contextmanager
def reads():
    """Every file this process opens to read within the block, and every folder it lists, in order,
    as the interpreter's audit events `open`, `os.scandir` and `os.listdir` report them: a reading
    counted from what is observed (testing.md § 2.1)."""
    _hooked()
    seen = Reads()
    _COUNTING.append(seen)
    try:
        yield seen
    finally:
        _COUNTING.remove(seen)


@contextmanager
def writes_into(home: Path):
    """What this process does inside ``home`` within the block, by the writer — this process, as
    the interpreter's audit events report it: each path it makes, writes, moves, removes or changes
    the times or mode of there, and each process it starts whose environment gives femkit a home
    there (`home_of`), what that process could write. What another process writes there is never
    seen: the home canary's measure (testing.md § 2.2)."""
    _hooked()
    found: list[str] = []
    watch = (tuple({os.path.abspath(home), os.path.realpath(home)}), found)   # as written, and through its links
    _WATCHING.append(watch)
    try:
        yield found
    finally:
        _WATCHING.remove(watch)


HOLDER = """
import sys
from femkit.core import actions, locks
with locks.subject_lock(sys.argv[1], shared=sys.argv[2] == "shared"):
    locks.adopt(locks.held_fd(sys.argv[1]), "a user of " + sys.argv[1],
                [actions.shell("end it").model_dump(mode="json")])
    print("held", flush=True)
    sys.stdin.read()
"""


@contextmanager
def refused(kind: type[Refusal], code: str, subject: str | None = None):
    """The block refused with ``kind`` and ``code`` — and, given one, about ``subject``: a refusal
    told apart by its code, never its wording (core.md § 9)."""
    with pytest.raises(kind) as caught:
        yield caught
    assert caught.value.code == code, (caught.value.code, str(caught.value))
    assert subject is None or caught.value.subject == subject, (caught.value.subject, str(caught.value))


def apart(sentence, *names: str) -> list[str]:
    """Each value ``sentence`` sets apart, by its text, in its order — of the values ``names`` names,
    or of every one: a sentence read by its values, never by its wording (core.md § 12)."""
    return [p.text for name, pieces in sentence.values.items() if not names or name in names for p in pieces if p.apart]


def number_read(text: str, unit: str = "1", *, whole: bool = False) -> int | Fraction | tuple[Fraction, Fraction]:
    """A number as femkit's one writer of a number a person reads wrote it (core.md § 12), read back:
    its unit after a space taken off — there unless the unit is `1`; a whole number by `int`, its
    plain digits; any other real one by `Fraction`, exactly; a complex one split at its last ` + ` or
    ` - ` and its `i`, a part's `(p/q)` read without its parentheses, as its real and imaginary
    parts."""
    if unit != "1":
        assert text.endswith(" " + unit), (text, unit)
        text = text[:-len(unit) - 1]
    if text.endswith("i"):
        at = max(text.rfind(" + "), text.rfind(" - "))
        imaginary = Fraction(text[at + 3:-1].removeprefix("(").removesuffix(")"))
        return Fraction(text[:at]), -imaginary if text[at + 1] == "-" else imaginary
    return int(text) if whole else Fraction(text)


def hold(subject: str, mode: str) -> subprocess.Popen:
    """Another process holding ``subject``'s lock, ``mode`` shared or alone, until its stdin closes."""
    p = subprocess.Popen([sys.executable, "-c", HOLDER, subject, mode], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         text=True)
    assert p.stdout.readline().strip() == "held"
    return p


@dataclass
class Sleeper:
    """A process of the test's own that sleeps until it is ended: its identity, as a start record names
    a process (core.md § 8), and its ending, mid-test or when the test ends."""

    process: subprocess.Popen
    identity: Identity

    def end(self) -> None:
        """The process killed and reaped: no process of its identity runs any more."""
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()


@pytest.fixture
def sleeper():
    """A process that sleeps until the test ends it (`Sleeper.end`), or until the test ends."""
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"], start_new_session=True)
    held = Sleeper(p, identify(p.pid))
    yield held
    held.end()


def wait_until(check, timeout: float = 15.0) -> bool:
    """Whether ``check()`` came true within ``timeout`` seconds: what another process does — a
    server answering, a process ending — is seen when it happens, not at a fixed moment."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if check():
            return True
        time.sleep(0.1)
    return False


def a_tick() -> float:
    """One tick of the kernel's coarse clock, in seconds: the tick a file system stamps a write by,
    asked of the kernel as femkit asks it (api.md § 2.4)."""
    return time.clock_getres(reading.COARSE)


def past_a_tick() -> None:
    """Until one tick of the kernel's coarse clock (`a_tick`) has passed since now, with room: a file
    written before is then no longer within its tick when a read notes it, so a check of that read may
    stand (api.md § 2.4)."""
    time.sleep(2 * a_tick())


def manager_root() -> Path:
    """The stand-in manager's root, in the test's own folder beside its home: where it keeps its
    environments, each `<root>/envs/<its name>` with `conda-meta/`, and lists them (envs.md § 3.1)."""
    return Path(os.environ["FEMKIT_HOME"]).parent / "manager"


#: `env bootstrap`'s default folder for the `femkit` link, under the home folder (envs.md § 8.3): the
#: link canary's place where the person's control environment records none.
LINK_DEFAULT = control.LINK_FOLDER


def made(name: str) -> Path:
    """The environment ``name`` made where the stand-in manager keeps its environments, by its name
    with the manager — `femkit`, `femkit-<name>` — as its create makes one: what it lists from then on."""
    from femkit.definitions.catalogue import managed
    prefix = manager_root() / "envs" / managed(ctx(), name)
    (prefix / "conda-meta").mkdir(parents=True, exist_ok=True)
    return prefix


def listed(prefix: Path) -> Path:
    """``prefix`` listed by the stand-in manager whatever is there, as a manager's own list of its
    environments may name a folder that is gone, or one that is no environment."""
    manager_root().mkdir(parents=True, exist_ok=True)
    with open(manager_root() / "listed", "a") as f:
        f.write(f"{prefix}\n")
    prefix.mkdir(parents=True, exist_ok=True)
    return prefix


def installed(name: str, *, fingerprint: str | None = None, outcomes: list[CheckOutcome] | None = None,
              stale_checks: bool = False) -> EnvFacts:
    """The environment ``name`` left as an install leaves it — and, given ``outcomes``, as a
    validate then leaves it — where the stand-in manager keeps its environments (envs.md §§ 3.1, 4.3).
    Refused before it writes anything where the manager in use names a prefix elsewhere: a fixture
    that ran before the tripwires put the stand-in manager in place would otherwise write into the
    person's own environment of that name."""
    made(name)
    f = facts(ctx(), name)
    if not f.prefix.is_relative_to(manager_root()):
        raise RuntimeError(f"{f.prefix} is not the stand-in manager's: the manager in use is not the tripwires' "
                           "stand-in, so nothing is written there (testing.md § 2.1)")
    write_json(layout.manifest_file(f.prefix), Manifest(
        install_fingerprint=fingerprint or f.install_fingerprint, lock_sha256="0" * 64, manager_kind="conda",
        manager_version="0", version="0", time="t").model_dump())
    if outcomes is not None:
        write_json(layout.checks_file(f.prefix), ChecksRecord(
            check_fingerprint="stale" if stale_checks else f.check_fingerprint, outcomes=outcomes, time="t").model_dump())
    return f


def listed_as(state: str, **more) -> dict:
    """An environment as a machine's record lists it (jobs.md § 9.1): the facts its state ``state``
    — one of envs.md § 2.1's — is observed from by the environment table, the first set of them that
    gives it, never the state's name; with ``more``, its GPU qualification and install fingerprint:
    the one way a test writes a record's environment."""
    m = environment_machine(ctx())
    names = list(dict.fromkeys(n for rule in m.rules for n in rule.reads))
    for held in itertools.product((False, True), repeat=len(names)):
        named = dict(zip(names, held))
        if m.observe_named(named).value == state:
            return {"facts": named, **more}
    raise ValueError(f"no facts give an environment the state {state!r}")


def a_record(**changes) -> MachineRecord:
    """A cluster's record with every kind of value: numbers, `unlimited`, unknowns, walls."""
    data = {
        "schema": RECORD_SCHEMA,
        "measured": {"time": "2026-01-01T00:00:00Z", "where": "login node"},
        "identity": "cluster-a",
        "host": {"os": "Linux 5", "architecture": "x86_64", "cores": 8, "memory_mib": 16000,
                 "gpus": {"unknown": "nvidia-smi not found on PATH"}},
        "manager": {"kind": "conda", "path": "/opt/conda/bin/conda", "version": "25.1", "root": "/opt/conda",
                    "platform": "linux-64", "run_enters": False},
        "scheduler": {"kind": "slurm", "commands": {"submit": "/usr/bin/sbatch", "query": {"unknown": "squeue not found"}},
                      "probe": {"control": "/usr/bin/scontrol"}},
        "partitions": {"p1": {"max_time": "7-00:00:00", "max_cpus_per_node": "unlimited", "def_mem_per_cpu_mib": 2048,
                              "allow_qos": "all", "deny_qos": [],
                              "node_groups": [{"count": 3, "cores": 48, "memory_mib": 515000, "gpus": {"t1": 4},
                                               "architecture": "x86_64"}]}},
        "queues": [{"partition": "p1", "qos": "q1", "max_time": "1-00:00:00", "max_cpus": 128,
                    "max_memory_mib": "unlimited", "max_gpus": {"unknown": "capped per GPU type: gres/gpu:t1=2"},
                    "max_submit_jobs_per_user": "unlimited"}],
        "environments": {"ngsolve": listed_as("ready", gpu="not-run", install_fingerprint="abc")},
        "settings": {"activation": {"preamble": ["module load x"]}},
        "sources": {"partitions": "scontrol show partition, scontrol show node"},
        "notes": [],
    }
    data.update(changes)
    return MachineRecord.model_validate(data)


class StandIn(Model):
    """A part schema of a test's own, for a kind no package of femkit's declares: it takes any key,
    as written."""

    model_config = ConfigDict(extra="allow", frozen=True)


@contextmanager
def own_parts(schemas: dict[str, type[Model]] | None = None, checks: dict[str, checking.Check] | None = None):
    """Part schemas and checks of a test's own, each by its key, registered with the door and the
    check frame by the registry's public registration, the call femkit's start makes for a package's,
    under the test's own name (api.md § 6; testing.md § 2.1) — a check beside those registered for
    its key — and that name registered with nothing after, by the same call: what femkit's own
    modules registered is never touched, and nothing of the test's reaches another test."""
    registry.part_checks()                   # femkit's start: a check of the test's may be of its schemas
    registry.register_parts(OWN, checking.Registration(schemas=schemas or {}, checks=checks or {}))
    try:
        yield
    finally:
        registry.register_parts(OWN, checking.Registration())


@contextmanager
def own_verbs(*verbs):
    """Verbs of a test's own — its toy operations, the operations its own state tables name — handed
    to the vocabulary by the registry's public registration, the call femkit's start makes for each
    module of operations, under the test's own name, after femkit's start (api.md § 6; testing.md
    § 2.1), and that name handed nothing after, by the same call: a verb is looked up by its name only
    among those handed."""
    registry.operations()                    # femkit's start: every verb of femkit's handed first
    registry.register_verbs(OWN, verbs)
    try:
        yield
    finally:
        registry.register_verbs(OWN, ())


def opened(folder: Path) -> door.Opened:
    """The project at ``folder`` — a template in place, or a test's own — opened through the one
    door as an operation opens it after femkit's start: every part schema and check registered
    (api.md § 6)."""
    registry.operations()
    return door.open_project(Project(folder.parent, folder.name), ctx())


def set_root(folder: Path) -> None:
    """``folder`` stated as the projects root, `paths.projects`, as `config set` states it (projects.md § 1)."""
    apply("config.set", key="paths.projects", value=[str(folder)])


def copy_template(root: Path, template: str, name: str | None = None) -> Path:
    """A copy of one of femkit's project templates, made by `project new` under ``root``, the
    projects root this states: what a test that needs a project starts from (projects.md § 7)."""
    set_root(root)
    apply("project.new", name=name or template, source=template)
    return root / (name or template)


@pytest.fixture
def laplace(tmp_path) -> Path:
    """A copy of the Laplace template, `laplace_square`, under a projects root of the test's own."""
    return copy_template(tmp_path / "projects", "laplace_square")


# ------------------------------------------------------------------ the small test project's translators
#
# Output translators of the project's, written for the tests alone (workflow.md § 2.4), on the Laplace
# square: `line` takes `form/nodes` and gives the potential at three points along the square's middle,
# `form/along_line`; `field` takes that and gives the field there, `form/field_along_line`; `spare`
# takes `form/nodes` and gives `form/spare`, which no part takes; and the observables part
# `line_field` reads the field at the middle point. Their names sort against the chain — `field`
# before `line` — and `spare` after `line`, the later one where two give one form.

FORM_ROW = """
[gives."{type}"]
file = "{file}"
format = "{format}"
says = "{says}"
form = {{ over = "point", coordinates = {{ x = "m" }}, variables = {{ {variable} = "{unit}" }} }}
"""

TRANSLATORS = {
    "line": ("form/nodes", "form/along_line", "along_line.nc", "the potential at three points along the square's "
             "middle", "the potential along a line", "potential", "V", """\
import numpy
import xarray
from scipy.interpolate import griddata

import project.definitions as defs


def translate(source):
    side = defs.side
    x = numpy.array([side / 4, side / 2, 3 * side / 4])
    with xarray.open_dataset(source.forms["form/nodes"]) as nodes:
        points = numpy.column_stack([nodes["x"].values, nodes["y"].values])
        potential = griddata(points, nodes["potential"].values, [(v, side / 2) for v in x], method="linear")
    return xarray.Dataset({"potential": ("point", potential, {"units": "V"})},
                          coords={"x": ("point", x, {"units": "m"})})
"""),
    "field": ("form/along_line", "form/field_along_line", "field_along_line.nc", "the field at those points",
              "the field along a line", "field", "V/m", """\
import numpy
import xarray


def translate(source):
    with xarray.open_dataset(source.forms["form/along_line"]) as line:
        x = line["x"].values
        field = -numpy.gradient(line["potential"].values, x)
    return xarray.Dataset({"field": ("point", field, {"units": "V/m"})}, coords={"x": ("point", x, {"units": "m"})})
"""),
    "spare": ("form/nodes", "form/spare", "spare.nc", "a form no part takes", "a spare form", "potential", "V", """\
import xarray


def translate(source):
    with xarray.open_dataset(source.forms["form/nodes"]) as nodes:
        return nodes.load()
"""),
}

LINE_FIELD = """schema = 3
studies = ["potential_distribution"]

# the field at the square's middle point: minus the bias over the side
[observables.field_centre]
function = "field_centre"
type = "float"
unit = "V/m"

[observables.field_centre.takes]
forms = ["form/field_along_line"]
"""

LINE_FIELD_PY = """\
import xarray


def field_centre(case):
    with xarray.open_dataset(case.forms["form/field_along_line"]) as line:
        return float(line["field"].values[1])
"""


def translators(project: Path) -> Path:
    """``project``, a copy of the Laplace template, with the small test project's translators and the
    observables part reading what the last of its chain gives (above)."""
    for name, (takes, gives, file, format_, says, variable, unit, script) in TRANSLATORS.items():
        folder = project / "translators" / name
        folder.mkdir(parents=True)
        (folder / "translator.toml").write_text(f'schema = 1\ntakes = ["{takes}"]\n' + FORM_ROW.format(
            type=gives, file=file, format=format_, says=says, variable=variable, unit=unit))
        (folder / "translate.py").write_text(script)
    folder = project / "observables" / "line_field"
    folder.mkdir(parents=True)
    (folder / "observables.toml").write_text(LINE_FIELD)
    (folder / "observe.py").write_text(LINE_FIELD_PY)
    return project


@pytest.fixture
def translated(laplace) -> Path:
    """A copy of the Laplace template with the small test project's translators (`translators`)."""
    return translators(laplace)


#: The layered capacitor's two observables parts, by their addresses (projects.md § 5).
ENERGIES, POTENTIALS = "observables:layer_energies", "observables:layer_potentials"


@pytest.fixture
def slab(tmp_path) -> Path:
    """A copy of the layered capacitor template, as the project `slab`, under a projects root of the test's
    own."""
    return copy_template(tmp_path / "projects", "layered_capacitor", "slab")


@pytest.fixture
def this_machine() -> Path:
    """This machine's record, `local`, as `job probe --write` writes one — its activation stated by
    `config init`, a manager, no scheduler and no environment listed — which `study prep`'s machine
    step needs before it writes anything (workflow.md § 7)."""
    from femkit.config import settings
    from femkit.jobs import record
    apply("config.init", no_preamble=True, command="conda activate", cuda_architectures=["80"])
    config = settings.load(ctx(), fresh=True).config
    return record.write(record.path("local"), a_record(
        identity=dirs.host(), scheduler={"kind": "local"}, partitions={}, queues=[],
        manager={"kind": "conda", "path": "/x/bin/conda", "version": "26.7", "root": "/x", "platform": "linux-64",
                 "run_enters": True},
        environments={}, settings=record.settings_now(config).model_dump(exclude_none=True)))


# ------------------------------------------------------------------ a machine of stand-ins (testing.md § 2.1)
#
# A run script runs for real behind the tripwires: the environment it enters is a stand-in one where
# the stand-in manager keeps its environments, in the test's own folder, entered by its name by a
# stand-in activation hook the record's manager prints as its own — a `conda` shell function — never
# the person's manager; the web server's child enters the `web` environment by the same hook. A job
# runs with no femkit: no control environment stands in, and a `femkit` on PATH is a tripwire.

CHECKOUT = Path(__file__).resolve().parents[1]

# The stand-in activation hook: `conda activate NAME` enters the environment of that name where the
# stand-in manager keeps its environments — none there, it fails, as conda's does — and puts its bin
# first, then the tripwires, so a command that reaches an outside program still fails the test. While
# the stage folder holds `hold`, it waits, its run script's process ID beside it in `held.pid`:
# a run held there has started and does not end. With SITE_FIRST set — by the preamble, the one thing
# that runs between the clean start and the activation — the folder it names stays first on PATH, as a
# site's `python` can stay first after an activation (jobs.md § 2).
STAND_IN_HOOK = """conda() {
  [ "$1" = activate ] && [ -d "@ENVS@/$2" ] || return 1
  [ ! -e ../hold ] || echo "$$" > ../held.pid
  n=0
  while [ -e ../hold ] && [ "$n" -lt 1200 ]; do sleep 0.05; n=$((n + 1)); done
  export CONDA_PREFIX="@ENVS@/$2"
  PATH="${SITE_FIRST:+$SITE_FIRST:}$CONDA_PREFIX/bin:@TRIPWIRES@:$PATH"
  export PATH
}
"""
def stand_in_hook(tripwire_dir: Path) -> Path:
    """The stand-in manager printing the stand-in hook as its own (`HOOK`): `conda activate NAME`
    enters an environment where it keeps its environments. Written into the manager's root while the
    test's home is the one its tier gave it, where the stand-in manager reads it. Returns the root."""
    root = manager_root()
    root.mkdir(parents=True, exist_ok=True)
    (root / "hook.sh").write_text(STAND_IN_HOOK.replace("@TRIPWIRES@", str(tripwire_dir))
                                  .replace("@ENVS@", str(root / "envs")))
    return root


def activation_stated() -> None:
    """config.toml in femkit's home as `config init` writes it with this machine's activation — no
    preamble, `conda activate`, which the stand-in hook defines (`stand_in_hook`) — and the CUDA
    targets given, so nothing is measured for them (config.md § 3.1)."""
    apply("config.init", no_preamble=True, command="conda activate", cuda_architectures=["80"])


def stand_in_machine(tmp_path: Path, tripwire_dir: Path, environments: dict[str, dict[str, str]]) -> Path:
    """This machine as config.toml states it — activation by `conda activate` (`activation_stated`) —
    the stand-in manager printing the stand-in hook as its own (`stand_in_hook`), each environment of
    ``environments`` a stand-in one where the stand-in manager keeps its environments (`made`), its
    `bin` holding the test's python and the programs given, name: text; no control environment, and
    a `femkit` command on PATH a tripwire, so a job that called femkit fails the test (jobs.md § 4.4).
    Returns the manager's root."""
    root = stand_in_hook(tripwire_dir)
    femkit_ = tripwire_dir / "femkit"
    if not femkit_.exists():
        femkit_.write_text(tripwire_text(tripwire_dir / REACHED))
        femkit_.chmod(0o755)
    for env, programs in environments.items():
        bin_ = made(env) / "bin"
        bin_.mkdir(parents=True)
        (bin_ / "python").symlink_to(sys.executable)
        for name, text in programs.items():
            (bin_ / name).write_text(text)
            (bin_ / name).chmod(0o755)
    activation_stated()
    return root


def commands() -> dict[tuple[str, ...], frozenset[str]]:
    """Every command femkit's command line has, as the words a person types after `femkit` —
    `("project", "new")`, `("doctor",)` — each with the options it takes, `--help` among them
    (api.md § 4.1)."""
    import click
    from femkit.cli import build
    out: dict[tuple[str, ...], frozenset[str]] = {}

    def walk(command: click.Command, path: tuple[str, ...]) -> None:
        if isinstance(command, click.Group):
            for name, sub in command.commands.items():
                walk(sub, (*path, name))
        else:
            out[path] = frozenset(o for p in command.params for o in (*p.opts, *p.secondary_opts)
                                  if o.startswith("-")) | {"--help"}

    walk(build(), ())
    return out


def as_typed(line: str) -> tuple[str, dict] | None:
    """A line printed for a person to type, read as femkit's command line reads it when they type it:
    the operation its words name and each value they give, by its field — none for a line that is
    no `femkit` command, or a line's remark after `#` (api.md § 4.4: "A printed command is one a
    person can paste")."""
    import click
    from femkit.cli import build
    words = shlex.split(line, comments=True)
    if words[:1] != [commandline.COMMAND]:
        return None
    command, names, rest = build(), [], words[1:]
    while isinstance(command, click.Group):
        names.append(rest[0])
        command, rest = command.commands[rest[0]], rest[1:]
    with command.make_context(" ".join(names), rest) as typed:
        given = {k: list(v) if isinstance(v, tuple) else v for k, v in typed.params.items()
                 if v not in (None, False, ())}
    return ".".join(names), given


def tree(folder: Path) -> dict[str, bytes]:
    """Every file of a folder, by its path from it, with its bytes."""
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def rewrite(path: Path, old: str, new: str) -> None:
    """A file of a test's own — of its project, or its copy of the definitions — changed as its
    person would change it: ``old`` there, once, made ``new``."""
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1, f"{old!r} is in {path} {text.count(old)} times"
    path.write_text(text.replace(old, new), encoding="utf-8")


#: The Laplace template's mesh recipe's grading, which its file holds commented out, written in
#: (mesh.md § 1).
GROWTH = ("# growth = 0.5", "growth = 0.5")
#: The Laplace template's mesh recipe's size on its left side, which its file holds commented out,
#: written in (mesh.md § 1).
SIZES = ('# [sizes]\n# left = {value = 0.02, unit = "m"}', '[sizes]\nleft = {value = 0.02, unit = "m"}')


#: What the Laplace square's script does after it writes the geometry, when it meshes the square itself:
#: at a tenth of the side, at order 1, MESH written as Gmsh's MSH 2.2 text (geometry.md §§ 2, 3).
MESHED = """        gmsh.write(output)
        gmsh.option.setNumber("Mesh.MeshSizeMax", side / 10)
        gmsh.model.mesh.generate(2)
        gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)
        gmsh.option.setNumber("Mesh.Binary", 0)
        gmsh.write(mesh)
"""


def meshing_itself(laplace: Path) -> Path:
    """The Laplace square's script made to mesh the square itself, as a component's script that writes
    its own mesh does (geometry.md §§ 2, 3): handed MESH after OUTPUT, it writes the mesh there, at
    order 1, as `MESHED` says; and its contract declaring that mesh at order 1. Returns the script."""
    component = laplace / "components" / "square"
    script = component / "geometry.py"
    rewrite(script, "def main(output: str) -> None:", "def main(output: str, mesh: str) -> None:")
    rewrite(script, "        gmsh.write(output)\n", MESHED)
    rewrite(script, "    main(sys.argv[1])\n", "    main(sys.argv[1], sys.argv[2])\n")
    rewrite(component / "component.toml", "[groups]", "[outputs]\nmesh = { order = 1 }\n\n[groups]")
    return script


#: The unit square in two halves, a script of the test's own written to the hand-over (geometry.md § 2):
#: the bodies `half_a` (x < 0.5) and `half_b`, conforming along their common edge; its left and right
#: sides each in two edges, cut at half its height, its top and bottom in two each. The groups: `left`,
#: the left side, and `left_lo`, its lower edge; `right` and `right2`, the right side, each whole, and
#: `right_lo`, its lower edge; `sides`, the top and the bottom; with `ALL`, the body group `all` of both
#: halves. So `left_lo` shares its edge with `left`, the right side's edges lie in two groups or three,
#: and `all` shares each half (§ 5.1).
HALVES = """\
import sys

import gmsh

ALL = @ALL@


def main(output: str) -> None:
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 1)
        gmsh.model.add("halves")
        occ = gmsh.model.occ
        p = [occ.addPoint(x, y, 0) for x, y in ((0, 0), (0.5, 0), (1, 0), (1, 0.5), (1, 1), (0.5, 1), (0, 1),
                                                 (0, 0.5))]
        line = lambda a, b: occ.addLine(p[a], p[b])
        bottom_a, bottom_b, right_lo, right_hi = line(0, 1), line(1, 2), line(2, 3), line(3, 4)
        top_b, top_a, left_hi, left_lo, middle = line(4, 5), line(5, 6), line(6, 7), line(7, 0), line(1, 5)
        half_a = occ.addPlaneSurface([occ.addCurveLoop([bottom_a, middle, top_a, left_hi, left_lo])])
        half_b = occ.addPlaneSurface([occ.addCurveLoop([bottom_b, right_lo, right_hi, top_b, middle])])
        occ.synchronize()
        name(2, [half_a], "half_a")
        name(2, [half_b], "half_b")
        if ALL:
            name(2, [half_a, half_b], "all")
        name(1, [left_hi, left_lo], "left")
        name(1, [left_lo], "left_lo")
        name(1, [right_lo, right_hi], "right")
        name(1, [right_lo, right_hi], "right2")
        name(1, [right_lo], "right_lo")
        name(1, [bottom_a, bottom_b, top_b, top_a], "sides")
        gmsh.write(output)
    finally:
        gmsh.finalize()


def name(dimension: int, tags: list[int], group: str) -> None:
    gmsh.model.setPhysicalName(dimension, gmsh.model.addPhysicalGroup(dimension, sorted(tags)), group)


if __name__ == "__main__":
    main(sys.argv[1])
"""


def halves(root: Path, name: str, every: bool = False, every_material: str | None = None) -> Path:
    """A project of the test's own, ``name`` under the projects root ``root``: the Laplace template's,
    its component the unit square in two halves (`HALVES`), each filled with the template's `vacuum`;
    with ``every``, the body group `all` of both halves too, filled with ``every_material`` where one is
    named; its study one case, on the recipe's one mesh, no axis. Its physics is the test's to write.
    Returns the project's folder."""
    project = copy_template(root, "laplace_square", name)
    component = project / "components" / "square"
    (component / "geometry.py").write_text(HALVES.replace("@ALL@", str(every)))
    (component / "component.toml").write_text(
        'schema = 2\n\n[frame]\ndimension = 2\nunit = "m"\n\n[groups]\nhalf_a = 2\nhalf_b = 2\n'
        + ("all = 2\n" if every else "")
        + "left = 1\nleft_lo = 1\nright = 1\nright2 = 1\nright_lo = 1\nsides = 1\n\n[assign]\n\n"
        + '[assign.half_a]\nmaterial = "vacuum"\n\n[assign.half_b]\nmaterial = "vacuum"\n'
        + (f'\n[assign.all]\nmaterial = "{every_material}"\n' if every and every_material else ""))
    study = project / "studies" / "potential_distribution.toml"
    text = study.read_text()
    start = text.index('[axes."mesh:uniform:size"]')
    study.write_text(text[:start] + text[text.index("\n\n", start) + 2:])
    return project


#: A colour of the page changed in a test's own definitions, one no contrast pair holds — its file in
#: the definitions, then the text there and what it becomes (`rewrite`): what `schema docs` gives of
#: the page's tokens then differs from what the checkout holds, and from what any page was built from
#: (web.md §§ 3, 10.1).
RECOLOURED = ("web/theme.toml", 'hero-glow = { light = "#a3aefc40"', 'hero-glow = { light = "#a3aefc41"')
#: A file's words changed in a test's own definitions, as an update that changed a declaration's help
#: changes them: `schema docs` renders them into one format page, `docs/formats/jobs.md`, and into
#: none of the page's generated inputs, so that page alone differs (definitions.md § 2.3; web.md § 3).
REWORDED = ("jobs/files.toml", 'says = "files the command reads, as the request lists them"',
            'says = "files the command reads, as its request lists them"')


def toml_changed(path: Path, change) -> None:
    """A TOML file of a test's own — its copy of the definitions — as TOML reads it, changed in place by
    ``change`` and written back, as a person editing it leaves it."""
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    change(data)
    write_toml(path, data)


def elmer_alone(laplace: Path, definitions: Path) -> None:
    """The Laplace square's component writing a mesh of its own, NGSolve's route from a component's
    own mesh left out of the test's copy of the definitions: Elmer alone solves the study
    (definitions.md § 4)."""
    toml_changed(definitions / "engines" / "ngsolve" / "engine.toml", lambda held: held["route"]["mesh"].pop("given"))
    rewrite(laplace / "components" / "square" / "component.toml", "[groups]",
            "[outputs]\nmesh = { order = 1 }\n\n[groups]")


def iterative(laplace: Path) -> None:
    """The Laplace study solved by an iterative solver, to a tolerance: lines NGSolve's map lacks, so
    prep in NGSolve holds back each solve and Elmer can solve it (translation.md § 5)."""
    rewrite(laplace / "studies" / "potential_distribution.toml", 'kind = "direct"',
            'kind = "iterative"\ntolerance = 1e-10')


def packages_listed(project: Path, entries: str) -> None:
    """The project at ``project`` listing the packages its scripts need, ``entries`` its one list as the
    person writes it, at its project file's top level, before its first table (models.md § 2)."""
    file = project / "project.toml"
    text = file.read_text(encoding="utf-8")
    at = text.index("\n[")
    file.write_text(f"{text[:at]}\npackages = {entries}\n{text[at:]}", encoding="utf-8")


def zip_module(project: Path, name: str, members: dict[str, str]) -> Path:
    """A zip module of the project at ``project``'s own, `modules/<name>.zip`, holding ``members``, each
    file by its path inside the zip with its text, as the person makes one (models.md § 2)."""
    import zipfile
    held = project / "modules"
    held.mkdir(exist_ok=True)
    with zipfile.ZipFile(held / f"{name}.zip", "w") as z:
        for member, text in members.items():
            z.writestr(member, text)
    return held / f"{name}.zip"


def lines(held: dict):
    """A case's lines, before any engine, as an engine's parser's `write` fixture states them — the
    fields of `models.inputs.Lines`, each value a quantity where it is written `{value, unit}`, read by
    femkit's one reader of a quantity (models.md §§ 6.2, 9.1). A fixture of another schema fails here,
    never read as if current."""
    from fractions import Fraction
    from femkit.core.units import Quantity
    from femkit.programs.engines import form
    from femkit.models import inputs
    from femkit.projects.addresses import Address
    assert held.get("schema") == form.SCHEMA, f"a writer's fixture of schema {held.get('schema')}, not {form.SCHEMA}"
    units = catalogue.units(ctx())

    def value(v: dict):
        held = v["value"]
        if isinstance(held, dict):              # a quantity, its number read exactly from its text
            held = Quantity(Fraction(str(held["value"]))) * units.unit(held["unit"])
        return inputs.Given(handle=v["handle"], said=v["said"], value=held)

    kind, _, name = held["component"].partition(":")
    return inputs.Lines(
        steps=tuple(form.Step(s["name"], tuple(form.Physics(**p) for p in s["physics"])) for s in held["steps"]),
        dimension=held["dimension"], unit=held["unit"], component=Address(kind, name), groups=held["groups"],
        lines=tuple(inputs.Stated(**{**s, "values": tuple(value(v) for v in s.get("values", ()))})
                    for s in held["lines"]))


def matched(engine: str, held, mesh: str | None = None):
    """A case's lines — ``held``, as `lines` reads them, or read already — matched against the shipped
    engine ``engine``'s map, as prep matches them (models.md § 6.2): its mesh read by the name
    ``mesh``, else the one the fixture states, from the share `mesh`; its mesh's report by its file's
    name, from the share `report`, for an engine that takes it (geometry.md § 5.1); the geometry order
    1, written at the recipe `uniform`'s `order`; the levels each stage of its route from the geometry
    keeps in the case's frame."""
    from femkit.models import inputs
    from femkit.projects.addresses import Address
    from femkit.workflow import graph
    c = ctx()
    case = lines(held) if isinstance(held, dict) else held
    definition = catalogue.engine(c, engine)
    route = graph.route_of(definition, False, case.dimension, lambda t: catalogue.declared(c, t), catalogue.stages(c))
    artifacts = catalogue.artifacts(c)
    return inputs.matched(case, definition, engine, catalogue.units(c), artifacts,
                          mesh=(mesh or held.get("mesh", "mesh"), "mesh") if isinstance(held, dict) else (mesh, "mesh"),
                          route=route, order=(1, Address("mesh", "uniform", ("order",))),
                          report=(artifacts["mesh/report"].file, inputs.REPORT))


def sections(text: str) -> dict[str, dict[str, str]]:
    """An Elmer input as its sections, each by its heading: each entry's keyword and its value, as
    written; comments and blank lines left out."""
    out: dict[str, dict[str, str]] = {}
    heading = None
    for line in (raw.strip() for raw in text.splitlines()):
        if not line or line.startswith("!"):
            continue
        if line == "End":
            heading = None
        elif heading is None:
            heading = line
            out[heading] = {}
        else:
            keyword, _, value = line.partition("=")
            out[heading][keyword.strip()] = value.strip()
    return out


# ------------------------------------------------------------------ the tripwires (testing.md § 2.1)
#
# PATH starts with a directory holding a tripwire for every outside program femkit can start; a
# test that reaches one fails, naming the call.

# Programs the tests' own process needs; never tripwired.
NEEDED_BY_THE_TEST_PROCESS = frozenset({"python", "bash", "git"})
# Named by testing.md § 2.1 or started by code, but listed in no definition file:
# the GPU query, and CTest (the `ctest` check kind, envs.md § 6.2).
NAMED_IN_CODE = frozenset({GPU_QUERY[0], "ctest"})


def tripwire_names() -> frozenset[str]:
    """Every outside program femkit can start, by femkit's shipped definitions."""
    names = set(shipped("managers")) | NAMED_IN_CODE
    for kind in shipped("schedulers").values():
        names |= set(kind.commands.values()) | set(kind.probe.values())
    for env in shipped("environments").values():
        mpi = env.toolchain.mpi if env.on_mpi else None
        names |= set(env.provides.executables) | (set(mpi.wrappers.values()) | {mpi.launch[0]} if mpi else set())
    return frozenset(names - NEEDED_BY_THE_TEST_PROCESS)


#: The machine the basic and web tiers stand on (testing.md § 2.1): the tripwires put every scheduler
#: kind's commands on PATH and clear its job variables, so femkit finds SLURM's submit command and no
#: job. A test that needs another place says so in its own environment, for its own run.
MACHINE = "login node"

REACHED = "reached.log"  # in the tripwire directory: every call a tripwire took during the current test


def tripwire_text(log: Path) -> str:
    """A tripwire's text. The log's path is written into it, not passed in a variable: a command
    run in an environment starts clean (envs.md § 5)."""
    return f'#!/bin/sh\necho "$0 $*" >> {shlex.quote(str(log))}\nexit 97\n'


@pytest.fixture(scope="session")
def tripwire_dir(tmp_path_factory) -> Path:
    d = tmp_path_factory.mktemp("tripwires")
    for name in tripwire_names():
        script = d / name
        script.write_text(tripwire_text(d / REACHED))
        script.chmod(script.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return d


#: An `nvidia-smi` that finds no GPU, as on a machine without one: it says so and exits 6, as the
#: driver's own does there.
NO_GPU = "#!/bin/sh\necho 'No devices were found' >&2\nexit 6\n"


def ahead(folder: Path, monkeypatch, programs: dict[str, str], path: str | None = None) -> Path:
    """``programs`` — name: text — written into ``folder`` and put first on PATH, before ``path``
    (by default the PATH the test has, its tripwires first): the machine a test stands on, stated
    in its own environment."""
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in programs.items():
        (folder / name).write_text(text)
        (folder / name).chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH'] if path is None else path}")
    return folder


@pytest.fixture
def workstation(tripwire_dir, tmp_path, monkeypatch):
    """This test's machine, stated in its own environment as a person's is (testing.md § 2.1): a
    workstation — a `PATH` holding no scheduler kind's submit command, each other outside program
    still a tripwire, logging where the tier's do — and no GPU, an `nvidia-smi` ahead of them
    finding none, as on a workstation without one."""
    submits = {kind.commands["submit"] for kind in shipped("schedulers").values() if kind.commands}
    own = tmp_path / "tripwires"
    own.mkdir()
    for name in tripwire_names() - submits:
        (own / name).write_text(tripwire_text(tripwire_dir / REACHED))
        (own / name).chmod(0o755)
    rest = os.pathsep.join(p for p in os.environ["PATH"].split(os.pathsep) if p != str(tripwire_dir))
    ahead(tmp_path / "workstation", monkeypatch, {GPU_QUERY[0]: NO_GPU}, f"{own}{os.pathsep}{rest}")


def calls_env(log: Path) -> list[dict[str, str]]:
    """Every variable each call of the stand-in was handed, in order: what a manager command, or a
    command it runs in an environment, starts with."""
    held = Path(f"{log}.env").read_text() if Path(f"{log}.env").exists() else ""
    return [dict(line.split("=", 1) for line in block.splitlines() if "=" in line)
            for block in held.split("----\n")[1:]]


#: What the shell femkit is typed in holds besides the person's own: another environment active,
#: outside Python, library injection and an outside toolchain; a platform forced on the manager and
#: its virtual packages overridden; a shell function no scheduler kind declares (envs.md § 5).
POLLUTED = {"PYTHONPATH": "/outside/python", "PYTHONHOME": "/outside", "LD_LIBRARY_PATH": "/outside/lib",
            "LD_PRELOAD": "/outside/lib/inject.so", "CONDA_PREFIX": "/outside/env", "CONDA_SHLVL": "2",
            "CONDA_DEFAULT_ENV": "outside", "VIRTUAL_ENV": "/outside/venv", "CC": "/outside/bin/gcc",
            "CFLAGS": "-O0 -outside", "CMAKE_PREFIX_PATH": "/outside", "BOOST_ROOT": "/outside/boost",
            "CONDA_SUBDIR": "osx-arm64", "CONDA_OVERRIDE_CUDA": "11.8", "BASH_FUNC_outside%%": "() {  :\n}",
            "SITE_SETTING": "from the shell"}
#: The person's own, which every process femkit starts for an environment keeps (envs.md § 5) — the
#: module system's `module` among them, which a scheduler kind declares.
PERSONS = {"HOME": "/home/someone", "LANG": "C.UTF-8", "TZ": "Europe/Vienna", "CONDARC": "/home/someone/.condarc",
           "CONDA_PKGS_DIRS": "/home/someone/pkgs", "HTTPS_PROXY": "http://proxy:3128",
           "BASH_FUNC_module%%": "() {  :\n}"}


def polluted(monkeypatch) -> None:
    """The shell femkit is typed in: the person's own settings, and what must never leak (envs.md § 5)."""
    for k, v in {**POLLUTED, **PERSONS}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("PATH", f"/outside/env/bin{os.pathsep}{os.environ['PATH']}")


def leaked(env: dict[str, str]) -> list[str]:
    """Each variable of the outside that reached ``env`` as the shell held it — a function, by its
    name alone, as a shell writes its body again — and the outside's folder on its `PATH`."""
    found = sorted(k for k, v in POLLUTED.items() if k in env and (env[k] == v or k.startswith("BASH_FUNC_")))
    return found + (["PATH"] if "/outside/env/bin" in env.get("PATH", "") else [])


def kept(env: dict[str, str], shell: bool = True) -> bool:
    """Whether ``env`` holds every one of the person's own as the shell held it — a function by its
    name alone, as a shell writes its body again; without ``shell``, every one but the functions,
    for what a job of a scheduler kind that declares none starts with (envs.md § 5)."""
    return all(k in env and (env[k] == v or k.startswith("BASH_FUNC_")) for k, v in PERSONS.items()
               if shell or not k.startswith("BASH_FUNC_"))


#: How a stand-in manager answers what it is asked of its environments (envs.md § 3.1), as conda 26
#: does: `env list --json`, each folder under its root's `envs/` or `second/` — the two folders where
#: it keeps environments — that holds `conda-meta/` — and under its root's `elsewhere/`, an
#: environment made by its path in no folder where it keeps environments — and each prefix its root's
#: file `listed` names, whatever is there (`listed`), by its prefix, under `envs`, with its own name
#: for each under `envs_details`, the folder's name in a folder where it keeps environments and none
#: elsewhere; with a file `no-names` in its root, without `envs_details`, as a manager that says no
#: name. `env list`, the same list plain, as conda 26.7.1 prints it (measured 2026-12-08): `#` heading
#: each comment line, then a row for each environment, its name — none elsewhere — then `*` where it
#: is the active one, the prefix its root's file `active` names, then its prefix (envs.md §§ 3.8,
#: 8.2). `info --json`, the folders where it keeps environments, `envs_dirs`: its root's `envs/` and
#: `second/`. `config --show-sources --json`, each setting of the person's it read: those of its
#: root's `condarc.json`, under that file's name, as the file holds them (envs.md § 5).
LISTED = r"""all=''
    for d in @ROOT@/envs/*/ @ROOT@/second/*/ @ROOT@/elsewhere/*/; do [ -d "$d/conda-meta" ] && all="$all ${d%/}"; done
    [ -f @ROOT@/listed ] && all="$all $(cat @ROOT@/listed)"
"""
LISTS = LISTED + r"""    printf '{"envs": ['; sep=''
    for d in $all; do printf '%s"%s"' "$sep" "$d"; sep=', '; done
    if [ ! -e @ROOT@/no-names ]; then
      printf '], "envs_details": {'; sep=''
      for d in $all; do
        name=''; case "$d" in @ROOT@/envs/*|@ROOT@/second/*) name=${d##*/} ;; esac
        printf '%s"%s": {"base": false, "name": "%s"}' "$sep" "$d" "$name"; sep=', '; done
      printf '}}
'
    else
      printf ']}
'
    fi"""
LISTING = LISTED + r"""    printf '# conda environments:\n#\n'
    active=''; [ -f @ROOT@/active ] && active=$(cat @ROOT@/active)
    for d in $all; do
      name=''; case "$d" in @ROOT@/envs/*|@ROOT@/second/*) name=${d##*/} ;; esac
      mark=' '; [ "$d" = "$active" ] && mark='*'
      printf '%-24s %s  %s\n' "$name" "$mark" "$d"; done"""
FOLDERS = r"""printf '{"envs_dirs": ["%s", "%s"]}
' @ROOT@/envs @ROOT@/second"""
#: How a stand-in manager prints its shell hook for bash, `shell.bash hook` (envs.md § 3.8): the
#: stand-in hook a test holds in the manager's root (`stand_in_hook`), none elsewhere.
HOOK = r"""cat @ROOT@/hook.sh"""
SETTINGS = r"""if [ -f @ROOT@/condarc.json ]; then printf '{"%s": ' @ROOT@/condarc.json; cat @ROOT@/condarc.json; printf '}
'; else printf '{}
'; fi"""


def answering(script: str) -> str:
    """A stand-in manager's text with its answers in place: what it lists, where it keeps
    environments, which settings it read — each of its root (`manager_root`)."""
    root = shlex.quote(str(manager_root()))
    return script.replace("@LISTS@", LISTS).replace("@LISTING@", LISTING).replace("@FOLDERS@", FOLDERS) \
        .replace("@SETTINGS@", SETTINGS).replace("@HOOK@", HOOK).replace("@ROOT@", root)


# A stand-in manager: it records each call, and every variable each call was handed — a line
# `----` before each call's `env` — keeps its environments where a manager does, `<root>/envs/<name>`
# (`manager_root`), lists them — as JSON for femkit, plain for the install script — says where it
# keeps them and which of the person's settings it read (`answering`), makes one a create names,
# with a `python` that records how it was called,
# the Python path it was given and every variable it began with (the install script's forward, the
# `femkit` command), and removes one;
# `running_manager`'s also runs what it is asked to run in an environment. Apart from its list of
# environments it prints nothing, so no manager output is typed in; the real managers run the same
# forms in the field tier. Its own settings are written into it, as a real manager's are its
# installation: femkit hands each command a clean start (envs.md § 5), and a stand-in that read
# its log path from the variables would lose it. It is bash, as its python is, so the shell functions
# it is handed reach what it records — another shell drops them.
STAND_IN = r"""#!/bin/bash
printf '%s\n' "$*" >> @LOG@
printf '%s\n' ---- >> @LOG@.env
env >> @LOG@.env
case "$1 $2" in
RUN_LINE
  "env list") if [ "${3-}" = --json ]; then @LISTS@
              else @LISTING@
              fi ;;
  "info --json") @FOLDERS@ ;;
  "config --show-sources") @SETTINGS@ ;;
  "shell.bash hook") @HOOK@ ;;
  "create -y") prefix=@ROOT@/envs/"$4"; mkdir -p "$prefix/conda-meta" "$prefix/bin"
                printf '#!/bin/bash\necho "python $*" >> %s\necho "${PYTHONPATH-unset} ${PYTHONNOUSERSITE-unset}" >> %s.python\nenv > %s.python.env\n' \
                  @LOG@ @LOG@ @LOG@ > "$prefix/bin/python"
                chmod +x "$prefix/bin/python" ;;
  "env remove") rm -rf @ROOT@/envs/"$5" ;;
  "remove --all") rm -rf @ROOT@/envs/"$5" ;;
esac
exit 0
"""


# run COMMAND in the environment NAME: as an activation would, put the environment's own interpreter
# (here, the test process's) on PATH — after the tripwires, so a command run in an environment that
# reaches an outside program still fails the test instead of finding the host's copy on the system
# PATH of the clean start.
RUNS = '  "run --no-capture-output") shift 4; PATH=@TRIPWIRES@:@ACTIVATION@:"$PATH" exec "$@" ;;'


def _stand_in(tmp_path, monkeypatch, tripwires: Path, runs: bool, case: str = "") -> Path:
    fake = tmp_path / "stand-in" / "conda"
    fake.parent.mkdir(exist_ok=True)
    log = tmp_path / "manager.log"
    script = STAND_IN.replace("RUN_LINE\n", (RUNS + "\n" if runs else "") + (case + "\n" if case else ""))
    fake.write_text(answering(script).replace("@LOG@", shlex.quote(str(log)))
                    .replace("@TRIPWIRES@", shlex.quote(str(tripwires)))
                    .replace("@ACTIVATION@", shlex.quote(str(Path(sys.executable).parent))))
    fake.chmod(0o755)
    monkeypatch.setenv("FEMKIT_ENV_MANAGER", str(fake))
    return log


@pytest.fixture
def manager(tmp_path, monkeypatch, tripwire_dir):
    """FEMKIT_ENV_MANAGER pointing at the stand-in; returns the file its calls go to."""
    return _stand_in(tmp_path, monkeypatch, tripwire_dir, runs=False)


@pytest.fixture
def manager_doing(tmp_path, monkeypatch, tripwire_dir):
    """The stand-in with one case of the test's own before its others — a shell `case` line:
    what a command did to the machine besides, as another shell working meanwhile would."""
    return lambda case, runs=False: _stand_in(tmp_path, monkeypatch, tripwire_dir, runs=runs, case=case)


@pytest.fixture
def running_manager(tmp_path, monkeypatch, tripwire_dir):
    """The stand-in, also running each command it is asked to run in a prefix."""
    return _stand_in(tmp_path, monkeypatch, tripwire_dir, runs=True)


# The manager every test of the tier stands on: it answers what it is asked of its environments —
# looking at an environment asks it where one is (envs.md § 2.1) — and is a tripwire for anything
# else; a test that installs or removes one takes the stand-in that does (`manager`, above).
LISTER = """#!/bin/bash
case "$*" in
  "env list --json") @LISTS@ ;;
  "info --json") @FOLDERS@ ;;
  "config --show-sources --json") @SETTINGS@ ;;
  "shell.bash hook") @HOOK@ ;;
  *) echo "$0 $*" >> @REACHED@; exit 97 ;;
esac
"""


@pytest.fixture(autouse=True)
def tripwires(tripwire_dir, tmp_path, monkeypatch, isolated_dirs):
    log = tripwire_dir / REACHED
    log.unlink(missing_ok=True)
    schedulers = shipped("schedulers")
    for kind in schedulers.values():  # run inside an allocation, a test still sees none of its job
        for variable in kind.job_variables.values():
            monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("PATH", f"{tripwire_dir}{os.pathsep}{os.environ.get('PATH', '')}")
    lister = tmp_path / "lister" / sorted(shipped("managers"))[0]
    lister.parent.mkdir()
    lister.write_text(answering(LISTER).replace("@REACHED@", shlex.quote(str(log))))
    lister.chmod(0o755)
    monkeypatch.setenv("FEMKIT_ENV_MANAGER", str(lister))
    stood_on = place(schedulers, os.environ).where
    assert stood_on == MACHINE, f"the tests stand on a {stood_on}, not the stated {MACHINE} (testing.md § 2.1)"
    yield log
    if log.exists() and log.read_text().strip():
        pytest.fail("a test reached an outside program: " + log.read_text().strip())


# ------------------------------------------------------------------ a server a test started (testing.md § 2.2)

@dataclass(frozen=True)
class Serving:
    """A process of femkit's web server still running: which, whether it is the supervisor, its
    home, and its command."""

    who: Identity
    supervisor: bool
    home: Path
    command: str


@functools.cache
def _server_modules() -> tuple[str, str]:
    """The modules femkit's web server runs: its supervisor's, and its child's as `programs.toml`
    declares it in femkit's shipped definitions (web.md § 4)."""
    from femkit.server import supervisor
    from femkit.server.operations import SERVER
    return supervisor.MODULE, shipped("programs")[SERVER].module


def servers_under(folder: Path) -> list[Serving]:
    """Every process of this account running femkit's web server — its supervisor, or its child —
    whose home, `FEMKIT_HOME` as the process was started, lies in ``folder``, a folder of the tests'
    own (testing.md § 2.2): found by the process itself, never by its pidfile, which a failure may
    have left unwritten or removed; supervisors first, so stopping one ends its child with it."""
    variable, found = dirs.rule().variable.encode() + b"=", []
    for entry in Path("/proc").iterdir():
        who = identify(int(entry.name)) if entry.name.isdigit() else None
        if who is None:
            continue
        try:
            words = [w.decode(errors="replace") for w in (entry / "cmdline").read_bytes().split(b"\0") if w]
            started = (entry / "environ").read_bytes().split(b"\0")
        except OSError:                                     # ended meanwhile
            continue
        module = words[words.index("-m") + 1] if "-m" in words[:-1] else None
        home = next((Path(v[len(variable):].decode(errors="replace")) for v in started if v.startswith(variable)), None)
        if module in _server_modules() and home is not None and home.is_relative_to(folder):
            found.append(Serving(who, module == _server_modules()[0], home, " ".join(words)))
    return sorted(found, key=lambda s: not s.supervisor)


def stop(servers: list[Serving]) -> None:
    """Each of ``servers`` stopped, as femkit stops a server it did not start: `SIGTERM`, then
    `SIGKILL` after a grace — none that already ended with its supervisor."""
    for s in servers:
        end(s.who, grace=2)


def free_port() -> int:
    """A TCP port on this host no program listens on now."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def server_started() -> tuple[int, str]:
    """A web server started by `serve start` on a free port, as the person starts one: its port and its
    token. The web tier's finalizer stops it after the test (testing.md § 2.2)."""
    from femkit.server import protocol
    port = free_port()
    outcome = apply("serve.start", port=port, tcp=True)
    assert outcome.ok(), outcome.text()
    return port, protocol.token_file(str(port)).read_text().strip()


#: What puts the developer tools into the web environment (envs.md § 3.7): what a browser test that
#: finds them absent names.
TOOLS = "femkit env install web --with-dev-tools"
#: pytest-playwright's name among pytest's plugins: the one that gives the browser to the tests.
PLUGIN = "playwright"


@pytest.fixture
def tab(request, tmp_path):
    """A headless chromium's page, from pytest-playwright's browser type — chromium unless its own
    options say otherwise — found where the web environment's activation hook points Playwright, its
    prefix's `share/ms-playwright`, never downloaded here. Its home, caches and temporary files lie in
    the test's own folder. Skipped, naming what to do, where the tooling cannot serve it: a package or
    the browser absent — the command that adds them; a browser that cannot start — the launch's
    error, a prerequisite of the host, as on a cluster's login node (testing.md § 1)."""
    if not request.config.pluginmanager.hasplugin(PLUGIN):
        pytest.skip(f"the developer tools are not in this environment ({sys.prefix}): {TOOLS}")
    from playwright.sync_api import Error
    browser_type = request.getfixturevalue("browser_type")
    if not Path(browser_type.executable_path).exists():
        pytest.skip(f"no browser in this environment's prefix ({sys.prefix}): {TOOLS}")
    home = tmp_path / "browser-home"
    home.mkdir()
    env = {**os.environ, "HOME": str(home), "XDG_CONFIG_HOME": str(home / "config"),
           "XDG_CACHE_HOME": str(home / "cache"), "XDG_DATA_HOME": str(home / "data"), "TMPDIR": str(home)}
    try:
        browser = browser_type.launch(**{**request.getfixturevalue("browser_type_launch_args"), "env": env})
    except Error as exc:
        pytest.skip("the browser cannot start on this host, for want of what the host provides — the system's "
                    f"libraries a desktop browser needs: {str(exc).strip().splitlines()[0]}")
    context = browser.new_context(viewport={"width": 1600, "height": 900})   # a workstation's window, the
    yield context.new_page()                                                # canvas and its side column shown
    context.close()
    browser.close()


# ------------------------------------------------------------------ the engine tier (testing.md § 1)
#
# femkit's programs run inside the person's own environments — `femkit-<name>`, where the person's
# manager keeps them — as femkit runs a check there: through the manager's own `run`, by the name,
# from the clean start, `HOME` a folder of the test's own (envs.md § 5). Nothing is written into a
# prefix.

def inside(environment: str, argv: list, work: Path, *, checkout: bool = False):
    """``argv`` run in the folder ``work`` inside ``environment``, through the one door into it, as a
    one-thread check runs there (envs.md §§ 3.4, 5); with ``checkout``, femkit's
    checkout on `PYTHONPATH`, as a check program has it. Its output goes to `<work>/<the program's
    name>.log`, and the result's `stdout` holds its last lines."""
    from femkit.envs import checks
    from femkit.envs.state import definition
    r = checks.runner(ctx(), environment, definition(ctx(), environment))
    declared = {**{v: "1" for v in r.env.thread_variables}, **r.env.fixed_variables}
    return r.inside.run(r.inside.argv([str(a) for a in argv]), checkout=checkout, more=declared, cwd=work,
                        timeout=600, log=work / f"{_program_name(argv)}.log")


def _program_name(argv: list) -> str:
    """The name of the program ``argv`` runs: the module after `-m`; the interpreter's own for code
    given with `-c`; else the first word after the interpreter that is no option, a script."""
    words = [str(a) for a in argv]
    if "-m" in words[1:]:
        return words[words.index("-m") + 1].rsplit(".", 1)[-1]
    script = next((w for w in words[1:] if not w.startswith("-")), None)
    return Path(words[0] if "-c" in words[1:] or script is None else script).stem


def staged(path: str, work: Path, *more: str) -> list[str]:
    """The program a stage's job runs, by its path in `programs.toml` (workflow.md § 2.1), in femkit's
    zip as prep writes it into ``work`` — with the programs ``more`` a request names beside it, every
    module their chains reach, those every such program has, and the programs every run carries
    (jobs.md § 1.1): the words that start it there after the python, `<zip> <path>`."""
    from femkit.core import persist
    from femkit.jobs import prepare
    name = files().name("zip")
    persist.write_stream(work / name, [prepare.zipped(ctx(), [path, *more])])
    return [name, path]


def template_geometry(template: str, work: Path) -> dict:
    """The one component of the project template ``template`` built in ``work`` by its own script
    inside the `gmsh` environment, as the geometry stage runs it (geometry.md § 2): femkit's program
    for it, from femkit's zip, handed the values document prep derives for the template's first case —
    each length it reads under `defs.frame`, in its frame's unit — into `geometry.xao`. Returns its
    contract as the stage's check is given it, a `contract` document
    (`femkit/programs/documents.py`)."""
    from femkit.programs import documents
    from femkit.jobs import writing
    from femkit.models import cases, definitions
    from femkit.workflow import identity
    c = ctx()
    project = opened(catalogue.templates(c)[template])
    (part,) = [p for p in project.parts.values() if p.address.kind == "component"]
    (study,) = [p for p in project.parts.values() if p.address.kind == "study"]
    checked = checking.Checking.of(project, c, definitions.defined(project, c, compute=False))
    d = definitions.declared(project, c)
    made, _ = cases.made(checked, study, cases.values(checked, study, definitions.Keeping(c, project, d,
                                                                                           study.address.name)))
    inputs = identity.fed(made[0].case, catalogue.units(c))[documents.INPUTS]
    write_json(work / "values.json", writing.drawn(inputs))
    (work / "geometry.py").write_bytes(project.held_by(part.address)["geometry.py"].data)
    built = inside("gmsh", ["python", *staged("programs/runners/drawing.py", work), "geometry.py",
                            "values.json", "geometry.xao"], work)
    assert built.ok, built.stdout
    return documents.make("contract", dimension=part.data.frame.dimension, groups=dict(part.data.groups),
                          mesh=part.data.outputs.mesh.order if part.data.outputs.mesh else None)


def piece(dimension: int, tag: int, centre: tuple, measure: float = 1.0, faces: list[int] | None = None) -> dict:
    """A piece of a built geometry as its check writes it into `groups.json` (geometry.md § 5): its
    dimension, tag, centre in the plane and measure; a body's with its faces, each by its tag."""
    held = {"dimension": dimension, "tag": tag, "centre": [*centre, 0.0], "measure": measure}
    return {**held, "faces": faces} if faces is not None else held


def built(groups: dict[str, list[dict]], dimension: int = 2) -> dict:
    """A built geometry's `groups` document, as its check writes it (geometry.md § 5): each group of
    ``groups`` with its pieces (`piece`), its dimension theirs."""
    from femkit.programs import documents
    return documents.make(documents.GROUPS, dimension=dimension, unpromised=[], groups={
        name: {"dimension": pieces[0]["dimension"], "pieces": pieces} for name, pieces in groups.items()})


def square_built(bottom_a: bool = False) -> dict:
    """The Laplace square's built geometry as its check writes it, a `groups` document (geometry.md
    § 5): the body `domain` with its four sides as faces — the bottom edge 1, the right 2, the top 3,
    the left 4 — and the groups `left`, `right` and `sides`; with ``bottom_a``, the edge group
    `bottom_a` too, the bottom edge `sides` holds, one piece two groups share (§ 5.1)."""
    edges = {1: (0.5, 0.0), 2: (1.0, 0.5), 3: (0.5, 1.0), 4: (0.0, 0.5)}
    return built({"domain": [piece(2, 1, (0.5, 0.5), faces=[1, 2, 3, 4])], "left": [piece(1, 4, edges[4])],
                  "right": [piece(1, 2, edges[2])], "sides": [piece(1, 1, edges[1]), piece(1, 3, edges[3])],
                  **({"bottom_a": [piece(1, 1, edges[1])]} if bottom_a else {})})


# A unit disk, a script of the test's own written to the hand-over (geometry.md § 2): its radius read
# as `defs.frame.radius`; the body `body`, its circle `rim`.
DISK = """
import sys
import gmsh
import project.definitions as defs
radius = defs.frame.radius
gmsh.initialize()
disk = gmsh.model.occ.addDisk(0, 0, 0, radius, radius)
gmsh.model.occ.synchronize()
rim = [tag for _, tag in gmsh.model.getBoundary([(2, disk)], oriented=False)]
gmsh.model.setPhysicalName(2, gmsh.model.addPhysicalGroup(2, [disk]), "body")
gmsh.model.setPhysicalName(1, gmsh.model.addPhysicalGroup(1, rim), "rim")
gmsh.write(sys.argv[1])
gmsh.finalize()
"""


def drawing(work: Path, script: str, frame: dict, *outputs: str):
    """``script``, a geometry script of the test's own, run in ``work`` inside the `gmsh` environment as
    the geometry stage runs one (geometry.md § 2): by femkit's program for it, from femkit's zip, handed
    a values document whose one set holds ``frame``, each length under `defs.frame`, its arguments
    ``outputs``. Its result."""
    from femkit.programs import documents
    (work / "geometry.py").write_text(script)
    write_json(work / "values.json", documents.make(documents.DEFS, sets=[{"name": None, "defs": {"frame": frame}}]))
    return inside("gmsh", ["python", *staged("programs/runners/drawing.py", work), "geometry.py", "values.json", *outputs],
                  work)


def disk(work: Path) -> dict:
    """The unit disk, `DISK`, built in ``work`` by its script inside the `gmsh` environment, as the
    geometry stage runs a script (geometry.md § 2), into `geometry.xao`. Returns its contract, a
    `contract` document: the body `body`, its circle `rim`."""
    from femkit.programs import documents
    assert drawing(work, DISK, {"radius": 1.0}, "geometry.xao").ok
    return documents.make("contract", dimension=2, groups={"body": 2, "rim": 1}, mesh=None)


def mesh(work: Path, contract: dict, **recipe):
    """Gmsh's meshing of `<work>/geometry.xao`, then the mesh's check (mesh.md § 2): ``recipe``
    — its values as `recipe.json` holds them, `growth` unset and no `sizes` and no `options` unless it
    gives them — for ``contract``'s frame and groups, each program run inside the `gmsh`
    environment. The meshing's result where it failed, else the check's; `mesh.msh` and
    `regions.json` in ``work`` when it meshed, and the check's `checked.json` and, when it passed,
    `outputs.json`."""
    from femkit.programs import documents
    write_json(work / "recipe.json", documents.make(
        "recipe", dimension=contract["dimension"], groups=contract["groups"],
        **{"growth": None, "sizes": {}, "options": {}, **recipe}))
    meshed = inside("gmsh", ["python", *staged("programs/stages/gmsh_mesh.py", work), "recipe.json",
                             "geometry.xao", "mesh.msh", "regions.json"], work)
    if not meshed.ok:
        return meshed
    return inside("gmsh", ["python", *staged("programs/stages/check_mesh.py", work), "recipe.json", "regions.json",
                           "checked.json", "outputs.json", "mesh.msh"], work)



# ------------------------------------------------------------------ runs and jobs (jobs.md §§ 4.2, 5.1, 5.2)

@contextmanager
def inside_folder(folder: Path):
    """The test process's working folder ``folder`` within the block: where a program of a run's
    reads its run from."""
    held = Path.cwd()
    os.chdir(folder)
    try:
        yield folder
    finally:
        os.chdir(held)


def parser_fixtures(engine: str) -> Path:
    """The folder of ``engine``'s parser's fixtures, beside its module as the engine's one loader gives
    it (models.md § 9.1): the measured runs and files its `FIXTURES` name."""
    return Path(shipped("engines")[engine].parser_module.__file__).parent / "fixtures"


def opened_run(folder: Path) -> Path:
    """The next run of the stage folder ``folder``, made, its request and `prepared.json` copied in as
    the opener copies them (jobs.md § 4.1)."""
    from femkit.jobs import runs
    run = runs.next_run(ctx(), folder)
    run.mkdir()
    names = files()
    for copied in (names.name("request"), names.name("prepared")):
        (run / copied).write_bytes((folder / copied).read_bytes())
    return run


def finished_run(folder: Path, given: dict[str, str] | None = None) -> Path:
    """A stage's run that finished, its next run in its stage folder ``folder``: the request and
    `prepared.json` copied in as the opener copies them, what it took recorded as the opener records it —
    each share's source's newest run — each output its request lists left there, with the content
    ``given`` gives it by its name, else its name, before it is hashed; its start record, its end, its
    check's verdict and outputs written through femkit's own models as the run script and its check
    write them — started on another host, so its run's word is not asked — and its `finished.json`
    written by the one reader of "finished" itself, as a run's last act (jobs.md §§ 4, 5.1, 5.2)."""
    from femkit.core import persist
    from femkit.programs import documents
    from femkit.programs.stages import finished
    from femkit.jobs import runs
    run = opened_run(folder)
    req = runs.request_of(ctx(), folder)
    names = files()
    made = finished.of_sets(req.outputs, req.sets)
    for output in made:
        (run / output).parent.mkdir(parents=True, exist_ok=True)
        (run / output).write_text((given or {}).get(output, output))
    now = "2026-01-01T00:00:00+00:00"
    for role, model in (("started", runs.RunStarted(time=now, host="elsewhere")),
                        ("ended", runs.RunEnded.model_validate({"schema": documents.schema(documents.ENDED),
                                                                "status": 0, "time": now, "reason": None}))):
        persist.write_json(run / names.name(role), model.model_dump(mode="json", by_alias=True,
                                                                    exclude_none=role == "started"))
    took = []                      # what it took, as the opener records it: each share's newest run (jobs.md § 2)
    for share in req.shares:
        source = runs.runs(ctx(), (folder / share.folder).resolve())
        if source:
            took.append({"folder": share.folder, "file": share.file, "run": os.path.relpath(source[-1], run),
                         "sha256": persist.sha256(source[-1] / share.file) or "", "named": False, "through": None,
                         "placed": None})
    documents.write(str(run / names.record("shared")), documents.SHARED, documents.make(documents.SHARED, shares=took))
    if req.check:
        documents.write(str(run / names.record("checked")), documents.CHECKED, documents.make(
            documents.CHECKED, passed=True, reason=None, warnings=[]))
        documents.write(str(run / names.record("outputs")), documents.OUTPUTS, documents.make(
            documents.OUTPUTS, files={o: persist.sha256(run / o) for o in made}))
    with inside_folder(run):
        finished.main(["--request", names.name("request"), "--ended", names.name("ended"), "--checked",
                       names.record("checked"), "--outputs", names.record("outputs"), "--writes",
                       names.record("finished")])
    assert (run / names.record("finished")).is_file(), f"{run} did not finish"
    return run


def failed_run(folder: Path, given: dict[str, str] | None = None) -> Path:
    """A stage's run that failed, its next run in its stage folder ``folder``: one written as
    `finished_run` writes it, its end rewritten — exit 1, and no `finished.json` (jobs.md § 5.2, rule
    2: "it ended otherwise")."""
    from femkit.core import persist
    from femkit.programs import documents
    run = finished_run(folder, given)
    names = files()
    (run / names.record("finished")).unlink()
    persist.write_json(run / names.name("ended"), {"schema": documents.schema(documents.ENDED), "status": 1,
                                                    "time": "2026-01-01T00:00:00+00:00", "reason": None})
    return run


def prepared_of(folder: Path) -> dict:
    """What a folder's prepare, or a run's copy of it, records: `prepared.json` (jobs.md § 3)."""
    import json
    return json.loads((folder / files().name("prepared")).read_text())


def job_going(job: Path, process: int | None = None, cold: bool = False, host: str | None = None,
              wall: int | None = None, ago: timedelta = timedelta(0)) -> Path:
    """A start record of the job in ``job``'s folder naming a live process on this host — the test's
    own, or ``process`` — as `job.sh` writes its start record (jobs.md § 4.2), launched with `--cold`
    where ``cold`` says so, ``ago`` before now, under ``wall`` seconds where one is given: the job
    goes; on ``host``, another, it cannot be asked from here (§ 5.4)."""
    from femkit.core import clock, persist, process as processes
    from femkit.jobs import runs
    held = processes.identify(process or os.getpid())
    taken = [n for p in (job.iterdir() if job.is_dir() else ()) if (n := files().number("start", p.name)) is not None]
    file = job / files().numbered("start", max(taken, default=0) + 1)
    persist.write_json(file, runs.RunStarted(time=clock.stamp(datetime.now(timezone.utc) - ago),
                                             host=host or dirs.host(), pid=held.pid, start=held.start,
                                             boot=held.boot, wall=None if wall is None else str(wall),
                                             cold=cold).model_dump(mode="json", exclude_none=True,
                                                                   exclude_defaults=True))
    return file
