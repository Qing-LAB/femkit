"""The NGSolve adapter: its check programs (definitions.md § 1), its parser (`parser.py`, models.md
§ 9.1), and what it brings to femkit's one program package (translation.md §§ 11, 12): femkit's
library for NGSolve, `femkit_ngsolve.py`, its module for each formulation, `formulations/`, and its
solve entry, `solve.py`, which hands them to femkit's main loop. Its route to a mesh the component's
script writes is not built yet (plan § 4, T, slice 2).

Its check programs write the common summary, and its version command prints the version as its
last line, so it registers no reader of its own.
"""

from __future__ import annotations

ENGINE = "ngsolve"

READERS: dict = {}
