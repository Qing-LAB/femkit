"""The canvas in a browser (web.md § 2.2): copies of a card share out its node's wires by the
person's rule — every wire on exactly one card at each end; a card carrying more than one of its
node's wires only when its node has fewer cards than wires, every card one before any takes a second;
of the assignments that keep to that, the one whose wires are shortest in all, chosen again as cards
move. Checked on the page as `serve` serves it, in a headless chromium driven through Playwright and
pytest-playwright — the web environment's opt-in test tooling, its browser inside the environment's
prefix (testing.md § 1; envs.md § 3.7) — skipping, naming what to do, where the tooling cannot serve
it."""

from __future__ import annotations

import itertools
import math
import os
import socket
import sys
from pathlib import Path

import pytest

from tests.kit import apply, copy_template, wait_until
from femkit import page, registry
from femkit.core import dirs
from femkit.core.schema import render
from femkit.server import protocol

#: The copied definition, and the cards whose inputs it feeds: the component's, and three rows of the
#: observables part's.
NODE, COMPONENT, OBSERVABLES = "project:definitions.interface", "component:slab", "observables:layer_potentials"
LOW, HIGH = f"{OBSERVABLES}:observables.potential_low", f"{OBSERVABLES}:observables.potential_high"

#: What puts the developer tools into the web environment (envs.md § 3.7): what a browser test that
#: finds them absent names.
TOOLS = "femkit env install web --with-dev-tools"
#: pytest-playwright's name among pytest's plugins: the one that gives the browser to the tests.
PLUGIN = "playwright"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def served(tmp_path):
    """The layered capacitor template as the project `slab`, and a server started on a free port serving
    it; the web tier's finalizer stops it after the test (testing.md § 2.2)."""
    copy_template(tmp_path / "projects", "layered_capacitor", "slab")
    port = free_port()
    outcome = apply("serve.start", port=port, tcp=True)
    assert outcome.ok(), outcome.text()
    return port, protocol.token_file(str(port)).read_text().strip()


@pytest.fixture
def tab(request, tmp_path):
    """A headless chromium's page, from pytest-playwright's browser type — chromium unless its own
    options say otherwise — found where the web environment's activation hook points Playwright, its
    prefix's `share/ms-playwright`, never downloaded here. Its home, caches and temporary files lie in
    the test's own folder. Skipped, naming what to do, where the tooling cannot serve it: a package or
    the browser absent — the command that adds them; a browser that cannot start — the launch's
    error, a prerequisite of the host, as on a cluster's login node (testing.md § 1)."""
    if not request.config.pluginmanager.hasplugin(PLUGIN):
        pytest.skip(f"the developer tools are not in this environment ({sys.prefix}): {TOOLS}")
    from playwright.sync_api import Error
    browser_type = request.getfixturevalue("browser_type")
    if not Path(browser_type.executable_path).exists():
        pytest.skip(f"no browser in this environment's prefix ({sys.prefix}): {TOOLS}")
    home = tmp_path / "browser-home"
    home.mkdir()
    env = {**os.environ, "HOME": str(home), "XDG_CONFIG_HOME": str(home / "config"),
           "XDG_CACHE_HOME": str(home / "cache"), "XDG_DATA_HOME": str(home / "data"), "TMPDIR": str(home)}
    try:
        browser = browser_type.launch(**{**request.getfixturevalue("browser_type_launch_args"), "env": env})
    except Error as exc:
        pytest.skip("the browser cannot start on this host, for want of what the host provides — the system's "
                    f"libraries a desktop browser needs: {str(exc).strip().splitlines()[0]}")
    context = browser.new_context(viewport={"width": 1600, "height": 900})   # a workstation's window, the
    yield context.new_page()                                                # canvas and its side column shown
    context.close()
    browser.close()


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


def settled(tab) -> dict:
    """The scene once two reads of it agree: every card dropped and every wire drawn where it now runs."""
    seen: list[dict] = []
    assert wait_until(lambda: seen.append(tab.evaluate(SCENE, NODE)) or (len(seen) > 1 and seen[-1] == seen[-2]),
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
    """Fails if, with two copies of a definition put beside two inputs of one card and the original
    beside another card — then a copy put far from every input — a wire plugs into no card's slot, or
    into slots of several cards, at either end; a card of the node stands idle while another carries two
    or more of its wires, or carries two while the node has cards enough; or the wires land other than
    on the assignment the rule names, the shortest in all — each copy taking the input beside it
    (web.md § 2.2, the person's rule: "Every wire attaches to exactly one card at each end. A card
    carries more than one of its node's wires only when its node has fewer cards than wires. Then
    every card carries at least one wire before any card takes a second. With enough cards, each card
    carries one wire. Among the assignments that hold to that, the one whose wires are shortest in all
    is chosen")."""
    port, token = served
    opened(tab, port, token)
    declared = page.load(registry.offered(registry.operations(), "page"), dirs.definitions())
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

    def row(address: str) -> dict:
        """Where the row of the object ``address`` stands on its card."""
        return tab.evaluate(
            "([id, name]) => { const rows = document.querySelectorAll("
            "'.react-flow__node[data-id=\"' + id + '\"] .graph__row');"
            "const r = [...rows].find(e => e.title && e.innerText.startsWith(name)).getBoundingClientRect();"
            "return {left: r.left, top: r.top, height: r.height}; }", [OBSERVABLES, address.rsplit(".", 1)[-1]])

    box = lambda id_: card(id_).bounding_box()                      # noqa: E731
    width = box(NODE)["width"]
    gap = box(NODE)["height"]               # a card's own height apart: beside, never over, what it feeds
    slab = box(COMPONENT)
    moved(NODE, slab["x"] - width - gap, slab["y"])
    low = made()
    at = row(LOW)
    moved(low, at["left"] - width - gap, at["top"] + at["height"] / 2)
    high = made()
    at = row(HIGH)
    moved(high, at["left"] - width - gap, at["top"] + at["height"] / 2)

    starts, count, drawn, least = shared_out(settled(tab))
    by_input = {key.split(">")[2]: c for key, c in starts.items()}
    assert (by_input[LOW], by_input[HIGH], by_input[COMPONENT]) == (low, high, NODE)
    assert sorted(count.values()) == [1, 1, 2]                    # four wires, three cards: each one, one two
    assert drawn == pytest.approx(least, abs=1)                   # within a pixel's rounding of the shortest

    # A third copy, put down far from every input: four cards, four wires — one each, the far one too.
    far = made()
    area = tab.locator(".graph__area").bounding_box()
    moved(far, area["x"] + area["width"] / 2, area["y"] + area["height"] - gap)
    starts, count, drawn, least = shared_out(settled(tab))
    assert count == {c: 1 for c in (NODE, low, high, far)}
    assert drawn == pytest.approx(least, abs=1)
