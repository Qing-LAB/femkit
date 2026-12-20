"""Where projects are (projects.md § 1): one projects root, `paths.projects` in config.toml,
holding the global library of each kind the layout declares with one (`materials/`) and the
projects. A command names a project as a whole: by its path from the root, or, with none named,
by the folder it runs in, when that folder is the project or lies inside it. A project is the
folder holding `project.toml`; every path inside it is relative, so it moves whole. The first
`project demos` or `project new` makes the root; every other command refuses a root that is no
folder, naming it.

Paths in a project are formed by `Project.path` alone.
"""

from __future__ import annotations

from pathlib import Path

from femkit.config import settings
from femkit.core import actions
from femkit.core.commandline import spelling
from femkit.core.errors import Refused, UsageError
from femkit.core.operations import Context
from femkit.core.sentence import say
from femkit.projects import layout as layouts
from femkit.projects import names
from femkit.projects.project import PROJECT_FILE, Project
from femkit.projects.requests import PROJECT_DEMOS, PROJECT_LIST, PROJECT_NEW, ProjectRequest

KEY = settings.PROJECTS        # the setting that names the root (config.md § 3)


def _change_root() -> actions.Action:
    """The step that states another root in place of one stated: `config set`, its value to fill —
    `config init` never replaces a value (config.md § 3.2)."""
    return settings.setting([KEY], note="the folder that holds your projects")[0]


def _make_root() -> tuple[actions.Action, ...]:
    """What makes the root: femkit's demos placed — the first offered — or the first project."""
    return (actions.command(PROJECT_DEMOS, note="placing the demos makes it"),
            actions.command(PROJECT_NEW, note="or your first project makes it",
                            fills=[actions.Fill(field="name", label="the new project's name"),
                                   actions.Fill(field="source", label="a template, or a project to copy")]))


def stated(ctx: Context) -> Path:
    """`paths.projects`, whether a folder is there or not yet; refused while unset, as every unset
    setting is (`settings.unset_refusal`): `config init`, which asks for it, its next step."""
    folder = settings.load(ctx).config.paths.projects
    if folder is None:
        raise settings.unset_refusal([KEY], say("no projects root: {key} is unset", key=KEY))
    return folder


def root(ctx: Context) -> Path:
    """The projects root, `paths.projects` (`stated`); `Refused` (code `no-root`, naming the
    `project demos` and the `project new` that make it, and the `config set` that states another)
    when it is no folder."""
    folder = stated(ctx)
    if not folder.is_dir():
        raise Refused(say("the projects root {root} ({key}) is not a folder: `project demos` or a first `project new` "
                          "makes it", root=folder, key=KEY), (*_make_root(), _change_root()), code="no-root",
                      subject=str(folder))
    return folder


def libraries(ctx: Context) -> frozenset[str]:
    """The folders at the root that hold no project: a global library, one for each kind the layout
    declares with one, and the trash (projects.md §§ 1, 4)."""
    layout = layouts.read_once(ctx)
    return frozenset({*layout.libraries().values(), layout.trash})


def _holds_none(steps: tuple[str, ...], held: frozenset[str]) -> bool:
    """A folder, by its steps from the root, that holds no project: a global library at the root,
    or a `.`-folder (projects.md § 1)."""
    return (len(steps) == 1 and steps[0] in held) or steps[-1].startswith(".")


def project_at(top: Path, name: str) -> Project | None:
    """The project ``name`` names under ``top`` — a projects root, or femkit's templates — when its
    folder holds the project file, what makes a folder a project (projects.md § 2); None when it
    does not, or ``name`` breaks the name rule. The one test of whether a folder is a project."""
    if not names.valid(name):
        return None
    candidate = Project(top, name)
    return candidate if candidate.path(PROJECT_FILE).is_file() else None


def _is_project(top: Path, steps: tuple[str, ...]) -> Project | None:
    """The project the folder at ``steps`` from the root is, when it holds `project.toml`."""
    return project_at(top, "/".join(steps))


def along(ctx: Context, top: Path, steps: tuple[str, ...]) -> Project | None:
    """The project a folder, by its steps from the root ``top``, is or lies inside: the first
    folder from the root down that holds `project.toml` — a project inside another's folder is not
    looked for, and a global library, a `.`-folder or a folder the name rule cannot name holds none."""
    held = libraries(ctx)
    for i in range(1, len(steps) + 1):
        if _holds_none(steps[:i], held) or not names.valid(steps[i - 1]):
            return None
        if found := _is_project(top, steps[:i]):
            return found
    return None


def projects(ctx: Context) -> list[Project]:
    """Every project under the root, by name; the global libraries and `.`-folders are none."""
    top = root(ctx)
    held = libraries(ctx)
    found: list[Project] = []

    def look(folder: Path, steps: tuple[str, ...]) -> None:
        for child in folder.iterdir():
            here = (*steps, child.name)
            if not child.is_dir() or _holds_none(here, held) or not names.valid(child.name):
                continue                                       # a folder the name rule cannot name holds none
            if project := _is_project(top, here):
                found.append(project)                          # what lies inside it is the project's
            else:
                look(child, here)                              # a group folder

    look(top, ())
    return sorted(found, key=lambda p: p.name)


def named(ctx: Context, name: str) -> Project:
    """The project ``name`` names from the root. `UsageError` (code `no-such-project`, subject the
    name) for a name with no project."""
    top = root(ctx)
    wanted = Project(top, name)   # the name rule: `bad-name`
    if along(ctx, top, tuple(names.steps(name))) != wanted:
        raise UsageError(say("no project {name} under the projects root {root}", name=name, root=top),
                         (actions.command(PROJECT_LIST, note="the projects there"),), code="no-such-project",
                         subject=name)
    return wanted


def locate(ctx: Context, name: str | None, cwd: Path) -> Project:
    """The project ``name`` names from the root (`named`); with none, the one ``cwd`` is or lies
    inside (the nearest folder holding `project.toml`, below the root; a project inside another's
    folder is not looked for). `UsageError` (code `not-in-a-project`, subject ``cwd``) when none is
    named and ``cwd`` is in none."""
    if name is not None:
        return named(ctx, name)
    top = root(ctx)
    # The root and the folder compared as the file system has them: a command runs in a real path,
    # and the root may be stated through a link.
    here, real = cwd.resolve(), top.resolve()
    found = along(ctx, top, here.relative_to(real).parts) if here.is_relative_to(real) else None
    if found is None:
        raise UsageError(say("{folder} is not in a project under {root}: name one with {option}, or run the command "
                             "in its folder", folder=cwd, root=top,
                             option=spelling("project", ProjectRequest.model_fields["project"]).flag),
                         (actions.command(PROJECT_LIST, note="the projects there, to name one"),),
                         code="not-in-a-project", subject=str(cwd))
    return found
