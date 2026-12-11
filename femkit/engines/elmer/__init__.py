"""The Elmer adapter: its log reader, the reader of its version command's irregular output, check
programs, its conversion of a mesh (`convert.py`, geometry.md § 8) and its parser (`parser.py`,
models.md § 9.1; definitions.md § 1)."""

from __future__ import annotations

from femkit.engines.elmer.readers import read_version, solver_log   # what it registers, beside READERS

ENGINE = "elmer"

READERS = {"elmer-solver-log": solver_log}
