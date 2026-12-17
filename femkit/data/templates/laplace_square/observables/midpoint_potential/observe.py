# The functions that compute this part's observables (manual: 3 · Write each part). Each takes
# one argument, `case`: its solve's finished run, `case.run`; the solve's results its `takes`
# names, `case.forms["<form>"]`, each a file; and `case.study`. It reads every other value through
# `defs`: the project's definitions, `defs.<name>`, in SI units, the groups, the materials, and what
# the engine was given, `defs.engine`. It returns a number, in SI units. femkit runs this file after
# each case's solve, through its observe program, in the `postprocess` environment. Your own editor
# completes `defs.` names with the folder `femkit project stubs` writes, `.femkit/python`, on its path.

import numpy
import xarray
from scipy.interpolate import griddata

import project.definitions as defs


def potential_centre(case):
    """The potential at the square's centre: half the bias, exactly, at any mesh."""
    centre = defs.side / 2                                        # the centre's x and y, in metres
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        points = numpy.column_stack([nodes["x"].values, nodes["y"].values])
        potential = nodes["potential"].values
    # Linear interpolation over the nodes: exact for the potential, which is linear in x here.
    return float(griddata(points, potential, [(centre, centre)], method="linear")[0])
