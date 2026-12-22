# Geometry contract — the script and its contract, the mesh recipes, the groups of a built geometry and each engine's mesh

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** this contract decides:

- what a component is;
- the geometry script, and the contract that wraps it;
- the mesh's check;
- mesh recipes, the mesh's engine-neutral description;
- what the groups of a built geometry are;
- groups that share a piece: which do, what a statement means on a shared
  piece, what each route's tools keep of one, and the checks of them;
- how each engine's route realises the mesh: its meshers, its
  conversions, how each recipe key maps onto their settings, and the report
  of each group's regions.

Other documents decide these:

- how a route composes the stages, and how they are declared, chained and
  run: [`workflow.md`](workflow.md) and [`jobs.md`](jobs.md);
- where these files sit: [`projects.md`](projects.md) § 2;
- the material assignment: [`materials.md`](materials.md) § 5;
- what a physics states on a group: [`models.md`](models.md) § 3.

The reasons are [ADR 0012](../decisions/0012-one-mesh-path.md) and
[ADR 0013](../decisions/0013-geometry-scripts.md).

## The short version

| rule | § |
|---|---|
| Geometry is the person's: a full, working Python script with Gmsh, written as they like. It reads its values through `defs`, which femkit hands it, and femkit names the file it writes ([`translation.md`](translation.md) § 9) | 2 |
| A **contract** wraps the script. It states the files the script reads, checked before it runs, and the outputs it promises, checked after. A mesh is among the outputs when the script meshes too | 3 |
| Downstream parts name only the **groups the contract promises**, so a pairing is checked before anything runs | 3 |
| The geometry and the mesh are phases of the structure. The stages that realise them for an engine are its route's. Each stage is a tool's program, wrapped by a contract ([`workflow.md`](workflow.md)) | 4 |
| Every mesh a mesher makes passes **one check**, whichever mesher made it: every promised group is in it by name, at its dimension, with elements. The mesher answers for the mesh's elements | 5 |
| A **mesh recipe** is an engine-neutral description: sizes, growth and order. It names no mesher. Each mesher's rows map each key onto its own settings, with the key's outcome. A key a route cannot honour exactly is a line with its note | 6 |
| A **group is its name and its dimension**. The built geometry's check finds each promised group there, at its dimension. Where an engine's input puts a group, on a body or a boundary, is read from its dimension. femkit never judges the geometry | 7 |
| **Groups may share a piece.** Which do is one fact, known once the geometry is built. On a shared piece a fixed value and a material's property are one value, and fluxes and sources add. What each converter keeps of a shared piece is declared as measured, and one that does not keep it stops at its own check. The groups check, before the engine, stops a solve that gives one piece two values, or leaves a body piece with no material. NGSolve takes a group as the union of its regions | 7.1 |
| **Each engine's route realises the mesh** its own best way: for Elmer, Gmsh's meshing and then ElmerGrid's conversion; for NGSolve, Netgen. Each is its own stage, wherever it runs, and an engine's meshes are its own. The stage that makes the engine's mesh writes a report of each group's regions, as the engine names them. That report is their one home. The solve's input names groups, so it waits on no meshing stage's run. Elmer's mesh is cut for several processes in the solve's own run | 8 |
| **Importing** a CAD file is a script whose input is the file, under the same contract | 9 |

```mermaid
flowchart LR
    I["definitions,<br/>input files"] --> G["geometry<br/>the person's script,<br/>one for every engine"]
    G --> O["the geometry:<br/>exact shapes +<br/>named groups"]
    G --> GJ["groups.json:<br/>each group's pieces,<br/>so which groups share one"]
    O --> M["mesh, by the engine's route —<br/>Elmer: Gmsh's meshing,<br/>then ElmerGrid's conversion;<br/>NGSolve: Netgen"]
    R["mesh recipe:<br/>what mesh is wanted"] --> M
    GJ --> M
    M --> N["the engine's mesh:<br/>the same groups, each whole +<br/>its report: each group's regions"]
    P["physics, materials,<br/>numerics"] --> C
    GJ --> C["the groups check,<br/>before the engine"]
    N --> C
    C --> S["solve<br/>the engine's run"]
    S --> E["results"]
```

The geometry, the mesh and the solve are each a stage of their own. The
stage that makes the engine's mesh checks that every group came through
whole, a piece two groups share among it. The groups check is the first
thing the solve's run does: it holds what the solve states on its groups
to the built geometry, so no piece reaches the engine with two values, and
no body without a material (§§ 7.1, 8).

## 1. A component

A component is one geometry. It has two files:

- its script, `components/<c>/geometry.py`;
- its contract, `components/<c>/component.toml`. The contract also holds
  the component's material assignment ([`materials.md`](materials.md) § 5).

A project may hold several components, such as a sharp-tipped bowtie, a
rounded one and a 2-D cross-section. A physics or a mesh recipe serves any
component that promises the groups it names
([`projects.md`](projects.md) § 3).

## 2. The script

The script is the person's. It is a full, working Python script that uses
Gmsh, written as they like. It may import the modules of the environment
it runs in, the packages and the zip modules its project holds, and the
standard library (below). femkit never generates or rewrites it. femkit
reads the script without running it, to find what it reads of `defs` and
what it imports ([`translation.md`](translation.md) § 9).

The script builds the shapes. It names the groups the rest of the project
needs, which Gmsh calls physical groups. Then it writes the geometry.
Meshing is the next phase, which each engine's route realises (§ 8). The
exception is a script that meshes too, because it makes a mesh a recipe
cannot state. Its contract then declares that mesh (§ 3), and every
engine's route starts from it.

- **Its name is fixed**: `components/<c>/geometry.py`, beside its contract
  ([`projects.md`](projects.md) § 2). So no file names it.
- **The hand-over.** The script is run as `python geometry.py OUTPUT
  [MESH]`. It runs in its geometry stage's run, in the environment the run
  layer's table names for the geometry ([`jobs.md`](jobs.md)). The files
  its contract declares lie beside it, at their paths from the component's
  folder (§ 3).
  - It reads its values through `defs`, `import project.definitions as
    defs`: a length as `defs.frame.<name>`, in the frame's unit, and an
    angle or a number as `defs.<name>`, an angle in degrees. Each length is
    the nearest double to the case's exact value, in the frame's unit, by
    the one step that turns an exact value into a double
    ([`core.md`](core.md) § 11, `Units.nearest`). Its stage's folder holds
    the values document prep wrote, the values it reads and no others
    ([`translation.md`](translation.md) § 9).
  - `OUTPUT` is the path of the file the script writes, with
    `gmsh.write(OUTPUT)`: `geometry.xao`. Its extension, and so its format,
    is femkit's choice (§ 10), never the script's.
  - `MESH` is given only when the contract declares a mesh. It is the path
    of the mesh the script writes, with `gmsh.write(MESH)`: `mesh.msh`,
    Gmsh's MSH 2.2 as text. The script first sets `Mesh.MshFileVersion` to
    2.2 and `Mesh.Binary` to 0.

  femkit runs the script through its program for a geometry script,
  `programs/runners/drawing.py`, from the zip ([`jobs.md`](jobs.md) § 1.1), which
  binds `project.definitions` to that document and runs the script as
  Python runs a file, its arguments `OUTPUT [MESH]`. A script that
  hard-codes every size reads nothing under `defs`. By hand,
  `python geometry.py OUTPUT [MESH]` does the same, with the module
  `project stubs` writes on Python's path ([`translation.md`](translation.md)
  § 9). femkit's templates are written to this hand-over.
- **What a script may import** is what its environment's definition lists
  under `modules` (`femkit/data/environments/gmsh.toml` for `gmsh`), the
  packages its project lists in its project file's `[packages]`, a zip
  module of its project's `modules/` folder ([`models.md`](models.md) § 2),
  `project.definitions` as `defs`, and any module of Python's standard
  library. Its imports are held as `observe.py`'s and `definitions.py`'s
  are, by the one static reader ([`models.md`](models.md) §§ 3, 5.2). An
  import of anything else is `bad-import`, a finding of `project check` at
  its line, before any job runs. The package is then added to the
  project's list, a conda or a pip package, or to the environment's
  definition. It is never installed into the environment by hand
  ([`envs.md`](envs.md) § 3.6).
- **Where a script starts.** A new component starts from one in femkit's
  project templates ([`projects.md`](projects.md) § 7): the Laplace
  square's rectangle, or the layered capacitor's two layers. A test runs
  each, so none goes stale. A geometry chapter of the manual is not written
  yet (plan § 4, T). It is to hold worked examples, each run by a test:
  - naming faces again after a split;
  - a finer size near a point;
  - a structured layer by extrusion;
  - a transfinite block;
  - a rounded tip;
  - a STEP file imported with its bodies' names.

  Until it is written, the manual's chapter 3 shows the script and its
  contract. Geometry is the person's work. femkit gives a start and the
  rules, nothing more.

## 3. The script's contract — `component.toml`

```toml
schema = 2                            # the shape this file is written in (models.md § 2)

[frame]
dimension = 3                         # 2, drawn in the x-y plane, or 3
unit = "nm"                           # every number the script writes, and every length handed to it

# [frame.symmetry]                    # for an axisymmetric 2-D physics:
# axis = "y"                          # the axis of revolution, `x` or `y`

[inputs.files]                        # files beside the script that it reads, by their path from this folder
# "tip_profile.csv" = "…"             # with its SHA-256

# [outputs]                           # only for a script that meshes too:
# mesh = { order = 2 }                # it writes MESH, at this geometry order; every engine's route starts from it

[groups]                              # the named groups it promises, each with its dimension
gold_left  = 3                        # a body
gold_right = 3
gap        = 3
water      = 3
outer      = 2                        # faces
tips       = 0                        # points: where the mesh must be fine
```

Whole contracts, each key with its help, are the templates' components
([`projects.md`](projects.md) § 7).

- **The frame** is the script's space.
  - Its `dimension` is the geometry's: 2, drawn in the x-y plane, or 3. A
    physics' meaning depends on it ([`models.md`](models.md) § 3), and so
    does where an engine's input puts each group (§ 7).
  - Its `unit` is the unit of every number the script writes, and of every
    length handed to it.
  - Its origin is where the script's coordinates are zero. Every point a
    physics gives, such as a source's phase reference, is measured from the
    origin of the component a study pairs it with. The point's lengths are
    converted to the frame's unit.
  - Its `symmetry` is for a 2-D geometry that a physics treats as
    axisymmetric, a physics whose `meaning` for 2-D is `axisymmetric`
    ([`models.md`](models.md) § 3). It names the axis of revolution, `x` or
    `y`, in the drawing's plane. A study that pairs such a physics with a
    frame that states no symmetry is a finding at the frame's `symmetry`
    ([`models.md`](models.md) § 5.1). An axis in a frame that is not 2-D is
    a finding.
  - The dimensions a frame may have are one list, `FRAMES` in
    `definitions/meshers.py`. The frame's schema reads it, and so does a
    mesher's `dimensions` ([`workflow.md`](workflow.md) § 2.3).

  Only the script's own numbers are bare. Every coordinate written anywhere
  else in a project is a length with its unit ([`models.md`](models.md)
  § 3).
- **The values it reads are definitions**
  ([ADR 0021](../decisions/0021-definitions.md)), computed ones included.
  femkit finds the definitions the script reads in its code
  ([`translation.md`](translation.md) § 9). They are taken from the case,
  which records each value it got. The script reads each length in the
  frame's unit, never in SI, because the drawing's tolerances are lengths in
  its own unit. A read naming no definition, or one the script cannot read,
  is a finding of `project check` at its line, before any job.
- **Inputs.**
  - `[inputs.files]` names each file the script reads, by its path from the
    component's folder, with its SHA-256. The path is made of steps of
    letters, digits, `.`, `_` and `-`. No step starts with `.` or `-`, and
    no step is `..`. The door forms the path
    ([`projects.md`](projects.md) § 6). A file whose digest differs is a
    finding, and its right value is the digest the file has now.
- **Groups.** `[groups]` names each group the script promises, with its
  dimension: the frame's for a body, one less for a face, 1 for an edge in
  3-D, and 0 for a point. A dimension below 0 or above the frame's is a
  finding at the group, `impossible-dimension`. Its choices are 0 to the
  frame's dimension.
- **A mesh.** `[outputs] mesh = { order = N }` says that the script meshes
  too. It writes `MESH` at geometry order `N`, which is 1 or 2, as a
  recipe's is (§ 6). Every promised group is a named group of that mesh.
  After the script runs, the check finds each promised group in the mesh.
  This declaration is the one home of the fact that the component's mesh is
  its script's. Every engine then starts its route from that mesh.
  The pass-through takes it on unchanged, under the mesh's check (§ 5), and
  its declared order is the mesh's ([`workflow.md`](workflow.md) § 2.3).
- **Before the script runs**, femkit checks that every declared file is
  there and matches its SHA-256, and that each definition the script reads
  exists and is read where the script can read it (§ 2). Otherwise the
  stage is refused, naming what is missing.
- **After it runs**, femkit checks three things:
  - the file femkit named exists;
  - every promised group is in it, with its dimension, and is not empty;
  - it holds nothing of a dimension above its frame's. This is a fact of
    the file against what its contract states: a file the contract calls
    2-D holds no volume.

  A group the script makes but does not promise is reported, and never
  used downstream.
- **Downstream reads only the contract.** A physics, a mesh recipe, an
  observables part and the material assignment may name only promised
  groups. So a study's pairing is checked from the contracts before
  anything runs ([`projects.md`](projects.md) § 3).
- **What a script reads beyond its declared files is not enforced.** A
  script can open any file the account can. femkit runs it with only its
  declared files beside it, and records their hashes.

## 4. The stages

The geometry and the mesh are phases of the calculation's structure. They
are the same for every engine. The stages that realise them are the
translation's. They are made when the study is consolidated for a chosen
engine ([`framework.md`](framework.md) § 7):

- one geometry stage, general, which every engine's route reads;
- the stages the engine's route composes for the mesh: a meshing, a
  conversion.

Each stage is a tool's program, wrapped by a contract:

- the geometry stage's contract is this document's § 3;
- a meshing stage's is the mesh's check (§ 5), with its mesher's
  definition;
- a conversion's is its converter's declaration (§ 8).

How the stages are composed, declared, named, chained and shown is
[`workflow.md`](workflow.md)'s. How each is written as a stage folder, put
in a job and run is [`jobs.md`](jobs.md)'s.

## 5. The mesh's check

Every stage whose tool is a mesher leaves its mesh with every promised group
as a named group of it. It also writes the region map, `regions.json`, in
one shape for every mesher. The region map gives each group's name, its
dimension and its number of elements.

The check is one program for every mesher (`femkit/programs/stages/`). It
reads the region map and the promised groups. It refuses the mesh, naming
the group, when a promised group:

- is missing from the region map;
- is there at another dimension;
- or holds no element.

Where its stage makes the engine's mesh and writes its report (§ 8), as
Netgen's does, the check also holds the report to the promised groups by the
same one rule (below), and records the report among the stage's outputs. A
group that holds in neither is named once. Where the mesher's declaration
states the words its tool writes when it gave up meshing, `gave_up`, as
Netgen's does, the check is handed the run's log and refuses the mesh
where the log holds a line that starts so, `gave-up`, with the tool's
lines as its reason (§ 8; [`workflow.md`](workflow.md) § 2.3). What a recipe's value may be is the recipe's check's (§ 6), before
anything runs.

femkit does not measure the mesh or judge its elements. The mesher answers
for its own mesh. The engine refuses a mesh it cannot use, in its own words
([ADR 0033](../decisions/0033-a-finding-is-a-fact.md)).

**A mesh's groups are held by one rule**, `programs/mesh_report.py`'s `held`,
over a region map or a report alike. It lies in the programs layer's first
level, where femkit's process and a run import it by one name
([`framework.md`](framework.md) § 1.1). The mesh's check runs it on the region map, and on the report
where its mesher makes the engine's mesh (above). A converter's check runs
it on its report. The geometry's check runs it on a mesh the script writes
(§ 3). Every group must be there, at its dimension where the document states
one, with at least one element, and with a region where the document names
them. With them, a converter's check holds its tool's `keeps_shared`: two
groups it keeps that share a piece at a level its tool does not keep a
shared piece at fail it (§ 7.1). The refusal names each group that is not. The report's check is needed
because a converter can drop a group's name silently (§ 8, measured
2026-11-25). A converter names its
check program by its path in `programs.toml`
([`workflow.md`](workflow.md) § 2.1). Every converter femkit ships names
`programs/stages/check_report.py`. That program holds the report by the one check,
and records the report as its stage's output, with the engine's mesh where
the conversion writes one. `readgmsh` writes none (§ 8).

A mesh depends on the geometry, the recipe and its mesher alone
([`workflow.md`](workflow.md) § 4). No observable and no physics changes
it.

## 6. Mesh recipes — `mesh/<recipe>.toml`

A recipe is the mesh's **engine-neutral description**. It says what mesh
is wanted, never how a tool makes it:

- the mesh's size over the whole geometry, and on named groups, the
  smallest where two meet;
- how fast elements grow away from a group;
- the **geometry order**: how closely elements follow a curved surface.

The geometry order lives here alone, since it changes the mesh itself. A
recipe names groups only, so it serves every component that promises them.
A point the mesh must contain is a point group the script promises (§ 3),
given a size in `sizes`. A recipe adds no geometry of its own.

**A recipe names no mesher** (the person, 2026-11-28: "on the flow chart,
this would be a high level description for the mesh (uniform etc) and these
options will be translated into actual operations at engine level";
[ADR 0027](../decisions/0027-the-translation.md) decision 1). A study pairs
a recipe with its component, and names no engine. An engine is chosen to
solve the study with `study prep --engine`. That engine's route then
realises the recipe as its best practice (§ 8): its meshers and
conversions, and how each key maps onto their settings. Before anything
runs, femkit checks that the route makes a mesh at each geometry order of
the study's cases. An engine whose route cannot do so refuses that prep,
with its error at the study's `mesh` ([`workflow.md`](workflow.md) § 2.2).

**A key a route does not honour exactly**, because the route's mesher
approximates it or does not take it, is a line with its outcome:
`approximated`, or `left_out` with its note ([`models.md`](models.md)
§ 6.2; [`translation.md`](translation.md) § 6.5). It is shown before
anything runs, and never dropped. At prep, a key the study sets that the
case's route does not take, or takes another way, is said as a note on
its line, never a refusal ([`models.md`](models.md) § 7).

Each engine meshes its own way, so the two engines' meshes of one case
differ. Their solves are compared as results at the same case
([`models.md`](models.md) § 10.1). A file that writes `mesher` does not
load: it is an unknown key, refused at the key ([`core.md`](core.md) § 2),
as a study's `engine` is.

Its keys are `size`, `order`, `sizes` and `growth`. Each key's type, its
default and what it holds are the `Recipe` model's, on its format page
([`../formats/parts.md`](../formats/parts.md)).

```toml
schema = 3
size = {value = 20, unit = "nm"}   # the largest element anywhere
order = 2                      # the metal's surfaces are curved
growth = 0.3                   # 1 nm away from a group, elements 0.3 nm larger

[sizes]
gap = {value = 0.5, unit = "nm"}
tips = {value = 0.2, unit = "nm"}
gold_left = {value = 2, unit = "nm"}
gold_right = {value = 2, unit = "nm"}
```

- **A recipe's values are what an axis varies.** A study names one by its
  address ([`projects.md`](projects.md) § 5), such as `mesh:fine:size`,
  `mesh:fine:sizes.gap` or `mesh:fine:order`, for a convergence ladder
  ([`models.md`](models.md) § 5.1). Each value is in the one quantity form
  ([`core.md`](core.md) § 11): `{value, unit}`, or a definition's name. A
  definition may be a value computed from others by a function in
  `definitions.py` ([ADR 0021](../decisions/0021-definitions.md)).
- **Each mesher's rows map each key onto its settings**, as data. For each
  key a row gives its outcome, and the setting the key becomes, in words
  ([`translation.md`](translation.md) § 6.5). Every engine whose route uses
  that mesher shares them.
  - **In Gmsh's terms**, which Elmer's route uses:
    - Gmsh's meshing reads `size` as the largest element size
      (`Mesh.MeshSizeMax`). It takes no size from points, curvature or the
      boundary, so the recipe alone sets it.
    - It reads each of `sizes` as a size field that starts at the group:
      the distance from a point, an edge or a face group, or a constant
      size inside a body group. The size grows at `growth` until it reaches
      `size`. Where size fields meet, the smallest applies.
    - It reads `order` as the element order. A second-order mesh is bent
      onto the geometry's true surfaces.

    `size`, `sizes` and `order` are `exact`. `growth` is `approximated`,
    as measured in 2-D and 3-D (§ 8): at a growth of 0.1 and 0.3, Gmsh's
    elements follow the sizes asked as its elements at the recipe's `size`
    do in 2-D, and are up to about a fifth larger in 3-D; at 1 and 2, they
    are finer than asked away from the group. Its note says so.
  - **In Netgen's terms**, which NGSolve's route uses:
    - `size` is Netgen's largest element size (`maxh`), measured on
      2026-12-03 (§ 8). It is `exact`.
    - `order` 1 is Netgen's mesh as it is made. It is `exact`. At order 2
      the solve curves that mesh from the geometry's true shapes, read
      again, as [ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)
      decided (§ 8). It is `exact`.
    - `sizes` are Netgen's local sizes: each group's size is set as
      Netgen's `maxh` on its pieces' shapes. On a point, an edge or a face
      it is the size there. On a body it is the largest size inside it.
      Netgen spreads each local size over its own tree of boxes. It is
      `approximated`: at the group, Netgen's elements are 1.0 to 1.9 times
      the size asked, by their longest edge (measured in 2-D and 3-D, § 8). On a piece two sized
      groups share, it sets the smaller.
    - `growth` is Netgen's `grading`. Netgen's source states what it is:
      the size grows by `grading` times the distance, one box of its tree
      at a time (`libsrc/meshing/localh.cpp`, `LocalH::SetH`, Netgen
      6.2.2606). So it means what `growth` means. It is `approximated`:
      away from a group, Netgen's elements are up to about 1.7 times the
      size `growth` gives in 2-D, and 2.3 in 3-D, by their longest edge
      (measured, § 8). Netgen
      meshes only below a
      growth of 1. At 1 or more, for every kind of group, it either gives
      up on a face, and the mesh stage stops with Netgen's own words, or
      in 3-D it may hang until the job is cancelled (§ 8); or it stops
      refining at the group, with no error and no words, as measured at a
      point. The row's note says each. femkit
      hands Netgen the growth as written and changes no value
      ([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md), as
      amended on 2026-12-17). A recipe that states no growth leaves
      Netgen's own grading, 0.3 ("grading: float = 0.3", its
      `MeshingParameters`).

    Not built yet (plan § 4, T, slice 2, step 7). Today Netgen makes order
    1 only: a study at order 2 has no route in NGSolve, so its prep is
    refused, `no-input`.
- **Every rule a recipe's values follow is the recipe's check's**
  (`femkit/geometry/recipe.py`). `project check` finds a broken rule at the
  key, and at an axis's value that varies it ([`models.md`](models.md)
  § 5.1), before anything runs. The mesh stage checks only the shape of the
  document femkit hands it (§ 5).

## 7. The groups of a built geometry

A group is its name and its dimension
([ADR 0033](../decisions/0033-a-finding-is-a-fact.md) decision 3). femkit
never judges what a group is in the geometry, such as whether a face lies
on the outside or between two bodies. Of what is stated on a group, it
judges nothing beyond whether its kind stands at the group's level, which
the group's declared dimension gives (below). So a condition or a source
stands on any group the component promises at a level its kind stands on,
as its formulation declares from its science document
([`models.md`](models.md) §§ 4.3, 5.1). That rule holds the files to each
other and judges nothing of the geometry (the person, 2026-12-15). A
material fills any group the component promises
([`materials.md`](materials.md) § 5). So a condition of a face kind stands
on any face, outer or between two bodies. What it means there is the
science document's
([`../science/electrostatics.md`](../science/electrostatics.md) § 3).
Groups may overlap, and may share a piece (§ 7.1).

The geometry stage's check writes what it found into `groups.json`:

- each promised group's dimension, and its pieces: the geometry's entities
  in it, each with its dimension and its tag, its centre and its measure,
  its length, area or volume, for the carry onto Netgen's shapes (§ 8). A
  point's centre is where it lies, and its measure 0: Gmsh's OpenCASCADE
  kernel gives a point the origin and 0 (measured 2026-12-09). A piece of
  the frame's dimension, a body, also lists its faces, each by its tag:
  those on its surface, as Gmsh gives a body's boundary, and those inside
  it, as Gmsh gives the entities embedded in a body (§ 7.1). A face made
  inside a body by Gmsh's fragment is embedded in it, not on its boundary
  (measured 2026-12-18, Gmsh 4.15.2: a sheet inside a box, a segment
  inside a square);
- each group the script made that the contract does not promise (§ 3).

The pass-through takes each promised group's dimension from the recipe
document it is handed, never from `groups.json` (§ 5;
[`workflow.md`](workflow.md) § 2.3). An observe stage takes it from the
geometry, linked. A script reads each group's dimension as
`defs.groups.<group>.dimension`, from its values document
([`translation.md`](translation.md) § 9).

**A group's level is read from its dimension.** A group of the frame's
dimension is a body; one a dimension below it, a boundary; then two below
and three below ([`translation.md`](translation.md) § 4). What the writer
input holds of each group is stated once, in [`models.md`](models.md)
§ 9.1. What prep does with each line's outcome is stated in § 7 there.
What the engine does not take of what is written is its row's outcome,
said at prep as a note on its line ([`translation.md`](translation.md)
§ 5). The map's row for each level of group decides what is
written on it ([`translation.md`](translation.md) §§ 4, 6.2): the match
takes each line's row at its group's level, and the grammar writes the
line in its row's `section`, placed for its group. A group of a dimension
the frame holds none of has no level; the component's own finding names
it (§ 3).

### 7.1 Groups that share a piece

One piece of the geometry, a body, a face, an edge or a point, may lie in
two groups. A face group `sides` may hold the edge that a face group
`bottom_a` is made of; a body group `all` may hold the two bodies `left`
and `right`. A statement on a group holds on every piece of it, a shared
piece among them. Groups that only meet, as two faces meet at a corner,
share no piece: the corner is a point of neither group.

**What two statements mean on one piece.** Each holds there, as written:

- a value that fixes the unknown, and a material's property, are one value
  on a piece. Two groups that give one piece two different values of
  either cannot both hold: the groups check stops the run (below);
- a flux, a charge on a face and a source in a body are each a term over
  its whole group. On a shared piece the terms of both groups add. Elmer
  adds them so: two surface charges on one face, ε0 and 2ε0, give the
  potential of one charge of 3ε0 (measured 2026-12-18, Elmer 26.2, in 2-D
  and 3-D).

An engine's mesh gives each of its elements one name, so a tool that makes
or reads it may keep a shared piece in one group alone, or twice. That
would change the problem without a word. femkit handles it by one fact,
one declaration and two checks, each with one home (the person,
2026-12-18: "so i sense this in fact can be unified as one mesh-validation
layer?"):

```mermaid
flowchart LR
    GE["the geometry's check"] --> F["1 · the fact<br/>groups.json: each group's pieces,<br/>and each body's faces"]
    T["each converter"] --> D["2 · the declaration<br/>keeps_shared: the levels where<br/>a shared piece reaches the engine<br/>in every group, as measured"]
    F --> TC["3 · the converter's own check,<br/>once it made the engine's mesh:<br/>a shared piece it does not keep"]
    D --> TC
    F --> C["4 · the groups check,<br/>the solve's run, before the engine:<br/>two values on one piece,<br/>a body with no material"]
    U["what the solve states:<br/>its values that fix the unknown,<br/>its materials' values"] --> C
    TC -->|"every group whole"| C
    C -->|"one value on each piece"| S["the engine runs"]
    TC -->|"otherwise"| X["the run stops,<br/>naming the groups"]
    C -->|"otherwise"| X
```

1. **The fact: which groups share a piece.** The geometry stage's check
   writes each group's pieces into `groups.json`, and for each piece of a
   body, its faces: on its surface and inside it (§ 7). Which groups share
   a piece is read from there by one function, `programs/mesh_report.py`'s
   `sharing`, each piece known by its dimension and its tag. So it is
   known once the geometry is built, before any mesh. The geometry's check
   says each pair in its run's log: `bottom_a and sides share 1 edge`.
2. **The declaration: what each converter keeps of a shared piece.** Every
   mesher femkit ships leaves each group whole, a shared piece in each of
   them, as measured below for bodies and faces; edges and points are not
   measured. So only a converter, the tool whose mesh the engine reads,
   can lose one. Each converter states, beside the levels it keeps
   (`keeps`, § 8), the levels at which a piece two of its groups share
   reaches the engine's solve in each of them, each group's statement
   holding on it as above: `keeps_shared`, for each frame's dimension
   ([`workflow.md`](workflow.md) § 2.3). Each value rests on a measurement,
   in its `basis`:

   | tool | a shared piece | measured |
   |---|---|---|
   | `gmsh`, Gmsh's meshing | in each group: Gmsh's MSH 2.2 writes an element of two groups once for each, so each group is whole | 2026-12-17 and 2026-12-18, Gmsh 4.15.2. In 2-D: the edge `sides` and `bottom_a` share, `sides` 20 elements of length 2 and `bottom_a` 5 of length 0.5; the halves and the body group `all` of both, 128, 128 and 256 triangles. In 3-D: the halves and `all`, 619, 620 and 1239 tetrahedra; the outer faces, 580 triangles of area 6, and the bottom face of one half among them, 50 of area 0.5 |
   | `given`, the pass-through | in each group: it passes on unchanged the MSH 2.2 Gmsh wrote for the component's script | as Gmsh's, above |
   | `elmergrid`, ElmerGrid's conversion | `keeps_shared`: a boundary, not a body | 2026-12-18, Elmer 26.2, in 2-D and 3-D, both orders of the groups: ElmerGrid writes every group whole, as Gmsh does, and ElmerSolver takes each element it is given. A boundary element written for two groups takes both groups' terms: two charges on one face add (above). A body element written for two groups is counted twice: with `all` beside the halves, every permittivity 1 and a charge on the right side, the potential there is 0.5 for 1 |
   | `readgmsh`, Netgen's reader of Gmsh's mesh | `keeps_shared`: none | 2026-12-17, NGSolve 6.2.2606: `ReadGmsh` names each element after the first group it meets on its piece, and adds every line Gmsh wrote. With `sides` first, `bottom_a` was gone and `sides` measured 2.5 for 2; with `bottom_a` first, `sides` measured 1.5 and `bottom_a` 1.0 for 0.5 |
   | `netgen`, Netgen's meshing | in each group: femkit's carry names a shared piece after every group that holds it (below), and NGSolve takes a group as the union of its regions | 2026-12-18, NGSolve and Netgen 6.2.2606, in 2-D and 3-D: Netgen keeps the name `bottom_a+sides` on the shared edge, and each group taken as the union of its regions measures its geometry's: `sides` 2 and `bottom_a` 0.5; `all` 1 and each half 0.5; in 3-D the outer faces 6, `bottom_a` 0.5, `all` 1 and each half 0.5, each to 3e-14 |

   So Elmer's routes keep a shared boundary piece and no shared body piece;
   NGSolve's route from the geometry keeps every shared piece; its route
   from a component's own mesh keeps none. The manual's chapter 7 says the
   same, for the person choosing an engine.
3. **Where a converter does not keep it: its own check.** A converter's
   check holds the groups it keeps by the one rule of a mesh's groups
   (§ 5), once its tool made the engine's mesh. With them it holds its
   tool's `keeps_shared`, which its `handed` document carries beside the
   groups it keeps, and the built geometry's `groups.json`, taken from the
   run its mesh was made from. Where two groups it keeps share a piece, at
   a level its `keeps_shared` leaves out, the check fails,
   `shared-not-kept`, naming both groups, the piece by its level (a face,
   a body; translation.md § 4) and the tool.
   No stage takes the mesh. It fails whether or not a study uses those
   groups, and the same way whatever the order the script named them in,
   since the engine would hold them wrong: `ReadGmsh` gives the piece to
   one group and holds it twice there; ElmerSolver counts a body element
   ElmerGrid wrote for two groups twice. A group that the one rule fails
   too, as `bottom_a` lost by `ReadGmsh`, is named once, by this. So a
   component whose groups share a body piece stops at ElmerGrid's
   conversion; one whose groups share any piece stops at `readgmsh`'s,
   before NGSolve's solve.
4. **The groups check, before the engine.** It is the solve kind's
   `before`, `programs/stages/check_groups.py`, run in the solve's run before the
   engine starts ([`workflow.md`](workflow.md) § 2.1). It reads the built
   geometry's `groups.json`, from the run the solve's mesh was made from,
   and the `on_groups` document prep wrote from the solve's input: each
   group it states something on, with its level; the value of each
   condition that fixes the unknown, at each set of the case's loop
   ([`models.md`](models.md) § 4.3); the properties the formulation reads,
   and each body's value of each, at each set
   ([`materials.md`](materials.md) § 6). In a run of sets, each set's run
   reads its own, that set's alone, so a set it stops stops alone
   ([`jobs.md`](jobs.md) § 5.6). Each group that fixes the unknown
   covers its pieces, and a body it holds covers its faces too, on its
   surface and inside it ([`models.md`](models.md) § 4.3). A piece some
   group holds reads no property, so no property is compared there, and
   none is asked of it. It stops the run before the engine, naming the
   groups:
   - `two-values`, where two groups give one piece two values of one thing
     at a set: each fixes the unknown, at different values, on a piece both
     cover, as a face fixed at 2 V on the surface of a body held at 1 V; or
     each fills a body piece they share with a material whose property the
     formulation reads, at different values. The unknown, or the property,
     cannot take both there. It names both groups, what they set, both
     values and the set. The same value on both stands, so one material
     named on both groups, or two materials with the same value of the
     property, stand (the person, 2026-12-18, of two materials: "yes, stop
     it the same way");
   - `unassigned`, where a piece of a body group, in which the formulation
     reads a property, takes a material from no group and is held by none.
     It names the body groups and the properties. So a body group whose
     every piece another group fills needs no material of its own: `all`
     over `left` and `right`, each its own dielectric. It is checked here,
     not by `project check`, which reads the files alone and cannot know a
     group's pieces.

   It runs after the mesh, before the engine, because a mesh is made from
   the geometry, the recipe and its mesher alone (§ 5). A condition or a
   material changed to answer the check makes no mesh anew: the next run
   takes the mesh already made.

Each stop is recorded as data, its code and its sentence: the converter's
in its run's `checked.json`, the groups check's in its run's `before.json`
([`jobs.md`](jobs.md) § 5.1). So `case show` says it, and a test reads its
code, never its words.

**NGSolve takes a group as the union of its regions.** NGSolve's mesh
gives each element one region, so the shape of a piece that two groups
share is named after both, in the order of their names, joined by `+`:
`bottom_a+sides`. A piece in one group alone is named by that group. The
report lists each group's regions (§ 8): `sides` holds `sides`
and `bottom_a+sides`, and `bottom_a` holds `bottom_a+sides`. NGSolve's
library selects each group as the union of its regions, by NGSolve's own
selection of regions by name, a pattern in which `+` has a meaning of its
own. So the library escapes each region's name, as Python's `re.escape`
does, and joins them by `|`: `mesh.Boundaries("sides|bottom_a\+sides")`
(measured 2026-12-18, above). What each of its functions does on a shared
piece, by the meaning above, is [`models.md`](models.md) § 9.1's. Elmer
needs no such step: ElmerGrid keeps a shared boundary piece under each
group by itself, as measured.

## 8. Each engine's route to the mesh

**The mesh is realised by the chosen engine's route**
([ADR 0027](../decisions/0027-the-translation.md) decision 1;
[`definitions.md`](definitions.md) § 4). The route holds the stages that
make the engine's mesh from the recipe, in order: a meshing, its tool a
mesher, and a conversion, its tool a converter. Each is a node of its own,
before the solve. Where it runs is the run layer's one table
([`jobs.md`](jobs.md)), and it never changes the stage, its record or its
folder
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 1). A stage that runs where the solve runs, as Netgen's does, is
still its own
([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)
decision 10). How each recipe key maps onto the stages' settings is each
mesher's rows (§ 6).

An engine has a route to a mesh from the geometry, and may have one to a
mesh the component's script writes (§ 3). An engine with no such route
takes no component's own mesh. Each route makes the geometry orders its
stages make. Every stage of a route is that engine's, and keyed by it.
There is one stage for each case's mesh content and engine, in its case's
job ([`workflow.md`](workflow.md) §§ 2, 4; [`jobs.md`](jobs.md)). The
route is declared in the engine's `engine.toml`
([`translation.md`](translation.md) § 6.4). A mesher and a converter name
no engine.

| engine | from the geometry | from the component's own mesh | orders |
|---|---|---|---|
| Elmer | Gmsh's meshing, `gmsh` → ElmerGrid's conversion, `elmergrid` → the solve | the pass-through, `given` → `elmergrid` → the solve | 1, 2 |
| NGSolve | Netgen's meshing of the geometry's shapes, `netgen` → the solve | the pass-through, `given` → Netgen's reader of Gmsh's mesh, `readgmsh` → the solve (below) | from the geometry: 1, 2. From a component's own mesh: 1 |

NGSolve's order 2 from the geometry is not built yet (plan § 4, T, slice
2, step 7).

**A converter**, `femkit/data/converters/<name>.toml`, is a tool. It
declares:

- what it `reads`: a mesh;
- the geometry orders it converts;
- the levels it `keeps` in each frame's dimension, by their names:
  `elmergrid` keeps `body` and `boundary` in both
  ([`translation.md`](translation.md) §§ 4, 5);
- the levels at which a piece two of its groups share reaches the
  engine's solve in each of them, `keeps_shared`, as measured (§ 7.1);
- its conversion, in words;
- its program and its check, each an entry of `programs.toml` by its path,
  with its arguments ([`workflow.md`](workflow.md) § 2.1);
- what it `writes`: the engine's mesh and its report, `mesh/report`;
- what it `gives` through its run: where the engine reads the mesh as the
  stage before it wrote it, the converter writes the report alone, and
  gives that mesh on. The mesh it read is linked into its run. A stage
  that takes the mesh takes it from the conversion, from the very run the
  conversion took it from ([`jobs.md`](jobs.md) § 2). A tool gives a file
  on so, and never copies it.

Its document of the groups it keeps, with its `keeps_shared` and the
converter by its name, `tool`, is named `handed`. It names no environment
and no process count.

**The report.** The stage that makes the engine's mesh writes its
**report**, `mesh/report`, beside it. That stage is a conversion, or a
meshing that makes the engine's mesh at once, as Netgen's does. The report
gives the regions, as the engine names them, of each group it keeps, and
its elements there. A conversion keeps the groups of the levels it
declares; a mesher, every promised group:

- Elmer's regions are whole numbers, read from `mesh.names`;
- NGSolve's are region names, as its reader of the mesh lists them.

A conversion is handed the promised groups of the levels it keeps
(`femkit/geometry/steps.py`), as a document. Its program reads the mesh
and that document. Where its engine needs a mesh of its own, the program
converts it from those groups alone. Then it writes the report. Its check
is its converter's `check`, by its path: `programs/stages/check_report.py` for both
converters femkit ships. The check holds the report, which the program
wrote from the engine's mesh, by the one check of a report (§ 5): every
group it keeps must be there, with its regions and elements. It fails,
naming each group that is not. It records the report, and the mesh's
files where the conversion writes them, in `outputs.json`, as every check
records its stage's outputs ([`jobs.md`](jobs.md)). `readgmsh` writes no
mesh of its own.

The report is the one home of a group's regions in an engine's mesh, and
nothing copies it:

- the solve takes it, linked, from the stage that wrote it. NGSolve's
  library selects each group by its regions there
  ([`models.md`](models.md) § 9.1);
- an observe stage's run adds it to its values document, and its script
  reads it as `defs.engine.groups.<group>.regions`
  ([`translation.md`](translation.md) § 9; [`models.md`](models.md) § 5.2);
- a hook of the person's reads it in its run ([`models.md`](models.md)
  § 8.3).

The solve's input names each group by its name, which its engine resolves
to its own regions when it runs: Elmer through `mesh.names`, NGSolve's
library through the report. So prep writes the solve whether or not
any meshing stage has run ([`models.md`](models.md) § 9.1;
[ADR 0027](../decisions/0027-the-translation.md) decisions 4–5). What the
writer does with a statement on a group of a level a conversion does not
keep is [`models.md`](models.md) § 9.1's.

**A mesh cut for several processes is the solve's own.** Elmer on several
processes reads a mesh cut into one part per process. How many processes a
solve runs on is how it runs, never what a stage is made from. So the cut
is made in the solve's own run. Elmer's route names it, `[route.solve] cut`
([`definitions.md`](definitions.md) § 4): ElmerGrid cuts the mesh the run
linked, `ElmerGrid 2 2 {mesh} -metis {ranks}`, for the process count prep
fixed from the study's `[solve.resources] ranks`, before ElmerSolver and
only where that count is more than one ([`jobs.md`](jobs.md) § 4, block
11). The opener links the mesh folder the solve takes as a folder of the
run's own, holding a link to each of its files, so the cut writes its
`partitioning.<N>/` beside the linked files, in that run alone, never into
the conversion's run ([`jobs.md`](jobs.md) § 4.1). The conversion is the
same whatever the count, and no stage's record holds a count
([`models.md`](models.md) § 9.4). That ElmerGrid writes the cut beside
the linked files, and that ElmerSolver reads it there, is measured
([`jobs.md`](jobs.md) § 4.1).

| converter | reads | orders | keeps | writes | how |
|---|---|---|---|---|---|
| `elmergrid` | `mesh/msh-2.2` | 1, 2 | `body`, `boundary` | `mesh/elmer`, `mesh/report` | ElmerGrid, `ElmerGrid 14 2`, is given the mesh with those groups alone. It writes into a folder named without a dot, with `mesh.names` in it. Then femkit's report step, in the same program, reads each group's number from `mesh.names` |
| `readgmsh` | `mesh/msh-2.2` | 1 | every level, in 2-D and 3-D | `mesh/report`. It gives `mesh`, the mesh it read, through its run | Netgen's own reader of Gmsh's mesh, `ReadGmsh`, reads every group by its name. The program reads the mesh so, to write the report. The solve reads the same MSH 2.2 by `ReadGmsh` when it runs |

- **Elmer.** Measured 2026-11-25, ElmerGrid of Elmer 26.2 on Gmsh 4.15.2's
  MSH 2.2:
  - every body's and face's name is kept, in 2-D and 3-D;
  - second order is kept: six-node triangles, three-node edges and ten-node
    tetrahedra, which Elmer reads as curved;
  - the output folder's name is cut at its first dot (`-out a.b` writes
    `a`);
  - the name of a point group is dropped. In 3-D, an edge or a point group
    makes ElmerGrid read the mesh as 2-D, and drop every body's and face's
    name.

  So the conversion gives ElmerGrid the bodies and faces alone: the groups
  of the levels `body` and `boundary`. Gmsh's mesh keeps every promised
  group, for its region map and the mesh's check. Two unit cubes with an
  edge and a point group reach Elmer with both bodies, the face between
  them and their outer faces named.

  Measured 2026-11-28, ElmerGrid of Elmer 26.2 on the Laplace square
  meshed by Gmsh 4.15.2, with physical tags chosen by hand (the body 7, the
  boundaries 11, 12 and 13):
  - it reads MSH 2.2 and MSH 4.1 alike;
  - it writes in its folder `mesh.nodes`, `mesh.elements`,
    `mesh.boundary`, `mesh.header`, `mesh.names` and `entities.sif`;
  - `mesh.names` holds a line `$ <name> = <number>` for each body and
    boundary, under a comment line for each kind. Each number is Gmsh's
    physical tag (`$ square = 7`, `$ left = 11`);
  - with `-autoclean`, the numbers become 1 to n for each kind, and the
    names are kept.

  **Its report** is a step of femkit's own after ElmerGrid, in the same
  program, because ElmerGrid writes no report itself. The step reads each
  kept group's number from `mesh.names`. It counts each group's elements
  in `mesh.elements` (a body) or `mesh.boundary` (a face).

  **Its mesh cut for several processes**, measured the same day:
  `ElmerGrid 2 2 <folder> -metis <N>` writes `partitioning.<N>/` inside
  the folder, and leaves `mesh.names` beside it. `-metis` given to the
  import itself writes the partitions and no `mesh.names`. A run that names
  its groups then stops at once (`ReadTargetNames: Requested the use of
  entity names but this file does not exits: ./mesh/mesh.names`). On two
  ranks, from the mesh cut in place, the square's potential at (0.25, 0.5)
  and (0.75, 0.5) is the one rank's: 0.25 and 0.75, to the 13 digits Elmer
  prints. The cut in the solve's own run was measured 2026-12-11, Elmer
  26.2, on two ranks: it is written into the run's own mesh folder, the
  conversion's run unchanged, and the field is the one rank's node by node
  to 4e-15 ([`jobs.md`](jobs.md) § 4.1). The engine test
  `test_elmer_on_two_processes_cuts_its_mesh_in_the_solves_own_run_and_gives_the_one_process_answer`
  holds it.

  Measured 2026-12-18, the same versions, in 2-D and 3-D: ElmerGrid writes
  a piece two groups share under each of them, a face's elements and a
  body's alike, and ElmerSolver takes each element it is given. So two
  groups' terms on a shared face add, and a shared body is counted twice:
  its `keeps_shared` is `boundary` alone (§ 7.1). Not measured: its
  numbering in 3-D.
- **NGSolve, a component's own mesh.** Measured 2026-11-28 on NGSolve and
  Netgen 6.2.2606:
  - Netgen's reader of Gmsh's mesh, `ReadGmsh` (`netgen.read_gmsh`), reads
    MSH 2.2 and not MSH 4.1;
  - it keeps every group's name: the square's body `square` and its
    boundaries `left`, `right` and `sides`. Each boundary's length is its
    geometry's (1, 1 and 2, to the 12 digits printed);
  - a mesh read so and saved as Netgen's `.vol` crashed the process.

  Measured 2026-12-17, the same versions, on meshes Gmsh 4.15.2 wrote as
  MSH 2.2 text:
  - it keeps every group of every level, by its name, its elements as many
    as Gmsh's. In 2-D: two bodies (128 elements each), four groups of faces
    (10, 10, 20 and 10) and a point (1). In 3-D: two bodies (718 and 737),
    three groups of faces (66 each), an edge (5) and a point (1). Each
    body's area and each face's length is its geometry's, to 2e-14;
  - a second-order mesh is misread: the 2-D square is read as a 3-D mesh
    with no volume element, its bodies as boundaries;
  - it prints `WARNING: Physical groups detected - Be sure to define them
    for every geometrical entity.` into the run's log. That is its own
    reminder, said of every mesh with named groups.

  So no `.vol` is written for it. The pass-through's MSH 2.2 is what
  NGSolve reads, by `ReadGmsh`, when its solve runs. The conversion,
  `readgmsh`, reads it the same way, to write its report alone: each
  group's region names as NGSolve lists them, and its elements. It gives
  the mesh it read on, through its run, and the solve takes that very mesh,
  linked. NGSolve counts a group's elements one way, for Netgen's meshing
  and for this conversion alike (`programs/netgen_regions.py`). Its declared limits, each shown:
  - geometry order 1 alone. Gmsh's second-order elements reach NGSolve
    uncurved
    ([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)), and
    `ReadGmsh` misreads them (above). So a component's own mesh at order 2
    has no route in NGSolve, and its prep is refused (§ 6);
  - no piece two groups share. NGSolve gives each element one name.
    `ReadGmsh` places each element by the piece of Gmsh's geometry it lies
    on, names that piece's elements after the first group it meets there,
    and adds every element line (its source, `python/read_gmsh.py`). Gmsh
    writes an element of two groups once for each. So one group loses the
    shared piece and the other holds it twice: `readgmsh`'s `keeps_shared`
    is empty, as measured (§ 7.1). femkit does not rewrite the person's
    mesh. The conversion's own check stops it, naming both groups and
    `readgmsh` (§ 7.1). NGSolve's route from the geometry keeps such a
    piece, with a mesh recipe in place of the script's mesh, and Elmer's
    keeps a shared boundary piece.
- **NGSolve, from the geometry: Netgen**
  ([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md);
  [ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)
  decisions 10 and 11). NGSolve takes over from the shared geometry. No Gmsh
  mesh lies on this route. Its meshing stage, `netgen`, is a stage of
  NGSolve's route before the solve. It runs where the run layer's table
  runs it, in an environment that holds Netgen:
  - It reads the geometry's shapes as BREP, `geometry.brep`, and the
    geometry's groups, `groups.json`.
  - It carries each group onto Netgen's shapes by its pieces' centre and
    measure (below), before Netgen's geometry is built from the shapes.
    Names set on a geometry already built are lost (measured 2026-12-03).
  - It meshes at the recipe's size, as Netgen's largest element size,
    `maxh`. It sets each group's size of `sizes` as `maxh` on the group's
    pieces' shapes, the shapes the carry found, and the recipe's `growth`
    as Netgen's `grading` (§ 6).
  - **When Netgen gives up.** Netgen gives up meshing a face where it
    cannot divide it at the sizes asked, as at a growth of 1 or more. In
    2-D it then returns a mesh with that face not meshed, and raises
    nothing. Its Python interface says nothing of it: the face's status
    stays inside Netgen, and its progress status is no sign (a mesh made
    whole in 3-D leaves it at "Volume optimization" too). Netgen's own
    words are on its standard output, which the run script copies into
    the run's log, as it copies every program's ([`jobs.md`](jobs.md)
    § 4, block 4): `ERROR: Problem in Surface mesh generation`, then
    `SURFACE MESHING ERROR OCCURRED IN 1 FACES:`. Its source prints the
    second exactly when a face failed (`libsrc/meshing/basegeom.cpp`). In
    3-D, Netgen goes on to the volume, and there it raises `Meshing
    failed!`, or the process dies, or it hangs. Measured 2026-12-17,
    Netgen 6.2.2606, on the unit square and the unit cube with a size of
    0.01 on one edge and 0.2 elsewhere:
    - in 2-D at a growth of 0.9, nothing printed, the square's area 1; at
      1.0 and 2.0, those two lines, no exception, and a mesh whose area is
      0.99981 and 2.009;
    - in 3-D at 0.9, nothing printed, the cube's volume 1; at 2.0, the same
      lines for 6 faces and `NgException: Meshing failed!`; at 1.0, the
      same lines for 2 faces, then once the process ended on `double free
      or corruption` (exit 134), and once it hung until it was stopped.

    So Netgen's words are read as femkit reads a tool's words: from the
    run's log, by the stage's check, the run's one verdict and the one
    writer of its reason ([`jobs.md`](jobs.md) § 2), as Elmer's words are
    read by its parser's status ([`models.md`](models.md) § 9.1). The
    words Netgen writes when it gave up are data, in the `netgen` mesher's
    declaration (`gave_up`, [`workflow.md`](workflow.md) § 2.3). The
    mesh's check is handed the run's log, `{log}`. Where the log holds a
    line that starts as one of those, the check fails, `gave-up`, with
    Netgen's lines as its reason, and records no output, whatever Netgen
    exited. So no stage takes the mesh: a broken mesh never
    gets through ([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md),
    as amended on 2026-12-17). An exception of Netgen's ends the program
    with exit 1 and its words. A process that dies ends the run
    failed. A process that hangs on this workstation runs until `job
    cancel` stops it: nothing holds a job started here to its wall
    ([`jobs.md`](jobs.md) § 5.1, rule 4). femkit sets no time limit of its
    own on the mesher's call (the person, 2026-12-17).
    femkit judges no mesh: it reads Netgen's own report of what Netgen
    did.
  - It writes `mesh.vol`, its region map and its report. Its regions are
    the names it gave the shapes: a group's own name, and the name of each
    piece it shares with another group (§ 7.1). The
    one mesh check (§ 5) holds the region map. A mesher keeps every
    promised group, so its report gives each, and the same one rule holds
    it. Netgen keeps a group of faces, of edges and of points in 3-D. In
    2-D it keeps no group of points: a point named is not kept, and NGSolve
    does not read the mesh Netgen then saves ("co dim 3 elements not
    implemented for dimension < 3"; measured 2026-12-09, Netgen 6.2.2606).
    So such a group is left unnamed, the program's log says so, and the
    mesh check names it. Its `keeps` says so for each frame: every level in
    3-D, `body` and `boundary` in 2-D.
  - Its program is the `netgen` mesher's, `programs/stages/netgen_mesh.py`, a fixed
    program as Gmsh's meshing program is. It reads the recipe and the
    groups through the documents module, as Gmsh's does, and writes its
    report with `programs/mesh_report.py`, the report's one writer.

  The solve loads `mesh.vol`. Above geometry order 1, it curves the mesh
  from the true geometry. It takes the geometry's shapes, `geometry.brep`,
  as an input of its own, from the run its mesh was made from, as it takes
  `groups.json` ([`workflow.md`](workflow.md) § 2.1). That input is given
  only above order 1, where the route's mesher leaves the curving to the
  solve, as Netgen's declares. So no NGSolve solve at order 1 changes its
  stage ID. The solve scales the mesh into the engine's length unit, reads
  the shapes scaled by the same factor, sets them as the mesh's geometry,
  then curves it to the order. This is the one order that holds (measured
  below). Not built yet (plan § 4, T, slice 2, step 7): today NGSolve's
  route makes order 1 alone.

  **Netgen's local sizes and grading against the recipe's meaning**,
  measured 2026-12-17, Netgen 6.2.2606 and Gmsh 4.15.2, in 2-D. A unit
  square, `size` 0.2, and a size of 0.01 asked on one group: a point at a
  corner (a vertex's `maxh` in Netgen), an edge, the side x = 0 (an edge's
  `maxh`), or a body, the square's left half (a face's `maxh`). Each
  triangle's longest edge was set against the size the recipe asks at its
  distance d from the group, min(0.01 + growth · d, 0.2), in bands of
  distance:
  - Gmsh, as its meshing program sets the recipe: at a growth of 0.1 and
    0.3, the median of each band within 0.94 to 1.08 of the size asked;
    at 1 and 2, finer than asked, the medians near the group 0.56 to 0.9;
  - Netgen, at a growth of 0.1 and 0.3: within 0.02 of the group, the
    medians 1.02 to 1.08 for an edge and a body, 1.3 to 1.4 for a point;
    farther, 1.0 to 1.7. Nearest the group, within 0.01, the size over the
    size asked is 1.66 to 1.91 for a point, 1.22 to 1.58 for an edge and
    1.02 to 1.03 for a body, at a growth of 0.3 to 0.9;
  - Netgen at a growth of 1 or more: for the edge and the body it gives up
    on a face (above); for the point it meshes the square whole and
    no longer refines at the point, with no error and no words.

  The same, measured 2026-12-21 in 3-D, the same versions. A unit cube cut
  into two halves, `size` 0.25, and a size of 0.025 asked on one group: a
  corner (a vertex's `maxh`), the edge x = y = 0 (an edge's `maxh`), the
  face x = 0 (a face's `maxh`), or the left half (a solid's `maxh`); a
  growth of 0.1, 0.3, 0.9, 1 and 2. Each tetrahedron's longest edge was set
  against the size asked at its centre's distance d from the group,
  min(0.025 + growth · d, 0.25), in bands of distance. A tetrahedron's
  longest edge is longer than its mean edge, so where the size is the
  recipe's `size` alone the ratio is 1.2 to 1.4 for Gmsh and about 1.5 for
  Netgen:
  - Gmsh, as its meshing program sets the recipe: at a growth of 0.1 and
    0.3, the median of each band 1.0 to 1.65, up to about a fifth above
    its elements of the recipe's `size` alone; at 0.9, between 0.05 and
    0.2 from the group, 1.01 to 1.18, the edge's 1.22 and 1.67; at 1 and 2, finer than asked away from the group:
    between 0.05 and 0.2 from it, the medians at 1 0.93 to 1.08 for a
    point, a face and the half, and 1.05 and 1.32 for the edge, the
    second as at its elements of the recipe's `size`; at 2, 0.67 to 0.9,
    and 0.91 to 1.07 for the edge;
  - Netgen, at a growth of 0.1 to 0.9: nearest the group, within 0.025,
    the medians 1.27 to 1.89; farther, 1.13 to 2.3. Every mesh's volume is
    the cube's, to 1e-6;
  - Netgen at a growth of 1 or more: for every group, but the point at 1,
    it gives up on 2 to 11 faces, writing the same two lines (above), and
    then raises `Meshing failed!`, or the process ends on `double free or
    corruption` (the face at 2, exit 134). For the point at 1 it meshes
    the cube whole, 60 tetrahedra, and no longer refines at the point,
    with no error and no words.

  Measured 2026-12-03 on NGSolve and Netgen 6.2.2606 with OpenCASCADE
  7.9.3, on the Laplace geometry femkit's geometry stage wrote:
  - the body and the four sides each matched exactly one of Netgen's shapes
    by centre and measure, within 1e-9, and the mesh kept their names: the
    body `domain`, and the faces `left`, `right` and `sides`;
  - at the largest element sizes 0.1, 0.05 and 0.025 m, Netgen's meshes
    had 136, 507 and 1942 nodes, and the solve gave every node's potential
    within 2.9e-15 V of the exact φ = x;
  - a mesh saved as `mesh.vol` in one process loaded in another with every
    name, and gave the same answer, within 2.3e-15 V.

  Measured 2026-11-25 on NGSolve and Netgen 6.2.2606 with OpenCASCADE
  7.9.3: a unit disk meshed in one process, then curved in another that
  read its shapes again, has the area of one meshed and curved in a single
  process. The relative errors are 6.8e-3, 1.1e-5 and 3.0e-6 at orders 1,
  2 and 3. Order 3 is beyond what a recipe asks today (§ 6).

  Measured 2026-12-17, the same versions, on a disk of radius 2 mm and an
  annulus of radii 1 and 2 mm that Gmsh 4.15.2 wrote as BREP. Netgen meshed
  each at a size of 0.5 mm, as the `netgen` mesher does, with names carried
  onto the shapes first, and saved `mesh.vol`. Another process loaded it,
  read the BREP again with nothing named, set it as the mesh's geometry
  and curved the mesh:
  - in millimetres, the area's relative error at orders 1, 2 and 3 is
    1.05e-2, 2.6e-5 and 7.0e-6 for the disk, and 1.17e-3, 8.4e-5 and
    2.1e-5 for the annulus. Every name is kept;
  - scaled into metres by Netgen's `Scale`, as femkit's library scales
    every mesh: the mesh scaled, then curved against the shapes as read,
    is wrong by 1.7e3 to 1.9e6 at orders 2 and 3; curved, then scaled, by
    10 to 220. The mesh scaled, and the shapes read scaled by the same
    factor (`shape.Scale`), then curved, gives the errors above exactly.

  Netgen reads STEP, BREP and IGES, not `.xao`, and Gmsh's BREP and STEP
  keep no group names. So the geometry stage also writes its shapes as
  BREP. Each group is carried onto Netgen's shapes from `groups.json` by
  its pieces' centre and measure, never by their order. The geometry
  stage's check gives each piece there its centre and measure, as Gmsh
  reads them from the geometry. Measured 2026-11-25 (Gmsh 4.15.2 writing
  the BREP, Netgen 6.2.2606 with OpenCASCADE 7.9.3 reading it):
  - Netgen lists a piece shared by several others once for each. The face
    between two bodies is listed twice, so there are 14 faces for Gmsh's
    12, and no position matches;
  - every one of Gmsh's pieces matched exactly one of Netgen's distinct
    pieces by centre and measure, within 1e-9, in every dimension. This
    held for the layered capacitor's slab (2 faces, 7 edges, 6 points), and
    for two boxes fragmented with a sphere (3 bodies, 12 faces, 23 edges,
    14 points).

  A piece and one of Netgen's shapes match where each coordinate of their
  centres, and their measures, differ by at most the tolerance the mesher
  declares times the geometry's extent, the diagonal of its bounding box,
  raised to the piece's dimension for a measure. So a geometry drawn in any
  unit is carried alike (`programs/stages/carry.py`). The tolerance, and the
  measurement it rests on, are the mesher's declaration's
  (`femkit/data/meshers/netgen.toml`).

  A piece that matches none, or more than one, is refused, naming it with
  its values. A sphere's degenerate edges at its poles, three at each,
  share their centre and their measure, 0 (measured 2026-12-09, Gmsh
  4.15.2 and Netgen 6.2.2606). So a group holding such an edge is not
  carried. A
  shape holds one name, so a piece two groups share is named after both,
  joined by `+` in the order of their names, and the report lists that
  region among each group's (§ 7.1). A group left with no element is
  named by the mesh check. The two engines solve
  different meshes of one geometry. Each is held to the
  exact answer, and their results are compared at the same cases, by
  `result compare` ([`models.md`](models.md) §§ 4.3, 10.1, 11.1).

Absorbing layers are open, and the person's to decide (plan § 4, M9). They
are layer domains that an engine such as NGSolve needs to truncate an open
domain, and that the other engine does not need. Two ways are open:

- the route of the engine that needs them makes them, from the open
  boundary;
- or the geometry promises them, and they are used only when that engine
  solves.

## 9. Importing a CAD file

Importing is a geometry script whose declared input is the file. femkit's
standard import script is copied in as the component's `geometry.py`, with
a contract such as this one:

```toml
[inputs.files]
"bowtie.step" = "…"                   # its SHA-256

[groups]
gold_left = 3                         # a body the file names "gold_left"
outer     = 2                         # faces the script picks out
```

The standard import script reads the file, and takes the bodies' names
from it. It leaves a marked place for the person to pick out the faces the
file does not name. Measured (Gmsh's version not recorded): Gmsh reads the
names of a STEP file's solids. Whether FreeCAD writes them is not measured.
Not built yet: the plan places it after T (plan § 4, T).

## 10. The geometry's file format

The geometry stage writes a file that keeps both the exact shapes and the
group names, so a mesher meshes the true curves and keeps the names:
**`geometry.xao`**, the OpenCASCADE shapes with their groups. Measured
2026-11-25 on Gmsh 4.15.2: the Laplace square, written to it and opened
again, kept every group and the exact shapes (lines, a plane). Why no other
format is chosen is
[ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)'s.
