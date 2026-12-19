"""The one catalogue of every file of a stage folder, a job folder and a run (jobs.md § 1.1):
`femkit/data/jobs/files.toml`, read here and nowhere else, once per invocation through its context
(`read_once`). Every name the jobs domain writes or reads — the request, the run script, `job.sh`,
each record of a run and each start of a job — is the catalogue's, looked up by its role; nothing
here or in the domain spells one a second time. Beside the files it holds what the scripts say when
they stop (`[stops]`), and the lines a job ends with (`[next]`, `[closing]`, jobs.md § 1.2).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, Literal, Mapping

from pydantic import Field, PrivateAttr, ValidationInfo, model_validator

from femkit.core.operations import Context
from femkit.core.schema import DefinitionError, Model, key_path, load_toml, refuse, templated
from femkit.core.sentence import parsed, say
from femkit.engines.stages import documents

FILE = Path("jobs") / "files.toml"   # under the shipped definitions (definitions.md § 1)
WHERE = Literal["stage", "job", "run"]
#: How the catalogue writes a numbered file's name — a run's folder, a job's start: each `N` one digit
#: of its number.
NUMBERED = re.compile(r"([^N]*)(N+)(.*)")


class FileRow(Model):
    """One file: its name, where it lies, and who writes and reads it."""

    name: str = Field(description="its name; `<…>` stands for names job.toml gives, `NNN` for each one's number, "
                                  "from 1: `run-NNN`, each run's folder")
    lies: list[WHERE] = Field(min_length=1, description="where it lies: a stage's folder, a job's folder, or a run")
    writer: str = Field(description="who writes it")
    readers: list[str] = Field(min_length=1, description="who reads it")
    own: bool = Field(default=False, description="whether the run writes it while it runs: what tells when a run "
                                                 "last wrote")
    copied: bool = Field(default=False, description="whether a run takes a copy of it from its stage's folder as "
                                                    "it opens")
    document: str | None = Field(default=None, description="for a record a stage's check writes, the kind of "
                                                           "document it holds", json_schema_extra={
                                                               "doc": "jobs.md § 5.1"})
    says: str = Field(description="what it holds")


class Offered(Model):
    """What prep offers next, and the words it says it in (jobs.md § 1.2; workflow.md § 7)."""

    launch: str = Field(description="the heading of the launch of each job not launched yet")
    here: str = Field(description="what such a launch says where it runs on this machine")
    background: str = Field(description="what such a launch says of how it runs")
    by_hand: str = Field(description="what the line typed in a job's folder, `bash job.sh`, says")
    stages: str = Field(description="the heading of the study's stages, offered where no launch is")


class Closing(Model):
    """The step a case's job ends with, as data (jobs.md § 1.2)."""

    operation: str = Field(description="the command, by its registered name")
    request: dict[str, templated("project", "study", "engine", "machine")] = Field(
        default_factory=dict, description="the command's values, each a placeholder of the study's: `{project}`, "
                                          "`{study}`, `{engine}`, `{machine}`")
    describe: str = Field(description="what the step says")
    heading: str = Field(description="the heading it stands under, once every observable is computed")


class RunCatalogue(Model):
    """`femkit/data/jobs/files.toml`: every file of a stage folder, a job folder and a run; what the
    scripts say when they stop; and the lines a job ends with. Its validation context may hold
    `operations`, each registered operation's request model by its name, as `schema check` gives
    them: given, the closing step's operation is one whose request has each field it fills."""

    files: dict[str, FileRow] = Field(description="each file by its role, the name the jobs domain looks it up by")
    stops: dict[str, str] = Field(description="what the run script and job.sh say when they stop, each by its reason; "
                                              "each `{name}` a value the script fills", json_schema_extra={
                                                  "doc": "jobs.md § 4"})
    next: Offered = Field(description="what prep offers next, in its words", json_schema_extra={"doc": "jobs.md § 1.2"})
    closing: Closing = Field(description="the step a case's job ends with", json_schema_extra={"doc": "jobs.md § 1.2"})
    _source: Path = PrivateAttr(default=FILE)   # the file it was read from, which a refusal of it names

    @model_validator(mode="after")
    def _stops(self) -> "RunCatalogue":
        """Each sentence in the grammar of placeholders, each a value the script fills by its name
        alone: none optional, none with an argument (core.md § 2.1). Which values it may name are
        those it names (`stop`)."""
        refuse("RunCatalogue", [(("stops", r), say("{written} is no value the run script fills: write {name}",
                                                   written=said[p.span[0]:p.span[1]], name="{%s}" % p.name))
                             for r, said in self.stops.items() for p in parsed(said)
                             if p.optional or p.argument is not None])
        return self

    def stop(self, reason: str, given: Iterable[str]) -> str:
        """What the run script says when it stops for ``reason``, as the catalogue words it (jobs.md
        § 4): refused, a `DefinitionError` at its key, where the catalogue says nothing for that
        reason, or its sentence names a value the script does not give there, ``given``."""
        said = self.stops.get(reason)
        if said is None:
            raise DefinitionError(self._source, [(key_path(("stops", reason)), say("the run script stops for this "
                                                                                    "reason, and the catalogue says "
                                                                                    "nothing for it"))])
        unknown = sorted({p.name for p in parsed(said)} - set(given))
        if unknown:
            raise DefinitionError(self._source, [(key_path(("stops", reason)), say(
                "{unknown} is no value the run script gives when it stops so (it gives: {given})",
                unknown=["{%s}" % n for n in unknown], given=["{%s}" % n for n in sorted(given)]))])
        return said

    @model_validator(mode="after")
    def _closing(self, info: ValidationInfo) -> "RunCatalogue":
        """The closing step's operation registered, its request holding each field it fills, as a
        state table's action is (core.md § 7) — where the context gives the operations."""
        operations = (info.context or {}).get("operations")
        if operations is None:
            return self
        request = operations.get(self.closing.operation)
        refuse("RunCatalogue", [(("closing", "operation"), say("{operation} is no registered operation",
                                                               operation=self.closing.operation))]
               if request is None else
               [(("closing", "request", key), say("{operation}'s request has no field {key}",
                                                  operation=self.closing.operation, key=key))
                for key in self.closing.request if key not in request.model_fields])
        return self

    @model_validator(mode="after")
    def _documents(self) -> "RunCatalogue":
        """Each record a run holds in a file of its own, as the stage programs' documents name them
        (`documents.FILED`), held by one file, and no file holding another document."""
        kinds = [r.document for r in self.files.values() if r.document is not None]
        refuse("RunCatalogue", [(("files", role, "document"), say("{document} is no record a stage's check writes "
                                                               "(they are: {records})", document=r.document,
                                                               records=list(documents.FILED)))
                             for role, r in self.files.items()
                             if r.document is not None and r.document not in documents.FILED]
               + [(("files",), say("two files hold the record {record}", record=k))
                  for k in sorted({k for k in kinds if kinds.count(k) > 1})]
               + [(("files",), say("no file holds the record {record} a stage's check writes", record=k))
                  for k in documents.FILED if k not in kinds])
        return self

    def row(self, role: str) -> FileRow:
        return self.files[role]

    def name(self, role: str) -> str:
        """The name of the file of ``role``."""
        return self.row(role).name

    def copied(self) -> list[str]:
        """The role of each file a run takes a copy of from its stage's folder as it opens, in the
        catalogue's order (jobs.md § 1.1)."""
        return [role for role, r in self.files.items() if r.copied]

    def own(self) -> frozenset[str]:
        """The names of the files a run writes of its own while it runs (jobs.md § 5.2, rule 6)."""
        return frozenset(r.name for r in self.files.values() if r.own and self._named(r))

    def documents(self) -> dict[str, str]:
        """Each record a stage's check writes into its run in the shape of a stage program's document,
        by that document's kind, with its file's name: what a stage kind's check names them by
        (jobs.md § 5.1; workflow.md § 2.1)."""
        return {r.document: r.name for r in self.files.values() if r.document is not None}

    def record(self, kind: str) -> str:
        """The name of the file holding the record a stage's check writes of ``kind`` — one of
        `documents.FILED`, the one place they are named (jobs.md § 5.1)."""
        return self.documents()[kind]

    def reserved(self) -> frozenset[str]:
        """Every name the catalogue gives a file itself: a request's input, output, program or shared
        file takes none of them, nor a run folder's."""
        return frozenset(r.name for r in self.files.values() if self._named(r))

    def _named(self, r: FileRow) -> bool:
        """Whether the catalogue names this file itself — not a stand-in for files named elsewhere,
        nor one numbered."""
        return not r.name.startswith("<") and NUMBERED.fullmatch(r.name) is None

    def _numbered(self, role: str) -> tuple[str, int, str]:
        """A numbered file's name before its number, the number's digits, and what follows it."""
        found = NUMBERED.fullmatch(self.name(role))
        assert found, f"{FILE}: files.{role}.name {self.name(role)!r} is no `<text>N…`"
        return found.group(1), len(found.group(2)), found.group(3)

    def numbered(self, role: str, number: int) -> str:
        """The ``number``-th file of ``role`` — a run's folder, a job's start — from 1."""
        before, digits, after = self._numbered(role)
        return f"{before}{number:0{digits}d}{after}"

    def number(self, role: str, name: str) -> int | None:
        """The number of the file of ``role`` named ``name``; None for a name none of them has."""
        before, digits, after = self._numbered(role)
        found = re.fullmatch(re.escape(before) + rf"(\d{{{digits},}})" + re.escape(after), name)
        return int(found.group(1)) if found else None

    def run_name(self, number: int) -> str:
        """The folder of a stage folder's ``number``-th run, from 1."""
        return self.numbered("run", number)

    def run_number(self, folder: str) -> int | None:
        """The number of the run whose folder is named ``folder``; None for a name no run has."""
        return self.number("run", folder)


def file(root: Path) -> Path:
    """The catalogue's file under ``root``, the folder of definitions read (definitions.md §§ 1, 2.2)."""
    return root / FILE


def read(root: Path, operations: Mapping[str, type] | None = None) -> RunCatalogue:
    """The catalogue under ``root``; a `DefinitionError` naming each problem when it does not load —
    given ``operations``, as `schema check` gives them, its closing step's among them."""
    found = load_toml(file(root), RunCatalogue, {"operations": operations} if operations is not None else None)
    found._source = file(root)
    return found


def read_once(ctx: Context) -> RunCatalogue:
    """The catalogue under the context's definitions, read once per invocation (jobs.md § 1.1; api.md
    § 2.4): every name the jobs domain writes or reads is looked up in it."""
    return ctx.cached("jobs/files", lambda: read(ctx.definitions))


def reserved(ctx: Context) -> frozenset[str]:
    """Every name a request's file may not take (jobs.md § 2): each the catalogue gives a file
    itself, femkit's zip among them, which holds every file of femkit's code a run has (jobs.md
    § 1.1)."""
    return read_once(ctx).reserved()
