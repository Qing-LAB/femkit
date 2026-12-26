"""How femkit's runners run the person's Python, its one home (framework.md § 6): the one function
that binds `project.definitions` (translation.md § 9), each zip module of the project's a stage
carries put on Python's path (models.md § 2), each standard form's file handed by its type, a script
loaded once as a module, and a call to one of its functions within its program's time limit. Each
of femkit's programs that run a script of the person's uses what it needs of it: the definitions'
at prep binds the module, puts the project's modules on the path and loads the script; the
geometry's binds it, the project's modules on the path, before the script runs; the observe and
translate programs bind it to each set's values in turn, load the script, hand it the forms and call
each function within the time limit, what a call raised said as what ended any program's work
(`documents.ended`). The definitions' program says what a definition's function, or the script's
import, raised in its own finding, at its line. It is no name of the module, which holds the names
under `defs` alone.

Standard library only, and the message renderer: it travels with those programs in femkit's zip, and
runs in femkit's checkout for the definitions' program, imported by one name in both (framework.md
§§ 1, 1.1). It binds femkit's module under the name every script imports, `project.definitions`, so
no copy of it lies at the zip's root.
"""

import importlib.util
import os
import pathlib
import signal
import sys
import types

from femkit.core.sentence import number_text, say
from femkit.programs import documents
from femkit.programs.runners import project
from femkit.programs.runners.project import definitions

#: The module's name, as every script of the person's imports it (translation.md § 9).
MODULE = "project.definitions"
#: The roles of the standard forms a stage's part takes begin with this, then the form's type
#: (workflow.md § 2.1, `brings`).
FORMS = "forms."


def bind(values: dict) -> None:
    """`project.definitions` bound to ``values``, each name under `defs` with its value — a table of
    names a mapping, a complex number Python's or `{"complex": [real, imaginary]}` — so a script that
    imports it reads them, and nothing else."""
    sys.modules.setdefault("project", project)
    sys.modules[MODULE] = definitions
    project.definitions = definitions
    definitions.__held__ = values


def put_on_path(folder: str) -> None:
    """Each zip module of the person's project a stage carries, `modules/<name>.zip` in ``folder``, on
    Python's path, so a script imports it by the name of the module it holds (models.md § 2)."""
    held = os.path.join(folder, documents.MODULES)
    if os.path.isdir(held):
        sys.path[:0] = [os.path.join(held, n) for n in sorted(os.listdir(held)) if n.endswith(".zip")]


def bound(sets: list[dict], folder: str) -> None:
    """What a stage's script finds as it loads: `project.definitions` bound to the first of ``sets``,
    its values document's — none bound to nothing — and the project's zip modules the stage carries
    in ``folder`` on Python's path (`bind`, `put_on_path`)."""
    bind(sets[0]["defs"] if sets else {})
    put_on_path(folder)


def forms(shared: dict[str, str]) -> dict[str, pathlib.Path]:
    """Each standard form's file a run shares, by its type, from its role, `forms.<type>`: what a
    function of the person's reads as `case.forms` or `source.forms` (models.md § 5.2; workflow.md
    § 2.4)."""
    return {role[len(FORMS):]: pathlib.Path(path) for role, path in shared.items() if role.startswith(FORMS)}


def loaded(file: str, name: str) -> types.ModuleType:
    """The person's script ``file``, imported once as the module ``name``, so its functions can be
    called: what it raises as it loads is the caller's to say."""
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TooLong(Exception):
    """A call into the person's function that ran past its time limit, ``why`` saying so."""

    def __init__(self, limit: float):
        super().__init__(limit)
        self.why = say("its function ran past its time limit, {limit}", limit=number_text(limit, "s"))


def within(limit: float | None, function, *arguments):
    """What ``function`` returns, called with ``arguments``, `TooLong` raised past ``limit`` seconds:
    the time limit of its program's entry in `programs.toml`, which femkit's zip hands its run
    (jobs.md § 1.1); none, no limit."""
    def alarm(signum, frame):
        raise TooLong(limit)

    signal.signal(signal.SIGALRM, alarm)
    signal.alarm(int(limit or 0))
    try:
        return function(*arguments)
    finally:
        signal.alarm(0)
