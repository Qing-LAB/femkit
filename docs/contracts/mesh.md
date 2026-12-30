# Mesh — from your geometry to the mesh each engine reads

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** this contract decides:

- the mesh card, `mesh/<recipe>.toml`, the mesh's engine-neutral
  description;
- the mesh's check;
- how each engine's route realises the mesh: its meshers, its
  conversions, how each card key maps onto their settings, and the report
  of each group's regions.

Other documents decide these:

- what a component is, the geometry script and its contract, the groups
  of a built geometry, and groups that share a piece, with what each
  route's tools keep of one: [`geometry.md`](geometry.md);
- an engine's route, as its `engine.toml` declares it, and the mesh cut for
  the solve's process count: [`definitions.md`](definitions.md) § 4;
- how a route composes the stages, and how they are declared, chained and
  run: [`workflow.md`](workflow.md) and [`jobs.md`](jobs.md).

The reasons are [ADR 0012](../decisions/0012-one-mesh-path.md),
[ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md),
[ADR 0021](../decisions/0021-definitions.md),
[ADR 0027](../decisions/0027-the-translation.md),
[ADR 0033](../decisions/0033-a-finding-is-a-fact.md),
[ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md) and
[ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md).

## The short version

| rule | § |
|---|---|
| The **mesh card**, `mesh/<recipe>.toml`, says what mesh is wanted, never how a tool makes it: the size everywhere and on named groups, how fast elements grow away from a group, and the geometry order. It names groups only, and no mesher | 1 |
| The chosen engine's route **realises the card** by that engine's standard steps, and does nothing you did not ask for. Each mesher's program turns each setting into its tool's own, and hands each value as you wrote it | 1, 3 |
| A table named after a mesher, `[gmsh]` or `[netgen]`, holds **that tool's own options**, by its own names. It is handed to that mesher alone, as written, after femkit's settings, so yours win. femkit reads nothing inside it | 1 |
| Every rule a card's values follow is checked by `project check`, before anything runs | 1 |
| The **mesh's check** holds only that every promised group is in the mesh, by its name, at its dimension, with elements. One rule holds a mesh's groups wherever they are checked | 2 |
| femkit **never judges the mesh**: the mesh's check never measures or judges the elements. When a tool fails, you see its own words and its log | 2 |
| **Each engine** has a route to the mesh from your geometry, and may have one from a mesh your script writes. A route names its meshers and conversions. Every route's mesh is in the unit you drew in, and nothing rescales it | 3 |
| A mesh cut for several processes is **the solve's own**, made in the solve's run, never by a stage | 3 |
| A **converter** turns a mesh into the engine's own, or reads it as it is. Its check also stops where its tool does not keep a piece two groups share | 3.1 |
| The stage that makes the engine's mesh writes its **report**: each group's regions, as the engine names them. It is their one home | 3.1 |
| What each tool keeps of a mesh is measured, for ElmerGrid, Netgen's reader of Gmsh's mesh and Netgen's meshing | 3.2–3.4 |
| NGSolve's solve **bends Netgen's mesh** to the geometry order, from the geometry's shapes, which Netgen gives on | 1, 3.4 |

## 1. The mesh card — `mesh/<recipe>.toml`

A recipe is the mesh's **engine-neutral description**. It says what mesh
is wanted, never how a tool makes it:

- the mesh's size over the whole geometry, and on named groups, the
  smallest where two meet;
- how fast elements grow away from a group;
- the **geometry order**: how closely elements follow a curved surface.

The geometry order of a mesh made from the geometry lives here alone,
since it changes the mesh itself. A component whose script writes its own
mesh states that mesh's order in its contract
([`geometry.md`](geometry.md) § 3), and the pass-through that takes the
mesh on honours no recipe key ([`workflow.md`](workflow.md) § 2.3).

A recipe names groups only, so it serves every component that promises
them. A point the mesh must contain is a point group the script promises
([`geometry.md`](geometry.md) § 3), given a size in `sizes`. A recipe adds
no geometry of its own.

**A recipe names no mesher**
([ADR 0027](../decisions/0027-the-translation.md) decision 1). A study
pairs a recipe with its component, and names no engine. An engine is
chosen to solve the study with `study prep --engine`. That engine's route
then realises the recipe as its best practice (§ 3): its meshers and
conversions, and how each key maps onto their settings. A table of a
mesher's own options (below) chooses no mesher: it applies where that
mesher meshes the recipe, and nowhere else. A file that writes `mesher`
does not load: it is an unknown key, refused at the key
([`core.md`](core.md) § 2), as a study's `engine` is.

Each engine meshes its own way, so the two engines' meshes of one case
differ. Each engine's solve is held to the exact answer, and the two are
compared as results at the same case, by `result compare`
([`models.md`](models.md) §§ 4.3, 10.1, 11.1).

Its keys are `size`, `order`, `sizes` and `growth`, and a table of each
mesher's own options. Each key's type, its default and what it holds are
the `Recipe` model's, on its format page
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

[gmsh]                         # Gmsh's own options, by Gmsh's own names
"Mesh.Algorithm" = 6

[netgen]                       # Netgen's own, by Netgen's
curvaturesafety = 2.0
```

A recipe's values are what a study's axis varies, by their address, such
as `mesh:fine:size`, `mesh:fine:sizes.gap` or `mesh:fine:order`, for a
convergence ladder ([`projects.md`](projects.md) § 5;
[`models.md`](models.md) § 5.1). Each is written in the one quantity form:
`{value, unit}`, or a definition's name ([`core.md`](core.md) § 11;
[ADR 0021](../decisions/0021-definitions.md)).

**A mesher's own options** stand in a table named after it, `[gmsh]` or
`[netgen]`. Each entry is one of the tool's options, by the tool's own
name, with its value: a number, a truth, a text or a list of them. The
mesher's program hands each to its tool as written, after femkit's own
settings, so yours win:

- Gmsh sets each by `gmsh.option.setNumber`, a text by
  `gmsh.option.setString`, before it meshes.
- Netgen takes each as a keyword of `GenerateMesh`, after `maxh` and
  `grading`.

An option the tool refuses stops the mesh stage, with the tool's own words
(§ 2). femkit reads no name or value inside the table. A table named after
no mesher that takes options is a finding at its key, `no-such-tool`,
naming the meshers that do. Which meshers do is their declaration's, its
`options` the table's help line ([`workflow.md`](workflow.md) § 2.3). A
mesh stage is handed its own mesher's table alone, in its recipe document,
so another mesher's never changes it.

**Each mesher's program maps each key onto its tool's settings.** Every
engine whose route uses that mesher shares its program. femkit hands each
value as written. How closely the tool's mesh follows it is the tool's,
and femkit does not judge the mesh (§ 2).

- **In Gmsh's terms**, which Elmer's route uses:
  - Gmsh's meshing reads `size` as the largest element size
    (`Mesh.MeshSizeMax`). It takes no size from points, curvature or the
    boundary, so the recipe alone sets it.
  - It reads each of `sizes` as a size field that starts at the group:
    the distance from a point, an edge or a face group, or a constant size
    inside a body group. The size grows at `growth` until it reaches
    `size`. Where size fields meet, the smallest applies.
  - It reads `order` as the element order. A second-order mesh is bent
    onto the geometry's true surfaces.
- **In Netgen's terms**, which NGSolve's route uses:
  - `size` is Netgen's largest element size (`maxh`).
  - `order` is the order NGSolve's solve bends Netgen's mesh to, from the
    geometry's shapes, which Netgen gives on
    ([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md);
    § 3.4).
  - `sizes` are Netgen's local sizes: each group's size is set as Netgen's
    `maxh` on its pieces' shapes. On a point, an edge or a face it is the
    size there. On a body it is the largest size inside it. On a piece two
    sized groups share, it sets the smaller.
  - `growth` is Netgen's `grading`: the size grows by `grading` times the
    distance, one box of its tree at a time (`libsrc/meshing/localh.cpp`,
    `LocalH::SetH`, Netgen 6.2.2606). A recipe that states no growth leaves
    Netgen's own grading, 0.3 ("grading: float = 0.3", its
    `MeshingParameters`, Netgen 6.2.2606).

**Every rule a recipe's values follow is the recipe's check's**
(`femkit/geometry/recipe.py`). `project check` finds a broken rule at the
key, and at an axis's value that varies it ([`models.md`](models.md)
§ 5.1), before anything runs. The mesh stage checks only the shape of the
document femkit hands it, never its values.

## 2. The mesh's check

Every stage whose tool is a mesher leaves its mesh with every promised
group as a named group of it. It also writes the region map,
`regions.json`, in one shape for every mesher. The region map gives each
group's name, its dimension and its number of elements.

The mesh's check is one program for every mesher,
`programs/stages/check_mesh.py`. It reads the region map, and the promised
groups from the recipe document it is handed (§ 1). It refuses the mesh,
naming the group, when a promised group:

- is missing from the region map;
- is there at another dimension;
- holds no element.

Where its mesher makes the engine's mesh and writes its report (§ 3.1), as
Netgen's does, the check also holds the report to the promised groups by
the same rule (below), and records the report among the stage's outputs.
A group that holds in neither is named once.

**A mesh's groups are held by one rule**, `programs/mesh_report.py`'s
`held`, over a region map or a report alike. Every group must be there, at
its dimension where the document states one, with at least one element,
and with a region where the document names them. The refusal names each
group that is not. Three checks run it:

- the mesh's check, on the region map, and on the report where its mesher
  makes the engine's mesh (above);
- a converter's check, on its report (§ 3.1);
- the geometry's check, on a mesh the script writes
  ([`geometry.md`](geometry.md) § 3).

A report is held to the groups because a converter can drop a group's
name silently, as ElmerGrid does (§ 3.2). `held` lies in the programs
layer's first level, where femkit's process and a run import it by one
name ([`framework.md`](framework.md) § 1.1).

**femkit never judges the mesh.** The mesh's check holds its groups alone,
and never measures or judges the elements. The mesher answers for its
own mesh, and the engine refuses a mesh it cannot use, in its own words
([ADR 0033](../decisions/0033-a-finding-is-a-fact.md)). When a tool fails,
or gives a poor mesh, you see the tool's own words and its log. A
validation you add to your study may report the elements' sizes, for
information alone ([`validation.md`](validation.md) § 7; not built yet,
plan § 4, H).

A mesh depends on the geometry, the recipe and its mesher alone
([`workflow.md`](workflow.md) § 4). No observable and no physics changes
it.

## 3. Each engine's route to the mesh

**The chosen engine's route realises the mesh**, by that engine's standard
steps, and does nothing you did not ask for
([ADR 0027](../decisions/0027-the-translation.md) decision 1). The route is
declared in the engine's `engine.toml`, by the rules of
[`definitions.md`](definitions.md) § 4: its stages, in order, each a stage
kind with its tool, a mesher or a converter. How each recipe key maps onto
a stage's settings is its mesher's program's (§ 1).

An engine has a route to a mesh from the geometry, and may have one from a
mesh the component's script writes ([`geometry.md`](geometry.md) § 3).
These are the routes femkit ships:

| engine | from the geometry | from the component's own mesh |
|---|---|---|
| Elmer | Gmsh's meshing, `gmsh` → ElmerGrid's conversion, `elmergrid` → the solve | the pass-through, `given` → `elmergrid` → the solve |
| NGSolve | Netgen's meshing of the geometry's shapes, `netgen` → the solve | the pass-through, `given` → Netgen's reader of Gmsh's mesh, `readgmsh` → the solve |

Each stage's check passes before the next stage takes what it made:

```mermaid
flowchart LR
    R["the mesh card"]
    G["the geometry stage:<br/>the shapes and the groups"]
    OWN["the geometry stage, where the<br/>contract declares a mesh:<br/>the script's own mesh"]
    subgraph EL["Elmer's routes"]
        GM["mesh · gmsh<br/>Gmsh's meshing,<br/>then the mesh's check"]
        GV1["mesh · given<br/>the pass-through,<br/>then the mesh's check"]
        EG["convert · elmergrid<br/>ElmerGrid's conversion,<br/>then the converter's check"]
    end
    subgraph NG["NGSolve's routes"]
        NN["mesh · netgen<br/>Netgen's meshing,<br/>then the mesh's check"]
        GV2["mesh · given<br/>the pass-through,<br/>then the mesh's check"]
        RG["convert · readgmsh<br/>Netgen's reader of Gmsh's mesh,<br/>then the converter's check"]
    end
    R --> GM
    R --> NN
    G --> GM
    G --> NN
    OWN --> GV1
    OWN --> GV2
    GM -->|"Gmsh's mesh"| EG
    GV1 -->|"the script's mesh"| EG
    GV2 -->|"the script's mesh"| RG
    EG -->|"Elmer's mesh, its report"| ES["Elmer's solve"]
    NN -->|"Netgen's mesh, its report;<br/>the shapes, given on"| NS["NGSolve's solve"]
    RG -->|"its report;<br/>the mesh it read, given on"| NS
```

Every route makes the mesh in the unit the geometry is drawn in, and
nothing rescales it. How each engine then takes lengths is its `lengths`
([`translation.md`](translation.md) § 6.4).

**A mesh cut for several processes is the solve's own, never a stage's.**
How many processes a solve runs on is how it runs, never what a stage is
made from ([`jobs.md`](jobs.md) § 2;
[ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 8). So Elmer's mesh is cut in the solve's own run, by the cut its
route names, and its conversion is the same whatever the count
([`definitions.md`](definitions.md) § 4; [`jobs.md`](jobs.md) §§ 4, 4.1).
ElmerGrid's cut is measured in § 3.2.

The layers of a perfectly matched layer are layer domains an engine such
as NGSolve needs to truncate an open domain. Whether the geometry script
draws them or the engine's route adds them is not decided yet (plan § 4,
M9).

### 3.1 A conversion, and the report

**A converter**, `femkit/data/converters/<name>.toml`, is the tool of a
conversion. It turns a mesh into the engine's own, or reads it as it is,
and writes its report. It is declared as every mesher and converter is
([`workflow.md`](workflow.md) § 2.3). Its declaration also describes its
conversion in words.

A conversion is handed its `handed` document: the promised groups of the
levels its converter keeps (`femkit/geometry/steps.py`), with the
converter's `keeps_shared` and its name ([`workflow.md`](workflow.md)
§ 4). Its program reads the mesh and that document. Where its engine needs
a mesh of its own, the program converts it from those groups alone. Then
it writes the report. Where the engine reads the mesh the stage before it
wrote, the converter writes the report alone, and gives that mesh on
through its run ([`workflow.md`](workflow.md) § 2.3).

Its check is one program, which every converter femkit ships names:
`programs/stages/check_report.py`. It holds the report to the groups the
conversion keeps, by the one rule of a mesh's groups (§ 2). Two of them
that share a piece at a level its converter's `keeps_shared` leaves out
fail it, `shared-not-kept` ([`geometry.md`](geometry.md) § 5.1). It
records the report, and the engine's mesh where the conversion writes one,
in `outputs.json`, as every check records its stage's outputs
([`jobs.md`](jobs.md) § 5.1).

| converter | reads | keeps | writes | gives | how |
|---|---|---|---|---|---|
| `elmergrid` | `mesh/msh-2.2` | `body`, `boundary` | `mesh/elmer`, `mesh/report` | — | ElmerGrid converts the mesh of those groups alone, then femkit's report step reads each group's number (§ 3.2) |
| `readgmsh` | `mesh/msh-2.2` | every level, in 2-D and 3-D | `mesh/report` | `mesh`, the mesh it read | Netgen's own reader of Gmsh's mesh, `ReadGmsh`, reads every group by its name, to write the report (§ 3.3) |

**The report.** The stage that makes the engine's mesh writes its
**report**, `mesh/report`, beside it. That stage is a conversion, or a
meshing that makes the engine's mesh at once, as Netgen's does. A
conversion keeps the groups of the levels its converter declares, and a
mesher every promised group. The report gives each group it keeps, with
its regions as the engine names them, and its elements there:

- Elmer's regions are whole numbers, read from `mesh.names`;
- NGSolve's are region names, as its reader of the mesh lists them.

One function writes every report, `programs/mesh_report.py`'s `write`.

The report is the one home of a group's regions in an engine's mesh, and
nothing copies it. Each of its readers takes it, linked, from the stage
that wrote it:

- the solve. NGSolve's library selects each group by its regions there
  ([`translation.md`](translation.md) § 14.3);
- an observe stage's run, which adds it to its values document. Its script
  reads it as `defs.engine.groups.<group>.regions`
  ([`translation.md`](translation.md) § 9; [`models.md`](models.md)
  § 5.2);
- a hook of the person's, in its run ([`models.md`](models.md) § 8.3; not
  built yet, plan § 4, M8).

The solve's input names each group by its name, and its engine resolves
the name to its own regions when it runs. So prep writes the solve whether
or not any meshing stage has run ([`models.md`](models.md) § 9.3;
[ADR 0027](../decisions/0027-the-translation.md) decisions 4–5).
[`translation.md`](translation.md) § 7.1 also says what the writer does with a
statement on a group of a level a conversion does not keep.

### 3.2 Elmer: ElmerGrid's conversion

Both of Elmer's routes end in ElmerGrid's conversion, `elmergrid`.

**What ElmerGrid keeps.** Measured with ElmerGrid of Elmer 26.2, on the
MSH 2.2 that Gmsh 4.15.2 writes:

- every body's and face's name is kept, in 2-D and 3-D;
- second order is kept: six-node triangles, three-node edges and ten-node
  tetrahedra, which Elmer reads as curved;
- the output folder's name is cut at its first dot (`-out a.b` writes
  `a`);
- the name of a point group is dropped. In 3-D, an edge or a point group
  makes ElmerGrid read the mesh as 2-D, and drop every body's and face's
  name.

So the conversion gives ElmerGrid the bodies and faces alone: the groups
of the levels `body` and `boundary`. It runs `ElmerGrid 14 2`, and writes
into a folder named without a dot, with `mesh.names` in it. Gmsh's mesh
keeps every promised group, for its region map and the mesh's check. Two
unit cubes with an edge and a point group reach Elmer with both bodies,
the face between them and their outer faces named.

**What ElmerGrid writes.** Measured with ElmerGrid of Elmer 26.2, on a
square meshed by Gmsh 4.15.2, with physical tags chosen by hand: 7 for its
body, `square`, and 11, 12 and 13 for its boundaries:

- it reads MSH 2.2 and MSH 4.1 alike;
- it writes in its folder `mesh.nodes`, `mesh.elements`, `mesh.boundary`,
  `mesh.header`, `mesh.names` and `entities.sif`;
- `mesh.names` holds a line `$ <name> = <number>` for each body and
  boundary, under a comment line for each kind. Each number is Gmsh's
  physical tag (`$ square = 7`, `$ left = 11`);
- with `-autoclean`, the numbers become 1 to n for each kind, and the
  names are kept.

Its numbering in 3-D is not measured.

**Its report** is a step of femkit's own after ElmerGrid, in the same
program, because ElmerGrid writes no report itself. The step reads each
kept group's number from `mesh.names`. It counts each group's elements in
`mesh.elements` (a body) or `mesh.boundary` (a face).

**Its mesh cut for several processes.** Measured with ElmerGrid and
ElmerSolver of Elmer 26.2, on the same square:

- `ElmerGrid 2 2 <folder> -metis <N>` writes `partitioning.<N>/` inside
  the folder, and leaves `mesh.names` beside it;
- `-metis` given to the import itself writes the partitions and no
  `mesh.names`. A run that names its groups then stops at once
  (`ReadTargetNames: Requested the use of entity names but this file does
  not exits: ./mesh/mesh.names`);
- on two ranks, from the mesh cut in place, the square's potential at
  (0.25, 0.5) and (0.75, 0.5) is the one rank's: 0.25 and 0.75, to the 13
  digits Elmer prints.

The cut in the solve's own run, as measured, and the engine test that
holds it are [`jobs.md`](jobs.md) § 4.1's.

What ElmerGrid and ElmerSolver do with **a piece two groups share** is
measured in [`geometry.md`](geometry.md) § 5.1: `elmergrid`'s
`keeps_shared` is `boundary` alone.

### 3.3 NGSolve, from a component's own mesh: `readgmsh`

NGSolve's route from a component's own mesh is the pass-through, then
`readgmsh`, Netgen's reader of Gmsh's mesh.

Measured with NGSolve and Netgen 6.2.2606, on a square's mesh:

- Netgen's reader of Gmsh's mesh, `ReadGmsh` (`netgen.read_gmsh`), reads
  MSH 2.2 and not MSH 4.1;
- it keeps every group's name: the square's body `square` and its
  boundaries `left`, `right` and `sides`. Each boundary's length is its
  geometry's (1, 1 and 2, to the 12 digits printed);
- a mesh read so and saved as Netgen's `.vol` crashes the process.

Measured with NGSolve and Netgen 6.2.2606, on meshes of two bodies that
Gmsh 4.15.2 wrote as MSH 2.2 text:

- `ReadGmsh` keeps every group of every level, by its name, its elements as many
  as Gmsh's. In 2-D: two bodies (128 elements each), four groups of faces
  (10, 10, 20 and 10) and a point (1). In 3-D: two bodies (718 and 737),
  three groups of faces (66 each), an edge (5) and a point (1). Each
  body's area and each face's length is its geometry's, to 2e-14;
- it misreads a second-order mesh: the 2-D mesh is read as a 3-D mesh
  with no volume element, its bodies as boundaries;
- it prints `WARNING: Physical groups detected - Be sure to define them
  for every geometrical entity.` into the run's log. That is its own
  reminder, said of every mesh with named groups.

Since a mesh so read crashes the process when saved as `.vol`, `readgmsh`
writes no mesh of its own. The pass-through's MSH 2.2 is what NGSolve
reads, by `ReadGmsh`, when its solve runs. The conversion reads it the
same way, to write its report alone: each group's region names as NGSolve
lists them, and its elements. It gives the mesh it read on, through its
run, and the solve takes that very mesh, linked. NGSolve counts a group's
elements one way, for Netgen's meshing and for this conversion alike
(`programs/netgen_regions.py`).

A component's own mesh at order 2 goes to NGSolve as the script wrote it.
`ReadGmsh` misreads it (above), and Gmsh's second-order elements reach
NGSolve uncurved
([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)).

**A piece two groups share** does not reach NGSolve whole on this route.
`ReadGmsh` gives each element to one group alone, so `readgmsh`'s
`keeps_shared` is empty, and the converter's check stops such a mesh,
naming both groups and `readgmsh` ([`geometry.md`](geometry.md) § 5.1).
femkit does not rewrite the person's mesh. NGSolve's route from the
geometry keeps such a piece, with a mesh recipe in place of the script's
mesh, and Elmer's keeps a shared boundary piece.

### 3.4 NGSolve, from the geometry: Netgen

NGSolve's route from the geometry is Netgen's meshing, `netgen`, a stage of
its own before the solve
([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md);
[ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)
decisions 10 and 11). NGSolve takes over from the geometry every engine
shares, and no Gmsh mesh lies on this route. The stage runs where the run
layer's table places it ([`jobs.md`](jobs.md) § 1.3), in an environment
that holds Netgen.

Its program is the `netgen` mesher's, `programs/stages/netgen_mesh.py`, a
fixed program, as Gmsh's meshing program is. It reads the recipe and the
groups through the documents module, as Gmsh's does. The stage:

- reads the geometry's shapes as BREP, `geometry.brep`, and the
  geometry's groups, `groups.json`;
- carries each group onto Netgen's shapes (below), before Netgen's
  geometry is built from the shapes. A name set on a geometry already
  built is lost (measured with Netgen and NGSolve 6.2.2606);
- meshes at the recipe's size, as Netgen's largest element size, `maxh`.
  It sets each group's size of `sizes` as `maxh` on the shapes the carry
  found for the group's pieces, and the recipe's `growth` as Netgen's
  `grading` (§ 1);
- gives the geometry's shapes, `geometry.brep`, on through its run, for
  the solve;
- writes `mesh.vol`, its region map and its report.

**Its regions** are the names it gave the shapes: a group's own name, and
the name of each piece the group shares with another, as
[`geometry.md`](geometry.md) § 5.1 names it. The mesh's check holds its
region map and its report (§ 2).

**What Netgen keeps.** Netgen keeps a group of faces, of edges and of
points in 3-D. In 2-D it keeps no group of points: a point named is not
kept, and NGSolve does not read the mesh Netgen then saves ("co dim 3
elements not implemented for dimension < 3"; measured with Netgen
6.2.2606). So such a group is left unnamed, the program's log says so,
and the mesh's check names it. Its `keeps` says so for each frame: every
level in 3-D, `body` and `boundary` in 2-D.

**The solve bends the mesh.** The solve loads `mesh.vol` as it is. It
takes the geometry's shapes, which Netgen gives on, from the run its mesh
was made from, as it takes `groups.json` ([`workflow.md`](workflow.md)
§ 2.1). It sets them as the mesh's geometry, then bends the mesh to the
case's geometry order, by NGSolve's `Curve`. Measured with NGSolve and
Netgen 6.2.2606:

- a mesh made in one process and curved in another, which reads the
  shapes again, is curved as one made and curved in a single process
  ([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)
  decision 1);
- a mesh saved as `mesh.vol` in one process loads in another with every
  name.

**The carry.** Netgen reads STEP, BREP and IGES, not `.xao`, and Gmsh's
BREP and STEP keep no group names (measured with Gmsh 4.15.2 and Netgen
6.2.2606). So the geometry stage also writes its shapes as BREP, and each
group is carried onto Netgen's shapes from `groups.json`, by its pieces'
centre and measure, never by their order. The geometry stage's check gives
each piece there its centre and measure, as Gmsh reads them from the
geometry. Netgen lists a piece that several others share once for each of
them (measured with Netgen 6.2.2606), so no position matches. Each of
Gmsh's pieces matches one of Netgen's distinct pieces by its centre and
measure.

A piece and one of Netgen's shapes match where each coordinate of their
centres, and their measures, differ by at most the tolerance the mesher
declares times the geometry's extent, the diagonal of its bounding box,
raised to the piece's dimension for a measure. So a geometry drawn in any
unit is carried alike (`programs/stages/carry.py`). The tolerance, and the
measurement it rests on, are the mesher's declaration's
(`femkit/data/meshers/netgen.toml`).

A piece that matches none, or more than one, is refused, naming it with
its values. A sphere's degenerate edges at its poles, three at each, share
their centre and their measure, 0 (measured with Gmsh 4.15.2 and Netgen
6.2.2606). So a group holding such an edge is not carried.
