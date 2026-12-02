# The functions that compute this part's observables (manual: 3 · Write each part). Each takes
# one argument, `case`: its solve's finished run, `case.run`; the definitions its `takes` names,
# `case.defs.<name>`, in SI units; its groups, `case.groups.<name>`, each with its regions in the
# mesh; and `case.study` and `case.engine`. It returns a number, in SI units. femkit runs this
# file after each case's solve, in the `postprocess` environment. Reading the potential from the
# solve is not written yet, so each function says what it would read and computes nothing.


def potential_low(case):
    """The potential halfway through the first layer, halfway up."""
    x, y = case.defs.interface / 2, case.defs.height / 2          # in metres
    raise NotImplementedError(f"the potential at ({x} m, {y} m) is read from the solve's output, which this function does not read yet")


def potential_middle(case):
    """The potential on the interface, halfway up."""
    x, y = case.defs.interface, case.defs.height / 2              # in metres
    raise NotImplementedError(f"the potential at ({x} m, {y} m) is read from the solve's output, which this function does not read yet")


def potential_high(case):
    """The potential halfway through the second layer, halfway up."""
    x, y = (case.defs.interface + case.defs.length) / 2, case.defs.height / 2   # in metres
    raise NotImplementedError(f"the potential at ({x} m, {y} m) is read from the solve's output, which this function does not read yet")
