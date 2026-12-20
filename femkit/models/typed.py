"""One typed value (models.md § 3): a definition's and an observable's alike — the type of its
numbers and its unit, declared once here, and the one rule its unit follows; and the one typed model
of a variable the one store holds, `Stored`, which each file of the store is read by (`StoredFile`).

- `type`: `int` (a whole number, a count), `float` (a 64-bit double) or `complex` (a pair of
  them);
- `unit`: a unit of femkit's table or a product of them — `nm`, `F/m`, `C^2/(N m^2)` — or `1` for a
  plain number, never left out, an `int` taking `1` alone. Its dimension is the person's promise,
  which no check reads from a value.

`unit_said` is that rule's one reading: the unit's dimension, or why it does not read — said at the
key `unit` of whichever table declares the value.

**Read by one typed model** (models.md § 3): every variable the one reader reads
(`persist.read_record`) is a `Stored` — its dimensions, its attributes by the store's names, its
values — and each file's model, a study's kept values and a case's observables, builds on
`StoredFile`, which reads the coordinates by the writer's one rule (`store.coordinates`,
`store.along`). A file missing what its `schema` promises does not read, and says why: a variable
without its `units` or its `declared_unit`; one that is no coordinate without its `long_name` or its
`declared_type`; and, where the file says so (`EVERY_DIMENSION`), a dimension of a value with no
coordinate along it. No reader puts a unit in place of one that is missing.
"""

from __future__ import annotations

from typing import Any, ClassVar, Literal, NamedTuple

from pydantic import Field, model_validator

from femkit.core.schema import Model, as_quantity, refuse
from femkit.core.units import Dimension, UnitError, Units
from femkit.core.sentence import Sentence, say
from femkit.programs import store
from femkit.projects.layout import NUMBERS

#: The types a typed value's numbers may be: a count, a double, a pair of them.
Type = Literal[NUMBERS]
INT, FLOAT, COMPLEX = NUMBERS
ONE = "1"   # the unit of a plain number, an `int`'s alone


class Typed(Model):
    """A typed value's declaration (models.md § 3): the type of its numbers and its unit."""

    type: Type = Field(description="the number's type")
    unit: str = as_quantity("its unit, such as `nm` or `F/m`; `1` for a plain number, and always for an `int`", "unit")


class UnitSaid(NamedTuple):
    """What a typed value's unit reads as: its dimension, or why not, with the one unit that would
    be right where there is one."""

    dimension: Dimension | None
    problem: Sentence | None = None
    right: str | None = None


def unit_said(units: Units, typed: Typed, name: str) -> UnitSaid:
    """``typed``'s unit, read by the unit table (core.md § 11): its dimension; or, said of the value
    ``name``, why it does not read, or why an `int`'s is not `1` — a count has no unit."""
    try:
        one = units.unit(typed.unit)
    except UnitError as exc:
        return UnitSaid(None, say("{name}'s unit does not read: {why}", name=name, why=exc.sentence))
    if typed.type == INT and typed.unit != ONE:
        return UnitSaid(one.dimension, say("{name} is an {type}, a count, so its unit is {one}", name=name, type=INT,
                                           one=ONE), ONE)
    return UnitSaid(one.dimension)


# ------------------------------------------------------------------ a variable of the one store, read

class Stored(Model):
    """One variable of a file of the one store, as the one reader reads it (models.md § 3): its
    dimensions, its attributes by the store's names, and its values."""

    dimensions: list[str] = Field(description="the dimensions its values lie over; none for one number")
    attributes: dict[str, str] = Field(description="its attributes, by the one store's names: its `units`, the SI "
                                                   "unit its values are in, and its `declared_unit`; a value's "
                                                   "`long_name` and `declared_type`, and the `coordinates` it lies on "
                                                   "beside its dimensions' own")
    values: Any = Field(description="its values in its `units`, each a plain number of its stored type; a "
                                    "coordinate's may be names")


#: What every variable of a file of the store carries, and what each one that is no coordinate carries
#: beside it, by the store's names (models.md § 3).
EVERY = (store.UNITS, store.DECLARED_UNIT)
VALUE = (store.LONG_NAME, store.DECLARED_TYPE)


class StoredFile(Model):
    """A file of the one store, read by the one reader (models.md § 3; core.md § 4): each variable by
    its name, a `Stored`, held to what its `schema` promises when it is read; its coordinates read by
    the writer's one rule. ``EVERY_DIMENSION``: whether each dimension of a value must have a
    coordinate along it, as a case's observables' must."""

    EVERY_DIMENSION: ClassVar[bool] = False
    #: How its bytes read: by the store's one reader, which `persist.read_record` hands them to
    #: (core.md § 4), so the core imports nothing above it to read the store.
    READER: ClassVar = staticmethod(store.read)

    variables: dict[str, Stored] = Field(description="each variable, by its name")

    def coordinates(self) -> set[str]:
        """Each variable that is a coordinate of the file, by the writer's one rule
        (`store.coordinates`): never a value."""
        return store.coordinates(*self._described())

    def along(self, name: str) -> list[list[str]]:
        """The coordinates along each dimension of the variable ``name``, in its dimensions' order, by
        the writer's one rule (`store.along`): a dimension's own, or each axis of a group stepping
        together, in the order `[together]` lists them."""
        return store.along(name, *self._described())

    def values_of(self) -> dict[str, Stored]:
        """Each variable that is no coordinate — a value — by its name, in the file's order."""
        held = self.coordinates()
        return {n: v for n, v in self.variables.items() if n not in held}

    def _described(self) -> tuple[dict[str, list[str]], dict[str, dict[str, str]]]:
        return ({n: v.dimensions for n, v in self.variables.items()},
                {n: v.attributes for n, v in self.variables.items()})

    @model_validator(mode="after")
    def _promised(self) -> "StoredFile":
        """What its `schema` promises, each variable held to it (models.md § 3), each problem at the
        variable it is of."""
        held = self.coordinates()
        problems = []
        for name, v in self.variables.items():
            lacking = [a for a in (*EVERY, *(() if name in held else VALUE)) if a not in v.attributes]
            if lacking:
                problems.append((("variables", name), say("{name} has no {attributes}", name=name, attributes=lacking)))
            if self.EVERY_DIMENSION and name not in held:
                bare = [d for d, found in zip(v.dimensions, self.along(name)) if not found]
                if bare:
                    problems.append((("variables", name), say("{name} lies over {dimensions} with no coordinate along "
                                                              "it", name=name, dimensions=bare)))
        refuse(type(self).__name__, problems)
        return self
