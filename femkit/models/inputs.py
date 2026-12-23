"""A solve's input (models.md §§ 6.2, 9.1): the match — the models domain's one applier of an
engine's map — femkit's one renderer of the form an engine's parser's write returns, and the check
of the text against femkit's own list of every line it rendered.

**The match** applies the chosen engine's rows to a case, in two steps. First a case's lines, before
any engine (`stated`): each value of the case the physics, the materials and the numerics name — each
condition's and source's parameter, each assigned group's material property taken at the case, the
formulation's constants, the step's kind, the dimension's meaning, the element's family and degree,
the solver's kind and tolerance — each with its map key, its group and that group's level or its
choice, its step and its physics, its origin — the address of the field that states it and, where
that field names a definition, the definition's — and femkit's convention for it; in a body the
physics holds (`physics.held`), each property unspecified, none read of its material. The keys of a
step's kind, a physics' meaning and the study's numerics are read from femkit's keys, `keys.toml`,
the one way the load check reads them, so a key declared there is a line (translation.md § 4). Then those
lines against an engine's map (`matched`): for each, its row by its map key, its group's level or its
choice; a line on a group of a level the case's route keeps no group of `unsupported`, its reason
naming the stage that drops the level (translation.md § 5); a row whose `when` does not hold no line
at all; a row the engine lacks `unsupported`, with the row's reason; its value converted into its
row's unit — each metre in it read as your drawn unit, for an engine that takes lengths `drawn`
(translation.md § 6.4) — with its row's sign; two lines writing one keyword in one section each
`unsupported`, the reason naming both. femkit's own values — the mesh's name, the coordinates'
scaling from the frame's unit, the file each artifact type the solve writes lies in, the mesh's
report, the geometry order of the case's mesh and the geometry's shapes, each the engine has a row of
and the case has — are lines too, by the engine's rows of them; and so are its fixed lines and its
defaults, each where its `when` holds. What it gives
is each line with its row, and why the engine lacks it where it does, and the writer input
(`form.WriterInput`): every line, those `unsupported` too — so a held-back solve's record holds them
(translation.md § 5) — in the one order a section's lines are written in, each
with its origin and its row's level or choice; the grammar is handed it only where no line is
`unsupported`, since such a solve is held back (models.md § 7). Whether an engine's map takes every
line of a case is the same match (`takes_every_line`), reading the maps alone. Two lines are refused while the
stages are derived, `Refused` · `unsupported`: a material's dataset that is no single value, and a
value whose unit the engine's keyword cannot take (models.md § 7, a row's `forms`, plan § 4, T, slice
4). For a loop the engine runs, the one writer input its write is handed is the first set's, with each
set's lines that differ from it, each value's handle the set's own (`engine_loop_input`), and each set's
parameters rows are read from the one form (`rows_at`).

**The renderer** (`render`) turns a form into text: each file's members in order — a section's
heading, with the origin of each value it spells above it, each entry's line as the engine spelled
it with its origin written as a comment directly above it, the section's close; a block as it is —
then the parameters block, fenced by the markers `programs/engines/form.py` declares, a set's own
row of a loop the engine runs named by its set. It keeps its
own list of every line it rendered — each heading, each entry's line and each origin's line — which
the check finds, verbatim, in the text (`check`), never through a parse of that text: a renderer's
bug leaves no trace in what it failed to write. The check also holds every handed value spelled by
an entry, every entry made by a line or the grammar's own, the entries the engine's definition says
every input states and those none states, and what the form says the solve writes to what the
definition declares a solve of each formulation may write. A failed check is femkit's defect, raised
(`Defect`), exit 1.

A solve is not made from its writer: the parser, the form's schema and this renderer are femkit's
code (workflow.md § 4; ADR 0036).
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field, replace
from fractions import Fraction
from types import SimpleNamespace
from typing import Any, Collection, Mapping

from femkit.core.errors import Refused
from femkit.core.sentence import Sentence, say
from femkit.core.units import Quantity, UnitError, Units
from femkit.definitions.engines import (DRAWN, EVERY, FEMKIT, JOINED, Default, Engine, KeyTable, Row, common,
                                       declared, mesh_route, schema_keys, stages_kept)
from femkit.programs.engines import form, parsing
from femkit.programs import documents
from femkit.models import cases
from femkit.models.physics import held
from femkit.projects import schemas
from femkit.projects.addresses import Address


class Defect(RuntimeError):
    """femkit's own code failing its check: an input writer, the renderer or an engine's definition
    (models.md § 13) — never the person's to resolve."""


#: How a handed value's handle is written (models.md § 9.1): the kind of what it states — `condition`,
#: `source`, `material`, `constant`, `group` — then each name it is named by, each after `:`. The one
#: home of that grammar, which forms a handle (`handle`) and reads one (`handled`).
SEPARATOR = ":"


def handle(kind: str, *names: str) -> str:
    """The handle of a value of ``kind`` named by ``names``: `condition:right:value`."""
    return SEPARATOR.join((kind, *names))


def handled(held: str) -> tuple[str, ...]:
    """A handle read back (`handle`): its kind, then each name, `("condition", "right", "value")`."""
    return tuple(held.split(SEPARATOR))


def valued(dataset: Any) -> Quantity | None:
    """A property's value at a case, as the match resolves it (materials.md § 6): its dataset's one
    value, exact; none where the dataset holds a table or a model, which gives no single value there.
    The one resolution, which the match and what a script is handed under `defs` both read."""
    value = getattr(dataset.data, "value", None)
    return cases.quantity(value) if value is not None else None


# ------------------------------------------------------------------ a case's lines, before any engine

@dataclass(frozen=True)
class Origins:
    """Where a case's values come from, as the parts write them: the study, its component, and each
    physics its steps name, by its name — each part's data and address."""

    study: Any
    component: Any
    physics: Mapping[str, Any]


@dataclass(frozen=True)
class Given:
    """One value of a line: its handle, the value as the case holds it — a quantity, a word or a plain
    number; none for a material's dataset that is no single value — and where it comes from, in words:
    the field's address, and the definition it names."""

    handle: str
    value: Any
    said: str


@dataclass(frozen=True)
class Stated:
    """One line of a case, before any engine (models.md § 6.2): its map key; where a message names it,
    its origin; the values it states; its choice, where its key has choices; the group it stands on and
    that group's level; its step and its physics; the formulation whose map it is matched against, none
    for femkit's own values, whose rows lie in `engine.toml`; femkit's convention for it, in words;
    and, for a property in a body the physics holds, `unspecified`, its material read for nothing."""

    key: str
    origin: str
    values: tuple[Given, ...] = ()
    choice: str | None = None
    group: str | None = None
    level: str | None = None
    step: str | None = None
    physics: str | None = None
    formulation: str | None = None
    convention: str | None = None
    unspecified: bool = False


@dataclass(frozen=True)
class Lines:
    """A case's lines, before any engine: its steps, each with its physics, a list (models.md § 5.1);
    the frame's dimension and unit; the component, by its address; each group a line or an engine's
    own options name, by its name, with its dimension; its lines, in the case's order; and each
    engine's own options the case holds, as written, with the study's address, which states them."""

    steps: tuple[form.Step, ...]
    dimension: int
    unit: str
    component: Address
    groups: Mapping[str, int]
    lines: tuple[Stated, ...]
    options: Mapping[str, Any] = field(default_factory=dict)
    study: Address | None = None


def _said(address: Address, written: Any) -> str:
    """An origin: the field's address, and the definition it names where it names one."""
    return f"{address}" + (f", from project:definitions.{written}" if isinstance(written, str) else "")


def _convention(kind: str, defines: Any) -> str:
    """What a condition or source kind fixes in femkit's convention, in words: its quantity, the sign
    its value takes there and the normal it is taken along (the formulation's `defines`)."""
    return f"{kind}, {defines.quantity} = {'-' if defines.sign < 0 else ''}value" \
        + (", n outward" if defines.normal == "outward" else "") + " (femkit)"


#: The tables of map keys a step's own lines come from, of the closed list `engines.TABLES`, in the
#: order those lines are written (translation.md § 7: "each step's kind, each physics' meaning, the
#: numerics"): each table's keys read from femkit's keys, `keys.toml`, the one way the load check and
#: `schema check` read them (translation.md § 4).
STEPS, MEANING, NUMERICS = "steps", "meaning", "numerics"


def stated(case: cases.Case, origins: Origins, formulations: Mapping[str, Any], units: Units,
           keys: Mapping[str, KeyTable]) -> Lines:
    """A case's lines, before any engine (models.md §§ 6.2, 9.1): for each step, its kind; for each of
    its physics, the dimension's meaning; each key of the study's numerics — the element's family and
    degree one line, the solver's kind, and its tolerance where it states one — each of these keys as
    femkit's keys, ``keys``, declare it (translation.md § 4); each constant of each formulation, once;
    then each assigned group's material properties each physics reads, group by group — each
    unspecified in a body the physics holds, after them — each condition by its group, and each source
    by its name. Each value as the case holds it, with its origin."""
    study_at, component_at = origins.study.address, origins.component.address
    frame = int(Fraction(case.component.frame.dimension))
    groups = {name: int(Fraction(d)) for name, d in case.component.groups.items()}
    steps: list[form.Step] = []
    out: list[Stated] = []
    constants: list[Stated] = []
    properties: list[Stated] = []
    unspecified: list[Stated] = []
    conditions: list[Stated] = []
    sources: list[Stated] = []
    for step_name, step in case.steps.items():
        physics_name = origins.study.data.steps[step_name].physics      # one name in your study: a list of one
        physics, part = step.physics, origins.physics[physics_name]
        formulation = physics.formulation
        f = formulations[formulation]
        steps.append(form.Step(name=step_name, physics=(form.Physics(name=physics_name, formulation=formulation,
                                                                     unknown=f.unknown.name),)))
        of_step = dict(step=step_name, formulation=formulation)
        for name in declared({STEPS: keys[STEPS]}, f, {}):          # the step's kind, in the study's step
            at = str(Address(study_at.kind, study_at.name, (STEPS, step_name, *name.split(".")[1:])))
            word = getattr(step, _field(name))
            out.append(Stated(name, at, (Given("step", word, at),), choice=word, **of_step))
        for name in declared({MEANING: keys[MEANING]}, f, {}):      # the physics', for the frame's dimension
            at = str(Address(part.address.kind, part.address.name, (*name.split("."), str(frame))))
            word = getattr(physics, _field(name))
            out.append(Stated(name, at, (Given(name, word, at),), choice=word, physics=physics_name, **of_step))
        out += _numerics(case, keys[NUMERICS], study_at, of_step)
        if formulation not in {c.formulation for c in constants}:      # each formulation's constants, once
            constants += [Stated(f"constants.{name}", f"formulation:{formulation}:constants.{name}",
                                 (Given(handle("constant", name), units.measure(c.value),
                                        f"formulation:{formulation}:constants.{name}"),),
                                 formulation=formulation, convention=f"{name} = value (femkit)")
                          for name, c in f.constants.items()]
        holds = held(physics.conditions, f, case.component.groups, frame)
        placed = dict(step=step_name, physics=physics_name, formulation=formulation)
        for group, a in sorted(case.component.assign.items()):
            if group in holds:
                continue
            at = str(Address(component_at.kind, component_at.name, ("assign", group)))
            for prop, ds in sorted(a.properties.items()):
                if prop in f.properties:
                    properties.append(Stated(
                        f"properties.{prop}", at,
                        (Given(handle("material", group, prop), valued(ds),
                               f"{Address('material', a.material)}, its dataset {ds.dataset}"),),
                        group=group, level=documents.placed(groups[group], frame), convention=f"{prop} = value (femkit)",
                        **placed))
        for group in holds:          # each property unspecified there: the engine's placeholder, if it needs one
            at = str(Address(component_at.kind, component_at.name, ("groups", group)))
            unspecified += [Stated(f"properties.{prop}", at, group=group, level=documents.BODY, unspecified=True,
                                   **placed) for prop in sorted(f.properties)]
        written = part.data
        for group, c in sorted(physics.conditions.items()):
            conditions += _kind(f"conditions.{c.kind}", part.address, ("conditions", group), c,
                                written.conditions[group].model_extra or {}, ("condition", group),
                                _convention(c.kind, f.conditions[c.kind].defines), group,
                                documents.placed(groups[group], frame), placed)
        for name, s in sorted(physics.sources.items()):
            sources += _kind(f"sources.{s.kind}", part.address, ("sources", name), s,
                             written.sources[name].model_extra or {}, ("source", name),
                             _convention(s.kind, f.sources[s.kind].defines), s.on,
                             documents.placed(groups[s.on], frame), placed)
    grouped = [*properties, *unspecified, *conditions, *sources]
    named = {s.group for s in grouped} | {group for engine in case.options.values() for entries in engine.values()
                                         for group, held in entries.items() if isinstance(held, dict)}
    return Lines(steps=tuple(steps), dimension=frame, unit=case.component.frame.unit, component=component_at,
                 groups={g: d for g, d in sorted(groups.items()) if g in named},
                 lines=tuple([*out, *constants, *grouped]), options=case.options, study=study_at)


def _kind(key: str, part: Address, at: tuple[str, str], entry: Any, written: Mapping[str, Any],
          named: tuple[str, str], convention: str, group: str, level: str | None,
          placed: Mapping[str, str]) -> list[Stated]:
    """A condition's or a source's lines: one for each parameter its kind lists, by its map key and its
    origin, its value's handle ``named`` and the parameter (`handle`) — a kind with none its key alone,
    named by its own address."""
    params = entry.model_extra or {}
    if not params:
        return [Stated(key, str(Address(part.kind, part.name, at)), group=group, level=level, convention=convention,
                       **placed)]
    out = []
    for p, q in params.items():
        said = _said(Address(part.kind, part.name, (*at, p)), written.get(p))
        out.append(Stated(f"{key}.{p}", str(Address(part.kind, part.name, (*at, p))),
                          (Given(handle(*named, p), cases.quantity(q), said),), group=group, level=level,
                          convention=convention, **placed))
    return out


def _field(name: str) -> str:
    """The field a key's value lies at, in the step or the physics its table is written in: its name's
    last part — a step's `kind`, a physics' `meaning`."""
    return name.rpartition(".")[2]


def _numerics(case: cases.Case, t: KeyTable, study: Address, placed: Mapping[str, str]) -> list[Stated]:
    """The study's numerics as a step's lines: each key the table ``t`` declares, read from its part's
    schema the one way `schema check` reads it (`engines.schema_keys`; translation.md § 4), its value
    where the case holds it, at its path under the study's field, `t.field` — a key that joins its
    fields' values one line of the joined choice, each field's value one of its values, an open
    part's word the whole number it names, a degree; a key of a closed list its word, the choice; any
    other a plain number — each with its origin, the field's address; none where the case states none,
    an iterative solver's tolerance under a direct one."""
    held = getattr(case, t.field)                    # the case holds the study's field, resolved, by its name
    out = []
    for name, key in schema_keys(NUMERICS, schemas.registered()[t.part], t.field, t.joined,
                                 schemas.PartFile.model_fields).items():
        path = tuple(name.split("."))[1:]
        value = held
        for part in path:
            value = getattr(value, part) if value is not None else None
        if value is None:
            continue

        def at(*more: str) -> str:
            return str(Address(study.kind, study.name, (t.field, *path, *more)))

        def numeric(*more: str) -> str:
            return handle(NUMERICS, ".".join((*path, *more)))

        if key.fields is not None:                   # one line of the joined choice, each field a value
            given = tuple(Given(numeric(f), getattr(value, f) if words is not None else _whole(getattr(value, f)), at(f))
                          for f, words in zip(key.fields, key.parts))
            out.append(Stated(name, at(), given, choice=JOINED.join(str(g.value) for g in given), **placed))
        elif key.choices is not None:
            out.append(Stated(name, at(), (Given(numeric(), value, at()),), choice=value, **placed))
        else:
            out.append(Stated(name, at(), (Given(numeric(), float(Fraction(value)), at()),), **placed))
    return out


def _whole(text: str) -> int | float:
    """An open part of a choice — every degree — as a case holds it, its number's exact text, read
    back as that number: a whole one as itself, as its choice's word spells it; any other a float."""
    number = Fraction(text)
    return number.numerator if number.denominator == 1 else float(number)


# ------------------------------------------------------------------ the lines against an engine's map

@dataclass(frozen=True)
class Matching:
    """One line as the match found it (models.md § 6.2): the line; its level or its choice, as its row
    is keyed — none for a key of one row; the row of the engine's map it is written by, none where the
    case's route keeps no group of its level; and why the engine cannot take it, where it is
    `unsupported`."""

    line: Stated
    at: str | None
    row: Row | None
    why: Sentence | None = None


@dataclass(frozen=True)
class Matched:
    """A case matched against an engine's map (models.md § 6.2): each line with its row, and why the
    engine cannot take it where it is `unsupported` — femkit's own values' among them — and the writer
    input, every line, those `unsupported` too, which its grammar is handed only where none is
    (translation.md § 7)."""

    lines: tuple[Matching, ...]
    writer_input: form.WriterInput

    @property
    def unsupported(self) -> list[Matching]:
        return [m for m in self.lines if m.why is not None]


#: femkit's own values, each by its key in `keys.toml`'s `[femkit]` (translation.md § 4, `femkit`): the
#: one place that pairs each with what of a solve gives its value. The report and the shapes are each
#: also the role of the solve's share its value names.
MESH, SCALING, RESULTS, REPORT, ORDER, SHAPES = "mesh", "scaling", "results", "report", "order", "shapes"


def matched(lines: Lines, definition: Engine, engine: str, units: Units, artifacts: Any, mesh: tuple[str, str],
            route: list[tuple[str, str, list[str]]], order: tuple[int, Address], report: tuple[str, str] | None = None,
            shapes: tuple[str, str] | None = None) -> Matched:
    """``lines`` matched against the engine's map (models.md § 6.2; translation.md §§ 2, 4, 5): ``engine``
    the engine whose ``definition``, as its one loader returns it, holds its map; ``mesh`` the name its
    run reads its mesh by — its share's placed name — with the role of that share; ``route`` each stage
    of the route the case's mesh takes, its kind and its tool, with the levels it keeps in the case's
    frame; ``order`` the geometry order of the case's mesh, with the address of the field that states
    it; ``report`` and ``shapes``, where the route gives them, the name its run reads its mesh's report
    and the geometry's shapes by, each with the role of that share (geometry.md § 5.1; mesh.md § 3). femkit hands
    each of its own values the engine has a row of and the case has."""
    formulations = list(dict.fromkeys(p.formulation for s in lines.steps for p in s.physics))
    maps = {f: definition.maps[f] for f in formulations}
    writes = tuple(dict.fromkeys(t for m in maps.values() for t in m.writes))
    one = units.unit(lines.unit)
    scaling = units.nearest(one, units.si(one.dimension))   # from your drawn unit to metres
    femkit = {MESH: [Given(MESH, mesh[0], str(say("the name the solve's run reads its mesh by: its share {share}, "
                                                  "placed", share=mesh[1])))],
              SCALING: [Given(SCALING, scaling, f"{Address(lines.component.kind, lines.component.name, ('frame', 'unit'))}"
                                                f": {lines.unit} to metres")],
              RESULTS: [Given(handle("writes", t), artifacts[t].file,
                              f"the file of {t}, {artifacts[t].file}, as artifacts.toml declares it") for t in writes],
              REPORT: [Given(REPORT, report[0], str(say("the name the solve's run reads its mesh's report by: its "
                                                        "share {share}", share=report[1])))] if report else [],
              ORDER: [Given(ORDER, order[0], f"{order[1]}: the geometry order of the case's mesh")],
              SHAPES: [Given(SHAPES, shapes[0], str(say("the name the solve's run reads the geometry's shapes by: its "
                                                        "share {share}", share=shapes[1])))] if shapes else []}
    own = [Stated(f"{FEMKIT}.{name}", g.said, (g,)) for (name,), _ in definition.declared.femkit.flat()
           for g in femkit[name]]
    choices = {s.key: s.choice for s in lines.lines if s.choice is not None}
    found = matching(lines, definition, engine, route, own)
    placed = [line for m in found for line in _line(m, definition, engine, units, lines)]
    options = _options(lines, definition, engine)
    writer_input = form.WriterInput(steps=lines.steps, dimension=lines.dimension,
                                    groups=_groups(lines, placed, options),
                                    lines=tuple(_ordered(placed, _fixed(definition, maps, lines, choices),
                                                         _defaults(definition, maps, lines, choices), definition)),
                                    writes=writes, sections=dict(definition.sections), options=options)
    return Matched(lines=tuple(found), writer_input=writer_input)


#: The kind of an engine's own option's handle (`handle`): `option:solver:Linear System Max Iterations`.
OPTION = "option"


def _options(lines: Lines, definition: Engine, engine: str) -> tuple[form.Option, ...]:
    """The engine's own options the case holds under its name (models.md § 5.1), alone, by place, group
    and name, since a case is read back with its keys in that order: each entry of each of its places,
    and, in a section written for each group, each entry of each group's table, for that group — each
    value as written, a list as a tuple, its handle and its origin the study's key that states it. No
    other engine's: another's table never changes this engine's writer input."""
    out = []
    at = lines.study
    for place, entries in sorted(lines.options.get(engine, {}).items()):
        held = [(group, name, value) for group, table in sorted(entries.items()) if isinstance(table, dict)
                for name, value in sorted(table.items())] \
            if definition.grouped(place) else [(None, name, value) for name, value in sorted(entries.items())]
        for group, name, value in held:
            names = (place, *((group,) if group is not None else ()), name)
            out.append(form.Option(place=place, name=name, group=group, value=form.Value(
                handle=handle(OPTION, *names), value=tuple(value) if isinstance(value, list) else value, unit="1",
                origin=str(Address(at.kind, at.name, (engine, *names))))))
    return tuple(out)


def matching(lines: Lines, definition: Engine, engine: str, route: list[tuple[str, str, list[str]]],
             own: tuple[Stated, ...] | list[Stated] = ()) -> list[Matching]:
    """Each of ``own`` — femkit's own values — and of ``lines`` with its row of the engine's map
    (models.md § 6.2; translation.md § 5): a line on a group of a level the route keeps no group of
    `unsupported`, its reason naming the stage that drops it; a row whose `when` does not hold no line
    at all; a property unspecified where the engine needs no placeholder none; a row the engine lacks
    `unsupported`, with the row's reason; two lines writing one keyword in one section each
    `unsupported`, the reason naming both — the maps alone, no value converted and no engine's `write`
    run."""
    formulations = list(dict.fromkeys(p.formulation for s in lines.steps for p in s.physics))
    rows: dict[str | None, dict[tuple[str, ...], Row]] = {f: dict(definition.maps[f].rows()) for f in formulations}
    rows[None] = {(FEMKIT, *at): r for at, r in definition.declared.femkit.flat()}
    choices = {s.key: s.choice for s in lines.lines if s.choice is not None}
    kept = set(common(route))
    found: list[Matching] = []
    for s in (*own, *lines.lines):
        if not keeps(s.level, kept):
            found.append(Matching(s, s.level, None, _dropped(s, route, lines.dimension, engine)))
            continue
        at, row = row_at(rows[s.formulation], s.key, s.level, s.choice)
        if row is None:
            raise Defect(f"{engine}'s map has no row of {s.key} at {at or 'its one row'} — femkit's defect")
        if not all(choices.get(k) == v for k, v in row.when.items()):
            continue                     # a row whose `when` does not hold writes nothing (translation.md § 6.2)
        if s.unspecified and (row.unspecified is None or row.unspecified.value is None):
            continue                     # a property unspecified where the engine needs no placeholder
        found.append(Matching(s, at, row, Sentence.plain(row.lacks) if row.lacks is not None else None))
    return _one_keyword(found, definition, engine)


def takes_every_line(lines: Lines, definition: Engine, engine: str, route: list[tuple[str, str, list[str]]]) -> bool:
    """Whether the engine's map takes every line of ``lines``: their match holds nothing back (jobs.md
    § 5.5, row 1: an engine that can solve a held-back solve's case)."""
    return not any(m.why is not None for m in matching(lines, definition, engine, route))


def row_at(table: Mapping[tuple[str, ...], Row], key: str, level: str | None,
           choice: str | None = None) -> tuple[str | None, Row | None]:
    """The row of a line of map key ``key`` (translation.md § 4): by its group's ``level``; or by its
    ``choice`` — the choice itself, then each with `*` in a part's place, fewest first, then `*`; or its
    key's one row. The one finder of a row, which the match and the list of the names read."""
    parts = tuple(key.split("."))
    if level is not None:
        return level, table.get((*parts, level))
    if choice is None:
        return None, table.get(parts)
    words = choice.split(JOINED)
    tried = [choice] + [JOINED.join(EVERY if i in starred else w for i, w in enumerate(words))
                        for n in range(1, len(words)) for starred in itertools.combinations(range(len(words)), n)]
    for one in [*tried, EVERY]:
        if (*parts, one) in table:
            return one, table[(*parts, one)]
    return choice, None


def keeps(level: str | None, kept: Collection[str]) -> bool:
    """Whether a line on a group of ``level`` can be written where a case's route keeps ``kept``: a
    line on no group always (translation.md § 5)."""
    return level is None or level in kept


def drawn(definition: Engine, frame: str) -> str | None:
    """Your drawn unit, ``frame``, for an engine that takes every value in it, `drawn`; none for one
    told the coordinates' scaling, `scaled` (translation.md § 6.4)."""
    return frame if definition.declared.lengths == DRAWN else None


def base(definition: Engine, units: Units, frame: str) -> dict[str, str]:
    """The base units the engine ``definition``'s input is written in (translation.md § 6.4): its own,
    its length your drawn unit, ``frame``, where it takes lengths `drawn`."""
    length = drawn(definition, frame)
    return {**definition.units, **({name: length for name, _ in units.unit(length).dimension} if length else {})}


def written_in(row: Row | None, si: str | None, units: Units, length: str | None) -> str | None:
    """The unit a row's keyword takes a quantity in: the row's, else femkit's own, ``si``, in the
    engine's base units — each metre in it read as ``length``, your drawn unit, for an engine that
    takes lengths `drawn` (`drawn`; translation.md § 6.4, the one rule)."""
    unit = (row.unit if row is not None else None) or si
    return units.with_length(unit, length) if unit is not None and length is not None else unit


def kept_in(definition: Engine, given: bool, frame: int, kinds: Mapping[str, Any],
            tools: Mapping[str, Mapping[str, Any]]) -> list[str]:
    """The levels of group the route a case's mesh takes in the engine ``definition`` keeps, in a frame
    of dimension ``frame``, to a mesh the component's script writes where ``given`` (`common`;
    translation.md § 5): each stage's tool found among the declarations of the type its kind names."""
    return common(stages_kept(mesh_route(definition.route, given), SimpleNamespace(kinds=kinds),
                              lambda t: tools.get(t, {}) if t is not None else {}, frame))


def given_in(definition: Engine, formulation: str, key: str, level: str | None, kept: Collection[str],
             si: str | None, units: Units, frame: str | None) -> str | None:
    """The unit the engine ``definition`` is given femkit's value of map key ``key`` in, at a group's
    ``level``, for a component drawn in ``frame`` (translation.md §§ 5, 6.4, 9): its row's unit, else
    femkit's own, ``si`` (`written_in`); none where the match writes no line of it — a level the route
    keeps no group of, ``kept``; a row the engine lacks; no row. What the list of the names gives
    `defs.engine`'s values by."""
    if not keeps(level, kept) or formulation not in definition.maps:
        return None
    _, row = row_at(dict(definition.maps[formulation].rows()), key, level)
    length = drawn(definition, frame) if frame is not None else None
    return written_in(row, si, units, length) if row is not None and row.written else None


def _dropped(s: Stated, route: list[tuple[str, str, list[str]]], frame: int, engine: str) -> Sentence:
    """Why a line on a group of a level the case's route keeps no group of cannot be written: the first
    stage of the route that drops the level (translation.md § 5)."""
    kind, tool = next((k, t) for k, t, levels in route if s.level not in levels)
    return say("{tool}, the {kind} stage of {engine}'s route, keeps no group that is {called} in a {frame}-D frame",
               tool=tool, kind=kind, engine=engine, called=Sentence.plain(documents.called(
                   documents.dimension_of(s.level, frame), frame)), frame=Sentence.plain(str(frame)))


def _one_keyword(found: list[Matching], definition: Engine, engine: str) -> list[Matching]:
    """Two lines that write one keyword in one section, placed for one step, physics and group, each
    `unsupported`, the reason naming both: the engine's input holds one value there (translation.md
    § 5). The grammar never sees them."""
    where: dict[tuple, list[int]] = {}
    for i, m in enumerate(found):
        if m.why is None and m.row.section is not None and m.row.keyword is not None:
            s = m.line
            place = {form.CASE: (), form.STEP: (s.step,), form.PHYSICS: (s.step, s.physics),
                     form.GROUP: (s.step, s.physics, s.group)}[definition.sections[m.row.section]]
            where.setdefault((m.row.section, place, m.row.keyword), []).append(i)
    out = list(found)
    for (_, _, keyword), held in where.items():
        if len(held) > 1:
            why = say("{lines} each write {keyword} in one section of {engine}'s input, which holds one value there",
                      lines=[found[i].line.origin for i in held], keyword=keyword, engine=engine)
            for i in held:
                out[i] = replace(out[i], why=why)
    return out


def _value(g: Given, row: Row, units: Units, eu: Mapping[str, str], length: str | None, s: Stated,
           engine: str) -> tuple[Any, str]:
    """A value in the unit its row's keyword takes (translation.md § 6.4, the one rule): a quantity in its
    row's unit — in the engine's base units ``eu`` where its row states none — each metre in it read as
    ``length``, your drawn unit, for an engine that takes lengths `drawn` (`written_in`); any other
    value as it is. Refused, `unsupported`: a material's dataset that is no single value, and a value
    whose unit the keyword cannot take (models.md § 7)."""
    if g.value is None:
        raise Refused(say("femkit writes a material property for {engine} as a single value alone, and the "
                          "{property} of {group} ({said}) is no single value", engine=engine,
                          property=s.key.split(".", 1)[1], group=s.group, said=Sentence.plain(g.said)),
                      code=form.UNSUPPORTED, subject=g.handle)
    if not isinstance(g.value, Quantity):
        return g.value, row.unit or "1"
    if row.unit is None:
        return units.nearest_in_base(g.value, eu), written_in(row, units.si(g.value.dimension), units, length)
    unit = written_in(row, None, units, length)
    try:
        return units.nearest(g.value, unit), unit
    except UnitError as exc:
        raise Refused(say("{origin}: femkit writes {engine}'s {keyword} in {unit}, and {why}", origin=Sentence.plain(g.said),
                          engine=engine, keyword=row.keyword, unit=unit, why=exc.sentence), code=form.UNSUPPORTED,
                      subject=g.handle) from None


def _line(m: Matching, definition: Engine, engine: str, units: Units, lines: Lines) -> list[form.Line]:
    """The lines of the writer input from a matched line: its row — its level or its choice, as the map
    keys it, and why the engine cannot take it where it is `unsupported` — and each value converted,
    its origin naming the field, femkit's convention for it and, where its row has a keyword, the
    engine's translation of it; in a body the physics holds, the placeholder its row states; for a line
    of yours, its origin by its address. A line on a level the route drops has no row: its values in the engine's base units. A line
    of a step whose row's section is written for each physics is placed for each physics of its step."""
    s, row = m.line, m.row
    length, eu = drawn(definition, lines.unit), base(definition, units, lines.unit)
    if row is None:                       # a level the route drops: no row, its values in the engine's base units
        values = tuple(form.Value(handle=g.handle, value=units.nearest_in_base(g.value, eu),
                                  unit=written_in(None, units.si(g.value.dimension), units, length), origin=g.said)
                       if isinstance(g.value, Quantity)
                       else form.Value(handle=g.handle, value=g.value, unit="1", origin=g.said)
                       for g in s.values if g.value is not None)
        return [form.Line(key=s.key, made=form.ROW, row=form.MapRow(at=m.at, lacks=str(m.why)), values=values,
                          group=s.group, step=s.step, physics=s.physics, address=s.origin)]
    maprow = form.MapRow(at=m.at, section=row.section, keyword=row.keyword, word=row.word, sign=row.sign,
                         unit=row.unit, hook=row.hook, lacks=str(m.why) if m.why is not None else None)
    values = []
    if s.unspecified:
        u, prop = row.unspecified, s.key.split(".", 1)[1]
        values.append(form.Value(handle=handle("material", s.group, prop), value=float(u.value), unit=row.unit or "1",
                                 origin=f"the placeholder of {engine}'s map, the {prop} of {s.group} unspecified: "
                                        f"the physics holds {s.group}, so it reads none there; {u.why}"))
    for g in s.values:
        value, unit = _value(g, row, units, eu, length, s, engine)
        origin = g.said if s.convention is None else f"{g.said}: {s.convention}" + (
            f"; {row.keyword} = {'-' if row.sign is not None and row.sign < 0 else ''}value ({engine})"
            if row.keyword is not None else "")
        values.append(form.Value(handle=g.handle, value=value, unit=unit, origin=origin))
    line = form.Line(key=s.key, made=form.PLACEHOLDER if s.unspecified else form.ROW, row=maprow,
                     values=tuple(values), group=s.group, step=s.step, physics=s.physics,
                     address=None if s.key.startswith(f"{FEMKIT}.") else s.origin)
    if s.physics is None and s.step is not None and row.section is not None \
            and definition.sections[row.section] == form.PHYSICS:
        return [replace(line, physics=p.name) for step in lines.steps if step.name == s.step for p in step.physics]
    return [line]


def _groups(lines: Lines, placed: list[form.Line], options: tuple[form.Option, ...]) -> tuple[form.Group, ...]:
    """Each group a line or an option of the engine's own names, by its name, with its dimension and its
    level, its origin the component's key that promises it."""
    named = {line.group for line in placed if line.group is not None} | {o.group for o in options if o.group}
    at = lines.component
    return tuple(form.Group(name=g, dimension=d, level=documents.placed(d, lines.dimension),
                            value=form.Value(handle=handle("group", g), value=g, unit="1",
                                             origin=str(Address(at.kind, at.name, ("groups", g)))))
                 for g, d in lines.groups.items() if g in named)


def _placements(definition: Engine, section: str, lines: Lines, formulation: str | None
                ) -> list[tuple[str | None, str | None]]:
    """Where a fixed line or a default of ``section`` goes: once, for a section written for the case;
    for each step, or each physics — of ``formulation``, where the line is a map's — otherwise."""
    written_for = definition.sections[section]
    if written_for == form.CASE:
        return [(None, None)]
    held = [(s.name, p.name) for s in lines.steps for p in s.physics if formulation in (None, p.formulation)]
    return list(dict.fromkeys((step, None) for step, _ in held)) if written_for == form.STEP else held


def _fixed(definition: Engine, maps: Mapping[str, Any], lines: Lines, choices: Mapping[str, str]) -> list[form.Line]:
    """Each fixed line of the engine's, then of each formulation's map, where its `when` holds
    (translation.md § 6.3): it states nothing of the case, so its origin is why it holds."""
    out = []
    for formulation, held in [(None, definition.declared.fixed), *((f, m.fixed) for f, m in maps.items())]:
        for f in held:
            if not all(choices.get(k) == v for k, v in f.when.items()):
                continue
            stated_ = tuple(f.stated) if isinstance(f.stated, list) else f.stated
            out += [form.Line(key="fixed", made=form.FIXED,
                              row=form.MapRow(section=f.section, keyword=f.keyword, word=f.word),
                              values=(form.Value(handle=handle("fixed", f"{f.section}.{f.keyword}"), value=stated_, unit="1",
                                                 origin=f"the engine's fixed line: {f.why}"),), step=step,
                              physics=physics)
                    for step, physics in _placements(definition, f.section, lines, formulation)]
    return out


def _defaults(definition: Engine, maps: Mapping[str, Any], lines: Lines, choices: Mapping[str, str]
              ) -> list[tuple[Default, form.Line]]:
    """Each default of the engine's, then of each formulation's map, where its `when` holds
    (translation.md § 6.3; models.md § 9.1): the value the engine reads that no file of yours states,
    its origin why it holds."""
    out = []
    for formulation, held in [(None, definition.declared.defaults), *((f, m.defaults) for f, m in maps.items())]:
        for name, d in held.items():
            if not all(choices.get(k) == v for k, v in d.when.items()):
                continue
            out += [(d, form.Line(key=f"defaults.{name}", made=form.DEFAULT,
                                  row=form.MapRow(section=d.section, keyword=d.keyword, word=d.word),
                                  values=(form.Value(handle=handle("default", name), value=d.stated, unit="1",
                                                     origin=f"the engine's default: {d.why}"),),
                                  step=step, physics=physics))
                    for step, physics in _placements(definition, d.section, lines, formulation)]
    return out


def _silent(line: form.Line, definition: Engine) -> bool:
    """Whether a line's row writes nothing of its own: no keyword, no word and no hook, in a section
    not written for a group — its values said by the lines that hold for its choice."""
    r = line.row
    return (r.keyword is None and r.word is None and r.hook is None and r.section is not None
            and definition.sections.get(r.section) != form.GROUP)


def _ordered(placed: list[form.Line], fixed: list[form.Line], defaults: list[tuple[Default, form.Line]],
             definition: Engine) -> list[form.Line]:
    """The writer input's lines, in the one order a section's lines are written in: the fixed lines;
    femkit's own values'; the case's lines, each followed by the defaults whose `when` names its choice
    — the first of them saying the values of a line whose row writes nothing of its own; then the
    defaults no `when` holds to a choice."""
    out = list(fixed)
    pending = [(d, line) for d, line in defaults if d.when]
    for line in placed:
        out.append(line)
        after = [(d, x) for d, x in pending if next(iter(d.when)) == line.key and x.step in (None, line.step)]
        for n, (d, x) in enumerate(after):
            out.append(replace(x, said=line.values) if n == 0 and _silent(line, definition) else x)
            pending.remove((d, x))
    return out + [line for d, line in defaults if not d.when]


#: The kind of a value's handle at a set of a loop the engine runs, before the set's name and the
#: value's own handle: `set:bias-2V:condition:right:value` (models.md § 9.1, "Where it says `engine`").
AT_SET = "set"


def engine_loop_input(names: list[str], held: list[form.WriterInput]) -> form.WriterInput:
    """The one writer input of a loop the engine runs, its sets ``names``, each set's own writer input
    in ``held`` (models.md § 9.1, "Where it says `engine`"): the first set's, with each set holding its
    lines whose values differ from the first set's — each matched by where it is written and what
    states it — each value's handle the set's own (`AT_SET`), so femkit's check holds the writer to
    spelling it under the set's name. Its options are the first set's, as every set's are (`form.Set`)."""
    first = held[0]
    lines = {_placed(line): _stated(line) for line in first.lines}
    sets = []
    for name, one in zip(names, held):
        def own(v: form.Value, name: str = name) -> form.Value:
            return replace(v, handle=handle(AT_SET, name, v.handle))

        sets.append(form.Set(
            name=name,
            lines=tuple(replace(line, values=tuple(map(own, line.values)), said=tuple(map(own, line.said)))
                        for line in one.lines if lines.get(_placed(line)) != _stated(line))))
    return replace(first, sets=tuple(sets))


def _placed(line: form.Line) -> tuple:
    """Where a line is written and what states it: its map key, what makes it, its step, its physics,
    its group, its origin's address, and its row's section, keyword and word — one line in each place,
    since one keyword is written by one line (translation.md § 5)."""
    return (line.key, line.made, line.step, line.physics, line.group, line.address, line.row.section,
            line.row.keyword, line.row.word)


def _stated(line: form.Line) -> tuple:
    """What a line writes: its row, and each value it spells with its unit."""
    return line.row, tuple((v.value, v.unit) for v in line.spelled)


def rows_at(f: form.Form, name: str) -> list[dict]:
    """The parameters rows of the form ``f`` of a loop the engine runs at its set ``name``, as the
    `parameters` document holds them (models.md § 9.1): the first set's, each replaced by the set's
    own row of its table and keyword, which the set's tables hold in its place."""
    at = handle(AT_SET, name, "")
    own = {(r.section, r.keyword): r for r in f.parameters if r.handle.startswith(at)}
    first = [r for r in f.parameters if handled(r.handle)[0] != AT_SET]
    return form.rows(replace(f, parameters=(*(own.pop((r.section, r.keyword), r) for r in first),
                                            *own.values())))


def own_of(writer_input: Mapping[str, Any], key: str) -> str | None:
    """A value of femkit's own a solve's run reads by its name, from its writer input as its record
    holds it — the name of its mesh, `MESH`, of its mesh's report, `REPORT`, or of the geometry's
    shapes, `SHAPES`: the value of its line of that key; none where its engine takes none, or it was
    handed none."""
    return next((v["value"] for line in writer_input["lines"] for v in line["values"] if v["handle"] == key), None)


# ------------------------------------------------------------------ the renderer and the check

@dataclass(frozen=True)
class Rendered:
    """One file of an input as femkit rendered it: its text, and every line the renderer wrote that
    the check finds in it."""

    text: str
    lines: tuple[str, ...]


def _origins(origins: Mapping[str, str], handles: tuple[str, ...]) -> list[str]:
    """The origin of each handle in turn."""
    return [o for o in (origins.get(h, "nowhere") for h in handles) if o]


def render(f: form.Form, writer_input: form.WriterInput) -> dict[str, Rendered]:
    """Each file of the form as text, with femkit's list of what it rendered (models.md § 9.1)."""
    origins = {v.handle: v.origin for v in writer_input.values()}
    out: dict[str, Rendered] = {}
    for name, file in f.files.items():
        lines: list[str] = []
        listed: list[str] = []
        for member in file.members:
            if isinstance(member, form.Block):
                lines += member.text.splitlines()
                continue
            said = _origins(origins, member.handles)
            if said:                   # the values its heading spells: their origins above it, as above a line
                comment = f"{file.comment} {form.ORIGIN} " + f"; {form.ORIGIN} ".join(said)
                lines.append(comment)
                listed.append(comment)
            lines.append(member.heading)
            listed.append(member.heading)
            for entry in member.entries:
                said = _origins(origins, entry.handles)
                if said:               # one comment, each value's origin in turn where the line spells several
                    comment = f"{file.indent}{file.comment} {form.ORIGIN} " + f"; {form.ORIGIN} ".join(said)
                    lines.append(comment)
                    listed.append(comment)
                text = f"{file.indent}{entry.line}"
                lines.append(text)
                listed.append(text)
            if file.close is not None:
                lines.append(file.close)
            lines.append("")
        lines.append(f"{file.comment} {form.PARAMETERS[0]}")
        for r in form.rows(f):
            kind, *names = handled(r["handle"])       # a set's own row, of a loop the engine runs: at its set
            lines.append(f"{file.comment}   " + (f"at {names[0]}, " if kind == AT_SET else "") + parsing.asked(r))
        lines.append(f"{file.comment} {form.PARAMETERS[1]}")
        out[name] = Rendered(text="\n".join(lines) + "\n", lines=tuple(listed))
    return out


def check(writer_input: form.WriterInput, f: form.Form, rendered: dict[str, Rendered], definition: Engine) -> None:
    """femkit's check of the rendered input (models.md § 9.1): raised, `Defect`, naming each miss."""
    problems: list[str] = []
    handles = {v.handle for v in writer_input.values()}
    entries = [e for file in f.files.values() for m in file.members if isinstance(m, form.Section) for e in m.entries]
    spelled = {h for file in f.files.values() for m in file.members if isinstance(m, form.Section)
               for h in (*m.handles, *(h for e in m.entries for h in (*e.handles, *e.replaces)))}
    problems += [f"the writer left {h} unspelled" for h in sorted(handles - spelled)]
    problems += [f"an entry spells {h}, which femkit did not hand" for h in sorted(spelled - handles)]
    problems += [f"{e.line!r} is made by no line femkit handed, nor the grammar's own" for e in entries
                 if not e.handles and not e.own]
    for name, r in rendered.items():
        held = set(r.text.splitlines())
        problems += [f"{name} lacks the line it was rendered with: {line!r}" for line in r.lines if line not in held]
    every = [line.strip() for r in rendered.values() for line in r.text.splitlines()]
    problems += [f"no entry spells {h}, which every input of the engine states"
                 for h in definition.declared.states if h not in spelled]
    options = {o.value.handle for o in writer_input.options}
    yours = {e.line.strip() for e in entries if options & set(e.handles)}      # your own: never femkit's to judge
    for line in (line for line in every if line not in yours):
        keyword = line.split("=", 1)[0].strip().lower()
        problems += [f"{line!r} states {k}, which no input of the engine states" for k in definition.declared.forbids
                     if keyword == k.lower()]
    formulations = {p.formulation for s in writer_input.steps for p in s.physics}
    may = {t for name in formulations if name in definition.maps for t in definition.maps[name].writes}
    problems += [f"the form says the solve writes {t}, which the engine's definition does not declare"
                 for t in f.writes if t not in may]
    problems += [f"the form does not say the solve writes {t}, which the engine's definition declares a solve of "
                 f"{', '.join(sorted(formulations))} writes" for t in sorted(may - set(f.writes))]
    if problems:
        raise Defect("femkit's check of the input it rendered failed — femkit's defect: " + "; ".join(problems))
