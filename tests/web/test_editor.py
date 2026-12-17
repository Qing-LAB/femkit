"""The text editor in a browser (web.md §§ 8.3, 9.2): in a script, the names under `defs` it offers as
the person types are the script's file's own keys — the names that script can read, from the one list
(translation.md § 10) — and a part's file keeps its node's. Checked on the page as `serve` serves it,
in a headless chromium driven through Playwright — the web environment's opt-in test tooling, skipping,
naming what to do, where it cannot serve it (testing.md § 1)."""

from __future__ import annotations

from urllib.parse import urlencode

from tests.kit import copy_template, server_started, tab  # noqa: F401 -- fixtures

#: What the editor offers now: each suggestion's label, as the completion list shows it.
OFFERED = "() => [...document.querySelectorAll('.cm-tooltip-autocomplete li .cm-completionLabel')].map(e => e.textContent)"


def offered(tab, typed: str) -> list[str]:
    """What the editor offers once ``typed`` is typed at the file's end, unasked: a name under `defs` is
    offered as soon as its dot is typed."""
    tab.keyboard.type(typed)
    tab.wait_for_function(f"() => ({OFFERED})().length > 0", timeout=10_000)
    return tab.evaluate(OFFERED)


def test_a_script_is_offered_the_names_it_can_read_as_its_files_keys(tab, tmp_path):
    """Fails if, in a component's geometry script, typing `defs.` does not offer the frame, unasked, or
    offers a length in metres or a voltage, which a geometry script cannot read; or if `defs.frame.` does
    not offer the frame's lengths: the editor's suggestions for a script are its file's own keys, the
    names it can read, offered as soon as `defs.` and each dot after it is typed (web.md § 8.3: "A
    script's file carries them as its own keys ... So the editor's suggestions are still a file's keys
    and nothing else"; translation.md § 10)."""
    copy_template(tmp_path / "projects", "laplace_square")
    port, token = server_started()
    tab.goto(f"http://127.0.0.1:{port}/#token={token}")
    tab.goto("about:blank")
    tab.goto(f"http://127.0.0.1:{port}/#{urlencode({'project': 'laplace_square', 'study': 'potential_distribution',
                                                   'selected': 'component:square'})}")
    tab.wait_for_function("() => !!document.querySelector('.graph--placed') && "
                          "!!document.querySelector('.inspector__head')", timeout=30_000)
    tab.get_by_role("tab", name="geometry.py").click()
    tab.locator(".editor").get_by_role("button", name="Edit").click()
    tab.locator(".cm-content").click()
    tab.keyboard.press("Control+End")
    top = offered(tab, "\nx = defs.")
    assert "frame" in top and "side" not in top and "bias" not in top
    tab.keyboard.press("Escape")
    assert "side" in offered(tab, "frame.")
