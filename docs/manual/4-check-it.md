# 4 · Check it

**Role:** manual
**Status:** current; what is not built yet is marked so
**Authority:** none of its own: it shows what femkit does, and the basic
tests run each example and hold it to what femkit prints

`project check` reads every file of a project and says what is wrong, before
anything runs. It changes nothing. Each thing it says is a **finding**, with
the file and the key it is about, and, where femkit can tell, what would be
right. While there is an error, the first one is your next step: fix it,
check again, repeat — nothing else is offered beside it. A warning or a note
never stops you: with none of those errors left, the check offers what your
parts allow next, `study prep` among them.

```mermaid
flowchart LR
    W["you write or change<br/>a file, in your editor"] --> C["project check"]
    C -->|"findings: the first<br/>is your next step"| W
    C -->|"no errors"| E["study prep<br/>(chapters 5, 7)"]
```

To follow along:

```console
$ femkit config set paths.projects ~/femkit-projects --yes
[config set] plan: 1 step
  1. set paths.projects: unset -> ~/femkit-projects
[config set] 1 step; logs in `~/.local/share/femkit/state/operations/config/20261130T170727.872817Z`
[1/1] set paths.projects: unset -> ~/femkit-projects
[config set] set paths.projects: unset -> ~/femkit-projects, in `~/.local/share/femkit/config/config.toml`
$ femkit project new layers --from layered_capacitor --yes
[project new] plan: 3 steps
  1. make the projects root ~/femkit-projects
  2. make the global library ~/femkit-projects/materials, with a copy of femkit's materials: vacuum
  3. copy 13 files of layered_capacitor to ~/femkit-projects/layers
[project new] 3 steps; logs in `~/.local/share/femkit/state/operations/project.new/20261130T220326.130919Z`
[1/3] make the projects root ~/femkit-projects
[2/3] make the global library ~/femkit-projects/materials, with a copy of femkit's materials: vacuum
[3/3] copy 13 files of layered_capacitor to ~/femkit-projects/layers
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

Work inside the project's folder: there, `femkit project check` checks this
project, with no `--project`.

```console
$ cd ~/femkit-projects/layers
```

## A check with nothing wrong

```console
$ femkit project check
[project check] `layers`: every part loads and checks
  section      part                          file                                           shows       state     engines that can solve it
  Definitions  project                       project.toml                                   up to date  complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date  complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date  complete
  Component    component:slab                components/slab/component.toml                 up to date  complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date  complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date  complete
  Study        study:potential_distribution  studies/potential_distribution.toml            up to date  complete  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    up to date  complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date  complete
next -- prep a study:
    femkit study prep --project layers potential_distribution --engine ENGINE   # Prepare
```

The first line sums up the project. Then each part, one line each, in the
order they build on each other: what it is — `material:dielectric_1` is the
material named `dielectric_1`, `study:potential_distribution` the study
named `potential_distribution` — its file, under `shows` the word its card
on the page shows, and beside it its **state**, which the word stands for:

| shows | state | means |
|---|---|---|
| *up to date* | `complete` | the file reads, and nothing is wrong with it; a warning or a note leaves a part up to date |
| *needs attention* | `errors` | the file reads, and `project check` found an error in it |
| *needs attention* | `unloadable` | the file cannot be read; its findings say why |
| *needs attention* | `uses_errors` | a study whose own file is fine, but a part it uses cannot be read or has an error; the error stays on that part, and the study is `complete` again once that part is fixed |

For each study, the last column names the engines that can solve it
(chapter 3). The study names none itself; you choose one when you prep it —
the next step, at the end, where `--engine ENGINE` stands for one of them
(chapter 5).

Under the table come the findings; here there are none. femkit checks what
your files say — a part, a file or a value missing, a name that points at
nothing, a value of the wrong form, a condition on a group of a level its
kind does not stand on (`wrong-level`), a body with no material where the
physics reads one (`unassigned`) — and never judges your geometry or your
physics. Where a group lies, outside or between two bodies, is yours. What
an engine has no place for, `study prep` says when you prep with that
engine (chapter 3).

On the page, the same check stands beside the Project workspace's
flowchart: each card shows its part's state and counts its findings, and
the Findings tab lists them, each leading to its card. It is the same
`project check`.

## Reading a finding

Each finding opens with its mark:

| mark | kind | means |
|---|---|---|
| `x` | **error** | something is wrong: `study prep` refuses every study that uses this file until it is fixed |
| `!` | **warning** | probably not what you meant, though it stops no calculation but its own: a file femkit ignores, a study the project file does not name |
| `-` | **note** | something to know: a value not computed yet, or what was left out |

Errors come first, then warnings, then notes. Under each finding:

- the **file**, from the project's folder, and after the colon the **key**
  in it — `assign.high.material` is the key `material` under the heading
  `[assign.high]`;
- `right:` — what would be right there, written as you would type it in the
  file, when femkit can tell;
- `one of:` — the values that would do, when there is a choice.

Here are four mistakes at once. A new study, finer than the template's —
second-degree elements instead of first — made by copying it and changing
the degree:

```console
$ cp studies/potential_distribution.toml studies/fine.toml
```

<!-- edit ~/femkit-projects/layers/studies/fine.toml -->
```diff
 # its polynomial degree, 1 or more
-degree = 1
+degree = 2
```

A misspelled material name:

<!-- edit ~/femkit-projects/layers/components/slab/component.toml -->
```diff
 [assign.high]
 # the material, by name: the project's, else your global library's; `GLOBAL/<name>` for the library's
-material = "dielectric_2"
+material = "dielectric2"
```

An observable taking a group the slab does not promise:

<!-- edit ~/femkit-projects/layers/observables/layer_energies/observables.toml -->
```diff
 # the groups it reads, by name, as `case.groups.<name>`, with their regions in the mesh
-groups = ["low"]
+groups = ["lower"]
```

And a file of notes in the project's folder:

<!-- write ~/femkit-projects/layers/notes.txt -->
```text
the finer study: does degree 2 change the energies?
```

```console
$ femkit project check
[project check] `layers`: 3 errors, 2 warnings; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 needs attention  errors
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date       complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:fine                    studies/fine.toml                              needs attention  uses_errors  elmer, ngsolve
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    needs attention  errors
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date       complete
  x no material `dielectric2` in the project's `materials/` or the global library `~/femkit-projects/materials`; did you mean `dielectric_2`?
      components/slab/component.toml, line 69: assign.high.material
      right: `"dielectric_2"`
  x `energy_low` reads `case.groups.low` (`observe.py`, line 11), but its `takes.groups` lists no `low`: list in `takes` what the function reads
      observables/layer_energies/observables.toml, line 34: observables.energy_low.takes.groups
  x `energy_low` takes the group `lower`, and the component `slab` the study `potential_distribution` solves promises no `lower`; did you mean `low`?
      observables/layer_energies/observables.toml, line 34: observables.energy_low.takes.groups
      one of: `"low"`, `"left"`, `"middle"`, `"right"`, `"sides"` or `"high"`
  ! the study `fine` is not listed in the project file, so it is not used
      project.toml, line 22: studies
      right: `["potential_distribution", "fine"]`
  ! femkit ignores this file: it is no part of the project; put your own files in `custom/`
      notes.txt
```

The first error says where femkit looked for the material — in both places
a material can be, the project's `materials/` and your global library —
and gives the closest name it found as `right:`. Fix it:

<!-- edit ~/femkit-projects/layers/components/slab/component.toml -->
```diff
-material = "dielectric2"
+material = "dielectric_2"
```

```console
$ femkit project check
[project check] `layers`: 2 errors, 2 warnings; the first is the next step
  section      part                          file                                           shows            state     engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 up to date       complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date       complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:fine                    studies/fine.toml                              up to date       complete  elmer, ngsolve
  Study        study:potential_distribution  studies/potential_distribution.toml            up to date       complete  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    needs attention  errors
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date       complete
  x `energy_low` reads `case.groups.low` (`observe.py`, line 11), but its `takes.groups` lists no `low`: list in `takes` what the function reads
      observables/layer_energies/observables.toml, line 34: observables.energy_low.takes.groups
  x `energy_low` takes the group `lower`, and the component `slab` the study `potential_distribution` solves promises no `lower`; did you mean `low`?
      observables/layer_energies/observables.toml, line 34: observables.energy_low.takes.groups
      one of: `"low"`, `"left"`, `"middle"`, `"right"`, `"sides"` or `"high"`
  ! the study `fine` is not listed in the project file, so it is not used
      project.toml, line 22: studies
      right: `["potential_distribution", "fine"]`
  ! femkit ignores this file: it is no part of the project; put your own files in `custom/`
      notes.txt
```

Now the first two are the observable's group: its function reads
`case.groups.low`, which its `takes` no longer names; and no study it reads
pairs a component that promises `lower` — `one of:` listing the groups the
slab does promise. The warning after it says the new study is not named in the
project file, so it would never be used — never turned into calculations,
which femkit calls **cases** (chapter 5) — and `right:` gives the whole list
to write. The second warning is the notes file: femkit reads only the files
a project is made of, and your own files go in `custom/`. Fix all three:

<!-- edit ~/femkit-projects/layers/observables/layer_energies/observables.toml -->
```diff
-groups = ["lower"]
+groups = ["low"]
```

<!-- edit ~/femkit-projects/layers/project.toml -->
```diff
 # the project's studies, by name: each in `studies/<name>.toml`
-studies = ["potential_distribution"]
+studies = ["potential_distribution", "fine"]
```

```console
$ mkdir custom
$ mv notes.txt custom/
$ femkit project check
[project check] `layers`: every part loads and checks
  section      part                          file                                           shows       state     engines that can solve it
  Definitions  project                       project.toml                                   up to date  complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date  complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date  complete
  Component    component:slab                components/slab/component.toml                 up to date  complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date  complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date  complete
  Study        study:fine                    studies/fine.toml                              up to date  complete  elmer, ngsolve
  Study        study:potential_distribution  studies/potential_distribution.toml            up to date  complete  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    up to date  complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date  complete
next -- prep a study:
    femkit study prep --project layers fine --engine ENGINE   # Prepare
    femkit study prep --project layers potential_distribution --engine ENGINE   # Prepare
```

Nothing is left: every part checks, and the next step is a study's prep.

## A file that does not read

A file that is not valid TOML — here a quantity whose closing `}` is missing —
cannot be read at all. The finding gives its line, and the part's state says
so — `mesh:uniform`, written as in the table, the mesh recipe `uniform`. Each
study that uses it is `uses_errors` until it reads again; what a study pairs
with it is checked once it reads:

<!-- edit ~/femkit-projects/layers/mesh/uniform.toml -->
```diff
 # the largest element size anywhere: a length above 0
-size = {value = 0.25, unit = "m"}
+size = {value = 0.25, unit = "m"
```

```console
$ femkit project check
[project check] `layers`: 1 error; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 up to date       complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date       complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              needs attention  unloadable
  Study        study:fine                    studies/fine.toml                              needs attention  uses_errors
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors
  Results      observables:layer_energies    observables/layer_energies/observables.toml    up to date       complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date       complete
  x a table opened with `{` is not closed with `}`
      mesh/uniform.toml, line 13
```

<!-- edit ~/femkit-projects/layers/mesh/uniform.toml -->
```diff
 # the largest element size anywhere: a length above 0
-size = {value = 0.25, unit = "m"
+size = {value = 0.25, unit = "m"}
```

Every other file is still read and checked: one broken file never hides the
findings in the others.

## The project as a graph — `project graph`

`project graph` shows how the files name each other: every part, every
named thing inside it, and every **wire** — a place where one file names
another, or uses a definition. The Laplace template, the smaller of the two —
from inside `layers`, another project is named with `--project`:

```console
$ femkit project new square --from laplace_square --yes
[project new] plan: 1 step
  1. copy 10 files of laplace_square to ~/femkit-projects/square
[project new] 1 step; logs in `~/.local/share/femkit/state/operations/project-square/20261130T220335.218618Z`
[1/1] copy 10 files of laplace_square to ~/femkit-projects/square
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
$ femkit project graph --project square
[project graph] `square`: 24 nodes, 11 wires
description: Laplace on a square: 0 V on the left side, the bias on the right, the top and bottom insulating
  node                                                         kind                   shows       state     value   material  kind          cases `study prep` makes now  values                     unit
  project                                                      project                up to date  complete
  project:definitions.side                                     definition                                   1 m
  project:definitions.bias                                     definition                                   1 V
  material:vacuum                                              material               up to date  complete
  material:vacuum:properties.relative_permittivity             property
  component:square                                             component              up to date  complete
  component:square:frame                                       frame
  component:square:inputs.definitions.side                     input
  component:square:groups.domain                               group
  component:square:groups.left                                 group
  component:square:groups.right                                group
  component:square:groups.sides                                group
  component:square:assign.domain                               assignment                                           `vacuum`
  physics:electrostatics                                       physics                up to date  complete
  physics:electrostatics:conditions.left                       condition: potential                         `0 V`             `potential`
  physics:electrostatics:conditions.right                      condition: potential                         `bias`            `potential`
  physics:electrostatics:conditions.sides                      condition: insulating                                          `insulating`
  mesh:uniform                                                 mesh                   up to date  complete
  study:potential_distribution                                 study                  up to date  complete                                  3
  study:potential_distribution:steps.potential                 step: stationary
  study:potential_distribution:numerics                        numerics
  study:potential_distribution:axes."mesh:uniform:size"        axis                                                                                                       `0.1`, `0.05` and `0.025`  `m`
  observables:midpoint_potential                               observables            up to date  complete
  observables:midpoint_potential:observables.potential_centre  observable: float

  from                          to                                                           to port             written at
  component:square              project                                                      components          project:components
  study:potential_distribution  project                                                      studies             project:studies
  project:definitions.side      component:square                                             inputs.definitions  component:square:inputs.definitions.side
  material:vacuum               component:square:assign.domain                               material            component:square:assign.domain.material
  project:definitions.bias      physics:electrostatics:conditions.right                                          physics:electrostatics:conditions.right.value
  component:square              study:potential_distribution                                 component           study:potential_distribution:component
  mesh:uniform                  study:potential_distribution                                 mesh                study:potential_distribution:mesh
  physics:electrostatics        study:potential_distribution:steps.potential                 physics             study:potential_distribution:steps.potential.physics
  mesh:uniform                  study:potential_distribution:axes."mesh:uniform:size"                            study:potential_distribution:axes."mesh:uniform:size"
  study:potential_distribution  observables:midpoint_potential                               studies             observables:midpoint_potential:studies
  project:definitions.side      observables:midpoint_potential:observables.potential_centre  takes.definitions   observables:midpoint_potential:observables.potential_centre.takes.definitions
```

Each line of the first table is one **node** — a part, or a thing inside
it, named by its part and its key — with its kind, its word and its state, and, where
some node has findings, how many name it: `study:potential_distribution:steps.potential` is the step
`potential` of the study `potential_distribution`. The project's description heads the
tables on a line of its own, as the page's banner heads the canvas; the last columns
are what the page shows on each card, each under its label: a definition's value, a
thing's value as its file writes it — an assignment's material, a condition's kind and
value, an axis's values and unit — and the cases `study prep` makes of a study. Where a part names something that is no node of the graph,
one more column, `names`, says what — none does here, and a study names no engine, on the
page as here. `shows` is the one plain word the page colours a card by
— *up to date* or *needs attention* — and the part's own state stands beside it. Each line of the second is one wire: from the thing named,
to the thing that names it, and the key where the name is written — the
direction the page draws it, what is given flowing to what takes it. The
observables part takes a wire from each study it reads, at its `studies`:
it comes after them.

The physics and the mesh name groups — `left`, `right`, `sides` — and the
component promises them; which promise each name meets is the study's
pairing. `--study` draws it: each group a condition, a recipe or an
observable names is wired from the component's group of that name, through
the study you name:

```console
$ femkit project graph --project square --study potential_distribution
[project graph] `square`: 24 nodes, 14 wires
description: Laplace on a square: 0 V on the left side, the bias on the right, the top and bottom insulating
  node                                                         kind                   shows       state     value   material  kind          cases `study prep` makes now  values                     unit
  project                                                      project                up to date  complete
  project:definitions.side                                     definition                                   1 m
  project:definitions.bias                                     definition                                   1 V
  material:vacuum                                              material               up to date  complete
  material:vacuum:properties.relative_permittivity             property
  component:square                                             component              up to date  complete
  component:square:frame                                       frame
  component:square:inputs.definitions.side                     input
  component:square:groups.domain                               group
  component:square:groups.left                                 group
  component:square:groups.right                                group
  component:square:groups.sides                                group
  component:square:assign.domain                               assignment                                           `vacuum`
  physics:electrostatics                                       physics                up to date  complete
  physics:electrostatics:conditions.left                       condition: potential                         `0 V`             `potential`
  physics:electrostatics:conditions.right                      condition: potential                         `bias`            `potential`
  physics:electrostatics:conditions.sides                      condition: insulating                                          `insulating`
  mesh:uniform                                                 mesh                   up to date  complete
  study:potential_distribution                                 study                  up to date  complete                                  3
  study:potential_distribution:steps.potential                 step: stationary
  study:potential_distribution:numerics                        numerics
  study:potential_distribution:axes."mesh:uniform:size"        axis                                                                                                       `0.1`, `0.05` and `0.025`  `m`
  observables:midpoint_potential                               observables            up to date  complete
  observables:midpoint_potential:observables.potential_centre  observable: float

  from                          from port  to                                                           to port             written at
  component:square                         project                                                      components          project:components
  study:potential_distribution             project                                                      studies             project:studies
  project:definitions.side                 component:square                                             inputs.definitions  component:square:inputs.definitions.side
  material:vacuum                          component:square:assign.domain                               material            component:square:assign.domain.material
  project:definitions.bias                 physics:electrostatics:conditions.right                                          physics:electrostatics:conditions.right.value
  component:square                         study:potential_distribution                                 component           study:potential_distribution:component
  mesh:uniform                             study:potential_distribution                                 mesh                study:potential_distribution:mesh
  physics:electrostatics                   study:potential_distribution:steps.potential                 physics             study:potential_distribution:steps.potential.physics
  mesh:uniform                             study:potential_distribution:axes."mesh:uniform:size"                            study:potential_distribution:axes."mesh:uniform:size"
  study:potential_distribution             observables:midpoint_potential                               studies             observables:midpoint_potential:studies
  project:definitions.side                 observables:midpoint_potential:observables.potential_centre  takes.definitions   observables:midpoint_potential:observables.potential_centre.takes.definitions
  component:square              left       physics:electrostatics:conditions.left                       left                physics:electrostatics:conditions.left
  component:square              right      physics:electrostatics:conditions.right                      right               physics:electrostatics:conditions.right
  component:square              sides      physics:electrostatics:conditions.sides                      sides               physics:electrostatics:conditions.sides
```

On the page, the Project workspace draws this graph as its flowchart, and
its study chooser is `--study`.

`--mermaid` prints the same graph as a Mermaid diagram, to paste into a
Markdown file between ` ```mermaid ` fences — GitHub, and many editors,
draw it:

```console
$ femkit project graph --project square --mermaid
flowchart LR
    subgraph n0box["project"]
        n0["square<br/>project"]
        n1["side<br/>definition"]
        n2["bias<br/>definition"]
    end
    subgraph n3box["material:vacuum"]
        n3["vacuum<br/>material"]
        n4["relative_permittivity<br/>property"]
    end
    subgraph n5box["component:square"]
        n5["square<br/>component"]
        n6["frame<br/>frame"]
        n7["side<br/>input"]
        n8["domain<br/>group"]
        n9["left<br/>group"]
        n10["right<br/>group"]
        n11["sides<br/>group"]
        n12["domain<br/>assignment"]
    end
    subgraph n13box["physics:electrostatics"]
        n13["electrostatics<br/>physics"]
        n14["left<br/>condition: potential"]
        n15["right<br/>condition: potential"]
        n16["sides<br/>condition: insulating"]
    end
    n17["uniform<br/>mesh"]
    subgraph n18box["study:potential_distribution"]
        n18["potential_distribution<br/>study"]
        n19["potential<br/>step: stationary"]
        n20["numerics<br/>numerics"]
        n21["size<br/>axis"]
    end
    subgraph n22box["observables:midpoint_potential"]
        n22["midpoint_potential<br/>observables"]
        n23["potential_centre<br/>observable: float"]
    end
    n5 -->|components| n0
    n18 -->|studies| n0
    n1 -->|inputs.definitions| n5
    n3 -->|material| n12
    n2 --> n15
    n5 -->|component| n18
    n17 -->|mesh| n18
    n13 -->|physics| n19
    n17 --> n21
    n18 -->|studies| n22
    n1 -->|takes.definitions| n23
```

## Editing a file on the page

When a project lies on a machine your own editor cannot reach — a cluster
whose page you open through a tunnel (chapter 1, *The web page*) — you can
change its files on the page. Choose a part on the Project canvas: its file
opens beside the canvas, each finding marked at its line and key, each key's
help shown as you point at it — naming the section of this manual that
explains the key further, where one does. Press **Edit**, and the keys the
file may hold, and the values each key allows, are offered as you type. What
is saved is exactly what you typed: the page formats nothing, and keeps no
history — the editor's undo works while you type, and a saved file's
history is your own tools' to keep. The project's `definitions.py` is
shown, and cannot be saved on the page yet.

Saving shows what the change does before anything is written:

```mermaid
flowchart LR
    T["Edit: you type<br/>in the file"] --> S["save the file"]
    S --> I["what the change does,<br/>shown first and marked<br/>on the diagrams"]
    I -->|"Apply"| W["the file written,<br/>exactly as typed"]
    I -->|"Discard"| T
```

What the change does is said as findings, the same marks as `project
check`'s, each on the diagram where it lands:

- each finding the change brings, and each it resolves — among them, a group
  the component no longer promises that a physics, a mesh recipe, an
  observable or a material's assignment still names;
- a group the component now promises that a geometry already built does
  not hold;
- the cases a study no longer makes, and the new ones;
- the stages made anew, each saying why — `the recipe.json femkit writes for
  it changed`, say, or `your file geometry.py changed` — and that its finished
  run is no longer used; those it makes impossible, and those no longer
  needed;
- a job still running a stage the change makes anew: it runs on with what it
  was given, and `job cancel` stops it;
- the computed definitions that will be computed again.

None of these stops the save: the file is yours, and you decide. One thing
does: a file changed since the page opened it — in your own editor, say — is
not saved over; read it again (**Reload**) and make the change there. A
change made in your own editor has no "before" the page saw: `project check`
shows its findings, and `study flow` each stage's state (chapter 7). The page
shows that change as soon as you come back to it; **Refresh**, at the end of
a view's header, reads it again whenever you want.
