"""The packages a project's scripts need travel with it (models.md § 2; envs.md §§ 3.6, 4): its
project file's one `packages` list — a conda package by its name, or a table naming the module a
script imports it by, and a pip package, a table naming its module — read from each project file
alone, through its schema, never by opening the project; delivered to each environment the run
layer's table runs a script of the person's in, `model_prep` aside; each such environment installed
on each machine with femkit's own set and every package the projects under the projects root list
— the conda ones in its create and its lock, the pip ones by its own pip after the solve, none in its
install fingerprint — a package added later delivered into it as it stands by `env install`, never
by a rebuild; an entry its recipe holds never delivered there; `model_prep` and `postprocess`
installed by default."""

from __future__ import annotations

from pathlib import Path

from femkit import registry
from tests import kit
from tests.kit import laplace  # noqa: F401 -- a fixture
from femkit.definitions import catalogue
from femkit.envs import install
from femkit.envs.state import facts, observe
from femkit.models import project

#: A project's packages, as the person lists them: a conda package `postprocess` holds already, one a
#: script imports by another name, and a pip package.
DECLARED = ('["meshio", { conda = "scikit-image>=0.24", module = "skimage" }, '
            '{ pip = "example-tool", module = "example_tool" }]')


def test_a_project_declares_its_scripts_packages_each_with_the_name_it_is_imported_by(laplace):
    """Fails if a project file's one `packages` list does not load — a conda package by its name, or
    a table naming the conda or pip package and the module a script imports it by — or if the names
    its scripts may import are not each of its own packages' own name or the module it states; or
    if an entry that is no package is not a finding at its key (models.md § 2: "The packages its
    scripts need travel with it"; "Where the name it is imported by differs, or the package is pip's,
    the entry is a table that states it")."""
    kit.packages_listed(laplace, DECLARED)
    opened = kit.opened(laplace)
    data = opened.parts[opened.layout.project_kind].data
    assert project.modules(data) == ["meshio", "skimage", "example_tool"]
    said = [(i.code, i.label) for i in kit.run("project.check", project=laplace.name).issues if i.file == "project.toml"]
    assert said == [("package-held", "meshio")]                         # femkit's recipe holds it already
    kit.rewrite(laplace / "project.toml", 'packages = ["meshio",', 'packages = ["mesh io",')
    found = [(i.code, i.key) for i in kit.run("project.check", project=laplace.name).issues if i.file == "project.toml"]
    assert ("unloadable", "packages[0]") in found


def _steps(name: str = "postprocess") -> dict[str, tuple[str, ...] | None]:
    """What `env install NAME` would run, each step by its ID with its command."""
    return {s.id.split("/", 1)[1]: s.argv for s in kit.planned("env.install", names=[name])[1].steps}


def test_a_package_a_project_adds_is_delivered_into_its_environment_as_it_stands(laplace, manager):
    """Fails if a package a project under the projects root lists moves the install fingerprint of
    any environment — an installed one then `outdated`, and another project's package would make its
    stages anew; or if `env install` of each environment the run layer's table runs a script of the
    person's in — `gmsh`, `postprocess` — does not deliver each conda package of the one list it
    lacks and its recipe does not hold, once each, into its prefix as it stands — the manager's
    install from the declared channels, never the pip entry — then the pip entry by a step running
    `programs.toml`'s `pip`, the manifest written again, then the validate, the saved lock left the
    create's; or removes or creates it to do so; or if `model_prep` takes any (models.md § 2: "to
    each environment the run layer's table runs a script of the person's in, `model_prep` aside";
    envs.md §§ 6.1, 2.2, 4.1, 4.2, 4.3; envs.md § 3.6: "A pip entry is installed by the environment's
    own pip … after the manager's solve")."""
    registry.operations()
    names = ("postprocess", "model_prep", "gmsh")
    alone = {name: facts(kit.ctx(), name).install_fingerprint for name in names}
    for name in names:
        kit.installed(name, outcomes=[])                                      # gmsh unchecked: its check not run
    states = {name: observe(kit.ctx(), name)[1].value for name in names}
    assert not [name for name in names if "deliver" in _steps(name)]           # nothing lacking
    kit.packages_listed(laplace, DECLARED)
    other = kit.copy_template(laplace.parent, "layered_capacitor", "slab")
    kit.packages_listed(other, '["pint", "meshio"]')
    assert {name: facts(kit.ctx(), name).install_fingerprint for name in names} == alone
    assert {name: observe(kit.ctx(), name)[1].value for name in names} == states == {
        "postprocess": "ready", "model_prep": "ready", "gmsh": "unchecked"}
    wanted = ("pint", "scikit-image>=0.24", "meshio", "example-tool")
    for name, delivered in (("postprocess", ["pint", "scikit-image>=0.24"]),     # meshio: femkit's recipe holds it
                            ("gmsh", ["meshio", "pint", "scikit-image>=0.24"])):
        steps = _steps(name)
        assert list(steps) == ["deliver", "deliver-pip", "manifest", "validate"], name
        deliver = steps["deliver"]
        assert deliver[1:2] == ("install",) and "--override-channels" in deliver
        assert "https://conda.anaconda.org/conda-forge" in deliver             # the declared channel, by its address
        assert [w for w in deliver if w in wanted] == delivered
        assert install.target(kit.ctx(), name).projects == delivered
        pip = steps["deliver-pip"]
        assert pip[-7:] == ("python", "-m", "pip", "install", "--isolated", "--no-cache-dir", "example-tool")
    assert _steps("model_prep") == {}


def test_what_an_environment_lacks_is_read_off_its_prefix_and_a_delivery_hands_over_every_package(laplace, manager):
    """Fails if what `postprocess` lacks of the packages the projects declare is not read off its
    prefix — a package there by its record in `conda-meta/` — so a package already there makes a
    delivery, or one absent makes none; or if a delivery hands the manager only the absent ones
    rather than every package the projects declare for it, which the manager solves together; or if
    `env list` names any but the absent ones (envs.md §§ 3.6, 4.1)."""
    registry.operations()
    records = kit.installed("postprocess", outcomes=[]).prefix / "conda-meta"
    kit.packages_listed(laplace, '[{ conda = "scikit-image>=0.24", module = "skimage" }]')
    kit.packages_listed(kit.copy_template(laplace.parent, "layered_capacitor", "slab"), '["pint"]')
    (records / "pint-0.24.4-pyhd8ed1ab_0.json").write_text("{}")               # pint is there; scikit-image is not
    deliver = _steps()["deliver"]
    assert [w for w in deliver if w in ("pint", "scikit-image>=0.24")] == ["pint", "scikit-image>=0.24"]
    (row,) = [r for r in kit.run("env.list").rows if r.name == "postprocess"]
    assert row.deliver == ["scikit-image>=0.24"]
    (records / "scikit-image-0.25.2-py312h1b8a6c3_0.json").write_text("{}")
    assert _steps() == {}                                                       # nothing lacking: nothing to do


def test_a_build_of_postprocess_takes_every_package_the_projects_declare(laplace, manager, definitions):
    """Fails if `postprocess` built from its constraints does not take each conda package the projects
    list in its one create, or, built from its saved lock, does not deliver them after it; or if an
    environment the run layer's table runs no script of the person's in takes them — `model_prep`
    among them; or if, once the table moves `observe.py` to `engine`, each engine's environment does
    not take the list in its create — `elmer`'s — or `postprocess`, where the table still runs
    `translate.py`, no longer does (models.md § 2: "to every environment of each family the run
    layer's table runs a script of the person's in"; "Where the table names `engine` for a script,
    those are each engine's family"; envs.md §§ 3.6, 4.1)."""
    registry.operations()
    kit.packages_listed(laplace, '[{ conda = "scikit-image>=0.24", module = "skimage" }]')
    steps = _steps()
    assert "deliver" not in steps and steps["create"].count("scikit-image>=0.24") == 1
    for name in ("model_prep", "elmer"):
        assert not [w for s in _steps(name).values() if s for w in s if w == "scikit-image>=0.24"], name
    lock = install.target(kit.ctx(), "postprocess").lock
    lock.parent.mkdir(parents=True)
    lock.write_text("@EXPLICIT\n")
    steps = _steps()
    assert list(steps)[:3] == ["create", "deliver", "lock"] and "scikit-image>=0.24" in steps["deliver"]
    kit.toml_changed(definitions / "jobs" / "tools.toml", lambda d: d["kinds"]["observe"].update(runs="engine"))
    assert _steps("elmer")["create"].count("scikit-image>=0.24") == 1
    assert _steps() == steps
    assert not [w for s in _steps("model_prep").values() if s for w in s if w == "scikit-image>=0.24"]


def test_a_project_file_whose_packages_do_not_load_adds_none_and_says_so(laplace, manager):
    """Fails if a project file whose `packages` does not load, or which is no TOML, adds a package,
    makes `postprocess` anything but what it was, or goes unsaid in `env install`'s plan — a note
    naming the file; or if a project file whose other keys do not load, or a project another of
    whose parts does not load, loses the packages its `packages` declares: each is read alone,
    through the project file's schema, never by opening the project (envs.md § 3.6: "A project whose
    other parts do not load still declares its packages"; "A list that does not read adds none, and
    the install's report says so"; § 2.1)."""
    registry.operations()
    kit.installed("postprocess", outcomes=[])
    kit.packages_listed(laplace, '["mesh io"]')
    other = kit.copy_template(laplace.parent, "layered_capacitor", "slab")
    (other / "project.toml").write_text("description = \"unclosed\n")
    third = kit.copy_template(laplace.parent, "layered_capacitor", "third")
    kit.packages_listed(third, '["pint"]\nnot_a_key_of_the_project_file = 1')
    fourth = kit.copy_template(laplace.parent, "layered_capacitor", "fourth")
    kit.packages_listed(fourth, '["sympy"]')
    (fourth / "studies" / "potential_distribution.toml").write_text("schema = [\n")   # a part that does not load
    assert observe(kit.ctx(), "postprocess")[1].value == "ready"
    plan = kit.planned("env.install", names=["postprocess"])[1]
    assert [s.id for s in plan.steps] == ["postprocess/deliver", "postprocess/manifest", "postprocess/validate"]
    assert sorted(w for w in plan.steps[0].argv if w in ("pint", "sympy", "mesh io")) == ["pint", "sympy"]
    notes = {Path(i.file).parent.name for i in plan.issues if i.severity == "info" and i.file}
    assert notes == {laplace.name, "slab"}
    both = kit.planned("env.install", names=["gmsh", "postprocess"])[1]          # the file that is no TOML: said once
    assert sorted(Path(i.file).parent.name for i in both.issues if i.severity == "info" and i.file) \
        == sorted([laplace.name, "slab"])


def test_install_all_installs_exactly_the_environments_whose_definition_is_default(manager, definitions):
    """Fails if `env install --all` plans another set than the environments whose definition has
    `default = true` — so `model_prep` and `postprocess`, where every project's definitions and
    observables scripts run, would be left out though marked so — or does not follow a definition
    that changes its mark (envs.md § 2.2: "`install --all` applies `install` to every environment
    whose definition has `default = true`")."""
    def planned() -> set[str]:
        return {s.id.split("/", 1)[0] for s in kit.planned("env.install", all=True)[1].steps}

    def marked() -> set[str]:
        return {n for n, e in catalogue.environments(kit.ctx()).items() if e.default}

    assert planned() == marked() and "postprocess" in marked()
    kit.rewrite(definitions / "environments" / "postprocess.toml", "default = true", "default = false")
    assert planned() == marked() and "postprocess" not in marked()
