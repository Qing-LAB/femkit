"""The page declaration (web.md § 8.1)."""

from __future__ import annotations

import os

import pytest

from pydantic import Field

from tests import kit
from tests.kit import laplace, rewrite  # noqa: F401 -- fixtures
from femkit import page, registry
from femkit.core.actions import Verb
from femkit.definitions import theme as themes
from femkit.core.operations import Result, operation
from femkit.core.schema import DefinitionError, Model
from femkit.core import actions, view
from femkit.core.sentence import say


def test_every_model_the_page_reads_has_a_name_no_other_has():
    """Fails if two models the page reads — the vocabulary, every registered operation's result, the
    page declaration — share a name: the page names each generated type by its model's name, so
    `schema docs` could not write the page's schemas, and the format pages could not be written
    (api.md § 2: "A type has one name across femkit"; web.md § 8.7)."""
    import json
    from femkit import reference
    registry.operations()                # femkit's start: what the schemas read of the registry, handed
    defined = json.loads(reference.page_schemas())["$defs"]
    assert not [name for name in defined if "__" in name]      # a name two models share is written prefixed


# ------------------------------------------------------------------ the theme (web.md § 10)

#: The light ground made white, so a pair on it is held at a contrast ratio known for white.
WHITE = ('canvas = { light = "slate-50"', 'canvas = { light = "#ffffff"')


@pytest.mark.parametrize("pair, colour, written, loads, where", [
    # text, 4.5:1: #767676 on white is 4.54:1, the lightest grey that meets it; #777777 is 4.48:1
    (('text-faint = ["canvas", "surface", "surface-raised"]', 'text-faint = ["canvas"]'),
     'text-faint = { light = "slate-500"', 'text-faint = { light = "#767676"', True, None),
    (('text-faint = ["canvas", "surface", "surface-raised"]', 'text-faint = ["canvas"]'),
     'text-faint = { light = "slate-500"', 'text-faint = { light = "#777777"', False,
     "color.contrast.text.text-faint[0]"),
    # a graphic, 3:1: #949494 on white is 3.03:1; #959595 is 2.99:1
    (('wire = ["canvas", "surface"]', 'wire = ["canvas"]'),
     'wire = { light = "slate-500"', 'wire = { light = "#949494"', True, None),
    (('wire = ["canvas", "surface"]', 'wire = ["canvas"]'),
     'wire = { light = "slate-500"', 'wire = { light = "#959595"', False, "color.contrast.graphic.wire[0]"),
])
def test_a_theme_pair_under_wcag_aa_is_refused_at_its_key_and_one_meeting_it_loads(definitions, pair, colour, written,
                                                                                   loads, where):
    """Fails if a pair of a colour and its surface just under WCAG 2.2 AA loads, or one just meeting it
    is refused — 4.5:1 for text (1.4.3), 3:1 for a graphic (1.4.11), held at the greys whose ratio on
    white is known on either side of each — so the theme's contrast would be computed or compared
    otherwise than WCAG's (web.md § 10.2: "Every pair of a text and its surface, and every card's
    word's colour on its card, meets WCAG AA contrast in both"; § 12: "each contrast pair, computed
    from `theme.toml`")."""
    theme = definitions / "web" / "theme.toml"
    for old, new in (WHITE, pair, (colour, written)):
        rewrite(theme, old, new)
    if loads:
        themes.load(definitions)
        return
    with pytest.raises(DefinitionError) as refused:
        themes.load(definitions)
    assert where in [p for p, _ in refused.value.problems]


# ------------------------------------------------------------------ the declaration, refused at load (web.md § 12)

#: The engine's context as the declaration writes it: its choices the list the study's chosen row holds.
WITHIN = 'within = "study"\nrows = "engines"\ndepends = ["study"]'


class Where(Model):
    where: str = Field(description="a context the page does not declare", json_schema_extra={"context": "galaxy"})


class Nothing(Result):
    @property
    def report(self) -> view.Report:
        return view.Report()


@operation(Verb("toy.where", Where, on_machine=False, effect="reads", manual=None), result=Nothing)
def toy_where(req: Where, ctx) -> Nothing:
    """An operation whose field takes a context the page does not declare."""
    return Nothing()


#: One case for each kind of check the declaration's load makes: the file changed (under `web/`),
#: what is there made what is written, and the key it is refused at.
CHANGED = [
    ("page.toml", 'document = "project.graph"', 'document = "study.prep"', "workspaces[0].document"),  # one that changes
    ("page.toml", 'rows = "studies"', 'rows = "nothing"', "context[1].rows"),                # no field of its result
    ("page.toml", 'shows = "issues"\ncontext = ["project"]', 'shows = "issues"\ncontext = ["galaxy"]',
     "workspaces[0].panels[1].context[0]"),                                                # a context undeclared
    ("page.toml", 'document = "project.graph"\ncontext = ["project"]',
     'document = "project.graph"\ncontext = ["project", "machine"]', "workspaces[0].context"),  # one its document takes not
    # within a context it does not depend on; a key holding no list; saying nothing where it holds no choice
    ("page.toml", WITHIN, 'within = "study"\nrows = "engines"\ndepends = ["project"]', "context[2].within"),
    ("page.toml", WITHIN, 'within = "study"\nrows = "name"\ndepends = ["study"]', "context[2].rows"),
    ("page.toml", f"{WITHIN}\nempty = ", f"{WITHIN}\n# empty = ", "context[2].empty"),
    ("page.toml", 'definition = "variable"\n', "", "kinds.object"),                         # an object type, no icon
    ("page.toml", 'together = "link"\n', 'together = "link"\nshape = "square"\n', "kinds.object"),  # an icon of no kind
    ("page.toml", '"needs attention" = "block-attention"\n', "", "shows"),                  # a word without its colour
    ("page.toml", 'command = "previous"', 'command = "next"', "shortcuts"),                 # a command bound to no key
    ("page.toml", 'mesh = "wire-mesh-file"\n', "", "files"),                                # a category, no colour
    ("page.toml", 'mesh = "wire-mesh-file"\n', 'mesh = "wire-mesh-file"\nplanet = "wire-mesh-file"\n',
     "files.planet"),                                                                       # a colour for no category
    ("../groups.toml", 'accent = "group-study"', 'accent = "group-studies"', "groups.study.accent"),  # a token the theme
    # lacks, refused at the table's own file
    ("page.toml", 'running = "accent"', 'running = "accent-soft"', "outcomes.running"),      # a token held to no contrast
    ("theme.toml", "\n3 = 12\n", "\n3 = 14\n", "space.3"),                                  # a space off the 4px grid
    ("theme.toml", 'canvas = { light = "slate-50", dark = "slate-950" }', 'canvas = { light = "slate-50" }',
     "color.named.canvas"),                                                                 # a colour not for each scheme
    ("theme.toml", "# the page's ground, under every panel\n", "", "color.named.canvas"),  # a colour saying not what
    ("page.toml", 'line = "{file}, line {line}"', 'line = "{file}"', "says.line"),          # a template missing a value
    ("page.toml", '"{target} takes {type} from {source}"', '"{target} takes {type} from {source} by {route}"',
     "sentences.wire[2]"),                                                                  # a placeholder no wire holds
    ("page.toml", '    "{target} takes {type} from {source}",\n', "", "sentences.wire"),    # a wire said by none
    ("page.toml", '[[schemes]]\ntitle = "System"', '[[schemes]]\nscheme = "light"\ntitle = "System"', "schemes"),
    ("page.toml", 'from = "planned"\non = "apply"\nto = "applying"', 'from = "planned"\non = "apply"\nto = "flying"',
     "action.transitions[17].to"),                                                          # a move to no state
    ("page.toml", 'from = "planning"\non = "planned"\nto = "planned"',
     'from = "planning"\non = "planned"\nto = "applying"', "action.states[4]"),           # a state no move reaches
    ("page.toml", '[[action.transitions]]\nfrom = "planned"\non = "apply"\nto = "applying"\n\n'
                  '[[action.transitions]]\nfrom = "planned"\non = "discard"\nto = "idle"\n', "",
     "action.states[4]"),                                                                   # a state no run ends from
    ("page.toml", 'families = ["stage"]', 'families = ["stage", "part"]', "workspaces"),    # a family drawn twice
    ("page.toml", 'families = ["stage"]', 'families = []', "workspaces"),                   # a family drawn by none
    ("../stages.toml", 'section = "Study"', 'section = "Studies"', "kinds.solve.section"),  # a stage kind of no section,
    # refused at the stage kinds' own file
    ("page.toml", 'first = "docs/README.md"', 'first = "docs/NOWHERE.md"', "documents.first"),  # no such document
    ("page.toml", 'language = "python"', 'language = "toml"', "editor.languages"),         # one language declared twice
    ("page.toml", 'events = "events/{subject}/{at}"', 'events = "events/{subject}"', "addresses.routes.events"),
]


@pytest.mark.parametrize("file, old, new, where, own", [
    *((*case, ()) for case in CHANGED),
    ("page.toml", None, None, "context", (toy_where,)),     # an operation's field taking a context undeclared
])
def test_a_theme_or_declaration_whose_values_do_not_hold_is_refused(definitions, file, old, new, where, own):
    """Fails if the page's declaration, the theme or a table they are held to loads — or is refused
    at another key or in another file than the one written — while a value or a name there does not
    hold: an operation that changes things as a document, a field its result lacks, a context
    undeclared or not taken; a context within another it does not depend on, or saying nothing where
    that holds no choice; a kind without its icon, or an icon of no kind; a word, a command, a
    category of files left out of its closed list, or one of none; a colour token the theme lacks or
    holds to no contrast; a space off the grid, a colour not given for each scheme or saying not
    what; a template missing a placeholder, or a sentence list whose last template not every wire
    fills; the schemes' order; the action machine moving to no state, holding a state its start never
    reaches, or one from which no run can end; a family two workspaces draw, or none, so an address
    of it would open no workspace; a stage kind of no section; a first document that is no file; a
    language twice; a route missing a part; an operation's field taking a context undeclared. The page
    would draw what no token, word or choice defines (web.md § 12: "the theme and the declaration,
    refused at load where a value or a name is missing"; § 8.1: "Each is checked at load"; § 9.1:
    "every state must be reachable from the start, and every run must be able to end")."""
    written = definitions / "web" / file
    if old is not None:
        rewrite(written, old, new)
    with pytest.raises(DefinitionError) as refused:
        page.load({**registry.operations(), **{op.name: op for op in own}}, kit.ctx().definitions)
    assert where in [p for p, _ in refused.value.problems]
    assert os.path.realpath(refused.value.file) == os.path.realpath(written)


def test_a_demo_not_placed_yet_opens_nothing_and_each_card_says_a_demos_state(laplace):
    """Fails if `project list` gives a demo not placed yet as a row the page may open — its card's press
    and every chooser of the project would open a project that is not there — or gives no word saying
    which rows are demos and in what state, or if the declaration names not the keys that say both: the
    page would branch on a kind of project, or name a field of its own (web.md § 8.6: "A demo not placed
    yet has no folder to open, and its row's `there` is false. So its card offers its actions alone, and
    no chooser offers it"; § 8.1)."""
    declared = page.load(registry.operations(), kit.ctx().definitions)
    (project,) = [c for c in declared.context if c.key == "project"]
    tag = declared.workspaces[0].landing.tag
    rows = {r["name"]: r for r in kit.run(project.choices).model_dump(mode="json")[project.rows]}
    assert rows["laplace_square"][project.opens] is True and rows["laplace_square"][tag.key] is None
    demos = [r for name, r in rows.items() if name.startswith("demos/")]
    assert demos and all(r[project.opens] is False and r[tag.key] == "missing" for r in demos)
    assert all({a["call"]["operation"] for a in r[declared.workspaces[0].landing.actions]} == {"project.demos"}
               for r in demos)


# ------------------------------------------------------------------ what the page is served (plan § 4, R2)

#: The commands that read the person's shell — its path, its modules, its package manager (api.md § 2).
SHELL_READERS = ("env.bootstrap", "env.install", "env.validate", "config.init", "job.probe")


def test_the_commands_that_read_the_persons_shell_are_offered_on_the_command_line_alone():
    """Fails if the page is offered a command that reads the shell it is typed in — the page's server is
    a child started clean, which sees none of that shell, so run from the page it would measure another
    machine than the person's — or the command line is not (api.md § 2, `surfaces`; envs.md § 7.1)."""
    ops = registry.operations()
    assert not set(SHELL_READERS) & set(registry.offered(ops, "page"))
    assert set(SHELL_READERS) <= set(registry.offered(ops, "cli"))


def test_the_bundle_carries_the_grammar_the_server_speaks_each_from_its_home():
    """Fails if what the bundle tells the page of the server's grammar is not what the server itself
    writes and reads: the token's key in the address `serve start` prints, the fields of an apply's
    body, the key each line of a streamed answer is told by, and what ends an address's form — the page
    would form them itself, and a change on one side would go unseen by the other (web.md § 8.1: "The
    page receives the server's grammar as data, and forms none of it")."""
    from urllib.parse import parse_qs, urlsplit
    from femkit import reference
    from femkit.core.errors import Refused
    from femkit.core.operations import Applying, Started
    from femkit.projects.addresses import Address
    from femkit.server.operations import address
    from femkit.server.protocol import Listen
    said = page.bundle(page.load(registry.operations(), kit.ctx().definitions), reference.page_schemas())["grammar"]
    assert parse_qs(urlsplit(address(Listen(port=8000), "a-token")).fragment)[said["token"]] == ["a-token"]
    applied = Applying.model_validate({said["apply"]["request"]: {"name": "x"}, said["apply"]["digest"]: "d"})
    assert (applied.request, applied.digest) == ({"name": "x"}, "d")
    lines = said["lines"]
    assert lines["refused"] in view.RefusalAnswer.of(Refused(say("no"), code="c")).model_dump()
    assert lines["defect"] in view.DefectAnswer.of(RuntimeError("no")).model_dump()
    assert lines["started"] in Started(operation="config/now").model_dump()
    assert len(set(lines.values())) == len(lines)
    assert str(Address("component", "box")).split(said["form"], 1)[0] == "component"


def test_a_file_types_colour_is_its_categorys_and_its_words_its_own_served_as_the_server_runs(definitions):
    """Fails if a file type a stage takes or gives does not take its category's colour — the name before
    its `/` — by the one binding of that category, or is not served with its own words, those
    `artifacts.toml` declares beside it; or a file type an engine adds needs a page file or a rebuild:
    another digest, a page newer than its server (web.md § 8.1: "adding an engine changes no page file
    and needs no rebuild"; "The page's tokens bind each category's colour once, to every type that
    begins with its name and `/`"; framework.md § 6: "Its category … gives its colour on the page")."""
    from femkit import reference
    from femkit.definitions import catalogue
    root = kit.ctx().definitions
    declared, artifacts = page.load(registry.operations(), root), catalogue.artifacts(kit.ctx())
    assert declared.file_types == {name: artifact.says for name, artifact in artifacts.items()}
    bound = {(b.value, b.token) for b in page.bindings(declared) if b.attribute == "wire" and b.prefix}
    assert {(f"{name.split('/')[0]}/", declared.files[name.split("/")[0]]) for name in artifacts} <= bound
    schemas = reference.page_schemas()
    rewrite(definitions / "artifacts.toml", '["mesh/report"]',
            '["mesh/other"]\nfile = "other.msh"\nformat = "another mesher\'s own"\nsays = "another mesh"\n\n'
            '["mesh/report"]')
    added = page.load(registry.operations(), kit.ctx().definitions)
    assert added.file_types["mesh/other"] == "another mesh" and ("mesh/", declared.files["mesh"]) in bound
    assert page.digest(added, schemas) == page.digest(declared, schemas)


def test_a_fields_label_is_its_declared_title_else_its_key_in_words_in_its_fill_and_in_its_fragment():
    """Fails if a request field's label is formed otherwise than a table's column's — its declared title,
    else its key with spaces for underscores — or a record's key inside a fill's schema comes without
    its label, so the page would form one from the key itself (web.md § 9.2: "a field's label comes with
    its `Fill` or its `Field`, its declared title where it has one"; § 7.5)."""

    class Inner(Model):
        made_from: int = Field(description="what it is made from")

    class Outer(Model):
        named_here: int = Field(description="a field titled", title="its own title")
        made_from: int = Field(description="a field untitled")
        inner_part: Inner = Field(description="a record")

    assert actions.Fill.of(Outer, "named_here").label == "its own title" == view.column(Outer, "named_here").label
    assert actions.Fill.of(Outer, "made_from").label == "made from" == view.column(Outer, "made_from").label
    fragment = actions.Fill.of(Outer, "inner_part").json_schema
    held = fragment["$defs"]["Inner"]["properties"]["made_from"]
    assert held["title"] == "made from"
