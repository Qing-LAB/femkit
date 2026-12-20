"""NGSolve check programs, run inside the environment, each by its key in `programs.toml`
(envs.md §§ 5.2, 6.2): ``python -P -m femkit.programs.engines.ngsolve.checks.<name> WORK [...] THREADS``,
THREADS the check's own (`{threads}`).

Each writes the common summary (envs.md § 6.4); the environment's
`[[checks]]` state what its numbers must be.
"""
