# The functions that compute this part's observables (manual: 3 · Write each part). Each takes
# one argument, `case` — the folder of the case's finished solve run, `case.run`; the definitions
# its `takes` names, `case.defs.<name>`, in SI units; the groups it names, `case.groups.<name>`,
# each with its regions in the case's mesh; the study and the engine whose solve it reads,
# `case.study` and `case.engine` — and returns a number of its type, in SI units. This file holds
# functions alone. femkit runs it after each case's solve, in its postprocess environment, as a
# stage of its own. Reading each layer's energy from the solve's output is not written here yet,
# so each function says what it would read and computes nothing.


def energy_low(case):
    """The field's energy in the first layer, per metre of depth."""
    regions = case.groups.low.regions                             # the engine's own IDs of `low` in the case's mesh
    raise NotImplementedError(f"the energy in the regions {regions} is read from the solve's output, which this function does not read yet")


def energy_high(case):
    """The field's energy in the second layer, per metre of depth."""
    regions = case.groups.high.regions                            # the engine's own IDs of `high` in the case's mesh
    raise NotImplementedError(f"the energy in the regions {regions} is read from the solve's output, which this function does not read yet")
