"""The pass-through, the `given` mesher's program (workflow.md § 2.3; geometry.md § 3; mesh.md § 2), in the
`gmsh` environment:

    python pass_mesh.py GIVEN RECIPE MESH REGIONS

A program run in the stage's job with `documents.py` and the message renderer, `sentence.py`, travelling
with it (framework.md § 1): it imports the
standard library, Gmsh's Python module and `documents` only.

GIVEN is the mesh the component's script wrote, `mesh.msh`, which its contract declares
(`[outputs] mesh`); RECIPE the `recipe` document the mesh stage is handed, whose promised groups,
each with its dimension, are the ones it maps — never the geometry's `groups.json` (geometry.md
§ 5). The program passes GIVEN on unchanged as MESH — its bytes copied to a name beside MESH
and renamed in whole — and writes REGIONS, a `regions` document, the region map, in the one shape
every mesher's is (`documents.py`; mesh.md § 2). For each promised group that the mesh holds
at its promised dimension, the map gives the number of elements of that dimension. The one mesh
check reads the map (`check_mesh.py`).

It exits 0 when MESH and REGIONS are written; 1 when GIVEN is not there or does not open in Gmsh,
its last line the reason; 2 for a malformed call or RECIPE.
"""

import os
import shutil
import sys

import gmsh

from femkit.core.sentence import Sentence, say
from femkit.programs import documents


def main(argv: list[str]) -> int:
    if len(argv) != 4:
        return documents.stop(say("usage: {usage}", usage="python pass_mesh.py GIVEN RECIPE MESH REGIONS"), 2)
    given, recipe_file, mesh_file, regions_file = argv
    try:
        promised = documents.read(recipe_file, documents.RECIPE)["groups"]
    except documents.Malformed as exc:
        return documents.stop(exc.sentence, 2)
    if not os.path.isfile(given):
        return documents.stop(say("the script wrote no {file}", file=os.path.basename(given)))

    # No option file of the person's is read, so what is read depends on the mesh alone; Gmsh's
    # messages go to the run's log.
    gmsh.initialize(readConfigFiles=False)
    try:
        gmsh.option.setNumber("General.Terminal", 1)
        try:
            gmsh.open(given)
        except Exception as exc:
            return documents.stop(say("{file} does not open in Gmsh: {why}", file=os.path.basename(given),
                                      why=Sentence.plain(str(exc))))
        mapped = regions(promised)
    finally:
        gmsh.finalize()

    part = os.path.join(os.path.dirname(os.path.abspath(mesh_file)), f".{os.path.basename(mesh_file)}.part")
    shutil.copyfile(given, part)
    os.replace(part, mesh_file)
    documents.write(regions_file, documents.REGIONS, documents.make(documents.REGIONS, groups=mapped))
    return 0


def regions(promised: dict) -> dict:
    """Each promised group — by its name, with its dimension, as the recipe document holds it — the
    open mesh holds at its promised dimension, with its number of elements."""
    located: dict[str, list[int]] = {}
    for d, tag in gmsh.model.getPhysicalGroups():
        name = gmsh.model.getPhysicalName(d, tag)
        if promised.get(name) == d:
            located.setdefault(name, []).extend(int(e) for e in gmsh.model.getEntitiesForPhysicalGroup(d, tag))
    out = {}
    for name, entities in sorted(located.items()):
        d = promised[name]
        out[name] = {"dimension": d,
                     "elements": sum(len(ts) for e in entities for ts in gmsh.model.mesh.getElements(d, e)[1])}
    return out


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
