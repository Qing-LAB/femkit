# Geometry contract — the script and its contract, the mesh recipes, the six places and each engine's mesh

**Role:** contract
**Status:** current, approved by the person
([ADR 0012](../decisions/0012-one-mesh-path.md),
[ADR 0013](../decisions/0013-geometry-scripts.md),
[ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md),
[ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md),
[ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md)).
Built in `femkit/geometry/`: the contract's schema and its check (§ 3), the
templates' scripts written to the script's hand-over (§ 2), the recipe's
schema and its check, the recipe naming no mesher — a file writing `mesher`
told so at that key (§ 6) — the places of § 7 as data, read before the
geometry exists, and read from a built geometry's `groups.json`, and the
groups a conversion hands; in `femkit/engines/`: the geometry stage's
check — each group's place written into `groups.json` by the one place
rule — Gmsh's meshing, the mesh's check and their documents (§§ 3–7), the
script's mesh and its pass-through (§ 3), and Elmer's plan for the mesh:
its meshes keyed by the engine, ElmerGrid's conversion, the report it
writes and Elmer's mesh cut in place for the solve's ranks (§ 8). Not
built (plan § 4, T): `project check` reading a built geometry, and the
extent `groups.json` records (§ 7); NGSolve's plan — Netgen's meshing and
its reading of a component's own mesh by Netgen's reader (§ 8) — as
[ADR 0027](../decisions/0027-the-translation.md) decides them; and, after
it, importing (§ 9)
**Authority:** what a component is; the geometry script and the contract that
wraps it; the mesh's check; mesh recipes, the mesh's engine-neutral
description; the kinds of geometry pieces and their coverage; how each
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
| Every mesh a mesher makes passes **one check**, whichever mesher made it: every group named and measured like the geometry | 5 |
| A **mesh recipe** is an engine-neutral description — sizes, growth, order, quality, tolerance — naming no mesher; each engine's plan maps each key onto its own settings, a key it cannot honour exactly a match line | 6 |
| A group's **kind** is one of six places — body, outer boundary, interface, embedded, edge, point — declared once, and observed once the geometry exists | 7 |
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
  plane, or 3 — is the geometry's: the kinds of § 7 and a physics' meaning
  ([`models.md`](models.md) § 3) depend on it. Its `unit` is the unit of every
  number the script writes and of every length handed to it. Its origin is
  where the script's coordinates are zero: every point a physics gives — a
  source's phase reference — is measured
  from the origin of the component a study pairs it with, its lengths
  converted to the frame's unit. Its `symmetry`, for a 2-D geometry a physics
  treats as axisymmetric — whose `meaning` for 2-D is `axisymmetric`
  ([`models.md`](models.md) § 3) — names the axis of revolution, `x` or `y`,
  in the drawing's plane, the drawing lying on one side of it. A study pairing
  such a physics with a frame that states none is a finding at the frame's
  `symmetry` ([`models.md`](models.md) § 5.1); an axis in a frame that is not
  2-D is a finding; that the drawing lies on one side of its axis is checked
  once the geometry exists, by the geometry stage's check (below). The
  dimensions a frame may have are one list,
  `FRAMES` in `definitions/places.py`, which the frame's schema and the kinds
  of place (§ 7) read.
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
  3-D, 0 for a point.
- **A mesh.** `[outputs] mesh = { order = N }` says the script meshes too and
  writes `MESH` at geometry order `N`, 1 or 2 as a recipe's (§ 6), every
  promised group a named group of it; after the script runs, the check finds
  each promised group in it. This declaration is the one home of the fact
  that the component's mesh is its script's: every engine's plan then starts
  its route from it, the pass-through taking it on unchanged under the
  mesh's check (§ 5), its declared order the mesh's, and the study's recipe
  giving that check its tolerance and quality alone (§ 6;
  [`workflow.md`](workflow.md) § 2.3).
- **Before the script runs**: every declared definition exists in the project
  and is what it is declared to be — a gap is a length; every declared file is
  there and matches its SHA-256. Otherwise the stage is refused, naming what is
  missing.
- **After it runs**: the file femkit named exists; every promised group is in
  it, with its dimension, and is not empty; it holds nothing of a dimension
  above its frame's — a 2-D frame's script draws no volume, which no physics
  of the frame would mean; and, for a frame with an axis of revolution, the
  drawing lies on one side of the axis, touching it at most — read from
  Gmsh's bounding box of the whole drawing, which lies 1e-7 of the frame's
  unit beyond the drawing on every side (measured 2026-11-25 on Gmsh 4.15.2:
  a unit square's edge at x = 0 reads from x = −1e-7), so a drawing crossing
  its axis by less than that reads as touching it. A group the script makes
  but does not promise is reported, and never used downstream.
- **Downstream reads only the contract.** A physics, a mesh recipe, an
  observables part and the material assignment may name only promised groups, so
  a study's pairing is checked from the contracts before anything runs
  ([`projects.md`](projects.md) § 3). What only the built geometry can tell —
  whether `outer` is an outer boundary or lies between two bodies — is checked once it exists (§ 7); until then the part is `unchecked`
  ([`projects.md`](projects.md) § 8).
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

Every stage a mesher fills leaves its mesh with every promised group as a
named group of it, and the region map, `regions.json` — each group's name,
its dimension, its elements, its measure in the mesh against its measure in
the geometry, and the worst element's quality, in one shape for every
mesher. The check, one program for every mesher (`femkit/engines/stages/`),
reads the region map and the recipe, and refuses the mesh, naming the group,
for a group missing from it or empty, or measured unlike the geometry beyond
the recipe's tolerance; and for an element below the recipe's `quality`, or
inverted when it states none; and where its stage makes the engine's mesh
and writes its report (§ 8), it holds the report to the region map by the
one check of a report (below), as a conversion's check does. What a recipe's value may be is the recipe's check's (§ 6), before
anything runs.

**Holding a report to its region map is one check**, `stages/report.py`'s
`held`, a module of femkit's stage programs that both run with — the
mesh's check where its mesher makes the engine's mesh, and a converter's
check: every handed group in the report, with at least one region and one
element, and its measure there within the recipe's `tolerance`, relative,
of the region map's `measure` — its refusal naming each group that is not.
A converter names its check program by its path in `programs.toml`
([`workflow.md`](workflow.md) § 2.1) — `stages/check_report.py`, the
converter's check every converter femkit ships names, which holds the
report by that one check and records the engine's mesh and the report as
its stage's outputs.

- **A measure is integrated over each element's own shape** — its Jacobian at
  Gauss points — never read from a mesher's per-element size: measured
  2026-11-25, Gmsh 4.15.2's element `volume` reads a second-order edge as
  straight (a unit circle's length off by 1.6e-3, relative, at orders 1 and
  2), while the disk it bounds, meshed at order 2, has its area within 3.1e-6
  of π, relative (6.4e-3 at order 1).
- A mesh depends on the geometry, the recipe, its mesher and the engine's
  plan alone: no observable and no physics changes it.

## 6. Mesh recipes — `mesh/<recipe>.toml`

A recipe is the mesh's **engine-neutral description**: what mesh is wanted,
never how a tool makes it — the mesh's size over the whole geometry and on
named groups, how fast elements grow away from a group, the worst element it
accepts, how closely the mesh keeps each group's measure (§ 5), and the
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
runs, never dropped. Each engine meshes its own way, so the two engines'
meshes of one case differ, and their solves are compared as results at the
same case ([`models.md`](models.md) § 10.1). A file that writes `mesher`
does not load: its finding, at `mesher`, says that a recipe names no mesher
and that each engine meshes it its own way when the study is solved — a key
the schema no longer takes, said so in its own words
([`core.md`](core.md) § 2), as a study's `engine` is.

| key | holds |
|---|---|
| `schema` | the shape the file is written in, `2` ([`models.md`](models.md) § 2) |
| `size` | the largest element size anywhere: a length above 0 |
| `order` | the geometry order: `1`, straight-sided elements; `2`, elements bent to follow a curved surface |
| `tolerance` | how far each group's measure in the mesh may differ from its measure in the geometry, relative: a plain number, 0 or above |
| `sizes` | a finer size on and near named groups: a length above 0 for each promised group it names |
| `growth` | how fast the size grows away from a group of `sizes`: the size added per unit of distance, a plain number above 0; required with `sizes` |
| `quality` | the smallest quality an element may have, by its signed inverse condition number (SICN), at most 1; unset, only an inverted element, below 0, is refused |

```toml
schema = 2
size = {value = 20, unit = "nm"}   # the largest element anywhere
order = 2                      # the metal's surfaces are curved
tolerance = 1e-3
growth = 0.3                   # 1 nm away from a group, elements 0.3 nm larger
quality = 0.2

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
  mesh bent onto the geometry's true surfaces; and `quality` against each
  element's signed inverse condition number: every key `exact`. **In
  Netgen's terms** — NGSolve's plan — `size` as Netgen's largest element
  size (`maxh`), each of `sizes` as a local `maxh` on the group's shapes,
  `growth` as Netgen's `grading`, `approximated`, since Netgen states no
  size added per unit of distance ([ADR
  0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)), and `order`
  as the solve curving Netgen's mesh from the true shapes; each of these,
  and how `quality` is held, not measured — slice 2 measures them and
  writes NGSolve's plan (plan § 4, T).
- **Every rule a recipe's values follow is the recipe's check's**
  (`femkit/geometry/recipe.py`), found by `project check` at the key — and at
  an axis's value that varies it ([`models.md`](models.md) § 5.1) — before
  anything runs; the mesh stage checks only the shape of the document femkit
  hands it (§ 5).

## 7. Kinds and coverage

Once a geometry exists, each group's **kind** — the place it is — is observed
from it: its dimension against the geometry's, and how many bodies it touches.
The geometry stage's check writes what it observed into `groups.json`: each
promised group's pieces with their dimensions, each face's bodies on either
side, the bodies a face is embedded in, and each group's extent — the
bounding box Gmsh gives of its pieces, in the frame's unit, which a field's
data must cover ([`models.md`](models.md) § 3) — and each group's place,
the one place rule's result: the rule is one module,
`femkit/engines/stages/places.py`, which the check runs with, handed the
vocabulary below as its `places` document, so the rule that tells an outer
boundary from an interface has one home, applied once, by the check. femkit
reads the place from `groups.json` (`femkit/geometry/steps.py`,
`places_of`) and never applies the rule again, and an observe stage, which
shares `groups.json`, hands it as data ([`models.md`](models.md) § 5.2);
the extent not built yet (plan § 4, T). Measured 2026-11-25 on Gmsh
4.15.2's adjacencies: the layered capacitor's `middle` touches both its bodies
(an interface), the square's sides one (outer boundaries), and a segment cut
into a square touches none and is listed as embedded in it.

| place | its name | its dimension | bodies it touches |
|---|---|---|---|
| body | `body` | the geometry's | — |
| outer boundary | `outer_boundary` | one less | one, on the outside |
| interface | `interface` | one less | two |
| embedded | `embedded` | one less | one, inside it |
| edge | `edge` | one, in 3-D | — |
| point | `point` | zero | — |

- **One vocabulary of places.** These six are declared as data, in
  `femkit/data/geometry/kinds.toml` — each place's name, its sentence, its
  dimension and the bodies it touches — and are the only names of a place: a
  formulation's `on` ([`models.md`](models.md) § 4.3) and a schema field's
  `ref` ([`core.md`](core.md) § 2) read them — `on = ["outer_boundary"]`,
  `group:outer_boundary|group:interface`. Its dimension is stated for each
  geometry the place exists in, keyed by the geometry's — an edge's only for
  3 — and a face's bodies with its side, `outside` or `inside`, for one body;
  what a group of a promised dimension may be, before the geometry exists, is
  read from them (`definitions/places.py`, `possible`). A formulation's `on`
  is checked against them when it loads; a schema's `ref` names them, and
  nothing checks those names against the list yet.
- **Before the geometry exists**, a group's place is known as far as its
  promised dimension tells: one of the frame's dimension is a body; one of one
  less is an outer boundary, an interface or an embedded face. So a material
  assigned to a face is a finding on the component at once, and a condition
  on a body as soon as a study pairs the physics with it; whether a face is
  outer or between two bodies is checked once the geometry exists, and is
  `unchecked` until then ([`projects.md`](projects.md) § 8) — one note on the
  study that pairs them, naming every such group and the place it must be, in
  plain words ([`models.md`](models.md) § 5.1), and `study prep`, which writes
  the job that builds it.
- **Once the geometry exists** — a study's case has a finished geometry run —
  `project check` reads that run's `groups.json`: a group whose place is not
  one a statement on it allows is a finding at that statement, naming the
  place it is and the one it must be, in plain words, and the note goes for
  that study. A study's cases of different geometries are each read. Not
  built yet (plan § 4, T): `project check` reading the runs.

Coverage is checked per piece of the geometry, by the owner of each statement:
every body has exactly one material ([`materials.md`](materials.md) § 5), and
every outer face exactly one condition of each physics
([`models.md`](models.md) § 3). Groups may overlap; two statements reaching one
piece may not, and the refusal names the piece.

## 8. Each engine's plan for the mesh

**The mesh is realised by the chosen engine's plan**
([ADR 0027](../decisions/0027-the-translation.md) decision 1): the
blocks that make the engine's mesh from the recipe — a meshing, filled by
a mesher; a conversion, filled by a converter — in order, each in the
environment its filler provides, or none where the plan merges its meshing
into the solve; and how each recipe key maps onto their settings (§ 6).
Each plan has a route for a mesh from the geometry and one for a mesh the
component's script writes (§ 3), each making the geometry orders its blocks
make. Every block of it is that engine's, keyed by it, in the study's
meshing job, one for each case's mesh content and engine, shared by the
cases that share both ([`workflow.md`](workflow.md) §§ 2, 4, 5). The plan
is declared with the engine's other declarations, in its environment's
definition ([`definitions.md`](definitions.md) § 4.8); a mesher and a
converter name no engine.

| engine | from the geometry | from the component's own mesh | orders |
|---|---|---|---|
| Elmer | Gmsh's meshing, `gmsh`, in `gmsh` → ElmerGrid's conversion, `elmergrid`, in `elmer` → the solve | the pass-through, `given`, in `gmsh` → `elmergrid` → the solve | 1, 2 |
| NGSolve | Netgen, from the geometry's shapes, in `ngsolve` — as a meshing block, `netgen`, before the solve, or inside the solve's own process, the plan's choice, settled with slice 2 (not built; not measured) | the pass-through, `given` → Netgen's reader of Gmsh's mesh, `readgmsh`, in `ngsolve` → the solve | from the geometry 1, 2 (curved by the solve); from a component's own mesh, 1 |

**A converter**, `femkit/data/converters/<name>.toml`, declares what it
`reads` — a mesh and its region map; the geometry orders it converts; the
places whose groups it hands by name; its conversion in words; its program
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
its reader of the mesh lists them — its elements there and its measure as
the engine holds it. A conversion is handed the promised groups each of
whose places, as far as the group's dimension tells (§ 7), is one it names
(`femkit/geometry/steps.py`, `handed`), as the `handed` document; its
program reads the mesh and that document, converts the engine's mesh from
the handed groups alone where its engine needs one, and writes the report.
Its check — its converter's `check`, by its path, `stages/check_report.py`
for both converters femkit ships — holds the report, which its program
wrote from the engine's mesh, by the one check of a report (§ 5) — each
group's regions there, its measure within the recipe's tolerance of
`regions.json`'s, the region map of the mesh it converts, which its stage
shares, the recipe given it as its document ([`workflow.md`](workflow.md)
§ 5) — failing, naming each that is not, and records the mesh's files it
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
[ADR 0027](../decisions/0027-the-translation.md) decisions 4–5). A
statement on a group a conversion does not hand — an edge or a point, in
Elmer — is a match line, `unsupported`, shown before anything runs
([`models.md`](models.md) § 6.2; built with T).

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
| `elmergrid` | `mesh/msh-2.2`, `mesh/regions` | 1, 2 | bodies and faces | `mesh/elmer`, `mesh/report` | ElmerGrid, `ElmerGrid 14 2`, given the mesh with those groups alone, into a folder named without a dot, `mesh.names` in it; where the solve runs on several ranks, that folder partitioned in place, `ElmerGrid 2 2 <folder> -metis <ranks>`; then femkit's report step, in the same program, reading each group's number from `mesh.names` |
| `readgmsh` | `mesh/msh-2.2`, `mesh/regions` | 1 | every place | `mesh/report`; its `mesh` the mesh it reads, given through its run | Netgen's own reader of Gmsh's mesh, `ReadGmsh`, every group by its name, read by the program to write the report; the solve reads the same MSH 2.2 by `ReadGmsh` when it runs |

- **Elmer.** Measured 2026-11-25, ElmerGrid of Elmer 26.2 on Gmsh 4.15.2's
  MSH 2.2: every body's and face's name kept, in 2-D and 3-D; second order
  kept — six-node triangles, three-node edges and ten-node tetrahedra — which
  Elmer reads as curved; the output folder's name cut at its first dot
  (`-out a.b` writes `a`); and the name of a point group dropped, while in
  3-D an edge or a point group makes ElmerGrid read the mesh as 2-D and drop
  every body's and face's name. So the conversion gives ElmerGrid the bodies
  and faces alone, Gmsh's mesh keeping every promised group for its region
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
  ElmerGrid writes no report itself. **Its partitioned mesh** is that folder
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
  each group's region names as NGSolve lists them, its elements and its
  measure, integrated by NGSolve — giving the solve, through its run, the
  very mesh it read. femkit's own layer, which built NGSolve's mesh element
  by element (measured 2026-11-25: every name kept, every measure the
  mesh's to 1e-14), is withdrawn: Netgen's reader does that work. Its
  declared limits, each shown:
  - geometry order 1 alone: Gmsh's second-order elements reach NGSolve
    uncurved ([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)),
    so a component's own mesh at order 2 has no route in NGSolve's plan, and
    its prep is refused (§ 6);
  - two handed groups sharing a piece are refused, naming them, though groups
    may overlap (§ 7): NGSolve gives each element one name, and what
    `ReadGmsh` does with an element in two groups, and how NGSolve's input
    would select such a group by names the engine resolves when it runs, are
    not measured ([`models.md`](models.md) § 9.1; plan § 4, T).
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
  its pieces' centre and measure, never by their order: measured 2026-11-25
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
