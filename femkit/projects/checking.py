"""The check frame (projects.md § 6; models.md §§ 3, 11.1): what `project check` hands each part
kind's check, and the run over a project's parts in the chain's order.

It sits with the door, below every package that owns a part kind — `materials`, `geometry`,
`models` — so each imports it and types its checks by it (framework.md § 1). What a module of
the registry's `PARTS` registers is one shape, `Registration`, declared beside its schemas as
`REGISTERS` and filled only with what the module has (api.md § 6). Each part kind's check is
declared by the module that owns it, `checks={"<schema key>": check}`, `check(checking, part) ->
Iterable[Issue]`; the registry registers each here when femkit starts, so this module imports no
package of a part. A key may have checks from several modules — a component's assignment is the
materials package's (projects.md § 2) — run in the registry's order.

The keys a part's file may hold (web.md § 8.3) are built here too, by the core's one builder of
fragments (`view.Field.keys`), from the part's registered schema and the keys a declaration beside
it states: each module that owns a schema declares those beside it, `keys={"<schema key>":
stated}`, `stated(checking, text, manual) -> list[DeclaredKey]` — a physics' formulation and its
kinds and parameters, a material's properties, a step's kind — registered here at start as a
check is (`keys`).

A check finds; it never refuses: what it finds is a finding at the part's file and key, made by
`Checking.issue`; a value written as a quantity is read by `Checking.measure`, by the core's one
reader of the one quantity form (core.md § 11). The project's definitions reach it resolved by the
models domain, which reads, checks and computes them (models.md § 3): this frame holds them as it
is handed them (`Defined`).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator, Mapping

from femkit.core.actions import Action
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import DeclaredKey, closest, meant, names_in
from femkit.core.units import Dimension, Quantity, UnitError, Units
from femkit.core.sentence import Sentence, in_file, say, toml_line
from femkit.core.view import Field
from femkit.definitions import catalogue
from femkit.definitions.dispersion import Dispersion
from femkit.definitions.formulations import FormulationDefinition, StepKind
from femkit.definitions.engines import Engine
from femkit.envs.state import DeclaredPackages
from femkit.definitions.stages import ENGINE, STANDARD, StageKind, category
from femkit.definitions.properties import Property
from femkit.projects import schemas
from femkit.projects.addresses import Address
from femkit.projects.door import Held, Opened, ProjectPart, finding
from femkit.core.python import Fault, Function

DEFINITION = "definition"   # the object type the project file holds its definitions as (projects.md § 4)
NO_SUCH_TOOL = "no-such-tool"   # a table of a tool's own options named after no tool that takes them here

Check = Callable[["Checking", ProjectPart], Iterable[Issue]]
_CHECKS: dict[str, tuple[Check, ...]] = {}
#: What states the keys a declaration beside a part schema gives (web.md § 8.3): from the frame and
#: the part's text.
Stated = Callable[["Checking", str], list[DeclaredKey]]
_STATED: dict[str, tuple[Stated, ...]] = {}


@dataclass(frozen=True)
class Registration:
    """What a module of the registry's `PARTS` registers at femkit's start (api.md § 6) — one shape,
    which a module declares beside its schemas as `REGISTERS`, filled only with what it has: each
    part schema it owns by the key a layout names it by (`schemas`, projects.md § 4); the check
    of each schema it checks, another module's possibly (`checks`); what states the keys a
    declaration gives beside a schema (`keys`, web.md § 8.3); and what gives the conda packages the
    projects under the projects root declare for their scripts, which femkit's start hands the envs
    domain below it (`packages`, envs.md § 3.6) — the project file's, one module's alone."""

    schemas: Mapping[str, type] = field(default_factory=dict)
    checks: Mapping[str, Check] = field(default_factory=dict)
    keys: Mapping[str, Stated] = field(default_factory=dict)
    packages: Callable[[Context], DeclaredPackages] | None = None


def provide(checks: Mapping[str, tuple[Check, ...]], keys: Mapping[str, tuple[Stated, ...]]) -> None:
    """The checks of each part schema, by the key the layout calls it, in their order, and what states
    the keys a declaration gives beside each (web.md § 8.3), as the registry hands them, every
    module's together (api.md § 6): what was handed before replaced whole, so the check frame holds
    no registration of its own."""
    _CHECKS.clear()
    _CHECKS.update(checks)
    _STATED.clear()
    _STATED.update(keys)


def registered() -> dict[str, tuple[Check, ...]]:
    return dict(_CHECKS)


def stated(c: "Checking", part: ProjectPart) -> list[DeclaredKey]:
    """The keys the declarations beside ``part``'s schema state in its text (web.md § 8.3): what
    each registered for its schema gives; none for a part whose text was not read."""
    text = c.opened.texts.get(part.file)
    kind = c.opened.layout.kinds[part.address.kind]
    return [] if text is None else [d for give in _STATED.get(kind.schema_, ()) for d in give(c, text)]


def keys(c: "Checking", part: ProjectPart) -> list[Field]:
    """Every key ``part``'s file may hold (web.md § 8.3), by the one builder of fragments
    (`view.Field.keys`): its registered schema's, and those the declarations beside it state — a
    part that does not load among them, from its text; none for one whose text was not read."""
    text = c.opened.texts.get(part.file)
    kind = c.opened.layout.kinds[part.address.kind]
    if text is None:
        return []
    return Field.keys(schemas.registered()[kind.schema_], text, stated(c, part), c.units)



@dataclass(frozen=True)
class Defined:
    """The project's definitions as the models domain resolves them for every check (models.md
    § 3): each real one whose value is at hand, by name, in SI exactly — a constant's as written,
    a computed one's as its function returned it; the names of those whose value is not — a
    finding of their own says why, or, for a computed one, its value is not computed here — and of
    the complex ones, which no field of a real number names; and what resolving them found,
    each finding at its definition's key or at its file and line — and each one's dimension, its
    unit's, the person's promise of what its value is."""

    values: Mapping[str, Quantity] = field(default_factory=dict)
    dimensions: Mapping[str, Dimension] = field(default_factory=dict)
    unresolved: frozenset[str] = frozenset()
    complex: frozenset[str] = frozenset()
    whole: frozenset[str] = frozenset()          # each declared an `int`: a whole number, handed as one
    issues: tuple[Issue, ...] = ()
    functions: Mapping[str, Function] = field(default_factory=dict)   # each function of definitions.py, as read
    reads: Mapping[str, tuple[str, ...]] = field(default_factory=dict)   # each computed one: every one it reads
    axes: Mapping[str, tuple] = field(default_factory=dict)    # each axis function's values, as it returned them
    axis_failures: Mapping[str, tuple] = field(default_factory=dict)   # each that failed: its line and why


@dataclass(frozen=True)
class Running:
    """Where a part's script runs: the place the run layer's table gives the stage kind that brings
    the part — a family of environments, or `engine` — and the modules it may import there: what
    every environment of that family provides, or, for `engine`, of every engine's family, since a
    study names no engine (jobs.md § 1.3; models.md § 5.2)."""

    place: str
    modules: frozenset[str]


@dataclass(frozen=True)
class ScriptsAnswer:
    """Where the run layer runs a script of the person's, handed at femkit's start through the
    registry, which binds the run layer's readers to it — the design layer imports nothing of the run
    layer, and its check never reads the run layer's table itself (framework.md § 7.1; api.md § 6):
    for each part kind a stage kind brings, where its script runs and the modules it may import there
    (`running`); each environment that takes the packages a project lists (`taking`, models.md § 2);
    and the environment a project's `definitions.py` runs in, where the run layer's table runs prep's
    definitions program (`definitions`, models.md § 3) — each under the context it is asked in, its
    definitions' (jobs.md § 1.3)."""

    running: Callable[[Context], Mapping[str, Running]]
    taking: Callable[[Context], frozenset[str]]
    definitions: Callable[[Context], str]


#: What the run layer answers, as femkit's start handed it.
_SCRIPTS: list[ScriptsAnswer] = []


def provide_scripts(answer: ScriptsAnswer) -> None:
    """Hand the check frame the run layer's answers of where a script of the person's runs (api.md
    § 6): the registry's binding, made at femkit's start."""
    _SCRIPTS[:] = [answer]


def scripts() -> ScriptsAnswer:
    """The run layer's answers of where a script of the person's runs, as femkit's start handed them;
    asked before it, a defect."""
    if not _SCRIPTS:
        raise RuntimeError("the run layer's answers are asked before femkit's start handed them (registry.operations, "
                           "api.md § 6)")
    return _SCRIPTS[0]


@dataclass(frozen=True)
class Checking:
    """What each part kind's check is handed: the project as opened, the definitions its rules
    read, and the project's own definitions resolved once (projects.md § 6; models.md § 3)."""

    opened: Opened
    shipped: Path                        # the folder of femkit's definitions the frame's are read under,
                                         # `ctx.definitions` — its shipped parts' originals among them
                                         # (definitions.md § 2.2; materials.md § 4)
    units: Units
    formulations: Mapping[str, FormulationDefinition]
    properties: Mapping[str, Property]
    dispersion: Dispersion               # the variables and the dispersion models (materials.md § 2)
    step_kinds: Mapping[str, StepKind]   # what each kind of calculation supplies (models.md § 4.2)
    engines: Mapping[str, Engine]         # each engine `study prep --engine` may name, by its name, as its one
                                          # loader returns it: its route, its parser and its maps (translation.md
                                          # § 3; models.md § 5.1; framework.md § 7.1)
    tools: Mapping[str, Mapping[str, Any]]   # the declarations of each type of shipped definition an engine's
                                          # route names a kind's tool among, by the type's name — a mesh stage's
                                          # meshers, a convert stage's converters (workflow.md § 2.1)
    running: Mapping[str, Running]       # for each part kind a stage kind brings, where the run layer's table runs
                                         # that kind and the modules it may import there, beside its project's
                                         # packages — `observe.py`'s — as the run layer answers it (`scripts`;
                                         # jobs.md § 1.3; models.md § 5.2)
    stages: Mapping[str, StageKind]   # the stage kinds (workflow.md § 2.1)
    held: Mapping[str, frozenset[str]]   # for each environment, by its name, every package femkit's recipe
                                         # declares or pins for it, by name: what a project's package list
                                         # never adds there (models.md § 2; envs.md § 3.6)
    taking: frozenset[str]               # each environment that takes the packages a project lists, as the run
                                         # layer answers where it runs a script of the person's (`scripts`;
                                         # models.md § 2)
    definitions: Mapping[str, Quantity]  # each real definition whose value is at hand, by name, in SI exactly
    dimensions: Mapping[str, Dimension]  # each definition whose unit reads, its unit's dimension
    unresolved: frozenset[str]           # each whose value is not: its own finding, or the run, says why
    complex: frozenset[str]              # each complex one: no field of a real number names it
    issues: tuple[Issue, ...]            # what resolving them found
    whole: frozenset[str] = frozenset()  # each declared an `int`: a whole number, handed to a script as one
    known: bool = True                   # whether the definitions are known: the project file loads
    functions: Mapping[str, Function] = field(default_factory=dict)   # each function of definitions.py, by its
                                         # name, as the one static reader found it (models.md § 3)
    reads: Mapping[str, tuple[str, ...]] = field(default_factory=dict)   # each computed definition: every
                                         # definition it reads, through every function it calls
    axes: Mapping[str, tuple] = field(default_factory=dict)   # each function an axis names that ran here, by its
                                         # name: its values as it returned them, in SI (models.md §§ 3, 5.1)
    axis_failures: Mapping[str, tuple] = field(default_factory=dict)   # each that failed: its line and why
    keys: Mapping[str, Any] = field(default_factory=dict)   # femkit's keys, `keys.toml`, each table by its name
                                         # (translation.md § 4): what the names under `defs` are read from
    declared_forms: frozenset[str] = frozenset()  # each standard form femkit declares, `artifacts.toml`'s, which a
                                         # read gives: where every chain of translators starts (workflow.md §§ 2.2, 2.4)

    @classmethod
    def of(cls, opened: Opened, ctx: Context, defined: Defined) -> "Checking":
        """The frame for ``opened``, its definitions as the models domain resolved them
        (``defined``, models.md § 3); where a script of the person's runs, as the run layer answers it
        (`scripts`)."""
        project = opened.parts.get(opened.layout.project_kind)
        answer = scripts()
        return cls(opened=opened, shipped=ctx.definitions, units=catalogue.units(ctx),
                   formulations=catalogue.formulations(ctx),
                   properties=catalogue.properties(ctx), dispersion=catalogue.dispersion(ctx),
                   step_kinds=catalogue.step_kinds(ctx),
                   engines=catalogue.engines(ctx),
                   tools={name: catalogue.declared(ctx, name) for name in sorted(
                       {k.tool for k in catalogue.stages(ctx).kinds.values() if k.tool not in (None, ENGINE)})},
                   running=answer.running(ctx), stages=catalogue.stages(ctx).kinds,
                   held={name: e.held for name, e in catalogue.environments(ctx).items()},
                   taking=answer.taking(ctx),
                   definitions=dict(defined.values),
                   dimensions=dict(defined.dimensions),
                   unresolved=frozenset(defined.unresolved), complex=frozenset(defined.complex),
                   whole=frozenset(defined.whole),
                   issues=tuple(defined.issues), known=project is not None and project.data is not None,
                   functions=dict(defined.functions), reads=dict(defined.reads), axes=dict(defined.axes),
                   axis_failures=dict(defined.axis_failures), keys=catalogue.keys(ctx),
                   declared_forms=frozenset(n for n in catalogue.artifacts(ctx) if category(n) == STANDARD))

    def measure(self, part: ProjectPart, keys: tuple[str, ...], value: Any, dimension: Dimension | None = None,
                what: str = "", *, definitions: bool = True, unit: str | None = None
                ) -> tuple[Any, list[Issue]]:
        """The value at ``keys`` of ``part``, written in the one quantity form (core.md § 11) —
        `{value, unit}`, a plain number where it has no unit and, with ``definitions``, a
        definition's name, as the field's whole value — read exactly by
        the units' one reader and, given a ``dimension``, in it, ``what`` saying that dimension to
        a person and ``unit`` the unit it is stated in: the quantity — each of a range's, a list —
        or the finding at its key. A definition's name is one the project
        defines, of the field's dimension; one whose value is not at hand — any, while the project
        file does not load — is neither, the definition's or the project file's own finding saying
        why (models.md § 3); a complex one is no value of a real field. Without ``definitions`` a
        text names none — a material's (projects.md § 3). The findings: `bad-quantity`, a value
        that does not read — a text saying the table to write, a name the project does not define
        with the definitions of the field's dimension its choices, or a text among a `{value,
        unit}`'s numbers; `wrong-dimension`, one outside ``dimension`` —
        a plain number with the table it would be, in ``unit``; a definition named, naming it."""
        names = names_in(value) if definitions else []
        complex_ = next((n for n in names if n in self.complex), None)
        if complex_ is not None:
            return None, [self.issue(part, *keys, code="bad-quantity",
                                     sentence=say("{name} is a complex definition, where a real number is needed",
                                                  name=complex_))]
        if any(n in self.unresolved for n in names) or names and not self.known:
            other = next((n for n in names if dimension is not None
                          and self.dimensions.get(n) not in (None, dimension)), None)
            if other is not None:
                return None, [self.issue(part, *keys, code="wrong-dimension",
                                         sentence=say("the definition {name} is not {what}", name=other,
                                                      what=Sentence.plain(what)))]
            return None, []
        try:
            found = self.units.measure(value, self.definitions if definitions else None,
                                       self.opened.layout.script(self.opened.layout.project_kind))
        except UnitError as exc:
            named = definitions and isinstance(value, str) and value.isidentifier() and exc.right is None
            held = sorted(n for n, d in self.dimensions.items() if n not in self.complex
                          and (dimension is None or d == dimension))
            return None, [self.issue(part, *keys, code="bad-quantity", right=exc.right,
                                     choices=closest(value, held) if named else (),
                                     sentence=exc.sentence if isinstance(value, str) else
                                     say("{value} does not read: {why}", value=in_file(value), why=exc.sentence))]
        if dimension is not None and any(q.dimension != dimension for q in _leaves(found)):
            plain = isinstance(value, (int, Decimal)) and not isinstance(value, bool)
            stated = unit or self.units.si(dimension)
            other = next((n for n in names if self.definitions[n].dimension != dimension), None)
            said = say("the definition {name}", name=other) if other is not None else in_file(value)
            right = {"value": value, "unit": stated}
            return None, [self.issue(part, *keys, code="wrong-dimension", right=right if plain else None,
                                     sentence=say("{said} is not {what}: a number with no unit; it is {right}",
                                                  said=said, what=Sentence.plain(what), right=in_file(right)) if plain
                                     else say("{said} is not {what}", said=said, what=Sentence.plain(what)))]
        return found, []

    def issue(self, part: ProjectPart, *keys: str, code: str, sentence: Sentence, severity: str = "error",
              right: Any = None, choices: Iterable[Any] = (), label: str | None = None,
              next: Iterable[Action] = ()) -> Issue:
        """A finding at ``part``'s file and the key ``keys`` name (core.md § 10): ``right``, the one
        value that would be right, or ``choices``, the values that would — each a plain value,
        written as the file would write it (`sentence.toml_line`), never cut (core.md § 12)."""
        return finding(self.opened, Address(part.address.kind, part.address.name, keys), code=code,
                            sentence=sentence, severity=severity, label=label, next=next,
                            right=None if right is None else toml_line(right),
                            choices=[toml_line(c) for c in choices])


def tool_tables(c: Checking, part: ProjectPart, tools: Mapping[str, str], noun: str) -> Iterator[Issue]:
    """The one check of a part's tables of a tool's own options (`schemas.ToolOptions`; mesh.md § 1,
    models.md § 5.1): each named after one of ``tools``, those that take their own options from this
    part, by name, ``noun`` saying what each is. A table named after none is `no-such-tool`, its
    choices the closest of the tools' names and the part's own keys. What a table holds, femkit never
    reads: the tool is the judge of its own names and values."""
    data: schemas.ToolOptions = part.data
    keys = [f.alias or k for k, f in type(data).model_fields.items()]
    for name in data.options:
        if name not in tools:
            would = closest(name, [*tools, *keys])
            yield c.issue(part, name, code=NO_SUCH_TOOL, choices=would,
                          sentence=say("{name} names no {noun} that takes its own options here; those that do "
                                       "are {tools}{meant}", name=name, noun=Sentence.plain(noun), tools=list(tools),
                                       meant=meant(name, would)))


def tool_keys(tools: Mapping[str, str]) -> list[DeclaredKey]:
    """The keys of a part's tables of a tool's own options (web.md § 8.3): one named after each of
    ``tools``, with the help its declaration states."""
    return [DeclaredKey((name,), said) for name, said in tools.items()]


def _leaves(found: Any) -> list[Quantity]:
    """Each quantity a value read gives: itself, or each of a range's."""
    return [q for item in found for q in _leaves(item)] if isinstance(found, list) else [found]


def at_line(opened: Opened, held: Held, fault: Fault) -> Issue:
    """What the one static reader of a file of the person's functions finds in it, a `Fault`
    (`core/python.py`), as a finding (core.md § 10): an error at that file and the line
    the fault names, its subject the file's address, `<kind>:<name>@<file>` — the project's
    `definitions.py`, a part's `observe.py` — so the part holding it counts it (`Opened.owner`). The
    one maker of a finding at a line of the person's Python (models.md §§ 3, 5.2)."""
    return Issue(severity="error", code=fault.code, subject=str(Address(held.part.kind, held.part.name, file=held.name)),
                 sentence=fault.sentence, file=held.file, line=fault.line, right=fault.right)


#: The order findings come in, by severity: the first finding is the next step (models.md § 11.2).
SEVERITIES = ("error", "warning", "info")


def run(opened: Opened, ctx: Context, defined: Defined) -> list[Issue]:
    """Every finding on the project (projects.md § 6; models.md §§ 11.1, 11.2): the door's, the
    definitions' as ``defined`` holds them, and each loaded part's registered checks' — the errors
    first, then the warnings, then the notes, so the first is the next step; each in the chain's
    order, part by part as the layout orders them (`Layout.chain`: by rank, then the kind's place,
    then name), those on files that are no part's last."""
    return findings(Checking.of(opened, ctx, defined))


def findings(checking: Checking) -> list[Issue]:
    """Every finding on the project ``checking`` holds, as `run` gives them, from a frame made once."""
    opened = checking.opened
    found = [*opened.issues, *checking.issues]
    layout = opened.layout

    def place(part: ProjectPart) -> tuple[int, int, str]:
        return layout.chain(part.address.kind, part.address.name)

    for part in sorted(opened.parts.values(), key=place):
        if part.data is not None:
            for check in _CHECKS.get(layout.kinds[part.address.kind].schema_, ()):
                found.extend(check(checking, part))

    def order(issue: Issue) -> tuple[int, int, int, int, str]:
        owner = opened.owner(issue.subject)
        return (SEVERITIES.index(issue.severity), *((1, 0, 0, "") if owner is None else (0, *place(owner))))

    return sorted(found, key=order)
