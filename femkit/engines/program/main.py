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

A formulation's module is found by the formulation the tables name for the physics, by the finder
the solve entry handed it, never by the physics' own name, which is the person's. It names
no engine and imports none: in a run it lies beside the tables' layout, the reporting module and the
two every program has (framework.md § 1). It exits 2 for a malformed call.
"""

from __future__ import annotations

import traceback
from types import ModuleType
from typing import Callable, Protocol

if __package__:                              # femkit's own tree: the modules as femkit holds them
    from femkit.core.sentence import say
    from femkit.engines import reporting
    from femkit.engines.program import tables
    from femkit.engines.stages import documents
else:                                        # in a run, the modules beside it
    import documents
    import reporting
    import tables
    from sentence import say


class Formulation(Protocol):
    """The one call a formulation's module answers (translation.md § 12.3): given its step's and its
    physics' tables, the mesh and the fields earlier steps produced, by name, its parts — its
    unknowns' spaces, its terms and its fixed values — built with the engine's library."""

    def parts(self, case: dict, step: str, physics: str, mesh, fields: dict) -> list: ...


#: What an engine brings the main loop, as its solve entry hands it: one call that imports the
#: engine's library and returns it with the entry's finder of a formulation's module, which imports
#: and gives the module of the formulation it is asked for by its name.
Brought = Callable[[], tuple[ModuleType, Callable[[str], Formulation]]]


def run(engine: str, brought: Brought, case_file: str, messages: str) -> int:
    """The case's steps solved and exported, each told in ``messages`` under ``engine``'s name, with
    the library and the finder of a formulation's module ``brought`` gives once the messages are
    open; 0 at the end, 1 where an exception ended it — an import of what the engine brings among
    them — recorded as the run's error."""
    reporting.start(engine, messages)
    try:
        library, formulation = brought()
        reporting.step("mesh")
        case = library.load(case_file)
        mesh = library.mesh(case)
        fields: dict[str, dict] = {}
        for step in library.setting(case, None, None, tables.ORDER):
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
    except BaseException as exc:             # what ended the run, recorded as its reason, then told
        reporting.error(documents.ended(exc))
        traceback.print_exc()
        return 1
    reporting.done()
    return 0


def main(engine: str, brought: Brought, argv: list[str]) -> int:
    """The main loop run by an engine's solve entry, with what the engine brings, ``brought``, on the
    command's arguments, ``argv``: the tables and the run's messages."""
    if len(argv) != 2:
        return documents.stop(say("usage: {usage}", usage="python solve.py TABLES MESSAGES"), 2)
    return run(engine, brought, *argv)
