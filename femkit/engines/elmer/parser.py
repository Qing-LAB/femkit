"""Elmer's parser (models.md § 9.1; ADR 0027 decision 22): the one module that knows Elmer's
formats, by the one API of `femkit/engines/parsing.py`.

- `write(handed)` — a case's structure to the form of Elmer's input file, `case.sif`, spelling each
  value it is handed in Elmer's syntax: each group by its name, `Use Mesh Names`, its mesh
  `Mesh DB "." "mesh"`, `Max Output Level = 6`, `Echo Keywords at End`, and a VTU of the potential
  with each cell's `GeometryIds`, its `Results Directory` and `Output File Name` read from the file
  it is handed for that VTU, every one of these measured 2026-11-28 with Elmer 26.2; each condition
  and each material property by its row of Elmer's definition's translation table. It converts
  nothing and names no origin.
- `status(run)` — Elmer's log and exit code to the run-status record: the values it resolved,
  echoed after `ListEchoKeywords`; each linear iteration's residual; each solve's `ComputeChange`
  norm and its `Result Norm`; each solver's assembly and solve times; whether a linear solve did not
  converge (`IterSolve: Linear iteration did not converge to tolerance`, printed from `Max Output
  Level = 6` up); its `ALL DONE` and `ERROR::` lines and its exit — never the exit alone, since
  Elmer exits 0 when a solver module it names fails to load (measured 2026-11-25).
- `read(source)` — the VTU its solve wrote to `form/nodes`: each node's coordinates and the
  formulation's field, by its declared name; each node's groups from each cell's `GeometryIds` —
  a body's cell its Body section's number, a boundary's its Boundary Condition section's number
  plus the offset (100, raised tenfold while not above the number of bodies) — the section's mesh
  numbers as the run-status record says Elmer used them (`target bodies`, `target boundaries`),
  and each group's regions in the engine's mesh report. meshio, numpy and xarray, which the
  environment its read runs in provides (`postprocess`), are imported in it.

Standard library only at import.
"""

from __future__ import annotations

import re
import sys

if __package__:                              # femkit's own process
    from femkit.engines import form, parsing
else:                                        # in a stage's job, beside it
    import form
    import parsing

ENGINE = "elmer"
#: The input file Elmer's solve runs from, and its comment marker, indent and section close.
INPUT, COMMENT, INDENT, CLOSE = "case.sif", "!", "  ", "End"
#: The artifact type of the VTU a solve on one rank writes.
VTU = "solve/elmer-vtu"
#: How Elmer names the VTU of a stationary solve on one rank: its output's name with its one step's
#: number, `<name>_t0001.vtu`, in its results folder (measured 2026-11-28 with Elmer 26.2).
ONE_RANK = re.compile(r"(?P<folder>[^/]+)/(?P<name>[^/]+)_t0001\.vtu")
#: Each element family Elmer's parser writes, by femkit's name: Elmer's element definition at each
#: degree it writes — a nodal unknown on each node of the mesh's own elements, StatElecSolver
#: refusing a p-element (measured 2026-11-28).
ELEMENTS = {"lagrange": {1: "n:1"}}
#: Elmer's word for each of femkit's places' kinds of section: a body, else a boundary.
BODY = "body"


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
#: What a 2-D `electrostatics` means, by Elmer's coordinate system.
MEANINGS = {"per unit depth": "Cartesian", "axisymmetric": "Axi Symmetric", "full": "Cartesian"}
#: The step kinds by Elmer's simulation type.
STEPS = {"stationary": "Steady state"}


def write(handed: form.Handed) -> form.Form:
    """The form of Elmer's input for ``handed`` (models.md § 9.1), by the writer of its formulation
    (`FORMULATIONS`); a formulation it has none for refused by name."""
    writer = FORMULATIONS.get(handed.formulation)
    if writer is None:
        return form.Form(files={}, command=(), writes=(), refused=((handed.formulation, "Elmer's parser writes "
                                                                    f"{', '.join(FORMULATIONS)} alone"),))
    return writer(handed)


def _electrostatics(handed: form.Handed) -> form.Form:
    """The form of Elmer's input for an `electrostatics` case: each condition and each material
    property by its row of Elmer's definition's translation table, as it is handed; a kind or a
    property with no row, an element family it does not write and a VTU file not of Elmer's naming
    refused by name."""
    refused: list[tuple[str, str]] = []
    d = handed.defaults
    vtu = handed.writes.get(VTU)
    named = ONE_RANK.fullmatch(vtu.value) if vtu is not None else None
    if vtu is None:
        refused.append((VTU, f"Elmer's solve writes {VTU}, which Elmer's definition does not say it may write"))
    elif named is None:
        refused.append((vtu.handle, f"Elmer writes the VTU of a stationary solve on one rank as "
                                    f"<folder>/<name>_t0001.vtu, not {vtu.value}"))
    header = form.Section("Header", (
        form.Entry("CHECK KEYWORDS Warn"),
        form.Entry(line=f'Mesh DB "." {_spell(handed.mesh.value)}', handles=(handed.mesh.handle,)),
        *((form.Entry(line=f"Results Directory {_spell(named['folder'])}", handles=(vtu.handle,)),)
          if named is not None else ())))
    simulation = form.Section("Simulation", (
        _entry("Max Output Level", d["output_level"]),
        form.Entry(line=f"Coordinate System = {MEANINGS[handed.meaning.value]}", handles=(handed.meaning.handle,)),
        form.Entry(line=f"Simulation Type = {STEPS[handed.step.value]}", handles=(handed.step.handle,)),
        _entry("Steady State Max Iterations", d["steady_iterations"]),
        _entry("Coordinate Scaling", handed.scaling),
        form.Entry(line=f"Use Mesh Names = {_spell(d['names'].value)}", handles=(d["names"].handle,)),
        form.Entry(line=f"Echo Keywords at End = Logical {_spell(d['echo'].value)}", handles=(d["echo"].handle,))))
    constants = form.Section("Constants", tuple(
        _entry("Permittivity Of Vacuum", v) for k, v in handed.constants.items() if k == "vacuum_permittivity"))
    bodies = [g for g in handed.groups if g.place == BODY]
    boundaries = [g for g in handed.groups if g.place != BODY]
    members: list = [header, simulation, constants]
    rows: list[form.Row] = [_default_row("simulation", "Steady State Max Iterations", d["steady_iterations"])]
    for n, g in enumerate(bodies, 1):
        members.append(form.Section(f"Body {n}", (
            form.Entry(line=f"Name = {_spell(g.name)}", handles=(g.value.handle,)), form.Entry("Equation = 1"),
            form.Entry(f"Material = {n}"))))
        props = []
        for prop, v in handed.materials.get(g.name, {}).items():
            t = handed.properties.get(prop)
            if t is None:
                refused.append((v.handle, f"Elmer's definition declares no row for the property {prop}: Elmer cannot "
                                          "take it"))
                continue
            asked = _translated(t, v)
            props.append(form.Entry(line=f"{t.keyword} = {asked}", handles=(v.handle,)))
            rows.append(form.Row(handle=v.handle, section=f"material {n}", keyword=t.keyword.lower(), default=None,
                                 asked=asked))
        members.append(form.Section(f"Material {n}", tuple(props)))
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
        rows.append(form.Row(handle=tolerance.handle, section="solver 1", keyword="linear system convergence tolerance",
                             default=None, asked=_spell(tolerance.value)))
        rows.append(_default_row("solver 1", "Linear System Max Iterations", d["max_iterations"]))
    family, degree = handed.numerics["element.family"], handed.numerics["element.degree"]
    degrees = ELEMENTS.get(family.value)
    if degrees is None:
        refused.append((family.handle, f"Elmer's parser writes {', '.join(ELEMENTS)} elements alone, not "
                                       f"{family.value}"))
    elif degree.value not in degrees:
        refused.append((degree.handle, f"Elmer's parser writes {family.value} elements of degree "
                                       f"{', '.join(map(str, degrees))} alone: StatElecSolver takes no p-element"))
    else:                   # one line spelling the family and the degree, each handed
        solver.append(form.Entry(line=f"Element = {_spell(degrees[degree.value])}",
                                 handles=(family.handle, degree.handle)))
    solver += [_entry("Nonlinear System Max Iterations", d["nonlinear_iterations"]),
               _entry("Steady State Convergence Tolerance", d["steady_tolerance"])]
    rows += [_default_row("solver 1", "Nonlinear System Max Iterations", d["nonlinear_iterations"]),
             _default_row("solver 1", "Steady State Convergence Tolerance", d["steady_tolerance"])]
    members.append(form.Section("Solver 1", tuple(solver)))
    members.append(form.Section("Solver 2", (
        form.Entry("Exec Solver = After Simulation"), form.Entry('Equation = "VtuOut"'),
        form.Entry('Procedure = "ResultOutputSolve" "ResultOutputSolver"'),
        *((form.Entry(line=f"Output File Name = {_spell(named['name'])}", handles=(vtu.handle,)),)
          if named is not None else ()),
        form.Entry("Output Format = vtu"), form.Entry("Save Geometry Ids = Logical True"))))
    conditions = {c.group: c for c in handed.conditions}
    for n, g in enumerate(boundaries, 1):
        entries = [form.Entry(line=f"Name = {_spell(g.name)}", handles=(g.value.handle,))]
        c = conditions.get(g.name)
        table = handed.translation.get(c.kind) if c is not None else {}
        if table is None:
            refused += [(h, f"Elmer's definition declares no row for the condition {c.kind}: Elmer cannot take it")
                        for h in [v.handle for v in c.values.values()] or [g.value.handle]]
        for param, v in (c.values.items() if c is not None and table is not None else ()):
            t = table.get(param)
            if t is None:
                refused.append((v.handle, f"Elmer's definition declares no row for {c.kind}'s {param}"))
                continue
            asked = _translated(t, v)
            entries.append(form.Entry(line=f"{t.keyword} = {asked}", handles=(v.handle,)))
            rows.append(form.Row(handle=v.handle, section=f"boundary condition {n}", keyword=t.keyword.lower(),
                                 default=None, asked=asked))
        members.append(form.Section(f"Boundary Condition {n}", tuple(entries)))
    for s in handed.sources:
        why = (f"Elmer's definition declares no row for the source {s.kind}: Elmer cannot take it"
               if s.kind not in handed.translation else "Elmer's parser writes no body force yet")
        refused += [(v.handle, why) for v in s.values.values()]
    rows.append(form.Row(handle=handed.scaling.handle, section="simulation", keyword="coordinate scaling",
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
    return form.Row(handle=v.handle, section=section, keyword=keyword.lower(), default=_spell(v.value),
                    asked=_spell(v.value))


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
            used[f"{found['section']} :: {found['keyword']}".lower()] = found["value"]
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
    if errors or not done or run.exit not in (0, None):
        why = errors[0] if errors else (f"ElmerSolver exited {run.exit}" if run.exit not in (0, None)
                                       else f"its log does not end `{DONE}`")
        return parsing.record(parsing.FAILED, run.exit, why, steps, iterations, converged, used, norm)
    outcome = parsing.NOT_CONVERGED if any(c is False for c in converged.values()) else parsing.FINISHED
    return parsing.record(outcome, run.exit, None, steps, iterations, converged, used, norm)


# ------------------------------------------------------------------ read

def _sections(used: dict) -> tuple[dict[int, set[int]], dict[int, set[int]]]:
    """Each Body and Boundary Condition section's mesh numbers, as Elmer echoed it used them."""
    bodies: dict[int, set[int]] = {}
    boundaries: dict[int, set[int]] = {}
    for key, value in used.items():
        section, _, keyword = key.partition(" :: ")
        if keyword == "target bodies" and section.startswith("body "):
            bodies[int(section.split()[1])] = {int(v) for v in value.split()}
        elif keyword == "target boundaries" and section.startswith("boundary condition "):
            boundaries[int(section.split()[2])] = {int(v) for v in value.split()}
    return bodies, boundaries


def read(source: "parsing.Source"):
    """`form/nodes` from the VTU a solve on one rank wrote (models.md § 9.1; workflow.md § 2.4)."""
    import meshio
    import numpy
    import xarray

    doc = source.read
    vtu = meshio.read(str(source.files[parsing.shared(VTU)]))
    bodies, boundaries = _sections(source.status["used"])
    offset = 100
    while offset <= len(bodies):
        offset *= 10
    names = sorted(source.groups)
    member = numpy.zeros((len(vtu.points), len(names)), dtype="i1")
    regions = {name: {int(r) for r in source.groups[name]} for name in names}
    for block, ids in zip(vtu.cells, vtu.cell_data["GeometryIds"]):
        for gid in numpy.unique(ids):
            gid = int(gid)
            targets = boundaries.get(gid - offset, set()) if gid > offset else bodies.get(gid, set())
            nodes = numpy.unique(block.data[ids == gid])
            for j, name in enumerate(names):
                if targets & regions[name]:
                    member[nodes, j] = 1
    field = doc["field"]
    data = {field: xarray.DataArray(numpy.asarray(vtu.point_data[field.lower()]).reshape(-1),   # Elmer's own name
                                    dims=("node",), attrs={"units": doc["unit"]}),
            "in_group": xarray.DataArray(member, dims=("node", "group"), attrs={"units": "1"})}
    unit = {**doc["form"]["coordinates"], **doc["form"]["optional"]}   # each coordinate's, as the form declares it
    coords = {"x": ("node", vtu.points[:, 0], {"units": unit["x"]}), "y": ("node", vtu.points[:, 1], {"units": unit["y"]}),
              "group": ("group", numpy.array(names, dtype=object))}
    if doc["dimension"] == 3:
        coords["z"] = ("node", vtu.points[:, 2], {"units": unit["z"]})
    return xarray.Dataset(data, coords=coords)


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
                    {"outcome": "failed", "reason": "ERROR:: IterSolve: Numerical Error: Too many iterations were needed."}),
    parsing.Fixture("read", {"vtu": "case_t0001.vtu", "status": "finished.log",
                             "groups": {"square": [7], "left": [11], "right": [12], "sides": [13]}},
                    {"nodes": 144, "groups": ["left", "right", "sides", "square"], "left.x.max": 0.0,
                     "right.x.min": 1.0}),
)


if __name__ == "__main__":
    sys.exit(parsing.main(sys.modules[__name__], sys.argv[1:]))
