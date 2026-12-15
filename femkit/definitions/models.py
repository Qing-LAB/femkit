"""Schema models of the shipped definitions (definitions.md).

Each class is the one home of its fields: type, default, allowed values and
description. `femkit schema docs` renders the format pages, `docs/formats/`, from them.
"""

from __future__ import annotations

import functools
import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Annotated, Any, Iterable, Literal, Mapping

from pydantic import (AfterValidator, ConfigDict, Field, FiniteFloat, PositiveInt, RootModel, ValidationInfo,
                      field_validator, model_validator)

from femkit.core.schema import (SHA256, Model, check_placeholders, closed, matching, placeholders, refuse,
                                 templated)
from femkit.core.sentence import Sentence, one_of, say, spoken
from femkit.definitions.meshers import EngineRoute
from femkit.definitions.stages import GIVES
from femkit.definitions.programs import PATH as PROGRAM_PATH, is_path, paths, reached
from femkit.engines import GENERIC
from femkit.engines.toolchain import LANGUAGES

# ------------------------------------------------- channels.txt and control.txt

_PYTHON_PIN = re.compile(r"^python\s*=\s*(\d+\.\d+)$")


class ControlDefinition(Model):
    """`femkit/data/channels.txt` and `control.txt` — the channel order, and the control
    environment's packages as `conda create --file` reads them (definitions.md § 3)."""

    channels: list[str] = Field(min_length=1, description="channels.txt: the channel order every environment is "
                                                          "solved with, one bare channel name a line")
    dependencies: list[str] = Field(min_length=1, description="control.txt: conda package constraints; exactly "
                                                              "one `python=X.Y`")

    @field_validator("channels")
    @classmethod
    def _bare_names(cls, channels: list[str]) -> list[str]:
        if any(not c or c != c.strip() or " " in c or c.startswith("#") for c in channels) \
                or len(set(channels)) != len(channels):
            raise ValueError(say("one bare channel name a line, none repeated: the install script passes each line "
                                 "to the manager as it stands, so a blank line, a space or a comment would be a "
                                 "channel"))
        return channels


    @field_validator("dependencies")
    @classmethod
    def _one_python(cls, deps: list[str]) -> list[str]:
        pins = [d for d in deps if _PYTHON_PIN.match(d)]
        if len(pins) != 1:
            raise ValueError(say("needs exactly one {pin} line: it is the Python minor every environment shares",
                                 pin="python=X.Y"))
        return deps

    @property
    def python_minor(self) -> str:
        return next(_PYTHON_PIN.match(d).group(1) for d in self.dependencies if _PYTHON_PIN.match(d))


# ---------------------------------------------------------- engine environment

_COMMIT = re.compile(r"[0-9a-f]{40}")
_ID = re.compile(r"[a-z][a-z0-9-]*")

Id = Annotated[str, matching(_ID)]


def _relative_path(text: str) -> str:
    p = PurePosixPath(text)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise ValueError(say("{text} must be a relative path inside the tree", text=text))
    return text


RelativePath = Annotated[str, AfterValidator(_relative_path)]

#: A package's name, as conda writes it: what a constraint begins with (`CONSTRAINT`).
PACKAGE = r"[A-Za-z0-9][A-Za-z0-9._-]*"


#: Why a record is test tooling a plain install leaves out (envs.md § 3.7): its one field on
#: every record kind — a conda package's, a pip package's, a step's — never a second list.
OPT_IN = "why a plain install leaves it out: a developer tool, installed only with `--with-dev-tools`"


class OptInPackage(Model):
    """A package a plain install leaves out (envs.md § 3.7): the record a bare constraint becomes
    once it states `opt_in`."""

    spec: str = Field(min_length=1, description="the package as its installer reads it: a conda constraint, or "
                                                "pip's requirement")
    opt_in: str = Field(min_length=1, description=OPT_IN)

    @property
    def name(self) -> str:
        """The package's name, as its installer records it in the prefix: the constraint's name."""
        return package_name(self.spec)


class Packages(Model):
    conda: list[str | OptInPackage] = Field(
        default_factory=list, description="conda packages the manager solves; one with `opt_in` is left out, "
                                          "added only with `--with-dev-tools`")
    pip: list[str | OptInPackage] = Field(
        default_factory=list, description="packages from pip: only developer tools, each with `opt_in`, added by "
                                          "the environment's pip with `--with-dev-tools`")
    mpi: list[Annotated[str, matching(PACKAGE)]] = Field(
        default_factory=list, description="libraries taken as the build of the MPI the environment runs on, each by "
                                          "its name and listed nowhere else; only with a `[toolchain.mpi]`",
        json_schema_extra={"doc": "envs.md § 3.3"})
    forbid: list[str] = Field(
        default_factory=list, description="package families that must be absent from the solved lock"
    )
    includes: list[str] = Field(
        default_factory=list, description="the tool environments whose package list it holds too, each by its name: "
                                          "solved with its own, each pin written once, in that tool's own file; it "
                                          "never writes one of their packages again",
        json_schema_extra={"doc": "envs.md § 3.2"})

    @field_validator("pip")
    @classmethod
    def _no_pip(cls, pip: list[str | OptInPackage]) -> list[str | OptInPackage]:
        if any(isinstance(p, str) for p in pip):
            raise ValueError(say("femkit installs nothing with pip — but an opt-in record of test tooling, {record}: "
                                 "what pip installs sits outside the solve; take each from conda-forge, or build it",
                                 record='{ spec = "…", opt_in = "…" }'))
        return pip

    @property
    def solved(self) -> list[str]:
        """The conda constraints a plain install solves: every one but an opt-in record's."""
        return [c for c in self.conda if isinstance(c, str)]

    @property
    def plain(self) -> "Packages":
        """The packages of a plain install, opt-in records left out: what its install fingerprint
        covers (envs.md § 6.1) — the lists it includes among them, as the catalogue builds it."""
        return Packages(conda=self.solved, pip=[], forbid=self.forbid)

    @property
    def opted(self) -> list[tuple[Literal["conda", "pip"], OptInPackage]]:
        """Each opt-in package, with the installer that puts it into the prefix, in the order the
        dev-tools task installs them: conda's, then pip's (envs.md § 3.7)."""
        return [("conda", c) for c in self.conda if isinstance(c, OptInPackage)] + \
            [("pip", p) for p in self.pip if isinstance(p, OptInPackage)]


#: A variable a step's hook sets, or the clean start's step variables (envs.md § 5).
VARIABLE_NAME = r"[A-Za-z_][A-Za-z0-9_]*"
#: The one placeholder a hook's or a step variable's value may name: the environment's prefix.
PREFIX_ONLY = frozenset({"prefix"})


def _prefix_values(values: dict[str, str]) -> dict[str, str]:
    for value in values.values():
        check_placeholders(value, PREFIX_ONLY)
    return values


PrefixValues = Annotated[dict[Annotated[str, matching(VARIABLE_NAME)], str], AfterValidator(_prefix_values),
                         Field(json_schema_extra={"placeholders": sorted(PREFIX_ONLY)})]


class OptInStep(Model):
    """`[[steps]]` — what an environment's packages alone cannot put down, a browser download (envs.md
    § 3.7): its words, run inside the prefix through the manager's own `run`, the activation hook it
    leaves, and the file whose presence says its work is whole. Only test tooling: a plain install runs no
    step, so each states `opt_in`."""

    argv: list[str] = Field(min_length=1, description="the command, word by word, run inside the prefix through "
                                                      "the manager's own `run`; no shell string")
    hook: PrefixValues = Field(default_factory=dict, description="variables the step runs with, and the "
                                                                 "environment's activation sets from then on; "
                                                                 "`{prefix}` is its folder")
    leaves: RelativePath = Field(description="the file in the prefix that exists once the step's work is whole, by "
                                             "its path; `*` matches within one part of it")
    opt_in: str = Field(min_length=1, description=OPT_IN)


class Provides(Model):
    executables: list[str] = Field(default_factory=list, description="executables the install's audit step finds in "
                                                                     "the prefix, beyond its toolchain's tools, which "
                                                                     "the toolchain step proves")
    modules: list[str] = Field(default_factory=list, description="Python modules the install's audit step imports")


#: A language a toolchain may name: the one list's, `engines/toolchain.py`'s `LANGUAGES`.
LanguageName = Literal[tuple(LANGUAGES)]

LAUNCH_PLACEHOLDERS = frozenset({"ranks"})


def _launcher(argv: list[str]) -> list[str]:
    """How a program starts on several ranks (envs.md § 3.3): not empty, and passes {ranks}."""
    if not argv:
        raise ValueError(say("an empty launch line starts nothing"))
    for arg in argv:
        check_placeholders(arg, LAUNCH_PLACEHOLDERS)
    if not any("{ranks}" in a for a in argv):
        raise ValueError(say("the launch line must pass {ranks}, or every program runs on the wrong number of processes",
                             ranks="{ranks}"))
    return argv


Launcher = Annotated[list[str], AfterValidator(_launcher),
                     Field(json_schema_extra={"placeholders": sorted(LAUNCH_PLACEHOLDERS)})]


class Mpi(Model):
    """`[toolchain.mpi]` — the MPI the environment runs on (envs.md § 3.3): solved into it, each
    library its `[packages] mpi` lists taken as this MPI's build, its wrappers proven on two ranks
    before any source is fetched, and its launch line what starts a program of the environment on
    several ranks."""

    packages: list[str] = Field(min_length=1, description="conda constraints: the MPI itself")
    build: str = Field(min_length=1, description="the build string each library an environment lists in "
                                                 "`[packages] mpi` is taken at; `*` matches any text")
    wrappers: dict[LanguageName, str] = Field(min_length=1, description="the MPI compiler wrapper, by its language, "
                                                                        "at least one: the toolchain check builds a "
                                                                        "program with each and runs it on two ranks")
    launch: Launcher = Field(description="how a program starts on several ranks — a check, the toolchain check's "
                                         "program, a job — `{ranks}` their number")

    def taken(self, libraries: Iterable[str]) -> list[str]:
        """Each of ``libraries`` as the conda constraint that takes this MPI's build of it:
        `<name>=*=<build>`."""
        return [f"{name}=*={self.build}" for name in libraries]


class Fortran(Model):
    """`[toolchain] fortran` — what holds every prebuilt Fortran library to what the toolchain's
    Fortran compiler reads (envs.md § 3.3): the compiler's package, whose pin in the toolchain's
    `packages` sets the limit, and the runtime library every Fortran package names, held below that
    pin's next major."""

    compiler: str = matching(PACKAGE, description="the Fortran compiler's conda package, pinned to a version in "
                                                  "`packages`: its major sets the limit")
    runtime: str = matching(PACKAGE, description="the runtime library every Fortran package names, held below the "
                                                 "next major of the compiler's pin")


class Toolchain(Model):
    """`[toolchain]` — the compilers and build tools this environment's builds use, and the MPI it
    runs on if it has one: solved into it and proven before any source is fetched (envs.md § 3.3).
    Each environment declares its own, so one engine's compilers or MPI never hold another's."""

    packages: list[str] = Field(description="conda constraints: the compilers, the sysroot and every tool a "
                                            "build calls, solved with the environment's packages")
    tools: list[str] = Field(description="executables a build calls; each must resolve inside the prefix")
    compilers: dict[LanguageName, str] = Field(min_length=1, description="the variable the activation sets to "
                                                                         "each language's compiler, at least one, by "
                                                                         "its language")
    fortran: Fortran | None = Field(default=None, description="the Fortran compiler's package, whose pin sets the "
                                                              "Fortran libraries' limit, and the runtime held below "
                                                              "it; only, and always, where `compilers` names "
                                                              "fortran", json_schema_extra={"doc": "envs.md § 3.3"})
    killed: list[str] = Field(default_factory=list, description="what its compiler driver prints when a compiler it "
                                                                "started is ended by SIGKILL, each as measured: a "
                                                                "step whose log holds one is killed",
                              json_schema_extra={"doc": "envs.md § 2.3"})
    mpi: Mpi | None = Field(default=None, description="the MPI the environment runs on; absent: it runs on "
                                                      "none")

    @model_validator(mode="after")
    def _languages(self) -> "Toolchain":
        problems: list[tuple[tuple, Sentence]] = []
        if self.mpi is not None and set(self.mpi.wrappers) - set(self.compilers):
            problems.append(((), say("{wrappers}: a wrapper for a language the toolchain has no compiler for",
                                     wrappers="mpi.wrappers")))
        if "fortran" in self.compilers and self.fortran is None:
            problems.append((("fortran",), say("a Fortran toolchain names the package whose pin sets its Fortran "
                                               "libraries' limit, and the runtime held below it: {form}",
                                               form='fortran = { compiler = "…", runtime = "…" }')))
        elif "fortran" not in self.compilers and self.fortran is not None:
            problems.append((("fortran",), say("{compilers} names no fortran: there is no Fortran compiler whose pin "
                                               "would set a limit", compilers="compilers")))
        elif self.fortran is not None and self.fortran_major is None:
            problems.append((("packages",), say("a Fortran toolchain pins {compiler} to a version, e.g. {example}: its "
                                                "Fortran libraries' limit follows from it", compiler=self.fortran.compiler,
                                                example=f"{self.fortran.compiler}=14.4")))
        refuse(type(self).__name__, problems)
        return self

    @property
    def fortran_major(self) -> int | None:
        """The major version the Fortran compiler's pin names; None without one, or where it is not
        pinned."""
        if self.fortran is None:
            return None
        for spec in self.packages:
            if found := re.fullmatch(rf"{re.escape(self.fortran.compiler)}=(\d+)(?:\.[\w.*]+)?", spec):
                return int(found.group(1))
        return None

    @property
    def limits(self) -> list[str]:
        """What keeps every prebuilt Fortran library readable by this compiler (envs.md
        § 3.3): a library's Fortran module files are read only by the compiler series that wrote
        them or a newer one, and each Fortran package names the runtime its compiler needs, so that
        runtime held below the next major of the compiler's pin holds them all —
        `libgfortran5<15` for `gfortran_linux-64=14.4`. None without Fortran."""
        return [f"{self.fortran.runtime}<{self.fortran_major + 1}"] if self.fortran else []

    def solved(self, libraries: Iterable[str]) -> list[str]:
        """What it adds to its environment's solve: its packages and its Fortran limit; with its MPI
        part, the MPI, and each of ``libraries`` as the MPI's build."""
        return [*self.packages, *self.limits, *(self.mpi.packages + self.mpi.taken(libraries) if self.mpi else [])]


class SourceArchive(Model):
    id: Id = Field(description="the source's ID, referenced by builds as `{source:<id>}`")
    archive: str = Field(description="URL of the archive of exactly `commit`")
    sha256: str = matching(SHA256, description="SHA-256 of the archive")
    commit: str = matching(_COMMIT, description="the upstream commit the archive holds")
    release: str = Field(description="the upstream release name of that commit")
    into: RelativePath = Field(description="where the archive is unpacked, under the prefix's source tree")
    version_text: str | None = Field(
        default=None, description="stands in for `git describe` where the build asks git for a version"
    )


@dataclass(frozen=True)
class FrameworkOption:
    """A CMake cache entry the framework sets on every build: its type and its value, `{prefix}`,
    `{rpath}` (the build's, under the prefix) and `{cuda_architectures}` filled when it is
    configured; ``cuda``: set only on a build compiled for CUDA."""

    type: str
    value: str
    cuda: bool = False


# The options the framework owns (envs.md § 3.4): each it sets, in order, and those it leaves
# at CMake's own default (None). A definition may declare none of them.
FRAMEWORK_OPTIONS: dict[str, FrameworkOption | None] = {
    "CMAKE_BUILD_TYPE": FrameworkOption("STRING", "Release"), "BUILD_TESTING": FrameworkOption("BOOL", "ON"),
    "CMAKE_INSTALL_PREFIX": FrameworkOption("PATH", "{prefix}"), "CMAKE_PREFIX_PATH": FrameworkOption("PATH", "{prefix}"),
    "CMAKE_FIND_ROOT_PATH": FrameworkOption("PATH", "{prefix}"),
    "CMAKE_FIND_ROOT_PATH_MODE_PACKAGE": FrameworkOption("STRING", "ONLY"),
    "CMAKE_FIND_ROOT_PATH_MODE_LIBRARY": FrameworkOption("STRING", "ONLY"),
    "CMAKE_FIND_ROOT_PATH_MODE_INCLUDE": FrameworkOption("STRING", "ONLY"),
    "CMAKE_FIND_ROOT_PATH_MODE_PROGRAM": FrameworkOption("STRING", "ONLY"),
    "CMAKE_FIND_USE_PACKAGE_REGISTRY": FrameworkOption("BOOL", "OFF"),
    "CMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY": FrameworkOption("BOOL", "OFF"),
    "CMAKE_INSTALL_RPATH_USE_LINK_PATH": FrameworkOption("BOOL", "ON"),
    "CMAKE_INSTALL_RPATH": FrameworkOption("STRING", "{rpath}"),
    "CMAKE_CUDA_ARCHITECTURES": FrameworkOption("STRING", "{cuda_architectures}", cuda=True),
    "CMAKE_GENERATOR": None, "CMAKE_BUILD_RPATH": None, "CMAKE_SKIP_RPATH": None,
    "CMAKE_SKIP_INSTALL_RPATH": None, "CMAKE_FIND_PACKAGE_NO_PACKAGE_REGISTRY": None,
    "CMAKE_EXPORT_NO_PACKAGE_REGISTRY": None,
}

BUILD_OPTION_PLACEHOLDERS = frozenset({"prefix", "source", "build"})


def _option_value(value: Any) -> bool | int | float | str:
    if not isinstance(value, (bool, int, float, str)):
        raise ValueError(say("a CMake option is a boolean, a number or text"))
    return value


OptionValue = Annotated[Any, AfterValidator(_option_value)]


class Build(Model):
    id: Id = Field(description="the build's ID")
    source: Id = Field(description="the source it builds")
    after: list[Id] = Field(default_factory=list, description="builds that must be installed first")
    cuda_architectures: bool = Field(default=False, description="in the CUDA environment, compiled for "
                                                                "`build.cuda_architectures`")
    rpath: list[RelativePath] = Field(default_factory=list, description="install RPATH entries, relative to the prefix")
    options: dict[str, OptionValue] = Field(
        default_factory=dict,
        description="CMake cache entries; a boolean becomes BOOL, anything else STRING. "
        "Strings may use placeholders",
        json_schema_extra={"placeholders": sorted(BUILD_OPTION_PLACEHOLDERS)},
    )
    cuda_options: dict[str, OptionValue] = Field(
        default_factory=dict,
        description="CMake cache entries added in the CUDA environment; in the other, booleans among them are set "
                    "false",
        json_schema_extra={"placeholders": sorted(BUILD_OPTION_PLACEHOLDERS)},
    )

    @model_validator(mode="after")
    def _one_place_per_option(self) -> "Build":
        both = sorted(set(self.options) & set(self.cuda_options))
        if both:
            raise ValueError(say("in both {options} and {cuda_options}: {both}", options="options",
                                 cuda_options="cuda_options", both=both))
        return self

    @field_validator("options", "cuda_options")
    @classmethod
    def _options(cls, options: dict) -> dict:
        owned = sorted(set(options) & FRAMEWORK_OPTIONS.keys())
        if owned:
            raise ValueError(say("options femkit sets itself cannot be declared: {owned}", owned=owned))
        for key, value in options.items():
            if isinstance(value, str):
                try:
                    check_placeholders(value, BUILD_OPTION_PLACEHOLDERS)
                except ValueError as exc:
                    raise ValueError(say("{key}: {why}", key=key, why=exc.args[0])) from None
        return options


CHECK_PLACEHOLDERS = frozenset({"prefix", "work", "ranks", "threads"})
#: A command check's `run`: the environment's own `python`, then, at `RUNS`, its program by its key in
#: `programs.toml`, then its arguments (envs.md § 6.2).
PYTHON = "python"
RUNS = 1
#: What a check runs on, each a field of the check and the quantity its reader reports of the run:
#: the runner compares the two (envs.md § 6.3), so `expect` never names them.
RUN_QUANTITIES = ("ranks", "threads")


class Expectation(Model):
    """What one quantity must be. At least one bound is given; a bound is a finite number, since
    an infinite one would bound nothing."""

    min: FiniteFloat | None = Field(default=None, description="the smallest value allowed")
    max: FiniteFloat | None = Field(default=None, description="the largest value allowed")
    equals: FiniteFloat | int | str | None = Field(default=None, description="the exact value required")

    @model_validator(mode="after")
    def _some_bound(self) -> "Expectation":
        if self.min is None and self.max is None and self.equals is None:
            raise ValueError(say("states no bound: give {bounds}", bounds=one_of(["min", "max", "equals"])))
        return self


class Check(Model):
    """One bounded calculation and the numbers it must produce (envs.md § 6.2)."""

    id: Id = Field(description="the check's ID")
    kind: Literal["command", "ctest", "pytest"] = Field(description="how it runs", json_schema_extra={"doc": "envs.md § 6.2"})
    run: list[str] | None = Field(default=None, description="command: `python`, its program by its key in "
                                                            "`programs.toml`, and its arguments",
                                  json_schema_extra={"placeholders": sorted(CHECK_PLACEHOLDERS),
                                                     "doc": "envs.md § 6.2"})
    build: Id | None = Field(default=None, description="ctest: the build whose test tree holds the test")
    test: str | None = Field(default=None, description="ctest: the test's name")
    source: Id | None = Field(default=None, description="pytest: the source tree holding the tests")
    tests: list[str] = Field(default_factory=list, description="pytest: the test node IDs, relative to the source tree")
    plugins: list[str] = Field(default_factory=list, description="pytest: modules loaded first, as `-p` plugins "
                               "(e.g. mpi4py.MPI, so MPI starts before the tests import an MPI build)")
    ranks: PositiveInt = Field(default=1, description="MPI ranks")
    threads: PositiveInt = Field(default=1, description="threads per rank")
    read: str = Field(description="the reader ID that turns its output into quantities")
    expect: dict[str, Expectation] = Field(default_factory=dict, description="quantity -> its bounds")
    agree: str | None = Field(default=None, description="the agreement group it belongs to")
    device: bool = Field(default=False, description="uses a GPU: exists only in the CUDA environment, and runs "
                                                    "only with `env validate --gpu`")
    upstream_verdict: bool = Field(default=True, description="ctest: whether the test's own pass or fail counts "
                                                             "beside `expect`; false where it fails for the pinned "
                                                             "libraries")
    timeout: PositiveInt = Field(description="seconds before it is stopped; its reason in a comment beside it",
                                 json_schema_extra={"doc": "envs.md § 6.2"})

    @field_validator("run")
    @classmethod
    def _run(cls, argv: list[str] | None) -> list[str] | None:
        for arg in argv or []:
            check_placeholders(arg, CHECK_PLACEHOLDERS)
        return argv

    @model_validator(mode="after")
    def _kind_fields(self) -> "Check":
        needs = {"command": ("run",), "ctest": ("build", "test"), "pytest": ("source", "tests")}[self.kind]
        problems = [((name,), say("a {kind} check needs {name}", kind=self.kind, name=name)) for name in needs
                    if not getattr(self, name)]
        if self.kind == "command" and self.run and not (len(self.run) > RUNS and self.run[0] == PYTHON
                                                         and re.fullmatch(PROGRAM_PATH, self.run[RUNS])):
            problems.append((("run",), say("a command check runs {python}, then its program by its key in "
                                           "`programs.toml`, its path from {folder}, then its arguments", python=PYTHON,
                                           folder="femkit/engines/")))
        if not self.upstream_verdict and self.kind != "ctest":
            problems.append((("upstream_verdict",), say("only a ctest has an upstream verdict to set aside")))
        problems += [(("expect", name), say("the runner compares the {quantity} the reader reports with the check's own "
                                            "{name}: {expect} does not name them", quantity=spoken(name), name=name,
                                            expect="expect")) for name in RUN_QUANTITIES
                     if name in self.expect]
        refuse(type(self).__name__, problems)
        return self


class CudaPart(Model):
    """`[cuda]` — what the definition's CUDA environment, `<name>-cuda`, adds to it
    (envs.md § 3.5); the other environment is the definition without it."""

    description: str = Field(description="what the CUDA build is for, appended to the description in `env list`")
    packages: list[str] = Field(default_factory=list, description="conda constraints solved only with CUDA")
    executables: list[str] = Field(default_factory=list, description="executables the audit finds only with CUDA")
    killed: list[str] = Field(default_factory=list, description="what its CUDA compiler driver prints when a "
                                                                "compiler it started is ended by SIGKILL, each as "
                                                                "measured: read, in the CUDA environment, beside "
                                                                "the toolchain's", json_schema_extra={
                                                                    "doc": "envs.md § 2.3"})
    sources: list[SourceArchive] = Field(default_factory=list, description="pinned sources only the CUDA environment builds")
    builds: list[Build] = Field(default_factory=list, description="builds only the CUDA environment has; a build of "
                                                                 "the definition may name one in `after`")


class Agreement(Model):
    """Checks that must give the same quantity (envs.md § 6.3)."""

    quantity: str = Field(description="the quantity compared")
    rtol: FiniteFloat = Field(gt=0, description="relative tolerance, element-wise for a list; finite")


#: The folder beside an engine's solve entry that holds one module for each formulation (translation.md
#: § 11).
FORMULATIONS = "formulations"
#: The levels a section of an engine's input lies at, which the grammar places it by (translation.md § 6.4).
SectionLevel = Literal["case", "step", "physics", "group"]


class Parser(Model):
    """An engine's parser (models.md § 9.1): its path in `programs.toml`, and, for an engine whose
    input is a program, its solve entry, `solve`, which runs femkit's main loop (translation.md § 12).
    Where its read runs is the run layer's one table's (jobs.md § 1.3)."""

    path: str = Field(description="its path from femkit/engines/, an entry of `programs.toml`")
    solve: str | None = Field(default=None, description="for an engine whose input is a program, its solve entry, "
                                                        "which runs femkit's main loop, by its path, an entry of "
                                                        "`programs.toml`; the form's command names it `{solve}`",
                              json_schema_extra={"doc": "workflow.md § 2.1"})

    def formulation(self, name: str) -> str | None:
        """The path of the module of the formulation ``name`` beside the solve entry, in its
        `formulations/` folder, the module the entry hands femkit's main loop by the formulation's
        name (translation.md §§ 11, 12.3); None for an engine whose input is no program."""
        return None if self.solve is None else str(PurePosixPath(self.solve).parent / FORMULATIONS / f"{name}.py")

    def gives(self) -> dict[str, str]:
        """Each program the engine gives its stages' commands, by the placeholder that names it
        (`stages.GIVES`, workflow.md § 2.1): `{parser}`, its parser; `{solve}`, its solve entry, where
        its input is a program — none it leaves out."""
        found = dict(zip(GIVES, (self.path, self.solve)))
        return {name: path for name, path in found.items() if path is not None}


def _section() -> Any:
    """A row's section: the section of the engine's input its line goes in, one `[inputs] sections`
    declares (translation.md § 6.2)."""
    return Field(default=None, description="the section of the engine's input its line goes in, one `[inputs] "
                                           "sections` declares; required where it declares them",
                 json_schema_extra={"doc": "translation.md § 6.2"})


class Default(Model):
    """A parameter no field states, with the default the engine's definition declares and why, and,
    where the definition declares its input's sections, the section and the keyword its line goes
    under (translation.md § 6.3)."""

    value: int | float | bool | str = Field(description="its value, in the engine's units")
    why: str = Field(description="why it holds, in words")
    section: str | None = _section()
    keyword: str | None = Field(default=None, min_length=1,
                                description="the engine's keyword its line spells it under; required where `[inputs] "
                                            "sections` is declared", json_schema_extra={"doc": "translation.md § 6.3"})


class ValueTranslation(Model):
    """How one parameter of a condition or source kind, one material property or one constant, in
    femkit's convention, reaches the engine's input (models.md § 9.1): the keyword that holds it, the
    sign its value takes there, and the unit the keyword takes — each written out, none assumed."""

    keyword: str = Field(min_length=1, description="the engine's keyword that holds it")
    sign: Literal[1, -1] = Field(description="the sign femkit's value takes in the keyword: `1`, as femkit states "
                                             "it, or `-1`, negated — written out")
    unit: str = Field(min_length=1, description="the unit the keyword takes, which femkit converts the value into")
    section: str | None = _section()


class WordTranslation(Model):
    """How one of femkit's words — a dimension's meaning, a step's kind, an element — reaches the
    engine's input (models.md § 6.1): the keyword that holds it, and the engine's own word for it, as
    its input writes it."""

    keyword: str = Field(min_length=1, description="the engine's keyword that holds it")
    word: str = Field(min_length=1, description="the engine's own word for it, as its input writes it")
    section: str | None = _section()


class EngineInputs(Model):
    """How an engine's input is written (models.md §§ 6.1, 9.1): its units, the defaults of the
    parameters no field states, the lines every input states and the keywords none states, the
    artifact types a solve of each formulation may write, and how each condition and source kind,
    each material property and constant, each dimension's meaning, step kind and element it takes
    reaches its input from femkit's vocabulary."""

    units: dict[str, str] = Field(description="each base dimension's unit its input is written in")
    conditions: dict[str, dict[str, ValueTranslation]] = Field(
        default_factory=dict, description="each condition kind it takes: each parameter's keyword, sign and unit; "
                                          "one with no row is refused at prep",
        json_schema_extra={"doc": "models.md § 9.1"})
    sources: dict[str, dict[str, ValueTranslation]] = Field(
        default_factory=dict, description="each source kind it takes: each parameter's keyword, sign and unit; "
                                          "one with no row is refused at prep", json_schema_extra={"doc": "models.md § 9.1"})
    properties: dict[str, ValueTranslation] = Field(
        default_factory=dict, description="each material property it takes, by its name in the property list: its "
                                          "keyword, sign and unit", json_schema_extra={"doc": "materials.md § 8"})
    constants: dict[str, ValueTranslation] = Field(
        default_factory=dict, description="each constant of a formulation it takes, by its name there: its keyword, "
                                          "sign and unit", json_schema_extra={"doc": "models.md § 6.1"})
    meanings: dict[str, WordTranslation] = Field(
        default_factory=dict, description="each dimension's meaning it takes: its keyword and its own word; one with "
                                          "no row is refused at prep", json_schema_extra={"doc": "models.md § 6.1"})
    steps: dict[str, WordTranslation] = Field(
        default_factory=dict, description="each step kind it takes: its keyword and its own word; one with no row is "
                                          "refused at prep", json_schema_extra={"doc": "models.md § 6.1"})
    elements: dict[str, dict[int, WordTranslation]] = Field(
        default_factory=dict, description="each element family it writes, by each degree: its keyword and its own "
                                          "word; one with no row is refused at prep",
        json_schema_extra={"doc": "models.md § 6.1"})
    defaults: dict[str, Default] = Field(default_factory=dict, description="each parameter no field states, by its "
                                                                           "handle, with its default and why")
    states: list[str] = Field(default_factory=list, description="what every input states: each value femkit "
                                                                "hands, by its handle (`mesh`, `default:<name>`), "
                                                                "with its line")
    forbids: list[str] = Field(default_factory=list, description="the keywords no input of it states")
    writes: dict[str, list[str]] = Field(default_factory=dict, description="for each formulation, the artifact "
                                                                           "types a solve of it may write")
    sections: dict[str, SectionLevel] = Field(
        default_factory=dict, description="each section of its input, in the order the input holds them, with the "
                                          "level it lies at",
        json_schema_extra={"doc": "translation.md § 6.4"})

    def rows(self) -> list[tuple[tuple, "Translation | Word | Default"]]:
        """Each row of its tables, with its key path: each condition's and source's parameter, each
        property, constant, meaning, step kind, element and default."""
        return [*((("conditions", k, p), t) for k, ps in self.conditions.items() for p, t in ps.items()),
                *((("sources", k, p), t) for k, ps in self.sources.items() for p, t in ps.items()),
                *((("properties", k), t) for k, t in self.properties.items()),
                *((("constants", k), t) for k, t in self.constants.items()),
                *((("meanings", k), w) for k, w in self.meanings.items()),
                *((("steps", k), w) for k, w in self.steps.items()),
                *((("elements", k, d), w) for k, ds in self.elements.items() for d, w in ds.items()),
                *((("defaults", k), d) for k, d in self.defaults.items())]

    @model_validator(mode="after")
    def _sections(self) -> "EngineInputs":
        """Each row's `section` one its closed list declares; where it declares one, each row names
        its section, and each default its keyword too (translation.md §§ 6.2–6.4)."""
        problems: list[tuple[tuple, Sentence]] = []
        for at, row in self.rows():
            if row.section is not None and row.section not in self.sections:
                problems.append(((*at, "section"), say("{section} is no section {sections} declares (they are: "
                                                       "{declared})", section=row.section, sections="sections",
                                                       declared=list(self.sections)) if self.sections else
                                 say("{section} is no section {sections} declares: it declares none",
                                     section=row.section, sections="sections")))
            elif row.section is None and self.sections:
                problems.append(((*at,), say("names no {section}: where {sections} is declared, each row names the one "
                                             "its line goes in", section="section", sections="sections")))
            if isinstance(row, Default) and row.keyword is None and self.sections:
                problems.append(((*at,), say("names no {keyword}: where {sections} is declared, each default names the "
                                             "keyword its line spells it under", keyword="keyword",
                                             sections="sections")))
        refuse("EngineInputs", problems)
        return self


class EnvironmentDefinition(Model):
    """`femkit/data/environments/<name>.toml` — one environment: an engine's, which holds its engine's
    declaration until that has a folder of its own (envs.md § 3.2), or a tool's, which holds none
    (envs.md § 3.6). Which engine an environment is, and which tool runs in it, is the run layer's one
    table's (jobs.md § 1.3)."""

    version_command: list[str] = Field(min_length=1, description="the command, run in the environment, whose last "
                                                                 "line is its version, or what its engine's "
                                                                 "version reader reads")
    version: str = Field(description="what the version command must state")
    control_packages: bool = Field(default=False, description="a tool environment's: the control environment's "
                                   "packages (control.txt), solved with its own",
                                   json_schema_extra={"doc": "envs.md § 3.6"})
    description: str = Field(description="one line for `env list`")
    default: bool = Field(default=False, description="one of the default environments, which `env install` with "
                                                     "`all`, and `env bootstrap`, install")
    thread_variables: list[str] = Field(
        default_factory=list, description="variables set to a run's threads per rank"
    )
    fixed_variables: dict[str, str] = Field(
        default_factory=dict, description="variables set to these values in every check and run"
    )
    toolchain: Toolchain | None = Field(default=None, description="its own compilers, build tools and MPI; "
                                                                   "required with builds",
                                        json_schema_extra={"doc": "envs.md § 3.3"})
    packages: Packages = Field(default_factory=Packages, description="what the manager solves; in the environments "
                                                                     "the catalogue builds, the toolchain's packages "
                                                                     "are added to `conda`")
    provides: Provides = Field(default_factory=Provides, description="what the install's audit step finds inside the prefix")
    cuda: CudaPart | None = Field(default=None, description="what the CUDA environment, `<name>-cuda`, adds; "
                                                             "absent: there is none")
    sources: list[SourceArchive] = Field(default_factory=list, description="pinned source archives")
    builds: list[Build] = Field(default_factory=list, description="CMake builds; each installs after the builds "
                                                                  "its `after` names")
    checks: list[Check] = Field(default_factory=list, description="the checks that prove an install")
    agreements: dict[str, Agreement] = Field(default_factory=dict, description="agreement group -> what must agree")
    steps: list[OptInStep] = Field(default_factory=list, description="what its packages alone cannot put down, each "
                                                                "opt-in test tooling, run inside the prefix only with "
                                                                "`--with-dev-tools`", json_schema_extra={
                                                                    "doc": "envs.md § 3.7"})
    plan: EngineRoute | None = Field(default=None, description="an engine's plan: how its routes realise the mesh and the "
                                                        "kind that realises its solve", json_schema_extra={
                                                            "doc": "definitions.md § 4"})
    parser: Parser | None = Field(default=None, description="an engine's parser: its path, and its solve entry where "
                                                            "its input is a program",
                                  json_schema_extra={"doc": "models.md § 9.1"})
    inputs: EngineInputs | None = Field(default=None, description="how an engine's input is written: its units, "
                                                            "defaults, what each input states, and what a solve "
                                                            "may write", json_schema_extra={
                                                                "doc": "models.md § 6.1"})

    @property
    def proven_toolchain(self) -> Toolchain | None:
        """The toolchain an install proves before any source is fetched: an environment with
        builds has one (envs.md § 3.3); one without builds proves none."""
        return self.toolchain if self.builds else None

    @property
    def cuda_part(self) -> CudaPart:
        """What the CUDA environment adds: the [cuda] part, or nothing."""
        return self.cuda or CudaPart(description="")

    @property
    def tool(self) -> bool:
        """A tool environment: it holds no engine's declaration, so no engine runs in it (envs.md
        § 3.6)."""
        return self.parser is None and self.plan is None and self.inputs is None

    @property
    def holds_python(self) -> bool:
        """It provides Python, on which femkit's own programs run in it: the minor control.txt
        names (definitions.md § 3; envs.md § 3.6)."""
        return "python" in self.provides.executables

    @property
    def held(self) -> frozenset[str]:
        """Every package its recipe declares or pins, by name: its own constraints — the control
        environment's among them where it takes them — and Python, whose minor control.txt pins where
        it provides Python. What goes into it is the recipe's alone (envs.md § 5): a package a
        project declares under one of these names is never delivered (envs.md § 3.6)."""
        specs = [c if isinstance(c, str) else c.spec for c in self.packages.conda]
        names = {CONSTRAINT.match(c).group("name") for c in specs if CONSTRAINT.match(c)}
        return frozenset(names | ({"python"} if self.holds_python else set()))

    @property
    def opted_in(self) -> bool:
        """It declares opt-in records — a package or a step a plain install leaves out — which only
        `--with-dev-tools` takes (envs.md §§ 3.7, 4.1)."""
        return bool(self.packages.opted or self.steps)

    @model_validator(mode="after")
    def _references(self, info: ValidationInfo) -> "EnvironmentDefinition":
        """Every cross-reference within its file, at its key path. Which engine's readers its checks
        may name is a check between files, by the run layer's table (`readers_problems`)."""
        problems: list[tuple[tuple, Sentence]] = []
        problems += self._mpi_problems()
        if self.tool:
            for key in ("toolchain", "sources", "builds", "agreements", "cuda", "thread_variables", "fixed_variables"):
                if getattr(self, key):
                    problems.append(((key,), say("a tool environment has none: it runs no engine")))
            for n, c in enumerate(self.checks):  # no build or source to test, no engine to read with
                if c.kind != "command":
                    problems.append((("checks", n, "kind"), say("a tool environment's checks are commands, not {kind}",
                                                                kind=c.kind)))
                if c.read not in GENERIC:
                    problems.append((("checks", n, "read"), say("no reader {read} for a tool environment, which has no "
                                                                "engine: the generic readers are {generic}",
                                                                read=c.read, generic=sorted(GENERIC))))
        elif self.control_packages:
            problems.append((("control_packages",), say("only a tool environment takes the control environment's "
                                                        "packages; an engine's are its own")))
        for var in sorted(set(self.thread_variables) & set(self.fixed_variables)):
            problems.append((("fixed_variables", var), say("also in {thread_variables}; a variable is in one or the "
                                                           "other", thread_variables="thread_variables")))
        part = self.cuda_part
        own = {"source": {s.id for s in self.sources}, "build": {b.id for b in self.builds}}
        known = {"source": own["source"] | {s.id for s in part.sources},
                 "build": own["build"] | {b.id for b in part.builds}}
        located = {field: [((field, n), i) for n, i in enumerate(getattr(self, field))]
                   + [(("cuda", field, n), i) for n, i in enumerate(getattr(part, field, []))]
                   for field in ("sources", "builds", "checks")}  # each item with its key path, [cuda]'s last
        for items in located.values():
            seen: set[str] = set()
            for where, item in items:
                if item.id in seen:
                    problems.append(((*where, "id"), say("the ID {id} repeats", id=item.id)))
                seen.add(item.id)
        if (self.builds or part.builds) and self.toolchain is None:
            problems.append((("toolchain",), say("an environment with builds declares the toolchain they use")))
        marked = any(b.cuda_architectures or b.cuda_options for b in self.builds) or any(c.device for c in self.checks)
        if self.cuda is None and marked:
            problems.append((("cuda",), say("a build compiled for CUDA, a CUDA option or a device check needs the "
                                            "{cuda} part", cuda="[cuda]")))
        if self.cuda is not None and not (marked or part.packages or part.executables or part.sources or part.builds):
            problems.append((("cuda",), say("adds nothing: its environment would be this one under another name")))
        for n, b in enumerate(part.builds):
            if b.cuda_options:
                problems.append((("cuda", "builds", n, "cuda_options"), say("a {cuda} build exists only in the CUDA "
                                                                            "environment: its options go in {options}",
                                                                            cuda="[cuda]", options="options")))
        # A build of the definition builds the definition's sources, and names [cuda]'s ids only where the CUDA
        # environment alone reads them: in `after` (dropped without CUDA) and in `cuda_options`.
        for where, b in located["builds"]:
            reach = known if where[0] == "cuda" else own
            if b.source not in reach["source"]:
                problems.append(((*where, "source"), say("no source {source} is declared where this build may use it",
                                                         source=b.source)))
            for m, dep in enumerate(b.after):
                if dep not in known["build"]:
                    problems.append(((*where, "after", m), say("no build {build} is declared", build=dep)))
            for field, scope, values in (("options", reach, b.options), ("cuda_options", known, b.cuda_options)):
                for key, value in values.items():
                    if not isinstance(value, str):
                        continue
                    for name, arg in placeholders(value):
                        at = (*where, field, key)
                        if name in known and arg is None:
                            problems.append((at, say("{placeholder} needs an ID: {form}", placeholder="{%s}" % name,
                                                     form="{%s:<id>}" % name)))
                        elif name in known and arg not in scope[name]:
                            problems.append((at, say("{placeholder}: no {kind} {id} is declared where this option may "
                                                     "name it", placeholder="{%s:%s}" % (name, arg), kind=spoken(name),
                                                     id=arg)))
                        elif name not in known and arg is not None:
                            problems.append((at, say("{placeholder}: {name} takes no argument",
                                                     placeholder="{%s:%s}" % (name, arg), name="{%s}" % name)))
        members: dict[str, int] = {}
        for n, c in enumerate(self.checks):
            reach = known if c.device else own  # a check every environment runs uses what every one has
            if c.build is not None and c.build not in reach["build"]:
                problems.append((("checks", n, "build"), say("no build {build} is declared where this check runs",
                                                             build=c.build)))
            if c.source is not None and c.source not in reach["source"]:
                problems.append((("checks", n, "source"), say("no source {source} is declared where this check runs",
                                                              source=c.source)))
            if c.agree is not None:
                if c.agree not in self.agreements:
                    problems.append((("checks", n, "agree"), say("no agreement {agree} is declared", agree=c.agree)))
                members[c.agree] = members.get(c.agree, 0) + 1
        for group in self.agreements:
            if members.get(group, 0) < 2:
                problems.append((("agreements", group), say("an agreement group needs at least two checks")))
        cycle = _cycle({b.id: b.after for b in [*self.builds, *part.builds]})
        if cycle:
            problems.append((("builds",), say("builds depend on each other in a cycle: {cycle}",
                                              cycle=" -> ".join(cycle))))
        refuse(type(self).__name__, problems + self.references(info.context or {}))
        return self

    def readers_problems(self, engine: str, readers: Iterable[str]) -> list[tuple[tuple, Sentence]]:
        """Each check reading by a reader neither generic nor one of ``readers``, those the adapter of
        ``engine`` — the engine the run layer's table runs in it — registers, at its key (envs.md
        § 6.4)."""
        held = set(readers) | GENERIC.keys()
        return [(("checks", n, "read"), say("no reader {read}: the generic readers and {engine}'s are {readers}",
                                            read=c.read, engine=engine, readers=sorted(held)))
                for n, c in enumerate(self.checks) if c.read not in held]

    def references(self, context: Mapping[str, Any]) -> list[tuple[tuple, Sentence]]:
        """What it names of other files, against what ``context`` gives — each check left out where it
        gives none (definitions.md § 2.2): against femkit's `programs`, its parser's path, its solve
        entry, each formulation's module among those its solve entry's chain reaches (workflow.md
        § 2.1; translation.md § 12.3), and each command check's program (envs.md § 5.2); against the
        `environments`' names, the one its parser's read runs in."""
        programs = context.get("programs")
        problems: list[tuple[tuple, Sentence]] = []
        if programs is None:
            return problems
        problems += [(("checks", n, "run"), say("{program} is none of femkit's programs in `programs.toml`",
                                                program=c.run[RUNS]))
                     for n, c in enumerate(self.checks)
                     if c.kind == "command" and c.run and len(c.run) > RUNS and c.run[RUNS] not in paths(programs)]
        if self.parser is None:
            return problems
        problems += [(("parser", key), say("{program} is none of femkit's programs in `programs.toml`", program=path))
                     for key, path in (("path", self.parser.path), ("solve", self.parser.solve))
                     if path is not None and not (is_path(path) and path in programs)]
        if self.parser.solve is None or self.parser.solve not in programs:
            return problems
        chain = reached(programs, [self.parser.solve])
        return problems + [(("inputs", "writes", f), say("its module, {module}, is none of the modules its solve "
                                                         "entry, {entry}, runs with", module=self.parser.formulation(f),
                                                         entry=self.parser.solve))
                           for f in (self.inputs.writes if self.inputs is not None else ())
                           if self.parser.formulation(f) not in chain]

    @property
    def on_mpi(self) -> bool:
        """It runs on an MPI: its toolchain has one (envs.md § 3.3)."""
        return self.toolchain is not None and self.toolchain.mpi is not None

    @property
    def killed(self) -> list[str]:
        """What its compiler drivers print when a compiler they started is ended by SIGKILL, each
        as measured (envs.md § 2.3): its toolchain's — in its CUDA environment with its CUDA part's,
        which `built` adds to them. None without a toolchain, where no build compiles."""
        return self.toolchain.killed if self.toolchain is not None else []

    def _mpi_problems(self) -> list[tuple[tuple, Sentence]]:
        """What is wrong with the MPI it runs on (envs.md § 3.3): libraries taken as an MPI's build
        without one, or listed in `conda` too; a command check on several ranks with no launch line
        to start it."""
        problems: list[tuple[tuple, Sentence]] = []
        if self.packages.mpi and not self.on_mpi:
            problems.append((("packages", "mpi"), say("libraries taken as an MPI's build need a {mpi}: without it the "
                                                      "environment runs on no MPI", mpi="[toolchain.mpi]")))
        conda = {package_name(c if isinstance(c, str) else c.spec) for c in self.packages.conda}
        for n, name in enumerate(self.packages.mpi):
            if name in conda:
                problems.append((("packages", "mpi", n), say("{name} is in {conda} too: list it once, here, where it is "
                                                             "taken as the MPI's build", name=name, conda="conda")))
        for n, c in enumerate(self.checks):
            if c.kind == "command" and c.ranks > 1 and not self.on_mpi:
                problems.append((("checks", n, "ranks"), say("a command on several ranks starts by the launch line of "
                                                             "the MPI its environment runs on, and this one has no "
                                                             "{mpi}", mpi="[toolchain.mpi]")))
        return problems

    def built(self, cuda: bool, included: Iterable[str] = ()) -> "EnvironmentDefinition":
        """One of the definition's two environments (envs.md §§ 3.2, 3.3, 3.5); both solve what its
        toolchain adds — with its MPI, the MPI and its build of each `[packages] mpi` library —
        with its own packages and ``included``, the package lists it includes as their own files
        write them. The CUDA one adds its [cuda] part — packages, executables, its compiler driver's
        lines to its toolchain's, sources, builds and options — and is never a default; the other is
        the definition without it."""
        conda = [*(self.toolchain.solved(self.packages.mpi) if self.toolchain else []), *self.packages.conda,
                 *included]
        part = self.cuda_part
        if cuda:
            update = {
                "default": False, "description": f"{self.description}; {part.description}",
                "packages": self.packages.model_copy(update={"conda": [*conda, *part.packages], "mpi": []}),
                "provides": self.provides.model_copy(update={"executables": [*self.provides.executables,
                                                                             *part.executables]}),
                "toolchain": self.toolchain.model_copy(update={"killed": [*self.toolchain.killed, *part.killed]})
                if self.toolchain is not None else None,
                "sources": [*self.sources, *part.sources],
                "builds": [*(b.model_copy(update={"options": {**b.options, **b.cuda_options}, "cuda_options": {}})
                             for b in self.builds), *part.builds],
                "cuda": None}
        else:
            cuda_builds = {b.id for b in part.builds}
            builds = [b.model_copy(update={"after": [a for a in b.after if a not in cuda_builds],
                                           "cuda_architectures": False,
                                           "options": {**b.options, **{k: False for k, v in b.cuda_options.items()
                                                                       if isinstance(v, bool)}},
                                           "cuda_options": {}})
                      for b in self.builds]
            checks = [c for c in self.checks if not c.device]
            members = {g: sum(c.agree == g for c in checks) for g in self.agreements}
            kept = {g for g, n in members.items() if n >= 2}  # a group left with one check compares nothing
            checks = [c if c.agree is None or c.agree in kept else c.model_copy(update={"agree": None})
                      for c in checks]
            update = {"packages": self.packages.model_copy(update={"conda": conda, "mpi": []}), "builds": builds,
                      "checks": checks, "agreements": {g: a for g, a in self.agreements.items() if g in kept},
                      "cuda": None}
        return self.model_copy(update=update)


def _cycle(graph: dict[str, list[str]]) -> list[str] | None:
    state: dict[str, int] = {}
    path: list[str] = []

    def visit(node: str) -> list[str] | None:
        state[node] = 1
        path.append(node)
        for nxt in graph.get(node, []):
            if state.get(nxt) == 1:
                return path[path.index(nxt):] + [nxt]
            if nxt in graph and state.get(nxt) is None:
                found = visit(nxt)
                if found:
                    return found
        state[node] = 2
        path.pop()
        return None

    for node in graph:
        if state.get(node) is None:
            found = visit(node)
            if found:
                return found
    return None


#: A conda constraint as femkit and a project write one: the package's name, then the version it is
#: held to if any, as conda reads it — `numpy`, `netcdf4=1.7.4`, `scikit-image>=0.24`.
CONSTRAINT = re.compile(rf"(?P<name>{PACKAGE})(?P<version>\s*[=<>!~][^\s]*)?")


def package_name(constraint: str) -> str:
    """The package a constraint names, as its installer records it in the prefix:
    `scikit-image>=0.24` names `scikit-image`; one that does not read as a conda constraint, such
    as pip's requirement, is its own name."""
    found = CONSTRAINT.match(constraint)
    return found.group("name") if found else constraint


def taken(constraints: Iterable[str], held: frozenset[str]) -> list[str]:
    """Those of a project's ``constraints`` an environment takes beside its recipe, in order: each
    whose package the recipe ``held`` neither declares nor pins, under any version — what goes into
    it is the recipe's alone (envs.md §§ 3.6, 5)."""
    return [c for c in constraints if package_name(c) not in held]


# ----------------------------------------------------------------------- kinds

def _manager_argv(*passes: str) -> Any:
    """The type of a manager command that femkit renders with ``passes``: it starts with
    {exe}, passes each of them and names no other placeholder — so a command loads only when
    every value it needs is one femkit gives it (envs.md § 3.8)."""
    own = frozenset({"exe", *passes})

    def check(argv: list[str]) -> list[str]:
        if not argv or argv[0] != "{exe}":
            raise ValueError(say("a manager command starts with {exe}", exe="{exe}"))
        for arg in argv:
            check_placeholders(arg, own)
        missing = [p for p in passes if not any("{%s}" % p in a for a in argv)]
        if missing:
            raise ValueError(say("must pass {missing}", missing=["{%s}" % p for p in missing]))
        return argv

    return Annotated[list[str], AfterValidator(check), Field(json_schema_extra={"placeholders": sorted(own)})]


ManagerArgv = _manager_argv()                    # the version and the queries: the manager alone
NamedArgv = _manager_argv("name")                # a command on one environment, by its name (envs.md § 3.1)
LockArgv = _manager_argv("name", "file")         # a create from a saved lock


def _passing(passes: str) -> Any:
    """The type of a list of words that passes ``passes`` and names no other placeholder: the
    arguments a manager command takes beside its own, or a shell's line."""

    def check(argv: list[str]) -> list[str]:
        for arg in argv:
            check_placeholders(arg, frozenset({passes}))
        if not any("{%s}" % passes in a for a in argv):
            raise ValueError(say("must pass {placeholder}", placeholder="{%s}" % passes))
        return argv

    return Annotated[list[str], AfterValidator(check), Field(json_schema_extra={"placeholders": [passes]})]


ChannelArgs = _passing("channel")                # one declared channel, added to a create
FileArgs = _passing("file")                      # a create's packages from a list, a package a line


class JsonQuery(Model):
    argv: ManagerArgv = Field(description="the command; it prints one JSON object")
    key: str | list[str] = Field(description="the key of the object that holds the answer; a list: the first of "
                                             "them it has, where manager versions differ")


class NamesQuery(JsonQuery):
    """Where the manager says its own name for each environment it lists (envs.md § 3.1)."""

    name: str = Field(description="the key, in each listed environment's entry, of the manager's own name for it; "
                                  "empty outside its folders")


class SettingRefusal(Model):
    """A setting of the person's that nothing femkit's commands carry sets aside (envs.md § 5)."""

    when: bool | str | None = Field(default=None, description="the value refused; none: any value")
    change: str = Field(description="why it is refused, and what you change in the file that holds it")


class Settings(Model):
    """The person's own settings of a manager that change what a create, a delivery or a create from a
    lock puts into an environment, and where the manager says it read each (envs.md § 5)."""

    argv: ManagerArgv = Field(description="prints one JSON object: each place the manager reads settings from, "
                                          "with the settings it read there")
    neutralised: list[str] = Field(default_factory=list, description="the settings femkit's commands set aside, "
                                                                      "by their keys")
    refused: dict[str, SettingRefusal] = Field(default_factory=dict, description="each setting nothing sets aside, by its "
                                        "key: an install is refused before any create while it is set so")

    @model_validator(mode="after")
    def _once(self) -> "Settings":
        both = sorted(set(self.neutralised) & set(self.refused))
        if both:
            raise ValueError(say("{both}: a setting is set aside or refused, never both", both=both))
        return self


ActivationLine = _passing("name")                # a shell's line that enters the environment {name}


class ManagerActivation(Model):
    """The two ways a shell enters a prefix with this manager; this machine's activation.command
    chooses one (config.md § 3.1; envs.md § 5.4)."""

    hook: ManagerArgv = Field(description="the manager's command that prints its bash hook, which a fresh shell "
                                          "evaluates before `with_hook`")
    with_hook: ActivationLine = Field(description="the shell function, e.g. `conda activate {name}`: it "
                                                  "exists once the hook is evaluated, which femkit does first")
    without_hook: ActivationLine = Field(description="the activate script on PATH, `source activate {name}`, "
                                                     "which needs no hook")
    script: str = matching(r"[A-Za-z0-9._-]+",
                           description="the script `without_hook` sources, found on PATH; a run script stops, "
                                       "saying so, where it is not",
                           json_schema_extra={"doc": "jobs.md § 4"})
    active: str = matching(r"[A-Z][A-Z0-9_]*",
                           description="the variable either form sets to the environment's folder, which a run "
                                       "script checks",
                           json_schema_extra={"doc": "jobs.md § 4"})
    executable: str = matching(r"[A-Z][A-Z0-9_]*",
                               description="the variable either form sets to the manager's executable, by which "
                                           "femkit finds the manager",
                               json_schema_extra={"doc": "envs.md § 8.1"})
    hooks: RelativePath | None = Field(default=None, description="the folder in an environment whose scripts the "
                                                                 "manager runs on entering it; none if not measured", json_schema_extra={"doc": "envs.md § 3.8"})

    @property
    def forms(self) -> dict[str, str]:
        """Each form, as an `activation.command` states it — its line's words less `{name}` — by
        which it is: `script`, the activate script on PATH (`without_hook`); `hook`, the shell
        function the manager's own hook defines (`with_hook`) (config.md § 3.1)."""
        return {which: " ".join(word for word in line if word != "{name}")
                for which, line in (("script", self.without_hook), ("hook", self.with_hook))}


class ManagerKind(Model):
    """`femkit/data/managers/<kind>.toml` — how to drive one package manager (envs.md § 3.8).

    The kind's name is the file stem, and is the manager executable's name.
    """

    version: ManagerArgv = Field(description="prints the manager's version")
    version_pattern: str = Field(description="regular expression whose first group is the version in that output")
    root: JsonQuery = Field(description="where the manager's root (base) prefix is")
    platform: JsonQuery | None = Field(
        default=None, description="the platform an environment built by this manager is for, e.g. linux-64", json_schema_extra={"doc": "jobs.md § 9.1"}
    )
    run: NamedArgv = Field(description="runs the command that follows inside the environment {name}")
    activate: ManagerActivation = Field(description="how a shell enters a prefix: the day-to-day entry line, the run script")
    order: PositiveInt = Field(description="its place in the install script's search for a manager, and in "
                                           "femkit's reading of the kinds' variables, lowest first; no two kinds "
                                           "share one", json_schema_extra={"doc": "envs.md § 8.1"})
    environments: JsonQuery = Field(description="every environment the manager lists, by prefix: where femkit asks "
                                                "the prefix of one by its name", json_schema_extra={"doc": "envs.md § 3.1"})
    names: NamesQuery | None = Field(default=None, description="the manager's own name for each environment it "
                                                               "lists; without it, a name is known only in "
                                                               "`envs_dirs`", json_schema_extra={"doc": "envs.md § 3.1"})
    listing: ManagerArgv = Field(description="the same list, plain, for the install script: a row per "
                                             "environment, its name the first word and its prefix the last",
                                 json_schema_extra={"doc": "envs.md § 8.2"})
    envs_dirs: JsonQuery = Field(description="the folders where the manager keeps environments by name, in its "
                                             "order",
                                 json_schema_extra={"doc": "envs.md § 3.1"})
    settings: Settings | None = Field(default=None, description="how to read your manager settings that change "
                                                                "what a create installs, and how each is set aside "
                                                                "or refused",
                                      json_schema_extra={"doc": "envs.md § 5"})
    create: NamedArgv = Field(
        description="creates the environment {name} from packages, overriding your own channels and default "
                    "packages"
    )
    channel: ChannelArgs = Field(description="the arguments that add one channel, e.g. [\"-c\", \"{channel}\"]")
    from_file: FileArgs = Field(description="the arguments by which `create` takes its packages from the list "
                                            "{file}, a package a line: how the install script makes the control "
                                            "environment from control.txt",
                                json_schema_extra={"doc": "envs.md § 8.2"})
    create_from_lock: LockArgv = Field(description="creates the environment {name} from the exact package list in "
                                                   "{file}")
    install: NamedArgv = Field(
        description="installs packages into the environment {name} as it stands, overriding your own channels", json_schema_extra={"doc": "envs.md § 4.1"})
    export_lock: NamedArgv = Field(description="prints the exact package list of the environment {name}, one URL a "
                                               "line")
    remove: NamedArgv = Field(description="removes the environment {name}")
    channels_named: list[Literal["create_from_lock", "remove"]] = Field(
        default_factory=list, description="the commands beside `create` that also name the declared channels")
    timeout: PositiveInt = Field(description="how long femkit waits for one of its queries to the manager — its "
                                             "version, its information, its list of environments — in seconds")
    environment: str = matching(r"[A-Za-z0-9._-]+",
                                description="the folder every environment this manager makes holds, by which a "
                                            "prefix it lists is known for a manager environment",
                                json_schema_extra={"doc": "envs.md § 2.1"})

    @field_validator("version_pattern")
    @classmethod
    def _one_group(cls, pattern: str) -> str:
        try:
            compiled = re.compile(pattern)
        except re.error as exc:
            raise ValueError(say("not a regular expression: {why}", why=Sentence.plain(str(exc)))) from None
        if compiled.groups < 1:
            raise ValueError(say("needs a group that captures the version"))
        return pattern


class Naming(Model):
    """`femkit/data/naming.toml` — every environment's name with the package manager (envs.md § 3.1)."""

    control: str = matching(r"[A-Za-z0-9][A-Za-z0-9._-]*", description="the control environment's name")
    other: str = Field(description="every other environment's name, `{name}` its name in femkit",
                       json_schema_extra={"placeholders": ["name"]})

    @field_validator("other")
    @classmethod
    def _named(cls, text: str) -> str:
        check_placeholders(text, frozenset({"name"}))
        if "{name}" not in text:
            raise ValueError(say("must pass {name}: two environments would have one name", name="{name}"))
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", text.replace("{name}", "x")):
            raise ValueError(say("a name is a letter or digit, then letters, digits, {marks}",
                                 marks=one_of([".", "_", "-"])))
        return text


#: A variable's name, or a pattern of names where `*` stands for any text (envs.md § 5): what the
#: clean start and a scheduler kind's `passes` name.
VARIABLE_PATTERN = r"[A-Za-z_*][A-Za-z0-9_*]*"


def meet(a: str, b: str) -> bool:
    """Whether some variable's name is named by both patterns, each its letters and `*`, any text."""
    @functools.cache
    def from_(i: int, j: int) -> bool:
        if i == len(a) or j == len(b):
            return set(a[i:] + b[j:]) <= {"*"}
        if a[i] == "*":
            return from_(i + 1, j) or from_(i, j + 1)
        if b[j] == "*":
            return from_(i, j + 1) or from_(i + 1, j)
        return a[i] == b[j] and from_(i + 1, j + 1)
    return from_(0, 0)


class ProcessStart(Model):
    """`femkit/data/process.toml` — how every process femkit starts for an environment begins
    (envs.md § 5): the invocation's variables `passes` names, none `removes` names, `PATH` the
    system's, then `sets`. Read by `femkit/envs/start.py` alone, which also writes its lines into the
    install script's data (envs.md § 8)."""

    path: str = matching(r"/[^:]*(:/[^:]*)*", description="`PATH` at the start: the system's own folders, where the "
                                                          "manager's wrapper finds its shell")
    passes: list[Annotated[str, matching(VARIABLE_PATTERN)]] = Field(
        description="the invocation's variables kept, each a name or a pattern of names")
    removes: list[Annotated[str, matching(VARIABLE_PATTERN)]] = Field(
        description="variables never kept, even where `passes` matches them: another Python, environment, "
                    "toolchain or injected library")
    sets: dict[Annotated[str, matching(r"[A-Za-z_][A-Za-z0-9_]*")], str] = Field(
        default_factory=dict, description="variables set at the start, each with its value")
    femkit_sheds: list[Annotated[str, matching(r"[A-Za-z_][A-Za-z0-9_]*")]] = Field(
        default_factory=list, description="what the `femkit` command drops of the shell it is typed in; it keeps "
                                          "the rest, so it sees the machine as you do")
    function: str = Field(description="how a shell function a scheduler needs is passed, `{name}` its name: "
                                      "bash's spelling of an exported function",
                          json_schema_extra={"placeholders": ["name"]})
    step_variables: PrefixValues = Field(
        default_factory=dict, description="folders inside the environment every install step uses, `{prefix}/…`: "
                                          "its temporary folder",
        json_schema_extra={"doc": "envs.md § 5"})

    @model_validator(mode="after")
    def _no_path(self) -> "ProcessStart":
        named = [*self.passes, *self.sets]
        if "PATH" in named:
            raise ValueError(say("{variable} is {path}, the system's own: it is neither passed nor set",
                                 variable="PATH", path="path"))
        idle = [r for r in self.removes if not any(meet(r, p) for p in self.passes)]
        if idle:
            raise ValueError(say("removes {idle}, which no pattern of {passes} takes: a variable no pattern passes is "
                                 "never kept, so the entry removes nothing", idle=idle, passes="passes"))
        return self

    @field_validator("step_variables")
    @classmethod
    def _inside_the_prefix(cls, values: dict[str, str]) -> dict[str, str]:
        outside = [name for name, value in values.items()
                   if not value.startswith("{prefix}/") or ".." in PurePosixPath(value).parts]
        if outside:
            raise ValueError(say("{outside}: each is a folder inside the prefix, {form}, so removing the environment "
                                 "removes it", outside=outside, form="{prefix}/…"))
        return values

    @field_validator("function")
    @classmethod
    def _function(cls, text: str) -> str:
        check_placeholders(text, frozenset({"name"}))
        if "{name}" not in text:
            raise ValueError(say("must pass {name}", name="{name}"))
        return text


#: The job commands a scheduler kind names, by role (jobs.md § 7): send a job, ask
#: one job's state, cancel it, say which cluster answers. A kind with any has `submit`.
SCHEDULER_ROLES = ("submit", "query", "cancel", "cluster")
#: femkit's names for what a scheduler tells a running job (jobs.md § 7); a kind maps
#: its own variables onto these, and a kind with commands maps `id`.
JOB_ROLES = ("id", "ranks", "cores_per_rank", "cores_on_node", "gpus", "nodes")
SchedulerRole = Literal[SCHEDULER_ROLES]
JobRole = Literal[JOB_ROLES]


class SchedulerKind(Model):
    """`femkit/data/schedulers/<kind>.toml` — how to talk to one scheduler (jobs.md § 7).

    A kind with commands is detected on a machine when its `submit` command is found.
    """

    commands: dict[SchedulerRole, str] = Field(
        default_factory=dict,
        description="each command's usual name, which the probe records where it finds, by its role",
    )
    probe: dict[str, str] = Field(
        default_factory=dict,
        description="role -> a command that measures a machine with this scheduler; checked against its reader in "
                    "femkit/schedulers/",
    )
    job_variables: dict[JobRole, str] = Field(
        default_factory=dict,
        description="the variable a job sees — `id` set means the process runs inside a job — by its role",
    )
    passes: list[Annotated[str, matching(VARIABLE_PATTERN)]] = Field(
        default_factory=list,
        description="the variables a job of this kind sees that a clean start passes, each a name or a pattern of "
                    "names — `SLURM_*`", json_schema_extra={"doc": "envs.md § 5"})
    functions: list[Annotated[str, matching(r"[A-Za-z_][A-Za-z0-9_]*")]] = Field(
        default_factory=list,
        description="the shell functions a job needs passed, by name, such as `module`, which a preamble's "
                    "`module load` calls",
        json_schema_extra={"doc": "envs.md § 5"})
    interactive: str | None = Field(
        default=None,
        description="the command that opens an interactive allocation, offered on a login node; never with a "
                    "partition",
    )

    @model_validator(mode="after")
    def _roles(self) -> "SchedulerKind":
        if self.commands and "submit" not in self.commands:
            raise ValueError(say("a kind with commands names its submit command"))
        if self.commands and "id" not in self.job_variables:
            raise ValueError(say("a kind with commands declares {key}", key="job_variables.id"))
        return self


#: Where a process runs on a machine (jobs.md § 9.1; envs.md § 7.3): on a machine whose scheduler kind
#: has no commands, a workstation; on one with a scheduler, outside any of its jobs — most likely a
#: login node — or inside one, its kind's job-ID variable set. A machine record's `measured.where`
#: holds one; `where.toml` says, for each, what a person reads of it.
Where = Literal["workstation", "login node", "scheduler job"]


class Allocation(Model):
    """What a place says where large builds belong in an interactive allocation from it, on a machine
    whose scheduler kind declares its `interactive` command (envs.md § 7.3)."""

    killed: str = Field(description="what to do instead, after a step of an install here was killed: run it inside "
                                    "the allocation, which is offered first")
    warns: templated("scheduler") = Field(description="what `env bootstrap` warns of before any install here; "
                                                      "`{scheduler}` the scheduler kind")
    opens: str = Field(description="what the allocation's command is, beside it")
    inside: str = Field(description="what the command run inside the allocation says beside it")


class WhereWords(Model):
    """`femkit/data/where.toml`'s row for one place a process runs (envs.md § 7.3)."""

    killed: str = Field(description="what to do after a step of an install here was killed by SIGKILL, most often by "
                                    "a memory limit")
    allocation: Allocation | None = Field(default=None, description="where large builds belong in an interactive "
                                                                    "allocation from here: what it says then; none "
                                                                    "where they do not")
    socket: bool = Field(default=False, description="whether the web server listens on a Unix socket here unless "
                                                    "TCP is asked: on a machine others log in to, a port is open to "
                                                    "every user of it", json_schema_extra={"doc": "web.md § 4"})


class WhereTable(RootModel[dict[Where, WhereWords]]):
    """`femkit/data/where.toml`: what each place a process runs says, by its name (envs.md § 7.3) —
    every place, and no other."""

    model_config = ConfigDict(frozen=True)

    @model_validator(mode="after")
    def _every(self) -> "WhereTable":
        refuse("WhereTable", [((), say("{place} is not said: every place a process runs is", place=w))
                              for w in closed(Where) if w not in self.root])
        return self
