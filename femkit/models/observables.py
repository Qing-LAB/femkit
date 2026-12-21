"""An observables part, `observables/<o>/` (models.md § 5.2): its file, `observables.toml`, and its
script, `observe.py` — the `models.observables` part schema and its check. It reads studies after
they solve, naming each; a study names none. Each observable is a typed value, declared as a
definition is (`typed.Typed`, models.md § 3) — the standard forms of its solve it takes, and what it
gives, its type, its unit and, for an array over the case's own dimensions, `dims` — and computed by
its function in `observe.py`, which takes one argument, `case`, and reads every other value through
`defs` (translation.md § 9). The function runs with its observe stage; before anything runs,
`observe.py` is read without running it, by the one static reader of a script of the person's
(`models/scripts.py`), told this signature and what it may import: what the environment the observe
stage kind declares provides — `postprocess` (workflow.md § 2.1) — the packages and the zip modules
the project declares, any module of Python's standard library (models.md § 2), and the modules of
femkit's its row of the layout names (translation.md § 9); what it reads
under `defs` is held to the studies it reads (`models/defs.py`).

Its findings, each at its key, once per key and code however many values or studies show it
(core.md § 10), the observables' table the layout's declaration (`observable`):
- `no-such-part` (error), at `studies`: a study the project lacks (`parts.cited`);
- at `observables.<n>.function`: `no-such-function` (error), a function `observe.py` lacks — its
  functions the choices; `takes-arguments` (error), one that does not take one argument;
- at `observables.<n>.unit`, or `observables.<n>.dims.<d>`: `bad-unit` (error), a unit that does
  not read, or an `int`'s that is not `1`;
- at `observables.<n>.dims.<d>` (error), one dimension one unit in the part, whose observables share
  one file (models.md § 5.2): `dimension-two-units`, a later observable giving a dimension another
  unit than the first gave it, that unit its right value; `dimension-of-loop`, a dimension named as
  one of the loop of a study it reads, which the file holds already;
- at `observables.<n>`: `observable-twice` (error), a name each part reading one of its studies
  before it, in the reading order (projects.md § 4), gives an observable too;
- at `observe.py` and its line: `not-python`, `top-level`, `defs-not-a-chain`, `bad-import` (error),
  as the static reader says them — an import of anything the environment the observe stage runs in,
  the project's packages and zip modules, the standard library and the modules of femkit's it may
  import do not give, said with what would be right: its package added to the project file's list
  of packages, the line said whole (`project.adding`), but for a module of `femkit` or `project`,
  which no package brings — and what it reads under `defs` that names nothing in a study it reads,
  `read-not-here`, `no-such-definition`, `not-promised` or `no-such-name` (`defs.check`) — its
  subject the file's address, so the part's state counts it (`checking.at_line`), or the zip module
  holding the module of the project's own that reads it, naming the module's path and its line.
An error on it holds back its own observe stages alone: it is no part a study uses (§ 5.3).
"""

from __future__ import annotations

from typing import Annotated, Generator, Iterator, Literal

from pydantic import Field

from femkit.core.issues import Issue
from femkit.core.schema import field_extras, Model, as_quantity, as_reference, closest, meant, whole
from femkit.core.units import UnitError
from femkit.core.sentence import count, lines, say
from femkit.core import python
from femkit.models import axes, defs
from femkit.models.parts import cited
from femkit.models.study import cites
from femkit.models.typed import Typed, unit_said
from femkit.projects.checking import Checking, Registration
from femkit.projects.door import ProjectPart
from femkit.projects.names import STEP
from femkit.projects.schemas import VERSION, PartFile

KEY = "models.observables"   # the key the layout names this schema by (projects.md § 4)
OBSERVABLE = "observable"    # its object type, whose table the layout's declaration names (projects.md § 4)
#: The shape of a case's observables' file, `observables.nc`, its `schema` attribute (models.md §§ 2,
#: 10.1): written by the observe stage from its document, held on read by the results domain.
OBSERVED = 3
ARGUMENTS = 1                # an observable's function takes one argument, `case` (models.md § 5.2)

Name = Annotated[str, Field(pattern=whole(STEP))]   # an observable's name: one step of the name rule


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
OBSERVABLES_SECTION = "3-write-each-part.md#observables--observablesname"


class Takes(Model):
    """The standard forms of its solve an observable's function takes (models.md § 5.2): what its stage
    takes beside its solve's run. Every other value it reads through `defs`, read from its code
    (translation.md § 9)."""

    forms: list[str] = Field(default_factory=list, description="the solve's results it reads, by type: `form/nodes`, the "
                             "values at the mesh's nodes, as `case.forms[\"form/nodes\"]`",
                             json_schema_extra={"doc": "models.md § 5.2", "manual": OBSERVABLES_SECTION})


class Observable(Typed):
    """One observable (models.md § 5.2): its function, what it takes, and what it gives, a typed
    value — a number, or an array over the case's own dimensions."""

    function: str = Field(description="its function in `observe.py`: it takes `case` and returns a number, or "
                                      "an xarray DataArray over `dims`, in SI units",
                          json_schema_extra={"manual": OBSERVABLES_SECTION})
    takes: Takes = Field(default_factory=Takes, description="the solve's results its function reads",
                         json_schema_extra={"manual": OBSERVABLES_SECTION})
    dims: dict[Name, str] = as_quantity("for an array, each dimension with its coordinate's unit: `{ x = \"nm\" }`; "
                                        "none for one number", "unit", default_factory=dict)


class ObservablesPart(PartFile):
    """`observables/<o>/observables.toml`: the studies it reads, and each observable, computed by its
    function in `observe.py` beside it (models.md § 5.2)."""

    schema_: Literal[3] = Field(alias="schema", description=VERSION,
                                json_schema_extra={"doc": "models.md § 2"})
    studies: list[str] = as_reference("the studies it reads, by name; their components must have the groups its "
                                      "script reads", "study", min_length=1, extra={"doc": "models.md § 5.2"})
    observables: dict[Name, Observable] = Field(default_factory=dict, description="its observables, by name; each name "
                                                "is used once per study",
                                                json_schema_extra={"doc": "models.md § 5.2"})

    @property
    def forms(self) -> list[str]:
        """The standard forms its observables take, each once, in order: what a stage bringing it
        takes beside its solve (workflow.md § 2.1, `brings`)."""
        return list(dict.fromkeys(f for o in self.observables.values() for f in o.takes.forms))


def check(c: Checking, part: ProjectPart) -> Iterator[Issue]:
    """The part's own rules, then what it reads of its studies (module docstring) — each said once
    at its key and code, however many values or studies show it (core.md § 10)."""
    data: ObservablesPart = part.data
    table = c.opened.layout.objects[OBSERVABLE].keys
    yield from cited(c, part)
    written = yield from _script(c, part, data, table)
    for study_name in data.studies:                # each study it reads states `[observe]` (models.md § 5.1)
        kind = field_extras(ObservablesPart.model_fields["studies"]).get("ref")
        study = next((p for p in c.opened.parts.values() if p.address.kind == kind and p.address.name == study_name
                      and p.data is not None), None)
        if study is not None and getattr(study.data, "observe", "") is None:
            yield c.issue(study, "observe", code="resource-unstated",
                          sentence=say("{part} reads the study {study}, which has no {observe}: add it, with the "
                                       "resources its observe stages ask", part=str(part.address),
                                       study=study_name, observe="[observe]"))
    for name, o in data.observables.items():
        at = (*table, name)
        said = unit_said(c.units, o, name)
        if said.problem is not None:
            yield c.issue(part, *at, "unit", code="bad-unit", right=said.right, sentence=said.problem)
        for dim, unit in o.dims.items():
            try:
                c.units.unit(unit)
            except UnitError as exc:
                yield c.issue(part, *at, "dims", dim, code="bad-unit",
                              sentence=say("the unit of {name}'s coordinate {dim} does not read: {why}", name=name,
                                           dim=dim, why=exc.sentence))
    yield from _dimensions(c, part, data, table)
    yield from _twice(c, part, data, table)


def _dimensions(c: Checking, part: ProjectPart, data: ObservablesPart, table: tuple[str, ...]) -> Iterator[Issue]:
    """One dimension, one unit in a part (models.md § 5.2), its observables sharing one file: each
    later observable whose `dims` gives a dimension another unit than the first gave it,
    `dimension-two-units`, at its `dims.<dimension>`, in the file's order, naming the first and its
    unit, its right value; and each `dims` dimension named as a dimension of the loop of a study the
    part reads, whose coordinate and unit the file holds already, `dimension-of-loop`, naming each such
    study."""
    first: dict[str, tuple[str, str]] = {}
    for name, o in data.observables.items():
        for dim, unit in o.dims.items():
            earlier, given = first.setdefault(dim, (name, unit))
            if earlier != name and given != unit:
                yield c.issue(part, *table, name, "dims", dim, code="dimension-two-units", right=given,
                              sentence=say("{dimension} is in {unit} here and in {given} in {earlier}; the part's "
                                           "observables share one file, where a dimension has one unit",
                                           dimension=dim, unit=unit, given=given, earlier=earlier))
    looped = [(study.address.name, {d for d, _ in axes.loop(c, study)}) for study in reads(c, part)]
    for name, o in data.observables.items():
        for dim in o.dims:
            studies = [study for study, dims in looped if dim in dims]
            if studies:
                yield c.issue(part, *table, name, "dims", dim, code="dimension-of-loop",
                              sentence=say("{dimension} is a dimension of the loop of {studies}, which the file holds "
                                           "already: give it another name", dimension=dim, studies=studies))


def _script(c: Checking, part: ProjectPart, data: ObservablesPart, table: tuple[str, ...]
            ) -> Generator[Issue, None, python.Written | None]:
    """`observe.py`, read and checked as every script of the person's is (`defs.script`): each fault at
    its line, what it reads under `defs` held to the studies the part reads (models.md § 5.2) — then
    each observable's function there, taking one argument. It gives the file as read, none where it is
    not there."""
    found = yield from defs.script(c, part, reads(c, part))
    if found is None:
        return None                                           # the door says it is missing
    written = found.written
    script = found.held.name
    there = sorted(written.functions)
    for name, o in data.observables.items():
        f = written.functions.get(o.function)
        if f is None and not any(x.code == "not-python" for x in written.faults):
            yield c.issue(part, *table, name, "function", code="no-such-function", label=o.function,
                          choices=closest(o.function, there),
                          sentence=say("{script} has no function {function}{meant}", script=script,
                                       function=o.function, meant=meant(o.function, there)))
        elif f is not None and f.arguments != ARGUMENTS:
            took = say("other arguments") if f.arguments is None else say(count(f.arguments, "argument"))
            yield c.issue(part, *table, name, "function", code="takes-arguments", label=o.function,
                          sentence=say("{function} takes {took}; an observable's function takes one, {case}",
                                       function=o.function, took=took, case="case"))
    return written


def reads(c: Checking, part: ProjectPart) -> list[ProjectPart]:
    """The studies ``part`` reads that the project holds and that load (models.md § 5.2)."""
    return [found for name in part.data.studies
            if (found := cites(c.opened, "studies", name, ObservablesPart)) is not None]


def _twice(c: Checking, part: ProjectPart, data: ObservablesPart, table: tuple[str, ...]) -> Iterator[Issue]:
    """Each observable whose name a part reading one of its studies before it, in the reading order,
    gives an observable too (models.md § 5.2), said once at the later part's observable, naming each
    such part and the studies they share."""
    layout = c.opened.layout
    mine = layout.reading(part.address.kind, part.address.name)
    earlier = [o for o in c.opened.parts.values() if o.address.kind == part.address.kind and o.data is not None
               and layout.reading(o.address.kind, o.address.name) < mine]
    for name in data.observables:
        others = [(o, [s for s in data.studies if s in o.data.studies]) for o in earlier if name in o.data.observables]
        others = [(o, shared) for o, shared in others if shared]
        if others:
            yield c.issue(part, *table, name, code="observable-twice", label=name,
                          sentence=say("{name} is an observable of {others}: give each observable of a study its own "
                                       "name", name=name,
                                       others=lines((say("{part} too, which reads {studies} as this part does",
                                                         part=str(o.address), studies=shared)
                                                     for o, shared in others), "; and of ")))


REGISTERS = Registration(schemas={KEY: ObservablesPart}, checks={KEY: check})
