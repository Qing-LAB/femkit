"""The mesh stage's check (geometry.md § 5; workflow.md § 2.1), one program for every mesher, run
after it in the environment that provides it:

    python check_mesh.py RECIPE REGIONS CHECKED OUTPUTS MESH

A program run in the stage's job with `documents.py` beside it (framework.md § 1): it imports the
standard library and `documents` only, so it runs in every mesher's environment and opens no
mesh. The mesher listed its groups, in its own library, in the region map.

RECIPE is the `recipe` document the stage was handed, which names the promised groups; REGIONS
the mesher's region map, a `regions` document; MESH the mesh it maps. The check holds the region
map to the promised groups and writes its two records (`documents.judged`): its verdict, CHECKED,
a `checked` document, and, when it passed, OUTPUTS, an `outputs` document holding the SHA-256 of
REGIONS and of MESH (jobs.md § 2).

It refuses the mesh when a promised group is missing from the region map, is there at another
dimension than its promised one, or holds no element, naming each such group. It also refuses a
MESH that is not there. It does not judge the mesh's elements: the mesher does that (geometry.md
§ 5).

It exits 0 when it passed, otherwise 1, its last line the reason. A RECIPE or REGIONS not of its
shape fails it with that reason, exit 2, and a call naming no CHECKED exits 2, writing nothing.
What a recipe's value may be is `project check`'s (geometry.md § 6); this program checks only the
documents' shapes.
"""

import os
import sys

import documents

USAGE = "usage: python check_mesh.py RECIPE REGIONS CHECKED OUTPUTS MESH"


def main(argv: list[str]) -> int:
    if len(argv) != 5:
        return documents.stop(USAGE, 2)
    recipe_file, regions_file, checked, outputs, mesh = argv
    try:
        recipe = documents.read(recipe_file, "recipe")
        regions = documents.read(regions_file, "regions")
    except documents.Malformed as exc:
        documents.judged(checked, outputs, str(exc), [])
        return documents.stop(str(exc), 2)
    problems = judge(recipe["groups"], regions)
    if not os.path.isfile(mesh):
        problems.append(f"the mesher wrote no {os.path.basename(mesh)}")
    reason = "; ".join(problems) or None
    documents.judged(checked, outputs, reason, [regions_file, mesh])
    return 0 if reason is None else documents.stop(reason)


def judge(promised: dict, regions: dict) -> list[str]:
    """What does not hold of the region map against the promised groups (geometry.md § 5), each
    naming its group: every promised group is in it, at its dimension, holding elements."""
    problems = []
    mapped = regions["groups"]
    for name, dimension in promised.items():
        row = mapped.get(name)
        if row is None:
            problems.append(f"`{name}` is promised and not in the mesh")
        elif row["dimension"] != dimension:
            problems.append(f"`{name}` is a group of dimension {row['dimension']} in the mesh; its contract promises "
                            f"{dimension}")
        elif row["elements"] == 0:
            problems.append(f"`{name}` holds no element of the mesh")
    return problems


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
