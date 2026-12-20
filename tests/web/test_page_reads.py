"""The page's documents (web.md § 9.1): each read once for its request, held in the one store and shared
by every part that shows it — the canvas, a panel, a chooser — read again whole only when its request
changes, after an action ended and at a press of the workspace's Refresh, and checked by the tag its
answer carries when the page is shown again and while its answer says it is live (api.md § 2.3; web.md
§ 1). Checked on the page as `serve` serves it, in a headless chromium, by the reads it sends: each
request to a document's read route, by its operation and its request, with the tag it is sent with, as
the browser sends it, and each answer, with its status and its tag."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from tests import kit
from tests.kit import laplace, server_started, sleeper, tab, this_machine, wait_until  # noqa: F401 -- fixtures
from femkit import page, registry
from femkit.core import paths
from femkit.definitions import theme as themes

PROJECT, STUDY = "laplace_square", "potential_distribution"
#: Runs, on the Laplace square's study in Elmer: the address the page opens at.
RUNS = f"workspace=runs&project={PROJECT}&study={STUDY}&engine=elmer"
#: The longest the page's reads may take to settle, in seconds: a bound, never a wait.
SETTLES = 60


def declared() -> page.Page:
    """The page declaration the server serves."""
    return page.load(registry.offered(registry.operations(), "page"), paths.definitions())


def interval(name: str) -> float:
    """A wait of the theme's, `motion.timing`, in seconds (web.md § 10.1)."""
    return themes.load(paths.definitions()).motion.timing[name] / 1000


class Reads:
    """Every request the page sends to a document's read route, and each answer, in the order the browser
    sent and finished them: by its operation — each workspace's and panel's `document`, each context's
    `choices`, as the declaration names them — and its request; each request with the tag it was sent
    with to be checked, none for a whole read, and each answer with its status and the tag it carries,
    each in the header the bundle names to the page (web.md §§ 1, 8.1)."""

    def __init__(self, tab, p: page.Page):
        names = ({w.document for w in p.workspaces if w.document}
                 | {x.document for w in p.workspaces for x in w.panels if x.document}
                 | {c.choices for c in p.context if c.choices})
        self.routes = {p.addresses.served(n, False)["run"]: n for n in names}
        self.said = page.spoken()["tag"]                        # the headers a tag travels in (web.md § 8.1)
        self.seen: list[tuple[str, str, str, object]] = []     # sent or answered, the operation, the request, its own
        self.answers: dict[int, tuple[int | None, str | None, dict]] = {}
        tab.on("request", lambda r: self._seen("sent", r))
        tab.on("requestfinished", lambda r: self._seen("answered", r))
        tab.on("requestfailed", lambda r: self._seen("answered", r))

    def _seen(self, what: str, r) -> None:
        op = self.routes.get(urlsplit(r.url).path) if r.method == "POST" else None
        if op is not None:
            self.seen.append((what, op, json.dumps(json.loads(r.post_data or "{}"), sort_keys=True), r))

    def tag(self, r) -> str | None:
        """The tag a request was sent with, to be checked by; none for a whole read."""
        return r.headers.get(self.said["check"].lower())

    def answer(self, r) -> tuple[int | None, str | None, dict]:
        """An answer's status, the tag it carries and, for a result, 200, its body; none for a request that
        failed."""
        if id(r) not in self.answers:
            response = r.response()
            self.answers[id(r)] = (None, None, {}) if response is None else (
                response.status, response.headers.get(self.said["answer"].lower()),
                response.json() if response.status == 200 else {})
        return self.answers[id(r)]

    def sent(self, since: int = 0) -> Counter:
        """Each whole read sent since the ``since``-th thing seen — sent with no tag — by its operation and
        its request, counted."""
        return Counter((op, req) for what, op, req, r in self.seen[since:] if what == "sent" and self.tag(r) is None)

    def checks(self, since: int = 0) -> Counter:
        """Each check sent since the ``since``-th thing seen, by its operation, its request and the tag it
        was sent with, counted."""
        return Counter((op, req, self.tag(r)) for what, op, req, r in self.seen[since:]
                       if what == "sent" and self.tag(r) is not None)

    def held(self, op: str, req: str, before: int) -> str | None:
        """The tag the last answer of ``op`` for ``req`` finished before the ``before``-th thing seen
        carries: what the page holds for it."""
        tags = [self.answer(r)[1] for what, o, q, r in self.seen[:before] if (what, o, q) == ("answered", op, req)]
        return next((t for t in reversed(tags) if t is not None), None)

    def pending(self) -> int:
        return sum(1 if what == "sent" else -1 for what, *_ in self.seen)

    def live(self, op: str) -> list[tuple[int, bool | None]]:
        """Each answer of ``op`` with a result, 200, by where it finished among what was seen, with what its
        result says of being live."""
        return [(at, self.answer(r)[2].get("result", {}).get("live")) for at, (what, name, _, r) in enumerate(self.seen)
                if what == "answered" and name == op and self.answer(r)[0] == 200]


def until(tab, check, within: float) -> bool:
    """Whether ``check()`` came true within ``within`` seconds, the browser's events taken in meanwhile:
    Playwright hands them over only while it is asked something."""
    return wait_until(lambda: tab.evaluate("true") and check(), timeout=within)


def settled(tab, reads: Reads) -> None:
    """The page drawn and its reads settled: a diagram placed, and no read pending, none sent or answered
    for as long as the page waits between reads of a run's progress (`timing.poll`)."""
    tab.wait_for_function("() => !!document.querySelector('.graph--placed') && "
                          "document.querySelectorAll('.react-flow__node').length > 0", timeout=SETTLES * 1000)

    def still() -> bool:
        n = len(reads.seen)
        tab.wait_for_timeout(interval("poll") * 1000)
        return len(reads.seen) == n and reads.pending() == 0
    until(tab, still, SETTLES)


def opened(tab, port: int, token: str, address: str) -> None:
    """The page opened at ``address``, its token given in the address, as `serve start` prints it."""
    tab.goto(f"http://127.0.0.1:{port}/#token={token}&{address}")


def workspace(tab, p: page.Page, key: str) -> None:
    """The workspace ``key`` opened by its tab in the top bar."""
    title = next(w.title for w in p.workspaces if w.key == key)
    tab.get_by_role("tablist", name=p.app.name).get_by_role("tab", name=title).click()


@pytest.fixture
def served(laplace, this_machine):
    """The Laplace square, this machine's record, and a server serving them: its port and its token."""
    return server_started()


def test_each_document_is_fetched_once_and_shared(tab, served):
    """Fails if the page reads one document whole more than once — Runs' job chooser and its drawing each, a
    workspace opened again, an engine chosen back — or shows another request's document unread (web.md
    § 9.1)."""
    p = declared()
    reads = Reads(tab, p)
    opened(tab, *served, RUNS)
    settled(tab, reads)
    engine = next(c.label for c in p.context if c.key == "engine")
    chooser = tab.locator("label.context", has=tab.locator(f'.context__label:text-is("{engine}")')).locator("select")
    for chosen in ("ngsolve", "elmer"):
        chooser.select_option(chosen)
        settled(tab, reads)
    for key in ("project", "runs", "project"):
        workspace(tab, p, key)
        settled(tab, reads)
    counts = reads.sent()
    engines = {json.loads(req)["engine"] for op, req in counts if op == "study.flow"}
    assert (set(counts.values()), engines) == ({1}, {"elmer", "ngsolve"}), counts


def test_runs_follows_a_live_document_and_stops_when_it_is_not(tab, laplace, this_machine, sleeper):
    """Fails if, while a job of the study goes, Runs does not check `study flow` again by itself, each time
    sent with the tag of the answer it holds, or sends it after an answer said it is not live (web.md
    § 9.1; api.md § 2.3)."""
    outcome = kit.apply("study.prep", project=PROJECT, study=STUDY, engine="elmer")
    geometry = next(Path(j.job) for j in outcome.jobs if Path(j.job).name == "geometry")
    kit.job_going(geometry, process=sleeper.identity.pid)
    follow = interval("follow")
    p = declared()
    reads = Reads(tab, p)
    opened(tab, *server_started(), RUNS)
    until(tab, lambda: sum(n for (op, *_), n in reads.checks().items() if op == "study.flow") >= 2, 4 * follow)
    sleeper.end()
    until(tab, lambda: any(live is False for _, live in reads.live("study.flow")), 4 * follow)
    tab.wait_for_timeout(2 * follow * 1000)
    said = reads.live("study.flow")
    lives = [live for _, live in said]
    k = lives.index(False) if False in lives else len(lives)
    ended = said[k][0] if k < len(said) else len(reads.seen)
    sent = [(at, req, reads.tag(r)) for at, (what, op, req, r) in enumerate(reads.seen)
            if (what, op) == ("sent", "study.flow")]
    follows = [at for at, *_ in sent[1:] if at < ended]
    unheld = [at for at, req, tag in sent[1:] if at < ended and tag != reads.held("study.flow", req, at)]
    late = [at for at, *_ in sent if at > ended]
    assert (lives[:k + 1], len(follows) >= 2, unheld, late) == ([True] * k + [False], True, [], []), (lives, sent)


def test_held_documents_are_read_again_after_an_action(tab, served):
    """Fails if, after an action ended, a document the page holds is not read again whole — at once where
    shown, else when next shown — or is read whole more than once (web.md § 9.1)."""
    p = declared()
    reads = Reads(tab, p)
    opened(tab, *served, RUNS)
    settled(tab, reads)
    in_runs = set(reads.sent())
    for key in ("project", "runs"):
        workspace(tab, p, key)
        settled(tab, reads)
    in_project = set(reads.sent()) - in_runs
    flow = kit.run("study.flow", project=PROJECT, study=STUDY, engine="elmer")
    prep = next(a.label for a in flow.next if a.call is not None and a.call.operation == "study.prep")
    tab.locator(".workspace__next").get_by_role("button", name=prep, exact=True).click()
    dialog = tab.get_by_role("dialog")
    apply = dialog.get_by_role("button", name=p.controls["apply"].label, exact=True)
    apply.wait_for(timeout=SETTLES * 1000)
    action = len(reads.seen)
    applied = p.addresses.served("study.prep", True)["apply"]
    with tab.expect_request_finished(lambda r: urlsplit(r.url).path == applied, timeout=SETTLES * 1000):
        apply.click()
    dialog.get_by_role("button", name=p.controls["close"].label, exact=True).last.click()
    settled(tab, reads)
    at_once = reads.sent(action)
    workspace(tab, p, "project")
    settled(tab, reads)
    when_opened = reads.sent(action) - at_once
    assert (at_once, when_opened) == (Counter(in_runs), Counter(in_project)), (at_once, when_opened)


def test_refresh_reads_the_workspaces_document_and_its_panels_again(tab, served):
    """Fails if a press of the workspace's Refresh does not read its document and each of its panels' again
    whole, sent with no tag, so an edit whose time misleads is never seen (web.md §§ 2.2, 9.1)."""
    p = declared()
    reads = Reads(tab, p)
    opened(tab, *served, f"project={PROJECT}")
    settled(tab, reads)
    pressed = len(reads.seen)
    tab.locator(".workspace__head").get_by_role("button", name=p.controls["refresh"].label, exact=True).click()
    settled(tab, reads)
    project = next(w for w in p.workspaces if w.key == "project")
    own = {project.document, *(x.document for x in project.panels if x.document)}
    read = Counter(op for op, _ in reads.sent(pressed).elements())
    assert {op: read[op] for op in own} == {op: 1 for op in own}, read


@pytest.mark.parametrize("event", ["visibilitychange", "focus"])
def test_coming_back_to_the_page_checks_each_document_it_holds_and_draws_what_changed(tab, served, laplace, event):
    """Fails if, when the person comes back to the page — its tab shown, or its window focused from an
    editor beside it — the page does not check each document it holds by its tag, or does not draw what
    changed meanwhile (web.md § 9.1)."""
    p = declared()
    reads = Reads(tab, p)
    opened(tab, *served, RUNS)
    settled(tab, reads)
    in_runs = set(reads.sent())
    workspace(tab, p, "project")
    settled(tab, reads)
    in_project = set(reads.sent()) - in_runs
    cards = tab.locator(".react-flow__node").count()
    workspace(tab, p, "runs")
    settled(tab, reads)
    (laplace / "mesh" / "coarse.toml").write_text((laplace / "mesh" / "uniform.toml").read_text())   # a part added
    back = len(reads.seen)
    tab.evaluate(f"() => {'document' if event == 'visibilitychange' else 'window'}.dispatchEvent(new Event('{event}'))")
    settled(tab, reads)
    at_once = reads.checks(back)
    workspace(tab, p, "project")
    settled(tab, reads)
    when_shown = reads.checks(back) - at_once
    added = tab.locator(".react-flow__node").count() - cards

    def checked(documents: set) -> Counter:
        return Counter({(op, req, reads.held(op, req, back)): 1 for op, req in documents})

    assert (at_once, when_shown, added) == (checked(in_runs), checked(in_project), 1), (at_once, when_shown, added)
