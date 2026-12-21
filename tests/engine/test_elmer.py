"""Elmer's conversion and every parser's read, run inside the person's environments (geometry.md
§§ 5, 8; models.md § 9.1; testing.md § 1): ElmerGrid's conversion of a second-order mesh, its report
holding every handed group; and each parser's read on the read fixtures it declares, in the
environment its engine's definition names for its read, giving the standard form they must give."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any, ClassVar

import pytest

from femkit.core import schema
from femkit.core.persist import read_json, write_json
from femkit.core.schema import Model
from femkit.definitions import catalogue
from femkit.programs.engines import parsing, reporting
from femkit.programs import documents, store
from tests.kit import ctx, disk, inside, mesh, shipped, staged


def test_elmers_conversion_of_a_second_order_disk_keeps_every_handed_group_and_its_elements(tmp_path):
    """Fails if ElmerGrid's conversion of the unit disk meshed at order 2 fails, or its report
    leaves out a handed group or holds another number of its elements than the region map of the
    mesh it converts (geometry.md § 5: "Every group must be there, at its dimension where the document
    states one, with at least one element, and with a region where the document names them"; § 8:
    "a converter can drop a group's name silently")."""
    contract = disk(tmp_path)
    assert mesh(tmp_path, contract, size=0.2, order=2).ok
    kept = catalogue.converters(ctx())["elmergrid"].kept_shared(2)
    write_json(tmp_path / "handed.json", documents.make("handed", dimension=2, groups=contract["groups"],
                                                        keeps_shared=kept, tool="elmergrid"))
    converted = inside("elmer", ["python", *staged("programs/engines/elmer/convert.py", tmp_path), "mesh.msh",
                                 "handed.json", "mesh", "report.json"], tmp_path)
    assert converted.ok, converted.stdout
    report = documents.check("report", read_json(tmp_path / "report.json"))["groups"]
    regions = read_json(tmp_path / "regions.json")["groups"]
    assert sorted(report) == sorted(contract["groups"])
    for group in report:
        assert report[group]["elements"] == regions[group]["elements"] > 0, group


class _Stored(Model):
    """A file of the one store, as its one reader gives it."""

    READER: ClassVar = staticmethod(store.read)       # a file of the store, read by its one reader

    attributes: dict[str, Any]
    variables: dict[str, Any]


def _read_fixtures():
    """Each parser's read fixtures, by its engine, its parser as the engine's one loader gives it
    (translation.md § 3)."""
    parsers = {engine: e.parser_module for engine, e in shipped("engines").items()}
    return [(engine, f) for engine, p in sorted(parsers.items()) for f in p.FIXTURES if f.function == "read"]


@pytest.mark.parametrize("engine,fixture", _read_fixtures(), ids=lambda v: v if isinstance(v, str) else "")
def test_every_parser_reads_its_fixtures_into_the_standard_form_they_must_give(engine, fixture, tmp_path):
    """Fails if a parser's read, run as its read stage runs it — in the environment the run layer's
    table gives the read, handed each result file its fixture declares by its role, the
    run-status record of the run that wrote them and each group's regions — refuses, or gives a
    standard form whose nodes, groups or a coordinate's least or greatest over a group's nodes are
    not what its fixture says (models.md § 9.1: "for `read`: result files the engine wrote,
    measured"; "It also holds the standard form they must give")."""
    d = catalogue.engine(ctx(), engine)
    tools = catalogue.tools(ctx())
    p, given = d.parser_module, fixture.given
    held = Path(p.__file__).parent / "fixtures"
    stages, artifacts = catalogue.stages(ctx()), catalogue.artifacts(ctx())
    formulation = catalogue.formulations(ctx())[given["formulation"]]
    status = parsing.shared(stages.status)
    log = (held / given["log"]).read_text(encoding="utf-8") if "log" in given else ""
    messages = reporting.records(str(held / given["messages"])) if "messages" in given else []
    write_json(tmp_path / "status.json", p.status(parsing.Run(log=log, exit=given["exit"], messages=messages)))
    write_json(tmp_path / "report.json", documents.make("report", groups={
        name: {"regions": regions, "elements": 1} for name, regions in given["groups"].items()}))
    form_type = next(t for t, a in artifacts.items() if a.form is not None)
    write_json(tmp_path / "read.json", documents.make(
        "read", field=formulation.unknown.name, unit=formulation.unknown.unit, dimension=given["dimension"],
        form=artifacts[form_type].form.model_dump(mode="json"), status=status,
        attributes={"study": "s", "point": {}, "engine": engine}))
    write_json(tmp_path / "attributes.json", documents.make(
        documents.ATTRIBUTES, file={"engine": engine}, variables={}, coordinates={}))
    for role, name in given["files"].items():      # a file, or a folder whole, as Elmer's results folder is
        (shutil.copytree if (held / name).is_dir() else shutil.copyfile)(held / name, tmp_path / name)
    shared = [f"{role}={name}" for role, name in given["files"].items()]
    runs_in = catalogue.families(ctx())[tools.family(tools.kinds["read"].runs, engine)].plain
    read = inside(runs_in, ["python", *staged(d.parser.path, tmp_path), "read", "read.json", "attributes.json",
                            "nodes.nc", "returned.json", *shared, f"{status}=status.json",
                            f"{parsing.REPORT}=report.json"], tmp_path)
    assert read.ok, read.stdout
    assert json.loads((tmp_path / "returned.json").read_text())["refused"] == []
    stored = schema.read_record(tmp_path / "nodes.nc", _Stored)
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
