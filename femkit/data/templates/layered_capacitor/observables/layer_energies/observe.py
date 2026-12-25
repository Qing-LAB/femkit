# The functions that compute this part's observables (manual: 3 · Write each part). Each takes
# one argument, `case`: its solve's finished run, `case.run`; the solve's results its `takes`
# names, `case.forms["<form>"]`, each a file; and `case.study`. It reads every other value through
# `defs`: the formulation's constants, `defs.constants.<name>`, in SI units; each group's own name,
# `defs.groups.<name>.name`, which the solve's values at its nodes name the nodes' groups by, and
# the material that fills it, `defs.groups.<name>.material`; and that material's properties,
# `defs.materials[<material>].<property>`, in SI units, a table read by a key as by a name. It
# returns a number, in SI units. femkit runs this file after each case's solve, through its observe
# program, in the `postprocess` environment. Your own editor completes `defs.` names with the folder
# `femkit project stubs` writes, `.femkit/python`, on its path.

import numpy
import xarray
from scipy.spatial import Delaunay

import project.definitions as defs


def energy_low(case):
    """The field's energy in the first layer, per metre of depth."""
    material = defs.materials[defs.groups.low.material]           # the material that fills `low`
    epsilon = defs.constants.vacuum_permittivity * material.relative_permittivity
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        return energy_in(nodes, defs.groups.low.name, epsilon)    # in J/m, as declared


def energy_high(case):
    """The field's energy in the second layer, per metre of depth."""
    material = defs.materials[defs.groups.high.material]          # the material that fills `high`
    epsilon = defs.constants.vacuum_permittivity * material.relative_permittivity
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        return energy_in(nodes, defs.groups.high.name, epsilon)   # in J/m, as declared


def energy_in(nodes, group, epsilon):
    """½ ε |∇φ|² summed over triangles built from the nodes of one layer, `group`, in J/m. Exact
    here: the potential is linear in each layer, and the triangles fill the layer's outline, a
    rectangle, since its nodes include those on its sides."""
    inside = nodes["in_group"].sel(group=group).values.astype(bool)
    points = numpy.column_stack([nodes["x"].values[inside], nodes["y"].values[inside]])
    potential = nodes["potential"].values[inside]
    corners = Delaunay(points).simplices                          # each triangle's three nodes
    sides = points[corners[:, 1:]] - points[corners[:, :1]]       # its two sides from its first node
    rises = potential[corners[:, 1:]] - potential[corners[:, :1]] # the potential's rise along each
    field = numpy.linalg.solve(sides, rises[:, :, None])[:, :, 0] # ∇φ, constant in each triangle
    area = numpy.abs(numpy.linalg.det(sides)) / 2
    return float(numpy.sum(epsilon / 2 * numpy.sum(field ** 2, axis=1) * area))
