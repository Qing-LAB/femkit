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
from pathlib import Path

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


def test_the_laplace_square_solved_in_elmer_is_phi_equal_to_x_at_every_node(tmp_path):
    """Fails if any step of chapter 7's chain, as a person types it, is refused or ends unfinished —
    the record, the prep, any of the three jobs; if prep and each launch do not name the next
    step, the observe job's being `result show`; if a case's midpoint potential is not 0.5 V or its
    solve did not converge; or if any node of any mesh holds a potential farther than round-off
    from φ = x (testing.md § 1: "One real calculation per engine, made as chapter 7 of the manual
    makes it"; "Every node's value the read wrote is held to the exact answer")."""
    root = tmp_path / "projects"
    kit.copy_template(root, "laplace_square", "square")
    kit.apply("config.init", no_preamble=True, command="conda activate")
    kit.apply("job.probe", write=True)
    step = kit.apply("study.prep", project="square", study=STUDY, engine=ENGINE)
    assert step.ok(), step.issues
    for job in ("mesh", "solves", "observe"):
        request = next_call(step, "job.launch")
        assert Path(request["dir"]).name == f"{job}-{ENGINE}-{STUDY}-001"
        step = kit.apply("job.launch", **request, foreground=True)
        assert step.ok() and step.runs, [(r.run, r.state, r.words) for r in step.runs]

    shown = kit.run("result.show", **next_call(step, "result.show"))
    assert (shown.study, shown.engine) == (STUDY, ENGINE) and len(shown.rows) == CASES
    for row in shown.rows:
        number, unit = row.value.split()
        assert (row.observable, unit, row.converged) == ("potential_centre", "V", "yes"), row
        assert abs(float(number) - 0.5) < ROUND_OFF, row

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
