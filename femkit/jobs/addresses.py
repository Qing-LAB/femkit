"""The jobs launched from this machine (jobs.md § 5.4): every launch leaves an address, one file per
job in `<state>/jobs/` (config.md § 2), the way a server leaves its pidfile. It holds an address,
never a state: what the job is doing is read fresh each time — whether its process still runs —
and its runs' states through the run door.

A part's launch inside a sequence writes no address of its own: it adds the runs it started to
the sequence's. Under a folder that holds calculation folders — a project, a demo — whether a job
still runs in it (`inside`), and, when it moves, each ended job's address relocated or forgotten
(`moved`). A job still going holds the folders it will run — a run it opened that has not
started, a part it has not reached, that part's members — and nothing but its own sequence
prepares or launches them (jobs.md §§ 1.2, 3, 5).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import Field

from femkit.core import dirs, persist
from femkit.core.operations import Context
from femkit.core.schema import DefinitionError, Model
from femkit.core.sentence import Sentence, say
from femkit.jobs import layout, runs
from femkit.jobs.runs import RunJob

class How(StrEnum):
    """How a job goes (jobs.md § 5): in the background; waited on, in the foreground of a terminal; or
    — a part's launch — inside a sequence's job, which writes no address of its own. The one
    enumeration of these words: every reader compares a member, never a text."""

    background = "background"
    waited_on = "waited on"
    in_sequence = "in a sequence"


class JobAddress(Model):
    """`<state>/jobs/<id>.json`: one job launched from this machine (jobs.md § 5.4)."""

    id: str = Field(description="what `job list` shows and `job cancel` names: `<host>-<pid>` for a job here")
    how: Literal[How.background, How.waited_on] = Field(description="how it runs: in the background, or waited on "
                                                                     "in the foreground")
    host: str = Field(description="the host it was launched on")
    job: RunJob = Field(description="its process: host, process ID, start time and boot ID")
    folder: str = Field(description="the folder it was launched from")
    runs: list[str] = Field(default_factory=list, description="each run it started, by its path, added as they start")
    sequence: list[str] | None = Field(default=None, description="for a sequence, each of its folders in order")
    time: str = Field(description="when it started")


def folder() -> Path:
    """`<state>/jobs/`: every address of a job launched from this machine."""
    return dirs.folder("jobs")


def path(job_id: str) -> Path:
    return folder() / f"{job_id}.json"


def write(address: JobAddress) -> Path:
    return runs.write(path(address.id), address)


def remove(job_id: str) -> None:
    """An ended job's address removed: the one other write a read makes (api.md § 2)."""
    persist.remove(path(job_id))


def listing() -> list[tuple[Path, persist.Read]]:
    """Every address there, oldest first by its file's name, each read or not."""
    if not folder().is_dir():
        return []
    return [(p, persist.read_record(p, JobAddress)) for p in sorted(folder().glob("*.json"))]


def find(job_id: str) -> persist.Read:
    return persist.read_record(path(job_id), JobAddress)


def going(a: JobAddress, here: str) -> bool | None:
    """Whether the job still goes: its process, the same host, ID and start (jobs.md § 5.4);
    None for a job launched on another host, which cannot be asked from here."""
    if a.host != here:
        return None
    return a.job.identity().alive()


def add_runs(job_id: str, started: list[Path]) -> bool:
    """A part's launch inside a sequence adds the runs it started to the sequence's address; False
    when there is no address to add them to."""
    held = find(job_id)
    if not held.reads:
        return False
    a: JobAddress = held.value
    write(a.model_copy(update={"runs": [*a.runs, *(str(r) for r in started if str(r) not in a.runs)]}))
    return True


# ------------------------------------------------------------------ under a folder (jobs.md § 5.4)

def _paths(a: JobAddress) -> list[str]:
    """Every folder an address names: its calculation or launch folder, each run, each part."""
    return [a.folder, *a.runs, *(a.sequence or [])]


def _under(path: str, folder: Path) -> bool:
    """Whether ``path`` lies in ``folder`` or is it — as written, or as the file system resolves both."""
    p = Path(path)
    return p.is_relative_to(folder) or p.resolve().is_relative_to(folder.resolve())


def under(folder: Path) -> list[JobAddress]:
    """Every address that reads whose folder, a run or a part lies under ``folder`` — a project, a
    demo — oldest first: what a move of ``folder`` relocates or forgets, which its plan names."""
    return [held.value for _, held in listing() if held.reads and any(_under(p, Path(folder)) for p in _paths(held.value))]


def inside(folder: Path) -> list[JobAddress]:
    """Each job launched from this machine that still goes, whose folder, a run or a part lies under
    ``folder`` — a folder that holds calculation folders: a project, a demo — the one containment
    test (jobs.md § 5.4): a project folder is `held` while it names any (projects.md § 7). A job
    launched on another host that shares this home cannot be asked from here whether it goes, so
    it is among them: *on HOST: ask there*."""
    here = dirs.host()
    return [a for a in under(folder) if going(a, here) is not False]


def moved(folder: Path, to: Path | None) -> list[str]:
    """Each ended job's address whose folder, runs or parts lie under ``folder``, which moves to
    ``to``: rewritten to their new place under it — or forgotten, its address removed, for a folder
    moved to the trash, ``to`` none (jobs.md § 5.4) — a step of each move's plan, made once the
    folder is moved. A job still going is never touched — a move of a folder one runs in is refused
    before — nor one launched on another host, which cannot be asked from here. The IDs of the
    addresses relocated or forgotten."""
    here, folder = dirs.host(), Path(folder)
    done = []
    for a in under(folder):
        if going(a, here) is not False:
            continue
        if to is None:
            remove(a.id)
        else:
            def place(path: str) -> str:
                p = Path(path)
                if p.is_relative_to(folder):
                    return str(Path(to) / p.relative_to(folder))
                return str(Path(to) / p.resolve().relative_to(folder.resolve())) if _under(path, folder) else path
            write(a.model_copy(update={"folder": place(a.folder), "runs": [place(r) for r in a.runs],
                                       "sequence": [place(p) for p in a.sequence] if a.sequence is not None else None}))
        done.append(a.id)
    return done


@dataclass(frozen=True)
class Holding:
    """A job still going that holds a folder, and why, in the catalogue's words (jobs.md § 5.5)."""

    address: JobAddress
    why: Sentence


def holding(ctx: Context, folder_: Path, here: str) -> Holding | None:
    """The job still going that holds ``folder_`` — a run of it opened and not started, a part it
    has not reached, or a member of such a part (jobs.md § 5.5, rule 3); None when none does. A job
    this machine cannot ask about holds nothing."""
    target = Path(folder_).resolve()
    for _, held in listing():
        if not held.reads or not going(held.value, here):
            continue
        a: JobAddress = held.value
        files = layout.read_once(ctx)    # what the held folder says of its job: the catalogue's words
        for run in map(Path, a.runs):
            if run.parent.resolve() == target and not (run / files.name("started")).exists():
                return Holding(a, say(files.holds.run, job=a.id))
        for part in map(Path, a.sequence or []):
            if _reached(ctx, part, a):
                continue
            if part.resolve() == target or target in _members(ctx, part):
                return Holding(a, say(files.holds.part, job=a.id))
    return None


def running(ctx: Context, folder_: Path, here: str) -> JobAddress | None:
    """The job still going that runs ``folder_`` — a run of it on the job's address — or holds it
    to run (`holding`); None when none does: what a change's impact says of a stage it replaces
    (workflow.md § 10). A job this machine cannot ask about runs nothing."""
    target = Path(folder_).resolve()
    for _, held in listing():
        if held.reads and going(held.value, here) and any(Path(r).parent.resolve() == target for r in held.value.runs):
            return held.value
    found = holding(ctx, folder_, here)
    return found.address if found is not None else None


def _reached(ctx: Context, part: Path, a: JobAddress) -> bool:
    """Whether a sequence has launched ``part``: a run of it, or of its members, is on the address."""
    inside = {part.resolve(), *_members(ctx, part)}
    return any(Path(r).parent.resolve() in inside for r in a.runs) or \
        (part / layout.read_once(ctx).name("launch_record")).exists()


def _members(ctx: Context, part: Path) -> set[Path]:
    """A batch part's members, resolved; none for a calculation folder or one whose request does
    not read."""
    try:
        req = runs.request_of(ctx, part)
    except DefinitionError:
        return set()
    return {Path(os.path.normpath(part / m)).resolve() for m in req.members or []}
