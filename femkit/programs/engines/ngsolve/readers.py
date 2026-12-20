"""What the NGSolve adapter registers (translation.md § 11; envs.md §§ 3.2, 6.4), which the
definitions' catalogue imports by the engine's name: its check programs write the common summary,
and its version command prints the version as its last line, so it registers no reader of its own
and no version reader."""

from __future__ import annotations

READERS: dict = {}
