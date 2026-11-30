# The functions that compute this part's observables (manual: 3 · Write each part). Each takes one
# argument, `case` — the folder of the case's finished solve run, `case.run`; the definitions its
# `takes` names, `case.defs.<name>`, in SI units; the groups it names, `case.groups.<name>`; the
# standard forms it names, `case.forms["<form>"]`, each a file; the study and the engine whose
# solve it reads, `case.study` and `case.engine` — and returns a number of its type, in SI units.
# This file holds functions alone. femkit runs it after each case's solve, in its postprocess
# environment, as a stage of its own.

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
