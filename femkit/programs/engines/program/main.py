"""femkit's main loop (translation.md § 12.2; ADR 0035 decision 1), a module of femkit's one program
package: the same program for every case and every engine whose input is a program, which reads the
case's tables and solves its steps. An engine's solve entry runs it by one call, `main`, handing it
the engine's name and what the engine brings — the engine's library and its modules, each found by
the name of its formulation — with the command's two arguments:

    python solve.py TABLES MESSAGES

What the engine brings the entry hands as one call of its own, `brought`, which imports the
library and returns it with the entry's finder of a formulation's module by the formulation's name;
the main loop makes it once it has opened the run's messages, and asks the finder for each module
then too, so a module that fails to import ends the run as any other failure does, its error
recorded.

It opens the run's messages, MESSAGES, with the engine's name, takes what the engine brings, and
reads the tables, with the library's `load`, and the mesh, with its `mesh`; runs down the tables'
steps, in their order, each solved by one call — each of its physics' parts taken from the module of
the formulation the tables name for that physics (`Formulation`), then the library's `solve`, on the
threads the run was given, which the library's engine reads from the environment; it sets no count
of its own and reads no wall. It keeps every field a step returns, by its step's name and its own,
and hands a step the fields its `takes_from` names; then it exports the fields, with the library's
`export`. It writes the run's messages through the reporting module: the start, each step, an error
that ends the run — then it exits 1 — and the end.

For a loop the engine runs, `[case] sets` naming its sets (translation.md § 12.2), it reads the mesh
once, then runs each set in turn: its tables laid over the tables as read (`tables.at_set`), its steps
solved and its fields exported in its own folder below the run's, named by the set, its messages
there, of the run's messages' name. A set whose steps raise ends that set, recorded as its error, and
the loop goes on to the next set; it exits 1 where any set failed. The run's own messages hold the
mesh read, the sets as one step, and the end.

A formulation's module is found by the formulation the tables name for the physics, by the finder
the solve entry handed it, never by the physics' own name, which is the person's. It names
no engine and imports none: in a run it travels with the tables' layout, the reporting module and
the modules every program has (framework.md § 1). It exits 2 for a malformed call.
"""

from __future__ import annotations

import os
import traceback
from types import ModuleType
from typing import Callable, Protocol

from femkit.core.sentence import say
from femkit.programs import documents
from femkit.programs.engines import reporting
from femkit.programs.engines.program import tables


class Formulation(Protocol):
    """The one call a formulation's module answers (translation.md § 12.3): given its step's and its
    physics' tables, the mesh and the fields earlier steps produced, by name, its parts — its
    unknowns' spaces, its terms and its fixed values — built with the engine's library."""

    def parts(self, case: dict, step: str, physics: str, mesh, fields: dict) -> list: ...


#: The engine's library and the solve entry's finder of a formulation's module, which imports and
#: gives the module of the formulation it is asked for by its name.
LibraryAndFinder = tuple[ModuleType, Callable[[str], Formulation]]
#: What an engine brings the main loop, as its solve entry hands it: one call that imports the
#: engine's library and returns it with the finder.
Brought = Callable[[], LibraryAndFinder]


def run(engine: str, brought: Brought, case_file: str, messages: str) -> int:
    """The case's steps solved and exported, each told in ``messages`` under ``engine``'s name, with
    the library and the finder of a formulation's module ``brought`` gives once the messages are
    open — for a loop the engine runs, at each of its sets (`_set`); 0 at the end, 1 where an
    exception ended it — an import of what the engine brings among them — recorded as the run's error,
    or a set failed."""
    reporting.start(engine, messages)
    failed = False
    try:
        library, formulation = brought()
        reporting.step("mesh")
        case = library.load(case_file)
        mesh = library.mesh(case)
        if tables.SETS_KEY in tables.table(case, tables.CASE):
            names = library.setting(case, None, None, tables.SETS_KEY)
            reporting.step("sets")
            failed = not all([_set(engine, (library, formulation), case, mesh, name, messages) for name in names])
        else:
            _solved((library, formulation), case, mesh)
    except BaseException as exc:             # what ended the run, recorded as its reason, then told
        reporting.error(documents.ended(exc))
        traceback.print_exc()
        return 1
    reporting.done()
    return 1 if failed else 0


def _set(engine: str, held: LibraryAndFinder, case: dict, mesh, name: str, messages: str) -> bool:
    """The set ``name`` of a loop the engine runs (translation.md § 12.2): its tables laid over the
    tables as read, ``case``, its steps solved and its fields exported in its own folder below the
    run's, its messages there; whether it reached its end. An error ends the set, recorded as its
    error; what stops the process, an interrupt, ends the run too."""
    os.makedirs(name, exist_ok=True)
    here = os.getcwd()
    with reporting.of_set(engine, os.path.join(name, os.path.basename(messages))):
        os.chdir(name)
        try:
            _solved(held, tables.at_set(case, name), mesh)
        except Exception as exc:             # the set's own failure: recorded, and the next set runs
            reporting.error(documents.ended(exc))
            traceback.print_exc()
            return False
        except BaseException as exc:
            reporting.error(documents.ended(exc))
            raise
        finally:
            os.chdir(here)
        reporting.done()
    return True


def _solved(held: LibraryAndFinder, case: dict, mesh) -> None:
    """The steps of the tables ``case`` solved in their order on ``mesh``, each by one call with the
    library and the finder ``held`` holds, and their fields exported."""
    library, formulation = held
    fields: dict[str, dict] = {}
    for step in library.setting(case, None, None, tables.STEPS_KEY):
        reporting.step(f"{step}: parts")
        takes = library.setting(case, step, None, tables.TAKES_FROM) \
            if tables.TAKES_FROM in tables.table(case, tables.STEP, step) else {}
        handed = {role: fields[earlier][name] for role, made in takes.items()
                  for earlier, name in [made.split(".", 1)]}       # `<step>.<field>`, models.md § 4.5
        parts = [part for physics in library.setting(case, step, None, tables.PHYSICS_KEY)
                 for part in formulation(library.setting(case, step, physics, tables.FORMULATION)).parts(
                     case, step, physics, mesh, handed)]
        fields[step] = library.solve(case, step, mesh, parts)
    reporting.step("export")
    exported = {}
    for step, made in fields.items():
        for name, field in made.items():
            if name in exported:
                raise ValueError(say("two steps give the field {name}: the export holds one of each name",
                                     name=name))
            exported[name] = field
    library.export(case, mesh, exported)


def main(engine: str, brought: Brought, argv: list[str]) -> int:
    """The main loop run by an engine's solve entry, with what the engine brings, ``brought``, on the
    command's arguments, ``argv``: the tables and the run's messages."""
    if len(argv) != 2:
        return documents.stop(say("usage: {usage}", usage="python solve.py TABLES MESSAGES"), 2)
    return run(engine, brought, *argv)
