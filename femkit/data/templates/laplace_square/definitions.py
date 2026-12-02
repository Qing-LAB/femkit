# The functions that compute this project's computed definitions (manual: 3 · Write each part).
# A definition in project.toml names its function, `function = "<name>"`. A function takes no
# arguments, reads the other definitions as `defs.<name>`, and returns its value: all in SI units,
# angles in degrees. This file holds imports and functions only; femkit runs it in the
# `model_prep` environment.

import numpy as np
from scipy import constants
import project.definitions as defs          # femkit's: every definition, constant or computed
