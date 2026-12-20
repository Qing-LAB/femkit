"""The install step machine (envs.md § 4).

`TASKS` maps each task `env install` does — as the environment's table gives its state the tasks
(envs.md § 2.2) — to the one function that builds its steps, and `planned` composes them; `plan_steps`
lists every step of a build with its command; `STEP_KINDS` runs one step of each kind. The CMake
framework options are femkit's own (envs.md § 3.4: not declarable).
"""

from __future__ import annotations

import shlex
import signal
import tarfile
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path, PurePosixPath
from datetime import datetime
from typing import Callable, Mapping, Sequence

from femkit.config import settings
from femkit.core import clock, paths, persist, process, text
from femkit.core.errors import Refused
from femkit.core.eventlog import StepOutcome
from femkit.core.issues import Issue
from femkit.core.operations import Context, Step
from femkit.core.persist import atomic_write_text, write_json
from femkit.core.schema import parsed, render
from femkit.core.sentence import Sentence, command_words, count, in_file, say
from femkit.definitions import catalogue
from femkit.definitions.models import FRAMEWORK_OPTIONS, Build, EnvironmentDefinition
from femkit.definitions.models import OptInStep
from femkit.definitions.programs import Program
from femkit.programs.outputs import VersionReader, last_line
from femkit.programs import audit
from femkit.envs import layout, toolchain
from femkit.envs import state as states_of
from femkit.envs.inside import Inside, reported
from femkit.envs.manager import Manager, resolve
from femkit.envs.records import Manifest

Say = Callable[[str], None]  # hears what a step reports while it runs
#: Each kind of install step, by the id its steps carry; a source's or a build's own step is
#: `<kind>:<its id>` (envs.md § 4.1), and `STEP_KINDS` runs each. A step that runs one of femkit's
#: programs, or is held to one's time limit, is named as that program is in programs.toml (envs.md
#: § 5): the toolchain's proof and the audit, each run inside the prefix, and the download of a
#: source's archive, femkit's own, in no environment, declared there for its time limit alone.
DISCARD_LOCK, REMOVE, CREATE, DELIVER, LOCK, FORBID = "discard-lock", "remove", "create", "deliver", "lock", "forbid"
#: The step that delivers the pip packages the projects list, by the environment's own pip, after the
#: manager's solve, as the opt-in pip packages are (envs.md § 3.6).
DELIVER_PIP = "deliver-pip"
TOOLCHAIN, FETCH, UNPACK, CONFIGURE, COMPILE, INSTALL = "toolchain", "fetch", "unpack", "configure", "compile", "install"
AUDIT, MANIFEST = "audit", "manifest"
#: The validate a task ends with: its own operation, shown under its step (envs.md § 4.1).
VALIDATE = "validate"
#: femkit's other programs an install runs inside the prefix, by their names in programs.toml
#: (envs.md § 5): the environment's own pip, which installs its opt-in pip packages, and its own
#: version command, which the `manifest` step runs.
PIP, VERSION = "pip", "version"

COMPILER_KEYS = ("CMAKE_C_COMPILER", "CMAKE_CXX_COMPILER", "CMAKE_Fortran_COMPILER", "CMAKE_CUDA_COMPILER",
                 "CMAKE_CUDA_HOST_COMPILER")


@dataclass(frozen=True)
class Installing:
    """Everything a step of one environment's install reads."""

    name: str
    managed: str                              # its name with the manager, by which every command names it (envs.md § 3.1)
    env: EnvironmentDefinition
    read_version: VersionReader               # how its version command's output is read: by the adapter of the engine
                                              # the run layer's table runs in it, where it registers one, else the last
                                              # line, as for a tool's (§ 3.2)
    prefix: Path | None                       # as the manager lists it (envs.md § 3.1); none before its create
    manager: Manager
    channels: list[str]
    python_minor: str
    cuda_architectures: list[str] | None
    jobs: int
    install_fingerprint: str
    programs: Mapping[str, Program]           # femkit's programs an install runs, as programs.toml has them (§ 5)
    now: Callable[[], datetime] = clock.now   # the invocation's clock (core.md § 6): what the manifest is stamped with
    projects: list[str] = field(default_factory=list)   # the packages the projects declare, beside its own (envs.md § 4.3)
    projects_pip: list[str] = field(default_factory=list)   # the pip packages they declare, by its own pip (§ 3.6)
    settings: dict[str, list[str]] | None = None        # the person's settings its commands set aside, each with where
                                                        # the manager read it; none where they cannot be read (§ 5)
    step_variables: Mapping[str, str] = field(default_factory=dict)   # what every step inside the prefix runs with,
                                                        # `{prefix}` its prefix: process.toml's (envs.md § 5)

    @property
    def at(self) -> Path:
        """Its prefix: as the manager lists it, or — in a plan made before the environment exists —
        `<prefix of femkit-NAME>`, which each step that needs it runs with the listed one in place
        of (`rendered`, envs.md § 4.1)."""
        return self.prefix if self.prefix is not None else layout.unmade(self.managed)

    @property
    def inside(self) -> Inside:
        """The environment, entered through the one door (envs.md § 5): every step that runs in it."""
        return Inside(self.name, self.managed, self.prefix, self.manager)

    def in_prefix(self) -> dict[str, str]:
        """What a step run inside the prefix is handed beyond the start (envs.md § 5): process.toml's
        step variables, each a folder inside the prefix the manager lists now, made where it is not
        there — its temporary folder — so removing the environment removes them."""
        out = {k: render(v, {"prefix": str(self.prefix)}) for k, v in self.step_variables.items()}
        for folder in out.values():
            persist.make_folder(Path(folder))
        return out

    def source_dir(self, source_id: str) -> Path:
        return layout.source_dir(self.at, self.env, source_id)

    def build_dir(self, build_id: str) -> Path:
        return layout.build_dir(self.at, build_id)

    @property
    def lock(self) -> Path:
        return layout.lock_file(self.name, self.install_fingerprint)


def read_version(ctx: Context, name: str) -> VersionReader:
    """How the environment ``name``'s version command's output is read (envs.md § 3.2): by the version
    reader of the engine the run layer's table runs in it, as its adapter, loaded with the engine,
    registers it — the last line where it registers none, and for a tool's environment."""
    engine = catalogue.tools(ctx).engine_of(name)
    return catalogue.engines(ctx)[engine].read_version if engine is not None else last_line


def target(ctx: Context, name: str) -> Installing:
    """An install of ``name`` by the manager the invocation names, fingerprinted as that manager
    builds it — what its manifest records — at the prefix the manager lists for it now (envs.md § 3.1)."""
    control = catalogue.control(ctx)
    config = settings.load(ctx).config
    m = resolve(ctx)
    managed = catalogue.managed(ctx, name)
    where = m.prefix(managed)
    found = m.settings()
    return Installing(
        name=name, managed=managed, env=states_of.definition(ctx, name), read_version=read_version(ctx, name),
        prefix=where, manager=m,
        channels=control.channels, python_minor=control.python_minor,
        cuda_architectures=config.build.cuda_architectures, jobs=settings.build_jobs(config),
        install_fingerprint=states_of.install_fingerprint(ctx, name, m.kind_name), programs=catalogue.programs(ctx),
        now=ctx.now, projects=states_of.added(ctx, name), projects_pip=states_of.added_pip(ctx, name),
        settings=found.neutralised if found.read else None, step_variables=catalogue.process(ctx).step_variables,
    )


def refuse_settings(t: Installing) -> None:
    """Refused before any create or delivery, while a setting of the person's that nothing the
    manager's commands carry sets aside is set so (envs.md § 5): each named, with the file the
    manager read it from and what to change there."""
    refused = t.manager.settings().refused
    if not refused:
        return
    issues = [Issue(severity="error", code="setting-refused", subject=r.source, file=r.source,
                    sentence=say("your setting {key} ({value}), in {file}: {change}", key=r.key, value=in_file(r.value),
                                 file=Path(r.source), change=Sentence.plain(r.change)))
              for r in refused]
    raise Refused(say("{name} is not installed: your settings would change what goes into it: {settings}",
                      name=t.managed, settings=[say("{key} in {file}", key=r.key, file=Path(r.source)) for r in refused]),
                  code="setting-refused", subject=refused[0].source, issues=issues)


# ------------------------------------------------------------------ CMake

def cmake_options(t: Installing, build: Build) -> list[tuple[str, str, str]]:
    """(key, type, value): the framework's options, then the declared ones (envs.md § 3.4)."""
    p = str(t.at)
    framework = {"prefix": p, "rpath": ";".join(str(t.at / r) for r in build.rpath),
                 "cuda_architectures": ";".join(t.cuda_architectures or [])}
    options = [(k, o.type, render(o.value, framework)) for k, o in FRAMEWORK_OPTIONS.items()
               if o is not None and (build.cuda_architectures or not o.cuda)]
    values = {"prefix": p}
    values.update({f"source:{s.id}": str(t.source_dir(s.id)) for s in t.env.sources})
    values.update({f"build:{b.id}": str(t.build_dir(b.id)) for b in t.env.builds})
    for key, value in build.options.items():
        if isinstance(value, bool):
            options.append((key, "BOOL", "ON" if value else "OFF"))
        else:
            options.append((key, "STRING", render(str(value), values)))
    return options


def configure_argv(t: Installing, build: Build) -> list[str]:
    defs = [f"-D{k}:{kind}={v}" for k, kind, v in cmake_options(t, build)]
    # No generator is named: each project builds with CMake's own default, as it builds itself (ADR 0007).
    return ["cmake", "-S", str(t.source_dir(build.source)), "-B", str(t.build_dir(build.id)), *defs]


def _text(file: Path) -> str | None:
    """What a build tool or a step's command wrote, as text — any byte that is not UTF-8
    replaced, never refused; None when the file is not there."""
    held = persist.read_bytes(file)
    return None if held is None else held.decode("utf-8", errors="replace")


def _cache(build_dir: Path) -> dict[str, str] | None:
    """The entries of a build's CMakeCache.txt; None when configure wrote none."""
    written = _text(build_dir / "CMakeCache.txt")
    if written is None:
        return None
    out = {}
    for line in written.splitlines():
        if line and not line.startswith(("#", "//")) and ":" in line and "=" in line:
            key, _, rest = line.partition(":")
            out[key] = rest.partition("=")[2]
    return out


# ------------------------------------------------------------------ the plan

def _order_builds(builds: list[Build]) -> list[Build]:
    """Each build after those its `after` names, otherwise as declared."""
    done: list[Build] = []
    pending = list(builds)
    while pending:
        ready = [b for b in pending if all(a in {d.id for d in done} for a in b.after)]
        if not ready:  # loading refuses this (definitions.md § 2.2); never loop on it
            raise ValueError(f"builds waiting on builds this environment does not have: "
                             f"{', '.join(f'{b.id} after {b.after}' for b in pending)}")
        done += ready
        pending = [b for b in pending if b not in ready]
    return done


def remove_step(t: Installing, describe: str) -> Step:
    """The step that removes the environment ``t`` with the manager's own `remove`, saying ``describe``,
    the `remove` task's sentence (envs.md § 2.2): a build's first where there is a prefix, and `env
    clean`'s one step (envs.md §§ 4.1, 7)."""
    return Step(id=REMOVE, describe=describe, argv=tuple(t.manager.remove(t.managed, t.channels)))


def plan_steps(t: Installing, *, remove_first: str | None = None, discard_lock: bool = False) -> list[Step]:
    """Every step of a build of ``t`` from its create to its manifest: its prefix removed first where
    ``remove_first`` gives the removal's words, created from its saved lock unless that is discarded
    (envs.md § 4.1)."""
    m, p = t.manager, t.at
    steps: list[Step] = [remove_step(t, remove_first)] if remove_first is not None else []
    from_lock = t.lock.exists() and not discard_lock
    if from_lock:
        create = m.create_from_lock(t.managed, t.lock, t.channels)
        how = "from the saved package list"
    else:
        # every environment that holds Python holds the minor control.txt names: femkit's own programs
        # run in an engine's prefix and in the mesh step's alike. One that takes the control
        # environment's packages has that line already; a tool that provides no Python gets none
        # (definitions.md § 3; envs.md § 3.6). The install fingerprint holds both facts (envs.md § 6.1); the
        # packages the projects declare are solved with its own, outside it (envs.md § 3.6).
        python = [f"python={t.python_minor}"] if t.env.holds_python and not t.env.control_packages else []
        create = m.create(t.managed, t.channels, [*t.env.packages.solved, *t.projects, *python])
        how = "from femkit's package list"
    steps.append(Step(id=CREATE, describe=f"create {t.managed} with the package manager, {how}",
                      argv=tuple(create)))
    if from_lock and t.projects:      # a lock saved before a project declared a package may lack it
        steps.append(_deliver(t, t.projects))
    steps.append(_lock(t))
    steps.append(Step(id=FORBID, describe="check the package list holds no forbidden package"
                                          + (f": {', '.join(t.env.packages.forbid)}" if t.env.packages.forbid else "")))
    if t.env.proven_toolchain:  # before any source is fetched (envs.md § 4.1)
        steps.append(Step(id=TOOLCHAIN, describe=toolchain.describe(t.env.proven_toolchain)))
    for s in t.env.sources:
        steps.append(Step(id=f"{FETCH}:{s.id}", describe=f"download {s.id} {s.release} and verify its SHA-256"))
    for s in sorted(t.env.sources, key=lambda s: len(PurePosixPath(s.into).parts)):
        steps.append(Step(id=f"{UNPACK}:{s.id}", describe=f"unpack {s.id} into {text.path(t.source_dir(s.id))}"))
    inside = t.inside
    for b in _order_builds(t.env.builds):
        steps.append(Step(id=f"{CONFIGURE}:{b.id}", describe=f"configure {b.id}",
                          argv=tuple(inside.argv(configure_argv(t, b)))))
        steps.append(Step(id=f"{COMPILE}:{b.id}", describe=f"compile {b.id} with {count(t.jobs, 'job')}",
                          argv=tuple(inside.argv(["cmake", "--build", str(t.build_dir(b.id)), "--parallel", str(t.jobs)]))))
        steps.append(Step(id=f"{INSTALL}:{b.id}", describe=f"install {b.id} into {text.path(p)}",
                          argv=tuple(inside.argv(["cmake", "--install", str(t.build_dir(b.id))]))))
    proven = t.env.proven_toolchain
    found = (inside.program(t.programs[AUDIT], *audit.arguments(
        t.env.provides.modules, list(proven.compilers.values()) if proven else []))
        if t.env.provides.modules or proven else None)      # nothing for Python to find: no command
    steps.append(Step(id=AUDIT, describe="check every program and module it provides is inside it",
                      argv=tuple(found) if found else None))
    if t.projects_pip:           # after the manager's solve, never in its lock or fingerprint (envs.md § 3.6)
        steps.append(_deliver_pip(t, t.projects_pip))
    steps.append(_manifest())
    return steps


def _manifest() -> Step:
    """The commit point of a build or a delivery (envs.md § 4.1)."""
    return Step(id=MANIFEST, describe="probe the version and write the manifest")


def _deliver(t: Installing, packages: list[str]) -> Step:
    """The step that installs ``packages``, the projects', into the prefix as it stands (envs.md § 4.1)."""
    return Step(id=DELIVER, describe=f"install the packages your projects add into {t.managed}: "
                                     f"{' '.join(packages)}",
                argv=tuple(t.manager.install(t.managed, t.channels, packages)))


def _deliver_pip(t: Installing, packages: list[str]) -> Step:
    """The step that installs ``packages``, the projects' pip packages, by the environment's own pip in
    pip's isolated mode, inside its prefix (`programs.toml`'s `pip`; envs.md § 3.6)."""
    return Step(id=DELIVER_PIP, describe=f"install the pip packages your projects add into {t.managed} with its own "
                                         f"pip: {' '.join(packages)}",
                argv=tuple(t.inside.program(t.programs[PIP], *packages)))


def _lock(t: Installing) -> Step:
    return Step(id=LOCK, describe=f"save the exact package list to {text.path(t.lock)}",
                argv=tuple(t.manager.export_lock(t.managed)))


def deliver_steps(t: Installing) -> list[Step]:
    """What delivers into an installed environment, as it stands, the packages the projects declare,
    where its prefix lacks one (`states_of.lacking`; envs.md §§ 2.2, 4.1): every one of them handed to
    the manager's own `install`, which keeps each package there as it is and solves the rest with
    them; its manifest written again — never a removal or a create. Its saved lock stays its
    create's, keyed by its install fingerprint: saved again, it would also hold any opt-in package
    `--with-dev-tools` put into the prefix; a later create from it delivers the projects' packages
    again (`plan_steps`). Their pip packages, each by the environment's own pip, come after the
    manager's install (envs.md § 3.6)."""
    return [*([_deliver(t, t.projects)] if t.projects else []),
            *([_deliver_pip(t, t.projects_pip)] if t.projects_pip else []), _manifest()]


# ------------------------------------------------------------------ the opt-in test tooling

#: The dev-tools task's steps, each by its kind — what it is for, which `STEP_KINDS` runs it by
#: (envs.md § 3.7): the opt-in conda packages by the manager's own `install`; the opt-in pip packages by
#: the environment's own pip; and each opt-in step, `dev-tools-step:<n>`, by its place in the definition.
DEV_TOOLS_CONDA, DEV_TOOLS_PIP, DEV_TOOLS_STEP = "dev-tools-conda", "dev-tools-pip", "dev-tools-step"
#: The shell an opt-in step's hook is written in: the manager kind's hook folder holds a script of each
#: shell it activates for, and femkit writes the one bash and every POSIX shell source.
HOOK_SUFFIX = ".sh"


def dev_tools_steps(t: Installing, conda: list[str], pip: list[str]) -> list[Step]:
    """The dev-tools task's steps (envs.md § 3.7): ``conda``, the opt-in conda packages to put into the
    prefix as it stands, by the manager's own `install` from the declared channels — after the create,
    never in its solve, the saved lock left the plain install's; ``pip``, the opt-in pip packages, by
    the environment's own pip; then each opt-in step, through the manager's own `run`, with its hook's
    variables, its hook written first where the manager kind says. Refused where a step leaves a hook
    and the kind declares no place for one."""
    out = []
    if conda:
        out.append(Step(id=DEV_TOOLS_CONDA, describe=f"install the developer tools into {t.managed}: "
                                                     f"{' '.join(conda)}",
                        argv=tuple(t.manager.install(t.managed, t.channels, conda))))
    if pip:
        out.append(Step(id=DEV_TOOLS_PIP, describe=f"install the developer tools into {t.managed} with pip: "
                                                   f"{' '.join(pip)}",
                        argv=tuple(t.inside.program(t.programs[PIP], *pip))))
    hooks = t.manager.kind.activate.hooks
    for n, step in enumerate(t.env.steps, 1):
        if step.hook and hooks is None:
            raise Refused(say("{name}'s developer-tool step {step} needs an activation hook, which {kind} has no place "
                              "for", name=t.managed, step=command_words(step.argv), kind=t.manager.kind_name),
                          code="no-hooks", subject=t.name)
        sets = ", ".join(f"{k}={render(v, {'prefix': str(t.at)})}" for k, v in step.hook.items())
        ran = say("run {step} in {name}", step=command_words(step.argv), name=t.managed)
        out.append(Step(id=f"{DEV_TOOLS_STEP}:{n}", describe=str(ran) + (
            f" with {sets}, its hook written into {text.path(layout.hook_file(t.at, hooks, n).parent)}" if step.hook
            else ""), argv=tuple(t.inside.argv(step.argv))))
    return out


def hook_text(step: OptInStep, active: str) -> str:
    """An opt-in step's activation hook, as a POSIX shell sources it: each of its variables exported,
    `{prefix}` written as the variable the manager's activation sets to the prefix it enters, ``active``
    — so a moved or cloned environment stays right — and every other character as it stands inside
    double quotes (envs.md § 3.7)."""
    def escaped(literal: str) -> str:
        return "".join("\\" + c if c in '\\"$`' else c for c in literal)

    lines = ["# femkit's activation hook for an opt-in step of this environment (envs.md § 3.7)"]
    for name, value in step.hook.items():
        at, parts = 0, []
        for p in parsed(value):
            parts += [escaped(value[at:p.span[0]]), "${%s}" % active]
            at = p.span[1]
        lines.append(f'export {name}="{"".join(parts) + escaped(value[at:])}"')
    return "\n".join(lines) + "\n"


# ------------------------------------------------------------------ each task's steps (envs.md § 4.2)


class Planning:
    """What each task's step builder is handed (envs.md § 4.2): the environment ``name`` as `env
    install` observes it — its facts ``f``, the tasks its state does there, ``does``, each where its
    guard holds — and the steps its last attempt finished for the current fingerprint, ``finished``;
    its install's target asked only where a builder needs it, since asking reads the manager's
    settings (`target`)."""

    def __init__(self, ctx: Context, name: str, f: states_of.EnvFacts, does: tuple[str, ...],
                 finished: frozenset[str]) -> None:
        self.ctx, self.name, self.f, self.does, self.finished = ctx, name, f, does, finished
        self.machine = states_of.machine(ctx)

    @cached_property
    def target(self) -> Installing:
        return target(self.ctx, self.name)

    def said(self, task: str) -> str:
        """The task's sentence, its table's, written whole for its step (core.md §§ 7, 12)."""
        return str(self.machine.said(task, self.f))

    def validate(self) -> Step:
        """The validate a task ends with, run as its own operation: the `validate` task's own step,
        its sentence the task's (envs.md §§ 4.1, 6.5)."""
        return Step(id=VALIDATE, describe=self.said(states_of.VALIDATE))

    def creates(self) -> None:
        """Refused before a create or a delivery while a setting of the person's that nothing sets
        aside holds: the recipe decides what goes in (envs.md § 5)."""
        refuse_settings(self.target)


def _discarded(p: Planning) -> list[Step]:
    """`discard`: the saved lock deleted, so the constraints are solved again — the task alone."""
    return [Step(id=DISCARD_LOCK, describe=p.said(states_of.DISCARD))]


def _built(p: Planning, *, resumed: bool = False) -> list[Step]:
    """`build`, `restart`, `rebuild` — and, ``resumed``, `resume`: every step of a build from its
    create, the prefix removed first where there is one, created from the saved lock unless
    `discard` is done too, then validated; resumed, nothing removed, each step the last attempt
    finished left out but those a resume runs again (`AGAIN`, § 2.3).
    Refused first where a setting of the person's would change what goes in, or where a build of it
    uses CUDA with `build.cuda_architectures` unset."""
    t = p.target
    p.creates()
    cuda_builds = [b.id for b in t.env.builds if b.cuda_architectures]
    if cuda_builds and not t.cuda_architectures:
        raise settings.unset_refusal(["build.cuda_architectures"], say("{name} builds {builds} with CUDA, and {key} is "
                                                                       "unset", name=p.name, builds=cuda_builds,
                                                                       key="build.cuda_architectures"))
    removed = p.f.prefix_kind != "absent" and not resumed
    steps = [*plan_steps(t, remove_first=p.said(states_of.REMOVE) if removed else None,
                         discard_lock=states_of.DISCARD in p.does), p.validate()]
    return [s for s in steps if s.id not in p.finished or kind(s) in AGAIN] if resumed else steps


def _delivered(p: Planning) -> list[Step]:
    """`deliver`: the packages the projects declare that it lacks, into the prefix as it stands, its
    manifest written again, then validated — never a removal or a create (§ 4.2)."""
    p.creates()
    return [*deliver_steps(p.target), p.validate()]


def _validated(p: Planning) -> list[Step]:
    """`validate`: its CPU checks run, as their own operation (§ 6.5)."""
    return [p.validate()]


def _tooled(p: Planning) -> list[Step]:
    """`dev-tools`: its opt-in packages missing from the prefix the install leaves
    (`EnvFacts.opt_in_missing`), and every opt-in step (§ 3.7); refused first, where it installs a
    conda package, as a delivery is."""
    env = p.target.env
    missing = {(o.by, o.name) for o in p.f.opt_in_missing}
    opted = {by: [r.spec for b, r in env.packages.opted if b == by and (b, r.name) in missing] for by in ("conda", "pip")}
    if opted["conda"]:
        p.creates()
    return dev_tools_steps(p.target, opted["conda"], opted["pip"])


#: Each task `env install` does, by its name in the environment's table, with the one function that
#: builds its steps (envs.md §§ 2.2, 4.2): which task is done in a state, and which keeps out which,
#: is the table's `[does]` and its guards, never code. `remove` is `env clean`'s (`remove_step`), and
#: `use` a program's: neither is an install's.
TASKS: dict[str, Callable[[Planning], list[Step]]] = {
    states_of.DISCARD: _discarded,
    states_of.BUILD: _built, states_of.RESTART: _built, states_of.REBUILD: _built,
    states_of.RESUME: lambda p: _built(p, resumed=True),
    states_of.DELIVER: _delivered,
    states_of.VALIDATE: _validated,
    states_of.DEV_TOOLS: _tooled,
}


def planned(p: Planning) -> list[Step]:
    """The steps of every task of ``p`` an install does (`TASKS`), in the order its table's `[does]`
    lists them — the `dev-tools` task's placed before the manifest where another writes one, so the
    manifest stays the commit point (envs.md § 4.2)."""
    built = [(task, TASKS[task](p)) for task in p.does if task in TASKS]
    tools = [s for task, steps in built if task == states_of.DEV_TOOLS for s in steps]
    rest = [s for task, steps in built if task != states_of.DEV_TOOLS for s in steps]
    at = next((i for i, s in enumerate(rest) if s.id == MANIFEST), None)
    return [s for _, steps in built for s in steps] if at is None else [*rest[:at], *tools, *rest[at:]]


# ------------------------------------------------------------------ the steps

KILLED: StepOutcome = "killed"
#: A command ended by SIGKILL, as its exit reads (envs.md § 2.3): Python's return code for a child a
#: signal ended is the signal's number negated, and a shell reports it as 128 plus that number.
SIGKILL_CODES = (-signal.SIGKILL, 128 + signal.SIGKILL)


def _compiler_killed(log: Path, said: Sequence[str]) -> str | None:
    """The line of ``log`` that says a compiler was ended by SIGKILL, if one does: one holding what
    a compiler driver of the environment prints then, ``said`` — its own, declared where its
    compiler is (`EnvironmentDefinition.killed`). The build tool then exits with its own code; only
    the log tells."""
    lines = (_text(log) or "").splitlines()   # no log: no line says so
    return next((line.strip() for line in lines if any(k in line for k in said)), None)


def _ended(t: Installing, result: process.ProcessResult, log: Path) -> str:
    """What a step's command ending means: done, failed, or `killed` — it, or a compiler of ``t``'s
    under it, ended by SIGKILL, on a cluster most often a login node's limits (envs.md §§ 2.3, 7.3)."""
    if result.ok:
        return "done"
    if result.returncode in SIGKILL_CODES:
        _note(log, f"killed (exit {result.returncode}): SIGKILL, most often a memory limit")
        return KILLED
    if line := _compiler_killed(log, t.env.killed):
        _note(log, f"killed: a compiler under the build tool was ended by SIGKILL, most often a memory limit: {line}")
        return KILLED
    return "failed"


def _run(t: Installing, step: Step, log: Path, *, inside: bool = False) -> str:
    """A step's command. ``inside``: it runs inside the environment, through the one door, with what
    every step inside the prefix runs with (envs.md § 5); the manager's own commands from the same
    clean start."""
    ran = t.inside.run(step.argv, log=log, more=t.in_prefix()) if inside else \
        process.run(step.argv, log=log, env=t.manager.environment)
    return _ended(t, ran, log)


def _note(log: Path, text: str) -> None:
    persist.append_text(log, text + "\n")


def step_remove(t: Installing, step: Step, log: Path, note: Say) -> str:
    try:
        return _run(t, step, log)
    finally:
        t.manager.forget()   # where its environments are, asked again


def step_discard_lock(t: Installing, step: Step, log: Path, note: Say) -> str:
    persist.remove(t.lock)
    return "done"


def step_create(t: Installing, step: Step, log: Path, note: Say) -> str:
    try:
        return _run(t, step, log)
    finally:
        t.manager.forget()   # where its environments are, asked again


def step_deliver(t: Installing, step: Step, log: Path, note: Say) -> str:
    return _run(t, step, log)


def step_lock(t: Installing, step: Step, log: Path, note: Say) -> str:
    result = process.run(step.argv, env=t.manager.environment)
    _note(log, result.stdout + result.stderr)
    if not result.ok:
        return _ended(t, result, log)
    lock = explicit(result.stdout)
    if lock == EXPLICIT:
        _note(log, "the package list holds no package URL")
        return "failed"
    atomic_write_text(t.lock, lock)
    return "done"


EXPLICIT = "@EXPLICIT\n"


def explicit(listing: str) -> str:
    """The exact package list as every manager's `create --file` reads it: `@EXPLICIT`, then one
    URL a line (envs.md § 4.1). The manager's own header goes: mamba 2's is not a comment, and its
    create reads it as a constraint and fails (measured, 2.9.0)."""
    urls = [line.strip() for line in listing.splitlines() if line.strip().startswith(("https://", "http://", "file://"))]
    return EXPLICIT + "".join(f"{u}\n" for u in urls)


def locked(lock_text: str) -> set[str]:
    """The package names in an explicit lock, each by the file its URL names (`states_of.conda_name`)."""
    names = set()
    for line in lock_text.splitlines():
        line = line.split("#", 1)[0].strip()
        if line and not line.startswith("@") and "/" in line:
            names.add(states_of.conda_name(PurePosixPath(urllib.parse.urlsplit(line).path).name))
    return names


def step_forbid(t: Installing, step: Step, log: Path, note: Say) -> str:
    held = persist.read_text(t.lock)
    if held is None:
        _note(log, f"no saved lock at {t.lock}")
        return "failed"
    names = locked(held)
    hits = [f for f in t.env.packages.forbid
            if any(n == f.lower() or n.startswith(f.lower() + "-") for n in names)]
    for family in hits:
        _note(log, f"forbidden package family in the lock: {family}")
    return "failed" if hits else "done"


def step_toolchain(t: Installing, step: Step, log: Path, note: Say) -> str:
    """Prove the toolchain inside the prefix before any source is fetched (envs.md § 4.1): the
    program measures, `envs/toolchain.py` judges, and each finding is said and logged."""
    work = persist.empty_folder(layout.toolchain_dir(t.prefix))
    spec = write_json(work / "spec.json", toolchain.spec(t.env))
    report, result = toolchain.run(t.inside, t.programs[TOOLCHAIN], "check", str(spec), str(work), more=t.in_prefix())
    _note(log, result.stdout + result.stderr)
    if report is None:
        if _ended(t, result, log) == KILLED:
            return KILLED
        _note(log, "the toolchain program gave no report")
        note("the toolchain program gave no report; see the log")
        return "failed"
    verdict = toolchain.judge(report, t.prefix)
    for line in verdict.lines + [f"x {p}" for p in verdict.problems]:
        _note(log, line)
        note(line)
    return "failed" if verdict.problems else "done"


def step_fetch(t: Installing, step: Step, log: Path, note: Say) -> str:
    source = next(s for s in t.env.sources if s.id == step.id.split(":", 1)[1])
    target_file = layout.archive_cache(source.sha256)
    if persist.sha256(target_file) == source.sha256:
        _note(log, f"cached: {target_file}")
        return "done"
    got: dict = {}

    def matches(written: Path) -> bool:
        got["sha256"] = persist.sha256(written)
        return got["sha256"] == source.sha256

    with urllib.request.urlopen(source.archive, timeout=t.programs[FETCH].timeout) as response:
        if not persist.write_stream(target_file, response, accept=matches):
            _note(log, f"{source.archive}: SHA-256 {got['sha256']}, expected {source.sha256}")
            return "failed"
    _note(log, f"downloaded {source.archive} -> {target_file}")
    return "done"


def step_unpack(t: Installing, step: Step, log: Path, note: Say) -> str:
    source = next(s for s in t.env.sources if s.id == step.id.split(":", 1)[1])
    destination = t.source_dir(source.id)
    if destination.exists():
        if any(destination.iterdir()):
            _note(log, f"{destination} already holds files")
            return "failed"
        persist.remove(destination)  # an empty placeholder, as a parent's submodule folder
    if not persist.unpack_single(layout.archive_cache(source.sha256), destination):
        _note(log, "the archive does not hold exactly one top folder")
        return "failed"
    if source.version_text is not None:
        atomic_write_text(destination / "version.txt", source.version_text + "\n")
    _note(log, f"unpacked {source.id} into {destination}")
    return "done"


UNUSED = "Manually-specified variables were not used by the project:"  # CMake's own report


def unused_options(configure_log: str) -> set[str]:
    """The variables a configure was given and never read, as CMake lists them."""
    names, listing, seen = set(), False, False
    for line in configure_log.splitlines():
        if UNUSED in line:
            listing, seen = True, False
        elif listing and line.strip():
            names.add(line.strip())
            seen = True
        elif listing and seen:
            listing = False
    return names


def step_configure(t: Installing, step: Step, log: Path, note: Say) -> str:
    if (outcome := _run(t, step, log, inside=True)) != "done":
        return outcome
    build = next(b for b in t.env.builds if b.id == step.id.split(":", 1)[1])
    cache = _cache(t.build_dir(build.id))
    if cache is None:
        _note(log, f"configure wrote no CMakeCache.txt into {t.build_dir(build.id)}")
        return "failed"
    unread = sorted(set(build.options) & unused_options(_text(log) or ""))
    missing = [k for k in build.options if k not in cache]
    outside = [f"{k}={cache[k]}" for k in COMPILER_KEYS
               if Path(cache.get(k, "")).is_absolute()  # NOTFOUND and empty values name no compiler
               and not paths.inside(cache[k], t.prefix)]
    for k in unread:
        _note(log, f"declared option {k} was never read by the project: misspelt, or dead where it is declared")
    for k in missing:
        _note(log, f"declared option {k} is not in CMakeCache.txt: the project removed it")
    for k in outside:
        _note(log, f"compiler outside the prefix: {k}")
    return "failed" if unread or missing or outside else "done"


def step_compile(t: Installing, step: Step, log: Path, note: Say) -> str:
    return _run(t, step, log, inside=True)


def step_install(t: Installing, step: Step, log: Path, note: Say) -> str:
    return _run(t, step, log, inside=True)


def step_audit(t: Installing, step: Step, log: Path, note: Say) -> str:
    """Every provided executable and module, and the compilers, found inside the prefix (envs.md
    § 4.1): the executables here, the rest by the audit's program, run in it."""
    inside = lambda path: paths.inside(path, t.prefix)  # noqa: E731
    proven = t.env.proven_toolchain
    problems = [f"executable not in the prefix: {e}" for e in t.env.provides.executables
                if not (t.prefix / layout.BIN / e).exists()]
    if not t.env.provides.modules and not proven:  # nothing for Python to find inside the prefix
        for p in problems:
            _note(log, p)
        return "failed" if problems else "done"
    result = t.inside.run(step.argv, declared=t.programs[AUDIT], more=t.in_prefix())   # as its program is declared
    _note(log, result.stdout + result.stderr)
    if not result.ok:
        return _ended(t, result, log)
    found = reported(result.stdout, audit.SCHEMA, audit.KEYS)
    if found is None:
        _note(log, "the audit program gave no report")
        return "failed"
    problems += [f"module {m} does not import inside the prefix: {found['failures'][m]}" if m in found["failures"]
                 else f"module not found inside the prefix: {m} ({o})" for m, o in found["modules"].items() if not inside(o)]
    if proven:
        problems += [f"compiler ${v} does not resolve inside the prefix: {c}" for v, c in found["compilers"].items()
                     if not inside(c)]
    for p in problems:
        _note(log, p)
    return "failed" if problems else "done"


def step_manifest(t: Installing, step: Step, log: Path, note: Say) -> str:
    """The version its declared command states — read by its last line, or by its engine's reader
    where that output is irregular (envs.md § 3.2) — the pinned one; then the manifest."""
    result = t.inside.run(t.inside.argv(t.env.version_command), declared=t.programs[VERSION], more=t.in_prefix())
    _note(log, result.stdout + result.stderr)
    if _ended(t, result, log) == KILLED:
        return KILLED
    version = t.read_version(result.stdout, result.stderr)
    if version != t.env.version:
        _note(log, str(say("the version probe reported {version}; the definition requires {wanted}", version=version,
                           wanted=t.env.version)))
        return "failed"
    manager_version, why = t.manager.version()
    if manager_version is None:   # the manifest holds the manager's version (envs.md § 4.3): never a guess
        _note(log, f"the manager's version did not read: {why}")
        return "failed"
    lock_sha256 = persist.sha256(t.lock)
    if lock_sha256 is None:
        _note(log, f"no saved lock at {t.lock}")
        return "failed"
    write_json(layout.manifest_file(t.prefix), Manifest(
        install_fingerprint=t.install_fingerprint, lock_sha256=lock_sha256, manager_kind=t.manager.kind_name,
        manager_version=manager_version, version=version, settings=t.settings,
        time=clock.stamp(t.now()),
    ).model_dump())
    return "done"


def step_dev_tools_conda(t: Installing, step: Step, log: Path, note: Say) -> str:
    """The opt-in conda packages, by the manager's own `install` into the prefix as it stands, the lock
    not saved again (envs.md § 3.7)."""
    return _run(t, step, log)


def step_deliver_pip(t: Installing, step: Step, log: Path, note: Say) -> str:
    """The projects' pip packages, by the environment's own pip inside the prefix, with what every step
    there runs with (envs.md § 3.6)."""
    return _ended(t, t.inside.run(step.argv, declared=t.programs[PIP], more=t.in_prefix(), log=log), log)


def step_dev_tools_pip(t: Installing, step: Step, log: Path, note: Say) -> str:
    """The opt-in pip packages, by the environment's own pip inside the prefix, with what every step
    there runs with (envs.md § 3.7)."""
    return _ended(t, t.inside.run(step.argv, declared=t.programs[PIP], more=t.in_prefix(), log=log), log)


def step_dev_tools_step(t: Installing, step: Step, log: Path, note: Say) -> str:
    """The opt-in step at the place in the definition its id names, its hook written first where the
    manager kind says, run with its hook's variables inside the prefix with what every step there runs
    with (envs.md § 3.7)."""
    n = int(step.id.split(":", 1)[1])
    declared = t.env.steps[n - 1]
    hooks, active = t.manager.kind.activate.hooks, t.manager.kind.activate.active
    if declared.hook and hooks is not None:
        written = atomic_write_text(layout.hook_file(t.prefix, hooks, n), hook_text(declared, active))
        _note(log, f"hook written: {written}")
    sets = {k: render(v, {"prefix": str(t.prefix)}) for k, v in declared.hook.items()}
    return _ended(t, t.inside.run(step.argv, more={**t.in_prefix(), **sets}, log=log), log)


STEP_KINDS: dict[str, Callable[[Installing, Step, Path, Say], str]] = {
    REMOVE: step_remove, DISCARD_LOCK: step_discard_lock, CREATE: step_create, DELIVER: step_deliver,
    DELIVER_PIP: step_deliver_pip,
    LOCK: step_lock, FORBID: step_forbid, TOOLCHAIN: step_toolchain, FETCH: step_fetch, UNPACK: step_unpack,
    CONFIGURE: step_configure, COMPILE: step_compile, INSTALL: step_install, AUDIT: step_audit,
    MANIFEST: step_manifest, DEV_TOOLS_CONDA: step_dev_tools_conda, DEV_TOOLS_PIP: step_dev_tools_pip,
    DEV_TOOLS_STEP: step_dev_tools_step,
}


def kind(step: Step) -> str:
    """A step's kind: its id, or the part before a source's or a build's own id (`STEP_KINDS`)."""
    return step.id.split(":", 1)[0]


#: The steps that make or remove the environment: after each, the manager is asked again where it is
#: (`target`), and the steps that build in it run with that prefix (`rendered`, envs.md § 4.1).
MAKES = frozenset({REMOVE, CREATE})
#: The steps whose commands hold paths within the prefix: what `rendered` writes again.
IN_PREFIX = frozenset({CONFIGURE, COMPILE, INSTALL})
#: The steps a resume runs again, though the last attempt finished them: the toolchain's proof,
#: which proves the machine the install runs on, where a resume may run on another (envs.md § 2.3).
AGAIN = frozenset({TOOLCHAIN})


def rendered(t: Installing, step: Step) -> Step:
    """``step`` as it runs: a build step's command written again with the prefix the manager lists
    now — the plan, made before the environment existed, held `<prefix of femkit-NAME>` in its
    place (envs.md § 4.1); any other step as planned."""
    if t.prefix is None or kind(step) not in IN_PREFIX:
        return step
    now = {s.id: s for s in plan_steps(t)}
    return step.model_copy(update={"argv": now[step.id].argv})


def run_step(t: Installing, step: Step, where: Path, note: Say = lambda line: None,
             watch: Callable[[Path], None] = lambda log: None) -> tuple[str, Path]:
    """The one door every install step goes through; ``note`` hears what a step reports as it
    runs, and ``watch`` where its log grows. A file, network or archive error is the step's
    failure, said in its log; anything else is a defect and propagates."""
    log = where / f"{step.id.replace(':', '-')}.log"
    watch(log)
    step = rendered(t, step)
    try:
        return STEP_KINDS[kind(step)](t, step, log, note), log
    except (OSError, tarfile.TarError, urllib.error.URLError) as exc:
        _note(log, f"{type(exc).__name__}: {exc}")
        return "failed", log
