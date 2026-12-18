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

from femkit.core import persist
from tests import kit

ENGINE = "elmer"
STUDY = "potential_distribution"
#: The meshes the study sweeps, one case each (the template's study).
CASES = 3
#: How far, in volts, a node's potential may lie from φ = x: round-off alone, since the solve is
#: direct and its elements linear (measured 2026-12-03: at most 5.3e-15 V on the finest mesh).
ROUND_OFF = 1e-12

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
    § 4, block 12; § 4.1, step 4; geometry.md § 8)."""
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
#: An observable that reads the bias of the set it is called at: the centre's potential over it; and an
#: array over a dimension of its own, `profile`, the potential along y = side/2 at x = side/4, side/2
#: and 3·side/4, a DataArray over x in SI, its coordinate declared in centimetres.
OVER_BIAS = ('\n[observables.centre_over_bias]\nfunction = "centre_over_bias"\ntype = "float"\nunit = "1"\n\n'
             '[observables.centre_over_bias.takes]\nforms = ["form/nodes"]\n\n'
             '[observables.profile]\nfunction = "profile"\ntype = "float"\nunit = "V"\ndims = { x = "cm" }\n\n'
             '[observables.profile.takes]\nforms = ["form/nodes"]\n',
             "\n\ndef centre_over_bias(case):\n    return potential_centre(case) / defs.bias\n"
             "\n\ndef profile(case):\n"
             "    xs = numpy.array([defs.side / 4, defs.side / 2, 3 * defs.side / 4])\n"
             "    with xarray.open_dataset(case.forms[\"form/nodes\"]) as nodes:\n"
             "        points = numpy.column_stack([nodes[\"x\"].values, nodes[\"y\"].values])\n"
             "        potential = nodes[\"potential\"].values\n"
             "    along = griddata(points, potential, [(x, defs.side / 2) for x in xs], method=\"linear\")\n"
             "    return xarray.DataArray(along, dims=(\"x\",), coords={\"x\": xs})\n")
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
    cases, never its ID"; §§ 10.1, 3: a coordinate's declared unit)."""
    from femkit.results.operations import Observed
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
    held = persist.read_record(values, Observed)
    assert held.reads, held.problem
    attributes = held.value.attributes.model_dump(by_alias=True)
    assert (attributes["point"], attributes["engine"]) == ("mesh:uniform:size = 0.1 m", engine)
    assert not [v for v in attributes.values() if str(v) == case or (isinstance(v, str) and case in v)]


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
    """Fails if the layered capacitor's slab, its right layer `high` a body held at 1 V in place of its
    right side's condition and assigned no material, does not run through chapter 7's chain — the
    prep, the geometry job, the case's job, each stage finished — or if any node of its read form,
    on either side of the face x = 0.5 m, holds a potential farther than round-off from
    φ = min(2x, 1): 2x through the left layer, 1 V throughout the held one, its surface included
    (models.md § 9.1, "A body held at a potential"; science/electrostatics.md § 3.1: "the solution
    in Ω is the one of the same problem with B cut out and its surface held at φ_D"; translation.md
    § 8, test 4)."""
    root = tmp_path / "projects"
    project = kit.copy_template(root, "layered_capacitor", "held")
    kit.rewrite(project / "physics" / "electrostatics.toml", "[conditions.right]", "[conditions.high]")
    component = project / "components" / "slab" / "component.toml"
    text = component.read_text()
    component.write_text(text[:text.index("[assign.high]")])
    for part in ("layer_energies", "layer_potentials"):    # their functions read no solve yet: they raise
        shutil.rmtree(project / "observables" / part)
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
