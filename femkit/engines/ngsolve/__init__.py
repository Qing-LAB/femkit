"""The NGSolve adapter: its check programs (definitions.md § 1); its plan, parser and conversion
come with slice 2 (plan § 4, T).

Its check programs write the common summary, and its version command prints the version as its
last line, so it registers no reader of its own.
"""

from __future__ import annotations

ENGINE = "ngsolve"

READERS: dict = {}
