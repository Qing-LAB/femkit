"""`femkit/data/programs.toml` (envs.md § 5; jobs.md § 1.1): every femkit program that runs
inside an environment, declared once, in one shape. One an operation starts is keyed by its name
and states its entry — femkit's own `module` or a tool's `command`, or neither where its command is
declared elsewhere (an environment's own version command) or it starts none (a source's download),
its time limit alone declared — its time limit and the variables it is given beyond the clean start
every command inside an environment begins from (`femkit/data/process.toml`, envs.md § 5). No entry
names an environment: an operation's program runs where the run layer's one table says
(`jobs/tools.toml`, jobs.md § 1.3), or in the environment the operation acts on, and a stage's where
its stage's tool runs. One a stage's job runs, and one an environment's check
runs, is keyed by its path from `femkit/` alone — the key is its one name, and a key that is a path
is the discriminator — and states the modules it runs with (`modules`), each by its path, and, for a
runner of the person's Python, its time limit; it takes its environment from its stage, or from the
environment whose check runs it. The modules every program a run carries has are entries marked
`beside`; the programs every run carries — the opener, the reader of "finished", the run of sets and
the monitor — each state their `role`, one of the closed list `ROLES`, each stated by one entry
alone. Each module lies at its own path in the zip, so two programs of one name never clash (jobs.md
§ 1.1). Every path lies under `femkit/programs/` but the core's modules that travel, each under
`femkit/core/` and `beside`.

Every file a run holds of femkit's is an entry of its own, keyed by its path — each module a program
names among them, and each a script of the person's may import (translation.md § 9; jobs.md § 1.1).
The filters every reader takes of the table are here, once: the programs by their paths (`paths`),
those beside every program (`beside`), the program of each role (`role`), what every folder holds
whatever it runs (`always`), and what a folder that runs some holds (`holds`); and a module's path
and its full name, each read from the other (`module_of`, `path_of`).

Its entry is femkit's own Python program, a module of the checkout started the one way femkit
starts its programs (`dirs.femkit_argv`, envs.md § 5.5), or a tool's command. Its variables are
those it is given set (`sets`), each value in the core's one grammar (core.md § 2.1), `{work}` the folder the operation that runs
it works in; a file one of them names that the program reads is made empty where there is none
(`files`), so it reads no file of the person's in its place. A program keyed by its path is started
the same one way, as the module its path names (`module_of`), the one name it has in a run too
(framework.md § 1.1).

The model lives here, beside the catalogue that loads it (definitions.md § 2.1).
"""

from __future__ import annotations

from typing import Annotated, Iterable, Literal, Mapping, get_args

from pydantic import ConfigDict, Field, RootModel, ValidationInfo, model_validator

from femkit.core.schema import Model, check_placeholders, refuse, whole
from femkit.core.sentence import Sentence, one_of, say

#: A program's name: the key a caller reads it by.
NAME = r"[a-z][a-z0-9_-]*"
#: The package every module of femkit's lies in: in femkit's checkout, in a run's zip and in what
#: `project stubs` writes, so each is imported by one full name (framework.md § 1.1, rule 4).
PACKAGE = "femkit"
#: One step of a path, a folder's or a module's name.
STEP = r"[a-z][a-z0-9_]*"
#: A program's path from `femkit/`, the key of one a stage's job runs, and the shape of every module
#: it runs with (jobs.md § 1.1); the `__init__.py` of each package on its way is taken from the paths
#: alone (`catalogue.program_files`).
PATH = rf"{STEP}(?:/{STEP})*\.py"
#: A module of femkit's by its full name, as a script of the person's imports it: a path's steps under
#: `PACKAGE`, joined by dots (`module_of`), `femkit.programs.store` (translation.md § 9).
MODULE = rf"{PACKAGE}(?:\.{STEP})+"
#: Where every path lies (definitions.md § 2.1): the programs layer.
PROGRAMS = "programs/"
#: Where the core's modules lie: the only paths outside `PROGRAMS`, each one that travels beside every
#: program, `beside`, standard library only by design, so a program writes a moment, a value in a
#: sentence and a number as femkit does (framework.md § 1).
CORE = "core/"
#: What every run carries, each stated by one entry, its `role` (jobs.md § 1.1): the opener, the
#: reader of "finished", the run of sets and the monitor. The run script names each by its role.
Role = Literal["opener", "finished", "sets", "monitor"]
ROLES: tuple[str, ...] = get_args(Role)
ProgramName = Annotated[str, Field(pattern=whole(f"(?:{NAME})|(?:{PATH})"))]
ProgramPath = Annotated[str, Field(pattern=whole(PATH))]


def is_path(key: str) -> bool:
    """Whether a key of `programs.toml` is a program's path — one a stage's job or a check runs."""
    return key.endswith(".py")


def module_of(path: str) -> str:
    """The module a program keyed by ``path`` is, its one name in a run as in femkit's own process
    (jobs.md § 1.1): `programs/engines/ngsolve/checks/hcurl.py` is
    `femkit.programs.engines.ngsolve.checks.hcurl`."""
    return ".".join((PACKAGE, *path.removesuffix(".py").split("/")))


def path_of(module: str) -> str:
    """The path in `programs.toml` of the module of femkit's named ``module`` by its full name, as a
    script of the person's imports it (translation.md § 9): `module_of` read back,
    `femkit.programs.store` is `programs/store.py`."""
    return module.removeprefix(PACKAGE + ".").replace(".", "/") + ".py"


#: What a value of `sets` may name: the folder the operation that runs the program works in.
PLACES = frozenset({"work"})


class Program(Model):
    """One femkit program that runs inside an environment (envs.md § 5)."""

    describe: str = Field(description="what it does, as a person reads it")
    modules: list[ProgramPath] = Field(default_factory=list, description="for a program a stage's job runs, the "
                                       "modules it runs with beyond those every such program has, each by its path")
    beside: bool = Field(default=False, description="a module every program a stage's job runs has, in femkit's "
                                                    "zip with each")
    role: Role | None = Field(default=None, description="what it does in every run: the opener, the reader of "
                                                        "\"finished\", the run of sets or the monitor, carried by "
                                                        "every run, named by no stage, each role stated by one "
                                                        "entry", json_schema_extra={"doc": "jobs.md § 1.1"})
    module: str | None = Field(default=None, description="the femkit module it runs, on the environment's "
                                                         "`python` with `-P` and the checkout alone on its path")
    command: list[str] | None = Field(default=None, min_length=1, description="a tool's command, its arguments "
                                                                              "after it given where it runs; neither "
                                                                              "this nor `module`: its command is "
                                                                              "declared elsewhere, or it starts "
                                                                              "none — only its time limit is "
                                                                              "declared here")
    timeout: int | None = Field(default=None, gt=0, description="its time limit, in seconds; none: none — a build "
                                                                "takes as long as the machine needs",
                                                                json_schema_extra={"doc": "envs.md § 4.1"})
    sets: dict[str, str] = Field(default_factory=dict, description="variables it is given, each with its value; "
                                                                   "`{work}` is the folder of the command that "
                                                                   "runs it",
                                 json_schema_extra={"placeholders": sorted(PLACES)})
    files: list[str] = Field(default_factory=list, description="of `sets`, each variable naming a file the "
                                                               "program reads; made empty where there is none")

    @model_validator(mode="after")
    def _one_entry(self) -> "Program":
        problems: list[tuple[tuple, Sentence]] = []
        if self.module is not None and self.command is not None:
            problems.append(((), say("a program an operation starts is femkit's own {module} or a tool's {command}, "
                                     "never both", module="module", command="command")))
        for name, value in self.sets.items():
            try:
                check_placeholders(value, PLACES)
            except ValueError as exc:
                problems.append((("sets", name), exc.args[0]))
        problems += [(("files",), say("{variable} is none of the variables it sets", variable=v))
                     for v in self.files if v not in self.sets]
        refuse("Program", problems)
        return self

    def by_path(self) -> bool:
        """Whether it states nothing an operation's program states: one a stage's job runs, by its path."""
        return self.module is None and self.command is None and not self.sets


class ProgramList(RootModel[dict[ProgramName, Program]]):
    """`programs.toml`: each program by its name. Its validation context may hold `modules`,
    whether a module is one of the checkout, and `files`, whether a path names a file of the femkit
    package: given, each program's module is there, and each path names a file."""

    model_config = ConfigDict(frozen=True)

    @model_validator(mode="after")
    def _references(self, info: ValidationInfo) -> "ProgramList":
        context = info.context or {}
        there, held = context.get("modules"), context.get("files")
        problems: list[tuple[tuple, Sentence]] = []
        for name, program in self.root.items():
            if is_path(name):
                if not program.by_path():
                    problems.append(((name,), say("a file a run holds is keyed by its path, and states no {fields}: it "
                                                  "runs in its stage's", fields=one_of(["module", "command", "sets"]))))
                if not (name.startswith(PROGRAMS) or (name.startswith(CORE) and program.beside)):
                    problems.append(((name,), say("{name} lies outside {folder}, and is no module of the core "
                                                  "beside every program", name=name, folder=f"{PACKAGE}/{PROGRAMS}")))
                elif held is not None and not held(name):
                    problems.append(((name,), say("{name} is no file of femkit's package", name=name)))
                problems += [((name, "modules", i), say("{path} is no entry of its own: each module is one, keyed by its "
                                                        "path", path=path))
                             for i, path in enumerate(program.modules) if path not in self.root]
            elif program.modules or program.beside or program.role is not None:
                problems.append(((name,), say("{fields} are a file a run holds, keyed by its path",
                                              fields=["modules", "beside", "role"])))
            if there is not None and program.module is not None and not there(program.module):
                problems.append(((name, "module"), say("{module} is no module of femkit's checkout",
                                                       module=program.module)))
        for one in ROLES:
            stating = [n for n, p in self.root.items() if p.role == one]
            if len(stating) != 1:
                problems.append(((), say("the role {role}, which every run carries, is stated by one entry alone, "
                                         "not by {stating}", role=one,
                                         stating=Sentence.plain("none") if not stating else stating)))
        refuse("ProgramList", problems)
        return self


def paths(programs: Mapping[str, Program]) -> dict[str, Program]:
    """Each program of ``programs`` keyed by its path — one a stage's job or a check runs, and each
    module they run with — in its order."""
    return {n: p for n, p in programs.items() if is_path(n)}


def beside(programs: Mapping[str, Program]) -> list[str]:
    """The modules every program a run carries has, by their paths: those marked `beside`."""
    return [n for n, p in paths(programs).items() if p.beside]


def role(programs: Mapping[str, Program], one: Role) -> str:
    """The program of ``one`` role every run carries, by its path: the one entry stating it, which
    the table's load holds to one (jobs.md § 1.1)."""
    (held,) = [n for n, p in paths(programs).items() if p.role == one]
    return held


def always(programs: Mapping[str, Program]) -> list[str]:
    """What every folder that runs femkit's programs holds, whatever it runs: those `beside`, then
    the program of each role, in the order of `ROLES` (jobs.md § 1.1)."""
    return [*beside(programs), *(role(programs, r) for r in ROLES)]


def holds(programs: Mapping[str, Program], named: Iterable[str]) -> list[str]:
    """Every file of femkit's a folder that runs, or imports, the programs and modules ``named`` holds,
    by its path: each and every module its chain reaches (`reached`), each once, then those every such
    program has (`beside`; jobs.md § 1.1) — what a run's zip holds of them, and what `project stubs`
    writes of the modules a script may import (translation.md § 9)."""
    return list(dict.fromkeys([*reached(programs, named), *beside(programs)]))


def reached(programs: Mapping[str, Program], named: Iterable[str]) -> list[str]:
    """Every path the programs ``named`` reach by their entries' `modules`: each program, then each
    module its own file imports, then theirs in turn, each once, in the order first met (jobs.md
    § 1.1) — what a folder that runs them holds beside the modules every such program has. A path
    `programs.toml` lacks ends its chain; its loading and `study prep` refuse it."""
    out: dict[str, None] = {}
    waiting = list(reversed(list(named)))
    while waiting:
        path = waiting.pop()
        if path in out:
            continue
        out[path] = None
        entry = programs.get(path)
        waiting += reversed(entry.modules if entry is not None else [])
    return list(out)
