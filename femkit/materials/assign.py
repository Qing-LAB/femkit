"""A component's `[assign]` table (materials.md § 5): for each group its contract promises that a
material fills, the material and, for each property whose material holds several datasets, the
one used. The table is this package's part of the component's schema (projects.md § 2), and so is
its check: declared here, beside the table, for the component's schema key (`REGISTERS`,
`checks`), and registered at femkit's start after the component's own (api.md § 6; projects.md
§ 6). It reads the component's groups through the layout's object types (projects.md § 4), since
the `geometry` package that owns them sits above this one (framework.md § 1).

A material is named as materials.md § 4 says: `GLOBAL/<name>` names the global library's; any
other name, the project's own first, then the global library's — found by the door, which loads
each library material the project names (`door.named`). The name rule is checked here, where it
can say what in a name breaks it, so the component still loads (projects.md § 3).

The findings, each at its key (core.md § 10):
- `not-promised`: an assigned group the component does not promise — the groups it promises its
  choices;
- `bad-name`, at `material`: a name the name rule refuses, saying what in it breaks the rule —
  the name it most likely meant, by the rule (`names.mended`), its right value;
- `no-such-material`, at `material`: a name in neither place, naming both places looked in —
  the library alone for a `GLOBAL/` name — or, where the projects root has no library yet,
  saying so, with the `project new` that makes it; its right value the name either place holds
  closest to it by its whole name or its last step, written as the choice would be — `gold`
  meaning `GLOBAL/metals/gold`; else the materials each holds its choices, the library's as
  `GLOBAL/<name>`;
- `no-such-property`, at `datasets.<property>`: a property the material does not provide, or an
  equivalent form named in place of the property a formulation reads — the properties it
  provides the choices;
- `no-such-dataset`, at `datasets.<property>`: a dataset the property is not provided by — its
  datasets the choices;
- `dataset-unchosen`, at `datasets.<property>`: a property provided by several datasets, none
  named — its datasets the choices; there is no default dataset.
A material provides a property by the datasets held under it and under each of its equivalent
forms (materials.md § 1; `material.answering`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterator

from femkit.core.issues import Issue
from femkit.core.schema import Model, as_reference, closest, meant, nearest
from femkit.core.sentence import one_of, say, spoken
from femkit.materials import material as materials
from femkit.projects import door, names
from femkit.projects.checking import Checking, Registration
from femkit.projects.door import ProjectPart

COMPONENT = "geometry.component"   # the schema key of the component whose table this is (projects.md § 4)
TABLE = "assign"                   # the component's table holding the assignment (projects.md § 2)
DATASETS = "datasets"              # an assignment's key naming the dataset each property uses
#: The layout's object types of a component this check reads (projects.md § 4): its promised
#: groups, its assignment; and a material's properties.
GROUP, ASSIGNMENT, PROPERTY = "group", "assignment", "property"


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
LIBRARY_SECTION = "6-materials.md#your-librarys-materials--global"
SEVERAL_DATASETS_SECTION = "6-materials.md#several-datasets-in-one-property"


class Assignment(Model):
    """The material of one group, and the dataset of each property that holds several
    (materials.md § 5)."""

    material: str = as_reference("the material, by name: the project's, else your global library's; "
                                 "`GLOBAL/<name>` for the library's", "material",
                                 extra={"manual": LIBRARY_SECTION})
    datasets: dict[str, str] = as_reference("the dataset to use, by name, for each property that has several",
                                            {"key": "property"}, default_factory=dict,
                                            extra={"manual": SEVERAL_DATASETS_SECTION})


def table() -> Any:
    """The component's `[assign]` field: an `Assignment` for each group a material fills, keyed by
    the group."""
    return as_reference("the material that fills each group, keyed by the group", {"key": "group"},
                        extra={"doc": "materials.md § 5"}, default_factory=dict)


def check(checking: Checking, part: ProjectPart) -> Iterator[Issue]:
    """The findings on a component's assignment (module docstring), from the check frame
    (projects.md § 6): each assigned group one the component promises, and each material found —
    the project's own, or the global library's — with the datasets it names."""
    opened = checking.opened
    promised = sorted(opened.layout.objects[GROUP].entries(part.data))
    kind = opened.layout.objects[PROPERTY].part
    for group, assignment in opened.layout.objects[ASSIGNMENT].entries(part.data).items():
        if group not in promised:
            yield checking.issue(part, TABLE, group, code="not-promised", choices=closest(group, promised),
                                 sentence=say("{group} is no group the component promises", group=group))
        if (why := names.broken(assignment.material)) is not None:
            mended = names.mended(assignment.material)
            # the name the rule mends it to is the one it meant, however unlike: said by the one "did you mean"
            yield checking.issue(part, TABLE, group, "material", code="bad-name", label=assignment.material,
                                 right=mended, sentence=say("{name} is not a material's name: {why}{meant}",
                                                            name=assignment.material, why=why,
                                                            meant=meant(mended, [mended]) if mended else say("")))
            continue
        found = door.named(opened, kind, assignment.material)
        if found is None:
            yield _nowhere(checking, part, group, assignment.material, kind)
            continue
        loaded: materials.Material | None = found.data
        if loaded is not None:                        # one that does not load: its own finding says why
            yield from _datasets(checking, part, group, assignment, loaded)


def _nowhere(checking: Checking, part: ProjectPart, group: str, name: str, kind: str) -> Issue:
    """A material in neither place a name is looked for (materials.md § 4): the project's own
    materials — not for a `GLOBAL/` name — and the global library's, or none where the projects
    root holds none yet, which the next `project new` makes. The name either place holds closest
    to it, by its whole name or its last step — the place the name points at first — is what it
    most likely meant, its right value, written as the choice would be; else the materials each
    holds are its choices."""
    opened = checking.opened
    listed = opened.libraries.get(kind)
    explicit = name.startswith(names.GLOBAL)
    there, missing = listed is not None and listed.there, listed is not None and not listed.there
    looked = ([] if explicit else [say("the project's {folder}", folder=f"{opened.layout.kinds[kind].folder}/")]) + (
        [say("the global library {place}", place=Path(listed.library.place))] if there else [])
    choices = door.known(opened, kind)
    pool = sorted(choices, key=lambda c: c.startswith(names.GLOBAL) != explicit)   # where the name points first
    near = nearest(names.bare(name), pool, names.whole_or_last)
    none = say("; your projects root has no global library yet, {place}: a new project makes it",
               place=Path(listed.library.place)) if missing else say("")
    return checking.issue(part, TABLE, group, "material", code="no-such-material", label=name, right=near,
                          choices=choices if near is None else (), next=(door.seeding(),) if missing else (),
                          sentence=say("no material {name}{looked}{none}{meant}", name=name,
                                       looked=say(" in {places}", places=one_of(looked)) if looked else say(""),
                                       none=none, meant=meant(names.bare(name), pool, names.whole_or_last)))


def _datasets(checking: Checking, part: ProjectPart, group: str, assignment: Assignment,
              loaded: materials.Material) -> Iterator[Issue]:
    """The dataset of each property the material provides — held under it, or under an
    equivalent form of it (materials.md § 1): named where it provides several, by the property
    a formulation reads, and every name one it provides."""
    answered = materials.answering(checking.properties, loaded.properties)
    for name, dataset in assignment.datasets.items():
        if name not in answered:
            of = [p for p, listed in checking.properties.items() if name in listed.equivalents and p in answered]
            said = say("{name} is a form of the {property}: name the dataset under the {property}", name=name,
                       property=spoken(of[0])) if of else \
                say("the material {material} holds no property {name}", material=assignment.material, name=name)
            yield checking.issue(part, TABLE, group, DATASETS, name, code="no-such-property",
                                 choices=closest(name, sorted(answered)),
                                 sentence=said)
        elif dataset not in answered[name]:
            yield checking.issue(part, TABLE, group, DATASETS, name, code="no-such-dataset",
                                 choices=closest(dataset, sorted(answered[name])),
                                 sentence=say("the {property} of {material} holds no dataset {dataset}",
                                              property=spoken(name), material=assignment.material, dataset=dataset))
    for name, datasets in answered.items():
        if len(datasets) > 1 and name not in assignment.datasets:
            yield checking.issue(part, TABLE, group, DATASETS, name, code="dataset-unchosen", choices=sorted(datasets),
                                 sentence=say("the {property} of {material} has several datasets: name the one to "
                                              "use", property=spoken(name), material=assignment.material))


REGISTERS = Registration(checks={COMPONENT: check})
