"""NGSolve's parser (models.md § 9.1; ADR 0027 decision 22; ADR 0035): the one module that knows
NGSolve's formats, by the one API of `femkit/programs/engines/parsing.py`.

- `write(writer_input)` — NGSolve's grammar (translation.md § 7): the lines the match gives, spelled as the
  form of its tables, `tables.toml`, which femkit's main loop reads (`program/main.py`). It places each
  section by the tables' layout of femkit's program package (`program/tables.py`), the one home of the
  tables' sections and what each is written for — for the case, each step in their order, each of its
  physics and each group — and writes the layout's own keys: the schema, the dimension, the steps in
  their order, each step's physics and each physics' formulation and unknown. It writes each line
  under its row's keyword in its row's section, placed for its step, its physics and its group, each
  section's keys in the order the layout holds them; each value as the tables spell it, its row's
  sign applied; each word as NGSolve takes it; a row's hook where the row names one — the element,
  its word and its degree under the layout's key; a row with no keyword, in a section of a group, its
  section alone, naming the group in its heading, its origin above. Your own options, a study's
  `[ngsolve.<call>]`, it writes after the sections, a table for each call, `[options.<call>]`, each
  entry as the tables spell it, by name. For a loop the engine runs, `[case] sets` names the sets, and
  each set's lines that differ from the first set's follow, written the same way, each table's heading
  below the set's name, `[sets.<set>.<heading>]` (translation.md § 12.1); each of their parameters rows
  names the table it lies in at that set. It decides nothing and refuses nothing. Its command runs
  NGSolve's solve entry, which runs femkit's main loop on the tables, the run's messages its last
  argument.
- `progress(run, carry)`, `status(run)` and `read(source)` — femkit's one program package's, named
  here as its own (translation.md § 12.5): the run's messages as far as they go, and to the run-status
  record, `program/status.py`; the export the main loop wrote, `nodes.npz`, to `form/nodes`,
  `program/read.py`.

Standard library only at import.
"""

from __future__ import annotations

import sys

from femkit.core.sentence import say
from femkit.programs.engines import form, parsing
from femkit.programs.engines.program import tables
from femkit.programs.engines.program.read import NODES, read            # the package's read, named as its own
from femkit.programs.engines.program.status import progress, status     # the package's pass and status, likewise

#: The tables' file, the one file of NGSolve's input, its comment marker and the indent of an entry.
INPUT, COMMENT, INDENT = "tables.toml", "#", ""
#: The command that runs the solve: NGSolve's solve entry, which runs femkit's main loop on the
#: tables, its messages its last argument (translation.md § 12.5), each placeholder filled when its
#: folder is written. Its export, `NODES`, is the type of femkit's program package's read.
COMMAND = ("{python}", "{zip}", "{solve}", INPUT, "{messages}")


def _spelled(line: form.Line) -> str:
    """What a line's key takes, as the tables spell it: its row's word, as NGSolve takes it; else its
    value, its row's sign applied (translation.md § 6.2)."""
    if line.row.word is not None:
        return tables.spell(line.row.word)
    value = line.values[0].value
    return tables.spell(-value if line.row.sign == -1 else value)


def element(line: form.Line) -> list[tuple[str, str, tuple[str, ...]]]:
    """The hook of the element's rows (translation.md § 6.2): NGSolve's own name of its space, under
    its row's keyword, spelling the family and the degree, and the degree under the layout's key, the
    order the space is built at."""
    _, degree = line.values
    return [(line.row.keyword, tables.spell(line.row.word), tuple(v.handle for v in line.spelled)),
            (tables.DEGREE, tables.spell(degree.value), (degree.handle,))]


def write(writer_input: form.WriterInput) -> form.Form:
    """The form of NGSolve's tables for ``writer_input`` (models.md § 9.1; translation.md §§ 7, 12.1):
    the first set's tables, then, for a loop the engine runs, each set's entries that differ from
    them, each table's heading below the set's name, each parameters row by the heading the set's
    tables hold it under."""
    members, rows = _tables(writer_input, writer_input.lines, writer_input.options, lambda h: h, own=True)
    for one in writer_input.sets:
        held, held_rows = _tables(writer_input, one.lines, (), lambda h, name=one.name: tables.set_heading(name, h),
                                  own=False)
        members += held
        rows += held_rows
    return form.Form(files={INPUT: form.File(members=tuple(members), comment=COMMENT, indent=INDENT)},
                     command=COMMAND, writes=writer_input.writes, parameters=tuple(rows))


def _tables(writer_input: form.WriterInput, lines: tuple[form.Line, ...], options: tuple[form.Option, ...],
            under, own: bool) -> tuple[list[form.Section], list[form.Row]]:
    """The tables of ``lines`` and ``options``, each table's heading as ``under`` writes it, and their
    parameters rows, each by its table's own heading; with the layout's own keys where ``own``."""
    entries: dict[tuple[str, tuple], list[tuple[str, form.Entry]]] = {}
    named: dict[tuple[str, tuple], tuple[str, ...]] = {}
    rows: dict[int, list[form.Row]] = {}
    groups = {g.name: g for g in writer_input.groups}

    def heading(section: str, at: tuple) -> str:
        return tables.heading(section, *at)

    def put(section: str, at: tuple, key: str, entry: form.Entry) -> None:
        entries.setdefault((section, at), []).append((key, entry))

    def held(section: str, at: tuple) -> None:
        entries.setdefault((section, at), [])
        if writer_input.sections[section] == form.GROUP:
            named[(section, at)] = (groups[at[2]].value.handle,)

    if own:
        put(tables.CASE, (), tables.SCHEMA_KEY, form.Entry(line=f"{tables.SCHEMA_KEY} = {tables.spell(tables.SCHEMA)}",
                                                           own=True))
        put(tables.CASE, (), tables.DIMENSION, form.Entry(
            line=f"{tables.DIMENSION} = {tables.spell(writer_input.dimension)}", own=True))
        put(tables.CASE, (), tables.STEPS_KEY, form.Entry(
            line=f"{tables.STEPS_KEY} = {tables.spell([s.name for s in writer_input.steps])}", own=True))
        if writer_input.sets:
            put(tables.CASE, (), tables.SETS_KEY, form.Entry(
                line=f"{tables.SETS_KEY} = {tables.spell([s.name for s in writer_input.sets])}", own=True))
        for s in writer_input.steps:
            put(tables.STEP, (s.name,), tables.PHYSICS_KEY, form.Entry(
                line=f"{tables.PHYSICS_KEY} = {tables.spell([p.name for p in s.physics])}", own=True))
            for p in s.physics:
                for key, value in ((tables.FORMULATION, p.formulation), (tables.UNKNOWN, p.unknown)):
                    put(tables.PHYSICS, (s.name, p.name), key, form.Entry(line=f"{key} = {tables.spell(value)}",
                                                                          own=True))
    for index, line in enumerate(lines):
        if line.row.section is None:
            continue
        section = line.row.section
        at = form.placed(line, writer_input.sections[section])
        if line.row.keyword is None:              # a row with no keyword: its section alone, in a group's
            if writer_input.sections[section] == form.GROUP:
                held(section, at)
            continue
        held(section, at)
        for key, text, handles in form.spelled(line, sys.modules[__name__], _spelled):
            put(section, at, key, form.Entry(line=f"{tables.named(key)} = {text}", handles=handles))
            rows.setdefault(index, []).append(form.parameter(line, handles, heading(section, at), key, text))
    order = list(writer_input.sections)
    members = []
    for section, at in sorted(entries, key=lambda s_at: (order.index(s_at[0]), s_at[1][2:], s_at[1][:2])):
        keys = tables.KEYS.get(section, ())
        listed = sorted(enumerate(entries[(section, at)]),
                        key=lambda e: (keys.index(e[1][0]) if e[1][0] in keys else len(keys), e[0]))
        members.append(form.Section(heading=f"[{under(heading(section, at))}]",
                                    entries=tuple(e for _, (_, e) in listed), handles=named.get((section, at), ())))
    calls: dict[str, list[form.Option]] = {}
    for o in options:
        calls.setdefault(o.place, []).append(o)
    yours: list[form.Row] = []
    for call, held_ in calls.items():
        said = tables.options_heading(call)
        members.append(form.Section(heading=f"[{under(said)}]", entries=tuple(
            form.Entry(line=f"{tables.named(o.name)} = {tables.spell(o.value.value)}", handles=(o.value.handle,))
            for o in held_)))
        yours += [form.Row(handle=o.value.handle, section=said, keyword=o.name, default=None,
                           asked=tables.spell(o.value.value)) for o in held_]
    return members, [*(r for i in sorted(rows) for r in rows[i]), *yours]


#: What the one generic test of every parser runs this one on, each fixture's files in `fixtures/`
#: beside it (models.md § 9.1): the case's lines, before any engine — the one case every parser's
#: write fixture names, `engines/fixtures/` — which the match gives the write,
#: and the entries its form must hold, each section's by its heading; and the messages and nodes runs
#: of femkit's main loop wrote, 2026-12-09 with NGSolve 6.2.2606 — the
#: Laplace demo's solve at 0.1 m through femkit, finished; one whose tables name a face its mesh
#: lacks, ended by its error, run again 2026-12-11 on the same tables and mesh by the main loop as it
#: now writes an error, its sentence whole; the finished run's messages cut inside the record
#: after its solve step, as a run stopped while writing it leaves them; and, 2026-12-18 with the same
#: NGSolve, the messages and nodes of the same square with `bottom_a`, the half of its bottom side
#: x < 0.5 m, inside `sides`, at 0.1 m through femkit, finished: its shared edge's region
#: `bottom_a+sides` the one region of `bottom_a` and one of `sides`'s two (geometry.md § 5.1).
FIXTURES = (
    parsing.Fixture("write", {"lines": "lines.json"},
                    {"[case]": ['mesh = "mesh.vol"', 'export = "nodes.npz"'],
                     "[steps.potential.numerics]": ['element = "h1ho"', "order = 1", 'solver = "sparsecholesky"'],
                     "[steps.potential.electrostatics]": ['meaning = "per unit depth"'],
                     "[steps.potential.electrostatics.coefficient.square]": ["relative_permittivity = 1.0"],
                     "[steps.potential.electrostatics.fixed.left]": ["value = 0.0"],
                     "[steps.potential.electrostatics.flux.right]": ["value = -1e-09"],
                     "[steps.potential.electrostatics.flux.top]": ["value = 1e-09"]}),
    parsing.Fixture("status", {"messages": "finished.jsonl", "exit": 0},
                    {"outcome": "finished", "converged": {}, "norm": {"potential": 6.863765937277635},
                     "used.steps.potential.electrostatics.fixed.right :: value": "1.0"}),
    parsing.Fixture("status", {"messages": "failed.jsonl", "exit": 1},
                    {"outcome": "failed", "reason": say("{missing}: no {kind} of the mesh of that name (it has: "
                                                        "{held})", missing=["top"], kind=say("face"),
                                                        held=["left", "right", "sides"]).data()}),
    parsing.Fixture("status", {"messages": "stopped.jsonl", "exit": 143},
                    {"outcome": "failed", "reason": say("the run stopped before its end, during {step}{exited}",
                                                        step="export",
                                                        exited=say(", and it exited {status}", status=143)).data()}),
    parsing.Fixture("read", {"files": {"outputs.nodes_npz": "nodes.npz"}, "messages": "finished.jsonl", "exit": 0,
                             "formulation": "electrostatics", "dimension": 2,
                             "groups": {"domain": ["domain"], "left": ["left"], "right": ["right"],
                                        "sides": ["sides"]}},
                    {"nodes": 136, "groups": ["domain", "left", "right", "sides"], "left.x.max": 0.0,
                     "right.x.min": 1.0}),
    parsing.Fixture("read", {"files": {"outputs.nodes_npz": "shared.npz"}, "messages": "shared.jsonl", "exit": 0,
                             "formulation": "electrostatics", "dimension": 2,
                             "groups": {"bottom_a": ["bottom_a+sides"], "domain": ["domain"], "left": ["left"],
                                        "right": ["right"], "sides": ["bottom_a+sides", "sides"]}},
                    {"nodes": 136, "groups": ["bottom_a", "domain", "left", "right", "sides"],
                     "bottom_a.x.min": 0.0, "bottom_a.x.max": 0.5, "bottom_a.y.max": 0.0,
                     "sides.x.max": 1.0, "sides.y.max": 1.0}),
)


if __name__ == "__main__":
    sys.exit(parsing.main(sys.modules[__name__], sys.argv[1:]))
