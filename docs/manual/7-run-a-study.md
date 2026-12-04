# 7 · Run a study

**Role:** manual
**Status:** current; what is not built yet is marked so
**Authority:** none of its own: it shows what femkit does, and the basic
tests run each example and hold it to what femkit prints

Once a study's cases are written (chapter 5), femkit makes what each case
needs, in the engine you choose: its **geometry**, built by your
component's script; its **mesh**, made from that geometry the way the
engine's plan says; its **solve**; the engine's **read** of what the solve
wrote, into the one form every engine gives; and its **observables**,
computed by your `observe.py` from that form. Each of these is a **stage**:
one step of one case, run in a folder of its own under the project's
`runs/<study>/`, kept with everything it made. Each runs in its own
environment — the geometry and Gmsh's mesh in `gmsh`, ElmerGrid's
conversion and the solve in `elmer`, the read and the observables in
`postprocess`. The geometry is built once for every engine; everything
after it is the engine's own, so solving in a second engine never touches
the first one's stages, and nothing one study changes ever reaches another.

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
  plan composes for a machine, prepares them, and writes the study's three
  **jobs**, each a folder under `runs/<study>/launch/` with the resources
  the study states for it (chapter 3): its **meshing** — the geometries,
  the meshes and the conversions, one after another; its **solves**; and
  its **observables** — the reads, then the observe stages. It plans all of
  it first and writes nothing if any of it is refused; `--dry-run` shows
  the whole plan and writes nothing. An engine whose plan cannot make the
  study's mesh is refused at once, the error at the study's `mesh`
  (chapter 3). Anything femkit cannot write for that engine refuses it
  too, every such line named in one message — with Elmer, a material on
  anything but a body, a condition on a body, anything on a group Elmer's
  mesh does not keep, or a source (chapter 3). femkit finds these only
  when it writes the stages, after it has read the machine, so on a new
  machine you meet them after `job probe` (below).
- `study flow --engine elmer` shows a study's stages for a machine, each
  with a word that says where it stands, and what to do next.

To follow along, start the Laplace project and prep its study. On a
machine femkit has no record of yet, prep writes the cases and says what
the stages wait for:

```console
$ femkit config set paths.projects ~/femkit-projects --yes
[config set] plan: 1 step
  1. set paths.projects: unset -> ~/femkit-projects
[config set] 1 step; logs in ~/.local/share/femkit/state/operations/config/20261130T170843.769779Z
[1/1] set paths.projects: unset -> ~/femkit-projects
[config set] set paths.projects: unset -> ~/femkit-projects, in ~/.local/share/femkit/config/config.toml
$ femkit project new square --from laplace_square --yes
[project new] plan: 3 steps
  1. make the projects root ~/femkit-projects
  2. make the global library ~/femkit-projects/materials, with a copy of femkit's materials: vacuum
  3. copy 10 files of laplace_square to ~/femkit-projects/square
[project new] 3 steps; logs in ~/.local/share/femkit/state/operations/project.new/20261130T220444.918776Z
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
    femkit project check --project square
$ femkit study prep --project square potential_distribution --engine elmer --yes
[study prep] plan: 3 steps
  1. write cases/potential_distribution/57da87ceddc0…/case.json: mesh:uniform:size = 0.1 m
  2. write cases/potential_distribution/698ef93242b0…/case.json: mesh:uniform:size = 0.05 m
  3. write cases/potential_distribution/0b8dd2b34919…/case.json: mesh:uniform:size = 0.025 m
[study prep] 3 steps; logs in ~/.local/share/femkit/state/operations/project-square/20261130T170846.946451Z
[1/3] write cases/potential_distribution/57da87ceddc0…/case.json: mesh:uniform:size = 0.1 m
[2/3] write cases/potential_distribution/698ef93242b0…/case.json: mesh:uniform:size = 0.05 m
[3/3] write cases/potential_distribution/0b8dd2b34919…/case.json: mesh:uniform:size = 0.025 m
[study prep] potential_distribution: 3 cases written, 0 kept
  case                                                              point                        written
  57da87ceddc0a3db846603395219dccb7c4e6468700367d5b7bf183881b95a02  mesh:uniform:size = 0.1 m    now
  698ef93242b059841167393535e4b6b9b96d429015ee95b7f7f24f19c864f0e2  mesh:uniform:size = 0.05 m   now
  0b8dd2b3491932a5a10cc9eee7391e60aa45c070242b6155afc55687dbe63db6  mesh:uniform:size = 0.025 m  now
  ! its stages wait: there is no record of this machine at ~/.local/share/femkit/config/machine.toml
      femkit config init   # asks for activation.preamble and activation.command
      femkit job probe --write   # measure this machine, and write its record
```

## A record of this machine

A stage is made for a machine: the machine, and the environment the stage
runs in, by its name, are part of what names it. How that environment is
installed is not: installing it again, or adding a package to it, makes no
stage anew. An environment the record finds not installed holds no prep
back: prep writes the stages, and preparing their jobs warns that it is not
installed, with the command that installs it. femkit knows a machine by its
**record**, which it writes when it
probes the machine — `env bootstrap` writes it (chapter 1). Where there is
none — a machine never bootstrapped, or a record removed — prep writes what
needs no machine, the cases, as above, and `study flow` says what is
missing:

```console
$ femkit study flow --project square potential_distribution --engine elmer
[study flow] refused: there is no record of this machine at ~/.local/share/femkit/config/machine.toml
next -- instead:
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

This prep keeps the cases, written already, and plans the study's stages
and its three jobs; its preview shows every folder it would write and how
each job fits the machine, and it asks before it writes. What it prints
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

The record `study prep` and `study flow` use is this machine's. To make the
stages for another machine — the cluster whose record you carried over
(chapter 1) — name it, `--target NAME`; with records of other machines
here and none named, femkit asks you to name one. Prep's next step is then
each job's path from the project's folder: copy the whole project to that
machine, and type the line there, in the project's folder. A machine that
runs jobs through a scheduler — a cluster's SLURM — cannot be sent one yet:
submitting is not built ([plan](../plans/plan.md) § 4, M4), so prep offers
no launch for it and says so.

## What `study flow` shows

```bash
femkit study flow --project square potential_distribution --engine elmer
```

For each case of the study, each of its stages, with one word for where it
stands — the same words the page shows on each block:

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
| `to_prep` | *needs update* | no folder for this machine yet: `study prep` writes it |
| `unprepared`, `stale` | *needs update* | written, to be prepared — again, after a change |
| `in_launch` | *needs update* | in a job not launched yet: launch that job — or `job prepare` it, which takes it out of that job |
| `prepared`, `pending` | *needs update* | prepared, never launched |
| `held`, `queued` | *waiting* | its job has it and has not started it |
| `running` | *running* | its job runs it now |
| `finished` | *up to date* | made and checked |
| `failed` | *failed* | as above |
| `unreadable` | *needs attention* | a record of its run does not read |

Under the table come the next steps, each a command you can type as it
stands.

A **job** — one of the study's three, each a folder under `launch/`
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

Under the project's `runs/potential_distribution/`:

```text
runs/potential_distribution/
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
Another study, prepped, writes the same under its own `runs/<study>/`.
Within one study, each stage's folder is named by what it is made from, so
a stage another case needs too — the one geometry a mesh-size sweep shares
— is made once and used by all of them. A stage already in a job not
launched yet is left to that job: running `study prep` again writes it no
second job.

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
`!   boundary condition 2: potential — default none, asked 1.0`. For a
sweep, prep's preview shows the first case's input whole and, for each
other case, only the lines that differ from it — or `no difference`, where
none does: each size of a mesh sweep solves the same input on its own mesh.

Before a solve runs, `bash run.sh --dry-run`, typed in its folder, enters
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
femkit job launch ~/femkit-projects/square/runs/potential_distribution/launch/mesh-elmer-potential_distribution-001
femkit job launch ~/femkit-projects/square/runs/potential_distribution/launch/solves-elmer-potential_distribution-001
femkit job launch ~/femkit-projects/square/runs/potential_distribution/launch/observe-elmer-potential_distribution-001
femkit result show --project square --study potential_distribution --engine elmer
```

Each stage's word moves on as its job runs. A stage *up to date* lists what
it made — `geometry.xao`, `mesh.msh`, the solve's VTU — with the line that
opens each, entering its environment first. A solve's run keeps Elmer's
log, its exit, and `status.json`, the record Elmer's parser writes from
them: each step and its time, each iteration's residual, whether each
solver converged, the values Elmer used, the result's norm and how the run
ended.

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
  flow`, `case list`, `result show` — the warning stands beside it: `the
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
resolved — `boundary condition 2: potential — default none, asked 1.0, used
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
units, whether its solve converged, and its fidelity — `not matched`, until
the match of each solve's input to the engine's own is built
([plan](../plans/plan.md) § 4, T). The first digits of a case's ID after
the command — `365f3709` — show that case alone, a row for each of its
observables and each array whole:

```text
[result show] potential_distribution in elmer: 3 cases with results
  case          point                        potential_centre      fidelity     converged
  365f370983ee  mesh:uniform:size = 0.1 m    0.5000000000000004 V  not matched  yes
  e63f2e2b72ad  mesh:uniform:size = 0.05 m   0.500000000000002 V   not matched  yes
  035f75f75d4f  mesh:uniform:size = 0.025 m  0.5000000000000002 V  not matched  yes
```

The exact potential at the square's centre is half the bias, 0.5 V, for
any mesh: the difference is the last digits of a double.

`case show` shows one case in full, named by the first digits of its ID:
each of its stages with its state, its folder and what it was prepared
with — its environment, each file of femkit's it runs with its serial
number and date, a solve's input files with their SHA-256 — and each run
with what it read from the stages before it and how it ended:

```bash
femkit case show 365f3709 --project square
```

After its stages comes the case's **line**: each stage in turn, with the
serial number of each of femkit's programs in it — its program, then what
runs before it and its check:

```text
geometry: check 1 → mesh: 1, check 1 → convert: 1, check 1 → solve: before 1, check 1 → read: 1, check 1 → observe: 1, check 1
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
marked `(gone now)`. To run with the newer code, prepare again and launch:

- a stage still in a job not launched yet: its job's folder,
  `femkit job prepare JOBDIR` then `femkit job launch JOBDIR`, which
  prepares every stage in the job again and keeps the job whole;
- any other stage: its own folder, `femkit job prepare DIR` then
  `femkit job launch DIR`; for a stage that finished, this makes a new run
  beside the old one.

A change to what a stage reads, such as the file formats a mesher reads and
writes, does make it anew.

The files in a stage's folder are femkit's. If you edit one of femkit's
programs there, or its run script, the folder reads *needs update*
(`stale`), and its launch is refused, naming the file; preparing it again
puts femkit's file back in place of your edit. Leave a stage's files alone
while a job has it.

Once, after an update of femkit that changes how a stage's record is
written, every stage is made anew. The folders the earlier femkit made stay
where they are, with their runs and results; `case list` warns that each
one's `stage.json` cannot be read. Remove them when you no longer need them.

`--study` is needed only where those digits name cases of two studies;
femkit then says so, with the command for each. `case list` (chapter 5)
shows the same stages, one line each beside its case: each stage's state,
the run its newest run read of each stage before it, and, for a solve,
whether its solver converged.

A stage can be run again alone, once its job has run — after its run
failed for a cause outside your files — by launching its folder, `job
launch DIR`: it reads the newest run of each stage it takes from, which
must have finished, or the run `--from` names (above).

## Following a job

`job launch` starts the job in the background and returns; with
`--foreground` it waits in your terminal instead, and Ctrl-C stops it. Four
commands follow and steer what runs:

```bash
femkit job list
femkit job status ~/femkit-projects/square/runs/potential_distribution/launch/mesh-elmer-potential_distribution-001
femkit job cancel <id>
femkit job prepare ~/femkit-projects/square/runs/potential_distribution/geometry/<id>
```

- `job list` shows every job launched from this machine, each with its runs'
  states; a job that has ended is shown once more, then no longer.
- `job status` shows one folder's state — a stage's or a job's — each run
  beside it with the files it left, and what to do next; for a job, each of
  the folders it runs.
- `job cancel` stops one job `job list` shows, by the name it gives it; the
  job's run script ends each run it had started, as *failed*.
- `job prepare` writes one folder's run script again for its machine, and
  shows how its resources fit. A stage in a job not launched yet is taken
  out of that job by it: that job can no longer run whole, so it is never
  offered to launch, and the next `study prep` writes a new job for every
  stage it held.

## When you change a part

Change the mesh recipe, and its cases need new meshes, and new solves of
them: `study flow` shows those stages `to_prep`, *needs update*, or
*waiting* on the stage before them, its next step `study prep`. The stages
made before stay where they are, with everything they made; a stage is
never made over. A stage whose input is in a job not launched yet goes in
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

A study's folder under `runs/` holds a folder for each stage kind and
`launch`, so a study's name may not have one of these as one of its steps —
`sweeps/mesh` is not a study's name. `project check` says so, at the
project file's `studies`, before anything is written.

## What is not built yet

NGSolve's plan, so solving in a second engine
([plan](../plans/plan.md) § 4, checklist item 14g), and checking one engine
against the other; translators your project brings; the match of each
solve's input to what the engine applied, and so each solve's fidelity
([plan](../plans/plan.md) § 4, T).
