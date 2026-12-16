"""Elmer's parser (models.md § 9.1; ADR 0027 decision 22): the one module that knows Elmer's
formats, by the one API of `femkit/engines/parsing.py`.

- `write(handed)` — a case's structure to the form of Elmer's input file, `case.sif`, spelling each
  value it is handed in Elmer's syntax: each group by its name, `Use Mesh Names`, its mesh
  `Mesh DB "." "mesh"`, `Max Output Level = 6`, `Echo Keywords at End`, and a VTU of the potential
  with each cell's `GeometryIds`, its `Results Directory` the folder it is handed for that VTU and
  its `Output File Name` its definition's declared default, every one of these measured 2026-11-28
  with Elmer 26.2; each condition,
  material property and constant, the dimension's meaning, the step's kind and the element by its row
  of Elmer's definition's translation table, applied generically — one with no row refused by name.
  A group of the frame's dimension is a Body section, with its Material and, where a condition holds
  it, its Body Force — a body held at a potential, `Potential = v` there (ElmerSolver Manual § 8.1) —
  any other a Boundary Condition; a condition by its kind's row at the group's level, so a material
  on a group that is no body, and a condition at a level its kind has no row of, are refused by name
  too; so is a group the conversion that makes Elmer's mesh does not keep, and everything stated on
  it (models.md § 9.1). In a body the physics holds, the property it is handed is its map's
  placeholder, its origin saying so. It converts nothing and names no origin.
- `status(run)` — Elmer's log and exit code to the run-status record: the values it resolved,
  echoed after `ListEchoKeywords`; each linear iteration's residual; each solve's `ComputeChange`
  norm and its `Result Norm`; each solver's assembly and solve times; whether a linear solve did not
  converge (`IterSolve: Linear iteration did not converge to tolerance`, printed from `Max Output
  Level = 6` up); its `ALL DONE` and `ERROR::` lines and its exit — never the exit alone, since
  Elmer exits 0 when a solver module it names fails to load (measured 2026-11-25).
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

if __package__:                              # femkit's own process
    from femkit.core.sentence import Sentence, one_of, say
    from femkit.engines import form, parsing
    from femkit.engines.stages import documents
else:                                        # in a stage's job, beside it
    import documents
    import form
    import parsing
    from sentence import Sentence, one_of, say

#: The input file Elmer's solve runs from, and its comment marker, indent and section close.
INPUT, COMMENT, INDENT, CLOSE = "case.sif", "!", "  ", "End"
#: The two sections a parameters row names by their headings, as the input writes them: each row
#: spells its section and keyword as the input does, and `parsing.used` joins them.
SIMULATION, SOLVER = "Simulation", "Solver 1"
#: The artifact type of the VTU a solve writes: the folder its input names for its results.
VTU = "solve/elmer-vtu"
#: The folder a solve's VTU lies in, one name in its run (`artifacts.toml`), and the file Elmer
#: writes there for a stationary solve, its output's name with its one step's number: on one rank
#: `<name>_t0001.vtu`; on N ranks `<name>_t0001.pvtu`, naming one piece for each rank,
#: `<name>_<N>np<k>_t0001.vtu` (measured 2026-11-28 and 2026-12-11 with Elmer 26.2).
FOLDER = re.compile(r"[^/.]+")


def _spell(value) -> str:
    """A handed value in Elmer's syntax: a number as Python writes it back exactly, a truth as
    `True` or `False`, a text in double quotes."""
    if isinstance(value, bool):
        return "True" if value else "False"
    if isinstance(value, (int, float)):
        return repr(value)
    return f'"{value}"'


def _entry(keyword: str, v: form.Value, raw: bool = False) -> form.Entry:
    return form.Entry(line=f"{keyword} = {v.value if raw else _spell(v.value)}", handles=(v.handle,))


#: How Elmer's input spells a value its keyword takes negated, the handed value as written: Elmer
#: evaluates `$` as it reads its input, and its echo reports the value it used (measured 2026-11-29
#: with Elmer 26.2, models.md § 6.1).
NEGATED = "Real $ -({})"


def _worded(row: form.Word, *handed: form.Value) -> form.Entry:
    """The line spelling handed words by their row of Elmer's definition's table: its keyword and
    Elmer's own word, as its input writes it."""
    return form.Entry(line=f"{row.keyword} = {row.word}", handles=tuple(v.handle for v in handed))


def _stated(handed: form.Handed, g: form.Group) -> list[str]:
    """The handle of each value stated on the group ``g``: its material's properties, and each value
    of a condition or source on it."""
    return [v.handle for v in handed.materials.get(g.name, {}).values()] + \
        [v.handle for c in (*handed.conditions, *handed.sources) if c.group == g.name for v in c.values.values()]


def _meaning(handed: form.Handed, refused: list) -> list[form.Entry]:
    """The line spelling the dimension's meaning by its row of `[inputs.meanings]`; none, the meaning
    named, where Elmer's table has no row for it at all."""
    row = handed.meanings.get(handed.meaning.value)
    if row is None:
        refused.append((handed.meaning.handle, say("femkit has no translation of the meaning {meaning} for Elmer",
                                                   meaning=handed.meaning.value)))
        return []
    return [_worded(row, handed.meaning)]


def _step(handed: form.Handed, refused: list) -> list[form.Entry]:
    """The line spelling the step's kind by its row of `[inputs.steps]`; none, refused by name, where
    there is no row."""
    row = handed.steps.get(handed.step.value)
    if row is None:
        refused.append((handed.step.handle, say("femkit has no translation of the step kind {kind} for Elmer",
                                                kind=handed.step.value)))
        return []
    return [_worded(row, handed.step)]


def _element(handed: form.Handed, refused: list) -> list[form.Entry]:
    """The one line spelling the element's family and its degree, each handed, by its row of
    `[inputs.elements]`; none, the family or the degree refused by name, where there is no row."""
    family, degree = handed.numerics["element.family"], handed.numerics["element.degree"]
    degrees = handed.elements.get(family.value)
    if degrees is None:
        refused.append((family.handle, say("femkit has no translation of the element family {family} for Elmer: "
                                           "it writes {families}", family=family.value, families=list(handed.elements))))
    elif degree.value not in degrees:
        refused.append((degree.handle, say("femkit has no translation of {family} elements of degree {degree} for "
                                           "Elmer: it writes degree {degrees}", family=family.value,
                                           degree=degree.value, degrees=one_of(degrees))))
    else:
        return [_worded(degrees[degree.value], family, degree)]
    return []


def _constants(handed: form.Handed, refused: list) -> list[form.Entry]:
    """Each constant by its row of `[inputs.constants]`, as a property's; one with no row refused by
    name."""
    entries = []
    for name, v in handed.constants.items():
        t = handed.constant_rows.get(name)
        if t is None:
            refused.append((v.handle, say("femkit has no translation of the constant {name} for Elmer", name=name)))
            continue
        entries.append(form.Entry(line=f"{t.keyword} = {_translated(t, v)}", handles=(v.handle,)))
    return entries


def _condition(handed: form.Handed, c: form.Condition | None, g: form.Group, section: str, refused: list,
               rows: list) -> list[form.Entry]:
    """Each line of the condition ``c`` on the group ``g``, by its kind's rows at the group's level,
    in the section ``section``, each with its parameters row; a kind with no row at that level
    refused by name, as is a parameter with none; none for no condition."""
    if c is None:
        return []
    level = documents.placed(g.dimension, handed.dimension)
    table = handed.translation.get(c.kind, {}).get(level)
    if table is None:
        refused += [(h, say("femkit has no translation of the condition {kind} on {group}, {what}, for Elmer",
                            kind=c.kind, group=g.name, what=Sentence.plain(_called(g, handed))))
                    for h in [v.handle for v in c.values.values()] or [g.value.handle]]
        return []
    entries = []
    for param, v in c.values.items():
        t = table.get(param)
        if t is None:
            refused.append((v.handle, say("femkit has no translation of {kind}'s {parameter} for Elmer",
                                          kind=c.kind, parameter=param)))
            continue
        asked = _translated(t, v)
        entries.append(form.Entry(line=f"{t.keyword} = {asked}", handles=(v.handle,)))
        rows.append(form.Row(handle=v.handle, section=section, keyword=t.keyword, default=None, asked=asked))
    return entries


def _called(g: form.Group, handed: form.Handed) -> str:
    """The group ``g`` as a message calls it (`documents.called`): a body, a face, an edge, a point."""
    return documents.called(g.dimension, handed.dimension) or f"of dimension {g.dimension}"


def write(handed: form.Handed) -> form.Form:
    """The form of Elmer's input for ``handed`` (models.md § 9.1), by the writer of its formulation
    (`FORMULATIONS`); a formulation it has none for refused by name."""
    writer = FORMULATIONS.get(handed.formulation)
    if writer is None:
        return form.Form(files={}, command=(), writes=(), refused=((handed.formulation, say(
            "femkit can write only {formulations} for Elmer", formulations=list(FORMULATIONS))),))
    return writer(handed)


def _electrostatics(handed: form.Handed) -> form.Form:
    """The form of Elmer's input for an `electrostatics` case: each condition, material property and
    constant, the meaning, the step's kind and the element by its row of Elmer's definition's
    translation table, as it is handed — a condition on a body in its Body Force section, on any
    other group in its Boundary Condition; one with no row, a material on a group that is no body and
    a VTU file not of Elmer's naming refused by name."""
    refused: list[tuple[str, Sentence]] = []
    d = handed.defaults
    vtu = handed.writes.get(VTU)
    named = vtu is not None and FOLDER.fullmatch(vtu.value) is not None
    if vtu is None:
        refused.append((VTU, say("Elmer's solve writes {type}, which Elmer's definition does not say it may write",
                                 type=VTU)))
    elif not named:
        refused.append((vtu.handle, say("Elmer writes its VTU into the one folder its input names for its results, "
                                        "not {file}", file=vtu.value)))
    header = form.Section("Header", (
        form.Entry("CHECK KEYWORDS Warn"),
        form.Entry(line=f'Mesh DB "." {_spell(handed.mesh.value)}', handles=(handed.mesh.handle,)),
        *((form.Entry(line=f"Results Directory {_spell(vtu.value)}", handles=(vtu.handle,)),)
          if named else ())))
    simulation = form.Section(SIMULATION, (
        _entry("Max Output Level", d["output_level"]),
        *_meaning(handed, refused),
        *_step(handed, refused),
        _entry("Steady State Max Iterations", d["steady_iterations"]),
        _entry("Coordinate Scaling", handed.scaling),
        form.Entry(line=f"Use Mesh Names = {_spell(d['names'].value)}", handles=(d["names"].handle,)),
        form.Entry(line=f"Echo Keywords at End = Logical {_spell(d['echo'].value)}", handles=(d["echo"].handle,))))
    constants = form.Section("Constants", tuple(_constants(handed, refused)))
    # A group Elmer's mesh does not keep has nothing written on it; of the rest, one of the frame's
    # dimension is a Body section, any other a Boundary Condition: femkit writes a material in a
    # body's section alone, a condition by its kind's row at the group's level (models.md § 9.1).
    for g in (g for g in handed.groups if not g.kept):
        refused.append((g.value.handle, say("the conversion that makes Elmer's mesh does not keep {group}, of "
                                            "dimension {dimension}, so nothing can be written on it; state it on a "
                                            "group the mesh keeps", group=g.name, dimension=g.dimension)))
        refused += [(h, say("it stands on {group}", group=g.name)) for h in _stated(handed, g)]
    bodies = [g for g in handed.groups if g.kept and documents.placed(g.dimension, handed.dimension) == documents.BODY]
    boundaries = [g for g in handed.groups if g.kept and g not in bodies]
    for g in boundaries:
        refused += [(v.handle, say("femkit writes a material for Elmer on a body alone, and {group} is of dimension "
                                   "{dimension}, below the frame's {frame}: give the material to a body", group=g.name,
                                   dimension=g.dimension, frame=handed.dimension))
                    for v in handed.materials.get(g.name, {}).values()]
    conditions = {c.group: c for c in handed.conditions}
    members: list = [header, simulation, constants]
    rows: list[form.Row] = [_default_row(SIMULATION, "Steady State Max Iterations", d["steady_iterations"])]
    forces: list[form.Section] = []
    for n, g in enumerate(bodies, 1):
        force = f"Body Force {len(forces) + 1}"
        held = _condition(handed, conditions.get(g.name), g, force, refused, rows)
        if held:                          # a body a condition holds: its Body Force, numbered among them
            forces.append(form.Section(force, tuple(held)))
        members.append(form.Section(f"Body {n}", (
            form.Entry(line=f"Name = {_spell(g.name)}", handles=(g.value.handle,)), form.Entry("Equation = 1"),
            form.Entry(f"Material = {n}"), *((form.Entry(f"Body Force = {len(forces)}"),) if held else ()))))
        props, material = [], f"Material {n}"
        for prop, v in handed.materials.get(g.name, {}).items():
            t = handed.properties.get(prop)
            if t is None:
                refused.append((v.handle, say("femkit has no translation of the property {property} for Elmer",
                                              property=prop)))
                continue
            asked = _translated(t, v)
            props.append(form.Entry(line=f"{t.keyword} = {asked}", handles=(v.handle,)))
            rows.append(form.Row(handle=v.handle, section=material, keyword=t.keyword, default=None, asked=asked))
        members.append(form.Section(material, tuple(props)))
    members += forces
    members.append(form.Section("Equation 1", (form.Entry("Active Solvers(1) = 1"),)))
    solver = [form.Entry('Equation = "Electrostatics"'), form.Entry('Procedure = "StatElecSolve" "StatElecSolver"'),
              form.Entry(f'Variable = "{handed.unknown.capitalize()}"'),
              form.Entry("Calculate Electric Field = False"), form.Entry("Calculate Electric Energy = False")]
    kind = handed.numerics["solver.kind"]
    if kind.value == "direct":
        solver += [form.Entry(line="Linear System Solver = Direct", handles=(kind.handle,)),
                   _entry("Linear System Direct Method", d["direct_method"], raw=True)]
    else:
        tolerance = handed.numerics["solver.tolerance"]
        solver += [form.Entry(line="Linear System Solver = Iterative", handles=(kind.handle,)),
                   _entry("Linear System Iterative Method", d["iterative_method"], raw=True),
                   _entry("Linear System Preconditioning", d["preconditioning"], raw=True),
                   _entry("Linear System Max Iterations", d["max_iterations"]),
                   _entry("Linear System Convergence Tolerance", tolerance)]
        rows.append(form.Row(handle=tolerance.handle, section=SOLVER, keyword="Linear System Convergence Tolerance",
                             default=None, asked=_spell(tolerance.value)))
        rows.append(_default_row(SOLVER, "Linear System Max Iterations", d["max_iterations"]))
    solver += _element(handed, refused)
    solver += [_entry("Nonlinear System Max Iterations", d["nonlinear_iterations"]),
               _entry("Steady State Convergence Tolerance", d["steady_tolerance"])]
    rows += [_default_row(SOLVER, "Nonlinear System Max Iterations", d["nonlinear_iterations"]),
             _default_row(SOLVER, "Steady State Convergence Tolerance", d["steady_tolerance"])]
    members.append(form.Section(SOLVER, tuple(solver)))
    members.append(form.Section("Solver 2", (
        form.Entry("Exec Solver = After Simulation"), form.Entry('Equation = "VtuOut"'),
        form.Entry('Procedure = "ResultOutputSolve" "ResultOutputSolver"'),
        _entry("Output File Name", d["output_name"]),
        form.Entry("Output Format = vtu"), form.Entry("Save Geometry Ids = Logical True"))))
    for n, g in enumerate(boundaries, 1):
        boundary = f"Boundary Condition {n}"
        members.append(form.Section(boundary, (
            form.Entry(line=f"Name = {_spell(g.name)}", handles=(g.value.handle,)),
            *_condition(handed, conditions.get(g.name), g, boundary, refused, rows))))
    for s in (s for s in handed.sources if s.group not in {g.name for g in handed.groups if not g.kept}):
        refused += [(v.handle, say("femkit has no translation of the source {kind} for Elmer", kind=s.kind))
                    for v in s.values.values()]
    rows.append(form.Row(handle=handed.scaling.handle, section=SIMULATION, keyword="Coordinate Scaling",
                         default=None, asked=_spell(handed.scaling.value)))
    return form.Form(files={INPUT: form.File(members=tuple(members), comment=COMMENT, indent=INDENT, close=CLOSE)},
                     command=("ElmerSolver", INPUT), writes=(VTU,), parameters=tuple(rows),
                     refused=tuple(refused))


def _translated(t: form.Translation, v: form.Value) -> str:
    """A handed value as its engine's keyword takes it, by the row of Elmer's definition's table:
    as handed, or negated in Elmer's own syntax (`NEGATED`) — the value always as femkit handed it."""
    return _spell(v.value) if t.sign == 1 else NEGATED.format(_spell(v.value))


def _default_row(section: str, keyword: str, v: form.Value) -> form.Row:
    """A parameter the engine's declared default gives, as asked: its default."""
    return form.Row(handle=v.handle, section=section, keyword=keyword, default=_spell(v.value), asked=_spell(v.value))


#: Each formulation Elmer's parser writes, by its name: its writer.
FORMULATIONS = {"electrostatics": _electrostatics}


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


def status(run: "parsing.Run") -> dict:
    """The run-status record of an Elmer run from its log and its exit (models.md § 9.1)."""
    steps, iterations, converged, used, norm = [], [], {}, {}, {}
    pending: list[tuple[int, float]] = []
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
        elif UNCONVERGED in line:
            unconverged = True
        elif (found := NORM.match(line)):
            result_norm = float(found[1])
        elif (found := CHANGE.match(line)):
            solve = found[3]
            iterations += [{"solve": solve, "n": n, "residual": r} for n, r in pending]
            pending = []
            if found[1] == "NS":
                converged[solve] = not unconverged
                unconverged = False
            norm[solve] = result_norm if result_norm is not None else float(found[2])
            result_norm = None
        elif (found := TIMED.match(line)):
            steps.append({"name": f"{found[1]}: {found[2].lower()}", "time": float(found[3])})
        elif (found := TOTAL.match(line)):
            steps.append({"name": "the whole run", "time": float(found[1])})
        if DONE in line:
            done = True
        if line.startswith(ERROR):
            errors.append(line.strip())
    exited = say("ElmerSolver exited {status}", status=run.exit)
    stopped = None if done else exited if run.exit not in (0, None) else say("its log does not end {done}", done=DONE)
    return parsing.ended(run, Sentence.plain(errors[0]) if errors else None, stopped, exited, steps, iterations,
                         converged, used, norm)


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
    import xml.etree.ElementTree as tree

    held = sorted(os.listdir(folder))
    parallel = [f for f in held if f.endswith("_t0001.pvtu")]
    if parallel:
        root = tree.parse(os.path.join(folder, parallel[0])).getroot()
        return [os.path.join(folder, p.get("Source")) for p in root.iter("Piece")]
    return [os.path.join(folder, f) for f in held if f.endswith("_t0001.vtu")]


def read(source: "parsing.Source"):
    """`form/nodes` from the VTU a solve wrote into its results folder (models.md § 9.1; workflow.md
    § 2.4): on one rank its one file; on several, each rank's piece, every node the pieces share
    taken once, by its coordinates, a member of each group any piece puts it in — so the same
    stages read a solve on one rank or many."""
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
#: beside it (models.md § 9.1): a handed case and the entries its form must hold, each section's by
#: its heading; the runs that measured each row of its definition's translation table, 2026-11-29
#: with Elmer 26.2 (models.md § 6.1); and logs and results Elmer 26.2 wrote, measured 2026-11-28.
FIXTURES = (
    parsing.Fixture("write", {"measured": "measured.json"}, {}),
    parsing.Fixture("write", {"handed": "handed.json"},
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
