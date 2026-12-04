"""The translation, slice 1 (ADR 0027; workflow.md §§ 1, 2, 4; models.md § 9.1; geometry.md §§ 5, 6,
8): a prep naming no engine refused; every parser held to the one API by its declared fixtures; femkit's renderer of a form and its check, a miss femkit's defect; the
solve's names check; the one check of a report; the generic check of declared outputs; a stage's
identity by the one rule, its record's shape no part of it. On copies of the templates, and on the
stage programs run as a job runs them."""

from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from femkit.core import dirs
from femkit.core.errors import UsageError
from femkit.definitions import catalogue
from femkit.engines import form, parsing
from femkit.engines.stages import documents
from femkit.models import inputs as solving
from femkit.workflow import identity
from tests import kit
from tests.kit import laplace  # noqa: F401 -- fixture

SHIPPED = dirs.definitions()   # femkit's shipped definitions: no test here edits a copy of its own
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


# ------------------------------------------------------------------ every parser, by the one API

def _parsers() -> list[tuple[str, object]]:
    """Each engine's parser, as its definition names it (models.md § 9.1)."""
    out = []
    for d in catalogue.load_environments(SHIPPED).values():
        if d.parser is not None and d.engine is not None:
            out.append((d.engine, solving.parser(d)))
    return sorted(dict(out).items())


def _status_fixtures():
    return [(engine, f) for engine, p in _parsers() for f in p.FIXTURES if f.function == "status"]


def _write_fixtures(given: str = "handed"):
    return [(engine, f) for engine, p in _parsers() for f in p.FIXTURES if f.function == "write" and given in f.given]


def _definition(engine: str):
    return next(e for e in catalogue.load_environments(SHIPPED).values() if e.engine == engine and e.parser is not None)


def _square(kinds: dict[str, tuple[str, float | None]], bodies: dict[str, dict[str, float]], engine,
            meaning: str = "per unit depth", step: str = "stationary", element: tuple[str, int] = ("lagrange", 1),
            constants: dict[str, float] | None = None) -> form.Handed:
    """What a writer is handed for a case on the unit square — each group with the condition kind and
    value ``kinds`` gives it, each body with its properties by their names in the property list, the
    square's meaning, its step's kind, its element and the formulation's constants — beside the
    engine's declared defaults, the files its solve may write and its translation table, as the
    framework hands them."""
    def v(handle, value, unit="1"):
        return form.Value(handle=handle, value=value, unit=unit, origin=f"the test's {handle}")
    d = _definition(engine)
    filled = solving.tables(d, "electrostatics", catalogue.load_artifacts(SHIPPED))
    rows, props, kept = filled["translation"], filled["properties"], filled["constant_rows"]
    groups = [form.Group(b, 2, v(f"group:{b}", b), True) for b in bodies]
    groups += [form.Group(g, 1, v(f"group:{g}", g), True) for g in kinds]
    conditions = tuple(form.Condition(g, kind, {} if value is None else {"value": v(
        f"condition:{g}:value", value, rows[kind]["value"].unit)}) for g, (kind, value) in kinds.items())
    return form.Handed(
        formulation="electrostatics", unknown="potential", step=v("step", step), dimension=2,
        meaning=v("meaning", meaning), scaling=v("scaling", 1.0), mesh=v("mesh", "mesh"),
        groups=tuple(sorted(groups, key=lambda g: g.name)),
        materials={b: {p: v(f"material:{b}:{p}", e, props[p].unit) for p, e in held.items()}
                   for b, held in bodies.items()},
        conditions=conditions, sources=(), numerics={"element.family": v("numerics:element.family", element[0]),
                                                     "element.degree": v("numerics:element.degree", element[1]),
                                                     "solver.kind": v("numerics:solver.kind", "direct")},
        constants={name: v(f"constant:{name}", value, kept[name].unit if name in kept else "1")
                   for name, value in (constants or {"vacuum_permittivity": EPS0}).items()},
        statements={}, **filled)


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
    defines = {k: s.defines for k, s in catalogue.load_formulations(SHIPPED)["electrostatics"].conditions.items()}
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
    assert held["constants"]["vacuum_permittivity"]["value"] == EPS0      # the eps0 the charge runs were handed
    square = {"left": ("potential", 0.0), "right": ("potential", 1.0), "bottom": ("insulating", None),
              "top": ("insulating", None)}
    measured_elements = {(f, int(k)): line for f, degrees in held["elements"].items() for k, line in degrees.items()}
    rows = [*({"meaning": m} for m in d.inputs.meanings), *({"step": s} for s in d.inputs.steps),
            *({"element": (f, k)} for f, degrees in d.inputs.elements.items() for k in degrees),
            *({"constants": {name: held["constants"].get(name, {}).get("value")}} for name in d.inputs.constants)]
    for row in rows:              # each row of the rest of its vocabulary a run measured, by the line it held
        (key, value), = row.items()
        line = {"meaning": lambda: held["meanings"].get(value), "step": lambda: held["steps"].get(value),
                "element": lambda: measured_elements.get(value),
                "constants": lambda: held["constants"].get(next(iter(value)), {}).get("line")}[key]()
        if line is None:          # declared not measured: nothing to hold it to, and nothing refused for it
            continue
        h = _square(square, _bodies(held["bodies"]), engine, **row)
        f = p.write(h)
        solving.check(h, f, solving.render(f, h), d)
        assert line in {e.line for file in f.files.values() for m in file.members if isinstance(m, form.Section)
                        for e in m.entries}, row


@pytest.mark.parametrize("engine", [engine for engine, _ in _parsers()])
def test_a_word_or_a_constant_its_engines_table_has_no_row_for_is_named_not_raised(engine):
    """Fails if a parser's write, handed a meaning, a step kind, an element's family or degree, or a
    constant its engine's definition has no row for at all, raises or drops it rather than naming it
    by its handle in its form's `refused` (models.md § 6.1: "a word its table has no row for at all
    is named in its form's `refused`"; § 9.1)."""
    p = dict(_parsers())[engine]
    square, body = {"left": ("potential", 0.0), "right": ("potential", 1.0)}, {"square": {"relative_permittivity": 1.0}}

    def refused(h: form.Handed) -> set[str]:
        return {handle for handle, _ in p.write(h).refused}

    assert "meaning" in refused(_square(square, body, engine, meaning="no such meaning"))
    assert "step" in refused(_square(square, body, engine, step="no such step"))
    assert "numerics:element.family" in refused(_square(square, body, engine, element=("no such family", 1)))
    assert "numerics:element.degree" in refused(_square(square, body, engine, element=("lagrange", 99)))
    assert "constant:no_such" in refused(_square(square, body, engine, constants={"vacuum_permittivity": EPS0,
                                                                                 "no_such": 1.0}))


def test_elmers_writer_names_a_material_on_a_face_and_a_condition_on_a_body_not_raised():
    """Fails if Elmer's parser's write, handed a material on a group below the frame's dimension, a
    condition on a group of the frame's dimension — which femkit's translation for Elmer writes in a
    Body section and a Boundary Condition section alone — or a condition on a group Elmer's mesh does
    not keep, drops it or writes a section for it, leaving femkit's check to call it femkit's defect,
    rather than naming it by its handle in its form's `refused` (models.md § 9.1: "Anything stated on
    a group the engine's mesh does not keep … its writer refuses by name"; "So does a material on a
    boundary or a condition on a body"; § 7)."""
    p, d = dict(_parsers())["elmer"], _definition("elmer")
    base = _square({"left": ("potential", 0.0), "right": ("potential", 1.0)},
                   {"square": {"relative_permittivity": 1.0}}, "elmer")

    def v(handle, value, unit):
        return form.Value(handle=handle, value=value, unit=unit, origin=f"the test's {handle}")

    faced = dataclasses.replace(base, materials={**base.materials, "left": {"relative_permittivity": v(
        "material:left:relative_permittivity", 2.0, solving.properties(d)["relative_permittivity"].unit)}})
    held = dataclasses.replace(base, conditions=(*base.conditions, form.Condition("square", "potential", {"value": v(
        "condition:square:value", 0.5, solving.translation(d)["potential"]["value"].unit)})))
    lost = dataclasses.replace(base, groups=tuple(dataclasses.replace(g, kept=g.name != "left") for g in base.groups))
    for h, handle in ((faced, "material:left:relative_permittivity"), (held, "condition:square:value"),
                      (lost, "condition:left:value")):
        f = p.write(h)
        assert handle in {r for r, _ in f.refused}, f.refused
        solving.check(h, f, solving.render(f, h), d)       # nothing left unspelled and unrefused
    names = [e.line for file in p.write(lost).files.values() for m in file.members if isinstance(m, form.Section)
             for e in m.entries if e.line.startswith("Name = ")]
    assert 'Name = "left"' not in names and 'Name = "right"' in names, names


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
    d = next(e for e in catalogue.load_environments(SHIPPED).values() if e.engine == engine and e.parser is not None)
    held = json.loads((Path(p.__file__).parent / "fixtures" / fixture.given["handed"]).read_text(encoding="utf-8"))
    h = form.handed_of(held, **solving.tables(d, held["formulation"], catalogue.load_artifacts(SHIPPED)))
    f = p.write(h)
    solving.check(h, f, solving.render(f, h), d)
    lines = {m.heading: [e.line for e in m.entries] for file in f.files.values() for m in file.members
             if isinstance(m, form.Section)}
    for heading, want in fixture.expects.items():
        assert set(want) <= set(lines.get(heading, ())), (heading, lines.get(heading))


def test_a_writers_fixture_written_in_another_shape_is_refused_never_read_as_current():
    """Fails if a parser's `write` fixture of another schema than what a writer is handed now, or one
    holding a key what a writer is handed, or a group in it, no longer has — or lacking one it has
    now — reads as current, the stale key ignored or the missing one filled silently (models.md
    § 9.1; conventions § 3: never a default chosen silently)."""
    held = json.loads((Path(form.__file__).parent / "elmer" / "fixtures" / "handed.json").read_text(encoding="utf-8"))
    tables = {name: {} for name in solving.tables(_definition("elmer"), "electrostatics", catalogue.load_artifacts(SHIPPED))}
    assert form.handed_of(held, **tables).groups
    with pytest.raises(ValueError, match="schema"):
        form.handed_of({**held, "schema": form.SCHEMA - 1}, **tables)
    with pytest.raises(ValueError, match="stale.*places"):
        form.handed_of({**held, "places": {}}, **tables)
    with pytest.raises(ValueError, match="missing.*elements"):
        form.handed_of(held, **{k: t for k, t in tables.items() if k != "elements"})
    stale = {**held, "groups": [{**held["groups"][0], "place": "outer_boundary"}, *held["groups"][1:]]}
    with pytest.raises(TypeError, match="place"):
        form.handed_of(stale, **tables)
    lacking = {**held, "groups": [{k: v for k, v in held["groups"][0].items() if k != "kept"}, *held["groups"][1:]]}
    with pytest.raises(TypeError, match="kept"):
        form.handed_of(lacking, **tables)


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


# ------------------------------------------------------------------ the engines whose plan makes a study's mesh

@pytest.mark.parametrize("change", ["empty route", "a converter of the mesher's name"])
def test_a_plan_takes_a_mesh_only_where_each_block_s_own_declaration_makes_it(laplace, definitions, change):
    """Fails if an engine whose route for the study's mesh makes no mesh at its order is among the
    engines that can solve it: a route with no block, which makes none until its plan declares the
    orders its solve meshes at; or a mesh block whose mesher makes order 1 alone, found instead
    among the converters by a converter of the same name that makes order 2 (definitions.md § 4.8:
    "each block's filler found among the declarations of its kind's filler type … never by its name
    alone … an empty route makes no geometry order")."""
    elmer = definitions / "environments" / "elmer.toml"
    if change == "empty route":
        kit.rewrite(elmer, 'blocks = [{ kind = "mesh", filler = "gmsh" }, { kind = "convert", filler = "elmergrid" }]',
                    "blocks = []")
        kit.rewrite(elmer, '[plan.solve]\nkind = "solve"', '[plan.solve]\nkind = "solve"\nmerges = ["mesh"]')
    else:
        kit.rewrite(definitions / "meshers" / "gmsh.toml", "orders = [1, 2]", "orders = [1]")
        (definitions / "converters" / "gmsh.toml").write_text(
            (definitions / "converters" / "elmergrid.toml").read_text(encoding="utf-8"), encoding="utf-8")
        kit.rewrite(laplace / "mesh/uniform.toml", "order = 1", "order = 2")
    (row,) = kit.run("study.list", project="laplace_square").studies
    assert row.engines == []


# ------------------------------------------------------------------ femkit's renderer and its check

def _handed() -> form.Handed:
    def v(handle, value):
        return form.Value(handle=handle, value=value, unit="1", origin=f"the test's {handle}")
    elmer = catalogue.load_environments(SHIPPED)["elmer"]
    return form.Handed(
        formulation="electrostatics", unknown="potential", step=v("step", "stationary"), dimension=2,
        meaning=v("meaning", "per unit depth"), scaling=v("scaling", 1.0), mesh=v("mesh", "mesh"),
        groups=(form.Group("domain", 2, v("group:domain", "domain"), True),
                form.Group("left", 1, v("group:left", "left"), True)),
        materials={"domain": {"relative_permittivity": v("material:domain:relative_permittivity", 1.0)}},
        conditions=(form.Condition("left", "potential", {"value": v("condition:left:value", 0.0)}),),
        sources=(), numerics={"element.family": v("numerics:element.family", "lagrange"),
                              "element.degree": v("numerics:element.degree", 1),
                              "solver.kind": v("numerics:solver.kind", "direct")},
        constants={"vacuum_permittivity": v("constant:vacuum_permittivity", 8.8541878188e-12)},
        defaults={name: v(f"default:{name}", d.value) for name, d in elmer.inputs.defaults.items()},
        statements={}, writes=solving.writes(elmer, "electrostatics", catalogue.load_artifacts(SHIPPED)),
        translation=solving.translation(elmer), properties=solving.properties(elmer),
        constant_rows=solving.constants(elmer), meanings=solving.meanings(elmer), steps=solving.steps(elmer),
        elements=solving.elements(elmer))


def _elmer():
    d = catalogue.load_environments(SHIPPED)["elmer"]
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


def test_a_form_leaving_out_a_file_its_engine_declares_a_solve_writes_is_femkits_defect():
    """Fails if the check passes a form whose `writes` leaves out an artifact type the engine's
    definition declares a solve of its formulation writes: the graph wires a solve's outputs from
    that declaration, with no input written, so a form saying less would hand the solve's check a
    file it never wrote (models.md § 9.1: "the files the form says the solve writes to those it
    declares a solve of the formulation writes, each of them and none other"; workflow.md § 2.1)."""
    d, p = _elmer()
    h = _handed()
    silent = dataclasses.replace(p.write(h), writes=())
    with pytest.raises(solving.Defect, match="solve/elmer-vtu"):
        solving.check(h, silent, solving.render(silent, h), d)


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
    return {g: {"regions": [i + 1], "elements": 4} for i, g in enumerate(groups)}


def test_the_names_check_stops_a_run_whose_input_names_a_group_the_mesh_lacks(tmp_path):
    """Fails if the solve's names check passes an input naming a group its mesh's report lacks, or
    does not name it (models.md § 9.1: "its refusal naming each name missing"; workflow.md § 2.1)."""
    names = _write(tmp_path / "names.json", "names", names=["domain", "left", "lefft"])
    report = _write(tmp_path / "report.json", "report", groups=_report({"domain": 2, "left": 1}))
    done = _run("check_names.py", names, report, cwd=tmp_path)
    assert done.returncode == 1 and "`lefft`" in done.stderr.strip().splitlines()[-1]
    names = _write(tmp_path / "names.json", "names", names=["domain", "left"])
    assert _run("check_names.py", names, report, cwd=tmp_path).returncode == 0


def test_a_report_missing_a_handed_group_fails_the_conversion(tmp_path):
    """Fails if a converter's check passes a report that leaves out a handed group or holds no
    element of it, or passes one whose command did not exit 0 (geometry.md § 5: "Every handed group
    must be in the report, with at least one region and one element there")."""
    (tmp_path / "mesh").mkdir()
    (tmp_path / "mesh" / "mesh.names").write_text("$ left = 1\n")
    handed = _write(tmp_path / "handed.json", "handed", dimension=2, groups={"left": 1, "right": 1})
    report = _write(tmp_path / "report.json", "report", groups=_report({"left": 1}))
    args = (handed, report, "checked.json", "outputs.json", "mesh")
    done = _run("check_report.py", *args, cwd=tmp_path, env={documents.COMMAND_STATUS: "0"})
    assert done.returncode == 1 and "`right`" in done.stderr
    _write(tmp_path / "report.json", "report", groups={**_report({"left": 1}), "right": {"regions": [2], "elements": 0}})
    done = _run("check_report.py", *args, cwd=tmp_path, env={documents.COMMAND_STATUS: "0"})
    assert done.returncode == 1 and "`right`" in done.stderr
    _write(tmp_path / "report.json", "report", groups=_report({"left": 1, "right": 1}))
    assert _run("check_report.py", *args, cwd=tmp_path, env={documents.COMMAND_STATUS: "0"}).returncode == 0
    assert set(json.loads((tmp_path / "outputs.json").read_text())["files"]) == {"mesh/mesh.names", "report.json"}
    assert _run("check_report.py", *args, cwd=tmp_path, env={documents.COMMAND_STATUS: "1"}).returncode == 1


def test_the_observe_program_hands_each_group_its_regions_and_its_dimension(tmp_path):
    """Fails if femkit's observe program does not hand the person's functions each group with its
    regions from the engine's mesh report and its dimension from the `groups.json` of the geometry
    that mesh was made from (models.md § 5.2: `case.groups.<name>`; geometry.md § 7)."""
    person = STAGES.parent / "person"
    for source in (person / "observing.py", person / "values.py", STAGES / "documents.py"):
        (tmp_path / source.name).write_bytes(source.read_bytes())
    _write(tmp_path / "shared.json", documents.SHARED, shares=[])
    _write(tmp_path / "report.json", "report", groups=_report({"domain": 2, "left": 1}))
    piece = {"dimension": 1, "tag": 1}
    _write(tmp_path / "groups.json", "groups", dimension=2, unpromised=[], groups={
        "domain": {"dimension": 2, "pieces": [piece | {"dimension": 2}]}, "left": {"dimension": 1, "pieces": [piece]}})
    told = subprocess.run([sys.executable, "-c", "import json, observing\n"
                           "case = observing.case_of({'shared': 'shared.json', 'solve': 'solve', 'defs': {}, "
                           "'study': 's', 'engine': 'elmer'}, {'report': 'report.json', 'groups': 'groups.json'})\n"
                           "print(json.dumps({n: [g.regions, g.dimension] for n, g in vars(case.groups).items()}))"],
                          cwd=tmp_path, capture_output=True, text=True)
    assert told.returncode == 0 and json.loads(told.stdout) == {"domain": [[1], 2], "left": [[2], 1]}, told.stderr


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

def test_a_stages_id_holds_its_records_shape_and_its_record_no_version_of_femkits_code():
    """Fails if a stage's ID is not the SHA-256 of what it is made from with `stage.json`'s shape
    number — a record of an older shape would lie in a current stage's folder — or `stage.json`
    holds anything of femkit's code, whose versions lie with its copies in `prepared.json`
    (workflow.md § 4: "shape number is part of a stage's ID"; "Each file of femkit's code it runs
    is recorded with its copy"; conventions § 2)."""
    made = identity.Made(kind="mesh", takes_from={}, documents={}, filler=None, brings={}, extras={},
                         engine="elmer", environment="gmsh", target="h")
    kept = json.loads(identity.kept(kit.ctx(), made)["stage.json"])
    assert set(kept) == {"schema", "made_from", "prepared"} and kept["schema"] == identity.SHAPE
    assert identity.identity(made) == identity.persist.canonical_sha256(
        {"schema": identity.SHAPE, "made_from": kept["made_from"]})
