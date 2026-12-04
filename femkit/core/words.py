"""How a value reads inside a sentence a person reads (api.md § 4.4): set apart in backticks
(`quoted`), as its file writes it (`written`), several of them joined (`listed`), and a declared name
in words (`spoken`). It lies just above `persist`, whose TOML it writes a value in, and below every
check that names a value — a unit's, a schema's, a domain's — so each says a value one way, never
as Python prints it. A value as a person types it on a command line is `text.show`'s.
"""

from __future__ import annotations

from typing import Any, Iterable

from femkit.core import persist

#: How long a value written into a sentence may be, in characters, where it is cut short.
LONG = 60


def written(value: Any, *, short: bool = False) -> str:
    """A value as its file writes it, on one line — TOML: `"bias"`, `4`, `{value = 0.1, unit = "m"}`,
    `[1, 2]`; a model by its fields — and a value TOML cannot write by its text, `unset` for none,
    never Python's form of it; cut to `LONG` characters where ``short``."""
    if hasattr(value, "model_dump"):
        value = value.model_dump()
    try:
        shown = persist.inline_text(value)
    except (TypeError, ValueError):
        shown = "unset" if value is None else str(value)
    return shown if not short or len(shown) <= LONG else shown[:LONG - 1] + "…"


def quoted(value: Any) -> str:
    """A value set apart inside a sentence, `` `Bowtie` ``: a text as it is, any other value as its
    file writes it (`written`), between backticks, which the page draws as code."""
    return f"`{value if isinstance(value, str) else written(value)}`"


def listed(words: Iterable[str], last: str = "and") -> str:
    """Words as a sentence lists them, each as given, once: `a`, `a and b`, `a, b and c` — ``last``
    `or` where they are choices; nothing for none."""
    held = list(dict.fromkeys(words))
    return f"{', '.join(held[:-1])} {last} {held[-1]}" if len(held) > 1 else "".join(held)


def spoken(name: str) -> str:
    """A declared name — a variable's, a property's — as a sentence says it: `photon_energy`, photon
    energy."""
    return name.replace("_", " ")
