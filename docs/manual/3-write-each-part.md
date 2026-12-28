# 3 · Write each part

**Role:** manual
**Status:** current; what is not built yet is marked so
**Authority:** none of its own: it shows what femkit does, and the basic
tests run each example and hold it to what femkit prints

A project is made of **parts**: each is one file you write in your own
editor — or, for a geometry, a translator and observables, a folder of a
file and a script — and each says one thing: the shared definitions, a
material, a geometry, the physics, a mesh recipe, a study that puts them
together, a translator that turns a solve's results into another form, and
the observables computed from each solved case. No file names a solver: you
choose the one that solves a study when you prep it (chapter 5). This
chapter goes through each kind, using the two templates of chapter 2, and
shows for each a mistake and what femkit says about it.

Parts refer to each other by name. The geometry promises named pieces —
bodies and faces, which femkit calls **groups** — and everything else is
written on those groups, never on a particular geometry, so a physics, a mesh
recipe or an observables part serves every geometry that promises the
groups it names. A study pairs them; an observables part reads studies once
they are solved:

```mermaid
flowchart LR
    P["project.toml<br/>definitions: length, height, interface, bias"]
    C["components/slab/<br/>component.toml + geometry.py<br/>promises: low, high, middle, left, right, sides"]
    M1["materials/dielectric_1"]
    M2["materials/dielectric_2"]
    PH["physics/electrostatics.toml<br/>conditions on left, right, sides, middle"]
    ME["mesh/uniform.toml"]
    S["studies/potential_distribution.toml<br/>no engine: chosen at prep"]
    OP["observables/layer_potentials/<br/>observables.toml + observe.py<br/>reads definitions, the groups low, middle, high"]
    OE["observables/layer_energies/<br/>observables.toml + observe.py<br/>reads the materials, the groups low, high"]
    P -->|"components, studies"| C
    P --> S
    C -->|"reads length, height, interface"| P
    C -->|"low is filled with"| M1
    C -->|"high is filled with"| M2
    S -->|"component"| C
    S -->|"steps.potential.physics"| PH
    S -->|"mesh"| ME
    S -->|"studies"| OP
    S -->|"studies"| OE
    PH -.->|"names groups of"| C
    OP -.->|"names groups of"| C
    OE -.->|"names groups of"| C
```

## How to read a part's file

Every file femkit starts you with explains itself: its first comment names
the chapter here that explains it, such as `(manual: 3 · Write each part)`;
the comment directly above each setting — each **key**, in the file's terms
— is that key's help; and a key shown commented out (`# growth = 0.5`) is one
you may set. Every quantity that has a unit is a small table of its number
and its unit — `{value = 1, unit = "m"}`, `{value = 500, unit = "nm"}`,
`{value = 9.03, unit = "eV"}` — or the name of one of your definitions
(`"bias"`); a plain number with no unit is written as itself (`4`). A
comment followed by a blank line is just prose. Every part's file holds
`schema`, the version of its format: `schema = 3` for a study, a mesh
recipe and an observables part, `schema = 2` for a component, `schema = 1`
for every other. A file stating another version is told, at its `schema`,
the one femkit reads.

The full list of every key of every part, with its type and default, is the
[parts' format page](../formats/parts.md); each section below names its table
there.

To follow along, make the two projects of chapter 2:

```console
$ femkit config set paths.projects ~/femkit-projects --yes
[config set] plan: 1 step
  1. set paths.projects: unset -> ~/femkit-projects
[config set] 1 step; logs in `~/.local/share/femkit/state/operations/config/20261130T170705.978712Z`
[1/1] set paths.projects: unset -> ~/femkit-projects
[config set] set paths.projects: unset -> ~/femkit-projects, in `~/.local/share/femkit/config/config.toml`
$ femkit project new layers --from layered_capacitor --yes
[project new] plan: 3 steps
  1. make the projects root ~/femkit-projects
  2. make the global library ~/femkit-projects/materials, with a copy of femkit's materials: vacuum
  3. copy 13 files of layered_capacitor to ~/femkit-projects/layers
[project new] 3 steps; logs in `~/.local/share/femkit/state/operations/project.new/20261130T220303.796751Z`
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
$ femkit project new square --from laplace_square --yes
[project new] plan: 1 step
  1. copy 10 files of laplace_square to ~/femkit-projects/square
[project new] 1 step; logs in `~/.local/share/femkit/state/operations/project-square/20261130T220304.957826Z`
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
```

Each mistake below is checked with `project check` (chapter 4 reads its
output in detail), then put right before the next.

## The project file — `project.toml`

The project file says what the project is, names its geometries (its
**components**) and its studies, and holds the **definitions** every other
file may use:

```console
$ cat ~/femkit-projects/layers/project.toml
# A layered capacitor (docs/science/electrostatics.md § 9.1): two materials in series between
# two held potentials, with a named interface between them. The exact potential is linear in
# each layer, so first-order elements reproduce it on any mesh; the benchmark's reference values
# follow from the definitions below and the two materials.
#
# This is the project file (manual: 3 · Write each part). The comment above each key is its
# help; a key shown commented out is one you may set.

# the version of this file's format: one of `1`
schema = 1

# your note about it, shown on its card on the page
# note = ""

# what the project is, in a sentence or two
description = "A layered capacitor: relative permittivity 1 up to the interface, 4 beyond it, 0 V on the left side and the bias on the right"

# the project's components, by name: each in `components/<name>/`
components = ["slab"]

# the project's studies, by name: each in `studies/<name>.toml`
studies = ["potential_distribution"]

# the packages your scripts import beyond what femkit's environments hold: a conda package by its name, or a table naming the conda or pip package and the name a script imports it by
# packages = ["pint"]

# the project's definitions, by name: each a number with its unit, given as a value or computed in `definitions.py`
[definitions]

# the slab's extent along x, from the frame's origin
[definitions.length]
# the number's type: one of `int`, `float` or `complex`
type = "float"
# its value, in its unit; a `complex` as `[real, imaginary]`; else set `function`
value = 1
# else its function in `definitions.py`, which reads the others as `defs.<name>`; SI units, angles in degrees
# function = "length"
# its unit, such as `nm` or `F/m`; `1` for a plain number, and always for an `int`
unit = "m"
# your note about it, shown on its card on the page
# note = ""

# the slab's extent along y
[definitions.height]
# the number's type: one of `int`, `float` or `complex`
type = "float"
# its value, in its unit; a `complex` as `[real, imaginary]`; else set `function`
value = 1
# else its function in `definitions.py`, which reads the others as `defs.<name>`; SI units, angles in degrees
# function = "height"
# its unit, such as `nm` or `F/m`; `1` for a plain number, and always for an `int`
unit = "m"
# your note about it, shown on its card on the page
# note = ""

# where the two materials meet, along x: between 0 and the length
[definitions.interface]
# the number's type: one of `int`, `float` or `complex`
type = "float"
# its value, in its unit; a `complex` as `[real, imaginary]`; else set `function`
value = 0.5
# else its function in `definitions.py`, which reads the others as `defs.<name>`; SI units, angles in degrees
# function = "interface"
# its unit, such as `nm` or `F/m`; `1` for a plain number, and always for an `int`
unit = "m"
# your note about it, shown on its card on the page
# note = ""

# the potential the right side is held at
[definitions.bias]
# the number's type: one of `int`, `float` or `complex`
type = "float"
# its value, in its unit; a `complex` as `[real, imaginary]`; else set `function`
value = 1
# else its function in `definitions.py`, which reads the others as `defs.<name>`; SI units, angles in degrees
# function = "bias"
# its unit, such as `nm` or `F/m`; `1` for a plain number, and always for an `int`
unit = "V"
# your note about it, shown on its card on the page
# note = ""
```

- `description`: a sentence or two for you and your colleagues.
- `components` and `studies`: the names of the project's components and
  studies. A component or study the project file does not name is never
  used, and `project check` says so.
- `packages`, shown commented out: the packages your scripts need beyond
  what femkit's environments hold — your geometry scripts beyond Gmsh and
  numpy, your translators' and observables' scripts beyond numpy, scipy,
  matplotlib, netCDF4, xarray and meshio. One list, naming no
  environment: every environment your scripts run in takes it.

  Each conda package is written by its name: `packages = ["pint"]`. A
  package a script imports by another name is written as a small table:
  `{ conda = "scikit-image", module = "skimage" }`; a package from pip
  always so: `{ pip = "example-tool", module = "example_tool" }`. A copy of
  the project carries them, and `femkit env install` installs them on each
  machine (chapter 1). A module of your own goes in the project's
  `modules/` folder as a zip file, `modules/<name>.zip`, holding the module
  or its package; any script of the project may import it by its name, and
  each stage that runs a script importing it carries it, so a change to it
  makes that stage anew. Inside a package of yours, a module imports
  another of it as Python lets it, `from . import shapes`. Name a module
  otherwise than one every run already holds — a module of Python's
  standard library, `project`, or femkit's own — or `project check` says
  so at the zip, `reserved-name`. Any module of Python's standard library
  is there for your geometry, translator and observables scripts too.
- `[definitions]`: the project's shared values, each by its name a small
  table — `type`, the number's kind (`int`, `float` or `complex`); `unit`,
  any unit femkit reads or a product of them (`nm`, `F/m`), `1` for a plain
  number; and either `value`, the number itself, or `function`, the name of
  a function in `definitions.py` that computes it (below). The geometry
  script, the physics, the mesh recipe and the observables use them by name,
  and a study can vary a written one (chapter 5).

A value written as text, its unit inside it, is a mistake:

<!-- edit ~/femkit-projects/layers/project.toml -->
```diff
-value = 0.5
+value = "0.5 m"
```

```console
$ femkit project check --project layers
[project check] `layers`: 1 error; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   needs attention  errors
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 up to date       complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date       complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    up to date       complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date       complete
  x `interface`'s value is `"0.5 m"`, not a real number (`float`); write its unit apart, in `unit`
      project.toml, line 61: definitions.interface.value
```

`project check` lists each part with its state, then its **findings**: here
an error, marked `x`, at the key of `project.toml` that holds the text — a
value is a number, its unit written apart in `unit`. The study uses the
project file, so its state is `uses_errors`, *needs attention*, until
that error is fixed; the error itself stays on `project.toml`. Chapter 4
reads this output line by
line. Put the value back:

<!-- edit ~/femkit-projects/layers/project.toml -->
```diff
-value = "0.5 m"
+value = 0.5
```

What your scripts import beyond what femkit's environments hold, you list in
the project file too, in its one `packages` (chapter 1). A package an
environment your scripts run in holds already is never installed there
again, nor held to another version, and `project check` says so at its line:

<!-- edit ~/femkit-projects/layers/project.toml -->
```diff
 # the packages your scripts import beyond what femkit's environments hold: a conda package by its name, or a table naming the conda or pip package and the name a script imports it by
 # packages = ["pint"]
+packages = ["numpy"]
```

```console
$ femkit project check --project layers
[project check] `layers`: no errors; 1 warning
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
  ! `numpy` is in `gmsh` and `toolbox` already, so this entry is ignored there
      project.toml, line 26: packages
next -- prep a study:
    femkit study prep --project layers potential_distribution --engine ENGINE   # Prepare
```

Take it out again: `gmsh` and `toolbox` hold numpy, and your scripts
import it as they are.

<!-- edit ~/femkit-projects/layers/project.toml -->
```diff
 # packages = ["pint"]
-packages = ["numpy"]
```

Every key a project file may hold — each definition's, and each of your
scripts' own packages — is listed with its help in the
[parts' format page](../formats/parts.md).

### A value you calculate — `definitions.py`

A value you need to calculate comes from a Python function in one file of
the project, `definitions.py`, which every template starts with its header:
`import numpy as np`, `from scipy import constants` and `import
project.definitions as defs`. The definition names its function:

```toml
[definitions.gap]
type = "float"
value = 10
unit = "nm"

[definitions.half_gap]
type = "float"
function = "half_gap"
unit = "nm"
```

```python
def half_gap():
    return defs.gap / 2
```

- A function takes no arguments and reads every other definition as
  `defs.<name>` — a plain number of its type, **in SI units**, an angle in
  degrees — and returns its own value the same way: `defs.gap` above is
  `1e-08`, and the `5e-09` it returns is shown as 5 nm. You never convert a
  unit; femkit does, both ways.
- The file may hold only imports and functions. It may import what
  `model_prep`, the environment your functions run in, holds — numpy,
  scipy, netCDF4 and xarray — `math`, `cmath`, `project.definitions`,
  femkit's store and its comparison (below, with `observe.py`) and a zip
  module of the project's `modules/` folder (above). `project check`
  reads it without running it, and says at its line a `defs.<name>` naming
  no definition (`no-such-definition`), a name of femkit's under `defs`,
  such as `defs.frame.gap`, which this file cannot read (`read-not-here`:
  it reads your definitions alone), a use of `defs` that is no chain of
  names written out, such as `getattr(defs, name)` (`defs-not-a-chain`), a
  circle of functions, a function the file lacks, or anything else at its
  top level.
- femkit runs your functions in `model_prep`, which the install sets up
  with the others (chapter 1). `project check` runs them to
  validate them and writes nothing; `study prep` runs them once for every
  point of the study and keeps their values in `computed/<study>/definitions.nc`,
  which every other command reads while it is in step with your files. A
  function that fails, returns a number not of its type, or runs past a
  minute is a finding at its definition, with the file and the line. Saving a
  file never runs them.

## A material — `materials/<name>/material.toml`

A material is a folder holding `material.toml` and any tables it uses. Its
name is the folder's name. Here is the second layer's material:

```console
$ cat ~/femkit-projects/layers/materials/dielectric_2/material.toml
# The layered capacitor's second material (manual: 6 · Materials), filling the layer beyond the
# interface: relative permittivity 4, the benchmark's choice.

# the version of this file's format: one of `1`
schema = 1

# your note about it, shown on its card on the page
# note = ""

# the name shown for it; other files name it by its folder's name
display = "Dielectric 2"

# its chemical formula, as `Au` or `SiO2`
# formula = "SiO2"

# other names it goes by, for you to read
# aliases = ["second layer"]

# each property, by name, holding its datasets, each named after its source
[properties]

# the material's relative permittivity, in 1
[properties.relative_permittivity]

# the dataset named `demo_value`
[properties.relative_permittivity.demo_value]
# a real constant: `{value, unit}`, a plain number where it has no unit
value = 4
# the convention of the source's complex values: one of `real`, `exp(-iwt)` or `exp(+iwt)`
convention = "real"
# where the data comes from: a citation, with its DOI where it has one
source = "the layered capacitor benchmark's choice (docs/science/electrostatics.md § 9.1)"
# where the data holds: `all`, or `{value = [from, to], unit = "…"}` in its variable
range = "all"

# anything you keep with the material; femkit ignores it
# [notes]
```

Each **property** — here `relative_permittivity`, the one an electrostatics
calculation reads — holds one or more **datasets**: a dataset is one set of
values for the property, from one source, and named after it: here
`demo_value`, the value the demo's benchmark chose. Every
dataset says where it comes from (`source`), whether its values are real or
complex and, if complex, in which sign convention (`convention`), and over
what range they hold (`range`). A dataset can be a single value, as here, a
table, or a dispersion formula: chapter 6 is about materials.

A value in the wrong unit — a relative permittivity has none:

<!-- edit ~/femkit-projects/layers/materials/dielectric_2/material.toml -->
```diff
 # a real constant: `{value, unit}`, a plain number where it has no unit
-value = 4
+value = { value = 4, unit = "V" }
```

```console
$ femkit project check --project layers
[project check] `layers`: 1 error; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           needs attention  errors
  Component    component:slab                components/slab/component.toml                 up to date       complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date       complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    up to date       complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date       complete
  x `value` is `{value = 4, unit = "V"}`, a quantity of `current^-1 length^2 mass time^-3`; it needs a number with no unit
      materials/dielectric_2/material.toml, line 28: properties.relative_permittivity.demo_value.value
```

femkit names what it read by its dimension in SI base quantities — a volt is
mass × length² ÷ (time³ × current) — and a relative permittivity has none: it
is a plain number, written as itself. Put it back:

<!-- edit ~/femkit-projects/layers/materials/dielectric_2/material.toml -->
```diff
 # a real constant: `{value, unit}`, a plain number where it has no unit
-value = { value = 4, unit = "V" }
+value = 4
```

Every key a material may hold — and each of a dataset: a value, a table
or a model — is listed with its help in the
[parts' format page](../formats/parts.md).

## A component — `components/<name>/`

A **component** is one geometry: a Python script that draws it with Gmsh,
`geometry.py`, and the file that wraps it, `component.toml`, which says what
the script needs and what it promises. The layered capacitor's slab looks
like this, each name a group its script promises:

```text
            sides (the top)
     ┌───────────────┬───────────────┐
     │               │               │
left │      low      │     high      │ right
     │               │               │
     └───────────────┴───────────────┘
   x = 0       x = interface     x = length
            sides (the bottom)
                    middle: the face between low and high
```

```console
$ cat ~/femkit-projects/layers/components/slab/component.toml
# The slab (manual: 3 · Write each part): what geometry.py reads, the groups it promises (two
# bodies, the interface between them, and the outer sides), and the material that fills each body.

# the version of this file's format: one of `2`
schema = 2

# your note about it, shown on its card on the page
# note = ""

# the space the script draws in: its dimension and unit; other files' points are measured from its origin
[frame]
# the geometry's dimension, drawn in the x-y plane when 2: one of `2` or `3`
dimension = 2
# the length unit of the script's numbers, and of the lengths it is handed
unit = "m"

# for an axisymmetric 2-D geometry, the axis it turns about
# [frame.symmetry]
# the axis of revolution, in the drawing's plane: one of `x` or `y`
# axis = "y"

# the files the script reads beside its own numbers
# [inputs]

# the files the script reads, by path in the component's folder, each with its SHA-256
# [inputs.files]
# "profile.csv" = "<the file's SHA-256>"

# what the script writes beside the geometry: a mesh, only for a script that meshes too
# [outputs]

# a mesh the script writes too, naming every group, for one no recipe can describe; engines use it unchanged
# [outputs.mesh]
# its geometry order, as a mesh recipe's — 2 for elements bent to follow a curved surface: one of `1` or `2`
# order = 2

# the groups the script promises, each with its dimension: the frame's for a body, one less for a face, 0 for a point
[groups]
# the layer from x = 0 to the interface
low = 2
# the layer from the interface to x = length
high = 2
# the face between the two layers, at x = interface
middle = 1
# the side at x = 0
left = 1
# the side at x = length
right = 1
# the top and the bottom of both layers
sides = 1

# the material that fills each group, keyed by the group
[assign]

[assign.low]
# the material, by name: the project's, else your global library's; `GLOBAL/<name>` for the library's
material = "dielectric_1"
# the dataset to use, by name, for each property that has several
# datasets = { relative_permittivity = "demo_value" }

[assign.high]
# the material, by name: the project's, else your global library's; `GLOBAL/<name>` for the library's
material = "dielectric_2"
# the dataset to use, by name, for each property that has several
# datasets = { relative_permittivity = "demo_value" }
```

- `[frame]`: the geometry's space — its `dimension`, 2 (drawn in the x-y
  plane) or 3, and its length `unit`. Its origin is where the script's
  coordinates are zero; every point another file gives is measured from it.
  For a 2-D drawing that a physics treats as a body of revolution,
  `[frame.symmetry]` names the axis.
- `[inputs.files]` lists files beside the script that it reads, each with
  its **SHA-256**: a 64-character fingerprint computed from the file's
  bytes, which changes if any byte of the file changes, so a file changed
  under its component is noticed.
- `[outputs]`: left out, as here, unless your script meshes too — a mesh
  no mesh recipe can state, such as a structured block or an extruded
  layer. `[outputs.mesh]` then gives the mesh's geometry `order`, 1 or 2 as
  a recipe's; the script is handed a third file name, `mesh.msh`, writes
  its mesh there as MSH 2.2 text (setting `Mesh.MshFileVersion` to 2.2 and
  `Mesh.Binary` to 0 first), and every group it promises must be a named
  group of that mesh. Each engine then starts from that mesh, taking it on
  unchanged and checking it as any mesh is; NGSolve reads it at order 1
  alone (Curved surfaces, below).
- `[groups]`: every group the script promises, with its dimension — the
  frame's for a body, one less for a face, 1 for an edge in 3-D, 0 for a
  point. Every other part names only these.
- `[assign]`: the material that fills each group that has one. A material is
  looked for in the project's own `materials/` first, then in your material
  library; `GLOBAL/vacuum` names the library's explicitly (chapter 6).

The script is yours: a full Python program, written as you like. It reads
the project's definitions through `defs`, `import project.definitions as
defs` — each length as `defs.frame.<name>`, a plain number in the frame's
unit, and an angle or a number as `defs.<name>`, an angle in degrees — and
femkit names the file it writes. femkit finds what the script reads in its
code, so you list nothing: a read of a definition the project lacks, or of
a length in metres as `defs.<name>`, is an error `project check` says at its
line. The script draws the shapes and names the groups, and — unless
component.toml lists a mesh among its outputs — does not mesh:

<details>
<summary>The slab's <code>geometry.py</code></summary>

```console
$ cat ~/femkit-projects/layers/components/slab/geometry.py
"""The layered capacitor's slab (manual: 3 · Write each part): a rectangle `length` by `height`
in the x-y plane, its lower-left corner at the frame's origin, cut at x = `interface` into two
layers that share the face between them. It names the groups component.toml promises: the bodies
`low` and `high`, the face `middle` between them, and the outer sides `left` (x = 0), `right`
(x = length) and `sides` (the top and the bottom of both layers).

femkit runs it through its geometry program, which hands it the case's values under `defs` and
OUTPUT, the file to write the geometry to, in the format its extension names. It reads the slab's
lengths each as `defs.frame.<name>`, in the frame's unit (metres here). The script builds the shapes
and names the groups; femkit meshes them next. To run it by hand, run it in its stage's folder, in
its stage's environment, entered as its run script enters it (`bash run.sh --dry-run` there prints
how), with `<project>/.femkit/python`, which `femkit project stubs` writes, on Python's path.
`bash run.sh` stays the one way to run the stage again.
"""

import sys

import gmsh

import project.definitions as defs


def main(output: str) -> None:
    length, height, interface = defs.frame.length, defs.frame.height, defs.frame.interface
    if not 0 < interface < length or not height > 0:
        sys.exit(f"the interface must lie inside the slab, 0 < {interface} < {length}, "
                 f"and its height must be positive, not {height}")

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 1)   # Gmsh's messages into the run's log
        gmsh.model.add("layered_capacitor")
        low = gmsh.model.occ.addRectangle(0, 0, 0, interface, height)
        high = gmsh.model.occ.addRectangle(interface, 0, 0, length - interface, height)

        # Fragmenting makes the two layers share one face between them, so the mesh is
        # conforming across it; its map says which surface each rectangle became.
        _, pieces = gmsh.model.occ.fragment([(2, low)], [(2, high)])
        gmsh.model.occ.synchronize()
        low_surfaces = [tag for _, tag in pieces[0]]
        high_surfaces = [tag for _, tag in pieces[1]]

        low_edges = edges(low_surfaces)
        high_edges = edges(high_surfaces)
        middle = low_edges & high_edges              # the face both layers touch
        outer = (low_edges | high_edges) - middle

        # Each outer side is told apart by where its middle lies.
        near = length / 1000
        left, right, sides = [], [], []
        for curve in sorted(outer):
            x, _, _ = gmsh.model.occ.getCenterOfMass(1, curve)
            if abs(x) < near:
                left.append(curve)
            elif abs(x - length) < near:
                right.append(curve)
            else:
                sides.append(curve)

        name(2, low_surfaces, "low")
        name(2, high_surfaces, "high")
        name(1, list(middle), "middle")
        name(1, left, "left")
        name(1, right, "right")
        name(1, sides, "sides")

        gmsh.write(output)
    finally:
        gmsh.finalize()


def edges(surfaces: list[int]) -> set[int]:
    """The curves that bound the given surfaces."""
    return {tag for _, tag in gmsh.model.getBoundary([(2, s) for s in surfaces], combined=False, oriented=False)}


def name(dimension: int, tags: list[int], group: str) -> None:
    """One named group — in Gmsh's terms, a physical group with its name."""
    tag = gmsh.model.addPhysicalGroup(dimension, sorted(tags))
    gmsh.model.setPhysicalName(dimension, tag, group)


if __name__ == "__main__":
    main(sys.argv[1])
```

</details>

femkit runs the script for each case of a study, and meshes what it draws,
in the stages `study prep` writes: the geometry job draws it, and each case's job meshes it (chapter 7).
Its stage is handed the values the script reads, and nothing else, so a
change to another definition redoes nothing. Running the script yourself
with femkit's module is not ready yet.

`geometry.xao` is the file femkit names for the script to write: the exact
shapes — a straight side stays a line, a circle stays a circle — and their
named groups, in OpenCASCADE's format, the geometry kernel Gmsh draws with.
femkit's meshing reads it back, so the mesh follows the true shapes.

A material fills any group the component promises. Assigning one to a
group the component does not promise:

<!-- edit ~/femkit-projects/layers/components/slab/component.toml -->
```diff
-[assign.high]
+[assign.top]
```

```console
$ femkit project check --project layers
[project check] `layers`: 1 error; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 needs attention  errors
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date       complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    up to date       complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date       complete
  x `top` is no group the component promises
      components/slab/component.toml, line 61: assign.top
      one of: `"low"`, `"left"`, `"right"`, `"high"`, `"middle"` or `"sides"`
```

`one of:` lists the groups the component promises. femkit does not judge
whether a group suits its material. femkit may have no way to write it for
an engine, though: for Elmer, femkit writes a material on a body alone, so
with Elmer `study prep` stops on a material given to a face or a point, and
names it. `high` is now left without a material, and `project check` says
nothing of it: it reads your files alone, and only the built geometry says
which groups fill a piece, so a body group whose every piece other groups
fill needs no material of its own. A piece of a body the physics reads a
property in that takes a material from no group is stopped by the solve's
groups check, before the engine runs, `unassigned`, naming the body and the
property (chapter 7). A body the physics holds at a potential (below)
reads no property, so it needs none. Put it back:

<!-- edit ~/femkit-projects/layers/components/slab/component.toml -->
```diff
-[assign.top]
+[assign.high]
```

Every key a component may hold — its frame, what its script writes, its
own mesh, and each group's material — is listed with its help
in the [parts' format page](../formats/parts.md).

## The physics — `physics/<name>.toml`

A physics states the equation to solve — its **formulation** — and the
condition on each boundary, on groups only, so it serves every component that
promises them:

```console
$ cat ~/femkit-projects/layers/physics/electrostatics.toml
# One physics (manual: 3 · Write each part): the electrostatic potential, stated on groups, never
# on a component. The face between the two layers is a named group, so it has its own condition:
# `interface`, the potential and the normal displacement continuous across it. Each kind stands where
# its formulation says: a potential on a face, or on a body it holds whole; the other conditions on a
# face; a charge density in a body.

# the version of this file's format: one of `1`
schema = 1

# your note about it, shown on its card on the page
# note = ""

# which equations it states: one of `electrostatics`
formulation = "electrostatics"

# what each dimension of a component means for it, keyed by the dimension
[meaning]
# for electrostatics in 2-D: `per unit depth`, or `axisymmetric` about the axis the component's `[frame.symmetry]` names; in 3-D: `full`
2 = "per unit depth"

# the condition on each group that has one, keyed by its group
[conditions]

[conditions.left]
# which condition holds on the group: one of `potential`, `insulating`, `surface_charge`, `normal_flux` or `interface`
kind = "potential"
# the potential the face or the body is held at, in V
value = {value = 0, unit = "V"}

[conditions.right]
# which condition holds on the group: one of `potential`, `insulating`, `surface_charge`, `normal_flux` or `interface`
kind = "potential"
# the potential the face or the body is held at, in V
value = "bias"

[conditions.sides]
# which condition holds on the group: one of `potential`, `insulating`, `surface_charge`, `normal_flux` or `interface`
kind = "insulating"

[conditions.middle]
# which condition holds on the group: one of `potential`, `insulating`, `surface_charge`, `normal_flux` or `interface`
kind = "interface"

# each source, by name: its kind, its group and its parameters
# [sources]
# [sources.charge]
# which source it is: one of `charge_density`
# kind = "charge_density"
# the group it acts in or on, by name
# on = "low"
# rho, the free charge per unit volume, in C/m^3
# value = {value = 1e-12, unit = "C/m^3"}
```

- `formulation`: today `electrostatics`, the electrostatic potential
  ([its equations](../science/electrostatics.md)).
- `[meaning]`: what a 2-D drawing stands for — `per unit depth`, a slice of
  a long object, or `axisymmetric`, a body of revolution; a 3-D one is
  `full`.
- `[conditions]`: one condition on each group that has one: `potential`
  (held at a `value`), `insulating`, `surface_charge`, `normal_flux`; and
  `interface`, on a face between two bodies, which states that the
  potential and the normal displacement are continuous across it. Each
  kind stands where its equation gives it a meaning
  ([its equations](../science/electrostatics.md), § 3.2): `potential` on a
  face or on a body, the others on a face. A kind on a group of another
  level — `insulating` on a body, a `potential` on a point — is an error
  at the condition, `wrong-level` (below). No kind stands on an edge or a
  point, so you meet a condition there at `project check`, before any
  engine is chosen.
- **A body held at a potential.** `potential` on a body holds it whole, its
  surface too: a conductor drawn as a body, such as an imported part, or
  the metal of a drawing an optical study shares. The physics reads no
  property there, so the body's material may lack the permittivity, hold
  only optical data, or be missing: nothing is said of it, and each engine
  is given a placeholder its map states, marked unspecified in the solve's
  input, which changes no answer.
- `[sources]`: a free charge density in a body, when there is one; on a
  face it is `wrong-level`, since a face holds no volume (a charge on a face
  is `surface_charge`). Elmer takes it as its body's `Charge Density`, and
  NGSolve as its body's `source`.

A condition on a group the component does not promise:

<!-- edit ~/femkit-projects/layers/physics/electrostatics.toml -->
```diff
-[conditions.sides]
+[conditions.top]
```

```console
$ femkit project check --project layers
[project check] `layers`: 1 error; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 up to date       complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    needs attention  errors
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    up to date       complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date       complete
  x the study `potential_distribution` pairs this physics with the component `slab`, which promises no group `top`
      physics/electrostatics.toml, line 36: conditions.top
      one of: `"low"`, `"left"`, `"right"`, `"high"`, `"middle"` or `"sides"`
```

The physics names groups only, so the finding names the study that pairs it
with a component, and `one of:` the groups that component promises. Put it
back:

<!-- edit ~/femkit-projects/layers/physics/electrostatics.toml -->
```diff
-[conditions.top]
+[conditions.sides]
```

A condition on a group of a level its kind does not stand on —
`interface`, which states that two bodies meet across a face, put on the
body `high`:

<!-- edit ~/femkit-projects/layers/physics/electrostatics.toml -->
```diff
-[conditions.middle]
+[conditions.high]
```

```console
$ femkit project check --project layers
[project check] `layers`: 1 error; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 up to date       complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    needs attention  errors
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    up to date       complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date       complete
  x the study `potential_distribution` pairs this physics with the component `slab`: `interface` stands on a face; `high` is a body
      physics/electrostatics.toml, line 40: conditions.high
      one of: `"right"`, `"sides"`, `"middle"` or `"left"`
```

The finding names each study that pairs the physics with a component where
the group is of that level, where the kind stands and what the group is,
and `one of:` the groups that component promises where the kind stands. Put
it back:

<!-- edit ~/femkit-projects/layers/physics/electrostatics.toml -->
```diff
-[conditions.high]
+[conditions.middle]
```

Every key a physics may hold — each condition's and each source's among
them — is listed with its help in the
[parts' format page](../formats/parts.md).

## A mesh recipe — `mesh/<name>.toml`

A mesh recipe says what mesh you want — how fine, over the whole geometry
and near named groups, and how closely it follows curved surfaces — and
names no mesher: the engine you choose meshes it its own way, as its route
says (chapter 7). A table of one mesher's own options, `[gmsh]` or
`[netgen]` (below), applies only where that mesher meshes it:

```console
$ cat ~/femkit-projects/square/mesh/uniform.toml
# One mesh recipe (manual: 3 · Write each part): one size over the whole square. It names no
# group, so it works with any component; the study's axis varies its `size`, as
# `mesh:uniform:size`.

# the version of this file's format: one of `3`
schema = 3

# your note about it, shown on its card on the page
# note = ""


# the largest element size anywhere: a length above 0
size = {value = 0.1, unit = "m"}

# the geometry order: 2 bends elements to follow a curved surface: one of `1` or `2`
order = 1

# how fast the size grows away from a group of `sizes`, per unit of distance: above 0; needed with `sizes`
# growth = 0.5

# a finer size on and near named groups, keyed by the group: each a length above 0
# [sizes]
# left = {value = 0.02, unit = "m"}
```

- `size`: the largest element anywhere.
- `order`: 1 for straight-sided elements, 2 for elements bent to follow a
  curved surface.
- `[sizes]` with `growth`: a finer size on and near named groups, and how
  fast the size grows away from them.
- `[gmsh]`, `[netgen]`: any option of that mesher's own, by the mesher's
  own name, handed to it as you write it, after femkit's own settings, so
  yours win. Each mesher reads its own table alone: Gmsh in Elmer's route,
  Netgen in NGSolve's. A name the mesher has not stops the mesh stage, in
  the mesher's own words.

```toml
[gmsh]
"Mesh.Algorithm" = 6        # Gmsh's own option, by Gmsh's own name

[netgen]
curvaturesafety = 2.0       # Netgen's own, by Netgen's
```

The mesher answers for the shape of its elements. femkit checks only that
every group the component promises is in the mesh, by name; the engine
refuses a mesh it cannot use, in its own words.

### Curved surfaces, and what `order` does in each solver

A mesh cuts a shape into small triangles (in 2-D) or tetrahedra (in 3-D).
With `order = 1` every element has straight sides, so a circle becomes a
polygon; with `order = 2` each side gets a middle point placed on the true
surface, and the element bends to follow it:

```text
   order = 1                     order = 2
   ________                      ___..___
  /        \  straight sides    /        \  sides bent onto
 /          \ cut the curve    (          ) the true curve
```

How much that matters, measured on a disk of radius 1 meshed with elements of
size 0.2: its area is off by 0.6 % at order 1, and by 0.0003 % at order 2.
When your result depends on a curved surface — the field at a rounded metal
tip, say — ask for `order = 2`.

Each engine's route says how it makes a curved mesh:

- **Elmer** meshes your geometry with Gmsh, at the recipe's order, curved
  at order 2, and ElmerGrid turns that mesh into Elmer's own, keeping its
  curved elements. A component whose script writes its own mesh (above)
  takes it on unchanged instead, then ElmerGrid's conversion, which keeps
  its order: written at order 2, it is solved curved.
- **NGSolve** meshes your geometry with its own mesher, Netgen, at the
  recipe's `size`, each size of `sizes` set as Netgen's own size on that
  group and growing away from it by `growth`. NGSolve reads that mesh with
  your geometry's shapes and bends it to your recipe's `order` (the
  reasons: [ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)).
  It takes every value in your drawn unit: where you draw in mm, a
  permittivity in F/mm. A mesh your script writes (above) is read as it
  is, by Netgen's reader of Gmsh's meshes, which reads a mesh of order 1
  alone: it misreads one written at order 2, reading a square drawn in
  2-D as a 3-D mesh with no body. For NGSolve, write your mesh at order 1.

A piece may lie in two of your groups: an edge in both `sides` and
`bottom_a`. Each statement holds on it as written: two charges on it add,
and two values that fix the potential there, or two materials' values,
must agree, or the solve's groups check stops the run. An engine's mesh
gives each element one name, so not every route keeps such a piece in both
groups; one that does not stops at its conversion's check, naming both
groups, and chapter 7 says which routes keep it.

The engine's route meshes with it (chapter 7); the recipe is checked first. A
misspelled key:

<!-- edit ~/femkit-projects/square/mesh/uniform.toml -->
```diff
 # the largest element size anywhere: a length above 0
-size = {value = 0.1, unit = "m"}
+szie = {value = 0.1, unit = "m"}
```

```console
$ femkit project check --project square
[project check] `square`: 1 error; the first is the next step
  section      part                            file                                             shows            state        engines that can solve it
  Definitions  project                         project.toml                                     up to date       complete
  Definitions  material:vacuum                 materials/vacuum/material.toml                   up to date       complete
  Component    component:square                components/square/component.toml                 up to date       complete
  Physics      physics:electrostatics          physics/electrostatics.toml                      up to date       complete
  Mesh         mesh:uniform                    mesh/uniform.toml                                needs attention  unloadable
  Study        study:potential_distribution    studies/potential_distribution.toml              needs attention  uses_errors  elmer, ngsolve
  Results      observables:midpoint_potential  observables/midpoint_potential/observables.toml  up to date       complete
  x `szie` is no key here; did you mean `size`?
      mesh/uniform.toml, line 13: szie
      one of: `size`, `sizes`, `note` or `growth`
```

A key femkit does not know makes the file unreadable — its state is
`unloadable` — so `one of:` lists the keys the file may hold and does not
hold yet; what the study pairs with the recipe is checked once the file
reads. A table of plain values under a name no mesher has, `[gmhs]`,
does read, and the check says it names no mesher that takes its own
options. Put it back:

<!-- edit ~/femkit-projects/square/mesh/uniform.toml -->
```diff
 # the largest element size anywhere: a length above 0
-szie = {value = 0.1, unit = "m"}
+size = {value = 0.1, unit = "m"}
```

Its keys: the `Recipe` table of the
[parts' format page](../formats/parts.md).

## A study — `studies/<name>.toml`

A study puts the parts together: it pairs one component with the physics
of each step and a mesh recipe, and says how the equations are solved and
what varies. It names no solver — the **engine**: you choose the one that
solves it when you prep it (below):

```console
$ cat ~/femkit-projects/square/studies/potential_distribution.toml
# The potential across the square (manual: 3 · Write each part): the square, its physics and a
# mesh recipe, and everything else its solve needs. It names no engine: you choose one when you
# prep it, `femkit study prep potential_distribution --engine elmer`. Its one axis refines the
# mesh, so `study prep` writes one case per size, each run by a job of its own once the geometry
# job has run. Each stage asks for one core, a short wall time and little memory, enough for these
# small 2-D meshes.

# the version of this file's format: one of `3`
schema = 3

# your note about it, shown on its card on the page
# note = ""

# the component it solves, by name
component = "square"

# the mesh recipe it uses, by name; each engine meshes it its own way
mesh = "uniform"

# the units to show values in, the first of each dimension; others in SI units, angles in degrees
display = ["m", "V", "V/m"]

# its steps, by name: each solves a physics as a kind of calculation; one step per study for now
[steps]

[steps.potential]
# the physics it solves, by name
physics = "electrostatics"
# the kind of calculation, one its physics supports: one of `stationary`
kind = "stationary"
# what it takes from an earlier step, each as `step.quantity`; not built yet, as a study solves one step
# takes_from = { heat_source = "optics.absorbed_power_density" }

# how the equations are discretized and solved, whatever the engine
[numerics]

# the finite element
[numerics.element]
# the element family: one of `lagrange` or `nedelec`
family = "lagrange"
# its polynomial degree, 1 or more
degree = 1

# the linear solver
[numerics.solver]
# how the linear system is solved, exactly or to a tolerance: one of `direct` or `iterative`
kind = "direct"
# the relative tolerance an iterative solver stops at: a plain number; required with `iterative`
# tolerance = 1e-10

# what varies, each axis by what it varies; one the geometry or mesh takes makes cases, others loop in each case
[axes]

# the recipe's size, halved twice
[axes."mesh:uniform:size"]
# its values, in order: numbers in its `unit`, or, for a material's dataset, dataset names; else set `function`
values = [0.1, 0.05, 0.025]
# the unit of its values, where what it varies has one
unit = "m"
# else the function in `definitions.py` that returns its values, a list of plain numbers in SI; it takes no `unit`
# function = "sizes"

# groups of axes that step together, by name: the n-th case takes each one's n-th value
# [together]

# [together.samples]
# the axes that step together: two or more, with as many values each
# axes = ["project:definitions.side", "project:definitions.bias"]

# what the solve needs, whatever the engine: what each solve asks
[solve]

# what each solve and its read ask, for one set of the case's loop
[solve.resources]
# MPI ranks
ranks = 1
# threads per rank
threads = 1
# GPUs per node; 0 for none
gpus = 0
# the time one stage needs for one set, `[D-]HH:MM:SS`; its job asks the sum
wall = "00:10:00"
# memory per node, a whole number with `K`, `M`, `G`, `T` or `P`; used on a machine with a scheduler
memory = "2G"
# the queue, on a machine with a scheduler
# partition = "batch"
# the quality of service, where the machine has one
# qos = "normal"

# the geometry, mesh and conversion stages: what each asks
[meshing]

# what each geometry, mesh and conversion asks
[meshing.resources]
# MPI ranks
ranks = 1
# threads per rank
threads = 1
# GPUs per node; 0 for none
gpus = 0
# the time one stage needs for one set, `[D-]HH:MM:SS`; its job asks the sum
wall = "00:05:00"
# memory per node, a whole number with `K`, `M`, `G`, `T` or `P`; used on a machine with a scheduler
memory = "1G"
# the queue, on a machine with a scheduler
# partition = "batch"
# the quality of service, where the machine has one
# qos = "normal"

# the observe and translate stages: what each asks; needed where an observables part reads the study
[observe]

# what each observe and translate stage asks, for one set of the case's loop
[observe.resources]
# MPI ranks
ranks = 1
# threads per rank
threads = 1
# GPUs per node; 0 for none
gpus = 0
# the time one stage needs for one set, `[D-]HH:MM:SS`; its job asks the sum
wall = "00:05:00"
# memory per node, a whole number with `K`, `M`, `G`, `T` or `P`; used on a machine with a scheduler
memory = "1G"
# the queue, on a machine with a scheduler
# partition = "batch"
# the quality of service, where the machine has one
# qos = "normal"
```

- `component`, `mesh`: the parts it pairs, by name. The recipe says what
  mesh is wanted, naming no mesher; the engine you choose meshes it its
  own way, and must be able to make it (below).
- `display`: the units values are shown in.
- `[steps]`: each step solves one physics as one kind of calculation —
  today `stationary`, a field that does not change in time. A study holds
  one step for now: several steps in one study, and what a step takes from
  one before it, `takes_from`, are not built yet, and a second step is an
  error. A physics is never named `kind`, `physics`, `takes_from` or
  `numerics`, the names of a step's own entries: such a name is an error,
  `reserved-name`, at the step's `physics`.
- `[numerics]`: the finite element — its family and polynomial degree — and
  the linear solver, the same whatever the engine. The family builds the
  space the physics solves in: `lagrange` builds the potential's H¹, and
  `nedelec`, which builds H(curl), is an error in electrostatics,
  `wrong-element`, at `numerics.element.family`.
- `[axes]`: what varies, each axis named by what it varies — its
  **address**, in the file's comments: the kind of file, its name, and the
  key, `mesh:uniform:size` being `size` in the mesh recipe `uniform`, and
  `project:definitions.bias` the definition `bias` of the project file. Each
  axis has its values, and their unit where what it varies has one. An axis
  that changes what your geometry script or your mesh recipe is handed makes
  cases, each with its own geometry or mesh; every other axis is each case's
  loop, its sets solved in turn inside the case's one solve (chapter 5).
- `[together]`: groups of axes that step together instead of crossing, the
  n-th case taking each one's n-th value (chapter 5).
- `[solve]`: what belongs to the solve, whatever engine solves it:
  `resources`, the MPI ranks, threads, GPUs, time and memory that each solve
  and the engine's read of it ask, for one set of its case's loop — a solve
  counts its time once for each set. A GPU asked for there runs each
  case's job in the engine's GPU environment, such as `ngsolve-cuda`: the
  engine's own stages run there with its solve — Netgen's meshing for
  NGSolve, and the conversion of a Gmsh mesh for either engine — so a GPU
  machine needs only that one of the engine's two. Its geometry, Gmsh's
  meshing, the read, the translate and the observe stages run where they
  always do. In Elmer, the solve's own run cuts the mesh for its `ranks`,
  so a changed `ranks` makes no stage anew.
- `[meshing]`: `resources` alone, what each geometry, mesh and conversion
  stage asks, each one process — so it asks for one core and far less time
  than a solve.
- `[observe]`: `resources` alone, what each observe stage asks — each
  observables part's functions, run on each solve, one process each — and
  each translate stage, which runs a translator of yours. A study an
  observables part reads must state it: one that does not is an error, at
  the study, naming the part.
- `[elmer.<section>]`, `[ngsolve.<call>]`: any option of that engine's
  own, by the engine's own name, handed to that engine alone as you write
  it, after femkit's own lines, so yours win. For Elmer the table names a
  section of its input — `solver`, `simulation`, or a group's
  `boundary_condition.<group>` — and each entry is written there as
  `Keyword = value`, in place of femkit's line of the same keyword; a
  text goes as you write it, so `"Linear System Solver" = "Iterative"`
  writes `Linear System Solver = Iterative`, and a text Elmer wants in
  quotes carries them inside, `'"..."'`. For
  NGSolve it names the call of femkit's library the entry goes to —
  `space`, `bilinearform`, `linearform` or `inverse` — as a keyword of
  that call. A place the engine has not is an error at its key, naming the
  places it has; a name the engine has not, the engine refuses in its own
  words. Changing one engine's table leaves the other engine's solves as
  they are.

```toml
[elmer.solver]
"Linear System Max Iterations" = 500

[ngsolve.inverse]
inverse = "umfpack"
```

Each table is what one stage of its kinds asks. A job asks what its stages
ask together: the largest counts any of them asks, and the sum of their
times, since they run one after another (chapter 7).

A kind of calculation the physics does not have:

<!-- edit ~/femkit-projects/square/studies/potential_distribution.toml -->
```diff
 # the kind of calculation, one its physics supports: one of `stationary`
-kind = "stationary"
+kind = "static"
```

```console
$ femkit project check --project square
[project check] `square`: 1 error; the first is the next step
  section      part                            file                                             shows            state     engines that can solve it
  Definitions  project                         project.toml                                     up to date       complete
  Definitions  material:vacuum                 materials/vacuum/material.toml                   up to date       complete
  Component    component:square                components/square/component.toml                 up to date       complete
  Physics      physics:electrostatics          physics/electrostatics.toml                      up to date       complete
  Mesh         mesh:uniform                    mesh/uniform.toml                                up to date       complete
  Study        study:potential_distribution    studies/potential_distribution.toml              needs attention  errors    elmer, ngsolve
  Results      observables:midpoint_potential  observables/midpoint_potential/observables.toml  up to date       complete
  x `electrostatics` does not support the `static` kind of calculation
      studies/potential_distribution.toml, line 30: steps.potential.kind
      one of: `"stationary"`
```

<!-- edit ~/femkit-projects/square/studies/potential_distribution.toml -->
```diff
 # the kind of calculation, one its physics supports: one of `stationary`
-kind = "static"
+kind = "stationary"
```

### The engine — chosen when you prep it

The engine is no part of the study: it is the solver you choose when you
prep the study, `femkit study prep potential_distribution --engine elmer`
(chapter 5), and you may choose another at any time. The geometry is built
once, for every engine; what comes after it is the engine's own, as its
**route** says (chapter 7). Elmer's meshes the geometry with Gmsh, turns that
mesh into its own with ElmerGrid, solves, and reads its solution into the
standard form every engine gives, from which your observables are
computed. NGSolve's meshes the same geometry with Netgen, solves, and reads
its solution into the same form. Each engine's stages are kept apart, so
solving in a second engine never touches the first one's.

`project check` shows, for each study, the engines that can solve it: those
whose route makes the mesh the study's recipe asks for, at each geometry
order its cases have:

```console
$ femkit project check --project square
[project check] `square`: every part loads and checks
  section      part                            file                                             shows       state     engines that can solve it
  Definitions  project                         project.toml                                     up to date  complete
  Definitions  material:vacuum                 materials/vacuum/material.toml                   up to date  complete
  Component    component:square                components/square/component.toml                 up to date  complete
  Physics      physics:electrostatics          physics/electrostatics.toml                      up to date  complete
  Mesh         mesh:uniform                    mesh/uniform.toml                                up to date  complete
  Study        study:potential_distribution    studies/potential_distribution.toml              up to date  complete  elmer, ngsolve
  Results      observables:midpoint_potential  observables/midpoint_potential/observables.toml  up to date  complete
next -- prep a study:
    femkit study prep --project square potential_distribution --engine ENGINE   # Prepare
```

A study names no engine: you choose the engine when you prep the study
(chapter 5). A study file that names one does not load:

<!-- edit ~/femkit-projects/square/studies/potential_distribution.toml -->
```diff
 # the component it solves, by name
 component = "square"
+engine = "elmer"
```

```console
$ femkit project check --project square
[project check] `square`: 1 error; the first is the next step
  section      part                            file                                             shows            state       engines that can solve it
  Definitions  project                         project.toml                                     up to date       complete
  Definitions  material:vacuum                 materials/vacuum/material.toml                   up to date       complete
  Component    component:square                components/square/component.toml                 up to date       complete
  Physics      physics:electrostatics          physics/electrostatics.toml                      up to date       complete
  Mesh         mesh:uniform                    mesh/uniform.toml                                up to date       complete
  Study        study:potential_distribution    studies/potential_distribution.toml              needs attention  unloadable
  Results      observables:midpoint_potential  observables/midpoint_potential/observables.toml  up to date       complete
  x `engine` is no key here
      studies/potential_distribution.toml, line 16: engine
      one of: `together` or `note`
```

<!-- edit ~/femkit-projects/square/studies/potential_distribution.toml -->
```diff
 # the component it solves, by name
 component = "square"
-engine = "elmer"
```

Chapter 5 is about studies, their axes, and the calculations they make. Every
key a study may hold — its steps, numerics, axes, the axes that step
together, the resources of its solve, its meshing and its observables, and
each engine's own options — is listed with its help in the [parts' format
page](../formats/parts.md).

## Translators your project brings — `translators/<name>/`

Your observables — the values your `observe.py` computes from each solved
case (Observables, below) — read the solve's results in a **standard
form**: one file, the same whatever engine solved the case. Every engine's
read gives the first, `form/nodes`, the solution at the mesh's nodes. Where
your observables need the solution in another form, such as the potential
along a line or on a grid, a **translator** of yours makes it. A translator
takes one or more standard forms and gives another, which your observables
then read as they read `form/nodes`. Every chain of translators starts at
`form/nodes`, so it is the same in every engine, and one translator serves
them all. femkit ships no translator of its own yet: each is your project's.

```mermaid
flowchart LR
    R["each engine's read"] -->|"form/nodes"| T["translators/along_line/<br/>translator.toml + translate.py"]
    T -->|"form/along_line"| O["observables/layer_fields/<br/>observables.toml + observe.py"]
    R -->|"form/nodes"| P["observables/layer_potentials/<br/>and layer_energies/"]
```

A translator is a folder of two files: `translator.toml`, which names the
forms it takes and declares the one it gives, and `translate.py`, its
function. This one, `along_line`, gives the potential at 100 points along
the slab, halfway up, from its left side to its right:

<!-- write ~/femkit-projects/layers/translators/along_line/translator.toml -->
```toml
schema = 1
takes = ["form/nodes"]

[gives."form/along_line"]
file = "along_line.nc"
format = "the potential at 100 points along the slab, halfway up, from x = 0 to x = length"
says = "the potential along a line"

[gives."form/along_line".form]
over = "point"
coordinates = { s = "m" }
variables = { potential = "V" }
```

- `takes`: the standard forms its function reads, each by its **type**:
  `form/nodes`, or the type of a form another translator of yours gives.
- `[gives."form/<name>"]`: the one form it gives, by its type, `form/`
  then a name of yours: here `form/along_line`. Your observables, and your
  other translators, take it by that type. It holds:
  - `file`: the name of the file the translator's stage writes;
  - `format`: what the file holds, in your words;
  - `says`: what the page says of a wire carrying the form;
  - `form`: what femkit holds the file to. `over` is the dimension its
    values lie along, here `point`. `coordinates` names each coordinate
    along it, with its unit: here `s`, the distance along the line, in
    metres. `variables` names each value, with its unit: here `potential`,
    in volts. Each unit is the SI unit the file holds its values in. A form
    whose values lie in groups, as `form/nodes`' do, also names `groups`,
    the coordinate of the groups' names, and `membership`, the value that
    says whether each one lies in each group: both, or neither.

<!-- write ~/femkit-projects/layers/translators/along_line/translate.py -->
```python
import numpy
import xarray
from scipy.interpolate import griddata

import project.definitions as defs


def translate(source):
    """The potential at 100 points along the slab, halfway up, from its left side to its right."""
    s = numpy.linspace(0, defs.length, 100)                        # in metres, along the line
    with xarray.open_dataset(source.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        potential = numpy.where(s < defs.interface,
                                along(nodes, defs.groups.low.name, s),
                                along(nodes, defs.groups.high.name, s))
    return xarray.Dataset({"potential": ("point", potential, {"units": "V"})},
                          coords={"s": ("point", s, {"units": "m"})})


def along(nodes, group, s):
    """The potential at each point of the line, by linear interpolation over the nodes of one layer,
    `group`, alone: the triangles between every node could cross the interface, where the field
    changes."""
    inside = nodes["in_group"].sel(group=group).values.astype(bool)
    points = numpy.column_stack([nodes["x"].values[inside], nodes["y"].values[inside]])
    line = numpy.column_stack([s, numpy.full_like(s, defs.height / 2)])
    return griddata(points, nodes["potential"].values[inside], line, method="linear")
```

- `translate(source)`: its one function, which femkit calls for each set
  of the case's loop. `source.forms["form/nodes"]` is the file of a form
  its `takes` names, which xarray opens. It returns an xarray Dataset in
  the form it gives, in SI units, each coordinate and value with its
  `units` as `form` states it.
- It reads every other value through `defs`, as `observe.py` does
  (Observables, below), except what the engine was given, `defs.engine`:
  a translator is the same in every engine. This one reads the slab's
  lengths and each layer's own name, so it interpolates over the nodes of
  one layer at a time, never across the interface.
- The file may hold only imports and functions. It may import what
  `observe.py` may: what `toolbox` holds, the packages its project lists
  in `packages`, any module of Python's standard library, and femkit's
  store and its comparison. `project check` reads it without running it.

An observables part takes the form by its type, in `takes.forms`, as the
layered capacitor's parts take `form/nodes`; Observables, below, explains
each of its keys. This one gives the field in the first layer, from the
potential's slope along the line there:

<!-- write ~/femkit-projects/layers/observables/layer_fields/observables.toml -->
```toml
schema = 3
studies = ["potential_distribution"]

# the field in the first layer, from the potential along the line
[observables.field_low]
function = "field_low"
type = "float"
unit = "V/m"

[observables.field_low.takes]
forms = ["form/along_line"]
```

<!-- write ~/femkit-projects/layers/observables/layer_fields/observe.py -->
```python
import xarray


def field_low(case):
    """The field in the first layer, from the potential's slope along the line there."""
    with xarray.open_dataset(case.forms["form/along_line"]) as line:  # what `along_line` gives
        s, potential = line["s"].values, line["potential"].values
    return float(-(potential[1] - potential[0]) / (s[1] - s[0]))     # in V/m, as declared
```

```console
$ femkit project check --project layers
[project check] `layers`: every part loads and checks
  section      part                          file                                           shows       state     engines that can solve it
  Definitions  project                       project.toml                                   up to date  complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date  complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date  complete
  Component    component:slab                components/slab/component.toml                 up to date  complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date  complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date  complete
  Study        study:potential_distribution  studies/potential_distribution.toml            up to date  complete  elmer, ngsolve
  Results      translator:along_line         translators/along_line/translator.toml         up to date  complete
  Results      observables:layer_energies    observables/layer_energies/observables.toml    up to date  complete
  Results      observables:layer_fields      observables/layer_fields/observables.toml      up to date  complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date  complete
next -- prep a study:
    femkit study prep --project layers potential_distribution --engine ENGINE   # Prepare
```

`project check` lists the translator under Results, before the
observables parts that read what it gives.

**Its stage.** For each case, `study prep` writes a **translate stage** for
each translator that the observables reading the study need: here one,
for `layer_fields`. It comes after the case's read, or after the
translator it takes from, and before the observe stage that reads it, in
the case's job (chapter 7). It runs in `toolbox`, with your project's
packages, as `observe.py` does, and asks what the study's `[observe]`
asks (A study, above). femkit holds what `translate` returns to the `form`
its `translator.toml` declares before it writes the file. A Dataset that
lacks a coordinate or a value the form names, holds one in another unit,
or holds a value that is no finite number fails the stage's run, as an
error in your function does. Its reason names the translator, the study
and the case's point — `no axis` here, since the study varies nothing —
and no file is written, for any set of the loop. The observe stage that
reads it then does not run. With `potential`'s `units`
returned as `mV`, `job status` of the translate stage says beside its run:

```text
exit 0; its check did not hold: `translator:along_line`: for `potential_distribution` at `no axis`: `potential` is not over `point` in `V`
```

**A form no chain reaches.** Each form your observables or your
translators take must be given: by every engine's read, `form/nodes`, or
by a translator whose own forms are given in turn. One that is not —
misspelled, say — is an error, `no-such-form`:

<!-- edit ~/femkit-projects/layers/observables/layer_fields/observables.toml -->
```diff
 [observables.field_low.takes]
-forms = ["form/along_line"]
+forms = ["form/along_lien"]
```

```console
$ femkit project check --project layers
[project check] `layers`: 1 error; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 up to date       complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date       complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors  elmer, ngsolve
  Results      translator:along_line         translators/along_line/translator.toml         up to date       complete
  Results      observables:layer_energies    observables/layer_energies/observables.toml    up to date       complete
  Results      observables:layer_fields      observables/layer_fields/observables.toml      needs attention  errors
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date       complete
  x no read and no translator gives `form/along_lien`; did you mean `form/along_line`?
      observables/layer_fields/observables.toml, line 11: observables.field_low.takes.forms
      right: `["form/along_line"]`
```

`right:` gives the key put right. One finding names every form at the key
that no chain reaches. Put it back:

<!-- edit ~/femkit-projects/layers/observables/layer_fields/observables.toml -->
```diff
 [observables.field_low.takes]
-forms = ["form/along_lien"]
+forms = ["form/along_line"]
```

**One translator for each form.** Two translators giving one form would be
two chains to it. A copy of `along_line`, made to try another line before
its form is renamed:

```console
$ cp -r ~/femkit-projects/layers/translators/along_line ~/femkit-projects/layers/translators/along_side
$ femkit project check --project layers
[project check] `layers`: 1 error; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 up to date       complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date       complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors  elmer, ngsolve
  Results      translator:along_line         translators/along_line/translator.toml         up to date       complete
  Results      translator:along_side         translators/along_side/translator.toml         needs attention  errors
  Results      observables:layer_energies    observables/layer_energies/observables.toml    up to date       complete
  Results      observables:layer_fields      observables/layer_fields/observables.toml      up to date       complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date       complete
  x `form/along_line` is given by `translator:along_line` too: one translator gives each form
      translators/along_side/translator.toml, line 4: gives."form/along_line"
```

The later of the two by name has the error, `chain-twice`, at its `gives`.
Give it a form of its own, such as `form/along_side`, or remove it:

```console
$ rm -r ~/femkit-projects/layers/translators/along_side
```

A translator giving a form femkit gives itself, such as `form/nodes`, is an
error at its `gives` too, `reserved-name`: give the form another name.

**An error stops the studies it serves.** While a translator has an error,
`study prep` refuses each study whose observables read what it gives,
directly or through other translators, and writes nothing, as for an
observables part's error; so do `study flow`, `result show` and `result
compare` of that study (chapter 7). `project check` shows the study
`uses_errors`, as above. A translator whose form no observables part
reads, directly or through other translators, stops nothing.

This chapter's project goes on without them:

```console
$ rm -r ~/femkit-projects/layers/translators ~/femkit-projects/layers/observables/layer_fields
```

Its keys: the `TranslatorPart`, `Artifact` and `StandardForm` tables of
the [parts' format page](../formats/parts.md).

## Observables — `observables/<name>/`

An **observables part** says what each solved case gives you: each
**observable** a number — or an array over the case's own dimensions — that
a function of yours computes from the case's solution. It reads studies
after they are solved, naming each, and comes after them; a study names no
observables. It is a folder holding two files, `observables.toml`, which
declares each observable, and `observe.py`, its functions. The layered
capacitor holds two, each reading its one study: `layer_potentials`, the
potential at three points of the slab, and `layer_energies`, the energy
stored in each layer:

```console
$ cat ~/femkit-projects/layers/observables/layer_potentials/observables.toml
# The potential at three points of the slab, halfway up (manual: 3 · Write each part): halfway
# through each layer, and on the interface between them, each computed for each solved case by its
# function in observe.py, from the solve's values at the mesh's nodes, which every engine gives.
# As the template ships, each is the benchmark's reference value at any mesh, to the solver's
# round-off (docs/science/electrostatics.md § 9.1).

# the version of this file's format: one of `3`
schema = 3

# your note about it, shown on its card on the page
# note = ""

# the studies it reads, by name; their components must have the groups its script reads
studies = ["potential_distribution"]

# its observables, by name; each name is used once per study
[observables]

# the potential halfway through the first layer
[observables.potential_low]
# its function in `observe.py`: it takes `case` and returns a number, or an xarray DataArray over `dims`, in SI units
function = "potential_low"
# the number's type: one of `int`, `float` or `complex`
type = "float"
# its unit, such as `nm` or `F/m`; `1` for a plain number, and always for an `int`
unit = "V"
# for an array, each dimension with its coordinate's unit: `{ x = "nm" }`; none for one number
# dims = { x = "m" }

# the solve's results its function reads
[observables.potential_low.takes]
# the solve's results it reads, by type: `form/nodes`, the values at the mesh's nodes, as `case.forms["form/nodes"]`
forms = ["form/nodes"]

# the potential on the interface
[observables.potential_middle]
# its function in `observe.py`: it takes `case` and returns a number, or an xarray DataArray over `dims`, in SI units
function = "potential_middle"
# the number's type: one of `int`, `float` or `complex`
type = "float"
# its unit, such as `nm` or `F/m`; `1` for a plain number, and always for an `int`
unit = "V"
# for an array, each dimension with its coordinate's unit: `{ x = "nm" }`; none for one number
# dims = { x = "m" }

# the solve's results its function reads
[observables.potential_middle.takes]
# the solve's results it reads, by type: `form/nodes`, the values at the mesh's nodes, as `case.forms["form/nodes"]`
forms = ["form/nodes"]

# the potential halfway through the second layer
[observables.potential_high]
# its function in `observe.py`: it takes `case` and returns a number, or an xarray DataArray over `dims`, in SI units
function = "potential_high"
# the number's type: one of `int`, `float` or `complex`
type = "float"
# its unit, such as `nm` or `F/m`; `1` for a plain number, and always for an `int`
unit = "V"
# for an array, each dimension with its coordinate's unit: `{ x = "nm" }`; none for one number
# dims = { x = "m" }

# the solve's results its function reads
[observables.potential_high.takes]
# the solve's results it reads, by type: `form/nodes`, the values at the mesh's nodes, as `case.forms["form/nodes"]`
forms = ["form/nodes"]
```

```console
$ cat ~/femkit-projects/layers/observables/layer_energies/observables.toml
# The field's energy in each layer of the slab, per metre of depth (manual: 3 · Write each part),
# each computed for each solved case by its function in observe.py, from the solve's values at the
# mesh's nodes, which every engine gives. As the template ships, each is the benchmark's reference
# value at any mesh, to the solver's round-off (docs/science/electrostatics.md § 9.1).

# the version of this file's format: one of `3`
schema = 3

# your note about it, shown on its card on the page
# note = ""

# the studies it reads, by name; their components must have the groups its script reads
studies = ["potential_distribution"]

# its observables, by name; each name is used once per study
[observables]

# the field's energy in the first layer, per metre of depth
[observables.energy_low]
# its function in `observe.py`: it takes `case` and returns a number, or an xarray DataArray over `dims`, in SI units
function = "energy_low"
# the number's type: one of `int`, `float` or `complex`
type = "float"
# its unit, such as `nm` or `F/m`; `1` for a plain number, and always for an `int`
unit = "J/m"
# for an array, each dimension with its coordinate's unit: `{ x = "nm" }`; none for one number
# dims = { x = "m" }

# the solve's results its function reads
[observables.energy_low.takes]
# the solve's results it reads, by type: `form/nodes`, the values at the mesh's nodes, as `case.forms["form/nodes"]`
forms = ["form/nodes"]

# the field's energy in the second layer, per metre of depth
[observables.energy_high]
# its function in `observe.py`: it takes `case` and returns a number, or an xarray DataArray over `dims`, in SI units
function = "energy_high"
# the number's type: one of `int`, `float` or `complex`
type = "float"
# its unit, such as `nm` or `F/m`; `1` for a plain number, and always for an `int`
unit = "J/m"
# for an array, each dimension with its coordinate's unit: `{ x = "nm" }`; none for one number
# dims = { x = "m" }

# the solve's results its function reads
[observables.energy_high.takes]
# the solve's results it reads, by type: `form/nodes`, the values at the mesh's nodes, as `case.forms["form/nodes"]`
forms = ["form/nodes"]
```

- `studies`: the studies it reads, by name — any whose components promise
  the groups it takes: here the study `potential_distribution`. It reads
  each solve of their cases, whatever engine solved it.
- `[observables.<name>]`: each observable, its name unique among the parts
  reading one study:
  - `function`: its function in `observe.py`;
  - `type` and `unit`: what it gives, as a definition's (above) — the
    number's type and the unit its value is in;
  - `dims`: for an array, each of its dimensions with the unit of its
    coordinate — `dims = { x = "m" }`, a profile along a line;
  - `[observables.<name>.takes]`: `forms`, the forms of the solve's
    output its function reads, `form/nodes` — the solution at the mesh's
    nodes, the same whatever engine solved it — or one a translator of
    yours gives (above). Every other value it reads through `defs`
    (below).

```console
$ cat ~/femkit-projects/layers/observables/layer_potentials/observe.py
# The functions that compute this part's observables (manual: 3 · Write each part). Each takes
# one argument, `case`: its solve's finished run, `case.run`; the solve's results its `takes`
# names, `case.forms["<form>"]`, each a file; and `case.study`. It reads every other value through
# `defs`: the project's definitions, `defs.<name>`, in SI units, and each group's own name,
# `defs.groups.<name>.name`, which the solve's values at its nodes name the nodes' groups by. It
# returns a number, in SI units. femkit runs this file after each case's solve, through its observe
# program, in the `toolbox` environment. Your own editor completes `defs.` names with the folder
# `femkit project stubs` writes, `.femkit/python`, on its path.

import numpy
import xarray
from scipy.interpolate import griddata

import project.definitions as defs


def potential_low(case):
    """The potential halfway through the first layer, halfway up."""
    x, y = defs.interface / 2, defs.height / 2                    # in metres
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        return potential_in(nodes, defs.groups.low.name, x, y)    # in V, as declared


def potential_middle(case):
    """The potential on the interface, halfway up."""
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        on = nodes["in_group"].sel(group=defs.groups.middle.name).values.astype(bool)
        y, potential = nodes["y"].values[on], nodes["potential"].values[on]
    # The interface runs up the slab at x = interface: linear interpolation between its own nodes,
    # in the order they lie along it.
    along = numpy.argsort(y)
    return float(numpy.interp(defs.height / 2, y[along], potential[along]))  # in V, as declared


def potential_high(case):
    """The potential halfway through the second layer, halfway up."""
    x, y = (defs.interface + defs.length) / 2, defs.height / 2   # in metres
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        return potential_in(nodes, defs.groups.high.name, x, y)   # in V, as declared


def potential_in(nodes, group, x, y):
    """The potential at (x, y), in V, by linear interpolation over the nodes of one layer alone,
    `group`: exact, since the potential is linear in each layer. Over every node, the triangles
    between them could cross the interface, where the field changes."""
    inside = nodes["in_group"].sel(group=group).values.astype(bool)
    points = numpy.column_stack([nodes["x"].values[inside], nodes["y"].values[inside]])
    potential = nodes["potential"].values[inside]
    return float(griddata(points, potential, [(x, y)], method="linear")[0])
```

```console
$ cat ~/femkit-projects/layers/observables/layer_energies/observe.py
# The functions that compute this part's observables (manual: 3 · Write each part). Each takes
# one argument, `case`: its solve's finished run, `case.run`; the solve's results its `takes`
# names, `case.forms["<form>"]`, each a file; and `case.study`. It reads every other value through
# `defs`: the formulation's constants, `defs.constants.<name>`, in SI units; each group's own name,
# `defs.groups.<name>.name`, which the solve's values at its nodes name the nodes' groups by, and
# the material that fills it, `defs.groups.<name>.material`; and that material's properties,
# `defs.materials[<material>].<property>`, in SI units, a table read by a key as by a name. It
# returns a number, in SI units. femkit runs this file after each case's solve, through its observe
# program, in the `toolbox` environment. Your own editor completes `defs.` names with the folder
# `femkit project stubs` writes, `.femkit/python`, on its path.

import numpy
import xarray
from scipy.spatial import Delaunay

import project.definitions as defs


def energy_low(case):
    """The field's energy in the first layer, per metre of depth."""
    material = defs.materials[defs.groups.low.material]           # the material that fills `low`
    epsilon = defs.constants.vacuum_permittivity * material.relative_permittivity
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        return energy_in(nodes, defs.groups.low.name, epsilon)    # in J/m, as declared


def energy_high(case):
    """The field's energy in the second layer, per metre of depth."""
    material = defs.materials[defs.groups.high.material]          # the material that fills `high`
    epsilon = defs.constants.vacuum_permittivity * material.relative_permittivity
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        return energy_in(nodes, defs.groups.high.name, epsilon)   # in J/m, as declared


def energy_in(nodes, group, epsilon):
    """½ ε |∇φ|² summed over triangles built from the nodes of one layer, `group`, in J/m. Exact
    here: the potential is linear in each layer, and the triangles fill the layer's outline, a
    rectangle, since its nodes include those on its sides."""
    inside = nodes["in_group"].sel(group=group).values.astype(bool)
    points = numpy.column_stack([nodes["x"].values[inside], nodes["y"].values[inside]])
    potential = nodes["potential"].values[inside]
    corners = Delaunay(points).simplices                          # each triangle's three nodes
    sides = points[corners[:, 1:]] - points[corners[:, :1]]       # its two sides from its first node
    rises = potential[corners[:, 1:]] - potential[corners[:, :1]] # the potential's rise along each
    field = numpy.linalg.solve(sides, rises[:, :, None])[:, :, 0] # ∇φ, constant in each triangle
    area = numpy.abs(numpy.linalg.det(sides)) / 2
    return float(numpy.sum(epsilon / 2 * numpy.sum(field ** 2, axis=1) * area))
```

Each function takes one argument, `case`, which holds where the solution is:

- `case.run`: the folder of the case's finished solve, a Python
  `pathlib.Path`, holding what its engine wrote, which your function reads
  as it likes — the files are the engine's, and femkit reads none of them;
- `case.forms["form/nodes"]`: for a function whose `takes.forms` names it,
  the file of the solution at the mesh's nodes — each node's `x`, `y` (and
  in 3-D `z`) in metres, the field by its physics' name, `potential`, and
  `in_group`, whether each node lies in each group the solve's input names,
  by the group's name in `group` — which xarray opens;
- `case.study`: the study, by its name.

Every other value it reads through `defs`, as `definitions.py` and the
geometry script do:

- `defs.<name>`: each of the project's definitions, at the case's values,
  in SI units — a plain number of its type;
- `defs.groups.<name>`: each group the component promises, its `dimension`,
  its `material` and its own `name`, which `group` in `form/nodes` names it
  by, so `nodes["in_group"].sel(group=defs.groups.low.name)` picks the
  nodes of `low`;
- `defs.engine`: what the engine was given — its `name`; each group in the
  engine's mesh, `defs.engine.groups.<name>.regions`, the engine's own
  numbers for it in that case's mesh, a list; and each value of a condition
  as the engine was given it, with its sign, such as
  `defs.engine.conditions.right.value`;
- `defs.conditions`, `defs.materials`, `defs.mesh`, `defs.numerics`: the
  physics', the materials', the mesh recipe's and the study's values, in SI.

femkit finds what a function reads in its code; a read naming nothing in
the studies the part reads — a definition the project lacks, a group no
component promises — is an error at its line, said before anything runs.

It returns a number of its type in SI units, or an xarray DataArray over its
`dims`; femkit checks what it returns against what `observables.toml`
declares. `observe.py` may hold only imports and functions, and may import what
`toolbox` holds — numpy, scipy, matplotlib, netCDF4, xarray and meshio —
the packages its project lists in `packages` (above), any module of
Python's standard library, and femkit's store and its comparison (below).
`project check` reads it without running it.
Its functions run after each case's solve, in a stage of their own
(chapter 7), and read what `defs` holds and the standard forms of the
solve's output its `takes` names: `form/nodes`, the solution at the mesh's
nodes, which every engine's parser gives, so one `observe.py` serves every
engine, or a form your translators give from it (above). The Laplace
template's `potential_centre` reads the potential at the square's centre
from `form/nodes`, interpolating between the nodes. This template's
functions read the nodes of one group alone, a layer or the interface,
picked by its name: each potential by interpolating between them, and
each layer's energy by summing ½ ε |∇φ|² over triangles built from them,
with SciPy.

**femkit's store and its comparison.** `observe.py`, `translate.py` and
`definitions.py` may import two modules of femkit's, by their full names,
written as you like: `femkit.programs.store`, whose `read` takes the bytes
of one of femkit's netCDF files — a study's kept definitions, a case's
observables — and gives what it holds as plain Python data, and
`femkit.programs.compare`,
whose `compare` takes two files as `read` gives them and compares them value
by value, as `result compare` does:

```python
from femkit.programs import compare, store
```

A geometry script may import neither, and a script imports no other module
of femkit's. A stage whose script imports one carries it, and `project
stubs` writes both for a script you run by hand (below).

A function `observe.py` does not have:

<!-- edit ~/femkit-projects/layers/observables/layer_energies/observables.toml -->
```diff
 # the field's energy in the first layer, per metre of depth
 [observables.energy_low]
 # its function in `observe.py`: it takes `case` and returns a number, or an xarray DataArray over `dims`, in SI units
-function = "energy_low"
+function = "energy_lwo"
```

```console
$ femkit project check --project layers
[project check] `layers`: 1 error; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 up to date       complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date       complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    needs attention  errors
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date       complete
  x `observe.py` has no function `energy_lwo`; did you mean `energy_low`?
      observables/layer_energies/observables.toml, line 21: observables.energy_low.function
      one of: `"energy_low"`, `"energy_in"` or `"energy_high"`
```

<!-- edit ~/femkit-projects/layers/observables/layer_energies/observables.toml -->
```diff
 # the field's energy in the first layer, per metre of depth
 [observables.energy_low]
 # its function in `observe.py`: it takes `case` and returns a number, or an xarray DataArray over `dims`, in SI units
-function = "energy_lwo"
+function = "energy_low"
```

A function reading a definition the project does not have — its height,
misspelled:

<!-- edit ~/femkit-projects/layers/observables/layer_potentials/observe.py -->
```diff
 def potential_low(case):
     """The potential halfway through the first layer, halfway up."""
-    x, y = defs.interface / 2, defs.height / 2                    # in metres
+    x, y = defs.interface / 2, defs.hieght / 2                    # in metres
```

```console
$ femkit project check --project layers
[project check] `layers`: 1 error; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 up to date       complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date       complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    up to date       complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  needs attention  errors
  x `defs.hieght` names no definition; did you mean `defs.height`?
      observables/layer_potentials/observe.py, line 19
      one of: `height`, `interface`, `bias` or `length`
```

femkit reads what the function reads in its code, and says it at its line,
before anything runs:

<!-- edit ~/femkit-projects/layers/observables/layer_potentials/observe.py -->
```diff
 def potential_low(case):
     """The potential halfway through the first layer, halfway up."""
-    x, y = defs.interface / 2, defs.hieght / 2                    # in metres
+    x, y = defs.interface / 2, defs.height / 2                    # in metres
```

An import of what `toolbox` does not hold, which no machine would have:

<!-- edit ~/femkit-projects/layers/observables/layer_potentials/observe.py -->
```diff
 import project.definitions as defs
+import skimage
```

```console
$ femkit project check --project layers
[project check] `layers`: 1 error; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 up to date       complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date       complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    up to date       complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  needs attention  errors
  x `observe.py` imports `skimage`, and may import only `import project.definitions as defs`, the modules `matplotlib`, `meshio`, `netCDF4`, `numpy`, `scipy`, `xarray`, `femkit.programs.store` and `femkit.programs.compare` and Python's standard library; to import it, add its package to `packages` in the project file: `packages = ["skimage"]`, or `{ conda = "NAME", module = "skimage" }` where its conda name differs, or `{ pip = "NAME", module = "skimage" }` for a package from pip
      observables/layer_potentials/observe.py, line 15
```

As the finding says, named in the project file — here by its conda name,
`scikit-image`, with the name it is imported by — it is one the project
brings, and each machine installs it into `toolbox` (chapter 1):

<!-- edit ~/femkit-projects/layers/project.toml -->
```diff
 # packages = ["pint"]
+packages = [{ conda = "scikit-image", module = "skimage" }]
```

```console
$ femkit project check --project layers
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

Take both back out:

<!-- edit ~/femkit-projects/layers/observables/layer_potentials/observe.py -->
```diff
 import project.definitions as defs
-import skimage
```

<!-- edit ~/femkit-projects/layers/project.toml -->
```diff
 # packages = ["pint"]
-packages = [{ conda = "scikit-image", module = "skimage" }]
```

A part's observables share one file, so each dimension they lie over has
one coordinate there, in one unit. A function returns its coordinates in
SI units, as it returns its value: the unit `dims` gives a dimension is the
unit femkit shows its coordinate in (chapter 7). Two observables giving one
dimension two units — `x` in nanometres for the first layer's energy, in
micrometres for the second's:

<!-- edit ~/femkit-projects/layers/observables/layer_energies/observables.toml -->
```diff
 # for an array, each dimension with its coordinate's unit: `{ x = "nm" }`; none for one number
-# dims = { x = "m" }
+dims = { x = "nm" }
 
 # the solve's results its function reads
 [observables.energy_low.takes]
```

<!-- edit ~/femkit-projects/layers/observables/layer_energies/observables.toml -->
```diff
 # for an array, each dimension with its coordinate's unit: `{ x = "nm" }`; none for one number
-# dims = { x = "m" }
+dims = { x = "um" }
 
 # the solve's results its function reads
 [observables.energy_high.takes]
```

```console
$ femkit project check --project layers
[project check] `layers`: 1 error; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 up to date       complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date       complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    needs attention  errors
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date       complete
  x `x` is in `um` here and in `nm` in `energy_low`; the part's observables share one file, where a dimension has one unit
      observables/layer_energies/observables.toml, line 43: observables.energy_high.dims.x
      right: `"nm"`
```

The later one takes the unit the first gave it, as `right:` says. A
dimension of your study's loop is in the file already, its coordinate the
values of its axis (chapter 5), so no observable names one in its `dims`.
The study's bias swept in each case's loop, and the second layer's energy
over a dimension of that name:

<!-- edit ~/femkit-projects/layers/studies/potential_distribution.toml -->
```diff
 # what varies, each axis by what it varies; one the geometry or mesh takes makes cases, others loop in each case
-# [axes]
+[axes."project:definitions.bias"]
+values = [0.5, 1]
+unit = "V"
```

<!-- edit ~/femkit-projects/layers/observables/layer_energies/observables.toml -->
```diff
-dims = { x = "um" }
+dims = { bias = "V" }
```

```console
$ femkit project check --project layers
[project check] `layers`: 1 error; the first is the next step
  section      part                          file                                           shows            state        engines that can solve it
  Definitions  project                       project.toml                                   up to date       complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           up to date       complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           up to date       complete
  Component    component:slab                components/slab/component.toml                 up to date       complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    up to date       complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              up to date       complete
  Study        study:potential_distribution  studies/potential_distribution.toml            needs attention  uses_errors  elmer, ngsolve
  Results      observables:layer_energies    observables/layer_energies/observables.toml    needs attention  errors
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  up to date       complete
  x `bias` is a dimension of the loop of `potential_distribution`, which the file holds already: give it another name
      observables/layer_energies/observables.toml, line 43: observables.energy_high.dims.bias
```

Take them back out:

<!-- edit ~/femkit-projects/layers/studies/potential_distribution.toml -->
```diff
 # what varies, each axis by what it varies; one the geometry or mesh takes makes cases, others loop in each case
-[axes."project:definitions.bias"]
-values = [0.5, 1]
-unit = "V"
+# [axes]
```

<!-- edit ~/femkit-projects/layers/observables/layer_energies/observables.toml -->
```diff
-dims = { x = "nm" }
+# dims = { x = "m" }
```

<!-- edit ~/femkit-projects/layers/observables/layer_energies/observables.toml -->
```diff
-dims = { bias = "V" }
+# dims = { x = "m" }
```

Its keys: the `ObservablesPart`, `Observable` and `Takes` tables of the
[parts' format page](../formats/parts.md).

## The names your scripts read — `project defs` and `project stubs`

Every script reads its values one way, `import project.definitions as
defs`. `femkit project defs` lists every name under `defs`: what it holds,
its unit, the scripts that can read it, and what it is:

```console
$ femkit project defs --project square
[project defs] `square`: 3 names your scripts read; a study adds more
  name        holds  unit        read by                                   what it is
  side        float  m           definitions.py, observe.py, translate.py  the square's side; its script reads it
  bias        float  V           definitions.py, observe.py, translate.py  the potential the right side is held at
  frame.side  float  m (square)  geometry.py, observe.py, translate.py     the square's side; its script reads it, in the component frame's unit, as its geometry script builds in it
  - a study adds the names of its physics, its materials, its groups, its mesh, its numerics and its engine: name one with `--study`
      femkit project defs --project square --study STUDY
```

Without `--study`, it lists your definitions, in SI units, and each length
again under `frame`, in each component's frame unit: what a geometry script
reads. With `--study potential_distribution`, it adds the names of that
study's physics, materials, groups, mesh and numerics, and of what the
engine was given, `defs.engine`, each with each engine's unit.

**A name with no single number.** A number your script reads under `defs`
is one number at each case. Where a case gives no one number for such a
name, `study prep` refuses and writes nothing: `no-single-value`, naming the
script and what it reads. Say both layers of `layers` are the second
material, each with its own dataset — `low` a `measured` value you added
to `materials/dielectric_2/material.toml`, `high` its `demo_value`.
`layer_energies` reads each layer's material through `defs.materials`, and
the material has two values in the case, so no one number stands for the
name:

```text
$ femkit study prep --project layers potential_distribution --engine elmer --dry-run
[study prep] refused: `observe.py` of `layer_energies` reads `defs.materials.dielectric_2.relative_permittivity`, which has no single value at a case of `potential_distribution`: the material `dielectric_2` has two values of `relative_permittivity` in this case, in two groups
next -- instead:
    femkit project check --project layers   # check it
```

Give each value a material of its own — the measured one a copy of
`dielectric_2` under another name, filling `low` — so each material has
one value in the case. The same holds for two materials of a case that
share their own name, such as your project's `vacuum` and your library's
`GLOBAL/vacuum`, each filling a body.

On the page, the text editor offers these names as you type `defs.` in a
script, the names that script can read and no others, and shows each one's
sentence when you hover over it.

For your own editor, `femkit project stubs` writes the module and a stub
file listing every name, with its sentence, into the project's
`.femkit/python/project/`, and femkit's store and its comparison, with what
they import, into `.femkit/python/femkit/`:

```console
$ femkit project stubs --project square --yes
[project stubs] plan: 1 step
  1. write project/__init__.py, project/definitions.py, project/definitions.pyi, femkit/__init__.py, femkit/core/__init__.py, femkit/programs/__init__.py, femkit/programs/store.py, femkit/programs/compare.py, femkit/programs/documents.py, femkit/core/process.py, femkit/core/clock.py, femkit/core/sentence.py into ~/femkit-projects/square/.femkit/python
[project stubs] 1 step; logs in `~/.local/share/femkit/state/operations/project-square/20261217T073032.867472Z`
[1/1] write project/__init__.py, project/definitions.py, project/definitions.pyi, femkit/__init__.py, femkit/core/__init__.py, femkit/programs/__init__.py, femkit/programs/store.py, femkit/programs/compare.py, femkit/programs/documents.py, femkit/core/process.py, femkit/core/clock.py, femkit/core/sentence.py into ~/femkit-projects/square/.femkit/python
[project stubs] `square`: wrote `project/__init__.py`, `project/definitions.py`, `project/definitions.pyi`, `femkit/__init__.py`, `femkit/core/__init__.py`, `femkit/programs/__init__.py`, `femkit/programs/store.py`, `femkit/programs/compare.py`, `femkit/programs/documents.py`, `femkit/core/process.py`, `femkit/core/clock.py` and `femkit/core/sentence.py` into `~/femkit-projects/square/.femkit/python`; put that folder on Python's path
```

Put `.femkit/python` on your editor's Python path, and it completes `defs.`
names too. The folder is femkit's: written again each time you run the
command, and never copied with the project. Run `project stubs` again after
you add a definition or a study, so the stub lists the new names.

**Running a script by hand.** To try a geometry script yourself, run it in
its stage's folder, in its stage's environment, entered as its run script
enters it — `bash run.sh --dry-run` there prints how — with
`<project>/.femkit/python` on Python's path:
`python geometry.py geometry.xao`. It reads the values that folder's
`values.json` holds, as femkit's own run does (chapter 7 shows where a
stage's folder is), and a read of a name the folder does not hold stops at
once, naming it. `observe.py`, `translate.py` or `definitions.py`,
importing femkit's store or its comparison, finds them in `.femkit/python`
too, by the same names.
To run a stage again, `bash run.sh` stays the one way.

## Your own files — `custom/`

Anything else you keep with a project — notes, plotting scripts, data —
goes in its `custom/` folder. femkit never reads it, copies it with the
project (chapter 2), and warns about a file anywhere else that is no part
(chapter 4).
