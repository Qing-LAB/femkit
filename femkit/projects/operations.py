"""The `project` verbs that need nothing above the door (models.md § 11.1): `project list`, the
projects under the root (projects.md § 1), each with what may be done to it, femkit's demos among
them — or the trash's entries; `project new`, a copy of one of femkit's templates or of one of the
person's projects — what the person writes, and nothing femkit or a run wrote (projects.md § 7); on
a root without its global library, it makes the library and copies femkit's shipped parts into it,
under the library's lock (materials.md § 4); `project demos`, the one placer of femkit's demos; and
managing a project (ADR 0031): `project rename`, `remove` to the trash and `restore`, each one move
of its folder, `project archive`, a zip to take away, and `project upload`, a file sent from the
page — each allowed by the project folder's table (`state.py`).

Beside them, what the jobs domain below is handed at femkit's start, in its one shape (`HANDS`): what
a launch folder's own place gives its maker's action — the project it lies in — and the step a
machine's setup ends with, `project demos`."""

from __future__ import annotations

import getpass
import os
import re
import shlex
from dataclasses import dataclass
from enum import Enum
from pathlib import Path, PurePosixPath
from typing import Any, Iterator

from pydantic import Field

from femkit.config import settings
from femkit.core import clock, dirs, persist, text, view
from femkit.core.errors import Refusal, Refused, UsageError
from femkit.core.issues import Issue
from femkit.core.operations import (PAGE_ALONE, Context, FileOutcome, Outcome, Plan, Result, Step, operation,
                                    run_steps)
from femkit.core.schema import Model, none_of
from femkit.core.sentence import lines, say, spoken
from femkit.definitions import catalogue
from femkit.jobs import addresses, makers
from femkit.projects import demos, door, location, names, state
from femkit.projects import layout as layouts
from femkit.projects.addresses import Address
from femkit.projects.layout import Layout
from femkit.projects.project import PROJECT_FILE, Library, Project
from femkit.projects.requests import (PROJECT_ARCHIVE, PROJECT_DEMOS, PROJECT_LIST, PROJECT_NEW,
                                      PROJECT_REMOVE, PROJECT_RENAME, PROJECT_RESTORE, PROJECT_UPLOAD, ArchiveRequest,
                                      DemosRequest, ProjectListRequest, NewRequest, ProjectRequest, RenameRequest,
                                      RestoreRequest, UploadRequest)


# ------------------------------------------------------------------ project list

class ProjectRow(Model):
    name: str = Field(description="its name: its path under the projects root")
    path: str = Field(description="its folder")
    studies: list[str] = Field(default_factory=list, description="its studies, by name")
    there: bool = Field(description="whether its folder exists: not yet for a demo not placed",
                        json_schema_extra={"doc": "web.md § 8.6"})
    demo: str | None = Field(default=None, description="for a demo, its state: missing, current, out of date, changed, "
                             "or not a demo", json_schema_extra={"doc": "projects.md § 7"})
    state: str = Field(description="`held` while a job runs in it, `free` otherwise, or a demo's state",
                       json_schema_extra={"doc": "projects.md § 7"})
    actions: list[view.Action] = Field(default_factory=list, description="what you can do to it now: copy, rename, download, upload, "
                                       "remove",
                                       json_schema_extra={"doc": "projects.md § 7"})


class TrashRow(Model):
    entry: str = Field(description="the trash entry, as `project restore --trashed` takes it")
    name: str = Field(description="the name it had")
    removed: str = Field(description="when it was removed")
    path: str = Field(description="its folder in the trash")
    restore: view.Action = Field(description="the command that brings it back under the name it had, or, for a "
                                             "folder from the demos' place, under a name you give")


class ProjectList(Result):
    root: str = Field(description="the projects root, `paths.projects`")
    projects: list[ProjectRow] = Field(default_factory=list, description="each project under the root, the demos among them, placed "
                                       "or not")
    next: list[view.Action] = Field(default_factory=list, description="the steps that place or update the demos "
                                    "that are not current", json_schema_extra={"doc": "projects.md § 7"})
    trashed: bool = Field(default=False, description="whether it lists the trash instead of the projects")
    trash: list[TrashRow] = Field(default_factory=list, description="with `--trash`, each trash entry")

    @property
    def report(self) -> view.Report:
        if self.trashed:
            return view.Report(blocks=[
                view.Text(text=f"{text.count(len(self.trash), 'entry')} in the trash of {text.path(self.root)}"),
                view.Table.of(TrashRow, [{"entry": t.entry, "name": t.name, "removed": t.removed} for t in self.trash],
                              "entry", "name", "removed"),
                *([view.Next(label="bring one back", actions=[t.restore for t in self.trash])] if self.trash else [])])
        return view.Report(blocks=[
            view.Text(text=f"{text.count(len(self.projects), 'project')} in {text.path(self.root)}"),
            view.Table.of(ProjectRow, [{"name": p.name, "studies": text.show(p.studies),
                                        **({"demo": p.demo or ""} if any(q.demo for q in self.projects) else {})}
                                       for p in self.projects],
                          "name", "studies", *(["demo"] if any(q.demo for q in self.projects) else [])),
            *([view.Next(label="for the demos", actions=self.next)] if self.next else [])])


def _rows(ctx: Context, top: Path, layout: Layout) -> tuple[list[ProjectRow], list[view.Action]]:
    """Each project under the root with its folder's state and actions — and each demo not placed
    yet — by name; and each demo's own `project demos` step: its state's `place` or `replace`
    action, read by its name (projects.md § 7)."""
    m, dm = state.folder_machine(ctx), demos.machine(ctx)
    found = location.projects(ctx)
    places = {demos.place_of(top, layout, t) for t in catalogue.templates(ctx)} - set(found)
    rows, own = [], []
    for p in sorted([*found, *(d for d in places if not (d.folder.exists() or d.folder.is_symlink()))],
                    key=lambda p: p.name):
        f = state.folder_facts(ctx, top, layout, p)
        s = m.observe(f)
        demo = dm.observe(f.demo) if f.demo is not None else None
        rows.append(ProjectRow(name=p.name, path=str(p.folder), there=p.folder.is_dir(), state=s.value,
                               actions=list(m.next(s, f)),
                               studies=(door.listing(p, layout).get(layout.listed, []) if layout.listed else [])
                               if p.folder.is_dir() else [], demo=str(spoken(demo.value)) if demo is not None else None))
        if demo is not None:
            allowed = dm.allowed(demo)
            own += [step for n in (demos.PLACE, demos.REPLACE) if n in allowed
                    and (step := allowed[n].next(f.demo)) is not None]
    return rows, list({a.command: a for a in own}.values())


#: A trash entry's name: a project's name written flat, then the moment it was removed.
TRASHED = re.compile(rf"(?P<flat>[a-z][a-z0-9_.]*)-(?P<moment>{clock.NAME.pattern})")


def _entry(name: str, moment: str) -> str:
    """The trash entry of the project ``name`` moved there at ``moment``, as `TRASHED` reads it."""
    return f"{names.flat(name)}-{moment}"


def _trash(ctx: Context, top: Path, layout: Layout) -> list[TrashRow]:
    """Each entry of the trash, oldest first, each with its restore (projects.md § 7)."""
    folder = top / layout.trash
    if not folder.is_dir():
        return []
    rows = []
    for entry in sorted(folder.iterdir(), key=lambda e: e.name.rsplit("-", 1)[-1]):
        m = TRASHED.fullmatch(entry.name)
        if m is None or not entry.is_dir() or entry.is_symlink() or names.unflat(m["flat"]) is None:
            continue
        rows.append(TrashRow(entry=entry.name, name=names.unflat(m["flat"]), path=str(entry),
                             removed=clock.stamp(clock.from_name(m["moment"])),
                             restore=state.restoring(ctx, layout, entry.name, names.unflat(m["flat"]),
                                                     state.RESTORE)[0]))
    return rows


@operation(PROJECT_LIST, result=ProjectList)
def project_list(req: ProjectListRequest, ctx: Context) -> ProjectList:
    """List the projects in the projects root, with their studies. The demos are among them. With
    --trash, list the trash's entries instead."""
    top = location.root(ctx)
    layout = layouts.read_once(ctx)
    if req.trash:
        return ProjectList(root=str(top), trashed=True, trash=_trash(ctx, top, layout))
    rows, own = _rows(ctx, top, layout)
    return ProjectList(root=str(top), projects=rows, next=own)


# ------------------------------------------------------------------ project new

class NewOutcome(Outcome):
    name: str = Field(description="the new project's name: its path under the projects root")
    path: str = Field(description="its folder")
    source: str = Field(description="what it copies: a template, by its name, or a project, by its "
                                    "path")
    copied: list[str] = Field(default_factory=list, description="each file copied, by its path in the project")
    next: list[view.Action] = Field(default_factory=list, description="the next step: check the new project", json_schema_extra={"doc": "projects.md § 8"})

    @property
    def report(self) -> view.Report:
        if self.status != "done":
            return view.Report(blocks=[view.Text(text=f"{text.path(self.path)} is not made")])
        return view.Report(blocks=[
            view.Text(text=f"made {text.path(self.path)} from {self.source}: {text.count(len(self.copied), 'file')}"),
            view.Table.of(NewOutcome, [{"copied": f} for f in self.copied], "copied"),
            *([view.Next(label="check the new project", actions=self.next)] if self.next else [])])


def _no_root(top: Path) -> Refused:
    """The projects root stated, that is something other than a folder: no project goes there."""
    return Refused(say("the projects root {root} ({key}) is not a folder", root=top, key=location.KEY), code="no-root",
                   subject=str(top))


def _choose(templates: dict[str, Path], name: str) -> list[view.Action]:
    """`project new` of the project ``name`` from each template."""
    return [view.command(PROJECT_NEW, name=name, source=template) for template in templates]


def _source(ctx: Context, given: str | None, top: Path, name: str) -> Project:
    """What ``given`` names: a template by its bare name, or a project by its path from the root —
    refused when it is none, both, or not given, offering the new project ``name`` from each
    template (projects.md § 7)."""
    templates = catalogue.templates(ctx)
    if given is None:
        raise UsageError(say("name what to copy with {option}: a template or one of your projects; the templates: "
                             "{templates}", option="--from", templates=list(templates)), _choose(templates, name),
                         code="no-source", subject="source")
    names.check(given, what="a template's or a project's name")
    project = location.along(ctx, top, tuple(names.steps(given))) if top.is_dir() else None
    project = project if project == Project(top, given) else None
    template = Project(templates[given].parent, given) if given in templates else None
    if project is not None and template is not None:
        raise UsageError(say("{given} names both a template and your project {project}", given=given,
                             project=project.folder),
                         (view.command(PROJECT_LIST, note="your projects' names, for --from"),
                          *_choose({t: p for t, p in templates.items() if t != given}, name)),
                         code="ambiguous-source", subject=given)
    if project is None and template is None:
        raise UsageError(none_of(given, NewRequest, "source", ctx),
                         (view.command(PROJECT_LIST), *_choose(templates, name)), code="no-such-source", subject=given)
    return project or template


def _target(ctx: Context, top: Path, name: str, layout: Layout) -> Project:
    """The new project ``name`` names under the root ``top`` — a new one, a rename's or a restore's
    — refused, naming it, when it breaks the name rule — so no step is a dot-folder, the trash's
    among them — opens with a global library's folder or the demos', femkit's, lies inside a
    project, or would replace a file or folder (projects.md § 7)."""
    names.check(name, what="a project's name")
    steps = names.steps(name)
    if steps[0] in layout.libraries().values():
        raise UsageError(say("{name} would lie in {folder}, a global library, which holds no project; choose another "
                             "name", name=name, folder=f"{steps[0]}/"), code="in-library", subject=name)
    if steps[0] == layout.demos:
        raise UsageError(say("{name} would lie in {folder}, which holds the demos: only `project demos` places "
                             "projects there", name=name, folder=f"{steps[0]}/"), code="in-demos", subject=name)
    inner = location.along(ctx, top, tuple(steps[:-1])) if top.is_dir() else None
    if inner is not None:
        raise UsageError(say("{name} would lie inside the project {project}", name=name, project=inner.name),
                         code="inside-project", subject=name)
    target = Project(top, name)
    for i in range(1, len(steps) + 1):
        there = Project(top, "/".join(steps[:i])).folder
        if there.is_symlink() or (there.exists() and (i == len(steps) or not there.is_dir())):
            raise Refused(say("{path} already exists; choose another name", path=there), code="exists", subject=name)
    return target


def _seeds(ctx: Context, top: Path, layout: Layout) -> list[tuple[Library, dict[str, door.Shipped]]]:
    """Each global library the projects root ``top`` lacks — nothing at its folder — with femkit's
    shipped parts of its kind, which a new project copies into it (materials.md § 4): never over
    anything there."""
    return [(library, door.shipped(ctx.definitions, layout, kind)) for kind, folder in layout.libraries().items()
            if not ((library := Library(top, folder)).place.exists() or library.place.is_symlink())]


def _seeding(library: Library) -> str:
    """The step that seeds ``library``."""
    return f"seed-{library.folder}"


def _planned(req: NewRequest, ctx: Context) -> tuple[Path, Project, Project, list[str], list[Issue],
                                                     list[tuple[Library, dict[str, door.Shipped]]]]:
    """The root, the new project, what it copies, the files it copies, each it leaves out, and each
    global library the root lacks with what femkit ships of it."""
    top = location.stated(ctx)
    if top.exists() and not top.is_dir():
        raise _no_root(top)
    layout = layouts.read_once(ctx)
    target = _target(ctx, top, req.name, layout)
    source = _source(ctx, req.source, top, req.name)
    return top, target, source, *door.written(door.open_project(source, ctx)), _seeds(ctx, top, layout)


@operation(PROJECT_NEW, result=NewOutcome, subject="plan")
class ProjectNew:
    """Make a project from a template or one of your projects. It copies the files you write, never
    what femkit or a run wrote. A missing projects root is made, and a missing global library,
    starting with a copy of femkit's materials."""

    def observe(self, req: NewRequest, ctx: Context) -> dict:
        """Whether the root is there, each file the copy takes with its digest, and each library the
        root lacks with the digest of each of femkit's shipped parts it would take."""
        top, _, source, files, _, seeds = _planned(req, ctx)
        return {"root": top.is_dir(), "files": {f: persist.sha256(source.path(f)) for f in files},
                "libraries": {library.folder: {n: s.digest for n, s in copies.items()} for library, copies in seeds}}

    def plan(self, req: NewRequest, ctx: Context) -> Plan:
        """The steps, and each file the copy leaves out with why, as a note (projects.md § 7); a
        library the root lacks made and seeded first, under its lock (materials.md § 4)."""
        top, target, source, files, left, seeds = _planned(req, ctx)
        steps = [] if top.is_dir() else [Step(id="root", describe=f"make the projects root {text.path(top)}")]
        steps += [Step(id=_seeding(library), describe=f"make the global library {text.path(library.place)}, with a "
                                                      f"copy of femkit's {library.folder}: "
                                                      f"{', '.join(copies) or 'none'}")
                  for library, copies in seeds]
        steps.append(Step(id="copy", describe=f"copy {text.count(len(files), 'file')} of {req.source} to "
                                              f"{text.path(target.folder)}"
                                              + (", leaving out what the notes below name" if left else "")))
        libraries = {_seeding(library): {"folder": library.folder, "files": [f for s in copies.values() for f in s.files],
                                         "copied": {n: s.digest for n, s in copies.items()}}
                     for library, copies in seeds}
        return Plan(subjects=(target.subject, *(library.subject for library, _ in seeds)), steps=tuple(steps),
                    issues=left, holds={"root": str(top), "path": str(target.folder), "from": str(source.folder),
                                        "files": files, "libraries": libraries})

    def apply(self, plan: Plan, ctx: Context, observer) -> NewOutcome:
        req, held = NewRequest.model_validate(plan.request), plan.holds

        def do(step: Step, where: Path):
            if step.id == "root":
                persist.make_folder(Path(held["root"]))
            elif step.id in held["libraries"]:
                seed = held["libraries"][step.id]
                door.seed(Library(Path(held["root"]), seed["folder"]),
                          door.shipped_library(ctx.definitions, seed["folder"]),
                          seed["files"], seed["copied"])
            else:
                persist.copy_tree(Path(held["from"]), Path(held["path"]), only=held["files"])
            return "done", None

        status, log = run_steps(plan, ctx, observer, do)
        return NewOutcome(plan=plan, status=status, log=str(log), name=req.name, path=held["path"],
                          source=req.source or "", copied=held["files"] if status == "done" else [],
                          next=state.checking(ctx, Path(held["root"]), layouts.read_once(ctx),
                                              Project(Path(held["root"]), req.name)) if status == "done" else [])


# ------------------------------------------------------------------ what a project folder allows (projects.md § 7)

def _project(ctx: Context, req: ProjectRequest) -> tuple[Path, Layout, Project]:
    """The projects root, the layout, and the project the request names — or the one the command
    runs in."""
    return location.root(ctx), layouts.read_once(ctx), location.locate(ctx, req.project, Path.cwd())


def _allowing(ctx: Context, top: Path, layout: Layout, project: Project, action: str
              ) -> tuple[state.ProjectFolderFacts, Enum]:
    """The project folder's facts and state, where its state allows ``action`` — the project
    folder's table, the one source (projects.md § 7); refused otherwise in that state's own words,
    its next steps the state's (`Machine.require`): `job-running` while a job of this machine runs in
    it, `demo` for femkit's demo."""
    m = state.folder_machine(ctx)
    f = state.folder_facts(ctx, top, layout, project)
    s = m.observe(f)
    m.require(s, action, f, project.name)
    return f, s


def _place(ctx: Context, folder: Path) -> dict[str, Any]:
    """What a launch folder's own place gives the action its `maker.json` holds (jobs.md § 1.1): the
    project it lies in, by its name, found through the door from the folder's place under the
    projects root; none where it lies in none, or the root is not stated."""
    try:
        top = location.root(ctx)
    except Refusal:
        return {}
    here, real = Path(folder).resolve(), top.resolve()
    found = location.along(ctx, top, here.relative_to(real).parts) if here.is_relative_to(real) else None
    return {"project": found.name} if found is not None else {}


#: What this module hands the jobs domain at femkit's start, in the one shape (api.md § 6): what a
#: launch folder's own place gives its maker's action (jobs.md § 1.1), and the step a machine's setup
#: ends with, which `env bootstrap`, below this domain, ends with (envs.md § 7.3).
HANDS = makers.HandDown(places=(makers.FolderPlace(_place),),
                        setup=(view.command(PROJECT_DEMOS, note="place the demos in your projects root"),))


# ------------------------------------------------------------------ project demos (projects.md § 7)

class DemoRow(Model):
    name: str = Field(description="the demo, by name")
    project: str = Field(description="its path under the projects root, `demos/<name>`")
    state: str = Field(description="its state before this command")
    task: str = Field(description="what this does to it: `place`, `replace` or `leave`",
                      json_schema_extra={"doc": "projects.md § 7"})
    does: str = Field(description="what this does to it, in words: placed, replaced, or left as it is")
    aside: str | None = Field(default=None, description="for a demo replaced, where its old files go: its replaced/ "
                                                        "folder; once moved, the moment's folder in it")
    moved: list[str] = Field(default_factory=list, description="for a replaced demo, each file and folder moved "
                                                               "aside")


class DemosOutcome(Outcome):
    root: str = Field(description="the projects root")
    demos: list[DemoRow] = Field(default_factory=list, description="each demo, and what is done to it")
    next: list[view.Action] = Field(default_factory=list, description="the next steps: check each demo placed or "
                                    "replaced", json_schema_extra={"doc": "projects.md § 8"})

    @property
    def report(self) -> view.Report:
        done = self.status == "done"
        placed, replaced = (sum(d.task == how for d in self.demos) for how in (state.PLACE, state.REPLACE))
        said = (f"{text.count(placed, 'demo')} placed and {replaced} replaced in {text.path(self.root)}" if done else
                f"{text.count(placed, 'demo')} to place and {replaced} to replace in {text.path(self.root)}"
                if self.status == "planned" else "the demos are not placed")
        rows = [{"name": d.name, "state": d.state, "does": d.does if done or d.task == state.LEAVE else f"to be {d.does}",
                 **({"aside": text.path(d.aside) if d.aside else ""} if any(e.aside for e in self.demos) else {})}
                for d in self.demos]
        moved = [{"name": d.name, "moved": m} for d in self.demos for m in d.moved]
        return view.Report(blocks=[
            view.Text(text=said),
            view.Table.of(DemoRow, rows, "name", "state", "does", *(["aside"] if any(e.aside for e in self.demos) else [])),
            *([view.Table.of(DemoRow, moved, "name", "moved")] if moved else []),
            *([view.Next(label="check each", actions=self.next)] if self.next else [])])


@dataclass(frozen=True)
class _Demo:
    """One demo the request takes: its place, its facts, its state, and what this does to it — its
    table's task, by its name, and that task's word."""

    template: str
    project: Project
    facts: state.ProjectFolderFacts
    state: Enum
    task: str
    does: str
    aside: demos.Aside | None = None


def _demoing(req: DemosRequest, ctx: Context) -> tuple[Path, Layout, list[_Demo], list[Issue],
                                                       list[tuple[Library, dict[str, door.Shipped]]]]:
    """The root, the layout, each demo the request takes with what this does to it — the project
    folder's table's task in its state, guarded by whether the request names it — the findings on
    those it does nothing to, each its state's refusal, and each global library the root lacks
    (projects.md § 7)."""
    top = location.stated(ctx)
    if top.exists() and not top.is_dir():
        raise _no_root(top)
    layout = layouts.read_once(ctx)
    templates = catalogue.templates(ctx)
    unknown = [n for n in req.names if n not in templates]
    if unknown:
        raise UsageError(lines(none_of(n, DemosRequest, "names", ctx) for n in unknown),
                         tuple(view.command(PROJECT_DEMOS, names=[t]) for t in templates), code="no-such-demo",
                         subject=unknown[0])
    place = top / layout.demos
    if place.is_symlink() or (place.exists() and not place.is_dir()) or (place / PROJECT_FILE).exists():
        raise Refused(say("{place} is {what}: no demo can be placed in it", place=place,
                          what=say("a project" if (place / PROJECT_FILE).exists() else "no folder")),
                      code="demos-taken", subject=str(place))
    m = state.folder_machine(ctx)
    chosen: list[_Demo] = []
    issues: list[Issue] = []
    for name in dict.fromkeys(req.names or templates):
        project = demos.place_of(top, layout, name)
        f = state.folder_facts(ctx, top, layout, project, named=name in req.names)
        s = m.observe(f)
        if m.idle(s):               # it does nothing to it: its state's refusal said, a job's a warning
            issues.append(Issue.of(m.refusal(s, f, project.name), "warning" if s is m.states.held else "info"))
        (task,) = m.does(s, f) or (state.LEAVE,)
        fresh = demos.template(ctx, name)
        held = f.demo.copy if f.demo is not None else None
        chosen.append(_Demo(name, project, f, s, task, m.tasks[task],
                            demos.aside(project.folder, layout, held, fresh) if task == state.REPLACE else None))
    return top, layout, chosen, issues, _seeds(ctx, top, layout)


@operation(PROJECT_DEMOS, result=DemosOutcome, subject="plan")
class ProjectDemos:
    """Place the demos in your projects root, under demos/. With no name, each missing demo is placed
    and each out-of-date one you have not changed is replaced; one you changed, only when named.
    Your files are moved aside, never deleted."""

    def observe(self, req: DemosRequest, ctx: Context) -> dict:
        """Whether the root is there; each demo it acts on, with its record and the digest of each
        file it would move; each library the root lacks."""
        top, _, chosen, _, seeds = _demoing(req, ctx)
        return {"root": top.is_dir(),
                "demos": {d.template: {"does": d.does, "copy": d.facts.demo.copy.model_dump(mode="json")
                                       if d.facts.demo.copy is not None else None,
                                       "aside": d.aside.digests if d.aside is not None else None}
                          for d in chosen if d.task != state.LEAVE},
                "libraries": {library.folder: {n: s.digest for n, s in copies.items()} for library, copies in seeds}}

    def _rows(self, chosen: list[_Demo], top: Path, layout: Layout) -> list[DemoRow]:
        return [DemoRow(name=d.template, project=d.project.name, state=str(spoken(d.state.value)), task=d.task,
                        does=d.does,
                        aside=str(d.project.path(demos.replaced_folder(layout))) if d.aside is not None else None,
                        moved=[*(f"{t}/" for t in d.aside.folders), *d.aside.files] if d.aside is not None else [])
                for d in chosen]

    def plan(self, req: DemosRequest, ctx: Context) -> Plan:
        """The root and each library the root lacks made first; then each demo placed, or replaced
        — what replacing moves aside named, into the demo's `replaced/`, its moment's folder made as
        it runs (api.md § 3) — each it leaves as it is said why where it is not plain (projects.md
        § 7)."""
        top, layout, chosen, issues, seeds = _demoing(req, ctx)
        acting = [d for d in chosen if d.task != state.LEAVE]
        steps = [] if top.is_dir() or not acting else [Step(id="root", describe=f"make the projects root "
                                                                                f"{text.path(top)}")]
        seeds = seeds if acting else []
        steps += [Step(id=_seeding(library), describe=f"make the global library {text.path(library.place)}, with a "
                                                      f"copy of femkit's {library.folder}: "
                                                      f"{', '.join(copies) or 'none'}")
                  for library, copies in seeds]
        for d in acting:
            if d.task == state.PLACE:
                steps.append(Step(id=f"place:{d.template}", describe=f"place the demo {d.template} at "
                                                                     f"{text.path(d.project.folder)}"))
            else:
                at = d.project.path(demos.replaced_folder(layout))
                steps.append(Step(id=f"replace:{d.template}", describe=f"replace the demo {d.template}, moving "
                                  f"{text.count(d.aside.count, 'file')} aside into {text.path(at)}, listed below"))
        libraries = {_seeding(library): {"folder": library.folder, "files": [f for s in copies.values() for f in s.files],
                                         "copied": {n: s.digest for n, s in copies.items()}}
                     for library, copies in seeds}
        return Plan(subjects=(*(d.project.subject for d in acting), *(library.subject for library, _ in seeds)),
                    steps=tuple(steps), issues=issues,
                    holds={"root": str(top), "libraries": libraries,
                           "rows": [r.model_dump(mode="json") for r in self._rows(chosen, top, layout)],
                           "demos": {d.template: {"aside": {"folders": list(d.aside.folders), "files": list(d.aside.files)}
                                                  if d.aside is not None else None} for d in acting}})

    def outcome(self, plan: Plan, ctx: Context) -> DemosOutcome:
        """What the plan foresees: each demo, and what it does to it (api.md § 3)."""
        return self._outcome(plan, ctx, "planned", None)

    def _outcome(self, plan: Plan, ctx: Context, status: str, log: str | None,
                 aside: dict[str, str] | None = None) -> DemosOutcome:
        """The outcome, each demo replaced naming the moment's folder its files went into, once moved;
        then the check of each demo placed or replaced, as its folder's state allows it (projects.md
        § 7)."""
        held, aside = plan.holds, aside or {}
        rows = [DemoRow.model_validate({**r, **({"aside": aside[r["name"]]} if r["name"] in aside else {})})
                for r in held["rows"]]
        top, layout = Path(held["root"]), layouts.read_once(ctx)
        return DemosOutcome(plan=plan, status=status, log=log, root=held["root"], demos=rows,
                            next=[a for r in rows if r.task != state.LEAVE
                                  for a in state.checking(ctx, top, layout, Project(top, r.project))]
                            if status == "done" else [])

    def apply(self, plan: Plan, ctx: Context, observer) -> DemosOutcome:
        held, aside = plan.holds, {}
        top, layout = Path(held["root"]), layouts.read_once(ctx)

        def do(step: Step, where: Path):
            if step.id == "root":
                persist.make_folder(top)
            elif step.id in held["libraries"]:
                seed = held["libraries"][step.id]
                door.seed(Library(top, seed["folder"]), door.shipped_library(ctx.definitions, seed["folder"]),
                          seed["files"], seed["copied"])
            else:
                what, _, name = step.id.partition(":")
                project, fresh = demos.place_of(top, layout, name), demos.template(ctx, name)
                if what == "place":
                    demos.place(project, fresh)
                else:
                    moved = held["demos"][name]["aside"]
                    aside[name] = str(demos.replace(project, layout, fresh,
                                                    demos.Aside(tuple(moved["folders"]), tuple(moved["files"])),
                                                    clock.moment_name(ctx.now())))     # its moment, as it runs
            return "done", None

        status, log = run_steps(plan, ctx, observer, do)
        return self._outcome(plan, ctx, status, str(log), aside)



# ------------------------------------------------------------------ rename, remove, restore (projects.md § 7)

class MoveOutcome(Outcome):
    project: str = Field(description="what moved: the project, or the trash entry restored")
    to: str | None = Field(default=None, description="its new name, or its trash entry once it is moved there")
    path: str = Field(description="its folder now")
    jobs: list[str] = Field(default_factory=list, description="each job launched from it, now found in the "
                                                              "new folder, or forgotten on removal")
    how: str = Field(description="what was done: renamed, moved to the trash, or restored")
    next: list[view.Action] = Field(default_factory=list, description="the next steps")

    @property
    def report(self) -> view.Report:
        verb = self.how
        said = (f"{self.project} {verb}: {text.path(self.path)}" if self.status == "done" else
                f"{self.project} is to be {verb}: {text.path(self.path)}" if self.status == "planned" else
                f"{self.project} is not {verb}")
        return view.Report(blocks=[view.Text(text=said),
                                   *([view.Next(label="then", actions=self.next)] if self.next else [])])


def _jobs_step(moved: list[str], forget: bool) -> list[Step]:
    """The step that relocates — or, for the trash, forgets — the addresses of the ended jobs
    launched from a folder that moves (jobs.md § 5.4); none where there are none."""
    if not moved:
        return []
    return [Step(id="jobs", describe=("forget" if forget else "point to the new folder") + " the jobs launched from "
                                     f"it: {', '.join(moved)}")]


class _Move:
    """A project folder moved whole by one rename, never over anything there, never across file
    systems (`persist.move`), its ended jobs' addresses relocated or forgotten after (projects.md
    § 7). Its plan is `_moving`'s: the folder from, where it goes, and the outcome's fields; a place
    named by the moment of the move — a trash entry — is named by `_arriving` as the move runs,
    never by the plan (api.md § 3)."""

    def _moving(self, req: Any, ctx: Context) -> dict[str, Any]:
        raise NotImplementedError

    def _arriving(self, held: dict[str, Any], ctx: Context) -> dict[str, Any]:
        """Where the move puts the folder, as it runs: its name and its folder — the plan's, for a
        place no moment names."""
        return {"name": held["name"], "to": held["to"]}

    def _then(self, at: dict[str, Any], ctx: Context) -> list[view.Action]:
        """The outcome's next steps, once moved: the check of the project where it arrived, as its
        folder's state allows it (projects.md § 8)."""
        top = location.root(ctx)
        return state.checking(ctx, top, layouts.read_once(ctx), Project(top, at["name"]))

    def observe(self, req: Any, ctx: Context) -> dict:
        """What the move rests on: where from and to, the files it moves, and the jobs launched from it."""
        m = self._moving(req, ctx)
        return {"from": m["from"], "to": m["to"], "files": len(door.files_in(Path(m["from"]))),
                "jobs": [a.id for a in addresses.under(Path(m["from"]))]}

    def plan(self, req: Any, ctx: Context) -> Plan:
        m = self._moving(req, ctx)
        moved = [a.id for a in addresses.under(Path(m["from"]))]
        steps = [Step(id="move", describe=m["describe"]), *_jobs_step(moved, m["forget"])]
        return Plan(subjects=tuple(m["subjects"]), steps=tuple(steps), holds={**m, "jobs": moved})

    def outcome(self, plan: Plan, ctx: Context) -> MoveOutcome:
        return self._outcome(plan, ctx, "planned", None)

    def _outcome(self, plan: Plan, ctx: Context, status: str, log: str | None,
                 there: dict[str, Any] | None = None) -> MoveOutcome:
        held, done = plan.holds, status == "done"
        at = there if done and there else held          # where it is, once moved; where it goes, until then
        return MoveOutcome(plan=plan, status=status, log=log, project=held["project"], to=at["name"],
                           path=at["to"], jobs=held["jobs"] if done else [], how=held["how"],
                           next=self._then(at, ctx) if done else [])

    def apply(self, plan: Plan, ctx: Context, observer) -> MoveOutcome:
        held, there = plan.holds, {}

        def do(step: Step, where: Path):
            if step.id == "move":
                there.update(self._arriving(held, ctx))
                persist.move(Path(held["from"]), Path(there["to"]), replace=False)
            else:
                addresses.moved(Path(held["from"]), None if held["forget"] else Path(there["to"]))
            return "done", None

        status, log = run_steps(plan, ctx, observer, do)
        return self._outcome(plan, ctx, status, str(log), there)


@operation(PROJECT_RENAME, result=MoveOutcome, subject="plan")
class ProjectRename(_Move):
    """Rename a project, moving its folder. Nothing inside it changes, and its jobs keep their next
    steps. Refused while a job runs in it, and for a demo."""

    def _moving(self, req: RenameRequest, ctx: Context) -> dict[str, Any]:
        top, layout, project = _project(ctx, req)
        _allowing(ctx, top, layout, project, "rename")
        target = _target(ctx, top, req.new, layout)
        persist.one_rename(project.folder, target.folder)
        return {"from": str(project.folder), "to": str(target.folder), "project": project.name, "name": target.name,
                "forget": False, "subjects": [project.subject, target.subject], "how": "renamed",
                "describe": f"move {text.path(project.folder)} to {text.path(target.folder)}"}


@operation(PROJECT_REMOVE, result=MoveOutcome, subject="plan")
class ProjectRemove(_Move):
    """Move a project to the trash, .trash/ in the projects root. Nothing is deleted: `project
    restore` brings it back. Refused while a job runs in it, and for a demo."""

    def _moving(self, req: ProjectRequest, ctx: Context) -> dict[str, Any]:
        """The move into the trash, its entry not named yet: no plan holds the moment that names it
        (api.md § 3)."""
        top, layout, project = _project(ctx, req)
        _allowing(ctx, top, layout, project, "remove")
        trash = top / layout.trash
        persist.one_rename(project.folder, trash / names.flat(project.name))    # the trash's file system
        files = len(door.files_in(project.folder))
        return {"from": str(project.folder), "to": str(trash), "project": project.name, "name": None, "forget": True,
                "subjects": [project.subject], "how": "moved to the trash",
                "describe": f"move {project.name} ({text.count(files, 'file')}) to the trash, {text.path(trash)}"}

    def _then(self, at: dict[str, Any], ctx: Context) -> list[view.Action]:
        """What brings it back, and the trash's list: its trash entry's table's rows (projects.md
        § 7), as the move named them when it ran."""
        return [view.Action.model_validate(a) for a in at["next"]]

    def _arriving(self, held: dict[str, Any], ctx: Context) -> dict[str, Any]:
        """The trash entry, named by the moment the move runs (projects.md § 7), and what brings it
        back."""
        entry = _entry(held["project"], clock.moment_name(ctx.now()))
        return {"name": entry, "to": str(Path(held["to"]) / entry),
                "next": [a.model_dump(mode="json")
                         for a in state.restoring(ctx, layouts.read_once(ctx), entry, held["project"])]}


@operation(PROJECT_RESTORE, result=MoveOutcome, subject="plan")
class ProjectRestore(_Move):
    """Bring a project back from the trash. It comes back under the name it had, or the one --as
    gives."""

    def _moving(self, req: RestoreRequest, ctx: Context) -> dict[str, Any]:
        top = location.root(ctx)
        layout = layouts.read_once(ctx)
        entry = top / layout.trash / req.trashed
        found = TRASHED.fullmatch(req.trashed)
        if found is None or names.unflat(found["flat"]) is None or not entry.is_dir() or entry.is_symlink():
            raise UsageError(say("the trash holds no entry {entry}", entry=req.trashed),
                             (view.command(PROJECT_LIST, trash=True),),
                             code="no-such-trashed", subject=req.trashed)
        target = _target(ctx, top, req.name or names.unflat(found["flat"]), layout)
        persist.one_rename(entry, target.folder)
        return {"from": str(entry), "to": str(target.folder), "project": req.trashed, "name": target.name,
                "forget": False, "subjects": [target.subject], "how": "restored",
                "describe": f"move {text.path(entry)} back to {text.path(target.folder)}"}


# ------------------------------------------------------------------ project archive (projects.md § 7)

class LeftRow(Model):
    left: str = Field(description="what is left out: a folder or a link, by its path in the project")
    why: str = Field(description="why")
    files: int = Field(default=0, description="how many files it holds")
    size: int = Field(default=0, description="their size, in bytes")


class ArchiveOutcome(FileOutcome):
    project: str = Field(description="the project, by its name")
    files: int = Field(default=0, description="how many files go in")
    left: list[LeftRow] = Field(default_factory=list, description="what is left out, and why")
    rsync: view.Action | None = Field(default=None, description="the rsync line that copies the same files without a zip, "
                                      "run on the machine they go to; better for a large project")

    @property
    def report(self) -> view.Report:
        said = (f"{self.name}: {text.count(self.files, 'file')}, {self.size} bytes, stored" if self.status == "done" else
                f"{self.name} is to hold {text.count(self.files, 'file')}, {self.size} bytes, stored"
                if self.status == "planned" else f"{self.name} is not made")
        return view.Report(blocks=[
            view.Text(text=said),
            *([view.Table.of(LeftRow, [{"left": r.left, "why": r.why, "files": r.files, "size": r.size}
                                       for r in self.left], "left", "files", "size", "why")] if self.left else []),
            *([view.Next(label="or copy the same files without a zip, on the machine they go to",
                         actions=[self.rsync])] if self.rsync is not None else [])])


@dataclass(frozen=True)
class _Packed:
    """What an archive takes: each entry, what it leaves out, and its exact size."""

    entries: tuple[persist.ZipEntry, ...]
    left: tuple[LeftRow, ...]
    excluded: tuple[str, ...]       # the folders left out, by their paths from the project's folder

    @property
    def size(self) -> int:
        return persist.zip_size(self.entries)


def _packing(project: Project, layout: Layout, f: state.ProjectFolderFacts, with_runs: bool) -> _Packed:
    """What `project archive` takes of ``project`` (projects.md § 7), read off names and sizes
    alone: every file but those of the folders femkit or a run writes — every one but the project's
    local folder with ``with_runs`` — so a file the person put anywhere in it is never left out; a
    run still going left out whole; a link stored as one where it is relative and stays inside the
    project, left out and named where it cannot travel. Each entry by its path in the zip, under
    the project's last step."""
    local = layout.local()
    out = local | (frozenset() if with_runs else layout.made())
    going = [Path(r) for a in f.held for r in a.runs]
    top = names.last(project.name)
    entries: list[persist.ZipEntry] = []
    left: dict[str, list[int]] = {}
    why: dict[str, str] = {}
    links: list[str] = []

    def leave(key: str, reason: str, size: int) -> None:
        held = left.setdefault(key, [0, 0])
        held[0], held[1] = held[0] + 1, held[1] + size
        why[key] = reason

    for found in door.walk(project.folder):
        if found.kind == "folder":
            continue
        path, rel = project.folder / found.path, found.path
        first = PurePosixPath(rel).parts[0]
        run = next((r for r in going if path.is_relative_to(r)), None)
        if first in out:
            leave(f"{first}/", "femkit's files for this machine" if first in local else
                  f"{layout.writers[layout.folders[first].writer]} it: --with-runs takes it", found.size)
        elif run is not None:
            leave(f"{project.relative(run)}/", "a run still going: left out whole", found.size)
        elif found.kind == "link":
            target = os.readlink(path)
            if os.path.isabs(target) or not (path.parent / target).resolve().is_relative_to(project.folder.resolve()):
                links.append(rel)
            else:
                entries.append(persist.ZipEntry(f"{top}/{rel}", path, link=target))
        elif found.kind == "file":
            entries.append(persist.ZipEntry(f"{top}/{rel}", path, found.size))
    rows = [LeftRow(left=k, why=why[k], files=n, size=b) for k, (n, b) in sorted(left.items())]
    rows += [LeftRow(left=link, why="a link to outside the project", files=1)
             for link in sorted(links)]
    return _Packed(tuple(entries), tuple(rows), tuple(sorted({*(f"{f}/" for f in out), *left, *links})))


def _rsync(project: Project, packed: _Packed) -> view.Action:
    """The line that copies the same folder without a zip, run on the machine it goes to: from this
    machine's account and address, with the same exclusions (projects.md § 7)."""
    excluded = " ".join(f"--exclude={shlex.quote('/' + e)}" for e in packed.excluded)
    source = f"{getpass.getuser()}@{dirs.host()}:{shlex.quote(str(project.folder))}/"
    return view.shell(f"rsync -a {excluded + ' ' if excluded else ''}{source} {shlex.quote(names.last(project.name))}/")


def _archiving(req: ArchiveRequest, ctx: Context) -> tuple[Project, _Packed]:
    top, layout, project = _project(ctx, req)
    f, _ = _allowing(ctx, top, layout, project, "archive")
    return project, _packing(project, layout, f, req.with_runs)


@operation(PROJECT_ARCHIVE, result=ArchiveOutcome, subject="plan")
class ProjectArchive:
    """Write a project as one zip file. It holds the files you wrote; --with-runs adds what femkit
    and the runs wrote. A run still going and a link out of the project are left out. --to names the
    file to write."""

    def observe(self, req: ArchiveRequest, ctx: Context) -> dict:
        """What the archive rests on: each file it takes, with its size, and what it leaves out."""
        _, packed = _archiving(req, ctx)
        return {"entries": {e.name: e.link if e.link is not None else e.size for e in packed.entries},
                "left": [r.model_dump(mode="json") for r in packed.left]}

    def plan(self, req: ArchiveRequest, ctx: Context) -> Plan:
        """One step: the zip handed over, made as it is read — its files and its exact size read
        off names and sizes alone, nothing written (projects.md § 7); the project's lock held shared
        while its apply reads the plan's facts again."""
        project, packed = _archiving(req, ctx)
        name = f"{names.last(project.name)}.zip"
        step = Step(id="zip", describe=f"write {name}: {text.count(len(packed.entries), 'file')}, {packed.size} bytes, "
                                       "uncompressed")
        return Plan(shared=(project.subject,), steps=(step,),
                    holds={"project": project.name, "folder": str(project.folder), "name": name, "size": packed.size,
                           "files": len(packed.entries),
                           "entries": [[e.name, str(e.source), e.size, e.link] for e in packed.entries],
                           "left": [r.model_dump(mode="json") for r in packed.left],
                           "rsync": _rsync(project, packed).model_dump(mode="json")})

    def outcome(self, plan: Plan, ctx: Context) -> ArchiveOutcome:
        return self._outcome(plan, "planned", None)

    def _outcome(self, plan: Plan, status: str, log: str | None) -> ArchiveOutcome:
        held = plan.holds
        return ArchiveOutcome(plan=plan, status=status, log=log, project=held["project"], name=held["name"],
                              size=held["size"], files=held["files"],
                              left=[LeftRow.model_validate(r) for r in held["left"]],
                              rsync=view.Action.model_validate(held["rsync"]))

    def apply(self, plan: Plan, ctx: Context, observer) -> ArchiveOutcome:
        """The plan's facts read again under the project's lock, then the zip handed over: its bytes
        made as the surface takes them (`stream`), nothing written into femkit's home."""
        status, log = run_steps(plan, ctx, observer, lambda step, where: ("done", None))
        return self._outcome(plan, status, str(log))

    def stream(self, outcome: ArchiveOutcome, cut) -> Iterator[bytes]:
        """The zip's bytes, made as its files are read (`persist.zip_stream`): its length the plan's —
        a file shorter since it was measured ending it there, one longer sent cut at its measured
        size and handed to ``cut`` (api.md § 2.3)."""
        return persist.zip_stream((persist.ZipEntry(n, Path(s), size, link)
                                   for n, s, size, link in outcome.plan.holds["entries"]), cut)

    def sources(self, plan: Plan) -> tuple[str, ...]:
        """The folder the zip is made from: the project's (api.md § 2.3)."""
        return (plan.holds["folder"],)


# ------------------------------------------------------------------ project upload (projects.md § 7)

class UploadOutcome(Outcome):
    project: str = Field(description="the project, by its name")
    file: str = Field(description="the file written, by its path in the project")
    size: int = Field(description="its size, in bytes")
    sha256: str = Field(description="its SHA-256")
    replaces: bool = Field(default=False, description="whether it replaced a file")
    next: list[view.Action] = Field(default_factory=list, description="the next step: check the project")

    @property
    def report(self) -> view.Report:
        how = "replacing the file there" if self.replaces else "a new file"
        said = (f"wrote {self.file} in {self.project}: {self.size} bytes, {how}" if self.status == "done" else
                f"{self.file} is to be written in {self.project}: {self.size} bytes, {how}"
                if self.status == "planned" else f"{self.file} is not written")
        return view.Report(blocks=[view.Text(text=said),
                                   *([view.Next(label="then", actions=self.next)] if self.next else [])])


def _limit(ctx: Context, size: int) -> None:
    """``size`` held to `web.upload_max_mb`, a file's size limit (config.md § 3.1): refused,
    refused as an unset setting while it is unset (`settings.unset_refusal`), `Refused` · `too-large`
    past it."""
    key, limit = settings.UPLOAD_LIMIT, settings.upload_limit(ctx)
    if limit is None:
        raise settings.unset_refusal([key], say("uploads are off while {key} is unset", key=key))
    if size > limit.bytes:
        raise Refused(say("the file is {size}, over {key} ({limit})", size=say(text.count(size, "byte")), key=key,
                          limit=f"{limit.megabytes} MB"), tuple(settings.setting([key])), code="too-large", subject=key)


def _uploading(req: UploadRequest, ctx: Context) -> tuple[Project, Path, str, str | None]:
    """The project, where the file goes, its path from the project's folder, and the SHA-256 of the
    file it replaces — none where none is there — or refused as projects.md § 7's table says."""
    top, layout, project = _project(ctx, req)
    f, _ = _allowing(ctx, top, layout, project, "upload")
    folder = view.Fill.of(UploadRequest, "folder", choices=f.folders)
    yours = view.command(PROJECT_UPLOAD, project=project.name, fills=[folder, view.Fill(field="file", label="the file")])
    if req.folder not in f.folders or any(p.is_symlink() for p in _along(project, req.folder)):
        raise UsageError(say("{folder} is not a folder you upload to in {project}; yours: {folders}", folder=req.folder,
                             project=project.name, folders=list(f.folders)), (yours,), code="not-a-folder-of-yours",
                         subject=req.folder)
    name = req.file.name
    relative = name if req.folder == "." else f"{req.folder}/{name}"
    path = project.path(relative) if re.fullmatch(names.FILE_STEP, name) else None
    if path is None or path.is_symlink() or path.is_dir():
        raise UsageError(say("{name} cannot be a file's name here: use letters, digits, `.`, `_` and `-`, not starting "
                             "with `.` or `-`, and no folder's or link's name", name=name), (yours,),
                         code="bad-file-name", subject=name)
    _limit(ctx, req.file.size)
    opened = door.open_project(project, ctx)
    own = next((p.address for p in opened.parts.values() if p.file == relative and not p.library), None)
    own = own or next((Address(h.part.kind, h.part.name, file=h.name) for h in opened.held.values()
                       if h.file == relative and not door.in_library(h.part)), None)
    if own is not None:
        raise Refused(say("{file} is the file of {part}: change it in the editor, which first shows what the change "
                          "does", file=relative, part=str(own.part)), (door.file(opened, own).save,), code="part-file",
                      subject=str(own))
    return project, path, relative, persist.sha256(path)


def _along(project: Project, folder: str) -> list[Path]:
    """Each folder from the project's down to ``folder``, by its path from the project's folder."""
    steps = [] if folder == "." else list(PurePosixPath(folder).parts)
    return [project.path("/".join(steps[:i])) for i in range(1, len(steps) + 1)]


@operation(PROJECT_UPLOAD, result=UploadOutcome, subject="plan", surfaces=PAGE_ALONE)
class ProjectUpload:
    """Upload a file from the page into one of your project's folders, within web.upload_max_mb. A
    file there is replaced only once you confirm; a part's file only through the editor."""

    def observe(self, req: UploadRequest, ctx: Context) -> dict:
        """What the upload rests on: the file there now, by its SHA-256, or none."""
        _, _, relative, there = _uploading(req, ctx)
        return {"file": relative, "there": there}

    def plan(self, req: UploadRequest, ctx: Context) -> Plan:
        """One step: the file written, from its description — its name, size and SHA-256."""
        project, path, relative, there = _uploading(req, ctx)
        describe = (f"write {relative} ({req.file.size} bytes, SHA-256 {req.file.sha256})"
                    + (", replacing the file there" if there is not None else ""))
        return Plan(subjects=(project.subject,), steps=(Step(id="write", describe=describe),),
                    holds={"project": project.name, "path": str(path), "file": relative, "replaces": there is not None})

    def outcome(self, plan: Plan, ctx: Context) -> UploadOutcome:
        return self._outcome(plan, ctx, "planned", None)

    def _outcome(self, plan: Plan, ctx: Context, status: str, log: str | None) -> UploadOutcome:
        req, held = UploadRequest.model_validate(plan.request), plan.holds
        top = location.root(ctx)
        return UploadOutcome(plan=plan, status=status, log=log, project=held["project"], file=held["file"],
                             size=req.file.size, sha256=req.file.sha256, replaces=held["replaces"],
                             next=state.checking(ctx, top, layouts.read_once(ctx), Project(top, held["project"]))
                             if status == "done" else [])

    def apply(self, plan: Plan, ctx: Context, observer, upload) -> UploadOutcome:
        """The body the surface streams, written beside its place and taken in only where its size
        and SHA-256 are its plan's: `Refused` · `upload-differs` otherwise, nothing written."""
        req, held = UploadRequest.model_validate(plan.request), plan.holds

        def accept(written: Path) -> bool:
            return written.stat().st_size == req.file.size and persist.sha256(written) == req.file.sha256

        def do(step: Step, where: Path):
            if not persist.write_stream(Path(held["path"]), upload, accept):
                raise Refused(say("the file sent is not the one planned ({size}, SHA-256 {sha256}); nothing is "
                                  "written", size=say(text.count(req.file.size, "byte")), sha256=req.file.sha256),
                              (view.command(PROJECT_UPLOAD, **plan.request),),
                              code="upload-differs", subject=held["file"])
            return "done", None

        status, log = run_steps(plan, ctx, observer, do)
        return self._outcome(plan, ctx, status, str(log))
