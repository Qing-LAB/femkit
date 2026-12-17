# The functions that compute this part's observables (manual: 3 · Write each part). Each takes
# one argument, `case`: its solve's finished run, `case.run`, and `case.study`. It reads every other
# value through `defs`: the project's definitions, `defs.<name>`, in SI units. It returns a number,
# in SI units. femkit runs this file after each case's solve, through its observe program, in the
# `postprocess` environment; your own editor completes `defs.` names with the folder `femkit project
# stubs` writes, `.femkit/python`, on its path. Reading the potential from the solve is not written
# yet, so each function says what it would read and computes nothing.

import project.definitions as defs


def potential_low(case):
    """The potential halfway through the first layer, halfway up."""
    x, y = defs.interface / 2, defs.height / 2                    # in metres
    raise NotImplementedError(f"the potential at ({x} m, {y} m) is read from the solve's output, which this function does not read yet")


def potential_middle(case):
    """The potential on the interface, halfway up."""
    x, y = defs.interface, defs.height / 2                        # in metres
    raise NotImplementedError(f"the potential at ({x} m, {y} m) is read from the solve's output, which this function does not read yet")


def potential_high(case):
    """The potential halfway through the second layer, halfway up."""
    x, y = (defs.interface + defs.length) / 2, defs.height / 2   # in metres
    raise NotImplementedError(f"the potential at ({x} m, {y} m) is read from the solve's output, which this function does not read yet")
