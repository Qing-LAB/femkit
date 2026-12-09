"""The install's audit program, run inside an environment (envs.md § 4.1).

It finds where each module the environment provides imports from, and where each compiler
variable the activation set resolves, and reports both; femkit judges the report. Like every
program under `femkit/engines/`, it imports only the standard library. What it is handed
(`arguments`) and its report, a document `{"schema": SCHEMA, …}` holding `KEYS`, are defined here
alone (framework.md § 5, "a document crossing into an environment"): `report` prints it whole as
its last line, and the control side reads it by `persist.json_value` (`envs/inside.py`,
`reported`).

    python -m femkit.engines.audit MODULES VARIABLES
        MODULES, VARIABLES: JSON lists — the modules to import, the compiler variables to resolve.
        Prints {"schema": SCHEMA, "modules": {module: its file | null},
                "failures": {module: why it did not import},
                "compilers": {variable: the command it resolves to | null}}
"""

from __future__ import annotations

import importlib
import json
import os
import shutil
import sys

#: The schema of its report.
SCHEMA = 1
#: What every report holds beside its `schema`: each module's file, why each that did not import
#: failed, and where each compiler variable resolves.
KEYS = ("modules", "failures", "compilers")


def audit(modules: list[str], variables: list[str]) -> dict:
    origins, failures = {}, {}
    for m in modules:
        try:
            origins[m] = getattr(importlib.import_module(m), "__file__", None)
        except Exception as exc:  # reported whole: a module in the prefix that fails to import says why
            origins[m], failures[m] = None, f"{type(exc).__name__}: {exc}"
    compilers = {v: shutil.which(os.environ[v]) if os.environ.get(v) else None for v in variables}
    return {"modules": origins, "failures": failures, "compilers": compilers}


def arguments(modules: list[str], variables: list[str]) -> list[str]:
    """What the program is handed: the modules to import and the compiler variables to resolve."""
    return [json.dumps(modules), json.dumps(variables)]


def report(document: dict) -> None:
    """The one writer of its report: ``document`` under its `SCHEMA`, printed whole as the last
    line of its output."""
    print(json.dumps({"schema": SCHEMA, **document}), flush=True)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    report(audit(json.loads(argv[0]), json.loads(argv[1])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
