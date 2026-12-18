"""The page's theme (web.md §§ 10.1, 10.3): every design value of the page under one model,
`Theme`, and its one writer of the tokens as custom properties.

The model reads femkit's shipped theme, `web/theme.toml`; the colour-blind preset, `web/colorblind.toml`,
laid over it; and the person's `<config>/theme.toml`, laid over it key by key — the one declared
overlay of a shipped file by a person's (ADR 0029). It lies here, below the `config` domain, which
reads the person's file, and the page declaration, which binds its words to the tokens; each
shipped file read under ``root``, the folder of definitions the operation's context holds
(definitions.md § 2.2). Each named colour's help is the comment directly above it, read as a
template's is (`persist.key_comments`); the two templates `config init` writes for the person to
copy, `theme.toml.default` and `theme-colorblind.toml.default`, are written from the shipped files
under those helps (`template`, `preset_template`), and femkit never reads them."""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal, Mapping

import tomlkit
from pydantic import Field, ValidationError, model_validator

from femkit.core import commandline, persist
from femkit.core.issues import Issue
from femkit.core.persist import Inline, Key, CommentedKey, commented_text, key_comments, key_line
from femkit.core.schema import (DefinitionError, Model, closest, key_path, meant, parse_text, pointer, problems, refuse,
                                 render)
from femkit.core.sentence import Sentence, number_text, numeral, say

#: A design token's name within its namespace: lower case, words joined by `-`.
TOKEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
#: A colour as the theme writes it: `#rrggbb`, or `#rrggbbaa` with its opacity.
HEX = re.compile(r"#[0-9a-f]{6}(?:[0-9a-f]{2})?")
#: The grid every space sits on, in px (web.md § 10.1: "Spacing is a 4px grid").
GRID = 4
#: WCAG 2.2's level AA contrast (https://www.w3.org/TR/WCAG22/): 4.5:1 for text against its
#: surface (success criterion 1.4.3), 3:1 for a graphic or a part of a control that must be seen
#: (1.4.11) — a block's word colour, a group's accent.
AA = {"text": Decimal("4.5"), "graphic": Decimal("3")}
#: The attribute of the document's root that names the scheme a person chose (web.md § 10.2): none
#: while the system's is followed. The page reads its name from the generated bundle; "theme" names
#: the design-value file alone.
CHOSEN = "data-scheme"
#: The namespace of the theme's opacities among its colour tokens: `--color-opacity-<name>`.
OPACITY = "opacity"
#: Where the colours the page names stand in the theme: `[color.named]`.
NAMED: Key = ("color", "named")


class Contrast(Model):
    """Each colour a person must read or see, with the surfaces it is drawn on: every pair meets
    WCAG 2.2 AA in both schemes (web.md § 10.2) — refused in femkit's theme where it does not, a
    warning in the person's (§ 10.3)."""

    text: dict[str, list[str]] = Field(default_factory=dict, description="each text colour with the surfaces it is "
                                                                          "read on: 4.5:1 (WCAG 2.2, 1.4.3)")
    graphic: dict[str, list[str]] = Field(default_factory=dict, description="each colour of a graphic — a block's "
                                          "word, a group's accent — with the surfaces it is seen on: 3:1 (WCAG 2.2, "
                                          "1.4.11)")


class Colors(Model):
    scale: dict[str, str] = Field(description="the palette the colours are chosen from, by name, each `#rrggbb`")
    named: dict[str, dict[str, str]] = Field(description="each colour the page uses, its light and its dark: a "
                                             "palette colour's name, or `#rrggbb[aa]`")
    opacity: dict[str, Decimal] = Field(default_factory=dict, description="each opacity, from 0 to 1: how much of what "
                                                                           "lies under a drawing shows through it")
    contrast: Contrast = Field(description="each colour you read or see, with the surfaces it must stand out on, to WCAG AA")

    def value(self, name: str, scheme: str) -> str:
        """The colour ``name`` gives in the scheme ``scheme``, as `#rrggbb[aa]`."""
        written = self.named[name][scheme]
        return self.scale.get(written, written)


class Scheme(Model):
    """One scheme of the page, light or dark (web.md § 10.2)."""

    scheme: Literal["light", "dark"] = Field(description="what the browser and the system call it")


def contrast(a: str, b: str) -> Decimal:
    """The contrast ratio of two opaque colours, by WCAG 2.2's relative luminance (its definition of
    "relative luminance" and "contrast ratio"): (L1 + 0.05) / (L2 + 0.05), L1 the lighter."""
    def luminance(hex_: str) -> float:
        def channel(c: int) -> float:
            s = c / 255
            return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4
        r, g, b = (channel(int(hex_[i:i + 2], 16)) for i in (1, 3, 5))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return Decimal(str(round((high + 0.05) / (low + 0.05), 4)))


Px = int        # a length, in CSS pixels
Ms = int        # a time, in milliseconds


class Type(Model):
    family: str = Field(description="the page's font, as a CSS font stack of fonts your system has")
    mono: str = Field(description="the font of code and of a file's text, as a CSS font stack")
    size: dict[str, Px] = Field(description="each type size, in px")
    weight: dict[str, int] = Field(description="each weight, as CSS writes it")
    leading: dict[str, Decimal] = Field(description="each line height, a multiple of the size")
    tracking: dict[str, Decimal] = Field(description="each letter spacing, in em")


class Motion(Model):
    duration: dict[str, Ms] = Field(description="each transition's length, in ms: none under reduced motion")
    easing: dict[str, str] = Field(description="each easing, as CSS writes it")
    timing: dict[str, Ms] = Field(description="each wait that is no animation, in ms — how long a notice stays, how "
                                              "often progress is read — kept under reduced motion")

    @model_validator(mode="after")
    def _apart(self) -> "Motion":
        refuse("Motion", [(("timing", n), say("a duration has this name: each is a token of its own"))
                          for n in self.timing if n in self.duration])
        return self


class ShadowPart(Model):
    """One layer of a shadow: its offset, blur and spread in px, and its colour."""

    x: Px = 0
    y: Px
    blur: Px
    spread: Px = 0
    color: str = Field(description="a colour the theme names, by its token's name")


class Layer(Model):
    """One plane of the page — the ground, a raised surface, an overlay, a dialog — its order and
    its elevation."""

    z: int = Field(description="its z-order: a plane above another is drawn over it")
    shadow: list[ShadowPart] = Field(default_factory=list, description="its soft elevation, layer by layer; none: flat")


class Theme(Model):
    """`femkit/data/web/theme.toml`: every design value of the page, under its namespace (web.md § 10.1)
    — and, in exactly its format, the colour-blind preset and the person's `theme.toml` (§ 10.3)."""

    schema_: Literal[3] = Field(alias="schema", description="the version of this file's format")
    schemes: dict[str, Scheme] = Field(min_length=1, description="the schemes, light and dark, by name, the first the "
                                                                 "default: each colour is given for each")
    color: Colors
    space: dict[str, Px] = Field(description="each space, in px, on the 4px grid")
    size: dict[str, Px] = Field(description="each size — a line's width, a radius, an icon, a control — in px")
    type: Type
    motion: Motion
    layer: dict[str, Layer] = Field(description="each plane of the page, by name")
    layout: dict[str, Px] = Field(description="each measure of the page's layout, in px: a panel's width, the least "
                                              "room a part needs, the diagram's spacing")

    @model_validator(mode="after")
    def _named(self) -> "Theme":
        """Each token named as a token is, each scale colour whole and opaque, each colour given for each
        scheme and resolving, each contrast pair two colours the theme names, each space on the grid, each
        shadow's colour the theme's. Whether a pair meets its contrast is `low_contrast`'s: refused in
        femkit's theme, a warning in the person's."""
        c = self.color
        names = [(("space", n), n) for n in self.space] + [(("size", n), n) for n in self.size] \
            + [(("layout", n), n) for n in self.layout] + [(("layer", n), n) for n in self.layer] \
            + [(("schemes", n), n) for n in self.schemes] + [(("color", "named", n), n) for n in c.named] \
            + [(("color", "scale", n), n) for n in c.scale] + [(("color", "opacity", n), n) for n in c.opacity] \
            + [(("type", part, n), n) for part in ("size", "weight", "leading", "tracking")
               for n in getattr(self.type, part)] \
            + [(("motion", part, n), n) for part in ("duration", "easing", "timing") for n in getattr(self.motion, part)]
        problems_ = [(at, say("a token's name is lower case, its words joined by {mark}", mark="-")) for at, n in names
                     if not TOKEN.fullmatch(n)]
        problems_ += [(("color", "scale", n), say("{value} is no colour: a scale's colour is {form}", value=v,
                                                  form="#rrggbb"))
                      for n, v in c.scale.items() if not (HEX.fullmatch(v) and len(v) == 7)]
        problems_ += [(("color", "opacity", n), say("{value} is no opacity: one is from 0 to 1", value=v))
                      for n, v in c.opacity.items() if not 0 <= v <= 1]
        for n, shades in c.named.items():
            if set(shades) != set(self.schemes):
                problems_.append((("color", "named", n), say("a colour is given for each scheme: {schemes}",
                                                             schemes=list(self.schemes))))
            problems_ += [(("color", "named", n, side), say("{value} is neither a colour of the scale nor {form}",
                                                            value=v, form="#rrggbb[aa]"))
                          for side, v in shades.items() if not HEX.fullmatch(v) and v not in c.scale]
        for kind, pairs in (("text", c.contrast.text), ("graphic", c.contrast.graphic)):
            for fore, backs in pairs.items():
                problems_ += [(("color", "contrast", kind, fore, i), say("{missing} is no colour the theme names",
                                                                         missing=missing))
                              for i, back in enumerate(backs) if (missing := [n for n in (fore, back) if n not in c.named])]
        problems_ += [(("space", n), say("{value} is off the {grid} grid", value=f"{v} px", grid=f"{GRID} px"))
                      for n, v in self.space.items() if v % GRID]
        problems_ += [(("layer", n, "shadow", i, "color"), say("{color} is no colour of the theme", color=s.color))
                      for n, layer in self.layer.items() for i, s in enumerate(layer.shadow) if s.color not in c.named]
        refuse("Theme", problems_)
        return self


@dataclass(frozen=True)
class Low:
    """A pair of a colour and a surface under its WCAG AA contrast in one scheme, or not both opaque,
    which no contrast holds (web.md § 10.2)."""

    at: Key            # the pair's place in `[color.contrast]`
    fore: str
    back: str
    scheme: str
    a: str             # the colour, as the scheme gives it
    b: str             # the surface, likewise
    kind: str          # `text` or `graphic`

    @property
    def ratio(self) -> Decimal | None:
        """Their contrast; none where either is not opaque."""
        return contrast(self.a, self.b) if len(self.a) == len(self.b) == 7 else None

    @property
    def sentence(self) -> Sentence:
        """What the pair is, as a sentence: each colour with its value, and its contrast or why it has none."""
        pair = say("{fore} ({a}) on {back} ({b}) in the {scheme} scheme", fore=self.fore, a=self.a, back=self.back,
                   b=self.b, scheme=self.scheme)
        if self.ratio is None:
            return say("{pair} is held to a contrast, so both are opaque: {form}", pair=pair, form="#rrggbb")
        return say("{pair} is {ratio}:1, under WCAG AA's {aa}:1 for {what}", pair=pair, ratio=number_text(round(self.ratio, 2)),
                   aa=numeral(AA[self.kind]), what=say("text" if self.kind == "text" else "a graphic"))


def low_contrast(theme: Theme) -> list[Low]:
    """Every pair of `[color.contrast]` under WCAG AA in some scheme, or not both opaque, computed by
    `contrast`."""
    c, out = theme.color, []
    for kind, pairs in (("text", c.contrast.text), ("graphic", c.contrast.graphic)):
        for fore, backs in pairs.items():
            for i, back in enumerate(backs):
                for side in theme.schemes:
                    low = Low(("color", "contrast", kind, fore, i), fore, back, side, c.value(fore, side),
                              c.value(back, side), kind)
                    if low.ratio is None or low.ratio < AA[kind]:
                        out.append(low)
    return out


# ------------------------------------------------------------------ the shipped files

def path(root: Path) -> Path:
    """`web/theme.toml` under ``root``, the folder of definitions read: femkit's theme."""
    return root / "web" / "theme.toml"


def preset_path(root: Path) -> Path:
    """`web/colorblind.toml` under ``root``: the colour-blind preset (web.md § 10.3)."""
    return root / "web" / "colorblind.toml"


def helps(text: str) -> dict[Key, str]:
    """Each key and table header ``text`` writes, by its path, with its help — the comment directly
    above it, read as a template's help is (`persist.key_comments`); none where none is written."""
    return {found.path: found.comment for found in key_comments(text) if found.comment}


def _text(file: Path) -> str:
    text = persist.read_text(file)
    if text is None:
        raise DefinitionError(file, [("", say("there is no such file"))])
    return text


def _refused(theme: Theme) -> list[tuple[str, Sentence]]:
    """The pairs under their contrast, each a problem at its place: femkit's own theme, and its preset,
    are held to WCAG AA."""
    return [(key_path(low.at), low.sentence) for low in low_contrast(theme)]


def load(root: Path) -> Theme:
    """femkit's theme under ``root``, refused at the key of each problem — a colour that does not resolve, a pair of a
    text and its surface under WCAG AA, a space off the grid, a colour the page names that says not
    what it colours (web.md §§ 10.1–10.2)."""
    file = path(root)
    text = _text(file)
    data = parse_text(text, file)
    theme = _validated(data, file)
    said = helps(text)
    unsaid = [(key_path((*NAMED, n)), say("a colour the page names says what it colours: one sentence, its help, in "
                                          "the comment directly above it"))
              for n in theme.color.named if (*NAMED, n) not in said]
    refused = _refused(theme) + unsaid
    if refused:
        raise DefinitionError(file, refused)
    return theme


def _validated(data: dict, file: Path | str) -> Theme:
    try:
        return Theme.model_validate(data)
    except ValidationError as exc:
        raise DefinitionError(file, problems(Theme, data, exc.errors())) from None


def load_preset(root: Path) -> Theme:
    """femkit's theme under ``root`` with the colour-blind preset laid over it, refused where the preset sets what is no
    colour the theme names, where a value does not hold, or where a pair falls under its contrast: the
    preset holds every contrast pair of the declaration (web.md § 10.3)."""
    file = path(root)
    shipped = parse_text(_text(file), file)
    preset_file = preset_path(root)
    preset = parse_text(_text(preset_file), preset_file)
    entries, unknown = _entries(preset, shipped)
    refused = [(key_path(at), reason) for at, reason, _ in unknown]
    refused += [(key_path(at), say("the preset sets only colours the page names, under {table}",
                                   table="[color.named]"))
                for at, _ in entries if at[:len(NAMED)] != NAMED]
    if refused:
        raise DefinitionError(preset_file, refused)
    theme = _validated(_laid_over(shipped, entries), preset_file)
    refused = _refused(theme)
    if refused:
        raise DefinitionError(preset_file, refused)
    return theme


# ------------------------------------------------------------------ laying one file over another

def _entries(data: Mapping[str, Any], shipped: Mapping[str, Any], at: Key = ()) -> tuple[list, list]:
    """Each entry ``data`` sets, by its path — a table the shipped theme holds read key by key, so one
    scheme of one colour is an entry of its own — and each name the shipped theme does not hold, with
    why, what it most likely meant, and the names its table may still take, the closest first, as an
    unknown key of a model is said (core.md § 2): each the file does not set, or sets in part — a
    colour given for one scheme may still take another."""
    entries: list[tuple[Key, Any]] = []
    unknown: list[tuple[Key, Sentence, tuple[str, ...]]] = []
    free = [k for k, v in shipped.items() if k not in data
            or isinstance(v, dict) and isinstance(data[k], dict) and set(v) - set(data[k])]
    for name, value in data.items():
        here = (*at, name)
        if name not in shipped:
            noun = "colour" if at[:2] in (NAMED, ("color", "scale")) and len(at) == 2 else "key"
            ranked = closest(name, free)
            near = meant(name, ranked)
            unknown.append((here, say("{name} is no {noun} here{meant}", name=name, noun=say(noun),
                                      meant=near or say(": femkit's theme holds no such key")),
                            tuple(key_path((k,)) for k in ranked)))
        elif isinstance(value, dict) and isinstance(shipped[name], dict):
            more, missed = _entries(value, shipped[name], here)
            entries += more
            unknown += missed
        else:
            entries.append((here, value))
    return entries, unknown


def _laid_over(shipped: Mapping[str, Any], entries: list[tuple[Key, Any]]) -> dict:
    """The shipped theme's data with each entry set at its path."""
    laid = copy.deepcopy(dict(shipped))
    for at, value in entries:
        table = laid
        for name in at[:-1]:
            table = table[name]
        table[at[-1]] = value
    return laid


def _owner(problem: str, entries: list[tuple[Key, Any]]) -> int | None:
    """The entry a problem at the key path ``problem`` is about: the one whose path it lies at or in,
    or that lies in it."""
    for i, (at, _) in enumerate(entries):
        written = key_path(at)
        if problem == written or problem.startswith((written + ".", written + "[")) \
                or written.startswith(problem + "."):
            return i
    return None


@dataclass(frozen=True)
class Laid:
    """The theme the page draws once the person's file is laid over femkit's (web.md § 10.3): the theme,
    each entry taken, and each finding — an entry left out, or a pair under its contrast."""

    theme: Theme
    taken: list[tuple[Key, Any]] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)


def laid(text: str, file: Path, root: Path) -> Laid:
    """``text``, the person's `theme.toml` at ``file``, laid over femkit's theme under ``root`` key by key and checked
    by the one model (web.md § 10.3): a name femkit's theme does not hold, and a value the model
    refuses, each a finding at its key and line with what would be right there — the names its table
    may still take, the closest first; the one value, or the values, the model takes (core.md §§ 2,
    10) — that entry left out and femkit's value kept there,
    every other entry taken; a text that is not TOML lays nothing; a pair the person's values put
    under its contrast a warning, the theme used as written."""
    shipped_file = path(root)
    shipped = parse_text(_text(shipped_file), shipped_file)
    base = _validated(shipped, shipped_file)

    def at_key(severity: str, code: str, where: str, sentence: Sentence, right: str | None = None,
               choices: tuple[str, ...] = ()) -> Issue:
        return Issue(severity=severity, code=code, subject=where or str(file), sentence=sentence, file=str(file),
                     key=where or None, line=key_line(text, where) if where else None, right=right, choices=choices)

    try:
        data = parse_text(text, file)
    except DefinitionError as exc:
        (p, *_) = exc.problems
        return Laid(base, [], [Issue(severity="error", code="not-toml", subject=str(file), file=str(file),
                                     key=p.path or None, line=p.line,
                                     sentence=say("nothing of it is taken, femkit's theme is drawn: {reason}",
                                                  reason=p.reason))])
    entries, unknown = _entries(data, shipped)
    issues = [at_key("error", "not-in-theme", key_path(at), say("left out: {reason}", reason=reason), choices=choices)
              for at, reason, choices in unknown]
    while True:
        try:
            theme = Theme.model_validate(_laid_over(shipped, entries))
            break
        except ValidationError as exc:
            said = problems(Theme, _laid_over(shipped, entries), exc.errors())
            out = {}
            for p in said:
                owner = _owner(p.path, entries)
                if owner is None:              # a problem no entry of the person's makes: nothing taken
                    out = dict(enumerate(entries))
                    issues.append(at_key("error", "bad-value", p.path,
                                         say("nothing of the file is taken: {reason}", reason=p.reason),
                                         p.right, p.choices))
                    break
                out.setdefault(owner, p)
            else:
                issues += [at_key("error", "bad-value", key_path(entries[i][0]),
                                  say("left out, femkit's value kept: {reason}", reason=p.reason), p.right, p.choices)
                           for i, p in sorted(out.items())]
            entries = [e for i, e in enumerate(entries) if i not in out]
    set_by = {at[2]: key_path(at[:3]) for at, _ in entries if at[:2] == NAMED and len(at) >= 3}
    for low in low_contrast(theme):
        where = set_by.get(low.fore) or set_by.get(low.back) or ""
        issues.append(at_key("warning", "low-contrast", where, say("drawn as written: {pair}", pair=low.sentence)))
    return Laid(theme, entries, issues)


# ------------------------------------------------------------------ the tokens, as custom properties

class Sheet(Model):
    """A theme's tokens as data (web.md § 10.1), before they are written as CSS: each custom property
    the same in every scheme, each scheme's colours, and the durations reduced motion empties."""

    attribute: str = Field(description="the attribute naming the scheme chosen")
    default: str = Field(description="the scheme drawn while none is chosen and the system asks for no other")
    schemes: dict[str, str] = Field(description="each scheme's CSS `color-scheme`")
    common: dict[str, str] = Field(description="each custom property every scheme holds alike, by its name")
    colours: dict[str, dict[str, str]] = Field(description="each scheme's colour properties, by scheme")
    reduced: dict[str, str] = Field(description="each property reduced motion sets: every duration, none")

    def css(self, header: str) -> str:
        """The sheet as CSS, under ``header``, a comment: the default scheme's colours and every common
        property under the root; each other scheme under the system's preference while none is chosen,
        and when chosen; reduced motion. A selector given nothing is not written."""
        def block(selector: str, props: Mapping[str, str], indent: str = "") -> list[str]:
            if not props:
                return []
            return [f"{indent}{selector} {{", *(f"{indent}  {k}: {v};" for k, v in props.items()), f"{indent}}}", ""]

        def scheme(name: str) -> dict[str, str]:
            colours = self.colours.get(name, {})
            return {"color-scheme": self.schemes[name], **colours} if colours else {}

        lines = [f"/* {header} */", "", *block(":root", {**scheme(self.default), **self.common})]
        for name in self.schemes:
            if name == self.default:
                lines += block(f':root[{self.attribute}="{name}"]', scheme(name))
                continue
            inner = block(f":root:not([{self.attribute}])", scheme(name), "  ")
            lines += [f"@media (prefers-color-scheme: {self.schemes[name]}) {{", *inner[:-1], "}", ""] if inner else []
            lines += block(f':root[{self.attribute}="{name}"]', scheme(name))
        inner = block(":root", self.reduced, "  ")
        lines += ["@media (prefers-reduced-motion: reduce) {", *inner[:-1], "}", ""] if inner else []
        return "\n".join(lines).rstrip("\n") + "\n"

    def changed(self, before: "Sheet") -> "Sheet":
        """What this sheet changes of ``before``: each property whose value differs, in each scheme, and
        reduced motion's empty value of each duration it changes, so a duration changed is still none
        under reduced motion."""
        common = {k: v for k, v in self.common.items() if before.common.get(k) != v}
        return self.model_copy(update={
            "common": common,
            "colours": {s: {k: v for k, v in colours.items() if before.colours.get(s, {}).get(k) != v}
                        for s, colours in self.colours.items()},
            "reduced": {k: v for k, v in self.reduced.items() if k in common}})


def sheet(theme: Theme) -> Sheet:
    """A theme's tokens (web.md § 10.1): each value a custom property named by its namespace —
    `--color-*`, `--space-*`, `--size-*`, `--type-*`, `--motion-*`, `--layer-*`, `--layout-*` — each
    colour for each scheme, every duration none under reduced motion. The one writer of the tokens:
    `schema docs` writes femkit's into `tokens.css`, and `config theme` what the person's changes."""
    def px(prefix: str, values: Mapping[str, int]) -> dict[str, str]:
        return {f"--{prefix}-{n}": f"{v}px" for n, v in values.items()}

    def shadow(layer: Layer) -> str:
        return ", ".join(f"{s.x}px {s.y}px {s.blur}px {s.spread}px var(--color-{s.color})" for s in layer.shadow)

    t, m = theme.type, theme.motion
    common = {**{f"--color-{OPACITY}-{n}": str(v) for n, v in theme.color.opacity.items()},
              **px("space", theme.space), **px("size", theme.size),
              "--type-family": t.family, "--type-mono": t.mono, **px("type-size", t.size),
              **{f"--type-weight-{n}": str(v) for n, v in t.weight.items()},
              **{f"--type-leading-{n}": str(v) for n, v in t.leading.items()},
              **{f"--type-tracking-{n}": f"{v}em" for n, v in t.tracking.items()},
              **{f"--motion-{n}": f"{v}ms" for n, v in m.duration.items()},
              **{f"--motion-ease-{n}": v for n, v in m.easing.items()},
              **{f"--motion-{n}": f"{v}ms" for n, v in m.timing.items()},
              **{f"--layer-{n}": str(layer.z) for n, layer in theme.layer.items()},
              **{f"--layer-{n}-shadow": shadow(layer) for n, layer in theme.layer.items() if layer.shadow},
              **px("layout", theme.layout)}
    return Sheet(attribute=CHOSEN, default=next(iter(theme.schemes)),
                 schemes={n: k.scheme for n, k in theme.schemes.items()}, common=common,
                 colours={side: {f"--color-{n}": theme.color.value(n, side) for n in theme.color.named}
                          for side in theme.schemes},
                 reduced={f"--motion-{n}": "0ms" for n in m.duration})


# ------------------------------------------------------------------ the templates the person copies

#: The manual's chapter that explains the person's theme, by its file's name: each template's prose
#: names it by its title, its first heading (`schema.pointer`, core.md § 2).
MANUAL = "1-install.md"


def _written(item: Any, shown: bool) -> dict[str, Any]:
    """The entries a TOML document writes, as `commented_text` takes them: a table under its own header
    as a table, every other value on its key's line — shown commented out (``shown``), or set, a table
    written inline."""
    out: dict[str, Any] = {}
    for name, value in item.items():
        if isinstance(value, tomlkit.items.Table):
            out[name] = _written(value, shown)
            continue
        plain = value.unwrap() if hasattr(value, "unwrap") else value
        out[name] = CommentedKey(plain) if shown else Inline(plain) if isinstance(plain, dict) else plain
    return out


def template(root: Path) -> str:
    """`theme.toml.default` (web.md § 10.3): femkit's whole theme, every entry commented out under the
    help femkit's theme gives it, as a template shows a key it leaves unset (projects.md § 7) — copied to
    `theme.toml` it changes nothing, and each line uncommented changes that value alone."""
    text = _text(path(root))
    said = helps(text)
    return commented_text(_written(persist.toml_document(text), shown=True), said.get,
                          prose=_prose(root, "theme"))


def preset_template(root: Path) -> str:
    """`theme-colorblind.toml.default` (web.md § 10.3): the colour-blind preset, each colour it sets under
    the help femkit's theme gives it — copied to `theme.toml`, it is the theme the page draws."""
    said = helps(_text(path(root)))
    return commented_text(_written(persist.toml_document(_text(preset_path(root))), shown=False), said.get,
                          prose=_prose(root, "preset"))


def _prose(root: Path, template: str) -> str:
    """The prose at the head of the theme template ``template``, as the command line's declaration
    under ``root`` gives it (`commandline.toml`'s `[templates]`, api.md § 4; definitions.md § 2.2):
    each sentence both templates say written once there, and the chapter that explains the theme by
    its title (`schema.pointer`)."""
    words = commandline.load(root).templates
    return render(getattr(words, template), {"kept": words.kept, "back": words.back,
                                             "shows": render(words.shows, {"manual": pointer(MANUAL)})})
