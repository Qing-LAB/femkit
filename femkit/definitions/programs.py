"""`femkit/data/programs.toml` (envs.md § 4.4; workflow.md § 2.1): every femkit program that runs
inside an environment, declared once, in one shape. One an operation starts is keyed by its name
and states its entry — femkit's own `module` or a tool's `command` — the environment it runs in, its
time limit and the variables it is given beyond the clean start every command inside an
environment begins from (`femkit/data/process.toml`, envs.md § 4.4). One a stage's job runs is keyed
by its path from `femkit/engines/` alone — the key is its one name, and a key that is a path is the
discriminator — and states the modules it runs with (`modules`), each by its path, and, for a
runner of the person's Python, its time limit; it takes its environment from its stage. The
modules every such program has are entries marked `beside`, copied with every program; the monitor
is marked `every_run`, copied beside every run and outside every stage's identity. Every path is
under `femkit/engines/` but `core/process.py`, which the path rule admits.

Its entry is femkit's own Python program, a module of the checkout started the one way femkit
starts its programs (`dirs.femkit_argv`, envs.md § 7), or a tool's command. Its variables are
those it is given set (`sets`), each value in the core's one grammar (core.md § 2.1), `{work}` the folder the operation that runs
it works in; a file one of them names that the program reads is made empty where there is none
(`files`), so it reads no file of the person's in its place. The checks are declared with their environment
(definitions.md § 5), the server's child with this one: its environment and its module.

The model lives here, beside the catalogue that loads it (definitions.md § 2.1).
"""

from __future__ import annotations

from typing import Annotated

from pydantic import ConfigDict, Field, RootModel, ValidationInfo, model_validator

from femkit.core.schema import Model, check_placeholders, refuse, whole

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


class Program(Model):
    """One femkit program that runs inside an environment (envs.md § 4.4)."""

    describe: str = Field(description="what it does, as a person reads it")
    modules: list[ProgramPath] = Field(default_factory=list, description="for a program a stage's job runs, the "
                                       "modules it runs with beyond those every such program has, each by its path")
    beside: bool = Field(default=False, description="a module every program a stage's job runs has, copied with each")
    every_run: bool = Field(default=False, description="the monitor: copied beside every run, outside every stage's "
                                                       "identity, named by no kind, filler or request")
    environment: str | None = Field(default=None, description="the environment it runs in, by name; none: the one "
                                                               "the operation that runs it acts on — an install's, a "
                                                               "validate's, the probe's control environment")
    module: str | None = Field(default=None, description="femkit's own Python program: a module of the checkout, "
                                                         "run on the environment's `python` with `-P` and the "
                                                         "checkout alone as its import path (envs.md § 7)")
    command: list[str] | None = Field(default=None, min_length=1, description="a tool's command, its arguments "
                                                                              "after it given where it runs")
    timeout: int | None = Field(default=None, gt=0, description="its time limit, in seconds; none: none — a build "
                                                                "takes as long as the machine needs (envs.md § 4.1)")
    sets: dict[str, str] = Field(default_factory=dict, description="variables it is given, each with its value; "
                                 "`{work}` is the folder the operation that runs it works in",
                                 json_schema_extra={"placeholders": sorted(PLACES)})
    files: list[str] = Field(default_factory=list, description="of `sets`, each variable whose value is a file the "
                                                               "program reads: made empty where there is none, so it "
                                                               "reads no file of the person's in its place")

    @model_validator(mode="after")
    def _one_entry(self) -> "Program":
        problems: list[tuple[tuple, str]] = []
        if (self.module is None) == (self.command is None) and not self.by_path():
            problems.append(((), "a program an operation starts is femkit's own `module` or a tool's `command`: "
                                 "one of the two"))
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
        return self.module is None and self.command is None and self.environment is None and not self.sets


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
                    problems.append(((name,), "a program a stage's job runs is keyed by its path and states no "
                                              "`module`, `command`, `environment` or `sets`: it runs in its stage's"))
                for i, path in enumerate([name, *program.modules]):
                    if held is not None and not held(path):
                        problems.append(((name, *(("modules", i - 1) if i else ())), f"{path!r} is no file of "
                                         f"femkit/engines/ nor {OUTSIDE}"))
            elif program.modules or program.beside or program.every_run:
                problems.append(((name,), "`modules`, `beside` and `every_run` are a program a stage's job runs, "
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
