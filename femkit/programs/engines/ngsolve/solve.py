"""NGSolve's solve entry (translation.md §§ 12, 12.2): the program NGSolve's solve runs, which its
definition names, `[parser] solve`. It joins NGSolve's part to femkit's one program package: it
imports femkit's main loop, femkit's library for NGSolve and the module of each formulation NGSolve
solves, and hands the main loop the engine's name and what the engine brings, its library and its
modules, each found by the name of its formulation, with the command's two arguments, the tables
and the run's messages:

    python solve.py TABLES MESSAGES

What NGSolve brings it hands as one call, `brought`, which the main loop makes once it has opened
the run's messages: it imports the library and returns it with `formulation`, the finder of the
module of a formulation by its name, which the main loop asks for each physics. So a module that
fails to import — NGSolve's own, on a machine whose libraries it cannot load — ends the run with its
error recorded there.

Which formulations it solves is said once, by NGSolve's map, and its modules travel by this entry's
`modules` in `programs.toml`, which loading holds to the map (definitions.md § 2.2): the finder
imports the module of the formulation's name, under `formulations/`, by its one full name, in a run as
in femkit's tree (framework.md §§ 1, 1.1).
"""

from __future__ import annotations

import importlib
import sys

from femkit.programs.engines.program import main

#: The engine the run's messages name.
ENGINE = "ngsolve"


#: The package of NGSolve's module for each formulation (translation.md § 12.3).
FORMULATIONS = "femkit.programs.engines.ngsolve.formulations"


def formulation(name: str):
    """NGSolve's module of the formulation ``name``, under `formulations/`."""
    return importlib.import_module(f"{FORMULATIONS}.{name}")


def brought():
    """What NGSolve brings femkit's main loop: femkit's library for NGSolve, and the finder of its
    module of each formulation it solves, by the formulation's name."""
    # imported here, once the run's messages are open, so a library that fails to load is recorded there
    from femkit.programs.engines.ngsolve import femkit_ngsolve as library
    return library, formulation


if __name__ == "__main__":
    sys.exit(main.main(ENGINE, brought, sys.argv[1:]))
