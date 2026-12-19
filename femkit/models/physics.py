"""A physics, `physics/<p>.toml` (models.md § 3): a formulation family, what each dimension
means for it, and the conditions and sources on named groups — the `models.physics` part schema
and its check. A condition's and a source's parameters are the keys its kind lists in the
formulation (models.md § 4.3), so their help is the formulation's: `keys` states them.

Its findings, each at the physics' key (what a study's pairing with a component finds at its keys
is the study's check, `study.py`):
- `no-such-formulation` (error), at `formulation`: choices, the declared families;
- `no-such-dimension` (error), at `meaning.<d>`: a dimension the formulation states no meaning for —
  those it does, its choices;
- `no-such-meaning` (error), at `meaning.<d>`: choices, the formulation's meanings for it;
- `no-such-kind` (error), at `<conditions|sources>.<name>.kind`: choices, the formulation's kinds;
- `unknown-parameter` (error), at the parameter: one its kind does not list;
- `missing-parameter` (error), at the parameter: one its kind lists that is not stated;
- `bad-quantity`, `wrong-dimension` (error), at the parameter: its value does not read — a text
  that names no definition, the table to write where it reads as one — or is not in its unit's
  dimension (core.md § 11);
- and each name it cites that names no part (`parts.cited`).

Which conditions fix the unknown itself (`fixes`), and which bodies a physics holds — such a condition
standing on a body — are derived here once (`held`, models.md § 4.3); a group's level as a file writes its dimension
(`level`), none for one the frame holds no group of; and a group as a message calls it, in words
(`called`, the stage programs' documents module's, translation.md § 4).
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any, Iterator, Mapping

from pydantic import Field

from femkit.core import view
from femkit.core.issues import Issue
from femkit.core.schema import DeclaredKey, as_reference, closest, help_text, written_keys
from femkit.core.sentence import Sentence, say
from femkit.definitions.formulations import FormulationDefinition, KindSpec
from femkit.engines.stages import documents
from femkit.models.parts import Parameterized, cited
from femkit.projects.checking import Checking, Registration
from femkit.projects.door import ProjectPart
from femkit.projects.schemas import PartFile


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
PHYSICS_SECTION = "3-write-each-part.md#the-physics--physicsnametoml"


class PhysicsCondition(Parameterized):
    """The condition on one group: its kind, one its formulation allows, and the parameters that
    kind lists (models.md § 3)."""

    kind: str = Field(description="which condition holds on the group",
                      json_schema_extra={"manual": PHYSICS_SECTION})


class PhysicsSource(Parameterized):
    """One source: its kind, one its formulation allows, the group it acts in or on, and the
    parameters that kind lists (models.md § 3)."""

    kind: str = Field(description="which source it is")
    on: str = as_reference("the group it acts in or on, by name", "group")


class Physics(PartFile):
    """`physics/<p>.toml`: the physics stated on named groups, never on a component, so it serves
    every component whose contract promises the groups it names (models.md § 3)."""

    formulation: str = Field(description="which equations it states",
                             json_schema_extra={"doc": "models.md § 4", "manual": PHYSICS_SECTION})
    meaning: dict[str, str] = Field(default_factory=dict, description="what each dimension of a component means for "
                                    "it, keyed by the dimension",
                                    json_schema_extra={"doc": "models.md § 3", "manual": PHYSICS_SECTION})
    conditions: dict[str, PhysicsCondition] = as_reference(
        "the condition on each group that has one, keyed by its group", {"key": "group"}, default_factory=dict,
        extra={"manual": PHYSICS_SECTION})
    sources: dict[str, PhysicsSource] = Field(default_factory=dict, description="each source, by name: its kind, its group "
                                                                         "and its parameters")


#: The tables whose entries are of a formulation's kinds, its table of the same name: each with what
#: one entry is called, and its model.
TABLES: dict[str, tuple[str, type[Parameterized]]] = {"conditions": ("condition", PhysicsCondition),
                                                      "sources": ("source", PhysicsSource)}


def kinds(f: FormulationDefinition, table: str) -> dict[str, KindSpec]:
    """The formulation's kinds for one of `TABLES`: its condition kinds, or its source kinds."""
    return getattr(f, table)


def fixes(kind: str, f: FormulationDefinition) -> bool:
    """Whether a condition of ``kind`` fixes the unknown of ``f`` itself: its `defines` names the
    unknown's symbol as its quantity (models.md § 4.3). Read from the formulation's declaration alone:
    the one reading of which groups fix the unknown, which the bodies a physics holds (`held`) and the
    solve's groups check take (geometry.md § 7.1, item 4)."""
    declared = f.conditions.get(kind)
    return declared is not None and declared.defines.quantity == f.unknown.symbol


def held(conditions: Mapping[str, Any], f: FormulationDefinition, groups: Mapping[str, Any],
         frame: Any) -> list[str]:
    """The bodies a physics holds (models.md § 4.3; materials.md § 6), in the order its conditions
    name them: each group of ``conditions`` — a physics' conditions by their groups, as its file or a
    case holds them — whose kind fixes the unknown itself (`fixes`), and which is a body: a group of
    ``groups``, each with its dimension, of the dimension of ``frame``. None where the frame's
    dimension is not known. Read from the formulation's declaration alone: the one answer the
    material findings, the cases and the writer input take."""
    if frame is None:
        return []
    return [group for group, c in conditions.items()
            if fixes(c.kind, f) and group in groups and level(groups[group], frame) == documents.BODY]


def whole(dimension: Any) -> int:
    """A dimension as a file or a case writes it, `2` or `"2"`, as a whole number."""
    return int(Fraction(str(dimension)))


def level(dimension: Any, frame: Any) -> str | None:
    """The level of a group of ``dimension``, as a file or a case writes it, in a frame of ``frame``'s
    dimension (`documents.placed`): none for a dimension the frame holds no group of, which the
    component's own finding names (`impossible-dimension`, geometry.md § 3)."""
    return documents.placed(whole(dimension), whole(frame))


def called(dimension: Any, frame: Any) -> Sentence:
    """A group of ``dimension`` in a frame of ``frame``'s, as a message calls it, in words
    (`documents.called`, translation.md § 4)."""
    return Sentence.plain(documents.called(whole(dimension), whole(frame)))


def standing(kind: KindSpec, frame: Any) -> list[Sentence]:
    """Where ``kind`` stands in a frame of ``frame``'s dimension, each level it declares as a message
    calls a group of it there (`called`): `a face`, `a body`; a level the frame has no group of left
    out."""
    f = whole(frame)
    dimensions = (documents.dimension_of(at, f) for at in kind.levels)
    return list(dict.fromkeys(called(d, f) for d in dimensions if d is not None))


def keys(formulations: Mapping[str, FormulationDefinition], text: str) -> list[DeclaredKey]:
    """The keys a physics' text holds that a declaration states, not its schema (core.md § 2; web.md
    § 8.3): `formulation`, one of the declared families; and, for the formulation the text names,
    each condition's and source's `kind`, one of its formulation's kinds, and each parameter its
    kind lists, as the formulation states it — the page's help of a key linking its field's own
    place in the manual, where it has one (`view.explained`). A kind is read from the text as it
    writes it — set, or shown commented out — so an entry shown as an example has its keys too; an
    entry whose kind the text does not write, or writes as none of the formulation's, holds each
    parameter every kind listing it agrees on, if they do."""
    written = written_keys(text)
    field = Physics.model_fields["formulation"]
    out = [DeclaredKey(("formulation",), field.description, values=tuple(formulations), required=field.is_required(),
                       manual=view.explained(field))]
    named = written.get(("formulation",))
    f = formulations.get(named) if isinstance(named, str) else None
    if f is None:
        return out
    for table, entry in sorted({p[:2] for p in written if len(p) > 1 and p[0] in TABLES}):
        allowed, model = kinds(f, table), TABLES[table][1]
        kind = model.model_fields["kind"]
        out.append(DeclaredKey((table, entry, "kind"), kind.description, values=tuple(allowed),
                               required=kind.is_required(), manual=view.explained(kind)))
        written_kind = written.get((table, entry, "kind"))
        specs = [allowed[written_kind]] if isinstance(written_kind, str) and written_kind in allowed \
            else list(allowed.values())
        listed: dict[str, set[tuple[str, str]]] = {}
        for spec in specs:
            for name, parameter in spec.parameters.items():
                listed.setdefault(name, set()).add((parameter.description, parameter.unit))
        out += [DeclaredKey((table, entry, name), sentence, units=(unit,), required=True)
                for name, agreed in listed.items() if len(agreed) == 1 for sentence, unit in agreed]
    return out


def _stated(c: Checking, text: str) -> list[DeclaredKey]:
    """The keys the formulations state beside a physics' schema (`keys`), as the frame hands them."""
    return keys(c.formulations, text)


def check(c: Checking, part: ProjectPart) -> Iterator[Issue]:
    """The physics' own rules and its formulation's (models.md §§ 3–4)."""
    data: Physics = part.data
    yield from cited(c, part)
    f = c.formulations.get(data.formulation)
    if f is None:
        yield c.issue(part, "formulation", code="no-such-formulation",
                      choices=closest(data.formulation, sorted(c.formulations)),
                      sentence=say("{formulation} is not a formulation femkit has", formulation=data.formulation))
        return
    for dimension, meaning in data.meaning.items():
        if dimension not in f.meanings:
            yield c.issue(part, "meaning", dimension, code="no-such-dimension",
                          choices=closest(dimension, sorted(f.meanings)),
                          sentence=say("{formulation} states what {dimensions} dimensions mean, not {dimension}",
                                       formulation=data.formulation, dimensions=sorted(f.meanings), dimension=dimension))
        elif meaning not in f.meanings[dimension]:
            yield c.issue(part, "meaning", dimension, code="no-such-meaning",
                          choices=closest(meaning, f.meanings[dimension]),
                          sentence=say("{meaning} is not what {frame} can mean for {formulation}", meaning=meaning,
                                       frame=Sentence.plain(f"{dimension}-D"), formulation=data.formulation))
    for table, (noun, _) in TABLES.items():
        allowed = kinds(f, table)
        for name, entry in getattr(data, table).items():
            yield from _entry(c, part, (table, name), noun, entry, allowed, data.formulation)


def _entry(c: Checking, part: ProjectPart, at: tuple[str, str], noun: str, entry: Parameterized,
           allowed: dict[str, KindSpec], formulation: str) -> Iterator[Issue]:
    """One condition or source: its kind, one the formulation allows, and the parameters it lists."""
    spec = allowed.get(entry.kind)
    if spec is None:
        yield c.issue(part, *at, "kind", code="no-such-kind", choices=closest(entry.kind, allowed),
                      sentence=say("{kind} is no {noun} kind of {formulation}", kind=entry.kind, noun=say(noun),
                                   formulation=formulation))
        return
    for key in sorted(set(entry.parameters) - set(spec.parameters)):
        yield c.issue(part, *at, key, code="unknown-parameter",
                      sentence=say("a {kind} {noun} takes {parameters}, not {key}", kind=entry.kind, noun=say(noun),
                                   parameters=sorted(spec.parameters) or say("no parameter"), key=key))
    for key, parameter in spec.parameters.items():
        given: Any = entry.parameters.get(key)
        if given is None:
            yield c.issue(part, *at, key, code="missing-parameter",
                          sentence=say("the {kind} {noun} {name} has no {key}: {help}", kind=entry.kind,
                                       noun=say(noun), name=at[1], key=key,
                                       help=Sentence.plain(help_text(parameter.description, unit=parameter.unit))))
            continue
        yield from c.measure(part, (*at, key), given, c.units.unit(parameter.unit).dimension,
                             f"in the dimension of {parameter.unit}", unit=parameter.unit)[1]


KEY = "models.physics"   # the key the layout names this schema by (projects.md § 4)
REGISTERS = Registration(schemas={KEY: Physics}, checks={KEY: check}, keys={KEY: _stated})
