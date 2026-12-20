"""The message renderer (core.md § 12): a sentence a person reads — a refusal's, a finding's, a
file's problem's, and femkit's own, read from its tables of words — held as its template and its
values, kept apart, each value formed by its type, one form for each.

``say("{name} would lie inside the project {project}", name=name, project=inner.name)`` is the one
way a sentence is made: the template holds its words, each value a placeholder of the core's grammar
(`{name}`, core.md § 2.1, whose one reader, `parsed`, lies here), and each value is formed by its
type into pieces, each a text set apart or not. `--json` and the page receive the template and the
pieces as data; the sentence written whole, each set-apart piece between backticks, is what the
command line prints and a log holds (`str`).

Numbers are read and written here one way too (core.md § 12): the one exact complex number,
`Complex`; the one reading of a number the store holds, `stored`; and the one writer of a number a
person reads, `number_text` — never of a number in a file, which keeps each value in its own type
(core.md § 4): a value on one line by `toml_line`, a number with its unit a file's text names by
`file_number` — and the one plural of a count a person reads, `count`.

Standard library alone, importing nothing of femkit's: it lies below every other module of the core,
and travels beside every program a run carries (`programs.toml`'s `beside`), as `process` and `clock`
do, so a stage program, an engine's parser and femkit itself form a value, and read and write a
number, one way (framework.md § 1).
"""

from __future__ import annotations

import cmath
import json
import numbers
import re
import shlex
from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Decimal
from fractions import Fraction
from pathlib import Path, PurePath
from typing import Any, Iterable, Mapping

#: The one cut length, in characters: half of the 120 one sentence may take (docs/README.md § 3.2,
#: T2), so a cut value leaves its sentence room. A value from a file, or one a person's Python
#: returned, that is longer is cut to it inside a sentence, its last character `CUT`.
LONG = 60
CUT = "…"
#: The words a list is joined by: a list's last item after `and`, a choice's after `or`.
AND, OR, COMMA = " and ", " or ", ", "
#: What none reads as in a sentence, and an empty list.
UNSET, NONE = "unset", "none"


# ---------------------------------------------------------------- the grammar's one reader (core.md § 2.1)

#: The grammar's placeholder, `{name}`, `{name:argument}`, `{name?}`, as its pattern's text: what the
#: page reads a template by too (web.md § 8.1, the bundle's grammar).
PLACEHOLDER = r"\{([^{}:?]*)(\?)?(?::([^{}]*))?\}"
_PLACEHOLDER = re.compile(PLACEHOLDER)


@dataclass(frozen=True)
class Placeholder:
    """One placeholder as written: its name, whether it is optional, its argument, where it stands;
    ``key`` is what its value is found by."""

    name: str
    optional: bool
    argument: str | None
    span: tuple[int, int]

    @property
    def key(self) -> str:
        return self.name if self.argument is None else f"{self.name}:{self.argument}"


def parsed(text: str) -> list[Placeholder]:
    """Every placeholder in ``text``, in order: the grammar's one reader."""
    return [Placeholder(m.group(1), m.group(2) is not None, m.group(3), m.span()) for m in _PLACEHOLDER.finditer(text)]


# ---------------------------------------------------------------- a sentence

@dataclass(frozen=True)
class Piece:
    """One part of a sentence: a text, set apart or not — drawn as code on the page, between
    backticks on the command line and in a log."""

    text: str
    apart: bool


@dataclass(frozen=True)
class Sentence:
    """A sentence, its values kept apart from its words: its template — each value a placeholder,
    `{name}` — and each value by its name, as the pieces it was formed into (`say`)."""

    template: str
    values: dict[str, tuple[Piece, ...]]

    def __post_init__(self) -> None:
        names = [p.name for p in parsed(self.template)]
        if any(p.optional or p.argument is not None for p in parsed(self.template)) or set(names) != set(self.values):
            raise ValueError(f"the sentence {self.template!r} is not filled by its values {sorted(self.values)}: each "
                             "placeholder a name alone, each given one value, none more")
        object.__setattr__(self, "values", {k: tuple(Piece(**p) if isinstance(p, dict) else p for p in v)
                                            for k, v in self.values.items()})

    def __hash__(self) -> int:
        return hash((self.template, tuple(self.values.items())))

    def __bool__(self) -> bool:
        return bool(self.template)

    def pieces(self) -> tuple[Piece, ...]:
        """The sentence as its pieces in order: each word of the template's, not set apart, and each
        value's pieces where its placeholder stands."""
        out: list[Piece] = []
        at = 0
        for p in parsed(self.template):
            if p.span[0] > at:
                out.append(Piece(self.template[at:p.span[0]], False))
            out += self.values[p.name]
            at = p.span[1]
        if at < len(self.template):
            out.append(Piece(self.template[at:], False))
        return tuple(out)

    def __str__(self) -> str:
        """The sentence written whole: each set-apart piece between backticks."""
        return "".join(f"`{p.text}`" if p.apart else p.text for p in self.pieces())

    def data(self) -> dict:
        """The sentence as JSON holds it — its template and each value's pieces — for a document a
        program writes, which femkit reads back whole (`of`)."""
        return {"template": self.template,
                "values": {k: [{"text": p.text, "apart": p.apart} for p in v] for k, v in self.values.items()}}

    @classmethod
    def of(cls, data: dict) -> "Sentence":
        """A sentence a program wrote as its `data`, whole: its template and its values."""
        return cls(data["template"], {k: tuple(Piece(p["text"], p["apart"]) for p in v)
                                      for k, v in data["values"].items()})

    @classmethod
    def plain(cls, text: str) -> "Sentence":
        """A text no template of femkit's shapes, its words as they are, set apart nowhere: a
        library's own words, kept where no sentence of femkit's fits (core.md § 2)."""
        return cls("{said}", {"said": (Piece(escaped(text), False),)}) if text else cls("", {})


def say(template: str, /, **values: Any) -> Sentence:
    """The one renderer (core.md § 12): ``template``'s placeholders each filled by the value of its
    name, formed by its type — a name or a word as it is, set apart; a number by the one writer of a
    number a person reads (`number_text`), set apart and cut; a value from a file, a table, `true` or
    `false` as its file writes it, set apart and cut; a path from `~`, set apart;
    none as `unset`; a list each item by its own type, joined by `and`; a sentence's part as it is.
    A placeholder without a value, or a value without its placeholder, is a defect here."""
    return Sentence(template, {name: _formed(value) for name, value in values.items()})


def say_from(template: str, values: Mapping[str, Any]) -> Sentence:
    """``template`` filled by `say` from ``values``, each placeholder it holds by the value of its
    name, the rest of ``values`` left: a sentence of a table of femkit's own words, filled from what
    its subject gives (core.md § 2.1)."""
    return say(template, **{p.name: values[p.name] for p in parsed(template)})


def lines(sentences: Iterable[Sentence], between: str = "\n") -> Sentence:
    """Several sentences as one, each kept whole, ``between`` them — one to a line, unless told
    otherwise: a refusal's or a file's several problems, each its own sentence (core.md § 12); one
    sentence alone is itself, each value by its own name."""
    held = list(sentences)
    if len(held) == 1:
        return held[0]
    return Sentence(between.join(f"{{s{i}}}" for i in range(len(held))),
                    {f"s{i}": s.pieces() for i, s in enumerate(held)})


# ---------------------------------------------------------------- the forms, one for each type

@dataclass(frozen=True)
class _Marked:
    """A value whose Python type does not say its form: what marks it (`in_file`, `command_words`,
    `returned`, `one_of`)."""

    form: str
    value: Any


def in_file(value: Any) -> _Marked:
    """A value as its file writes it, TOML on one line — a text from a file in its quotes, `"4"` —
    set apart and cut (`LONG`)."""
    return _Marked("in_file", value)


def command_words(words: Iterable[Any]) -> _Marked:
    """A command line's words as a person types them, set apart: each quoted for the shell only
    where it needs it (`word`), joined by spaces."""
    return _Marked("command_words", list(words))


def returned(value: Any) -> _Marked:
    """A value a person's Python returned, as Python writes it, on one line, set apart and cut."""
    return _Marked("returned", value)


def one_of(items: Iterable[Any]) -> _Marked:
    """Choices: each item formed by its own type, set apart item by item, joined by `or`."""
    return _Marked("one_of", list(items))


def numeral(value: Any, unit: str = "1") -> Sentence:
    """A number as words of a sentence, never set apart — a line's number, a count, a time — written
    by the one writer of a number a person reads (`number_text`): a sentence's part (core.md § 12)."""
    return Sentence("{number}", {"number": (Piece(number_text(value, unit), False),)})


def count(n: int, noun: str) -> str:
    """``n`` and ``noun``, plural unless it is one, as English writes it: `1 step`, `16 steps`;
    `-y` after a consonant becomes `-ies`, `2 studies`; after `s`, `x`, `z`, `ch` or `sh`, `-es`
    is added, `2 meshes`. The one plural of a count a person reads."""
    if n == 1:
        return f"{n} {noun}"
    if noun.endswith("y") and len(noun) > 1 and noun[-2] not in "aeiou":
        return f"{n} {noun[:-1]}ies"
    return f"{n} {noun}{'es' if noun.endswith(('s', 'x', 'z', 'ch', 'sh')) else 's'}"


def spoken(name: str) -> Sentence:
    """A declared name in words — `photon_energy`, photon energy — a sentence's part: the one
    function that makes a label from a name."""
    return Sentence("{words}", {"words": (Piece(name.replace("_", " "), False),)}) if name else Sentence("", {})


def _formed(value: Any) -> tuple[Piece, ...]:
    """``value``'s pieces, by its type (core.md § 12's table)."""
    if isinstance(value, Sentence):
        return value.pieces()
    if isinstance(value, _Marked):
        if value.form == "one_of":
            return _joined([_formed(v) for v in value.value], OR)
        if value.form == "command_words":
            return (Piece(escaped(typed(value.value)), True),)
        if value.form == "returned":
            return (Piece(cut(escaped(" ".join(repr(value.value).split()))), True),)
        return (Piece(cut(escaped(toml_line(value.value))), True),)
    if value is None:
        return (Piece(UNSET, False),)
    if isinstance(value, str):
        return (Piece(escaped(value), True),)
    if isinstance(value, PurePath):
        return (Piece(escaped(from_home(value)), True),)
    if isinstance(value, (list, tuple)):
        return _joined([_formed(v) for v in value], AND)
    if isinstance(value, (int, float, complex, Decimal, Fraction, Complex)) and not isinstance(value, bool):
        return (Piece(cut(escaped(number_text(value))), True),)
    if isinstance(value, (bool, dict, date, time)) or hasattr(value, "model_dump"):
        return (Piece(cut(escaped(toml_line(value))), True),)
    raise TypeError(f"a value of type {type(value).__name__} has no form in a sentence: mark it by what it is "
                    "(core.md § 12)")


def _joined(items: list[tuple[Piece, ...]], last: str) -> tuple[Piece, ...]:
    """Items as a sentence lists them, each once, in its order: `a`, `a and b`, `a, b and c`; `none`
    for no item."""
    held = list(dict.fromkeys(items))
    if not held:
        return (Piece(NONE, False),)
    out: list[Piece] = []
    for i, item in enumerate(held):
        if i:
            out.append(Piece(last if i == len(held) - 1 else COMMA, False))
        out += item
    return tuple(out)


def cut(text: str) -> str:
    """``text`` cut to `LONG` characters, its last `CUT`, where it is longer."""
    return text if len(text) <= LONG else text[:LONG - 1] + CUT


def escaped(text: str) -> str:
    """``text`` with each character that is not printable written as its escape, `\\x1b[A`: so no
    value breaks a line."""
    return "".join(c if c.isprintable() else c.encode("unicode_escape").decode("ascii") for c in text)


# ---------------------------------------------------------------- the writers each form is written by

#: A key TOML writes bare; any other it quotes (core.md § 2).
BARE = re.compile(r"[A-Za-z0-9_-]+")


def toml_line(value: Any) -> str:
    """A value as its file writes it, TOML on one line — `"bias"`, `4`, `{value = 0.1, unit = "m"}`,
    `[1, 2]`; a model by its fields — the one writer of a value from a file: a finding's `right` and
    `choices`, a value set apart in a sentence, and `persist`'s value on one line; `unset` for none,
    which TOML cannot write."""
    if hasattr(value, "model_dump"):
        value = value.model_dump()
    if value is None:
        return UNSET
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return _toml_text(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return repr(value)                        # `0.1`, `1e-09`, `inf` and `nan` alike, as TOML writes them
    if isinstance(value, Decimal):
        return str(value) if value.is_finite() else repr(float(value))
    if isinstance(value, Fraction):
        return _exact_decimal(value) or str(value)
    if isinstance(value, (datetime, date, time)):
        return value.isoformat()
    if isinstance(value, dict):
        return "{" + ", ".join(f"{toml_key(k)} = {toml_line(v)}" for k, v in value.items()) + "}"
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(toml_line(v) for v in value) + "]"
    return str(value)


def toml_key(key: Any) -> str:
    """A key as TOML writes it: bare where it may be, else quoted."""
    return str(key) if BARE.fullmatch(str(key)) else _toml_text(str(key))


def _toml_text(text: str) -> str:
    """A text as TOML writes it in a basic string: quoted, each character it cannot hold escaped."""
    return json.dumps(text, ensure_ascii=False).replace("\x7f", "\\u007f")


def file_number(value: Any, unit: str | None = None, gap: str = " ") -> str:
    """A number, with its unit after ``gap`` where it has one, in a file's form (core.md § 4) — the
    one writer of a number a file's text names, never as a person reads it: an exact number, a
    `Decimal` among them, as its exact decimal, `0.00005`; a whole number in its digits; a double as
    Python writes it; then its unit. A case's point in a file's provenance and a case's label are
    written so (models.md § 3; workflow.md § 7)."""
    held = value if isinstance(value, (float, Fraction)) else Fraction(value)
    return toml_line(held) + ("" if unit is None else gap + unit)


def _exact_decimal(value: Fraction) -> str | None:
    """An exact number's decimal, in a file's form (core.md § 4) — `1/40` is `0.025`, `-3/2` is
    `-1.5`, `5` is `5` — what `persist.exact_number` reads back as the same number; None for one with
    no decimal, whose denominator has a prime but 2 and 5, as 1/3: TOML has no `p/q`."""
    places = _places(value)
    if places is None:
        return None
    digits = str(abs(value.numerator) * 10 ** places // value.denominator).rjust(places + 1, "0")
    whole, part = digits[:len(digits) - places], digits[len(digits) - places:]
    return ("-" if value < 0 else "") + whole + ("." + part if places else "")


def _places(value: Fraction) -> int | None:
    """How many places ``value``'s decimal has after its point; None where it has no decimal."""
    rest, twos, fives = value.denominator, 0, 0
    while rest % 2 == 0:
        rest, twos = rest // 2, twos + 1
    while rest % 5 == 0:
        rest, fives = rest // 5, fives + 1
    return max(twos, fives) if rest == 1 else None


# ---------------------------------------------------------------- numbers, read and written one way (core.md § 12)

@dataclass(frozen=True)
class Complex:
    """An exact complex number, the one in femkit (core.md § 12): its real and imaginary parts, each
    a rational, with exact arithmetic — a material's complex data, a definition's complex value, a
    complex number the store holds (`stored`)."""

    re: Fraction
    im: Fraction = Fraction(0)

    @staticmethod
    def of(value: Any) -> "Complex":
        """``value`` as a `Complex`: a rational, a whole number or a decimal as itself. A binary
        float is never taken — it is not exact (core.md § 11) — nor anything else: a `TypeError`."""
        if isinstance(value, Complex):
            return value
        if isinstance(value, bool) or not isinstance(value, (int, Fraction, Decimal)):
            raise TypeError(f"{value!r} is no exact number: a binary float, or anything but a rational, is never taken")
        return Complex(Fraction(value))

    def __add__(self, other: Any) -> "Complex":
        o = Complex.of(other)
        return Complex(self.re + o.re, self.im + o.im)

    __radd__ = __add__

    def __neg__(self) -> "Complex":
        return Complex(-self.re, -self.im)

    def __sub__(self, other: Any) -> "Complex":
        return self + -Complex.of(other)

    def __rsub__(self, other: Any) -> "Complex":
        return Complex.of(other) - self

    def __mul__(self, other: Any) -> "Complex":
        o = Complex.of(other)
        return Complex(self.re * o.re - self.im * o.im, self.re * o.im + self.im * o.re)

    __rmul__ = __mul__

    def __truediv__(self, other: Any) -> "Complex":
        o = Complex.of(other)
        size = o.re * o.re + o.im * o.im
        if size == 0:
            raise ZeroDivisionError("division by zero")
        return Complex((self.re * o.re + self.im * o.im) / size, (self.im * o.re - self.re * o.im) / size)

    def __rtruediv__(self, other: Any) -> "Complex":
        return Complex.of(other) / self

    def conjugate(self) -> "Complex":
        return Complex(self.re, -self.im)


def stored(value: int | float | complex) -> Fraction | Complex:
    """A number the one store holds, read exactly, by the one rule (core.md § 12): a whole number as
    itself; a double as its shortest decimal — the decimal Python's `repr` writes, which reads back as
    the same double, so the double nearest 0.1 is 1/10, never its whole binary expansion; a complex
    number part by part, as a `Complex`. numpy's numbers are read as Python's. It takes what the store
    holds alone: anything else is a `TypeError`, an exact number among them, a fraction, which it would
    round through a double."""
    if isinstance(value, bool):
        raise TypeError(f"{value!r} is a truth value, which the store holds as no number")
    if isinstance(value, numbers.Integral):
        return Fraction(int(value))
    if isinstance(value, numbers.Rational):
        raise TypeError(f"{value!r} is exact already, and the store holds no fraction: it is never read through a "
                        f"double")
    if isinstance(value, numbers.Real):
        return Fraction(repr(float(value)))
    if isinstance(value, numbers.Complex):
        return Complex(stored(value.real), stored(value.imag))
    raise TypeError(f"{value!r}, of type {type(value).__name__}, is no number the store holds")


#: The sizes a number that is not whole is written plain between: from 0.0001 up to below 10 000 —
#: beyond a couple of thousands the eye no longer reads a plain decimal at first glance; outside,
#: with an exponent (the person, 2026-12-17; core.md § 12).
PLAIN = (Fraction(1, 10_000), Fraction(10_000))


def number_text(value: Any, unit: str = "1") -> str:
    """The one writer of a number a person reads (core.md § 12) — never of a number in a file: a
    whole number by its type, an `int`, a count, in its plain digits at any size, `25000`; every other
    number, a measured value, exactly, in its shortest form, by its size whatever its fractional part:
    plain from 0.0001 up to below 10 000, `0.025`, `2000`, else with an exponent as Python writes one,
    `1.602176634e-19`, `2e+14`; one with no decimal as `p/q`, `1/3`; a double as `stored` reads it, its
    shortest decimal; a complex one its real part, then `+` or `-` and its imaginary part's size
    followed by `i`, `1.5 - 0.25i`, `(1/7)i` for a part with no decimal — then its unit after a space,
    a plain number's, `1`, never written. Its digits read back as exactly the number held."""
    if isinstance(value, numbers.Integral) and not isinstance(value, bool):
        said = str(int(value))                       # a whole number by its type, a count: its plain digits
        return said if unit == "1" else f"{said} {unit}"
    held = _exact(value)
    if held is None:                                 # `inf`, `nan`: no number the store reads exactly
        said = repr(float(value)) if isinstance(value, (numbers.Real, Decimal)) else repr(complex(value))
    elif isinstance(held, Complex):
        imag = _real_text(abs(held.im))
        said = f"{_real_text(held.re)} {'-' if held.im < 0 else '+'} " + \
            (f"({imag})" if "/" in imag else imag) + "i"
    else:
        said = _real_text(held)
    return said if unit == "1" else f"{said} {unit}"


def _exact(value: Any) -> Fraction | Complex | None:
    """``value`` as an exact number: a `Complex` and a `Fraction` as themselves, a `Decimal` as the
    decimal it states, every other number by `stored`; None for a number that is not finite."""
    if isinstance(value, (Fraction, Complex)):
        return value
    if isinstance(value, Decimal):
        return Fraction(value) if value.is_finite() else None
    if not isinstance(value, numbers.Integral) and not cmath.isfinite(complex(value)):
        return None
    return stored(value)


def _real_text(value: Fraction) -> str:
    """A measured value, real and exact, as a person reads it (`number_text`): by its size, whatever
    its fractional part — plain from 0.0001 up to below 10 000, and zero; with an exponent outside;
    `p/q` where it has no decimal."""
    places = _places(value)
    if places is None:
        return f"{value.numerator}/{value.denominator}"
    if value == 0 or PLAIN[0] <= abs(value) < PLAIN[1]:
        return _exact_decimal(value)
    digits = str(abs(value.numerator) * 10 ** places // value.denominator).rstrip("0")
    point = len(str(abs(value.numerator) * 10 ** places // value.denominator)) - places - 1   # its exponent
    mantissa = digits[0] + ("." + digits[1:] if len(digits) > 1 else "")
    return f"{'-' if value < 0 else ''}{mantissa}e{'-' if point < 0 else '+'}{abs(point):02d}"


def from_home(path: str | PurePath) -> str:
    """A path as a person reads it: under the home folder, written from `~`."""
    shown, home = str(path), str(Path.home())
    return "~" + shown[len(home):] if shown == home or shown.startswith(home + "/") else shown


def word(value: Any) -> str:
    """One word of a command line, quoted for the shell only when it needs it; a placeholder
    (`{ranks}`) is part of the template, written as it is typed."""
    shown = str(value)
    bare, at = [], 0
    for p in parsed(shown):   # a placeholder of a template stands for one shell-safe word
        safe = p.name.isidentifier() and p.argument is None and not p.optional
        bare += [shown[at:p.span[0]], "x" if safe else shown[p.span[0]:p.span[1]]]
        at = p.span[1]
    bare = "".join(bare) + shown[at:]
    return shown if shlex.quote(bare) == bare else shlex.quote(shown)


def typed(words: Iterable[Any]) -> str:
    """A command line's words as a person types them: each a `word`, joined by spaces."""
    return " ".join(word(w) for w in words)
