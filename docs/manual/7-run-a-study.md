# 7 · Run a study

**Role:** manual
**Status:** current; what is not built yet is marked so
**Authority:** none of its own: it shows what femkit does, and the basic
tests run each example and hold it to what femkit prints

Once a study's cases are written (chapter 5), femkit makes what each case
needs, in the engine you choose: its **geometry**, built by your
component's script; its **mesh**, made from that geometry the way the
engine's **route** says; its **solve**; the engine's **read** of what the
solve wrote, into the one standard form every engine gives; and its
**observables**, computed by your `observe.py` from that form. Each of these
is a **stage**: one piece of a case's sequence, which runs one tool in a
folder of its own, its **stage folder**, under the project's
`runs/<study>/<machine>/`, kept with everything it made. Each runs in the
environment one table femkit ships says its tool runs in
(`femkit/data/jobs/tools.toml`): in Elmer, the geometry and Gmsh's mesh in `gmsh`,
ElmerGrid's conversion and the solve in `elmer`, the read and the
observables in `postprocess`; NGSolve's are below. The geometry is built
once for every engine; everything after it is the engine's own, so solving
in a second engine never touches the first one's stages, and nothing one
study changes ever reaches another.

```mermaid
flowchart LR
    C["a case of potential_distribution:<br/>size = 0.1 m"] --> GE["geometry<br/>(gmsh)"]
    GE --> ME["mesh<br/>(Gmsh, in gmsh)"]
    ME --> CO["conversion<br/>(ElmerGrid, in elmer)"]
    CO --> SO["solve<br/>(Elmer, in elmer)"]
    SO --> RE["read<br/>(Elmer's parser, in postprocess)"]
    RE --> OB["observables<br/>(observe.py, in postprocess)"]
```

Two commands set this up, and the study's jobs run it:

- `study prep --engine elmer` gets a study ready to run, in one step: it
  works out every value, writes the cases, writes each stage the engine's
  route composes for a machine, prepares each to run, and writes the
  study's **jobs**, each in a **job folder** under
  `runs/<study>/<machine>/jobs/`, each asking what its stages ask
  together of the study's resource tables (chapter 3): the **geometry
  job**, `geometry`, which makes the study's geometries, shared by every
  case and every engine; and one job for each case, named by the case's
  values and the engine — `size-0.1m-elmer` — which runs that case's mesh,
  conversion, solve, read and observe stages, one after another. It plans
  all of it first and writes nothing if any of it is refused; `--dry-run` shows
  the whole plan and writes nothing. An engine whose route cannot make the
  study's mesh is refused at once, the error at the study's `mesh`
  (chapter 3). What the engine does not take of a line you wrote is said
  as a note, and the rest written: a line it writes another way,
  `approximated`, or leaves out, `left-out` — with Elmer, a material on a
  face, its reason written in the input where the line would stand — and
  a line no run has checked yet, `not-checked` — a source, in either
  engine. A line femkit cannot write for that engine at all — anything on
  a group the engine's mesh keeps no name of, a point of a square, or
  NGSolve's iterative solve — holds back that case's solve alone: prep
  writes every other stage, warns once for each such line, named by where
  you wrote it, with its reason, and succeeds (A line its engine cannot
  take, below).
- `study flow --engine elmer` shows a study's stages, the same on every
  machine, and, for the machine, each with a word that says where it
  stands, and what to do next.

On the page, Runs is `study flow`: it draws the stages for the study, the
engine and the machine chosen in its header, and its Prepare, after those
choosers, is `study prep`. Each job's launch is its next step there once
the job's stages offer it, and selecting a stage shows its folder and its
own next steps.

## What a case is, and how it runs

Everything femkit makes for a study lies in one of two layers, and the
second never changes the first.

- **What a case is** comes from your files and the engine you choose, and
  from nothing else: the study, its cases, each case's loop (chapter 5),
  and the stages each case needs in that engine. A stage is named by what
  it is made from, so the same files make the same stages, on any machine.
- **How it runs** comes from your settings, the machine and its
  environments: the machine's run folder, the jobs in it, where each tool
  runs, the cores, GPUs, time and memory each job asks, and each run of a
  stage.

So a second machine is a second run folder, holding the same stages under
the same names, and more processes for a solve change what its job asks
and make no stage anew. A change to your files makes anew exactly the
stages made from what changed, and the stages after them.

The Laplace square's study, swept over the mesh size, with the bias on its
right side looped inside each case as chapter 5 shows, in Elmer, on this
machine:

```text
what a case is
  cases             size 0.1 m        size 0.05 m       size 0.025 m
  each one loop     bias 1 V, 2 V     bias 1 V, 2 V     bias 1 V, 2 V
  stages            geometry ─► mesh ─► convert ─► solve, both biases ─► read ─► observe
                    one geometry, shared by every case and engine; the rest, for each case

how it runs, in runs/potential_distribution/local/jobs/
  geometry            the geometry stage
  size-0.1m-elmer     its case's mesh, conversion, solve, read and observe, in turn
  size-0.05m-elmer    the same, for its case
  size-0.025m-elmer   the same, for its case
```

What each change makes anew:

| you change | made anew |
|---|---|
| `geometry.py` | the geometry, and every stage after it, in every case and engine |
| a definition no script of a stage reads | nothing: each stage is handed the values its scripts read, and no others |
| a third bias, `3` V | each case, since its loop is part of it: its solve and what follows; its geometry and mesh are found made |
| a fourth mesh size | one new case, with its own mesh and solve; the other cases are untouched |
| `ranks = 8` in `[solve.resources]` | nothing: each case's job asks for more, and Elmer cuts the mesh in the solve's own run |
| the cluster, `--machine cluster` | nothing: a second run folder, its stages the same |

The rules behind this are femkit's
[two layers](../contracts/framework.md) (§ 7.1).

To follow along, start the Laplace project and prep its study. On a
machine femkit has no record of yet, prep writes nothing, and says what
writes the record:

```console
$ femkit config set paths.projects ~/femkit-projects --yes
[config set] plan: 1 step
  1. set paths.projects: unset -> ~/femkit-projects
[config set] 1 step; logs in `~/.local/share/femkit/state/operations/config/20261130T170843.769779Z`
[1/1] set paths.projects: unset -> ~/femkit-projects
[config set] set paths.projects: unset -> ~/femkit-projects, in `~/.local/share/femkit/config/config.toml`
$ femkit project new square --from laplace_square --yes
[project new] plan: 3 steps
  1. make the projects root ~/femkit-projects
  2. make the global library ~/femkit-projects/materials, with a copy of femkit's materials: vacuum
  3. copy 10 files of laplace_square to ~/femkit-projects/square
[project new] 3 steps; logs in `~/.local/share/femkit/state/operations/project.new/20261130T220444.918776Z`
[1/3] make the projects root ~/femkit-projects
[2/3] make the global library ~/femkit-projects/materials, with a copy of femkit's materials: vacuum
[3/3] copy 10 files of laplace_square to ~/femkit-projects/square
[project new] made `~/femkit-projects/square` from `laplace_square`: 10 files
  copied
  components/square/component.toml
  components/square/geometry.py
  definitions.py
  materials/vacuum/material.toml
  mesh/uniform.toml
  observables/midpoint_potential/observables.toml
  observables/midpoint_potential/observe.py
  physics/electrostatics.toml
  project.toml
  studies/potential_distribution.toml
next -- check the new project:
    femkit project check --project square   # check it
$ femkit study prep --project square potential_distribution --engine elmer --yes
[study prep] refused: there is no record of this machine at `~/.local/share/femkit/config/machine.toml`
next -- instead:
    femkit config init   # asks for activation.preamble and activation.command
    femkit job probe --write   # measure this machine, and write its record
```

## A record of this machine

A study's stages run on a **machine**: this one, or another whose record
you carried over (chapter 1). femkit knows a machine by its record, which
it writes when it probes the machine — `env bootstrap` writes it
(chapter 1). Once a study is prepared for a machine, that never changes:
a second machine is a second run folder, `runs/<study>/<machine>/`, with
the same stages, and the first machine's folder is never touched. What a
stage is made from — your files, the stages it takes from, the case's
values — is the same on every machine, and names no machine and no
environment. How an environment is installed is no part of a stage:
installing it again, or adding a package to it, makes no stage anew. An
environment the record finds not installed holds no prep back:
prep writes the stages and, as it prepares them, warns that it is not
installed, with the command that installs it. Where there is no record — a
machine never bootstrapped, or a record removed — prep writes nothing, as
above, and `study flow` draws the stages all the same, with no machine's
state on them, and says what is missing. A project moved whole, with its
runs, to another machine is refused there, `machine-differs`: the run
folder `local` was prepared on the first machine, and names it.

```console
$ femkit study flow --project square potential_distribution --engine elmer
[study flow] `potential_distribution`: 16 stages, 3 cases
  node                                                                                                    kind      engine  box          shared by  size     outcomes
  stage:potential_distribution/geometry/25b02297d1a2ffec4cc91fc551069c905d720e86369bc709ec09485396f36f3d  geometry          geometry     3 cases
  stage:potential_distribution/mesh/975a9820ef33a366eaf2d42836b8c81459d4c8a3083876eab594a0a56137f44e      mesh      elmer   size-0.1m               0.1 m    exact
  stage:potential_distribution/convert/206a9376ebfa4b2e72b196711c931077c923a98f21767a03d28f984619828b7e   convert   elmer   size-0.1m
  stage:potential_distribution/solve/0b089aa90cb124a2d177dac6d0d80e3651f0f57d9493ec03b6fdec622868a02d     solve     elmer   size-0.1m                        unproven
  stage:potential_distribution/read/5ee3187f61dfaf329741c625bba5447f04a00320c45fe4c25ac6fb12eddd5b99      read      elmer   size-0.1m
  stage:potential_distribution/observe/9c01a4fb27232d4de96643e4fe439cba4941a749f4d442c1a537501d9aa402a3   observe   elmer   size-0.1m
  stage:potential_distribution/mesh/af4c81b65ff9fbcc73a51d47dcfadb5922d07c10e9f336ba008c0ed3b6be97fb      mesh      elmer   size-0.05m              0.05 m   exact
  stage:potential_distribution/convert/d8967b3f4f7a391ab65eae10d68f565580b6962c54bdecbf7aa68b456e8d6318   convert   elmer   size-0.05m
  stage:potential_distribution/solve/173856eda0a02eb5f77cbac1afb504df406f1fc96f20a0fd938a36ab92b55f40     solve     elmer   size-0.05m                       unproven
  stage:potential_distribution/read/a6bedaa167f8536e0edbf8b63ecda0a30d5e2bb65483045682afc1efcbe6bf88      read      elmer   size-0.05m
  stage:potential_distribution/observe/2f77e988c69f9fa41bfea08d3ed19692539aec3757e1288d59175738b02b07d6   observe   elmer   size-0.05m
  stage:potential_distribution/mesh/5171f2bce5280f6a176cad8c5ad02c06d6351506ab35f8ac04e9ff4387ce0085      mesh      elmer   size-0.025m             0.025 m  exact
  stage:potential_distribution/convert/7f0d69d6bf9058c20f7bd155ea83f35ad3b0ccddbe0fb1ff09da8590700b742f   convert   elmer   size-0.025m
  stage:potential_distribution/solve/734e8d804f69647af71bd5936c87f9cf2901d72b58d5bbc7bac0907e4fea44e5     solve     elmer   size-0.025m                      unproven
  stage:potential_distribution/read/d7cd02e4a5e69e0a7d808b094cc8498ecef196794346c7783b4ba99c0d42c8cf      read      elmer   size-0.025m
  stage:potential_distribution/observe/5ed6a4b9d03da053436d03a7b266a7467e813e893a67fe3e00cdfe4621392fef   observe   elmer   size-0.025m

  from                                                                                                    from port  to                                                                                                     to port
  stage:potential_distribution/geometry/25b02297d1a2ffec4cc91fc551069c905d720e86369bc709ec09485396f36f3d  output     stage:potential_distribution/mesh/975a9820ef33a366eaf2d42836b8c81459d4c8a3083876eab594a0a56137f44e     geometry
  stage:potential_distribution/mesh/975a9820ef33a366eaf2d42836b8c81459d4c8a3083876eab594a0a56137f44e      mesh       stage:potential_distribution/convert/206a9376ebfa4b2e72b196711c931077c923a98f21767a03d28f984619828b7e  given
  stage:potential_distribution/convert/206a9376ebfa4b2e72b196711c931077c923a98f21767a03d28f984619828b7e   mesh       stage:potential_distribution/solve/0b089aa90cb124a2d177dac6d0d80e3651f0f57d9493ec03b6fdec622868a02d    mesh
  stage:potential_distribution/convert/206a9376ebfa4b2e72b196711c931077c923a98f21767a03d28f984619828b7e   report     stage:potential_distribution/solve/0b089aa90cb124a2d177dac6d0d80e3651f0f57d9493ec03b6fdec622868a02d    report
  stage:potential_distribution/geometry/25b02297d1a2ffec4cc91fc551069c905d720e86369bc709ec09485396f36f3d  groups     stage:potential_distribution/solve/0b089aa90cb124a2d177dac6d0d80e3651f0f57d9493ec03b6fdec622868a02d    groups
  stage:potential_distribution/solve/0b089aa90cb124a2d177dac6d0d80e3651f0f57d9493ec03b6fdec622868a02d     elmer_vtu  stage:potential_distribution/read/5ee3187f61dfaf329741c625bba5447f04a00320c45fe4c25ac6fb12eddd5b99     outputs.elmer_vtu
  stage:potential_distribution/solve/0b089aa90cb124a2d177dac6d0d80e3651f0f57d9493ec03b6fdec622868a02d     status     stage:potential_distribution/read/5ee3187f61dfaf329741c625bba5447f04a00320c45fe4c25ac6fb12eddd5b99     outputs.status
  stage:potential_distribution/convert/206a9376ebfa4b2e72b196711c931077c923a98f21767a03d28f984619828b7e   report     stage:potential_distribution/read/5ee3187f61dfaf329741c625bba5447f04a00320c45fe4c25ac6fb12eddd5b99     report
  stage:potential_distribution/read/5ee3187f61dfaf329741c625bba5447f04a00320c45fe4c25ac6fb12eddd5b99      nodes      stage:potential_distribution/observe/9c01a4fb27232d4de96643e4fe439cba4941a749f4d442c1a537501d9aa402a3  forms.form/nodes
  stage:potential_distribution/solve/0b089aa90cb124a2d177dac6d0d80e3651f0f57d9493ec03b6fdec622868a02d     elmer_vtu  stage:potential_distribution/observe/9c01a4fb27232d4de96643e4fe439cba4941a749f4d442c1a537501d9aa402a3  outputs.elmer_vtu
  stage:potential_distribution/solve/0b089aa90cb124a2d177dac6d0d80e3651f0f57d9493ec03b6fdec622868a02d     status     stage:potential_distribution/observe/9c01a4fb27232d4de96643e4fe439cba4941a749f4d442c1a537501d9aa402a3  outputs.status
  stage:potential_distribution/convert/206a9376ebfa4b2e72b196711c931077c923a98f21767a03d28f984619828b7e   report     stage:potential_distribution/observe/9c01a4fb27232d4de96643e4fe439cba4941a749f4d442c1a537501d9aa402a3  report
  stage:potential_distribution/geometry/25b02297d1a2ffec4cc91fc551069c905d720e86369bc709ec09485396f36f3d  output     stage:potential_distribution/mesh/af4c81b65ff9fbcc73a51d47dcfadb5922d07c10e9f336ba008c0ed3b6be97fb     geometry
  stage:potential_distribution/mesh/af4c81b65ff9fbcc73a51d47dcfadb5922d07c10e9f336ba008c0ed3b6be97fb      mesh       stage:potential_distribution/convert/d8967b3f4f7a391ab65eae10d68f565580b6962c54bdecbf7aa68b456e8d6318  given
  stage:potential_distribution/convert/d8967b3f4f7a391ab65eae10d68f565580b6962c54bdecbf7aa68b456e8d6318   mesh       stage:potential_distribution/solve/173856eda0a02eb5f77cbac1afb504df406f1fc96f20a0fd938a36ab92b55f40    mesh
  stage:potential_distribution/convert/d8967b3f4f7a391ab65eae10d68f565580b6962c54bdecbf7aa68b456e8d6318   report     stage:potential_distribution/solve/173856eda0a02eb5f77cbac1afb504df406f1fc96f20a0fd938a36ab92b55f40    report
  stage:potential_distribution/geometry/25b02297d1a2ffec4cc91fc551069c905d720e86369bc709ec09485396f36f3d  groups     stage:potential_distribution/solve/173856eda0a02eb5f77cbac1afb504df406f1fc96f20a0fd938a36ab92b55f40    groups
  stage:potential_distribution/solve/173856eda0a02eb5f77cbac1afb504df406f1fc96f20a0fd938a36ab92b55f40     elmer_vtu  stage:potential_distribution/read/a6bedaa167f8536e0edbf8b63ecda0a30d5e2bb65483045682afc1efcbe6bf88     outputs.elmer_vtu
  stage:potential_distribution/solve/173856eda0a02eb5f77cbac1afb504df406f1fc96f20a0fd938a36ab92b55f40     status     stage:potential_distribution/read/a6bedaa167f8536e0edbf8b63ecda0a30d5e2bb65483045682afc1efcbe6bf88     outputs.status
  stage:potential_distribution/convert/d8967b3f4f7a391ab65eae10d68f565580b6962c54bdecbf7aa68b456e8d6318   report     stage:potential_distribution/read/a6bedaa167f8536e0edbf8b63ecda0a30d5e2bb65483045682afc1efcbe6bf88     report
  stage:potential_distribution/read/a6bedaa167f8536e0edbf8b63ecda0a30d5e2bb65483045682afc1efcbe6bf88      nodes      stage:potential_distribution/observe/2f77e988c69f9fa41bfea08d3ed19692539aec3757e1288d59175738b02b07d6  forms.form/nodes
  stage:potential_distribution/solve/173856eda0a02eb5f77cbac1afb504df406f1fc96f20a0fd938a36ab92b55f40     elmer_vtu  stage:potential_distribution/observe/2f77e988c69f9fa41bfea08d3ed19692539aec3757e1288d59175738b02b07d6  outputs.elmer_vtu
  stage:potential_distribution/solve/173856eda0a02eb5f77cbac1afb504df406f1fc96f20a0fd938a36ab92b55f40     status     stage:potential_distribution/observe/2f77e988c69f9fa41bfea08d3ed19692539aec3757e1288d59175738b02b07d6  outputs.status
  stage:potential_distribution/convert/d8967b3f4f7a391ab65eae10d68f565580b6962c54bdecbf7aa68b456e8d6318   report     stage:potential_distribution/observe/2f77e988c69f9fa41bfea08d3ed19692539aec3757e1288d59175738b02b07d6  report
  stage:potential_distribution/geometry/25b02297d1a2ffec4cc91fc551069c905d720e86369bc709ec09485396f36f3d  output     stage:potential_distribution/mesh/5171f2bce5280f6a176cad8c5ad02c06d6351506ab35f8ac04e9ff4387ce0085     geometry
  stage:potential_distribution/mesh/5171f2bce5280f6a176cad8c5ad02c06d6351506ab35f8ac04e9ff4387ce0085      mesh       stage:potential_distribution/convert/7f0d69d6bf9058c20f7bd155ea83f35ad3b0ccddbe0fb1ff09da8590700b742f  given
  stage:potential_distribution/convert/7f0d69d6bf9058c20f7bd155ea83f35ad3b0ccddbe0fb1ff09da8590700b742f   mesh       stage:potential_distribution/solve/734e8d804f69647af71bd5936c87f9cf2901d72b58d5bbc7bac0907e4fea44e5    mesh
  stage:potential_distribution/convert/7f0d69d6bf9058c20f7bd155ea83f35ad3b0ccddbe0fb1ff09da8590700b742f   report     stage:potential_distribution/solve/734e8d804f69647af71bd5936c87f9cf2901d72b58d5bbc7bac0907e4fea44e5    report
  stage:potential_distribution/geometry/25b02297d1a2ffec4cc91fc551069c905d720e86369bc709ec09485396f36f3d  groups     stage:potential_distribution/solve/734e8d804f69647af71bd5936c87f9cf2901d72b58d5bbc7bac0907e4fea44e5    groups
  stage:potential_distribution/solve/734e8d804f69647af71bd5936c87f9cf2901d72b58d5bbc7bac0907e4fea44e5     elmer_vtu  stage:potential_distribution/read/d7cd02e4a5e69e0a7d808b094cc8498ecef196794346c7783b4ba99c0d42c8cf     outputs.elmer_vtu
  stage:potential_distribution/solve/734e8d804f69647af71bd5936c87f9cf2901d72b58d5bbc7bac0907e4fea44e5     status     stage:potential_distribution/read/d7cd02e4a5e69e0a7d808b094cc8498ecef196794346c7783b4ba99c0d42c8cf     outputs.status
  stage:potential_distribution/convert/7f0d69d6bf9058c20f7bd155ea83f35ad3b0ccddbe0fb1ff09da8590700b742f   report     stage:potential_distribution/read/d7cd02e4a5e69e0a7d808b094cc8498ecef196794346c7783b4ba99c0d42c8cf     report
  stage:potential_distribution/read/d7cd02e4a5e69e0a7d808b094cc8498ecef196794346c7783b4ba99c0d42c8cf      nodes      stage:potential_distribution/observe/5ed6a4b9d03da053436d03a7b266a7467e813e893a67fe3e00cdfe4621392fef  forms.form/nodes
  stage:potential_distribution/solve/734e8d804f69647af71bd5936c87f9cf2901d72b58d5bbc7bac0907e4fea44e5     elmer_vtu  stage:potential_distribution/observe/5ed6a4b9d03da053436d03a7b266a7467e813e893a67fe3e00cdfe4621392fef  outputs.elmer_vtu
  stage:potential_distribution/solve/734e8d804f69647af71bd5936c87f9cf2901d72b58d5bbc7bac0907e4fea44e5     status     stage:potential_distribution/observe/5ed6a4b9d03da053436d03a7b266a7467e813e893a67fe3e00cdfe4621392fef  outputs.status
  stage:potential_distribution/convert/7f0d69d6bf9058c20f7bd155ea83f35ad3b0ccddbe0fb1ff09da8590700b742f   report     stage:potential_distribution/observe/5ed6a4b9d03da053436d03a7b266a7467e813e893a67fe3e00cdfe4621392fef  report
  ! no machine's runs are shown: there is no record of this machine at `~/.local/share/femkit/config/machine.toml`
      femkit config init   # asks for activation.preamble and activation.command
      femkit job probe --write   # measure this machine, and write its record
```

On a machine set up as chapter 1 does it, `env bootstrap` wrote this
record already, and prep goes on to the stages at once. This chapter's
session was started with nothing set, so the steps are, in order: `config
init`, which asks how this machine enters an environment, as chapter 1
explains, then `job probe --write`, which writes the record. Write it, then
prep again. What these print depends on your machine — its cores, its
memory, its GPUs and the environments installed on it:

```bash
femkit config init
femkit job probe --write
femkit study prep --project square potential_distribution --engine elmer --dry-run
femkit study prep --project square potential_distribution --engine elmer
```

This prep writes the cases, the study's stages and its four jobs: the
geometry job and one for each case. Its preview shows every folder it
would write and how each job fits the machine, and it asks before it
writes. What it prints names the machine first — `for local`, the name
of the record `job probe --write` wrote — then, in Elmer, what each kind
of its stages stands at:

```text
in elmer: 1 geometry stage: 1 needs update, in job geometry; 3 mesh stages: 3 waiting, each in its case's job; 3 convert stages: 3 needs update, each in its case's job; 3 solve stages: 3 needs update, each in its case's job; 3 read stages: 3 needs update, each in its case's job; 3 observe stages: 3 waiting, each in its case's job
```

Then a table of the stages, one row each: the stage, the state it is in,
and what prep does to it, in plain words — writes its folder, prepares it,
uses it as it is, or leaves it to the job that has it — and a table of the
jobs, each with its stages and what it asks of the machine. Each prep
writes every job again from the study as it stands, so a changed resource
reaches every job not running. Only what prep writes is a step of its
plan; a prep with nothing to write asks nothing.

The machine `study prep` and `study flow` use is this one. To make the
stages for another machine — the cluster whose record you carried over
(chapter 1) — name it, `--machine NAME`; with records of other machines
here and none named, femkit refuses, and names the machines to choose
from. On the machine a study's run folder was prepared for, femkit finds
that folder by the machine itself, whatever its record is named there, so
no `--machine` is needed; where two of the study's run folders are this
machine's, femkit refuses, and names both. For another machine, prep's
next steps, and each line a job's `job.sh` prints, name each job by its
path from the project's folder, `runs/potential_distribution/cluster/jobs/geometry`,
typed in the project's folder there. The study's run folder for that
machine is what you copy there, and `bash job.sh` runs each job from it,
with or without femkit installed. A machine that runs jobs through a
scheduler — a cluster's SLURM — cannot be sent one yet: submitting is not
built, so prep offers no launch for it and says so.

## What `study flow` shows

```bash
femkit study flow --project square potential_distribution --engine elmer
```

For each case of the study, each of its stages, with one word for where it
stands — the same words the page shows on each card:

| word | what it means | what to do |
|---|---|---|
| *needs update* | it is to be made, or made again | `study prep`, or `job launch` of the job it is in |
| *waiting* | it waits on something else: a stage it takes from, or its job | nothing; or look at what it waits on |
| *running* | its job is running it | `job list` to follow it |
| *up to date* | it is made, and checked | open what it made |
| *failed* | its run ended without finishing — the program failed, its check did not pass, it was cancelled, or its job ended early | read its log; launch it again once the cause outside your files is fixed — a package installed, say, which makes no new stage; a change to your files makes a new stage instead |
| *needs attention* | something must be fixed first | the line femkit names |

Beside each word, `study flow` prints the stage's own state, more exactly:

| state | word | it means |
|---|---|---|
| `held_back` | *needs attention* | prep wrote no folder for it: a line of its case is one its engine cannot take (A line its engine cannot take, below) |
| `in_job` | *waiting* | a job going holds it and has not reached it yet |
| `waiting` | *waiting* | a stage it takes from is held back, or, in another job, has not finished — a mesh waiting on the geometry job, say |
| `to_prep` | *needs update* | not prepared for this machine yet: `study prep` writes it |
| `not_run` | *needs update* | prepared, not run: its job's next step — its launch, or, while a stage before it in the job waits, that stage's |
| `running` | *running* | its run goes now |
| `finished` | *up to date* | made and checked |
| `failed` | *failed* | as above |

Under the table come the next steps, each a command you can type as it
stands.

A **job** — the geometry job, or a case's, each a job folder under
`jobs/` (below) — has two states of its own, which `job status` and
`job list` show; otherwise it is in the state of its first stage that has
not finished, and that says whether its launch is offered:

| state | word | it means |
|---|---|---|
| `running` | *running* | it goes now, however it was started: `job cancel` of its folder stops it |
| `finished` | *up to date* | every stage in it finished: its next step is the line it ends with — the launch of each case's job, or `result show` |

A job is what you launch: a stage runs again when its job is launched
again. What finished is kept, and the rest runs, each stage in a new run.
A case's job whose mesh waits on the geometry job offers no launch yet: its
next step is the geometry job's.

## What `study prep` writes

Under the project's `runs/potential_distribution/local/`, the run folder
of this machine's record, `local`:

```text
runs/potential_distribution/local/
├── geometry/<id>/      one geometry stage — your script, the values it reads, its check
├── mesh/<id>/          one mesh stage — Gmsh's meshing of it, the recipe, the mesh's check
├── convert/<id>/       one conversion — ElmerGrid's, its report of each group's regions
├── solve/<id>/         one solve — Elmer's input as femkit rendered it, the names check, Elmer's parser's status
├── read/<id>/          one read — Elmer's parser reading the solve's files into nodes.nc
├── observe/<id>/       one observe stage — your observe.py, run on the read's form
└── jobs/
    ├── geometry/            the geometry job: its job.sh, its request, its start and end records and its log
    ├── size-0.1m-elmer/     a case's job: its mesh, conversion, solve, read and observe stages, in turn
    ├── size-0.05m-elmer/
    └── size-0.025m-elmer/
```

Each job folder holds `job.sh`, which runs its stages' run scripts in
order, and the job's request: its stages, and what it asks of the machine —
the largest counts its stages ask, and the sum of their walls. Another
study, prepped, writes the same under its own `runs/<study>/`; another
machine, under its own `runs/<study>/<machine>/`; another engine, its own
case jobs beside these, sharing the geometry job. Within one study, each
stage's folder is named by what it is made from, so a stage another case
needs too — the one geometry a mesh-size sweep shares — is made once and
used by all of them. Running `study prep` again writes each job again from
the study as it stands, and leaves a job that is running as it is. In
Elmer, the solve's own run cuts the mesh for its `ranks` (chapter 3), so a
changed `ranks` makes no stage anew.

### Each solve's input, and where each value comes from

A solve's folder holds Elmer's input, `case.sif`, as femkit rendered it —
the very text prep's preview showed before anything was written. Above
each line that spells one of your values, a comment starting `! from`
says where it comes from: the key of your component, physics, study or
material that states it — written as the kind of file, its name and the
key — and, where that key names a definition, the definition; for a
condition or a material's property, what the value is in femkit's terms
and the keyword Elmer takes it under, as Elmer's translation gives it. A
value your files do not state is a default femkit declares for Elmer, and
its comment says why it holds. Part of the input of the case of size
0.1 m, its right side held at the bias:

```text
Boundary Condition 2
  ! from component:square:groups.right
  Name = "right"
  ! from physics:electrostatics:conditions.right.value, from project:definitions.bias: potential, phi = value (femkit); Potential = value (elmer)
  Potential = 1.0
End
```

At the input's end, the **parameters block** lists every line Elmer
reads — each value of yours, each of femkit's own, such as the
coordinates' scaling, each default and each line fixed for every input,
whose reason stands above its line — with its default and what the case
asks: `!   Boundary Condition 2: Potential — default none, asked 1.0`. A
line Elmer does not take, such as a material on a face, is a comment where
it would stand, `! not written:` and why, under where its value comes
from, and its row in the block ends `not written`. A body held at a
potential, which reads no material, gets the map's placeholder, its row
`asked nothing`.
For a sweep, prep's preview shows the first case's input whole and, for
each other case, only the lines that differ from it — or `no difference`,
where none does: each size of a mesh sweep solves the same input on its
own mesh.

Before a solve runs, `bash run.sh --dry-run`, typed in its stage folder, enters
its environment as the run would and prints what it would run — Elmer's
command, the names check before it with the names it holds to the mesh's
(its `names.json`, printed whole), and each line of the input with where
its value comes from, and the parameters block — and runs nothing.

## Running the jobs

Prep's next step is the geometry job's launch, both ways: `femkit job
launch` of its folder, by its full path, or `bash job.sh` typed in it. The
case jobs wait on it. Each job ends with the step after it — `job.sh`'s
last lines, `job launch` waited on, and `job status` of a job that has
ended name it: the geometry job the launch of each case's job, a case's
job `result show`:

```bash
femkit job launch ~/femkit-projects/square/runs/potential_distribution/local/jobs/geometry
femkit job launch ~/femkit-projects/square/runs/potential_distribution/local/jobs/size-0.1m-elmer
femkit job launch ~/femkit-projects/square/runs/potential_distribution/local/jobs/size-0.05m-elmer
femkit job launch ~/femkit-projects/square/runs/potential_distribution/local/jobs/size-0.025m-elmer
femkit result show --project square potential_distribution --engine elmer
```

A job runs by hand too, with nothing of femkit's installed: `bash job.sh`,
typed in its job folder, runs its stages one after another, each by its
own run script, and its last lines name the step after it. Each stage
whose newest run finished is kept; one that takes from a stage that did not
finish is left out; every other runs. It exits 0 when every stage
finished. The study's run folder is what you copy to run it elsewhere: a
job's or a stage's folder alone does not run, since what it takes from the
stages before it lies elsewhere in that run folder. femkit reads the runs
afterwards, however they were started.

Each stage's word moves on as its job runs. A stage *up to date* lists what
it made, with the line that opens each file femkit knows how to open —
`geometry.xao` and `mesh.msh`, in Gmsh — entering its environment first.
Seeing a solve's fields from femkit is not built yet: the stage lists
Elmer's VTU by its path, for you to open in ParaView, and NGSolve's solve
writes no field file to look at. A solve's run keeps Elmer's log, its
exit, and `status.json`, which Elmer's parser writes from them: each
step and its time, each iteration's residual, whether each solver
converged, the values Elmer used, the result's norm and how the run ended.

A solve whose case has a loop holds one input for each set, in
`sets/<set>/` of its folder, and its one run solves each set in turn, in a
folder of its own, `run-001/bias-2V/`, on the one mesh. Launched again, its
job's new run takes over each set already done and solves the rest;
`--cold` runs every stage of the job again and solves every set again.
Each observe stage computes your
observables at each set, and keeps each over the loop's axes.

### A stage from another run — `--from`

A stage reads what each stage before it made from that stage's newest run,
which must have finished. To have a job's stages read another run of a
stage they take from — an earlier run you trust, or one not finished yet —
name that run's folder: `femkit job launch JOB --from RUN`, or `bash job.sh
--from RUN` in the job's folder. A run not finished is a warning; each file
it holds is checked as any is; and each new run records the run it read.

### When a solve fails, or does not converge

Elmer's parser reads Elmer's own log, never its exit alone — Elmer exits 0
even when a solver it names cannot load — and a solve's run ends one of
three ways:

- **finished**: Elmer ran through to `ALL DONE` and wrote what its input
  asks for;
- **finished, with the warning `not-converged`**: Elmer ran through, but a
  linear solver stopped at its iteration limit short of its tolerance,
  which Elmer says in its log and goes on — `IterSolve: Linear iteration
  did not converge to tolerance`. The stage is *up to date* and keeps what
  it made, and wherever the run is shown — `job status`, `job list`, `study
  flow`, `case show`, `result show` — the warning stands beside it: `the
  solver did not converge: electrostatics`. Whether to use the result is
  yours; another solver or tolerance in the study's `[numerics]`, and a new
  prep, solve it again;
- **failed**: Elmer stopped, or its log holds an error, and the run says
  why in Elmer's own words — a linear solver stopping the run at its
  iteration limit, as Elmer does by default, reads `ERROR:: IterSolve:
  Numerical Error: Too many iterations were needed.` Its log, `run.log`,
  and its check's, `check.log`, lie in the run's folder.

However it ended, the run's `check.log` lists what Elmer used: each line of
the parameters block, its default, what the case asked, and the value Elmer
resolved — `Boundary Condition 2: Potential — default none, asked 1.0, used
1.000E+00`. Where a group your input names shares a piece with another,
its log says so before Elmer starts, naming both, as a note: how an
engine takes such a group is not checked by a run yet, and the run goes
on.

### A group the mesh lacks

The input names each of your groups by its name — `left`, `right`,
`sides` — and Elmer finds each in its mesh by that name when it runs. A
name its mesh lacked, Elmer would skip without a word, leaving that
boundary free and the answer wrong. So before Elmer starts, femkit's names
check holds every name the input uses to the mesh's: one missing stops the
run there, *failed*, Elmer never started, its reason the check's:

```text
the input names `left`, which the mesh lacks: the engine would silently ignore each
```

`project check` already holds every name your files use to the groups your
component promises, so this stop is never your files' doing but femkit's
own: its conversion, or its writing of the input.

`result show` shows each case's observables in the engine, a row for each
case and a column for each observable, each value in your study's display
units, whether its solve converged, and how faithfully the solve holds your
case: the **outcome** of each of its values in the engine's **map** —
exact, approximated, left out, or unsupported. The column `outcomes` says
the solve's worst: `unproven` until femkit records a proof of the engine
on this machine, which is not built yet; after it, each line left out or
written another way, by where you wrote it, and each line whose row no run
has checked yet. `case show` says the same beside each solve, and beside
each mesh stage each key of your recipe its mesher does not take; `study
flow` says it as each such stage's `outcomes`, and the page on its card. The
first digits of a case's ID after the command — `14bada8a` —
show that case alone, a row for each of its observables and each array
whole, in a table of its own. Each number shows as its digits read back
exactly: a plain decimal from 0.0001 up to below 10 000, `0.025`, with an
exponent outside, `1.602176634e-19`, and a whole number, such as a count,
always in its plain digits. A complex value shows as its real and
imaginary parts, then its unit, `1.5 - 0.25i V`. An array's row says the
dimensions it lies over; its own table has a column for each of its
coordinates and one for its value. Each coordinate shows in the unit it
was declared in: with `dims = { x = "nm" }` (chapter 3), a coordinate your
function returned as 1.5e-08 m shows as `15 nm`, and a coordinate along
your study's loop shows in the unit its axis is written in. Axes you step
together (`[together]`, chapter 5) each show as a column of their own, so
each row says the values that gave it. Every case's results, as `result
show` prints them:

```text
[result show] `potential_distribution` in `elmer`: 3 cases with results
  case          point                        potential_centre      outcomes  converged
  14bada8ada00  mesh:uniform:size = 0.1 m    0.5000000000000004 V  unproven  yes
  4bf084a86bf2  mesh:uniform:size = 0.05 m   0.500000000000002 V   unproven  yes
  c000dac99d76  mesh:uniform:size = 0.025 m  0.5000000000000002 V  unproven  yes
```

The exact potential at the square's centre is half the bias, 0.5 V, for
any mesh: the difference is the last digits of a double.

A case whose observables hold a complex value, `amplitude`, and an array,
`profile` — over two axes you step together, `dataset` and `level`, and its
own `x` — shows in its row the dimensions the array lies over:

```text
[result show] `potential_distribution` in `elmer`: 1 case with results
  case          point                      amplitude      profile                 outcomes  converged
  14bada8ada00  mesh:uniform:size = 0.1 m  1.5 - 0.25i V  over `samples` and `x`  unproven  yes
```

Named by its ID, the case shows the array whole: its coordinates `dataset`
and `level` stepped together, `level` in the `mV` its axis is written in,
and `x` in the `nm` its `dims` gives, where the function returned it in
metres:

```text
[result show] `potential_distribution` in `elmer`: 1 case with results
  case          point                      observable  value                   outcomes  converged
  14bada8ada00  mesh:uniform:size = 0.1 m  amplitude   1.5 - 0.25i V           unproven  yes
  14bada8ada00  mesh:uniform:size = 0.1 m  profile     over `samples` and `x`  unproven  yes
`profile` of `14bada8ada00`, over `samples` and `x`
  dataset  level  x      value
  a        1 mV   0 nm   1 V
  a        1 mV   15 nm  2 V
  b        2 mV   0 nm   3 V
  b        2 mV   15 nm  4 V
```

On the page, `result show` is a form under Operations today.

`case show` shows one case in full, named by the first digits of its ID:
each of its stages with its state, its folder and what it was prepared
with — its machine and its environment, a solve's input files with their
SHA-256 — and each run with what it read from the stages before it and how
it ended:

```bash
femkit case show 14bada8a --project square
```

On the page, `case show` is a form under Operations; in Runs, choose the
case's job, and select one of its stages to see its folder, its runs and
its next steps.

Each stage's folder holds femkit's programs as one zip, `femkit.zip`, with
every file of femkit's it runs; each run keeps its own copy of the zip and
of the folder's `prepared.json`.

A change to femkit's code makes no stage anew, and changes nothing in a
stage's folder: each stage runs what it was prepared with. To run with the
newer code after you update femkit, prep the study again:
`study prep` prepares again every stage and job that is not running, and
the stages a job runs next run with the newer code. A stage that finished
is kept as it is, with its runs: prep only puts femkit's newer programs in
its folder, and its state reads `refreshed`. It runs them once you launch
its job with `--cold`, which runs every stage of the job again, finished
ones included; `case show` offers that line. A plain launch keeps it.

A change to what a stage reads, such as the file formats a mesher reads and
writes, does make it anew.

The files in a stage's folder are femkit's. If you edit femkit's zip
there, its run script or an input, the next run of it stops as it opens,
`prepared-changed`, naming the file; preparing it again puts femkit's file
back in place of your edit. Leave a stage's files alone while a job has
it.

Once, after an update of femkit that changes how a stage's record is
written, every stage is made anew. The folders the earlier femkit made stay
where they are, with their runs and results; `study prep` and `study flow`
list them among the folders your study no longer makes (below). Remove
them when you no longer need them.

`--study` is needed only where those digits name cases of two studies;
femkit then says so, with the command for each.

A stage whose run failed for a cause outside your files — a package
missing, say — runs again when you launch its job again: what finished is
kept, and the rest runs, each stage reading the newest finished run of
each stage it takes from, or the run `--from` names (above).

## Solving in NGSolve

The same study solves in NGSolve: name it when you prep. Nothing in your
files changes, and Elmer's stages are not touched:

```bash
femkit study prep --project square potential_distribution --engine ngsolve
```

The geometry job has run already, for Elmer, so prep's next steps are
NGSolve's case jobs, `size-0.1m-ngsolve` and the others, each holding its
case's mesh, solve, read and observe stages: launch each. Once they have
ended:

```bash
femkit result show --project square potential_distribution --engine ngsolve
```

The geometry Elmer's prep made is used as it is: it is no engine's.
NGSolve's route meshes it with Netgen, in `ngsolve`, into `mesh.vol`, every
group named in it; there is no conversion. The solve runs in `ngsolve`, and
NGSolve's parser reads what it wrote, `nodes.npz`, in `postprocess`, into
the same form Elmer's read gives, so your `observe.py` serves both engines.

A solve's folder holds the case's **tables**, `tables.toml`: your case as
femkit writes it for NGSolve. Each value lies in a section that says how
femkit applies it — `fixed` holds a face at its value, `flux` and `source`
add a face's or a body's term, `coefficient` holds a body's material
property, and `natural` names a face left alone, an insulating side — under
the group it applies on, with where it comes from above it:

```text
# from component:square:groups.right
[steps.potential.electrostatics.fixed.right]
# from physics:electrostatics:conditions.right.value, from project:definitions.bias: potential, phi = value (femkit); value = value (ngsolve)
value = 1.0
```

No code is written for your case. The program that reads the tables is
femkit's own **main loop**, `main.py`, the same for every case and for every
engine whose input is a program. NGSolve's **solve entry**, `solve.py`, starts
it with NGSolve's own library and its module for your physics. Each lies in
femkit's zip in the folder with the modules it runs with.

The main loop solves a case on one process. Asked for more, by `ranks` in
the study's `[solve.resources]` (chapter 3), each process would solve the
whole case and write the same files over one another's: keep `ranks = 1`
for NGSolve. `study prep` says so, as a note on the study's `ranks`, and
writes the solves all the same. So does a recipe's `sizes` or `growth`,
which Netgen does not take (chapter 3): a note on the recipe's key.

As the main loop runs, it writes what it does into the run's
`messages.jsonl`, one line each: every step and its time, every value
NGSolve was set to, read back from NGSolve itself, and how the run ended.
NGSolve's parser reads them into the run's `status.json`, as Elmer's reads
Elmer's log, and the run's `check.log` lists each value your case asked
beside the one NGSolve used:

```text
  steps.potential.electrostatics.fixed.right: value — default none, asked 1.0, used 1.0
```

A run the main loop's error ended is *failed*, its reason the error; one
stopped before its end, by `job cancel` or past its wall, is *failed*,
naming the step it was in. A direct solve says nothing of converging, so
`converged` reads `not reported`:

```text
[result show] `potential_distribution` in `ngsolve`: 3 cases with results
  case          point                        potential_centre       outcomes  converged
  14bada8ada00  mesh:uniform:size = 0.1 m    0.49999999999999944 V  unproven  not reported
  4bf084a86bf2  mesh:uniform:size = 0.05 m   0.5000000000000004 V   unproven  not reported
  c000dac99d76  mesh:uniform:size = 0.025 m  0.4999999999999984 V   unproven  not reported
```

Netgen's meshes are not Gmsh's, so the last digits differ from Elmer's;
each differs from the exact 0.5 V only in the last digits of a double.

### A line its engine cannot take

Each value of your case becomes a line of the engine's input by its row in
the engine's map. A row may say the engine cannot take the line at all:
NGSolve's map, for one, has no iterative solve yet. Prep then holds back
each solve of a case with such a line, and that solve alone: it writes no
folder for it, writes every other stage, says why — one warning for each
such line — and exits 0. Prepped in NGSolve, with `kind = "iterative"` and
its `tolerance` under the study's `[numerics.solver]`, the first of its two
warnings reads:

```text
  ! `ngsolve` cannot take `study:potential_distribution:numerics.solver.kind`: femkit's library for NGSolve solves a step directly alone: an iterative solve is not built. It holds back 3 solves of `potential_distribution` (`448c51c72045`, `a66d717ae35a` and `72f82ce747bd`)
      studies/potential_distribution.toml, line 47: numerics.solver.kind
      femkit study prep --project square potential_distribution --machine local --engine ENGINE   # Prepare in another engine, which takes every line of the case
```

Each such solve reads *needs attention*, held back, in `study flow`,
`case show` and on the page, each with the warning prep gave — the line
and its reason — and `case show` says its lines `unsupported`. The read
and observe stages that take from it read *waiting* on it. Its case's job
names it held back and runs it not, nor the stages that take from it. Its
one next step is the study's prep, asking for the engine — `ENGINE` above
— among the others whose map takes every line of the case, here Elmer
alone, the one choice the page offers; where none does, it offers no step,
and the line is yours to change. A line an engine has no place for, while the
rest of the solve stands — a material on a face, for Elmer — is no such
line: it is left out, with a note where it would stand.

### A solve run by hand

A run's folder holds everything its solve read — the tables, the mesh its
launch linked in, femkit's programs — so a solve runs again by hand, with
nothing of femkit's but those files. `bash run.sh --dry-run`, typed in the
solve's folder, prints how its run enters `ngsolve`, your activation
(chapter 1), and the command:

```text
the command: /home/you/miniforge3/envs/femkit-ngsolve/bin/python femkit.zip ngsolve/solve.py tables.toml messages.jsonl
entered by: eval "$(/home/you/miniforge3/bin/conda shell.bash hook)"
entered by: conda activate femkit-ngsolve
```

Type those lines in a copy of a finished run's folder, so the run femkit
keeps is left as it was:

```bash
cp -rL ~/femkit-projects/square/runs/potential_distribution/local/solve/<id>/run-001 ~/by-hand
cd ~/by-hand
eval "$(/home/you/miniforge3/bin/conda shell.bash hook)"
conda activate femkit-ngsolve
python femkit.zip ngsolve/solve.py tables.toml messages.jsonl
```

It writes `nodes.npz` and `messages.jsonl` again. The run script itself,
`bash run.sh` without `--dry-run`, typed in its stage folder, makes the
stage's next run and runs it, as its job's `job.sh` does (Running the
jobs, above).

## Following a job

`job launch` starts the job in the background and returns; with
`--foreground` it waits in your terminal instead, and Ctrl-C stops it.
Three commands follow and steer what runs:

```bash
femkit job list
femkit job status ~/femkit-projects/square/runs/potential_distribution/local/jobs/geometry
femkit job cancel ~/femkit-projects/square/runs/potential_distribution/local/jobs/geometry
```

- `job list` shows every job launched from this machine, each with its
  stages' states; a job that has ended is shown once more, then no longer.
- `job status` shows one folder's state — a job's or a stage's — for a job,
  each of its stages; for a stage, each run with the files it left; and
  what to do next.
- `job cancel` stops the job of a job folder, whether `job launch` or `bash
  job.sh` started it; the run it was running ends as *failed*, *cancelled*,
  and the stages it never reached stay *not run*.

A job writes a record in its folder as it ends, `end-001.json` beside
`start-001.json`, whether it finished, failed or was cancelled. So on a
cluster whose login nodes share your home, a job that ended reads so on
every node, whichever node started it. A job killed outright, or whose node
lost power under it, writes none. The first time femkit looks at it on the
node that started it, it finds the job gone and writes that down in a
cut-off record, `gone-001.json`; from then every node reads it over. Until
then any other node says *on HOST: ask there* — but only until its time
limit has passed: the job records its wall in its start record, and once
its start plus its wall is behind it, every node reads the job over and
your project free again. femkit trusts the wall the job states: a job you
started by hand inside an allocation that runs longer than that wall reads
over all the same. A job with no wall stays *on HOST: ask there* until
that node looks. Each run remembers which start of its job it ran in, so
from another node the stage it was running reads *failed*, *stopped before
its end*, as soon as that start reads over; on the node that ran it, its
own process is asked.

On the page, these three are forms under Operations, and Runs shows each
stage of the job chosen with its state as it goes: while a job or a stage of
the study runs, Runs looks every few seconds whether any file it read has
changed, reads its stages again when one has, and stops once the job ends.
When you come back to the page — to its tab, or to its window from your
editor — it makes the same look for what it shows, so what you saved in
your own editor appears. Refresh, at the end of a view's header, reads
everything again from your files whenever you want: on a cluster, a file
saved from another node can show its new time late, and Refresh reads past
that. On the command line, every command reads everything anew, so `job
status` typed again is always current.

## When you change a part

Change the mesh recipe, and its cases need new meshes, and new solves of
them: `study flow` shows those stages `to_prep`, *needs update*, or
*waiting* on the stage before them, its next step `study prep`. The stages
made before stay where they are, with everything they made; a stage is
never made over. `study prep` and `study flow` list, by their folders, the
stage folders no case of the study uses any more, and the job folders that
hold none of its stages now, in that engine; femkit removes none of them,
and what to do with them is yours. A case's job whose mesh waits on a
geometry not made yet is offered no launch until the geometry job has run.

Change `observe.py` — or add an observable — and each case's observe stage
is a new one, since an observe stage is made from your script; its solve
is not touched. `study prep` writes the new observe stages into each
case's job, and `study flow` then offers the launch of each case's job,
which keeps the stages that finished and runs only the new ones, on the
solves already made:

```bash
femkit study prep --project square potential_distribution --engine elmer
femkit study flow --project square potential_distribution --engine elmer
```

## A study's name

A study's folder under `runs/` holds a run folder for each machine it is
prepared for, named by the machine's record, so a study's name may not have
that name as one of its steps — `sweeps/local` cannot be prepared for
`local`. `study prep` says so, `machine-in-name`, before anything is
written.

## What is not built yet

Checking one engine against the other, `result compare`; translators your
project brings; `study match`, which says the outcome of each of a study's
values in an engine's map before prep; submitting a job through a cluster's
scheduler; Runs drawing one job at a time; seeing a solve's fields from
femkit.
