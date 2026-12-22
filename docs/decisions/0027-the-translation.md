# ADR 0027: the translation — a study's structure consolidated for an engine, by the engine's plan

**Role:** ADR

**Status:** accepted (2026-11-28).

- The two layers and the plans, before decision 1, and decision 1 as
  rewritten, are the person's, settled last that day. The project's files
  and the flowchart are the calculation's structure, engine-neutral. Its
  stage instances, folders and jobs are made only when that structure is
  consolidated for a chosen engine, by the plan that engine declares. The
  mesh is an engine-neutral description that each engine's plan realises
  its own way, and the hand-over, a stage kind of every engine, is
  withdrawn into it.
- Decisions 1–3, 5 and 17 are the person's: decision 5, one prep writing
  every stage, as they settled it later that day, and decision 17,
  accuracy and not convergence, after a third pass of three fresh checks.
- The rest were settled as technical details by copying the person's
  earlier tool's proven design, after three reviews of a first draft and
  three checks of a second. They were brought, the same day, to what was
  measured on Gmsh 4.15.2, Elmer 26.2 and NGSolve and Netgen 6.2.2606, and
  to the last checks' findings, decisions 20 and 21 among them.
- Built with plan § 4, T, slice 1, and checklist item 14g. What is left is
  in T's slices 2–5.

It amends:

- [ADR 0025](0025-one-engine-per-study-observables-after.md):
  - decision 1 (the two layers, and decision 1 here): the recipe names no
    mesher; a study's meshes are made per engine, by its plan, the
    geometry alone serving every engine; and `study prep` and `study flow`
    name their engine, required, the one engine-free step being `project
    check`;
  - decision 3's open question of a Netgen mesh for Elmer, moot: each
    engine meshes its own way;
  - decision 4's "which rides that solve's job after the solve" and "can
    be run again alone" (decision 2: stages do not chain; decision 19: an
    observe stage is run by hand by launching it alone again);
  - decision 7's environment of a translator the person writes (decision
    15: it runs in `postprocess`);
- [ADR 0021](0021-definitions.md)'s alternative of arithmetic as text
  (decision 3: a value varying in space is a field's formula in the part,
  a definition staying a function);
- [ADR 0022](0022-one-prep-step.md) decision 2's single jobs step (decision
  6: a study's stages ride three jobs, each declared by stage kind) and
  decision 8's prep run again across a stage's inputs (decision 5: one
  prep writes every stage);
- [ADR 0016](0016-every-step-runs-from-a-run-folder.md) decision 4's stage
  written by a later prep (decision 5);
- [ADR 0017](0017-netgen-curves-ngsolve-geometry.md) decisions 1 and 4
  (decision 1: Netgen meshes for NGSolve at every geometry order, as
  NGSolve's plan says, and Gmsh's mesh reaches NGSolve only as a
  component's own), and its consequence that a study comparing the engines
  on a curved geometry carries a mesh-convergence axis for each (decision
  17: femkit compares two engines' solves of one study for consistency,
  and a convergence study is the person's own);
- [ADR 0020](0020-each-engine-its-own-stages.md) decision 1 as ADR 0025
  amended it (decision 1: each engine's meshes are its own again, the
  geometry shared);
- [ADR 0014](0014-materials.md) decision 1 and its first consequence, by
  its decision 25, the person's (2026-11-29): the property list names a
  property in femkit and in each source, and an engine's name for it is a
  row of that engine's translation table.

It sharpens [ADR 0018](0018-one-graph-from-description-to-execution.md)
decision 2: the description is the structure, and the workflow and the
execution are its translation.

It is amended:

- by [ADR 0028](0028-one-root-demos-no-test-switches.md) decision 5
  (2026-11-29), in decision 18. The benchmark projects are the demos,
  `demos/<template>`, and `benchmarks/<formulation>/<benchmark>` is
  withdrawn. Verify places no demo, and refuses one missing, out of date
  or changed, naming `project demos <template>`, the one placer, whose plan
  replaces it on the person's yes, moving aside what it takes out. The
  rule that a second verify never overwrites the person's edits is
  withdrawn with it;
- in decision 4's "provenance block", brought to the earlier tool's way
  ([`models.md`](../contracts/models.md) § 9.1): each value's origin is a
  comment directly above the line that spells it, never a block of its
  own, and the parameters block alone stands at the input's end. Its input
  writer, registered in its engine's package, is the engine's parser's
  `write`, the parser named by the engine's definition (decision 22);
- in decision 14's "its absence means no engine is chosen", which falls
  with the two layers: every command that names who solves requires its
  engine, `result compare` two, and none reads its absence as no engine
  chosen;
- by [ADR 0032](0032-one-job-per-case.md) (2026-12-02, the person's), in
  decisions 2, 5 and 6. A study's stages no longer ride in three jobs by
  kind. A job holds one case's stages after its geometry, with its loop
  inside its solve. The study's geometries are made once, by a job of
  their own. This also amends, for a case, this ADR's alternative "one job
  for every stage of a study". By its decision 1, from checklist item 14b,
  a stage's identity holds no case's ID;
- by [ADR 0033](0033-a-finding-is-a-fact.md) (2026-12-02, the person's),
  in decision 12. Only a line that the engine cannot take holds a solve
  back, with T; until then it refuses `study prep`
  ([`models.md`](../contracts/models.md) § 7). Every other line is
  written, and the solve with it. ADR 0033 also
  withdraws, from decision 1, the worst element and how closely each
  group's measure is kept, since femkit measures nothing of a mesh, and,
  from decision 7, the geometry writing each group's place into
  `groups.json`;
- by [ADR 0034](0034-the-translation-is-a-map.md) (2026-12-03, the
  person's), in decisions 4, 22, 24 and 25. Each engine's map decides what
  its input holds, at each level of group. The parser's `write` is the
  grammar, which decides nothing. A key with no row is femkit's defect,
  and a row no run has checked is written with a note. The rows leave the
  engine's environment file for the engine's own folder;
- by [ADR 0035](0035-an-engine-script-is-a-library-and-tables.md)
  (2026-12-03, the person's), in decisions 1 and 22. A plan never merges a
  step into another block, and its `merges` is withdrawn, since a block is
  its own node, run in its tool's environment. NGSolve meshes the shared
  geometry with Netgen, in a block of its plan. For an engine whose input
  is a program, the parser's `write` returns the case's tables and names
  femkit's main loop, and writes no code;
- by [ADR 0036](0036-a-card-is-made-from-what-it-depends-on.md)
  (2026-12-03, the person's), in decision 10. `stage.json` holds no
  install fingerprint. The request holds no `prepared_for`, and a run
  records the install of the environment it entered, never stopping on it;
- by [ADR 0037](0037-what-a-case-is-kept-apart-from-how-it-runs.md)
  (2026-12-04, the person's), in decision 13's `--target`, which is
  `--machine` (decision 10 there; not built yet: plan § 4, checklist item
  14b);
- by the person, 2026-12-21 ("acknowledge that you know nothing better than
  the user, and expose this all as options/parameters as standard interface
  for the user to figure out and setup"; "clean up, to cut out unnecessary
  design that overdo work for the user instead of providing user the
  necessary framework and UI flow to do flexible work"), in decisions 12,
  24 and 25: a row of an engine's map writes its line or says why the
  engine lacks it, with no label of how a line is written, and no row is
  tied to a measured run; one real calculation per engine against an exact
  answer holds the signs ([`translation.md`](../contracts/translation.md)
  §§ 5, 8); and in decision 4: an engine that takes lengths in your drawn
  unit, as NGSolve does, reads its mesh as drawn and each value in its
  row's unit with each metre read as your drawn unit, and the coordinates'
  scaling is from your drawn unit to metres for every engine
  ([`translation.md`](../contracts/translation.md) § 6.4).

**Authority:** the reasons and the alternatives only;
[`design.md`](../design.md) (the two layers),
[`geometry.md`](../contracts/geometry.md) §§ 3–5,
[`mesh.md`](../contracts/mesh.md) §§ 1–3,
[`workflow.md`](../contracts/workflow.md) §§ 1–7,
[`web.md`](../contracts/web.md) §§ 2, 7.6,
[`models.md`](../contracts/models.md) §§ 2–7, 9–13,
[`materials.md`](../contracts/materials.md) §§ 1, 8,
[`core.md`](../contracts/core.md) § 11.1,
[`api.md`](../contracts/api.md) § 4,
[`jobs.md`](../contracts/jobs.md) §§ 1, 2, 4, 5,
[`projects.md`](../contracts/projects.md) §§ 1–4,
[`definitions.md`](../contracts/definitions.md) §§ 1, 2.2, 4; [`envs.md`](../contracts/envs.md) § 3.6,
[`envs.md`](../contracts/envs.md) § 4,
[`testing.md`](../contracts/testing.md) § 3 and
[`framework.md`](../contracts/framework.md) §§ 1, 4–6 own what it decides

## Context

The translation (plan § 4, T) turns a study, for the engine chosen to solve
it, into every stage folder its cases need after their meshes: the mesh
handed to the engine, the solve, any output translator, and the observables.
Three reviews of the contracts on 2026-11-28, each reading every contract
whole against the earlier tool, found that T could not be built from them:
the translation's core — what an engine's input writer is handed and
returns, when it runs, how its result is checked — had no contract; the
mesh's hand-over ran "inside the solve's folder, or a folder of its own";
the observe stages rode the solve's job by themselves, where the earlier
tool's stages never chain; a stage kind's schema could not say how many
stages a kind makes or what fills it; and a value varying in space — a
benchmark's source — had no form at all, the plan naming "the expression
language" as the person's to settle.

The person settled three questions that day, and asked the rest be copied
from the earlier tool. On a value varying in space, after the formula was
decided, the person asked: "can't we allow values varying in space be
provided both as symbolic or an actual matrix/data?"

A first draft had the solve's input written from the hand-over's report of
region IDs, so three preps carried a study to its observables — the solves
written once the hand-overs had run, the observe stages once the solves had.
Three more reviews of that draft found it departed from the earlier tool,
whose rule is that no stage's input depends on another stage's run, so every
stage is prepared any time and what it takes is copied when the run it
comes from exists. The person decided, 2026-11-28: **one prep writes every
stage**, by that rule.

Three fresh checks of the second draft, that day, found that a job ended
with no next step where the earlier tool's every launch and status end with
the task's; that one failed hand-over refused the whole solve batch; that
which run a stage read could not be chosen or seen without reading JSON;
that files a stage needs — a field's data, the groups' places, what the
hand-over's check compares against — reached no folder; that the input
writer converted units and invented origins, two things the framework owns
in the earlier tool; and that the benchmarks asked each engine to show a
convergence rate. On that last the person said: "why is convergence part of
femkit's job?"; "of course you should compare the consistency and
correctness, but rather than calling the convergence rate, call it accuracy
because that's what you should guarantee with reasonable example design that
will validate the correctness. convergence rate is simply too complicated
for any tool to predict and manage and this is not femkit's job. that's the
engine's job and that's a research itself"; "you should [be] using an easy
problem that we know should convergent within reasonable steps, rather than
manage convergence".

Measured on this workstation that day, for the data form: NGSolve 6.2.2606
holds `ngsolve.VoxelCoefficient`, a regular grid's array interpolated; Elmer
as femkit builds it holds `matc`, which evaluates formulas, and the solver
`DataToFieldSolver`, which interpolates point data onto the mesh, and reads
one-dimensional tables natively; Elmer/Ice's `GridDataReader`, which reads a
netCDF grid, is in the source femkit builds from but not enabled in its
recipe. Found the same day in the installed source, for names: ElmerSolver
reads the `mesh.names` file ElmerGrid writes and, with the simulation
keyword `Use Mesh Names = True` (or `Use Mesh Body Names`, `Use Mesh
Boundary Names`), maps each Body and Boundary Condition section to the
mesh's body or boundary of its name (`fem/src/MeshUtils.F90`,
`ReadTargetNames`); NGSolve keeps every group's name (measured 2026-11-25,
[`mesh.md`](../contracts/mesh.md) § 3).

Then measured, 2026-11-28, on the Laplace square meshed by Gmsh 4.15.2 —
each fact written into its contract, where it is stated with its numbers
([`mesh.md`](../contracts/mesh.md) § 3,
[`models.md`](../contracts/models.md) §§ 4.3, 6.1, 9.1,
[`jobs.md`](../contracts/jobs.md) § 2): ElmerGrid of Elmer 26.2 reads MSH
2.2 and 4.1 alike and writes `mesh.names`, each name with Gmsh's physical
tag; partitioning the converted folder in place keeps `mesh.names`, and
partitioning at the import loses it, a run naming its groups then stopping;
ElmerSolver reads its mesh only as a folder named in the folder it runs in,
reads it through a symbolic link, and writes its default outputs into the
mesh folder unless its input names a results folder; with `Use Mesh Names`
it maps sections by name, case aside, whatever their order; **a misspelt
name is dropped without a word by both engines** — Elmer exits 0 with a
wrong answer, NGSolve leaves the boundary free; Elmer prints every value it
resolved with `Echo Keywords at End`, NGSolve prints nothing; NGSolve's
`ReadGmsh` reads MSH 2.2 only, a mesh read so and saved as `.vol` crashed
the process, and its default `Inverse()` aborts without MPI started; MATC's
and NGSolve's forms of a formula, and `VoxelCoefficient`'s layout of data,
held to their values; and the accuracy of both engines on a smooth charge
through the square, the basis of the third template's tolerance. The last
checks of that day found one wording missing for the run a stage reads
("the newest run, which must be finished": the person's earlier rule, an
older run never standing in), an observe stage that could read a report and
groups of another mesh than its solve read, a launched launch folder that
could not be launched again, a held-back state every reader would compute
by running input writers, two states named `waiting` in one chain, and gaps
in the slot model, the programs' registry, the units and the proof's
commands — each settled below by the earlier tool's design.

Last that day the person settled the mesh, the flowchart and what the
translation is. On the mesh: "i did say mesh has its own environment and
that's for general case, but we also recognized mesh may need translation
before feeding into specific engine or altogether to use engine-specific
mesh … i believe mesh should be a case where we provide the flexibility and
a higher level support while provide a middle layer that can connect with
engine in its own way"; "this is only done when translating into engine -
specific engine would have its best practice. on the flow chart, this would
be a high level description for the mesh (uniform etc) and these options
will be translated into actual operations at engine level". On the
flowchart: "keep in mind that the flowchart is A HIGH LEVEL HIERARCHICAL
representation of the STRUCTURE OF THE CALCULATION. the implementation and
instances are created when it is actually consolideated to be based on a
selected engine (or engines when multiple studies are used to couple across
different calculation process across engines). You need to separate the
highlevel, meta data rich, flexible flowchart configuration from the
translated jobs that will actually run." And on the translation: "then
translation is necessarily a conversion and in some cases optimization (for
example what's the best way to place the mesh step) of the abstract
definition in the flowchart. our configuration file only defines the
conceptual process that will take place, for example: geometry defined ->
mesh will need to be done -> engine will see the mesh and other conditions
to solve equation -> the outcome solution will be processed to extract user
interested information, and the actual operations will need to be
translated based on the more detailed meta data that will tell what to do
when different engine is used". The recipe's `mesher`, decided on
2026-11-27, and the hand-over as a stage of its own between every mesh and
every solve, decided earlier on 2026-11-28 for a reason that decision 4
then removed — the region numbers the solve's input would have been
written from — are reversed by them.

## Decision

**The two layers, and the translation as a plan** (the person, above) —
the rule every decision below holds to. The person's files and the
flowchart drawn from them are the calculation's **structure**: its
**conceptual steps** — the geometry, then the mesh, then the solve, then
the observables, never a study's step of physics — the same for every
engine, high level, hierarchical, rich in metadata, flexible, and
engine-neutral. They name no stage, environment, program or job, and the
flowchart shows no engine-specific instance: no engine on a study, no
mesher on a mesh recipe, no conversion, translation or stage card. The
**translation** consolidates that structure for a chosen engine, at prep —
a conversion and, where the engine does better, an optimization: each
engine declares, as data beside its other declarations, its **plan** —
which of femkit's building blocks, the stage kinds, realise each conceptual
step, in what order and in which environment, which steps it merges or
splits, and how each option of the person's description maps onto its
settings. The workflow graph, each stage's identity, its folder and its
job are derived from the chosen engine's plan, and shown in their own
views — `study flow --engine`, the workflow and the runs — never on the
flowchart; prep and `study flow` name their engine, required, and `project
check` is the one engine-free check of the structure. The stage kinds are
no fixed chain every engine follows: an engine whose best practice meshes
inside its solve's own process composes no meshing block. With studies
coupled across engines, after M9, one consolidation may span several
engines, one for each study. ADR 0018's three views carried this; it is now
a hard line.

1. **The mesh is an engine-neutral description, which each engine's plan
   realises** (the person, above). The mesh recipe says what mesh is
   wanted — a size everywhere, finer sizes near groups and how fast they
   grow, the geometry order, the worst element, how closely each group's
   measure is kept — and names no mesher; a component whose script meshes
   itself says so in its contract, and that mesh is the description. At
   prep the chosen engine's plan realises it as that engine's best
   practice: which meshers and conversions, in which environments and in
   what order, and how each recipe key maps onto their settings — a key it
   cannot honour exactly a match line, `approximated` or `unsupported`,
   never dropped. Elmer's plan: Gmsh's meshing in `gmsh`, then ElmerGrid's
   conversion in `elmer` — `ElmerGrid 14 2` into a folder, cut in place for
   the solve's ranks, `ElmerGrid 2 2 <folder> -metis N`, which keeps
   `mesh.names` where cutting at the import loses it (measured) — then the
   solve. NGSolve's: Netgen, from the shared geometry, in `ngsolve` — in a
   meshing block of its own, or inside its solve's own process if that is
   its best practice, which slice 2 settles once it has measured whether
   Netgen meshes femkit's geometry file as written. Each block runs in its
   own environment; an engine's meshes are its own, made in its form and
   keyed by it; the geometry stays one stage, general, read by every
   engine's plan. The block that makes the engine's mesh writes a report
   beside it, a declared artifact type, `mesh/report`, recorded in
   `outputs.json` as every output is: each handed group's regions as the
   engine names them, the one home of them, which NGSolve's library reads,
   an observe stage hands its script, and its check holds to the engine's
   mesh (as amended on 2026-12-18; geometry.md § 5.1; mesh.md § 3). ElmerGrid writes no
   such report: Elmer's conversion program gains a step reading each
   group's number from the `mesh.names` ElmerGrid writes, which holds Gmsh's
   physical tags. A component's own mesh, Gmsh's MSH 2.2, reaches NGSolve
   by Netgen's own reader, `ReadGmsh`, at geometry order 1: its conversion,
   `readgmsh`, writes no mesh — a mesh read so and saved as `.vol` crashed
   — but its report, giving the solve, through its run, the very mesh it
   read; femkit's own layer, which built NGSolve's mesh element by element,
   is withdrawn. The hand-over, a stage kind of every engine's chain, is
   withdrawn into this: what it did is a conversion block a plan may
   compose.
2. **Stages do not chain** (the person's choice; the earlier tool's rule).
   Nothing runs a stage because another finished, and no launch folder
   stores what follows it: once the stages a job's members take from have
   finished, those members' own state offers their job's launch, as the
   earlier tool's status does, and the person launches it. Within one job,
   a stage still runs behind the stage of that job it takes from — a mesh
   behind its geometry — a dependency of data the person launched whole.
   **Every job ends with the next step**, as the earlier tool's `launch` and
   `status` end with the task's and its last group with `summarize`: `job
   launch`, `job status` and a launch folder that reads `done` end with the
   next steps the operation that wrote it would end with now — the next
   job's launch, then `result show`, or `formulation record` for a
   benchmark's jobs — read from its stages' states by that operation's own
   function, which the jobs domain asks and never stores. **A batch's launch
   takes the members whose inputs finished** and leaves the others out,
   naming each with what it waits on, and the launch folder offers its
   launch again once their inputs finish: one failed conversion never holds
   back the other solves, as one failed case never stops a sequence. **A
   launched launch folder is launched again** to continue, as the earlier
   tool's group is launched again whole: its finished members used, the
   rest run anew, each launch's record kept. A launch folder none of whose
   members has its inputs finished reads `unready` — never `waiting`, the
   stage's word, since a stage past its own states reads the launch
   folder's table, and two states of one name cannot share that chain.
3. **A value varying in space is a field's formula in the part** (the
   person) — a physics' `charge_density`, for one — written in one small
   grammar femkit owns: the coordinates `x`, `y`, `z`, the project's
   definitions by name, `pi`, `+ − × ÷ ^`, and a closed list of functions;
   checked when the part is checked — an unknown name, a dimension other
   than the field's — and written by each engine's input writer in its own
   form, Elmer's MATC expression, NGSolve's CoefficientFunction. A
   definition enters a case's formula with its value and its dimension, so
   a function taking a plain number or an angle reads both alike in every
   case. A definition stays a function in `definitions.py`: a field's
   formula is for a field of a part, and is never a material's dispersion
   model. **Or it is data** (the person, above): an array over the
   coordinates with its unit, computed by a function in `definitions.py`
   that returns a DataArray — the definition declaring its `dims`, as an
   observable does, xarray provided by `model_prep` — or a netCDF file the
   person brings into the project, either held in the one store's form with
   its CF metadata, its units stated: femkit reads them and converts, the
   input writer handed the factors from the data's unit and its
   coordinates' to the engine's as converted values, so no engine converts
   data either; and handed to the input writer as a reference to its file,
   which reaches the solve's folder as an input — or, where the engine's
   reader takes data in another form, as the data the core's one netCDF
   reader read, which the writer renders into that form as a file of its
   input: Elmer's `DataToFieldSolver` reads a file of points, the person's
   input rendered, never a solver's output read. NGSolve's
   `VoxelCoefficient` takes a regular grid, its ends included (measured),
   so an array on another grid is `unsupported` there. `project check`
   holds an array's dimensions to coordinates, its unit to the field's, and
   its grid to the component's extent once the geometry is built — until
   then a note, as a boundary's place is. Which forms a field accepts is
   declared per field in its formulation. Data is interpolated onto the mesh
   by the engine, so a line resting on it is `approximated`, never `exact`.
   **A formula is handed as its tree**, converted by the core into the
   engine's units — an angle by the one exact radian conversion, `d * pi /
   180` — with its operators, which each engine spells by a syntax table
   its definition declares, data, never code.
4. **The framework hands each value with its reason, and the input writer
   spells it, as the earlier tool's engine spells each parameter its
   framework hands it.** Given the case, the framework builds what the
   input writer is handed: every value of the case — its values, the
   materials taken at the case, the groups by name, the study's numerics,
   what the study states under the engine's name and the match's lines —
   each converted into the units the engine's definition declares, by
   femkit's one converter of units, with its origin: the field that states
   it, the definition it names, or the engine's declared default and why it
   holds. The coordinates' scaling is one converted value among them, from
   the component's frame unit to the engine's length unit, so the engine
   reads its mesh in its own units and nothing scales back. *Amended
   2026-12-21:* an engine that takes lengths in your drawn unit, as NGSolve
   does, reads its mesh as drawn and each value in its row's unit with each
   metre read as your drawn unit; the scaling is from your drawn unit to
   metres for every engine (above). The input
   writer returns the form of its input: each file's blocks in order, each
   entry the parameter it spells in its engine's syntax — never a value it
   computed or an origin it named — the command, which of its declared
   files this solve writes, and each parameter's default beside what the
   case asks. "Nothing" is an answer, recorded, never a branch. femkit's
   framework renders the text from the form, writing each value's origin in
   its provenance block, writes it, and checks it: every parameter handed
   is spelled by an entry or refused by name, and every entry's line and
   its origin's line are found verbatim in the text apply writes, never
   through a parse the same author wrote — a renderer bug leaves no trace in
   what it failed to write. A failed check is femkit's defect, since the
   writer and the renderer are femkit's code, never the person's to
   resolve. What the engine actually used is read from the engine itself:
   written before its solve starts by its own reading of its input, where
   it has one — an NGSolve script printing back its objects once set, as the
   earlier tool's script reads back its own, since NGSolve prints nothing
   by itself — else read from its log after by its reader of a solve's log,
   one for each engine — Elmer's, with `Echo Keywords at End`, every value
   it resolved with its section; never echoed by the writer. The input
   names each group by its name and each engine resolves names to its own
   numbers when it runs — Elmer through `mesh.names`, `Use Mesh Names`,
   NGSolve by its regions' names — so nothing in it waits on any meshing
   stage's run. **Since both engines drop a misspelt name without a word**, femkit
   checks, before the engine runs, every group name the input uses against
   the names of the mesh the solve reads, as the engine's mesh report
   lists them: the solve's names check, a program run in its run before the
   engine, its refusal naming each missing — the names the person writes
   held at `project check` to the promised groups already. Amended by the
   person on 2026-12-18: that check is withdrawn, since `project check`,
   the report's check of every group the conversion keeps and the match's
   `unsupported` already keep a missing name from the engine; the solve's
   `before` is the groups check, of a piece two groups share
   ([`geometry.md`](../contracts/geometry.md) § 5.1). Elmer's input
   names its mesh `Mesh DB "." "mesh"`, relative to the folder it runs in,
   with no option for another, so the solve's mesh share takes that fixed
   name as a link (decision 9); and since Elmer writes its default outputs
   into its mesh folder, every Elmer input sets `Results Directory
   "results"` and sets no `Output File` and no restart — entries its
   definition declares every input states or none does, which femkit's
   check of the rendered input holds. The input writer is engine code in the standard library alone,
   registered in its engine's package; the form's schema is one module of
   `femkit/engines/`, `form.py`; it runs at prep, in femkit's own process, a
   declared pure computation, so the plan holds the text and the preview
   shows the input and every refusal before anything is written. A solve's
   identity holds everything the input writer is handed that can change —
   its case, its engine and what the study states under its name, the
   match it read by each ability's and each proof's digest, the engine's
   declared units, the IDs of the stages it takes its mesh from — and the
   code digest of its input
   writer and of femkit's renderer, never the text, so `study flow` and a
   save's impact form it with no input written.
5. **One prep writes every stage** (the person, 2026-11-28, the earlier
   tool's rule: no stage's input depends on another stage's run, so every
   stage is prepared any time). `study prep --engine` writes the cases and
   every stage of the engine's plan at once — the geometry, the engine's
   meshing and conversion where its plan composes them, the solve, translate
   and observe — and their three jobs; its preview shows every input;
   `--engine` is required — prep is the consolidation for an engine; a prep
   naming none is refused, `engine-unchosen`, with each engine that can solve
   the study as a next step (the person, 2026-11-28: "i don't see the point
   of having prep to run without an engine").
   The person launches the meshing job, then the solve job, then the
   observe job, each offered by its stages' states once the one before has
   finished. A run takes the files it builds on at its launch — from the
   newest run of each stage it takes from, which must be finished, an older
   run never standing in (the person's earlier rule) — and records which run
   it read, as the earlier tool's run records the one it continues from; a
   stage's identity never holds an upstream run, so the observe stages are
   drawn, `waiting`, from the first prep.
6. **Which job a stage rides is declared once, on its stage kind**: a
   study's meshing job holds its geometries and the meshing and conversion
   stages of the engine's plan; its
   solve job its solves; its observe job its translate and observe stages,
   a translator that takes from another riding a batch after it in the
   job's sequence, since a batch's members take nothing from each other.
   Each job asks the resources the study states for it — `[meshing]`,
   `[solve]`, `[observe]` — and nothing else: no job has resources by
   default (the person's earlier rule, "explicit job config is the only way
   allowed"), and a study an observables part reads that states no
   `[observe]` is a finding of `project check`, so prep's refusal of it is
   never a dead end. Each job names the study's table by the field the
   study's schema declares, so the study's job tables are declared once. A job goes whole the first time, through `job launch`
   of its launch folder, as the earlier tool's group goes whole; a member
   is launched alone only again, once it ran. A solve's rank count reaches
   the conversion that cuts the engine's mesh for it, since Elmer's
   parallel run reads a partitioned mesh, and that stage's identity holds
   it.
7. **A stage kind is filled from declared sources**: each slot of a kind —
   its environment, inputs, outputs, program, check — names where it comes
   from: the kind itself, its filler, the stage before it in its engine's
   plan, the input writer's form, or the part the kind brings. Each filler
   type declares how one is chosen — a mesher and a converter by the chosen
   engine's plan; the engine by `--engine`; translators by the chain of
   their types — which field of its declaration fills each slot — a
   mesher's and a converter's `provided_by`, a translator's
   one environment rule, its declaration's environment for one femkit ships
   and `postprocess` for one the project brings — and whether an engine
   fills it, so no code path exists per type — and, for the environment,
   how that field resolves: a `provided_by` names an environment, the
   requested engine an engine the catalogue resolves, and the environment of a translator the project brings is
   stated once, on the translator filler type, `postprocess`. The person's
   translator is a part the translate kind brings; its script's one
   function, `translate(source)`, and what it returns, an xarray Dataset in
   the standard form it gives, are declared once, told to the one static
   reader and held by the one check. Inputs are declared **per role**, each
   with its source and its shape — one file or many, an engine's mesh
   folder or the files a solve writes — a share read by a fixed name
   `placed`, and one read of the run another input's run read `through`
   that input: an observe stage's are the files its solve's form says it
   writes, the forms its part takes, and, through its solve, the engine's
   mesh report and the geometry's groups. Every kind's
   check is a program: the solve's, the engine's reader of a solve's log,
   named in the engine's definition; the translate and observe kinds', one
   generic check of declared outputs; and the geometry's writes each
   group's place, the one place rule's result, into `groups.json`, so a
   place reaches observe as data. `per` says how many stages a kind
   makes, of a closed list; which part kinds read a study is the layout's
   declared relation, so no code names the observables kind.
8. **Every femkit program a stage runs is declared in one registry**,
   `programs.toml`, beside those an operation starts, in one shape: each
   entry states which it is by one field — `path` for a program a stage's
   job runs, `module` or `command` for one an operation starts in an
   environment — and a stage's program is named by its path from
   `femkit/engines/`, never by its file's last name, since both engines'
   conversions are `convert.py` — the path rule admitting one path outside it,
   `core/process.py`, every path of one declared type — with the modules it
   runs with listed once and, for a runner of the person's Python, its time
   limit; its environment is its stage's. The monitor is an entry too,
   marked by a declared flag as copied beside every run and outside every
   identity, and the two modules every such
   program has are declared there once, so the jobs domain's catalogue of
   files names no program's source. Kinds and fillers name a program by its
   path, and `job prepare` copies it with its modules into the folder, as
   the earlier tool copies its bundles.
9. **A run records the run it read.** What a stage takes from another stage
   is that stage's newest run, which must be finished — the one wording
   everywhere, the person's earlier rule that an older run never stands in
   — read at launch by the files its check recorded, each by its SHA-256 —
   never a whole folder — or the run `job launch --from` names, the earlier
   tool's own choice of the run a stage continues from; `job launch` writes
   into the run which run each was read in. A stage launched again takes
   the newest run then. **What an observe stage hands of the mesh is the
   mesh its solve read**: it reads the engine's mesh report and the
   geometry's `groups.json` through the solve run's `shared.json`, and the
   runs it names on the way, never from their own stages' newest runs, which
   a meshing stage launched again since would make another mesh's;
   NGSolve's solve of a component's own mesh reads the mesh its conversion
   read the same way. **A share may take a fixed
   name** where its program reads it by one — Elmer's `mesh` — as a
   symbolic link to the shared folder, made by `job launch` as it fills the
   run, still read in place (ADR 0016 decision 10), declared per role in the
   stage kind. `case list`, `study flow` and `case show` show which run each
   stage read and what it was prepared with, so the person never reads a
   record. Every file a stage needs reaches its folder: the data a field
   takes, as an input; the geometry's groups, shared into each observe stage
   for each group's place; what a conversion's check compares against.
10. **One home for each fact of a solve**: `stage.json` holds what the solve
    is made from — its case, engine, environment, fingerprint and writer
    digest, once — and what it was prepared for beside it, the request and
    `prepared.json` carrying only what the jobs domain needs, written from
    it; its resources are the request's alone. Which blocks realise each
    conceptual step in an engine is its plan's; what a solve may write is its
    engine's definition's, for each formulation, the form saying which of
    them this solve writes; whether an observables part's standard forms
    are reachable is judged from that form at prep, so it fails before the
    solve.
11. **The dry run is the earlier tool's**: `bash run.sh --dry-run`, typed
    inside the folder, prints after the preamble, the activation and the
    environment's Python are checked, so it shows what would run where it
    would run — a GPU job's device among it — and a solve's provenance and
    asked parameters as its input holds them; and a check reads the log
    after a failure too, so a failed solve says why.
12. **Matching**: `study match --engine` and `case match`. A row's proof
    is the person's walk: `formulation verify`, run on this machine, the
    benchmark jobs launched, then `formulation record`, its own verb, since
    it writes into an environment's prefix where `verify` writes benchmark
    projects. An open
    line holds back only the solves it concerns: one warning of prep's for
    each open line, at the study's file, where the decision goes, naming the
    line and the solves it holds back, every other stage written, prep
    exiting 0 — the one rule for every finding that holds a stage back: a
    warning, and the stage in one state, `held_back`, its reason named,
    whether an open line, a stale decision, a reading part's error or a form
    no translator reaches holds it. Whether a stage is held back rests on
    the match and on what each solve's form says it writes, which only
    prep's input writers tell, so **prep computes it and records it**, in
    the study's held-back record, which `study flow` and `case list` read,
    running no writer; prep's task there is to record it, and the stage's
    next steps are its own row's in the stage table. Its next steps are
    operations, never an edit — `study match`, `formulation verify` — and
    for an `approximated` line the finding, and `study match` beside the
    line, show as what would be right one value: the whole decision table
    to write in the study. A decision names what it accepts and why, never a digest:
    the ability's digest and the engine's version it answered are kept in
    femkit's own record of the study when a prep first uses it, and it is
    stale when either changes — a warning, its solves held back. Decisions are T's; an engine's own options,
    under its name beside them, are M8's. A proof is per machine; a machine
    record carries another machine's for a job prepared there — written for
    M4, not built in T.
13. **`result show --study S --engine E [CASE]`** shows each observable as
    what it is — a number, a complex number, an array over its dimensions as
    a table — and **`result compare --study S --engine A --engine B`**
    pairs one study's two engines' solves case by case, by the case's ID,
    showing both values, their difference and each side's fidelity, mesh
    and truncation, and naming a case one engine has not solved; each finds
    its stages for a machine as prep does, `--target`; each shows whether
    each solve converged (decision 20).
14. **`--engine` is one generic request field**, as a target is, used by
    every command that names who solves; each command declares with it
    whether it is required or its absence means no engine is chosen; a
    stage's next steps carry its engine and never ask it again.
15. **A translator the person writes runs in `postprocess`**, with the
    project's packages, as `observe.py` does — ADR 0025 chose that a part
    names no environment; a standard one runs in its declaration's. Two
    chains reaching one form from one artifact type are refused — femkit's
    among themselves when they load, and the person's with femkit's at
    `project check`, since the person's are parts of the project.
16. **Prep says what is true, from facts**: never "prepared for ngsolve"
    beside "its stages wait"; and the preview of a sweep shows one case's
    input whole and, for the others, what differs.
17. **Accuracy, not convergence** (the person, above). femkit guarantees
    accuracy on reasonable example designs, and consistency between the
    engines; it never predicts, fits or manages a convergence rate, which
    is the engine's work and research. A formulation's benchmarks are easy
    problems whose exact answer is known — a solution the elements hold
    exactly, or a smooth field's formula a reasonable mesh resolves — each
    solved on one stated mesh, each engine's result held to the exact
    answer within an accuracy tolerance whose basis its science document
    states; the same easy problem with its field given as data is held to
    the exact answer within a tolerance that includes the interpolation.
    `formulation verify` and `formulation record` are that accuracy's proof
    of each ability. The tolerances are set from measurement on one
    reasonable mesh: a smooth charge through the Laplace square, the third
    template, `charged_square`, its charge a field's formula and again data,
    within 3e-2 of its exact potential on a mesh of 0.1 m, where both
    engines were measured within 1.6e-2 and a misspelt formula moves the
    potential by tenths of a volt
    ([`models.md`](../contracts/models.md) § 4.3). Consistency is one study's two engines' solves paired
    case by case, `result compare`. A person who wants a convergence study
    writes a study with mesh sizes on an axis and computes it in their own
    script; femkit runs it as any study.
18. **Benchmark projects are projects**: `formulation verify` writes them
    under the projects root, `benchmarks/<formulation>/<benchmark>`, named
    like any project and read by every command that reads one, where a
    folder of femkit's own data would hide them from the person; a second
    verify over existing copies is a plan showing what it would refresh,
    and **never overwrites the person's edits**: verify records what it
    copied, a file still as copied is refreshed where its template changed,
    and a changed one is the person's, left and named — while `formulation
    record` refuses a benchmark whose project differs from what was copied,
    since its proof would rest on a problem the reference does not answer.
    `formulation record` is offered once every benchmark of the formulation
    has its observe stages finished; its outcome is each observed value
    against its reference and tolerance, passed or not, exit 1 where one
    failed; a benchmark study's solves hold no proof digest, so a proof
    recorded never makes anew the solves it was read from.
19. **An observe stage is run by hand** by launching its folder alone
    again, once it ran, as any member is — its run reading the newest run,
    which must be finished, of what it takes from — never by a second way of
    running the person's functions.
20. **A solve that finished without converging is `finished`, with a
    warning**, as the earlier tool reads it: its command exited 0 and its
    outputs are there, so its check passes, recording `not-converged` among
    its warnings and whether its solver converged, which `case list`,
    `case show`, `result show` and `result compare` show as a column of
    its own; where the engine stops on it — Elmer's linear solver past its
    iteration limit, measured — the run is `failed`, with the engine's
    reason.
21. **The first standard form is a solve's values at its mesh's nodes**,
    `form/nodes`: a netCDF file of the one store, each node's coordinates
    and the groups it lies in beside each field's values, made by each
    engine's parser's read (decision 22) — Elmer's from the VTU its solve
    writes, NGSolve's from what its solve script exports — so one
    `observe.py` serves both engines' solves of a study.
22. **Each engine has one parser, and translators are engine-neutral**
    (the person, 2026-11-28: "it should be a modularized approach called
    parser which will be engine specific and with unifed api and contract
    of what to exposed eventually to the user"; then, between keeping an
    engine's reading among the translators and putting every
    engine-specific piece in the parser, the person chose the parser).
    An engine's parser, one module of its package, is the only code that
    knows the engine's formats, and implements one unified API declared
    once: **write**, a case's structure — groups by name, materials,
    physics, numerics, a field's formula or data, each value with its
    origin — to the form of the engine's input, which femkit renders and
    checks as decision 4 says; **status**, the engine's log and exit code
    to whether it finished, failed or finished without converging and the
    values it says it used; **read**, the engine's result files to the
    standard form, `form/nodes` — node coordinates, each named field, each
    node's groups — the same for every engine, what the person's
    `observe.py` sees, run as a stage of its own after the solve, in the
    environment the engine's definition names for its read (`postprocess`
    for Elmer, where meshio reads VTU). Its contract states what it must
    expose to the person — the standard form, the status, the values used,
    each group's name — and femkit holds every parser to it by one generic
    test over the fixtures it declares. Adding an engine is one parser and
    its declared plan. Output translators take standard forms alone — a
    node form resampled onto a grid — femkit's or the person's; "Elmer's
    translator to `form/nodes`" is Elmer's parser's read.
23. **The run-status record and a script engine's messages** (the person,
    2026-11-28: "since ngsolver will involve more scripting, then the
    script should provide unified api to log/provide output messages for
    the parser for ngsolver (as a presentation of results in the UI) to
    understand, mimicing/mirroring what elmer provides, other than the
    actual data storage"). Every parser's status returns one record, the
    same shape for every engine — the steps as they ran with their times,
    each solver iteration's residual where the engine gives one, whether
    each solve converged, the values the engine used, a result norm where
    it gives one, the outcome and the exit code — what the page and `case
    show` present for a run, separate from the result data. Elmer's parser
    fills it from Elmer's own log; for an engine whose solve is a script
    femkit writes, a small standard-library module of femkit's, copied into
    the solve's folder through the one program registry, gives the script
    calls — `step`, `iteration`, `converged`, `values`, `norm`, `done` —
    each writing one JSON record a line to a file of its own, which that
    engine's parser's status reads into the same record: a file of its own,
    since the engine's libraries write into the run's log unprompted and
    ranks' lines can cut each other there.
24. **femkit's convention stated once; each engine's translation declared
    and measured** (the person, 2026-11-29: "it's best to have convention
    of sign/definition unified at higher level in our config, while when it
    translates to engine, we should have a detailed translator to do the
    right thing"; and "explicit is better than implicit"). Each condition
    and source kind of a formulation states what it fixes — its quantity,
    the normal it is taken along and the sign its value takes, `defines`,
    written out for every kind — and the writer is handed femkit's
    convention as the person wrote it. Each engine's definition declares,
    in a table of its own, how each kind it takes reaches its input: each
    parameter's keyword, the sign femkit's value takes there and the unit
    the keyword takes, every field written out; its parser applies the
    table generically, never a branch per kind, and a kind with no row is
    one the engine cannot take, refused at prep by name. Every row is held
    by a measured run on a small exact case, which the one generic test
    holds both to the line the writer writes and to the exact solution
    femkit's convention gives, so a wrong sign fails a test, never a run;
    each value's origin in the rendered input names femkit's definition
    and the engine's translation. Measured 2026-11-29 with Elmer 26.2:
    its `Surface Charge Density = s` holds n · D = −s, so `normal_flux`,
    n · D = q, takes −q there (models.md § 6.1).
25. **An engine's name for a material property is a row of its
    translation table** (the person, 2026-11-29, asked whether an engine's
    names for properties should leave the shared property list for each
    engine's own table: "yes, move them into each engine's table"). The
    property list names femkit's properties and each source's name for
    them, nothing of an engine's; each engine's definition declares, beside
    its conditions, a row for each property it takes — the keyword, the
    sign femkit's value takes there and the unit the keyword takes, every
    field written out, every row held by a measured run — which its writer
    applies as it applies a condition's. The writer is handed each property
    in femkit's name, its origin naming the dataset, femkit's property and
    the engine's keyword; a property with no row is one the engine cannot
    take, refused by name at prep. So what an engine knows of femkit's
    vocabulary — its conditions, its sources, its properties — lies in one
    table of its own, and adding an engine changes no shared list
    (materials.md § 8; models.md §§ 6.1, 9.1).

## Alternatives not chosen

- **An engine's reading of its results among the output translators**
  (this decision's draft before decision 22): engine-specific code in two
  places, the input writer and a translator, and no one contract of what an
  engine must expose; the person chose one parser per engine.
- **A script engine's messages as prefixed lines in the run's log**: the
  engine's libraries print into the same log, and on several ranks one
  process's line can cut another's; a file of its own, written whole lines
  by one rank, cannot be cut.

- **The recipe naming its mesher** (2026-11-27, reversed): a description
  tied to one tool, which an engine with a better way of its own could not
  take — NGSolve curving Netgen's own mesh from the true shapes.
- **One mesh made once and handed to every engine**: one discrete geometry
  for the comparison at order 1, but every engine held to one tool's
  practice; the comparison is of results at the same cases, each engine
  first held to the exact answer (decision 17).
- **The hand-over a stage kind in every engine's chain** (earlier that
  day): a fixed link where one engine needs a conversion and another none;
  its reason, region numbers before the solve's input, went with decision 4.
- **Stage kinds a fixed chain every engine follows**: no engine could merge
  or split a conceptual step as its best practice says.
- **Engine-specific detail on the flowchart or in the person's files** — an
  engine on a study, a mesher on a recipe, a hand-over card: the structure
  would carry one consolidation's instances, and another engine's would
  contradict them.
- **An engine's meshing inside its solve as femkit's rule for every
  engine**: the engine's mesh would be made again by every solve of one
  mesh — a sweep of a material's dataset fifty times; whether that cost is
  worth it is an engine's plan's choice, never femkit's for all.
- **Three preps — the solves written once the meshes have run, the
  observe stages once the solves have** (this decision's first draft): the
  solve's input written from the region IDs of a run, where the earlier
  tool's rule is that no stage's input depends on another stage's run; the
  person rejected it for one prep (2026-11-28).
- **The observe stages riding the solve's job, after the solve**: a judgement
  made in advance that the solve is worth observing; the earlier tool's
  stages never chain, and a week's solve of a geometry the person would
  reject is the cost it measured.
- **A follow-on stored in each launch folder**, the action a finished job
  offers: a second source of "next" beside the state tables, which already
  say what each stage allows; the maker reads it from them when asked.
- **A batch refused while one member's input has not finished** (the second
  draft): one failed conversion would hold back every solve of the study.
- **An expression language in definitions** — `"gap / 2"` again: a second
  language for what a function of no arguments says (ADR 0021). A field
  varying in space cannot be such a function; it is a formula of the
  coordinates, in the part that states the field.
- **A formula evaluated by femkit** onto the mesh or a grid: femkit would do
  the engine's work, and each engine evaluates its own formula at its own
  points exactly; femkit parses, checks and hands it on.
- **Data alone**, every spatial value sampled onto a grid: a field's
  formula's exact answer would be held only to the grid's interpolation,
  so no benchmark could show the formula's accuracy apart from it.
- **A convergence rate shown per element degree** (the second draft's
  benchmarks): a rate fitted over a mesh ladder is what the person called
  "too complicated for any tool to predict and manage", the engine's work
  and research; an easy exact problem on one reasonable mesh shows what
  femkit guarantees, the accuracy of each ability.
- **The input writer converting units and naming origins** (the second
  draft): a second converter of units beside the core's, one per engine,
  and an origin an engine could name wrongly; the earlier tool's framework
  hands each value with its reason, and its engine spells it.
- **The input writer running in the engine's environment**, as a program:
  its text would exist only after a process, outside the plan, and the
  preview could not show it.
- **The input writer returning text, read back by its engine's own reader**
  (the first draft): a check by a parse the same author wrote shares the
  writer's mistakes; the earlier tool's framework renders the form itself
  and compares its own list of what it wrote with the text.
- **The effective parameters echoed by the writer**: they would say what the
  writer meant, never what the engine read.
- **The generated text in the solve's identity**: every reader of a stage's
  identity — the graph, a save's impact — would run every input writer.
- **The upstream run in a stage's identity**: no observe stage could be
  drawn or written before its solve had run, and a solve launched again
  would make every stage after it anew.
- **One job for every stage of a study**: the person looks at the meshes
  before a solve (ADR 0022 decision 8) and at the solves before observing.
- **A stage launched on its own the first time**: a second way to run a
  stage, its resources stated nowhere; once it ran, launching it again
  alone is the earlier tool's own way.
- **Default counts for the observe job**: a resource stated by femkit, where
  the person's rule is that every job's resources are stated.
- **A `[programs]` table beside `programs.toml`**, or a program's source
  kept in the jobs domain's catalogue of files: two registries of femkit's
  programs.
- **A whole run folder shared with an observe stage**: what it read could not
  be checked; the declared files, each by its hash, can.
- **A manifest beside `stage.json`**: two records of what one stage was made
  from and prepared for.
- **A rank count chosen at launch for a solve**: Elmer's partitioned mesh is
  made for one count, before the solve's job exists.
- **A decision stating its ability's digest**: a number the person would be
  asked to copy, where femkit can keep it when the decision is first used.
- **Benchmark projects in femkit's data folder**: projects the person could
  not open, check or launch as any other.
- **femkit's own layer building NGSolve's mesh, saved as `.vol`**: Netgen's
  own reader of Gmsh's mesh does the work, and a mesh read so and saved as
  `.vol` crashed the process (measured 2026-11-28).
- **Elmer's mesh partitioned at the import** (`-metis` given to the
  conversion): it writes no `mesh.names`, and a run naming its groups stops
  (measured); cut in place, the names stay.
- **The link made by the run script**: the run script arranges no file,
  as the earlier tool's computes and arranges everything in Python on the
  host before the script starts; `job launch` makes it.
- **Every share copied into the run, or none ever placed**: a copy is a
  second mesh per solve, and Elmer reads its mesh by one fixed name with no
  option for another (measured).
- **Trusting the engine with a group's name**: both engines drop a
  misspelt name without a word, Elmer exiting 0 (measured).
- **An observe stage reading the report and the groups from their stages'
  newest runs**: a meshing stage launched again after the solve would hand
  it another mesh's regions than the solve read.
- **An older finished run standing in for a newest one that failed**: the
  person's earlier rule, one wording everywhere: the newest run, which must
  be finished.
- **Held back computed by every reader**: `study flow`, `case list` and a
  save's impact would run every input writer to learn what a form says.
- **A launch folder's `waiting`**: one name for two states in one chain.
- **A launch folder launched once only**: the earlier tool's group is
  launched again whole to continue.
- **A second verify writing every file anew**: it would overwrite what
  the person changed in a project femkit told them is theirs.

## Consequences

- **Stages**: the stage kinds femkit's building blocks — geometry, mesh,
  convert, solve, translate, observe — composed per engine by its plan, the
  `[plan]` of its definition, and the `handover` kind withdrawn; the `mesh`
  and `convert` kinds filled by the meshers and converters the plan names,
  keyed by the engine, in the meshing job; the geometry one stage serving
  every engine, writing `geometry.brep` always; `study prep` without an
  engine writing no stage; the `solve` kind filled by an engine, its environment the engine's —
  the word `engine` in a kind's `environment` withdrawn; the `translate`
  kind filled by output translators, bringing the person's own as a part;
  the `observe` kind made one per observables part reading the study, per
  case, per engine; each kind's slots naming their sources, each filler
  type its slots' fields and whether an engine fills it; `batch` stated
  beside `job` on each kind, and `stages.toml` declaring the three jobs with
  the study's table each reads its resources from; `solve/run` withdrawn as
  an artifact type; one state, `held_back`, for every held-back stage,
  recorded by prep in `computed/<study>/held_back.json`, its task `hold`;
  input roles with their shape, `placed` and `through`; the solve's
  `before`, the names check (withdrawn 2026-12-18: the solve's `before` is
  the groups check, `stages/check_groups.py`, geometry.md § 5.1); the
  launch folder's `unready`.
- **Programs**: every program a stage runs an entry of `programs.toml`, by
  its path, the monitor and the modules every such program has among its
  declarations; `stages.toml`'s `[programs]`, `jobs/files.toml`'s folder of
  programs and its `source` and `module` for programs withdrawn; a generic
  check of declared outputs for the translate and observe kinds; the
  names check, `stages/check_names.py` (withdrawn 2026-12-18, above); the
  place rule's one module,
  `stages/places.py`; `core/process.py` admitted by the path rule; the
  monitor's flag, `every_run`.
- **Artifacts**: `mesh/report`, written by the block that makes the
  engine's mesh, `handover/report` withdrawn; the engine's mesh — Elmer's
  folder, Netgen's `mesh.vol`, or a component's own MSH 2.2 given to
  NGSolve through its conversion's run; the files each engine's solve writes, declared by
  its definition for each formulation; the first standard form,
  `form/nodes`; each group's place in `groups.json`. The hand-overs'
  folder goes: `elmergrid` and `readgmsh` — the data's `layer`, renamed —
  are converters, `femkit/data/converters/`; the `netgen` hand-over is
  withdrawn, Netgen's mesher writing its report itself.
- **Identity**: a mesh's or a conversion's ID holds the stage it takes
  from, the recipe resolved, its filler's declaration, the engine and its
  plan, the groups a conversion hands and, where it partitions, the solve's
  rank count; a solve's, its case, its engine and `[solve.<engine>]`, the
  match's digests, the engine's units, the stages it takes from and its
  writer digest; an
  observe stage's, its solve's ID, never a run; a benchmark study's solves
  hold no proof digest; a geometry's, the vocabulary of places its check is
  handed. `stage.json` is raised to its fourth shape.
- **Prep**: one prep writes every stage; a stage waiting on another job's
  stage is written and placed, its launch leaving it out until what it
  takes from finished; a launch folder names the action that writes it
  again, and nothing that follows it; every finding that holds a stage back
  a warning, prep exiting 0.
- **Records**: a run records the run each share was read in, and whether
  `--from` named it or which run's record led to it; the share naming its
  run withdrawn; a share placed by its fixed name, a link `job launch`
  makes; a check's warnings beside a passed verdict, `not-converged` among
  them; a request's `before`, run in block 11; the run script's
  dry run typed inside its folder and moved after its environment is
  entered and verified, and every check runs after the command, told how
  it exited; the effective parameters written before the solve where the
  engine reads its own input; femkit's record of each decision's ability
  digest and engine version beside the study's kept values.
- **Formulas, data and units**: the formula grammar beside the unit grammar
  in `core/units.py`, its functions declared in `units.toml`; every value
  an input writer is handed converted there into the engine's declared
  units by one function, the coordinates' scaling and a field's data's
  factors among them, an angle by the one exact radian conversion; a
  formula handed as its tree, each engine spelling it by its syntax table;
  a formulation's parameter
  declares the forms it accepts; an engine's abilities declare the forms it
  writes, data `approximated`; a project gains a `data/` folder for the
  netCDF files the person brings; a definition may be an array, its `dims`
  declared, cited where a field accepts data; Elmer's data rendered by its
  input writer into the point file its reader takes. Enabling `GridDataReader` in
  Elmer's recipe is an environment change, the person's, not decided.
- **Files and the flowchart**: a recipe's `mesher` withdrawn; the study card's engines and every match
  line off the flowchart, onto the workflow view.
- **Commands**: `study match`, `case match`, `formulation verify`,
  `formulation record`, `result show`, `result compare`, each with
  `--engine`; `case show`; `job launch --from`; `study flow --engine` draws
  an engine's stages, every one after the geometry its plan's.
- **Benchmarks**: easy exact problems, each held to its exact answer within
  its accuracy tolerance; no convergence rate fitted anywhere in femkit, and
  M9's convergence analysis withdrawn; benchmark projects under the
  projects root, verify's record of what it copied in each; the third
  template, `charged_square`, with a benchmark naming its `study`;
  `formulation record`'s outcome, refusals and exit codes.
- **Measured on 2026-11-28** (the Context): ElmerGrid's numbering and its
  `mesh.names`, ElmerSolver mapping sections by name and on a mesh cut in
  place for two ranks, its mesh read through a link, its outputs' folder,
  its exit codes and its echo of the values it used; NGSolve's reading of
  MSH 2.2, a `.vol` of it crashing, its `Inverse()` without MPI; MATC's and
  NGSolve's forms of a formula; `VoxelCoefficient`'s layout; both engines'
  accuracy on the charged square.
- **Measured on 2026-12-17 and 2026-12-18** (plan § 4, T, slice 2): how
  NGSolve's input names a group that shares a piece with another, what
  `ReadGmsh` does with such an element, what Gmsh, ElmerGrid and
  ElmerSolver do with a piece two groups share in 2-D and 3-D, and how
  Netgen keeps a shared piece named after both groups, the rules now in
  [`geometry.md`](../contracts/geometry.md) § 5.1.
- **Still unmeasured**, each measured by T before code relies on it:
  ElmerGrid's numbering in 3-D;
  each formula function's spelling beyond `sin`, `cos` and `pi`; how each
  engine's input states the coordinates' scaling; Elmer's
  `DataToFieldSolver` run, and how the array
  reaches NGSolve's script; the file NGSolve's script exports for its
  standard translator, and the environment each standard translator runs
  in; whether Netgen meshes femkit's geometry file as written, and how each
  recipe key maps onto Netgen's settings — slice 2, which settles NGSolve's
  plan, a Netgen meshing block or Netgen inside its solve.
