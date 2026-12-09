"""`femkit/data/programs.toml` (envs.md § 5; workflow.md § 2.1): every femkit program that runs
inside an environment, declared once, in one shape. One an operation starts is keyed by its name
and states its entry — femkit's own `module` or a tool's `command`, or neither where its command is
declared elsewhere (an environment's own version command) or it starts none (a source's download),
its time limit alone declared — the environment it runs in, its time limit and the variables it
is given beyond the clean start every command inside an environment begins from
(`femkit/data/process.toml`, envs.md § 5). One a stage's job runs is keyed
by its path from `femkit/engines/` alone — the key is its one name, and a key that is a path is the
discriminator — and states the modules it runs with (`modules`), each by its path, and, for a
runner of the person's Python, its time limit; it takes its environment from its stage. The
modules every such program has are entries marked `beside`, copied with every program; the monitor
is marked `every_run`, copied beside every run. Every path is under `femkit/engines/` but
`core/process.py`, which the path rule admits.

Every file a run holds of femkit's is an entry of its own, keyed by its path — each module a program
names among them — and carries its `version`: a serial number that only goes up, the date it was
raised, and the SHA-256 of its own file and of nothing else (workflow.md § 2.1; ADR 0036). A stage
records the serial and date of each entry its folder runs beside what it is made from, never in it;
a basic test holds each version to its file.

Its entry is femkit's own Python program, a module of the checkout started the one way femkit
starts its programs (`dirs.femkit_argv`, envs.md § 5.5), or a tool's command. Its variables are
those it is given set (`sets`), each value in the core's one grammar (core.md § 2.1), `{work}` the folder the operation that runs
it works in; a file one of them names that the program reads is made empty where there is none
(`files`), so it reads no file of the person's in its place. The checks are declared with their environment
(envs.md § 6.2), the server's child with this one: its environment and its module.

The model lives here, beside the catalogue that loads it (definitions.md § 2.1).
"""

from __future__ import annotations

import datetime
from typing import Annotated

from pydantic import ConfigDict, Field, RootModel, ValidationInfo, model_validator

from femkit.core.schema import SHA256, Model, check_placeholders, matching, refuse, whole

#: A program's name: the key a caller reads it by.
NAME = r"[a-z][a-z0-9_-]*"
#: A program's path from `femkit/engines/` — or the one path the rule admits outside it — the key of
#: one a stage's job runs, and the shape of every module it runs with (workflow.md § 2.1).
PATH = r"[a-z][a-z0-9_]*(?:/[a-z][a-z0-9_]*)*\.py"
#: The one path outside `femkit/engines/` the path rule admits, from the femkit package.
OUTSIDE = "core/process.py"
ProgramName = Annotated[str, Field(pattern=whole(f"(?:{NAME})|(?:{PATH})"))]
ProgramPath = Annotated[str, Field(pattern=whole(PATH))]


def is_path(key: str) -> bool:
    """Whether a key of `programs.toml` is a program's path — one a stage's job runs."""
    return key.endswith(".py")
#: What a value of `sets` may name: the folder the operation that runs the program works in.
PLACES = frozenset({"work"})


class Version(Model):
    """Which version of one file of femkit's code a run holds (workflow.md § 2.1): a serial number
    that only goes up, the date it was raised, and the SHA-256 of that file alone."""

    serial: int = Field(ge=1, description="a number that only goes up, raised with each change of the file")
    date: datetime.date = Field(description="the date it was raised")
    sha256: str = matching(SHA256, description="the SHA-256 of the file, and of nothing else")


class Program(Model):
    """One femkit program that runs inside an environment (envs.md § 5)."""

    describe: str = Field(description="what it does, as a person reads it")
    version: Version | None = Field(default=None, description="for a file a run holds, keyed by its path: its "
                                                              "serial, date and SHA-256",
                                    json_schema_extra={"doc": "workflow.md § 2.1"})
    modules: list[ProgramPath] = Field(default_factory=list, description="for a program a stage's job runs, the "
                                       "modules it runs with beyond those every such program has, each by its path")
    beside: bool = Field(default=False, description="a module every program a stage's job runs has, copied with each")
    every_run: bool = Field(default=False, description="whether it is the monitor: copied beside every run, named "
                                                       "by no stage")
    environment: str | None = Field(default=None, description="the environment it runs in, by name; none: the "
                                                              "environment the command that runs it acts on")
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
        problems: list[tuple[tuple, str]] = []
        if self.module is not None and self.command is not None:
            problems.append(((), "a program an operation starts is femkit's own `module` or a tool's `command`, "
                                 "never both"))
        for name, value in self.sets.items():
            try:
                check_placeholders(value, PLACES)
            except ValueError as exc:
                problems.append((("sets", name), str(exc)))
        problems += [(("files",), f"{v!r} is none of the variables it sets") for v in self.files if v not in self.sets]
        refuse("Program", problems)
        return self

    def by_path(self) -> bool:
        """Whether it states nothing an operation's program states: one a stage's job runs, by its path."""
        return self.module is None and self.command is None and self.environment is None and not self.sets \
            and self.version is not None


class ProgramList(RootModel[dict[ProgramName, Program]]):
    """`programs.toml`: each program by its name. Its validation context may hold `environments`,
    the environments' names, and `modules`, whether a module is one of the checkout: given, each
    program runs in one of them, and its module is there."""

    model_config = ConfigDict(frozen=True)

    @model_validator(mode="after")
    def _references(self, info: ValidationInfo) -> "ProgramList":
        context = info.context or {}
        environments, there, held = context.get("environments"), context.get("modules"), context.get("engines")
        problems: list[tuple[tuple, str]] = []
        for name, program in self.root.items():
            if is_path(name):
                if not program.by_path():
                    problems.append(((name,), "a file a run holds is keyed by its path, states its `version`, and "
                                              "states no `module`, `command`, `environment` or `sets`: it runs in "
                                              "its stage's"))
                if held is not None and not held(name):
                    problems.append(((name,), f"{name!r} is no file of femkit/engines/ nor {OUTSIDE}"))
                problems += [((name, "modules", i), f"{path!r} is no entry of its own: each module is one, keyed "
                              "by its path, with its version") for i, path in enumerate(program.modules)
                             if path not in self.root]
            elif program.modules or program.beside or program.every_run or program.version is not None:
                problems.append(((name,), "`modules`, `beside`, `every_run` and `version` are a file a run holds, "
                                          "keyed by its path"))
            if environments is not None and program.environment is not None \
                    and program.environment not in environments:
                problems.append(((name, "environment"), f"{program.environment!r} is no environment (they are: "
                                                        f"{', '.join(sorted(environments))})"))
            if there is not None and program.module is not None and not there(program.module):
                problems.append(((name, "module"), f"{program.module!r} is no module of femkit's checkout"))
        if sum(p.every_run for p in self.root.values()) > 1:
            problems.append(((), "more than one program marked `every_run`: the monitor is one"))
        files: dict[str, str] = {}
        for name in [n for n in self.root if is_path(n)]:
            last = name.rsplit("/", 1)[-1]
            if last in files and files[last] != name:
                problems.append(((name,), f"{name} and {files[last]} would lie in one folder as {last}"))
            files.setdefault(last, name)
        refuse("ProgramList", problems)
        return self

    def paths(self) -> dict[str, Program]:
        """Each program a stage's job runs, by its path."""
        return {n: p for n, p in self.root.items() if is_path(n)}
