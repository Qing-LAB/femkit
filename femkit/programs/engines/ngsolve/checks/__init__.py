"""NGSolve check programs, run inside the environment, each by its key in
`programs.toml`: ``python -P -m femkit.programs.engines.ngsolve.checks.<name> WORK [...]
THREADS``, THREADS the check's own (`{threads}`).

Each writes the common summary; the environment's `[[checks]]`
state what its numbers must be.
"""
