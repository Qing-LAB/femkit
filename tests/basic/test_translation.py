"""The translation, slice 1 (ADR 0027; workflow.md §§ 1, 2; models.md § 9.1; geometry.md §§ 5, 6, 8):
every parser held to the one API by its declared fixtures; femkit's renderer of a form and its
check, a miss femkit's defect; a converter's check, the one check of a report and of a shared piece;
the generic check of declared outputs. On copies of the templates, and on the stage programs run as a job runs
them."""

from __future__ import annotations

import dataclasses
import difflib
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
from femkit.programs import documents
from femkit.programs.engines import form, parsing
from femkit.programs.engines.program import tables
from femkit.models import inputs as solving
from tests import kit
from tests.kit import laplace, this_machine  # noqa: F401 -- fixtures


# ------------------------------------------------------------------ every parser, by the one API

def _parsers() -> list[tuple[str, object]]:
    """Each engine's parser, as its `engine.toml` names it and its one loader imports it, by the
    engine (models.md § 9.1; translation.md § 3)."""
    return sorted((engine, e.parser_module) for engine, e in kit.shipped("engines").items())


def _status_fixtures():
    return [(engine, f) for engine, p in _parsers() for f in p.FIXTURES if f.function == "status"]


def _write_fixtures(given: str = "lines"):
    return [(engine, f) for engine, p in _parsers() for f in p.FIXTURES if f.function == "write" and given in f.given]


def _definition(engine: str):
    """The engine ``engine``, as its one loader returns it (translation.md § 3)."""
    return kit.shipped("engines")[engine]


def _units() -> dict[str, str | None]:
    """Each key femkit declares, with the unit of its value, as the load check reads them (translation.md § 4)."""
    from femkit.definitions.engines import declared
    keys = {t: k for t, k in kit.shipped("keys").items() if k.declared == "formulation"}
    formulation = kit.shipped("formulations")["electrostatics"]
    return {name: k.unit for name, k in declared(keys, formulation, kit.shipped("properties")).items()}


def _square(kinds: dict[str, tuple[str, float | None]], bodies: dict[str, dict[str, float]], engine=None,
            meaning: str = "per unit depth", step: str = "stationary", element: tuple[str, int] = ("lagrange", 1),
            constants: dict[str, float] | None = None, solver: tuple[str, float | None] = ("direct", None),
            dimension: int = 2, levels: dict[str, str] | None = None, unit: str = "m") -> dict:
    """A case's lines on the unit square — each group with the condition kind and value ``kinds`` gives
    it, a face unless ``bodies`` names it or ``levels`` gives it another level, each body with its
    properties by their names in the property list, the square's meaning, its step's kind, its element,
    its solver and the formulation's constants — as an engine's parser's write fixture states them, for
    the match to give a write (`kit.lines`, `kit.matched`); in ``dimension`` dimensions, its frame's
    unit ``unit``."""
    units = _units()
    levels = {g: documents.BODY if g in bodies else documents.BOUNDARY for g in [*bodies, *kinds]} | (levels or {})
    st = {"step": "potential", "formulation": "electrostatics"}
    ph = {**st, "physics": "electrostatics"}

    def v(handle, value, unit=None):
        return {"handle": handle, "value": {"value": value, "unit": unit} if unit is not None else value,
                "said": f"the test's {handle}"}
    lines = [{"key": "steps.kind", "origin": "step", "choice": step, **st, "values": [v("step", step)]},
             {"key": "meaning", "origin": "meaning", "choice": meaning, **ph, "values": [v("meaning", meaning)]},
             {"key": "numerics.element", "origin": "element", "choice": f"{element[0]}/{element[1]}", **st,
              "values": [v("numerics:element.family", element[0]), v("numerics:element.degree", element[1])]},
             {"key": "numerics.solver.kind", "origin": "solver", "choice": solver[0], **st,
              "values": [v("numerics:solver.kind", solver[0])]}]
    if solver[1] is not None:
        lines.append({"key": "numerics.solver.tolerance", "origin": "tolerance", **st,
                      "values": [v("numerics:solver.tolerance", solver[1])]})
    lines += [{"key": f"constants.{name}", "origin": f"constant {name}", "formulation": "electrostatics",
               "convention": f"{name} = value (femkit)",
               "values": [v(f"constant:{name}", value, units.get(f"constants.{name}", "1"))]}
              for name, value in (constants or {"vacuum_permittivity": EPS0}).items()]
    lines += [{"key": f"properties.{p}", "origin": f"material of {b}", "group": b, "level": levels[b], **ph,
               "convention": f"{p} = value (femkit)", "values": [v(f"material:{b}:{p}", e, units[f"properties.{p}"])]}
              for b, held in bodies.items() for p, e in held.items()]
    for g, (kind, value) in kinds.items():
        group = {"group": g, "level": levels[g], **ph, "convention": f"{kind} (femkit)"}
        if value is None:
            lines.append({"key": f"conditions.{kind}", "origin": f"condition {g}", **group})
        else:
            key = f"conditions.{kind}.value" if f"conditions.{kind}.value" in units else f"sources.{kind}.value"
            handle = "condition" if key.startswith("conditions.") else "source"
            lines.append({"key": key, "origin": f"{handle} {g}", **group,
                          "values": [v(f"{handle}:{g}:value", value, units[key])]})
    groups = {g: dimension - {documents.BODY: 0, documents.BOUNDARY: 1, "two_below": 2, "three_below": 3}[level]
              for g, level in levels.items()}
    return {"schema": form.SCHEMA, "dimension": dimension, "unit": unit, "component": "component:square",
            "steps": [{"name": "potential", "physics": [{"name": "electrostatics", "formulation": "electrostatics",
                                                         "unknown": "potential"}]}],
            "groups": groups, "mesh": "mesh", "lines": lines}


#: The name each engine's run reads its mesh by, as its route gives it: Elmer's folder, Netgen's file.
MESHES = {"elmer": "mesh", "ngsolve": "mesh.vol"}


def _written(engine: str, held: dict) -> tuple[form.WriterInput, form.Form, dict]:
    """What the match gives the engine's write for the case's lines ``held``, its mesh read by the name
    its route gives it, the form it writes, and the text femkit renders of it, checked — prep's own
    calls (models.md § 9.1)."""
    d = _definition(engine)
    h = kit.matched(engine, held, mesh=MESHES[engine]).writer_input
    f = d.parser_module.write(h)
    rendered = solving.render(f, h)
    solving.check(h, f, rendered, d)
    return h, f, rendered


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
    of femkit's own values, and its maps' rows."""
    e = _definition(engine)
    rows = [(("femkit", *at), r) for at, r in e.declared.femkit.flat()]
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
    input held — a condition's, a body's property's, the meaning's, the step kind's, the element's,
    the solver kind's, femkit's own or a constant's — or names its group otherwise than its section
    alone for a kind with no parameter; or if what the run measured differs from the exact answer femkit's own convention gives — the
    formulation's `defines`, each relative permittivity as femkit states it — so a wrong sign or scale,
    in the formulation or in the engine's map, fails here and never in a run (translation.md § 8,
    test 4: "That run is held both to the line the grammar writes and to the exact answer femkit's
    convention gives. So a wrong sign fails a test, never a run of yours"; models.md § 6.1). The run
    on the layered capacitor's slab, its right layer a body held at 1 V and given its map's
    placeholder, holds a potential's row on a body: φ = min(2x, 1) at every node (models.md § 9.1);
    the square drawn in centimetres holds femkit's own scaling row: φ = x / (100 cm) at every node."""
    d, held = _definition(engine), _measured(engine)
    unknown = catalogue.formulations(kit.ctx())["electrostatics"].unknown
    defines = {k: s.defines for k, s in catalogue.formulations(kit.ctx())["electrostatics"].conditions.items()}
    sides = {"bottom": ("insulating", None), "top": ("insulating", None)}
    assert held["constants"]["vacuum_permittivity"]["value"] == EPS0      # the eps0 the charge runs were handed
    unspecified = dict(d.maps["electrostatics"].rows())[("properties", "relative_permittivity", "body")].unspecified

    def case(run: dict, **row) -> tuple[dict, str]:
        """The run's case's lines, with the choice of ``row`` where it names one, and the group its
        condition under test stands on."""
        if run["on"] == "layered":
            groups = {"left": ("potential", 0.0), "right": ("potential", 1.0), **sides, run["kind"]: (run["kind"], None)}
            return _square(groups, _bodies(held["layered_bodies"]), **row), "right"
        if run["on"] == "held":                   # its right layer held whole, given the placeholder alone
            bodies = {**_bodies(held["layered_bodies"]), "high": {"relative_permittivity": unspecified.value}}
            groups = {"left": ("potential", 0.0), "high": (run["kind"], run["value"]), "sides": ("insulating", None),
                      "middle": ("interface", None)}
            return _square(groups, bodies, **row), "high"
        right = (run["kind"], run["value"]) if run["on"] == "square" else ("potential", 1.0)
        unit = "cm" if run["on"] == "scaled" else "m"          # the square drawn in centimetres
        return _square({"left": ("potential", 0.0), "right": right, **sides}, _bodies(held["bodies"]), unit=unit,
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
        else:                                       # the cube, the square drawn in centimetres: phi = x at every
            assert run["deviation"] <= 1e-12, name  # node, x in metres, within round-off
    elements = {f"{f}/{k}": line for f, degrees in held["elements"].items() for k, line in degrees.items()}
    for place, row in _checked(engine):             # each checked row held to the line its run's input held
        run = held["runs"][row.checked]
        table, key = place[0], place[1:]
        if table in ("conditions",):
            kind = key[0]
            given, on = case(run)
            _, f, _ = _written(engine, given)
            if len(key) > 2:                       # a kind's parameter: the line the run held, on its group
                assert run["kind"] == kind and run["line"] in _on(f, on), (place, _on(f, on))
            else:                                  # a kind with no parameter: its section alone, naming its group
                group = "top" if kind in held["natural"] else kind
                assert _named(f, group) and _on(f, group) == [], (place, _on(f, group))
        elif table == "properties":
            bodies = held["layered_bodies"] if run["on"] == "layered" else held["bodies"]
            _, f, _ = _written(engine, case(run)[0])
            for body, props in bodies.items():
                assert props[key[0]]["line"] in _on(f, body), (place, body, _on(f, body))
        elif table == "femkit":                    # femkit's own value: the line the run's input held
            _, f, _ = _written(engine, case(run)[0])
            assert held["femkit"][key[0]] in {e.line for e in _entries(f)}, place
        elif key[:2] == ("solver", "kind"):        # the solver's kind: the line the run's input held for it
            _, f, _ = _written(engine, case(run, solver=(key[-1], None))[0])
            assert held["solvers"][key[-1]] in {e.line for e in _entries(f)}, place
        else:                                      # a word or a constant: the line the run's input held
            choice = {"meaning": ("meaning", key[-1]), "steps": ("step", key[-1]),
                      "numerics": ("element", tuple(key[-1].split("/")))}.get(table)
            row_ = {} if choice is None else {choice[0]: (choice[1][0], int(choice[1][1])) if table == "numerics"
                                              else choice[1]}
            _, f, _ = _written(engine, case(run, **row_)[0])
            line = {"meaning": lambda: held["meanings"][key[-1]], "steps": lambda: held["steps"][key[-1]],
                    "numerics": lambda: elements[key[-1]],
                    "constants": lambda: held["constants"][key[0]]["line"]}[table]()
            assert line in {e.line for e in _entries(f)}, place


@pytest.mark.parametrize("engine,fixture", _write_fixtures(),
                         ids=lambda v: v if isinstance(v, str) else v.given["lines"])
def test_every_parser_writes_the_entries_its_fixtures_say(engine, fixture):
    """Fails if a parser's `write`, handed what the match gives for the case its fixture states — the
    one case every parser's write fixture names, held once, its mesh by the name the engine's route
    gives it —
    beside it the engine's fixed lines and declared defaults — returns a form femkit's check refuses,
    or one whose sections lack an entry its fixture says they hold: for Elmer, `surface_charge`
    written with the charge it is handed and `normal_flux` negated, as measured 2026-11-29 — Elmer's
    `Surface Charge Density = s` holding n . D = -s (models.md § 9.1: "for `write`, a case's lines,
    which the match gives the write, and the entries its form must hold"; § 6.1)."""
    held = json.loads((Path(parsing.__file__).parent / "fixtures" / fixture.given["lines"]).read_text(encoding="utf-8"))
    _, f, _ = _written(engine, held)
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
    assert not failed or Sentence.of(verdict["reason"]["sentence"]) == Sentence.of(record["reason"])


@pytest.mark.parametrize("engine,section,keyword,run,used", [
    ("elmer", "Boundary Condition 2", "Potential", ("finished.log", None), "1.000E+00"),
    ("ngsolve", "steps.potential.electrostatics.fixed.right", "value", (None, "finished.jsonl"), "1.0")])
def test_the_solves_check_finds_each_value_the_engine_used_by_the_one_key_its_row_and_echo_join_by(
        engine, section, keyword, run, used, tmp_path):
    """Fails if the solve's check, handed the run's log and its messages as a run hands them — each
    absent where the run wrote none — finds a value the case asked not reported, where its row
    spells its section and keyword as the input does — Elmer's `Boundary Condition 2`, `Potential`,
    which its echo reports lower-cased; NGSolve's tables' heading and key, which femkit's library
    reports in the run's messages: each side spells the one key by `parsing.used`, which alone
    lower-cases (models.md § 9.1: "the one `used` key … holds for both engines")."""
    p = dict(_parsers())[engine]
    row = {"handle": "condition:right:value", "section": section, "keyword": keyword, "default": None, "asked": "1.0",
           "written": True}
    documents.write(str(tmp_path / "parameters.json"), "parameters", documents.make("parameters", rows=[row]))
    held = Path(p.__file__).parent / "fixtures"
    log, messages = (str(held / f) if f else str(tmp_path / absent) for f, absent in zip(run, ("run.log", "messages.jsonl")))
    files = [str(tmp_path / f) for f in ("parameters.json", "status.json", "checked.json", "outputs.json")]
    assert parsing.main(p, ["status", files[0], log, messages, *files[1:]]) == 0
    assert documents.read(files[1], "status")["used"].get(parsing.used(section, keyword)) == used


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
    """Fails if a solve's record leaves out what the case names — a body the person named `origin`
    or `schema` — beside the sentence femkit writes beside each value and the form's schema, which it
    leaves out: that body's material would then be no part of the record, and a change to it would
    make no solve anew, its old run used (workflow.md § 4: "its documents … with its whole content";
    "no sentence of femkit's, and no … schema version of femkit's")."""
    eps = {"relative_permittivity": 2.0}
    held = form.recorded(_writer_input(bodies={"domain": eps, "origin": eps, "schema": eps}))

    def of(group: str) -> list:
        return [(v["value"], v["unit"]) for line in held["lines"] if line.get("group") == group for v in line["values"]]
    for name in ("origin", "schema"):
        assert of(name) == of("domain") != [], name
    assert "schema" not in held and all(set(v) == {"handle", "value", "unit"} for line in held["lines"]
                                        for v in line["values"])


def _writer_input(bodies: dict | None = None, kinds: dict | None = None, levels: dict | None = None) -> form.WriterInput:
    """What the match gives Elmer's write for the unit square: its body `domain`, 0 V on `left`."""
    return kit.matched("elmer", _square(kinds or {"left": ("potential", 0.0)},
                                        bodies or {"domain": {"relative_permittivity": 1.0}}, levels=levels)).writer_input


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
    h = _writer_input()
    f = p.write(h)
    rendered = solving.render(f, h)
    solving.check(h, f, rendered, d)
    lines = rendered["case.sif"].text.splitlines()
    origins = {v.handle: v.origin for v in h.values()}
    at = next(i for i, line in enumerate(lines) if line.strip() == "Potential = 0.0")
    assert lines[at - 1].strip() == f"! from {origins['condition:left:value']}"
    at = next(i for i, line in enumerate(lines) if line.strip() == 'Element = "n:1"')   # one line spelling two values
    assert lines[at - 1].strip() == ("! from the test's numerics:element.family; from the test's "
                                     "numerics:element.degree"), lines[at - 1]


def test_a_renderer_dropping_a_line_is_femkits_defect():
    """Fails if a rendered text missing a line femkit's list holds passes the check (models.md
    § 9.1: "a renderer's bug leaves no trace in what it failed to write, so only two sources
    compared see a line dropped"; § 13: defect, exit 1)."""
    d, p = _elmer()
    h = _writer_input()
    f = p.write(h)
    rendered = solving.render(f, h)
    good = rendered["case.sif"]
    dropped = solving.Rendered(text=good.text.replace("  Potential = 0.0\n", ""), lines=good.lines)
    with pytest.raises(solving.Defect):
        solving.check(h, f, {"case.sif": dropped}, d)


def test_a_writer_leaving_a_value_unspelled_or_stating_an_output_file_is_femkits_defect():
    """Fails if the check passes a form that spells no entry of a handed value it names, or one
    whose `left_out` line has no note where the line would stand — Elmer's material on a face — or
    one stating an entry the engine's definition says no input states — Elmer's `Output File`
    (models.md § 9.1: "Each parameter it handed … is spelled by an entry, or is a `left_out` line
    whose note stands where the line would. None is dropped silently"; "Every Elmer input sets
    `Results Directory "results"`, and sets no `Output File`")."""
    d, p = _elmer()
    h = _writer_input(bodies={"domain": {"relative_permittivity": 1.0}, "left": {"relative_permittivity": 2.0}},
                kinds={"left": ("potential", 0.0)}, levels={"left": documents.BOUNDARY})
    f = p.write(h)
    solving.check(h, f, solving.render(f, h), d)
    unnoted = dataclasses.replace(f, files={"case.sif": dataclasses.replace(f.files["case.sif"], members=tuple(
        dataclasses.replace(m, entries=tuple(e for e in m.entries if e.note is None))
        if isinstance(m, form.Section) else m for m in f.files["case.sif"].members))})
    with pytest.raises(solving.Defect):
        solving.check(h, unnoted, solving.render(unnoted, h), d)
    unspelled = dataclasses.replace(f, files={"case.sif": dataclasses.replace(f.files["case.sif"], members=tuple(
        dataclasses.replace(m, entries=tuple(e for e in m.entries if "condition:left:value" not in e.handles))
        if isinstance(m, form.Section) else m for m in f.files["case.sif"].members))})
    with pytest.raises(solving.Defect):
        solving.check(h, unspelled, solving.render(unspelled, h), d)
    header = f.files["case.sif"].members[0]
    stated = dataclasses.replace(f, files={"case.sif": dataclasses.replace(f.files["case.sif"], members=(
        dataclasses.replace(header, entries=(*header.entries, form.Entry('Output File = "case.result"'))),
        *f.files["case.sif"].members[1:]))})
    with pytest.raises(solving.Defect):
        solving.check(h, stated, solving.render(stated, h), d)


def test_a_form_leaving_out_a_file_its_engine_declares_a_solve_writes_is_femkits_defect():
    """Fails if the check passes a form whose `writes` leaves out an artifact type the engine's
    definition declares a solve of its formulation writes: the graph wires a solve's outputs from
    that declaration, with no input written, so a form saying less would hand the solve's check a
    file it never wrote (models.md § 9.1: "the files the form says the solve writes to those it
    declares a solve of the formulation writes, each of them and none other"; workflow.md § 2.1)."""
    d, p = _elmer()
    h = _writer_input()
    silent = dataclasses.replace(p.write(h), writes=())
    with pytest.raises(solving.Defect):
        solving.check(h, silent, solving.render(silent, h), d)


# ------------------------------------------------------------------ NGSolve's tables

def _ngsolve(fixture: str = "lines.json"):
    """NGSolve's definition and parser, what the match gives its write for the case every parser's write
    fixture names, its mesh by the name its route gives it, and the form it writes."""
    d = _definition("ngsolve")
    p = d.parser_module
    held = json.loads((Path(parsing.__file__).parent / "fixtures" / fixture).read_text(encoding="utf-8"))
    h = kit.matched("ngsolve", held, mesh=MESHES["ngsolve"]).writer_input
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
    return subprocess.run([sys.executable, *kit.staged(f"programs/stages/{program}", cwd), *args], cwd=cwd,
                          capture_output=True, text=True, env={**os.environ, **(env or {})})


def _write(path: Path, kind: str, **fields) -> str:
    path.write_text(json.dumps(documents.make(kind, **fields)), encoding="utf-8")
    return path.name


def _reason(work: Path) -> dict:
    """The reason a stage's check wrote into its run's `checked.json`: its code, and its sentence's
    data, each value by its name (jobs.md § 5.1; core.md § 12)."""
    return json.loads((work / "checked.json").read_text(encoding="utf-8"))["reason"]


def _report(groups: dict) -> dict:
    return {g: {"regions": [i + 1], "elements": 4} for i, g in enumerate(groups)}


def _converter_check(tool: str, work: Path, status: str = "0", **named: str) -> subprocess.CompletedProcess:
    """The converter ``tool``'s check run in ``work`` by the line its declaration gives
    (`catalogue.converters`; geometry.md § 8): `{python}` the control python, `{zip}` femkit's zip as
    a stage's job holds it (`kit.staged`), each other placeholder the file ``named`` names for it, its
    command's exit status ``status``."""
    line = catalogue.converters(kit.ctx())[tool].check
    (program,) = [w for w in line if not w.startswith("{")]
    zip_, _ = kit.staged(program, work)
    words = [sys.executable if w == "{python}" else zip_ if w == "{zip}" else named[w.strip("{}?")]
             if w.startswith("{") else w for w in line]
    return subprocess.run(words, cwd=work, capture_output=True, text=True,
                          env={**os.environ, documents.COMMAND_STATUS: status})


def _handed_document(tool: str, groups: dict, dimension: int = 2) -> dict:
    """The `handed` document a conversion by ``tool`` is given (geometry.md §§ 7.1, 8): ``groups``,
    and the levels its declaration keeps a shared piece at, `keeps_shared`."""
    kept = catalogue.converters(kit.ctx())[tool].kept_shared(dimension)
    return documents.make("handed", dimension=dimension, groups=groups, keeps_shared=kept, tool=tool)


#: The Laplace square with `bottom_a`, an edge of the bottom side `sides` holds too, as its check writes
#: it: one piece two groups share, each group by its pieces.
SQUARE = {name: g["pieces"] for name, g in kit.square_built(bottom_a=True)["groups"].items()}


def test_a_report_missing_a_handed_group_fails_the_conversion(tmp_path):
    """Fails if a converter's check passes a report that leaves out a handed group or holds no
    element of it, or passes one whose command did not exit 0 (geometry.md § 5: "Every handed group
    must be in the report, with at least one region and one element there")."""
    (tmp_path / "mesh").mkdir()
    (tmp_path / "mesh" / "mesh.names").write_text("$ left = 1\n")
    (tmp_path / "handed.json").write_text(json.dumps(_handed_document("elmergrid", {"left": 1, "right": 1})))
    _write(tmp_path / "groups.json", "groups", dimension=2, unpromised=[],
           groups={g: {"dimension": 1, "pieces": SQUARE[g]} for g in ("left", "right")})
    _write(tmp_path / "report.json", "report", groups=_report({"left": 1}))
    named = dict(handed="handed.json", report="report.json", groups="groups.json", checked="checked.json",
                 outputs="outputs.json", mesh="mesh")
    done = _converter_check("elmergrid", tmp_path, **named)
    assert done.returncode == 1
    assert _reason(tmp_path)["sentence"]["values"]["group"] == [{"text": "right", "apart": True}]
    _write(tmp_path / "report.json", "report", groups={**_report({"left": 1}), "right": {"regions": [2], "elements": 0}})
    done = _converter_check("elmergrid", tmp_path, **named)
    assert done.returncode == 1
    assert _reason(tmp_path)["sentence"]["values"]["group"] == [{"text": "right", "apart": True}]
    _write(tmp_path / "report.json", "report", groups=_report({"left": 1, "right": 1}))
    assert _converter_check("elmergrid", tmp_path, **named).returncode == 0
    assert set(json.loads((tmp_path / "outputs.json").read_text())["files"]) == {"mesh/mesh.names", "report.json"}
    assert _converter_check("elmergrid", tmp_path, "1", **named).returncode == 1


#: B1's cases (geometry.md § 7.1, item 3): the converter; the built geometry's groups; the groups the
#: report holds, every handed one unless named; and what its check gives — passed, or the code, both
#: groups, the shared piece as a message calls it by its level, and the converter.
HALVES = {"all": [kit.piece(2, 1, (0.25, 0.5), 0.5, [1, 2, 3, 4]), kit.piece(2, 2, (0.75, 0.5), 0.5, [2, 5, 6, 7])],
          "left_half": [kit.piece(2, 1, (0.25, 0.5), 0.5, [1, 2, 3, 4])],
          "right_half": [kit.piece(2, 2, (0.75, 0.5), 0.5, [2, 5, 6, 7])]}
CORNERS = {**SQUARE, "corner_a": [kit.piece(0, 1, (0.0, 0.0), 0.0)], "corner_b": [kit.piece(0, 1, (0.0, 0.0), 0.0)]}
SHARED_CASES = {
    "readgmsh-shared": ("readgmsh", SQUARE, None, ("shared-not-kept", {"bottom_a", "sides"}, "a face")),
    "readgmsh-shared-and-lost": ("readgmsh", SQUARE, "bottom_a",
                                 ("shared-not-kept", {"bottom_a", "sides"}, "a face")),
    "elmergrid-keeps-a-shared-boundary": ("elmergrid", SQUARE, None, None),
    "elmergrid-shared-body": ("elmergrid", HALVES, None, ("shared-not-kept", {"all", "left_half", "right_half"},
                                                          "a body")),
    "elmergrid-points-not-kept": ("elmergrid", CORNERS, None, None),
}


@pytest.mark.parametrize("case", list(SHARED_CASES))
def test_a_converters_check_fails_two_groups_it_keeps_sharing_a_piece_it_does_not_keep(case, tmp_path):
    """Fails if a converter's check, run as its declaration gives it, passes a mesh in which two groups
    it keeps share a piece at a level its `keeps_shared` leaves out, or fails one it keeps, rather than
    failing `shared-not-kept` naming both groups, the level and the tool (geometry.md § 7.1, item 3:
    "Where two groups it keeps share a piece, at a level its `keeps_shared` leaves out, the check
    fails, `shared-not-kept`, naming both groups, the piece's level and the tool"; "A group that the
    one rule fails too … is named once, by this")."""
    tool, groups, lost, gives = SHARED_CASES[case]
    converter = catalogue.converters(kit.ctx())[tool]
    keeps = converter.keeps["2"]
    handed = {g: pieces[0]["dimension"] for g, pieces in groups.items()
              if documents.placed(pieces[0]["dimension"], 2) in keeps}
    (tmp_path / "handed.json").write_text(json.dumps(_handed_document(tool, handed)))
    (tmp_path / "groups.json").write_text(json.dumps(kit.built(groups)))
    _write(tmp_path / "report.json", "report", groups=_report({g: d for g, d in handed.items() if g != lost}))
    named = dict(handed="handed.json", report="report.json", groups="groups.json", checked="checked.json",
                 outputs="outputs.json", given="mesh.msh", mesh="mesh")
    (tmp_path / "mesh").mkdir()
    (tmp_path / "mesh" / "mesh.names").write_text("$ left = 1\n")
    done = _converter_check(tool, tmp_path, **named)
    verdict = documents.read(str(tmp_path / "checked.json"), documents.CHECKED)
    if gives is None:
        assert done.returncode == 0 and verdict["passed"], done.stderr
        assert (tmp_path / "outputs.json").is_file()
        return
    code, both, piece = gives
    from femkit.core.sentence import Sentence
    said = Sentence.of(verdict["reason"]["sentence"])
    assert done.returncode == 1 and not verdict["passed"] and verdict["reason"]["code"] == code
    assert not (tmp_path / "outputs.json").exists()
    if len(both) == 2:                       # one pair: its values by their names, each group named once
        assert set(kit.apart(said, "first", "second")) == both and kit.apart(said, "piece") == [piece]
        assert kit.apart(said, "tool") == [tool] and kit.apart(said, "group") == []
    else:                                    # a pair for each half: every value said
        assert set(kit.apart(said)) == {*both, piece, tool}


# ------------------------------------------------------------------ the solve's groups check (geometry.md § 7.1, item 4)

#: The layered capacitor's slab, as its geometry's check writes it (geometry.md § 7): its two layers,
#: each with its faces — `low` x < 0.5, `high` beyond — its sides, the interface and the four edges of
#: its top and bottom.
SLAB_EDGES = {1: (0.25, 0.0), 2: (0.75, 0.0), 3: (1.0, 0.5), 4: (0.75, 1.0), 5: (0.25, 1.0), 6: (0.0, 0.5),
              7: (0.5, 0.5)}
SLAB = {"low": [kit.piece(2, 1, (0.25, 0.5), 0.5, [1, 5, 6, 7])], "high": [kit.piece(2, 2, (0.75, 0.5), 0.5, [2, 3, 4, 7])],
        "left": [kit.piece(1, 6, SLAB_EDGES[6])], "right": [kit.piece(1, 3, SLAB_EDGES[3])],
        "middle": [kit.piece(1, 7, SLAB_EDGES[7])], "sides": [kit.piece(1, t, SLAB_EDGES[t]) for t in (1, 2, 4, 5)]}
#: The slab with the body group `all` over both layers.
SLAB_ALL = {**SLAB, "all": [*SLAB["low"], *SLAB["high"]]}
PHYSICS, COMPONENT, STUDY = "physics/electrostatics.toml", "components/{}/component.toml", "studies/potential_distribution.toml"


def _appended(path: Path, text: str) -> None:
    """A part's file with ``text`` added at its end, as its person adds a table."""
    path.write_text(path.read_text(encoding="utf-8") + text, encoding="utf-8")


def _held(project: Path, group: str, volts: int = 1) -> None:
    """The physics holding ``group`` at ``volts``, a condition that fixes the unknown."""
    _appended(project / PHYSICS, f'\n[conditions.{group}]\nkind = "potential"\nvalue = {{value = {volts}, unit = "V"}}\n')


def _promised(project: Path, component: str, group: str, dimension: int, material: str | None = None) -> None:
    """The component promising ``group`` at ``dimension``, filled with ``material`` where one is named."""
    file = project / COMPONENT.format(component)
    kit.rewrite(file, "sides = 1\n", f"sides = 1\n{group} = {dimension}\n")
    if material is not None:
        _appended(file, f'\n[assign.{group}]\nmaterial = "{material}"\n')


def _unassigned(project: Path, component: str, group: str) -> None:
    """The component assigning no material to ``group``: its `[assign.<group>]` table taken out."""
    file = project / COMPONENT.format(component)
    text = file.read_text()
    start = text.index(f"[assign.{group}]")
    end = text.find("\n[assign.", start + 1)
    file.write_text(text[:start] + (text[end + 1:] if end >= 0 else ""))


def _bottom_a(volts: int):
    """The Laplace square with `bottom_a`, an edge of its bottom, held at ``volts``, inside `sides` held at
    1 V."""
    def edit(project: Path) -> dict:
        _promised(project, "square", "bottom_a", 1)
        kit.rewrite(project / PHYSICS, 'kind = "insulating"\n', 'kind = "potential"\nvalue = {value = 1, unit = "V"}\n')
        _held(project, "bottom_a", volts)
        return SQUARE
    return edit


def _high_held_bias_looped(project: Path) -> dict:
    """The slab's `high` held at 1 V, `right` at the bias, looped over 1 V and 2 V."""
    _held(project, "high")
    _appended(project / STUDY, '\n[axes."project:definitions.bias"]\nvalues = [1, 2]\nunit = "V"\n')
    return SLAB


def _all_filled(material: str, high_held: bool = False):
    """The slab's `all` over both layers filled with ``material``; `high` held at 1 V where asked."""
    def edit(project: Path) -> dict:
        _promised(project, "slab", "all", 2, material)
        if high_held:
            _held(project, "high")
        return SLAB_ALL
    return edit


def _groups_check(project: Path, edit, work: Path) -> dict:
    """``project`` changed by ``edit``, which returns its built geometry's `groups` document's groups,
    prepped for Elmer; then its solve's `before`, as its request names it, run on the control python as
    the solve's run runs it (jobs.md § 2, `before`), once for each set of its case's loop, each in a
    folder of its own below ``work``: `{zip}` femkit's zip as a job holds it, each file of the stage
    folder its words name — a set's own from `sets/<name>/`, as its run copies it in, the `on_groups`
    document as prep wrote it (jobs.md § 5.6) — and `{share:groups.json}` that typed `groups`
    document. Its verdict, `before.json`, as read, by each set's name; None for a case with no loop."""
    from femkit.jobs import runs
    built = edit(project)
    issues = kit.run("project.check", project=project.name).issues
    assert [i.code for i in issues if i.severity == "error"] == [] and "unassigned" not in {i.code for i in issues}
    assert kit.apply("study.prep", engine="elmer", project=project.name, study="potential_distribution").ok()
    folder = sorted((project / "runs" / "potential_distribution" / "local" / "solve").iterdir())[0]
    request = runs.request_of(kit.ctx(), folder)
    words, verdicts = request.before, {}
    for name in request.sets or [None]:
        here = work / (name or "run")
        here.mkdir(parents=True)
        for w in words:
            source = folder / "sets" / name / w if name is not None else folder / w
            if not source.is_file():
                source = folder / w
            if source.is_file():
                shutil.copy(source, here / w)
        (here / "groups.json").write_text(json.dumps(kit.built(built)))
        zip_, _ = kit.staged(words[words.index("{zip}") + 1], here)
        argv = [sys.executable if w == "{python}" else zip_ if w == "{zip}" else w[len("{share:"):-1]
                if w.startswith("{share:") else w for w in words]
        done = subprocess.run(argv, cwd=here, capture_output=True, text=True)
        verdicts[name] = documents.read(str(here / kit.files().name("before")), documents.BEFORE)
        assert (done.returncode == 0) is verdicts[name]["passed"], done.stderr
    return verdicts


#: B2's cases: the template, its change, and what the groups check gives — passed, or both groups,
#: what they set, each one's value with its unit, and the set.
TWO_VALUES = {
    "a face inside a face at another potential": ("laplace_square", _bottom_a(0),
                                                  ({"bottom_a": "0", "sides": "1"}, "potential", "V", None)),
    "a face inside a face at the same potential": ("laplace_square", _bottom_a(1), None),
    "a face of a held body at another potential at one set": ("layered_capacitor", _high_held_bias_looped,
                                                              ({"high": "1", "right": "2"}, "potential", "V",
                                                               "bias-2V")),
    "a body two materials fill at other values": ("layered_capacitor", _all_filled("dielectric_2"),
                                                  ({"all": "4", "low": "1"}, "relative_permittivity", "1", None)),
    "a body two materials fill at one value, the other held": ("layered_capacitor",
                                                               _all_filled("dielectric_1", high_held=True), None),
}


@pytest.mark.parametrize("case", list(TWO_VALUES))
def test_the_groups_check_stops_two_groups_giving_one_piece_two_values(case, tmp_path, this_machine):
    """Fails if the solve's groups check, run as the solve's `before` on what prep wrote, lets two groups
    give one piece two values rather than stopping `two-values` naming both groups, what they set, both
    values and the set, or stops where the values are equal or the piece is held (geometry.md § 7.1,
    item 4: "`two-values`, where two groups give one piece two values of one thing at a set … It names
    both groups, what they set, both values and the set. The same value on both stands"; "A piece some
    group holds reads no property, so no property is compared there"); or if a set it stops stops
    another, whose values hold (jobs.md § 5.6: "every set stands alone")."""
    from femkit.core.sentence import Sentence
    template, edit, gives = TWO_VALUES[case]
    project = kit.copy_template(tmp_path / "projects", template, "p")
    verdicts = _groups_check(project, edit, tmp_path / "work")
    if gives is None:
        assert all(v["passed"] and v["reason"] is None for v in verdicts.values())
        return
    values, what, unit, at = gives
    assert [n for n, v in verdicts.items() if not v["passed"]] == [at]
    held = verdicts[at]
    assert held["reason"]["code"] == "two-values"
    said = Sentence.of(held["reason"]["sentence"])
    first, second = sorted(values)
    assert (kit.apart(said, "first"), kit.apart(said, "second"), kit.apart(said, "what")) == ([first], [second], [what])
    assert [kit.number_read(v, unit) for v in kit.apart(said, "first_value", "second_value")] == \
        [kit.number_read(values[first]), kit.number_read(values[second])]
    assert kit.apart(said, "set") == ([at] if at else [])


#: B3's cases: the slab with `all` over both layers and no material of its own; what else changes; and
#: what the groups check gives — passed, or the body groups and the properties it names.
UNASSIGNED = {
    "a layer with no material, none holding it": (lambda p: _unassigned(p, "slab", "high"),
                                                   (["all", "high"], ["relative_permittivity"])),
    "both layers filled": (lambda p: None, None),
}


@pytest.mark.parametrize("case", list(UNASSIGNED))
def test_the_groups_check_stops_a_body_piece_no_group_fills_or_holds(case, tmp_path, this_machine):
    """Fails if the solve's groups check passes a body piece where the formulation reads a property that
    no group fills and none holds, rather than stopping `unassigned` naming its body groups and the
    property, or stops a body group whose every piece another group fills (geometry.md § 7.1, item 4:
    "`unassigned`, where a piece of a body group, in which the formulation reads a property, takes a
    material from no group and is held by none. It names the body groups and the properties. So a body
    group whose every piece another group fills needs no material of its own"; materials.md § 6)."""
    from femkit.core.sentence import Sentence
    change, gives = UNASSIGNED[case]
    project = kit.copy_template(tmp_path / "projects", "layered_capacitor", "p")

    def edit(p: Path) -> dict:
        _promised(p, "slab", "all", 2)
        change(p)
        return SLAB_ALL

    (held,) = _groups_check(project, edit, tmp_path / "work").values()
    assert list((project / "cases" / "potential_distribution").glob("*/case.json"))
    if gives is None:
        assert held["passed"] and held["reason"] is None
        return
    groups, properties = gives
    assert not held["passed"] and held["reason"]["code"] == "unassigned"
    said = Sentence.of(held["reason"]["sentence"])
    assert (kit.apart(said, "groups"), kit.apart(said, "properties")) == (groups, properties)


#: An observable's attributes in the one store, and its file's, as its attributes document hands them
#: (models.md § 3).
SEEN = {"units": "V", "declared_unit": "V", "long_name": "seen"}
FILE = {"schema": 3, "study": "s", "point": "", "engine": "elmer", "part": "observables:p"}


def test_the_observe_program_binds_defs_to_each_set_and_each_groups_regions_from_its_runs_report(tmp_path):
    """Fails if femkit's observe program, started from femkit's zip as a run starts it, does not bind
    `defs` to the set each call is at, or does not add each group's regions from the engine's mesh
    report its run took under `defs.engine.groups`, writing them into its run's values document
    (translation.md § 9: "femkit's program binds `defs` to each set's values before it calls a
    function"; "The run adds what only the run knows ... the run writes the values document its
    scripts read into its own run folder: prep's, with what the run adds"). The function says what it
    read by refusing, so no value is written."""
    work = tmp_path / "observe"
    work.mkdir()
    started = kit.staged("programs/runners/observing.py", work)
    (work / "observe.py").write_text("import project.definitions as defs\n\n\n"
                                     "def seen(case):\n"
                                     "    raise ValueError(f'{defs.bias} {defs.engine.groups.left.regions}')\n")
    _write(work / "shared.json", documents.SHARED, shares=[])
    _write(work / "report.json", "report", groups=_report({"domain": 1, "left": 2}))
    _write(work / "observe.json", "observe", observables={"seen": {
        "function": "seen", "type": "float", "unit": "V", "dims": {}, "line": None}},
        sets=[{"name": "one", "defs": {"bias": 1.0}}, {"name": "two", "defs": {"bias": 2.0}}],
        loop=[], solve="solve/x", attributes={"study": "s", "point": {}, "engine": "elmer", "part": "observables:p"})
    _write(work / "attributes.json", documents.ATTRIBUTES, file=FILE, variables={"seen": SEEN}, coordinates={})
    held = {"engine": {"groups": {"left": {"section": "Boundary Condition 1", "regions": None}}}}
    _write(work / "values.json", documents.DEFS, sets=[{"name": "one", "defs": {"bias": 1.0, **held}},
                                                      {"name": "two", "defs": {"bias": 2.0, **held}}])
    ran = subprocess.run([sys.executable, *started, "observe.py", "observe.json", "attributes.json", "values.json",
                          "values.nc", "returned.json", "shared.json", "report=report.json"], cwd=work,
                         capture_output=True, text=True, timeout=60)
    assert ran.returncode == 0, ran.stderr
    refused = documents.read(str(work / "returned.json"), "returned")["refused"]
    assert [r["why"]["values"]["said"][0]["text"] for r in refused] == ["ValueError: 1.0 [2]", "ValueError: 2.0 [2]"]
    written = documents.read(str(work / "values.json"), documents.DEFS)["sets"]
    assert [one["defs"]["engine"]["groups"]["left"]["regions"] for one in written] == [[2], [2]]


def test_the_observe_program_hands_a_standard_form_by_its_name_whose_name_holds_a_slash(tmp_path):
    """Fails if femkit's observe program, started as a run starts it and handed a standard form by its
    role, `forms.form/nodes` — a form's name holds a `/` — does not hand the person's function
    `case.forms["form/nodes"]` at a case with no loop, but takes the form's name for a set's
    (models.md § 5.2: `case.forms["<form>"]`; jobs.md § 5.6: a file below a set's folder is that
    set's alone). The function says the forms it was handed by refusing, so no value is written."""
    work = tmp_path / "observe"
    work.mkdir()
    started = kit.staged("programs/runners/observing.py", work)
    (work / "nodes.nc").write_bytes(b"")
    (work / "observe.py").write_text('def seen(case):\n    raise ValueError(" ".join(sorted(case.forms)) or "none")\n')
    _write(work / "shared.json", documents.SHARED, shares=[])
    _write(work / "observe.json", "observe", observables={"seen": {
        "function": "seen", "type": "float", "unit": "V", "dims": {}, "line": None}},
        sets=[{"name": None, "defs": {}}], loop=[], solve="solve/x",
        attributes={"study": "s", "point": {}, "engine": "elmer", "part": "observables:p"})
    _write(work / "attributes.json", documents.ATTRIBUTES, file=FILE, variables={"seen": SEEN}, coordinates={})
    _write(work / "values.json", documents.DEFS, sets=[{"name": None, "defs": {}}])
    ran = subprocess.run([sys.executable, *started, "observe.py", "observe.json", "attributes.json", "values.json",
                          "values.nc", "returned.json", "shared.json", "forms.form/nodes=nodes.nc"], cwd=work,
                         capture_output=True, text=True, timeout=60)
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
    assert done.returncode == 1
    assert _reason(tmp_path)["sentence"]["values"]["what"] == [{"text": "potential_middle", "apart": True}]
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
    """Fails if an engine's folder loads that the run layer's table gives no family of environments —
    an engine whose map nothing would run — or its refusal names another file than its `engine.toml`
    (translation.md § 8: "the run layer's table gives the engine a family of environments: a map no
    environment uses is refused"; § 3: "An engine the table gives no family is a map no environment
    uses, and it is refused when it loads"). NGSolve's row is taken out of the table, its folder kept
    whole."""
    kit.toml_changed(definitions / "jobs" / "tools.toml", lambda t: t["engines"].pop("ngsolve"))
    assert _refused(definitions) == {"engines/ngsolve/engine.toml": {""}}
    (error,) = _errors(definitions)
    assert kit.apart(error.problems[0].reason, "engine") == ["ngsolve"]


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


def test_a_key_added_as_data_alone_is_asked_its_complete_rows_by_the_load_check(definitions, laplace, this_machine):
    """Fails if a condition kind added to a formulation as data alone loads while an engine solving
    the formulation has no row of it at a level it stands on that the engine's route keeps — so a key
    femkit asks for would reach no engine's input — or is asked a row at a level it does not stand
    on; if, its rows added as data alone, a physics stating it on a face does not have its line written
    in each engine's input, in its row's section, placed for its face, as prep plans it; if a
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
    kit.rewrite(laplace / "physics" / "electrostatics.toml", 'kind = "potential"\n# the potential the face or the '
                'body is held at, in V\nvalue = "bias"', 'kind = "floating"\nvalue = "bias"')
    for engine in ("elmer", "ngsolve"):                  # its line in the written input, in its row's section
        op, plan, c = kit.planned("study.prep", engine=engine, project="laplace_square", study="potential_distribution")
        (whole, *_) = [i.text for i in op.impl.outcome(plan, c).inputs if not i.against]
        if engine == "elmer":
            assert [s.get("Potential") for s in kit.sections(whole).values() if s.get("Name") == '"right"'] == ["1.0"]
        else:
            assert tomllib.loads(whole)["steps"]["potential"]["electrostatics"]["fixed"]["right"] == {"value": 1.0}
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
    (ELMER_MAP, 'keyword = "Linear System Convergence Tolerance"', 'keyword = "Linear System Max Iterations"',
     "numerics.solver.tolerance"),
    ("engines/elmer/engine.toml", '{ section = "header", keyword = "CHECK KEYWORDS", word = "Warn", ',
     '{ section = "simulation", keyword = "Coordinate System", word = "Cartesian", ',
     'meaning."per unit depth"'),
], ids=["a row on a default's keyword", "a fixed line on a row's keyword"])
def test_a_row_writing_the_keyword_a_fixed_line_or_a_default_writes_in_one_section_is_refused_when_it_loads(
        definitions, file, old, new, at):
    """Fails if a map loads with a row writing the keyword a fixed line or a default writes in the same
    section — two values for one keyword, the engine taking one without a word — or is refused elsewhere
    than at the row (translation.md § 8: "no row writes the keyword a fixed line or a default writes in
    the same section, unless the two can never hold for one input … The load refuses it at the
    row")."""
    kit.rewrite(definitions / file, old, new)
    assert at in _refused(definitions).get(ELMER_MAP, set())


@pytest.mark.parametrize("file, old, new, at", [
    (ELMER_MAP, 'boundary = { outcome = "left_out", section = "boundary_condition", note = "Elmer reads a material on '
                'a body alone" }',
     'boundary = { outcome = "result", section = "boundary_condition", note = "Elmer reads a material on a body '
     'alone" }',
     "properties.relative_permittivity.boundary.outcome"),
    ("meshers/netgen.toml", 'size = { outcome = "exact"', 'size = { outcome = "unsupportd"', "recipe.size.outcome"),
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
    kit.rewrite(definitions / "meshers" / "netgen.toml", 'growth = { outcome = "approximated"',
                'grading = { outcome = "approximated"')
    kit.rewrite(definitions / ELMER_MAP, '"lagrange/*" = { outcome = "unsupported"',
                '"quadratic/*" = { outcome = "unsupported"')
    result = kit.run("schema.check")
    found = {(i.subject, kit.apart(i.sentence, "at")[0]) for i in result.issues}
    netgen, elmer = (str(definitions / f) for f in ("meshers/netgen.toml", ELMER_MAP))
    assert found == {(netgen, "recipe.grading"), (netgen, "recipe"), (elmer, 'numerics.element."quadratic/*"'),
                     (elmer, 'numerics.element."lagrange/*"')}, found


# ------------------------------------------------------------------ a changed value changes the input (§ 8, test 2)

#: The frame a group of a level below a face is drawn in, a cube: none lies there in a square.
FRAME = {"two_below": 3, "three_below": 3}
#: The value each kind of key is stated at, then doubled; a charge's in coulombs, the rest as a unit.
VALUE = {"surface_charge": 1e-9, "normal_flux": 1e-9, "charge_density": 1e-9, "vacuum_permittivity": EPS0,
         "tolerance": 1e-10}
TOLERANCE = ("numerics", "solver", "tolerance")
#: The row of femkit's own value a value of yours changes: the coordinates' scaling, from the frame's
#: unit (translation.md § 4, `femkit`).
SCALING = ("femkit", "scaling")


def _switched(e) -> list[tuple[str, tuple[str, str]]]:
    """Each key with choices of the engine's map that writes two of them in one frame, read from its
    rows: its first written choice and the first after it written another way, a `"*"` in a choice
    given one — a frame holds one choice of each key at once."""
    by: dict[tuple[str, ...], list] = {}
    for place, row in e.maps["electrostatics"].rows():
        if place[-1] not in documents.LEVELS and len(place) > 1:
            by.setdefault(place[:-1], []).append((place[-1], row))
    out = []
    for parent, held in by.items():
        written = [(c, (r.keyword, r.word, r.hook)) for c, r in held if r.written]
        pair = next(((a, b) for (a, sa), (b, sb) in zip(written, written[1:]) if sa != sb), None) \
            if len(written) > 1 else None
        if pair is not None:
            out.append((".".join(parent), tuple(c.replace("*", "2") for c in pair)))
    return out


def _changed() -> list:
    """Each row of each engine's maps whose line a value of yours writes or leaves out, by its engine
    and its place; each key with two choices one frame writes, the two (`_switched`); and the row of
    the coordinates' scaling, which the frame's unit changes — femkit's other own values' rows left out,
    which no file of yours states."""
    out, units = [], _units()
    for engine, e in sorted(kit.shipped("engines").items()):
        for place, row in e.maps["electrostatics"].rows():
            key = ".".join(place[:-1] if place[-1] in documents.LEVELS else place)
            if (units.get(key) is not None or place == TOLERANCE) and (row.written or row.outcome == "left_out"):
                out.append(pytest.param(engine, place, None, id=f"{engine}-{'.'.join(place)}"))
        out += [pytest.param(engine, tuple(key.split(".")), choices, id=f"{engine}-{key}-{'-'.join(choices)}")
                for key, choices in _switched(e)]
        out.append(pytest.param(engine, SCALING, None, id=f"{engine}-{'.'.join(SCALING)}"))
    return out


def _stating(place: tuple[str, ...], times: int = 1, choice: str | None = None) -> tuple[dict, str | None]:
    """A case on the unit square — a cube, for a level below a face — its body `domain` held at 0 V on
    its face `left`, stating the key of the row at ``place`` at ``times`` its value, on a group of the
    row's level, `target` — a body's property on `domain` itself — or making ``choice`` of it; an
    iterative solve where the row needs one: the case's lines, and the handle of the value."""
    level = place[-1] if place[-1] in documents.LEVELS else None
    value = times * VALUE.get(place[1] if len(place) > 1 else place[0], VALUE.get(place[-1], 1.0))
    bodies, kinds, row = {"domain": {"relative_permittivity": 1.0}}, {"left": ("potential", 0.0)}, {}
    target, handle = "target", {"conditions": "condition:target:value", "sources": "source:target:value",
                                "constants": f"constant:{place[-1]}", "numerics": "numerics:solver.tolerance"}.get(place[0])
    if place[0] == "properties":
        target = "domain" if level == documents.BODY else "target"
        bodies[target] = {place[1]: value}
        handle = f"material:{target}:{place[1]}"
    elif place[0] in ("conditions", "sources"):
        kinds[target] = (place[1], value)
    elif place[0] == "constants":
        row["constants"] = {place[1]: value}
    elif place == TOLERANCE:
        row["solver"] = ("iterative", value)
    elif place == ("numerics", "solver", "kind"):
        row["solver"] = (choice, VALUE["tolerance"] if choice == "iterative" else None)
    elif place == ("meaning",):
        row["meaning"] = choice
    elif choice is not None:
        family, degree = choice.split("/")
        row["element"] = (family, int(degree))
    frame = FRAME.get(level, 2)
    row.setdefault("meaning", "per unit depth" if frame == 2 else "full")
    return _square(kinds, bodies, dimension=frame, levels={target: level} if level else None, **row), handle


def _lines_of(f: form.Form, given: form.WriterInput, handles: set[str]) -> set[str]:
    """Each line femkit renders for an entry of ``f`` that spells one of ``handles`` — the entry's line
    and the comment of its origins above it — and each parameters row's line of them (models.md § 9.1)."""
    origins = {v.handle: v.origin for v in given.values()}
    (file,) = f.files.values()
    out = set()
    for e in (e for m in file.members if isinstance(m, form.Section) for e in m.entries if set(e.handles) & handles):
        out.add(f"{file.indent}{e.line}")
        said = [origins[h] for h in e.handles if origins.get(h)]
        out |= {f"{file.indent}{file.comment} {form.ORIGIN} " + f"; {form.ORIGIN} ".join(said)} if said else set()
    return out | {f"{file.comment}   {parsing.asked(dataclasses.asdict(r))}" for r in f.parameters if r.handle in handles}


def _differs(a: dict, b: dict) -> tuple[list[str], list[str]]:
    """The lines of each rendered text the other has not, each as often as it has more of it."""
    diff = list(difflib.ndiff(*([line for r in x.values() for line in r.text.splitlines()] for x in (a, b))))
    return [d[2:] for d in diff if d.startswith("- ")], [d[2:] for d in diff if d.startswith("+ ")]


def _holding(f: form.Form, handle: str) -> form.Section:
    """The section of ``f`` whose entry spells ``handle``."""
    (found,) = [m for file in f.files.values() for m in file.members if isinstance(m, form.Section)
                and any(handle in e.handles for e in m.entries)]
    return found


@pytest.mark.parametrize("engine, place, choices", _changed())
def test_a_value_you_wrote_changed_changes_the_input_in_its_rows_line_alone(engine, place, choices):
    """Fails if a value you wrote, changed, changes the engine's input anywhere but its row's line, in
    its row's section, or a `left_out` line is written or loses its note (translation.md § 8, test 2).
    "For each row written `exact` or `approximated`, a test changes its key's value, under each `when`
    that enables the row. It holds that the engine's input changes in that row's line, and nowhere
    else. For a `left_out` row, the input holds its comment, and changing the value changes nothing
    else." Each value is doubled, on a group of its row's level — beside its line, its entry in the
    parameters block alone changes — its line in its row's section, placed for its group: NGSolve's
    section the tables' layout heads for its step, physics and group; Elmer's Boundary Condition whose
    `Name` is the group, or the Material or Body Force its Body links to (§ 6.2, `section`). A choice
    switched changes its row's line and the lines of every row and default whose `when` names either
    choice, read from the map — each written for its choice alone — and nothing else (§ 6.2: "A row
    whose `when` does not hold for the case writes nothing"). The frame's unit, changed, changes the
    coordinates' scaling's line alone (§ 4, `femkit.scaling`)."""
    d = _definition(engine)
    m = d.maps["electrostatics"]
    key = ".".join(place)
    if choices is not None:
        (ha, fa, ra), (hb, fb, rb) = (_written(engine, _stating(place, choice=c)[0]) for c in choices)
        defaults = {**d.declared.defaults, **m.defaults}
        whens = [{f"default:{n}" for n, x in defaults.items() if x.when.get(key) == c}
                 | {"numerics:solver.tolerance" for at, r in m.rows() if at == TOLERANCE and r.when.get(key) == c}
                 for c in choices]
        own = {v.handle for h in (ha, hb) for line in h.lines if line.key == key for v in line.spelled}
        gone, came = _differs(ra, rb)
        assert gone and came, "switching the choice changed nothing"
        assert set(gone) <= _lines_of(fa, ha, own | whens[0]) and set(came) <= _lines_of(fb, hb, own | whens[1]), \
            (gone, came)
        assert _lines_of(fa, ha, whens[0]) <= set(gone) and _lines_of(fb, hb, whens[1]) <= set(came), (gone, came)
        return
    if place == SCALING:                                   # the frame's unit: its line, and its origin above it
        (ha, fa, ra), (hb, fb, rb) = (_written(engine, _square({"left": ("potential", 0.0)},
                                                               {"domain": {"relative_permittivity": 1.0}}, unit=u))
                                      for u in ("m", "mm"))
        gone, came = _differs(ra, rb)
        assert gone and set(gone) <= _lines_of(fa, ha, {"scaling"}) and set(came) <= _lines_of(fb, hb, {"scaling"}), \
            (gone, came)
        return
    row = dict(m.rows())[place]
    (first, handle), (second, _) = _stating(place), _stating(place, 2)
    (ha, fa, ra), (hb, fb, rb) = _written(engine, first), _written(engine, second)
    gone, came = _differs(ra, rb)
    if row.outcome == "left_out":                          # its parameters row alone, what was asked
        (file,) = fa.files.values()
        (was,), (now,) = ([r for r in f.parameters if r.handle == handle] for f in (fa, fb))
        assert (was.written, now.written) == (False, False) and was.asked != now.asked
        assert dataclasses.replace(was, asked=now.asked) == now and len(gone) == 1 == len(came), (gone, came)
        for r in (ra, rb):
            assert f"{file.comment} {form.NOT_WRITTEN} {row.note}" in {x.strip() for x in r[next(iter(r))].text.splitlines()}
        return
    section = _holding(fa, handle)
    assert len(gone) == 2 == len(came) and set(gone) == _lines_of(fa, ha, {handle}) - {
        x for x in _lines_of(fa, ha, {handle}) if f" {form.ORIGIN} " in x}, (gone, came)
    line = next(x for x in ha.lines if handle in {v.handle for v in x.values})
    written_for, headings = d.sections[row.section], getattr(d.parser_module, "HEADINGS", {})
    if engine == "ngsolve":
        assert section.heading == f"[{tables.heading(row.section, *form.placed(line, written_for))}]", section.heading
    elif row.section == "boundary_condition":               # the Boundary Condition naming its group
        assert f"group:{line.group}" in {h for e in section.entries for h in e.handles}, section.heading
    elif written_for == form.GROUP:                         # the section its group's Body links to
        (body,) = [s for file in fa.files.values() for s in file.members if isinstance(s, form.Section)
                   and s.heading.startswith(headings["body"][0])
                   and f"group:{line.group}" in {h for e in s.entries for h in e.handles}]
        word = headings[row.section][0]
        assert f"{word} = {section.heading.removeprefix(word).strip()}" in {e.line for e in body.entries if e.own}, \
            (section.heading, body.entries)
    else:
        assert section.heading.startswith(headings[row.section][0]), section.heading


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
