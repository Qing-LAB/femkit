"""The message renderer (core.md § 12): a sentence a person reads — a refusal's, a finding's, a
file's problem's, and femkit's own, read from its tables of words — held as its template and its
values, kept apart, each value formed by its type, one form for each.

``say("{name} would lie inside the project {project}", name=name, project=inner.name)`` is the one
way a sentence is made: the template holds its words, each value a placeholder of the core's grammar
(`{name}`, core.md § 2.1, whose one reader, `parsed`, lies here), and each value is formed by its
type into pieces, each a text set apart or not. `--json` and the page receive the template and the
pieces as data; the sentence written whole, each set-apart piece between backticks, is what the
command line prints and a log holds (`str`).

Standard library alone, importing nothing of femkit's: it lies below every other module of the core,
and travels beside every program a run carries (`programs.toml`'s `beside`), as `process` and `clock`
do, so a stage program, an engine's parser and femkit itself form a value one way (framework.md § 1).
"""

from __future__ import annotations

import json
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
    name, formed by its type — a name or a word as it is, set apart; a value from a file, a number, a
    table, `true` or `false` as its file writes it, set apart and cut; a path from `~`, set apart;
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
    if isinstance(value, (bool, int, float, Decimal, Fraction, dict, date, time)) or hasattr(value, "model_dump"):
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
        if value.is_finite():
            return str(value)
        return number_text(Fraction(value)) or str(value)
    if isinstance(value, Fraction):
        return number_text(value) or str(value)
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


def number_text(value: Fraction) -> str | None:
    """An exact number's decimal text, exactly — `1/40` is `0.025`, `-3/2` is `-1.5`, `5` is `5` —
    what `persist.exact_number` reads back as the same number; None for one with no decimal, whose
    denominator has a prime but 2 and 5, as 1/3."""
    rest, twos, fives = value.denominator, 0, 0
    while rest % 2 == 0:
        rest, twos = rest // 2, twos + 1
    while rest % 5 == 0:
        rest, fives = rest // 5, fives + 1
    if rest != 1:
        return None
    places = max(twos, fives)
    digits = str(abs(value.numerator) * 10 ** places // value.denominator).rjust(places + 1, "0")
    whole, part = digits[:len(digits) - places], digits[len(digits) - places:]
    return ("-" if value < 0 else "") + whole + ("." + part if places else "")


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
