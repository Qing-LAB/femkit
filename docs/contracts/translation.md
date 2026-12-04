# Translation — from your files to each engine's instructions

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** how `study match` and `study prep` turn your engine-neutral
files into one engine's instructions. It decides the four parts of that
work, the folders and file names they use, their naming rules, and the
outcome of each line you wrote. It also decides how your scripts read
values (`defs`), how femkit offers those names while you edit, and how the
mechanism is extended.

## The short version

| rule | § |
|---|---|
| Translation has **four parts**: the **keys** you write, each engine's **map**, the engine's **grammar** and the **outcome** of each line | 1 |
| **Only the map decides** what an engine is given. The grammar spells the engine's file and decides nothing | 1, 7 |
| The engine is chosen before prep. `study match` shows each line's outcome before prep, and prep applies the chosen engine's map. Nothing guesses what an engine would do | 2 |
| Each layer of prep is declared data, applied by one generic program. Where data cannot say it, a named function of the engine's parser spells the line, and the row still gives the outcome | 1, 2 |
| A file or folder is named by what you type. A row of a map is named by its **map key**, which starts with the table you write the line in | 3, 4 |
| Each row gives one of four outcomes: `exact`, `approximated`, `left_out` or `unsupported`. A row no run has checked yet is written all the same, with a note | 5, 6 |
| **The map is complete.** femkit checks each map when it loads it, and its tests hold every map complete. A missing row is femkit's defect, never a refusal you meet | 8 |
| Every script of yours reads values one way: `import project.definitions as defs` | 9 |
| What a script reads is read from its code, and its stage is handed those values alone | 9 |
| femkit offers the names under `defs` while you edit: on the page, in your own editor, and on the command line | 10 |
| A new engine, formulation or key is **added as files**. The tests list every row it still lacks | 11 |

## 1. The four parts

```mermaid
flowchart LR
  files["your files<br/>(engine-neutral)"] -->|project check| keys["the keys"]
  keys --> case["the case's values<br/>(in SI)"]
  case -->|"study match · study prep --engine E"| map["E's map<br/>a row for each key"]
  map --> grammar["E's grammar<br/>parser.py, write"]
  grammar --> input["E's input"]
  map --> outcome["each line's outcome<br/>study match · preview · prep"]
```

| part | what it is | form | where |
|---|---|---|---|
| **keys** | everything you write that reaches an engine: a formulation's constants, the material properties it reads, its condition and source kinds and their parameters, the meaning of a dimension, the step kind, the numerics and the mesh recipe's settings. Each key is declared once, where femkit declares it (§ 3) | data | the formulations, the property list, and the schema of each part |
| **map** | what one engine does with each key, at each level of group the key can stand on | data | `femkit/data/engines/<engine>/` |
| **grammar** | how the engine's file is spelled: its sections, their numbers and links, quoting and comments. For an engine whose input is a program, the file is the case's tables, which femkit's own program for the engine reads (§ 7) | code that decides nothing | the engine's parser, `femkit/engines/<engine>/parser.py`, its `write` |
| **outcome** | what happened to each line you wrote | a report | `study match`, the preview of each solve, and prep's result |

**Only the map decides.** For each key, the map says whether its line is
written as you stated it, written another way, left out, or cannot be
written. It says which section the line goes in and how it is spelled.
The grammar puts each row's line where the row says. It holds no rule of
its own about what the engine takes, and it refuses nothing of its own.

**A named function where data cannot say it.** Some lines need logic a
table cannot hold, such as the mesh's folder as Elmer names it. Such a row
names a function of the engine's parser in its `hook` field (§ 6.2). The
function spells the line. The row still gives the outcome. For an engine
whose input is a program, a value its program builds as an object is built
by femkit's library, from the section the row names (§ 6.2). No hook
writes code for it
([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)). A field's formula needs
no hook: the engine's syntax table spells it, as data (§ 6.4).

**femkit does not judge what you set up.** A map states facts about an
engine's input: what it has a place for, and how it spells it. It never
judges whether your geometry, physics or materials are right
([ADR 0033](../decisions/0033-a-finding-is-a-fact.md)).

## 2. Where it runs

**The engine is always chosen before prep.** `project check` holds your
files to the keys femkit declares, and it needs no engine. Then:

- `study match STUDY --engine E` applies `E`'s map to every case of the
  study and shows each line's outcome. It writes nothing
  ([`models.md`](models.md) § 6.2).
- `study prep STUDY --engine E` applies the same map and writes `E`'s
  input for each solve.

Nothing predicts what an engine would do with a line its map does not
cover, because the map covers every line (§ 8).

What `study prep --engine E` does for each case:

1. It resolves every value of the case: your definitions, the axes' values
   and the materials at the case. Each is converted into SI by femkit's one
   converter of units ([`core.md`](core.md) § 11).
2. It derives the case's stages from `E`'s plan
   ([`definitions.md`](definitions.md) § 4.8).
3. It finds the row of `E`'s map for each line of the case. It finds it by
   the line's map key, the level of the group the line stands on, its
   choice, and the form its value is written in (§ 6.2).
4. It converts each value into the unit its row gives.
5. The grammar writes `E`'s input from the rows, each value with the sign
   its row gives, in the engine's own way: Elmer's negated in its syntax,
   NGSolve's tables holding the negated number. The comment above it keeps
   the value as written. femkit checks the text it wrote
   ([`models.md`](models.md) § 9.1).
6. It records each line's outcome, and writes the values each stage's
   scripts read (§ 9).

**What you see.**

- `study match` lists each line with its outcome, whether a run has
  checked its row, and whether it is proven on this machine
  ([`models.md`](models.md) §§ 6.2–6.3).
- The preview of each solve shows its input, with each value's origin
  above its line.
- Prep's result lists every note, and every solve held back with its
  reason.
- A line left out is also a comment in the input, where the line would
  stand: `! not written: Elmer reads a material on a body alone`.

**A line that cannot be written holds back only its solve.** Every other
stage is written. The solve reads `held_back`, prep carries one warning,
`match-open`, for the line, and prep exits 0 ([`models.md`](models.md) § 7).
Until the map is built, such a line refuses the whole `study prep`, as
[`models.md`](models.md) § 7 says.

**A check after prep is plan § 4, H's.** H reads a study once it is prepped
and its geometry is built, and it gives hints, never findings. The
translation gives no hint.

**The same mechanism at every layer of prep.** Each step from one layer to
the next is declared data, applied by one generic program:

| from | to | declared in | applied by |
|---|---|---|---|
| your files | the case's values | the keys; your `[definitions]` ([`models.md`](models.md) § 3) | `project check`; prep's case step ([`models.md`](models.md) § 5.3) |
| the study's structure | stages and jobs | the engine's plan, in its `engine.toml`; the stage kinds, `stages.toml` ([`workflow.md`](workflow.md) § 2) | prep's stages step |
| the mesh recipe | the mesher's own calls | each mesher's rows (§ 6.5) | the mesher's program ([`geometry.md`](geometry.md) § 8) |
| physics, materials and numerics | the engine's input | the engine's map | the engine's grammar, `write` |
| the engine's result files | femkit's standard form | the standard form's declaration, in `artifacts.toml` | the engine's parser, `read` ([`models.md`](models.md) § 9.1) |
| the case's values | your scripts | the values each script reads (§ 9) | `defs` |

Two of these layers are code by nature. A mesher's program turns the recipe
into the mesher's own calls, and a parser's `read` turns the engine's
result files into femkit's standard form. Each still states its outcome as
data: a mesher in its rows, and `read` in the form's declaration.

## 3. Folders and file names

```text
femkit/data/
├── formulations/<formulation>.toml      a formulation's keys: its constants, the properties it
│                                        reads, its condition and source kinds (models.md § 4.3)
├── properties.toml                      the property list: every material property (materials.md § 1)
├── engines/<engine>/                    one engine's translation, and nothing about installing it
│   ├── engine.toml                      what holds for every formulation of the engine (§ 6.4)
│   └── formulations/<formulation>.toml  its map of one formulation (§ 6.1)
├── meshers/<mesher>.toml                a mesher: what it reads and writes, the levels it keeps,
│                                        and a row for each setting of the mesh recipe (§ 6.5)
├── converters/<converter>.toml          a converter: what it reads and writes, and the levels it keeps
└── environments/<environment>.toml      how an environment is installed, and `engine`, the
                                         engine whose solves run in it (envs.md)

femkit/engines/<engine>/
├── parser.py                            the engine's grammar, `write`, and its `status` and `read`
├── solve/                               for an engine whose input is a program, each an entry or a
│   ├── main.py                          module of programs.toml: the main loop over the case's steps,
│   ├── femkit_<engine>.py               femkit's library, one API, each function taking a table,
│   ├── tables.py                        the tables' levels and schema number, which write imports too,
│   └── formulations/<formulation>.py    and one module for each formulation (models.md § 9.1)
└── fixtures/                            the measured runs that check its rows
```

- **A name is what you type.** `--engine elmer` names `engines/elmer/`.
  `formulation = "electrostatics"` names `formulations/electrostatics.toml`
  and `engines/elmer/formulations/electrostatics.toml`. An engine's data
  folder and its code folder carry the engine's name.
- **One link between an engine and its environments.** An environment's
  file names its engine, `engine = "elmer"`, and nothing else states that
  link. One engine may have several environments, such as `elmer` and
  `elmer-cuda` ([`envs.md`](envs.md)).
- **Each kind of content in one place.** A key is declared where femkit
  declares it. What one engine does with a key lies in `engines/<engine>/`.
  How a tool is installed lies in `environments/`. How the engine's files
  are spelled lies in its `parser.py`.
- **The shape of each file is its schema model's.** The fields of a row,
  the tables of a map key, the levels and the outcomes are closed lists of
  the one schema model of a map, which the definitions domain loads
  ([`definitions.md`](definitions.md)). No other file lists them.

Not built yet (plan § 4, T, "The map"). Today Elmer's plan and its rows lie
in its environment file, `femkit/data/environments/elmer.toml` (`[plan]`,
`[inputs.*]`), keyed by key alone with no level. A converter states the
levels it keeps as numbers, `hands`.

## 4. Naming rules

**A map key** names one row of a map: `<table>.<name>[.<parameter>]`. Its
first part says where you write the line:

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
| `mesh` | a setting of a mesh recipe | `mesh.size`, `mesh.growth` |
| `femkit` | nothing: a value femkit hands the engine itself | `femkit.mesh`, `femkit.scaling`, `femkit.results` |

- A name is lowercase ASCII in `snake_case`: the name femkit declares the
  key by.
- A map key names a row, never a place in your files. A message about a
  line of yours names it by its origin, the file and key you wrote it in
  ([`projects.md`](projects.md) § 5):
  `physics:electrostatics:conditions.right.value`. A message about a row
  names its map key.

**Choices.** A key whose value is one of a list of words has a row for each
word.

- A choice is the word exactly as you write it: `"per unit depth"`,
  `"direct"`.
- A choice made of two keys joins their values with `/`, in the order the
  key's table states them. `numerics.element`'s `"lagrange/1"` is the
  family `lagrange` at degree 1.
- `"*"` stands for every choice that no other row of the key names. It lets
  a map cover an open list, such as every degree.

**Levels.** A group's level is how many dimensions it lies below its
component's frame:

| level | in 3-D | in 2-D |
|---|---|---|
| `body` | a volume | a surface |
| `boundary` | a surface | a curve |
| `two_below` | a curve | a point |
| `three_below` | a point | — |

A level is read from the group's declared dimension. It says nothing about
where the group lies. Meshers, converters and maps name levels by these
words alone.

**Outcomes** are `exact`, `approximated`, `left_out` and `unsupported`
(§ 5).

**Reserved names.**

- A level, an outcome and `"*"` are never a key's parameter or a choice.
- The names femkit gives under `defs` (§ 9) are never the name of one of
  your definitions. `project check` says so at the definition.

## 5. Outcomes

| outcome | what it means | what prep does | what you see |
|---|---|---|---|
| `exact` | the line is written as you stated it | writes it | the line and its origin, in the preview |
| `approximated` | the line is written another way | writes it | a note saying exactly what was done, in `study match`, the preview and prep's result, and as a comment above the line |
| `left_out` | the engine's input has no place for the line, and the rest of the solve stands without it | writes the rest of the solve | a note saying why, in `study match`, the preview and prep's result, and as a comment where the line would stand |
| `unsupported` | the engine's input has no way to state the line, and the solve would answer a different problem from the one you wrote | holds back that solve: `held_back`, one warning `match-open`, prep exiting 0 ([`models.md`](models.md) § 7) | the row's reason, in `study match`, the preview and prep's result |

**Checked or not.** A row is checked when a measured run on a small exact
problem holds it: its line, and the exact answer femkit's convention gives
(§ 8). Its `checked` field names that run. A row that is not checked yet is
written all the same, and prep adds the note "not checked by a run on
`<engine>` yet". A row is never refused because no run has checked it
([`../process/conventions.md`](../process/conventions.md) § 2, "what is not
measured keeps working").

**Checked and proven are two facts.**

- A row's `checked` is femkit's own. A run in femkit's fixtures showed that
  the row's line means what femkit's convention says.
- A proof is this machine's. `formulation record` recorded that this
  machine's install of the engine reproduced the formulation's benchmarks
  ([`models.md`](models.md) § 6.3).

`study match` shows both. A solve's fidelity names each line that is
`approximated` or `left_out`, and each line whose row is not checked,
beside its proof ([`models.md`](models.md) § 10.1).

**A level the route does not keep.** Each mesher and each converter
declares the levels it keeps, `keeps`. A route of an engine's plan keeps
the levels that every block of it keeps. A line on a group of any other
level is `unsupported`, and its reason names the block that drops the
level. No row repeats this.

**A fact of a group beyond its level.** NGSolve's input gives each element
one name, and what ElmerGrid does with an element two groups share is not
measured ([`models.md`](models.md) § 9.1). So the row for a line on a group
that shares a piece with another group lies in `engine.toml`'s `[groups]`,
keyed `shared`. That fact is known only once the geometry is built, so
where the row is applied is settled with the map (plan § 4, T, "The map").

**Two lines on one keyword.** Two rows may name one keyword: Elmer's
`normal_flux` and `surface_charge` both write `Surface Charge Density`. A
group carries one condition, so the two never meet in one section. Two
sources on one body can meet there. The match, which applies the map's rows
to a case (§ 2), finds the two rows writing one keyword in one section. It
gives both lines `unsupported`, and the reason names both: the engine's
input holds one value there. The grammar never sees them.

**An engine that does not solve the formulation.** `engine.toml` lists the
formulations the engine solves. An engine that does not solve a study's
formulation is not among the engines that can solve the study, which
`project check` shows. `study prep --engine` refuses it, as it refuses an
engine whose plan cannot make the study's mesh
([`models.md`](models.md) § 6.5).

**Lines of your own.** What you state under `[solve.<engine>]`
([`models.md`](models.md) § 6.4), and a customization
([`models.md`](models.md) § 8), are no keys of femkit's and have no row.
`study match` shows them as `engine-only` and `customized`. The grammar
writes them as you stated them, and the preview marks them as yours. Not
built yet (plan § 4, M8).

## 6. The map

### 6.1 One file per formulation per engine

`engines/<engine>/formulations/<formulation>.toml` holds:

- a row for every key of the formulation, and of `meaning`, `conventions`,
  `steps` and `numerics`, at every level and choice the key has (§ 4);
- `fixed`: each line that every input of this formulation states, whatever
  you wrote;
- `[defaults]`: each value the engine reads that no file of yours states,
  with why it holds;
- `writes`: the files a solve of it writes, by their artifact type
  ([`workflow.md`](workflow.md) § 2.1).

A key that stands on a group has a row for each level. A key with choices
has a row for each choice. Any other key has one row, its own table.

### 6.2 A row

| field | holds | required |
|---|---|---|
| `outcome` | one of the four (§ 5) | always |
| `section` | the section of the engine's input the line goes in: one that `engine.toml` declares. The grammar places it for the line's step, physics and group: Elmer numbers it, `Boundary Condition 2`; NGSolve's names its step, physics and group, `steps.potential.electrostatics.fixed.left`, and its own name says how femkit's library applies the value ([`models.md`](models.md) § 9.1) | for `exact` and `approximated` |
| `keyword` | the engine's keyword: for NGSolve, the key in its section, such as `value` | where the line spells a value or a word |
| `word` | the engine's own word for a choice, written as the engine writes its words | for a choice the engine spells as a word |
| `sign` | `1`, or `-1` where the engine's keyword takes femkit's value negated | with `keyword` and a value |
| `unit` | the unit the keyword takes. femkit converts the value into it | with `keyword` and a value |
| `when` | the choice of another key that this row needs: `{ "numerics.solver.kind" = "iterative" }` | optional |
| `forms` | for a value you may write as a field's formula or as data ([`models.md`](models.md) § 3), and for a material's data given as a table or a model ([`materials.md`](materials.md) § 3): the outcome of each such form, with its own `hook`, `note` or `why` | where the key takes such forms |
| `note` | what was done, in one plain sentence | for `approximated` and `left_out` |
| `why` | why the engine's input cannot state the line, in one plain sentence | for `unsupported` |
| `checked` | the measured run in the engine's fixtures that holds the row | where one does |
| `hook` | the name of the parser's function that spells the line | where data cannot spell it |

- A row's value is the value you wrote, converted into its `unit` and
  multiplied by its `sign`.
- A row of a key that has no value, such as `conditions.insulating`, writes
  its section alone, naming its group.
- A row whose `when` does not hold for the case writes nothing, and is no
  line of the case.

### 6.3 Fixed lines and defaults

- **A fixed line** is data: `{ section, keyword, value }`, or `word` in
  place of `value` for the engine's own word. It may carry `when`, where it
  holds for one choice alone. The grammar spells its value as it spells
  every value.
- **A default** is a row with a value and a reason:
  `{ section, keyword, value, why }`, or `word` in place of `value`. It may
  carry `when`. The preview shows it as a default, with its reason.
- What holds for every formulation of the engine lies in `engine.toml`. It
  is never repeated in each formulation's map.

### 6.4 `engine.toml`

`engine.toml` states what holds for every formulation of the engine:

- `parser`: its path in `programs.toml`, and the environment its `read`
  runs in; for an engine whose input is a program, also `solve`, the path
  in `programs.toml` of femkit's main loop for it;
- `units`: the engine's unit for each base dimension;
- `syntax`: the engine's syntax table for a field's formula: its spelling
  of each operator, each function, `pi` and each coordinate, and the line
  that names the coordinates a formula reads. The one speller of a formula,
  `femkit/engines/form.py`, spells by it ([`core.md`](core.md) § 11.1);
- `sections`: the closed list of its input's sections, in the order the
  input holds them, each with the level it lies at: the case, a step, a
  physics or a group. The grammar places each at its level. NGSolve's are
  its tables': `case` and `constants` at the case, `step` and `numerics`
  at a step, `physics` at a physics, and the ways femkit's library applies
  a value, `fixed`, `flux`, `source`, `coefficient` and `natural`, at a
  group. Until the map, NGSolve's lie in its definition's `[inputs]`, from
  checklist item 14g, and Elmer's come with the map;
- `states` and `forbids`: what every input states, and what no input
  states. femkit's check of the rendered input holds both
  ([`models.md`](models.md) § 9.1);
- `formulations`: the formulations it solves;
- `[plan]`: the routes that make its mesh and the stage kinds of each, in
  order ([`definitions.md`](definitions.md) § 4.8);
- `fixed` and `[defaults]`: the fixed lines and defaults of every
  formulation;
- the rows of femkit's own values, `femkit.*`: the mesh's folder, the
  coordinates' scaling from the frame's unit, the results' folder and the
  output's name;
- `[groups]`: the row for a fact of a group beyond its level (§ 5).

### 6.5 The mesh recipe's rows

A mesher turns the mesh recipe into its own calls, whichever engine reads
the mesh. So the recipe's rows lie on the mesher, in
`meshers/<mesher>.toml`, under `[recipe]`. Each row holds `outcome`,
`setting` (what the mesher does with the setting, in words), and `note` or
`why` where its outcome asks for one. Every engine whose route uses that
mesher shares its rows.

The `given` mesher passes the component's own mesh through. Its rows are
`left_out`. Their note says that the script's own mesh is used as it is,
at the order its contract declares.

Not built yet (plan § 4, T, "The map"). Today each engine's plan holds
these rows, `[plan.mesh.<route>.recipe]`, and the given route's rows are
`unsupported`.

### 6.6 An example

Elmer's map of electrostatics, in part:

```toml
# femkit/data/engines/elmer/formulations/electrostatics.toml
schema = 1
writes = ["solve/elmer-vtu"]
fixed = [
  { section = "solver", keyword = "Equation", value = "Electrostatics" },
  { section = "solver", keyword = "Procedure", value = ["StatElecSolve", "StatElecSolver"] },
]

[properties.relative_permittivity]
body = { outcome = "exact", section = "material", keyword = "Relative Permittivity", sign = 1, unit = "1", checked = "measured.json#layers" }
boundary = { outcome = "left_out", note = "Elmer reads a material on a body alone" }

[conditions.surface_charge.value]
boundary = { outcome = "exact", section = "boundary_condition", keyword = "Surface Charge Density", sign = 1, unit = "C/m^2", checked = "measured.json#surface_charge" }
body = { outcome = "unsupported", why = "Elmer's input states a surface charge on a boundary alone" }

[sources.charge_density.value]
body = { outcome = "exact", section = "body_force", keyword = "Charge Density", sign = 1, unit = "C/m^3" }

[meaning]
"per unit depth" = { outcome = "exact", section = "simulation", keyword = "Coordinate System", word = "Cartesian", checked = "measured.json#square" }

[numerics.solver.kind]
direct = { outcome = "exact", section = "solver", keyword = "Linear System Solver", word = "Direct" }
iterative = { outcome = "exact", section = "solver", keyword = "Linear System Solver", word = "Iterative" }

[defaults]
direct_method = { section = "solver", keyword = "Linear System Direct Method", word = "MUMPS", when = { "numerics.solver.kind" = "direct" }, why = "the direct solver that runs on one rank and on several" }
iterative_method = { section = "solver", keyword = "Linear System Iterative Method", word = "CG", when = { "numerics.solver.kind" = "iterative" }, why = "conjugate gradients, for the symmetric positive system electrostatics gives" }
```

The source's row has no `checked`: no run has checked it yet, so prep
writes it with the note "not checked by a run on elmer yet".

Not built yet (plan § 4, T, "The map").

## 7. The grammar

The grammar is the engine's parser's `write`
([`models.md`](models.md) § 9.1). It is handed the case's values, each with
its row, the fixed lines and the defaults. It returns the form of the
engine's input, which femkit renders and checks.

- **It spells.** It renders each section `engine.toml` declares, in its
  order. It numbers what the engine numbers: Elmer's bodies, materials,
  body forces and boundary conditions. It links what the engine links: a
  body to its material and its body force. It spells each value by its
  type, and each word as the engine writes its words. It quotes and
  comments in the engine's syntax. It calls a row's `hook` where the row
  names one.
- **It decides nothing.** It writes each row's line in the row's section.
  It writes a `left_out` row's note as a comment where the line would
  stand. It returns an `unsupported` row's reason as the row gives it.
- **A line that no row explains is femkit's defect.** femkit's check of the
  rendered input finds every line made by a row, a fixed line, a default
  or a line of yours ([`models.md`](models.md) § 9.1). A test fails on
  anything else.

**An engine whose input is a program** is written the same way. Its file
is the case's tables, `tables.toml`, sections and entries like any input,
each value's origin above it, and it is checked as any file is
([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md);
[`models.md`](models.md) § 9.1):

- `write` spells the tables: the steps in their order, and each value in
  the section its row names, placed for its step, its physics and its
  group, under its row's keyword. For NGSolve, a section names how femkit's
  library applies the value: `fixed`, `flux`, `source`, `coefficient` or
  `natural`, and a constant goes to `constants`. Its `command` runs femkit's main loop on them.
  It writes no code.
- The main loop, the library, the tables' layout and each formulation's
  module are femkit's programs, entries of `programs.toml`, the same text
  for every case.
- A `left_out` row's note goes into the tables above its key, where the
  preview shows it. An `unsupported` row's reason is returned as the row
  gives it.

The parser's `read` is unchanged. Its `status` also reads the run's
messages, which femkit's main loop for the engine writes
([`models.md`](models.md) § 9.1).

Not built yet (plan § 4, T, "The map"). Today Elmer's `write` places each
value on a body or a boundary in its own code, writes its solver lines and
defaults by keyword in its code, and refuses by name a key it has no row
for.

## 8. Completeness

**Each map is checked when it loads.** femkit loads a map through its
schema model, as it loads every shipped file. The load checks:

- every key femkit declares, at every level some route of the engine keeps
  and at every choice, has a row in every engine that solves the key's
  formulation; each mesh setting has a row on every mesher;
- every row names a key, a level and a choice that exist;
- its `section` is one `engine.toml` declares, its `hook` is a function
  its parser has;
- its `when` names a key and a choice that exist, and its `checked` names a
  run its engine's fixtures hold;
- its `unit` measures what the key's unit measures, and its `sign` is `1`
  or `-1`.

A map that fails its load is femkit's defect. Every command that reads it
stops with an error that names the file, the map key, the level and the
choice. You never meet it as a refusal of yours, because the tests below
load every map first.

**femkit's own tests hold every map**, in the basic tier
([`testing.md`](testing.md) § 1):

1. **Every map loads.**
2. **A changed value changes the input.** For each row written `exact` or
   `approximated`, a test changes its key's value, under each `when` that
   enables the row. It holds that the engine's input changes in that row's
   line, and nowhere else. For a `left_out` row, the input holds its
   comment, and changing the value changes nothing else.
3. **No key that no engine reads.** A key that every engine solving its
   formulation leaves out fails a test: femkit would be asking you for
   something no engine uses.
4. **Each check is a run.** Each `checked` run is held, in the engine tier,
   both to the line the grammar writes and to the exact answer femkit's
   convention gives. So a wrong sign fails a test, never a run of yours
   ([ADR 0027](../decisions/0027-the-translation.md) decision 24).

Not built yet (plan § 4, T, "The map").

## 9. What your scripts read — `defs`

**One import, in every script of yours**: `definitions.py`, a component's
`geometry.py`, an observables part's `observe.py`, a translator's
`translate.py`, and a script you run by hand.

```python
import project.definitions as defs
```

| name | what it is |
|---|---|
| `defs.<name>` | each of your definitions, `[definitions]` in `project.toml`, at the case's values, whether written as a value or computed by a function. Each is in SI, an angle in degrees. An array is an xarray DataArray |
| `defs.frame.<name>` | each of your definitions whose unit is a length, in the component frame's unit, as a geometry script builds in it |
| `defs.constants.<name>` | the constants of the case's formulation |
| `defs.materials.<material>.<property>` | each material's properties at the case, in SI |
| `defs.groups.<group>.dimension`, `.material` | each group the component promises: its dimension, and the material that fills it |
| `defs.conditions.<group>.kind`, `.<parameter>` | each condition of the physics, by its group |
| `defs.sources.<name>.kind`, `.on`, `.<parameter>` | each source of the physics, by its name |
| `defs.mesh.<setting>`, `defs.numerics.<table>.<setting>` | the mesh recipe's and the study's numerics at the case |
| `defs.engine.name`, `defs.engine.units` | the engine whose solve the script reads, and the units its input is written in |
| `defs.engine.groups.<group>.regions`, `.section` | the group in the engine's mesh: its regions as the engine names them (Elmer's whole numbers, NGSolve's region names), and the section of the input that names it, with its number, such as `Boundary Condition 2` |
| `defs.engine.conditions.<group>.<parameter>`, and likewise `.sources`, `.materials` and `.constants` | each value as the engine was given it: in its unit, with its sign |
| `defs.engine.lines` | each line of the engine's input: its `origin`, `group`, `section`, `keyword`, `value`, `translation` (its outcome) and `note` |

**Where each name can be read:**

| script | it reads |
|---|---|
| `definitions.py` | `defs.<name>` |
| `geometry.py` | `defs.<name>` of a definition that is no length, and no array; `defs.frame.<name>` for a length |
| `translate.py` | every name but `defs.engine` |
| `observe.py`, and a script you run by hand in a solve's or an observe stage's run | every name |

- **A length in a geometry script is read in the frame's unit**, as
  `defs.frame.<name>`. Reading it as `defs.<name>`, in metres, is a finding
  at its line. So a geometry is never drawn at the wrong scale.
- **`defs.engine` is one name for every engine**, so one `observe.py` reads
  every engine's solve of a study. A geometry script runs before an engine
  is chosen and serves every engine. A translator is engine-neutral
  ([`workflow.md`](workflow.md) § 2.4). Neither reads `defs.engine`.
- **An array is read where xarray is installed**: in `definitions.py`,
  `translate.py` and `observe.py`. A read of one in `geometry.py` is a
  finding at its line.
- **Your definitions need no row of their own.** A definition reaches an
  engine only through a key of yours that names it, such as
  `value = "bias"` on a condition, and that key has its row. A definition
  that no key names is for your scripts alone, and no engine depends on it.
- **`case` holds the run itself**: `case.run`, the folder of the finished
  solve; `case.forms`, the standard forms its part takes; and `case.study`,
  the study's name ([`models.md`](models.md) § 5.2).
- **The names femkit gives** under `defs` are `frame`, `constants`,
  `materials`, `groups`, `conditions`, `sources`, `mesh`, `numerics` and
  `engine`. A definition of yours never has one of these names.

**What a script reads is read from its code.** femkit's one static reader
of your scripts ([`framework.md`](framework.md) § 5) finds each read of
`defs`, without running the script:

- It reads the whole file, and each module of your project's own packages
  that the file imports ([`models.md`](models.md) § 2), the same way.
- `defs` is imported as `import project.definitions as defs`, and read only
  as a chain of names written out, such as `defs.frame.gap` or
  `defs.materials.oxide.relative_permittivity`. Any other use of it is a
  finding at its line: `getattr(defs, name)`, `vars(defs)`, `defs` handed to
  a function, another name for the module, or `from project.definitions
  import gap`.
- A stage's identity holds the values its scripts read, and no others
  ([`workflow.md`](workflow.md) § 4). Changing another definition redoes
  nothing.
- You no longer list what a script reads: a component's
  `[inputs.definitions]` and an observable's `takes.definitions` and
  `takes.groups` are withdrawn. An observable's `takes.forms` stays.

**A stage is handed only what its scripts read.** Prep writes those values
into the stage's folder, as its values document. The module
`project.definitions`, femkit's own and standard-library only, reads that
document when a script imports it. A read the static reader did not find is
not in the document, so it fails at once, naming the name. It never reads a
value that the stage's identity does not hold.

- **The run adds what only the run knows.** `defs.engine.groups.<group>.regions`
  comes from the mesh's report, which the run reads through the solve's run
  ([`geometry.md`](geometry.md) § 8).
- **A script called once for each set of a loop**, `observe.py` and
  `translate.py`, holds only imports and functions at its top level
  ([`models.md`](models.md) § 5.2). femkit's program binds `defs` to each
  set's values before it calls a function, so each read sees its set.
- **`definitions.py`** runs in femkit's own program at prep, which binds
  `defs` to the values as it computes them ([`models.md`](models.md) § 3).
  It is the same module, bound by the same function.
- **Running a script by hand.** `femkit project stubs` writes the module
  into your project, `<project>/.femkit/python/project/definitions.py`
  (§ 10). With that folder on Python's path, the module reads `values.json`
  in the folder you run in. A stage's run folder holds the one prep wrote.
  Elsewhere you write your own, in the same form: its keys are the names
  above, as the values document's reference page lists them.

The values document's form is defined once, in the stages' documents
module, `femkit/engines/stages/documents.py`, beside every other document
that crosses into an environment ([`framework.md`](framework.md) § 5). Its
owner is `femkit/engines/person/`, which runs every script of yours.

Not built yet (plan § 4, T, "The map"). Today `definitions.py` reads
`defs.<name>`. A geometry script reads its values from a JSON file named on
its command line, in the frame's unit, as its component's
`[inputs.definitions]` lists them. `observe.py` reads `case.defs`,
`case.groups` and `case.engine`, as its `takes` lists them
([`models.md`](models.md) §§ 3, 5.2; [`geometry.md`](geometry.md) §§ 2–3).

## 10. Names offered while you edit

femkit builds one list of every name under `defs`, from the keys, your
`[definitions]`, and, for an engine, its map. Each name carries its type,
its unit, the scripts that can read it (§ 9), and its one sentence. The
list reaches you three ways:

- **On the page.** The editor offers each `defs.` name as you type a
  script, and shows its sentence when you hover over it. It does the same
  for the keys of your TOML files ([`web.md`](web.md) § 8.3). It offers in
  each script the names that script can read.
- **In your own editor.** `femkit project stubs` writes the list as a
  Python stub file, `<project>/.femkit/python/project/definitions.pyi`,
  beside the module itself (§ 9). An editor that reads Python stub files
  completes `defs.` names and shows each sentence once
  `<project>/.femkit/python` is on its Python path. One stub serves every
  script, so your editor offers every name; femkit's check says, at the
  line, a name read where it cannot be read. `project stubs` changes files,
  so it shows its plan and waits for your yes, as every command that
  changes files does ([`api.md`](api.md) § 3). The folder is femkit's,
  written again on each run, and never part of your project's data.
- **On the command line.** `femkit project defs [--study S] [--engine E]`
  prints the list. With `--study`, it adds the names of that study's
  physics, mesh and numerics. The names under `defs.engine` are an
  engine's, so they are listed only for the engine `--engine` names.
  Without it, the list says that it leaves them out and why. It writes
  nothing.

Not built yet (plan § 4, T, "The map").

## 11. Extending it

Each extension is files. No code path is added for one engine, one
formulation or one key.

- **A new engine.**
  - `femkit/data/engines/<engine>/engine.toml`, and a map for each
    formulation it solves.
  - `femkit/engines/<engine>/parser.py`: its grammar, its `status` and its
    `read`, and its fixtures, an entry of `programs.toml` with its version;
    for an engine whose input is a program, its main loop, library and
    tables' layout in `solve/`, entries and modules of `programs.toml`.
  - `femkit/data/environments/<environment>.toml` for each environment it
    runs in, each naming the engine.
  - The load check lists every row it still lacks.
- **A new formulation.**
  - `femkit/data/formulations/<formulation>.toml`, and its science
    document.
  - `engines/<engine>/formulations/<formulation>.toml` in each engine that
    solves it, and the formulation added to that engine's `engine.toml`.
  - For an engine whose input is a program, its module,
    `solve/formulations/<formulation>.py`, answering the one `parts` call,
    an entry of `programs.toml` with its own serial, named among the main
    loop's modules.
- **A new key**, such as a condition kind: one entry where femkit declares
  keys of its kind. The load check then asks for a row in every engine that
  solves its formulation. `unsupported`, with its reason, is a row.
- **A new choice** of a key, such as a step kind: one entry where femkit
  declares the key's choices, and a row in each engine's map, or an engine's
  `"*"` row that covers it.
- **A new section** of an engine's input: its name in `engine.toml`, and its
  rendering in the grammar.
- **A new mesher or converter**: `femkit/data/meshers/<mesher>.toml` or
  `femkit/data/converters/<converter>.toml`, as
  [`definitions.md`](definitions.md) § 4 says, with the levels it keeps
  and, for a mesher, a row for each setting of the mesh recipe.
