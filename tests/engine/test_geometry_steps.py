"""The geometry's check, Gmsh's meshing, the pass-through and the mesh's check, run inside the
person's `gmsh` environment, and Netgen's meshing and the mesh's check inside their `ngsolve`
(geometry.md §§ 3, 5, 6, 7, 8; workflow.md § 2.3; testing.md § 1): on the templates' geometries, and
on a unit disk, a square with a named corner and a unit cube of the test's own."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from femkit.core.sentence import Sentence
from femkit.core.persist import read_json, write_json
from femkit.definitions import catalogue
from femkit.programs import documents
from tests import kit
from tests.kit import DISK, ctx, inside, mesh, staged, template_geometry

# The unit disk again, its script meshing it too at order 2 and writing MESH (geometry.md § 3); with
# `forget`, its circle's group is taken out before the mesh is written.
DISK_MESHED = DISK.replace("gmsh.write(sys.argv[1])\n", """gmsh.write(sys.argv[1])
gmsh.option.setNumber("Mesh.MeshSizeMax", 0.2)
gmsh.model.mesh.generate(2)
gmsh.model.mesh.setOrder(2)
if "forget" in sys.argv[3:]:
    gmsh.model.removePhysicalGroups([(1, t) for _, t in gmsh.model.getPhysicalGroups(1)])
gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)
gmsh.option.setNumber("Mesh.Binary", 0)
gmsh.write(sys.argv[2])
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
    return inside("gmsh", ["python", *staged("programs/stages/check_geometry.py", work), "contract.json",
                           "geometry.xao", "groups.json", "geometry.brep", "checked.json", "outputs.json", *mesh], work)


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
    reason = Sentence.of(json.loads((tmp_path / "checked.json").read_text())["reason"]["sentence"])
    assert {"ghost", "left"} <= set(kit.apart(reason)), result.stdout
    assert {"name": "left", "dimension": 1} in [{k: g[k] for k in ("name", "dimension")}
                                                 for g in observed(tmp_path)["unpromised"]]


def test_a_geometry_holding_more_dimensions_than_its_frame_fails_the_check(tmp_path):
    """Fails if the geometry's check passes a geometry holding a volume under a 2-D frame —
    a drawing no physics of the frame means — or fails it for another reason than the pieces' and
    the frame's dimensions (geometry.md § 3)."""
    assert kit.drawing(tmp_path, "import sys, gmsh\ngmsh.initialize()\nbox = gmsh.model.occ.addBox(0, 0, 0, 1, 1, 1)\n"
                                 "gmsh.model.occ.synchronize()\n"
                                 "gmsh.model.setPhysicalName(3, gmsh.model.addPhysicalGroup(3, [box]), 'domain')\n"
                                 "gmsh.write(sys.argv[1])\ngmsh.finalize()\n", {}, "geometry.xao").ok
    result = check(tmp_path, documents.make("contract", dimension=2, groups={"domain": 3}, mesh=None))
    assert not result.ok
    reason = Sentence.of(json.loads((tmp_path / "checked.json").read_text())["reason"]["sentence"])
    assert {k: "".join(p.text for p in v) for k, v in reason.values.items()} == {"dimension": "3", "frame": "2"}, \
        result.stdout


#: A unit square with a segment inside it, fragmented into it so the mesh conforms to it, a script of the
#: test's own (geometry.md § 2): the body `domain`, its four sides `rim`, and the segment `slit`, a face
#: embedded in the body.
SLIT = """
import sys
import gmsh
gmsh.initialize()
square = gmsh.model.occ.addRectangle(0, 0, 0, 1, 1)
slit = gmsh.model.occ.addLine(gmsh.model.occ.addPoint(0.25, 0.5, 0), gmsh.model.occ.addPoint(0.75, 0.5, 0))
out, children = gmsh.model.occ.fragment([(2, square)], [(1, slit)])
gmsh.model.occ.synchronize()
(body,) = [t for d, t in out if d == 2]
inside = [t for _, t in children[1]]
rim = [t for _, t in gmsh.model.getEntities(1) if t not in inside]
gmsh.model.setPhysicalName(2, gmsh.model.addPhysicalGroup(2, [body]), "domain")
gmsh.model.setPhysicalName(1, gmsh.model.addPhysicalGroup(1, rim), "rim")
gmsh.model.setPhysicalName(1, gmsh.model.addPhysicalGroup(1, inside), "slit")
gmsh.write(sys.argv[1])
gmsh.finalize()
"""


def tags(groups: dict, *names: str, right_of: float | None = None, left_of: float | None = None) -> list[int]:
    """The tags of the pieces of the groups ``names`` in a `groups` document — those whose centre lies
    right of x = ``right_of``, or left of x = ``left_of``, where given — each once, in order."""
    return sorted({p["tag"] for n in names for p in groups["groups"][n]["pieces"]
                   if (right_of is None or p["centre"][0] > right_of) and (left_of is None or p["centre"][0] < left_of)})


def test_the_geometry_check_lists_each_body_pieces_faces_on_its_surface_and_inside_it(tmp_path):
    """Fails if the geometry's check does not list each body piece's faces, on its surface and embedded in
    it, so the groups check would miss a face fixed at another value on a held body (geometry.md § 7.1,
    item 1: "The geometry stage's check writes each group's pieces into `groups.json`, and for each piece
    of a body, its faces: on its surface and inside it"; § 7). The slab's `high`: `right`, `middle` and the
    edges of `sides` right of x = 0.5; its `low`, `left`, `middle` and those left of it. A square with a
    segment inside it: its four sides and the segment."""
    slab = tmp_path / "slab"
    slab.mkdir()
    assert check(slab, template_geometry("layered_capacitor", slab)).ok
    groups = observed(slab)
    (high,), (low,) = groups["groups"]["high"]["pieces"], groups["groups"]["low"]["pieces"]
    assert high["faces"] == sorted(tags(groups, "right", "middle") + tags(groups, "sides", right_of=0.5))
    assert low["faces"] == sorted(tags(groups, "left", "middle") + tags(groups, "sides", left_of=0.5))
    square = tmp_path / "square"
    square.mkdir()
    assert kit.drawing(square, SLIT, {}, "geometry.xao").ok
    assert check(square, documents.make("contract", dimension=2, groups={"domain": 2, "rim": 1, "slit": 1},
                                        mesh=None)).ok
    groups = observed(square)
    (domain,) = groups["groups"]["domain"]["pieces"]
    assert domain["faces"] == tags(groups, "rim", "slit") and len(tags(groups, "rim")) == 4


#: How far above the size asked a mesher's elements lie at a group it sizes, at most: Gmsh's about the
#: size, at least four fifths of one element per size along the group; Netgen's 1.0 to 1.9 times the
#: size asked (geometry.md § 8, measured 2026-12-17 in 2-D and 2026-12-21 in 3-D).
AT_THE_GROUP = {"gmsh": 1 / 0.8, "netgen": 1.9}
#: Each case of a size on a group, at the recipe's size 0.2 and a growth of 0.5: the mesher; whether the
#: square has `bottom_a` inside `sides` (`shared_square`); the recipe's `sizes`; and each group's length,
#: its size there the smallest of the groups' that hold it, and the most elements a group far from
#: every sized group holds, one per largest size, and one more.
SIZED = {
    "gmsh": ("gmsh", False, {"left": 0.02}, {"left": (1.0, 0.02)}, {"right": 1 / 0.2 + 1}),
    "netgen": ("netgen", False, {"left": 0.02}, {"left": (1.0, 0.02)}, {"right": 1 / 0.2 + 1}),
    "netgen, bottom_a sized below sides": ("netgen", True, {"sides": 0.05, "bottom_a": 0.01},
                                           {"bottom_a": (0.5, 0.01)}, {}),
    "netgen, sides sized below bottom_a": ("netgen", True, {"sides": 0.01, "bottom_a": 0.05},
                                           {"bottom_a": (0.5, 0.01)}, {}),
}


@pytest.mark.parametrize("case", SIZED)
def test_a_size_on_a_group_refines_the_mesh_near_it(tmp_path, case):
    """Fails if a recipe's size on a named group leaves each mesher's mesh near it as coarse as
    elsewhere — Netgen's `maxh` not set on the group's shapes, or set on a piece two sized groups share
    at the larger size — or refines it away from it (geometry.md § 6)."""
    mesher, shared, sizes, near, far = SIZED[case]
    contract = shared_square(tmp_path) if shared else template_geometry("laplace_square", tmp_path)
    if mesher == "gmsh":
        result = mesh(tmp_path, contract, size=0.2, order=1, growth=0.5, sizes=sizes)
    else:
        assert check(tmp_path, contract).ok
        result = netgen(tmp_path, contract, size=0.2, growth=0.5, sizes=sizes)
    assert result.ok, result.stdout
    regions = read_json(tmp_path / "regions.json")["groups"]
    for group, (length, size) in near.items():
        assert regions[group]["elements"] >= length / (AT_THE_GROUP[mesher] * size), (group, regions[group])
    for group, most in far.items():
        assert regions[group]["elements"] <= most, (group, regions[group])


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
    for argv, passes in ((["forget"], False), ([], True)):
        built = kit.drawing(tmp_path, DISK_MESHED, {"radius": 1.0}, "geometry.xao", "mesh.msh", *argv)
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
    assert kit.drawing(tmp_path, DISK_MESHED, {"radius": 1.0}, "geometry.xao", "given.msh").ok
    assert check(tmp_path, contract, "given.msh").ok
    (tmp_path / "groups.json").unlink()
    write_json(tmp_path / "recipe.json", documents.make(
        "recipe", dimension=2, groups=contract["groups"], size=0.2, order=2, growth=None, sizes={}))
    passed = inside("gmsh", ["python", *staged("programs/stages/pass_mesh.py", tmp_path), "given.msh",
                             "recipe.json", "mesh.msh", "regions.json"], tmp_path)
    assert passed.ok, passed.stdout
    assert (tmp_path / "mesh.msh").read_bytes() == (tmp_path / "given.msh").read_bytes()
    regions = documents.check("regions", read_json(tmp_path / "regions.json"))
    assert set(regions["groups"]) == {"body", "rim"}
    assert all(g["elements"] > 0 for g in regions["groups"].values())
    judged = inside("gmsh", ["python", *staged("programs/stages/check_mesh.py", tmp_path), "recipe.json",
                             "regions.json", "checked.json", "outputs.json", "mesh.msh"], tmp_path)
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


def netgen(work: Path, contract: dict, size: float, growth: float | None = None, sizes: dict | None = None):
    """Netgen's meshing of `<work>/geometry.brep` and `<work>/groups.json`, as the geometry's check
    wrote them, at the largest size ``size``, with ``growth`` and the local ``sizes`` where given, then
    the one mesh check, each run inside the environment the run layer's table gives the mesher,
    `ngsolve`, with the arguments its definition declares (netgen.toml): the check handed the
    meshing's output as the run's log, as the run script copies a program's output into it, and each
    start of a line Netgen writes when it gave up, as a stage's check is handed them (workflow.md
    § 2.3). The check's result, the check run however the meshing exited, as a stage's check is
    (jobs.md § 4, block 12)."""
    mesher = catalogue.meshers(ctx())["netgen"]
    runs = catalogue.tools(ctx()).meshers["netgen"]
    write_json(work / "recipe.json", documents.make("recipe", dimension=contract["dimension"],
                                                    groups=contract["groups"], size=size, order=1, growth=growth,
                                                    sizes=sizes or {}))
    log = kit.files().name("log")
    files = {"{recipe}": "recipe.json", "{geometry}": "geometry.brep", "{groups}": "groups.json", "{mesh}": "mesh.vol",
             "{regions}": "regions.json", "{report}": "report.json", "{checked}": "checked.json",
             "{outputs}": "outputs.json", "{log}": log}
    meshed = inside(runs, ["python", *staged(mesher.program, work),
                                         *[files.get(a, a) for a in mesher.arguments]], work)
    meshed.log.replace(work / log)              # the meshing's output, as the run's log holds it
    return inside(runs, ["python", *staged(mesher.check[2], work), *[files.get(a, a) for a in mesher.check[3:]],
                         *mesher.check_options()], work)


#: The Laplace square's script with `bottom_a`, the first half of its bottom side, an edge `sides` holds
#: too: the square cut at the bottom's midpoint, so its bottom is two edges, and the one with x < side / 2
#: named `bottom_a` as well (geometry.md § 7.1).
SHARED_SQUARE = (
    ("        square = gmsh.model.occ.addRectangle(0, 0, 0, side, side)\n",
     "        square = gmsh.model.occ.addRectangle(0, 0, 0, side, side)\n"
     "        cut = gmsh.model.occ.addPoint(side / 2, 0, 0)\n"
     "        (square,) = [t for d, t in gmsh.model.occ.fragment([(2, square)], [(0, cut)])[0] if d == 2]\n"),
    ('        name(1, sides, "sides")\n',
     '        name(1, sides, "sides")\n'
     '        name(1, [c for c in sides if gmsh.model.occ.getCenterOfMass(1, c)[0] < side / 2\n'
     '                 and abs(gmsh.model.occ.getCenterOfMass(1, c)[1]) < near], "bottom_a")\n'))


def shared_square(work: Path) -> dict:
    """The Laplace square with `bottom_a` inside `sides` (`SHARED_SQUARE`), built in ``work`` by its
    script inside the `gmsh` environment, as the geometry stage runs it (`kit.drawing`), into
    `geometry.xao`: its contract."""
    script = (catalogue.templates(ctx())["laplace_square"] / "components" / "square" / "geometry.py").read_text()
    for old, new in SHARED_SQUARE:
        assert script.count(old) == 1, old
        script = script.replace(old, new)
    built = kit.drawing(work, script, {"side": 1.0}, "geometry.xao")
    assert built.ok, built.stdout
    return documents.make("contract", dimension=2, groups={"domain": 2, "left": 1, "right": 1, "sides": 1,
                                                           "bottom_a": 1}, mesh=None)


@pytest.mark.parametrize("template", ["laplace_square", "layered_capacitor", "bottom_a inside sides"])
def test_netgen_meshes_a_templates_geometry_with_every_promised_group_named(tmp_path, template):
    """Fails if Netgen's meshing of a template's geometry fails, or its mesh — as NGSolve reads
    `mesh.vol` back — leaves out a promised group, or the one mesh check refuses it; or its report
    does not give each promised group its regions, with the elements the region map counts: a piece in
    one group alone named by that group, a piece two groups share named after both (geometry.md § 7.1:
    "the shape of a piece that two groups share is named after both, in the order of their names,
    joined by `+`: `bottom_a+sides`. A piece in one group alone is named by that group, as before. The
    report lists each group's regions (§ 8): `sides` holds `sides` and `bottom_a+sides`, and
    `bottom_a` holds `bottom_a+sides`"; § 5)."""
    contract = shared_square(tmp_path) if template == "bottom_a inside sides" else template_geometry(template, tmp_path)
    assert check(tmp_path, contract).ok
    result = netgen(tmp_path, contract, size=0.1)
    assert result.ok, result.stdout
    regions = documents.check("regions", read_json(tmp_path / "regions.json"))["groups"]
    report = documents.check("report", read_json(tmp_path / "report.json"))["groups"]
    assert {n: g["dimension"] for n, g in regions.items()} == contract["groups"]
    shared = {"sides": ["bottom_a+sides", "sides"], "bottom_a": ["bottom_a+sides"]} if "bottom_a" in contract["groups"] \
        else {}
    assert {n: sorted(g["regions"]) for n, g in report.items()} == {n: shared.get(n, [n]) for n in contract["groups"]}
    assert all(report[n]["elements"] == regions[n]["elements"] > 0 for n in regions), (regions, report)
    assert set(read_json(tmp_path / "outputs.json")["files"]) == {"regions.json", "mesh.vol", "report.json"}


def test_a_group_of_points_netgen_keeps_none_of_in_2d_is_named_by_the_mesh_check(tmp_path):
    """Fails if a 2-D geometry promising a group of points breaks Netgen's meshing — named, Netgen
    keeps no such group, and NGSolve does not read the mesh it saves (measured 2026-12-09) — rather
    than leaving it unnamed for the one mesh check to name, as every group a mesher does not keep is,
    even where the recipe sizes it, as a point is promised to be sized (geometry.md §§ 5, 6, 8)."""
    square = catalogue.templates(ctx())["laplace_square"] / "components" / "square" / "geometry.py"
    named = '        name(1, sides, "sides")\n'   # the square, its first corner named too: a group of points
    corner = square.read_text().replace(named, named + '        name(0, [gmsh.model.getEntities(0)[0][1]], "corner")\n')
    assert "corner" in corner
    assert kit.drawing(tmp_path, corner, {"side": 1.0}, "geometry.xao").ok
    contract = documents.make("contract", dimension=2, groups={"domain": 2, "left": 1, "right": 1, "sides": 1,
                                                               "corner": 0}, mesh=None)
    assert check(tmp_path, contract).ok
    result = netgen(tmp_path, contract, size=0.25, growth=0.5, sizes={"corner": 0.05})
    assert not result.ok and (tmp_path / "checked.json").is_file(), result.stdout   # the check's verdict, written
    reason = json.loads((tmp_path / "checked.json").read_text())["reason"]
    assert reason["sentence"]["values"]["group"] == [{"text": "corner", "apart": True}]


#: A unit cube, its body `domain` and its edge x = y = 0 `edge`: geometry.md § 8's measured 3-D case.
CUBE = """
import sys
import gmsh
gmsh.initialize()
cube = gmsh.model.occ.addBox(0, 0, 0, 1, 1, 1)
gmsh.model.occ.synchronize()
edge = [t for _, t in gmsh.model.getEntities(1)
        if all(abs(c) < 1e-9 for c in gmsh.model.occ.getCenterOfMass(1, t)[:2])]
gmsh.model.setPhysicalName(3, gmsh.model.addPhysicalGroup(3, [cube]), "domain")
gmsh.model.setPhysicalName(1, gmsh.model.addPhysicalGroup(1, edge), "edge")
gmsh.write(sys.argv[1])
gmsh.finalize()
"""


def test_netgen_giving_up_in_3d_and_raising_fails_the_mesh_check_with_its_words(tmp_path):
    """Fails if Netgen, giving up on a face of a 3-D geometry and then raising, so that it writes no
    region map, leaves the mesh check failing for that missing map, `malformed`, rather than `gave-up`
    with Netgen's own lines from the run's log (geometry.md § 8: "the check fails, `gave-up`, with
    Netgen's lines as its reason, and records no output, whatever Netgen exited"; workflow.md § 2.3).
    The case is § 8's measured one: the unit cube at the size 0.2, an edge sized 0.01, a growth of 2."""
    assert kit.drawing(tmp_path, CUBE, {}, "geometry.xao").ok
    contract = documents.make("contract", dimension=3, groups={"domain": 3, "edge": 1}, mesh=None)
    assert check(tmp_path, contract).ok
    (tmp_path / "outputs.json").unlink()            # the geometry check's: the mesh check's own is looked for
    result = netgen(tmp_path, contract, size=0.2, growth=2, sizes={"edge": 0.01})
    assert not (tmp_path / "regions.json").exists(), result.stdout   # Netgen raised: no region map
    told = verdict(tmp_path)
    assert not result.ok and not told["passed"] and told["reason"]["code"] == "gave-up", told
    starts = tuple(kit.shipped("meshers")["netgen"].gave_up)
    wrote = [line for line in (tmp_path / kit.files().name("log")).read_text(errors="replace").splitlines()
             if line.startswith(starts)]
    said = kit.apart(Sentence.of(told["reason"]["sentence"]))
    assert wrote and all(line in said for line in wrote), (wrote, said)
    assert not (tmp_path / "outputs.json").exists()


#: The Laplace square's groups, as its contract promises them.
SQUARE_GROUPS = {"domain": 2, "left": 1, "right": 1, "sides": 1}


def readgmsh(work: Path, groups: dict):
    """The pass-through's region map of `<work>/given.msh`, the script's own mesh, for ``groups``; then
    `readgmsh`'s program and its check, each run with the arguments its declaration gives it, in the
    environment the run layer's table gives it (geometry.md § 8), the check handed the geometry's
    check's `groups.json`: the check's result."""
    write_json(work / "recipe.json", documents.make("recipe", dimension=2, groups=groups, size=0.1, order=1,
                                                    growth=None, sizes={}))
    passed = inside("gmsh", ["python", *staged("programs/stages/pass_mesh.py", work), "given.msh", "recipe.json", "mesh.msh",
                             "regions.json"], work)
    assert passed.ok, passed.stdout
    converter = catalogue.converters(ctx())["readgmsh"]
    runs = catalogue.tools(ctx()).converters["readgmsh"]
    write_json(work / "handed.json", documents.make("handed", dimension=2, groups=groups,
                                                    keeps_shared=converter.kept_shared(2), tool="readgmsh"))
    files = {"{given}": "mesh.msh", "{handed}": "handed.json", "{report}": "report.json", "{groups}": "groups.json",
             "{checked}": "checked.json", "{outputs}": "outputs.json"}
    read = inside(runs, ["python", *staged(converter.program, work), *[files.get(a, a) for a in converter.arguments]],
                  work)
    assert read.ok, read.stdout
    return inside(runs, ["python", *staged(converter.check[2], work), *[files.get(a, a) for a in converter.check[3:]]],
                  work)


def test_readgmsh_reports_each_group_as_the_region_map_has_it(tmp_path):
    """Fails if `readgmsh` and its check, run as declared, give a report whose groups, regions or
    elements are not the region map's (geometry.md § 8). The Laplace square's script meshes the square
    itself at order 1 (`kit.meshing_itself`)."""
    script = kit.meshing_itself(kit.copy_template(tmp_path / "projects", "laplace_square")).read_text()
    groups = dict(SQUARE_GROUPS)
    work = tmp_path / "work"
    work.mkdir()
    built = kit.drawing(work, script, {"side": 1.0}, "geometry.xao", "given.msh")
    assert built.ok, built.stdout
    assert check(work, documents.make("contract", dimension=2, groups=groups, mesh=1), "given.msh").ok
    result = readgmsh(work, groups)
    regions = documents.check("regions", read_json(work / "regions.json"))["groups"]
    report = documents.check("report", read_json(work / "report.json"))["groups"]
    assert result.ok and verdict(work)["warnings"] == [], result.stdout
    assert {n: g["regions"] for n, g in report.items()} == {n: [n] for n in groups}
    assert {n: g["elements"] for n, g in report.items()} == {n: g["elements"] for n, g in regions.items()}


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
