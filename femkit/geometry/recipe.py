"""A mesh recipe, `mesh/<name>.toml` (geometry.md § 6), and its check.

A recipe is the mesh's engine-neutral description, naming no mesher (geometry.md § 6): the mesh's
size over the whole geometry and on named groups, how fast elements grow away from a group, and
the geometry order; each engine's route realises it its own way when the study is solved. It names
groups only, so it serves every component that promises them; whether the component a study pairs
it with does is the study's check. Each value is written in the one quantity form (core.md § 11):
a size a length, `{value, unit}`, or a definition's name; a growth a plain number.

The check of a recipe alone (models.md § 11.1) finds, each at its key (core.md § 10), every
value read by the check frame (`Checking.measure`, projects.md § 6):
- `bad-quantity`: a value that does not read (core.md § 11) — a text saying the table to write, a
  name the project does not define; none for a definition whose value is not at hand, whose own
  finding says why (models.md § 3);
- `wrong-dimension`: a size that is no length, or a growth that is no plain number;
- `growth-required`: sizes on groups with no `growth`;
- `out-of-range`: a size, or a size on a group, not above 0; a growth not above 0.

These are every rule a recipe's values follow: the mesh stage that reads them checks only the
shape of the document femkit hands it (geometry.md §§ 5, 6).
"""

from __future__ import annotations

from typing import Iterator, Literal

from pydantic import Field

from femkit.core.issues import Issue
from femkit.core.schema import LENGTH, Measured, as_quantity, as_reference
from femkit.core.sentence import say
from femkit.core.units import Quantity
from femkit.definitions.meshers import Order
from femkit.projects.checking import Checking, Registration
from femkit.projects.door import ProjectPart
from femkit.projects.schemas import VERSION, PartFile

KEY = "geometry.recipe"   # the key the layout names this schema by (projects.md § 4)

PLAIN = ()                          # a plain number's dimension


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
CURVED_SECTION = "3-write-each-part.md#curved-surfaces-and-what-order-does-in-each-solver"


class Recipe(PartFile):
    """`mesh/<name>.toml`: one mesh recipe, the mesh's engine-neutral description on named groups,
    naming no mesher (geometry.md § 6)."""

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


#: The recipe's key that states its geometry order — its field of the type a geometry order is
#: (`Order`), read from the model: the key a mesher's `order = "recipe"` reads, and an axis of the
#: recipe may vary (geometry.md § 6; workflow.md § 2.3).
(ORDER,) = [name for name, f in Recipe.model_fields.items() if f.annotation is Order]


def check(c: Checking, part: ProjectPart) -> Iterator[Issue]:
    """The findings on a recipe alone (module docstring), from the check frame's unit table and
    the project's definitions resolved (projects.md § 6)."""
    recipe: Recipe = part.data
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


REGISTERS = Registration(schemas={KEY: Recipe}, checks={KEY: check})
