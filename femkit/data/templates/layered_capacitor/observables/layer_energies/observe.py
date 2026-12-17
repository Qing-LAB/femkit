# The functions that compute this part's observables (manual: 3 · Write each part). Each takes
# one argument, `case`: its solve's finished run, `case.run`, and `case.study`. It reads every other
# value through `defs`: each group in the engine's mesh, `defs.engine.groups.<name>`, with its
# regions there. It returns a number, in SI units. femkit runs this file after each case's solve,
# through its observe program, in the `postprocess` environment; run by hand, it needs the module
# `femkit project stubs` writes, which is not built yet. Reading each layer's energy from the solve
# is not written yet, so each function says what it would read and computes nothing.

import project.definitions as defs


def energy_low(case):
    """The field's energy in the first layer, per metre of depth."""
    regions = defs.engine.groups.low.regions                      # the engine's own IDs of `low` in the case's mesh
    raise NotImplementedError(f"the energy in the regions {regions} is read from the solve's output, which this function does not read yet")


def energy_high(case):
    """The field's energy in the second layer, per metre of depth."""
    regions = defs.engine.groups.high.regions                     # the engine's own IDs of `high` in the case's mesh
    raise NotImplementedError(f"the energy in the regions {regions} is read from the solve's output, which this function does not read yet")
