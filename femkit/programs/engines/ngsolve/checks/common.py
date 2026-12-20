"""What every NGSolve check program shares: MPI and thread start-up, the free-equation residual."""

from __future__ import annotations

import math

# First: mpi4py starts MPI as it is imported, which must happen before any Netgen or NGSolve call, a
# serial mesh included, in an MPI-enabled build; every check imports this module before Netgen.
from mpi4py.MPI import COMM_WORLD
import netgen
import ngsolve


def start(threads: int):
    """NGSolve with ``threads``, the check's own (its `{threads}`), MPI started as this module was
    imported. Returns the communicator."""
    ngsolve.SetNumThreads(threads)
    return COMM_WORLD


def versions() -> dict[str, str]:
    return {"ngsolve": ngsolve.__version__, "netgen": getattr(netgen, "__version__", "")}


def projected(vector, freedofs):
    result = vector.CreateVector()
    result.data = vector
    ngsolve.Projector(freedofs, True).Project(result)
    return result


def relative_residual(matrix, solution, load, freedofs) -> float:
    """||P(A x - b)|| / ||P b|| over the free degrees of freedom; MPI-aware through NGSolve's vectors."""
    residual = load.CreateVector()
    residual.data = matrix * solution - load
    numerator, denominator = ngsolve.Norm(projected(residual, freedofs)), ngsolve.Norm(projected(load, freedofs))
    if not (math.isfinite(denominator) and denominator > 0):
        raise ValueError("the free-equation load norm is not finite and positive")
    ratio = numerator / denominator
    if not math.isfinite(ratio):
        raise ValueError("the relative residual is not finite")
    return ratio
