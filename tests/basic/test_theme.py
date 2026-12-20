"""The person's theme over femkit's (web.md § 10.3; config.md § 3.3; ADR 0029): `config theme`, the
three files `config init` writes to copy, and the colour-blind preset."""

from __future__ import annotations

import itertools
import json
import math
from pathlib import Path

import pytest

from tests import kit
from tests.kit import apply, planned, rewrite, run
from femkit import page, registry
from femkit.config import settings
from femkit.core import dirs, paths, persist
from femkit.core.schema import DefinitionError
from femkit.definitions import theme as themes


def _root() -> Path:
    """The folder of definitions a command's context reads: the shipped one, or the test's own copy."""
    return kit.ctx().definitions


#: Every key `config init` measures, given, so no measurement runs (basic tier).
GIVEN = {"cuda_architectures": ["80"]}


def _theme(text: str) -> Path:
    """The person's theme.toml, written as they write it, in the config folder of the test's own home."""
    file = dirs.config_dir() / "theme.toml"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")
    return file


def _changes(file: Path) -> themes.Sheet:
    """What the person's theme at ``file`` changes of femkit's tokens, as data: the sheet of the theme
    laid over femkit's, each property it changes (`Sheet.changed`) — what `config theme` writes as the
    custom properties' text it answers the page."""
    laid = themes.laid(file.read_text(encoding="utf-8"), file, _root())
    return themes.sheet(laid.theme).changed(themes.sheet(themes.load(_root())))


# ------------------------------------------------------------------ config theme

def test_config_theme_lays_the_persons_file_over_femkits_entry_by_entry_each_finding_at_its_line():
    """Fails if `config theme` takes the person's whole file or none of it where one entry is wrong,
    or says a wrong entry at no key or line, or without what would be right there: a name femkit's
    theme does not hold, with the names its table may still take, the closest first — a colour the
    file gives for one scheme among them, which may still take another; a value the
    model refuses — one value right (`schema`), one of a closed list (a scheme's name), no colour, off
    the grid — each a finding at its key and line, with the one value or the choices, that entry
    left out and femkit's value kept, every other entry taken; a contrast the person's values break a
    warning, the value drawn as written; and what it answers the page — the custom properties' text —
    holding what the file changes, one scheme of one colour changing that scheme alone, and nothing
    it does not change (web.md § 10.3: "`[color.named] section-mesh = { light = "#0072b2" }` changes
    one colour in one scheme, and every key it does not set keeps femkit's value"; "Each finding
    carries its line"; "An entry with a finding is left out, and femkit's value is kept there";
    core.md § 10: "A finding says where it is, and what would be right"; § 2: an unknown key's
    "choices are the keys its table may still take, the closest first")."""
    file = _theme('schema = 2\n'                              # line 1: one value is right
           '[color.named]\n'
           'section-mesh = { light = "#0072b2" }\n'          # line 3: one scheme of one colour
           'section-msh = { dark = "#56b4e9" }\n'            # line 4: no colour of femkit's theme
           'canvas = { dark = "smoke" }\n'                    # line 5: no colour
           'text-faint = { light = "#d0d0d0" }\n'            # line 6: too faint on its surfaces
           '\n[schemes.dark]\n'
           'scheme = "drak"\n'                                # line 9: outside its closed list
           '\n[space]\n'
           '3 = 14\n'                                         # line 12: off the 4 px grid
           '4 = 20\n')                                        # line 13: on it
    result = run("config.theme")
    found = {(i.code, i.key): i for i in result.issues}
    unknown = found[("not-in-theme", "color.named.section-msh")]
    assert (unknown.severity, unknown.line, unknown.right, unknown.choices[0]) == ("error", 4, None, "section-mesh")
    one = found[("bad-value", "schema")]
    assert (one.line, one.right, one.choices) == (1, "3", ())
    listed = found[("bad-value", "schemes.dark.scheme")]
    assert (listed.line, listed.right, listed.choices) == (9, None, ('"dark"', '"light"'))
    assert (found[("bad-value", "color.named.canvas.dark")].line, found[("bad-value", "space.3")].line) == (5, 12)
    low = found[("low-contrast", "color.named.text-faint")]
    assert (low.severity, low.line) == ("warning", 6)
    assert {v.key: v.value for v in result.values} == {"color.named.section-mesh.light": '"#0072b2"',
                                                       "color.named.text-faint.light": '"#d0d0d0"', "space.4": "20"}
    changes = _changes(file)
    assert result.css and (changes.common, changes.reduced) == ({"--space-4": "20px"}, {})
    assert {scheme: held for scheme, held in changes.colours.items() if held} == {    # the light scheme alone
        "light": {"--color-section-mesh": "#0072b2", "--color-text-faint": "#d0d0d0"}}


def test_a_palette_colour_changed_changes_every_colour_named_by_it_and_a_duration_stays_none_under_reduced_motion():
    """Fails if `config theme` answers only the keys the person wrote, missing what follows from them:
    a colour of the palette changed changes every named colour that names it, in every scheme that
    does; and a duration changed would outrank reduced motion's none, the person's sheet standing
    after femkit's (web.md § 10.3: "what the person's file changes … under the selectors `tokens.css`
    gives each scheme"; § 10.1: motion "honours reduced motion")."""
    shipped = themes.load(_root())
    file = _theme('[color.scale]\nemerald-700 = "#006b4f"\n\n[motion.duration]\nbase = 240\n')
    assert run("config.theme").css
    changes = _changes(file)
    named = {(scheme, f"--color-{n}") for n, shades in shipped.color.named.items()
             for scheme, shade in shades.items() if shade == "emerald-700"}
    assert named and {(scheme, k): v for scheme, held in changes.colours.items() for k, v in held.items()} == \
        {pair: "#006b4f" for pair in named}
    assert (changes.common["--motion-base"], changes.reduced) == ("240ms", {"--motion-base": "0ms"})


@pytest.mark.parametrize("text, code", [
    ("", None),                                    # an empty file: nothing laid
    ("[color.named\n", "not-toml"),               # not TOML: nothing laid
    (b"[color.named]\ncanvas = { light = \"\xff\" }\n", "not-text"),    # no text: nothing laid, no defect
])
def test_a_theme_that_lays_nothing_draws_femkits_and_says_why(text, code):
    """Fails if a theme.toml that is not TOML, or not text, lays part of itself or ends `config theme` as
    a defect, or says nothing of why the page draws femkit's theme, each by its own finding; or one that
    is absent is said to be read (web.md § 10.3: "a file that is not TOML lays nothing, a finding
    `not-toml`, and one that is not UTF-8 text nothing either, a finding `not-text`"; config.md § 3.3:
    "absent, the page draws femkit's theme")."""
    absent = run("config.theme")
    assert (absent.present, absent.css, absent.values) == (False, "", [])
    if isinstance(text, bytes):
        _theme("").write_bytes(text)
    else:
        _theme(text)
    result = run("config.theme")
    assert (result.present, result.css, result.values) == (True, "", [])
    assert [i.code for i in result.issues] == ([code] if code else [])


# ------------------------------------------------------------------ the three files to copy

def test_config_init_writes_the_three_files_to_copy_where_absent_or_differing_and_nothing_twice():
    """Fails if `config init` leaves out a file to copy, writes one that holds what femkit gives again —
    so a `config init` with nothing to change has steps — or keeps one the person changed, which then
    no longer restores femkit's defaults; or says not which it created, kept or rewrote (config.md
    § 3.2: "Each is written only where it is absent or differs from what the checkout gives, and
    reported `created`, `kept` or `rewritten`, so a `config init` with nothing to change has an empty
    plan")."""
    names = ["config.toml.default", "theme.toml.default", "theme-colorblind.toml.default"]
    first = apply("config.init", **GIVEN)
    assert {Path(d.file).name: d.status for d in first.defaults} == dict.fromkeys(names, "created")
    assert persist.read_text(dirs.config_dir() / "config.toml.default") == settings.template_text(_root())
    assert planned("config.init", **GIVEN)[1].steps == ()
    (dirs.config_dir() / "theme.toml.default").write_text("# mine\n", encoding="utf-8")
    plan = planned("config.init", **GIVEN)[1]
    assert [s.id for s in plan.steps] == ["default:theme.toml.default"]
    again = apply("config.init", **GIVEN)
    assert {Path(d.file).name: d.status for d in again.defaults} == {
        "config.toml.default": "kept", "theme.toml.default": "rewritten", "theme-colorblind.toml.default": "kept"}
    assert persist.read_text(dirs.config_dir() / "theme.toml.default") == themes.template(_root())
    assert not (dirs.config_dir() / "theme.toml").exists()       # the person's theme: never written by femkit


def test_every_key_of_each_theme_default_file_is_a_key_of_the_theme_under_its_help():
    """Fails if `theme.toml.default` or `theme-colorblind.toml.default` holds a key femkit's theme does
    not — a person copying it would be told it is no key — or a key under another help than femkit's
    theme gives it, or a colour the page names under none (web.md § 12, what tests hold: "every key
    of each theme `.default` file `config init` writes, as a key of the theme under its help"; ADR
    0029 decision 4)."""
    shipped = persist.read_text(themes.path(_root()))
    keys = {found.path for found in persist.key_comments(shipped) if not found.shown}
    helps = themes.helps(shipped)
    for text in (themes.template(_root()), themes.preset_template(_root())):
        written = [found for found in persist.key_comments(text)]
        assert written
        for found in written:
            if found.header:          # a table holding only tables, `[color]`, heads keys of the theme
                assert any(k[:len(found.path)] == found.path for k in keys), f"[{found.path}] heads no key of the theme"
            else:
                assert found.path in keys, f"{found.path} is no key of femkit's theme"
            assert found.comment == helps.get(found.path, ""), found.path
            if found.path[:2] == themes.NAMED and len(found.path) == 3:
                assert found.comment, f"{found.path} stands under no help"
    named = {found.path for found in persist.key_comments(themes.template(_root()))
             if found.path[:2] == themes.NAMED and not found.header}
    assert named == {(*themes.NAMED, n) for n in themes.load(_root()).color.named}     # the whole theme, every colour


def test_each_theme_default_file_opens_naming_a_chapter_the_manual_has():
    """Fails if the chapter of the manual the theme's templates name is no chapter the manual has,
    or if `theme.toml.default` or `theme-colorblind.toml.default` does not open naming it, as a
    file femkit writes for the person to keep opens (core.md § 2: "the head of a file that femkit
    ships or writes with each key under its help"; "A test holds every such chapter to one the
    manual has"; projects.md § 7: "the theme's templates that `config init` writes" open "the same
    way"; docs/README.md § 3.1, M5)."""
    from femkit.core.schema import MANUAL_DIR, help_findings
    assert (paths.checkout() / MANUAL_DIR / themes.MANUAL).is_file(), themes.MANUAL
    for text in (themes.template(_root()), themes.preset_template(_root())):
        head = [f for f in help_findings(text, themes.Theme, manual=themes.MANUAL) if (f.line, f.key) == (None, "")]
        assert head == [], head


def test_each_theme_default_file_copied_to_theme_toml_draws_what_it_promises():
    """Fails if `theme.toml.default`, copied to theme.toml, changes anything of femkit's theme — it is
    every entry commented out — or `theme-colorblind.toml.default`, copied, draws other than the preset,
    or either is said to hold a finding: copying one is how the person starts from it, or goes back to
    femkit's (config.md § 3.3: "the person copies it to `theme.toml` to start from femkit's theme, or to
    go back to it")."""
    apply("config.init", **GIVEN)
    for name in ("theme.toml.default", "theme-colorblind.toml.default"):
        _theme(persist.read_text(dirs.config_dir() / name))
        result = run("config.theme")
        assert result.issues == [], name
        laid = themes.laid(persist.read_text(dirs.config_dir() / "theme.toml"), dirs.config_dir() / "theme.toml",
                           _root())
        wanted = themes.load(_root()) if name == "theme.toml.default" else themes.load_preset(_root())
        assert laid.theme == wanted, name
        assert (result.css == "") == (name == "theme.toml.default"), name


# ------------------------------------------------------------------ the colour-blind preset

#: Machado, Oliveira and Fernandes (2009), "A Physiologically-based Model for Simulation of Color
#: Vision Deficiency", IEEE Trans. Vis. Comput. Graphics 15(6), 1291–1298: each deficiency at full
#: severity (1.0), a matrix applied to linear sRGB (testing.md § 3).
MACHADO = {
    "protanopia": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216),
                   (-0.003882, -0.048116, 1.051998)),
    "deuteranopia": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413),
                     (-0.011820, 0.042940, 0.968881)),
}
#: The least CIEDE2000 colour difference two colours of one held set keep for a person with
#: protanopia or deuteranopia, in each scheme: 10 — measured on femkit's own theme, whose block words,
#: the set it tells apart least widely of those it means to read at a glance, stand at least ΔE₀₀
#: 10.2 apart for a person with normal vision (`needs attention` and `failed`, light scheme): the
#: preset tells each set apart for a colour-blind person at least as well as femkit's own theme tells
#: its block words apart for anyone. The preset as shipped keeps every pair at 11.9 or more.
LEAST = 10.0


def _linear(hex_: str) -> tuple[float, ...]:
    def channel(c: int) -> float:
        s = c / 255
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4
    return tuple(channel(int(hex_[i:i + 2], 16)) for i in (1, 3, 5))


def _seen(hex_: str, deficiency: str | None) -> tuple[float, float, float]:
    """A colour as CIELAB (D65) under ``deficiency``'s simulation — none: as it is — each simulated
    channel clipped to the gamut."""
    rgb = _linear(hex_)
    if deficiency is not None:
        m = MACHADO[deficiency]
        rgb = tuple(min(1.0, max(0.0, sum(m[i][j] * rgb[j] for j in range(3)))) for i in range(3))
    r, g, b = rgb
    xyz = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b, 0.2126729 * r + 0.7151522 * g + 0.0721750 * b,
           0.0193339 * r + 0.1191920 * g + 0.9503041 * b)

    def f(t: float) -> float:
        return t ** (1 / 3) if t > (6 / 29) ** 3 else t / (3 * (6 / 29) ** 2) + 4 / 29
    fx, fy, fz = (f(v / white) for v, white in zip(xyz, (0.95047, 1.0, 1.08883)))
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def _de00(one: tuple[float, float, float], two: tuple[float, float, float]) -> float:
    """CIEDE2000 (CIE 142-2001), as Sharma, Wu and Dalal (2005, Color Res. Appl. 30(1), 21–30) give it,
    k_L = k_C = k_H = 1."""
    (l1, a1, b1), (l2, a2, b2) = one, two
    c_bar = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2
    g = 0.5 * (1 - math.sqrt(c_bar ** 7 / (c_bar ** 7 + 25 ** 7)))
    a1, a2 = (1 + g) * a1, (1 + g) * a2
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    h1 = math.degrees(math.atan2(b1, a1)) % 360 if c1 else 0.0
    h2 = math.degrees(math.atan2(b2, a2)) % 360 if c2 else 0.0
    dh = 0.0 if c1 * c2 == 0 else (h2 - h1 if abs(h2 - h1) <= 180 else h2 - h1 - 360 if h2 > h1 else h2 - h1 + 360)
    dl, dc, dhh = l2 - l1, c2 - c1, 2 * math.sqrt(c1 * c2) * math.sin(math.radians(dh / 2))
    l_bar, c_bar = (l1 + l2) / 2, (c1 + c2) / 2
    h_bar = h1 + h2 if c1 * c2 == 0 else (h1 + h2) / 2 if abs(h1 - h2) <= 180 else \
        (h1 + h2 + 360) / 2 if h1 + h2 < 360 else (h1 + h2 - 360) / 2
    t = 1 - 0.17 * math.cos(math.radians(h_bar - 30)) + 0.24 * math.cos(math.radians(2 * h_bar)) \
        + 0.32 * math.cos(math.radians(3 * h_bar + 6)) - 0.20 * math.cos(math.radians(4 * h_bar - 63))
    rc = 2 * math.sqrt(c_bar ** 7 / (c_bar ** 7 + 25 ** 7))
    sl = 1 + 0.015 * (l_bar - 50) ** 2 / math.sqrt(20 + (l_bar - 50) ** 2)
    sc, sh = 1 + 0.045 * c_bar, 1 + 0.015 * c_bar * t
    rt = -math.sin(math.radians(60 * math.exp(-((h_bar - 275) / 25) ** 2))) * rc
    return math.sqrt((dl / sl) ** 2 + (dc / sc) ** 2 + (dhh / sh) ** 2 + rt * (dc / sc) * (dhh / sh))


def test_the_colour_difference_is_ciede2000_as_its_published_pairs_give_it():
    """Fails if the measure the preset is held to is not CIEDE2000: three of the pairs Sharma, Wu and
    Dalal (2005) publish to check an implementation, with their published differences (their table 1,
    pairs 1, 7 and 17) — a wrong measure would pass or fail the preset for no reason (testing.md § 3)."""
    for one, two, published in [((50.0, 2.6772, -79.7751), (50.0, 0.0, -82.7485), 2.0425),
                                ((50.0, 0.0, 0.0), (50.0, -1.0, 2.0), 2.3669),
                                ((50.0, 2.5, 0.0), (73.0, 25.0, -18.0), 27.1492)]:
        assert round(_de00(one, two), 4) == published


def _held_sets(declared) -> dict[str, list[str]]:
    """Each set of colours that carries meaning by its colour alone, read from the page declaration's
    own declarations (web.md § 10.3): each section's — which the stages made from it wear — each
    wire's, a part kind's or a category of files', and each block word's — never listed again here."""
    return {"sections": [c.colour for c in declared.sections.values()],
            "wires": sorted({c.colour for c in declared.wires.values()} | set(declared.files.values())),
            "block words": list(declared.shows.values())}


def test_the_colour_blind_preset_keeps_every_colour_of_each_held_set_apart_under_protanopia_and_deuteranopia():
    """Fails if, with the colour-blind preset laid over femkit's theme, two colours of one set the page
    tells apart by colour alone — sections, which stages wear, what wires carry, block words — fall under
    `LEAST` apart for a person with protanopia or deuteranopia, in either scheme; or the preset gives two
    of a set one colour where femkit's theme gives them one meaning — two artifacts of one kind one
    wire's — in two colours (web.md § 10.3; testing.md § 3: "holds
    every pair within one set, in each scheme, to a CIEDE2000 colour difference … of at least a stated
    minimum"). Members femkit's theme gives one colour are one colour of the set."""
    shipped, preset = themes.load(_root()), themes.load_preset(_root())
    for name, tokens in _held_sets(page.load(registry.operations(), _root())).items():
        for scheme in shipped.schemes:
            meaning: dict[str, set[str]] = {}
            for token in tokens:
                meaning.setdefault(shipped.color.value(token, scheme), set()).add(preset.color.value(token, scheme))
            assert all(len(c) == 1 for c in meaning.values()), (name, scheme, meaning)
            colours = [next(iter(c)) for c in meaning.values()]
            for deficiency in MACHADO:
                for one, two in itertools.combinations(colours, 2):
                    apart = _de00(_seen(one, deficiency), _seen(two, deficiency))
                    assert apart >= LEAST, f"{name}, {scheme}, {deficiency}: {one} and {two} are {apart:.1f} apart"


@pytest.mark.parametrize("old, new, where", [
    ('section-mesh = { light = "#1b6894"', 'section-mesh = { light = "#9ecbe0"', "color.contrast.graphic.section-mesh[0]"),
    ('section-mesh = { light', 'section-msh = { light', "color.named.section-msh"),         # no colour of the theme
])
def test_the_preset_is_refused_where_it_names_no_colour_of_the_theme_or_breaks_a_contrast(definitions, old, new, where):
    """Fails if the shipped preset loads while it names a colour femkit's theme does not, or puts a pair
    of the declaration under its contrast: a person copying it would be told of a key that is none, or
    draw a colour they cannot see on its surface (web.md § 10.3: "The preset holds every contrast pair of
    the declaration. It is a file of the theme's own format, read by the one theme model and loaded by
    `schema check`"; definitions.md § 2.3)."""
    rewrite(definitions / "web" / "colorblind.toml", old, new)
    with pytest.raises(DefinitionError) as refused:
        themes.load_preset(_root())
    assert where in [p.path for p in refused.value.problems]


# ------------------------------------------------------------------ a page newer than its server

def test_the_bundle_carries_the_digest_of_the_declaration_and_schemas_it_was_built_from(definitions):
    """Fails if the digest the bundle carries stays the same when the declaration or the schemas
    change — a page built from another declaration would draw against a server it cannot trust,
    saying nothing (web.md § 9.1: "The bundle carries the digest of the declaration and schemas it
    was built from")."""
    from femkit import reference
    before = page.load(registry.operations(), _root())   # femkit's start: what the schemas read of the registry
    schemas = reference.page_schemas()
    held = page.bundle(before, schemas)
    other = json.dumps({**json.loads(schemas), "$comment": "another build"})
    assert held["digest"] == page.digest(before, schemas) != page.digest(before, other)
    rewrite(definitions / "web" / "page.toml", 'first = "Projects"', 'first = "All projects"')
    after = page.bundle(page.load(registry.operations(), _root()), schemas)
    assert after["digest"] != held["digest"]
