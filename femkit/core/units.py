"""Exact quantities: the unit table, one grammar of units, the one quantity form read, conversion
(core.md § 11).

A value is written in one form — `{value, unit}`, a plain number where it has no unit, or, where a
field may cite one, a definition's name, alone or in place of any number of a `{value, unit}` —
its number read from its decimal text as an exact rational; it is held in its dimension's
canonical unit, and no binary float is ever involved. The grammar reads a unit, and nothing else:
no quantity and no expression is read from a text.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from typing import Any, Iterable

from pydantic import Field, PrivateAttr, model_validator

from femkit.core.schema import Measure, Model, meant, nearest, refuse
from femkit.core.sentence import Complex, Sentence, in_file, number_text, say, spoken, stored


class UnitError(ValueError):
    """A value or a unit not read: names what is written and what in it is wrong, its sentence with
    its values (core.md § 12) — and, where one value would be right, that value, a plain one, as
    the file would hold it (`right`)."""

    def __init__(self, sentence: Sentence, right: Any = None):
        super().__init__(sentence)
        self.sentence, self.right = sentence, right


Dimension = tuple[tuple[str, int], ...]


def _combine(a: Dimension, b: Dimension, sign: int) -> Dimension:
    powers: dict[str, int] = dict(a)
    for name, power in b:
        powers[name] = powers.get(name, 0) + sign * power
    return tuple(sorted((n, p) for n, p in powers.items() if p))


@dataclass(frozen=True)
class Quantity:
    value: Fraction
    dimension: Dimension = ()

    def __mul__(self, other: Quantity) -> Quantity:
        return Quantity(self.value * other.value, _combine(self.dimension, other.dimension, 1))

    def __truediv__(self, other: Quantity) -> Quantity:
        return Quantity(self.value / other.value, _combine(self.dimension, other.dimension, -1))

    def __pow__(self, power: int) -> Quantity:
        return Quantity(self.value ** power, tuple((n, p * power) for n, p in self.dimension if p * power))  # m^0: none


# ------------------------------------------------------------------ the table

DIMENSION_NAME = re.compile(r"[a-z][a-z_]*")
SYMBOL = re.compile(r"[^\W\d]\w*")          # a unit symbol or a name: a letter or `_`, then word characters
PREFIX = re.compile(r"[^\W\d_]+")           # letters only

#: The letter a memory amount's number is written with — a job request's `memory` (jobs.md § 2), and
#: a scheduler's answer, as SLURM writes one (jobs.md § 9.1) — each the binary multiple of the byte
#: the unit table names (`femkit/data/units.toml`), through which the amount is read and converted. A
#: scheduler's reader takes it from here, the one module of femkit's it may read a quantity by
#: (framework.md § 1).
MEMORY_LETTERS = {"K": "KiB", "M": "MiB", "G": "GiB", "T": "TiB", "P": "PiB"}
#: The one meaning of a megabyte in femkit (core.md § 11): the unit table's binary `MiB`, as a
#: scheduler's `M` is — what `web.upload_max_mb`, `serve`'s `--log-max-mb` and every limit on what the
#: page sends or is sent count in. Each such size is turned into bytes by `Units.megabytes`.
MEGABYTE = "MiB"
#: The canonical unit of `information`, the dimension memory and sizes are counted in.
BYTE = "byte"


class UnitEntry(Model):
    """One unit: a base dimension times an exact factor, or an expression of units above it."""

    dimension: str | None = Field(None, description="the base dimension this unit measures, when it is "
                                  "defined by one; with `factor`")
    factor: str = Field("1", description="with `dimension`: how many of the dimension's canonical unit one "
                        "of this unit is, an exact number (`1/1000`)")
    equals: str | None = Field(None, description="otherwise: what one of this unit is, an expression of "
                               "units above it (`W/A`, `1.602176634e-19 J`)")
    prefixes: bool = Field(description="whether SI prefixes apply to it (`nm`, `kV`)")

    @model_validator(mode="after")
    def _one_definition(self) -> UnitEntry:
        if (self.dimension is None) == (self.equals is None):
            raise ValueError(say("give either {dimension} or {equals}", dimension="dimension", equals="equals"))
        if self.equals is not None and "factor" in self.model_fields_set:
            raise ValueError(say("{factor} goes with {dimension}; an {equals} states its own", factor="factor",
                                 dimension="dimension", equals="equals"))
        return self


class UnitTable(Model):
    """The units a value may be written in (`femkit/data/units.toml`)."""

    dimensions: dict[str, str] = Field(description="each base dimension and its canonical unit, as written; "
                                       "every value of the dimension is held in it")
    prefixes: dict[str, int] = Field(description="each SI prefix and its power of ten")
    units: dict[str, UnitEntry] = Field(description="each unit symbol, in order: an `equals` may use only "
                                        "the units above it")

    _symbols: dict[str, Quantity] = PrivateAttr(default_factory=dict)   # every symbol it reads, built once

    @model_validator(mode="after")
    def _reads_one_way(self) -> UnitTable:
        self._symbols, problems = _build(self)
        refuse("UnitTable", problems)
        return self


def _build(table: UnitTable) -> tuple[dict[str, Quantity], list[tuple[tuple, Sentence]]]:
    """Every symbol the table reads, prefixed ones included, and every problem with the table."""
    problems: list[tuple[tuple, Sentence]] = []
    symbols: dict[str, Quantity] = {}
    readings: dict[str, list[Sentence]] = defaultdict(list)

    for name in table.dimensions:
        if not DIMENSION_NAME.fullmatch(name):
            problems.append((("dimensions", name), say("a dimension's name is lower-case letters and {mark}",
                                                       mark="_")))
    for prefix, power in table.prefixes.items():
        if not PREFIX.fullmatch(prefix) or power == 0:
            problems.append((("prefixes", prefix), say("a prefix is letters, with a power of ten other than 0")))

    for symbol, entry in table.units.items():
        if not SYMBOL.fullmatch(symbol):
            problems.append((("units", symbol), say("not a symbol the grammar reads: a letter, then letters, digits "
                                                    "or {mark}", mark="_")))
            continue
        if entry.dimension is not None and entry.dimension not in table.dimensions:
            problems.append((("units", symbol, "dimension"),
                             say("{dimension} is not a dimension (the dimensions: {dimensions})",
                                 dimension=entry.dimension, dimensions=list(table.dimensions))))
            continue
        field, text = ("factor", entry.factor) if entry.dimension is not None else ("equals", entry.equals)
        try:
            quantity = _Parser(symbols, text).parse()
        except UnitError as exc:
            problems.append((("units", symbol, field), exc.sentence))
            continue
        if entry.dimension is not None:
            if quantity.dimension:
                problems.append((("units", symbol, "factor"), say("{factor} is not a plain number",
                                                                  factor=entry.factor)))
                continue
            quantity = Quantity(quantity.value, ((entry.dimension, 1),))
        if quantity.value <= 0:
            problems.append((("units", symbol), say("a unit is positive")))
            continue
        readings[symbol].append(say("the unit {symbol}", symbol=symbol))
        symbols.setdefault(symbol, quantity)
        if entry.prefixes:
            for prefix, power in table.prefixes.items():
                readings[prefix + symbol].append(say("{prefix} with {symbol}", prefix=prefix, symbol=symbol))
                symbols.setdefault(prefix + symbol, Quantity(quantity.value * Fraction(10) ** power, quantity.dimension))

    for text, ways in readings.items():
        if len(ways) > 1:
            problems.append((("units",), say("{text} reads two ways: {ways}", text=text, ways=ways)))
    for name, canonical in table.dimensions.items():
        if symbols.get(canonical) != Quantity(Fraction(1), ((name, 1),)):
            problems.append((("dimensions", name), say("its canonical unit {canonical} is not exactly one {name}",
                                                       canonical=canonical, name=spoken(name))))
    return symbols, problems


# ---------------------------------------------------------------- the grammar

NUMBER = r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"   # a decimal number, as the grammar reads one
_TOKEN = re.compile(rf"""\s*(?:
      (?P<number>{NUMBER})
    | (?P<name>[^\W\d]\w*)
    | (?P<op>[-+*/()^])
    )""", re.VERBOSE)
_INTEGER = re.compile(r"\d+")
_SIGNED = re.compile(rf"[-+]?{NUMBER}")


def number(text: str) -> Fraction:
    """A decimal number alone, a sign before it where it has one — `-0.25`, `1.602176634e-19` —
    read exactly, never through a binary float: a cell of a material's table (materials.md § 3),
    a number a source's file writes as text (§ 7); a `UnitError` naming the text for anything
    else, a unit or an expression among it."""
    if not _SIGNED.fullmatch(text):
        raise UnitError(say("{text} is no decimal number", text=text))
    return Fraction(text)


@dataclass(frozen=True)
class _Token:
    kind: str           # number | name | op
    text: str
    start: int
    end: int


def _tokens(text: str) -> list[_Token]:
    out, at = [], 0
    while at < len(text):
        if text[at:].strip() == "":
            break
        match = _TOKEN.match(text, at)
        if not match or match.lastgroup is None:
            bad = text[at:].lstrip()[0]
            raise UnitError(say("{text}: {bad} is not part of a quantity", text=text, bad=bad))
        kind = match.lastgroup
        out.append(_Token(kind, match.group(kind), match.start(kind), match.end(kind)))
        at = match.end()
    return out


class _Parser:
    """What a unit is, as the table and a unit's text write it:

    expression = term {("+" | "-") term}
    term       = unary {("*" | "/") unary | atom}        -- juxtaposition multiplies
    unary      = "-" unary | atom
    atom       = number | symbol ["^" ["-"] integer] | "(" expression ")"

    A unit's text (`Units.unit`) takes no number but a power's and the `1` of a plain number, and
    no sum; the table's own `factor` and `equals` take numbers (`1.602176634e-19 J`)."""

    def __init__(self, symbols: Mapping[str, Quantity], text: str):
        self.symbols, self.text = symbols, text
        self.tokens = _tokens(text)
        self.at = 0

    def unknown(self, name: str) -> UnitError:
        """A symbol that is no unit, with the unit it most likely means."""
        return UnitError(say("{name} is not a unit{meant}", name=name, meant=meant(name, self.symbols)))

    def parse(self) -> Quantity:
        if not self.tokens:
            raise UnitError(say("{text} holds no quantity", text=self.text))
        value, _, _ = self.expression()
        if self.at < len(self.tokens):
            raise UnitError(say("{text}: {token} does not follow", text=self.text, token=self.tokens[self.at].text))
        return value

    def _peek(self) -> _Token | None:
        return self.tokens[self.at] if self.at < len(self.tokens) else None

    def _take(self) -> _Token:
        token = self._peek()
        if token is None:
            raise UnitError(say("{text} ends too early", text=self.text))
        self.at += 1
        return token

    def _is(self, *ops: str) -> bool:
        token = self._peek()
        return token is not None and token.kind == "op" and token.text in ops

    def expression(self) -> tuple[Quantity, int, int]:
        left, start, end = self.term()
        while self._is("+", "-"):
            op = self._take().text
            right, right_start, right_end = self.term()
            if left.dimension != right.dimension:
                raise UnitError(say("{text}: {left} and {right} have different dimensions", text=self.text,
                                    left=self.text[start:end], right=self.text[right_start:right_end]))
            left = Quantity(left.value + right.value if op == "+" else left.value - right.value, left.dimension)
            end = right_end
        return left, start, end

    def term(self) -> tuple[Quantity, int, int]:
        left, start, end = self.unary()
        while True:
            token = self._peek()
            if self._is("*", "/"):
                op = self._take().text
                right, _, end = self.unary()
            elif token is not None and (token.kind != "op" or token.text == "("):
                op = "*"
                right, _, end = self.atom()
            else:
                return left, start, end
            if op == "/" and right.value == 0:
                raise UnitError(say("{text} divides by zero", text=self.text))
            left = left * right if op == "*" else left / right

    def unary(self) -> tuple[Quantity, int, int]:
        if self._is("-"):
            start = self._take().start
            value, _, end = self.unary()
            return Quantity(-value.value, value.dimension), start, end
        return self.atom()

    def atom(self) -> tuple[Quantity, int, int]:
        token = self._take()
        if token.kind == "number":
            value, end = Quantity(Fraction(token.text)), token.end
        elif token.kind == "name":
            value = self.symbols.get(token.text)
            if value is None:
                raise self.unknown(token.text)
            if not self._is("^"):
                return value, token.start, token.end
            self._take()
            sign = 1
            if self._is("-"):
                self._take()
                sign = -1
            power = self._take()
            if power.kind != "number" or not _INTEGER.fullmatch(power.text):
                raise UnitError(say("{text}: a power is an integer, not {power}", text=self.text, power=power.text))
            return value ** (sign * int(power.text)), token.start, power.end
        elif token.text == "(":
            value, _, _ = self.expression()
            close = self._take()
            if close.text != ")":
                raise UnitError(say("{text}: {close} where {closes} closes", text=self.text, close=close.text,
                                    closes=")"))
            end = close.end
        else:
            raise UnitError(say("{text}: {token} where a value belongs", text=self.text, token=token.text))
        if self._is("^"):
            raise UnitError(say("{text}: a power applies to a unit symbol only, not {base}", text=self.text,
                                base=self.text[token.start:end]))
        return value, token.start, end


class Units:
    """The unit table, read: every symbol it holds, each prefixed form included."""

    def __init__(self, table: UnitTable):
        self._symbols = table._symbols    # built when the table loaded and validated itself
        self._bare = {prefix + symbol: symbol for symbol, entry in table.units.items() if entry.prefixes
                      for prefix in table.prefixes}       # each prefixed symbol, by the symbol it prefixes
        self._canonical = {((name, 1),): symbol for name, symbol in table.dimensions.items()}
        self._of: dict[Dimension, list[str]] = {}

    def canonical(self, dimension: Dimension) -> str | None:
        """The canonical unit of a base dimension, as the table writes it: `m` for a length."""
        return self._canonical.get(dimension)

    def of(self, dimension: Dimension) -> list[str]:
        """Every symbol of ``dimension``, prefixed ones included: what a quantity of it may be
        written in."""
        if dimension not in self._of:  # the table never changes: each dimension is read once
            self._of[dimension] = sorted(s for s, q in self._symbols.items() if q.dimension == dimension)
        return list(self._of[dimension])

    def unit(self, text: str) -> Quantity:
        """A unit alone — one of the table, or a product of them, `1` for a plain number (`nm`,
        `F/m`, `C^2/(N m^2)`, `1/s`): what one of it is, exactly. A `UnitError` naming the text
        for any other: one that does not read, or a number in it but a power's and the `1` of a
        plain number or of `1/s`, or a sum — the one reading of a unit (core.md § 11)."""
        if not isinstance(text, str):
            raise UnitError(say("{text} is not a unit: write a unit as text, in quotes", text=in_file(text)))
        found = _Parser(self._symbols, text).parse()
        tokens = _tokens(text)
        for i, token in enumerate(tokens):
            power = i > 0 and tokens[i - 1].text == "^" or i > 1 and tokens[i - 2].text == "^" and \
                tokens[i - 1].text == "-"
            one = token.text == "1" and i == 0 and (len(tokens) == 1 or tokens[1].text == "/")
            if token.kind == "number" and not (power or one):
                raise UnitError(say("{text} is not a unit: it holds the number {number}; a unit is a known unit or a "
                                    "product of them, {one} for none", text=text, number=token.text, one="1"))
            if token.kind == "op" and token.text in "+-" and not (token.text == "-" and i > 0
                                                                    and tokens[i - 1].text == "^"):
                raise UnitError(say("{text} is not a unit: a unit is a known unit or a product of them, never a sum",
                                    text=text))
        return found

    def shown(self, quantity: Quantity, display: Iterable[str] = (), declared: str | None = None) -> str:
        """``quantity`` for a person (core.md § 11): in the unit `displayed` gives — the first of
        ``display`` that measures its dimension, else its canonical unit as `coherent` spells it from
        ``declared``, the unit it was declared in — written by the one writer of a number,
        `sentence.number_text`: `5 nm`, `1/3 m`, a plain number bare. Which list each value is shown
        with is models.md § 3's."""
        unit = self.displayed(quantity.dimension, display, declared)
        return number_text(quantity.value / self.unit(unit).value, unit)

    def displayed(self, dimension: Dimension, display: Iterable[str] = (), declared: str | None = None) -> str:
        """The unit a value of ``dimension`` shows in (core.md § 11): the first unit of ``display``
        that measures it — a unit the table does not read passed by, the study's check saying so —
        else its canonical unit as `coherent` spells it from ``declared``: `V` for a value declared in
        volts or in millivolts, `1` for a plain number."""
        for unit in display:
            try:
                one = self.unit(unit)
            except UnitError:
                continue
            if one.dimension == dimension:
                return unit
        return self.coherent(declared, dimension)

    def coherent(self, declared: str | None, dimension: Dimension) -> str:
        """The unit a value of ``dimension`` in SI is said in (core.md § 11): ``declared``, the unit its
        declaration writes, with each SI prefix dropped from it where its unprefixed symbol is coherent,
        where that is exactly one coherent SI unit of the dimension — `V` for `V` and for `mV`, `m` for
        `nm`, `F/m` for `uF/m`, `kg` as it is; else the SI unit of the dimension, as `si` writes it; `1`
        for a plain number. The one spelling of a value's SI unit: every `units` the one store writes,
        a name under `defs`, and a value shown where no display unit measures it."""
        if declared is not None:
            bare = declared
            for token in reversed(_tokens(declared)):          # from the end, so each place stays where it was
                held = self._bare.get(token.text) if token.kind == "name" else None
                if held is not None and self._symbols[held].value == 1:
                    bare = bare[:token.start] + held + bare[token.end:]
            try:
                one = self.unit(bare)
            except UnitError:
                one = None
            if one is not None and one.value == 1 and one.dimension == dimension:
                return bare
        return self.si(dimension)

    def with_length(self, unit: str, length: str) -> str:
        """``unit`` with each metre written in it read as ``length``, a unit of length: `F/mm` for `F/m`
        in `mm`, `C/mm^2` for `C/m^2`, `V` as it is — what an engine that takes every value in your
        drawn unit is given a value in (translation.md § 6.4)."""
        metre = self.canonical(self.unit(length).dimension)
        out = unit
        for token in reversed(_tokens(unit)):                  # from the end, so each place stays where it was
            if token.kind == "name" and token.text == metre:
                out = out[:token.start] + length + out[token.end:]
        return out

    def si(self, dimension: Dimension) -> str:
        """The SI unit of ``dimension`` as text — each base dimension's canonical unit with its
        power, `kg^-1 m^-3 s^4 A^2`; `1` for a plain number (core.md § 11)."""
        return " ".join((self.canonical(((n, 1),)) or n) + ("" if p == 1 else f"^{p}") for n, p in dimension) or "1"

    def convert(self, quantity: Quantity, unit: str) -> Fraction:
        """The quantity's value in ``unit``; refused when the unit measures another dimension."""
        one = self.unit(unit)
        if one.dimension != quantity.dimension:
            raise UnitError(say("a value of dimension {dimension} is not in {unit}, of dimension {other}",
                                dimension=_show(quantity.dimension), unit=unit, other=_show(one.dimension)))
        return quantity.value / one.value

    def in_si(self, value: Fraction | Complex, unit: str) -> Fraction | Complex:
        """A number written in ``unit``, in its dimension's canonical units, exactly — a complex one,
        a `Complex`, part by part: the one conversion of a written number into SI where no quantity
        form holds it, a definition's complex value among them (core.md § 11)."""
        one = self.unit(unit).value
        return Complex(value.re * one, value.im * one) if isinstance(value, Complex) else Fraction(value) * one

    def nearest(self, quantity: Quantity, unit: str) -> float:
        """The quantity's value in ``unit`` (`convert`), as the nearest double: the one step that turns
        an exact value into the double a program is handed — a length a script reads in its frame's
        unit among them (core.md § 11; geometry.md § 2)."""
        return float(self.convert(quantity, unit))

    def nearest_in_base(self, quantity: Quantity, base: Mapping[str, str]) -> float:
        """The quantity's value in the base units ``base`` names (`in_base`), as the nearest double: the
        one step from exact to double for a value an engine's write is handed in its base units (core.md
        § 11)."""
        return float(self.in_base(quantity, base))

    def between(self, value: Any, held: str, unit: str) -> float | complex:
        """A number in the unit ``held``, in ``unit`` (core.md § 11): one the one store holds read
        exactly by the one rule of a stored number (`sentence.stored`), an exact one — a fraction, a
        `Complex`, a difference of two stored numbers (models.md § 11.1) — taken as it is; then
        `nearest`, once; a complex one part by part."""
        one = self.unit(held)
        exact = value if isinstance(value, (Fraction, Complex)) else stored(value)
        if isinstance(exact, Complex):
            return complex(self.nearest(Quantity(exact.re * one.value, one.dimension), unit),
                           self.nearest(Quantity(exact.im * one.value, one.dimension), unit))
        return self.nearest(Quantity(exact * one.value, one.dimension), unit)

    def megabytes(self, count: int) -> int:
        """``count`` megabytes in bytes, the one meaning of a megabyte (`MEGABYTE`; core.md § 11): no
        module multiplies by 1024 or by 1,000,000 itself."""
        return int(self.convert(self.unit(MEGABYTE) * Quantity(Fraction(count)), BYTE))

    def in_base(self, quantity: Quantity, base: Mapping[str, str]) -> Fraction:
        """The quantity's value in the base units ``base`` names for each base dimension — an
        engine's declared units — exactly: what a value an engine's parser's write is handed is
        converted into where no row of the engine's map names its unit, by the one
        rule of translation.md § 6.4. Refused where ``base`` names no unit for a dimension the quantity
        has, or one of another dimension."""
        value = quantity.value
        for name, power in quantity.dimension:
            if name not in base:
                raise UnitError(say("the engine has no unit of {name}, and is given a value of dimension {dimension}",
                                    name=spoken(name), dimension=_show(quantity.dimension)))
            one = self.unit(base[name])
            if one.dimension != ((name, 1),):
                raise UnitError(say("{unit} is no unit of {name}", unit=base[name], name=spoken(name)))
            value /= one.value ** power
        return value

    def measure(self, written: Any, names: Mapping[str, Quantity] | None = None, script: str | None = None) -> Any:
        """A value written in the one quantity form, exactly (core.md § 11): `{value, unit}`, its
        number times one of its unit — each of its numbers, for a range, as a
        list of quantities; a plain number as itself, of no dimension; and, where ``names`` is
        given — the definitions a field of a kind that may cite one may name, each with its value —
        a definition's name, as its value, as the field's whole value, never among a `{value,
        unit}`'s numbers; ``script``, where its caller names it, the file whose functions compute a
        value no expression may give, which a text that is no name is told to use. The one reader
        of every field written as a quantity.

        A `UnitError` otherwise, saying what is written and what would be right: a unit that does
        not read; a text naming no definition given, or where none may stand — never read as a
        quantity, but where it reads as a number and a unit, the table to write as its `right`
        value; a text among a `{value, unit}`'s numbers; a binary float — TOML's `inf` or `nan` — a
        truth value, a list, a table of other keys."""
        if isinstance(written, Measure):
            one = self.unit(written.unit)

            def each(value: Any) -> Any:
                if isinstance(value, list):
                    return [each(v) for v in value]
                if isinstance(value, str):
                    raise self._text(value, None, among=True)
                return Quantity(Fraction(self._number(value))) * one
            return each(written.value)
        if isinstance(written, str):
            return self._named(written, names, script)
        return Quantity(Fraction(self._number(written)))

    def _named(self, text: str, names: Mapping[str, Quantity] | None, script: str | None) -> Quantity:
        """The value of the definition ``text`` names, among ``names``; a `UnitError` saying why it
        is no value here."""
        if names is not None and text in names:
            return names[text]
        raise self._text(text, names, script=script)

    def _number(self, value: Any) -> Fraction | int | Decimal:
        """A number as a file writes it, or as femkit computed it: a whole number, a decimal read
        exactly from its text, an exact rational."""
        if isinstance(value, bool) or not isinstance(value, (int, Fraction, Decimal)) or \
                isinstance(value, Decimal) and not value.is_finite():
            raise UnitError(say("{value} is no number, and a number is finite", value=in_file(value))
                            if isinstance(value, float) else
                            say("{value} is no number: write a number, or {form}", value=in_file(value), form=FORM))
        return value

    def _text(self, text: str, names: Mapping[str, Quantity] | None, among: bool = False,
              script: str | None = None) -> UnitError:
        """Why a text is no value here — ``among`` the numbers of a `{value, unit}`, where no
        definition's name stands, or alone: no definition of that name, or none may stand here;
        never a quantity read from it — and, alone, the table it would be where it reads as a number
        and a unit."""
        head, _, unit = text.strip().partition(" ")
        try:
            value = number(head)
            right: Any = value if not unit.strip() or self.unit(unit.strip()) == Quantity(Fraction(1)) \
                else {"value": value, "unit": unit.strip()}
        except UnitError:
            right = None
        if right is not None and among:
            return UnitError(say("{text} in {value} is a text: write each number bare, in its {unit}",
                                 text=in_file(text), value="value", unit="unit"))
        if right is not None:
            return UnitError(say("{text} is a text: write {right}", text=in_file(text), right=in_file(right)), right=right)
        if among:
            return UnitError(say("{text} in {value} is a text: write each number bare, in its {unit}; no "
                                 "definition's name goes here", text=in_file(text), value="value", unit="unit"))
        if names is None:
            return UnitError(say("{text} is a text: write {form}, or a plain number where it has no unit; no "
                                 "definition's name goes here", text=in_file(text), form=FORM))
        if not text.isidentifier():
            return UnitError(say("{text} names no definition, and femkit reads no expression: compute such a value "
                                 "with a function in {file}", text=in_file(text), file=script) if script else
                             say("{text} names no definition, and femkit reads no expression", text=in_file(text)))
        return UnitError(say("the project defines no {name}{meant}", name=text, meant=meant(text, names)),
                         right=nearest(text, names))


#: How a quantity is written, as a sentence names the form.
FORM = '{value = <number>, unit = "<unit>"}'


def _show(dimension: Dimension) -> Sentence | str:
    """A dimension as a sentence names it: its base dimensions with their powers, set apart; a plain
    number's in words."""
    return " ".join(n if p == 1 else f"{n}^{p}" for n, p in dimension) or say("none (a plain number)")
