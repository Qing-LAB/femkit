# The functions that compute this part's observables (manual: 3 · Write each part). Each takes
# one argument, `case`: its solve's finished run, `case.run`; the definitions its `takes` names,
# `case.defs.<name>`, in SI units; its groups, `case.groups.<name>`; the solve's results it
# names, `case.forms["<form>"]`, each a file; and `case.study` and `case.engine`. It returns a
# number, in SI units. femkit runs this file after each case's solve, in the `postprocess`
# environment.

import numpy
import xarray
from scipy.interpolate import griddata


def potential_centre(case):
    """The potential at the square's centre: half the bias, exactly, at any mesh."""
    centre = case.defs.side / 2                                   # the centre's x and y, in metres
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        points = numpy.column_stack([nodes["x"].values, nodes["y"].values])
        potential = nodes["potential"].values
    # Linear interpolation over the nodes: exact for the potential, which is linear in x here.
    return float(griddata(points, potential, [(centre, centre)], method="linear")[0])
