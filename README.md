<p align="center">
  <img src="docs/assets/femkit.svg" alt="femkit" width="128">
</p>

<h1 align="center">femkit</h1>

<p align="center"><b>Reproducible finite-element studies with Elmer and NGSolve, on a workstation or an HPC cluster.</b></p>

**Role:** guide
**Status:** current; what is not built yet is marked so
**Authority:** orientation only; [`PROJECT_CONTRACT.md`](PROJECT_CONTRACT.md)
says which document governs what

## What femkit does

- **Builds each solver from pinned sources, in its own environment.** Elmer and
  Netgen/NGSolve each get a conda environment with their own compilers and
  build tools. Before any source is downloaded, femkit proves that toolchain on
  your machine: a trivial program in each language compiles, links and runs,
  and an MPI program runs on two ranks.
- **Proves an install with numbers.** An environment is `ready` only when its
  checks — bounded calculations with known answers — come out within their
  tolerances, on that machine.
- **Keeps CPU and GPU builds apart.** `ngsolve`, `elmer`, `gmsh` — where
  geometry scripts run — `model_prep` — where your `definitions.py` runs — and
  `postprocess` — where your observables scripts run — are the defaults;
  `ngsolve-cuda` and `elmer-cuda` are built only when asked for.
- **Knows the machine it is on.** A probe records the workstation or cluster —
  scheduler, partitions, limits, GPUs — once, and jobs are prepared against that
  record.
- **Writes everything down.** The model, the generated solver input, the run
  and the parsed results are separate files; every operation shows its plan
  before it acts and keeps a log.

Its first scientific use is frequency-domain electromagnetics of nanogaps.

**Works today:**

- installing and proving the solvers (`env bootstrap`, `doctor`, `env …`,
  `job probe`), and the web page's developer tools only when asked
  (`--with-dev-tools`);
- femkit's demos in your projects root, ready to open, check and run
  (`project demos`);
- projects started from templates or from one of yours, written in your own
  editor or in the web page's, which shows what a change does before it
  saves it, and checked (`project new`, `list`, `check`, `graph`);
- a project renamed, moved to a trash and back, or taken elsewhere as one zip
  (`project rename`, `remove`, `restore`, `archive`), and a file sent into
  one from the web page;
- a project's shared values as definitions: typed numbers with units, and
  Python functions in `definitions.py` for what you calculate, run in
  femkit's `model_prep` environment;
- studies that name no engine: the engine is chosen when a study is
  prepped, `study prep --engine`, which checks that its plan makes the
  study's mesh;
- observables parts reading the studies, each observable computed by your
  function in `observe.py`, read and checked before anything runs;
- studies prepped in one step for Elmer or NGSolve: the cases, every stage
  that meshes, solves and observes them, each solve's input with where each
  value comes from, and the jobs that run them — the geometry job and one
  for each case, its loop inside its solve — planned whole before anything
  is written (`study list`, `prep`, `flow`; `case list`, `show`);
- each case's observables shown (`result show`);
- materials as values, tables and dispersion formulas, your global library,
  and imports from refractiveindex.info (`material import`);
- the jobs prep wrote, run on this workstation (`job launch`, `status`,
  `list`, `cancel`), or by `bash job.sh` in a job's folder, with or without
  femkit installed;
- the web page's look made your own (`theme.toml`, `config theme`).

**Not built yet** ([`docs/plans/plan.md`](docs/plans/plan.md)): comparing
two engines' solves; matching a study against an engine's proven abilities;
one job for each case, run by `bash job.sh` in its folder with no femkit
installed; sending jobs through SLURM.

## Start here

femkit runs from this checkout and is never installed into Python. The
[user manual](docs/manual/README.md) opens with Get started: from a fresh
machine to a solved demo and the web page in eight steps, each naming the
chapter that explains it. Its chapters cover the rest, every step an example
of what you type and what femkit prints.

## Where to read next

- [`docs/manual/`](docs/manual/README.md) — the user manual: install, start a
  project, write and check it, studies and cases, materials, and running a
  study.
- [`docs/design.md`](docs/design.md) — what femkit is for, and the values behind it.
- [`docs/contracts/`](docs/contracts/) — the design, one contract per package.
- [`docs/README.md`](docs/README.md) — every document, one line each.
- [`PROJECT_CONTRACT.md`](PROJECT_CONTRACT.md) — which document wins, and where
  each file belongs.
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — where a contributor starts.

## License

BSD 3-Clause; see [`LICENSE`](LICENSE).
