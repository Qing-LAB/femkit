"""The state-machine primitive (core.md § 7, framework.md § 3).

A machine is one closed table: an enumeration of states, an ordered list of
observation rules whose last is ``otherwise`` (so no observation falls
through), and the actions each state allows. State is computed from facts
every time it is asked; it is never stored.

A machine is declared as data, `femkit/data/states/<machine>.toml` (its schema `StateTable`):
its states, its rules as conditions over named facts, its actions — and, for a subject the page
draws as a block, each state's word (`[shows]`); its own tasks, each with its sentence: what its
code does to the subject, said in a plan and an outcome, never a next step — and, optionally, its
guard, a condition over the machine's facts where it is done (`[tasks]`); a machine past another
ends its rules there (`past`): where none holds, the subject is in that machine's state, with that
machine's actions and words; what its own code does in each state — its own, and every state of the
tables down its `past` chain, every one named, none named by two of them — is the list of its own
tasks its table gives that very state, each done where its guard holds, an empty list where it does
none (`[does]`); a state whose next steps are another subject's, by the name the binding hands that
subject, in place of its own actions (`[next_from.<state>]`); and a state's own words for what it does
not allow — its refusal's code and sentence, and the actions it answers where it names them
(`[refuses.<state>]`).
Code gives it only what code must: each named predicate over the facts its domain's one function
gathers, the values a request takes from the subject, read from those facts — and, for a field a
row asks of the person, the names it may take for the subject where they are narrower than its
declaration, read from them too — the states, actions
and tasks its code reads by name, whether its subject is drawn, the facts it hands the machine it
is past, and each other subject it hands by name (`Binding`); `load` reads the file and binds it,
the one loader; every machine femkit has is declared so (`femkit/data/states/`).
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Generic, Iterable, Literal, Mapping, Sequence, TypeVar

from pydantic import Field, ValidationInfo, model_validator

from femkit.core import actions, issues, view
from femkit.core.errors import Busy, Refused
from femkit.core.schema import DefinitionError, Model, key_path, load_toml, matching, parsed, refuse, render
from femkit.core.sentence import Sentence, say, say_from

F = TypeVar("F")
S = TypeVar("S", bound=Enum)


@dataclass(frozen=True)
class Rule(Generic[F, S]):
    """``when`` is None for the closing ``otherwise`` rule; ``tree``, its condition as read, and
    ``reads``, the facts it names, in order — none for the ``otherwise``."""

    describe: str
    state: S
    when: Callable[[F], bool] | None = None
    tree: ast.AST | None = None
    reads: tuple[str, ...] = ()


def _nothing(facts: Any) -> dict[str, Any]:
    return {}


@dataclass(frozen=True)
class Allowed:
    """What a state allows: the operation that does it, by its name — its verb looked up only as its
    next step is built, among those femkit's start handed (`actions.verb`) — and its request's values,
    read from the facts of the subject the machine describes; or a shell line that is no operation;
    or neither — the request allowed, nothing asked of a person, never a next step — save where its
    operation is its subject's own (`subject`), which that subject's code offers in its place
    (core.md § 7)."""

    describe: str
    operation: str | None = None
    values: Callable[[Any], dict[str, Any]] = _nothing
    shell: str | None = None
    subject: bool = False      # naming neither: its steps are its subject's own — the line a job ends with
    fills: tuple[str, ...] = ()   # the fields of its request it asks of the person before it runs
    # for a field it fills, the names it may take for the subject, read from its facts (`Binding.choices`)
    choices: Mapping[str, Callable[[Any], Sequence[str] | None]] = field(default_factory=dict)
    given: Callable[[Any], dict[str, Any]] = _nothing   # each value the subject gives, which a shell line names

    def next(self, facts: Any) -> actions.Action | None:
        """The next step it is for the subject of ``facts``, as every surface shows one — a shell line
        with each value it names the subject's; none where it names neither an operation nor a shell
        line — one whose operation is its subject's is that subject's code to offer — or where the
        subject leaves unset a value its operation's request requires — a key it leaves unset is left
        out (core.md § 7), and such a step is none the subject can take. Each value it asks is its
        field's whole fill, its choices the names the subject's facts give where the binding narrows
        them (`Binding.choices`) — no step where they give none, there being nothing to choose."""
        if self.shell is not None:
            return actions.shell(render(self.shell, {k: str(v) for k, v in self.given(facts).items()}))
        if self.operation is None:
            return None
        verb = actions.verb(self.operation)
        if verb is None:
            raise KeyError(f"no operation is named {self.operation!r}: `schema check` refuses its table")
        values = self.values(facts)
        if any(f.is_required() and n not in values and n not in self.fills
               for n, f in verb.request.model_fields.items()):
            return None
        narrowed = {f: self.choices[f](facts) for f in self.fills if f in self.choices}
        if any(held is not None and not held for held in narrowed.values()):
            return None                     # a value it asks its subject gives no choice of: nothing to choose
        fills = [actions.Fill.of(verb.request, f, choices=narrowed.get(f)) for f in self.fills]
        return actions.command(verb, label=self.describe, fills=fills, **values)


@dataclass(frozen=True)
class Refusing:
    """A state's own words for what it does not allow, as its table gives them (`[refuses.<state>]`):
    its code, its sentence, its kind, what it is about, where not the subject's name, and the actions
    it answers, where it names them — none: every one."""

    code: str
    describe: str
    kind: str = "refused"
    subject: str | None = None
    answers: tuple[str, ...] | None = None

    def says_to(self, action: str | None) -> bool:
        """Whether it is what its state says to ``action``, by its name — none: what its code does not
        do there: a row naming its actions, to those alone; any other, to every one (core.md § 7)."""
        return self.answers is None or action in self.answers


@dataclass(frozen=True)
class Machine(Generic[F, S]):
    """One machine: its own states, its rules, the actions and the word of each own state — and,
    where it is past another, that machine and the facts it is handed: a state past the
    machine's own is that machine's member, its actions, its next steps and its word read from
    that machine (core.md § 7)."""

    name: str
    states: type[S]
    rules: tuple[Rule[F, S], ...]
    actions: Mapping[S, Mapping[str, Allowed]] = field(default_factory=dict)
    shows: Mapping[S, str] = field(default_factory=dict)
    past: "Machine | None" = None
    hands: Callable[[F], Any] | None = None
    done: Mapping[str, tuple[str, ...]] = field(default_factory=dict)   # each state, its own or down `past`, by
                                                                        # its name: the own tasks done in it
    tasks: Mapping[str, str] = field(default_factory=dict)    # its own tasks, each with its sentence
    guards: Mapping[str, Callable[[F], bool]] = field(default_factory=dict)   # a task's guard, where it has one
    next_from: Mapping[S, str] = field(default_factory=dict)  # a state whose next steps are another subject's: its name
    subjects: Mapping[str, Callable[[F], Any]] = field(default_factory=dict)   # each other subject, by its name
    refuses: Mapping[S, "Refusing"] = field(default_factory=dict)   # a state's own refusal, said from the facts
    label: str | None = None          # what a person calls its subject, beside other kinds' (`label`)
    heading: str | None = None        # the heading its subjects' next steps stand under (`heading`)
    says: Callable[[str, Any], Sentence] = lambda text, facts: say(text)   # a sentence of its table, each
                                                                            # placeholder the value the subject
                                                                            # gives, formed by its type
    filled: Callable[[str, Any], str] = lambda text, facts: text  # a text of its table that is no sentence, each
                                                                  # placeholder the value's text: what it is about
    anew: frozenset[str] = frozenset()   # its own tasks that make the subject anew (`[tasks]`'s `anew`)
    predicates: Mapping[str, Callable[[F], bool]] = field(default_factory=dict)   # each fact a condition names

    def __post_init__(self) -> None:
        if self.past is None and (not self.rules or self.rules[-1].when is not None):
            raise ValueError(f"{self.name}: the last observation rule must be `otherwise`")
        if self.past is not None and (self.hands is None or any(r.when is None for r in self.rules)):
            raise ValueError(f"{self.name}: a machine past another has no `otherwise`, and hands it its facts")
        if any(r.when is None for r in self.rules[:-1]):
            raise ValueError(f"{self.name}: only the last observation rule may be `otherwise`")
        foreign = [r.describe for r in self.rules if r.state not in set(self.states)]
        if foreign:
            raise ValueError(f"{self.name}: rules produce states outside {self.states.__name__}: {foreign}")
        unreachable = set(self.states) - {r.state for r in self.rules}
        if unreachable:
            raise ValueError(f"{self.name}: no rule observes {sorted(s.value for s in unreachable)}")
        missing = set(self.states) - set(self.actions)
        if missing:
            raise ValueError(f"{self.name}: no action row for {sorted(s.value for s in missing)}")

    def own(self, state: Enum) -> bool:
        """Whether ``state`` is one of this machine's own, not one of the machine it is past."""
        return isinstance(state, self.states)

    def observe(self, facts: F) -> Enum:
        for rule in self.rules:
            if rule.when is None or rule.when(facts):
                return rule.state
        if self.past is None:
            raise AssertionError("unreachable: the last rule is otherwise")
        return self.past.observe(self.hands(facts))

    def named(self, facts: F) -> dict[str, bool]:
        """The facts its own rules read, each by its name, as ``facts`` give them: what a record of
        another subject keeps of this one, never its state's name (core.md § 7)."""
        return {n: bool(self.predicates[n](facts)) for rule in self.rules for n in rule.reads}

    def observe_named(self, named: Mapping[str, bool]) -> Enum | None:
        """Its state observed from facts already named (`named`), as a record keeps them: the first
        of its own rules that holds over them; none where they lack a fact a rule reads, or for a
        machine past another, whose own facts a record does not keep (core.md § 7)."""
        if self.past is not None or any(n not in named for rule in self.rules for n in rule.reads):
            return None
        by_name = {n: (lambda held, n=n: held[n]) for n in named}
        return next(rule.state for rule in self.rules if rule.tree is None or _holds(rule.tree, named, by_name))

    def allowed(self, state: Enum) -> Mapping[str, Allowed]:
        return self.actions[state] if self.own(state) else self.past.allowed(state)

    def said(self, task: str, facts: F) -> Sentence:
        """The sentence of its own task ``task`` for the subject of ``facts`` (`[tasks]`): each
        placeholder in it the value the subject gives, formed by its type (core.md §§ 7, 12)."""
        return self.says(self.tasks[task], facts)

    def does(self, state: Enum, facts: F) -> tuple[str, ...]:
        """What this machine's code does to the subject of ``facts`` in ``state`` — its own, or one
        down its `past` chain (`[does]`, core.md § 7): the list of its own tasks its table gives that
        very state, each kept where its guard holds over ``facts``, the machine's own."""
        return tuple(t for t in self.done.get(state.value, ()) if t not in self.guards or self.guards[t](facts))

    def makes_anew(self, state: Enum, facts: F) -> bool:
        """Whether a task its code does to the subject of ``facts`` in ``state`` (`does`) makes the
        subject anew (`[tasks]`'s `anew`): nothing it held before is there after."""
        return any(t in self.anew for t in self.does(state, facts))

    def idle(self, state: Enum) -> bool:
        """Whether its table gives ``state`` an empty list: its code does nothing there, and refuses,
        naming the state (core.md § 7) — never a state whose tasks are all guarded off, where it does
        nothing and goes on."""
        return not self.done.get(state.value)

    def word(self, state: Enum) -> str | None:
        """The state's block word (web.md § 7.6); None for a machine whose subject is not drawn."""
        return self.shows.get(state) if self.own(state) else self.past.word(state)

    def next(self, state: Enum, facts: F, *only: str) -> tuple[actions.Action, ...]:
        """What the state allows the subject of ``facts``, each step once, in table order — for a
        state whose next steps are another subject's (`[next_from.<state>]`), that subject's, as
        this machine observes the facts the binding hands by its name — its own, where the binding
        hands no such subject for these facts; given ``only``, the steps of
        the actions it names alone, by their names in the table, where the state allows them: the
        one way an operation's outcome gives a step of its subject's (api.md § 2.3)."""
        if not self.own(state):
            return self.past.next(state, self.hands(facts), *only)
        if state in self.next_from and (other := self.subjects[self.next_from[state]](facts)) is not None:
            return self.next(self.observe(other), other, *only)
        steps = (a.next(facts) for name, a in self.actions[state].items() if not only or name in only)
        return tuple({s.command: s for s in steps if s is not None}.values())

    def refusal(self, state: Enum, facts: F, name: str, action: str | None = None,
                label: str | Sentence | None = None) -> Refused:
        """What ``state`` says to what it does not allow the subject of ``facts``, named ``name``: its
        table's own words, `[refuses.<state>]` — the table's whose state it is, down the `past` chain —
        where that row answers ``action`` (`Refusing.says_to`), or `not-allowed`, naming the state and
        ``action``, ``label`` how it names the subject where its name is not that; its next steps the
        state's (core.md § 7)."""
        if not self.own(state):
            return self.past.refusal(state, self.hands(facts), name, action, label)
        steps = self.next(state, facts)
        if state in self.refuses and self.refuses[state].says_to(action):
            row = self.refuses[state]
            about = self.filled(row.subject, facts) if row.subject is not None else name
            return (Busy if row.kind == "busy" else Refused)(self.says(row.describe, facts), steps, code=row.code,
                                                             subject=about)
        doing = say("{action} is not allowed", action=action) if action is not None else say("nothing is done to it")
        return Refused(say("{name} is {state}: {doing}", name=label or name, state=state.value, doing=doing), steps,
                       code="not-allowed", subject=name)

    def require(self, state: Enum, action: str, facts: F, name: str, label: str | Sentence | None = None) -> Allowed:
        """The action, or refused with the state's refusal (`refusal`)."""
        allowed = self.allowed(state)
        if action not in allowed:
            raise self.refusal(state, facts, name, action, label)
        return allowed[action]

    def seen(self, address: str, facts: F, offered: bool = True) -> "Seen[F]":
        """The subject of ``facts`` at ``address`` as a view shows it (`Seen`): its state, the state's
        word and its next steps — none where they are not ``offered`` — with the facts it was
        observed from (core.md § 7)."""
        state = self.observe(facts)
        return Seen(address=address, state=state, word=self.word(state),
                    next=self.next(state, facts) if offered else (), facts=facts)


@dataclass(frozen=True)
class Seen(Generic[F]):
    """One subject as a view shows it, by its address (core.md § 7): its state, the member observed;
    the state's block word, for a subject drawn as a block; its next steps, as its table gives them;
    and the facts it was observed from, which code alone reads. The opened project shows each part
    so, the opened run folder each stage and each job (api.md § 2.4)."""

    address: str
    state: Enum
    word: view.Shows | None
    next: tuple[actions.Action, ...]
    facts: F


# ------------------------------------------------------------------ a machine declared as data

OTHERWISE = "otherwise"   # the last rule's condition, and only its
NAME = re.compile(r"[a-z][a-z0-9_]*")
GRAMMAR = "names of facts joined by `and`, `or`, `not` and parentheses"


def condition_names(text: str) -> list[str]:
    """The fact names a condition uses, in order; a ValueError for a text outside the grammar —
    names joined by `and`, `or`, `not` and parentheses — read by the standard library's parser."""
    try:
        tree = ast.parse(text, mode="eval").body
    except SyntaxError:
        raise ValueError(say("{text} is no condition: {grammar}", text=text, grammar=Sentence.plain(GRAMMAR))) from None
    names: list[str] = []

    def walk(node: ast.AST) -> None:
        if isinstance(node, ast.BoolOp):
            for value in node.values:
                walk(value)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            walk(node.operand)
        elif isinstance(node, ast.Name) and NAME.fullmatch(node.id):
            names.append(node.id)
        else:
            raise ValueError(say("{text} holds {node}, which is outside the grammar: {grammar}", text=text,
                                 node=ast.unparse(node), grammar=Sentence.plain(GRAMMAR)))

    walk(tree)
    return names


def _holds(node: ast.AST, facts: Any, predicates: Mapping[str, Callable[[Any], bool]]) -> bool:
    if isinstance(node, ast.BoolOp):
        test = all if isinstance(node.op, ast.And) else any
        return test(_holds(v, facts, predicates) for v in node.values)
    if isinstance(node, ast.UnaryOp):
        return not _holds(node.operand, facts, predicates)
    return bool(predicates[node.id](facts))


class RuleRow(Model):
    """One observation rule: the state it gives, and when."""

    state: str = Field(description="the state it gives, one of `states`")
    when: str = Field(description=f"the condition on the machine's named facts that gives it — {GRAMMAR}; "
                                  f"`{OTHERWISE}` for the last rule, and only for it")


class ActionRow(Model):
    """One action a state allows: an operation with its request, a shell line, or neither — nothing
    asked of a person, or, where it says so, its subject's own operation."""

    describe: str = Field(description="what a person reads on it")
    operation: str | None = Field(default=None, description="the registered operation it runs, by its name, "
                                                            "`env.install`")
    request: dict[str, Any] = Field(default_factory=dict, description="the operation's request values; a text that "
                                    "is one placeholder alone, `{name}`, is the value the subject gives it, and a key "
                                    "whose value the subject leaves unset is left out")
    shell: str | None = Field(default=None, description="a line a person types, for what is no operation; each "
                              "placeholder in it, `{name}`, is the value the subject gives")
    subject: bool = Field(default=False, description="with neither an operation nor a shell line: its operation is "
                                                     "its subject's own, which that subject's code offers — the line a "
                                                     "job ends with, read from its request; otherwise the request "
                                                     "is allowed, asks nothing of a person and is never a next step")
    fills: list[str] = Field(default_factory=list, description="with an operation: the fields of its request it asks "
                             "of the person before it runs, each its field's whole fill — one the request does not "
                             "require left unset at will")

    @model_validator(mode="after")
    def _one(self) -> "ActionRow":
        if self.operation is not None and self.shell is not None:
            raise ValueError("an action runs an operation or is a shell line, not both")
        if self.request and self.operation is None:
            raise ValueError("a request goes with the operation it fills")
        if self.subject and (self.operation is not None or self.shell is not None):
            raise ValueError("an action whose operation is its subject's own names no operation or shell line of its "
                             "own")
        if self.fills and self.operation is None:
            raise ValueError("the values an action asks go with the operation it fills")
        return self

    def placeholders(self) -> list[tuple[tuple, str]]:
        """Each placeholder in its request, with its location: a text that is a placeholder
        alone; a ValueError for a text that holds one beside other text."""
        found: list[tuple[tuple, str]] = []

        def walk(value: Any, at: tuple) -> None:
            if isinstance(value, dict):
                for k, v in value.items():
                    walk(v, (*at, k))
            elif isinstance(value, list):
                for i, v in enumerate(value):
                    walk(v, (*at, i))
            elif isinstance(value, str) and (held := parsed(value)):
                whole = held[0]
                if len(held) > 1 or whole.span != (0, len(value)) or whole.optional or whole.argument is not None:
                    raise ValueError(say("{value}: a request value is one placeholder alone, {name}, or holds none",
                                         value=value, name="{name}"))
                found.append((at, whole.name))

        walk(self.request, ("request",))
        found += [(("shell",), held.name) for held in parsed(self.shell or "")]
        return found


class TaskRow(Model):
    """One of a machine's own tasks: what its code does to the subject, and where."""

    describe: str = Field(description="its sentence, said in a plan and an outcome; each placeholder in it, "
                                      "`{name}`, is the value the subject gives")
    when: str | None = Field(default=None, description=f"its guard, the condition on the machine's named facts where "
                                                       f"it is done — {GRAMMAR}; none: wherever its state lists it")
    anew: bool = Field(default=False, description="it makes the subject anew: nothing the subject held before it is "
                                                  "done is there after")


class NextFrom(Model):
    """A state whose next steps are another subject's (core.md § 7, `[next_from.<state>]`)."""

    subject: str = Field(description="the subject whose next steps they are, by the name the machine's binding hands "
                                     "it — a waiting stage's: the stage it waits on")


class RefusalRow(Model):
    """A state's own words for what it does not allow (core.md § 7, `[refuses.<state>]`)."""

    code: str = matching(issues.CODE, description="the refusal's code, kebab-case: what tests and programs match on")
    describe: str = Field(description="its sentence; each placeholder in it, `{name}`, is the value the subject gives")
    kind: Literal["refused", "busy"] = Field(default="refused", description="the refusal's kind: `refused`, the "
                                             "state does not allow it; `busy`, another process holds the "
                                             "subject's lock", json_schema_extra={"doc": "core.md § 9"})
    subject: str | None = Field(default=None, description="what it is about, as one placeholder alone, `{name}`, a "
                                                         "value the subject gives; none: the subject's own name")
    answers: list[str] | None = Field(default=None, min_length=1,
                                      description="the actions it answers, by name; any other is refused "
                                                  "`not-allowed`. None: every action",
                                      json_schema_extra={"doc": "core.md § 7"})


class StateTable(Model):
    """`femkit/data/states/<machine>.toml`: one state machine, a closed table (core.md § 7). Its
    validation context may hold `predicates`, the fact names its domain gives, `values`, the
    names a request may take from the subject, `reads`, the states its domain's code reads by
    name — of its own, or of the machine it is past — `acts`, the actions its code reads by name,
    `tasks`, the tasks its code does by name, `drawn`, whether the page draws its subject as a
    block, `subjects`, the other subjects its binding hands by name, and `operations`, each
    registered operation's request model by its name — `schema check`'s alone: each, when given,
    is checked."""

    label: str | None = Field(default=None, description="what a person calls its subject where a report lists it "
                                                       "beside subjects of other kinds — doctor's row, a finding's "
                                                       "label")
    heading: str | None = Field(default=None, description="the heading the next steps its subjects' states allow "
                                                         "stand under, where a report lists them together")
    past: str | None = Field(default=None, description="another machine, by its file's stem: where none of the rules "
                                                       "holds, the subject is in that machine's state, observed over "
                                                       "the facts its domain's code hands it, with that machine's "
                                                       "actions and words; none: the last rule is the otherwise")
    states: dict[str, str] = Field(min_length=1, description="each state, in order, with the sentence saying when "
                                                             "it is observed")
    rules: list[RuleRow] = Field(min_length=1, description="the observation rules, in order: the first that holds "
                                                           "gives the state; the last is the otherwise, unless the "
                                                           "machine is past another")
    shows: dict[str, view.Shows] | None = Field(default=None, description="for a machine whose subject the page draws "
                                                "as a block, each state's block word; none for any other",
                                                json_schema_extra={"doc": "web.md § 7.6"})
    actions: dict[str, dict[str, ActionRow]] = Field(description="for each state, each action it allows by its name; "
                                                                 "an empty table: none")
    tasks: dict[str, TaskRow] | None = Field(
        default=None, description="its own tasks, each with its sentence — what its code does to the subject, said in "
                                  "a plan and an outcome; no state's action, never a next step — and its guard")
    does: dict[str, list[str]] | None = Field(
        default=None, description="for a machine with tasks: each of its states and of the tables down its "
                                  "`past` chain, every one named, with its own tasks its code does there — an empty "
                                  "list where it does none, and its code refuses, naming the state")
    next_from: dict[str, NextFrom] | None = Field(
        default=None, description="each state whose next steps are another subject's, by the name the binding hands "
                                  "it, in place of its own actions")
    refuses: dict[str, RefusalRow] | None = Field(
        default=None, description="a state's own words for what it does not allow: its refusal's code and sentence, "
                                  "its next steps the state's; a state with none refuses with `not-allowed`")

    @model_validator(mode="after")
    def _closed_and_total(self, info: ValidationInfo) -> "StateTable":
        context = info.context or {}
        problems: list[tuple[tuple, Sentence]] = []
        problems += [(("states", s), say("{state} is no state's name: lowercase letters, digits and {mark}", state=s,
                                         mark="_"))
                     for s in self.states if not NAME.fullmatch(s)]
        if self.past is None:
            problems += [(("states",), say("femkit's code reads the state {state}, which this table does not declare",
                                           state=s))
                         for s in sorted(context.get("reads", ())) if s not in self.states]
        last = len(self.rules) - 1
        for i, rule in enumerate(self.rules):
            at = ("rules", i)
            if rule.state not in self.states:
                problems.append(((*at, "state"), say("{state} is none of the states", state=rule.state)))
            if rule.when == OTHERWISE:
                if self.past is not None:
                    problems.append(((*at, "when"), say("a machine past {past} has no {otherwise}: where no rule "
                                                        "holds, the subject is in {past}'s state", past=self.past,
                                                        otherwise=OTHERWISE)))
                elif i != last:
                    problems.append(((*at, "when"), say("{otherwise} is the last rule's alone", otherwise=OTHERWISE)))
                continue
            if i == last and self.past is None:
                problems.append(((*at, "when"), say("the last rule is {otherwise}, so no observation falls through — "
                                                    "or the machine is past another, {past}", otherwise=OTHERWISE,
                                                    past="past")))
            try:
                used = condition_names(rule.when)
            except ValueError as exc:
                problems.append(((*at, "when"), exc.args[0]))
                continue
            known = context.get("predicates")
            problems += [((*at, "when"), _no_fact(name, known)) for name in used if known is not None and name not in known]
        observed = {r.state for r in self.rules}
        problems += [(("states", s), say("no rule gives it")) for s in self.states if s not in observed]
        problems += [(("actions", s), say("every state has its row of actions, an empty table for none"))
                     for s in self.states if s not in self.actions]
        problems += [(("actions", s), say("{state} is none of the states", state=s))
                     for s in self.actions if s not in self.states]
        for state, row in self.actions.items():
            for name, action in row.items():
                problems += _action_problems(("actions", state, name), action, context)
        if self.does is not None and not self.tasks:
            problems.append((("does",), say("a machine with no tasks of its own does nothing in a state: {does} goes "
                                            "with {tasks}", does="[does]", tasks="[tasks]")))
        if self.tasks and self.does is None:
            problems.append((("does",), say("its code does tasks of its own: what it does in each state — its own, and "
                                            "each of the tables down its {past} chain — is named, an empty list where "
                                            "it does none", past="past")))
        declared = {name for row in self.actions.values() for name in row}
        own = set(self.tasks or {})
        problems += [(("does", state), say("{task} is none of this table's own tasks (it has {own}): what its code "
                                           "does is its own tasks, {tasks}", task=task, own=sorted(own), tasks="[tasks]"))
                     for state, done in (self.does or {}).items() for task in done if task not in own]
        if self.past is None and self.does is not None:
            problems += [(("does", state), say("{state} is none of the states", state=state)) for state in self.does
                         if state not in self.states]
            problems += [(("does",), say("{state} is not named: what is done in each state is said, an empty list "
                                         "where nothing is", state=state)) for state in self.states
                         if state not in self.does]
        for task, row in (self.tasks or {}).items():
            if row.when is None:
                continue
            try:
                used = condition_names(row.when)
            except ValueError as exc:
                problems.append((("tasks", task, "when"), exc.args[0]))
                continue
            known = context.get("predicates")
            problems += [(("tasks", task, "when"), _no_fact(name, known))
                         for name in used if known is not None and name not in known]
        subjects = context.get("subjects")
        for state, held in (self.next_from or {}).items():
            if state not in self.states:
                problems.append((("next_from", state), say("{state} is none of the states", state=state)))
            if subjects is not None and held.subject not in subjects:
                problems.append((("next_from", state, "subject"), say("{subject} is no subject this machine's code "
                                                                      "hands (it hands {subjects})",
                                                                      subject=held.subject, subjects=sorted(subjects))))
        values = context.get("values")

        def unknown(at: tuple, text: str) -> list[tuple[tuple, Sentence]]:
            return [(at, _no_value(held.name, values)) for held in parsed(text) if values is not None
                    and held.name not in values]

        for state, row in (self.refuses or {}).items():
            if state not in self.states:
                problems.append((("refuses", state), say("{state} is none of the states", state=state)))
            problems += unknown(("refuses", state, "describe"), row.describe)
            if row.subject is not None:
                held = parsed(row.subject)
                if len(held) != 1 or held[0].span != (0, len(row.subject)):
                    problems.append((("refuses", state, "subject"), say("{subject}: one placeholder alone, {name}, a "
                                                                        "value the subject gives", subject=row.subject,
                                                                        name="{name}")))
                else:
                    problems += unknown(("refuses", state, "subject"), row.subject)
        for task, row in (self.tasks or {}).items():
            problems += unknown(("tasks", task, "describe"), row.describe)
        problems += [(("actions",), say("femkit's code reads the action {action}, which no state of this table "
                                        "declares", action=a))
                     for a in sorted(context.get("acts", ())) if a not in declared]
        problems += [(("tasks",), say("femkit's code does the task {task}, which this table's {tasks} does not declare",
                                      task=t, tasks="[tasks]"))
                     for t in sorted(context.get("tasks", ())) if t not in own]
        problems += _shows_problems(self, context.get("drawn"))
        refuse("StateTable", problems)
        return self


def _no_fact(name: str, known: Iterable[str]) -> Sentence:
    """A condition naming what is no fact of its machine's domain, and the facts it names."""
    return say("{name} is no fact this machine's domain names (it names {known})", name=name, known=sorted(known))


def _no_value(name: str, values: Iterable[str]) -> Sentence:
    """A placeholder naming what is no value its subject gives, and the values it gives."""
    return say("{name} is no value the subject gives (it gives {values})", name="{%s}" % name,
               values=["{%s}" % v for v in sorted(values)])


def _shows_problems(table: StateTable, drawn: bool | None) -> list[tuple[tuple, Sentence]]:
    """The words of a table's states (core.md § 7): for a subject drawn as a block, one word of
    the vocabulary's list for every state; for one not drawn, none — each where ``drawn`` says
    which; each word's state one of the table's."""
    if drawn is False and table.shows is not None:
        return [(("shows",), say("the page draws no block of this machine's subject, so its states have no words"))]
    if drawn and table.shows is None:
        return [(("shows",), say("the page draws this machine's subject as a block: each state has its word"))]
    shows = table.shows or {}
    return [(("shows",), say("{state} has no word: each state of a subject drawn as a block has one", state=s))
            for s in table.states if drawn and s not in shows] + \
        [(("shows", s), say("{state} is none of the states", state=s)) for s in shows if s not in table.states]


def _action_problems(at: tuple, action: ActionRow, context: dict) -> list[tuple[tuple, Sentence]]:
    """An action's placeholders against the values the subject gives, and its operation and
    request against the registered operations — each when the context names them."""
    problems: list[tuple[tuple, Sentence]] = []
    try:
        held = action.placeholders()
    except ValueError as exc:
        return [((*at, "request"), exc.args[0])]
    values = context.get("values")
    problems += [((*at, *where), _no_value(name, values)) for where, name in held
                 if values is not None and name not in values]
    operations = context.get("operations")
    if operations is not None and action.operation is not None:
        request = operations.get(action.operation)
        if request is None:
            problems.append(((*at, "operation"), say("{operation} is no registered operation",
                                                     operation=action.operation)))
        else:
            problems += [((*at, "request", key), say("{operation}'s request has no field {key}",
                                                     operation=action.operation, key=key))
                         for key in action.request if key not in request.model_fields]
            problems += [((*at, "fills"), say("{operation}'s request has no field {key} to ask",
                                              operation=action.operation, key=key))
                         for key in action.fills if key not in request.model_fields]
    return problems


@dataclass(frozen=True)
class Binding(Generic[F]):
    """What code gives a machine declared as data (core.md § 7): its name — its file's stem —
    each predicate over its facts by the name a condition uses; each value a request takes from
    the subject, read from its facts; for a field a row asks of the person, the names it may take
    for the subject, read from its facts, where narrower than its declaration — a study's prep
    asking the engine of those that can solve it — None where the facts narrow nothing (`choices`);
    the states and the actions code reads by name,
    `m.states.ready`, wherever it reads them, and the tasks it does by name — a table lacking one
    is refused when it loads, never met first by the code; whether the page draws its subject as a
    block, so its table gives each state a word; for a machine past another, that machine's binding
    (`past`) and the facts it hands it (`hands`), both or neither; and each other subject it hands by
    name, whose facts a state's next steps may be read from (`[next_from.<state>]`), as this machine
    observes them. femkit's start hands every binding of femkit's down (`provide`), so `schema check`
    loads every table bound to its binding (`bindings`); a machine past another is found through its
    binding, never by its name."""

    machine: str
    predicates: Mapping[str, Callable[[F], bool]]
    values: Mapping[str, Callable[[F], Any]] = field(default_factory=dict)
    choices: Mapping[str, Callable[[F], Sequence[str] | None]] = field(default_factory=dict)
    reads: frozenset[str] = frozenset()
    acts: frozenset[str] = frozenset()
    tasks: frozenset[str] = frozenset()
    drawn: bool = False
    past: "Binding | None" = None
    hands: Callable[[F], Any] | None = None
    subjects: Mapping[str, Callable[[F], Any]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if (self.past is None) != (self.hands is None):
            raise ValueError(f"{self.machine}: a binding past another names that machine's binding and the facts it "
                             "hands it, both or neither")


#: The bindings femkit's start handed down; None before the start.
_HANDED: list[Binding] | None = None


def provide(handed: Iterable[Binding]) -> None:
    """Every binding of femkit's, handed down at femkit's start by the registry, each module of its
    ``MACHINES``' (api.md § 6): what `bindings` answers from then on."""
    global _HANDED
    _HANDED = list(handed)


def bindings() -> list[Binding]:
    """Every binding femkit's start handed down: what `schema check` loads every table bound to, one
    to one (core.md § 7). Asked before the start, a defect: never an answer from what happens to be
    imported."""
    if _HANDED is None:
        raise RuntimeError("the state machines' bindings are asked before femkit's start handed them down "
                           "(registry.operations, api.md § 6)")
    return list(_HANDED)


def _filled(template: Any, values: Mapping[str, Any]) -> Any:
    """A request's template with each placeholder replaced by its value; a key whose value is
    None is left out."""
    if isinstance(template, dict):
        filled = {k: _filled(v, values) for k, v in template.items()}
        return {k: v for k, v in filled.items() if v is not None}
    if isinstance(template, list):
        return [_filled(v, values) for v in template]
    held = parsed(template) if isinstance(template, str) else []
    if len(held) == 1 and held[0].span == (0, len(template)):
        return values[held[0].name]
    return template


def load(path: Path, binding: Binding[F], _within: tuple[str, ...] = (),
         operations: Mapping[str, type] | None = None) -> Machine[F, Enum]:
    """The machine `path` declares, bound to the predicates, values and facts ``binding`` gives:
    the one loader (core.md § 7). Refused, a `DefinitionError` at each key path, when a state is
    unreachable, the otherwise is not the last rule alone — or is there beside `past` — a state
    has no action row, a condition leaves the grammar or names a fact the binding does not, a
    request names a value the subject does not give, an action — given ``operations``, each
    registered operation's request by its name, as `schema check` gives them — names an operation
    none of them is or a field its request lacks, a state, an action or a task the binding's code
    reads is not declared, a subject drawn as a block lacks a state's word or one not drawn has words, a
    task's guard leaves the grammar or names a fact the binding does not, `[does]` names other than
    every state of its own and of the tables down its `past` chain — or the chain holds a state's
    name twice — or a task its `[tasks]` lacks, `[next_from]` names a state it lacks, one with
    actions of its own or a subject the binding hands none by, `[refuses]` names a state it lacks, a
    code that is no kebab-case, a value the subject does not give or an action it answers that neither
    it nor a table down its `past` chain declares, or the machine it is past — its
    file beside this one — is none the binding's `past` names, does not load bound to that binding,
    is past this one, or is handed no facts. No verb is looked up here: an action's, only as its
    next step is built (`Allowed.next`)."""
    table = load_toml(path, StateTable, {"predicates": frozenset(binding.predicates),
                                         "values": frozenset(binding.values), "reads": binding.reads,
                                         "acts": binding.acts, "tasks": binding.tasks, "drawn": binding.drawn,
                                         "subjects": frozenset(binding.subjects),
                                         **({"operations": operations} if operations is not None else {})})
    past = _past(path, table, binding, _within)
    unread = sorted(set(binding.reads) - set(table.states) - (set(past.states) if past else set()))
    if past is not None and unread:   # a state the code reads: its own, or the machine's it is past
        raise DefinitionError(path, [("states", say("femkit's code reads the state {state}, which neither this table "
                                                    "nor {past}'s declares", state=s, past=table.past)) for s in unread])
    if past is not None and table.does is not None:   # every state of its own and down its `past` chain, and none else
        chain = [list(table.states), *_chain_states(past)]
        every = [state for names in chain for state in names]
        lacking = [("does", say("{state} is a state of two tables of its {past} chain: {does} cannot tell which it "
                                "names", state=state, past="past", does="[does]"))
                   for state in sorted({s for s in every if every.count(s) > 1})]
        lacking += [(key_path(("does", state)), say("{state} is no state of its own, nor of {past}'s or a table it is "
                                                    "past (they have {states})", state=state, past=table.past,
                                                    states=sorted(every)))
                    for state in table.does if state not in every]
        lacking += [("does", say("{state} is not named: what is done in each state, its own and each of {past}'s and of "
                                 "each table it is past, is said, an empty list where nothing is", state=state,
                                 past=table.past))
                    for state in sorted(set(every) - set(table.does))]
        if lacking:
            raise DefinitionError(path, lacking)
    acted = {name for row in table.actions.values() for name in row} | _chain_actions(past)
    unanswered = [(key_path(("refuses", state, "answers")),
                   say("{action} is no action of this table's states, nor of a table down its {past} chain (they "
                       "have {actions})", action=action, past="past", actions=sorted(acted)))
                  for state, row in (table.refuses or {}).items() for action in row.answers or () if action not in acted]
    if unanswered:
        raise DefinitionError(path, unanswered)
    states = Enum(binding.machine, {s: s for s in table.states}, type=str)

    def when(text: str) -> Callable[[F], bool]:
        tree = ast.parse(text, mode="eval").body
        return lambda facts: _holds(tree, facts, binding.predicates)

    def rule(row: RuleRow) -> Rule:
        if row.when == OTHERWISE:
            return Rule(table.states[row.state], states(row.state))
        return Rule(table.states[row.state], states(row.state), when(row.when), ast.parse(row.when, mode="eval").body,
                    tuple(dict.fromkeys(condition_names(row.when))))

    def values(row: ActionRow) -> Callable[[Any], dict[str, Any]]:
        return lambda facts: _filled(row.request, {k: give(facts) for k, give in binding.values.items()})

    rules = tuple(rule(r) for r in table.rules)
    def given(facts: Any) -> dict[str, Any]:
        return {k: give(facts) for k, give in binding.values.items()}

    def says(text: str, facts: Any) -> Sentence:
        return say_from(text, given(facts) if parsed(text) else {})

    def filled(text: str, facts: Any) -> str:
        return render(text, {k: str(v) for k, v in given(facts).items()} if parsed(text) else {})

    allowed = {states(state): {name: Allowed(a.describe, a.operation, values(a),
                                             a.shell, a.subject, tuple(a.fills),
                                             {f: binding.choices[f] for f in a.fills if f in binding.choices}, given)
                               for name, a in row.items()}
               for state, row in table.actions.items()}
    return Machine(binding.machine, states, rules, allowed, {states(s): w for s, w in (table.shows or {}).items()},
                   past, binding.hands if past is not None else None,
                   {state: tuple(done) for state, done in (table.does or {}).items()},
                   {task: row.describe for task, row in (table.tasks or {}).items()},
                   {task: when(row.when) for task, row in (table.tasks or {}).items() if row.when is not None},
                   {states(s): held.subject for s, held in (table.next_from or {}).items()}, dict(binding.subjects),
                   {states(s): Refusing(row.code, row.describe, row.kind, row.subject,
                                        tuple(row.answers) if row.answers is not None else None)
                    for s, row in (table.refuses or {}).items()},
                   table.label, table.heading, says, filled,
                   frozenset(task for task, row in (table.tasks or {}).items() if row.anew), dict(binding.predicates))


def _chain_actions(m: Machine | None) -> set[str]:
    """The names of the actions of the machine ``m`` and of each machine down its `past` chain."""
    found: set[str] = set()
    while m is not None:
        found |= {name for row in m.actions.values() for name in row}
        m = m.past
    return found


def _chain_states(m: Machine | None) -> list[list[str]]:
    """The states of the machine ``m`` and of each machine down its `past` chain, by their names,
    one list for each table."""
    found: list[list[str]] = []
    while m is not None:
        found.append([s.value for s in m.states])
        m = m.past
    return found


def _past(path: Path, table: StateTable, binding: Binding, within: tuple[str, ...]) -> Machine | None:
    """The machine ``table`` is past, loaded from its file beside ``path`` bound to the binding
    ``binding`` names it is past (`Binding.past`); None for a table past none. Refused at `past` when
    the binding hands facts to none, or the table names one its binding hands none; when it names
    another machine than the binding's, one that does not load, or one past this one."""
    if table.past is None:
        if binding.past is not None:
            raise DefinitionError(path, [("past", say("femkit's code hands {machine}'s facts to a machine it is past, "
                                                      "and this table names none", machine=binding.machine))])
        return None
    if binding.past is None:
        raise DefinitionError(path, [("past", say("femkit's code hands {past} no facts, so {machine} is past no "
                                                  "machine", past=table.past, machine=binding.machine))])
    if table.past == binding.machine or table.past in within:
        raise DefinitionError(path, [("past", say("{past} is past {machine} itself: one machine is past the other, "
                                                  "never both", past=table.past, machine=binding.machine))])
    other = binding.past
    if other.machine != table.past or not path.with_name(f"{table.past}.toml").is_file():
        raise DefinitionError(path, [("past", say("{past} is no machine femkit's code hands {machine}'s facts to (it "
                                                  "hands them to {other})", past=table.past, machine=binding.machine,
                                                  other=other.machine))])
    try:
        return load(path.with_name(f"{table.past}.toml"), other, (*within, binding.machine))
    except DefinitionError as exc:
        raise DefinitionError(path, [("past", say("{past} does not load: {why}", past=table.past,
                                                  why=exc.summary()))]) from None
