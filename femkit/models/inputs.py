"""A solve's input (models.md § 9.1): what an engine's parser's write is handed, built by the
framework from a case; femkit's one renderer of the form it returns; and the check of the text
against femkit's own list of every line it rendered.

**What it is handed** (`handed`): every value of the case the formulation, the numerics and the
engine's statements name — the groups by name with their dimensions, each assigned group's material
properties taken at the case, each condition's parameters, the study's numerics, the formulation's
constants, the dimension's meaning, the engine's declared defaults, the file of each artifact type a
solve may write — each in the unit the engine takes it in, by the one rule of models.md § 9.1
(`_translated`): a value a row of the engine's translation table holds in the unit its row says its
keyword takes, any other in the engine's declared base units (`Units.in_base`); each with its
origin: the address of the field that states it and, where that field names a definition, the
definition's, and where the engine has a row for it, the engine's translation; or the engine's
default and why it holds. The coordinates' scaling is one converted value among them, from the
component's frame unit to the engine's length unit. Beside them, each row of the engine's
translation table, which its writer applies generically. The writer converts nothing and names no
origin.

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

import importlib
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from femkit.core.errors import Refused
from femkit.core.sentence import Sentence, lines, say
from femkit.core.units import Quantity, UnitError, Units
from femkit.engines import form, parsing
from femkit.models import cases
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


def handed(case: cases.Case, origins: Origins, formulation: Any, definition: Any, engine: str, units: Units,
           artifacts: Any, mesh: tuple[str, str], kept: dict[str, int] | None) -> form.Handed:
    """What the engine's parser's write is handed for ``case`` (models.md § 9.1), ``engine`` the
    engine whose environment's ``definition`` declares how its input is written: ``mesh``, the name
    its run reads its mesh by — its share's placed name — with the role of that share; each group it
    names with its dimension, as the component promises it, and whether the engine's mesh keeps it —
    ``kept`` the groups the conversion that makes that mesh hands the engine, none where every group
    is kept — so its writer refuses by name what is stated on one it does not (§ 9.1); each condition
    and each source the
    physics states; each assigned group's properties by their names in the property list, each in
    the unit the engine's row for it says — a property whose dataset is no single value refused by
    name, `unsupported`, never dropped; one the engine has no row for handed for its writer to
    refuse by name; the element's family and its degree, each; and the file of each artifact type a
    solve of the formulation may write, as ``artifacts`` — the artifact types — declare it."""
    eu = definition.inputs.units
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
    conditions = []
    for group, c in sorted(physics.conditions.items()):
        written = origins.physics.data.conditions[group]
        fixes = _convention(c.kind, formulation.conditions[c.kind].defines)
        vals = {param: _translated(f"condition:{group}:{param}", cases.quantity(held), units, eu,
                                   rows.get(c.kind, {}).get(param), _said(Address(physics_address.kind, physics_address.name, ("conditions", group, param)),
                                         (written.model_extra or {}).get(param)), fixes, engine)
                for param, held in (c.model_extra or {}).items()}
        conditions.append(form.Condition(group=group, kind=c.kind, values=vals))
        values_named.add(group)
    sources = []
    for name, s in sorted(physics.sources.items()):
        written = origins.physics.data.sources[name]
        fixes = _convention(s.kind, formulation.sources[s.kind].defines)
        vals = {param: _translated(f"source:{name}:{param}", cases.quantity(held), units, eu,
                                   rows.get(s.kind, {}).get(param), _said(Address(physics_address.kind, physics_address.name, ("sources", name, param)),
                                         (written.model_extra or {}).get(param)), fixes, engine)
                for param, held in (s.model_extra or {}).items()}
        sources.append(form.Condition(group=s.on, kind=s.kind, values=vals))
        values_named.add(s.on)
    materials: dict[str, dict[str, form.Value]] = {}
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
    groups = []
    for name in sorted(values_named):
        where = (Address(component_address.kind, component_address.name, ("groups", name)))
        groups.append(form.Group(name=name, dimension=int(Fraction(case.component.groups[name])),
                                 value=form.Value(handle=f"group:{name}", value=name, unit="1", origin=str(where)),
                                 kept=kept is None or name in kept))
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


def _row(t: Any) -> form.Translation:
    return form.Translation(keyword=t.keyword, sign=t.sign, unit=t.unit, section=t.section)


def _word(w: Any) -> form.Word:
    return form.Word(keyword=w.keyword, word=w.word, section=w.section)


def translation(definition: Any) -> dict[str, dict[str, form.Translation]]:
    """Each condition and source kind the engine takes, by its name: each parameter's keyword, sign
    and unit, as its definition's table declares them (`[inputs.conditions]`, `[inputs.sources]`;
    models.md § 9.1) — what its writer spells femkit's convention by."""
    return {kind: {param: _row(t) for param, t in held.items()}
            for table in (definition.inputs.conditions, definition.inputs.sources) for kind, held in table.items()}


def properties(definition: Any) -> dict[str, form.Translation]:
    """Each material property the engine takes, by its name in the property list: its keyword, sign
    and unit, as its definition's table declares them (`[inputs.properties]`; materials.md § 8) — the
    one home of the engine's name for it."""
    return {prop: _row(t) for prop, t in definition.inputs.properties.items()}


def constants(definition: Any) -> dict[str, form.Translation]:
    """Each constant of a formulation the engine takes, by its name there: its keyword, sign and
    unit, as its definition's table declares them (`[inputs.constants]`; models.md § 6.1)."""
    return {name: _row(t) for name, t in definition.inputs.constants.items()}


def meanings(definition: Any) -> dict[str, form.Word]:
    """Each dimension's meaning the engine takes: its keyword and its own word (`[inputs.meanings]`;
    models.md § 6.1)."""
    return {name: _word(w) for name, w in definition.inputs.meanings.items()}


def steps(definition: Any) -> dict[str, form.Word]:
    """Each step kind the engine takes: its keyword and its own word (`[inputs.steps]`)."""
    return {name: _word(w) for name, w in definition.inputs.steps.items()}


def elements(definition: Any) -> dict[str, dict[int, form.Word]]:
    """Each element family the engine writes, by each degree: its keyword and its own word
    (`[inputs.elements]`)."""
    return {family: {degree: _word(w) for degree, w in held.items()}
            for family, held in definition.inputs.elements.items()}


def writes(definition: Any, formulation: str, artifacts: Any) -> dict[str, form.Value]:
    """The file of each artifact type the engine's definition says a solve of ``formulation`` may
    write, by its type, as ``artifacts`` declare it — the one home of its path (workflow.md § 2.2) —
    which its writer names its outputs by (models.md § 9.1)."""
    out = {}
    for t in definition.inputs.writes.get(formulation, ()):
        if t not in artifacts:
            raise Defect(f"the engine's definition says a solve of {formulation} may write {t}, which no artifact "
                         "type declares — femkit's defect")
        out[t] = form.Value(handle=f"writes:{t}", value=artifacts[t].file, unit="1",
                            origin=f"the file of {t}, {artifacts[t].file}, as artifacts.toml declares it")
    return out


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


def tables(definition: Any, formulation: str, artifacts: Any) -> dict[str, Any]:
    """The fields of what a writer is handed that the engine's definition fills, by their names in
    `form.Handed`: its defaults and where each one's line goes, the files a solve of ``formulation``
    may write, its translation's tables, each row with its section, and its input's sections with
    their levels (models.md § 9.1; translation.md § 6.4) — the one builder of them, for prep and for a
    parser's fixtures."""
    return {"defaults": defaults(definition), "writes": writes(definition, formulation, artifacts),
            "translation": translation(definition), "properties": properties(definition),
            "constant_rows": constants(definition), "meanings": meanings(definition), "steps": steps(definition),
            "elements": elements(definition),
            "default_rows": {name: form.Place(section=d.section, keyword=d.keyword)
                             for name, d in definition.inputs.defaults.items()},
            "sections": dict(definition.inputs.sections)}


def defaults(definition: Any) -> dict[str, form.Value]:
    """Each parameter of the engine's input no field states, handed with the default its definition
    declares and why it holds (models.md §§ 6.1, 9.1)."""
    return {name: form.Value(handle=f"default:{name}", value=d.value, unit="1", origin=f"the engine's default: {d.why}")
            for name, d in definition.inputs.defaults.items()}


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


def check(given: form.Handed, f: form.Form, rendered: dict[str, Rendered], definition: Any) -> None:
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
                 for h in definition.inputs.states if h not in spelled]
    for line in every:
        keyword = line.split("=", 1)[0].strip().lower()
        problems += [f"{line!r} states {k}, which no input of the engine states" for k in definition.inputs.forbids
                     if keyword == k.lower()]
    may = set(definition.inputs.writes.get(given.formulation, ()))
    problems += [f"the form says the solve writes {t}, which the engine's definition does not declare"
                 for t in f.writes if t not in may]
    problems += [f"the form does not say the solve writes {t}, which the engine's definition declares a solve of "
                 f"{given.formulation} writes" for t in sorted(may - set(f.writes))]
    if problems:
        raise Defect("femkit's check of the input it rendered failed — femkit's defect: " + "; ".join(problems))


def parser(definition: Any):
    """The engine's parser module, by the path its definition names (models.md § 9.1)."""
    path = definition.parser.path
    return importlib.import_module("femkit.engines." + path[:-3].replace("/", "."))

