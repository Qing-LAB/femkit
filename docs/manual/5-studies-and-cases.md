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
$ femkit config set paths.projects ~/femkit-projects --yes
[config set] plan: 1 step
  1. set paths.projects: unset -> ~/femkit-projects
[config set] 1 step; logs in ~/.local/share/femkit/state/operations/config/20261130T170743.946425Z
[1/1] set paths.projects: unset -> ~/femkit-projects
[config set] set paths.projects: unset -> ~/femkit-projects, in ~/.local/share/femkit/config/config.toml
$ femkit project new square --from laplace_square --yes
[project new] plan: 3 steps
  1. make the projects root ~/femkit-projects
  2. make the global library ~/femkit-projects/materials, with a copy of femkit's materials: vacuum
  3. copy 10 files of laplace_square to ~/femkit-projects/square
[project new] 3 steps; logs in ~/.local/share/femkit/state/operations/project.new/20261130T220342.461299Z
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
```

## A project's studies — `study list`

```console
$ femkit study list --project square
[study list] square: 1 study
  study                   prep can make its cases  cases  engines that can solve it  why not
  potential_distribution  yes                      3      elmer
next -- prep a study:
    femkit study prep --project square potential_distribution --engine ENGINE   # make its cases, stages and jobs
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
  1. write cases/potential_distribution/5aed09511452…/case.json: mesh:uniform:size = 0.1 m
  2. write cases/potential_distribution/95b249fe0a6d…/case.json: mesh:uniform:size = 0.05 m
  3. write cases/potential_distribution/42f65a5a9dbc…/case.json: mesh:uniform:size = 0.025 m
potential_distribution: 3 cases to write, 0 kept
  case                                                              point                        written
  5aed09511452ac537168ddc8fa0489ae29cb380c389c856ae4e33f7a822cc50a  mesh:uniform:size = 0.1 m    to write
  95b249fe0a6da29e869a8d3d5e9edb87e090eb84832625e8428e1a4657196782  mesh:uniform:size = 0.05 m   to write
  42f65a5a9dbcaf6a3c7355b8f787127173689ee7bd50b68cb6ac83f9136e97d9  mesh:uniform:size = 0.025 m  to write
  ! its stages wait: there is no record of this machine in ~/.local/share/femkit/config/machines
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
  1. write cases/potential_distribution/5aed09511452…/case.json: mesh:uniform:size = 0.1 m
  2. write cases/potential_distribution/95b249fe0a6d…/case.json: mesh:uniform:size = 0.05 m
  3. write cases/potential_distribution/42f65a5a9dbc…/case.json: mesh:uniform:size = 0.025 m
[study prep] 3 steps; logs in ~/.local/share/femkit/state/operations/project-square/20261130T170750.230148Z
[1/3] write cases/potential_distribution/5aed09511452…/case.json: mesh:uniform:size = 0.1 m
[2/3] write cases/potential_distribution/95b249fe0a6d…/case.json: mesh:uniform:size = 0.05 m
[3/3] write cases/potential_distribution/42f65a5a9dbc…/case.json: mesh:uniform:size = 0.025 m
[study prep] potential_distribution: 3 cases written, 0 kept
  case                                                              point                        written
  5aed09511452ac537168ddc8fa0489ae29cb380c389c856ae4e33f7a822cc50a  mesh:uniform:size = 0.1 m    now
  95b249fe0a6da29e869a8d3d5e9edb87e090eb84832625e8428e1a4657196782  mesh:uniform:size = 0.05 m   now
  42f65a5a9dbcaf6a3c7355b8f787127173689ee7bd50b68cb6ac83f9136e97d9  mesh:uniform:size = 0.025 m  now
  ! its stages wait: there is no record of this machine in ~/.local/share/femkit/config/machines
      femkit config init   # asks for activation.preamble and activation.command
      femkit job probe --write   # measure this machine, and write its record
$ ls ~/femkit-projects/square/cases/potential_distribution
42f65a5a9dbcaf6a3c7355b8f787127173689ee7bd50b68cb6ac83f9136e97d9
5aed09511452ac537168ddc8fa0489ae29cb380c389c856ae4e33f7a822cc50a
95b249fe0a6da29e869a8d3d5e9edb87e090eb84832625e8428e1a4657196782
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
  5aed09511452ac537168ddc8fa0489ae29cb380c389c856ae4e33f7a822cc50a  mesh:uniform:size = 0.1 m    before
  95b249fe0a6da29e869a8d3d5e9edb87e090eb84832625e8428e1a4657196782  mesh:uniform:size = 0.05 m   before
  42f65a5a9dbcaf6a3c7355b8f787127173689ee7bd50b68cb6ac83f9136e97d9  mesh:uniform:size = 0.025 m  before
  ! its stages wait: there is no record of this machine in ~/.local/share/femkit/config/machines
      femkit config init   # asks for activation.preamble and activation.command
      femkit job probe --write   # measure this machine, and write its record
```

## The cases — `case list`

```console
$ femkit case list --project square
[case list] square: 3 cases written
potential_distribution: 3 cases written; makes 3 cases
  case          point                        made now
  5aed09511452  mesh:uniform:size = 0.1 m    yes
  95b249fe0a6d  mesh:uniform:size = 0.05 m   yes
  42f65a5a9dbc  mesh:uniform:size = 0.025 m  yes
  case          body    material  found now  property               dataset     source                                                                                                                               changed since
  5aed09511452  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  95b249fe0a6d  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  42f65a5a9dbc  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
next -- prep a study:
    femkit study prep --project square potential_distribution --engine ENGINE   # make its cases, stages and jobs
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
 # the geometry order: 2 bends elements to follow a curved surface: one of `1`, `2`
-order = 1
+order = 2
```

```console
$ femkit case list --project square
[case list] square: 3 cases written
potential_distribution: 3 cases written; makes 3 cases
  case          point                        made now
  5aed09511452  mesh:uniform:size = 0.1 m    no
  95b249fe0a6d  mesh:uniform:size = 0.05 m   no
  42f65a5a9dbc  mesh:uniform:size = 0.025 m  no
  case          body    material  found now  property               dataset     source                                                                                                                               changed since
  5aed09511452  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  95b249fe0a6d  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  42f65a5a9dbc  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
next -- prep a study:
    femkit study prep --project square potential_distribution --engine ENGINE   # make its cases, stages and jobs
```

The three cases are still there, and the study no longer makes them
(`made now: no`). Prep writes three new ones:

```console
$ femkit study prep potential_distribution --project square --engine elmer --yes
[study prep] plan: 3 steps
  1. write cases/potential_distribution/05d722f1b84e…/case.json: mesh:uniform:size = 0.1 m
  2. write cases/potential_distribution/d4032f802175…/case.json: mesh:uniform:size = 0.05 m
  3. write cases/potential_distribution/07073cf5e98e…/case.json: mesh:uniform:size = 0.025 m
[study prep] 3 steps; logs in ~/.local/share/femkit/state/operations/project-square/20261130T170757.419264Z
[1/3] write cases/potential_distribution/05d722f1b84e…/case.json: mesh:uniform:size = 0.1 m
[2/3] write cases/potential_distribution/d4032f802175…/case.json: mesh:uniform:size = 0.05 m
[3/3] write cases/potential_distribution/07073cf5e98e…/case.json: mesh:uniform:size = 0.025 m
[study prep] potential_distribution: 3 cases written, 0 kept
  case                                                              point                        written
  05d722f1b84ed65ebd8ad449ca5140ee7569806c0a3e36481cf93ad303188c64  mesh:uniform:size = 0.1 m    now
  d4032f802175ab3adacceca24fa19664581f26a29f17e8d4b0e2d306a2a3f6de  mesh:uniform:size = 0.05 m   now
  07073cf5e98ed0b4409ed35897326005de851cfb7ef058d7928194c4758db997  mesh:uniform:size = 0.025 m  now
  ! its stages wait: there is no record of this machine in ~/.local/share/femkit/config/machines
      femkit config init   # asks for activation.preamble and activation.command
      femkit job probe --write   # measure this machine, and write its record
$ femkit case list --project square
[case list] square: 6 cases written
potential_distribution: 6 cases written; makes 3 cases
  case          point                        made now
  05d722f1b84e  mesh:uniform:size = 0.1 m    yes
  d4032f802175  mesh:uniform:size = 0.05 m   yes
  07073cf5e98e  mesh:uniform:size = 0.025 m  yes
  5aed09511452  mesh:uniform:size = 0.1 m    no
  95b249fe0a6d  mesh:uniform:size = 0.05 m   no
  42f65a5a9dbc  mesh:uniform:size = 0.025 m  no
  case          body    material  found now  property               dataset     source                                                                                                                               changed since
  05d722f1b84e  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  d4032f802175  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  07073cf5e98e  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  5aed09511452  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  95b249fe0a6d  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
  42f65a5a9dbc  domain  vacuum    vacuum     relative_permittivity  definition  the definition of vacuum: its permittivity is the vacuum electric permittivity ε0 itself, so its relative permittivity is exactly 1
next -- prep a study:
    femkit study prep --project square potential_distribution --engine ENGINE   # make its cases, stages and jobs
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
[project new] 1 step; logs in ~/.local/share/femkit/state/operations/project-layers/20261130T220357.694436Z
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
next -- check the new project:
    femkit project check --project layers
```

<!-- edit ~/femkit-projects/layers/studies/potential_distribution.toml -->
```diff
 # what varies: each axis keyed by what it varies, such as `mesh:uniform:size`; axes cross unless in `together`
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
  x axes of 2 classes are crossed (numerical convergence, physical sweep): add a `[crossing]` saying why the full product is needed
      studies/potential_distribution.toml: crossing
  - whether `left`, `right` and `sides` are each an outer boundary, and `middle` an interface, is checked once the geometry of `slab` is built
      studies/potential_distribution.toml, line 15: component
$ femkit study prep potential_distribution --project layers --engine elmer --yes
  x axes of 2 classes are crossed (numerical convergence, physical sweep): add a `[crossing]` saying why the full product is needed
      studies/potential_distribution.toml: crossing
[study prep] refused: the parts `study:potential_distribution` uses have errors to fix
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
 # when axes of more than one class are crossed: every axis, and why the full product is needed
-# [crossing]
+[crossing]
 # every axis of the study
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
next -- prep a study:
    femkit study prep --project layers potential_distribution --engine ENGINE   # make its cases, stages and jobs
$ femkit study prep potential_distribution --project layers --engine elmer --dry-run
[study prep] plan: 6 steps
  1. write cases/potential_distribution/05d7111666be…/case.json: project:definitions.interface = 0.25 m, mesh:uniform:size = 0.25 m
  2. write cases/potential_distribution/c301e04b1a64…/case.json: project:definitions.interface = 0.25 m, mesh:uniform:size = 0.125 m
  3. write cases/potential_distribution/972c681b5f7a…/case.json: project:definitions.interface = 0.5 m, mesh:uniform:size = 0.25 m
  4. write cases/potential_distribution/4323f96c26ef…/case.json: project:definitions.interface = 0.5 m, mesh:uniform:size = 0.125 m
  5. write cases/potential_distribution/1e322e2d6bee…/case.json: project:definitions.interface = 0.75 m, mesh:uniform:size = 0.25 m
  6. write cases/potential_distribution/5cbb896591b7…/case.json: project:definitions.interface = 0.75 m, mesh:uniform:size = 0.125 m
potential_distribution: 6 cases to write, 0 kept
  case                                                              point                                                                written
  05d7111666be8c186abfd3d2b119d7213fe0237e4dfe46026779d8f66ed7e24b  project:definitions.interface = 0.25 m, mesh:uniform:size = 0.25 m   to write
  c301e04b1a6418ce3a606ea19bc097952f38e408477abd89646802fa2828871e  project:definitions.interface = 0.25 m, mesh:uniform:size = 0.125 m  to write
  972c681b5f7a55cfb00ee3f2933d583d6bb00caf499eaf0a93b8388f69ee54eb  project:definitions.interface = 0.5 m, mesh:uniform:size = 0.25 m    to write
  4323f96c26efe450c73b3eedf33e64cc23b403117affc70a3dea2c48a6417aba  project:definitions.interface = 0.5 m, mesh:uniform:size = 0.125 m   to write
  1e322e2d6bee62e110ce8b720b663464212c9683f3082a3d95ec6e668e70e664  project:definitions.interface = 0.75 m, mesh:uniform:size = 0.25 m   to write
  5cbb896591b7892b5ce31fdaa34bdf784156b2fc92a0684578adf33fa8dd3258  project:definitions.interface = 0.75 m, mesh:uniform:size = 0.125 m  to write
  ! its stages wait: there is no record of this machine in ~/.local/share/femkit/config/machines
      femkit config init   # asks for activation.preamble and activation.command
      femkit job probe --write   # measure this machine, and write its record
```

Three positions of the interface, each at two mesh sizes: six cases. When the interface moves, everything that uses
it moves with it: the geometry script is handed `interface` at each case's
value, and the observable `potential_middle` of `layer_potentials`, whose
function reads `case.defs.interface`, reads the potential on the interface
wherever it lies.

### Axes that step together — `[together]`

Some values go in pairs: each sample you made has its own gap and its own
measured tip radius, so three samples are three cases, not nine. Name such
axes as a group under `[together]` — `[together.samples]`, with `axes`, the
addresses of two or more of the study's axes, and `reason`, why their values
belong together. The n-th case takes each one's n-th value, so they hold as
many values each, and they are of one class. The group crosses the other
axes as one axis, at the place of its first. A group naming an address no
axis has, an axis in two groups, axes of two classes, or axes holding
different numbers of values is an error at the group. A value that follows
from another by a formula is no axis: compute it in `definitions.py`
(chapter 3).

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
[study prep] refused: no engine is named for the study potential_distribution: choose the one that solves it with --engine
next -- instead:
    femkit study prep --project layers potential_distribution --engine elmer
```

An engine femkit does not have is refused, with the one you may mean:

```console
$ femkit study prep potential_distribution --project layers --engine elmr --dry-run
[study prep] refused: `elmr` is not an engine; the engines: elmer, ngsolve; did you mean `elmer`?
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
