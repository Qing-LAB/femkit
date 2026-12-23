"""The layout of the case's tables, `tables.toml` (translation.md § 12.1), a module of femkit's one
program package: its schema number, its sections — the closed list, each with what it is written
for — the keys an engine's library and the main loop read in each, where each section's table lies,
and how the tables spell a value. Its one home: an engine's parser's `write` places each section
and spells each value by it, at prep, in femkit's own process; the main loop and the engine's
library find each section by it, in a run.

    [case]                                       the case: the schema, the mesh's file, the mesh
                                                 report's file, the dimension, the coordinates'
                                                 scaling, the geometry order of the mesh, the
                                                 geometry's shapes' file where the route gives them,
                                                 the steps in the order to solve them, the file
                                                 the solve exports to, and, for a loop the engine
                                                 runs, its sets in their order
    [constants]                                  the case: each constant the physics take, by its name
    [steps.<step>]                               a step: its kind, its physics and the steps it takes from
    [steps.<step>.numerics]                      a step: its element, its order and its solver
    [steps.<step>.<physics>]                     a physics: its formulation, its unknown's name, and the
                                                 meaning of its dimension
    [steps.<step>.<physics>.<section>.<group>]   a group: each value applied on it, in the section that
                                                 names how the engine's library applies it — `fixed`,
                                                 `flux`, `source`, `coefficient` (each property by its
                                                 name), or `natural`, which no function takes and holds
                                                 no key
    [options.<call>]                             the case: your own options for one call of the engine's
                                                 library, by the call's name, each handed to it as a
                                                 keyword argument as written, after femkit's own
    [sets.<set>.<heading>]                       a loop the engine runs: each set's entries that differ
                                                 from the first set's, under the heading of their own
                                                 table below the set's name; `[case] sets` names the
                                                 sets in their order

So a physics is never named as a key or a section of its step: `kind`, `physics`, `takes_from`,
`numerics` (`taken`).

What each section is written for is a word of the one closed list the form of an engine's input
holds (`form.WRITTEN_FOR`, translation.md § 6.4), read there.

Standard library only, and no import of femkit's but the message renderer, `sentence`, by which it
says a section the tables lack, and the form, `form`, whose words of what a section is written for
it reads: it travels with the main loop in a run, and the main loop and femkit's own process import
it by one name, `femkit.programs.engines.program.tables` (framework.md §§ 1, 1.1). It imports no solver
library.
"""

from __future__ import annotations

import json
import math
import re

from femkit.core.sentence import say
from femkit.programs.engines import form

#: The tables' schema number, which `[case]` states and the engine's library checks.
SCHEMA = 2

#: The sections, the closed list, each with what it is written for, in the order the tables hold
#: them (translation.md §§ 6.4, 12.1): the one home of an engine's sections whose input is a program.
CASE, CONSTANTS, STEP, NUMERICS, PHYSICS = "case", "constants", "step", "numerics", "physics"
FIXED, FLUX, SOURCE, COEFFICIENT, NATURAL = "fixed", "flux", "source", "coefficient", "natural"
SECTIONS = {CASE: form.CASE, CONSTANTS: form.CASE, STEP: form.STEP, NUMERICS: form.STEP, PHYSICS: form.PHYSICS,
            FIXED: form.GROUP, FLUX: form.GROUP, SOURCE: form.GROUP, COEFFICIENT: form.GROUP, NATURAL: form.GROUP}

#: The table that holds each step's sections, by the step's name.
STEPS = "steps"

#: The keys the engine's library and the main loop read, by section. A `coefficient` section's keys
#: are the properties, by their names in the property list, and `[constants]`' the constants, by the
#: formulation's names; `natural` holds none. `[case]`'s shapes stand where the route gives them
#: (translation.md § 12.1).
SCHEMA_KEY, MESH, REPORT, DIMENSION, SCALING, GEOMETRY_ORDER, SHAPES, STEPS_KEY, EXPORT, SETS_KEY = (
    "schema", "mesh", "report", "dimension", "scaling", "order", "shapes", "steps", "export", "sets")
KIND, PHYSICS_KEY, TAKES_FROM = "kind", "physics", "takes_from"
FORMULATION, UNKNOWN, MEANING = "formulation", "unknown", "meaning"
ELEMENT, DEGREE, SOLVER = "element", "order", "solver"
VALUE = "value"
KEYS = {CASE: (SCHEMA_KEY, MESH, REPORT, DIMENSION, SCALING, GEOMETRY_ORDER, SHAPES, STEPS_KEY, EXPORT, SETS_KEY),
        STEP: (KIND, PHYSICS_KEY, TAKES_FROM),
        NUMERICS: (ELEMENT, DEGREE, SOLVER), PHYSICS: (FORMULATION, UNKNOWN, MEANING), FIXED: (VALUE,), FLUX: (VALUE,),
        SOURCE: (VALUE,), NATURAL: ()}

#: What a physics is never named, since its step's table holds them.
taken = frozenset({*KEYS[STEP], NUMERICS})

#: The table of your own options, a table for each call of the engine's library by the call's name
#: (translation.md § 12.1): beside the sections, never one of them, since no row of a map writes in it.
OPTIONS = "options"

#: The table of a loop the engine runs, a table for each set by the set's name, each holding the set's
#: entries that differ from the first set's, each under its own table's heading (translation.md § 12.1).
SETS = "sets"

#: A key TOML writes bare.
BARE = re.compile(r"[A-Za-z0-9_-]+")


def path(section: str, step: str | None = None, physics: str | None = None, group: str | None = None
         ) -> tuple[str, ...]:
    """Where ``section``'s table lies, by what it is written for: the names of the tables down to it.
    Refused, a ValueError: a section the tables do not hold, or one the names given do not reach."""
    written = SECTIONS.get(section)
    if written is None:
        raise ValueError(f"{section!r} is no section of the tables (they are: {', '.join(SECTIONS)})")
    needs = {form.CASE: (), form.STEP: (step,), form.PHYSICS: (step, physics),
             form.GROUP: (step, physics, group)}[written]
    if any(n is None for n in needs):
        raise ValueError(f"the section {section!r} is written for each {written}: name its "
                         + ", ".join(w for w, n in zip((form.STEP, form.PHYSICS, form.GROUP), needs) if n is None))
    if written == form.CASE:
        return (section,)
    if section == STEP:
        return (STEPS, step)
    if section == PHYSICS:
        return (STEPS, step, physics)
    if written == form.STEP:
        return (STEPS, step, section)
    return (STEPS, step, physics, section, group)


def heading(section: str, step: str | None = None, physics: str | None = None, group: str | None = None) -> str:
    """The heading of ``section``'s table as the tables write it, each name as `named` writes it:
    `steps.potential.electrostatics.fixed.right`. The section of a value's `used` key (models.md
    § 9.1)."""
    return ".".join(named(name) for name in path(section, step, physics, group))


def named(name: str) -> str:
    """A key, or a table's name in a heading, as the tables write it: bare where TOML takes it so,
    quoted otherwise."""
    return name if BARE.fullmatch(name) else spell(name)


def table(case: dict, section: str, step: str | None = None, physics: str | None = None) -> dict:
    """``section``'s table in the tables ``case``, a section of the case, a step or a physics.
    Refused, a LookupError naming its heading: a section the tables lack."""
    held = _at(case, path(section, step, physics))
    if held is None:
        raise LookupError(say("the tables have no section {section}", section=f"[{heading(section, step, physics)}]"))
    return held


def groups(case: dict, section: str, step: str, physics: str) -> dict[str, dict]:
    """Each group's table of the group section ``section`` of ``physics`` in ``step``, by the
    group's name; none where the tables hold no such section."""
    if SECTIONS.get(section) != form.GROUP:
        raise ValueError(f"{section!r} is no section of a group")
    return _at(case, path(PHYSICS, step, physics) + (section,)) or {}


def options_heading(call: str) -> str:
    """The heading of your own options for ``call`` as the tables write it, `options.inverse`: the
    section of each one's `used` key (models.md § 9.1)."""
    return ".".join(named(name) for name in (OPTIONS, call))


def options(case: dict, call: str) -> dict:
    """Your own options for ``call`` in the tables ``case``, each by its name, as written; none where
    the tables hold none."""
    return _at(case, (OPTIONS, call)) or {}


def set_heading(name: str, heading_: str) -> str:
    """The heading of a table at the set ``name`` of a loop the engine runs, its own heading
    ``heading_`` below the set's name, as the tables write it: `sets.bias-2V.steps.potential.…`."""
    return ".".join((named(SETS), named(name), heading_))


def at_set(case: dict, name: str) -> dict:
    """The tables ``case`` at the set ``name`` of a loop the engine runs, one `[case] sets` names
    (translation.md §§ 12.1, 12.2): the set's own table laid over the tables as read, table by table,
    each of its values in the place of the one it differs from; the sets' table left out."""
    return _laid({k: v for k, v in case.items() if k != SETS}, _at(case, (SETS, name)) or {})


def _laid(under: dict, over: dict) -> dict:
    """``over`` laid over ``under``, table by table: each value of ``over`` in its place."""
    out = dict(under)
    for key, value in over.items():
        out[key] = _laid(out[key], value) if isinstance(value, dict) and isinstance(out.get(key), dict) else value
    return out


def _at(case: dict, names: tuple[str, ...]) -> dict | None:
    held = case
    for name in names:
        held = held.get(name) if isinstance(held, dict) else None
    return held if isinstance(held, dict) else None


def spell(value) -> str:
    """``value`` as the tables spell it, in TOML: a truth `true` or `false`; a whole number as
    written; a number as Python writes it back exactly; a text quoted, its escapes TOML's; a list
    and a table inline. The one speller of a value of the tables, what was asked and what was
    used alike (models.md § 9.1)."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return repr(value) if math.isfinite(value) else {"inf": "inf", "-inf": "-inf"}.get(repr(value), "nan")
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(spell(v) for v in value) + "]"
    if isinstance(value, dict):
        return "{ " + ", ".join(f"{named(k)} = {spell(v)}" for k, v in value.items()) + " }" \
            if value else "{}"
    raise TypeError(f"the tables spell no {type(value).__name__}: {value!r}")
