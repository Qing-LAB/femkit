"""The page declaration (web.md § 8.1), and its words bound to the theme's tokens (§ 10.1): the web
page's own structure, as data under a schema.

The declaration is the app, its workspaces with the panels beside each one's document and the
families each draws, the context — each its choices listed by an operation, or held by the row
chosen of another, as the engines that can solve the study chosen, and the words each choice says
beside its name from its row, as a job its state's — served beside it, the groups of
operations from their table, groups.toml — each kind's icon by a node's family — the one home
of a node's icon — how a node of each family is drawn, each block word's and step outcome's color,
each section's colour and shape a block wears — a stage's the section its node gives — what each
wire carries, its colour and its words, the colour of each category of files, the colours of a box's
tag, the part kind the canvas lists and the object types it draws as
cards of their own, the schemes a person switches between, the breadcrumb back to the projects list,
the operation the page asks for the person's theme, the fields of an outcome naming a file it
downloads, the page's own controls and sentences — those the canvas says of a wire and of a port
among them — its token gate, its addresses and its API's routes, what the server's door says, the
action machine every action runs by, the keys it answers. Served at `GET /api/page`, with each
severity's word and each file type's colour and words beside it; what the bundle needs before any
token is generated beside it (`bundle`), the grammar the page speaks to the server and the digest of
the declaration and the schemas among it, so a page newer than its server says so (`digest`), with
the line the server answers that restarts it (`restart`); the page keeps no list of its own.

The theme — every design value — is the one theme model's, in `definitions/theme.py`, with its one
writer of the tokens; this module binds the declaration's words to them (`tokens`)."""

from __future__ import annotations

from pathlib import Path
from typing import Literal, Mapping, get_args

from pydantic import Field, model_validator

from femkit.core import commandline, dirs, persist, sentence, view
from femkit.core.eventlog import StepState
from femkit.core.issues import Issue
from femkit.core.operations import Applying, FileOutcome, Operation, Started
from femkit.core.schema import (DefinitionError, Model, allowed, alternatives, classes, closed, field_extras,
                                items_of, key_path, load_toml, placeholders, refuse)
from femkit.core.sentence import Sentence, one_of, parsed, say
from femkit.core.view import OBJECT, PART, STAGE, Effect, Family, GraphPort, Shows, Wire
from femkit.definitions import catalogue
from femkit.definitions import theme as themes
from femkit.definitions.groups import CommandGroup
from femkit.definitions.stages import category
from femkit.projects import addresses as grammar
from femkit.projects import layout as layouts
from femkit.server import protocol
from femkit.server.protocol import Listen

Context = Literal["project", "study", "engine", "machine", "job"]
#: The page's own commands, which a key may be bound to (web.md § 8.1): close what is open; choose the
#: next or the previous of a tab strip's tabs; select the card the keyboard is on. The page changes no
#: file the person wrote (projects.md § 7), so none edits, removes or undoes. Each is bound to a key.
Command = Literal["cancel", "next", "previous", "select"]
#: The page's own controls (web.md § 11: "the page names only its own controls, from the
#: declaration"): what a person presses that is no operation's action — each its words, icon and help;
#: a card's note among them, its pencil leading to the whole note in its details (web.md § 2.2).
Control = Literal["documents", "scheme", "close", "cancel", "continue", "run", "plan", "apply", "discard", "find",
                  "fit", "zoom-in", "zoom-out", "reset-layout", "open", "fold", "details", "panels", "copy", "select",
                  "add", "remove", "edit", "reload", "duplicate", "remove-copy", "legend", "redraw", "note",
                  "banner-fold", "banner-open"]
#: The page's own sentences (web.md § 9.1: each answer of the client "said one way"; § 11): what it
#: says of what is no document's — a connection lost, an answer not read, nothing to do.
Saying = Literal["loading", "nothing-to-do", "refused", "defect", "applied", "no-request", "running", "none-yet",
                 "files", "facts", "issues", "ports", "made-from", "actions", "optional", "preview", "steps", "outcome",
                 "each", "line", "none", "edited", "copies", "between", "either", "and",
                 "labelled", "cannot-draw", "server-older", "no-drawing"]
#: The page's own sentences written as templates, each placeholder in the core's grammar (core.md
#: § 2.1): the words the page puts around a value of the server's.
TEMPLATES: dict[str, frozenset[str]] = {"line": frozenset({"file", "line"}), "copies": frozenset({"count"}),
                                        "labelled": frozenset({"label", "value"})}
#: What the server's door says (web.md §§ 5, 8.1): what the page's address says while the page is not
#: built, and each refusal of the web adapter and its door, by what it refuses — the token, the host,
#: a write's origin or type, a body too large or unread or not the request, a route or a method it
#: lacks, a read of a change, a range past a file's end, a nonce, a plan that changed, the event
#: streams all taken.
DoorSaying = Literal["not-built", "token", "host", "origin", "content-type", "size", "upload-size", "unread", "body",
                     "body-apply", "body-upload", "route", "method", "changes", "range", "nonce", "plan-differs",
                     "streams"]
#: The door's sentences written as templates: the values the door fills in each.
DOOR_TEMPLATES: dict[str, frozenset[str]] = {
    "size": frozenset({"limit"}), "upload-size": frozenset({"limit", "setting"}),
    "changes": frozenset({"operation", "plan", "apply"}), "nonce": frozenset({"least", "most"}),
    "streams": frozenset({"count"})}
#: The routes of the API (web.md § 1), each by its name, with the parts a request fills in it: an
#: operation's command words, a run's operation directory and its step, a document's path, a
#: download's one-time token. The health route is the server's protocol's (`protocol.HEALTH_ROUTE`).
ROUTES: dict[str, frozenset[str]] = {
    "page": frozenset(), "operations": frozenset(), "run": frozenset({"words"}), "plan": frozenset({"words"}),
    "apply": frozenset({"words"}), "events": frozenset({"subject", "at"}), "tail": frozenset({"subject", "at", "step"}),
    "docs": frozenset(), "doc": frozenset({"path"}), "download": frozenset({"token"})}
#: What a route's part may be: one step of a path, or — `{name:path}` — steps joined by `/`.
PATH = "path"
#: The routes an operation is served at, by what it does (web.md § 1): one that reads is run; one that
#: changes is planned, then applied.
READS, CHANGES = ("run",), ("plan", "apply")
#: What joins the steps of an operation's name, `group.verb`, and of its routes' `words`, `group/verb`.
NAME_STEP, WORDS_STEP = ".", "/"
#: The shapes a diagram's card may take (web.md § 7.6): with its colour and its icon, what tells a
#: group of cards apart at a glance — each drawn whole, its slots on its edges never cut.
Shape = Literal["rounded", "square", "round", "double", "tab", "notch"]
#: What the gate says before any token (web.md § 5): the token asked for, the server not answering,
#: an answer the page cannot read.
GateSaying = Literal["token", "unreachable", "unreadable"]
#: How much a finding matters (core.md § 10): the vocabulary's own list, as `Issue` declares it.
Severity = Issue.model_fields["severity"].annotation
#: A step's word as an operation's event log tells it (core.md § 6): how it ended, or running.
StepWord = StepState.model_fields["outcome"].annotation
#: What the action machine is told (web.md § 9.1): an action started, or its values given — a value to
#: fill, a read, a change — its plan answered — with steps, with questions, with none — applied, a run
#: started and ended, refused, a defect, the server lost, the values or the plan discarded.
ActionEvent = Literal["fills", "reads", "changes", "planned", "asks", "empty", "apply", "started", "done", "failed",
                      "refused", "defect", "lost", "discard"]
#: What an action's state shows (web.md § 9.1): nothing, its values to fill, that it is busy, its plan,
#: its progress, its outcome, its refusal, a defect, the server lost.
ActionView = Literal["nothing", "fills", "busy", "plan", "progress", "outcome", "refusal", "defect", "lost"]
#: What a state shows where a run has ended (web.md § 9.1): its outcome, its refusal, a defect, the
#: server lost. Every run must be able to reach one.
ENDS: tuple[ActionView, ...] = ("outcome", "refusal", "defect", "lost")
#: The languages the page's text editor reads a file in (web.md § 9.2; ADR 0024): each one the page
#: carries, a file named by none of them read as plain text.
Language = Literal["toml", "python"]


class App(Model):
    name: str = Field(description="what the page is called")
    tagline: str = Field(description="what femkit is, in one sentence")
    mark: str = Field(description="its mark, a file the page ships")


class Panel(Model):
    """What a workspace shows beside its document (web.md § 8.1)."""

    key: str = Field(description="how the page names it")
    title: str = Field(description="what a person reads on it")
    help: str = Field(description="what it shows, in one sentence")
    document: str | None = Field(default=None, description="the read-only operation whose answer it shows; none: the "
                                                           "progress of the running operation, the page's own")
    context: list[Context] = Field(default_factory=list, description="the context its operation needs")
    shows: Literal["report", "issues", "parts"] = Field(default="report", description="what of its document it "
                                                        "shows: its report, or its findings alone — where what else "
                                                        "it holds the workspace's document already shows, as the "
                                                        "graph each part's state; or, with no document, the parts "
                                                        "its workspace's own graph holds, listed: the master list",
                                                        json_schema_extra={"doc": "web.md § 2.2"})


class Workspace(Model):
    key: str = Field(description="how the address names it")
    title: str = Field(description="what a person reads on it")
    icon: str = Field(description="its icon, by the icon set's name")
    tagline: str = Field(description="what it is, in one sentence")
    help: str = Field(description="how it is used")
    document: str | None = Field(default=None, description="the read-only operation whose answer it shows; none: "
                                                           "the registry itself")
    context: list[Context] = Field(default_factory=list, description="the context it needs")
    panels: list[Panel] = Field(default_factory=list, description="what it shows beside its document, in order")
    empty: str = Field(description="what it says before there is anything to show")
    first: str | None = Field(default=None, description="the operation it offers as the first step to take before "
                                                        "there is anything to show, beside its context's choices; "
                                                        "none: its choices alone",
                              json_schema_extra={"doc": "web.md § 10.2"})
    landing: Landing | None = Field(default=None, description="what it shows under the hero before its context is "
                                                              "chosen; none: what it says first alone")
    families: list[Family] = Field(default_factory=list, description="the families of node its document's graph draws "
                                   "— where an address of each is opened; none for a workspace of no graph",
                                   json_schema_extra={"doc": "web.md § 2.4"})


class CardTag(Model):
    """The words a choice says beside its name, from its row (web.md §§ 8.1, 8.6): a landing's card, a
    demo and its state; a context's choice, a job's state's word with its state's name beside it."""

    key: str = Field(description="each choice's row key holding the word; a row holding none shows no tag")
    says: str = Field(description="how it says it: the row's word once, `{value}`; any other placeholder another key "
                                  "of the row holding a word, such as a state's name beside its word")


class Landing(Model):
    """What a workspace shows before its context is chosen, under the hero (web.md § 10.2): a context's
    choices as cards, each opening it and offering its row's own actions; and its first step started
    from each choice one of its request's fields names."""

    cards: Context = Field(description="the context whose choices are drawn as cards, each choosing it")
    detail: str | None = Field(default=None, description="each choice's row key a card lists beneath its name — a "
                                                         "project's studies; none: its name alone")
    starts: str | None = Field(default=None, description="the field of the first step's request whose declared "
                                                         "choices each start it — a template to copy; none: it starts "
                                                         "bare")
    tag: CardTag | None = Field(default=None, description="a word each card shows beside its name, from its row — a "
                                "demo, and its state; none: no card shows one", json_schema_extra={"doc": "web.md § 8.6"})
    actions: str | None = Field(default=None, description="each choice's row key holding its actions, the server's, "
                                "drawn on its card by the one `Actions` element — a project's copy, rename, download, "
                                "upload and removal; none: a card offers none", json_schema_extra={"doc": "web.md § 8.6"})


class ContextPart(Model):
    """One context of the page (web.md § 8.1): what a person chooses once for every document whose
    request takes it — its choices listed by a read-only operation of its own, or held by the row
    chosen of the context it is `within`, so they follow that choice: the engines that can solve the
    study chosen, in the study's own row."""

    key: Context
    label: str = Field(description="what a person reads beside it")
    help: str = Field(description="what it is")
    unset: str | None = Field(default=None, description="what it is while none is chosen, where the request that takes "
                                                        "it has its own default — the machine a study's stages are for, "
                                                        "this one; none: it is chosen before what needs it is shown")
    choices: str | None = Field(default=None, description="the read-only operation that lists its choices; none: the "
                                                          "row chosen of the context it is `within` holds them")
    within: Context | None = Field(default=None, description="the context whose chosen row holds its choices — the row "
                                   "of that context's own operation whose value is the one chosen — so they follow "
                                   "that choice: the engines that can solve the study chosen; none: its own operation "
                                   "lists them", json_schema_extra={"doc": "web.md § 8.1"})
    rows: str = Field(description="the field holding the choices: of its operation's result, or, `within` another "
                                  "context, of the row chosen there")
    value_key: str | None = Field(default=None, description="each row's key holding the choice; none: the row is it")
    label_key: str | None = Field(default=None, description="each row's key a person reads; none: the value")
    first: bool = Field(default=False, description="choose the first option when nothing is chosen")
    depends: list[Context] = Field(default_factory=list, description="what must be chosen first")
    opens: str | None = Field(default=None, description="each row's key holding whether choosing it opens anything — a "
                              "project whose folder is there; a row that does not is offered by no chooser, and its "
                              "card offers its actions alone — a demo not placed yet; none: every row opens",
                              json_schema_extra={"doc": "web.md § 8.6"})
    empty: str | None = Field(default=None, description="what its chooser says where it has no choice to offer, and "
                                                        "why — stated for a context `within` another, whose row chosen "
                                                        "there may hold none: the engine's, where no engine can solve "
                                                        "the study chosen", json_schema_extra={"doc": "web.md § 8.1"})
    tag: CardTag | None = Field(default=None, description="the words each choice says beside its name, from its row, "
                                "as a landing's card says them — a job's state's word, with its state's name beside "
                                "it; none: its name alone", json_schema_extra={"doc": "web.md § 8.1"})

    @model_validator(mode="after")
    def _listed(self) -> "ContextPart":
        """Its choices listed one way: by an operation of its own, or by the row chosen of another
        context."""
        refuse("ContextPart", [] if (self.choices is None) != (self.within is None) else [(
            ("choices",), say("its choices are listed by an operation of its own, {choices}, or held by the row chosen "
                              "of the context it is {within}: one of the two", choices="choices", within="within"))])
        return self


class Shortcut(Model):
    key: str = Field(description="the key, `Mod` the platform's command key")
    command: Command = Field(description="the page's command it runs")
    help: str = Field(description="what it does")


class SchemeChoice(Model):
    """One choice of the scheme switch (web.md § 10.2): a scheme of `theme.toml`, or the system's."""

    scheme: str | None = Field(default=None, description="the scheme it chooses, by its name in theme.toml; none: "
                                                         "the system's, the default")
    title: str = Field(description="what a person reads on it")
    icon: str = Field(description="its icon, by the icon set's name")


class Category(Model):
    """How the cards of one section are told apart at a glance (web.md § 7.6): its colour and its shape,
    which the stages made from it wear too, and its own icon, beside it in the legend and the banner's
    counts — a card shows its kind's icon (`kinds`)."""

    colour: str = Field(description="the colour its cards wear on their titles and edges: a colour of the theme",
                        json_schema_extra={"doc": "web.md § 10.1"})
    shape: Shape = Field(description="the shape its cards take")
    icon: str = Field(description="its own icon, beside it in the legend and the banner's counts, by the icon set's "
                                  "name")


class FamilyLook(Model):
    """How a node of one family is drawn on the canvas (web.md § 8.1): what the legend groups its cards
    by, and whether the kind `canvas.listed` names is one of its kinds — listed beside the canvas and
    never drawn. A node the graph gives inside a part (`GraphNode.part`) is a row of that part's card,
    or, of a kind `canvas.cards` names, a small card of its own: so the page branches on no family."""

    legend: Literal["section", "kind"] = Field(description="what the legend groups its cards by: their section's "
                                                           "look, or their kind, in its section's look")
    lists: bool = Field(default=False, description="whether the kind `canvas.listed` names is one of its kinds: "
                                                   "its node is listed beside the canvas, never drawn")


class Carried(Model):
    """What a wire may carry (web.md § 7.6): the colour it and the slots it plugs into are drawn in, and what
    the legend calls it."""

    colour: str = Field(description="the colour of the wire and of its slots: a colour of the theme",
                        json_schema_extra={"doc": "web.md § 10.1"})
    says: str = Field(description="what the legend calls what it carries")


class Canvas(Model):
    """What the canvas reads of the project layout (web.md §§ 2.2, 8.1): the part kind that is the
    project's master list — listed beside the canvas, never drawn, nor any wire to or from it — and
    the object types drawn each as a card of its own, beside what uses it."""

    listed: str = Field(description="the part kind listed and not drawn: the project's, whose file lists the parts")
    cards: list[str] = Field(default_factory=list, description="the object types each drawn as a small card of its "
                                                               "own, its wires leaving its one output slot")


class Words(Model):
    """What a person reads on one of the page's own controls, and its icon."""

    label: str = Field(description="what a person reads on it")
    icon: str | None = Field(default=None, description="its icon, by the icon set's name; none: its words alone")
    help: str = Field(description="what it does, in one sentence")


class SeverityMark(Model):
    """How a finding of one severity is marked on the page (core.md § 10; web.md § 7.4): its word is
    the one both surfaces say it by, `commandline.toml`'s (`SeverityLook`)."""

    icon: str = Field(description="its icon, by the icon set's name: a severity is told by its icon and its word, "
                                  "never by a colour alone")
    color: str = Field(description="the design token it is marked with: a colour of the theme",
                       json_schema_extra={"doc": "web.md § 10.1"})


class SeverityLook(SeverityMark):
    """A severity as the declaration is served with it: its mark, and its word, the one the command line
    says it by too (`commandline.toml`'s `[severities]`; docs/README.md § 3.2, T4)."""

    label: str = Field(description="what a person reads for it")


class Gate(Model):
    """What the page shows before any token (web.md § 5): what it asks for and how, and what it says
    when the server does not answer or answers what it cannot read — carried by the bundle itself,
    generated beside the declaration (`bundle`), since no route answers before the token."""

    label: str = Field(description="what a person reads beside the token's field")
    icon: str = Field(description="the icon of its press, by the icon set's name")
    help: str = Field(description="what the press does, in one sentence")
    says: dict[GateSaying, str] = Field(description="what it says of the token, a server not answering, an answer it "
                                                    "cannot read")


class Addresses(Model):
    """Where the server serves the page and its API (web.md §§ 1, 8.1): its bundle's files, the document
    viewer, and each route of the API under its path — the one home of the routes' grammar, which the
    page, the web adapter and its door read."""

    bundle: str = Field(description="the path the bundle's files are served under, ending in `/`: the mark among them")
    documents: str = Field(description="the path the document viewer opens at")
    api: str = Field(description="the path every route of the API lies under, ending in `/`; each but the health "
                                 "route needs the token")
    routes: dict[str, str] = Field(description="each route of the API by its name, its path under `api`: `{name}` a "
                                               "part a request fills, `{name:path}` one that may hold a `/`")

    def route(self, name: str, **values: str) -> str:
        """The route ``name`` in full: its parts as the declaration writes them, or — given ``values``, each
        by its part's name — filled."""
        route, out, at = self.routes[name], [], 0
        for p in parsed(route) if values else ():
            out += [route[at:p.span[0]], values[p.name]]
            at = p.span[1]
        return self.api + "".join(out) + route[at:]

    def under(self, name: str) -> str:
        """What every path of the route ``name`` begins with: the route up to its first part."""
        found = parsed(self.routes[name])
        return self.api + (self.routes[name][:found[0].span[0]] if found else self.routes[name])

    def served(self, name: str, changes: bool) -> dict[str, str]:
        """The routes the operation ``name`` is served at, by the route's name (web.md § 1): its plan and
        its apply for one that changes, its run for one that reads — the steps of its name, `group.verb`,
        its routes' `words`, as `named` reads them back."""
        words = name.replace(NAME_STEP, WORDS_STEP)
        return {r: self.route(r, words=words) for r in (CHANGES if changes else READS)}

    @staticmethod
    def named(words: str) -> str:
        """The operation a route's `words` name: its name, `group.verb` (`served`)."""
        return words.replace(WORDS_STEP, NAME_STEP)


class Viewer(Model):
    """The document viewer (web.md § 2.3)."""

    first: str = Field(description="the document it opens on, by its path from the repository's root")


#: What the page says in a list of sentences (web.md §§ 7.1, 7.6, 9.2): a wire, a port of an opened
#: block, and a help's place in the manual — each by the vocabulary's model whose fields its
#: templates' placeholders name.
SPOKEN: dict[str, type[Model]] = {"wire": Wire, "port": GraphPort, "manual": view.Chapter}


def _texts(model: type[Model]) -> tuple[set[str], set[str]]:
    """The fields of ``model`` a sentence may say — each holding a text, or a list of texts said as
    its items — and those of them every instance holds: required, and no list, which may be empty."""
    sayable, always = set(), set()
    for name, field in model.model_fields.items():
        kinds = alternatives(field.annotation)            # the one reading of an annotation (core.md § 2)
        listed = all(items_of(a) is str for a in kinds)
        if listed or all(a is str or closed(a) for a in kinds):
            sayable.add(name)
            if field.is_required() and not listed:
                always.add(name)
    return sayable, always


class Sentences(Model):
    """What the page says of a wire, a port of an opened block and a help's place in the manual
    (web.md §§ 7.1, 9.2): for each, the first template of its list whose every placeholder it holds a
    value for, filled — so a sentence is always the declaration's, and the last template of each list
    names only what every one holds."""

    wire: list[str] = Field(min_length=1, description="the sentences a wire is said in, the first it fills used: "
                            "each placeholder a field of the wire (`Wire`), its ends said by what a person calls them "
                            "— `{source}` the node named or giving, `{target}` the part that names, or the node that "
                            "takes", json_schema_extra={"doc": "web.md § 7.6"})
    port: list[str] = Field(min_length=1, description="the words a port of an opened block is said in, the first it "
                            "fills used: each placeholder a field of the port (`GraphPort`), the nodes it names said "
                            "by what a person calls them", json_schema_extra={"doc": "web.md § 7.6"})
    manual: list[str] = Field(min_length=1, description="the words a help's place in the manual is said in, the "
                              "first it fills used: each placeholder a field of its chapter (`Chapter`)",
                              json_schema_extra={"doc": "web.md § 7.1"})

    @model_validator(mode="after")
    def _fillable(self) -> "Sentences":
        """Each placeholder a field of its model that holds a text, and each list's last template
        filled by every one it says."""
        problems = []
        for said, model in SPOKEN.items():
            sayable, always = _texts(model)
            templates = getattr(self, said)
            for i, template in enumerate(templates):
                problems += [((said, i), say("{name} is no field of a {model} that holds a text", name="{%s}" % name,
                                             model=model.__name__))
                             for name in placeholders_of(template) if name not in sayable]
            if not set(placeholders_of(templates[-1])) <= always:
                problems.append(((said,), say("the last template names only what every {model} holds — {always} — so "
                                              "each is said", model=model.__name__,
                                              always=["{%s}" % n for n in sorted(always)])))
        refuse("Sentences", problems)
        return self


class ActionState(Model):
    """One state of the action machine (web.md § 9.1): what it shows, and the controls it offers."""

    key: str = Field(description="how the machine names it")
    shows: ActionView = Field(description="what the place of the action shows in it")
    offers: list[Control] = Field(default_factory=list, description="the page's own controls it offers, in order")


class Transition(Model):
    """One move of the action machine: from a state, told an event, to a state."""

    source: str = Field(alias="from", description="the state it leaves")
    on: ActionEvent = Field(description="what it is told")
    to: str = Field(description="the state it reaches")


class ActionMachine(Model):
    """The action machine (web.md § 9.1; framework.md § 3): one closed table every action runs by, in
    every view — its states, the one it starts in, and each move — run generically by the page."""

    start: str = Field(description="the state an action starts in, before it is pressed")
    states: list[ActionState] = Field(min_length=1)
    transitions: list[Transition] = Field(min_length=1)

    @model_validator(mode="after")
    def _closed(self) -> "ActionMachine":
        """Each state once, the start and each move's ends among them, each move from a state on an event
        once; every state reached from the start, and from each a state reached that shows how a run
        ended (`ENDS`) — so an action is never stuck where it cannot end (web.md § 9.1)."""
        keys = [s.key for s in self.states]
        problems = [(("states",), say("the state {state} is declared twice", state=k))
                    for k in sorted({k for k in keys if keys.count(k) > 1})]
        problems += [(("start",), say("{state} is no state of the machine", state=self.start))] \
            if self.start not in keys else []
        seen: set[tuple[str, str]] = set()
        for i, m in enumerate(self.transitions):
            problems += [(("transitions", i, end), say("{state} is no state of the machine", state=getattr(m, attr)))
                         for end, attr in (("from", "source"), ("to", "to")) if getattr(m, attr) not in keys]
            if (m.source, m.on) in seen:
                problems.append((("transitions", i), say("{state} on {event} moves twice", state=m.source, event=m.on)))
            seen.add((m.source, m.on))
        if not problems:
            ends = {s.key for s in self.states if s.shows in ENDS}
            started = self.reached(self.start)
            for i, s in enumerate(self.states):
                if s.key not in started:
                    problems.append((("states", i), say("no move reaches {state} from {start}", state=s.key,
                                                        start=self.start)))
                elif not self.reached(s.key) & ends:
                    problems.append((("states", i), say("no run in {state} can end: no move from it leads to a state "
                                                        "that shows {ends}", state=s.key, ends=one_of(ENDS))))
        refuse("ActionMachine", problems)
        return self

    def reached(self, key: str) -> set[str]:
        """The states the moves lead to from ``key``, ``key`` among them."""
        seen, todo = {key}, [key]
        while todo:
            at = todo.pop()
            for m in self.transitions:
                if m.source == at and m.to not in seen:
                    seen.add(m.to)
                    todo.append(m.to)
        return seen


class EditorLanguage(Model):
    """One language of the text editor's, with the files it reads in it (web.md § 9.2)."""

    language: Language = Field(description="the language: its highlighting, its comments, its folding")
    files: list[str] = Field(description="the names of the files read in it, each a pattern — `*` any run of "
                                         "characters, `?` one — matched against a file's name: a file is read by its "
                                         "declared language, never by code naming its extension")


class Editor(Model):
    """The page's text editor (web.md § 9.2; ADR 0024): the languages it reads a file in."""

    languages: list[EditorLanguage] = Field(description="each language, once; a file named by none is plain text")


class Breadcrumb(Model):
    """The way back to the projects list (web.md § 2.2; ADR 0031): `Projects > <project> > <workspace>`
    at the head of the workspace bar — its first step the projects list, from anywhere; its second the
    choice of the context it names, shown only in a workspace that takes it, leading to the workspace
    it names; its third the workspace's title."""

    first: str = Field(description="what its first step says: the projects list")
    help: str = Field(description="what its first step does, in one sentence")
    separator: str = Field(description="what stands between two steps")
    context: Context = Field(description="the context whose choice its second step shows — the project — and which its "
                                         "first step clears, back to the list of its choices")
    workspace: str = Field(description="the workspace its first two steps lead to: the one whose landing lists the "
                                       "context's choices — the projects list")
    titles: dict[str, str] = Field(default_factory=dict, description="what its last step says for a workspace, by its "
                                   "key, where not the workspace's title — the Project workspace's `Parts`, the "
                                   "person's mockup; none: every workspace's title", json_schema_extra={"doc": "web.md § 2.2"})


class PersonsTheme(Model):
    """What the page asks for the person's theme once it holds its token (web.md §§ 8.1, 10.3): a
    read-only operation, and the field of its result holding the custom properties' text it applies,
    after `tokens.css`; its findings shown as a notice."""

    operation: str = Field(description="the read-only operation that answers what the person's theme changes")
    sheet: str = Field(description="the field of its result holding the custom properties' text the page applies")


class Download(Model):
    """A file an outcome names for the person to take away (web.md §§ 1, 8.1; api.md § 2.3): the fields of
    the file outcome the page reads, so it names neither."""

    address: str = Field(description="the field holding the one-time address the file is downloaded from")
    name: str = Field(description="the field holding the name the file is saved under")


class PageFile(Model):
    """`femkit/data/web/page.toml`."""

    schema_: Literal[10] = Field(alias="schema", description="this file's shape; raised when it changes")
    app: App
    workspaces: list[Workspace] = Field(min_length=1)
    context: list[ContextPart]
    kinds: dict[Family, dict[str, str]] = Field(description="each kind's icon, keyed by a node's family and its "
                                                "kind: each part kind and object type as the project layout names "
                                                "them, each stage kind as `stages.toml` names it",
                                                json_schema_extra={"doc": "web.md § 7.6"})
    families: dict[Family, FamilyLook] = Field(description="how a node of each family is drawn: what the legend "
                                               "groups its cards by, and the family whose kind the canvas lists and "
                                               "never draws", json_schema_extra={"doc": "web.md § 8.1"})
    shows: dict[Shows, str] = Field(description="each block word of the vocabulary's closed list, with the design "
                                                "token a block showing it is colored by: a colour of the theme",
                                                json_schema_extra={"doc": "web.md § 7.6"})
    severities: dict[Severity, SeverityMark] = Field(description="each severity a finding may have, with its icon "
                                                                 "and its colour",
                                                                 json_schema_extra={"doc": "web.md § 7.4"})
    outcomes: dict[StepWord, str] = Field(description="each word a step of a run may show — how it ended, or running "
                                          "— with the design token it is marked with: a colour of the theme",
                                          json_schema_extra={"doc": "web.md § 9.2"})
    sections: dict[str, Category] = Field(description="each section of the project layout, by its name, with the "
                                          "colour and shape a card of a part in it takes, and its own icon",
                                          json_schema_extra={"doc": "web.md § 7.6"})
    canvas: Canvas = Field(description="the part kind the canvas lists and does not draw, and the object types it "
                                       "draws as cards of their own", json_schema_extra={"doc": "web.md § 2.2"})
    wires: dict[str, Carried] = Field(description="what a wire carries — a part kind or an object type as the "
                                      "project layout names it — with the colour the wire and the slots it plugs "
                                      "into are drawn in, and what the legend calls it: a wire takes the colour of "
                                      "the key its type is", json_schema_extra={"doc": "web.md § 7.6"})
    files: dict[str, str] = Field(description="each category of the files a stage takes or gives — the name before "
                                  "its artifact type's `/` — with the colour a wire carrying one of them and its "
                                  "slots are drawn in: a colour of the theme; each type's words are its own, in "
                                  "`artifacts.toml`", json_schema_extra={"doc": "web.md § 8.1"})
    tags: list[str] = Field(min_length=1, description="the colours a box's tag takes on the blocks it holds — a "
                            "case, the study's geometries, a grouping folder — one for each box in the "
                            "graph's order, in turn: colours of the theme",
                            json_schema_extra={"doc": "web.md § 7.6"})
    schemes: list[SchemeChoice] = Field(description="the scheme switch's choices, in the order offered: the system's "
                                                    "first, the default, then each scheme of theme.toml",
                                                    json_schema_extra={"doc": "web.md § 10.2"})
    breadcrumb: Breadcrumb = Field(description="the way back to the projects list, at the head of the workspace bar",
                                               json_schema_extra={"doc": "web.md § 2.2"})
    theme: PersonsTheme = Field(description="what the page asks, once it holds its token, for what the person's "
                                            "theme changes", json_schema_extra={"doc": "web.md § 10.3"})
    download: Download = Field(description="the fields of an outcome naming a file the page downloads",
                                           json_schema_extra={"doc": "web.md § 8.1"})
    restart: str = Field(description="the operation whose line a page newer than its server shows, to copy: the "
                                     "server restarted on the femkit it now runs from, each server answering it "
                                     "naming its own port or socket", json_schema_extra={"doc": "web.md § 9.1"})
    gate: Gate
    addresses: Addresses
    documents: Viewer
    action: ActionMachine
    editor: Editor
    notices: int = Field(gt=0, description="how many notices the stack shows at once: the newest",
                                           json_schema_extra={"doc": "web.md § 9.2"})
    controls: dict[Control, Words] = Field(description="each of the page's own controls, with its words, icon and "
                                                       "help", json_schema_extra={"doc": "web.md § 11"})
    says: dict[Saying, str] = Field(description="each of the page's own sentences: what it says of what is no "
                                                "document's, a template's placeholders in the core's grammar",
                                                json_schema_extra={"doc": "web.md § 9.1"})
    sentences: Sentences = Field(description="what the page says of a wire, a port and a help's place in the "
                                             "manual: each a list of templates, the first one fills used",
                                             json_schema_extra={"doc": "web.md § 7.6"})
    door: dict[DoorSaying, str] = Field(description="what the server's door answers each request it refuses, by what "
                                                    "it refuses, and what the page's address says while the page is "
                                                    "not built", json_schema_extra={"doc": "web.md § 5"})
    effects: dict[Effect, str] = Field(description="what a command's mark says beside it, by what it does: only "
                                                   "reads, changes or removes",
                                                   json_schema_extra={"doc": "web.md § 7.2"})
    shortcuts: list[Shortcut] = Field(default_factory=list, description="each key the page answers and the page's "
                                      "command it runs", json_schema_extra={"doc": "web.md § 8.1"})


class Page(PageFile):
    """The page's declaration as `GET /api/page` serves it (web.md § 8.1): `page.toml`, and beside it
    what is derived when it loads, never written there — the groups of operations from their one
    table, `groups.toml` (api.md § 6), the family each address names, each severity's word, the one
    the command line says it by — and what is served as the server runs, from the declarations of the
    files the stages take and give, so adding an engine changes no page file and needs no rebuild:
    each file type's colour and words, and the sheet binding each to its colour (`RUN_TIME`)."""

    severities: dict[Severity, SeverityLook] = Field(description="each severity a finding may have, with its word, "
                                                                 "its icon and its colour",
                                                                 json_schema_extra={"doc": "web.md § 7.4"})
    groups: dict[str, CommandGroup] = Field(description="each group of operations by its name — `\"\"` femkit's own — "
                                     "with its title, icon and accent, in the order of work: the table of command "
                                     "groups' (web.md § 8.1)")
    addressed: dict[str, Family] = Field(description="the family of the node each address's "
                                         "form names, by the form's first word — each part kind's a part's, a made "
                                         "form's its own — derived when the declaration loads, never written "
                                         "(web.md § 8.1, `families`; projects.md § 5)")
    file_types: dict[str, Carried] = Field(description="each file type a stage takes or gives, by its artifact type: "
                                           "the colour of its category (`files`) and its words, `artifacts.toml`'s",
                                           json_schema_extra={"doc": "web.md § 8.1"})
    sheet: str = Field(description="each file type bound to its colour, as `tokens.css` binds each word of the "
                                   "declaration: the rules the page applies when it loads, after its tokens",
                       json_schema_extra={"doc": "web.md §§ 8.1, 10.1"})


#: What the declaration is served with that the server's files give as it runs, never the bundle's: the
#: page reads them from the server, so the digest a page built from the declaration carries holds none.
RUN_TIME = frozenset({"file_types", "sheet"})


def path(root: Path) -> Path:
    """`web/page.toml` under ``root``, the folder of definitions read (definitions.md § 2.2)."""
    return root / "web" / "page.toml"


def load(ops: Mapping[str, Operation], root: Path, defined: catalogue.LoadedDefinitions | None = None) -> Page:
    """The declaration under ``root``, the folder of definitions read — the layout, the stage kinds,
    the artifact types and the theme it is held to read there too — refused unless all it names
    exists among ``ops``, the operations the
    page is served with: each workspace's document, each panel's and each context's choices a
    read-only operation, each workspace's first step an operation it is served with, each context's
    rows and keys in that operation's result, its tag's keys each holding a word — or, for a context
    `within` another, a context it
    depends on whose own operation lists choices, its rows a list that operation's rows hold, its
    keys in that list's items, and what its chooser says where that list is empty, and why — each
    dependence a declared context, each group of operations of the table of command groups — beside
    it, `groups.toml`, its own refusal when it does not load — its accent a colour of the theme held to
    a contrast, refused at that table's file, each part
    kind and object type of the project layout and each stage kind with its icon, under its family,
    and no icon of a kind there is none of — the layout's own refusal when it does not load, as no
    icon could be checked — each word of the vocabulary's closed list with its color, and no other
    word, each severity with its look, each accent and color a colour the theme declares — the
    theme's own refusal when it does not load — the schemes the system's, light and dark, the
    system's first, each control and sentence of the page's with its words, each workspace key once,
    and each request field's `context` a declared one — a page that loads it never draws a part it
    cannot fill. Besides: each context a workspace needs or a panel reads taken by its document's
    request, a panel listing the parts of no document but its workspace's, the part kind the canvas
    lists and each object type it draws as a card of its own the layout's, each family with its
    drawing facts, one of them listing the kind the canvas lists, each family an address names drawn by
    one workspace, and none by two, each step word, section of the layout, part kind and category of
    files with its colour and no colour for a section, a carried kind or a category there is none of,
    each stage kind made from a section of the layout — refused at the stage kinds' own file — each of
    the page's commands bound to a key, each block word, accent, severity, step word, section, carried
    kind, category of files and tag colour held to a contrast in the theme, the switch's choices the
    system's first and then each scheme of theme.toml once, the breadcrumb's context a declared one, its
    workspace one whose landing lists that context's choices and each workspace it names a word for one
    there is, the person's theme asked of a read-only operation whose result holds the text it names, a
    file outcome's address and name each a field of it holding a text, the restart an operation of
    femkit's, each template sentence of the page's and of the door's with its placeholders, each route
    of the API with its own parts under the API's path, the health route under it too, the documents'
    first one a file of the checkout, each editor language once, reading some file. It is served with
    the groups in the order their table lists them, and with the family each address's first word names,
    derived from the layout and the address grammar (`addressed`), each severity's word, the command
    line's too, and each file type's colour — its category's — and words, as the server's files give
    them (`RUN_TIME`)."""
    p = load_toml(path(root), PageFile)
    defined = defined if defined is not None else catalogue.loaded(root)   # every type loaded once (definitions.md § 2.2)
    groups = defined.type("groups").groups        # refused, the table's own refusal, when it does not load
    contexts, problems = {c.key for c in p.context}, []

    def reads(name: str) -> bool:
        return name in ops and not ops[name].changes

    for i, w in enumerate(p.workspaces):
        if w.document is not None and not reads(w.document):
            problems.append((key_path(("workspaces", i, "document")), _not_read_only(w.document)))
        if w.first is not None and w.first not in ops:
            problems.append((key_path(("workspaces", i, "first")), say("{operation} is no operation the page is served",
                                                                       operation=w.first)))
        if w.landing is not None:
            problems += _landing(w.landing, w.first, ("workspaces", i, "landing"), p.context, ops)
        problems += [(key_path(("workspaces", i, "context")), _no_context(c)) for c in set(w.context) - contexts]
        # a chooser whose options come from the workspace's own document needs no request field
        held = {c.key for c in p.context if w.document is not None and c.choices == w.document}
        problems += [(key_path(("workspaces", i, "context")), _takes_none(w.document, c))
                     for c in sorted(set(w.context) - _taken(ops, w.document) - held)
                     if w.document is None or w.document in ops]
        for j, panel in enumerate(w.panels):
            at = ("workspaces", i, "panels", j)
            if panel.document is not None and not reads(panel.document):
                problems.append((key_path((*at, "document")), _not_read_only(panel.document)))
            if panel.document is None and panel.shows == "issues":
                problems.append((key_path((*at, "shows")), say("a panel of no document has no findings to show")))
            if panel.document is not None and panel.shows == "parts":
                problems.append((key_path((*at, "shows")), say("the parts listed are its workspace's graph's, no panel "
                                                               "document's")))
            problems += [(key_path((*at, "context")), _no_context(c)) for c in set(panel.context) - contexts]
            problems += [(key_path((*at, "context")), _takes_none(panel.document, c))
                         for c in sorted(set(panel.context) - _taken(ops, panel.document))
                         if panel.document is None or panel.document in ops]
    drawn = [f for w in p.workspaces for f in w.families]
    problems += [("workspaces", say("the family {family} is drawn by two workspaces: an address of it opens one",
                                    family=f))
                 for f in sorted({f for f in drawn if drawn.count(f) > 1})]
    if len({w.key for w in p.workspaces}) != len(p.workspaces):
        problems.append(("workspaces", say("two workspaces share a key")))
    parts = {c.key: c for c in p.context}
    for i, c in enumerate(p.context):
        problems += [(key_path(("context", i, "depends")), say("{context} is not another declared context", context=d))
                     for d in set(c.depends) - (contexts - {c.key})]
        source = c if c.within is None else parts.get(c.within)          # the context whose operation lists them
        if c.within is not None and c.empty is None:
            problems.append((key_path(("context", i, "empty")), say("the row chosen of {context} may hold no choice of "
                                                                    "it: what its chooser says then is unsaid",
                                                                    context=c.within)))
        if c.within is not None and (c.within not in c.depends or source is None or source.choices is None):
            problems.append((key_path(("context", i, "within")), say("{context} is no other context it depends on "
                                                                     "whose own operation lists its choices",
                                                                     context=c.within)))
            continue
        if not reads(source.choices):
            if c.within is None:                                         # else said at the context it is within
                problems.append((key_path(("context", i, "choices")), _not_read_only(c.choices)))
            continue
        rows = _field_at(ops[source.choices].result, source.rows)
        if rows is None:
            if c.within is None:
                problems.append((key_path(("context", i, "rows")), say("{operation}'s result has no field {field}",
                                                                       operation=c.choices, field=c.rows)))
            continue
        records = classes(items_of(rows.annotation))                  # the row the page reads, when a record
        if c.within is not None:                                      # the list the row chosen there holds
            held = records[0].model_fields.get(c.rows) if records else None
            if held is None or items_of(held.annotation) is None:
                problems.append((key_path(("context", i, "rows")), _no_row_key(source.choices, c.rows, "a list")))
                continue
            records = classes(items_of(held.annotation))
        problems += [(key_path(("context", i)), _no_row_key(source.choices, key))
                     for key in filter(None, (c.value_key, c.label_key))
                     if not records or key not in records[0].model_fields]
        opens = records[0].model_fields.get(c.opens) if records and c.opens is not None else None
        if c.opens is not None and (opens is None or opens.annotation is not bool):
            problems.append((key_path(("context", i, "opens")), _no_row_key(source.choices, c.opens,
                                                                            "whether a row opens")))
        if c.tag is not None:
            problems += _tag(c.tag, records, source.choices, ("context", i))
    problems += [("context", say("{operation}'s field {field} takes the context {context}, which is not declared",
                                 operation=op.name, field=name, context=taken))
                 for op in ops.values() for name, field in op.request.model_fields.items()
                 if (taken := field_extras(field).get("context")) is not None and taken not in contexts]
    layout = layouts.read(root)                              # refused, the layout's own refusal, when it does not load
    stages = defined.type("stages")
    unmade = [(key_path(("kinds", k, "section")), say("{section} is no section of the project layout's",
                                                      section=s.section))
              for k, s in stages.kinds.items() if s.section not in layout.sections]
    if unmade:      # the stage kinds' own words, at their file: a stage's card wears the section it is made from
        raise DefinitionError(catalogue.located(root, "stages"), unmade)
    named = {PART: set(layout.kinds), OBJECT: set(layout.objects), STAGE: set(stages.kinds)}
    for family in get_args(Family):
        held = set(p.kinds.get(family, {}))
        problems += [(key_path(("kinds", family)), say("the {family} kind {kind} has no icon", family=say(family),
                                                       kind=k))
                     for k in sorted(named[family] - held)]
        problems += [(key_path(("kinds", family)), say("{kind} is no {family} kind femkit declares", kind=k,
                                                       family=say(family)))
                     for k in sorted(held - named[family])]
    problems += [("shows", say("the word {word} has no color: a block showing it could not be drawn", word=w))
                 for w in get_args(Shows) if w not in p.shows]
    problems += [("severities", say("the severity {severity} has no look: a finding of it could not be marked",
                                    severity=s))
                 for s in get_args(Severity) if s not in p.severities]
    problems += [("outcomes", say("the step word {word} has no color: a step showing it could not be marked", word=w))
                 for w in _words(StepWord) if w not in p.outcomes]
    problems += [("sections", say("the section {section} has no colour: a block in it could not be drawn", section=s))
                 for s in layout.sections if s not in p.sections]
    problems += [(key_path(("sections", s)), say("no section of the project layout's")) for s in p.sections
                 if s not in layout.sections]
    problems += [("families", say("the family {family} has no drawing facts: a node of it could not be drawn",
                                  family=f))
                 for f in get_args(Family) if f not in p.families]
    listers = [f for f, look in p.families.items() if look.lists]
    if len(listers) != 1:
        problems.append(("families", say("one family's kind is the one the canvas lists, not {count}",
                                         count=say(str(len(listers))))))
    elif p.canvas.listed not in named[listers[0]]:
        problems.append((key_path(("canvas", "listed")), say("{kind} is no {family} kind femkit declares",
                                                             kind=p.canvas.listed, family=say(listers[0]))))
    problems += [(key_path(("canvas", "cards", i)), say("{type} is no object type of the project layout", type=k))
                 for i, k in enumerate(p.canvas.cards) if k not in named[OBJECT]]
    problems += [("wires", say("{kind} has no colour: a wire carrying it could not be drawn", kind=k))
                 for k in sorted(named[PART] - set(p.wires))]
    problems += [(key_path(("wires", k)), say("no part kind or object type femkit declares"))
                 for k in sorted(set(p.wires) - named[PART] - named[OBJECT])]
    artifacts = defined.type("artifacts")
    categories = {category(a) for a in artifacts}
    problems += [("files", say("the files of the category {category} have no colour: a wire carrying one could not be "
                               "drawn", category=c))
                 for c in sorted(categories - set(p.files))]
    problems += [(key_path(("files", c)), say("no category of the files femkit declares"))
                 for c in sorted(set(p.files) - categories)]
    problems += [("shortcuts", say("the page's command {command} is bound to no key", command=c))
                 for c in get_args(Command) if c not in {s.command for s in p.shortcuts}]
    theme = themes.load(root)                                    # refused, the theme's own refusal, when it does not load
    seen = [(("shows", w), token) for w, token in p.shows.items()] \
        + [(("severities", s, "color"), look.color) for s, look in p.severities.items()] \
        + [(("outcomes", w), token) for w, token in p.outcomes.items()] \
        + [(("sections", s, "colour"), c.colour) for s, c in p.sections.items()] \
        + [(("wires", k, "colour"), c.colour) for k, c in p.wires.items()] \
        + [(("files", c), token) for c, token in p.files.items()] \
        + [(("tags", i), token) for i, token in enumerate(p.tags)]
    problems += _colours(seen, theme, root)
    accents = _colours([(("groups", g, "accent"), group.accent) for g, group in groups.items()], theme, root)
    if accents:     # the table's own words, at its file: the page draws each group by its accent
        raise DefinitionError(catalogue.located(root, "groups"), accents)
    choices = [t.scheme for t in p.schemes]
    if choices != [None, *theme.schemes]:
        problems.append(("schemes", say("the switch offers the system's first, then each scheme of {file} once, in its "
                                        "order: {schemes}", file=themes.path(root).name, schemes=list(theme.schemes))))
    if p.breadcrumb.context not in contexts:
        problems.append(("breadcrumb.context", _no_context(p.breadcrumb.context)))
    problems += [(key_path(("breadcrumb", "titles", k)), say("no workspace has this key"))
                 for k in p.breadcrumb.titles if k not in {w.key for w in p.workspaces}]
    home = next((w for w in p.workspaces if w.key == p.breadcrumb.workspace), None)
    if home is None or home.landing is None or home.landing.cards != p.breadcrumb.context:
        problems.append(("breadcrumb.workspace", say("{workspace} is no workspace whose landing lists the choices of "
                                                     "{context}", workspace=p.breadcrumb.workspace,
                                                     context=p.breadcrumb.context)))
    if not reads(p.theme.operation):
        problems.append(("theme.operation", say("{operation} is not a read-only operation the page is served",
                                                operation=p.theme.operation)))
    elif not _text_field(ops[p.theme.operation].result, p.theme.sheet):
        problems.append(("theme.sheet", say("{operation}'s result has no field {field} holding a text",
                                            operation=p.theme.operation, field=p.theme.sheet)))
    problems += [(f"download.{key}", say("a file outcome has no field {field} holding a text", field=field))
                 for key, field in p.download if not _text_field(FileOutcome, field, maybe=True)]
    if view.verb(p.restart) is None:
        problems.append(("restart", say("{operation} is no operation of femkit's", operation=p.restart)))
    problems += [("controls", say("the control {control} has no words", control=c)) for c in get_args(Control)
                 if c not in p.controls]
    problems += [("says", say("the sentence {saying} is not written", saying=s)) for s in get_args(Saying)
                 if s not in p.says]
    problems += [(key_path(("says", s)), _names_each(sorted(needs), "the template"))
                 for s, needs in TEMPLATES.items() if s in p.says and set(placeholders_of(p.says[s])) != needs]
    problems += [("door", say("what the door says of {saying} is not written", saying=s)) for s in get_args(DoorSaying)
                 if s not in p.door]
    problems += [(key_path(("door", s)), _names_each(sorted(DOOR_TEMPLATES.get(s, ())), "the sentence"))
                 for s, said in p.door.items() if sorted(placeholders_of(said)) != sorted(DOOR_TEMPLATES.get(s, ()))]
    problems += [("effects", say("what a command that {effect} says is not written", effect=say(e)))
                 for e in get_args(Effect) if e not in p.effects]
    for name in ("bundle", "api"):
        if not getattr(p.addresses, name).endswith("/"):
            problems.append((f"addresses.{name}", say("a path others are served under ends in {end}", end="/")))
    problems += [("addresses.routes", say("the route {route} is not written", route=r)) for r in ROUTES
                 if r not in p.addresses.routes]
    problems += [(key_path(("addresses", "routes", r)), say("no route of the API's")) for r in p.addresses.routes
                 if r not in ROUTES]
    problems += [(key_path(("addresses", "routes", r)), say("the route names {parts}, each once, each {form} or {path}",
                                                            parts=sorted(ROUTES[r]) or say("nothing"), form="{name}",
                                                            path="{name:%s}" % PATH))
                 for r, path in p.addresses.routes.items() if r in ROUTES and (
                     sorted(h.name for h in parsed(path)) != sorted(ROUTES[r])
                     or any(h.optional or h.argument not in (None, PATH) for h in parsed(path)))]
    if not protocol.HEALTH_ROUTE.startswith(p.addresses.api):
        problems.append(("addresses.api", say("the health route, {route}, lies under no other path",
                                              route=protocol.HEALTH_ROUTE)))
    if not (dirs.checkout() / p.documents.first).is_file():
        problems.append(("documents.first", say("{file} is no file of the repository", file=p.documents.first)))
    languages = [e.language for e in p.editor.languages]
    problems += [("editor.languages", say("the language {language} is declared twice: a file would be read in two",
                                          language=name))
                 for name in sorted({n for n in languages if languages.count(n) > 1})]
    problems += [(key_path(("editor", "languages", i, "files")), say("a language reads the files named here: none "
                                                                     "named"))
                 for i, e in enumerate(p.editor.languages) if not e.files]
    addressed = {**{k: PART for k in named[PART]}, **{f: f for f in grammar.MADE if f in get_args(Family)}}
    problems += [("workspaces", say("the family {family} is drawn by no workspace: an address of it opens none",
                                    family=f))
                 for f in sorted(set(addressed.values()) - set(drawn))]
    if problems:
        raise DefinitionError(path(root), problems)
    words = commandline.load(root).severities                  # the word each severity is said by, on both surfaces
    severities = {s: {**mark.model_dump(), "label": getattr(words, s)} for s, mark in p.severities.items()}
    files = {name: Carried(colour=p.files[category(name)], says=a.says) for name, a in artifacts.items()}
    return Page.model_validate({**p.model_dump(by_alias=True), "severities": severities, "groups": groups,
                                "addressed": addressed, "file_types": files, "sheet": _css(_bound(files))})


def _colours(seen: list[tuple[tuple, str]], theme: themes.Theme, root: Path) -> list[tuple[str, Sentence]]:
    """Each token ``seen`` names, at its key, that is no colour the theme declares, or one held to no
    contrast (web.md §§ 10.1, 10.2)."""
    held = set(theme.color.contrast.text) | set(theme.color.contrast.graphic)
    return [(key_path(at), say("{token} is no colour the theme declares ({file})", token=token,
                               file=themes.path(root).name))
            for at, token in seen if token not in theme.color.named] \
        + [(key_path(at), say("{token} is held to no contrast in {file}: what a person must see meets WCAG AA on its "
                              "surfaces", token=token, file=themes.path(root).name))
           for at, token in seen if token in theme.color.named and token not in held]


def _not_read_only(operation: str) -> Sentence:
    """An operation the page names to read, which is none it may read."""
    return say("{operation} is not a read-only operation", operation=operation)


def _no_context(context: str) -> Sentence:
    """A context the page names, which it does not declare."""
    return say("{context} is not a declared context", context=context)


def _field_at(model: type, path: str):
    """The field a dotted path such as `graph.boxes` names in ``model``; none if there is none."""
    field = None
    for name in path.split("."):
        held = getattr(model, "model_fields", {}) if model is not None else {}
        field = held.get(name)
        if field is None:
            return None
        found = classes(field.annotation)
        model = found[0] if found else None
    return field


def _takes_none(operation: str | None, context: str) -> Sentence:
    """A context a view takes, which its document's request takes no field of."""
    return say("{operation} takes no context {context}", operation=operation, context=context)


def _no_row_key(operation: str, key: str, holding: str | None = None) -> Sentence:
    """A key the page reads of an operation's rows, which they lack — or lack holding ``holding``."""
    return say("{operation}'s rows have no key {key} holding {holding}", operation=operation, key=key,
               holding=say(holding)) if holding else \
        say("{operation}'s rows have no key {key}", operation=operation, key=key)


def _names_each(names: list[str], what: str) -> Sentence:
    """A template that names other placeholders than its own: the names it must name, each once."""
    return say("{what} names {names}, each once", what=say(what), names=names or say("nothing"))


def _text_field(model: type[Model], name: str, *, maybe: bool = False) -> bool:
    """Whether ``model`` holds a field ``name`` holding a text, always — or, ``maybe``, a text or none."""
    found = model.model_fields.get(name)
    return found is not None and (found.annotation is str or maybe and alternatives(found.annotation) == [str])


def _taken(ops: Mapping[str, Operation], name: str | None) -> set[str]:
    """The contexts the request of the operation ``name`` takes, by its fields' `context` annotations;
    none for no operation (an operation not served is refused as such, once)."""
    if name not in ops:
        return set()
    return {c for f in ops[name].request.model_fields.values() if (c := field_extras(f).get("context")) is not None}


def _words(annotation: object) -> list[str]:
    """Every word of a closed list, through its unions: a step's outcomes and `running`."""
    return [str(w) for w in allowed(annotation)]


def placeholders_of(text: str) -> list[str]:
    """The placeholders a template of the page's names, in the core's grammar (core.md § 2.1)."""
    return [name for name, _ in placeholders(text)]


def _tag(tag: CardTag, records: list, operation: str, at: tuple) -> list[tuple[str, Sentence]]:
    """A tag's problems (web.md § 8.1), its rows ``records``' first model's: its key, or another key
    its template names, no key of the rows holding a word — a text, or a word of a closed list — or
    its template not saying the key's word once, `{value}`."""
    fields = records[0].model_fields if records else {}

    def word(key: str) -> bool:
        field = fields.get(key)
        return field is not None and all(a is str or closed(a) for a in alternatives(field.annotation))

    named = placeholders_of(tag.says)
    out = [] if word(tag.key) else [(key_path((*at, "tag", "key")), _no_row_key(operation, tag.key, "a word"))]
    if named.count("value") != 1:
        out.append((key_path((*at, "tag", "says")), say("the tag says the row's word once, {value}", value="{value}")))
    out += [(key_path((*at, "tag", "says")), _no_row_key(operation, n, "a word")) for n in named
            if n != "value" and not word(n)]
    return out


def _landing(landing: Landing, first: str | None, at: tuple, context: list[ContextPart],
             ops: Mapping[str, Operation]) -> list[tuple[str, Sentence]]:
    """A landing's problems: its cards no declared context's choices, its detail no key of their rows,
    its tag's (`_tag`), its actions no key of their rows holding actions, its starts no field of its
    first step's request that names declared choices (api.md § 4.1)."""
    part = next((c for c in context if c.key == landing.cards), None)
    if part is None:
        return [(key_path((*at, "cards")), _no_context(landing.cards))]
    out = []
    rows = ops[part.choices].result.model_fields.get(part.rows) if part.choices in ops else None
    records = classes(items_of(rows.annotation)) if rows is not None else []
    if landing.detail is not None and (not records or landing.detail not in records[0].model_fields):
        out.append((key_path((*at, "detail")), _no_row_key(part.choices, landing.detail)))
    if landing.tag is not None:
        out += _tag(landing.tag, records, part.choices, at)
    held = records[0].model_fields.get(landing.actions) if records and landing.actions is not None else None
    if landing.actions is not None and (held is None or items_of(held.annotation) is not view.Action):
        out.append((key_path((*at, "actions")), _no_row_key(part.choices, landing.actions, "their actions")))
    if landing.starts is not None:
        field = ops[first].request.model_fields.get(landing.starts) if first in ops else None
        if field is None or field_extras(field).get("choices") is None:
            out.append((key_path((*at, "starts")), say("{field} is no field of {operation}'s request that names declared "
                                                       "choices", field=landing.starts, operation=first)))
    return out


def icons(p: Page) -> list[str]:
    """Every icon the declaration names — a workspace's, a group's of operations, a kind's, a
    section's, a severity's, a scheme's, a control's — each once, sorted: the page's one icon set
    (web.md § 8.7)."""
    return sorted({w.icon for w in p.workspaces} | {g.icon for g in p.groups.values()}
                  | {i for icons in p.kinds.values() for i in icons.values()}
                  | {c.icon for c in p.sections.values()}
                  | {s.icon for s in p.severities.values()} | {t.icon for t in p.schemes} | {p.gate.icon}
                  | {c.icon for c in p.controls.values() if c.icon is not None})


# ------------------------------------------------------------------ the tokens (web.md § 10.1)

class ColourBinding(Model):
    """One word of the declaration bound to its colour token (web.md § 10.1): an element carrying the
    word in its `data-<attribute>` reads the token as `--<attribute>`."""

    attribute: str = Field(description="the data attribute, after `data-`, and the custom property it sets")
    value: str = Field(description="the word the attribute holds")
    token: str = Field(description="the colour token it is bound to — an opacity of the theme among them, `opacity-<name>`")


#: The first line of the page's `tokens.css`: what writes it, from what.
GENERATED = "generated by `femkit schema docs` from femkit/data/web/theme.toml and page.toml -- do not edit"


def bindings(p: Page) -> list[ColourBinding]:
    """The declaration's words bound to their tokens (web.md § 10.1): a block by the word it shows
    (`shows`), a group of operations by its name (`group`), a finding by its severity (`severity`), a
    step by its word (`outcome`), a block by its section (`section`) — a stage's the section it is made
    from — a wire and its slots by what it carries (`wire`), and a box's tag by its place in the graph
    (`tag`)."""
    bound = [("shows", p.shows), ("group", {g: group.accent for g, group in p.groups.items()}),
             ("severity", {s: look.color for s, look in p.severities.items()}), ("outcome", p.outcomes),
             ("section", {s: c.colour for s, c in p.sections.items()}),
             ("wire", {k: c.colour for k, c in p.wires.items()}),
             ("tag", {str(i): token for i, token in enumerate(p.tags)})]
    return [ColourBinding(attribute=a, value=str(k), token=v) for a, words in bound for k, v in words.items()]


def _bound(files: Mapping[str, Carried]) -> list[ColourBinding]:
    """Each file type of ``files`` bound to its colour, as a wire carrying it reads it (`wire`)."""
    return [ColourBinding(attribute="wire", value=name, token=c.colour) for name, c in files.items()]


def file_bindings(p: Page) -> list[ColourBinding]:
    """Each file type the declaration is served with bound to its colour token (web.md § 8.1): what its
    `sheet` writes, bound when the page loads, so a file type an engine adds needs no rebuild."""
    return _bound(p.file_types)


def _css(bound: list[ColourBinding]) -> str:
    """``bound`` as rules of a sheet: an element carrying each word in its `data-<attribute>` reads its
    token as `--<attribute>` — the one writer of a binding, for `tokens.css` and the served sheet alike."""
    return "".join(f'[data-{b.attribute}="{b.value}"] {{ --{b.attribute}: var(--color-{b.token}); }}\n'
                   for b in bound)


def tokens(theme: themes.Theme, p: Page) -> str:
    """The page's `tokens.css`: the theme's tokens, written by the theme's one writer (`themes.sheet`),
    then each of the declaration's words bound to its token, so no page code names a colour."""
    return themes.sheet(theme).css(GENERATED) + "\n" + _css(bindings(p))


def digest(p: Page, schemas: str) -> str:
    """The digest of the declaration, as `GET /api/page` serves it but what it is served with as the
    server runs (`RUN_TIME`), and of the page's schemas, as `schema docs` writes them (web.md § 9.1):
    carried by the bundle built from them, and answered by the server with the declaration, so a page
    newer than the server it talks to says so — and a file type an engine adds, which the page reads
    from the server, makes no page newer."""
    return persist.canonical_sha256({"declaration": p.model_dump(mode="json", by_alias=True, exclude=set(RUN_TIME)),
                                     "schemas": persist.json_value(schemas)})


#: The header of `GET /api/page`'s answer holding the line that restarts the server answering it
#: (web.md § 9.1): a header, since a page newer than that server reads nothing of its declaration.
RESTART_HEADER = "Femkit-Restart"


def restart(p: Page, listen: Listen) -> view.Action:
    """The action that restarts the server listening at ``listen`` (web.md § 9.1): the declaration's
    `restart` naming that server's port or socket, so the line a page newer than it shows restarts it
    and no other."""
    return view.command(view.verb(p.restart), **protocol.target(listen.name))


def _keyed(model: type[Model], name: str) -> str:
    """``name``, a field every ``model`` holds: the key a line of it is told apart by."""
    if not model.model_fields[name].is_required():
        raise ValueError(f"{model.__name__}.{name} is not held by every {model.__name__}: no line is told by it")
    return name


def spoken() -> dict:
    """The grammar the page speaks to the server, each part read from its one home in the server
    (web.md § 8.1): the token's key in the address's fragment, the header it is sent in and its
    scheme, `Authorization: Bearer <token>` (`protocol`); the fields of an apply's body (`Applying`);
    a streamed answer's media type, and the key each of its lines is told apart by — a run started, a
    refusal, a defect, each a field of its model; what ends an address's form (projects.md § 5); and
    the placeholder of a sentence's template, the renderer's own pattern (core.md §§ 2.1, 12)."""
    return {"token": protocol.TOKEN, "header": protocol.AUTHORIZATION, "scheme": protocol.SCHEME,
            "apply": {name: name for name in Applying.model_fields}, "stream": protocol.STREAM,
            "lines": {"started": _keyed(Started, "operation"), "refused": _keyed(view.RefusalAnswer, "refused"),
                      "defect": _keyed(view.DefectAnswer, "defect")},
            "form": grammar.FORM_END, "placeholder": sentence.PLACEHOLDER}


def bundle(p: Page, schemas: str) -> dict:
    """What the bundle carries before any token (web.md §§ 5, 9.1), generated beside the declaration:
    the token gate's words, icon and sentences, the mark's address, the addresses the page is served
    at and its API's routes, the grammar it speaks to the server (`spoken`), the attribute naming the
    scheme chosen — no route answers before the token — and the digest of the declaration and of
    ``schemas``, the page's schemas, it was built from, with what the page says, in the declaration's
    words, where its server answers another: that the server is older than the page, and the words of
    the control that copies the line restarting it — read from the bundle, since an older server's
    declaration may not hold them — and the header holding that line, which each server answers of
    itself (`restart`)."""
    return {"gate": p.gate.model_dump(mode="json"), "mark": p.addresses.bundle + p.app.mark,
            "addresses": p.addresses.model_dump(mode="json"), "grammar": spoken(), "attribute": themes.CHOSEN,
            "digest": digest(p, schemas), "older": {"says": p.says["server-older"], "header": RESTART_HEADER,
                                                    "copy": p.controls["copy"].model_dump(mode="json")}}
