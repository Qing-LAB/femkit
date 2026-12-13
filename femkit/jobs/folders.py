"""Stage folders and job folders (jobs.md §§ 1, 1.1, 3): the one writer of one, and what prep leaves
in it, `prepared.json`, the one record of a folder's preparation.

femkit writes a folder through `write` alone — the request, its inputs and a stage's record — before
its first prep, with the files prep writes there, whole (jobs.md § 3); nothing else writes into it
but prep, which commits its prepared files into a folder there (`prepare.commit`), a run's script,
the opener and a run's records, and a job's script (jobs.md § 1.1). A request's text is
`request_text`'s, whoever writes it, so a prep records the SHA-256 of the very text written.
"""

from __future__ import annotations

import datetime
import os
from pathlib import Path
from typing import Literal, Mapping

from pydantic import Field

from femkit.core import persist
from femkit.core.operations import Context
from femkit.core.schema import DefinitionError, Model, validate
from femkit.jobs import layout, runs
from femkit.jobs.request import JobRequest, Resources, context, in_run


#: A copy's roles: the fields of a request whose words may name a program of femkit's, in the order
#: the case's line says them (jobs.md § 3, step 7; workflow.md § 7) — the command first, whose
#: serial the line says bare.
COMMAND = "command"
PROGRAM_ROLES = (COMMAND, "before", "check")


class Copied(Model):
    """One entry of femkit's zip a prepare wrote into the folder, as `programs.toml` carried it then
    (jobs.md § 3, step 7): its serial and date, and, for a program the request's command, `before`
    or check names, that role."""

    serial: int = Field(ge=1, description="its serial number, which only goes up")
    date: datetime.date = Field(description="the date its serial was raised")
    role: Literal[PROGRAM_ROLES] | None = Field(default=None, description="for a program the request's command, `before` or "
                                        "check names, which: `command`, `before` or `check`; none for a module or "
                                        "the monitor")


class Prepared(Model):
    """`prepared.json`, written last by prep (jobs.md § 3, step 7): the one record of a folder's
    preparation, and, in a run's copy, of what the run ran."""

    machine: str = Field(description="the machine record it was prepared for, by name")
    request: str = Field(description="the SHA-256 of job.toml as prepared: the opener refuses a run of one changed "
                                     "since")
    environment: str | None = Field(default=None, description="the environment its run enters; none for a job's "
                                                              "folder")
    resources: Resources = Field(description="the resources resolved")
    files: dict[str, str] = Field(description="each other file a run copies from the folder — each input, the run "
                                              "script and femkit's zip — and machine.toml, by its name there, with "
                                              "its SHA-256: the opener refuses a run of any changed since",
                                  json_schema_extra={"doc": "jobs.md § 4.1"})
    copied: dict[str, Copied] = Field(default_factory=dict, description="each entry of femkit's zip, by its path in "
                                      "`programs.toml`, with its serial and date there and its role: what each run "
                                      "takes a copy of with the zip", json_schema_extra={"doc": "jobs.md § 3"})
    job: str | None = Field(default=None, description="for a stage, the job folder that holds it, by its path from "
                                                      "here", json_schema_extra={"doc": "jobs.md § 3"})


def request_text(ctx: Context, request: JobRequest) -> str:
    """The text of ``request`` as its folder holds it, `job.toml`: checked by the request's schema,
    its names held to the catalogue's (jobs.md § 2) — the one text, whoever writes it, so a prepare
    planned in memory records its SHA-256 before it is written (jobs.md § 3)."""
    named = layout.read_once(ctx)
    req = validate(JobRequest, request.model_dump(mode="json", exclude_defaults=True), named.name("request"),
                   context(layout.reserved(ctx)))
    return persist.toml_text(req.model_dump(mode="json", exclude_defaults=True))


def write(ctx: Context, folder: Path, request: JobRequest, files: Mapping[str, bytes],
          prepared: Mapping[str, bytes] | None = None) -> Path:
    """The one writer of a stage folder or a job folder (jobs.md § 1.1): a new folder at ``folder``,
    written whole — its request, its inputs and a stage's record, each by its path from the folder
    with its bytes — and, given ``prepared``, the files its prep writes, by their names, with them
    (jobs.md § 3: "each folder and its prepared files are written together"). An input the request
    lists that ``files`` does not hold, or a file of ``files`` taking a name a folder or a run holds
    of femkit's own, is a defect of its caller, folder writing; so is a folder there already. A stage's record, named
    as the workflow declares it — `stage.json` — is written as any other."""
    named = layout.read_once(ctx)
    text = request_text(ctx, request)
    held = {Path(p).parts[0] for p in files}
    missing = [i for i in request.inputs if i not in files and Path(i).parts[0] not in held]
    if missing:
        raise ValueError(f"{folder}: the request lists {', '.join(missing)}, which no file given is")
    taken = sorted(p for p in files if Path(p).parts[0] in layout.reserved(ctx))
    if taken:
        raise ValueError(f"{folder}: {', '.join(taken)} take a name of femkit's own")
    return persist.write_folder(folder, {named.name("request"): text.encode("utf-8"), **files, **(prepared or {})})


def prepared(ctx: Context, folder: Path) -> persist.Read:
    """``folder``'s `prepared.json`, or a run's copy of it (jobs.md § 3, step 7): there or not, and,
    where it does not read, why."""
    return persist.read_record(folder / layout.read_once(ctx).name("prepared"), Prepared)


def made_with(ctx: Context, folder: Path) -> Prepared | None:
    """What a stage folder's outputs were made with, or will be (jobs.md § 3; workflow.md § 7): the
    copy of `prepared.json` its newest run holds where that run finished — a folder prepared again
    since changes nothing of what its outputs were made with — its own otherwise, what its next run
    takes; none where that does not read."""
    found = runs.runs(ctx, folder)
    finished = bool(found) and runs.finished(ctx, found[-1])        # the one reader of it (jobs.md § 5.2)
    held = prepared(ctx, found[-1] if finished else folder)
    return held.value if held.reads else None


def copies(ctx: Context, inputs: list[str]) -> list[str]:
    """What the opener copies from a stage folder into each run, by their names in the folder: each
    file the catalogue marks `copied` (jobs.md § 1.1), femkit's zip among them — its stand-in for the
    request's inputs being ``inputs``."""
    names = layout.read_once(ctx)
    return [name for role in names.copied() for name in (inputs if role == "inputs" else [names.name(role)])]


def own_files(ctx: Context, run: Path) -> list[str]:
    """The files a run left (jobs.md § 5.1): everything in it but what the opener copied in
    (`copies`), as its own copies of the request and of `prepared.json` say, and the links it made."""
    try:
        inputs = runs.request_of(ctx, run).inputs
    except DefinitionError:
        inputs = []
    copied = {in_run(name) for name in copies(ctx, inputs)}       # a set's input, in its folder of the run
    if not run.is_dir():
        return []
    return sorted(p.relative_to(run).as_posix() for p in run.rglob("*")
                  if p.is_file() and not p.is_symlink() and p.relative_to(run).parts[0] not in copied
                  and p.relative_to(run).as_posix() not in copied)


def at(folder: Path, relative: str) -> Path:
    """Another folder, by its path from ``folder``, as a request names it."""
    return Path(os.path.normpath(Path(folder) / relative))


def from_here(folder: Path, other: Path) -> str:
    """``other``'s path from ``folder``, as a record or a request writes it."""
    return os.path.relpath(other, folder)
