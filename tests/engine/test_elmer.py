"""Elmer's conversion and every parser's read, run inside the person's environments (geometry.md
§§ 5, 8; models.md § 9.1; testing.md § 1): ElmerGrid's conversion of a second-order mesh, its report
measuring each element along its curve, held to the region map; and each parser's read on the read
fixtures it declares, in the environment its engine's definition names for its read, giving the
standard form they must give."""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path
from typing import Any

import pytest

from femkit.core import dirs, persist
from femkit.core.persist import read_json, write_json
from femkit.core.schema import Model
from femkit.definitions import catalogue
from femkit.engines import parsing
from femkit.engines.stages import documents
from femkit.models import inputs as solving
from tests.engine.test_geometry_steps import DISK_CONTRACT, disk, staged
from tests.kit import ctx, inside, mesh, said

SHIPPED = dirs.definitions()


def test_elmers_conversion_of_a_second_order_disk_measures_it_along_its_curve(tmp_path):
    """Fails if ElmerGrid's conversion of the unit disk meshed at order 2 fails, or its report
    measures the disk or its rim otherwise than along their curves — the report's measure off the
    region map's by more than 1e-6, relative, or off π and 2π by more than the order-2 mesh's own
    1e-4 (geometry.md § 5: "A measure is integrated over each element's own shape"; § 8: "a
    second-order element along its curve")."""
    contract = disk(tmp_path)
    assert mesh(tmp_path, contract, size=0.2, order=2, tolerance=1e-3).ok
    write_json(tmp_path / "handed.json", documents.make("handed", dimension=2, groups=DISK_CONTRACT["groups"]))
    write_json(tmp_path / "ranks.json", documents.make("ranks", ranks=1))
    converted = inside("elmer", ["python", staged("elmer/convert.py", tmp_path), "mesh.msh", "handed.json",
                                 "ranks.json", "mesh", "report.json"], tmp_path)
    assert converted.ok, converted.stdout
    report = documents.check("report", read_json(tmp_path / "report.json"))["groups"]
    regions = read_json(tmp_path / "regions.json")["groups"]
    for group, exact in (("body", math.pi), ("rim", 2 * math.pi)):
        assert report[group]["measure"] == pytest.approx(regions[group]["measure"], rel=1e-6), group
        assert report[group]["measure"] == pytest.approx(exact, rel=1e-4), group


def test_a_group_of_an_element_type_the_report_does_not_measure_converts_its_measure_not_measured(tmp_path):
    """Fails if Elmer's conversion stops on a handed group holding an element its report does not
    measure — a second-order quadrilateral, type 408 — rather than writing the report with that
    group's measure null, not measured, said in the run's log, and every other group measured
    (conventions.md § 2: "A refusal added where femkit worked before is a defect"; geometry.md
    § 8: "has its measure not measured ... and the conversion goes on")."""
    out = tmp_path / "mesh"
    out.mkdir()                     # Elmer's mesh folder as ElmerGrid writes it: the unit square, one quad8
    (out / "mesh.names").write_text("! ----- names for bodies -----\n$ square = 1\n"
                                    "! ----- names for boundaries -----\n$ left = 2\n")
    places = [(0, 0), (1, 0), (1, 1), (0, 1), (0.5, 0), (1, 0.5), (0.5, 1), (0, 0.5)]
    (out / "mesh.nodes").write_text("".join(f"{i} -1 {x} {y} 0\n" for i, (x, y) in enumerate(places, 1)))
    (out / "mesh.elements").write_text("1 1 408 1 2 3 4 5 6 7 8\n")
    (out / "mesh.boundary").write_text("1 2 1 0 202 4 1\n")
    staged("elmer/convert.py", tmp_path)
    (tmp_path / "finish.py").write_text("import sys\nimport convert\nsys.exit(convert.reported("
                                        "'mesh', {'square': 2, 'left': 1}, 2, 'report.json'))\n")
    done = inside("elmer", ["python", "finish.py"], tmp_path)
    assert done.ok and said(done, "`square`", "not measured", "408"), done.stdout
    groups = documents.check("report", read_json(tmp_path / "report.json"))["groups"]
    assert groups["square"]["measure"] is None and groups["square"]["elements"] == 1
    assert groups["left"]["measure"] == pytest.approx(1.0)


class _Stored(Model):
    """A file of the one store, as its one reader gives it."""

    attributes: dict[str, Any]
    variables: dict[str, Any]


def _read_fixtures():
    """Each parser's read fixtures, by its engine: once for an engine, whichever of its environments
    — its `-cuda` twin among them — names its parser."""
    parsers = {d.engine: solving.parser(d) for d in catalogue.load_environments(SHIPPED).values()
               if d.parser is not None and d.engine is not None}
    return [(engine, f) for engine, p in sorted(parsers.items()) for f in p.FIXTURES if f.function == "read"]


@pytest.mark.parametrize("engine,fixture", _read_fixtures(), ids=lambda v: v if isinstance(v, str) else "")
def test_every_parser_reads_its_fixtures_into_the_standard_form_they_must_give(engine, fixture, tmp_path):
    """Fails if a parser's read, run as its read stage runs it — in the environment its engine's
    definition names for its read, handed each result file its fixture declares by its role, the
    run-status record of the run that wrote them and each group's regions — refuses, or gives a
    standard form whose nodes, groups or a coordinate's least or greatest over a group's nodes are
    not what its fixture says (models.md § 9.1: "for `read`, result files the engine wrote,
    measured, and the standard form they must give")."""
    d = next(e for e in catalogue.load_environments(SHIPPED).values() if e.engine == engine and e.parser is not None)
    p, given = solving.parser(d), fixture.given
    held = Path(p.__file__).parent / "fixtures"
    stages, artifacts = catalogue.stages(ctx()), catalogue.artifacts(ctx())
    formulation = catalogue.formulations(ctx())[given["formulation"]]
    status = parsing.shared(stages.status)
    log = (held / given["log"]).read_text(encoding="utf-8")
    write_json(tmp_path / "status.json", p.status(parsing.Run(log=log, exit=given["exit"])))
    write_json(tmp_path / "report.json", documents.make("report", dimension=given["dimension"], groups={
        name: {"dimension": given["dimension"], "regions": regions, "elements": 1, "measure": None}
        for name, regions in given["groups"].items()}))
    form_type = next(t for t, a in artifacts.items() if a.form is not None)
    write_json(tmp_path / "read.json", documents.make(
        "read", field=formulation.unknown.name, unit=formulation.unknown.unit, dimension=given["dimension"],
        form=artifacts[form_type].form.model_dump(mode="json"), status=status, attributes={"engine": engine}))
    for role, name in given["files"].items():
        shutil.copyfile(held / name, tmp_path / name)
    shared = [f"{role}={name}" for role, name in given["files"].items()]
    read = inside(d.parser.read, ["python", staged(d.parser.path, tmp_path), "read", "read.json", "nodes.nc",
                                  "returned.json", *shared, f"{status}=status.json",
                                  f"{parsing.REPORT}=report.json"], tmp_path)
    assert read.ok, read.stdout
    assert json.loads((tmp_path / "returned.json").read_text())["refused"] == []
    stored = persist.read_record(tmp_path / "nodes.nc", _Stored)
    assert stored.reads, stored.problem
    variables = stored.value.variables
    names = list(variables["group"]["values"])
    member = variables["in_group"]["values"]
    for key, want in fixture.expects.items():
        if key == "nodes":
            assert len(variables["x"]["values"]) == want
        elif key == "groups":
            assert sorted(names) == sorted(want)
        else:
            group, coordinate, end = key.split(".")
            j = names.index(group)
            along = [v for v, row in zip(variables[coordinate]["values"], member) if row[j]]
            assert {"min": min, "max": max}[end](along) == pytest.approx(want, abs=1e-12), key
