"""A part's state (projects.md § 8): observed, never stored, by the rules
`femkit/data/states/part.toml` declares over the facts gathered and named here — whether the
part's file loads, the errors `project check` has on it, and, for a study, whether a part it uses,
one reading it or one serving it has one, or any part of a kind naming the studies it reads does not
load — those
parts told by a layer above the door, since only it reads a study; a
warning or a note changes no state — and its next steps, the rows its state's table gives it: a
study whose cases `study prep` can make, its prep, asking the engine of those that can solve it,
which that layer says too, since only it reads a study's cases — none of them while an error stands
anywhere in the project, the first error being the project's next step: the one filter every reader
of the parts' steps reads through (`observe`). The errors on a part are one predicate, `errors`: its
state reads it, a study's state reads it on each of those parts, and so does what refuses the
study's prep (models.md §§ 5.2, 5.3) — the findings on it, by their subject (`on`).
A project's state is a count over its parts, never a machine of its own.

A project folder — the folder a project is, under the projects root — is another subject: what may
be done to it, by the rules `femkit/data/states/project_folder.toml` declares over the facts gathered
here (`folder_facts`): `held` while a job still runs in it, or one launched on another host may, past that a
demo's states for a demo's place (`demos.py`), otherwise `free` (projects.md § 7); what each state
refuses, in its table's words; and what `project demos` does to a demo's place in each. An entry of
the trash is a third subject: what brings it back, and the trash's list, by the rules
`femkit/data/states/trash_entry.toml` declares (`restoring`)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path, PurePosixPath
from typing import Callable, Iterable, Mapping, Sequence

from femkit.core import actions, states
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.sentence import Sentence, say
from femkit.definitions import catalogue
from femkit.projects import demos, names
from femkit.projects.door import Opened, ProjectPart, walk
from femkit.projects.layout import Layout
from femkit.projects.project import Project


@dataclass(frozen=True)
class PartFacts:
    """What is observed of one part."""

    loads: bool          # its file loads
    errors: int          # the errors on it
    project: str         # its project, by its name: what its steps name
    uses_errors: bool             # for a study, a part it uses, that reads it or that serves it has an error
                                  # on it, or an observables part does not load (`cases.broken`); false for
                                  # any other
    prepares: str | None = None   # for a study whose cases `study prep` can make, its name; none for any other
    engines: tuple[str, ...] | None = None   # for such a study, the engines that can solve it: what its prep's
                                             # engine may be; none where that cannot be told, or for any other


BINDING = states.Binding("part", {
    "loads": lambda f: f.loads,
    "errors": lambda f: f.errors > 0,
    "uses_errors": lambda f: f.uses_errors,
}, values={"project": lambda f: f.project, "study": lambda f: f.prepares},
   choices={"engine": lambda f: f.engines}, drawn=True)


def on(opened: Opened, part: ProjectPart, issues: Iterable[Issue]) -> list[Issue]:
    """The findings among ``issues`` on ``part``, by their subject — a file of it, `<kind>:<name>@<file>`,
    among them (`Opened.owner`; projects.md § 8)."""
    return [i for i in issues if opened.owner(i.subject) is part]


def errors(opened: Opened, part: ProjectPart, issues: Iterable[Issue]) -> list[Issue]:
    """The errors among ``issues`` on ``part`` (`on`): what stops what it would stop — its state
    `errors`, and the prep of a study that uses it, that it reads, or that it serves as a translator
    (projects.md § 8; models.md §§ 5.2, 5.3; workflow.md § 2.4). A warning or a note stops nothing."""
    return [i for i in on(opened, part, issues) if i.severity == "error"]


def facts(opened: Opened, part: ProjectPart, issues: Iterable[Issue], prepares: Mapping[str, Sequence[str] | None],
          broken: Iterable[str]) -> PartFacts:
    """The part's facts, from the project as opened, the findings on its parts, the studies whose
    cases `study prep` can make, by their addresses, each with the engines that can solve it — none
    where that cannot be told — and the studies a part they use, one reading them or a translator
    serving them has an error on, or that an observables part that does not load stops, ``broken``,
    by their addresses: what the models domain, which reads a study, tells (`cases.broken`; models.md
    §§ 5.2, 5.3)."""
    mine = on(opened, part, issues)
    held = prepares.get(str(part.address))
    return PartFacts(loads=part.data is not None, errors=sum(i.severity == "error" for i in mine),
                     project=opened.project.name, uses_errors=str(part.address) in broken,
                     prepares=part.address.name if str(part.address) in prepares else None,
                     engines=tuple(held) if held is not None else None)


def erred(issues: Iterable[Issue]) -> bool:
    """Whether an error stands among ``issues``, the project's findings: then the first error is
    the project's next step, and no part's next step is offered beside it — a warning or a note is
    never the next step (projects.md § 8; models.md § 11.2)."""
    return any(i.severity == "error" for i in issues)


def observe(ctx: Context, opened: Opened, issues: Iterable[Issue], prepares: Mapping[str, Sequence[str] | None],
            broken: Iterable[str], filtered: bool = True) -> dict[str, states.Seen[PartFacts]]:
    """Each part as the opened project shows it, by its address — its state, its word and its next
    steps, in the one shape every view gives (`states.Seen`; core.md § 7) — from the project's findings
    ``issues``, the studies whose cases `study prep` can make, ``prepares``, by their addresses,
    each with the engines that can solve it, which its prep asks of, and the studies in `uses_errors`,
    ``broken``, by their addresses (`facts`) — every part's next steps none while an error stands among ``issues``
    (`erred`): the one filter of `project check`, `project graph`, `study list` and `case list`
    (projects.md § 8). Not ``filtered``, each part's next steps are its own row's, whatever stands
    elsewhere: a change's impact, whose line about a study waits for that study's prep (workflow.md
    § 10)."""
    machine = catalogue.machine(ctx, BINDING)
    issues, broken = list(issues), frozenset(broken)
    offered = not (filtered and erred(issues))
    return {address: machine.seen(address, facts(opened, part, issues, prepares, broken), offered)
            for address, part in opened.parts.items()}


def heading(ctx: Context) -> str:
    """The heading the parts' next steps stand under, as their table words it (projects.md § 8)."""
    return catalogue.machine(ctx, BINDING).heading or ""


def steps(seen: dict[str, states.Seen], order: Iterable[str]) -> list[actions.Action]:
    """Every part's next steps, the parts in ``order``, each step once (projects.md § 8)."""
    return list({a.command: a for address in order if address in seen for a in seen[address].next}.values())


# ------------------------------------------------------------------ a project folder (projects.md § 7)

@dataclass(frozen=True)
class JobIn:
    """A job still going in a folder, as the run layer's one containment test answers it (jobs.md
    § 5.4): its folder; for one started on another host, which cannot be asked from here, that host;
    and each run of its stages that has started and not ended, by its path — what an archive leaves
    out whole (projects.md § 7)."""

    folder: str
    host: str | None = None
    runs: tuple[str, ...] = ()


@dataclass(frozen=True)
class JobsAnswer:
    """What the run layer answers the projects domain, handed at femkit's start through the registry,
    which binds the run layer's readers to it — this design-layer package imports nothing of the run
    layer (framework.md § 7.1): each job still going under a folder, the one containment test, by its
    start records, however it was started; the jobs launched from this machine whose addresses lie
    under a folder, by their IDs; and those addresses moved with the folder to where it now lies —
    relocated, or forgotten for a folder moved to the trash, where the last value says so — by the IDs
    of those it relocated or forgot (jobs.md § 5.4)."""

    going: Callable[[Context, Path], list[JobIn]]
    under: Callable[[Path], list[str]]
    moved: Callable[[Context, Path, Path, bool], list[str]]


#: What the run layer answers, as femkit's start handed it.
_JOBS: list[JobsAnswer] = []


def provide(answer: JobsAnswer) -> None:
    """Hand the projects domain the run layer's answers (api.md § 6): the registry's binding, made at
    femkit's start."""
    _JOBS[:] = [answer]


def jobs() -> JobsAnswer:
    """The run layer's answers, as femkit's start handed them; asked before it, a defect."""
    if not _JOBS:
        raise RuntimeError("the run layer's answers are asked before femkit's start handed them (registry.operations, "
                           "api.md § 6)")
    return _JOBS[0]


@dataclass(frozen=True)
class ProjectFolderFacts:
    """What is observed of a project folder under the projects root: the jobs still running in it,
    and another host's, which may — the run layer's one containment test — and, for a demo's place,
    its demo's facts; the folders an upload may go into."""

    project: str                                    # its name: its path from the projects root
    held: tuple[JobIn, ...]                         # each job running in it, or another host's that may
    demo: demos.DemoFacts | None                    # for `demos/<template>`, its demo's facts
    folders: tuple[str, ...] = ()                   # the folders of it an upload may go into
    named: bool = False                             # `project demos` names its demo: whether a changed one
                                                    # is replaced

    @property
    def job(self) -> str | None:
        """The folder of the first job running in it on this host, which `job cancel` stops; none
        where only another host's may run, which cannot be asked from here (jobs.md § 5.4)."""
        return next((j.folder for j in self.held if j.host is None), None)

    @property
    def jobs(self) -> list[str | Sentence]:
        """Each job running in it, by its folder, each its own value (core.md § 12), one started on
        another host with where to ask."""
        return [j.folder if j.host is None else say("{job} (on {host}: ask there)", job=j.folder, host=j.host)
                for j in self.held]


#: What `project demos` does to a demo's place, its table's tasks (projects.md § 7).
PLACE, REPLACE, LEAVE = "place", "replace", "leave"

FOLDER = states.Binding("project_folder", {
    "in_job": lambda f: bool(f.held),
    "demo": lambda f: f.demo is not None,
    "named": lambda f: f.named,
    "edited": lambda f: f.demo is not None and bool(f.demo.edited),
}, values={"project": lambda f: f.project, "job": lambda f: f.job, "jobs": lambda f: f.jobs},
   choices={"folder": lambda f: f.folders}, reads=frozenset({"in_job", "free"}),
   acts=frozenset({"rename", "remove", "archive", "upload", demos.CHECK}), tasks=frozenset({PLACE, REPLACE, LEAVE}),
   past=demos.BINDING, hands=lambda f: f.demo)


def folder_machine(ctx: Context) -> states.Machine:
    """The project folder's machine, read from `project_folder.toml`, past it a demo's (`demo.toml`)."""
    return catalogue.machine(ctx, FOLDER)


def checking(ctx: Context, top: Path, layout: Layout, project: Project,
             opened: Opened | None = None) -> list[actions.Action]:
    """The check of the project ``project`` under the projects root ``top``, as its folder's state
    allows it — its table's `check` row: what an operation that writes the project's files ends with
    (projects.md § 8; api.md § 2.3); ``opened``, the project as the invocation opened it, where it
    did (`folder_facts`)."""
    return folder_steps(ctx, top, layout, project, demos.CHECK, opened=opened)


def folder_steps(ctx: Context, top: Path, layout: Layout, project: Project, *only: str,
                 opened: Opened | None = None) -> list[actions.Action]:
    """The steps of the rows ``only`` names that the folder of the project ``project`` under ``top``
    allows in its state (`Machine.next`): one operation's step of the project's, never written by
    hand (api.md § 2.3)."""
    m = folder_machine(ctx)
    f = folder_facts(ctx, top, layout, project, opened=opened)
    return list(m.next(m.observe(f), f, *only))


def upload_folders(project: Project, layout: Layout) -> tuple[str, ...]:
    """Every folder of the project the layout declares as the person's, by its path from the
    project's folder (projects.md § 7): the project's own, `.`; each part kind's folder, there or
    not, so a remote project can gain a new part; each folder the person writes — `custom/` — there
    or not; and every folder inside those, a group's or a part's, never through a link."""
    tops = [k.folder for k in layout.kinds.values() if k.folder] + layout.person_writes()
    found = {".", *tops}
    for top in tops:
        base = project.folder / top
        if not base.is_symlink():
            found |= {f"{top}/{f.path}" for f in walk(base, lambda path: not PurePosixPath(path).name.startswith("."))
                      if f.kind == "folder" and not PurePosixPath(f.path).name.startswith(".")}
    return tuple(sorted(found))


# ------------------------------------------------------------------ an entry of the trash (projects.md § 7)

@dataclass(frozen=True)
class TrashFacts:
    """What is observed of an entry of the trash: its name, as `project list --trash` shows it, and
    whether it was removed from the demos' folder, femkit's, so it comes back under a name asked for."""

    entry: str
    demo: bool


#: The trash entry's table's row the trash's list reads by name: what brings an entry back.
RESTORE = "restore"

TRASHED = states.Binding("trash_entry", {"demo": lambda f: f.demo}, values={"entry": lambda f: f.entry},
                         acts=frozenset({RESTORE}))


def restoring(ctx: Context, layout: Layout, entry: str, name: str, *only: str) -> list[actions.Action]:
    """What brings the trash's ``entry`` back — removed from ``name`` — and the trash's list, as its
    table's rows give them (`trash_entry.toml`; projects.md § 7), given ``only``, the rows it names
    alone: the one home of a removed project's restore, for its removal's next steps and its row in
    the trash's list alike."""
    m = catalogue.machine(ctx, TRASHED)
    f = TrashFacts(entry, names.steps(name)[0] == layout.demos)
    return list(m.next(m.observe(f), f, *only))


def folder_facts(ctx: Context, top: Path, layout: Layout, project: Project, named: bool = False,
                 opened: Opened | None = None) -> ProjectFolderFacts:
    """The facts of the project folder ``project`` under the projects root ``top``, observed once in
    an invocation however often it is asked (api.md § 2.4): the jobs still running in it, and for a
    demo's place, `demos/<template>`, its demo's facts — each file of the person's by its SHA-256 as
    the project ``opened`` read it, where the invocation opened it — and ``named``, whether `project
    demos` names that demo."""
    def observed() -> ProjectFolderFacts:
        steps = names.steps(project.name)
        folders = upload_folders(project, layout) if project.folder.is_dir() else ()
        demo = demos.facts(ctx, top, layout, steps[1], folders, opened) \
            if len(steps) == 2 and steps[0] == layout.demos else None
        return ProjectFolderFacts(project.name, tuple(jobs().going(ctx, project.folder)), demo, folders)

    held = ctx.cached(f"project folder {project.folder.resolve()}", observed)
    return replace(held, named=named) if named else held
