"""A solve's input (models.md § 9.1): what an engine's parser's write is handed, built by the
framework from a case; femkit's one renderer of the form it returns; and the check of the text
against femkit's own list of every line it rendered.

**What it is handed** (`handed`): every value of the case the formulation, the numerics and the
engine's statements name — the groups by name with their dimensions, each assigned group's material
properties taken at the case, each condition's parameters, the study's numerics, the formulation's
constants, the dimension's meaning, the engine's declared defaults, the file of each artifact type a
solve may write — each in the unit the engine takes it in, by the one rule of models.md § 9.1
(`_translated`): a value a row of the engine's map holds in the unit its row says its keyword
takes, any other in the engine's declared base units (`Units.in_base`); each with its origin: the
address of the field that states it and, where that field names a definition, the definition's, and
where the engine has a row for it, the engine's translation; or the engine's default and why it
holds. The coordinates' scaling is one converted value among them, from the component's frame unit
to the engine's length unit. Beside them, each row of the engine's map that writes its line, as the
tables its writer reads (`tables`), which its writer applies generically, until the match applies
the rows (plan § 4, checklist item 14e, step 5). The writer converts nothing and names no origin.

**The renderer** (`render`) turns a form into text: each file's members in order — a section's
heading, with the origin of each value it spells above it, each entry's line as the engine spelled
it with its origin written as a comment directly above it, the section's close; a block as it is —
then the parameters block, fenced by the markers `engines/form.py` declares. It keeps its own list
of every line it rendered — each heading, each entry's line and each origin's line — which the check
finds, verbatim, in the text (`check`), never
through a parse of that text: a renderer's bug leaves no trace in what it failed to write. The
check also holds every handed value spelled by an entry or refused by name, the entries the
engine's definition says every input states and those none states, and what the form says the solve
writes to what the definition declares a solve of the formulation may write. A failed check is
femkit's defect, raised (`Defect`), exit 1.

A solve is not made from its writer: the parser, the form's schema and this renderer are femkit's
code, each file with its own serial beside the stage (workflow.md § 4; ADR 0036).
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from femkit.core.errors import Refused
from femkit.core.sentence import Sentence, lines, say
from femkit.core.units import Quantity, UnitError, Units
from femkit.definitions.engines import Engine, FormulationMap, Row
from femkit.engines import form, parsing
from femkit.engines.stages import documents
from femkit.models import cases
from femkit.models.physics import held as holding
from femkit.projects.addresses import Address


class Defect(RuntimeError):
    """femkit's own code failing its check: an input writer, the renderer or an engine's definition
    (models.md § 13) — never the person's to resolve."""


# ------------------------------------------------------------------ what the writer is handed

@dataclass(frozen=True)
class Origins:
    """Where a case's values come from, as the parts write them: the study, its physics and its
    component, each part's data and address."""

    study: Any
    physics: Any
    component: Any


def _said(address: Address, written: Any) -> str:
    """An origin: the field's address, and the definition it names where it names one."""
    return f"{address}" + (f", from project:definitions.{written}" if isinstance(written, str) else "")


def handed(case: cases.Case, origins: Origins, formulation: Any, definition: Engine, engine: str, units: Units,
           artifacts: Any, mesh: tuple[str, str], kept: list[str]) -> form.Handed:
    """What the engine's parser's write is handed for ``case`` (models.md § 9.1), ``engine`` the
    engine whose ``definition``, as its one loader returns it, says how its input is written: ``mesh``, the name
    its run reads its mesh by — its share's placed name — with the role of that share; each group it
    names with its dimension, as the component promises it, and whether the engine's mesh keeps it —
    ``kept`` the levels of group the route that makes that mesh keeps in the case's frame — so its
    writer refuses by name what is stated on one it does not (§ 9.1); each condition
    and each source the
    physics states; each assigned group's properties by their names in the property list, each in
    the unit the engine's row for it says — a property whose dataset is no single value refused by
    name, `unsupported`, never dropped; one the engine has no row for handed for its writer to
    refuse by name; in each body the physics holds (`physics.held`), each property unspecified, none
    read of its material: the placeholder its `body` row states, where the engine needs one, its
    origin saying so (models.md § 9.1; materials.md § 6); the element's family and its degree, each;
    and the file of each artifact type a solve of the formulation may write, as ``artifacts`` — the
    artifact types — declare it."""
    eu = definition.units
    (step_name, step), = case.steps.items()
    physics = step.physics
    frame = int(Fraction(case.component.frame.dimension))
    study_address, physics_address = origins.study.address, origins.physics.address
    component_address = origins.component.address
    frame_unit = case.component.frame.unit
    scaling = float(units.in_base(units.unit(frame_unit), eu))
    values_named: set[str] = set()
    filled = tables(definition, physics.formulation, artifacts)
    rows, property_rows, constant_rows = filled["translation"], filled["properties"], filled["constant_rows"]
    unspecified = placeholders(definition, physics.formulation)
    conditions = []
    for group, c in sorted(physics.conditions.items()):
        written = origins.physics.data.conditions[group]
        fixes = _convention(c.kind, formulation.conditions[c.kind].defines)
        at = rows.get(c.kind, {}).get(_level(case, group, frame), {})    # its rows at its group's level
        vals = {param: _translated(f"condition:{group}:{param}", cases.quantity(stated), units, eu, at.get(param),
                                   _said(Address(physics_address.kind, physics_address.name, ("conditions", group, param)),
                                         (written.model_extra or {}).get(param)), fixes, engine)
                for param, stated in (c.model_extra or {}).items()}
        conditions.append(form.Condition(group=group, kind=c.kind, values=vals))
        values_named.add(group)
    sources = []
    for name, s in sorted(physics.sources.items()):
        written = origins.physics.data.sources[name]
        fixes = _convention(s.kind, formulation.sources[s.kind].defines)
        at = rows.get(s.kind, {}).get(_level(case, s.on, frame), {})     # its rows at its group's level
        vals = {param: _translated(f"source:{name}:{param}", cases.quantity(stated), units, eu, at.get(param),
                                   _said(Address(physics_address.kind, physics_address.name, ("sources", name, param)),
                                         (written.model_extra or {}).get(param)), fixes, engine)
                for param, stated in (s.model_extra or {}).items()}
        sources.append(form.Condition(group=s.on, kind=s.kind, values=vals))
        values_named.add(s.on)
    materials: dict[str, dict[str, form.Value]] = {}
    holds = holding(physics.conditions, formulation, case.component.groups, frame)
    for group, a in sorted(case.component.assign.items()):
        props = {}
        for prop, ds in sorted(a.properties.items()):
            held = getattr(ds.data, "value", None)
            said = f"{Address('material', a.material)}, its dataset {ds.dataset}"
            if held is None:
                raise Refused(say("femkit writes a material property for {engine} as a single value alone, and the "
                                  "{property} of {group} ({material}, its dataset {dataset}) is no single value",
                                  engine=engine, property=prop, group=group,
                                  material=str(Address("material", a.material)), dataset=ds.dataset),
                              code=UNSUPPORTED, subject=f"material:{group}:{prop}")
            props[prop] = _translated(f"material:{group}:{prop}", cases.quantity(held), units, eu,
                                      property_rows.get(prop), said, f"{prop} = value (femkit)", engine)
        materials[group] = props
        values_named.add(group)
    for group in holds:                    # each property unspecified there: the engine's placeholder, if it needs one
        materials[group] = {prop: form.Value(
            handle=f"material:{group}:{prop}", value=float(u.value), unit=property_rows[prop].unit,
            origin=f"the placeholder of {engine}'s map, the {prop} of {group} unspecified: the physics holds {group}, "
                   f"so it reads none there; {u.why}")
            for prop in sorted(formulation.properties) if (u := unspecified.get(prop)) is not None
            and u.value is not None and prop in property_rows}
        values_named.add(group)
    groups = []
    for name in sorted(values_named):
        where = (Address(component_address.kind, component_address.name, ("groups", name)))
        dimension = int(Fraction(case.component.groups[name]))
        groups.append(form.Group(name=name, dimension=dimension,
                                 value=form.Value(handle=f"group:{name}", value=name, unit="1", origin=str(where)),
                                 kept=documents.placed(dimension, frame) in kept))
    numerics = {
        "element.family": form.Value(handle="numerics:element.family", value=case.numerics.element.family,
                                     unit="1", origin=str(Address(study_address.kind, study_address.name,
                                                                  ("numerics", "element", "family")))),
        "element.degree": form.Value(handle="numerics:element.degree", value=int(Fraction(case.numerics.element.degree)),
                                     unit="1", origin=str(Address(study_address.kind, study_address.name,
                                                                  ("numerics", "element", "degree")))),
        "solver.kind": form.Value(handle="numerics:solver.kind", value=case.numerics.solver.kind, unit="1",
                                  origin=str(Address(study_address.kind, study_address.name,
                                                     ("numerics", "solver", "kind"))))}
    if case.numerics.solver.tolerance is not None:
        numerics["solver.tolerance"] = form.Value(
            handle="numerics:solver.tolerance", value=float(Fraction(case.numerics.solver.tolerance)), unit="1",
            origin=str(Address(study_address.kind, study_address.name, ("numerics", "solver", "tolerance"))))
    stated = {name: _translated(f"constant:{name}", units.measure(c.value), units, eu, constant_rows.get(name),
                                f"formulation:{physics.formulation}:constants.{name}", f"{name} = value (femkit)",
                                engine)
              for name, c in formulation.constants.items()}
    meaning = physics.meaning
    return form.Handed(
        formulation=physics.formulation, unknown=formulation.unknown.name, step_name=step_name,
        physics_name=physics_address.name,
        step=form.Value(handle="step", value=step.kind, unit="1",
                        origin=str(Address(study_address.kind, study_address.name, ("steps", step_name, "kind")))),
        dimension=frame,
        meaning=form.Value(handle="meaning", value=meaning, unit="1",
                           origin=str(Address(physics_address.kind, physics_address.name, ("meaning", str(frame))))),
        scaling=form.Value(handle="scaling", value=scaling, unit="1",
                           origin=f"{Address(component_address.kind, component_address.name, ('frame', 'unit'))}: "
                                  f"{frame_unit} to the engine's length unit, {eu['length']}"),
        mesh=form.Value(handle="mesh", value=mesh[0], unit="1",
                        origin=str(say("the name the solve's run reads its mesh by: its share {share}, placed",
                                       share=mesh[1]))),
        groups=tuple(groups), materials=materials, conditions=tuple(conditions), sources=tuple(sources),
        numerics=numerics, constants=stated, statements={}, **filled)


def _level(case: cases.Case, group: str, frame: int) -> str | None:
    """The level of ``group`` of the case's component in a frame of ``frame``'s dimension
    (translation.md § 4); none for a group it does not promise, which its own finding names."""
    held = case.component.groups.get(group)
    return documents.placed(int(Fraction(held)), frame) if held is not None else None


# ------------------------------------------------------------------ the engine's tables, from its map
#
# Until the match applies a map's rows to a case (plan § 4, checklist item 14e, step 5), the writer is
# handed its engine's rows as the tables it reads: each key's row that writes its line, in its own
# table — the condition and source kinds' parameters at each level, the properties, the constants, the
# meanings, the step kinds and the elements — and the defaults with where each one's line goes.


def _row(t: Row) -> form.Translation:
    return form.Translation(keyword=t.keyword, sign=t.sign, unit=t.unit, section=t.section)


def _word(w: Row) -> form.Word:
    return form.Word(keyword=w.keyword, word=w.word, section=w.section)


def _written(rows: list[tuple[tuple[str, ...], Row]], table: str) -> dict[tuple[str, ...], Row]:
    """Each row of ``table`` that writes its line, by its place under the table: its key's parts, then
    its level or choice, the level dropped — the one level a key's line is written at. Two levels of
    one key that both write their line are more than the tables hold: femkit's defect, raised."""
    out: dict[tuple[str, ...], Row] = {}
    for place, row in rows:
        if place[0] != table or not row.written:
            continue
        at = place[1:-1] if place[-1] in documents.LEVELS else place[1:]
        if at in out:
            raise Defect(f"two levels of {'.'.join(place[:-1])} write its line, which the tables an engine's writer "
                         "reads hold once — femkit's defect")
        out[at] = row
    return out


def _map(definition: Engine, formulation: str) -> FormulationMap | None:
    return definition.maps.get(formulation)


def translation(definition: Engine, formulation: str) -> dict[str, dict[str, dict[str, form.Translation]]]:
    """Each condition and source kind the engine writes, by its name, then by each level of group its
    line is written at: each parameter's row, as its map of ``formulation`` holds it there — a kind
    with no parameter, its level alone (translation.md § 6.2; models.md § 9.1) — what its writer
    spells femkit's convention by, where a line on a group stands being its row's for the group's
    level: a potential on a face and on a body each by its own row."""
    m, out = _map(definition, formulation), {}
    for place, row in m.rows() if m else []:
        if place[0] not in ("conditions", "sources") or not row.written:
            continue
        kind, level, parameter = place[1], place[-1], place[2:-1]
        held = out.setdefault(kind, {}).setdefault(level, {})
        if parameter:
            held[parameter[0]] = _row(row)
    return out


def properties(definition: Engine, formulation: str) -> dict[str, form.Translation]:
    """Each material property the engine writes, by its name in the property list: its row, at the
    level its line is written (materials.md § 8) — the one home of the engine's name for it."""
    m = _map(definition, formulation)
    return {at[0]: _row(row) for at, row in _written(m.rows() if m else [], "properties").items()}


def placeholders(definition: Engine, formulation: str) -> dict[str, Any]:
    """Each material property's placeholder in the engine, by its name in the property list: what its
    `body` row states the engine is given where the property is unspecified — in a body the physics
    holds — its `unspecified` (translation.md § 6.2; materials.md § 6)."""
    m = _map(definition, formulation)
    return {place[1]: row.unspecified for place, row in (m.rows() if m else [])
            if place[0] == "properties" and place[-1] == documents.BODY and row.unspecified is not None}


def constants(definition: Engine, formulation: str) -> dict[str, form.Translation]:
    """Each constant of ``formulation`` the engine writes, by its name there: its row."""
    m = _map(definition, formulation)
    return {at[0]: _row(row) for at, row in _written(m.rows() if m else [], "constants").items()}


def meanings(definition: Engine, formulation: str) -> dict[str, form.Word]:
    """Each meaning of a dimension the engine writes: its keyword and its own word."""
    m = _map(definition, formulation)
    return {at[0]: _word(row) for at, row in _written(m.rows() if m else [], "meaning").items()}


def steps(definition: Engine, formulation: str) -> dict[str, form.Word]:
    """Each step kind the engine writes: its keyword and its own word."""
    m = _map(definition, formulation)
    return {at[-1]: _word(row) for at, row in _written(m.rows() if m else [], "steps").items()}


def elements(definition: Engine, formulation: str) -> dict[str, dict[int, form.Word]]:
    """Each element family the engine writes, by each degree a row names: its keyword and its own
    word — a row standing for every degree (`*`) names none."""
    m, out = _map(definition, formulation), {}
    for at, row in _written(m.rows() if m else [], "numerics").items():
        family, _, degree = at[-1].partition("/")
        if at[:-1] == ("element",) and degree.isdigit():
            out.setdefault(family, {})[int(degree)] = _word(row)
    return out


def writes(definition: Engine, formulation: str, artifacts: Any) -> dict[str, form.Value]:
    """The file of each artifact type the engine's map says a solve of ``formulation`` writes, by its
    type, as ``artifacts`` declare it — the one home of its path (workflow.md § 2.2) — which its writer
    names its outputs by (models.md § 9.1)."""
    m = _map(definition, formulation)
    return {t: form.Value(handle=f"writes:{t}", value=artifacts[t].file, unit="1",
                          origin=f"the file of {t}, {artifacts[t].file}, as artifacts.toml declares it")
            for t in (m.writes if m else ())}


def unchecked(definition: Engine, given: form.Handed) -> list[tuple[str, str | None]]:
    """Each line of ``given`` its engine writes by a row of its map no run has checked (translation.md
    § 5): the row's map key, and its level or its choice — none for a key of one row — each once. Read
    from the lines of the writer input, each by its row as the map holds it, until the match records
    each line's row (plan § 4, checklist item 14e, step 5)."""
    m = definition.maps.get(given.formulation)
    if m is None:
        return []
    rows, groups = dict(m.rows()), {g.name: g for g in given.groups}
    lines: list[tuple[tuple[str, ...], str | None]] = []
    for table, held in (("conditions", given.conditions), ("sources", given.sources)):
        for c in held:
            level = documents.placed(groups[c.group].dimension, given.dimension)
            lines += [((table, c.kind, p), level) for p in c.values] or [((table, c.kind), level)]
    for group, props in given.materials.items():
        lines += [(("properties", p), documents.placed(groups[group].dimension, given.dimension)) for p in props]
    lines += [(("constants", name), None) for name in given.constants]
    lines += [(("meaning",), given.meaning.value), (("steps", "kind"), given.step.value)]
    n = given.numerics
    lines += [(("numerics", "element"), f"{n['element.family'].value}/{n['element.degree'].value}"),
              (("numerics", "solver", "kind"), n["solver.kind"].value)]
    lines += [(("numerics", "solver", "tolerance"), None)] if "solver.tolerance" in n else []
    out = []
    for key, at in lines:
        row = rows.get(key) if at is None else next(
            (rows[(*key, c)] for c in (at, f"{at.partition('/')[0]}/*", "*") if (*key, c) in rows), None)
        if row is not None and row.written and row.checked is None:
            out.append((".".join(key), at))
    return list(dict.fromkeys(out))


def _defaults(definition: Engine, formulation: str) -> dict[str, Any]:
    """Each default of the engine's: those every formulation of it has, then its map of
    ``formulation``'s (translation.md § 6.3)."""
    m = _map(definition, formulation)
    return {**definition.declared.defaults, **(m.defaults if m else {})}


def _convention(kind: str, defines: Any) -> str:
    """What a condition or source kind fixes in femkit's convention, in words: its quantity, the sign
    its value takes there and the normal it is taken along (the formulation's `defines`)."""
    return f"{kind}, {defines.quantity} = {'-' if defines.sign < 0 else ''}value" \
        + (", n outward" if defines.normal == "outward" else "") + " (femkit)"


def _translated(handle: str, q: Quantity, units: Units, engine_units: dict[str, str], row: form.Translation | None,
                said: str, fixes: str, engine: str) -> form.Value:
    """A condition's or a source's parameter, a material property or a constant, handed in the unit
    the engine takes it in, by the one rule (models.md § 9.1): the unit its engine's row says its
    keyword takes — in the engine's base units where the engine has no row for it, which its writer
    refuses by name — its origin naming the field, what it is in femkit's convention (``fixes``)
    and, where the engine has a row, the engine's translation of it."""
    if row is None:
        return form.Value(handle=handle, value=float(units.in_base(q, engine_units)), unit=units.si(q.dimension),
                          origin=f"{said}: {fixes}")
    try:
        value = float(units.convert(q, row.unit))
    except UnitError as exc:
        raise Refused(say("{origin}: femkit writes {engine}'s {keyword} in {unit}, and {why}", origin=Sentence.plain(said),
                          engine=engine, keyword=row.keyword, unit=row.unit, why=exc.sentence), code=UNSUPPORTED,
                      subject=handle) from None
    return form.Value(handle=handle, value=value, unit=row.unit,
                      origin=f"{said}: {fixes}; {row.keyword} = {'-' if row.sign < 0 else ''}value ({engine})")


def tables(definition: Engine, formulation: str, artifacts: Any) -> dict[str, Any]:
    """The fields of what a writer is handed that the engine's map fills, by their names in
    `form.Handed`: its defaults and where each one's line goes, the files a solve of ``formulation``
    writes, the rows of its map that write their lines, each with its section, and its input's
    sections, each with what it is written for (models.md § 9.1; translation.md § 6.4) — the one
    builder of them, for prep and for a parser's fixtures."""
    held = _defaults(definition, formulation)
    return {"defaults": defaults(definition, formulation), "writes": writes(definition, formulation, artifacts),
            "translation": translation(definition, formulation), "properties": properties(definition, formulation),
            "constant_rows": constants(definition, formulation), "meanings": meanings(definition, formulation),
            "steps": steps(definition, formulation), "elements": elements(definition, formulation),
            "default_rows": {name: form.Place(section=d.section, keyword=d.keyword) for name, d in held.items()},
            "sections": dict(definition.sections)}


def defaults(definition: Engine, formulation: str) -> dict[str, form.Value]:
    """Each parameter of the engine's input no field states, handed with the default its definition
    declares and why it holds (models.md §§ 6.1, 9.1)."""
    return {name: form.Value(handle=f"default:{name}", value=d.stated, unit="1", origin=f"the engine's default: {d.why}")
            for name, d in _defaults(definition, formulation).items()}


#: The code of a case femkit cannot write an element of in its engine's input — the element by its
#: handle, as what it is handed names it (models.md § 9.1).
UNSUPPORTED = "unsupported"


def writable(refused: dict[str, tuple[tuple[str, Sentence], ...]], engine: str) -> None:
    """Nothing, where no solve's form refuses an element; else prep refused before it writes
    anything, `Refused` · `unsupported`, in one refusal listing each element some solve's writer
    refused and why — each its own sentence, as the writer said it, values and all, one to a line
    (core.md § 12) — once however many solves it stands in — never an element dropped silently
    (models.md §§ 7, 9.1: "an input writer behind its engine's declared abilities is refused, never
    silent"). ``refused`` is each solve's refused elements, by the solve: each its handle and why."""
    held = list(dict.fromkeys(line for elements in refused.values() for line in elements))
    if held:
        head = say("femkit cannot write these for {engine}, so nothing of the study was written:", engine=engine)
        raise Refused(lines([head, *(say("{handle}: {why}", handle=h, why=why) for h, why in held)], "\n  - "),
                      code=UNSUPPORTED, subject=held[0][0])


# ------------------------------------------------------------------ the renderer and the check

@dataclass(frozen=True)
class Rendered:
    """One file of an input as femkit rendered it: its text, and every line the renderer wrote that
    the check finds in it."""

    text: str
    lines: tuple[str, ...]


def render(f: form.Form, given: form.Handed) -> dict[str, Rendered]:
    """Each file of the form as text, with femkit's list of what it rendered (models.md § 9.1)."""
    origins = {v.handle: v.origin for v in given.values()}
    out: dict[str, Rendered] = {}
    for name, file in f.files.items():
        lines: list[str] = []
        listed: list[str] = []
        for member in file.members:
            if isinstance(member, form.Block):
                lines += member.text.splitlines()
                continue
            if member.handles:         # the values its heading spells: their origins above it, as above a line
                said = f"{file.comment} {form.ORIGIN} " + f"; {form.ORIGIN} ".join(
                    origins.get(h, "nowhere") for h in member.handles)
                lines.append(said)
                listed.append(said)
            lines.append(member.heading)
            listed.append(member.heading)
            for entry in member.entries:
                if entry.handles:      # one comment, each value's origin in turn where the line spells several
                    said = f"{file.indent}{file.comment} {form.ORIGIN} " + f"; {form.ORIGIN} ".join(
                        origins.get(h, "nowhere") for h in entry.handles)
                    lines.append(said)
                    listed.append(said)
                lines.append(f"{file.indent}{entry.line}")
                listed.append(f"{file.indent}{entry.line}")
            if file.close is not None:
                lines.append(file.close)
            lines.append("")
        lines.append(f"{file.comment} {form.PARAMETERS[0]}")
        for r in form.rows(f):
            lines.append(f"{file.comment}   {parsing.asked(r)}")
        lines.append(f"{file.comment} {form.PARAMETERS[1]}")
        out[name] = Rendered(text="\n".join(lines) + "\n", lines=tuple(listed))
    return out


def check(given: form.Handed, f: form.Form, rendered: dict[str, Rendered], definition: Engine) -> None:
    """femkit's check of the rendered input (models.md § 9.1): raised, `Defect`, naming each miss."""
    problems: list[str] = []
    handles = {v.handle for v in given.values()}
    defaults = {v.handle for v in given.defaults.values()}      # handed for the writer to use where its input reads them
    spelled = {h for file in f.files.values() for m in file.members if isinstance(m, form.Section)
               for h in (*m.handles, *(h for e in m.entries for h in e.handles))}
    refused = {h for h, _ in f.refused}
    problems += [f"the writer left {h} unspelled and unrefused" for h in sorted(handles - defaults - spelled - refused)]
    problems += [f"an entry spells {h}, which femkit did not hand" for h in sorted(spelled - handles)]
    for name, r in rendered.items():
        held = set(r.text.splitlines())
        problems += [f"{name} lacks the line it was rendered with: {line!r}" for line in r.lines if line not in held]
    every = [line.strip() for r in rendered.values() for line in r.text.splitlines()]
    problems += [f"no entry spells {h}, which every input of the engine states"
                 for h in definition.declared.states if h not in spelled]
    for line in every:
        keyword = line.split("=", 1)[0].strip().lower()
        problems += [f"{line!r} states {k}, which no input of the engine states" for k in definition.declared.forbids
                     if keyword == k.lower()]
    may = set(definition.maps[given.formulation].writes if given.formulation in definition.maps else ())
    problems += [f"the form says the solve writes {t}, which the engine's definition does not declare"
                 for t in f.writes if t not in may]
    problems += [f"the form does not say the solve writes {t}, which the engine's definition declares a solve of "
                 f"{given.formulation} writes" for t in sorted(may - set(f.writes))]
    if problems:
        raise Defect("femkit's check of the input it rendered failed — femkit's defect: " + "; ".join(problems))
