"""Netgen's mesher (geometry.md §§ 5, 6, 8; workflow.md § 2.3), the mesh stage's program on NGSolve's
route from the geometry, in the `ngsolve` environment:

    python <stage>/femkit.zip programs/stages/netgen_mesh.py RECIPE GEOMETRY GROUPS MESH REGIONS REPORT TOLERANCE

A program run in the stage's job with `documents.py`, `carry.py`, `netgen_regions.py`, `mesh_report.py`
and the message renderer, `sentence.py`, travelling with it (framework.md § 1): it imports the standard
library, Netgen's and NGSolve's Python modules, and those alone.

RECIPE is a `recipe` document; GEOMETRY the geometry stage's shapes as BREP, `geometry.brep`;
GROUPS the geometry stage's `groups` document, each promised group's pieces with their centres and
measures; TOLERANCE the carry's, as its mesher's declaration states it (`carry.py`). The program
reads the shapes with Netgen's OpenCASCADE kernel, and names each of them by the groups whose piece
is the same shape by its centre and measure (`carry.carried`), before Netgen's geometry is built
from them: names set on a geometry already built are lost (measured 2026-12-03). A shape one group's
piece is takes the group's name; a shape two groups share takes a name of its own, theirs in the
order of their names joined by `+`, `bottom_a+sides`, which Netgen keeps (measured 2026-12-18,
geometry.md § 7.1). It refuses a piece the same as none of the shapes, or as more than one, naming
it with its values. A group of a dimension Netgen keeps none of in the frame's (`UNKEPT`) is left
unnamed, and takes no size; the mesh check names it.

It meshes at the recipe's `size`, as Netgen's largest element size, `maxh`, at order 1 (geometry.md
§§ 6, 8). Each group's size of the recipe's `sizes` is set as `maxh` on the shapes the carry found for
that group's pieces, as they are named; a shape that is a piece of several groups that state a size
takes the smallest. The recipe's `growth` is Netgen's `grading`, handed as written, and femkit
changes no value; a recipe with no `growth` leaves Netgen's own. At a growth of 1 or more Netgen may
give up on a face (measured 2026-12-17 and 2026-12-21, geometry.md § 8): in 2-D it returns a mesh
with that face not meshed and raises nothing, its words on its output, which the run's log holds and
the mesh check reads (`check_mesh.py`, `gave_up` in its definition); in 3-D it goes on, then raises,
which stops this program with its words, or its process dies. femkit sets no time limit of its own
on the call.

It writes MESH as the type its definition writes,
`mesh/netgen-vol`, Netgen's own mesh with every name, through Netgen, to a name beside MESH, renamed
in whole. Then NGSolve reads MESH back, as the solve reads it, and the program writes REGIONS, the
region map, each promised group the mesh holds with its dimension and its number of elements, and
REPORT, the report of the engine's mesh (`mesh_report.write`): each such group with its regions — its own
name, and each shared piece's name holding it — as NGSolve lists them, and its elements there, as
NGSolve's one count gives them (`netgen_regions.tally`). Netgen and NGSolve answer for the mesh's elements;
femkit does not measure them (geometry.md § 5).

The one mesh check holds both to the promised groups (`check_mesh.py`). This program exits 0 when
MESH, REGIONS and REPORT are written; 1 when the geometry is not there or does not read, a piece is
not carried, Netgen cannot mesh the shapes, or NGSolve does not read the mesh back, its last line
the reason; 2 for a malformed call or document.
"""

import math
import os
import sys

from netgen import occ
import ngsolve

from femkit.core.sentence import Sentence, lines, numeral, say
from femkit.programs import documents, mesh_report, netgen_regions
from femkit.programs.stages import carry

USAGE = "python netgen_mesh.py RECIPE GEOMETRY GROUPS MESH REGIONS REPORT TOLERANCE"
#: Netgen's OpenCASCADE kernel's list of a shape's pieces of each dimension.
SHAPES = {0: "vertices", 1: "edges", 2: "faces", 3: "solids"}
#: The dimensions of the groups Netgen keeps none of, by the frame's: in 2-D, a point named is not
#: kept, and NGSolve does not read the mesh Netgen then saves ("co dim 3 elements not implemented for
#: dimension < 3"); in 3-D, a group of points, of edges and of faces is kept (measured 2026-12-09,
#: Netgen 6.2.2606). Such a group is left unnamed, and the mesh check names it (geometry.md § 5).
UNKEPT = {2: (0,)}
#: What joins the names of the groups that share a piece into its region's name (geometry.md § 7.1).
JOINED = "+"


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
    regions, problems = named(shape, built["groups"], recipe["sizes"], recipe["dimension"], tolerance)
    if problems:
        return documents.stop(lines(problems, "; "))
    # The growth as written, or Netgen's own grading where the recipe states none (geometry.md § 6).
    grading = {"grading": recipe["growth"]} if recipe["growth"] is not None else {}
    try:
        mesh = occ.OCCGeometry(shape, dim=recipe["dimension"]).GenerateMesh(maxh=recipe["size"], **grading)
    except Exception as exc:
        return documents.stop(say("Netgen did not mesh {file}: {why}", file=os.path.basename(geometry),
                                  why=Sentence.plain(str(exc))))
    # Through Netgen, whose format it is: to a name beside MESH carrying its extension, renamed in
    # whole.
    part = os.path.join(os.path.dirname(os.path.abspath(mesh_file)), ".mesh.part.vol")
    mesh.Save(part)
    os.replace(part, mesh_file)

    try:
        found = netgen_regions.tally(ngsolve.Mesh(mesh_file), recipe["dimension"], recipe["groups"], regions)
    except Exception as exc:
        return documents.stop(say("NGSolve does not read the mesh Netgen wrote, {file}: {why}",
                                  file=os.path.basename(mesh_file), why=Sentence.plain(str(exc))))
    documents.write(regions_file, documents.REGIONS, documents.make(documents.REGIONS, groups={
        name: {"dimension": recipe["groups"][name], "elements": elements} for name, (_, elements) in found.items()}))
    mesh_report.write(report_file, {name: {"regions": regions, "elements": elements}
                                for name, (regions, elements) in found.items()})
    return 0


def named(shape, groups: dict, sizes: dict, frame: int,
          tolerance: float) -> tuple[dict[str, list[str]], list[Sentence]]:
    """Each group's pieces named on ``shape``'s, each the same by its centre and measure
    (`carry.carried`), but a group of a dimension Netgen keeps none of in a ``frame``-D mesh
    (`UNKEPT`), which the log says: each group with its regions, the names its shapes took, in order;
    and what does not hold, nothing named then. A shape two groups' pieces are is named after both,
    in the order of their names, joined by `+` (geometry.md § 7.1). Each shape a piece of groups
    ``sizes`` gives a size takes the smallest of theirs as Netgen's `maxh` (geometry.md § 6)."""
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
        return {}, problems
    regions: dict[str, list[str]] = {}
    for (d, i), names in sorted(found.items()):
        region = JOINED.join(names)          # the carry's names are sorted: in the order of their names
        pieces[d][i].name = region
        asked = [sizes[name] for name in names if name in sizes]
        if asked:
            pieces[d][i].maxh = min(asked)
        for name in names:
            regions.setdefault(name, [])
            if region not in regions[name]:
                regions[name].append(region)
    return {name: sorted(held) for name, held in regions.items()}, []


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


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
