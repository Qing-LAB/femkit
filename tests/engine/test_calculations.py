"""One real calculation per engine, through `job launch`, checked against the exact answer
(testing.md § 1, the engine tier), in the person's installed environments, only read.

The Laplace square, `laplace_square`: 0 V on its left side, 1 V on its right, its top and bottom
insulated. Its potential is φ = x exactly, at every point, and linear elements reproduce a linear
field exactly, at every mesh. It is made as chapter 7 of the manual makes it: the project from the
template, this machine's configuration, its record measured by `job probe --write`, `study prep` for
the engine, then each next step as prep and each launch name it — the three jobs launched and waited
on, then `result show`. Then every node's potential the engine's read wrote is held to φ = x: a
condition put on the wrong side, a value lost or a group missed reads wrong there, where the
midpoint alone, 0.5 V, would not."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from femkit.core import schema
from femkit.definitions import catalogue
from femkit.definitions.stages import document
from femkit.programs import documents
from femkit.programs.engines import parsing
from femkit.programs.engines.program import tables
from tests import kit

ENGINE = "elmer"
STUDY = "potential_distribution"
#: The meshes the study sweeps, one case each (the template's study).
CASES = 3
#: How far, in volts, a node's potential may lie from φ = x: round-off alone, since the solve is
#: direct and its elements linear (measured 2026-12-03: at most 5.3e-15 V on the finest mesh).
ROUND_OFF = 1e-12
#: How many times farther from the exact potential a mesh uncurved lies than the same mesh curved by
#: NGSolve's solve at geometry order 2, at least: the curving reached the solve. An accuracy tolerance is
#: no part of it (mesh.md § 3). Ten is chosen, not measured.
CURVED_GAIN = 10

#: The check of one read's form, run inside `postprocess`, which holds xarray: its nodes, and the
#: largest distance of their potential from φ = x, with the units the form gives x and φ.
FIELD = """\
import json, sys
import numpy, xarray
with xarray.open_dataset(sys.argv[1]) as nodes:
    x, phi = nodes["x"].values, nodes["potential"].values
    units = [nodes["x"].attrs.get("units"), nodes["potential"].attrs.get("units")]
print(json.dumps({"nodes": int(x.size), "error": float(numpy.abs(phi - x).max()), "units": units}))
"""


def next_call(result, operation: str) -> dict:
    """The one next step of ``result`` that runs ``operation``, as a person would type it: its request."""
    (call,) = [a.call for a in result.next if a.call is not None and a.call.operation == operation]
    return call.request


def launched(step, job: str):
    """The one job launch ``step`` names, checked to be the job ``job``, launched and waited on to its
    end, every stage finished: the launch's outcome."""
    request = next_call(step, "job.launch")
    assert Path(request["job"]).name == job
    step = kit.apply("job.launch", **request, foreground=True)
    assert step.ok() and step.stages, [(r.folder, r.state, r.words) for r in step.stages]
    return step


def test_the_laplace_square_solved_in_elmer_is_phi_equal_to_x_at_every_node(tmp_path):
    """Fails if any step of chapter 7's chain, as a person types it, is refused or ends unfinished —
    the record, the prep, the geometry job, any case's job; if prep and each launch do not name the
    next step — prep the geometry job's launch, the geometry job each case's job's, `size-0.1m-elmer`,
    `size-0.05m-elmer` and `size-0.025m-elmer`, each case's job `result show`; if a case's midpoint potential is not 0.5 V or its
    solve did not converge; or if any node of any mesh holds a potential farther than round-off
    from φ = x (testing.md § 1: "One real calculation per engine, made as chapter 7 of the manual
    makes it"; "Every node's value the read wrote is held to the exact answer")."""
    root = tmp_path / "projects"
    kit.copy_template(root, "laplace_square", "square")
    kit.apply("config.init", no_preamble=True, command="conda activate")
    kit.apply("job.probe", write=True)
    step = kit.apply("study.prep", project="square", study=STUDY, engine=ENGINE)
    assert step.ok(), step.issues
    step = launched(step, "geometry")
    cases = [a.call.request for a in step.next if a.call is not None and a.call.operation == "job.launch"]
    assert sorted(Path(r["job"]).name for r in cases) == sorted(f"size-{s}m-{ENGINE}" for s in ("0.1", "0.05", "0.025"))
    for request in cases:
        step = kit.apply("job.launch", **request, foreground=True)
        assert step.ok() and step.stages, [(r.folder, r.state, r.words) for r in step.stages]

    shown = kit.run("result.show", **next_call(step, "result.show"))
    assert (shown.study, shown.engine) == (STUDY, ENGINE) and len(shown.rows) == CASES
    for row in shown.rows:
        assert (row.observable, row.unit, row.converged) == ("potential_centre", "V", "yes"), row
        assert abs(row.value - 0.5) < ROUND_OFF, row

    forms = sorted((root / "square" / "runs" / STUDY / "local" / "read").glob("*/run-001/nodes.nc"))
    assert len(forms) == CASES
    work = tmp_path / "field"
    work.mkdir()
    (work / "field.py").write_text(FIELD)
    checked = []
    for form in forms:
        ran = kit.inside("postprocess", ["python", "field.py", form], work)
        assert ran.ok, ran.stdout
        checked.append(json.loads(ran.stdout.strip().splitlines()[-1]))
    assert all(c["units"] == ["m", "V"] and c["error"] < ROUND_OFF for c in checked), checked
    assert len({c["nodes"] for c in checked}) == CASES, checked   # three meshes, each its own


def solved(project: Path, ranks: int) -> tuple[set[str], dict[str, float]]:
    """The Laplace demo, the project at ``project``, made as chapter 7 makes it, its solves asking
    ``ranks`` processes: each conversion stage's ID, and each case's centre potential, by the case's
    ID."""
    name = project.name
    study = project / "studies" / f"{STUDY}.toml"
    if ranks != 1:
        kit.rewrite(study, "[solve.resources]\n# MPI ranks\nranks = 1", f"[solve.resources]\n# MPI ranks\nranks = {ranks}")
    step = kit.apply("study.prep", project=name, study=STUDY, engine=ENGINE)
    assert step.ok(), step.issues
    step = launched(step, "geometry")
    for request in [a.call.request for a in step.next if a.call is not None and a.call.operation == "job.launch"]:
        step = kit.apply("job.launch", **request, foreground=True)
        assert step.ok() and step.stages, [(r.folder, r.state, r.words) for r in step.stages]
    shown = kit.run("result.show", **next_call(step, "result.show"))
    assert len(shown.rows) == CASES and all(r.converged == "yes" for r in shown.rows), shown.rows
    converted = {f.name for f in (project / "runs" / STUDY / "local" / "convert").iterdir()}
    assert all(r.unit == "V" for r in shown.rows), shown.rows
    return converted, {r.case: r.value for r in shown.rows}


def test_elmer_on_two_processes_cuts_its_mesh_in_the_solves_own_run_and_gives_the_one_process_answer(tmp_path):
    """Fails if the Laplace square in Elmer, its solves asking two processes, does not run through
    chapter 7's chain to its observables; if its conversion stages are other stages than with one
    process — a process count entering a conversion's record; if the cut is written into the
    conversion's run, not the solve's own; or if a case's centre potential differs from the one
    process's by more than round-off (framework.md § 7.1: "8 processes for the solves | run |
    nothing: each case job's request changes; Elmer cuts its mesh in the solve's own run"; jobs.md
    § 4, block 11; § 4.1, step 4; mesh.md § 3)."""
    root = tmp_path / "projects"
    projects = [kit.copy_template(root, "laplace_square", name) for name in ("one", "two")]
    kit.apply("config.init", no_preamble=True, command="conda activate")
    kit.apply("job.probe", write=True)
    (one, once), (two, twice) = (solved(p, ranks) for p, ranks in zip(projects, (1, 2)))
    assert one == two
    assert once.keys() == twice.keys() and all(abs(twice[c] - once[c]) < ROUND_OFF for c in once), (once, twice)
    runs = root / "two" / "runs" / STUDY / "local"
    assert not list((runs / "convert").glob("*/run-*/mesh/partitioning.*"))
    cut = list((runs / "solve").glob("*/run-001/mesh/partitioning.2"))
    assert len(cut) == CASES and all(not (c.parent).is_symlink() for c in cut), cut


#: The Laplace study on one mesh, its bias the case's loop: two sets, each solved in the case's one solve,
#: on its one mesh (models.md § 5.1). The bias is written in millivolts: the solve is handed 1 V and 2 V,
#: and its coordinate shows in the unit its axis is written in (models.md § 3).
ONE_MESH = '[axes."mesh:uniform:size"]\nvalues = [0.1]\nunit = "m"\n'
BIASES = '[axes."project:definitions.bias"]\nvalues = [1000, 2000]\nunit = "mV"\n'
#: The last solver phase each engine's run of a set names (jobs.md § 4.3): Elmer's solve of
#: its one solver; the export, the last step of femkit's main loop.
LAST_PHASE = {"elmer": "StatElecSolver: solve", "ngsolve": "export"}
#: An array over a dimension of its own, `profile`, the potential along y = side/2 at x = side/4, side/2
#: and 3·side/4, a DataArray over x in SI, its coordinate declared in centimetres: its lines in
#: `observables.toml`, then its function in `observe.py`.
PROFILE = ('\n[observables.profile]\nfunction = "profile"\ntype = "float"\nunit = "V"\ndims = { x = "cm" }\n\n'
           '[observables.profile.takes]\nforms = ["form/nodes"]\n',
           "\n\ndef profile(case):\n"
           "    xs = numpy.array([defs.side / 4, defs.side / 2, 3 * defs.side / 4])\n"
           "    with xarray.open_dataset(case.forms[\"form/nodes\"]) as nodes:\n"
           "        points = numpy.column_stack([nodes[\"x\"].values, nodes[\"y\"].values])\n"
           "        potential = nodes[\"potential\"].values\n"
           "    along = griddata(points, potential, [(x, defs.side / 2) for x in xs], method=\"linear\")\n"
           "    return xarray.DataArray(along, dims=(\"x\",), coords={\"x\": xs})\n")
#: An observable that reads the bias of the set it is called at: the centre's potential over it; and the
#: array `profile`.
OVER_BIAS = tuple(own + along for own, along in zip(
    ('\n[observables.centre_over_bias]\nfunction = "centre_over_bias"\ntype = "float"\nunit = "1"\n\n'
     '[observables.centre_over_bias.takes]\nforms = ["form/nodes"]\n',
     "\n\ndef centre_over_bias(case):\n    return potential_centre(case) / defs.bias\n"), PROFILE))
#: The check of one set's form, as `FIELD`, its potential held to φ = bias · x, the bias its argument.
FIELD_AT = FIELD.replace("print(json.dumps(", "bias = float(sys.argv[2])\nprint(json.dumps(").replace(
    "numpy.abs(phi - x)", "numpy.abs(phi - bias * x)")


@pytest.mark.parametrize("engine", ["elmer", "ngsolve"])
def test_a_loop_over_the_bias_runs_in_one_solve_on_one_mesh(tmp_path, engine):
    """Fails if the Laplace square on one mesh, its bias at 1000 mV and 2000 mV — 1 V and 2 V, which
    only the solve is handed, so the case's loop — does not run through chapter 7's chain as one case:
    one mesh stage, and one finished solve run holding a folder for each set; if `result show` does
    not give the centre's potential over the bias as 0.5 V and 1 V, its ratio to the bias, read at
    each set, 0.5 at each, and the potential along the middle at x = 25, 50 and 75 cm as bias · x;
    if a set's form holds a potential farther than round-off from φ = bias · x at any node; if the
    observables' file names the case's ID, rather than its point and its engine; or if `result show`
    gives an array's coordinate in another unit than the one it was declared in — the bias in the mV
    its axis is written in, the profile's x in the cm its `dims` gives (models.md § 5.1: "Each case
    runs every set of its loop inside its one solve, on its one mesh"; § 5.2: "femkit calls the
    function once for each set of its case's loop"; § 10.1: "Its outputs are each observable's typed
    value over the loop's dimensions"; § 3: "The case's point is its values of the axes that make
    cases, never its ID"; §§ 10.1, 3: a coordinate's declared unit); or if the solve's run does not
    count both sets done, read from each set's own record, whichever way its engine runs the loop
    (jobs.md § 5.6: "The count is shown wherever the run is shown"; translation.md § 12.2); or if its
    monitor's record, read as the run's beside its state, does not hold where the run got to: the last
    set, its last phase done, as the engine named it, and none underway (jobs.md § 4.3: "between two
    sets, and after the last, it is the last set that ended"; "Elmer's assembly and solve of each
    solver, never its run's total time; the steps of femkit's main loop"; "so a run shorter than its
    interval leaves its record too")."""
    from femkit.results.readings import Observed
    root = tmp_path / "projects"
    project = kit.copy_template(root, "laplace_square", "square")
    study = project / "studies" / f"{STUDY}.toml"
    text = study.read_text()
    start = text.index('[axes."mesh:uniform:size"]')
    study.write_text(text[:start] + ONE_MESH + "\n" + BIASES + text[text.index("\n\n", start):])
    part = project / "observables" / "midpoint_potential"
    with open(part / "observables.toml", "a") as f:
        f.write(OVER_BIAS[0])
    with open(part / "observe.py", "a") as f:
        f.write(OVER_BIAS[1])
    kit.apply("config.init", no_preamble=True, command="conda activate")
    kit.apply("job.probe", write=True)
    step = kit.apply("study.prep", project="square", study=STUDY, engine=engine)
    assert step.ok(), step.issues
    for job in ("geometry", f"size-0.1m-{engine}"):
        step = launched(step, job)
    runs = root / "square" / "runs" / STUDY / "local"
    assert len(list((runs / "mesh").iterdir())) == 1
    (solve,) = (runs / "solve").iterdir()
    (run,) = solve.glob("run-*")
    assert sorted(p.name for p in run.iterdir() if p.is_dir() and p.name.startswith("bias-")) == \
        ["bias-1000mV", "bias-2000mV"]
    assert kit.run("job.status", dir=str(solve)).runs[0].sets == {"sets": 2, "done": 2}
    got_to = kit.run("job.status", dir=str(solve)).runs[0].progress
    assert (got_to.set, got_to.phase, got_to.last_done) == ("bias-2000mV", None, LAST_PHASE[engine]), got_to
    every = kit.run("result.show", **next_call(step, "result.show"))
    (case,) = {r.case for r in every.rows}
    shown = kit.run("result.show", **{**next_call(step, "result.show"), "case": case})
    over = {a.observable: a for a in shown.arrays}
    assert sorted(over) == ["centre_over_bias", "potential_centre", "profile"]
    assert {n: (a.units, a.unit) for n, a in over.items()} == {
        "potential_centre": ({"bias": "mV"}, "V"), "centre_over_bias": ({"bias": "mV"}, "1"),
        "profile": ({"bias": "mV", "x": "cm"}, "V")}
    for name, expected in (("potential_centre", [0.5, 1.0]), ("centre_over_bias", [0.5, 0.5])):
        assert [p.coordinates["bias"] for p in over[name].points] == [1000, 2000], over[name]
        got = [p.value for p in over[name].points]
        assert all(abs(g - e) < ROUND_OFF for g, e in zip(got, expected)), (name, got)
    along = over["profile"].points
    assert [(p.coordinates["bias"], p.coordinates["x"]) for p in along] == \
        [(bias, x) for bias in (1000, 2000) for x in (25, 50, 75)], along
    assert all(abs(p.value - p.coordinates["bias"] / 1000 * p.coordinates["x"] / 100) < ROUND_OFF for p in along), along
    work = tmp_path / "field"
    work.mkdir()
    (work / "field.py").write_text(FIELD_AT)
    for bias, form in ((1, "bias-1000mV"), (2, "bias-2000mV")):
        (nodes,) = (runs / "read").glob(f"*/run-001/{form}/nodes.nc")
        ran = kit.inside("postprocess", ["python", "field.py", nodes, str(bias)], work)
        assert ran.ok, ran.stdout
        checked = json.loads(ran.stdout.strip().splitlines()[-1])
        assert checked["units"] == ["m", "V"] and checked["error"] < ROUND_OFF, (form, checked)
    (values,) = (runs / "observe").glob("*/run-001/observables.nc")
    held = schema.read_record(values, Observed)
    assert held.reads, held.problem
    attributes = held.value.attributes.model_dump(by_alias=True)
    assert (attributes["point"], attributes["engine"]) == ("mesh:uniform:size = 0.1 m", engine)
    assert not [v for v in attributes.values() if str(v) == case or (isinstance(v, str) and case in v)]


def meshing_itself(root: Path) -> Path:
    """The Laplace square as step 4 makes it, the project `square` under ``root``: a copy of the
    template drawn in centimetres, its script meshing it itself at order 1 (`kit.meshing_itself`), its
    study on one mesh, `ONE_MESH` — a component's own mesh, the one route every engine takes it by
    (geometry.md § 3; mesh.md § 3). Returns the project."""
    project = kit.copy_template(root, "laplace_square", "square")
    kit.meshing_itself(project)
    kit.rewrite(project / "components" / "square" / "component.toml", 'unit = "m"', 'unit = "cm"')
    study = project / "studies" / f"{STUDY}.toml"
    text = study.read_text()
    start = text.index('[axes."mesh:uniform:size"]')
    study.write_text(text[:start] + ONE_MESH + text[text.index("\n\n", start):])
    return project


def test_the_laplace_square_drawn_in_centimetres_and_meshed_by_its_script_is_phi_equal_to_x_in_ngsolve(tmp_path):
    """Fails if the Laplace square drawn in centimetres, its script meshing it itself at order 1, does
    not run in NGSolve through chapter 7's chain, or any node of its read form lies farther than
    round-off from φ = x (mesh.md § 3; models.md § 9.1). The chain is NGSolve's route from a
    component's own mesh: the pass-through, `readgmsh`, then the solve, which reads the MSH by
    `ReadGmsh` as it is, in centimetres, each value it is handed per centimetre, and exports each
    node's coordinates in metres (mesh.md § 3: "The pass-through's MSH 2.2 is what NGSolve reads,
    by `ReadGmsh`, when its solve runs"; translation.md § 6.4)."""
    root = tmp_path / "projects"
    meshing_itself(root)
    kit.apply("config.init", no_preamble=True, command="conda activate")
    kit.apply("job.probe", write=True)
    step = kit.apply("study.prep", project="square", study=STUDY, engine="ngsolve")
    assert step.ok(), step.issues
    for job in ("geometry", "size-0.1m-ngsolve"):
        step = launched(step, job)
    (form,) = (root / "square" / "runs" / STUDY / "local" / "read").glob("*/run-001/nodes.nc")
    work = tmp_path / "field"
    work.mkdir()
    (work / "field.py").write_text(FIELD)
    ran = kit.inside("postprocess", ["python", "field.py", form], work)
    assert ran.ok, ran.stdout
    checked = json.loads(ran.stdout.strip().splitlines()[-1])
    assert checked["units"] == ["m", "V"] and checked["error"] < ROUND_OFF, checked


#: The annulus 1 mm ≤ r ≤ 2 mm, drawn in millimetres by Gmsh's OpenCASCADE kernel, a script of the
#: test's own written to the hand-over (geometry.md § 2): the body `body`, its inner circle `inner` and
#: its outer circle `outer`, told apart by their lengths.
ANNULUS = """\
import math
import sys

import gmsh

INNER, OUTER = 1.0, 2.0          # the radii, in the frame's unit, millimetres


def main(output: str) -> None:
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 1)
        gmsh.model.add("annulus")
        occ = gmsh.model.occ
        (body,), _ = occ.cut([(2, occ.addDisk(0, 0, 0, OUTER, OUTER))], [(2, occ.addDisk(0, 0, 0, INNER, INNER))])
        occ.synchronize()
        between = math.pi * (INNER + OUTER)                # between the two circles' lengths
        inner, outer = [], []
        for _, curve in gmsh.model.getBoundary([body], combined=False, oriented=False):
            (inner if occ.getMass(1, abs(curve)) < between else outer).append(abs(curve))
        name(2, [body[1]], "body")
        name(1, inner, "inner")
        name(1, outer, "outer")
        gmsh.write(output)
    finally:
        gmsh.finalize()


def name(dimension: int, tags: list[int], group: str) -> None:
    gmsh.model.setPhysicalName(dimension, gmsh.model.addPhysicalGroup(dimension, sorted(tags)), group)


if __name__ == "__main__":
    main(sys.argv[1])
"""

#: The annulus's contract, its frame in millimetres, its body filled with the template's `vacuum`; its
#: physics, 0 V on the inner circle and 1 V on the outer.
ANNULUS_COMPONENT = ('schema = 2\n\n[frame]\ndimension = 2\nunit = "mm"\n\n[groups]\nbody = 2\ninner = 1\nouter = 1\n\n'
                     '[assign]\n\n[assign.body]\nmaterial = "vacuum"\n')
ANNULUS_PHYSICS = ('schema = 1\nformulation = "electrostatics"\n\n[meaning]\n2 = "per unit depth"\n\n[conditions]\n\n'
                   '[conditions.inner]\nkind = "potential"\nvalue = {value = 0, unit = "V"}\n\n'
                   '[conditions.outer]\nkind = "potential"\nvalue = {value = 1, unit = "V"}\n')
#: The study's two cases: the recipe's geometry order 1 and 2.
ORDERS = '[axes."mesh:uniform:order"]\nvalues = [1, 2]\n'

#: The check of a read form of the annulus, run inside `postprocess`: the largest distance of the
#: potential at its nodes from φ = ln(r/a)/ln(b/a), r in metres as the form gives x and y, with the
#: units the form gives x and φ.
ANNULUS_FIELD = """\
import json, sys
import numpy, xarray
a, b = 1e-3, 2e-3
with xarray.open_dataset(sys.argv[1]) as nodes:
    r, phi = numpy.hypot(nodes["x"].values, nodes["y"].values), nodes["potential"].values
    units = [nodes["x"].attrs.get("units"), nodes["potential"].attrs.get("units")]
exact = numpy.log(r / a) / numpy.log(b / a)
print(json.dumps({"nodes": int(r.size), "error": float(numpy.abs(phi - exact).max()), "units": units}))
"""


def annulus(root: Path) -> Path:
    """The annulus, the project `annulus` under ``root``: the Laplace template's layout, its component
    the annulus (`ANNULUS`) and its physics `ANNULUS_PHYSICS`; its recipe's size 0.5 mm; its element of
    degree 2; its study's two cases, at geometry orders 1 and 2 (`ORDERS`); no observables, whose
    script reads the square. Returns the project."""
    project = kit.copy_template(root, "laplace_square", "annulus")
    component = project / "components" / "square"
    (component / "geometry.py").write_text(ANNULUS)
    (component / "component.toml").write_text(ANNULUS_COMPONENT)
    (project / "physics" / "electrostatics.toml").write_text(ANNULUS_PHYSICS)
    kit.rewrite(project / "mesh" / "uniform.toml", 'size = {value = 0.1, unit = "m"}',
                'size = {value = 0.5, unit = "mm"}')
    shutil.rmtree(project / "observables")
    study = project / "studies" / f"{STUDY}.toml"
    kit.rewrite(study, "degree = 1", "degree = 2")
    text = study.read_text()
    start = text.index('[axes."mesh:uniform:size"]')
    study.write_text(text[:start] + ORDERS + text[text.index("\n\n", start):])
    return project


def solved_at_each_order(root: Path, work: Path) -> dict[int, tuple[dict, dict]]:
    """The annulus under ``root``, made as chapter 7 makes it in NGSolve: for each geometry order, the
    values its solve's run-status record says the engine used, and its read form's largest distance
    from the exact φ, as `ANNULUS_FIELD` gives it, run in ``work`` — each case's solve and read found
    by `case show`."""
    annulus(root)
    kit.apply("config.init", no_preamble=True, command="conda activate")
    kit.apply("job.probe", write=True)
    step = kit.apply("study.prep", project="annulus", study=STUDY, engine="ngsolve")
    assert step.ok(), step.issues
    points = dict(step.points)
    step = launched(step, "geometry")
    for request in [a.call.request for a in step.next if a.call is not None and a.call.operation == "job.launch"]:
        step = kit.apply("job.launch", **request, foreground=True)
        assert step.ok() and step.stages, [(r.folder, r.state, r.words) for r in step.stages]
    work.mkdir()
    (work / "field.py").write_text(ANNULUS_FIELD)
    handed = catalogue.stages(kit.ctx()).kinds["mesh"].documents[documents.RECIPE]   # the mesh stage's recipe
    out = {}
    for case in points:
        shown = {s.stage.split()[0]: Path(s.folder) for s in kit.run("case.show", project="annulus", case=case).stages}
        order = documents.read(str(shown["mesh"] / handed), documents.RECIPE)["order"]
        used = documents.read(str(shown["solve"] / "run-001" / "status.json"), "status")["used"]
        ran = kit.inside("postprocess", ["python", "field.py", shown["read"] / "run-001" / "nodes.nc"], work)
        assert ran.ok, ran.stdout
        out[order] = used, json.loads(ran.stdout.strip().splitlines()[-1])
    return out


def test_the_annulus_drawn_in_millimetres_at_geometry_order_2_is_bent_in_ngsolve_to_the_geometrys_shapes(tmp_path):
    """Fails if an annulus drawn in millimetres, prepped and run in NGSolve through chapter 7's chain at
    geometry orders 1 and 2, does not run, a solve does not report the geometry order its mesh was bent
    to and the shapes it was bent to, or its order-2 potential lies no closer to the exact
    φ = ln(r/a)/ln(b/a) than order 1's by `CURVED_GAIN` — the bending not reaching the solve
    (mesh.md § 3; models.md § 9.1). A check that the bending reached the solve, not an accuracy
    tolerance."""
    held = solved_at_each_order(tmp_path / "projects", tmp_path / "field")
    case = tables.heading(tables.CASE)
    order, shapes = (parsing.used(case, k) for k in (tables.GEOMETRY_ORDER, tables.SHAPES))
    (used_1, form_1), (used_2, form_2) = held[1], held[2]
    brep = catalogue.artifacts(kit.ctx())["geometry/brep"].file           # the name the shapes are linked under
    for n, (used, _) in held.items():
        assert (used.get(order), used.get(shapes)) == (str(n), tables.spell(brep)), used
    assert all(f["units"] == ["m", "V"] and f["nodes"] for f in (form_1, form_2)), (form_1, form_2)
    assert form_2["error"] * CURVED_GAIN < form_1["error"], (form_1, form_2)


def msh_taken(engine: str) -> set[str]:
    """Each SHA-256 under which a stage of the study `square` in ``engine`` — its conversion, its solve
    — recorded the MSH it took, `mesh.msh`, in each of its runs' records of what it took (jobs.md
    § 5.1), each stage's folder as the line that opens it on the study's flowchart enters it
    (`kit.folder_of`)."""
    flowed = kit.run("study.flow", project="square", study=STUDY, engine=engine)
    taken = set()
    for node in flowed.graph.nodes:
        if node.kind not in ("convert", "solve") or node.opens is None:
            continue
        for ran in kit.folder_of(node).glob("run-*"):
            held = schema.read_record(ran / kit.files().record("shared"), document("shared"))
            assert held.reads, held.problem
            taken |= {s.sha256 for s in held.value.shares if s.file == "mesh.msh"}
    return taken


def test_the_square_meshing_itself_solved_in_elmer_and_in_ngsolve_reads_one_msh_and_compares_within_round_off(
        tmp_path):
    """Fails if the Laplace square that meshes itself at order 1, solved in Elmer and in NGSolve through
    chapter 7's chain, does not have both read the very same MSH, or `result compare` gives any
    difference beyond round-off (models.md §§ 10.1, 11.1)."""
    root = tmp_path / "projects"
    part = meshing_itself(root) / "observables" / "midpoint_potential"
    with open(part / "observables.toml", "a") as f:
        f.write(PROFILE[0])
    with open(part / "observe.py", "a") as f:
        f.write(PROFILE[1])
    kit.apply("config.init", no_preamble=True, command="conda activate")
    kit.apply("job.probe", write=True)
    for engine in ("elmer", "ngsolve"):
        step = kit.apply("study.prep", project="square", study=STUDY, engine=engine)
        assert step.ok(), step.issues
        for job in (["geometry"] if engine == "elmer" else []) + [f"size-0.1m-{engine}"]:  # the geometry made once
            step = launched(step, job)
    compared = kit.run("result.compare", project="square", study=STUDY, engine=["elmer", "ngsolve"])
    assert not compared.named and len({v.case for v in compared.values}) == 1, compared.named
    assert sorted(v.observable for v in compared.values) == ["potential_centre", "profile"]
    for v in compared.values:   # an array, for every case, by its largest difference, which bounds each point's
        largest = (v.largest.difference if v.largest else None) if v.dimensions else v.difference
        assert not v.differs and largest is not None and abs(largest) < ROUND_OFF, v
    elmer, ngsolve = msh_taken("elmer"), msh_taken("ngsolve")
    assert len(elmer) == 1 and elmer == ngsolve, (elmer, ngsolve)


#: The check of the held slab's read form, run inside `postprocess`: its nodes on each side of the
#: face x = 0.5 m, and the largest distance of their potential from φ = min(2x, 1), with the units the
#: form gives x and φ.
HELD_FIELD = """\
import json, sys
import numpy, xarray
with xarray.open_dataset(sys.argv[1]) as nodes:
    x, phi = nodes["x"].values, nodes["potential"].values
    units = [nodes["x"].attrs.get("units"), nodes["potential"].attrs.get("units")]
print(json.dumps({"low": int((x < 0.5).sum()), "high": int((x > 0.5).sum()),
                  "error": float(numpy.abs(phi - numpy.minimum(2 * x, 1)).max()), "units": units}))
"""
#: On the held slab a node's potential lies from φ = min(2x, 1) by round-off alone, `ROUND_OFF`:
#: first-degree elements hold the piecewise-linear exact answer, the mesh conforming at the face
#: x = 0.5 m, and the solve direct. Measured 2026-12-15 on the slab's mesh of 0.25 m: at most
#: 3.3e-16 V in Elmer 26.2 (31 nodes), 5.6e-17 V in NGSolve 6.2.2606 (23 nodes).


@pytest.mark.parametrize("engine", ["elmer", "ngsolve"])
def test_a_body_held_at_a_potential_gives_phi_equal_to_min_2x_1_at_every_node(tmp_path, engine):
    """Fails if the layered capacitor's slab, its right layer `high` a body held at the bias, 1 V, beside
    its right side held at the same bias, and assigned no material, does not run through chapter 7's
    chain — the prep, the geometry job, the case's job, each stage finished, the groups check reading
    Gmsh's own faces of `high` and passing its right side's value, the body's (geometry.md § 5.1, item
    4) — or if any node of its read form,
    on either side of the face x = 0.5 m, holds a potential farther than round-off from
    φ = min(2x, 1): 2x through the left layer, 1 V throughout the held one, its surface included
    (models.md § 9.1, "A body held at a potential"; science/electrostatics.md § 3.1: "the solution
    in Ω is the one of the same problem with B cut out and its surface held at φ_D"; translation.md
    § 8, test 4)."""
    root = tmp_path / "projects"
    project = kit.copy_template(root, "layered_capacitor", "held")
    physics = project / "physics" / "electrostatics.toml"
    physics.write_text(physics.read_text() + '\n[conditions.high]\nkind = "potential"\nvalue = "bias"\n')
    component = project / "components" / "slab" / "component.toml"
    text = component.read_text()
    component.write_text(text[:text.index("[assign.high]")])
    for part in ("layer_energies", "layer_potentials"):    # neither is this test's subject, and the energies'
        shutil.rmtree(project / "observables" / part)      # read the material of `high`, which, held, has none
    kit.apply("config.init", no_preamble=True, command="conda activate")
    kit.apply("job.probe", write=True)
    step = kit.apply("study.prep", project="held", study=STUDY, engine=engine)
    assert step.ok(), step.issues
    for job in ("geometry", engine):                     # one case: its job named by its engine alone
        step = launched(step, job)
    (form,) = (root / "held" / "runs" / STUDY / "local" / "read").glob("*/run-001/nodes.nc")
    work = tmp_path / "field"
    work.mkdir()
    (work / "field.py").write_text(HELD_FIELD)
    ran = kit.inside("postprocess", ["python", "field.py", form], work)
    assert ran.ok, ran.stdout
    checked = json.loads(ran.stdout.strip().splitlines()[-1])
    assert checked["units"] == ["m", "V"] and checked["low"] and checked["high"], checked
    assert checked["error"] < ROUND_OFF, checked


# The benchmark's relative tolerance, 1e-9, has the linear solver's round-off as its basis
# (science/electrostatics.md § 9.1). Measured 2026-12-24 on the slab's mesh of 0.25 m, the worst
# relative deviation of the five: 7.1e-16 in Elmer 26.2 (31 nodes), 4.1e-15 in NGSolve 6.2.2606 on
# Netgen's mesh (23 nodes), each layer's nodes those on its sides too, so the triangles built from
# them fill it.
@pytest.mark.parametrize("engine", ["elmer", "ngsolve"])
def test_the_layered_capacitor_as_it_ships_gives_its_five_observables_within_the_benchmarks_tolerance(tmp_path, engine):
    """Fails if the layered capacitor, copied as it ships and run in Elmer or in NGSolve through chapter
    7's chain, does not give its five observables — the three potentials of `layer_potentials`, the
    interface's among them, and each layer's energy of `layer_energies`, computed by its own scripts
    from `form/nodes` — within the benchmark's relative tolerance of § 9.1's values
    (docs/science/electrostatics.md § 9.1; models.md §§ 4.3, 5.2)."""
    benchmark = catalogue.formulations(kit.ctx())["electrostatics"].benchmarks["layered_capacitor"]
    kit.copy_template(tmp_path / "projects", "layered_capacitor", "layers")
    kit.apply("config.init", no_preamble=True, command="conda activate")
    kit.apply("job.probe", write=True)
    step = kit.apply("study.prep", project="layers", study=STUDY, engine=engine)
    assert step.ok(), step.issues
    for job in ("geometry", engine):                     # one case: its job named by its engine alone
        step = launched(step, job)
    shown = kit.run("result.show", **next_call(step, "result.show"))
    assert sorted(r.observable for r in shown.rows) == sorted(benchmark.reference), shown.rows
    for row in shown.rows:
        reference = benchmark.reference[row.observable]
        exact = float(reference.value)
        assert row.unit == reference.unit, row
        assert abs(row.value - exact) <= float(benchmark.tolerance) * abs(exact), row


# ------------------------------------------------------------------ two statements on a shared piece (geometry.md § 5.1)

#: Each physics of the halves (`kit.halves`), the halves' every relative permittivity 1: `left` held at 0 V
#: and its lower edge `left_lo` insulating, the top and bottom insulating; and on the right, by the case —
#: two surface charges on the whole right side, `right` ε0 and `right2` 2ε0, its lower edge `right_lo`
#: insulating; or the right side insulating, and a charge density ρ0 = ε0 in `all` and in each half. ε0
#: is femkit's, as the constant the engine is handed.
EPS0 = 8.8541878188e-12
SHARED_PHYSICS = """\
schema = 1
formulation = "electrostatics"

[meaning]
2 = "per unit depth"

[conditions]

[conditions.left]
kind = "potential"
value = {value = 0, unit = "V"}

[conditions.left_lo]
kind = "insulating"

[conditions.sides]
kind = "insulating"
"""
CHARGES = f"""
[conditions.right]
kind = "surface_charge"
value = {{value = {EPS0!r}, unit = "C/m^2"}}

[conditions.right2]
kind = "surface_charge"
value = {{value = {2 * EPS0!r}, unit = "C/m^2"}}

[conditions.right_lo]
kind = "insulating"
"""
DENSITIES = '\n[conditions.right]\nkind = "insulating"\n\n[sources]\n' + "".join(
    f'\n[sources.in_{body}]\nkind = "charge_density"\non = "{body}"\nvalue = {{value = {EPS0!r}, unit = "C/m^3"}}\n'
    for body in ("all", "half_a", "half_b"))

#: Each case: the engines it runs in; the halves' `all`, and its material; the physics' right side; the
#: element's degree; and the exact field φ(x) as the check of its read form computes it, in NumPy.
SHARED = {
    "flux": (["elmer", "ngsolve"], False, None, CHARGES, 1, "3 * x"),
    "source": (["ngsolve"], True, None, DENSITIES, 2, "2 * x - x ** 2"),
    "coefficient": (["ngsolve"], True, "vacuum", CHARGES, 1, "3 * x"),
}

#: The check of a read form against an exact field, run inside `postprocess`: the largest distance of the
#: potential at its nodes from φ(x), its second argument, with the units the form gives x and φ.
SHARED_FIELD = """\
import json, sys
import numpy, xarray
with xarray.open_dataset(sys.argv[1]) as nodes:
    x, phi = nodes["x"].values, nodes["potential"].values
    units = [nodes["x"].attrs.get("units"), nodes["potential"].attrs.get("units")]
print(json.dumps({"nodes": int(x.size), "error": float(numpy.abs(phi - eval(sys.argv[2])).max()), "units": units}))
"""


@pytest.mark.parametrize("case, engine", [(c, e) for c, (engines, *_) in SHARED.items() for e in engines])
def test_two_statements_on_one_shared_piece_each_hold_as_written(tmp_path, case, engine):
    """Fails if two statements on one shared piece do not hold as written — a fixed value held on the
    union of a group's regions, flux and source terms added, a coefficient one value — so some node lies
    farther than round-off from the exact field (geometry.md § 5.1: "a value that fixes the unknown, and
    a material's property, are one value on a piece"; "a flux, a charge on a face and a source in a body
    are each a term over its whole group. On a shared piece the terms of both groups add"; "NGSolve's
    library selects each group as the union of its regions"; models.md § 9.1). The halves (`kit.halves`):
    `left` at 0 V holds on its lower edge, which `left_lo` shares; on the right side the charges ε0 and
    2ε0 add, φ = 3x — a coefficient of `all` beside each half's, both 1, stays 1, where summed it would
    give 1.5x; and a charge density ρ0 = ε0 in `all` and in each half adds to 2ρ0, the right side
    insulating, φ = 2x − x², second-degree elements holding it exactly."""
    _, every, material, right, degree, exact = SHARED[case]
    root = tmp_path / "projects"
    project = kit.halves(root, "halves", every=every, every_material=material)
    (project / "physics" / "electrostatics.toml").write_text(SHARED_PHYSICS + right)
    if degree != 1:
        kit.rewrite(project / "studies" / f"{STUDY}.toml", "degree = 1", f"degree = {degree}")
    kit.apply("config.init", no_preamble=True, command="conda activate")
    kit.apply("job.probe", write=True)
    step = kit.apply("study.prep", project="halves", study=STUDY, engine=engine)
    assert step.ok(), step.issues
    for job in ("geometry", engine):                     # one case: its job named by its engine alone
        step = launched(step, job)
    (form,) = (root / "halves" / "runs" / STUDY / "local" / "read").glob("*/run-001/nodes.nc")
    work = tmp_path / "field"
    work.mkdir()
    (work / "field.py").write_text(SHARED_FIELD)
    ran = kit.inside("postprocess", ["python", "field.py", form, exact], work)
    assert ran.ok, ran.stdout
    checked = json.loads(ran.stdout.strip().splitlines()[-1])
    assert checked["units"] == ["m", "V"] and checked["nodes"], checked
    assert checked["error"] < ROUND_OFF, checked


#: The Laplace study on one mesh, at the size 0.2 m, its left side sized 0.01 m.
COARSE_MESH = '[axes."mesh:uniform:size"]\nvalues = [0.2]\nunit = "m"\n'
FINE_LEFT = '[sizes]\nleft = {value = 0.01, unit = "m"}'


def test_netgen_meshes_a_recipe_with_sizes_and_growth_and_the_study_finishes(tmp_path):
    """Fails if the Laplace square in NGSolve, sized 0.01 m on its left side at a growth of 0.3, does
    not finish with φ = x at every node (mesh.md §§ 1, 2, 3)."""
    engine = "ngsolve"
    root = tmp_path / "projects"
    project = kit.copy_template(root, "laplace_square", "square")
    study = project / "studies" / f"{STUDY}.toml"
    text = study.read_text()
    start = text.index('[axes."mesh:uniform:size"]')
    study.write_text(text[:start] + COARSE_MESH + text[text.index("\n\n", start):])
    recipe = project / "mesh" / "uniform.toml"
    kit.rewrite(recipe, kit.GROWTH[0], "growth = 0.3")
    kit.rewrite(recipe, kit.SIZES[0], FINE_LEFT)
    kit.apply("config.init", no_preamble=True, command="conda activate")
    kit.apply("job.probe", write=True)
    step = kit.apply("study.prep", project="square", study=STUDY, engine=engine)
    assert step.ok(), step.issues
    launched(launched(step, "geometry"), f"size-0.2m-{engine}")
    (form,) = (root / "square" / "runs" / STUDY / "local" / "read").glob("*/run-001/nodes.nc")
    work = tmp_path / "field"
    work.mkdir()
    (work / "field.py").write_text(FIELD)
    ran = kit.inside("postprocess", ["python", "field.py", form], work)
    assert ran.ok, ran.stdout
    checked = json.loads(ran.stdout.strip().splitlines()[-1])
    assert checked["units"] == ["m", "V"] and checked["error"] < ROUND_OFF, checked


@pytest.mark.parametrize("axes, expected", [
    (ONE_MESH, None),
    (ONE_MESH + "\n" + BIASES, [-1.0, -2.0]),
], ids=["one case, one set", "a loop over the bias"])
def test_a_chain_of_two_translators_hands_the_field_along_the_middle_to_its_observable(tmp_path, axes, expected):
    """Fails if a chain of two translators of the project's, run through femkit's chain, does not hand its
    last form to the observable that takes it, giving the field at the centre as −bias/side within
    round-off (workflow.md § 2.4); or if, on a case whose solve runs a loop over the bias, the field at
    the centre is not −bias/side at each set, −1 and −2 V/m, each set's form translated by itself
    (workflow.md § 2.1: "Its read and translate stages read each set's output"; models.md § 5.2:
    "femkit calls the function once for each set of its case's loop")."""
    root = tmp_path / "projects"
    project = kit.translators(kit.copy_template(root, "laplace_square", "square"))
    study = project / "studies" / f"{STUDY}.toml"
    text = study.read_text()
    start = text.index('[axes."mesh:uniform:size"]')
    study.write_text(text[:start] + axes + text[text.index("\n\n", start):])
    kit.apply("config.init", no_preamble=True, command="conda activate")
    kit.apply("job.probe", write=True)
    step = kit.apply("study.prep", project="square", study=STUDY, engine=ENGINE)
    assert step.ok(), step.issues
    for job in ("geometry", f"size-0.1m-{ENGINE}"):
        step = launched(step, job)
    if expected is None:
        shown = kit.run("result.show", **next_call(step, "result.show"))
        (field,) = [r.value for r in shown.rows if r.observable == "field_centre"]
        assert abs(field - (-1.0)) < ROUND_OFF, field
        return
    every = kit.run("result.show", **next_call(step, "result.show"))
    (case,) = {r.case for r in every.rows}
    shown = kit.run("result.show", **{**next_call(step, "result.show"), "case": case})
    (field,) = [a for a in shown.arrays if a.observable == "field_centre"]
    assert [p.coordinates["bias"] for p in field.points] == [1000, 2000], field
    got = [p.value for p in field.points]
    assert all(abs(g - e) < ROUND_OFF for g, e in zip(got, expected)), got
