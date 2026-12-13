"""An environment's state (envs.md § 2): observed, never stored, by the rules
`femkit/data/states/environment.toml` declares over the facts gathered and named here.

Facts are read from disk, but what the manager lists and names — the environment's prefix, and,
where it names none, a folder in its way — asked once per invocation (envs.md §§ 3.1, 2.1); observing
needs no network.

What femkit's code does to an environment is the table's own `[tasks]`, given each state by its
`[does]` (core.md § 7): `use`, which a program run in it asks — only a state that lists it allows
the environment to be used (`usable`, `allows_use`), and any other is refused with that state's own
next steps — what `env install` does, each where its guard holds over the facts it observes
beside the state: whether it is asked `--clean`, whether the last install can be resumed, and
whether the projects declare a package it lacks — and what `env clean` does. A row of the table
allows a command in a state and says nothing of what it does there.
"""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass, field, replace
from enum import Enum
from pathlib import Path
from typing import Callable, Literal, Sequence

from femkit.config import settings
from femkit.core import eventlog, locks, states, text, view
from femkit.core.errors import Refused, UsageError
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.definitions import catalogue
from femkit.definitions.models import EnvironmentDefinition, ManagerKind, package_name, taken
from femkit.envs import fingerprints, layout, manager

from femkit.core.persist import read_record
from femkit.core.schema import none_of
from femkit.core.sentence import Sentence, lines, say
from femkit.envs.records import ChecksRecord, Manifest
from femkit.envs.requests import ENV_LIST, LogRequest

#: An environment's GPU qualification (envs.md § 6.5): a summary of its device checks' outcomes —
#: none declared, some without one, every one passed, or not — which allows and refuses nothing
#: itself, so no machine of its own (core.md § 7); the environment's machine says what may be done.
Gpu = Literal["none", "not-run", "passed", "failed"]
#: The GPU qualification of an environment whose device checks all passed: what a GPU ask needs
#: (envs.md § 6.5; jobs.md § 3, step 4).
QUALIFIED: Gpu = "passed"


@dataclass(frozen=True)
class OptIn:
    """One opt-in item of an environment's definition — a package, or a step's result — and whether its
    prefix holds it (envs.md § 2.1): read off disk, as the audit finds packages, beside the state, never
    changing it."""

    by: Literal["conda", "pip", "step"]   # what puts it into the prefix: an installer, or the step itself
    name: str                      # a package's name, as its installer records it; a step's words
    reason: str                    # its `opt_in`: why a plain install leaves it out
    present: bool

    @property
    def said(self) -> Sentence:
        """It as a sentence names it, with its reason: a package by its name, as its installer records
        it, a step by its words, each set apart (core.md § 12)."""
        return say("{name} ({reason})", name=self.name, reason=Sentence.plain(self.reason))


def _pip_name(name: str) -> str:
    """A pip package's name as its records are compared: PEP 503's normal form, lower case, each run of
    `-`, `_` and `.` one `-`."""
    return re.sub(r"[-_.]+", "-", name).lower()


#: The endings of a conda package's files: its archive, in either of conda's forms, and its record
#: in the folder a manager kind marks its environments with.
CONDA_FILES = (".conda", ".tar.bz2", ".json")


def conda_name(file: str) -> str:
    """The name of the conda package one of whose files is named ``file``, in lower case: each is
    `<name>-<version>-<build>` and one of `CONDA_FILES` — an archive a lock's URL names, or a record
    in `conda-meta/` (envs.md §§ 3.6, 4.1)."""
    stem = next((file.removesuffix(e) for e in CONDA_FILES if file.endswith(e)), file)
    return stem.rsplit("-", 2)[0].lower()


def conda_held(prefix: Path | None, kind: ManagerKind) -> frozenset[str]:
    """The names of the conda packages ``prefix`` holds, each by its record in the folder the manager
    kind marks its environments with, `conda-meta/` (`conda_name`): what a project's package and an
    opt-in one are read as present by (envs.md §§ 3.6, 3.7); none where there is no prefix. Reads
    names alone: no process, no network."""
    records = prefix / kind.environment if prefix is not None else None
    if records is None or not records.is_dir():
        return frozenset()
    return frozenset(conda_name(f.name) for f in records.glob("*.json"))


def pip_held(prefix: Path | None) -> frozenset[str]:
    """The names of the pip packages ``prefix`` holds, each by its `<name>-<version>.dist-info` in the
    prefix's `site-packages`, in PEP 503's normal form (`_pip_name`): what a project's pip package and
    an opt-in one are read as present by (envs.md §§ 3.6, 3.7); none where there is no prefix. Reads
    names alone: no process, no network."""
    return frozenset(_pip_name(d.name.removesuffix(".dist-info").rsplit("-", 1)[0])
                     for site in (layout.site_packages(prefix) if prefix is not None else ())
                     for d in site.glob("*.dist-info"))


def opt_in_present(prefix: Path | None, env: EnvironmentDefinition, conda: frozenset[str],
                   pip: frozenset[str]) -> tuple[OptIn, ...]:
    """Each opt-in item of ``env``, and whether ``prefix`` holds it (envs.md § 2.1): a conda package by
    its name among ``conda``, the conda packages the prefix holds (`conda_held`); a pip package by its
    name among ``pip``, the pip packages it holds (`pip_held`); a step by the file it `leaves`
    (envs.md § 3.7); none held where there is no prefix. Reads names alone: no process, no
    network."""
    opted = env.packages.opted
    if not env.opted_in:
        return ()
    held = {"conda": lambda name: name.lower() in conda, "pip": lambda name: _pip_name(name) in pip}
    return tuple(OptIn(by, record.name, record.opt_in, held[by](record.name)) for by, record in opted) + \
        tuple(OptIn("step", shlex.join(step.argv), step.opt_in,
                    prefix is not None and next(prefix.glob(step.leaves), None) is not None) for step in env.steps)


def opt_in_said(items: Sequence[OptIn]) -> Sentence:
    """Opt-in items as every sentence names them: each with its reason, `; ` between them — the one
    way, for a plan's note of what a build leaves out and for what a prefix lacks (envs.md § 3.7)."""
    return lines((o.said for o in items), "; ")


@dataclass(frozen=True)
class EnvFacts:
    name: str
    managed: str          # its name with the manager, by which its prefix is asked (envs.md § 3.1)
    prefix: Path | None   # as the manager lists it, naming it so (envs.md § 3.1); none where it lists none
    locked: bool
    prefix_kind: Literal["absent", "directory", "environment"]   # what is at that prefix: nothing, a folder, an environment
    manifest: Manifest | None
    install_fingerprint: str | None   # none: no manifest and no manager named to say what would build it
    checks: ChecksRecord | None
    check_fingerprint: str
    declared_checks: frozenset[str]
    device_checks: frozenset[str]
    orphan: Path | None = None  # where it lists none: a folder of its name where the manager keeps environments
    conda: frozenset[str] = frozenset()   # the names of the conda packages its prefix holds (`conda_held`)
    pip: frozenset[str] = frozenset()     # the names of the pip packages its prefix holds (`pip_held`)
    clean: bool = False        # `env install`'s: it is asked to discard the saved lock (`--clean`)
    resumable: bool = False    # `env install`'s: the last install had the current fingerprint and did not end done
    lacking: bool = False      # `env install`'s: the projects declare a package for it its prefix does not hold
    opt_in_present: tuple[OptIn, ...] = ()   # each opt-in item of its definition, and whether its prefix holds it
    anew: bool = False         # `env install`'s: a task it does makes the prefix anew (`Machine.makes_anew`)
    with_dev_tools: bool = False   # `env install`'s: it is asked to take its opt-in test tooling (`--with-dev-tools`)

    @property
    def opt_in_absent(self) -> list[OptIn]:
        """Each opt-in item its prefix does not hold (envs.md § 3.7): a choice, never a defect."""
        return [o for o in self.opt_in_present if not o.present]

    @property
    def opt_in_lacking(self) -> Sentence | None:
        """What an installed environment's prefix lacks of its opt-in items, each named with its reason
        (envs.md §§ 3.7, 7): the one sentence `env list` and `doctor` say it in; None where it lacks
        none, or where it is not installed, which its state says."""
        absent = self.opt_in_absent
        if not absent or self.prefix_kind != "environment":
            return None
        return say("{name} lacks {n} of its {tools}: {items}", name=self.name, n=say(str(len(absent))),
                   tools=say(text.count(len(self.opt_in_present), "developer tool")), items=opt_in_said(absent))

    @property
    def opt_in_missing(self) -> list[OptIn]:
        """Each opt-in item missing from the prefix the install leaves (envs.md § 3.7): every one
        where it makes the prefix anew, else each its prefix does not hold."""
        return list(self.opt_in_present) if self.anew else self.opt_in_absent

    @property
    def current_checks(self) -> ChecksRecord | None:
        """The check results, when they are for the current check fingerprint and cover every check
        without device = true — the ones a plain validate runs (envs.md § 6.5)."""
        record = self.checks
        if record is None or record.check_fingerprint != self.check_fingerprint:
            return None
        if not self.declared_checks - self.device_checks <= {o.id for o in record.outcomes}:
            return None
        return record

    @property
    def cpu_failed(self) -> bool:
        record = self.current_checks
        return bool(record) and any(o.outcome != "passed" for o in record.outcomes
                                    if o.id in self.declared_checks - self.device_checks)

    @property
    def gpu(self) -> Gpu | None:
        """GPU qualification (envs.md § 6.5): none, not-run, passed, failed; None while unchecked."""
        record = self.current_checks
        if record is None:
            return None
        if not self.device_checks:
            return "none"
        device = [o for o in record.outcomes if o.id in self.device_checks]
        if len(device) < len(self.device_checks):
            return "not-run"
        return QUALIFIED if all(o.outcome == "passed" for o in device) else "failed"


#: What femkit's code does to an environment, by the names its table's `[tasks]` gives them (envs.md
#: § 2.2): a program run in it, `use`; what `env install` does — validate it, deliver into it the
#: packages the projects declare that it lacks, resume its install,
#: build it from nothing or an old build, after an install that cannot resume, or anew over a working
#: one, and discard its saved lock first; and what `env clean` does, remove its prefix.
USE = "use"
VALIDATE, RESUME, BUILD, RESTART, REBUILD, DISCARD = "validate", "resume", "build", "restart", "rebuild", "discard"
#: What `env install` does to an installed environment the projects declare a package for that it
#: lacks: deliver it into the prefix as it stands (envs.md §§ 2.2, 4.1).
DELIVER = "deliver"
#: What `env install --with-dev-tools` does to an environment whose definition declares opt-in records:
#: take its opt-in test tooling (envs.md §§ 2.2, 3.7).
DEV_TOOLS = "dev-tools"
REMOVE = "remove"
#: The action of a state that validates the environment's GPU checks (envs.md §§ 2.2, 6.5): what a
#: prepare offers for an environment a record lists not GPU-qualified (jobs.md § 3, step 4).
VALIDATE_GPU = "validate --gpu"
#: The action of a state that installs the environment: what an install a step of which the system
#: killed offers again, for the state it left (envs.md § 7.3).
INSTALL = "install"

BINDING = states.Binding("environment", {
    "locked": lambda f: f.locked,
    "listed": lambda f: f.prefix is not None,
    "orphan": lambda f: f.orphan is not None,
    "folder": lambda f: f.prefix_kind != "absent",
    "environment": lambda f: f.prefix_kind == "environment",
    "manifest": lambda f: f.manifest is not None,
    "built_as_now": lambda f: f.manifest is not None and f.manifest.install_fingerprint == f.install_fingerprint,
    "checked": lambda f: f.current_checks is not None,
    "cpu_failed": lambda f: f.cpu_failed,
    "clean": lambda f: f.clean,
    "resumable": lambda f: f.resumable,
    "lacking": lambda f: f.lacking,
    "with_dev_tools": lambda f: f.with_dev_tools,
    "opt_in_missing": lambda f: bool(f.opt_in_missing),
}, values={"name": lambda f: f.name,   # and each folder its remedy names, as a shell line names it
            "prefix": lambda f: shlex.quote(str(f.prefix)) if f.prefix else None,
            "orphan": lambda f: shlex.quote(str(f.orphan)) if f.orphan else None,
            # and what a task's sentence names (environment.toml's `[tasks]`)
            "managed": lambda f: f.managed,
            "folder": lambda f: f.prefix,
            "checks": lambda f: say(text.count(len(f.declared_checks - f.device_checks), "CPU check"))},
   reads=frozenset({"busy", "absent", "failing", "ready"}),   # read by envs, jobs and server
   acts=frozenset({"clean", INSTALL, "install --clean", "validate", VALIDATE_GPU}),
   tasks=frozenset({USE, VALIDATE, DELIVER, RESUME, BUILD, RESTART, REBUILD, DISCARD, DEV_TOOLS, REMOVE}))


def machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/environment.toml` declares, bound to these facts (envs.md § 2)."""
    return catalogue.machine(ctx, BINDING)


def require(ctx: Context, f: EnvFacts, state: Enum, action: str) -> None:
    """Refused before anything starts where ``state`` does not allow the environment of ``f`` the
    action ``action``, by its name in the table: by the lock's `Busy`, naming its holder and what
    ends its hold (core.md § 5), while another command holds the environment (`busy`); by the
    table's refusal, with what the state allows, otherwise (envs.md § 2.2). What is done where it
    is allowed is the table's tasks (`machine(ctx).does`), never its row (core.md § 7)."""
    m, name = machine(ctx), f.name
    if state is m.states.busy:
        locks.require_free(layout.subject(name))
    m.require(state, action, f, name)


def alone(name: str) -> None:
    """Refused, by the lock's `Busy` naming its holder and what ends its hold (core.md § 5), while
    another process holds the environment ``name`` at all — a program using it, as a running web
    server uses `web`, holds it shared: what a command needs before it plans a task that changes the
    environment (envs.md § 2.1)."""
    locks.require_free(layout.subject(name))


def allows_use(ctx: Context, state: Enum) -> bool:
    """Whether ``state`` allows a program to run in the environment: its table lists `use` there
    (envs.md § 2.2) — a task no fact guards, so a state another machine's record lists is read as
    one observed here."""
    return USE in machine(ctx).done.get(state.value, ())


@dataclass(frozen=True)
class _Named:
    """An environment known by its name alone — one another machine's record lists: what its next
    steps' requests take of it; no folder of it is known here."""

    name: str
    managed: str | None = None
    prefix: Path | None = None
    orphan: Path | None = None
    declared_checks: frozenset[str] = frozenset()
    device_checks: frozenset[str] = frozenset()


def steps(ctx: Context, name: str, state: Enum, where: view.OtherMachine | None = None) -> tuple[view.Action, ...]:
    """What ``state`` allows the environment ``name``, as its table gives each step (envs.md § 2.2)
    — for the machine ``where``, where it is another's record that lists it in that state, as
    `view.at` takes each step there."""
    return tuple(view.at(a, where) for a in machine(ctx).next(state, _Named(name)))


def step(ctx: Context, name: str, state: Enum, action: str,
         where: view.OtherMachine | None = None) -> tuple[view.Action, ...]:
    """The one step the row ``action`` of ``state`` is for the environment ``name``, as its table
    gives it (envs.md § 2.2) — for the machine ``where``, as `steps` takes it; none where the state
    allows no such action."""
    allowed = machine(ctx).allowed(state).get(action)
    found = allowed.next(_Named(name)) if allowed is not None else None
    return (view.at(found, where),) if found is not None else ()


def usable(ctx: Context, name: str, by: str) -> EnvFacts:
    """The facts of the environment ``name``, which ``by`` — a program, as a refusal says it — is to
    run in; refused where its state does not allow its use (envs.md § 2.2): while another command
    holds it, by the lock's `Busy`, naming what holds it and what ends its hold (core.md § 5);
    otherwise `Refused` · `not-allowed`, about the environment, with that state's own next steps."""
    f, state = observe(ctx, name)
    if allows_use(ctx, state):
        return f
    m = machine(ctx)
    if state is m.states.busy:
        locks.require_free(layout.subject(name))
    raise Refused(say("{by} runs in {name}, which is {state}", by=say(by), name=name, state=state.value),
                  m.next(state, f), code="not-allowed", subject=name)


@dataclass(frozen=True)
class DeclaredPackages:
    """What the projects under the projects root declare in their one list of packages (models.md
    § 2; envs.md § 3.6): each conda package as a project writes it, each pip package as its entry
    names it, and a note at each project file whose list could not be read — it adds none. Which
    environments take them is the run layer's table's (`taking`)."""

    packages: list[str] = field(default_factory=list)
    pip: list[str] = field(default_factory=list)
    notes: list[Issue] = field(default_factory=list)


#: What gives, for a context, what the projects under the projects root declare (envs.md
#: § 3.6): the projects lie above this domain, so femkit's start hands it here (api.md § 6), as it
#: hands the door the part schemas.
_DECLARED: list[Callable[[Context], DeclaredPackages]] = []


def provide(declared: Callable[[Context], DeclaredPackages]) -> None:
    """``declared`` gives, for a context, what the projects under the projects root declare
    (envs.md § 3.6); providing it again replaces it."""
    _DECLARED[:] = [declared]


def projects(ctx: Context) -> DeclaredPackages:
    """What the projects under the projects root declare — each package once, in order — read once
    per invocation (envs.md § 3.6): what an environment that takes them is installed with beside its
    own, and delivered into as it stands (envs.md §§ 2.2, 4.1).
    Observing an environment never reads it: no package a project declares changes an environment's
    state (envs.md § 2.1)."""
    if not _DECLARED:
        raise RuntimeError("no one has handed the envs domain what the projects declare: femkit's start does "
                           "(registry.operations)")
    return ctx.cached("projects' packages", lambda: _once(_DECLARED[0](ctx)))


def _once(declared: DeclaredPackages) -> DeclaredPackages:
    return DeclaredPackages(packages=list(dict.fromkeys(sorted(declared.packages))),
                            pip=list(dict.fromkeys(sorted(declared.pip))), notes=declared.notes)


def taking(ctx: Context, name: str) -> bool:
    """Whether the environment ``name`` takes the packages the projects list: one the run layer's table
    runs a script of the person's in — the tool of a stage kind that brings a part — `engine` each
    engine's environment, never a GPU environment (models.md § 2; jobs.md § 1.3)."""
    return name in catalogue.scripts_run_in(ctx)


def default_environments(ctx: Context) -> list[str]:
    """What `env install` with `all`, and `env bootstrap`, install (envs.md § 3.1)."""
    return sorted(n for n, e in catalogue.environments(ctx).items() if e.default)


@dataclass(frozen=True)
class Tools:
    """An environment's developer tools as their machine observes them (`developer_tools.toml`):
    the environment, and whether its prefix — or the prefix the install being planned leaves —
    lacks one of them (envs.md § 3.7)."""

    name: str
    opt_in_missing: bool


#: Its one fact by the name the environment's table gives it (`environment.toml`, `opt_in_missing`).
TOOLS = states.Binding("developer_tools", {"opt_in_missing": lambda t: t.opt_in_missing},
                       values={"name": lambda t: t.name})


def tools_steps(ctx: Context, name: str, opt_in_missing: bool) -> tuple[view.Action, ...]:
    """What the state of the environment ``name``'s developer tools allows, by their table's row
    (`developer_tools.toml`; api.md § 2.3): the install that adds them while one is missing
    (``opt_in_missing``), nothing otherwise — the one source of that step, for `env list`, `doctor`
    and `env install`."""
    m = catalogue.machine(ctx, TOOLS)
    tools = Tools(name, opt_in_missing)
    return m.next(m.observe(tools), tools)


def definition(ctx: Context, name: str) -> EnvironmentDefinition:
    """The environment ``name`` as femkit declares it — femkit's own set, which its install
    fingerprint covers (envs.md § 6.1); refused, naming the environments, for a name femkit has none
    of."""
    envs = catalogue.environments(ctx)
    if name not in envs:
        raise UsageError(none_of(name, LogRequest, "name", ctx), (view.command(ENV_LIST),), code="no-such-environment",
                         subject=name)
    return envs[name]


def added(ctx: Context, name: str) -> list[str]:
    """The conda packages the projects under the projects root list that ``name`` is installed with
    beside its own (envs.md §§ 3.6, 4.3): none for an environment that takes no project's packages,
    and only new ones — none femkit's recipe declares or pins for it, under any version, since what
    goes into it is the recipe's alone (envs.md § 5; models.md § 2)."""
    return taken(projects(ctx).packages, definition(ctx, name).held) if taking(ctx, name) else []


def added_pip(ctx: Context, name: str) -> list[str]:
    """The pip packages the projects under the projects root list that ``name`` takes, by its own pip
    after the manager's solve (envs.md § 3.6): none for an environment that takes no project's
    packages, and none its recipe holds (models.md § 2)."""
    return taken(projects(ctx).pip, definition(ctx, name).held) if taking(ctx, name) else []


def lacking(ctx: Context, f: EnvFacts) -> list[str]:
    """The packages the projects declare for the environment of ``f`` that its prefix does not hold,
    read off disk by their names — a conda package by its record in `conda-meta/`, a pip package by its
    `*.dist-info` (`EnvFacts.conda`, `EnvFacts.pip`; envs.md § 3.6): where there is one, `env install`
    delivers every package the projects declare into it as it stands (envs.md §§ 2.2, 4.1)."""
    return [p for p in added(ctx, f.name) if package_name(p).lower() not in f.conda] + \
        [p for p in added_pip(ctx, f.name) if _pip_name(package_name(p)) not in f.pip]


def delivering(ctx: Context, f: EnvFacts, state: Enum) -> list[str]:
    """The packages the projects declare for the environment of ``f`` that it lacks, where its
    state's tasks deliver into it as it stands (`lacking`; envs.md §§ 2.2, 4.1); none elsewhere — an
    environment not made yet takes them with its create."""
    if f.manifest is None or DELIVER not in machine(ctx).does(state, replace(f, lacking=True)):
        return []
    return lacking(ctx, f)


def to_deliver(ctx: Context, f: EnvFacts, state: Enum, packages: list[str]) -> Issue | None:
    """That the environment of ``f`` lacks ``packages`` the projects declare for it, with its state's
    step that delivers them, `env install` (envs.md § 7); none where it lacks none."""
    if not packages:
        return None
    return Issue(severity="warning", code="packages-to-deliver", subject=f.name,
                 sentence=say("{name} lacks packages your projects add: {packages}; `env install` adds them",
                              name=f.name, packages=packages),
                 next=step(ctx, f.name, state, INSTALL))


def orphaned(ctx: Context, f: EnvFacts, state: Enum) -> Issue | None:
    """A folder of the environment's name where the manager keeps environments, which it does not
    list as one, said with that folder and its state's own steps (envs.md § 2): femkit never makes
    an environment over it; none where there is none."""
    if f.orphan is None:
        return None
    return Issue(severity="warning", code="orphan", subject=f.name, file=str(f.orphan),
                 sentence=say("{folder} is in the way of {name}: a folder of its name that the package manager does "
                              "not list as an environment; remove it or move it aside", folder=Path(f.orphan),
                              name=f.name),
                 next=machine(ctx).next(state, f))


def install_fingerprint(ctx: Context, name: str, manager_kind: str | None) -> str | None:
    """What an install of ``name`` by a ``manager_kind`` manager is fingerprinted as; None
    without a manager kind."""
    if manager_kind is None:
        return None
    return fingerprints.install(definition(ctx, name), catalogue.control(ctx),
                                settings.load(ctx).config.build.cuda_architectures, manager_kind)


def _built_by(manifest: Manifest | None, ctx: Context) -> str | None:
    """The manager kind an environment's fingerprint is read with: the one its manifest says built
    it — so another manager named now leaves it as built — else the one the invocation names, which
    would build it (envs.md § 6.1)."""
    return manifest.manager_kind if manifest is not None else manager.named_kind(ctx)


def facts(ctx: Context, name: str) -> EnvFacts:
    """What is observed of the environment ``name``: its prefix as the manager lists it under the
    environment's name (envs.md § 3.1), refused while no manager is named; its lock as another process
    holds it — this process's own hold reads as free (core.md § 5)."""
    env = definition(ctx, name)
    m, managed = manager.resolve(ctx), catalogue.managed(ctx, name)
    where = m.prefix(managed)
    kind = "absent" if where is None or not where.exists() else \
        "environment" if manager.made(where, catalogue.managers(ctx)) else "directory"
    manifest = read_record(layout.manifest_file(where), Manifest).value if where is not None else None
    made = where if kind == "environment" else None
    conda, pip = conda_held(made, m.kind), pip_held(made)
    return EnvFacts(
        name=name,
        managed=managed,
        prefix=where,
        locked=locks.is_held(layout.subject(name)),
        prefix_kind=kind,
        orphan=m.orphan(managed) if where is None else None,
        manifest=manifest,
        install_fingerprint=install_fingerprint(ctx, name, _built_by(manifest, ctx)),
        checks=read_record(layout.checks_file(where), ChecksRecord).value if where is not None else None,
        check_fingerprint=fingerprints.check(env, catalogue.programs(ctx)),
        declared_checks=frozenset(c.id for c in env.checks),
        device_checks=frozenset(c.id for c in env.checks if c.device),
        conda=conda,
        pip=pip,
        opt_in_present=opt_in_present(made, env, conda, pip),
    )


def operations_of(name: str) -> list[Path]:
    """Every command run on the environment ``name``, by its event log, oldest first: what `env log`
    reads the last of."""
    root = layout.operations_dir(name)
    return sorted(root.glob(f"*/{eventlog.FILE}")) if root.exists() else []


def observe(ctx: Context, name: str) -> tuple[EnvFacts, Enum]:
    """The environment's facts, and its state by the machine's rules."""
    f = facts(ctx, name)
    return f, machine(ctx).observe(f)


def gpu(ctx: Context, f: EnvFacts, state: Enum) -> Gpu | None:
    """The GPU qualification an environment reports: only while it is `failing` or `ready` (envs.md § 2.1)."""
    m = machine(ctx)
    return f.gpu if state in (m.states.failing, m.states.ready) else None


def sentences(ctx: Context, name: str, does: Sequence[str]) -> list[str]:
    """What install does to the environment ``name``: each of its tasks ``does`` in its table's sentence
    (`Machine.said`; envs.md § 2.2) — what heads its part of the plan, its row of the outcome and
    `env bootstrap`'s step for it."""
    m, f = machine(ctx), observe(ctx, name)[0]
    return [str(m.said(t, f)) for t in does]
