"""NGSolve's count of a group's elements (geometry.md § 8): the one way the report of NGSolve's mesh
gives each group's region and its elements, for Netgen's meshing (`stages/netgen_mesh.py`) and for the
conversion of a component's own mesh (`engines/ngsolve/convert.py`) alike.

A group is the union of its regions, among those NGSolve lists at the group's dimension: the mesh's
bodies, its boundaries, then those below them (NGSolve's `VorB`) — its own name, where its mesher
named its pieces so, and each region its mesher named a piece it shares after it and another
(geometry.md § 7.1). Its elements are those NGSolve names after its regions there, each counted once
for each time the mesh holds it.

A module run in a stage's job, in the `ngsolve` environment, with the program that imports it
(framework.md § 1): it imports NGSolve's Python module, and nothing else.
"""

import collections

import ngsolve

#: NGSolve's elements of a group, and its list of their regions' names, by how far the group's
#: dimension lies below the mesh's: a body's, a boundary's, then theirs (NGSolve's `VorB`).
KINDS = ((ngsolve.VOL, "GetMaterials"), (ngsolve.BND, "GetBoundaries"), (ngsolve.BBND, "GetBBoundaries"),
         (ngsolve.BBBND, "GetBBBoundaries"))


def tally(mesh, frame: int, promised: dict, regions: dict | None = None) -> dict[str, tuple[list[str], int]]:
    """Each promised group NGSolve's ``mesh`` holds — its regions, ``regions``' for it where given, else
    its own name, those NGSolve lists at the group's dimension — with those regions and its number of
    elements there; a group none of whose regions NGSolve lists left out."""
    out, counted = {}, {}
    for name, d in sorted(promised.items()):
        kind, listing = KINDS[frame - d]
        if kind not in counted:
            counted[kind] = collections.Counter(e.mat for e in mesh.Elements(kind))
        listed = set(getattr(mesh, listing)())
        held = [r for r in (regions or {}).get(name, [name]) if r in listed]
        if held:
            out[name] = (held, sum(counted[kind][r] for r in held))
    return out
