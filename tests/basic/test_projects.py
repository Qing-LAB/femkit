"""The projects framework (projects.md): a project's parts opened each on its own, the files no
part kind declares, the citations between parts, the layout as data, and a project carried to
another root — proven on a layout and toy schemas of the tests' own, since the framework names no
part kind."""

from __future__ import annotations

import copy
import hashlib
import shutil
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import Field, ValidationInfo, field_validator

from tests import kit
from tests.kit import laplace  # noqa: F401 -- a fixture
from femkit.core.errors import UsageError
from femkit.core.persist import write_toml
from femkit.core.schema import LENGTH, DefinitionError, Measured, Model, as_quantity
from femkit.projects import addresses, door, layout, location
from femkit.projects.addresses import Address
from femkit.projects.door import Opened
from femkit.projects.layout import Layout
from femkit.projects.project import Project


# ------------------------------------------------------------------ the tests' own layout

class ToyProject(Model):
    """The project file: names its components and studies (projects.md § 3), and holds parameters."""

    description: str = ""
    components: list[str] = Field(default_factory=list, json_schema_extra={"ref": "component"})
    studies: list[str] = Field(default_factory=list, json_schema_extra={"ref": "study"})
    parameters: dict[str, str] = Field(default_factory=dict)


class ToyComponent(Model):
    """A component, a folder holding its own file: the groups it promises, and the files beside it
    it reads — a table keyed by each file's path, and one file named as a value."""

    groups: list[str] = Field(default_factory=list)
    inputs: dict[str, str] = Field(default_factory=dict, json_schema_extra={"ref": {"key": "file"}})
    profile: str | None = Field(default=None, json_schema_extra={"ref": "file"})


class ToyMaterial(Model):
    """A material, a folder holding its own file, of the kind the root holds a library of."""

    display: str = ""


class ToyPhysics(Model):
    """A physics, one file: on named groups, with a number and a length."""

    groups: list[str] = Field(default_factory=list)
    order: int = 1
    scale: int | Decimal = 1
    size: Measured | None = as_quantity("its size", "length", default=None)

    @field_validator("size")
    @classmethod
    def _a_length(cls, value: Measured | None, info: ValidationInfo) -> Measured | None:
        """Read by the unit table its loader hands it (core.md § 2: outside facts in `context`)."""
        if value is not None and info.context["units"].measure(value).dimension != LENGTH:
            raise ValueError(f"{value!r} is no length")
        return value


class ToyStudy(Model):
    """A study, one file: pairs one component with one physics."""

    component: str = Field(json_schema_extra={"ref": "component"})
    physics: str = Field(json_schema_extra={"ref": "physics"})
    weights: dict[str, float] = Field(default_factory=dict, json_schema_extra={"ref": {"key": "physics"}})


SCHEMAS = {"tests.project": ToyProject, "tests.component": ToyComponent, "tests.physics": ToyPhysics,
           "tests.study": ToyStudy, "tests.material": ToyMaterial}

# Every shape a part kind has (projects.md § 4): the one `single` file, `folder` parts — one holding
# a file by a fixed name, one of a kind with a library — two `file` kinds; folders that hold no
# part — a run's, femkit's, and the person's own; and an object type.
LAYOUT = {
    "sections": ["Definitions", "Component", "Physics", "Study"],
    "kinds": {
        "project": {"shape": "single", "schema": "tests.project", "rank": 0, "section": "Definitions"},
        "material": {"folder": "materials", "shape": "folder", "file": "material.toml", "schema": "tests.material",
                     "rank": 1, "section": "Definitions", "library": True},
        "component": {"folder": "components", "shape": "folder", "file": "component.toml", "files": ["geometry.py"],
                      "schema": "tests.component", "rank": 1, "section": "Component"},
        "physics": {"folder": "physics", "shape": "file", "schema": "tests.physics", "rank": 2, "section": "Physics"},
        "study": {"folder": "studies", "shape": "file", "schema": "tests.study", "rank": 3, "section": "Study"},
    },
    "folders": {
        "runs": {"writer": "run", "moves": "yes",
                 "holds": {"stage": "{study}/{machine}/{kind}/{id}", "job": "{study}/{machine}/jobs/{name}"}},
        "cases": {"writer": "femkit", "moves": "yes", "holds": {"case": "{study}/{id}/case.json"}},
        "computed": {"writer": "femkit", "moves": "yes", "holds": {"definitions": "{study}/definitions.nc",
                                                                     "held_back": "{study}/held_back.json"}},
        ".femkit": {"writer": "femkit", "moves": "local", "holds": {"stubs": "python/project"}},
        "custom": {"writer": "person", "moves": "yes"},
        "replaced": {"writer": "femkit", "moves": "yes", "holds": {"moment": "{moment}"}},
    },
    "trash": ".trash",
    "demos": "demos",
    "writers": {"person": "you write", "femkit": "femkit writes", "run": "a run writes"},
    "objects": {
        "parameter": {"part": "project", "table": "parameters", "named": True},
    },
    "editor_files": ["*~", ".*.swp", "#*#", ".#*"],
}


def write_layout(definitions: Path, data: dict) -> None:
    folder = definitions / "project"
    folder.mkdir(exist_ok=True)
    write_toml(folder / "layout.toml", data)


@pytest.fixture
def toy_layout(definitions) -> Layout:
    """The tests' layout in the test's own definitions, its schemas registered as a package
    registers its own, and taken back after."""
    with kit.own_parts(SCHEMAS):
        write_layout(definitions, LAYOUT)
        yield layout.load(kit.ctx().definitions)


# ------------------------------------------------------------------ a small project

PROJECT = """\
# The demo project: one component, two studies.
description = "a bowtie, swept"
components = ["bowtie"]  # every component a study may pair
studies = ["baseline", "sweeps/gap_sweep"]  # the studies cases are made from
"""
COMPONENT = '# The sharp-tipped bowtie.\ngroups = ["gap", "arms"]\n'
OPTICS = '# Optics on the gap.\ngroups = ["gap"]\norder = 1\n'
HEAT = 'groups = ["arms"]\norder = 2\n'
BASELINE = '# The baseline study.\ncomponent = "bowtie"  # the sharp one\nphysics = "heat"\n'
GAP_SWEEP = '# Sweep the gap.\ncomponent = "bowtie"  # the sharp one\nphysics = "optics"  # optics alone\n'

FILES = {
    "project.toml": PROJECT,
    "components/bowtie/component.toml": COMPONENT,
    "components/bowtie/geometry.py": "import gmsh\n",
    "physics/optics.toml": OPTICS,
    "physics/heat.toml": HEAT,
    "studies/baseline.toml": BASELINE,
    "studies/sweeps/gap_sweep.toml": GAP_SWEEP,
}
PARTS = {"project", "component:bowtie", "physics:optics", "physics:heat", "study:baseline", "study:sweeps/gap_sweep"}


def make_project(root: Path, name: str = "demo") -> Project:
    """The small project, written by hand under ``root``."""
    project = Project(root, name)
    for relative, text in FILES.items():
        path = project.folder / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return project


@pytest.fixture
def demo(tmp_path, toy_layout) -> Project:
    """The small project under a projects root in the test's own folder, the root set."""
    root = tmp_path / "projects"
    root.mkdir()
    project = make_project(root)
    kit.set_root(root)
    return project


def findings(opened: Opened) -> list[tuple[str, str, str]]:
    return sorted((i.code, i.subject, i.severity) for i in opened.issues)


# ------------------------------------------------------------------ (a) each part on its own

@pytest.mark.parametrize("broken, address, key, written", [
    ("physics/heat.toml", "physics:heat", "order", b'groups = ["arms"]\norder = "high"\n'),
    ("physics/heat.toml", "physics:heat", None, b'groups = ["arms"\n'),
    ("project.toml", "project", "components", b'description = "a bowtie, swept"\ncomponents = "bowtie"\n'),
    ("physics/heat.toml", "physics:heat", None, b"# caf\xe9\norder = 2\n"),
    ("physics/optics.toml", "physics:optics", None, None),
], ids=["a physics its schema refuses", "a physics that is no TOML", "the project file", "bytes that are no text",
        "a file that cannot be opened"])
def test_a_part_broken_by_hand_is_a_finding_and_every_other_part_opens(demo, toy_layout, broken, address, key,
                                                                         written):
    """Fails if a part that does not load — its schema refuses it, it is no TOML, its bytes are no
    text, or it cannot be opened — stops the project opening, hides another part, or is not an
    `unloadable` finding on that part's address naming its file and the key at fault (projects.md
    § 6: "each on its own. A part that does not load is a finding on that part: its file, its key
    path and its reason. Every other part is still read"; a project file that does not load leaves
    the components and studies listed from their folders; core.md § 10: a finding names its file
    and key)."""
    path = demo.folder / broken
    if written is None:
        path.chmod(0)
    else:
        path.write_bytes(written)
    try:
        opened = door.open_project(demo, kit.ctx(), toy_layout)
    finally:
        path.chmod(0o644)
    assert findings(opened) == [("unloadable", address, "error")]
    assert [(i.file, i.key) for i in opened.issues] == [(broken, key)]
    assert set(opened.parts) == PARTS
    part = opened.part(toy_layout.address(address))
    assert part.file == broken and part.data is None
    assert all(p.data is not None for a, p in opened.parts.items() if a != address)
    assert written is None or path.read_bytes() == written          # read, never changed


# ------------------------------------------------------------------ (e) a project moves whole

def test_a_project_zipped_and_unpacked_under_another_root_opens_as_before(tmp_path, demo, toy_layout):
    """Fails if a project carried to another projects root as a zip opens otherwise than it did:
    another part, file, value, finding, listing, text or hash — so a path held absolute, or a part
    read from the old place (projects.md § 1: "Every path inside it is relative. So a project can be
    zipped, unpacked under another projects root, and still work")."""
    (demo.folder / "physics" / "heat.toml").write_text('order = "high"\n')    # a finding goes along too
    (demo.folder / ".femkit").mkdir()
    (demo.folder / ".femkit" / "view.json").write_text("{}")               # carried along, harmlessly
    before = door.open_project(demo, kit.ctx(), toy_layout)
    listed = door.listing(demo, toy_layout)
    texts = {a: door.text(before, p.address) for a, p in before.parts.items()}

    archive = shutil.make_archive(str(tmp_path / "carried"), "zip", root_dir=demo.root, base_dir=demo.name)
    shutil.rmtree(demo.folder)                                             # nothing left to read in the old place
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    shutil.unpack_archive(archive, elsewhere)
    kit.set_root(elsewhere)

    moved = location.locate(kit.ctx(), demo.name, cwd=tmp_path)
    assert moved == Project(elsewhere, demo.name)
    after = door.open_project(moved, kit.ctx(), toy_layout)
    assert {a: (p.file, p.data) for a, p in after.parts.items()} == {a: (p.file, p.data) for a, p in before.parts.items()}
    assert findings(after) == findings(before) == [("unloadable", "physics:heat", "error")]
    assert after.texts == before.texts
    assert door.listing(moved, toy_layout) == listed
    assert {a: door.text(after, p.address) for a, p in after.parts.items()} == texts


# ------------------------------------------------------------------ (f) files no kind declares

STRAYS = ["components/notes.toml", "physics/notes.txt", "studies/sweeps/draft.txt"]
#: The files an editor keeps beside what it edits — a backup, a swap file, a lock — in a part's
#: folder, a kind's and the project's top.
EDITORS = ["physics/heat.toml~", "physics/.optics.toml.swp", "components/bowtie/#geometry.py#", ".#project.toml",
           "studies/sweeps/.#gap_sweep.toml"]


def test_a_file_no_part_kind_declares_is_a_stray_finding_and_never_read(demo, toy_layout):
    """Fails if a file in the tree that no part kind declares is read, taken for a part, or not a
    `stray` finding naming its path and the folder the person's own files go in — or if a file in
    a folder the layout declares as holding no part, what a run or femkit writes or the person's
    own `custom/`, is, or a file an editor keeps beside what it edits (projects.md § 2: "A file in
    a folder of the tree that no part kind declares is a finding, and it is never read"; § 3: "A
    file in a group folder that is no part is a finding, and it is never read"; § 4: a folder that
    holds no part, the editor's own files)."""
    for relative in STRAYS:
        path = demo.folder / relative
        path.write_text("component = 'bowtie\n")      # read as a part, it would not load
        path.chmod(0)                                  # read at all, it raises
    for relative in ("runs/geometry/run.log", ".femkit/view.json", "custom/solver.sif"):
        path = demo.folder / relative
        path.parent.mkdir(parents=True)
        path.write_text("{}")
    (demo.folder / "components/bowtie/geometry.py").write_text("x = 1\n")   # a folder part's own other file

    for relative in EDITORS:
        (demo.folder / relative).write_text("")
    opened = door.open_project(demo, kit.ctx(), toy_layout)
    assert findings(opened) == [("stray", relative, "warning") for relative in sorted(STRAYS)]
    assert all(i.file == i.subject and "custom/" in kit.apart(i.sentence) for i in opened.issues)
    assert not set(EDITORS) & set(opened.files)
    assert set(opened.parts) == PARTS and all(p.data is not None for p in opened.parts.values())
    assert [f for f in opened.texts if f in STRAYS or f.startswith(("runs/", ".femkit/", "custom/"))] == []


# ------------------------------------------------------------------ (h) the layout's own rules

def spoiled(where: tuple[str, ...], value) -> dict:
    """The tests' layout with one key set — or, given None, removed."""
    data = copy.deepcopy(LAYOUT)
    *path, last = where
    table = data
    for key in path:
        table = table[key]
    if value is None:
        del table[last]
    else:
        table[last] = value
    return data


@pytest.mark.parametrize("spoil", [
    (("kinds", "physics", "schema"), "tests.unregistered"),
    (("kinds", "study", "folder"), "physics"),
    (("kinds", "study", "folder"), "runs"),
    (("kinds", "project"), None),
    (("kinds", "second"), {"shape": "single", "schema": "tests.project", "rank": 0, "section": "Definitions"}),
    (("kinds", "project", "file"), "project.toml"),
    (("kinds", "study", "folder"), "work/studies"),
    (("folders", "runs/old"), {"writer": "run", "moves": "yes"}),
    (("kinds", "physics", "files"), ["notes.txt"]),
    (("kinds", "component", "files"), ["../geometry.py"]),
    (("kinds", "project", "library"), True),
    (("objects", "parameter", "part"), "nothing"),
    (("objects", "study"), {"part": "study", "table": "steps", "named": True}),
    (("objects", "parameter", "table"), "parameters..x"),
    (("kinds", "stage"), {"folder": "stages", "shape": "file", "schema": "tests.study", "rank": 3,
                       "section": "Study"}),
    (("kinds", "job"), {"folder": "jobs", "shape": "file", "schema": "tests.study", "rank": 3,
                       "section": "Study"}),
    (("folders", "runs", "holds", "stage"), "{study}/{machine}/{id}"),
    (("folders", "runs", "holds", "stage"), "{study}/{machine}/{kind}/{id}/{id}"),
    (("folders", "runs", "holds", "stage"), "{study}/{machine}/../{kind}/{id}"),
    (("folders", "runs", "holds", "stage"), "{study}/{machine}/{kind}-{id}"),
    (("folders", "runs", "holds", "stage"), "{study}/{machine}/{kind}/{id?}"),
    (("folders", "runs", "holds", "solve"), "{study}/{id}"),
    (("folders", "cases", "holds", "stage"), "{study}/{machine}/{kind}/{id}"),
    (("folders", "runs", "holds"), {"stage": "{study}/{machine}/{kind}/{id}"}),
    (("kinds", "physics", "section"), "Physical"),
    (("sections",), ["Definitions", "Component", "Physics", "Study", "Physics"]),
    (("folders", "replaced", "copies"), ["nowhere"]),
], ids=["a schema no package registered", "two kinds on one folder", "a kind on a folder femkit writes",
        "no project file kind", "two project file kinds", "the project file named again",
        "a kind's folder deeper than the top", "a folder holding no part deeper than the top",
        "a fixed file of a part that is one file",
        "a fixed file out of its part's folder", "a library of the project file", "an object in no part kind",
        "an object named like a part kind", "an object's table that is no table", "a part kind named stage",
        "a part kind named job", "a stage's folder without its kind",
        "a stage's folder naming its ID twice", "a stage's folder out of its folder", "a step half a placeholder",
        "an optional step", "a folder the door forms none of", "a stage's folder declared twice",
        "no job folder declared", "a kind in no section", "a section declared twice",
        "an old copy of a folder the layout has not"])
def test_a_layout_breaking_its_rules_is_refused(definitions, toy_layout, spoil):
    """Fails if the layout loads while it names a schema no package registered — the keys
    registered reach it in its validation context — declares two kinds of thing on one folder, a
    folder that is not one step at the project's top, names the project file, which is fixed, or
    has not exactly one `single` kind, the project file; a writer but the person, femkit or a run;
    a fixed file of a part that is no folder, or out of its folder; a library of the project file;
    or an object type in no part kind, named like one, or in no table; or a part kind named
    `stage` or `job`, the forms that name what femkit makes; or what the door forms in a folder
    holding no part — a stage's folder, a job's folder, a case's file — declared with a
    path that does not name each step it is formed from once, each a step of its own, inside its
    folder, declared none or twice, or something the door forms none of; or an old copy holding a
    folder the layout does not declare (`copies`); or a kind in a section the layout does not
    declare, a section declared twice, or an object type with a rank of its own
    (projects.md § 4: "Whether a folder is a part or a group is read from that declaration"; "Every
    folder is one step"; "The project file is fixed"; the writer; `files`; `library`; each kind's
    section and the sections' order; the object types, each in its part's place; `copies`: "A name
    in `copies` that is no folder of the layout does not load"; § 5: "the layout
    refuses a part kind named `stage` or `job`"; § 6: "Schemas are registered, never imported"; a stage's folder and a job
    folder "in the form the layout's `holds` declares (§ 4)"). The tests' layout loads (the
    fixture), so each refusal is the one change's."""
    write_layout(definitions, spoiled(*spoil))
    with kit.refused(DefinitionError, "definition-invalid", str(layout.file(kit.ctx().definitions))):
        layout.load(kit.ctx().definitions)


def test_the_two_orders_are_by_rank_then_the_kinds_place_then_name_and_by_section_first():
    """Fails if the chain's order is not by rank, then the kind's place in the layout, then name —
    two kinds of one rank and one section ordered by their place, whatever their parts' names; a
    lower rank first, wherever its kind is placed — or the reading order is not by section first,
    then the same; or an object does not take its part kind's place (projects.md § 4: "Two
    orders, each declared here alone")."""
    shipped = layout.read(kit.ctx().definitions).model_dump(mode="json", by_alias=True)
    toy = {**shipped, "sections": ["Near", "Far"], "objects": {"thing": {"part": "second", "table": "things",
                                                                         "named": True}},
           "kinds": {"project": {**shipped["kinds"]["project"], "rank": 0, "section": "Near"},
                     "first": {"folder": "first", "shape": "file", "schema": "s", "rank": 2, "section": "Near"},
                     "second": {"folder": "second", "shape": "file", "schema": "s", "rank": 2, "section": "Near"},
                     "low": {"folder": "low", "shape": "file", "schema": "s", "rank": 1, "section": "Near"},
                     "other": {"folder": "other", "shape": "file", "schema": "s", "rank": 0, "section": "Far"}}}
    toy.pop("listed", None)
    toy.pop("defs", None)                       # the toy's kinds hold no script of the person's
    toy_layout = Layout.model_validate(toy)
    parts = [("second", "a"), ("thing", "a"), ("other", "b"), ("first", "z"), ("low", "y"), ("project", None)]
    assert sorted(parts, key=lambda p: toy_layout.chain(*p)) == [
        ("project", None), ("other", "b"), ("low", "y"), ("first", "z"), ("second", "a"), ("thing", "a")]
    assert sorted(parts, key=lambda p: toy_layout.reading(*p)) == [
        ("project", None), ("low", "y"), ("first", "z"), ("second", "a"), ("thing", "a"), ("other", "b")]


# ------------------------------------------------------------------ the layout read once per invocation

def saved(project: Path) -> dict:
    """`project save`'s request as the page sends it: the recipe's file of ``project`` typed again
    with a line more, and the SHA-256 the page opened it with (projects.md § 7)."""
    path = project / "mesh" / "uniform.toml"
    return {"project": project.name, "address": "mesh:uniform", "text": path.read_text() + "\n",
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


@pytest.mark.parametrize("verb, ways", [("project.list", 2), ("project.check", 2), ("case.list", 2),
                                        ("project.save", 4)])
def test_one_invocation_reads_the_layout_once_each_way(laplace, verb, ways):
    """Fails if one invocation opens the layout's file more often than the ways it reads it — by
    its own rules, and bound to the registered schemas — finding the projects, opening one — a
    template, for its demo's state, among them — listing it, or a save planned and applied, each
    reading it through the invocation's context — the apply once more through the fresh context it
    observes the world again with — the opens counted as the interpreter observes them (api.md
    § 2.4: "a file is read once per invocation"; `fresh`, "what apply observes again with, never a
    read cached since the plan"; projects.md § 4: "Read two ways"; testing.md § 2.1: "A reading is
    counted from what the process is observed to open")."""
    request_ = {"project.list": {}, "project.save": saved(laplace)}.get(verb, {"project": laplace.name})
    file = layout.file(kit.ctx().definitions)
    with kit.reads() as seen:
        if verb == "project.save":
            op, plan, c = kit.planned(verb, **request_)
            op.apply(plan, c)
        else:
            kit.run(verb, **request_)
    assert seen.opened.count(file) == ways, seen.opened


# ------------------------------------------------------------------ a file that is no text

@pytest.mark.parametrize("relative, node, address", [
    ("physics/electrostatics.toml", "physics:electrostatics", "physics:electrostatics"),
    ("components/square/geometry.py", "component:square", "component:square@geometry.py"),
], ids=["a part's own file", "a folder part's file"])
def test_a_file_whose_bytes_are_no_text_is_given_without_a_text_a_digest_or_a_save(laplace, relative, node, address):
    """Fails if a file whose bytes are not UTF-8 text — a part's own file, or a folder part's file —
    stops the project's graph, or is given to its node with a text, a SHA-256 or the action that
    saves it, so the page would offer a save over bytes it could not read (projects.md § 6: "Where
    that file could not be read, or is not UTF-8 text, asking for its text is refused"; "A `NodeFile` the
    graph gives for it carries no text, SHA-256 or save"; web.md § 7.6, `NodeFile.save`)."""
    (laplace / relative).write_bytes(b"# caf\xe9\n")
    nodes = {n.address: n for n in kit.run("project.graph", project=laplace.name).graph.nodes}
    (file,) = [f for f in nodes[node].files if f.address == address]
    assert (file.path, file.text, file.sha256, file.save) == (relative, None, None, None)
    assert all(f.text is not None and f.save is not None for f in nodes[node].files if f.address != address)


def test_a_parts_numbers_are_exact_and_its_quantities_read_by_the_unit_table(demo, toy_layout):
    """Fails if a part's number is read through a binary float — its digits past a float's lost —
    or its validators are not handed the unit table, so a quantity of the wrong dimension loads or
    the project does not open (projects.md § 6: "A part loads as every declared file does";
    core.md §§ 2, 11)."""
    digits = "0.12345678901234567890123"
    (demo.folder / "physics/heat.toml").write_text(HEAT + f'scale = {digits}\nsize = {{value = 0.5, unit = "um"}}\n')
    (demo.folder / "physics/optics.toml").write_text(OPTICS + 'size = {value = 5, unit = "s"}\n')
    opened = door.open_project(demo, kit.ctx(), toy_layout)
    heat = opened.parts["physics:heat"].data
    assert heat.scale == Decimal(digits) and (heat.size.value, heat.size.unit) == (Decimal("0.5"), "um")
    assert findings(opened) == [("unloadable", "physics:optics", "error")]


def test_a_folder_parts_other_files_are_read_once_and_any_other_is_a_stray(demo, toy_layout):
    """Fails if a folder part's files — the one its kind fixes, those its own file declares, as a
    table's key or a value — are not each read once with their bytes and SHA-256; if a file in
    its folder that neither fixes nor declares — a mesh it holds, a deeper file of the part's own
    name — is taken for a part or not a `stray` finding; or if a declared file that is missing is
    not a finding on the key that declares it — one that cannot be read too — a fixed one missing
    a finding naming that file, and a declared path out of the folder a finding on its key, never
    read (projects.md § 6: "A
    folder part's other files"; § 3: a folder is a part or a group, never both)."""
    folder = demo.folder / "components/bowtie"
    (folder / "data").mkdir()
    (folder / "data/tip.csv").write_bytes(b"x,y\n0,1\n")
    (folder / "profile.txt").write_text("sharp\n")
    (folder / "component.toml").write_text(COMPONENT + 'profile = "profile.txt"\n'
                                           '[inputs]\n"data/tip.csv" = "its digest"\n')
    (folder / "mesh.bin").write_bytes(b"\x80\x81\x00binary")
    (folder / "sub").mkdir()
    (folder / "sub/component.toml").write_text("groups = []\n")
    opened = door.open_project(demo, kit.ctx(), toy_layout)
    held = opened.held_by(Address("component", "bowtie"))
    expected = [("geometry.py", ()), ("data/tip.csv", ("inputs", "data/tip.csv")), ("profile.txt", ("profile",))]
    assert {n: (h.file, h.key, h.data, h.sha256) for n, h in held.items()} == {
        n: (f"components/bowtie/{n}", key, (folder / n).read_bytes(), hashlib.sha256((folder / n).read_bytes()).hexdigest())
        for n, key in expected}
    assert "component:bowtie/sub" not in opened.parts
    assert findings(opened) == [("stray", "components/bowtie/mesh.bin", "warning"),
                                ("stray", "components/bowtie/sub/component.toml", "warning")]

    (folder / "geometry.py").unlink()
    (folder / "data/tip.csv").unlink()
    (folder / "locked.csv").write_text("x\n")
    (folder / "locked.csv").chmod(0)
    (folder / "component.toml").write_text(COMPONENT + 'profile = "../../project.toml"\n'
                                           '[inputs]\n"data/tip.csv" = "its digest"\n"locked.csv" = "x"\n')
    try:
        opened = door.open_project(demo, kit.ctx(), toy_layout)
    finally:
        (folder / "locked.csv").chmod(0o644)
    assert {(i.code, i.subject, i.file, i.key) for i in opened.issues if i.code != "stray"} == {
        ("missing-file", "component:bowtie", "components/bowtie/geometry.py", None),
        ("missing-file", 'component:bowtie:inputs."data/tip.csv"', "components/bowtie/component.toml",
         'inputs."data/tip.csv"'),
        ("unreadable", 'component:bowtie:inputs."locked.csv"', "components/bowtie/component.toml",
         'inputs."locked.csv"'),
        ("outside-part", "component:bowtie:profile", "components/bowtie/component.toml", "profile")}
    assert opened.held_by(Address("component", "bowtie")) == {}


def test_a_folder_part_that_does_not_load_has_no_strays_and_keeps_its_fixed_file(demo, toy_layout):
    """Fails if, for a folder part whose own file does not load, a file of its folder is called a
    stray — what it declares cannot be known — or the file its kind fixes is not read
    (projects.md § 6)."""
    folder = demo.folder / "components/bowtie"
    (folder / "component.toml").write_text('groups = "gap"\n')
    (folder / "tip.csv").write_text("x,y\n")
    opened = door.open_project(demo, kit.ctx(), toy_layout)
    assert findings(opened) == [("unloadable", "component:bowtie", "error")]
    assert list(opened.held_by(Address("component", "bowtie"))) == ["geometry.py"]


@pytest.mark.parametrize("written, address", [
    ("study:sweeps/gap_sweep", Address("study", "sweeps/gap_sweep")),
    ('study:sweeps/gap_sweep:axes."project:definitions.gap"',
     Address("study", "sweeps/gap_sweep", ("axes", "project:definitions.gap"))),
    ("project:description", Address("project", None, ("description",))),
    ("material:GLOBAL/metals/gold", Address("material", "GLOBAL/metals/gold")),
    ("component:bowtie@geometry.py", Address("component", "bowtie", file="geometry.py")),
    ("material:GLOBAL/metals/gold@data/n-k.csv", Address("material", "GLOBAL/metals/gold", file="data/n-k.csv")),
])
def test_an_address_reads_and_writes_back_the_same(toy_layout, written, address):
    """Fails if an address — a grouped name, a quoted key holding `:` and `.`, the project file's
    unnamed part, a `GLOBAL/` name of a kind with a library, a folder part's file by its path from
    the part's folder — is read otherwise, or written back otherwise (projects.md § 5)."""
    assert toy_layout.address(written) == address and str(address) == written


STAGE_ID = "91c0" + "0" * 60   # a stage's ID: a SHA-256, in hexadecimal (workflow.md § 4)


@pytest.mark.parametrize("written, made", [
    (f"stage:sweeps/gap/mesh/{STAGE_ID}", addresses.Stage("sweeps/gap", "mesh", STAGE_ID)),
    (f"stage:potential_distribution/geometry/{STAGE_ID}",
     addresses.Stage("potential_distribution", "geometry", STAGE_ID)),
    ("job:potential_distribution/local/size-0.05m-elmer",
     addresses.Job("potential_distribution", "local", "size-0.05m-elmer")),
    ("job:sweeps/gap/cluster-a/geometry", addresses.Job("sweeps/gap", "cluster-a", "geometry")),
])
def test_what_femkit_makes_is_named_by_a_form_no_part_kind_takes(toy_layout, written, made):
    """Fails if a stage — its last two steps its kind and ID, the rest its study's grouped name — or a
    job, by its folder — its last two steps the machine and its name — is read otherwise, written back
    otherwise, or read where an address of a part or a value is asked for — an axis keyed by a stage
    (projects.md § 5)."""
    assert toy_layout.address(written, made=True) == made and str(made) == written
    with kit.refused(UsageError, "bad-address", written):
        toy_layout.address(written)


@pytest.mark.parametrize("written", [
    "nokind:x", "study", "study:Bad", "study:a:x.", 'study:a:"open', "study:a:x..y", 'study:a:axes."x\\qy"',
    "component:GLOBAL/bowtie",
    "physics:heat@notes.txt", "project@notes.txt", "component:bowtie@../geometry.py", "component:bowtie@.hidden",
    "component:bowtie@", "component:bowtie@geometry.py:x", "component:bowtie:groups@geometry.py",
    "component:bowtie@component.toml",
    "stage:potential_distribution/mesh", f"stage:potential_distribution/mesh/{STAGE_ID[:12]}",
    f"stage:Potential_distribution/mesh/{STAGE_ID}", f"stage:potential_distribution/Mesh/{STAGE_ID}",
    f"stage:potential_distribution/mesh/{STAGE_ID}:x",
    "job:potential_distribution", "job:potential_distribution/local", "job:potential_distribution/local/.hidden",
    "job:Potential_distribution/local/size-0.1m-elmer", "job:potential_distribution/local/a:b", "job:", "job:.hidden",
])
def test_an_address_breaking_the_grammar_is_refused(toy_layout, written):
    """Fails if an address naming no kind, a named kind without its name, a name breaking the rule,
    a dotted path that does not close, a quoted key TOML refuses — read as a refusal, never a
    crash — or `GLOBAL/` opening the name of a kind the layout declares
    with no library is read at all; or a file of a part that is no folder, a file's path that
    leaves the part's folder or is hidden or empty, a file holding a value, or the part's own file
    named as a file of it, which its address alone names; or a stage without its kind and ID, its
    ID no SHA-256, its study's name or its kind breaking the name rule; or a job without its study,
    its machine or its name, or with a step that is no folder's (projects.md § 5)."""
    with kit.refused(UsageError, "bad-address", written):
        toy_layout.address(written, made=True)


# ------------------------------------------------------------------ what the door forms, and a text in place

def test_the_door_forms_each_stages_and_job_folder_and_each_cases_file_as_the_layout_declares(demo, toy_layout,
                                                                                             definitions):
    """Fails if a stage's folder, a job's folder or a case's file is formed otherwise than the layout
    declares the folder that holds it — formed by a literal of the door's own, so a layout declaring
    another place is not followed — or a written case is not found where it is formed, or a study, a
    stage kind, an ID or a job's name that breaks its grammar forms
    a path at all (projects.md §§ 2, 4, 6: "A stage folder and a job folder are formed by the door
    alone, each under the study's run folder for a machine, `runs/<study>/<machine>/`, in the form
    the layout's `holds` declares")."""
    opened = door.open_project(demo, kit.ctx(), toy_layout)
    assert door.stage_folder(opened, "sweeps/gap_sweep", "local", "mesh", STAGE_ID) == \
        demo.folder / "runs" / "sweeps" / "gap_sweep" / "local" / "mesh" / STAGE_ID
    assert door.job_folder(opened, "baseline", "cluster-a", "size-0.1m-elmer") == \
        demo.folder / "runs" / "baseline" / "cluster-a" / "jobs" / "size-0.1m-elmer"
    assert door.run_folder(opened, "baseline", "local") == demo.folder / "runs" / "baseline" / "local"
    assert door.case_file(opened, "sweeps/gap_sweep", STAGE_ID) == f"cases/sweeps/gap_sweep/{STAGE_ID}/case.json"
    for study, kind, id_ in (("Bad", "mesh", STAGE_ID), ("baseline", "Mesh", STAGE_ID), ("baseline", "mesh", "x")):
        with kit.refused(UsageError, "bad-address"):
            door.stage_folder(opened, study, "local", kind, id_)
    with kit.refused(UsageError, "bad-address"):
        door.job_folder(opened, "baseline", "local", "../elsewhere")
    with pytest.raises(ValueError):
        door.stage_folder(opened, "baseline", "..", "mesh", STAGE_ID)

    elsewhere = copy.deepcopy(LAYOUT)
    elsewhere["folders"]["runs"]["holds"] = {"stage": "{study}/on/{machine}/stages/{kind}/{id}",
                                             "job": "{study}/on/{machine}/tasks/{name}"}
    elsewhere["folders"]["cases"]["holds"] = {"case": "{study}/written/{id}/the-case.json"}
    write_layout(definitions, elsewhere)
    opened = door.open_project(demo, kit.ctx(), layout.load(kit.ctx().definitions))
    assert door.stage_folder(opened, "baseline", "local", "geometry", STAGE_ID) == \
        demo.folder / "runs" / "baseline" / "on" / "local" / "stages" / "geometry" / STAGE_ID
    assert door.job_folder(opened, "baseline", "local", "geometry") == \
        demo.folder / "runs" / "baseline" / "on" / "local" / "tasks" / "geometry"
    assert door.run_folder(opened, "baseline", "local") == demo.folder / "runs" / "baseline" / "on" / "local"
    written = door.case_file(opened, "sweeps/gap_sweep", STAGE_ID)
    assert written == f"cases/sweeps/gap_sweep/written/{STAGE_ID}/the-case.json"
    door.write_output(opened, written, {"schema": 1})
    door.write_output(opened, f"cases/sweeps/gap_sweep/{STAGE_ID}/case.json", {})
    again = door.open_project(demo, kit.ctx(), layout.load(kit.ctx().definitions))
    assert door.cases(again) == {"sweeps/gap_sweep": {STAGE_ID: written}}


NEW_HEAT = 'groups = ["arms"]\norder = 3\n'


@pytest.mark.parametrize("address, relative, text", [
    (Address("physics", "heat"), "physics/heat.toml", NEW_HEAT),
    (Address("project", None), "project.toml", PROJECT.replace("a bowtie, swept", "a bowtie, rounded")),
    (Address("component", "bowtie", file="geometry.py"), "components/bowtie/geometry.py", "import gmsh  # new\n"),
])
def test_a_project_opens_with_one_files_text_in_place_of_the_files_in_memory(demo, toy_layout, address, relative,
                                                                             text):
    """Fails if a project built with one file's text in place — a part's own file, the project
    file, a folder part's file — reads the file on disk instead, keeps its old text or digest, or
    writes anything (projects.md § 7: "the door builds the project as it would be, in memory: the
    opened project's own bytes, with that one file's text in place of the file's")."""
    before = kit.tree(demo.folder)
    opened = door.with_texts(door.open_project(demo, kit.ctx(), toy_layout), kit.ctx(), {address: text})
    assert kit.tree(demo.folder) == before
    assert door.text(opened, address) == text
    assert door.text(door.open_project(demo, kit.ctx(), toy_layout), address) == (demo.folder / relative).read_text()
    if address.file is None:
        assert opened.texts[relative] == text
    else:
        held = opened.held[relative]
        assert held.data == text.encode() and held.sha256 == hashlib.sha256(text.encode()).hexdigest()
    if address == Address("physics", "heat"):
        assert opened.part(address).data.order == 3
    assert opened.issues == door.open_project(demo, kit.ctx(), toy_layout).issues
