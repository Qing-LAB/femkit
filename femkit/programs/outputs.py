"""What a check program prints and reports, read back: what a reader is given about one finished
check (`Output`), the readers every engine has (`GENERIC`), the version a version command printed as
most print it (`last_line`), and the one writer of the report a femkit program run inside an
environment for an operation prints (`report`).

An engine's own readers, and its version reader where its version command prints irregularly, are
its adapter's (`femkit/programs/engines/<engine>/readers.py`), which the definitions' catalogue
imports by the engine's name. Standard library only, and the modules before it in the programs
layer's order: check programs run beside it inside engine environments, which hold no
femkit dependency.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Callable

from femkit.programs import junit, summary


@dataclass(frozen=True)
class Output:
    """What a reader is given about one finished check: what the check
    wrote in this run, read for the reader by the runner — a reader opens no file — and what the
    check was run with."""

    written: Callable[[str], dict[str, bytes]]   # the files matching a glob pattern in the folder the
    #   check writes into — its own, or a ctest's working directory — written since it started, by name
    ranks: int
    threads: int
    product: str            # what the pinned version is a version of: the engine, or a tool environment
    version: str            # the version the environment's definition pins
    tests: tuple[str, ...] = ()    # pytest: the test node IDs the check names
    upstream_verdict: bool = True  # ctest: whether the test's own pass or fail counts


Reader = Callable[[Output], dict]
#: How a version command's output is read: its standard output and its standard error, to the version.
VersionReader = Callable[[str, str], "str | None"]

#: The readers every engine has, run by the check runner itself.
GENERIC: dict[str, Reader] = {"summary": summary.read, "junit": junit.read}


def last_line(stdout: str, stderr: str) -> str | None:
    """The version a version command printed, as most print it: the last non-empty line of its
    standard output — its standard error may carry MPI or library warnings."""
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    return lines[-1] if lines else None


def report(schema: int, document: dict) -> None:
    """The one writer of the report a femkit program run inside an environment for an operation
    prints — the toolchain proof's, the audit's: ``document`` under its program's ``schema``,
    printed whole as the last line of its output, which the control side reads by `envs/inside.py`'s
    `reported`."""
    print(json.dumps({"schema": schema, **document}), flush=True)
