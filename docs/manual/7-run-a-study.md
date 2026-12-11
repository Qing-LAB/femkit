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
`runs/<study>/<machine>/`, kept with everything it made. Each runs in its
own environment: in Elmer, the geometry and Gmsh's mesh in `gmsh`,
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

Two commands set this up, and three jobs run it:

- `study prep --engine elmer` gets a study ready to run, in one step: it
  works out every value, writes the cases, writes each stage the engine's
  route composes for a machine, prepares each to run, and writes the
  study's three **jobs**, each in a **job folder** under
  `runs/<study>/<machine>/launch/` with the resources the study states for it
  (chapter 3): its **meshing** — the geometries, the meshes and the
  conversions, one after another; its **solves**; and its
  **observables** — the reads, then the observe stages. It plans all of
  it first and writes nothing if any of it is refused; `--dry-run` shows
  the whole plan and writes nothing. An engine whose route cannot make the
  study's mesh is refused at once, the error at the study's `mesh`
  (chapter 3). Anything femkit cannot write for that engine refuses it
  too, every such line named in one message — with Elmer, a material on
  anything but a body, a condition on a body, anything on a group Elmer's
  mesh does not keep, or a source (chapter 3). femkit finds these before
  it reads the machine, so you meet them even on a machine it has no
  record of yet.
- `study flow --engine elmer` shows a study's stages, the same on every
  machine, and, for the machine, each with a word that says where it
  stands, and what to do next.

On the page, Runs is `study flow`: it draws the stages for the study, the
engine and the machine chosen in its header, and its Prepare, after those
choosers, is `study prep`. Each job's launch is its next step there once
the job's stages offer it, and selecting a stage shows its folder and its
own next steps.

To follow along, start the Laplace project and prep its study. On a
machine femkit has no record of yet, prep writes nothing, and says what
writes the record:

```console
$ femkit config set paths.projects ~/femkit-projects --yes
[config set] plan: 1 step
  1. set paths.projects: unset -> ~/femkit-projects
[config set] 1 step; logs in `~/.local/share/femkit/state/operations/config/20261130T170843.769779Z`
[1/1] set paths.projects: unset -> ~/femkit-projects
[config set] set paths.projects: unset -> ~/femkit-projects, in ~/.local/share/femkit/config/config.toml
$ femkit project new square --from laplace_square --yes
[project new] plan: 3 steps
  1. make the projects root ~/femkit-projects
  2. make the global library ~/femkit-projects/materials, with a copy of femkit's materials: vacuum
  3. copy 10 files of laplace_square to ~/femkit-projects/square
[project new] 3 steps; logs in `~/.local/share/femkit/state/operations/project.new/20261130T220444.918776Z`
[1/3] make the projects root ~/femkit-projects
[2/3] make the global library ~/femkit-projects/materials, with a copy of femkit's materials: vacuum
[3/3] copy 10 files of laplace_square to ~/femkit-projects/square
[project new] made ~/femkit-projects/square from laplace_square: 10 files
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
[study flow] potential_distribution: 16 stages, 3 cases
  node                                                                                                    kind                engine  box
  stage:potential_distribution/geometry/5b678f0f2df588edcaf155982d8d2d3bbafd8f688a3ffd7a667324bb193a71f7  geometry                    shared by 3 cases
  stage:potential_distribution/mesh/3703a253652adedaf8f3f21484df93e50e19701798e459797d0a6b9ccf386e2b      mesh: gmsh          elmer   57da87ceddc0
  stage:potential_distribution/convert/b27654d9b7beb484d8034c8cadf62a482cbbb6bb8364626abeba4fbd1be95e42   convert: elmergrid  elmer   57da87ceddc0
  stage:potential_distribution/solve/5abcbaed3c53d488a5b02d6dadde1650a19b5a1e633e5738147749bbee628d4a     solve: elmer        elmer   57da87ceddc0
  stage:potential_distribution/read/be4ff771ce43e7d830acb21a96df575b50a0aca2bf109aa6caa98e23661d9028      read: elmer         elmer   57da87ceddc0
  stage:potential_distribution/observe/c39c516608d67ea3f6108efd3a596576799f18d3a6e68f993939498f24a55a5d   observe             elmer   57da87ceddc0
  stage:potential_distribution/mesh/ee354b55d13427912466c55b4253f10388705f43a03918e5f971495bc16a13f2      mesh: gmsh          elmer   698ef93242b0
  stage:potential_distribution/convert/bfdf3d7fcc99361470d26dac5653a99b2c9e551e826e52f1ff6509d161927b47   convert: elmergrid  elmer   698ef93242b0
  stage:potential_distribution/solve/e03ef77338d8517f08746281176210deaef02fd0863e54414ff0ad4e31fd5718     solve: elmer        elmer   698ef93242b0
  stage:potential_distribution/read/306c76f0368401c72edbb0748dddc8ac9da9ad951e5bd85e27cee48dcf797137      read: elmer         elmer   698ef93242b0
  stage:potential_distribution/observe/12aafeccc67058157184b37a6516bc41359902ebdb7972f28caffdc367c13331   observe             elmer   698ef93242b0
  stage:potential_distribution/mesh/ae5e78cdea5d88d78a06c901c394f8ad3dc8bdf8fcb4f36d5543f21bdc4af4e4      mesh: gmsh          elmer   0b8dd2b34919
  stage:potential_distribution/convert/0a8496b7724e9ff93119817542abe54501035681733355310aa270d5041ca976   convert: elmergrid  elmer   0b8dd2b34919
  stage:potential_distribution/solve/2842d4d6d9c658cc6c1163c0cb0ac8e8677828be756cbfbffe4733dc322e4385     solve: elmer        elmer   0b8dd2b34919
  stage:potential_distribution/read/2d1f59774c7c76b8975055013825ed17517172580901699e8b7a63b6618b538c      read: elmer         elmer   0b8dd2b34919
  stage:potential_distribution/observe/6ff9f95b742c243724b53da869dbfb9bb6401cd87abe93d39f102e131e58bfe1   observe             elmer   0b8dd2b34919

  from                                                                                                    from port  to                                                                                                     to port
  stage:potential_distribution/geometry/5b678f0f2df588edcaf155982d8d2d3bbafd8f688a3ffd7a667324bb193a71f7  output     stage:potential_distribution/mesh/3703a253652adedaf8f3f21484df93e50e19701798e459797d0a6b9ccf386e2b     geometry
  stage:potential_distribution/mesh/3703a253652adedaf8f3f21484df93e50e19701798e459797d0a6b9ccf386e2b      mesh       stage:potential_distribution/convert/b27654d9b7beb484d8034c8cadf62a482cbbb6bb8364626abeba4fbd1be95e42  given
  stage:potential_distribution/convert/b27654d9b7beb484d8034c8cadf62a482cbbb6bb8364626abeba4fbd1be95e42   mesh       stage:potential_distribution/solve/5abcbaed3c53d488a5b02d6dadde1650a19b5a1e633e5738147749bbee628d4a    mesh
  stage:potential_distribution/convert/b27654d9b7beb484d8034c8cadf62a482cbbb6bb8364626abeba4fbd1be95e42   report     stage:potential_distribution/solve/5abcbaed3c53d488a5b02d6dadde1650a19b5a1e633e5738147749bbee628d4a    report
  stage:potential_distribution/solve/5abcbaed3c53d488a5b02d6dadde1650a19b5a1e633e5738147749bbee628d4a     elmer_vtu  stage:potential_distribution/read/be4ff771ce43e7d830acb21a96df575b50a0aca2bf109aa6caa98e23661d9028     outputs.elmer_vtu
  stage:potential_distribution/solve/5abcbaed3c53d488a5b02d6dadde1650a19b5a1e633e5738147749bbee628d4a     status     stage:potential_distribution/read/be4ff771ce43e7d830acb21a96df575b50a0aca2bf109aa6caa98e23661d9028     outputs.status
  stage:potential_distribution/convert/b27654d9b7beb484d8034c8cadf62a482cbbb6bb8364626abeba4fbd1be95e42   report     stage:potential_distribution/read/be4ff771ce43e7d830acb21a96df575b50a0aca2bf109aa6caa98e23661d9028     report
  stage:potential_distribution/read/be4ff771ce43e7d830acb21a96df575b50a0aca2bf109aa6caa98e23661d9028      nodes      stage:potential_distribution/observe/c39c516608d67ea3f6108efd3a596576799f18d3a6e68f993939498f24a55a5d  forms.form/nodes
  stage:potential_distribution/solve/5abcbaed3c53d488a5b02d6dadde1650a19b5a1e633e5738147749bbee628d4a     elmer_vtu  stage:potential_distribution/observe/c39c516608d67ea3f6108efd3a596576799f18d3a6e68f993939498f24a55a5d  outputs.elmer_vtu
  stage:potential_distribution/solve/5abcbaed3c53d488a5b02d6dadde1650a19b5a1e633e5738147749bbee628d4a     status     stage:potential_distribution/observe/c39c516608d67ea3f6108efd3a596576799f18d3a6e68f993939498f24a55a5d  outputs.status
  stage:potential_distribution/convert/b27654d9b7beb484d8034c8cadf62a482cbbb6bb8364626abeba4fbd1be95e42   report     stage:potential_distribution/observe/c39c516608d67ea3f6108efd3a596576799f18d3a6e68f993939498f24a55a5d  report
  stage:potential_distribution/geometry/5b678f0f2df588edcaf155982d8d2d3bbafd8f688a3ffd7a667324bb193a71f7  groups     stage:potential_distribution/observe/c39c516608d67ea3f6108efd3a596576799f18d3a6e68f993939498f24a55a5d  groups
  stage:potential_distribution/geometry/5b678f0f2df588edcaf155982d8d2d3bbafd8f688a3ffd7a667324bb193a71f7  output     stage:potential_distribution/mesh/ee354b55d13427912466c55b4253f10388705f43a03918e5f971495bc16a13f2     geometry
  stage:potential_distribution/mesh/ee354b55d13427912466c55b4253f10388705f43a03918e5f971495bc16a13f2      mesh       stage:potential_distribution/convert/bfdf3d7fcc99361470d26dac5653a99b2c9e551e826e52f1ff6509d161927b47  given
  stage:potential_distribution/convert/bfdf3d7fcc99361470d26dac5653a99b2c9e551e826e52f1ff6509d161927b47   mesh       stage:potential_distribution/solve/e03ef77338d8517f08746281176210deaef02fd0863e54414ff0ad4e31fd5718    mesh
  stage:potential_distribution/convert/bfdf3d7fcc99361470d26dac5653a99b2c9e551e826e52f1ff6509d161927b47   report     stage:potential_distribution/solve/e03ef77338d8517f08746281176210deaef02fd0863e54414ff0ad4e31fd5718    report
  stage:potential_distribution/solve/e03ef77338d8517f08746281176210deaef02fd0863e54414ff0ad4e31fd5718     elmer_vtu  stage:potential_distribution/read/306c76f0368401c72edbb0748dddc8ac9da9ad951e5bd85e27cee48dcf797137     outputs.elmer_vtu
  stage:potential_distribution/solve/e03ef77338d8517f08746281176210deaef02fd0863e54414ff0ad4e31fd5718     status     stage:potential_distribution/read/306c76f0368401c72edbb0748dddc8ac9da9ad951e5bd85e27cee48dcf797137     outputs.status
  stage:potential_distribution/convert/bfdf3d7fcc99361470d26dac5653a99b2c9e551e826e52f1ff6509d161927b47   report     stage:potential_distribution/read/306c76f0368401c72edbb0748dddc8ac9da9ad951e5bd85e27cee48dcf797137     report
  stage:potential_distribution/read/306c76f0368401c72edbb0748dddc8ac9da9ad951e5bd85e27cee48dcf797137      nodes      stage:potential_distribution/observe/12aafeccc67058157184b37a6516bc41359902ebdb7972f28caffdc367c13331  forms.form/nodes
  stage:potential_distribution/solve/e03ef77338d8517f08746281176210deaef02fd0863e54414ff0ad4e31fd5718     elmer_vtu  stage:potential_distribution/observe/12aafeccc67058157184b37a6516bc41359902ebdb7972f28caffdc367c13331  outputs.elmer_vtu
  stage:potential_distribution/solve/e03ef77338d8517f08746281176210deaef02fd0863e54414ff0ad4e31fd5718     status     stage:potential_distribution/observe/12aafeccc67058157184b37a6516bc41359902ebdb7972f28caffdc367c13331  outputs.status
  stage:potential_distribution/convert/bfdf3d7fcc99361470d26dac5653a99b2c9e551e826e52f1ff6509d161927b47   report     stage:potential_distribution/observe/12aafeccc67058157184b37a6516bc41359902ebdb7972f28caffdc367c13331  report
  stage:potential_distribution/geometry/5b678f0f2df588edcaf155982d8d2d3bbafd8f688a3ffd7a667324bb193a71f7  groups     stage:potential_distribution/observe/12aafeccc67058157184b37a6516bc41359902ebdb7972f28caffdc367c13331  groups
  stage:potential_distribution/geometry/5b678f0f2df588edcaf155982d8d2d3bbafd8f688a3ffd7a667324bb193a71f7  output     stage:potential_distribution/mesh/ae5e78cdea5d88d78a06c901c394f8ad3dc8bdf8fcb4f36d5543f21bdc4af4e4     geometry
  stage:potential_distribution/mesh/ae5e78cdea5d88d78a06c901c394f8ad3dc8bdf8fcb4f36d5543f21bdc4af4e4      mesh       stage:potential_distribution/convert/0a8496b7724e9ff93119817542abe54501035681733355310aa270d5041ca976  given
  stage:potential_distribution/convert/0a8496b7724e9ff93119817542abe54501035681733355310aa270d5041ca976   mesh       stage:potential_distribution/solve/2842d4d6d9c658cc6c1163c0cb0ac8e8677828be756cbfbffe4733dc322e4385    mesh
  stage:potential_distribution/convert/0a8496b7724e9ff93119817542abe54501035681733355310aa270d5041ca976   report     stage:potential_distribution/solve/2842d4d6d9c658cc6c1163c0cb0ac8e8677828be756cbfbffe4733dc322e4385    report
  stage:potential_distribution/solve/2842d4d6d9c658cc6c1163c0cb0ac8e8677828be756cbfbffe4733dc322e4385     elmer_vtu  stage:potential_distribution/read/2d1f59774c7c76b8975055013825ed17517172580901699e8b7a63b6618b538c     outputs.elmer_vtu
  stage:potential_distribution/solve/2842d4d6d9c658cc6c1163c0cb0ac8e8677828be756cbfbffe4733dc322e4385     status     stage:potential_distribution/read/2d1f59774c7c76b8975055013825ed17517172580901699e8b7a63b6618b538c     outputs.status
  stage:potential_distribution/convert/0a8496b7724e9ff93119817542abe54501035681733355310aa270d5041ca976   report     stage:potential_distribution/read/2d1f59774c7c76b8975055013825ed17517172580901699e8b7a63b6618b538c     report
  stage:potential_distribution/read/2d1f59774c7c76b8975055013825ed17517172580901699e8b7a63b6618b538c      nodes      stage:potential_distribution/observe/6ff9f95b742c243724b53da869dbfb9bb6401cd87abe93d39f102e131e58bfe1  forms.form/nodes
  stage:potential_distribution/solve/2842d4d6d9c658cc6c1163c0cb0ac8e8677828be756cbfbffe4733dc322e4385     elmer_vtu  stage:potential_distribution/observe/6ff9f95b742c243724b53da869dbfb9bb6401cd87abe93d39f102e131e58bfe1  outputs.elmer_vtu
  stage:potential_distribution/solve/2842d4d6d9c658cc6c1163c0cb0ac8e8677828be756cbfbffe4733dc322e4385     status     stage:potential_distribution/observe/6ff9f95b742c243724b53da869dbfb9bb6401cd87abe93d39f102e131e58bfe1  outputs.status
  stage:potential_distribution/convert/0a8496b7724e9ff93119817542abe54501035681733355310aa270d5041ca976   report     stage:potential_distribution/observe/6ff9f95b742c243724b53da869dbfb9bb6401cd87abe93d39f102e131e58bfe1  report
  stage:potential_distribution/geometry/5b678f0f2df588edcaf155982d8d2d3bbafd8f688a3ffd7a667324bb193a71f7  groups     stage:potential_distribution/observe/6ff9f95b742c243724b53da869dbfb9bb6401cd87abe93d39f102e131e58bfe1  groups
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

This prep writes the cases, the study's stages and its three jobs; its
preview shows every folder it would write and how each job fits the
machine, and it asks before it writes. What it prints
names the machine first — `for local`, the name of the record `job probe
--write` wrote — then, in Elmer, what each kind of its stages stands at:

```text
in elmer: 1 geometry stage: 1 needs update, in job mesh-elmer-potential_distribution-001; 3 mesh stages: 3 needs update, in job mesh-elmer-potential_distribution-001; 3 convert stages: 3 needs update, in job mesh-elmer-potential_distribution-001; 3 solve stages: 3 waiting, in job solves-elmer-potential_distribution-001; 3 read stages: 3 waiting, in job observe-elmer-potential_distribution-001; 3 observe stages: 3 waiting, in job observe-elmer-potential_distribution-001
```

Then a table of the stages, one row each: the stage, the state it is in,
and what prep does to it, in plain words — writes its folder, prepares it,
puts it in its job, uses it as it is, or leaves it to the job that has it.
Where you changed a study's resources while a job is not launched yet, a
line says that prep states that job's resources again, and how they
differ. Only what prep writes is a step of its plan; a prep with nothing to
write asks nothing.

The machine `study prep` and `study flow` use is this one. To make the
stages for another machine — the cluster whose record you carried over
(chapter 1) — name it, `--machine NAME` (today still spelt `--target
NAME`); with records of other machines here and none named, femkit
refuses, and names the machines to choose from. Prep's next step is then
each job's path from the project's folder. The study's run folder for that
machine is what you copy there, and its jobs run from it. That does not
work yet: today, copy the whole project to that machine, and type the line
there, in the project's folder. A machine that runs jobs through a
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
| `waiting` | *waiting* | a stage it takes from has not finished, and is not placed before it in the job that holds it — a solve waiting on its conversion, say |
| `to_prep` | *needs update* | no stage folder for this machine yet: `study prep` writes it |
| `unprepared`, `stale` | *needs update* | written, to be prepared — again, after a change |
| `in_launch` | *needs update* | in a job not launched yet: launch that job |
| `prepared`, `pending` | *needs update* | prepared, never launched |
| `held`, `queued` | *waiting* | its job has it and has not started it |
| `running` | *running* | its job runs it now |
| `finished` | *up to date* | made and checked |
| `failed` | *failed* | as above |
| `unreadable` | *needs attention* | a record of its run does not read |

Under the table come the next steps, each a command you can type as it
stands.

A **job** — one of the study's three, each a job folder under `launch/`
(below) — has states of its own, which `job status` and `job list` show,
and which say whether its launch is offered:

| state | word | it means |
|---|---|---|
| `prepared` | *needs update* | written and prepared, never launched: launch it |
| `unready` | *waiting* | none of its stages has what it takes from finished yet — the solve job while no conversion has finished: launch the job before it first |
| `launched` | *running* | launched; its stages' states say how it goes. Launched again, it goes on: the stages that finished are kept, the rest run anew. Where one of its stages waits on a stage outside it that has not finished — a solve whose conversion failed — its next steps are that stage's, which runs first |
| `done` | *up to date* | every stage in it finished: its next step is the next job's launch, or `result show` |
| `regrouped` | *needs update* | one of its stages was prepared apart from it since: `study prep` writes the job again |

A job goes whole the first time: one of its stages launched alone, before
its job ever ran, is refused, its job's launch the next step; once it has
run, a stage may be launched alone again.

## What `study prep` writes

Under the project's `runs/potential_distribution/local/`, the run folder
of this machine's record, `local`:

```text
runs/potential_distribution/local/
├── geometry/<id>/      one geometry stage — your script, its inputs, its check
├── mesh/<id>/          one mesh stage — Gmsh's meshing of it, the recipe, the mesh's check
├── convert/<id>/       one conversion — ElmerGrid's, partitioned in place, its report of each group's regions
├── solve/<id>/         one solve — Elmer's input as femkit rendered it, the names check, Elmer's parser's status
├── read/<id>/          one read — Elmer's parser reading the solve's files into nodes.nc
├── observe/<id>/       one observe stage — your observe.py, run on the read's form
└── launch/
    ├── geometries-potential_distribution-001/          a batch: its geometries
    ├── meshes-elmer-potential_distribution-001/        a batch: its meshes in Elmer
    ├── conversions-elmer-potential_distribution-001/   a batch: its conversions
    ├── mesh-elmer-potential_distribution-001/          its meshing job: the three batches above, one after another
    ├── solves-elmer-potential_distribution-001/        its solve job, one batch: its solves
    ├── readings-elmer-potential_distribution-001/      a batch: its reads
    ├── observations-elmer-potential_distribution-001/  a batch: its observe stages
    └── observe-elmer-potential_distribution-001/       its observe job: the two batches above, one after another
```

A **batch** is the stages of one kind, which take nothing from each other,
run one after another in one job; a job runs its batches in turn. Each
folder of `launch/` is named by what it runs, the engine where its stages
are the engine's, the study — the last step of its name — and a number.
Another study, prepped, writes the same under its own `runs/<study>/`;
another machine, under its own `runs/<study>/<machine>/`.
Within one study, each stage's folder is named by what it is made from, so
a stage another case needs too — the one geometry a mesh-size sweep shares
— is made once and used by all of them. A stage already in a job not
launched yet is left to that job: running `study prep` again writes it no
second job. In Elmer, each conversion cuts the mesh for the solve's
`ranks` (chapter 3), so a changed `ranks` makes Elmer's conversions and
its solves anew.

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

At the input's end, the **parameters block** lists each parameter Elmer
reads that your files name, with its default and what the case asks —
`!   Boundary Condition 2: Potential — default none, asked 1.0`. For a
sweep, prep's preview shows the first case's input whole and, for each
other case, only the lines that differ from it — or `no difference`, where
none does: each size of a mesh sweep solves the same input on its own mesh.

Before a solve runs, `bash run.sh --dry-run`, typed in its stage folder, enters
its environment as the run would and prints what it would run — Elmer's
command, the names check before it with the names it holds to the mesh's
(its `names.json`, printed whole), and each line of the input with where
its value comes from, and the parameters block — and runs nothing.

## Running the jobs

Prep's next step is `job launch` of the meshing job, by its full path; the
other two wait on it. Each job ends with the step after it — `job launch`
waited on, and `job status` of a job that has ended, name it: the meshing
job the launch of the solve job, the solve job the observe job's, the
observe job `result show`:

```bash
femkit job launch ~/femkit-projects/square/runs/potential_distribution/local/launch/mesh-elmer-potential_distribution-001
femkit job launch ~/femkit-projects/square/runs/potential_distribution/local/launch/solves-elmer-potential_distribution-001
femkit job launch ~/femkit-projects/square/runs/potential_distribution/local/launch/observe-elmer-potential_distribution-001
femkit result show --project square potential_distribution --engine elmer
```

A job is meant to run by hand too, with nothing of femkit's installed:
`bash job.sh`, typed in its job folder, runs its stages one after another,
each by its own run script, and its last line names the job to run next.
That does not work yet: today a job starts only through `femkit job
launch`. Once it does, the study's run folder is what you copy to run it
elsewhere: a job's or a stage's folder alone does not run, since what it
takes from the stages before it lies elsewhere in that run folder.

Each stage's word moves on as its job runs. A stage *up to date* lists what
it made, with the line that opens each file femkit knows how to open —
`geometry.xao` and `mesh.msh`, in Gmsh — entering its environment first.
Seeing a solve's fields from femkit is not built yet: the stage lists
Elmer's VTU by its path, for you to open in ParaView, and NGSolve's solve
writes no field file to look at. A solve's run keeps Elmer's log, its
exit, and `status.json`, which Elmer's parser writes from them: each
step and its time, each iteration's residual, whether each solver
converged, the values Elmer used, the result's norm and how the run ended.

### A stage from another run — `--from`

A stage reads what each stage before it made from that stage's newest run,
which must have finished. To launch one stage alone from another run of a
stage it reads — an earlier run you trust, or one not finished yet — name
that run's folder: `femkit job launch DIR --from RUN`. A run not finished
is a warning; each file it holds is checked as any is; and the new run
records the run it read. A job launches several stages, so it refuses
`--from`.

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
exact, approximated, left out, or unsupported. The outcomes are not
recorded yet, so that column, headed `fidelity`, reads `not matched`. The
first digits of a case's ID after the command — `57da87ce` —
show that case alone, a row for each of its observables and each array
whole:

```text
[result show] potential_distribution in elmer: 3 cases with results
  case          point                        potential_centre      fidelity     converged
  57da87ceddc0  mesh:uniform:size = 0.1 m    0.5000000000000004 V  not matched  yes
  698ef93242b0  mesh:uniform:size = 0.05 m   0.500000000000002 V   not matched  yes
  0b8dd2b34919  mesh:uniform:size = 0.025 m  0.5000000000000002 V  not matched  yes
```

On the page, `result show` is a form under Operations today.

The exact potential at the square's centre is half the bias, 0.5 V, for
any mesh: the difference is the last digits of a double.

`case show` shows one case in full, named by the first digits of its ID:
each of its stages with its state, its folder and what it was prepared
with — its machine and its environment, each file of femkit's it runs with its serial
number and date, a solve's input files with their SHA-256 — and each run
with what it read from the stages before it and how it ended:

```bash
femkit case show 57da87ce --project square
```

On the page, `case show` is a form under Operations; in Runs, choose the
case's job, and select one of its stages to see its folder, its runs and
its next steps.

After its stages comes the case's **line**: each stage in turn, with the
serial number of each of femkit's programs in it — its program, then what
runs before it and its check:

```text
geometry: check 2 → mesh: 2, check 2 → convert: 2, check 2 → solve: before 1, check 2 → read: 2, check 1 → observe: 2, check 1
```

Each file of femkit's code has a serial number of its own, raised whenever
the file changes. Each stage's folder holds a copy of every file of
femkit's it runs, and its `prepared.json` records the serial of each copy;
each run keeps its own copy of that record. For a stage that finished, the
line shows what its run ran; for any other, what its folder holds now.

A change to femkit's code makes no stage anew, and changes nothing in a
stage's folder: each stage runs what it was prepared with. After you update
femkit, the line marks each file that has a newer serial now,
`mesh: 1 (now 2)`. A file a program runs with is shown only where it is
newer, by its name, `form.py 1 (now 2)`, and a file femkit no longer has is
marked `(gone now)`. To run with the newer code, prep the study again and
launch the job: `study prep` prepares again every job that is not running,
and the stages the job runs next run with the newer code. That does not
work yet: today prep leaves a prepared stage as it is, so a job's folder —
which keeps the job whole — or a stage's is prepared again on its own, then
launched; a stage that finished gets a new run beside the old one:

```bash
femkit job prepare ~/femkit-projects/square/runs/potential_distribution/local/launch/mesh-elmer-potential_distribution-001
femkit job launch ~/femkit-projects/square/runs/potential_distribution/local/launch/mesh-elmer-potential_distribution-001
```

A change to what a stage reads, such as the file formats a mesher reads and
writes, does make it anew.

The files in a stage's folder are femkit's. If you edit one of femkit's
programs there, or its run script, the folder reads *needs update*
(`stale`), and its launch is refused, naming the file; preparing it again
puts femkit's file back in place of your edit. Leave a stage's files alone
while a job has it.

Once, after an update of femkit that changes how a stage's record is
written, every stage is made anew. The folders the earlier femkit made stay
where they are, with their runs and results; `study prep` and `study flow`
list them among the folders your study no longer makes (below). Remove
them when you no longer need them.

`--study` is needed only where those digits name cases of two studies;
femkit then says so, with the command for each.

A stage can be run again alone, once its job has run — after its run
failed for a cause outside your files — by launching its folder, `job
launch DIR`: it reads the newest run of each stage it takes from, which
must have finished, or the run `--from` names (above).

## Solving in NGSolve

The same study solves in NGSolve: name it when you prep. Nothing in your
files changes, and Elmer's stages are not touched:

```bash
femkit study prep --project square potential_distribution --engine ngsolve
```

Then launch the job its next step names, by the path it prints, and each
job after it as the one before ends and names it, as in Elmer. Prep names
each job by what it holds, so NGSolve's are not Elmer's names with the
engine changed: the geometry Elmer's jobs made is done already, and
NGSolve's meshing job holds its meshes alone. Once its observe job has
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
femkit's own **main loop**, `main.py`, the same for every case, copied into
the folder with the modules it runs with; `case show`'s line gives each
one's serial number, the solve's own the main loop's:

```text
in ngsolve: geometry: check 2 → mesh: 1, check 2 → solve: 1, before 1, check 1 → read: 1, check 1 → observe: 2, check 1
```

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
[result show] potential_distribution in ngsolve: 3 cases with results
  case          point                        potential_centre       fidelity     converged
  57da87ceddc0  mesh:uniform:size = 0.1 m    0.49999999999999944 V  not matched  not reported
  698ef93242b0  mesh:uniform:size = 0.05 m   0.5000000000000004 V   not matched  not reported
  0b8dd2b34919  mesh:uniform:size = 0.025 m  0.4999999999999984 V   not matched  not reported
```

Netgen's meshes are not Gmsh's, so the last digits differ from Elmer's;
each differs from the exact 0.5 V only in the last digits of a double.

### A solve run by hand

A run's folder holds everything its solve read — the tables, the mesh its
launch linked in, femkit's programs — so a solve runs again by hand, with
nothing of femkit's but those files. `bash run.sh --dry-run`, typed in the
solve's folder, prints how its run enters `ngsolve`, your activation
(chapter 1), and the command:

```text
the command: /home/you/miniforge3/envs/femkit-ngsolve/bin/python main.py tables.toml messages.jsonl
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
python main.py tables.toml messages.jsonl
```

It writes `nodes.npz` and `messages.jsonl` again. The run script itself,
`bash run.sh` without `--dry-run`, starts only through `femkit job launch`
today, as a job does (Running the jobs, above).

## Following a job

`job launch` starts the job in the background and returns; with
`--foreground` it waits in your terminal instead, and Ctrl-C stops it.
Three commands follow and steer what runs:

```bash
femkit job list
femkit job status ~/femkit-projects/square/runs/potential_distribution/local/launch/mesh-elmer-potential_distribution-001
femkit job cancel <id>
```

- `job list` shows every job launched from this machine, each with its runs'
  states; a job that has ended is shown once more, then no longer.
- `job status` shows one folder's state — a stage's or a job's — each run
  beside it with the files it left, and what to do next; for a job, each of
  the folders it runs.
- `job cancel` stops one job `job list` shows, by the name it gives it; the
  job's run script ends each run it had started, as *failed*.

On the page, these three are forms under Operations, and Runs shows each
stage of the job chosen with its state as it goes.

## When you change a part

Change the mesh recipe, and its cases need new meshes, and new solves of
them: `study flow` shows those stages `to_prep`, *needs update*, or
*waiting* on the stage before them, its next step `study prep`. The stages
made before stay where they are, with everything they made; a stage is
never made over. `study prep` and `study flow` list, by their folders, the
stage folders no case of the study uses any more, and the job folders that
hold none of its stages now, in that engine; femkit removes none of them,
and what to do with them is yours. A stage whose input is in a job not launched yet goes in
a job of its own kind, offered no launch until that job has run.

Change `observe.py` — or add an observable — and each case's observe stage
is a new one, since an observe stage is made from your script; its solve
is not touched. `study prep` writes the new observe stages, and `study
flow` then offers the launch of the observe job that holds them, which
runs them on the solves already made:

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
project brings; the outcome of each of a solve's values in the engine's
map; a job run by hand, `bash job.sh`; seeing a solve's fields from
femkit.
