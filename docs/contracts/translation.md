# Translation — from your files to each engine's instructions

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** how `study prep`, through the match, turns your
engine-neutral files into one engine's input, and how each engine's run
and results are read back. This contract decides:

- the four parts of that work, and the steps by which prep applies them;
- an engine's folder, its file names, and the one loader every reader
  takes an engine from;
- the naming rules: map keys and their one declaration, choices, levels
  and reserved names;
- the outcome of each line you wrote: written, `unsupported` or
  `customized`;
- the map: its files, its rows, its fixed lines and defaults, and
  `engine.toml`;
- the grammar: the writer input and how it holds a case's loop; the form
  the grammar returns; the order of the input; and how femkit renders and
  checks the form;
- how every map is held complete;
- what your scripts read, `defs`, and the names femkit offers while you
  edit;
- an engine's files, and how the mechanism is extended;
- femkit's one program package, shared by every engine whose input is a
  program: its tables, its main loop, the module call, the run's messages,
  and its reading pass, status and read;
- each engine's parser: its four functions, its reading of a run, the
  run-status record, the read into the standard form and the one generic
  test;
- what each engine was measured to do with its input, its log and its
  results, and femkit's library for NGSolve.

Other documents decide these:

- your definitions, and how they are computed:
  [`models.md`](models.md) § 3;
- a study's steps and physics, and your own options of an engine:
  [`models.md`](models.md) §§ 4.5, 5.1;
- the match as the models' one applier of a map, and its report:
  [`models.md`](models.md) § 6.2;
- what prep does with each line's outcome: [`models.md`](models.md) § 7;
- customizations: [`models.md`](models.md) § 8;
- the refusals and their codes: [`models.md`](models.md) § 13;
- a material's property at a case: [`materials.md`](materials.md) § 6;
- where femkit's shipped files lie, and how the catalogue loads them:
  [`definitions.md`](definitions.md) §§ 1, 2;
- an engine's route, and how a case's loop runs:
  [`definitions.md`](definitions.md) § 4;
- the stage kinds, the artifact types, the meshers and converters, and a
  stage's record: [`workflow.md`](workflow.md) §§ 2, 4;
- each engine's route to the mesh, and the engine's mesh report:
  [`mesh.md`](mesh.md) § 3;
- a piece two groups share: [`geometry.md`](geometry.md) § 5.1;
- the programs' one zip and its command form, which environment a job
  uses, and a run of sets: [`jobs.md`](jobs.md) §§ 1.1, 1.3, 5.6;
- the project's layout: [`projects.md`](projects.md) § 4;
- the event logs' shape, and the one converter of units:
  [`core.md`](core.md) §§ 6, 11;
- the tiers of femkit's tests: [`testing.md`](testing.md) § 1.

## The short version

| rule | § |
|---|---|
| Four parts turn your files into an engine's input: the **keys** you write, each declared once; the **map**, what one engine does with each key; the **grammar**, which spells the input; and each line's **outcome** | 1 |
| Only the map decides: the match applies it, and the grammar puts each line where its row says, holding no rule of its own and refusing nothing | 1, 7.3 |
| femkit never judges whether your geometry, physics or materials are right, and whether a written line does what you meant stays yours | 1 |
| `study prep --engine E` applies `E`'s map to each case: the match finds each line's row, converts its value into the row's unit with the row's sign, and `E`'s grammar spells the input; `study match` is not built yet (plan § 4, T, slice 5) | 2 |
| Each step from one layer of prep to the next is declared data, applied by one generic program | 2 |
| Everything femkit declares of an engine lies in its folder, read by one loader, and where the engine runs is the run layer's | 3 |
| A **map key** names one row, and `keys.toml` declares each table of keys once, so a new key is data alone | 4 |
| A choice is the word as you write it, and a group's **level**, one of four words, is read from its dimension alone | 4 |
| Each line you wrote is **written**, **`unsupported`** with its reason, or **`customized`**, which is not built yet (plan § 4, M8) | 5 |
| A line the engine lacks holds back its solve alone, never prep; a value that cannot be converted is the one exception, and refuses the study's stages | 2, 5 |
| A line femkit's own science gives no meaning, such as a condition on a level its kind does not stand on, is an error of `project check`, and has no row | 5 |
| Your own options of an engine are no lines of the match: they are handed as written, placed after femkit's lines so yours win, and never judged | 5, 7.3, 7.7 |
| An engine's **map** is one file for each formulation it solves, holding its rows, its fixed lines, its defaults with why each holds, and the files a solve of it writes | 6.1, 6.3 |
| A **row** names the engine's section, its keyword or its word, its unit and its sign, or why the engine lacks the line | 6.2 |
| Every property's `body` row states what the engine is given where the property is unspecified | 6.2 |
| `engine.toml` states what holds for every formulation of the engine, never repeated in a map | 6.3, 6.4 |
| An engine takes lengths `scaled`, told the factor to metres, as Elmer does, or `drawn`, each metre read as your drawn unit, as NGSolve does | 6.4 |
| The **writer input** is the same set of facts for every engine: each value in its row's unit, with its sign and its origin, and each group by its name, never a region ID | 7.1 |
| A case's loop is one input for each set where the route says `femkit`, and one input holding every set where it says `engine` | 7.2 |
| The grammar is the parser's `write`, which is pure and returns the **form** of the input | 7.3, 7.4 |
| The input's sections come in their declared order, each holding the grammar's own entries and then its lines in the order the match gives them, or in the order of keys its input declares | 7.5 |
| femkit renders the form, each line's origin a comment directly above it, and checks the text it rendered, a failed check being femkit's defect | 7.6, 7.7 |
| Every map is held complete, when it loads and by `schema check`, and a map that fails its load is femkit's defect, never a refusal of yours | 8 |
| Whether a written line means what femkit's convention says is held by one real calculation per engine against an exact answer, never by a run tied to each row | 8 |
| Your scripts read your values by one import, `defs`, and a name read in a script that cannot read it is `read-not-here` | 9 |
| What a script reads is read from its code, and a stage is handed only those values | 9 |
| femkit builds one list of every name under `defs`, offered on the page, in your own editor and by `project defs` | 10 |
| An engine's files are listed once, and every extension is files, with no code path added for one engine, formulation or key | 11 |
| An engine whose input is a program runs femkit's one program package, never a program written for a case: its main loop solves the case's tables with the engine's library and one module for each formulation | 12 |
| The tables hold the case, its steps and physics, each value on its group in the section that says how the library applies it, and each set's entries that differ | 12.1 |
| The main loop reads the tables and the mesh once, solves each step from its physics' parts, and exports the fields, and for a loop the engine runs it solves each set in its own folder | 12.2 |
| One module for each formulation answers one call, `parts`, stating that formulation's weak form, and is never generated | 12.3 |
| The run's messages, written through femkit's reporting module, tell what the main loop did, as an engine's log does | 12.4 |
| The program package's reading pass, status and read are shared by every engine whose input is a program | 12.5 |
| Each engine has one **parser**, the only code that knows its formats, implementing one API: `write`, `progress`, `status` and `read` | 13.1 |
| What every parser shares is `parsing.py`'s, which applies no row of a map | 13.2 |
| A parser's reading of its run is one pass, which its status ends and the monitor runs | 13.3 |
| The **run-status record** and the **standard form**, `form/nodes`, are each one shape for every engine | 13.4, 13.5 |
| One generic test holds every parser to what it must expose | 13.6 |
| Every document crossing the boundary is defined once, in the standard library only, with a schema number | 13.7 |
| A solve that finished without converging is `finished`, with a warning | 13.8 |
| femkit never reads a field's values: a field reaches a result only through your script or a standard form | 13.8 |
| What the engine used is read from the engine, never echoed | 14.1 |
| What each engine does with femkit's input, its log and its results is measured, naming the tool and its version | 14.2, 14.4, 14.5 |
| femkit's library for NGSolve is one API, through which the main loop and every formulation's module build NGSolve's objects | 14.3 |
| Both engines drop a misspelt group name without a word, so femkit's checks hold every name to the mesh first | 14.6 |
| A body held at a potential holds every unknown of the body, each engine stating it its own way | 14.7 |

## 1. The four parts

```mermaid
flowchart LR
  files["your files<br/>(engine-neutral)"] -->|project check| keys["the keys"]
  keys --> case["the case's values<br/>(in SI)"]
  map["E's map<br/>a row for each key"] --> match
  case -->|"study prep --engine E"| match["the match (models)<br/>each line's row applied"]
  case -.->|"study match --engine E<br/>(not built yet)"| match
  match -->|"the writer input"| grammar["E's grammar<br/>parser.py, write"]
  grammar -->|"the form, rendered<br/>and checked by femkit"| input["E's input"]
  match --> outcome["each line's outcome<br/>the preview · prep's outcome"]
```

| part | what it is | form | where |
|---|---|---|---|
| **keys** | Everything you write that reaches an engine, each key declared once (§ 4). | Data. | The formulations, the property list and the schema of each part. |
| **map** | What one engine does with each key, at each level of group the key can stand on (§ 6). | Data. | `femkit/data/engines/<engine>/`. |
| **grammar** | How the engine's input is spelled (§ 7). | Code that decides nothing. | The engine's parser, `femkit/programs/engines/<engine>/parser.py`, its `write`. |
| **outcome** | Whether each line you wrote is written, or why it cannot be (§ 5). | A report. | The preview of each solve, and prep's outcome. |

The grammar spells:

- the engine's sections, their numbers and their links;
- the engine's quoting;
- the engine's comments.

For an engine whose input is a program, what it spells is the case's
tables, which femkit's one program package reads (§ 12).

#### Only the map decides

For each key, the map says whether its line is written, or why the engine
lacks it. It says which section the line goes in, and how the line is
spelled ([ADR 0034](../decisions/0034-the-translation-is-a-map.md)).

The match applies the map. It is the models domain's one applier of a map
([`models.md`](models.md) § 6.2). It finds each line's row, converts the
line's value into the row's unit, and hands it with the row's sign (§ 2).

The grammar puts each line where its row says. It holds no rule of its own
about what the engine takes, and it refuses nothing.

#### A named function where data cannot say it

Some lines need logic a table cannot hold, such as the mesh's folder as
Elmer names it. Such a row names a function of the engine's parser in its
`hook` field (§ 6.2), and the function spells the line.

- For an engine whose input is a program, a value its program builds as an
  object is built by the engine's library, from the section the row names
  (§ 12). No hook writes code for it
  ([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)).
- A field's formula needs no hook: the engine's syntax table spells it, as
  data (§ 6.4). The syntax table is not built yet (plan § 4, T, slice 4).

#### femkit does not judge what you set up

A map states facts about an engine's input: what the engine has a word or
a place for, and how it spells it. It never judges whether your geometry,
physics or materials are right
([ADR 0033](../decisions/0033-a-finding-is-a-fact.md)).

Whether a written line does what you meant, and what to do about a line
the engine lacks, stay yours
([ADR 0034](../decisions/0034-the-translation-is-a-map.md);
[`models.md`](models.md) § 7).

## 2. What `study match` and `study prep` do, step by step

#### The engine is always chosen before prep

`project check` holds your files to the keys femkit declares, and needs no
engine. Two commands apply the map of the engine `--engine` names:

- `study match STUDY --engine E` applies `E`'s map to every case of the
  study, and shows each line's outcome. It writes nothing
  ([`models.md`](models.md) § 6.2). It is not built yet (plan § 4, T,
  slice 5).
- `study prep STUDY --engine E` applies the same map, and writes `E`'s
  input for each solve.

Nothing predicts what an engine would do with a line its map does not
cover, because the map covers every line (§ 8).

#### What `study prep --engine E` does for each case

1. It resolves every value of the case: your definitions, the axes'
   values, and the materials at the case. femkit's one converter of units
   converts each into SI ([`core.md`](core.md) § 11).
2. It derives the case's stages from `E`'s route
   ([`definitions.md`](definitions.md) § 4).
3. The match finds the row of `E`'s map for each line of the case. It
   finds it by the line's map key, and by the level of the group the line
   stands on or by its choice (§§ 4, 6.1). Finding it by the form the line's
   value is written in too is not built yet (plan § 4, T, slice 4).
4. The match converts each value into the unit its row gives, and hands it
   with its row's sign. Where `E` takes lengths `drawn`, each metre in that
   unit is read as your drawn unit (§ 6.4). Converting the value of any
   line that has a row, an `unsupported` one's too, can refuse the study's
   stages, `Refused` · `unsupported`, in the two ways
   [`models.md`](models.md) § 7 names.
5. The grammar spells `E`'s input from the lines the match gives, its
   **writer input** (§ 7.1). It spells each value's sign in the engine's
   own way: Elmer's input as a negation in its syntax, NGSolve's tables as
   the negated number. The comment above each line names its value's
   origin and femkit's convention. femkit checks the text it wrote
   (§ 7.7).
6. It records each line's outcome in the solve's record (§ 5), and writes
   the values each stage's scripts read (§ 9).

#### How the match finds each line's row

The match gives each line of the case its outcome (§ 5) as below. A line
on no group, such as a constant or the step's kind, has no level to keep.
Two kinds of line are left out, with no outcome: a line whose row's `when`
does not hold, and a property unspecified in a body whose row's placeholder
is none (§ 6.2).

```mermaid
flowchart TD
    L["a line of the case"]
    K{"on a group of a level<br/>the route does not keep?"}
    R["its row of E's map: by its map key,<br/>and its group's level or its choice;<br/>by its form, not built yet"]
    W{"does the row's when<br/>hold for the case?"}
    N["no line"]
    X{"does the row say why<br/>E lacks the line?"}
    T{"does another line write the same<br/>keyword in the same section?"}
    U1["unsupported: its reason names<br/>the stage that drops the level"]
    U2["unsupported: the row's reason"]
    U3["unsupported, both lines:<br/>the reason names both"]
    OK["written: its value in the row's unit,<br/>with the row's sign"]
    L --> K
    K -->|"yes"| U1
    K -->|"no"| R --> W
    W -->|"no"| N
    W -->|"yes"| X
    X -->|"yes"| U2
    X -->|"no"| T
    T -->|"yes"| U3
    T -->|"no"| OK
```

#### The same mechanism at every layer of prep

Each step from one layer to the next is declared data, applied by one
generic program
([ADR 0034](../decisions/0034-the-translation-is-a-map.md) decision 2):

| from | to | declared in | applied by |
|---|---|---|---|
| your files | the case's values | the keys; your `[definitions]` ([`models.md`](models.md) § 3) | `project check`; prep's cases step ([`models.md`](models.md) § 5.3) |
| the study's structure | stages | the engine's route, in its `engine.toml` ([`definitions.md`](definitions.md) § 4); the stage kinds, `stages.toml` ([`workflow.md`](workflow.md) § 2) | prep's stages step |
| the mesh recipe | the mesher's own calls | the mesher's program, in its tool's terms, and your own options of that mesher, as written ([`mesh.md`](mesh.md) § 1) | the mesher's program ([`mesh.md`](mesh.md) § 3) |
| physics, materials and numerics | the engine's input | the engine's map | the match ([`models.md`](models.md) § 6.2), then the engine's grammar, `write` |
| your own options of the engine | the engine's input, as written | the study's table named after the engine ([`models.md`](models.md) § 5.1); its places, `engine.toml` (§ 6.4) | the match hands them on, and the grammar places them (§ 7) |
| the engine's result files | femkit's standard form | the standard form's declaration, in `artifacts.toml` | the engine's parser, `read` (§ 13.5) |
| the case's values | your scripts | the values each script reads (§ 9) | `defs` |

Two of these layers are code by nature. A mesher's program turns the
recipe into the mesher's own calls, and a parser's `read` turns the
engine's result files into femkit's standard form. `read` still states its
outcome as data, in the form's declaration.

## 3. Folders and file names

An engine's files, each with what it holds, are listed once, in § 11.
Where femkit's other shipped files lie is
[`definitions.md`](definitions.md) § 1's. Among them are:

- the formulations, which declare the keys (§ 4);
- the property list;
- the meshers' and the converters' files, which hold the levels each keeps
  ([`workflow.md`](workflow.md) § 2.3).

#### One engine, one folder, one loader

Everything femkit declares of an engine lies in its folder,
`femkit/data/engines/<engine>/`: its `engine.toml` (§ 6.4), and its map of
each formulation it solves (§ 6.1).

One loader, the catalogue's, reads the folder. Its `engine.toml` and its
maps are two types of the catalogue's one list, each read by its own model
([`definitions.md`](definitions.md) § 2.1). The loader returns one checked
engine (§ 8). Every reader of an engine takes it from that loader, the
match and prep's stages step among them. None reads the folder's files on
its own.

#### A name is what you type

- `--engine elmer` names `engines/elmer/`.
- `formulation = "electrostatics"` names `formulations/electrostatics.toml`
  and `engines/elmer/formulations/electrostatics.toml`.
- An engine's data folder and its code folder carry the engine's name.

#### Where an engine runs is the run layer's

The run layer's one table names each engine's family of environments, and
the load check refuses an engine it gives none (§ 8). Which environment of
the family a job uses is [`jobs.md`](jobs.md) § 1.3's
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)).
No file of the engine's folder names an environment
([`definitions.md`](definitions.md) § 1), and no environment's file names
the engine ([`envs.md`](envs.md) § 3.2).

#### Each kind of content in one place

- A key is declared where femkit declares it (§ 4).
- What one engine does with a key lies in `femkit/data/engines/<engine>/`.
- How a tool is installed lies in `femkit/data/environments/`.
- How the engine's input is spelled lies in its `parser.py`.
- How the tables of an engine whose input is a program are laid out lies in
  femkit's one program package (§ 12).

#### The shape of each file is its schema model's

The fields of a row and the tables of a map key are closed lists of the one
schema model of a map, which the definitions domain loads
([`definitions.md`](definitions.md) § 2.1). No other file lists them. The
declaration of the keys (§ 4) holds an entry for each of those tables, and
loading refuses it where it leaves one out or names another
([ADR 0034](../decisions/0034-the-translation-is-a-map.md) decision 8).

Two closed lists are shared with femkit's programs, which cannot read that
model:

- a group's levels (§ 4);
- what a section is written for (§ 6.4).

Each is held once in femkit's programs, where its section says, and the
schema model reads each there.

## 4. Naming rules

#### A map key

A **map key** names one row of a map: `<table>.<name>[.<parameter>]`. Its
first part, the table, says where you write the line:

| table | what you write there | map keys |
|---|---|---|
| `constants` | nothing: a formulation's constants, which femkit gives every engine | `constants.vacuum_permittivity` |
| `properties` | a property of a material | `properties.relative_permittivity` |
| `conditions` | a condition's `kind` and its parameters, in a physics | `conditions.potential.value`; `conditions.insulating`, a kind with no parameter |
| `sources` | a source's `kind` and its parameters, in a physics | `sources.charge_density.value` |
| `meaning` | what a dimension means, in a physics | `meaning` |
| `conventions` | a convention the formulation asks for, in a physics | `conventions.phasor` |
| `steps` | a step's `kind`, in a study | `steps.kind` |
| `numerics` | the element and the solver, in a study | `numerics.element`, `numerics.solver.kind`, `numerics.solver.tolerance` |
| `femkit` | nothing: a value femkit hands the engine itself | `femkit.mesh`, `femkit.scaling`, `femkit.results`, `femkit.report`, `femkit.order`, `femkit.shapes` |

- A name is lowercase ASCII in `snake_case`: the name femkit declares the
  key by.
- A map key names a row, never a place in your files. A message about a
  line of yours names it by its origin, the file and key you wrote it in
  ([`projects.md`](projects.md) § 5):
  `physics:electrostatics:conditions.right.value`. A message about a row
  names its map key.

#### The keys are declared once, as data

`femkit/data/keys.toml` declares each table of map keys. The tables are
the closed list the map's schema model holds (§ 3). For each table,
`keys.toml` declares:

- where its keys are declared, one of these:
  - a field of each formulation, such as the properties it reads, by
    their names in the property list;
  - a part's schema;
  - `keys.toml` itself, for femkit's own values;
- how a key of it stands, any of these together:
  - on a group;
  - with choices;
  - with parameters;
- where its rows lie: each formulation's map, or `engine.toml`.

`schema docs` renders its model, `KeyTable`, on its format page
([`definitions.md`](definitions.md) § 2.3). These read it:

- the match;
- the writer input;
- the load check (§ 8);
- the names under `defs` (§ 10).

No module writes a key's name, so a new key is data alone (§ 11). Only
femkit's own values, which femkit computes for each solve, are paired with
their keys where the match makes them.

**femkit's own values.** An engine has a row of each of femkit's own
values it takes, in its `engine.toml` (§ 6.4). femkit hands each one the
engine has a row of and the case has:

- the mesh's file or folder, by the name the solve's run reads it by;
- the coordinates' scaling, from your drawn unit to metres;
- the results' files, each as `artifacts.toml` declares it;
- the mesh's report, for an engine whose library reads each group's
  regions from it, as NGSolve's does ([`geometry.md`](geometry.md) § 5.1);
- the geometry order of the case's mesh;
- the geometry's shapes' file, where the route gives the shapes, from
  which NGSolve's library bends its mesh to that order (§ 14.3).

#### Choices

A key whose value is one of a list of words has a row for each word.

- A choice is the word exactly as you write it: `"per unit depth"`,
  `"direct"`.
- A choice made of two keys joins their values with `/`, in the order the
  key's table states them. `numerics.element`'s `"lagrange/1"` is the
  family `lagrange` at degree 1.
- `"*"` stands for every choice that no other row of the key names. It lets
  a map cover an open list, such as every degree.

#### Levels

A group's **level** is how many dimensions it lies below its component's
frame:

| level | in 3-D | in 2-D |
|---|---|---|
| `body` | a volume | a surface |
| `boundary` | a surface | a curve |
| `two_below` | a curve | a point |
| `three_below` | a point | — |

- A level is read from the group's declared dimension. It says nothing
  about where the group lies.
- A dimension the frame holds no group of, below 0 or above the frame's,
  has no level. The component's own finding names it
  ([`geometry.md`](geometry.md) § 3).
- Meshers, converters and maps name levels by these four words alone. So
  does a formulation, for the levels each of its condition and source kinds
  stands on, its `levels` ([`models.md`](models.md) § 4.3).
- "Level" names this list and nothing else. What a section of an engine's
  input is written for is another list (§ 6.4).

**The four words are held once**, beside the one reader of a group's level
from its dimension, in the stage programs' documents module,
`femkit/programs/documents.py`. femkit's programs and its own process share
it ([`framework.md`](framework.md) § 5). These read them there:

- the map's schema model;
- the meshers' and the converters' `keeps`;
- the formulations' `levels`;
- the match;
- the grammar.

**A message calls a group** by its level, a body or a face, and below that
by its own dimension, an edge or a point. These words lie beside the
levels, and every finding and every reason the match gives reads them.

#### A line's outcome

A line's **outcome** is one of § 5's. "Result" is kept for how a run
ended.

#### Reserved names

- A level and `"*"` are never a key's parameter or a choice.
- The names femkit gives under `defs` (§ 9) are never the name of one of
  your definitions. `project check` says so at the definition,
  `reserved-name`, the code it gives a physics named as a step's own entry
  (below).
- The keys the tables' layout gives a step, `kind`, `physics`,
  `takes_from` and `numerics` (§ 12.1), are never the name of a physics:
  each physics stands beside them under its step. `project check` says so
  at the study's step that names the physics, `steps.<step>.physics`,
  `reserved-name`. It says so whatever engine solves the study, since the
  layout is femkit's one program package's.

## 5. Outcomes

Each line you wrote has one of these outcomes:

| outcome | what it means | what you see |
|---|---|---|
| written | The engine's map has a row that writes the line: its section, its keyword or its word, its unit and its sign. | The line and its origin, in the preview. |
| `unsupported` | The line cannot be written, so its solve is held back. | The reason, in the preview and prep's outcome. |
| `customized` | A customization covers the line; customizations are not built yet (plan § 4, M8). | The customization, in the preview. |

A line is `unsupported` in two ways:

- the engine's map has a row saying why the engine lacks the line, in the
  engine's own plain words (§ 6.2);
- femkit cannot hand the line to the engine: a line on a level the route
  does not keep, or two lines on one keyword (below).

**A line the engine lacks holds back its solve alone, never prep**
([ADR 0034](../decisions/0034-the-translation-is-a-map.md) decisions 4 and
6). Converting a value is the one exception (§ 2, step 4). What prep does
with each outcome is [`models.md`](models.md) § 7's.

**The translation gives no notice.** What is reported after prep is a
validation's, where you add one to a study. A validation reports notices,
never findings ([`validation.md`](validation.md) § 5). Validations are not
built yet (plan § 4, H).

#### A line femkit's own science gives no meaning is no row

A condition or a source kind on a group of a level its formulation does
not declare, such as an insulating body or a charge density on a face,
means nothing in any engine. It is a mistake in your files: an error of
`project check`, `wrong-level`, which refuses the study's prep
([`models.md`](models.md) §§ 4.3, 5.1). So no map holds a row for it, and
`unsupported` never stands for it
([ADR 0034](../decisions/0034-the-translation-is-a-map.md)).

An element family that cannot build the space of the formulation's unknown
is the same, `wrong-element` ([`models.md`](models.md) § 6.4).

#### Each line's outcome is in its solve's record

A solve's record holds each line of its writer input, its `unsupported`
lines too, each with its origin and its row ([`models.md`](models.md)
§ 9.4). A held-back solve has no folder, so the study's
`held_back.json` keeps that record ([`workflow.md`](workflow.md) § 6).
`case show` and the page read the outcomes there, and say them beside the
stage: each line the engine lacks ([`models.md`](models.md) § 10.1).

#### A level the route does not keep

Each mesher and each converter declares the levels of group it keeps in
each frame, its `keeps` ([`workflow.md`](workflow.md) § 2.3). What each
keeps is [`mesh.md`](mesh.md) § 3's.

- An engine's route keeps, in a frame, the levels that every stage of it
  keeps there.
- A line on a group of any other level is `unsupported`, and its reason
  names the stage that drops the level. No row repeats this.
- A map has a row at each level its key may stand on that some route of
  its engine keeps in some frame (§ 8).

#### A piece two groups share

Which groups share a piece is known only once the geometry is built, so it
is no line's outcome at prep. What each converter keeps of such a piece,
its `keeps_shared`, and the two checks that can stop a run on such a
piece, are
[`geometry.md`](geometry.md) § 5.1's.

#### Two lines on one keyword

Two rows may name one keyword: Elmer's `normal_flux` and `surface_charge`
both write `Surface Charge Density`. A group carries one condition, so the
two never meet in one section. Two sources on one body can meet there.

The match finds two lines writing one keyword in one section. It gives
both lines `unsupported`, and the reason names both: the engine's input
holds one value there. The grammar never sees them.

#### An engine that does not solve the formulation

`engine.toml` lists the formulations the engine solves (§ 6.4). An engine
that does not solve a study's formulation is not among the engines that can
solve the study, which `project check` shows. `study prep --engine` refuses
it, as it refuses an engine whose route cannot make the study's mesh
([`models.md`](models.md) § 6.5). Holding an engine to the formulations it
lists is not built yet (plan § 4, T).

#### Lines of your own

Your own options of an engine ([`models.md`](models.md) § 5.1) are no keys
of femkit's, and have no row. So they are no line of the match, and have
no outcome.

- The match hands them to the grammar as written, in the writer input's
  `options`, and the grammar places them (§ 7).
- The preview shows each with its origin, its key in your study.

A customization is no key either. How it reaches the engine's input is
[`models.md`](models.md) § 8's.

## 6. The map

### 6.1 One file per formulation per engine

`engines/<engine>/formulations/<formulation>.toml` holds:

- a row for every key of the formulation, and of `meaning`, `conventions`,
  `steps` and `numerics`, at the levels and choices § 8 holds it to;
- `fixed`: each line that every input of this formulation states, whatever
  you wrote;
- `[defaults]`: each value the engine reads that no file of yours states,
  with why it holds;
- `writes`: the files a solve of it writes, by their artifact type
  ([`workflow.md`](workflow.md) § 2.2).

Its rows stand as below. § 8 says which levels and choices these are.

- A key that stands on a group has a row for each level it may stand on
  that the engine's routes keep.
- A key with choices has a row for each choice that can be built.
- Any other key has one row, its own table.

### 6.2 A row

| field | holds | required |
|---|---|---|
| `section` | The section of the engine's input the line goes in, one of its input's sections (§ 6.4). | On every row but one the engine lacks. |
| `keyword` | The engine's keyword: for NGSolve, the key in its section, such as `value`. | Where the line spells a value or a word. |
| `word` | The engine's own word for a choice, written as the engine writes its words. | For a choice the engine spells as a word. |
| `sign` | `1`, or `-1` where the engine's keyword takes femkit's value negated. | With `keyword` and a value. |
| `unit` | The unit the keyword takes, into which femkit converts the value. | With `keyword` and a value. |
| `when` | The choice of another key that this row needs: `{ "numerics.solver.kind" = "iterative" }`. | Optional. |
| `forms` | For each form a value may be written in, its own `hook` or its own `lacks` (below); the field is not built yet (plan § 4, T, slice 4). | Where the key takes such forms. |
| `lacks` | Why the engine lacks the line, in the engine's own plain words, in one sentence. | On a row the engine lacks, and on no other. |
| `unspecified` | On a property's `body` row, the placeholder the engine is given where the property is unspecified (below). | On every property's `body` row. |
| `hook` | The name of the parser's function that spells the line. | Where data cannot spell it. |

**A row's value** is the value you wrote, converted into its `unit` and
multiplied by its `sign`.

- A row of a key that has no value, such as `conditions.insulating`, writes
  its section alone, naming its group.
- A row whose `when` does not hold for the case writes nothing, and is no
  line of the case.

**Where its section stands.** The grammar places a row's section for the
line's step, physics and group. Elmer numbers it: `Boundary Condition 2`.
NGSolve's tables name it by its step, its physics and its group,
`steps.potential.electrostatics.fixed.left`, and its own name says how
femkit's library applies the value (§ 14.3).

**`lacks`** says that the engine's input has no way to state the line, or
that femkit does not write the way it has yet. A row with `lacks` writes
nothing, and its line is `unsupported` (§ 5).

**`forms`** is for a value you may write as a field's formula or as data
([`models.md`](models.md) § 3), and for a material's data given as a table
or a model ([`materials.md`](materials.md) § 3). Each such form takes its
own `hook`, or its own `lacks` where the engine lacks it.

**`unspecified`, a property's placeholder.** In a body where the physics
reads no property, such as a body held at a potential, each property is
unspecified ([`models.md`](models.md) § 4.3;
[`materials.md`](materials.md) § 6). The property's `body` row says what
the engine is given there:

- `{ value, why }`: the value, written in the row's section and unit for
  that body alone and marked unspecified where it stands, and why the
  engine's input needs it there;
- `{ none = true, why }`, where the engine's input needs none.

No answer depends on it. It is stated always, ready before any study needs
it.

### 6.3 Fixed lines and defaults

- **A fixed line** is data with its reason: `{ section, keyword, value,
  why }`, or `word` in place of `value` for the engine's own word. It may
  carry `when`, where it holds for one choice alone. The grammar spells its
  value as it spells every value. Its reason is written above its line, as
  a default's is.
- **A default** is a row with a value and a reason:
  `{ section, keyword, value, why }`, or `word` in place of `value`. It may
  carry `when`. The preview shows it as a default, with its reason.
- What holds for every formulation of the engine lies in `engine.toml`. It
  is never repeated in each formulation's map.

### 6.4 `engine.toml`

`engine.toml` states what holds for every formulation of the engine:

- `[parser]`: `path`, its parser's path in `programs.toml`. For an engine
  whose input is a program, `solve` is its solve entry's path in
  `programs.toml`, which runs the program package's main loop (§ 12.2).
  Where its read runs is the run layer's table's, as every tool's is
  (§ 3).
- `units`: the engine's unit for each base dimension.
- `lengths`: how it takes lengths (below).
- `syntax`: the engine's syntax table for a field's formula. It holds its
  spelling of each operator, each function, `pi` and each coordinate, and
  the line that names the coordinates a formula reads. The one speller of a
  formula, `femkit/programs/engines/form.py`, spells by it
  ([`core.md`](core.md) § 11.1). It is not built yet (plan § 4, T,
  slice 4).
- `sections`: the closed list of its input's sections, in the order the
  input holds them, each with what it is written for (below).
- `states` and `forbids`: what every input states, and what no input
  states. femkit's check of the rendered input holds both (§ 7.7).
- `formulations`: the formulations it solves.
- `options`: the help line of the study's table named after the engine,
  where it takes options of your own ([`models.md`](models.md) § 5.1). An
  engine whose input is a file takes them in its `sections`.
- `calls`: for an engine whose input is a program, each call of its
  library that takes options of your own, with what it calls: NGSolve's
  `space`, `bilinearform`, `linearform` and `inverse` (§ 12.1). Its library
  names them again, since a run reads no definition
  ([`framework.md`](framework.md) § 5). Loading refuses `calls` of an
  engine whose input is a file.
- `[route]`: its route, how the phases become its stages. How it is
  declared is [`definitions.md`](definitions.md) § 4's, its one owner. The
  levels it keeps follow from its stages (§ 5).
- `fixed` and `[defaults]`: the fixed lines and defaults of every
  formulation (§ 6.3).
- `[femkit]`: the row of each of femkit's own values it takes (§ 4).

**How it takes lengths**, `lengths`, is one of two words:

- `scaled`: the mesh goes in your drawn unit, and the engine is told the
  factor to metres, as Elmer's `Coordinate Scaling`. Each value goes in its
  row's unit.
- `drawn`: every value goes in its row's unit, with each metre in that unit
  read as your drawn unit, and nothing is rescaled. NGSolve takes lengths
  so: F/mm where you draw in mm, C/mm^2 for C/m^2, V as it is. A value whose
  row states no unit goes in the engine's base units, with your drawn unit
  as their length.

One function re-expresses a unit's metres in your drawn unit,
`Units.with_length` ([`core.md`](core.md) § 11). Either way, the
coordinates' scaling, `femkit.scaling`, is the factor from your drawn unit
to metres.

**What a section is written for** is one of four words: the case, each
step, each physics or each group. The grammar writes a section once for
each of what it is written for: Elmer's `Simulation` once for the case, its
`Boundary Condition` once for each group that has one.

- The four words are one closed list, held once with the form of an
  engine's input, `femkit/programs/engines/form.py` (§ 7.4). The map's
  schema model and the tables' layout read it there. It is never called a
  level, which is a group's (§ 4).
- For an engine whose input is a program, its sections, each with what it
  is written for, have one home: the tables' layout of femkit's program
  package (§ 12). No `engine.toml` lists them, and the loader reads that
  layout to check each row's section.

### 6.5 An example

Elmer's map of electrostatics, in part:

```toml
# femkit/data/engines/elmer/formulations/electrostatics.toml
schema = 1
writes = ["solve/elmer-vtu"]
fixed = [
  { section = "solver", keyword = "Equation", value = "Electrostatics", why = "Elmer's electrostatics solver" },
  { section = "solver", keyword = "Procedure", value = ["StatElecSolve", "StatElecSolver"], why = "the module and routine of that solver" },
  { section = "solver", keyword = "Variable", value = "Potential", why = "the field it solves for, the potential" },
]

[properties.relative_permittivity]
boundary = { lacks = "Elmer reads a material on a body alone" }

[properties.relative_permittivity.body]
section = "material"
keyword = "Relative Permittivity"
sign = 1
unit = "1"
unspecified = { value = 1, why = "Elmer's electrostatics solver stops on a body whose material holds no permittivity, a held one too; no answer depends on it" }

[conditions.potential.value]
boundary = { section = "boundary_condition", keyword = "Potential", sign = 1, unit = "V" }
body = { section = "body_force", keyword = "Potential", sign = 1, unit = "V" }

[conditions.surface_charge.value]
boundary = { section = "boundary_condition", keyword = "Surface Charge Density", sign = 1, unit = "C/m^2" }

[sources.charge_density.value]
body = { section = "body_force", keyword = "Charge Density", sign = 1, unit = "C/m^3" }

[meaning]
"per unit depth" = { section = "simulation", keyword = "Coordinate System", word = "Cartesian" }

[numerics.solver.kind]
direct = { section = "solver", keyword = "Linear System Solver", word = "Direct" }
iterative = { section = "solver", keyword = "Linear System Solver", word = "Iterative" }

[defaults]
direct_method = { section = "solver", keyword = "Linear System Direct Method", word = "MUMPS", when = { "numerics.solver.kind" = "direct" }, why = "the direct solver that runs on one rank and on several" }
iterative_method = { section = "solver", keyword = "Linear System Iterative Method", word = "CG", when = { "numerics.solver.kind" = "iterative" }, why = "conjugate gradients, for the symmetric positive system electrostatics gives" }
```

- Each kind has a row at each level it stands on, and at no other: the
  potential on a face and on a body, a surface charge on a face, a charge
  density in a body ([`models.md`](models.md) § 4.3).
- The property's `body` row states its placeholder, which a body held at a
  potential is given. Without it, Elmer stops.
- A material on a face is a row Elmer lacks. Its `lacks` says Elmer reads a
  material on a body alone, and a solve with one is held back with that
  reason.

## 7. The grammar

The grammar is the engine's parser's `write` (§ 13.1), also called "the
input writer". It spells the lines the match gives for a
case, its **writer input** (§ 7.1). It returns the **form** of the
engine's input (§ 7.4). femkit renders the form as text (§ 7.6) and
checks that text (§ 7.7). Prep's stages step runs all three in its plan,
once for each input it would write, and nowhere else
([`models.md`](models.md) § 9.3).

```mermaid
flowchart LR
  match["the match<br/>each line's row applied"] -->|"the writer input"| write["the grammar<br/>the parser's write"]
  write -->|"the form"| render["femkit's renderer"]
  render -->|"the text, and femkit's list of its lines"| check["femkit's check"]
  check -->|"the text it read"| plan["prep's plan<br/>apply writes that text"]
```

### 7.1 The writer input

The writer input is one fixed set of facts, the same for every engine,
`form.WriterInput` ([ADR 0027](../decisions/0027-the-translation.md)
decision 4). The match builds it from the case and the engine's map
([`models.md`](models.md) § 6.2).

- Every value is **in its row's unit, with its row's sign**. femkit's one
  converter of units converts it ([`core.md`](core.md) § 11), as the
  engine's `lengths` says (§ 6.4).
- Each value is a **parameter** with its **row** and its **origin**. The
  origin is the address of the field that states it and, where that field
  names a definition, the definition's:
  `physics:electrostatics:conditions.right.value` from
  `project:definitions.bias`.
- A parameter no field states has the engine's declared default as its
  origin, with why the default holds.
- An origin's words and a default's reason are femkit's sentences. The
  input carries them above each line, and the solve's writer input holds
  neither ([`workflow.md`](workflow.md) § 4).

What an engine cannot use, it leaves unread. That is never a branch of the
framework.

| it holds | what |
|---|---|
| the case | Every value of the case that the physics, the materials and the numerics name, converted. |
| the steps | The steps the solve solves, in their order, each with its kind and its physics. |
| the materials | Each assigned group's properties, taken at the case. |
| the conditions and sources | Each condition and source the physics states, in femkit's convention. |
| the rows | Each line's row, as the match found it. |
| the fixed lines | Each line the engine's map writes whatever the case states, with its reason (§ 6.3). |
| the groups | Each group the physics and the assignment name, with its dimension and its level. |
| the numerics | The element's family and its degree, and the linear solver's kind and its tolerance. |
| the engine's own options | Each option the study states in its table named after the engine. |
| the mesh | The name the solve's run reads its mesh by, with the mesh's geometry order. |
| what it writes | Each artifact type the engine's map says a solve of the formulation writes, with its file. |
| the engine's defaults | Each parameter its input reads that no field states, with its declared default and why it holds (§ 6.3). |
| the engine's syntax | Its syntax table for a field's formula, which is not built yet (plan § 4, T, slice 4). |

**The case.** Every value of `case.json` ([`models.md`](models.md) § 5.3)
that the physics, the materials and the numerics name is handed, converted
([ADR 0032](../decisions/0032-one-job-per-case.md) decision 1).

- Each is taken at the set of its loop the input is written for, or at
  each set (§ 7.2).
- Its dimension's meaning is handed with the row of its choice.
- A field's formula is handed as its tree, converted by the core, with its
  operators ([`core.md`](core.md) § 11.1).
- Data is handed as a reference to its file, with the factors from its
  unit and its coordinates' units to the engine's, and, where the engine's
  reader takes another form, with the data itself
  ([`models.md`](models.md) § 3.7). The reference names the file by its
  name in the solve's folder, where it is copied as an input.
- The component's frame is handed with **the coordinates' scaling**, the
  factor from the frame's unit to metres. It is one converted value, its
  origin the frame's `unit`, since the engine's mesh is in the frame's
  unit. Elmer is told it, and NGSolve writes its exported coordinates by it
  (§§ 6.4, 12.5).

**The steps.** The steps are a list in their order. Each step is handed by
its name, with its kind and its physics, a list, each physics by its name
with its formulation ([`models.md`](models.md) §§ 4.5, 5.1). NGSolve's
tables are keyed by the two names, `[steps.<step>.<physics>]` (§ 12.1).
Elmer's input reads each step's kind alone.

**The materials.** Each property is handed by its name in the property
list, converted by the rule above ([`materials.md`](materials.md) § 6).

- Its origin names the dataset, femkit's property and the engine's
  translation:
  `material:dielectric_2, its dataset demo_value: relative_permittivity = value (femkit); Relative Permittivity = value (elmer)`.
- A property whose dataset is no single value takes the hook its row's
  `forms` gives for its form, or its `lacks` (§ 6.2).
- In a body the physics holds ([`models.md`](models.md) § 4.3), each
  property is unspecified, and none is read of its material. It holds the
  placeholder the property's `body` row states, where the engine needs
  one. Its origin names the placeholder and why the engine needs it, and
  femkit writes it above its line (§ 14.7).

**The conditions and sources.** femkit's convention is what the kind
fixes, its formulation's `defines`: the quantity, the normal and the sign
its value takes, each written out
([ADR 0027](../decisions/0027-the-translation.md) decision 24). Each value
is converted by the rule above. Its origin names the field, femkit's
definition and the engine's translation:
`normal_flux, n.D = value, n outward (femkit); Surface Charge Density = -value (elmer)`.

**The rows.** Each line's row holds its level or its choice, as the map
keys it, its section, its keyword or its word, its sign, its unit and its
hook, and, for a row the engine lacks, why (§ 6.2). The grammar spells by
them and decides nothing. A line `unsupported` never reaches it, since its
solve is held back ([`models.md`](models.md) § 7). So a solve is made from
what it reads of its engine's map through these alone
([`workflow.md`](workflow.md) § 4).

**The groups.** This is the one statement of what the writer input holds
of a group, and every other text points here.

- Each group the physics and the assignment name is handed by its name,
  with its dimension and its level. Its level is one of the four read from
  its dimension: `body`, `boundary`, `two_below` or `three_below` (§ 4;
  [`geometry.md`](geometry.md) § 5).
- Its name is what its engine resolves to its own region numbers when it
  runs (§ 14.6).
- It holds no region ID. Only the run of the route's last stage tells them,
  in the engine's mesh report it writes, which alone holds them
  ([`mesh.md`](mesh.md) § 3.1).
- Where a line on a group stands is its row's for the group's level, as
  the match found it. A condition or a source reaches it only on a level
  its kind stands on ([`models.md`](models.md) § 4.3).
- A line on a level the route does not keep is `unsupported`. Its reason
  names the stage that drops the level.
- A material on a boundary, or a potential on a body, is that level's row
  (§§ 5, 6.5). A material on a boundary is a row both engines lack, so its
  solve is held back. A potential on a body is written as each engine holds
  a body (§ 14.7).
- A group of points in Netgen's 2-D mesh is a level Netgen's meshing keeps
  no name of ([`mesh.md`](mesh.md) § 3.4).

**The numerics.** They are the study's numerics, as the case holds them.
The element's family and its degree are each a value of its own, and each
has its row. So none is assumed
([ADR 0027](../decisions/0027-the-translation.md) decision 24).

**The engine's own options.** Each option the study states in its table
named after the engine is handed, its own alone
([`models.md`](models.md) § 5.1). It is handed with its place, its name,
its value as written, and, for a place written for each group, its group.
Its origin is its key in the study:
`study:potential_distribution:elmer.solver."Linear System Max Iterations"`.
The truncations a study states under `[solve.<engine>]` are not built yet
(plan § 4, M9).

**The mesh.** The name the solve's run reads its mesh by is the name it is
linked under in the run: `mesh` for Elmer's folder, `mesh.msh` for Gmsh's
file, and `mesh.vol` for Netgen's ([`jobs.md`](jobs.md) § 4.1). With it
come the geometry order of the case's mesh, the recipe's or the order the
component's contract declares for its own mesh, and, where the route gives
them, the name the geometry's shapes are linked under (§§ 4, 12.1).

**What it writes.** Each artifact type is handed with its file as
`artifacts.toml` declares it (§ 6.1). `artifacts.toml` is the one home of
that path ([`workflow.md`](workflow.md) § 2.2), and the writer names its
solve's outputs by it. For Elmer, the results folder,
`Results Directory "results"`, comes from the artifact's folder `results`.
Its output name, `Output File Name = "case"`, is Elmer's declared default
`output_name`.

**The engine's syntax.** The one speller of a formula writes a tree by it
(§ 6.4). The writer calls that speller, and never spells an operator in
code.

### 7.2 A case's loop

A case's loop is run as the engine's route says
([`definitions.md`](definitions.md) § 4, `[route.solve] loop`;
[ADR 0032](../decisions/0032-one-job-per-case.md) decision 3). Which way
each engine's route says, and what was measured of it, is
[`definitions.md`](definitions.md) § 4's.

- **Where the route says `femkit`**, the writer input holds the case at
  one set, once for each set, in the loop's order. Each form is rendered
  and checked as any form is. So the solve's input is one input for each
  set, and femkit's run of the solve runs the engine on each in turn. This
  is a run of sets. Each set's files are in a folder of their own in the
  run, named by its values. The run's state, its count and its launch
  again are [`jobs.md`](jobs.md) § 5.6's. The status is read for each set.
- **Where it says `engine`**, the writer input holds the case with every
  set: the first set's lines, and each set's lines by its name. Each set's
  values are its parameters, and each set's origin is its place. A line of
  a set whose values differ from the first set's is handed under the set's
  name. So femkit's check holds the writer to spelling it there, and every
  other line once. The one form holds every set. For an engine whose input
  is a program, the tables hold each set's entries that differ from the
  first set's (§ 12.1). The engine runs every set in one run, and writes
  each set's files in the folder femkit names for it. Its status gives a
  record for each set (§ 13.4).

A case with no loop is one set, and its solve's run holds no set's folder.
The read gives one standard form for each set (§ 13.5).

### 7.3 What the grammar does

- **It spells.** It renders each of its input's sections (§ 6.4), in their
  order. It numbers what the engine numbers: Elmer's bodies, materials,
  body forces and boundary conditions. It links what the engine links: a
  body to its material and its body force. It spells each value by its
  type, its sign as the engine writes a negation, and each word as the
  engine writes its words. It quotes and comments in the engine's syntax.
  It calls a row's `hook` where the row names one.
- **It decides nothing, and refuses nothing.** It writes each line in its
  row's section. The match gives every line its outcome before the grammar
  runs. So it never sees an `unsupported` line, whose solve the match holds
  back (§ 5). Two lines that the match finds writing one keyword in one
  section never reach it either (§ 5).
- **It places your own options**, each after femkit's lines in its place,
  so yours win. Elmer writes each in its section as `Keyword = value`, in
  its Header as `Keyword value`, and a group's in that group's section. A
  text is written as you wrote it, quotes and all, since only you know
  whether Elmer reads it as a word, `Iterative`, or a quoted text,
  `'"..."'`. A number or a truth is written as Elmer's values are spelled.
  An entry of yours whose keyword femkit writes in that section replaces
  femkit's line, the keyword's letters' case aside, which Elmer does not
  tell apart. NGSolve writes each call's table as a section of the tables,
  `[options.<call>]`, which its library hands that call (§ 12.1).
- **It is pure.** It writes nothing and reads nothing, so the same facts
  give the same form. It converts nothing, applies no row and names no
  origin. It imports no solver library.
- **It is its engine's.** There is one parser for each engine, which its
  `engine.toml` names (`[parser]`, § 6.4). It meets only a formulation its
  engine's map holds, since the match takes that map before the grammar
  runs (§ 5).

What writes the input is femkit's code: the parser,
`femkit/programs/engines/form.py` and femkit's renderer. So a solve's
record holds none of them, only its writer input
([`workflow.md`](workflow.md) § 4), and never the text. The interface
version a customization names ([`models.md`](models.md) § 8.2) is not
built yet (plan § 4, M8).

**An engine whose input is a program** is written the same way. Its file
is the case's tables, `tables.toml`, sections and entries like any input,
each value's origin above it, and it is checked as any file is
([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)).
`write` spells the tables: the steps in their order, and each value in the
section its row names, placed for its step, its physics and its group,
under its row's keyword. Its `command` runs the engine's solve entry,
which runs femkit's main loop on them. It writes no code. The tables'
layout and the main loop are femkit's one program package's (§ 12).

### 7.4 The form it returns

`write` returns the form of the engine's input, `form.Form`:

| slot | holds |
|---|---|
| `files` | Each file of the input, by its name, with its members in order and the file's comment marker. |
| `command` | The argument list that runs the solver on them, in the core's one grammar ([`core.md`](core.md) § 2.1). |
| `writes` | The artifact types this solve writes, of those its engine's map declares (§ 6.1). |
| `parameters` | A row for every line the engine reads, by its handle, in the order the match gives the lines. |

**A file.** Its comment marker is the engine's syntax for a line femkit
adds. Its members are of two kinds.

- A **section** is its heading and its entries. Its heading may spell
  handed values, as an engine's input that names a group in a heading
  does.
  - An **entry** holds the parameters it spells, by the handles they were
    handed under. That is one, or several where one line of the engine's
    spells several values, as Elmer's `Element = "n:1"` spells the
    element's family and its degree. The entry also holds its line: its
    keyword and the handed values, in the engine's own syntax. It never
    holds a value it computed, or an origin of its own.
  - An entry may instead be a line of the grammar's own, which spells no
    parameter: a section's number, a link from one section to another, or
    a key of the tables' layout.
- A **block** is text no entry says, written as it is.

**The command.** For an engine whose input is a program, it is the one
command that starts the engine's solve entry from femkit's zip (§ 12.5).

**The parameters.** One row is made for each entry the grammar writes for a
value of yours, of femkit's own, of a default or of a fixed line. These are
the effective parameters, as asked (§ 14.1).

- Each row gives its name in the engine, its declared default, and what
  the case asks.
- A default and a fixed line give their value as both, so what the case
  left at the default reads so.
- A held body's placeholder gives the map's value as its default, and
  nothing asked.
- A row gives each data's interpolation.
- The rows are derived from the writer input. The solve's `parameters`
  document holds them for its check ([`workflow.md`](workflow.md) § 4).

**"Nothing" is an answer.** A slot an engine has nothing for holds its
empty value: no block, no parameter of its own, no file beside its input.
The plan records it as nothing. It is never a slot left out, and never a
branch of the framework.

### 7.5 The order of the input

Its sections come in the order declared for them: its `engine.toml`'s
`sections`, or, for an engine whose input is a program, the tables' layout
(§ 6.4). Each is written once for what it is written for: the case, each
step, each physics, or each group, the groups by their names. So Elmer
numbers its bodies and its boundaries in that order.

A section begins with the grammar's own entries: a group's name, and a
body's links to its equation, its material and its body force, or an
equation's solvers. Then its lines come, in the order the match gives
them:

1. the fixed lines;
2. femkit's own values;
3. the case's lines, each followed by the defaults whose `when` names its
   choice, in this order:
   - each step's kind;
   - each physics' meaning;
   - the numerics;
   - the constants;
   - the materials' properties, group by group, each property of a body
     the physics holds after them;
   - the conditions, group by group;
   - the sources, by their names;
4. the other defaults;
5. your own options, by place, group and name.

- A line of a step whose row's section is written for each physics is
  placed by the match for each physics of its step.
- A line whose row writes nothing of its own, no keyword in a section of no
  group, as NGSolve's direct solve, is said by the first line that holds
  for its choice, its origin written first above it.
- Where an input holds a declared order of keys, as the tables' layout
  holds one for each section of NGSolve's tables, a section's keys follow
  it.

### 7.6 femkit renders the form

femkit's one renderer turns a form into text. It writes each file's
members in order:

- a section: its heading, then each entry's line as the engine spelled it.
  **Each line's origin is written as a comment directly above it**, in the
  file's marker, as femkit handed it. That is one comment line, giving
  each value's origin in turn where the line spells several. The origins
  of the values a heading spells are written above the heading the same
  way. Origins are never a separate block
  ([ADR 0027](../decisions/0027-the-translation.md), as it amends its
  decision 4);
- a block, as it is.

Then it writes one block of its own, the **parameters** block: each row's
default and what the case asks, and, for a loop the engine runs, each
set's own rows after the first set's, each said at its set. Markers
declared once in `femkit/programs/engines/form.py` fence it. So a person
opening the input reads where each value came from beside the value, with
no record to look up.

### 7.7 femkit's check of the text

In the same plan, femkit verifies every spelled value and its origin. It
is the second gate.

- **Every value is spelled.** Each parameter femkit handed that the
  formulation, the numerics or the engine's statements name is spelled by
  an entry. None is dropped silently.
- **Every line is explained.** Every entry is made by a row, a fixed line,
  a default, a line of yours, or the grammar's own numbering and links: a
  section's name and number, a link from one section to another, a group's
  name, and, in an engine's tables, a key the tables' layout gives them
  (§ 12.1). A line that no row explains is femkit's defect, and a test
  fails on it.
- **Every rendered line is in the text.** femkit keeps its own list of
  every line it rendered: each heading, each entry's line, and the origin
  line above each. It finds each, verbatim, in the text apply writes, and
  in the files the finalizers of customizations write, which are not built
  yet (plan § 4, M8). It never finds them through a parse of that text by
  the code that wrote it. A renderer's or a finalizer's bug
  leaves no trace in what it failed to write. So only two sources compared
  see a line dropped or a value mangled
  ([ADR 0027](../decisions/0027-the-translation.md) decision 4).
- **A block adds no line** to that list. So an input writer writes one only
  where no entry can say it.
- **What every input states, and what none states.** The check holds the
  entries the engine's `states` names in every input. It holds no keyword
  its `forbids` names on a line of femkit's; a line of your own options is
  never judged (§ 7.3, § 6.4). Why every Elmer input sets its results
  folder, and femkit writes no `Output File` and no restart, is § 14.2's.
- **What the solve writes.** The files the form says the solve writes are
  each of those its definition declares a solve of the formulation writes,
  and none other (§ 6.1).

A failed check is femkit's defect. The input writer and the renderer are
femkit's own code, never the person's to resolve. It is raised as an
exception, exit 1 ([`api.md`](api.md) § 4.3), naming each miss
([`models.md`](models.md) § 13). The file apply
writes is the text the check read, its SHA-256 in the plan
([`models.md`](models.md) § 9.3).

## 8. Completeness

#### Each map is checked when it loads

The one loader of an engine (§ 3) loads its folder through its schema
models, as femkit loads every shipped file, and returns one checked engine.
The load checks that:

- the run layer's table gives the engine a family of environments, so a
  map no environment uses is refused;
- every key femkit declares has a row in every engine that solves the
  key's formulation:
  - a key that stands on a group, at each level it may stand on that some
    route of the engine keeps. A condition or a source kind may stand on
    the levels its formulation declares ([`models.md`](models.md) § 4.3).
    A property may stand on every level, since a material fills any group
    ([`materials.md`](materials.md) § 5);
  - a key with choices, at every choice, which a `"*"` row may cover
    (§ 4);
- every row names a key, a level its key may stand on and a choice that
  exist;
- every property's `body` row states its `unspecified` (§ 6.2), so an
  unspecified property is never met unready;
- every row's `section` is one of its input's sections, as `engine.toml`
  or the tables' layout declares them (§ 6.4);
- every row's `hook` is a function its parser has;
- every `when`, on a row, a fixed line or a default, names a key and a
  choice that exist;
- every row's `unit` measures what its key's unit measures, and its `sign`
  is `1` or `-1`;
- no row writes the keyword that a fixed line or a default writes in the
  same section, unless the two can never hold for one input: a choice of
  one key that each holds for, the row's own choice or a `when`, differs
  between them. The load refuses such a row at the row.

#### The keys a part's schema declares

The keys a part's schema declares, the study's numerics, are the models'.
The models lie above the definitions domain in the layers' order
([`framework.md`](framework.md) § 1), so the loader cannot read them.

- `schema check`, which the registry hands the part schemas, holds each
  map's rows of such a key to its schema, last
  ([`definitions.md`](definitions.md) § 2.3).
- It holds a row at every choice, but none for an element family that
  cannot build the space of the formulation's unknown
  ([`models.md`](models.md) § 6.4).
- At load, a `when` naming such a key is held to the choices the map's own
  rows name for it.

#### A map that fails its load is femkit's defect

Every command that reads a map that fails its load stops with an error
that names the file, the map key, the level and the choice. You never meet
it as a refusal of yours, because the tests below load every map first.

#### femkit's own tests hold every map

These tests are in the basic tier ([`testing.md`](testing.md) § 1):

1. **Every map loads.**
2. **A changed value changes the input.** For each row that writes a line,
   a test changes its key's value, under each `when` that enables the row.
   It holds that the engine's input changes in that row's line, and
   nowhere else. Your drawn unit, changed, changes the coordinates'
   scaling's line, and, in an engine that takes lengths `drawn`, the line
   of each value whose unit holds a metre (§ 6.4).
3. **No key that no engine reads.** A key that every engine solving its
   formulation lacks fails a test: femkit would be asking you for
   something no engine uses.

Whether a written line means what femkit's convention says is held by one
real calculation per engine against an exact answer, in the engine tier
([`testing.md`](testing.md) § 1), never by a run tied to each row
([ADR 0027](../decisions/0027-the-translation.md), as it amends its
decisions 12, 24 and 25).

## 9. What your scripts read — `defs`

**One import, in every script of yours:**

```python
import project.definitions as defs
```

These scripts read it:

- `definitions.py`;
- a component's `geometry.py`;
- an observables part's `observe.py`;
- a translator's `translate.py`;
- a script you run by hand.

#### The names

| name | what it is |
|---|---|
| `defs.<name>` | Each of your definitions, `[definitions]` in `project.toml`, at the case's values, in SI, an angle in degrees. |
| `defs.frame.<name>` | Each of your definitions whose unit is a length, in the component frame's unit. |
| `defs.constants.<name>` | The constants of the case's formulation. |
| `defs.materials.<material>.<property>` | Each material's properties at the case, in SI. |
| `defs.groups.<group>.dimension`, `.material`, `.name` | Each group the component promises: its dimension, the material that fills it, and its own name as text. |
| `defs.conditions.<group>.kind`, `.<parameter>` | Each condition of the physics, by its group. |
| `defs.sources.<name>.kind`, `.on`, `.<parameter>` | Each source of the physics, by its name. |
| `defs.mesh.<setting>`, `defs.numerics.<table>.<setting>` | The mesh recipe's settings and the study's numerics at the case. |
| `defs.engine.name`, `defs.engine.units` | The engine whose solve the script reads, and the units its input is written in. |
| `defs.engine.groups.<group>.regions`, `.section` | The group in the engine's mesh: its regions as the engine names them, and the section of the input that names it. |
| `defs.engine.conditions.<group>.<parameter>`, and likewise `.sources`, `.materials` and `.constants` | Each value as the engine was given it, in its unit and with its sign. |
| `defs.engine.lines` | Each line of the engine's input: its `origin`, `group`, `section`, `keyword` and `value`. |

- **A definition** is read whether you wrote it as a value or computed it
  by a function. A definition that is an array is read as an xarray
  DataArray, where xarray is installed: in `definitions.py`,
  `translate.py` and `observe.py`, never in `geometry.py`. A definition
  that is an array is not built yet (plan § 4, T, slice 4;
  [`models.md`](models.md) § 3.2).
- **`defs.frame`** is in the component frame's unit, since a geometry
  script builds in it. Read whole, it holds every length definition.
- **A material** is named by its own name alone, without `GLOBAL/` or the
  folder that groups it. Each of its properties is its value at the case
  ([`materials.md`](materials.md) § 6).
- **A group's own name**, `defs.groups.<group>.name`, is the name a
  standard form's coordinate of the groups holds it by: `group` in
  `form/nodes` (`artifacts.toml`'s `groups`; [`workflow.md`](workflow.md)
  § 2.2). So a script picking a group's nodes out of a standard form names
  the group through `defs`.
- **The engine's units** have your drawn unit as their length, in an
  engine that takes lengths `drawn` (§ 6.4).
- **A group's regions** are Elmer's whole numbers, or NGSolve's region
  names. Its `section` is the heading of the input's section that names
  it, with its number, such as `Boundary Condition 2`. A line's `section`
  is the heading of the section holding it, named the same way.

#### Where each name can be read

| script | it reads |
|---|---|
| `definitions.py` | `defs.<name>` |
| `geometry.py` | `defs.frame.<name>` for a length; `defs.<name>` of an angle or a number, never an array ([`geometry.md`](geometry.md) § 2) |
| `translate.py` | every name but `defs.engine` |
| `observe.py` | every name |

femkit declares this table once, beside each script's file in the
project's layout, `femkit/data/project/layout.toml`. The static reader and
the list (§ 10) read it there. A script you run by hand in an observe
stage's run reads every name its folder's document holds.

**A name read where its script cannot read it** is an error of
`project check` at its line, `read-not-here`, before any job runs. An
example is `defs.frame.<name>` in `definitions.py`. Its message says where
that name can be read, and, for a length, names `defs.frame.<name>`.

- **A length in a geometry script is read in the frame's unit**, as
  `defs.frame.<name>`. Reading it as `defs.<name>`, in metres, is
  `read-not-here`. So a geometry is never drawn at the wrong scale.
- **A geometry script reads real numbers alone.** A complex definition,
  read as `defs.<name>`, as `defs.frame.<name>` or within `defs.frame`
  read whole, is `read-not-here`. A definition declared `int` reaches it
  as a whole number, and any other as a real one, each by its declared
  type.
- **`defs.engine` is one name for every engine**, so one `observe.py`
  reads every engine's solve of a study. A geometry script runs before an
  engine is chosen and serves every engine. A translator is
  engine-neutral ([`workflow.md`](workflow.md) § 2.4). Neither reads
  `defs.engine`: a read of it in either is `read-not-here`.
- **Your definitions need no row of their own.** A definition reaches an
  engine only through a key of yours that names it, such as
  `value = "bias"` on a condition, and that key has its row. A definition
  that no key names is for your scripts alone, and no engine depends on
  it.
- **`case` holds the run itself**: `case.run`, the folder of the finished
  solve; `case.forms`, the standard forms its part takes; and
  `case.study`, the study's name ([`models.md`](models.md) § 5.2).
- **The names femkit gives** under `defs` are `frame`, `constants`,
  `materials`, `groups`, `conditions`, `sources`, `mesh`, `numerics` and
  `engine`. A definition of yours never has one of these names
  (`reserved-name`, § 4).

#### What a script reads is read from its code

femkit's one static reader of your scripts ([`framework.md`](framework.md)
§ 5) finds each read of `defs` without running the script.

- **It reads the whole file**, and each module of your own that the file
  imports, the same way. Your own modules are zip modules in your
  project's `modules/` folder ([`models.md`](models.md) § 2).
  - A relative import in a module of a package of yours, such as
    `from . import shapes`, names a module of that package, read the same
    way.
  - A function of the file that calls a function of your module reads
    what that function reads. So the order of computed definitions, and
    their circles, follow those calls ([`models.md`](models.md) § 3).
  - A finding in such a module stands at the zip, `modules/<name>.zip`,
    naming the module's path inside it and its line.
- **`defs` is read only as a chain of names written out**, such as
  `defs.frame.gap` or `defs.materials.oxide.relative_permittivity`.
  - A chain may end at a table, which the script is then handed whole.
  - A table is read by a key as by a name.
    `defs.materials[defs.groups.low.material]` is the material that fills
    `low`. Its chains are `defs.materials`, handed whole, and
    `defs.groups.low.material`.
  - Any other use of it is an error of `project check` at its line,
    `defs-not-a-chain`: `getattr(defs, name)`, `vars(defs)`, `defs`
    handed to a function, another name for the module, or
    `from project.definitions import gap`.
  - It is femkit's module only in a file that imports it as
    `import project.definitions as defs`. In a file that does not, or
    where a function takes or sets its own `defs`, the name is yours.
- **A chain that names nothing** is an error of `project check` at its
  line, in every script, before any job runs. It is the finding
  `definitions.py` gets for a definition it lacks, and it names every
  study where the chain names nothing:
  - `no-such-definition`, for a `defs.<name>` or a `defs.frame.<name>`
    that names none of your definitions;
  - `not-promised`, for a group, under any table, that the component of a
    study the script reads does not promise, as for a group a physics
    names ([`models.md`](models.md) § 5.1);
  - `no-such-name`, for another name that names nothing in a study the
    script reads, such as a material no case of it records, one no body
    the physics reads is assigned, or a condition or a source its physics
    does not hold.
- **A stage's record holds the values its scripts read**, and no others
  ([`workflow.md`](workflow.md) § 4). So changing another definition
  redoes nothing.
- **What a script reads is never listed in a file of yours.** An
  observable lists the standard forms it takes, `takes.forms`
  ([`models.md`](models.md) § 5.2).

#### Two of femkit's modules a script may import

`definitions.py`, `observe.py` and `translate.py` may import two modules of
femkit's beside `defs`:

- `femkit.programs.store`, the one store, which reads one of its files as
  plain data, writes one, and checks a typed value
  ([`models.md`](models.md) § 3);
- `femkit.programs.compare`, which compares two of its files as
  `result compare` does ([`models.md`](models.md) § 11.1).

Each is imported by its full name, as you write it:
`from femkit.programs import store`, or
`import femkit.programs.compare as compare`. Each is the module femkit's
own process imports, by the same name ([`framework.md`](framework.md)
§ 1.1, rule 4).

- **The project's layout declares them** beside each script's file, their
  one home, as it declares where each name can be read
  ([`projects.md`](projects.md) § 4).
- **`geometry.py` may import neither.** Gmsh's environment, where it runs,
  declares neither netCDF4 nor xarray, which the store reads and writes
  its files with.
- **An import of any other module of femkit's** is `bad-import` at its
  line. It names no package to add, since no project lists femkit.

Each reaches a script in one of three ways:

- **In a run**, an observe or a translate stage's zip carries each of them
  its script imports, itself or through a module of your own, with every
  module its chain reaches, beside the programs its command names
  ([`jobs.md`](jobs.md) § 1.1). A stage whose script imports neither
  carries only what its programs need.
- **At prep**, `definitions.py` runs in femkit's own program, which
  imports them from femkit's checkout ([`models.md`](models.md) § 3).
- **By hand**, `project stubs` writes them into your project (below).

#### A stage is handed only what its scripts read

Prep writes the values a stage's scripts read into the stage's folder, as
its values document, derived from the stage's record
([`workflow.md`](workflow.md) § 4).

- **The module `project.definitions`** is femkit's own, and standard
  library only. It travels in femkit's zip ([`jobs.md`](jobs.md) § 1.1).
  femkit's program that runs a script of yours binds it to that
  document's values before the script runs.
- **The module holds the names under `defs` alone.** The one function that
  binds it is that program's, never a name of the module.
- **A read the static reader did not find is not in the document**, so it
  fails at once. The module raises Python's `AttributeError`, its `name`
  the chain read up to the first name the document does not hold, such as
  `frame.side`, and its message naming it. The script's run log carries
  it, as it carries every error of a script.
- **The module never reads a value that the stage's record does not
  hold.**

**A value no single number stands for at a case** is refused at prep,
where a script reads it, `no-single-value`. The refusal names the chain,
and its subject is the script ([`models.md`](models.md) § 13). Such a value
is:

- one material with two values of a property in the case, in two groups;
- two materials of the study that share their own name;
- a definition that is no whole, real or complex number there;
- a material's property that is a table or a model, which gives no single
  value at the case ([`materials.md`](materials.md) § 6).

The match refuses such a property first, in every engine, `unsupported`,
while the study's stages are derived ([`models.md`](models.md) § 7).

#### Each run binds its own values

- **The run adds what only the run knows.**
  `defs.engine.groups.<group>.regions` comes from the engine's mesh report
  the solve read, which the run takes, linked ([`mesh.md`](mesh.md) § 3.1).
  Before it calls a function, the run writes the values document its
  scripts read into its own run folder: prep's, with what the run adds.
  That document is a record of the run's own, as `shared.json` is
  ([`jobs.md`](jobs.md) § 5.1). The stage's prepared copy stays as prep
  wrote it.
- **A script called once for each set of a loop**, `observe.py` and
  `translate.py`, holds only imports and functions at its top level
  ([`models.md`](models.md) § 5.2). femkit's program binds `defs` to each
  set's values before it calls a function, so each read sees its set.
- **`definitions.py`** runs in femkit's own program at prep, which binds
  `defs` to the values as it computes them ([`models.md`](models.md) § 3).
  It is the same module, bound by the same function.

#### Running a script by hand

`femkit project stubs` writes the module into your project,
`<project>/.femkit/python/project/definitions.py` (§ 10).

- Beside it, under `<project>/.femkit/python/femkit/`, it writes each
  module of femkit's a script may import (above). It writes them with
  every module their chain reaches and those every program has, each at
  its path, as a run's zip holds them.
- With `<project>/.femkit/python` on Python's path, the module reads
  `values.json` in the folder you run in. A stage's run folder holds the
  one its run read: the one prep wrote, with what the run added.
- Elsewhere you write your own, in the same form. Its keys are the names
  above, as the values document's format page lists them.
- Where the document holds several sets, as an observe stage's does for a
  case's loop, the module binds its first set. The stage's run script,
  run again, binds each set in turn ([`models.md`](models.md) § 10.1).

The values document's form is defined once, in the stages' documents
module, `femkit/programs/documents.py`, beside every other document that
crosses into an environment ([`framework.md`](framework.md) § 5). Its owner
is `femkit/programs/runners/`, which runs every script of yours.

## 10. Names offered while you edit

**femkit builds one list of every name under `defs`.** It builds it from:

- the keys;
- the mesh recipe's settings;
- your `[definitions]`;
- every engine's map;
- femkit's own names the layout declares.

Each name carries its type, its unit, the scripts that can read it (§ 9),
and its one sentence.

- Its unit is its SI unit, spelt by the one rule of [`core.md`](core.md)
  § 11, `coherent`.
- A value an engine is given is in the unit the match gives it in, for
  each engine whose map writes it.
- A name whose declaration `project check` refuses, such as a condition of
  a kind the formulation lacks, is not listed: the check says why.

The list reaches you three ways.

#### On the page

The editor offers each `defs.` name as you type a script, and shows its
sentence when you hover over it. In each script it offers the names that
script can read, from the list `project defs` gives
([`web.md`](web.md) § 8.3).

#### In your own editor

`femkit project stubs` writes the list as a Python stub file,
`<project>/.femkit/python/project/definitions.pyi`, beside the module
itself (§ 9).

- It holds the names of every study of your project together, each once.
  Each name's sentence says the scripts that can read it, and, for a
  frame's length, each component's unit.
- An editor that reads Python stub files completes `defs.` names, and
  shows each sentence, once `<project>/.femkit/python` is on its Python
  path.
- One stub serves every script, so your editor offers every name. femkit's
  check says, at the line, a name read where it cannot be read.
- `project stubs` changes files, so it shows its plan and waits for your
  yes, as every command that changes files does ([`api.md`](api.md) § 3).
- The folder is femkit's, written again on each run, and never part of
  your project's data.

#### On the command line

`femkit project defs [--study S]` prints the list. It writes nothing.

- **Without `--study`**, it lists the names that need no study:
  `defs.<name>` of each of your definitions, and `defs.frame.<name>` of
  each length, for each component in its own frame's unit.
  - An `info` finding, `study-unchosen`, says that a study adds the names
    of the physics, the materials, the groups, the mesh, the numerics and
    the engine.
  - Its next step is `project defs`, with `--study` asked.
- **With `--study`**, it adds those names, for that study's component, its
  physics, its mesh recipe and its numerics.
- **The names under `defs.engine`** are one name for every engine (§ 9).
  So they are listed once, each with each engine's unit, as its map gives
  it.

## 11. An engine's files, and extending it

**An engine's files are listed here, once.** Every other document that
names what an engine declares points here.

| file | holds |
|---|---|
| `femkit/data/engines/<engine>/engine.toml` | What holds for every formulation of the engine (§ 6.4). |
| `femkit/data/engines/<engine>/formulations/<formulation>.toml` | Its map of each formulation it solves (§ 6.1). |
| its line in the run layer's one table ([`jobs.md`](jobs.md) § 1.3) | The family of environments it runs in (§ 3). |
| `femkit/programs/engines/<engine>/parser.py` | Its parser: its grammar, `write`, and its reading pass, its status and its read (below). |
| `femkit/programs/engines/<engine>/fixtures/` | The fixtures its parser declares for the one generic test of a parser (§ 13.6). |
| its conversions, such as `femkit/programs/engines/elmer/convert.py` | The programs of the converters its route names, which turn a mesh into the engine's own, or read it as it is, and write its report ([`mesh.md`](mesh.md) § 3.1). |
| `femkit/programs/engines/<engine>/checks/` | Its environment's check programs, small numerical problems run inside the environment, each writing the common summary ([`envs.md`](envs.md) § 6.4). |
| `femkit/programs/engines/<engine>/readers.py` | What it registers: its readers of its own output, and its version reader where it needs one (below). |
| its finalizers | Each applies a kind of customization ([`models.md`](models.md) § 8); finalizers are not built yet (plan § 4, M8). |
| `femkit/programs/engines/<engine>/femkit_<engine>.py`, for an engine whose input is a program | femkit's library for the engine, one API whose functions each take a table (§§ 12, 14.3). |
| `femkit/programs/engines/<engine>/formulations/<formulation>.py`, for an engine whose input is a program | One module for each formulation it solves, answering the one `parts` call (§ 12.3). |
| `femkit/programs/engines/<engine>/solve.py`, for an engine whose input is a program | Its solve entry, which hands femkit's main loop the engine's name, its library and its modules (§ 12.2). |

Each program and module among them is an entry of `programs.toml`
([`jobs.md`](jobs.md) § 1.1).

#### Its parser

- For an engine whose input is a file, the reading pass, `progress`, the
  status and the read are its parser's own (§ 13.1).
- For an engine whose input is a program, they are femkit's one program
  package's, which its parser names as its own (§ 12.5). Such an engine
  takes its main loop and its tables' layout from that package too,
  `femkit/programs/engines/program/` (§ 12).

#### What `readers.py` registers

- Its readers of its own output, such as a solver's log, each under an
  ID, `READERS`, none where it has none ([`envs.md`](envs.md) § 6.4).
- Its version reader, `read_version`, where its version command prints
  its version too irregularly for the last line to be it, as Elmer's does
  ([`envs.md`](envs.md) § 3.2).

The definitions' catalogue imports it by the engine's name, as its folder
in `femkit/data/engines/` declares it, and never searches folders
([`framework.md`](framework.md) § 1). That one import is where the check
runner's readers and the `manifest` step's version reader are taken from.
So an engine's readers load with it, or its declaration fails to load.

#### Each extension is files

No code path is added for one engine, one formulation or one key.

- **A new engine**: the files above, and its line in the run layer's
  table. The load check lists every row it still lacks.
- **A new formulation**:
  - `femkit/data/formulations/<formulation>.toml`, and its science
    document;
  - `engines/<engine>/formulations/<formulation>.toml` in each engine
    that solves it, and the formulation added to that engine's
    `engine.toml`;
  - for an engine whose input is a program, its module, answering the one
    `parts` call, an entry of `programs.toml`. The engine's solve entry
    hands it to the main loop, and names it in its entry's `modules`
    (§ 12).
- **A new key**, such as a condition kind: one entry where femkit declares
  keys of its kind, read through the one declaration of the keys (§ 4).
  - A condition or a source kind states there the levels it stands on
    ([`models.md`](models.md) § 4.3).
  - The load check then asks for a row in every engine that solves its
    formulation, at each of those levels the engine's routes keep.
  - A row the engine lacks, with its `lacks`, is a row.
- **A new choice** of a key, such as a step kind: one entry where femkit
  declares the key's choices, and a row in each engine's map, or an
  engine's `"*"` row that covers it.
- **A new section** of an engine's input:
  - for an engine whose input is a file, its name and what it is written
    for in `engine.toml`, and its rendering in the grammar;
  - for an engine whose input is a program, its name and what it is
    written for in the tables' layout, and the library's function that
    applies it.
- **A new mesher or converter**: its declaration,
  `femkit/data/meshers/<mesher>.toml` or
  `femkit/data/converters/<converter>.toml`, with the levels it keeps
  ([`workflow.md`](workflow.md) § 2.3; [`mesh.md`](mesh.md) § 3), and its
  program, an entry of `programs.toml` ([`workflow.md`](workflow.md)
  § 2.1).

## 12. femkit's one program package

**An engine whose input is a program runs a program, never one femkit
writes for a case**
([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)).
What every such engine runs the same way is femkit's, written once: one
package, `femkit/programs/engines/program/`, shared by every such engine
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 5). It is the same text for every case and every such engine.

The package holds:

- the tables' layout (§ 12.1);
- the main loop (§ 12.2), and the one call a formulation's module answers
  (§ 12.3);
- on them, the reading pass, the status and the read (§ 12.5).

The run's messages are written and read through the reporting module,
`femkit/programs/engines/reporting.py`, which every parser shares too
(§ 12.4).

The engine brings (§ 11):

- its library;
- one module for each formulation it solves;
- its solve entry, which joins them to the main loop.

#### How an engine reaches the package

The package is no engine. An engine's code imports it, as it imports
`parsing.py`. The package imports no engine, and an engine never imports
another engine ([`framework.md`](framework.md) § 1). An engine reaches the
package by two programs of its own:

- **Its solve entry**, `femkit/programs/engines/<engine>/solve.py`, is the
  program its solve runs, which its `engine.toml` names, `[parser] solve`.
  - It imports the main loop, the engine's library and each formulation's
    module.
  - It hands the main loop the engine's name, its library and its modules
    (§ 12.2).
  - Its entry in `programs.toml` names each of them in its `modules`. So
    each travels by its own entry's word, as every module does (§ 12.5).
- **Its parser** names the package's reading pass, status and read as its
  own. So the monitor, the solve's check and the read stage run them as
  they run every engine's (§ 12.5).

### 12.1 The tables

What femkit writes for a case is its tables, `tables.toml`, the form's one
file (§ 7). They are rendered and checked as every input is (§§ 7.6, 7.7):

- sections and their entries;
- each value's origin, written as a comment directly above it;
- the parameters block, between its markers.

So the preview and femkit's check of the text show and hold them as they
do Elmer's `case.sif`.

The tables' layout, a module of the package, is the one home of the
tables' sections, what each is written for (§ 6.4), and the tables'
schema number. The parser's `write` places each section by it. The main
loop, the engine's library and the loader of an engine (§ 6.4) read it
too.

| section | written for | holds |
|---|---|---|
| `[case]` | the case | The case's own entries (below). |
| `[constants]` | the case | Each constant the physics take. |
| `[steps.<step>]` | each step | The step's kind and its physics, a list; the steps it takes from, `takes_from`, are not built yet (plan § 4, after M9). |
| `[steps.<step>.numerics]` | each step | Its element, its order and its solver, in the engine's words. |
| `[steps.<step>.<physics>]` | each physics | The physics' formulation, its unknown and the meaning of its dimension. |
| `[steps.<step>.<physics>.<section>.<group>]` | each group | Each value applied on a group, in the section that names how the engine's library applies it (§ 14.3). |
| `[sets.<set>]` | each set of a loop the engine runs | The sections above, holding only the entries whose value at that set differs from the first set's, each with its origin above it. |
| `[options.<call>]` | the case | Your own options for that call of the engine's library, as you wrote them under `[ngsolve.<call>]` ([`models.md`](models.md) § 5.1), each with its origin above it. |

The group sections are `fixed`, `flux`, `source`, `coefficient` and
`natural`.

#### What `[case]` holds

`[case]` holds:

- the tables' schema number;
- the mesh's file, and the mesh report's file;
- the dimension;
- the coordinates' scaling from your drawn unit to metres;
- the geometry order of its mesh;
- the shapes' file, where the route gives the geometry's shapes;
- the steps in the order to solve them, `steps`;
- the file the solve exports to;
- for a loop the engine runs, its sets in their order, `sets`.

On the route from the geometry, `[case]` names Netgen's `mesh.vol` and the
geometry's shapes. On the route from a component's own mesh, it names the
MSH 2.2, `mesh.msh`, and no shapes. The tables name no type: the library
reads the mesh by its file's name, as `artifacts.toml` declares each
type's file. How the library bends the mesh to the shapes, and takes each
group from the mesh report, is § 14.3's. The scaling is the export's
alone, which writes each node's coordinates in metres (§ 12.5).

#### The sets of a loop the engine runs

`[case] sets` names the sets in their order. `[sets.<set>]` holds each
set's entries that differ from the first set's, each under its own
section's heading below the set's name. So laying a set's table over the
tables gives the tables at that set.

#### Each value

```toml
[steps.potential.electrostatics.fixed.right]
# from physics:electrostatics:conditions.right.value, from project:definitions.bias: potential, phi = value (femkit); value = value (ngsolve)
value = 1.0
```

- Each value is in its row's unit, each metre in it your drawn unit, with
  its row's sign, as the match gave it at prep (§§ 2, 6.4). The comment
  above it names the value's origin and femkit's convention, then the
  engine's. The library applies no unit and no sign.
- A condition the weak form holds with no term of its own, such as an
  insulating face, is its section alone, with no entry, as Elmer's
  condition with no value writes its section alone.
- Each parameters row names its value by its section and its key. So the
  value's `used` key, `steps.potential.electrostatics.fixed.right :: value`,
  is the one every engine's check joins by (§ 13.4).
- A row names its section and its key as Elmer's names its section and
  keyword (§ 6.2). A word's row, such as a dimension's meaning, a step
  kind or an element's family and degree, names its key in the tables and
  the engine's word.

#### Your own options

`[options.<call>]` holds your own options for that call of femkit's
library, by NGSolve's own names (§ 6.4, `calls`):

- `space` for `FESpace`;
- `bilinearform` and `linearform` for `BilinearForm` and `LinearForm`;
- `inverse` for the assembled matrix's `Inverse`.

The library hands each as a keyword of that call, after its own, so yours
win. It reports each as a value it used (§ 12.4). Where yours replaces one
of femkit's, as `inverse` does the numerics' solver, femkit's key reports
the one handed, yours.

A table for a call the library does not name stops the solve at the
tables' load, naming it. The study's check names the calls first, by
`engine.toml`'s `[calls]`, `no-such-place`.

#### Steps and physics are lists

The writer input holds the case's steps, in their order, and each step's
physics, a list ([`models.md`](models.md) § 5.1; § 7.1). The tables'
sections name the step and the physics, so several steps, and a step of
several physics, fill the same file. A study of several steps, and a step
of several physics joined by couplings, are not built yet (plan § 4, after
M9).

### 12.2 The main loop

`main.py`, the main loop, is an entry of `programs.toml`. An engine's solve
entry, which its `engine.toml` names (`[parser] solve`, § 6.4), runs it by
one call, with the command's two arguments, the tables and the run's
messages. The entry hands it:

- the engine's name;
- what the engine brings, its library and its modules, each found by the
  name of its formulation.

What the engine brings is one call the main loop makes once it has opened
the run's messages. So a module that fails to import ends the run with its
error recorded.

```mermaid
flowchart TD
    E["the engine's solve entry"] -->|"the engine's name, what it brings,<br/>the tables and the run's messages"| O["the run's messages opened"]
    O --> B["what the engine brings:<br/>its library, and its modules"]
    B --> R["the tables read, and the mesh, once"]
    R --> Q{"does [case] name sets?"}
    Q -->|"no"| S
    Q -->|"yes"| L["the next set: its entries laid over the tables,<br/>in its own folder, with its own messages"]
    L --> S["each step, in order: each physics' parts<br/>from its formulation's module, then the library's solve"]
    S --> X["the fields exported"]
    X -->|"another set"| L
    X -->|"the last set, or none"| D["done"]
```

The main loop:

1. opens the run's messages with the engine's name (§ 12.4), and takes
   what the engine brings. It reads the tables, with the library's `load`,
   and the mesh, with its `mesh` (§ 14.3);
2. runs down the tables' steps, in their order. For each step, it takes
   each of its physics' parts from the module of the formulation the
   tables name for that physics (§ 12.3). It solves the step by the
   library's one call, `solve(case, step, mesh, parts)`, on the threads the
   run was given: the environment's thread variables, which the run script
   exports ([`jobs.md`](jobs.md); [`envs.md`](envs.md) § 3.4);
3. keeps every field a step returns, by its name, and hands a later step
   the fields its `takes_from` names ([`models.md`](models.md) § 4.5). A
   study of several steps is not built yet (plan § 4, after M9);
4. repeats the steps, where the study repeats them, until the change
   between two rounds is below the study's tolerance, in at most the
   rounds it allows ([`models.md`](models.md) § 4.5). Repeated steps are
   not built yet (plan § 4, after M9);
5. exports the fields, with the library's `export`, and ends with the
   messages' `done()` (§ 12.4).

An exception that ends the main loop is recorded by `error()`, and the run
fails.

It reads no wall. A run past its wall is stopped as every engine's is
([`jobs.md`](jobs.md)). It is one process: started on several processes,
it runs whole on each, so each solves the whole problem and writes the
same files. Prep says so as a note ([`models.md`](models.md) § 7).

#### A loop the engine runs

Where an engine's route declares the engine's own loop over a case's sets
([`definitions.md`](definitions.md) § 4;
[ADR 0032](../decisions/0032-one-job-per-case.md) decision 3), the tables
hold every set (§ 12.1).

- The main loop reads the mesh once.
- Then, for each set in `[case] sets`, in order, it lays that set's
  entries over the tables, runs the steps, and exports the fields into the
  set's own folder, named as femkit names a set ([`jobs.md`](jobs.md)
  § 5.6).
- Each set is laid over the tables as read, never over the set before it.
- The set's steps and its export run in the set's folder, so its files lie
  there under the names the tables give them. Its messages are there too
  (§ 12.4).
- A set whose steps raise ends that set, recorded as its error, and the
  main loop goes on to the next set. The run fails where any set failed.

Each set so solved in one process gives the answer of the same set solved
alone, to round-off, as measured with NGSolve 6.2.2606
([`definitions.md`](definitions.md) § 4).

### 12.3 The module call

- **One module for each formulation** answers one call,
  `parts(case, step, physics, mesh, fields)`.
  - Given its step's and its physics' tables, the mesh and the fields
    earlier steps produced, by name, it returns its parts: its unknowns'
    spaces, its terms, and its fixed values, built with the engine's
    library.
  - It states only that formulation's weak form, in femkit's convention,
    as its science document writes it, and is never generated.
  - The main loop finds it by the formulation the tables name for the
    physics, through the finder the engine's solve entry handed it, never
    by the physics' own name, which is yours.
  - The library never calls a module.
- **What the main loop calls of the engine's library** is five functions
  of its one API: `load`, `mesh`, `setting`, `solve` and `export`, which
  writes the export the read takes (§ 12.5). The modules build their parts
  with its other functions. NGSolve's library is § 14.3's.
- **The library's `solve`** assembles the parts it is given into one
  system. It solves the system as the step's kind says, with the solver
  its tables name, and returns the step's fields by their names. Adding
  each coupling's terms is not built yet (plan § 4, after M9;
  [`models.md`](models.md) § 4.5).
- **A physics of yours** is a module of your own answering the same
  `parts` call, with the same library. The main loop runs it as one of its
  step's physics. A study naming one is a customization
  ([`models.md`](models.md) § 8), not built yet (plan § 4, M8).
- **Each formulation an engine's `engine.toml` lists has its module**
  (§ 11) among those its solve entry's chain reaches. That is the one
  agreement between the map and the chain, checked when the definitions
  load ([`definitions.md`](definitions.md) § 2.2).

### 12.4 The run's messages

A run's messages are how the main loop tells what it did, as an engine
whose input is a file tells it in its log
([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)
decision 7). They are written and read by one small standard-library
module of femkit's, the reporting module,
`femkit/programs/engines/reporting.py`. The main loop's entry in
`programs.toml` names it, and every parser's chain reaches it. The main
loop and the engine's library call it:

| call | records |
|---|---|
| `start(engine, file)` | It opens the run's messages, `file`, and writes their first record: the schema of its records, and the engine. |
| `of_set(engine, file)` | For a loop the engine runs, it opens a set's own messages, `file` in the set's folder, while the set runs, then takes the run's own back, with the step it was running. |
| `step(name)` | A step begins, by its name, and the one before ends, its time measured by the process's clock. |
| `iteration(n, residual, solve=None)` | A solver iteration's number and residual. |
| `converged(flag, solve=None)` | Whether a solve converged. |
| `values(entries)` | The values the engine used, each with its section and its key in the tables (below). |
| `norm(value, solve=None)` | A result norm. |
| `error(sentence)` | The run ends on an error, its sentence written whole. |
| `done()` | The main loop reached its end. |

- **The values used** are read back from the engine's own objects before
  it solves, where they hold them. Each is spelled as the tables spell it,
  so the run-status record's `used` holds text, as Elmer's echo is.

#### The file

- **The run's messages are the file `messages.jsonl`**, a record of the
  run as its log is. They are never a document of the documents module,
  which writes each document once, whole.
- **One JSON record a line**, in the shape of femkit's event logs
  ([`core.md`](core.md) § 6):
  `{"kind": "step", "time": "<moment>", "name": "assemble", "seconds": 0.12}`.
  A step's record holds the seconds the step before it took.
- **For a loop the engine runs**, each set's messages are a file of their
  own, `messages.jsonl` in the set's folder, opened and ended as a run's
  are. The run's own file holds what comes before the first set and after
  the last: the mesh read, the sets as one step, and the end.
- **Each record is flushed at once.** A last line cut short, by a run
  stopped while writing it, is dropped.
- **They go to a file of their own** rather than as a prefix in the run's
  log, since the engine's libraries write to the same log unprompted.

### 12.5 The reading pass, the status, the read, and the programs

#### The reading pass

The reading pass, `progress`, is the package's, shared.

- It reads the run's messages as far as they go, from where its last pass
  stopped, each set's for a loop the engine runs.
- It carries on the step underway, so the messages read in parts say
  where the run is as one pass over them does.
- A step an error ended is no solver phase done.
- The monitor reads it while the run goes, on what the messages gained.
  The run door reads a set by it where the run's check has not written its
  record (§ 13.3; [`jobs.md`](jobs.md) §§ 4.3, 5.6).

#### The status

The status is the package's, shared: that pass, ended with the run's exit.

- The solve's check is handed the messages' file, `{messages}`
  ([`workflow.md`](workflow.md) § 2.1). `parsing.Run` holds its records
  beside the log and the exit code.
- The status reads them into the same run-status record as Elmer's parser
  reads Elmer's log into (§ 13.4).
- An `error` record is the run's reason. `done()` absent is a run stopped
  before its end.
- For a loop the engine runs, each set's record is filled from that set's
  messages, and the run's own from the run's own messages (§ 13.4).

#### The read

The read is the package's, shared. It takes the export the library's
`export` wrote, and gives the standard form from it (§ 13.5).

The export is one file of one form for every such engine, and this is its
one home. It is `nodes.npz`, NumPy's archive of:

- `x`, `y` and, in 3-D, `z`, each node's coordinate in metres: the mesh's,
  times `[case]`'s scaling from your drawn unit;
- one array for each field, by its name, its value at each node;
- `in_<region>` for each region of the engine's mesh, whether each node
  lies in it.

The read gives each group the nodes of its regions, as the engine's mesh
report names them. The export's artifact type is the package's too,
`solve/nodes-npz`, which the map of each formulation of every such engine
declares its solves write (§ 6.1).

#### How the monitor, the solve's check and the read reach them

The engine's parser names the package's `progress`, `status` and `read` as
its own. So each runs through `parsing.py`'s one command line, as for every
engine ([`workflow.md`](workflow.md) § 2.1):

- the monitor runs `{parser} progress`;
- the solve's check runs `{parser} status`;
- the read stage runs `{parser} read`.

#### The programs

Each of these is an entry of `programs.toml`:

- the engine's solve entry;
- the main loop;
- the tables' layout;
- the package's reading pass and status, and its read;
- the reporting module;
- the engine's library;
- each formulation's module.

Each entry names in `modules` the modules its own file imports, as every
entry does ([`jobs.md`](jobs.md) § 1.1). So the solve's chain, from its
entry, reaches every module its run needs: the main loop, the engine's
library, each formulation's module, the tables' layout and the reporting
module. The main loop's own chain holds no engine's module. Prep follows
the solve's chain as it follows every program's.

Each file travels in femkit's one zip, at its path in `programs.toml`,
never in the stage's record ([`jobs.md`](jobs.md) §§ 1.1, 3).

The form's command is `{python} {zip} {solve} tables.toml {messages}`. It
follows the one command form that starts a program of femkit's from the
zip, `{python} {zip} <entry> [arguments]` ([`jobs.md`](jobs.md) § 1.1):

- its entry, `{solve}`, is the solve entry's path in `programs.toml`,
  filled from `[parser] solve`;
- its arguments are the tables and the run's messages, `{messages}`, whose
  file's name has one home, the catalogue of a run's files
  ([`workflow.md`](workflow.md) § 2.1).

So the solve runs with nothing of femkit's own process
([`framework.md`](framework.md) § 1).

## 13. The engine boundary: each engine's parser

**Each engine has one parser**
([ADR 0027](../decisions/0027-the-translation.md) decision 22). It is one
module of the engine's package, `femkit/programs/engines/<engine>/parser.py`.
It is the only code that knows the engine's formats. It implements one
API, declared once, `femkit/programs/engines/parsing.py`.

### 13.1 Its four functions

| function | takes | gives | runs |
|---|---|---|---|
| `write(input)` | The writer input (§ 7.1). | The form of the engine's input (§ 7.4). | In femkit's own process, at prep, in its plan. |
| `progress(run, carry)` | A part of the run, and what the last pass over it carried on. | Its reading pass, `parsing.Reading` (§ 13.3). | In the solve's run, by the monitor, and in femkit's own process, by the run door. |
| `status(run)` | The run: the engine's log, the command's exit code and the run's messages. | The run-status record (§ 13.4). | In the solve's run, after its command, however it ended, as the solve stage's check. |
| `read(source)` | The engine's result files, the run-status record and each group's regions. | The standard form, `form/nodes` (§ 13.5). | As a stage of the `read` kind. |

```mermaid
flowchart LR
  subgraph own["femkit's own process"]
    W["write, at prep"]
    D["the run door:<br/>progress, of a set"]
  end
  subgraph run["the solve's run"]
    C["the engine's command"]
    P["the monitor:<br/>progress, at each wake"]
    S["the solve's check:<br/>status"]
  end
  subgraph reading["the read stage's run"]
    R["read"]
  end
  W -->|"the input"| C
  P -->|"progress.json"| shown["job status · case show"]
  S -->|"status.json"| R
  R -->|"form/nodes"| observe["your observe.py"]
```

- **`write`** spells what the match gives, and decides nothing (§ 7). For
  Elmer, its form is the input file. For an engine whose input is a
  program, NGSolve, it is the case's tables, which femkit's main loop
  reads (§ 12).
- **`progress`** takes a part of the run as `parsing.Run` holds it: the
  engine's log, or the run's messages, from where its last pass over the
  same folder stopped, or the whole run where none did. It is handed what
  that pass carried on, `carry`, none for the run's start. The monitor
  runs it through the parser's one command line, as the check runs its
  status.
- **`status`** takes the run as `parsing.Run` holds it: the engine's log,
  the command's exit code, and the run's messages, none where it wrote
  none. `parsing.py`'s generic status then joins the record with the
  run's parameters as the form asked them.
- **`read`** takes the engine's result files that its solve's form says it
  writes, each by its role and its SHA-256. It also takes the run-status
  record, and each group's regions from the engine's mesh report the solve
  read (`parsing.Source`).
- For an engine whose input is a file, such as Elmer, the reading pass,
  the status and the read are its parser's own. For an engine whose input
  is a program, they are femkit's one program package's, shared, which
  its parser names as its own (§ 12.5).

### 13.2 What every parser shares

What every parser shares lies in `parsing.py`, beside the API:

- `Reading`, what its reading pass gives;
- `reading_of`, the one reading of a folder of a run as it stands, by
  which the run door reads a set;
- `read_on`, the one reading of a folder on from where the last stopped,
  each part read through `reading_of`, by which the monitor's pass reads
  into the monitor's record;
- `nodes`, the one builder of the standard form, `form/nodes`, from a
  read's nodes, fields and groups, by the form's declaration in
  `artifacts.toml`;
- `ended`, the one ending of every status. It turns what the pass found
  into the record's outcome and reason: an error, whether the run reached
  its end, the command's exit and each solve's convergence.

`parsing.py` applies no row of a map: the match does
([`models.md`](models.md) § 6.2). Each parser holds its syntax, its
reading of its engine's log and its reading of its result files, and
nothing else.

### 13.3 The reading pass, and the status that ends it

**A parser's reading of its run is one pass, `progress`.** It reads the
engine's log, or the run's messages, as far as they go, from where its
last pass stopped. "The reader of a solve's log", in other documents, is
this pass and the status that ends it.

Its reading, `parsing.Reading`, holds:

- each step of the run, with its time, as the run-status record's `steps`
  hold them;
- each solver phase, with its time once it is done, and none for one
  underway or one an error ended. A solver phase is Elmer's assembly or
  solve of each solver, never its run's total time. For an engine whose
  input is a program, it is a piece femkit's main loop names as it begins
  it;
- the solver phase underway;
- each iteration, with its solve and its residual;
- the last iteration read. Its solve is none where the engine has not
  named it yet, as Elmer's log names a linear solve's only after its
  iterations;
- each solve's convergence and norm so far;
- the values the engine used, as far as it reported them;
- the first error the engine reported;
- whether the run reached its end, whether it ended, at its end or on an
  error, and whether it ended well, at its end without one;
- when it began and when it ended, by the times the engine's records hold,
  where they hold one, as the run's messages do and Elmer's log does not;
- what it carries to its next pass over what follows, `carry`, in its own
  words. So the parts read one after another say where the run is as one
  pass over it does.

How it reads:

- A log is read through its last newline. So a line the engine has not
  ended yet is read once it has, as the run's messages drop a torn last
  record (§ 12.4).
- A folder whose messages do not read is given that as its error
  (`parsing.reading_of`).
- For a loop the engine runs, the same pass reads each set's messages.

**Its status is that pass over the whole run**, ended with the run's
result by `parsing.py`'s one ending, each reason in the parser's own words.
A run its status says failed fails the solve's check under the solve's
code, `solve-failed`. The one exception is a loop the engine runs that
reached its end with a set short of done: it fails under `set-short`
(§ 13.4).

**The monitor runs the same pass** while the run goes, on what the run
gained at each wake, to say where the run is in the engine's own words.
Its record holds the reading so far (`parsing.read_on`;
[`jobs.md`](jobs.md) § 4.3). So the monitor has no reader of its own.

**The run door** reads a set's end by the same pass, where the run's check
has not written the set's record ([`jobs.md`](jobs.md) § 5.6).

### 13.4 The run-status record

**The run-status record**, `status.json` in the solve's run, is one shape
for every engine (`documents.py`, `status`). It is what the page and
`case show` present for a run:

- `outcome`: `finished`, `failed` or `not-converged`;
- `exit`: the command's exit code;
- `reason`: why it failed, null otherwise;
- `steps`: each step as it ran, its `name`, and its `time` in seconds where
  the engine gives one;
- `iterations`: each solver iteration's `solve`, `n` and `residual`, where
  the engine gives them;
- `converged`: for each solve, by its name, true or false, and null where
  the engine says nothing;
- `used`: the values the engine used, its effective parameters, each by
  `section :: keyword` as the input femkit wrote names it. Elmer's are as
  its echo of its keywords gives them. NGSolve's are the section and key
  of its tables, as femkit's library reports them (§ 14.3);
- `norm`: a result norm by each solve, where the engine gives one.

**One function spells the key of `used`**, `parsing.used`, lower-cased as
Elmer's echo writes it. Every parser uses it, and so does the solve's
check, which joins each parameters row to what was used by it.

**For a loop the engine runs**, each set has a record of its own, of this
shape, in the set's folder.

- A set's record is filled from that set's messages. Its `used` holds
  the values the set used, and those the run's own messages report for
  every set, such as its mesh's.
- `set.toml`'s rows read a set's state from its record, and the read takes
  that record as it takes a set's record in a run of sets
  ([`jobs.md`](jobs.md) § 5.6).
- The run's own record holds what ran before the first set and after the
  last.
- Where the run reached its end with a set short of done, the run's own
  record fails, naming the first such set. The solve's check then fails
  the run under the code of a run of sets, `set-short`, as a run of sets
  does.

The record is separate from the result data. That data stays in the
engine's files, and reaches a script through the parser's read (§ 13.5).

**Where it is filled from.** Elmer's parser fills it from Elmer's own log
(§ 14.2). For an engine whose input is a program, the run's messages,
`messages.jsonl`, stand in for that log. femkit's main loop and the
engine's library write them through the reporting module, and the program
package's status reads them into this same record (§§ 12.4, 12.5).

### 13.5 The read, and the standard form

`read` gives the **standard form**, `form/nodes`: an xarray Dataset, held
by the one check to the form's declaration and kept by the one store. It
is the same for every engine, and it is what the person's `observe.py`
reads.

It runs as a stage of the `read` kind, where the run layer's table runs it
([`jobs.md`](jobs.md) § 1.3). There meshio reads Elmer's VTU (§ 14.2), and
NumPy the nodes NGSolve's library exported (§ 12.5).

### 13.6 What a parser exposes, and the one generic test

**What a parser must expose to the person** is the contract every parser
is held to:

- the standard form: each node's coordinates, each field the formulation
  names, by its declared name (`potential`), and each node's groups, by
  their names;
- the run-status record;
- the values the engine used;
- each group, by its name.

femkit holds every parser to it by **one generic test** of any parser,
over the fixtures it declares, `FIXTURES` in its module:

- for `write`: a case's lines, before any engine, which the match turns
  into the writer input, and the entries its form must hold. The case is
  one for every parser, held once in `femkit/programs/engines/fixtures/`,
  its mesh named as each engine's route names it;
- for `status`: a run's log or its messages, as the engine wrote them,
  measured, with its exit code and the record it must give;
- for `progress`, over the same runs: their parts read one after another,
  as the monitor's pass reads a run that grows, say where the run is as one
  pass over the whole does;
- for `read`: result files the engine wrote, measured, each by the role its
  read is handed it under, with the log or the messages of the run that
  wrote them and each group's regions. It also holds the standard form
  they must give: its nodes, its groups, and a coordinate's least or
  greatest over a group's nodes, `left.x.max`. The read runs as its stage
  runs it, where the run layer's table runs it, so in the engine tier
  ([`testing.md`](testing.md) § 1).

So adding an engine is its files (§ 11), and the test takes it without an
edit.

### 13.7 What crosses the boundary

What engine code imports is [`framework.md`](framework.md) §§ 1 and 1.1's.
What a read needs of its environment is imported in the function that
reads ([`framework.md`](framework.md) § 1.1, rule 1). In a job, engine code
runs with `form.py`, `parsing.py` and the stage programs' modules beside
it, and `reporting.py`, which writes and reads a run's messages (§ 12.4).

Every document crossing the boundary is defined once, in the standard
library only, with a `schema` number, in `femkit/programs/`:

- the writer input, and the form `write` returns, with the markers femkit
  renders: in `femkit/programs/engines/form.py`, the one home of the form's
  schema, as the check summary is in `femkit/programs/summary.py`
  ([`envs.md`](envs.md) § 6.4);
- the run-status record and every stage program's documents: in
  `femkit/programs/documents.py`. That module builds and checks each, and
  lies beside every femkit program that runs in a job;
- for an engine whose input is a program, the case's tables: their
  sections, what each is written for and their schema number, in the
  tables' layout of femkit's one program package, their one home (§ 12.1).

### 13.8 What femkit reads of a solve

**What femkit reads of a solve** is its log and its status, through its
engine's parser:

- whether it finished;
- whether its solver converged, in the engine's own word;
- what it reports of the values it used;
- whether the files its form says it writes are there (§ 6.1).

**A solve that finished without converging is `finished`, with a
warning** ([ADR 0027](../decisions/0027-the-translation.md) decision 20).
Its command exited 0 and its outputs are there, so its check
passes. The check writes `not-converged` among its warnings, and
`converged`, true, false or `not reported`, in its record
([`jobs.md`](jobs.md) § 2). "Converged" is a column of its own.
`study flow`, `case show`, `result show` and `result compare` show it
beside each solve ([`models.md`](models.md) § 10.1). Where the engine stops
on it, as Elmer's linear solver past its iteration limit does, the run is
`failed`, with the engine's reason (§ 14.2).

**femkit never reads a field's values.** A field reaches a result only
through the person's script, or through a standard form, each a party with
its own contract ([`models.md`](models.md) § 10.1).

## 14. Each engine: what it was measured to do, and femkit's library for NGSolve

This section holds what each engine was measured to do with the input
femkit writes, the log it keeps and the results it writes. It also holds
femkit's library for NGSolve, the one API the main loop and each
formulation's module build NGSolve's objects through (§ 14.3).

### 14.1 What the engine used

**What the engine used is read from the engine, never echoed**
([ADR 0027](../decisions/0027-the-translation.md) decision 4). The
**effective parameters** are each row of the form's `parameters`: its
default, what the case asked, and what the engine used (§ 7.4).

- Where the engine has its own reading of its input, they are written
  into its run's log before the solve starts.
- femkit's library for NGSolve reads back NGSolve's own objects once set,
  before it solves.
- Where the engine has no reading of its own, what it used is read from
  its log after.

Either way, the solve's check, its parser's status (§ 13.3), reads them,
beside whether the solve finished and its solver converged. It writes them
into its log, the run's `check.log`, with `not reported` where neither
says ([`jobs.md`](jobs.md) § 4). Which way each engine takes is its
parser's:

- Elmer's status reads the values from its log, after the solve (§ 14.2).
- The program package's status reads them from the run's messages, which
  femkit's library writes before it solves (§§ 12.4, 12.5).

Measured with Elmer 26.2 and NGSolve 6.2.2606:

- **Elmer** reads no account of its input before its solve. Its input
  sets `Echo Keywords at End = Logical True` in its Simulation section.
  Its log then holds every value it resolved after the solve, each with its
  section and the region numbers its names became, beside its residuals
  and its `Result Norm`: `body 1 :: target bodies Integer 7`,
  `boundary condition 2 :: potential Real 1.000E+00`. So its values are
  read from its log afterwards.
- **NGSolve** prints nothing by itself. So femkit's library for it reports
  each value it set, read back from NGSolve's own objects, before it
  solves, through the run's messages (§§ 12.4, 14.3).
- **Elmer's `Result Norm`** differs with the number of parts its mesh is
  cut into: 0.5913 on one rank and 0.5808 on two, while the potential at
  the probed points is the same. So it is shown as the engine's word, and
  never compared across rank counts.

### 14.2 Elmer, measured with Elmer 26.2

**What its parser reads of its log.** Elmer's parser fills the run-status
record from Elmer's own log, in these forms:

- the values it resolved, after `ListEchoKeywords`, with
  `Echo Keywords at End` (`boundary condition 2 :: potential Real 1.000E+00`,
  `body 1 :: target bodies Integer 7`);
- each linear iteration's line, its number and residual
  (`       3 0.3780E-01`);
- `ComputeChange: NS (ITER=1) (NRM,RELC): ( 0.59128320 2.0000000 ) :: electrostatics`;
- `StatElecSolver:  Result Norm   : 0.59128319650213923`;
- each solver's `Assembly (s)` and `Solve (s)` lines: its steps, with their
  times;
- `IterSolve: Linear iteration did not converge to tolerance`, the marker
  of a solve that did not converge (below);
- `ALL DONE` and `ERROR::` lines;
- the exit code.

**Its mesh.** ElmerSolver names its mesh `Mesh DB "." "mesh"`, a folder
relative to the folder it runs in. It takes no option naming another.
Started from another folder, it does not find it. So the solve runs from
its run's folder, with its mesh linked there as `mesh`
([`jobs.md`](jobs.md) § 4.1). ElmerSolver reads it so serially, and on two
ranks once the mesh is cut for them ([`mesh.md`](mesh.md) § 3.2).

**Its mesh cut in the solve's own run.** The solve's run holds its mesh as
a folder of the run's own, with a link to each file of the conversion's
mesh ([`jobs.md`](jobs.md) § 4.1, step 4). Measured on two ranks:

- ElmerGrid's cut changes into that folder and writes `partitioning.2/`
  there, beside the linked files;
- the conversion's run is left unchanged;
- ElmerSolver reads the cut there, and its field equals the one-rank field
  node by node to 4e-15.

**Its results folder.** Without a results folder, it writes its default
outputs, `case.result`, `case.ep` and its VTU, into the mesh folder, the
link's target. It writes an `Output File` there even when a results folder
is set. So every Elmer input sets a results folder,
`Results Directory "results"`: the folder of the VTU's file, as
`artifacts.toml` declares it (below). femkit writes no `Output File` and
no restart in an Elmer input. Its `states` and `forbids` say both, and
femkit's check holds them on femkit's own lines (§ 7.7).

**An unknown keyword** written without its type stops it before it
solves.

**Its exit.** Its parser reads its log's `ALL DONE` and `ERROR::` lines,
never the exit alone:

- it exits 0 when it ran through;
- it exits 1 for an error it catches, `STOP 1`, with its log's `ERROR::`
  lines: an unknown keyword, a missing `mesh.names`, or a linear solver past
  its iteration limit
  (`IterSolve: Numerical Error: Too many iterations were needed.`);
- it exits 2 for an error at run time;
- it exits 0 when a solver module it names fails to load, its log ending
  with the loader's errors.

**A linear solve that stops at its iteration limit**, measured on the
Laplace square. While `Linear System Abort Not Converged = False` lets the
run go on, it exits 0, its log ends `ALL DONE`, and its results are
written. It says so only from `Max Output Level = 6` up:
`IterSolve: Linear iteration did not converge to tolerance`, absent at 5.
So every Elmer input states `Max Output Level = 6`, its declared default,
and that line is the parser's marker of `not-converged`. Elmer's own
default, the solve aborting there, is the `failed` run above.

**Its results.** With `Results Directory "results"`, its VTU is
`results/case_t0001.vtu` on one rank. On N ranks it is
`results/case_t0001.pvtu`, with one piece for each rank,
`case_<N>np<k>_t0001.vtu`. So the artifact is the folder, the same for any
process count, and Elmer's read takes the one VTU or each piece. The VTU is
written by the `ResultOutputSolver` its input names, with
`Output Format = vtu` and `Output File Name = "case"`, and there is no VTU
otherwise. That folder is the one `artifacts.toml` declares for
`solve/elmer-vtu`, and the writer takes the folder's name from it
(§ 7.1).

**Its cells' IDs.** With `Save Geometry Ids = Logical True` in that
solver's section, each cell of the VTU carries the integer `GeometryIds`:

- a body's cell carries its Body section's number in the input (`1`, where
  the mesh numbers the body 7);
- a boundary's cell carries its Boundary Condition section's number plus
  100 (`101`–`103`, whatever the mesh's 11 to 13). The offset,
  `BC Id Offset`, is raised tenfold while it is not above the number of
  bodies (`VtuOutputSolver.F90`);
- a cell carries the section's own `Geometry Id`, where the section states
  one.

Without it, the VTU carries no cell data. meshio 5.3.5, in `toolbox`, reads
the one-rank `.vtu`: its `potential` at each node, its cells and their
`GeometryIds`. It does not read the `.pvtu`. It reads each piece of it
alone.

**The coordinates' scaling.** `Coordinate Scaling = 0.001` in its
Simulation section multiplies the mesh's coordinates as it reads them
(`MapCoordinates: Scaling coordinates: 1.000E-03 1.000E-03 1.000E+00`).
The square meshed in millimetres and so scaled gives the metre square's
potential at (0.25 m, 0.5 m), 0.25 V, against 2.5e-4 V unscaled. Its VTU's
coordinates are the scaled ones, in metres.

**Its direct solver.** `Linear System Solver = Direct` with
`Linear System Direct Method = MUMPS` runs on one rank and on two. UMFPACK
and Banded run on one rank too. Each gives the probed potential to the
digits Elmer prints.

**Its element.** `Element = "n:1"` in the solver's section puts one nodal
unknown on each node of the mesh's own elements, and gives the same
`Result Norm` as none. `Element = "p:1"` stops it at once
(`StatElecSolver_init: No support for p-elements in solver!`). So Elmer's
element row spells a first-degree Lagrange element so: the one line
spelling the element's family and its degree, each handed. Another degree
is `unsupported` by its row (§ 6.2). A family that cannot build
electrostatics' H¹ is an error of `project check`, `wrong-element`, and has
no row ([`models.md`](models.md) § 6.4).

**Its coordinate system** has no measurement, for a 3-D frame, `full`, or
for `axisymmetric`. Its rows spell them `Coordinate System = Cartesian` and
`Axi Symmetric`. No 3-D run and no axisymmetric run of femkit's is
recorded. Which coordinate Elmer takes as the radius, against the axis the
component's `[frame.symmetry]` names, is not measured. The axis is not
handed to its writer (plan § 4, item 18d).

### 14.3 femkit's library for NGSolve

**femkit's library**, `femkit_ngsolve.py`, holds one API
([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)).
The main loop calls five of its functions, and every module builds through
it (§ 12.3). Each function takes the case, then the step and the physics
where it reads their tables, then the mesh. It builds one piece in
NGSolve's own objects:

| function | takes | builds |
|---|---|---|
| `load(path)` | the tables file | the case: the tables, read by Python's `tomllib`, its schema number checked against the tables' layout |
| `mesh(case)` | `[case]`'s mesh, its order and, where the route gives them, its shapes | the mesh its route gives, with every group's name (below) |
| `setting(case, step, physics, key)` | the section of what it names: `[case]` with no step named, the step's with no physics, and else the physics' | one of its settings, such as the steps' order, a step's kind or the meaning of a physics' dimension |
| `space(case, step, physics, mesh, unknown)` | the step's numerics; the physics' `fixed` sections | the unknown's space, its element and order from the numerics, held on every fixed group (below) |
| `coefficient(case, step, physics, mesh, property)` | the physics' `coefficient` sections | the property as a coefficient over the bodies, one value on each body region (below) |
| `constant(case, name)` | `[constants]` | the constant's value |
| `fixed(case, step, physics, mesh, solution)` | the physics' `fixed` sections | the unknown's field set to each fixed face's value on the union of its regions, and to each fixed body's throughout them (§ 14.7) |
| `fluxes(case, step, physics, mesh, test)` | the physics' `flux` sections | the sum of each face's term, its value times the test function over the union of its regions |
| `sources(case, step, physics, mesh, test)` | the physics' `source` sections | the sum of each body's term over the union of its regions |
| `solve(case, step, mesh, parts)` | the step's kind and numerics | the step's solve: its fields by name |
| `export(case, mesh, fields)` | `[case]`'s export file | `nodes.npz`, the export, in the one form femkit's program package gives it, which its read takes (§ 12.5) |

**Its mesh.** `mesh` reads the mesh by the name its file is linked under,
as `artifacts.toml` declares each type's file, from one table of the
library's readers.

- Netgen's `mesh.vol` is loaded. It is the mesh on the route from the
  geometry, every group's name kept ([`mesh.md`](mesh.md) § 3.4).
- Gmsh's `mesh.msh`, the MSH 2.2, is read by Netgen's `ReadGmsh`. It is the
  mesh on the route from a component's own mesh
  ([`mesh.md`](mesh.md) § 3.3).
- The engine tier's NGSolve runs read each.
- It reads the mesh as it is, in your drawn unit.
- Where `[case]` names the shapes, it sets them as the mesh's geometry,
  and bends the mesh to `[case]`'s order by NGSolve's `Curve`.
- It reports the order read back from the mesh where it bent it, and as
  handed otherwise.
- A shapes' file that does not read stops it, with Netgen's own error.

**A group** is taken by each function as the union of its regions, as the
mesh report `[case]` names lists them. Each region's name is escaped as
NGSolve's selection by name needs ([`geometry.md`](geometry.md) § 5.1). The
value a function reads back from NGSolve's objects is read at a point of
those regions.

**A fixed group** is a face or a body by its level, and is held on the
union of its regions. `space` holds every fixed face through the space's
Dirichlet boundaries. On every fixed body, it takes the body's unknowns out
of its free ones (§ 14.7).

**A region two groups share** ([`geometry.md`](geometry.md) § 5.1):

- `coefficient` takes, on each body region, the value of each group that
  holds the region and gives one. That is one value there, since the
  groups check stopped two. On a region a held body covers, where no
  answer depends on it, it takes the value of the first such group by
  name.
- `fixed` sets one value on a shared region, since the groups check
  stopped two.
- `fluxes` adds both terms on a region two faces share, as Elmer adds
  them.
- `sources` adds both terms on a region two bodies share.

**NGSolve's sections** name how femkit's library applies a value:

- `fixed`, by `fixed`, and `space` holds the face;
- `flux`, by `fluxes`;
- `source`, by `sources`;
- `coefficient`, by `coefficient`;
- `natural`, which no function takes.

Beside them are the sections of the case, the constants, a step, a physics
and the numerics. They are the closed list the tables' layout holds, each
with what it is written for (§ 12.1).

**Its threads.** It solves inside NGSolve's task manager, which reads
`NGS_NUM_THREADS`, the thread variable of the environment it runs in, and
takes every core where it is unset, as measured with NGSolve 6.2.2606.

**The values it reports.** Each function reports, through the reporting
module's `values` (§ 12.4), every value it reads from the tables, once it
is applied. It is read back from NGSolve's objects where they hold it, and
otherwise reported as it was handed to NGSolve. So the run-status record's
`used` holds what NGSolve used, and the solve's check prints it beside what
was asked, as for Elmer (§ 14.1). A value no function read is "not
reported". A section with no entry reports nothing, since nothing is set.

**Its terms** are the formulation's weak form in femkit's convention, so
NGSolve's sign rows are measured against them (§ 6.2).

### 14.4 NGSolve, measured with NGSolve 6.2.2606

**Its direct solver.** A matrix's `Inverse()`, without a solver named,
aborts the process unless MPI was started. So a solve's tables always name
its direct solver, `sparsecholesky` or `umfpack`, from its solver's row,
and the library holds no solver of its own.

**Its tables.** Each row of its definition's translation was written by its
parser, rendered, and solved by femkit's main loop on a Netgen mesh of the
unit square: its left side at 0 V, its top and bottom insulating, and the
kind on its right side.

- `potential`, in a `fixed` section, holds 1 V there.
- `surface_charge` of ε0, in a `flux` section, holds 1 V, its sign -1, and
  `normal_flux` of ε0 holds -1 V, its sign 1, since the library's weak
  form adds Φ = n · D outward on a face (§ 6.2).
- Two bodies of relative permittivity 1 and 4, the face between them
  `interface`, a `natural` section alone, hold 0.8 V on that face, the
  layers in series.
- `full`, on the unit cube held at 0 V and 1 V on two opposite faces,
  gives φ = x at every node within 9e-16 V.

Through femkit, `laplace_square` gives 0.5 V at the centre of every case,
within 2e-15 V, and `layered_capacitor` its exact field at every node,
within 7e-16 V. Every value NGSolve used, read back from its objects, is
printed by the solve's check beside what was asked, none "not reported".

### 14.5 A value varying in space, in each engine

A value varying in space takes one of two forms in an engine's input
([`models.md`](models.md) § 3.7). A field's formula is written where the
grammar spells every function the formula calls, each listed. Data is
interpolated by the engine onto its mesh. Writing either form is not built
yet (plan § 4, T, slice 4).

**A field's formula** reaches each engine in its own form: Elmer's MATC
expression in the SIF, and, in NGSolve's tables, the form femkit's library
builds a CoefficientFunction from. It is the tree femkit converted, spelled
by the engine's syntax table (§ 6.4). Each definition in it, and an angle a
function reads, is already converted by femkit ([`core.md`](core.md)
§ 11.1). Its coordinates are the engine's own: in metres for an engine that
takes lengths `scaled`, since it reads its mesh scaled by the one factor it
is handed, and in your drawn unit for one that takes them `drawn`. So the
writer converts and scales nothing.

Each engine's form of a formula was measured, written by hand and held to
its values:

- Elmer 26.2's MATC expression:
  `Charge Density = Variable Coordinate 1, Coordinate 2`, then
  `Real MATC "2*pi^2*sin(pi*tx(0))*cos(pi*tx(1))"`. The coordinates the
  formula reads are named first, and read as `tx(0)`, `tx(1)`.
- NGSolve 6.2.2606's CoefficientFunction of its coordinates `x` and `y`.

**Data** reaches each engine in the form its reader takes: NGSolve's
`VoxelCoefficient` on a regular grid, and Elmer's file of points for
`DataToFieldSolver`, which its writer renders from the data it is handed
([`models.md`](models.md) § 3.7).

**NGSolve 6.2.2606's form of data** was measured:
`VoxelCoefficient(start, end, values, linear=True)`.

- `values` has shape (ny, nx), x running fastest, sampled at
  `linspace(start, end, N)` along each coordinate, both ends included.
- It was measured exact at the samples for a linear field, and wrong when
  the array is sampled at cells' centres or transposed.

So NGSolve takes data on a regular grid alone, each coordinate evenly
spaced. An array not so is `unsupported` in it.

**Elmer's readers of data** are not measured yet (plan § 4, T):

- Elmer's `DataToFieldSolver`, in Elmer as femkit builds it, reads a file
  of points, `x y z value`, and fits them onto the mesh by a Galerkin
  projection. This was found in its source, not run. So Elmer's data line
  is `unsupported`, as it is not measured yet.
- Elmer's own tables over one coordinate are not measured.
- Elmer's NetCDF readers, `GridDataReader` and `UGridDataReader`, are in
  femkit's Elmer, built with Elmer/Ice and NetCDF
  ([ADR 0004](../decisions/0004-elmer-stability-first-baseline.md)). How a
  case's data reaches them is not measured.

**Not measured yet** either:

- each function's spelling beyond `sin`, `cos` and `pi`, held to the
  formula's values at given points before a row declares it;
- how the array reaches NGSolve's library: the netCDF file read there, or
  a form its grammar renders (plan § 4, T).

### 14.6 Groups by name

**Each input names each group by its name** (§ 7.1). How each engine
resolves the name was measured with Elmer 26.2 and NGSolve 6.2.2606, on
the Laplace square:

- Elmer's SIF has `Use Mesh Names = True` in its Simulation section, and
  `Name = "<group>"` in each Body and Boundary Condition. It maps each
  section to the body or boundary of that name, through the `mesh.names`
  ElmerGrid wrote. It does so whatever the sections' numbers, the names
  winning over their order, and without regard to case (`Left` mapped
  `left`), on one rank and on a mesh cut for two. Without `mesh.names` it
  stops at once.
- NGSolve selects a region by its name. femkit's library selects a group
  as the union of its regions, as the mesh report lists them (§ 14.3).

**A misspelt name is dropped by both engines without a word.**

- Elmer exits 0 with a wrong answer: the misspelt boundary is left free,
  and the potential is 1 V everywhere. It says so only at
  `Max Output Level = 20` (`Could not map name to Body nor BC`).
- NGSolve leaves the boundary free, its held degrees of freedom fewer (133
  free of 144, against 122).

So no name reaches the engine that its mesh lacks, by three checks femkit
has:

- `project check` holds each name a physics uses to the component's
  promised groups ([`models.md`](models.md) § 5.1);
- the route's last stage, which writes the engine's mesh report, holds
  every promised group of each level it keeps in that report
  ([`mesh.md`](mesh.md) §§ 2, 3.1);
- a line on a group of a level the route does not keep is `unsupported`
  (§ 5).

**A group sharing a piece with another** is
[`geometry.md`](geometry.md) § 5.1's: what a statement means on a shared
piece, what each route keeps of one, as measured, the converter's check
that stops where its tool does not keep one, and the groups check that
stops, before the engine, a solve that gives one piece two values or leaves
a body piece with no material.

### 14.7 A body held at a potential

A condition whose kind fixes the unknown itself, standing on a body
([`models.md`](models.md) § 4.3), holds every unknown of the body at its
value, its surface's among them
([`electrostatics.md`](../science/electrostatics.md) § 3.1). Each engine
states it its own way, by the kind's `body` row:

- **Elmer**, in the body's Body Force section, by the variable's own name,
  `Potential = v`: a Dirichlet condition for a body, as the ElmerSolver
  Manual states it ("Dirichlet-like conditions for bodies", § 8.1, p. 47).
- **NGSolve**, in the body's `fixed` section of its tables, as a face's. A
  face is held through the H¹ space's Dirichlet boundaries, which take
  boundary names alone. A body's unknowns are held another way: they are
  taken out of the solve's free unknowns. The space's unknowns on the
  body's region, `FESpace.GetDofs(region)`, are cleared from its
  `FreeDofs()`, in the library's `space`. Cleared there, in place, they
  stay cleared for the solve, as measured with NGSolve 6.2.2606. femkit's
  library sets the field on the body's region as on a face,
  `GridFunction.Set(..., definedon=region)`, in its `fixed`.

**The engine tier holds both rows** on the layered capacitor's slab, its
left side at 0 V and its right layer a body held at 1 V, which gives
φ = min(2x, 1), 2x in its left layer. First-degree elements hold that
answer, the mesh conforming at x = 0.5 m, so every node lies within
round-off of it: at most 3.3e-16 V in Elmer 26.2 and 5.6e-17 V in NGSolve
6.2.2606 ([`testing.md`](testing.md) § 1).

**Each property of the held body is unspecified**, never read of the
person's material ([`materials.md`](materials.md) § 6). An engine whose
input needs a value there to assemble its system, though no answer depends
on it, is given its map's placeholder. Every property's `body` row states
it, ready before any study needs it (§ 6.2, `unspecified`).

- Elmer's Material section of that body takes it, since Elmer 26.2's
  electrostatics solver stops on a body whose material holds no
  permittivity.
- NGSolve's `coefficient` section of it takes it, since femkit's library
  builds a coefficient over every body of the mesh and refuses a body with
  no value.

Each is marked unspecified in the comment above its line. In Elmer 26.2, a
placeholder of 1 and one of 7 gave the same answer.
