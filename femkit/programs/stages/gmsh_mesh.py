"""Gmsh's mesher (workflow.md § 2.3; mesh.md §§ 1, 2), the mesh stage's program in the `gmsh`
environment:

    python gmsh_mesh.py RECIPE GEOMETRY MESH REGIONS

A program run in the stage's job with `documents.py` and the message renderer, `sentence.py`, travelling
with it (framework.md § 1): it imports the standard library, Gmsh's Python module and those only.

RECIPE is a `recipe` document, GEOMETRY the geometry stage's shapes, `geometry.xao`. It meshes them
as the recipe says, in Gmsh's terms (mesh.md § 1) — then sets each of the recipe's own options of Gmsh's, by
Gmsh's own name, as written: a number or a truth by `gmsh.option.setNumber`, any other value by
`gmsh.option.setString`, so yours win over femkit's settings, and an option Gmsh refuses stops it
with Gmsh's words — and writes MESH as the type its definition writes,
`mesh/msh-2.2` — Gmsh's MSH 2.2, as text, where Gmsh's own default is MSH 4.1 — every promised
group the geometry holds a named group of it, and no other group. It also writes REGIONS, a
`regions` document, the region map (`documents.py` defines both). The map gives each group's
dimension and the number of elements of that dimension it holds. A promised group the geometry
lacks is left out of both. Gmsh answers for its mesh's elements; femkit does not measure them
(mesh.md § 2).

The one mesh check reads the region map (`check_mesh.py`, mesh.md § 2). This program exits 0
when MESH and REGIONS are written; 1 when the geometry is not there, does not open, or Gmsh cannot
mesh it, its last line the reason; 2 for a malformed call or RECIPE. What a recipe's value may be
is `project check`'s; this program checks only the document's shape.
"""

import math
import os
import sys

import gmsh

from femkit.core.sentence import Sentence, say
from femkit.programs import documents

#: Gmsh's option naming a field's entities of each dimension.
LISTS = {0: "PointsList", 1: "CurvesList", 2: "SurfacesList", 3: "VolumesList"}
#: Gmsh's own default sampling of a curve or a surface in a distance field: the least taken.
SAMPLING = 20
#: The most samples a distance field takes along each direction of a curve (one direction) or a
#: surface (two, so the square of it): past this, its cost outgrows the meshing it steers.
MOST_SAMPLES = {1: 10000, 2: 1000}


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        return documents.stop(say("usage: {usage}", usage="python gmsh_mesh.py RECIPE GEOMETRY MESH REGIONS"), 2)
    recipe_file, geometry, mesh_file, regions_file = argv
    try:
        recipe = documents.read(recipe_file, documents.RECIPE)
    except documents.Malformed as exc:
        return documents.stop(exc.sentence, 2)
    if not os.path.isfile(geometry):
        return documents.stop(say("there is no geometry at {file}", file=geometry))

    # No option file of the person's is read, so a mesh depends on the geometry and the recipe
    # alone (mesh.md § 2); Gmsh's messages go to the run's log.
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 1)
        try:
            gmsh.open(geometry)
            groups = mesh(recipe, locate(recipe["groups"]), mesh_file)
        except Exception as exc:
            return documents.stop(say("Gmsh did not mesh {file}: {why}", file=os.path.basename(geometry),
                                      why=Sentence.plain(str(exc))))
    finally:
        gmsh.finalize()
    documents.write(regions_file, documents.REGIONS, documents.make(documents.REGIONS, groups=groups))
    return 0


def locate(promised: dict) -> dict:
    """Each promised group's dimension and entities in the open geometry, every other group taken
    out so the mesh holds the promised ones alone."""
    located, others = {}, []
    for d, tag in gmsh.model.getPhysicalGroups():
        name = gmsh.model.getPhysicalName(d, tag)
        if promised.get(name) == d:
            located.setdefault(name, (d, []))[1].extend(int(e) for e in gmsh.model.getEntitiesForPhysicalGroup(d, tag))
        else:
            others.append((d, tag))
    if others:  # given none, Gmsh removes every group
        gmsh.model.removePhysicalGroups(others)
    return located


def mesh(recipe: dict, located: dict, mesh_file: str) -> dict:
    """Mesh the open geometry as the recipe says, in Gmsh's terms (mesh.md § 1), write it, and return
    each group's dimension and its number of elements."""
    dimension, order = recipe["dimension"], recipe["order"]
    # The largest size anywhere, and no size taken from points, curvature or the boundary, so the
    # recipe alone sets it.
    gmsh.option.setNumber("Mesh.MeshSizeMax", recipe["size"])
    for option in ("Mesh.MeshSizeFromPoints", "Mesh.MeshSizeFromCurvature", "Mesh.MeshSizeExtendFromBoundary"):
        gmsh.option.setNumber(option, 0)
    size_fields(recipe, located)
    # As the type its definition writes, `mesh/msh-2.2`: MSH 2.2 as text. Gmsh writes only the
    # elements of named groups (its default), which are the promised ones alone.
    gmsh.option.setNumber("Mesh.MshFileVersion", 2.2)
    gmsh.option.setNumber("Mesh.Binary", 0)
    for name, value in recipe["options"].items():     # yours, after femkit's, as written
        if isinstance(value, (bool, int, float)):
            gmsh.option.setNumber(name, value)
        else:
            gmsh.option.setString(name, value)
    gmsh.model.mesh.generate(dimension)
    if order > 1:  # Gmsh places the added nodes on the geometry's true curves and surfaces
        gmsh.model.mesh.setOrder(order)

    # Gmsh takes the format from the file's extension, so the part written first carries it, and is
    # renamed in whole.
    part = os.path.join(os.path.dirname(os.path.abspath(mesh_file)), ".mesh.part.msh")
    gmsh.write(part)
    os.replace(part, mesh_file)

    return {name: {"dimension": d, "elements": sum(len(ts) for e in entities
                                                   for ts in gmsh.model.mesh.getElements(d, e)[1])}
            for name, (d, entities) in sorted(located.items())}


def size_fields(recipe: dict, located: dict) -> None:
    """Each of the recipe's `sizes` as a size field (mesh.md § 1): one that starts at its group — the
    distance from a point, an edge or a face group, or a constant size inside a body group and the
    distance from that body — and grows at `growth` until it reaches `size`; the smallest of them
    applies where they meet. A group the geometry lacks, or that holds nothing, has none: the
    check refuses it, naming it."""
    size, made = recipe["size"], []
    for name, small in sorted(recipe["sizes"].items()):
        if small >= size or not located.get(name, (0, []))[1]:  # never finer than everywhere: nothing to refine
            continue
        d, entities = located[name]
        if documents.placed(d, recipe["dimension"]) == documents.BODY:  # its size inside, grown from its boundary outward
            made.append(field("Constant", VIn=small, VOut=size, IncludeBoundary=1, **{LISTS[d]: entities}))
            d, entities = d - 1, sorted({abs(int(t)) for _, t in gmsh.model.getBoundary(
                [(d, e) for e in entities], combined=True, oriented=False)})
        distance = field("Distance", **{LISTS[d]: entities}, **({"Sampling": sampling(d, entities, small)} if d else {}))
        # Linear from `small` at the group to `size` at the distance where it reaches it: the
        # size added per unit of distance is `growth`.
        made.append(field("Threshold", InField=distance, SizeMin=small, SizeMax=size, DistMin=0,
                          DistMax=(size - small) / recipe["growth"]))
    if made:
        gmsh.model.mesh.field.setAsBackgroundMesh(field("Min", FieldsList=made))


def sampling(d: int, entities: list[int], small: float) -> int:
    """Samples along each direction of a curve or surface, so their spacing is near the size at
    the group — Gmsh measures a distance to the nearest sample."""
    extent = max(math.dist(box[:3], box[3:]) for box in (gmsh.model.getBoundingBox(d, e) for e in entities))
    return min(max(SAMPLING, math.ceil(extent / small) + 1), MOST_SAMPLES[d])


def field(kind: str, **options) -> int:
    tag = gmsh.model.mesh.field.add(kind)
    for key, value in options.items():
        if isinstance(value, list):
            gmsh.model.mesh.field.setNumbers(tag, key, value)
        else:
            gmsh.model.mesh.field.setNumber(tag, key, value)
    return tag



if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
