# The functions that compute this part's observables (manual: 3 · Write each part). Each takes
# one argument, `case`: its solve's finished run, `case.run`; the definitions its `takes` names,
# `case.defs.<name>`, in SI units; its groups, `case.groups.<name>`, each with its regions in the
# mesh; and `case.study` and `case.engine`. It returns a number, in SI units. femkit runs this
# file after each case's solve, in the `postprocess` environment. Reading each layer's energy
# from the solve is not written yet, so each function says what it would read and computes nothing.


def energy_low(case):
    """The field's energy in the first layer, per metre of depth."""
    regions = case.groups.low.regions                             # the engine's own IDs of `low` in the case's mesh
    raise NotImplementedError(f"the energy in the regions {regions} is read from the solve's output, which this function does not read yet")


def energy_high(case):
    """The field's energy in the second layer, per metre of depth."""
    regions = case.groups.high.regions                            # the engine's own IDs of `high` in the case's mesh
    raise NotImplementedError(f"the energy in the regions {regions} is read from the solve's output, which this function does not read yet")
