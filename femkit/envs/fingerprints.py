"""The two fingerprints (envs.md § 6.1): what was built, and what was checked."""

from __future__ import annotations

from femkit.core import persist
from femkit.definitions.models import ControlDefinition, EnvironmentDefinition


def install(env: EnvironmentDefinition, control: ControlDefinition, cuda_architectures: list[str] | None,
            manager_kind: str) -> str:
    """Packages, sources and builds; the channels, and the Python minor when it provides Python —
    every fact its create's constraints are made of; CUDA targets when a build needs them; the
    manager kind. Never an opt-in record, which a plain install leaves out (envs.md § 3.7):
    the packages are the plain install's, so an environment declaring none is fingerprinted as it
    was before records could be opt-in. The libraries taken as its MPI's build are among its
    `conda` constraints, as the catalogue builds it (envs.md § 3.3), so their own list is
    left out, and an environment on no MPI is fingerprinted as before it could name one."""
    needs_cuda = any(b.cuda_architectures for b in env.builds)
    return persist.canonical_sha256({
        "packages": env.packages.plain.model_dump(mode="json", exclude={"mpi"}),
        "sources": [s.model_dump(mode="json") for s in env.sources],
        "builds": [b.model_dump(mode="json") for b in env.builds],
        "python": control.python_minor if env.holds_python else None,
        "channels": control.channels,
        "cuda_architectures": sorted(cuda_architectures or []) if needs_cuda else None,
        "manager": manager_kind,
    })


def check(env: EnvironmentDefinition, code: dict[str, str]) -> str:
    """The checks and agreements, the thread and fixed variables, and ``code``: each file of what
    runs the checks, what they run and what reads them, by its path, with its SHA-256; and, for an
    environment on MPI, its MPI's launch line, which starts each `command` check on several ranks
    (envs.md § 3.3), so an environment on no MPI is fingerprinted as before it could name one."""
    return persist.canonical_sha256({
        "checks": [c.model_dump(mode="json") for c in env.checks],
        "agreements": {k: v.model_dump(mode="json") for k, v in env.agreements.items()},
        "thread_variables": env.thread_variables,
        "fixed_variables": env.fixed_variables,
        "code": code,
        **({"launch": env.toolchain.mpi.launch} if env.on_mpi else {}),
    })
