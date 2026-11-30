# 5 · Studies and cases

**Role:** manual
**Status:** current; what is not built yet is marked so
**Authority:** none of its own: it shows what femkit does, and the basic
tests run each example and hold it to what femkit prints

A **study** says what to solve and what to vary. A **case** is one
calculation: your study's settings at one point of its sweep. `study prep`
writes one file for each case, holding everything that calculation needs and
nothing else, so a case can be run, compared and repeated on its own.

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
$ femkit config set paths.projects '"~/femkit-projects"' --yes
[config set] plan: 1 step
  1. set paths.projects: unset -> ~/femkit-projects
[config set] 1 step; logs in ~/.local/state/femkit/operations/config/20261125T182005.472539Z
[1/1] set paths.projects: unset -> ~/femkit-projects
[config set] set paths.projects: unset -> ~/femkit-projects, in ~/.config/femkit/config.toml
$ femkit project new square --from laplace_square --yes
[project new] plan: 3 steps
  1. make the projects root ~/femkit-projects
  2. make the global library ~/femkit-projects/materials, holding a copy of femkit's shipped materials: vacuum
  3. copy 10 files of laplace_square to ~/femkit-projects/square
[project new] 3 steps; logs in ~/.local/state/femkit/operations/project-square/20261128T040312.731096Z
[1/3] make the projects root ~/femkit-projects
[2/3] make the global library ~/femkit-projects/materials, holding a copy of femkit's shipped materials: vacuum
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
next -- check the new project, as any other:
    femkit project check --project square
```

## A project's studies — `study list`

```console
$ femkit study list --project square
[study list] square: 1 study
  study                   prep can make its cases  cases  engines that can solve it  why not
  potential_distribution  yes                      3      elmer
next -- what the parts' states allow:
    femkit study prep --project square potential_distribution --engine ENGINE   # make its cases, each stage the engine composes, and the jobs that run them
```

The Laplace template's study `potential_distribution` varies one thing —
the mesh size, three values — so it makes three cases, which Elmer can
solve: the engines whose plan makes its mesh (below); NGSolve's plan comes
next. `study prep` can make a study's cases when nothing it uses has an
error (chapter 4); when it cannot, `study list` says why.

## Writing the cases — `study prep`

```console
$ femkit study prep potential_distribution --project square --engine elmer --dry-run
[study prep] plan: 3 steps
  1. write cases/potential_distribution/156e8ac89307…/case.json: mesh:uniform:size = 0.1 m
  2. write cases/potential_distribution/ef05773679c6…/case.json: mesh:uniform:size = 0.05 m
  3. write cases/potential_distribution/a5c0a2aeb9e9…/case.json: mesh:uniform:size = 0.025 m
potential_distribution: 3 cases to write, 0 kept
  case                                                              point                        written
  156e8ac89307309978a6ddb517424096d1fce92d8a6ca6c84e8ab4d57e3d7fb1  mesh:uniform:size = 0.1 m    to write
  ef05773679c69e03cd2ef23cd6f54d427b7071a318262647ae6176398a590e21  mesh:uniform:size = 0.05 m   to write
  a5c0a2aeb9e90d39dfad8d8ea5d42859800b09bb640b99a93814fd6e015d6f08  mesh:uniform:size = 0.025 m  to write
  ! its stages wait: there is no record of this machine in ~/.config/femkit/machines
      femkit config init   # asks for activation.preamble and activation.command
      femkit job probe --write   # measure this machine, and write its record
```

Each case is named by its content's SHA-256 fingerprint — 64 characters,
often shown by its first twelve and `…` — so two cases with the same content
always have the same name, and a case's name changes whenever anything in it
does. Each step of the plan says where a case is written and its **point**:
the value of each axis there, here the mesh recipe `uniform`'s `size`.

```console
$ femkit study prep potential_distribution --project square --engine elmer --yes
[study prep] plan: 3 steps
  1. write cases/potential_distribution/156e8ac89307…/case.json: mesh:uniform:size = 0.1 m
  2. write cases/potential_distribution/ef05773679c6…/case.json: mesh:uniform:size = 0.05 m
  3. write cases/potential_distribution/a5c0a2aeb9e9…/case.json: mesh:uniform:size = 0.025 m
[study prep] 3 steps; logs in ~/.local/state/femkit/operations/project-square/20261129T162540.003511Z
[1/3] write cases/potential_distribution/156e8ac89307…/case.json: mesh:uniform:size = 0.1 m
[2/3] write cases/potential_distribution/ef05773679c6…/case.json: mesh:uniform:size = 0.05 m
[3/3] write cases/potential_distribution/a5c0a2aeb9e9…/case.json: mesh:uniform:size = 0.025 m
[study prep] potential_distribution: 3 cases written, 0 kept
  case                                                              point                        written
  156e8ac89307309978a6ddb517424096d1fce92d8a6ca6c84e8ab4d57e3d7fb1  mesh:uniform:size = 0.1 m    now
  ef05773679c69e03cd2ef23cd6f54d427b7071a318262647ae6176398a590e21  mesh:uniform:size = 0.05 m   now
  a5c0a2aeb9e90d39dfad8d8ea5d42859800b09bb640b99a93814fd6e015d6f08  mesh:uniform:size = 0.025 m  now
  ! its stages wait: there is no record of this machine in ~/.config/femkit/machines
      femkit config init   # asks for activation.preamble and activation.command
      femkit job probe --write   # measure this machine, and write its record
$ ls ~/femkit-projects/square/cases/potential_distribution
156e8ac89307309978a6ddb517424096d1fce92d8a6ca6c84e8ab4d57e3d7fb1
a5c0a2aeb9e90d39dfad8d8ea5d42859800b09bb640b99a93814fd6e015d6f08
ef05773679c69e03cd2ef23cd6f54d427b7071a318262647ae6176398a590e21
```

Prep wrote the cases and went no further: a case needs no machine, but the
stages each case needs in the engine — its geometry, its mesh, its solve,
its observables — are made for one, and this session has no record of it
yet: they wait, and the steps under the line that says so write it
(chapter 7).

Each case is one folder holding `case.json`: the component — its script's
fingerprint, the definitions it is handed, its groups — and each body's
material data; the physics of each step; the mesh recipe; the numerics; and
the point. Every number in it is written exactly, as a whole number or a
fraction in SI base units — angles in degrees — so the 0.1 m of the mesh
size is `"1/10"` with the dimension of a length. What is read from a case —
its observables —, the engine that solves it and the resources each job
asks for are not part of it: the same case is the same calculation whatever
you read from it, whichever solver solves it, and wherever it runs. Every key of `case.json` is in the
[cases reference](../reference/cases.md).

The outcome lists each case by its whole name, `written` `now`. Prepping
again writes only the cases the study does not have yet — here, none; the
three it has are **kept**, written `before`:

```console
$ femkit study prep potential_distribution --project square --engine elmer --yes
[study prep] potential_distribution: 0 cases written, 3 kept
  case                                                              point                        written
  156e8ac89307309978a6ddb517424096d1fce92d8a6ca6c84e8ab4d57e3d7fb1  mesh:uniform:size = 0.1 m    before
  ef05773679c69e03cd2ef23cd6f54d427b7071a318262647ae6176398a590e21  mesh:uniform:size = 0.05 m   before
  a5c0a2aeb9e90d39dfad8d8ea5d42859800b09bb640b99a93814fd6e015d6f08  mesh:uniform:size = 0.025 m  before
  ! its stages wait: there is no record of this machine in ~/.config/femkit/machines
      femkit config init   # asks for activation.preamble and activation.command
      femkit job probe --write   # measure this machine, and write its record
```

## The cases — `case list`

```console
$ femkit case list --project square
[case list] square: 3 cases written
potential_distribution: 3 cases written; makes 3 cases
  case          point                        made now
  156e8ac89307  mesh:uniform:size = 0.1 m    yes
  ef05773679c6  mesh:uniform:size = 0.05 m   yes
  a5c0a2aeb9e9  mesh:uniform:size = 0.025 m  yes
  case          body    material  found now  property               dataset     source                                                                                                                               changed since
  156e8ac89307  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  ef05773679c6  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  a5c0a2aeb9e9  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
next -- what the parts' states allow:
    femkit study prep --project square potential_distribution --engine ENGINE   # make its cases, each stage the engine composes, and the jobs that run them
```

For each study, the first table lists its cases in the order of their
points — each by the start of its name — and whether the study, as it is
written now, still makes it (`made now`). The second table shows, for each
case, the material that fills each body, where that material is found now
(`found now`: the project's own, or your library's, `GLOBAL/…`), the dataset
and source the case used, and what of that data has changed since the case
was written (`changed since`; empty here, and chapter 6 shows one).

## A changed file makes new cases

A case holds the data it was made from, so changing that data — a mesh
setting, a definition, a material's value, the geometry script itself — makes
new cases, and the old ones are kept. Make the mesh follow curved surfaces,
second order:

<!-- edit ~/femkit-projects/square/mesh/uniform.toml -->
```diff
 # the geometry order — how closely elements follow a curved surface, 2 bending them to it: one of `1`, `2`
-order = 1
+order = 2
```

```console
$ femkit case list --project square
[case list] square: 3 cases written
potential_distribution: 3 cases written; makes 3 cases
  case          point                        made now
  156e8ac89307  mesh:uniform:size = 0.1 m    no
  ef05773679c6  mesh:uniform:size = 0.05 m   no
  a5c0a2aeb9e9  mesh:uniform:size = 0.025 m  no
  case          body    material  found now  property               dataset     source                                                                                                                               changed since
  156e8ac89307  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  ef05773679c6  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  a5c0a2aeb9e9  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
next -- what the parts' states allow:
    femkit study prep --project square potential_distribution --engine ENGINE   # make its cases, each stage the engine composes, and the jobs that run them
```

The three cases are still there, and the study no longer makes them
(`made now: no`). Prep writes three new ones:

```console
$ femkit study prep potential_distribution --project square --engine elmer --yes
[study prep] plan: 3 steps
  1. write cases/potential_distribution/0f1d8074d928…/case.json: mesh:uniform:size = 0.1 m
  2. write cases/potential_distribution/8b5603cdbb21…/case.json: mesh:uniform:size = 0.05 m
  3. write cases/potential_distribution/5d7976774dcb…/case.json: mesh:uniform:size = 0.025 m
[study prep] 3 steps; logs in ~/.local/state/femkit/operations/project-square/20261129T162546.734778Z
[1/3] write cases/potential_distribution/0f1d8074d928…/case.json: mesh:uniform:size = 0.1 m
[2/3] write cases/potential_distribution/8b5603cdbb21…/case.json: mesh:uniform:size = 0.05 m
[3/3] write cases/potential_distribution/5d7976774dcb…/case.json: mesh:uniform:size = 0.025 m
[study prep] potential_distribution: 3 cases written, 0 kept
  case                                                              point                        written
  0f1d8074d9285bd8731d50fc09e2b290522d299c3ac4c93fa0b946069dde74e5  mesh:uniform:size = 0.1 m    now
  8b5603cdbb21e0fcdfa754801b84e2039cf26360f4ad29ce26578d071b447453  mesh:uniform:size = 0.05 m   now
  5d7976774dcb215472f0e690ae51dfe4bf7f097881174b07c84d46d49d26192d  mesh:uniform:size = 0.025 m  now
  ! its stages wait: there is no record of this machine in ~/.config/femkit/machines
      femkit config init   # asks for activation.preamble and activation.command
      femkit job probe --write   # measure this machine, and write its record
$ femkit case list --project square
[case list] square: 6 cases written
potential_distribution: 6 cases written; makes 3 cases
  case          point                        made now
  0f1d8074d928  mesh:uniform:size = 0.1 m    yes
  8b5603cdbb21  mesh:uniform:size = 0.05 m   yes
  5d7976774dcb  mesh:uniform:size = 0.025 m  yes
  156e8ac89307  mesh:uniform:size = 0.1 m    no
  ef05773679c6  mesh:uniform:size = 0.05 m   no
  a5c0a2aeb9e9  mesh:uniform:size = 0.025 m  no
  case          body    material  found now  property               dataset     source                                                                                                                               changed since
  0f1d8074d928  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  8b5603cdbb21  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  5d7976774dcb  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  156e8ac89307  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  ef05773679c6  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  a5c0a2aeb9e9  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
next -- what the parts' states allow:
    femkit study prep --project square potential_distribution --engine ENGINE   # make its cases, each stage the engine composes, and the jobs that run them
```

Prep never deletes a case: the old ones stay, each marked `no`, so
nothing made from them is lost.

## Several axes, and why they cross

A study can vary several things; each is an **axis**, and every value of
each axis is combined with every value of the others. Each axis says why it
varies — `numerical convergence` (the mesh, the element degree, a
tolerance), `geometry convergence` (a length of the model that stands for a
longer one), or `physical sweep` (a definition of the physics, a material's
dataset). Combining axes of different reasons multiplies the number of
cases, so femkit asks you to say why the full combination is needed.

The layered capacitor's study has no axis. Vary where the two materials
meet, and the mesh size with it, in `potential_distribution`:

```console
$ femkit project new layers --from layered_capacitor --yes
[project new] plan: 1 step
  1. copy 13 files of layered_capacitor to ~/femkit-projects/layers
[project new] 1 step; logs in ~/.local/state/femkit/operations/project-layers/20261128T040323.172740Z
[1/1] copy 13 files of layered_capacitor to ~/femkit-projects/layers
[project new] made ~/femkit-projects/layers from layered_capacitor: 13 files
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
next -- check the new project, as any other:
    femkit project check --project layers
```

<!-- edit ~/femkit-projects/layers/studies/potential_distribution.toml -->
```diff
 # what varies, each axis keyed by the address of what it varies — a definition written as its value, `project:definitions.side`; a value of the mesh recipe, `mesh:uniform:size`; a numerics field; or a material's dataset — every axis crossed with every other, but those a group steps together, which cross as one; a value one formula gives is that formula, not an axis (manual: 3 · Write each part)
-# [axes]
+[axes]
+
+[axes."project:definitions.interface"]
+class = "physical sweep"
+values = [0.25, 0.5, 0.75]
+unit = "m"
+
+[axes."mesh:uniform:size"]
+class = "numerical convergence"
+values = [0.25, 0.125]
+unit = "m"
```

```console
$ femkit project check --project layers
[project check] layers: 1 error, 1 note; the first is the next step
  section      part                          file                                           state     engines that can solve it
  Definitions  project                       project.toml                                   complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           complete
  Component    component:slab                components/slab/component.toml                 complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              complete
  Study        study:potential_distribution  studies/potential_distribution.toml            errors    elmer
  Results      observables:layer_energies    observables/layer_energies/observables.toml    complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  complete
  x what is crossed holds axes of 2 classes (numerical convergence, physical sweep), with no `[crossing]` saying why their full product is needed
      studies/potential_distribution.toml: crossing
  - whether `left`, `right` and `sides` are each an outer boundary, and `middle` an interface, is checked once the geometry of `slab` is built
      studies/potential_distribution.toml, line 16: component
$ femkit study prep potential_distribution --project layers --engine elmer --yes
  x what is crossed holds axes of 2 classes (numerical convergence, physical sweep), with no `[crossing]` saying why their full product is needed
      studies/potential_distribution.toml: crossing
[study prep] refused: the parts `study:potential_distribution` uses have findings to resolve
next -- instead:
    femkit project check --project layers
```

The study is refused until the error is fixed: the refusal shows the
findings it rests on first, each at its file and key, then names the part
that has them — `study:potential_distribution`, the study
`potential_distribution` — and the command that shows them all. The template already holds the `[crossing]` to write,
commented out; uncomment it:

<!-- edit ~/femkit-projects/layers/studies/potential_distribution.toml -->
```diff
 # when what is crossed holds axes of more than one class: every axis, and why their full product is needed
-# [crossing]
+[crossing]
 # the address of every axis of the study
-# axes = ["project:definitions.interface", "mesh:uniform:size"]
+axes = ["project:definitions.interface", "mesh:uniform:size"]
 # why the full product is needed, in a sentence
-# reason = "the potential on the interface must be shown converged wherever the interface lies"
+reason = "the potential on the interface must be shown converged wherever the interface lies"
```

```console
$ femkit study list --project layers
[study list] layers: 1 study
  study                   prep can make its cases  cases  engines that can solve it  why not
  potential_distribution  yes                      6      elmer
next -- what the parts' states allow:
    femkit study prep --project layers potential_distribution --engine ENGINE   # make its cases, each stage the engine composes, and the jobs that run them
$ femkit study prep potential_distribution --project layers --engine elmer --dry-run
[study prep] plan: 6 steps
  1. write cases/potential_distribution/707f5c76de71…/case.json: project:definitions.interface = 0.25 m, mesh:uniform:size = 0.25 m
  2. write cases/potential_distribution/2bc65595ac3d…/case.json: project:definitions.interface = 0.25 m, mesh:uniform:size = 0.125 m
  3. write cases/potential_distribution/74849ee60e3a…/case.json: project:definitions.interface = 0.5 m, mesh:uniform:size = 0.25 m
  4. write cases/potential_distribution/6675c3c36e16…/case.json: project:definitions.interface = 0.5 m, mesh:uniform:size = 0.125 m
  5. write cases/potential_distribution/51fa09c3fa52…/case.json: project:definitions.interface = 0.75 m, mesh:uniform:size = 0.25 m
  6. write cases/potential_distribution/6058a0d3562b…/case.json: project:definitions.interface = 0.75 m, mesh:uniform:size = 0.125 m
potential_distribution: 6 cases to write, 0 kept
  case                                                              point                                                                written
  707f5c76de714dcee7744b352d984433cd07cddc2c810db95af7330127b4d1de  project:definitions.interface = 0.25 m, mesh:uniform:size = 0.25 m   to write
  2bc65595ac3d3f5cd82c305a5101ca14349f4adb493e89f1f5e56037e052c994  project:definitions.interface = 0.25 m, mesh:uniform:size = 0.125 m  to write
  74849ee60e3a44ccf189685a20a38ddc18d001f687a3cb7e05dea34626e1b916  project:definitions.interface = 0.5 m, mesh:uniform:size = 0.25 m    to write
  6675c3c36e16e88f49196234b2e2b2acf493e4a04df2661bf18d3f739ea8d0d5  project:definitions.interface = 0.5 m, mesh:uniform:size = 0.125 m   to write
  51fa09c3fa52315e81d01bd33f0cfc5e3c9a0e16b3b642065d4b79e467d4f504  project:definitions.interface = 0.75 m, mesh:uniform:size = 0.25 m   to write
  6058a0d3562b7913609aa074dd62b8f8bd8f53543c43d504b09177d9211c579d  project:definitions.interface = 0.75 m, mesh:uniform:size = 0.125 m  to write
  ! its stages wait: there is no record of this machine in ~/.config/femkit/machines
      femkit config init   # asks for activation.preamble and activation.command
      femkit job probe --write   # measure this machine, and write its record
```

Three positions of the interface, each at two mesh sizes: six cases. When the interface moves, everything that uses
it moves with it: the geometry script is handed `interface` at each case's
value, and the observable `potential_middle` of `layer_potentials`, whose
function reads `case.defs.interface`, reads the potential on the interface
wherever it lies.

## The engine that solves them — `--engine`

A study names no solver. You choose the one that solves its cases when you
prep it, `--engine elmer`, and you may choose another at any time: each
engine starts from the study's one set of geometries (chapter 7), and what
each engine makes of them — its meshes, its solves, its observables — is
kept apart. Prep with no engine is refused: there is nothing to prepare
until you say which engine solves the study, and the refusal offers each
engine that can:

```console
$ femkit study prep potential_distribution --project layers --dry-run
[study prep] refused: no engine is named for the study potential_distribution: its stages are the translation of its structure for an engine, so the engine that solves it is named, `--engine`
next -- instead:
    femkit study prep --project layers potential_distribution --engine elmer
```

An engine femkit does not have is refused, with the one you may mean:

```console
$ femkit study prep potential_distribution --project layers --engine elmr --dry-run
[study prep] refused: `elmr` is no engine femkit solves with: elmer, ngsolve; did you mean `elmer`?
next -- instead:
    femkit study prep --project layers potential_distribution --engine elmer
```

Checking one solver against the other — the same case solved by each, the
two answers compared — is how you catch a mistake in either. It waits for
NGSolve's plan ([plan](../plans/plan.md) § 4, T, slice 2).

## What happens next

Each case's stages are made by the three jobs `study prep` writes for the
engine — its meshing, its solves, its observables — each launched with
`femkit job launch`, and each ending with the step after it (chapter 7);
`femkit result show` then shows each case's observables, and `femkit case
show` one case in full.
