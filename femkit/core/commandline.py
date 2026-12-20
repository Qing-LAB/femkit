"""The one mapping between a request's fields and a command's arguments (api.md § 4.1), and the
command line's own declaration (api.md §§ 4.2, 4.4).

The command line builds its parameters by it, and an `Action` (core/actions.py) is written as the
command a person types by it — so a next step, wherever it is made, is the command the adapter
would accept. What the command line says of its own — its own options, the question that asks
consent, its headings and the lines its progress writes — is data, `femkit/data/commandline.toml`,
read by its model, `CommandLine`, from the checkout once, when first asked (`declared`): where no
context is handed, a result's text and a plan's read it too.
"""

from __future__ import annotations

import functools
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Literal, Mapping

from pydantic import BaseModel, Field
from pydantic.fields import FieldInfo

from femkit.core import paths
from femkit.core.schema import Model, alternatives, closed, field_extras, items_of, load_toml, templated
from femkit.core.sentence import Sentence, one_of, say, word

#: A request field's annotation that makes it a positional argument (api.md § 4.1).
ARGUMENT = {"cli": "argument"}
#: A request field's annotation that makes it a positional argument whose words are taken as typed,
#: one that begins with `-` among them — `config set`'s value (api.md § 4.1).
WORDS = {"cli": "words"}
#: The command line's declaration, in `femkit/data/`.
FILE = "commandline.toml"
#: The command a person types, as `env bootstrap` writes it and links it (envs.md § 8.3): every printed
#: command starts with it (api.md § 4.4).
COMMAND = "femkit"

#: How an option of the command line's own is spelt: `--name`, or one letter, `-y`.
FLAG = r"--[a-z][a-z-]*|-[a-z]"


class OwnOption(Model):
    """One of the command line's own options (api.md § 4.2)."""

    flags: list[str] = Field(min_length=1, description="its spellings, the first what a refusal and a next step write")
    help: str = Field(description="its help, one sentence")
    changing: bool = Field(default=False, description="whether only a changing command has it")
    files: bool = Field(default=False, description="whether only a command whose outcome is a file has it")
    takes: str | None = Field(default=None, description="what a value it takes is written as, `FILE`; none: a flag, "
                                                        "which takes none")
    unasked: bool = Field(default=False, description="whether it lets a changing command go on without a terminal "
                                                     "to ask on")

    def on(self, changes: bool, files: bool) -> bool:
        """Whether the command of an operation that ``changes``, whose outcome is a file where
        ``files``, has it."""
        return (changes or not self.changing) and (files or not self.files)


class OwnOptions(Model):
    """The command line's own options, each by the name its callback is handed it by."""

    json_output: OwnOption = Field(description="the option that prints one JSON document on stdout")
    dry_run: OwnOption = Field(description="the option that prints the plan and stops")
    yes: OwnOption = Field(description="the option that gives consent in advance")
    to_file: OwnOption = Field(description="the option naming the file an outcome is written into")


#: A sentence of the command line's own with no value in it.
Said = templated()


class CommandWords(Model):
    """What the command line writes of its own (api.md § 4.4), each a sentence or a template of the
    core's grammar (core.md § 2.1), the values it is filled with named in its type (`templated`)
    and in its description, any other refused when it loads."""

    proceed: Said = Field(description="the question that asks consent to a plan, on a terminal")
    declined: Said = Field(description="what a declined consent says")
    no_terminal: Said = Field(description="why a changing command with no terminal to ask on is refused")
    arguments: Said = Field(description="the heading of a command's arguments in its help")
    plan: templated("steps") = Field(description="a plan's first line: `{steps}`, how many")
    nothing: Said = Field(description="the first line of a plan with no step")
    logs: templated("steps", "folder") = Field(description="an operation's first line of progress: `{steps}`, how "
                                                           "many, and `{folder}`, where its logs are")
    done: templated("took") = Field(description="a step that ended done: `{took}`, how long it took")
    ended: templated("outcome", "took") = Field(description="a step that did not end done: `{outcome}` and `{took}`")
    log: templated("path") = Field(description="where a log is: `{path}`")
    wrote: templated("name", "path") = Field(description="an outcome's file written: `{name}` and `{path}`")
    refused: templated("reason") = Field(description="a refusal's first line: `{reason}`")
    instead: Said = Field(description="the sentence of a refusal's next steps")
    next: templated("sentence") = Field(description="the heading of next steps: `{sentence}`, what they are for")
    right: templated("value") = Field(description="a finding's one value that would be right: `{value}`")
    choices: templated("values") = Field(description="a finding's values that would be right: `{values}`")
    more: templated("count") = Field(description="how many more of them a long list of them holds, after those it "
                                                 "names: `{count}`")
    lines: Said = Field(description="how a list is answered at a question")
    none: Said = Field(description="the answer that states a list empty, at the question of a list a flag states "
                                   "empty")
    empty: templated("none", "says") = Field(description="how that list is answered empty: `{none}`, the answer, "
                                                         "and `{says}`, what an empty list says")
    no_answer: Said = Field(description="how a question is left unanswered")
    not_text: templated("answer") = Field(description="an answer holding what is not text: `{answer}`")
    again: Said = Field(description="what follows an answer refused")
    to_missing: templated("option", "help") = Field(description="a missing destination: `{option}` and its "
                                                                 "`{help}`")
    to_exists: templated("file") = Field(description="a destination already there: `{file}`")
    another: Said = Field(description="the note of the step that gives another destination")
    to_inside: templated("file", "folder", "outside") = Field(
        description="a destination inside what the file is made from: `{file}`, `{folder}` and `{outside}`")
    outside: Said = Field(description="the note of the step that gives a place outside")
    unwritten: templated("reason", "file") = Field(description="a file not written, its plan stale: `{reason}` and "
                                                               "`{file}`")
    plan_again: Said = Field(description="the note of the step that plans it again")
    at_line: templated("line") = Field(description="where in its file a finding is, after the file: `{line}`, its "
                                                   "line")
    status: templated("folder", "shows", "state", "describe") = Field(
        description="a folder's state, `job status`'s first line: the `{folder}`, its card's word `{shows}`, its "
                    "state `{state}` beside it, and `{describe}`, the state in words")
    fact: templated("label", "value") = Field(description="a fact of the node heading a graph, on the line above its "
                                                          "tables: its `{label}` and its `{value}`")


class Marks(Model):
    """The mark a finding's line opens with on the command line, by its severity (api.md § 4.4)."""

    error: str = Field(min_length=1, description="an error's mark")
    warning: str = Field(min_length=1, description="a warning's mark")
    info: str = Field(min_length=1, description="an information's mark")


class Severities(Model):
    """The word a finding's severity is said by, on both surfaces (docs/README.md § 3.2, T4): `project
    check`'s first line counts the findings by it, and the page's declaration is served with it (web.md
    § 8.1)."""

    error: str = Field(min_length=1, description="an error's word")
    warning: str = Field(min_length=1, description="a warning's word")
    info: str = Field(min_length=1, description="an information's word")


class ThemeProse(Model):
    """The prose at the head of each theme template `config init` writes (config.md § 3.3): each a
    template of the core's grammar, `{kept}`, `{back}` and `{shows}` the sentences both say, written
    once."""

    theme: templated("kept", "back", "shows") = Field(description="the head of `theme.toml.default`, femkit's "
                                                                  "theme to copy")
    preset: templated("kept", "back", "shows") = Field(description="the head of `theme-colorblind.toml.default`, "
                                                                   "the colour-blind preset to copy")
    kept: Said = Field(description="that femkit never reads the file and writes it again")
    back: Said = Field(description="how to go back to femkit's theme")
    shows: templated("manual") = Field(description="the command that shows what the person's theme changes: "
                                                   "`{manual}`, its chapter")


class CommandLine(Model):
    """`femkit/data/commandline.toml`: the command line's own declaration (api.md §§ 4.2, 4.4)."""

    schema_: Literal[1] = Field(alias="schema", description="this file's shape; raised when it changes")
    options: OwnOptions = Field(description="the command line's own options, each by the name its callback is handed it "
                                         "by")
    words: CommandWords = Field(description="what it writes of its own")
    marks: Marks = Field(description="the mark each finding's line opens with, by its severity")
    severities: Severities = Field(description="the word each severity is said by, on the command line and the page "
                                               "alike")
    templates: ThemeProse = Field(description="the prose at the head of each theme template `config init` writes")


def load(root: Path) -> CommandLine:
    """The command line's declaration in the folder of definitions ``root``, by its model, through the
    one TOML reader (core.md § 2): what `declared` reads, and the catalogue for `schema check`."""
    return load_toml(root / FILE, CommandLine)


@functools.cache
def declared() -> CommandLine:
    """The command line's declaration, read from the checkout's definitions once, when first asked
    (api.md § 4): what every text of the command line's own is read from."""
    return load(paths.definitions())


def unwrap(annotation: Any) -> tuple[Any, bool]:
    """(the type of one value, whether it takes several): a list's items, else the one
    alternative there is, else the annotation as it is."""
    items = items_of(annotation)
    if items is not None:
        return unwrap(items)[0], True
    options = alternatives(annotation)
    return (options[0] if len(options) == 1 else annotation), False


@dataclass(frozen=True)
class Spelling:
    """How one request field is written on the command line."""

    kind: Literal["argument", "flag", "option"]
    flag: str                     # `--name`; unused for an argument
    many: bool                    # an argument taking several values, or an option that repeats
    element: Any                  # the type of one value
    dashes: bool = False          # an argument whose words may begin with `-`, taken as typed (`WORDS`)


def spelling(name: str, field: FieldInfo) -> Spelling:
    """The table of api.md § 4.1: an argument where the field says so — one whose words may begin
    with `-` where it says `words` — a flag for a boolean, an option otherwise; underscores become
    dashes, unless the field spells its option itself (`{"cli": "--from"}`), where its name cannot
    be the word."""
    element, many = unwrap(field.annotation)
    cli = field_extras(field).get("cli")
    flag = cli if isinstance(cli, str) and cli.startswith("--") else "--" + name.replace("_", "-")
    if cli in (ARGUMENT["cli"], WORDS["cli"]):
        return Spelling("argument", flag, many, element, dashes=cli == WORDS["cli"])
    if element is bool:
        return Spelling("flag", flag, False, element)
    return Spelling("option", flag, many, element)


def spelt(name: str, field: FieldInfo) -> str:
    """A request field as a person types it (api.md § 4.1): an argument by its name in capitals,
    `STUDY`, `NAMES...`; a flag as itself; an option with its value — its choices, each as the shell
    takes it, `--activation 'source activate'|…`, or its name in
    capitals, `--as NAME` — and `...` after an option given once for each value, `--mpi MPI...`:
    what a refusal of a request names it by, on every surface."""
    s = spelling(name, field)
    if s.kind == "argument":
        return name.upper() + ("..." if s.many else "")
    if s.kind == "flag":
        return s.flag
    return f"{s.flag} {'|'.join(word(c) for c in closed(s.element)) or name.upper()}{'...' if s.many else ''}"


def _named(model: type[BaseModel], name: str) -> str:
    """A field of ``model`` as a refusal of two fields names it: an argument by its name in
    capitals, `NAMES...`, a flag or an option by its flag alone, `--port`."""
    field = model.model_fields[name]
    return spelt(name, field) if spelling(name, field).kind == "argument" else spelling(name, field).flag


def contradicting(model: type[BaseModel], first: str, second: str) -> Sentence:
    """What a request refused for two of ``model``'s fields given together says, on every surface
    (core.md § 9): each as the person gave it (`_named`), set apart, and no next step, as the person
    keeps one of them (`operations.paired`)."""
    return say("{first} and {second} contradict each other: give one", first=_named(model, first),
               second=_named(model, second))


def neither(model: type[BaseModel], fields: Iterable[str]) -> Sentence:
    """What a request refused for giving none of ``model``'s ``fields``, of which it takes exactly
    one (`either`), says, on every surface (core.md § 9): each as a person types it, with its value
    (`spelt`), set apart item by item as choices are; its next steps, the request again with each,
    are `operations.paired`'s."""
    return say("{fields} is missing: give one", fields=one_of(spelt(name, model.model_fields[name]) for name in fields))


def as_words(value: Any) -> list[str]:
    """A field's value as the words a command line gives it: a word for each item of a list, one
    for any other value."""
    return [str(v) for v in value] if isinstance(value, (list, tuple)) else [str(value)]


def verb_words(operation: str) -> list[str]:
    """An operation's words after `femkit`, its group's and its verb's: `study.prep` → `study prep`
    (api.md § 4)."""
    return operation.split(".")


def words(operation: str, request: type[BaseModel], values: Mapping[str, Any],
          fills: Mapping[str, str] = {}) -> list[str]:
    """The command for ``operation`` with ``values``, as its words after `femkit`: the
    verb, each argument, each flag and option a value differs from its default for, and each
    value still to fill as its placeholder (``fills``: field → what stands in its place)."""
    out = verb_words(operation)
    for name, field in request.model_fields.items():
        s = spelling(name, field)
        if name in fills:
            given = [fills[name]]
        else:
            value = values.get(name, field.default)
            if value is None or value is False or value == field.default:
                continue
            given = as_words(value)
        if s.kind == "argument":
            out += given
        elif s.kind == "flag":
            out.append(s.flag)
        else:
            for v in given:
                out += [s.flag, v]
    return out


def typed(args: list[str]) -> str:
    """A femkit command as a person types it: `femkit ARGS`, each word quoted only when it
    needs it — the command the declaration names, the one `env bootstrap` links (envs.md § 8.3)."""
    return " ".join([COMMAND, *(word(a) for a in args)])


def metavar(name: str, field: FieldInfo) -> str:
    """What an option's value is written as in its help — as a refusal writes it (`spelt`): its
    closed list's choices, or its field's name in capitals, `--from SOURCE` (api.md § 4.1)."""
    return spelt(name, field).split(" ", 1)[1]

