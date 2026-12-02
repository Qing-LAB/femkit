"""The `gmsh` environment's check (definitions.md § 4.7), a command check run inside it:

    python -m femkit.engines.stages.environment_check WORK

The Laplace square built from its template's script, as the geometry stage runs it; checked by the
geometry's check against the template's contract; meshed by Gmsh's meshing; judged by the mesh's
check; and each region's measure in the mesh compared with its measure in the geometry
(geometry.md §§ 2, 5, 7). It runs femkit's own stage programs as Elmer's plan's geometry and mesh
stages run them (workflow.md §§ 2.1, 5): each stage in a folder of its own under WORK, as a run is,
its program and its check called in that order with the arguments the stage's folder states
(`calls`), handed the documents it is handed (`handed`) — each made by `documents.make`, under its
kind's schema — with its programs and the modules they run with beside them (`beside`; framework.md
§ 1), the mesh reading the geometry from the geometry's folder, as its share is read. A basic test
holds all three to what femkit's own folder writing writes for those stages, so the check moves with
them. It writes the common summary, read by the generic `summary` reader (definitions.md § 5.3):

- `regions`: the groups the mesh holds;
- `largest_difference`: the largest relative difference between a region's measure in the mesh
  and in the geometry.

A program that fails ends the check with its reason, its log in its stage's folder.

It runs inside the environment, which holds none of femkit's libraries, so it cannot read the
template through the definitions' loader nor its parameter through the unit table: it finds the
template, and the vocabulary of places, beside femkit's own data, and hands the script the square's
side as the template's project file states it, 1 m, in its frame's unit, metres.
"""

from __future__ import annotations

import sys
import tomllib
from pathlib import Path

from femkit.core import process
from femkit.engines import summary
from femkit.engines.stages import documents

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data"
SQUARE = DATA / "templates" / "laplace_square" / "components" / "square"
PLACES = DATA / "geometry" / "kinds.toml"
INPUTS = {"side": 1.0}   # the template's `side`, 1 m, in its frame's unit, metres
# A recipe of the check's own: straight sides, so each measure in the mesh is the geometry's to
# rounding.
RECIPE = {"size": 0.25, "order": 1, "tolerance": 1e-9, "growth": None, "quality": None, "sizes": {}}
TIMEOUT = 300
#: The two stages it runs, each in a folder of its own under WORK, in order.
GEOMETRY, MESH = "geometry", "mesh"
#: The geometry the geometry stage writes, which the mesh stage reads from the geometry's folder.
SHAPES_FILE = "geometry.xao"


def handed() -> dict[str, dict[str, tuple[str, dict]]]:
    """The documents each stage is handed, by their file names, each with its kind: the geometry's the
    template's inputs, its contract as its component states it and the vocabulary of places; the mesh's
    the check's own recipe over the template's groups. Malformed where a document is no longer of its
    kind's shape."""
    with open(SQUARE / "component.toml", "rb") as f:
        component = tomllib.load(f)
    with open(PLACES, "rb") as f:
        kinds = tomllib.load(f)
    frame, groups = component["frame"], component["groups"]
    dimension = frame["dimension"]
    places = {name: {"dimension": p["dimension"], "bodies": p.get("bodies"), "side": p.get("side")}
              for name, p in kinds.items()}
    mesh = component.get("outputs", {}).get("mesh")
    return {
        GEOMETRY: {
            "inputs.json": ("inputs", documents.make("inputs", definitions=INPUTS)),
            "contract.json": ("contract", documents.make(
                "contract", dimension=dimension, axis=frame.get("symmetry", {}).get("axis"), groups=groups,
                mesh=mesh["order"] if mesh is not None else None)),
            "places.json": ("places", documents.make("places", places=places)),
        },
        MESH: {"recipe.json": ("recipe", documents.make("recipe", dimension=dimension, groups=groups, **RECIPE))},
    }


def calls(work: Path, python: str) -> dict[str, list[list[str]]]:
    """Each stage's program, then its check, as its folder states them, run by ``python``: the mesh
    stage's geometry the geometry stage's, in its folder under ``work``."""
    shapes = str(work / GEOMETRY / SHAPES_FILE)
    return {
        GEOMETRY: [[python, "geometry.py", "inputs.json", SHAPES_FILE],
                   [python, "check_geometry.py", "contract.json", "places.json", SHAPES_FILE, "groups.json",
                    "geometry.brep", "checked.json", "outputs.json"]],
        MESH: [[python, "mesh.py", "recipe.json", shapes, "mesh.msh", "regions.json"],
               [python, "check_mesh.py", "recipe.json", "regions.json", "checked.json", "outputs.json", "mesh.msh"]],
    }


def beside() -> dict[str, list[Path]]:
    """Each stage's files beside its documents: the component's script for the geometry, and each
    stage's programs with the modules they run with — the two every such program has among them."""
    common = [Path(documents.__file__), Path(process.__file__)]
    return {GEOMETRY: [SQUARE / "geometry.py", HERE / "check_geometry.py", HERE / "places.py", *common],
            MESH: [HERE / "mesh.py", HERE / "check_mesh.py", *common]}


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: python -m femkit.engines.stages.environment_check WORK", file=sys.stderr)
        return 2
    import gmsh  # the environment's own, the version this check ran

    work = Path(argv[0])
    given, files, called = handed(), beside(), calls(work, sys.executable)
    for stage in (GEOMETRY, MESH):
        folder = work / stage
        folder.mkdir()
        for name, (kind, document) in given[stage].items():
            documents.write(str(folder / name), kind, document)
        for source in files[stage]:
            documents.write_bytes(str(folder / source.name), source.read_bytes())
        for argv_ in called[stage]:
            program = Path(argv_[1]).stem
            result = process.run(argv_, cwd=folder, timeout=TIMEOUT, log=folder / f"{program}.log")
            if not result.ok:
                reason = result.stdout.strip().splitlines()[-1:] or ["no output"]
                print(f"{stage}: {program} failed ({result.returncode}): {reason[0]}", file=sys.stderr)
                return 1
    regions = documents.read(str(work / MESH / "regions.json"), "regions")["groups"]
    summary.write(work, {"regions": len(regions),
                         "largest_difference": max(r["difference"] for r in regions.values())},
                  {"gmsh": gmsh.__version__})
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
