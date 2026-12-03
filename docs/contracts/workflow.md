# Workflow contract — stages, the study's workflow graph, and their folders and jobs

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** this contract owns:

- the line between a study's structure and its translation;
- the building blocks, the stage kinds, declared as data, and how a study's
  stages are composed from the chosen engine's plan;
- the typed artifacts that flow between stages;
- the meshers' and converters' place as fillers of the meshing blocks;
- a study's workflow graph;
- a stage's identity and state;
- folder writing, which turns a stage into its calculation folder;
- a study's stages put into jobs, one for each case and one for the study's
  geometries;
- a change's impact;
- the commands that read or make stages: `study prep`, `study flow`,
  `case list`, `case show` and `project save`.

Other documents own these:

- what a project holds and where each path is:
  [`projects.md`](projects.md) § 2;
- how a calculation folder runs: [`jobs.md`](jobs.md);
- the geometry script, its contract, the mesh recipes, the groups of a
  built geometry, the mesh's check and how each engine's plan realises the
  mesh: [`geometry.md`](geometry.md);
- an engine's plan as a declaration: [`definitions.md`](definitions.md)
  § 4.8;
- the rules each part is checked by: [`models.md`](models.md);
- how the page draws the graph: [`web.md`](web.md) § 2.4.

## The short version

| rule | § |
|---|---|
| femkit works at the level of structure, configuration, data and relations: every stage's work is a tool's — the person's script, a mesher, a solver — wrapped by a contract femkit declares, checks, wires and runs | 1 |
| **Two layers, a hard line between them**: the **description** — the person's files and the flowchart, the calculation's structure and its conceptual steps, engine-neutral, showing no engine-specific instance — and its **translation**, the **workflow** and its **execution**, made only when the study is consolidated for a chosen engine, by that engine's **plan** | 1 |
| A case's stages are instances of femkit's **building blocks**, the **stage kinds**: geometry, mesh, convert, solve, read, translate and observe. Each kind is declared as data. It states each slot with the source it comes from, how many stages it makes, the study's table its resources are read from, and the part whose files it brings. **The chosen engine's plan composes them.** The plan says which blocks realise each conceptual step, in what order and in which environment, and which steps merge or split. There is no fixed chain that every engine follows | 2 |
| **Each block's environment is its own**: the geometry in `gmsh`; each meshing and conversion block in the environment its filler names, as the engine's plan composes it; the solve in the engine's; each translator and the observables in theirs | 2 |
| **One job per case** (the person, 2026-12-02). A job holds one case's stages after its geometry, in one engine, and runs them in their order. The case's loop runs inside its solve. The study's geometries are made once, by the study's own job, which is named with no engine. One job is one diagram in Runs. **Stages do not chain across jobs.** The person launches each job once what it reads has finished, when its stages' states offer it. Every job ends with the next step. A run takes what it builds on at its launch, from the newest run of each stage it takes from, which must be finished, or from the run `--from` names, and it records which run it read. Within a job, a stage runs behind the stage it takes from. Jobs are related only by what one reads of another's, and by a submission | 3, 5 |
| What flows between stages is a typed **artifact**, opened as its type says; a wire joins an output to an input of the same type, so a mismatch is a finding before anything runs | 2.2 |
| A **mesher** fills a mesh block and a **converter** a convert block, each declared as a contract and named by an engine's plan; a **pass-through** takes the mesh the person's script wrote | 2.3 |
| An **output translator** — the one thing "translator" names — is the translate stage's: a declaration and a Python script, run as femkit runs the person's Python, turning what an engine's solve writes into a standard form a script reads; femkit converts nothing itself | 2.4 |
| A study's **workflow graph** is derived for one machine and never stored. It has one node per stage, shared where the content is shared. **An axis that changes what the geometry or the mesh is handed makes cases.** Every other axis is each case's **loop**. The loop's sets run inside the case's one solve, on its one mesh, as the engine's plan says | 2.1, 3 |
| A stage is **made once, within a study, per machine**, named by what it is made from — never by a run of another stage — which its folder keeps; a geometry serves every engine, and every stage the engine's plan composes after it, and what follows them, is keyed by the engine | 4 |
| **Folder writing** turns a stage into its calculation folder from its kind's slots and its listed context. A solve's input is written as femkit rendered it from its engine's input writer's form in prep's plan. Each stage asks the resources the study states for its kind. A stage that runs the loop asks its wall once for each set. A job asks what its stages ask, by [`jobs.md`](jobs.md) § 1.2's one rule. No resource is asked by default | 5 |
| A stage's **state** and what `study prep` does in each are declared as data; every held-back stage reads `held_back`, its reason named | 6 |
| **`study prep`** is the one step between a written study and its launches: its definitions computed and validated, its cases, every stage and their jobs, planned whole before anything is written; `--engine` chooses the engine that solves; **`study flow`** shows the graph, and the page's **Prepare** runs the same operation | 7 |
| A save in the page's text editor shows its **impact** first — what it breaks, which promise it breaks, what it makes impossible, which stages it makes anew — by a closed table of comparisons, each its owner's | 10 |

## 1. One chain, three views

femkit supports the design of a calculation — its structure, its
configuration files, its data and the relations between its parts — and runs
it; it does no part's work itself. Each stage's work is a tool's: the
person's Gmsh script builds the geometry, a mesher meshes it, an engine
solves, the person's observables script reads the solution. femkit declares
each tool's contract, checks what goes in and what
comes out, wires the stages, writes their calculation folders, puts them in
jobs and runs them
([`jobs.md`](jobs.md)). A part of femkit that would do a tool's work is
raised with the person first, as its own question.

**Two layers, and a hard line between them** (the person, 2026-11-28; the
rule is [`../design.md`](../design.md)'s, and
[ADR 0027](../decisions/0027-the-translation.md) records it). The
**description** is the calculation's structure: the person's files and the
flowchart drawn from them, whose conceptual steps — the geometry, then the
mesh, then the solve, then the observables; never a study's step of
physics ([`models.md`](models.md) § 4.2) — are the same for every engine.
It names no stage, environment, program or job, and the flowchart shows no
engine-specific instance: no engine on a study, no mesher on a mesh recipe,
no conversion, translation or stage card. The **workflow** and its
**execution** are the **translation**: the description consolidated for
the engine chosen to solve, at prep, by the plan that engine declares
([`definitions.md`](definitions.md) § 4.8) — a conversion, and where the
engine does better an optimization. Every stage instance, its folder and
its job exist only for a chosen engine, derived from its plan (§§ 2–5),
and are drawn in their own views, never on the flowchart; a command that
makes or draws them names its engine, required (§ 7). With studies coupled across engines, after M9,
one consolidation may span several engines, one for each study.

```mermaid
flowchart LR
    subgraph D["description — the structure, engine-neutral"]
        P["definitions"] --> C["component<br/>script + contract"]
        C --> S["study<br/>no engine named"]
        R["mesh recipe<br/>what mesh is wanted"] --> S
        Y["physics"] --> S
        S --> O["observables part"]
    end
    subgraph W["workflow — the translation, for the engine chosen, by its plan"]
        G["geometry<br/>(gmsh), one for every engine"] -->|"geometry/xao,<br/>geometry/brep"| M["the plan's meshing blocks —<br/>Elmer: Gmsh's mesh (gmsh),<br/>ElmerGrid's conversion (elmer)"]
        M -->|"the engine's mesh,<br/>mesh/report"| V["solve<br/>(the engine's environment)"]
        V -->|"the files its form says it writes;<br/>the report and the groups<br/>of the mesh it read"| B["observe<br/>(the part's script, postprocess)"]
    end
    subgraph X["execution — on that machine"]
        F["calculation folders<br/>runs/&lt;study&gt;/…"] --> J["jobs: one per case, its stages<br/>in order, its loop in its solve;<br/>one for the study's geometries —<br/>each launched by the person"]
    end
    S -->|"study prep --engine"| W
    W -->|"folder writing (§ 5)"| X
```

| view | what it is | derived by | drawn |
|---|---|---|---|
| description | the parts and their references — the structure, naming no engine | `models` ([`models.md`](models.md) § 11.2), `project graph` | the Project workspace — the flowchart |
| workflow | each job's stages, as the chosen engine's plan composes them, with their typed wires and each stage's state. A job's stages are a case's, or the study's geometries | `femkit/workflow/graph.py`, `study flow --engine` (§ 3) | the Runs workspace, one job at a time (§ 9) |
| execution | each stage's calculation folder, its runs, the job each rides | the workflow graph with the jobs domain's facts (§ 6; [`jobs.md`](jobs.md) § 5) | the Runs workspace, over the workflow |

All three are one graph document ([`web.md`](web.md) § 7.6), drawn by one
element. A stage names the parts it is made from; that one declared relation
is how the page relates the views, in both directions (§ 9) — the only
thing of the translation a part's node is told.

## 2. Stages

A **stage** is one instance, for one case, of one of femkit's building
blocks, its **stage kinds** — its geometry; the blocks the chosen engine's
plan composes for the mesh and the solve — a meshing, a conversion, the
solve; after the solve, a translate for each output translator a part
reading the study needs; and an observe for each observables part that
reads the study — and is one calculation folder ([`jobs.md`](jobs.md) § 1;
[ADR 0027](../decisions/0027-the-translation.md), the two layers and
decision 1). "Stage" is the earlier tool's word; femkit's "step" is a
study's step of physics ([`models.md`](models.md) § 4.2), and a
**conceptual step** — the geometry, the mesh, the solve, the observables —
is the description's (§ 1).

**An engine's plan composes the blocks** (the person, 2026-11-28: the
translation "is necessarily a conversion and in some cases optimization
(for example what's the best way to place the mesh step) of the abstract
definition in the flowchart"). `stages.toml` declares the conceptual steps,
in their order, and the blocks that realise the geometry and the
observables for every engine — the geometry by the `geometry` kind, the
observables by the `read` kind, the `translate` chain and the `observe`
kind; each engine's
plan, `[plan]` in its definition ([`definitions.md`](definitions.md)
§ 4.8), declares how it realises the mesh and the solve: for a mesh from
the geometry, and for a mesh the component's script writes, which blocks,
each a kind with its filler — a mesher, a converter — in what order; a
step it merges into another — its meshing inside its solve's own process,
composing no meshing block — or splits — Elmer's mesh, Gmsh's meshing then
ElmerGrid's conversion; and how each key of the mesh recipe maps onto its
settings ([`geometry.md`](geometry.md) §§ 6, 8). The workflow reads the
chosen engine's plan generically, at prep and wherever a stage's identity
is formed — its graph (§ 3), each stage's identity (§ 4), its folder (§ 5)
and its job (§ 5) derived from it — and never compares an engine's name.
Loading refuses a plan naming a kind no `stages.toml` declares, a kind the
conceptual step it realises cannot hold, a block whose inputs no block
before it in the plan or the geometry gives by type, or a kind twice in one
route ([`definitions.md`](definitions.md) § 2.2).

**Each step's environment is its own**
([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 1, the person's rule: "the only thing that can be physics/equation
specific is the study section, all the others are tied to environment
created specific for those steps"), and each block of an engine's plan in its own
environment, as the plan names it. The solve runs in the engine chosen when
the study is solved, `study prep --engine` (§ 7) — the environment that
engine resolves to ([`framework.md`](framework.md) § 5); each meshing and
conversion block in the environment its filler names, `provided_by` —
Gmsh's meshing in `gmsh`, ElmerGrid's conversion in `elmer`, Netgen's
meshing in `ngsolve` — so Elmer's mesh is two stages in two environments,
chained by data ([`geometry.md`](geometry.md) § 8;
[ADR 0027](../decisions/0027-the-translation.md) decision 1). Every other
step runs in the environment that is its own, whatever the engine: a
project's definitions in `model_prep` ([`models.md`](models.md) § 3); the
geometry in `gmsh`, the geometry kind's; a standard output translator in
the one its declaration states, and the person's own in `postprocess`
(§ 2.4); the observables in `postprocess`. So a study's `[solve]` is all
of it that is an engine's ([`models.md`](models.md) § 5.1); nothing of an
engine enters the geometry, which serves every engine's plan, and an
engine's meshes are its own, made in its form. When an engine is chosen,
femkit checks, before anything runs, that its plan realises the study's
mesh (§ 2.2); prep names its engine, required (§ 7).

`stages.toml`, `artifacts.toml`, the meshers', the converters' and the
output translators' files and each engine's plan hold the shipped rows and
are their authority; the tables of
§§ 2.1–2.4 summarize them, and give
way to the reference pages once those render each file's rows
([`definitions.md`](definitions.md) § 2.3; plan § 4, T).

### 2.1 Stage kinds — `femkit/data/stages.toml`

`stages.toml` holds these:

- `made_from`, the name of the file each stage folder keeps of what it is
  made from (`stage.json`, § 4).
- `status`, the artifact type of the run-status record. Every solve's
  check, its engine's parser's status, writes the record among the solve's
  outputs. The type is declared there once for every engine
  ([`models.md`](models.md) § 9.1).
- The conceptual steps, `[steps.<step>]`, in their order. Each step states
  by one field of two how it is realised. The first is `kinds`, the stage
  kinds that realise it for every engine, in order. The geometry's kind is
  `geometry`. The read's kinds are `read` and `translate` (`translate` with
  T). The observables' kind is `observe`. The second is `plan = true`: the
  step is left to the chosen engine's plan. The plan then names the blocks
  that realise it (the mesh's route) or the kind that does (the solve's,
  `[plan.solve] kind`; [`definitions.md`](definitions.md) § 4.8).
- Each filler type, under `[fillers.<type>]`.
- Each stage kind, that is each building block, under `[kinds.<kind>]`.
- `closing`, the step a study's jobs end with once its observe stages in
  the engine have finished. It names the step by its registered operation's
  name, as data, with its words and the heading it stands under (§ 5).
- `next`, the words `study prep`'s next steps are said in (§ 7).
- `shown`, the words a node's card says of it in the flowchart. These are
  the label of each fact a stage's card shows, and the tag of a stage
  several cases share, with `{cases}` for how many. They are also the label
  of each fact a part's card shows: a study's cases, a definition's value
  and the project's description (§ 3; [`web.md`](web.md) § 7.6).

A sentence's placeholders are its field's, checked when the file loads
([`core.md`](core.md) § 2.1). Each is declared once, as data
(`femkit/definitions/stages.py`). Code reads each declaration, and never a
kind's, a filler's, an environment's, an engine's or a part's name
([ADR 0027](../decisions/0027-the-translation.md) decisions 6–7). A kind
states:

- `documents`, the ones femkit writes for it;
- its **slots**, each stated once: `environment`, the environment a stage
  of it runs in, by its name — the one home of a stage's environment;
  `inputs`, `outputs` and `asked` — the outputs it gives only when asked —
  each a table of the role its program and check call it by to its artifact
  type (§ 2.2), **per role**: each input role its own source (below) and its
  **shape**, `one` file or `many` — every file of its type its source gives,
  an engine's mesh folder's files or the files a solve's form says it
  writes; where its program reads a share by a fixed name, `placed`: the
  share takes, in the run, its artifact's file name, a symbolic link to
  what it shares, read in place ([`jobs.md`](jobs.md) § 2) — the solve's
  `mesh`, which Elmer's input names `mesh` and NGSolve's by the file its
  plan gives it, `mesh.vol` or a component's own `mesh.msh`; and,
  for a share read of the run another input's run read, `through`, that
  input's role — an observe stage's solve's `outputs`, `report` and
  `groups` through its standard forms, so it reads the files of the very
  solve run its form was read from, and the report and the groups of the
  mesh that run read, never their own stages' newest runs
  ([`jobs.md`](jobs.md) § 2; a part taking no form reads its solve's
  newest run) — each input role's shape and `through` derived, never stated:
  `many` where its artifact type is a folder, which `artifacts.toml`
  declares by a flag, `folder = true` (§ 2.2), or where its source gives
  several files of the type, and `one` otherwise; `through`'s folders, the
  chain of stages its named input's stage took from back to the stage that
  writes the role's type, found from their `takes_from`; `program` and
  `check`, each a femkit program by its path in
  `programs.toml` (below), or a command, with its arguments — every kind's
  `check` a program, which writes the run's verdict and outputs
  (`{checked}`, `{outputs}`); and `before`, where a kind has one, a femkit
  program run in the run before its program, which must pass for the
  program to run — the solve's names check ([`models.md`](models.md)
  § 9.1). A slot is
  either stated by the kind itself, or names its **source**, of the closed
  list `filler` — its filler's declaration, by the field its filler type
  maps the slot to (below), as a mesh's environment is its mesher's
  `provided_by` — `plan` — the last block of its engine's plan's route
  for the case's mesh, by the role's name: the output of that block of the
  role the input names, whatever its type — the solve's `mesh`, Elmer's
  folder `mesh/elmer` from the conversion, and its `report` — or, where
  the route is empty, the geometry's — `form` — its
  engine's, for its case ([`models.md`](models.md) § 9.1): the solve's
  command, which its input writer's form gives, at prep alone; and the
  files it writes — each artifact type its engine's definition declares a
  solve of its formulation writes, which the form's `writes` names, each of
  them and none other, held by femkit's check — with the run-status record
  its check writes (`status`, above), so the graph wires a solve's outputs
  with no input written (§ 4); each output by the one naming rule of
  a role from its artifact type — the type's form part, each `-` or `.` an
  `_`: `solve/elmer-vtu`, `elmer_vtu`; `solve/status`, `status` — `solve` — the
  solve it takes from, for a kind after the solve: the files that solve
  gives, an observe stage's `outputs` — and
  `brings` — the part the kind brings, by what that part declares: an
  observe stage's standard forms, those its part declares it takes (`forms`, each of its
  observables' `takes.forms` once). Loading refuses
  a slot stated nowhere, or both stated and sourced; a `filler` source on a
  kind with no `filled_by`, a `plan` source on a kind no conceptual step
  leaves to an engine's plan, a `form` source on a kind whose filler type is
  not declared filled by an engine, a `solve` source on a kind no stage of
  an engine-filled kind comes before, a `brings` source on a kind that
  brings no part; and a filler type mapping no field to a slot a kind takes
  from it. Where an engine's declaration gives the environment, it is the
  one the engine resolves to for the resources the kind asks (`resources`,
  below; [`framework.md`](framework.md) § 5). It is the engine's `-cuda`
  twin only where those resources ask GPUs;
- `filled_by`, the filler type that fills it, where one does (below);
- `per`, how many stages it makes for a study and what each is one of, of
  the closed list `case` — one for each case the study makes, shared by the
  cases whose content for it is the same (§ 4) — `engine` — keyed by the
  engine chosen to solve, its stages of one engine kept apart from
  another's; whether the kind is made at all is another fact, the
  conceptual step's: a kind its step realises for every engine — translate,
  observe — is made in every engine and keyed by it all the same, and a
  kind its step leaves to the plan — mesh, convert — only where the chosen
  engine's plan composes it — `reader` — one for each part of the kind it `brings`
  whose reading relation, as the layout declares it, names the study
  ([`projects.md`](projects.md) § 4: an observables part reads the studies
  its `studies` names) — and `translator` — one for each output translator
  the chain from the standard form its read gives to one a part reading the
  study takes holds (§ 2.4); the graph reads it, never a kind's name (§ 3);
- `resources`, the study's table that its stages ask their resources of,
  by the field the study's schema declares: `meshing.resources`,
  `solve.resources` or `observe.resources`. `schema check` checks it
  against that schema, as it holds `brings` to the layout
  ([`definitions.md`](definitions.md) § 2.3). The study's schema is the
  models domain's, above the catalogue, and the catalogue loads the
  address as written. So the study's tables are declared once, in its
  schema. `resources` is the one statement of what a kind's stages ask. A
  job asks what its stages ask, by [`jobs.md`](jobs.md) § 1.2's one rule
  (§ 5);
- `brings`, the part whose fixed files a stage of it gets in its folder, as
  the layout declares that part kind's files ([`projects.md`](projects.md)
  § 4) — `component`, its script and the files its contract declares, the
  script being the program it runs; `observables`, the part's
  `observables.toml` and `observe.py`, which femkit's program runs, and the
  standard forms its observables take (`takes.forms`), which join its
  inputs; `translator`, an output translator of the project's own, its
  `translator.toml` and `translate.py`, which femkit's runner runs, where
  the kind's filler is such a part (§ 2.4) — or none;
- `one_process`;
- `by_role`, where its program is handed each share by its role,
  `ROLE={share:FILE}`, after its arguments — a read's and an observe
  stage's, whose shares are as many as the files their solve writes — the
  one statement of it, never read from an input's source.

**Cases and loops** (the person, 2026-12-02: "those paramters that
differentiate the jobs, better be constrained to the input/output
declaration of the cards"; [ADR 0032](../decisions/0032-one-job-per-case.md)
decisions 1–2). This is not built yet (plan § 4, checklist item 14b).
[`models.md`](models.md) § 5.1's one rule says which axes make cases and
which make each case's **loop**. The rule reads what the geometry and the
mesh are handed, which is the documents their kinds' builders write (§ 4).
It never reads a step's or a kind's name, nor an engine's plan, so every
engine solves the same cases and the same loop. A stage's documents are
built from what its kind is handed alone, never from the case's ID. The
solve runs its case's loop, one **set** after another, as the engine's plan
says ([`definitions.md`](definitions.md) § 4.8, `[plan.solve] loop`;
[`jobs.md`](jobs.md) § 5.6). Its read and translate stages read each set's
output. An observe stage computes each observable at each set. A case with
no loop runs one set.

**Filler types** — `[fillers.<type>]` — each declares where its
declarations lie — `declarations`, the type of shipped definition that holds
them, by its name in the catalogue, whose one list says where its files are:
`meshers`, `converters`, `environments` ([`definitions.md`](definitions.md)
§ 2.1) — and **how one is chosen** for a stage, by one rule of a
closed list, each read by one generic function: `plan` — the chosen
engine's plan names it, for the block it composes, a mesh's mesher and a
conversion's converter, from the geometry or from a mesh the component's
script writes, as its contract declares one ([`geometry.md`](geometry.md)
§§ 3, 8); `request` — a request field names it, the engine by `--engine`
(§ 7); and `chain` — declarations whose types
join from a source to a goal, the output translators from what a solve's
form says it writes to each standard form a part reading the study takes
(§ 2.4). Each filler type also declares **which field of its declaration
fills each slot** it fills, and, for the environment, **how that field
resolves** — the mesher's and the converter's `provided_by`, an
environment by its name, and their `program`, `arguments`, `check`, `reads`
and `writes` — a converter's `gives` too; the engine's, named by the
request, its slots keyed by the kind it fills: for the read, `parser.read`,
the environment its definition names for its parser's read; for the solve,
none, the solve listed in the filler type's `own` — a stage of such a kind
runs in the environment its filler's declaration is, the one the catalogue
resolves the requested engine to ([`framework.md`](framework.md) § 5), its
`-cuda` twin where the job's resources ask GPUs. A filler type also gives
**programs** a kind's argument list names by a placeholder, `programs`,
each with the field of its declaration naming its path: the engine's,
`{parser}`, its definition's `parser.path` — so the solve's check, stated
by the kind, runs the parser's `status`, and the read's program, stated by
the kind, its `read`; the
translator's `takes` and `gives`, and its environment by **one rule**, stated
once on the translator filler type: a declaration femkit ships states its
`environment`, and one the project brings runs in the environment the
filler type names for it, `postprocess`, with the packages its project
declares — and, by a flag, whether an engine fills it (`engine`), which a
`form` source and the environment's `-cuda` twin read.
So the four filler types — `mesher` and `converter` by `plan`, `engine` by
`request`, whose declaration is the engine's environment definition with
its plan and the parser it names ([`models.md`](models.md) §§ 6.1, 9.1), and
`translator` by `chain` — are
data, and no code path exists per type.

`{checked}` and `{outputs}` name the run's records the check writes
(`jobs.md` § 2). The read, translate and observe kinds' check is one
program, `stages/check_outputs.py`, the generic check of declared outputs:
it passes a run whose command exited 0, whose program's `returned`
document — what each function returned, held or refused by the one check
of a typed value or of a standard form, with why — holds no refusal, and
which left every output its request lists, and it writes `checked.json`
and, when passed, `outputs.json`, failing with the program's reason
otherwise. The solve kind's check is its engine's parser's **status**, run
after the command however it ended, which writes the run-status record,
`status.json`, among the solve's outputs ([`models.md`](models.md) § 9.1).
The **read** kind is the engine's parser's **read** (the person,
2026-11-28; [ADR 0027](../decisions/0027-the-translation.md) decision 22).
There is one read stage for each solve. It comes after the solve, in the
job that holds its solve. It turns the engine's result files into the first
standard form, `form/nodes`, in the environment its engine's definition
names for its read, which is `postprocess` for Elmer. Translators come
after it and take standard forms alone (§ 2.4).
The solve kind's `before` is
femkit's names check, `stages/check_names.py`: handed the group names the
input uses, the `names` document folder writing writes from what the input
writer was handed, and the engine's mesh report, `mesh/report`, which the
solve shares, it
passes when every name is among the report's, and otherwise stops the run
before the engine starts, naming each missing — since both engines drop a
section whose name their mesh lacks without a word ([`models.md`](models.md)
§ 9.1). The observe kind's `environment = "postprocess"` and
`brings = "observables"` are the one home of where every observables part's
`observe.py` runs, which `project check` reads what it may import from
([`models.md`](models.md) § 5.2) and `env install` what to install into
([`envs.md`](envs.md) § 2). In summary, each slot by its source:

| field | geometry | mesh | convert | solve | read | translate | observe |
|---|---|---|---|---|---|---|---|
| realises | the geometry, for every engine | the mesh, where the engine's plan composes it | the mesh, where the engine's plan composes it | the solve, the kind `[plan.solve] kind` names — and the mesh, where the plan merges its meshing into it | the observables, for every engine | the observables, for every engine | the observables, for every engine |
| `filled_by` | — | `mesher`, by `plan` | `converter`, by `plan` | `engine`, by `request` | `engine`, by `request` | `translator`, by `chain` | — |
| `per` | case | case, engine | case, engine | case, engine | case, engine | case, engine, translator | case, engine, reader |
| `resources` | `meshing.resources` | `meshing.resources` | `meshing.resources` | `solve.resources` | `solve.resources` | `observe.resources` | `observe.resources` |
| `inputs` | the kind's: none from a stage; the component's declared definitions and files ([`geometry.md`](geometry.md) § 3) | the filler's: what its mesher `reads` (§ 2.3), from the geometry | the filler's: what its converter `reads` — the mesh — from the block before it in the plan, and the document of the groups it hands the engine, which its check holds the report to ([`geometry.md`](geometry.md) § 8) | the plan's: `mesh`, the engine's mesh, `placed` — of shape `many` for Elmer's folder — and `report`, the `mesh/report`, which the names check reads, each by its role from the plan's last block — or, where the plan merges its meshing into the solve, what that meshing reads of the geometry (decided with slice 2) | its solve's: `outputs`, the files its solve's form says it writes, the run-status record among them; the kind's: `report`, the `mesh/report`, `through` its `outputs`, each handed group's regions as the read needs them | the filler's: the standard form its output translator `takes` (§ 2.4) | each role has its own source. From its solve: `outputs`, the files its solve's form says it writes, each by its type, of shape `many`. From the part, through `brings`: each standard form its `takes.forms` names, from the read or a translate stage (§ 2.4). From the kind: `report`, the `mesh/report`, and `groups`, the `geometry/groups`, for each group's dimension. `outputs`, `report` and `groups` are each read `through` its `forms`, of the very solve run its form was read from and of the runs that run read |
| `outputs` | the kind's: `geometry/xao`, `geometry/groups` and `geometry/brep`, the same for every engine; `mesh/msh-2.2` when the component's contract declares a mesh | the filler's: its mesher's `writes` — `mesh/report` among them where it makes the engine's mesh | the filler's: its converter's `writes` — the engine's mesh where it makes one, and `mesh/report` | the form's: the artifact types its engine's definition declares a solve of its formulation writes, which the form names ([`models.md`](models.md) § 6.1), and the run-status record its check writes | the kind's: `form/nodes`, the first standard form | the filler's: what its output translator `gives`, a standard form | the kind's: `observe/values`, the case's observables ([`models.md`](models.md) § 10.1) |
| `environment` | the kind's: `gmsh` | the filler's: its mesher's `provided_by` | the filler's: its converter's `provided_by` | the filler's own: the engine's, or its `-cuda` twin's where the study's `[solve]` resources ask GPUs | the filler's: the environment its engine's definition names for its parser's read | the filler's, by its type's one rule: a femkit translator's declaration's; `postprocess` for one the project brings (§ 2.4) | the kind's: `postprocess` |
| `brings` | `component` | — | — | — | — | `translator`, where its filler is the project's own (§ 2.4) | `observables` |
| `program` | the kind's: the component's script, `{python} geometry.py {inputs} {output} {mesh?}` ([`geometry.md`](geometry.md) § 2) | the filler's: the mesher's `program` and `arguments` | the filler's: the converter's `program` and `arguments` ([`geometry.md`](geometry.md) § 8) | the form's: the command it returns ([`models.md`](models.md) § 9.1) | the kind's, naming the program its filler gives, `{parser}`: its engine's parser, `read` | the kind's: femkit's runner of the translator's script, `person/translating.py` | the kind's: femkit's observe program, `person/observing.py` ([`models.md`](models.md) § 10.1) |
| `before` | — | — | — | the kind's: `stages/check_names.py`, the names check | — | — | — |
| `check` | the kind's: `stages/check_geometry.py`, the check of the component's contract ([`geometry.md`](geometry.md) § 3). It writes what the geometry holds into `groups.json` ([`geometry.md`](geometry.md) § 7), and `geometry.brep` with Gmsh | the filler's: its mesher's — `stages/check_mesh.py`, the one check of a mesh ([`geometry.md`](geometry.md) § 5), which holds the region map to the promised groups: each in the mesh by name, at its dimension, with elements | the filler's: its converter's, by its path — `stages/check_report.py`, the report its program wrote held to the groups it hands the engine by the one check of a report: each with a region and elements there ([`geometry.md`](geometry.md) §§ 5, 8) | the kind's, naming the program its filler gives, `{parser}`: its engine's parser, `status` — the run-status record from its log and exit code, the files its form says it writes, and the effective parameters ([`models.md`](models.md) § 9.1) | the kind's: `stages/check_outputs.py`, reading the read's `returned` | the kind's: `stages/check_outputs.py`, the generic check of declared outputs, reading the runner's `returned` | the kind's: `stages/check_outputs.py`, reading the observe program's `returned` — what each function returned, held by the one check of a typed value ([`models.md`](models.md) § 5.2) |
| `one_process` | true | true | true | false | true | true | true |

A template's placeholders are the core's one grammar ([`core.md`](core.md)
§ 2.1): `{python}` is the environment's own `python` ([`jobs.md`](jobs.md)
§ 4, block 9); `{mesh?}` is left out when the contract declares no mesh; the
rest name the stage's own files.

**The programs a stage's job runs** are entries of femkit's one registry of
its programs, `femkit/data/programs.toml` ([`envs.md`](envs.md) § 4.4),
beside those an operation starts, in one shape
([ADR 0027](../decisions/0027-the-translation.md) decision 8). **Keyed by
its path only**: a program a stage's job runs is keyed by its path from
`femkit/engines/` — `"stages/check_mesh.py"` — its one name, which no field
says again; a key that is such a path is the discriminator, so such an
entry states neither `module` nor `command`, and one an operation starts
inside an environment is keyed by a name and states exactly one of them,
each checked when it loads. **The path rule**: a stage's program and every
module it runs with is named by its path — `stages/check_mesh.py`,
`stages/check_report.py`, `stages/check_outputs.py`,
`stages/check_names.py`, `stages/monitor.py`, `person/observing.py`,
`person/translating.py`, `elmer/convert.py`, `ngsolve/convert.py`, each
engine's parser, `elmer/parser.py` — never by its file's last name, since
both conversions are `convert.py`; the person's own files a stage brings
keep their names — `observe.py`, `translate.py` — so femkit's runners of
them are named apart, `observing.py` and `translating.py`, one folder
never holding two files of one name. One path outside `femkit/engines/` is
admitted, by the rule itself, `core/process.py`, the standard-library
module every such program has ([`framework.md`](framework.md) § 1). Every
path the registry holds — a key, each of its `modules`, the modules every
such program has — is of the one declared type of a program's path, its
shape declared once. **The modules every such program has are declared
once there**, as `beside`: `stages/documents.py` and `core/process.py`. An
entry names in `modules` the modules it runs with beyond them, each listed
once:

- `person/observing.py` runs with `person/functions.py` and
  `person/values.py`, and so will an output translator, with T;
- `stages/check_report.py` runs with `stages/report.py`, and so will
  `stages/check_mesh.py` where its mesher makes the engine's mesh, with
  slice 2;
- an engine's parser runs with `form.py`, `parsing.py` and
  `person/values.py`.

For a program that runs the person's Python, an entry also states
`timeout`, the time limit of each call into it, which is the one home of
that limit. Such an entry states no environment — its
environment rule: it runs in its stage's, whose one home is the kind's slot
or its filler's. The monitor is such an entry, marked by a declared flag,
`every_run`: copied beside every run and outside every stage's identity,
never named by a kind, a filler or a request. A kind, a filler's
declaration and an engine's definition name a program by that path; `job
prepare` copies each program a request names, with its declared modules,
the modules every such program has and the monitor, into the folder, each
under its file's last name there ([`jobs.md`](jobs.md) § 1.1). The jobs
domain's catalogue of files names each such file by that last name, its
writer and its readers, and nothing of where it comes from: the registry
is its one home. Loading refuses a path or a module `femkit/engines/` does
not hold, and two programs or modules that one folder would hold under one
name.

### 2.2 Artifacts — `femkit/data/artifacts.toml`

What flows between stages is an **artifact**, typed: its file's name, its
format and how it is opened — the environment and the command, or none for a
program outside femkit, ParaView ([ADR 0002](../decisions/0002-paraview-visualization-boundary.md)):

| type | file | format | opened |
|---|---|---|---|
| `geometry/xao` | `geometry.xao` | the OpenCASCADE shapes with their groups ([`geometry.md`](geometry.md) § 10) | `gmsh`: `gmsh geometry.xao` |
| `geometry/brep` | `geometry.brep` | the shapes alone, for Netgen ([`geometry.md`](geometry.md) § 8) | `gmsh`: `gmsh geometry.brep` |
| `geometry/groups` | `groups.json` | each promised group's dimension, and its pieces ([`geometry.md`](geometry.md) § 7) | — |
| `mesh/msh-2.2` | `mesh.msh` | Gmsh's MSH 2.2, as text | `gmsh`: `gmsh mesh.msh` |
| `mesh/regions` | `regions.json` | the region map ([`geometry.md`](geometry.md) § 5) | — |

Joined with what makes them
([ADR 0027](../decisions/0027-the-translation.md) decisions 1, 9) —
`mesh/netgen-vol` with NGSolve's plan, not built yet (plan § 4, T):

| type | file | format | opened |
|---|---|---|---|
| `mesh/netgen-vol` | `mesh.vol` | Netgen's own mesh, written by Netgen's meshing, where NGSolve's plan composes a meshing block ([`geometry.md`](geometry.md) § 8) | — |
| `mesh/elmer` | `mesh/`, a folder | ElmerGrid's mesh, the folder ElmerSolver reads — `mesh.nodes`, `mesh.elements`, `mesh.boundary`, `mesh.header`, `mesh.names` and `entities.sif`, measured — and `partitioning.<ranks>/` inside it where the solve runs on several ranks ([`geometry.md`](geometry.md) § 8) | — |
| `mesh/report` | `report.json` | each handed group's regions as the engine names them (Elmer's numbers, NGSolve's region names), and its elements there. The block of the engine's plan that makes the engine's mesh writes it. It is the one home of a group's regions there ([`geometry.md`](geometry.md) § 8) | — |
| `form/nodes` | `nodes.nc` | the first standard form (§ 2.4), which every engine's parser's read gives: a solve's values at its mesh's nodes, a file of the one store — the dimension `node`; the coordinates `x`, `y` and, in 3-D, `z`, each a length in metres; a variable for each field the solve wrote, named by the formulation's declared name — `potential`, electrostatics' `unknown` — with its `units`; `group`, the coordinate of the names of the groups the solve's input names, and `in_group` over `node` and `group`, whether each node lies in each group | any netCDF reader |
| `solve/status` | `status.json` | the run-status record its engine's parser's status writes ([`models.md`](models.md) § 9.1) | — |
| `solve/elmer-vtu` | `results/case_t0001.vtu` | Elmer's VTU of a solve on one rank, its `potential` at each node and each cell's `GeometryIds` (measured, [`models.md`](models.md) § 9.1), which Elmer's definition declares a solve of `electrostatics` may write | ParaView |
| `observe/values` | `observables.nc` | the case's observables, a file of the one store ([`models.md`](models.md) §§ 3, 10.1) | any netCDF reader |

and `mesh/view`, each mesh's copy ParaView opens
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)
decision 15), its format chosen by measurement when built. An artifact's
`file` is its path in the run — `results/case_t0001.vtu`, under the folder
Elmer's input names for its results. **An artifact whose file is a folder
says so by a declared flag**, `folder = true` — `mesh/elmer` — and is
recorded file by file: the request lists the folder, its check writes each
file in it, by its path from the run, into `outputs.json`, and a stage
taking it shares each ([`jobs.md`](jobs.md) § 2) — through one link to the
folder where its role is `placed`; an input role of such a type is of
shape `many` (§ 2.1).

What a solve writes in its run is its engine's own files: the engine's
definition declares, once for each formulation, each artifact type a solve
of it writes — the
solver's log among them, and its fields where its input writer asks for
them — as a mesher declares what it writes ([`models.md`](models.md)
§ 6.1), and each solve's form names them, held so by femkit's check
([`models.md`](models.md) § 9.1), so the graph knows them with no input
written, its check records each in
`outputs.json`, an output translator binds to them (§ 2.4), and an observe
stage takes them, each by its file and its SHA-256 in the solve's newest
run, which must be finished, read when the observe stage is launched —
never the run's folder whole ([`jobs.md`](jobs.md) § 2); femkit converts
nothing itself. An observe stage takes the standard forms its part takes,
each by its file, in its stage's newest run. Through the run its form was
read in, it also takes these:

- the solve's files, in the solve run that run read;
- the engine's mesh report that solve run read, for each group's regions;
- the `groups.json` of the geometry that mesh was made from, for each
  group's dimension.

Each is found by the runs' `shared.json`. So what it hands the person's
functions is of the very solve run its form was read from and of the mesh
that run read, never of a newer run of a stage before it
([`jobs.md`](jobs.md) § 2). Every file lies in its run.

A wire joins an output to an input of the same type: each engine's plan
is chained so when the plans load — every block's inputs given by the
geometry or a block before it ([`definitions.md`](definitions.md) § 2.2) —
so no description the person writes can leave a stage without its input.

**Whether an engine's plan realises the study's mesh** is checked when that
engine is chosen, since the study's file names none: the plan's route for
the study's mesh — from the geometry, or from the mesh the component's
script writes, as its contract declares one — at each geometry order of the
study's cases; an order no block of the route makes is that prep's refusal,
`Refused` · `has-findings`, carrying one error, `no-input`, at the study's
`mesh`, naming the engine — the solve's mesh, which no stage would write —
never a finding of `project check`, which reads the structure alone; its
next steps are the prep with each engine whose plan realises it. Which
engines can is a fact of the translation, which `study list` shows and the
prep's fill offers ([`models.md`](models.md) §§ 5.1, 11.1) — never drawn on
the flowchart (§ 1). With the match report (plan § 4, T) it is a match
line, `unsupported` ([`models.md`](models.md) § 6.2), which links here, as
is each recipe key the plan does not honour exactly
([`geometry.md`](geometry.md) § 6).

### 2.3 Meshers and converters fill the meshing blocks

A mesher's definition, `femkit/data/meshers/<name>.toml`, and a
converter's, `femkit/data/converters/<name>.toml`
(`femkit/definitions/meshers.py`), fill the mesh and the convert kinds'
slots: the environment that provides it, `provided_by`; its `program`,
`arguments` and `check`; what it `reads` and `writes`, each a table of role
to artifact type — a mesh, `mesh/regions` where a mesher makes the mesh,
`mesh/report` where it makes the engine's, and `mesh/view` where it makes
one; the dimensions and geometry orders it makes; and where the geometry
order of its mesh comes from, `order` — `recipe`, or for the pass-through
`contract`, the order the component's contract declares. Besides these, a
converter states:

- the groups it hands, by their dimension (`hands`);
- what it `gives` through its run, where it writes no mesh of its own;
- `partitions`, whether it cuts the engine's mesh for the solve's rank
  count ([`geometry.md`](geometry.md) § 8).

Neither names an engine, and none is a default: the engine's plan names
which realise its mesh, in order, and how
each recipe key maps onto their settings — a key its route does not honour
exactly a match line ([`models.md`](models.md) § 6.2;
[`geometry.md`](geometry.md) § 6) — never the recipe and never the study.

| mesher | provided by | reads | writes | built |
|---|---|---|---|---|
| `gmsh` | `gmsh` | `geometry/xao` | `mesh/msh-2.2`, `mesh/regions` — and `mesh/view` once built | yes, named by Elmer's plan |
| `netgen` | `ngsolve` | `geometry/brep`, `geometry/groups` | `mesh/netgen-vol`, `mesh/regions`, `mesh/report` | no (plan § 4, T, slice 2; [ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md)) — or Netgen's meshing inside NGSolve's solve, as its plan settles |
| `given` — the pass-through | `gmsh` | `mesh/msh-2.2` and `geometry/groups`, from the geometry stage | the same mesh unchanged, `mesh/regions` | yes, named by Elmer's plan |

The converters — `elmergrid`, ElmerGrid's in `elmer`, and `readgmsh`,
Netgen's reader of a component's own mesh in `ngsolve` — are
[`geometry.md`](geometry.md) § 8's, with what each was measured to keep.

The pass-through is for a mesh the person's script makes itself — a
transfinite block, an extruded layer, any control a mesh recipe does not
state: the component's contract declares that its script writes a mesh and
its order ([`geometry.md`](geometry.md) § 3), femkit names the file as it
names the geometry's, and every engine's plan starts its route for such a
component from it: the mesh stage's program, `pass_mesh.py`, passes it on
unchanged — the file copied byte for byte, never written again — and writes
its region map from it and `groups.json`, under the same check as any
mesher's. It honours no recipe key.
Whether `geometry.xao` keeps such controls is not measured.

### 2.4 The read and the output translators

An engine's solve writes its own files, in its own forms (§ 2.2), and
**only its parser knows them** (the person, 2026-11-28: "it should be a
modularized approach called parser which will be engine specific and with
unifed api and contract of what to exposed eventually to the user";
[ADR 0027](../decisions/0027-the-translation.md) decision 22): the parser's
**read**, run as a stage of the `read` kind, one for each solve, turns them
into the first **standard form**, `form/nodes` — the same for every engine,
which one `observe.py` reads whatever engine solved — in the environment
its engine's definition names for its read: Elmer's in `postprocess`,
where meshio 5.3.5 reads the VTU its solve writes (measured 2026-11-28,
[`models.md`](models.md) § 9.1). Its program is the parser by its path,
`elmer/parser.py read`, with the modules the parser runs with
(§ 2.1); what it returns, an xarray Dataset, is held by the one check of a
standard form to that form's declaration in `artifacts.toml` — its
dimensions, coordinates, variables and their units, every value finite —
and kept by the one store, its outcome written as the `returned` document
the generic check of declared outputs reads; what does not match, an
exception or a read past its time limit fails its run, naming the engine
and the case.

An **output translator** — "translator" names nothing else, and nothing
engine-specific — turns one standard form into another a script reads —
the solution's values at its nodes resampled onto a grid, say — as a
mesher turns a geometry into a mesh: a party with a declared contract,
never femkit converting the data itself
([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 7). It is **engine-neutral**: it `takes` a standard form — what a
read gives, or another translator's output — and `gives` another, and never
reads an engine's own file, which reaches a standard form through its
engine's parser alone. It is a declaration and a Python script, under the
one way femkit runs the person's Python ([`framework.md`](framework.md)
§ 6): one runner, `person/translating.py`, one static reader of its
functions, one check of what they return, and the one store for what it
gives — netCDF with its metadata in the file ([`models.md`](models.md)
§ 3) — whether femkit ships it, in `femkit/data/translators/`, or the person
writes it, as a part kind of the project. Its declaration states what it
`takes` and what it `gives`; it states no `program` of its own, femkit's
runner running its script. One femkit ships,
`femkit/data/translators/<name>/translator.toml`, also states the
`environment` it runs in, and its script runs on what that environment
declares it provides, which its imports are checked against. The person's
own, `translators/<t>/translator.toml` beside its `translate.py`
([`projects.md`](projects.md) §§ 2–3), states none: it is a part the
translate kind brings, and it runs in `postprocess`, with the packages its
project declares, as `observe.py` does — a part names no environment
([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 5; [ADR 0027](../decisions/0027-the-translation.md) decision 15)
— by the translator filler type's one environment rule (§ 2.1); and its
imports are checked as `observe.py`'s are ([`models.md`](models.md) § 5.2).

**Its script**, `translate.py`, holds one function, `translate(source)`,
its signature handed to the one static reader as `observe.py`'s functions'
is: it takes one argument, `source`, the one object femkit's runner hands
it — `source.files`, each standard form it `takes` by its role, a
`pathlib.Path` in its run, checked by its SHA-256 before the script runs —
and returns an xarray Dataset in the standard form it `gives`, in SI, which
the one check holds to that form's declaration in `artifacts.toml` before
the one store writes it; what does not match, an exception or a call past
the time limit fails its run, naming the translator and the case.

The `translate` kind is filled by translators chosen by their chain, as the
mesh kind is by its mesher. It states
`per = ["case", "engine", "translator"]`. So there is one translate stage
for each case, in the engine chosen, and for each output translator of the
chain that a part reading the study needs. It comes after the read, or
after the translator it takes from, and before the observe stage, in the
job that holds its read (§ 5). Prep writes it with every other stage
(§ 7). It is drawn in the graph and in Runs as every stage is.

An observables part names the standard forms it reads (`takes.forms`,
[`models.md`](models.md) § 5.2);
the chain of output translators from the form the read gives to each form
it takes is found by their types, at prep, before the solve runs: a form no
chain reaches is a warning of prep's at `takes.forms`, naming the engine,
`form-unreached`, which holds back that part's observe stages in that
engine alone, `held_back` (§ 6), as an error in the part does. Two chains
reaching one form from one form are refused: femkit's own when they load
([`definitions.md`](definitions.md) § 2.2), and the person's, with femkit's,
by `project check`, an error at the later translator's `gives`, since the
person's are parts of the project. A translate stage taking from another
translate stage runs after it in its job (§ 5). A part taking
`form/nodes` itself needs no translator: its observe stage takes it from
the read. Not built (plan § 4, T): the translate kind, the translators'
runner and the person's translators.

## 3. A study's workflow graph — `femkit/workflow/graph.py`

Derived from the opened project ([`projects.md`](projects.md) § 6), the
cases the study makes now ([`models.md`](models.md) § 5.3) — written by prep
or not, so a change shows at once (§ 6), and no engine's input written, a
solve's outputs its engine's definition's (§ 2.1), so every reader — `study
flow`, `result show`, a job's next steps, a save's impact — forms it as
prep does, and prep alone runs each input writer, once for each solve it
writes (§ 7); a case resting on a computed
definition taken from the kept values where they are in sync, and otherwise
not drawn — its stages have no identity yet — one finding, `not-kept`,
saying they wait for `study prep` ([`models.md`](models.md) § 3) — the engine
chosen to solve (§ 7) and its plan, the declared stage kinds, meshers,
converters and output translators, and one machine's record — the target's,
chosen as `job prepare` chooses it ([`jobs.md`](jobs.md) § 3, step 2: the
record `--target` names, or `local` when no other machine's record is there,
else refused `target-unchosen`), by the jobs domain's one function — since a
stage's identity is that machine's (§ 4); never stored. It is the
translation's view (§ 1), drawn only for an engine — `study prep
--engine`'s, or `study flow --engine`'s (§ 7); without one it holds no
stage. For each case, in its study's order, the chain of its stages, as
the engine's plan composes them:

- **one geometry node**, named by its identity. A case shares the node
  with another case whose geometry content is the same, as the cases of a
  mesh-size sweep do. Every engine's plan reads the same node;
- **a node for each block the engine's plan composes for the mesh**, in
  its order — Elmer's Gmsh meshing, then its ElmerGrid conversion; none
  where the plan merges its meshing into the solve — each keyed by the
  engine and shared, within it, the same way;
- **one solve node** in the engine chosen, keyed by it, after the block
  that makes its mesh. It runs its case's loop (§ 2.1);
- **one read node** for each solve, after it, its parser's read giving the
  first standard form (§ 2.4);
- **one translate node** for each output translator a part reading the
  study needs, after the read (§ 2.4; not built yet, plan § 4, T);
- **one observe node** for each observables part that reads the study, after
  the solve and the read or translate nodes it takes from, the engine's
  mesh report and its geometry's groups wired to it through the solve.

How many nodes of each kind a case has, and what each is one of, is the
kind's `per` (§ 2.1), read the same way for every kind, a kind keyed by
`engine` only where the engine's plan composes it, and a kind holding
`reader` or `translator` drawing one node for each such part or
translator. Every node is
drawn whether or not the stages before it have run: no stage's identity
holds another stage's run (§ 4), so a study's observe nodes are drawn,
`waiting` (§ 6), before its first mesh is made.

Each node is the page's `GraphNode` ([`web.md`](web.md) § 7.6): its address,
`stage:<study>/<kind>/<id>` ([`projects.md`](projects.md) § 5); its kind; its
typed ports; its state (§ 6), its block word and its actions; `made_from`,
the addresses of the parts it is made from — the component, the mesh recipe,
the study — and of the stages it takes from; its `type`; for a node of a
kind keyed by `engine`, `engine`, the engine whose stage it is, a geometry
node naming none, serving every engine; and its **facts**, what a person
reads of it, each under the label `stages.toml`'s `shown` gives it, their
one home — the environment it runs in and its calculation folder, and, in
`study flow`, whether a solve's newest run converged and the run its newest
run read of each stage it takes from ([`web.md`](web.md) § 7.6). Which
cases a stage serves is the boxes' membership, never a field of the node.
A stage of one case lies in that case's box. The study's geometries, of the
kind keyed by no engine (§ 2.1, `per`), lie in the study's own box, of kind
`shared`. That box's `serves` names every case box. Each geometry's tag is
`shown`'s `shared`, counting the cases whose meshes take from it
([`web.md`](web.md) § 7.6). So boxes of one kind never overlap. A wire
joins each input port to the output that feeds it. Each case is a box.

**A box's jobs, as prep writes them** (§ 5;
[ADR 0032](../decisions/0032-one-job-per-case.md) decisions 5–6). This is
not built yet (plan § 4, checklist item 14b). A case's box holds that
case's stages in the engine. The study's box holds its geometries. Prep
writes each box's stages into its one job, from the study as it stands.
The jobs are the boxes, and never a second grouping beside them.

**Where an axis enters** (the person, 2026-12-02: "those paramters that
differentiate the jobs, better be constrained to the input/output
declaration of the cards so it is not random parameters but something that
the framework knows exactly how to feed into the different steps"). An axis
varies an input a card declares ([`models.md`](models.md) § 5.1). Each
stage's identity holds what its kind is handed and nothing else (§ 4). So
an axis reaches the first card whose documents its values change, and
every card after it. The graph reads this from the documents alone, never
from a kind's name. In each case's job, the first card that each of its
axis values changes carries that value, by the address the axis varies.
Its solve's card carries the loop's axes and how many sets it runs (§ 9).

## 4. A stage's identity — `femkit/workflow/identity.py`

A stage's folder is `runs/<study>/<kind>/<id>/` ([`projects.md`](projects.md)
§ 2), its ID the SHA-256 of the canonical JSON of what it is made from
([`core.md`](core.md) § 4), which the folder keeps as `stage.json`. **One
rule for every kind** — no field of one kind's alone: a stage is made from

- its **kind**, and each stage it takes an input from, by the role of that
  input — `takes_from` — never a run of one;
- its **documents**: each document femkit writes for it by its kind, with
  its whole content. These are:
  - the geometry's `inputs` and `contract`;
  - a meshing block's `recipe`;
  - the conversion's `handed`;
  - where its converter cuts the engine's mesh for the solve's ranks
    (`partitions`), the rank count it is handed (`ranks`), so a
    partitioned mesh is made for the count prep states, never for one
    chosen at launch;
  - the solve's `names`;
  - the read's and the observe stage's documents.

  So what a stage is handed is what it is made from, read through the
  case's model ([`models.md`](models.md) § 5.3). Each document is built
  from what its kind is handed of its case, and from nothing else of the
  case. The solve's are built from what it is handed at every set of its
  loop. The read's and the
  observe stage's provenance name the case's point, never its ID
  ([`models.md`](models.md) § 3);
- its **filler**, where one fills it: its filler type, its name and the
  SHA-256 of its declaration — a mesher's, a converter's, an output
  translator's declaration and script, the engine's definition — and, for
  a kind the engine's plan composes, the plan, by the SHA-256 of its
  declaration ([`definitions.md`](definitions.md) § 4.8);
- the **files it brings**, each by its SHA-256 — the component's script and
  declared files, the observables part's `observables.toml` and
  `observe.py`;
- for a kind its filler type declares an engine fills, the **engine's
  extras**: everything its parser's write is handed that can change
  ([`models.md`](models.md) § 9.1). These are:
  - of its case, what the solve is handed, every value final, at every set
    of its loop. The case's ID is never among them, because a changed loop
    changes it ([ADR 0032](../decisions/0032-one-job-per-case.md)
    decision 1);
  - what the study states under the engine's name, `[solve.<engine>]`,
    never its resources;
  - the match it was written with, by each line's ability digest;
  - the units the engine's definition declares;
  - its writer digest: the SHA-256 of the engine's parser, of each module
    of its package it names as its own, of `engines/form.py` (the form's
    schema, its markers and the one speller) and of femkit's renderer. It
    never covers the input the writer writes, so the graph and a save's
    impact form it with no input written
    ([ADR 0027](../decisions/0027-the-translation.md) decision 4).

  What the study states under the engine's name, and the match, join these
  extras with T and M8 (plan § 4, T, M8);
- for a kind keyed by `engine` (§ 2.1), the **engine**, by its name, which
  `study prep --engine` chooses (§ 7). For an engine-filled kind, it is
  also the environment the engine resolves to for the resources its kind
  asks: its definition's, or its `-cuda` twin's where the study's
  `[solve]` resources ask GPUs ([`framework.md`](framework.md) § 5);
- the SHA-256 of each **program** its folder runs — the stage's program,
  `before` and check and the modules they run with, never the monitor that
  watches it — the **target's machine**, by its record's identity of the
  host, never the record's name, and the **install fingerprint** of the
  stage's environment as the target's record lists it
  ([`jobs.md`](jobs.md) § 9.1) — for an observe stage, femkit's
  `postprocess` set and the packages its own project declares, never
  another project's, so another project's package never makes it anew
  ([`envs.md`](envs.md) § 2).

`stage.json`'s **shape number is no part of what a stage is made from**: its
ID is the SHA-256 of `made_from` alone, so raising the record's shape — to
its fifth, whose `prepared` holds the engine's units no more — remakes no
stage whose content is the same. So each engine's meshes, solves, and what follows them, are
keyed by the engine and kept apart, and switching engines reuses what each
engine already made; a geometry stage holds nothing of an engine, serving
every engine's plan; a changed program or a rebuilt environment makes a
stage anew, a second machine its own, and two studies never share one
([`models.md`](models.md) § 5.3;
[ADR 0020](../decisions/0020-each-engine-its-own-stages.md), as
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 1 amends it, and [ADR 0027](../decisions/0027-the-translation.md)
decision 1 for the meshes). Each mesh's check records every group's
elements (`regions.json`, the engine's `report.json`), so a comparison of
two engines' solves says the mesh each read.

- **Forming an ID needs the fingerprint.** A record that does not list the
  stage's environment, or lists its fingerprint unknown, is refused where an
  ID is formed (§ 7) — unlike `job prepare`, which shows a missing
  environment as a warning ([`jobs.md`](jobs.md) § 3), an identity cannot be
  formed without it.
- **A stage folder whose `stage.json` is missing, does not read, or names
  another kind than its folder** is a warning, `unreadable`, naming the
  file, wherever stages are listed — `case list`, `study flow`, prep's
  plan — never a stage silently dropped.
- **`stage.json` holds what the stage is made from, and for a stage filled
  by an engine what it was prepared for, each once.** The canonical SHA-256
  of `made_from` is the stage's ID. For a solve, `made_from` holds the
  case's values the solve is handed, every set of its loop among them, its
  engine, the environment it resolves to, that environment's install
  fingerprint and its writer digest (above). `prepared` is the solve's
  record of its preparation, and holds none of those again
  ([`models.md`](models.md) § 9.4). `stage.json` is the one home of what a
  solve was made from and prepared for. The request and `prepared.json`
  carry only what the jobs domain needs, and are written from it
  ([`jobs.md`](jobs.md) §§ 2, 3;
  [ADR 0027](../decisions/0027-the-translation.md) decision 10). Its shape
  is `schema = 5` (`femkit/workflow/identity.py`), which holds
  `made_from` by the one rule above and, for a solve, `prepared`; one of
  another shape does not read, `unreadable`
  ([`models.md`](models.md) § 2).
- **Finding a stage.** `study prep` and the graph form each stage's ID for
  their machine and look for its folder. Every other reader, `case list`
  among them, finds a case's stages by their `stage.json`, whichever
  machine made them, and never by forming an ID from this machine's facts.
  A case's stages are those whose values of what they are fed are the
  case's. No stage names a case's ID, so each is joined to the next
  through what it takes from: its geometry, the meshing blocks taking from
  it, the solve taking from them, and the stages taking from that solve
  ([ADR 0032](../decisions/0032-one-job-per-case.md), consequences). This
  is not built yet (plan § 4, checklist item 14b).

## 5. Folder writing — `femkit/workflow/folder_writing.py`

**Folder writing** turns a stage node into its calculation folder, by its
kind's slots, each from its source (§ 2.1), and its context — a translator being an output translator
alone (§ 2.4). Every value it reads is listed here; nothing else reaches it.
The documents it writes are those the stage's identity holds, each built by
its kind's one builder beside the identity (`identity.built`), from this
context alone:

| kind | context read |
|---|---|
| geometry | the part's files it brings — the component's contract, its script and declared files — and the values of the definitions its contract declares, in the frame's unit, computed ones included, once built: the case records them, the one source ([`geometry.md`](geometry.md) § 2) |
| mesh | the geometry stage's outputs its mesher reads, the recipe resolved, the mesher's definition, the engine's plan |
| convert | it reads the outputs of the stage before it in the plan that its converter reads, shared, and the converter's declaration. It reads the groups it hands, as the `handed` document, which its check holds the report to ([`geometry.md`](geometry.md) § 8). Where its converter partitions, it reads the solve's rank count |
| solve | it reads the engine's mesh, shared and `placed`, and its report, from the block of the plan that makes them. Their run is read at launch, never at prep. It also reads what prep's plan holds for the case. The plan holds the `names` document, each group name the input uses, which the names check reads. It holds every file of the input as femkit rendered it from its engine's input writer's form. There is one input for each set of the case's loop where the engine's plan runs it `femkit`, and one holding every set where `engine` ([`models.md`](models.md) § 9.1). The plan also holds the form's command and the files it says the solve writes, and the record of what the solve was prepared for. Each field's data the case cites is copied into the folder as an input, as what the person brings is: the person's netCDF file from `data/`, or the study's kept values, `computed/<study>/definitions.nc`. So the file the input references lies in the run ([`models.md`](models.md) §§ 3, 9.1, 9.4). A field's data comes with T |
| translate | the output of the stage it takes from, shared; the output translator's declaration and script, copied, as what the person brings is ([`jobs.md`](jobs.md) § 2) (T) |
| observe | it reads the part's files it brings, `observables.toml` and `observe.py`. It takes a share of each standard form its part takes, read at launch in its stage's newest run, the read's or a translate stage's, which must be finished, or in the run `--from` names. Through that run, it takes a share of each file its solve's form says the solve writes, in the solve run it read. Through that solve run, it takes a share of the engine's mesh report it read and of the `groups.json` of the geometry its mesh was made from (§ 2.1, `through`). It reads what each function's `takes` lists: the case's values of its definitions, its groups by name, the study and its engine. Its program reads the groups' regions from the report it shares, and their dimensions as the `groups.json` it shares records them. It reads the solve run's folder from the run its launch recorded. It reads the case's loop, and each function is called at each of its sets ([`models.md`](models.md) §§ 5.2, 10.1). The translate stages' outputs come with T |
| every kind | the stage kind, the environment, the target's record, the job's resources (below) |

It writes, through the jobs domain's one writer of a calculation folder
(`jobs.folders.write`, [`jobs.md`](jobs.md) § 1.1), at the path the door
forms (`projects.door.stage_folder`, [`projects.md`](projects.md) § 6): the
request ([`jobs.md`](jobs.md) § 2) — the command and the check from the
kind's slots, the `programs` they name — each argument the registry of
programs holds, wherever it stands — `one_process` where the kind says
so, the inputs, the outputs, and a share for each input artifact, handed
by its role where the kind is `by_role` (§ 2.1), read at
launch where the stage before it made it, in its newest run, which must be
finished — the
input documents, and `stage.json`; then `job prepare` prepares it. The solve
stage's folder is written the same way, its input among its inputs, written
byte for byte as the plan holds it — the text the preview showed and the
check found every line of ([`models.md`](models.md) § 9.1): one
writer for every stage. No stage's folder holds anything of another stage's
run, so every stage is written by one prep, whether or not the stages it
takes from have run ([ADR 0027](../decisions/0027-the-translation.md)
decision 5).

**Jobs: one for each case, one for the study's geometries**
([ADR 0032](../decisions/0032-one-job-per-case.md) decisions 5–6; the
person, 2026-12-02: "one run diagram presents one job. several jobs can be
combined for one submission but that's pretty much their only relation").
A study's stages in one engine are put into its graph's boxes (§ 3):

- **A case's job** holds that case's stages in the engine after its
  geometry: its meshing blocks, its solve running its loop, and its read,
  translate and observe stages.
- **The study's geometry job** holds its geometries. Each geometry is made
  once, for every case and every engine whose geometry it is.

A kind keyed by no engine (`per`, § 2.1) rides the study's job, which is
named with no engine. So a prep for a second engine finds it made, and no
engine's job reads another engine's
([ADR 0020](../decisions/0020-each-engine-its-own-stages.md)). Cases differ
only in what their geometry or their mesh is handed (§ 2.1), so no two
cases share a stage after the geometry.

A job runs its stages one after another, each after the stages in it that
it takes from. It is a sequence ([`jobs.md`](jobs.md) § 1.2) of single
folders. The stages of one kind in it that take nothing from each other
are one batch, for example a case's several observe stages, or the study's
several geometries.

Every prep writes each job again whole from the study as it stands: its
request, its members and its header. It keeps each launch's record and
log, and launching the job again runs what has not finished
([`jobs.md`](jobs.md) § 1.2). A job that is queued or running is left as it
is, and prep names it. A job holding no stage the study still makes is
removed ([ADR 0032](../decisions/0032-one-job-per-case.md) decision 5).

A job reads what another job's stages made, where they made it: the
newest run of each, which must be finished, or the run `--from` names. It
records which run it read. Nothing else relates two jobs but a submission
that sends several at once ([`jobs.md`](jobs.md) § 1.2). The submission is
not built yet (plan § 4, J).

This is not built yet (plan § 4, checklist item 14b). What is built puts a
study's stages into three jobs by kind: its meshing, its solves and its
observing ([ADR 0027](../decisions/0027-the-translation.md) decision 6).

**A job goes whole the first time**, through `job launch` of the launch
folder prep names, as the earlier tool's group goes whole; a member is
launched alone only again, once it ran — finished or failed — as the
calculation folder's table has it ([`jobs.md`](jobs.md) § 5.5): one rule.

**Stages do not chain across jobs.** This is the earlier tool's rule, and
the person's choice. One prep writes every stage and places each in its
job (§ 7), whatever the stages it takes from have done. A stage takes the
files it builds on at its launch, from the newest run of each stage it
takes from, which must be finished, or through the run another of its
inputs read. An older run never stands in (the person's earlier rule). The
stage's run records which run it read ([`jobs.md`](jobs.md) § 2).

Within one job, a stage runs behind the stage of that job it takes from: a
solve behind its conversion, a read behind its solve, and an observe stage
behind the read or the translate stage it takes a form from. This is a
dependency of data that the person launched whole, and it is the person's
choice. A case's stages run on without the person looking between them.
The earlier tool chains nothing unless the person names a sequence
([ADR 0032](../decisions/0032-one-job-per-case.md), departures). A stage
whose input failed is left out inside the job and named, and the job goes
on past it, as a sequence leaves out a member whose input did not finish
([`jobs.md`](jobs.md) §§ 1.2, 4.2). Launching the job again continues it.

A stage taking from another job's stage, such as a case's mesh taking from
the study's geometry, waits for it. It reads `waiting` (§ 6) while that
stage's newest run has not finished, and its next steps are that stage's.
Once that run has finished, the stage's own state offers its job's launch,
which the person makes. A launch of a job none of whose first stages has
its inputs finished is refused, `shares-unfinished`
([`jobs.md`](jobs.md) §§ 1.2, 5). Its next step is the launch of the job
that makes those inputs. So the person launches the geometry job, then
each case's job, or several at once as one submission. Nothing runs
because another job finished. A launch folder stores no follow-on. What
follows a job is read from the states of the stages that take from it:
`study flow`, `case list`, prep's outcome and the page all read it there,
never from the launch folder.

**Every job ends with the next step**, as the earlier tool's `launch` and
`status` end with the task's. `job launch`, `job status` and a launch
folder that reads `done` end with its maker's next steps. These are the
next steps that `study prep STUDY --engine E`, the prep that last wrote the
job, would end with now (§ 7). They are read from the states of its
stages:

- the launch of each job of the study whose members now offer it;
- while a stage waits on one not finished, what that one allows;
- once the study's observe stages in the engine have finished,
  `result show --study STUDY --engine E`, the earlier tool's `summarize`.
  For a benchmark's jobs, in its template's demo, which
  `formulation verify` wrote, the step is `formulation record`, once every
  benchmark of the formulation has its observe stages in the engine
  finished ([`models.md`](models.md) § 6.3).

That closing step is named as data, `stages.toml`'s `closing` — its
operation by its registered name,
`result.show`, and its request's values — never an import of the results
domain's verb, which lies above the workflow's; `schema check` holds the
name to a registered operation and its request's fields, as a state
table's actions are held ([`definitions.md`](definitions.md) § 2.3). The
maker computes them by one function,
which its domain registers, in the one declared shape every maker's takes,
for the jobs domain at femkit's start ([`framework.md`](framework.md) § 5),
so the jobs domain names no maker and no launch folder stores an answer
([`jobs.md`](jobs.md) § 1.1). A benchmark's closing step comes with
`formulation verify` (plan § 4, T).

**Resources** (the person, 2026-11-25: one job is one batch, and every stage
inside it runs with what the job holds;
[ADR 0032](../decisions/0032-one-job-per-case.md) decision 9). Each stage
asks the study's table its kind names (`resources`, § 2.1):

- `[meshing.resources]` for its geometries, meshing and conversion stages;
- `[solve.resources]` for its solves and their reads
  ([`models.md`](models.md) § 5.1);
- `[observe.resources]` for its translate and observe stages.

Each table is stated, as every table is: nothing has resources by default
(the person's earlier rule: "explicit job config is the only way allowed";
[`framework.md`](framework.md) § 4). `[meshing]` and `[solve]` are
required, and a study without either does not load. Where an observables
part reads the study, a missing `[observe]` is an error of
`project check`. Such a study is the one study whose stages ask it. So no
prep reaches a stage whose table is not stated.

A table's wall is what one stage of its kinds needs for one set of its
case's loop. `[solve]`'s wall covers one set's solve and its read together.
A stage counts the wall once for each set it runs (§ 2.1). Each job states
its resources once, explicitly, in its launch folder's request. They are
derived from the tables its stages ask, by [`jobs.md`](jobs.md) § 1.2's one
rule, which is the earlier tool's rule for a sequence. Inside the job:

- **A stage of a kind that runs one process** (`one_process`) states the
  job's queue, wall and memory, one rank, its table's cores (its
  `ranks × threads`) as its threads, and no GPU. **A solve** states its
  table's own counts (its ranks, threads and GPUs) and the job's queue,
  wall and memory.
- **One queue.** Tables that one job's stages read and that name different
  queues cannot make the header a machine with a scheduler needs.
  `study prep` refuses that job where it writes the header,
  `queue-differs`, naming the tables (§ 7). A machine with no scheduler
  writes no header and reads no queue. This is not built yet (plan § 4,
  M4).
- **A job that stops at its wall** is continued by launching it again
  ([`jobs.md`](jobs.md) § 1.2). Its finished stages are kept, and the rest
  run anew.
- **A solve's rank count reaches the conversion that cuts its mesh**, where
  the converter's declaration says the engine reads a partitioned mesh, as
  Elmer's does on several ranks. The conversion cuts the engine's mesh for
  the study's `[solve.resources] ranks`, which its identity holds (§ 4). So
  a changed rank count makes the conversion and its solves anew
  ([`geometry.md`](geometry.md) § 8).

Each stage is its study's (§ 4), so two studies' jobs share nothing. No
stage has resources of its own beyond its table's. Its request states them
within what its job holds. When the study's tables change, `study prep`
states them again in each stage's request that it puts in a job
([`jobs.md`](jobs.md) § 1.1, `restate`), never in a stage a job holds or
runs. This makes the stage `stale`, and prep prepares it again. Prep also
states them again in a job not launched yet whose launch folder states
other resources than the study's tables now give. It states them in the
launch folder's request and in each member's, and then prepares the job
again. So a job launched runs with what the study states.

## 6. A stage's state — `femkit/data/states/stage.toml`

Declared as data ([`core.md`](core.md) § 7, `femkit/workflow/state.py`): a
stage's own states first, each with the rule that observes it, what `study
prep` does in it and its block word; past them, the stage is in its
calculation folder's state ([`jobs.md`](jobs.md) § 5.5) — the folder's own,
then its newest run's — with that table's actions and words, never declared
here again: `stage.toml` ends in `past = "calculation"` (core.md § 7). What
`study prep` does to a stage is the stage table's own `[tasks]` — `write`,
`prepare`, `restate` (its request's resources stated again, § 5), `place`
(puts it in a job), `use`, `leave`, `hold` (records why it is held back) —
each with its own sentence, which prep's plan and outcome say. The table's
`[does]` gives the tasks prep does in each of its own states and in each
state of its folder's, every one named. It gives none for a state where
prep refuses, and names that state. A task's guard, its `when` over the
stage's facts, says where it is done:

- `write` where the stage has no folder;
- `prepare` where its folder is not ready to launch;
- `restate` where its job's statement differs from the study's;
- `place` where it is not in the job this prep writes for it (§ 5);
- `leave` where that job holds it.

So a stage `in_launch` whose job is restated reads `leave, restate`. Each
restated stage is its own plan step, and the job's launch folders are the
job's. Code decides nothing the table does not say. No guard reads whether
a stage is held back, which is its state. A waiting stage's next steps are
those of the stage it waits on, as declared (`[next_from.waiting]`). A
held-back stage's next steps are its own row's actions in this table:
`study match STUDY --engine ENGINE` for a line the engine cannot take, and
`project check` for a part's error or a form unreached. The binding gives
their values, and the record says which finding holds it. Each name is
checked when the table loads.

**Held back is a stage fact computed at prep and recorded.** Whether a
stage is held back rests on the match and on what each solve's form says it
writes — the input writers run in prep's plan, and nowhere else — so prep
records it: `computed/<study>/held_back.json`
([`projects.md`](projects.md) § 2), each held-back stage by its ID with the
finding that holds it back — its code, its subject, its message and its
steps — written by each `study prep` for the stages it decided, its engine's
on its target's machine, every other entry kept. `study flow`, `case list`,
`case show` and the page read the record and run no input writer; a stage
whose identity is new since the record was written reads by its own facts
until the next prep. The `held_back` state and its record are not built yet
(plan § 4, T).

| state | when | `study prep` | next | its block shows |
|---|---|---|---|---|
| `held_back` | the study's held-back record names it, because a finding of prep's held it back. For a stage its kind's filler type declares an engine fills, the finding is a line of its case that its engine cannot take, `unsupported` with no customization covering it, `match-open` ([`models.md`](models.md) § 7). For a stage of a kind that brings a reading part, it is an error in the part it brings, `part-errors` ([`models.md`](models.md) § 5.2). It may also be a standard form its part takes that no chain of translators reaches (§ 2.4), `form-unreached`. And its folder is not in a job that is not launched yet. This is the one state of every held-back stage, whether or not it has a folder, and never `to_prep` | `hold`: records the finding that holds it back, a warning of prep's plan and outcome naming it (§ 7); it writes no folder for it, every other stage of the study written all the same, those that take from it among them | its own row's actions: `study match STUDY --engine ENGINE`; `project check` | *needs attention* |
| `waiting` | the newest run of a stage it takes from has not finished, and that stage is not placed before it in the job that holds it — whether or not its folder is written, and whatever job holds it | writes it where it has no folder, and prepares it as its folder's state allows. Prep places it in its job as § 5 forms the study's jobs, behind the stage it takes from where both are in that job, or leaves it to the one that does. Its input is taken when it is launched (§ 5) | what the stage it takes from allows (`[next_from.waiting]`) | *waiting* |
| `to_prep` | it has no folder for this machine | writes it, prepares it, and places it in a job — its case written by prep's cases step before it; a folder that is there is never written again, whichever case first needed it | `study prep` | *needs update* |
| — | otherwise | by its folder's state: a finished stage is used, never made again; one whose state allows `prepare` and not `launch` is prepared; one whose state then allows `launch` is placed in a job, a failed one for a new run in its own folder; one held, queued or running is left to its job, *goes in job <id>*; one unreadable is refused, naming the file | its folder's state's | its folder's state's |

A stage in a job not launched yet whose inputs are made, or placed before
it in that job, reads its folder's `in_launch` ([`jobs.md`](jobs.md)
§ 5.5), past its own states; one whose input a stage of another job — or of
another launch folder — has not finished reads `waiting` though its folder
is in a job, so a job's launch is offered by its members' states only once
what they take from has finished. `study prep` leaves either to the job that
holds it and never writes a second. A stage waiting on another reads so
whether or not its folder is written, as the earlier tool's stage "waits
for a run it builds on". Prep writes it all the same, since its input is
taken at its launch. So after the first `study prep STUDY --engine E`,
every stage of the study in `E` is written. Each case's first meshing
block reads `waiting` on its geometry, and its next steps are that
geometry's. Each stage behind it in its case's job reads `in_launch`. A
change to a part reads downstream at once: the graph is drawn from the
cases the study makes now (§ 3), so a changed recipe's new cases' stages,
with new identities (§ 4), read `to_prep`. The words are declared in
each table's `[shows]` ([`core.md`](core.md) § 7; [`web.md`](web.md) § 7.6;
[ADR 0019](../decisions/0019-section-order-block-states-axes-together.md)).

## 7. Commands — `femkit/workflow/operations.py`

Each is declared here, the lowest layer that reads stages
([`api.md`](api.md) § 6):

| command | does | changes |
|---|---|---|
| `study prep STUDY --engine NAME [--target NAME]` | prep: the study from its written parts to what its jobs run, for that machine — its definitions computed and every value validated, its cases, every stage and their jobs ([ADR 0022](../decisions/0022-one-prep-step.md)); with `--engine`, the engine that solves it, and every stage its plan composes — the geometry, its meshing and conversion, its solves, translate and observe stages — all written at once; `--engine` is required, prep being the structure's consolidation for an engine (§ 1); `--dry-run` is its preview | `cases/<study>/`, `computed/`, `runs/<study>/` |
| `study flow STUDY --engine NAME [--target NAME]` | the study's workflow graph for a machine, chosen as `job prepare` chooses it ([`jobs.md`](jobs.md) § 3). It shows each stage with its state, folder and actions (§§ 3, 6), and the run its newest run read of each stage it takes from. It shows the study's jobs as its boxes, each with its label, its state's word and its launch. Before prep, a job shows no launch (§§ 3, 5). The jobs as boxes are not built yet (plan § 4, checklist item 14b). Before prep, it shows what prep will make. It is drawn for the engine `--engine` names, with every stage its plan composes. `--engine` is required, as it is for prep | no file — but a job's word ([`jobs.md`](jobs.md) § 5.1) |
| `case list` | each study's cases, as [`models.md`](models.md) § 11.1 says, with each case's stages and their states, found by their `stage.json` (§ 4) — a held-back one by the study's record (§ 6) — and beside each, the run its newest run read of each stage it takes from, and, for a solve, whether its solver converged, a column of its own | no file — but a job's word |
| `case show CASE [--study STUDY]` | one case of a study in full, with every engine's stages of it apart. It shows each stage's kind, its engine where it has one, its state and its folder. For each of its runs, it shows the run each share was read in and whether `--from` named it, from its `shared.json` ([`jobs.md`](jobs.md) § 5.1). For a solve's run, it shows the run-status record: its outcome, whether it converged, its steps and its result norm ([`models.md`](models.md) § 9.1). It shows what the stage was prepared with, from its `stage.json` (§ 4): the environment and its fingerprint, and the programs. For a solve, it also shows its writer digest, the files of its input with their SHA-256, the match lines and customizations it was prepared with, and its fidelity, `not matched` until the match is built ([`models.md`](models.md) §§ 9.4, 10.1). All of it is in words, so the person never reads a record. It ends with what its stages' states allow, each step once. `CASE` is a case's ID or a unique prefix of it, found among every study's written cases. So `--study` is asked only where the prefix names cases of several studies. It is refused `UsageError` · `no-such-case` where it names none, and `UsageError` · `case-ambiguous` where it names several. The next steps are then `case show` with each case, by its longer prefix or with each study | no file — but a job's word |
| `project check` (the models domain's, § 1) | every rule [`models.md`](models.md) declares. It computes and validates the definitions, and writes nothing. `model_prep` in a state that does not allow its use is a finding, with that state's own steps ([`models.md`](models.md) § 3) | no file |
| `project save ADDRESS` | of the page alone ([`api.md`](api.md) § 2): a file written exactly as the person typed it, its plan the change's impact (§ 10; [`projects.md`](projects.md) § 7) | that one file |

Where the target's record cannot enter a stage's environment, `study flow`
still shows the stage, its outputs without the line that opens them, and a
warning carrying that refusal's code and next steps.

`--target` names the machine whose record a stage's identity is formed with —
one of femkit's own options ([`api.md`](api.md) § 4), never a value of the
calculation. `--engine` names the engine that solves the study — which party
solves, the person's decision, never a value of the calculation
([`api.md`](api.md) § 4;
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 1) — the one request field every command that names who solves
takes, `models.requests.engine` ([`models.md`](models.md) § 11.1;
[ADR 0027](../decisions/0027-the-translation.md) decision 14) — required
for `study prep` and `study flow`, as each declares with that field, a
command naming none refused `engine-unchosen` (below); a stage
keyed by its engine carries it in its actions, so a solve stage's next steps
never ask it again: its names are the catalogue's engines (`catalogue.engines`),
and one no engine environment declares is refused, `UsageError` ·
`no-such-engine`, with the one closest it may mean; one that cannot solve
the study is refused at its `mesh` (§ 2.2). Where it is asked of the
person — the fill of the part's and the stage's `study prep` actions, each
declared in their state tables ([`core.md`](core.md) § 7), and of the
refusal of a prep naming none — its choices are the engines that can solve
the study, by the one rule `solvers` ([`models.md`](models.md) § 5.1), as
a refusal's next steps are: the page offers no engine the command line
would refuse.

**`study prep`** is the one step between a written study and its launch, as
the person's earlier tool's `jobset prep` is
([ADR 0022](../decisions/0022-one-prep-step.md)). Its steps run in this
order, each deciding within what the ones before it fixed, every one in its
plan — a job folder's prepare planned from its request in memory
([`jobs.md`](jobs.md) § 3) — so every refusal comes before anything is
written:

| step | decides | writes, at apply |
|---|---|---|
| 1 · definitions | the project's definitions, computed in `model_prep`. Every value is resolved and validated at every point of the study's cases and every set of their loops. An axis's computed values come first ([`models.md`](models.md) §§ 3, 5.1) | `computed/<study>/definitions.nc` |
| 2 · cases | each case the study makes now, every value final ([`models.md`](models.md) § 5.3) | each case not written yet |
| 3 · machine | the target's record, chosen as `job prepare` chooses it: it loads, is not stale, states its activation, names a manager kind femkit has | — |
| 4 · stages | with `--engine` alone (§ 1): the study's stages of every kind the engine's plan composes, with the geometry and the observables' blocks every engine shares, in `stages.toml`'s order, as many as each kind's `per` makes, each in the state § 6 gives it, and what prep does in each — every one of them written whether or not the stages it takes from have run (§ 5); each solve's input rendered by femkit from its engine's input writer's form for its case, in this plan, every line found in it by the check before anything is written ([`models.md`](models.md) § 9.1); each standard form a part reading the study takes found reachable from what each solve's form says it writes (§ 2.4); the observe kind's, one for each observables part that reads the study — those of a part with an error held back, with the held-back stages (T); every held-back stage `held_back`, its finding a warning of the plan and the outcome (§ 6) | it writes each stage not written yet, and prepares it. It writes a solve's input as the plan holds it. It restates a stage's request where its job's resources changed (§ 5). It writes the held-back record, `computed/<study>/held_back.json` (§ 6) |
| 5 · jobs | the study's jobs in the engine (§ 5), one launch folder for each. They are not built yet (plan § 4, checklist item 14b). A case's job is named by its case's label and the engine: `size-0.05m-elmer/`, or, for a study with no axis that makes cases, `elmer/`. The study's geometry job is `geometry/`. A case's label is each axis that makes cases, in the study's order, joined by `-`. Each axis is written by the last name of its address, longer where two of the study's axes share it, with its value and its unit as the study writes it. For an axis whose `function` computes its values, the value is written in SI, with the SI unit of what it varies. A character a folder's name cannot hold is written `_`. An example is `size-0.05m`. The Runs job chooser and a loop's sets are named by this one function too (§ 9; [`jobs.md`](jobs.md) § 5.6). Each job is a sequence of its stages' folders, in the order each takes from those before it. The stages of one kind in it, which take nothing from each other, are one batch, in a launch folder of its own named by its job's and its kind: `size-0.05m-elmer-observe/`. Prep decides each job's header and walk, with its resources derived from the tables its stages ask (§ 5). On a machine with a scheduler, a job is refused where its tables name two queues (§ 5). This is not built yet (plan § 4, M4) | the launch folders, prepared. Each is written again whole, except for a job that is queued or running, which prep names. A launch folder holding no stage the study still makes is removed (§ 5). Each has its `maker.json`, which names `study prep STUDY --engine E`, the prep that last wrote it, as the action that writes it again. It names neither its project, which the maker reads from the launch folder's place, nor anything that follows it (§ 5; [`jobs.md`](jobs.md) § 1.1) |

**One prep writes every stage** (the person, 2026-11-28, by the earlier
tool's rule: no stage's input depends on another stage's run, so every
stage is prepared any time;
[ADR 0027](../decisions/0027-the-translation.md) decision 5). `study prep
STUDY --engine E` writes the cases and every stage of the study that `E`'s
plan composes: the geometries, `E`'s meshing and conversion stages, and its
solves, translate and observe stages. It writes their jobs, one for each
case and one for the study's geometries (§ 5). Its preview shows every
input, each solve's among them. The person then launches the geometry job.
Once it has run, each case's job offers its launch (§§ 5, 6). Each run
takes what it builds on at its launch, so prep need not run again between
the jobs. When prep runs again, it writes only what the study's parts now
make anew, and says the rest is there. Without `--engine`, no stage is
written: stage instances are the translation's, made for a chosen engine
(§ 1).

- **What needs no machine never waits for one.** Where step 3 cannot go on —
  no record of the target — prep writes steps 1 and 2 and its outcome names
  what the stages wait for, with the steps that settle it; so it does where
  the record lacks the install of an environment the study's stages run in,
  naming it. **`--engine` is required**: prep is the structure's
  consolidation for an engine, and with none named there is nothing to
  consolidate — the cases are listed by `case list` and the definitions'
  values by `project check`, neither needing prep (the person, 2026-11-28:
  "i don't see the point of having prep to run without an engine"). A prep
  naming none is refused, `engine-unchosen`, its next steps `study prep
  STUDY --engine E` for each engine that can solve the study.
  **With `--engine`**, before its first step, prep checks that the engine's
  plan realises the study's mesh at each geometry order of its cases
  (§ 2.2). Otherwise prep is refused, with the error at the study's `mesh`.
  Its outcome names the engine. It says, from the stages' states and
  nothing else, what each kind of its stages stands at, each by the stage
  table's word for its state, with the job that holds them: "1 geometry
  stage: needs update, in job geometry; 3 mesh stages: 3 waiting, each in
  its case's job". It never says that the study is prepared for the engine
  beside stages that wait
  ([ADR 0027](../decisions/0027-the-translation.md) decision 16). **A
  finding that holds a stage back is a warning, never a refusal.** A line
  the engine cannot take holds back only the solves it concerns. An error in
  an observables part holds back only its own observe stages. A form no
  chain reaches holds back only that part's observe stages in the engine.
  Every other stage is written, those that take from a held-back stage
  among them, waiting on it. Each held-back stage reads `held_back` (§ 6).
  Prep's plan and outcome carry one warning for each such line,
  `match-open`, whose subject is the line's address and which names the
  solves it holds back. They carry one for each part with an error,
  `part-errors`, and one for each form unreached, `form-unreached`. Prep
  exits 0 with its warnings shown, and its outcome's `ok()` is true
  ([`api.md`](api.md) § 4.3; [`models.md`](models.md) § 7). Only a refusal
  exits otherwise, and every refusal writes nothing. A step that needs a
  value only the person
  knows — how this machine enters an environment — is the command that asks
  for it in words (`config init`), never an example written as if it were
  theirs. Which refusals stop the machine step is told by kind and
  code together ([`core.md`](core.md) § 9), each code exported by the code
  that raises it: a `--target` naming no record is the person's slip, a
  `UsageError`, and writes nothing.
- **A stage whose input is not made yet** is written and placed all the
  same. Where both are in one job, it is placed behind its input, as a
  solve is behind its conversion. Where its input is another job's, as when
  a case's mesh takes the study's geometry, it is placed in its own job. It
  then reads `waiting` until that input's stage has finished (§ 6).
- **The definitions run once per plan**, cached by what they rest on
  ([`api.md`](api.md) § 3); `--dry-run` is the preview: the report its
  outcome would show — every value, every stage with what prep would do to
  it, used and left ones included, every folder it would write, every job's
  fit, and each solve's input with its provenance — carried by its plan
  ([`web.md`](web.md) § 7.7), the page's Preview the same. For a sweep, the
  preview shows one case's input whole. For each other case and each other
  set of a loop, it shows what differs from it, line by line, and
  `no difference` where nothing does, as for each size of a mesh sweep
  ([ADR 0027](../decisions/0027-the-translation.md) decision 16).
- Its plan names the project's subject and every folder's it writes or
  prepares, so the runner holds each; its outcome carries each prepare's
  warnings.
- **Its plan holds a step for each thing it writes**, and nothing else: a
  stage it uses or leaves is shown in its outcome's table, and a prep with
  nothing to write says so and asks nothing. What its stages wait for is one
  finding of its plan and outcome — its code, subject, message and the steps
  that settle it, its file and key formed through the door where it is about a
  part — shown in the preview as in the outcome. Its basis covers every text
  it would write — the study's kept values as they are compared, by their one
  digest, `definitions.kept_digest`, never their file's bytes, which hold when
  they were computed ([`models.md`](models.md) § 3) — so a file changed
  between its plan and its apply — a study's resources edited after its plan
  was shown — refuses the apply as stale ([`api.md`](api.md) § 3), as the
  earlier tool's plan identity does.
- **Its outcome** names first the machine it prepped for. Its next steps
  are the launch each of the study's jobs allows, read from that launch
  folder's state, by its full path, as the earlier tool's prep ends with
  the launch it makes possible. One function gives these next steps, and
  each of its jobs' next steps at that job's end too (§ 5). It never
  offers a launch the target cannot make. While submitting through a
  scheduler is not built
  (plan § 4, M4), a target with a scheduler is offered no launch, and its
  finding says so. The launch step says where and how it runs ("on this
  machine, in the background").
  For another machine's target, a step of an operation that acts on the
  machine it runs on — declared on its verb ([`api.md`](api.md) § 2.2):
  `job launch`, `env install`, `job probe`, `config init`, … — and the line
  that opens an output carries that machine (`Action.on`,
  [`web.md`](web.md) § 7.2): a line for that machine, its `path` fields from
  the project's folder, never an operation this machine runs; `study prep`,
  `study flow` and `job prepare` run here for any target, and stay operations.
  The machine a record describes is told by its identity of the host, never
  its name, in one function, `record.of_this_machine` — a record that does
  not load, or a machine with no record of its own, another machine's: on the cluster, its own record `cluster-a` is
  this machine's, as `local` is. A job whose first stages wait on another
  job's (§ 6) is offered no launch yet. Its next step is that job's. With no
  job left to launch and every observe stage of the study in the engine
  finished, the next step is `result show --study STUDY --engine ENGINE`.
  Otherwise it is `study flow STUDY --engine ENGINE`. Each heading, and
  where and how a launch runs, is
  `stages.toml`'s `next` and `closing` — never written in code; the next
  steps a study's or a case's stages allow, in `study flow` and `case show`,
  stand under the stage table's `heading`, and the parts' under the part
  table's ([`core.md`](core.md) § 7). The page's **Prepare** runs this one
  operation ([`web.md`](web.md) § 2.4).
- Built, the page's Prepare among it.

| refusal | kind · code | subject |
|---|---|---|
| a part the study uses has an error — a definition that does not compute or validate among them, at its key, its file and line said; the study's mesh with no input, `no-input` (§ 2.2) ([`models.md`](models.md) §§ 3, 5.3); the study read by an observables part and stating no `[observe]`, an error `project check` finds at the study ([`models.md`](models.md) § 5.1); an observables part reading the study is none of them, its error holding back only its own observe stages (below) | `Refused` · `has-findings` | the first; next: `project check` |
| the study's own file does not load — a table every study states, `[solve]` or `[meshing]`, left out among it, which `project check` finds at the file ([`models.md`](models.md) § 5.1) | `UsageError` · `unloadable` | the study; next: `project check` |
| `--engine` naming an engine no engine environment declares | `UsageError` · `no-such-engine` | the name given; next: prep with each engine that can solve the study |
| `--engine` naming an engine whose plan does not realise the study's mesh at a geometry order of its cases (§ 2.2) | `Refused` · `has-findings`, carrying the error `no-input` at the study's `mesh` | the study's `mesh`; next: prep with each engine that can take it |
| `model_prep` in a state that does not allow its use, for a project with a computed definition | `Refused` · `not-allowed` (or `Busy`, while a command holds it) | `model_prep`; next: that state's own steps ([`envs.md`](envs.md) § 3.3) — `env install model_prep` where it is absent |
| the cases cannot be made — the refusals of [`models.md`](models.md) § 5.3, passed through as they are, kind, code and subject — `study flow` too | theirs | theirs |
| prep or `study flow` naming no engine — prep is the consolidation for an engine, and there is nothing to consolidate without one | `UsageError` · `engine-unchosen` | the study; next: the same command with `--engine E`, for each engine that can solve the study |
| a line the engine cannot take, `unsupported` with no customization covering it (§ 6, `held_back`). With T it is not refused: the solves it concerns are held back, every other stage is written, and prep exits 0. Until then prep is refused ([`models.md`](models.md) § 7) | `match-open` (a warning of prep's plan and outcome, one per such line, T); until then `Refused` · `unsupported` | with T, the study's file, naming the line and each solve it holds back ([`models.md`](models.md) § 7); next: `study match STUDY --engine ENGINE`, a customization, or another engine. Until then every line in one refusal, the first its subject, with no next step |
| an observables part reading the study with an error — not refused: its observe stages held back, every other stage written, prep exiting 0 | `part-errors` (a warning of prep's plan and outcome, one per part) | the part, naming the observe stages it holds back; next: `project check` |
| a standard form a part reading the study takes that no chain of output translators reaches from what a solve's form says it writes (§ 2.4) — not refused: that part's observe stages in the engine held back, prep exiting 0 | `form-unreached` (a warning of prep's plan and outcome, at the part's `takes.forms`) | the part's `takes.forms`, naming the engine and the observe stages it holds back; next: `project check` |
| on a machine with a scheduler, a job whose stages' tables name different queues, which one header cannot hold (§ 5). This is not built yet (plan § 4, M4) | `Refused` · `queue-differs` | the study's tables, each with its queue |
| a stage `unreadable` (§ 6) | `Refused` · `unreadable` | the file; next: `job status` of its folder |
| a stage in another state where prep does nothing (`[does]` an empty list) | `Refused` · `not-allowed` | its folder; next: what its state allows |
| the refusals of `job prepare` ([`jobs.md`](jobs.md) § 3), planned in memory | theirs | theirs; next: this command with what they name |

The target's refusals — `target-unchosen`, `no-record` (`Unstated`, this
machine's record missing), `stale` ([`jobs.md`](jobs.md) § 3) — and
`no-fingerprint` (§ 4; next, on that machine: `env install <environment>`
where the record lists it not installed, then `job probe --write`) stop the
machine step: prep writes its definitions and cases, and says what the
stages wait for. `study flow` refuses the target's, since its graph is the
machine's, and `no-fingerprint`, its stages then having no identity. Where the steps are what writes this machine's record, they are
the record machine's own — `config init` first while a key the person
states is unset — the one source `doctor`'s row reads too
([`envs.md`](envs.md) § 6.1).

## 8. Results kept, and opened

Every stage's run keeps what it made, read-only once checked, never removed
or overwritten by femkit ([`jobs.md`](jobs.md) § 2). Each output is opened as
its artifact type says (§ 2.2): a view with an environment is a `shell`
action ([`web.md`](web.md) § 7.2) carrying that environment's entry lines —
the machine's preamble, then the activation, written by the one writer
([`envs.md`](envs.md) § 6.2; [`jobs.md`](jobs.md) § 4) — so the line runs
from the person's shell; a
view outside femkit names the file alone. `study flow` shows each stage's
outputs and their views; `case list` names each case's stages and states.

## 9. On the page

The Runs workspace draws one job of `study flow`'s graph at a time, with
the one graph element ([`web.md`](web.md) § 2.4;
[ADR 0032](../decisions/0032-one-job-per-case.md) decision 8). The job is
chosen in its header. The choices are the study's geometry job and each
case's job, named by its label (§ 7), each with its state. The drawing
shows the job's stages alone, each colored by its block word. A stage of
another job that it reads is drawn once, at the input it feeds, as where
that input comes from. Pressing it chooses that job. The first card that
each of its axis values changes (§ 3) shows that value. Its solve's card
shows the loop's axes and how many sets it runs. There is never a card for
each set. Two jobs are never in one drawing, and a case's chain is never
repeated. The ranks or threads a stage runs on are never drawn, since they
are its job's resources.

Selecting a stage shows its kind, its contract (its inputs and outputs and
their types, its program and check), its folder and files with their
views, its run's log and the monitor's readings. Its actions are its
state's next steps (§ 6). A stage's `made_from` is the one relation
between the views. Selecting a stage marks the parts it names. Selecting a
part marks the stages that name it, and chooses the first job holding one.
Opening a stage opens, as text, the parts it is made from in the page's
text editor
([ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md)).
The job chooser is not built yet (plan § 4, checklist item 14b).

## 10. A change's impact — `femkit/workflow/impact.py`

When the person saves a file in the page's text editor, femkit opens the
project as it would be with the new text, in memory — the door's
`open_project` with that one file's text in place of the file's
([`projects.md`](projects.md) § 6) — and compares it with the project as it
is, by these comparisons, each its owner's, each reading only what its owner
declares:

| comparison | owner | says |
|---|---|---|
| the file | the part's schema, through the door ([`projects.md`](projects.md) § 6) | whether it loads; where not, its file, key and reason |
| the project's findings | `project check` on both (§ 7; [`models.md`](models.md) § 11.2) | each finding new and each resolved, by its code, file and key — a broken promise among them: a group the contract no longer promises that a physics, a recipe, an observables part or an assignment names; a definition it declares that no longer exists |
| a built geometry's promise | each finished geometry stage's `groups.json` ([`geometry.md`](geometry.md) § 7) | a group the contract now promises that a built geometry does not hold |
| each study's cases | the cases rule `study prep` follows ([`models.md`](models.md) § 5.3) | the cases no longer made, and the new ones |
| each study's workflow | the graph on both (§ 3), for each machine and engine whose stages the study has | the stages whose identity changes — made anew, their finished runs no longer used; the stages made impossible — an input no stage writes (§ 2.2); the stages no longer needed |
| the jobs going | the jobs domain's addresses ([`jobs.md`](jobs.md) § 5.4) | a job still going that runs a stage the change makes anew: it runs on with what it was given, and its result serves no case of the changed study |

- **Explicit, never inferred.** Each comparison reads the declared inputs
  alone — a contract's `[inputs]`, `[groups]` and `[outputs]`, the parts' `ref`
  annotations, the stage kinds' typed ports, the plans' and their meshers' and converters' `reads`, the cases'
  identities — never a rule read from a name, a file's place or a
  convention. A comparison joins this table only with its owner's
  declaration.
- **Shown first, decided by the person.** `project save`'s plan shows every
  line, each a finding of its severity with its next step, marked on both
  diagrams ([`web.md`](web.md) § 2.4); the file is the person's, so a save is
  never refused for what its text says, and nothing it changes goes unsaid.
  A file changed since the page opened it is refused, `file-changed`
  ([`projects.md`](projects.md) § 7). Each line's code says its comparison:
  `resolved` and a finding's own code, `promise-not-held`,
  `cases-no-longer-made`, `cases-new`, `cases-not-made`, `cases-wait`,
  `made-anew` — an old stage paired with its new one by kind, environment
  and a case point they share — `made-impossible`, `no-longer-needed`,
  `not-compared` where no record of the study's machine is here, `job-going`
  with `job cancel` its next step, and `computed-again`; its subject is the
  part or stage address it is about, so both diagrams mark it.
- **Quick**: it runs no tool — no script, no mesher, no solver, no function
  of `definitions.py`, whose computed values it takes as they are kept and
  names those the change will compute again ([`models.md`](models.md) § 3) —
  and reads no run but the records the comparisons name.
- An edit made in the person's own editor has no "before" femkit saw: `project
  check` shows its findings and `study flow` each stage's state.

## 11. Where each piece lives

| piece | module | built |
|---|---|---|
| conceptual steps, stage kinds and each one's `resources`, filler types, artifacts | `femkit/data/stages.toml`, `femkit/data/artifacts.toml`; `femkit/definitions/stages.py` | yes, but the translate kind, the translator filler type and the artifacts NGSolve's plan joins (plan § 4, T). Each kind's `resources` is not built yet (plan § 4, checklist item 14b); with it go a kind's `job` and `batch`, and the `[jobs]` table |
| each engine's plan | `[plan]` in its environment definition ([`definitions.md`](definitions.md) § 4.8), read by one function, `definitions/meshers.py`'s `plan`, which the graph, identity, folder writing and the `plan` filler rule call | Elmer's; NGSolve's not yet (plan § 4, T, slice 2) |
| meshers and converters | `femkit/data/meshers/`, `femkit/data/converters/`; `femkit/definitions/meshers.py`; named by an engine's plan ([`geometry.md`](geometry.md) §§ 6, 8) | `gmsh`, `given` and `elmergrid`; `netgen` and `readgmsh` not yet (plan § 4, T, slice 2) |
| output translators | `femkit/data/translators/`, and the person's own (§ 2.4) | no (plan § 4, T) |
| the graph | `femkit/workflow/graph.py`: the stages, their boxes and the jobs prep forms from them. It also holds where each axis enters, and which axes make cases and which a loop | yes, but the translate nodes (plan § 4, T). The jobs, where each axis is fed, and the loop are not built yet (plan § 4, checklist item 14b) |
| identity | `femkit/workflow/identity.py`: what a stage is made from, its documents' builders, and what a stage of a kind states inside its job | yes |
| folder writing | `femkit/workflow/folder_writing.py`, through `jobs.folders.write` and `projects.door.stage_folder` | yes, but the translate kind and a field's data copied into a solve's folder (plan § 4, T) |
| state | `femkit/data/states/stage.toml`; `femkit/workflow/state.py` | yes, but `held_back` and its record (plan § 4, T) |
| commands | `femkit/workflow/operations.py`, `requests.py` — `study prep`, `study flow`, `case list`, `case show`, calling the models domain's cases and the jobs domain's prepare; `project check` and `project graph` are the models domain's, `project check`'s verb beside its request in projects; `study prep`'s next steps, the one function the jobs domain asks at a job's end (§ 5) | yes |
| a change's impact | `femkit/workflow/impact.py` (§ 10) | yes |
| the stage programs | femkit's own, beside the person's script, each an entry of `programs.toml` by its path, with its modules (§ 2.1): `femkit/engines/stages/` ([`framework.md`](framework.md) § 1) — the geometry's check, Gmsh's meshing, the mesh's check, the pass-through, a converter's check, the solve's names check, the generic check of declared outputs, the monitor; the observe program and the translators' runner, `femkit/engines/person/`, with the modules they share with the definitions' program; each engine's conversions and its parser, in its package | yes — `elmer/convert.py` and `elmer/parser.py` among them — but Netgen's meshing, `ngsolve/convert.py`, NGSolve's parser and the translators' runner (plan § 4, T) |
| geometry's | `femkit/geometry/steps.py`: `built` and `unheld`, what a built geometry holds, and `handed`, the groups a converter hands, by their dimension | yes |
