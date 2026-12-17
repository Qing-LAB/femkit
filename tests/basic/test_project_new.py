"""A new project from a template or from one of the person's projects, and the projects under the
root (projects.md §§ 1, 7; models.md § 11.1) — on the shipped layout and templates."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests import kit
from femkit.core.errors import PlanStale, Refused, UsageError
from femkit.definitions import catalogue


@pytest.fixture
def root(tmp_path) -> Path:
    """A projects root stated, not made yet."""
    folder = tmp_path / "projects"
    kit.set_root(folder)
    return folder


def opened(folder: Path) -> tuple[dict, list]:
    """A project as opened: each part's file and data, and the findings."""
    o = kit.opened(folder)
    return {a: (p.file, p.data) for a, p in o.parts.items()}, o.issues


def test_the_first_project_new_makes_the_root_and_copies_a_template_whole(root):
    """Fails if `project new` from a template does not make the missing projects root as the first
    step of its plan, copies other than every file of the template — each part and the script its
    kind fixes — or the copy opens otherwise than the template does; or if, the root there, it
    makes it again (projects.md § 1: "The first project, or the demos, make the root"; § 7)."""
    op, plan, c = kit.planned("project.new", name="first", source="laplace_square")
    assert (plan.steps[0].id, plan.steps[-1].id) == ("root", "copy") and not root.exists()
    outcome = op.apply(plan, c)
    template = catalogue.templates(kit.ctx())["laplace_square"]
    assert outcome.ok() and kit.tree(root / "first") == kit.tree(template) and outcome.copied == sorted(kit.tree(template))
    assert opened(root / "first") == opened(template)
    assert opened(root / "first")[1] == []
    assert [s.id for s in kit.planned("project.new", name="groups/second", source="layered_capacitor")[1].steps] == ["copy"]


def test_a_copy_of_a_project_takes_what_the_person_writes_and_names_each_file_it_leaves_out(root):
    """Fails if `project new` from one of the person's projects copies what femkit or a run wrote —
    `.femkit/`, `cases/`, `runs/`, `results/` — a stray, or a file an editor keeps beside what it
    edits, or leaves out a part, a grouped part, a file a component declares, or the person's own
    `custom/`; or if its plan and its outcome do not name each file it leaves out — a folder femkit
    or a run writes once (projects.md § 7: "What it copies"; § 4: the editor's own files)."""
    kit.apply("project.new", name="source", source="layered_capacitor")
    source = root / "source"
    kit.rewrite(source / "components/slab/component.toml", "# [inputs]\n",
                '[inputs]\nfiles = { "data/tip.csv" = "x" }\n')
    theirs = {"components/slab/data/tip.csv": "x,y\n", "custom/solver.sif": "! mine\n", "custom/deep/note.txt": "n\n",
              "studies/sweeps/later.toml": "schema = 1\n"}
    written = {".femkit/view.json": "{}", "cases/abc/case.json": "{}", "cases/def/case.json": "{}", "runs/r1/run.log": "",
               "results/a/x.csv": ""}
    strays = {"notes.txt": "a stray\n", "components/slab/old.msh": "a stray\n"}
    editors = {"project.toml~": "", "physics/.electrostatics.toml.swp": "", "#notes.txt#": "", "custom/x~": ""}
    for rel, text in {**theirs, **written, **strays, **editors}.items():
        (source / rel).parent.mkdir(parents=True, exist_ok=True)
        (source / rel).write_text(text)
    op, plan, c = kit.planned("project.new", name="copy", source="source")
    left = [(i.code, i.severity, i.subject, i.file) for i in plan.issues]
    assert left == [("not-copied", "info", f, f) for f in sorted(strays)] + [
        ("not-copied", "info", f"{folder}/", f"{folder}/") for folder in (".femkit", "cases", "results", "runs")]
    outcome = op.apply(plan, c)
    assert outcome.issues == plan.issues
    left_out = {**written, **strays, **editors}
    assert kit.tree(root / "copy") == {rel: data for rel, data in kit.tree(source).items() if rel not in left_out}
    assert set(outcome.copied) == set(kit.tree(root / "copy"))


def test_a_source_changed_between_plan_and_apply_is_refused_and_nothing_made(root):
    """Fails if the copy goes ahead when a file it takes changed after the plan was shown, so the
    person would get other than what they agreed to (api.md § 3; projects.md § 7)."""
    kit.apply("project.new", name="source", source="laplace_square")
    op, plan, c = kit.planned("project.new", name="copy", source="source")
    (root / "source/project.toml").write_text((root / "source/project.toml").read_text() + "# changed\n")
    with kit.refused(PlanStale, "basis-changed"):
        op.apply(plan, c)
    assert not (root / "copy").exists()


@pytest.mark.parametrize("verb, name, kind, code", [
    ("project.new", "Bowtie", UsageError, "bad-name"),
    ("project.new", "groups/.hidden", UsageError, "bad-name"),
    ("project.new", "materials/mine", UsageError, "in-library"),
    ("project.new", "demos/mine", UsageError, "in-demos"),
    ("project.new", "held/inner", UsageError, "inside-project"),
    ("project.new", "held", Refused, "exists"),
    ("project.new", "groups", Refused, "exists"),
    ("project.new", "notes/x", Refused, "exists"),
    ("project.rename", ".trash/x", UsageError, "bad-name"),
], ids=["capitals", "a dot-folder", "in the global library's folder", "in femkit's demos folder", "inside a project",
        "a project there", "a group there", "a file along it", "a rename into the trash"])
def test_a_new_projects_name_is_refused_as_the_contract_lists(root, verb, name, kind, code):
    """Fails if `project new` — or `project rename`, which takes its new name by the same rules —
    makes a project whose name breaks the name rule, opens with a global library's folder or
    femkit's `demos/`, lies inside another project, or would land where a file or folder already is
    — a project or a group alike — instead of refusing as `UsageError` or `Refused`, naming it
    (projects.md § 7: "Which names are refused")."""
    kit.apply("project.new", name="held", source="laplace_square")
    kit.apply("project.new", name="groups/one", source="laplace_square")
    (root / "notes").write_text("")
    with kit.refused(kind, code, name):
        if verb == "project.new":
            kit.planned(verb, name=name, source="laplace_square")
        else:
            kit.planned(verb, project="held", new=name)


def test_without_a_source_the_refusal_offers_each_template_for_the_name_given(root):
    """Fails if `project new` without `--from` makes anything, or its refusal does not offer each
    template as the `project new` of the very name given that copies it (projects.md § 7:
    "Without `--from`, the refusal offers `project new NAME --from` for each template, with the very
    name given")."""
    with kit.refused(UsageError, "no-source", "source") as caught:
        kit.planned("project.new", name="first")
    assert [(a.call.operation, a.call.request, a.fills) for a in caught.value.next] == [
        ("project.new", {"name": "first", "source": t}, []) for t in catalogue.templates(kit.ctx())]
    assert not root.exists()


def test_a_source_that_names_both_a_template_and_a_project_or_neither_is_refused(root):
    """Fails if `project new --from` a name that is both a template and one of the person's
    projects picks one, or one that is neither is looked for elsewhere, instead of refusing,
    naming it, with nothing to do instead (projects.md § 7: "A name that is both is refused, naming
    both"; § 8: "the door's refusals carry theirs (`project list`)")."""
    kit.apply("project.new", name="laplace_square", source="layered_capacitor")
    with kit.refused(UsageError, "ambiguous-source", "laplace_square") as caught:
        kit.planned("project.new", name="first", source="laplace_square")
    assert [a.call.operation for a in caught.value.next][0] == "project.list"
    with kit.refused(UsageError, "no-such-source", "nowhere"):
        kit.planned("project.new", name="first", source="nowhere")
    kit.apply("project.new", name="first", source="layered_capacitor")        # a project alone: copied
    assert kit.tree(root / "first") == kit.tree(root / "laplace_square")


def test_the_projects_are_listed_each_with_its_studies(root):
    """Fails if `project list` refuses otherwise than naming `project new` while the root is not
    made, or misses a project — one in a group too — names one otherwise than by its path from the
    root, or lists other studies than its folders hold (projects.md § 1; web.md § 8.6)."""
    with kit.refused(Refused, "no-root", str(root)):
        kit.run("project.list")
    kit.apply("project.new", name="square", source="laplace_square")
    kit.apply("project.new", name="groups/slab", source="layered_capacitor")
    (root / "groups/slab/studies/sweeps").mkdir()
    (root / "groups/slab/studies/sweeps/later.toml").write_text("schema = 1\n")
    listed = kit.run("project.list")
    assert listed.root == str(root)
    assert [(p.name, p.path, p.studies) for p in listed.projects if p.demo is None] == [
        ("groups/slab", str(root / "groups/slab"), ["potential_distribution", "sweeps/later"]),
        ("square", str(root / "square"), ["potential_distribution"])]


def test_the_parts_named_beside_each_project_are_of_the_kind_the_layout_lists(definitions, root):
    """Fails if `project list` names beside each project the parts of a kind its code names, not
    the kind the layout lists: the framework names no part kind (projects.md § 4; web.md § 8.6)."""
    kit.apply("project.new", name="square", source="laplace_square")
    kit.rewrite(definitions / "project" / "layout.toml", 'listed = "study"', 'listed = "physics"')
    assert [(p.name, p.studies) for p in kit.run("project.list").projects if p.demo is None] == [
        ("square", ["electrostatics"])]


#: The refractiveindex.info file of Johnson and Christy's gold a material is imported from (materials.md § 7).
GOLD = Path(__file__).resolve().parent / "data" / "refractiveindex_info" / "Johnson.yml"


def _new(root: Path):
    return kit.apply("project.new", name="first", source="laplace_square"), [("project.check", {"project": "first"})]


def _imported(where: dict, steps: list):
    def do(root: Path):
        kit.apply("project.new", name="first", source="laplace_square")
        return kit.apply("material.import", source="refractiveindex_info", file=str(GOLD), name="gold", **where), steps
    return do


def _demos(root: Path):
    return kit.apply("project.demos"), [("project.check", {"project": f"demos/{t}"})
                                        for t in sorted(catalogue.templates(kit.ctx()))]


@pytest.mark.parametrize("writes", [_new, _imported({"project": "first"}, [("project.check", {"project": "first"})]),
                                    _imported({"library": True}, []), _demos],
                         ids=["project new", "material import into a project", "material import into the library",
                              "project demos"])
def test_writing_a_projects_files_ends_with_its_check(root, writes):
    """Fails if an operation that writes a project's files — `project new`, `material import` into a
    project, `project demos` — does not end with `project check` of that project, or an import into
    the library offers one (projects.md §§ 7, 8)."""
    outcome, steps = writes(root)
    assert [(a.call.operation, a.call.request) for a in outcome.next] == steps
