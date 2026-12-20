"""A next step, and the verbs it is made of (web.md § 7.2; api.md §§ 2, 6).

Every next step any surface shows is an `Action`: an operation with its request, `Call`, or a shell
line that is no operation, with each value it still needs, `Fill`, what it does, a help
(core/help.py), and the machine it is typed on. Its command line and its effect are
computed from its operation's verb, by the command line's own mapping (core/commandline.py), so the
command line writes it as the command a person types and the page draws it as a button. The makers
of a step are `command`, `shell` and `at`, for another machine. Each `Verb` is an operation's name
with its request model, its effect and its manual chapter; femkit's start hands every registered one
down, `provide`, and a step names its operation's by `verb` (api.md § 6).

It lies below `issues`, `view` and every domain, which name a next step by it; a refusal holds its
next steps by their type alone (core.md §§ 1, 9).
"""

from __future__ import annotations

import json
import shlex
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Literal

from pydantic import BaseModel, Field, computed_field, model_validator

from femkit.core import commandline
from femkit.core.help import Help, explained
from femkit.core.schema import (MANUAL_DIR, PAIRS, Model, chapter_name, fragment, naming, narrowed, path_fields, render,
                                titled)
from femkit.core.sentence import typed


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


class Fill(Model):
    """A value an action still needs, asked of the person before it runs: a request field's
    whole value."""

    field: str = Field(description="the request field it fills")
    label: str = Field(description="what the value is")
    help: Help | None = Field(default=None, description="its sentence")
    json_schema: dict[str, Any] = Field(default_factory=dict, description="the JSON schema fragment of what it may "
                                        "hold, whole: each definition it names carried with it")
    example: str | list[str] | None = Field(default=None, description="a value that would do: a word, or a list "
                                            "of words where the field takes several")
    required: bool = Field(default=True, description="whether it must be given: always for an action's value; "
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

    operation: str = Field(description="the operation's name, `study.prep`")
    request: dict[str, Any] = Field(default_factory=dict, description="the request's values, as JSON")


class Action(Model):
    """Something a person may do: an operation with its request, or a shell line that is no
    operation — a shell's activation, a scheduler's interactive command — on this machine, or on
    another, `on`, where a surface writes it as a line for that machine and never runs it. Its
    line and its effect are its operation's, computed from its call and serialized with it (web.md
    § 7.2), never stored beside it: each is computed from the verb femkit's start handed under its
    operation's name (`verb`), an action read back from a file femkit keeps as one just made."""

    label: str = Field(description="what it says")
    note: str | None = Field(default=None, description="a remark the command line writes after it")
    call: Call | None = Field(default=None, description="the command it runs; none for a shell line")
    shell: str | None = Field(default=None, description="the shell line to type, for what is no femkit command")
    fills: list[Fill] = Field(default_factory=list, description="each value still to fill, in the order asked")
    help: Help | None = Field(default=None, description="what it does")
    on: str | None = Field(default=None, description="the machine to type it on, by its record's name, its paths "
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
