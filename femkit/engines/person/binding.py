"""The one function that binds `project.definitions` (translation.md § 9): femkit's programs that run
a script of the person's — the definitions' at prep, the geometry's and the observe stage's in a run —
each bind the module to the values it hands before the script runs, and the observe program to each
set's in turn. It is no name of the module, which holds the names under `defs` alone.

Standard library only: it lies beside those programs in femkit's zip, and runs in femkit's checkout
for the definitions' program (framework.md § 1).
"""

import sys

try:                                     # femkit's own checkout: the definitions' program
    from femkit.engines.person import project as _package
    from femkit.engines.person.project import definitions as _module
    from femkit.engines.stages import documents
except ImportError:                      # in a run: the module in femkit's zip
    import documents
    import project as _package
    import project.definitions as _module

#: The module's name, as every script of the person's imports it (translation.md § 9).
MODULE = "project.definitions"


def bind(values: dict) -> None:
    """`project.definitions` bound to ``values``, each name under `defs` with its value — a table of
    names a mapping, a complex number Python's or `{"complex": [real, imaginary]}` — so a script that
    imports it reads them, and nothing else."""
    sys.modules.setdefault("project", _package)
    sys.modules[MODULE] = _module
    _package.definitions = _module
    _module.__held__ = values


def put_on_path(folder: str) -> None:
    """Each zip module of the person's project a stage carries, `modules/<name>.zip` in ``folder``, on
    Python's path, so a script imports it by the name of the module it holds (models.md § 2)."""
    import os
    held = os.path.join(folder, documents.MODULES)
    if os.path.isdir(held):
        sys.path[:0] = [os.path.join(held, n) for n in sorted(os.listdir(held)) if n.endswith(".zip")]
