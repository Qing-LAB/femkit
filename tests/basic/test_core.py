"""The core building blocks (core.md)."""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import time
import tomllib
from fractions import Fraction
from pathlib import Path
from typing import Any, Literal

import pytest

from tests import kit
from tests.kit import hold, refused, wait_until
from femkit.core import actions, persist, schema, text, view
from pydantic import Field, ValidationError
from femkit.core.schema import DefinitionError, Model, described, help_findings, load_text, load_toml

from femkit.core import process
from femkit.core.errors import Busy, PlanStale, Refused
from femkit.core.issues import Issue
from femkit.core.eventlog import EventLog, fold
from femkit.core.locks import subject_lock
from femkit.core import states
from femkit.core.sentence import Complex, Piece, number_text, say


TABLE = """\
[states]
broken = "its bulb is broken"
on = "it is lit"
off = "otherwise"

[[rules]]
state = "broken"
when = "not bulb"

[[rules]]
state = "on"
when = "power and (switch or not timer)"

[[rules]]
state = "off"
when = "otherwise"

[actions.broken.replace]
describe = "replace the bulb"
shell = "replace the bulb"

[actions.on.off]
describe = "switch off"
operation = "lamp.off"
request = { lamp = "{name}", room = "{room}" }

[actions.on.dim]
describe = "dim"
operation = "lamp.off"
request = { lamp = "{name}", dim = true }

[actions.off]
"""


class LampFacts(Model):
    bulb: bool
    power: bool
    switch: bool
    timer: bool
    name: str = "porch"


class LampOff(Model):
    lamp: str = Field(json_schema_extra={"cli": "argument"})
    room: str | None = None
    dim: bool = False


LAMP_OFF = actions.Verb("lamp.off", LampOff, on_machine=False, effect="changes", manual=None)


@pytest.fixture(autouse=True)
def _toy_verbs():
    """The toy operations this module's machines name, handed to the vocabulary as femkit's start hands
    its own (api.md § 6): an action's verb is looked up by its name as its next step is built."""
    with kit.own_verbs(LAMP_OFF):
        yield
LAMP = states.Binding("lamp", {"bulb": lambda f: f.bulb, "power": lambda f: f.power, "switch": lambda f: f.switch,
                               "timer": lambda f: f.timer},
                      {"name": lambda f: f.name, "room": lambda f: "hall" if f.name.startswith("hall") else None},
                      acts=frozenset({"off", "dim"}))


def lamp(tmp_path, text: str = TABLE):
    path = tmp_path / "lamp.toml"
    path.write_text(text)
    return states.load(path, LAMP)


def test_a_machine_declared_as_data_observes_by_its_first_rule_that_holds_and_offers_its_actions(tmp_path):
    """Fails if a machine read from its table observes by any rule but the first whose condition
    holds over the named facts — `and`, `or`, `not` and parentheses as written — or offers other
    next steps than its table's: an operation with its request filled from the subject, a value
    the subject leaves unset left out — each value read from the subject's facts — a shell line
    (core.md § 7)."""
    m = lamp(tmp_path)
    facts = dict(bulb=True, power=True, switch=False, timer=False)
    assert m.observe(LampFacts(**{**facts, "bulb": False})) == "broken"
    assert m.observe(LampFacts(**facts)) == "on"                              # not timer
    assert m.observe(LampFacts(**{**facts, "timer": True})) == "off"          # power, but neither
    assert m.observe(LampFacts(**{**facts, "power": False, "switch": True})) == "off"
    assert [(a.call.operation, a.call.request) for a in m.next(m.states("on"), LampFacts(**facts, name="hall-1"))] \
        == [("lamp.off", {"lamp": "hall-1", "room": "hall"}), ("lamp.off", {"lamp": "hall-1", "dim": True})]
    assert m.next(m.states("on"), LampFacts(**facts))[0].call.request == {"lamp": "porch"}
    assert [a.command for a in m.next(m.states("broken"), LampFacts(**facts))] == ["replace the bulb"]
    with refused(Refused, "not-allowed", "porch") as caught:
        m.require(m.states("off"), "off", LampFacts(**facts), "porch")
    assert caught.value.next == ()


#: The lamp's table with a row of `off` that names neither an operation nor a shell line (core.md § 7).
NEITHER = TABLE.replace("[actions.off]\n", '[actions.off]\nrest = { describe = "nothing to do" }\n')


def test_an_action_of_neither_operation_nor_shell_is_allowed_and_never_a_next_step(tmp_path):
    """Fails if a row naming neither an operation nor a shell line is offered as a next step, or is
    not allowed — its request refused (core.md § 7: "neither: the action is allowed, and asks nothing
    of a person. It is never offered as a next step; what is done there is the machine's
    `[does]`")."""
    m = lamp(tmp_path, NEITHER)
    off, facts = m.states("off"), LampFacts(bulb=True, power=False, switch=False, timer=False)
    assert m.observe(facts) is off and m.next(off, facts) == ()
    allowed = m.require(off, "rest", facts, "porch")
    assert (allowed.operation, allowed.shell) == (None, None)


def test_a_tables_action_asks_the_fills_its_row_declares_each_its_fields_whole_fill(tmp_path):
    """Fails if a state table's action does not ask, before it runs, the values its row's `fills`
    names — each its request field's whole fill, one the request does not require marked so, to be
    left unset at will — or its request holds a value for one (core.md § 7:
    "`fills`: the fields of its request that it asks of the person before it runs. Each is its
    field's whole fill. A field the request does not require may be left unset at will"; web.md
    § 7.2)."""
    m = lamp(tmp_path, TABLE.replace('request = { lamp = "{name}", dim = true }',
                                     'request = { lamp = "{name}", dim = true }\nfills = ["room"]'))
    facts = LampFacts(bulb=True, power=True, switch=False, timer=False)
    dim = m.next(m.states("on"), facts)[1]
    assert [(f.field, f.required) for f in dim.fills] == [("room", False)]
    assert dim.call.request == {"lamp": "porch", "dim": True}


GRID = """\
[states]
dark = "the grid is down"
live = "otherwise: the grid is live"

[[rules]]
state = "dark"
when = "down"

[[rules]]
state = "live"
when = "otherwise"

[shows]
dark = "failed"
live = "up to date"

[actions.dark.report]
describe = "report the outage"
operation = "lamp.off"
request = { lamp = "{feeder}" }

[actions.live]
"""

PORCH = """\
past = "grid"

[states]
broken = "its bulb is broken"

[[rules]]
state = "broken"
when = "not bulb"

[shows]
broken = "needs attention"

[actions.broken.replace]
describe = "replace the bulb"
shell = "replace the bulb"
"""


class GridFacts(Model):
    down: bool
    feeder: str


class PorchFacts(Model):
    bulb: bool
    down: bool
    name: str


GRID_BINDING = states.Binding("grid", {"down": lambda f: f.down}, {"feeder": lambda f: f.feeder}, drawn=True,
                              acts=frozenset({"report"}))
PORCH_BINDING = states.Binding("porch", {"bulb": lambda f: f.bulb}, drawn=True, past=GRID_BINDING,
                               hands=lambda f: GridFacts(down=f.down, feeder=f"feeder-{f.name}"))


def porch(tmp_path, grid: str = GRID, text: str = PORCH, binding: states.Binding = PORCH_BINDING):
    (tmp_path / "grid.toml").write_text(grid)
    (tmp_path / "porch.toml").write_text(text)
    return states.load(tmp_path / "porch.toml", binding)


def test_a_state_past_the_machines_own_is_the_other_machines_with_its_actions_and_words(tmp_path):
    """Fails if, where none of its own rules holds, a machine past another does not observe that
    machine's state over the facts its binding hands it — with that machine's actions, its next
    steps' values read from the facts handed, and its word — or its own states lose their own
    actions and words (core.md § 7: `past`, `[shows]`)."""
    m = porch(tmp_path)
    broken = m.observe(PorchFacts(bulb=False, down=True, name="hall"))
    assert broken is m.states.broken and m.word(broken) == "needs attention"
    assert [a.command for a in m.next(broken, PorchFacts(bulb=False, down=True, name="hall"))] == ["replace the bulb"]
    dark = m.observe(PorchFacts(bulb=True, down=True, name="hall"))
    assert dark.value == "dark" and not isinstance(dark, m.states)
    assert m.word(dark) == "failed" and list(m.allowed(dark)) == ["report"]
    assert [a.call.request for a in m.next(dark, PorchFacts(bulb=True, down=True, name="hall"))] == [
        {"lamp": "feeder-hall"}]
    live = m.observe(PorchFacts(bulb=True, down=False, name="hall"))
    assert live.value == "live" and m.word(live) == "up to date" and m.next(live, PorchFacts(
        bulb=True, down=False, name="hall")) == ()
    with refused(Refused, "not-allowed", "hall"):
        m.require(live, "report", PorchFacts(bulb=True, down=False, name="hall"), "hall")


#: The lamp's `on` and the grid's `dark` each saying in their table's own words what they do not allow
#: (core.md § 7, `[refuses.<state>]`).
LAMP_REFUSES = TABLE + '\n[refuses.on]\ncode = "lamp-lit"\ndescribe = "{name} is lit: switch it off first"\n'
GRID_REFUSES = GRID + '\n[refuses.dark]\ncode = "grid-down"\ndescribe = "the grid of {feeder} is down"\n'


def test_a_state_refuses_what_it_does_not_allow_in_its_own_tables_words_its_next_steps_its_own(tmp_path):
    """Fails if an action a state does not allow is refused other than with its table's
    `[refuses.<state>]` — its code, its sentence with each value the subject gives put in, the
    state's next steps — a state down the `past` chain in other words than its own table's, over
    the facts handed to it, or a state that declares none with other than `not-allowed` (core.md
    § 7: "`[refuses.<state>]` a state's own words for what it does not allow")."""
    m = lamp(tmp_path, LAMP_REFUSES)
    on, facts = m.states("on"), LampFacts(bulb=True, power=True, switch=False, timer=False, name="hall-1")
    with refused(Refused, "lamp-lit", "hall-1") as caught:
        m.require(on, "replace", facts, "hall-1")
    said = caught.value.sentence
    assert (said.template, said.values) == ("{name} is lit: switch it off first", {"name": (Piece("hall-1", True),)})
    assert caught.value.next == m.next(on, facts)
    with refused(Refused, "not-allowed", "hall-1"):
        m.require(m.states("off"), "off", facts, "hall-1")
    p = porch(tmp_path, GRID_REFUSES)
    dark = p.observe(PorchFacts(bulb=True, down=True, name="hall"))
    with refused(Refused, "grid-down", "hall") as caught:
        p.require(dark, "replace", PorchFacts(bulb=True, down=True, name="hall"), "hall")
    said = caught.value.sentence
    assert (said.template, said.values) == ("the grid of {feeder} is down", {"feeder": (Piece("feeder-hall", True),)})
    assert [a.call.request for a in caught.value.next] == [{"lamp": "feeder-hall"}]
    assert p.require(dark, "report", PorchFacts(bulb=True, down=True, name="hall"), "hall").operation == "lamp.off"


NOT_DRAWN = states.Binding("porch_unseen", {"bulb": lambda f: f.bulb}, past=GRID_BINDING,
                           hands=lambda f: GridFacts(down=f.down, feeder=f.name))
UNHANDED = states.Binding("porch_alone", {"bulb": lambda f: f.bulb}, drawn=True)
READS_MORE = states.Binding("porch_more", {"bulb": lambda f: f.bulb}, drawn=True, acts=frozenset({"fix"}),
                            past=GRID_BINDING, hands=lambda f: GridFacts(down=f.down, feeder=f.name))


#: The porch's own tasks, each with its sentence, `tell` done only where its guard holds over the
#: porch's facts (core.md § 7, `[tasks]`).
PORCH_TASKS = PORCH + ('\n[tasks.tell]\ndescribe = "tells the house it is out"\nwhen = "loud"\n'
                       '\n[tasks.log]\ndescribe = "logs it"\n')
#: What the porch's operation does in each state — its own, and each of the grid it is past, every
#: one named: an empty list where it does none (core.md § 7, `[does]`).
PORCH_DOES = PORCH_TASKS + '\n[does]\nbroken = ["log"]\ndark = ["tell", "log"]\nlive = []\n'


class LoudFacts(Model):
    bulb: bool
    down: bool
    name: str
    loud: bool = False


LOUD_BINDING = states.Binding("porch", {"bulb": lambda f: f.bulb, "loud": lambda f: f.loud}, drawn=True,
                              tasks=frozenset({"tell"}), past=GRID_BINDING,
                              hands=lambda f: GridFacts(down=f.down, feeder=f"feeder-{f.name}"))


def test_what_a_machine_does_in_a_state_is_its_tables_list_each_task_where_its_guard_holds(tmp_path):
    """Fails if what a machine's code does in a state — its own, or one of the machine it is past —
    is not the list of its own tasks `[does]` gives that very state, each kept only where its
    guard, a condition over the machine's own facts, holds; or a state given an empty list is not
    told from one whose tasks are all guarded off: the code refuses in the first and does nothing
    in the second (core.md § 7, `[does]`: "each of its states, with the tasks its code does there,
    or an empty list where it does none"; "`Machine.does(state, facts)` gives a state's tasks, with
    each task's guard applied. Where the table lists no task, code does nothing and refuses, naming
    the state; `Machine.idle(state)` tells such a state")."""
    m = porch(tmp_path, GRID, PORCH_DOES, LOUD_BINDING)

    def facts(**more) -> LoudFacts:
        return LoudFacts(**{"bulb": True, "down": True, "name": "hall", **more})

    assert m.does(m.observe(facts(bulb=False)), facts(bulb=False)) == ("log",)
    dark = m.observe(facts())
    assert dark.value == "dark" and m.does(dark, facts(loud=True)) == ("tell", "log")
    assert m.does(dark, facts()) == ("log",) and not m.idle(dark)
    live = m.observe(facts(down=False))
    assert m.does(live, facts(down=False)) == () and m.idle(live)
    assert dict(m.tasks) == {"tell": "tells the house it is out", "log": "logs it"}
    assert not {"tell", "log"} & {name for row in m.actions.values() for name in row}


#: Three machines, each past the next: a porch light past its street's grid, past the mains.
MAINS = GRID.replace("the grid is down", "the mains are down").replace(
    "otherwise: the grid is live", "otherwise: the mains are live").replace("[actions.dark.report]",
                                                                            "[actions.dark.call]")
CHAIN_GRID = 'past = "chain_mains"\n\n' + GRID.replace('[[rules]]\nstate = "live"\nwhen = "otherwise"\n', "").replace(
    '[[rules]]\nstate = "dark"\nwhen = "down"\n', '[[rules]]\nstate = "faulty"\nwhen = "fault"\n').replace(
    '[states]\ndark = "the grid is down"\nlive = "otherwise: the grid is live"\n',
    '[states]\nfaulty = "its own feeder is down"\n').replace(
    '\n[shows]\ndark = "failed"\nlive = "up to date"\n', '\n[shows]\nfaulty = "failed"\n').replace(
    "\n[actions.live]\n", "\n").replace("[actions.dark.report]", "[actions.faulty.report]")
#: The porch past the grid past the mains: what it does in each state of all three, every one named.
CHAIN_PORCH = (PORCH_TASKS.replace('past = "grid"', 'past = "chain_grid"')
               + '\n[does]\nbroken = []\nfaulty = []\ndark = ["tell", "log"]\nlive = ["log"]\n')
CHAIN_MAINS_BINDING = states.Binding("chain_mains", {"down": lambda f: f.down}, {"feeder": lambda f: f.feeder},
                                     drawn=True)
CHAIN_GRID_BINDING = states.Binding("chain_grid", {"fault": lambda f: False}, {"feeder": lambda f: f.feeder},
                                    drawn=True, past=CHAIN_MAINS_BINDING, hands=lambda f: f)
CHAIN_PORCH_BINDING = states.Binding("chain_porch", {"bulb": lambda f: f.bulb, "loud": lambda f: f.loud},
                                     drawn=True, tasks=frozenset({"tell"}), past=CHAIN_GRID_BINDING,
                                     hands=lambda f: GridFacts(down=f.down, feeder=f"feeder-{f.name}"))


def chained(tmp_path):
    for name, text in (("chain_mains", MAINS), ("chain_grid", CHAIN_GRID), ("chain_porch", CHAIN_PORCH)):
        (tmp_path / f"{name}.toml").write_text(text)
    return states.load(tmp_path / "chain_porch.toml", CHAIN_PORCH_BINDING)


def test_does_names_every_state_down_a_past_chain_and_gives_their_tasks_in_them(tmp_path):
    """Fails if a machine's `[does]` must not, or may not, name the states of a table further down
    its `past` chain than the one it names, or does not give its tasks in them, each where its
    guard holds — while the next steps there stay that table's actions (core.md § 7, `[does]`:
    "For a machine `past` another, each state of the tables down the `past` chain is listed too";
    "Every other state is named")."""
    m = chained(tmp_path)
    loud = LoudFacts(bulb=True, down=True, name="hall", loud=True)
    dark = m.observe(loud)
    assert dark.value == "dark" and m.does(dark, loud) == ("tell", "log")
    quiet = LoudFacts(bulb=True, down=False, name="hall")
    assert m.does(m.observe(quiet), quiet) == ("log",)
    assert [a.call.request for a in m.next(dark, loud)] == [{"lamp": "feeder-hall"}]


#: A relay of lamps: one waits while the lamp it takes its power from is off, and its next steps are
#: that lamp's (core.md § 7, `[next_from.<state>]`).
RELAY = """\
[states]
waiting = "the lamp it takes its power from is out"
lit = "otherwise: it is lit"

[[rules]]
state = "waiting"
when = "source_out"

[[rules]]
state = "lit"
when = "otherwise"

[actions.waiting]

[actions.lit.off]
describe = "switch it off"
operation = "lamp.off"
request = { lamp = "{name}" }

[next_from.waiting]
subject = "source"
"""


class RelayFacts(Model):
    name: str
    source: "RelayFacts | None" = None


RELAY_BINDING = states.Binding("relay", {"source_out": lambda f: f.source is not None},
                               {"name": lambda f: f.name}, subjects={"source": lambda f: f.source})


def relay(tmp_path):
    path = tmp_path / "relay.toml"
    path.write_text(RELAY)
    return states.load(path, RELAY_BINDING)


def test_a_states_next_steps_declared_from_another_subject_are_that_subjects(tmp_path):
    """Fails if a state the table declares `[next_from.<state>]` for does not give, as its next
    steps, those of the subject the binding hands by that name — observed by the same machine,
    down any number of such states — rather than its own actions, or a branch in code (core.md
    § 7, `[next_from.<state>]`: "a state whose next steps are another subject's. The binding hands
    that subject by that name"; "They stand in place of the state's actions, never beside them"; "A
    waiting stage's next steps are those of the stage it waits on")."""
    m = relay(tmp_path)
    lit = RelayFacts(name="c")
    one, two = RelayFacts(name="b", source=lit), RelayFacts(name="a", source=RelayFacts(name="b", source=lit))
    assert m.observe(one) is m.states.waiting
    assert [a.call.request for a in m.next(m.observe(one), one)] == [{"lamp": "c"}]
    assert [a.call.request for a in m.next(m.observe(two), two)] == [{"lamp": "c"}]
    assert [a.call.request for a in m.next(m.observe(lit), lit)] == [{"lamp": "c"}]


def test_a_state_whose_binding_hands_no_subject_for_its_facts_offers_its_own_actions(tmp_path):
    """Fails if a state the table declares `[next_from.<state>]` for offers, where the binding hands
    no such subject for its facts, nothing rather than its own actions — or, where it hands one, its
    own actions beside that subject's (core.md § 7, `[next_from.<state>]`: "They stand in place of
    the state's actions, never beside them. Where the binding hands no such subject, the state's own
    actions stand")."""
    path = tmp_path / "relay.toml"
    path.write_text(once(RELAY, "[actions.waiting]\n", '[actions.waiting.off]\ndescribe = "switch it off"\n'
                                                        'operation = "lamp.off"\nrequest = { lamp = "{name}" }\n'))
    m = states.load(path, states.Binding("relay", RELAY_BINDING.predicates, RELAY_BINDING.values, subjects={
        "source": lambda f: f.source if f.source is not None and f.source.name != "mains" else None}))
    fed, mains = RelayFacts(name="b", source=RelayFacts(name="c")), RelayFacts(name="a", source=RelayFacts(name="mains"))
    assert m.observe(fed) is m.observe(mains) is m.states.waiting
    assert [a.call.request for a in m.next(m.observe(fed), fed)] == [{"lamp": "c"}]
    assert [a.call.request for a in m.next(m.observe(mains), mains)] == [{"lamp": "a"}]


#: The registered operations a table's actions are held to, as `schema check` hands them (core.md § 7).
OPERATIONS = {LAMP_OFF.name: LAMP_OFF.request}


def once(text: str, old: str, new: str) -> str:
    """``text`` with ``old``, written there once, made ``new``: one change, so a refusal is that
    change's."""
    assert text.count(old) == 1, (old, text.count(old))
    return text.replace(old, new)


def loaded(tmp_path, tables: dict[str, str], binding: states.Binding):
    """The last of ``tables`` loaded bound to ``binding``, each written as `<name>.toml` beside the
    others it is past, the registered operations handed as `schema check` hands them."""
    for name, text in tables.items():
        (tmp_path / f"{name}.toml").write_text(text)
    return states.load(tmp_path / f"{name}.toml", binding, operations=OPERATIONS)


#: The porch with a state of its own named as a state of the grid it is past.
PORCH_PAST = PORCH_DOES.replace('[states]\nbroken', '[states]\nlive = "it is on"\nbroken').replace(
    '[[rules]]\nstate = "broken"',
    '[[rules]]\nstate = "live"\nwhen = "bulb and loud"\n\n[[rules]]\nstate = "broken"').replace(
    '[shows]\n', '[shows]\nlive = "up to date"\n').replace(
    '[actions.broken.replace]', '[actions.live]\n\n[actions.broken.replace]')
CHAIN = {"chain_mains": MAINS, "chain_grid": CHAIN_GRID}

#: Each table that breaks one rule of a machine's closed and total form, the binding it loads under,
#: and the key its refusal names. Each table loads without its one change (the tests above).
BROKEN = [
    pytest.param({"lamp": once(TABLE, '[[rules]]\nstate = "on"\nwhen = "power and (switch or not timer)"\n', "")},
                 LAMP, "states.on", id="a state no rule gives"),
    pytest.param({"lamp": once(TABLE, 'when = "not bulb"', 'when = "otherwise"')}, LAMP, "rules[0].when",
                 id="otherwise before the last rule"),
    pytest.param({"lamp": once(TABLE, 'state = "off"\nwhen = "otherwise"', 'state = "off"\nwhen = "power"')}, LAMP,
                 "rules[2].when", id="a last rule that is no otherwise"),
    pytest.param({"lamp": once(TABLE, 'when = "not bulb"', 'when = "not lamp_bulb"')}, LAMP, "rules[0].when",
                 id="a fact the domain does not name"),
    pytest.param({"lamp": once(TABLE, 'when = "not bulb"', 'when = "bulb == 1"')}, LAMP, "rules[0].when",
                 id="a condition outside its grammar"),
    pytest.param({"lamp": once(TABLE, "[actions.off]\n", "")}, LAMP, "actions.off",
                 id="a state with no row of actions"),
    pytest.param({"lamp": once(TABLE, 'room = "{room}"', 'room = "{floor}"')}, LAMP, "actions.on.off.request.room",
                 id="a value the subject does not give"),
    pytest.param({"lamp": once(TABLE, 'room = "{room}"', 'room = "the {room}"')}, LAMP, "actions.on.off.request",
                 id="a placeholder inside a text"),
    pytest.param({"lamp": once(TABLE, 'operation = "lamp.off"\nrequest = { lamp = "{name}", dim',
                               'operation = "lamp.dim"\nrequest = { lamp = "{name}", dim')}, LAMP,
                 "actions.on.dim.operation", id="an operation no verb declares"),
    pytest.param({"lamp": once(TABLE, "dim = true", "bright = true")}, LAMP, "actions.on.dim.request.bright",
                 id="a request field the operation lacks"),
    pytest.param({"lamp": once(TABLE, 'operation = "lamp.off"\nrequest = { lamp = "{name}", dim',
                               'subject = true\noperation = "lamp.off"\nrequest = { lamp = "{name}", dim')}, LAMP,
                 "actions.on.dim", id="its subject's operation beside one of its own"),
    pytest.param({"lamp": once(TABLE, 'describe = "replace the bulb"\nshell',
                               'describe = "replace the bulb"\nsubject = true\nshell')}, LAMP,
                 "actions.broken.replace", id="its subject's operation beside a shell line"),
    pytest.param({"lamp": once(TABLE, 'request = { lamp = "{name}", dim = true }',
                               'request = { lamp = "{name}", dim = true }\nfills = ["colour"]')}, LAMP,
                 "actions.on.dim.fills", id="a fill the operation's request lacks"),
    pytest.param({"lamp": once(TABLE, 'describe = "replace the bulb"\nshell',
                               'describe = "replace the bulb"\nfills = ["room"]\nshell')}, LAMP,
                 "actions.broken.replace", id="a fill with no operation"),
    pytest.param({"lamp": once(LAMP_REFUSES, "[refuses.on]", "[refuses.dim]")}, LAMP, "refuses.dim",
                 id="a refusal of a state the table lacks"),
    pytest.param({"lamp": once(LAMP_REFUSES, "{name} is lit", "{floor} is lit")}, LAMP, "refuses.on.describe",
                 id="a refusal naming a value the subject does not give"),
    pytest.param({"lamp": once(LAMP_REFUSES, 'code = "lamp-lit"', 'code = "Lamp lit"')}, LAMP, "refuses.on.code",
                 id="a refusal's code that is no kebab-case"),
    pytest.param({"grid": GRID, "porch": once(PORCH, '[shows]\nbroken = "needs attention"\n', "")}, PORCH_BINDING,
                 "shows", id="a drawn subject's table with no words"),
    pytest.param({"grid": GRID, "porch": PORCH}, NOT_DRAWN, "shows", id="words for a subject not drawn"),
    pytest.param({"grid": GRID, "porch": PORCH}, READS_MORE, "actions",
                 id="an action the code reads that no state declares"),
    pytest.param({"grid": GRID, "porch": once(PORCH, 'past = "grid"', 'past = "pylon"')}, PORCH_BINDING, "past",
                 id="past a machine that is none"),
    pytest.param({"grid": once(once(GRID, "[states]", 'past = "porch"\n\n[states]'),
                               '[[rules]]\nstate = "live"\nwhen = "otherwise"\n', ""), "porch": PORCH},
                 PORCH_BINDING, "past", id="past a machine past it"),
    pytest.param({"grid": GRID, "porch": once(PORCH, 'past = "grid"\n', "")}, PORCH_BINDING, "rules[0].when",
                 id="no otherwise and nothing past"),
    pytest.param({"grid": GRID, "porch": PORCH}, UNHANDED, "past", id="past, with no facts handed it"),
    pytest.param({"grid": GRID, "porch": once(PORCH, 'when = "not bulb"\n', 'when = "not bulb"\n\n[[rules]]\n'
                                                                           'state = "broken"\nwhen = "otherwise"\n')},
                 PORCH_BINDING, "rules[1].when", id="an otherwise beside past"),
    pytest.param({"grid": once(GRID, '[shows]\ndark = "failed"\nlive = "up to date"\n', ""), "porch": PORCH},
                 PORCH_BINDING, "past", id="past a machine that does not load"),
    pytest.param({"grid": GRID, "porch": PORCH_DOES + 'fix = ["log"]\n'}, LOUD_BINDING, "does.fix",
                 id="a key that is no state of its own nor down its past chain"),
    pytest.param({"grid": GRID, "porch": once(PORCH_DOES, 'broken = ["log"]\n', "")}, LOUD_BINDING, "does",
                 id="its own state not named"),
    pytest.param({"grid": GRID, "porch": once(PORCH_DOES, "live = []\n", "")}, LOUD_BINDING, "does",
                 id="a state down its chain not named"),
    pytest.param({**CHAIN, "chain_porch": once(CHAIN_PORCH, 'live = ["log"]\n', "")}, CHAIN_PORCH_BINDING, "does",
                 id="a state two tables down its chain not named"),
    pytest.param({"grid": GRID, "porch": once(PORCH_DOES, 'dark = ["tell", "log"]', 'dark = ["tell", "mend"]')},
                 LOUD_BINDING, "does.dark", id="a task neither machine has"),
    pytest.param({"grid": GRID, "porch": once(PORCH_DOES, 'dark = ["tell", "log"]', 'dark = ["report"]')},
                 LOUD_BINDING, "does.dark", id="a task that is the other machine's action"),
    pytest.param({"grid": GRID, "porch": once(PORCH_DOES, 'dark = ["tell", "log"]', 'dark = ["replace"]')},
                 LOUD_BINDING, "does.dark", id="its own state's action, which is no task"),
    pytest.param({"grid": GRID, "porch": PORCH_TASKS}, LOUD_BINDING, "does",
                 id="own tasks, and nothing said of what is done in each state"),
    pytest.param({"grid": GRID, "porch": PORCH + '\n[does]\nbroken = []\ndark = []\nlive = []\n'}, LOUD_BINDING,
                 "does", id="what is done, and no tasks"),
    pytest.param({"grid": GRID, "porch": once(PORCH_DOES, 'when = "loud"', 'when = "loud or"')}, LOUD_BINDING,
                 "tasks.tell.when", id="a guard outside the grammar"),
    pytest.param({"grid": GRID, "porch": once(PORCH_DOES, 'when = "loud"', 'when = "shy"')}, LOUD_BINDING,
                 "tasks.tell.when", id="a guard naming no fact of its machine's"),
    pytest.param({"grid": GRID, "porch": PORCH_PAST}, LOUD_BINDING, "does",
                 id="a state's name two tables of the chain share"),
    pytest.param({**CHAIN, "chain_porch": once(once(CHAIN_PORCH, '\n[tasks.tell]\ndescribe = "tells the house it is '
                                                                 'out"\nwhen = "loud"\n', ""),
                                               'dark = ["tell", "log"]', 'dark = ["log"]')},
                 CHAIN_PORCH_BINDING, "tasks", id="a task the code does that its table does not declare"),
    pytest.param({"relay": once(RELAY, "[next_from.waiting]", "[next_from.asleep]")}, RELAY_BINDING,
                 "next_from.asleep", id="next steps from a state the table lacks"),
    pytest.param({"relay": once(RELAY, 'subject = "source"', 'subject = "feeder"')}, RELAY_BINDING,
                 "next_from.waiting.subject", id="next steps from a subject the binding hands none by"),
]


@pytest.mark.parametrize("tables, binding, at", BROKEN)
def test_a_state_table_breaking_its_rules_is_refused_at_its_key(tmp_path, tables, binding, at):
    """Fails if a machine's table loads while it breaks one rule of its closed and total form, so
    the code would first meet the mistake while it runs: a state no rule gives; the otherwise not
    the last rule alone, or beside `past`; a condition or a task's guard outside its grammar or
    naming a fact its binding does not give; a state with no row of actions; a request naming a
    value the subject does not give, an operation no registered operation is, or a field its
    request lacks; a fill its request lacks, or a row filling with no operation; a refusal of no
    state, naming a value the subject does not give, or whose code is no kebab-case; a drawn
    subject's state with no word, or words for a subject not drawn; an action, a task or a state
    the binding's code reads that its table does not declare; a `past` naming no machine, one past
    it, one that does not load, or one its binding hands no facts; a `[does]` naming other than
    every state of its own and down its `past` chain, a task its `[tasks]` lacks, or a state's name
    two tables of the chain share; a `[next_from]` of no state, or of a subject the binding hands
    none by — each refused at its key path (core.md § 7: "Closed and
    total. These are checked when the machine loads, and each failure is a `DefinitionError` at its
    key path"; "`schema check` checks that every action names a registered operation whose request
    has each field the row fills and asks"). A row whose steps are its subject's own (core.md § 7,
    `subject = true`, one of an action's four forms) is refused beside an operation or a shell line
    of its own."""
    with refused(DefinitionError, "definition-invalid") as caught:
        loaded(tmp_path, tables, binding)
    assert at in [where for where, _ in caught.value.problems], caught.value.problems


def test_users_share_a_lock_and_a_change_is_refused_naming_each_and_what_ends_it():
    """Fails if two users cannot hold a subject shared at once, if something can take it alone
    while one does — or one join, or a second change, while another process holds it alone — rather
    than refused at once, never queued; if this process's own nested hold is taken for a second
    holder; or if the refusal does not name each live user and offer what ends its hold — a next
    step it cannot read offering nothing, never a crash (core.md § 5: "What changes a subject holds
    its lock alone. What only uses it holds it shared: any number of users at once, and none while
    something holds it alone"; "`Busy` means **another** process holds the lock"; the lock file's
    holders "only so that `Busy` can name the live holders, and offer those commands as its next
    steps")."""
    from femkit.core.locks import is_held, require_free
    from femkit.core.locks import lock_path
    lock_path("env-x").parent.mkdir(parents=True, exist_ok=True)
    gone = {"pid": 999999999, "start": 1, "boot": process.boot_id()}
    lock_path("env-x").write_text(json.dumps({"process": gone, "by": "a holder long gone", "next": []}) + "\n"
                                  + json.dumps({"process": process.identify(os.getpid()).as_json(),
                                                "by": "a holder of another shape", "next": [{"no": "action"}]}) + "\n")
    users = [hold("env-x", "shared"), hold("env-x", "shared")]
    try:
        assert not is_held("env-x")                         # a use is not a change
        with refused(Busy, "held", "env-x") as caught:
            with subject_lock("env-x"):
                pass
        named = [p.text for p in caught.value.sentence.values["users"] if p.apart]
        assert named.count("a user of env-x") == 2 and [n.command for n in caught.value.next] == ["end it"]
        assert "a holder long gone" not in named               # a holder that ended is not named
        with refused(Busy, "held", "env-x"):
            require_free("env-x")
        with subject_lock("env-x", shared=True):            # one more user
            pass
    finally:
        for p in users:
            p.communicate("")
    require_free("env-x")
    changer = hold("env-x", "alone")
    try:
        assert is_held("env-x")
        with refused(Busy, "held", "env-x"):
            with subject_lock("env-x", shared=True):
                pass
        with refused(Busy, "held", "env-x"):                # a second change: refused at once
            with subject_lock("env-x"):
                pass
    finally:
        changer.communicate("")
    with subject_lock("env-x"):                             # held again inside, by itself: one hold
        with subject_lock("env-x"):
            pass


def test_the_event_log_fold_reads_progress_interruption_and_a_torn_line(tmp_path):
    """Fails if resume could skip an unfinished step, a dead writer's run read as in
    progress, a run told alive by its process ID alone, the steps not told as the log
    tells them, or a torn last line break the read (core.md §§ 6, 8)."""
    writer = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    gone = process.identify(writer.pid)
    writer.kill()
    writer.wait()
    log = EventLog.of(tmp_path)
    log.append("operation-start", operation="env.install", process=gone.as_json())
    log.append("step-start", step="a")
    log.append("step-end", step="a", outcome="done")
    log.append("step-start", step="b")
    log.append("step-end", step="b", outcome="failed")
    log.append("step-start", step="b")
    with open(log.path, "a") as fh:
        fh.write('{"kind": "step-end", "step": "b", "outc')  # the writer died mid-line
    state = fold(log.events())
    assert state.finished_steps == ("a",)
    assert state.failed_step == "b"
    assert [(s.id, s.outcome) for s in state.steps] == [("a", "done"), ("b", "running")]
    assert state.interrupted and not state.ended
    me = process.identify(os.getpid())
    assert not fold([{"kind": "operation-start", "process": me.as_json()}]).interrupted
    reused = {**me.as_json(), "start": me.start + 1}           # this process's ID, another process's start
    assert fold([{"kind": "operation-start", "process": reused}]).interrupted


def test_the_event_log_fold_names_the_step_running_while_its_run_goes_on_and_none_once_it_ends(tmp_path):
    """Fails if a surface following a run could not tell which step's last lines to show, or
    were told a step runs in a run that ended or whose writer is gone (core.md § 6)."""
    me = {"kind": "operation-start", "process": process.identify(os.getpid()).as_json()}
    going = [me, {"kind": "step-start", "step": "a"}, {"kind": "step-end", "step": "a", "outcome": "done"},
             {"kind": "step-start", "step": "b"}]
    assert fold(going).running == "b"
    assert fold(going + [{"kind": "step-end", "step": "b", "outcome": "done"}]).running is None
    assert fold(going + [{"kind": "operation-end", "outcome": "done"}]).running is None
    gone = {**me, "process": {**me["process"], "start": me["process"]["start"] + 1}}   # another process's start
    assert fold([gone, *going[1:]]).running is None


def test_an_interrupted_copy_of_a_folder_leaves_nothing_in_its_place(tmp_path):
    """Fails if a folder copy that stops part way leaves a half folder where the copy goes, or
    anything beside it (core.md § 4: "Every write is atomic")."""
    source, place = tmp_path / "source", tmp_path / "place"
    (source / "a").mkdir(parents=True)
    (source / "a" / "one").write_text("1")
    (source / "two").write_text("2")
    (source / "two").chmod(0)                              # the copy stops here
    place.mkdir()
    try:
        with pytest.raises(OSError):
            persist.copy_tree(source, place / "copy")
    finally:
        (source / "two").chmod(0o644)
    assert list(place.iterdir()) == []
    persist.copy_tree(source, place / "copy")
    assert (place / "copy" / "a" / "one").read_text() == "1" and (place / "copy" / "two").read_text() == "2"


def test_a_finding_says_where_and_what_would_be_right_and_never_chooses():
    """Fails if a finding's file and key, the one value that would be right, or the values that
    would, do not reach the text a person reads under it — or a finding can name one right value
    and choices at once, so that a fix would choose among them (core.md § 10; api.md § 4.4)."""
    one = Issue(severity="error", code="wrong-dimension", subject="component:slab:groups.left", sentence=say("m"),
                file="components/slab/component.toml", key="groups.left", right="1")
    several = Issue(severity="error", code="no-such-group", subject="physics:p:conditions.lft", sentence=say("n"),
                    file="physics/p.toml", key="conditions.lft", choices=('"left"', '"right"'))
    assert text.findings([one, several]) == [
        "  x m", "      components/slab/component.toml: groups.left", "      right: `1`",
        "  x n", "      physics/p.toml: conditions.lft", '      one of: `"left"` or `"right"`']
    with pytest.raises(ValidationError):
        Issue(severity="error", code="both", subject="x", sentence=say("m"), right="1", choices=("2", "3"))


def test_each_value_in_a_sentence_is_formed_by_its_type_and_kept_by_its_name():
    """Fails if a value in a sentence is formed otherwise than its type says — a text from a file
    without its quotes, `None` as Python writes it, a path not from `~`, a list or choices joined
    another way or an item not set apart, a sentence's own part set apart, a long value from a file
    left whole or a long name or path cut — or is not kept under its name (core.md § 12)."""
    from decimal import Decimal
    from femkit.core.sentence import LONG, Piece, in_file, one_of, say
    home, long = Path.home(), "x" * 80
    said = say("{name}, {text}, {table}, {number}, {none}; {path}; {items}; {choices}; {part}; {cut}; {whole}; {far}",
               name="bowtie", text=in_file("4"), table=in_file({"value": Decimal("0.1"), "unit": "m"}), number=4,
               none=None, path=home / "projects" / "bowtie", items=["a", "b", "a", "c"],
               choices=one_of(["elmer", "ngsolve"]), part=say("the project file and {name}", name="slab"),
               cut=in_file(long), whole=long, far=home / long)

    def apart(text: str) -> tuple[Piece, ...]:
        return (Piece(text, True),)

    assert said.values == {
        "name": apart("bowtie"), "text": apart('"4"'), "table": apart('{value = 0.1, unit = "m"}'),
        "number": apart("4"), "none": (Piece("unset", False),), "path": apart("~/projects/bowtie"),
        "items": (Piece("a", True), Piece(", ", False), Piece("b", True), Piece(" and ", False), Piece("c", True)),
        "choices": (Piece("elmer", True), Piece(" or ", False), Piece("ngsolve", True)),
        "part": (Piece("the project file and ", False), Piece("slab", True)),
        "cut": apart('"' + "x" * (LONG - 2) + "…"), "whole": apart(long), "far": apart(f"~/{long}")}
    assert str(said) == ('`bowtie`, `"4"`, `{value = 0.1, unit = "m"}`, `4`, unset; `~/projects/bowtie`; `a`, `b` and '
                         f'`c`; `elmer` or `ngsolve`; the project file and `slab`; `"{"x" * (LONG - 2)}…`; `{long}`; '
                         f'`~/{long}`')


class Shelf(Model):
    """A row of a table of the test's own."""

    book: str = Field(description="the book on it", json_schema_extra={"doc": "core.md § 10"})
    count: int = Field(description="how many there are")
    on_loan: bool = Field(title="lent", description="whether it is out")
    shelf_mark: str = Field(description="where it stands")
    unsaid: str = ""


def test_a_tables_columns_are_its_row_models_fields_each_labelled_and_helped_by_its_description():
    """Fails if a table's column takes a heading a report writes by hand rather than its row model's
    field — its short name as its label, the `title` its declaration gives or else its key, and its
    description as its help, naming no chapter and never a contract, though its field states a `doc`
    — or if a column a row model lacks, or one whose field says nothing, is made at all (web.md § 7.5:
    "Each column's label is the field's short name: the `title` its declaration gives, else its key,
    with spaces for underscores. A column's label is never a heading written by hand in a `report`.
    A column's help is the field's description, shown on hover. It names no chapter"; § 7.1: "A
    field's `doc` annotation … is never shown")."""
    table = view.Table.of(Shelf, [{"book": "atlas", "count": 2, "on_loan": False, "shelf_mark": "A1"}],
                          "book", "count", "on_loan", "shelf_mark")
    assert [(c.key, c.label, c.help.sentence, c.help.manual.document if c.help.manual else None)
            for c in table.columns] == [("book", "book", "the book on it", None),
                                        ("count", "count", "how many there are", None),
                                        ("on_loan", "lent", "whether it is out", None),
                                        ("shelf_mark", "shelf mark", "where it stands", None)]
    table = view.Table.of(Shelf, [{"book": "atlas", "count": 2}], "book", "count")
    ((book, count),) = [(row["book"], row["count"]) for row in table.rows]       # each cell written (§ 7.5)
    assert (book, kit.number_read(count, whole=True)) == ("atlas", 2)
    assert [c.key for c in view.Table.of(Shelf, [], "count").columns] == ["count"]
    with pytest.raises(ValueError):
        view.Table.of(Shelf, [], "cover")
    with pytest.raises(ValueError):
        view.Table.of(Shelf, [], "unsaid")
    with pytest.raises(ValueError):
        view.Table.of(Shelf, [{"book": "atlas", "title": "?"}], "book")


def test_a_graph_in_a_report_is_written_on_the_command_line_as_its_tables():
    """Fails if a graph, a block of a report like any other, is not written by the command line's one
    renderer as the tables it shows — each node with its kind, word, state, folder and findings where
    a node holds them, each wire from where to where, each output holding a file with the line that
    opens it, each heading the person's word its field declares — or if a report cannot hold a graph
    at all (web.md § 7.7: each block is "a `Text` … a `Code` … a `Table` … a `Graph` … a `Next`";
    "The command line writes a report as text, and a graph as its tables"; § 7.5: "a graph is
    written as its tables: its nodes, its wires, and each output holding a file, with the line that
    opens it")."""
    found = Issue(severity="error", code="x", subject="part:a", sentence=say("m"))
    opens = actions.shell("gmsh run/geometry.xao")
    graph = view.Graph(nodes=[view.GraphNode(address="part:a", family=view.PART, kind="part", type="kind-a", label="a",
                                             state="errors", shows="needs attention", issues=[found]),
                              view.GraphNode(address="part:b", family=view.PART, kind="part", label="b",
                                             state="complete", shows="up to date"),
                              view.GraphNode(address="stage:g", family=view.STAGE, kind="geometry", label="g",
                                             ports=[view.GraphPort(name="output", side=view.OUT,
                                                                   accepts=["geometry/xao"],
                                                                   file="run/geometry.xao", actions=[opens]),
                                                    view.GraphPort(name="log", side=view.OUT, accepts=["text/log"])])],
                       wires=[view.Wire(source="part:a", target="part:b", type="part", address="part:b:names")])
    report = view.Report(blocks=[view.Text(text="three nodes"), graph])
    assert view.Report.model_validate(report.model_dump(mode="json")) == report
    lines = text.report(report).splitlines()
    cells = lambda line: [c.strip() for c in line.split("  ") if c.strip()]
    assert lines[0] == "three nodes"
    assert cells(lines[1]) == ["node", "kind", "shows", "state", "findings"]
    assert cells(lines[2]) == ["part:a", "part: kind-a", "needs attention", "errors", "1"]
    assert cells(lines[3]) == ["part:b", "part", "up to date", "complete"]
    assert cells(lines[4]) == ["stage:g", "geometry"]
    assert lines[5] == "", "each of a graph's tables stands apart"
    assert cells(lines[6]) == ["from", "to", "written at"]
    assert cells(lines[7]) == ["part:a", "part:b", "part:b:names"]
    assert lines[8] == ""
    assert cells(lines[9]) == ["node", "name", "file", "actions"]
    assert cells(lines[10]) == ["stage:g", "output (geometry/xao)", "run/geometry.xao", str(opens)]
    assert len(lines) == 11, "an output that holds no file is not written"


@pytest.mark.parametrize("key, line", [
    ("name", 1),                         # a key at the top
    ("conditions.left.kind", 5),         # a key of a table
    ("conditions.left.value", 4),        # one its table leaves out: the table's header
    ("conditions.right.kind", 8),        # one inside an inline table: the line that writes it
    ('axes."mesh:uniform:size".values', 10),
    ("builds[1].id", 14),                # the second of a list of tables
    ("nowhere.at.all", None),
    ("", None),
])
def test_the_line_a_toml_text_writes_a_key_at_is_read_from_the_text(key, line):
    """Fails if a finding at a key of a TOML file cannot be given the line its key stands at — read
    from the file's own text, as a Python file's line is — or a key the text leaves out is given no
    line where the table it belongs to stands (core.md § 10, `line`: "Every finding at a key has it,
    in a TOML file as in a Python file; the door reads it from the file's text"; § 4, `key_line`: "or
    the nearest key or table along it that it writes")."""
    toml = ('name = "slab"\n'
            "# the conditions\n"
            "\n"
            "[conditions.left]\n"
            'kind = "potential"\n'
            "\n"
            "[conditions]\n"
            'right = { kind = "insulating" }\n'
            '[axes."mesh:uniform:size"]\n'
            "values = [1, 2]\n"
            "[[builds]]\n"
            'id = "a"\n'
            "[[builds]]\n"
            'id = "b"\n')
    assert persist.key_line(toml, key) == line


def test_a_timeout_stops_the_whole_process_group(tmp_path):
    """Fails if a timed-out command leaves its children running (core.md § 8)."""
    pid_file = tmp_path / "child.pid"
    script = (
        "import subprocess, sys, time;"
        f"c = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']);"
        f"open({str(pid_file)!r}, 'w').write(str(c.pid)); time.sleep(60)"
    )
    started = time.time()
    result = process.run([sys.executable, "-c", script], timeout=2, log=tmp_path / "out.log")
    assert result.timed_out and result.returncode is None
    assert time.time() - started < 20
    child = int(pid_file.read_text())
    deadline = time.time() + 5
    while time.time() < deadline:
        try:
            with open(f"/proc/{child}/stat") as fh:
                if fh.read().split()[2] == "Z":
                    break
        except FileNotFoundError:
            break
        time.sleep(0.1)
    else:
        pytest.fail(f"child {child} still running after the timeout")


# A process that starts another in its group, which ignores SIGTERM when it is the one named
# deaf, and says that one's ID once both are ready: on its output, or into the file named.
A_GROUP = """
import signal, subprocess, sys, time
deaf, said = sys.argv[1], sys.argv[2]
grandchild = subprocess.Popen([sys.executable, "-c", "import signal, sys, time;"
    "sys.argv[1] == 'grandchild' and signal.signal(signal.SIGTERM, signal.SIG_IGN);"
    "print(flush=True); time.sleep(60)", deaf], stdout=subprocess.PIPE)
grandchild.stdout.readline()
if deaf == "leader":
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
if said == "-":
    print(grandchild.pid, flush=True)
else:
    open(said, "w").write(str(grandchild.pid))
time.sleep(60)
"""


@pytest.mark.parametrize("deaf, status", [("leader", -signal.SIGKILL), ("grandchild", -signal.SIGTERM)])
def test_stopping_a_child_ends_its_whole_group_and_kills_what_ignores_sigterm_after_the_grace(deaf, status):
    """Fails if stopping a child spares a process it started in its group, sends SIGKILL before
    the grace has passed, or never sends it to what ignores SIGTERM — the child itself, or a
    process it started that outlives it (core.md § 8: "SIGTERM to the whole process group, then
    SIGKILL after GRACE")."""
    child = process.Child.start([sys.executable, "-c", A_GROUP, deaf, "-"], output="pipe")
    grandchild = None
    try:
        said = b""
        for chunk in child.chunks():
            said += chunk
            if said.endswith(b"\n"):
                break
        grandchild = process.identify(int(said))
        began = time.monotonic()
        assert child.stop(grace=1) == status
        assert 1 <= time.monotonic() - began < 4
        assert wait_until(lambda: not grandchild.alive(), timeout=3)
    finally:                                                 # nothing left running, whatever failed
        child.stop(grace=0)
        if grandchild is not None:
            process.end(grandchild, grace=0)


def test_a_group_started_earlier_is_ended_through_its_leaders_identity_alone(tmp_path):
    """Fails if a run launched earlier, known by the identity its record keeps, is ended without
    the processes it started in its group, or a process that leads no group has a group
    signalled in its name (core.md § 8: "a group is signalled only through its leader's
    `Identity`")."""
    said = tmp_path / "grandchild.pid"
    kept = process.start_detached([sys.executable, "-c", A_GROUP, "grandchild", str(said)]).as_json()
    leader, grandchild = process.Identity.from_json(kept), None
    try:
        assert wait_until(lambda: said.exists() and said.read_text().isdigit())
        grandchild = process.identify(int(said.read_text()))
        with pytest.raises(ValueError):
            process.end(grandchild, group=True)              # a member of the group, not its leader
        assert grandchild.alive() and leader.alive()         # nothing was signalled
        assert process.end(leader, grace=1, group=True)
        assert wait_until(lambda: not grandchild.alive() and not leader.alive(), timeout=3)
    finally:                                                 # nothing left running, whatever failed
        for who in (leader, grandchild):
            if who is not None:
                process.end(who, grace=0)


def test_a_run_launched_earlier_gets_one_signal_never_escalated(tmp_path):
    """Fails if the signal for a run launched earlier waits and escalates to SIGKILL — a run's own
    handler answers the signal — reaches past its group's leader's identity, or says it signalled a
    process that was not running (core.md § 8: "A run launched earlier is never escalated. It gets
    one signal")."""
    said = tmp_path / "grandchild.pid"
    kept = process.start_detached([sys.executable, "-c", A_GROUP, "leader", str(said)]).as_json()
    leader, grandchild = process.Identity.from_json(kept), None
    try:
        assert wait_until(lambda: said.exists() and said.read_text().isdigit())
        grandchild = process.identify(int(said.read_text()))
        with pytest.raises(ValueError):
            process.signal(grandchild, signal.SIGTERM, group=True)   # a member of the group, not its leader
        began = time.monotonic()
        assert process.signal(leader, signal.SIGTERM, group=True)
        assert time.monotonic() - began < 1                          # sent, not waited on
        assert wait_until(lambda: not grandchild.alive(), timeout=3)  # the group heard it
        time.sleep(0.5)
        assert leader.alive()                                        # the leader ignores it: nothing followed
    finally:
        for who in (leader, grandchild):
            if who is not None:
                process.end(who, grace=0)
    ended = process.Child.start([sys.executable, "-c", "pass"])
    ended.wait()                                                     # ended and reaped
    assert not process.signal(ended.identity, signal.SIGTERM)       # gone: nothing is sent


def test_a_child_kept_in_its_starters_group_shares_it_and_is_stopped_alone():
    """Fails if a run waited on is started in a session of its own — so Ctrl-C at its launch, or
    a stop sent to a sequence's walk, would never reach it — if any other child shares its
    starter's group, or if stopping a child kept in its starter's group does not stop it alone by
    the one escalation — signalling a group it does not lead, then waiting on it unbounded
    (core.md § 8: `own_group`)."""
    kept = process.Child.start([sys.executable, "-c", "import time; time.sleep(60)"], own_group=False)
    own = process.Child.start([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        assert os.getpgid(kept.identity.pid) == os.getpgrp()
        assert os.getpgid(own.identity.pid) == own.identity.pid != os.getpgrp()
    finally:
        own.stop(grace=0)
    began = time.monotonic()
    assert kept.stop(grace=1) == -signal.SIGTERM               # stopped alone, by the one escalation
    assert time.monotonic() - began < 2 and os.getpgrp() == os.getpgid(0)   # and this process untouched


# ------------------------------------------------------------------ a template's help (core.md § 2; projects.md § 7)

class Element(Model):
    family: Literal["lagrange", "nedelec"] = Field(description="the element family")
    degree: int = Field(default=1, description="its polynomial degree")


class Solver(Model):
    kind: Literal["direct", "iterative"] = Field(description="how it is solved")


class Numerics(Model):
    element: Element = Field(description="the finite element")
    solver: Solver = Field(description="the linear solver")


class Resources(Model):
    ranks: int = Field(default=1, description="MPI ranks")


class Step(Model):
    physics: str = Field(description="the physics it solves")
    order: Literal[1, 2] | None = Field(default=None, description="the geometry order")
    resources: Resources = Field(default_factory=Resources, description="its resources")


class Part(Model):
    schema_: int = Field(alias="schema", description="the shape", json_schema_extra={"doc": "models.md § 2"})
    description: str = Field(description="what it is")
    numerics: Numerics = Field(description="the discrete problem")
    steps: dict[str, Step] = Field(default_factory=dict, description="its steps, by name")
    kinds: dict[str, Literal["length", "angle"]] = Field(default_factory=dict, description="what each must be")
    limit: int | Literal["unlimited"] = Field(default="unlimited", description="the most it may take")
    display: list[str] = Field(default_factory=list, description="the units values are shown in")
    notes: dict[str, Any] = Field(default_factory=dict, description="anything kept beside it")


class Roles(Model):
    commands: dict[Literal["submit", "query"], str] = Field(default_factory=dict,
                                                           description="each command's name, by its role")


#: A stand-in template of a `Part`, every finding of it marked by its line below.
A_PART = '''\
# A stand-in part (manual: 3 · Write each part): prose, followed by a blank line, is not compared.

# the shape
schema = 1

# what it is
description = """
units = "a line of the text, not a key"
"""

# the most it may take
limit = 4

# the finite element
[numerics.element]
# the element family: one of `lagrange` or
# `nedelec`
family = "lagrange"
# its polynomial degree, wrongly
# degree = 2
# a colour
colour = "red"

# the linear solver
# [numerics.solver]
# how it is solved: one of `direct` or `iterative`
# kind = "direct"

# its steps, by name
[steps]

# a note on a step, never compared
[steps.potential]
physics = "electrostatics"
# the geometry order: one of `1` or `2`
# order = 1
# its resources
resources = { ranks = 2 }
# the potential it is held at, in V
value = "1 V"

[kinds]
# a note on a name the person chose
side = "length"

# anything kept beside it
# [notes]
# kept = "x"
'''


def test_a_fields_help_is_its_description_and_its_closed_values_alone():
    """Fails if a field's help leaves out the values a closed list allows — its own or a table's
    values, numbers too, or else a table's keys — or lists them for a value that is not only a
    closed list; or if a field stating a `doc` says it, a contract, in its help; or if a key a
    declaration states names the manual's chapter in its help — what a template's comment above it
    reads — though the page links that chapter beside it (core.md § 2: a field's help "is the
    field's description, and nothing more but this: when its value is a closed list, the help adds
    `: one of` and each allowed value"; "`doc` is the developer's"; "The manual's chapter, once for
    the command or the file"; docs/README.md § 3.1, M5). Each help is held to the one builder of a
    help, `help_text`, handed the parts it may hold: the description, and the closed values."""
    from femkit.core.schema import DeclaredKey, declared_by, help_text
    fields = {**Element.model_fields, **Step.model_fields, **Part.model_fields, **Roles.model_fields}
    parts = {"family": ["lagrange", "nedelec"], "order": [1, 2], "kinds": ["length", "angle"], "limit": [],
             "commands": ["submit", "query"], "schema_": []}           # `schema_`'s `doc`, models.md § 2, never said
    assert {name: described(fields[name]) for name in parts} == {
        name: help_text(fields[name].description, values) for name, values in parts.items()}
    kind = DeclaredKey(("kind",), "the kind of calculation", values=("stationary",), manual="3-write-each-part.md")
    assert declared_by([kind])(("kind",)) == kind.help() == help_text("the kind of calculation", ["stationary"])


def test_a_templates_comment_above_each_key_is_its_help():
    """Fails if a template's comment directly above a key the schema names is not held to its
    help — wrapped over lines, a key shown commented out under it, under a shown table header —
    or if prose, a name the person chose and its note, or a multi-line value's lines are taken for
    help or keys; if a key the schema does not allow, a table it names without a header of its
    own, keys it names written inline, or a key neither set nor shown passes; or if a key a
    declaration outside the schema states is not held to the help it gives; or if a text whose
    first comment does not name the chapter of the manual its file declares, or a key whose
    comment names it after its help — a key stating a `doc` too — passes (projects.md § 7: "The
    manual's chapter, once, at its head" … "No key's comment repeats it"; core.md § 2,
    `help_findings`: "It makes one finding for each of these")."""
    def line(text: str) -> int:
        return next(n for n, written in enumerate(A_PART.splitlines(), 1) if written == text)

    def declared(path: tuple[str, ...]) -> str | None:
        return "the potential it is held at, in V" if path[0] == "steps" and path[-1] == "value" else None

    manual = "3-write-each-part.md"
    assert {(f.line, f.key) for f in help_findings(A_PART, Part, declared, manual)} == {
        (line("[numerics.element]"), "numerics"),                       # no header of its own
        (line("# degree = 2"), "numerics.element.degree"),              # its comment is not its help
        (line('colour = "red"'), "numerics.element.colour"),            # no key of the schema
        (line('physics = "electrostatics"'), "steps.potential.physics"),    # no help above it
        (line("resources = { ranks = 2 }"), "steps.potential.resources"),   # its keys written inline
        (line("[kinds]"), "kinds"),                                     # no help above it
        (None, "display"),                                              # neither set nor shown
    }
    assert (line('value = "1 V"'), "steps.potential.value") in {(f.line, f.key)
                                                            for f in help_findings(A_PART, Part, manual=manual)}
    assert (None, "") in {(f.line, f.key) for f in help_findings(A_PART, Part, declared, "6-materials.md")}
    repeated = A_PART.replace("# the shape\n", "# the shape (manual: 3 · Write each part)\n")
    assert (line("schema = 1"), "schema") in {(f.line, f.key) for f in help_findings(repeated, Part, declared,
                                                                                     manual)}


# ------------------------------------------------------------------ placeholders (core.md § 2.1)

ARGS = ["{python}", "geometry.py", "{inputs}", "{output}", "{mesh?}"]


def test_an_optional_placeholder_alone_in_an_argument_is_left_out_when_its_value_is_absent():
    """Fails if `{name?}` is not one of the grammar's placeholders, if an argument holding it alone
    is kept when its value is absent — a geometry script would be handed a mesh path its contract
    never declared — or dropped when present, or if a placeholder without `?` may be absent
    (core.md § 2.1)."""
    from femkit.core.schema import check_arguments, check_placeholders, render_arguments
    allowed = frozenset({"python", "inputs", "output", "mesh"})
    assert check_arguments(ARGS, allowed) == ARGS
    for misplaced in (["--mesh={mesh?}"], ["{mesh?:x}"], ["{mesh?}{output}"]):
        with pytest.raises(ValueError):                                 # refused at load, not when rendered
            check_arguments(misplaced, allowed)
    with pytest.raises(ValueError):
        check_placeholders("{mesh?}", allowed)                          # outside an argument list: nowhere
    given = {"python": "/p/bin/python", "inputs": "inputs.json", "output": "geometry.xao"}
    assert render_arguments(ARGS, {**given, "mesh": None}) == ["/p/bin/python", "geometry.py", "inputs.json",
                                                               "geometry.xao"]
    assert render_arguments(ARGS, {**given, "mesh": "mesh.msh"})[-1] == "mesh.msh"
    with pytest.raises(ValueError):
        render_arguments(ARGS, {**given, "output": None, "mesh": None})     # only `?` may be absent
    with pytest.raises(ValueError):
        render_arguments(["{output:stem}"], {"output:stem": None})          # an argument's value, too


# ------------------------------------------------------------------ a file that does not load, in plain words (core.md § 2)

#: A `Part` that loads; each case below changes it once.
LOADS = 'schema = 1\ndescription = "d"\n\n[numerics.element]\nfamily = "lagrange"\n\n[numerics.solver]\nkind = "direct"\n'


class OneShape(Model):
    """A file whose `schema` one value alone is right for."""

    schema_: Literal[1] = Field(alias="schema", description="the shape")


@pytest.mark.parametrize("model, text, path, right, choices", [
    (Part, LOADS.replace('description = "d"', 'descripton = "d"'), "descripton", None, ("description",)),
    (Part, LOADS.replace('family = "lagrange"', 'family = "lagrnge"'), "numerics.element.family", None,
     ('"lagrange"', '"nedelec"')),
    (Part, LOADS.replace("schema = 1", 'schema = "one"'), "schema", None, ()),
    (Part, LOADS.replace("schema = 1", 'schema = 1\nlimit = "unlimted"'), "limit", None, ('"unlimited"',)),
    (Part, LOADS.replace('\n[numerics.solver]\nkind = "direct"\n', ""), "numerics", None, ()),
    (Roles, '[commands]\nqeury = "squeue"\n', "commands.qeury", None, ("query",)),
    (OneShape, "schema = 2\n", "schema", "1", ()),
], ids=["an unknown key", "a value outside its closed list", "a value of the wrong kind", "a value in a union",
        "a missing table", "a key outside a table's closed keys", "a value only one value is right for"])
def test_a_file_that_does_not_load_says_each_problem_plainly_at_its_key_with_what_would_be_right(
        model, text, path, right, choices):
    """Fails if a declared file that does not load reads as pydantic's own words — `Field required`
    and `Extra inputs are not permitted` at two keys for one misspelling — rather than one problem at
    the key the person wrote, with what would be right there: the keys its table may still take, a
    closed list's keys among them, or the values its list allows, the closest first; the one value
    where one alone is right; neither for a value of the wrong kind or a missing key, said at its
    table (core.md § 2: "Each problem in plain words, with what would be right": "Its choices are the
    keys its table may still take, the closest first"; "Where there is one value, it is the
    problem's `right` instead"; "A missing key is said at its table")."""
    with refused(DefinitionError, "definition-invalid", "part.toml") as caught:
        load_text(text, model, "part.toml")
    (problem,) = caught.value.problems
    assert (problem.path, problem.right) == (path, right)
    assert problem.choices[:len(choices)] == choices and (choices or problem.choices == ())
    with pytest.raises(ValidationError) as raw:
        model.model_validate(tomllib.loads(text))
    assert not [e["msg"] for e in raw.value.errors() if e["msg"] in str(problem.reason)], str(problem.reason)


@pytest.mark.parametrize("written, path, line, lines", [
    (None, "", None, ()),
    (b"# caf\xe9\n", "", None, ()),
    (b'schema = 1\ndescription = "d\n', "", 2, ()),
    (b'schema = 1\n[steps.a]\nphysics = "p"\n\nphysics = "q"\n', "steps.a.physics", 5, (3, 5)),
    (b'[steps.a]\nphysics = "p"\n[steps.b]\n[steps.a]\n', "steps.a", 4, (1, 4)),
    (b"description = d e\n", "", 1, ()),
    (b'display = ["m"\n', "", None, ()),
], ids=["no file", "not UTF-8", "a quoted text not closed", "a key set twice", "a table written twice",
        "a text not in quotes", "a list not closed"])
def test_a_declared_file_absent_not_text_or_no_toml_is_refused_at_the_file_its_line_said_once(
        tmp_path, written, path, line, lines):
    """Fails if a declared file that is not there, not UTF-8 text, or no TOML fails as a defect
    rather than a `DefinitionError` at the file; if a key or a table set twice is not said at that
    key with both its lines; or if the line a text breaks at is not carried as the problem's own
    (core.md § 2, "One TOML reader": "A text that is not TOML, a file that is not UTF-8, and a file
    that is not there are each a `DefinitionError` at the file"; "That line is the problem's own,
    `Problem.line`"; "A key or a table set twice is said at that key, with both its lines")."""
    file = tmp_path / "part.toml"
    if written is not None:
        file.write_bytes(written)
    with refused(DefinitionError, "definition-invalid", str(file)) as caught:
        load_toml(file, Part)
    (problem,) = caught.value.problems
    assert (problem.path, problem.line) == (path, line)
    held = problem.reason.values
    assert tuple(int(held[k][0].text) for k in ("first", "last") if k in held) == lines, str(problem.reason)


def test_one_reader_says_whether_a_file_femkit_writes_is_absent_reads_or_why_not(tmp_path):
    """Fails if a file femkit writes is not read by its one reader, telling a file that is not there
    from one that reads and from one that does not — no UTF-8 text, no JSON, or another shape, a
    file stating another `schema` among them — and saying why, never raising (core.md § 4: "read
    back by one reader, `read_record(file, model)`, never by a second. Its answer is one of three:
    the file is absent; it is read; or it does not read, and why")."""
    class Shaped(Model):
        schema_: Literal[1] = Field(alias="schema")
        word: str

    file = tmp_path / "record.json"
    assert not schema.read_record(file, Shaped).there
    for held, reads in (('{"schema": 1, "word": "w"}', True), ('{"schema": 2, "word": "w"}', False),
                        ("{", False), ('{"word": "w"}', False)):
        file.write_text(held)
        got = schema.read_record(file, Shaped)
        assert (got.there, got.reads, got.problem is None) == (True, reads, reads), held
    file.write_bytes(b'{"schema": 1, "word": "\xff"}')                    # no UTF-8 text: said, never raised
    got = schema.read_record(file, Shaped)
    assert (got.there, got.reads, got.problem is None) == (True, False, False)
    file.write_text('{"schema": 1, "word": "w"}')
    assert schema.read_record(file, Shaped).value.word == "w"


# ------------------------------------------------------------------ a moment for a name, a move, a zip (core.md §§ 1, 4)

def test_the_one_moment_for_a_name_is_utc_to_the_microsecond_and_an_operations_folder_takes_it():
    """Fails if `clock.moment_name` writes other than UTC to the microsecond, `%Y%m%dT%H%M%S.%fZ`,
    with no `:` — or an operation's folder is named by another form (core.md §§ 1, 6)."""
    from datetime import datetime, timedelta, timezone
    from femkit.core import clock
    from femkit.core.operations import OperationAddress
    moment = datetime(2026, 11, 30, 9, 1, 2, 345678, tzinfo=timezone(timedelta(hours=-7)))
    assert clock.moment_name(moment) == "20261130T160102.345678Z" and clock.from_name("20261130T160102.345678Z") == moment
    assert OperationAddress.at("x", moment).time == clock.moment_name(moment)


def test_an_operations_log_folder_names_its_one_subject_or_else_its_operation(tmp_path):
    """Fails if the log folder of an operation acting on several subjects is named by the first of
    them alone, as if it acted on that one — `project demos` placing two demos logged under one —
    rather than by the operation, its start record naming every subject; or one on a single subject
    is not named by it (core.md § 6; api.md § 4.4: "the log folder names what it acts on")."""
    from femkit.core.operations import Context, Plan, SilentObserver, Step, operation_dir, run_steps
    ctx = Context.from_process()
    two = Plan(operation="project.demos", subjects=("project-demos.a", "project-demos.b"),
               steps=(Step(id="one", describe="one"),))
    assert operation_dir(two, ctx.now()).parent.name == "project.demos"
    assert operation_dir(two.model_copy(update={"subjects": ("project-demos.a",)}), ctx.now()).parent.name == \
        "project-demos.a"
    assert operation_dir(two.model_copy(update={"subjects": ()}), ctx.now()).parent.name == "project.demos"
    _, where = run_steps(two, ctx, SilentObserver(), lambda step, where: ("done", None))
    assert EventLog.of(where).events()[0]["subjects"] == ["project-demos.a", "project-demos.b"]


def test_a_move_never_over_anything_never_across_file_systems(tmp_path):
    """Fails if `persist.move(…, replace=False)` moves a folder over a file or folder there, copies
    it, or moves it between file systems instead of refusing, `cross-device`, which `one_rename`
    finds before (core.md § 4)."""
    source = tmp_path / "a"
    (source / "in").mkdir(parents=True)
    (source / "in" / "f").write_text("x")
    (tmp_path / "taken").mkdir()
    with pytest.raises(FileExistsError):
        persist.move(source, tmp_path / "taken", replace=False)
    persist.move(source, tmp_path / "deep" / "b", replace=False)
    assert not source.exists() and (tmp_path / "deep" / "b" / "in" / "f").read_text() == "x"
    other = Path("/dev/shm")
    if not other.is_dir() or os.stat(other).st_dev == os.stat(tmp_path).st_dev:
        pytest.skip("no second file system here to move across")
    with refused(Refused, "cross-device"):
        persist.one_rename(tmp_path / "deep" / "b", other / "femkit-test-never-made" / "b")
    with refused(Refused, "cross-device"):
        persist.move(tmp_path / "deep" / "b", other / f"femkit-test-{os.getpid()}", replace=False)
    assert (tmp_path / "deep" / "b" / "in" / "f").exists()


def test_a_zip_is_stored_its_length_known_from_names_and_sizes_and_a_changed_file_ends_it(tmp_path):
    """Fails if `zip_stream` compresses an entry, makes a zip whose length is not `zip_size`'s or
    that a zip reader or `unzip` does not read whole, stores a link other than as one, sends a file
    shorter than measured as if whole rather than ending there, or a file longer than measured
    other than cut at its measured size and handed to `cut` — a file measured empty among them; or
    `read_stream` follows a link; or `write_stream(…, replace=False)` writes over a file there, or
    leaves a part of a stream that ended short (core.md § 4)."""
    import io
    import zipfile
    (tmp_path / "a.txt").write_bytes(b"x" * 5000)
    (tmp_path / "é.txt").write_bytes(b"y")
    os.symlink("a.txt", tmp_path / "link")
    entries = [persist.ZipEntry("p/a.txt", tmp_path / "a.txt", 5000), persist.ZipEntry("p/é.txt", tmp_path / "é.txt", 1),
               persist.ZipEntry("p/link", tmp_path / "link", link="a.txt")]
    persist.write_stream(tmp_path / "out.zip", persist.zip_stream(entries), replace=False)
    assert persist.zip_size(entries) == (tmp_path / "out.zip").stat().st_size
    zipped = zipfile.ZipFile(tmp_path / "out.zip")
    assert {i.compress_type for i in zipped.infolist()} == {zipfile.ZIP_STORED} and zipped.testzip() is None
    assert zipped.read("p/a.txt") == b"x" * 5000 and zipped.read("p/é.txt") == b"y" and zipped.read("p/link") == b"a.txt"
    assert (zipped.getinfo("p/link").external_attr >> 16) & 0o170000 == 0o120000
    if shutil.which("unzip"):
        subprocess.run(["unzip", "-q", str(tmp_path / "out.zip"), "-d", str(tmp_path / "un")], check=True)
        assert (tmp_path / "un" / "p" / "a.txt").read_bytes() == b"x" * 5000
        assert os.readlink(tmp_path / "un" / "p" / "link") == "a.txt"
    with pytest.raises(FileExistsError):
        persist.write_stream(tmp_path / "out.zip", iter([b"other"]), replace=False)
    assert zipfile.ZipFile(tmp_path / "out.zip").testzip() is None
    shorter = [persist.ZipEntry("a", tmp_path / "a.txt", 5001)]            # measured longer than it is now
    sent = io.BytesIO()
    with refused(PlanStale, "changed-since", str(tmp_path / "a.txt")):
        for block in persist.zip_stream(shorter):
            sent.write(block)
    assert sent.tell() < persist.zip_size(shorter)
    with refused(PlanStale, "changed-since"):
        persist.write_stream(tmp_path / "bad.zip", persist.zip_stream(shorter), replace=False)
    assert not (tmp_path / "bad.zip").exists() and not [p for p in tmp_path.iterdir() if p.name.startswith(".bad")]
    for size in (4999, 0):                                                   # it grew since it was measured
        grown, cut = [persist.ZipEntry("a", tmp_path / "a.txt", size)], []
        data = b"".join(persist.zip_stream(grown, lambda source, measured: cut.append((source, measured))))
        assert len(data) == persist.zip_size(grown) and cut == [(tmp_path / "a.txt", size)]
        assert zipfile.ZipFile(io.BytesIO(data)).read("a") == b"x" * size
    whole = []
    b"".join(persist.zip_stream(entries[:1], lambda source, measured: whole.append(source)))
    assert whole == []                                                       # a file as measured: never cut
    assert b"".join(persist.read_stream(tmp_path / "a.txt", 1000)) == b"x" * 5000
    with pytest.raises(OSError):
        list(persist.read_stream(tmp_path / "link"))


@pytest.mark.parametrize("value, unit, held", [
    (0.1, "1", Fraction(1, 10)),
    (1.602176634e-19, "C", Fraction("1.602176634e-19")),
    (12345678.9, "V", Fraction("12345678.9")),
    (12345678901234567890, "1", 12345678901234567890),
    (Fraction(123456789012345678901, 10**20), "m", Fraction(123456789012345678901, 10**20)),
    (Fraction(1, 3), "1", Fraction(1, 3)),
    (Complex(Fraction(3, 2), Fraction(-1, 4)), "V", (Fraction(3, 2), Fraction(-1, 4))),
    (Complex(Fraction(0), Fraction(1, 7)), "1", (Fraction(0), Fraction(1, 7))),
    (1.5 - 0.25j, "1", (Fraction(3, 2), Fraction(-1, 4))),
    (2e14, "Hz", Fraction(2 * 10**14)),
    (25000, "1", 25000)])
def test_the_one_writer_of_a_number_reads_back_as_exactly_the_number_held(value, unit, held):
    """Fails if the one writer of a number a person reads writes digits that do not read back as
    exactly the number held — a double as more or fewer digits than its shortest decimal, a
    rational with no decimal rounded, a whole number in anything but its plain digits, a complex
    number's parts otherwise than its real part, its sign and its imaginary part's size followed by
    `i` — or writes its unit otherwise than after a space, or a plain number's unit at all; a measured
    value whole by its value, 2e14 Hz, among them (core.md § 12: "Its digits always read back as
    exactly the number held"; "a whole number by its type, an `int`, such as a count, always in its
    plain digits, at any size"; "a complex number as its real part, then `+` or `-` and the size of
    its imaginary part, followed by `i`"; "A plain number's unit, `1`, is never written")."""
    written = number_text(value, unit)
    assert kit.number_read(written, unit, whole=isinstance(held, int)) == held
