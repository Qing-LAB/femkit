"""NGSolve's solve entry, running femkit's main loop with femkit's library for NGSolve and its
electrostatics module (translation.md § 12), inside the person's `ngsolve` environment as a run
holds them: started from femkit's zip with every module its chain reaches, on case tables written as
the layout places them and a mesh Netgen saved. NGSolve's parser around them: its write's tables
solved, the status of femkit's program package run as the solve's check runs it, and its read as the
read stage runs it, in `postprocess`.

The Laplace square: 0 V on its left side, 1 V on its right, its top and bottom insulated, drawn in
centimetres, solved as drawn, its nodes' coordinates exported in metres. Its potential is
φ = x / (1 cm) exactly, at every point, and linear elements reproduce a linear field exactly, at
every mesh: a fixed value on the wrong face, a scaling not applied or a node's value exported at
another node reads wrong there."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

from femkit.programs.engines import reporting
from femkit.programs.engines.program import tables
from tests.kit import ctx, inside, matched, staged

#: The unit square, meshed by Netgen and saved in its own format with every group's name: the body
#: `domain`, the faces `left`, `right` and `sides`.
SQUARE = """\
import sys
from netgen.occ import OCCGeometry, Rectangle, X, Y
face = Rectangle(1, 1).Face()
face.name = "domain"
face.edges.Min(X).name = "left"
face.edges.Max(X).name = "right"
face.edges.Min(Y).name = "sides"
face.edges.Max(Y).name = "sides"
OCCGeometry(face, dim=2).GenerateMesh(maxh=0.1).Save(sys.argv[1])
"""

#: How far a coordinate is scaled into metres: the square drawn in centimetres.
SCALING, UNIT = 0.01, "cm"

#: The case's tables as models.md § 9.1 lays them out, the mesh's report named beside the mesh, each
#: value per centimetre, as NGSolve is handed it (translation.md § 6.4).
TABLES = f"""\
[case]
schema = {tables.SCHEMA}
mesh = "mesh.vol"
report = "report.json"
dimension = 2
scaling = {SCALING}
order = 1
steps = ["potential"]
export = "nodes.npz"

[constants]
vacuum_permittivity = 8.8541878188e-14

[steps.potential]
kind = "stationary"
physics = ["electrostatics"]

[steps.potential.numerics]
element = "h1ho"
order = 1
solver = "sparsecholesky"

[steps.potential.electrostatics]
formulation = "electrostatics"
unknown = "potential"
meaning = "per unit depth"

[steps.potential.electrostatics.fixed.left]
value = 0.0

[steps.potential.electrostatics.fixed.right]
value = 1.0

[steps.potential.electrostatics.natural.sides]

[steps.potential.electrostatics.coefficient.domain]
relative_permittivity = 1.0
"""

#: How far, in volts, a node's potential may lie from its exact value: round-off alone, since the solve is
#: direct and its elements linear (measured 2026-12-09: at most 5.6e-16 V on this mesh unscaled).
ROUND_OFF = 1e-12

#: The square's mesh's report, as Netgen's meshing writes it: each group its own region (mesh.md § 3).
REPORT = {"domain": ["domain"], "left": ["left"], "right": ["right"], "sides": ["sides"]}


def reported(work: Path) -> None:
    """The square's mesh's report, `report.json`, beside its mesh in ``work`` (`REPORT`)."""
    from femkit.programs import documents
    documents.write(str(work / "report.json"), "report", documents.make("report", groups={
        g: {"regions": regions, "elements": 1} for g, regions in REPORT.items()}))


def ran(tmp_path: Path, text: str):
    """NGSolve's solve entry run on the tables ``text`` in a run's folder of its own, started from
    femkit's zip as prep writes it (jobs.md § 1.1), beside the square's mesh and its report: the
    folder and the result."""
    work = tmp_path / "run"
    work.mkdir()
    main = staged("programs/engines/ngsolve/solve.py", work)
    (work / "square.py").write_text(SQUARE)
    assert inside("ngsolve", ["python", "square.py", "mesh.vol"], work).ok
    reported(work)
    (work / "tables.toml").write_text(text)
    return work, inside("ngsolve", ["python", *main, "tables.toml", "messages.jsonl"], work)


def leaves(table: dict, names: tuple = ()) -> set[tuple[str, str, str]]:
    """Each value the tables hold: its section's heading, its key and the value as the tables spell
    it."""
    out = set()
    for key, value in table.items():
        out |= leaves(value, (*names, key)) if isinstance(value, dict) else {(".".join(names), key, tables.spell(value))}
    return out


def test_a_run_ended_by_an_error_records_it_and_exits_1(tmp_path):
    """Fails if a case the library refuses — a fixed face the mesh does not have, which its report
    lacks — ends otherwise than with exit 1, its reason as the run's error record, naming the face,
    the step it ended timed, and no export written (translation.md § 12.2: "An exception that ends it
    is recorded by `error()`, and the run fails"; § 12.4)."""
    work, result = ran(tmp_path, TABLES.replace("fixed.right]", "fixed.top]"))
    assert not result.ok and result.returncode == 1
    held = reporting.records(str(work / "messages.jsonl"))
    said = held[-1]["sentence"]["values"]                                   # its error, its values by name
    assert (held[-1]["kind"], said["missing"], said["kind"]) == ("error", [{"apart": True, "text": "top"}],
                                                                 [{"apart": False, "text": "face"}])
    assert reporting.steps(held)[-1] == {"name": "potential: parts", "time": held[-1]["seconds"]}
    assert not (work / "nodes.npz").exists()


def test_your_options_for_a_call_the_library_does_not_name_end_the_run_naming_the_call(tmp_path):
    """Fails if a case's tables holding your own options for a call femkit's library for NGSolve does
    not name — `fespace`, where it names `space` — are solved with them left out, rather than the run
    ending with exit 1, its reason naming the call, and no export written (translation.md § 12.1: "A
    table for a call the library does not name stops the solve at the tables' load, naming it")."""
    work, result = ran(tmp_path, TABLES + "\n[options.fespace]\norder = 2\n")
    assert not result.ok and result.returncode == 1
    held = reporting.records(str(work / "messages.jsonl"))
    assert (held[-1]["kind"], held[-1]["sentence"]["values"]["other"]) == ("error", [{"apart": True, "text": "fespace"}])
    assert not (work / "nodes.npz").exists()


# ------------------------------------------------------------------ NGSolve's parser, around the main loop

def _given(handle: str, value, unit: str | None = None) -> dict:
    return {"handle": handle, "value": {"value": value, "unit": unit} if unit is not None else value,
            "said": f"the test's {handle}"}


STEP, PHYSICS = {"step": "potential", "formulation": "electrostatics"}, {"step": "potential", "physics": "electrostatics",
                                                                         "formulation": "electrostatics"}
#: The Laplace square above, its case's lines as `kit.lines` reads them, which the match gives NGSolve's
#: write: its body `domain`, 0 V on `left`, 1 V on `right`, `sides` insulating, drawn in centimetres.
LINES = {
    "schema": None, "dimension": 2, "unit": UNIT, "component": "component:square",
    "steps": [{"name": "potential", "physics": [{"name": "electrostatics", "formulation": "electrostatics",
                                                 "unknown": "potential"}]}],
    "groups": {"domain": 2, "left": 1, "right": 1, "sides": 1}, "mesh": "mesh.vol",
    "lines": [{"key": "steps.kind", "origin": "step", "choice": "stationary", **STEP, "values": [_given("step", "stationary")]},
              {"key": "meaning", "origin": "meaning", "choice": "per unit depth", **PHYSICS,
               "values": [_given("meaning", "per unit depth")]},
              {"key": "numerics.element", "origin": "element", "choice": "lagrange/1", **STEP,
               "values": [_given("numerics:element.family", "lagrange"), _given("numerics:element.degree", 1)]},
              {"key": "numerics.solver.kind", "origin": "solver", "choice": "direct", **STEP,
               "values": [_given("numerics:solver.kind", "direct")]},
              {"key": "constants.vacuum_permittivity", "origin": "constant", "formulation": "electrostatics",
               "values": [_given("constant:vacuum_permittivity", 8.8541878188e-12, "F/m")]},
              {"key": "properties.relative_permittivity", "origin": "material", "group": "domain", "level": "body",
               **PHYSICS, "values": [_given("material:domain:relative_permittivity", 1.0, "1")]},
              {"key": "conditions.potential.value", "origin": "left", "group": "left", "level": "boundary", **PHYSICS,
               "values": [_given("condition:left:value", 0.0, "V")]},
              {"key": "conditions.potential.value", "origin": "right", "group": "right", "level": "boundary", **PHYSICS,
               "values": [_given("condition:right:value", 1.0, "V")]},
              {"key": "conditions.insulating", "origin": "sides", "group": "sides", "level": "boundary", **PHYSICS}],
}

#: The standard form read inside `postprocess`: its nodes, the largest distance of their potential
#: from φ = x / s, s the scaling its second argument, and the coordinates of the nodes of each group.
FORMED = """\
import json, sys
import numpy, xarray
held = xarray.open_dataset(sys.argv[1])
x, phi, member = held["x"].values, held["potential"].values, held["in_group"].values
groups = [str(g) for g in held["group"].values]
print(json.dumps({"nodes": int(x.size), "error": float(numpy.abs(phi - x / float(sys.argv[2])).max()), "units": held["potential"].attrs["units"],
                  "groups": {g: sorted({round(float(v), 12) for v in x[member[:, j] == 1]}) for j, g in enumerate(groups)
                             if g in ("left", "right")}}))
"""


def test_ngsolves_parser_writes_the_tables_the_main_loop_solves_then_reads_its_status_and_nodes(tmp_path):
    """Fails if NGSolve's parser's write, handed what the match gives for the Laplace square drawn in
    centimetres, gives tables femkit's renderer and check refuse, or that femkit's main loop does not
    solve to φ = x / (1 cm) at every node; if the main
    loop's messages do not tell the start, each step in order with the seconds it took, and the end,
    or leave a value the tables hold unreported, or report it other than as the tables spell it; if
    its status, run as the solve's check runs it on the run's messages, does not pass the run, give
    it as finished, or report each parameter used as it was asked; or if its read, run as the read
    stage runs it in `postprocess`, refuses, or gives a standard form whose potential lies farther
    than round-off from φ = x / (1 cm), or whose `left` and `right` hold other nodes than those at
    x = 0 and x = 1 cm (translation.md § 12.5: write, status and read; § 12.4: `values`, "the values the engine
    used, each with its section and its key in the tables"; models.md § 9.1)."""
    from femkit.definitions import catalogue
    from femkit.programs.engines import form, parsing
    from femkit.programs import documents
    from femkit.models import inputs as solving

    c = ctx()
    d = catalogue.engine(c, "ngsolve")
    p, artifacts = d.parser_module, catalogue.artifacts(c)
    h = matched("ngsolve", {**LINES, "schema": form.SCHEMA}).writer_input
    f = p.write(h)
    assert f.command == ("{python}", "{zip}", "{solve}", "tables.toml", "{messages}")
    rendered = solving.render(f, h)
    solving.check(h, f, rendered, d)

    work = tmp_path / "run"
    work.mkdir()
    solve = staged(d.parser.solve, work, d.parser.path)          # the solve entry and the parser, in one zip
    zip_, parser = solve[0], d.parser.path
    (work / "square.py").write_text(SQUARE)
    assert inside("ngsolve", ["python", "square.py", "mesh.vol"], work).ok
    reported(work)
    (work / "tables.toml").write_text(rendered["tables.toml"].text)
    documents.write(str(work / "parameters.json"), "parameters", documents.make("parameters", rows=form.rows(f)))
    solved = inside("ngsolve", ["python", *solve, "tables.toml", "messages.jsonl"], work)
    assert solved.ok, solved.stdout
    held = reporting.records(str(work / "messages.jsonl"))
    assert (held[0]["kind"], held[0]["engine"], held[-1]["kind"]) == ("start", "ngsolve", "done")
    taken = reporting.steps(held)
    assert [s["name"] for s in taken] == ["mesh", "potential: parts", "potential: assemble", "potential: solve",
                                          "export"]
    assert all(s["time"] is not None and s["time"] >= 0 for s in taken)
    used = {(v["section"], v["key"], v["value"]) for r in held if r["kind"] == "values" for v in r["values"]}
    assert used == leaves(tomllib.loads(rendered["tables.toml"].text))

    checked = inside("ngsolve", ["python", zip_, parser, "status", "parameters.json", "run.log", "messages.jsonl",
                                 "status.json", "checked.json", "outputs.json", "nodes.npz"], work)
    assert checked.ok, checked.stdout
    assert json.loads((work / "checked.json").read_text())["passed"]
    record = json.loads((work / "status.json").read_text())
    assert record["outcome"] == "finished" and record["reason"] is None
    assert {r.handle: record["used"].get(parsing.used(r.section, r.keyword)) for r in f.parameters} == \
        {r.handle: r.asked for r in f.parameters}

    formulation = catalogue.formulations(c)["electrostatics"]
    form_type = next(t for t, a in artifacts.items() if a.form is not None)
    status = parsing.shared(catalogue.stages(c).status)
    documents.write(str(work / "read.json"), "read", documents.make(
        "read", field=formulation.unknown.name, unit=formulation.unknown.unit, dimension=2,
        form=artifacts[form_type].form.model_dump(mode="json"), status=status,
        attributes={"study": "s", "point": {}, "engine": "ngsolve"}))
    documents.write(str(work / "attributes.json"), documents.ATTRIBUTES, documents.make(
        documents.ATTRIBUTES, file={"engine": "ngsolve"}, variables={}, coordinates={}))
    read = inside("postprocess", ["python", zip_, parser, "read", "read.json", "attributes.json", "nodes.nc",
                                  "returned.json",
                                  f"{parsing.shared(p.NODES)}=nodes.npz", f"{status}=status.json",
                                  f"{parsing.REPORT}=report.json"], work)
    assert read.ok, read.stdout
    assert json.loads((work / "returned.json").read_text())["refused"] == []
    (work / "formed.py").write_text(FORMED)
    looked = inside("postprocess", ["python", "formed.py", "nodes.nc", str(SCALING)], work)
    assert looked.ok, looked.stdout
    formed = json.loads(looked.stdout.splitlines()[-1])
    assert formed["nodes"] > 100 and formed["units"] == "V" and formed["error"] < ROUND_OFF, formed
    assert formed["groups"] == {"left": [0.0], "right": [SCALING]}, formed["groups"]
