"""The translation, slice 1 (ADR 0027; workflow.md §§ 1, 2; models.md § 9.1; geometry.md §§ 5, 6, 8):
every parser held to the one API by its declared fixtures; femkit's renderer of a form and its
check, a miss femkit's defect; the solve's names check; the one check of a report; the generic check
of declared outputs. On copies of the templates, and on the stage programs run as a job runs
them."""

from __future__ import annotations

import dataclasses
import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from femkit.core.sentence import say
from femkit.definitions import catalogue
from femkit.engines import form, parsing
from femkit.engines.program import tables
from femkit.engines.stages import documents
from femkit.models import inputs as solving
from tests import kit
from tests.kit import laplace  # noqa: F401 -- fixture


# ------------------------------------------------------------------ every parser, by the one API

def _parsers() -> list[tuple[str, object]]:
    """Each engine's parser, as its `engine.toml` names it and its one loader imports it, by the
    engine (models.md § 9.1; translation.md § 3)."""
    return sorted((engine, e.parser_module) for engine, e in kit.shipped("engines").items())


def _status_fixtures():
    return [(engine, f) for engine, p in _parsers() for f in p.FIXTURES if f.function == "status"]


def _write_fixtures(given: str = "handed"):
    return [(engine, f) for engine, p in _parsers() for f in p.FIXTURES if f.function == "write" and given in f.given]


def _definition(engine: str):
    """The engine ``engine``, as its one loader returns it (translation.md § 3)."""
    return kit.shipped("engines")[engine]


def _square(kinds: dict[str, tuple[str, float | None]], bodies: dict[str, dict[str, float]], engine,
            meaning: str = "per unit depth", step: str = "stationary", element: tuple[str, int] = ("lagrange", 1),
            constants: dict[str, float] | None = None) -> form.Handed:
    """What a writer is handed for a case on the unit square — each group with the condition kind and
    value ``kinds`` gives it, a face unless ``bodies`` names it, each body with its properties by their
    names in the property list, the square's meaning, its step's kind, its element and the
    formulation's constants — beside the engine's declared defaults, the files its solve may write and
    its translation table, as the framework hands them."""
    def v(handle, value, unit="1"):
        return form.Value(handle=handle, value=value, unit=unit, origin=f"the test's {handle}")
    d = _definition(engine)
    filled = solving.tables(d, "electrostatics", catalogue.artifacts(kit.ctx()))
    rows, props, kept = filled["translation"], filled["properties"], filled["constant_rows"]
    groups = [form.Group(b, 2, v(f"group:{b}", b), True) for b in bodies]
    groups += [form.Group(g, 1, v(f"group:{g}", g), True) for g in kinds if g not in bodies]
    level = {g: documents.BODY if g in bodies else documents.BOUNDARY for g in kinds}
    conditions = tuple(form.Condition(g, kind, {} if value is None else {"value": v(
        f"condition:{g}:value", value, rows[kind][level[g]]["value"].unit)}) for g, (kind, value) in kinds.items())
    return form.Handed(
        formulation="electrostatics", unknown="potential", step_name="potential", physics_name="electrostatics",
        step=v("step", step), dimension=2, meaning=v("meaning", meaning), scaling=v("scaling", 1.0),
        mesh=v("mesh", "mesh"), groups=tuple(sorted(groups, key=lambda g: g.name)),
        materials={b: {p: v(f"material:{b}:{p}", e, props[p].unit) for p, e in held.items()}
                   for b, held in bodies.items()},
        conditions=conditions, sources=(), numerics={"element.family": v("numerics:element.family", element[0]),
                                                     "element.degree": v("numerics:element.degree", element[1]),
                                                     "solver.kind": v("numerics:solver.kind", "direct")},
        constants={name: v(f"constant:{name}", value, kept[name].unit if name in kept else "1")
                   for name, value in (constants or {"vacuum_permittivity": EPS0}).items()},
        statements={}, **filled)


EPS0 = 8.8541878188e-12


def _entries(f: form.Form) -> list[form.Entry]:
    return [e for file in f.files.values() for m in file.members if isinstance(m, form.Section) for e in m.entries]


def _on(f: form.Form, group: str) -> list[str]:
    """Each line of a form that spells a value stated on ``group``, by the value's handle: a material
    property's on it, or a condition's parameter — whichever section the engine writes it in."""
    return [e.line for e in _entries(f)
            if any(h.split(":")[1] == group for h in e.handles if h.startswith(("material:", "condition:")))]


def _named(f: form.Form, group: str) -> bool:
    """Whether a form names ``group``: its handle spelled by a section's heading or by an entry."""
    return f"group:{group}" in {h for file in f.files.values() for m in file.members if isinstance(m, form.Section)
                                for h in (*m.handles, *(h for e in m.entries for h in e.handles))}


def _bodies(held: dict) -> dict[str, dict[str, float]]:
    """Each body of a measured run by its name: each property's value, by its name in the list."""
    return {b: {p: m["value"] for p, m in props.items()} for b, props in held.items()}


def _measured(engine: str) -> dict:
    """The measured runs of ``engine``'s fixtures, each named once (translation.md § 8)."""
    p = dict(_parsers())[engine]
    return json.loads((Path(p.__file__).parent / "fixtures" / "measured.json").read_text(encoding="utf-8"))


def _checked(engine: str) -> list[tuple[tuple[str, ...], object]]:
    """Each row of ``engine`` that names the run checking it, by its place: its `engine.toml`'s rows
    of femkit's own values and its `[groups]` row, and its maps' rows."""
    e = _definition(engine)
    rows = [(("femkit", *at), r) for at, r in e.declared.femkit.flat()]
    rows += [(("groups", name), getattr(e.declared.groups, name)) for name in type(e.declared.groups).model_fields]
    rows += [place for m in e.maps.values() for place in m.rows()]
    return [(place, r) for place, r in rows if r.checked is not None]


@pytest.mark.parametrize("engine", [engine for engine, _ in _parsers()])
def test_each_rows_check_names_a_run_of_its_engines_fixtures(engine):
    """Fails if a row of an engine's map names in its `checked` a run its engine's fixtures do not
    hold by that name — a run named twice, or none — so a row would say it was checked by a run no one
    can read (translation.md § 8: "A row's `checked` is that name … the basic test of the maps holds
    each `checked` to its engine's fixtures"; § 6.2, `checked`: "the name of the measured run in the
    engine's fixtures that holds the row")."""
    runs = _measured(engine)["runs"]
    assert [(place, r.checked) for place, r in _checked(engine) if r.checked not in runs] == []


@pytest.mark.parametrize("engine", [engine for engine, _ in _parsers()])
def test_each_check_is_a_run_held_to_its_line_and_to_the_exact_answer(engine):
    """Fails if a row a run checked writes, for that run's case, another line than the one the run's
    input held — a condition's, a body's property's, the meaning's, the step kind's, the element's or
    a constant's — or names its group otherwise than its section alone for a kind with no parameter;
    or if what the run measured differs from the exact answer femkit's own convention gives — the
    formulation's `defines`, each relative permittivity as femkit states it — so a wrong sign or scale,
    in the formulation or in the engine's map, fails here and never in a run (translation.md § 8,
    test 4: "That run is held both to the line the grammar writes and to the exact answer femkit's
    convention gives. So a wrong sign fails a test, never a run of yours"; models.md § 6.1). The run
    on the layered capacitor's slab, its right layer a body held at 1 V and given its map's
    placeholder, holds a potential's row on a body: φ = min(2x, 1) at every node (models.md § 9.1)."""
    p, d, held = dict(_parsers())[engine], _definition(engine), _measured(engine)
    unknown = catalogue.formulations(kit.ctx())["electrostatics"].unknown
    defines = {k: s.defines for k, s in catalogue.formulations(kit.ctx())["electrostatics"].conditions.items()}
    sides = {"bottom": ("insulating", None), "top": ("insulating", None)}
    assert held["constants"]["vacuum_permittivity"]["value"] == EPS0      # the eps0 the charge runs were handed
    unspecified = dict(d.maps["electrostatics"].rows())[("properties", "relative_permittivity", "body")].unspecified

    def case(run: dict, **row) -> tuple[form.Handed, str]:
        """What the writer is handed for the run's case, with the choice of ``row`` where it names one,
        and the group its condition under test stands on."""
        if run["on"] == "layered":
            groups = {"left": ("potential", 0.0), "right": ("potential", 1.0), **sides, run["kind"]: (run["kind"], None)}
            return _square(groups, _bodies(held["layered_bodies"]), engine, **row), "right"
        if run["on"] == "held":                   # its right layer held whole, given the placeholder alone
            bodies = {**_bodies(held["layered_bodies"]), "high": {"relative_permittivity": unspecified.value}}
            groups = {"left": ("potential", 0.0), "high": (run["kind"], run["value"]), "sides": ("insulating", None),
                      "middle": ("interface", None)}
            return _square(groups, bodies, engine, **row), "high"
        right = (run["kind"], run["value"]) if run["on"] == "square" else ("potential", 1.0)
        return _square({"left": ("potential", 0.0), "right": right, **sides}, _bodies(held["bodies"]), engine,
                       **row), "right"

    for name, run in held["runs"].items():         # each run held to the exact answer femkit's convention gives
        if run["on"] == "square":
            fixes, eps_r = defines[run["kind"]], held["bodies"]["square"]["relative_permittivity"]["value"]
            exact = fixes.sign * run["value"] if fixes.quantity == "phi" else -fixes.sign * run["value"] / (EPS0 * eps_r)
            assert run["potential"] == pytest.approx(exact, rel=1e-12), name   # phi = a x; n . D = -eps0 eps_r a
        elif run["on"] == "layered":
            assert defines[run["kind"]].quantity == "[n.D]"
            low, high = (held["layered_bodies"][b]["relative_permittivity"]["value"] for b in ("low", "high"))
            assert run["potential"] == pytest.approx((0.5 / low) / (0.5 / low + 0.5 / high), rel=1e-12), name
        elif run["on"] == "held":                  # the body held whole: phi = min(2x, 1) at every node
            assert defines[run["kind"]].quantity == unknown.symbol and run["value"] == 1.0, name
            assert run["deviation"] <= 1e-12, name
        else:                                       # the cube: phi = x at every node, within round-off
            assert run["deviation"] <= 1e-12, name
    elements = {f"{f}/{k}": line for f, degrees in held["elements"].items() for k, line in degrees.items()}
    for place, row in _checked(engine):             # each checked row held to the line its run's input held
        run = held["runs"][row.checked]
        table, key = place[0], place[1:]
        if table in ("conditions",):
            kind = key[0]
            h, on = case(run)
            f = p.write(h)
            solving.check(h, f, solving.render(f, h), d)
            if len(key) > 2:                       # a kind's parameter: the line the run held, on its group
                assert run["kind"] == kind and run["line"] in _on(f, on), (place, _on(f, on))
            else:                                  # a kind with no parameter: its section alone, naming its group
                group = "top" if kind in held["natural"] else kind
                assert _named(f, group) and _on(f, group) == [], (place, _on(f, group))
        elif table == "properties":
            bodies = held["layered_bodies"] if run["on"] == "layered" else held["bodies"]
            f = p.write(h := case(run)[0])
            for body, props in bodies.items():
                assert props[key[0]]["line"] in _on(f, body), (place, body, _on(f, body))
        else:                                      # a word or a constant: the line the run's input held
            choice = {"meaning": ("meaning", key[-1]), "steps": ("step", key[-1]),
                      "numerics": ("element", tuple(key[-1].split("/")))}.get(table)
            row_ = {} if choice is None else {choice[0]: (choice[1][0], int(choice[1][1])) if table == "numerics"
                                              else choice[1]}
            f = p.write(h := case(run, **row_)[0])
            solving.check(h, f, solving.render(f, h), d)
            line = {"meaning": lambda: held["meanings"][key[-1]], "steps": lambda: held["steps"][key[-1]],
                    "numerics": lambda: elements[key[-1]],
                    "constants": lambda: held["constants"][key[0]]["line"]}[table]()
            assert line in {e.line for e in _entries(f)}, place


@pytest.mark.parametrize("engine", [engine for engine, _ in _parsers()])
def test_a_word_or_a_constant_its_engines_table_has_no_row_for_is_named_not_raised(engine):
    """Fails if a parser's write, handed a meaning, a step kind, an element's family or degree, or a
    constant its engine's definition has no row for at all, raises or drops it rather than naming it
    by its handle in its form's `refused`; or, handed an iterative solve — which femkit's library for
    NGSolve does not build — writes it as another solve, or leaves its kind or its tolerance neither
    spelled nor named there. This is the interim of models.md § 9.1, which the match retires (plan
    § 4, checklist item 14e): "Until then each engine's `write` reads its definition's tables itself,
    and names in its form's `refused` what it has no row for (§ 7)"; "today the form also has
    `refused`, each element its writer cannot write, named by its address"."""
    p, d = dict(_parsers())[engine], _definition(engine)
    square, body = {"left": ("potential", 0.0), "right": ("potential", 1.0)}, {"square": {"relative_permittivity": 1.0}}

    def refused(h: form.Handed) -> set[str]:
        return {handle for handle, _ in p.write(h).refused}

    assert "meaning" in refused(_square(square, body, engine, meaning="no such meaning"))
    assert "step" in refused(_square(square, body, engine, step="no such step"))
    assert "numerics:element.family" in refused(_square(square, body, engine, element=("no such family", 1)))
    assert "numerics:element.degree" in refused(_square(square, body, engine, element=("lagrange", 99)))
    assert "constant:no_such" in refused(_square(square, body, engine, constants={"vacuum_permittivity": EPS0,
                                                                                 "no_such": 1.0}))
    h = _square(square, body, engine)
    tolerance = form.Value(handle="numerics:solver.tolerance", value=1e-10, unit="1", origin="the test's tolerance")
    iterative = dataclasses.replace(h, numerics={**h.numerics, "solver.kind": dataclasses.replace(
        h.numerics["solver.kind"], value="iterative"), "solver.tolerance": tolerance})
    f = p.write(iterative)
    solving.check(iterative, f, solving.render(f, iterative), d)        # each value spelled, or named refused
    named, spelled = {r for r, _ in f.refused}, {x for e in _entries(f) for x in e.handles}
    solve = {"numerics:solver.kind", "numerics:solver.tolerance"}
    assert solve <= named or (solve <= spelled and not solve & named), (named, spelled)


@pytest.mark.parametrize("engine", [engine for engine, _ in _parsers()])
def test_a_writer_names_a_material_on_a_face_and_a_group_its_mesh_does_not_keep_not_raised(engine):
    """Fails if a parser's write, handed a material on a group below the frame's dimension — which
    femkit's translation writes in a body's section alone, for Elmer its Material, for NGSolve the
    `coefficient` its library applies over a body — or a condition on a group the engine's mesh does
    not keep, drops it or writes a section for it, leaving femkit's check to call it femkit's defect,
    rather than naming it by its handle in its form's `refused`. This is the interim of models.md
    § 9.1, which the match retires (plan § 4, checklist item 14e): "Until then each engine's `write`
    reads its definition's tables itself, and names in its form's `refused` what it has no row for
    (§ 7)". With the match, a material on a boundary "is the outcome of that level's row: Elmer's
    material on a boundary is `left_out` with its note" (§ 9.1; translation.md § 6.6)."""
    p, d = dict(_parsers())[engine], _definition(engine)
    base = _square({"left": ("potential", 0.0), "right": ("potential", 1.0)},
                   {"square": {"relative_permittivity": 1.0}}, engine)

    def v(handle, value, unit):
        return form.Value(handle=handle, value=value, unit=unit, origin=f"the test's {handle}")

    faced = dataclasses.replace(base, materials={**base.materials, "left": {"relative_permittivity": v(
        "material:left:relative_permittivity", 2.0, base.properties["relative_permittivity"].unit)}})
    lost = dataclasses.replace(base, groups=tuple(dataclasses.replace(g, kept=g.name != "left") for g in base.groups))
    for h, handle in ((faced, "material:left:relative_permittivity"), (lost, "condition:left:value")):
        f = p.write(h)
        assert handle in {r for r, _ in f.refused}, f.refused
        solving.check(h, f, solving.render(f, h), d)       # nothing left unspelled and unrefused
    assert not _named(p.write(lost), "left") and _named(p.write(lost), "right")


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
    d = _definition(engine)
    held = json.loads((Path(p.__file__).parent / "fixtures" / fixture.given["handed"]).read_text(encoding="utf-8"))
    h = kit.handed(held, **solving.tables(d, held["formulation"], catalogue.artifacts(kit.ctx())))
    f = p.write(h)
    solving.check(h, f, solving.render(f, h), d)
    lines = {m.heading: [e.line for e in m.entries] for file in f.files.values() for m in file.members
             if isinstance(m, form.Section)}
    for heading, want in fixture.expects.items():
        assert set(want) <= set(lines.get(heading, ())), (heading, lines.get(heading))


@pytest.mark.parametrize("engine,fixture", _status_fixtures(),
                         ids=lambda v: v if isinstance(v, str) else v.given.get("log", v.given.get("messages")))
def test_every_parser_gives_the_run_status_record_its_fixtures_say(engine, fixture, tmp_path, monkeypatch):
    """Fails if a parser's `status`, run as the solve's check runs it on a log its engine wrote and
    its exit code, does not write the one run-status record in its one shape, holding what its
    fixture says — the outcome, `finished`, `failed` or `not-converged`, whether each solve
    converged, the values used, and why it failed, a sentence's data — or if the check's verdict
    does not pass exactly a run that did not fail, carrying a failed one's reason whole: the one
    generic test of every parser over its declared fixtures (models.md § 9.1: "femkit holds every
    parser to it by one generic test of any parser over the fixtures it declares"; core.md § 12: a
    program's sentence "reaches femkit's own process whole: its template and its values")."""
    from femkit.core.sentence import Sentence
    p = dict(_parsers())[engine]
    held, given = Path(p.__file__).parent / "fixtures", fixture.given
    log, messages = (str(held / given[k]) if k in given else str(tmp_path / f"absent.{k}") for k in ("log", "messages"))
    documents.write(str(tmp_path / "parameters.json"), "parameters", documents.make("parameters", rows=[]))
    files = [str(tmp_path / f) for f in ("parameters.json", "status.json", "checked.json", "outputs.json")]
    monkeypatch.setenv(documents.COMMAND_STATUS, str(given["exit"]))
    assert parsing.main(p, ["status", files[0], log, messages, *files[1:]]) == 0
    record = documents.read(files[1], "status")
    for key, want in fixture.expects.items():
        head, _, rest = key.partition(".")
        assert (record[head][rest] if rest else record[head]) == want, key
    verdict, failed = documents.read(files[2], documents.CHECKED), record["outcome"] == parsing.FAILED
    assert verdict["passed"] is not failed
    assert not failed or Sentence.of(verdict["reason"]) == Sentence.of(record["reason"])


@pytest.mark.parametrize("engine,section,keyword,run,used", [
    ("elmer", "Boundary Condition 2", "Potential", ("finished.log", None), "1.000E+00"),
    ("ngsolve", "steps.potential.electrostatics.fixed.right", "value", (None, "finished.jsonl"), "1.0")])
def test_the_solves_check_finds_each_value_the_engine_used_by_the_one_key_its_row_and_echo_join_by(
        engine, section, keyword, run, used, tmp_path, capsys):
    """Fails if the solve's check, handed the run's log and its messages as a run hands them — each
    absent where the run wrote none — says a value the case asked is not reported, where its row
    spells its section and keyword as the input does — Elmer's `Boundary Condition 2`, `Potential`,
    which its echo reports lower-cased; NGSolve's tables' heading and key, which femkit's library
    reports in the run's messages: each side spells the one key by `parsing.used`, which alone
    lower-cases (models.md § 9.1: "the one `used` key … holds for both engines")."""
    p = dict(_parsers())[engine]
    row = {"handle": "condition:right:value", "section": section, "keyword": keyword, "default": None, "asked": "1.0"}
    documents.write(str(tmp_path / "parameters.json"), "parameters", documents.make("parameters", rows=[row]))
    held = Path(p.__file__).parent / "fixtures"
    log, messages = (str(held / f) if f else str(tmp_path / absent) for f, absent in zip(run, ("run.log", "messages.jsonl")))
    files = [str(tmp_path / f) for f in ("parameters.json", "status.json", "checked.json", "outputs.json")]
    assert parsing.main(p, ["status", files[0], log, messages, *files[1:]]) == 0
    assert f"{section}: {keyword} — default none, asked 1.0, used {used}" in capsys.readouterr().out


def test_every_parser_declares_fixtures_of_each_of_its_functions():
    """Fails if a parser declares no fixture of its write, its status or its read — what it must
    expose to the person unproven (models.md § 9.1: "for `write`, a handed case and the entries its
    form must hold; for `status`, a log …; for `read`, result files …")."""
    for engine, p in _parsers():
        assert {f.function for f in p.FIXTURES} >= {"write", "status", "read"}, engine


# ------------------------------------------------------------------ the engines whose plan makes a study's mesh

def test_a_route_takes_a_mesh_only_where_each_stage_s_own_declaration_makes_it(laplace, definitions):
    """Fails if an engine whose route to the study's mesh makes no mesh at its order is among the
    engines that can solve it: a mesh stage whose mesher makes order 1 alone, found instead among the
    converters by a converter of the same name that makes order 2 (definitions.md § 4: "Each stage's
    tool is found among the declarations of its kind's tools … It is never found by its name
    alone")."""
    kit.rewrite(definitions / "meshers" / "gmsh.toml", "orders = [1, 2]", "orders = [1]")
    (definitions / "converters" / "gmsh.toml").write_text(
        (definitions / "converters" / "elmergrid.toml").read_text(encoding="utf-8"), encoding="utf-8")
    kit.rewrite(laplace / "mesh/uniform.toml", "order = 1", "order = 2")
    (row,) = kit.run("study.list", project="laplace_square").studies
    assert row.engines == []


def test_an_empty_route_is_refused_when_it_loads_at_its_key(definitions):
    """Fails if an engine's route to the mesh that holds no stage loads, or its refusal names another
    key than the route's: each stage is its own, and no route places the mesh inside another
    (definitions.md § 4: "A route has at least one stage. A route that is empty is refused when it
    loads, at its key")."""
    kit.rewrite(definitions / "engines" / "elmer" / "engine.toml",
                'stages = [{ kind = "mesh", tool = "gmsh" }, { kind = "convert", tool = "elmergrid" }]',
                "stages = []")
    with pytest.raises(catalogue.CatalogueError) as caught:
        catalogue.engines(kit.ctx())
    assert [p.where for e in caught.value.errors for p in e.problems] == ["route.mesh.geometry.stages"]


# ------------------------------------------------------------------ femkit's renderer and its check

def test_a_solves_record_keeps_every_key_of_the_case_whatever_the_person_named_it():
    """Fails if a solve's record leaves out a key of a table the case names — a body the person named
    `origin` or `schema` — beside the sentence femkit writes beside each value and the form's schema,
    which it leaves out: that body's material would then be no part of the record, and a change to
    it would make no solve anew, its old run used (workflow.md § 4: "its documents … with its whole
    content"; "no sentence of femkit's, and no … schema version of femkit's")."""
    h = _handed()
    for name in ("origin", "schema"):
        held = form.recorded(dataclasses.replace(h, materials={**h.materials, name: h.materials["domain"]}))
        assert held["materials"][name] == held["materials"]["domain"], name
    held = form.recorded(h)
    assert "schema" not in held and set(held["materials"]["domain"]["relative_permittivity"]) == {
        "handle", "value", "unit"}


def _handed() -> form.Handed:
    def v(handle, value):
        return form.Value(handle=handle, value=value, unit="1", origin=f"the test's {handle}")
    filled = solving.tables(catalogue.engine(kit.ctx(), "elmer"), "electrostatics", catalogue.artifacts(kit.ctx()))
    return form.Handed(
        formulation="electrostatics", unknown="potential", step_name="potential", physics_name="electrostatics",
        step=v("step", "stationary"), dimension=2,
        meaning=v("meaning", "per unit depth"), scaling=v("scaling", 1.0), mesh=v("mesh", "mesh"),
        groups=(form.Group("domain", 2, v("group:domain", "domain"), True),
                form.Group("left", 1, v("group:left", "left"), True)),
        materials={"domain": {"relative_permittivity": v("material:domain:relative_permittivity", 1.0)}},
        conditions=(form.Condition("left", "potential", {"value": v("condition:left:value", 0.0)}),),
        sources=(), numerics={"element.family": v("numerics:element.family", "lagrange"),
                              "element.degree": v("numerics:element.degree", 1),
                              "solver.kind": v("numerics:solver.kind", "direct")},
        constants={"vacuum_permittivity": v("constant:vacuum_permittivity", 8.8541878188e-12)},
        statements={}, **{**filled, "defaults": {name: v(f"default:{name}", d.value)
                                                 for name, d in filled["defaults"].items()}})


def _elmer():
    d = catalogue.engine(kit.ctx(), "elmer")
    return d, d.parser_module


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


# ------------------------------------------------------------------ NGSolve's tables

def _ngsolve(fixture: str = "handed.json"):
    """NGSolve's definition and parser, what its write fixture hands it, and the form it writes."""
    d = _definition("ngsolve")
    p = d.parser_module
    held = json.loads((Path(p.__file__).parent / "fixtures" / fixture).read_text(encoding="utf-8"))
    h = kit.handed(held, **solving.tables(d, held["formulation"], catalogue.artifacts(kit.ctx())))
    return d, p, h, p.write(h)


def test_ngsolves_rendered_tables_parse_and_hold_each_value_where_its_parameters_row_names_it():
    """Fails if NGSolve's tables, rendered by femkit's renderer from its parser's form, do not parse
    as TOML; if a parameters row's value is not held under its key in the section its row names, as
    the tables spell it — the key femkit's library reports it used by; or if a group's origin is not
    written directly above the heading that names the group (models.md § 9.1: "Each parameters row
    names its value by its section and its key"; "each value's origin written as a comment directly
    above it")."""
    d, _, h, f = _ngsolve()
    rendered = solving.render(f, h)
    solving.check(h, f, rendered, d)
    text = rendered["tables.toml"].text
    held: set[tuple[str, str, str]] = set()

    def leaves(table: dict, names: tuple = ()) -> None:
        for key, value in table.items():
            if isinstance(value, dict):
                leaves(value, (*names, key))
            else:
                held.add((".".join(tables.named(n) for n in names), key, tables.spell(value)))
    leaves(tomllib.loads(text))
    rows = {(r.section, r.keyword, r.asked) for r in f.parameters}
    assert rows and rows <= held, rows - held
    lines = text.splitlines()
    for g in h.groups:
        headings = [i for i, line in enumerate(lines) if line.startswith("[") and line.endswith(f".{g.name}]")]
        assert headings, g.name
        assert all(lines[i - 1] == f"# from {g.value.origin}" for i in headings), g.name


# ------------------------------------------------------------------ the stage programs, as a job runs them

def _run(program: str, *args: str, cwd: Path, env: dict | None = None) -> subprocess.CompletedProcess:
    """The stage program ``program`` run in ``cwd`` as a stage's job holds it — started from femkit's
    zip, with every module its chain reaches and those every such program has (`kit.staged`)."""
    return subprocess.run([sys.executable, *kit.staged(f"stages/{program}", cwd), *args], cwd=cwd, capture_output=True,
                          text=True, env={**os.environ, **(env or {})})


def _write(path: Path, kind: str, **fields) -> str:
    path.write_text(json.dumps(documents.make(kind, **fields)), encoding="utf-8")
    return path.name


def _reason(work: Path) -> dict:
    """The reason a stage's check wrote into its run's `checked.json`, as a sentence's data, each
    value by its name (core.md § 12)."""
    return json.loads((work / "checked.json").read_text(encoding="utf-8"))["reason"]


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
    assert done.returncode == 1 and _reason(tmp_path)["values"]["group"] == [{"text": "right", "apart": True}]
    _write(tmp_path / "report.json", "report", groups={**_report({"left": 1}), "right": {"regions": [2], "elements": 0}})
    done = _run("check_report.py", *args, cwd=tmp_path, env={documents.COMMAND_STATUS: "0"})
    assert done.returncode == 1 and _reason(tmp_path)["values"]["group"] == [{"text": "right", "apart": True}]
    _write(tmp_path / "report.json", "report", groups=_report({"left": 1, "right": 1}))
    assert _run("check_report.py", *args, cwd=tmp_path, env={documents.COMMAND_STATUS: "0"}).returncode == 0
    assert set(json.loads((tmp_path / "outputs.json").read_text())["files"]) == {"mesh/mesh.names", "report.json"}
    assert _run("check_report.py", *args, cwd=tmp_path, env={documents.COMMAND_STATUS: "1"}).returncode == 1


def test_the_observe_program_hands_each_group_its_regions_and_its_dimension(tmp_path):
    """Fails if femkit's observe program does not hand the person's functions each group with its
    regions from the engine's mesh report and its dimension from the `groups.json` of the geometry
    that mesh was made from (models.md § 5.2: `case.groups.<name>`; geometry.md § 7)."""
    kit.staged("person/observing.py", tmp_path)
    _write(tmp_path / "shared.json", documents.SHARED, shares=[])
    _write(tmp_path / "report.json", "report", groups=_report({"domain": 2, "left": 1}))
    piece = {"dimension": 1, "tag": 1, "centre": [0.0, 0.5, 0.0], "measure": 1.0}
    _write(tmp_path / "groups.json", "groups", dimension=2, unpromised=[], groups={
        "domain": {"dimension": 2, "pieces": [piece | {"dimension": 2}]}, "left": {"dimension": 1, "pieces": [piece]}})
    told = subprocess.run([sys.executable, "-c", "import json, observing\n"
                           "case = observing.case_of({'solve': 'solve', 'attributes': {'study': 's', 'engine': 'elmer'}}, "
                           "'shared.json', {'report': 'report.json', 'groups': 'groups.json'}, "
                           "{'name': None, 'defs': {}})\n"
                           "print(json.dumps({n: [g.regions, g.dimension] for n, g in vars(case.groups).items()}))"],
                          cwd=tmp_path, capture_output=True, text=True,
                          env={**os.environ, **kit.importable("person/observing.py", tmp_path)})
    assert told.returncode == 0 and json.loads(told.stdout) == {"domain": [[1], 2], "left": [[2], 1]}, told.stderr


def test_the_observe_program_hands_a_standard_form_by_its_name_whose_name_holds_a_slash(tmp_path):
    """Fails if femkit's observe program, started as a run starts it and handed a standard form by its
    role, `forms.form/nodes` — a form's name holds a `/` — does not hand the person's function
    `case.forms["form/nodes"]` at a case with no loop, but takes the form's name for a set's
    (models.md § 5.2: `case.forms["<form>"]`; jobs.md § 5.6: a file below a set's folder is that
    set's alone). The function says the forms it was handed by refusing, so no value is written."""
    work = tmp_path / "observe"
    work.mkdir()
    started = kit.staged("person/observing.py", work)
    (work / "nodes.nc").write_bytes(b"")
    (work / "observe.py").write_text('def seen(case):\n    raise ValueError(" ".join(sorted(case.forms)) or "none")\n')
    _write(work / "shared.json", documents.SHARED, shares=[])
    _write(work / "observe.json", "observe", observables={"seen": {
        "function": "seen", "type": "float", "units": "V", "declared_unit": "V", "long_name": "seen", "dims": {},
        "line": None}}, sets=[{"name": None, "defs": {}}], loop=[], solve="solve/x",
        script="observe.py", attributes={"schema": 2, "study": "s", "point": "", "engine": "elmer", "part": "observables:p"})
    ran = subprocess.run([sys.executable, *started, "observe.json", "values.nc", "returned.json", "shared.json",
                          "forms.form/nodes=nodes.nc"], cwd=work, capture_output=True, text=True, timeout=60)
    assert ran.returncode == 0, ran.stderr
    (refused,) = documents.read(str(work / "returned.json"), "returned")["refused"]     # it says the forms it was handed
    assert refused["why"]["values"]["said"][0]["text"] == "ValueError: form/nodes"


def test_the_generic_check_fails_a_run_whose_program_refused_a_value(tmp_path):
    """Fails if the generic check of declared outputs passes a run whose program's `returned` holds a
    refusal, naming it (workflow.md § 2.1)."""
    (tmp_path / "nodes.nc").write_bytes(b"x")
    returned = _write(tmp_path / "returned.json", "returned", refused=[{"what": "potential_middle",
                                                                       "why": say("returned None").data()}])
    done = _run("check_outputs.py", returned, "checked.json", "outputs.json", "nodes.nc", cwd=tmp_path,
                env={documents.COMMAND_STATUS: "0"})
    assert done.returncode == 1 and _reason(tmp_path)["values"]["what"] == [{"text": "potential_middle", "apart": True}]
    returned = _write(tmp_path / "returned.json", "returned", refused=[])
    assert _run("check_outputs.py", returned, "checked.json", "outputs.json", "nodes.nc", cwd=tmp_path,
                env={documents.COMMAND_STATUS: "0"}).returncode == 0


# ------------------------------------------------------------------ an engine's folder, loaded and checked (translation.md § 8)

def _refused(definitions: Path, load=catalogue.engines) -> dict[str, set[str]]:
    """The catalogue's refusal of what ``load`` loads under the test's own copy of the definitions,
    ``definitions``: each file by its path from them, with the key paths at fault."""
    with pytest.raises(catalogue.CatalogueError) as caught:
        load(kit.ctx())
    return {Path(e.file).relative_to(definitions).as_posix(): {where for where, _ in e.problems}
            for e in caught.value.errors}


ELMER_MAP, NGSOLVE_MAP = "engines/elmer/formulations/electrostatics.toml", "engines/ngsolve/formulations/electrostatics.toml"


def test_a_map_no_environment_uses_is_refused_when_it_loads(definitions):
    """Fails if an engine's folder loads that the run layer's table gives no environment — an engine
    whose map nothing would run — or its refusal names another file than its `engine.toml`
    (translation.md § 8: "the run layer's table gives the engine an environment: a map no environment
    uses is refused"; § 3: "An engine the table gives no environment is a map no environment uses, and
    it is refused when it loads")."""
    shutil.copytree(definitions / "engines" / "ngsolve", definitions / "engines" / "spare")
    assert _refused(definitions) == {"engines/spare/engine.toml": {""}}
    (error,) = _errors(definitions)
    assert kit.apart(error.problems[0].reason, "engine") == ["spare"]


def _errors(definitions: Path) -> list:
    with pytest.raises(catalogue.CatalogueError) as caught:
        catalogue.engines(kit.ctx())
    return caught.value.errors


FLOATING = '''
[conditions.floating]
description = "the face is held at a potential it floats to"
section = "3-conditions-on-a-face"
levels = ["boundary", "two_below"]
defines = { quantity = "phi", normal = "none", sign = 1 }
parameters.value = { unit = "V", description = "the potential the face floats at" }
'''


def test_a_key_added_as_data_alone_is_asked_its_complete_rows_by_the_load_check(definitions):
    """Fails if a condition kind added to a formulation as data alone loads while an engine solving
    the formulation has no row of it at a level it stands on that the engine's route keeps — so a key
    femkit asks for would reach no engine's input — or is asked a row at a level it does not stand
    on; if, its rows added as data alone, it does not reach the writer of each engine's input; if a
    row at a level its kind does not stand on loads; or if a property's `body` row loads stating no
    placeholder: the load check names each missing or wrong row by its file, its map key and its level
    (translation.md § 4: "No module writes a key's name, so a new key is data alone"; § 8: "a key
    that stands on a group, at each level it may stand on that some route of the engine keeps, and at
    no other level"; "every property's `body` row states its `unspecified`"; § 11: "The load check
    then asks for a row in every engine that solves its formulation, at each of those levels the
    engine's routes keep")."""
    formulation = definitions / "formulations" / "electrostatics.toml"
    formulation.write_text(formulation.read_text(encoding="utf-8") + FLOATING, encoding="utf-8")
    # Elmer's routes keep a body and a boundary; NGSolve's, in 3-D, every level (geometry.md § 8); the
    # kind stands on a boundary and two below.
    levels = {ELMER_MAP: ("boundary",), NGSOLVE_MAP: ("boundary", "two_below")}
    assert _refused(definitions) == {file: {f"conditions.floating.value.{level}" for level in held}
                                     for file, held in levels.items()}
    for file, section in ((ELMER_MAP, "boundary_condition"), (NGSOLVE_MAP, "fixed")):
        keyword = "Potential" if file == ELMER_MAP else "value"
        below = "".join(f'{level} = {{ outcome = "unsupported", why = "on a face alone" }}\n'
                        for level in levels[file] if level != "boundary")
        with open(definitions / file, "a", encoding="utf-8") as f:
            f.write(f'\n[conditions.floating.value]\nboundary = {{ outcome = "exact", section = "{section}", '
                    f'keyword = "{keyword}", sign = 1, unit = "V" }}\n{below}')
    for engine in ("elmer", "ngsolve"):
        e = catalogue.engine(kit.ctx(), engine)
        row = solving.tables(e, "electrostatics", catalogue.artifacts(kit.ctx()))["translation"]["floating"]["boundary"]
        assert (row["value"].section, row["value"].keyword, row["value"].unit) == (
            "boundary_condition" if engine == "elmer" else "fixed", "Potential" if engine == "elmer" else "value", "V")
    with open(definitions / ELMER_MAP, "a", encoding="utf-8") as f:
        f.write('body = { outcome = "exact", section = "body_force", keyword = "Potential", sign = 1, unit = "V" }\n')
    ngsolve = (definitions / NGSOLVE_MAP).read_text(encoding="utf-8")
    start = ngsolve.index("unspecified = ", ngsolve.index("[properties.relative_permittivity.body]"))
    (definitions / NGSOLVE_MAP).write_text(ngsolve[:start] + ngsolve[ngsolve.index("\n", start) + 1:], encoding="utf-8")
    assert _refused(definitions) == {ELMER_MAP: {"conditions.floating.value.body"},
                                     NGSOLVE_MAP: {"properties.relative_permittivity.body.unspecified"}}


def test_a_when_names_a_key_and_a_choice_that_exist_on_every_row(definitions):
    """Fails if a `when` naming a key femkit does not declare, or a choice its key has not, loads on
    any row that may carry one — a map's row, a formulation's default, an engine's default — or is
    refused elsewhere than at its key, so a row could hold for a choice no case ever makes
    (translation.md § 8: "its `when`, on every row that has one, names a key and a choice that
    exist"; § 6.3: a fixed line and a default "may carry `when`")."""
    elmer = definitions / ELMER_MAP
    kit.rewrite(elmer, 'when = { "numerics.solver.kind" = "iterative" }\n',
                'when = { "numerics.solver.kind" = "iterativ" }\n')                     # the tolerance's row
    kit.rewrite(elmer, 'word = "MUMPS", when = { "numerics.solver.kind" = "direct" }',
                'word = "MUMPS", when = { "numerics.solver.knd" = "direct" }')        # a default
    kit.rewrite(elmer, 'unit = "1"\nchecked = "layered"\n',
                'unit = "1"\nchecked = "layered"\nwhen = { meaning = "flat" }\n')
    kit.rewrite(definitions / "engines" / "elmer" / "engine.toml", 'value = 6, why',
                'value = 6, when = { "steps.kind" = "transient" }, why')             # an engine's default
    assert _refused(definitions) == {
        ELMER_MAP: {'numerics.solver.tolerance.when."numerics.solver.kind"', 'defaults.direct_method.when."numerics.solver.knd"',
                    "properties.relative_permittivity.body.when.meaning"},
        "engines/elmer/engine.toml": {'defaults.output_level.when."steps.kind"'}}


@pytest.mark.parametrize("file, old, new, at", [
    (ELMER_MAP, 'boundary = { outcome = "left_out", note = "Elmer reads a material on a body alone" }',
     'boundary = { outcome = "result", note = "Elmer reads a material on a body alone" }',
     "properties.relative_permittivity.boundary.outcome"),
    ("meshers/netgen.toml", 'sizes = { outcome = "left_out"', 'sizes = { outcome = "unsupportd"', "recipe.sizes.outcome"),
], ids=["a map's row", "a mesher's row"])
def test_an_outcome_is_one_of_the_four_on_every_row(definitions, file, old, new, at):
    """Fails if a map's row or a mesher's row loads whose outcome is none of the four — a run's word,
    `result`, a misspelled one — or is refused elsewhere than at its key (translation.md § 4:
    "Outcomes are `exact`, `approximated`, `left_out` and `unsupported`. They are the one vocabulary
    of every row: an engine's map's and a mesher's. "Result" is kept for how a run ended"; § 3: "the
    outcomes are closed lists of the one schema model of a map")."""
    kit.rewrite(definitions / file, old, new)
    assert at in _refused(definitions, catalogue.load)[file]


def test_schema_check_holds_each_meshers_rows_and_each_maps_numerics_to_their_schemas(definitions):
    """Fails if `schema check` passes a mesher with a row for a setting the mesh recipe does not hold,
    or with a setting of it left without a row, or a map whose numerics name a choice the study's
    schema does not declare or leave one of its choices without a row — a setting dropped, or a
    choice no engine says what it does with (definitions.md § 2.3: "each mesher's rows against the
    mesh recipe's schema … they name no key the schema does not hold, and leave none without a row";
    translation.md § 8: "every key femkit declares … at every choice, has a row")."""
    kit.rewrite(definitions / "meshers" / "netgen.toml", 'growth = { outcome = "left_out"', 'grading = { outcome = "left_out"')
    kit.rewrite(definitions / ELMER_MAP, '"lagrange/*" = { outcome = "unsupported"',
                '"quadratic/*" = { outcome = "unsupported"')
    result = kit.run("schema.check")
    found = {(i.subject, kit.apart(i.sentence, "at")[0]) for i in result.issues}
    netgen, elmer = (str(definitions / f) for f in ("meshers/netgen.toml", ELMER_MAP))
    assert found == {(netgen, "recipe.grading"), (netgen, "recipe"), (elmer, 'numerics.element."quadratic/*"'),
                     (elmer, 'numerics.element."lagrange/*"')}, found


def test_no_key_a_formulation_declares_is_one_every_engine_solving_it_leaves_unwritten():
    """Fails if a key a formulation declares — a constant, a property, a condition's or a source's
    parameter, a meaning, a step kind — has no row that writes its line, at any level or choice, in
    any engine that solves the formulation: femkit would be asking you for something no engine uses
    (translation.md § 8, test 3: "A key that every engine solving its formulation leaves out fails a
    test")."""
    from femkit.definitions.engines import declared
    engines, keys = kit.shipped("engines"), kit.shipped("keys")
    formulations, properties = kit.shipped("formulations"), kit.shipped("properties")
    unread = []
    for name, f in formulations.items():
        rows = [row_ for e in engines.values() if name in e.maps for row_ in e.maps[name].rows()]
        for key in declared({t: k for t, k in keys.items() if k.declared == "formulation"}, f, properties):
            if not any(r.written for place, r in rows if f"{'.'.join(place)}.".startswith(f"{key}.")):
                unread.append((name, key))
    assert unread == []
