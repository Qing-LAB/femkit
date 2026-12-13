"""The two fingerprints (envs.md § 6.1): what was built, and what was checked."""

from __future__ import annotations

from collections.abc import Mapping

from femkit.core import persist
from femkit.definitions.models import RUNS, ControlDefinition, EnvironmentDefinition
from femkit.definitions.programs import Program, reached


def install(env: EnvironmentDefinition, control: ControlDefinition, cuda_architectures: list[str] | None,
            manager_kind: str) -> str:
    """Packages, sources and builds; the channels, and the Python minor when it provides Python —
    every fact its create's constraints are made of; CUDA targets when a build needs them; the
    manager kind. The packages are the plain install's: never an opt-in record (envs.md § 3.7).
    The libraries taken as its MPI's build are among its `conda` constraints, as the catalogue
    builds it (envs.md § 3.3), so their own list is left out."""
    needs_cuda = any(b.cuda_architectures for b in env.builds)
    return persist.canonical_sha256({
        "packages": env.packages.plain.model_dump(mode="json", exclude={"mpi", "includes"}),
        "sources": [s.model_dump(mode="json") for s in env.sources],
        "builds": [b.model_dump(mode="json") for b in env.builds],
        "python": control.python_minor if env.holds_python else None,
        "channels": control.channels,
        "cuda_architectures": sorted(cuda_architectures or []) if needs_cuda else None,
        "manager": manager_kind,
    })


def check(env: EnvironmentDefinition, programs: Mapping[str, Program]) -> str:
    """The checks and agreements, the thread and fixed variables; its MPI's launch line, which
    starts each `command` check on several ranks (envs.md § 3.3), null where it runs on no MPI; and
    each command check's program's chain, as its entry in ``programs``, `programs.toml`, declares
    it (`programs.reached`): each file by its path, with the SHA-256 its version states. Nothing more
    of femkit's code (envs.md § 6.1)."""
    named = [c.run[RUNS] for c in env.checks if c.kind == "command" and c.run]
    return persist.canonical_sha256({
        "checks": [c.model_dump(mode="json") for c in env.checks],
        "agreements": {k: v.model_dump(mode="json") for k, v in env.agreements.items()},
        "thread_variables": env.thread_variables,
        "fixed_variables": env.fixed_variables,
        "chain": {path: programs[path].version.sha256 for path in reached(programs, named)},
        "launch": env.toolchain.mpi.launch if env.on_mpi else None,
    })
