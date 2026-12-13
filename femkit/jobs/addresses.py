"""The jobs launched from this machine (jobs.md § 5.4): every launch leaves an address, one file per
job in `<state>/jobs/` (config.md § 2), the way a server leaves its pidfile. It holds only where to
ask whether the job still goes, never a state and never a run: a job's runs are read from its
folders, its state from its stages' and its own newest start record (`folder.RunFolder.job`).

When a folder that holds job folders moves — a project, a demo — each ended job's address under it
is relocated, or forgotten for a folder moved to the trash (`moved`). Whether a job still goes under
a folder is the job's word, by its start records (`folder.under`), never an address: a job started
by hand has none.
"""

from __future__ import annotations

from enum import StrEnum
from pathlib import Path

from pydantic import Field

from femkit.core import dirs, persist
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


def listing() -> list[tuple[Path, persist.Read]]:
    """Every address there, oldest first by its file's name, each read or not."""
    if not folder().is_dir():
        return []
    return [(p, persist.read_record(p, JobAddress)) for p in sorted(folder().glob("*.json"))]


def find(job_id: str) -> persist.Read:
    return persist.read_record(path(job_id), JobAddress)


# ------------------------------------------------------------------ under a folder (jobs.md § 5.4)

def going(a: JobAddress, here: str) -> bool | None:
    """Whether the process a launch started still goes, by its address (jobs.md § 5.4): its process,
    the same host, ID and start; None for a job launched on another host, which cannot be asked from
    here. What `job list` asks of a job it launched, which has no start record yet in the moment
    after its launch; every other test of a job going reads its newest start record
    (`folder.going`, § 5.1)."""
    if a.host != here:
        return None
    return a.job.identity().alive()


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


def moved(folder: Path, to: Path | None) -> list[str]:
    """Each ended job's address whose job's folder lies under ``folder``, which moves to ``to``:
    rewritten to its new place under it — or forgotten, its address removed, for a folder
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
            write(a.model_copy(update={"folder": place(a.folder)}))
        done.append(a.id)
    return done


def of_folder(folder: Path) -> JobAddress | None:
    """The address of the newest job launched from this machine from the job folder ``folder``; none
    where none was."""
    target = Path(folder).resolve()
    held = [r.value for _, r in listing() if r.reads and Path(r.value.folder).resolve() == target]
    return max(held, key=lambda a: a.time) if held else None
