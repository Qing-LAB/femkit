# 3 · Write each part

**Role:** manual
**Status:** current; what is not built yet is marked so
**Authority:** none of its own: it shows what femkit does, and the basic
tests run each example and hold it to what femkit prints

A project is made of **parts**: each is one file you write in your own
editor — or, for a geometry and for observables, a folder of a file and a
script — and each says one thing: the shared definitions, a material, a
geometry, the physics, a mesh recipe, a study that puts them together, and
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
    OP["observables/layer_potentials/<br/>observables.toml + observe.py<br/>takes definitions"]
    OE["observables/layer_energies/<br/>observables.toml + observe.py<br/>takes the groups low, high"]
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
    OE -.->|"names groups of"| C
```

## How to read a part's file

Every file femkit starts you with explains itself: the comment directly
above each setting — each **key**, in the file's terms — is that key's help,
and a key shown commented out (`# growth = 0.5`) is one you may set. Every
quantity that has a unit is a small table of its number and its unit —
`{value = 1, unit = "m"}`, `{value = 500, unit = "nm"}`, `{value = 9.03,
unit = "eV"}` — or the name of one of your definitions (`"bias"`); a plain
number with no unit is written as itself (`4`). A comment followed by a
blank line is just prose. Every part's file holds `schema`, the version of
its format: `schema = 2` for a study, a mesh recipe and an observables part,
whose format changed, `schema = 1` for every other. A file of an older
version is told what changed since, at its `schema`.

The full list of every key of every part, with its type and default, is the
[parts reference](../reference/parts.md); each section below names its table
there.

To follow along, make the two projects of chapter 2:

```console
$ femkit config set paths.projects '"~/femkit-projects"' --yes
[config set] plan: 1 step
  1. set paths.projects: unset -> ~/femkit-projects
[config set] 1 step; logs in ~/.local/state/femkit/operations/config/20261125T181952.318071Z
[1/1] set paths.projects: unset -> ~/femkit-projects
[config set] set paths.projects: unset -> ~/femkit-projects, in ~/.config/femkit/config.toml
$ femkit project new layers --from layered_capacitor --yes
[project new] plan: 3 steps
  1. make the projects root ~/femkit-projects
  2. make the global library ~/femkit-projects/materials, holding a copy of femkit's shipped materials: vacuum
  3. copy 13 files of layered_capacitor to ~/femkit-projects/layers
[project new] 3 steps; logs in ~/.local/state/femkit/operations/project-layers/20261128T040244.029019Z
[1/3] make the projects root ~/femkit-projects
[2/3] make the global library ~/femkit-projects/materials, holding a copy of femkit's shipped materials: vacuum
[3/3] copy 13 files of layered_capacitor to ~/femkit-projects/layers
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
$ femkit project new square --from laplace_square --yes
[project new] plan: 1 step
  1. copy 10 files of laplace_square to ~/femkit-projects/square
[project new] 1 step; logs in ~/.local/state/femkit/operations/project-square/20261128T040244.970353Z
[1/1] copy 10 files of laplace_square to ~/femkit-projects/square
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

Each mistake below is checked with `project check` (chapter 4 reads its
output in detail), then put right before the next.

## The project file — `project.toml`

The project file says what the project is, names its geometries (its
**components**) and its studies, and holds the **definitions** every other
file may use:

```console
$ cat ~/femkit-projects/layers/project.toml
# A layered capacitor (docs/science/electrostatics.md § 9.1): two materials in series between
# two held potentials, a named interface between them. Its exact potential is linear in each
# layer, so first-order elements reproduce it on any mesh; the formulation's reference values
# follow from the definitions below and the two materials.
#
# This is the project file (manual: 3 · Write each part). Every key's help is the comment
# directly above it; a key shown commented out is one you may set.

# the version of this file's format, which femkit raises when it changes how files of this kind are written: one of `1` (manual: 3 · Write each part)
schema = 1

# a line of your own about it, shown under its card's title on the page and whole in its details; femkit never writes it
# note = ""

# what the project is, in a sentence or two
description = "A layered capacitor: relative permittivity 1 up to the interface, 4 beyond it, 0 V on the left side and the bias on the right"

# the project's components, by name: each the folder `components/<name>/`, holding `component.toml` and `geometry.py`
components = ["slab"]

# the project's studies, by name: each the file `studies/<name>.toml`
studies = ["potential_distribution"]

# what the project's observables scripts need beyond femkit's `postprocess` environment, so a copy of the project carries it (manual: 3 · Write each part)
# [postprocess]
# the conda packages its scripts import beyond what femkit's `postprocess` environment holds, each installed into it on every machine: a package by its name, which a script imports by that name, or `{ conda = "scikit-image", module = "skimage" }` for one it imports by another
# packages = ["pint"]

# the project's definitions, by name: each a number of its type with its unit, written as its value or computed by a function in `definitions.py`; every other part uses one by its name (manual: 3 · Write each part)
[definitions]

# the slab's extent along x, from the frame's origin
[definitions.length]
# the number's type: an `int` a whole number, a `float` a 64-bit double, a `complex` a pair of them: one of `int`, `float`, `complex`
type = "float"
# its value, a number of its type — a `float` may be written `10`, a `complex` as `[real, imaginary]` — its unit written apart, in `unit`; else `function`
value = 1
# else the name of the function in the project's `definitions.py` that computes it: it takes no arguments, reads every other definition as `defs.<name>`, a plain number in SI units — an angle in degrees — and returns its own the same way
# function = "length"
# its unit: a unit femkit reads, or a product of them — `nm`, `F/m`, `C^2/(N m^2)` — and `1` for a plain number, an `int`'s alone
unit = "m"
# a line of your own about it, shown under its card's title on the page and whole in its details; femkit never writes it
# note = ""

# the slab's extent along y
[definitions.height]
# the number's type: an `int` a whole number, a `float` a 64-bit double, a `complex` a pair of them: one of `int`, `float`, `complex`
type = "float"
# its value, a number of its type — a `float` may be written `10`, a `complex` as `[real, imaginary]` — its unit written apart, in `unit`; else `function`
value = 1
# else the name of the function in the project's `definitions.py` that computes it: it takes no arguments, reads every other definition as `defs.<name>`, a plain number in SI units — an angle in degrees — and returns its own the same way
# function = "height"
# its unit: a unit femkit reads, or a product of them — `nm`, `F/m`, `C^2/(N m^2)` — and `1` for a plain number, an `int`'s alone
unit = "m"
# a line of your own about it, shown under its card's title on the page and whole in its details; femkit never writes it
# note = ""

# where the two materials meet, along x: between 0 and the length
[definitions.interface]
# the number's type: an `int` a whole number, a `float` a 64-bit double, a `complex` a pair of them: one of `int`, `float`, `complex`
type = "float"
# its value, a number of its type — a `float` may be written `10`, a `complex` as `[real, imaginary]` — its unit written apart, in `unit`; else `function`
value = 0.5
# else the name of the function in the project's `definitions.py` that computes it: it takes no arguments, reads every other definition as `defs.<name>`, a plain number in SI units — an angle in degrees — and returns its own the same way
# function = "interface"
# its unit: a unit femkit reads, or a product of them — `nm`, `F/m`, `C^2/(N m^2)` — and `1` for a plain number, an `int`'s alone
unit = "m"
# a line of your own about it, shown under its card's title on the page and whole in its details; femkit never writes it
# note = ""

# the potential the right side is held at
[definitions.bias]
# the number's type: an `int` a whole number, a `float` a 64-bit double, a `complex` a pair of them: one of `int`, `float`, `complex`
type = "float"
# its value, a number of its type — a `float` may be written `10`, a `complex` as `[real, imaginary]` — its unit written apart, in `unit`; else `function`
value = 1
# else the name of the function in the project's `definitions.py` that computes it: it takes no arguments, reads every other definition as `defs.<name>`, a plain number in SI units — an angle in degrees — and returns its own the same way
# function = "bias"
# its unit: a unit femkit reads, or a product of them — `nm`, `F/m`, `C^2/(N m^2)` — and `1` for a plain number, an `int`'s alone
unit = "V"
# a line of your own about it, shown under its card's title on the page and whole in its details; femkit never writes it
# note = ""
```

- `description`: a sentence or two for you and your colleagues.
- `components` and `studies`: the names of the project's components and
  studies. A component or study the project file does not name is never
  used, and `project check` says so.
- `[postprocess]`, shown commented out: the packages your observables
  scripts need beyond what femkit's `postprocess` environment holds (numpy,
  scipy, matplotlib, netCDF4, xarray and meshio), each by its conda name —
  `packages = ["pint"]` — or, for one a script imports by another name,
  `{ conda = "scikit-image", module = "skimage" }`. A copy of the project
  carries them, and `femkit env install postprocess` installs them on each
  machine (chapter 1).
- `[definitions]`: the project's shared values, each by its name a small
  table — `type`, the number's kind (`int`, `float` or `complex`); `unit`,
  any unit femkit reads or a product of them (`nm`, `F/m`), `1` for a plain
  number; and either `value`, the number itself, or `function`, the name of
  a function in `definitions.py` that computes it (below). The geometry
  script, the physics, the mesh recipe and the observables use them by name,
  and a study can vary a written one (chapter 5).

A value written as text, the way femkit once read it:

<!-- edit ~/femkit-projects/layers/project.toml -->
```diff
-value = 0.5
+value = "0.5 m"
```

```console
$ femkit project check --project layers
[project check] layers: 1 error, 1 note; the first is the next step
  section      part                          file                                           state      engines that can solve it
  Definitions  project                       project.toml                                   errors
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           complete
  Component    component:slab                components/slab/component.toml                 complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              complete
  Study        study:potential_distribution  studies/potential_distribution.toml            unchecked  elmer
  Results      observables:layer_energies    observables/layer_energies/observables.toml    complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  complete
  x `interface`'s value is "0.5 m", and a value here is a number of its type (`float`); its unit is written apart, in `unit`
      project.toml, line 63: definitions.interface.value
  - whether `left`, `right` and `sides` are each an outer boundary, and `middle` an interface, is checked once the geometry of `slab` is built
      studies/potential_distribution.toml, line 16: component
```

`project check` lists each part with its state, then its **findings**: here
an error, marked `x`, at the key of `project.toml` that holds the text — a
value is a number, its unit written apart in `unit` — and a note, marked `-`, on what cannot be checked until the geometry is
built. Chapter 4 reads this output line by line. Put the value back:

<!-- edit ~/femkit-projects/layers/project.toml -->
```diff
-value = "0.5 m"
+value = 0.5
```

Its keys: the `ProjectFile`, `Definition`, `Postprocess` and `Package`
tables of the [parts reference](../reference/parts.md).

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
- The file holds imports and functions alone, and may import numpy, scipy,
  `math`, `cmath` and `project.definitions`. `project check` reads it without
  running it, and says at its line a `defs.<name>` naming no definition, a
  circle of functions, a function the file lacks, or anything else at its
  top level.
- femkit runs your functions in an environment of its own, `model_prep`
  (numpy, scipy, netCDF4 and xarray), which the install sets up with the
  others (chapter 1). `project check` runs them to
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

# the version of this file's format, which femkit raises when it changes how files of this kind are written: one of `1` (manual: 6 · Materials)
schema = 1

# a line of your own about it, shown under its card's title on the page and whole in its details; femkit never writes it
# note = ""

# the name shown to a person; nothing refers to the material by it, since its folder's name is its name
display = "Dielectric 2"

# its chemical formula, as `Au` or `SiO2`
# formula = "SiO2"

# other names it goes by, for a person; nothing refers to the material by them
# aliases = ["second layer"]

# each property, by its name in femkit's list of material properties, holding its datasets, each named by its source (manual: 6 · Materials)
[properties]

# the material's relative permittivity, in 1
[properties.relative_permittivity]

# the dataset named `constant`
[properties.relative_permittivity.constant]
# a real constant: `{value, unit}`, a plain number where it has no unit
value = 4
# the convention of the source's complex values: one of `real`, `exp(-iwt)`, `exp(+iwt)`
convention = "real"
# where the data comes from: a citation a reader can check, with its DOI where there is one
source = "the layered capacitor benchmark's choice (docs/science/electrostatics.md § 9.1)"
# where the data holds: `all`, or `{value = [from, to], unit = "…"}` in its variable
range = "all"

# anything kept beside the material; read by no step
# [notes]
```

Each **property** — here `relative_permittivity`, the one an electrostatics
calculation reads — holds one or more **datasets**: a dataset is one set of
values for the property, from one source, here named `constant`, by what
it holds: a constant relative permittivity. Every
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
[project check] layers: 1 error, 1 note; the first is the next step
  section      part                          file                                           state      engines that can solve it
  Definitions  project                       project.toml                                   complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           errors
  Component    component:slab                components/slab/component.toml                 complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              complete
  Study        study:potential_distribution  studies/potential_distribution.toml            unchecked  elmer
  Results      observables:layer_energies    observables/layer_energies/observables.toml    complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  complete
  x `value` is {value = 4, unit = "V"}, a quantity of current^-1 length^2 mass time^-3; it needs a number with no unit
      materials/dielectric_2/material.toml, line 28: properties.relative_permittivity.constant.value
  - whether `left`, `right` and `sides` are each an outer boundary, and `middle` an interface, is checked once the geometry of `slab` is built
      studies/potential_distribution.toml, line 16: component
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

Its keys: the `Material`, `Value`, `Table` and `Modelled` tables of the
[parts reference](../reference/parts.md).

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
# The slab's contract (manual: 3 · Write each part): what geometry.py beside it reads, the
# groups it promises — two bodies, the interface between them, and the outer sides — and the
# material that fills each body.

# the version of this file's format, which femkit raises when it changes how files of this kind are written: one of `1` (manual: 3 · Write each part)
schema = 1

# a line of your own about it, shown under its card's title on the page and whole in its details; femkit never writes it
# note = ""

# the space the script draws in: its dimension and its unit; its origin is where the script's coordinates are zero, and every point another file gives is measured from it (manual: 3 · Write each part)
[frame]
# the geometry's dimension, drawn in the x-y plane when 2: one of `2`, `3`
dimension = 2
# the length unit of every number the script writes and of every length handed to it
unit = "m"

# for a 2-D geometry a physics treats as axisymmetric: the axis it is revolved about
# [frame.symmetry]
# the axis of revolution, in the drawing's plane; the drawing lies on one side of it: one of `x`, `y`
# axis = "y"

# what the script reads beside its own numbers
[inputs]

# the project's definitions the script reads, by name, each with what it must be — a length reaches the script in the frame's unit, an angle in degrees, a number as itself: one of `length`, `angle`, `number`
[inputs.definitions]
length = "length"
height = "length"
interface = "length"

# the files beside the script that it reads, each by its path from the component's folder, with its SHA-256
# [inputs.files]
# "profile.csv" = "<the file's SHA-256>"

# what the script writes beside the geometry: a mesh, only for a script that meshes too (manual: 3 · Write each part)
# [outputs]

# a mesh it writes too, every promised group a named group of it — for a mesh no recipe can state, from which every engine's plan starts, taking it on unchanged
# [outputs.mesh]
# its geometry order, as a mesh recipe's — 2 for elements bent to follow a curved surface: one of `1`, `2`
# order = 2

# the named groups the script promises, each with its dimension — the frame's for a body, one less for a face, 1 for an edge in 3-D, 0 for a point; every other part names only these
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

# the material that fills each body group, keyed by the group (manual: 3 · Write each part)
[assign]

[assign.low]
# the material, by name: the project's own, else the global library's; `GLOBAL/` names the global library's
material = "dielectric_1"
# for each property whose material holds several datasets, the one used, by its name
# datasets = { relative_permittivity = "constant" }

[assign.high]
# the material, by name: the project's own, else the global library's; `GLOBAL/` names the global library's
material = "dielectric_2"
# for each property whose material holds several datasets, the one used, by its name
# datasets = { relative_permittivity = "constant" }
```

- `[frame]`: the geometry's space — its `dimension`, 2 (drawn in the x-y
  plane) or 3, and its length `unit`. Its origin is where the script's
  coordinates are zero; every point another file gives is measured from it.
  For a 2-D drawing that a physics treats as a body of revolution,
  `[frame.symmetry]` names the axis.
- `[inputs.definitions]`: the project's definitions the script reads, each with
  what it must be — `length`, `angle` or `number`. A length reaches the
  script as a plain number in the frame's unit; an angle in degrees.
  `[inputs.files]` lists files beside the script that it reads, each with
  its **SHA-256**: a 64-character fingerprint computed from the file's
  bytes, which changes if any byte of the file changes, so a file changed
  under its component is noticed.
- `[outputs]`: left out, as here, unless your script meshes too — a mesh
  no mesh recipe can state, such as a structured block or an extruded
  layer. `[outputs.mesh]` then gives the mesh's geometry `order`, 1 or 2 as
  a recipe's; the script is handed a third file name, `mesh.msh`, writes
  its mesh there as MSH 2.2 text (setting `Mesh.MshFileVersion` to 2.2 and
  `Mesh.Binary` to 0 first), and every group it promises must be a named
  group of that mesh. Every engine then starts from that mesh, taking it on
  unchanged and checking it as any mesh is; the study's mesh recipe gives
  that check its tolerance and quality alone (below).
- `[groups]`: every group the script promises, with its dimension — the
  frame's for a body, one less for a face, 1 for an edge in 3-D, 0 for a
  point. Every other part names only these.
- `[assign]`: the material that fills each body group. A material is
  looked for in the project's own `materials/` first, then in your material
  library; `GLOBAL/vacuum` names the library's explicitly (chapter 6).

The script is yours: a full Python program, written as you like. femkit hands
it its values in a small JSON file and names the file it writes; the
script draws the shapes and names the groups, and — unless its contract
declares a mesh — does not mesh:

<details>
<summary>The slab's <code>geometry.py</code></summary>

```console
$ cat ~/femkit-projects/layers/components/slab/geometry.py
"""The layered capacitor's slab: a rectangle `length` by `height` in the x-y plane, its lower-left
corner at the frame's origin, cut at x = `interface` into two layers that share the face
between them. It names the groups its contract (component.toml) promises — the bodies `low`
and `high`, the face `middle` between them, and the outer sides `left` (x = 0), `right`
(x = length) and `sides` (the top and the bottom of both layers).

femkit runs it as `python geometry.py INPUTS OUTPUT` (manual: 3 · Write each part). INPUTS is
a JSON file, {"schema": 2, "definitions": {"length": 1.0, "height": 1.0, "interface": 0.5}}: each
definition the contract declares, a length in the frame's unit — metres here. OUTPUT is the
file to write the geometry to; its format is femkit's choice, by its extension. The script
builds the shapes and names the groups; it does not mesh, since meshing is femkit's next
step. Run it by hand the same way, with an INPUTS file of your own.
"""

import json
import sys

import gmsh


def main(inputs: str, output: str) -> None:
    with open(inputs) as f:
        definitions = json.load(f)["definitions"]
    length, height, interface = definitions["length"], definitions["height"], definitions["interface"]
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
    main(sys.argv[1], sys.argv[2])
```

</details>

femkit runs the script for each case of a study, and meshes what it draws,
with `study prep` (chapter 7). You can also run it yourself, in a
Python that has Gmsh's Python module — the `gmsh` environment, which femkit
installs beside its engines, as `femkit-gmsh` (chapter 1): enter it first —
with an inputs file of your own, in a folder outside the project, since
femkit warns about any file in a project that is none of its parts
(chapter 4):

```bash
conda activate femkit-gmsh
mkdir -p ~/geometry-try && cd ~/geometry-try
echo '{"schema": 2, "definitions": {"length": 1.0, "height": 1.0, "interface": 0.5}}' > inputs.json
python ~/femkit-projects/layers/components/slab/geometry.py inputs.json geometry.xao
```

`geometry.xao` is the file femkit names for the script to write: the exact
shapes — a straight side stays a line, a circle stays a circle — and their
named groups, in OpenCASCADE's format, the geometry kernel Gmsh draws with.
femkit's meshing reads it back, so the mesh follows the true shapes.

A material can fill only a body. Assigning one to the face between the
layers:

<!-- edit ~/femkit-projects/layers/components/slab/component.toml -->
```diff
-[assign.high]
+[assign.middle]
```

```console
$ femkit project check --project layers
[project check] layers: 1 error, 1 note; the first is the next step
  section      part                          file                                           state      engines that can solve it
  Definitions  project                       project.toml                                   complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           complete
  Component    component:slab                components/slab/component.toml                 errors
  Physics      physics:electrostatics        physics/electrostatics.toml                    complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              complete
  Study        study:potential_distribution  studies/potential_distribution.toml            unchecked  elmer
  Results      observables:layer_energies    observables/layer_energies/observables.toml    complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  complete
  x a material fills a body; `middle` is outer_boundary or interface or embedded
      components/slab/component.toml, line 68: assign.middle
      one of: "high", "low"
  - whether `left`, `right` and `sides` are each an outer boundary, and `middle` an interface, is checked once the geometry of `slab` is built
      studies/potential_distribution.toml, line 16: component
```

A face lies on the outside of the geometry (`outer_boundary`), between two
bodies (`interface`), or inside one body (`embedded`); which of them
`middle` is shows once the geometry is built, but a face it is already, so no
material can fill it. `one of:` lists the groups that can be filled — the
bodies. Put it back:

<!-- edit ~/femkit-projects/layers/components/slab/component.toml -->
```diff
-[assign.middle]
+[assign.high]
```

Its keys: the `Component`, `Frame`, `Symmetry`, `Inputs`, `Outputs`,
`DeclaredMesh` and `Assignment` tables of the
[parts reference](../reference/parts.md).

## The physics — `physics/<name>.toml`

A physics states the equation to solve — its **formulation** — and the
condition on each boundary, on groups only, so it serves every component that
promises them:

```console
$ cat ~/femkit-projects/layers/physics/electrostatics.toml
# One physics (manual: 3 · Write each part): the electrostatic potential, stated on the groups
# it names — never on a component. The face between the two layers is named, so it carries its
# condition: `interface` states that the potential and the normal displacement are continuous
# across it.

# the version of this file's format, which femkit raises when it changes how files of this kind are written: one of `1` (manual: 3 · Write each part)
schema = 1

# a line of your own about it, shown under its card's title on the page and whole in its details; femkit never writes it
# note = ""

# the formulation family it states: one of `electrostatics` (manual: 3 · Write each part)
formulation = "electrostatics"

# what each dimension of the components it serves means for its formulation, keyed by the dimension (manual: 3 · Write each part)
[meaning]
# for electrostatics in 2-D: `per unit depth`, or `axisymmetric` about the axis the component's `[frame.symmetry]` names; in 3-D: `full`
2 = "per unit depth"

# the condition on each outer-boundary group, and on each interface group that carries one, keyed by the group
[conditions]

[conditions.left]
# which condition holds on the group: one of `potential`, `insulating`, `surface_charge`, `normal_flux`, `interface`
kind = "potential"
# the potential the boundary is held at, in V
value = {value = 0, unit = "V"}

[conditions.right]
# which condition holds on the group: one of `potential`, `insulating`, `surface_charge`, `normal_flux`, `interface`
kind = "potential"
# the potential the boundary is held at, in V
value = "bias"

[conditions.sides]
# which condition holds on the group: one of `potential`, `insulating`, `surface_charge`, `normal_flux`, `interface`
kind = "insulating"

[conditions.middle]
# which condition holds on the group: one of `potential`, `insulating`, `surface_charge`, `normal_flux`, `interface`
kind = "interface"

# each source by its name: its kind, the group it acts in or on, and the parameters its kind lists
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
- `[conditions]`: for each boundary group, one condition: `potential`
  (held at a `value`), `insulating`, `surface_charge`, `normal_flux`; and
  `interface` on a named face between two bodies, which states that the
  potential and the normal displacement are continuous across it.
- `[sources]`: a free charge density in a body, when there is one.

A condition on a group the component does not promise:

<!-- edit ~/femkit-projects/layers/physics/electrostatics.toml -->
```diff
-[conditions.sides]
+[conditions.top]
```

```console
$ femkit project check --project layers
[project check] layers: 1 error, 1 note; the first is the next step
  section      part                          file                                           state      engines that can solve it
  Definitions  project                       project.toml                                   complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           complete
  Component    component:slab                components/slab/component.toml                 complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    errors
  Mesh         mesh:uniform                  mesh/uniform.toml                              complete
  Study        study:potential_distribution  studies/potential_distribution.toml            unchecked  elmer
  Results      observables:layer_energies    observables/layer_energies/observables.toml    complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  complete
  x the study `potential_distribution` pairs this physics with the component `slab`, which promises no group `top`
      physics/electrostatics.toml, line 35: conditions.top
      one of: "middle", "left", "right", "sides"
  - whether `left` and `right` are each an outer boundary, and `middle` an interface, is checked once the geometry of `slab` is built
      studies/potential_distribution.toml, line 16: component
```

The physics names groups only, so the finding names the study that pairs it
with a component, and `one of:` the groups that component promises. Put it
back:

<!-- edit ~/femkit-projects/layers/physics/electrostatics.toml -->
```diff
-[conditions.top]
+[conditions.sides]
```

Its keys: the `Physics`, `Condition` and `Source` tables of the
[parts reference](../reference/parts.md).

## A mesh recipe — `mesh/<name>.toml`

A mesh recipe says what mesh you want — how fine, over the whole geometry
and near named groups, and how closely it follows curved surfaces — and
names no mesher: the engine you choose meshes it its own way, as its plan
says (chapter 7):

```console
$ cat ~/femkit-projects/square/mesh/uniform.toml
# One mesh recipe (manual: 3 · Write each part): an even size over the whole square. It names
# no group, so it serves any component; the study's axis varies its `size` as
# `mesh:uniform:size`.

# the version of this file's format, which femkit raises when it changes how files of this kind are written: one of `2` (manual: 3 · Write each part)
schema = 2

# a line of your own about it, shown under its card's title on the page and whole in its details; femkit never writes it
# note = ""


# the largest element size anywhere: a length above 0
size = {value = 0.1, unit = "m"}

# the geometry order — how closely elements follow a curved surface, 2 bending them to it: one of `1`, `2`
order = 1

# how far each group's measure in the mesh may differ from its measure in the geometry, relative: a plain number, 0 or above
tolerance = 1e-9

# how fast the size grows away from a group of `sizes`: the size added per unit of distance, a plain number above 0; required with `sizes`
# growth = 0.5

# the smallest quality an element may have, by its signed inverse condition number, at most 1; unset, only an inverted element, below 0, is refused
# quality = 0.3

# a finer size on and near named groups, keyed by the group: each a length above 0
# [sizes]
# left = {value = 0.02, unit = "m"}
```

- `size`: the largest element anywhere.
- `order`: 1 for straight-sided elements, 2 for elements bent to follow a
  curved surface.
- `tolerance`: how closely each group's length, area or volume in the mesh
  must match the geometry's.
- `[sizes]` with `growth`: a finer size on and near named groups, and how
  fast the size grows away from them.
- `quality`: the worst element shape accepted, measured by Gmsh's *signed
  inverse condition number*: 1 for a perfectly shaped element, near 0 for one
  squashed flat, and below 0 for an *inverted* element — one folded inside
  out, its corners in the wrong order, which no solver can use. Left unset,
  only an inverted element is refused.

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

Each engine's plan says how it makes a curved mesh, and which of the
recipe's values it applies exactly:

- **Elmer** meshes your geometry with Gmsh, at the recipe's order, curved
  at order 2, and ElmerGrid turns that mesh into Elmer's own, keeping its
  curved elements. A component whose script writes its own mesh (above)
  takes it on unchanged instead, then ElmerGrid's conversion.
- **NGSolve** bends its elements using the shape behind the mesh, so its
  plan meshes your geometry with its own mesher, Netgen; it is not built
  yet ([plan](../plans/plan.md) § 4, T, slice 2; the reasons:
  [ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)).

The engine's plan meshes with it (chapter 7); the recipe is checked first. A
misspelled key:

<!-- edit ~/femkit-projects/square/mesh/uniform.toml -->
```diff
 # the largest element size anywhere: a length above 0
-size = {value = 0.1, unit = "m"}
+szie = {value = 0.1, unit = "m"}
```

```console
$ femkit project check --project square
[project check] square: 1 error, 2 notes; the first is the next step
  section      part                            file                                             state       engines that can solve it
  Definitions  project                         project.toml                                     complete
  Definitions  material:vacuum                 materials/vacuum/material.toml                   complete
  Component    component:square                components/square/component.toml                 complete
  Physics      physics:electrostatics          physics/electrostatics.toml                      complete
  Mesh         mesh:uniform                    mesh/uniform.toml                                unloadable
  Study        study:potential_distribution    studies/potential_distribution.toml              unchecked
  Results      observables:midpoint_potential  observables/midpoint_potential/observables.toml  complete
  x `szie` is no key here; did you mean `size`?
      mesh/uniform.toml, line 13: szie
      one of: size, sizes, note, quality, growth
  - what the study pairs with `mesh:uniform` is checked once that file loads
      studies/potential_distribution.toml, line 19: mesh
  - whether `left`, `right` and `sides` are each an outer boundary is checked once the geometry of `square` is built
      studies/potential_distribution.toml, line 16: component
```

A key femkit does not know makes the file unreadable — its state is
`unloadable` — so `one of:` lists the keys it does know, and what the study
pairs with the recipe waits, in a second note, until the file reads. Put it
back:

<!-- edit ~/femkit-projects/square/mesh/uniform.toml -->
```diff
 # the largest element size anywhere: a length above 0
-szie = {value = 0.1, unit = "m"}
+size = {value = 0.1, unit = "m"}
```

Its keys: the `Recipe` table of the
[parts reference](../reference/parts.md).

## A study — `studies/<name>.toml`

A study puts the parts together: it pairs one component with the physics
of each step and a mesh recipe, and says how the equations are solved and
what varies. It names no solver — the **engine**: you choose the one that
solves it when you prep it (below):

```console
$ cat ~/femkit-projects/square/studies/potential_distribution.toml
# The potential's distribution across the square (manual: 3 · Write each part): it pairs the
# square with the physics and a mesh recipe, and holds everything that is not the physics. It names
# no engine: the engine that solves it is chosen when it is prepped — `femkit study prep
# potential_distribution --engine elmer` — and that engine's plan meshes it, solves it and reads its
# solution. Its one axis refines the mesh: `study prep` writes one case per size. Its three jobs —
# meshing, solving, observing — each ask one core, a short wall and modest memory, ample for the
# square's small 2-D meshes.

# the version of this file's format, which femkit raises when it changes how files of this kind are written: one of `2` (manual: 3 · Write each part)
schema = 2

# a line of your own about it, shown under its card's title on the page and whole in its details; femkit never writes it
# note = ""

# the component it solves, by name
component = "square"

# the mesh recipe it meshes with, by name: what mesh is wanted, naming no mesher, which the engine chosen to solve the study meshes its own way
mesh = "uniform"

# the units values are shown in: each value in the first listed unit of its dimension, else in SI units, angles in degrees
display = ["m", "V", "V/m"]

# its steps, by name: each solves its physics as a kind of calculation, after any step it takes from; the order they are written in means nothing; one step for now, several in one study not built yet (manual: 3 · Write each part)
[steps]

[steps.potential]
# the physics it solves, by name
physics = "electrostatics"
# the kind of calculation, which the physics' formulation must support: one of `stationary` (manual: 3 · Write each part)
kind = "stationary"
# when several physics are solved in turn, what it takes from a step that runs before it — a heat step taking an optics step's absorbed power, say: each by what it is to its own physics, then the step's name and a quantity that step derives; not built yet, since a study solves one step until several are
# takes_from = { heat_source = "optics.absorbed_power_density" }

# how the equations are discretized and solved — the finite element and the linear solver — the same whatever the engine (manual: 3 · Write each part)
[numerics]

# the finite element
[numerics.element]
# the element family: one of `lagrange`, `nedelec`
family = "lagrange"
# its polynomial degree: a whole number, 1 or more
degree = 1

# the linear solver
[numerics.solver]
# how the linear system is solved, exactly or to a tolerance: one of `direct`, `iterative`
kind = "direct"
# the relative tolerance an iterative solver stops at: a plain number; required with `iterative`
# tolerance = 1e-10

# what varies, each axis keyed by the address of what it varies — a definition written as its value, `project:definitions.side`; a value of the mesh recipe, `mesh:uniform:size`; a numerics field; or a material's dataset — every axis crossed with every other, but those a group steps together, which cross as one; a value one formula gives is that formula, not an axis (manual: 3 · Write each part)
[axes]

# the recipe's size, halved twice
[axes."mesh:uniform:size"]
# why it varies: one of `numerical convergence`, `geometry convergence`, `physical sweep`
class = "numerical convergence"
# its values, in order: plain numbers — in its `unit` where what it varies has one — or, for a material's dataset, each dataset by its name
values = [0.1, 0.05, 0.025]
# the unit its values are in, where what it varies has one: a unit of its dimension
unit = "m"

# groups of axes that step together, each by its name: the n-th case takes each one's n-th value — for values no formula relates, such as each sample's measured sizes (manual: 3 · Write each part)
# [together]

# [together.samples]
# the address of each axis of the study it steps together, two or more, of one class, with as many values each
# axes = ["project:definitions.side", "project:definitions.bias"]
# why their values belong together, in a sentence
# reason = "each square as built, with the bias it was measured at"

# when what is crossed holds axes of more than one class: every axis, and why their full product is needed
# [crossing]
# the address of every axis of the study
# axes = ["mesh:uniform:size", "project:definitions.bias"]
# why the full product is needed, in a sentence
# reason = "the centre must hold half the bias at every size, whatever the bias"

# what belongs to the solve, whatever engine solves it: the resources of the job that solves its cases (manual: 3 · Write each part)
[solve]

# the resources of the job that solves the study's cases, each in turn within it, stated, never derived (manual: 3 · Write each part)
[solve.resources]
# MPI ranks
ranks = 1
# threads per rank
threads = 1
# GPUs per node, a count; 0 states that none is used
gpus = 0
# wall time, `[D-]HH:MM:SS`; read on a machine with a scheduler
wall = "00:10:00"
# memory per node, a whole number with `K`, `M`, `G`, `T` or `P`; read on a machine with a scheduler
memory = "2G"
# the queue, on a machine with a scheduler
# partition = "batch"
# the quality of service, where the record lists one
# qos = "normal"

# the job that makes its geometries and meshes: its resources alone (manual: 3 · Write each part)
[meshing]

# the resources of the job that makes the study's geometries and meshes, each in turn within it, stated, never derived (manual: 3 · Write each part)
[meshing.resources]
# MPI ranks
ranks = 1
# threads per rank
threads = 1
# GPUs per node, a count; 0 states that none is used
gpus = 0
# wall time, `[D-]HH:MM:SS`; read on a machine with a scheduler
wall = "00:05:00"
# memory per node, a whole number with `K`, `M`, `G`, `T` or `P`; read on a machine with a scheduler
memory = "1G"
# the queue, on a machine with a scheduler
# partition = "batch"
# the quality of service, where the record lists one
# qos = "normal"

# the job that computes its observables, where an observables part reads it: its resources alone (manual: 3 · Write each part)
[observe]

# the resources of the job that computes the study's observables, each stage in turn within it, stated, never derived (manual: 3 · Write each part)
[observe.resources]
# MPI ranks
ranks = 1
# threads per rank
threads = 1
# GPUs per node, a count; 0 states that none is used
gpus = 0
# wall time, `[D-]HH:MM:SS`; read on a machine with a scheduler
wall = "00:05:00"
# memory per node, a whole number with `K`, `M`, `G`, `T` or `P`; read on a machine with a scheduler
memory = "1G"
# the queue, on a machine with a scheduler
# partition = "batch"
# the quality of service, where the record lists one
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
  error.
- `[numerics]`: the finite element — its family and polynomial degree — and
  the linear solver, the same whatever the engine.
- `[axes]`: what varies, each axis named by what it varies — its
  **address**, in the file's comments: the kind of file, its name, and the
  key, `mesh:uniform:size` being `size` in the mesh recipe `uniform`, and
  `project:definitions.bias` the definition `bias` of the project file. Each
  axis has its values and its reason — its `class`: `numerical
  convergence`, `geometry convergence` or `physical sweep`.
- `[crossing]`: when the axes have more than one reason, every axis and why
  all their combinations are needed.
- `[solve]`: what belongs to the solve, whatever engine solves it:
  `resources`, the MPI ranks, threads, GPUs, time and memory of the job that
  solves the study's cases (chapter 7), each solve in turn within it — a
  GPU asked for there means the engine's GPU build, such as `elmer-cuda`.
  What only one engine has — its own options — will go under that engine's
  name, `[solve.elmer]`, and apply only when it solves; that is not built
  yet.
- `[meshing]`: `resources` alone, the job that makes the study's geometries
  and meshes (chapter 7), each step of it one process — so it asks for one
  core and far less time than a solve.
- `[observe]`: `resources` alone, the job that computes the study's
  observables in the engine chosen (chapter 7) — the engine's read of each
  solve, then each observables part's functions, each one process. A study
  an observables part reads must state it: one that does not is an error,
  at the study, naming the part.

A kind of calculation the physics does not have:

<!-- edit ~/femkit-projects/square/studies/potential_distribution.toml -->
```diff
 # the kind of calculation, which the physics' formulation must support: one of `stationary` (manual: 3 · Write each part)
-kind = "stationary"
+kind = "static"
```

```console
$ femkit project check --project square
[project check] square: 1 error, 1 note; the first is the next step
  section      part                            file                                             state     engines that can solve it
  Definitions  project                         project.toml                                     complete
  Definitions  material:vacuum                 materials/vacuum/material.toml                   complete
  Component    component:square                components/square/component.toml                 complete
  Physics      physics:electrostatics          physics/electrostatics.toml                      complete
  Mesh         mesh:uniform                    mesh/uniform.toml                                complete
  Study        study:potential_distribution    studies/potential_distribution.toml              errors    elmer
  Results      observables:midpoint_potential  observables/midpoint_potential/observables.toml  complete
  x electrostatics does not support the `static` kind of calculation
      studies/potential_distribution.toml, line 31: steps.potential.kind
      one of: "stationary"
  - whether `left`, `right` and `sides` are each an outer boundary is checked once the geometry of `square` is built
      studies/potential_distribution.toml, line 16: component
```

<!-- edit ~/femkit-projects/square/studies/potential_distribution.toml -->
```diff
 # the kind of calculation, which the physics' formulation must support: one of `stationary` (manual: 3 · Write each part)
-kind = "static"
+kind = "stationary"
```

### The engine — chosen when you prep it

The engine is no part of the study: it is the solver you choose when you
prep the study, `femkit study prep potential_distribution --engine elmer`
(chapter 5), and you may choose another at any time. The geometry is built once, in `gmsh`,
for every engine; what comes after it is the engine's own, as its **plan**
says — Elmer's meshes the geometry with Gmsh, turns that mesh into its own
with ElmerGrid, solves, and reads its solution into the form every engine
gives, from which `postprocess` computes your observables. Each engine's
stages are kept apart, so solving in a second engine never touches the
first one's. Today Elmer is the engine femkit solves with; NGSolve's plan
comes next.

`project check` shows, for each study, the engines that can solve it: those
whose plan makes the mesh the study's recipe asks for, at each geometry
order its cases have:

```console
$ femkit project check --project square
[project check] square: every part loads and checks; 1 note
  section      part                            file                                             state      engines that can solve it
  Definitions  project                         project.toml                                     complete
  Definitions  material:vacuum                 materials/vacuum/material.toml                   complete
  Component    component:square                components/square/component.toml                 complete
  Physics      physics:electrostatics          physics/electrostatics.toml                      complete
  Mesh         mesh:uniform                    mesh/uniform.toml                                complete
  Study        study:potential_distribution    studies/potential_distribution.toml              unchecked  elmer
  Results      observables:midpoint_potential  observables/midpoint_potential/observables.toml  complete
  - whether `left`, `right` and `sides` are each an outer boundary is checked once the geometry of `square` is built
      studies/potential_distribution.toml, line 16: component
next -- what the parts' states allow:
    femkit study prep --project square potential_distribution --engine ENGINE   # make its cases, each stage the engine composes, and the jobs that run them
```

A study file that names an engine is told where the engine is chosen:

<!-- edit ~/femkit-projects/square/studies/potential_distribution.toml -->
```diff
 # the component it solves, by name
 component = "square"
+engine = "elmer"
```

```console
$ femkit project check --project square
[project check] square: 1 error; the first is the next step
  section      part                            file                                             state       engines that can solve it
  Definitions  project                         project.toml                                     complete
  Definitions  material:vacuum                 materials/vacuum/material.toml                   complete
  Component    component:square                components/square/component.toml                 complete
  Physics      physics:electrostatics          physics/electrostatics.toml                      complete
  Mesh         mesh:uniform                    mesh/uniform.toml                                complete
  Study        study:potential_distribution    studies/potential_distribution.toml              unloadable
  Results      observables:midpoint_potential  observables/midpoint_potential/observables.toml  complete
  x `engine` is no key here: the engine is chosen when the study is solved, `femkit study prep STUDY --engine ENGINE`
      studies/potential_distribution.toml, line 17: engine
```

<!-- edit ~/femkit-projects/square/studies/potential_distribution.toml -->
```diff
 # the component it solves, by name
 component = "square"
-engine = "elmer"
```

Chapter 5 is about studies, their axes, and the calculations they make. A
study's keys: the `Study`, `Step`, `Numerics`, `Element`, `Solver`, `Axis`,
`Together`, `Crossing`, `Solve`, `Meshing`, `Observe` and `Resources` tables
of the [parts reference](../reference/parts.md).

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
# The potential at three points of the slab, each halfway up (manual: 3 · Write each part;
# docs/science/electrostatics.md § 9.1): halfway through each layer and on the interface between
# them, each computed by its function in observe.py beside this file, from the solve's output of
# the study's case. Its functions read no solve's output yet, so no value is computed yet. The
# formulation's reference values name them.

# the version of this file's format, which femkit raises when it changes how files of this kind are written: one of `2` (manual: 3 · Write each part)
schema = 2

# a line of your own about it, shown under its card's title on the page and whole in its details; femkit never writes it
# note = ""

# the studies it reads, by name: any whose components promise the groups it takes (manual: 3 · Write each part)
studies = ["potential_distribution"]

# its observables, by name, unique across the parts reading one study: each computed by its function (manual: 3 · Write each part)
[observables]

# the potential halfway through the first layer
[observables.potential_low]
# the name of its function in the part's `observe.py`: it takes one argument, `case`, and returns a number of its type, or an xarray DataArray of it over its `dims`, in SI units
function = "potential_low"
# the number's type: an `int` a whole number, a `float` a 64-bit double, a `complex` a pair of them: one of `int`, `float`, `complex`
type = "float"
# its unit: a unit femkit reads, or a product of them — `nm`, `F/m`, `C^2/(N m^2)` — and `1` for a plain number, an `int`'s alone
unit = "V"
# for an array, each of its dimensions by name, with the unit of its coordinate — `{ x = "nm" }`, a profile along a line; none: one number
# dims = { x = "m" }

# what its function reads of the case beside its solve's run: definitions, groups, standard forms
[observables.potential_low.takes]
# the project's definitions it reads, by name, each at the case's point, in SI units, as `case.defs.<name>`
definitions = ["interface", "height"]
# groups of the components of the studies it reads, by name, each as the built geometry holds it, with its regions in the case's mesh, as `case.groups.<name>`
# groups = ["low"]
# the standard forms of its solve's output it reads, each by its artifact type — `form/nodes`, the solve's values at its nodes, which every engine's parser gives — as `case.forms["form/nodes"]` (manual: 3 · Write each part)
# forms = ["form/nodes"]

# the potential on the interface
[observables.potential_middle]
# the name of its function in the part's `observe.py`: it takes one argument, `case`, and returns a number of its type, or an xarray DataArray of it over its `dims`, in SI units
function = "potential_middle"
# the number's type: an `int` a whole number, a `float` a 64-bit double, a `complex` a pair of them: one of `int`, `float`, `complex`
type = "float"
# its unit: a unit femkit reads, or a product of them — `nm`, `F/m`, `C^2/(N m^2)` — and `1` for a plain number, an `int`'s alone
unit = "V"
# for an array, each of its dimensions by name, with the unit of its coordinate — `{ x = "nm" }`, a profile along a line; none: one number
# dims = { x = "m" }

# what its function reads of the case beside its solve's run: definitions, groups, standard forms
[observables.potential_middle.takes]
# the project's definitions it reads, by name, each at the case's point, in SI units, as `case.defs.<name>`
definitions = ["interface", "height"]
# groups of the components of the studies it reads, by name, each as the built geometry holds it, with its regions in the case's mesh, as `case.groups.<name>`
# groups = ["low"]
# the standard forms of its solve's output it reads, each by its artifact type — `form/nodes`, the solve's values at its nodes, which every engine's parser gives — as `case.forms["form/nodes"]` (manual: 3 · Write each part)
# forms = ["form/nodes"]

# the potential halfway through the second layer
[observables.potential_high]
# the name of its function in the part's `observe.py`: it takes one argument, `case`, and returns a number of its type, or an xarray DataArray of it over its `dims`, in SI units
function = "potential_high"
# the number's type: an `int` a whole number, a `float` a 64-bit double, a `complex` a pair of them: one of `int`, `float`, `complex`
type = "float"
# its unit: a unit femkit reads, or a product of them — `nm`, `F/m`, `C^2/(N m^2)` — and `1` for a plain number, an `int`'s alone
unit = "V"
# for an array, each of its dimensions by name, with the unit of its coordinate — `{ x = "nm" }`, a profile along a line; none: one number
# dims = { x = "m" }

# what its function reads of the case beside its solve's run: definitions, groups, standard forms
[observables.potential_high.takes]
# the project's definitions it reads, by name, each at the case's point, in SI units, as `case.defs.<name>`
definitions = ["interface", "length", "height"]
# groups of the components of the studies it reads, by name, each as the built geometry holds it, with its regions in the case's mesh, as `case.groups.<name>`
# groups = ["low"]
# the standard forms of its solve's output it reads, each by its artifact type — `form/nodes`, the solve's values at its nodes, which every engine's parser gives — as `case.forms["form/nodes"]` (manual: 3 · Write each part)
# forms = ["form/nodes"]
```

```console
$ cat ~/femkit-projects/layers/observables/layer_energies/observables.toml
# The field's energy stored in each layer of the slab, per metre of depth (manual: 3 · Write each
# part; docs/science/electrostatics.md § 9.1): each computed by its function in observe.py beside
# this file, from the solve's output of the study's case. Its functions read no solve's output
# yet, so no value is computed yet. The formulation's reference values name them.

# the version of this file's format, which femkit raises when it changes how files of this kind are written: one of `2` (manual: 3 · Write each part)
schema = 2

# a line of your own about it, shown under its card's title on the page and whole in its details; femkit never writes it
# note = ""

# the studies it reads, by name: any whose components promise the groups it takes (manual: 3 · Write each part)
studies = ["potential_distribution"]

# its observables, by name, unique across the parts reading one study: each computed by its function (manual: 3 · Write each part)
[observables]

# the field's energy in the first layer, per metre of depth
[observables.energy_low]
# the name of its function in the part's `observe.py`: it takes one argument, `case`, and returns a number of its type, or an xarray DataArray of it over its `dims`, in SI units
function = "energy_low"
# the number's type: an `int` a whole number, a `float` a 64-bit double, a `complex` a pair of them: one of `int`, `float`, `complex`
type = "float"
# its unit: a unit femkit reads, or a product of them — `nm`, `F/m`, `C^2/(N m^2)` — and `1` for a plain number, an `int`'s alone
unit = "J/m"
# for an array, each of its dimensions by name, with the unit of its coordinate — `{ x = "nm" }`, a profile along a line; none: one number
# dims = { x = "m" }

# what its function reads of the case beside its solve's run: definitions, groups, standard forms
[observables.energy_low.takes]
# the project's definitions it reads, by name, each at the case's point, in SI units, as `case.defs.<name>`
# definitions = ["interface"]
# groups of the components of the studies it reads, by name, each as the built geometry holds it, with its regions in the case's mesh, as `case.groups.<name>`
groups = ["low"]
# the standard forms of its solve's output it reads, each by its artifact type — `form/nodes`, the solve's values at its nodes, which every engine's parser gives — as `case.forms["form/nodes"]` (manual: 3 · Write each part)
# forms = ["form/nodes"]

# the field's energy in the second layer, per metre of depth
[observables.energy_high]
# the name of its function in the part's `observe.py`: it takes one argument, `case`, and returns a number of its type, or an xarray DataArray of it over its `dims`, in SI units
function = "energy_high"
# the number's type: an `int` a whole number, a `float` a 64-bit double, a `complex` a pair of them: one of `int`, `float`, `complex`
type = "float"
# its unit: a unit femkit reads, or a product of them — `nm`, `F/m`, `C^2/(N m^2)` — and `1` for a plain number, an `int`'s alone
unit = "J/m"
# for an array, each of its dimensions by name, with the unit of its coordinate — `{ x = "nm" }`, a profile along a line; none: one number
# dims = { x = "m" }

# what its function reads of the case beside its solve's run: definitions, groups, standard forms
[observables.energy_high.takes]
# the project's definitions it reads, by name, each at the case's point, in SI units, as `case.defs.<name>`
# definitions = ["interface"]
# groups of the components of the studies it reads, by name, each as the built geometry holds it, with its regions in the case's mesh, as `case.groups.<name>`
groups = ["high"]
# the standard forms of its solve's output it reads, each by its artifact type — `form/nodes`, the solve's values at its nodes, which every engine's parser gives — as `case.forms["form/nodes"]` (manual: 3 · Write each part)
# forms = ["form/nodes"]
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
  - `[observables.<name>.takes]`: what its function uses of the case —
    `definitions`, the project's definitions by name; `groups`, groups of
    the components of the studies it reads; and `forms`, the forms of the
    solve's output it reads, `form/nodes` — the solution at the mesh's
    nodes, the same whatever engine solved it.

```console
$ cat ~/femkit-projects/layers/observables/layer_potentials/observe.py
# The functions that compute this part's observables (manual: 3 · Write each part). Each takes
# one argument, `case` — the folder of the case's finished solve run, `case.run`; the definitions
# its `takes` names, `case.defs.<name>`, in SI units; the groups it names, `case.groups.<name>`,
# each with its regions in the case's mesh; the study and the engine whose solve it reads,
# `case.study` and `case.engine` — and returns a number of its type, in SI units. This file holds
# functions alone. femkit runs it after each case's solve, in its postprocess environment, as a
# stage of its own. Reading the potential from the solve's output is not written here yet, so
# each function says what it would read and computes nothing.


def potential_low(case):
    """The potential halfway through the first layer, halfway up."""
    x, y = case.defs.interface / 2, case.defs.height / 2          # in metres
    raise NotImplementedError(f"the potential at ({x} m, {y} m) is read from the solve's output, which this function does not read yet")


def potential_middle(case):
    """The potential on the interface, halfway up."""
    x, y = case.defs.interface, case.defs.height / 2              # in metres
    raise NotImplementedError(f"the potential at ({x} m, {y} m) is read from the solve's output, which this function does not read yet")


def potential_high(case):
    """The potential halfway through the second layer, halfway up."""
    x, y = (case.defs.interface + case.defs.length) / 2, case.defs.height / 2   # in metres
    raise NotImplementedError(f"the potential at ({x} m, {y} m) is read from the solve's output, which this function does not read yet")
```

```console
$ cat ~/femkit-projects/layers/observables/layer_energies/observe.py
# The functions that compute this part's observables (manual: 3 · Write each part). Each takes
# one argument, `case` — the folder of the case's finished solve run, `case.run`; the definitions
# its `takes` names, `case.defs.<name>`, in SI units; the groups it names, `case.groups.<name>`,
# each with its regions in the case's mesh; the study and the engine whose solve it reads,
# `case.study` and `case.engine` — and returns a number of its type, in SI units. This file holds
# functions alone. femkit runs it after each case's solve, in its postprocess environment, as a
# stage of its own. Reading each layer's energy from the solve's output is not written here yet,
# so each function says what it would read and computes nothing.


def energy_low(case):
    """The field's energy in the first layer, per metre of depth."""
    regions = case.groups.low.regions                             # the engine's own IDs of `low` in the case's mesh
    raise NotImplementedError(f"the energy in the regions {regions} is read from the solve's output, which this function does not read yet")


def energy_high(case):
    """The field's energy in the second layer, per metre of depth."""
    regions = case.groups.high.regions                            # the engine's own IDs of `high` in the case's mesh
    raise NotImplementedError(f"the energy in the regions {regions} is read from the solve's output, which this function does not read yet")
```

Each function takes one argument, `case`, which holds what its `takes`
names and where the solution is:

- `case.run`: the folder of the case's finished solve, a Python
  `pathlib.Path`, holding what its engine wrote, which your function reads
  as it likes — the files are the engine's, and femkit reads none of them;
- `case.defs.<name>`: each definition its `takes.definitions` names, at the
  case's values, in SI units, as `definitions.py` reads `defs.<name>` — a
  plain number;
- `case.groups.<name>`: each group its `takes.groups` names: `.regions`,
  the engine's own numbers for it in that case's mesh, a list of whole
  numbers, and `.place`, where it lies — a body, a boundary, an interface —
  as the built geometry holds it;
- `case.forms["form/nodes"]`: for a function whose `takes.forms` names it,
  the file of the solution at the mesh's nodes — each node's `x`, `y` (and
  in 3-D `z`) in metres and the field by its physics' name, `potential` —
  which xarray opens;
- `case.study`, `case.engine`: the study, and the engine whose solve it
  reads, by their names.

`takes` is all a function may read of `case`: a function — or one it calls,
handing it `case` — that reads a definition or a group its `takes` does not
name is an error, said before anything runs.

It returns a number of its type in SI units, or an xarray DataArray over its
`dims`; femkit checks what it returns against what `observables.toml`
declares. `observe.py` holds imports and functions alone, and may import what
`postprocess` holds — numpy, scipy, matplotlib, netCDF4, xarray and meshio —
and the packages its project names in `[postprocess]` (above). `project
check` reads it without running it. Its functions run after each case's
solve, in a stage of their own (chapter 7), and read what `takes` gives
them — the definitions, the groups with their regions, and the standard
forms of the solve's output: `form/nodes`, the solution at the mesh's
nodes, which every engine's parser gives, so one `observe.py` serves every
engine. The Laplace template's `potential_centre` reads the potential at
the square's centre from it, interpolating between the nodes; this
template's functions say, in one line, what they would read, computing
nothing yet.

A function `observe.py` does not have:

<!-- edit ~/femkit-projects/layers/observables/layer_energies/observables.toml -->
```diff
 # the field's energy in the first layer, per metre of depth
 [observables.energy_low]
 # the name of its function in the part's `observe.py`: it takes one argument, `case`, and returns a number of its type, or an xarray DataArray of it over its `dims`, in SI units
-function = "energy_low"
+function = "energy_lwo"
```

```console
$ femkit project check --project layers
[project check] layers: 1 error, 1 note; the first is the next step
  section      part                          file                                           state      engines that can solve it
  Definitions  project                       project.toml                                   complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           complete
  Component    component:slab                components/slab/component.toml                 complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              complete
  Study        study:potential_distribution  studies/potential_distribution.toml            unchecked  elmer
  Results      observables:layer_energies    observables/layer_energies/observables.toml    errors
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  complete
  x observe.py has no function `energy_lwo`; did you mean `energy_low`?
      observables/layer_energies/observables.toml, line 21: observables.energy_low.function
      one of: "energy_high", "energy_low"
  - whether `left`, `right` and `sides` are each an outer boundary, and `middle` an interface, is checked once the geometry of `slab` is built
      studies/potential_distribution.toml, line 16: component
```

<!-- edit ~/femkit-projects/layers/observables/layer_energies/observables.toml -->
```diff
 # the field's energy in the first layer, per metre of depth
 [observables.energy_low]
 # the name of its function in the part's `observe.py`: it takes one argument, `case`, and returns a number of its type, or an xarray DataArray of it over its `dims`, in SI units
-function = "energy_lwo"
+function = "energy_low"
```

A function reading what its `takes` does not name — the slab's length, here,
where its height was meant:

<!-- edit ~/femkit-projects/layers/observables/layer_potentials/observe.py -->
```diff
 def potential_middle(case):
     """The potential on the interface, halfway up."""
-    x, y = case.defs.interface, case.defs.height / 2              # in metres
+    x, y = case.defs.interface, case.defs.length / 2              # in metres
```

```console
$ femkit project check --project layers
[project check] layers: 1 error, 1 note; the first is the next step
  section      part                          file                                           state      engines that can solve it
  Definitions  project                       project.toml                                   complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           complete
  Component    component:slab                components/slab/component.toml                 complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              complete
  Study        study:potential_distribution  studies/potential_distribution.toml            unchecked  elmer
  Results      observables:layer_energies    observables/layer_energies/observables.toml    complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  errors
  x `potential_middle` reads `case.defs.length` (observe.py, line 19), and its `takes.definitions` names no `length`: what a function reads of the case is what its `takes` lists
      observables/layer_potentials/observables.toml, line 53: observables.potential_middle.takes.definitions
  - whether `left`, `right` and `sides` are each an outer boundary, and `middle` an interface, is checked once the geometry of `slab` is built
      studies/potential_distribution.toml, line 16: component
```

Its `takes` names what it reads; here the function should read the height:

<!-- edit ~/femkit-projects/layers/observables/layer_potentials/observe.py -->
```diff
 def potential_middle(case):
     """The potential on the interface, halfway up."""
-    x, y = case.defs.interface, case.defs.length / 2              # in metres
+    x, y = case.defs.interface, case.defs.height / 2              # in metres
```

An import of what `postprocess` does not hold, which no machine would have:

<!-- edit ~/femkit-projects/layers/observables/layer_potentials/observe.py -->
```diff
 # each function says what it would read and computes nothing.
+
+import skimage
```

```console
$ femkit project check --project layers
[project check] layers: 1 error, 1 note; the first is the next step
  section      part                          file                                           state      engines that can solve it
  Definitions  project                       project.toml                                   complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           complete
  Component    component:slab                components/slab/component.toml                 complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              complete
  Study        study:potential_distribution  studies/potential_distribution.toml            unchecked  elmer
  Results      observables:layer_energies    observables/layer_energies/observables.toml    complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  errors
  x observe.py imports `skimage`, and may import only the modules matplotlib, meshio, netCDF4, numpy, scipy, xarray; to import it, add its conda package to the project file's `[postprocess] packages`: `packages = ["skimage"]`, or `{ conda = "NAME", module = "skimage" }` in that list where its conda name differs
      observables/layer_potentials/observe.py, line 10
  - whether `left`, `right` and `sides` are each an outer boundary, and `middle` an interface, is checked once the geometry of `slab` is built
      studies/potential_distribution.toml, line 16: component
```

As the finding says, named in the project file — here by its conda name,
`scikit-image`, with the name it is imported by — it is one the project
brings, and each machine installs it into `postprocess` (chapter 1):

<!-- edit ~/femkit-projects/layers/project.toml -->
```diff
 # what the project's observables scripts need beyond femkit's `postprocess` environment, so a copy of the project carries it (manual: 3 · Write each part)
-# [postprocess]
+[postprocess]
 # the conda packages its scripts import beyond what femkit's `postprocess` environment holds, each installed into it on every machine: a package by its name, which a script imports by that name, or `{ conda = "scikit-image", module = "skimage" }` for one it imports by another
-# packages = ["pint"]
+packages = [{ conda = "scikit-image", module = "skimage" }]
```

```console
$ femkit project check --project layers
[project check] layers: every part loads and checks; 1 note
  section      part                          file                                           state      engines that can solve it
  Definitions  project                       project.toml                                   complete
  Definitions  material:dielectric_1         materials/dielectric_1/material.toml           complete
  Definitions  material:dielectric_2         materials/dielectric_2/material.toml           complete
  Component    component:slab                components/slab/component.toml                 complete
  Physics      physics:electrostatics        physics/electrostatics.toml                    complete
  Mesh         mesh:uniform                  mesh/uniform.toml                              complete
  Study        study:potential_distribution  studies/potential_distribution.toml            unchecked  elmer
  Results      observables:layer_energies    observables/layer_energies/observables.toml    complete
  Results      observables:layer_potentials  observables/layer_potentials/observables.toml  complete
  - whether `left`, `right` and `sides` are each an outer boundary, and `middle` an interface, is checked once the geometry of `slab` is built
      studies/potential_distribution.toml, line 16: component
next -- what the parts' states allow:
    femkit study prep --project layers potential_distribution --engine ENGINE   # make its cases, each stage the engine composes, and the jobs that run them
```

Take both back out:

<!-- edit ~/femkit-projects/layers/observables/layer_potentials/observe.py -->
```diff
 # each function says what it would read and computes nothing.
-
-import skimage
```

<!-- edit ~/femkit-projects/layers/project.toml -->
```diff
 # what the project's observables scripts need beyond femkit's `postprocess` environment, so a copy of the project carries it (manual: 3 · Write each part)
-[postprocess]
+# [postprocess]
 # the conda packages its scripts import beyond what femkit's `postprocess` environment holds, each installed into it on every machine: a package by its name, which a script imports by that name, or `{ conda = "scikit-image", module = "skimage" }` for one it imports by another
-packages = [{ conda = "scikit-image", module = "skimage" }]
+# packages = ["pint"]
```

An observables part written as a single file, `observables/<name>.toml`, as
femkit once read it, is told that it is now a folder, and is not read.

Its keys: the `ObservablesPart`, `Observable` and `Takes` tables of the
[parts reference](../reference/parts.md).

## Your own files — `custom/`

Anything else you keep with a project — notes, plotting scripts, data —
goes in its `custom/` folder. femkit never reads it, copies it with the
project (chapter 2), and warns about a file anywhere else that is no part
(chapter 4).
