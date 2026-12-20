"""Paths as femkit compares them, and the checkout femkit runs from (core.md § 3).

One answer to "does this lie inside that", used wherever a prefix or a build tree must hold
what femkit found: a compiler, a module, a test's directory; one to "where would this land", for
a place that does not exist yet; and the checkout femkit runs from, with its shipped definitions —
below every module that reads a file of the checkout: the schema's manual, the command line's and
the reports' declarations, the home's rule.
"""

from __future__ import annotations

from pathlib import Path


def inside(path: str | Path | None, root: str | Path) -> bool:
    """Whether ``path`` resolves to ``root`` or below it; nothing, or an empty path, is not inside."""
    if not path:
        return False
    return Path(path).resolve().is_relative_to(Path(root).resolve())


def nearest_existing(path: Path) -> Path | None:
    """``path``, or its nearest parent that exists: what a place not made yet would be made in."""
    return next((p for p in (path, *path.parents) if p.exists()), None)


def checkout() -> Path:
    """The checkout femkit runs from; it is never installed (envs.md § 8)."""
    return Path(__file__).resolve().parents[2]


def definitions() -> Path:
    """The checkout's shipped definitions, `femkit/data/`: what `Context.from_process` fills a
    context with for every surface (api.md § 2.4; definitions.md § 2.2) — never a folder a
    variable, setting or option names."""
    return checkout() / "femkit" / "data"
