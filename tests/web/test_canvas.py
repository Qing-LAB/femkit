"""The canvas in a browser (web.md § 2.2): copies of a card share out its node's wires by the
person's rule — every wire on exactly one card at each end; a card carrying more than one of its
node's wires only when its node has fewer cards than wires, every card one before any takes a second;
of the assignments that keep to that, the one whose wires are shortest in all, chosen again as cards
move. Checked on the page as `serve` serves it, in the web environment's own Firefox, driven through
Selenium by the environment's own geckodriver — nothing downloaded, nothing of the person's touched."""

from __future__ import annotations

import itertools
import math
import os
import socket
import sys
from pathlib import Path

import pytest

from tests.kit import apply, copy_template
from femkit import page, registry
from femkit.core.process import end
from femkit.server import protocol

#: The copied definition, and the cards whose inputs it feeds: the component's, and three rows of the
#: observables part's.
NODE, COMPONENT, OBSERVABLES = "project:definitions.interface", "component:slab", "observables:layer_potentials"
LOW, HIGH = f"{OBSERVABLES}:observables.potential_low", f"{OBSERVABLES}:observables.potential_high"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def served(tmp_path):
    """The layered capacitor template as the project `slab`, and a server started on a free port serving
    it; its processes ended after the test."""
    copy_template(tmp_path / "projects", "layered_capacitor", "slab")
    port = free_port()
    outcome = apply("serve.start", port=port, tcp=True)
    assert outcome.ok(), outcome.text()
    yield port, protocol.token_file(str(port)).read_text().strip()
    p = protocol.read_pidfile(protocol.pidfile(str(port)))
    if p is not None:
        for who in (p.child, p.supervisor):
            if who is not None:
                end(who, grace=2)


@pytest.fixture
def browser(tmp_path, monkeypatch):
    """Firefox, headless, from the web environment's own `firefox`, driven by its own `geckodriver`
    — both beside the Python this tier runs on, never found on PATH (where the tier's tripwires stand)
    nor fetched: Selenium Manager is never asked, and kept offline were it asked. Its home, caches and
    profile lie in the test's own folder."""
    # Written against a draft the person withdrew (Firefox and Selenium); the developer tools are
    # Playwright and its Chromium, opt-in in the web environment, and this test is rewritten on them
    # with F (plan § 4, F; ADR 0030) — until then it says so, rather than failing on a missing module.
    pytest.skip("the developer tools are not built yet: this test is rewritten on Playwright with F "
                "(plan § 4, F), then run after `femkit env install web --with-dev-tools`")
    from selenium import webdriver
    from selenium.webdriver.firefox.service import Service
    held = Path(sys.executable).parent
    home = tmp_path / "browser-home"
    home.mkdir()
    monkeypatch.setenv("SE_OFFLINE", "true")
    env = {**os.environ, "HOME": str(home), "XDG_CONFIG_HOME": str(home / "config"),
           "XDG_CACHE_HOME": str(home / "cache"), "XDG_DATA_HOME": str(home / "data"), "TMPDIR": str(home),
           "MOZ_HEADLESS": "1"}
    options = webdriver.FirefoxOptions()
    options.binary_location = str(held / "firefox")
    options.add_argument("-headless")
    driver = webdriver.Firefox(options=options, service=Service(executable_path=str(held / "geckodriver"), env=env))
    driver.set_window_size(1600, 900)       # a workstation's window, the canvas and its side column both shown
    yield driver
    driver.quit()


def opened(driver, port: int, token: str) -> None:
    """The page opened with its token, on the project `slab`, once every card stands where it was placed."""
    from selenium.webdriver.support.ui import WebDriverWait
    driver.get(f"http://127.0.0.1:{port}/#token={token}")
    driver.get(f"http://127.0.0.1:{port}/#project=slab")
    WebDriverWait(driver, 30).until(lambda d: d.execute_script(
        "return !!document.querySelector('.graph--placed') && document.querySelectorAll('.react-flow__node').length > 0"))


#: Every card's box on the screen, by its id; the height of each card's slot by its handle; and each
#: drawn wire of a node: its key, where it starts and where it ends.
SCENE = r"""
const node = arguments[0];
const box = (e) => { const r = e.getBoundingClientRect(); return {left: r.left, top: r.top, right: r.right, bottom: r.bottom}; };
const cards = {}, slots = {};
for (const n of document.querySelectorAll('.react-flow__node')) {
  cards[n.dataset.id] = box(n);
  for (const h of n.querySelectorAll('.react-flow__handle')) {
    const r = h.getBoundingClientRect();
    slots[n.dataset.id + '#' + h.dataset.handleid] = r.top + r.height / 2;
  }
}
const wires = [...document.querySelectorAll('.react-flow__edge')].filter(g => g.dataset.id.startsWith(node + '>')).map(g => {
  const p = g.querySelector('path.react-flow__edge-path'), m = p.getScreenCTM(), length = p.getTotalLength();
  const at = (s) => { const q = p.getPointAtLength(s); return [q.x * m.a + m.e, q.y * m.d + m.f]; };
  return {key: g.dataset.id, start: at(0), end: at(length)};
});
return {cards, slots, wires};
"""


def within(point: list[float], box: dict) -> bool:
    """Whether ``point`` lies inside ``box``, its border included."""
    return box["left"] <= point[0] <= box["right"] and box["top"] <= point[1] <= box["bottom"]


def settled(driver) -> dict:
    """The scene once two reads of it agree: every card dropped and every wire drawn where it now runs."""
    from selenium.webdriver.support.ui import WebDriverWait
    seen: list[dict] = []
    WebDriverWait(driver, 10).until(lambda d: seen.append(d.execute_script(SCENE, NODE)) or
                                    (len(seen) > 1 and seen[-1] == seen[-2]))
    return seen[-1]


def card_at(cards: dict, point: list[float]) -> str | None:
    """The card a point of a wire lies on; none where it lies on no card or on several."""
    on = [c for c, box in cards.items() if within(point, box)]
    return on[0] if len(on) == 1 else None


def card_of(cards: dict, address: str) -> str:
    """The card an address is drawn on — its own, or the part's it is a row of — its first card."""
    return max((c for c in cards if "~" not in c and (address == c or address.startswith(c + ":"))), key=len)


def length(cards: dict, slots: dict, card: str, end: list[float], other: str) -> float:
    """How long a wire runs from ``card``'s out slot to its other end, ``end`` on card ``other``: the gap
    between the edges the two cards turn to each other, none where they overlap, and the rise between the
    two slots (web.md § 2.2)."""
    p, q = cards[card], cards[other]
    l, r = (p, q) if p["left"] + p["right"] <= q["left"] + q["right"] else (q, p)
    return math.hypot(max(r["left"] - l["right"], 0), slots[f"{card}#out"] - end[1])


def shared_out(scene: dict) -> tuple[dict[str, str], dict[str, int], float, float]:
    """Each wire of ``NODE``'s by the card it starts on, each card's count of wires, the drawn wires'
    total length, and the least total of every assignment the rule allows — each wire one card of the
    node; a card more than one only where the wires outnumber the cards, then every card one at least."""
    cards, slots, wires = scene["cards"], scene["slots"], scene["wires"]
    own = sorted(c for c in cards if c.split("~")[0] == NODE)
    starts = {w["key"]: card_at(cards, w["start"]) for w in wires}
    others = {w["key"]: card_of(cards, w["key"].split(">")[2]) for w in wires}
    assert {w["key"]: card_at(cards, w["end"]) for w in wires} == others               # one card at its other end
    assert set(starts.values()) <= set(own)                                           # one card of the node at this one
    count = {c: list(starts.values()).count(c) for c in own}
    cost = lambda w, c: length(cards, slots, c, w["end"], others[w["key"]])          # noqa: E731
    drawn = sum(cost(w, starts[w["key"]]) for w in wires)
    n, k = len(wires), len(own)
    allowed = (taken for taken in itertools.product(own, repeat=n)
               if (len(set(taken)) == k if n >= k else len(set(taken)) == n))
    least = min(sum(cost(w, c) for w, c in zip(wires, taken)) for taken in allowed)
    return starts, count, drawn, least


def test_copies_share_out_their_nodes_wires_by_the_persons_rule(served, browser):
    """Fails if, with two copies of a definition put beside two inputs of one card and the original
    beside another card — then a copy put far from every input — a wire ends on no card, or on several,
    at either end; a card of the node stands idle while another carries two or more of its wires, or
    carries two while the node has cards enough; or the wires land other than on the assignment the rule
    names, the shortest in all — each copy taking the input beside it (web.md § 2.2: "every wire attaches
    to exactly one card at each end; a card carries more than one of its node's wires only when its node
    has fewer cards than wires — then every card carries at least one before any card takes a second —
    and with enough cards, one wire per card; among the assignments that hold to that, the one whose
    wires are shortest in all")."""
    from selenium.webdriver.common.action_chains import ActionChains
    from selenium.webdriver.common.by import By
    port, token = served
    driver = browser
    opened(driver, port, token)
    duplicate = page.load(registry.offered(registry.operations(), "page")).controls["duplicate"].label
    label = NODE.rsplit(".", 1)[-1]

    def card(id_: str):
        return driver.find_element(By.CSS_SELECTOR, f'.react-flow__node[data-id="{id_}"]')

    def made() -> str:
        """A copy of the node, put down by its first card's own button: the new card's id."""
        before = {e.get_attribute("data-id") for e in driver.find_elements(By.CSS_SELECTOR, ".react-flow__node")}
        card(NODE).find_element(By.CSS_SELECTOR, f'button[aria-label="{duplicate}: {label}"]').click()
        return next(i for e in driver.find_elements(By.CSS_SELECTOR, ".react-flow__node")
                    if (i := e.get_attribute("data-id")) not in before)

    def moved(id_: str, x: float, y: float) -> None:
        """Card ``id_`` dragged by its title until its title's left end stands at (``x``, ``y``)."""
        title = card(id_).find_element(By.CSS_SELECTOR, ".graph__name")
        at = title.rect
        steps = 8                           # a drag the page follows move by move, as a hand's is
        chain = ActionChains(driver).move_to_element(title).click_and_hold()
        dx, dy = x - at["x"], y - (at["y"] + at["height"] / 2)
        for _ in range(steps):
            chain.move_by_offset(dx / steps, dy / steps)
        chain.release().perform()

    def row(address: str) -> dict:
        """Where the row of the object ``address`` stands on its card."""
        return driver.execute_script(
            "const rows = document.querySelectorAll('.react-flow__node[data-id=\"' + arguments[0] + '\"] .graph__row');"
            "const r = [...rows]"
            ".find(e => e.title && e.innerText.startsWith(arguments[1])).getBoundingClientRect();"
            "return {left: r.left, top: r.top, height: r.height};", OBSERVABLES, address.rsplit(".", 1)[-1])

    width = card(NODE).rect["width"]
    gap = card(NODE).rect["height"]         # a card's own height apart: beside, never over, what it feeds
    slab = card(COMPONENT).rect
    moved(NODE, slab["x"] - width - gap, slab["y"])
    low = made()
    at = row(LOW)
    moved(low, at["left"] - width - gap, at["top"] + at["height"] / 2)
    high = made()
    at = row(HIGH)
    moved(high, at["left"] - width - gap, at["top"] + at["height"] / 2)

    starts, count, drawn, least = shared_out(settled(driver))
    by_input = {key.split(">")[2]: c for key, c in starts.items()}
    assert (by_input[LOW], by_input[HIGH], by_input[COMPONENT]) == (low, high, NODE)
    assert sorted(count.values()) == [1, 1, 2]                    # four wires, three cards: each one, one two
    assert drawn == pytest.approx(least, abs=1)                   # within a pixel's rounding of the shortest

    # A third copy, put down far from every input: four cards, four wires — one each, the far one too.
    far = made()
    area = driver.find_element(By.CSS_SELECTOR, ".graph__area").rect
    moved(far, area["x"] + area["width"] / 2, area["y"] + area["height"] - gap)
    starts, count, drawn, least = shared_out(settled(driver))
    assert count == {c: 1 for c in (NODE, low, high, far)}
    assert drawn == pytest.approx(least, abs=1)
