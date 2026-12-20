"""femkit's program for a component's `geometry.py` (geometry.md § 2; translation.md § 9), the
geometry stage's program, run in its run, in the environment the run layer's table names for it:

    python drawing.py SCRIPT VALUES OUTPUT [MESH]

VALUES is the stage's values document, `values.json`, which prep derived from its record: the values
the script reads under `defs`, a length under `frame` in the frame's unit. It binds
`project.definitions` to its one set by the one binding function (`binding.bind`), puts each zip
module of the project's the stage carries on Python's path (models.md § 2), and runs SCRIPT as Python
runs a file, as `__main__`, its arguments OUTPUT and MESH as given: what it raises, or the status it
exits with, is the run's, in its log. No time limit of its own: the job's wall bounds a geometry
(jobs.md § 1.1); a malformed call exits 2.

A program run in the stage's job with `documents.py`, the message renderer and the binding function
travelling with it (framework.md § 1): the standard library and those.
"""

import os
import runpy
import sys

from femkit.core.sentence import say
from femkit.programs import documents
from femkit.programs.runners import binding


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        return documents.stop(say("usage: {usage}", usage="python drawing.py SCRIPT VALUES OUTPUT [MESH]"), 2)
    script, values, *given = argv
    try:
        held = documents.read(values, documents.DEFS)
    except documents.Malformed as exc:
        return documents.stop(documents.said(exc), 2)
    binding.bind(held["sets"][0]["defs"] if held["sets"] else {})
    binding.put_on_path(os.getcwd())
    sys.argv = [script, *given]
    sys.path.insert(0, os.path.dirname(os.path.abspath(script)))
    runpy.run_path(script, run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
