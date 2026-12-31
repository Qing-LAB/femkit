# Workflow contract — the design layer: phases, stages, routes, records and the graph

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the design layer's part of a case
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 1): what a study's stages are, for the engine chosen. This
contract owns:

- the line between the design layer and the run layer, from the design
  layer's side;
- the phases, and the stage kinds, each running one tool, declared as data;
- how each engine's route composes a case's stages, as the workflow reads
  it;
- the typed artifacts that flow between stages;
- the meshers and converters, as the route's tools for the mesh;
- the read and the output translators;
- a study's workflow graph, drawn without a machine;
- a stage's record and its ID;
- what holds a stage back;
- the commands that make or read a study's cases and stages: `study prep`,
  `study flow`, `case list`, `case show` and `project save`;
- a change's impact.

Other documents own these:

- what a project holds and where each path is:
  [`projects.md`](projects.md) § 2;
- how a stage runs — where each tool runs, its folder, its job, its runs
  and its state — the run layer: [`jobs.md`](jobs.md);
- the geometry script, its contract and the groups of a built geometry:
  [`geometry.md`](geometry.md);
- the mesh recipes, the mesh's check and how each engine's route realises
  the mesh: [`mesh.md`](mesh.md);
- an engine's route as a declaration: [`definitions.md`](definitions.md)
  § 4;
- the rules each part is checked by: [`models.md`](models.md);
- the map, which turns the person's files into one engine's input, and
  what the person's scripts read: [`translation.md`](translation.md);
- how the page draws the graph: [`web.md`](web.md) § 2.4;
- the validation card, its validations, where their stages sit and their
  notices: [`validation.md`](validation.md).

## The short version

| rule | § |
|---|---|
| femkit works at the level of structure, configuration, data and relations. Every stage's work is a tool's: the person's script, a mesher, a solver. femkit declares each tool's contract, checks it and wires it | 1 |
| **The chain, its two layers and the path of each setting are told once**, in [`framework.md`](framework.md) § 7. This contract owns the design layer's stretch of it: a study's stages for the engine chosen, their records and the graph | 1 |
| **Two layers, kept apart.** The design layer is what a case is: the person's files, the flowchart, the cases, and each case's stages for the engine chosen, each with its record. It names no environment, machine, job, script, process count or GPU. The run layer, [`jobs.md`](jobs.md), is how it runs, and changes nothing here. **Where a stage runs never changes the stage** | 1, 4 |
| The flowchart's four **phases**, geometry, mesh, solve and observables, are the same for every engine. A case's **stages** realise them for the engine chosen, by that engine's **route**. There is no fixed chain that every engine follows | 2 |
| A **stage** runs one **tool** in one folder. A tool is declared once: what it reads, what it writes, its program and its check. Where it runs is the run layer's one table. The stage kinds are geometry, mesh, convert, solve, read, translate and observe; validate is not built yet, a validation's stage beside the stage it looks at, which nothing takes from (plan § 4, H; [`validation.md`](validation.md) § 3) | 2.1 |
| What flows between stages is a typed **artifact**, opened as its type says. A wire joins an output to an input of the same type, so a mismatch is a finding before anything runs | 2.2 |
| A **mesher** and a **converter** are the route's tools for the mesh, each declared as a tool. A **pass-through** takes the mesh the person's script wrote | 2.3 |
| The **read** is the engine's parser's, and gives the first standard form, `form/nodes`, the same for every engine. An **output translator** turns one standard form into another, and is the one thing "translator" names. A translator of the project's declares the form it gives. A form no chain of translators reaches from `form/nodes` is an error in the person's files, never a stage held back. femkit converts nothing itself | 2.2, 2.4 |
| A study's **workflow graph** is derived for one engine, never stored, and drawn without a machine. Deriving it gives the stages, or why they cannot form. **An axis that changes what the geometry or the mesh is handed makes cases.** Every other axis is each case's **loop**, run inside its one solve | 2.1, 3 |
| A stage's **record** holds what it is made from, and nothing else: its kind, the stages it takes from, the documents it is handed, the parts of its tool's declaration it reads, and the files it brings. It holds no environment, machine, process count, thread or GPU, no sentence of femkit's, and no code path or schema version of femkit's. Its SHA-256 is the **stage ID**. A geometry serves every engine. The stage folders no current case uses, and the job folders that hold no stage the study still makes, are listed, and left to the person | 4 |
| How a stage runs — its folder, its job, where its tool runs, its runs and its state — is the run layer's ([`jobs.md`](jobs.md)) | 5 |
| A stage is **held back** where the engine prep was asked for cannot take it: that stage alone, the stages that take from it reading `blocked`. It is recorded at prep, and is never a refusal. A mistake in the person's own files is never held back: it refuses prep | 6 |
| **`study prep`** is the one step between a written study and its launches. It computes and validates the study's definitions, and makes its cases, every stage and their jobs. It plans all of it before anything is written. `--engine` chooses the engine that solves, `--machine` the machine it is prepared for. **`study flow`** shows the graph. The page's **Prepare** runs the same operation | 7 |
| A save in the page's text editor shows its **impact** first: what it breaks, which promise it breaks, what it makes impossible, and which stages it makes anew. A closed table of comparisons finds these, and each comparison is its owner's | 10 |

## 1. The design layer

The chain from the person's files and settings to their runs is told once,
in [`framework.md`](framework.md) § 7: its two layers, each step with its
function, its value and its owner, and the path each setting and key takes
to the run folder. This contract owns the design layer's stretch of it: a
study's stages for the engine chosen, their records, and the graph that
prep and every reader derive.

#### femkit wires the tools

femkit supports the design of a calculation: its structure, its
configuration files, its data and the relations between its parts. It also
runs the calculation. It does no part's work itself. Each stage's work is a
tool's:

- the person's Gmsh script builds the geometry;
- a mesher meshes it;
- an engine solves;
- the person's observables script reads the solution.

femkit declares each tool's contract, checks what goes in and what comes
out, and wires the stages. The run layer writes their folders, puts them in
jobs and runs them ([`jobs.md`](jobs.md)). A part of femkit that would do a
tool's work is raised with the person first, as its own question.

#### Two layers, kept apart

The design layer and the run layer are kept apart
([`../design.md`](../design.md);
[ADR 0027](../decisions/0027-the-translation.md);
[ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 1). What each layer holds, and the one rule between them, are
[`framework.md`](framework.md) § 7.1's. This contract holds the design
layer's side of the line:

- The **design layer** is what a case is. It is the person's files, and the
  flowchart drawn from them.
- The flowchart's four **phases** are the same for every engine: the
  geometry, then the mesh, then the solve, then the observables. A study's
  step of physics is never one of them ([`models.md`](models.md) § 4.2).
- Up to the cases, the design layer names no engine. The flowchart shows no
  engine on a study, no mesher on a mesh recipe, and no conversion,
  translation or stage.
- A study's **stages** are made only when it is prepared for an engine, by
  that engine's route (§ 2). Each has its **record**, what it is made from
  (§ 4). A command that makes or draws stages names its engine, and the
  engine is required (§ 7).

**Where a stage runs never changes the stage.** No run fact enters a
stage's record, so another machine, environment or process count makes no
stage anew (§ 4; [`framework.md`](framework.md) § 7.1).

A consolidation that spans several engines, one for each study, where
studies are coupled across engines, is not built yet (plan § 4, after M9).

#### Two drawings

The page draws two pictures, one graph document each
([`web.md`](web.md) § 7.6), by one element:

| drawing | what it is | derived by |
|---|---|---|
| the flowchart | the parts and their references: the structure, naming no engine | `models` ([`models.md`](models.md) § 11.2), `project graph` |
| the workflow graph | each job's stages, as the chosen engine's route composes them, with their typed wires, drawn without a machine | `femkit/workflow/graph.py`, `study flow --engine` (§ 3) |

The Runs workspace draws the workflow graph one job at a time, with the run
layer's facts laid over it: each stage's state, folder and runs, for the
machine chosen (§ 9; [`jobs.md`](jobs.md) § 5.5).

A stage names the parts it is made from. That one declared relation is how
the page relates the two drawings, in both directions (§ 9). It is the only
thing of the stages that a part's node is told.

## 2. Stages

A **stage** is one piece of a case's sequence that runs one **tool** in one
folder ([ADR 0027](../decisions/0027-the-translation.md) decision 1). It is
never a study's **step**, which is a step of physics
([`models.md`](models.md) § 4.2; [`../design.md`](../design.md)'s
glossary). A case's stages are these:

- its geometry;
- the stages the chosen engine's route composes for the mesh and the
  solve: a meshing, a conversion where the route has one, and the solve;
- after the solve, a read, and a translate for each output translator that
  a part reading the study needs (§ 2.4);
- an observe for each observables part that reads the study;
- where the study's validation card is on, a validate for each validation
  it chooses and each stage that validation looks at. No stage takes from
  it, and no route composes it ([`validation.md`](validation.md) § 3; not
  built yet, plan § 4, H).

#### An engine's route composes the stages

An engine's **route** is its stages from the geometry to the solve
([ADR 0027](../decisions/0027-the-translation.md)). There is no fixed chain
that every engine follows. `stages.toml` declares the phases, in their
order, and the stages that realise the geometry and the observables for
every engine:

- the geometry, by the `geometry` kind;
- the observables, by the `read` kind, the `translate` chain and the
  `observe` kind.

Each engine's route declares how it realises the mesh and the solve
([`definitions.md`](definitions.md) § 4):

- the stages that realise the mesh, for a mesh from the geometry and for a
  mesh the component's script writes. Each is a kind with its tool, a
  mesher or a converter, in order, and a stage of its own before the solve;
- the solve's kind, and how the solve runs its case's loop.

Each engine's routes, and what each of their stages keeps, are
[`mesh.md`](mesh.md) § 3's.

The workflow reads the chosen engine's route generically, at prep and
wherever a stage's record is formed: its graph (§ 3) and each stage's
record (§ 4) are derived from it. It never compares an engine's name.
Loading refuses a route that does not fit `stages.toml`
([`definitions.md`](definitions.md) § 2.2).

#### What is an engine's

What of a study is an engine's is [`models.md`](models.md) § 5.1's.
Nothing of an engine enters the geometry, which serves every engine's
route. An engine's meshes are its own, made in its form. When an engine is
chosen, femkit checks, before anything runs, that its route realises the
study's mesh (§ 2.2).

#### Where each tool runs

Where each tool runs, and the environment each keeps, are the run layer's
one table ([`jobs.md`](jobs.md) § 1.3;
[ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decisions 2–3).

#### The shipped rows

`stages.toml`, `artifacts.toml`, the meshers' and the converters' files,
and each engine's route hold the shipped rows, and are their authority.
The tables of §§ 2.1–2.3 summarize them. The format pages that render each
file's rows, to which these tables give way, are not built yet
([`definitions.md`](definitions.md) § 2.3; plan § 4, T).

### 2.1 Stage kinds — `femkit/data/stages.toml`

`stages.toml` holds the design layer's facts of the stages, and femkit's
own words on a card:

- `stage_record`: the name of the file in which each stage folder keeps
  the stage's record, `stage.json` (§ 4);
- `status`: the artifact type of the run-status record, `solve/status`
  (below);
- `phases`: the phases, in their order (below);
- `kinds`: each stage kind, under `[kinds.<kind>]` (below);
- `placeholders`: the closed list of what a stage's commands may name by a
  placeholder (*What a stage's commands may name*, below);
- `[shown]`: femkit's own words on a card (below).

Each field is declared once, as data (`femkit/definitions/stages.py`). A
sentence's placeholders are its field's, checked when the file loads
([`core.md`](core.md) § 2.1). Code reads each declaration. It never reads a
kind's, a tool's, an environment's, an engine's or a part's name
([ADR 0027](../decisions/0027-the-translation.md) decisions 6–7).

**The run-status record's type.** Every solve's check, its engine's
parser's status, writes the run-status record among the solve's outputs.
Its type is declared in `status` once, for every engine
([`translation.md`](translation.md) § 13.4).

**femkit's own words on a card**, `[shown]`, are their one home. They are:

- the label of each fact a card shows, a stage's or a part's;
- the loop's words;
- what a geometry says of the cases that share it;
- the validation card's *on* and *off* (not built yet, plan § 4, H).

The domain that builds a card reads them here, as a state's words are read
from its table, and both surfaces print them as given
([`web.md`](web.md) § 7.6). They lie here, with the stage kinds, since
every domain that builds a card lies below the page's declaration.

**What is not a fact of the design layer** lies in the run layer's files
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 1):

- the study's table a kind's stages ask their resources of, and whether a
  kind's stage runs one process, lie in the one table of where each tool
  runs, `femkit/data/jobs/tools.toml` ([`jobs.md`](jobs.md) § 1.3);
- the line a job ends with and `study prep`'s next steps, `[next]` and
  `[closing]`, are the run layer's catalogue's,
  `femkit/data/jobs/files.toml` ([`jobs.md`](jobs.md) § 1.2).

#### The phases

Each phase states, by one of two fields, how it is realised:

- `kinds`: the stage kinds that realise it for every engine, in order. The
  geometry's kind is `geometry`. The observables' kinds are `read`,
  `translate` and `observe`.
- `route = true`: the phase is left to the chosen engine's route. The route
  then names the stages that realise it, as it does for the mesh, or the
  kind that does, as it does for the solve
  ([`definitions.md`](definitions.md) § 4).

The kinds a route composes are those no phase realises and whose `per`
holds no `validation`. The validate kind's `per` holds it: the kind
realises no phase, no route composes it, and the study's validation card
places its stages (`per`, below; not built yet, plan § 4, H).

#### A stage's tool

A stage runs one tool. What a tool is, and what its one declaration says,
are [`definitions.md`](definitions.md) § 1's. That declaration says four
things:

- what it reads;
- what it writes;
- its program;
- its check.

Where it runs is not among them ([`jobs.md`](jobs.md) § 1.3). Each kind
states how its stage's tool is found, in one of four ways:

- **The route names it**, for a mesh or a convert stage: its mesher or its
  converter (§ 2.3). The route chooses it from the geometry, or from a mesh
  the component's script writes, as its contract declares one
  ([`geometry.md`](geometry.md) § 3; [`mesh.md`](mesh.md) § 3).
- **The engine chosen is it**, for a solve and a read, by `--engine`
  (§ 7). Its declaration is the engine's `engine.toml`, with its map, its
  route and the parser it names ([`translation.md`](translation.md)
  §§ 6.4, 13).
- **The kind is its own tool**, for the geometry, the translate and the
  observe kinds. Each runs a script of the person's, by a program of
  femkit's:
  - the geometry, the component's script, under femkit's check;
  - a translate stage, the translator it brings, by femkit's translators'
    runner. The chain of types picks the translator, from `form/nodes`,
    which every engine's read gives, to each standard form that a part
    reading the study takes (§ 2.4, `translators.needed`);
  - an observe stage, its part's `observe.py`, by femkit's observe
    program.
- **The study's card names it**, for a validate stage: the validation the
  study's validation card chooses, and among that validation's tools the
  one each of whose roles finds its file, by the source "the stage it looks
  at" (below). The tool is named by the validation's name and its own
  ([`definitions.md`](definitions.md) § 1;
  [`validation.md`](validation.md) § 2; not built yet, plan § 4, H).

**An engine gives programs** that its stages' commands name by a
placeholder:

- `{parser}`, its parser;
- `{solve}`, its solve entry, which runs femkit's main loop, where its
  input is a program.

One its declaration leaves out is given by none. So the solve's check,
which the kind states, runs the parser's `status`, and the read's program
runs its `read`. For an engine whose input is a program, they are the
status and the read of femkit's program package, which its parser names
as its own ([`translation.md`](translation.md) § 12.5). The solve's program
is its form's command. For an engine whose input is a program, that
command names its solve entry as `{solve}`. Elmer's runs `ElmerSolver`,
and names no program of femkit's.

**A stage carries only the programs its own commands name**, each with the
modules its chain reaches: a read carries the parser, and never the main
loop. An engine names its solve entry in its declaration, `[parser] solve`,
an entry of femkit's table of its programs. Loading refuses a parser or a
solve entry the table does not hold, at its key
([`translation.md`](translation.md) § 11; [`jobs.md`](jobs.md) § 1.1).

An engine's declaration says nothing of how its environments are
installed, nor where its tools run, and no stage is made from that
([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).

#### What a kind states

Beside how its tool is found, a kind states:

- `documents`: the documents femkit writes for it, each by its name and its
  file's name. Each is built by its kind's one builder from what the stage
  is handed (§ 4).
- Its **roles**, `inputs`, `outputs` and `asked`. Each is a table from a
  role to an artifact type (§ 2.2).
  - A role is the name its program and its check call the file by.
  - `asked` holds the outputs it gives only when asked: the geometry's mesh,
    where the contract declares one.
  - Where the kind is not its own tool, its roles are its tool's `reads`
    and `writes`, or, for the solve, its form's (*Where each input comes
    from*, below).
- `program` and `check`: its tool's, or the kind's own. Each is a femkit
  program, by its path in femkit's table of its programs
  ([`jobs.md`](jobs.md) § 1.1), or a command, with its arguments. Every
  kind's `check` is a program. It writes the run's verdict and outputs,
  `{checked}` and `{outputs}`.
- `before`, where a kind has one: a femkit program run in the run before
  its program. It must pass for the program to run. The solve's groups
  check is one (*Each kind*, below).
- `per`: how many stages the kind makes for a study, and what each is one
  of. Its values are a closed list:
  - `case`: one for each case the study makes, shared by the cases whose
    content for it is the same (§ 4);
  - `engine`: the stages are keyed by the engine chosen to solve, and one
    engine's stages are kept apart from another's. Whether the kind is
    made at all is another fact, the phase's. A kind that its phase
    realises for every engine, translate or observe, is made in every
    engine, and keyed by it all the same. A kind that its phase leaves to
    the route, mesh or convert, is made only where the chosen engine's
    route composes it;
  - `reader`: one for each part of the kind it `brings` whose reading
    relation, as the layout declares it, names the study
    ([`projects.md`](projects.md) § 4). An observables part reads the
    studies its `studies` names;
  - `translator`: one for each output translator that the chain holds, from
    `form/nodes` to a form that a part reading the study takes (§ 2.4);
  - `validation`: one for each validation the study's validation card
    chooses, and each stage of the kind it looks at, along the route it
    looks along, where one of its tools finds a file for each of its roles
    there ([`validation.md`](validation.md) §§ 2, 3; not built yet, plan
    § 4, H).

  The graph reads `per`, never a kind's name (§ 3).
- `brings`: the part whose fixed files a stage of the kind gets in its
  folder, as the layout declares that part kind's files
  ([`projects.md`](projects.md) § 4). It is one of these, or none:
  - `component`: its script and the files its contract declares. The script
    is the program it runs;
  - `observables`: the part's `observables.toml` and `observe.py`, which
    femkit's program runs, and the standard forms its observables take
    (`takes.forms`), which join its inputs;
  - `translator`: an output translator of the project's own, its
    `translator.toml` and `translate.py`, which femkit's runner runs, where
    the kind's tool is such a part (§ 2.4).
- `section`: the section of the project layout a stage of the kind is made
  from, whose colour and shape its card wears. Its node gives it, so the
  page holds no table of stage kinds ([`web.md`](web.md) § 7.6).
- `by_role`, where its program is handed each file it takes by its role,
  `ROLE={share:NAME}`, after its arguments. The read, translate and observe
  kinds are so, since the files each takes are as many as its solve writes
  or its part takes. This is the one statement of it, never read from an
  input's source.

#### Where each input comes from

Each input's source is one of a closed list:

- its **tool's** `reads`, from the stage before it on the route, or from
  the geometry;
- the **route**: the last stage of the engine's route for the case's mesh,
  by the role's name. Every route has a last stage (§ 2;
  [`definitions.md`](definitions.md) § 4).
  - The role is taken where that stage writes or gives a file of the role,
    from what its tool writes, or gives on through its run (§ 2.3). It is
    not taken otherwise.
  - It gives the solve's `mesh`, such as Elmer's folder `mesh/elmer` from
    the conversion, and its `report`.
  - A role it gives on is taken from the run that stage's run took it
    from: NGSolve's `mesh` on its route from a component's own mesh, the
    pass-through's MSH 2.2, which `readgmsh` read; and NGSolve's `shapes`
    from Netgen, the geometry's BREP, from the geometry's run.
- the **form**: its engine's form, for its case
  ([`translation.md`](translation.md) § 7.4).
  - It gives the solve's command, which its engine's `write` returns, at
    prep alone.
  - It gives the files the solve writes: each artifact type the engine's
    map declares that a solve of its formulation writes, which the form's
    `writes` names. The solve writes each of them and no other, and
    femkit's check holds it so. The run-status record its check writes
    comes with them (`status`, above). So the graph wires a solve's
    outputs with no input written (§ 4).
  - Each output's role is named by one rule from its artifact type: the
    type's name after its `/`, with each `-` or `.` made an `_`.
    `solve/elmer-vtu` gives `elmer_vtu`, and `solve/status` gives `status`.
- the **solve** it takes from, for a kind after the solve. It gives the
  files that solve gives, such as an observe stage's `outputs`;
- the part it **brings**, by what that part declares. An observe stage's
  standard forms are those its part declares it takes: `forms`, each of its
  observables' `takes.forms` once;
- the **stage it looks at**, for a validate stage: each role its tool
  reads, from that stage where it writes or gives a file of the role's
  type. A role of a type it does not write takes from the run of the stage
  that writes that type, found back along the stages' `takes_from` from the
  stage it looks at, as a role that takes from another's run is found
  (below): the geometry's groups from the geometry run whose shapes the
  mesh was made from. So a validate stage takes from the stage it looks
  at, and runs once that stage has finished (not built yet, plan § 4, H).

**Its shape.** Each input role is `one` file, or `many`. `many` is every
file of its type that its source gives, such as an engine's mesh folder's
files, or the files a solve's form says it writes. A role is `many` where
its artifact type is a folder, which `artifacts.toml` declares by a flag,
`folder = true` (§ 2.2), or where its source gives several files of the
type.

**The run it takes from.** A role **takes from** the run another input's
run read, where its file must come from there. Its `takes_from` names that
input:

- a conversion's and a solve's `groups` take from their `mesh`'s run, so
  from the geometry run their mesh was made from;
- a read's `report` takes from its `outputs`' run, so from the run of the
  route's last stage that its solve's run read: the conversion's, or
  Netgen's meshing's;
- an observe stage's `outputs` and `report` take from the runs its
  standard forms were read from. So it reads the files of the very solve
  run its forms were read from, and the report of the mesh that run read
  (§ 2.2; [`jobs.md`](jobs.md) § 2). A part that takes no form reads its
  solve's newest finished run.

A role's shape and the runs it takes from are derived, never stated. They
follow the chain its named input's stage took from, back to the stage that
writes the role's type, found from the stages' `takes_from`.

Loading refuses these:

- a role whose source is stated nowhere;
- a tool source on a kind that is its own tool, or whose tool is the
  engine;
- a route source on a kind that no phase leaves to an engine's route;
- a form source on a kind whose tool is not the engine;
- a solve source on a kind that no solve comes before (not built yet, plan
  § 4, T);
- a brings source on a kind that brings no part;
- a source of the stage it looks at on a kind whose stages look at none
  (not built yet, plan § 4, H).

#### Each kind

| field | geometry | mesh | convert | solve | read | translate | observe |
|---|---|---|---|---|---|---|---|
| realises | the geometry, for every engine | the mesh, where the engine's route composes it | the mesh, where the engine's route composes it | the solve, as the kind the route's solve names | the observables, for every engine | the observables, for every engine | the observables, for every engine |
| tool | the kind's own: the component's script, under femkit's check | a mesher, named by the route | a converter, named by the route | the engine chosen | the engine chosen: its parser's read | the kind's own: the translator it brings, run by femkit's translators' runner | the kind's own: its part's `observe.py`, run by femkit's observe program |
| `per` | case | case, engine | case, engine | case, engine | case, engine | case, engine, translator | case, engine, reader |
| `inputs` | none from a stage | its mesher's `reads`, from the geometry | its converter's `reads`, and the geometry's `groups` | the route's `mesh`, `report` and `shapes`, and the geometry's `groups` | its solve's `outputs`, and the mesh's `report` | the standard forms its translator `takes` | its solve's `outputs`, the standard forms its part takes, and the mesh's `report` |
| `outputs` | `geometry/xao`, `geometry/groups` and `geometry/brep`, and `mesh/msh-2.2` when asked | its mesher's `writes` | its converter's `writes`, and what it `gives` on | the files its form says it writes, and the run-status record | `form/nodes` | the standard form its translator `gives` | `observe/values` |
| `brings` | `component` | — | — | — | — | `translator` | `observables` |
| `program` | femkit's program for a geometry script, `programs/runners/drawing.py` | its mesher's | its converter's | the command its form returns | its engine's parser, `{parser} read` | femkit's translators' runner, `programs/runners/translating.py` | femkit's observe program, `programs/runners/observing.py` |
| `before` | — | — | — | the groups check, `programs/stages/check_groups.py` | — | — | — |
| `check` | the check of the component's contract, `programs/stages/check_geometry.py` | its mesher's, `programs/stages/check_mesh.py` | its converter's, `programs/stages/check_report.py` | its engine's parser, `{parser} status` | `programs/stages/check_outputs.py` | `programs/stages/check_outputs.py` | `programs/stages/check_outputs.py` |

**The geometry.** It takes no stage's output. It takes the values its
script reads, as the static reader finds them, and the component's
declared files ([`geometry.md`](geometry.md) §§ 2–3). Its outputs are the
same for every engine. It also gives `mesh/msh-2.2` when the component's
contract declares a mesh.

- Its program is the component's script, run by femkit's program for a
  geometry script,
  `{python} {zip} programs/runners/drawing.py {part_script} {defs} {output} {mesh?}`.
  That program binds `project.definitions` to the stage's values document,
  and runs the script with `{output} {mesh?}`
  ([`geometry.md`](geometry.md) § 2).
- Its check, `programs/stages/check_geometry.py`, is the check of the
  component's contract ([`geometry.md`](geometry.md) § 3). It writes what
  the geometry holds into `groups.json` ([`geometry.md`](geometry.md) § 5),
  and `geometry.brep` with Gmsh.

**The mesh.** Its inputs are what its mesher `reads` (§ 2.3), from the
geometry. Its outputs are its mesher's `writes`: `mesh/report` is among
them where it makes the engine's mesh. Its program is its mesher's
`program` and `arguments`. Its check is its mesher's, the one check of a
mesh, `programs/stages/check_mesh.py`, which holds the region map, and the
report where its mesher writes one, to the promised groups
([`mesh.md`](mesh.md) § 2).

**The conversion.**

- Its inputs are what its converter `reads`, the mesh, from the stage
  before it on the route. Its kind's own `groups`, the `geometry/groups`,
  is taken from the run its mesh was made from, for which groups share a
  piece.
- It is handed the groups it keeps, with its converter's `keeps_shared`,
  in its `handed` document (§ 4).
- Its outputs are its converter's `writes`, the engine's mesh where it
  makes one and `mesh/report`, and what it `gives` on through its run, as
  `readgmsh` gives the mesh it read.
- Its program is its converter's `program` and `arguments`
  ([`mesh.md`](mesh.md) § 3).
- Its check is its converter's, `programs/stages/check_report.py`. It holds
  the report its program wrote to the groups it keeps, and the groups that
  share a piece to its converter's `keeps_shared`
  ([`mesh.md`](mesh.md) § 3.1; [`geometry.md`](geometry.md) § 5.1).

**The solve.**

- Its inputs are the route's, each by its role from the route's last stage
  (*Where each input comes from*, above):
  - `mesh`, the engine's mesh, of shape `many` for Elmer's folder;
  - `report`, the `mesh/report`, which NGSolve's library reads;
  - `shapes`, the `geometry/brep`, where the route's last stage gives it, as
    Netgen does, taken from the run its `mesh` was made from.
- Its kind's own `groups`, the `geometry/groups`, is taken from the run its
  `mesh` was made from, for each group's pieces and each body's faces,
  which the groups check reads.
- Its outputs are the artifact types its engine's map declares that a solve
  of its formulation writes, which the form names
  ([`models.md`](models.md) § 6.1). It also gives the run-status record its
  check writes.
- Its program is the command its form returns
  ([`translation.md`](translation.md) § 7.4).
- Its `before` is femkit's groups check, `programs/stages/check_groups.py`,
  the one check of what a solve states on its groups. What it is handed,
  and what it stops, each by its code, are
  [`geometry.md`](geometry.md) § 5.1's. It stops the run before the engine
  starts, because the engine would answer another problem than the one
  written. It writes its verdict, `before.json` ([`jobs.md`](jobs.md)
  § 5.1).
- Its check is its engine's parser's **status**. It runs after the
  command, however the command ended. It writes the run-status record,
  `status.json`, among the solve's outputs, from the run's log and exit
  code, the files its form says it writes, and the effective parameters
  ([`translation.md`](translation.md) §§ 13.4, 14.1).

**The read.** Its inputs are its solve's `outputs`, the files its solve's
form says it writes, the run-status record among them. Its kind's own
`report`, the `mesh/report`, is taken from the run its `outputs` were taken
from, for each group's regions as the read needs them. It gives the first
standard form, `form/nodes`. Its program names the program its tool gives,
`{parser}`: its engine's parser, `read` (§ 2.4).

**A translate stage.** Its inputs are the standard forms its translator
`takes`, and its output the standard form it `gives`, each from the part it
brings. Its program is femkit's runner of the translator's script,
`programs/runners/translating.py` (§ 2.4).

**An observe stage.**

- It takes each role from its own source:
  - from its solve, `outputs`: the files its solve's form says it writes,
    each by its type, of shape `many`;
  - from the part, through `brings`: each standard form its `takes.forms`
    names, from the read or a translate stage (§ 2.4);
  - from the kind, `report`: the `mesh/report`, for each group's regions
    under `defs.engine.groups` ([`translation.md`](translation.md) § 9).

  `outputs` and `report` each take from the runs its `forms` were taken
  from.
- Its output is `observe/values`, the case's observables
  ([`models.md`](models.md) § 10.1).
- Its program is femkit's observe program,
  `{python} {zip} programs/runners/observing.py {part_script} {observe} {attributes} {defs} {values} {returned} {shared}`,
  then each file the run takes, by its role ([`models.md`](models.md)
  § 10.1).
- The observe kind's `brings = "observables"` is the one home of what runs
  every observables part's `observe.py`: femkit's observe program. Where it
  runs is the run layer's table. `project check` is handed, from that
  table, what the script may import, by the registry
  ([`models.md`](models.md) § 5.2; [`jobs.md`](jobs.md) § 1.3;
  [`framework.md`](framework.md) § 7.1).

**The generic check of declared outputs.** The read, translate and observe
kinds' check is one program, `programs/stages/check_outputs.py`. It reads
its run's `returned` document: the read's, the translators' runner's, or
the observe program's. That document holds what each function returned,
held or refused, with why, by the one check of a typed value
([`models.md`](models.md) § 3.2) or of a standard form (§ 2.2). The check
passes a run when all of these hold:

- its command exited 0;
- its program's `returned` document holds no refusal;
- the run left every output its request lists.

It writes `checked.json` and, when the run passed, `outputs.json`.
Otherwise it fails with the program's reason.

#### A case's loop in its stages

Which axes make cases, and which make each case's **loop**, is
[`models.md`](models.md) § 5.1's one rule
([ADR 0032](../decisions/0032-one-job-per-case.md) decisions 1–2).

The solve runs its case's loop, one **set** after another, as the engine's
route says ([`definitions.md`](definitions.md) § 4, `[route.solve] loop`;
[`jobs.md`](jobs.md) § 5.6). Its read and translate stages read each set's
output, and an observe stage computes each observable at each set. A case
with no loop is one set ([`translation.md`](translation.md) § 7.2).

#### The validate kind

The validate kind, a validation's stage, is not built yet (plan § 4, H;
[`validation.md`](validation.md)). It realises no phase. So deriving a
case's stages places each of its stages by the stage it looks at: right
after the last stage of the phase that holds that stage, and before every
stage of the next phase.

- A validation of the mesh comes after the mesh and its conversion, and
  before the solve, the read, the translate and the observe stages. A
  case's job runs it there.
- It is declared last in `stages.toml`, after every kind it may look at,
  which the load check of the kinds' order holds. A validation looks at a
  kind declared before `validate`, and loading refuses one that looks at
  another.

Its fields:

- `tool`: `validations`, the type of shipped definition whose declarations
  hold its tools. The study's card names the validation (*A stage's tool*,
  above);
- `per`: `case`, `engine` and `validation`;
- `inputs`: from the stage it looks at (*Where each input comes from*,
  above);
- `outputs`, `program` and `check`: its tool's. Every validation's tool
  writes its notices, of the type `validation/notices`. Its check is the
  generic check of declared outputs, `programs/stages/check_outputs.py`,
  reading its program's `returned`, as the read's and the observe's do;
- `documents`: `validated`, what it compares (§ 4);
- `section`: `Study`, the part whose card the validation card is.

No stage takes from it. In a case's job in Elmer whose study's card
chooses `mesh-sizes`, and where a part reading the study needs a
translator, the stages run in this order. An arrow is what a stage takes
from. The other inputs of the convert, the solve, the read and the observe
are left out:

```mermaid
flowchart LR
    subgraph GJ["the geometry job"]
        G["geometry"]
    end
    subgraph CJ["a case's job in Elmer, in the order it runs"]
        M["1 · mesh, Gmsh"]
        C["2 · convert, ElmerGrid"]
        V["3 · validate, mesh-sizes"]
        S["4 · solve"]
        R["5 · read"]
        T["6 · translate"]
        O["7 · observe"]
    end
    G --> M --> C --> S --> R --> T --> O
    M -->|"its mesh, as Gmsh wrote it"| V
    G -.->|"its groups, from the run<br/>the mesh was made from"| V
```

In NGSolve, the case's job runs Netgen's meshing, then the validation,
then the solve. No arrow leaves a validation's stage.

#### What a stage's commands may name

What a stage's commands may name by a placeholder is one closed list,
`stages.toml`'s `placeholders`. The load check of `stages.toml` and folder
writing ([`jobs.md`](jobs.md) § 1.1) both read it, and nothing else names a
source of placeholders. A placeholder is the core's one grammar
([`core.md`](core.md) § 2.1). It names one of these:

- `{python}`, the environment's own `python` ([`jobs.md`](jobs.md) § 4,
  block 8);
- a document of the stage's kind, by its name in `documents`;
- a role of the kind's `inputs`, `outputs` or `asked`. A role in `asked` is
  written with `?`, as `{mesh?}`, and is left out where the stage is not
  handed it: the geometry's `{mesh?}`, where the contract declares no mesh;
- a record of the stage's run, by its name in the run layer's catalogue of
  a run's files ([`jobs.md`](jobs.md) § 1.1):
  - `{checked}` and `{outputs}`, which its check writes;
  - `{returned}`, which its program writes;
  - `{shared}`, the record of what the run took, which the opener writes
    and the observe program reads;
  - `{before}`, the verdict of what runs before its command, which that
    program writes ([`jobs.md`](jobs.md) § 2, `before`);
  - `{log}`, the run's log;
  - `{messages}`, the run's messages, which the main loop of an engine whose
    input is a program writes. The solve's check is handed `{messages}` for
    every engine, and reads none where the run wrote none
    ([`translation.md`](translation.md) § 13.1);
- a program its tool gives (*A stage's tool*, above);
- `{zip}`, femkit's one zip of programs, which each run takes. A program of
  femkit's is started from it by the one command form,
  `{python} {zip} <entry> [arguments]` ([`jobs.md`](jobs.md) § 1.1);
- `{ranks}`, the process count prep fixed for the solve, which the cut of
  an engine's route names alone ([`definitions.md`](definitions.md) § 4;
  [`jobs.md`](jobs.md) § 4, block 11);
- `{part_script}`, the script of the part the kind brings, by the name the
  project layout fixes for it, `Layout.script`
  ([`projects.md`](projects.md) § 4): `geometry.py` for the geometry,
  `observe.py` for an observe stage. It is the one way a stage's program is
  handed the person's script. It becomes that name where the other
  placeholders are filled. It is not called `script`: that name is the run
  script's, `run.sh`, in the run layer's list of a run's files
  ([`jobs.md`](jobs.md) § 1.1).

These are refused:

- a kind that names `{part_script}` and brings no part, and a mesher's or a
  converter's line that names it, when they load;
- a kind that names it and whose part holds no script, by `schema check`,
  which reads the layout;
- a name that two of these give, when `stages.toml` loads. A role, a
  document, a record and a program never share a name, so one placeholder
  never names two files.

### 2.2 Artifacts — `femkit/data/artifacts.toml`

What flows between stages is an **artifact**. It is typed, and its type's
row says:

- `file`: its file's path in the run. `results` is the folder that Elmer's
  input names for its results;
- `format`: its format, in words;
- `says`: what a person calls it, the words the page's legend says of a
  wire carrying it. Its colour is its category's, the name before its `/`
  ([`web.md`](web.md) § 8.1);
- `opened`: how femkit opens it, a tool and a command, run in the plain
  environment of the family the run layer's table names for that tool
  ([`jobs.md`](jobs.md) § 1.3);
- `folder = true`, where its file is a folder (below);
- `form`, for a standard form (below).

| type | file | format | opened by femkit with |
|---|---|---|---|
| `geometry/xao` | `geometry.xao` | the OpenCASCADE shapes with their groups ([`geometry.md`](geometry.md) § 7) | Gmsh: `gmsh geometry.xao` |
| `geometry/brep` | `geometry.brep` | the shapes alone, for Netgen ([`mesh.md`](mesh.md) § 3) | Gmsh: `gmsh geometry.brep` |
| `geometry/groups` | `groups.json` | each promised group's dimension, and its pieces ([`geometry.md`](geometry.md) § 5) | — |
| `mesh/msh-2.2` | `mesh.msh` | Gmsh's MSH 2.2, as text | Gmsh: `gmsh mesh.msh` |
| `mesh/netgen-vol` | `mesh.vol` | Netgen's own mesh, with every group's name, which Netgen's meshing writes on NGSolve's route from the geometry ([`mesh.md`](mesh.md) § 3) | — |
| `mesh/regions` | `regions.json` | the region map ([`mesh.md`](mesh.md) § 2) | — |
| `mesh/elmer` | `mesh/`, a folder | ElmerGrid's mesh, the folder ElmerSolver reads ([`mesh.md`](mesh.md) § 3) | — |
| `mesh/report` | `report.json` | each kept group's regions as the engine names them, and its elements there ([`mesh.md`](mesh.md) § 3.1) | — |
| `solve/status` | `status.json` | the run-status record its engine's parser's status writes ([`translation.md`](translation.md) § 13.4) | — |
| `solve/elmer-vtu` | `results`, a folder | Elmer's VTU of a solve, whatever its process count ([`translation.md`](translation.md) § 14.2) | — |
| `solve/nodes-npz` | `nodes.npz` | the export of femkit's program package ([`translation.md`](translation.md) § 12.5) | — |
| `form/nodes` | `nodes.nc` | the first standard form: a solve's values at its mesh's nodes, a file of the one store (below; § 2.4) | — |
| `observe/values` | `observables.nc` | the case's observables, a file of the one store ([`models.md`](models.md) §§ 3, 10.1) | — |
| `validation/notices` | `notices.json` | a validation's notices, in their one shape, `femkit/programs/documents.py`'s, not built yet (plan § 4, H; [`validation.md`](validation.md) § 5) | — |

A type with no `opened` is a document femkit reads itself, or one whose
opening is not measured yet. A program outside femkit may open it: ParaView
opens Elmer's VTU
([ADR 0002](../decisions/0002-paraview-visualization-boundary.md)), and any
netCDF reader opens a file of the one store.

`mesh/view`, a copy of a mesh that ParaView opens, is not built yet (plan
§ 4, T; [ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)
decision 15).

#### A file that is a folder

**An artifact whose file is a folder says so by a declared flag**,
`folder = true`, as `mesh/elmer` and `solve/elmer-vtu` do. It is recorded
file by file:

- the request lists the folder;
- its check writes each file in it, by its path from the run, into
  `outputs.json`;
- a stage that takes it takes each file, through one link to the folder
  ([`jobs.md`](jobs.md) § 2).

An input role of such a type is of shape `many` (§ 2.1).

#### A standard form

**A standard form is declared by one row**, the row every artifact type is
declared by: its `file`, its `format`, its `says`, and its `form` table,
what a dataset of it holds. Its type is of the category `form`. Its `form`
is required, and the one check of a standard form holds a dataset to it
(§ 2.4). A standard form is one file of the one store, so its row has no
`folder`. Nor has it an `opened`, since femkit reads it itself. Its `form`
states:

- the dimension its values lie over;
- each coordinate along that dimension, with its unit; and, apart, each
  coordinate it holds only where the solve's frame has one, such as `z`;
- each variable, with its unit;
- where its values lie in groups, the coordinate of the groups' names, and
  the variable over the dimension and the groups that says whether each
  value lies in each group.

Each unit is the SI unit its values are in, as the one store keeps every
value ([`models.md`](models.md) § 3).

**`form/nodes`**, the first standard form, is what every engine's parser's
read gives (§ 2.4). It holds:

- the dimension `node`;
- the coordinates `x`, `y` and, in 3-D, `z`, each a length in metres;
- a variable for each field the solve wrote, named by the formulation's
  declared name, such as `potential`, electrostatics' `unknown`, with its
  `units`;
- `group`, the coordinate of the names of the groups the solve's input
  names;
- `in_group`, over `node` and `group`, which says whether each node lies in
  each group.

Its `form` states no variable, since its variables are the fields the solve
wrote. So the check holds every variable of it that its `form` does not
name to lie over its dimension, with its `units`, and finds at least one.

**Every translator declares the form it gives** by that row, under `gives`
in its own `translator.toml`, keyed by its type, femkit's translators and
the project's alike, and nothing else declares it (§ 2.4).
`artifacts.toml` keeps femkit's standard forms that no translator gives:
`form/nodes`, which every read gives. One model of an artifact type,
`definitions/stages.py`'s, reads both, so a standard form has one data
structure wherever it is declared.

**A type's name** follows the grammar of every artifact type: its category,
of lower-case letters, then `/` and its own name, of lower-case letters,
digits, dots, hyphens and underscores, the first a letter or a digit. A
translator gives standard forms alone, so the type at its `gives` is
`form/<name>`, such as `form/along_line`. A type of another category there
is a key outside its schema's pattern, so the file does not load, as with
any such key ([`models.md`](models.md) § 13).

#### What a solve writes

What a solve writes in its run is its engine's own files. The engine's map
of each formulation declares each artifact type that a solve of it writes,
`writes`, as a mesher declares what it writes
([`translation.md`](translation.md) § 6.1). Elmer's map of
`electrostatics` declares `solve/elmer-vtu`, and NGSolve's
`solve/nodes-npz`. Its fields are among them, where its writer asks for
them. Each solve's form names them, and femkit's check holds it so
([`translation.md`](translation.md) § 7.7). So:

- the graph knows them with no input written;
- the solve's check records each in `outputs.json`;
- its parser's read binds to them (§ 2.4);
- an observe stage takes them, each by its file and its SHA-256, from the
  solve run its form was read from (below), when its own run starts. It
  never takes the run's folder whole ([`jobs.md`](jobs.md) §§ 2, 4.1).

#### What an observe stage takes

An observe stage takes the standard forms its part takes, each by its file,
from its stage's newest finished run. Where two stages give the forms it
takes, as the read and a translator do, the first of them in its case's
order is the one it follows: the read, where it takes a form the read
gives. It follows the run its form was taken from, and on through each run
that one took its own form from, back to the read's run. From there it
also takes these:

- the solve's files, of the solve run the read's run read;
- the engine's mesh report that solve run read, for each group's regions.

Each is found by the runs' `shared.json`. So what the observe stage hands
the person's functions comes from the very solve run its form was read
from, and from the mesh that run read. It never comes from a newer run of a
stage before it ([`jobs.md`](jobs.md) § 2). Every file lies in its run.

#### A wire joins one type

A wire joins an output to an input of the same type. Each engine's route is
chained so when the routes load: every stage's inputs are given by the
geometry or by a stage before it ([`definitions.md`](definitions.md)
§ 2.2). `project check` holds each standard form an observables part or a
translator takes to be reached from `form/nodes` (§ 2.4). So nothing the
person writes can leave a stage without its input.

The diagram shows a case's stages from the geometry, in each engine, with
the type of each file on each wire. A solid arrow is a file a stage takes
from that stage's newest finished run. A dashed arrow is a file taken from
the run that another of its inputs' runs read (§ 2.1). Where a part reading
the study takes a translator's form, its translate stage stands between the
read and the observe stage. A component's own mesh starts each engine's
other route ([`mesh.md`](mesh.md) § 3).

```mermaid
flowchart LR
    G["geometry"]
    subgraph EL["Elmer"]
        direction LR
        EM["mesh · gmsh"]
        EC["convert · elmergrid"]
        ES["solve"]
        ER["read"]
        EO["observe"]
    end
    subgraph NG["NGSolve"]
        direction LR
        NM["mesh · netgen"]
        NS["solve"]
        NR["read"]
        NO["observe"]
    end
    G -->|"geometry/xao"| EM
    EM -->|"mesh/msh-2.2"| EC
    EC -->|"mesh/elmer, mesh/report"| ES
    ES -->|"solve/elmer-vtu, solve/status"| ER
    ER -->|"form/nodes"| EO
    G -.->|"geometry/groups"| EC
    G -.->|"geometry/groups"| ES
    EC -.->|"mesh/report"| ER
    ES -.->|"solve/elmer-vtu, solve/status"| EO
    EC -.->|"mesh/report"| EO
    G -->|"geometry/brep, geometry/groups"| NM
    NM -->|"mesh/netgen-vol, mesh/report"| NS
    NS -->|"solve/nodes-npz, solve/status"| NR
    NR -->|"form/nodes"| NO
    G -.->|"geometry/brep, given on by Netgen;<br/>geometry/groups"| NS
    NM -.->|"mesh/report"| NR
    NS -.->|"solve/nodes-npz, solve/status"| NO
    NM -.->|"mesh/report"| NO
```

#### Whether an engine's route realises the study's mesh

Whether an engine's route realises the study's mesh is checked when that
engine is chosen, since the study's file names no engine. femkit checks
that the engine has a route to the study's mesh, from the geometry or from
the mesh the component's script writes, as its contract declares one.

- An engine with no such route is that prep's refusal: `Refused` ·
  `has-findings`, carrying one error, `no-input`, at the study's `mesh`,
  naming the engine. The error is about the solve's mesh, which no stage
  would write.
- It is never a finding of `project check`, which reads the structure
  alone.
- Its next steps are the prep with each engine that has the route.
- Which engines can is a fact of the map. `study list` shows it, and the
  prep's fill offers it ([`models.md`](models.md) §§ 5.1, 11.1). It is
  never drawn on the flowchart (§ 1).

The match report, in which it is a row whose outcome is `unsupported`
([`models.md`](models.md) § 6.2), is not built yet (plan § 4, T, slice 5).

### 2.3 Meshers and converters — the route's tools for the mesh

A mesher's declaration, `femkit/data/meshers/<name>.toml`, and a
converter's, `femkit/data/converters/<name>.toml`, are tools
([`definitions.md`](definitions.md) § 1), each read by its model in
`femkit/definitions/meshers.py`. Each states:

- its `program`, `arguments` and `check`;
- what it `reads` and `writes`, each a table from a role to an artifact
  type: a mesh; `mesh/regions`, where a mesher makes the mesh; and
  `mesh/report`, where it is the last stage of an engine's route, as a
  converter and Netgen's mesher are;
- what it `gives` on through its run, where it gives a file on (below);
- the levels of group it **keeps**, `keeps`, for each frame's dimension, in
  the level names of [`translation.md`](translation.md) §§ 4, 5.

A mesher also states:

- the dimensions it meshes, `dimensions`;
- `options`, where it takes options of its own: the help line of the
  recipe's table named after it, which its program hands its tool as
  written ([`mesh.md`](mesh.md) § 1). The pass-through takes none.

A converter also states:

- `conversion`: how the mesh becomes the engine's, in words;
- `keeps_shared`: for each frame's dimension, the levels at which a piece
  two of its groups share reaches the engine's solve in each of them, each
  a level it keeps. Its `handed` document carries it, and its check holds
  it ([`geometry.md`](geometry.md) § 5.1).

**What a tool gives on.** A mesher or a converter may state what it `gives`
on through its run: a table from a role to an artifact type, for a file it
reads and does not write, which a stage after it takes.

- `readgmsh` gives the mesh it read, since it writes no mesh of its own.
- Netgen gives the geometry's shapes, which NGSolve's solve reads with its
  mesh.

The file is linked into the tool's run as every file it takes is. A stage
that takes it takes it from the run the tool's run took it from
([`jobs.md`](jobs.md) § 2), so the solve reads the very file the tool read,
never a newer one. Loading refuses a role it gives on that is not of a type
it reads once, or that it writes.

**What a tool does with the recipe, and with the process count.**

- A mesher's program maps each setting of the mesh recipe onto its tool's
  own. What each setting does lies there, never in a route
  ([`mesh.md`](mesh.md) §§ 1, 3).
- A converter's conversion is the same whatever the solve's process count:
  Elmer's mesh is cut for that count in the solve's own run, never by its
  conversion ([`mesh.md`](mesh.md) § 3; [`jobs.md`](jobs.md) § 2).

**Neither a mesher nor a converter names an engine**, and none is a
default. The engine's route names which of them realise its mesh, in
order. The recipe and the study never name them.

| mesher | reads | writes | gives | named by |
|---|---|---|---|---|
| `gmsh` | `geometry/xao` | `mesh/msh-2.2`, `mesh/regions` | — | Elmer's route |
| `netgen` | `geometry/brep`, `geometry/groups` | `mesh/netgen-vol`, `mesh/regions`, `mesh/report` | `shapes`, the `geometry/brep` it read | NGSolve's route ([ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md); [ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)) |
| `given`, the pass-through | `mesh/msh-2.2`, from the geometry stage | the same mesh unchanged, and `mesh/regions` | — | Elmer's route, and NGSolve's |

Netgen's meshing, its program and what it keeps are
[`mesh.md`](mesh.md) § 3.4's. The converters, with what each was measured
to keep, are [`mesh.md`](mesh.md) §§ 3.1–3.3's: `elmergrid`, ElmerGrid's,
and `readgmsh`, Netgen's reader of Gmsh's mesh.

**The pass-through** is for a mesh that the person's script makes itself:
a transfinite block, an extruded layer, or any control that a mesh recipe
does not state. Such a component's contract declares that its script
writes a mesh, and the mesh's order. Every engine's route then starts from
that mesh ([`geometry.md`](geometry.md) § 3).

- femkit names the file as it names the geometry's.
- The mesh stage's program, `pass_mesh.py`, passes it on unchanged: the
  file is copied byte for byte, never written again.
- The program writes its region map from the mesh and the `recipe`
  document it is handed, each promised group's dimension, never from
  `groups.json` ([`geometry.md`](geometry.md) § 5).
- The same check holds it as any mesher's.
- It honours no recipe key.

Whether `geometry.xao` keeps such controls is not measured.

### 2.4 The read and the output translators

An engine's solve writes its own files, in its own forms (§ 2.2), and
**only its parser knows them**. Each engine has one parser, the only code
that knows its formats ([`translation.md`](translation.md) § 13;
[ADR 0027](../decisions/0027-the-translation.md) decision 22).

#### The read

The parser's **read** runs as a stage of the `read` kind, one for each
solve. It comes after the solve, in the job that holds its solve. It turns
the solve's files into the first **standard form**, `form/nodes`. That form
is the same for every engine, so one `observe.py` reads it whatever engine
solved. Translators come after it, and take standard forms alone.

- Where the read runs is the run layer's table ([`jobs.md`](jobs.md)
  § 1.3). What reads each engine's files there is
  [`translation.md`](translation.md) §§ 13.5, 14.2's.
- Its program is its engine's parser, `{parser} read` (§ 2.1), with the
  modules the parser runs with ([`jobs.md`](jobs.md) § 1.1). Elmer's is
  `programs/engines/elmer/parser.py`.
- What the read returns is an xarray Dataset. The one check of a standard
  form holds it to `form/nodes`' row in `artifacts.toml` (§ 2.2), and every
  value finite. The one store keeps it ([`translation.md`](translation.md)
  § 13.5).
- Its outcome is written as the `returned` document, which the generic
  check of declared outputs reads (§ 2.1). Its run fails, naming the engine
  and the case, on a Dataset the one check refuses, or on an exception.

#### Output translators

An **output translator** turns one standard form into another that a
script reads, such as the solution's values at its nodes resampled onto a
grid. "Translator" names nothing else, and nothing engine-specific. A
translator is like a mesher, which turns a geometry into a mesh: a tool
with a declared contract. femkit never converts the data itself
([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 7).

- It is **engine-neutral**. It `takes` a standard form, which a read or
  another translator gives, and `gives` another. It never reads an
  engine's own file, which reaches a standard form through its engine's
  parser alone.
- It is a declaration and a Python script, run by the one way femkit runs
  the person's Python ([`framework.md`](framework.md) § 6), whether femkit
  ships it, in `femkit/data/translators/`, or the person writes it, as a
  part of the project. For a translator, that way has these:
  - its runner, `programs/runners/translating.py`;
  - the one static reader of its functions;
  - the one check of what they return;
  - the one store for what it gives: netCDF, with its metadata in the file
    ([`models.md`](models.md) § 3).
- Its declaration states what it `takes` and what it `gives`, each a
  standard form by its type. It states no `program` of its own, since
  femkit's runner runs its script. It states no environment: where it runs
  is the run layer's table ([`jobs.md`](jobs.md) § 1.3). Its script runs on
  what that environment provides, and its imports are checked against
  that.
- **The form it gives is declared once**, by the one row of § 2.2, under
  `gives` in its own `translator.toml`, keyed by the form's type,
  `form/<name>`, whether femkit ships it or the person writes it. An
  observables part, or another translator, reads the form by its type.
- The person's own, `translators/<t>/translator.toml` beside its
  `translate.py` ([`projects.md`](projects.md) §§ 2–3), is a part that the
  translate kind brings. It runs where the table says a project's
  translator runs, with the packages its project lists, as `observe.py`
  does. A part names no environment
  ([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
  decision 5; [ADR 0027](../decisions/0027-the-translation.md) decision
  15). Its imports are checked as `observe.py`'s are
  ([`models.md`](models.md) § 5.2).
- **An error on a translator of the project's refuses the prep of each
  study it serves**, as an observables part's error refuses the prep of
  each study it reads ([`models.md`](models.md) § 5.2).
  - It serves each study read by an observables part that takes the form
    it gives, or a form that a translator taking from it gives, through
    any number of translators.
  - One that serves no study stops no prep.
  - A translator whose file does not load gives no form. So a part that
    takes what it would give has an error of its own, `no-such-form`
    (below), which refuses its own studies' prep.

#### Its script, `translate.py`

A translator's script, `translate.py`, holds one function,
`translate(source)`. Its signature is handed to the one static reader, as
the signature of `observe.py`'s functions is.

- It takes one argument, `source`, the one object femkit's runner hands it.
  `source.forms` holds each standard form the translator `takes`, by its
  type, as an observables function's `case.forms` does
  ([`models.md`](models.md) § 5.2): `source.forms["form/nodes"]`, a
  `pathlib.Path` in its run, checked by its SHA-256 before the script runs.
- The function returns an xarray Dataset in the standard form it `gives`,
  in SI. The one check holds the Dataset to the `form` of the row under its
  `gives` (above) before the one store writes it, as it holds the read's to
  `form/nodes`' row.
- Its run fails, naming the translator and the case, on any of these:
  - a Dataset the one check refuses;
  - what the check or the store cannot read or write;
  - an exception;
  - a call past the time limit.

  Every set's form is written, or none.
- A translator's script reads every name of `defs` but `defs.engine`
  ([`translation.md`](translation.md) § 9).

#### The translate kind

The `translate` kind is its own tool: it brings the translator its chain
picks, and femkit's translators' runner runs it (§ 2.1). It states
`per = ["case", "engine", "translator"]`. So there is one translate stage
for each case, in the engine chosen, and for each output translator of the
chain that a part reading the study needs. It comes after the read, or
after the translator it takes from, and before the observe stage, in the
job that holds its read. A translate stage that takes from another
translate stage runs after it in its job. Prep writes it with every other
stage (§ 7). It is drawn in the graph and in Runs, as every stage is.

#### The chain of translators

An observables part names the standard forms it reads (`takes.forms`,
[`models.md`](models.md) § 5.2), and a translator names the forms it
`takes`. Every engine's read gives the same `form/nodes`, and a translator
takes standard forms alone. So the chain of output translators from
`form/nodes` to each form is found by their types alone, and is the same in
every engine. A part that takes `form/nodes` itself needs no translator:
its observe stage takes it from the read.

**A form no chain reaches is an error.** `project check` holds each form
that an observables part's `takes.forms` names, and each that a translator
of the project's `takes`, to be reached from `form/nodes` through the
translators, femkit's and the project's.

- One that is not is an error at that key, `no-such-form`, one finding
  naming every such form there.
- No read and no translator gives it, or the translator that gives it
  takes a form that is not reached in turn. Both are one fact, no chain
  reaching the form, so they are one code.
- A broken chain is broken in every engine alike. It is a mistake in the
  person's files, so it refuses prep, `has-findings` (§ 7), and holds no
  stage back (§ 6).

**A form is given by one translator alone.** Every chain starts at
`form/nodes`, so two translators that give one form are two chains to it,
and are refused.

- femkit's own are refused when they load (not built yet, plan § 4, T,
  *Open*): two giving one type, or one giving a type `artifacts.toml`
  declares, which a read gives ([`definitions.md`](definitions.md) § 2.2).
- The project's, among themselves, are refused by `project check`,
  `chain-twice`, an error at the later translator's `gives`.

So a form a translator gives is declared by that translator alone.

**A form femkit declares is femkit's.** femkit declares a form in
`artifacts.toml`, or under one of its translators' `gives`. A translator of
the project's that gives one, by its type, is an error of `project check`
at its `gives`, `reserved-name`, as a definition bearing a name femkit
gives under `defs` is ([`models.md`](models.md) § 13).

femkit's own translators, in `femkit/data/translators/`, are not built yet
(plan § 4, T, *Open*): femkit ships none.

## 3. A study's workflow graph — `femkit/workflow/graph.py`

A study's workflow graph is derived, and never stored. It is derived from
these:

- the opened project ([`projects.md`](projects.md) § 6);
- the cases the study makes now ([`models.md`](models.md) § 5.3), whether
  prep wrote them or not, so a change shows at once. No engine's input is
  written for the graph: a solve's outputs are its engine's map's (§ 2.1).
  So every reader forms the graph as prep does: `study flow`,
  `result show`, `result compare`, a job's next steps and a save's impact.
  `result compare` forms it for each of the two engines named, from the
  cases made once for both. Prep alone runs
  each engine's `write`, once for each solve it writes (§ 7). A case that
  rests on a computed definition takes its value from the kept values,
  where they are in sync. Otherwise the case is not drawn, since its stages
  have no record yet. One finding, `not-kept`, says that they wait for
  `study prep` ([`models.md`](models.md) § 3);
- the engine chosen to solve (§ 7), and its route;
- the declared stage kinds, meshers, converters and output translators,
  and the validations the study's validation card chooses (not built yet,
  plan § 4, H).

**It is drawn without a machine.** No stage is made from where it runs
(§§ 1, 4), so the graph needs no machine, no environment's install and no
run folder. The machine is chosen apart, in the run layer
([`jobs.md`](jobs.md) § 3, step 2), and only the run facts laid over the
graph are a machine's (§ 9).

**Deriving the stages gives one of two answers**: the stages, or why they
cannot form. The second is one reason, with its code, its subject and its
next steps: a part the study uses that does not load or has an error, the
cases the study cannot make ([`models.md`](models.md) § 5.3), or a mesh the
engine's route cannot make (`no-input`, § 2.2). Every reader says the second
the same way, by that one reason. Prep and `study flow` refuse with it
(§ 7). A job's next steps are its next steps. A save's impact says it and
compares no stage (§ 10). No reader reads a study whose stages cannot form
as a study with no stages.

The graph is drawn only for an engine: `study prep --engine`'s, or
`study flow --engine`'s (§ 7). Without one it holds no stage. For each
case, in its study's order, it holds the chain of the case's stages, as the
engine's route composes them:

- **one geometry node**, named by its ID. A case shares the node with
  another case whose geometry content is the same, as the cases of a
  mesh-size sweep do. Every engine's route reads the same node;
- **a node for each stage the engine's route composes for the mesh**, in
  its order: Elmer's Gmsh meshing, then its ElmerGrid conversion; NGSolve's
  Netgen meshing. Each is keyed by the engine, and shared within it the same
  way;
- **one solve node** in the engine chosen, keyed by it, after the stage
  that makes its mesh. It runs its case's loop (§ 2.1);
- **one read node** for each solve, after it. Its parser's read gives the
  first standard form (§ 2.4);
- **one translate node** for each output translator that a part reading the
  study needs, after the read and after each translate node it takes from
  (§ 2.4);
- **one observe node** for each observables part that reads the study. It
  comes after the solve, and after the read or translate nodes it takes
  from. The engine's mesh report and its geometry's groups are wired to it
  through the solve;
- **one validate node** for each validation the study's validation card
  chooses and each stage it looks at, after the last stage of the phase
  that holds that stage (§ 2.1), wired from what it takes and to nothing
  ([`validation.md`](validation.md) § 3; not built yet, plan § 4, H).

How many nodes of each kind a case has, and what each is one of, is the
kind's `per` (§ 2.1). It is read the same way for every kind. A kind is
keyed by `engine` only where the engine's route composes it. A kind holding
`reader` or `translator` draws one node for each such part or translator.
Every node is drawn whether or not the stages before it have run. No
stage's record holds another stage's run (§ 4). So a study's observe nodes
are drawn before its first mesh is made.

Each node is the page's `GraphNode` ([`web.md`](web.md) § 7.6). It holds
its design facts:

- its address, `stage:<study>/<kind>/<id>` ([`projects.md`](projects.md)
  § 5);
- its kind;
- its typed ports;
- its **record**'s parts: the addresses of the parts its record holds
  (§ 4) and of the stages it takes from, and its study: the part it brings,
  the mesh recipe for a stage whose documents hold it, a meshing stage, and
  for a solve the physics and the component its writer input is read from.
  A conversion's documents hold no recipe, so its node names none. So the
  page opens what `case show` reports. The page's node names this field
  `record`;
- its `type`;
- for a node of a kind keyed by `engine`, `engine`: the engine whose stage
  it is. A geometry node names none, since it serves every engine;
- its **facts**: what a person reads of it on its card, each under the
  label `[shown]` gives it (§ 2.1; [`web.md`](web.md) § 7.6). A solve's
  facts say each line its engine lacks, read from its record and said by
  the one function `case show` says them by
  ([`translation.md`](translation.md) § 5).

Beside them it holds **a run part, which only the run layer fills**: its
state, its block word and its actions; the line that opens its folder; the
environment it runs in, its job's of its tool's family, as its folder
records it once prep wrote it ([`jobs.md`](jobs.md) §§ 1, 1.3); and, in
`study flow`, whether a solve's newest
run converged, and which run its newest run took of each stage it takes
from ([`jobs.md`](jobs.md) § 5.5; [`web.md`](web.md) § 7.6); and, for a
validate stage, the notices of its newest run
([`validation.md`](validation.md) § 6; not built yet, plan § 4, H).
Without a machine chosen, the run part is empty.

Which cases a stage serves is the boxes' membership, never a field of the
node. A stage of one case lies in that case's box, and a stage two or more
cases need lies in the box of the first of them, in the study's order of
cases. The study's geometries,
of the kind keyed by no engine (§ 2.1, `per`), lie in the study's own box,
of kind `shared`. A geometry that two or more cases' meshes take from
says, among its facts, how many, in `[shown]`'s words: "shared by 3
cases" ([`web.md`](web.md) § 7.6). One that a single case takes from says
nothing of it. So boxes of one kind never overlap. A wire
joins each input port to the output that feeds it. Each case is a box,
named by its axis values ([`web.md`](web.md) § 7.6). The boxes are
the study's jobs ([`jobs.md`](jobs.md) § 1.2), and no card shows them.

**Where an axis enters** (the person, 2026-12-02: "those paramters that
differentiate the jobs, better be constrained to the input/output
declaration of the cards so it is not random parameters but something that
the framework knows exactly how to feed into the different steps"). An axis
varies an input that a part declares ([`models.md`](models.md) § 5.1).
Each stage's record holds what its kind is handed, and nothing else (§ 4).
So an axis reaches the first stage whose documents its values change, and
every stage after it. The graph reads this from the documents alone, never
from a kind's name. In each case's job, the first stage that each of its
axis values changes carries that value, by the address the axis varies. Its
solve carries the loop's axes, and how many sets it runs (§ 9).

## 4. A stage's record — `femkit/workflow/identity.py`

**A stage is made from what it depends on, and nothing else**
([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md),
as [ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 1 amends its decision 1; the person, 2026-12-03: "keep
fingerprint only about essential dependency/contents"). Its **record**,
`stage.json`, holds that: each part's fingerprint by its name, a list,
never one part's folded into another's. Its **stage ID** is
the SHA-256 of the canonical JSON of that list together with the record's
shape number ([`core.md`](core.md) § 4). The ID names the stage's folder in
its study's run folder ([`jobs.md`](jobs.md) § 1).

**One rule holds for every kind**, with no field of one kind's alone. A
stage is made from these:

- its **kind**, and each stage it takes an input from, by the role of that
  input: `takes_from`. It is never made from a run of one.
- its **documents**: each document its kind declares (`documents`, § 2.1),
  with its whole content. Each is built by its kind's one builder, from
  what the stage is handed of its case and from nothing else of the case.
  These are:
  - the geometry's `inputs` and `contract`;
  - a meshing stage's `recipe`, with its own mesher's options alone,
    never another's ([`mesh.md`](mesh.md) § 1);
  - the conversion's `handed`, the groups it keeps, its converter's
    `keeps_shared`, and the converter by its name, `tool`, which its check
    names. It is handed no process count, since the conversion is
    the same whatever the count (§ 2.3);
  - the solve's **writer input**: every value its engine's `write` is
    handed that can change, each by its handle, with its value, its unit,
    its line's origin, and the row of the engine's map it is written by, an
    `unsupported` line's among them ([`translation.md`](translation.md)
    §§ 5, 7.1). They are its case's values, every
    value final, at every set of its loop, and the engine's own options the
    study states under its name, its own alone, never another engine's
    ([`models.md`](models.md) § 5.1). The units and the
    syntax the engine takes reach the solve in these values, so they are
    held there once. Never among them: the case's ID, because a changed
    loop changes it ([ADR 0032](../decisions/0032-one-job-per-case.md)
    decision 1); the sentences femkit writes beside the values, a value's
    origin in words or a default's reason, so femkit rewording a sentence
    makes no solve anew; the path of femkit's main loop and the version of
    the form's schema, which are femkit's code; and the study's resources;
  - a validate stage's `validated`: each value of the stage it looks at
    that it compares, with its unit and its address, where the person
    wrote it. Its tool, by its validation's name and its own, is held as
    every tool is (below). Never femkit's words for the validation, which
    are read from its declaration where its notices are shown
    ([`validation.md`](validation.md) §§ 2, 3; not built yet, plan § 4,
    H);
  - the read's, a translate stage's and the observe stage's documents. Each
    holds the stage's provenance — the study, the case's point and the
    engine, and, for a stage bringing a part, that part — once, in one
    document, since a program is handed its documents and never the record.
    The point is data: each axis's value as the case holds it, by the
    axis's address, never spelt for a file, which is femkit's code. No
    shape of a file the stage writes is among them either.
    None holds what only tunes the run: the environment a run entered is in
    its own records, and the observe and translate programs' time limit,
    each its `programs.toml` entry's `timeout`, is handed with the run. So
    an edit to femkit's time limit makes no observe or translate stage
    anew. A translate stage's document holds what its translator declares:
    its function's name, and the row of the form it gives, its file and
    its `form`, with each set of its case's loop (§ 2.4). The observe
    stage's document holds what its part declares: each observable's
    function, its declared type and its declared unit, and the unit each of
    its `dims` is declared in; and the loop's dimensions, each coordinate with its
    values in SI and the unit its axis is written in. It never holds the
    one store's spelling of them, which is femkit's code: a unit's SI
    spelling, a description, an attribute's name
    ([`models.md`](models.md) § 3). Those are derived when prep writes the
    folder (below).

  So what a stage is handed is what it is made from, read through the
  case's model ([`models.md`](models.md) § 5.3). The read's, a translate
  stage's and the observe stage's provenance name the case's point, never
  its ID
  ([`models.md`](models.md) § 3). A stage whose kind runs the person's
  script is handed the values its script reads, as femkit's static reader
  finds them in its code, in its values document
  ([`translation.md`](translation.md) § 9).

  **A document derived from another adds nothing.** The solve's
  `parameters`, which its check reads, is derived from its writer input
  through its engine's `write`, and its input's text is rendered from it.
  Its `on_groups`, which its groups check reads, is derived from its
  writer input ([`geometry.md`](geometry.md) § 5.1). Each is written into
  its folder ([`jobs.md`](jobs.md) § 1.1) — for a run of sets, each set's
  own into the set's folder, `sets/<name>/` ([`jobs.md`](jobs.md) § 5.6)
  — and none is a part of what it is made from. A stage's values document
  is derived the same way, when prep writes its folder: from the stage's
  record, from those of the stages it takes from, which its record names,
  and from what prep derives from them as it writes a solve's input, each
  section's number from its grammar. A geometry's values document is derived from its `inputs`,
  which holds the values its script reads, as the static reader finds
  them; a translate stage's from its sets, since a translator reads
  nothing its engine was given (§ 2.4). Where its solve is held back
  (§ 6), an observe stage's
  document holds no name under `defs.engine`, since no input was written:
  that stage runs nothing ([`translation.md`](translation.md) § 9). It is no part of the
  record, so the engine an observe stage's script reads as
  `defs.engine.name` is the engine its record holds once, never a second
  home of it. A read's, a translate stage's and an observe stage's
  attributes document, `attributes.json`, is derived the same way, from
  its documents, its case's point as its study writes it and, for an
  observe stage, its part's `observables.toml`, which the record holds by
  its SHA-256: the attributes the one store writes on the file — its
  provenance, the point spelt in its file's form, a translate stage's its
  translator, an observe stage's its shape and its part — and on each observable
  and each coordinate, by the writer's names, each unit spelt by
  `coherent` and each description the comment above its table
  ([`models.md`](models.md) § 3). So a change to how femkit spells them,
  or to a file's shape, makes no stage anew.
- the **parts of its tool's declaration it reads**, by their SHA-256, as a
  value: for a mesher, a converter and a validation's tool, the formats it
  reads and writes, never its description or the programs it runs, which
  are femkit's code (a validation's tool, not built yet, plan § 4, H). An engine is held by its name alone: what a solve reads of
  its declaration reaches it in its writer input. A route is never among
  them: the stages it composes are the stage's kind, its tool and the
  stages it takes from ([`definitions.md`](definitions.md) § 4).
- the **files it brings**, each by its SHA-256: the component's script and
  declared files, the translator's `translator.toml` and `translate.py`, or
  the observables part's `observables.toml` and `observe.py`, and each zip
  module of the project's its scripts import ([`models.md`](models.md)
  § 2).
- for a kind keyed by `engine` (§ 2.1), the **engine**, by its name, which
  `study prep --engine` chooses (§ 7).

**Never how it runs**
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 1). A stage's record holds no environment, no machine, no process
count, thread or GPU, no job and no script (the earlier tool: "how fast it
ran says nothing about whether it may be continued"). These are the run
layer's: the stage's request's and its `prepared.json`'s
([`jobs.md`](jobs.md) §§ 2, 3). So the same stage, prepared for another
machine, run in another environment that holds the same tools, or on
another process count, is the same stage, with the same ID. A second
machine prepares it in its own run folder, once ([`jobs.md`](jobs.md)
§ 1).

**A stage is never made from what is not its own**: femkit's code (the
programs and modules it runs, the writer that wrote its input, the main
loop's path, the form's schema), how its environment is installed (its
install fingerprint, the packages a project adds to it), a whole route, or
a part of a declaration it does not read. Each keeps its own fingerprint
where its own owner uses it. An environment's is the envs domain's
([`envs.md`](envs.md) § 6.1). A run enters its environment by its name, as
the earlier tool's run does, and records the install it entered as a fact
of the run, never a reason to stop ([`jobs.md`](jobs.md) § 4, block 8). So a
change to femkit's code, a rebuilt environment, a package a project adds,
or a change on another route makes no stage anew (the person, 2026-12-03:
"why are you still mixing all these components together"). A change to what
a stage reads of a declaration, such as the formats its mesher reads and
writes, does.

A femkit update changes nothing in a stage's folder until a prep, which
refreshes a finished stage's programs, never the stage: to run it with the
newer code, the person launches its job with `--cold`
([`jobs.md`](jobs.md) § 3).

`stage.json`'s **shape number is part of a stage's ID**, beside the
record's list. So raising the record's shape makes every stage anew once, and
no record of an older shape lies in a current stage's folder.

So each engine's meshes and solves, and what follows them, are keyed by the
engine and kept apart. Switching engines reuses what each engine already
made. A geometry stage holds nothing of an engine, and serves every
engine's route. A changed file of the person's makes a stage anew; a
changed program of femkit's does not. Two studies never share one
([`models.md`](models.md) § 5.3;
[ADR 0020](../decisions/0020-each-engine-its-own-stages.md), as
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 1 amends it, and [ADR 0027](../decisions/0027-the-translation.md)
decision 1 for the meshes). Each mesh's check records every group's
elements (`regions.json`, and the engine's `report.json`). So a comparison
of two engines' solves says which mesh each read.

- **Why a stage is made anew is said.** Where femkit pairs an old stage
  with its new one, as a save's impact (§ 10) and prep's plan (§ 7) do, it
  names each entry of
  its record that differs, in the words its field declares: `your file
  geometry.py changed`, `the recipe.json femkit writes for it changed`, `the
  mesh stage it reads changed`. A save changes the person's files alone, so
  its impact names those and what follows from them.
- **A stage folder whose `stage.json` is missing, does not read, or names
  another kind than its folder** is a warning, `unreadable`, naming the
  file. It is a warning wherever stages are listed: `study flow`,
  `case show` and prep's plan. A stage is never silently dropped.
- **The stage folders no current case uses are listed** (the person,
  2026-12-09: "just have a list … then the project can decide … it just
  needs to be explicit"). A study's run folder may hold a stage that none of
  the cases it makes now uses: a file it was made from has changed since,
  or an earlier femkit wrote its `stage.json` in an older shape, so it lies
  at no current stage ID, or it is a validation's stage whose study's
  card has since been turned off (not built yet, plan § 4, H). Prep's outcome and `study flow` for an engine
  name each such folder of that engine, and each such geometry's, by its
  folder (§ 7). So are the job folders that hold no stage the study still
  makes ([`jobs.md`](jobs.md) § 1.2). That is all: femkit removes none of
  them, and the results in them stay, for the person to decide on.
- **`stage.json` holds the record, and nothing else.** Its shape is the
  `schema` that `femkit/workflow/identity.py` declares as `SHAPE`. It holds
  the record's list by the one rule above, under `record`. What a solve
  was prepared with is its
  folder's one record of preparation, `prepared.json`
  ([`jobs.md`](jobs.md) § 3; [`models.md`](models.md) § 9.4); the request
  carries what the run layer needs, written from the record
  ([ADR 0027](../decisions/0027-the-translation.md) decision 10). A
  `stage.json` of another shape does not read, and is `unreadable`
  ([`models.md`](models.md) § 2).
- **Finding a stage.** `study prep` and the graph form each stage's ID,
  and look for its folder. Every other reader, `case show` among them,
  finds a case's stages by their `stage.json`, and a held-back stage, which
  has none, by its record in the held-back record (§ 6). A case's stages are those
  whose values of what they are fed are the case's. No stage names a
  case's ID. So each stage is joined to the next through what it takes
  from: its geometry, the meshing stages that take from it, the solve that
  takes from them, and the stages that take from that solve
  ([ADR 0032](../decisions/0032-one-job-per-case.md), consequences).

## 5. Folders, jobs and states — the run layer's

How a stage runs is the run layer's, [`jobs.md`](jobs.md): folder writing,
which turns a stage into its stage folder (jobs.md § 1.1); the study's
jobs, the geometry job and one for each case (jobs.md § 1.2); where each
tool runs (jobs.md § 1.3); the requests and resources (jobs.md §§ 1.2, 2);
preparing (jobs.md § 3); runs and what they take (jobs.md §§ 2, 4); and a
stage's and a job's state (jobs.md § 5.5).

## 6. A stage held back

**Held back means one thing: the engine prep was asked for cannot take
the stage.** The person's files are right, and another engine may take
it. A finding of prep's **holds back** the stages it concerns, and only
those. It is a warning, never a refusal: every other stage is written,
those that take from a held-back stage among them, and prep exits 0 (§ 7).
The person's words decide which is which
([ADR 0034](../decisions/0034-the-translation-is-a-map.md)): "explicit
warning/notes of what is done, or an error if that is related to an actual
error/validation problem". So a mistake in the person's own files is never
held back. A part with an error, an observables part that reads the study
or a translator it reads through among them, refuses prep, and nothing is
written (§ 7). A standard form that no chain of translators reaches is
such a mistake: every engine's read gives the same `form/nodes`, so the
chain is broken in every engine alike, and it is an error, `no-such-form`
(§ 2.4).

One finding holds a stage back: a line of a case its engine cannot take, a
row of the map whose outcome is `unsupported`, with no customization
covering it. It holds back that case's solve in that engine: `match-open`
([`models.md`](models.md) § 7; [`translation.md`](translation.md) § 5).

A stage that takes from a held-back stage, or from a blocked one, reads
`blocked`. Prep writes it, and it never runs in that engine while that
stage is held back: its job leaves it out, as it leaves out every stage
that takes from a stage that has not finished, and its next steps are the
held-back stage's
([`jobs.md`](jobs.md) §§ 4.2, 5.5). Every other stage of the case's job
runs: a held-back stage stops nothing that does not take from it.

**Held back is a fact of the design layer, recorded at prep.** It rests on
the match. Every reader that derives the study's graph runs the match
(§ 3). Prep records which stages it held back all the same. So a stage's
state says what the last prep did, until the next prep, as every other
stage's state does ([`jobs.md`](jobs.md) § 5.5), and the readers read that
record. It lies in `computed/<study>/held_back.json`
([`projects.md`](projects.md) § 2). The record holds each held-back stage
by its ID, with:

- the findings that hold it back: each its code, its subject and its
  message;
- its record, what it is made from (§ 4), since no folder holds it. So
  `case show` joins it to its case as it joins every stage;
- for a solve, the other engines that can solve its case
  ([`jobs.md`](jobs.md) § 5.5, row 1), which its next steps offer.

Each `study prep` writes it for the stages it decided, in its engine, and
keeps every other entry. `study flow`, `case show` and the page read the
record, and run no engine's `write`: each held-back stage carries its
findings, each with the stage's next steps, as a graph's node and a
result carry findings. A record that does not read is a warning,
`unreadable`, naming the file, as a `stage.json` that does not read is
(§ 4); its stages then read by their own facts, and the next prep in an
engine writes it anew, saying it found it unreadable. A stage whose ID is new since the
record was written reads by its own facts until the next prep. Prep writes
no folder for a held-back stage. Its job holds it all the same. How
`job.sh` runs past it is [`jobs.md`](jobs.md) § 4.2's, and how the job's
state reads past it is § 5.5's. Its state,
`held_back`, and its next steps are the run layer's stage table's.

## 7. Commands — `femkit/jobs/study.py` and `femkit/workflow/operations.py`

These commands are declared here. `case list` shows cases alone, the design
layer, and lies in `workflow/operations.py`. `study prep`, `study flow`,
`case show` and `project save` read both layers, so they lie in the run
layer's `jobs/study.py` ([`framework.md`](framework.md) § 7.1;
[`api.md`](api.md) § 6):

| command | does | changes |
|---|---|---|
| `study prep STUDY --engine NAME [--machine NAME]` | Prep: the study, from its written parts to what its jobs run, on that machine ([ADR 0022](../decisions/0022-one-prep-step.md)). It computes the study's definitions and validates every value. It makes its cases, every stage and their jobs. `--engine` names the engine that solves the study. Every stage its route composes is written at once: the geometry, its meshing and conversion, its solves, and its read, translate and observe stages, and, where the study's validation card is on, its validations' stages ([`validation.md`](validation.md) § 3; not built yet, plan § 4, H). `--engine` is required, since prep is the structure's consolidation for an engine (§ 1). `--dry-run` is its preview | `cases/<study>/`, `computed/`, the study's run folder for the machine |
| `study flow STUDY --engine NAME [--machine NAME]` | The study's workflow graph for the engine `--engine` names, drawn without a machine (§ 3), with the run facts of the study's run folder for the machine `--machine` names laid over it, chosen as prep chooses it ([`jobs.md`](jobs.md) § 3, step 2). It shows each stage with its state, folder and actions, and the run its newest run took of each stage it takes from. It shows the study's jobs as its boxes, each with its label, its state's word and its launch. Before prep, a job shows no launch, and the graph shows what prep will make. It lists the stage folders no current case uses, and the job folders that hold no stage the study still makes (§ 4). `--engine` is required, as it is for prep | no file, but a job's word ([`jobs.md`](jobs.md) § 5.1) |
| `case list` | Each study's cases, as [`models.md`](models.md) § 5.3 says: the design layer alone, with no stage and no state. A case's stages and their states are `study flow`'s and the Runs workspace's (§ 9) | no file |
| `case show CASE [--study STUDY] [--machine NAME]` | One case of a study in full, with every engine's stages of it apart, from the study's run folder for the machine `--machine` names, chosen as prep chooses it ([`jobs.md`](jobs.md) § 3, step 2). It shows each stage's kind, its engine where it has one, its state and its folder. For each of its runs, it shows the run each file was taken from, and whether `--from` named it, from its `shared.json` ([`jobs.md`](jobs.md) § 5.1). For a solve's run, it shows the run-status record: its result, whether it converged, its steps and its result norm ([`translation.md`](translation.md) § 13.4). It shows what the stage was prepared with: its environment and its machine, from its request and `prepared.json`; and, for its newest run, the install of that environment the run entered, from the run's start record ([`jobs.md`](jobs.md) § 5.1). For a solve's newest run, where it is or got to, from its monitor's record, a solver phase a run that is over did not finish said as not finished ([`jobs.md`](jobs.md) § 4.3). For a stage whose newest run finished, these are what that run ran, from the run's own copy of `prepared.json`, so a folder prepared again since does not change what its outputs were made with; for any other stage, its folder's, what its next run takes ([`jobs.md`](jobs.md) § 3). A finished stage whose folder prep refreshed to newer code reads `refreshed`, and offers its job's launch with `--cold`, which runs it again with it, from the stage's table ([`jobs.md`](jobs.md) §§ 3, 5.5). For a solve, it also shows the files of its input with their SHA-256. For a validation's stage, it shows every notice of its newest run, with the validation's `limits` ([`validation.md`](validation.md) § 6; not built yet, plan § 4, H). Beside each solve stand its outcomes, read from its record: each line its engine lacks, `unsupported` ([`models.md`](models.md) §§ 9.4, 10.1). A held-back stage is listed from the held-back record (§ 6). All of it is in words, so the person never reads a record. It ends with what its stages' states allow, each step once. `CASE` is a case's ID or a unique prefix of it, found among every study's written cases. So `--study` is asked only where the prefix names cases of several studies. It is refused `UsageError` · `no-such-case` where it names none, and `UsageError` · `case-ambiguous` where it names several. The next steps are then `case show` with each case, by its longer prefix or with each study | no file, but a job's word |
| `project save ADDRESS` | Of the page alone ([`api.md`](api.md) § 2): a file written exactly as the person typed it. Its plan is the change's impact (§ 10; [`projects.md`](projects.md) § 7) | that one file |

Where the machine's record cannot enter a stage's environment, `study flow`
still shows the stage. It shows its outputs without the line that opens
them, and a warning carrying that refusal's code and next steps.

`--machine` names the machine whose run folder prep writes, and whose run
facts `study flow` lays over the graph and `case show` reads
([`jobs.md`](jobs.md) § 3, step 2). It is the one request field of the
jobs domain, `jobs.requests.machine`, that every command reading run facts
takes ([`jobs.md`](jobs.md) § 1). It never enters a stage's record (§ 4).
It is one of femkit's own options ([`api.md`](api.md) § 4), never a value
of the calculation. Every next step femkit composes for a run folder
carries its `--machine`, and `--project` where the others do: prep's
closing steps, the line a job ends with, and a stage's actions
([`jobs.md`](jobs.md) § 1.2).

`--engine` names the engine that solves the study: which party solves. It
is the person's decision, never a value of the calculation
([`api.md`](api.md) § 4;
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 1). It is the one request field `models.requests.engine`,
required for `study prep` and `study flow`, refused and offered as
[`models.md`](models.md) § 11.1 says
([ADR 0027](../decisions/0027-the-translation.md) decision 14). A stage
keyed by its engine carries it in its actions, so a solve stage's next
steps never ask it again. An engine that cannot solve the study is refused
at its `mesh` (§ 2.2). It is asked in the fill of the part's and the
stage's `study prep` actions, each declared in their state tables
([`core.md`](core.md) § 7), so the page offers no engine that the command
line would refuse.

**`study prep`** is the one step between a written study and its launch, as
the person's earlier tool's `jobset prep` is
([ADR 0022](../decisions/0022-one-prep-step.md)), and the one command that
prepares ([`jobs.md`](jobs.md) § 3). Its steps run in this order. Each
decides within what the ones before it fixed. Every one is in its plan, each
folder's preparation among them, planned from its request in memory. So
every refusal comes before anything is written:

| step | decides | writes, at apply |
|---|---|---|
| 1 · definitions | the project's definitions, computed in `model_prep`. Every value is resolved and validated at every point of the study's cases and every set of their loops. An axis's computed values come first ([`models.md`](models.md) §§ 3, 5.1) | `computed/<study>/definitions.nc` |
| 2 · cases | each case the study makes now, every value final ([`models.md`](models.md) § 5.3) | each case not written yet |
| 3 · stages | With `--engine` alone (§ 1). It decides the study's stages of every kind the engine's route composes, with the geometry and the observables' stages that every engine shares. They are taken in `stages.toml`'s order, as many as each kind's `per` makes. The translate kind's stages are one for each translator of the project's that a part reading the study needs (§ 2.4); the observe kind's, one for each observables part that reads the study. The validate kind's are as its `per` says, each placed after the last stage of the phase that holds the stage it looks at (§ 2.1); prep says in one line where the study's validation card is off, and where a validation it chooses looks at no stage of the engine's route (not built yet, plan § 4, H). A finding of § 6 holds back the stages it concerns, as a warning of the plan and the outcome | the held-back record, `computed/<study>/held_back.json` (§ 6) |
| 4 · each solve's input | Each solve's input is made in this plan: the match applies the engine's rows to its case's values, the engine's `write` spells them as its form, and femkit renders the form ([`translation.md`](translation.md) §§ 2, 7). The check finds every line in it before anything is written ([`translation.md`](translation.md) § 7.7) | — (written with its stage's folder, at step 6) |
| 5 · machine | the machine and its run folder, chosen as [`jobs.md`](jobs.md) § 3, step 2 says. Its record loads, is not stale, states its activation, and names a manager kind femkit has. A run folder whose copy of the record has another identity than the record named here, as a project moved whole with its runs has, is refused, `machine-differs`, naming both ([`jobs.md`](jobs.md) § 1) | — |
| 6 · jobs | Folder writing, the one step that needs the machine ([`jobs.md`](jobs.md) § 1.1). Each stage is in the state the run layer's stage table gives it, with what prep does in it ([`jobs.md`](jobs.md) § 5.5). Every one of them is written whether or not the stages it takes from have run. It decides the study's jobs in the engine ([`jobs.md`](jobs.md) § 1.2): the geometry job, `geometry`, and one for each case, named by its case's label ([`models.md`](models.md) § 5.3) and the engine, `size-0.05m-elmer`, or the engine alone, `elmer`, for a study with no axis that makes cases. Each job's request is written from the study's tables, and its header as [`jobs.md`](jobs.md) § 1.2 says | each stage folder not written yet, and each whose prepared files differ from what it would write now, prepared ([`jobs.md`](jobs.md) §§ 1.1, 3), a solve's input as the plan holds it; each job folder, prepared, written again whole, except a job that is queued or running, which prep names. A job folder that holds no stage the study still makes is listed, as the stage folders no current case uses are, and femkit removes none (§ 4; [`jobs.md`](jobs.md) § 1.2) |

**One prep writes every stage** (the person, 2026-11-28, by the earlier
tool's rule: no stage's input depends on another stage's run, so every
stage is prepared any time;
[ADR 0027](../decisions/0027-the-translation.md) decision 5).
`study prep STUDY --engine E` writes the cases and every stage of the study
that `E`'s route composes: the geometries, `E`'s meshing and conversion
stages, and its solves, read, translate and observe stages, and, where the
study's validation card is on, its validations' stages (not built yet,
plan § 4, H). It writes their
jobs, one for each case and one for the study's geometries. Its preview
shows every input, each solve's among them. The person then launches the
geometry job. Once it has run, each case's job offers its launch. Each run
takes what it builds on when it starts, so prep need not run again between
the jobs. When prep runs again, it writes only what the study's parts now
make anew, and says the rest is there. Without `--engine`, no stage is
written: stages are made for a chosen engine (§ 1).

- **Only folder writing waits for the machine**, the chain's order
  ([`framework.md`](framework.md) § 7.3). Steps 1 to 4 read no machine,
  since no stage is made from where it runs (§ 4). A refusal of the machine
  step refuses prep, as every refusal does, and writes nothing; its next
  steps settle it. A record that lacks the install of an environment a
  stage's tool runs in refuses nothing: no stage is made from an install.
  Its preparation says it is not installed there, with the steps that
  install it ([`jobs.md`](jobs.md) § 3, step 4).
- **`--engine` is required.** Prep is the structure's consolidation for an
  engine, and with none named there is nothing to consolidate. The cases
  are listed by `case list`, and the definitions' values by
  `project check`, and neither needs prep (the person, 2026-11-28: "i
  don't see the point of having prep to run without an engine"). A prep
  that names none is refused, `engine-unchosen`. Its next steps are
  `study prep STUDY --engine E` for each engine that can solve the study.
- **With `--engine`**, before its first step, prep checks that the engine
  has a route to the study's mesh: from the geometry, or from the mesh the
  component's script writes (§ 2.2). Otherwise prep is refused, with the
  error at the study's `mesh`.
  Its outcome names the engine. It says what each kind of its stages stands
  at, from the stages' states and nothing else. Each is said by the stage
  table's word for its state, with the job that holds them: "1 geometry
  stage: needs update, in job geometry; 3 mesh stages: 3 waiting, each in
  its case's job". It never says that the study is prepared for the engine
  beside stages that wait
  ([ADR 0027](../decisions/0027-the-translation.md) decision 16).
- **A finding that holds a stage back is a warning, never a refusal**
  (§ 6). Prep's plan and outcome carry one warning for each line its
  engine cannot take, `match-open`, whose subject is the line's origin
  and which names the solves it holds back. Prep exits 0 with its
  warnings shown, and its outcome's `ok()` is true
  ([`api.md`](api.md) § 4.3; [`models.md`](models.md) § 7). Only a refusal
  exits otherwise, and every refusal writes nothing.
- **A value only the person knows.** A step that needs a value only the
  person knows, such as how this machine enters an environment, is the
  command that asks for it in words (`config init`). It is never an
  example written as if it were theirs.
- **Which refusals are the machine step's** is told by kind and code
  together ([`core.md`](core.md) § 9), so `study flow` carries them as
  warnings (below). Each code is exported by the code that raises it. A
  `--machine` naming no record is the person's slip: a `UsageError`, which
  writes nothing.
- **A stage whose input is not made yet** is written all the same, in its
  job. Where its input is another job's, as when a case's mesh takes the
  study's geometry, it reads `waiting` until that input's stage has
  finished ([`jobs.md`](jobs.md) § 5.5).
- **The definitions run once per plan**, cached by what they rest on
  ([`api.md`](api.md) § 3). `--dry-run` is the preview: the report its
  outcome would show, carried by its plan ([`web.md`](web.md) § 7.7). It
  shows every value, and every stage with what prep would do to it, used
  and left ones included. It shows every folder it would write, every
  job's fit, and each solve's input with its provenance. The page's Preview
  is the same. For a sweep, the preview shows one case's input whole. For
  each other case, and each other set of a loop, it shows what differs from
  it, line by line, and `no difference` where nothing does, as for each
  size of a mesh sweep ([ADR 0027](../decisions/0027-the-translation.md)
  decision 16).
- Its plan names what it holds while it runs: the project, and every folder
  it writes or prepares. The operation runner takes a lock on each
  ([`core.md`](core.md) § 5), so no other command changes them meanwhile.
  Its outcome carries each preparation's warnings.
- **Its plan holds a step for each thing it writes**, and nothing else. A
  stage it uses or leaves is shown in its outcome's table. A prep with
  nothing to write says so, and asks nothing. Each folder and each file is
  written whole, in the order of its steps. So a prep cut short after any of
  its steps leaves a project that a second prep completes
  ([ADR 0022](../decisions/0022-one-prep-step.md)). A finding about a part names
  the part's file and
  key, as the projects domain names every finding of a part
  ([`projects.md`](projects.md) § 6). The preview shows it as the outcome
  does. The plan's basis, what it was planned from ([`api.md`](api.md)
  § 3), is what every text the prep would write is computed from, read
  without computing any of it: each file of the parts the study uses
  ([`models.md`](models.md) § 5.3), of each observables part that reads
  it, and of each translator of the project's that serves it (§ 2.4) — a
  part's own file, the files
  its folder holds and each zip module its script imports — by its
  SHA-256, which covers what the kept values
  rest on ([`models.md`](models.md) § 3); the held-back record the plan
  reads (§ 6), by its SHA-256; the machine's record, by its SHA-256; and
  the run folder's states, each stage's, and whether each job goes, by the
  one test of a job going ([`jobs.md`](jobs.md) § 5.1), so a job launched
  between the plan and its apply makes the apply stale. Those states are
  of the stages and jobs of the engine prep prepares and of the geometry
  the engines share, each stage's engine read from its record (§ 4), never
  computed, so another engine's run ending between the plan and its apply
  makes no apply stale (the person, 2026-12-17). Each fact is keyed by the
  file or folder it is about, so a stale apply names each that changed
  ([`api.md`](api.md) § 3). It holds nothing of femkit's own: neither its
  code nor its shipped definitions — an engine's map, `stages.toml`, the
  jobs tables — which change only with femkit itself, as its code does;
  the next prep's stage records take them up (§ 4). The texts themselves are the plan's, never
  the basis's: only the plan runs the definitions and the input writers.
  Whether the kept values are written again is decided by their one
  digest, `definitions.kept_digest`, never by their file's bytes, which
  hold when they were computed. So a file changed between its plan and its
  apply refuses the apply as stale ([`api.md`](api.md) § 3), such as a
  study's resources edited after its plan was shown. femkit compares the
  inputs the plan reads, never its own code
  ([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md));
  the earlier tool compared the files its plan would write, its own code
  among them. The page's apply plans again all the same, and matches the
  plan's digest ([`web.md`](web.md) § 1).
- **Its outcome** names first the machine it prepped for. It lists the
  stage folders no current case uses, and the job folders that hold no
  stage the study still makes (§ 4). Its next steps are both ways to
  run each job whose state offers a launch, `femkit job launch` of the
  job's folder by its full path and `bash job.sh` in it, composed by the
  run layer's one function ([`jobs.md`](jobs.md) § 1.2), as the earlier
  tool's prep ends with the launch it makes possible. It never offers a
  launch the machine cannot make. While submitting through a scheduler is
  not built (plan § 4, M4), a machine with a scheduler is offered no
  `femkit job launch`, and its finding says so. The launch step says where
  and how it runs ("on this machine, in the background").

  For another machine, two things carry that machine (`Action.on`,
  [`web.md`](web.md) § 7.2). One is a step of an operation that acts on the
  machine it runs on, declared on its verb ([`api.md`](api.md) § 2.2), such
  as `job launch`, `env install`, `job probe` or `config init`. The other
  is the line that opens an output. Each is a line for that machine, its
  `path` fields from the project's folder, never an operation this machine
  runs. `study prep` and `study flow` run here for any machine, and stay
  operations. The machine a record describes is told by its identity, never
  its name ([`jobs.md`](jobs.md) § 9.3).

  A job whose first open stage waits on another job's is offered no launch
  yet ([`jobs.md`](jobs.md) § 5.5). Its next step is that job's. With no
  job left to launch, and every observe stage of the study in the engine
  finished, the next step is
  `result show STUDY --engine ENGINE --machine MACHINE`. Otherwise it is
  `study flow STUDY --engine ENGINE --machine MACHINE`. Each heading, and
  where and how a launch runs, is the run layer's `[next]` and `[closing]`,
  in its catalogue, `femkit/data/jobs/files.toml` ([`jobs.md`](jobs.md)
  § 1.2), never written in code. The next steps that a study's or a case's stages allow, in
  `study flow` and `case show`, stand under the stage table's `heading`.
  The parts' next steps stand under the part table's
  ([`core.md`](core.md) § 7). The page's **Prepare** runs this one
  operation ([`web.md`](web.md) § 2.4).

| refusal | kind · code | subject |
|---|---|---|
| a part the study uses, an observables part that reads it, or a translator of the project's that serves it (§ 2.4), has an error. Among them: a definition that does not compute or validate, at its key, with its file and line; the study's mesh with no input, `no-input` (§ 2.2) ([`models.md`](models.md) §§ 3, 5.2, 5.3); the study read by an observables part and stating no `[observe]`, an error that `project check` finds at the study ([`models.md`](models.md) § 5.1); an observables part's script reading a group no component of the study promises (§ 6); and a standard form an observables part or a translator takes that no chain of translators reaches from `form/nodes`, `no-such-form` (§ 2.4) | `Refused` · `has-findings` | the first; next: `project check` |
| the study's own file, a part it uses, or any observables part, does not load: an observables part names the studies it reads in its own file, so femkit cannot tell which study one it cannot read would serve. A table every study states, `[solve]` or `[meshing]`, left out is among the causes, which `project check` finds at the file ([`models.md`](models.md) § 5.1) | `UsageError` · `unloadable` | the part whose file does not load; next: `project check` |
| `--engine` naming an engine that no engine declares | `UsageError` · `no-such-engine` | the name given; next: prep with each engine that can solve the study |
| `--engine` naming an engine with no route to the study's mesh (§ 2.2) | `Refused` · `has-findings`, carrying the error `no-input` at the study's `mesh` | the study's `mesh`; next: prep with each engine that can take it |
| `model_prep` in a state that does not allow its use, for a project with a computed definition | `Refused` · `not-allowed` (or `Busy`, while a command holds it) | `model_prep`; next: that state's own steps ([`envs.md`](envs.md) § 2.2), `env install model_prep` where it is absent |
| the cases cannot be made: the refusals of [`models.md`](models.md) § 5.3, passed through as they are, kind, code and subject. `study flow` passes them too | theirs | theirs |
| prep or `study flow` naming no engine. Prep is the consolidation for an engine, and there is nothing to consolidate without one | `UsageError` · `engine-unchosen` | the study; next: the same command with `--engine E`, for each engine that can solve the study |
| a line the engine cannot take, `unsupported`, with no customization covering it (§ 6). It is not refused: the solves it concerns are held back, every other stage is written, and prep exits 0 ([`models.md`](models.md) § 7) | `match-open` (a warning of prep's plan and outcome, one per such line) | the line's origin, naming its row's reason and each solve it holds back ([`models.md`](models.md) § 7); next: the held-back solve's next steps ([`jobs.md`](jobs.md) § 5.5) |
| a stage `unreadable` (§ 4). It is not refused: its folder is left as it is, named in prep's plan, and every other stage is written | `unreadable` (a warning of prep's plan) | the file; next: `job status` of its folder |
| a stage in a state where prep does nothing ([`jobs.md`](jobs.md) § 5.5) | `Refused` · `not-allowed` | its folder; next: what its state allows |
| the refusals of a folder's preparation ([`jobs.md`](jobs.md) § 3), planned in memory | theirs | theirs; next: this command with what they name |

The machine step's refusals that `study flow` carries are `machine-unchosen`, `no-record`
(`Unstated`, this machine's record missing), `stale` and `machine-differs`
([`jobs.md`](jobs.md) §§ 1, 3). They refuse prep, writing nothing.
`study flow` draws the stages all the same, since no stage is a machine's
(§ 4). It carries the machine's refusal
as a warning, with its code and its next steps, as it does for an
environment the record cannot enter. Where the steps are what writes this
machine's record, they are the record machine's own: `config init` first,
while a key the person states is unset. That is the one source that
`doctor`'s row reads too ([`envs.md`](envs.md) § 7.2).

## 8. Results kept, and opened

Every stage's run keeps what it made. It is read-only once checked, and
femkit never removes or overwrites it ([`jobs.md`](jobs.md) § 2). Each
output is opened as its artifact type says (§ 2.2). A view opened with a
tool is a `shell` action ([`web.md`](web.md) § 7.2) that carries the entry
lines of that plain environment (§ 2.2): the
machine's preamble, then the activation, written by the one writer
([`envs.md`](envs.md) § 5.4; [`jobs.md`](jobs.md) §§ 1.3, 4). So the line
runs from the person's shell. A view outside femkit names the file alone.
`study flow` shows each stage's outputs and their views. `case show` names
each of a case's stages and its state.

## 9. On the page

The Runs workspace draws one job of `study flow`'s graph at a time, with
the one graph element, the run layer's facts laid over it
([`web.md`](web.md) § 2.4; [ADR 0032](../decisions/0032-one-job-per-case.md)
decision 8). The job is chosen in its header, by one case choice: the
study's geometry job and each case's job, named as its box is
([`web.md`](web.md) § 7.6), each with its state's word. The drawing shows
the job's stages alone, each colored by
its block word. A stage of another job that it reads is drawn once, at the
input it feeds, as where that input comes from. Pressing it chooses that
job. The first stage that each of its axis values changes (§ 3) shows that
value. Its solve shows the loop's axes, and how many sets it runs. There is
never a card for each set. Two jobs are never in one drawing, and a case's
chain is never repeated. The ranks or threads a stage runs on are never
drawn, since they are its job's resources.

Selecting a stage shows its kind, its design facts, a solve's and a mesh
stage's outcomes among them (§ 3), its tool's contract (its inputs and
outputs and their types, its program and check), its folder and files with
their views, its run's log and the monitor's readings. Its actions are its
state's next steps ([`jobs.md`](jobs.md) § 5.5). A stage's record is the
one relation between the two drawings. Selecting a stage marks the
parts it names. Selecting a part marks the stages that name it, and chooses
the first job holding one. Opening a stage opens, as text, the parts it is
made from, in the page's text editor
([ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md)).
Not built yet: a stage's program, check, log or the monitor's readings in
what it shows:
its node carries none of them yet (plan § 4, G).

## 10. A change's impact — `femkit/workflow/impact.py` and `femkit/jobs/study.py`

When the person saves a file in the page's text editor, femkit compares two
sides of the project. One is the project as it is: the opened project, as
the invocation opened it ([`projects.md`](projects.md) § 6). The other is
the project as it would be with the new text, built in memory by the
projects domain from that side's own bytes, with that one file's text in
place of the file's. No file
is read again for it, and it is never held in the invocation's context. So
nothing else the invocation reads takes it for the project as it is. The
two sides are compared by these comparisons. Each comparison is its
owner's, and reads only what its owner declares. The comparisons that read
no run lie in `workflow/impact.py`. `project save` reads both layers, so it
lies in the run layer's `jobs/study.py`: it calls them, and says each line
with the run facts it reads — a built geometry's promise, which engines a
study's run folders hold stages of, whether a replaced stage's finished run
is no longer used, and the jobs going — each through the opened run folder
([`jobs.md`](jobs.md) § 1; [`framework.md`](framework.md) § 7.1):

| comparison | owner | says |
|---|---|---|
| the file | the part's schema, through the projects domain ([`projects.md`](projects.md) § 6) | whether it loads; where not, its file, key and reason |
| the project's findings | `project check` on both (§ 7; [`models.md`](models.md) § 11.2) | each finding new and each resolved, by its code, file and key. A broken promise is among them: a group the contract no longer promises, which a physics, a recipe, an observables part or an assignment names, or a script reads; or a definition a script reads that no longer exists, `no-such-definition` at the script's line ([`translation.md`](translation.md) § 9) |
| a built geometry's promise | each finished geometry stage's `groups.json` ([`geometry.md`](geometry.md) § 5) | a group the contract now promises that a built geometry does not hold |
| each study's cases | the cases rule that `study prep` follows ([`models.md`](models.md) § 5.3) | the cases no longer made, and the new ones: made after the change and not before, and not written yet, so `study prep` writes them. A case it wrote before is kept, as when a fix lets the study make its cases again |
| each study's workflow | the graph on both (§ 3), for each engine whose stages the study has, with no machine | the stages whose record changes: they are made anew, and their finished runs are no longer used. The stages made impossible: an input that no stage writes (§ 2.2). The stages no longer needed. Where the stages cannot form on either side, why, by the one reason deriving gives (§ 3), and no stage compared |
| the jobs going | each job folder, read once by the one test of a job going: its newest start and that start's end record or cut-off record ([`jobs.md`](jobs.md) § 5.1) | a job still going that runs a stage the change makes anew. It runs on with what it was given, and its result serves no case of the changed study |

- **Explicit, never inferred.** Each comparison reads the declared inputs
  alone: a contract's `[inputs.files]`, `[groups]` and `[outputs]`, the parts'
  `ref` annotations, the stage kinds' typed ports, the routes and their
  meshers' and converters' `reads`, and the cases' records. It never reads
  a rule from a name, a file's place or a convention. A comparison joins
  this table only with its owner's declaration. The values a stage's
  scripts read are found from their code by the one static reader, so a
  read it missed fails at once ([`translation.md`](translation.md) § 9).
- **Shown first, decided by the person.** `project save`'s plan shows every
  line, each a finding of its severity with its next step, marked on both
  drawings ([`web.md`](web.md) § 2.4). The file is the person's, so a save
  is never refused for what its text says, and nothing it changes goes
  unsaid. A file changed since the page opened it is refused,
  `file-changed` ([`projects.md`](projects.md) § 7). Each line's code says
  its comparison:
  - `resolved`, and a finding's own code;
  - `promise-not-held`;
  - `cases-no-longer-made`, `cases-new`, `cases-not-made` and
    `cases-wait`;
  - `made-anew`: an old stage paired with its new one by kind, engine and
    a case point they share, naming each entry of what they are made from
    that differs, in the person's words (§ 4);
  - `made-impossible`;
  - `no-longer-needed`;
  - `not-compared`, where a study's stages cannot form before or after the
    change: the one reason deriving gives, and no stage compared, so none
    reads made anew or no longer needed;
  - `job-going`, with `job cancel` of the job's folder its next step;
  - `computed-again`.

  A line's subject is the part or stage address it is about, so both
  drawings mark it.
- **Quick.** It runs no tool: no script, no mesher, no solver, and no
  function of `definitions.py`. It takes the computed values as they are
  kept, and names those the change will compute again
  ([`models.md`](models.md) § 3). It reads no run but the records the
  comparisons name.
- An edit made in the person's own editor has no "before" that femkit saw.
  `project check` shows its findings, and `study flow` each stage's state.

## 11. Where each piece lives

What of each is not built yet is said once, in the section that owns it.

| piece | module |
|---|---|
| phases, stage kinds, artifacts | `femkit/data/stages.toml`, `femkit/data/artifacts.toml`; `femkit/definitions/stages.py` (§§ 2.1, 2.2) |
| each engine's route | its declaration ([`definitions.md`](definitions.md) § 4; [`translation.md`](translation.md) § 6.4). One function of `definitions/meshers.py` reads it, which the graph and folder writing call (§ 2) |
| meshers and converters | `femkit/data/meshers/`, `femkit/data/converters/`; `femkit/definitions/meshers.py`. An engine's route names them ([`mesh.md`](mesh.md) §§ 1, 3; § 2.3) |
| output translators | the person's own, a part kind of the project's, `translators/<t>/`, each declaring the form it gives in its `translator.toml`: its schema, its check and the chain from `form/nodes`, `femkit/models/translators.py`; its script's check, `femkit/models/defs.py`; its runner, `femkit/programs/runners/translating.py`. femkit's own, `femkit/data/translators/`, are not built yet (plan § 4, T, *Open*) (§§ 2.2, 2.4) |
| the graph | `femkit/workflow/graph.py`: the stages and their boxes, the study's jobs. It also holds where each axis enters, and which axes make cases and which a loop (§ 3) |
| the record | `femkit/workflow/identity.py`: what a stage is made from, and its documents' builders (§ 4) |
| what holds a stage back | `computed/<study>/held_back.json`, written by prep (§ 6) |
| commands | `femkit/workflow/operations.py`, `requests.py`: `case list`, the design layer alone. `study prep`, `study flow`, `case show` and `project save`, which read both layers, lie in the run layer's `femkit/jobs/study.py`, calling the models domain's cases, the design layer's stages, and the run layer's preparation and its one function of a job's next steps ([`jobs.md`](jobs.md) § 1.2; [`framework.md`](framework.md) § 7.1). `project check` and `project graph` are the models domain's, and `project check`'s verb lies beside its request in projects |
| what a command on one study's stages chooses: the engine that solves it, refused one way where none is named, and the stages in that engine; the machine whose run folder holds them is the run layer's | `femkit/workflow/chosen.py`, which `study prep`, `study flow`, `result show` and `result compare` share; the machine, `femkit/jobs/prepare.py` (`machine`, `choose`); the operations module serves the surfaces alone ([`api.md`](api.md) § 2) |
| a change's impact | the comparisons that read no run, `femkit/workflow/impact.py`; `project save`, which says each line with the run facts it reads, `femkit/jobs/study.py` (§ 10) |
| the stage programs | femkit's own, beside the person's script, each an entry of `programs.toml` by its path ([`jobs.md`](jobs.md) § 1.1). The stage programs and the modules they share lie in `femkit/programs/stages/` ([`framework.md`](framework.md) § 1). The observe program and the translators' runner lie in `femkit/programs/runners/`, with the modules they share with the definitions' program. Each engine's conversions and its parser lie in its package ([`translation.md`](translation.md) § 11). The main loop and the tables' layout of an engine whose input is a program lie in femkit's one program package, and the reporting module in `femkit/programs/engines/` ([`translation.md`](translation.md) § 12.4) |
| geometry's | `femkit/geometry/steps.py`: `built` and `unheld`, what a built geometry holds; and `handed`, the groups a converter keeps, by their dimension |
| folder writing, jobs, where each tool runs, a stage's and a job's state | the run layer: [`jobs.md`](jobs.md) |
