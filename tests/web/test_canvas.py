"""The canvas in a browser (web.md §§ 2.2, 7.6): copies of a card share out its node's wires by the
person's rule — every wire on exactly one card at each end; a card carrying more than one of its
node's wires only when its node has fewer cards than wires, every card one before any takes a second;
of the assignments that keep to that, the one whose wires are shortest in all, chosen again as cards
move; each card, the inspector's head, the master list and the job chooser say the words their
node or box gives and add none of their own — no engine, job, state's name, address or digest; and a
stage's card holds its words alone, with one connector each side, one wire joining two stages and a
click on it saying each file it carries.
Checked on the page as `serve` serves it, in a headless chromium driven through Playwright and
pytest-playwright — the web environment's opt-in test tooling, its browser inside the environment's
prefix (testing.md § 1; envs.md § 3.7) — skipping, naming what to do, where the tooling cannot serve
it."""

from __future__ import annotations

import itertools
import math
import re
from pathlib import Path
from urllib.parse import urlencode

import pytest

from tests import kit
from tests.kit import copy_template, server_started, tab, this_machine, wait_until  # noqa: F401 -- fixtures
from femkit import page, registry
from femkit.core import paths, view
from femkit.projects import door
from femkit.core.schema import render

#: The copied definition, and the cards whose scripts read it, each wired from it (models.md § 11.2):
#: the component's, and the two observables parts'.
NODE, COMPONENT = "project:definitions.interface", "component:slab"
POTENTIALS, ENERGIES = "observables:layer_potentials", "observables:layer_energies"


@pytest.fixture
def served(tmp_path):
    """The layered capacitor template as the project `slab`, its energies' script reading the interface
    too — three scripts reading it — and a server started on a free port serving it: its port and its
    token."""
    project = copy_template(tmp_path / "projects", "layered_capacitor", "slab")
    script = project / "observables" / "layer_energies" / "observe.py"
    script.write_text(script.read_text().replace("    regions = defs.engine.groups.low.regions",
                                                 "    regions = defs.engine.groups.low.regions, defs.interface"))
    return server_started()


def opened(tab, port: int, token: str) -> None:
    """The page opened with its token, on the project `slab`, once every card stands where it was placed."""
    tab.goto(f"http://127.0.0.1:{port}/#token={token}")
    tab.goto(f"http://127.0.0.1:{port}/#project=slab")
    tab.wait_for_function("() => !!document.querySelector('.graph--placed') && "
                          "document.querySelectorAll('.react-flow__node').length > 0", timeout=30_000)


#: Every card's box on the screen, by its id; the box of each card's slot, by the card and its handle;
#: and each drawn wire of a node: its key, where it starts and where it ends.
SCENE = r"""node => {
const box = (e) => { const r = e.getBoundingClientRect(); return {left: r.left, top: r.top, right: r.right, bottom: r.bottom}; };
const cards = {}, slots = {};
for (const n of document.querySelectorAll('.react-flow__node')) {
  cards[n.dataset.id] = box(n);
  for (const h of n.querySelectorAll('.react-flow__handle')) slots[n.dataset.id + '#' + h.dataset.handleid] = box(h);
}
const wires = [...document.querySelectorAll('.react-flow__edge')].filter(g => g.dataset.id.startsWith(node + '>')).map(g => {
  const p = g.querySelector('path.react-flow__edge-path'), m = p.getScreenCTM(), length = p.getTotalLength();
  const at = (s) => { const q = p.getPointAtLength(s); return [q.x * m.a + m.e, q.y * m.d + m.f]; };
  return {key: g.dataset.id, start: at(0), end: at(length)};
});
return {cards, slots, wires};
}"""


#: How far a point may lie outside a box and still be on it: the browser's rounding of a curve's end
#: against a box's edge, under a pixel.
ROUNDING = 0.5


def within(point: list[float], box: dict) -> bool:
    """Whether ``point`` lies on ``box``, its border included, within the rounding."""
    return (box["left"] - ROUNDING <= point[0] <= box["right"] + ROUNDING
            and box["top"] - ROUNDING <= point[1] <= box["bottom"] + ROUNDING)


def middle(box: dict) -> float:
    """The height of ``box``'s middle."""
    return (box["top"] + box["bottom"]) / 2


def settled(tab, script: str = SCENE, arg: str | None = NODE) -> dict:
    """What ``script`` reads of the scene once two reads of it agree: every card dropped and every wire
    drawn where it now runs."""
    seen: list[dict] = []
    assert wait_until(lambda: seen.append(tab.evaluate(script, arg)) or (len(seen) > 1 and seen[-1] == seen[-2]),
                      timeout=10)
    return seen[-1]


def card_at(slots: dict, point: list[float]) -> str | None:
    """The card a wire's end plugs into: the one card whose slot the point lies on — none where it lies
    on no card's slot, or on slots of several cards. Read by the slot, not by the card's box: cards stand
    where they are dragged, over one another too, and a point inside two cards' boxes still plugs into
    one card's slot."""
    on = {key.split("#", 1)[0] for key, box in slots.items() if within(point, box)}
    return on.pop() if len(on) == 1 else None


def card_of(cards: dict, address: str) -> str:
    """The card an address is drawn on — its own, or the part's it is a row of — its first card."""
    return max((c for c in cards if "~" not in c and (address == c or address.startswith(c + ":"))), key=len)


def length(cards: dict, slots: dict, card: str, end: list[float], other: str) -> float:
    """How long a wire runs from ``card``'s out slot to its other end, ``end`` on card ``other``: the gap
    between the edges the two cards turn to each other, none where they overlap, and the rise between the
    two slots (web.md § 2.2)."""
    p, q = cards[card], cards[other]
    l, r = (p, q) if p["left"] + p["right"] <= q["left"] + q["right"] else (q, p)
    return math.hypot(max(r["left"] - l["right"], 0), middle(slots[f"{card}#out"]) - end[1])


def shared_out(scene: dict) -> tuple[dict[str, str], dict[str, int], float, float]:
    """Each wire of ``NODE``'s by the card it starts on, each card's count of wires, the drawn wires'
    total length, and the least total of every assignment the rule allows — each wire one card of the
    node; a card more than one only where the wires outnumber the cards, then every card one at least."""
    cards, slots, wires = scene["cards"], scene["slots"], scene["wires"]
    own = sorted(c for c in cards if c.split("~")[0] == NODE)
    starts = {w["key"]: card_at(slots, w["start"]) for w in wires}
    others = {w["key"]: card_of(cards, w["key"].split(">")[2]) for w in wires}
    assert {w["key"]: card_at(slots, w["end"]) for w in wires} == others               # one card at its other end
    assert set(starts.values()) <= set(own)                                           # one card of the node at this one
    count = {c: list(starts.values()).count(c) for c in own}
    cost = lambda w, c: length(cards, slots, c, w["end"], others[w["key"]])          # noqa: E731
    drawn = sum(cost(w, starts[w["key"]]) for w in wires)
    n, k = len(wires), len(own)
    allowed = (taken for taken in itertools.product(own, repeat=n)
               if (len(set(taken)) == k if n >= k else len(set(taken)) == n))
    least = min(sum(cost(w, c) for w, c in zip(wires, taken)) for taken in allowed)
    return starts, count, drawn, least


def test_copies_share_out_their_nodes_wires_by_the_persons_rule(tab, served):
    """Fails if, with the original of a definition three scripts read put beside one card and a copy
    beside another — then a second copy beside the third, then one far from every card — a wire plugs
    into no card's slot, or into slots of several cards, at either end; a card of the node stands idle
    while another carries two or more of its wires, or carries two while the node has cards enough; or
    the wires land other than on the assignment the rule names, the shortest in all — each copy taking
    the card beside it
    (web.md § 2.2, the person's rule: "Every wire attaches to exactly one card at each end. A card
    carries more than one of its node's wires only when its node has fewer cards than wires. Then
    every card carries at least one wire before any card takes a second. With enough cards, each card
    carries one wire. Among the assignments that hold to that, the one whose wires are shortest in all
    is chosen")."""
    port, token = served
    opened(tab, port, token)
    declared = page.load(registry.offered(registry.operations(), "page"), paths.definitions())
    label = NODE.rsplit(".", 1)[-1]
    named = render(declared.says["labelled"], {"label": declared.controls["duplicate"].label, "value": label})

    def card(id_: str):
        return tab.locator(f'.react-flow__node[data-id="{id_}"]')

    def cards() -> list[str]:
        return tab.eval_on_selector_all(".react-flow__node", "nodes => nodes.map(n => n.dataset.id)")

    def made() -> str:
        """A copy of the node, put down by its first card's own button: the new card's id."""
        before = set(cards())
        card(NODE).locator(f'button[aria-label="{named}"]').click()
        assert wait_until(lambda: set(cards()) - before, timeout=10)
        (new,) = set(cards()) - before
        return new

    def moved(id_: str, x: float, y: float) -> None:
        """Card ``id_`` dragged by its title until its title's left end stands at (``x``, ``y``)."""
        at = card(id_).locator(".graph__name").bounding_box()
        held = (at["x"] + at["width"] / 2, at["y"] + at["height"] / 2)   # taken by its middle, as a hand takes it
        tab.mouse.move(*held)
        tab.mouse.down()
        tab.mouse.move(held[0] + x - at["x"], y, steps=8)                # a drag the page follows move by move
        tab.mouse.up()

    box = lambda id_: card(id_).bounding_box()                      # noqa: E731
    width = box(NODE)["width"]
    gap = box(NODE)["height"]               # a card's own height apart: beside, never over, what it feeds
    slab = box(COMPONENT)
    moved(NODE, slab["x"] - width - gap, slab["y"])
    potentials = made()
    at = box(POTENTIALS)
    moved(potentials, at["x"] - width - gap, at["y"] + at["height"] / 2)

    starts, count, drawn, least = shared_out(settled(tab))
    by_card = {key.split(">")[2]: c for key, c in starts.items()}
    assert by_card[COMPONENT] == NODE and by_card[POTENTIALS] == potentials
    assert sorted(count.values()) == [1, 2]                       # three wires, two cards: each one, one two
    assert drawn == pytest.approx(least, abs=1)                   # within a pixel's rounding of the shortest

    # A second copy beside the third card: three cards, three wires — one each.
    energies = made()
    at = box(ENERGIES)
    moved(energies, at["x"] - width - gap, at["y"] + at["height"] / 2)
    starts, count, drawn, least = shared_out(settled(tab))
    by_card = {key.split(">")[2]: c for key, c in starts.items()}
    assert (by_card[COMPONENT], by_card[POTENTIALS], by_card[ENERGIES]) == (NODE, potentials, energies)
    assert count == {c: 1 for c in (NODE, potentials, energies)}

    # A third copy, put down far from every card: four cards, three wires — each wire its own card.
    far = made()
    area = tab.locator(".graph__area").bounding_box()
    moved(far, area["x"] + area["width"] / 2, area["y"] + area["height"] - gap)
    starts, count, drawn, least = shared_out(settled(tab))
    assert sorted(count.values()) == [0, 1, 1, 1]
    assert drawn == pytest.approx(least, abs=1)


# ------------------------------------------------------------------ what the page says of a node (web.md § 7.6)

#: Each card's text, by its node's address; each option of the chooser labelled ``label``; the inspector's
#: head and its list of what the node is made from; and each master-list entry's text and hover — each as
#: its elements hold it, every piece apart, whatever a style does to its case.
SAID = r"""label => {
const text = (e) => {
  if (!e) return null;
  const walk = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), out = [];
  while (walk.nextNode()) out.push(walk.currentNode.textContent);
  return out.join(' ');
};
const cards = {};
for (const n of document.querySelectorAll('.react-flow__node')) cards[n.dataset.id] = text(n);
const chooser = [...document.querySelectorAll('label.context')].find(l => l.querySelector('.context__label')?.textContent === label);
return {cards, choices: chooser ? [...chooser.querySelectorAll('option')].map(o => o.textContent) : [],
        head: text(document.querySelector('.inspector__head')), made: text(document.querySelector('.inspector__made')),
        listed: [...document.querySelectorAll('.parts .entry')].map(e => [text(e), e.title || ''])};
}"""


def read(tab, port: int, at: dict, ready: str, script: str = SAID) -> dict:
    """The page loaded afresh at the state ``at``, once ``ready`` holds and every card is placed: what it
    says, or what ``script`` reads of it."""
    tab.goto("about:blank")
    tab.goto(f"http://127.0.0.1:{port}/#{urlencode(at)}")
    tab.wait_for_function(f"() => !!document.querySelector('.graph--placed') && ({ready})", timeout=30_000)
    return tab.evaluate(script, "job")


def test_the_page_draws_each_nodes_words_and_adds_none(tab, this_machine, tmp_path):
    """Fails if the words the server gives a node or a box to say — its word, its facts, a box's label —
    hold an identifier of its answer: the engine, a job's folder name, a state's name, an address or a
    stage's or a case's ID; or if a card, a job's choice or a master-list entry says one, which its node
    or box does not give, or a card leaves out its node's word or a fact's value; or the inspector's
    head says other than the word with the state's name beside it, or names the node's address; or what
    a stage is made from is listed by addresses (web.md § 7.6: "The server says what a card says. The
    page draws it and adds nothing"; "No identifier stands in a text a person reads"; § 2.2: "No card
    shows the engine or the job"; api.md § 4.4: the state's name "stands in the inspector alone, beside
    the word"). Every identifier is one the API's own answer holds."""
    project, study = "laplace_square", "potential_distribution"
    folder = copy_template(tmp_path / "projects", project)
    outcome = kit.apply("study.prep", project=project, study=study, engine="elmer")
    flow = kit.run("study.flow", project=project, study=study, engine="elmer").graph
    geometry = next(n for n in flow.nodes if n.kind == "geometry")
    kit.finished_run(door.stage_folder(kit.opened(folder), study, "local", *geometry.address.split("/")[-2:]))
    flow = kit.run("study.flow", project=project, study=study, engine="elmer").graph
    graph = kit.run("project.graph", project=project, study=study).graph
    port, token = server_started()
    tab.goto(f"http://127.0.0.1:{port}/#token={token}")
    words = set(view.Shows.__args__)
    jobs = {Path(j.job).name for j in outcome.jobs} - {b.label for b in flow.boxes}
    addresses = {n.address for g in (flow, graph) for n in g.nodes if ":" in n.address}
    states = {x.state for g in (flow, graph) for x in (*g.nodes, *g.boxes) if x.state} - words
    engines = {n.engine for n in flow.nodes if n.engine}
    ids = {a.rsplit("/", 1)[-1][:12] for a in addresses if a.startswith("stage:")} | {c[:12] for c in outcome.added}
    forbidden = lambda said: [w for w in (*addresses, *jobs, *states, *engines, *ids) if w in said]  # noqa: E731
    plain = lambda value: value.replace("`", "")                                             # noqa: E731
    given = [(n.address, w) for g in (flow, graph) for n in g.nodes if n.family != "object"     # each card's node
             for w in (n.shows or "", *(f.value for f in n.facts))]
    wrong: list = [(at, "the server's", w) for at, said in given + [(b.address, b.label) for b in flow.boxes]
                   for w in forbidden(said)]

    def cards(said: dict, nodes: dict) -> None:
        for at, text in said["cards"].items():
            node = nodes[at.split("~")[0]]
            wrong.extend((at, "added", w) for w in forbidden(text))
            wrong.extend((at, "missing", w) for w in [*filter(None, [node.shows]), *(plain(f.value) for f in node.facts)]
                         if w not in text)

    runs = {"workspace": "runs", "project": project, "study": study, "engine": "elmer", "machine": "local"}
    by_stage = {n.address: n for n in flow.nodes}
    for box in flow.boxes:
        said = read(tab, port, {**runs, "job": box.address}, "document.querySelectorAll('.react-flow__node').length > 0")
        cards(said, by_stage)
        wrong.extend(("job chooser", "added", w) for c in said["choices"] for w in forbidden(c))
    solve = next(n for n in flow.nodes if n.kind == "solve")
    box = next(b for b in flow.boxes if solve.address in b.members)
    said = read(tab, port, {**runs, "job": box.address, "selected": solve.address},
                "!!document.querySelector('.inspector__made')")
    wrong.extend(("inspector", "missing", w) for w in (solve.shows, solve.state) if w not in said["head"])
    wrong.extend(("inspector", "added", w) for w in forbidden(said["head"]) + forbidden(said["made"]) if w != solve.state)
    by_part = {n.address: n for n in graph.nodes}
    said = read(tab, port, {"project": project, "study": study}, "document.querySelectorAll('.parts .entry').length > 0")
    cards(said, by_part)
    wrong.extend(("master list", "added", w) for text, hover in said["listed"] for w in forbidden(text + " " + hover))
    physics = by_part["physics:electrostatics"]
    said = read(tab, port, {"project": project, "study": study, "selected": physics.address},
                "!!document.querySelector('.inspector__head')")
    wrong.extend(("a part's inspector", "missing", w) for w in (physics.shows, physics.state) if w not in said["head"])
    wrong.extend(("a part's inspector", "added", w) for w in forbidden(said["head"]) if w != physics.state)
    assert wrong == []


#: Each card's box, how many rows it holds, and each of its connectors' box, the edge it stands on and its
#: side, by the card's id; the box of each card's connector, by the card and its handle; and each drawn
#: wire: where it starts and ends, the colour key it wears, and a point of it a click reaches.
STAGES = r"""() => {
const box = (e) => { const r = e.getBoundingClientRect(); return {left: r.left, top: r.top, right: r.right, bottom: r.bottom}; };
const edge = (h) => h.classList.contains('react-flow__handle-left') ? 'left'
                  : h.classList.contains('react-flow__handle-right') ? 'right' : 'other';
const cards = {}, slots = {};
for (const n of document.querySelectorAll('.react-flow__node')) {
  const handles = [...n.querySelectorAll('.react-flow__handle')];
  cards[n.dataset.id] = {box: box(n), rows: n.querySelectorAll('.graph__row').length,
                         connectors: handles.map(h => ({box: box(h), edge: edge(h), side: h.classList.contains('target') ? 'in' : 'out'}))};
  for (const h of handles) slots[n.dataset.id + '#' + h.dataset.handleid] = box(h);
}
const wires = [...document.querySelectorAll('.react-flow__edge')].map(g => {
  const p = g.querySelector('path.react-flow__edge-path'), m = p.getScreenCTM(), length = p.getTotalLength();
  const at = (s) => { const q = p.getPointAtLength(s); return [q.x * m.a + m.e, q.y * m.d + m.f]; };
  // A point a click on it reaches, sought from its middle outward, a twentieth of its length at a step —
  // a long wire runs behind the cards it passes: a wire on top, no card over it, and this wire among
  // those under it, every one of which the click picks.
  const under = ([x, y]) => document.elementsFromPoint(x, y).map(e => e.closest('.react-flow__edge'));
  const press = Array.from({length: 19}, (_, i) => 0.5 + (i % 2 ? -1 : 1) * Math.ceil(i / 2) / 20).map(f => at(f * length))
    .find(point => { const hit = under(point); return !!hit[0] && hit.includes(g); }) ?? null;
  return {carries: g.querySelector('[data-wire]')?.getAttribute('data-wire') ?? null, start: at(0), end: at(length), press};
});
return {cards, slots, wires};
}"""


#: A wide screen's window: a job's stages in view whole at the readable size, so each wire can be
#: clicked — in a narrower one the drawing opens at that size on its start, and the person pans (web.md § 2.2).
WIDE = {"width": 2560, "height": 900}


def centre(box: dict) -> list[float]:
    """The middle of ``box``."""
    return [(box["left"] + box["right"]) / 2, middle(box)]


def test_a_stage_card_has_one_connector_each_side_and_one_wire_joins_two_stages(tab, this_machine, tmp_path):
    """Fails if a stage's card in Runs gives a port a row of its own — a row with no words, so the card
    reads blank under its title; draws more than one connector on a side, or one no wire reaches, or one
    off its card; draws two wires between one pair of stages, or a wire its job does not have, or leaves
    one out; colours a wire carrying several types as one of them, or one carrying a single type other
    than that type's; or a click on a wire carrying several files says fewer than one sentence for each
    (web.md § 2.2: "one connector on each side at most"; "A side no wire reaches has none"; "One wire
    joins two stages, however many files flow from one to the other"; "A click on it says each file it
    carries"; "A curve that carries more than one type … is drawn in the plain wire colour"; the person,
    2026-12-14, of a dot for each file, several wired to the same card: "this is confusing")."""
    project, study = "laplace_square", "potential_distribution"
    copy_template(tmp_path / "projects", project)
    kit.apply("study.prep", project=project, study=study, engine="elmer")
    flow = kit.run("study.flow", project=project, study=study, engine="elmer").graph
    port, token = server_started()
    tab.set_viewport_size(WIDE)
    tab.goto(f"http://127.0.0.1:{port}/#token={token}")
    runs = {"workspace": "runs", "project": project, "study": study, "engine": "elmer", "machine": "local"}
    label = {n.address: n.label for n in flow.nodes}
    wrong: list = []
    for box in flow.boxes:
        # The job's wires, as Runs draws them: each into a stage of the job, by the stages it joins.
        pairs: dict[tuple[str, str], set[str]] = {}
        for w in flow.wires:
            if w.target in box.members and w.source != w.target:
                pairs.setdefault((w.source, w.target), set()).add(w.type)
        read(tab, port, {**runs, "job": box.address}, "document.querySelectorAll('.react-flow__node').length > 0")
        drawn = settled(tab, STAGES, None)
        cards, slots = drawn["cards"], drawn["slots"]
        for at, card in cards.items():
            dots = card["connectors"]
            sides = sorted(d["side"] for d in dots)
            wanted = sorted({"in" for _, b in pairs if b == at} | {"out" for a, _ in pairs if a == at})
            wrong += [(at, "rows", card["rows"])] if card["rows"] else []
            wrong += [(at, "connectors", sides, wanted)] if sides != wanted else []
            wrong += [(at, "off its card", d) for d in dots if d["edge"] == "other" or not within(centre(d["box"]), card["box"])]
        joined = [(card_at(slots, w["start"]), card_at(slots, w["end"])) for w in drawn["wires"]]
        if sorted(joined, key=str) != sorted(pairs, key=str):
            wrong.append((box.address, "wires", sorted(joined, key=str), sorted(pairs, key=str)))
        for w, pair in zip(drawn["wires"], joined):
            types = pairs.get(pair, set())
            colour = next(iter(types)) if len(types) == 1 else None
            wrong += [(pair, "colour", w["carries"], colour)] if w["carries"] != colour else []
            if len(types) < 2:
                continue
            if w["press"] is None:
                wrong.append((pair, "no point a click reaches"))
                continue
            tab.mouse.click(*w["press"])
            tab.wait_for_function("() => document.querySelectorAll('.graph__tip--shown .graph__tip-line').length > 0",
                                  timeout=10_000)
            said = tab.locator(".graph__tip-line").all_inner_texts()
            each = [x for x in said if label[pair[0]] in x and label[pair[1]] in x]
            wrong += [(pair, "said", said, sorted(types))] if len(each) < len(types) else []
            tab.mouse.click(*w["press"])                                  # a second click lets it go
    assert wrong == []


#: The canvas's box, and each card's, by the card's id.
VIEW = r"""() => {
const box = (e) => { const r = e.getBoundingClientRect(); return {left: r.left, top: r.top, right: r.right, bottom: r.bottom}; };
const cards = {};
for (const n of document.querySelectorAll('.react-flow__node')) cards[n.dataset.id] = box(n);
return {area: box(document.querySelector('.graph__area')), cards};
}"""


def test_each_job_is_a_drawing_of_its_own(tab, this_machine, tmp_path):
    """Fails if a job chosen in Runs that was not drawn before stands with a card out of view — the last
    job's view kept, not fitted; or, coming back to a job, a card the person moved stands elsewhere than
    where they left it (web.md § 2.2: "A job chosen that was not drawn before is a first draw, so every
    card of it stands in view. Coming back to a drawing finds its cards, its copies and its view where
    the person left them"; the job chooser's choice drawn after the geometry's kept the geometry's view,
    its cards past the canvas's edge)."""
    project, study = "laplace_square", "potential_distribution"
    copy_template(tmp_path / "projects", project)
    kit.apply("study.prep", project=project, study=study, engine="elmer")
    flow = kit.run("study.flow", project=project, study=study, engine="elmer").graph
    shared = next(b for b in flow.boxes if b.kind == "shared")
    case = next(b for b in flow.boxes if b.kind != "shared")
    # A job's drawing: its stages, and once each stage of another job they read.
    drawing = lambda box: sorted(set(box.members) | {w.source for w in flow.wires if w.target in box.members})  # noqa: E731
    port, token = server_started()
    tab.set_viewport_size(WIDE)
    tab.goto(f"http://127.0.0.1:{port}/#token={token}")
    runs = {"workspace": "runs", "project": project, "study": study, "engine": "elmer", "machine": "local"}
    read(tab, port, {**runs, "job": shared.address}, "document.querySelectorAll('.react-flow__node').length > 0")
    chooser = tab.locator("label.context", has=tab.locator(".context__label", has_text=re.compile(r"^job$", re.I)))

    def chosen(box) -> dict:
        """The job ``box`` chosen in the header: its drawing, its cards alone, once placed and still."""
        chooser.locator("select").select_option(box.address)
        tab.wait_for_function(
            "ids => !!document.querySelector('.graph--placed') && "
            "[...document.querySelectorAll('.react-flow__node')].map(n => n.dataset.id).sort().join('\\n') === ids.join('\\n')",
            arg=drawing(box))
        return settled(tab, VIEW, None)

    view = chosen(case)
    assert [c for c, b in view["cards"].items() if not (within([b["left"], b["top"]], view["area"])
                                                     and within([b["right"], b["bottom"]], view["area"]))] == []

    # One card moved down by its own height, the other job chosen, then this one again.
    mesh = next(n.address for n in flow.nodes if n.address in case.members and n.kind == "mesh")
    name = tab.locator(f'.react-flow__node[data-id="{mesh}"] .graph__name').bounding_box()
    held = (name["x"] + name["width"] / 2, name["y"] + name["height"] / 2)
    drop = view["cards"][mesh]["bottom"] - view["cards"][mesh]["top"]
    tab.mouse.move(*held)
    tab.mouse.down()
    tab.mouse.move(held[0], held[1] + drop, steps=8)
    tab.mouse.up()
    left = settled(tab, VIEW, None)["cards"][mesh]
    chosen(shared)
    back = chosen(case)["cards"][mesh]
    assert back == pytest.approx(left, abs=1)
