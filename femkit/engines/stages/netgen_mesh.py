"""Netgen's mesher (geometry.md §§ 5, 6, 8; workflow.md § 2.3), the mesh stage's program on NGSolve's
route from the geometry, in the `ngsolve` environment:

    python netgen_mesh.py RECIPE GEOMETRY GROUPS MESH REGIONS REPORT TOLERANCE

A program run in the stage's job with `documents.py`, `carry.py`, `report.py` and the message
renderer, `sentence.py`, beside it (framework.md § 1): it imports the standard library, Netgen's and NGSolve's Python modules, and
those alone. Its name is not Netgen's: a program's folder is first on its path, so a `netgen.py`
there would stand in for Netgen's own module.

RECIPE is a `recipe` document; GEOMETRY the geometry stage's shapes as BREP, `geometry.brep`;
GROUPS the geometry stage's `groups` document, each promised group's pieces with their centres and
measures; TOLERANCE the carry's, as its mesher's declaration states it (`carry.py`). The program
reads the shapes with Netgen's OpenCASCADE kernel, and names each of them by the group whose piece
is the same shape by its centre and measure (`carry.carried`), before Netgen's geometry is built
from them: names set on a geometry already built are lost (measured 2026-12-03). It refuses a piece
the same as none of the shapes, or as more than one, naming it with its values. A group of a
dimension Netgen keeps none of in the frame's (`UNKEPT`) is left unnamed, and the mesh check names
it.

It meshes at the recipe's `size`, as Netgen's largest element size, `maxh`, at order 1; no other
recipe key is taken here (geometry.md § 6). It writes MESH as the type its definition writes,
`mesh/netgen-vol`, Netgen's own mesh with every name, through Netgen, to a name beside MESH, renamed
in whole. Then NGSolve reads MESH back, as the solve reads it, and the program writes REGIONS, the
region map, each promised group the mesh holds with its dimension and its number of elements, and
REPORT, the report of the engine's mesh (`report.write`): each such group with its region, its own
name, as NGSolve lists it, and those elements. Netgen and NGSolve answer for the mesh's elements;
femkit does not measure them (geometry.md § 5).

The one mesh check holds both to the promised groups (`check_mesh.py`). This program exits 0 when
MESH, REGIONS and REPORT are written; 1 when the geometry is not there or does not read, a piece is
not carried, Netgen cannot mesh the shapes, or NGSolve does not read the mesh back, its last line
the reason; 2 for a malformed call or document.
"""

import collections
import math
import os
import sys

import netgen.occ as occ
import ngsolve

import carry
import documents
import report as reports
from sentence import Sentence, numeral, say

USAGE = "python netgen_mesh.py RECIPE GEOMETRY GROUPS MESH REGIONS REPORT TOLERANCE"
#: Netgen's OpenCASCADE kernel's list of a shape's pieces of each dimension.
SHAPES = {0: "vertices", 1: "edges", 2: "faces", 3: "solids"}
#: NGSolve's elements of a group, and its list of their regions' names, by how far the group's
#: dimension lies below the mesh's: a body's, a boundary's, then theirs (NGSolve's `VorB`).
KINDS = ((ngsolve.VOL, "GetMaterials"), (ngsolve.BND, "GetBoundaries"), (ngsolve.BBND, "GetBBoundaries"),
         (ngsolve.BBBND, "GetBBBoundaries"))
#: The dimensions of the groups Netgen keeps none of, by the frame's: in 2-D, a point named is not
#: kept, and NGSolve does not read the mesh Netgen then saves ("co dim 3 elements not implemented for
#: dimension < 3"); in 3-D, a group of points, of edges and of faces is kept (measured 2026-12-09,
#: Netgen 6.2.2606). Such a group is left unnamed, and the mesh check names it (geometry.md § 5).
UNKEPT = {2: (0,)}


def main(argv: list[str]) -> int:
    if len(argv) != 7:
        return documents.stop(say("usage: {usage}", usage=USAGE), 2)
    recipe_file, geometry, groups_file, mesh_file, regions_file, report_file, tolerance = argv
    try:
        recipe = documents.read(recipe_file, documents.RECIPE)
        built = documents.read(groups_file, documents.GROUPS)
    except documents.Malformed as exc:
        return documents.stop(exc.sentence, 2)
    try:
        tolerance = float(tolerance)
    except ValueError:
        tolerance = math.nan
    if not (math.isfinite(tolerance) and tolerance > 0):
        return documents.stop(say("usage: {usage}: {tolerance} is a number above 0", usage=USAGE,
                                  tolerance="TOLERANCE"), 2)
    if not os.path.isfile(geometry):
        return documents.stop(say("there is no geometry at {file}", file=geometry))

    try:
        shape = occ.OCCGeometry(geometry).shape
    except Exception as exc:
        return documents.stop(say("Netgen does not read {file}: {why}", file=os.path.basename(geometry),
                                  why=Sentence.plain(str(exc))))
    problems = named(shape, built["groups"], recipe["dimension"], tolerance)
    if problems:
        return documents.stop(documents.reason_of(problems))
    try:
        mesh = occ.OCCGeometry(shape, dim=recipe["dimension"]).GenerateMesh(maxh=recipe["size"])
    except Exception as exc:
        return documents.stop(say("Netgen did not mesh {file}: {why}", file=os.path.basename(geometry),
                                  why=Sentence.plain(str(exc))))
    # Through Netgen, whose format it is: to a name beside MESH carrying its extension, renamed in
    # whole.
    part = os.path.join(os.path.dirname(os.path.abspath(mesh_file)), ".mesh.part.vol")
    mesh.Save(part)
    os.replace(part, mesh_file)

    try:
        found = tally(ngsolve.Mesh(mesh_file), recipe["dimension"], recipe["groups"])
    except Exception as exc:
        return documents.stop(say("NGSolve does not read the mesh Netgen wrote, {file}: {why}",
                                  file=os.path.basename(mesh_file), why=Sentence.plain(str(exc))))
    documents.write(regions_file, documents.REGIONS, documents.make(documents.REGIONS, groups={
        name: {"dimension": recipe["groups"][name], "elements": elements} for name, (_, elements) in found.items()}))
    reports.write(report_file, {name: {"regions": regions, "elements": elements}
                                for name, (regions, elements) in found.items()})
    return 0


def named(shape, groups: dict, frame: int, tolerance: float) -> list[Sentence]:
    """Each group's pieces named on ``shape``'s, each the same by its centre and measure
    (`carry.carried`), but a group of a dimension Netgen keeps none of in a ``frame``-D mesh
    (`UNKEPT`), which the log says; what does not hold, nothing named then. A shape two groups'
    pieces are is named once, by the last of them in order of their names, which the log says."""
    unkept = sorted(name for name, group in groups.items() if group["dimension"] in UNKEPT.get(frame, ()))
    if unkept:
        print(say("Netgen keeps no group of their dimension in a {frame}-D mesh, so none is named: {groups}",
                  frame=numeral(frame), groups=unkept), flush=True)
    pieces = {d: distinct(getattr(shape, kind)) for d, kind in SHAPES.items()}
    low, high = shape.bounding_box
    found, problems = carry.carried({n: g for n, g in groups.items() if n not in unkept},
                                    {d: [measured(s, d) for s in listed] for d, listed in pieces.items()},
                                    tolerance, math.dist(tuple(low), tuple(high)))
    if problems:
        return problems
    for (d, i), names in sorted(found.items()):
        if len(names) > 1:
            print(say("{groups} share a {dimension}-D piece: Netgen names a piece once, so it is {group}'s alone in "
                      "the mesh", groups=names, dimension=numeral(d), group=names[-1]), flush=True)
        pieces[d][i].name = names[-1]
    return []


def distinct(listed) -> list:
    """Each of Netgen's shapes once, in its order: it lists a piece several others share once for
    each of them (measured 2026-11-25)."""
    out, seen = [], {}
    for s in listed:
        held = seen.setdefault(hash(s), [])
        if not any(s == other for other in held):   # the same shape: OpenCASCADE's IsSame
            held.append(s)
            out.append(s)
    return out


def measured(s, d: int) -> tuple[tuple[float, float, float], float]:
    """A shape's centre and measure, as the OpenCASCADE kernel computes them; a point's centre is
    where it lies and its measure 0, as the geometry's check gives a point's (geometry.md § 7)."""
    p, m = (s.p, 0.0) if d == 0 else (s.center, s.mass)
    return (p.x, p.y, p.z), float(m)


def tally(mesh, frame: int, promised: dict) -> dict[str, tuple[list[str], int]]:
    """Each promised group NGSolve's ``mesh`` holds — its name among the regions NGSolve lists at the
    group's dimension — with that region and its number of elements there."""
    out, counted = {}, {}
    for name, d in sorted(promised.items()):
        kind, listing = KINDS[frame - d]
        if kind not in counted:
            counted[kind] = collections.Counter(e.mat for e in mesh.Elements(kind))
        if name in getattr(mesh, listing)():
            out[name] = ([name], counted[kind][name])
    return out


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
