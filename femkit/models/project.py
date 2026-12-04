"""The project file, `project.toml` (projects.md §§ 2–3, models.md § 3): what the project is, the
components and studies it names, and its definitions — the `models.project` part schema and its
check. The definitions themselves are read, checked and resolved once, by the models domain's
definitions (`femkit/models/definitions.py`), and handed to the check frame
(`femkit/projects/checking.py`), whose findings carry theirs.

Its findings, each at the project file's key:
- `package-held` (`<environment>.packages`): in the table named after an environment that takes a
  project's packages, a package femkit's recipe declares or pins for that environment — what goes
  into it is the recipe's alone, so the entry is never delivered (definitions.md § 4.7): a warning
  for its name alone, which that environment holds already; an error for a version it is held to,
  which the recipe decides;
- `no-such-part` (error): a component or study it names has no file; its right value the list
  with the closest name there put in its place, or, with none close, its choices the ones there;
- `not-named` (warning): a component or study is in its folder but the project file does not name
  it, nor a name close to it — inert, `study prep` makes no case of it; right: the list with it named;
- `made-step` (error), at `studies`: a study's name with a step a stage's or a launch folder's path
  takes after a study's name — a stage kind, or `launch` — so its folder under `runs/` would lie
  inside another study's (projects.md § 5); the stage kinds read from their declaration.
"""

from __future__ import annotations

import re
from typing import Annotated, Any, Iterator

from pydantic import Field

from femkit.core.errors import Refusal
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import (DefinitionError, Model, as_reference, classes, field_extras, matching, parse_text,
                                validate, whole)
from femkit.core.words import quoted
from femkit.definitions.models import CONSTRAINT, package_name, taken
from femkit.envs import state as env_state
from femkit.models.definitions import Definition
from femkit.models.parts import cited, missing
from femkit.projects import door, location, names
from femkit.projects import layout as layouts
from femkit.projects.addresses import Address
from femkit.projects.checking import Checking, Registration
from femkit.projects.door import Part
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
    """A package whose module a script imports by a name other than the package's own."""

    conda: str = matching(PACKAGE, description="the conda package, with a version where one is needed: "
                                               "`scikit-image>=0.24`")
    module: str = matching(MODULE, description="the name a script imports it by: `skimage`")


class Packages(Model):
    """What the project's scripts that run in one environment import beyond what that environment
    holds: the project file's table named after the environment (models.md § 2)."""

    packages: list[Annotated[str, Field(pattern=whole(PACKAGE.pattern))] | Package] = Field(
        default_factory=list, description="conda packages these scripts import, which femkit adds to the environment "
        "this table is named after", json_schema_extra={"manual": PACKAGES_SECTION})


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
    # A table for each environment that takes a project's packages, named after it: the key is the
    # environment's name. These tables are the one place that says which environments take them
    # (models.md § 2; definitions.md § 4.7).
    gmsh: Packages | None = Field(default=None, description="what your geometry scripts need beyond the `gmsh` "
                                  "environment", json_schema_extra={"doc": "models.md § 2", "manual": PACKAGES_SECTION})
    postprocess: Packages | None = Field(default=None, description="what your observables scripts need beyond the "
                                         "`postprocess` environment",
                                         json_schema_extra={"doc": "models.md § 2", "manual": PACKAGES_SECTION})


def check(c: Checking, part: Part) -> Iterator[Issue]:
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
                              message=f"the {kind} {quoted(other)} is not listed in the project file, so it is not "
                                      "used")
    for environment in sorted(tables()):
        for entry in listed(data, environment):
            constraint = PACKAGE.fullmatch(_name(entry))
            name, version = constraint.group("name"), constraint.group("version")
            if name in c.held[environment]:
                yield c.issue(part, environment, PACKAGES, code="package-held", label=_name(entry),
                              severity="error" if version else "warning",
                              message=f"{name} is in the {quoted(environment)} environment already, "
                                      + ("at the version femkit sets, not this one: write it without the version, "
                                         "or remove it" if version else "so this entry is ignored"))
    taken = door.made_steps(c.opened.layout, c.stages)
    for name in data.studies:
        steps = sorted(set(names.steps(name)) & taken) if names.valid(name) else []
        if steps:
            yield c.issue(part, "studies", code="made-step", label=name,
                          message=f"the study's name {quoted(name)} holds {quoted(steps[0])}, a name femkit gives folders under "
                                  f"{door.holder(c.opened.layout)}/: rename the study")


def _name(entry: str | Package) -> str:
    """The conda constraint an entry declares."""
    return entry.conda if isinstance(entry, Package) else entry


#: Each table's list of packages: its field's key, as the file writes it.
PACKAGES = Packages.model_fields["packages"].alias or "packages"


def tables() -> dict[str, str]:
    """The project file's tables of packages, each by its key — the name of the environment its
    packages go into (definitions.md § 4.7) — with its field's name in the schema."""
    return {field.alias or name: name for name, field in ProjectFile.model_fields.items()
            if Packages in classes(field.annotation)}


def listed(data: Any, environment: str) -> list[str | Package]:
    """The entries a project file lists in the table named after ``environment``, as it writes
    them (models.md § 2); none for a project file that does not load, an environment that has no
    such table, or a table that lists none."""
    field = tables().get(environment)
    held = getattr(data, field) if field is not None and isinstance(data, ProjectFile) else None
    return list(held.packages) if held is not None else []


def modules(data: Any, environment: str) -> list[str]:
    """The names a project's scripts that run in ``environment`` import its packages for that
    environment by (models.md §§ 2, 5.2): each package's own name, or the module its entry states."""
    return [e.module if isinstance(e, Package) else package_name(e) for e in listed(data, environment)]


def adding(module: str, environment: str) -> str:
    """What would let a project's script that runs in ``environment`` import ``module``, which
    neither the environment nor the project gives (models.md §§ 2, 5.2): its conda package added to
    the project file's table named after the environment, the line said whole — the package by the
    module's own name, or a table naming both where the package is named otherwise."""
    return (f"to import it, add its conda package to `[{environment}] {PACKAGES}` in the project file: "
            f'`{PACKAGES} = ["{module}"]`, or `{{ conda = "NAME", module = "{module}" }}` where its conda name '
            "differs")


def own(data: Any, environment: str, held: frozenset[str]) -> list[str]:
    """The packages a project's own file lists for ``environment`` that it takes beside its recipe,
    each once, sorted: every entry's conda constraint but those naming a package the recipe
    ``held`` declares or pins, which are never delivered (definitions.md § 4.7) — what a stage
    that runs in it holds of its own project (workflow.md § 4)."""
    return sorted(set(taken((_name(e) for e in listed(data, environment)), held)))


def declared(ctx: Context) -> env_state.Declared:
    """Every conda package the projects under the projects root list for each environment that takes
    a project's packages, by the environment's name — the table each project file names after it,
    as each writes it (definitions.md § 4.7): what that environment is installed with on this
    machine beside femkit's own set. Each project file is read alone, by the door's read of one
    part's file on its own (`door.read_alone`, projects.md § 6), and each table through the project
    file's schema (`Packages`), never by opening the project, so a project whose other parts or keys
    do not load still declares its packages. None where no projects root is stated or made. A table
    that does not load adds nothing to its environment, and a project file that is no TOML adds
    nothing to any: a note at it says why, under each environment it adds nothing to (envs.md
    § 3.1). Every environment with a table of its name is a key, whether any project lists a
    package or none: the tables say which environments take a project's packages (models.md § 2)."""
    taking = sorted(tables())
    packages: dict[str, list[str]] = {name: [] for name in taking}
    notes: dict[str, list[Issue]] = {name: [] for name in taking}
    try:
        found = location.projects(ctx)
    except Refusal:
        return env_state.Declared(packages=packages, notes=notes)
    layout = layouts.read_once(ctx)
    for project in found:
        file = project.path(PROJECT_FILE)

        def unread(why: str, *tables_: str) -> Issue:
            where = f"its `[{tables_[0]}]` table" if len(tables_) == 1 else "its project file"
            return Issue(severity="info", code="packages-unread", subject=project.name, file=str(file),
                         message=f"the project {project.name} adds no package: {where} does not load: {why}")

        try:
            text = door.read_alone(project, layout, Address(layout.project_kind, None))
            data = parse_text(text, file) if text is not None else {}
        except (DefinitionError, OSError) as exc:
            said = unread(_why(exc, None))
            for name in taking:
                notes[name].append(said)
            continue
        for name in taking:
            try:
                held = validate(Packages, data.get(name, {}), file)
            except DefinitionError as exc:
                notes[name].append(unread(_why(exc, name), name))
                continue
            packages[name] += [_name(e) for e in held.packages]
    return env_state.Declared(packages=packages, notes=notes)


def _why(exc: DefinitionError | OSError, table: str | None) -> str:
    """Why a project file, or its table ``table``, does not load: each problem at its key, the
    table's own key before it."""
    if not isinstance(exc, DefinitionError):
        return exc.strerror
    keys = [".".join(k for k in (table, p.path) if k) for p in exc.problems]
    return "; ".join(f"{key}: {p.reason}" if key else p.reason for key, p in zip(keys, exc.problems))


KEY = "models.project"   # the key the layout names this schema by (projects.md § 4)

REGISTERS = Registration(schemas={KEY: ProjectFile}, checks={KEY: check}, packages=declared)
