"""A mesh recipe, `mesh/<name>.toml` (mesh.md § 1), and its check.

A recipe is the mesh's engine-neutral description (mesh.md § 1): the mesh's size over the
whole geometry and on named groups, how fast elements grow away from a group, and the geometry
order; each engine's route realises it its own way when the study is solved. Beside them, a table
named after a mesher holds that mesher's own options, by its own names (`ToolOptions`): its mesh
stage is handed its own table alone, as written, and no other mesher's. It names groups only, so it
serves every component that promises them; whether the component a study pairs it with does is the
study's check. Each value is written in the one quantity form (core.md § 11): a size a length,
`{value, unit}`, or a definition's name; a growth a plain number.

The check of a recipe alone (models.md § 11.1) finds, each at its key (core.md § 10), every
value read by the check frame (`Checking.measure`, projects.md § 6):
- `bad-quantity`: a value that does not read (core.md § 11) — a text saying the table to write, a
  name the project does not define; none for a definition whose value is not at hand, whose own
  finding says why (models.md § 3);
- `wrong-dimension`: a size that is no length, or a growth that is no plain number;
- `growth-required`: sizes on groups with no `growth`;
- `out-of-range`: a size, or a size on a group, not above 0; a growth not above 0;
- `no-such-tool`: a table named after no mesher that takes its own options — those that do, by
  the meshers' declarations, its choices, with the recipe's own keys (`checking.tool_tables`).

These are every rule a recipe's values follow: the mesh stage that reads them checks only the
shape of the document femkit hands it (mesh.md §§ 1, 2). femkit reads no name and no value in a
mesher's own table: the mesher is the judge of them.
"""

from __future__ import annotations

from typing import Iterator, Literal

from pydantic import Field

from femkit.core.issues import Issue
from femkit.core.schema import LENGTH, DeclaredKey, Measured, as_quantity, as_reference
from femkit.core.sentence import say
from femkit.core.units import Quantity
from femkit.definitions.meshers import MesherDefinition, Order
from femkit.programs import documents
from femkit.projects.checking import Checking, Registration, tool_keys, tool_tables
from femkit.projects.door import ProjectPart
from femkit.projects.schemas import VERSION, PartFile, ToolOptions

KEY = "geometry.recipe"   # the key the layout names this schema by (projects.md § 4)

PLAIN = ()                          # a plain number's dimension


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
CURVED_SECTION = "3-write-each-part.md#curved-surfaces-and-what-order-does-in-each-solver"


class Recipe(PartFile, ToolOptions):
    """`mesh/<name>.toml`: one mesh recipe, the mesh's engine-neutral description on named groups,
    and, beside it, a table named after a mesher of that mesher's own options (mesh.md § 1)."""

    OPTIONS_ROW = ("<mesher>", "a mesher's own options, under the mesher's name, by its own names, handed to "
                               "that mesher alone as you write them")

    schema_: Literal[3] = Field(alias="schema", description=VERSION,
                                json_schema_extra={"doc": "models.md § 2"})
    size: Measured = as_quantity("the largest element size anywhere: a length above 0", "length")
    order: Order = Field(description="the geometry order: 2 bends elements to follow a curved surface",
                         json_schema_extra={"manual": CURVED_SECTION})
    growth: Measured | None = as_quantity("how fast the size grows away from a group of `sizes`, per unit of "
                                          "distance: above 0; needed with `sizes`",
                                          "constant", default=None)
    sizes: dict[str, Measured] = as_reference("a finer size on and near named groups, keyed by the group: each a "
                                              "length above 0",
                                              {"key": "group"}, extra={"quantity": "length"}, default_factory=dict)


def meshers(c: Checking) -> dict[str, str]:
    """Each mesher that takes its own options from a recipe, with the help of its table (mesh.md
    § 1): the tool of each stage kind femkit hands the recipe (`documents.RECIPE`), whose declaration
    states its `options`."""
    return {name: d.options for kind in c.stages.values() if documents.RECIPE in kind.documents
            for name, d in c.tools.get(kind.tool, {}).items() if isinstance(d, MesherDefinition) and d.options}


def _stated(c: Checking, text: str) -> list[DeclaredKey]:
    """The keys a recipe may hold that the meshers' declarations state, not its schema (core.md § 2;
    web.md § 8.3): a table named after each mesher that takes its own options, with its help."""
    return tool_keys(meshers(c))


def check(c: Checking, part: ProjectPart) -> Iterator[Issue]:
    """The findings on a recipe alone (module docstring), from the check frame's unit table and
    the project's definitions resolved (projects.md § 6)."""
    recipe: Recipe = part.data
    yield from tool_tables(c, part, meshers(c), "mesher")
    length, plain = "a length", "a plain number"
    for keys, value in ((("size",), recipe.size), *((("sizes", g), v) for g, v in recipe.sizes.items())):
        size, found = c.measure(part, keys, value, LENGTH, length)
        yield from found
        if size is not None and size.value <= 0:
            yield c.issue(part, *keys, code="out-of-range", sentence=say("a size must be above 0, not {size}",
                                                                         size=shown(size, c)))
    if recipe.growth is None and recipe.sizes:
        yield c.issue(part, "growth", code="growth-required",
                      sentence=say("sizes on groups need a {growth}: how fast the size grows away from them",
                                   growth="growth"))
    if recipe.growth is not None:
        growth, found = c.measure(part, ("growth",), recipe.growth, PLAIN, plain, definitions=False)
        yield from found
        if growth is not None and growth.value <= 0:
            yield c.issue(part, "growth", code="out-of-range", sentence=say("the growth must be above 0, not {growth}",
                                                                            growth=shown(growth, c)))


def shown(value: Quantity, c: Checking) -> str:
    """A value read, as a person reads it, by the core's one formatter (`Units.shown`): a recipe
    serves every study, so in its canonical unit, exactly — `0 m`, `-0.02 m`, `1.5`."""
    return c.units.shown(value)


REGISTERS = Registration(schemas={KEY: Recipe}, checks={KEY: check}, keys={KEY: _stated})
