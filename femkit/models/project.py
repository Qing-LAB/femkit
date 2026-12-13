"""The project file, `project.toml` (projects.md §§ 2–3, models.md § 3): what the project is, the
components and studies it names, and its definitions — the `models.project` part schema and its
check. The definitions themselves are read, checked and resolved once, by the models domain's
definitions (`femkit/models/definitions.py`), and handed to the check frame
(`femkit/projects/checking.py`), whose findings carry theirs.

Its findings, each at the project file's key:
- `package-held` (`packages`): in the project's one list of packages, a package femkit's recipe
  declares or pins for an environment that takes the list — what goes into it is the recipe's alone,
  so the entry is never delivered there, and still is to each other environment that takes the list
  (models.md § 2; envs.md § 3.6): a warning for its name alone, which that environment holds
  already; an error for a version it is held to, which the recipe decides;
- `no-such-part` (error): a component or study it names has no file; its right value the list
  with the closest name there put in its place, or, with none close, its choices the ones there;
- `not-named` (warning): a component or study is in its folder but the project file does not name
  it, nor a name close to it — inert, `study prep` makes no case of it; right: the list with it named.
"""

from __future__ import annotations

import re
from typing import Annotated, Any, Iterator

from pydantic import Field

from femkit.core.errors import Refusal
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import (DefinitionError, Model, as_reference, field_extras, matching, parse_text,
                                validate, whole)
from femkit.core.sentence import Sentence, lines, say, spoken
from femkit.definitions.models import CONSTRAINT, package_name
from femkit.envs import state as env_state
from femkit.models.definitions import Definition
from femkit.models.parts import cited, missing
from femkit.projects import door, location
from femkit.projects import layout as layouts
from femkit.projects.addresses import Address
from femkit.projects.checking import Checking, Registration
from femkit.projects.door import ProjectPart
from femkit.projects.project import PROJECT_FILE
from femkit.projects.schemas import PartFile

#: A conda package as the project file names it: its name, and the version it is held to, as conda
#: reads a constraint (`scikit-image`, `scikit-image>=0.24`) — the one form of a constraint.
PACKAGE = CONSTRAINT
#: A module's name, as `import` names it: `skimage`, `scipy.signal`.
MODULE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*")


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
PROJECT_SECTION = "3-write-each-part.md#the-project-file--projecttoml"
PACKAGES_SECTION = "1-install.md#your-scripts-own-packages"


class Package(Model):
    """A conda package whose module a script imports by a name other than the package's own."""

    conda: str = matching(PACKAGE, description="the conda package, with a version where one is needed: "
                                               "`scikit-image>=0.24`")
    module: str = matching(MODULE, description="the name a script imports it by: `skimage`")


class PipPackage(Model):
    """A package from pip, and the name a script imports it by (models.md § 2)."""

    pip: str = matching(PACKAGE, description="the pip package, with a version where one is needed: "
                                             "`example-tool>=1.2`")
    module: str = matching(MODULE, description="the name a script imports it by: `example_tool`")


#: One entry of a project's list of packages: a conda package by its name, or a table naming the conda
#: or pip package and the module a script imports it by (models.md § 2).
Entry = Annotated[str, Field(pattern=whole(PACKAGE.pattern))] | Package | PipPackage


class ProjectFile(PartFile):
    """`project.toml`: what the project is, the components and studies it names, and its
    definitions (projects.md § 3, models.md § 3)."""

    description: str = Field(description="what the project is, in a sentence or two")
    components: list[str] = as_reference("the project's components, by name: each in `components/<name>/`", "component",
                                         default_factory=list)
    studies: list[str] = as_reference("the project's studies, by name: each in `studies/<name>.toml`", "study",
                                      default_factory=list)
    definitions: dict[str, Definition] = Field(default_factory=dict, description="the project's definitions, by "
                                               "name: each a number with its unit, given as a value or computed in "
                                               "`definitions.py`",
                                               json_schema_extra={"doc": "models.md § 3", "manual": PROJECT_SECTION})
    # The one list of what the project's scripts import beyond femkit's environments. It names no
    # environment: the run layer's table says which environments take it (models.md § 2).
    packages: list[Entry] = Field(default_factory=list, description="the packages your scripts import beyond what "
                                  "femkit's environments hold: a conda package by its name, or a table naming the "
                                  "conda or pip package and the name a script imports it by",
                                  json_schema_extra={"doc": "models.md § 2", "manual": PACKAGES_SECTION})


def check(c: Checking, part: ProjectPart) -> Iterator[Issue]:
    """The project file's own rules (projects.md § 3, models.md § 3). A part the project file does
    not name, but which a name it holds without a file most likely misspells, is that name's
    finding alone (`parts.cited`): one mistake, said once, its right value the list with the name
    put right."""
    data: ProjectFile = part.data
    yield from cited(c, part)
    meant_by = {m.near for m in missing(c, part) if m.near is not None}
    for name, field in ProjectFile.model_fields.items():
        kind, key = field_extras(field).get("ref"), field.alias or name
        if kind not in c.opened.layout.kinds:
            continue
        named = getattr(data, name)
        for other in sorted(p.address.name for p in c.opened.parts.values() if p.address.kind == kind):
            if other not in named and other not in meant_by:
                yield c.issue(part, key, code="not-named", severity="warning", label=other, right=[*named, other],
                              sentence=say("the {kind} {name} is not listed in the project file, so it is not used",
                                           kind=spoken(kind), name=other))
    for entry in listed(data):
        constraint = PACKAGE.fullmatch(_name(entry))
        name, version = constraint.group("name"), constraint.group("version")
        holding = sorted(e for e in c.taking if name in c.held.get(e, ()))
        if holding:
            yield c.issue(part, PACKAGES, code="package-held", label=_name(entry),
                          severity="error" if version else "warning",
                          sentence=say("{name} is in {environments} already, {rest}", name=name,
                                       environments=holding,
                                       rest=say("at the version femkit sets, not this one: write it without the "
                                                "version, or remove it") if version
                                       else say("so this entry is ignored there")))


def _name(entry: str | Package | PipPackage) -> str:
    """The constraint an entry declares: its conda package's, or its pip package's."""
    return entry.conda if isinstance(entry, Package) else entry.pip if isinstance(entry, PipPackage) else entry


#: The project file's one list of packages: its field's key, as the file writes it.
PACKAGES = ProjectFile.model_fields["packages"].alias or "packages"


def listed(data: Any) -> list[str | Package | PipPackage]:
    """The entries a project file lists in its one list of packages, as it writes them (models.md
    § 2); none for a project file that does not load, or a list that holds none."""
    return list(data.packages) if isinstance(data, ProjectFile) else []


def modules(data: Any) -> list[str]:
    """The names a project's scripts import its packages by (models.md §§ 2, 5.2): each package's own
    name, or the module its entry states."""
    return [e.module if isinstance(e, (Package, PipPackage)) else package_name(e) for e in listed(data)]


def adding(module: str) -> Sentence:
    """What would let a project's script import ``module``, which neither its environment nor the
    project gives (models.md §§ 2, 5.2): its package added to the project file's one list of
    packages, the line said whole — the package by the module's own name, or a table naming both
    where the package is named otherwise or is pip's; a sentence's part (core.md § 12)."""
    return say("to import it, add its package to {key} in the project file: {line}, or {both} where its conda name "
               "differs, or {pip} for a package from pip", key=PACKAGES, line=f'{PACKAGES} = ["{module}"]',
               both=f'{{ conda = "NAME", module = "{module}" }}', pip=f'{{ pip = "NAME", module = "{module}" }}')


class Listed(Model):
    """A project file's one list of packages, read alone, by the project file's schema of it
    (`ProjectFile.packages`; envs.md § 3.6)."""

    packages: list[Entry] = Field(default_factory=list, description=ProjectFile.model_fields["packages"].description)


def declared(ctx: Context) -> env_state.DeclaredPackages:
    """Every package the projects under the projects root list in their one list, as each writes it
    (models.md § 2; envs.md § 3.6) — the conda ones, and the pip ones apart: what each environment
    that takes them is installed with on this machine beside femkit's own set. Each project file is
    read alone, by the door's read of one part's file on its own (`door.read_alone`, projects.md
    § 6), and its list through the project file's schema of it (`Listed`), never by opening the
    project, so a project whose other parts or keys do not load still declares its packages. None
    where no projects root is stated or made. A list that does not load adds nothing, and nor does a
    project file that is no TOML: a note at it says why (envs.md § 3.6)."""
    packages: list[str] = []
    pip: list[str] = []
    notes: list[Issue] = []
    try:
        found = location.projects(ctx)
    except Refusal:
        return env_state.DeclaredPackages()
    layout = layouts.read_once(ctx)
    for project in found:
        file = project.path(PROJECT_FILE)

        def unread(why: Sentence, listing: bool) -> Issue:
            where = say("its {key} list", key=PACKAGES) if listing else say("its project file")
            return Issue(severity="info", code="packages-unread", subject=project.name, file=str(file),
                         sentence=say("the project {project} adds no package: {where} does not load: {why}",
                                      project=project.name, where=where, why=why))

        try:
            text = door.read_alone(project, layout, Address(layout.project_kind, None))
            data = parse_text(text, file) if text is not None else {}
        except (DefinitionError, OSError) as exc:
            notes.append(unread(_why(exc), False))
            continue
        try:
            held = validate(Listed, {PACKAGES: data[PACKAGES]} if PACKAGES in data else {}, file)
        except DefinitionError as exc:
            notes.append(unread(_why(exc), True))
            continue
        packages += [_name(e) for e in held.packages if not isinstance(e, PipPackage)]
        pip += [e.pip for e in held.packages if isinstance(e, PipPackage)]
    return env_state.DeclaredPackages(packages=packages, pip=pip, notes=notes)


def _why(exc: DefinitionError | OSError) -> Sentence:
    """Why a project file, or its list of packages, does not load: each problem at its key, each its
    own sentence (core.md § 12)."""
    if not isinstance(exc, DefinitionError):
        return Sentence.plain(exc.strerror or str(exc))
    return lines((say("{key}: {reason}", key=p.path, reason=p.reason) if p.path else p.reason
                  for p in exc.problems), "; ")


KEY = "models.project"   # the key the layout names this schema by (projects.md § 4)

REGISTERS = Registration(schemas={KEY: ProjectFile}, checks={KEY: check}, packages=declared)
