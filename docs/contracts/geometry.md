# Geometry contract — the script and its contract, the mesh recipes, the groups of a built geometry and each engine's mesh

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** this contract decides:

- what a component is;
- the geometry script, and the contract that wraps it;
- the mesh's check;
- mesh recipes, the mesh's engine-neutral description;
- what the groups of a built geometry are;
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
| Geometry is the person's: a full, working Python script with Gmsh, written as they like. femkit hands it its inputs as one JSON file, and names the file it writes. With the map (plan § 4, checklist item 14e), the script reads its inputs through `defs` ([`translation.md`](translation.md) § 9) | 2 |
| A **contract** wraps the script. It states the inputs the script needs, checked before it runs, and the outputs it promises, checked after. A mesh is among the outputs when the script meshes too | 3 |
| Downstream parts name only the **groups the contract promises**, so a pairing is checked before anything runs | 3 |
| The geometry and the mesh are phases of the structure. The stages that realise them for an engine are its route's. Each stage is a tool's program, wrapped by a contract ([`workflow.md`](workflow.md)) | 4 |
| Every mesh a mesher makes passes **one check**, whichever mesher made it: every promised group is in it by name, at its dimension, with elements. The mesher answers for the mesh's elements | 5 |
| A **mesh recipe** is an engine-neutral description: sizes, growth and order. It names no mesher. Each mesher's rows map each key onto its own settings, with the key's outcome. A key a route cannot honour exactly is a line with its note | 6 |
| A **group is its name and its dimension**. The built geometry's check finds each promised group there, at its dimension. Where an engine's input puts a group, on a body or a boundary, is read from its dimension. femkit never judges the geometry | 7 |
| **Each engine's route realises the mesh** its own best way: for Elmer, Gmsh's meshing and then ElmerGrid's conversion; for NGSolve, Netgen. Each is its own stage, wherever it runs, and an engine's meshes are its own. The stage that makes the engine's mesh writes a report of each group's regions, as the engine names them. That report is their one home. The solve's input names groups, so it waits on no meshing stage's run. Elmer's mesh is cut for several processes in the solve's own run | 8 |
| **Importing** a CAD file is a script whose input is the file, under the same contract | 9 |

```mermaid
flowchart LR
    I["definitions,<br/>input files"] --> G["geometry<br/>the person's script,<br/>one for every engine"]
    G --> O["the geometry:<br/>exact shapes +<br/>named groups"]
    O --> M["mesh, by the engine's route —<br/>Elmer: Gmsh's meshing,<br/>then ElmerGrid's conversion;<br/>NGSolve: Netgen"]
    R["mesh recipe:<br/>what mesh is wanted"] --> M
    M --> N["the engine's mesh:<br/>the same groups +<br/>its report of regions"]
    N --> S["solve<br/>the engine's run"]
    P["physics, materials,<br/>numerics"] --> S
    S --> E["results"]
```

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
it runs in and the packages its project lists (below). femkit
never generates, parses or rewrites it. With the map (plan § 4, checklist item
14e), femkit reads the script without running it, to find what it reads of
`defs`, and it still never generates or rewrites it
([`translation.md`](translation.md) § 9).

The script builds the shapes. It names the groups the rest of the project
needs, which Gmsh calls physical groups. Then it writes the geometry.
Meshing is the next phase, which each engine's route realises (§ 8). The
exception is a script that meshes too, because it makes a mesh a recipe
cannot state. Its contract then declares that mesh (§ 3), and every
engine's route starts from it.

- **Its name is fixed**: `components/<c>/geometry.py`, beside its contract
  ([`projects.md`](projects.md) § 2). So no file names it.
- **The hand-over.** femkit runs the script as
  `python geometry.py INPUTS OUTPUT [MESH]`. It runs in its geometry
  stage's run, in the environment the run layer's table names for the
  geometry ([`jobs.md`](jobs.md)). The files its contract declares lie
  beside it, at their paths from the component's folder (§ 3).
  - `INPUTS` is one JSON file,
    `{"schema": 2, "definitions": {"gap": 1.5, …}}`. It holds the value of
    each definition the contract declares, as a JSON number: a length in
    the frame's unit, an angle in degrees, and a number as itself. Each
    value is the nearest double to the case's exact value.
  - `OUTPUT` is the path of the file the script writes, with
    `gmsh.write(OUTPUT)`: `geometry.xao`. Its extension, and so its format,
    is femkit's choice (§ 10), never the script's.
  - `MESH` is given only when the contract declares a mesh. It is the path
    of the mesh the script writes, with `gmsh.write(MESH)`: `mesh.msh`,
    Gmsh's MSH 2.2 as text. The script first sets `Mesh.MshFileVersion` to
    2.2 and `Mesh.Binary` to 0.

  A script that hard-codes every size declares no definition, and finds
  `definitions` empty. A person can run the script by hand the same way,
  with an `INPUTS` file of their own. femkit's templates are written to this
  hand-over. With the map (plan § 4, checklist item 14e), the script reads its
  values through `defs`, in place of a JSON file named on its command line
  ([`translation.md`](translation.md) § 9).
- **What a script may import** is what its environment's definition lists
  under `modules` (`femkit/data/environments/gmsh.toml` for `gmsh`), and
  the packages its project lists in its project file's `[packages]`
  ([`models.md`](models.md) § 2). A script that imports anything else stops
  with Python's own message, in its run's log. The package is then added
  to the project's list, a conda or a pip
  package, or to the environment's definition. It is never installed into
  the environment by hand ([`envs.md`](envs.md) § 3.6).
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
schema = 1                            # the shape this file is written in (models.md § 2)

[frame]
dimension = 3                         # 2, drawn in the x-y plane, or 3
unit = "nm"                           # every number the script writes, and every length handed to it

# [frame.symmetry]                    # for an axisymmetric 2-D physics:
# axis = "y"                          # the axis of revolution, `x` or `y`

[inputs.definitions]                  # the project's definitions the script reads, and what each must be
gap        = "length"
arm_length = "length"
# opening  = "angle"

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
- **The inputs are definitions**
  ([ADR 0021](../decisions/0021-definitions.md)), computed ones included.
  They are taken from the case, which records each value it got. The script
  receives each in the frame's unit, never in SI, because the drawing's
  tolerances are lengths in its own unit.
- **Inputs.**
  - `[inputs.definitions]` names each project definition the script reads,
    and what it must be: `length`, `angle` or `number`. Each is handed over
    as § 2 says.
  - `[inputs.files]` names each file the script reads, by its path from the
    component's folder, with its SHA-256. The path is made of steps of
    letters, digits, `.`, `_` and `-`. No step starts with `.` or `-`, and
    no step is `..`. The door forms the path
    ([`projects.md`](projects.md) § 6). A file whose digest differs is a
    finding, and its right value is the digest the file has now.

  With the map (plan § 4, checklist item 14e), `[inputs.definitions]` is
  withdrawn: femkit finds the definitions the script reads in its code
  ([`translation.md`](translation.md) § 9).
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
- **Before the script runs**, femkit checks two things:
  - every declared definition exists in the project and is what it is
    declared to be: a gap is a length;
  - every declared file is there and matches its SHA-256.

  Otherwise the stage is refused, naming what is missing.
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

The check is one program for every mesher (`femkit/engines/stages/`). It
reads the region map and the promised groups. It refuses the mesh, naming
the group, when a promised group:

- is missing from the region map;
- is there at another dimension;
- or holds no element.

Where its stage makes the engine's mesh and writes its report (§ 8), as
Netgen's does, the check also holds the report to the promised groups by the
same one rule (below), and records the report among the stage's outputs. A
group that holds in neither is named once. What a recipe's value may be is
the recipe's check's (§ 6), before anything runs.

femkit does not measure the mesh or judge its elements. The mesher answers
for its own mesh. The engine refuses a mesh it cannot use, in its own words
([ADR 0033](../decisions/0033-a-finding-is-a-fact.md)).

**A mesh's groups are held by one rule**, `stages/report.py`'s `held`,
over a region map or a report alike. It is a module of femkit's stage
programs. The mesh's check runs it on the region map, and on the report
where its mesher makes the engine's mesh (above). A converter's check runs
it on its report. The geometry's check runs it on a mesh the script writes
(§ 3). Every group must be there, at its dimension where the document states
one, with at least one element, and with a region where the document names
them. The refusal names each group that is not. The report's check is needed
because a converter can drop a group's name silently (§ 8, measured
2026-11-25). A converter names its
check program by its path in `programs.toml`
([`workflow.md`](workflow.md) § 2.1). Every converter femkit ships names
`stages/check_report.py`. That program holds the report by the one check,
and records the engine's mesh and the report as its stage's outputs.

A mesh depends on the geometry, the recipe and its mesher alone
([`workflow.md`](workflow.md) § 4). No observable and no physics changes
it.

## 6. Mesh recipes — `mesh/<recipe>.toml`

A recipe is the mesh's **engine-neutral description**. It says what mesh
is wanted, never how a tool makes it:

- the mesh's size over the whole geometry, and on named groups;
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
case's route does not take is said as a note on its line, never a refusal
([`models.md`](models.md) § 7).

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

    Every key is `exact`.
  - **In Netgen's terms**, which NGSolve's route uses:
    - `size` is Netgen's largest element size (`maxh`), measured on
      2026-12-03 (§ 8). It is `exact`;
    - `order` 1 is Netgen's mesh as it is made. It is `exact`. Order 2
      would have the solve curve that mesh from the true shapes, so the
      solve reads the shapes too;
    - `sizes` and `growth` are not taken: a local `maxh` on a group's
      shapes, and Netgen's `grading`, are not measured against them, and
      `grading` states no size added per unit of distance
      ([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)).
      Each is a note on its line, `left_out` in the map's terms, never a
      refusal ([`translation.md`](translation.md) § 6.5).

    A study that sets `sizes` or `growth` meshes in NGSolve without them,
    and prep says so as a note (above). An order above 1, `sizes` and `growth` in
    NGSolve are designed and measured with plan § 4, T, slice 2.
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
Groups may overlap.

The geometry stage's check writes what it found into `groups.json`:

- each promised group's dimension, and its pieces: the geometry's entities
  in it, each with its dimension and its tag, its centre and its measure,
  its length, area or volume, for the carry onto Netgen's shapes (§ 8). A
  point's centre is where it lies, and its measure 0: Gmsh's OpenCASCADE
  kernel gives a point the origin and 0 (measured 2026-12-09);
- each group the script made that the contract does not promise (§ 3).

The pass-through takes each promised group's dimension from the recipe
document it is handed, never from `groups.json` (§ 5;
[`workflow.md`](workflow.md) § 2.3). An observe stage takes it from the
geometry, linked, and hands
each group's dimension to the person's script
([`models.md`](models.md) § 5.2). With the map (plan § 4, checklist item 14e),
the script reads it as `defs.groups.<group>.dimension`
([`translation.md`](translation.md) § 9).

**A group's level is read from its dimension.** A group of the frame's
dimension is a body; one a dimension below it, a boundary; then two below
and three below ([`translation.md`](translation.md) § 4). What the writer
input holds of each group is stated once, in [`models.md`](models.md)
§ 9.1. What prep does with each line's outcome is stated in § 7 there.
What the engine does not take of what is written is that solve's error, in
the engine's words. The map's row for each level of group decides what is
written on it ([`translation.md`](translation.md) §§ 4, 6.2): the writer
takes each condition's row at its group's level. A group of a dimension
the frame holds none of has no level; the component's own finding names
it (§ 3). Not built yet (plan § 4, checklist item 14e, step 5): the
section each line goes in is still decided in the writer, not read from
its row's `section`. Elmer's writer puts a body's material in the body's
Material section and a condition on a body in its Body Force section, and
any other group's lines in a boundary's, its `Boundary Condition`.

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
| NGSolve | Netgen's meshing of the geometry's shapes, `netgen` → the solve | with plan § 4, T, slice 2 (below): the pass-through, `given` → Netgen's reader of Gmsh's mesh, `readgmsh` → the solve | from the geometry: 1, and 2 with slice 2. From a component's own mesh: 1 |

**A converter**, `femkit/data/converters/<name>.toml`, is a tool. It
declares:

- what it `reads`: a mesh;
- the geometry orders it converts;
- the levels it `keeps` in each frame's dimension, by their names:
  `elmergrid` keeps `body` and `boundary` in both
  ([`translation.md`](translation.md) §§ 4, 5);
- its conversion, in words;
- its program and its check, each an entry of `programs.toml` by its path,
  with its arguments ([`workflow.md`](workflow.md) § 2.1);
- what it `writes`: the engine's mesh and its report, `mesh/report`. Where
  the engine reads the mesh as the stage before it wrote it, the converter
  writes the report alone. The mesh it reads is then linked into its run,
  and a stage that takes the mesh takes it from the conversion
  ([`jobs.md`](jobs.md)).

It names no environment and no process count. Not built yet (plan § 4,
checklist item 14e): its document of the groups it keeps is named
`handed`.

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
is its converter's `check`, by its path: `stages/check_report.py` for both
converters femkit ships. The check holds the report, which the program
wrote from the engine's mesh, by the one check of a report (§ 5): every
group it keeps must be there, with its regions and elements. It fails,
naming each group that is not. It records the mesh's files the conversion
writes, and the report, in `outputs.json`, as every check records its
stage's outputs ([`jobs.md`](jobs.md)).

The report is the one home of a group's regions in an engine's mesh, and
nothing copies it:

- the solve takes it, linked, from the stage that wrote it. Its names
  check holds the group names its input uses to the names the report
  lists, before the engine starts ([`models.md`](models.md) § 9.1);
- an observe stage hands it as `case.groups.<name>.regions`
  ([`models.md`](models.md) § 5.2). With the map (plan § 4, checklist item
  14e), the script reads it as `defs.engine.groups.<group>.regions`
  ([`translation.md`](translation.md) § 9);
- a hook of the person's reads it in its run ([`models.md`](models.md)
  § 8.3).

The solve's input names each group by its name, which its engine resolves
to its own numbers when it runs. So prep writes the solve whether or not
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
12). The opener links the mesh folder the solve takes as a folder of the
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
| `readgmsh` | `mesh/msh-2.2` | 1 | every level | `mesh/report`. Its `mesh` is the mesh it reads, linked into its run | Netgen's own reader of Gmsh's mesh, `ReadGmsh`, reads every group by its name. The program reads the mesh so, to write the report. The solve reads the same MSH 2.2 by `ReadGmsh` when it runs |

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

  Not measured: what ElmerGrid does with an element two groups share
  ([`models.md`](models.md) § 9.1), and its numbering in 3-D.
- **NGSolve, a component's own mesh.** This route and its converter,
  `readgmsh`, are not built yet (plan § 4, T, slice 2). Measured 2026-11-28
  on NGSolve and Netgen 6.2.2606:
  - Netgen's reader of Gmsh's mesh, `ReadGmsh` (`netgen.read_gmsh`), reads
    MSH 2.2 and not MSH 4.1;
  - it keeps every group's name: the square's body `square` and its
    boundaries `left`, `right` and `sides`. Each boundary's length is its
    geometry's (1, 1 and 2, to the 12 digits printed);
  - a mesh read so and saved as Netgen's `.vol` crashed the process.

  So no `.vol` is written for it. The pass-through's MSH 2.2 is what
  NGSolve reads, by `ReadGmsh`, when its solve runs. The conversion,
  `readgmsh`, reads it the same way, to write its report alone: each
  group's region names as NGSolve lists them, and its elements. The solve
  takes from the conversion the very mesh it read, linked. Its declared
  limits, each shown:
  - geometry order 1 alone. Gmsh's second-order elements reach NGSolve
    uncurved
    ([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)). So a
    component's own mesh at order 2 has no route in NGSolve, and its prep
    is refused (§ 6);
  - two groups it keeps that share a piece, though groups may overlap
    (§ 7).
    NGSolve gives each element one name. What `ReadGmsh` does with an
    element in two groups is not measured. How NGSolve's input would select
    such a group, by names the engine resolves when it runs, is not
    measured either. Until they are, a statement on such a group is an
    `unsupported` line in the engine's input, as
    [`models.md`](models.md) § 9.1 states it (plan § 4, T). With the map
    (plan § 4, checklist item 14e), that line's row lies in `engine.toml`'s
    `[groups]` ([`translation.md`](translation.md) § 5).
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
    `maxh`. Each other recipe key's mapping onto Netgen's settings is
    measured before its row says `exact`, and is `left_out` until then
    (§ 6).
  - It writes `mesh.vol`, its region map and its report. Its regions are
    the group names themselves, since Netgen's mesh keeps each name. The
    one mesh check (§ 5) holds the region map. A mesher keeps every
    promised group, so its report gives each, and the same one rule holds
    it. Netgen keeps a group of faces, of edges and of points in 3-D. In
    2-D it keeps no group of points: a point named is not kept, and NGSolve
    does not read the mesh Netgen then saves ("co dim 3 elements not
    implemented for dimension < 3"; measured 2026-12-09, Netgen 6.2.2606).
    So such a group is left unnamed, the program's log says so, and the
    mesh check names it. Its `keeps` says so for each frame: every level in
    3-D, `body` and `boundary` in 2-D.
  - Its program is the `netgen` mesher's, `stages/netgen_mesh.py`, a fixed
    program as Gmsh's meshing program is. It reads the recipe and the
    groups through the documents module, as Gmsh's does, and writes its
    report with `stages/report.py`, the report's one writer. Its name is
    not Netgen's: a program's folder is first on its path, so a `netgen.py`
    there would stand in for Netgen's own module (measured 2026-12-09).

  The solve loads `mesh.vol`. Above geometry order 1, it would read the
  same shapes again to curve the mesh from the true geometry, as measured
  below. That comes with plan § 4, T, slice 2.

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
  unit is carried alike (`stages/carry.py`). The tolerance, and the
  measurement it rests on, are the mesher's declaration's
  (`femkit/data/meshers/netgen.toml`).

  A piece that matches none, or more than one, is refused, naming it with
  its values. A sphere's degenerate edges at its poles, three at each,
  share their centre and their measure, 0 (measured 2026-12-09, Gmsh
  4.15.2 and Netgen 6.2.2606). So a group holding such an edge is not
  carried. A
  piece two groups share is named once, by the later group in the order of
  their names, since a shape holds one name, and the log says so. A group
  left with no element is named by the mesh check. The two engines solve
  different meshes of one geometry. Each is held to the
  exact answer, and their results are compared at the same cases
  ([`models.md`](models.md) §§ 4.3, 10.1); that comparison, `result
  compare`, is not built yet (plan § 4, T, slice 2).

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
