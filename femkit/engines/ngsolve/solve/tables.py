"""The layout of the case's tables, `tables.toml` (models.md § 9.1; translation.md § 6.4): its
schema number, its sections — the closed list, each at the level it lies at — the keys femkit's
library reads in each, where each section's table lies, and how the tables spell a value. Its one
home: NGSolve's parser's `write` places each section and spells each value by it, at prep, in
femkit's own process; femkit's library and main loop find each section by it, in a run.

    [case]                                       the case: the schema, the mesh's file, the dimension,
                                                 the coordinates' scaling, the steps in the order to
                                                 solve them, and the file the solve exports to
    [constants]                                  the case: each constant the physics take, by its name
    [steps.<step>]                               a step: its kind, its physics and the steps it takes from
    [steps.<step>.numerics]                      a step: its element, its order and its solver
    [steps.<step>.<physics>]                     a physics: its formulation, its unknown's name, and the
                                                 meaning of its dimension
    [steps.<step>.<physics>.<section>.<group>]   a group: each value applied on it, in the section that
                                                 names how femkit's library applies it — `fixed`
                                                 (`fixed`, and `space` holds the face), `flux`
                                                 (`fluxes`), `source` (`sources`), `coefficient`
                                                 (`coefficient`, each property by its name), or
                                                 `natural`, which no function takes and holds no key

So a physics is never named as a key or a section of its step: `kind`, `physics`, `takes_from`,
`numerics` (`taken`).

Standard library only, and no import of femkit's but the message renderer, `sentence`, by which it
says a section the tables lack: it lies beside the main loop in a run, imported as `tables`, with
`sentence` beside it, and femkit's own process imports it as `femkit.engines.ngsolve.solve.tables`
(framework.md § 1). It imports no solver library.
"""

from __future__ import annotations

import json
import math
import re

try:                                     # femkit's own process
    from femkit.core.sentence import say
except ImportError:                      # in a run: beside it
    from sentence import say

#: The tables' schema number, which `[case]` states and femkit's library checks.
SCHEMA = 1

#: The levels a section lies at (translation.md § 6.4).
LEVELS = ("case", "step", "physics", "group")

#: The sections, the closed list, each with its level, in the order the tables hold them.
CASE, CONSTANTS, STEP, NUMERICS, PHYSICS = "case", "constants", "step", "numerics", "physics"
FIXED, FLUX, SOURCE, COEFFICIENT, NATURAL = "fixed", "flux", "source", "coefficient", "natural"
SECTIONS = {CASE: "case", CONSTANTS: "case", STEP: "step", NUMERICS: "step", PHYSICS: "physics",
            FIXED: "group", FLUX: "group", SOURCE: "group", COEFFICIENT: "group", NATURAL: "group"}

#: The table that holds each step's sections, by the step's name.
STEPS = "steps"

#: The keys femkit's library and main loop read, by section. A `coefficient` section's keys are the
#: properties, by their names in the property list, and `[constants]`' the constants, by the
#: formulation's names; `natural` holds none.
SCHEMA_KEY, MESH, DIMENSION, SCALING, ORDER, EXPORT = "schema", "mesh", "dimension", "scaling", "steps", "export"
KIND, PHYSICS_KEY, TAKES_FROM = "kind", "physics", "takes_from"
FORMULATION, UNKNOWN, MEANING = "formulation", "unknown", "meaning"
ELEMENT, DEGREE, SOLVER = "element", "order", "solver"
VALUE = "value"
KEYS = {CASE: (SCHEMA_KEY, MESH, DIMENSION, SCALING, ORDER, EXPORT), STEP: (KIND, PHYSICS_KEY, TAKES_FROM),
        NUMERICS: (ELEMENT, DEGREE, SOLVER), PHYSICS: (FORMULATION, UNKNOWN, MEANING), FIXED: (VALUE,), FLUX: (VALUE,),
        SOURCE: (VALUE,), NATURAL: ()}

#: What a physics is never named, since its step's table holds them.
taken = frozenset({*KEYS[STEP], NUMERICS})

#: A key TOML writes bare.
BARE = re.compile(r"[A-Za-z0-9_-]+")


def path(section: str, step: str | None = None, physics: str | None = None, group: str | None = None
         ) -> tuple[str, ...]:
    """Where ``section``'s table lies, at its level: the names of the tables down to it. Refused, a
    ValueError: a section of no level, or one its level's names do not reach."""
    level = SECTIONS.get(section)
    if level is None:
        raise ValueError(f"{section!r} is no section of the tables (they are: {', '.join(SECTIONS)})")
    needs = {"case": (), "step": (step,), "physics": (step, physics), "group": (step, physics, group)}[level]
    if any(n is None for n in needs):
        raise ValueError(f"the section {section!r} lies at a {level}: name its "
                         + ", ".join(w for w, n in zip(("step", "physics", "group"), needs) if n is None))
    if level == "case":
        return (section,)
    if section == STEP:
        return (STEPS, step)
    if section == PHYSICS:
        return (STEPS, step, physics)
    if level == "step":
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
    if SECTIONS.get(section) != "group":
        raise ValueError(f"{section!r} is no section of a group")
    return _at(case, path(PHYSICS, step, physics) + (section,)) or {}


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
