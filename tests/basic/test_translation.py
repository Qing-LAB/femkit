"""The translation, slice 1 (ADR 0027; workflow.md §§ 1, 2, 4; models.md § 9.1; geometry.md §§ 5, 6,
8): a prep naming no engine refused; a recipe writing `mesher` told so; every parser held to the one
API by its declared fixtures; femkit's renderer of a form and its check, a miss femkit's defect; the
solve's names check; the one check of a report; the generic check of declared outputs; a stage's
identity by the one rule, its record's shape no part of it. On copies of the templates, and on the
stage programs run as a job runs them."""

from __future__ import annotations

import dataclasses
import importlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from femkit.core.errors import UsageError
from femkit.definitions import catalogue
from femkit.engines import form, parsing
from femkit.engines.stages import documents
from femkit.models import inputs as solving
from femkit.workflow import identity
from tests import kit
from tests.kit import laplace  # noqa: F401 -- fixture

STAGES = Path(documents.__file__).parent


# ------------------------------------------------------------------ the two layers

def test_a_prep_naming_no_engine_is_refused_with_each_engine_that_can_solve_the_study(laplace):
    """Fails if `study prep` without `--engine` writes anything, or is refused otherwise than
    `UsageError` · `engine-unchosen` with a next step for each engine that can solve the study
    (workflow.md § 7: "A prep naming none is refused, `engine-unchosen`, its next steps `study prep
    STUDY --engine E` for each engine that can solve the study")."""
    with kit.refused(UsageError, "engine-unchosen") as caught:
        kit.planned("study.prep", project="laplace_square", study="potential_distribution")
    steps = [a.call.request.get("engine") for a in caught.value.next]
    assert steps == ["elmer"]
    assert not (laplace / "cases").exists()


def test_a_recipe_writing_mesher_is_told_a_recipe_names_none(laplace):
    """Fails if a recipe writing `mesher` loads, or its finding at `mesher` does not say a recipe
    names no mesher and each engine meshes it its own way (geometry.md § 6: "A file that writes
    `mesher` does not load: its finding, at `mesher`, says that a recipe names no mesher")."""
    kit.rewrite(laplace / "mesh/uniform.toml", "schema = 2", 'schema = 2\nmesher = "gmsh"')
    found = [i for i in kit.run("project.check", project="laplace_square").issues
             if i.code == "unloadable" and i.key == "mesher"]
    assert found and "names no mesher" in found[0].message and "its own way" in found[0].message


# ------------------------------------------------------------------ every parser, by the one API

def _parsers() -> list[tuple[str, object]]:
    """Each engine's parser, as its definition names it (models.md § 9.1)."""
    out = []
    for d in catalogue.load_environments().values():
        if d.parser is not None and d.engine is not None:
            out.append((d.engine, solving.parser(d)))
    return sorted(dict(out).items())


def _status_fixtures():
    return [(engine, f) for engine, p in _parsers() for f in p.FIXTURES if f.function == "status"]


def _write_fixtures(given: str = "handed"):
    return [(engine, f) for engine, p in _parsers() for f in p.FIXTURES if f.function == "write" and given in f.given]


def _definition(engine: str):
    return next(e for e in catalogue.load_environments().values() if e.engine == engine and e.parser is not None)


def _square(kinds: dict[str, tuple[str, float | None]], bodies: dict[str, dict[str, float]], engine) -> form.Handed:
    """What a writer is handed for a case on the unit square — each group with the condition kind and
    value ``kinds`` gives it, each body with its properties by their names in the property list —
    beside the engine's declared defaults, the files its solve may write and its translation table,
    as the framework hands them."""
    def v(handle, value, unit="1"):
        return form.Value(handle=handle, value=value, unit=unit, origin=f"the test's {handle}")
    d = _definition(engine)
    rows, props = solving.translation(d), solving.properties(d)
    groups = [form.Group(b, "body", 2, v(f"group:{b}", b)) for b in bodies]
    groups += [form.Group(g, "outer_boundary", 1, v(f"group:{g}", g)) for g in kinds]
    conditions = tuple(form.Condition(g, kind, {} if value is None else {"value": v(
        f"condition:{g}:value", value, rows[kind]["value"].unit)}) for g, (kind, value) in kinds.items())
    return form.Handed(
        formulation="electrostatics", unknown="potential", step=v("step", "stationary"), dimension=2,
        meaning=v("meaning", "per unit depth"), scaling=v("scaling", 1.0), mesh=v("mesh", "mesh"),
        groups=tuple(sorted(groups, key=lambda g: g.name)),
        materials={b: {p: v(f"material:{b}:{p}", e, props[p].unit) for p, e in held.items()}
                   for b, held in bodies.items()},
        conditions=conditions, sources=(), numerics={"element.family": v("numerics:element.family", "lagrange"),
                                                     "element.degree": v("numerics:element.degree", 1),
                                                     "solver.kind": v("numerics:solver.kind", "direct")},
        constants={"vacuum_permittivity": v("constant:vacuum_permittivity", EPS0)},
        defaults=solving.defaults(d), statements={},
        writes=solving.writes(d, "electrostatics", catalogue.load_artifacts()), translation=rows, properties=props)


EPS0 = 8.8541878188e-12


def _sections(f: form.Form) -> dict[str, list[str]]:
    """Each section of a form by the name its group's entry spells — a body's its material's
    section's entries beside its own: its entries' lines."""
    out = {}
    for file in f.files.values():
        sections = {m.heading: m for m in file.members if isinstance(m, form.Section)}
        for m in sections.values():
            named = [e.line for e in m.entries if e.line.startswith("Name = ")]
            material = [e.line.split(" = ")[1] for e in m.entries if e.line.startswith("Material = ")]
            if named:
                out[named[0].split('"')[1]] = [e.line for e in m.entries] + [
                    e.line for n in material for e in sections[f"Material {n}"].entries]
    return out


def _bodies(held: dict) -> dict[str, dict[str, float]]:
    """Each body of a measured run by its name: each property's value, by its name in the list."""
    return {b: {p: m["value"] for p, m in props.items()} for b, props in held.items()}


@pytest.mark.parametrize("engine,fixture", _write_fixtures("measured"), ids=lambda v: v if isinstance(v, str) else "")
def test_every_row_of_an_engines_translation_is_held_by_a_measurement(engine, fixture):
    """Fails if a condition kind or a material property an engine's definition takes has no run
    measuring its row; if the engine's writer, handed a measured run's case, writes another line
    than the one measured — a condition's or a body's property's; or if what was measured differs
    from the exact solution femkit's own convention gives — the formulation's `defines`, each
    relative permittivity as femkit states it — so a wrong sign or scale, in the formulation or in
    the engine's table, fails here and never in a run (models.md §§ 6.1, 9.1: the writer is handed
    femkit's convention, and the engine's table translates it; materials.md § 8)."""
    p, d = dict(_parsers())[engine], _definition(engine)
    held = json.loads((Path(p.__file__).parent / "fixtures" / fixture.given["measured"]).read_text(encoding="utf-8"))
    defines = {k: s.defines for k, s in catalogue.load_formulations()["electrostatics"].conditions.items()}
    covered = {r["kind"] for r in held["runs"]} | {r["kind"] for r in held["faces"]} | set(held["natural"])
    assert set(d.inputs.conditions) <= covered, set(d.inputs.conditions) - covered
    measured = {p for bodies in (held["bodies"], held["layered_bodies"]) for props in bodies.values() for p in props}
    assert set(d.inputs.properties) <= measured, set(d.inputs.properties) - measured
    for run in held["runs"]:
        h = _square({"left": ("potential", 0.0), "right": (run["kind"], run["value"]), "bottom": ("insulating", None),
                     "top": ("insulating", None)}, _bodies(held["bodies"]), engine)
        f = p.write(h)
        solving.check(h, f, solving.render(f, h), d)
        assert run["line"] in _sections(f)["right"], (run["kind"], _sections(f)["right"])
        for body, props in held["bodies"].items():
            assert {m["line"] for m in props.values()} <= set(_sections(f)[body]), (body, _sections(f)[body])
        fixes, eps_r = defines[run["kind"]], held["bodies"]["square"]["relative_permittivity"]["value"]
        exact = fixes.sign * run["value"] if fixes.quantity == "phi" else -fixes.sign * run["value"] / (EPS0 * eps_r)
        assert run["potential"] == pytest.approx(exact, rel=1e-12), run["kind"]   # phi = a x; n . D = -eps0 eps_r a
    for face in held["faces"]:
        h = _square({"left": ("potential", 0.0), "right": ("potential", 1.0), "bottom": ("insulating", None),
                     "top": ("insulating", None), face["kind"]: (face["kind"], None)},
                    _bodies(held["layered_bodies"]), engine)
        f = p.write(h)
        solving.check(h, f, solving.render(f, h), d)
        assert _sections(f)[face["kind"]] == [f'Name = "{face["kind"]}"'], _sections(f)[face["kind"]]
        for body, props in held["layered_bodies"].items():
            assert {m["line"] for m in props.values()} <= set(_sections(f)[body]), (body, _sections(f)[body])
        assert defines[face["kind"]].quantity == "[n.D]"
        low, high = (held["layered_bodies"][b]["relative_permittivity"]["value"] for b in ("low", "high"))
        assert face["potential"] == pytest.approx((0.5 / low) / (0.5 / low + 0.5 / high), rel=1e-12)  # in series


@pytest.mark.parametrize("engine,fixture", _write_fixtures(),
                         ids=lambda v: v if isinstance(v, str) else v.given["handed"])
def test_every_parser_writes_the_entries_its_fixtures_say(engine, fixture):
    """Fails if a parser's `write`, handed the case its fixture declares — beside it the engine's
    declared defaults, as the framework hands them — returns a form femkit's check refuses, or one
    whose sections lack an entry its fixture says they hold: for Elmer, `surface_charge` written
    with the charge it is handed and `normal_flux` negated, as measured 2026-11-29 — Elmer's
    `Surface Charge Density = s` holding n . D = -s (models.md § 9.1: "for `write`, a handed case
    and the entries its form must hold"; § 6.1)."""
    p = dict(_parsers())[engine]
    d = next(e for e in catalogue.load_environments().values() if e.engine == engine and e.parser is not None)
    held = json.loads((Path(p.__file__).parent / "fixtures" / fixture.given["handed"]).read_text(encoding="utf-8"))
    h = dataclasses.replace(form.handed_of(held), defaults=solving.defaults(d), translation=solving.translation(d),
                            properties=solving.properties(d),
                            writes=solving.writes(d, held["formulation"], catalogue.load_artifacts()))
    f = p.write(h)
    solving.check(h, f, solving.render(f, h), d)
    lines = {m.heading: [e.line for e in m.entries] for file in f.files.values() for m in file.members
             if isinstance(m, form.Section)}
    for heading, want in fixture.expects.items():
        assert set(want) <= set(lines.get(heading, ())), (heading, lines.get(heading))


@pytest.mark.parametrize("engine,fixture", _status_fixtures(),
                         ids=lambda v: v if isinstance(v, str) else v.given["log"])
def test_every_parser_gives_the_run_status_record_its_fixtures_say(engine, fixture):
    """Fails if a parser's `status`, run on a log its engine wrote and its exit code, does not give
    the one run-status record in its one shape, holding what its fixture says — the outcome,
    `finished`, `failed` or `not-converged`, whether each solve converged, the values used — the
    one generic test of every parser over its declared fixtures (models.md § 9.1: "femkit holds
    every parser to it by one generic test of any parser over the fixtures it declares")."""
    p = dict(_parsers())[engine]
    log = (Path(p.__file__).parent / "fixtures" / fixture.given["log"]).read_text(encoding="utf-8")
    record = p.status(parsing.Run(log=log, exit=fixture.given["exit"]))
    documents.check("status", record)
    for key, want in fixture.expects.items():
        head, _, rest = key.partition(".")
        assert (record[head][rest] if rest else record[head]) == want, key


def test_every_parser_declares_fixtures_of_each_of_its_functions():
    """Fails if a parser declares no fixture of its write, its status or its read — what it must
    expose to the person unproven (models.md § 9.1: "for `write`, a handed case and the entries its
    form must hold; for `status`, a log …; for `read`, result files …")."""
    for engine, p in _parsers():
        assert {f.function for f in p.FIXTURES} >= {"write", "status", "read"}, engine


# ------------------------------------------------------------------ femkit's renderer and its check

def _handed() -> form.Handed:
    def v(handle, value):
        return form.Value(handle=handle, value=value, unit="1", origin=f"the test's {handle}")
    elmer = catalogue.load_environments()["elmer"]
    return form.Handed(
        formulation="electrostatics", unknown="potential", step=v("step", "stationary"), dimension=2,
        meaning=v("meaning", "per unit depth"), scaling=v("scaling", 1.0), mesh=v("mesh", "mesh"),
        groups=(form.Group("domain", "body", 2, v("group:domain", "domain")),
                form.Group("left", "outer_boundary", 1, v("group:left", "left"))),
        materials={"domain": {"relative_permittivity": v("material:domain:relative_permittivity", 1.0)}},
        conditions=(form.Condition("left", "potential", {"value": v("condition:left:value", 0.0)}),),
        sources=(), numerics={"element.family": v("numerics:element.family", "lagrange"),
                              "element.degree": v("numerics:element.degree", 1),
                              "solver.kind": v("numerics:solver.kind", "direct")},
        constants={"vacuum_permittivity": v("constant:vacuum_permittivity", 8.8541878188e-12)},
        defaults={name: v(f"default:{name}", d.value) for name, d in elmer.inputs.defaults.items()},
        statements={}, writes=solving.writes(elmer, "electrostatics", catalogue.load_artifacts()),
        translation=solving.translation(elmer), properties=solving.properties(elmer))


def _elmer():
    d = catalogue.load_environments()["elmer"]
    return d, solving.parser(d)


def test_the_rendered_input_writes_each_origin_directly_above_its_line_and_passes_the_check():
    """Fails if femkit's renderer does not write each handed value's origin as a comment directly
    above the line spelling it — one comment, each origin in turn, above a line spelling two values,
    the element's family and its degree — or its check refuses an input rendered whole (models.md
    § 9.1: "its origin written as a comment directly above it … one comment line, each value's
    origin in turn where the line spells several")."""
    d, p = _elmer()
    h = _handed()
    f = p.write(h)
    rendered = solving.render(f, h)
    solving.check(h, f, rendered, d)
    lines = rendered["case.sif"].text.splitlines()
    at = next(i for i, line in enumerate(lines) if line.strip() == "Potential = 0.0")
    assert lines[at - 1].strip() == "! from the test's condition:left:value"
    at = next(i for i, line in enumerate(lines) if line.strip() == 'Element = "n:1"')   # one line spelling two values
    assert lines[at - 1].strip() == ("! from the test's numerics:element.family; from the test's "
                                     "numerics:element.degree"), lines[at - 1]


def test_a_renderer_dropping_a_line_is_femkits_defect():
    """Fails if a rendered text missing a line femkit's list holds passes the check (models.md
    § 9.1: "a renderer's bug leaves no trace in what it failed to write, so only two sources
    compared see a line dropped"; § 13: defect, exit 1)."""
    d, p = _elmer()
    h = _handed()
    f = p.write(h)
    rendered = solving.render(f, h)
    good = rendered["case.sif"]
    dropped = solving.Rendered(text=good.text.replace("  Potential = 0.0\n", ""), lines=good.lines)
    with pytest.raises(solving.Defect, match="Potential = 0.0"):
        solving.check(h, f, {"case.sif": dropped}, d)


def test_a_writer_leaving_a_value_unspelled_or_stating_an_output_file_is_femkits_defect():
    """Fails if the check passes a form that spells no entry of a handed value it names, or one
    stating an entry the engine's definition says no input states — Elmer's `Output File`
    (models.md § 9.1: "every parameter handed is spelled by an entry or refused by name … every
    Elmer input sets `Results Directory "results"` and sets no `Output File`")."""
    d, p = _elmer()
    h = _handed()
    f = p.write(h)
    unspelled = dataclasses.replace(f, files={"case.sif": dataclasses.replace(f.files["case.sif"], members=tuple(
        dataclasses.replace(m, entries=tuple(e for e in m.entries if "condition:left:value" not in e.handles))
        if isinstance(m, form.Section) else m for m in f.files["case.sif"].members))})
    with pytest.raises(solving.Defect, match="condition:left:value"):
        solving.check(h, unspelled, solving.render(unspelled, h), d)
    header = f.files["case.sif"].members[0]
    stated = dataclasses.replace(f, files={"case.sif": dataclasses.replace(f.files["case.sif"], members=(
        dataclasses.replace(header, entries=(*header.entries, form.Entry('Output File = "case.result"'))),
        *f.files["case.sif"].members[1:]))})
    with pytest.raises(solving.Defect, match="Output File"):
        solving.check(h, stated, solving.render(stated, h), d)


# ------------------------------------------------------------------ the stage programs, as a job runs them

def _run(program: str, *args: str, cwd: Path, env: dict | None = None) -> subprocess.CompletedProcess:
    for name in (program, "documents.py", "report.py"):
        if (STAGES / name).is_file():
            (cwd / name).write_bytes((STAGES / name).read_bytes())
    return subprocess.run([sys.executable, program, *args], cwd=cwd, capture_output=True, text=True,
                          env={**os.environ, **(env or {})})


def _write(path: Path, kind: str, **fields) -> str:
    path.write_text(json.dumps(documents.make(kind, **fields)), encoding="utf-8")
    return path.name


def _report(groups: dict) -> dict:
    return {g: {"dimension": d, "regions": [i + 1], "elements": 4, "measure": 1.0}
            for i, (g, d) in enumerate(groups.items())}


def test_the_names_check_stops_a_run_whose_input_names_a_group_the_mesh_lacks(tmp_path):
    """Fails if the solve's names check passes an input naming a group its mesh's report lacks, or
    does not name it (models.md § 9.1: "its refusal naming each name missing"; workflow.md § 2.1)."""
    names = _write(tmp_path / "names.json", "names", names=["domain", "left", "lefft"])
    report = _write(tmp_path / "report.json", "report", dimension=2, groups=_report({"domain": 2, "left": 1}))
    done = _run("check_names.py", names, report, cwd=tmp_path)
    assert done.returncode == 1 and "`lefft`" in done.stderr.strip().splitlines()[-1]
    names = _write(tmp_path / "names.json", "names", names=["domain", "left"])
    assert _run("check_names.py", names, report, cwd=tmp_path).returncode == 0


def test_a_report_measured_unlike_its_region_map_fails_the_conversion(tmp_path):
    """Fails if a converter's check passes a report whose group's measure lies beyond the recipe's
    tolerance of the region map's, or passes one whose command did not exit 0 (geometry.md §§ 5, 8:
    the one check of a report)."""
    (tmp_path / "mesh").mkdir()
    (tmp_path / "mesh" / "mesh.names").write_text("$ left = 1\n")
    recipe = _write(tmp_path / "recipe.json", "recipe", dimension=2, groups={"left": 1}, size=0.1, order=1,
                    tolerance=1e-6, growth=None, quality=None, sizes={})
    handed = _write(tmp_path / "handed.json", "handed", dimension=2, groups={"left": 1})
    regions = _write(tmp_path / "regions.json", "regions", dimension=2, order=1, groups={"left": {
        "dimension": 1, "elements": 4, "measure": 1.5, "geometry": 1.5, "difference": 0.0, "quality": None}})
    report = _write(tmp_path / "report.json", "report", dimension=2, groups=_report({"left": 1}))
    args = (recipe, handed, regions, report, "checked.json", "outputs.json", "mesh")
    done = _run("check_report.py", *args, cwd=tmp_path, env={documents.COMMAND_STATUS: "0"})
    assert done.returncode == 1 and "`left`" in done.stderr
    regions = _write(tmp_path / "regions.json", "regions", dimension=2, order=1, groups={"left": {
        "dimension": 1, "elements": 4, "measure": 1.0, "geometry": 1.0, "difference": 0.0, "quality": None}})
    assert _run("check_report.py", *args, cwd=tmp_path, env={documents.COMMAND_STATUS: "0"}).returncode == 0
    assert set(json.loads((tmp_path / "outputs.json").read_text())["files"]) == {"mesh/mesh.names", "report.json"}
    assert _run("check_report.py", *args, cwd=tmp_path, env={documents.COMMAND_STATUS: "1"}).returncode == 1


def test_the_generic_check_fails_a_run_whose_program_refused_a_value(tmp_path):
    """Fails if the generic check of declared outputs passes a run whose program's `returned` holds a
    refusal, naming it (workflow.md § 2.1)."""
    (tmp_path / "nodes.nc").write_bytes(b"x")
    returned = _write(tmp_path / "returned.json", "returned", refused=[{"what": "potential_middle",
                                                                       "why": "returned None"}])
    done = _run("check_outputs.py", returned, "checked.json", "outputs.json", "nodes.nc", cwd=tmp_path,
                env={documents.COMMAND_STATUS: "0"})
    assert done.returncode == 1 and "potential_middle" in done.stderr
    returned = _write(tmp_path / "returned.json", "returned", refused=[])
    assert _run("check_outputs.py", returned, "checked.json", "outputs.json", "nodes.nc", cwd=tmp_path,
                env={documents.COMMAND_STATUS: "0"}).returncode == 0


# ------------------------------------------------------------------ a stage's identity

def test_a_stage_s_id_holds_no_shape_number_of_its_record():
    """Fails if a stage's ID changes with `stage.json`'s shape number, or is not the SHA-256 of what
    it is made from alone (workflow.md § 4: "`stage.json`'s shape number is no part of what a stage
    is made from")."""
    made = identity.Made(kind="mesh", takes_from={}, documents={}, filler=None, plan=None, brings={}, extras={},
                         engine="elmer", environment="gmsh", programs={}, target="h", fingerprint="f")
    kept = json.loads(identity.kept(kit.ctx(), made)["stage.json"])
    assert kept["schema"] == identity.SHAPE
    assert identity.identity(made) == identity.persist.canonical_sha256(kept["made_from"])
