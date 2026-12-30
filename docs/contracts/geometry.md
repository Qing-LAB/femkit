# Geometry contract — the script and its contract, and the groups of a built geometry

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** this contract decides:

- what a component is;
- the geometry script, and the contract that wraps it;
- what the groups of a built geometry are;
- groups that share a piece: which do, what a statement means on a shared
  piece, what each route's tools keep of one, and the checks of them;
- importing a CAD file;
- the geometry's file format.

Other documents decide these:

- the mesh card, the mesh's check, and how each engine's route realises
  the mesh: [`mesh.md`](mesh.md);
- how a route composes the stages, and how they are declared, chained and
  run: [`workflow.md`](workflow.md) and [`jobs.md`](jobs.md);
- where these files sit: [`projects.md`](projects.md) § 2;
- what a script reads through `defs`: [`translation.md`](translation.md)
  § 9;
- the level a group's dimension gives it:
  [`translation.md`](translation.md) § 4;
- the material assignment: [`materials.md`](materials.md) § 5;
- what a physics states on a group: [`models.md`](models.md) § 3.

The reasons are [ADR 0013](../decisions/0013-geometry-scripts.md), with
[ADR 0033](../decisions/0033-a-finding-is-a-fact.md) decision 3 for what a
group is, and
[ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md) for the
geometry's file format.

## The short version

| rule | § |
|---|---|
| A **component** is one geometry: its script and the contract that wraps it. A physics or a mesh recipe serves any component that promises the groups it names | 1 |
| Geometry is the person's: a full, working Python script with Gmsh, written as they like. It reads its values through `defs`, which femkit hands it, and femkit names the file it writes ([`translation.md`](translation.md) § 9) | 2 |
| A **contract** wraps the script. It states the files the script reads, checked before it runs, and the outputs it promises, checked after. A mesh is among the outputs when the script meshes too | 3 |
| Downstream parts name only the **groups the contract promises**, so a pairing is checked before anything runs | 3 |
| The geometry and the mesh are phases of the structure. One geometry stage serves every engine, and each engine's route composes the mesh's stages. Each stage is a tool's program wrapped by a contract ([`workflow.md`](workflow.md)) | 4 |
| A **group is its name and its dimension**. The built geometry's check finds each promised group there, at its dimension | 5 |
| Where an engine's input puts a group, on a body or a boundary, is read from its dimension. femkit never judges the geometry | 5 |
| **Groups may share a piece.** Which do is one fact, known once the geometry is built | 5.1 |
| On a shared piece, a fixed value and a material's property are one value, and fluxes and sources add | 5.1 |
| What each converter keeps of a shared piece is declared as measured. One that does not keep it stops at its own check | 5.1 |
| The **groups check**, before the engine, stops a solve that gives one piece two values, or leaves a body piece with no material | 5.1 |
| NGSolve takes a group as the union of its regions | 5.1 |
| **Importing** a CAD file is a script whose input is the file, under the same contract | 6 |
| The geometry's file is **`geometry.xao`**, which keeps both the exact shapes and the group names | 7 |

```mermaid
flowchart LR
    I["definitions,<br/>input files"] --> G["geometry<br/>the person's script,<br/>one for every engine"]
    G --> O["the geometry:<br/>exact shapes +<br/>named groups"]
    G -->|"its check"| GJ["groups.json:<br/>each group's pieces,<br/>so which groups share one"]
    O --> M["mesh, by the engine's route —<br/>Elmer: Gmsh's meshing,<br/>then ElmerGrid's conversion;<br/>NGSolve: Netgen"]
    R["mesh recipe:<br/>what mesh is wanted"] --> M
    GJ --> M
    M --> N["the engine's mesh:<br/>the same groups, each whole +<br/>its report: each group's regions"]
    P["physics, materials,<br/>numerics"] -->|"what the solve states<br/>on its groups"| C["the groups check,<br/>before the engine"]
    P -->|"the solve's input"| S
    GJ --> C
    C -->|"one value on each piece"| S["solve<br/>the engine's run"]
    N --> S
    S --> E["results"]
```

The geometry and the mesh are made by stages of their own (§ 4), and so is
the solve. The stage that makes the engine's mesh checks that every group
came through. A converter's check also stops where its tool does not keep a
piece two groups share. In the solve's run, the groups check runs before
the engine starts. It holds what the solve states on its groups to the
built geometry, so no piece reaches the engine with two values, and no body
piece without a material (§ 5.1; [`mesh.md`](mesh.md) § 3).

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
Gmsh, written as they like. femkit never generates or rewrites it. femkit
reads the script without running it, to find what it reads of `defs` and
what it imports ([`translation.md`](translation.md) § 9).

The script builds the shapes. It names the groups the rest of the project
needs, which Gmsh calls physical groups. Then it writes the geometry.
Meshing is the next phase, which each engine's route realises
([`mesh.md`](mesh.md) § 3). The exception is a script that meshes too,
because it makes a mesh a recipe cannot state. Its contract then declares
that mesh (§ 3).

- **Its name is fixed**: `components/<c>/geometry.py`, beside its contract
  ([`projects.md`](projects.md) § 2). So no file names it.
- **The values it reads are definitions**
  ([ADR 0021](../decisions/0021-definitions.md)), computed ones included.
  It reads them through `defs`, `import project.definitions as defs`
  ([`translation.md`](translation.md) § 9).
  - A length is `defs.frame.<name>`, in the frame's unit, never in SI,
    because the drawing's tolerances are lengths in its own unit. It is the
    nearest double to the case's exact value ([`core.md`](core.md) § 11,
    `Units.nearest`).
  - An angle or a number is `defs.<name>`, an angle in degrees.
  - The values are taken from the case, which records each value it got.
    The geometry stage's folder holds them in the values document prep
    wrote: the values the script reads, and no others.
  - A read naming no definition, or one the script cannot read, is a
    finding of `project check` at its line, before any job.
- **The hand-over.** The script is run as `python geometry.py OUTPUT
  [MESH]`. It runs in its geometry stage's run, in the environment the run
  layer's table names for the geometry ([`jobs.md`](jobs.md) § 1.3). The
  files its contract declares lie beside it, at their paths from the
  component's folder (§ 3).
  - `OUTPUT` is the path of the file the script writes, with
    `gmsh.write(OUTPUT)`: `geometry.xao`. Its extension, and so its format,
    is femkit's choice (§ 7), never the script's.
  - `MESH` is given only when the contract declares a mesh. It is the path
    of the mesh the script writes, with `gmsh.write(MESH)`: `mesh.msh`,
    Gmsh's MSH 2.2 as text. The script first sets `Mesh.MshFileVersion` to
    2.2 and `Mesh.Binary` to 0.

  femkit runs the script through its program for a geometry script,
  `programs/runners/drawing.py`, from the zip ([`jobs.md`](jobs.md) § 1.1).
  That program binds `project.definitions` to the values document, then
  runs the script as Python runs a file, with the arguments
  `OUTPUT [MESH]`. A script that hard-codes every size reads nothing under
  `defs`. By hand, `python geometry.py OUTPUT [MESH]` does the same, with
  the module `project stubs` writes on Python's path
  ([`translation.md`](translation.md) § 9). femkit's templates are written
  to this hand-over.
- **What a script may import:**
  - what its environment's definition declares it provides,
    `[provides] modules` (`femkit/data/environments/gmsh.toml` for
    `gmsh`);
  - the packages its project lists in its project file's `[packages]`;
  - a zip module of its project's `modules/` folder
    ([`models.md`](models.md) § 2);
  - `project.definitions`, as `defs`;
  - any module of Python's standard library.

  The one static reader holds its imports, as it holds `observe.py`'s and
  `definitions.py`'s ([`models.md`](models.md) §§ 3, 5.2). An import of
  anything else is `bad-import`, a finding of `project check` at its line,
  before any job runs. Its fix is the package added to the project's list,
  as a conda or a pip package, or to the environment's definition. It is
  never installed into the environment by hand
  ([`envs.md`](envs.md) § 3.6).
- **Where a script starts.** A new component starts from one in femkit's
  project templates ([`projects.md`](projects.md) § 7): the Laplace
  square's rectangle, or the layered capacitor's two layers. A test runs
  each, so none goes stale. A geometry chapter of the manual, with worked
  examples each run by a test, is not built yet (plan § 4, T). Until it is
  written, the manual's chapter 3 shows the script and its contract.
  Geometry is the person's work. femkit gives a start and the rules,
  nothing more.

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
    does where an engine's input puts each group (§ 5).
  - Its `unit` is the unit of every number the script writes, and of every
    length handed to it. Only the script's own numbers are bare. Every
    coordinate written anywhere else in a project is a length with its
    unit ([`models.md`](models.md) § 3).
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
- **Inputs.** `[inputs.files]` names each file the script reads, by its
  path from the component's folder, with its SHA-256. The door forms the
  path, and holds it to the form of a declared file's path
  ([`projects.md`](projects.md) § 6). A file whose digest differs is a
  finding, and its right value is the digest the file has now.
- **Groups.** `[groups]` names each group the script promises, with its
  dimension: the frame's for a body, one less for a face, 1 for an edge in
  3-D, and 0 for a point. A dimension below 0 or above the frame's is a
  finding at the group, `impossible-dimension`. Its choices are 0 to the
  frame's dimension.
- **A mesh.** `[outputs] mesh = { order = N }` says that the script meshes
  too. It writes `MESH` at geometry order `N`, which is 1 or 2, as a
  recipe's is ([`mesh.md`](mesh.md) § 1). Every promised group is a named
  group of that mesh. This declaration is the one home of the fact that the
  component's mesh is its script's. Every engine then starts its route from
  that mesh. The pass-through takes it on unchanged, under the mesh's check
  ([`mesh.md`](mesh.md) § 2), and its declared order is the mesh's
  ([`workflow.md`](workflow.md) § 2.3).
- **Before the script runs**, femkit checks that every declared file is
  there and matches its SHA-256, and that each definition the script reads
  exists and is one a geometry script may read (§ 2). Otherwise the stage
  is refused, naming what is missing.
- **After it runs**, femkit checks:
  - the file femkit named exists;
  - every promised group is in it, with its dimension, and is not empty;
  - it holds nothing of a dimension above its frame's. This is a fact of
    the file against what its contract states: a file the contract calls
    2-D holds no volume;
  - where the contract declares a mesh, every promised group is in the
    mesh, by the one rule of a mesh's groups ([`mesh.md`](mesh.md) § 2).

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
translation's. They are made when the study is prepared for a chosen
engine ([`framework.md`](framework.md) § 7):

- one geometry stage, general, which every engine's route reads;
- the stages the engine's route composes for the mesh: a meshing, and a
  conversion where the route has one.

Each stage is a tool's program, wrapped by a contract:

- the geometry stage's contract is this document's § 3;
- a meshing stage's is the mesh's check ([`mesh.md`](mesh.md) § 2), with its
  mesher's definition;
- a conversion's is its converter's declaration ([`mesh.md`](mesh.md) § 3).

How the stages are composed, declared, named, chained and shown is
[`workflow.md`](workflow.md)'s. How each is written as a stage folder, put
in a job and run is [`jobs.md`](jobs.md)'s.

## 5. The groups of a built geometry

A group is its name and its dimension
([ADR 0033](../decisions/0033-a-finding-is-a-fact.md) decision 3). femkit
never judges what a group is in the geometry, such as whether a face lies
on the outside or between two bodies. Of what is stated on a group, it
judges nothing beyond whether its kind stands at the group's level, which
the group's declared dimension gives (below).

- A condition or a source stands on any group the component promises at a
  level its kind stands on, as its formulation declares from its science
  document ([`models.md`](models.md) §§ 4.3, 5.1). So a condition of a
  face kind stands on any face, outer or between two bodies. What it means
  there is the science document's
  ([`../science/electrostatics.md`](../science/electrostatics.md) § 3).
- A material fills any group the component promises
  ([`materials.md`](materials.md) § 5).
- Groups may overlap, and may share a piece (§ 5.1).

The geometry stage's check writes what it found into `groups.json`:

- each promised group's dimension, and its pieces: the geometry's entities
  in it;
- each group the script made that the contract does not promise (§ 3).

Each piece has its dimension and its tag, its centre, and its measure, its
length, area or volume. The centre and the measure are for the carry onto
Netgen's shapes ([`mesh.md`](mesh.md) § 3).

- A point's centre is where it lies, and its measure 0. Gmsh's OpenCASCADE
  kernel gives a point the origin and 0 (measured with Gmsh 4.15.2).
- A piece of the frame's dimension, a body, also lists its faces, each by
  its tag: those on its surface, as Gmsh gives a body's boundary, and those
  inside it, as Gmsh gives the entities embedded in a body (§ 5.1). A face
  made inside a body by Gmsh's fragment is embedded in it, not on its
  boundary (measured with Gmsh 4.15.2: a sheet inside a box, a segment
  inside a square).

**A group's level is read from its dimension**
([`translation.md`](translation.md) § 4). The map's row for the group's
level decides what an engine's input writes on it
([`translation.md`](translation.md) § 6.2). What the writer input holds of
each group is [`translation.md`](translation.md) § 7.1's, and what prep does
with each line is [`models.md`](models.md) § 7's.

### 5.1 Groups that share a piece

One piece of the geometry, a body, a face, an edge or a point, may lie in
two groups. A face group `sides` may hold the edge that a face group
`bottom_a` is made of. A body group `all` may hold the two bodies `left`
and `right`. A statement on a group holds on every piece of it, a shared
piece among them. Groups that only meet, as two faces meet at a corner,
share no piece: the corner is a point of neither group.

**What two statements mean on one piece.** Each holds there, as written:

- A value that fixes the unknown, and a material's property, are one value
  on a piece. Two groups that give one piece two different values of
  either cannot both hold. The groups check stops the run (below).
- A flux, a charge on a face and a source in a body are each a term over
  its whole group. On a shared piece the terms of both groups add. Elmer
  adds them so: two surface charges on one face, ε0 and 2ε0, give the
  potential of one charge of 3ε0 (measured with Elmer 26.2, in 2-D and
  3-D).

An engine's mesh gives each of its elements one name. So a tool that makes
or reads it may keep a shared piece in one group alone, or twice. That
would change the problem without a word. femkit handles it by one fact,
one declaration and two checks, each with one home:

```mermaid
flowchart LR
    GE["the geometry's check"] --> F["1 · the fact<br/>groups.json: each group's pieces,<br/>and each body's faces"]
    T["each converter"] --> D["2 · the declaration<br/>keeps_shared: the levels where<br/>a shared piece reaches the engine<br/>in every group, as measured"]
    F --> TC["3 · the converter's own check,<br/>once it made the engine's mesh:<br/>a shared piece it does not keep"]
    D --> TC
    F --> C["4 · the groups check,<br/>the solve's run, before the engine:<br/>two values on one piece,<br/>a body piece with no material"]
    U["what the solve states:<br/>its values that fix the unknown,<br/>its materials' values"] --> C
    TC -->|"every group whole"| C
    C -->|"one value on each piece"| S["the engine runs"]
    TC -->|"otherwise"| X["the run stops,<br/>naming the groups"]
    C -->|"otherwise"| X
```

1. **The fact: which groups share a piece.** The geometry stage's check
   writes each group's pieces into `groups.json`, and for each piece of a
   body, its faces: on its surface and inside it (§ 5). Which groups share
   a piece is read from there by one function, `programs/mesh_report.py`'s
   `sharing`, each piece known by its dimension and its tag. So it is
   known once the geometry is built, before any mesh. The geometry's check
   says each pair in its run's log, such as
   `` `bottom_a` and `sides` share 1 1-D piece ``.
2. **The declaration: what each converter keeps of a shared piece.** Every
   mesher femkit ships leaves each group whole, a shared piece in each of
   them. That is measured below for bodies and faces. Edges and points are
   not measured. So only a converter, the tool that turns the mesh into the
   engine's own, can fail to keep a shared piece. Each converter states
   `keeps_shared`, for each frame's dimension, beside the levels it keeps,
   `keeps` ([`mesh.md`](mesh.md) § 3; [`workflow.md`](workflow.md) § 2.3).
   It names the levels at which a piece two of its groups share reaches the
   engine's solve in each of them, each group's statement holding on it as
   above. Each value rests on a measurement:

   | tool | a shared piece | measured with |
   |---|---|---|
   | `gmsh`, Gmsh's meshing | in each group: its MSH 2.2 writes an element of two groups once for each | Gmsh 4.15.2 |
   | `given`, the pass-through | in each group: it passes on unchanged the MSH 2.2 Gmsh wrote for the component's script | Gmsh 4.15.2, as for `gmsh` |
   | `elmergrid`, ElmerGrid's conversion | `keeps_shared`: a boundary, not a body | Elmer 26.2 |
   | `readgmsh`, Netgen's reader of Gmsh's mesh | `keeps_shared`: none | NGSolve 6.2.2606 |
   | `netgen`, Netgen's meshing | in each group: femkit's carry names a shared piece after every group that holds it (below), and NGSolve takes a group as the union of its regions | NGSolve and Netgen 6.2.2606 |

   What each measurement found:

   - **Gmsh's meshing**, in 2-D: where `sides` and `bottom_a` share an
     edge, `sides` holds 20 elements of length 2, and `bottom_a` 5 of
     length 0.5. The halves and the body group `all` of both hold 128, 128
     and 256 triangles. In 3-D, the halves and `all` hold 619, 620 and 1239
     tetrahedra. The outer faces hold 580 triangles of area 6, and the
     bottom face of one half among them 50 of area 0.5. So each group is
     whole.
   - **ElmerGrid's conversion**, in 2-D and 3-D, in both orders of the
     groups: ElmerGrid writes every group whole, as Gmsh does, and
     ElmerSolver takes each element it is given. A boundary element
     written for two groups takes both groups' terms: two charges on one
     face add (above). A body element written for two groups is counted
     twice. With `all` beside the halves, every permittivity 1 and a
     charge on the right side, the potential there is 0.5 for 1.
   - **`ReadGmsh`** names each element after the first group it meets on
     its piece, and adds every line Gmsh wrote, as Netgen's source of it
     shows (`python/read_gmsh.py`). With `sides` first, `bottom_a` is
     gone, and `sides` measures 2.5 for 2. With `bottom_a` first, `sides`
     measures 1.5, and `bottom_a` 1.0 for 0.5.
   - **Netgen's meshing**, in 2-D and 3-D: Netgen keeps the name
     `bottom_a+sides` on the shared edge. Each group, taken as the union
     of its regions, measures its geometry's, each to 3e-14. In 2-D,
     `sides` measures 2 and `bottom_a` 0.5, and `all` 1 and each half 0.5.
     In 3-D, the outer faces measure 6, `bottom_a` 0.5, `all` 1 and each
     half 0.5.

   So each route keeps a shared piece as follows, and the manual's
   chapter 7 says the same, for the person choosing an engine:

   - Elmer's routes keep a shared boundary piece, and no shared body
     piece;
   - NGSolve's route from the geometry keeps every shared piece;
   - NGSolve's route from a component's own mesh keeps none.
3. **Where a converter does not keep it: its own check.** Once its tool
   made the engine's mesh, a converter's check holds the groups it keeps
   by the one rule of a mesh's groups ([`mesh.md`](mesh.md) § 2). Beside
   them, it reads two things:
   - its tool's `keeps_shared`, which its `handed` document carries beside
     the groups it keeps;
   - the built geometry's `groups.json`, taken from the run its mesh was
     made from.

   Where two groups it keeps share a piece at a level its `keeps_shared`
   leaves out, the check fails, `shared-not-kept`. It names both groups,
   the piece by the word for its level, such as a face or a body
   ([`translation.md`](translation.md) § 4), and the tool. No stage takes
   the mesh.

   It fails whether or not a study uses those groups, and the same way
   whatever the order the script named them in, since the engine would
   hold them wrong:
   - `ReadGmsh` gives the piece to one group, and holds it twice there;
   - ElmerSolver counts twice a body element ElmerGrid wrote for two
     groups.

   A group that the one rule fails too, as `bottom_a` lost by `ReadGmsh`,
   is named once, by this check. So a component whose groups share a body
   piece stops at ElmerGrid's conversion. One whose groups share any piece
   stops at `readgmsh`'s, before NGSolve's solve.
4. **The groups check, before the engine.** It is the solve kind's
   `before`, `programs/stages/check_groups.py`, run in the solve's run
   before the engine starts ([`workflow.md`](workflow.md) § 2.1). It reads
   two documents:
   - the built geometry's `groups.json`, from the run the solve's mesh was
     made from;
   - the `on_groups` document prep wrote from the solve's input. It holds
     each group the input states something on, with its level. At each set
     of the case's loop, it holds the value of each condition that fixes
     the unknown ([`models.md`](models.md) § 4.3). It holds the properties
     the formulation reads, and, at each set, each body's value of each
     ([`materials.md`](materials.md) § 6).

   In a run of sets, each set's run reads its own `on_groups`, that set's
   alone, so a set it stops stops alone. A loop the engine runs is one run.
   Its check reads every set's and runs once, and a set it stops stops the
   run ([`jobs.md`](jobs.md) § 5.6).

   Each group that fixes the unknown covers its pieces. A body it holds
   covers its faces too, on its surface and inside it
   ([`models.md`](models.md) § 4.3). A piece some group holds reads no
   property, so no property is compared there, and none is asked of it.

   It stops the run before the engine, naming the groups:
   - `two-values`, where two groups give one piece two values of one thing
     at a set. Either each fixes the unknown, at different values, on a
     piece both cover, as a face fixed at 2 V on the surface of a body
     held at 1 V. Or each fills a body piece they share with a material
     whose property the formulation reads, at different values. The
     unknown, or the property, cannot take both there. The check names
     both groups, what they set, both values and the set. The same value
     on both stands. So one material named on both groups stands, and so
     do two materials with the same value of the property.
   - `unassigned`, where a piece of a body group, in which the formulation
     reads a property, takes a material from no group and is held by none.
     It names the body groups and the properties. So a body group whose
     every piece another group fills needs no material of its own: `all`
     over `left` and `right`, each its own dielectric. It is checked here,
     not by `project check`, which reads the files alone and cannot know a
     group's pieces.

   It runs after the mesh, before the engine, because a mesh is made from
   the geometry, the recipe and its mesher alone ([`mesh.md`](mesh.md) § 2).
   A condition or a material changed to answer the check makes no mesh anew:
   the next run takes the mesh already made.

Each stop is recorded as data, its code and its sentence: the converter's
in its run's `checked.json`, the groups check's in its run's `before.json`
([`jobs.md`](jobs.md) § 5.1). So `case show` says it, and a test reads its
code, never its words.

**NGSolve takes a group as the union of its regions.** NGSolve's mesh
gives each element one region. So the shape of a piece that two groups
share is named after both, in the order of their names, joined by `+`:
`bottom_a+sides`. A piece in one group alone is named by that group. The
report lists each group's regions ([`mesh.md`](mesh.md) § 3): `sides`
holds `sides` and `bottom_a+sides`, and `bottom_a` holds `bottom_a+sides`.

NGSolve's library selects each group as the union of its regions, by
NGSolve's own selection of regions by name. That selection reads a
pattern, in which `+` has a meaning of its own. So the library escapes each
region's name, as Python's `re.escape` does, and joins them by `|`:
`mesh.Boundaries("sides|bottom_a\+sides")` (measured with NGSolve
6.2.2606, above). What each of its functions does on a shared piece, by the
meaning above, is [`translation.md`](translation.md) § 14.3's. Elmer needs no
such step: ElmerGrid keeps a shared boundary piece under each group by itself,
as measured.

## 6. Importing a CAD file

Importing is a geometry script whose declared input is the file, under the
same contract. femkit's standard import script is not built yet (plan § 4,
T). It will be copied in as the component's `geometry.py`, with a
contract such as this one:

```toml
[inputs.files]
"bowtie.step" = "…"                   # its SHA-256

[groups]
gold_left = 3                         # a body the file names "gold_left"
outer     = 2                         # faces the script picks out
```

The standard import script will read the file, and take the bodies' names
from it. It will leave a marked place for the person to pick out the faces
the file does not name. Measured with Gmsh 4.15.2, on a STEP file whose
parts' product names were set by hand: Gmsh reads each part's product name
into its solid's entity name, at the end of a path such as
`Shapes/…/gold_left`, and makes no physical group of it. A name set in the
solid's own field is not read. Whether FreeCAD writes the names is not
measured.

## 7. The geometry's file format

The geometry stage writes a file that keeps both the exact shapes and the
group names, so a mesher meshes the true curves and keeps the names:
**`geometry.xao`**, the OpenCASCADE shapes with their groups. Measured with
Gmsh 4.15.2: the Laplace square, written to it and opened again, kept every
group and the exact shapes (lines, a plane). Why no other format is chosen
is [ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)'s.
