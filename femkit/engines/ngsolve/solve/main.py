"""femkit's main loop for NGSolve (models.md § 9.1; ADR 0035 decision 1): the same program for
every case, which reads the case's tables and solves its steps.

    python main.py TABLES MESSAGES

It reads the tables, `load`, and the mesh, `mesh`; runs down the tables' steps, in their order,
each solved by one call — each of its physics' parts taken from the module of the formulation the
tables name for that physics, then the library's `solve` — inside NGSolve's task manager, on the
threads its run was given: the environment's `NGS_NUM_THREADS`, which the run script exports and
the task manager reads (measured 2026-12-09); it sets no count of its own and reads no wall. It
keeps every field a step returns, by its step's name and its own, and hands a step the fields its
`takes_from` names; then it exports the fields. It writes the run's messages into MESSAGES through
the reporting module: the start, each step, each value used, an error that ends the run — then it
exits 1 — and the end.

A formulation's module is found by the formulation's name, never by the physics' own name: flat
beside this program in a run, under `formulations/` in femkit's tree, where it runs as
`python -m femkit.engines.ngsolve.solve.main`. With the modules beside it in a run — the library,
the tables' layout, each formulation's module, the reporting module and the two every program has —
it runs on its own in the `ngsolve` environment (framework.md § 1). It exits 2 for a malformed call.
"""

from __future__ import annotations

import importlib
import sys
import traceback

if __package__:                              # femkit's own tree: the modules as femkit holds them
    from femkit.core.sentence import say
    from femkit.engines import reporting
    from femkit.engines.ngsolve.solve import tables
    from femkit.engines.stages import documents
else:                                        # in a run, the modules beside it
    import documents
    import reporting
    import tables
    from sentence import say

#: The engine its messages name.
ENGINE = "ngsolve"


def formulation(name: str):
    """The module of the formulation ``name``: under `formulations/` in femkit's tree, beside this
    program in a run."""
    return importlib.import_module(f"{__package__}.formulations.{name}" if __package__ else name)


def run(case_file: str, messages: str) -> int:
    """The case's steps solved and exported, each told in ``messages``; 0 at the end, 1 where an
    exception ended it, recorded as the run's error."""
    reporting.start(ENGINE, messages)
    try:
        import ngsolve

        if __package__:
            from femkit.engines.ngsolve.solve import femkit_ngsolve as library
        else:
            import femkit_ngsolve as library
        reporting.step("mesh")
        case = library.load(case_file)
        mesh = library.mesh(case)
        fields: dict[str, dict] = {}
        with ngsolve.TaskManager():
            for step in library.setting(case, None, None, tables.ORDER):
                reporting.step(f"{step}: parts")
                takes = library.setting(case, step, None, tables.TAKES_FROM) \
                    if tables.TAKES_FROM in tables.table(case, tables.STEP, step) else {}
                handed = {role: fields[earlier][name] for role, made in takes.items()
                          for earlier, name in [made.split(".", 1)]}   # `<step>.<field>`, models.md § 4.5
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


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        return documents.stop(say("usage: {usage}", usage="python main.py TABLES MESSAGES"), 2)
    return run(*argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
