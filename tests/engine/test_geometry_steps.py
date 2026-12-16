"""The geometry's check, Gmsh's meshing, the pass-through and the mesh's check, run inside the
person's `gmsh` environment, and Netgen's meshing and the mesh's check inside their `ngsolve`
(geometry.md §§ 3, 5, 6, 7, 8; workflow.md § 2.3; testing.md § 1): on the templates' geometries, and
on a unit disk and a square with a named corner of the test's own."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from femkit.core.sentence import Sentence
from femkit.core.persist import read_json, write_json
from femkit.definitions import catalogue
from femkit.engines.stages import documents
from tests import kit
from tests.kit import DISK, ctx, inside, mesh, staged, template_geometry

# The unit disk again, its script meshing it too at order 2 and writing MESH (geometry.md § 3); with
# `forget`, its circle's group is taken out before the mesh is written.
DISK_MESHED = DISK.replace("gmsh.write(sys.argv[2])\n", """gmsh.write(sys.argv[2])
gmsh.option.setNumber("Mesh.MeshSizeMax", 0.2)
gmsh.model.mesh.generate(2)
gmsh.model.mesh.setOrder(2)
if "forget" in sys.argv[4:]:
    gmsh.model.removePhysicalGroups([(1, t) for _, t in gmsh.model.getPhysicalGroups(1)])
gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)
gmsh.option.setNumber("Mesh.Binary", 0)
gmsh.write(sys.argv[3])
""")


def disk_contract() -> dict:
    """The unit disk's contract (`kit.disk`), for a test that writes its script itself."""
    return documents.make("contract", dimension=2, groups={"body": 2, "rim": 1}, mesh=None)


def check(work: Path, contract: dict, *mesh: str):
    """The geometry's check of `<work>/geometry.xao` against ``contract``, as the geometry stage's
    check is (stages.toml): `groups.json` with each promised group's dimension and pieces,
    `geometry.brep`, its verdict into `checked.json` and its outputs' record into `outputs.json`;
    ``mesh``, the script's mesh where the contract declares one."""
    write_json(work / "contract.json", contract)
    return inside("gmsh", ["python", *staged("stages/check_geometry.py", work), "contract.json", "geometry.xao",
                           "groups.json", "geometry.brep", "checked.json", "outputs.json", *mesh], work)


def verdict(work: Path) -> dict:
    """A check's verdict, a `checked` document."""
    return documents.check("checked", read_json(work / "checked.json"))


def observed(work: Path) -> dict:
    """The check's `groups.json`, a `groups` document."""
    return documents.check("groups", read_json(work / "groups.json"))


def test_the_layered_capacitor_slab_holds_each_promised_group_at_its_dimension(tmp_path):
    """Fails if the geometry's check refuses a template's own geometry, or what it writes does not
    hold each promised group at its promised dimension with its pieces, and nothing unpromised
    (geometry.md § 7)."""
    contract = template_geometry("layered_capacitor", tmp_path)
    result = check(tmp_path, contract)
    assert result.ok, result.stdout
    groups = observed(tmp_path)
    assert {n: g["dimension"] for n, g in groups["groups"].items()} == contract["groups"]
    assert all(g["pieces"] for g in groups["groups"].values()) and groups["unpromised"] == []


def test_a_promised_group_the_script_does_not_make_fails_the_check_naming_it(tmp_path):
    """Fails if the geometry's check passes a geometry missing a group its contract promises,
    or holding it at another dimension, or fails without naming each such group in its last line
    (geometry.md § 3)."""
    contract = template_geometry("laplace_square", tmp_path)
    contract["groups"] |= {"ghost": 1, "left": 2}
    result = check(tmp_path, contract)
    assert not result.ok
    reason = Sentence.of(json.loads((tmp_path / "checked.json").read_text())["reason"])
    assert {"ghost", "left"} <= set(kit.apart(reason)), result.stdout
    assert {"name": "left", "dimension": 1} in [{k: g[k] for k in ("name", "dimension")}
                                                 for g in observed(tmp_path)["unpromised"]]


def test_a_geometry_holding_more_dimensions_than_its_frame_fails_the_check(tmp_path):
    """Fails if the geometry's check passes a geometry holding a volume under a 2-D frame —
    a drawing no physics of the frame means — or fails it for another reason than the pieces' and
    the frame's dimensions (geometry.md § 3)."""
    (tmp_path / "geometry.py").write_text(
        "import sys, gmsh\ngmsh.initialize()\nbox = gmsh.model.occ.addBox(0, 0, 0, 1, 1, 1)\n"
        "gmsh.model.occ.synchronize()\n"
        "gmsh.model.setPhysicalName(3, gmsh.model.addPhysicalGroup(3, [box]), 'domain')\n"
        "gmsh.write(sys.argv[2])\ngmsh.finalize()\n")
    write_json(tmp_path / "inputs.json", documents.make("inputs", definitions={}))
    assert inside("gmsh", ["python", "geometry.py", "inputs.json", "geometry.xao"], tmp_path).ok
    result = check(tmp_path, documents.make("contract", dimension=2, groups={"domain": 3}, mesh=None))
    assert not result.ok
    reason = Sentence.of(json.loads((tmp_path / "checked.json").read_text())["reason"])
    assert {k: "".join(p.text for p in v) for k, v in reason.values.items()} == {"dimension": "3", "frame": "2"}, \
        result.stdout


def test_a_size_on_a_group_refines_the_mesh_near_it(tmp_path):
    """Fails if a recipe's size on a named group leaves the mesh near it as coarse as elsewhere —
    the size field not built, or not applied — or refines it away from it (geometry.md § 6)."""
    contract = template_geometry("laplace_square", tmp_path)
    result = mesh(tmp_path, contract, size=0.2, order=1, growth=0.5, sizes={"left": 0.02})
    assert result.ok, result.stdout
    regions = read_json(tmp_path / "regions.json")["groups"]
    assert regions["left"]["elements"] >= 0.8 / 0.02             # about one element per 0.02 along it
    assert regions["right"]["elements"] <= 1 / 0.2 + 1           # the largest size, far from it


def test_the_mesh_is_written_as_the_type_gmshs_definition_says_it_writes(tmp_path):
    """Fails if Gmsh's meshing writes its mesh in a format of its own choosing rather than the type
    its definition declares it writes — the file that type names, Gmsh's MSH of the version the type
    names, as text: the one every converter reads (workflow.md § 2.2; geometry.md §§ 5, 8)."""
    contract = template_geometry("laplace_square", tmp_path)
    assert mesh(tmp_path, contract, size=0.5, order=1).ok
    declared = catalogue.meshers(ctx())["gmsh"].writes["mesh"]               # `mesh/<format>-<version>`
    form, version = declared.split("/", 1)[1].split("-", 1)
    written = tmp_path / catalogue.artifacts(ctx())[declared].file
    assert form == "msh" and written.read_text().split("\n")[:2] == ["$MeshFormat", f"{version} 0 8"]   # 0: as text


def test_the_geometry_check_records_what_passed_and_writes_the_shapes_as_brep(tmp_path):
    """Fails if the geometry's check passes without its verdict, or without the SHA-256 of each
    output — the geometry, its groups, and the BREP it always writes — which a later stage's launch
    checks what it shares against; or writes no BREP Gmsh opens to the same shapes (jobs.md § 2;
    geometry.md § 8: "the geometry stage also writes its shapes as BREP")."""
    contract = template_geometry("laplace_square", tmp_path)
    result = check(tmp_path, contract)
    assert result.ok, result.stdout
    assert verdict(tmp_path) == {"schema": documents.schema("checked"), "passed": True, "reason": None, "warnings": []}
    files = ("geometry.xao", "groups.json", "geometry.brep")
    assert read_json(tmp_path / "outputs.json")["files"] == {
        f: hashlib.sha256((tmp_path / f).read_bytes()).hexdigest() for f in files}
    (tmp_path / "count.py").write_text("import sys, gmsh\ngmsh.initialize()\ngmsh.open(sys.argv[1])\n"
                                       "print(len(gmsh.model.getEntities(2)), len(gmsh.model.getEntities(1)))\n")
    shapes = [inside("gmsh", ["python", "count.py", f], tmp_path).stdout.split()[-2:] for f in files[::2]]
    assert shapes[0] == shapes[1] == ["1", "4"], shapes


def test_a_mesh_the_script_writes_is_checked_for_every_promised_group(tmp_path):
    """Fails if the geometry's check passes a mesh the contract declares that lacks a promised
    group, or fails without naming it; or refuses one holding every promised group, or records it
    without its SHA-256 (geometry.md § 3: "After the script runs, the check finds each promised group
    in the mesh")."""
    contract = disk_contract() | {"mesh": 2}
    (tmp_path / "geometry.py").write_text(DISK_MESHED)
    write_json(tmp_path / "inputs.json", documents.make("inputs", definitions={"radius": 1.0}))
    for argv, passes in ((["forget"], False), ([], True)):
        built = inside("gmsh", ["python", "geometry.py", "inputs.json", "geometry.xao", "mesh.msh", *argv], tmp_path)
        assert built.ok, built.stdout
        result = check(tmp_path, contract, "mesh.msh")
        assert result.ok == passes, result.stdout
    assert verdict(tmp_path)["passed"] and "mesh.msh" in read_json(tmp_path / "outputs.json")["files"]


def test_the_pass_through_passes_the_scripts_mesh_on_unchanged_and_maps_it_as_every_mesher_does(tmp_path):
    """Fails if the pass-through changes the mesh the script wrote, or maps it otherwise than every
    mesher's region map — each promised group by name with its elements, the mesh's own order —
    or the one mesh check refuses it; or it reads the promised groups' dimensions from anywhere but
    the recipe document it is handed — the geometry's `groups.json` removed before it runs
    (workflow.md § 2.3: the pass-through "passes it on unchanged"; geometry.md § 7: "The
    pass-through takes each promised group's dimension from the recipe document it is handed, never
    from `groups.json`"; § 5)."""
    contract = disk_contract() | {"mesh": 2}
    (tmp_path / "geometry.py").write_text(DISK_MESHED)
    write_json(tmp_path / "inputs.json", documents.make("inputs", definitions={"radius": 1.0}))
    assert inside("gmsh", ["python", "geometry.py", "inputs.json", "geometry.xao", "given.msh"], tmp_path).ok
    assert check(tmp_path, contract, "given.msh").ok
    (tmp_path / "groups.json").unlink()
    write_json(tmp_path / "recipe.json", documents.make(
        "recipe", dimension=2, groups=contract["groups"], size=0.2, order=2, growth=None, sizes={}))
    passed = inside("gmsh", ["python", *staged("stages/pass_mesh.py", tmp_path), "given.msh", "recipe.json",
                             "mesh.msh", "regions.json"], tmp_path)
    assert passed.ok, passed.stdout
    assert (tmp_path / "mesh.msh").read_bytes() == (tmp_path / "given.msh").read_bytes()
    regions = documents.check("regions", read_json(tmp_path / "regions.json"))
    assert set(regions["groups"]) == {"body", "rim"}
    assert all(g["elements"] > 0 for g in regions["groups"].values())
    judged = inside("gmsh", ["python", *staged("stages/check_mesh.py", tmp_path), "recipe.json", "regions.json",
                             "checked.json", "outputs.json", "mesh.msh"], tmp_path)
    assert judged.ok, judged.stdout


def test_each_piece_carries_its_centre_and_measure_as_the_geometry_has_them(tmp_path):
    """Fails if the geometry's check gives a piece of the Laplace square — the side 1 m — another
    centre or measure than the square's own: its body centred at (0.5, 0.5) with area 1, each side
    at its middle with length 1 — so Netgen's shapes would be matched to the wrong pieces, or none
    (geometry.md § 7: "its centre and its measure, its length, area or volume, for the carry onto
    Netgen's shapes")."""
    contract = template_geometry("laplace_square", tmp_path)
    assert check(tmp_path, contract).ok
    held = {name: sorted((tuple(p["centre"]), p["measure"]) for p in group["pieces"])
            for name, group in observed(tmp_path)["groups"].items()}
    assert held == pytest.approx({"domain": [((0.5, 0.5, 0.0), 1.0)], "left": [((0.0, 0.5, 0.0), 1.0)],
                                  "right": [((1.0, 0.5, 0.0), 1.0)],
                                  "sides": [((0.5, 0.0, 0.0), 1.0), ((0.5, 1.0, 0.0), 1.0)]}, abs=1e-12), held


def netgen(work: Path, contract: dict, size: float):
    """Netgen's meshing of `<work>/geometry.brep` and `<work>/groups.json`, as the geometry's check
    wrote them, at the largest size ``size``, then the one mesh check, each run inside the environment
    the run layer's table gives the mesher, `ngsolve`, with the arguments its definition declares
    (netgen.toml): the meshing's result where it failed, else the check's."""
    mesher = catalogue.meshers(ctx())["netgen"]
    runs = catalogue.tools(ctx()).meshers["netgen"]
    write_json(work / "recipe.json", documents.make("recipe", dimension=contract["dimension"],
                                                    groups=contract["groups"], size=size, order=1, growth=None,
                                                    sizes={}))
    files = {"{recipe}": "recipe.json", "{geometry}": "geometry.brep", "{groups}": "groups.json", "{mesh}": "mesh.vol",
             "{regions}": "regions.json", "{report}": "report.json", "{checked}": "checked.json",
             "{outputs}": "outputs.json"}
    meshed = inside(runs, ["python", *staged(mesher.program, work),
                                         *[files.get(a, a) for a in mesher.arguments]], work)
    if not meshed.ok:
        return meshed
    return inside(runs, ["python", *staged(mesher.check[2], work),
                                       *[files.get(a, a) for a in mesher.check[3:]]], work)


@pytest.mark.parametrize("template", ["laplace_square", "layered_capacitor"])
def test_netgen_meshes_a_templates_geometry_with_every_promised_group_named(tmp_path, template):
    """Fails if Netgen's meshing of a template's geometry fails, or its mesh — as NGSolve reads
    `mesh.vol` back — leaves out a promised group, or the one mesh check refuses it; or its report
    does not give each promised group its own name as its region, with the elements the region map
    counts (geometry.md § 8: "It writes `mesh.vol`, its region map and its report. Its regions are
    the group names themselves"; § 5)."""
    contract = template_geometry(template, tmp_path)
    assert check(tmp_path, contract).ok
    result = netgen(tmp_path, contract, size=0.1)
    assert result.ok, result.stdout
    regions = documents.check("regions", read_json(tmp_path / "regions.json"))["groups"]
    report = documents.check("report", read_json(tmp_path / "report.json"))["groups"]
    assert {n: g["dimension"] for n, g in regions.items()} == contract["groups"]
    assert {n: g["regions"] for n, g in report.items()} == {n: [n] for n in contract["groups"]}
    assert all(report[n]["elements"] == regions[n]["elements"] > 0 for n in regions), (regions, report)
    assert set(read_json(tmp_path / "outputs.json")["files"]) == {"regions.json", "mesh.vol", "report.json"}


def test_a_group_of_points_netgen_keeps_none_of_in_2d_is_named_by_the_mesh_check(tmp_path):
    """Fails if a 2-D geometry promising a group of points breaks Netgen's meshing — named, Netgen
    keeps no such group, and NGSolve does not read the mesh it saves (measured 2026-12-09) — rather
    than leaving it unnamed for the one mesh check to name, as every group a mesher does not keep is
    (geometry.md §§ 5, 8)."""
    square = catalogue.templates(ctx())["laplace_square"] / "components" / "square" / "geometry.py"
    named = '        name(1, sides, "sides")\n'   # the square, its first corner named too: a group of points
    corner = square.read_text().replace(named, named + '        name(0, [gmsh.model.getEntities(0)[0][1]], "corner")\n')
    assert "corner" in corner
    (tmp_path / "geometry.py").write_text(corner)
    write_json(tmp_path / "inputs.json", documents.make("inputs", definitions={"side": 1.0}))
    assert inside("gmsh", ["python", "geometry.py", "inputs.json", "geometry.xao"], tmp_path).ok
    contract = documents.make("contract", dimension=2, groups={"domain": 2, "left": 1, "right": 1, "sides": 1,
                                                               "corner": 0}, mesh=None)
    assert check(tmp_path, contract).ok
    result = netgen(tmp_path, contract, size=0.25)
    assert not result.ok, result.stdout
    reason = json.loads((tmp_path / "checked.json").read_text())["reason"]
    assert reason["values"]["group"] == [{"text": "corner", "apart": True}]


def test_the_gmsh_environments_own_check_passes(tmp_path):
    """Fails if the `gmsh` environment's declared check — a square built, grouped and meshed with
    Gmsh's own Python module, its groups counted — does not pass as `env validate` would run it, by
    its program's key in `programs.toml` (envs.md §§ 3.6, 6.2)."""
    from femkit.envs import checks
    from femkit.envs.state import definition
    r = checks.runner(ctx(), "gmsh", definition(ctx(), "gmsh"))
    (declared,) = r.env.checks
    (step, _) = checks.steps(r, [declared])
    outcome = checks.run_check(r, declared, step.argv, tmp_path / declared.id)
    assert outcome.outcome == "passed", (outcome.reason, Path(outcome.log).read_text()[-2000:])
