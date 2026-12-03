# Geometry contract — the script and its contract, the mesh recipes, the groups of a built geometry and each engine's mesh

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** what a component is; the geometry script and the contract that
wraps it; the mesh's check; mesh recipes, the mesh's engine-neutral
description; what a built geometry's groups are; how each
engine's plan realises the mesh — its meshers, its conversions, how each
recipe key maps onto its settings, and the report of each group's regions.
How a plan composes the stages, and how they are declared, chained and run,
is [`workflow.md`](workflow.md) and
[`jobs.md`](jobs.md); where these files sit, [`projects.md`](projects.md)
§ 2; the material assignment, [`materials.md`](materials.md) § 5; what a
physics states on a group, [`models.md`](models.md) § 3. The reasons are
[ADR 0012](../decisions/0012-one-mesh-path.md) and
[ADR 0013](../decisions/0013-geometry-scripts.md).

## The short version

| rule | § |
|---|---|
| Geometry is the person's: a full, working Python script with Gmsh, written as they like; femkit hands it its inputs as one JSON file and names the file it writes | 2 |
| A **contract** wraps the script: the inputs it needs, checked before it runs; the outputs it promises, checked after — a mesh among them when the script meshes too | 3 |
| Downstream parts name only the **groups the contract promises**, so a pairing is checked before anything runs | 3 |
| The geometry and the mesh are conceptual steps of the structure; the stages that realise them for an engine are its plan's, each a tool's program wrapped by a contract ([`workflow.md`](workflow.md)) | 4 |
| Every mesh a mesher makes passes **one check**, whichever mesher made it: every promised group is in it by name, at its dimension, with elements. The mesher answers for the mesh's elements | 5 |
| A **mesh recipe** is an engine-neutral description — sizes, growth, order — naming no mesher; each engine's plan maps each key onto its own settings, a key it cannot honour exactly a match line | 6 |
| A **group is its name and its dimension**: the built geometry's check finds each promised group there at its dimension, and where an engine's input puts a group — a body or a boundary — is read from its dimension; femkit never judges the geometry | 7 |
| **Each engine's plan realises the mesh** its own best way — Elmer's Gmsh's meshing then ElmerGrid's conversion, NGSolve's Netgen — each block in its own environment, an engine's meshes its own; the block that makes the engine's mesh writes a report of each group's regions as the engine names them, the one home of them; the solve's input names groups, so it waits on no meshing stage's run | 8 |
| **Importing** a CAD file is a script whose input is the file: the same contract | 9 |

```mermaid
flowchart LR
    I["definitions,<br/>input files"] --> G["geometry<br/>the person's script,<br/>one for every engine"]
    G --> O["the geometry:<br/>exact shapes +<br/>named groups"]
    O --> M["mesh, by the engine's plan —<br/>Elmer: Gmsh's meshing,<br/>then ElmerGrid's conversion;<br/>NGSolve: Netgen"]
    R["mesh recipe:<br/>what mesh is wanted"] --> M
    M --> N["the engine's mesh:<br/>the same groups +<br/>its report of regions"]
    N --> S["solve<br/>the engine's run"]
    P["physics, materials,<br/>numerics"] --> S
    S --> E["results"]
```

## 1. A component

A component is one geometry: its script, `components/<c>/geometry.py`, and its
contract, `components/<c>/component.toml`, which also holds the component's
material assignment ([`materials.md`](materials.md) § 5). A project may hold
several — a sharp-tipped bowtie, a rounded one, a 2-D cross-section — and a
physics or a mesh recipe serves any component that promises the groups it
names ([`projects.md`](projects.md) § 3).

## 2. The script

The script is the person's: a full, working Python script using Gmsh, written
as they like, importing what they like. femkit never generates, parses or
rewrites it. It builds the shapes, names the groups the rest of the project
needs — in Gmsh's terms, physical groups — and writes the geometry. Meshing
is the next conceptual step, which each engine's plan realises (§ 8) —
unless the script meshes too, a mesh a recipe cannot state, which its
contract then declares (§ 3) and every engine's plan starts from.

- **Its name is fixed**: `components/<c>/geometry.py`, beside its contract
  ([`projects.md`](projects.md) § 2), so no file names it.
- **The hand-over.** femkit runs the script as
  `python geometry.py INPUTS OUTPUT [MESH]`, in its geometry stage's run in
  the `gmsh` environment ([`workflow.md`](workflow.md) § 2.1), with the files its contract declares beside it at their
  paths from the component's folder (§ 3). `INPUTS` is one
  JSON file, `{"schema": 2, "definitions": {"gap": 1.5, …}}`: the value of each
  definition the contract declares, as a JSON number — a length in the frame's
  unit, an angle in degrees, a number as itself — the nearest double to the
  case's exact value. `OUTPUT` is the path of the file the script writes, with
  `gmsh.write(OUTPUT)`: `geometry.xao` — its extension, and so the format, is
  femkit's choice (§ 10), never the script's. `MESH`, given only when the
  contract declares a mesh, is the path of the mesh it writes,
  `gmsh.write(MESH)`: `mesh.msh`, Gmsh's MSH 2.2 as text — the script sets
  `Mesh.MshFileVersion` to 2.2 and `Mesh.Binary` to 0 first. A script that hard-codes every size declares no
  definition and finds `definitions` empty. A person can run it by hand the same
  way, with an `INPUTS` file of their own. femkit's templates are written to
  this hand-over.
- **What a script may import** is what the `gmsh` environment holds — Gmsh
  with its Python module, NumPy — as its definition lists it
  (`femkit/data/environments/gmsh.toml`). A script importing anything else
  stops with Python's own message, in its run's log; the package is added to
  the definition, never installed into the environment by hand or with pip
  ([`definitions.md`](definitions.md) § 4.1).
- **Where a script starts.** A new component starts from one in femkit's
  project templates ([`projects.md`](projects.md) § 7) — the Laplace square's
  rectangle, the layered capacitor's two layers — each run by a test, so none
  goes stale. A geometry chapter of the manual, with worked examples each run
  by a test — naming faces again after a split, a finer size near a point, a
  structured layer by extrusion, a transfinite block, a rounded tip, a STEP
  file imported with its bodies' names — is not written yet (plan § 4, T);
  until it is, the manual's chapter 3 shows the script and its contract.
  Geometry is the person's work; femkit gives a start and the rules, nothing
  more.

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
# mesh = { order = 2 }                # it writes MESH, at this geometry order; every engine's plan starts from it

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

- **The frame** is the script's space. Its `dimension` — 2, drawn in the x-y
  plane, or 3 — is the geometry's: a physics' meaning
  ([`models.md`](models.md) § 3) and where an engine's input puts each group
  (§ 7) depend on it. Its `unit` is the unit of every
  number the script writes and of every length handed to it. Its origin is
  where the script's coordinates are zero: every point a physics gives — a
  source's phase reference — is measured
  from the origin of the component a study pairs it with, its lengths
  converted to the frame's unit. Its `symmetry`, for a 2-D geometry a physics
  treats as axisymmetric — whose `meaning` for 2-D is `axisymmetric`
  ([`models.md`](models.md) § 3) — names the axis of revolution, `x` or `y`,
  in the drawing's plane. A study pairing
  such a physics with a frame that states none is a finding at the frame's
  `symmetry` ([`models.md`](models.md) § 5.1); an axis in a frame that is not
  2-D is a finding. The
  dimensions a frame may have are one list,
  `FRAMES` in `definitions/meshers.py`, which the frame's schema and a
  mesher's `dimensions` ([`workflow.md`](workflow.md) § 2.3) read.
  Only the script's own numbers are bare; every coordinate written anywhere
  else in a project is a length with its unit ([`models.md`](models.md) § 3).
- **The inputs are definitions** ([ADR 0021](../decisions/0021-definitions.md)),
  computed ones included, taken from the case, which records each value it
  got, and the script keeps receiving each in the frame's unit, never in SI:
  the drawing's tolerances are lengths in its own unit.
- **Inputs.** `[inputs.definitions]` names each project definition the script
  reads and what it must be: `length`, `angle` or `number`, each handed over
  as § 2 says. `[inputs.files]` names each file the script reads by its path
  from the component's folder — steps of letters, digits, `.`, `_` and `-`,
  none starting with `.` or `-`, none `..` — with its SHA-256; the door forms
  the path ([`projects.md`](projects.md) § 6), and a file whose digest differs
  is a finding whose right value is the digest it has now.
- **Groups.** `[groups]` names each group the script promises with its
  dimension: the frame's for a body, one less for a face, 1 for an edge in
  3-D, 0 for a point. A dimension below 0 or above the frame's is a finding
  at the group, `impossible-dimension`, its choices 0 to the frame's.
- **A mesh.** `[outputs] mesh = { order = N }` says the script meshes too and
  writes `MESH` at geometry order `N`, 1 or 2 as a recipe's (§ 6), every
  promised group a named group of it; after the script runs, the check finds
  each promised group in it. This declaration is the one home of the fact
  that the component's mesh is its script's: every engine's plan then starts
  its route from it, the pass-through taking it on unchanged under the
  mesh's check (§ 5), its declared order the mesh's
  ([`workflow.md`](workflow.md) § 2.3).
- **Before the script runs**: every declared definition exists in the project
  and is what it is declared to be — a gap is a length; every declared file is
  there and matches its SHA-256. Otherwise the stage is refused, naming what is
  missing.
- **After it runs**: the file femkit named exists; every promised group is in
  it, with its dimension, and is not empty; it holds nothing of a dimension
  above its frame's, a fact of the file against what its contract states:
  a file the contract calls 2-D holds no volume. A group the script makes but
  does not promise is
  reported, and never used downstream.
- **Downstream reads only the contract.** A physics, a mesh recipe, an
  observables part and the material assignment may name only promised groups, so
  a study's pairing is checked from the contracts before anything runs
  ([`projects.md`](projects.md) § 3).
- **What a script reads beyond its declared files is not enforced**: a script
  can open any file the account can; femkit runs it with only its declared
  files beside it, and records their hashes.

## 4. The stages

The geometry and the mesh are conceptual steps of the calculation's
structure, the same for every engine; the stages that realise them are the
translation's, made when the study is consolidated for a chosen engine
([`workflow.md`](workflow.md) § 1): one geometry stage, general, which
every engine's plan reads, and the blocks the engine's plan composes for
the mesh — a meshing, a conversion — each a tool's program wrapped by a
contract: the geometry stage's is this contract's § 3, a meshing stage's the
mesh's check (§ 5) with its mesher's definition, a conversion's its
converter's declaration (§ 8). How the stages are composed, declared,
named, chained, written as calculation folders, put in jobs and shown is
[`workflow.md`](workflow.md); how each runs, [`jobs.md`](jobs.md).

## 5. The mesh's check

Every stage that a mesher fills leaves its mesh with every promised group
as a named group of it. It also writes the region map, `regions.json`, in
one shape for every mesher. The region map gives each group's name, its
dimension and its number of elements.

The check is one program for every mesher (`femkit/engines/stages/`). It
reads the region map and the promised groups. It refuses the mesh, naming
the group, when a promised group is missing from the region map, is there
at another dimension, or holds no element. Where its stage makes the
engine's mesh and writes its report (§ 8), it is to hold the report to the
handed groups by the one check of a report (below), as a conversion's check
does; no mesher does so yet — Netgen's comes with slice 2 (plan § 4, T). What
a recipe's value may be is the recipe's check's (§ 6), before
anything runs.

femkit does not measure the mesh or judge its elements. The mesher answers
for its own mesh, and the engine refuses a mesh it cannot use, in its own
words ([ADR 0033](../decisions/0033-a-finding-is-a-fact.md)).

**Holding a report to its handed groups is one check**, `stages/report.py`'s
`held`. It is a module of femkit's stage programs. A converter's check runs
it, and the mesh's check is to run it where its mesher makes the engine's
mesh (slice 2, above). Every handed group must be in the report, with at least
one region and one element there. Its refusal names each group that is not.
The check is needed because a converter can drop a group's name silently
(§ 8, measured 2026-11-25). A converter names its check program by its path
in `programs.toml` ([`workflow.md`](workflow.md) § 2.1). Every converter
femkit ships names `stages/check_report.py`. It holds the report by that
one check, and records the engine's mesh and the report as its stage's
outputs.

A mesh depends on the geometry, the recipe, its mesher and the engine's
plan alone: no observable and no physics changes it.

## 6. Mesh recipes — `mesh/<recipe>.toml`

A recipe is the mesh's **engine-neutral description**: what mesh is wanted,
never how a tool makes it — the mesh's size over the whole geometry and on
named groups, how fast elements grow away from a group, and the
**geometry order** — how closely elements follow a curved surface. The geometry order lives here alone, since it changes the
mesh itself. A recipe names groups only, so it serves every component that
promises them; a point the mesh must contain is a point group the script
promises (§ 3), given a size in `sizes` — a recipe adds no geometry of its
own.

**A recipe names no mesher** (the person, 2026-11-28: "on the flow chart,
this would be a high level description for the mesh (uniform etc) and these
options will be translated into actual operations at engine level";
[ADR 0027](../decisions/0027-the-translation.md) decision 1). A study pairs
a recipe with its component and names no engine; when an engine is chosen
to solve it, `study prep --engine`, that engine's plan realises the recipe
as its best practice (§ 8) — its meshers and conversions, and how each key
maps onto their settings — and femkit checks before anything runs that the
plan makes a mesh at each geometry order of the study's cases; an engine
whose plan cannot refuses that prep, its error at the study's `mesh`
([`workflow.md`](workflow.md) § 2.2). **A key a plan does not honour
exactly** — approximates, or cannot take — is a match line, `approximated`
or `unsupported` ([`models.md`](models.md) § 6.2), shown before anything
runs, never dropped; the match is not built yet (plan § 4, T's slice 5).
Each engine meshes its own way, so the two engines'
meshes of one case differ, and their solves are compared as results at the
same case ([`models.md`](models.md) § 10.1). A file that writes `mesher`
does not load: an unknown key, at it ([`core.md`](core.md) § 2), as a
study's `engine` is.

| key | holds |
|---|---|
| `schema` | the shape the file is written in, `2` ([`models.md`](models.md) § 2) |
| `size` | the largest element size anywhere: a length above 0 |
| `order` | the geometry order: `1`, straight-sided elements; `2`, elements bent to follow a curved surface |
| `sizes` | a finer size on and near named groups: a length above 0 for each promised group it names |
| `growth` | how fast the size grows away from a group of `sizes`: the size added per unit of distance, a plain number above 0; required with `sizes` |

```toml
schema = 2
size = {value = 20, unit = "nm"}   # the largest element anywhere
order = 2                      # the metal's surfaces are curved
growth = 0.3                   # 1 nm away from a group, elements 0.3 nm larger

[sizes]
gap = {value = 0.5, unit = "nm"}
tips = {value = 0.2, unit = "nm"}
gold_left = {value = 2, unit = "nm"}
gold_right = {value = 2, unit = "nm"}
```

- **A recipe's values are what an axis varies**: a study names one by its
  address ([`projects.md`](projects.md) § 5) — `mesh:fine:size`,
  `mesh:fine:sizes.gap`, `mesh:fine:order` — for a convergence ladder
  ([`models.md`](models.md) § 5.1). Each is in the one quantity form
  ([`core.md`](core.md) § 11): `{value, unit}`, or a definition's name — a
  value computed from others a function in `definitions.py`
  ([ADR 0021](../decisions/0021-definitions.md)).
- **Each engine's plan maps each key onto its settings**, as data: each
  key's status — `exact`, `approximated` with its basis, or `unsupported` —
  and the setting it becomes, in words ([`definitions.md`](definitions.md)
  § 4.8). **In Gmsh's terms** — Elmer's plan — Gmsh's meshing reads `size`
  as the largest element size (`Mesh.MeshSizeMax`), with no size taken from
  points, curvature or the boundary, so the recipe alone sets it; each of
  `sizes` as a size field that starts at the group — its distance from a
  point, an edge or a face group, or a constant size inside a body group —
  and grows at `growth` until it reaches `size`, the smallest of them
  applying where they meet; `order` as the element order, a second-order
  mesh bent onto the geometry's true surfaces: every key `exact`. **In
  Netgen's terms** — NGSolve's plan — `size` as Netgen's largest element
  size (`maxh`), each of `sizes` as a local `maxh` on the group's shapes,
  `growth` as Netgen's `grading`, `approximated`, since Netgen states no
  size added per unit of distance ([ADR
  0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)), and `order`
  as the solve curving Netgen's mesh from the true shapes. None of these
  is measured yet; slice 2 measures them and writes NGSolve's plan (plan
  § 4, T).
- **Every rule a recipe's values follow is the recipe's check's**
  (`femkit/geometry/recipe.py`), found by `project check` at the key — and at
  an axis's value that varies it ([`models.md`](models.md) § 5.1) — before
  anything runs; the mesh stage checks only the shape of the document femkit
  hands it (§ 5).

## 7. The groups of a built geometry

A group is its name and its dimension
([ADR 0033](../decisions/0033-a-finding-is-a-fact.md) decision 3). femkit
never judges what a group is in the geometry — whether a face lies on the
outside or between two bodies — nor what is stated on it: a condition or a
source stands on any group the component promises, and a material fills any
group the component promises ([`models.md`](models.md) § 5.1;
[`materials.md`](materials.md) § 5). Groups may overlap.

The geometry stage's check writes what it found into `groups.json`: each
promised group's dimension and its pieces — the geometry's entities in it,
each with its dimension and its tag — and each group the script made that the contract does not promise (§ 3). The
pass-through reads each promised group's dimension from it (§ 5;
[`workflow.md`](workflow.md) § 2.3), and an observe stage, which shares it,
hands each group's dimension to the person's script
([`models.md`](models.md) § 5.2).

**Where an engine's input puts a group is read from its dimension**: a group
of the frame's dimension is a body; any other is a boundary — in Elmer, a
`Body` section or a `Boundary Condition` section. What the writer is handed
of each group, and what it refuses on one, is stated once, in
[`models.md`](models.md) § 9.1; what prep does with a refusal, in § 7 there.
What the engine does not take of what is written is that solve's error, in
the engine's words.

## 8. Each engine's plan for the mesh

**The mesh is realised by the chosen engine's plan**
([ADR 0027](../decisions/0027-the-translation.md) decision 1): the
blocks that make the engine's mesh from the recipe — a meshing, filled by
a mesher; a conversion, filled by a converter — in order, each in the
environment its filler provides, or none where the plan merges its meshing
into the solve; and how each recipe key maps onto their settings (§ 6).
Each plan has a route for a mesh from the geometry and one for a mesh the
component's script writes (§ 3), each making the geometry orders its blocks
make. Every block of it is that engine's, keyed by it, one for each
case's mesh content and engine, in its case's job
([`workflow.md`](workflow.md) §§ 2, 4, 5). The plan
is declared with the engine's other declarations, in its environment's
definition ([`definitions.md`](definitions.md) § 4.8); a mesher and a
converter name no engine.

| engine | from the geometry | from the component's own mesh | orders |
|---|---|---|---|
| Elmer | Gmsh's meshing, `gmsh`, in `gmsh` → ElmerGrid's conversion, `elmergrid`, in `elmer` → the solve | the pass-through, `given`, in `gmsh` → `elmergrid` → the solve | 1, 2 |
| NGSolve | Netgen, from the geometry's shapes, in `ngsolve` — as a meshing block, `netgen`, before the solve, or inside the solve's own process, the plan's choice, settled with slice 2 (not built; not measured) | the pass-through, `given` → Netgen's reader of Gmsh's mesh, `readgmsh`, in `ngsolve` → the solve | from the geometry 1, 2 (curved by the solve); from a component's own mesh, 1 |

**A converter**, `femkit/data/converters/<name>.toml`, declares what it
`reads` — a mesh; the geometry orders it converts; the
groups it hands, by their dimension: `hands`, how far below the frame's each
dimension it hands lies — 0 for a body, 1 for a face; its conversion in
words; its program
and check, each an entry of `programs.toml` by its path with its arguments
([`workflow.md`](workflow.md) § 2.1); what it `writes` — the engine's mesh
and its report, `mesh/report` — or, where the engine reads the mesh as the
stage before it wrote it, the report alone, the mesh it reads `given`
through its run, which a stage taking it shares through the conversion's run
([`jobs.md`](jobs.md) § 2); and `partitions`, whether it cuts the engine's
mesh for the solve's rank count.

**The report.** The block that makes the engine's mesh — a conversion, or a
mesher that makes it at once, Netgen's — writes beside it its **report**,
`mesh/report`: each handed group's regions as the engine names them —
Elmer's whole numbers, read from `mesh.names`; NGSolve's region names, as
its reader of the mesh lists them — and its elements there. A conversion is handed the promised groups of the
dimensions it hands (`femkit/geometry/steps.py`, `handed`), as the `handed`
document; its
program reads the mesh and that document, converts the engine's mesh from
the handed groups alone where its engine needs one, and writes the report.
Its check — its converter's `check`, by its path, `stages/check_report.py`
for both converters femkit ships — holds the report, which its program
wrote from the engine's mesh, by the one check of a report (§ 5) — every
handed group there, with its regions and elements — failing, naming each
that is not, and records the mesh's files it
writes and the report in `outputs.json`, as every check records its
stage's outputs ([`jobs.md`](jobs.md) § 2). The
report is the one home of a group's regions in an engine's mesh, which
nothing copies: the solve shares it, and its names check holds the group
names its input uses to the names it lists before the engine starts
([`models.md`](models.md) § 9.1); an observe stage hands it as
`case.groups.<name>.regions` ([`models.md`](models.md) § 5.2), and a hook
of the person's reads it in its run ([`models.md`](models.md) § 8.3). The
solve's input names each group by its name, which its engine resolves to its
own numbers when it runs, so prep writes the solve whether or not any
meshing stage has run ([`models.md`](models.md) § 9.1;
[ADR 0027](../decisions/0027-the-translation.md) decisions 4–5). What its
writer does with a statement on a group a conversion does not hand is
[`models.md`](models.md) § 9.1's.

**A partitioned mesh.** A converter whose engine's parallel run reads a mesh
cut into one part per rank declares `partitions = true`: its conversion is
given the solve's rank count, the study's `[solve.resources] ranks`, and
where it is above 1 writes the engine's mesh cut for it inside the whole
one's folder, the count part of its identity ([`workflow.md`](workflow.md)
§ 4), so a solve on another count is a conversion of its own, and the count
is fixed at prep, never chosen at launch. ElmerGrid's is so: ElmerSolver on
several ranks reads a mesh ElmerGrid partitioned, cut in place (below).

| converter | reads | orders | hands | writes | how |
|---|---|---|---|---|---|
| `elmergrid` | `mesh/msh-2.2` | 1, 2 | bodies and faces | `mesh/elmer`, `mesh/report` | ElmerGrid, `ElmerGrid 14 2`, given the mesh with those groups alone, into a folder named without a dot, `mesh.names` in it; where the solve runs on several ranks, that folder partitioned in place, `ElmerGrid 2 2 <folder> -metis <ranks>`; then femkit's report step, in the same program, reading each group's number from `mesh.names` |
| `readgmsh` | `mesh/msh-2.2` | 1 | every group | `mesh/report`; its `mesh` the mesh it reads, given through its run | Netgen's own reader of Gmsh's mesh, `ReadGmsh`, every group by its name, read by the program to write the report; the solve reads the same MSH 2.2 by `ReadGmsh` when it runs |

- **Elmer.** Measured 2026-11-25, ElmerGrid of Elmer 26.2 on Gmsh 4.15.2's
  MSH 2.2: every body's and face's name kept, in 2-D and 3-D; second order
  kept — six-node triangles, three-node edges and ten-node tetrahedra — which
  Elmer reads as curved; the output folder's name cut at its first dot
  (`-out a.b` writes `a`); and the name of a point group dropped, while in
  3-D an edge or a point group makes ElmerGrid read the mesh as 2-D and drop
  every body's and face's name. So the conversion gives ElmerGrid the bodies
  and faces alone — the groups of the frame's dimension and of one less,
  `hands = [0, 1]` — Gmsh's mesh keeping every promised group for its region
  map and the mesh's check: two unit cubes with an edge and a point group reach Elmer with
  both bodies, the face between them and their outer faces named.
  Measured 2026-11-28, ElmerGrid of Elmer 26.2 on the Laplace square meshed
  by Gmsh 4.15.2 with physical tags chosen by hand (the body 7, the
  boundaries 11, 12 and 13): it reads MSH 2.2 and MSH 4.1 alike, and writes
  in its folder `mesh.nodes`, `mesh.elements`, `mesh.boundary`,
  `mesh.header`, `mesh.names` and `entities.sif`; `mesh.names` holds a line
  `$ <name> = <number>` for each body and boundary, under a comment line
  for each kind, each number Gmsh's physical tag (`$ square = 7`, `$ left
  = 11`); with `-autoclean` the numbers become 1 to n for each kind, the
  names kept. **Its report** is a step of femkit's own after ElmerGrid, in
  the same program, reading each handed group's number from `mesh.names`:
  ElmerGrid writes no report itself. The step counts each group's elements
  in `mesh.elements` (a body) or `mesh.boundary` (a face). **Its
  partitioned mesh** is that folder
  cut in place, `ElmerGrid 2 2 <folder> -metis <ranks>`, which writes
  `partitioning.<ranks>/` inside it and leaves `mesh.names` beside it;
  `-metis` given to the import itself writes the partitions and no
  `mesh.names`, and a run naming its groups then stops at once
  (`ReadTargetNames: Requested the use of entity names but this file does
  not exits: ./mesh/mesh.names`). On two ranks from the mesh cut in place,
  the square's potential at (0.25, 0.5) and (0.75, 0.5) is the one rank's,
  0.25 and 0.75 to the 13 digits Elmer prints. Not measured: what ElmerGrid
  does with an element two groups share ([`models.md`](models.md) § 9.1),
  and its numbering in 3-D.
- **NGSolve, a component's own mesh.** Measured 2026-11-28 on NGSolve and Netgen
  6.2.2606: Netgen's reader of Gmsh's mesh, `ReadGmsh`
  (`netgen.read_gmsh`), reads MSH 2.2 and not MSH 4.1, and keeps every
  group's name — the square's body `square` and its boundaries `left`,
  `right` and `sides`, each boundary's length its geometry's (1, 1 and 2, to
  the 12 digits printed); a mesh read so and saved as Netgen's `.vol`
  crashed the process. So no `.vol` is written for it: the pass-through's MSH
  2.2 is what NGSolve reads, by `ReadGmsh`, when its solve runs, and the
  conversion, `readgmsh`, reads it the same way to write its report alone —
  each group's region names as NGSolve lists them, and its elements —
  giving the solve, through its run, the
  very mesh it read. Its declared limits, each shown:
  - geometry order 1 alone: Gmsh's second-order elements reach NGSolve
    uncurved ([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)),
    so a component's own mesh at order 2 has no route in NGSolve's plan, and
    its prep is refused (§ 6);
  - two handed groups sharing a piece, though groups may overlap (§ 7):
    NGSolve gives each element one name, and what `ReadGmsh` does with an
    element in two groups, and how NGSolve's input would select such a group
    by names the engine resolves when it runs, are not measured; until they
    are, a statement on such a group is an `unsupported` line in the engine's
    input, as [`models.md`](models.md) § 9.1 states it (plan § 4, T).
- **NGSolve, from the geometry: Netgen**
  ([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md);
  [ADR 0027](../decisions/0027-the-translation.md) decision 1). Netgen
  meshes the geometry's shapes, in the `ngsolve` environment, at every
  geometry order — in a meshing block of its own, writing `mesh.vol`, its
  region map and its report, the solve loading it and reading the same
  shapes again to curve the mesh to the recipe's order from the true
  geometry; or inside the solve's own process, if NGSolve's plan finds that
  its best practice, the mesh then made again by every solve of one mesh
  content and seen first in the solve's run. Which, and whether Netgen
  meshes femkit's geometry file as written, are not measured: slice 2
  measures them and writes NGSolve's plan (plan § 4, T). Measured 2026-11-25 on NGSolve and Netgen 6.2.2606 with
  OpenCASCADE 7.9.3: a unit disk meshed so in one process, then curved in
  another that read its shapes again, has the area of one meshed and curved in
  a single process — relative errors 6.8e-3, 1.1e-5 and 3.0e-6 at orders 1, 2
  and 3, order 3 beyond what a recipe asks today (§ 6); Netgen reads STEP, BREP and IGES, not `.xao`, and Gmsh's BREP and
  STEP keep no group names — so the geometry stage also writes its shapes as
  BREP, and each group is carried onto Netgen's shapes from `groups.json` by
  its pieces' centre and measure — which slice 2 adds to each piece there —
  never by their order: measured 2026-11-25
  (Gmsh 4.15.2 writing the BREP, Netgen 6.2.2606 with OpenCASCADE 7.9.3 reading
  it), Netgen lists a piece shared by several others once for each — the face
  between two bodies twice, 14 faces for Gmsh's 12 — so no position matches,
  while every one of Gmsh's pieces matched exactly one of Netgen's distinct
  pieces by centre and measure within 1e-9, in every dimension: the
  layered capacitor's slab (2 faces, 7 edges, 6 points) and two boxes fragmented with
  a sphere (3 bodies, 12 faces, 23 edges, 14 points). A piece that matches none,
  or more than one, is refused, naming it. The two engines solve different
  meshes of one geometry, each held to the exact answer and their results
  compared at the same cases ([`models.md`](models.md) §§ 4.3, 10.1). Not
  built yet (plan § 4, T).

Absorbing layers — layer domains an engine such as NGSolve needs to truncate
an open domain, and the other does not — are open, the person's (plan § 4,
M9): made by the plan of the engine that needs them, from the open
boundary, or promised by the geometry and used only when that engine solves.

## 9. Importing a CAD file

Importing is a geometry script whose declared input is the file: femkit's
standard import script, copied in as the component's `geometry.py`, with a
contract such as

```toml
[inputs.files]
"bowtie.step" = "…"                   # its SHA-256

[groups]
gold_left = 3                         # a body the file names "gold_left"
outer     = 2                         # faces the script picks out
```

The standard import script reads the file, takes the bodies' names from it, and
leaves a marked place for the person to pick out the faces the file does not
name. Measured (Gmsh's version not recorded): Gmsh
reads the names of a STEP file's solids; whether
FreeCAD writes them is not measured. Not built yet; the plan places it after
T (plan § 4, T).

## 10. The geometry's file format

The geometry stage writes a file that keeps both the exact shapes and the
group names, so a mesher meshes the true curves and keeps the names: **`geometry.xao`**, the
OpenCASCADE shapes with their groups. Measured 2026-11-25 on Gmsh 4.15.2, the
Laplace square written to it and opened again: every group and the exact
shapes (lines, a plane) kept. Why no other format is
[ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)'s.
