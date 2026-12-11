"""An observables part, `observables/<o>/` (models.md § 5.2): its file, `observables.toml`, and its
script, `observe.py` — the `models.observables` part schema and its check. It reads studies after
they solve, naming each; a study names none. Each observable is a typed value, declared as a
definition is (`typed.Typed`, models.md § 3) — what it takes, the project's definitions and groups
of its studies' components, and what it gives, its type, its unit and, for an array over the
case's own dimensions, `dims` — and computed by its function in `observe.py`, which takes one
argument, `case`. The function runs with its observe stage (plan § 4, T); before anything runs,
`observe.py` is read without running it, by the one static reader of a file of the person's
functions (`engines/person/functions.py`), told this signature, the tables of `case` it tracks and
what it may import: what the environment the observe stage kind declares provides — `postprocess`
(workflow.md § 2.1) — and the packages the project declares (models.md § 2).

Its findings, each at its key, once per key and code however many values or studies show it
(core.md § 10), the observables' table the layout's declaration (`observable`):
- `no-such-part` (error), at `studies`: a study the project lacks (`parts.cited`);
- at `observables.<n>.function`: `no-such-function` (error), a function `observe.py` lacks — its
  functions the choices; `takes-arguments` (error), one that does not take one argument;
- at `observables.<n>.takes.definitions`: `no-such-definition` (error), each definition the
  project lacks — its definitions the choices;
- at `observables.<n>.takes.definitions` or `.takes.groups`: `not-taken` (error), each
  `case.defs.<name>` or `case.groups.<name>` its function reads — or a function of `observe.py` it
  calls, handed `case` first — that its `takes` does not list, with its line (`HANDED`);
- at `observables.<n>.takes.groups`: `not-promised` (error), each group a component of the studies
  it reads does not promise, naming those studies — the groups every such component promises the
  choices;
- at `observables.<n>.unit`, or `observables.<n>.dims.<d>`: `bad-unit` (error), a unit that does
  not read, or an `int`'s that is not `1`;
- at `observables.<n>`: `observable-twice` (error), a name each part reading one of its studies
  before it, in the reading order (projects.md § 4), gives an observable too;
- at `observe.py` and its line: `not-python`, `top-level`, `bad-import` (error), as the static
  reader says them — an import of anything the environment the observe stage runs in and the
  project's packages for it do not give among them, said with what would be right: its package
  added to the project file's table named after that environment, `[postprocess] packages`, the
  line said whole (`project.adding`) — its subject
  the file's address, so the part's state counts it (`checking.at_line`).
An error on it holds back its own observe stages alone: it is no part a study uses (§ 5.3).
"""

from __future__ import annotations

from typing import Annotated, Generator, Iterator, Literal

from pydantic import Field

from femkit.core import text
from femkit.core.issues import Issue
from femkit.core.schema import field_extras, Model, as_quantity, as_reference, closest, meant, whole
from femkit.core.units import UnitError
from femkit.core.sentence import Sentence, lines, say
from femkit.engines.person import functions
from femkit.models import project as projects
from femkit.models.parts import Contract, cited, contract, objects
from femkit.models.study import cites
from femkit.models.typed import Typed, unit_said
from femkit.projects.checking import DEFINITION, Checking, Registration, at_line
from femkit.projects.door import ProjectPart
from femkit.projects.names import STEP
from femkit.projects.schemas import VERSION, PartFile

KEY = "models.observables"   # the key the layout names this schema by (projects.md § 4)
OBSERVABLE = "observable"    # its object type, whose table the layout's declaration names (projects.md § 4)
#: The shape of a case's observables' file, `observables.nc`, its `schema` attribute (models.md §§ 2,
#: 10.1): written by the observe stage from its document, held on read by the results domain.
OBSERVED = 1
ARGUMENTS = 1                # an observable's function takes one argument, `case` (models.md § 5.2)
#: What `case` hands a function of what its `takes` lists: each field of `takes`, with the table of
#: `case` it is read from, `case.defs.<name>` and `case.groups.<name>` (models.md § 5.2) — the one
#: statement of both sides, which the static reader tracks (`not-taken`) and the observe stage's
#: runner hands (T).
HANDED = {"definitions": "defs", "groups": "groups"}

Name = Annotated[str, Field(pattern=whole(STEP))]   # an observable's name: one step of the name rule


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
OBSERVABLES_SECTION = "3-write-each-part.md#observables--observablesname"


class Takes(Model):
    """What an observable's function takes of a case beside its solve's run (models.md § 5.2) —
    the one statement of what it uses."""

    definitions: list[str] = as_reference("the definitions it reads, by name, as `case.defs.<name>`, in SI units",
                                          "definition", default_factory=list)
    groups: list[str] = as_reference("the groups it reads, by name, as `case.groups.<name>`, with their regions in "
                                     "the mesh", "group", default_factory=list,
                                     extra={"manual": OBSERVABLES_SECTION})
    forms: list[str] = Field(default_factory=list, description="the solve's results it reads, by type: `form/nodes`, the "
                             "values at the mesh's nodes, as `case.forms[\"form/nodes\"]`",
                             json_schema_extra={"doc": "models.md § 5.2", "manual": OBSERVABLES_SECTION})


class Observable(Typed):
    """One observable (models.md § 5.2): its function, what it takes, and what it gives, a typed
    value — a number, or an array over the case's own dimensions."""

    function: str = Field(description="its function in `observe.py`: it takes `case` and returns a number, or "
                                      "an xarray DataArray over `dims`, in SI units",
                          json_schema_extra={"manual": OBSERVABLES_SECTION})
    takes: Takes = Field(default_factory=Takes, description="what its function reads of the case: definitions, "
                                                            "groups, the solve's results",
                         json_schema_extra={"manual": OBSERVABLES_SECTION})
    dims: dict[Name, str] = as_quantity("for an array, each dimension with its coordinate's unit: `{ x = \"nm\" }`; "
                                        "none for one number", "unit", default_factory=dict)


class ObservablesPart(PartFile):
    """`observables/<o>/observables.toml`: the studies it reads, and each observable, computed by its
    function in `observe.py` beside it (models.md § 5.2)."""

    schema_: Literal[2] = Field(alias="schema", description=VERSION,
                                json_schema_extra={"doc": "models.md § 2"})
    studies: list[str] = as_reference("the studies it reads, by name; their components must have the groups it "
                                      "takes", "study", min_length=1, extra={"doc": "models.md § 5.2"})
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
    project = c.opened.parts.get(c.opened.layout.project_kind)
    known = sorted(objects(c.opened, project, DEFINITION)) if c.known else None
    for study_name in data.studies:                # each study it reads states its observe job (models.md § 5.1)
        kind = field_extras(ObservablesPart.model_fields["studies"]).get("ref")
        study = next((p for p in c.opened.parts.values() if p.address.kind == kind and p.address.name == study_name
                      and p.data is not None), None)
        if study is not None and getattr(study.data, "observe", "") is None:
            yield c.issue(study, "observe", code="resource-unstated",
                          sentence=say("{part} reads the study {study}, which has no {observe}: add it, with the "
                                       "resources of the job that computes its observables", part=str(part.address),
                                       study=study_name, observe="[observe]"))
    for name, o in data.observables.items():
        at = (*table, name)
        missing = [d for d in o.takes.definitions if d not in known] if known is not None else []
        if missing:
            yield c.issue(part, *at, "takes", "definitions", code="no-such-definition", label=missing[0],
                          choices=closest(missing[0], known),
                          sentence=say("{name} takes {missing}, which the project does not define{meant}",
                                       name=name, missing=_the("definition", missing),
                                       meant=meant(missing[0], known) if len(missing) == 1 else say("")))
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
        if written is not None and o.function in written.functions:
            yield from _taken(c, part, at, name, o, written)
    yield from _groups(c, part, data, table)
    yield from _twice(c, part, data, table)


def _the(noun: str, names: list[str]) -> Sentence:
    """`the definition `a``, `the definitions `a` and `b``, `the studies …` — the plural every count
    a person reads takes (`text.count`) — a sentence's part."""
    return say("the {noun} {names}", noun=say(text.count(len(names), noun).partition(" ")[2]), names=names)


def _script(c: Checking, part: ProjectPart, data: ObservablesPart, table: tuple[str, ...]
            ) -> Generator[Issue, None, functions.Written | None]:
    """`observe.py`, read without running it by the one static reader (models.md § 5.2): each fault
    at its line; each observable's function there, taking one argument. What it may import is what
    the environment the stage that brings this part runs in provides (`Checking.running`; the
    observe stage kind, workflow.md § 2.1) and the packages its project lists for that environment
    (models.md § 2). It gives the file as read, none where it is not there or is not text."""
    script = c.opened.layout.script(part.address.kind)
    held = c.opened.held_by(part.address).get(script)
    if held is None:
        return None                                           # the door says it is missing
    project = c.opened.parts.get(c.opened.layout.project_kind)
    running = c.running.get(part.address.kind)
    own = projects.modules(project.data, running.environment) \
        if running is not None and project is not None and project.data is not None else []
    try:
        written = functions.read(
            held.data.decode("utf-8"), name=script, handed=HANDED.values(),
            modules=[*(running.modules if running is not None else ()), *own],
            beyond=(lambda module: projects.adding(module, running.environment)) if running is not None else None)
    except UnicodeDecodeError as exc:
        yield at_line(c.opened, held, functions.Fault(None, "not-python",
                                                      say("{script} is not UTF-8 text, from byte {at}", script=script,
                                                          at=exc.start + 1)))
        return None
    for f in written.faults:
        yield at_line(c.opened, held, f)
    there = sorted(written.functions)
    for name, o in data.observables.items():
        found = written.functions.get(o.function)
        if found is None and not any(f.code == "not-python" for f in written.faults):
            yield c.issue(part, *table, name, "function", code="no-such-function", label=o.function,
                          choices=closest(o.function, there),
                          sentence=say("{script} has no function {function}{meant}", script=script,
                                       function=o.function, meant=meant(o.function, there)))
        elif found is not None and found.arguments != ARGUMENTS:
            took = say("other arguments") if found.arguments is None else say(text.count(found.arguments, "argument"))
            yield c.issue(part, *table, name, "function", code="takes-arguments", label=o.function,
                          sentence=say("{function} takes {took}; an observable's function takes one, {case}",
                                       function=o.function, took=took, case="case"))
    return written


def _taken(c: Checking, part: ProjectPart, at: tuple[str, ...], name: str, o: Observable,
           written: functions.Written) -> Iterator[Issue]:
    """What ``o``'s function reads of `case` — itself, or a function of `observe.py` it calls handed
    `case` first — that its `takes` does not list (models.md § 5.2: `takes` is the one statement of
    what it uses): one finding at each `takes` key, naming each read and its line, before anything
    runs (conventions.md § 7)."""
    read = written.handed(o.function)
    script = c.opened.layout.script(part.address.kind)
    for field, handed in HANDED.items():
        listed_ = set(getattr(o.takes, field))
        outside = sorted(((n, line) for (t, n), line in read.items() if t == handed and n not in listed_),
                         key=lambda item: item[1])
        if outside:
            yield c.issue(part, *at, "takes", field, code="not-taken", label=outside[0][0],
                          sentence=say("{function}{computes} reads {reads}, but its {takes} lists {none}: list in "
                                       "`takes` what the function reads", function=o.function,
                                       computes=say(", which computes {name},", name=name) if o.function != name
                                       else say(""),
                                       reads=[say("{read} ({script}, line {line})", read=f"case.{handed}.{n}",
                                                  script=script, line=say(str(line))) for n, line in outside],
                                       takes=f"takes.{field}", none=_none(outside)))


def _none(outside: list[tuple[str, int]]) -> Sentence:
    """`no `a``, `neither `a` nor `b``, `none of `a`, `b` and `c``, a sentence's part."""
    names = [n for n, _ in outside]
    if len(names) == 1:
        return say("no {name}", name=names[0])
    if len(names) == 2:
        return say("neither {first} nor {second}", first=names[0], second=names[1])
    return say("none of {names}", names=names)


def reads(c: Checking, part: ProjectPart) -> list[ProjectPart]:
    """The studies ``part`` reads that the project holds and that load (models.md § 5.2)."""
    return [found for name in part.data.studies if (found := cites(c, "studies", name, ObservablesPart)) is not None]


def _groups(c: Checking, part: ProjectPart, data: ObservablesPart, table: tuple[str, ...]) -> Iterator[Issue]:
    """Each group an observable takes, one the component of each study the part reads promises
    (models.md §§ 5.1, 5.2): what is not said once at its `takes.groups`, naming each group and, for
    each component lacking one, the studies that solve it — its choices the groups every such
    component promises."""
    held: list[tuple[Contract, ProjectPart]] = []
    for study in reads(c, part):
        holder = cites(c, "component", study.data.component)
        k = contract(c.opened, holder) if holder is not None else None
        if k is not None:                                     # else the study's own findings say why
            held.append((k, study))
    for name, o in data.observables.items():
        lacking: dict[str, tuple[Contract, list[str], list[str]]] = {}
        for k, study in held:
            missing = [g for g in o.takes.groups if g not in k.groups]
            if missing:
                entry = lacking.setdefault(str(k.part.address), (k, [], []))
                entry[1].append(study.address.name)
                entry[2].extend(g for g in missing if g not in entry[2])
        if not lacking:
            continue
        groups = list(dict.fromkeys(g for _, _, missing in lacking.values() for g in missing))
        promised = [g for g in held[0][0].groups if all(g in k.groups for k, _ in held)]
        said = lines((say("the component {component} {studies} {solve} promises {none}", component=k.part.address.name,
                          studies=_the("study", studies), solve=say("solves" if len(studies) == 1 else "solve"),
                          none=_none([(g, 0) for g in missing]))
                      for k, studies, missing in lacking.values()), "; ")
        yield c.issue(part, *table, name, "takes", "groups", code="not-promised", label=groups[0],
                      choices=closest(groups[0], promised),
                      sentence=say("{name} takes {groups}, and {said}{meant}", name=name, groups=_the("group", groups),
                                   said=said, meant=meant(groups[0], promised) if len(groups) == 1 else say("")))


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
