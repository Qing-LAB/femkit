"""femkit's demos in the projects root (projects.md §§ 1, 7; ADR 0028): each of its project templates
placed as an ordinary project, `<projects>/demos/<template>`, the same copy `project new --from
<template>` makes, with femkit's record of it written last, `.femkit/demo.json` — the one record of a
copy femkit placed from its shipped data (`placed`).

A demo's state is observed, never stored, by `femkit/data/states/demo.toml` over the facts gathered
here (`facts`): whether anything is at its place; whether its record reads; whether a file in a place
the layout declares as the person's changed, was added or is gone since — femkit's own outputs never
counted; whether femkit's template differs from the one the record says it was placed from. A demo a
running job holds is the project folder's table's, above it (`state.py`), which says too what
`project demos` does to a demo in each state.

Replacing one moves aside, never deletes (`aside`): every file of the demo that is not the shipped
example's as its record holds it — the person's changed and added files, its cases, computed values,
runs and results — moved, as it stood, into the folder the layout declares for it,
`replaced/<moment>/`; the earlier moments there kept. Then the shipped example's files are placed
afresh and the record written last (`replace`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Callable

from femkit.core import persist, states
from femkit.core.operations import Context
from femkit.core.schema import render
from femkit.definitions import catalogue
from femkit.projects import door, placed
from femkit.projects.layout import Layout
from femkit.projects.project import Project

#: femkit's record of a demo, by its path from the demo's folder (projects.md § 2).
RECORD = ".femkit/demo.json"


@dataclass(frozen=True)
class Template:
    """One of femkit's project templates, as a demo takes it: its folder, the files a copy takes —
    what the person writes (`door.written`) — each with its SHA-256, and their digest."""

    name: str
    folder: Path
    files: dict[str, str]
    digest: str


def template(ctx: Context, name: str) -> Template | None:
    """The template ``name`` as a demo takes it, read once per invocation; none for a name femkit
    ships no template of."""
    folders = catalogue.templates(ctx)
    if name not in folders:
        return None

    def read() -> Template:
        source = Project(folders[name].parent, name)
        files, _ = door.written(door.open_project(source, ctx))
        held = {f: persist.sha256(source.path(f)) for f in files}
        return Template(name, source.folder, held, placed.digest(held))

    return ctx.cached(f"demos/template/{name}", read)


@dataclass(frozen=True)
class DemoFacts:
    """What is observed of one demo's place (`demo.toml`)."""

    template: str                       # its template's name
    project: str                        # its name, as a project's: `demos/<template>`
    folder: Path                        # its place
    there: bool                         # something is at its place
    copy: placed.Copy | None            # its record's copy of its template; none where its record does not read
                                        # or names none
    shipped: str | None                 # the digest of femkit's template now; none where femkit ships none
    edited: tuple[str, ...]             # each file of yours changed, added or gone since it was placed
    folders: tuple[str, ...] = ()       # the folders of it an upload may go into (`state.upload_folders`)

    @property
    def recorded(self) -> bool:
        return self.copy is not None

    @property
    def stale(self) -> bool:
        return self.copy is not None and self.copy.digest != self.shipped


#: The actions code reads by name: a demo's own `project demos` step, which `project list` names
#: (projects.md § 7); and the project's check, what an operation that writes a project's files — a
#: demo's placing among them — ends with (projects.md § 8).
PLACE, REPLACE, CHECK = "place", "replace", "check"

BINDING = states.Binding("demo", {
    "there": lambda f: f.there,
    "recorded": lambda f: f.recorded,
    "stale": lambda f: f.stale,
    "edited": lambda f: bool(f.edited),
}, values={"project": lambda f: f.project, "template": lambda f: f.template},
   choices={"folder": lambda f: f.folders}, acts=frozenset({PLACE, REPLACE, CHECK}))


def machine(ctx: Context) -> states.Machine:
    return catalogue.machine(ctx, BINDING)


def place_of(top: Path, layout: Layout, name: str) -> Project:
    """A demo's place under the projects root ``top``: `demos/<template>`, the layout's `demos`."""
    return Project(top, f"{layout.demos}/{name}")


def yours(layout: Layout, files: list[str]) -> list[str]:
    """Those of ``files`` in a place the layout declares as the person's: no folder femkit or a run
    writes, no file an editor keeps beside what it edits."""
    held = layout.made()
    return [f for f in files if PurePosixPath(f).parts[0] not in held and not layout.edited(f)]


def edited(folder: Path, layout: Layout, copy: placed.Copy, opened: door.Opened | None = None) -> tuple[str, ...]:
    """Each file of yours in the demo at ``folder`` changed, added or gone since its record's copy
    was placed — each file's SHA-256 as the demo ``opened`` read it, where it was opened, so no file
    is read twice (`door.sha256_of`)."""
    now = yours(layout, door.files_in(folder, layout.made()))
    changed = [f for f in now if copy.files.get(f) != (door.sha256_of(opened, f) if opened is not None
                                                       else persist.sha256(folder / f))]
    return tuple(sorted({*changed, *(f for f in copy.files if f not in now)}))


def facts(ctx: Context, top: Path, layout: Layout, name: str, folders: tuple[str, ...] = (),
          opened: door.Opened | None = None) -> DemoFacts:
    """The facts of the demo of the template ``name`` under the projects root ``top``; ``opened``, the
    demo as the invocation opened it, where it did."""
    project = place_of(top, layout, name)
    there = project.folder.exists() or project.folder.is_symlink()
    held = placed.read(project.path(RECORD)) if project.folder.is_dir() else persist.Read(False)
    copy = held.value.copied.get(name) if held.reads else None
    shipped = template(ctx, name)
    return DemoFacts(template=name, project=project.name, folder=project.folder, there=there, copy=copy,
                     shipped=shipped.digest if shipped is not None else None,
                     edited=edited(project.folder, layout, copy, opened) if copy is not None else (), folders=folders)


# ------------------------------------------------------------------ placing and replacing

@dataclass(frozen=True)
class Aside:
    """What replacing a demo moves aside, by its path from the demo's folder: each folder femkit or
    a run writes, moved whole; and each other file not the shipped example's as the record holds it."""

    folders: tuple[str, ...] = ()
    files: tuple[str, ...] = ()
    digests: dict[str, str | None] = field(default_factory=dict)   # each file moved, with its SHA-256 now

    @property
    def count(self) -> int:
        return len(self.digests)


def aside(folder: Path, layout: Layout, copy: placed.Copy | None, fresh: Template) -> Aside:
    """What replacing the demo at ``folder`` moves aside (module docstring): every folder femkit or a
    run writes but femkit's local one and the folder that holds what replacements moved aside; and
    every other file but those the record holds unchanged that the shipped example still places —
    those are femkit's, placed afresh."""
    keep = layout.local() | {replaced_folder(layout)}
    tops = sorted(f for f in layout.made() - keep if (folder / f).exists() or (folder / f).is_symlink())
    recorded = copy.files if copy is not None else {}
    files = [f for f in door.files_in(folder, {*keep, *tops})
             if PurePosixPath(f).parts[0] not in {*keep, *tops}
             and not (f in fresh.files and recorded.get(f) == persist.sha256(folder / f))]
    digests = {f: persist.sha256(folder / f) for top in tops for f in [f"{top}/{g}" for g in door.files_in(folder / top)]}
    digests |= {f: persist.sha256(folder / f) for f in files}
    return Aside(tuple(tops), tuple(files), digests)


def replaced_folder(layout: Layout) -> str:
    """The folder that holds what each replacement moved aside, at a demo's top: `replaced`."""
    return layout.formed("moment").split("/")[0]


def replaced_at(layout: Layout, moment: str) -> str:
    """Where one replacement moves aside to, by its path from the demo's folder: `replaced/<moment>`."""
    return render(layout.formed("moment"), {"moment": moment})


def record_of(fresh: Template) -> dict[str, placed.Copy]:
    """The record a demo placed from ``fresh`` holds: its one copy, by the template's name."""
    return {fresh.name: placed.Copy(digest=fresh.digest, files=dict(fresh.files))}


def place(project: Project, fresh: Template) -> None:
    """A missing demo placed: the template's files and the record, one folder written whole, never
    over anything there, by the one copy of a template's files `project new` makes too (core.md
    § 4) — so no demo stands without its record."""
    persist.copy_tree(fresh.folder, project.folder, only=fresh.files,
                      beside={RECORD: placed.text(record_of(fresh)).encode("utf-8")})


def replace(project: Project, layout: Layout, fresh: Template, moved: Aside, moment: str,
            relocated: Callable[[Path, Path | None], list[str]]) -> Path:
    """A demo replaced (module docstring): what ``moved`` names moved, as it stood, into
    `replaced/<moment>/`, ``moment`` the replacement's own, taken as it runs — never its plan's
    (api.md § 3) — each folder whole, each ended job's address under it relocated by the run layer's
    answer ``relocated`` (`state.JobsAnswer.moved`), and no folder of yours left that the move
    emptied; then the shipped example's files placed afresh, and the record written last. Where it
    moved them."""
    to = project.path(replaced_at(layout, moment))
    for top in moved.folders:
        persist.move(project.path(top), to / top, replace=False)
        relocated(project.path(top), to / top)
    for f in moved.files:
        persist.move(project.path(f), to.joinpath(*PurePosixPath(f).parts), replace=False)
    persist.remove_emptied(project.folder, moved.files)
    persist.copy_tree(fresh.folder, project.folder, only=fresh.files, into=True)
    placed.write(project.path(RECORD), record_of(fresh))
    return to
