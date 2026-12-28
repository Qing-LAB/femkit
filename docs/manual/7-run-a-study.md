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
**observables**, computed by your `observe.py` from that form, or from the
form a translator of yours gives from it, in a **translate** stage between
them (chapter 3). Each of these is a **stage**: one piece of a case's
sequence, which runs one tool in a folder of its own, its **stage folder**,
under the project's `runs/<study>/<machine>/`, kept with everything it
made. Each runs in the environment one table femkit ships says its tool
runs in (`femkit/data/jobs/tools.toml`): in Elmer, the geometry and Gmsh's
mesh in `gmsh`, ElmerGrid's conversion and the solve in `elmer`, the read,
your translators and the observables in `toolbox`; NGSolve's are below.
The geometry is built once for every engine; everything after it is the
engine's own, so solving in a second engine never touches the first one's
stages, and nothing one study changes ever reaches another.

```mermaid
flowchart LR
    C["a case of potential_distribution:<br/>size = 0.1 m"] --> GE["geometry<br/>(gmsh)"]
    GE --> ME["mesh<br/>(Gmsh, in gmsh)"]
    ME --> CO["conversion<br/>(ElmerGrid, in elmer)"]
    CO --> SO["solve<br/>(Elmer, in elmer)"]
    SO --> RE["read<br/>(Elmer's parser, in toolbox)"]
    RE --> OB["observables<br/>(observe.py, in toolbox)"]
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
  (chapter 3). A line the engine's map lacks — anything on a group the
  engine's mesh keeps no name of, a point of a square; a material on a
  face, in either engine; or NGSolve's iterative solve — holds back that
  case's solve alone: prep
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
  node                                                                                                    kind      engine  box          shared by  size
  stage:potential_distribution/geometry/8e4c6ce4461fefc38f08bc7773e71fa350264b4a8f827c386814bba1b50b42e3  geometry          geometry     3 cases
  stage:potential_distribution/mesh/26276feda88dc1ed5826599a331c05929ae5eda7c6e3fd0e45449e7949d5a27a      mesh      elmer   size-0.1m               0.1 m
  stage:potential_distribution/convert/afe69cb3cb23a8b2494d21386818a7f807a37626bd2d9dbc3a5e62b7eb1bbc1a   convert   elmer   size-0.1m
  stage:potential_distribution/solve/ed29e31aea9a57632a520848be701997f39b3f5e91ea9afa2a51073a990aa8a1     solve     elmer   size-0.1m
  stage:potential_distribution/read/8cf473043ff8b552adecd360a7f78012d169faa935013cdac7e877fd2d4a5547      read      elmer   size-0.1m
  stage:potential_distribution/observe/91be333ab528ed3a85354121476a76bcb35bf302a7b5060841c17562bdcbbea6   observe   elmer   size-0.1m
  stage:potential_distribution/mesh/713d3355ff4d8bc9f3e63ff79aea87d818d5321ea307817068a179513f4e7434      mesh      elmer   size-0.05m              0.05 m
  stage:potential_distribution/convert/6679bea7fbeed90def67efae94b515d1d9966c325b008d0d90e0be160de12f9f   convert   elmer   size-0.05m
  stage:potential_distribution/solve/874f4558459d3a7d41277583902768e3540ffe2d86c254556813c2f982814e5e     solve     elmer   size-0.05m
  stage:potential_distribution/read/989df5a88768e8d6ace02776366ba849d828dd094876ae1e5e64240eddf36e63      read      elmer   size-0.05m
  stage:potential_distribution/observe/426776ed10b2877dacb8bad107060e842bf69b14cd237e873b3d106589d36386   observe   elmer   size-0.05m
  stage:potential_distribution/mesh/909895cfc8d012f57048a55ec147548ed6762e491369c24126ae336a539160f7      mesh      elmer   size-0.025m             0.025 m
  stage:potential_distribution/convert/da3ed5742a63b361585b1b3f3c504f5a140fbf42327a723c803357f23b6bd5ab   convert   elmer   size-0.025m
  stage:potential_distribution/solve/b13740dd73e5afe3162c028007c3ea73a0081ac4d91633cf70514ec60e089b1b     solve     elmer   size-0.025m
  stage:potential_distribution/read/978ea2d0af91c292b3074a98e5429d805dad218b07d50a6b5c6e4e39333b6e3d      read      elmer   size-0.025m
  stage:potential_distribution/observe/490123926dd7fe998621f52799a3eace4dae7c8da6502f18b20bc64aa5f32f4c   observe   elmer   size-0.025m

  from                                                                                                    from port  to                                                                                                     to port
  stage:potential_distribution/geometry/8e4c6ce4461fefc38f08bc7773e71fa350264b4a8f827c386814bba1b50b42e3  output     stage:potential_distribution/mesh/26276feda88dc1ed5826599a331c05929ae5eda7c6e3fd0e45449e7949d5a27a     geometry
  stage:potential_distribution/mesh/26276feda88dc1ed5826599a331c05929ae5eda7c6e3fd0e45449e7949d5a27a      mesh       stage:potential_distribution/convert/afe69cb3cb23a8b2494d21386818a7f807a37626bd2d9dbc3a5e62b7eb1bbc1a  given
  stage:potential_distribution/geometry/8e4c6ce4461fefc38f08bc7773e71fa350264b4a8f827c386814bba1b50b42e3  groups     stage:potential_distribution/convert/afe69cb3cb23a8b2494d21386818a7f807a37626bd2d9dbc3a5e62b7eb1bbc1a  groups
  stage:potential_distribution/convert/afe69cb3cb23a8b2494d21386818a7f807a37626bd2d9dbc3a5e62b7eb1bbc1a   mesh       stage:potential_distribution/solve/ed29e31aea9a57632a520848be701997f39b3f5e91ea9afa2a51073a990aa8a1    mesh
  stage:potential_distribution/convert/afe69cb3cb23a8b2494d21386818a7f807a37626bd2d9dbc3a5e62b7eb1bbc1a   report     stage:potential_distribution/solve/ed29e31aea9a57632a520848be701997f39b3f5e91ea9afa2a51073a990aa8a1    report
  stage:potential_distribution/geometry/8e4c6ce4461fefc38f08bc7773e71fa350264b4a8f827c386814bba1b50b42e3  groups     stage:potential_distribution/solve/ed29e31aea9a57632a520848be701997f39b3f5e91ea9afa2a51073a990aa8a1    groups
  stage:potential_distribution/solve/ed29e31aea9a57632a520848be701997f39b3f5e91ea9afa2a51073a990aa8a1     elmer_vtu  stage:potential_distribution/read/8cf473043ff8b552adecd360a7f78012d169faa935013cdac7e877fd2d4a5547     outputs.elmer_vtu
  stage:potential_distribution/solve/ed29e31aea9a57632a520848be701997f39b3f5e91ea9afa2a51073a990aa8a1     status     stage:potential_distribution/read/8cf473043ff8b552adecd360a7f78012d169faa935013cdac7e877fd2d4a5547     outputs.status
  stage:potential_distribution/convert/afe69cb3cb23a8b2494d21386818a7f807a37626bd2d9dbc3a5e62b7eb1bbc1a   report     stage:potential_distribution/read/8cf473043ff8b552adecd360a7f78012d169faa935013cdac7e877fd2d4a5547     report
  stage:potential_distribution/read/8cf473043ff8b552adecd360a7f78012d169faa935013cdac7e877fd2d4a5547      nodes      stage:potential_distribution/observe/91be333ab528ed3a85354121476a76bcb35bf302a7b5060841c17562bdcbbea6  forms.form/nodes
  stage:potential_distribution/solve/ed29e31aea9a57632a520848be701997f39b3f5e91ea9afa2a51073a990aa8a1     elmer_vtu  stage:potential_distribution/observe/91be333ab528ed3a85354121476a76bcb35bf302a7b5060841c17562bdcbbea6  outputs.elmer_vtu
  stage:potential_distribution/solve/ed29e31aea9a57632a520848be701997f39b3f5e91ea9afa2a51073a990aa8a1     status     stage:potential_distribution/observe/91be333ab528ed3a85354121476a76bcb35bf302a7b5060841c17562bdcbbea6  outputs.status
  stage:potential_distribution/convert/afe69cb3cb23a8b2494d21386818a7f807a37626bd2d9dbc3a5e62b7eb1bbc1a   report     stage:potential_distribution/observe/91be333ab528ed3a85354121476a76bcb35bf302a7b5060841c17562bdcbbea6  report
  stage:potential_distribution/geometry/8e4c6ce4461fefc38f08bc7773e71fa350264b4a8f827c386814bba1b50b42e3  output     stage:potential_distribution/mesh/713d3355ff4d8bc9f3e63ff79aea87d818d5321ea307817068a179513f4e7434     geometry
  stage:potential_distribution/mesh/713d3355ff4d8bc9f3e63ff79aea87d818d5321ea307817068a179513f4e7434      mesh       stage:potential_distribution/convert/6679bea7fbeed90def67efae94b515d1d9966c325b008d0d90e0be160de12f9f  given
  stage:potential_distribution/geometry/8e4c6ce4461fefc38f08bc7773e71fa350264b4a8f827c386814bba1b50b42e3  groups     stage:potential_distribution/convert/6679bea7fbeed90def67efae94b515d1d9966c325b008d0d90e0be160de12f9f  groups
  stage:potential_distribution/convert/6679bea7fbeed90def67efae94b515d1d9966c325b008d0d90e0be160de12f9f   mesh       stage:potential_distribution/solve/874f4558459d3a7d41277583902768e3540ffe2d86c254556813c2f982814e5e    mesh
  stage:potential_distribution/convert/6679bea7fbeed90def67efae94b515d1d9966c325b008d0d90e0be160de12f9f   report     stage:potential_distribution/solve/874f4558459d3a7d41277583902768e3540ffe2d86c254556813c2f982814e5e    report
  stage:potential_distribution/geometry/8e4c6ce4461fefc38f08bc7773e71fa350264b4a8f827c386814bba1b50b42e3  groups     stage:potential_distribution/solve/874f4558459d3a7d41277583902768e3540ffe2d86c254556813c2f982814e5e    groups
  stage:potential_distribution/solve/874f4558459d3a7d41277583902768e3540ffe2d86c254556813c2f982814e5e     elmer_vtu  stage:potential_distribution/read/989df5a88768e8d6ace02776366ba849d828dd094876ae1e5e64240eddf36e63     outputs.elmer_vtu
  stage:potential_distribution/solve/874f4558459d3a7d41277583902768e3540ffe2d86c254556813c2f982814e5e     status     stage:potential_distribution/read/989df5a88768e8d6ace02776366ba849d828dd094876ae1e5e64240eddf36e63     outputs.status
  stage:potential_distribution/convert/6679bea7fbeed90def67efae94b515d1d9966c325b008d0d90e0be160de12f9f   report     stage:potential_distribution/read/989df5a88768e8d6ace02776366ba849d828dd094876ae1e5e64240eddf36e63     report
  stage:potential_distribution/read/989df5a88768e8d6ace02776366ba849d828dd094876ae1e5e64240eddf36e63      nodes      stage:potential_distribution/observe/426776ed10b2877dacb8bad107060e842bf69b14cd237e873b3d106589d36386  forms.form/nodes
  stage:potential_distribution/solve/874f4558459d3a7d41277583902768e3540ffe2d86c254556813c2f982814e5e     elmer_vtu  stage:potential_distribution/observe/426776ed10b2877dacb8bad107060e842bf69b14cd237e873b3d106589d36386  outputs.elmer_vtu
  stage:potential_distribution/solve/874f4558459d3a7d41277583902768e3540ffe2d86c254556813c2f982814e5e     status     stage:potential_distribution/observe/426776ed10b2877dacb8bad107060e842bf69b14cd237e873b3d106589d36386  outputs.status
  stage:potential_distribution/convert/6679bea7fbeed90def67efae94b515d1d9966c325b008d0d90e0be160de12f9f   report     stage:potential_distribution/observe/426776ed10b2877dacb8bad107060e842bf69b14cd237e873b3d106589d36386  report
  stage:potential_distribution/geometry/8e4c6ce4461fefc38f08bc7773e71fa350264b4a8f827c386814bba1b50b42e3  output     stage:potential_distribution/mesh/909895cfc8d012f57048a55ec147548ed6762e491369c24126ae336a539160f7     geometry
  stage:potential_distribution/mesh/909895cfc8d012f57048a55ec147548ed6762e491369c24126ae336a539160f7      mesh       stage:potential_distribution/convert/da3ed5742a63b361585b1b3f3c504f5a140fbf42327a723c803357f23b6bd5ab  given
  stage:potential_distribution/geometry/8e4c6ce4461fefc38f08bc7773e71fa350264b4a8f827c386814bba1b50b42e3  groups     stage:potential_distribution/convert/da3ed5742a63b361585b1b3f3c504f5a140fbf42327a723c803357f23b6bd5ab  groups
  stage:potential_distribution/convert/da3ed5742a63b361585b1b3f3c504f5a140fbf42327a723c803357f23b6bd5ab   mesh       stage:potential_distribution/solve/b13740dd73e5afe3162c028007c3ea73a0081ac4d91633cf70514ec60e089b1b    mesh
  stage:potential_distribution/convert/da3ed5742a63b361585b1b3f3c504f5a140fbf42327a723c803357f23b6bd5ab   report     stage:potential_distribution/solve/b13740dd73e5afe3162c028007c3ea73a0081ac4d91633cf70514ec60e089b1b    report
  stage:potential_distribution/geometry/8e4c6ce4461fefc38f08bc7773e71fa350264b4a8f827c386814bba1b50b42e3  groups     stage:potential_distribution/solve/b13740dd73e5afe3162c028007c3ea73a0081ac4d91633cf70514ec60e089b1b    groups
  stage:potential_distribution/solve/b13740dd73e5afe3162c028007c3ea73a0081ac4d91633cf70514ec60e089b1b     elmer_vtu  stage:potential_distribution/read/978ea2d0af91c292b3074a98e5429d805dad218b07d50a6b5c6e4e39333b6e3d     outputs.elmer_vtu
  stage:potential_distribution/solve/b13740dd73e5afe3162c028007c3ea73a0081ac4d91633cf70514ec60e089b1b     status     stage:potential_distribution/read/978ea2d0af91c292b3074a98e5429d805dad218b07d50a6b5c6e4e39333b6e3d     outputs.status
  stage:potential_distribution/convert/da3ed5742a63b361585b1b3f3c504f5a140fbf42327a723c803357f23b6bd5ab   report     stage:potential_distribution/read/978ea2d0af91c292b3074a98e5429d805dad218b07d50a6b5c6e4e39333b6e3d     report
  stage:potential_distribution/read/978ea2d0af91c292b3074a98e5429d805dad218b07d50a6b5c6e4e39333b6e3d      nodes      stage:potential_distribution/observe/490123926dd7fe998621f52799a3eace4dae7c8da6502f18b20bc64aa5f32f4c  forms.form/nodes
  stage:potential_distribution/solve/b13740dd73e5afe3162c028007c3ea73a0081ac4d91633cf70514ec60e089b1b     elmer_vtu  stage:potential_distribution/observe/490123926dd7fe998621f52799a3eace4dae7c8da6502f18b20bc64aa5f32f4c  outputs.elmer_vtu
  stage:potential_distribution/solve/b13740dd73e5afe3162c028007c3ea73a0081ac4d91633cf70514ec60e089b1b     status     stage:potential_distribution/observe/490123926dd7fe998621f52799a3eace4dae7c8da6502f18b20bc64aa5f32f4c  outputs.status
  stage:potential_distribution/convert/da3ed5742a63b361585b1b3f3c504f5a140fbf42327a723c803357f23b6bd5ab   report     stage:potential_distribution/observe/490123926dd7fe998621f52799a3eace4dae7c8da6502f18b20bc64aa5f32f4c  report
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
in elmer: 1 geometry stage: 1 needs update, in job geometry; 3 mesh stages: 3 waiting, each in its case's job; 3 convert stages: 3 waiting, each in its case's job; 3 solve stages: 3 waiting, each in its case's job; 3 read stages: 3 needs update, each in its case's job; 3 observe stages: 3 needs update, each in its case's job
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
| `blocked` | *needs attention* | a stage it takes from is held back, or blocked in turn: it does not run in this engine, and offers what the held-back stage offers |
| `in_job` | *waiting* | a job going holds it and has not reached it yet |
| `waiting` | *waiting* | a stage it takes from, in another job, has not finished — a mesh waiting on the geometry job, say |
| `to_prep` | *needs update* | not prepared for this machine yet: `study prep` writes it |
| `not_run` | *needs update* | prepared, not run: its job's next step — its launch, or, while a stage before it in the job waits, that stage's |
| `running` | *running* | its run goes now |
| `finished` | *up to date* | made and checked |
| `failed` | *failed* | as above |

Under the table come the next steps, each a command you can type as it
stands.

A **job** — the geometry job, or a case's, each a job folder under
`jobs/` (below) — has two states of its own, which `job status` and
`job list` show; otherwise it is in the state of its first stage it can
still run — not finished, and neither held back nor blocked — and that says
whether its launch is offered. A job whose every stage not finished is held
back or blocked reads as the first of them, and offers no launch:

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
├── solve/<id>/         one solve — Elmer's input as femkit rendered it, the groups check, Elmer's parser's status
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
body held at a potential, which reads no material, gets the map's
placeholder, its row `asked nothing`.
For a sweep, prep's preview shows the first case's input whole and, for
each other case, only the lines that differ from it — or `no difference`,
where none does: each size of a mesh sweep solves the same input on its
own mesh.

Before a solve runs, `bash run.sh --dry-run`, typed in its stage folder, enters
its environment as the run would and prints what it would run — Elmer's
command, the groups check before it with what it holds to the built
geometry (its `on_groups.json`, printed whole), and each line of the input
with where its value comes from, and the parameters block — and runs
nothing.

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

A solve whose case has a loop solves each set in turn on the one mesh,
in one run, each set's results in a folder of its own, `run-001/bias-2V/`.
How depends on the engine:

- **Elmer** runs once for each set. The solve holds one input for each
  set, in `sets/<set>/` of its folder, and its groups check stops a set
  alone. Launched again, its job's new run takes over each set already
  done and solves the rest.
- **NGSolve** runs once for every set. The solve holds one `tables.toml`
  for all of them: the first set's values, then, under `[sets.<set>]`,
  each set's values that differ from the first's; its parameters block
  lists those after the first set's, each starting `at <set>,`. Its groups
  check reads every set's values at once, so a set it stops stops the
  whole run. A set that fails is recorded in its folder, the next set
  still runs, and the run ends failed, naming the set. Launched again, the
  run solves every set.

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
1.000E+00`.

### Groups that share a piece

The input names each of your groups by its name — `left`, `right`,
`sides` — and Elmer finds each in its mesh by that name when it runs. A
name its mesh lacked, Elmer would skip without a word, leaving that
boundary free and the answer wrong. None reaches it: `project check` holds
every name your files use to the groups your component promises, and the
check of the stage that makes the engine's mesh holds every group it keeps
to have its elements there.

A piece may lie in two of your groups (chapter 3): an edge in both `sides`
and `bottom_a`. An engine's mesh gives each element one name, so the
tool that makes or reads it may keep such a piece in one group alone,
which would change your problem without a word. Each route says what it
keeps, as measured:

| route | a face two groups share | a body two groups share |
|---|---|---|
| Elmer: Gmsh's mesh, or your script's own, converted by ElmerGrid | kept in both | stops at the conversion |
| NGSolve: Netgen's mesh of your geometry | kept in both | kept in both |
| NGSolve: your script's own mesh, read by `readgmsh` | stops at the conversion | stops at the conversion |

Where a conversion does not keep it, its check fails once it made the
engine's mesh, `shared-not-kept`, and no stage takes that mesh: `bottom_a
and sides share a face, which readgmsh does not keep in both: the engine
would hold one of them wrong there`. It fails whether
or not your study uses those groups. A route that keeps the piece, or
groups that share none, solve it.

Each statement holds on a shared piece as written: two charges on one face
add. A value that fixes the potential, and a material's property, are one
value on a piece, so before the engine starts, each solve's run runs the
groups check on what its input states, and stops the run, *failed*, the
engine never started, where:

- two groups give one piece two values, `two-values`: a face held at 2 V on
  the surface of a body held at 1 V, or two materials of different
  permittivity on a body two groups share. The same value on both stands;
- a piece of a body, where the physics reads a property, takes a material
  from no group and is held by none, `unassigned`. A body group whose every
  piece other groups fill needs no material of its own.

`case show` says it beside the solve, *stopped before the command*, `what
ran before its command did not hold:` and the check's reason, naming the
groups, what they set and both values; its verdict lies in the run's
`before.json`. In Elmer's loop each set is checked alone: a set the check
stops is named with that reason, and the other sets run. NGSolve's check
reads every set at once, so a set it stops stops the whole run (see the
loop above). Change the condition or the material, prep again and launch
the case's job: the mesh already made is used, never made anew.

`result show` shows each case's observables in the engine, a row for each
case and a column for each observable, each value in your study's display
units, and whether its solve converged. `case show` says the **outcome** of
your values in the engine's **map** beside each solve: each line the
engine lacks, `unsupported`, by where you wrote it; empty where the map
writes every line, as for every solve that ran. Whether a written line
does what you meant is yours to judge from the results. `study flow` says
it as each solve's `outcomes`, and the page on its card. The
first digits of a case's ID after the command — `f212ee98` —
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
show` prints them, with a row of its own under them for each observe
stage that gave no values — its case not solved yet, the stage held back
or not run, or its observables not read — naming its observables part,
with the stage's state, or why its file does not read:

```text
[result show] `potential_distribution` in `elmer`: 3 cases with results
  case          point                        potential_centre      converged
  f212ee982e35  mesh:uniform:size = 0.1 m    0.5000000000000004 V  yes
  7aefb5af9b52  mesh:uniform:size = 0.05 m   0.500000000000002 V   yes
  373244f4a744  mesh:uniform:size = 0.025 m  0.5000000000000002 V  yes
```

The exact potential at the square's centre is half the bias, 0.5 V, for
any mesh: the difference is the last digits of a double.

A case whose observables hold a complex value, `amplitude`, and an array,
`profile` — over two axes you step together, `dataset` and `level`, and its
own `x` — shows in its row the dimensions the array lies over:

```text
[result show] `potential_distribution` in `elmer`: 1 case with results
  case          point                      amplitude      profile                 converged
  f212ee982e35  mesh:uniform:size = 0.1 m  1.5 - 0.25i V  over `samples` and `x`  yes
```

Named by its ID, the case shows the array whole: its coordinates `dataset`
and `level` stepped together, `level` in the `mV` its axis is written in,
and `x` in the `nm` its `dims` gives, where the function returned it in
metres:

```text
[result show] `potential_distribution` in `elmer`: 1 case with results
  case          point                      observable  value                   converged
  f212ee982e35  mesh:uniform:size = 0.1 m  amplitude   1.5 - 0.25i V           yes
  f212ee982e35  mesh:uniform:size = 0.1 m  profile     over `samples` and `x`  yes
`profile` of `f212ee982e35`, over `samples` and `x`
  dataset  level  x      value
  a        1 mV   0 nm   1 V
  a        1 mV   15 nm  2 V
  b        2 mV   0 nm   3 V
  b        2 mV   15 nm  4 V
```

On the page, `result show` is a form under Operations today.

`case show` shows one case in full, named by the first digits of its ID:
each of its stages with its state, its folder, what it was prepared with
(its machine and its environment, a solve's input files with their
SHA-256) and the install of that environment its newest run entered (its
version, install fingerprint and lock's SHA-256, as the install recorded
them: `version 26.2, install fingerprint c2c3a58a8d1d, lock af26b4741649`
for Elmer's solve); for a solve, where its newest run is or got to
(Following a job, below); and each run with what it read from the stages
before it and how it ended:

```bash
femkit case show f212ee98 --project square
```

On the page, `case show` is a form under Operations; in Runs, choose the
case's job, and select one of its stages to see its folder, its runs and
its next steps.

Each stage's folder holds femkit's programs as one zip, `femkit.zip`, with
every file of femkit's it runs; each run keeps its own copy of the zip and
of the folder's `prepared.json`. A run's log, `run.log`, names the install
it entered, as its start record keeps it; a run whose environment has no
record of its install says why, and runs all the same.

A change to femkit's code makes no stage anew, and changes nothing in a
stage's folder: each stage runs what it was prepared with. To run with the
newer code after you update femkit, prep the study again:
`study prep` prepares again every stage and job that is not running, and
the stages a job runs next run with the newer code. A stage that finished
is kept as it is, with its runs: prep only puts femkit's newer programs,
and the run script that runs them, in its folder, and its state reads
`refreshed`. It runs them once you launch its job with `--cold`, which
runs every stage of the job again, finished ones included; `case show`
offers that line. A plain launch keeps it.

A change to what a stage reads, such as the file formats a mesher reads and
writes, does make it anew.

The files in a stage's folder are femkit's. If you edit femkit's zip
there, its run script or an input, the next run of it stops as it opens,
`prepared-changed`, naming the file; preparing it again puts femkit's file
back in place of your edit. Leave a stage's files alone while a job has
it.

Once, after an update of femkit that changes how a stage's record is
written, every stage of that kind is made anew. The update that hands your
`observe.py` to its program as your `geometry.py` is handed makes every
observe stage anew, once, at your next `study prep`. The folders the
earlier femkit made stay where they are, with their runs and results;
`study prep` and `study flow` list them among the folders your study no
longer makes (below). Remove them when you no longer need them.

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
NGSolve's parser reads what it wrote, `nodes.npz`, in `toolbox`, into
the same form Elmer's read gives, so your `observe.py` serves both engines.

A component whose script writes its own mesh (chapter 3) takes another
route in NGSolve. The pass-through takes the script's `mesh.msh` on
unchanged, in `gmsh`, and writes its map of each group's regions. NGSolve's
conversion, `readgmsh`, in `ngsolve`, reads that mesh as the solve will and
reports each group's regions and elements; its check holds each group it
keeps to have them. The solve then reads the pass-through's own
`mesh.msh`, the very file the conversion read. `readgmsh` keeps a piece two
of your groups share in one of them alone, so its check stops a component
whose groups share one (above, *Groups that share a piece*). Netgen's
mesh of your geometry keeps it in both: its region is named after both
groups, `bottom_a+sides`, and NGSolve takes each group whole.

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
writes the solves all the same.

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
  case          point                        potential_centre       converged
  f212ee982e35  mesh:uniform:size = 0.1 m    0.49999999999999944 V  not reported
  7aefb5af9b52  mesh:uniform:size = 0.05 m   0.5000000000000004 V   not reported
  373244f4a744  mesh:uniform:size = 0.025 m  0.4999999999999984 V   not reported
```

Netgen's meshes are not Gmsh's, so the last digits differ from Elmer's;
each differs from the exact 0.5 V only in the last digits of a double.

### The two engines side by side — `result compare`

Once a study has run in both engines, `result compare` sets their answers
side by side, case by case:

```bash
femkit result compare --project square potential_distribution --engine elmer --engine ngsolve
```

It pairs each case with itself, by its ID: the same case, its geometry and
its mesh recipe the study's, solved by each engine. For each observable it
shows the value in each engine, A first — the engine you named first — then
B, in your study's display units; their difference, A − B, computed exactly
from the two values the engines' results hold, then shown in your display
unit; and its relative size, |A − B| / max(|A|, |B|), a complex value's by
its modulus, and 0 where both are 0. A count's difference is a whole number.
Under them, each engine's solve of each case: whether it converged, and, for
each group your `observe.py` reads, its elements in that engine's mesh, a
column of its own. The square's script reads no group, so its comparison has
no such column:

```text
[result compare] `potential_distribution` in `elmer` and `ngsolve`: 3 cases compared
  case          point                        observable        elmer                 ngsolve                difference  relative size
  f212ee982e35  mesh:uniform:size = 0.1 m    potential_centre  0.5000000000000004 V  0.49999999999999944 V  9.6e-16 V   1.9199999999999985e-15
  7aefb5af9b52  mesh:uniform:size = 0.05 m   potential_centre  0.500000000000002 V   0.5000000000000004 V   1.6e-15 V   3.1999999999999873e-15
  373244f4a744  mesh:uniform:size = 0.025 m  potential_centre  0.5000000000000002 V  0.4999999999999984 V   1.8e-15 V   3.5999999999999985e-15
each engine's solve of each case compared
  case          engine   converged
  f212ee982e35  elmer    yes
  f212ee982e35  ngsolve  not reported
  7aefb5af9b52  elmer    yes
  7aefb5af9b52  ngsolve  not reported
  373244f4a744  elmer    yes
  373244f4a744  ngsolve  not reported
```

Each engine meshed the square its own way here, Gmsh for Elmer and Netgen
for NGSolve, so the last digits differ. A component whose script writes its
own mesh (chapter 3) gives both engines the very same mesh.

The layered capacitor's scripts read three groups, its two layers `low`
and `high` and the interface between them, `middle` (chapter 3). Its
demo, run in both engines, has one case, at `no axis`, since its study
varies nothing, and its comparison has a column for each group:

```text
[result compare] `potential_distribution` in `elmer` and `ngsolve`: 1 case compared
  case          point    observable        elmer                      ngsolve                     difference    relative size
  c305c38dbda3  no axis  energy_high       1.416670051008001e-12 J/m  1.4166700510080059e-12 J/m  -4.9e-27 J/m  3.4588152664860062e-15
  c305c38dbda3  no axis  energy_low        5.666680204032e-12 J/m     5.6666802040319945e-12 J/m  5.5e-27 J/m   9.705859166159753e-16
  c305c38dbda3  no axis  potential_high    0.8999999999999999 V       0.8999999999999997 V        2e-16 V       2.2222222222222224e-16
  c305c38dbda3  no axis  potential_low     0.3999999999999999 V       0.3999999999999997 V        2e-16 V       5.000000000000001e-16
  c305c38dbda3  no axis  potential_middle  0.8 V                      0.7999999999999996 V        4e-16 V       5e-16
each engine's solve of each case compared
  case          engine   converged     low  high  middle
  c305c38dbda3  elmer    yes           22   22    4
  c305c38dbda3  ngsolve  not reported  14   14    4
```

Each engine meshed the slab its own way, Gmsh for Elmer and Netgen for
NGSolve, so their counts differ: each layer holds 22 elements in Elmer's
mesh and 14 in NGSolve's. The interface holds 4 in both, the segments of
each mesh along it. The five values differ only in the last digits of a
double: the exact potential is linear in each layer, so first-order
elements reproduce it on any mesh
([its benchmark](../science/electrostatics.md), § 9.1).

An array is compared point by point where both engines hold it at the same
coordinates: its row gives its largest difference, and a line under the
rows says where it lies. As with `result show`, the first digits of a
case's ID after the study compare that case alone, each array whole: a
table of its own gives every point, with A, B and A − B at each. Without
one, each case holding an array has a next step that compares it so.
Where the two engines hold an array at different coordinates, its row
says so, and nothing of it is compared: femkit never resamples one onto
the other. An observe stage that gave no values in one engine — its case
not solved there, the stage held back or not run, or its observables not
read — is a row of its own, naming its observables part, with that
stage's state, or why its file does not read: that part's observables
are not compared for that case, and every other part's are. Where an engine's mesh report cannot be read, that engine's row
says why in place of its mesh. `result compare` judges nothing — no
tolerance, no verdict: what agreement means is yours to say. It changes
nothing.

It takes exactly two engines. Naming one twice is refused, `same-engine`;
naming fewer is refused, `engine-unchosen`. Each refusal offers each pair
of engines that can solve the study as a next step, every engine you named
that can solve it kept where you named it: `--engine ngsolve` alone is
offered back as `--engine ngsolve --engine elmer`.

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
  ! `ngsolve` cannot take `study:potential_distribution:numerics.solver.kind`: femkit's library for NGSolve solves a step directly alone: an iterative solve is not built. It holds back 3 solves of `potential_distribution` (`f32cc9d59283`, `cc6fcb271372` and `0f459c687aa7`)
      studies/potential_distribution.toml, line 47: numerics.solver.kind
      femkit study prep --project square potential_distribution --machine local --engine ENGINE   # Prepare in another engine, which takes every line of the case
```

Each such solve reads *needs attention*, held back, in `study flow`,
`case show` and on the page, each with the warning prep gave — the line
and its reason — and `case show` says its lines `unsupported`. The
stages that take from it, directly or through another — its read,
translate and observe stages — read *needs attention* too, `blocked`, and
offer what it offers. Its case's job names it held back and runs it not,
nor the stages that take from it, directly or through another; it runs
every other stage. Its one next step is the study's prep, asking for the engine — `ENGINE` above
— among the others whose map takes every line of the case, here Elmer
alone, the one choice the page offers; where none does, it offers no step,
and the line is yours to change. A material on a face is such a line in
both engines: neither has a place for it, so its solve is held back.

### A solve run by hand

A run's folder holds everything its solve read — the tables, the mesh its
launch linked in, femkit's programs — so a solve runs again by hand, with
nothing of femkit's but those files. `bash run.sh --dry-run`, typed in the
solve's folder, prints how its run enters `ngsolve`, your activation
(chapter 1), and the command:

```text
the command: /home/you/miniforge3/envs/femkit-ngsolve/bin/python femkit.zip programs/engines/ngsolve/solve.py tables.toml messages.jsonl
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
python femkit.zip programs/engines/ngsolve/solve.py tables.toml messages.jsonl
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

### Where a solve is, while it runs

Beside every run, its **monitor** looks at what the run has written, every
10 seconds. For a solve, it reads the engine's own reports, and says where
the solve is in **solver phases**, the pieces of its work as its engine
reports them: in Elmer, the assembly and the solve of each solver; in
NGSolve, each piece femkit's main loop names as it begins it, as `export`.
`job status` of the solve's job says it beside the running solve's state.
The Laplace square on a mesh of 0.002 m, its bias looped at 1 V and 2 V as
chapter 5 shows, in NGSolve:

```text
running, last wrote at `2026-12-24T20:04:06+00:00`; solver phase `export` underway, 3 solver phases done; at the set `bias-1V`; 0 of 2 sets done, 1 running, 1 not run
```

and in Elmer, as its second set begins:

```text
running, last wrote at `2026-12-24T20:02:02+00:00`; no solver phase reported yet; at the set `bias-2V`; 1 of 2 sets done, 1 running
```

Elmer reports a solver phase once it has ended, so a set it has just begun
shows none yet; femkit's main loop reports each one as it starts. Where
the engine reports its iterations, as Elmer does for an iterative solver,
the last one shows too, with its solver and its residual.

`case show` says where each solve's newest run is, or, once it is over,
where it got to: for that case in Elmer,
`2 solver phases done, the last StatElecSolver: solve; at the set bias-2V`.
A run stopped before its end, cancelled or past its time limit, names the
solver phase it did not finish, where its engine reports one underway, as
femkit's main loop does; Elmer's says the last one it finished. The NGSolve
run above, cancelled by `job cancel` in its second set, reads
`solver phase export not finished, 3 solver phases done; at the set bias-2V`,
and `job status` counts its sets `1 of 2 sets done, 1 failed`: a set that
had started when the run stopped reads failed, and a set it never reached,
not run.

Each time where the solve is moves while it runs, the monitor writes a
`[STATUS]` line into the run's `monitor.log`:

```text
[2026-12-24T20:04:06+00:00] [STATUS] solver phase `export` underway, 3 solver phases done; at the set `bias-1V`; 0 of 2 sets done | cpu 100% mem 0.677 GB
```

It also writes where the solve is, whole, into the run's `progress.json`,
which `job status` and `case show` read. Beside it, `reading.json` records
how far it has read the run's log and, for NGSolve, its messages, so each
look reads only what is new. As the run ends, the monitor's closing
`[STATUS]` line says how the run's records stand, as
`[STATUS] ended.json: exit 0; checked.json: passed`, and its last look at
where the solve is goes into `progress.json` alone: so `progress.json`
holds where the solve got to, which the last `[STATUS]` line of where it is
may not, and a solve shorter than the monitor's 10 seconds leaves no such
line, only the closing one.

Inside a job sent to a cluster's scheduler, which holds the job to its
time limit, the monitor also counts the time left: each `[STATUS]` line ends
with it. It warns once, on a `[WALL]` line and in `progress.json`: for a
loop, where the sets left need more time than is left, at the pace of the
sets it timed; before it has timed a set, and for a solve with no loop,
where the time left is less than the longest solver phase so far. The
warning stops nothing. Sending a job to a scheduler is not built yet
(above). Anywhere else, on a machine with no scheduler or in a job you
start with `bash job.sh` inside an allocation a scheduler gave you, the
monitor counts no time left: it shows progress alone, with no warning.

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

A mistake stops the study until you fix it. While a part the study uses,
an observables part that reads it, or a translator of yours that serves it
(chapter 3) has an error, or any observables file cannot be read, `study
prep` refuses and writes nothing, and so do `study flow`, `result show`
and `result compare` of that study: each names the part to fix
(chapter 4). What already ran stays where it is, and shows again once the
part is fixed.

## A study's name

A study's folder under `runs/` holds a run folder for each machine it is
prepared for, named by the machine's record, so a study's name may not have
that name as one of its steps — `sweeps/local` cannot be prepared for
`local`. `study prep` says so, `machine-in-name`, before anything is
written.

## What is not built yet

Output translators that come with femkit; `study match`, which says the
outcome of each of a study's values in an engine's map before prep;
submitting a job through a cluster's scheduler; Runs drawing one job at a
time; seeing a solve's fields from femkit.
