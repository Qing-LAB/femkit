"""The request, `job.toml` (jobs.md § 2): what a stage or a job asks of a machine, and nothing about
a machine. The model is the one authority for every field (its format page, `docs/formats/jobs.md`).

A stage folder's request runs one command in one environment, with its own counts — and names
femkit's programs it runs, the modules of femkit's the person's script it brings imports, what the
run must leave, the check that judges it, and the files it takes where another stage made them,
each linked into the run by its name. A job folder's request lists its stages, in order, states the
job's resources — its queue, wall and memory, and the largest counts its stages ask — and the line
the job ends with (jobs.md § 1.2). Every path is relative to the
folder that holds the request, so a run folder moved whole keeps working.
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, Field, ValidationInfo, field_validator, model_validator

from femkit.core.schema import Model, check_arguments, matching, refuse
from femkit.core.sentence import Sentence, parsed, say
from femkit.definitions.stages import ZIP
from femkit.programs import documents
from femkit.models.axes import NAME_HOLDS
from femkit.models.study import WALL, Resources


# A path's step: letters, digits and `_ + = , . -`. Nothing a shell, a JSON text or a scheduler's
# header would have to quote, so a run script names it as written.
_STEP = rf"[{NAME_HOLDS}]+"
#: A set of a run of sets, by its name: one step, its folder in a run (jobs.md § 5.6).
SET = re.compile(_STEP)
#: A file of the stage folder or of a run, by its path from it: never leaving it.
FILE = re.compile(rf"{_STEP}(?:/{_STEP})*")
#: A program of femkit's, by its path in its one table of its programs (jobs.md § 1.1).
PROGRAM = re.compile(rf"{_STEP}(?:/{_STEP})*")
#: Another stage folder, by its path from this one: it may step up, `../geometry/3f2a…`.
FOLDER = re.compile(rf"{_STEP}(?:/{_STEP})*")
#: A job's name, as a scheduler shows it.
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")

#: The placeholders a command and a check take (core.md § 2.1): `{python}`, the environment's own
#: python (jobs.md § 2; § 4, block 8); `{zip}`, the run's copy of femkit's zip (§ 1.1); `{share:NAME}`,
#: a file it shares, by the name it stands under in the run (`documents.in_run`).
PYTHON = "python"
SHARE = "share"
PLACEHOLDERS = frozenset({PYTHON, ZIP, SHARE})
#: The validation context's key for the names a request's files may not take: the catalogue's own
#: (jobs/layout.py), given by whoever loads a request.
RESERVED = "reserved"


def wall_seconds(wall: str) -> int | None:
    """A wall time `[D-]HH:MM:SS` in seconds — a request's, or a queue's limit in a scheduler's
    spelling where it is this one; None for any other spelling, which is then not counted."""
    if not WALL.fullmatch(wall):
        return None
    days, _, clock = wall.rpartition("-")
    h, m, s = (int(x) for x in clock.split(":"))
    return (int(days) if days else 0) * 86400 + h * 3600 + m * 60 + s


def _inside(text: str) -> str:
    if any(p in (".", "..") for p in text.split("/")):
        raise ValueError(say("{text} leaves the folder: a file is named by its path inside it, with no {dot} or {up}",
                             text=text, dot=".", up=".."))
    return text


def _folder(text: str) -> str:
    if "." in text.split("/"):
        raise ValueError(say("{text} holds a {dot} step: name the folder by its path, {example}", text=text, dot=".",
                             example="../geometry/<id>"))
    return text


File = Annotated[str, matching(FILE), AfterValidator(_inside)]
Folder = Annotated[str, matching(FOLDER), AfterValidator(_folder)]


class Share(Model):
    """A file another stage folder made, read where it was made (jobs.md § 2)."""

    folder: Folder = Field(description="the stage's folder that made it, by its path from this one")
    file: File = Field(description="the file, an output of that folder's newest finished run, by its path from the "
                                   "run; the name it stands under in this run, where it has no `name`")
    linked: File | None = Field(default=None, description="the name it is linked under in the run, where the run holds "
                                                          "another file of its own name: its role in its stage, then "
                                                          "its own name; `{share:NAME}` names it by this",
                                json_schema_extra={"doc": "jobs.md § 2"})
    placed: bool = Field(default=False, description="its program reads it by the fixed name its program reads it "
                                                    "by, as ElmerSolver reads its mesh as `mesh`", json_schema_extra={
                                                        "doc": "jobs.md § 2"})
    takes_from: list[Folder] = Field(default_factory=list, description="the folders of the stages whose runs lead to "
                                     "the run it is taken from: it takes the run they read, never the newest", json_schema_extra={"doc": "jobs.md § 2"})

    @property
    def in_run(self) -> str:
        """The name it stands under in the run, by the one rule (`documents.in_run`; jobs.md § 2)."""
        return documents.in_run(self.file, self.linked)

    @property
    def first(self) -> str:
        """The folder of the stage it is first taken from, by its path from this one: the one rule,
        `documents.first_taken` (jobs.md § 2)."""
        return documents.first_taken(self.folder, self.takes_from)


def _arguments(words: list[str] | None) -> list[str] | None:
    return words if words is None else check_arguments(words, PLACEHOLDERS)


class NextStep(Model):
    """A step a job ends with, as prep composed it (jobs.md § 1.2): a command of femkit's, by its
    registered name, with its request's values."""

    operation: str = Field(description="the command, by its registered name")
    request: dict[str, Any] = Field(default_factory=dict, description="its request's values")


class JobRequest(Model):
    """`job.toml`: a stage folder's — one command in one environment — or a job folder's, its stages
    run in order in one job (jobs.md §§ 1.2, 2)."""

    name: str = matching(NAME, description="the job's name, as a scheduler shows it")
    environment: str | None = Field(default=None, description="the environment the command runs in, by name: the one "
                                                              "its job uses of its tool's family")
    command: list[str] | None = Field(default=None, min_length=1,
                                      description="the command, word by word: its first word resolves inside the "
                                                  "environment; `{python}` is the environment's own python")
    inputs: list[File] = Field(default_factory=list, description="files and folders of this folder the command reads, "
                                                                 "copied into each run")
    resources: Resources = Field(description="what it asks of the machine: a stage's own counts; a job's queue, wall "
                                             "and memory, and the largest counts its stages ask")
    programs: list[Annotated[str, matching(PROGRAM)]] = Field(
        default_factory=list, description="femkit programs the command or its check runs, each by its path in "
                                          "femkit/; prep writes each into femkit's zip")
    imports: list[Annotated[str, matching(PROGRAM)]] = Field(
        default_factory=list, description="the modules of femkit's the person's script the stage brings imports, "
                                          "each by its path in femkit/; prep writes each into femkit's zip",
        json_schema_extra={"doc": "translation.md § 9"})
    one_process: bool = Field(default=False, description="the command runs one process, with `ranks = 1`, even inside "
                                                         "a job that asks for more")
    outputs: list[File] = Field(default_factory=list, description="the files the command must leave; once its check "
                                                                  "passes, each is recorded with its SHA-256 and made "
                                                                  "read-only")
    before: list[str] | None = Field(default=None, min_length=1,
                                     description="a command run first, word by word, in the same environment and run; "
                                                 "if it fails, the command is not run", json_schema_extra={
                                                     "doc": "jobs.md § 2"})
    check: list[str] | None = Field(default=None, min_length=1,
                                    description="a command run after it, word by word, that exits 0 if what it left is "
                                                "right; else its last line says why")
    cut: list[str] | None = Field(default=None, min_length=1,
                                  description="where its engine reads a mesh cut into one part per process, the command "
                                              "that cuts the mesh it takes for its `ranks`, run first, in its own run, "
                                              "only where `ranks > 1`", json_schema_extra={"doc": "jobs.md § 4"})
    shares: list[Share] = Field(default_factory=list, description="files other stages made, each linked into the run "
                                                              "by its name as the run opens")
    sets: list[Annotated[str, matching(SET)]] | None = Field(
        default=None, min_length=1, description="the sets of the case's loop, each by its name, in order, each run in "
                                                "its own folder of the run: a run of sets, each set's input in "
                                                "`sets/<name>/`; or, with `loop`, the sets the engine runs",
        json_schema_extra={"doc": "jobs.md § 5.6"})
    loop: Literal[documents.OWN_LOOP] | None = Field(
        default=None, description="the engine runs the sets itself: one engine run, its input once, each set's files "
                                  "and its run-status record in the set's folder",
        json_schema_extra={"doc": "jobs.md § 5.6"})
    parser: Annotated[str, matching(PROGRAM)] | None = Field(
        default=None, description="a solve's: its engine's parser, by its path in femkit/, which the run script "
                                  "hands its monitor to read where the solve is, and the run door reads a set of a "
                                  "loop the engine runs through", json_schema_extra={"doc": "jobs.md § 2"})
    stages: list[Folder] | None = Field(default=None, min_length=1,
                                        description="for a job: its stages' folders, by path from this one, in the order "
                                                    "they run", json_schema_extra={"doc": "jobs.md § 1.2"})
    next: list[NextStep] = Field(default_factory=list, description="for a job: the line it ends with, each step as "
                                 "prep composed it", json_schema_extra={"doc": "jobs.md § 1.2"})

    _command = field_validator("command", "before", "check", "cut")(_arguments)

    @model_validator(mode="after")
    def _one_shape(self, info: ValidationInfo) -> "JobRequest":
        problems: list[tuple[tuple, Sentence]] = []
        walks = [k for k in ("stages",) if getattr(self, k) is not None]
        if walks:
            problems += [((key,), say("a job's folder runs its stages' own scripts and states no {key}", key=key))
                         for key in ("environment", "command", "inputs", "programs", "imports", "outputs", "before",
                                     "check", "shares")
                         if getattr(self, key)]
            if self.one_process:
                problems.append((("one_process",), say("a job's folder runs no process of its own")))
            folders = getattr(self, walks[0])
            problems += [((walks[0], i), say("{folder} is listed twice", folder=folder))
                         for i, folder in enumerate(folders) if folder in folders[:i]]
        else:
            problems += [((key,), say("{key} is missing: a stage's folder states its environment and its command",
                                      key=key))
                         for key in ("environment", "command") if getattr(self, key) is None]
            if self.next:
                problems.append((("next",), say("a stage's folder ends with no line of its own: its job does")))
            if self.loop is not None and self.sets is None:
                problems.append((("loop",), say("a loop the engine runs names its sets")))
        problems += self._names((info.context or {}).get(RESERVED, frozenset()))
        problems += self._placeholders()
        refuse("JobRequest", problems)
        return self

    def _names(self, reserved: frozenset[str]) -> list[tuple[tuple, Sentence]]:
        """A run holds one file of each name: an input, an output and a file taken each its own — an
        output may be an input the command writes over — and none of them a name of femkit's own;
        femkit's programs lie in its zip, each at its own path, and take no name in the run (jobs.md
        § 1.1). Each file taken is linked into the run by its name, so a name the run would hold
        twice is refused (jobs.md § 2, `placed-twice`)."""
        problems: list[tuple[tuple, Sentence]] = []
        for group in ((("inputs", self.inputs), ("outputs", self.outputs),
                       ("shares", [s.in_run for s in self.shares])),):
            named: dict[str, str] = {}
            for key, values in group:
                for i, value in enumerate(values):
                    where = (key, i, "linked" if self.shares[i].linked else "file") if key == "shares" else (key, i)
                    top = PurePosixPath(value).parts[0]
                    if top in reserved:
                        problems.append((where, say("{value} takes a name femkit keeps for itself: {reserved}",
                                                    value=value, reserved=sorted(reserved))))
                    elif value in named and not (key == "outputs" and named[value] == "inputs"):
                        problems.append((where, say("{value} is named by {other} too: a run holds one file of each "
                                                    "name, each file taken linked into it by its own", value=value,
                                                    other=named[value])))
                    named.setdefault(value, key)
        return problems

    def _placeholders(self) -> list[tuple[tuple, Sentence]]:
        """Each `{share:NAME}` names a file the request shares, by the name it stands under in the run;
        `{share}` names one."""
        shared = {s.in_run for s in self.shares}
        problems: list[tuple[tuple, Sentence]] = []
        for key in ("command", "before", "check", "cut"):
            for i, word in enumerate(getattr(self, key) or []):
                for p in parsed(word):
                    if p.name == SHARE and p.argument not in shared:
                        problems.append(((key, i), say("{share} names no file the request shares ({shared})",
                                                       share="{share:%s}" % (p.argument or ""),
                                                       shared=sorted(shared) or say("it shares none"))))
                    elif p.name in (PYTHON, ZIP) and p.argument is not None:
                        problems.append(((key, i), say("{name} takes no argument, not {argument}",
                                                       name="{%s}" % p.name, argument=p.argument)))
        return problems

    @property
    def is_job(self) -> bool:
        """Whether it is a job folder's request, its stages run in order; a stage folder's otherwise."""
        return self.stages is not None


def context(reserved: frozenset[str]) -> dict[str, Any]:
    """The validation context a request is loaded with: the names its files may not take."""
    return {RESERVED: reserved}
