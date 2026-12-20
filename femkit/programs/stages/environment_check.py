"""The `gmsh` environment's own check (envs.md §§ 3.6, 6.3), a command check run inside it:

    python -P -m femkit.programs.stages.environment_check WORK

It proves the environment's own tool, Gmsh with its Python module, as the earlier tool's checks do:
it builds a unit square with Gmsh's own Python module, names four groups on it — the square, its
left side, its right side, and its top and bottom together — meshes it in two dimensions, and
counts the groups that hold elements of the mesh. No program of femkit's stages runs here, and no
template is read: those are proven by the test tiers (testing.md § 1). It writes the common summary,
read by the generic `summary` reader (envs.md § 6.4):

- `regions`: the groups that hold elements of the mesh — four, where Gmsh meshed every one.

Its time limit is its check's, stated once in the environment's file.
"""

from __future__ import annotations

import sys
from pathlib import Path

from femkit.programs import summary

#: The square's corners, counter-clockwise from the origin, and its sides between them, in order:
#: bottom, right, top, left — each by its place in this list, its tag in Gmsh's built-in kernel.
CORNERS = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
#: The groups named on it, each with its dimension and the sides it holds; the square itself, 2.
GROUPS = {"domain": (2, ()), "left": (1, (4,)), "right": (1, (2,)), "sides": (1, (1, 3))}
#: The largest element's size: a few elements across the square, enough for every group to hold some.
SIZE = 0.25


def regions() -> int:
    """How many of the square's groups hold elements once Gmsh meshed it."""
    import gmsh  # the environment's own

    gmsh.model.add("square")
    for x, y in CORNERS:
        gmsh.model.geo.addPoint(x, y, 0.0, SIZE)
    sides = [gmsh.model.geo.addLine(i + 1, (i + 1) % len(CORNERS) + 1) for i in range(len(CORNERS))]
    square = gmsh.model.geo.addPlaneSurface([gmsh.model.geo.addCurveLoop(sides)])
    gmsh.model.geo.synchronize()
    for name, (dimension, held) in GROUPS.items():
        gmsh.model.setPhysicalName(dimension, gmsh.model.addPhysicalGroup(dimension, list(held) or [square]), name)
    gmsh.model.mesh.generate(2)
    return sum(1 for dimension, tag in gmsh.model.getPhysicalGroups()
               if any(len(tags) for entity in gmsh.model.getEntitiesForPhysicalGroup(dimension, tag)
                      for tags in gmsh.model.mesh.getElements(dimension, entity)[1]))


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: python -P -m femkit.programs.stages.environment_check WORK", file=sys.stderr)
        return 2
    import gmsh  # the environment's own, the version this check ran

    gmsh.initialize(readConfigFiles=False)   # Gmsh as it ships: no settings file of yours read
    try:
        found = regions()
    finally:
        gmsh.finalize()
    summary.write(Path(argv[0]), {"regions": found}, {"gmsh": gmsh.__version__})
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
