"""The Laplace square (manual: 3 · Write each part): a square of side `side` in the x-y plane,
its lower-left corner at the frame's origin, with the groups component.toml promises: the body
`domain`, and its sides `left` (x = 0), `right` (x = side) and `sides` (the top and the bottom).

femkit runs it through its geometry program, which hands it the case's values under `defs` and
OUTPUT, the file to write the geometry to, in the format its extension names. It reads the square's
side as `defs.frame.side`, in the frame's unit (metres here). The script builds the shapes and names
the groups; femkit meshes them next. To run it by hand, run it in its stage's folder, in its stage's
environment, entered as its run script enters it (`bash run.sh --dry-run` there prints how), with
`<project>/.femkit/python`, which `femkit project stubs` writes, on Python's path. `bash run.sh` stays
the one way to run the stage again.
"""

import sys

import gmsh

import project.definitions as defs


def main(output: str) -> None:
    side = defs.frame.side
    if not side > 0:
        sys.exit(f"the square's side must be positive, not {side}")

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 1)   # Gmsh's messages into the run's log
        gmsh.model.add("square")
        square = gmsh.model.occ.addRectangle(0, 0, 0, side, side)
        gmsh.model.occ.synchronize()

        # Each side of the square is told apart by where its middle lies.
        near = side / 1000
        left, right, sides = [], [], []
        for _, curve in gmsh.model.getBoundary([(2, square)], combined=False, oriented=False):
            x, _, _ = gmsh.model.occ.getCenterOfMass(1, curve)
            if abs(x) < near:
                left.append(curve)
            elif abs(x - side) < near:
                right.append(curve)
            else:
                sides.append(curve)

        name(2, [square], "domain")
        name(1, left, "left")
        name(1, right, "right")
        name(1, sides, "sides")

        gmsh.write(output)
    finally:
        gmsh.finalize()


def name(dimension: int, tags: list[int], group: str) -> None:
    """One named group — in Gmsh's terms, a physical group with its name."""
    tag = gmsh.model.addPhysicalGroup(dimension, sorted(tags))
    gmsh.model.setPhysicalName(dimension, tag, group)


if __name__ == "__main__":
    main(sys.argv[1])
