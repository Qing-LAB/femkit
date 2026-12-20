"""The jobs launched from this machine (jobs.md § 5.4): every launch leaves an address, one file per
job in `<state>/jobs/` (config.md § 2), the way a server leaves its pidfile. It holds only where to
ask whether the job still goes, never a state and never a run: a job's runs are read from its
folders, its state from its stages' and its own newest start, with that start's end record
(`folder.RunFolder.job`).

Whether the job an address names still goes is asked of the one test of a job going, handed the
address (`runs.job_going`; jobs.md § 5.1): until a start record names the process it names, the job
goes by the address; past that, its newest start with its end record or its cut-off record has
ended, on every host, and only a start with neither is asked by its process, here; one launched on
another host cannot be asked from here, and has ended once its start plus its wall has passed
(`going`).

When a folder that holds job folders moves — a project, a demo — each ended job's address under it
is relocated, or forgotten for a folder moved to the trash (`moved`). Whether a job still goes under
a folder is the one test of a job going, by its start records (`folder.under`), the newest address of
its job folder among what it reads: a job started by hand has none.
"""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path

from pydantic import Field

from femkit.core import dirs, persist, schema
from femkit.core.operations import Context
from femkit.core.schema import Model
from femkit.jobs import runs
from femkit.jobs.runs import RunJob

class How(StrEnum):
    """How a job goes (jobs.md § 5): in the background; or waited on, in the foreground of a
    terminal. The one enumeration of these words: every reader compares a member, never a text."""

    background = "background"
    waited_on = "waited on"


class JobAddress(Model):
    """`<state>/jobs/<id>.json`: one job launched from this machine (jobs.md § 5.4)."""

    id: str = Field(description="`<host>-<pid>` for a job here: the file's name")
    how: How = Field(description="how it went: in the background, or waited on in the foreground")
    host: str = Field(description="the host it was launched on")
    job: RunJob = Field(description="its process: host, process ID, start time and boot ID")
    folder: str = Field(description="the job's folder, by its full path")
    time: str = Field(description="when it went")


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


def listing() -> list[tuple[Path, schema.Read]]:
    """Every address there, oldest first by its file's name, each read or not."""
    if not folder().is_dir():
        return []
    return [(p, schema.read_record(p, JobAddress)) for p in sorted(folder().glob("*.json"))]


def find(job_id: str) -> schema.Read:
    return schema.read_record(path(job_id), JobAddress)


# ------------------------------------------------------------------ under a folder (jobs.md § 5.4)

def going(ctx: Context, a: JobAddress) -> bool | None:
    """Whether the job a launch started still goes, by the one test of a job going, handed its address
    (`runs.job_going`; jobs.md §§ 5.1, 5.4): True, False, or None for one started on another host whose
    start has no end record or cut-off record, its wall not passed, which cannot be asked from here.
    What `job list` and a
    move ask of a job launched from this home."""
    return runs.job_going(ctx, Path(a.folder), a.job).going


def _paths(a: JobAddress) -> list[str]:
    """Every folder an address names: its job's folder."""
    return [a.folder]


def _under(path: str, folder: Path) -> bool:
    """Whether ``path`` lies in ``folder`` or is it — as written, or as the file system resolves both."""
    p = Path(path)
    return p.is_relative_to(folder) or p.resolve().is_relative_to(folder.resolve())


def under(folder: Path) -> list[JobAddress]:
    """Every address that reads whose job's folder lies under ``folder`` — a project, a demo — oldest
    first: what a move of ``folder`` relocates or forgets, which its plan names."""
    return [held.value for _, held in listing() if held.reads and any(_under(p, Path(folder)) for p in _paths(held.value))]


def moved(ctx: Context, folder: Path, to: Path, forget: bool = False) -> list[str]:
    """Each ended job's address whose job's folder lies under ``folder``, which moved to ``to``:
    rewritten to its new place under it — or, for a folder moved to the trash, ``to`` its trash entry,
    forgotten, its address removed, where ``forget`` says so (jobs.md § 5.4) — a step of each move's
    plan, made once the folder is moved. Whether a job ended is read where its folder lies once moved
    (`going`), so one launched on another host whose start has its end record or its cut-off record is
    relocated or forgotten too, and so is one whose wall has passed. A job still going is never
    touched — a move of a folder one runs in is refused before — nor one launched on another host
    whose start has neither, its wall not passed, which cannot be asked from here. The IDs of the addresses relocated or forgotten."""
    folder = Path(folder)

    def place(path: str) -> str:
        p = Path(path)
        if p.is_relative_to(folder):
            return str(Path(to) / p.relative_to(folder))
        return str(Path(to) / p.resolve().relative_to(folder.resolve())) if _under(path, folder) else path

    done = []
    for a in under(folder):
        there = a.model_copy(update={"folder": place(a.folder)})
        if going(ctx, there) is not False:
            continue
        if forget:
            remove(a.id)
        else:
            write(there)
        done.append(a.id)
    return done


def of_folder(folder: Path, listed: list[tuple[Path, schema.Read]] | None = None) -> JobAddress | None:
    """The address of the newest job launched from this home from the job folder ``folder``, among
    ``listed``, every address as `listing` read them — read now where none is handed; none where none
    was."""
    target = Path(folder).resolve()
    held = [r.value for _, r in (listing() if listed is None else listed)
            if r.reads and Path(r.value.folder).resolve() == target]
    return max(held, key=lambda a: a.time) if held else None
