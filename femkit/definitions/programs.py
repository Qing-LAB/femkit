"""`femkit/data/programs.toml` (envs.md § 5; workflow.md § 2.1): every femkit program that runs
inside an environment, declared once, in one shape. One an operation starts is keyed by its name
and states its entry — femkit's own `module` or a tool's `command`, or neither where its command is
declared elsewhere (an environment's own version command) or it starts none (a source's download),
its time limit alone declared — the environment it runs in, its time limit and the variables it
is given beyond the clean start every command inside an environment begins from
(`femkit/data/process.toml`, envs.md § 5). One a stage's job runs, and one an environment's check
runs, is keyed by its path from `femkit/engines/` alone — the key is its one name, and a key that is
a path is the discriminator — and states the modules it runs with (`modules`), each by its path,
and, for a runner of the person's Python, its time limit; it takes its environment from its stage,
or from the environment whose check runs it. The modules every program a run carries has are
entries marked `beside`, copied with every program; the monitor is marked `every_run`, copied
beside every run. Every path is under `femkit/engines/` but those `OUTSIDE` names, which the path
rule admits.

Every file a run holds of femkit's is an entry of its own, keyed by its path — each module a program
names among them — and carries its `version`: a serial number that only goes up, the date it was
raised, and the SHA-256 of its own file and of nothing else (workflow.md § 2.1; ADR 0036). A stage
records the serial and date of each entry its folder runs beside what it is made from, never in it;
a basic test holds each version to its file. The filters every reader takes of the registry are
here, once: the programs by their paths (`paths`), those beside every program (`beside`), the
monitor (`monitor`), and what every folder holds whatever it runs (`always`).

Its entry is femkit's own Python program, a module of the checkout started the one way femkit
starts its programs (`dirs.femkit_argv`, envs.md § 5.5), or a tool's command. Its variables are
those it is given set (`sets`), each value in the core's one grammar (core.md § 2.1), `{work}` the folder the operation that runs
it works in; a file one of them names that the program reads is made empty where there is none
(`files`), so it reads no file of the person's in its place. A program keyed by its path is started
the same one way, as the module its path names (`module_of`).

The model lives here, beside the catalogue that loads it (definitions.md § 2.1).
"""

from __future__ import annotations

import datetime
from pathlib import PurePosixPath
from typing import Annotated, Iterable, Mapping

from pydantic import ConfigDict, Field, RootModel, ValidationInfo, model_validator

from femkit.core.schema import SHA256, Model, check_placeholders, matching, refuse, whole
from femkit.core.sentence import Sentence, one_of, say
from femkit.definitions.stages import file_of

#: A program's name: the key a caller reads it by.
NAME = r"[a-z][a-z0-9_-]*"
#: A program's path from `femkit/engines/` — or the one path the rule admits outside it — the key of
#: one a stage's job runs, and the shape of every module it runs with (workflow.md § 2.1).
PATH = r"[a-z][a-z0-9_]*(?:/[a-z][a-z0-9_]*)*\.py"
#: The paths outside `femkit/engines/` the path rule admits, from the femkit package: the
#: standard-library modules every program a run carries has (framework.md § 1).
OUTSIDE = ("core/process.py", "core/clock.py", "core/sentence.py")
ProgramName = Annotated[str, Field(pattern=whole(f"(?:{NAME})|(?:{PATH})"))]
ProgramPath = Annotated[str, Field(pattern=whole(PATH))]


def is_path(key: str) -> bool:
    """Whether a key of `programs.toml` is a program's path — one a stage's job or a check runs."""
    return key.endswith(".py")


def module_of(path: str) -> str:
    """The module a program keyed by ``path`` is, as femkit starts it from its checkout
    (`dirs.femkit_argv`): `ngsolve/checks/hcurl.py` is `femkit.engines.ngsolve.checks.hcurl`, a path
    `OUTSIDE` names one of the femkit package's own."""
    return ".".join(("femkit", *(() if path in OUTSIDE else ("engines",)), *path.removesuffix(".py").split("/")))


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
        return self.module is None and self.command is None and self.environment is None and not self.sets \
            and self.version is not None


class ProgramList(RootModel[dict[ProgramName, Program]]):
    """`programs.toml`: each program by its name. Its validation context may hold `modules`,
    whether a module is one of the checkout, and `engines`, whether a path names a file: given,
    each program's module is there, and each path names a file. The environments it names, and
    the modules they provide, are a check between files (`placed`)."""

    model_config = ConfigDict(frozen=True)

    @model_validator(mode="after")
    def _references(self, info: ValidationInfo) -> "ProgramList":
        context = info.context or {}
        there, held = context.get("modules"), context.get("engines")
        problems: list[tuple[tuple, Sentence]] = []
        for name, program in self.root.items():
            if is_path(name):
                if not program.by_path():
                    problems.append(((name,), say("a file a run holds is keyed by its path, states its {version}, and "
                                                  "states no {fields}: it runs in its stage's", version="version",
                                                  fields=one_of(["module", "command", "environment", "sets"]))))
                if held is not None and not held(name):
                    problems.append(((name,), say("{name} is no file of {folders}", name=name,
                                                  folders=one_of(["femkit/engines/", *OUTSIDE]))))
                problems += [((name, "modules", i), say("{path} is no entry of its own: each module is one, keyed by its "
                                                        "path, with its version", path=path))
                             for i, path in enumerate(program.modules) if path not in self.root]
            elif program.modules or program.beside or program.every_run or program.version is not None:
                problems.append(((name,), say("{fields} are a file a run holds, keyed by its path",
                                              fields=["modules", "beside", "every_run", "version"])))
            if there is not None and program.module is not None and not there(program.module):
                problems.append(((name, "module"), say("{module} is no module of femkit's checkout",
                                                       module=program.module)))
        if sum(p.every_run for p in self.root.values()) > 1:
            problems.append(((), say("more than one program marked {every_run}: the monitor is one",
                                     every_run="every_run")))
        every = always(self.root)
        for name in paths(self.root):
            problems += [((name,), say("{first} and {second} would lie in its folder as {file}", first=a, second=b,
                                       file=file_of(a)))
                         for a, b in same_name([*reached(self.root, [name]), *every])]
        refuse("ProgramList", problems)
        return self


def placed(registry: Mapping[str, Program], environments: Iterable[str],
           provided: Iterable[str] = ()) -> list[tuple[tuple, Sentence]]:
    """Each program of ``registry`` that names an environment none of ``environments`` is, and each
    file a run holds named like a module of ``provided`` — each module an environment provides, as
    `import` names it — which a program started beside it would import in its place (jobs.md § 1.1,
    the path rule), at its key: a check between `programs.toml` and the environments
    (definitions.md § 2.2)."""
    names, tops = set(environments), {m.split(".")[0] for m in provided}
    return [((name, "environment"), say("{environment} is no environment (they are: {environments})",
                                        environment=p.environment, environments=sorted(names)))
            for name, p in registry.items() if p.environment is not None and p.environment not in names] + \
           [((name,), say("{file} is named like the module {module}, which an environment provides: a program beside "
                          "it would import this file in its place", file=file_of(name),
                          module=PurePosixPath(name).stem))
            for name in paths(registry) if PurePosixPath(name).stem in tops]


def paths(registry: Mapping[str, Program]) -> dict[str, Program]:
    """Each program of ``registry`` keyed by its path — one a stage's job or a check runs, and each
    module they run with — in its order."""
    return {n: p for n, p in registry.items() if is_path(n)}


def beside(registry: Mapping[str, Program]) -> list[str]:
    """The modules every program a run carries has, by their paths: those marked `beside`."""
    return [n for n, p in paths(registry).items() if p.beside]


def monitor(registry: Mapping[str, Program]) -> list[str]:
    """The program that watches every run and makes nothing, by its path: the one marked
    `every_run` (jobs.md § 4.3)."""
    return [n for n, p in paths(registry).items() if p.every_run]


def always(registry: Mapping[str, Program]) -> list[str]:
    """What every folder that runs femkit's programs holds, whatever it runs: those `beside`, then
    the monitor (workflow.md § 2.1)."""
    return [*beside(registry), *monitor(registry)]


def reached(registry: Mapping[str, Program], named: Iterable[str]) -> list[str]:
    """Every path the programs ``named`` reach by their entries' `modules`: each program, then each
    module its own file imports, then theirs in turn, each once, in the order first met (workflow.md
    § 2.1) — what a folder that runs them holds beside the modules every such program has. A path
    the registry lacks ends its chain; its loading and `job prepare` refuse it."""
    out: dict[str, None] = {}
    waiting = list(reversed(list(named)))
    while waiting:
        path = waiting.pop()
        if path in out:
            continue
        out[path] = None
        entry = registry.get(path)
        waiting += reversed(entry.modules if entry is not None else [])
    return list(out)


def same_name(paths: Iterable[str]) -> list[tuple[str, str]]:
    """Each two of ``paths`` one folder would hold under one name, its file's last name
    (workflow.md § 2.1): each later path with the first of that name."""
    first: dict[str, str] = {}
    return [(path, first[file_of(path)]) for path in dict.fromkeys(paths)
            if first.setdefault(file_of(path), path) != path]
