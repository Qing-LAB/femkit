"""Two files of the one store compared (models.md § 11.1): the one comparison, which `result compare`,
a later analysis and a script of the person's call by one name (framework.md § 1.1).

It takes each file's contents as the store's one reader gives them, plain data (`store.read`,
models.md § 3), and finds each coordinate by the store's own rule (`store.coordinates`,
`store.along`). For each value both hold in one unit, it gives A and B as the store holds them, A − B
exact — each read by the one rule of a number the store holds (`sentence.stored`, core.md § 12), a
fraction, or a `Complex` — and its relative size, |A − B| / max(|A|, |B|), 0 where both are 0: exact
for a real value, a complex value's by its modulus. An array it compares point by point where both
hold the same coordinates, as stored, and keeps its largest difference in size with its sign and its
point, the first where two are as large. It names every mismatch as data: a value one side lacks,
two units, two sets of dimensions or of coordinates. It judges nothing, and converts no unit: a
caller converts what it shows (`Units.between`, core.md § 11).

Standard library at import, and the message renderer and the store, before it in the programs
layer's order (framework.md §§ 1, 1.1): no model and no unit table.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Mapping

from femkit.core.sentence import Complex, stored
from femkit.programs import store

#: The mismatches it names, each a value it does not compare: one side lacks it; the two hold it in
#: two units; over two sets of dimensions; or at two sets of coordinates.
LACKING, UNITS, DIMENSIONS, COORDINATES = "lacking", "units", "dimensions", "coordinates"


@dataclass(frozen=True)
class Difference:
    """One number compared: A's and B's as the store holds them, A − B exact, and its relative size."""

    a: Any                          # A's number, as the store holds it
    b: Any                          # B's number, as the store holds it
    difference: Fraction | Complex  # A − B, exact: each read by `sentence.stored`
    relative: Fraction | float      # |A − B| / max(|A|, |B|): exact for real numbers, a complex one's by
                                    # its modulus; 0 where both are 0


@dataclass(frozen=True)
class Point(Difference):
    """One point of an array compared: its coordinates, each by its name, as the store holds them."""

    coordinates: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Compared:
    """One value both files hold in one unit, compared: its name, that unit — the store's `units` —
    the dimensions it lies over, none for one number; and, for one number, its difference; for an
    array, each point and its largest difference."""

    name: str
    unit: str
    dimensions: tuple[str, ...] = ()
    value: Difference | None = None
    points: tuple[Point, ...] = ()
    largest: Point | None = None


@dataclass(frozen=True)
class Mismatch:
    """One value not compared, named (`LACKING`, `UNITS`, `DIMENSIONS`, `COORDINATES`), with what each
    file holds of it: whether it holds the value; its unit; the dimensions it lies over; or its
    coordinates along each dimension, each by its name with its unit and its values."""

    name: str
    kind: str
    a: Any
    b: Any


def compare(a: Mapping[str, Any], b: Mapping[str, Any]) -> list[Compared | Mismatch]:
    """File A's and file B's contents, as the store's one reader gives them, compared value by value
    (module docstring): each value A holds, in its order, then each only B holds."""
    mine, theirs = _values(a), _values(b)
    out: list[Compared | Mismatch] = []
    for name in [*mine, *(n for n in theirs if n not in mine)]:
        if name not in mine or name not in theirs:
            out.append(Mismatch(name, LACKING, name in mine, name in theirs))
            continue
        x, y = a["variables"][name], b["variables"][name]
        unit, other = x["attributes"].get(store.UNITS), y["attributes"].get(store.UNITS)
        if unit != other:
            out.append(Mismatch(name, UNITS, unit, other))
        elif list(x["dimensions"]) != list(y["dimensions"]):
            out.append(Mismatch(name, DIMENSIONS, list(x["dimensions"]), list(y["dimensions"])))
        elif not x["dimensions"]:
            out.append(Compared(name, unit, value=_difference(x["values"], y["values"])))
        else:
            along, other_along = _coordinates(a, name), _coordinates(b, name)
            if along != other_along or store.shape(x["values"]) != store.shape(y["values"]):
                out.append(Mismatch(name, COORDINATES, along, other_along))
                continue
            points = tuple(_points(x["values"], y["values"], along))
            out.append(Compared(name, unit, tuple(x["dimensions"]), points=points,
                                largest=max(points, key=lambda p: _size(p.difference), default=None)))
    return out


def _values(held: Mapping[str, Any]) -> list[str]:
    """Each variable of a file's contents that is no coordinate — a value — by the store's one rule,
    in the file's order."""
    variables = held["variables"]
    coordinates = store.coordinates({n: v["dimensions"] for n, v in variables.items()},
                                    {n: v["attributes"] for n, v in variables.items()})
    return [n for n in variables if n not in coordinates]


def _coordinates(held: Mapping[str, Any], name: str) -> list[list[tuple[str, Any, list]]]:
    """The coordinates along each dimension of the value ``name``, by the store's one rule
    (`store.along`): each with its unit and its values, as the store holds them."""
    variables = held["variables"]
    along = store.along(name, {n: v["dimensions"] for n, v in variables.items()},
                        {n: v["attributes"] for n, v in variables.items()})
    return [[(n, variables[n]["attributes"].get(store.UNITS), list(variables[n]["values"])) for n in names]
            for names in along]


def _points(mine: Any, theirs: Any, along: list[list[tuple[str, Any, list]]]):
    """Each point of two arrays of one shape and one set of coordinates, compared, in their order, by
    the store's one walk (`store.points`)."""
    there = [{n: values for n, _, values in names} for names in along]
    for (coordinates, x), (_, y) in zip(store.points(mine, there), store.points(theirs, there)):
        held = _difference(x, y)
        yield Point(held.a, held.b, held.difference, held.relative, coordinates=coordinates)


def _difference(a: Any, b: Any) -> Difference:
    """A and B, two numbers the store holds, compared: A − B exact, and its relative size."""
    x, y = stored(a), stored(b)
    d = x - y
    largest = max(_size(x), _size(y))
    return Difference(a, b, d, _size(d) / largest if largest else Fraction(0))


def _size(value: Fraction | Complex) -> Fraction | float:
    """An exact number's size: a real one's, exact; a complex one's modulus."""
    if isinstance(value, Complex):
        return math.hypot(float(value.re), float(value.im))
    return abs(value)
