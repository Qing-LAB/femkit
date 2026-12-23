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

- what a component is, the geometry script and its contract, and the
  groups of a built geometry: [`geometry.md`](geometry.md);
- how a route composes the stages, and how they are declared, chained and
  run: [`workflow.md`](workflow.md) and [`jobs.md`](jobs.md).

The reasons are [ADR 0012](../decisions/0012-one-mesh-path.md),
[ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md),
[ADR 0021](../decisions/0021-definitions.md),
[ADR 0027](../decisions/0027-the-translation.md),
[ADR 0033](../decisions/0033-a-finding-is-a-fact.md),
[ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md) and
[ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md).

## The mesh layer on one page

**What it does.** It turns your geometry into the mesh the chosen engine
reads, by that engine's standard steps, and does nothing you did not ask
for.

**In:**

- your geometry: the shapes and named groups your script writes
  ([`geometry.md`](geometry.md) § 3), or a mesh your script writes itself;
- your mesh card, `mesh/<name>.toml` (§ 1).

**Out:** one mesh the engine reads, with every group you promised under
its name, in the unit you drew in. Nothing is rescaled. Beside it, a
report of each group's regions, as the engine numbers them (§ 3).

**The mesh card** has two parts (§ 1):

- the common settings every mesher takes: `size`, `sizes` per group,
  `growth` and `order`. Each mesher's program turns them into its tool's
  own words, such as `size` into Netgen's `maxh`, and hands each value as
  you wrote it;
- one table per mesher, `[gmsh]` or `[netgen]`, of that tool's own options
  by its own names. Each is handed to its mesher alone, after femkit's
  settings, so yours win.

**A mesher plugs in** with two things: one file,
`femkit/data/meshers/<name>.toml`, naming its program, its check and what
it reads and writes ([`workflow.md`](workflow.md) § 2.3); and one program
that turns the common settings into its tool's words, adds your table,
runs the tool, and writes the mesh and its region map. A converter plugs
in the same way, from `femkit/data/converters/<name>.toml` (§ 3). Where
each runs is the run layer's ([`jobs.md`](jobs.md) § 1.3).

**Each engine names its own steps**, in its `engine.toml` (§ 3):

| engine | from your geometry | from your script's own mesh |
|---|---|---|
| Elmer | Gmsh meshes at your order, then ElmerGrid converts | the mesh passed on, then ElmerGrid converts |
| NGSolve | Netgen meshes, and the mesh goes on with your shapes; NGSolve's loader bends it to your order | the mesh passed on, then Netgen's reader of Gmsh's mesh reads it as it is |

**What femkit checks:** only that every group you promised is in the
mesh, by name, at its dimension, with elements (§ 2), and, where a
converter makes the engine's mesh, that no two groups it keeps share a
piece at a level it loses (`shared-not-kept`,
[`geometry.md`](geometry.md) § 5.1). The mesh layer never measures or
judges the elements. A validation you add to your study may report their
sizes, for information alone ([`validation.md`](validation.md) § 7; not
built yet, plan § 4, H).

**When a tool fails** or gives a poor mesh, you see the tool's own words
and its log. An option the tool refuses stops that mesh stage.

## 1. The mesh card — `mesh/<recipe>.toml`

A recipe is the mesh's **engine-neutral description**. It says what mesh
is wanted, never how a tool makes it:

- the mesh's size over the whole geometry, and on named groups, the
  smallest where two meet;
- how fast elements grow away from a group;
- the **geometry order**: how closely elements follow a curved surface.

The geometry order lives here alone, since it changes the mesh itself. A
recipe names groups only, so it serves every component that promises them.
A point the mesh must contain is a point group the script promises
([`geometry.md`](geometry.md) § 3), given a size in `sizes`. A recipe adds
no geometry of its own.

**A recipe names no mesher** (the person, 2026-11-28: "on the flow chart,
this would be a high level description for the mesh (uniform etc) and these
options will be translated into actual operations at engine level";
[ADR 0027](../decisions/0027-the-translation.md) decision 1). A study pairs
a recipe with its component, and names no engine. An engine is chosen to
solve the study with `study prep --engine`. That engine's route then
realises the recipe as its best practice (§ 3): its meshers and
conversions, and how each key maps onto their settings. A table of a
mesher's own options (below) chooses no mesher: it applies where that
mesher meshes the recipe, and nowhere else.

Each engine meshes its own way, so the two engines' meshes of one case
differ. Their solves are compared as results at the same case
([`models.md`](models.md) § 10.1). A file that writes `mesher` does not
load: it is an unknown key, refused at the key ([`core.md`](core.md) § 2),
as a study's `engine` is.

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

**A mesher's own options** stand in a table named after it, `[gmsh]` or
`[netgen]`: each entry one of the tool's options, by the tool's own name,
and its value, a number, a truth, a text or a list of them. femkit knows
nothing better than you here. The mesher's program hands each to its tool
as written, after femkit's own settings, so yours win:

- Gmsh sets each by `gmsh.option.setNumber`, a text by
  `gmsh.option.setString`, before it meshes.
- Netgen takes each as a keyword of `GenerateMesh`, after `maxh` and
  `grading`.

femkit reads no name or value inside. A
table named after no mesher that takes options is a finding at its key,
`no-such-tool`, naming the meshers that do. Which meshers do is their
declaration's, its `options` the table's help line
([`workflow.md`](workflow.md) § 2.3). A mesh stage is handed its own
mesher's table alone, in its recipe document, so another mesher's never
changes it.

- **A recipe's values are what an axis varies.** A study names one by its
  address ([`projects.md`](projects.md) § 5), such as `mesh:fine:size`,
  `mesh:fine:sizes.gap` or `mesh:fine:order`, for a convergence ladder
  ([`models.md`](models.md) § 5.1). Each value is in the one quantity form
  ([`core.md`](core.md) § 11): `{value, unit}`, or a definition's name. A
  definition may be a value computed from others by a function in
  `definitions.py` ([ADR 0021](../decisions/0021-definitions.md)).
- **Each mesher's program maps each key onto its tool's settings.** Every
  engine whose route uses that mesher shares its program. femkit hands each value
  as written; how closely the tool's mesh follows it is the tool's, and
  femkit does not judge the mesh (§ 2).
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
  - **In Netgen's terms**, which NGSolve's route uses:
    - `size` is Netgen's largest element size (`maxh`).
    - `order` is the order NGSolve's solve bends Netgen's mesh to, from
      the geometry's shapes, which Netgen gives on, as
      [ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)
      decided (§ 3).
    - `sizes` are Netgen's local sizes: each group's size is set as
      Netgen's `maxh` on its pieces' shapes. On a point, an edge or a face
      it is the size there. On a body it is the largest size inside it. On
      a piece two sized groups share, it sets the smaller.
    - `growth` is Netgen's `grading`: the size grows by `grading` times the
      distance, one box of its tree at a time
      (`libsrc/meshing/localh.cpp`, `LocalH::SetH`, Netgen 6.2.2606).
      A recipe that states no growth
      leaves Netgen's own grading, 0.3 ("grading: float = 0.3", its
      `MeshingParameters`).
- **Every rule a recipe's values follow is the recipe's check's**
  (`femkit/geometry/recipe.py`). `project check` finds a broken rule at the
  key, and at an axis's value that varies it ([`models.md`](models.md)
  § 5.1), before anything runs. The mesh stage checks only the shape of the
  document femkit hands it (§ 2).

## 2. The mesh's check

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

Where its stage makes the engine's mesh and writes its report (§ 3), as
Netgen's does, the check also holds the report to the promised groups by the
same one rule (below), and records the report among the stage's outputs. A
group that holds in neither is named once. What a recipe's value may be is
the recipe's check's (§ 1), before anything runs.

The mesher answers for its own mesh. The engine refuses a mesh it cannot use, in its own words
([ADR 0033](../decisions/0033-a-finding-is-a-fact.md)).

**A mesh's groups are held by one rule**, `programs/mesh_report.py`'s `held`,
over a region map or a report alike. It lies in the programs layer's first
level, where femkit's process and a run import it by one name
([`framework.md`](framework.md) § 1.1). The mesh's check runs it on the region map, and on the report
where its mesher makes the engine's mesh (above). A converter's check runs
it on its report. The geometry's check runs it on a mesh the script writes
([`geometry.md`](geometry.md) § 3). Every group must be there, at its
dimension where the document states one, with at least one element, and with
a region where the document names them. With them, a converter's check holds
its tool's `keeps_shared`: two groups it keeps that share a piece at a level
its tool does not keep a shared piece at fail it
([`geometry.md`](geometry.md) § 5.1). The refusal names each group that is
not. The report's check is needed because a converter can drop a group's
name silently (§ 3, measured 2026-11-25). A converter names its check
program by its path in `programs.toml` ([`workflow.md`](workflow.md) § 2.1).
Every converter femkit ships names `programs/stages/check_report.py`. That
program holds the report by the one check, and records the report as its
stage's output, with the engine's mesh where the conversion writes one.
`readgmsh` writes none (§ 3).

A mesh depends on the geometry, the recipe and its mesher alone
([`workflow.md`](workflow.md) § 4). No observable and no physics changes
it.

## 3. Each engine's route to the mesh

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
mesher's program's (§ 1).

An engine has a route to a mesh from the geometry, and may have one to a
mesh the component's script writes ([`geometry.md`](geometry.md) § 3). An
engine with no such route takes no component's own mesh. Every stage of a
route is that engine's, and keyed by it. There is one stage for each case's
mesh content and engine, in its case's job
([`workflow.md`](workflow.md) §§ 2, 4; [`jobs.md`](jobs.md)). The route is
declared in the engine's `engine.toml`
([`translation.md`](translation.md) § 6.4). A mesher and a converter name
no engine.

| engine | from the geometry | from the component's own mesh |
|---|---|---|
| Elmer | Gmsh's meshing, `gmsh` → ElmerGrid's conversion, `elmergrid` → the solve | the pass-through, `given` → `elmergrid` → the solve |
| NGSolve | Netgen's meshing of the geometry's shapes, `netgen` → the solve | the pass-through, `given` → Netgen's reader of Gmsh's mesh, `readgmsh` → the solve (below) |

**A converter**, `femkit/data/converters/<name>.toml`, is a tool. It
declares:

- what it `reads`: a mesh;
- the levels it `keeps` in each frame's dimension, by their names:
  `elmergrid` keeps `body` and `boundary` in both
  ([`translation.md`](translation.md) §§ 4, 5);
- the levels at which a piece two of its groups share reaches the
  engine's solve in each of them, `keeps_shared`, as measured
  ([`geometry.md`](geometry.md) § 5.1);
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
wrote from the engine's mesh, by the one check of a report (§ 2): every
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

| converter | reads | keeps | writes | how |
|---|---|---|---|---|
| `elmergrid` | `mesh/msh-2.2` | `body`, `boundary` | `mesh/elmer`, `mesh/report` | ElmerGrid, `ElmerGrid 14 2`, is given the mesh with those groups alone. It writes into a folder named without a dot, with `mesh.names` in it. Then femkit's report step, in the same program, reads each group's number from `mesh.names` |
| `readgmsh` | `mesh/msh-2.2` | every level, in 2-D and 3-D | `mesh/report`. It gives `mesh`, the mesh it read, through its run | Netgen's own reader of Gmsh's mesh, `ReadGmsh`, reads every group by its name. The program reads the mesh so, to write the report. The solve reads the same MSH 2.2 by `ReadGmsh` when it runs |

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
  its `keeps_shared` is `boundary` alone
  ([`geometry.md`](geometry.md) § 5.1). Not measured: its numbering in 3-D.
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
  and for this conversion alike (`programs/netgen_regions.py`). A
  component's own mesh at order 2 goes to NGSolve as the script wrote it:
  `ReadGmsh` misreads it (above), and Gmsh's second-order elements reach
  NGSolve uncurved
  ([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)). Its
  declared limit, shown:
  - no piece two groups share. NGSolve gives each element one name.
    `ReadGmsh` places each element by the piece of Gmsh's geometry it lies
    on, names that piece's elements after the first group it meets there,
    and adds every element line (its source, `python/read_gmsh.py`). Gmsh
    writes an element of two groups once for each. So one group loses the
    shared piece and the other holds it twice: `readgmsh`'s `keeps_shared`
    is empty, as measured ([`geometry.md`](geometry.md) § 5.1). femkit does
    not rewrite the person's mesh. The conversion's own check stops it,
    naming both groups and `readgmsh` ([`geometry.md`](geometry.md) § 5.1).
    NGSolve's route from the geometry keeps such a piece, with a mesh recipe
    in place of the script's mesh, and Elmer's keeps a shared boundary
    piece.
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
    as Netgen's `grading` (§ 1).
  - It gives the geometry's shapes, `geometry.brep`, on through its run
    (`gives`), for the solve.
  - It writes `mesh.vol`, its region map and its report. Its regions are
    the names it gave the shapes: a group's own name, and the name of each
    piece it shares with another group ([`geometry.md`](geometry.md) § 5.1). The
    one mesh check (§ 2) holds the region map. A mesher keeps every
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

  The solve loads `mesh.vol` as it is, in your drawn unit. It takes the
  geometry's shapes, `geometry.brep`, which Netgen gives on, from the run
  its mesh was made from, as it takes `groups.json`
  ([`workflow.md`](workflow.md) § 2.1). It sets them as the mesh's
  geometry, then bends the mesh to the case's geometry order, by Netgen's
  `Curve`. A mesh made in one process and curved in another, which reads
  the shapes again, is curved as one made and curved in a single
  process.

  The carry keeps every group's name on Netgen's shapes, and a mesh saved
  as `mesh.vol` in one process loads in another with every name.

  Netgen reads STEP, BREP and IGES, not `.xao`, and Gmsh's BREP and STEP
  keep no group names. So the geometry stage also writes its shapes as
  BREP. Each group is carried onto Netgen's shapes from `groups.json` by
  its pieces' centre and measure, never by their order. The geometry
  stage's check gives each piece there its centre and measure, as Gmsh
  reads them from the geometry. Netgen lists a piece that several others
  share once for each, so no position matches; each of Gmsh's pieces
  matches one of Netgen's distinct pieces by its centre and measure.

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
  region among each group's ([`geometry.md`](geometry.md) § 5.1). A group
  left with no element is named by the mesh check. The two engines solve
  different meshes of one geometry. Each is held to the exact answer, and
  their results are compared at the same cases, by `result compare`
  ([`models.md`](models.md) §§ 4.3, 10.1, 11.1).

Absorbing layers are open, and the person's to decide (plan § 4, M9). They
are layer domains that an engine such as NGSolve needs to truncate an open
domain, and that the other engine does not need. Two ways are open:

- the route of the engine that needs them makes them, from the open
  boundary;
- or the geometry promises them, and they are used only when that engine
  solves.
