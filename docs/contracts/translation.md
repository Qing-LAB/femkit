# Translation — from your files to each engine's instructions

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** how `study match` and `study prep` turn your engine-neutral
files into one engine's instructions. It decides the four parts of that
work, the folders and file names they use, their naming rules, and the
outcome of each line you wrote: written, or lacked by the engine. It
decides what an engine's folder holds and how it loads, and femkit's one
program package, shared by every engine whose input is a program. It also
decides how your scripts read values (`defs`), how femkit offers those
names while you edit, and how the mechanism is extended.

## The translation layer on one page

**What it does.** It turns your study into the chosen engine's input,
runs the engine, and reads its results back into femkit's one result
form. It decides nothing about your physics.

**In:**

- your study: its physics, materials, boundary values and solver
  settings, in femkit's words ([`models.md`](models.md) § 5.1);
- the mesh's group names ([`mesh.md`](mesh.md));
- one table per engine, `[elmer.<section>]` or `[ngsolve.<call>]`, of
  that engine's own options by its own names. Each is handed to its
  engine alone, as you wrote it, after femkit's lines, so yours win
  (§§ 7, 12.1).

**Out:** the engine's input, each line with its origin above it; the
run; and the results, read into femkit's one form.

**An engine plugs in** with four things (§ 11):

- one table, its map: each word you write, with the engine's word, unit
  and sign, one file for each formulation it solves (§ 6);
- one writer, which spells the map's lines as the engine's input (§ 7);
- one runner: the command the writer names, run by the solve's job, and
  the reader of its log, which says how the run went
  ([`models.md`](models.md) § 9.1);
- one reader of its results ([`models.md`](models.md) § 9.1).

An engine whose input is a program, as NGSolve's, brings its library too,
which femkit's one main loop runs (§ 12).

**Units**, each engine its standard way (§ 6.4). Elmer reads the mesh in
your drawn unit and is told the factor to metres. NGSolve takes every
value in your drawn unit: F/mm where you draw in mm.

**`study match`** says which of your words the engine's map has, and
which it lacks, with the map's reason (§ 5). A word the engine lacks holds
back that solve; everything else is still written.

**When the engine fails**, you see its own words and its log. femkit
reads no name and no value of your own options: a wrong one is the
engine's to refuse.

## 1. The four parts

```mermaid
flowchart LR
  files["your files<br/>(engine-neutral)"] -->|project check| keys["the keys"]
  keys --> case["the case's values<br/>(in SI)"]
  map["E's map<br/>a row for each key"] --> match
  case -->|"study match · study prep --engine E"| match["the match (models)<br/>each line's row applied"]
  match --> grammar["E's grammar<br/>parser.py, write"]
  grammar --> input["E's input"]
  match --> outcome["each line's outcome<br/>study match · preview · prep"]
```

| part | what it is | form | where |
|---|---|---|---|
| **keys** | everything you write that reaches an engine: a formulation's constants, the material properties it reads, its condition and source kinds and their parameters, the meaning of a dimension, the step kind and the numerics. Each key is declared once, where femkit declares it (§ 3) | data | the formulations, the property list, and the schema of each part |
| **map** | what one engine does with each key, at each level of group the key can stand on | data | `femkit/data/engines/<engine>/` |
| **grammar** | how the engine's file is spelled: its sections, their numbers and links, quoting and comments. For an engine whose input is a program, the file is the case's tables, which femkit's one program package reads (§ 12) | code that decides nothing | the engine's parser, `femkit/programs/engines/<engine>/parser.py`, its `write` |
| **outcome** | whether each line you wrote is written, or the engine lacks it, and why | a report | `study match`, the preview of each solve, and prep's outcome |

**Only the map decides.** For each key, the map says whether its line is
written, or why the engine lacks it. It says which section the line goes in
and how it is spelled.
**The match applies it.** The match is the models domain's one applier of
a map: it finds each line's row, converts the line's value into the row's
unit and gives it the row's sign (§ 2;
[`models.md`](models.md) § 6.2). The grammar puts each line where its row
says. It holds no rule of its own about what the engine takes, and it
refuses nothing.

**A named function where data cannot say it.** Some lines need logic a
table cannot hold, such as the mesh's folder as Elmer names it. Such a row
names a function of the engine's parser in its `hook` field (§ 6.2). The
function spells the line. For an engine
whose input is a program, a value its program builds as an object is built
by the engine's library, from the section the row names (§ 12). No hook
writes code for it
([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)). A field's formula needs
no hook: the engine's syntax table spells it, as data (§ 6.4).

**femkit does not judge what you set up.** A map states facts about an
engine's input: what it has a place for, and how it spells it. It never
judges whether your geometry, physics or materials are right
([ADR 0033](../decisions/0033-a-finding-is-a-fact.md)).

## 2. What `study match` and `study prep` do, step by step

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
2. It derives the case's stages from `E`'s route
   ([`definitions.md`](definitions.md) § 4).
3. The match finds the row of `E`'s map for each line of the case. It
   finds it by the line's map key, the level of the group the line stands
   on, its choice, and the form its value is written in (§ 6.2).
4. The match converts each value into the unit its row gives, each metre
   in it read as your drawn unit where `E` takes lengths `drawn` (§ 6.4),
   and hands it with its row's sign.
5. The grammar writes `E`'s input from the lines the match gives, its
   **writer input**, each value with its sign spelled in the engine's own
   way: Elmer's as a
   negation in its syntax, NGSolve's tables holding the negated number. The
   comment above each line names its value's origin and femkit's
   convention. femkit checks the text it wrote
   ([`models.md`](models.md) § 9.1).
6. It records each line's outcome in the stage's record (§ 5), and writes
   the values each stage's scripts read (§ 9).

**What you see.**

- `study match` lists each line with its outcome: written, or why the
  engine lacks it ([`models.md`](models.md) § 6.2). It is not built yet
  (plan § 4, T, slice 5).
- The preview of each solve shows its input, with each value's origin
  above its line.
- Prep's outcome lists every note, and every solve held back with its
  reason.

**A line that cannot be written holds back only its solve**, as
[`models.md`](models.md) § 7 says
([ADR 0034](../decisions/0034-the-translation-is-a-map.md)).

**What is reported after prep is a validation's**, where the person adds
one to a study ([`validation.md`](validation.md); not built yet, plan § 4,
H). It reports notices, never findings. The translation gives no notice.

**The same mechanism at every layer of prep.** Each step from one layer to
the next is declared data, applied by one generic program:

| from | to | declared in | applied by |
|---|---|---|---|
| your files | the case's values | the keys; your `[definitions]` ([`models.md`](models.md) § 3) | `project check`; prep's case step ([`models.md`](models.md) § 5.3) |
| the study's structure | stages | the engine's route, in its `engine.toml` ([`definitions.md`](definitions.md) § 4); the stage kinds, `stages.toml` ([`workflow.md`](workflow.md) § 2) | prep's stages step |
| the mesh recipe | the mesher's own calls | the mesher's program, in its tool's terms, and your own options of that mesher, as written ([`mesh.md`](mesh.md) § 1) | the mesher's program ([`mesh.md`](mesh.md) § 3) |
| physics, materials and numerics | the engine's input | the engine's map | the match ([`models.md`](models.md) § 6.2), then the engine's grammar, `write` |
| your own options of the engine | the engine's input, as written | the study's table named after the engine ([`models.md`](models.md) § 5.1); its places, `engine.toml` (§ 6.4) | the match hands them on, and the grammar places them (§ 7) |
| the engine's result files | femkit's standard form | the standard form's declaration, in `artifacts.toml` | the engine's parser, `read` ([`models.md`](models.md) § 9.1) |
| the case's values | your scripts | the values each script reads (§ 9) | `defs` |

Two of these layers are code by nature. A mesher's program turns the recipe
into the mesher's own calls, and a parser's `read` turns the engine's
result files into femkit's standard form. `read` still states its outcome
as data, in the form's declaration.

## 3. Folders and file names

An engine's files, each with what it holds, are listed once, in § 11.
Where femkit's other shipped files lie is
[`definitions.md`](definitions.md) § 1's: the formulations, which declare
the keys (§ 4), the property list, and the meshers' and the converters'
files, which hold the levels each keeps (§ 5).

- **One engine, one folder, one loader.** Everything femkit declares of an
  engine lies in its folder, `femkit/data/engines/<engine>/`: its
  `engine.toml` (§ 6.4) and its map of each formulation it solves (§ 6.1).
  One loader, the catalogue's, reads the folder — its `engine.toml` and its
  maps, each a type of the catalogue's one list with its own model
  ([`definitions.md`](definitions.md) § 2.1) — and returns one checked
  engine (§ 8). Every
  reader of an engine, the match, the grammar, prep's stages step and
  `study match` among them, takes it from that loader, and none reads the
  folder's files on its own.
- **A name is what you type.** `--engine elmer` names `engines/elmer/`.
  `formulation = "electrostatics"` names `formulations/electrostatics.toml`
  and `engines/elmer/formulations/electrostatics.toml`. An engine's data
  folder and its code folder carry the engine's name.
- **Where an engine runs is the run layer's.** Its one table names the
  engine's family, and which environment of the family a job uses is
  [`jobs.md`](jobs.md) § 1.3's
  ([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)).
  No file of the engine's folder names an environment,
  and no environment's file names the engine. An engine the table gives no
  family is a map no environment uses, and it is refused when it loads
  (§ 8).
- **Each kind of content in one place.** A key is declared where femkit
  declares it. What one engine does with a key lies in
  `femkit/data/engines/<engine>/`. How a tool is installed lies in
  `femkit/data/environments/`. How the engine's files are spelled lies in
  its `parser.py`. How the tables of an engine whose input is a program are
  laid out lies in femkit's one program package (§ 12).
- **The shape of each file is its schema model's.** The fields of a row
  and the tables of a map key are closed lists of the one schema model of a
  map, which the definitions domain loads
  ([`definitions.md`](definitions.md)). No other file lists them: the
  declaration of the keys (§ 4) holds an entry for each of those tables,
  refused at load where it leaves one out or names another
  ([ADR 0034](../decisions/0034-the-translation-is-a-map.md) decision 8:
  "the closed lists are the map's schema model's"). Two
  closed lists are shared with femkit's programs, which cannot read that
  model: a group's levels (§ 4) and what a section is written for (§ 6.4).
  Each is held once in femkit's programs, where its section says, and the
  schema model reads each there.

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
| `femkit` | nothing: a value femkit hands the engine itself | `femkit.mesh`, `femkit.scaling`, `femkit.results`, `femkit.report`, `femkit.order`, `femkit.shapes` |

**The keys are declared once, as data**, in `femkit/data/keys.toml`: for
each table of map keys, the closed list the map's schema model holds
(§ 3), where its keys are declared (a formulation, the property list, a
part's schema), how a key of it stands (on a group, with choices, with
parameters), and where its rows lie (each formulation's map, or
`engine.toml`); and the keys of femkit's own values. An engine has a row of
each of femkit's own values it takes, and femkit hands each of its own
values the engine has a row of and the case has: the mesh, the scaling, the
results, the mesh's report, the geometry order of the case's mesh, and the
geometry's shapes where the route gives them. The reference renders it.
The match, the writer input, the load check (§ 8) and the names under
`defs` (§ 10) all read it. No module writes a key's name,
so a new key is data alone (§ 11): only femkit's own values, which femkit
computes for each solve, are paired with their keys where the match makes
them.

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
where the group lies. In a message, a group is called by its level, a body
or a face, and below that by its own dimension, an edge or a point. Meshers, converters and maps name levels by these
words alone, and so does a formulation for the levels each of its condition
and source kinds stands on, its `levels` ([`models.md`](models.md) § 4.3).
"Level" names this list and nothing else: what a section of an engine's
input is written for is another list (§ 6.4).

The four words are held once, beside the one reader of a group's level
from its dimension, in the stage programs' documents module,
`femkit/programs/documents.py`, which femkit's programs and its own
process share ([`framework.md`](framework.md) § 5). The map's schema model,
the meshers' and the converters' `keeps`, the formulations' `levels`, the
match and the grammar read them there. A dimension the frame holds no group
of, below 0 or above the frame's, has no level: the component's own finding
names it ([`geometry.md`](geometry.md) § 3). Beside them lie the words a
message calls a group by, read by every finding and every reason the
match gives.

A line's **outcome** is written, or `unsupported` (§ 5). "Result" is kept
for how a run ended.

**Reserved names.**

- A level and `"*"` are never a key's parameter or a choice.
- The names femkit gives under `defs` (§ 9) are never the name of one of
  your definitions. `project check` says so at the definition,
  `reserved-name`, the code it gives a physics named as a step's own entry
  (below).
- The keys the tables' layout gives a step, `kind`, `physics`,
  `takes_from` and `numerics` (§ 12.1), are never the name of a physics:
  each physics stands beside them under its step. `project check` says so
  at the physics, where the study's step names it, `steps.<step>.physics`,
  `reserved-name`, whatever engine solves it, since the layout is femkit's
  one program package's.

## 5. Outcomes

Each line you wrote has one of two outcomes:

| outcome | what it means | what you see |
|---|---|---|
| written | the engine's map has a row that writes the line: its section, its keyword or its word, its unit and its sign | the line and its origin, in the preview |
| `unsupported` | the engine's map has a row saying why the engine lacks the line, in the engine's own plain words; or femkit cannot hand the line to the engine, as below. The line is not written, and its solve is held back | the reason, in the preview and prep's outcome |

`study match` shows each line's outcome too, once built (plan § 4, T,
slice 5).

**A map states facts about the engine's input, never a judgement**: what
the engine has a word for, and how it spells it. Whether a written line
does what you meant, and whether to change a file, choose another engine or
leave a solve held back, stays yours (the person, 2026-12-21: "acknowledge
that you know nothing better than the user, and expose this all as
options/parameters as standard interface for the user to figure out and
setup"; "those errors are fine by themselves but so what? user will detect
them and will do something about it"). A line the engine lacks holds back
its solve alone, never prep
([ADR 0034](../decisions/0034-the-translation-is-a-map.md) decisions 4 and
6). What prep does with each outcome is [`models.md`](models.md) § 7's.

**A line femkit's own science gives no meaning is no row.** Each
condition and source kind stands on the levels its formulation declares,
from its science document ([`models.md`](models.md) § 4.3). A kind on a
group of another level, such as an insulating body or a charge density on
a face, means nothing in any engine. It is a mistake in your files: an
error of `project check` at the physics' key, `wrong-level`, which refuses
the study's prep ([`models.md`](models.md) § 5.1). So no map holds a row
for it, and `unsupported` never stands for it (the person, 2026-12-15:
"those keywords are not applicable to volume at all and therefore should be
an error rather than unsupported"). An element family that cannot build
the space of the formulation's unknown is the same, `wrong-element`
([`models.md`](models.md) § 6.4).

**Each line's outcome is in its stage's record.** A solve's record holds
each line of its writer input, its `unsupported` lines too, with its
origin and its row: the row's map key, its level or its choice, and, for a
line the engine lacks, the reason ([`models.md`](models.md) § 9.4). A
held-back solve has no folder, so the held-back record keeps its record
([`workflow.md`](workflow.md) § 6). `case show` and the page read the
outcomes there, and say them beside the stage: each line the engine lacks
([`models.md`](models.md) § 10.1).

**A level the route does not keep.** Each mesher and each converter
declares the levels it keeps, `keeps`, for each frame's dimension: a level
names how far below its frame a group lies, and a tool may keep a level in
one frame and not the other, as Netgen keeps a group of points in 3-D and
none in 2-D ([`mesh.md`](mesh.md) § 3). An engine's route keeps,
in a frame, the levels that every stage of it keeps there. A line on a
group of any other level is `unsupported`, and its reason names the stage
that drops the level. No row repeats this. A map has a row at each level
its key may stand on that some route of its engine keeps in some frame
(§ 8).

**A piece two groups share.** Each converter also declares the
levels at which a piece two of its groups share reaches the engine in
each of them, `keeps_shared`. Which groups share a piece is
known only once the geometry is built, so it is no line's outcome at prep:
a converter that does not keep it stops at its own check, naming both
groups and the tool; and the solve's groups check
stops, before the engine, a run that gives one piece two values. That
fact, the declarations, both checks and how NGSolve takes a group are
[`geometry.md`](geometry.md) § 5.1's.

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
engine whose route cannot make the study's mesh
([`models.md`](models.md) § 6.5).

**Lines of your own.** Your own options of an engine
([`models.md`](models.md) § 5.1) are no keys of femkit's and have no row,
so they are no line of the match and have no outcome. The match hands them
to the grammar as written, in the writer input's `options`, and the grammar
places them (§ 7). The preview shows each with its origin, its key in your
study. A customization ([`models.md`](models.md) § 8) is no key either:
`study match` shows it as `customized`, and the grammar writes it as you
stated it. Not built yet (plan § 4, M8).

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
  ([`workflow.md`](workflow.md) § 2.1).

A key that stands on a group has a row for each level it may stand on that
the engine's routes keep. A key with choices has a row for each choice
that can be built. Any other key has one row, its own table. § 8 says
which levels and choices these are.

### 6.2 A row

| field | holds | required |
|---|---|---|
| `section` | the section of the engine's input the line goes in: one of its input's sections (§ 6.4). The grammar places it for the line's step, physics and group: Elmer numbers it, `Boundary Condition 2`; NGSolve's names its step, physics and group, `steps.potential.electrostatics.fixed.left`, and its own name says how femkit's library applies the value ([`models.md`](models.md) § 9.1) | on every row but one the engine lacks |
| `keyword` | the engine's keyword: for NGSolve, the key in its section, such as `value` | where the line spells a value or a word |
| `word` | the engine's own word for a choice, written as the engine writes its words | for a choice the engine spells as a word |
| `sign` | `1`, or `-1` where the engine's keyword takes femkit's value negated | with `keyword` and a value |
| `unit` | the unit the keyword takes. femkit converts the value into it | with `keyword` and a value |
| `when` | the choice of another key that this row needs: `{ "numerics.solver.kind" = "iterative" }` | optional |
| `forms` | for a value you may write as a field's formula or as data ([`models.md`](models.md) § 3), and for a material's data given as a table or a model ([`materials.md`](materials.md) § 3): for each such form, its own `hook`, or its own `lacks` where the engine lacks it. Not built yet (plan § 4, T, slice 4) | where the key takes such forms |
| `lacks` | why the engine lacks the line, in the engine's own plain words, in one sentence: its input has no way to state it, or femkit does not write the way it has yet. A row with `lacks` writes nothing, and its line is `unsupported` (§ 5) | on a row the engine lacks, and on no other |
| `unspecified` | on a property's `body` row: the placeholder the engine is given where the property is unspecified, in a body where the physics reads no property, such as a body held at a potential ([`models.md`](models.md) § 4.3; [`materials.md`](materials.md) § 6): `{ value, why }`, the value written in the row's section and unit for that body alone, marked unspecified where it stands, and why the engine's input needs it there; or `{ none = true, why }` where it needs none. No answer depends on it. It is stated always, ready before any study needs it (the person, 2026-12-15: "we should always have that ready") | on every property's `body` row |
| `hook` | the name of the parser's function that spells the line | where data cannot spell it |

- A row's value is the value you wrote, converted into its `unit` and
  multiplied by its `sign`.
- A row of a key that has no value, such as `conditions.insulating`, writes
  its section alone, naming its group.
- A row whose `when` does not hold for the case writes nothing, and is no
  line of the case.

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

- `parser`: its path in `programs.toml`; for an engine whose input is a
  program, also `solve`, the path in `programs.toml` of its solve entry,
  which runs the program package's main loop (§ 12.2). Where its read runs
  is the run layer's table's, as every tool's is (§ 3);
- `units`: the engine's unit for each base dimension;
- `lengths`: how it takes lengths. `scaled`: the mesh goes in your drawn
  unit, and the engine is told the factor to metres, as Elmer's
  `Coordinate Scaling`; each value goes in its row's unit. `drawn`: every
  value goes in its row's unit with each metre in that unit read as your
  drawn unit, and nothing is rescaled, as NGSolve takes it: F/mm where you
  draw in mm, C/mm^2 for C/m^2, V as it is. A value whose row states no
  unit goes in the engine's base units, with your drawn unit as their
  length. One function re-expresses a unit's metres in your drawn unit,
  `Units.with_length` ([`core.md`](core.md) § 11). Either way the
  coordinates' scaling, `femkit.scaling`, is the factor from your drawn
  unit to metres;
- `syntax`: the engine's syntax table for a field's formula: its spelling
  of each operator, each function, `pi` and each coordinate, and the line
  that names the coordinates a formula reads. The one speller of a formula,
  `femkit/programs/engines/form.py`, spells by it ([`core.md`](core.md) § 11.1).
  Not built yet (plan § 4, T, slice 4);
- `sections`: the closed list of its input's sections, in the order the
  input holds them, each with what it is written for: the case, each step,
  each physics or each group. The grammar writes a section once for each
  of what it is written for: Elmer's `Simulation` once for the case, its
  `Boundary Condition` once for each group that has one. These four words
  are one closed list, held once with the form of an engine's input,
  `femkit/programs/engines/form.py` ([`models.md`](models.md) § 9.1), which the
  map's schema model and the tables' layout read. It is never called a
  level, which is a group's (§ 4). For an engine whose input is a program,
  the sections, each with what it is written for, have one home, the
  tables' layout of femkit's program package, and no `engine.toml` lists
  them (§ 12). The loader reads that layout to check each row's section;
- `states` and `forbids`: what every input states, and what no input
  states. femkit's check of the rendered input holds both
  ([`models.md`](models.md) § 9.1);
- `formulations`: the formulations it solves;
- `options`: the help line of the study's table named after the engine,
  where it takes options of your own ([`models.md`](models.md) § 5.1).
  An engine whose input is a file takes them in its `sections`;
- `calls`: for an engine whose input is a program, each call of its
  library that takes options of your own, with what it calls: NGSolve's
  `space`, `bilinearform`, `linearform` and `inverse` (§ 12.1). Its
  library names them again, since a run reads no definition
  ([`framework.md`](framework.md) § 5). Loading refuses `calls` of an
  engine whose input is a file;
- `[route]`: its route, declared as [`definitions.md`](definitions.md)
  § 4 says, its one owner: each route that makes its mesh, the stage kinds
  of each with its tool, in order, and so the levels it keeps (§ 5); and
  `[route.solve]`, the solve's kind, how it runs a case's loop, and, where
  the engine's mesh is cut for the solve's process count, the cut;
- `fixed` and `[defaults]`: the fixed lines and defaults of every
  formulation;
- the rows of femkit's own values, `femkit.*`, one for each it takes
  (§ 4): the mesh's file or folder; the coordinates' scaling from your
  drawn unit to metres; the results' files; the mesh's report, for an
  engine whose library reads each group's regions from it, as NGSolve's
  does ([`geometry.md`](geometry.md) § 5.1); the geometry order of the
  case's mesh; and the geometry's shapes' file, which NGSolve's library
  bends its mesh to that order from (§ 12.1).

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

Each kind has a row at each level it stands on, and at no other: the
potential on a face and on a body, a surface charge on a face, a charge
density in a body ([`models.md`](models.md) § 4.3). The property's `body`
row states its placeholder, which a body held at a potential is given;
without it Elmer stops. A material on a face is a row Elmer lacks: its
`lacks` says Elmer reads a material on a body alone, and a solve with one is
held back with that reason.

## 7. The grammar

The grammar is the engine's parser's `write`
([`models.md`](models.md) § 9.1). Its **writer input** is the lines the
match gives: the case's values, each with its row, the fixed lines and the
defaults; and, in one field, `options`, your own options of the engine,
each with its place, its name, its value as written, its group where its
place is written for each group, and its origin. It returns the form of
the engine's input, which femkit renders and checks.

- **It spells.** It renders each of its input's sections (§ 6.4), in their
  order. It numbers what the engine numbers: Elmer's bodies, materials,
  body forces and boundary conditions. It links what the engine links: a
  body to its material and its body force. It spells each value by its
  type, its sign as the engine writes a negation, and each word as the
  engine writes its words. It quotes and comments in the engine's syntax.
  It calls a row's `hook` where the row names one.
- **It decides nothing, and refuses nothing.** It writes each line in its
  row's section. It never sees an `unsupported` line: the match holds
  that solve back before the grammar runs (§ 5). Two lines that the match
  finds writing one keyword in one section never reach it either (§ 5).
- **It places your own options**, each after femkit's lines in its place,
  so yours win. Elmer writes each in its section as `Keyword = value`, in
  its Header as `Keyword value`, a group's in that group's section: a
  text as you wrote it, quotes and all, since only you know whether Elmer
  reads it as a word, `Iterative`, or a quoted text, `'"..."'`; a number
  or a truth as Elmer's values are spelled. An
  entry of yours whose keyword femkit writes in that section replaces
  femkit's line, the keyword's letters' case aside, which Elmer does not
  tell apart. NGSolve writes each call's table as a section of the tables,
  `[options.<call>]`, which its library hands that call (§ 12.1).
- **A line that no row explains is femkit's defect.** femkit's check of the
  rendered input finds every line made by a row, a fixed line, a default,
  a line of yours, or the grammar's own numbering and links above: a
  section's name and number, a link from one section to another, a
  group's name, and, in an engine's tables, a key the tables' layout gives
  them (§ 12.1) ([`models.md`](models.md) § 9.1). A test fails on anything
  else.

**An engine whose input is a program** is written the same way. Its file
is the case's tables, `tables.toml`, sections and entries like any input,
each value's origin above it, and it is checked as any file is
([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)).
`write` spells the tables: the steps in their order, and each value in the
section its row names, placed for its step, its physics and its group,
under its row's keyword. Its `command` runs the engine's
solve entry, which runs femkit's main loop on them. It writes no code. The
tables' layout, the main loop, the reading pass, the status and the read are
femkit's one program package's (§ 12).

For an engine whose input is a file, such as Elmer, the parser's reading
pass, `progress`, its `status` and its `read` are its own
([`models.md`](models.md) § 9.1).

**The order of the input.** Its sections come in the order its
`engine.toml` declares them, each written once for what it is written for:
the case, each step, each physics, or each group, the groups by their
names, so Elmer numbers its bodies and its boundaries in that order. A
section begins with the grammar's own entries: a group's name, and a
body's links to its equation, its material and its body force, or an
equation's solvers. Then its lines, in the order the match gives them: the
fixed lines; femkit's own values; the case's lines — each step's kind, each
physics' meaning, the numerics, the constants, then the materials'
properties, group by group, each property of a body the physics holds after
them, the conditions, group by group, and the sources, by their names —
each followed by the defaults whose `when` names its choice; then the other
defaults; then your own options, by place, group and name. A line of a
step whose row's section is written for each physics is placed by the
match for each physics of its step. A line whose row
writes nothing of its own, no keyword in a section of no group, as NGSolve's
direct solve, is said by the first line that holds for its choice, its
origin written first above it. Where an input holds a declared order of
keys, as the tables' layout holds one for each section of NGSolve's tables,
a section's keys follow it. A parameters row is made for each entry of a
line of yours, of femkit's own values, of a default or of a fixed line,
in the order the match gives the lines
([`models.md`](models.md) § 9.1).

## 8. Completeness

**Each map is checked when it loads.** The one loader of an engine (§ 3)
loads its folder through its schema models, as femkit loads every shipped
file, and returns one checked engine. The load checks:

- the run layer's table gives the engine a family of environments: a map
  no environment uses is refused;
- every key femkit declares has a row in every engine that solves the
  key's formulation:
  - a key that stands on a group, at each level it may stand on that some
    route of the engine keeps, and at no other level. A condition or a
    source kind may stand on the levels its formulation declares
    ([`models.md`](models.md) § 4.3); a property, on every level, since a
    material fills any group ([`materials.md`](materials.md) § 5);
  - a key with choices, at every choice, but an element family that
    cannot build the space of the formulation's unknown, which has no row
    ([`models.md`](models.md) § 6.4);
- every row names a key, a level its key may stand on and a choice that
  exist;
- every property's `body` row states its `unspecified` (§ 6.2), so an
  unspecified property is never met unready;
- its `section` is one of its input's sections, as `engine.toml` or the
  tables' layout declares them (§ 6.4), and its `hook` is a function its
  parser has;
- its `when`, on every row that has one, names a key and a choice that
  exist;
- its `unit` measures what the key's unit measures, and its `sign` is `1`
  or `-1`;
- no row writes the keyword a fixed line or a default writes in the same
  section, unless the two can never hold for one input: a choice of one
  key each holds for, the row's own choice or a `when`, differs between
  them. The load refuses it at the row.

The keys a part's schema declares, the study's numerics, are the models',
which lie above the definitions domain in the layers' order
([`framework.md`](framework.md) § 1): the loader cannot read them. So
`schema check`, which the registry hands the part schemas, holds each
map's rows of such a key to its schema, last
([`definitions.md`](definitions.md) § 2.3). At load, a `when` naming such
a key is held to the choices the map's own rows name for it.

A map that fails its load is femkit's defect. Every command that reads it
stops with an error that names the file, the map key, the level and the
choice. You never meet it as a refusal of yours, because the tests below
load every map first.

**femkit's own tests hold every map**, in the basic tier
([`testing.md`](testing.md) § 1):

1. **Every map loads.**
2. **A changed value changes the input.** For each row that writes a line,
   a test changes its key's value, under each `when` that enables the row.
   It holds that the engine's input changes in that row's line, and
   nowhere else. Your drawn unit, changed, changes the coordinates'
   scaling's line, and, in an engine that takes lengths `drawn`, the line
   of each value whose unit holds a metre (§ 6.4).
3. **No key that no engine reads.** A key that every engine solving its
   formulation lacks fails a test: femkit would be asking you for something
   no engine uses.

Whether a written line means what femkit's convention says is held by one
real calculation per engine against an exact answer, in the engine tier
([`testing.md`](testing.md) § 1), never by a run tied to each row (the
person, 2026-12-21: "clean up, to cut out unnecessary design that overdo
work for the user instead of providing user the necessary framework and UI
flow to do flexible work").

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
| `defs.frame.<name>` | each of your definitions whose unit is a length, in the component frame's unit, as a geometry script builds in it. `defs.frame` read whole holds every one of them |
| `defs.constants.<name>` | the constants of the case's formulation |
| `defs.materials.<material>.<property>` | each material's properties at the case, in SI, each as the match resolves it (§ 4). A material is named by its own name alone, without `GLOBAL/` or the folder that groups it |
| `defs.groups.<group>.dimension`, `.material`, `.name` | each group the component promises: its dimension, the material that fills it, and its own name as text, as the component promises it. That name is the one a standard form's coordinate of the groups holds it by: `group` in `form/nodes` (`artifacts.toml`'s `groups`; [`workflow.md`](workflow.md) § 2.2). So a script picking a group's nodes out of a standard form names the group through `defs` |
| `defs.conditions.<group>.kind`, `.<parameter>` | each condition of the physics, by its group |
| `defs.sources.<name>.kind`, `.on`, `.<parameter>` | each source of the physics, by its name |
| `defs.mesh.<setting>`, `defs.numerics.<table>.<setting>` | the mesh recipe's and the study's numerics at the case |
| `defs.engine.name`, `defs.engine.units` | the engine whose solve the script reads, and the units its input is written in: its length your drawn unit, in an engine that takes lengths `drawn` (§ 6.4) |
| `defs.engine.groups.<group>.regions`, `.section` | the group in the engine's mesh: its regions as the engine names them (Elmer's whole numbers, NGSolve's region names), and the section of the input that names it, with its number, such as `Boundary Condition 2` |
| `defs.engine.conditions.<group>.<parameter>`, and likewise `.sources`, `.materials` and `.constants` | each value as the engine was given it: in its unit, with its sign |
| `defs.engine.lines` | each line of the engine's input: its `origin`, `group`, `section` (the heading of the input's section holding it, with its number, as for a group), `keyword` and `value` |

**Where each name can be read:**

| script | it reads |
|---|---|
| `definitions.py` | `defs.<name>` |
| `geometry.py` | `defs.frame.<name>` for a length; `defs.<name>` of an angle or a number, never an array ([`geometry.md`](geometry.md) § 2) |
| `translate.py` | every name but `defs.engine` |
| `observe.py` | every name |

femkit declares this table once, beside each script's file in the
project's layout, `femkit/data/project/layout.toml`; the static reader
and the list (§ 10) read it there. A script you run by hand in an
observe stage's run reads every name its folder's document holds.

**A name read where its script cannot read it** is an error of
`project check` at its line, `read-not-here`, before any job runs: a name
the table does not give that script, such as `defs.frame.<name>` in
`definitions.py`. Its message says where that name can be read, and, for a
length, names `defs.frame.<name>`.

- **A length in a geometry script is read in the frame's unit**, as
  `defs.frame.<name>`. Reading it as `defs.<name>`, in metres, is
  `read-not-here`. So a geometry is never drawn at the wrong scale. A
  geometry script reads real numbers alone: a complex definition, read as
  `defs.<name>`, as `defs.frame.<name>` or within `defs.frame` read whole,
  is `read-not-here`. A definition declared `int` reaches it as a whole
  number, any other as a real one, each by its declared type.
- **`defs.engine` is one name for every engine**, so one `observe.py` reads
  every engine's solve of a study. A geometry script runs before an engine
  is chosen and serves every engine. A translator is engine-neutral
  ([`workflow.md`](workflow.md) § 2.4). Neither reads `defs.engine`: a read
  of it in either is `read-not-here`.
- **An array is read where xarray is installed**: in `definitions.py`,
  `translate.py` and `observe.py`. A read of one in `geometry.py` is
  `read-not-here`.
- **Your definitions need no row of their own.** A definition reaches an
  engine only through a key of yours that names it, such as
  `value = "bias"` on a condition, and that key has its row. A definition
  that no key names is for your scripts alone, and no engine depends on it.
- **`case` holds the run itself**: `case.run`, the folder of the finished
  solve; `case.forms`, the standard forms its part takes; and `case.study`,
  the study's name ([`models.md`](models.md) § 5.2).
- **The names femkit gives** under `defs` are `frame`, `constants`,
  `materials`, `groups`, `conditions`, `sources`, `mesh`, `numerics` and
  `engine`. A definition of yours never has one of these names
  (`reserved-name`, § 4).

**What a script reads is read from its code.** femkit's one static reader
of your scripts ([`framework.md`](framework.md) § 5) finds each read of
`defs`, without running the script:

- It reads the whole file, and each module of your own that the file
  imports, from a zip module in your project's `modules/` folder
  ([`models.md`](models.md) § 2), the same way. A relative import in a
  module of a package of yours, such as `from . import shapes`, names a
  module of that package, read the same way. A function of the file that
  calls a function of your module reads what that function reads, so the
  order of computed definitions and their circles follow those calls
  ([`models.md`](models.md) § 3). A finding there stands at the zip,
  `modules/<name>.zip`, naming the module's path inside it and its line.
- `defs` is imported as `import project.definitions as defs`, and read only
  as a chain of names written out, such as `defs.frame.gap` or
  `defs.materials.oxide.relative_permittivity`. A chain may end at a
  table, which the script is then handed whole, and a table is read by a
  key as by a name: `defs.materials[defs.groups.low.material]` is the
  material that fills `low`, its chains `defs.materials`, handed whole,
  and `defs.groups.low.material`. Any other use of it is an error of
  `project check` at its line, `defs-not-a-chain`: `getattr(defs, name)`,
  `vars(defs)`, `defs` handed to a function, another name for the module,
  or `from project.definitions import gap`. It is
  femkit's module only in a file that imports it so: in a file that does
  not, or where a function takes or sets its own `defs`, the name is
  yours.
- **A chain that names nothing** is an error of `project check` at its
  line, in every script, before any job runs. It is the finding
  `definitions.py` gets for a definition it lacks: `no-such-definition` for
  a `defs.<name>` or a `defs.frame.<name>` that names none of your
  definitions; `not-promised` for a group, under any table, that the
  component of a study the script reads does not promise, as for a group a
  physics names ([`models.md`](models.md) § 5.1); and `no-such-name` for
  another name that names nothing in a study the script reads, such as a
  material no case of it records (one no body the physics reads is
  assigned), or a condition or a source its physics does not hold. Each
  names every study where the chain names nothing.
- A stage's record holds the values its scripts read, and no others
  ([`workflow.md`](workflow.md) § 4). Changing another definition redoes
  nothing.
- What a script reads is never listed in a file of yours. An observable
  lists the standard forms it takes, `takes.forms`
  ([`models.md`](models.md) § 5.2).

**Two of femkit's modules a script may import.** `definitions.py` and
`observe.py` may import two modules of femkit's beside `defs`:
`femkit.programs.store`, the one store, which reads one of its files as
plain data, writes one, and checks a typed value
([`models.md`](models.md) § 3); and `femkit.programs.compare`, which
compares two of its files as `result compare` does
([`models.md`](models.md) § 11.1). Each is imported by its full name, as
you write it: `from femkit.programs import store`, or `import
femkit.programs.compare as compare`. The project's layout declares them
beside each script's file, their one home, as it declares where each name
can be read ([`projects.md`](projects.md) § 4). `geometry.py` may import
neither: Gmsh's environment, where it runs, declares neither netCDF4 nor
xarray, which the store reads and writes its files with. An import of any
other module of femkit's is `bad-import` at its line, and names no package
to add: no project lists femkit. Each is the module
femkit's own process imports, by the same name
([`framework.md`](framework.md) § 1.1, rule 4):

- **In a run**, an observe stage's zip carries each of them its script
  imports, itself or through a module of your own, with every module its
  chain reaches, beside the programs its command names
  ([`jobs.md`](jobs.md) § 1.1). A stage whose script imports neither
  carries only what its programs need.
- **At prep**, `definitions.py` runs in femkit's own program, which
  imports them from femkit's checkout ([`models.md`](models.md) § 3).
- **By hand**, `project stubs` writes them into your project (below).

**A stage is handed only what its scripts read.** Prep writes those values
into the stage's folder, as its values document, derived from the stage's
record ([`workflow.md`](workflow.md) § 4). The module
`project.definitions`, femkit's own and standard-library only, reads that
document when a script imports it. It travels in femkit's zip, and
femkit's program that runs a script of yours binds it before the script
runs ([`jobs.md`](jobs.md) § 1.1). The module holds the names under
`defs` alone: the one function that binds it is that program's, never a
name of the module. A read the static reader did not find is
not in the document, so it fails at once: the module raises Python's
`AttributeError`, its `name` the chain read up to the first name the
document does not hold, such as `frame.side`, and its message naming it. The script's run log carries it, as it carries every
error of a script. The module never reads a value that the stage's record
does not hold.

- **A value no single number stands for at a case** is refused at prep,
  where a script reads it, `no-single-value`, naming the chain, its subject the
  script ([`models.md`](models.md) § 13): one material with two values of a
  property in the case, in two groups; two materials of the study that
  share their own name; a definition that is no whole, real or complex
  number there. A material's property that is a table or a model is no
  single value either: a script is handed the value the match resolves
  (§ 4), and where it resolves none, the read is refused the same way.
  Today the match refuses such a property first, in every engine,
  `unsupported` ([`models.md`](models.md) § 7).
- **The run adds what only the run knows.** `defs.engine.groups.<group>.regions`
  comes from the mesh's report, which the run takes from the solve's run,
  linked ([`mesh.md`](mesh.md) § 3). Before it calls a function,
  the run writes the values document its scripts read into its own run
  folder: prep's, with what the run adds, a record of the run's own, as
  `shared.json` is ([`jobs.md`](jobs.md) § 5.1). The stage's prepared copy
  stays as prep wrote it.
- **A script called once for each set of a loop**, `observe.py` and
  `translate.py`, holds only imports and functions at its top level
  ([`models.md`](models.md) § 5.2). femkit's program binds `defs` to each
  set's values before it calls a function, so each read sees its set.
- **`definitions.py`** runs in femkit's own program at prep, which binds
  `defs` to the values as it computes them ([`models.md`](models.md) § 3).
  It is the same module, bound by the same function.
- **Running a script by hand.** `femkit project stubs` writes the module
  into your project, `<project>/.femkit/python/project/definitions.py`
  (§ 10). Beside it, under `<project>/.femkit/python/femkit/`, it writes
  each module of femkit's a script may import (above), with every module
  its chain reaches and those every program has, each at its path, as a
  run's zip holds them. With
  `<project>/.femkit/python` on Python's path, the module reads `values.json`
  in the folder you run in. A stage's run folder holds the one its run
  read: the one prep wrote, with what the run added.
  Elsewhere you write your own, in the same form: its keys are the names
  above, as the values document's format page lists them. Where the
  document holds several sets, as an observe stage's does for a case's
  loop, the module binds its first set. The stage's run script, run again,
  binds each set in turn ([`models.md`](models.md) § 10.1).

The values document's form is defined once, in the stages' documents
module, `femkit/programs/documents.py`, beside every other document
that crosses into an environment ([`framework.md`](framework.md) § 5). Its
owner is `femkit/programs/runners/`, which runs every script of yours.

Not built yet: a translator's `translate.py`, with its part kind (plan § 4,
T).

## 10. Names offered while you edit

femkit builds one list of every name under `defs`, from the keys, the mesh
recipe's settings, your `[definitions]`, every engine's map and femkit's own
names the layout declares. Each name carries its type,
its unit, the scripts that can read it (§ 9), and its one sentence. Its
unit is its SI unit, spelt by the one rule of [`core.md`](core.md) § 11,
`coherent`; a value an engine is given is in the unit the match gives it
in, for each engine whose map writes it. A name whose declaration `project check` refuses, such as a
condition of a kind the formulation lacks, is not listed: the check says
why. The list reaches you three ways:

- **On the page.** The editor offers each `defs.` name as you type a
  script, and shows its sentence when you hover over it. It does the same
  for the keys of your TOML files. It offers in each script the names that
  script can read, from the list `project defs` gives
  ([`web.md`](web.md) § 8.3).
- **In your own editor.** `femkit project stubs` writes the list as a
  Python stub file, `<project>/.femkit/python/project/definitions.pyi`,
  beside the module itself (§ 9). It holds the names of every study of
  your project together, each once, with its sentence: the scripts that
  can read it, and for a frame's length, each component's unit. An editor
  that reads Python stub files completes `defs.` names and shows each
  sentence once `<project>/.femkit/python` is on its Python path. One stub serves every
  script, so your editor offers every name; femkit's check says, at the
  line, a name read where it cannot be read. `project stubs` changes files,
  so it shows its plan and waits for your yes, as every command that
  changes files does ([`api.md`](api.md) § 3). The folder is femkit's,
  written again on each run, and never part of your project's data.
- **On the command line.** `femkit project defs [--study S]` prints the
  list. It writes nothing.
  - Without `--study`, it lists the names that need no study: `defs.<name>`
    of each of your definitions, and `defs.frame.<name>` of each length,
    for each component in its own frame's unit. It says, by an `info`
    finding, `study-unchosen`, its next step `project defs` with `--study`
    asked, that a study adds the names of the physics, the materials, the
    groups, the mesh, the numerics and the engine.
  - With `--study`, it adds those names, for that study's component, its
    physics, its mesh recipe and its numerics.
  - The names under `defs.engine` are one name for every engine (§ 9), so
    they are listed once, each with each engine's unit, as its map gives
    it.

## 11. An engine's files, and extending it

**An engine's files are listed here, once.** Every other document that
names what an engine declares points here.

| file | holds |
|---|---|
| `femkit/data/engines/<engine>/engine.toml` | what holds for every formulation of the engine (§ 6.4) |
| `femkit/data/engines/<engine>/formulations/<formulation>.toml` | its map of each formulation it solves (§ 6.1) |
| its line in the run layer's one table ([`jobs.md`](jobs.md) § 1.3) | the family of environments it runs in. How each of the family's environments is installed is the family's own file, `femkit/data/environments/<family>.toml`, which names no engine: its GPU environment, where it has one, is its `[cuda]` part, which names it ([`envs.md`](envs.md) §§ 3, 3.5) |
| `femkit/programs/engines/<engine>/parser.py` | its grammar, `write` (§ 7); for an engine whose input is a file, also its reading pass, `progress`, its `status` and its `read` ([`models.md`](models.md) § 9.1); for an engine whose input is a program, the reading pass, the status and the read of femkit's program package, which it names as its own (§ 12.5) |
| `femkit/programs/engines/<engine>/fixtures/` | the fixtures its parser declares for the one generic test of a parser |
| its conversions, such as `femkit/programs/engines/elmer/convert.py` | the programs of the converters its route names, which turn a mesh into the engine's own and write its report ([`mesh.md`](mesh.md) § 3) |
| `femkit/programs/engines/<engine>/checks/` | its environment's check programs: small numerical problems run inside the environment, each writing the common summary ([`envs.md`](envs.md) § 6.4) |
| `femkit/programs/engines/<engine>/readers.py` | what it registers: its readers of its own output, such as a solver's log, each under an ID, `READERS`, none where it has none, and, where its version command prints its version too irregularly for the last line to be it, its version reader, `read_version`, as Elmer's does ([`envs.md`](envs.md) § 3.2). The definitions' catalogue imports it by the engine's name, as its folder in `femkit/data/engines/` declares it, and never searches folders; its package's `__init__.py` holds its docstring alone ([`framework.md`](framework.md) § 1). That one import is where both are taken from: the check runner's reader and the `manifest` step's version reader, the last line where the engine registers none, so an engine's readers load together or its declaration fails to load |
| its finalizers, with M8 | each applies a kind of customization ([`models.md`](models.md) § 8) |
| `femkit/programs/engines/<engine>/femkit_<engine>.py`, for an engine whose input is a program | femkit's library for the engine, one API whose functions each take a table, among them those the main loop calls (§ 12; [`models.md`](models.md) § 9.1) |
| `femkit/programs/engines/<engine>/formulations/<formulation>.py`, for an engine whose input is a program | one module for each formulation it solves, answering the one `parts` call (§ 12.3) |
| `femkit/programs/engines/<engine>/solve.py`, for an engine whose input is a program | its solve entry: the program its solve runs, which hands femkit's main loop the engine's name, its library and its modules (§ 12.2) |

Each program and module among them is an entry of `programs.toml`
([`jobs.md`](jobs.md) § 1.1). An engine whose input is a
program takes its main loop, its tables' layout, its reading pass, its
status and its read from femkit's one program package,
`femkit/programs/engines/program/` (§ 12).

**Each extension is files.** No code path is added for one engine, one
formulation or one key.

- **A new engine**: the files above, and its line in the run layer's
  table. The load check lists every row it still lacks.
- **A new formulation.**
  - `femkit/data/formulations/<formulation>.toml`, and its science
    document.
  - `engines/<engine>/formulations/<formulation>.toml` in each engine that
    solves it, and the formulation added to that engine's `engine.toml`.
  - For an engine whose input is a program, its module, answering the one
    `parts` call, an entry of `programs.toml`, which the engine's solve
    entry hands the main loop and names in its entry's `modules` (§ 12.5).
- **A new key**, such as a condition kind: one entry where femkit declares
  keys of its kind, read through the one declaration of the keys (§ 4). A
  condition or a source kind states there the levels it stands on
  ([`models.md`](models.md) § 4.3). The load check then asks for a row in
  every engine that solves its formulation, at each of those levels the
  engine's routes keep. A row the engine lacks, with its `lacks`, is a row.
- **A new choice** of a key, such as a step kind: one entry where femkit
  declares the key's choices, and a row in each engine's map, or an engine's
  `"*"` row that covers it.
- **A new section** of an engine's input: its name and what it is written
  for in `engine.toml`, and its rendering in the grammar; for an engine
  whose input is a program, its name and what it is written for in the
  tables' layout, and the library's function that applies it.
- **A new mesher or converter**: `femkit/data/meshers/<mesher>.toml` or
  `femkit/data/converters/<converter>.toml`, as
  [`definitions.md`](definitions.md) § 4 says, with the levels it keeps,
  and its program, an entry of `programs.toml`
  ([`workflow.md`](workflow.md) § 2.1).

## 12. femkit's one program package

**An engine whose input is a program** runs a program, never one femkit
writes for a case
([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md);
the person, 2026-12-03: "a master/main loop … which would have a
table/registration of groups of equations with the sequence how to solve
each one … and feed back their results which will be coupled at the main
loop"). What every such engine runs the same way is femkit's, written once:
one package, `femkit/programs/engines/program/`, shared by every such engine
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 5). It holds the tables' layout, the main loop and the one call a
formulation's module answers; and on them, the reading pass, the status and
the read. It is
the same text for every case and every such engine. The run's messages are
written and read through the reporting module, `femkit/programs/engines/reporting.py`,
which every parser shares too (§ 12.4). The engine brings its library, one
module for each formulation it solves, and its solve entry, which joins
them to the main loop (§ 11).

**How an engine reaches the package.** The package is no engine. An
engine's code imports it, as it imports `parsing.py`. The package imports
no engine, and an engine never imports another engine
([`framework.md`](framework.md) § 1). An engine reaches the package by two
programs of its own:

- **Its solve entry**, `femkit/programs/engines/<engine>/solve.py`, is the program
  its solve runs, which its `engine.toml` names, `[parser] solve`. It
  imports the main loop, the engine's library and each formulation's
  module, and hands the main loop the engine's name, its library and its
  modules (§ 12.2). Its entry in `programs.toml` names each of them in its
  `modules`, so each travels by its own entry's word, as every module does
  (§ 12.5).
- **Its parser** names the package's reading pass, status and read as its
  own, so the monitor, the solve's check and the read stage run them as
  they run every engine's (§ 12.5).

### 12.1 The tables

What femkit writes for a case is its tables, `tables.toml`, the form's one
file (§ 7). They are rendered and checked as every input is
([`models.md`](models.md) § 9.1): sections and their entries, each value's
origin written as a comment directly above it, and the parameters block
between its markers. So the preview and femkit's check of the text show
and hold them as they do Elmer's `case.sif`.

The tables' layout, a module of the package, is the one home of the tables'
sections, what each is written for (§ 6.4), and the tables' schema number.
The parser's `write` places each section by it. The main loop, the
engine's library and the loader of an engine (§ 6.4) read it too.

| section | written for | holds |
|---|---|---|
| `[case]` | the case | the tables' schema number, the mesh's file, the mesh report's file, the dimension, the coordinates' scaling from your drawn unit to metres, the geometry order of its mesh, the shapes' file where the route gives the geometry's shapes, the steps in the order to solve them (`steps`), the file the solve exports to, and, for a loop the engine runs, its sets in their order (`sets`) |
| `[constants]` | the case | each constant the physics take |
| `[steps.<step>]` | each step | the step's kind, its physics, a list, and, from M9, the steps it takes from (`takes_from`) |
| `[steps.<step>.numerics]` | each step | its element, its order and its solver, in the engine's words |
| `[steps.<step>.<physics>]` | each physics | the physics' formulation, its unknown and the meaning of its dimension |
| `[steps.<step>.<physics>.<section>.<group>]` | each group | each value applied on a group, in the section that names how the engine's library applies it: `fixed`, `flux`, `source`, `coefficient` or `natural` |
| `[sets.<set>]` | each set of a loop the engine runs | the sections above, holding only the entries whose value at that set differs from the first set's, each with its origin above it |
| `[options.<call>]` | the case | your own options for that call of the engine's library, as you wrote them under `[ngsolve.<call>]` ([`models.md`](models.md) § 5.1), each with its origin above it |

The library reads the mesh by its file's name, as `artifacts.toml`
declares each type's file ([`models.md`](models.md) § 9.1), so the tables
name no type. `[case]` names Netgen's `mesh.vol` and the geometry's shapes
on the route from the geometry, and the MSH 2.2, `mesh.msh`, and no shapes
on the route from a component's own mesh. The library reads the mesh as
it is, in your drawn unit; where `[case]` names the shapes, it sets them
as the mesh's geometry and bends the mesh to `[case]`'s order, by
NGSolve's `Curve`. It uses the scaling in its export alone, writing each
node's coordinates in metres (§ 12.5). The library reads each group's
regions from the mesh report `[case]` names, and selects the group as
their union
([`geometry.md`](geometry.md) § 5.1). For a loop the engine runs,
`[case] sets` names the sets in their order, and `[sets.<set>]` holds each
set's entries that differ from the first set's, each under its own
section's heading below the set's name, so laying a set's table over the
tables gives the tables at that set.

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
  is the one every engine's check joins by ([`models.md`](models.md) § 9.1).
- A row names its section and its key as Elmer's names its section and
  keyword (§ 6.2). A word's row, such as a dimension's meaning, a step kind
  or an element's family and degree, names its key in the tables and the
  engine's word.
- **`[options.<call>]` holds your own options for that call of femkit's
  library**, by NGSolve's own names: `space` for `FESpace`, `bilinearform`
  and `linearform` for `BilinearForm` and `LinearForm`, `inverse` for the
  assembled matrix's `Inverse` (§ 6.4, `calls`). The library hands each as
  a keyword of that call, after its own, so yours win, and reports each as
  a value it used (§ 12.4); where yours replaces one of femkit's, as
  `inverse` does the numerics' solver, femkit's key reports the one
  handed, yours. A table for a call the library does not name stops the
  solve at the tables' load, naming it; the study's check names the calls
  first, by `engine.toml`'s `[calls]` (`no-such-place`).
- **Steps and physics are lists.** The writer input holds the case's
  steps, in their order, and each step's physics, a list
  ([`models.md`](models.md) §§ 5.1, 9.1). A study holds one step until
  several are built (plan § 4, M9), and a step of one physics names it by
  one name in your study. So the tables hold one step with one physics
  today, and the main loop runs once. The tables' sections already name the
  step and the physics, so more steps, and a step of several physics, fill
  the same file.

### 12.2 The main loop

`main.py`, the main loop, is an entry of `programs.toml`. An engine's
solve entry, which its `engine.toml` names (`[parser] solve`, § 6.4), runs
it by one call. The entry hands it the engine's name and what the engine
brings, its library and its modules, each found by the name of its
formulation, as one call the main loop makes once it has opened the run's
messages, so a module that fails to import ends the run with its error
recorded; with the command's two arguments, the tables and the run's
messages. The main loop:

1. opens the run's messages with the engine's name (§ 12.4), takes what
   the engine brings, and reads the tables, with the library's `load`, and
   the mesh, with its `mesh`, which reads it by its file's name, and bends it
   to the geometry's shapes where `[case]` names them
   ([`models.md`](models.md) § 9.1);
2. runs down the tables' steps, in their order. For each step, it takes each
   of its physics' parts from the module of the formulation the tables name
   for that physics (§ 12.3), and solves the step by the library's one call
   `solve(case, step, mesh, parts)`, on the threads the run was given: the
   environment's thread variables, which the run script exports
   ([`jobs.md`](jobs.md); [`envs.md`](envs.md) § 3.4);
3. keeps every field a step returns, by its name, and hands a later step the
   fields its `takes_from` names ([`models.md`](models.md) § 4.5);
4. repeats the steps, where the study repeats them, until the change
   between two rounds is below the study's tolerance, in at most the rounds
   it allows ([`models.md`](models.md) § 4.5; built after M9);
5. exports the fields, with the library's `export`, and ends with the
   messages' `done()` (§ 12.4). An exception that ends it is recorded by
   `error()`, and the run fails.

It reads no wall. A run past its wall is stopped as every engine's is
([`jobs.md`](jobs.md)). It is one process: started on several processes,
it runs whole on each, so each solves the whole problem and writes the same
files. Prep says so as a note ([`models.md`](models.md) § 7).

**A loop the engine runs.** Where an engine's route declares the engine's
own loop over a case's sets ([`definitions.md`](definitions.md) § 4;
[ADR 0032](../decisions/0032-one-job-per-case.md) decision 3), the tables
hold every set (§ 12.1). The main loop reads the mesh once. Then, for each
set in `[case] sets`, in order, it lays that set's entries over the
tables, runs the steps, and exports the fields into the set's own folder,
named as femkit names a set ([`jobs.md`](jobs.md) § 5.6). It writes each
set's messages there too (§ 12.4). A set whose steps raise ends that set,
recorded as its error, and the main loop goes on to the next set. The run
fails where any set failed. Measured on NGSolve itself
([`definitions.md`](definitions.md) § 4): each set solved so in one process
gives the answer of the same set solved alone, to round-off. Each set is
laid over the tables as read, never over the set before it. The set's
steps and its export run in the set's folder, so its files lie there
under the names the tables give them. Which way each engine's route says
is [`definitions.md`](definitions.md) § 4's.

### 12.3 The module call

- **One module for each formulation** answers one call,
  `parts(case, step, physics, mesh, fields)`. Given its step's and its
  physics' tables, the mesh and the fields earlier steps produced, by name,
  it returns its parts: its unknowns' spaces, its terms, and its fixed
  values, built with the engine's library. It states only that
  formulation's weak form, in femkit's convention, as its science document
  writes it, and is never generated. The main loop finds it by the
  formulation the tables name for the physics, through the finder the
  engine's solve entry handed it, never by the physics' own name, which is
  yours. The library never calls a module.
- **What the main loop calls of the engine's library** is five functions of
  its one API: `load`, `mesh`, `setting`, `solve` and `export`, which
  writes the export the read takes (§ 12.5). The library's `solve`
  assembles the parts it is given into one system, with
  each coupling's terms once couplings are built
  ([`models.md`](models.md) § 4.5). It solves the system as the step's
  kind says, with the solver its tables name, and returns the step's fields
  by their names. The modules build their parts with its other functions.
  NGSolve's library is [`models.md`](models.md) § 9.1's.
- **A physics of yours** is a module of your own answering the same `parts`
  call, with the same library. The main loop runs it as one of its step's
  physics. A study naming one is a customization
  ([`models.md`](models.md) § 8), not built yet (plan § 4, M8).
- Each formulation an engine's `engine.toml` lists has its module (§ 11)
  among those its solve entry's chain reaches: the one agreement between
  the map and the chain, checked when the definitions load
  ([`definitions.md`](definitions.md) § 2.2).

### 12.4 The run's messages

A run's messages are how the main loop tells what it did, as an engine
whose input is a file tells it in its log (the person, 2026-11-28: "since
ngsolver will involve more scripting, then the script should provide
unified api to log/provide output messages for the parser for ngsolver (as
a presentation of results in the UI) to understand, mimicing/mirroring what
elmer provides, other than the actual data storage"). They are written and
read by one small standard-library module of femkit's, the reporting module,
`femkit/programs/engines/reporting.py`, a module of the main loop's entry in
`programs.toml` and of every parser's. The main loop and the engine's
library call it:

| call | records |
|---|---|
| `start(engine, file)` | opens the run's messages, `file`, and writes their first record: the schema of its records, and the engine |
| `of_set(engine, file)` | for a loop the engine runs, while one set runs: opens that set's own messages, `file` in the set's folder, started as a run's are; then closes them and takes the run's own back, with the step it was running |
| `step(name)` | a step begins, by its name; the one before ends, its time measured from the clock of the process |
| `iteration(n, residual, solve=None)` | a solver iteration's number and residual |
| `converged(flag, solve=None)` | whether a solve converged |
| `values(entries)` | the values the engine used, each with its section and its key in the tables, read back from the engine's own objects before it solves, where they hold it; each spelled as the tables spell it, so the run-status record's `used` holds text, as Elmer's echo is |
| `norm(value, solve=None)` | a result norm |
| `error(message)` | the run ends on an error, with its message. The main loop records it when an exception ends the run, which then fails |
| `done()` | the main loop reached its end |

- They are the file `messages.jsonl`, a record of the run as its log is,
  never a document of the documents module, which writes each document
  once, whole. One JSON record a line,
  `{"kind": "step", "time": "<moment>", "name": "assemble", "seconds": 0.12}`,
  in the shape of femkit's event logs ([`core.md`](core.md) § 6): each
  record's `kind`, the moment it was written, then its fields. A step's
  record holds the seconds the step before it took.
- For a loop the engine runs, each set's messages are a file of their own,
  `messages.jsonl` in the set's folder, opened and ended as a run's are.
  The run's own file holds what comes before the first set and after the
  last: the mesh read, the sets as one step, and the end.
- Each record is flushed at once. A last line cut short, by a run stopped
  while writing it, is dropped, as the earlier tool drops a block with no
  end.
- They go to a file of their own rather than as a prefix in the run's log,
  since the engine's libraries write to the same log unprompted.

### 12.5 The reading pass, the status, the read, and the programs

- **The reading pass**, `progress`, is the package's, shared: the run's
  messages as far as they go, from where its last pass stopped, each set's
  for a loop the engine runs; it carries on the step underway, so the
  messages read in parts say where the run is as one pass over them does.
  A step an error ended is no solver phase done. The monitor reads it
  while the run goes, on what the messages gained, and the run door reads a
  set by it where the run's check has not written its record
  ([`models.md`](models.md) § 9.1; [`jobs.md`](jobs.md) §§ 4.3, 5.6).
- **The status** is the package's, shared, that pass ended with the run's
  exit. The solve's check is handed the
  messages' file, `{messages}` ([`workflow.md`](workflow.md) § 2.1), and
  `parsing.Run` holds its records beside the log and the exit code. The
  status reads them into the same run-status record as Elmer's parser reads
  Elmer's log into ([`models.md`](models.md) § 9.1). An `error` record is
  the run's reason. `done()` absent is a run stopped before its end. For a
  loop the engine runs, it gives a record for each set, from that set's
  messages, with the values the run's own report for every set, its mesh's,
  in the set's folder, and the run's own from the run's, which
  fails where a set is short of done, said in the words of a run of sets and
  under its code, `set-short`
  ([`jobs.md`](jobs.md) § 5.6; [`models.md`](models.md) § 9.1). A run its
  own `error` ended fails under the solve's code, `solve-failed`.
- **The read** is the package's, shared. It takes the export the
  library's `export` wrote, and gives the standard form from it
  ([`models.md`](models.md) § 9.1). The export is one file of one form for
  every such engine, and this is its one home. It is `nodes.npz`, NumPy's
  archive of:
  - `x`, `y` and, in 3-D, `z`, each node's coordinate in metres: the
    mesh's, times `[case]`'s scaling from your drawn unit;
  - one array for each field, by its name, its value at each node;
  - `in_<region>` for each region of the engine's mesh, whether each node
    lies in it.

  The read gives each group the nodes of its regions, as the engine's mesh
  report names them. The export's artifact type is the package's too,
  `solve/nodes-npz`, which the map of each formulation of every such engine
  declares its solves write (§ 6.1).
- **How the monitor, the solve's check and the read reach them.** The
  engine's parser names the package's `progress`, `status` and `read` as its
  own. So the monitor runs `{parser} progress`, the solve's check runs
  `{parser} status`, and the read stage runs `{parser} read`, through
  `parsing.py`'s one command line, as for every engine
  ([`workflow.md`](workflow.md) § 2.1).
- **The programs.** The engine's solve entry, the main loop, the tables'
  layout, the package's reading pass and status, its read, the reporting module, the
  engine's library and each formulation's module are each an entry of
  `programs.toml`. Each entry names in `modules` the
  modules its own file imports, as every entry does ([`jobs.md`](jobs.md)
  § 1.1):
  - the solve entry's names the main loop, the engine's library and each
    formulation's module;
  - the main loop's names the tables' layout and the reporting module, and
    no engine's module;
  - a parser's names the package's reading pass and status, its read,
    and the tables' layout;
  - the tables' layout's names the form of an engine's input, `form.py`,
    whose words of what a section is written for it reads (§ 6.4);
  - the library's names the tables' layout and the reporting module;
  - a formulation's module names the library and the tables' layout.

  So the solve's chain, from its entry, reaches every module its run
  needs, and prep follows it as it follows every program's.

  Each file travels in femkit's one zip, at its path in `programs.toml`,
  never in the stage's record ([`jobs.md`](jobs.md) §§ 1.1, 3). The form's
  `command` names the solve
  entry as `{solve}`, filled from `[parser] solve`, and the run's messages
  as `{messages}`, whose file's name has one home, the catalogue of a run's
  files ([`workflow.md`](workflow.md) § 2.1): `{python} {solve} tables.toml
  {messages}`. It is rendered by the one command form that starts a program
  from the zip, `{python} {zip} <entry> [arguments]`, the entry the solve
  entry's path in `programs.toml`, and its arguments `tables.toml
  messages.jsonl` ([`jobs.md`](jobs.md) § 1.1). So the solve runs with
  nothing of femkit's own process ([`framework.md`](framework.md) § 1).
