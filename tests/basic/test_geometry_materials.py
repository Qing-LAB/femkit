"""A component's contract, a mesh recipe, a material and a component's assignment (geometry.md §§ 3,
6, 7; materials.md §§ 1, 3–5): each part's check, on a copy of a template changed as its person
would change it, through `project check`. That each template passes, and carries each key's help,
is tests/basic/test_templates.py's."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pytest

from tests import kit
from femkit.core.persist import read_json
from femkit.core.schema import LENGTH
from femkit.core.sentence import Piece, Sentence
from femkit.definitions import catalogue
from tests.kit import slab  # noqa: F401 -- a fixture

COMPONENT = "components/slab/component.toml"
MESH = "mesh/uniform.toml"
LOW, HIGH = "materials/dielectric_1/material.toml", "materials/dielectric_2/material.toml"
KINDS = ("component", "mesh", "material")    # the part kinds these checks find on


def checked(slab: Path) -> list[tuple]:
    """Every finding `project check` makes on the project's components, recipes and materials: its
    code, file, key, right value and choices."""
    found = kit.run("project.check", project=slab.name).issues
    return [(i.code, i.file, i.key, i.right, i.choices) for i in found if i.subject.partition(":")[0] in KINDS]


# ------------------------------------------------------------------ the component's contract

def test_a_frames_unit_is_a_unit_of_length(slab):
    """Fails if a frame's unit that is no unit of length — every length handed to the script is
    converted to it — is not a finding at it whose choices are the unit table's lengths, smallest
    first (geometry.md § 3: "Its `unit` is the unit of every number the script writes, and of every
    length handed to it"; core.md § 10: "Where several would do, they are `choices`")."""
    units = catalogue.units(kit.ctx())
    lengths = units.of(LENGTH)
    kit.rewrite(slab / COMPONENT, 'unit = "m"', 'unit = "V"')
    ((code, file, key, right, choices),) = checked(slab)
    assert (code, file, key, right) == ("not-a-length-unit", COMPONENT, "frame.unit", None)
    assert sorted(choices) == sorted(f'"{u}"' for u in lengths)
    sizes = [units.unit(c.strip('"')).value for c in choices]
    assert sizes == sorted(sizes) and choices.index('"nm"') < choices.index('"m"') < choices.index('"km"')
    kit.rewrite(slab / COMPONENT, 'unit = "V"', 'unit = "2 nm"')
    assert [f[:3] for f in checked(slab)] == [("not-a-length-unit", COMPONENT, "frame.unit")]


def test_an_axisymmetric_physics_needs_its_components_axis_and_only_a_2d_frame_has_one(slab):
    """Fails if a study pairing a physics whose 2-D meaning is axisymmetric with a component whose
    frame states no axis of revolution is not a finding at that frame's key, the axes its choices;
    if one that states it is; or if an axis of revolution in a 3-D frame is not a finding
    (geometry.md § 3: "A study that pairs such a physics with a frame that states no symmetry is a
    finding at the frame's `symmetry`"; "An axis in a frame that is not 2-D is a finding")."""
    kit.rewrite(slab / "physics/electrostatics.toml", '2 = "per unit depth"', '2 = "axisymmetric"')
    assert checked(slab) == [("no-axis", COMPONENT, "frame.symmetry.axis", None, ('"x"', '"y"'))]
    kit.rewrite(slab / COMPONENT, 'unit = "m"\n', 'unit = "m"\n\n[frame.symmetry]\naxis = "y"\n')
    assert checked(slab) == []
    kit.rewrite(slab / COMPONENT, "dimension = 2", "dimension = 3")
    assert ("symmetry-not-2d", COMPONENT, "frame.symmetry", None, ()) in checked(slab)


@pytest.mark.parametrize("frame, dimension, held", [
    ("2", "3", False), ("2", "-1", False), ("2", "3", True), ("2", "-1", True), ("3", "-1", False), ("3", "-1", True),
], ids=["above a 2-D frame", "below a 2-D frame", "above a 2-D frame, held", "below a 2-D frame, held",
        "below a 3-D frame", "below a 3-D frame, held"])
def test_a_group_of_a_dimension_its_frame_lacks_is_a_finding(slab, frame, dimension, held):
    """Fails if a group promising a dimension below 0 or above its frame's is not a finding naming
    the dimensions that would do, 0 to the frame's; if a group of any dimension the frame has — a
    point among them — is a finding; or if `project check`, the component paired by a study and a
    condition standing on that group, stops rather than giving its findings: the study's pairing
    reads no level of such a group, and the component's own finding names it (geometry.md § 3: "A
    dimension below 0 or above the frame's is a finding at the group, `impossible-dimension`";
    models.md § 11.1: "a finding on it, and every other part is still read")."""
    kit.rewrite(slab / COMPONENT, "dimension = 2", f"dimension = {frame}")
    kit.rewrite(slab / COMPONENT, "sides = 1\n", "sides = 1\ncorner = 0\n")
    assert checked(slab) == []
    kit.rewrite(slab / COMPONENT, "corner = 0\n", f"corner = 0\ntip = {dimension}\n")
    if held:
        kit.rewrite(slab / "physics/electrostatics.toml", "[conditions.sides]",
                    '[conditions.tip]\nkind = "potential"\nvalue = {value = 0, unit = "V"}\n\n[conditions.sides]')
    assert checked(slab) == [("impossible-dimension", COMPONENT, "groups.tip", None,
                              tuple(str(d) for d in range(int(frame) + 1)))]


DEF = ('[definitions.bias]', '[definitions.broken]\ntype = "float"\nvalue = 1\nunit = "furlong"\n\n[definitions.bias]')


def test_each_definition_the_script_reads_is_the_projects_and_what_the_contract_declares(slab):
    """Fails if a definition the script reads that the project does not define is not a finding
    naming the project's definitions, or one that is not what the contract declares it to be is not
    a finding whose right value is what it is; or if one whose own unit does not read, or any while
    the project file does not load, is a finding on the component (geometry.md § 3: "every declared
    definition exists in the project and is what it is declared to be"; models.md § 3)."""
    kit.rewrite(slab / "project.toml", *DEF)
    kit.rewrite(slab / COMPONENT, 'height = "length"\n',
                'height = "angle"\ngap = "length"\nbias = "number"\nbroken = "length"\n')
    assert checked(slab) == [
        ("wrong-dimension", COMPONENT, "inputs.definitions.height", '"length"', ()),
        ("no-such-definition", COMPONENT, "inputs.definitions.gap", None,
         ('"bias"', '"height"', '"length"', '"interface"', '"broken"')),          # the nearest `gap` first
        ("wrong-dimension", COMPONENT, "inputs.definitions.bias", None, ())]
    kit.rewrite(slab / "project.toml", "[definitions]\n", "[definitions\n")
    assert checked(slab) == []


def test_a_declared_file_whose_digest_differs_is_a_finding_whose_right_value_is_its_digest(slab):
    """Fails if a file the script reads whose SHA-256 is not the one its contract declares is not a
    finding whose right value is the digest it has now, or one whose digest matches is, or one
    not there is besides the door's finding (geometry.md § 3: "A file whose digest differs is a
    finding, and its right value is the digest the file has now")."""
    folder = slab / "components/slab"
    (folder / "data").mkdir()
    (folder / "profile.csv").write_text("x,y\n0,1\n")
    (folder / "data/same.csv").write_text("x\n")
    same = hashlib.sha256(b"x\n").hexdigest()
    kit.rewrite(slab / COMPONENT, "# [inputs.files]\n", f'[inputs.files]\n"profile.csv" = "{same}"\n"data/same.csv" = '
                                                f'"{same}"\n"gone.csv" = "{same}"\n')
    digest = hashlib.sha256(b"x,y\n0,1\n").hexdigest()
    assert checked(slab) == [("missing-file", COMPONENT, 'inputs.files."gone.csv"', None, ()),
                             ("digest-differs", COMPONENT, 'inputs.files."profile.csv"', f'"{digest}"', ())]


# ------------------------------------------------------------------ the assignment

def test_a_material_fills_any_group_the_component_promises(slab):
    """Fails if a material assigned to a group the component promises — a face among them — is a
    finding, or one assigned to a group it does not promise is not a finding on the component at
    that group, every group it promises its choices (materials.md § 5: "A material fills any group
    the component promises")."""
    kit.rewrite(slab / COMPONENT, "[assign.high]", '[assign.middle]\nmaterial = "dielectric_1"\n\n[assign.void]\n'
                                           'material = "dielectric_1"\n\n[assign.high]')
    assert checked(slab) == [("not-promised", COMPONENT, "assign.void", None,
                              ('"sides"', '"middle"', '"low"', '"high"', '"right"', '"left"'))]   # nearest `void` first


def library_names(slab: Path) -> tuple[str, ...]:
    """The materials the global library at the project's root holds, as an assignment names each
    explicitly: `GLOBAL/<name>` (materials.md § 4)."""
    return tuple(f'"GLOBAL/{p.parent.relative_to(slab.parent / "materials").as_posix()}"'
                 for p in sorted((slab.parent / "materials").rglob("material.toml")))


def on_component(slab: Path) -> list[tuple]:
    """Every finding `project check` makes on the component: its severity, code, key, right value
    and choices, and the operations its next steps run."""
    found = kit.run("project.check", project=slab.name).issues
    return [(i.severity, i.code, i.key, i.right, i.choices, [a.call.operation for a in i.next])
            for i in found if i.file == COMPONENT]


def test_a_material_in_neither_place_is_an_error_whose_choices_are_the_materials_each_holds(slab):
    """Fails if a `GLOBAL/` material the global library lacks, or a name neither the project nor
    the library holds — close to none of theirs — is other than an error `no-such-material` at the
    assignment's `material` key, its choices the materials each holds, the library's as
    `GLOBAL/<name>`; or if, where the projects root has no library yet, the finding does not offer
    the `project new` that makes it, or offers it where the library is there (materials.md § 4: "A
    name found in neither place is a finding of `project check` on the assignment's `material` key,
    `no-such-material`"; "With none close, its choices are the materials each place holds"; "Where
    the root has no library yet, the finding says so, and says that the next `project new` or
    `project demos` makes it")."""
    kit.rewrite(slab / COMPONENT, 'material = "dielectric_1"', 'material = "GLOBAL/metals/gold"')
    kit.rewrite(slab / COMPONENT, 'material = "dielectric_2"', 'material = "gold"')
    choices = ('"dielectric_1"', '"dielectric_2"', *library_names(slab))
    assert on_component(slab) == [("error", "no-such-material", "assign.low.material", None, choices, []),
                                  ("error", "no-such-material", "assign.high.material", None, choices, [])]
    shutil.rmtree(slab.parent / "materials")
    own = ('"dielectric_1"', '"dielectric_2"')
    assert on_component(slab) == [
        ("error", "no-such-material", "assign.low.material", None, own, ["project.new"]),
        ("error", "no-such-material", "assign.high.material", None, own, ["project.new"])]


@pytest.mark.parametrize("name, meant", [("GLOBAL/../gold", '"GLOBAL/gold"'), ("Global/vacuum", '"GLOBAL/vacuum"'),
                                         ("Dielectric 2", '"dielectric_2"'), ("metals//2gold", None)],
                         ids=["a step leaving the folder", "the prefix in other letters", "capitals and a space",
                              "an empty step and a digit first"])
def test_a_material_name_the_name_rule_refuses_is_an_error_whose_right_value_is_the_name_it_meant(slab, name, meant):
    """Fails if a material's name that breaks the name rule makes the component not load — so
    nothing else of it is checked — or is other than one error `bad-name` at the assignment's
    `material`, its right value the name it most likely meant, by the rule, where there is one
    (materials.md § 4: "A name the name rule refuses, such as `Global/gold`, is `bad-name` at the same
    key. It says what in the name breaks the rule. Its right value is the name the person most likely
    meant"; projects.md § 3) — its sentence ending with that name as its "did you mean" (core.md § 12)."""
    kit.rewrite(slab / COMPONENT, 'material = "dielectric_2"', f'material = "{name}"')
    assert on_component(slab) == [("error", "bad-name", "assign.high.material", meant, (), [])]
    (said,) = [i for i in kit.run("project.check", project=slab.name).issues if i.code == "bad-name"]
    assert kit.apart(said.sentence, "meant") == ([meant.strip('"')] if meant else [])


def test_a_material_name_close_to_one_either_place_holds_is_an_error_whose_right_value_is_it(slab):
    """Fails if a material name in neither place, close to one the project or the global library
    holds by its whole name or its last step — a misspelling, or a group left out, most likely —
    is not an error at the assignment's `material` whose right value is the one meant, written as
    the assignment would write it, the library's as `GLOBAL/<name>`; or if one close to none has a
    right value rather than the materials each place holds as its choices (materials.md § 4: "Its
    right value is "did you mean" the closest name, by its whole name or its last step, in either
    place, written as the choice would be"; core.md § 10)."""
    (slab.parent / "materials" / "metals" / "gold").mkdir(parents=True)
    shutil.copy(slab.parent / "materials" / "vacuum" / "material.toml", slab.parent / "materials/metals/gold")
    for written, meant in [("dielectrc_2", '"dielectric_2"'), ("GLOBAL/vacum", '"GLOBAL/vacuum"'),
                           ("gold", '"GLOBAL/metals/gold"'), ("GLOBAL/gold", '"GLOBAL/metals/gold"'),
                           ("metal/gold", '"GLOBAL/metals/gold"')]:
        kit.rewrite(slab / COMPONENT, 'material = "dielectric_2"', f'material = "{written}"')
        assert on_component(slab) == [("error", "no-such-material", "assign.high.material", meant, (), [])], written
        kit.rewrite(slab / COMPONENT, f'material = "{written}"', 'material = "dielectric_2"')
    kit.rewrite(slab / COMPONENT, 'material = "dielectric_2"', 'material = "copper"')
    assert on_component(slab) == [("error", "no-such-material", "assign.high.material", None,
                                   ('"dielectric_1"', '"dielectric_2"', *library_names(slab)), [])]


def test_a_property_holding_several_datasets_names_the_one_used_and_each_name_is_held(slab):
    """Fails if a property of the assigned material holding several datasets, none named, is not a
    finding naming its datasets; or if a named property or dataset the material does not hold is
    not a finding naming what it holds; or a dataset named and held is (materials.md § 5: "A
    property with several datasets names one … There is no default dataset")."""
    (slab / LOW).write_text((slab / LOW).read_text() + '\n[properties.relative_permittivity.other]\n'
                                   'value = 2\nconvention = "real"\nsource = "s"\nrange = "all"\n')
    assert checked(slab) == [("dataset-unchosen", COMPONENT, "assign.low.datasets.relative_permittivity",
                                      None, ('"demo_value"', '"other"'))]
    kit.rewrite(slab / COMPONENT, '# datasets = { relative_permittivity = "demo_value" }\n\n[assign.high]',
         'datasets = { relative_permittivity = "missing", conductivity = "x" }\n\n[assign.high]')
    assert checked(slab) == [
        ("no-such-dataset", COMPONENT, "assign.low.datasets.relative_permittivity", None,
                 ('"demo_value"', '"other"')),
        ("no-such-property", COMPONENT, "assign.low.datasets.conductivity", None, ('"relative_permittivity"',))]
    kit.rewrite(slab / COMPONENT, '"missing", conductivity = "x"', '"other"')
    assert checked(slab) == []
    (slab / LOW).write_text("schema = \n")              # its own finding says why; nothing to name
    assert checked(slab) == [("unloadable", LOW, None, None, ())]


# ------------------------------------------------------------------ the mesh recipe

def test_a_recipes_values_are_each_what_it_is_its_own_numbers_or_definitions(slab):
    """Fails if a recipe's size, or a size on a group, that is no length — a plain number among
    them, offered as the length it would be — a growth that is no plain number, or a value that
    does not read is not a finding at its key; if a definition's name of the right dimension is,
    or one whose own finding says it does not resolve; if sizes without a growth, a growth not above
    0, or a size or a size on a group not above 0 are not — each would fail only once the mesh step
    runs (geometry.md § 6: "Every rule a recipe's values follow is the recipe's check's … `project
    check` finds a broken rule at the key"; core.md § 11; projects.md § 6: "A value using a
    definition that does not resolve gets no finding here, because that definition's own finding
    says why")."""
    kit.rewrite(slab / "project.toml", *DEF)
    (slab / MESH).write_text('schema = 3\nsize = "length"\norder = 2\n'
                             '[sizes]\nmiddle = 0.05\nleft = {value = 0.05, unit = "furlong"}\n'
                             'right = "broken"\nsides = "interface"\n')
    assert checked(slab) == [
        ("wrong-dimension", MESH, "sizes.middle", '{value = 0.05, unit = "m"}', ()),
        ("bad-quantity", MESH, "sizes.left", None, ()),
        ("growth-required", MESH, "growth", None, ())]
    (slab / MESH).write_text('schema = 3\nsize = {value = 2, unit = "V"}\norder = 1\ngrowth = {value = 1, unit = "m"}\n'
                             '[sizes]\nmiddle = {value = 0.05, unit = "m"}\n')
    assert checked(slab) == [("wrong-dimension", MESH, "size", None, ()),
                             ("wrong-dimension", MESH, "growth", None, ())]
    (slab / MESH).write_text('schema = 3\nsize = {value = 0.1, unit = "m"}\norder = 1\ngrowth = 0\n'
                             '[sizes]\nmiddle = {value = 0.05, unit = "m"}\n')
    assert checked(slab) == [("out-of-range", MESH, "growth", None, ())]
    (slab / MESH).write_text('schema = 3\nsize = {value = 0, unit = "m"}\norder = 1\ngrowth = 0.5\n'
                             '[sizes]\nleft = {value = -0.02, unit = "m"}\nright = {value = 0.02, unit = "m"}\n')
    assert checked(slab) == [("out-of-range", MESH, "size", None, ()),
                             ("out-of-range", MESH, "sizes.left", None, ())]


# ------------------------------------------------------------------ the stages' documents and the mesh's check

RECIPE = {"dimension": 2, "groups": {"domain": 2, "left": 1}, "size": 0.1, "order": 1, "growth": None, "sizes": {}}


@pytest.mark.parametrize("document, where", [
    ({k: v for k, v in RECIPE.items() if k != "sizes"}, ["recipe", "sizes"]),
    (RECIPE | {"mesher": "gmsh"}, ["recipe", "mesher"]),
    (RECIPE | {"size": "0.1 m"}, ["recipe.size"]),
    (RECIPE | {"growth": float("nan")}, ["recipe.growth"]),
], ids=["a key missing", "a key of no shape", "a value of another kind", "no number"])
def test_a_stage_document_not_of_its_shape_is_refused_naming_where(document, where):
    """Fails if a stage's document — here the mesh stage's recipe — that lacks a key, holds one its
    shape has not, a value of another kind or a number that is no finite number is built or read as
    if it were whole, or the refusal does not say where; or one stating another schema is read, or
    refused without naming the schema it states and the one read (models.md § 9.1: "Every document
    crossing the boundary is defined once, in the standard library only, with a `schema` number";
    "every stage program's documents: in `femkit/engines/stages/documents.py`. That module builds and
    checks each")."""
    from femkit.core.sentence import Piece
    from femkit.engines.stages import documents
    with pytest.raises(documents.Malformed) as caught:
        documents.make("recipe", **document)
    assert [p.text for p in caught.value.sentence.values["wrong"] if p.apart][:len(where)] == where
    with pytest.raises(documents.Malformed) as caught:
        documents.check("recipe", {"schema": 1, **RECIPE})
    said = caught.value.sentence.values
    assert [said[k] for k in ("stated", "current")] == [(Piece("1", True),), (Piece("2", True),)]
    assert documents.make("recipe", **RECIPE) == {"schema": 2, **RECIPE}


# The region map of a mesh holding every promised group — femkit's own document, as a mesher
# writes it.
REGIONS = {"groups": {
    "domain": {"dimension": 2, "elements": 32}, "left": {"dimension": 1, "elements": 4}}}


def mesh_check(work: Path, regions: dict, recipe: dict = RECIPE, report: dict | None = None):
    """The mesh stage's check run in ``work`` on ``regions`` — and on ``report``, the report of the
    engine's mesh, where its mesher makes that mesh — as a run holds it, started from femkit's zip,
    on the python running the tests, since it imports the standard library alone (framework.md § 1):
    its result, its verdict and its outputs' record."""
    import json
    import subprocess
    import sys
    from femkit.engines.stages import documents
    program = kit.staged("stages/check_mesh.py", work)                # as prep writes femkit's zip
    (work / "recipe.json").write_text(json.dumps(documents.make("recipe", **recipe)))
    (work / "regions.json").write_text(json.dumps({"schema": 2, **regions}))
    (work / "mesh.msh").write_bytes(b"the mesher's mesh, which the check records and never reads\n")
    if report is not None:
        (work / "report.json").write_text(json.dumps(documents.make("report", **report)))
    result = subprocess.run([sys.executable, *program, "recipe.json", "regions.json", "checked.json",
                             "outputs.json", "mesh.msh", *(["report.json"] if report is not None else [])],
                            cwd=work, capture_output=True, text=True)
    outputs = work / "outputs.json"
    return result, read_json(work / "checked.json"), read_json(outputs) if outputs.exists() else None


def test_the_mesh_check_passes_a_mesh_holding_every_promised_group_and_records_its_outputs(tmp_path):
    """Fails if the one check of every mesher's mesh refuses a region map holding every promised
    group at its dimension with elements; or passes without its verdict, `passed`, and the SHA-256 of the region map and the mesh, by their
    paths as given — what a later stage's launch checks what it shares against (geometry.md § 5;
    jobs.md § 2)."""
    result, verdict, outputs = mesh_check(tmp_path, REGIONS)
    assert result.returncode == 0, result.stderr
    assert verdict == {"schema": 3, "passed": True, "reason": None, "warnings": []}
    assert outputs == {"schema": 1, "files": {f: hashlib.sha256((tmp_path / f).read_bytes()).hexdigest()
                                              for f in ("regions.json", "mesh.msh")}}


@pytest.mark.parametrize("change, named", [
    ({"left": None}, {"group": "left"}),
    ({"left": REGIONS["groups"]["left"] | {"dimension": 0}}, {"group": "left", "dimension": "0", "promised": "1"}),
    ({"left": REGIONS["groups"]["left"] | {"elements": 0}}, {"group": "left"}),
], ids=["a group missing", "a group at another dimension", "a group holding nothing"])
def test_the_mesh_check_refuses_a_mesh_missing_a_promised_group_naming_it(tmp_path, change, named):
    """Fails if the one check of every mesher's mesh passes a region map missing a promised group,
    or holding it at another dimension or empty; or fails without naming the group in its verdict
    and its last line, or records outputs (geometry.md § 5; jobs.md § 2: "passed, or failed with
    its reason")."""
    groups = {n: g for n, g in (REGIONS["groups"] | change).items() if g is not None}
    result, verdict, outputs = mesh_check(tmp_path, REGIONS | {"groups": groups})
    reason = verdict["reason"]
    assert result.returncode == 1 and result.stderr.splitlines()[-1] == str(Sentence.of(reason))
    assert {k: reason["values"][k] for k in named} == {k: [{"text": v, "apart": True}] for k, v in named.items()}
    assert (verdict["schema"], verdict["passed"], verdict["warnings"], outputs) == (3, False, [], None)


# The report of a mesh Netgen made for NGSolve, each group's region its own name, as Netgen's mesher
# writes it with its region map (geometry.md § 8).
REPORT = {"groups": {"domain": {"regions": ["domain"], "elements": 32}, "left": {"regions": ["left"], "elements": 4}}}


@pytest.mark.parametrize("change", [{"left": None}, {"left": {"regions": [], "elements": 0}}],
                         ids=["a group missing", "a group holding nothing"])
def test_the_mesh_check_holds_the_report_of_a_mesher_that_makes_the_engines_mesh(tmp_path, change):
    """Fails if the mesh check, handed the report of a mesher that makes the engine's mesh, passes
    a report missing a promised group, or holding no element of it, though the region map holds
    every one; or fails without naming the group; or passes a whole report without recording it
    beside the region map and the mesh (geometry.md § 5: "Where its stage makes the engine's mesh
    and writes its report, the check holds the report to the handed groups by the one rule"; § 8:
    "A mesher hands every promised group, so its report gives each")."""
    whole, lacking = tmp_path / "whole", tmp_path / "lacking"
    whole.mkdir(), lacking.mkdir()
    result, verdict, outputs = mesh_check(whole, REGIONS, report=REPORT)
    assert result.returncode == 0, result.stderr
    assert set(outputs["files"]) == {"regions.json", "mesh.msh", "report.json"}
    groups = {n: g for n, g in (REPORT["groups"] | change).items() if g is not None}
    result, verdict, outputs = mesh_check(lacking, REGIONS, report={"groups": groups})
    reason = verdict["reason"]
    assert result.returncode == 1 and result.stderr.splitlines()[-1] == str(Sentence.of(reason))
    assert reason["values"]["group"] == [{"text": "left", "apart": True}] and outputs is None


# ------------------------------------------------------------------ a built geometry's groups, carried onto Netgen's shapes

# The Laplace square's pieces as its geometry check gives them (side 1, in metres): the body and its
# four sides, each with Gmsh's centre and measure.
SQUARE = {"domain": {"dimension": 2, "pieces": [{"dimension": 2, "tag": 1, "centre": [0.5, 0.5, 0.0], "measure": 1.0}]},
          "left": {"dimension": 1, "pieces": [{"dimension": 1, "tag": 4, "centre": [0.0, 0.5, 0.0], "measure": 1.0}]},
          "sides": {"dimension": 1, "pieces": [{"dimension": 1, "tag": 1, "centre": [0.5, 0.0, 0.0], "measure": 1.0},
                                               {"dimension": 1, "tag": 3, "centre": [0.5, 1.0, 0.0], "measure": 1.0}]}}
# Netgen's distinct shapes of the square, in an order of its own: its face, then its edges.
NETGEN = {2: [((0.5, 0.5, 0.0), 1.0)],
          1: [((0.5, 1.0, 0.0), 1.0), ((0.0, 0.5, 0.0), 1.0), ((1.0, 0.5, 0.0), 1.0), ((0.5, 0.0, 0.0), 1.0)]}


def test_each_piece_is_carried_onto_the_one_shape_of_its_centre_and_measure_and_none_else():
    """Fails if a group's piece is carried by its order rather than by its centre and measure; or
    carried where it is the same as none of Netgen's shapes, or as more than one, rather than
    refused naming it with its values; or a shape within the tolerance at the geometry's extent is
    not the same, or one beyond it is (geometry.md § 8: "Each group is carried onto Netgen's shapes
    from `groups.json` by its pieces' centre and measure, never by their order"; "A piece that
    matches none, or more than one, is refused, naming it")."""
    from femkit.engines.stages import carry
    extent = 2 ** 0.5
    names, problems = carry.carried(SQUARE, NETGEN, 1e-9, extent)
    assert problems == [] and names == {(2, 0): ["domain"], (1, 1): ["left"], (1, 3): ["sides"], (1, 0): ["sides"]}
    near = {**NETGEN, 1: [((0.5, 1.0, 0.0), 1.0), ((0.0, 0.5 + 0.9e-9 * extent, 0.0), 1.0)]}
    assert carry.carried({"left": SQUARE["left"]}, near, 1e-9, extent) == ({(1, 1): ["left"]}, [])
    far = {**NETGEN, 1: [((0.0, 0.5 + 1.1e-9 * extent, 0.0), 1.0), ((0.0, 0.5, 0.0), 1.0 + 1.1e-9 * extent)]}
    twice = {**NETGEN, 1: NETGEN[1] + [((0.0, 0.5, 0.0), 1.0)]}
    for shapes, how in ((far, "none"), (twice, "2")):
        names, problems = carry.carried({"left": SQUARE["left"]}, shapes, 1e-9, extent)
        assert names == {} and [{k: "".join(p.text for p in v) for k, v in said.values.items()} for said in problems] \
            == [{"group": "left", "dimension": "1", "tag": "4", "centre": "(0, 0.5, 0)", "measure": "1",
                 "count": how}], problems


# ------------------------------------------------------------------ the material

def test_a_materials_properties_are_the_lists_each_value_a_quantity_naming_no_parameter(slab):
    """Fails if a property the property list does not name is not a finding naming the list's; if
    a dataset's value outside its property's dimension, one that does not read, one naming a
    definition — a material cites nothing — or a range whose unit does not read is not a finding
    at it; or if a range of other than two bounds under one unit passes, or its finding is at
    another key than the range's (materials.md § 1: "only the property list names a material
    property"; § 3; § 4: "every value's unit, read by the one unit grammar"; projects.md § 3;
    core.md §§ 2, 11)."""
    kit.rewrite(slab / LOW, "value = 1", 'value = {value = 1, unit = "m"}')
    (slab / LOW).write_text((slab / LOW).read_text() + '\n[properties.conductivity.mine]\n'
                            'value = 1\nconvention = "real"\nsource = "s"\nrange = "all"\n')
    kit.rewrite(slab / HIGH, "value = 4", 'value = {value = 4, unit = "furlong"}')
    assert checked(slab) == [
        ("wrong-dimension", LOW, "properties.relative_permittivity.demo_value.value", None, ()),
        ("no-such-property", LOW, "properties.conductivity", None, ('"relative_permittivity"', '"refractive_index"')),
        ("bad-quantity", HIGH, "properties.relative_permittivity.demo_value.value", None, ())]
    kit.rewrite(slab / HIGH, 'value = {value = 4, unit = "furlong"}', 'value = "length"')
    kit.rewrite(slab / HIGH, 'range = "all"', 'range = {value = [400, 800], unit = "furlong"}')
    assert [f for f in checked(slab) if f[1] == HIGH] == [
        ("bad-quantity", HIGH, "properties.relative_permittivity.demo_value.value", None, ()),
        ("bad-quantity", HIGH, "properties.relative_permittivity.demo_value.range", None, ())]
    kit.rewrite(slab / HIGH, 'range = {value = [400, 800], unit = "furlong"}', 'range = {value = [400], unit = "nm"}')
    assert [f[:3] for f in checked(slab) if f[1] == HIGH] == [
        ("bad-quantity", HIGH, "properties.relative_permittivity.demo_value.value"),
        ("bad-quantity", HIGH, "properties.relative_permittivity.demo_value.range")]


def test_a_dataset_missing_a_stated_field_is_a_finding_at_that_fields_key(slab):
    """Fails if a dataset that does not state its convention, its source or its range is not a
    finding at each missing key (materials.md § 3: "These are `stated` fields: a dataset being
    written may lack them, a finding of `project check`")."""
    for line in ('convention = "real"\n', 'range = "all"\n'):
        kit.rewrite(slab / HIGH, line, "")
    kit.rewrite(slab / HIGH, 'source = "the layered capacitor', '# source = "the layered capacitor')
    assert checked(slab) == [
        *[("not-stated", HIGH, f"properties.relative_permittivity.demo_value.{key}", None, ())
          for key in ("convention", "source", "range")]]
