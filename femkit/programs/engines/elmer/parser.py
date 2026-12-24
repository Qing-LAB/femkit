"""Elmer's parser (models.md § 9.1; ADR 0027 decision 22): the one module that knows Elmer's
formats, by the one API of `femkit/programs/engines/parsing.py`.

- `write(writer_input)` — Elmer's grammar (translation.md § 7): the lines the match gives, spelled as the
  form of Elmer's input file, `case.sif`. It renders each of its input's sections, in the order its
  `engine.toml` declares them, each once for what it is written for: the case, each physics, each
  group that has a line there. It numbers what Elmer numbers — its bodies, materials, body forces,
  equations, solvers and boundary conditions, its output solver numbered after the physics' solvers
  — and links what Elmer links: a body to its equation, its material and its body force, an equation
  to its solvers. It names each group by its name, `Name = "<group>"`, in its Body and its Boundary
  Condition. It writes each line in its row's section, placed for its group, its physics or the
  case: `keyword = value`, Elmer's Header as `keyword value`; each value by its type, its sign as
  Elmer writes a negation, `Real $ -(v)`, each word as Elmer writes its words; a row's hook where the
  row names one — the mesh's folder, `Mesh DB "." "mesh"`; a row with no keyword, its section alone,
  naming its group. Each of your own options, a study's `[elmer.<section>]`, it writes as a line of
  that section, `Keyword = value`, a text as you wrote it, after femkit's lines: once for the case,
  for each physics, or, in a section written for each group, in its group's alone — its section
  written there for it where femkit writes none. Where femkit writes the same keyword in that
  section, by Elmer's rule of keywords, whatever their case, yours stands in its place, femkit's
  value its parameter's default. It decides nothing and
  refuses nothing; every measured form of Elmer's input it writes is models.md § 9.1's.
- `progress(run, carry)` — Elmer's log as far as it goes, its reading pass: the values it resolved,
  echoed after `ListEchoKeywords`; each linear iteration's residual, given its solve at the
  `ComputeChange` line after it, the last read whether or not it has one yet; each solve's
  `ComputeChange` norm and its `Result Norm`; each solver's assembly and solve times, its solver
  phases, each once it ended, as Elmer prints them, and the run's total time, a step of its record
  and no solver phase; whether a linear solve did not converge (`IterSolve: Linear iteration did not converge to
  tolerance`, printed from `Max Output Level = 6` up); its
  first `ERROR::` line, and whether it reached `ALL DONE`. Read on from where its last pass
  stopped, it is handed what that pass carried: the last iteration not yet given its solve.
- `status(run)` — that pass ended with the run's exit, to the run-status record: never the exit
  alone, since Elmer exits 0 when a solver module it names fails to load (measured 2026-11-25).
- `read(source)` — the VTU its solve wrote, in its results folder — one file on one rank, a piece
  for each rank on several, its nodes the pieces share taken once — to `form/nodes`, by the one
  builder of it, `parsing.nodes`: each node's coordinates and the formulation's field, by its
  declared name; each node's groups from each cell's `GeometryIds` — a body's cell its Body
  section's number, a boundary's its Boundary Condition section's number plus the offset (100,
  raised tenfold while not above the number of bodies) — the section's mesh numbers as the
  run-status record says Elmer used them (`target bodies`, `target boundaries`), and each group's
  regions in the engine's mesh report. meshio and NumPy, which the environment its read runs in
  provides (`postprocess`), are imported in it.

Standard library only at import.
"""

from __future__ import annotations

import os
import re
import sys
from xml.etree import ElementTree

from femkit.core.sentence import Sentence, say
from femkit.programs import documents
from femkit.programs.engines import form, parsing

#: The input file Elmer's solve runs from, and its comment marker, indent and section close.
INPUT, COMMENT, INDENT, CLOSE = "case.sif", "!", "  ", "End"
#: Each section of Elmer's input, by its name in Elmer's `engine.toml`: the word its heading is, and
#: whether Elmer numbers it — the sections one word names numbered together, in their order, so its
#: output solver is numbered after the physics' solvers.
HEADINGS = {"header": ("Header", False), "simulation": ("Simulation", False), "constants": ("Constants", False),
            "body": ("Body", True), "material": ("Material", True), "body_force": ("Body Force", True),
            "equation": ("Equation", True), "solver": ("Solver", True), "output": ("Solver", True),
            "boundary_condition": ("Boundary Condition", True)}
#: The sections whose lines name their value after the keyword, with no `=`: Elmer's Header.
BARE = {"header"}
#: Elmer's own sections no row writes into, each the grammar's: a Body for each body a line names,
#: naming it and linking its equation and each section of its group it links, by that section's
#: heading word; an Equation for each physics, naming the solvers it runs.
BODY, EQUATION, SOLVER = "body", "equation", "solver"
LINKED = ("material", "body_force")
#: The sections a group's name is written in, `Name = "<group>"`: each body's and each boundary's own.
NAMED = (BODY, "boundary_condition")
#: The artifact type of the VTU a solve writes, which its read takes: the folder its input names for its
#: results (`artifacts.toml`), where Elmer writes, for a stationary solve, its output's name with its
#: one step's number: on one rank `<name>_t0001.vtu`; on N ranks `<name>_t0001.pvtu`, naming one piece
#: for each rank, `<name>_<N>np<k>_t0001.vtu` (measured 2026-11-28 and 2026-12-11 with Elmer 26.2).
VTU = "solve/elmer-vtu"
#: How Elmer's input spells a value its keyword takes negated, the handed value as written: Elmer
#: evaluates `$` as it reads its input, and its echo reports the value it used (measured 2026-11-29
#: with Elmer 26.2, models.md § 6.1).
NEGATED = "Real $ -({})"


def _spell(value) -> str:
    """A handed value in Elmer's syntax: a number as Python writes it back exactly, a truth as
    `True` or `False`, a text in double quotes, several texts each quoted, one after another."""
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, (list, tuple)):
        return " ".join(_spell(v) for v in value)
    return f'"{value}"'


def _yours(value) -> str:
    """One of your own options' values in Elmer's syntax: a text as you wrote it, quotes and all,
    since only you know whether Elmer reads it as a word, `Iterative`, or a quoted text, `"case"`;
    a number and a truth as every handed value is; several, one after another."""
    if isinstance(value, (list, tuple)):
        return " ".join(_yours(v) for v in value)
    return value if isinstance(value, str) else _spell(value)


def _spelled(line: form.Line) -> str:
    """What a line's keyword takes, as Elmer writes it: its row's word as Elmer writes its words; else
    its value, negated in Elmer's own syntax where its row's sign is `-1` (`NEGATED`)."""
    if line.row.word is not None:
        return line.row.word
    value = _spell(line.values[0].value)
    return NEGATED.format(value) if line.row.sign == -1 else value


def mesh(line: form.Line) -> list[tuple[str, str, tuple[str, ...]]]:
    """The hook of the row of femkit's mesh (translation.md § 6.2): `Mesh DB "." "<name>"`, the folder
    ElmerSolver reads its mesh from, named from the folder it runs in, which it takes no option to
    name otherwise (measured 2026-11-28)."""
    return [(line.row.keyword, f'"." {_spell(line.values[0].value)}', tuple(v.handle for v in line.spelled))]


def write(writer_input: form.WriterInput) -> form.Form:
    """The form of Elmer's input for ``writer_input`` (models.md § 9.1; translation.md § 7)."""
    physics = [(s.name, p.name) for s in writer_input.steps for p in s.physics]   # each physics, by its step
    groups = {g.name: g for g in writer_input.groups}
    placed: dict[tuple[str, tuple], list[tuple[int, form.Line]]] = {}     # each line, by its place in the input
    for index, line in enumerate(writer_input.lines):
        if line.row.section is not None:
            where = form.placed(line, writer_input.sections[line.row.section])
            placed.setdefault((line.row.section, where), []).append((index, line))

    def where(section: str) -> list[tuple]:
        """Each place a section is written for, in order: the case once; each physics; each group."""
        written_for = writer_input.sections[section]
        if written_for == form.CASE:
            return [()]
        if written_for == form.STEP:
            return list(dict.fromkeys((s,) for s, _ in physics))
        if written_for == form.PHYSICS:
            return physics
        return [(s, p, g) for g in groups for s, p in physics]

    own: dict[tuple[str, tuple], list[form.Option]] = {}     # each of your own options, by its place in the input
    for o in writer_input.options:
        for at in where(o.place):
            if o.group is None or at[2] == o.group:
                own.setdefault((o.place, at), []).append(o)

    def held(section: str, at: tuple) -> bool:
        """Whether a section is written at ``at``: a line or an option of yours placed there, or one of
        the grammar's own — a body for each body a line or an option names, an equation for each
        physics."""
        if section == BODY:
            return (BODY, at) in own or groups[at[2]].level == documents.BODY and any(
                (s, at) in placed or (s, at) in own
                for s in writer_input.sections if writer_input.sections[s] == form.GROUP)
        return section == EQUATION or (section, at) in placed or (section, at) in own

    numbered: dict[tuple[str, tuple], int] = {}
    counts: dict[str, int] = {}
    order = [(section, at) for section in writer_input.sections for at in where(section) if held(section, at)]
    for section, at in order:
        word, numbers = HEADINGS[section]
        if numbers:
            counts[word] = counts.get(word, 0) + 1
            numbered[(section, at)] = counts[word]
    members: list[form.Section] = []
    rows: dict[int, list[form.Row]] = {}
    yours: list[form.Row] = []
    for section, at in order:
        word, numbers = HEADINGS[section]
        heading = f"{word} {numbered[(section, at)]}" if numbers else word
        entries: list[form.Entry] = []
        if section in NAMED:
            g = groups[at[2]]
            entries.append(form.Entry(line=f"Name = {_spell(g.name)}", handles=(g.value.handle,)))
        if section == BODY:
            entries.append(form.Entry(line=f"Equation = {numbered[(EQUATION, at[:2])]}", own=True))
            entries += [form.Entry(line=f"{HEADINGS[linked][0]} = {numbered[(linked, at)]}", own=True)
                        for linked in LINKED if (linked, at) in numbered]
        if section == EQUATION:
            solvers = [str(numbered[(SOLVER, at)])] if (SOLVER, at) in numbered else []
            entries.append(form.Entry(line=f"Active Solvers({len(solvers)}) = {' '.join(solvers)}", own=True))
        mine = own.get((section, at), [])
        named_ = {o.name.lower() for o in mine}
        stood: dict[str, tuple[str, tuple[str, ...]]] = {}        # femkit's line each of yours stands in place of
        for index, line in placed.get((section, at), []):
            if line.row.keyword is None:          # a row with no keyword: its section alone, naming its group
                continue
            for keyword, text, handles in form.spelled(line, sys.modules[__name__], _spelled):
                if keyword.lower() in named_:     # yours of the same keyword: written in its place
                    was = stood.get(keyword.lower(), ("", ()))
                    stood[keyword.lower()] = (was[0] or text, (*was[1], *handles))
                    continue
                entries.append(form.Entry(line=f"{keyword} {text}" if section in BARE else f"{keyword} = {text}",
                                          handles=handles))
                row = form.parameter(line, handles, heading, keyword, text)
                if row is not None:
                    rows.setdefault(index, []).append(row)
        for o in mine:
            text, (default, replaced) = _yours(o.value.value), stood.pop(o.name.lower(), (None, ()))
            entries.append(form.Entry(line=f"{o.name} {text}" if section in BARE else f"{o.name} = {text}",
                                      handles=(o.value.handle,), replaces=replaced))
            yours.append(form.Row(handle=o.value.handle, section=heading, keyword=o.name, default=default, asked=text))
        members.append(form.Section(heading, tuple(entries)))
    return form.Form(files={INPUT: form.File(members=tuple(members), comment=COMMENT, indent=INDENT, close=CLOSE)},
                     command=("ElmerSolver", INPUT), writes=writer_input.writes,
                     parameters=(*(r for i in sorted(rows) for r in rows[i]), *yours))


# ------------------------------------------------------------------ status

ECHO = re.compile(r"^(?P<section>[a-z][^:]*?) :: (?P<keyword>.+?) (?:Integer|Real|Logical|String|File)\s+(?P<value>.*?)\s*$")
ITERATION = re.compile(r"^\s+(\d+)\s+([-+0-9.]+E[-+]\d+)\s*$")
CHANGE = re.compile(r"^ComputeChange: (NS|SS) \(ITER=\d+\) \(NRM,RELC\): \(\s*(\S+)\s+\S+\s*\) :: (.+?)\s*$")
NORM = re.compile(r"^\w+:\s+Result Norm\s+:\s+(\S+)\s*$")
TIMED = re.compile(r"^(\w+):\s+(Assembly|Solve) \(s\)\s+:\s+(\S+)\s*$")
TOTAL = re.compile(r"^SOLVER TOTAL TIME\(CPU,REAL\):\s+\S+\s+(\S+)\s*$")
#: Elmer's word for a linear solve that stopped at its iteration limit, printed from `Max Output
#: Level = 6` up (measured 2026-11-28): the marker of a solve that did not converge.
UNCONVERGED = "IterSolve: Linear iteration did not converge to tolerance"
DONE, ERROR, ECHOING = "ALL DONE", "ERROR::", "ListEchoKeywords:"


def progress(run: "parsing.Run", carry: dict | None = None) -> "parsing.Reading":
    """An Elmer run as far as its log goes, from where its last pass stopped (models.md § 9.1): its
    reading pass. It carries on the last iteration read whose solve Elmer has not named yet, which a
    later `ComputeChange:` line names."""
    steps, phases, iterations, converged, used, norm = [], [], [], {}, {}, {}
    waiting = (carry or {}).get("pending")    # the last iteration its last pass left unnamed
    pending: list[tuple[int, float]] = [(waiting["n"], waiting["residual"])] if waiting else []
    last: dict | None = None                  # the last iteration read
    unconverged, result_norm, echoing, errors, done = False, None, False, [], False
    for line in run.log.splitlines():
        if line.startswith(ECHOING):
            echoing = True
            continue
        if echoing and (found := ECHO.match(line)):
            used[parsing.used(found["section"], found["keyword"])] = found["value"]
            continue
        if line.startswith("MAIN:") or line.startswith("SOLVER TOTAL"):
            echoing = False
        if (found := ITERATION.match(line)):
            pending.append((int(found[1]), float(found[2])))
            last = {"solve": None, "n": int(found[1]), "residual": float(found[2])}
        elif UNCONVERGED in line:
            unconverged = True
        elif (found := NORM.match(line)):
            result_norm = float(found[1])
        elif (found := CHANGE.match(line)):
            solve = found[3]
            iterations += [{"solve": solve, "n": n, "residual": r} for n, r in pending]
            if pending:
                last = iterations[-1]
            pending = []
            if found[1] == "NS":
                converged[solve] = not unconverged
                unconverged = False
            norm[solve] = result_norm if result_norm is not None else float(found[2])
            result_norm = None
        elif (found := TIMED.match(line)):
            phases.append({"name": f"{found[1]}: {found[2].lower()}", "time": float(found[3])})
            steps.append(phases[-1])
        elif (found := TOTAL.match(line)):                 # a step of its record, and no solver phase
            steps.append({"name": "the whole run", "time": float(found[1])})
        if DONE in line:
            done = True
        if line.startswith(ERROR):
            errors.append(line.strip())
    unnamed = {"solve": None, "n": pending[-1][0], "residual": pending[-1][1]} if pending else None
    return parsing.Reading(steps=steps, phases=phases, iterations=iterations, iteration=last, converged=converged,
                           used=used, norm=norm, error=Sentence.plain(errors[0]) if errors else None, done=done,
                           carry={"pending": unnamed})


def status(run: "parsing.Run") -> dict:
    """The run-status record of an Elmer run from its log and its exit (models.md § 9.1): its reading
    pass, ended with its exit."""
    found = progress(run)
    exited = say("ElmerSolver exited {status}", status=run.exit)
    stopped = None if found.done else exited if run.exit not in (0, None) else \
        say("its log does not end {done}", done=DONE)
    return parsing.ended(run, found, stopped, exited)


# ------------------------------------------------------------------ read

def _sections(used: dict) -> tuple[dict[int, set[int]], dict[int, set[int]]]:
    """Each Body and Boundary Condition section's mesh numbers, as Elmer echoed it used them."""
    bodies: dict[int, set[int]] = {}
    boundaries: dict[int, set[int]] = {}
    for key, value in used.items():
        section, keyword = parsing.section_and_keyword(key)
        if keyword == "target bodies" and section.startswith("body "):
            bodies[int(section.split()[1])] = {int(v) for v in value.split()}
        elif keyword == "target boundaries" and section.startswith("boundary condition "):
            boundaries[int(section.split()[2])] = {int(v) for v in value.split()}
    return bodies, boundaries


def pieces(folder: str) -> list[str]:
    """The VTU files of the solve whose results folder is ``folder``, as Elmer wrote them whatever the
    process count: the pieces its one `.pvtu` names, one for each rank, in their order; else its one
    `.vtu` (measured 2026-12-11 with Elmer 26.2). meshio reads each piece alone, never the `.pvtu`."""
    held = sorted(os.listdir(folder))
    parallel = [f for f in held if f.endswith("_t0001.pvtu")]
    if parallel:
        root = ElementTree.parse(os.path.join(folder, parallel[0])).getroot()
        return [os.path.join(folder, p.get("Source")) for p in root.iter("Piece")]
    return [os.path.join(folder, f) for f in held if f.endswith("_t0001.vtu")]


def read(source: "parsing.Source"):
    """`form/nodes` from the VTU a solve wrote into its results folder (models.md § 9.1; workflow.md
    § 2.4): on one rank its one file; on several, each rank's piece, every node the pieces share
    taken once, by its coordinates, a member of each group any piece puts it in — so the same
    stages read a solve on one rank or many."""
    # inside: only the environment a run enters provides them; femkit's own process imports this module too
    import meshio
    import numpy

    doc = source.read
    bodies, boundaries = _sections(source.status["used"])
    offset = 100
    while offset <= len(bodies):
        offset *= 10
    names = sorted(source.groups)
    regions = {name: {int(r) for r in source.groups[name]} for name in names}
    field = doc["field"]
    points, values, members = [], [], []
    for path in pieces(str(source.files[parsing.shared(VTU)])):
        vtu = meshio.read(path)
        member = numpy.zeros((len(vtu.points), len(names)), dtype="i1")
        for block, ids in zip(vtu.cells, vtu.cell_data["GeometryIds"]):
            for gid in numpy.unique(ids):
                gid = int(gid)
                targets = boundaries.get(gid - offset, set()) if gid > offset else bodies.get(gid, set())
                nodes = numpy.unique(block.data[ids == gid])
                for j, name in enumerate(names):
                    if targets & regions[name]:
                        member[nodes, j] = 1
        points.append(numpy.asarray(vtu.points))
        values.append(numpy.asarray(vtu.point_data[field.lower()]).reshape(-1))      # Elmer's own name
        members.append(member)
    xyz, first, which = numpy.unique(numpy.concatenate(points), axis=0, return_index=True, return_inverse=True)
    order = numpy.argsort(first)                             # each node where a piece first gives it
    member = numpy.zeros((len(xyz), len(names)), dtype="i1")
    numpy.maximum.at(member, numpy.asarray(which).reshape(-1), numpy.concatenate(members))
    return parsing.nodes(doc, xyz[order], numpy.concatenate(values)[first][order], names, member[order])


#: What the one generic test of every parser runs this one on, each fixture's files in `fixtures/`
#: beside it (models.md § 9.1): the case's lines, before any engine — the one case every parser's
#: write fixture names, `engines/fixtures/` — which the match gives the write, and the entries its
#: form must hold, each section's by its heading; and logs and results Elmer 26.2 wrote, 2026-11-28.
FIXTURES = (
    parsing.Fixture("write", {"lines": "lines.json"},
                    {"Header": ['Results Directory "results"'], "Solver 1": ['Element = "n:1"'],
                     "Solver 2": ['Output File Name = "case"'],
                     "Material 1": ["Relative Permittivity = 1.0"], "Boundary Condition 2": ["Potential = 0.0"],
                     "Boundary Condition 3": ["Surface Charge Density = 1e-09"],
                     "Boundary Condition 4": ["Surface Charge Density = Real $ -(1e-09)"]}),
    parsing.Fixture("status", {"log": "finished.log", "exit": 0},
                    {"outcome": "finished", "converged": {"electrostatics": True},
                     "used.boundary condition 2 :: target boundaries": "12"}),
    parsing.Fixture("status", {"log": "not_converged.log", "exit": 0},
                    {"outcome": "not-converged", "converged": {"electrostatics": False}}),
    parsing.Fixture("status", {"log": "iteration_limit.log", "exit": 1},
                    {"outcome": "failed", "reason": Sentence.plain(
                        "ERROR:: IterSolve: Numerical Error: Too many iterations were needed.").data()}),
    parsing.Fixture("read", {"files": {"outputs.elmer_vtu": "results"}, "log": "finished.log", "exit": 0,
                             "formulation": "electrostatics", "dimension": 2,
                             "groups": {"square": [7], "left": [11], "right": [12], "sides": [13]}},
                    {"nodes": 144, "groups": ["left", "right", "sides", "square"], "left.x.max": 0.0,
                     "right.x.min": 1.0}),
)


if __name__ == "__main__":
    sys.exit(parsing.main(sys.modules[__name__], sys.argv[1:]))
