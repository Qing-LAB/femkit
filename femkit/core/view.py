"""The one vocabulary of what a person may read and do (web.md § 7).

Every document the page renders, and every next step any surface shows, is built from these: a
`Help`, an `Action` — an operation with its request, or a shell line — a `Field`, a `Table`. The
command line writes an action as the command a person types (core/commandline.py); the page
draws it as a button.
"""

from __future__ import annotations

import json
import shlex
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any, Iterable, Literal, get_args

from pydantic import BaseModel, ConfigDict, Discriminator, Field as Describe, computed_field, model_validator
from pydantic.fields import FieldInfo

from femkit.core import commandline, reports
from femkit.core.errors import Refusal
from femkit.core.schema import (MANUAL_DIR, PAIRS, QUANTITIES, DeclaredKey, DefinitionError, Model, chapter, chapter_name,
                                described, field_extras, field_named, fragment, key_path, may_hold, naming, narrowed,
                                parse_text, path_fields, render, section, titled, written_keys)
from femkit.core.units import Dimension, UnitError, Units
from femkit.core.sentence import Sentence, say, toml_line, typed


#: What an operation does when it runs (api.md § 2; web.md § 7.2): it only reads; or, planned and
#: applied, it changes things, or removes them — what the page tones its button by.
Effect = Literal["reads", "changes", "removes"]
EFFECTS: tuple[str, ...] = Effect.__args__


@dataclass(frozen=True)
class Verb:
    """An operation by its name, with its request model: declared once, beside the request,
    and read both by the operation's declaration and by every next step that names it. Each
    is known here as it is declared, so a surface writes an action from its call alone; a
    second of one name with another request is a defect, refused where it is made (api.md § 2).
    ``on_machine``: whether the operation acts on the machine it runs on — its environments, its
    settings, its records, the jobs and servers started there: `job launch`, `env install`, `doctor`
    — so a step of it for another machine carries that machine (`Action.on`; api.md § 2.2, web.md
    § 7.2); any other — `study prep`, `study flow` — runs here for any machine, and stays an
    operation. ``effect``: whether it reads, changes or removes (`EFFECTS`) — the one home of whether
    it changes anything: one that does more than read is planned, shown and applied once the person
    agrees (`Operation.changes`), and every action of it carries it, so the page tones its button by
    it and asks before applying one whose effect is not `reads`, deciding neither (web.md § 7.2).
    ``manual``: the chapter of the user manual that explains the command, by its file's name in
    `docs/manual/` — what the command's help ends with, once; never a field's link, which is the
    field's own `manual` (`explained`; core.md § 2; web.md § 7.1); none for a test's own verb,
    as femkit's start refuses one of femkit's naming none (api.md § 6). Every verb declares all
    three: none has a default (api.md § 2)."""

    name: str
    request: type[BaseModel]
    on_machine: bool = field(kw_only=True)
    effect: Effect = field(kw_only=True)
    manual: str | None = field(kw_only=True)

    def __post_init__(self) -> None:
        if self.effect not in EFFECTS:
            raise ValueError(f"the verb {self.name!r} declares the effect {self.effect!r}; an effect is one of "
                             f"{', '.join(EFFECTS)}")
        if self.manual is not None and not chapter_name(self.manual):
            raise ValueError(f"the verb {self.name!r} names {self.manual!r}: a chapter of the manual is a file's "
                             f"name in {MANUAL_DIR}/, ending in .md")
        for key in PAIRS:
            for name, f in self.request.model_fields.items():
                for other in (o for o in naming(f, key) if o not in self.request.model_fields):
                    raise ValueError(f"the verb {self.name!r}: its field {name!r} names {other!r} in `{key}`, which "
                                     f"its request {self.request.__name__} has no field of")
        held = _DECLARED.get(self.name)
        if held is not None and held.request is not self.request:
            raise TypeError(f"the verb {self.name!r} is declared twice: with {held.request.__name__} "
                            f"and with {self.request.__name__}")
        _DECLARED[self.name] = self


#: Every verb declared in this process, one per name: what refuses a second of one name with another
#: request where it is made, and what the registry checks against the operations at start.
_DECLARED: dict[str, Verb] = {}
#: The verbs femkit's start handed down (api.md § 6), by name: the one set a verb is looked up in by
#: its name; None before the start.
_HANDED: dict[str, Verb] | None = None


def declared() -> list[Verb]:
    """Every verb declared in this process so far: what the registry, once every domain is imported,
    checks against the operations it found (api.md § 6) — never a set to look a verb up in."""
    return list(_DECLARED.values())


def provide(verbs: Iterable[Verb]) -> None:
    """The verbs femkit's start hands down (api.md § 6), by `registry.register_verbs`: every name's
    together, what every lookup by name reads from then on, replacing what was handed before."""
    global _HANDED
    _HANDED = {v.name: v for v in verbs}


def _handed() -> dict[str, Verb]:
    if _HANDED is None:
        raise RuntimeError("a verb is looked up by its name before femkit's start handed the verbs down "
                           "(registry.operations, api.md § 6)")
    return _HANDED


def verb(name: str) -> Verb | None:
    """The verb of the operation ``name`` among those femkit's start handed (api.md § 6); None for a
    name no operation has — an action read back that names a withdrawn one. Asked before the start,
    a defect: never an answer from what happens to be imported."""
    return _handed().get(name)


def verbs() -> list[Verb]:
    """Every verb femkit's start handed (api.md § 6); asked before the start, a defect."""
    return list(_handed().values())


class Chapter(Model):
    """A chapter of the user manual, as a help names it, and the section in it where the help names
    one (core.md § 2; docs/README.md § 3.1, M5)."""

    document: str = Describe(description="its file, by its path from the repository's root, "
                                         "`docs/manual/4-check-it.md`: what the document viewer opens")
    title: str = Describe(description="its title, its first heading, `4 · Check it`")
    at: str | None = Describe(default=None, description="the anchor of the section the viewer opens at; none for "
                                                        "the chapter's top")
    section: str | None = Describe(default=None, description="that section's heading, as written: its code spans "
                                                             "said as code")

    @classmethod
    def of(cls, manual: str) -> "Chapter":
        """The chapter ``manual``, by its file's name in `docs/manual/`, and, after `#`, the anchor of
        a section in it — `6-materials.md#a-table`; a name no chapter could have is a ValueError
        (`schema.chapter`)."""
        file, _, at = manual.partition("#")
        return cls(document=str(MANUAL_DIR / file), title=chapter(file), at=at or None,
                   section=section(file, at) if at else None)


class Help(Model):
    """What a person reads beside something they may not understand (web.md § 7.1): its sentence,
    and the chapter of the user manual that explains it — never a contract (core.md § 2)."""

    sentence: str = Describe(description="one plain sentence")
    manual: Chapter | None = Describe(default=None, description="the chapter of the user manual that explains it, "
                                                                "and its section; none where it names none")

    @classmethod
    def of(cls, sentence: str | None, manual: str | None = None) -> "Help | None":
        """A sentence, and ``manual``, where the user manual explains it, by its chapter's file's name
        in `docs/manual/` and, after `#`, a section's anchor (`Chapter.of`) — a field's own place
        there (`explained`), a setting's among them: the one builder of a help a person reads, which
        never cites a contract or the plan (core.md § 2; web.md § 7.1). A name no chapter could have
        is a ValueError."""
        if not sentence:
            return None
        return cls(sentence=sentence, manual=Chapter.of(manual) if manual is not None else None)


def explained(field: FieldInfo) -> str | None:
    """Where the page's help of ``field`` links the manual: the field's own place there, its
    `manual` — a chapter and the section that explains it beyond its sentence, chosen field by
    field — else none (core.md § 2; web.md § 7.1)."""
    return field_extras(field).get("manual")


class Fill(Model):
    """A value an action still needs, asked of the person before it runs: a request field's
    whole value."""

    field: str = Describe(description="the request field it fills")
    label: str = Describe(description="what the value is")
    help: Help | None = Describe(default=None, description="its sentence")
    json_schema: dict[str, Any] = Describe(default_factory=dict, description="the JSON schema fragment of what it may "
                                           "hold, whole: each definition it names carried with it")
    example: str | list[str] | None = Describe(default=None, description="a value that would do: a word, or a list "
                                               "of words where the field takes several")
    required: bool = Describe(default=True, description="whether it must be given: always for an action's value; "
                                                        "for a form's field, where it has no default")

    @classmethod
    def of(cls, request: type[BaseModel], name: str, *, choices: Iterable[str] | None = None,
           **given: Any) -> "Fill":
        """The fill of ``request``'s field ``name`` — the one builder of a fill (web.md § 7.2): ``given``
        what its maker says of it, the rest read from the field — its label its title, a table's column's
        (`schema.titled`), its help
        its description and its own place in the manual (`explained`), its schema fragment whole,
        whether it is required; with ``choices``, the names the field may take for the action's
        subject, narrower than its declaration — the engines that can solve a study — its fragment a
        closed list of them (`schema.narrowed`), so a surface offers those alone."""
        field = request.model_fields[name]
        held = given.get("json_schema") or fragment(request, (field.alias or name,))
        return cls(**{"field": name, "label": field.title or titled(name, field),
                      "help": Help.of(field.description, explained(field)), "required": field.is_required(),
                      **given, "json_schema": held if choices is None else narrowed(held, choices)})


class Call(Model):
    """An operation and its request — the values a fill leaves out are asked for."""

    operation: str = Describe(description="the operation's name, `study.prep`")
    request: dict[str, Any] = Describe(default_factory=dict, description="the request's values, as JSON")


class Action(Model):
    """Something a person may do: an operation with its request, or a shell line that is no
    operation — a shell's activation, a scheduler's interactive command — on this machine, or on
    another, `on`, where a surface writes it as a line for that machine and never runs it. Its
    line and its effect are its operation's, computed from its call and serialized with it (web.md
    § 7.2), never stored beside it: each is computed from the verb femkit's start handed under its
    operation's name (`verb`), an action read back from a file femkit keeps as one just made."""

    label: str = Describe(description="what it says")
    note: str | None = Describe(default=None, description="a remark the command line writes after it")
    call: Call | None = Describe(default=None, description="the command it runs; none for a shell line")
    shell: str | None = Describe(default=None, description="the shell line to type, for what is no femkit command")
    fills: list[Fill] = Describe(default_factory=list, description="each value still to fill, in the order asked")
    help: Help | None = Describe(default=None, description="what it does")
    on: str | None = Describe(default=None, description="the machine to type it on, by its record's name, its paths "
                              "from the project's folder; none: this machine", json_schema_extra={"doc": "web.md § 7.2"})

    @model_validator(mode="before")
    @classmethod
    def _computed_unread(cls, data: Any) -> Any:
        """What is computed from its call — its line, its effect — is never read back, the one place
        it is dropped: an action written as JSON, as a lock's file and a plan held in another's hold
        it, reads as itself."""
        return {k: v for k, v in data.items() if k not in cls.model_computed_fields} if isinstance(data, dict) else data

    def verb(self) -> Verb | None:
        """The verb its call runs, the one femkit's start handed under its operation's name (api.md
        § 6) — none for a shell line. A name no verb was handed for is a defect where it is read:
        `schema check` and the maker's check refuse it first."""
        if self.call is None:
            return None
        found = verb(self.call.operation)
        if found is None:
            raise KeyError(f"no operation is named {self.call.operation!r}")
        return found

    @computed_field(description="the line to type, a value still to fill written as what it asks for",
                    json_schema_extra={"doc": "web.md § 7.2"})
    @property
    def command(self) -> str:
        """The command a person types, written from the call by the command line's own mapping
        (core/commandline.py): a value still to fill as what it asks for, never its example
        (`filled`); a shell line with each of its placeholders so (`shell`)."""
        if self.call is None:
            return _line(self.shell or "", self.fills)
        held = self.verb()
        return commandline.typed(commandline.words(held.name, held.request, self.call.request, filled(self.fills)))

    @computed_field(description="whether its command reads, changes or removes; none for a shell line",
                    json_schema_extra={"doc": "api.md § 2"})
    @property
    def effect(self) -> Effect | None:
        return self.verb().effect if self.call is not None else None

    def named(self) -> str | None:
        """Its label, where it says more than its command — the words a state's table or the step's
        maker gives it (web.md § 7.2: "what a person reads on it"); None where it is the command's
        own words, as `command` and `shell` label a step that is given none."""
        if self.call is None:
            bare = _line(self.shell or "", self.fills)
        else:
            held = self.verb()
            bare = " ".join(commandline.words(held.name, held.request, self.call.request, filled(self.fills)))
        return None if self.label == bare else self.label

    def remarks(self) -> list[str]:
        """What a command line writes after it, as help (web.md § 7.2): its note; for another machine,
        where it is typed — on that machine, in the project's folder there where a path field of its
        request is given; and each value still to fill's example, said as one, as words of a shell
        line, one for each of its words, so it runs as typed."""
        where = []
        if self.on is not None:
            given = self.call is not None and any(self.call.request.get(k) is not None
                                                  for k in path_fields(self.verb().request))
            where = [f"on the machine {self.on} describes" + (", in the project's folder there" if given else "")]
        examples = [f"{f.field.upper()} e.g. {typed(commandline.as_words(f.example))}"
                    for f in self.fills if f.example is not None]
        return [*filter(None, [self.note]), *where, *examples]

    def __str__(self) -> str:
        """The one line the command line writes for it, wherever it stands — under a next block's
        heading, under a finding, in a table's cell (api.md § 4.4): its command, then after `#` its
        label where it says more than the command (`named`), then its remarks."""
        said = [*filter(None, [self.named()]), *self.remarks()]
        return self.command + (f"   # {'; '.join(said)}" if said else "")


def filled(fills: Iterable[Fill]) -> dict[str, str]:
    """Each value still to fill, as a command line writes it: what it asks for — the field, in
    capitals, as the command line's help names it — never its example, which is said apart as help
    (workflow.md § 7: "never an example written as if it were theirs")."""
    return {f.field: f.field.upper() for f in fills}


def _line(line: str, fills: Iterable[Fill]) -> str:
    """A shell line as a person types it: each value still to fill, a placeholder of the core's
    grammar (`{name}`, core.md § 2.1), written as what it asks for (`filled`)."""
    fills = list(fills)
    return render(line, filled(fills)) if fills else line


@dataclass(frozen=True)
class OtherMachine:
    """The machine a step is for, where it is not the one the page or the command line runs on
    (web.md § 7.2): its record's name, and the folder a line typed there starts in — the project's —
    from which each path field of a step's request is given; none where a step names no path."""

    name: str
    folder: Path | None = None


def at(action: Action, machine: OtherMachine | None) -> Action:
    """``action`` as the machine ``machine`` takes it (web.md § 7.2; workflow.md § 7): for this
    machine — no ``machine`` — as it is; for another, a step of an operation that acts on the machine it
    runs on, as its verb declares it (`Verb.on_machine`), or a shell line, carrying that machine,
    `on` — a line for that machine, never run here — each field its request's model declares names
    a folder or a file (`path`), and no other, given by its path from ``machine.folder`` where it
    lies there; any other operation runs here for any machine, and stays the operation it is. The one
    way a step is made for another machine."""
    if machine is None:
        return action
    if action.call is None:
        return action.model_copy(update={"on": machine.name})
    held = action.verb()
    if not held.on_machine:
        return action
    request = action.call.request
    inside = {k: _from(machine.folder, request[k]) for k in path_fields(held.request) if isinstance(request.get(k), str)}
    return action.model_copy(update={"on": machine.name, "call": action.call.model_copy(
        update={"request": {**request, **inside}})})


def _from(folder: Path | None, path: str) -> str:
    """A folder's or a file's path as a line typed in ``folder`` names it: from there where it lies
    there, else as it is."""
    return path if folder is None or not Path(path).is_relative_to(folder) else \
        Path(path).relative_to(folder).as_posix()


def command(verb: Verb, *, label: str | None = None, note: str | None = None,
            fills: Iterable[Fill] = (), on: OtherMachine | None = None, **values: Any) -> Action:
    """The action that runs ``verb``'s operation with ``values`` — for the machine ``on``, where it
    is another's, as `at` takes it there: its command written once, by the command line's own
    mapping, a value still to fill shown as what it asks for (`filled`), the help of each field
    linking its own place in the manual (`explained`). Never `machine`: a request may hold a field
    of that name, the machine whose run folder a command reads (jobs.md § 1)."""
    operation, request = verb.name, verb.request
    fields = request.model_fields
    unknown = (set(values) | {f.field for f in fills}) - set(fields)
    if unknown:
        raise ValueError(f"{operation}: {request.__name__} has no field {sorted(unknown)}")
    fills = [Fill.of(request, f.field, **f.model_dump(exclude={"required"}, exclude_defaults=True)) for f in fills]
    words = commandline.words(operation, request, values, filled(fills))
    return at(Action(label=label or " ".join(words), note=note,
                     call=Call(operation=operation, request=json.loads(json.dumps(values, default=str))),
                     fills=fills), on)


def shell(line: str, *, note: str | None = None, fills: Iterable[Fill] = (),
          machine: OtherMachine | None = None) -> Action:
    """A line a person types that is no operation of femkit's — for the machine ``machine``, where it
    is another's — each value it still needs, one only the person knows, a placeholder of the core's
    grammar, `{name}`, with its fill: written as what it asks for, its example said apart as help,
    never an example written into the line as if it were theirs (web.md § 7.2)."""
    fills = list(fills)
    return at(Action(label=_line(line, fills), shell=line, note=note, fills=fills), machine)


#: The shell's word that enters a folder: the line that opens a stage's folder (web.md § 7.6, `opens`).
ENTER = "cd"


def entering(folder: str, machine: OtherMachine | None = None) -> Action:
    """The line that opens ``folder`` — a shell line entering it, `cd <folder>`, the folder quoted where
    the shell needs it — for the machine ``machine``, where it is another's, as every line for another
    machine is written (`shell`; web.md §§ 7.2, 7.6): the one writer of it."""
    return shell(shlex.join([ENTER, folder]), machine=machine)


def entered(action: Action) -> str:
    """The folder the line `entering` wrote enters, as the shell splits the line: what the command line,
    which has no inspector, writes as the folder's path (web.md § 7.6)."""
    return shlex.split(action.shell or "")[-1]


class Field(Model):
    """One value as a person sees it, and the action that writes it: a setting, or a key a part's
    file may hold (web.md § 7.3)."""

    label: str = Describe(description="what it is called")
    key: str | None = Describe(default=None, description="for a key a file may hold, its path from the file's top, as "
                                                         "a finding names it (`Issue.key`)",
                               json_schema_extra={"doc": "web.md § 8.3"})
    required: bool = Describe(default=False, description="whether what holds it must state it")
    value: str | None = Describe(default=None, description="its value as its file writes it, in TOML; none when unset")
    json_schema: dict[str, Any] = Describe(default_factory=dict, description="the JSON schema of what it may hold, "
                                           "with a quantity's units as `units` and `unit`")
    help: Help | None = Describe(default=None, description="its sentence, and the manual's chapter that explains it")
    set: Action | None = Describe(default=None, description="the action that writes it; its value is the fill")

    @classmethod
    def keys(cls, model: type[BaseModel], text: str | None, declared: Iterable[DeclaredKey],
             units: Units) -> list["Field"]:
        """Every key a file of ``model`` holding ``text`` may hold (web.md §§ 7.3, 8.3) — the one
        builder of a part's keys: each key its schema names there (`schema.may_hold`), and each key
        ``declared`` states beside it — a formulation's, the property list's — whose statement wins
        where it names a key the schema names too, as a key's help is read (`help_findings`). Each
        its key path as the file writes it; whether it must be stated; its value as the file sets
        it; the loader's own fragment at its path (`schema.fragment`), with what its declaration adds
        — its values as `enum`, its unit — and, for a quantity of a known dimension, that dimension
        and the unit table's symbols for it (core.md § 11); and its help: its sentence as the
        template's comment above it reads (`described`, `help_text`), and its field's own place in the
        manual (`explained`), or a declared key's — never a contract (core.md § 2; web.md § 7.1)."""
        try:
            data = parse_text(text, "") if text is not None else {}
        except DefinitionError:      # not TOML: its keys as its lines show them, no value read
            data = {}
        stated = {d.path: d for d in declared}
        out: list[Field] = []
        for k in may_hold(model, written_keys(text)):
            d = stated.pop(k.path, None)
            if d is not None:
                out.append(cls._declared(model, d, units, data))
                continue
            kind = field_extras(k.field).get("quantity")
            fixed = QUANTITIES[kind].dimension if kind in QUANTITIES else None
            out.append(cls._key(model, k.path, described(k.field), explained(k.field),
                                k.field.is_required(), {}, [fixed] if fixed is not None else [], units,
                                _set(data, k.path, k.leaf)))
        return out + [cls._declared(model, d, units, data) for d in stated.values()]

    @classmethod
    def _declared(cls, model: type[BaseModel], d: DeclaredKey, units: Units, data: dict) -> "Field":
        """A key a declaration states, as `keys` builds it: one value, unless the loader's fragment at
        its path is a table of keys — a property's datasets."""
        dimensions = []
        for unit in d.units:
            try:
                dimensions.append(units.unit(unit).dimension)
            except UnitError:
                continue                                    # the declaration's own check says why
        added = {**({"enum": list(d.values)} if d.values else {}), **({"unit": d.unit} if d.unit else {})}
        leaf = fragment(model, d.path).get("type") != "object"
        return cls._key(model, d.path, d.help(), d.manual, d.required, added, dimensions, units,
                        _set(data, d.path, leaf))

    @classmethod
    def _key(cls, model: type[BaseModel], path: tuple[str, ...], sentence: str, manual: str | None, required: bool,
             added: dict[str, Any], dimensions: list[Dimension], units: Units, value: str | None) -> "Field":
        """One key: the loader's fragment at its path with what is ``added``, and its dimensions'."""
        return cls(label=str(path[-1]), key=key_path(path), required=required, value=value,
                   json_schema=_dimensioned({**fragment(model, path), **added}, dimensions, units),
                   help=Help.of(sentence, manual))

    @classmethod
    def named(cls, key: str, label: str, sentence: str, manual: str | None, held: str, unit: str | None,
              dimension: Dimension | None, units: Units) -> "Field":
        """A name a script reads under `defs`, as its editor offers it (web.md § 8.3; translation.md
        § 10): its chain, ``key``; what a script writes, ``label``; its fragment of JSON type ``held``,
        with its ``unit`` and its ``dimension``'s, as a key's are; and its sentence."""
        return cls(label=label, key=key, required=True,
                   json_schema=_dimensioned({"type": held, **({"unit": unit} if unit else {})},
                                            [dimension] if dimension is not None else [], units),
                   help=Help.of(sentence, manual))


def _dimensioned(shape: dict[str, Any], dimensions: list[Dimension], units: Units) -> dict[str, Any]:
    """A key's fragment with its dimensions' (web.md § 8.3): the one dimension as `dimension`, base unit
    to power, where it has one; the unit table's symbols for them as `units`."""
    held = list(dict.fromkeys(dimensions))
    if len(held) == 1:
        shape["dimension"] = dict(held[0])
    if held:
        shape["units"] = sorted({s for d in held for s in (units.of(d) if d else ["1"])})
    return shape


def _set(data: Any, path: tuple[str, ...], leaf: bool) -> str | None:
    """The value ``data`` sets at ``path``, as its file writes it on one line — a table of keys none:
    its keys are their own; none where it sets none."""
    for key in path:
        if not isinstance(data, dict) or key not in data:
            return None
        data = data[key]
    return toml_line(data) if leaf or not isinstance(data, dict) else None


class Column(Model):
    """One column of a table: one field of its row model, or one for each name a field holds (web.md
    § 7.5)."""

    key: str = Describe(description="the rows' key it shows: its field's name; for a column named by data, the "
                                    "field's name and the name, `<key>:<name>`")
    label: str = Describe(description="its heading: its field's title, else its key, spaces for underscores; for a "
                                      "column named by data, the name")
    help: Help | None = Describe(default=None, description="what it holds: its field's description; for a column "
                                                           "named by data, its operation's own line")


def column(model: type[BaseModel], key: str, name: str | None = None, operation: Any = None, **values: Any) -> Column:
    """The one maker of a table's column (web.md § 7.5). The column of ``model``'s field ``key``: its
    label the field's short name — the `title` its declaration gives, else its key with spaces for
    underscores — its help the field's description, naming no chapter: a table knows no command,
    whose help names its chapter (web.md § 7.1); never a heading written by hand. Given ``name``, the
    column for that name the field holds many of, named by data — an observable's, a coordinate's: its
    label the name, its key `<key>:<name>`, its help the line of ``operation``'s own words in
    `reports.toml` the field declares as its columns' help (`reports.COLUMN`), filled with the name and
    ``values`` by the message renderer. A field the model lacks, one with no description, or, for a
    name, one declaring no such line, makes none."""
    found = field_named(model, key)
    if found is None:
        raise ValueError(f"{model.__name__} has no field {key!r}: a table's column is a field of its row model")
    if name is not None:
        line = field_extras(found[1]).get(reports.COLUMN)
        if line is None:
            raise ValueError(f"{model.__name__}.{key} declares no `{reports.COLUMN}` line: a column named by data takes its "
                             "help from its operation's words")
        return Column(key=f"{key}:{name}", label=name, help=Help.of(reports.line(operation, line, name=name, **values)))
    described = found[1].description
    if not described:
        raise ValueError(f"{model.__name__}.{key} has no description: a column's label and help are its field's")
    label = found[1].title or titled(key, found[1])
    return Column(key=key, label=label, help=Help.of(described))


def cell(value: Any) -> "str | Action":
    """A table's cell as its report writes it (web.md § 7.5): an `Action`, a row's own next step, as
    it is; a text as it is; none an empty cell; any other value by the message renderer's form of its
    type, set apart nowhere — a number by the one writer of a number, a list joined by the one joiner
    (core.md § 12). No renderer writes a cell its own way."""
    if isinstance(value, (str, Action)):
        return value
    if value is None:
        return ""
    return "".join(p.text for p in say("{value}", value=value).pieces())


class Table(Model):
    """Rows under their columns (web.md § 7.5): each column a field of a row model, `column`; a cell
    holds text its report wrote, or an `Action` — a row's own next step (`cell`)."""

    kind: Literal["table"] = "table"
    columns: list[Column] = Describe(default_factory=list)
    rows: list[dict[str, str | Action]] = Describe(default_factory=list)

    @classmethod
    def of(cls, model: type[BaseModel], rows: Iterable[dict[str, Any]], *keys: str) -> "Table":
        """A table of rows of ``model``: a column for each of its fields ``keys`` names, in order, as
        `column` makes it; each row its cells by those keys — one naming no column is refused."""
        return cls.over([column(model, k) for k in keys], rows)

    @classmethod
    def over(cls, columns: list[Column], rows: Iterable[dict[str, Any]]) -> "Table":
        """A table under ``columns`` — each made by `column`, of one row model or of several, as a
        table of a case's stages takes the case's ID from the case — each row its cells by their keys,
        each written as a cell is (`cell`); one naming no column is refused."""
        rows, keys = list(rows), {c.key for c in columns}
        stray = sorted({k for row in rows for k in row} - keys)
        if stray:
            raise ValueError(f"a row names {', '.join(stray)}, which no column of its table shows")
        return cls(columns=columns, rows=[{k: cell(v) for k, v in row.items()} for row in rows])


class Text(Model):
    """One line a person reads (web.md § 7.7)."""

    kind: Literal["text"] = "text"
    text: str


class Code(Model):
    """Text a person copies as it is — a diagram's source, a file's lines (web.md § 7.7): the
    command line prints it untouched, the page shows it as a block of code."""

    kind: Literal["code"] = "code"
    text: str


class Next(Model):
    """A heading and the actions under it: what a person may do next (web.md § 7.7)."""

    kind: Literal["next"] = "next"
    label: str
    actions: list[Action] = Describe(default_factory=list)


class Report(Model):
    """What a result shows a person, as data; its findings follow its blocks (web.md § 7.7). A graph
    is a block like any other: the page draws it, the command line writes it as its tables."""

    blocks: list[Annotated[Text | Code | Table | Graph | Next, Discriminator("kind")]] = Describe(default_factory=list)


# ------------------------------------------------------------------ the graph (web.md § 7.6)
#
# One document shape for every diagram the page draws — the description a person writes, the
# workflow derived from it, its execution — built by the operation that derives it and drawn by
# the one graph element. A node's issues are the vocabulary's findings, `Issue` (core.md § 10),
# which names its next steps by `Action` above: its module is bound at the end of this one.

#: One plain word per block a diagram draws (web.md § 7.6): the closed list a state table of a thing
#: drawn as a block declares its states' words in (core.md § 7), and the page colors a block by.
Shows = Literal["up to date", "needs update", "needs attention", "waiting", "running", "failed"]
#: What a node of a diagram is (web.md § 7.6): a part of a project, an object inside one, or a stage
#: of a study's workflow — its `kind` within that, as its declaration names it, so the mesh recipe
#: (`part`, `mesh`) and the mesh stage (`stage`, `mesh`) are told apart.
Family = Literal["part", "object", "stage"]
PART, OBJECT, STAGE = get_args(Family)
#: Which way a port faces (web.md § 7.6): what its node reads or takes, or what it gives.
Side = Literal["in", "out"]
IN, OUT = get_args(Side)
#: What a box groups (web.md § 7.6): a grouping folder, a case, the study's geometries. A case's box
#: and the study's geometries' are the study's jobs (jobs.md § 1.2).
BoxKind = Literal["folder", "case", "shared"]
FOLDER, CASE, SHARED = get_args(BoxKind)


class NodeFile(Model):
    """A file a node opens as (web.md § 7.6): its text as the file holds it and its SHA-256, read
    once by the door (projects.md § 6), which a save sends back (projects.md § 7); and, for a script,
    the names under `defs` it can read, its own keys (web.md § 8.3)."""

    address: str = Describe(description="the file, by its address: a part's own, `mesh:fine`, or a folder part's "
                                        "file, `component:bowtie@geometry.py`",
                            json_schema_extra={"doc": "projects.md § 5"})
    path: str = Describe(description="the file as a finding names it: a project's by its path from the project's "
                                     "folder, a global library's in full", json_schema_extra={"doc": "core.md § 10"})
    text: str | None = Describe(default=None, description="its text as the file holds it, comments kept; none where "
                                                          "it could not be read")
    sha256: str | None = Describe(default=None, description="the SHA-256 of its bytes as they were read; none where "
                                                            "it could not be read")
    save: Action | None = Describe(default=None, description="the action that saves it exactly as you typed it, "
                                                             "`project save`; none where it cannot be saved here",
                                   json_schema_extra={"doc": "projects.md § 7"})
    keys: list[Field] = Describe(default_factory=list, description="for a script, the names under `defs` it can read, "
                                 "each a key its editor offers; none for a part's own file, whose keys are its "
                                 "node's", json_schema_extra={"doc": "web.md § 8.3"})


class Fact(Model):
    """What a person reads of a node, built by the operation that draws it and drawn generically
    (web.md § 7.6), in the person's own names and values: the cases a study makes now, a definition's
    value, a condition's kind, the environment a stage runs in."""

    label: str = Describe(description="what it is")
    value: str = Describe(description="what it is now")
    shows: Shows | None = Describe(default=None, description="the block word it shows, where it is a state's")


class Named(Model):
    """A node as what a person calls it, and by its address, which a press follows (web.md § 7.6,
    `record`): a part by its kind and its name, a stage by its job and its label."""

    address: str = Describe(description="its address, which a press follows", json_schema_extra={"doc": "projects.md § 5"})
    label: str = Describe(description="what a person calls it")


class GraphPort(Model):
    """A field or an artifact a node takes or gives, typed by its declaration: a `ref` annotation
    (core.md § 2), or an artifact type (workflow.md § 2.2)."""

    name: str = Describe(description="its key: the name a wire names it by — a group's, a key's, or a stage's role")
    label: str = Describe(default="", description="what you read of it: the group it is on, or its key's last name; "
                                                  "none for a stage's, whose wire says what flows",
                          json_schema_extra={"doc": "web.md § 7.6"})
    side: Side = Describe(description="`in` for what the node reads or takes; `out` for what it gives")
    accepts: list[str] = Describe(description="the types it takes or gives: `physics`, `group`, `geometry/xao`")
    names: list[str] = Describe(default_factory=list, description="what the field holds, as its file writes it: the "
                                                                  "group, the material, the definition; none for a "
                                                                  "port a wire leaves")
    file: str | None = Describe(default=None, description="for a stage's output, its file in the stage's newest "
                                                          "finished run; none before one finished",
                                json_schema_extra={"doc": "workflow.md § 8"})
    actions: list[Action] = Describe(default_factory=list, description="for a stage's output, the lines that open "
                                     "it; none for a file femkit opens no way",
                                     json_schema_extra={"doc": "workflow.md § 8"})


class GraphNode(Model):
    """A part, an object inside one, or a stage, as a diagram shows it: one field list for every
    node (web.md § 7.6)."""

    address: str = Describe(description="its address", title="node", json_schema_extra={"doc": "projects.md § 5"})
    family: Family = Describe(description="what it is: a part, an object inside one, or a stage")
    kind: str = Describe(description="its kind: a part's, an object's type, or a stage's")
    type: str | None = Describe(default=None, description="its type within its kind, where its declaration has "
                                                          "one: a condition's kind, a source's")
    part: str | None = Describe(default=None, description="for an object, the address of the part holding it")
    label: str = Describe(description="what you call it: a part by its name, an object by its key, a stage by its "
                                       "kind, with what tells it apart from another of its kind in its job",
                          json_schema_extra={"doc": "web.md § 7.6"})
    note: str | None = Describe(default=None, description="your note on it, from its file; none for a stage",
                                json_schema_extra={"doc": "web.md § 2.2"})
    section: str | None = Describe(default=None, description="the section it is shown in: for a stage, the one it "
                                                             "is made from, whose look its card wears",
                                   json_schema_extra={"doc": "web.md § 7.6"})
    state: str | None = Describe(default=None, description="for a part or a stage, its state's name, as its table "
                                                           "names it: the inspector says it beside the word",
                                 json_schema_extra={"doc": "api.md § 4.4"})
    shows: Shows | None = Describe(default=None, description="for a part or a stage, its block's one plain word")
    ports: list[GraphPort] = Describe(default_factory=list, description="the fields or the artifacts it takes or "
                                                                        "gives, each typed")
    issues: list[_issues.Issue] = Describe(default_factory=list, description="the findings that name it",
                                           title="findings")
    files: list[NodeFile] = Describe(default_factory=list, description="for a part, its files with their text; none for an "
                                 "object or a stage", json_schema_extra={"doc": "web.md § 8.3"})
    keys: list[Field] = Describe(default_factory=list, description="for a part, every key its file may hold, with its "
                                 "help: what the page's editor explains and offers", json_schema_extra={
                                     "doc": "web.md § 8.3"})
    facts: list[Fact] = Describe(default_factory=list, description="what its card says of it, in your names and "
                                 "values; for a stage, what it is made from, the same on every machine")
    run: list[Fact] = Describe(default_factory=list, description="for a stage, its run part: what only the machine's "
                               "runs give — the environment it runs in, whether it converged, what its newest run "
                               "read, its sets' count; none without a machine", json_schema_extra={"doc": "web.md § 7.6"})
    opens: Action | None = Describe(default=None, title="folder", description="for a stage on a machine, the line that "
                                    "opens its folder; none without a machine, or before prep writes the folder",
                                    json_schema_extra={"doc": "web.md § 7.6"})
    record: list[Named] = Describe(default_factory=list, description="for a stage, the parts and stages its record "
                                   "names: what it is made from", json_schema_extra={"doc": "workflow.md § 3"})
    engine: str | None = Describe(default=None, description="for a stage of a kind keyed by the engine, its engine; "
                                                            "none for every other node",
                                  json_schema_extra={"doc": "web.md § 7.6"})
    actions: list[Action] = Describe(default_factory=list, description="its state's next steps")


class Wire(Model):
    """One reference, or one artifact flowing, of the type both ends declare, in one direction
    everywhere: from what gives or is named to what takes or names it (web.md § 7.6)."""

    source: str = Describe(description="the node that gives, or is named", title="from")
    source_port: str | None = Describe(default=None, description="the port it leaves by: an output, or a group a "
                                                                 "component promises; none for a whole node",
                                       title="from port")
    target: str = Describe(description="the node that takes, or names", title="to")
    target_port: str | None = Describe(default=None, description="the port it reaches: the input it feeds, or the key "
                                       "that names; none for a definition used in a value, or an axis",
                                       title="to port")
    type: str = Describe(description="what it carries: a reference's type, `definition`, a node's kind, or a file type")
    address: str | None = Describe(default=None, description="for a reference, the address of the value that names; "
                                                             "none for a file flowing", title="written at")
    key: str | None = Describe(default=None, description="for a reference, the key that names it in the naming part's "
                                                         "file",
                               json_schema_extra={"doc": "web.md § 7.6"})


class Box(Model):
    """A box drawn around nodes: a grouping folder, a case, the study's geometries, or a job — a box,
    since "group" names a geometry's named group. Boxes of one kind never overlap."""

    address: str = Describe(description="what it is: a folder by its path, a case by its file's, the study's "
                                        "geometries by their cases' boxes joined by `+`")
    label: str = Describe(description="what you call it: a grouping folder by its name, a case's job by its axis "
                                       "values, the study's geometries `geometry`", title="box",
                          json_schema_extra={"doc": "web.md § 7.6"})
    kind: BoxKind = Describe(description="what it groups")
    members: list[str] = Describe(default_factory=list, description="the nodes and boxes inside it, by their "
                                                                    "addresses")
    state: str | None = Describe(default=None, description="for a job's box: the job's state; none before prep",
                                 json_schema_extra={"doc": "jobs.md § 5.5"})
    shows: Shows | None = Describe(default=None, description="for a job's box: the word its card shows")
    actions: list[Action] = Describe(default_factory=list, description="for a job's box: the job's next steps")


class Graph(Model):
    """Every diagram the page draws, one shape (web.md § 7.6): a block of a report (§ 7.7)."""

    kind: Literal["graph"] = "graph"
    nodes: list[GraphNode] = Describe(default_factory=list, description="its nodes, in reading order: by section, or "
                                                                        "a workflow's by case")
    wires: list[Wire] = Describe(default_factory=list, description="its wires")
    boxes: list[Box] = Describe(default_factory=list, description="its boxes")
    heads: str | None = Describe(default=None, description="the node that heads it, by its address: listed and never "
                                                           "drawn, its facts heading what is drawn; none for a workflow",
                                 json_schema_extra={"doc": "web.md § 7.6"})


# ------------------------------------------------------------------ the routes' answers (web.md § 1)

class RefusalAnswer(Model):
    """A refusal, as `--json` prints it and a route answers it: its kind, why, and what a person
    may do instead."""

    refused: str = Describe(description="the kind of refusal, `Refused`, `PlanStale`, …")
    code: str = Describe(description="which refusal of its kind: what a script tells it apart by")
    subject: str | None = Describe(default=None, description="what it is about")
    message: str = Describe(description="why: its sentence written whole")
    sentence: Sentence = Describe(description="why, its template and its values kept apart, each value by its name",
                                  json_schema_extra={"doc": "core.md § 12"})
    issues: list[_issues.Issue] = Describe(default_factory=list, description="the findings it rests on, every one, "
                                           "shown before its sentence", json_schema_extra={"doc": "core.md § 9"})
    next: list[Action] = Describe(default_factory=list, description="what you may do instead")

    @classmethod
    def of(cls, exc: Refusal) -> "RefusalAnswer":
        return cls(refused=exc.kind, code=exc.code, subject=exc.subject, message=str(exc.sentence),
                   sentence=exc.sentence, issues=list(exc.issues), next=list(exc.next))


class DefectAnswer(Model):
    """An error femkit did not expect: its kind and the operation's log, never a stack trace."""

    defect: str = Describe(description="the kind of error")
    message: str = Describe(default="an error femkit did not expect: a defect, or a system it needs that is "
                                    "unavailable", description="what is said")
    log: str | None = Describe(default=None, description="the command's log, where one was written")

    @classmethod
    def of(cls, exc: BaseException) -> "DefectAnswer":
        return cls(defect=type(exc).__name__, log=getattr(exc, "femkit_log", None))


class OperationInfo(Model):
    """One operation as `GET /api/operations` lists it."""

    name: str = Describe(description="`group.verb`")
    description: str = Describe(description="its help")
    effect: Effect = Describe(description="whether it only reads, run at once, or changes or removes, planned and run "
                                          "once you agree",
                              json_schema_extra={"doc": "api.md § 2"})
    group: str = Describe(description="its command group, `\"\"` for none", json_schema_extra={"doc": "api.md § 6"})
    words: list[str] = Describe(description="its command, the words after `femkit`, as the command line spells it",
                                json_schema_extra={"doc": "api.md § 4.1"})
    routes: dict[str, str] = Describe(description="each route it is served at, by the route's name: its run for one "
                                                  "that reads; its plan and its apply for one that changes",
                                      json_schema_extra={"doc": "web.md § 1"})
    fills: list[Fill] = Describe(default_factory=list, description="each value its form asks for")
    request: dict[str, Any] = Describe(description="its request's JSON schema")
    result: dict[str, Any] = Describe(description="its result's JSON schema")
    choices: dict[str, list[str]] = Describe(default_factory=dict, description="for each field naming a template, an "
                                             "importer or an environment, the names it takes now",
                                             json_schema_extra={"doc": "api.md § 4.1"})


class Shown(Model):
    """What the page reads of every result (api.md § 2.3): its report and its findings, whether it is
    live, and, for an outcome, how it ended and its log — every other field the result's own, carried
    as it is."""

    model_config = ConfigDict(extra="allow", frozen=True)

    report: Report = Describe(description="what the command shows", json_schema_extra={"doc": "web.md § 7.7"})
    issues: list[_issues.Issue] = Describe(default_factory=list, description="its findings")
    live: bool = Describe(default=False, description="whether what it shows may change with no action of the "
                                                     "page's: the page reads it again at an interval while it is so",
                          json_schema_extra={"doc": "web.md § 9.1"})
    status: Literal["done", "failed", "planned"] | None = Describe(
        default=None, description="for an outcome, how it ended; `planned` before it runs")
    log: str | None = Describe(default=None, description="for an outcome, the folder of its log")


class RunAnswer(Model):
    """A read-only operation's answer."""

    ok: bool
    result: Shown


class Ended(Model):
    """The last line of an apply's answer, or the answer of an apply that ended before starting."""

    ok: bool
    outcome: Shown


class Lines(Model):
    lines: list[str] = Describe(default_factory=list, description="a step's log's last lines")


class Proof(Model):
    proof: str = Describe(description="the server's token's HMAC of the nonce given")


class Documents(Model):
    files: list[str] = Describe(description="every document the viewer shows")


class DocumentHeading(Model):
    level: int
    text: str
    anchor: str = Describe(description="its link anchor, by GitHub's rule")


class Document(Model):
    path: str
    text: str
    headings: list[DocumentHeading]


class Image(Model):
    path: str
    type: str = Describe(description="its media type")
    data: str = Describe(description="its bytes, in base64")


# The findings a graph's node holds are `Issue`s, whose next steps are this module's `Action`s: the
# module is bound here, at the end, so either module may be imported first. Each model above that
# names it is completed when it is first used.
import femkit.core.issues as _issues  # noqa: E402
