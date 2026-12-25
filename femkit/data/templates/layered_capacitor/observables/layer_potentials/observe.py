# The functions that compute this part's observables (manual: 3 · Write each part). Each takes
# one argument, `case`: its solve's finished run, `case.run`; the solve's results its `takes`
# names, `case.forms["<form>"]`, each a file; and `case.study`. It reads every other value through
# `defs`: the project's definitions, `defs.<name>`, in SI units, and each group's own name,
# `defs.groups.<name>.name`, which the solve's values at its nodes name the nodes' groups by. It
# returns a number, in SI units. femkit runs this file after each case's solve, through its observe
# program, in the `postprocess` environment. Your own editor completes `defs.` names with the folder
# `femkit project stubs` writes, `.femkit/python`, on its path.

import numpy
import xarray
from scipy.interpolate import griddata

import project.definitions as defs


def potential_low(case):
    """The potential halfway through the first layer, halfway up."""
    x, y = defs.interface / 2, defs.height / 2                    # in metres
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        return potential_in(nodes, defs.groups.low.name, x, y)    # in V, as declared


def potential_middle(case):
    """The potential on the interface, halfway up."""
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        on = nodes["in_group"].sel(group=defs.groups.middle.name).values.astype(bool)
        y, potential = nodes["y"].values[on], nodes["potential"].values[on]
    # The interface runs up the slab at x = interface: linear interpolation between its own nodes,
    # in the order they lie along it.
    along = numpy.argsort(y)
    return float(numpy.interp(defs.height / 2, y[along], potential[along]))  # in V, as declared


def potential_high(case):
    """The potential halfway through the second layer, halfway up."""
    x, y = (defs.interface + defs.length) / 2, defs.height / 2   # in metres
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        return potential_in(nodes, defs.groups.high.name, x, y)   # in V, as declared


def potential_in(nodes, group, x, y):
    """The potential at (x, y), in V, by linear interpolation over the nodes of one layer alone,
    `group`: exact, since the potential is linear in each layer. Over every node, the triangles
    between them could cross the interface, where the field changes."""
    inside = nodes["in_group"].sel(group=group).values.astype(bool)
    points = numpy.column_stack([nodes["x"].values[inside], nodes["y"].values[inside]])
    potential = nodes["potential"].values[inside]
    return float(griddata(points, potential, [(x, y)], method="linear")[0])
