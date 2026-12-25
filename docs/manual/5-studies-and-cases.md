# 5 · Studies and cases

**Role:** manual
**Status:** current; what is not built yet is marked so
**Authority:** none of its own: it shows what femkit does, and the basic
tests run each example and hold it to what femkit prints

A **study** says what to solve and what to vary. A **case** is one
calculation on its own geometry and mesh: your study's settings at one point
of the axes that change what your geometry script or your mesh recipe is
handed. Every other axis — a voltage, a frequency, a material's dataset —
is the case's **loop**: each **set** of those values is solved in turn,
inside the case's one solve, on its one mesh. `study prep` writes one file
for each case, holding everything that calculation needs, its loop
included, and nothing else, so a case can be run, compared and repeated on
its own.

```mermaid
flowchart LR
    S["studies/potential_distribution.toml<br/>axis: mesh size<br/>0.1 m, 0.05 m, 0.025 m"] --> X["study prep"]
    X --> C1["case at 0.1 m"]
    X --> C2["case at 0.05 m"]
    X --> C3["case at 0.025 m"]
    C1 & C2 & C3 --> GM["stages in the engine you choose:<br/>geometry, mesh, solve, observables<br/>(chapter 7)"]
    GM --> R["result show"]
```

To follow along:

```console
$ femkit config set paths.projects ~/femkit-projects --yes
[config set] plan: 1 step
  1. set paths.projects: unset -> ~/femkit-projects
[config set] 1 step; logs in `~/.local/share/femkit/state/operations/config/20261130T170743.946425Z`
[1/1] set paths.projects: unset -> ~/femkit-projects
[config set] set paths.projects: unset -> ~/femkit-projects, in `~/.local/share/femkit/config/config.toml`
$ femkit project new square --from laplace_square --yes
[project new] plan: 3 steps
  1. make the projects root ~/femkit-projects
  2. make the global library ~/femkit-projects/materials, with a copy of femkit's materials: vacuum
  3. copy 10 files of laplace_square to ~/femkit-projects/square
[project new] 3 steps; logs in `~/.local/share/femkit/state/operations/project.new/20261130T220342.461299Z`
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
```

## A project's studies — `study list`

```console
$ femkit study list --project square
[study list] `square`: 1 study
  study                   prep can make its cases  cases  engines that can solve it  why not
  potential_distribution  yes                      3      elmer, ngsolve
next -- prep a study:
    femkit study prep --project square potential_distribution --engine ENGINE   # Prepare
```

The Laplace template's study `potential_distribution` varies one thing —
the mesh size, three values — so it makes three cases, which either engine
can solve (chapter 3). `study prep` can make a study's cases when nothing it
uses has an error (chapter 4); when it cannot, `study list` says why. On the
page, a project's studies are the study chooser's choices, and the engines
that can solve the one chosen are the engine chooser's.

## Writing the cases — `study prep`

`study prep` writes the cases, with the stages each case needs in the
engine — its geometry, its mesh, its solve, its observables — and the jobs
that run them, in one step (chapter 7). A case needs no machine, but its
stages are written into the run folder of one, so prep needs this
machine's record, which `env bootstrap` writes (chapter 1). This chapter's
session was started with nothing set, so prep writes nothing, and names the
steps that write the record:

```console
$ femkit study prep potential_distribution --project square --engine elmer --dry-run
[study prep] refused: there is no record of this machine at `~/.local/share/femkit/config/machine.toml`
next -- instead:
    femkit config init   # asks for activation.preamble and activation.command
    femkit job probe --write   # measure this machine, and write its record
```

On the page, the same command is Prepare: in Runs, after the study and
engine choosers, or from the Cases tab of the Project workspace, which
asks for the engine first. It shows the same plan, and writes on your yes.

On a machine with its record, prep's plan has a step for each case it
writes, `cases/potential_distribution/<name>/case.json`, with the case's
**point**: the value of each axis that makes cases, here the mesh recipe
`uniform`'s `size`; and its **loop**: each set of the other axes' values,
none here. Each case is named by its content's SHA-256 fingerprint — 64
characters, often shown by its first twelve and `…` — so two cases with
the same content always have the same name, and a case's name changes
whenever anything in it does.

Each case is one folder holding `case.json`: the component — its script's
fingerprint, the definitions it is handed, its groups — and each assigned
group's material data; the physics of each step; the mesh recipe; the
numerics; the point; and the loop. Every number in it is written exactly, as a whole number or a
fraction in SI base units — angles in degrees — so the 0.1 m of the mesh
size is `"1/10"` with the dimension of a length. What is read from a case —
its observables —, the engine that solves it and the resources its stages
ask for are not part of it: the same case is the same calculation whatever
you read from it, whichever solver solves it, and wherever it runs. Every key of `case.json` is in the
[cases' format page](../formats/cases.md).

Prep's outcome lists each case by its whole name, `written` `now`.
Prepping again writes only the cases the study does not have yet; the ones
it has are **kept**, written `before`.

## The cases — `case list`

```console
$ femkit case list --project square
[case list] `square`: 0 cases written
`potential_distribution`: 0 cases written; makes 3 cases
next -- prep a study:
    femkit study prep --project square potential_distribution --engine ENGINE   # Prepare
```

`case list` needs no machine: it shows the cases the study makes now
(`makes 3 cases`) and those written — none yet in this session. Once prep
has written them, for each study, a first table lists its cases in the
order of their points — each by the start of its name — and whether the
study, as it is written now, still makes it (`made now`). A second table
shows, for each
case, the material that fills each group, where that material is found now
(`found now`: the project's own, or your library's, `GLOBAL/…`), the dataset
and source the case used, and what of that data has changed since the case
was written (`changed since`; empty here, and chapter 6 shows one). On the
page, the Cases tab beside the Project workspace's flowchart shows the
same.

## A changed file makes new cases

A case holds the data it was made from, so changing that data — a mesh
setting, a definition, a material's value, the geometry script itself — makes
new cases, and the old ones are kept. Make the mesh follow curved surfaces,
second order:

<!-- edit ~/femkit-projects/square/mesh/uniform.toml -->
```diff
 # the geometry order: 2 bends elements to follow a curved surface: one of `1` or `2`
-order = 1
+order = 2
```

```console
$ femkit case list --project square
[case list] `square`: 0 cases written
`potential_distribution`: 0 cases written; makes 3 cases
next -- prep a study:
    femkit study prep --project square potential_distribution --engine ENGINE   # Prepare
```

The study makes three cases still, but not the same three: each holds the
recipe, so each has a new name. Cases prep wrote before stay, marked
`made now: no`, and prep writes the three new ones:

```console
$ femkit study prep potential_distribution --project square --engine elmer --yes
[study prep] refused: there is no record of this machine at `~/.local/share/femkit/config/machine.toml`
next -- instead:
    femkit config init   # asks for activation.preamble and activation.command
    femkit job probe --write   # measure this machine, and write its record
$ femkit case list --project square
[case list] `square`: 0 cases written
`potential_distribution`: 0 cases written; makes 3 cases
next -- prep a study:
    femkit study prep --project square potential_distribution --engine ENGINE   # Prepare
```

Prep never deletes a case: the old ones stay, each marked `no`, so
nothing made from them is lost.

## Several axes

A study can vary several things; each is an **axis**, and every value of
each axis is combined with every value of the others: an axis of three
values and one of two make six cases.

The layered capacitor's study has no axis. Vary where the two materials
meet, and the mesh size with it, in `potential_distribution`:

```console
$ femkit project new layers --from layered_capacitor --yes
[project new] plan: 1 step
  1. copy 13 files of layered_capacitor to ~/femkit-projects/layers
[project new] 1 step; logs in `~/.local/share/femkit/state/operations/project-layers/20261130T170750.230148Z`
[1/1] copy 13 files of layered_capacitor to ~/femkit-projects/layers
[project new] made `~/femkit-projects/layers` from `layered_capacitor`: 13 files
  copied
  components/slab/component.toml
  components/slab/geometry.py
  definitions.py
  materials/dielectric_1/material.toml
  materials/dielectric_2/material.toml
  mesh/uniform.toml
  observables/layer_energies/observables.toml
  observables/layer_energies/observe.py
  observables/layer_potentials/observables.toml
  observables/layer_potentials/observe.py
  physics/electrostatics.toml
  project.toml
  studies/potential_distribution.toml
next -- check the new project:
    femkit project check --project layers   # check it
```

<!-- edit ~/femkit-projects/layers/studies/potential_distribution.toml -->
```diff
 # what varies, each axis by what it varies; one the geometry or mesh takes makes cases, others loop in each case
-# [axes]
+[axes]
+
+[axes."project:definitions.interface"]
+values = [0.25, 0.5, 0.75]
+unit = "m"
+
+[axes."mesh:uniform:size"]
+values = [0.25, 0.125]
+unit = "m"
```

```console
$ femkit study list --project layers
[study list] `layers`: 1 study
  study                   prep can make its cases  cases  engines that can solve it  why not
  potential_distribution  yes                      6      elmer, ngsolve
next -- prep a study:
    femkit study prep --project layers potential_distribution --engine ENGINE   # Prepare
$ femkit study prep potential_distribution --project layers --engine elmer --dry-run
[study prep] refused: there is no record of this machine at `~/.local/share/femkit/config/machine.toml`
next -- instead:
    femkit config init   # asks for activation.preamble and activation.command
    femkit job probe --write   # measure this machine, and write its record
```

Three positions of the interface, each at two mesh sizes: six cases. When the interface moves, everything that uses
it moves with it: the geometry script reads `defs.frame.interface` at each
case's value, and `potential_low` and `potential_high` of
`layer_potentials` read it too, as `defs.interface`. Its
`potential_middle` picks the interface's own nodes by their group,
`defs.groups.middle.name`, and so reads the potential on the interface
wherever it lies.

## An axis the solve alone takes — the loop

An axis whose values your geometry script and your mesh recipe never see
makes no case: it is each case's loop. Vary the bias on the square's right
side, which only the physics reads:

<!-- edit ~/femkit-projects/square/studies/potential_distribution.toml -->
```diff
+[axes."project:definitions.bias"]
+values = [1, 2]
+unit = "V"
+
 # the recipe's size, halved twice
```

```console
$ femkit study list --project square
[study list] `square`: 1 study
  study                   prep can make its cases  cases  engines that can solve it  why not
  potential_distribution  yes                      3      elmer, ngsolve
next -- prep a study:
    femkit study prep --project square potential_distribution --engine ENGINE   # Prepare
```

Still three cases, one for each mesh size, each now with a loop of two
sets, `bias-1V` and `bias-2V`. Each case's one solve runs both sets in
turn, on its one mesh, and your observables are kept over the loop's axis:
`potential_centre` is then an array over `bias`. A set is named by its
values, as a case's job is named by its point (chapter 7).

Which axes make cases is the same in every engine, so every engine solves
the same cases and the same loop.

### Axes that step together — `[together]`

Some values go in pairs: each sample you made has its own gap and its own
measured tip radius, so three samples are three cases, not nine. Name such
axes as a group under `[together]` — `[together.samples]`, with `axes`, the
addresses of two or more of the study's axes. The n-th case takes each
one's n-th value, so they hold as many values each. The group crosses the
other axes as one axis, at the place of its first. A group naming an
address no axis has, an axis in two groups, or axes holding different
numbers of values is an error at the group. A value that follows
from another by a formula is no axis: compute it in `definitions.py`
(chapter 3).

## The engine that solves them — `--engine`

A study names no solver. You choose the one that solves its cases when you
prep it, `--engine elmer`, and you may choose another at any time: each
engine starts from the study's one set of geometries (chapter 7), and what
each engine makes of them — its meshes, its solves, its observables — is
kept apart. Prep with no engine is refused: there is nothing to prep
until you say which engine solves the study, and the refusal offers each
engine that can:

```console
$ femkit study prep potential_distribution --project layers --dry-run
[study prep] refused: no engine is named for the study `potential_distribution`: choose the one that solves it with `--engine`
next -- instead:
    femkit study prep --project layers potential_distribution --engine elmer
    femkit study prep --project layers potential_distribution --engine ngsolve
```

An engine femkit does not have is refused, with the one you may mean, and
again each engine that can solve the study:

```console
$ femkit study prep potential_distribution --project layers --engine elmr --dry-run
[study prep] refused: `elmr` is no engine; did you mean `elmer`?
next -- instead:
    femkit study prep --project layers potential_distribution --engine elmer
    femkit study prep --project layers potential_distribution --engine ngsolve
```

Checking one solver against the other — the same case solved by each, the
two answers compared — is how you catch a mistake in either. Each engine
solves the study today, `result show` gives each one's answers, and
`result compare` sets them side by side, case by case (chapter 7).

## What happens next

Each case's stages are made by the jobs `study prep` writes for the
engine: the geometry job, which makes the study's geometries, then one job
for each case — its mesh, its solve running its loop, its observables. Each
is launched with `femkit job launch`, or by `bash job.sh` in its folder,
and each ends with the step after it (chapter 7). `femkit result show`
then shows each case's observables, and `femkit case show` one case in
full.
