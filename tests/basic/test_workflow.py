"""The workflow layer (workflow.md): a study's workflow graph for one engine, drawn without a
machine — each case's geometry and mesh stages, the study's own, holding nothing of an engine and
shared by their record within it, typed ports and wires, each case a box — a stage's record and
`stage.json`, holding nothing of how it runs, its folder writing into its stage folder in the
machine's run folder through the jobs domain's one writer, its state and its word, `study flow`,
and `study prep` — its steps run in the chain's order, every refusal before anything is written,
the machine step's refusals among them; the one graph document of the vocabulary (web.md § 7.6); a
study's name kept apart from the machine it is prepared for (projects.md § 5); `project save`,
writing exactly what the page's editor holds, and
its plan, the change's impact (workflow.md § 10; projects.md § 7). On copies of the templates, with a
record of this machine of the test's own; one job `study prep` writes launched here, on a machine of
stand-ins."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
import tomllib
from fractions import Fraction
from pathlib import Path

import pytest

from tests import kit
from tests.kit import ctx, files, laplace, sleeper, slab, translated, workstation  # noqa: F401 -- fixtures
from femkit import registry
from femkit.config import settings
from femkit.core import actions, dirs, persist, reading, text, view
from femkit.core.errors import PlanStale, Refusal, Refused, Unstated, UsageError
from femkit.core.operations import SilentObserver
from femkit.core.schema import described
from femkit.core.sentence import count, say
from femkit.definitions import catalogue
from femkit.definitions.stages import document
from femkit.programs import store
from femkit.programs import documents
from femkit.programs.engines.program import tables
from femkit.jobs import record, runs
from femkit.jobs.request import Resources
from femkit.projects import door, layout

FINGERPRINT = "f" * 64


def a_second_study(folder: Path, name: str = "second") -> None:
    """A second study of the project, written whole, a copy of the Laplace square's study, and named
    by its project file."""
    (folder / "studies" / f"{name}.toml").write_text((folder / "studies" / "potential_distribution.toml").read_text())
    kit.rewrite(folder / "project.toml", 'studies = ["potential_distribution"]',
                f'studies = ["potential_distribution", "{name}"]')


@pytest.fixture
def here(tmp_path):
    """This machine as config.toml and its record state it: activation by `conda activate`, the
    manager's root a folder of the test's own, and the `gmsh` environment listed with its install
    fingerprint — what forming a stage's identity reads (workflow.md § 4)."""
    kit.apply("config.init", no_preamble=True, command="conda activate", cuda_architectures=["80"])
    return write_record("local", **SOLVED)


#: The environments a study's stages in Elmer run in, each listed with the one fingerprint: the
#: geometry's and Gmsh's meshing's, the conversion's and the solve's, the read's and the observe's.
SOLVED = {"gmsh": FINGERPRINT, "elmer": FINGERPRINT, "postprocess": FINGERPRINT}


def write_record(name: str, identity: str | None = None, root: str = "/x", absent: tuple[str, ...] = (),
                 manager: str = "/x/bin/conda", **fingerprints: str | None) -> Path:
    """A record of a machine without a scheduler, its environments each listed with the install
    fingerprint given — none, for one listed with its fingerprint unknown — and those ``absent``
    listed not installed, as `job probe` lists them; its manager ``manager``, its root ``root`` and
    its control environment beside it."""
    config = settings.load(kit.ctx(), fresh=True).config
    r = kit.a_record(identity=identity or dirs.host(), scheduler={"kind": "local"}, partitions={},
                     queues=[], manager={"kind": "conda", "path": manager, "version": "26.7", "root": root,
                                         "platform": "linux-64", "run_enters": True},
                     environments={**{e: kit.listed_as("ready", **({"install_fingerprint": f} if f else {}))
                                      for e, f in fingerprints.items()}, **{e: kit.listed_as("absent") for e in absent}},
                     settings=record.settings_now(config).model_dump(exclude_none=True))
    return record.write(record.path(name), r)


#: Each command that names who solves, by its operation, and how a test asks it — prep planned, the
#: others run (models.md § 11.1).
NAMING_WHO_SOLVES = {"study.prep": kit.planned, "study.flow": kit.run, "result.show": kit.run,
                     "result.compare": kit.run}
#: The command that takes two engines, a list of the field (models.md § 11.1).
COMPARING = "result.compare"


def _taking_the_engine() -> set[str]:
    """Every registered operation whose request takes the one engine field (models.md § 11.1)."""
    from femkit.core.schema import field_extras
    return {name for name, op in registry.operations().items()
            if any(field_extras(f).get("choices") == "engines" for f in op.request.model_fields.values())}


def sequences(outcome) -> list[str]:
    """Each job `study prep` wrote, by its folder's full path (jobs.md § 1.2)."""
    return [j.job for j in outcome.jobs]


def meshing(outcome) -> str:
    """The study's geometry job `study prep` wrote, by its folder's full path (jobs.md § 1.2)."""
    (job,) = [s for s in sequences(outcome) if Path(s).name == "geometry"]
    return job


#: The stage kinds of a case's job in Elmer that take from the geometry, in the geometry job: its mesh,
#: and its conversion and its solve, each handed the geometry's groups (jobs.md §§ 1.2, 5.5; workflow.md
#: § 2.1; geometry.md § 5.1).
WAITING = {"mesh", "convert", "solve"}


def flow(project: str = "laplace_square", study: str = "potential_distribution", **more):
    return kit.run("study.flow", project=project, study=study, **{"engine": "elmer", **more})


def test_a_cases_label_writes_each_value_as_the_study_writes_it_never_as_a_person_reads_a_number(laplace):
    """Fails if a case's label — its job's name and its folder's — writes an axis's value otherwise
    than as the study writes it, in its file's form: `0.00005`, never the `5e-05` a person reads, so a
    label changes with no change to the study (models.md § 5.3: "Each axis is written ... with
    its value and its unit as the study writes it"; core.md § 4: a case's label is written by
    `file_number`)."""
    kit.rewrite(laplace / "studies" / "potential_distribution.toml", "values = [0.1, 0.05, 0.025]",
                "values = [0.00005, 25000.5]")
    assert {b.label for b in flow().graph.boxes} >= {"size-0.00005m", "size-25000.5m"}


def by_kind(result) -> dict[str, list]:
    """The graph's stages by their kind."""
    out: dict[str, list] = {}
    for n in result.graph.nodes:
        out.setdefault(n.kind, []).append(n)
    return out


def stage_file() -> str:
    """The file a stage's folder keeps what it is made from in, as the workflow declares it
    (`stages.toml`; workflow.md § 4)."""
    from femkit.workflow import identity
    return identity.named(kit.ctx())


def run_folder(project: Path, machine: str = "local") -> Path:
    """The study's run folder for ``machine``, `runs/<study>/<machine>/` (jobs.md § 1)."""
    return project / "runs" / "potential_distribution" / machine


def made_of(folder: Path) -> dict:
    """What a stage's folder keeps it is made from, `stage.json`."""
    return json.loads((folder / stage_file()).read_text())


def tasks() -> dict[str, str]:
    """What `study prep` does to a stage, by the stage table's own tasks, each with its sentence
    (jobs.md § 5.5; core.md § 7, `[tasks]`): never an action of its states, which are next
    steps."""
    from femkit.jobs import stages
    return dict(stages.machine(kit.ctx()).tasks)


SIDE_AXIS = '[axes."project:definitions.side"]\nvalues = [1, 2, 3]\nunit = "m"\n'


BIAS_AXIS = '[axes."project:definitions.bias"]\nvalues = [1, 2, 3]\nunit = "V"\n'


def sweep_side(folder: Path, axis: str = SIDE_AXIS) -> None:
    """The Laplace study swept over the definition its script reads — or the one ``axis`` sweeps —
    instead of the mesh's size."""
    study = folder / "studies" / "potential_distribution.toml"
    text = study.read_text()
    start = text.index('[axes."mesh:uniform:size"]')
    end = text.index("\n\n", start)
    study.write_text(text[:start] + axis + text[end:])


# ------------------------------------------------------------------ one graph document (web.md § 7.6)

def test_the_project_graph_is_the_vocabularys_one_graph_document(laplace):
    """Fails if a part's node in `project graph` names not each file it opens as — a component also
    its script — or a file's text is not the file's as it holds it, or a part's node carries a
    `record`, which is a stage's alone (web.md § 7.6: "A part opens as its file; a component also as
    its contract and its script"; "`record`, for a stage, is the addresses of the parts and the
    stages its record names"; models.md § 11.2)."""
    graph = kit.run("project.graph", project="laplace_square").graph
    nodes = {n.address: n for n in graph.nodes}
    assert [f.address for f in nodes["component:square"].files] == ["component:square", "component:square@geometry.py"]
    assert [f.address for f in nodes["physics:electrostatics"].files] == ["physics:electrostatics"]
    assert all(not n.record for n in graph.nodes)
    assert nodes["mesh:uniform"].files[0].text == (laplace / "mesh" / "uniform.toml").read_text()


def test_a_grouping_folder_is_a_box_around_its_parts(laplace):
    """Fails if a part in a grouping folder is not a member of that folder's box, or a part at the
    top of its kind's folder is (web.md § 2.4: the description's boxes are "the person's grouping
    folders"; models.md § 11.2)."""
    (laplace / "studies" / "sweeps").mkdir()
    (laplace / "studies" / "potential_distribution.toml")\
        .rename(laplace / "studies" / "sweeps" / "potential_distribution.toml")
    kit.rewrite(laplace / "project.toml", '"potential_distribution"', '"sweeps/potential_distribution"')
    graph = kit.run("project.graph", project="laplace_square").graph
    boxes = {b.label: b for b in graph.boxes}
    assert list(boxes) == ["sweeps"] and boxes["sweeps"].members == ["study:sweeps/potential_distribution"]


def test_the_command_lines_table_of_nodes_shows_the_box_each_sits_in_by_its_label(laplace):
    """Fails if the command line's table of a graph's nodes does not show the box each node sits
    in, by the box's label, under the heading the box's label declares — a part in a grouping
    folder that folder's, a part at the top of its kind's folder none (web.md § 7.5: "On the
    command line, a graph is written as its tables"; § 7.6: `Box`)."""
    (laplace / "studies" / "sweeps").mkdir()
    (laplace / "studies" / "potential_distribution.toml")\
        .rename(laplace / "studies" / "sweeps" / "potential_distribution.toml")
    kit.rewrite(laplace / "project.toml", '"potential_distribution"', '"sweeps/potential_distribution"')
    nodes = text.drawn(kit.run("project.graph", project="laplace_square").graph)[0]
    box = next(c for c in nodes.columns if c.label == "box")
    sits = {row["address"]: row[box.key] for row in nodes.rows if row[box.key]}
    assert sits == {"study:sweeps/potential_distribution": "sweeps"}


# ------------------------------------------------------------------ the workflow graph (workflow.md § 3)

def test_a_meshes_size_sweep_makes_one_geometry_and_a_mesh_for_each_size_the_studys_own(laplace, here):
    """Fails if the cases of a sweep of the mesh's size do not share their one geometry — a sweep of
    what the script does not read — or each case has not its own mesh, by the mesher the engine's
    route names, wired from the geometry's output of the type that mesher reads; or a case is not a box
    around its stages; or a stage's `record` is not the parts and the stage it is made from; or
    two studies alike share a stage, each study's
    stages its own, in its own folder (workflow.md § 3: "A case shares the node with another case
    whose geometry content is the same"; § 4: "Two studies never share one")."""
    result = flow()
    stages = by_kind(result)
    (geometry,) = stages["geometry"]
    made_from = lambda n: [r.address for r in n.record]                                 # noqa: E731
    assert len(stages["mesh"]) == 3
    assert geometry.address.startswith("stage:potential_distribution/geometry/")
    assert made_from(geometry) == ["component:square", "study:potential_distribution"]
    assert {made_from(m)[0] for m in stages["mesh"]} == {geometry.address}
    assert all(made_from(m)[1:] == ["mesh:uniform", "study:potential_distribution"] for m in stages["mesh"])
    meshes = {m.address for m in stages["mesh"]}
    wires = {(w.source, w.source_port, w.target, w.target_port, w.type) for w in result.graph.wires
             if w.target in meshes}
    assert wires == {(geometry.address, "output", m.address, "geometry", "geometry/xao") for m in stages["mesh"]}
    ports = {(p.name, p.side): p.accepts for p in stages["mesh"][0].ports}
    assert ports == {("geometry", "in"): ["geometry/xao"], ("mesh", "out"): ["mesh/msh-2.2"],
                     ("regions", "out"): ["mesh/regions"]}
    assert len([b for b in result.graph.boxes if b.kind == "case"]) == 3
    a_second_study(laplace)
    other = flow(study="second")
    kinds = lambda r: sorted(n.kind for n in r.graph.nodes if n.kind != "observe")
    assert kinds(other) == kinds(result) and "observe" not in kinds(other)      # its observables read `check`
    assert all(n.address.startswith("stage:second/") for n in other.graph.nodes)
    assert {n.address for n in result.graph.nodes}.isdisjoint(n.address for n in other.graph.nodes)


@pytest.mark.parametrize("engine", ["elmer", "ngsolve"])
def test_a_stages_record_names_the_mesh_recipe_only_where_its_documents_hold_it(laplace, here, engine):
    """Fails if a stage's `record` names the mesh recipe where its documents hold no recipe — Elmer's
    ElmerGrid conversion, whose documents hold only the groups it hands, so that selecting the recipe on
    the page marks it — or a meshing stage, whose documents hold the recipe, names none (workflow.md § 3:
    its record's parts, "the mesh recipe for a stage whose documents hold it, a meshing stage"; "A
    conversion's documents hold no recipe, so its node names none")."""
    naming = {}
    for n in flow(engine=engine).graph.nodes:
        naming.setdefault(n.kind, set()).add("mesh:uniform" in [r.address for r in n.record])
    assert naming.pop("mesh") == {True} and naming and all(held == {False} for held in naming.values()), naming


def test_each_mesh_stage_is_handed_its_own_meshers_options_alone_and_no_other_meshers(laplace, here):
    """Fails if a mesh stage is not handed its own mesher's table of the recipe as written — Gmsh's in
    Elmer, Netgen's in NGSolve — or is handed another mesher's; or a change to Netgen's table makes
    Elmer's mesh stages anew, or leaves NGSolve's standing (mesh.md § 1: "A mesh stage is handed
    its own mesher's table alone, in its recipe document, so another mesher's never changes it")."""
    recipe = laplace / "mesh" / "uniform.toml"
    recipe.write_text(recipe.read_text() + '\n[gmsh]\n"Mesh.Algorithm" = 6\n\n[netgen]\ncurvaturesafety = 2.0\n')
    assert prepped().ok() and prepped(engine="ngsolve").ok()
    handed = catalogue.stages(kit.ctx()).kinds["mesh"].documents[documents.RECIPE]

    def meshes(engine: str) -> dict[str, dict]:
        return {n.address: documents.read(str(kit.folder_of(n) / handed), documents.RECIPE)["options"]
                for n in by_kind(flow(engine=engine))["mesh"]}

    elmer, ngsolve = meshes("elmer"), meshes("ngsolve")
    assert list(elmer.values()) == [{"Mesh.Algorithm": 6}] * 3
    assert list(ngsolve.values()) == [{"curvaturesafety": 2.0}] * 3
    kit.rewrite(recipe, "curvaturesafety = 2.0", "curvaturesafety = 3.0")
    assert {n.address for n in by_kind(flow())["mesh"]} == set(elmer)
    assert {n.address for n in by_kind(flow(engine="ngsolve"))["mesh"]}.isdisjoint(ngsolve)


def solve_stages(engine: str) -> dict[str, Path]:
    """Each solve stage of the study for ``engine``, by its address, with its stage folder."""
    return {n.address: kit.folder_of(n) for n in by_kind(flow(engine=engine))["solve"]}


def test_an_elmer_option_of_yours_replaces_the_line_femkit_writes_and_leaves_ngsolves_solves_standing(
        laplace, here):
    """Fails if a keyword of yours in `[elmer.solver]` that femkit also writes is not in the Solver
    section with your value, once, in place of femkit's; or a change to it makes an NGSolve solve
    anew (translation.md § 7: "An entry of yours whose keyword femkit writes in that section
    replaces femkit's line"; models.md § 5.1: "Each engine is handed its own table alone, so another
    engine's never changes its solves")."""
    study = laplace / "studies" / "potential_distribution.toml"
    study.write_text(study.read_text() + '\n[elmer.solver]\n"Nonlinear System Max Iterations" = 3\n')
    assert prepped().ok() and prepped(engine="ngsolve").ok()
    ngsolve = solve_stages("ngsolve")
    for folder in solve_stages("elmer").values():
        text = (folder / "case.sif").read_text()
        solver = text[text.index("Solver 1"):]
        solver = solver[:solver.index("\nEnd")]
        said = [line.strip() for line in solver.splitlines() if line.strip().startswith("Nonlinear System Max Iterations")]
        assert said == ["Nonlinear System Max Iterations = 3"], said
    kit.rewrite(study, '"Nonlinear System Max Iterations" = 3', '"Nonlinear System Max Iterations" = 4')
    assert solve_stages("ngsolve") == ngsolve


def test_a_case_whose_study_writes_its_own_options_out_of_name_order_shows_its_solve_read_and_observe(
        laplace, here):
    """Fails if `case show` of a case whose study writes Elmer's own options out of the order of their
    names lists no solve, read or observe stage of it, its solve's record holding them in another
    order than the case (workflow.md § 4: "A case's stages are those whose values of what they are
    fed are the case's")."""
    study = laplace / "studies" / "potential_distribution.toml"
    study.write_text(study.read_text() + '\n[elmer.solver]\n"Nonlinear System Max Iterations" = 3\n'
                     '"Linear System Max Iterations" = 500\n')
    outcome = prepped()
    assert outcome.ok() and outcome.added
    for case in outcome.added:
        shown = kit.run("case.show", project="laplace_square", case=case[:12])
        kinds = {s.stage.split(" ")[0] for s in shown.stages}
        assert {"solve", "read", "observe"} <= kinds, (case, kinds)


def test_an_ngsolve_option_of_yours_is_in_the_cases_tables_and_leaves_elmers_solves_standing(laplace, here):
    """Fails if `[ngsolve.inverse]` is not in each NGSolve case's tables, as written, under the call
    it is handed to; or a change to it makes an Elmer solve anew (translation.md § 12.1: "`[options.<call>]`
    holds your own options for that call of femkit's library"; models.md § 5.1)."""
    study = laplace / "studies" / "potential_distribution.toml"
    study.write_text(study.read_text() + '\n[ngsolve.inverse]\ninverse = "umfpack"\n')
    assert prepped().ok() and prepped(engine="ngsolve").ok()
    elmer = solve_stages("elmer")
    for folder in solve_stages("ngsolve").values():
        held = tomllib.loads((folder / "tables.toml").read_text())
        assert held[tables.OPTIONS] == {"inverse": {"inverse": "umfpack"}}
    kit.rewrite(study, 'inverse = "umfpack"', 'inverse = "pardiso"')
    assert solve_stages("elmer") == elmer


def test_a_stage_several_cases_share_lies_in_a_shared_box_so_no_two_boxes_of_one_kind_overlap(laplace, here):
    """Fails if a stage the cases of a sweep share lies in each of their boxes — boxes of one kind
    overlapping — rather than in one box of kind `shared`, each case's box holding its own stages
    alone — its mesh, its conversion, its solve, its read and its observe stage in Elmer (web.md
    § 7.6: "Boxes of one kind never overlap. The study's geometries lie in a box of kind
    `shared`")."""
    result = flow()
    boxes = {b.address: b for b in result.graph.boxes}
    held = [m for b in boxes.values() for m in b.members]
    for kind in {b.kind for b in boxes.values()}:
        members = [m for b in boxes.values() if b.kind == kind for m in b.members]
        assert len(members) == len(set(members)), kind
    geometries = {n.address for n in by_kind(result)["geometry"]}
    (shared,) = [b for b in boxes.values() if b.kind == "shared"]
    assert set(shared.members) == geometries
    assert all(len(b.members) == 5 and geometries.isdisjoint(b.members) for b in cases(result))
    assert set(held) == {n.address for n in result.graph.nodes}


def test_the_geometry_names_no_engine_and_each_stage_after_it_its_engine(laplace, here):
    """Fails if the geometry stage's node names an engine — it serves every engine — or a stage the
    engine's route composes after it, or one following them, names another engine than the one
    chosen, or none — each is keyed by it; `engine` never read from a label (workflow.md § 3: "A
    geometry node names none, since it serves every engine"; web.md § 7.6: "`engine` is never read
    from the stage's label")."""
    result = flow()
    assert result.graph.nodes and all(n.label == n.kind for n in result.graph.nodes)
    assert {(n.kind, n.engine) for n in result.graph.nodes if n.kind == "geometry"} == {("geometry", None)}
    assert {n.engine for n in result.graph.nodes if n.kind != "geometry"} == {"elmer"}


def test_a_sweep_of_a_parameter_the_script_reads_makes_a_geometry_for_each_value(laplace, here):
    """Fails if a sweep of a parameter the component's script reads, crossed with the bias only the
    solve is handed, makes fewer geometries than its values, or a solve for each pair of values rather
    than one for each case holding the bias's sets in its loop — `case.json` and `case list` saying
    three sets — the geometry stage named by what it is made from, the value of each definition its
    script reads, as the static reader finds it, among it (workflow.md § 4: a stage is made from its
    documents, "the geometry's `inputs` and `contract`"; translation.md § 9: "A stage's record holds
    the values its scripts read"; models.md § 5.1: "An axis that changes what the geometry or the
    mesh is handed makes cases. Every other axis is its case's loop"; § 5.3)."""
    sweep_side(laplace, SIDE_AXIS + "\n" + BIAS_AXIS)
    stages = by_kind(flow())
    assert len(stages["geometry"]) == 3 and len(stages["mesh"]) == 3 and len(stages["solve"]) == 3
    prepped()
    held = [json.loads(f.read_text()) for f in (laplace / "cases" / "potential_distribution").glob("*/case.json")]
    assert sorted(len(c["loop"]) for c in held) == [3, 3, 3]
    listed = kit.run("case.list", project="laplace_square").studies[0].written
    assert [w.sets for w in listed] == [3, 3, 3]


def test_each_stage_reads_its_own_state_word_and_next_step_before_anything_is_made(laplace, here):
    """Fails if, before anything is made, a mesh, a conversion or a solve stage — each takes from the
    geometry, in the geometry job, another than its case's — does not read `waiting`, *waiting*, its
    next steps what the geometry allows; or any other stage — the geometry, and each stage of a case's
    job that takes from stages of its own job alone — does not read `to_prep`, *needs update*, its next step
    `study prep` of its study (jobs.md § 5.5, the stage table: "a stage it takes from, in another job,
    has no finished newest run | `waiting`"; "it has no folder, or no `prepared.json` that reads |
    `to_prep` | `study prep`"; § 1.2; web.md § 7.6)."""
    result = flow()
    for n in result.graph.nodes:
        kind = n.address.split("/")[-2]
        assert (n.state, n.shows) == (("waiting", "waiting") if kind in WAITING else ("to_prep", "needs update"))
        assert [(a.call.operation, a.call.request["study"]) for a in n.actions] == [("study.prep",
                                                                                   "potential_distribution")]


@pytest.mark.parametrize("gpus, elmer", [(0, "elmer"), (1, "elmer-cuda")],
                         ids=["no stage asks GPUs", "the solve asks GPUs"])
def test_a_stages_run_part_stands_apart_from_its_cards_words_and_only_on_a_machine(laplace, here, gpus, elmer):
    """Fails if, on this machine, a stage's run part (`run`) does not hold the environment its tool
    runs in, or a label of the run part stands among its card's facts, or its `type` names its tool,
    or, before prep wrote its folder, it holds a line that opens that folder; or if, with no machine's
    run facts laid over the drawing, a stage holds a run part, a line that opens its folder, or a state
    (web.md § 7.6: "`run` … is never mixed with `facts` … It is empty without a machine"; "`opens` …
    the line that opens its stage folder"; § 2.2: "No card shows the engine or the job"); or, where
    the study's solve asks GPUs, holds another environment than its job uses — the conversion and the
    solve in `elmer`, not `elmer-cuda` (jobs.md § 1.3: "Every reader of where a stage runs takes its
    answer, and none chooses again")."""
    from femkit.definitions import catalogue
    _solve_table(laplace, "gpus = 0", f"gpus = {gpus}")
    shown = catalogue.stages(ctx()).shown
    runs_in = {"geometry": "gmsh", "mesh": "gmsh", "convert": elmer, "solve": elmer, "read": "postprocess",
               "observe": "postprocess"}
    run_part = {shown.environment, shown.converged, shown.read, shown.sets}
    nodes = flow().graph.nodes
    record.path("local").unlink()
    bare = flow().graph.nodes
    kind = lambda n: n.address.split("/")[-2]                                             # noqa: E731
    assert [(n.address, [(f.label, f.value) for f in n.run], {f.label for f in n.facts} & run_part, n.type, n.opens)
            for n in nodes] == [(n.address, [(shown.environment, runs_in[kind(n)])], set(), None, None) for n in nodes]
    assert bare and [(n.run, n.opens, n.state) for n in bare] == [([], None, None)] * len(bare)


def test_a_stage_whose_folder_is_there_reads_its_folders_state_whatever_case_first_needed_it(laplace, here):
    """Fails if, once the recipe changed, a geometry whose folder is there — made, finished, for the
    cases that first needed it — reads `to_prep` because the cases the study makes now are not
    written, rather than its folder's state, *up to date*; or the new cases' meshes, with no folder
    for this machine, read other than `to_prep`, their next step `study prep`; or prep writes that
    geometry again rather than using it (jobs.md § 5.5: "it has no folder, or no `prepared.json`
    that reads | `to_prep` | `study prep`"; "`use`: it finished, so it is used as it is, never made
    again"; workflow.md § 3: the graph drawn from the cases the study makes now)."""
    prepped()
    for g in by_kind(flow())["geometry"]:
        kit.finished_run(kit.folder_of(g))
    kit.rewrite(laplace / "mesh" / "uniform.toml", *kit.GROWTH)
    nodes = flow().graph.nodes
    assert {(n.kind, n.state, n.shows) for n in nodes} == {
        ("geometry", "finished", "up to date"),
        *((k, "to_prep", "needs update") for k in ("mesh", "convert", "solve", "read", "observe"))}
    assert {(a.call.operation, a.call.request["study"]) for n in nodes if n.kind == "mesh"
            for a in n.actions} == {("study.prep", "potential_distribution")}
    again = prepped()
    assert again.ok() and len(again.added) == 3
    assert {(r.stage.split("/")[-2], tuple(r.does)) for r in again.stages} == {
        ("geometry", ("use",)), *((k, ("write", "prepare")) for k in ("mesh", "convert", "solve", "read", "observe"))}


# ------------------------------------------------------------------ what a card says (web.md § 7.6)

#: A recipe's size on the layered capacitor's `middle`: a group a mesh recipe names, wired through the
#: study's pairing (web.md § 7.6).
MIDDLE_SIZE = ("# growth = 0.5\n", 'growth = 0.5\n\n[sizes]\nmiddle = {value = 0.05, unit = "m"}\n')


def _slab_paired(slab: Path):
    """The layered capacitor's graph with its study in view, its recipe sizing `middle`."""
    kit.rewrite(slab / "mesh" / "uniform.toml", *MIDDLE_SIZE)
    return kit.run("project.graph", project="slab", study="potential_distribution")


def _flow_with_no_machine(laplace: Path):
    """The Laplace square's stages in Elmer with no machine's record to lay over them."""
    record.path("local").unlink()
    return flow()


def _flow_after_a_mesh_ran(laplace: Path):
    """The Laplace square's stages in Elmer once prepped, its geometry finished and one mesh's run script
    run once in its folder, so that run records what it read (jobs.md § 2)."""
    prepped()
    opened = kit.opened(laplace)
    nodes = flow().graph.nodes
    at = lambda n: door.stage_folder(opened, "potential_distribution", "local", *n.address.split("/")[-2:])  # noqa: E731
    kit.finished_run(at(next(n for n in nodes if n.kind == "geometry")))
    with kit.inside_folder(at(next(n for n in nodes if n.kind == "mesh"))):
        subprocess.run(["bash", files().name("script")], capture_output=True, text=True)
    return flow()


def _read(graph) -> list[tuple[str, str, str]]:
    """Each word a card, the inspector or the job chooser reads of ``graph``, by its node or box and
    where it stands: each node's label; each fact's label and value, of its card and of its run part;
    each port's label and names; each entry of what it is made from by what a person calls it; each
    box's label."""
    out = []
    for n in graph.nodes:
        out.append((n.address, "label", n.label))
        out += [(n.address, part, said) for part, facts in (("facts", n.facts), ("run", n.run))
                for f in facts for said in (f.label, f.value)]
        out += [(n.address, "port", said) for p in n.ports for said in (p.label, *p.names)]
        out += [(n.address, "record", r.label) for r in n.record]
    return out + [(b.address, "box", b.label) for b in graph.boxes]


@pytest.mark.parametrize("drawn", [_slab_paired, _flow_with_no_machine, _flow_after_a_mesh_ran],
                         ids=["the flowchart with a study in view", "the workflow with no machine",
                              "the workflow once a mesh ran"])
def test_no_word_a_card_the_inspector_or_the_job_chooser_reads_holds_an_identifier(request, here, drawn):
    """Fails if a word a card, the inspector or the job chooser reads holds an address, a digest or a key
    path — a node's address, a port's dotted key, an artifact type's key, or twelve hexadecimal digits in
    a row (web.md § 7.6: "No identifier stands in a text a person reads"; "An address or a digest travels
    only as data, for an action")."""
    folder = request.getfixturevalue("slab" if drawn is _slab_paired else "laplace")
    graph = drawn(folder).graph
    named = {n.address for n in graph.nodes if ":" in n.address} | \
            {p.name for n in graph.nodes for p in n.ports if "." in p.name} | \
            {t for n in graph.nodes for p in n.ports for t in p.accepts if "/" in t}
    digits = re.compile(r"[0-9a-f]{12}")
    found = [(where, part, said, held) for where, part, said in _read(graph)
             for held in [*(i for i in named if i in said), *digits.findall(said)]]
    assert graph.nodes and found == []


@pytest.mark.parametrize("drawn", ["slab", "laplace"], ids=["the flowchart with a study in view", "the workflow"])
def test_a_port_is_named_by_its_group_and_repeats_no_wire(request, here, drawn):
    """Fails if a port a group's wire leaves or reaches is not named by that group, or a port a wire
    leaves names where it flows, or a stage's port says any word (web.md § 7.6: "A port is named by its
    group"; "It repeats no wire"; "A stage's port shows its dot alone")."""
    folder = request.getfixturevalue(drawn)
    graph = (_slab_paired(folder) if drawn == "slab" else flow()).graph
    ports = {(n.address, p.name): (p.label, p.names) for n in graph.nodes for p in n.ports}
    if drawn == "slab":
        held, wanted = {}, {}
        for w in graph.wires:
            if w.source_port is not None:            # a port a wire leaves: named by its group, holding no name
                at = (w.source, w.source_port)
                held[at], wanted[at] = ports.get(at), (w.source_port if w.type == "group" else ports[at][0], [])
            if w.type == "group":                    # the port it reaches: named by the group, which it holds
                at = (w.target, w.target_port)
                held[at], wanted[at] = ports.get(at), (w.source_port, [w.source_port])
        assert any(w.type == "group" for w in graph.wires) and held == wanted
    else:
        assert ports and {(label, tuple(names)) for label, names in ports.values()} == {("", ())}


@pytest.mark.parametrize("swept, shared", [(None, 3), (sweep_side, None)],
                         ids=["the size sweep: one geometry", "a sweep of the side: a geometry each"])
def test_a_geometry_says_how_many_cases_meshes_take_from_it_where_two_or_more_do(laplace, here, swept, shared):
    """Fails if a geometry that two or more cases' meshes take from does not say how many among its facts,
    in `[shown]`'s words, or one that a single case takes from says it (workflow.md § 3: "A geometry that
    two or more cases' meshes take from says, among its facts, how many … One that a single case takes
    from says nothing of it")."""
    if swept is not None:
        swept(laplace)
    label = catalogue.stages(ctx()).shown.shared
    said = [[f.value for f in g.facts if f.label == label] for g in by_kind(flow())["geometry"]]
    assert said == ([[count(shared, "case")]] if shared else [[], [], []])


@pytest.mark.parametrize("drawn", ["slab", "laplace"],
                         ids=["two observables parts read the study", "a geometry for each side"])
def test_two_stages_of_one_kind_in_one_job_are_told_apart(request, here, drawn):
    """Fails if, in one job, two stages of one kind are called alike — an observe stage for each
    observables part reading the study, a geometry for each value of a swept side the script reads
    (web.md § 7.6: "Where its job holds several of its kind, the stage adds what tells it apart")."""
    folder = request.getfixturevalue(drawn)
    if drawn == "laplace":
        sweep_side(folder)
    graph = (flow(project="slab") if drawn == "slab" else flow()).graph
    label, kind = ({n.address: getattr(n, k) for n in graph.nodes} for k in ("label", "kind"))
    several = [b for b in graph.boxes if len({kind[m] for m in b.members}) < len(b.members)]
    assert several and [sorted({label[m] for m in b.members}) for b in several] == \
        [sorted(label[m] for m in b.members) for b in several]


# ------------------------------------------------------------------ identity (workflow.md § 4)

def ids() -> set[str]:
    """Every stage's address `study flow` forms for the Laplace demo in Elmer."""
    return {n.address for n in flow().graph.nodes}


def test_how_an_environment_is_installed_makes_no_stage_anew(laplace, here):
    """Fails if this machine's record listing another install fingerprint of an environment, one
    unknown, or not listing the environment at all, changes any stage's ID or refuses to form one
    (workflow.md § 4: "A stage is never made from … how its environment is installed (its install
    fingerprint …)"; ADR 0036 decision 2)."""
    first = ids()
    write_record("local", **{**SOLVED, "gmsh": "e" * 64})
    assert ids() == first
    write_record("local", **{**SOLVED, "gmsh": None})
    assert ids() == first
    write_record("local", postprocess=FINGERPRINT, absent=("gmsh",))
    assert ids() == first


def test_no_projects_package_makes_a_stage_anew(laplace, here):
    """Fails if a package a project lists — delivered to the environments its stages run in — or one
    another project lists, changes any stage's ID (workflow.md § 4: "A stage is never made from … the
    packages a project adds to it"; models.md § 2: "So no package makes a stage anew"; ADR 0036
    decision 2)."""
    first = ids()
    other = kit.copy_template(laplace.parent, "layered_capacitor", "slab")
    kit.packages_listed(other, '["shapely", "pint"]')
    assert ids() == first
    kit.packages_listed(laplace, '["shapely", "pint", { pip = "example-tool", module = "example_tool" }]')
    assert ids() == first


def test_an_edit_to_another_route_makes_no_stage_anew(laplace, here, definitions):
    """Fails if an edit to the route of Elmer's the study does not take — the levels the pass-through
    keeps of a 2-D mesh, for the mesh a component's script writes — or to a part of a mesher's
    declaration no stage reads — Gmsh's `description` — changes any stage's ID (workflow.md § 4: "A
    route is never among them"; "a change on another route makes no stage anew"; the parts of its
    tool's declaration it reads: "never its description or the programs it runs"; ADR 0036 decision
    2)."""
    first = ids()
    kit.rewrite(definitions / "meshers" / "given.toml", 'keeps = { 2 = ["body", "boundary", "two_below"]',
                'keeps = { 2 = ["body", "boundary"]')
    assert ids() == first
    kit.rewrite(definitions / "meshers" / "gmsh.toml", 'description = "Gmsh with its OpenCASCADE kernel"',
                'description = "Gmsh, with OpenCASCADE"')
    assert ids() == first


def test_an_edit_to_the_observe_programs_entry_makes_no_stage_anew(laplace, here, definitions, tmp_path):
    """Fails if changing the time limit of femkit's observe program — its entry in `programs.toml`, the
    time limit's one home — changes any stage's ID; or if the program, started
    from femkit's zip as a run starts it, does not refuse a function that runs past that limit,
    naming the observable (workflow.md § 4: the read's, a translate stage's and the observe stage's
    documents hold no time limit, "the observe and translate programs' time limit, each its
    `programs.toml` entry's `timeout`, is handed with the run. So an edit to femkit's time limit makes
    no observe or translate stage anew"; models.md § 5.2:
    "a call past the time limit. Its observe stage's run then fails, naming the observable")."""
    import subprocess
    import sys
    first = ids()

    def entry(d: dict) -> None:
        d["programs/runners/observing.py"]["timeout"] = 1
    kit.toml_changed(definitions / "programs.toml", entry)
    assert ids() == first
    work = tmp_path / "observe"
    work.mkdir()
    started = kit.staged("programs/runners/observing.py", work)
    (work / "observe.py").write_text("import time\n\n\ndef slow(case):\n    time.sleep(3)\n    return 1.0\n")
    persist.write_json(work / "shared.json", documents.make(documents.SHARED, shares=[]))
    persist.write_json(work / "observe.json", documents.make(
        documents.OBSERVE, observables={"slow": {"function": "slow", "type": "float", "unit": "V", "dims": {},
                                                 "line": None}},
        sets=[{"name": None, "defs": {}}], loop=[], solve="solve/x",
        attributes={"study": "potential_distribution", "point": {}, "engine": "elmer",
                    "part": "observables:midpoint_potential"}))
    persist.write_json(work / "attributes.json", documents.make(
        documents.ATTRIBUTES, file={store.SCHEMA: 3, "study": "potential_distribution", "point": "", "engine": "elmer",
                                    "part": "observables:midpoint_potential"},
        variables={"slow": {store.UNITS: "V", store.DECLARED_UNIT: "V", store.LONG_NAME: "slow"}}, coordinates={}))
    persist.write_json(work / "values.json", documents.make(documents.DEFS, sets=[{"name": None, "defs": {}}]))
    ran = subprocess.run([sys.executable, *started, "observe.py", "observe.json", "attributes.json", "values.json",
                          "values.nc", "returned.json", "shared.json"], cwd=work, capture_output=True, text=True,
                         timeout=60)
    assert ran.returncode == 0, ran.stderr
    (refused,) = documents.read(str(work / "returned.json"), "returned")["refused"]
    assert refused["what"] == "slow"
    assert kit.number_read(refused["why"]["values"]["limit"][0]["text"], "s") == 1


def stage_environments(project: Path) -> dict[tuple[str, str | None], set[str]]:
    """Each stage `study prep` wrote into the study's run folder here, by its kind and its engine, with
    the environment its request names (jobs.md § 2)."""
    out: dict[tuple[str, str | None], set[str]] = {}
    for record in sorted(run_folder(project).glob(f"*/*/{stage_file()}")):
        engine = made_of(record.parent)["record"].get("engine")
        out.setdefault((record.parent.parent.name, engine), set()).add(
            tomllib.loads((record.parent / "job.toml").read_text())["environment"])
    return out


def test_renaming_a_runs_record_of_what_it_took_changes_no_stage(laplace, here, definitions):
    """Fails if renaming a run's record of what it took, `shared.json`, in the run layer's catalogue
    changes any stage's ID — an observe stage's document naming it — rather than reaching the observe
    program as a placeholder, as every run record does (framework.md § 7.1: "No design-layer object
    holds a run fact"; workflow.md § 2.1)."""
    first = {n.address for n in flow().graph.nodes}
    kit.rewrite(definitions / "jobs" / "files.toml", 'name = "shared.json"', 'name = "took.json"')
    assert {n.address for n in flow().graph.nodes} == first


def test_moving_a_tool_is_one_name_in_the_table_and_changes_no_stage(laplace, here, definitions):
    """Fails if moving a tool — the read, from `postprocess` to `engine` in the run layer's table —
    changes any stage, its record or its ID, in either engine; or if `engine` is not the family of
    the engine the study is prepared for, the read's request naming `elmer` in Elmer and `ngsolve` in
    NGSolve; or if any other stage's request leaves the environment the table gives its tool; or if a
    stage's record holds an environment (jobs.md § 1.3: "Moving a tool is changing one name in this
    table. It changes no stage, no record and no stage ID"; "`engine`, a reserved name: the family of
    the engine the study is prepared for"; workflow.md § 4: "A stage's record holds no
    environment")."""
    def addresses() -> dict[str, set[str]]:
        return {e: {n.address for n in flow(engine=e).graph.nodes} for e in ("elmer", "ngsolve")}

    first = addresses()
    kit.toml_changed(definitions / "jobs" / "tools.toml", lambda d: d["kinds"]["read"].update(runs="engine"))
    assert addresses() == first
    for engine in first:
        assert prepped(engine=engine).ok()
    written = {str(p.relative_to(run_folder(laplace)).parent) for p in run_folder(laplace).glob(f"*/*/{stage_file()}")}
    assert written == {a.split("/", 1)[1] for found in first.values() for a in found}
    assert stage_environments(laplace) == {
        ("geometry", None): {"gmsh"}, ("mesh", "elmer"): {"gmsh"}, ("convert", "elmer"): {"elmer"},
        ("solve", "elmer"): {"elmer"}, ("read", "elmer"): {"elmer"}, ("observe", "elmer"): {"postprocess"},
        ("mesh", "ngsolve"): {"ngsolve"}, ("solve", "ngsolve"): {"ngsolve"}, ("read", "ngsolve"): {"ngsolve"},
        ("observe", "ngsolve"): {"postprocess"}}
    assert not [f for f in run_folder(laplace).glob(f"*/*/{stage_file()}") if "environment" in made_of(f.parent)["record"]]


def test_a_value_the_solve_is_handed_makes_it_anew_and_a_package_of_its_environment_does_not(laplace, here,
                                                                                              definitions):
    """Fails if a package added to the engine's environment's `[packages]` makes any stage anew; or
    if a changed fact of its `engine.toml` — a default every input is handed, Elmer's output level —
    leaves the solve as it was, or is said otherwise than as what its engine's writer is handed
    (workflow.md § 4: the solve's writer input, "every value its engine's `write` is handed that can
    change"; "Why a stage is made anew is said"; ADR 0036 decision 2)."""
    from femkit.workflow import identity
    elmer = definitions / "environments" / "elmer.toml"
    first = ids()
    kit.rewrite(elmer, "[packages]\nconda = [", '[packages]\nconda = ["tqdm", ')
    assert ids() == first

    def solves() -> dict[str, identity.Record]:
        folder = laplace / "runs" / "potential_distribution" / "local" / "solve"
        return {f.name: identity.read(kit.ctx(), f).value.record for f in folder.iterdir()}

    prepped()
    before = solves()
    kit.rewrite(definitions / "engines" / "elmer" / "engine.toml", 'keyword = "Max Output Level", value = 6,',
                'keyword = "Max Output Level", value = 7,')
    prepped()
    after = {k: v for k, v in solves().items() if k not in before}
    paired = [(o, n) for o in before.values() for n in after.values() if o.takes_from == n.takes_from]
    assert len(paired) == len(before) == 3
    files = catalogue.stages(kit.ctx()).kinds["solve"].documents
    assert {tuple(map(str, identity.differs(o, n, files))) for o, n in paired} == {("the values femkit hands the engine",)}


def test_a_record_of_this_machine_by_another_name_is_this_machines_and_names_the_same_stages(
        laplace, tmp_path, manager, workstation):
    """Fails if, on a cluster whose own record `cluster-a` lies beside `local` — each written there
    by `job probe --write` — the stages prepped for `cluster-a` are other stages than `local`'s, or a
    later `study flow` or `study prep` with no `--machine` reads or writes another run folder than
    `runs/<study>/cluster-a/`, the one whose copy of its machine's record names this machine — a
    `local/` made beside it; or, once a second run folder names this machine, a command with no
    `--machine` is not refused `machine-unchosen`, naming both, with a step for each — prep refused,
    `study flow` drawing the stages with that refusal as its warning (jobs.md § 1: "On the machine a
    run folder was prepared for, it is found by its machine's identity, never by the record's name
    here"; "Where two run folders' copies name this machine's identity, a command not given
    `--machine` is refused, `machine-unchosen`, naming both, with a step for each"; § 9.3; workflow.md
    § 4: the same stage on every machine; § 7: `study flow` carries the machine step's refusal as a
    warning)."""
    kit.apply("config.init", no_preamble=True, command="source activate", cuda_architectures=["80"])
    for name in SOLVED:
        kit.installed(name)
    kit.apply("job.probe", write=True)
    kit.apply("job.probe", write=True, name="cluster-a")
    prepped(machine="cluster-a")
    result, there = flow(), flow(machine="cluster-a")
    assert result.machine == "cluster-a" and result.graph.nodes
    assert [(n.address, n.state) for n in result.graph.nodes] == [(n.address, n.state) for n in there.graph.nodes]
    assert {(n.kind, n.state) for n in there.graph.nodes} == {
        ("geometry", "not_run"), *((k, "waiting" if k in WAITING else "not_run")
                                   for k in ("mesh", "convert", "solve", "read", "observe"))}
    assert prepped().machine == "cluster-a"
    runs_ = laplace / "runs" / "potential_distribution"
    assert sorted(p.name for p in runs_.iterdir()) == ["cluster-a"]
    prepped(machine="local")                                  # a second run folder naming this machine
    with kit.refused(Unstated, "machine-unchosen", "--machine") as caught:
        prepped()
    assert [(a.call.operation, a.call.request.get("machine")) for a in caught.value.next] == [
        ("study.prep", "cluster-a"), ("study.prep", "local")]
    drawn = flow()
    (warned,) = [i for i in drawn.issues if i.code == "machine-unchosen"]
    assert drawn.graph.nodes and drawn.machine is None
    assert [(a.call.operation, a.call.request.get("machine")) for a in warned.next] == [
        ("study.flow", "cluster-a"), ("study.flow", "local")]


# ------------------------------------------------------------------ the engine and its plan (workflow.md §§ 2.2, 2.3, 7)

def no_input(result) -> list[tuple]:
    """Each `no-input` among a result's findings: its file, key and severity."""
    return [(i.file, i.key, i.severity) for i in result.issues if i.code == "no-input"]


def refused_for_the_engine(engine: str) -> Refused:
    """`study prep --engine` of the Laplace square's study, planned: refused, `has-findings`, carrying
    one error, `no-input`, at the study's `mesh`, naming the engine — nothing written."""
    with kit.refused(Refused, "has-findings", "study:potential_distribution:mesh") as caught:
        kit.planned("study.prep", project="laplace_square", study="potential_distribution", engine=engine)
    (found,) = [i for i in caught.value.issues if i.code == "no-input"]
    assert (found.file, found.key, found.severity) == ("studies/potential_distribution.toml", "mesh", "error")
    assert engine in kit.apart(found.sentence)
    return caught.value


@pytest.mark.parametrize("verb", sorted(NAMING_WHO_SOLVES))
def test_an_engine_no_definition_declares_is_refused_with_the_one_it_may_mean(laplace, here, verb):
    """Fails if a command naming who solves — `study prep`, `study flow`, `result show`, `result
    compare` — given an engine no engine environment declares — a tool's, `gmsh`, or a slip, `elmr`,
    beside one that is, for `result compare` — is not refused, `UsageError` · `no-such-engine`, before
    anything is written, its message naming the closest it may mean, its next steps that command with
    each way of completing its engine field from the engines that can solve the study — Elmer and
    NGSolve, each; for `result compare`, the pair of them, the engine named kept (workflow.md § 7;
    models.md § 11.1)."""
    slip, tool = (["elmr", "ngsolve"], ["gmsh", "elmer"]) if verb == COMPARING else ("elmr", "gmsh")
    with kit.refused(UsageError, "no-such-engine") as caught:
        NAMING_WHO_SOLVES[verb](verb, project="laplace_square", study="potential_distribution", engine=slip)
    assert kit.apart(caught.value.sentence, "meant") == ["elmer"]
    assert [(a.call.operation, a.call.request["engine"]) for a in caught.value.next] == (
        [(verb, ["elmer", "ngsolve"])] if verb == COMPARING else [(verb, "elmer"), (verb, "ngsolve")])
    with kit.refused(UsageError, "no-such-engine"):
        NAMING_WHO_SOLVES[verb](verb, project="laplace_square", study="potential_distribution", engine=tool)
    assert not (laplace / "cases").exists()


def test_a_component_that_writes_its_own_mesh_takes_the_pass_through_its_engines_plan_routes_it_by(laplace, here):
    """Fails if a component whose contract declares its own mesh does not give the study a mesh
    stage of the pass-through, the route Elmer's plan declares for such a mesh, reading the geometry
    stage's mesh alone — the geometry asked for the mesh — and never its `groups.json`, and a
    conversion after it; or the study's mesh has no input (workflow.md §§ 2.2, 2.3: "a
    **pass-through** takes the mesh the person's script wrote"; geometry.md § 5: "The pass-through
    takes each promised group's dimension from the recipe document it is handed, never from
    `groups.json`"; mesh.md § 3)."""
    kit.rewrite(laplace / "components" / "square" / "component.toml", "[groups]",
                "[outputs]\nmesh = { order = 2 }\n\n[groups]")
    result = flow()
    stages = by_kind(result)
    (geometry,) = stages["geometry"]
    assert {p.name for p in geometry.ports} == {"output", "groups", "brep", "mesh"}
    assert stages["mesh"] and len(stages["convert"]) == len(stages["mesh"])
    meshes = {m.address for m in stages["mesh"]}
    assert {(w.source_port, w.type) for w in result.graph.wires if w.target in meshes} == {("mesh", "mesh/msh-2.2")}
    assert not no_input(result)


def test_a_study_whose_component_meshes_itself_is_refused_in_ngsolve_where_no_route_makes_its_mesh(
        laplace, here, definitions):
    """Fails if a study whose component writes its own mesh preps in NGSolve with NGSolve's route from
    a component's own mesh left out, rather than being refused `no-input` at the study's `mesh`; its
    next step is the prep in Elmer (definitions.md § 4: "No stage then makes that mesh, so a study
    whose components write their own is refused at prep in that engine, `no-input` at the study's
    `mesh`")."""
    kit.elmer_alone(laplace, definitions)
    refusal = refused_for_the_engine("ngsolve")
    assert [(a.call.operation, a.call.request.get("engine")) for a in refusal.next] == [("study.prep", "elmer")]
    assert not (laplace / "runs").exists() and not (laplace / "cases").exists()


def _other_physics(project: Path) -> None:
    """A physics no study uses, whose file does not load: an error on a part the study does not use."""
    (project / "physics" / "other.toml").write_text("kind = \n")


def _spare_takes_two(project: Path) -> None:
    """The small test project's `spare`, which serves no study, its function taking two arguments: an
    error on a translator no part needs (`kit.translators`)."""
    kit.rewrite(project / "translators" / "spare" / "translate.py", "def translate(source):",
                "def translate(source, extra):")


@pytest.mark.parametrize("project, broken, subject", [
    ("laplace", _other_physics, "physics:other"),
    ("translated", _spare_takes_two, "translator:spare@translate.py"),
], ids=["a physics no study uses", "a translator serving no study"])
def test_while_an_error_stands_no_reader_offers_a_parts_next_step(request, project, broken, subject):
    """Fails if `project check`, `project graph`, `study list` or `case list` offers a part's next
    step — a study's prep — while an error stands anywhere in the project, here on a part the study
    does not use, or on a translator serving no study, so prep could still make its cases: the
    findings, in the chain's order, come first, the first error is the next step, and one filter keeps
    the parts' steps out of every reader; without an error, each offers them, `study prep` of each
    study whose cases prep can make, from the part table's rows (projects.md § 8: "A study that is
    `complete` offers `study prep` when prep can make its cases"; "`project check`, `study list`,
    `case list` and the project's graph fill their `next` from those rows"; "While any part has an
    error, no part's next step is offered"; models.md § 11.2; workflow.md § 2.4: "One that serves no
    study stops no prep")."""
    folder = request.getfixturevalue(project)
    readers = ("project.check", "study.list", "case.list", "project.graph")

    def offered() -> dict[str, list[tuple[str, dict]]]:
        steps = {name: kit.run(name, project="laplace_square").next for name in readers[:3]}
        graph = kit.run("project.graph", project="laplace_square").graph
        steps["project.graph"] = [a for n in graph.nodes for a in n.actions]
        return {name: [(a.call.operation, a.call.request) for a in held] for name, held in steps.items()}

    assert offered() == dict.fromkeys(readers, [
        ("study.prep", {"project": "laplace_square", "study": "potential_distribution"})])
    broken(folder)
    checked = kit.run("project.check", project="laplace_square")
    assert (checked.issues[0].severity, checked.issues[0].subject) == ("error", subject)
    assert [(s.name, s.makes) for s in kit.run("study.list", project="laplace_square").studies] == [
        ("potential_distribution", True)]
    assert offered() == dict.fromkeys(readers, [])
    assert not [b for b in checked.report.blocks if isinstance(b, view.Next)]


# ------------------------------------------------------------------ study prep (workflow.md §§ 5, 7)

def prepped(project: str = "laplace_square", study: str = "potential_distribution", **more):
    return kit.apply("study.prep", project=project, study=study, **{"engine": "elmer", **more})


def nexts(outcome) -> list[actions.Action]:
    """The next steps an outcome's report gives."""
    return [a for b in outcome.report.blocks if isinstance(b, view.Next) for a in b.actions]




def test_study_prep_writes_the_cases_then_the_stages_then_the_jobs_in_its_steps_order(laplace, here):
    """Fails if `study prep` of a study with nothing written does not, in one command, write its
    cases, each stage its cases need and the jobs that make them — its plan's steps the cases'
    first, then the stages', then the jobs', each step's own deciding within what the ones before
    it fixed (workflow.md § 7: "Its steps run in this order. Each decides within what the ones
    before it fixed"; ADR 0022 decisions 1–2): the geometry job, `geometry`, and one for each case,
    named by its case's label and the engine (§ 7, step 6; jobs.md § 1.2)."""
    _, plan, _ = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    order = ["stages" if s.id.startswith("jobs:stage:") else s.id.partition(":")[0] for s in plan.steps]
    assert order == sorted(order, key=["cases", "stages", "jobs"].index) and set(order) == {"cases", "stages", "jobs"}
    assert not (laplace / "cases").exists() and not (laplace / "runs").exists()
    outcome = prepped()
    assert outcome.ok() and len(outcome.added) == 3 and outcome.kept == [] and outcome.machine == "local"
    assert len(list((laplace / "cases" / "potential_distribution").iterdir())) == 3
    assert {r.state for r in outcome.stages} == {"to_prep", "waiting"}
    assert sorted(Path(s).name for s in sequences(outcome)) == [
        "geometry", "size-0.025m-elmer", "size-0.05m-elmer", "size-0.1m-elmer"]


def test_study_prep_writes_each_stage_through_the_one_writer_from_its_templates(laplace, here):
    """Fails if a geometry stage's folder is not named by its ID — the SHA-256 of its `stage.json`'s
    record with its shape number — or its record holds anything of femkit's code, an install, a
    project's packages or a plan, or of an engine; or its values document does not hand the script
    exactly what it reads, each length as `defs.frame.<name>` in the frame's unit, and nothing else,
    nor the mesh's recipe its size in it; or a mesh stage does not take the geometry it reads from
    the folder that made it (workflow.md § 4: "Its **stage ID** is the SHA-256 of the canonical JSON
    of that list together with the record's shape number"; "A geometry stage holds nothing of an
    engine"; translation.md § 9: "A stage is handed only what its scripts read"; geometry.md § 2;
    jobs.md § 2)."""
    sweep_side(laplace)
    kit.rewrite(laplace / "components" / "square" / "component.toml", 'unit = "m"', 'unit = "cm"')
    outcome = prepped()
    assert outcome.ok()
    runs_ = laplace / "runs" / "potential_distribution" / "local"
    geometries = sorted((runs_ / "geometry").iterdir())
    assert len(geometries) == 3
    g = geometries[0]
    made = made_of(g)["record"]
    assert persist.canonical_sha256({"schema": made_of(g)["schema"], "record": made}) == g.name
    assert made["engine"] is None and not {"fingerprint", "programs", "packages", "route"} & set(made)
    handed = [documents.read(str(g / "values.json"), documents.DEFS)["sets"] for g in geometries]
    assert all(len(h) == 1 and set(h[0]["defs"]) == {"frame"} and set(h[0]["defs"]["frame"]) == {"side"}
               for h in handed)                                        # what the script reads, and nothing else
    sides = sorted(h[0]["defs"]["frame"]["side"] for h in handed)
    assert sides == [100.0, 200.0, 300.0]                             # 1 m, 2 m and 3 m, in the frame's cm
    contract = json.loads((g / "contract.json").read_text())
    assert contract["groups"] == {"domain": 2, "left": 1, "right": 1, "sides": 1} and contract["mesh"] is None
    (m,) = [p for p in (runs_ / "mesh").iterdir()
            if {t["id"] for t in made_of(p)["record"]["takes_from"].values()} == {g.name}]
    assert made_of(m)["record"]["engine"] == "elmer"
    mreq = tomllib.loads((m / "job.toml").read_text())
    assert mreq["shares"] == [{"folder": f"../../geometry/{g.name}", "file": "geometry.xao"}]
    recipe = json.loads((m / "recipe.json").read_text())
    assert recipe["size"] == 10.0 and recipe["order"] == 1          # 0.1 m, in the frame's cm


def test_ngsolves_prep_writes_its_tables_and_solve_entry_into_the_solve_and_its_parser_alone_into_the_read(
        laplace, here):
    """Fails if `study prep --engine ngsolve` does not write each solve's folder as its run needs it to
    run on its own — the case's tables as femkit rendered them, its command NGSolve's solve entry on
    them and the run's messages, its check NGSolve's parser handed the run's log and messages, the
    solve entry with every module its chain reaches, femkit's main loop and NGSolve's library and
    module among them, its mesh Netgen's and the geometry's shapes, shared by their fixed names — or
    writes the main loop into the read's folder, whose program is the parser alone (workflow.md § 2.1:
    "that command names its solve entry as `{solve}`"; "A stage carries only the programs its own
    commands name"; translation.md § 12.5: "the solve's chain, from its entry, reaches every module its
    run needs"; framework.md § 1)."""
    import zipfile
    outcome = prepped(engine="ngsolve")
    assert outcome.ok()
    runs_ = laplace / "runs" / "potential_distribution" / "local"
    solve = sorted((runs_ / "solve").iterdir())[0]            # one case's: each solves the same tables
    req = tomllib.loads((solve / "job.toml").read_text())
    assert req["environment"] == "ngsolve"
    assert req["command"] == ["{python}", "{zip}", "programs/engines/ngsolve/solve.py", "tables.toml", "messages.jsonl"]
    assert req["check"] == ["{python}", "{zip}", "programs/engines/ngsolve/parser.py", "status", "parameters.json",
                            "run.log", "messages.jsonl", "status.json", "checked.json", "outputs.json", "nodes.npz"]
    assert {"programs/engines/ngsolve/solve.py", "programs/engines/ngsolve/parser.py"} <= set(req["programs"])
    assert "tables.toml" in req["inputs"] and req["outputs"] == ["nodes.npz", "status.json"]
    assert [s_["file"] for s_ in req["shares"]] == ["mesh.vol", "report.json", "geometry.brep", "groups.json"]
    copied = [n.removeprefix("femkit/") for n in zipfile.ZipFile(solve / files().name("zip")).namelist()]
    entry, main = "programs/engines/ngsolve/solve.py", "programs/engines/program/main.py"
    assert {entry, main, "programs/engines/ngsolve/femkit_ngsolve.py", "programs/engines/program/tables.py",
            "programs/engines/ngsolve/formulations/electrostatics.py", "programs/engines/reporting.py",
            "programs/engines/ngsolve/parser.py", "programs/engines/program/status.py",
            "programs/engines/program/read.py"} <= set(copied)
    tables_ = tomllib.loads((solve / "tables.toml").read_text())
    assert tables_["case"]["mesh"] == "mesh.vol" and tables_["steps"]["potential"]["electrostatics"]["unknown"] == "potential"
    read = sorted((runs_ / "read").iterdir())[0]
    rreq = tomllib.loads((read / "job.toml").read_text())
    assert "programs/engines/ngsolve/parser.py" in rreq["programs"] and entry not in rreq["programs"]
    assert not {entry, main} & {n.removeprefix("femkit/") for n in zipfile.ZipFile(read / files().name("zip")).namelist()}


@pytest.mark.parametrize("own", [False, True], ids=["from-the-geometry", "the-components-own-mesh"])
def test_an_ngsolve_solve_is_handed_its_meshs_order_and_the_geometrys_shapes_where_its_route_gives_them(
        laplace, here, own):
    """Fails if prep for NGSolve from the geometry does not hand the solve the geometry's shapes,
    taken from the run its mesh was made from as it takes `groups.json`, and the recipe's geometry
    order; or if, from a mesh the component's script writes, it hands the shapes, or another order
    than the one the component declares (translation.md § 4: "femkit hands each of its own values the
    engine has a row of and the case has"; § 12.1; workflow.md § 2.1, a `route` input "taken where
    that stage writes or gives a file of the role")."""
    kit.rewrite(laplace / "mesh" / "uniform.toml", "order = 1", "order = 2")
    if own:
        kit.rewrite(laplace / "components" / "square" / "component.toml", "[groups]",
                    "[outputs]\nmesh = { order = 1 }\n\n[groups]")
    kit.rewrite(laplace / "studies" / "potential_distribution.toml", "values = [0.1, 0.05, 0.025]", "values = [0.1]")
    outcome = prepped(engine="ngsolve")
    assert outcome.ok(), outcome.issues
    artifacts = catalogue.artifacts(ctx())
    brep, groups_file = artifacts["geometry/brep"].file, artifacts["geometry/groups"].file
    (case,) = outcome.points
    solve = next(Path(s.folder) for s in kit.run("case.show", project="laplace_square", case=case).stages
                 if s.stage.split()[0] == "solve")
    shares = {s.file: s for s in runs.request_of(ctx(), solve).shares}
    written = tomllib.loads((solve / "tables.toml").read_text())["case"]
    if own:
        assert brep not in shares and tables.SHAPES not in written, (shares, written)
        assert written[tables.GEOMETRY_ORDER] == 1
    else:
        shapes, groups = shares[brep], shares[groups_file]
        assert (shapes.folder, shapes.takes_from) == (groups.folder, groups.takes_from)
        assert (written[tables.GEOMETRY_ORDER], written[tables.SHAPES]) == (2, shapes.in_run)


@pytest.mark.parametrize("engine, unit, per", [("ngsolve", "F/mm", 1000), ("elmer", "F/m", 1)])
def test_a_study_drawn_in_mm_hands_ngsolve_each_value_per_mm_and_elmer_per_metre(laplace, here, engine, unit, per):
    """Fails if prep, for a study whose component is drawn in mm, hands NGSolve, which takes lengths
    `drawn`, the vacuum permittivity in another unit than F/mm, 1000 times smaller than in F/m; or
    Elmer, which takes them `scaled`, in another than F/m; or either a coordinates' scaling other than
    0.001, from mm to metres (translation.md § 6.4: "`drawn`: every value goes in its row's unit with
    each metre in that unit read as your drawn unit"; § 4, `scaling`)."""
    kit.rewrite(laplace / "components" / "square" / "component.toml", 'unit = "m"', 'unit = "mm"')
    assert prepped(engine=engine).ok()
    solve = sorted((run_folder(laplace) / "solve").iterdir())[0]
    (given,) = made_of(solve)["record"]["documents"]["writer_input"]
    values = {v["handle"]: v for line in given["lines"] for v in line["values"]}
    eps0 = values["constant:vacuum_permittivity"]
    assert (eps0["unit"], values["scaling"]["value"]) == (unit, 0.001)
    assert eps0["value"] == pytest.approx(8.8541878188e-12 / per, rel=1e-12)


def test_study_prep_holds_every_folder_it_writes_carries_each_jobs_fit_and_offers_the_first_jobs_launch(
        laplace, here):
    """Fails if `study prep`'s plan does not name every folder it writes or prepares — the project,
    each stage folder and each job folder — so the runner holds each; or each job's fit, planned in
    memory before anything is written, is not in its plan and carried to its outcome; or its next
    steps are not both ways to run the geometry job alone — `job launch` of its folder by its full
    path, and `bash job.sh` in that folder — each case's job's first stage waiting on it (workflow.md
    § 7: "Its plan names what it holds while it runs: the project, and every folder it writes or
    prepares"; "It shows every folder it would write, every job's fit"; "A job whose first open stage
    waits on another job's is offered no launch yet"; jobs.md §§ 1.2, 3)."""
    _, plan, _ = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    assert "fit" in {i.code for i in plan.issues}
    outcome = prepped()
    runs_ = laplace / "runs" / "potential_distribution" / "local"
    stages = [f for kind in ("geometry", "mesh", "convert", "solve", "read", "observe") for f in (runs_ / kind).iterdir()]
    jobs = list((runs_ / "jobs").iterdir())
    assert set(plan.subjects) == {kit.opened(laplace).project.subject, *(runs.subject(f) for f in [*stages, *jobs])}
    assert "fit" in {i.code for i in outcome.issues}
    geometry = meshing(outcome)
    assert [(a.call.operation, a.call.request, a.on) for a in nexts(outcome) if a.call is not None] == [
        ("job.launch", {"job": geometry}, None)]
    assert [a.shell for a in nexts(outcome) if a.call is None] == [f"cd {geometry} && bash {files().name('job_script')}"]


def test_preps_plan_carries_the_report_its_outcome_shows_every_value_stage_and_folder_used_and_left_included(
        laplace, here):
    """Fails if `study prep`'s plan — its preview: `--dry-run`, the page's Preview — does not carry the
    report its outcome would show, built by the outcome's own code: each case with every value of its
    point, each stage with what prep does to it and its folder — one it leaves to the job that has
    it too, for which the plan holds no step — and each job with its stages (workflow.md § 7:
    "`--dry-run` is the preview: the report its outcome would show, carried by its plan"; "It shows
    every value, and every stage with what prep would do to it, used and left ones included"; api.md
    § 3: `report`; jobs.md § 1.2)."""
    op, plan, c = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    outcome = op.apply(plan, c)
    foreseen, done = plan.report.blocks, [b for b in outcome.report.blocks if not isinstance(b, view.Next)]
    assert len(foreseen) == len(done) and foreseen[1] == done[1]            # what each kind stands at
    assert foreseen[3:] == done[3:]                                         # its first line and cases: tenses apart
    assert [(r["id"], r["point"]) for r in foreseen[2].rows] == [(r["id"], r["point"]) for r in done[2].rows]
    cells = [row for b in plan.report.blocks if isinstance(b, view.Table) for row in b.rows]
    points = {row["point"] for row in cells if "point" in row}
    assert points == {f"mesh:uniform:size = {s}" for s in ("0.1 m", "0.05 m", "0.025 m")}
    staged = {row["stage"]: row for row in cells if "stage" in row}
    assert len(staged) == 16 and all(row["folder"] and tasks()["write"] in row["does"] for row in staged.values())
    jobs = {Path(row["job"]).name: row["stages"] for row in cells if "job" in row}
    assert jobs == {"geometry": "1", **{f"size-{s}-elmer": "5" for s in ("0.1m", "0.05m", "0.025m")}}
    _, again, _ = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    left = {row["stage"]: row["does"] for b in again.report.blocks if isinstance(b, view.Table) for row in b.rows
            if "stage" in row}
    assert again.steps == () and left.keys() == staged.keys()


def test_the_preview_says_what_prep_is_to_write_never_that_it_was_written(laplace, here):
    """Fails if the outcome `study prep`'s plan foresees — its preview: `--dry-run`, the page's
    Preview — is not `planned`, or its cases' rows say a case was written before anything is; or
    the outcome of its apply is not `done`, its cases' rows saying them written now (api.md § 2.3:
    "`planned`: the outcome a plan foresees, nothing written"; workflow.md § 7)."""
    def written(report: view.Report) -> set[str]:
        return {row["written"] for b in report.blocks if isinstance(b, view.Table) and b.columns[0].key == "id"
                for row in b.rows}

    op, plan, c = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    assert op.impl.outcome(plan, c).status == "planned" and written(plan.report) == {"to write"}
    assert not (laplace / "cases").exists()
    outcome = op.apply(plan, c)
    assert outcome.status == "done" and written(outcome.report) == {"now"}


def test_a_second_prep_with_nothing_to_write_plans_no_step_asks_nothing_and_writes_nothing(laplace, here):
    """Fails if a second `study prep`, nothing changed since the first, plans a step, asks anything
    or writes any file — a case, a stage, a second job — rather than keeping every case it wrote,
    and offering the launches the first offered (workflow.md § 7: "When prep runs again, it writes
    only what the study's parts now make anew, and says the rest is there"; "A prep with nothing to
    write says so, and asks nothing")."""
    launches = lambda outcome: [a.call.request["job"] for a in nexts(outcome)
                                if a.call is not None and a.call.operation == "job.launch"]
    first = prepped()
    written = {**kit.tree(laplace / "runs"), **kit.tree(laplace / "cases")}
    _, plan, _ = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    assert plan.steps == () and plan.asks == ()
    again = prepped()
    assert {**kit.tree(laplace / "runs"), **kit.tree(laplace / "cases")} == written
    assert again.added == [] and len(again.kept) == 3
    assert launches(again) == launches(first) and launches(first)


#: The Laplace study's statement of its meshing resources, as the template writes it, to its wall
#: (models.md § 5.1).
MESHING = (f'[meshing.resources]\n# {described(Resources.model_fields["ranks"])}\nranks = 1\n'
           f'# {described(Resources.model_fields["threads"])}\nthreads = 1\n'
           f'# {described(Resources.model_fields["gpus"])}\ngpus = 0\n'
           f'# {described(Resources.model_fields["wall"])}\nwall = "00:05:00"')






def outputs(result, stage: str | None = None) -> dict[tuple[str, str], view.GraphPort]:
    """Each output port of the graph's stages — of ``stage`` alone, given one — by its stage's
    address and its name."""
    return {(n.address, p.name): p for n in result.graph.nodes if stage in (None, n.address) for p in n.ports
            if p.side == "out"}


def cases(result) -> list[view.Box]:
    """The graph's case boxes."""
    return [b for b in result.graph.boxes if b.kind == "case"]


def test_study_flow_shows_a_finished_stages_outputs_and_the_lines_that_open_them(laplace, here):
    """Fails if `study flow` does not show, on each output port of a stage whose newest run finished,
    its file in that run with, for a type opened in an environment, one shell line entering that
    environment on the target as its record says, then opening the file, and for one femkit opens
    no way, the file alone; or shows a file of a stage not finished (workflow.md § 8: "A view opened
    with a tool is a `shell` action … that carries the entry lines of the environment"; "A view
    outside femkit names the file alone"; web.md § 7.6: "For a stage's output, `file` is its path in
    its newest run, which must be finished, and `actions` is the lines that open it")."""
    prepped()
    (geometry,) = by_kind(flow())["geometry"]
    run = kit.finished_run(kit.folder_of(geometry))
    result = flow()
    assert {n.state for n in by_kind(result)["geometry"]} == {"finished"}
    shown = outputs(result, geometry.address)
    xao, groups = shown[(geometry.address, "output")], shown[(geometry.address, "groups")]
    assert (xao.accepts, groups.accepts) == (["geometry/xao"], ["geometry/groups"])
    assert (xao.file, groups.file) == (str(run / "geometry.xao"), str(run / "groups.json"))
    assert [a.shell for a in xao.actions] == [
        'eval "$(/x/bin/conda shell.bash hook)" && conda activate femkit-gmsh && gmsh ' + str(run / "geometry.xao")]
    assert groups.actions == []
    assert all(p.file is None and not p.actions for (stage, _), p in outputs(result).items()
               if stage != geometry.address)


def test_the_line_that_opens_an_output_enters_by_the_machines_preamble_then_its_activation(laplace, here):
    """Fails if the line that opens a finished stage's output enters its environment otherwise than
    a run script does — the target's preamble, verbatim, then its activation of the environment by its
    name with the manager —
    leaving the preamble out (workflow.md § 8: "the machine's preamble, then the activation,
    written by the one writer"; jobs.md § 4)."""
    kit.apply("config.set", key="activation.preamble", value=["module load y"])
    write_record("local", **SOLVED)
    prepped()
    (geometry,) = by_kind(flow())["geometry"]
    run = kit.finished_run(kit.folder_of(geometry))
    (line,) = outputs(flow(), geometry.address)[(geometry.address, "output")].actions
    assert line.shell == ('module load y && eval "$(/x/bin/conda shell.bash hook)" && conda activate femkit-gmsh && '
                          f"gmsh {run / 'geometry.xao'}")


def test_what_prep_does_to_a_stage_is_the_stage_tables_tasks_each_where_its_guard_holds(laplace, here,
                                                                                         definitions):
    """Fails if what `study prep` does to a stage is decided otherwise than by the stage table, or said
    otherwise than in the table's own sentence of each task, in its plan's steps and its outcome's rows:
    among a state's tasks, those whose guard, its `when` over the stage's facts, holds — a mesh made
    anew while the geometry it takes from, in another job, has not run, written and prepared, as
    shipped, and not prepared once `prepare` is guarded by `not waits` too; past its own states, the
    tasks its state is given — a finished geometry used, never made again, with no step in the plan,
    as shipped, and left once the table gives `finished` `leave` (jobs.md § 5.5: "What `study prep`
    does to a stage is the table's `[tasks]`, each with its own sentence, which prep's plan and
    outcome say"; "no code decides by a state's name"; core.md § 7: "What code does in a state is
    never an action: it is a task")."""
    own = tasks()
    table = definitions / "states" / "stage.toml"

    def said() -> tuple[dict[str, str], list[str]]:
        """What prep's plan says it does to each stage, by its address, and the ID of each plan step."""
        _, plan, _ = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
        rows = {row["stage"]: row["does"] for b in plan.report.blocks if isinstance(b, view.Table) for row in b.rows
                if "stage" in row}
        return rows, [s.id for s in plan.steps]

    _, plan, _ = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    made = ", ".join(own[t] for t in ("write", "prepare"))
    assert all(s.describe.endswith(": " + made) for s in plan.steps if s.id.startswith("jobs:stage:"))
    outcome = prepped()
    assert {tuple(r.does) for r in outcome.stages} == {("write", "prepare")}
    assert all(r.describe == [own[d] for d in r.does] for r in outcome.stages)
    kit.rewrite(laplace / "mesh" / "uniform.toml", *kit.GROWTH)
    meshes = lambda: {d for stage, d in said()[0].items() if stage.split("/")[-2] == "mesh"}
    assert meshes() == {made}
    kit.rewrite(table, 'describe = "prepares it"\nwhen = "changed"\n',
                'describe = "prepares it"\nwhen = "changed and not waits"\n')
    assert meshes() == {own["write"]}
    (geometry,) = by_kind(flow())["geometry"]
    kit.finished_run(kit.folder_of(geometry))
    rows, steps = said()
    assert rows[geometry.address] == own["use"] and not [s for s in steps if geometry.address in s]
    kit.rewrite(table, 'finished = ["use", "refresh"]', 'finished = ["leave"]')
    assert said()[0][geometry.address] == own["leave"]


# ------------------------------------------------------------------ prep run again (workflow.md §§ 5–7)


def test_a_job_whose_first_stage_waits_on_another_jobs_is_offered_no_launch_its_next_step_that_jobs(laplace, here):
    """Fails if, the recipe changed while the job that holds the meshes' source — the geometry — is not
    launched yet, the new meshes read other than `waiting`, or prep offers the launch of the job they
    are in before that source is made, rather than the launch of the job that has it (workflow.md
    § 7: "A job whose first open stage waits on another job's is offered no launch yet"; "Its next
    step is that job's"; jobs.md § 5.5: "a stage it takes from, in another job, has no finished newest run |
    `waiting`")."""
    first = prepped()
    kit.rewrite(laplace / "mesh" / "uniform.toml", *kit.GROWTH)
    again = prepped()
    meshes = [r for r in again.stages if r.stage.split("/")[-2] == "mesh"]
    assert again.ok() and len(meshes) == 3 and {r.state for r in meshes} == {"waiting"}
    assert {n.state for n in flow().graph.nodes if n.kind == "mesh"} == {"waiting"}
    assert [(a.call.operation, a.call.request["job"]) for a in nexts(again) if a.call is not None] == [
        ("job.launch", meshing(first))]


def test_a_finished_jobs_box_carries_the_line_its_job_ends_with(laplace, here):
    """Fails if the box of a job every stage of which finished does not carry the line its job ends
    with: the geometry job's, both ways to launch each case's job; a case's job's, `result show` of
    the study — so Runs offers nothing to do once a job is done (web.md § 7.6, `Box`: "its ended line
    among them once every stage finished"; jobs.md § 1.2, "The next step is written in"; § 5.5, the
    job table's `finished` row: "its next line")."""
    outcome = prepped()
    geometry = meshing(outcome)
    case_jobs = sorted(j for j in sequences(outcome) if j != geometry)
    for n in by_kind(flow())["geometry"]:
        kit.finished_run(kit.folder_of(n))
    shared, *rest = sorted(flow().graph.boxes, key=lambda b: b.kind != "shared")
    for member in rest[0].members:
        kit.finished_run(kit.folder_of(next(n for n in flow().graph.nodes if n.address == member)))
    boxes = {b.address: b for b in flow().graph.boxes}
    said = lambda b: sorted((a.call.operation, a.call.request.get("job")) if a.call is not None else ("shell", a.shell)  # noqa: E731
                            for a in boxes[b.address].actions)
    assert (said(shared), said(rest[0])) == (
        sorted([*(("job.launch", j) for j in case_jobs),
                *(("shell", f"cd {j} && bash {files().name('job_script')}") for j in case_jobs)]),
        [("result.show", None)])




def test_prep_writes_a_job_not_launched_yet_again_when_the_studys_meshing_resources_changed(laplace, here):
    """Fails if, the study's meshing resources changed while its geometry job is not launched yet, a
    second prep leaves that job's request stating the old ones — so the job would run with what the
    study no longer states — rather than writing it again, its plan's step naming the job; or it
    writes into a case's job still going, rather than leaving it and naming it; or it touches another
    study's run folder, which shares nothing with it (workflow.md § 7, step 6: "each job folder,
    prepared, written again whole, except a job that is queued or running, which prep names"; "Its
    plan holds a step for each thing it writes"; jobs.md § 1.2)."""
    a_second_study(laplace)
    first = prepped()
    job = Path(meshing(first))
    going = next(Path(j) for j in sequences(first) if Path(j) != job)
    prepped(study="second")
    theirs = kit.tree(laplace / "runs" / "second")
    kit.job_going(going)
    held = kit.tree(going)
    kit.rewrite(laplace / "studies" / "potential_distribution.toml", MESHING,
                MESHING.replace("threads = 1", "threads = 2").replace("00:05:00", "00:20:00"))
    _, plan, _ = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    steps = {s.id for s in plan.steps}
    assert f"jobs:{job.name}" in steps and f"jobs:{going.name}" not in steps
    outcome = prepped()
    assert outcome.ok() and [j.written for j in outcome.jobs if Path(j.job) == going] == ["a job going: left as it is"]
    assert tomllib.loads((job / files().name("request")).read_text())["resources"] == {
        "ranks": 1, "threads": 2, "gpus": 0, "wall": "00:20:00", "memory": "1G"}
    assert kit.tree(going) == held
    assert kit.tree(laplace / "runs" / "second") == theirs


def test_a_fact_preps_plan_rests_on_changed_before_its_apply_refuses_the_apply_as_stale(laplace, here):
    """Fails if a fact `study prep`'s plan rests on changes between the plan and its apply — a part the
    study uses edited, a job of the study launched — and the apply is not refused as stale,
    `PlanStale`, before anything is written (api.md § 3; workflow.md § 7). Its basis holds each file of
    the parts the study uses by its SHA-256, and whether each job goes (workflow.md § 7: "So a file
    changed between its plan and its apply refuses the apply as stale"; "so a job launched between the
    plan and its apply makes the apply stale"): every stage of the job launched finished, so no
    stage's state tells of the launch. The refusal names, as its subject, the file or folder that
    changed (api.md § 3: "The refusal names each fact that changed by its key, as data, its subject
    the first")."""
    op, plan, c = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    kit.rewrite(laplace / "studies" / "potential_distribution.toml", MESHING, MESHING.replace("00:05:00", "00:20:00"))
    with kit.refused(PlanStale, "basis-changed", "studies/potential_distribution.toml"):
        op.apply(plan, c)
    assert not (laplace / "cases").exists() and not (laplace / "runs").exists()

    first = prepped()
    for n in flow().graph.nodes:
        kit.finished_run(kit.folder_of(n))
    kit.rewrite(laplace / "mesh" / "uniform.toml", *kit.GROWTH)
    op, plan, c = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    going = next(Path(j) for j in sequences(first) if j != meshing(first))
    assert f"jobs:{going.name}" in {s.id for s in plan.steps}
    kit.job_going(going)
    held = kit.tree(going)
    with kit.refused(PlanStale, "basis-changed", str(going)):
        op.apply(plan, c)
    assert kit.tree(going) == held


def test_another_engines_stage_changing_before_preps_apply_leaves_it_standing_and_the_engines_own_does_not(
        laplace, here):
    """Fails if a stage of another engine than the one `study prep` prepares changing its state between
    the plan and its apply refuses the apply, or a stage of the engine it prepares does not (workflow.md
    § 7: the run folder's states "are of the stages and jobs of the engine prep prepares and of the
    geometry the engines share, each stage's engine read from its record", "so another engine's run
    ending between the plan and its apply makes no apply stale"; the person, 2026-12-17)."""
    prepped(engine="ngsolve")
    prepped()
    for n in by_kind(flow())["geometry"]:            # the geometry the engines share has run: each mesh can
        kit.finished_run(kit.folder_of(n))               # run, and its run changes its state
    theirs = by_kind(flow(engine="ngsolve"))["mesh"][0]
    ours = by_kind(flow())["mesh"][0]
    op, plan, c = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    kit.finished_run(kit.folder_of(theirs))
    assert op.apply(plan, c).ok()
    op, plan, c = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    kit.finished_run(kit.folder_of(ours))
    with kit.refused(PlanStale, "basis-changed") as caught:
        op.apply(plan, c)
    assert str(kit.folder_of(ours)) in kit.apart(caught.value.sentence, "changed")


def test_a_job_whose_request_does_not_read_goes_by_its_start_and_prep_never_writes_it_while_it_goes(laplace, here):
    """Fails if a job folder whose request does not read is said to go by anything but the one test of
    a job going — its start records, which need no request — so its launch between `study prep`'s plan
    and its apply is not refused as stale, or a prep while it goes writes into it or fails (jobs.md
    § 5.1; § 1.2: prep writes each job folder "except a job that is queued or running, which prep
    names"; workflow.md § 7: the basis holds "whether each job goes")."""
    first = prepped()
    for n in flow().graph.nodes:
        kit.finished_run(kit.folder_of(n))
    going = next(Path(j) for j in sequences(first) if j != meshing(first))
    (going / files().name("request")).write_text("stages = [\n", encoding="utf-8")
    op, plan, c = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    assert f"jobs:{going.name}" in {s.id for s in plan.steps}
    kit.job_going(going)
    held = kit.tree(going)
    with kit.refused(PlanStale, "basis-changed"):
        op.apply(plan, c)
    again = prepped()
    assert again.ok() and [j.written for j in again.jobs if Path(j.job) == going] == ["a job going: left as it is"]
    assert kit.tree(going) == held


def test_preps_outcome_names_its_machine_first_and_offers_the_launch_of_each_job_holding_its_stages(
        laplace, here):
    """Fails if `study prep`'s outcome does not name the machine it prepped for first, or its next
    steps are not, for each job whose state allows a launch — the geometry job alone before anything
    ran, each case's job waiting on it — both ways to run it: `job launch` of its folder by its full
    path, and `bash job.sh` in that folder; or, with no job left to launch and every stage finished,
    `result show`; or the sentence heading them is decided by the report from their operations rather
    than held by the outcome (workflow.md § 7: "**Its outcome** names first the machine it prepped
    for"; "Its next steps are both ways to run each job whose state allows a launch"; "With no job
    left to launch, and every observe stage of the study in the engine finished, the next step is
    `result show`"; jobs.md § 1.2; api.md § 2.3: "`report` is built only from fields of the model,
    and decides nothing")."""
    first = prepped()
    geometry = meshing(first)
    assert first.machine == "local" and len(sequences(first)) == 4
    assert [(a.call.operation, a.call.request) for a in first.next if a.call is not None] == [
        ("job.launch", {"job": geometry})]
    assert [a.shell for a in first.next if a.call is None] == [f"cd {geometry} && bash {files().name('job_script')}"]
    (block,) = [b for b in first.report.blocks if isinstance(b, view.Next)]
    assert block.label == first.heading and block.actions == first.next
    assert prepped().next == first.next
    for n in flow().graph.nodes:
        kit.finished_run(kit.folder_of(n))
    last = prepped()
    assert {tuple(r.does) for r in last.stages} == {("use",)}
    assert [a.call.operation for a in last.next] == ["result.show"] and last.heading != first.heading


def test_a_step_acting_on_another_machine_is_a_line_for_it_its_folder_from_the_project(laplace, here):
    """Fails if, for another machine, the launch of a job — a step of an operation that acts on the
    machine it runs on — in prep's outcome or `study flow` is offered as an operation this machine
    runs, without that machine, or names its folder by its full path here rather than by its path from
    the project's folder; or `study prep`, which runs here for any machine, is offered as a line for
    that machine; or the launch step here says nothing of where and how it runs (workflow.md § 7:
    "For another machine, two things carry that machine (`Action.on`"; "Each is a line for that
    machine, its `path` fields from the project's folder, never an operation this machine runs";
    "`study prep` and `study flow` run here for any machine, and stay operations"; "The launch step
    says where and how it runs"; api.md § 2.2, the verb; web.md § 7.2)."""
    here_ = prepped()
    launch = [a for a in here_.next if a.call is not None]
    assert launch and all(a.call.operation == "job.launch" and a.on is None and a.note for a in launch)
    write_record("other", identity="elsewhere", **SOLVED)
    before = flow(machine="other")
    assert before.graph.nodes and {(a.call.operation, a.call.request.get("machine"), a.on)
                                   for n in before.graph.nodes for a in n.actions} == {("study.prep", "other", None)}
    assert [(a.call.operation, a.on) for a in before.next] == [("study.prep", None)]
    there = prepped(machine="other")
    job = Path(meshing(there)).relative_to(laplace).as_posix()
    assert [(a.call.operation, a.call.request, a.on) for a in nexts(there) if a.call is not None] == [
        ("job.launch", {"job": job}, "other")]
    assert [(a.shell, a.on) for a in nexts(there) if a.call is None] == [
        (f"cd {job} && bash {files().name('job_script')}", "other")]
    result = flow(machine="other")
    launches = [a for a in [*result.next, *(a for n in result.graph.nodes for a in n.actions)]
                if a.call is not None and a.call.operation == "job.launch"]
    assert job in {a.call.request["job"] for a in launches}
    assert all(a.on == "other" and not Path(a.call.request["job"]).is_absolute() for a in launches)


def test_a_job_prepared_for_another_machine_names_every_folder_from_the_projects_folder(laplace, here):
    """Fails if a job prepared for another machine names a folder by this machine's full path in the
    steps `job status` of it gives here once it finished, or `case show` of a case of it — a path its
    request holds — rather than by its path from the project's folder, each such step carrying that
    machine (jobs.md § 1: "A step meant for another machine carries the machine it runs on … It names
    a folder from the project's own folder, `<project>/runs/…`, never by this machine's full path").
    What `job.sh` prints names each folder from where it runs, as test_jobs.py holds by running a
    copy of its run folder."""

    def on_this_machine(steps) -> list[str]:
        """Each value of a step's request that names a path of this machine's project folder."""
        return [v for a in steps if a.call is not None for v in a.call.request.values()
                if isinstance(v, str) and Path(v).is_relative_to(laplace)]

    write_record("other", identity="elsewhere", **SOLVED)
    geometry = Path(meshing(prepped(machine="other")))
    for stage in runs.request_of(kit.ctx(), geometry).stages:
        kit.finished_run((geometry / stage).resolve())
    steps = kit.run("job.status", dir=str(geometry)).next
    launches = [a for a in steps if a.call is not None and a.call.operation == "job.launch"]
    assert len(launches) == 3 and all(not Path(a.call.request["job"]).is_absolute() for a in launches)
    assert all(a.on == "other" for a in launches) and on_this_machine(steps) == []
    case = kit.run("case.list", project="laplace_square").studies[0].written[0].id
    shown = kit.run("case.show", project="laplace_square", case=case, machine="other").next
    assert [a.on for a in shown if a.call is not None and a.call.operation == "job.launch"] == ["other"]
    assert on_this_machine(a for a in shown if a.on) == []          # `job status` runs here, on its folder here


def test_a_target_naming_no_record_is_refused_and_writes_nothing(laplace, here):
    """Fails if `--machine` naming no record there is — the person's slip — is taken for a machine
    whose record is missing, so prep writes the cases and waits, rather than refusing it,
    `UsageError` · `no-record`, before anything is written (workflow.md § 7: "A `--machine` naming
    no record is the person's slip: a `UsageError`, which writes nothing"; core.md § 9: refusals told
    apart by kind and code together)."""
    with kit.refused(UsageError, "no-record", "--machine"):
        prepped(machine="nowhere")
    assert not (laplace / "cases").exists() and not (laplace / "runs").exists()


def test_what_writes_this_machines_record_is_said_from_one_source_config_init_first(laplace, tmp_path):
    """Fails if, while a key of the activation the person states is unset and this machine has no
    record, prep's refusal does not name `config init` first — the probe is refused until
    then — as the one step that asks for what is unset in words, never an example of it or a step
    for each of its alternatives; or names other steps than `doctor`'s row of the record does
    (workflow.md § 7: "A step that needs a value only the person knows … is the command that asks
    for it in words (`config init`)"; "`config init` first, while a key the person states is unset.
    That is the one source that `doctor`'s row reads too"; envs.md § 7.2)."""
    kit.apply("config.init", no_preamble=True,
              cuda_architectures=["80"])
    with kit.refused(Unstated, "no-record") as caught:
        prepped()
    waiting = caught.value
    first, *_ = waiting.next
    assert (first.call.operation, first.call.request, first.fills) == ("config.init", {}, [])
    assert [a.call.operation for a in waiting.next] == ["config.init", "job.probe"]
    (row,) = [r for r in kit.run("doctor").rows if r.subject == "this machine's record"]
    assert [a.command for a in waiting.next] == [a.command for a in row.next]


class Cut(Exception):
    """A prep cut short."""


class CutAfter(SilentObserver):
    """An observer that cuts prep's apply short after its ``n``-th step."""

    def __init__(self, n: int) -> None:
        self.n, self.done = n, 0

    def step_end(self, step, outcome, log) -> None:
        self.done += 1
        if self.done == self.n:
            raise Cut(step.id)


def completed(project: Path) -> None:
    """``project``'s study prepped whole by a second prep: its cases written, every stage with its
    folder, nothing left for a third prep to write, and a job's launch offered (workflow.md § 7)."""
    outcome = prepped(project.name)
    assert outcome.ok() and len(list((project / "cases" / "potential_distribution").iterdir())) == 3
    assert all(n.state != "to_prep" for n in flow(project.name).graph.nodes)
    _, plan, _ = kit.planned("study.prep", engine="elmer", project=project.name, study="potential_distribution")
    assert plan.steps == ()
    assert [a for a in nexts(outcome) if a.call is not None and a.call.operation == "job.launch"]


def test_a_prep_cut_short_after_any_of_its_steps_is_completed_by_a_second_prep(tmp_path, here):
    """Fails if a prep cut short after any one of its plan's steps leaves a project a second prep
    does not complete — a case or a stage left unwritten, or something a third prep still writes — so
    the person would have to mend it by hand (workflow.md § 7: "Each folder and each file is written
    whole, in the order of its steps. So a prep cut short after any of its steps leaves a project that
    a second prep completes"; ADR 0022)."""
    root = tmp_path / "projects"
    _, plan, _ = kit.planned("study.prep", engine="elmer", project=kit.copy_template(root, "laplace_square", "whole").name,
                             study="potential_distribution")
    for n in range(1, len(plan.steps)):
        project = kit.copy_template(root, "laplace_square", f"cut{n}")
        op, planned, c = kit.planned("study.prep", engine="elmer", project=project.name, study="potential_distribution")
        with pytest.raises(Cut):
            op.apply(planned, c, CutAfter(n))
        completed(project)


def test_prep_for_a_target_whose_scheduler_cannot_take_a_job_yet_offers_no_launch_and_says_why(laplace, here):
    """Fails if `study prep` for a target with a scheduler — whose submission is not built — offers
    the launch of a job it wrote among its next steps, which the target cannot make, rather than
    what else the job's state allows, with a finding saying a launch cannot submit (workflow.md § 7:
    "It never offers a launch the machine cannot make. While submitting through a scheduler is not
    built …, a machine with a scheduler is offered no `femkit job launch`, and its finding says so";
    jobs.md § 5)."""
    config = settings.load(kit.ctx(), fresh=True).config
    record.write(record.path("cluster"), kit.a_record(
        identity="elsewhere", manager={"kind": "conda", "path": "/x/bin/conda", "version": "26.7", "root": "/x",
                                       "platform": "linux-64", "run_enters": True},
        environments={e: kit.listed_as("ready", install_fingerprint=FINGERPRINT) for e in SOLVED},
        settings=record.settings_now(config).model_dump(exclude_none=True)))
    study = laplace / "studies" / "potential_distribution.toml"
    study.write_text(study.read_text().replace('# partition = "batch"', 'partition = "p1"')
                     .replace('# qos = "normal"', 'qos = "q1"'))
    outcome = prepped(machine="cluster")
    assert outcome.ok() and len(sequences(outcome)) == 4
    assert not [a for a in nexts(outcome) if a.call is not None and a.call.operation == "job.launch"]
    assert "no-header" in {i.code for i in outcome.issues}


def test_study_flow_for_another_machine_opens_an_output_by_its_path_from_the_project(laplace, here):
    """Fails if, for another machine's target, the line that opens a finished stage's output names
    the file by its full path on this machine rather than by its path from the project's folder, or
    does not carry the machine it runs on (workflow.md § 7: "For another machine, two things carry
    that machine (`Action.on`"; "The other is the line that opens an output. Each is a line for that
    machine, its `path` fields from the project's folder"; web.md § 7.2)."""
    write_record("other", identity="elsewhere", **SOLVED)
    prepped(machine="other")
    (geometry,) = by_kind(flow(machine="other"))["geometry"]
    run = kit.finished_run(laplace / kit.folder_of(geometry))             # its line names it from the project's folder
    (opened,) = outputs(flow(machine="other"), geometry.address)[(geometry.address, "output")].actions
    relative = (run / "geometry.xao").relative_to(laplace).as_posix()
    assert opened.shell.endswith(f"gmsh {relative}") and str(laplace) not in opened.shell
    assert opened.on == "other"


# ------------------------------------------------------------------ what needs no machine (workflow.md § 7)

def no_record(laplace):
    record.path("local").unlink()


def unchosen(laplace):
    write_record("other", identity="elsewhere", **SOLVED)


def stale(laplace):
    kit.apply("config.set", key="activation.preamble", value=["module load y"])


def unstated(laplace):
    write_record("other", identity="elsewhere", **SOLVED)
    data = tomllib.loads(record.path("other").read_text())
    del data["settings"]["activation"]["command"]
    persist.write_toml(record.path("other"), data)


@pytest.mark.parametrize("make, target, code, steps, warned", [
    (no_record, None, "no-record", [("job.probe", None)], True),
    (unchosen, None, "machine-unchosen", [("study.prep", "local"), ("study.prep", "other")], True),
    (stale, None, "stale", [("job.probe", None)], True),
    (unstated, "other", "setting-unset", [("config.init", None), ("job.probe", None)], False),
], ids=["no record of this machine", "a target unchosen", "a stale record", "its activation unstated"])
def test_a_refusal_of_preps_machine_step_writes_nothing_and_study_flow_draws_the_stages_all_the_same(
        laplace, here, make, target, code, steps, warned):
    """Fails if, where prep's machine step cannot go on — no record of the machine, a machine unchosen
    among several, a record that is stale, or one that states no activation — `study prep` writes
    anything, the cases among them, rather than refusing, with the steps that settle it; or `study
    flow` refuses rather than drawing the study's stages, which no machine is part of; or it does
    not carry each refusal the contract names the machine step's as a warning with the same steps
    (workflow.md § 7, step 5: "Its record loads, is not stale, states its activation"; "A refusal of
    the machine step refuses prep, as every refusal does, and writes nothing; its next steps settle
    it"; "The machine step's refusals are `machine-unchosen`, `no-record` …, `stale` and
    `machine-differs`"; "`study flow` draws the stages all the same")."""
    make(laplace)
    more = {"machine": target} if target else {}
    with kit.refused(Refusal, code) as caught:
        kit.planned("study.prep", project="laplace_square", study="potential_distribution", engine="elmer", **more)
    assert [(a.call.operation, a.call.request.get("machine")) for a in caught.value.next] == steps
    assert not (laplace / "cases").exists() and not (laplace / "runs").exists()
    result = flow(**more)
    assert len(by_kind(result)["mesh"]) == 3
    said = [i for i in result.issues if i.code == code]
    assert [(i.severity, [a.call.operation for a in i.next]) for i in said] == ([("warning", [
        operation.replace("study.prep", "study.flow") for operation, _ in steps])] if warned else [])


def test_a_conversion_runs_in_its_converters_environment_and_its_missing_install_is_said_never_waited_on(
        laplace, here):
    """Fails if a conversion runs in another environment than the one the run layer's table gives its
    converter — ElmerGrid's, `elmer` — or if, where the target's record lacks that environment's install, the
    study's stages wait or `study flow` refuses, rather than prep writing them and the job's
    preparation saying `elmer` is not installed there, with the steps that install it (jobs.md
    § 1.3: "ElmerGrid's conversion runs in `elmer`"; workflow.md § 7: "A record that lacks the
    install of an environment a stage's tool runs in refuses nothing … Its preparation says it is
    not installed there, with the steps that install it"; jobs.md § 3, step 4). The record lists
    `gmsh` and `postprocess` alone."""
    write_record("local", gmsh=FINGERPRINT, postprocess=FINGERPRINT)
    assert flow().graph.nodes
    outcome = prepped()
    assert outcome.ok() and outcome.stages
    converts = list((laplace / "runs" / "potential_distribution" / "local" / "convert").iterdir())
    assert converts and {tomllib.loads((c / "job.toml").read_text())["environment"] for c in converts} == {"elmer"}
    said = [i for i in outcome.issues if i.code == "not-installed"]
    assert said and all("elmer" in kit.apart(i.sentence) and [a.call.operation for a in i.next][:1] == ["env.install"]
                        for i in said)


def test_the_preview_shows_one_solves_input_whole_and_for_each_other_case_what_differs(laplace, here):
    """Fails if prep's preview does not hold one solve's input whole, as femkit rendered it — each
    value's origin above its line, and the parameters block — and, for each other case of the sweep,
    what differs from it: nothing, where its input is the first's, as each size of a mesh sweep's is;
    the lines that differ, each set of a loop over the bias (models.md § 9.6: "the input as femkit rendered it,
    with each value's origin above it"; "For a sweep, it shows one case's input whole, and, for each
    other case, what differs from it"; workflow.md § 7: "and `no difference` where nothing does, as
    for each size of a mesh sweep")."""
    from femkit.programs.engines import form

    def inputs():
        op, plan, c = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
        foreseen = op.impl.outcome(plan, c).inputs
        return plan, [i for i in foreseen if not i.against], [i for i in foreseen if i.against]

    plan, whole, others = inputs()
    first, last = form.PARAMETERS
    assert whole and all(f" {form.ORIGIN} " in i.text and first in i.text and last in i.text for i in whole)
    assert [b.text for b in plan.report.blocks if isinstance(b, view.Code)] == [i.text for i in whole]
    assert len(others) == 2 * len(whole) and all(i.differs == [] for i in others)
    with open(laplace / "studies" / "potential_distribution.toml", "a", encoding="utf-8") as f:
        f.write("\n" + BIAS_AXIS)
    _, whole, others = inputs()
    assert len(others) == 8 * len(whole) and len([i for i in others if i.differs]) == 6 * len(whole)


def test_a_solve_that_did_not_converge_is_said_so_wherever_its_run_is_shown(laplace, here):
    """Fails if a solve whose run finished without its solver converging is not said so — `converged`
    `no` in `study flow`'s run part of it and in `case show`'s row of its run, and its run's warning
    `not-converged` in `job status` (models.md § 9.1: "converged" is "a column of its own. `study
    flow`, `case show`, `result show` and `result compare` show it beside each solve"; jobs.md § 2:
    "A passed run may carry warnings, each with its code and sentence, which every reader shows
    beside the run's `finished`")."""
    from femkit.programs import documents
    prepped()
    solve = by_kind(flow())["solve"][0]
    run = kit.finished_run(kit.folder_of(solve))
    persist.write_json(run / "status.json", documents.make(
        "status", outcome="not-converged", exit=0, reason=None, steps=[], iterations=[], converged={"heat": False},
        used={}, norm={}))
    persist.write_json(run / files().record("checked"), documents.make(
        "checked", passed=True, reason=None, warnings=[{"code": "not-converged",
                                                         "sentence": say("it did not converge").data()}]))
    run = {f.label: f.value for n in flow().graph.nodes if n.address == solve.address for f in n.run}
    assert run["converged"] == "no"
    case = kit.run("case.list", project="laplace_square").studies[0].written
    rows = [r for w in case for r in kit.run("case.show", project="laplace_square", case=w.id).runs
            if r.stage == f"solve {solve.address.split('/')[-1][:12]}"]
    assert [r.outcome for r in rows] == ["not-converged, converged: no"]
    assert "warning not-converged: it did not converge" in kit.run("job.status", dir=str(kit.folder_of(solve))).runs[0].words


def test_case_show_ends_with_what_its_stages_states_allow(laplace, here):
    """Fails if `case show` gives no next steps, rather than those its stages' states allow, each
    once — first the launch of the geometry job, which its geometry is in and its mesh waits on
    (workflow.md § 7, `case show`: "It ends with what its stages' states allow, each step once";
    jobs.md § 5.5)."""
    outcome = prepped()
    shown = kit.run("case.show", project="laplace_square", case=outcome.added[0][:12])
    launches = [Path(a.call.request["job"]).name for a in shown.next if a.call.operation == "job.launch"]
    assert launches[0] == "geometry" and len(set(launches)) == len(launches)
    assert len({a.command for a in shown.next}) == len(shown.next)


def test_readers_of_a_studys_stages_write_no_input_and_prep_writes_each_once(laplace, here, monkeypatch):
    """Fails if `study flow` or a save's impact runs the engine's input writer — its parser's write
    — to form the study's stages, or `study prep` runs it more than once for each solve it writes:
    a solve's outputs are what its engine's definition declares, so every reader forms the graph
    with no input written, and prep alone writes each input (workflow.md § 2.1: "So the graph wires
    a solve's outputs with no input written"; § 7, step 4: "Each solve's input is made in this plan";
    ADR 0027 decision 12: `study flow` and `case list` read, "running no writer")."""
    from femkit.programs.engines.elmer import parser
    written = []
    real = parser.write
    monkeypatch.setattr(parser, "write", lambda writer_input: written.append(writer_input) or real(writer_input))
    flow()
    assert written == []
    kit.planned("study.prep", project="laplace_square", study="potential_distribution", engine="elmer")
    assert len(written) == 3                     # the study's three solves, each written once by prep's plan
    prepped()
    written.clear()
    flow()
    typed = changed(laplace, "mesh/uniform.toml", *kit.GROWTH)
    assert lines(saving(laplace, "mesh:uniform", "mesh/uniform.toml", typed)[1], "made-anew")
    assert written == []


def test_an_observables_long_name_is_the_comment_above_its_table(laplace, here):
    """Fails if the `long_name` an observe stage's attributes document hands the one store for an
    observable is anything but the comment the person wrote above its table — its name only where none
    is written (models.md § 3: "Its description is its `long_name`: the comment above its table, else
    its name"; workflow.md § 4: its attributes document "derived ... from its `observe` document and its
    part's `observables.toml`")."""
    prepped()
    (observe, *_) = by_kind(flow())["observe"]
    folder = door.stage_folder(kit.opened(laplace), "potential_distribution", "local", "observe",
                               observe.address.split("/")[-1])
    held = documents.read(str(folder / "attributes.json"), documents.ATTRIBUTES)["variables"]
    assert held["potential_centre"][store.LONG_NAME] == "the potential at the square's centre: half the bias, exactly, " \
                                                       "at any mesh"


def test_an_observe_stages_document_holds_its_study_and_its_engine_once(laplace, here):
    """Fails if an observe stage's `observe.json` names its study or its engine anywhere but once,
    among the attributes the file it writes says it applies to (workflow.md § 4: "Each holds the
    stage's provenance — the study, the case's point and the engine — once, in one document")."""
    prepped()
    (observe, *_) = by_kind(flow())["observe"]
    folder = door.stage_folder(kit.opened(laplace), "potential_distribution", "local", "observe",
                               observe.address.split("/")[-1])
    doc = json.loads((folder / "observe.json").read_text())
    assert ({"study", "engine"} & set(doc), doc["attributes"]["study"], doc["attributes"]["engine"]) == \
        (set(), "potential_distribution", "elmer")


@pytest.mark.parametrize("verb", sorted(NAMING_WHO_SOLVES))
def test_prep_or_flow_naming_no_engine_is_refused_with_each_engine_that_can_solve_the_study(laplace, here, definitions,
                                                                                            verb):
    """Fails if a command naming who solves — `study prep`, `study flow`, `result show`, `result
    compare` — given no `--engine`, or `result compare` given one, is refused otherwise than one way,
    `UsageError` · `engine-unchosen` at the study, its next steps that command with each way of
    completing its engine field from the engines that can solve the study: each engine; for `result
    compare`, each pair — none here, Elmer alone solving the study, which its sentence names
    (models.md § 11.1; workflow.md § 7)."""
    assert set(NAMING_WHO_SOLVES) == _taking_the_engine()
    kit.elmer_alone(laplace, definitions)
    for given in ([{}, {"engine": ["elmer"]}] if verb == COMPARING else [{}]):
        with kit.refused(UsageError, "engine-unchosen", "potential_distribution") as caught:
            NAMING_WHO_SOLVES[verb](verb, project="laplace_square", study="potential_distribution", **given)
        if verb == COMPARING:
            assert (list(caught.value.next), kit.apart(caught.value.sentence, "engines")) == ([], ["elmer"])
            continue
        assert [(a.call.operation, a.call.request["engine"]) for a in caught.value.next] == [(verb, "elmer")]
        assert all((a.call.request["project"], a.call.request["study"]) == ("laplace_square", "potential_distribution")
                   for a in caught.value.next)
    assert not (laplace / "cases").exists() and not (laplace / "runs").exists()


def test_result_compare_naming_one_engine_twice_is_refused(laplace, here):
    """Fails if `result compare` naming one engine twice is not refused `UsageError` · `same-engine`, so
    an engine compared with itself reads as agreement; or if its next steps, or those of a lone engine
    refused `engine-unchosen`, both engines able, offer a pair otherwise than with each engine named
    kept where it was named, the other place filled from the engines not named (models.md §§ 11.1,
    13: "Each engine already named that can solve the study is kept in the place it was named, the
    first time it was named"; "a lone `--engine ngsolve` is offered back as `--engine ngsolve --engine
    elmer`")."""
    with kit.refused(UsageError, "same-engine", "--engine") as caught:
        kit.run(COMPARING, project="laplace_square", study="potential_distribution", engine=["elmer", "elmer"])
    assert [a.call.request["engine"] for a in caught.value.next] == [["elmer", "ngsolve"]]
    with kit.refused(UsageError, "engine-unchosen", "potential_distribution") as caught:
        kit.run(COMPARING, project="laplace_square", study="potential_distribution", engine=["ngsolve"])
    assert [a.call.request["engine"] for a in caught.value.next] == [["ngsolve", "elmer"]]


def test_prep_names_its_engine_and_what_each_kind_of_its_stages_stands_at(laplace, here):
    """Fails if `study prep --engine` does not carry the engine it was given in its outcome, or what
    each kind of its stages stands at is other than their states: the geometry, and each stage of a
    case's job that takes from its own job alone, an observe stage among them, to prep; a mesh, a
    conversion and a solve, which take from the geometry in the geometry job, waiting on it (workflow.md
    § 7: "Its outcome names the engine. It says what each kind of its stages stands at, from the stages' states and nothing
    else"; jobs.md § 5.5)."""
    from collections import Counter
    outcome = prepped()
    assert outcome.engine == "elmer"
    assert Counter((r.stage.split("/")[-2], r.state) for r in outcome.stages) == {
        ("geometry", "to_prep"): 1, ("mesh", "waiting"): 3, ("convert", "waiting"): 3, ("solve", "waiting"): 3,
        ("read", "to_prep"): 3, ("observe", "to_prep"): 3}


def test_switching_engines_uses_the_geometry_made_and_makes_each_stage_after_it_the_engines_own(laplace, here):
    """Fails if a study prepped in Elmer, its geometry made, then prepped in NGSolve forms another
    geometry stage — made from something of an engine — rather than using the one made, never made
    again; or a stage after it is one of Elmer's (workflow.md § 4: "Switching engines reuses what
    each engine already made. A geometry stage holds nothing of an engine, and serves every engine's
    route"; jobs.md § 5.5: "`use`: it finished, so it is used as it is, never made again"); or the
    NGSolve prep's geometry job is another than the one the Elmer prep wrote (jobs.md § 1.2: the
    geometry job, `geometry`)."""
    elmer = prepped(engine="elmer")
    (geometry,) = by_kind(flow())["geometry"]
    kit.finished_run(kit.folder_of(geometry))
    ngsolve = prepped(engine="ngsolve")
    assert ngsolve.ok()
    kinds = {r.stage: (r.stage.split("/")[-2], tuple(r.does)) for r in ngsolve.stages}
    assert {a: d for a, (k, d) in kinds.items() if k == "geometry"} == {geometry.address: ("use",)}
    after = {a for a, (k, _) in kinds.items() if k != "geometry"}
    assert after and after.isdisjoint(r.stage for r in elmer.stages)
    assert meshing(ngsolve) == meshing(elmer)


def test_a_refusal_of_a_prepare_planned_in_memory_is_prep_s_and_comes_before_anything_is_written(laplace, here):
    """Fails if a refusal that only preparing a job folder meets — a target with a scheduler and a
    job naming no queue — comes after anything is written, the cases included, rather than in
    prep's plan, each job folder's prepare planned from its request in memory; or it is re-coded
    rather than the preparation's own kind, code and subject (workflow.md § 7: "the
    refusals of a folder's preparation …, planned in memory | theirs | theirs"; jobs.md § 3; ADR 0022
    decision 3)."""
    config = settings.load(kit.ctx(), fresh=True).config
    record.write(record.path("cluster"), kit.a_record(
        identity="elsewhere", manager={"kind": "conda", "path": "/x/bin/conda", "version": "26.7", "root": "/x",
                                       "platform": "linux-64", "run_enters": True},
        environments={e: kit.listed_as("ready", install_fingerprint=FINGERPRINT) for e in SOLVED},
        settings=record.settings_now(config).model_dump(exclude_none=True)))
    with kit.refused(Unstated, "queue-unstated", "resources.partition"):
        kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution", machine="cluster")
    with kit.refused(Unstated, "queue-unstated", "resources.partition"):
        prepped(machine="cluster")
    assert not (laplace / "cases").exists() and not (laplace / "runs").exists()


@pytest.mark.parametrize("verb", ["study.prep", "study.flow"])
def test_study_prep_and_flow_pass_the_cases_refusal_through_unchanged(laplace, here, verb):
    """Fails if `study prep` or `study flow`, for a study the project file no longer lists — a warning
    of the check, which stops nothing, and a refusal of its cases — does not refuse as its cases
    refuse it — `case list`'s reason why `study prep` cannot make the study's cases — its kind, its
    code, its subject and its next steps unchanged, but re-codes it; or prep writes anything
    (workflow.md § 7: "the cases cannot be made: the refusals of models.md § 5.3, passed through as
    they are, kind, code and subject. `study flow` passes them too"; core.md § 9: "A script, a surface
    or a test tells two refusals apart by kind, code and subject")."""
    kit.rewrite(laplace / "project.toml", 'studies = ["potential_distribution"]', "studies = []")
    with pytest.raises(Refused) as preparing:
        kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    with pytest.raises(Refused) as flowing:
        flow()
    theirs, ours = preparing.value, flowing.value
    assert (type(ours), ours.code, ours.subject, [a.command for a in ours.next]) == (
        type(theirs), theirs.code, theirs.subject, [a.command for a in theirs.next])
    study = {s.name: s for s in kit.run("study.list", project="laplace_square").studies}["potential_distribution"]
    assert not study.makes and study.why == str(theirs)
    assert not (laplace / "cases").exists()


@pytest.mark.parametrize("held", [lambda made: "{", lambda made: json.dumps({**made, "schema": 999}),
                                  lambda made: json.dumps({**made, "record": {**made["record"], "kind": "mesh"}})],
                         ids=["no JSON", "a later shape", "another kind than its folder"])
def test_a_stage_whose_stage_json_does_not_read_is_a_finding_naming_it_wherever_it_is_listed(laplace, here, held):
    """Fails if a stage whose `stage.json` does not read — no JSON, a shape femkit does not write, or
    another kind than its folder named — is dropped unsaid by `case show`, or passed over by `study
    flow`, rather than a finding naming that file (workflow.md § 4: "A stage folder whose
    `stage.json` is missing, does not read, or names another kind than its folder is a warning,
    `unreadable`, naming the file. It is a warning wherever stages are listed"; models.md § 2: "A
    file stating another number does not load")."""
    prepped()
    file = kit.folder_of(by_kind(flow())["geometry"][0]) / stage_file()
    file.write_text(held(json.loads(file.read_text())))
    case = kit.run("case.list", project="laplace_square").studies[0].written[0].id
    for result in (kit.run("case.show", project="laplace_square", case=case), flow()):
        assert [(i.code, i.subject) for i in result.issues if i.subject == str(file)] == [("unreadable", str(file))]


def test_prep_leaves_a_stage_whose_stage_json_does_not_read_as_it_is_and_writes_every_other(laplace, here):
    """Fails if `study prep` writes into a stage folder whose `stage.json` does not read — its run
    script, request or `prepared.json` put back over what lies there — rather than leaving it as it
    is and naming its file as a warning of its plan; or plans a step for it; or, for it, leaves
    another stage unwritten (workflow.md § 7: "a stage `unreadable` (§ 4). It is not refused: its
    folder is left as it is, named in prep's plan, and every other stage is written")."""
    prepped()
    geometry = by_kind(flow())["geometry"][0]
    folder = kit.folder_of(geometry)
    file = folder / stage_file()
    file.write_text("{")
    (folder / files().name("script")).unlink()
    before = {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
    kit.rewrite(laplace / "mesh" / "uniform.toml", *kit.GROWTH)
    _, plan, _ = kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    assert [(i.code, i.severity) for i in plan.issues if i.subject == str(file)] == [("unreadable", "warning")]
    assert geometry.address not in {s.id.split(":", 1)[1] for s in plan.steps}     # each step by what it writes
    outcome = prepped()
    assert {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()} == before
    meshes = [r for r in outcome.stages if r.stage.split("/")[-2] == "mesh"]
    assert len(meshes) == 3 and all("write" in r.does for r in meshes)


def test_a_stage_folder_an_earlier_femkit_wrote_is_listed_as_no_longer_made_and_kept(laplace, here):
    """Fails if a stage folder whose `stage.json` an earlier femkit wrote, in an older shape and at
    an ID no current stage has, is read, removed, or not listed by `study flow` and prep among the
    stage folders no current case uses, or not warned of by `case show` as a record that does not
    read (workflow.md § 4: "an earlier femkit wrote its `stage.json` in an older shape, so it lies at
    no current stage ID. Prep's outcome and `study flow` for an engine name each such folder …
    femkit removes none of them"; conventions § 2: no code for an earlier format)."""
    import shutil
    from femkit.workflow import identity
    prepped()
    folder = sorted((run_folder(laplace) / "geometry").iterdir())[0]
    old = folder.with_name("0" * 64)
    shutil.copytree(folder, old)
    (old / stage_file()).write_text(json.dumps({**made_of(folder), "schema": identity.SHAPE - 1}))
    case = kit.run("case.list", project="laplace_square").studies[0].written[0].id
    shown = kit.run("case.show", project="laplace_square", case=case)
    assert [(i.code, i.severity) for i in shown.issues if i.subject == str(old / stage_file())] == [
        ("unreadable", "warning")]
    assert not [i for i in shown.issues if i.subject == str(folder / stage_file())]
    result = flow()
    assert result.unused_stages == [str(old)] and not [i for i in result.issues if i.code == "unreadable"]
    assert prepped().unused_stages == [str(old)] and old.is_dir()


def test_study_flow_shows_a_finished_stage_whose_record_cannot_enter_its_environment(laplace, here):
    """Fails if `study flow` refuses where the target's record names a manager femkit cannot enter
    an environment with, instead of showing the graph — each finished output's file, with no line
    to open it — and saying why as a finding (workflow.md § 7: "Where the machine's record cannot
    enter a stage's environment, `study flow` still shows the stage. It shows its outputs without
    the line that opens them, and a warning carrying that refusal's code and next steps")."""
    prepped()
    (geometry,) = by_kind(flow())["geometry"]
    kit.finished_run(kit.folder_of(geometry))
    data = tomllib.loads(record.path("local").read_text())
    data["manager"]["kind"] = "nowhere"
    persist.write_toml(record.path("local"), data)
    result = flow()
    xao = outputs(result, geometry.address)[(geometry.address, "output")]
    assert xao.file is not None and xao.actions == []
    assert "manager-unknown" in {i.code for i in result.issues}


def test_the_next_steps_stand_under_the_headings_their_tables_give(definitions, laplace, here):
    """Fails if the heading the next steps of a study's stages, of a project's parts, or of a prep
    stand under — and where a launch it offers runs — is written in code rather than the stage's and
    the part's table, `heading`, and the run layer's catalogue's `[next]`, so declarations that word
    them otherwise change nothing (core.md § 7; workflow.md § 7; jobs.md § 1.2)."""
    kit.rewrite(definitions / "states" / "stage.toml", 'heading = "for its stages"', 'heading = "for the stages"')
    kit.rewrite(definitions / "states" / "part.toml", 'heading = "prep a study"', 'heading = "make a study"')

    def headings(result) -> list[str]:
        return [b.label for b in result.report.blocks if isinstance(b, view.Next)]

    assert headings(flow()) == ["for the stages"]
    assert headings(kit.run("case.list", project="laplace_square")) == ["make a study"]
    words = definitions / "jobs" / "files.toml"
    kit.rewrite(words, 'launch = "launch each job not launched yet"', 'launch = "start its jobs"')
    kit.rewrite(words, 'background = "in the background"', 'background = "detached"')
    outcome = prepped()
    launch = [a for a in outcome.next if a.call is not None]
    assert headings(outcome) == ["start its jobs"] and launch and all(a.note.endswith("detached") for a in launch)


# ------------------------------------------------------------------ the definitions (models.md § 3)

HALF = ('\n[definitions.half]\ntype = "float"\nfunction = "half"\nunit = "m"\n',
        "\n\ndef half():\n    return defs.side / 2\n")


def computing(folder: Path) -> None:
    """The Laplace copy given a computed definition its script reads, `half`, and its study swept
    over the side it is computed from — `model_prep` installed, and the copy's `definitions.py`
    importing no scipy, which this Python, standing in for `model_prep`'s, does not hold."""
    kit.installed("model_prep", outcomes=[])   # ready: no check to run, its validate recorded
    kit.rewrite(folder / "definitions.py", "from scipy import constants\n", "")
    with open(folder / "project.toml", "a") as f:
        f.write(HALF[0])
    with open(folder / "definitions.py", "a") as f:
        f.write(HALF[1])
    kit.rewrite(folder / "components" / "square" / "geometry.py", "    side = defs.frame.side\n",
                "    side = defs.frame.side + 0 * defs.frame.half\n")
    sweep_side(folder)


def program_runs(log: Path) -> int:
    """How many commands the stand-in manager ran in a prefix: each a run of femkit's program."""
    return log.read_text().count("run --no-capture-output") if log.exists() else 0


# Prep keeping its computed definitions, and their readers, run in the engine tier, on the person's
# `model_prep`: the one store writes through xarray, which the stand-in's python lacks
# (tests/engine/test_prep_definitions.py).


def test_prep_is_refused_where_model_prep_is_not_installed(laplace, here):
    """Fails if prep of a study whose project has a computed definition, where `model_prep` is not
    installed, is not refused about it with its install, as the environment's table gives an absent
    one's next steps, before anything is written (workflow.md § 7; envs.md § 2.2: "One check,
    `envs.state.usable`, refuses any other state with that state's own next steps")."""
    with open(laplace / "project.toml", "a") as f:
        f.write(HALF[0])
    with open(laplace / "definitions.py", "a") as f:
        f.write(HALF[1])
    before = kit.tree(laplace)
    with kit.refused(Refused, "not-allowed", "model_prep") as caught:
        kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    assert {a.call.operation for a in caught.value.next} == {"env.install"} and kit.tree(laplace) == before
    assert all(a.call.request["names"] == ["model_prep"] for a in caught.value.next)


def test_project_graph_runs_the_very_check_project_check_runs_its_definitions_computed(laplace, here,
                                                                                      running_manager):
    """Fails if `project graph` gives other findings than `project check` — its computed definitions
    taken as kept instead of computed in `model_prep`, as `project check` computes them, so what only
    computing them finds is missing (models.md § 11.1: "the very check `project check` runs, its
    definitions computed")."""
    computing(laplace)
    kit.rewrite(laplace / "definitions.py", "return defs.side / 2", "return defs.side / 0")
    ran = program_runs(running_manager)
    checked = kit.run("project.check", project="laplace_square")
    assert program_runs(running_manager) == ran + 1
    result = kit.run("project.graph", project="laplace_square")
    assert program_runs(running_manager) == ran + 2
    held = [i for n in result.graph.nodes for i in n.issues] + list(result.issues)
    assert sorted((i.code, i.subject) for i in held) == sorted((i.code, i.subject) for i in checked.issues)
    assert any(i.severity == "error" and i.subject.startswith("project:definitions") for i in checked.issues)


# ------------------------------------------------------------------ a save and its impact (workflow.md § 10)

PHYSICS, PHYSICS_FILE = "physics:electrostatics", "physics/electrostatics.toml"


def saving(project: Path, address: str, relative: str, new: str, opened: str | None = None):
    """`project save` planned as the page plans it: the file an address names, its new text, and the
    SHA-256 the page opened the file with — its own now, unless one is given (projects.md § 7)."""
    sha = opened or hashlib.sha256((project / relative).read_bytes()).hexdigest()
    return kit.planned("project.save", project=project.name, address=address, text=new, sha256=sha)


def changed(project: Path, relative: str, old: str, new: str) -> str:
    """The text of ``relative`` with ``old`` replaced by ``new``, as the person types it in the page."""
    held = (project / relative).read_text()
    assert old in held, old
    return held.replace(old, new)


def lines(plan, *codes: str) -> list:
    """The plan's lines of the impact, those of ``codes`` alone, given some."""
    return [i for i in plan.issues if not codes or i.code in codes]


def test_project_save_writes_exactly_the_text_typed_under_the_projects_lock_on_the_page_alone(laplace):
    """Fails if `project save` is offered on the command line, holds not the project's lock, writes
    before it is applied, or writes other bytes than the text its request carries — its line ends,
    a last line without one — or formats it (projects.md § 7: "`project save`, an operation of the
    page alone"; "It writes exactly the text its request carries, through the door …, under the
    project's lock"; api.md § 2, `surfaces`)."""
    ops = registry.operations()
    assert "project.save" in registry.offered(ops, "page") and "project.save" not in registry.offered(ops, "cli")
    typed = changed(laplace, PHYSICS_FILE, 'kind = "insulating"', 'kind = "insulating"   # as I like it').replace(
        "\n", "\r\n") + "# no line end"
    before = (laplace / PHYSICS_FILE).read_bytes()
    op, plan, c = saving(laplace, PHYSICS, PHYSICS_FILE, typed)
    assert plan.subjects == (kit.opened(laplace).project.subject,) and len(plan.steps) == 1
    assert (laplace / PHYSICS_FILE).read_bytes() == before
    outcome = op.apply(plan, c)
    assert outcome.status == "done" and (laplace / PHYSICS_FILE).read_bytes() == typed.encode("utf-8")


def test_project_save_writes_a_folder_parts_own_file_by_its_address(laplace):
    """Fails if a save of an address naming a folder part's file — `component:square@geometry.py` —
    writes another file, or other bytes (projects.md § 7: "That is a part's file, or a folder part's
    own file, such as `component:bowtie@geometry.py`"; § 5)."""
    script = "components/square/geometry.py"
    typed = (laplace / script).read_text() + "# a note of mine\n"
    op, plan, c = saving(laplace, "component:square@geometry.py", script, typed)
    op.apply(plan, c)
    assert (laplace / script).read_text() == typed


def test_project_save_refuses_a_file_changed_since_the_page_opened_it_and_writes_nothing(laplace):
    """Fails if a save goes on over a file whose SHA-256 is no longer the one the page opened it with
    — changed before the plan, or between the plan and its apply — rather than refusing, `Refused` ·
    `file-changed`, naming it, and writing nothing (projects.md § 7; workflow.md § 10: "A file
    changed since the page opened it is refused, `file-changed`")."""
    path = laplace / PHYSICS_FILE
    opened_at = hashlib.sha256(path.read_bytes()).hexdigest()
    path.write_text(path.read_text() + "# changed in my own editor\n")
    meanwhile = path.read_bytes()
    with kit.refused(Refused, "file-changed", PHYSICS):
        saving(laplace, PHYSICS, PHYSICS_FILE, "anything\n", opened_at)
    op, plan, c = saving(laplace, PHYSICS, PHYSICS_FILE, meanwhile.decode() + "# mine\n")
    path.write_text(meanwhile.decode() + "# changed again\n")
    again = path.read_bytes()
    with kit.refused(Refused, "file-changed", PHYSICS):
        op.apply(plan, c)
    assert path.read_bytes() == again


def test_a_saves_plan_says_where_the_new_text_does_not_load_and_is_never_refused_for_it(laplace):
    """Fails if a save's plan does not say, as an error at its file and key, that the new text does
    not load, or refuses the save for what its text says (workflow.md § 10: the file, "whether it
    loads; where not, its file, key and reason"; "the file is the person's, so a save is never refused
    for what its text says")."""
    typed = changed(laplace, PHYSICS_FILE, 'formulation = "electrostatics"', "formulation = 3")
    op, plan, c = saving(laplace, PHYSICS, PHYSICS_FILE, typed)
    (said,) = lines(plan, "unloadable")
    assert (said.severity, said.file, said.key) == ("error", PHYSICS_FILE, "formulation") and said.line is not None
    op.apply(plan, c)
    assert (laplace / PHYSICS_FILE).read_text() == typed


def test_a_saves_plan_shows_each_finding_new_and_each_resolved_by_its_code_file_and_key(laplace):
    """Fails if a save's plan does not show each finding the new text brings, as `project check`
    makes it, or each it resolves, as a note at its file and key — or shows a finding that stands
    before and after (workflow.md § 10: "each finding new and each resolved, by its code, file and
    key")."""
    standing = {(i.code, i.key) for i in kit.run("project.check", project="laplace_square").issues}
    broken = changed(laplace, PHYSICS_FILE, 'kind = "insulating"', 'kind = "grounded"')
    op, plan, c = saving(laplace, PHYSICS, PHYSICS_FILE, broken)
    assert [(i.severity, i.code, i.file, i.key) for i in lines(plan)] == [
        ("error", "no-such-kind", PHYSICS_FILE, "conditions.sides.kind"),          # what the error stops: the cases
        ("warning", "cases-not-made", "studies/potential_distribution.toml", None)]   # of each study using the physics
    op.apply(plan, c)
    op, plan, c = saving(laplace, PHYSICS, PHYSICS_FILE, broken.replace('kind = "grounded"', 'kind = "insulating"'))
    assert [(i.severity, i.code, i.file, i.key) for i in lines(plan)] == [
        ("info", "resolved", PHYSICS_FILE, "conditions.sides.kind"),
        ("info", "cases-new", "studies/potential_distribution.toml", None)]
    assert not {(i.code, i.key) for i in lines(plan)} & standing


def test_a_promise_the_contract_no_longer_makes_is_shown_where_a_part_names_the_group(laplace):
    """Fails if removing a group from a component's contract does not show, before it writes, the
    finding at each key of another part that names the group (workflow.md § 10: "A broken promise is
    among them: a group the contract no longer promises, which a physics, a recipe, an observables
    part or an assignment names")."""
    contract = "components/square/component.toml"
    typed = changed(laplace, contract, "\n# the side at x = 0\nleft = 1\n", "\n")
    op, plan, c = saving(laplace, "component:square", contract, typed)
    assert {(i.severity, i.file, i.key) for i in lines(plan)} >= {("error", PHYSICS_FILE, "conditions.left")}


def test_a_saves_plan_shows_each_studys_cases_no_longer_made_and_new(laplace):
    """Fails if a change to what a study's sweep makes does not show, as notes on the study, the
    cases no longer made — kept as written — and the new ones, the new ones' next step a `study
    prep` the person can run as offered: asking the engine, one of those that can solve the study,
    since prep requires one (workflow.md § 10: each study's cases, "the cases no longer made, and
    the new ones"; § 7: "A missing one is refused one way, in every command that requires it,
    `engine-unchosen`, offering the engines that can solve the study"); or if the cases no longer
    made offer anything but the project's `case list`, a demo's too (api.md § 2.3: "a step whose
    situation is no state of any table is built by `actions.command`")."""
    study = "studies/potential_distribution.toml"
    fewer = changed(laplace, study, "values = [0.1, 0.05, 0.025]", "values = [0.1, 0.05]")
    gone = lines(saving(laplace, "study:potential_distribution", study, fewer)[1], "cases-no-longer-made", "cases-new")
    assert [(i.code, i.severity, i.file) for i in gone] == [("cases-no-longer-made", "info", study)]
    assert steps(gone[0]) == [("case.list", {"project": "laplace_square"}, [])]
    kit.apply("project.demos")
    demo = laplace.parent / "demos" / "laplace_square"
    (line,) = lines(kit.planned("project.save", project="demos/laplace_square", address="study:potential_distribution",
                                text=changed(demo, study, "values = [0.1, 0.05, 0.025]", "values = [0.1, 0.05]"),
                                sha256=hashlib.sha256((demo / study).read_bytes()).hexdigest())[1],
                    "cases-no-longer-made")
    assert steps(line) == [("case.list", {"project": "demos/laplace_square"}, [])]
    more = changed(laplace, study, "values = [0.1, 0.05, 0.025]", "values = [0.1, 0.05, 0.025, 0.0125]")
    new = lines(saving(laplace, "study:potential_distribution", study, more)[1], "cases-no-longer-made", "cases-new")
    assert [(i.code, i.severity, i.file) for i in new] == [("cases-new", "info", study)]
    (prep,) = new[0].next
    assert prep.call.operation == "study.prep" and [f.field for f in prep.fills] == ["engine"]
    assert "elmer" in json.dumps(prep.fills[0].json_schema)
    (laplace / "mesh" / "broken.toml").write_text("schema = 3\nsize = 0\n")   # an error in a part the study uses not
    new = lines(saving(laplace, "study:potential_distribution", study, more)[1], "cases-new")
    assert [steps(i) for i in new] == [[("study.prep", {"project": "laplace_square", "study": "potential_distribution"},
                                         ["engine"])]]                      # the study's own row: its prep still


def test_a_save_that_lets_a_study_make_its_cases_again_names_no_case_prep_wrote_as_new(laplace, here):
    """Fails if a save that fixes an error stopping a study's cases, typed after `study prep` wrote
    them, names those cases new ones `study prep` writes, rather than none (workflow.md § 10: each
    study's cases, "the new ones: made after the change and not before, and not written yet, so `study
    prep` writes them. A case it wrote before is kept, as when a fix lets the study make its cases
    again")."""
    assert prepped().ok()
    fixed = (laplace / PHYSICS_FILE).read_text()
    (laplace / PHYSICS_FILE).write_text(fixed.replace('kind = "insulating"', 'kind = "grounded"'))   # their own editor
    assert lines(saving(laplace, PHYSICS, PHYSICS_FILE, fixed)[1], "cases-new") == []


#: The one step of a line about a stage the Laplace square's study keys by Elmer, for no machine:
#: `study prep` in its engine, nothing to fill (workflow.md §§ 7, 10).
PREP_IN_ELMER = [("study.prep", {"project": "laplace_square", "study": "potential_distribution", "engine": "elmer"}, [])]


def steps(line) -> list:
    """A line's next steps, each its operation, its request and what it asks to fill."""
    return [(a.call.operation, a.call.request, [f.field for f in a.fills]) for a in line.next]


@pytest.mark.parametrize("through", ["a save's impact", "prep's plan"])
def test_a_saves_plan_shows_each_stage_made_anew_in_place_of_the_one_it_replaces(laplace, here, through):
    """Fails if, for a study whose stages a machine has, a change to its mesh recipe does not show
    each mesh stage made anew, by the stage it replaces — in a save's impact with `study prep` in its
    engine, for no machine, which a save's impact has none of; in prep's plan, as prep makes it —
    naming what differs — a mesh's recipe, what follows it the stage it takes from — or shows a
    geometry, which the recipe does not reach, made anew (workflow.md § 10: each study's workflow,
    "the graph on both, … with no machine", "the stages whose record changes: they are made anew";
    § 4: "Where femkit pairs an old stage with its new one, as a save's impact (§ 10) and prep's plan
    (§ 7) do, it names each entry of its record that differs")."""
    prepped()
    after = {n.address for n in flow().graph.nodes if n.kind != "geometry"}      # each mesh and what follows it
    meshes = {n.address for n in flow().graph.nodes if n.kind == "mesh"}
    typed = changed(laplace, "mesh/uniform.toml", *kit.GROWTH)
    if through == "a save's impact":
        anew = lines(saving(laplace, "mesh:uniform", "mesh/uniform.toml", typed)[1], "made-anew")
        assert all(steps(i) == PREP_IN_ELMER for i in anew), [steps(i) for i in anew]
    else:
        (laplace / "mesh" / "uniform.toml").write_text(typed)
        _, plan, _ = kit.planned("study.prep", project="laplace_square", study="potential_distribution", engine="elmer")
        anew = lines(plan, "made-anew")
    assert {i.subject for i in anew} == after and len(anew) == len(after)
    named = {i.subject: kit.apart(i.sentence, "changed") for i in anew}
    assert all(named[a] == ["recipe.json"] for a in named if a in meshes), named
    assert all(named[a] and "recipe.json" not in named[a] for a in named if a not in meshes), named


def test_a_saves_plan_shows_each_stage_no_longer_needed(laplace, here):
    """Fails if a value dropped from a study's sweep does not show the stages no case needs any more
    — the dropped case's mesh, its conversion, its solve, its read and its observe stage — rather than
    saying them made anew (workflow.md § 10: "the stages no longer needed")."""
    prepped()
    study = "studies/potential_distribution.toml"
    stages = {n.address for n in flow().graph.nodes}
    fewer = changed(laplace, study, "values = [0.1, 0.05, 0.025]", "values = [0.1, 0.05]")
    dropped = lines(saving(laplace, "study:potential_distribution", study, fewer)[1], "no-longer-needed", "made-anew")
    assert {i.code for i in dropped} == {"no-longer-needed"} and len(dropped) == 5
    assert all(steps(i) == PREP_IN_ELMER for i in dropped), [steps(i) for i in dropped]
    assert {i.subject for i in dropped} <= stages
    assert sorted(i.subject.split("/")[-2] for i in dropped) == ["convert", "mesh", "observe", "read", "solve"]


def test_a_saves_plan_shows_a_built_geometry_that_holds_not_a_group_the_contract_now_promises(laplace, here):
    """Fails if a group added to a component's contract that a finished geometry stage of a study
    pairing it holds not, as its `groups.json` says, is not shown as a warning at the group's key
    (workflow.md § 10: a built geometry's promise, "a group the contract now promises that a built
    geometry does not hold"; geometry.md § 5)."""
    prepped()
    (geometry,) = by_kind(flow())["geometry"]
    run = kit.finished_run(kit.folder_of(geometry))
    held = {g: {"dimension": d, "pieces": [{"dimension": d, "tag": 1, "centre": [0.0, 0.5, 0.0], "measure": 1.0}]}
            for g, d in (("domain", 2), ("left", 1), ("right", 1), ("sides", 1))}
    persist.write_json(run / "groups.json", documents.make("groups", dimension=2, groups=held, unpromised=[]))
    contract = "components/square/component.toml"
    typed = changed(laplace, contract, "sides = 1\n", "sides = 1\n# a corner\ncorner = 0\n")
    (said,) = lines(saving(laplace, "component:square", contract, typed)[1], "promise-not-held")
    assert (said.severity, said.file, said.key) == ("warning", contract, "groups.corner")


def test_a_saves_plan_shows_a_job_still_going_that_runs_a_stage_the_change_replaces(laplace, here):
    """Fails if a job still going that runs a stage the change makes anew is not shown, a warning on
    the job with its `job cancel` (workflow.md § 10: the jobs going, "a job still going that runs a
    stage the change makes anew. It runs on with what it was given"; "`job-going`, with `job cancel`
    of the job's folder its next step"; jobs.md § 5.5: the job table's `running` row) — a job started
    by hand, with no address, among them."""
    outcome = prepped()
    job = next(Path(j) for j in sequences(outcome) if Path(j).name != "geometry")
    kit.job_going(job)
    typed = changed(laplace, "mesh/uniform.toml", *kit.GROWTH)
    (going,) = lines(saving(laplace, "mesh:uniform", "mesh/uniform.toml", typed)[1], "job-going")
    assert (going.severity, going.subject) == ("warning", f"job:potential_distribution/local/{job.name}")
    assert [(a.call.operation, a.call.request) for a in going.next] == [("job.cancel", {"job": str(job)})]


# ------------------------------------------------------------------ a drawing that changes by itself (api.md § 2.3)

@pytest.mark.parametrize("going, expected", [
    ("the geometry job", True),
    ("a case's job", True),
    ("a case's job, its process ended", False),
    ("a stage's run, started by hand", True),
    ("a stage's run, started by hand, past its wall", False),
    ("a case's job started on another host, its runs ended", False),
])
def test_study_flow_says_it_is_live_while_a_job_or_a_run_of_its_drawing_goes(laplace, here, sleeper, going, expected):
    """Fails if `study flow` does not say it is live while a job of its drawing goes — the geometry job
    or a case's — or a stage's run started by hand goes, or still says so once that job's process
    ended, once that run went silent past its wall, or of a job started on another host — which cannot
    be asked from here — whose runs ended (api.md § 2.3: "a run of one of its stages has started, not
    ended and not passed its wall"; "A job started on another host whose start has no end record and no
    word cannot be asked from here; its runs' records say whether it is live"; jobs.md §§ 5.1, 5.2, rule
    5)."""
    outcome = prepped()
    geometry = Path(meshing(outcome))
    case = next(Path(j) for j in sequences(outcome) if Path(j) != geometry)
    if going == "the geometry job":
        kit.job_going(geometry)
    elif going.startswith("a case's job started on another host"):
        kit.job_going(case, host="elsewhere")
        for stage in runs.request_of(ctx(), case).stages:        # each by its path from the job's folder
            kit.finished_run((case / stage).resolve())
    elif going.startswith("a case's job"):
        kit.job_going(case, process=sleeper.identity.pid)
        if going.endswith("ended"):
            sleeper.end()
    else:                                    # `bash run.sh` in a stage folder: its run's start, no job's
        (stage,) = by_kind(flow())["geometry"]
        run = runs.next_run(ctx(), kit.folder_of(stage))
        run.mkdir()
        held = sleeper.identity
        runs.write(run / files().name("started"), runs.RunStarted(
            time="2026-01-01T00:00:00+00:00", host=dirs.host(), pid=held.pid, start=held.start, boot=held.boot,
            wall="1" if going.endswith("past its wall") else None))
        if going.endswith("past its wall"):                      # silent since long before its wall of 1 s
            os.utime(run / files().name("started"), (0, 0))
    assert flow().live is expected


# ------------------------------------------------------------------ the declarations a stage is derived by

def _solve_table(folder: Path, old: str, new: str) -> None:
    """The study's `[solve]` table, ``old`` there made ``new`` — its other tables kept."""
    study = folder / "studies" / "potential_distribution.toml"
    text = study.read_text()
    start, end = text.index("\n[solve]\n"), text.index("\n[meshing]\n")
    study.write_text(text[:start] + text[start:end].replace(old, new) + text[end:])


def test_a_study_stating_no_solve_is_an_error_project_check_finds_and_prep_refuses(laplace, here):
    """Fails if a study that states no `[solve]` is no error `project check` finds — so prep's
    refusal would send the person to a command that says nothing of it — or `study prep --engine`
    of it writes anything, or stops otherwise than as a study that does not load, `unloadable`, its
    next step `project check`: every prep names an engine, so every study's solve job needs its
    resources, stated (models.md § 5.1: `solve`, "required, as `[meshing]` is"; workflow.md § 7,
    the refusals)."""
    study = laplace / "studies" / "potential_distribution.toml"
    text_ = study.read_text()
    study.write_text(text_[:text_.index("\n[solve]\n")] + text_[text_.index("\n[meshing]\n"):])
    found = [i for i in kit.run("project.check", project="laplace_square").issues
             if i.file == "studies/potential_distribution.toml" and i.severity == "error"]
    assert [(i.code, i.key) for i in found] == [("unloadable", None)] and "solve" in kit.apart(found[0].sentence)
    with kit.refused(UsageError, "unloadable", "study:potential_distribution") as caught:
        prepped()
    assert [a.call.operation for a in caught.value.next] == ["project.check"]
    assert not (laplace / "runs").exists()


def _meshing_table(folder: Path, old: str, new: str) -> None:
    """The study's `[meshing]` table, ``old`` there made ``new`` — its other tables kept."""
    study = folder / "studies" / "potential_distribution.toml"
    text = study.read_text()
    start, end = text.index("\n[meshing]\n"), text.index("\n[observe]\n")
    study.write_text(text[:start] + text[start:end].replace(old, new) + text[end:])


@pytest.mark.parametrize("edit, elmer", [(_solve_table, "elmer-cuda"), (_meshing_table, "elmer")],
                         ids=["the solve asks GPUs", "only the meshing asks GPUs"])
def test_a_cases_job_runs_each_family_in_one_environment_the_gpu_one_where_a_stage_of_it_asks_gpus(
        laplace, edit, elmer):
    """Fails if a case's job runs the stages of one family in two environments — ElmerGrid's
    conversion in `elmer` while its solve, asking GPUs, runs in `elmer-cuda`, so a GPU node needs
    both — or sends a stage to a GPU environment where no stage of its family asks GPUs, as where only
    `[meshing]` asks some (jobs.md § 1.3: "A job uses one environment of each family"); if asking
    GPUs makes any stage another stage (workflow.md § 4); if a stage's `prepared.json` names another
    environment than its request; if a machine whose record lists exactly the environments the
    study's jobs use is told one of them is not installed; or if `study flow` shows a stage in
    another environment than its request names (jobs.md § 1.3: "Every reader of where a stage runs
    takes its answer, and none chooses again"; § 1: "One gatherer of a stage's facts … takes them
    from the run folder itself")."""
    expected = {("geometry", None): {"gmsh"}, ("mesh", "elmer"): {"gmsh"}, ("convert", "elmer"): {elmer},
                ("solve", "elmer"): {elmer}, ("read", "elmer"): {"postprocess"}, ("observe", "elmer"): {"postprocess"}}
    kit.apply("config.init", no_preamble=True, command="conda activate", cuda_architectures=["80"])
    write_record("local", **{env: FINGERPRINT for env in ("gmsh", elmer, "postprocess")})
    first = ids()
    edit(laplace, "gpus = 0", "gpus = 1")
    assert ids() == first
    outcome = prepped()
    assert outcome.ok()
    assert stage_environments(laplace) == expected
    for folder in sorted(run_folder(laplace).glob(f"*/*/{stage_file()}")):
        assert kit.prepared_of(folder.parent)["environment"] == \
            tomllib.loads((folder.parent / "job.toml").read_text())["environment"]
    assert not [i for i in outcome.issues if i.code == "not-installed"]
    label = catalogue.stages(ctx()).shown.environment
    assert [(n.address, [f.value for f in n.run if f.label == label]) for n in flow().graph.nodes] == \
        [(n.address, [tomllib.loads((kit.folder_of(n) / "job.toml").read_text())["environment"]])
         for n in flow().graph.nodes]


@pytest.mark.parametrize("project, forms", [
    ("laplace", None),
    ("translated", '["form/nodes", "form/field_along_line"]'),
], ids=["its form the read's", "its forms the read's and a translator's"])
def test_an_observe_stage_reads_its_solves_files_through_the_run_its_form_was_read_from(request, project, forms,
                                                                                        here):
    """Fails if an observe stage's request takes its solve's files or the engine's mesh report from
    their own stages' newest runs, or through any run but the one its standard form was read in — so
    the form and the files it hands the person's functions could be of two runs of the solve — an
    observe stage taking forms from the read and a translator through the read's; or if it takes
    anything of the geometry, which its program never reads (ADR 0027 decision 9: "what an observe
    stage hands of the mesh is the mesh its solve read"; workflow.md § 2.1, `takes_from`, the observe
    kind's `inputs`: its forms, its solve's `outputs` and the `report`; § 2.2: "It never comes from a
    newer run of a stage before it")."""
    folder = request.getfixturevalue(project)
    if forms is not None:
        kit.rewrite(folder / "observables" / "line_field" / "observables.toml", 'forms = ["form/field_along_line"]',
                    f"forms = {forms}")
    prepped()
    observes = sorted((folder / "runs" / "potential_distribution" / "local" / "observe").iterdir())
    assert observes
    for observe in observes:
        assert "geometry" not in {t["kind"] for t in made_of(observe)["record"]["takes_from"].values()}
        shares = tomllib.loads((observe / "job.toml").read_text())["shares"]
        held = [s for s in shares if Path(s["folder"]).parent.name in ("read", "translate")]   # its forms' stages
        (read,) = {s["folder"] for s in held if Path(s["folder"]).parent.name == "read"}
        assert held and not any(s.get("takes_from") for s in held)
        others = [s for s in shares if s not in held]
        assert others and all(s.get("takes_from", [])[:1] == [read] for s in others), others


def _right_normal_flux(laplace: Path) -> None:
    """The Laplace physics with a known flux crossing its right side in place of the bias."""
    physics = laplace / "physics" / "electrostatics.toml"
    text = physics.read_text()
    start = text.index("[conditions.right]")
    end = text.index("[conditions.sides]")
    physics.write_text(text[:start] + '[conditions.right]\nkind = "normal_flux"\nvalue = {value = 1e-9, unit = "C/m^2"}\n\n'
                       + text[end:])


def test_the_writer_is_handed_femkits_convention_with_the_engines_row_and_the_solve_takes_its_sign(laplace, here):
    """Fails if a solve's writer is handed a condition's value otherwise than in femkit's convention,
    with the engine's row for it beside it — a flux femkit states as n . D = q handed as q, Elmer's
    row holding it as its keyword's −q — or a material's property otherwise than by femkit's name, its
    row the engine's keyword, sign and unit; if the solve's record does not hold the flux line's own
    row, its section, keyword, sign and unit, and no reason, a line the engine writes; or the solve's
    parameters do not take each by its row's keyword with its row's sign (models.md § 9.1: "Every
    value is in its row's unit, with its row's sign"; § 9.4: "of each row, its level or its choice, its
    section, its keyword or its word, its sign, its unit and its hook, and the reason of a row the
    engine lacks"; materials.md § 8: "The match applies the row, as it applies a condition's row")."""
    from femkit.programs.engines.elmer import parser
    _right_normal_flux(laplace)
    assert prepped().ok()
    solve = sorted((run_folder(laplace) / "solve").iterdir())[0]
    (given,) = made_of(solve)["record"]["documents"]["writer_input"]
    lines = {line["key"]: line for line in given["lines"]}
    flux, material = lines["conditions.normal_flux.value"], lines["properties.relative_permittivity"]
    ((flux_value,), (permittivity,)) = flux["values"], material["values"]
    assert (flux_value["value"], flux_value["unit"]) == (1e-09, "C/m^2")
    assert {k: flux["row"][k] for k in ("keyword", "sign", "unit", "section", "lacks")} == {
        "keyword": "Surface Charge Density", "sign": -1, "unit": "C/m^2", "section": "boundary_condition",
        "lacks": None}
    assert {k: material["row"][k] for k in ("keyword", "sign", "unit", "section")} == {
        "keyword": "Relative Permittivity", "sign": 1, "unit": "1", "section": "material"}
    flux = flux_value
    rows = {r["handle"]: r for r in json.loads((solve / "parameters.json").read_text())["rows"]}
    assert (rows[flux["handle"]]["keyword"], rows[flux["handle"]]["asked"]) == (
        "Surface Charge Density", parser.NEGATED.format("1e-09"))
    assert (rows[permittivity["handle"]]["keyword"], rows[permittivity["handle"]]["asked"]) == (
        "Relative Permittivity", "1.0")


def test_a_steps_kind_its_physics_meaning_and_the_numerics_stay_lines_of_the_case_each_by_its_row(laplace, here):
    """Fails if the match, reading `keys.toml`, leaves out or misnames a line of the case's step kind,
    its physics' meaning or its numerics, so the engine would run on its own default (translation.md
    §§ 4, 7: "the case's lines — each step's kind, each physics' meaning, the numerics, the
    constants"): the Laplace study solved iteratively, to a tolerance, so the row its `when` gates
    is written too, a solve's lines of its step that stand on no group are exactly the step's kind,
    the physics' meaning, the element — its family and its degree, one choice — the solver's kind and
    its tolerance, each holding the value the study and the physics state, and the row of Elmer's map
    its choice names."""
    from femkit.programs.engines import form
    kit.iterative(laplace)
    assert prepped().ok()
    solve = sorted((run_folder(laplace) / "solve").iterdir())[0]
    (given,) = made_of(solve)["record"]["documents"]["writer_input"]
    own = {line["key"]: line for line in given["lines"]
           if line["made"] == form.ROW and line["step"] is not None and line["group"] is None}
    assert {key: (line["row"]["at"], [v["value"] for v in line["values"]]) for key, line in own.items()} == {
        "steps.kind": ("stationary", ["stationary"]), "meaning": ("per unit depth", ["per unit depth"]),
        "numerics.element": ("lagrange/1", ["lagrange", 1]), "numerics.solver.kind": ("iterative", ["iterative"]),
        "numerics.solver.tolerance": (None, [1e-10])}
    rows = dict(catalogue.engine(kit.ctx(), "elmer").maps["electrostatics"].rows())
    for key, line in own.items():
        row = rows[(*key.split("."), *filter(None, [line["row"]["at"]]))]
        assert {k: line["row"][k] for k in ("section", "keyword", "word")} == {
            "section": row.section, "keyword": row.keyword, "word": row.word}, key


def _cornered(laplace: Path) -> None:
    """The Laplace square with a point of it, `corner`, filled with a material: a level a 2-D frame's
    route keeps no group of in either engine — ElmerGrid keeping the names of bodies and faces alone,
    Netgen keeping no group of points in 2-D (mesh.md § 3)."""
    component = laplace / "components" / "square" / "component.toml"
    kit.rewrite(component, "sides = 1\n", "sides = 1\ncorner = 0\n")
    component.write_text(component.read_text() + '\n[assign.corner]\nmaterial = "vacuum"\n')


def _faced(laplace: Path) -> None:
    """The Laplace square with a face of it, `left`, given a material: a line both engines' maps lack,
    each reading a material on a body alone (models.md § 9.1)."""
    component = laplace / "components" / "square" / "component.toml"
    component.write_text(component.read_text() + '\n[assign.left]\nmaterial = "vacuum"\n')


def _charged(laplace: Path) -> None:
    """The Laplace physics with the free charge its file holds commented out: a charge density
    spread through the square's body."""
    physics = laplace / "physics" / "electrostatics.toml"
    kit.rewrite(physics, "# [sources]\n# [sources.charge]\n", "[sources]\n[sources.charge]\n")
    kit.rewrite(physics, '# kind = "charge_density"\n', 'kind = "charge_density"\n')
    kit.rewrite(physics, '# on = "domain"\n', 'on = "domain"\n')
    kit.rewrite(physics, '# value = {value = 1e-12, unit = "C/m^3"}', 'value = {value = 1e-12, unit = "C/m^3"}')


def _two_charges(laplace: Path) -> None:
    """The Laplace physics with two charge densities in its one body, `domain`."""
    _charged(laplace)
    physics = laplace / "physics" / "electrostatics.toml"
    physics.write_text(physics.read_text() + '\n[sources.more]\nkind = "charge_density"\non = "domain"\n'
                                             'value = {value = 2e-12, unit = "C/m^3"}\n')


#: Each case a line of is `unsupported` in an engine, by its engine: what makes it, and each line's
#: origin with the values its reason sets apart — the stage that drops a level; for two lines on one
#: keyword, both (translation.md § 5).
UNSUPPORTED = [
    ("elmer", _cornered, {"component:square:assign.corner": ["elmergrid"]}),
    ("ngsolve", _cornered, {"component:square:assign.corner": ["netgen"]}),
    *((engine, _faced, {"component:square:assign.left": []}) for engine in ("elmer", "ngsolve")),
    ("ngsolve", kit.iterative, {"study:potential_distribution:numerics.solver.kind": [],
                             "study:potential_distribution:numerics.solver.tolerance": []}),
    *((engine, _two_charges, {f"physics:electrostatics:sources.{name}.value": [
        "physics:electrostatics:sources.charge.value", "physics:electrostatics:sources.more.value"]
        for name in ("charge", "more")}) for engine in ("elmer", "ngsolve"))]


def held_back(laplace: Path) -> dict:
    """The study's held-back record, read as data (workflow.md § 6)."""
    return json.loads((laplace / "computed" / "potential_distribution" / "held_back.json").read_text())


@pytest.mark.parametrize("engine, change, lines", UNSUPPORTED,
                         ids=["elmer-a point", "ngsolve-a point", "elmer-a face material",
                              "ngsolve-a face material", "ngsolve-iterative", "elmer-two charges",
                              "ngsolve-two charges"])
def test_an_unsupported_line_holds_back_its_solves_alone_and_prep_writes_every_other_stage(laplace, here, engine,
                                                                                            change, lines):
    """Fails if `study prep` writes a solve one of whose lines the match gives `unsupported`, refuses the
    study for it, or holds back more than that solve — rather than one `match-open` warning per line,
    its subject the line's origin, every other stage written and prep exiting 0 (models.md § 7;
    workflow.md § 6; jobs.md § 5.5, `hold`). The lines: a material filling a point of the square, a
    level the route keeps no group of in a 2-D frame, its reason naming the stage that drops it; a
    material on a face, which both engines' maps lack;
    NGSolve's iterative solve, its row's reason; two charge densities in one body, each writing one
    keyword in one section, the reason naming both (translation.md § 5). Or if an observe stage taking
    from a held-back solve, its script reading what the engine was given, is handed any name under
    `defs.engine`, which no input was written for (workflow.md § 4: "Where its solve is held back, an
    observe stage's document holds no name under `defs.engine`")."""
    change(laplace)
    kit.rewrite(laplace / "observables" / "midpoint_potential" / "observe.py", "    centre = defs.side / 2",
                "    centre = defs.side / 2 + 0 * defs.engine.conditions.right.value")
    assert [i for i in kit.run("project.check", project="laplace_square").issues if i.severity == "error"] == []
    _, plan, _ = kit.planned("study.prep", project="laplace_square", study="potential_distribution", engine=engine)
    outcome = prepped(engine=engine)
    for issues in (plan.issues, outcome.issues):
        opened = [i for i in issues if i.code == "match-open"]
        assert sorted(i.subject for i in opened) == sorted(lines)
        assert {i.severity for i in opened} == {"warning"}
        for i in opened:
            assert set(lines[i.subject]) <= set(kit.apart(i.sentence)), (i.subject, kit.apart(i.sentence))
    assert outcome.ok()
    solves = [r for r in outcome.stages if r.stage.split("/")[-2] == "solve"]
    assert solves and all((r.does, r.state) == (["hold"], "held_back") for r in solves)
    assert not (run_folder(laplace) / "solve").exists()
    assert all(Path(r.folder).is_dir() for r in outcome.stages if r not in solves)
    observed = list((run_folder(laplace) / "observe").iterdir())
    assert observed and all("engine" not in one["defs"] for f in observed
                            for one in documents.read(str(f / "values.json"), documents.DEFS)["sets"])
    assert {r.stage.split("/")[-2] for r in outcome.stages if r not in solves} >= {"geometry", "mesh", "read",
                                                                                   "observe"}
    ids = {n.address.rsplit("/", 1)[1] for n in flow(engine=engine).graph.nodes if n.kind == "solve"}
    record = held_back(laplace)["stages"]
    assert set(record) == ids
    assert all({(f["code"], f["subject"]) for f in held["findings"]} == {("match-open", o) for o in lines}
               for held in record.values())


def _own_mesh(laplace: Path, definitions: Path) -> None:
    """The Laplace square's component writing a mesh of its own, which only Elmer's route takes
    (`kit.elmer_alone`), and a point of it filled with a material, a level that route keeps no group of in
    a 2-D frame."""
    kit.elmer_alone(laplace, definitions)
    _cornered(laplace)


def _offered(steps) -> list[tuple]:
    """Each next step as data: its operation, its request, and each value it asks with the names it may
    take (web.md § 7.2)."""
    def names(held: dict) -> list[str] | None:
        return held.get("enum") or next((a["enum"] for a in held.get("anyOf", []) if "enum" in a), None)
    return [(a.call.operation, a.call.request, {f.field: names(f.json_schema) for f in a.fills}) for a in steps]


#: The lines held back in each case of the next test, by their origins.
ITERATIVE = ["study:potential_distribution:numerics.solver.kind", "study:potential_distribution:numerics.solver.tolerance"]


@pytest.mark.parametrize("change, engine, others, lines", [
    (lambda laplace, _: kit.iterative(laplace), "ngsolve", ["elmer"], ITERATIVE),
    (_own_mesh, "elmer", [], ["component:square:assign.corner"])], ids=["another engine can", "none can"])
def test_a_held_back_solve_reads_held_back_wherever_its_case_is_shown_and_offers_only_steps_that_exist(
        laplace, here, definitions, change, engine, others, lines):
    """Fails if a solve held back in one engine reads otherwise than `held_back` in `study flow` or
    `case show` once the study is prepped in another engine, says not the line and its reason there,
    shows a folder it has not, or offers any step but the study's prep, its engine asked among the
    other engines that can solve it — none where none can; or if a stage taking from it reads otherwise
    than `blocked`, offering its steps (workflow.md § 6: "keeps every other entry"; "each held-back
    stage carries its findings, each with the stage's next steps"; jobs.md § 5.5, row 1: "It offers only
    steps that exist"; "An engine can solve it here where it is one of the study's `solvers` and its map
    takes every line of the stage's case"; row 2: "a stage it takes from is held back or blocked"; "So a
    read and an observe stage that take from a held-back solve read `blocked`, *needs attention*, and
    offer the held-back solve's steps"; a translate stage among them, the second of a chain blocked only
    through the first and the read, "through any blocked stage between them"; core.md § 7: "Where the
    names its facts give are none, there is nothing to choose, and the action offers no step")."""
    kit.translators(laplace)
    change(laplace, definitions)
    outcome = prepped(engine=engine)
    for other in others:
        prepped(engine=other)
    offered = [("study.prep", {"project": "laplace_square", "study": "potential_distribution", "machine": "local"},
                {"engine": others})] if others else []
    drawn = flow(engine=engine).graph.nodes
    nodes = [n for n in drawn if n.kind == "solve"]
    assert nodes and {n.state for n in nodes} == {"held_back"}
    assert all(_offered(n.actions) == offered for n in nodes)
    for n in nodes:                                   # the line and its reason, beside it, with its steps
        found = [i for i in n.issues if i.code == "match-open"]
        assert sorted(i.subject for i in found) == sorted(lines) and all(_offered(i.next) == offered for i in found)
    after = [n for n in drawn if n.kind in ("read", "translate", "observe")]
    assert any(n.kind == "translate" for n in after)
    assert after and all((n.state, n.shows, _offered(n.actions)) == ("blocked", "needs attention", offered)
                         for n in after)
    warnings = [i for i in outcome.issues if i.code == "match-open"]
    assert warnings and all(_offered(i.next) == offered for i in warnings)
    for other in others:
        assert all(kit.folder_of(n).is_dir() for n in flow(engine=other).graph.nodes if n.kind == "solve")
    for case in outcome.added:
        shown = kit.run("case.show", project="laplace_square", case=case).stages
        solves = {s.engine: (s.state, s.folder) for s in shown if s.stage.split()[0] == "solve"}
        assert solves[engine] == ("held_back", "") and set(solves) == {engine, *others}


def record_of(laplace: Path, node) -> object:
    """A stage's record, as its folder's `stage.json` holds it, or, for a stage held back, which has no
    folder, as the held-back record keeps it (workflow.md §§ 4, 6)."""
    from femkit.workflow import held_back as kept, identity
    folder = stage_at(laplace, node.address)
    if folder.is_dir():
        return identity.read(kit.ctx(), folder).value.record
    held = kept.stages_of(kept.read(laplace / "computed" / "potential_distribution" / "held_back.json"))
    return held[node.address.rsplit("/", 1)[1]].record


def test_a_solves_card_names_each_line_its_engine_lacks_by_its_origin(laplace, here):
    """Fails if `study flow`'s graph, on a prepped study, gives a solve's node no fact under the
    label `[shown]` declares for what its lines became, or one that does not name the line its engine
    lacks by its origin; or gives one to a stage of no such line. The solve: in NGSolve, one held
    back by its iterative solver, its solver's line `unsupported` (translation.md § 5: "`case show`
    and the page read the outcomes there, and say them beside the stage: each line the engine
    lacks"; web.md § 7.6: "on a solve, each line its engine lacks")."""
    kit.iterative(laplace)
    assert prepped(engine="ngsolve").ok()
    label = catalogue.stages(kit.ctx()).shown.outcomes
    nodes = flow(engine="ngsolve").graph.nodes
    lined = [n for n in nodes if n.kind == "solve"]
    assert lined and all(not [f for f in n.facts if f.label == label] for n in nodes if n not in lined)
    for n in lined:
        (said,) = [f.value for f in n.facts if f.label == label]
        assert "study:potential_distribution:numerics.solver.kind" in said, (n.address, said)


def test_a_held_back_solve_in_a_job_going_reads_held_back_and_offers_its_own_steps(laplace, here):
    """Fails if a solve held back reads `in_job` while its case's job goes — prep leaving it to that job,
    its warning's next step that job's cancel — rather than `held_back`, prep holding it back and its
    warning offering its own steps; or if a read or an observe stage taking from it reads `in_job`
    there, rather than `blocked` (jobs.md § 5.5, row 1: "It comes first: a held-back stage never runs,
    so no job going runs it, though its job lists it"; row 2: "It never runs in this engine while so:
    `job.sh` leaves out every stage that takes from a held-back one, directly or through another (§ 4.2), so
    no job going runs it either")."""
    kit.iterative(laplace)
    first = prepped(engine="ngsolve")
    kit.job_going(next(Path(j.job) for j in first.jobs if Path(j.job).name != "geometry"))
    outcome = prepped(engine="ngsolve")
    solves = [r for r in outcome.stages if r.stage.split("/")[-2] == "solve"]
    assert solves and all((r.state, r.does) == ("held_back", ["hold"]) for r in solves)
    after = [r for r in outcome.stages if r.stage.split("/")[-2] in ("read", "observe")]
    assert after and {r.state for r in after} == {"blocked"}
    shown = [n for n in flow(engine="ngsolve").graph.nodes if n.kind in ("read", "observe")]
    assert shown and {n.state for n in shown} == {"blocked"}
    offered = [("study.prep", {"project": "laplace_square", "study": "potential_distribution", "machine": "local"},
                {"engine": ["elmer"]})]
    warnings = [i for i in outcome.issues if i.code == "match-open"]
    assert warnings and all(_offered(i.next) == offered for i in warnings)


# ------------------------------------------------------------------ the record holds nothing of how a stage runs (R2)

def _walk(held) -> list[str]:
    """Every key of a JSON value, at any depth."""
    if isinstance(held, dict):
        return [*held, *(k for v in held.values() for k in _walk(v))]
    if isinstance(held, list):
        return [k for v in held for k in _walk(v)]
    return []


def test_a_stages_record_holds_nothing_of_how_it_runs_nor_a_sentence_or_path_of_femkits(laplace, here):
    """Fails if a stage's record names the environment it runs in or its machine, or a solve's
    writer input holds a sentence femkit writes beside a value — an origin, a default's reason — or
    the form's schema, or a read's or an observe stage's documents name the environment or a path of
    femkit's code, or the observe stage's document holds the one store's spelling of what it declares
    — a unit's SI spelling, a description (workflow.md § 4: "It holds no environment, machine, process
    count, thread or GPU, no sentence of femkit's, and no code path or schema version of femkit's"; "It
    never holds the one store's spelling of them, which is femkit's code: a unit's SI spelling, a
    description, an attribute's name"; ADR 0037 decision 1), or a read's or an observe stage's holds
    the case's point otherwise than as data, each axis's value as the case holds it, or a file's shape
    ("The point is data ... No shape of a file the stage writes is among them either")."""
    prepped()
    for kind in ("geometry", "mesh", "convert", "solve", "read", "observe"):
        for folder in (run_folder(laplace) / kind).iterdir():
            held = made_of(folder)["record"]
            assert not {"environment", "machine"} & set(_walk(held)), (kind, folder.name)
    (solve, *_) = sorted((run_folder(laplace) / "solve").iterdir())
    (given,) = made_of(solve)["record"]["documents"]["writer_input"]
    assert given["groups"] and not {"origin", "schema"} & set(_walk(given))
    (observe, *_) = sorted((run_folder(laplace) / "observe").iterdir())
    held = made_of(observe)["record"]["documents"]["observe"]
    assert "environment" not in held["attributes"]
    assert not {store.UNITS, store.LONG_NAME} & set(_walk(held))     # the one store's spelling: femkit's code
    for kind in ("read", "observe"):                                   # the point as data, and no file's shape
        for folder in (run_folder(laplace) / kind).iterdir():
            given = made_of(folder)["record"]["documents"][kind]["attributes"]
            (size,) = given["point"].values()
            assert store.SCHEMA not in given and isinstance(size, dict), (kind, given)
            assert (size["dimension"], Fraction(size["value"]) in {Fraction(1, 10), Fraction(1, 20), Fraction(1, 40)}) \
                == ({"length": 1}, True), (kind, given)


def test_femkit_rewording_a_sentence_it_writes_beside_a_value_makes_no_solve_anew(laplace, here, definitions):
    """Fails if a sentence femkit writes beside a value it hands the engine — the reason of one of
    the engine's defaults — reworded, makes any stage anew, while the rendered input still shows the
    new sentence (workflow.md § 4: "the sentences femkit writes beside the values … so femkit
    rewording a sentence makes no solve anew"; models.md § 9.4: "never the sentences femkit writes
    beside them")."""
    first = ids()
    kit.rewrite(definitions / "engines" / "elmer" / "formulations" / "electrostatics.toml",
                'why = "the direct solver that runs on one rank and on several"',
                'why = "the direct solver, which runs on one rank and on several"')
    assert ids() == first
    prepped()
    (solve, *_) = sorted((run_folder(laplace) / "solve").iterdir())
    assert "the direct solver, which runs on one rank" in (solve / "case.sif").read_text()


def test_a_stage_is_the_same_on_every_machine_its_folder_in_that_machines_run_folder(laplace, here):
    """Fails if another machine's record names other stages than this machine's — the same study,
    the same engine — or a stage's folder lies elsewhere than in the run folder of the machine
    chosen, `runs/<study>/<machine>/<kind>/<id>/`, another machine's line naming it from the project's
    folder, where that line is typed (jobs.md § 1: "A second machine is a second run
    folder … a stage has the same ID in both"; workflow.md § 4: "So the same stage, prepared for
    another machine … is the same stage, with the same ID"; ADR 0037 decisions 1, 7; web.md § 7.2,
    `on`)."""
    write_record("other", identity="elsewhere", **SOLVED)
    prepped(machine="local"), prepped(machine="other")      # each stage's folder there, to be opened
    here_, there = flow(machine="local").graph.nodes, flow(machine="other").graph.nodes
    assert {n.address for n in here_} == {n.address for n in there}
    for nodes, machine, at, on in ((here_, "local", laplace, None), (there, "other", Path(), "other")):
        for n in nodes:
            kind, id_ = n.address.split("/")[-2:]
            assert (kit.folder_of(n), n.opens.on) == (at / "runs" / "potential_distribution" / machine / kind / id_, on)


def test_a_run_folder_whose_copy_of_its_machines_record_is_another_machines_is_refused(laplace, here):
    """Fails if, once this machine's record names another machine than the copy a study's run
    folder keeps — a project moved whole, with its runs, to another machine — `study prep` writes
    into that run folder, rather than refusing, `machine-differs`, naming both, before anything is
    written; or `study flow` refuses rather than drawing the stages and carrying it as a warning
    (jobs.md § 1: "Prep, and every command given `--machine NAME`, refuse a run folder whose copy
    names another machine"; workflow.md § 7: the machine step's refusals)."""
    prepped()
    before = sorted(p for p in run_folder(laplace).rglob("*"))
    write_record("local", identity="elsewhere", **SOLVED)
    with kit.refused(Refused, "machine-differs", str(run_folder(laplace))) as caught:
        kit.planned("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    assert kit.apart(caught.value.sentence, "named") == ["elsewhere"]
    assert kit.apart(caught.value.sentence, "copied") == [dirs.host()]
    assert sorted(p for p in run_folder(laplace).rglob("*")) == before
    result = flow()
    assert [i.severity for i in result.issues if i.code == "machine-differs"] == ["warning"]
    assert result.graph.nodes and all((n.state, n.run, n.opens) == (None, [], None)    # drawn without a machine
                                      for n in result.graph.nodes)


def test_a_study_named_with_a_step_that_is_its_machine_is_refused_at_prep(laplace, here):
    """Fails if a study whose name has a step that is the name of the machine it is prepared for —
    so `runs/<study>/<machine>/` would lie inside another study's folder — is prepared, rather than
    refused by prep, which knows the machine, naming the study and the machine, before anything is
    written; or `project check`, which knows no machine, finds it (projects.md § 5)."""
    folder = laplace / "studies" / "sweeps" / "local.toml"
    folder.parent.mkdir(parents=True)
    (laplace / "studies" / "potential_distribution.toml").rename(folder)
    kit.rewrite(laplace / "project.toml", '"potential_distribution"', '"sweeps/local"')
    kit.rewrite(laplace / "observables" / "midpoint_potential" / "observables.toml", '"potential_distribution"',
                '"sweeps/local"')
    assert not [i for i in kit.run("project.check", project="laplace_square").issues if i.severity == "error"]
    with kit.refused(Refused, "machine-in-name", "study:sweeps/local") as caught:
        kit.planned("study.prep", engine="elmer", project="laplace_square", study="sweeps/local")
    assert kit.apart(caught.value.sentence, "machine") == ["local"]
    assert not (laplace / "runs").exists() and not (laplace / "cases").exists()


def test_the_folders_a_studys_files_no_longer_make_are_listed_and_kept(laplace, here):
    """Fails if, once a change to a study's recipe makes its meshes and what follows them anew, prep
    and `study flow` do not list, for the engine, each stage folder no current case uses — the old
    meshes, conversions, solves, reads and observe stages — and each job folder holding no stage the
    study still makes, the job of a case it no longer makes, or list the geometry, still used, or a
    case's job it still makes, written again, or remove any of them (workflow.md § 4: "The stage
    folders no current case uses are listed … femkit removes none of them"; jobs.md § 1.2)."""
    first = prepped()
    old = {str(kit.folder_of(n)) for n in flow().graph.nodes if n.kind != "geometry"}
    kit.rewrite(laplace / "mesh" / "uniform.toml", *kit.GROWTH)
    kit.rewrite(laplace / "studies" / "potential_distribution.toml", "values = [0.1, 0.05, 0.025]",
                "values = [0.1, 0.05]")
    again = prepped()
    assert set(again.unused_stages) == old and all(Path(f).is_dir() for f in old)
    gone = {str(run_folder(laplace) / "jobs" / "size-0.025m-elmer")}
    assert set(again.unused_jobs) == gone and all(Path(f).is_dir() for f in gone)
    shown = flow()
    assert (set(shown.unused_stages), set(shown.unused_jobs)) == (old, gone)
    assert first.unused_stages == [] and first.unused_jobs == []


def test_a_saves_impact_on_a_study_whose_stages_cannot_form_compares_no_stage_and_says_why(laplace, here):
    """Fails if, where a change leaves a study whose cases cannot be made, a save's impact reads it
    as a study with no stages — every stage no longer needed, a job going warned of — rather than
    saying the one reason its stages cannot form, `not-compared`, and comparing none (workflow.md
    § 10: "Where the stages cannot form on either side, why, by the one reason deriving gives (§ 3),
    and no stage compared")."""
    prepped()
    broken = changed(laplace, PHYSICS_FILE, 'kind = "insulating"', 'kind = "grounded"')
    impact = lines(saving(laplace, PHYSICS, PHYSICS_FILE, broken)[1])
    codes = [i.code for i in impact]
    assert "not-compared" in codes and not {"no-longer-needed", "made-anew", "job-going"} & set(codes)
    (said,) = [i for i in impact if i.code == "not-compared"]
    assert "elmer" in kit.apart(said.sentence) and said.next


def test_an_observables_definitions_are_handed_each_by_its_declared_type(laplace, here):
    """Fails if a definition `observe.py` reads through `defs` is handed to its observe stage other than
    by its declared type — a whole number as a float, a complex one as nothing — or is missing from
    the values document its stage is handed, or is not in its record (workflow.md § 4: "A stage's
    record holds the values its scripts read"; translation.md § 9; models.md § 5.2: "Each is a plain
    number of its type")."""
    with open(laplace / "project.toml", "a", encoding="utf-8") as f:
        f.write('\n[definitions.layers]\ntype = "int"\nvalue = 4\nunit = "1"\n\n'
                '[definitions.amplitude]\ntype = "complex"\nvalue = [1.0, 0.5]\nunit = "V"\n')
    kit.rewrite(laplace / "observables" / "midpoint_potential" / "observe.py", "    centre = defs.side / 2",
                "    centre = defs.side / 2 + 0 * defs.layers * abs(defs.amplitude)")
    prepped()
    for folder in (run_folder(laplace) / "observe").iterdir():
        (handed,) = documents.read(str(folder / "values.json"), documents.DEFS)["sets"]
        defs = handed["defs"]
        assert defs == {"side": 1.0, "layers": 4, "amplitude": {"complex": [1.0, 0.5]}}
        assert type(defs["layers"]) is int
        (held,) = made_of(folder)["record"]["documents"]["observe"]["sets"]
        assert held["defs"] == defs


def test_a_groups_name_under_defs_is_handed_as_the_component_promises_it(slab, here):
    """Fails if a group an observables script names through `defs.groups.<group>.name` reaches its
    observe stage's values document as other than its own name as the component promises it, so the
    script picks none of that layer's nodes out of `form/nodes` (translation.md § 9). The layered
    capacitor as it ships, its two parts reading the groups' names, prepped in Elmer: `valued` is the
    same for every engine (translation.md § 9's table: `defs.groups.<group>.name`, "its own name as
    text, as the component promises it")."""
    assert prepped("slab").ok()
    read = set()
    for folder in (run_folder(slab) / "observe").iterdir():
        (handed,) = documents.read(str(folder / "values.json"), documents.DEFS)["sets"]
        groups = handed["defs"]["groups"]
        assert {g: held.get("name") for g, held in groups.items()} == {g: g for g in groups}
        read |= set(groups)
    assert {"low", "high"} <= read


def test_a_script_reads_only_its_values_document_and_a_read_not_found_fails_at_once_naming_it(laplace, here):
    """Fails if `project.definitions`, run by hand in a stage's folder as `project stubs` writes it,
    hands a value its values document does not hold — a definition the project holds but the script
    does not read, a length in metres, or `defs.materials` read by the material of a group no material
    fills, `None`, a key read as a name — rather than failing at once, `AttributeError` naming the chain
    read up to the first name not held; or hands what it does hold other than as written (translation.md
    § 9: "A read the static reader did not find is not in the document, so it fails at once"; "a table
    is read by a key as by a name"; "The module never reads a value that the stage's record does not
    hold"; ADR 0034 decision 12)."""
    import sys
    script = laplace / "observables" / "midpoint_potential" / "observe.py"
    with open(script, "a", encoding="utf-8") as f:                # `left`, a group no material fills
        f.write("\n\ndef permittivity_left(case):\n"
                "    return defs.materials[defs.groups.left.material].relative_permittivity\n")
    prepped()
    (geometry,) = (run_folder(laplace) / "geometry").iterdir()
    assert kit.apply("project.stubs", project="laplace_square").ok()

    def by_hand(folder: Path, reads: tuple[str, ...]) -> list:
        """Each of ``reads`` evaluated by hand in ``folder``: its value, or `AttributeError` and its name."""
        read = ("import json\nimport project.definitions as defs\n\n\n"
                "def get(read):\n"
                "    try:\n        return eval(read)\n"
                "    except AttributeError as exc:\n        return ['AttributeError', exc.name]\n\n\n"
                f"print(json.dumps([get(r) for r in {reads!r}]))\n")
        ran = subprocess.run([sys.executable, "-c", read], cwd=folder, capture_output=True, text=True, timeout=60,
                             env={**os.environ, "PYTHONPATH": str(laplace / ".femkit" / "python")})
        assert ran.returncode == 0, ran.stderr
        return json.loads(ran.stdout)

    assert by_hand(geometry, ("defs.frame.side", "defs.bias", "defs.side", "defs.frame.gap")) == [
        1.0, ["AttributeError", "bias"], ["AttributeError", "side"], ["AttributeError", "frame.gap"]]
    observe = sorted((run_folder(laplace) / "observe").iterdir())[0]
    assert by_hand(observe, ("defs.materials[defs.groups.left.material]",)) == [["AttributeError", "materials.None"]]


def test_project_stubs_writes_the_module_and_its_stub_where_a_script_run_by_hand_finds_them(laplace, here):
    """Fails if the module `project stubs` writes into the project does not read a stage folder's
    `values.json` when a script is run by hand there with `<project>/.femkit/python` on Python's path;
    if its stub does not lie beside it, declaring at its top level each first name of the list over
    every study of the project; or if a second run does not write the folder again (translation.md
    § 9: "`femkit project stubs` writes the module into your project ... With that folder on Python's
    path, the module reads `values.json` in the folder you run in"; § 10: "The folder is femkit's,
    written again on each run"); or if it does not write femkit's store and comparison, with every
    module their chain reaches, under `.femkit/python/femkit/`, where that script imports each by its
    full name (translation.md § 9: "it writes each module of femkit's a script may import (above),
    with every module its chain reaches")."""
    import ast
    import sys
    assert kit.apply("project.stubs", project="laplace_square").ok()
    python = laplace / ".femkit" / "python"
    stub = python / "project" / "definitions.pyi"
    declared = {n.target.id for n in ast.parse(stub.read_text(encoding="utf-8")).body if isinstance(n, ast.AnnAssign)}
    listed = kit.run("project.defs", project="laplace_square", study="potential_distribution").names
    assert declared == {n.name.split(".")[0] for n in listed}
    stub.write_text("not a stub\n", encoding="utf-8")
    assert kit.apply("project.stubs", project="laplace_square").ok()
    assert {n.target.id for n in ast.parse(stub.read_text(encoding="utf-8")).body
            if isinstance(n, ast.AnnAssign)} == declared                  # written again
    assert prepped().ok()
    (geometry,) = (run_folder(laplace) / "geometry").iterdir()
    ran = subprocess.run([sys.executable, "-c", "import json\nimport sys\nimport project.definitions as defs\n"
                                                "import femkit.programs.store\nimport femkit.programs.compare\n"
                                                "print(json.dumps([defs.frame.side, sorted(m.__file__ for n, m in "
                                                "sys.modules.items() if n == 'femkit' or n.startswith('femkit.'))]))"],
                         cwd=geometry, capture_output=True, text=True, timeout=60,
                         env={**os.environ, "PYTHONPATH": str(python)})
    assert ran.returncode == 0, ran.stderr
    (handed,) = documents.read(str(geometry / "values.json"), documents.DEFS)["sets"]
    side, imported = json.loads(ran.stdout)
    assert side == handed["defs"]["frame"]["side"]
    assert imported and all(Path(f).is_relative_to(python / "femkit") for f in imported)


@pytest.mark.parametrize("name", ["os", "json"])
def test_a_definition_named_as_a_module_the_module_imports_reads_as_your_value_by_hand(laplace, here, name):
    """Fails if a definition of yours named as a module `project.definitions` imports, `os` or `json`,
    reads under `defs` as that module rather than your value when your script runs by hand in its
    stage's folder (framework.md § 1.1, rule 3: "so none hides a name of the person's"; translation.md
    § 9)."""
    with open(laplace / "project.toml", "a", encoding="utf-8") as f:
        f.write(f'\n[definitions.{name}]\ntype = "float"\nvalue = 0.25\nunit = "1"\n')
    kit.rewrite(laplace / "observables" / "midpoint_potential" / "observe.py", "    centre = defs.side / 2",
                f"    centre = defs.side / 2 + 0 * defs.{name}")
    assert prepped().ok()
    assert kit.apply("project.stubs", project="laplace_square").ok()
    (observe, *_) = by_kind(flow())["observe"]
    folder = door.stage_folder(kit.opened(laplace), "potential_distribution", "local", "observe",
                               observe.address.split("/")[-1])
    ran = subprocess.run([sys.executable, "-c", "import json; import project.definitions as defs; "
                                                f"print(json.dumps(defs.{name}))"],
                         cwd=folder, capture_output=True, text=True, timeout=60,
                         env={**os.environ, "PYTHONPATH": str(laplace / ".femkit" / "python")})
    assert ran.returncode == 0, ran.stderr
    assert json.loads(ran.stdout) == 0.25


def test_each_read_of_defs_a_script_makes_is_in_its_stages_values_document_and_nothing_else(laplace, here):
    """Fails if a read of `defs` at a geometry script's top level, or in a function it calls, is not in
    its stage's values document, or anything the script does not read is; if a definition reaches it
    other than by its declared type — a `float` written as a whole number handed as an `int`; or if
    `project check` says such a script — the usual Gmsh style, reading at its top level — breaks a rule
    (translation.md § 9: "It reads the whole file"; "A definition declared `int` reaches it as a whole
    number, any other as a real one, each by its declared type"; workflow.md § 4: "A stage's record
    holds the values its scripts read, and no others")."""
    with open(laplace / "project.toml", "a", encoding="utf-8") as f:
        f.write('\n[definitions.layers]\ntype = "int"\nvalue = 4\nunit = "1"\n'
                '\n[definitions.turns]\ntype = "float"\nvalue = 2\nunit = "1"\n')
    script = laplace / "components" / "square" / "geometry.py"
    script.write_text("import sys\n\nimport gmsh\n\nimport project.definitions as defs\n\n"
                      "side = defs.frame.side\n\n\ndef count():\n    return defs.layers * defs.turns\n\n\n"
                      "if __name__ == '__main__':\n    print(side, count())\n")
    found = [i for i in kit.run("project.check", project="laplace_square").issues
             if i.file == "components/square/geometry.py"]
    assert found == []
    prepped()
    for geometry in (run_folder(laplace) / "geometry").iterdir():
        (handed,) = documents.read(str(geometry / "values.json"), documents.DEFS)["sets"]
        assert handed["defs"] == {"frame": {"side": 1.0}, "layers": 4, "turns": 2.0}
        assert type(handed["defs"]["layers"]) is int and type(handed["defs"]["turns"]) is float


def test_defs_engine_holds_each_value_as_the_engine_was_given_it_beside_femkits_own(laplace, here):
    """Fails if an observables script reading what the engine was given is not handed, under
    `defs.engine`, each value as the engine was given it — in its row's unit, with its row's sign —
    the engine's name, and the section of the input that names its group, beside femkit's own value
    under `defs.conditions`; or if a line's `section` is other than the heading of the section holding
    it, the one meaning a group's has; or if the names under `defs.engine` are other than those the
    layout declares there (translation.md § 9's table: `defs.engine.conditions.<group>.
    <parameter>` "each value as the engine was given it: in its unit, with its sign"; `defs.engine.lines`
    "`section` (the heading of the input's section holding it, with its number, as for a group)"; ADR
    0034 decision 11)."""
    _right_normal_flux(laplace)
    kit.rewrite(laplace / "observables" / "midpoint_potential" / "observe.py", "    centre = defs.side / 2",
                "    centre = defs.side / 2 + 0 * defs.conditions.right.value * defs.engine.conditions.right.value"
                " * len(defs.engine.name + defs.engine.groups.right.section) * len(defs.engine.lines)"
                " * len(defs.engine)")
    assert prepped().ok()
    declared = kit.opened(laplace).layout.defs
    named = list(dict.fromkeys(steps[1] for steps in (p.split(".") for p in declared.names) if steps[0] == "engine"))
    for folder in (run_folder(laplace) / "observe").iterdir():
        (handed,) = documents.read(str(folder / "values.json"), documents.DEFS)["sets"]
        defs = handed["defs"]
        assert set(defs["engine"]) == set(named) | set(declared.given)  # what the layout declares under it
        assert defs["conditions"]["right"]["value"] == 1e-09
        assert defs["engine"]["conditions"]["right"]["value"] == -1e-09
        assert defs["engine"]["name"] == "elmer"
        solve = taken(laplace, folder, "solve")
        (given,) = made_of(solve)["record"]["documents"]["writer_input"]
        (flux,) = [line["values"][0]["handle"] for line in given["lines"]
                   if line["key"] == "conditions.normal_flux.value"]
        rows = {r["handle"]: r for r in json.loads((solve / "parameters.json").read_text())["rows"]}
        assert defs["engine"]["groups"]["right"]["section"] == rows[flux]["section"]
        on_right = [line["section"] for line in defs["engine"]["lines"] if line["group"] == "right"]
        assert on_right == [rows[flux]["section"]]


def taken(project: Path, folder: Path, kind: str) -> Path:
    """The folder of the stage of ``kind`` the stage in ``folder`` takes from, itself or through a stage
    it takes from in turn, as their records say (workflow.md § 4)."""
    walking = [folder]
    while walking:
        held = made_of(walking.pop())["record"]["takes_from"]
        for t in held.values():
            found = run_folder(project) / t["kind"] / t["id"]
            if t["kind"] == kind:
                return found
            walking.append(found)
    raise AssertionError(f"{folder} takes from no {kind} stage")


def test_a_zip_module_a_script_imports_is_part_of_what_its_stage_is_made_from(laplace, here):
    """Fails if a zip module of the project's that a geometry script imports is not carried in its
    stage's folder, or a read of `defs` inside it is not in the stage's values document; if changing
    the module does not make the geometry anew, or a zip module no script imports makes anything
    anew (models.md § 2: "A stage whose script imports one carries the zip in its folder"; "Its
    record holds the zip by its SHA-256, since the stage is made from it"; translation.md § 9: "each
    module of your own that the file imports ... the same way")."""
    kit.zip_module(laplace, "shapes", {"shapes.py": "import project.definitions as defs\n\n\n"
                                                    "def side():\n    return defs.frame.side\n"})
    kit.rewrite(laplace / "components" / "square" / "geometry.py", "    side = defs.frame.side\n",
                "    import shapes\n    side = shapes.side()\n")
    assert prepped().ok()
    (geometry,) = (run_folder(laplace) / "geometry").iterdir()
    assert (geometry / "modules" / "shapes.zip").read_bytes() == (laplace / "modules" / "shapes.zip").read_bytes()
    (handed,) = documents.read(str(geometry / "values.json"), documents.DEFS)["sets"]
    assert handed["defs"] == {"frame": {"side": 1.0}}
    before = ids()
    kit.zip_module(laplace, "other", {"other.py": "X = 1\n"})
    assert ids() == before
    kit.zip_module(laplace, "shapes", {"shapes.py": "import project.definitions as defs\n\n\n"
                                                    "def side():\n    return 1 * defs.frame.side\n"})
    after = ids()
    assert of_kind(after - before, "geometry") and of_kind(before - after, "geometry")


@pytest.mark.parametrize("own", [False, True], ids=["in-observe.py", "in-a-zip-module"])
def test_an_observe_stage_carries_each_module_of_femkits_its_script_imports_at_prep_and_at_refresh_and_one_importing_none_carries_none(
        slab, here, definitions, own):
    """Fails if an observe stage whose `observe.py`, or a module of the project's own it imports,
    imports femkit's comparison does not carry it in its zip, where its run imports it as
    `femkit.programs.compare`, or does not name it in its request's `imports`; if the zip it records
    in `prepared.json` is not the one it holds; if a stage whose script imports none of femkit's
    modules carries it (translation.md § 9: "an observe stage's zip carries each of them its script
    imports, itself or through a module of your own"; "A stage whose script imports neither carries
    only what its programs need"; jobs.md §§ 1.1, 2); or if prep, refreshing such a stage once it
    finished and femkit's code changed, writes it a zip without them, so its run launched `--cold`
    cannot import them (jobs.md § 3: refresh writes "its zip, of the programs and the modules its
    own request names")."""
    energies = slab / "observables" / "layer_energies" / "observe.py"
    if own:
        kit.zip_module(slab, "readers", {"readers.py": "from femkit.programs import compare\n\n\n"
                                                      "def compared(a, b):\n    return compare.compare(a, b)\n"})
        kit.rewrite(energies, "import project.definitions as defs\n", "import project.definitions as defs\nimport readers\n")
    else:
        kit.rewrite(energies, "import project.definitions as defs\n",
                    "import project.definitions as defs\nimport femkit.programs.compare as compare\n")

    def origin(zip_: Path) -> str | None:
        """Where `femkit.programs.compare` is found with the zip ``zip_`` alone before Python's own."""
        found = subprocess.run([sys.executable, "-I", "-c",
                                "import importlib.util, json, sys\n"
                                f"sys.path[:0] = [{str(zip_)!r}]\n"
                                "spec = importlib.util.find_spec('femkit.programs.compare')\n"
                                "print(json.dumps(spec.origin if spec else None))"],
                               capture_output=True, text=True, timeout=60)
        assert found.returncode == 0, found.stderr
        return json.loads(found.stdout)

    assert prepped("slab").ok()
    folders = sorted((run_folder(slab) / "observe").iterdir())
    importing = [f for f in folders if (f / "observe.py").read_bytes() == energies.read_bytes()]
    assert importing and len(importing) < len(folders)          # each part's observe stages prepared
    for folder in [*importing, *(f for f in folders if f not in importing)]:
        zip_ = folder / files().name("zip")
        imports = folder in importing
        assert origin(zip_) == (str(zip_ / "femkit" / "programs" / "compare.py") if imports else None)
        assert runs.request_of(ctx(), folder).imports == (["programs/compare.py"] if imports else [])
        prepared = json.loads((folder / files().name("prepared")).read_text(encoding="utf-8"))
        assert prepared["files"][files().name("zip")] == persist.digest(zip_.read_bytes())
    stage = importing[0]
    kit.finished_run(stage)
    kit.toml_changed(definitions / "programs.toml",                  # a newer femkit: compare's chain is longer
                     lambda programs: programs["programs/compare.py"]["modules"].append("programs/stages/carry.py"))
    assert prepped("slab").ok()
    assert kit.run("job.status", dir=str(stage)).state == "refreshed"
    zip_ = stage / files().name("zip")
    assert origin(zip_) == str(zip_ / "femkit" / "programs" / "compare.py")


def test_the_frame_read_whole_is_handed_every_length_in_a_geometry_as_in_an_observe_stage(laplace, here):
    """Fails if a script reading `defs.frame` whole is not handed every length definition under it, in
    the frame's unit — in a geometry stage as in an observe stage, by one rule — or is handed anything
    else (translation.md § 9's table: "`defs.frame` read whole holds every one of them"; workflow.md
    § 4)."""
    with open(laplace / "project.toml", "a", encoding="utf-8") as f:
        f.write('\n[definitions.gap]\ntype = "float"\nvalue = 500\nunit = "mm"\n')
    kit.rewrite(laplace / "components" / "square" / "geometry.py", "    side = defs.frame.side\n",
                "    frame = defs.frame\n    side = frame.side\n")
    kit.rewrite(laplace / "observables" / "midpoint_potential" / "observe.py", "    centre = defs.side / 2",
                "    centre = defs.frame.side / 2 + 0 * len(defs.frame)")
    assert prepped().ok()
    (geometry,) = (run_folder(laplace) / "geometry").iterdir()
    (drawn,) = documents.read(str(geometry / "values.json"), documents.DEFS)["sets"]
    assert drawn["defs"] == {"frame": {"side": 1.0, "gap": 0.5}}
    for folder in (run_folder(laplace) / "observe").iterdir():
        (handed,) = documents.read(str(folder / "values.json"), documents.DEFS)["sets"]
        assert handed["defs"] == {"frame": {"side": 1.0, "gap": 0.5}}


def test_a_material_in_a_grouping_folder_is_read_by_its_own_name(laplace, here):
    """Fails if a material whose name holds the folder that groups it is read under
    `defs.materials` other than by its own name alone — a finding in `project check`, or another name
    in its stage's values document — so the check and the run name it two ways (translation.md § 9's
    table: "A material is named by its own name alone, without `GLOBAL/` or the folder that groups
    it")."""
    grouped = laplace / "materials" / "gases"
    grouped.mkdir()
    (laplace / "materials" / "vacuum").rename(grouped / "vacuum")
    kit.rewrite(laplace / "components" / "square" / "component.toml", 'material = "vacuum"',
                'material = "gases/vacuum"')
    observe = laplace / "observables" / "midpoint_potential" / "observe.py"
    kit.rewrite(observe, "    centre = defs.side / 2",
                "    centre = defs.side / 2 + 0 * defs.materials.vacuum.relative_permittivity")
    assert [i.code for i in kit.run("project.check", project="laplace_square").issues
            if i.severity == "error"] == []
    assert prepped().ok()
    for folder in (run_folder(laplace) / "observe").iterdir():
        (handed,) = documents.read(str(folder / "values.json"), documents.DEFS)["sets"]
        assert handed["defs"]["materials"] == {"vacuum": {"relative_permittivity": 1.0}}


SLAB_COMPONENT = "components/slab/component.toml"
#: The slab's assignments of its two bodies, as its template writes them.
LOW, HIGH = (f'[assign.{body}]\n# the material, by name: the project\'s, else your global library\'s; `GLOBAL/<name>` '
             f'for the library\'s\nmaterial = "{material}"\n' for body, material in (("low", "dielectric_1"),
                                                                                    ("high", "dielectric_2")))


def _assigned(slab: Path, low: str, high: str) -> None:
    """The slab's bodies assigned ``low`` and ``high``, each a material with what follows it."""
    kit.rewrite(slab / SLAB_COMPONENT, LOW, LOW.replace('material = "dielectric_1"\n', low))
    kit.rewrite(slab / SLAB_COMPONENT, HIGH, HIGH.replace('material = "dielectric_2"\n', high))


def two_values(slab: Path) -> str:
    held = slab / "materials" / "dielectric_2" / "material.toml"
    held.write_text(held.read_text() + '\n[properties.relative_permittivity.other]\nvalue = 6\nconvention = "real"\n'
                    'source = "a test\'s own"\nrange = "all"\n')
    _assigned(slab, 'material = "dielectric_2"\ndatasets = { relative_permittivity = "demo_value" }\n',
              'material = "dielectric_2"\ndatasets = { relative_permittivity = "other" }\n')
    return "dielectric_2"


def two_names(slab: Path) -> str:
    kit.rewrite(slab / "materials" / "dielectric_1" / "material.toml", "\nvalue = 1\n", "\nvalue = 4\n")  # one value
    for folder, material in (("first", "dielectric_1"), ("second", "dielectric_2")):
        (slab / "materials" / folder).mkdir()
        (slab / "materials" / material).rename(slab / "materials" / folder / "glass")
    _assigned(slab, 'material = "first/glass"\n', 'material = "second/glass"\n')
    return "glass"


@pytest.mark.parametrize("made, written", [(two_values, False), (two_names, True)],
                         ids=["one material with two values, read through its group as the template ships",
                              "two materials of one name, read by a chain written out"])
def test_a_value_no_single_number_stands_for_at_a_case_is_refused_where_a_script_reads_it(slab, here, made, written):
    """Fails if a material's property no single number stands for at a case — one material with two values
    in two groups, two materials sharing their own name — is handed as either value to a script reading
    it, within `defs.materials` handed whole as the template's `layer_energies` reads each layer's
    material through its group, or by a chain written out, rather than prep refusing that read,
    `no-single-value`, its subject the script, naming the chain (translation.md § 9; models.md § 13).
    The written chain is read by the potentials, the energies taken out, since they would be refused too
    (translation.md § 9: "A value no single number stands for at a case is refused at prep, where a
    script reads it, `no-single-value`, naming the chain, its subject the script")."""
    material = made(slab)
    chain = f"defs.materials.{material}.relative_permittivity"
    part = "layer_potentials" if written else "layer_energies"
    script = f"observables/{part}/observe.py"
    if written:
        shutil.rmtree(slab / "observables" / "layer_energies")
        with open(slab / script, "a", encoding="utf-8") as f:
            f.write(f"\n\ndef permittivity():\n    return {chain}\n")
    assert [i.code for i in kit.run("project.check", project="slab").issues
            if i.file == script or i.severity == "error"] == []
    with pytest.raises(Refused) as preparing:
        prepped("slab")
    refused = preparing.value
    assert (refused.code, refused.subject, kit.apart(refused.sentence, "read")) == (
        "no-single-value", f"observables:{part}@observe.py", [chain])


def test_prep_notes_a_solve_running_whole_on_each_rank_and_writes_it_all_the_same(laplace, here):
    """Fails if `study prep` says nothing of a solve asked to run on several ranks while femkit's main
    loop runs whole on each, or says it as other than a note at the study's ranks, or refuses for it
    rather than writing the solve all the same (models.md § 7)."""
    def noted(engine: str) -> list[tuple]:
        _, plan, _ = kit.planned("study.prep", engine=engine, project="laplace_square",
                                 study="potential_distribution")
        return sorted((i.code, i.severity, i.file, i.key) for i in plan.issues if i.code == "whole-on-each-rank")

    _solve_table(laplace, "ranks = 1", "ranks = 2")
    assert noted("ngsolve") == [("whole-on-each-rank", "info", "studies/potential_distribution.toml",
                                 "solve.resources.ranks")]
    outcome = prepped(engine="ngsolve")
    assert outcome.ok() and len(list((run_folder(laplace) / "solve").iterdir())) == 3


# ------------------------------------------------------------------ cases and loops (models.md § 5; jobs.md § 5.6)

#: The Laplace study swept over the bias alone, which only its solve is handed: one case, its loop the
#: bias's two sets (models.md § 5.1).
LOOP = '[axes."project:definitions.bias"]\nvalues = [1, 2]\nunit = "V"\n'


def stage_at(project: Path, address: str) -> Path:
    """A stage's folder in this machine's run folder, by its address."""
    kind, sid = address.split("/")[-2:]
    return door.stage_folder(kit.opened(project), "potential_distribution", "local", kind, sid)


def of_kind(addresses: set[str], kind: str) -> set[str]:
    return {a for a in addresses if a.split("/")[-2] == kind}


def test_a_changed_loop_is_a_new_case_its_geometry_and_mesh_found_made(laplace, here):
    """Fails if a third bias, which only the solve is handed, makes a second case rather than a new
    one in place of the first; makes its geometry, mesh or conversion anew; leaves its solve as it was,
    or says it made anew for another entry than the values femkit hands the engine; if any `stage.json`
    holds either case's ID; or if `case show` of the new case lists the old case's solve on the same
    mesh as its own (models.md § 5.3: "a case whose loop changed is a new case, and its geometry and
    mesh are found made"; workflow.md § 4: "Never among them: the case's ID"; "A case's stages are
    those whose values of what they are fed are the case's")."""
    from femkit.workflow import identity
    sweep_side(laplace, LOOP)
    (before,) = prepped().added
    first = {n.address for n in flow().graph.nodes}
    kit.rewrite(laplace / "studies" / "potential_distribution.toml", "values = [1, 2]", "values = [1, 2, 3]")
    (after,) = prepped().added
    then = {n.address for n in flow().graph.nodes}
    for kind in ("geometry", "mesh", "convert"):
        assert of_kind(then, kind) == of_kind(first, kind) and len(of_kind(first, kind)) == 1
    (old,), (new,) = of_kind(first, "solve"), of_kind(then, "solve")
    assert old != new
    was, now = (identity.read(kit.ctx(), stage_at(laplace, a)).value.record for a in (old, new))
    assert [str(s) for s in identity.differs(was, now, {})] == ["the values femkit hands the engine"]
    held = [f.read_text() for f in run_folder(laplace).rglob(stage_file())]
    assert held and not [t for t in held if before in t or after in t]
    shown = kit.run("case.show", project="laplace_square", case=after[:12])
    assert [s.stage for s in shown.stages if s.stage.startswith("solve ")] == [f"solve {new.split('/')[-1][:12]}"]


#: The files each set's folder of an Elmer solve holds: its form's input, its parameters and what its
#: groups check holds to the geometry (models.md § 9.1; jobs.md § 5.6).
SET_FILES = ["case.sif", "on_groups.json", "parameters.json"]


def test_a_loops_solve_has_one_input_per_set_in_its_own_folder(laplace, here):
    """Fails if the Elmer solve of a case whose loop holds two biases — Elmer's route runs its loop as a
    run of sets — does not name its two sets in its request, by their values, in order, each with its
    own input — its form's files, its parameters and its `on_groups` — in `sets/<name>/`; or if the
    template's own study, which has no loop, names a set or writes a set's folder (models.md § 9.1,
    "Where the route says `femkit`": "one input for each set"; "A case with no loop is one set";
    jobs.md § 5.6: `sets`, "Each set's input is in the stage folder's `sets/<name>/`")."""
    original = (laplace / "studies" / "potential_distribution.toml").read_text()
    sweep_side(laplace, LOOP)
    prepped()
    (solve,) = [n for n in flow().graph.nodes if n.kind == "solve"]
    folder = kit.folder_of(solve)
    assert runs.request_of(ctx(), folder).sets == ["bias-1V", "bias-2V"]
    for name in ("bias-1V", "bias-2V"):
        assert sorted(p.name for p in (folder / "sets" / name).iterdir()) == SET_FILES
    (laplace / "studies" / "potential_distribution.toml").write_text(original)
    prepped()
    for n in flow().graph.nodes:
        if n.kind == "solve":
            assert runs.request_of(ctx(), kit.folder_of(n)).sets is None and not (kit.folder_of(n) / "sets").exists()


#: The programs of a stand-in `elmer` environment a solve's run enters (testing.md § 2.1): its solver,
#: which fails, its cut of the mesh, which fails, and its MPI's launcher, which starts what it is handed.
STAND_IN_ELMER = {"ElmerSolver": "#!/bin/sh\nexit 1\n", "ElmerGrid": "#!/bin/sh\nexit 3\n", "mpirun": '#!/bin/sh\nshift 2\nexec "$@"\n'}


def a_loops_solve(laplace: Path, tmp_path: Path, tripwire_dir: Path, loop: str = LOOP,
                  elmer: dict[str, str] = STAND_IN_ELMER, bottom_a: bool = False,
                  engine: str = "elmer") -> tuple[Path, str]:
    """On a machine of stand-ins — its `elmer` environment's programs ``elmer``; for another ``engine``,
    that engine's environment holding the test's own python alone — the Laplace study prepped for
    ``engine`` with ``loop`` as its case's loop, every stage before its solve finished, the geometry's
    run holding the built square as its check writes it — with ``bottom_a``, the square's `bottom_a`,
    the bottom edge `sides` holds too (`kit.square_built`): the solve's folder, and its case's job's
    folder."""
    root = kit.stand_in_machine(tmp_path, tripwire_dir, {engine: elmer if engine == "elmer" else {}})
    write_record("local", root=str(root), manager=os.environ["FEMKIT_ENV_MANAGER"], **{**SOLVED, engine: FINGERPRINT})
    sweep_side(laplace, loop)
    outcome = prepped(engine=engine)
    nodes = by_kind(flow(engine=engine))
    groups = catalogue.artifacts(ctx())["geometry/groups"].file
    for kind in ("geometry", "mesh", "convert"):
        for n in nodes.get(kind, []):
            kit.finished_run(kit.folder_of(n), given={groups: json.dumps(kit.square_built(bottom_a))})
    (solve,) = nodes["solve"]
    (job,) = [s for s in sequences(outcome) if Path(s).name != "geometry"]
    return kit.folder_of(solve), job


def test_a_solve_whose_engine_loops_by_itself_is_one_engine_run_and_a_set_it_never_began_reads_not_run(
        laplace, tmp_path, tripwire_dir):
    """Fails if a solve whose engine loops by itself, launched where NGSolve cannot load — its
    environment holding the control environment's python, which holds no NGSolve — runs as a run of
    sets, or says its sets in other words than `set.toml`'s rows give them (both not run, the run
    having ended before them: neither their run-status record nor their messages are there), rather
    than as one engine run that failed, its own error its reason (jobs.md § 5.6: "is one engine run,
    never a run of sets"; "Each set's state is read by `set.toml`'s rows": "not run where neither is
    there"; translation.md § 12.4; § 12.5: "An `error` record is the run's reason", "A run its own
    `error` ended fails under the solve's code, `solve-failed`")."""
    folder, job = a_loops_solve(laplace, tmp_path, tripwire_dir, engine="ngsolve")
    kit.apply("job.launch", job=job, foreground=True)
    (run,) = kit.run("job.status", dir=str(folder)).runs
    assert run.state == "failed"
    assert run.sets == {"sets": 2, "done": 0, "not run": 2}
    (held,) = runs.runs(ctx(), folder)
    checked = documents.read(str(held / files().record("checked")), documents.CHECKED)
    assert checked["reason"]["code"] == "solve-failed"


def test_a_run_whose_before_fails_stops_before_its_command_its_verdict_recorded(laplace, tmp_path, tripwire_dir):
    """Fails if a run whose `before` program fails runs its command anyway, or ends without `ended.json`'s
    reason `before-command` and the program's own verdict in `before.json` (jobs.md § 2, `before`: "Where
    it does not exit 0, the command is not run. `ended.json` records its status and its reason … The
    program writes its own verdict, `before.json` … The check then runs, as after any failure"; § 5.1).
    The Laplace square with `bottom_a` held at 0 V inside `sides` held at 1 V: the solve's groups check
    stops it (geometry.md § 5.1, item 4)."""
    tripped = tmp_path / "solver.log"
    kit.rewrite(laplace / "components" / "square" / "component.toml", "sides = 1\n", "sides = 1\nbottom_a = 1\n")
    physics = laplace / "physics" / "electrostatics.toml"
    kit.rewrite(physics, 'kind = "insulating"\n', 'kind = "potential"\nvalue = {value = 1, unit = "V"}\n')
    physics.write_text(physics.read_text() + '\n[conditions.bottom_a]\nkind = "potential"\n'
                                             'value = {value = 0, unit = "V"}\n')
    folder, job = a_loops_solve(laplace, tmp_path, tripwire_dir, loop="",
                                elmer={**STAND_IN_ELMER, "ElmerSolver": kit.tripwire_text(tripped)}, bottom_a=True)
    kit.apply("job.launch", job=job, foreground=True)
    (run,) = runs.runs(ctx(), folder)
    ended = documents.read(str(run / files().name("ended")), documents.ENDED)
    assert ended["status"] != 0 and (ended["reason"] or {}).get("code") == "before-command"
    before = documents.read(str(run / files().record("before")), documents.BEFORE)
    assert not before["passed"] and before["reason"]["code"] == "two-values"
    assert not tripped.exists()
    checked = documents.read(str(run / files().record("checked")), documents.CHECKED)
    assert not checked["passed"]
    assert kit.run("job.status", dir=str(folder)).state == "failed"


def test_a_set_the_groups_check_stops_stops_alone_and_its_run_says_the_checks_reason(laplace, tmp_path,
                                                                                     tripwire_dir):
    """Fails if, in a run of sets where the solve's groups check stops one set alone — `sides` held at
    the looped bias, 1 V then 2 V, and `bottom_a`, an edge of it, at 2 V — the other set is stopped with
    it, or the run's verdict says of the stopped set anything but the check's own reason, naming its
    groups (jobs.md § 5.6: "Sets take nothing from each other … every set stands alone"; "Each set's
    input is in the stage folder's `sets/<name>/`"; § 5.1, `before`: "`case show` says it for a run
    stopped before the command"; geometry.md § 5.1, item 4)."""
    from femkit.core.sentence import Sentence
    kit.rewrite(laplace / "components" / "square" / "component.toml", "sides = 1\n", "sides = 1\nbottom_a = 1\n")
    physics = laplace / "physics" / "electrostatics.toml"
    kit.rewrite(physics, 'kind = "insulating"\n', 'kind = "potential"\nvalue = "bias"\n')
    physics.write_text(physics.read_text() + '\n[conditions.bottom_a]\nkind = "potential"\n'
                                             'value = {value = 2, unit = "V"}\n')
    marked = "#!/bin/sh\necho ran > ran\nexit 1\n"           # a stand-in solver leaving a mark where it ran
    folder, job = a_loops_solve(laplace, tmp_path, tripwire_dir, elmer={**STAND_IN_ELMER, "ElmerSolver": marked},
                                bottom_a=True)
    kit.apply("job.launch", job=job, foreground=True)
    (run,) = runs.runs(ctx(), folder)
    assert [n for n in ("bias-1V", "bias-2V") if (run / n / "ran").exists()] == ["bias-2V"]
    checked = documents.read(str(run / files().record("checked")), documents.CHECKED)
    reason = Sentence.of(checked["reason"]["sentence"])
    assert kit.apart(reason, "set") == ["bias-1V"] and {"bottom_a", "sides"} <= set(kit.apart(reason, "why"))


def test_a_failed_cut_fails_a_run_of_sets_before_any_set_runs(laplace, tmp_path, tripwire_dir):
    """Fails if a run of sets on two processes whose cut of its mesh fails — no `ElmerGrid` where it
    runs — goes on to start a set, rather than stopping before any, its `ended.json` saying why,
    `cut-failed`, as a run of one set does (jobs.md § 4, block 11: "A failed cut stops the run before
    the command, with its reason"; § 5.6: "Such a run is still one run")."""
    _solve_table(laplace, "ranks = 1", "ranks = 2")
    folder, job = a_loops_solve(laplace, tmp_path, tripwire_dir)
    kit.apply("job.launch", job=job, foreground=True)
    (run,) = runs.runs(ctx(), folder)
    ended = documents.read(str(run / files().name("ended")), documents.ENDED)
    assert ended["status"] != 0 and (ended["reason"] or {}).get("code") == "cut-failed"
    assert not [n for n in ("bias-1V", "bias-2V") if (run / n / files().name("started")).exists()]


def test_a_failed_set_fails_its_run_named_and_launching_again_takes_over_the_sets_done(laplace, tmp_path,
                                                                                        tripwire_dir):
    """Fails if, on a machine of stand-ins where every set of a solve's loop fails, its run does not
    fail with its check naming the first set short of done, its word and how many of all are short;
    if a set did not end in its own folder; if `job status` does not give the run's count of its sets;
    or if, once the first set is done, launching again does not take that set over whole into the new
    run — `sets.json` naming the run that computed it — running the other anew; or if `--cold` takes
    any over (jobs.md § 5.6: "Otherwise its check names the first set that is short of done"; "The
    new run takes over each set that is done in the newest run. It copies the set whole"; "With
    `--cold` … every set runs anew"; § 8)."""
    folder, job = a_loops_solve(laplace, tmp_path, tripwire_dir)

    def checked_of(run: Path) -> dict:
        return documents.read(str(run / files().record("checked")), "checked")

    kit.apply("job.launch", job=job, foreground=True)
    (first,) = runs.runs(ctx(), folder)
    from femkit.core.sentence import Sentence
    reason = Sentence.of(checked_of(first)["reason"]["sentence"])
    assert kit.apart(reason, "set", "word") == ["bias-1V", "failed"] and kit.apart(reason, "short") == ["2", "2"]
    assert all((first / name / files().name("ended")).is_file() for name in ("bias-1V", "bias-2V"))
    assert kit.run("job.status", dir=str(folder)).runs[0].sets == {"sets": 2, "done": 0, "failed": 2}
    assert not runs.runs(ctx(), kit.folder_of(by_kind(flow())["read"][0]))
    done = first / "bias-1V"
    for f in done.iterdir():
        if f.name not in ("case.sif", "parameters.json"):
            f.unlink() if f.is_file() or f.is_symlink() else None
    (done / "results").mkdir(exist_ok=True)
    (done / "results" / "case_t0001.vtu").write_text("vtu")
    persist.write_json(done / "status.json", documents.make(
        "status", outcome="finished", exit=0, reason=None, steps=[], iterations=[], converged={}, used={}, norm={}))
    now = "2026-01-01T00:00:00+00:00"
    for role, model in (("started", runs.RunStarted(time=now, host="h")),
                        ("ended", runs.RunEnded.model_validate({"schema": documents.schema(documents.ENDED),
                                                                "status": 0, "time": now, "reason": None})),
                        ("checked", document("checked").model_validate({
                            "schema": documents.schema("checked"), "passed": True, "reason": None, "warnings": []})),
                        ("outputs", document("outputs").model_validate({"schema": 1, "files": {
                            o: persist.sha256(done / o) for o in ("results/case_t0001.vtu", "status.json")}}))):
        persist.write_json(done / files().name(role), model.model_dump(mode="json", by_alias=True))
    taken = kit.tree(done)
    kit.apply("job.launch", job=job, foreground=True)
    second = runs.runs(ctx(), folder)[-1]
    assert second != first and kit.tree(second / "bias-1V") == taken
    held = documents.read(str(second / files().name("sets")), "sets")
    assert [(s["name"], s["taken_from"]) for s in held["sets"]] == [("bias-1V", first.name), ("bias-2V", None)]
    assert (second / "bias-2V" / files().name("ended")).is_file()
    assert kit.apart(Sentence.of(checked_of(second)["reason"]["sentence"]), "set") == ["bias-2V"]
    kit.apply("job.launch", job=job, foreground=True, cold=True)
    third = runs.runs(ctx(), folder)[-1]
    held = documents.read(str(third / files().name("sets")), "sets")
    assert [s["taken_from"] for s in held["sets"]] == [None, None]

#: Elmer's measured run its parser declares a fixture of: its log and its results (models.md § 9.1).
ELMER_FIXTURES = kit.parser_fixtures("elmer")


def held_in_its_second_set(hold: Path) -> str:
    """A stand-in `ElmerSolver` for a run of the bias's two sets: in `bias-1V`, Elmer's measured run —
    its log whole, its results — exiting 0; in any other, that log up to the line Elmer names its first
    linear solve on, then held while ``hold`` is there."""
    log, results = (shlex.quote(str(ELMER_FIXTURES / n)) for n in ("finished.log", "results"))
    return (f'#!/bin/sh\nif [ "$(basename "$PWD")" = bias-1V ]; then\n  cat {log}; cp -r {results} .; exit 0\nfi\n'
            f'sed "/ComputeChange:/,\\$d" {log}\nwhile [ -e {shlex.quote(str(hold))} ]; do sleep 0.1; done\nexit 1\n')


def test_a_run_of_sets_says_where_it_is_while_it_goes_and_none_of_its_sets_runs_once_it_is_cancelled(
        laplace, tmp_path, tripwire_dir):
    """Fails if a run of sets launched by `job launch` and held in its second set leaves no monitor's
    record of where it is, `job status` does not give that record and its sets' count while it runs,
    any set still reads running once `job cancel` stopped it, or `case show` does not say where it got
    to from that record (jobs.md §§ 2, 4.3, 5.2 rule 6, 5.6; workflow.md § 7)."""
    hold = tmp_path / "hold"
    hold.touch()
    folder, job = a_loops_solve(laplace, tmp_path, tripwire_dir,
                                elmer={**STAND_IN_ELMER, "ElmerSolver": held_in_its_second_set(hold)})
    (case,) = prepped().points

    def record() -> dict | None:
        """The newest run's monitor's record, as it reads; none until it does."""
        made = runs.runs(ctx(), folder)
        try:
            return documents.read(str(made[-1] / files().record(documents.PROGRESS)), documents.PROGRESS) \
                if made else None
        except documents.Malformed:
            return None

    def status():
        (row,) = kit.run("job.status", dir=str(folder)).runs
        return row

    try:
        kit.apply("job.launch", job=job)
        assert kit.wait_until(lambda: (r := record()) is not None and r["set"] == "bias-2V", 60), record()
        held = record()
        assert (held["phases_done"] > 0, held["wall"], held["warning"]) == (True, None, None)
        going = status()
        assert (going.state, going.progress.model_dump(mode="json", by_alias=True), going.sets) == \
            ("running", held, {"sets": 2, "done": 1, "running": 1})
        kit.apply("job.cancel", job=job)
        assert kit.wait_until(lambda: status().state != "running", 60)
        assert status().sets == {"sets": 2, "done": 1, "failed": 1}
        (solve,) = [s for s in kit.run("case.show", project="laplace_square", case=case).stages
                    if s.folder and Path(s.folder) == folder]
        assert solve.progress.model_dump(mode="json", by_alias=True) == record()
    finally:
        hold.unlink(missing_ok=True)


@pytest.mark.parametrize("door", ["result show", "result compare"])
def test_each_observe_stage_that_gave_no_values_is_a_row_of_its_own_naming_its_part(slab, here, door):
    """Fails if `result show` or `result compare` gives an observe stage that gave no values — its run
    failed, or its observables not reading — other than as a row of its own naming its case, its point
    and its observables part, with its state or the finding `unreadable`, so two parts' stages read as
    identical rows or one not at all (models.md § 11.1: "It has a row of its own, never one row for its
    case alone"; "the row names the case, its point and the stage's observables part"; "it holds that
    stage's state, or, where its observables do not read, the finding that says why, `unreadable`").
    The layered capacitor prepped in Elmer, every stage of its one case finished but `layer_energies`'
    observe stage, whose run failed, the run of `layer_potentials`' holding a file that is not the
    store's; for `result compare`, prepped in NGSolve too and not run, so nothing is compared ("An
    observe stage that gave no values in one engine is named as `result show` names it (above), with
    that engine. Its part's observables are not compared for that case, and every other part's
    are")."""
    prepped("slab")
    for n in (n for n in flow(project="slab").graph.nodes if n.family == "stage"):   # in the order derived
        folder = kit.folder_of(n)
        stored = [o for o in runs.request_of(kit.ctx(), folder).outputs if o.endswith(store.SUFFIX)]
        failed = n.kind == "observe" and kit.ENERGIES in {r.address for r in n.record}
        (kit.failed_run if failed else kit.finished_run)(folder, given={o: "not the store's format" for o in stored})
    (case,) = [c.id for c in kit.run("case.list", project="slab").studies[0].written]
    if door == "result show":
        shown = kit.run("result.show", project="slab", study="potential_distribution", engine="elmer").rows
        rows = [r for r in shown if not r.observable]
        assert sorted((r.part, r.state, r.finding and r.finding.code) for r in rows) == [
            (kit.ENERGIES, "failed", None), (kit.POTENTIALS, "", "unreadable")]
        assert all((r.case, r.point) == (case, {}) for r in rows)
        return
    prepped("slab", engine="ngsolve")
    compared = kit.run("result.compare", project="slab", study="potential_distribution", engine=["elmer", "ngsolve"])
    named = [(n.case, n.engine, n.part, n.state, n.finding and n.finding.code) for n in compared.named]
    assert len(named) == 4 and set(named) == {
        (case, "elmer", kit.ENERGIES, "failed", None), (case, "elmer", kit.POTENTIALS, "", "unreadable"),
        (case, "ngsolve", kit.ENERGIES, "not_run", None), (case, "ngsolve", kit.POTENTIALS, "not_run", None)}
    assert all(n.point == {} for n in compared.named)
    assert compared.values == []


# ------------------------------------------------------------------ what one read reads (api.md § 2.4)

DEMO, STUDY = "demos/laplace_square", "potential_distribution"


def replaced_three_times(root: Path) -> tuple[Path, set[Path], str, Path]:
    """The case the reads were measured on (testing.md § 2.1): the Laplace demo prepped in Elmer and
    every stage of it finished, then replaced — its project file changed, `project demos` moving its
    runs aside into `replaced/` — three times; then prepped a fourth time, its three cases run. The
    demo's folder; every folder the layout's forms name in it, in `runs/`, `cases/` and each copy
    under `replaced/` — each stage folder and job folder, and each folder on the way to them and to
    each case's file; one case's ID, and one case's job folder."""
    kit.set_root(root)
    kit.apply("project.demos", names=["laplace_square"])
    project = root / DEMO
    formed: set[Path] = set()
    for round_ in range(4):
        out = kit.apply("study.prep", project=DEMO, study=STUDY, engine="elmer")
        cases_ = [*out.added, *out.kept]
        made = [*(Path(s.folder) for s in out.stages), *(Path(j.job) for j in out.jobs),
                *(project / door.case_file(kit.opened(project), STUDY, c) for c in cases_)]
        for node in flow(project=DEMO).graph.nodes:
            kit.finished_run(kit.folder_of(node))
        if round_ == 3:
            formed |= set(made)
            break
        kit.rewrite(project / "project.toml", 'description = "', 'description = "mine: ')
        (row,) = kit.apply("project.demos", names=["laplace_square"]).demos
        formed |= {Path(row.aside) / p.relative_to(project) for p in made}
    named = {p for p in formed if p.suffix != ".json"}
    named |= {a for p in formed for a in p.parents if a.is_relative_to(project) and a != project}
    job = next(Path(j.job) for j in out.jobs if Path(j.job).name != "geometry")
    return project, named, cases_[0], job


def test_one_read_opens_each_file_once_and_lists_no_folder_past_the_layouts_forms(tmp_path, here):
    """Fails if one read opens a project file twice, or lists a folder femkit or a run writes past
    what the layout's forms name (testing.md § 2.1; api.md § 2.4): the page's reads, `case show`,
    `job status` and a save's plan, each in one context, on a demo replaced three times with three
    cases run — a folder listed in `runs/`, `cases/`, `computed/`, `results/`, `.femkit/` or
    `replaced/` that is no stage folder, no job folder and on no form's path, anything below a stage
    folder among them (projects.md § 4: "What the door forms, it finds by the same form"; jobs.md
    § 1: "Each record read once") — or a check of what one of these reads rested on opens a file,
    lists a folder, or does not stand with nothing changed (api.md § 2.4)."""
    root = tmp_path / "projects"
    project, named, case, job = replaced_three_times(root)
    made = layout.read_once(kit.ctx()).made()
    text_ = changed(project, "mesh/uniform.toml", *kit.GROWTH)
    sha = hashlib.sha256((project / "mesh" / "uniform.toml").read_bytes()).hexdigest()
    kit.past_a_tick()                                   # what was written, past its tick: each check may stand
    calls = {"project.list": lambda: kit.run("project.list"),
             "project.graph": lambda: kit.run("project.graph", project=DEMO),
             "project.check": lambda: kit.run("project.check", project=DEMO),
             "case.list": lambda: kit.run("case.list", project=DEMO),
             "study.list": lambda: kit.run("study.list", project=DEMO),
             "study.flow": lambda: kit.run("study.flow", project=DEMO, study=STUDY, engine="elmer"),
             "case.show": lambda: kit.run("case.show", project=DEMO, case=case),
             "job.status": lambda: kit.run("job.status", dir=str(job)),
             "job.machines": lambda: kit.run("job.machines"),
             "project.save": lambda: kit.planned("project.save", project=DEMO, address="mesh:uniform", text=text_,
                                                 sha256=sha)}
    failures = []
    for name, call in calls.items():
        rests = None
        with kit.reads() as seen:
            if name == "project.save":                   # a plan: no read the page checks
                call()
            else:
                with reading.recorded() as rests:        # as the web adapter answers a read
                    call()
        opened = [p for p in seen.opened if p.is_relative_to(root)]
        failures += [f"{name} opens {p} {opened.count(p)} times" for p in sorted(set(opened)) if opened.count(p) > 1]
        failures += [f"{name} lists {p}" for p in sorted(set(seen.listed)) if p.is_relative_to(project)
                     and p != project and p.relative_to(project).parts[0] in made and p not in named]
        if rests is not None:
            with kit.reads() as checking:
                stands = rests.still()
            failures += [f"{name}: the check opens or lists {p}" for p in [*checking.opened, *checking.listed]]
            failures += [f"{name}: the check does not stand"] if not stands else []
    assert not failures, "\n".join(failures)


# ------------------------------------------------------------------ what a read rests on, and its check (api.md § 2.4)

#: A run's wall where a test waits for it to pass, in seconds: long enough for a read to be recorded
#: and checked well within it.
WALL = 3


def a_run(folder: Path, host: str, wall: int | None = None, aged: bool = True) -> Path:
    """A run started in the stage folder ``folder`` as its run script starts one — its start record on
    ``host``, another machine's, so its run's word is not asked here; told ``wall`` seconds where
    given — and its log written; each of its files last written an hour ago, where ``aged`` says so
    (jobs.md §§ 4, 5.1, 5.2)."""
    run = runs.next_run(ctx(), folder)
    run.mkdir()
    runs.write(run / files().name("started"), runs.RunStarted(time="2026-01-01T00:00:00+00:00", host=host,
                                                              wall=None if wall is None else str(wall)))
    (run / files().name("log")).write_text("a step\n")
    if aged:
        then = time.time() - 3600
        for f in run.iterdir():
            os.utime(f, (then, then))
    return run


@pytest.mark.parametrize("change, expected", [
    ("a part edited", True),
    ("a part's file added in its section's folder", True),
    ("prep", True),
    ("prep, another study prepped before", True),
    ("a run started", True),
    ("a run written", True),
    ("a run ended", True),
    ("a job's process gone", True),
    ("a run's wall passed", True),
    ("a machine record written", True),
    ("a part edited, its read recorded beside another thread's recording", True),
    ("a part rewritten whole by a rename, its size and times kept", True),
    ("an hour passing with nothing written", False),
])
def test_the_check_stands_exactly_while_a_full_read_would_give_the_same_answer(laplace, here, sleeper, change,
                                                                               expected):
    """Fails if the check of what a page's read rested on stands after a change a full read would answer
    differently — an edit, a prep, a prep where another study's runs are already there, a run's start,
    write or end, its process gone, its wall passed, a machine recorded, a read beside another, a file
    replaced whole by a rename with its size and times as they were — or fails with nothing written while
    an hour passes (api.md § 2.4; jobs.md § 5.2, rule 6)."""

    def graph(run=kit.run):
        return run("project.graph", project="laplace_square")

    def flowed(run=kit.run):
        return run("study.flow", project="laplace_square", study="potential_distribution", engine="elmer")

    def machines(run=kit.run):
        return run("job.machines")

    def status(run=kit.run):                   # the run's words, which `study flow` does not carry
        return run("job.status", dir=str(folder))

    read = machines if change == "a machine record written" else graph if change.startswith("a part") else \
        status if change in ("a run written", "an hour passing with nothing written") else flowed
    folder = run = None
    if change == "prep":
        prepped(engine="ngsolve")
    elif change == "prep, another study prepped before":       # `runs/` there, this study's folder not
        a_second_study(laplace)
        prepped(study="second")
    elif read in (flowed, status):
        geometry = Path(meshing(prepped()))
        (stage,) = by_kind(flow())["geometry"]
        folder = kit.folder_of(stage)
        if change == "a job's process gone":
            kit.job_going(geometry, process=sleeper.identity.pid)
        elif change == "a run's wall passed":
            run = a_run(folder, "elsewhere", wall=WALL, aged=False)
        elif change != "a run started":
            run = a_run(folder, "elsewhere")
    held, release = threading.Event(), threading.Event()

    def beside() -> None:                      # another request's read, recording its own as it goes
        with reading.recorded():
            held.set()
            release.wait(60)

    kit.past_a_tick()                          # what was written, past its tick: the check may stand
    with reading.recorded() as rests:
        if change.endswith("another thread's recording"):
            threading.Thread(target=beside, daemon=True).start()
            assert held.wait(60)
        before = read().model_dump()
    release.set()
    stood = rests.still()
    if change.startswith("a part edited"):
        kit.rewrite(laplace / "mesh" / "uniform.toml", *kit.GROWTH)
    elif change == "a part's file added in its section's folder":
        (laplace / "mesh" / "coarse.toml").write_text((laplace / "mesh" / "uniform.toml").read_text())
    elif change.startswith("prep"):
        prepped()
    elif change.startswith("a part rewritten whole"):          # the edit above, its size kept
        part = laplace / "mesh" / "uniform.toml"
        times = [(p, p.stat()) for p in (part, part.parent)]
        fresh = part.with_name("uniform.new")
        fresh.write_text(part.read_text().replace(kit.GROWTH[0], kit.GROWTH[1].ljust(len(kit.GROWTH[0]))))
        os.replace(fresh, part)
        for p, was in times:
            os.utime(p, ns=(was.st_atime_ns, was.st_mtime_ns))
    elif change == "a run started":
        run, who = runs.next_run(ctx(), folder), sleeper.identity
        run.mkdir()
        runs.write(run / files().name("started"), runs.RunStarted(
            time="2026-01-01T00:00:00+00:00", host=dirs.host(), pid=who.pid, start=who.start, boot=who.boot))
    elif change == "a run written":
        with open(run / files().name("log"), "a") as log:
            log.write("another step\n")
    elif change == "a run ended":
        persist.write_json(run / files().name("ended"), runs.RunEnded.model_validate(
            {"schema": documents.schema(documents.ENDED), "status": 0, "time": "2026-01-01T00:00:00+00:00",
             "reason": None}).model_dump(mode="json", by_alias=True))
    elif change == "a job's process gone":
        sleeper.end()
    elif change == "a run's wall passed":
        written = max(f.stat().st_mtime for f in run.iterdir())
        assert kit.wait_until(lambda: time.time() > written + WALL, timeout=3 * WALL)
    elif change == "a machine record written":
        write_record("cluster-a")
    stands = rests.still()
    after = read(kit.run_later if change.startswith("an hour") else kit.run).model_dump()
    assert (stood, stands, after != before) == (True, not expected, expected)


def test_a_check_does_not_stand_once_a_path_a_read_found_not_there_comes(laplace, here):
    """Fails if the check of a read stands once a path the read found not there comes, at any depth:
    a study's stage and job folders, found by the layout's forms with the study given, where `runs/`
    holds another study's; a file femkit's reader took as absent (api.md § 2.4: "The door finds a fixed
    step of a form by listing its folder, never by asking whether the step is there"; "`persist`'s
    readers open a file and take its absence as their answer"; "Every path noted as not there carries
    the time of its nearest folder that is there"; projects.md § 4). A read the page holds today rests
    on more than these — the jobs going under the project list `runs/` — so these are read alone."""
    a_second_study(laplace)
    prepped(study="second")
    request = laplace / "runs" / "potential_distribution" / "local" / "jobs" / "geometry" / files().name("request")
    forms = kit.opened(laplace).layout
    kit.past_a_tick()
    with reading.recorded() as found:
        door.found_by(laplace, forms, "stage", "job", study="potential_distribution")
    with reading.recorded() as absent:
        persist.read_text(request)
    prepped()
    assert (request.is_file(), found.still(), absent.still()) == (True, False, False)


def test_a_check_of_a_file_noted_within_one_tick_of_its_time_never_stands(tmp_path):
    """Fails if the check of a read stands where the read noted a file within one tick of its time — the
    tick of the clock a file system stamps a write by, in which a write of the same size keeps that time —
    or does not stand where the read noted it later than that (api.md § 2.4: "a check of it never
    stands")."""
    tick = kit.a_tick() * 1e9
    part = tmp_path / "uniform.toml"
    part.write_text("size = 1\n")
    an_hour_ago = time.time_ns() - 3600 * 10 ** 9
    os.utime(tmp_path, ns=(an_hour_ago, an_hour_ago))      # its folder long before: the file alone decides

    def noted(at: int) -> tuple[bool, int]:
        """The file's time set to ``at`` and a read of it recorded: whether the read's check stands, and
        the moment the read ended."""
        os.utime(part, ns=(at, at))
        with reading.recorded() as rests:
            part.read_text()
        return rests.still(), time.time_ns()

    within = []
    for _ in range(100):                       # a read this process was paused in past the tick: once more
        at = time.time_ns()
        stood, ended = noted(at)
        if ended - at <= tick:
            within.append(stood)
            break
    assert (within, noted(an_hour_ago)[0]) == ([False], True)


SWEPT = "sweeps/gap/potential"


def test_a_studys_cases_stages_and_jobs_are_found_whatever_steps_its_name_holds(laplace, here):
    """Fails if a study whose name holds `/` — three steps of it, deeper than the layout's forms are
    long — has its written cases, its stages or its jobs passed over: `case list` giving none of its
    written cases, `case show` none of a case's stages, `study flow` none of the folders its files
    no longer make (projects.md § 4: "A study's name may hold `/` (§ 5), so the end is known by
    what the form says lies there, not by a count of steps")."""
    (laplace / "studies" / "sweeps" / "gap").mkdir(parents=True)
    (laplace / "studies" / "potential_distribution.toml").rename(laplace / "studies" / f"{SWEPT}.toml")
    kit.rewrite(laplace / "project.toml", '"potential_distribution"', f'"{SWEPT}"')
    kit.rewrite(laplace / "observables" / "midpoint_potential" / "observables.toml", '"potential_distribution"',
                f'"{SWEPT}"')
    out = prepped(study=SWEPT)
    before = flow(study=SWEPT)
    for node in before.graph.nodes:
        kit.finished_run(kit.folder_of(node))
    kit.rewrite(laplace / "studies" / f"{SWEPT}.toml", "values = [0.1, 0.05, 0.025]", "values = [0.1, 0.05]")
    (listed,) = [s for s in kit.run("case.list", project="laplace_square").studies if s.name == SWEPT]
    assert sorted(r.id for r in listed.written) == sorted(out.added)
    assert sorted(r.made for r in listed.written) == [False, True, True]
    for case in out.added:
        shown = kit.run("case.show", project="laplace_square", case=case)
        assert shown.stages and {s.state for s in shown.stages} == {"finished"}, shown.text()
    after = flow(study=SWEPT)
    gone = {str(kit.folder_of(n)) for n in before.graph.nodes} - {str(kit.folder_of(n)) for n in after.graph.nodes}
    assert gone and set(after.unused_stages) == gone
    assert after.unused_jobs == [str(laplace / "runs" / "sweeps" / "gap" / "potential" / "local" / "jobs"
                                     / "size-0.025m-elmer")]


def test_a_stages_next_step_carries_its_run_folders_machine_and_its_engine(laplace, here):
    """Fails if a stage's `study prep` step names another machine than its run folder's, or another
    engine than its `stage.json`'s, wherever it is read — `study flow` given no `--machine`, `case
    show` and `job status` alike — or a geometry, keyed by no engine, carries none of the engine
    `study flow` was asked (jobs.md § 1: "A stage's next steps carry the run folder's `--machine`,
    read from its path … and the stage's engine, read from its `stage.json`. A stage keyed by no
    engine, a geometry, carries the engine the command was asked"; workflow.md § 7)."""
    write_record("cluster-a", **SOLVED)
    out = prepped(machine="cluster-a")
    solve = next(Path(s.folder) for s in out.stages if "/solve/" in s.stage)
    geometry = next(Path(s.folder) for s in out.stages if "/geometry/" in s.stage)
    kit.finished_run(geometry)                   # what the solve takes of it finished: so it waits on none
    for folder in (solve, geometry):
        (folder / files().name("prepared")).unlink()

    def preps(steps) -> list[dict]:
        return [a.call.request for a in steps if a.call is not None and a.call.operation == "study.prep"]

    nodes = {kit.folder_of(n): n for n in flow().graph.nodes}
    shown = next(c for c in (kit.run("case.show", project="laplace_square", case=c) for c in out.added)
                 if str(solve) in {s.folder for s in c.stages})
    in_flow = preps(nodes[solve].actions)
    assert in_flow and all(r["machine"] == "cluster-a" and r["engine"] == "elmer" for r in in_flow)
    assert all(r in preps(shown.next) for r in in_flow)
    assert preps(kit.run("job.status", dir=str(solve)).next) == in_flow
    assert [(r["machine"], r["engine"]) for r in preps(nodes[geometry].actions)] == [("cluster-a", "elmer")]


def test_each_case_has_a_translate_stage_for_each_translator_its_parts_need_each_after_the_one_it_takes_from(
        translated, here):
    """Fails if `study prep` does not write one translate stage for each case and each translator a part reading
    the study needs, none for one no part needs, each after the stage it takes from and before the observe stage
    in its case's job (workflow.md § 2.4)."""
    outcome = prepped()
    assert outcome.ok()
    graph = flow().graph
    nodes = {n.address: n for n in graph.nodes}

    def brought(node) -> set[str]:
        return {r.address for r in node.record}

    wires = {(w.source, w.target, w.type) for w in graph.wires}
    cases = [b for b in graph.boxes if b.kind == "case"]
    assert cases
    for box in cases:
        members = [nodes[a] for a in box.members]
        translate = {t: [n.address for n in members if n.kind == "translate" and f"translator:{t}" in brought(n)]
                     for t in ("line", "field", "spare")}
        (read,) = [n.address for n in members if n.kind == "read"]
        (line,), (field,), spare = translate["line"], translate["field"], translate["spare"]
        (observed,) = [n.address for n in members if n.kind == "observe" and "observables:line_field" in brought(n)]
        (midpoint,) = [n.address for n in members
                       if n.kind == "observe" and "observables:midpoint_potential" in brought(n)]
        assert spare == []
        assert {(read, line, "form/nodes"), (line, field, "form/along_line"),
                (field, observed, "form/field_along_line"), (read, midpoint, "form/nodes")} <= wires
        orders = [[(Path(j) / s).resolve() for s in runs.request_of(ctx(), Path(j)).stages] for j in sequences(outcome)]
        (order,) = [o for o in orders if kit.folder_of(nodes[read]).resolve() in o]
        at = {a: order.index(kit.folder_of(nodes[a]).resolve()) for a in (read, line, field, observed)}
        assert at[read] < at[line] < at[field] < at[observed]
