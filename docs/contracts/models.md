# Models — one calculation, described once, solved by the engine chosen

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** this contract decides:

- how a calculation is described without reference to any engine: what a
  project adds to its tree, its definitions, the typed value and the one
  store, a physics, and how a quantity is written and shown;
- the formulations: their families, step kinds and benchmarks, and how
  several physics are solved in one study;
- studies, observables parts and cases: what a study holds, how its axes
  make cases or each case's loop, and a case's ID;
- the match of a case against the chosen engine's map, its report, and
  how an engine's rows are proven;
- what prep does with each line, and how a person covers a line the
  engine lacks with a customization;
- the preparation of each solve: what prep writes for it, its record, its
  review and its locks;
- the observables computed after each engine's solve, and the analyses
  across them;
- the commands of the `models` and `results` domains, the project as a
  graph, where each part of this contract lives, and the refusals of its
  rules.

Other documents decide these:

- a project's tree, its parts, the one door and the check frame:
  [`projects.md`](projects.md);
- the geometry, its contract and the groups of a built geometry:
  [`geometry.md`](geometry.md);
- the mesh card and each engine's route to the mesh:
  [`mesh.md`](mesh.md);
- materials, and a property's data for a case:
  [`materials.md`](materials.md);
- an engine's map, the writer input and the form its grammar returns,
  each line's outcome, each engine's parser, and what a script reads,
  `defs`: [`translation.md`](translation.md);
- the stage kinds, each stage's record, and `study prep`, `study flow`,
  `case list` and `case show`: [`workflow.md`](workflow.md);
- where each stage runs, and its runs and their records:
  [`jobs.md`](jobs.md);
- a study's validation card: [`validation.md`](validation.md);
- refusal kinds, findings, units and the number writer:
  [`core.md`](core.md);
- the page, which renders the graph and every operation's forms:
  [`web.md`](web.md).

The reasons are
[ADR 0008](../decisions/0008-one-model-declared-abilities.md), ADRs
[0011](../decisions/0011-project-structure.md)–[0014](../decisions/0014-materials.md)
and [0025](../decisions/0025-one-engine-per-study-observables-after.md).

## The short version

| rule | § |
|---|---|
| A solve's input is evidence of what its writer wrote, and never edited: a change a person wants is a customization, not built yet (plan § 4, M8) | 2 |
| The packages a project's scripts need are listed once, in `[packages]`, and its own modules are zip modules in `modules/` | 2 |
| A **definition** is a typed value the project shares by its name, written as a value or computed by a function of `definitions.py` | 3.1 |
| A definition and an observable are each one **typed value**: one number, or an array over named dimensions, with its type and its unit; a definition that is an array is not built yet (plan § 4, T, slice 4) | 3.2 |
| Every declared output femkit keeps is kept by **one store**, netCDF, through one writer and one reader | 3.3 |
| The computed definitions are computed at prep, in `model_prep`, and kept in one file per study | 3.4 |
| A **physics** states its formulation, and its conditions and sources on named groups, and names no component | 3.5 |
| No quantity is written as text, and a value is converted for a person only where it is shown | 3.6 |
| A **value varying in space** is a field's formula or data over the coordinates, which femkit checks and each engine's writer writes in its own form; it is not built yet (plan § 4, T, slice 4) | 3.7 |
| The physics a project may state is a closed list of **formulations**, each a family and a step kind, solver-neutral | 4 |
| A family's **benchmarks** are easy problems whose exact answer is known, each engine's result held to it within an accuracy tolerance, and femkit fits no convergence rate | 4.3 |
| Physics solved together or in turn are **steps** of one study, solved by one engine, and physics in different engines are different studies; a second step, couplings and a study taking another's result are not built yet (plan § 4, after M9) | 4.5, 5.1 |
| A **study** pairs a component with its steps, a mesh recipe, numerics and axes, and names no engine, environment or machine: the engine that solves it is chosen at `study prep --engine` | 5.1 |
| An engine's own options stand in the study's table named after the engine and the place they go, such as `[elmer.solver]`, handed to that engine alone as written | 5.1 |
| An axis that changes what the geometry or the mesh is handed makes **cases**, and every other axis is each case's **loop** | 5.1 |
| An **observables part** reads studies after they solve, each observable a typed value computed by the person's function in `observe.py` | 5.2 |
| A **case** holds everything each engine's solve of it is handed and nothing of an observable, is its own study's, and is named by the hash of its content | 5.3 |
| The **match** applies the chosen engine's map to a case, each line written or `unsupported` with the map's reason; its report is not built yet (plan § 4, T, slice 5) | 6, 6.2 |
| A row counts as **proven** in an environment once its benchmarks' runs there hold their exact answers within tolerance, the proof keyed to all it rests on; it is not built yet (plan § 4, T, slice 5) | 6.3 |
| A **mesh** is made for the engine that solves, by that engine's route ([`mesh.md`](mesh.md) § 3), from the case's geometry or a component's own mesh | 6.5 |
| A line the engine lacks, `unsupported`, holds back the solves it concerns while prep writes the rest, but for the two lines § 7 refuses; whether a written line does what you meant is yours to see | 7 |
| A **customization** is the person's own addition at a point an engine declares, stated under the engine's name; it is not built yet (plan § 4, M8) | 8 |
| `study prep` writes each **solve** with every other stage, its input rendered and checked in the plan ([`translation.md`](translation.md) § 7), with its record, its preview the **review**, and a solve with an `unsupported` line held back | 9 |
| A case's **observables** are computed after each engine's solve of it, in a stage of their own, by the person's script, and a solve depends on nothing observed | 10.1 |
| What a solve writes is its engine's, what a script reads of it is the person's, and femkit reads no field's values ([`translation.md`](translation.md) § 13.8) | 10.1 |
| `result compare` pairs two engines' solves of one study case by case, each case with itself, and comparing engines is an **analysis**, which is not built yet (plan § 4, M9) | 10.1, 10.2, 11.1 |
| Each command is declared in the lowest package that can do it, and `models` and `results` declare this contract's | 11.1 |
| The project is also a **graph**, derived from its parts, never stored, and carrying nothing of an engine | 11.2 |
| The page writes a part only as the person typed it in its text editor | 11.3 |

## 1. This contract in the chain

The chain from the person's files and settings to their results is told
once, in [`framework.md`](framework.md) § 7: its two layers, each step with
its function, its value and its owner, and the path each setting and key
takes. This contract owns these stretches of it:

- what the person writes of the calculation: definitions, physics,
  studies and the observables parts that read them (§§ 3–5). No file names
  an engine;
- the cases a study makes, which every engine solves alike (§ 5.3);
- the match, which applies the chosen engine's map to a case and gives each
  line's outcome, and what prep does with each line (§§ 6–7);
- the preparation of each solve: what prep writes for it and its record
  of what the solve was prepared for (§ 9). Its input's writer input, form,
  rendering and check are [`translation.md`](translation.md) § 7's;
- the observables computed after each engine's solve, and the analyses
  across them (§ 10).

The engine that solves a study is chosen when it is solved, with
`study prep <study> --engine <engine>`, and it may be switched at any time
(§ 5.1).

## 2. The project

A project's tree is [`projects.md`](projects.md) § 2's: every folder and
file, its writer, the door that reads it, and whether it moves with the
project. This contract adds the following.

- **A solve's input is evidence, and never edited.** femkit renders it at
  prep from its engine's input writer's form, the one writer of it
  (§ 9.3; [`translation.md`](translation.md) § 7). It is evidence of what
  that writer wrote, never the
  source of intent ([`../design.md`](../design.md), *Scientific data*). A
  file of it changed since prep refuses the run that would take it,
  `prepared-changed` (§ 9.4; [`jobs.md`](jobs.md) § 4.1). What a person
  wants changed is a customization (§ 8), which its engine's finalizers
  apply into files of their own. Customizations are not built yet (plan
  § 4, M8).
- **A study's cases and stages are its own.** Its cases lie in its own
  folder, and femkit never shares one between studies (§ 5.3). Every
  engine solves the same cases, from the study's geometries, in the study's
  run folder for each machine ([`projects.md`](projects.md) § 2). Each
  engine's meshes, its solves and what is observed of them are its own,
  keyed by the engine ([`workflow.md`](workflow.md) § 4;
  [`jobs.md`](jobs.md)). Two studies' results are compared only by an
  analysis the person writes (§ 10.2).
- **A case is named by its content**, its ID (§ 5.3), within its study.
- **Every file carries its shape.** A JSON file femkit writes carries
  `schema`, an integer raised when its shape changes, and one of another
  shape does not read ([`core.md`](core.md) § 4). These files are:
  - `case.json`;
  - a stage's `stage.json`, its record ([`workflow.md`](workflow.md) § 4);
  - the documents of the geometry and mesh stages: the geometry's record,
    a mesh's region map and an engine's mesh report;
  - the proof record (§ 6.3);
  - a stage's values document, what a script of the person's reads under
    `defs` ([`translation.md`](translation.md) § 9).

  Every part's file the person writes states its shape too, as its first
  key, `schema`. It is the number of its part kind's shape, which its
  schema model declares and its format page lists
  ([`../formats/parts.md`](../formats/parts.md)). A file stating another
  number does not load. It gets the finding every file that does not match
  its schema gets, at `schema`, naming the number femkit reads. femkit
  never rewrites the file.
- **The packages its scripts need travel with it.** The project file lists
  them once, in `[packages]`: the packages its scripts import beyond what
  femkit's environments hold, conda packages or pip packages. The list
  names no environment
  ([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
  decision 3). The project file's schema declares the table
  (`models/project.py`). So a project copied to another machine says what
  its scripts need, and what they import.
  - **An entry.** A plain entry is a conda package's name, and its module
    has the same name. Where the name it is imported by differs, or the
    package is pip's, the entry is a table that states it:
    `packages = ["pint", { conda = "scikit-image", module = "skimage" }, { pip = "example-tool", module = "example_tool" }]`.
  - **Where it goes** is said here, once. It goes to every environment of
    each family the run layer's table runs a script of the person's in, and
    each takes the whole list. Where the table names `engine` for a script,
    those are each engine's family. A family's GPU environment takes it
    too. `model_prep` takes none, and stays as femkit ships it (§ 3.4).
    Where each script runs, and which environment of its family a job
    enters, is the run layer's ([`jobs.md`](jobs.md) § 1.3). So moving a
    stage to another environment changes no file of the person's.
  - **Each machine installs them** into each environment that takes them,
    by `env install` ([`envs.md`](envs.md) § 3.6).
  - **A package femkit's recipe declares or pins is held.** An entry
    naming one is a finding at it, `package-held`. It is a warning for the
    bare name, which femkit already provides, and an error with a version.
    So no project changes what femkit's environment holds
    ([`envs.md`](envs.md) § 3.6).
  - **The scripts' imports are checked against them.** `observe.py`'s are
    checked against its environment's modules and its own project's
    packages, before any solve (§ 5.2). A geometry script's are checked
    before any job ([`geometry.md`](geometry.md) § 2).
  - **Nothing is made from them.** They are how an environment is
    installed, so no stage's record holds them, and no package makes a
    stage anew ([`workflow.md`](workflow.md) § 4;
    [ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).
    A proof never rests on them (§ 6.3).
- **A module of the project's own** is a zip module in the project's
  `modules/` folder, `modules/<name>.zip` ([`projects.md`](projects.md)
  § 2; [ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
  decision 3).
  - Every script of the project may import it, by the name of the module
    it holds.
  - A stage whose script imports one carries the zip in its folder, on
    Python's path where femkit's program runs the script. Its record holds
    the zip by its SHA-256, since the stage is made from it
    ([`workflow.md`](workflow.md) § 4).
  - The kept values of the computed definitions rest on each zip module
    `definitions.py` imports too (§ 3.4).
  - A zip module named as a module that a run of a script already holds,
    which the run would import in its place, is an error of
    `project check` at the zip, `reserved-name`, naming the module. Those
    names are:
    - a module of Python's standard library;
    - `project`;
    - femkit's package, `femkit`. Every module of femkit's that a run
      carries lies inside `femkit` ([`framework.md`](framework.md) § 1),
      so no other name is held.
- **A benchmark runs a project.** A formulation's benchmark names one of
  femkit's project templates (§ 4.3). The template holds its materials as
  its own, so a proof (§ 6.3) never depends on a person's library. It is
  run where the person finds every template, in its demo, `demos/<template>`
  under the projects root: one place ([`projects.md`](projects.md) §§ 1, 7;
  [ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md) decision
  5).

## 3. Definitions and physics

This section holds:

- a project's definitions: their table and `definitions.py` (§ 3.1);
- the typed value each definition and observable is (§ 3.2);
- the one store that keeps every declared output (§ 3.3);
- how the computed definitions are computed and kept (§ 3.4);
- a physics (§ 3.5);
- how every quantity is written and shown (§ 3.6);
- a value varying in space (§ 3.7).

### 3.1 Definitions — `[definitions]` and `definitions.py`

**A definition** is a value the project shares, by its name, in
`project.toml`'s `[definitions]`
([ADR 0021](../decisions/0021-definitions.md)). Its address is
`project:definitions.<name>` ([`projects.md`](projects.md) § 5). Each is a
table of these keys:

- `type`: the number's type, `int`, `float` (a 64-bit double) or `complex`;
- `unit`: any unit of femkit's table, or a product of them, such as
  `"nm"`, `"F/m"` or `"C^2/(N m^2)"`; or `"1"` for a dimensionless value.
  It is never left out, and an `int` takes `"1"` alone;
- exactly one of `value` and `function`. `value` is a number of its type,
  a complex one written `[real, imaginary]`. `function` is the name of the
  function in the project's `definitions.py` that computes it
  ([`projects.md`](projects.md) § 2).

**Each is read exactly.** A written value is read exactly. A computed one
is recorded as its function returned it. femkit reads it back exactly by
the one rule of a number the store holds, as its shortest decimal. So a
value computed as `0.1` reads as a written `0.1` does
([`core.md`](core.md) § 12, `stored`). For example:

```toml
[definitions.gap]
type = "float"
value = 10
unit = "nm"

[definitions.layers]
type = "int"
value = 4
unit = "1"

[definitions.source_amplitude]
type = "complex"
value = [1.0, 0.5]
unit = "V/m"

[definitions.half_gap]
type = "float"
function = "half_gap"
unit = "nm"
```

```python
import numpy as np
from scipy import constants
import project.definitions as defs          # femkit's: every definition, constant or computed


def half_gap():
    return defs.gap / 2
```

**A function computes one definition.** It takes no arguments. It reads
each definition as `defs.<name>`, and returns a plain number of its
definition's type, in SI. The person's code never converts a unit. The
computed definitions are computed in the order their reads of
`defs.<name>` give. `defs` is `project.definitions`, femkit's module and
never a file of the project. It holds every definition as a plain number
of its type, in SI, an angle in degrees, as [`core.md`](core.md) § 11
converts it. How every script reads it, and how femkit's program binds
it, is [`translation.md`](translation.md) § 9's.

**Checked before anything runs.** Each of these is a finding at the
definition, or at the line of `definitions.py`:

- a definition with both or neither of `value` and `function`;
- a value not of its type. An `int` holds a whole number. A `float` may
  be written `10`, and is a double;
- a unit outside the table;
- a circle of definitions;
- a function the file lacks;
- a `defs.<name>` naming no definition, `no-such-definition`, as every
  script gets it for such a read;
- a name of femkit's tables, which `definitions.py` cannot read,
  `read-not-here`;
- a use of `defs` that is no chain of names, `defs-not-a-chain`. Another
  name for `project.definitions`, or a name imported from it, is one, and
  never `bad-import`;
- an import of anything `definitions.py` may not import (below);
- anything at the file's top level but imports and functions.

The three findings on `defs` are [`translation.md`](translation.md) § 9's,
as every script gets them. `definitions.py` may import:

- `project.definitions`, `math` and `cmath`;
- the modules `model_prep`'s definition declares it provides, xarray among
  them for a definition that is an array. That definition is the one list
  of them ([`envs.md`](envs.md) § 3.2);
- a zip module of the project's `modules/` folder (§ 2), which the
  definitions program puts on Python's path;
- the modules of femkit's that [`translation.md`](translation.md) § 9 lets
  it import.

The file is read without running it, by the one static reader of a file
of the person's functions. That reader is told the signature each
function must have: here, no argument ([`framework.md`](framework.md)
§ 5). A finding about `definitions.py` is the project's, with the file and
the line. What fails when the functions run is § 3.4's.

### 3.2 A typed value

**One typed value** serves a definition and an observable (§ 5.2) alike.
It has a `type`, the type of its numbers, and a `unit`, as a definition
has (§ 3.1). It is one number, or an array with named dimensions and
coordinates, as an xarray DataArray holds it, over the case's own
dimensions. Examples are a profile along a line and a map on a plane,
which an observable declares with `dims` (§ 5.2).

- A spectrum is an observable over its case's loop. femkit adds the
  loop's dimensions to what the function returns at each set (§§ 5.1,
  10.1).
- A function computing a typed value returns a plain number of its type,
  or a DataArray of it, in SI, its coordinates too.
- Its declared unit states its dimension. That dimension is the person's
  promise, and the unit shows it
  ([ADR 0021](../decisions/0021-definitions.md) decision 4). No check reads
  a value's dimension.
- One check holds what a function returns to its declaration: its type,
  its dimensions by name, a coordinate for each and no other, and every
  value finite. The check runs before anything is written. A coordinate
  the declaration does not name is refused at the function's line, naming
  it: xarray keeps one that a selection leaves, such as `y` after
  `.sel(y=0.5)`.

**A definition that is an array** declares its `dims`, as an observable
does: each named dimension with its coordinate's unit. Its function
returns a DataArray over exactly them, built with xarray, which
`model_prep` provides. The same check holds it. A definition over the
coordinates has the dimensions `x`, `y` and, in 3-D, `z`, each a length:

```toml
[definitions.rho_grid]
type = "float"
function = "rho_grid"
unit = "C/m^3"
dims = { x = "m", y = "m" }
```

A field that accepts data may cite it (§ 3.7). In a geometry's inputs, in
a field that takes no data, and on an axis, a definition is one number.
Whether an array may be cited there is open, and a definition that is an
array is not built yet (plan § 4, T, slice 4).

### 3.3 The one store

**One store keeps every declared output femkit keeps.** These outputs are
a study's computed definitions (§ 3.4), each case's observables (§ 10.1),
each read's standard form and what each output translator gives
([`workflow.md`](workflow.md) § 2.4). The store is netCDF, through one
door ([`framework.md`](framework.md) § 5).

- **Its one home is `femkit/programs/store.py`**
  ([`framework.md`](framework.md) § 1.1). It holds:
  - its vocabulary and its rule of coordinates (below);
  - the one check of a typed value (§ 3.2);
  - the one check of a standard form, which holds a dataset to its form's
    declaration ([`workflow.md`](workflow.md) § 2.2);
  - its one writer and its one reader.

  It lies in the programs layer's first level, beside the documents. So a
  run, femkit's own process and a script of the person's import it by one
  name ([`translation.md`](translation.md) § 9). When it loads, it imports
  only the standard library and the message renderer. Inside its
  functions, it imports:
  - xarray only where it writes or checks an array;
  - netCDF4 only where it reads;
  - numpy only in the functions that use it.
- **Its one writer** writes through xarray, inside the environment that
  computed the values. It runs in a process of its own, with one thread,
  so it holds no lock.
- **Its one reader** reads through netCDF4, which needs no xarray. Handed
  a file's bytes, it gives the file's contents as plain data:
  `{"attributes", "variables": {name: {"dimensions", "attributes", "values"}}}`.
  - Each file's model states it as its reader (`StoredFile`, below). So in
    the control process, `read_record` hands it the bytes `persist` read,
    and validates what it gives into that model ([`core.md`](core.md)
    § 4).
  - It holds the store's one lock, `store.LOCK`, around the netCDF-C
    library. So two threads of one process, such as the web server's, are
    never inside the library at once. It guards against the process
    crashing. femkit has not measured that crash.
- **Any tool opens the file** (`xarray.open_dataset`).

**The file's metadata is in the file**, by the CF conventions, never in a
file beside it. So the numbers and their description cannot drift apart.

- **One vocabulary.** The names the store writes its attributes under,
  each below, have one home: the store's module. So its names travel with
  it to every environment that writes the store, in femkit's zip where a
  run carries it, and femkit's own process imports them from it
  ([`framework.md`](framework.md) § 1). Every reader reads by its names.
  So does femkit's process, where it builds what the writer is handed.
  - A document that hands the writer a variable hands each variable's
    attributes, and each coordinate's, as one table keyed by those names.
    The document's shape names the table, never a name inside it.
  - Two documents do. One is the observe stage's attributes document,
    `attributes.json`, which prep derives when it writes the folder and
    which is no part of the stage's record ([`workflow.md`](workflow.md)
    § 4). The other is the document femkit's definitions program is
    handed.
- **Each variable** carries:
  - its `units`, the unit its values are in: SI, spelt as
    [`core.md`](core.md) § 11's `coherent` spells it, `V` where it was
    declared in volts;
  - its `declared_unit`, the unit it was declared in;
  - its description, `long_name`: the comment above its table, else its
    name;
  - its declared type, `declared_type`;
  - its dimensions.
- **A coordinate**, by the CF conventions, is a variable that a dimension
  of the file is named as, or that another variable's `coordinates` names.
  The coordinates along one dimension of a variable are that dimension's
  own, where the file has one. Else they are each coordinate the
  variable's `coordinates` names that lies along that dimension alone, in
  the order it lists them. This is the one rule of which variables are
  coordinates, beside the vocabulary in the writer. Every reader takes it
  from there.
- **Each coordinate** carries its `units`, spelt the same way, and its
  `declared_unit`, the unit it was declared in. Every dimension of an
  observable has a coordinate along it. In a case's observables (§ 10.1),
  a dimension is declared in:
  - the unit `dims` gives it, for a dimension `dims` names;
  - the unit its axis is written in, for a dimension of the case's loop:
    `1` for an axis of names;
  - for an axis that states no unit, whose values are in SI (§ 5.1), the SI
    unit of what it varies, spelt by `coherent` from the unit that is
    written in: `V` for a definition written in volts.
- **The writer writes each variable's `coordinates` itself**, in the order
  it is handed them: a group stepping together's axes in the order
  `[together]` lists them (§ 5.1). xarray, left to choose, writes them in
  alphabetical order (measured with xarray 2026.12.0, in `toolbox`; xarray
  is not pinned).
- **The file carries its `schema`**, which the reader checks.
- **The file carries its provenance** as global attributes:
  - what it applies to: the study, and, for a case's results, the case's
    point and the engine;
  - the SHA-256 of the script that computed it
    ([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
    decision 6).

  The environment and the run, which a stage's documents never carry and
  only the run knows, are not named yet (plan § 4, T). The case's point is
  its values of the axes that make cases, never its ID, which its loop
  changes (§ 5.3). A stage's record holds the point as data: each axis's
  value as the case holds it, by the axis's address, and never spelt. So
  respelling a value remakes no stage. Only where the file is written is
  the point spelt: each value as its study writes it, in its file's form,
  a dataset's name as itself ([`core.md`](core.md) § 4, `file_number`;
  [`workflow.md`](workflow.md) § 4).

**Read by one typed model.** Every variable the reader reads is held by
one typed model of a stored variable, in `femkit/models/typed.py`: its
dimensions, its attributes by the writer's names, and its values. Each
file's model builds on it, through the model of a file of the store,
`StoredFile`, which names the store's reader as its own. Two files' models
do: a study's kept values (§ 3.4) and a case's observables (§ 10.1).
`StoredFile` reads the coordinates by the writer's one rule. A file
missing what its `schema` promises does not read, and the reader says
why: `unreadable` for a case's observables, `not-kept` for a study's kept
values (§ 13.6; [`core.md`](core.md) § 4):

- a variable without its `units` or its `declared_unit`;
- a variable that is no coordinate without its `long_name` or its
  `declared_type`;
- in a case's observables, a dimension of an observable with no
  coordinate along it.

No reader puts a unit in place of one that is missing, and none shows a
dimension by its place
([`../process/conventions.md`](../process/conventions.md) §§ 2, 3: no old
formats; refuse, do not guess). Each number is read exactly by the one
rule of a number the store holds ([`core.md`](core.md) § 12, `stored`).

### 3.4 The computed definitions, and their kept values

How a definition reaches a case:

```mermaid
flowchart LR
    T["project.toml [definitions]<br/>each a typed value:<br/>a value, or a function's name"]
    F["definitions.py<br/>the person's functions,<br/>read without running them"]
    R["femkit's definitions program,<br/>in model_prep:<br/>each function at each set,<br/>each result checked"]
    K["the kept values<br/>computed/&lt;study&gt;/definitions.nc,<br/>in the one store"]
    C["each case, case.json:<br/>the values it got"]
    S["each stage, handed what it reads:<br/>defs for the person's scripts,<br/>the writer input for the solve"]
    T -->|"the constants"| R
    F --> R
    R -->|"study prep's definitions step"| K
    T -->|"a written value, exactly"| C
    K -->|"study prep's cases step"| C
    C --> S
```

**Where they run.** The functions of `definitions.py` run where the run
layer's table runs the person's definitions, `model_prep`
([`jobs.md`](jobs.md) § 1.3), a default environment femkit declares. It
holds the modules its definition provides, and takes no project's packages
(§ 2). They run through femkit's own program in it,
`femkit/programs/runners/definitions.py`. That program:

- builds `project.definitions` for each set of constants;
- calls the functions in their order, in one process for the file;
- holds each result by the one check of a typed value (§ 3.2);
- writes their values through the one store's writer (§ 3.3);
- does all this within the time limit its entry in `programs.toml`
  declares.

**When they run.** `definitions.py` is the second exception to § 8.4,
beside the geometry script ([ADR 0022](../decisions/0022-one-prep-step.md)):

- `project check` runs them. It computes the constants as written, as one
  set, validates what the functions return, and writes nothing.
- `study prep`'s definitions step runs them, in its plan, its preview
  included. It computes every point of the study's cases and every set of
  their loops (§ 5.1), and keeps their values for its study (below).
- A plan runs them once, cached in femkit's cache by what they rest on
  ([`api.md`](api.md) § 3).
- They never run when a file is saved.

**What fails when they run.** Each of these is a finding,
`function-failed`, at the definition's key, or at the axis's `function`,
with its file and line said:

- a result that is not a finite number of its declared type;
- an exception;
- a call past the time limit.

So is the file failing as it is imported, at `definitions.py` and its
line.

**Every other reader takes a computed value from the kept values**, where
those are in sync: `study flow`, `case list`, `study list` and a save's
impact. Where they are not, the stages that rest on the value have no
record yet, and are not drawn. One finding, `not-kept`, says they wait for
`study prep` ([`workflow.md`](workflow.md) § 3). A project with no computed
definition keeps no file and needs no `model_prep`.

**An axis sweeps a constant**, never a computed definition. An axis's
values may be computed too, by a function of `definitions.py` that the
axis's `function` names (§ 5.1). That function runs the same way, from the
constants as written, before any point is formed. Its values are kept with
the definitions, each axis by its address: a variable along a dimension of
its own, in SI, its `units` the SI unit of what it varies as `coherent`
spells it. Each value is read back by the one rule of a number the store
holds, as a written value is: `0.1`, never the double's whole binary
expansion ([`core.md`](core.md) § 12, `stored`). Every reader that runs no
function reads them there. Before a prep, that axis's cases wait for them,
as cases resting on a computed value do.

**Each case records the values it got**, as its resolved content, with no
field of its own (§ 5.3). That record is the one source of a case's
values, a geometry script's included.

**The kept values** are one file per study,
`computed/<study>/definitions.nc`, of the one store (§ 3.3). Prep writes
it whole. It holds:

- **the values**, along one dimension, `set`. There is one set per
  distinct combination of the constants that the study's cases and their
  loops give. Each constant is a variable. Each computed definition is a
  variable of its declared type, a complex one by netCDF4's complex
  convention. Every value is in SI, converted as [`core.md`](core.md)
  § 11 converts it, with its metadata;
- **what the values rest on**:
  - the study they are kept for, its axes' functions among it;
  - the SHA-256 of `definitions.py`, the script that computed them, said
    once;
  - the SHA-256 of each zip module of the project's it imports (§ 2);
  - the SHA-256 of the `[definitions]` table.

  Every reader compares these before using the file. A mismatch is stale,
  and a stale file is never used silently. So the values are computed
  again only when the definitions change
  ([ADR 0021](../decisions/0021-definitions.md) decision 6, as
  [ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)
  amends it);
- **their provenance**, for the person reading the file: the environment
  that computed them, `model_prep`, with its install fingerprint; and when
  they were computed, `date_created` (the name the ACDD conventions give
  it), a moment as `core/clock.py` writes it. None of it is ever compared,
  and nothing rests on it. So a rebuilt `model_prep` leaves the values in
  sync, and values computed earlier and kept in femkit's cache are as much
  in sync as new ones.

Whether the kept values are written again is decided by their one digest,
`kept_digest`, of their values and what they rest on. Prep's basis is
[`workflow.md`](workflow.md) § 7's.

### 3.5 A physics — `physics/<p>.toml`

**A physics** is one file of the project, `physics/<p>.toml`. It states its
parts on named groups. It never names a component, so it serves every
component whose contract promises the groups it names
([`geometry.md`](geometry.md) § 3).

| part | holds |
|---|---|
| `formulation` | One formulation family (§ 4) |
| `meaning` | What each dimension of the components it serves means for the formulation, keyed by the dimension (§ 4) |
| `conventions` | Each choice the formulation requires |
| `conditions` | A condition on each group that has one, keyed by the group: its `kind` and the parameters its kind lists (`value`) |
| `radiation` | For an open problem: the groups through which waves leave to infinity, and the material beyond them |
| `sources` | Each source, by its name: its `kind`, the group it is `on`, and every parameter its formulation lists for it |

Each part follows these rules:

- **The family supports the step kind** each study asks of it.
- **A meaning is chosen, never assumed.** In 2-D, it is per unit depth or
  axisymmetric, or TE or TM. A study pairing the physics with a component
  of a dimension it does not state is a finding. So one physics serves a
  3-D and a 2-D component by stating both.
- **A convention is never defaulted.** For a frequency-domain problem, the
  conventions are `phasor`, `"exp(-iwt)"` or `"exp(+iwt)"` (the sign s of
  [`electromagnetics.md`](../science/electromagnetics.md)), and
  `amplitude`, `"peak"` or `"rms"`.
- **A condition or a source stands on a group the component promises, at
  a level its kind stands on.** Its kind is one the formulation allows. The
  levels each kind stands on are its formulation's declaration, from its
  science document (§ 4.3). A condition or a source on a group of another
  level is an error (§ 5.1).
- **A condition of a face kind may stand on any face**: an outer face, or
  a face between two bodies. What each kind means there is its
  formulation's science document's to say: for electrostatics,
  [`electrostatics.md`](../science/electrostatics.md) § 3. Examples are a
  held potential, an insulating face, and `interface` (continuity, stated)
  on a face between two materials.
- **femkit writes each condition stated, and no other.** A natural
  condition is stated, never implied. The group's dimension says where the
  engine's input puts it ([`geometry.md`](geometry.md) § 5).
- **How the domain is truncated at a radiation boundary** is each engine's
  choice, under its name in the study's `[solve]` (§ 5.1).
- **A source's parameters**, for a plane wave, are:
  - total or scattered field;
  - its amplitude, polarization and direction;
  - the background medium;
  - the phase reference point.

**Which material fills each group is the component's**, never a physics'
([`materials.md`](materials.md) § 5). Every physics a component is paired
with uses it, except in a body where the physics holds its unknown itself:
there it reads no property ([`materials.md`](materials.md) § 6).

**`project check` applies each rule of a physics above, and of its
formulation**, and each study's pairing ([`projects.md`](projects.md)
§ 3). It reads no run, and changes no file.

**The Laplace square** is the template `laplace_square`
(`femkit/data/templates/laplace_square/`, [`projects.md`](projects.md)
§ 7). It is a square of side `side`. Its left side is held at 0 V, and its
right side at `bias`. Its top and bottom are insulating. It is filled with
the project's own `vacuum`. Its project file and its physics, in short:

```toml
# project.toml
schema = 1
description = "Laplace on a square: 0 V on the left side, the bias on the right, the top and bottom insulating"
components = ["square"]
studies = ["potential_distribution"]

[definitions.side]
type = "float"
value = 1
unit = "m"

[definitions.bias]
type = "float"
value = 1
unit = "V"
```

```toml
# physics/electrostatics.toml
schema = 1
formulation = "electrostatics"
meaning = { 2 = "per unit depth" }          # what 2-D means for electrostatics (§ 4)

[conditions]
left  = { kind = "potential", value = { value = 0, unit = "V" } }
right = { kind = "potential", value = "bias" }
sides = { kind = "insulating" }
```

Its component's contract is [`geometry.md`](geometry.md) § 3's. Its frame
has `dimension = 2` and `unit = "m"`. Its `geometry.py` reads one
definition, `side`, as `defs.frame.side`, in metres. Its groups are
`domain = 2`, and `left`, `right` and `sides`, each `1`. `[assign.domain]`
names `material = "vacuum"`.

### 3.6 Quantities, and the unit a value is shown in

- **No physical quantity is written as text**, in the parts or the
  materials: not a recipe's size, nor a condition's value. A quantity is
  written in the one quantity form, [`core.md`](core.md) § 11's:
  `{value, unit}`, such as `{value = 1, unit = "nm"}`, its number's type
  the field's own, or the name of a definition.
  - A value computed from others is a function in `definitions.py`
    (§ 3.1).
  - Only a typed value (§ 3.2) carries `type`.
  - A job's resources keep the scheduler's spellings
    ([`jobs.md`](jobs.md) § 2).
  - The one text that is an expression is a field's formula. It is the
    form of a value varying in space (§ 3.7), never a material's
    dispersion model. Its quantities are the definitions it names, each by
    its name. No string is evaluated as Python.
  - An unknown key is refused ([`core.md`](core.md) § 2).
- **A coordinate is a length with its unit.** A physics and a mesh recipe
  serve any component. So a coordinate in them is measured from the
  origin of the component a study pairs it with. Only the geometry
  script's own numbers are bare, in its contract's unit
  ([`geometry.md`](geometry.md) § 3).
- **Each quantity is held exactly, and femkit converts it.** It is held as
  an exact rational in its canonical unit, SI with angles in degrees, as
  [`core.md`](core.md) § 11 holds it (§ 5.3). femkit converts each value
  into the units an engine's definition declares before the engine's input
  writer is handed it, so no engine converts one
  ([`translation.md`](translation.md) § 7.1).
- **Shown to a person.** A value is converted for a person only where it
  is shown, at a surface. Each number is written by the one way, a complex
  one as its real and imaginary parts, then the one unit, `1.5 - 0.25i V`
  ([`core.md`](core.md) § 12, `number_text`). Which unit each value shows
  in is said here alone:
  - an observable's value, and a value a case holds: the first of the
    study's display units that measures its dimension (§ 5.1, `display`);
  - a coordinate of an array: the unit it was declared in (§ 3.3). With
    `dims = { x = "nm" }`, a coordinate the store holds as `5e-09 m` shows
    as `5 nm`;
  - a definition's value: the unit it was declared in;
  - an axis's value: as its study writes it, in its axis's unit;
  - a validation's notice: its lengths, measured and asked alike, in its
    frame's unit ([`validation.md`](validation.md) § 7; not built yet,
    plan § 4, H).

  Where no display unit measures a value's dimension, it shows in its
  canonical unit, spelt as `coherent` spells it from the unit it was
  declared in ([`core.md`](core.md) § 11).
- **Complex values follow the physics' convention.** A material's data is
  converted from its source's convention when prep makes a case
  ([`materials.md`](materials.md) § 6).

### 3.7 A value varying in space

**A value varying in space**, such as a source's density or a boundary's
value that changes along it, is written in one of two forms beside a
constant, where its field accepts that form
([ADR 0027](../decisions/0027-the-translation.md) decision 3):

- **a field's formula**, `{formula = "rho0 * sin(pi*x/side) * sin(pi*y/side)"}`,
  in femkit's one small grammar of the coordinates. Each coordinate is a
  length from the origin of the component a study pairs the physics with,
  as every coordinate here is. The formula may use the project's
  definitions by name, `pi`, plain numbers, arithmetic and a closed list
  of functions. Its dimension is worked out from its terms, and held to
  the field's. Its grammar, its functions, how a dimension passes through
  each, its refusals and how a case holds it are
  [`core.md`](core.md) § 11.1's alone. femkit parses it, and never
  evaluates it, neither itself nor as Python. Each engine's grammar
  spells it in its engine's own form, by the engine's syntax table:
  Elmer's MATC expression in its input; in NGSolve's tables, the form
  femkit's library builds a CoefficientFunction from
  ([`translation.md`](translation.md) § 14.5);
- **data**: an array over the coordinates, with its unit. It is one of
  two things:
  - a definition whose function in `definitions.py` returns a DataArray
    whose dimensions are each a coordinate, one or several of `x`, `y`
    and, in 3-D, `z`. It is cited by its name, as any definition is;
  - a netCDF file the person brings into the project's `data/` folder
    ([`projects.md`](projects.md) § 2), `{data = "rho.nc", variable = "rho", sha256 = "…"}`.
    It is in the one store's form: the variable's `units`, and each
    coordinate a variable of its own with its `units` (§ 3.3). It states
    no `schema` of femkit's, so its shape is the CF conventions' alone,
    and the store's reader reads it as the one file of the store femkit
    did not write.

  **Its units are stated, and the core converts.** femkit reads the
  variable's and each coordinate's `units` by the one reader. Beside the
  data, the input writer is handed the factors: one from the data's unit
  to the engine's, and one from each coordinate's unit to the engine's
  length unit. Each is a converted parameter with its origin, as every
  value is ([`translation.md`](translation.md) § 7.1). So no engine converts
  a unit of data either.

  The data reaches the input writer as a reference to its file: the
  person's file, or the study's kept values with its variable and the
  case's point. Each is copied into the solve's folder as an input, as
  what the person brings is ([`jobs.md`](jobs.md) § 2;
  [`translation.md`](translation.md) § 7.1).
  The engine's reader may take data in another form than the file:
  Elmer's `DataToFieldSolver` reads a file of points `x y z value`. Then
  the data itself is handed too, read by the core's one netCDF reader,
  and the writer renders it into that form, as a file of its input. That
  file is the person's input, rendered as every other value of the case
  is. It is never a solver's output read.

  Each engine interpolates the data onto its mesh. The input writer
  records the interpolation among the parameters its input states
  ([`translation.md`](translation.md) § 7.4).

**Which forms a field accepts** is declared on the field, in its
formulation. A parameter's `varying` lists the forms beside a constant it
takes: `["formula", "data"]` for electrostatics' `charge_density`. A
parameter that states none takes none (§ 4.3). **Checked when the part
is checked**, each of these is a finding at the field's key:

- a form the field does not accept;
- a field's formula refused by its grammar ([`core.md`](core.md)
  § 11.1), or naming a coordinate the component's frame lacks (`z` in
  2-D);
- an array a dimension of which is no coordinate of the frame, or whose
  unit is not of the field's dimension;
- a coordinate whose `units` is missing or no length;
- a file whose SHA-256 differs. Its right value is the digest it has now.

A complex field's formula or array stands only where its field allows a
complex value.

A value varying in space, in either form, is not built yet (plan § 4, T,
slice 4): a field takes a constant alone.

## 4. Formulations: families and step kinds

A formulation is one physical problem stated without reference to any
engine. It is cut in two, so the physics is written once, whatever is asked
of it:

- **a family**: the equations, their unknown, the properties they read, and
  the conditions and sources they allow. It is declared as data, one file
  per family, `femkit/data/formulations/<family>.toml`, with its science
  document. A physics names its family (§ 3.5).
- **a step kind**: the kind of calculation, such as a static field, a field
  at one frequency, or the structure's resonances. It is declared as data
  in one list, `femkit/data/step_kinds.toml`. A study's step names a
  physics and a kind (§ 5.1), and the family must support that kind.

So one physics file serves a frequency sweep and an eigenvalue study of
the same structure. A new kind of calculation is a new step kind, never a
copy of every physics file. Both lists are closed. What is not declared is
refused, naming what is.

### 4.1 The family tree

```mermaid
flowchart TB
    F["formulation family<br/>the equations · the unknown ·<br/>its science document"]
    F --> K["step kinds it supports<br/>stationary · frequency ·<br/>eigenvalues"]
    F --> P["material properties it reads<br/>(the property list)"]
    F --> C["condition, source and<br/>truncation kinds it allows"]
    F --> V["conventions it requires"]
    F --> D["derived quantities<br/>it defines"]
    K --> B["its benchmark set,<br/>per step kind"]
    F2["another family"] --- CP["a coupling<br/>joins families: the terms<br/>each adds to the other"]
    F --- CP
```

| family | the equations | unknown | step kinds | science document | state |
|---|---|---|---|---|---|
| `electrostatics` | −∇·(ε∇φ) = ρ | potential φ, in H¹, in V | `stationary` | [`electrostatics.md`](../science/electrostatics.md) | built, as `electrostatics` |
| `maxwell` | Maxwell's equations, time-harmonic | electric field **E**, in H(curl), in V/m | `frequency`, then `eigenvalues` (plan § 4, after M9) | [`electromagnetics.md`](../science/electromagnetics.md) | not built (plan § 4, M9) |

A family is one physics. Several physics are joined by steps and couplings
(§ 4.5), never by a family of their own. Each declared family has its row
here. A family to come is named here only with its plan item.

### 4.2 Step kinds — `femkit/data/step_kinds.toml`

| kind | the calculation | the variable it supplies | what it produces, for a later step | state |
|---|---|---|---|---|
| `stationary` | a field that does not change in time | none | the field | built, as electrostatics' one kind |
| `frequency` | a field oscillating at one frequency, the phasor of its convention | the frequency, or the vacuum wavelength, from a named definition | the field; absorbed power and the other derived quantities | not built (plan § 4, M9) |
| `eigenvalues` | the frequencies and fields the structure supports without a source | none; it finds them | each mode: its frequency and its field | not built (plan § 4, after M9) |

Each kind states, as data, in `femkit/data/step_kinds.toml`:

- its sentence;
- the variables it supplies, which a material's data may vary with
  ([`materials.md`](materials.md) §§ 2, 6). This is built, with
  `stationary`, which supplies none;
- what it produces, which a later step of a study may take;
- what a family that supports it must add, such as a `frequency` family's
  phasor and amplitude conventions.

What a kind produces is not declared yet (plan § 4, after M9), nor what a
family that supports it must add (plan § 4, M9).

### 4.3 A family's declaration

#### What a family states

Each family states:

- the unknown, its symbol, its function space and its unit: potential φ,
  `phi`, in H¹ (V); electric field **E**, `E`, in H(curl) (V/m). The symbol
  is its science document's, written as each kind's `defines` writes a
  quantity ([`translation.md`](translation.md) § 7.1). The space is one an
  element family builds (§ 6.4);
- the equation, with every symbol and unit defined near its first use, in
  its science document under `docs/science/`:
  [`electrostatics.md`](../science/electrostatics.md) for
  `electrostatics`, [`electromagnetics.md`](../science/electromagnetics.md)
  for `maxwell`;
- what each dimension means for it. For `electrostatics` in 2-D, that is
  per unit depth or axisymmetric. For `maxwell` in 2-D, it is TE or TM. It
  is chosen in the physics, never assumed;
- the material properties it reads, by their names in the property list
  ([`materials.md`](materials.md) § 1). Each is needed real, or allowed
  complex. The variable a dataset may vary with is the one its step kind
  supplies (§ 4.2). So a dataset that varies with what the step does not
  supply is refused ([`materials.md`](materials.md) § 6);
- the condition, source and truncation kinds it allows, each with its
  parameters and their units. Each parameter states its `varying`: the
  forms beside a constant it accepts, `formula` and `data` (§ 3.7; not
  built yet, plan § 4, T, slice 4). Each condition and source kind states
  the levels of group it stands on, `levels` (below);
- the conventions a physics must choose;
- each physical constant the equation uses, `constants`, such as
  `vacuum_permittivity`. It is given to every engine as stated there,
  never as an engine's own value;
- the derived quantities it defines, such as **E**, **D**, energy density,
  Poynting flux and absorbed power, each in its science document;
- its **benchmark set**, per step kind it supports (below).

Each property, condition, source and derived quantity also carries:

- the one plain sentence a person reads beside it: a tooltip in the page,
  a hint in a finding, a line of the format pages. A property's sentence
  is the property list's, with what the formulation adds;
- the section of the science document that defines it. Loading refuses a
  section the document lacks.

Each engine's map names its keys, a row for each (§ 6.1).

#### Where each condition and source kind stands

Each condition and source kind states, beside its `defines`, the levels of
group it stands on, `levels`: one or more of the four level words, `body`,
`boundary`, `two_below` and `three_below`
([`translation.md`](translation.md) § 4). They are the levels of group its
science document gives it a meaning on: for electrostatics,
[`electrostatics.md`](../science/electrostatics.md) § 3.2. This is the one
declaration of where a kind stands.

- **A kind on a group of another level is a mistake in the files.** Its
  equation gives it no meaning there, so no engine could write it. It is
  an error of `project check` where a study pairs the physics with a
  component, `wrong-level` (§ 5.1), and never a row of an engine's map
  ([`translation.md`](translation.md) §§ 5, 8).
- **It judges nothing of the geometry.** A group's level is read from the
  dimension its component declares ([`geometry.md`](geometry.md) § 5). So
  the error is a fact of the files, as a group the component does not
  promise is ([ADR 0033](../decisions/0033-a-finding-is-a-fact.md)
  decision 3, as amended). Where on the geometry a group lies, outside or
  between two bodies, stays unjudged.
- **A kind that fixes the unknown itself, on a body, holds the body
  whole.** A kind fixes the unknown itself where its `defines` names the
  unknown's symbol as its quantity, as electrostatics' `potential` names
  `phi`. Standing on a body, it holds the unknown throughout the body and
  on its surface. So the formulation reads no material property in that
  body, which is said once, in [`materials.md`](materials.md) § 6. This is
  read from what the formulation declares, and no kind carries a flag of
  its own for it. Which bodies a physics holds is derived once, by one
  function of the models domain, from this declaration and the physics'
  conditions. The material findings, the cases and the writer input each
  take it from there ([`framework.md`](framework.md) § 5).
- **One piece, one value.** Two groups that fix the unknown at different
  values on one piece cannot both hold there. The groups check stops such
  a run before the engine ([`geometry.md`](geometry.md) § 5.1 says which
  pieces each covers). Which groups a physics fixes, faces and bodies
  alike, is read by the same one function as the bodies it holds, and the
  solve's `on_groups` document carries their values at each set.
- Loading refuses a word that is no level, a kind stating no level, and a
  level written twice.

#### Its benchmarks

A family's benchmarks, a benchmark set per step kind it supports (§ 6.3), are
**easy problems whose exact answer is known**. They are held for
**accuracy**: each engine's result must lie within the benchmark's
tolerance of the exact answer. The tolerance's basis is in its science
section. femkit guarantees accuracy on reasonable example designs. It
never predicts, fits or manages a convergence rate, which is the engine's
work and research ([ADR 0027](../decisions/0027-the-translation.md)
decision 17).

**A benchmark runs a project.** It names one of femkit's project templates
by its bare name (`project = "layered_capacitor"`,
[`projects.md`](projects.md) § 7). The template holds:

- its project file;
- its component, with its geometry script;
- its materials;
- its physics;
- its study, which each engine solves on one stated, reasonable mesh. It
  states under each engine's name what that engine chooses (a truncation,
  say);
- the observables parts that read it.

The benchmark itself states:

- the kinds and properties it exercises;
- a relative tolerance, whose basis is in its section of the science
  document;
- the exact value each observable of those parts must reproduce within
  it: its accuracy;
- the `study` it solves, where its template holds more than one study.
  Where the template holds one, the benchmark names none.

What a benchmark's reference rests on is a definition of its template:
the layered capacitor's interface position is `interface` in its project
file. So a test computes the reference from the template itself.

`schema check` loads each benchmark's project. It refuses a project that
`project check` faults. It refuses a reference that names no observable of
those parts, or that is in another dimension than the observable's unit.

**A benchmark set holds problems an error would show in.** Each row they
prove is one an error would show in. A solution
that an engine's input writer reproduces, whatever it gets wrong, proves
nothing: φ = x on a square is reproduced exactly by linear elements, and
it does not depend on ε. So a benchmark set holds:

- a layered capacitor, for interfaces and ε. The elements hold its exact
  solution, so only the solver's rounding remains;
- an easy problem whose source is a field's formula (§ 3.7): a smooth
  field a reasonable mesh resolves, its exact answer known in closed form.
  It is held to that answer within its stated tolerance, on its stated
  mesh. This is the charged square (below);
- the same problem with its source given as data. It is held to the exact
  answer within a tolerance that includes the interpolation's error;
- for `maxwell` in the frequency kind: TE and TM cases in 2-D, a
  reflection benchmark for each truncation, and a lossy, open problem with
  a known answer. That last is scattering by a lossy sphere, against its
  series solution, its absorbed power positive. So a wrong phasor sign or
  truncation shows.

**Every row of a map is exercised.** Loading a formulation checks that
each row any engine's map holds for it is exercised by at least one
benchmark. A row that is not could never be proven, and is refused. This
check is not built yet (plan § 4, T, slice 5): the load check holds a
benchmark's `exercises` to the formulation's kinds and properties, by name
alone. A map's rows are by level and choice, so the check waits for
benchmarks that name a kind's level, or its choice, where the kind has
rows at more than one. Built as stated, it would refuse both maps: no
benchmark exercises `charge_density`, `surface_charge` or `normal_flux`.

**A convergence study is the person's.** A person who wants one writes a
study with mesh sizes on an axis, and computes it in their own script.
femkit runs it as any study.

#### `electrostatics`, in its keys

Here is `electrostatics` in its keys, in part. The whole file is
`femkit/data/formulations/electrostatics.toml`, and every key is in
[`../formats/definitions.md`](../formats/definitions.md). Its benchmark
set is a table of its own:

```toml
description = "the electrostatic potential: -div(eps grad phi) = rho"
kinds = ["stationary"]                           # the step kinds it supports (§ 4.2)
science = "docs/science/electrostatics.md"
unknown = { name = "potential", symbol = "phi", space = "H1", unit = "V" }
meanings = { 2 = ["per unit depth", "axisymmetric"], 3 = ["full"] }
conventions = []

[properties.relative_permittivity]               # a name of the property list (materials.md § 1)
note = "eps_r: a real, positive number"          # what this formulation adds to the list's sentence
section = "1-terms-and-symbols"
complex = false

[conditions.potential]
description = "the face or the body is held at a potential (a Dirichlet condition)"
section = "3-conditions-on-a-face"
levels = ["boundary", "body"]                    # a face, or a body held whole
defines = { quantity = "phi", normal = "none", sign = 1 }   # the unknown's symbol: it fixes the unknown itself
parameters.value = { unit = "V", description = "the potential the face or the body is held at" }

[conditions.surface_charge]
description = "a free charge sits on the face (a conductor's surface, or a charged sheet); femkit writes the outgoing flux as -sigma"
section = "3-conditions-on-a-face"
levels = ["boundary"]                            # a face alone
defines = { quantity = "n.D", normal = "outward", sign = -1 }   # n . D = -sigma
parameters.value = { unit = "C/m^2", description = "sigma, the free charge per unit area on the face" }

[derived.electric_field]
description = "E = -grad phi"
section = "7-derived-quantities"
unit = "V/m"

[benchmarks.layered_capacitor]
description = "two materials in series between two held potentials, a named interface between them"
section = "91-layered_capacitor-two-dielectrics-in-series"
project = "layered_capacitor"
exercises = ["potential", "insulating", "interface", "relative_permittivity"]
tolerance = 1e-9

[benchmarks.layered_capacitor.reference]
potential_middle = { value = 0.8, unit = "V" }            # 4/5 V
energy_low = { value = 5.666680204032e-12, unit = "J/m" }

[benchmarks.charged_square_formula]                       # not built yet (plan § 4, T, slice 4)
description = "the charged square: a smooth charge through the Laplace square, written as a field's formula"
section = "92-charged_square-a-smooth-charge-through-the-square"
project = "charged_square"
study = "formula"                                         # the template holds three studies
exercises = ["potential", "insulating", "charge_density", "formula"]
tolerance = 3e-2

[benchmarks.charged_square_formula.reference]
potential_mid = { value = 1.2071067811865475, unit = "V" }    # (1/2 + sqrt(2)/2) V
potential_quarter = { value = 0.75, unit = "V" }               # 3/4 V
```

`charged_square_array` and `charged_square_file` are the same, with
`study` `array` and `file`. They exercise `data` in place of `formula`.

#### The charged square

**The charged square** is the template `charged_square`
([`projects.md`](projects.md) § 7). It is the Laplace square: side
s = 1 m, its left side held at 0 V and its right at 1 V, its top and
bottom insulating, vacuum. A charge density runs through it,
ρ = ε₀ (2π²/s²) (1 V) sin(πx/s) cos(πy/s). So the exact potential is
φ = (1 V)(x/s + sin(πx/s) cos(πy/s)). It meets both held sides, and its
normal derivative vanishes on the insulating ones. Its observables are
the potential at (s/2, s/4), (1/2 + √2/2) V, and at (s/4, s/4), 3/4 V.

Its three studies, each one benchmark, solve it on one mesh of size
0.1 m, with first-order elements:

- `formula`: ρ is a field's formula, `rho0 * sin(pi*x/side) * cos(pi*y/side)`.
  Its amplitude `rho0` is a definition computed in `definitions.py`;
- `array`: ρ is the definition `rho_grid`, a DataArray on a regular
  101 × 101 grid over the square, its ends included;
- `file`: the same grid, as a netCDF file of the template's `data/`.

**Its tolerance's basis** was measured on that mesh, Gmsh 4.15.2's: 144
nodes, 246 triangles. The runs used ε = 1 in place of ε₀, since the
problem is linear in it. The errors were:

- Elmer 26.2, its source the MATC expression of
  [`translation.md`](translation.md) § 14.5: −1.9e-2 V at
  (s/2, s/4), and −8.2e-3 V at (s/4, s/4). On a mesh of 0.05 m they are
  smaller, −3.9e-3 and −2.8e-3. So the error is the mesh's, and not a
  spelling's;
- NGSolve 6.2.2606, its source a CoefficientFunction: −1.0e-2 V and
  −1.8e-3 V.

The largest, 1.6e-2 relative, is held under 3e-2 with room. A misspelt
formula, by contrast, moves the potential by tenths of a volt: a sign, a
factor π², a sine for a cosine.

NGSolve's figures above were measured on Gmsh's mesh, and NGSolve's route
meshes with Netgen ([`mesh.md`](mesh.md) § 3). So its accuracy was also
measured on its route's own mesh, with NGSolve 6.2.2606: Netgen's mesh of
the unit square at a size of 0.1 m (136 nodes, 230 triangles),
first-order elements, ε = 1, the source a CoefficientFunction. The errors
were −1.15e-2 V at (s/2, s/4) and −3.2e-3 V at (s/4, s/4). The largest,
9.5e-3 relative, lies under 3e-2, so the tolerance holds. On Netgen's mesh
of 0.05 m they are −1.3e-3 V and −1.4e-3 V. The run through femkit's chain,
with the template, is not built yet (plan § 4, T, slice 4).

Given as data, NGSolve 6.2.2606's `VoxelCoefficient` on the 101 × 101 grid
gave −1.02e-2 V at (s/2, s/4). The interpolation added 1.2e-4 V, within
the same tolerance. Elmer's reader of data is not run yet
([`translation.md`](translation.md) § 14.5; plan
§ 4, T, slice 4). The data benchmarks hold it to the same tolerance once
it is run, and to a wider one only on that measurement.

A boundary's value given as a field's formula is exercised by no benchmark
yet. So no engine declares that form, and no condition's `value` accepts
it (the check of every row, above). The template, its benchmarks and its
section of the science document, which states this basis, are not built
yet (plan § 4, T, slice 4).

### 4.4 Extending the tree

- **A new family** is one data file, its science document, and a benchmark
  set for each step kind it supports. It changes no code but the engines'
  input writers for it.
- **A new step kind** is one entry in `step_kinds.toml`. Each family that
  supports it adds what the kind asks for, and a benchmark set for each
  such family is added.
- **Names.** A family is named by its physics, lowercase
  (`electrostatics`, `maxwell`, `heat`). A step kind is named by its
  calculation (`stationary`, `frequency`). A name is declared once, and
  never reused for another meaning.
- **An engine** states what it does with each family and step kind in its
  map (§ 6.1). An engine that solves `maxwell` at a frequency, but not its
  eigenvalues, says so. A study asking an engine for what it does not take
  is a line with its outcome in that engine.

### 4.5 Multiphysics: steps, couplings and studies

Several physics in one engine are solved in one study, whose steps one
engine solves together (§ 5.1). They are solved in one of two ways, each
declared as data:

- **In turn.** A study's steps are named, and each solves one physics.
  - A step takes from another what that step produced, by its name, in its
    `takes_from`. It takes a quantity that step's formulation derives
    (§ 4.3). A step kind's declared products, and what a family declares
    it can accept, are not built yet (plan § 4, after M9). For example,
    the `thermal` step takes the `optics` step's absorbed power density
    from it, as its heat source. The word `takes` is kept for what an
    observable or an output translator takes.
  - A step runs after every step it takes from. The order the file writes
    them in means nothing. femkit settles the order: each step after every
    step it takes from, and steps that take nothing from each other by
    their names' order. One function of the models domain gives it, beside
    the check of each hand-off. That function, and the order inside steps
    repeated in a circle, are not built yet (plan § 4, after M9).

  ```toml
  [steps.optics]
  physics = "optics"                          # family maxwell
  kind = "frequency"

  [steps.thermal]
  physics = "thermal"                         # family heat
  kind = "stationary"
  takes_from = { heat_source = "optics.absorbed_power_density" }   # a step's name, then a quantity its formulation derives
  ```

  - femkit checks each hand-off before anything runs: the step taken from
    is another of the study's, and its formulation derives the quantity.
    That the later family accepts the quantity, by its dimension, is not
    built yet (plan § 4, after M9).
  - Steps that take from each other in a circle are refused, unless the
    study repeats them. The later result may need to feed back, as when
    the temperature changes the metal's permittivity. Then the study
    repeats its steps in turn, until the change between two rounds is
    below the tolerance it states. It says how many rounds it allows, and
    the loop's method and its relaxation. Repeated steps are not built yet
    (plan § 4, after M9).
- **Together.** Physics whose equations must be solved in one system are
  joined in one step by **couplings**, which are not built yet (plan § 4,
  after M9). Each coupling is declared as data,
  `femkit/data/couplings/<coupling>.toml`. It states:
  - the families it joins;
  - the terms it adds to each. Joule heating adds its heat source σ|**E**|²
    to the heat equation, and a conductivity that depends on the
    temperature back;
  - the step kinds it holds for;
  - the section of the science document that states it.

  ```toml
  [steps.heating]
  physics = ["electric", "thermal"]           # two physics, on the same component's groups
  couplings = ["joule_heating"]
  kind = "stationary"
  ```

- **What stays one.** Every physics of a study lies on the same component,
  its groups and its one mesh, sized where each physics needs it. Each
  physics lies on its own groups, so heat may reach into a substrate that
  optics never sees. A material carries every property each physics reads,
  from the one property list ([`materials.md`](materials.md) § 1). A case
  holds every step, its physics and its couplings (§ 5.3). Whether a step
  may have a mesh of its own is open (plan § 4, after M9;
  [ADR 0019](../decisions/0019-section-order-block-states-axes-together.md)
  decision 4).
- **How an engine runs them.** Each engine runs a study's steps its own
  way, from the same list ([`translation.md`](translation.md) § 12.2;
  [ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)):
  - Elmer, by a numbered solver section for each, in order;
  - NGSolve, by femkit's main loop, which solves each step by one call and
    feeds each step's fields to the steps that take them.
- **Engines** declare which couplings they support, as they declare
  families and step kinds (§ 6.1). A study asking for one that the engine
  solving it lacks is a line with its outcome.
- **Across engines, studies.** Physics solved together, as tightly coupled
  equations, are steps of one study, solved by one engine, on its one mesh.
  Nothing couples two engines inside a study. Physics in different engines
  are different studies.
  - One study may take a result of another study as an input, case by
    case.
  - Studies may feed each other in a loop until they settle.

  This is stated where the studies are organized
  ([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
  decision 2). It is not built yet (plan § 4, after M9): a study takes no
  other study's result.
- **The first multiphysics** to be declared are two, each with its
  science document and benchmarks:
  - electromagnetic heating: an optics step's absorbed power taken by a
    heat step, in turn;
  - Joule heating: a coupling of electric and thermal physics in one
    stationary step.

**Scope.** Symmetry planes and periodicity are conditions a family lists
when it allows them. No family lists them yet, so a component is solved
whole.

A problem no formulation states is still possible, as a customization of
the nearest one (§ 8). Its results say so.

## 5. Studies, observables and cases

### 5.1 Studies

A project holds one or more studies, `studies/<study>.toml`. A study pairs
a component with what is solved on it: the physics of each step, and a mesh
recipe ([`projects.md`](projects.md) § 3). It holds everything that is not
the physics. It is the problem's design, and it names no engine
([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 1):

- The engine that solves it is chosen when it is solved, with
  `study prep <study> --engine <engine>` ([`workflow.md`](workflow.md)
  § 7), and it may be switched at any time.
- One engine solves a run. Every engine solves the same cases, and each
  engine's solves are kept apart.
- A study names no observables: an observables part names the studies it
  reads (§ 5.2).

**A study names no environment and no machine.** Only the solve, and the
stages the chosen engine's route composes for the mesh, are bound to an
engine. Where each stage runs is the run layer's one table, never the
study's ([`jobs.md`](jobs.md) § 1.3;
[ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)).
The study's `[solve]` and its tables named after an engine alone hold what
is an engine's. No stage before the solve takes anything from them. A
solve's process count is how it runs, so Elmer's mesh is cut for it in the
solve's own run, never in the conversion ([`mesh.md`](mesh.md) § 3).

A study's file holds:

| key | holds |
|---|---|
| `component` | The component it solves |
| `steps` | Each step, by its name: one physics, or several joined by couplings, and the kind of calculation (§ 4; *Its steps*, below) |
| `mesh` | The mesh recipe it uses: the mesh's engine-neutral description, for every engine, naming no mesher ([`mesh.md`](mesh.md) § 1; *Its mesh*, below) |
| `numerics` | The element family and its degree, and the linear solver and its tolerance (*Its numerics*, below) |
| `axes` | What varies, each axis keyed by the address of what it varies (*Its axes*, below) |
| `together` | Groups of axes that step together, each by its name (*Axes that step together*, below) |
| `solve` | What belongs to the solve, whatever engine solves: `resources`, what each of its solves and their reads asks for one set of the case's loop (*What each stage asks*, below) |
| `meshing` | `resources` alone: what its geometries, the engine's meshing and conversion stages, and its validations' stages ask in each engine (*What each stage asks*, below) |
| `observe` | `resources` alone: what its observe stages and its translate stages ask in each engine, for one set of the case's loop (*What each stage asks*, below) |
| `display` | A list of units, the study's display units, such as `["nm"]` for a nanogap. Which values show in them, and the unit a value shows in where none measures its dimension, are § 3.6's |
| `<engine>` | That engine's own options, by the engine's own names, in the place they go: `[elmer.solver]`, `[ngsolve.inverse]` (*An engine's own options*, below) |
| `validation` | The validation card, where the person adds it. Not built yet (plan § 4, H; *Its validation card*, below) |

**No key names an engine.** A study's file that writes `engine` does not
load: it is an unknown key, with the finding at it
([`core.md`](core.md) § 2).

#### Its steps

- A step of one physics names it by one name,
  `physics = "electrostatics"`.
- Inside femkit, in memory and in the writer input, a step's physics are a
  list, of one for one name, and a case's steps are a list in their order.
  So a second step and a step of several physics change no shape
  ([`translation.md`](translation.md) § 7.1).
  The match reads the case's steps so, each physics by the name the study
  gives it.
- `case.json` keeps its steps as a table by their names, each with its
  physics resolved (§ 5.3). So the lists change no case's ID.
- The one engine that solves the run solves every step. How a step takes
  what another produced, the order the steps run in and when they repeat
  are § 4.5's.
- A study holds one step. Several are not built yet (plan § 4, after M9).
  Each step after the first is an error, `not-built`, at its key, and the
  error refuses prep.
- A physics is never named as one of a step's own entries in the tables
  femkit writes ([`translation.md`](translation.md) § 4). Such a name is an
  error, `reserved-name`, at the step's `physics`.

#### Its mesh

The study names its mesh recipe. Which engines can realise it is a fact of
the translation: those with a route to it. `study list` shows it. It is
never a finding of the file, which names no engine, nor anything the
flowchart draws. Prep with an engine whose route cannot realise it is
refused, with the error at `mesh` ([`workflow.md`](workflow.md) § 2.2).

#### Its numerics

- The element family and its degree are common fields, each mapped to the
  engine by its row. The family builds the function space of the unknown
  each step solves for (§ 6.4).
- The linear solver is its kind and its tolerance.
- An adaptivity block, for a mesh that adapts, holds an error limit, a
  smallest element and a depth. It is not built yet (plan § 4, the
  bowtie).

#### What each stage asks: `[solve]`, `[meshing]` and `[observe]`

Each table's `resources` is stated, never derived.

- **`[solve]`** holds what belongs to the solve, whatever engine solves.
  Its `resources` is what each of its solves and their reads asks for one
  set of the case's loop ([`jobs.md`](jobs.md) §§ 1.2, 2). It is required,
  as `[meshing]` is, because every prep names an engine and writes the
  study's solves. So a study stating no `[solve]` does not load, and
  `project check` says so at the study's file: "`solve` is missing".
  Where its solves run, and which environment of the engine's family these
  resources choose, is the run layer's ([`jobs.md`](jobs.md) § 1.3).
- **`[meshing]`** holds `resources` alone. It is what its geometries, the
  engine's meshing and conversion stages, and its validations' stages
  (not built yet, plan § 4, H) ask in each engine
  ([ADR 0022](../decisions/0022-one-prep-step.md) decision 10, as
  [ADR 0032](../decisions/0032-one-job-per-case.md) decision 9 amends it;
  [`jobs.md`](jobs.md) § 1.2). It holds nothing of an engine's.
- **`[observe]`** holds `resources` alone. It is what its observe stages
  and its translate stages ask in each engine, for one set of the case's
  loop ([`jobs.md`](jobs.md) § 1.2). It is stated where an observables part
  reads the study, and it is never defaulted. A study that an observables
  part reads, and that states none, is an error of `project check` at the
  study, `resource-unstated`, naming the part. So prep, which refuses it
  (`has-findings`), never refuses it without `project check` saying where
  ([`workflow.md`](workflow.md) § 7;
  [ADR 0027](../decisions/0027-the-translation.md) decision 6).

**Two things only one engine has go under its name in `[solve]`,
`[solve.<engine>]`**, and apply only when that engine solves:

- its customizations (§ 8);
- its truncation of each radiation boundary. A truncation is an absorbing
  condition, or a perfectly matched layer with its profile, its parameters
  and the condition on its outer face. How a perfectly matched layer's
  layers are made is not decided yet ([`mesh.md`](mesh.md) § 3; plan § 4,
  M9).

Each may be limited by axis values where it says so, to the cases, or the
sets of a case's loop, whose values it names. Each is recorded in that
engine's solves' `stage.json` (§ 9.4) and in every result. A perfectly
matched layer under one engine's name and an absorbing condition under
another's are two numerical approximations of one stated radiation
condition, and their analysis shows it (§ 10.2). Neither customizations
(plan § 4, M8) nor truncations (plan § 4, M9) are built yet. So, as built,
`[solve]` holds `resources` alone.

#### An engine's own options

**An engine's own options stand in a table named after it, and the place
they go.**

- Each entry is one of the engine's own options, by the engine's own name,
  with its value: a number, a truth, a text or a list of them.
- It is handed to that engine alone, as written, after femkit's own lines,
  so it wins over them. Each engine is handed its own table alone, so
  another engine's never changes its solves. How each engine writes them is
  [`translation.md`](translation.md) §§ 7, 12.1's.
- femkit reads no option's name or value. A name the engine has not is the
  engine's to refuse, in its own words.
- The places are the engine's declaration's
  ([`translation.md`](translation.md) § 6.4):
  - for Elmer, the sections of its input, `[elmer.solver]` or
    `[elmer.simulation]`, and a section written for each group, per
    group, `[elmer.boundary_condition.<group>]`;
  - for NGSolve, the calls of femkit's library that take options: `space`,
    `bilinearform`, `linearform` and `inverse`.

```toml
[elmer.solver]
"Linear System Max Iterations" = 500

[ngsolve.inverse]
inverse = "umfpack"
```

Four findings hold the tables' form, each an error at its key:

- a table named after no engine that takes options, `no-such-tool`,
  naming those that do;
- a place the engine has not, `no-such-place`, naming the places it has;
- an entry of a place written for each group that is no group's table,
  `group-needed`;
- a group's table in any other place, `no-group-here`.

A group a table names that the component does not promise is
`not-promised`, as a physics' is (*The pairing*, below).

#### Its axes

**An axis varies one of four things**, each an input a card declares:

- a definition written as its value;
- a value of the mesh recipe;
- a numerics field;
- a material assignment's dataset.

An axis makes cases, or it is its case's loop (*Cases and loops*,
below). Each axis is keyed by the address of what it varies
([`projects.md`](projects.md) § 5).

**Its values** are plain numbers, with its `unit` stated once on the axis:
`values = [0.1, 0.05, 0.025]`, `unit = "m"`
([ADR 0021](../decisions/0021-definitions.md)). An axis over a dataset
holds the datasets' names. In place of `values`, an axis may state
`function`: the name of the function in the project's `definitions.py`
that returns them, as a list of plain numbers in SI, computed at prep
(§ 3.4). Such an axis states no `unit`, since its values are in SI. femkit
converts the values to what the varied field reads.

**A value computed from another is a computed definition**, not an axis.
For example, the mesh in the gap at a tenth of the gap is a definition
whose function in `definitions.py` returns `defs.gap / 10`. The recipe's
`sizes.gap` names it, and the gap alone is swept (§ 3.1;
[`mesh.md`](mesh.md) § 1).

**An axis's values are checked in their key's place.** A computed axis's
values are checked once its function has run. What its function returns
is checked as a computed definition's result is: a list of finite numbers,
never empty (§ 3.4). The check depends on what the axis varies:

- a definition's value: the check takes every value resting on it again
  from it, in its dimension;
- a recipe's or a numerics value: the value is put in place, and its part
  loaded again by its schema. A recipe's value is checked again by its
  own rules at that key. It is compared with the dimension of what the
  key holds now only where that holds no finding of its own;
- a dataset: it must be one its material holds, and the material's
  datasets are the finding's choices.

What the varied part finds wrong of its own is that part's finding, never
the axis's: its file does not load, or another of its keys, or the value
it holds now, does not read. An axis keyed by no address of what it may
vary names, as its right value, the address it most likely means:
`[axes.bias]`, `project:definitions.bias`.

#### Axes that step together

**Axes that step together** are for values no function relates, such as
each fabricated sample's gap with its measured tip radius. The n-th case
takes each one's n-th value: three cases, not nine. A group's `axes` are
two or more addresses of the study's axes, with as many values each
([ADR 0019](../decisions/0019-section-order-block-states-axes-together.md)).

```toml
[together.samples]
axes = ["project:definitions.gap", "project:definitions.tip_radius"]
```

Each of these is a finding at its key:

- an address no axis of the study has;
- an axis in two groups;
- axes holding different numbers of values.

**Several axes are crossed**: every value of each is taken with every
value of the others. A group stepping together is crossed as one axis, at
the place of its first axis as the study writes them. That order is the
order of the cases and of each loop's sets.

#### Cases and loops

**An axis that changes what the geometry or the mesh is handed makes
cases. Every other axis is its case's loop**
([ADR 0032](../decisions/0032-one-job-per-case.md) decisions 1–2).

```mermaid
flowchart TB
    A["each axis of the study,<br/>or each group of axes stepping together"]
    Q{"does it change what the geometry<br/>or the mesh is handed:<br/>the component's inputs, or the recipe?"}
    C["it makes cases"]
    L["it is each case's loop"]
    CS["the cases: every combination of their values,<br/>each case its own geometry or mesh<br/>and its own job"]
    SS["each case's sets: every combination of the loop's values,<br/>run inside the case's one solve, on its one mesh,<br/>as the engine's route says"]
    A --> Q
    Q -->|"yes: one of its axes does"| C
    Q -->|"no"| L
    C --> CS
    L --> SS
```

This rule is the one statement of which axes make cases. It is read from
the documents femkit hands the geometry and the mesh, the component's
inputs and the recipe ([`workflow.md`](workflow.md) § 4). It is never read
from a step's or a kind's name.

- A mesh size, a gap or a tip radius makes cases, each with its own
  geometry or mesh and its own job.
- A wavelength, a material's dataset or an element's degree makes no
  case.
- Each case runs every **set** of its loop inside its one solve, on its
  one mesh, as the engine's route says
  ([`definitions.md`](definitions.md) § 4, `[route.solve] loop`). The sets
  are every combination of the loop's axes, or their values stepped
  together, by the rules above that form the cases.
- What a case's geometry and mesh are handed is the same at every set of
  its loop, so it is resolved once. Each set's table holds each value the
  loop varies (§ 5.3).
- An axis that steps together with one that makes cases makes cases too:
  each case holds its values of the group.
- Which axes make cases is the same in every engine. So every engine
  solves the same cases and the same loop.
- A study with no axis that makes cases has one case.

#### The pairing

**The pairing is checked before anything runs, and said once, in the file
that needs changing**, at the key that names what is wrong. Its findings
are:

- a group the component does not promise, `not-promised`, at the
  physics', the recipe's or an engine's own options' key naming it. For a
  group an observables part's script reads that the component of a study
  it reads does not promise, the finding is at the line of the script that
  reads the group ([`translation.md`](translation.md) § 9). Its choices are
  the groups the component promises, and the closest is offered ("did you
  mean `sides`?");
- a condition or a source on a group of a level its kind does not stand on
  (§ 4.3), `wrong-level`, at the physics' key naming the group (below);
- a dimension the physics states no meaning for, at its `meaning.<d>`;
- an axisymmetric physics paired with a frame stating no axis of
  revolution, at the component's `frame.symmetry`
  ([`geometry.md`](geometry.md) § 3);
- a property a material lacks, at the material's.

**`wrong-level`** stands at `conditions.<group>` for a condition, and at
`sources.<name>.on` for a source. One physics serves several components,
so a key may be right in one study and wrong in another.

- Its sentence names the study and the component, as `not-promised`'s
  does. Then it says where the kind stands and what the group is, each
  called as a message calls a group ([`translation.md`](translation.md)
  § 4): "the study `potential_distribution` pairs this physics with the
  component `slab`: `insulating` stands on a face; `low` is a body".
- It is given once per key and code, however many studies show it. Its
  one message names each study where it is wrong, with its component, as
  an observables part's findings name their studies (§ 5.2).
- Its choices are the groups that component promises at a level the kind
  stands on.

**A body piece that takes no material** from any group, where the
formulation reads a property, is the groups check's, before the engine,
since only the built geometry says which groups fill a piece
([`materials.md`](materials.md) § 6; [`geometry.md`](geometry.md) § 5.1).

**The step kind and the element family are the study's own**, each held
to its step's formulation whether or not its component is there (§ 6.4).
A part the study uses that does not load says so on itself. What the
study pairs with it is checked once it loads. femkit never judges whether
a group suits what is stated on it: the level a kind stands on is a fact
of the group's declared dimension, never of where the group lies
([`geometry.md`](geometry.md) § 5).

**A study that uses a broken part** reads *needs attention*, and offers
no prep until the part is fixed. The parts it uses are those of § 5.3.
What the study shows, and why, is [`projects.md`](projects.md) § 8.

#### Its validation card

**The validation card**, `[validation]`, stands in a study where the
person adds it. It holds:

- `enabled`, which turns it on or off;
- the validations to run beside the stages they look at, each reporting
  notices for information alone.

It decides which validation stages prep makes, and is in no case's
identity and no stage's record ([`validation.md`](validation.md) § 1). It
is not built yet (plan § 4, H).

#### The Laplace square's study

The Laplace square's study, `potential_distribution`, in short. The whole
file, each key with its help, is the template's
`studies/potential_distribution.toml` ([`projects.md`](projects.md) § 7).
It names no engine. `study prep potential_distribution --engine elmer` and
`--engine ngsolve` each choose one to solve it:

```toml
schema = 3
component = "square"
mesh = "uniform"                        # its recipe: what mesh is wanted, naming no mesher
display = ["m", "V", "V/m"]

[steps.potential]                       # a step, by its name
physics = "electrostatics"
kind = "stationary"                     # its step kind (§ 4.2)

[numerics]
element = { family = "lagrange", degree = 1 }
solver = { kind = "direct" }            # or { kind = "iterative", tolerance = 1e-10 }

[axes."mesh:uniform:size"]              # keyed by the address it varies
values = [0.1, 0.05, 0.025]
unit = "m"

[solve.resources]                       # what each solve and its read ask for one set, whatever engine solves
ranks = 1
threads = 1
gpus = 0
wall = "00:10:00"
memory = "2G"

[meshing.resources]                     # what its geometries and, in each engine, its meshes ask
ranks = 1
threads = 1
gpus = 0
wall = "00:05:00"
memory = "1G"

[observe.resources]                     # what its observables ask for one set, in each engine
ranks = 1
threads = 1
gpus = 0
wall = "00:05:00"
memory = "1G"
```

### 5.2 Observables

An **observables part** is a folder of the project, `observables/<o>/`. It
holds its file, `observables.toml`, and its script, `observe.py`
([`projects.md`](projects.md) § 2;
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)).

- It reads studies after they solve, since a study names no observables,
  and it ranks after them ([`projects.md`](projects.md) § 4).
- Each observable is a typed value, declared as a definition is (§ 3.2):
  the standard forms it takes and what it gives.
- Its function in `observe.py` computes it, reading every other value
  through `defs` ([`translation.md`](translation.md) § 9). There is no
  observable without its function.
- Every part's `observe.py` runs where the run layer's table runs femkit's
  observe program, which the part does not name ([`jobs.md`](jobs.md)
  § 1.3).

`observables.toml` holds:

| key | holds |
|---|---|
| `schema` | The shape of the file, `3` (§ 2) |
| `studies` | The studies it reads, by name: any whose components promise the groups its script reads (*The studies it reads*, below) |
| `observables.<name>` | Each observable, by its name, its help the comment above its table (below) |

**Each observable** states:

- `function`, the name of its function in `observe.py`;
- `takes.forms`, the standard forms of the solve's output it reads, each
  by its artifact type: the read stage's, `form/nodes`, or one an output
  translator gives, by the type its translator declares it under
  ([`workflow.md`](workflow.md) §§ 2.2, 2.4);
- what it gives, a typed value: `type` and `unit`, and, for an array over
  the case's own dimensions, `dims` (§ 3.2;
  [ADR 0021](../decisions/0021-definitions.md)). `dims` names each
  dimension with its coordinate's unit: `dims = { x = "nm" }` is a profile
  along a line.

That value is what its function returns at one set of its case's loop.
femkit adds the loop's dimensions (§ 10.1), so a spectrum is an
observable.

Two parts of the layered capacitor's template, each reading its one study,
in short:

```toml
# observables/layer_potentials/observables.toml
schema = 3
studies = ["potential_distribution"]    # the studies it reads

# the potential on the interface
[observables.potential_middle]
function = "potential_middle"
type = "float"
unit = "V"

[observables.potential_middle.takes]
forms = ["form/nodes"]                  # the standard form its function reads
```

```toml
# observables/layer_energies/observables.toml
schema = 3
studies = ["potential_distribution"]

# the field's energy in the first layer, per metre of depth
[observables.energy_low]
function = "energy_low"
type = "float"
unit = "J/m"

[observables.energy_low.takes]
forms = ["form/nodes"]
```

#### What a function is handed

`observe.py` holds a function per observable. Each takes one argument,
`case`, the one object femkit hands it. femkit calls the function once for
each set of its case's loop (§ 5.1). The function computes one set's
value, and femkit puts the values together (§ 10.1). The object holds:

| attribute | holds |
|---|---|
| `case.run` | The solve run it reads, its folder as a `pathlib.Path` (below) |
| `case.study` | The study, by its name, as text |
| `case.forms["<form>"]` | Each standard form its `takes.forms` names, by that declared name, `case.forms["form/nodes"]`: a mapping, since a form's name holds a `/`, which no attribute takes (below) |

**`case.run`** is the run its observe stage takes (§ 10.1). For a case
with a loop, it is the folder of the set the function is called at. The
files the solve's form says it writes lie there, each checked by its
SHA-256 before the script runs ([`jobs.md`](jobs.md) § 2).

**Each form in `case.forms`** is the file of the set the function is
called at, a `pathlib.Path` in its run, which its read stage wrote, or a
translate stage. Each is checked by its SHA-256
([`workflow.md`](workflow.md) §§ 2.2, 2.4). Each field in it is named by
the formulation's declared name, such as `potential`, electrostatics'
`unknown`, never by an engine's. So one script reads every engine's
solves.

**The object holds nothing else.** Every other value the function reads
through `defs`, bound to the set it is called at: every name
[`translation.md`](translation.md) § 9 gives `observe.py`. Among them is
what the engine was given, `defs.engine`. Each group's regions in the
engine's mesh are among it, and their one home is the engine's mesh
report ([`mesh.md`](mesh.md) § 3).

**The parser's read turns the engine's files in `case.run` into the
first standard form**, `form/nodes`, and an output translator turns one
standard form into another, where a part names one
([`workflow.md`](workflow.md) § 2.4). The script reads what it needs,
loading, extracting and interpolating as it likes. femkit itself reads
nothing inside the solver's data. It neither samples, converts nor
verifies it (§ 10.1).

The two observables above, in short, each in its part's `observe.py`.
Each reads `form/nodes`, the same for every engine, so each part's one
script serves every engine's solve:

```python
# observables/layer_potentials/observe.py
import numpy
import xarray

import project.definitions as defs


def potential_middle(case):
    """The potential on the interface, halfway up."""
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes:  # the solve's values at its nodes
        on = nodes["in_group"].sel(group=defs.groups.middle.name).values.astype(bool)
        y, potential = nodes["y"].values[on], nodes["potential"].values[on]
    # The interface runs up the slab at x = interface: linear interpolation between its own nodes,
    # in the order they lie along it.
    along = numpy.argsort(y)
    return float(numpy.interp(defs.height / 2, y[along], potential[along]))  # in V, as declared
```

```python
# observables/layer_energies/observe.py
import xarray

import project.definitions as defs


def energy_low(case):
    """The field's energy in the first layer, per metre of depth."""
    material = defs.materials[defs.groups.low.material]          # the material that fills `low`
    epsilon = defs.constants.vacuum_permittivity * material.relative_permittivity
    with xarray.open_dataset(case.forms["form/nodes"]) as nodes: # the solve's values at its nodes
        return energy_in(nodes, defs.groups.low.name, epsilon)  # in J/m, as declared


def energy_in(nodes, group, epsilon): ...   # the person's own: ½ ε |∇φ|² summed over triangles
                                            # it builds from the nodes that lie in the group
```

#### What femkit checks of what a function returns

A function must return a typed value, held by the one check of § 3.2
before the one store writes it, as a definition's result is. Its
dimension is the person's promise, written as its unit, as a definition's
is. Each of these fails its observe stage's run, naming the observable and
the case:

- a value that does not match its declaration, or is not finite;
- an exception;
- a call past the time limit.

**One dimension, one set of coordinates and one unit in a part.** A
part's observables share one file, `observables.nc`. So a dimension two of
them lie over has one coordinate there, in one unit.

- Its unit is held before anything runs: two observables giving one
  dimension two units are `dimension-two-units` (*Checked before anything
  runs*, below).
- A dimension of a study's loop has its coordinate and its unit in the
  file already (§ 10.1). So a `dims` dimension named as a loop dimension of
  a study the part reads is `dimension-of-loop` (below).
- Its values are held once the functions have run, before anything is
  written, by the one check of a typed value (`programs/store.py`). Two
  observables returned with different coordinates along one dimension are
  refused. The refusal is recorded in the run's `returned`, naming both
  observables and the dimension, and the observe stage's run fails. The
  writer is never handed such arrays. xarray, left to itself, joins them
  and fills the gaps with NaN (measured with xarray 2026.12.0, in
  `toolbox`; xarray is not pinned).

#### What `observe.py` may import

`observe.py` may import:

- what the environment it runs in declares it provides
  ([`envs.md`](envs.md) § 3.2). Where the table names a family, that is
  what every environment of the family provides. Where it names `engine`,
  it is what every environment of every engine's family provides, since a
  study names no engine;
- the modules of the packages its project's one `[packages]` list holds,
  conda's or pip's, each by the name the project states it is imported by,
  and a zip module of the project's `modules/` folder (§ 2);
- `project.definitions`, as `defs` ([`translation.md`](translation.md)
  § 9), and any module of Python's standard library;
- the modules of femkit that [`translation.md`](translation.md) § 9 lets
  it import.

It is never a package installed into the environment by hand.

- An import of anything else is a finding at its line, before any solve.
  The file is read without running it, as `definitions.py`'s imports are
  (§ 3.1).
- A statement at its top level that is neither an import nor a function is
  a finding too.
- The check is handed what it may import from the run layer's table,
  where `observe.py` runs (above), by the registry
  ([`framework.md`](framework.md) § 7.1; [`api.md`](api.md) § 6).
- A finding in `observe.py` is its part's. Its subject is the file's
  address, `observables:<o>@observe.py` ([`projects.md`](projects.md)
  § 5), and it counts in the part's state.

#### The studies it reads

**The studies it reads** are any whose components promise the groups its
script reads. So one part serves the bowtie's convergence and sweep
studies alike. It reads each solve of their cases, whatever engine solved
it, in one of two ways:

- it reads a standard form, which every engine's solve reaches through its
  read and any output translators;
- or the person writes its script to read each engine's files.

**Names are unique across the parts that read one study.** So a
benchmark's reference and an analysis name an observable by its name
alone. Two parts reading one study that share a name are a finding at the
later part's observable, in the reading order
([`projects.md`](projects.md) § 4).

#### Checked before anything runs

Each of these is a finding at its key. It is given once per key and code,
however many values or studies show it, and its one message names the
studies ([`core.md`](core.md) § 10):

- a study `studies` names that the project does not have;
- a `function` that `observe.py` lacks, or one that does not take one
  argument. The file is read without running it, by the one static reader
  that `definitions.py` is read by (§ 3.1), told this signature;
- a read of `defs` naming nothing in a study it reads, at its line: a
  definition the project lacks, a group a component of the studies it
  reads does not promise (§ 5.1), or any other name naming nothing
  ([`translation.md`](translation.md) § 9);
- a form that no chain of translators reaches from `form/nodes`, which
  every engine's read gives, `no-such-form`: no read and no translator
  gives it, or the translator that gives it takes a form that is not
  reached in turn ([`workflow.md`](workflow.md) § 2.4);
- a `type` or `unit` a typed value could not have (§ 3.2);
- a dimension two of its observables name in two units,
  `dimension-two-units`, at the later observable's
  `observables.<name>.dims.<dimension>`, in the file's order. It names the
  earlier observable and the unit it gave, which is its right value. Each
  later observable that gives it another unit than the first is one
  finding;
- a `dims` dimension named as a dimension of the loop of a study it
  reads, `dimension-of-loop`, at `observables.<name>.dims.<dimension>`,
  naming each such study;
- an import outside what it may import (above).

#### What an error in it stops, and what it changes

**An error in it refuses the prep of each study it reads.** It is no part
a study uses (§ 5.3), so changing it makes no case anew. But prep writes
its observe stages.

- While it has an error, such as a script reading a group no component of
  the study promises, prep of each study it reads is refused,
  `has-findings`, naming the part, and nothing is written. So are the
  commands that read its cases (§ 5.3).
- Each such study reads *needs attention* meanwhile
  ([`projects.md`](projects.md) § 8; [`workflow.md`](workflow.md) §§ 6,
  7).
- An observables part whose file does not load names no study it reads,
  since it names them in that file. So prep of every study is refused
  while it does not load, and `project check` names it `unloadable`.
- Any other part is named by the studies that use it, so one that no study
  uses stops no prep.

**It changes nothing a solve is made from.** An observables part enters no
case, no solve's record and no solve's preparation (§ 9.4;
[`jobs.md`](jobs.md) § 3). Adding or changing an observable runs its
observe stage again, never the solve (§ 10.1).

### 5.3 Cases

**A case is the component, the steps' physics, the materials' data, the
mesh recipe, the numerics, one point of the axes that make cases, and its
loop.** Its loop is the sets of the axes that make no case, the same for
each case (§ 5.1).

Nothing an observables part says enters a case. Of what is bound to an
engine, only each engine's own options enter it, as written (§ 5.1). So a
case holds everything each engine's solve of it is handed, and adding an
observable changes no case ID. Every engine solves the same cases, so
switching engines changes none.

**Each study's cases are its own.** `study prep` writes them, in its cases
step, in the study's folder, `cases/<study>/<id>/case.json`. femkit never
shares a case between studies, so two studies of the same content each
write their own.

#### What prep writes, and what refuses it

Prep writes one `case.json` per point the study lacks, each holding its
loop. A case is complete: every default the schema has is written into it,
and every material's data is worked out for it
([`materials.md`](materials.md) § 6). So nothing about a case depends on
femkit's version or a person's settings.

**The parts a study uses** are those its cases rest on:

- the project file and its definitions;
- the study;
- its component;
- the physics of its steps;
- its mesh recipe;
- the materials they assign.

An observables part reading the study is never one of them, so it makes no
case anew.

**Prep is refused, naming the part**, while:

- a part the study uses does not load, or `project check` has an error on
  one. This is the part's state `errors` ([`projects.md`](projects.md)
  § 8), one predicate. A warning or a note stops nothing;
- an observables part reading the study has an error, or any observables
  part's file does not load (§ 5.2);
- a translator of the project's that serves the study has an error
  ([`workflow.md`](workflow.md) § 2.4).

`study flow`, `result show` and `result compare` read the study's cases as
prep makes them, so each is refused the same way, naming the same part
([`workflow.md`](workflow.md) § 7).

#### `case.json`

`case.json` holds `schema`, `component`, `steps`, `mesh`, `numerics`,
`options`, `point` and `loop`, each resolved:

- `component`: its geometry script's SHA-256, the values its script reads,
  as femkit's static reader finds them ([`translation.md`](translation.md)
  § 9), and each declared file's SHA-256 ([`geometry.md`](geometry.md)
  § 3). It also holds its frame (its dimension and unit), its promised
  groups, and its assignment with each dataset's name and content
  ([`materials.md`](materials.md) § 6). So a script reading one more
  definition makes the case, and its stages, anew, as a stage's record
  holds the values its scripts read ([`workflow.md`](workflow.md) § 4);
- `steps`: each step by its name, with its kind, its physics, and what it
  takes from another step. Of the physics' `meaning`, only the component's
  dimension's is held;
- `mesh`: the recipe resolved, with each mesher's own options as written
  ([`mesh.md`](mesh.md) § 1);
- `numerics`;
- `options`: each engine's own options, under the engine's name, as the
  study writes them (§ 5.1);
- `point`: each address of an axis that makes cases, and its value. The
  axis point is applied: a definition's value is replaced, and every value
  resting on it is taken again from it;
- `loop`: its sets, in their order. Each set is a table of each loop axis's
  address to its value, with every value resting on it at that set. The
  loop holds none where the study's axes all make cases.

**A value varying in space**, in a case: a field's formula is held as
[`core.md`](core.md) § 11.1 says a case holds it. Data is held as its unit,
its coordinates' extents and the SHA-256 of its values: the person's
file's, or the kept array's. Neither form is built yet (plan § 4, T,
slice 4).

**Every value is in exact form.** Every quantity is written as
`{"value": "<p/q>", "dimension": {"<base>": <power>}}`: its exact value in
its dimension's canonical units ([`core.md`](core.md) § 11).

- The quantities are a definition, a coordinate, a condition's or source's
  parameter, a material's value or range, and a mesh size. A coordinate is
  a length, since no file but the script writes a bare one (§ 3.6).
- Every other number, such as a degree or a direction's component, is
  written as its exact value in text (`"2"`, `"-1/2"`). So `-1` and `-1.0`
  are one value.
- Every schema default is written.
- A mesher's or an engine's own options are held as written, since femkit
  reads none of them.

**`case.json` is a typed model.** Its component, steps, mesh and numerics
are each a model derived from its part's own schema (`in_case`: the same
fields, each quantity held exact). So each field stays declared once, in
its part's file. Its point is a table of each axis's address to its exact
value, and its loop is a list of such tables. Its writer, the workflow's
readers, a stage's `stage.json` and the format page read the model, never
a table read back by its keys' names.

#### The case ID

**A case is named by its content, its ID**, within its study. The ID is
the SHA-256 of `case.json`'s canonical JSON: keys sorted, no whitespace,
UTF-8.

- Two spellings of one value give one ID: `{value = 500, unit = "nm"}` and
  `{value = 0.5, unit = "µm"}` give the same.
- Renaming a group or a material changes the case and its ID.
- The ID serves the prep of the same study alone, to know a case it wrote
  already.
- It enters no stage's record. A stage's record holds of its case what the
  stage is handed ([`workflow.md`](workflow.md) § 4). So a case whose loop
  changed is a new case, and its geometry and mesh are found made.
- The prep's plan holds a step for each case it adds. A step that its
  materials' changed data makes names the case it renews
  ([`materials.md`](materials.md) § 6). The prep's outcome is the cases it
  keeps ([`workflow.md`](workflow.md) § 7).
- A case the study does not make now is never deleted. Its stage folders,
  which no current case uses, are listed and keep their runs, and femkit
  removes none ([`workflow.md`](workflow.md) § 4).

#### A case's label

**A case's label** names it to a person, its job's folder and the Runs job
chooser among them. It is each axis that makes cases, in the study's
order, joined by `-`:

- Each axis is written by the last name of its address, longer where two
  of the study's axes share it, with its value and its unit as the study
  writes it.
- For an axis whose `function` computes its values, the value is written
  in SI, with the SI unit of what it varies, spelt by `coherent` from the
  unit that is written in ([`core.md`](core.md) § 11): `V` for a
  definition written in volts.
- A character that a folder's name cannot hold is written `_`.

An example is `size-0.05m`. A set of a case's loop is named by the same
rule over the loop's axes, `wavelength-650nm`. One function writes both,
`axes.label` ([`jobs.md`](jobs.md) §§ 1.2, 5.6).

#### `case list`

`case list` shows each study's cases under it, the design layer alone: no
stage and no state, which are the Runs workspace's and `study flow`'s
([`workflow.md`](workflow.md) § 7). It shows:

- each case's axis values, how many sets its loop holds, and whether the
  study makes it now;
- for each case, its materials: where each name finds its material now,
  the dataset and its source;
- for a case the study does not make now, the material data that changed
  ([`materials.md`](materials.md) §§ 4, 6);
- a study whose cases prep cannot make now, and why;
- each case's match in each engine that solves it. It is not built yet
  (plan § 4, T, slice 5).

A case may be named by a unique prefix of its ID. The cases the study
makes come first, then those it does not make now. Within each, they come
in the study's own order: axis by axis as it declares them, each value
where its list puts it.

**Execution benchmarks**, such as ranks and threads, are job requests, not
cases: the same case run on different resources must give the same
answer.

## 6. The map, the match and proof

- An engine's **map** is what it does with each key you write, one row at
  each level of group the key may stand on and each choice that can be
  built, as [`translation.md`](translation.md) § 8 holds it. Each row
  writes its line or says why the engine lacks it
  ([`translation.md`](translation.md) §§ 5–6;
  [ADR 0034](../decisions/0034-the-translation-is-a-map.md)).
- The **match** applies the chosen engine's rows to a case (§ 6.2).
- A **proof** records that a machine's install of the engine reproduced
  the benchmarks that exercise its rows (§ 6.3).

Not built yet: the match report of `case match` and `study match`, and the
proof (plan § 4, T, slice 5).

### 6.1 An engine's map, and what its rows rest on

An engine's files, and what each holds, are listed once in
[`translation.md`](translation.md) § 11. A map's rows, their fields and
the load check that holds them complete are its §§ 6 and 8. This
contract's rules rest on these of an engine's files:

- **What a solve writes**: the artifact types each formulation's map
  declares a solve of it writes, `writes`. Each solve's form names them,
  and femkit's check holds them ([`translation.md`](translation.md) § 7.7;
  [`workflow.md`](workflow.md) § 2.2).
- **Its parser**, which `engine.toml` names. It knows its engine's
  formats. Its status is the solve stage's check, and its read is
  the read stage's program ([`translation.md`](translation.md) § 13.1). For
  an engine whose input is a
  program, its reading pass, its status and its read are femkit's one
  program package's, shared ([`translation.md`](translation.md) §§ 6.4,
  11, 12).
- **Its units** and how it takes lengths. The match converts each value
  into the unit its row gives before it enters the writer input
  ([`translation.md`](translation.md) §§ 6.4, 7.1).
- **Its defaults**, each with why it holds, and what every input states
  and what none states. femkit's check of the rendered input holds both
  ([`translation.md`](translation.md) §§ 6.3, 6.4, 7.7).
- **Its syntax table** for a field's formula, by which the tree femkit
  hands is spelled ([`translation.md`](translation.md) § 6.4). It is not
  built yet (plan § 4, T, slice 4).
- **Each row's digest**, the hash of its declaration, so a proof names
  exactly what it answered (§ 6.3). It is not built yet (plan § 4, T,
  slice 5).
- **Its GPU environment**, where its family has one, which adds what only
  it can do, such as AmgX ([`envs.md`](envs.md) § 3.5).
- **The places that take the person's own options**: its input's sections,
  or its library's calls (§ 5.1; [`translation.md`](translation.md)
  § 6.4).
- **Its extension points**, and what each does (§ 8). They are not built
  yet (plan § 4, M8).

How what each engine used is read, and the form a value varying in space
takes in each engine, as measured, are [`translation.md`](translation.md)
§§ 14.1 and 14.5's.

### 6.2 The match and its report

**The match applies the chosen engine's map to a case**
([ADR 0034](../decisions/0034-the-translation-is-a-map.md) decision 3).

- For each line of the case, it finds the row by the line's map key, the
  level of its group, its choice and the form its value is written in.
  Finding a row by the form a value is written in is not built yet
  (plan § 4, T, slice 4, a row's `forms`).
- It converts the value into the row's unit and gives it the row's sign.
  Where the row says why the engine lacks the line, it gives the line
  `unsupported` ([`translation.md`](translation.md) §§ 2, 5).
- It is the models domain's one applier of a map: prep's stages step,
  `study match` and `case match` all run it. The engine's parser only
  spells what the match gives ([`translation.md`](translation.md) § 7.3).

**`case match CASE [--study S] --engine E`** matches a case in that
engine, with the study's `[solve]`, and with what the study states under
the engine's name. It prints the match report, and writes nothing.
**`study match STUDY --engine E`** does this for every case of a study. It
shows each element once, `unsupported` where any case's line is
([ADR 0027](../decisions/0027-the-translation.md) decision 12).

The report has one line per element:

- the engine's route for the mesh;
- each group the physics uses;
- each material assignment, convention, condition, radiation boundary and
  its truncation, and source;
- a value varying in space, by its form;
- each numerics item.

Each line says one of these, and nothing more:

| value | meaning |
|---|---|
| written | the engine's map writes the line ([`translation.md`](translation.md) § 5) |
| `unsupported` | the engine lacks the line, with the map's reason |
| `customized` | covered by a customization (§ 8; not built yet, plan § 4, M8) |

**The mesh's lines** are its engine's route's ([`mesh.md`](mesh.md) § 3):

- No route to the case's mesh is `unsupported`. That line is
  [`workflow.md`](workflow.md) § 2.2's. An example is a component's own
  mesh in an engine that has no route from one.
- A line on a group whose level the route does not keep is `unsupported`,
  its reason naming the stage that drops the level
  ([`translation.md`](translation.md) § 5).

An observable is no line. It is computed after the solve, from the groups
as the built geometry holds them (§ 5.2).

What prep does with each line is § 7's. Each line's outcome is in the
solve's record (§ 9.4; [`translation.md`](translation.md) § 5).

### 6.3 Proof

A row counts as proven in an environment once that environment's solve
has reproduced, in runs, the formulation's benchmarks that exercise it
(§ 4.3). Each is an easy problem's exact answer, held within its accuracy
tolerance. A benchmark is the study a formulation's benchmark names, in
its template's demo. Whichever command preps it, it is prepped and run as
any study. The runs go in three steps:

1. `formulation verify FORMULATION --engine E` preps each benchmark's
   study (below).
2. The person launches each benchmark's jobs: its geometry job, then each
   case's job, by `femkit job launch` or `bash job.sh` in each job's
   folder ([`jobs.md`](jobs.md)).
3. `formulation record FORMULATION --engine E` records the rows each
   benchmark proved (below).

#### `formulation verify`

`formulation verify` preps the study of each of the formulation's
benchmarks, in the demo of its template,
`demos/<template>` ([`projects.md`](projects.md) § 7). It preps in the
engine `--engine` names, one engine a run, as `study prep --engine` does
(§ 11.1). It preps for this machine (*A proof is per machine*, below).

- **Before it preps, it holds each such demo to femkit's shipped
  template**, by the demo's state ([`projects.md`](projects.md) § 7). It
  reads that state from the demo's record, `.femkit/demo.json`. It places
  no demo: `project demos` is the one placer.
- A demo that is `missing`, `out_of_date`, `changed` or `not_a_demo` is
  refused, `Refused` · `demo-not-current`. The refusal names each, with
  `project demos <template>` for that demo alone. That command's own plan
  places the demo, or shows what replacing it moves aside, and waits for
  the person's yes: one consent for one plan ([`api.md`](api.md) §§ 3,
  4.2).
- A demo a running job is in is refused, naming its job.
- A GPU environment is proven by a benchmark study whose `[solve]`
  resources ask GPUs, since its cases' jobs then run there
  ([`jobs.md`](jobs.md) § 1.3).
- Like prep, it writes every stage of each benchmark at once (§ 9.3), and
  their jobs: one for each case, and one for its geometries. Its outcome
  names the jobs ([`jobs.md`](jobs.md) § 1.2).

#### `formulation record`

`formulation record` is a verb of its own, since it writes into an
environment's prefix, where `verify` writes into the projects root
([ADR 0027](../decisions/0027-the-translation.md) decision 12).

- It reads each benchmark study's observables in that engine, computed by
  its observables part from the finished runs (§ 10.1).
- It holds each to its exact reference, within the benchmark's accuracy
  tolerance: never a rate over a mesh ladder.
- It records each row whose benchmarks all passed, in the environment each
  study solved in, in that environment's `<prefix>/.femkit/proofs.json`.
  The record cites the runs, each by its demo, its stage's ID and its run.
  So a run of a demo replaced after the proof is found where the
  replacement moved it, observed in the demo's `replaced/<moment>/`. The
  evidence a proof cites is moved aside, never deleted
  ([`projects.md`](projects.md) § 7).

It is the next step the benchmark jobs end with. It is offered once every
benchmark of the formulation has its observe stages in the engine finished
([`jobs.md`](jobs.md) § 5.5).

**Its outcome** lists, for each benchmark, each observable: the value
observed, its exact reference, the tolerance, and whether it passed. Then
it lists each row recorded, and each left unproven with the benchmark that
failed it.

- `ok()` is true, exit 0, when every benchmark passed.
- It is false, exit 1, when one did not. The rows that benchmark exercises
  are then left unproven, and every other is recorded
  ([`api.md`](api.md) § 4.3).

**It is refused**, writing nothing, for:

- a benchmark's demo not there, or its study never prepped in the engine:
  `Unstated` · `not-verified`, next
  `formulation verify FORMULATION --engine E`;
- a benchmark whose observe stages in the engine have not all finished:
  `Refused` · `benchmarks-unfinished`, naming each with its state and its
  next step;
- a benchmark whose demo differs from what was placed: a file whose
  SHA-256 is not its record's, or one added. Its proof would rest on a
  problem femkit's reference does not answer. It is refused `Refused` ·
  `benchmark-changed`, naming each file. Its next steps are
  `project demos <template>`, whose plan replaces the demo, then
  `formulation verify`.

**A proof is per machine.** It lies in the prefix of the machine whose
environment ran the benchmarks. Another machine's proofs are those its
record carries, beside its environments' fingerprints
([`jobs.md`](jobs.md)). Carrying another machine's proofs in its record is
not built yet (plan § 4, M4).

**A proof is keyed to everything it rests on:**

- the environment's install fingerprint, and its lock's hash over the
  packages its own recipe declares, never one a project adds (§ 2);
- the SHA-256 of each file of its engine's writer and parser, the reader of
  a solve's log and status, and its finalizers;
- the digest of each row it exercises (§ 6.1);
- the install fingerprint and lock hash of each environment that made the
  benchmarks' geometry and meshes: `gmsh`, and the environment of each
  mesher and converter they used;
- the engine's route, by its SHA-256;
- the observables part's file and script, by their SHA-256;
- femkit's own `toolbox` set: the packages its definition declares, and
  the versions its lock solved them to, never a package a project adds
  (§ 2);
- each output translator its observables read through, by its
  declaration's and its script's SHA-256.

Any of them changing makes the row `unproven` again. The record's schema is
`models`'. It goes with the prefix when the environment is removed.

### 6.4 An engine's own options and common numerics

An option only one engine has, such as a preconditioner or a reordering,
is yours, in the study's table named after the engine, handed to it
as written (§ 5.1). It is no line of the match, since the engine's map
holds no row for it ([`translation.md`](translation.md) § 5).

**What changes the discrete problem is a common field**, mapped to each
engine by its row: the element family and its degree, the geometry order
and curving, and the mesh. The family and the degree are the study's
numerics (§ 5.1). Where the geometry order is stated is
[`mesh.md`](mesh.md) § 1's.

Two engines given the same words must solve the same discrete problem, or
say they do not: NGSolve's H(curl) space of a degree differs by its type
from Elmer's Whitney and second-kind bases of the same degree.

**Each element family builds one function space.** The families and the
space each builds are one list, held with the formulation's schema,
`femkit/definitions/formulations.py`, as the four levels are held in one
place ([`translation.md`](translation.md) § 4). A formulation's unknown
takes its space from that list, and a study's `numerics.element.family`
its family, so no space is named twice:

- `lagrange` builds H¹: its functions are continuous across elements;
- `nedelec` builds H(curl): only their tangential part is continuous
  across elements (J.-C. Nédélec, "Mixed finite elements in ℝ³", Numer.
  Math. 35, 315–341, 1980).

**A family that builds another space** than the unknown of a formulation
the study's steps solve (§ 4.3) is an error of `project check`,
`wrong-element`, at the study's `numerics.element.family`: "a `nedelec`
element builds H(curl); `electrostatics` solves for its potential in H¹".

- Its choices are the families that build that space.
- It is held whether or not the study's component is there, as its step's
  kind is (§ 5.1).
- Like every error of `project check`, it refuses the study's prep
  (`has-findings`).

So no engine's map holds a row for such a family: a `nedelec` element has
none in electrostatics ([`translation.md`](translation.md) § 8).

### 6.5 Meshes

Every mesh is made for the engine that solves, by that engine's route: its
meshers and conversions, each a stage of its own, from the case's
geometry, or from the component's own mesh where its contract declares one
([ADR 0027](../decisions/0027-the-translation.md) decision 1). Each
engine's routes, and what each of their stages keeps, are
[`mesh.md`](mesh.md) § 3's. A route's declaration is
[`definitions.md`](definitions.md) § 4's, and what a recipe asks of the
mesh, its geometry order among it, is [`mesh.md`](mesh.md) § 1's.

An engine chosen whose route cannot make the study's mesh refuses the
prep, with its error at the study's `mesh` (§ 5.1).

femkit converts every value into the units the engine takes it in, as its
`lengths` says ([`translation.md`](translation.md) § 6.4), before its
input writer is handed it, the coordinates' scaling from the frame's unit
among them. So the engine reads its mesh and every value in one system. The
scaling is a value of the solve's writer input, and enters its record with
its unit, as each value does (§ 9.4; [`translation.md`](translation.md) § 7.1).

## 7. What prep does with each line

**Prep writes what the person wrote, and says which lines the engine
lacks** ([ADR 0033](../decisions/0033-a-finding-is-a-fact.md) decision 6;
[ADR 0034](../decisions/0034-the-translation-is-a-map.md) decisions 4 and
6). Whether a written line does what the person meant stays the person's.
So does whether to change a file, choose another engine or leave a solve
held back.

Each line's outcome is its row's, as the match gives it (§ 6.2):

```mermaid
flowchart TB
    L["a line of the case"]
    W["prep writes it, and says nothing"]
    H["the solves it concerns are held back;<br/>every other stage is written;<br/>one warning, match-open"]
    L -->|"written"| W
    L -->|"customized (not built yet)"| W
    L -->|"unsupported, no customization covering it"| H
```

- **Written, or `customized`**: prep writes it, and says nothing.
  `customized` is not built yet (plan § 4, M8).
- **`unsupported`, with no customization covering it**: no input can be
  written for it, so the solves it concerns are held back.
  - Every other stage is written all the same, and the solve stage reads
    held back (`held_back`).
  - Prep's plan and outcome carry one warning, `match-open`, for each such
    line. Its subject is the line's origin. Its message names the line, its
    row's reason and each solve it holds back.
  - Prep exits 0, with its warnings shown.
  - The warning's next steps are the held-back solve's, stated once by
    the run layer's stage table ([`jobs.md`](jobs.md) § 5.5).

#### Beside the lines' outcomes

**A note on several ranks.** A study whose `[solve.resources]` asks more
than one rank, in an engine whose input is a program, gets a note at prep,
`whole-on-each-rank`, at the study's `ranks`.

- It is one note, naming each solve it concerns; a solve held back is not
  among them.
- Each solve is written all the same.
- femkit's main loop runs whole on each process it is started on, so each
  process solves the whole problem and writes the same files
  ([`translation.md`](translation.md) § 12.2).

**Two lines are refused while the study's stages are derived**, `Refused`
· `unsupported`:

- a material's dataset that is no single value;
- a value whose unit the engine's keyword cannot take.

So they stop `study flow`, `result show` and a job's next steps too. Both
become outcomes of the rows with a row's `forms`, which is not built yet
(plan § 4, T, slice 4).

Every other text on what prep does with a line points here.

## 8. Customizations

Customizations are not built yet (plan § 4, M8).

### 8.1 Kinds

A customization is the person's own addition to a study's preparation in
one engine. It is made at a point that engine's package declares, and
stated under that engine's name. From lightest to heaviest:

| kind | does | e.g. for Elmer | e.g. for NGSolve |
|---|---|---|---|
| `overlay` | sets or adds an engine option in a named place, merged by name | a keyword in a SIF section, merged by section and keyword | an entry in a section of the case's tables, merged by section and key |
| `hook` | the person's code, called by the input inside the job | a user solver module, compiled into the job with the environment's own compiler wrapper | a Python module of the person's whose functions femkit's main loop calls before or after a step ([`translation.md`](translation.md) § 12.2) |
| `replace` | the person supplies one generated artifact | their own mesh, or one SIF section | their own mesh, or a physics module of their own, answering the same `parts` call as femkit's ([`translation.md`](translation.md) § 12.3) |
| `step` | a program run in the job before or after the solve | a conversion, an extra post-processing | the same |
| `custom-input` | the person supplies the whole input | their own SIF and mesh | their own tables and mesh |

An overlay in Elmer is merged into the SIF, which femkit holds as a
structure, never as text to patch.

What a `hook` or `step` adds to what the solve writes is a file the engine
does not write by itself. It lies in the solve's run, with everything else
the engine writes. The solve's outcomes then name it `customized`
(§ 10.1).

### 8.2 Declaration

Each customization is declared under its engine's name in the study's
`[solve]`, as `[solve.<engine>]`, with an ID. It is a file or a folder of
pieces under `custom/`, written by the person.

- How an uploaded file ([`web.md`](web.md) § 5) becomes one is not decided
  yet (plan § 4, M8).
- femkit never writes the person's file to make one
  ([ADR 0015](../decisions/0015-the-persons-files.md)).

A declaration holds:

| field | holds |
|---|---|
| `point` | the extension point the engine package declares |
| `files` | its file or folder under `custom/`, each file's SHA-256 recorded in the solve's `stage.json` (§ 9.4) |
| `versions` | the engine versions it was written against |
| `interface` | the input writer's interface version it was written against: the section names an overlay sets, the call a hook receives |
| `covers` | the lines it resolves, by address |
| `physics` | `true` when it changes physics the project states, with a sentence saying how; `false` otherwise |
| `description` | what it does, in a sentence |

- A customization that sets a value the input writer took from the project
  is shown as "overrides model value …". It is accepted only with
  `physics = true`.
- Each of these is refused, naming it:
  - a missing file;
  - a hash that differs from the one its solve's `stage.json` records;
  - an extension point not declared;
  - an engine version outside `versions`;
  - an `interface` the input writer does not offer;
  - a customization that covers no line.

  So a customization written for an older input writer is stale, never
  silently misapplied.
- File names under `custom/` are relative. Each part is letters, digits,
  `.`, `_` or `-`, and starts with neither `.` nor `-`. No part is `..`,
  and no link lies along the path.

### 8.3 How customizations combine

- One customization is one ID. A folder holds its pieces: an Elmer hook's
  module and the overlay lines that call it are one customization.
- Several at one point apply in the study's order, which the job's review
  shows. The same keyword set by two overlays is refused, naming both.
- Customizations name regions by the project's group names, as the input
  does. The engine resolves each name to its own numbers when it runs
  ([`translation.md`](translation.md) § 14.6), so a mesh that renumbers
  bodies breaks nothing.
- A hook receives the case document and, in its run, the engine's mesh
  report, the one home of each group's regions as its engine names them
  (§ 9.2).
- `step` customizations become the solve's request's steps before and
  after the solve, which its run script runs ([`jobs.md`](jobs.md) § 4).

### 8.4 Code a person supplies

A `hook`, `step` or `custom-input` runs only inside a job the person
reviewed, in the environment, through the same run script as femkit's own
steps ([`jobs.md`](jobs.md) § 4).

- It is never imported, compiled or run by an upload, a check, a match or
  a preparation.
- An NGSolve hook's functions are found by parsing it, not by importing
  it.

There are four exceptions:

1. A component's geometry script. It runs only as the first stage of a
   case's sequence, in its geometry stage's run, in its environment
   ([`workflow.md`](workflow.md) § 2.1; [`jobs.md`](jobs.md)). Its contract
   is checked before and after ([`geometry.md`](geometry.md) § 3;
   [ADR 0013](../decisions/0013-geometry-scripts.md)).
2. The project's `definitions.py`. Its functions run in `project check`
   and in `study prep`, in one process of their own, in `model_prep`, with
   a time limit. They are never imported into femkit. The file is read
   first, without running it, for what it imports and uses (§§ 3.1, 3.4;
   [ADR 0021](../decisions/0021-definitions.md),
   [ADR 0022](../decisions/0022-one-prep-step.md)).
3. An observables part's `observe.py`. femkit runs its functions only in
   its observe stage, after a case's solve, in that stage's run, in its
   environment, in one process of their own, with a time limit. Its hash
   is recorded. It is read for its functions without running it
   (§§ 5.2, 10.1;
   [ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)).
4. An output translator's `translate.py`. It runs as `observe.py` is run,
   in its translate stage, where `observe.py` runs. It is read for its
   function without running it ([`workflow.md`](workflow.md) § 2.4).

### 8.5 Developing post-processing

A case's post-processing is an observables part's script.

- A changed observable runs its observe stage again, on the solve's kept
  run, which it never rewrites. It never runs the solve again (§ 10.1).
- A post-processing `step` or `hook` of the solve itself is developed by a
  job of its own, whose inputs are an earlier run's outputs. So it runs
  reviewed, and never rewrites the earlier run. That job is not built yet
  (plan § 4, M8).

## 9. Preparation

### 9.1 The engine boundary: each engine's parser

Each engine's parser, its one API, the run-status record and what each
engine was measured to do are [`translation.md`](translation.md) §§ 13
and 14's. The writer input, the form the parser's `write` returns, and how
femkit renders and checks it are its § 7's. femkit's one program package
is its § 12's, and femkit's library for NGSolve its § 14.3's.

### 9.2 Geometry and the engine's mesh

A case's geometry is the first stage of its sequence
([`workflow.md`](workflow.md) §§ 2–5). It is a stage of its own, made once
per content and taken from by each case of the study that needs the same
one. It is the study's own and holds nothing of an engine. So every engine
that solves the study reads the same one, and two studies never share one
([`workflow.md`](workflow.md) § 4;
[ADR 0020](../decisions/0020-each-engine-its-own-stages.md), as
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 1 amends it).

The mesh is the engine's. Its route realises the study's recipe by that
engine's standard steps, and [`mesh.md`](mesh.md) § 3 lists each engine's
routes ([ADR 0027](../decisions/0027-the-translation.md) decision 1). The
stage that makes the engine's mesh writes the report of each group's
regions. The report, its check and its readers are [`mesh.md`](mesh.md)
§ 3.1's. The solve's run takes the engine's mesh and its report when it
opens, linked ([`jobs.md`](jobs.md) § 4.1).

### 9.3 prepare and finalize

`study prep --engine E` writes each case's solve stage in the engine `E`,
with every other stage of the study, as a stage kind of its stages step
([ADR 0022](../decisions/0022-one-prep-step.md);
[`workflow.md`](workflow.md) § 7). A line of its case that is
`unsupported` holds the solve back (§ 7).

**The input writer runs in femkit's own process**, at prep, as a declared
pure computation of the plan ([`api.md`](api.md) § 3).

- The stages step runs the match and the input writer for each solve it
  would write. That is the only place that writer runs.
- femkit renders the input from the input writer's form, and checks it,
  in the plan, before anything is written
  ([`translation.md`](translation.md) §§ 7.6, 7.7).
- So the plan holds every file's text. The preview shows the input, every
  note and every held-back solve before anything is written (§ 9.6).
- Apply writes exactly the text the check read, its SHA-256 in the plan
  ([`workflow.md`](workflow.md) § 7). It writes each file at the top of the
  solve's folder, by the name the form gives it.
- It also writes the solve's record, `stage.json` (§ 9.4), and its
  request, `job.toml`.

**Nothing in the input waits on another stage's run**, since the input
names its groups. So prep writes every solve with the other stages,
whether or not any meshing stage has run
([ADR 0027](../decisions/0027-the-translation.md) decision 5).

**The request**, `job.toml`, carries all the stage's run needs, and nothing
it must read elsewhere. It is the run layer's: what it holds is
[`jobs.md`](jobs.md) § 2's, and where the solve runs is its § 1.3's. None
of it enters the record (§ 9.4).

**Finalizers** are not built yet (plan § 4, M8). The engine package's
finalizers apply the customizations, and they are checked the same way.
They merge overlays by name, swap replaced artifacts, and place hooks where
the rendered input calls them.

### 9.4 What a solve was prepared for — `stage.json`

A solve stage's record, `stage.json`, holds what it is made from
([`workflow.md`](workflow.md) § 4), each held there once:

- its kind, and the IDs of the stages it takes from: its mesh's, and the
  geometry's whose groups its groups check reads;
- its writer input: every value of it, at every set of its loop, each with
  its unit, its line's origin and the row of the engine's map it is
  written by ([`translation.md`](translation.md) § 5). Of each row, it
  holds its level or its choice, its section, its keyword or its word, its
  sign, its unit and its hook, and the reason of a row the engine lacks,
  which only a held-back solve holds. The units and the syntax the engine
  takes reach it there;
- its engine, by its name.

Its `on_groups`, written from the writer input, is derived, as its
`parameters` is. The record never holds the sentences femkit writes beside
the values ([`translation.md`](translation.md) § 7.1).

**It holds nothing of how the solve runs**: no environment, no machine, no
process count, no threads and no GPUs. Where and how the solve runs is the
run layer's, its request's and its `prepared.json`'s
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 1; [`jobs.md`](jobs.md)). So how fast it ran says nothing about
whether it may be continued.

**It holds no install fingerprint and none of femkit's code**, since a
stage is never made from what is not its own
([`workflow.md`](workflow.md) § 4).

**What it was prepared with** is its folder's one record of preparation,
`prepared.json`, beside its request, and never its record
([`jobs.md`](jobs.md) §§ 2, 3;
[ADR 0027](../decisions/0027-the-translation.md) decision 10).

- It holds each file of the input as femkit rendered it, with its SHA-256.
  A file changed since prep refuses the run, `prepared-changed`
  ([`jobs.md`](jobs.md) § 4.1).
- Which install of its environment a run entered is the run's own start
  record, never the stage's ([`jobs.md`](jobs.md) § 5.1).

**No copy of these is in the record:**

- each value's origin, and the parameters as asked, which are in the input
  itself ([`translation.md`](translation.md) § 7.6);
- what the engine used, which is in its run's `check.log`;
- each group's regions, which are in the engine's mesh report alone.

`case show` shows the record and the preparation in words
([`workflow.md`](workflow.md) § 7), so the person never reads them as JSON.

### 9.5 A solve's state

A case's solve is a stage, so its state is the run layer's stage table's
([`jobs.md`](jobs.md) § 5.5).

### 9.6 Review

Prep's plan shows, for each solve stage, all that is known before it
writes:

- the match report, which is not built yet (plan § 4, T, slice 5);
- every customization, with its hash, which is not built yet
  (plan § 4, M8);
- the input as femkit rendered it, with each value's origin above it, and
  its parameters block;
- its command, which is not built yet (plan § 4, T, slice 5).

The check of its input holds before the plan shows it: a failed check
stops prep ([`translation.md`](translation.md) § 7.7).

It shows every job's fit too. For a sweep, it shows one case's input whole
and, for each other case, what differs from it
([ADR 0027](../decisions/0027-the-translation.md) decision 16). Its
preview is the review a person consents to before anything runs. Launch
sends what prep wrote ([ADR 0022](../decisions/0022-one-prep-step.md);
[`jobs.md`](jobs.md)).

### 9.7 Locks

Each lock's subject is computed from the path in the request
([`core.md`](core.md) § 5).

- Every operation that writes in a project holds the project's lock:
  `study prep`, and an analysis, which is not built yet (plan § 4, M9).
- `study prep` also holds each stage folder's lock as it prepares it.
- A stage folder in a project is written by the jobs domain alone, under
  the folder's own lock.
- A run's records are written by their one writer each
  ([`jobs.md`](jobs.md)).
- `formulation verify` holds the locks of the demos it preps or places.
  `formulation record` holds the lock of each environment whose proofs it
  records (`env-<name>`), since it writes into the prefix. Neither is
  built yet (plan § 4, T, slice 5).

A write to the global library is [`materials.md`](materials.md) § 4's.

## 10. Results and analyses

### 10.1 A case's results: the observe stage

**Each observables part is evaluated per case and per engine's solve of
it, after the case is solved, in a stage of its own, `observe`**
([`workflow.md`](workflow.md) § 2.1;
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 4). There is one for each solve of each case of each study the
part reads, keyed by the engine as its solve is. So each engine's results
are kept apart, and switching engines reuses what each engine already
made. A solve depends on nothing observed (§ 5.2).

What an observe stage takes and gives:

```mermaid
flowchart LR
    S["the solve run its forms were read from:<br/>the files its form says it writes,<br/>each by its SHA-256"]
    M["the engine's mesh report<br/>that solve run read"]
    F["the standard forms its part takes:<br/>the read's form/nodes,<br/>or a translator's form"]
    D["its documents, written by prep:<br/>observe.json, attributes.json,<br/>values.json, what defs holds"]
    P["femkit's observe program<br/>runs observe.py:<br/>each function at each set,<br/>handed case"]
    V["observables.nc:<br/>each observable over the loop's<br/>dimensions, then its own"]
    R["returned: each refusal,<br/>read by the check of<br/>declared outputs"]
    S --> P
    M -->|"each group's regions,<br/>added under defs"| P
    F --> P
    D --> P
    P --> V
    P --> R
```

#### When it runs

- `study prep STUDY --engine E` writes the observe stages with every
  other stage. Each is in its case's job, after the solve and the read it
  takes from, so a case's job runs on to its observables
  ([ADR 0027](../decisions/0027-the-translation.md) decision 5;
  [ADR 0032](../decisions/0032-one-job-per-case.md)).
- An observe stage that a later prep adds, for an observable added, runs
  when its job is launched again. The job's finished stages are kept, and
  the rest runs ([`jobs.md`](jobs.md) § 5.3).
- **Run by hand** means running the observe stage's run script again,
  `bash run.sh` in its folder, as any stage's runs again
  ([`jobs.md`](jobs.md) § 4). It is a new run of the same functions, on
  what its run takes when it opens (*What it takes and gives*, below), or
  on the run `--from` names ([`jobs.md`](jobs.md) § 4.1). It is never a
  second way of running the person's functions
  ([ADR 0027](../decisions/0027-the-translation.md) decision 19).

#### What it takes and gives

- **Its inputs** are taken when its run opens, each by its SHA-256, never
  a folder whole ([`workflow.md`](workflow.md) §§ 2.1, 2.2;
  [ADR 0027](../decisions/0027-the-translation.md) decision 9):
  - its standard forms, each from the newest finished run of the stage
    that gives it;
  - the files of the very solve run those forms were read from;
  - the engine's mesh report that solve run read.

  A part that takes no form reads its solve's newest finished run. Its
  run records which run it took each from.
- **Its values document** holds what its script reads under `defs`, at
  each set of the case's loop. Its run adds each group's regions in the
  engine's mesh, from the report ([`translation.md`](translation.md)
  § 9).
- **Its program** is femkit's observe program.
  - It runs the part's `observe.py` in its environment, in one process
    with its time limit, and records the script's hash.
  - It calls each observable's function once for each set of the case's
    loop, `defs` bound to that set's values and `case` holding the
    solve's files at that set.
  - What a function is handed, and the check of what it returns, are
    § 5.2's.
- **Its outputs** are each observable's typed value over the loop's
  dimensions:
  - Each loop axis is one dimension, named as a case's label names it
    (§ 5.3). Its values in SI are the coordinate, and the unit its axis is
    written in is the coordinate's declared unit (§ 3.3).
  - A group stepping together is one dimension, named by the group. Each
    of its axes is a coordinate on it, in the order `[together]` lists
    them ([ADR 0032](../decisions/0032-one-job-per-case.md) decision 4).
  - The loop's dimensions come first, in the order the study crosses
    them, then the observable's own.
  - They are kept in its run as the case's results, `observables.nc`, by
    the one store (§ 3.3).
- **Beside them** stands what the solve's run records: whether it
  finished and whether it converged
  ([`translation.md`](translation.md) § 13.4), and the mesh it read. Its
  truncation is not built yet (plan § 4, M9).

#### Its record

- Its record is [`workflow.md`](workflow.md) § 4's. It holds no run of
  its solve.
- Adding or changing an observable makes the observe stage anew, and
  never the solve.
- A solve run again leaves the observe stage as it is. The stage's next
  run takes the new solve run once the stages that give its forms have
  run again from it, or at once where its part takes no form.

#### What is the engine's, and what is the person's

- **The solve's files are the engine's.** What a solve writes in its
  run, and in what form, is its engine's, which its definition declares
  (§ 6.1). A standard form of it is its parser's read's, `form/nodes`, or
  an output translator's, each a party with its own contract
  ([`workflow.md`](workflow.md) § 2.4).
- **What a script reads, and how, is the person's.** femkit hands the
  locations and checks the values the script returns. It converts
  nothing itself, and reads no field's values
  ([`translation.md`](translation.md) § 13.8).
- What only the solver computes, such as Elmer's region-wise absorbed
  power, reaches an observable as its solve writes it. It is not built
  yet (plan § 4, M9).
- **Raw output stays.** The solve's run keeps everything its engine
  wrote. An observe stage's script reads it, and never rewrites it. A
  reader never substitutes zero or an empty array for missing output.
- **Fields for viewing** are the engine's own output, written in a
  ParaView-readable form where its input writer asks for one. They are
  declared as its definition declares what its solve writes (§ 6.1).
  femkit checks that they are there, and reads none of them
  ([`translation.md`](translation.md) § 13.8;
  [ADR 0002](../decisions/0002-paraview-visualization-boundary.md), as
  [ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
  decision 8 amends it).

#### Its outcomes, and whether its solve converged

- A solve's lines' outcomes are in its record
  ([`translation.md`](translation.md) § 5). `case show` and a stage's
  card say them beside the solve: each line its engine lacks,
  `unsupported`, by its origin.
- Each line a customization covers, `customized`, and each input the
  person wrote, `custom-input` (§ 8.1), are not built yet (plan § 4, M8).
- Whether a solve converged is said wherever a value of it is shown
  ([`translation.md`](translation.md) § 13.8).

#### What a run says, and what femkit proves

- Process success and the solver's own convergence are a run's: the
  engine's word, read from its log.
- Accuracy against an exact answer is femkit's proof of a row, on its
  formulation's easy benchmarks (§§ 4.3, 6.3).
- Mesh convergence and physical validity are the person's judgement, on
  studies they write. A convergence study is a study with mesh sizes on
  an axis, computed in the person's own script. It is never femkit's to
  fit or manage ([`../design.md`](../design.md);
  [ADR 0027](../decisions/0027-the-translation.md) decision 17).

#### Comparisons

A comparison, in an analysis (§ 10.2) or in `result compare` for one look
(§ 11.1), compares one observable of one part across cases, studies or
the engines that solved them.

- It never compares fields by raw node indices.
- It shows each side's truncation and mesh beside the difference.
- It refuses a pair that does not solve the same stated problem, such as
  two conventions or two excitation normalizations, and names the
  difference. That refusal, `not-comparable`, is not built yet (plan § 4,
  M9).
- A benchmark is compared against its reference solution as its proof
  (§ 6.3).

**Two engines' solves of one study** are paired case by case, each case
with itself, by its ID: the same case, its geometry and mesh the study's,
solved by each engine
([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 3). An observe stage that has not finished in one engine, as
where that engine has not solved its case, is named with its state, and
never compared (§ 11.1). The others remain comparable.

### 10.2 Analyses

Analyses are not built yet (plan § 4, M9).

An analysis, `analyses/<analysis>.toml`, names the studies whose
observables it reads. It declares what to make of their results:

- a comparison across studies;
- a curve across a study's cases;
- an export.

A spectrum is an observable over its case's loop (§ 10.1). What an
analysis makes is never a convergence rate, which is the engine's work and
the person's study ([ADR 0027](../decisions/0027-the-translation.md)
decision 17).

**Comparing engines is an analysis**
([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 3). The cross-engine check names one study and two engines.

- It compares the two engines' solves of the study's same cases, on the
  observables of a part that reads it, each case paired with itself, by
  the pairing `result compare` uses (§§ 10.1, 11.1).
- Each engine solves the study's cases on its own route's mesh of the one
  geometry (§ 6.5), and each engine's accuracy is proven on its own
  benchmarks.
- The check compares them as they are. Whether a difference is the
  meshes' is a study the person writes.

**`analysis run ANALYSIS`** reads the cases' results and writes
`results/<analysis>/`. It changes no run. An analysis whose results
changed since is out of date.

## 11. Surfaces

### 11.1 Commands

Every command reaches the project through its one door, and names its
parts and values by address ([`projects.md`](projects.md) §§ 5, 6). No
command changes a file the person wrote but `project save`, of the page
alone, which writes what they typed ([`projects.md`](projects.md) § 7).
The person writes every part as text. These commands read it, check it,
start it from a template, or write femkit's own outputs.

**Each command is declared in the lowest package that can do it**
([`framework.md`](framework.md) § 1.1, rule 3). A command on a whole
project is named `project …`, whichever package declares it.

- `projects` declares the commands that need nothing above the door:
  `project new`, `project list`, `project demos`, `project rename`,
  `project remove`, `project restore`, `project archive` and
  `project upload`. What each does, what it changes and what refuses it
  are [`projects.md`](projects.md) § 7's.
- `project graph` reads every part's rules, which live above the door,
  and the door cannot import them. So `models` declares it, and
  `project check` too, which runs the very check it runs. The verb of
  `project check` stands beside its request in `projects`.
- `materials` declares `material import`
  ([`materials.md`](materials.md) § 7).
- `jobs` declares `study prep`, `study flow` and `case show`, and
  `workflow` declares `case list`. What each does, what it changes and the
  options it takes, `--machine` among them, are
  [`workflow.md`](workflow.md) § 7's. The rules `case list` applies are
  this contract's (§ 5.3).
- `models` and `results` declare the commands below.

| command | does | changes | declared in |
|---|---|---|---|
| `project check` | It checks the project's structure, and shows the engines that can solve each study (below) | Nothing | `models` |
| `project graph [--study S] [--mermaid]` | It shows the project as a graph (§ 11.2), with the issues `project check` finds | Nothing | `models` |
| `project defs [--study S]` | It lists the names a script reads under `defs` ([`translation.md`](translation.md) § 10) | Nothing | `models` |
| `project stubs` | It writes the modules a script imports, and their stubs ([`translation.md`](translation.md) §§ 9, 10) | `.femkit/python/`, femkit's, never the project's data | `models` |
| `study list` | It lists a project's studies, and what each is ready for (below) | Nothing | `models` |
| `case match CASE [--study S] --engine E`, `study match STUDY --engine E` | Each gives the match report in that engine (§ 6.2), not built yet (plan § 4, T, slice 5) | Nothing | `models` |
| `formulation verify FORMULATION --engine E` | It preps a benchmark set's studies in that engine, each in its template's demo (§ 6.3), not built yet (plan § 4, T, slice 5) | The benchmarks' stages in their demos | `results` |
| `formulation record FORMULATION --engine E` | It records the proofs of a benchmark set's finished runs (§ 6.3), not built yet (plan § 4, T, slice 5) | The proof record in the engine's environment | `results` |
| `analysis run ANALYSIS` | It runs an analysis (§ 10.2), not built yet (plan § 4, M9) | `results/` | `results` |
| `result show STUDY --engine E [CASE] [--machine NAME]` | It shows a study's observables in one engine, for one case or every case (below) | No file, but a job's word ([`jobs.md`](jobs.md) § 5.1) | `results` |
| `result compare STUDY --engine A --engine B [CASE] [--machine NAME]` | It compares one study's two engines' solves, case by case, for one case or every case (below) | No file, but a job's word ([`jobs.md`](jobs.md) § 5.1) | `results` |

`--study` is asked of `case match` only where `CASE` names cases of
several studies, as for `case show`.

#### `project check` and `project graph`

- `project check` checks every rule of § 3 and the formulation's, and
  each study's pairing. Each finding comes with its file, its key and
  what would be right ([`core.md`](core.md) § 10).
- It checks the structure alone, and assigns no engine
  ([`workflow.md`](workflow.md) § 1).
- As a fact beside the findings, it shows the engines that can solve each
  study, by the one rule `solvers`: those whose route realises its mesh
  (§§ 5.1, 6.5). So the one engine-free check shows which engines the
  structure is ready for
  ([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
  decision 1).
- `project graph` gives the very check `project check` runs, its
  definitions computed, as a graph (§ 11.2). With a study, each group is
  wired through the study's pairing ([`web.md`](web.md) § 7.6). It is the
  structure, engine-neutral: no engine, stage or line's outcome is on it
  ([`workflow.md`](workflow.md) § 1).
- The check frame every part kind's check is handed, and the run over a
  project's parts, are [`projects.md`](projects.md) § 6's. The rules each
  part kind's check applies are its owner's: this contract's for the
  project file, physics, studies and observables parts.
- **Two tiers of validity.** A part that does not load, such as one with
  a wrong type or a reference to a part or group that does not exist, is
  a finding on it, and every other part is still read
  ([`projects.md`](projects.md) § 6). An incomplete project is allowed
  while it is being written, and shown as findings. `study prep` refuses
  it.

#### `study list`, `project defs` and `project stubs`

- `study list` gives a project's studies. For each, it says whether
  `study prep` can make its cases now and, if not, why.
  - A study that uses a broken part reads *needs attention*, with one line
    naming the part, and offers no prep (§ 5.1).
  - It gives the engines that can solve each study, by the rule
    `project check` shows them by.
  - These are the page's study and engine choosers
    ([`web.md`](web.md) § 8.6).
- `project defs` and `project stubs` are [`translation.md`](translation.md)
  § 10's: the one list of the names a script reads under `defs`, and the
  modules and stubs a script imports. Both are built on the one tree of
  the names, `models/defs.py`. Without a study, `project defs` gives an
  `info` finding, `study-unchosen`, that a study adds the rest.

#### `--engine`, one request field

`--engine` is one request field, `models.requests.engine`, as a machine is
one request field of the jobs domain's, `jobs.requests.machine`
([`jobs.md`](jobs.md) § 1;
[ADR 0027](../decisions/0027-the-translation.md) decision 14).

- Its help, its choices (the catalogue's engines) and its refusal of a
  name no engine's definition declares, `no-such-engine`, are written
  once.
- Every command that names who solves takes it: `study prep`,
  `study flow`, `result show` and `result compare`; and `case match`,
  `study match`, `formulation verify` and `formulation record`, which are
  not built yet (plan § 4, T, slice 5).
- A stage keyed by its engine carries it in every action it offers, so
  its next steps never ask it again (`Binding.values`,
  [`core.md`](core.md) § 7).

Each command's request declares, with that one field, what its absence
means. This is the one rule for a missing `--engine`:

- It is **required** for `study prep` and `study flow`, since every stage
  instance is an engine's translation's ([`workflow.md`](workflow.md)
  § 1). It is required for `case match`, `study match`,
  `formulation verify`, `formulation record` and `result show` too.
- `result compare` takes **two**, each required and different: a list of
  the field, of length two. The same engine twice is refused,
  `UsageError` · `same-engine`.
- A missing one is refused one way, in every command, `UsageError` ·
  `engine-unchosen`. The field declares that refusal once, and no command
  writes it again.
  - Its next steps are each way of completing the field from the engines
    that can solve the study, by name, in the order the engines'
    definitions list them. For a command that takes one engine, that is
    each of them. For `result compare`, it is each pair of different
    engines.
  - Each engine already named that can solve the study is kept in the
    place it was named, the first time it was named. Each other place is
    filled from the engines that can solve the study and are not named,
    in the order their definitions list them.
  - So a lone `--engine ngsolve` is offered back as
    `--engine ngsolve --engine elmer`. With none named, each pair comes in
    the definitions' order.
  - Where fewer than two engines can solve the study, `result compare`'s
    refusal has no next step. Its sentence names those that can, or none.
- `no-such-engine` and `same-engine` offer the same next steps.
  `--engine elmr --engine ngsolve` is offered back as
  `--engine elmer --engine ngsolve`, and `--engine elmer --engine elmer`
  as `--engine elmer --engine ngsolve`.

#### `result show`

`result show` shows a study's observables in one engine: one case's, or
every case's ([ADR 0027](../decisions/0027-the-translation.md) decision
13). It reads the study's run folder for the machine `--machine` names,
chosen as `study prep` chooses it ([`workflow.md`](workflow.md) § 7;
[`jobs.md`](jobs.md) § 3, step 2).

**Its outcome is data.** Every value, every coordinate and every unit it
holds is a number or a name, never a text written for a person.

- Only its report writes them, each number by the one way, a complex one
  `1.5 - 0.25i V` ([`core.md`](core.md) § 12, `number_text`;
  [`api.md`](api.md) § 2.3).
- It reads `observables.nc` by the one reader and its typed model
  ([`core.md`](core.md) § 4; § 3.3).
- It reads each number by the one rule of a number the store holds,
  `stored`, and converts it by the one conversion between two units,
  `between` ([`core.md`](core.md) §§ 11, 12).

**Its case.** `CASE` names one case, by its ID or a unique start of it. A
start naming no case of the study is refused, `UsageError` ·
`no-such-case`. One selection chooses the case, and refuses it, for
`result show` and `result compare` alike, and the argument is declared
once for both.

**For one case**, it holds a row for each observable of each part reading
the study, in the reading order. Each row holds:

- the case's point: each axis's value, a number with the unit its axis is
  written in, or a name;
- the observable's name;
- its value, a number, and the unit it is in, the one § 3.6 shows an
  observable's value in. A complex value is its real and imaginary parts,
  `[real, imaginary]`, as a definition writes one (§ 3.1);
- for an array, in place of a value, the dimensions it lies over, in
  their order;
- whether its solve converged, a column of its own
  ([`translation.md`](translation.md) § 13.8).

An array over the case's own dimensions is held whole, as a table of its
own under the rows, never a sample of it:

- Its heading names the observable, the case and the dimensions it lies
  over, as its row names them.
- It has a column for each coordinate along each dimension, in the
  dimensions' order, by the store's one rule (§ 3.3). That is a
  dimension's own coordinate, or, for a group of axes stepping together,
  each of its axes, in the order `[together]` lists them. So each row
  says the values that gave it.
- Each column is named by its coordinate, its help one of the operation's
  own lines ([`web.md`](web.md) § 7.5).
- It has one column for the value.

Each point is held as data: each coordinate a number in the unit it was
declared in (§ 3.6), or a name as itself, and the value a number in its
row's unit, each column's unit beside it.

**For every case**, it holds a row for each case of the study the engine
has solved: its point, as data, and each observable as a column named by
it ([`web.md`](web.md) § 7.5). Each cell holds the observable's value in
its unit, or, for an array, the dimensions it lies over. A case with an
array has a next step that shows it alone, whole.

**An observe stage that gave no values** is never shown empty, in
`result show` and `result compare` alike, for one case or every case. Such
a stage has not finished, as when the engine has not solved its case; or
it finished, and its observables do not read. It has a row of its own,
never one row for its case alone:

- the row names the case, its point and the stage's observables part;
- it holds that stage's state, or, where its observables do not read, the
  finding that says why, `unreadable` (§ 13.6).

So a case whose two parts gave no values reads two rows, each naming its
part.

#### `result compare`

`result compare` compares one study's two engines' solves, case by case:
one case's, or every case's
([ADR 0027](../decisions/0027-the-translation.md) decision 13). It reads
the run folder `result show` reads. Its request is:

- a study, its first argument;
- two engines, `--engine A --engine B`;
- as `result show`'s, one case, `CASE`, or every case without it, and
  the machine, `--machine NAME`.

How it pairs a study's cases across two engines:

```mermaid
flowchart TB
    C["the study's cases,<br/>made once for both engines"]
    A["engine A's observe stages:<br/>each case's observables,<br/>by result show's one reader"]
    B["engine B's observe stages:<br/>the same"]
    P["paired by the case's ID<br/>and the observables part,<br/>in A's order"]
    N["a stage that gave no values:<br/>a row of its own, with its state<br/>or unreadable; its part<br/>not compared for that case"]
    X["the one comparison:<br/>A, B and A − B exact,<br/>as the store holds them"]
    U["A, B and A − B converted<br/>into the shown unit once"]
    C --> A
    C --> B
    A --> P
    B --> P
    P -->|"one side gave no values"| N
    P -->|"both gave values"| X
    X --> U
```

- It reads each case's observables in each engine by `result show`'s one
  reader, shared, never copied (`results/readings.py`).
- It pairs the two solves of each case the study makes, by the case's ID:
  one study, one case, two engines' solves, never two studies.
- Its outcome goes case by case, in the study's order. For each case, it
  goes through each number-valued observable of each part reading the
  study, in the reading order.

For each observable, it holds:

- the observable's name;
- A's value and B's, each a number in the unit § 3.6 shows it in, held as
  `result show` holds a value. A is the engine named first;
- their difference, A − B, in that unit, a count's a whole number;
- its relative size, |A − B| / max(|A|, |B|), a complex value's by its
  modulus. Where A and B are both 0, the relative size is 0: they agree
  exactly.

**A − B is exact.** It is computed from the two numbers the store holds,
each read by `sentence.stored`, in the unit both are stored in. It is then
converted into the shown unit once, by `Units.between`
([`core.md`](core.md) § 11). It is never computed from two values rounded
first.

**Each side's solve.** For each side, it holds whether its solve
converged, its truncation and its mesh.

- No study states a truncation, so a side's truncation is none, and none
  is said as nothing. A study's truncation is not built yet (plan § 4,
  M9).
- Its mesh is, for each group the part's script reads, that group's
  elements as the engine's mesh report holds them, never the values
  document. The one static reader finds the groups a script reads
  ([`translation.md`](translation.md) § 9).
- The report is the one its observe run took, as the run's record of what
  it took names it. Where that record does not read or names no report,
  or the report is not there or does not read, that side's mesh is none.
  Its row then holds the finding that says why, `unreadable` (§ 13.6),
  never an empty mesh.
- The two engines' meshes differ, each its route's, unless both read a
  component's own mesh ([`geometry.md`](geometry.md) § 3).

**An array** is compared value by value where both sides hold the same
coordinates. Its largest difference is the largest in size, |A − B|, held
with its sign and the point it lies at, its coordinates.

- For one case, every compared array is kept whole, as `result show`
  keeps an array whole for one case: a row for each point, its
  coordinates as `result show` holds them, then A, B and A − B.
- For every case, each array is one row holding its largest difference
  and its point, and no other point. Each case holding an array compared
  has a next step that compares that case alone, naming both engines and
  the machine, as `result show`'s next step shows one case alone.
- An array whose coordinates differ is named, never interpolated, since
  resampling is a party's work, not femkit's.

**An observe stage that gave no values in one engine** is named as
`result show` names it (above), with that engine. Its part's observables
are not compared for that case, and every other part's are.

**It judges nothing**: no tolerance, no verdict. What agreement means is
an analysis's (§ 10.2). The cross-engine check, which is not built yet
(plan § 4, M9), uses this pairing. Its outcome is data, as
`result show`'s is, and only its report writes it, each number by the one
way, `number_text` ([`core.md`](core.md) § 12).

#### The comparison, one function

**The comparison itself is one function, `femkit/programs/compare.py`**,
in the programs layer's first level beside the store
([`framework.md`](framework.md) § 1.1). So `result compare`, a script of
the person's and an analysis, which is not built yet (plan § 4, M9), call
the same one by one name
([`translation.md`](translation.md) § 9 says which scripts may).

- It takes two files' contents as the store's reader gives them, plain
  data (§ 3.3). It needs nothing of femkit's but the store's rule of
  coordinates, so it imports no model and no unit table.
- For each value both hold in one unit, it gives A, B, A − B exact, a
  fraction or a `Complex` read by `sentence.stored`, and the relative
  size.
- An array it compares point by point where both hold the same
  coordinates, as stored. It keeps the array's largest difference with its
  sign and its point.
- It names every mismatch: a value one side lacks, two units, two sets of
  dimensions or two sets of coordinates.

`result compare` hands it both sides' contents, then converts A, B and
A − B into the shown unit once each.

### 11.2 The project as a graph

A project is a graph by construction: every reference in it is by name.
femkit derives the graph from the parts, read through the door, and the
schemas. It is never stored, and no surface draws it from a list of its
own.

- **Overview.** There is one node per part, in the reading order: by its
  kind's section, then the chain's order ([`projects.md`](projects.md)
  § 4). Each of the person's grouping folders is a tag on its parts'
  cards, never a frame. Each part shows its block word
  ([`web.md`](web.md) § 7.6). `project graph`'s table and its Mermaid text
  list the nodes in the same order. The nodes are:
  - the definitions, each with its value in its unit where one is at hand;
  - each component, its promised groups as typed ports;
  - the physics and mesh recipes;
  - each study, as written, with its validation card beside it where it
    has one, a card of its own ([`validation.md`](validation.md) § 6;
    [`web.md`](web.md) § 7.6). The validation card is not built yet
    (plan § 4, H);
  - each translator of the project's, after the studies and before the
    observables parts that read what it gives ([`projects.md`](projects.md)
    § 4);
  - each observables part, after the studies it reads;
  - each analysis, not built yet (plan § 4, M9).

  The graph carries no mark of the translation. No engine is on a study,
  nor anything of its cases prepared or done. A component carries no mark
  of whether its geometry is built. Each of these is a fact of its stages'
  runs, which the workflow view shows (`study flow`;
  [`workflow.md`](workflow.md) § 1). The engines that can solve a study
  are a fact that `project check` and `study list` show (§ 11.1). They are
  never a node, wire or tag of the flowchart.

  Wires are the references between parts, each from what is named to what
  names it. So the wire between a study and an observables part that reads
  it runs from the study to the part, by the data itself. The wire of a
  form a translator of the project's gives runs from that translator to
  the node holding the key that takes it. A global library's material that
  the project names is a node too, `material:GLOBAL/<name>`, grouped as
  the library's. An assignment's wire reaches the material its name finds
  ([`materials.md`](materials.md) § 4).
- **Detail.**
  - Inside a component: the groups its contract promises, and the
    materials assigned to them.
  - Inside a physics: its groups, and the conditions and sources on them.
  - Inside a study: its axes, each wired to what it varies (the
    definition, the recipe's value), and its groups that step together.
  - Inside an observables part: each observable, the standard forms it
    takes, and what it gives, its type and unit.
  - Inside a translator: the forms it takes, each a wire into its `takes`,
    and the form it gives, with what its declaration says that form holds.
    That form, drawn inside the translator, is not built yet (plan § 4, T,
    *Open*).
  - What a script reads is wired from what femkit's static reader finds in
    it, never from a list the person writes
    ([`translation.md`](translation.md) § 9). A wire runs from each
    definition and each group a script reads to the part whose script
    reads it. A group's wire comes from the component of each study an
    observables part reads, or a translator serves, one wire for each
    group a script reads. Its pairing is its own, whatever study is in
    view. Its `in` port is that part's, typed as the name read,
    `definition` or `group`, and its `key` is a chain that reads it, such
    as `frame.side`.
- **Ports are typed by the schema.** A field that refers to another part
  or a group carries its target type as a schema annotation
  ([`core.md`](core.md) § 2): `group`, `material`, `definition`. It becomes
  a port of that type. The loader reads the same annotation, so the graph
  and the check cannot disagree.
- **Each node shows its part's text**, or a component's script, beside the
  help of every key it may hold ([`web.md`](web.md) § 8.3).
- **The next step.** `project check`'s findings come in the order
  [`projects.md`](projects.md) § 6 gives them, each a whole sentence with
  its file and key on the line under it. The first is the project's next
  step.
  - While an error stands, the parts' next steps are not offered beside
    it: a `study prep` above an error the person must fix first would
    contradict it.
  - With none, the parts' next steps follow the findings.
  - A new project is checked as any other.
  - Each finding's fixes follow the vocabulary's rule ([`web.md`](web.md)
    § 7.4).
- **Status.** Each node carries the findings that name it, and nothing of
  an engine.
- **One document shape**: the page's `Graph` ([`web.md`](web.md) § 7.6).
  The stages made from a node are those whose record names it
  ([`workflow.md`](workflow.md) § 3): one relation, declared on the stage.
- **Where a node is drawn is the page's, never the project's data**
  ([`web.md`](web.md) § 2.2). The graph document carries no position, and
  none is stored.

### 11.3 The web interface

The web interface renders this graph and every operation's forms. It runs
only these operations. It writes a part only as the person typed it in its
text editor ([`web.md`](web.md)).

## 12. Where each part lives

The parts this contract owns lie as below, in whichever directory holds
each. Each directory's owner is [`framework.md`](framework.md) § 1's map.

| part | home |
|---|---|
| physics, study, observables part and case schemas; making a study's cases, and case IDs; a value varying in space, checked; matching and the match report; customization resolution; the input writer's form rendered and checked ([`translation.md`](translation.md) §§ 7.6, 7.7); a solve's preparation record; the proof record's schema; the graph | `femkit/models/` ([`framework.md`](framework.md) § 1) |
| a typed value's declaration, and the one typed model of a stored variable that each file of the one store is read by | `femkit/models/typed.py` (§ 3.2) |
| the one store: its vocabulary, its rule of coordinates and its one writer | `femkit/programs/store.py` (§ 3.3) |
| the one check of a project, which `project check` and `project graph` run, and what every reader of a study shares of it | `femkit/models/check.py`; the operations module serves the surfaces alone ([`api.md`](api.md) § 2) |
| output translators: the project's own, and femkit's standard ones | the project's `translators/<t>/`, checked by `femkit/models/translators.py` and `femkit/models/defs.py`, and run by `femkit/programs/runners/translating.py` ([`workflow.md`](workflow.md) § 2.4); femkit's own in `femkit/data/translators/` |
| the observe and translate stages: their kinds, declared with the others, and their programs, each an entry of `programs.toml` | `femkit/data/stages.toml`, `femkit/data/programs.toml`; `femkit/programs/runners/` ([`workflow.md`](workflow.md) § 2.1) |
| `formulation verify`, `result show`, `result compare` and analyses | `femkit/results/`, a domain after `models`, since it reads runs |
| formulations | `femkit/data/formulations/`, under schema ([`definitions.md`](definitions.md) § 1) |
| the proof record | `<prefix>/.femkit/proofs.json` ([`envs.md`](envs.md) § 4.3) |
| a benchmark's project | its template's demo, `demos/<template>/` under the projects root, a project like any other ([`projects.md`](projects.md) §§ 1, 7) |
| every field of each part and of a case's `case.json`, listed | generated from their schemas: [`../formats/parts.md`](../formats/parts.md), [`../formats/cases.md`](../formats/cases.md) |

Of these, the following are not built yet:

- a value varying in space (plan § 4, T, slice 4);
- the match report, `formulation verify` and the proof record (plan § 4,
  T, slice 5);
- customizations (plan § 4, M8);
- analyses (plan § 4, M9);
- femkit's own output translators (plan § 4, T, *Open*).

## 13. Refusals

Each row names a code with its kind, by where it arises:

- a command's refusal: its kind, such as `UsageError`, `Refused`,
  `Unstated` or `DefinitionError` ([`core.md`](core.md) § 9);
- a finding of `project check` or of prep's plan: its severity, error,
  warning or info ([`core.md`](core.md) § 10);
- a stage's run that stops: its run `failed`, with its check's reason
  ([`jobs.md`](jobs.md) § 5.2);
- a defect: femkit's own code failing, an exception, exit 1
  ([`api.md`](api.md) § 4.3).

A row whose code is not built yet says so, naming its plan item.

### 13.1 A part's file

| refused | kind · code | names | what resolves it |
|---|---|---|---|
| an unknown key, or a dimensional value without its unit | error · `unloadable`, the part's file not loading | the key | the schema's key, or the value with its unit |
| a part's file stating another shape than femkit reads (§ 2) | error · `unloadable` | `schema` | the file in the shape femkit reads |
| a table of a tool's own options, in a mesh recipe or a study, named after no tool that takes them (§ 5.1; [`mesh.md`](mesh.md) § 1) | error · `no-such-tool` | the table's key | a tool that takes options, as the finding names them |
| a table of an engine's, in a study, naming a place the engine has not (§ 5.1) | error · `no-such-place` | the table's key | a place the engine has |
| an entry of a place written for each group that is in no group's table (§ 5.1) | error · `group-needed` | the entry's key | the entry in its group's table |
| a group's table in any other place (§ 5.1) | error · `no-group-here` | the table's key | the entries in the place's own table |
| a package femkit's recipe declares or pins, in the project's `[packages]` (§ 2) | warning · `package-held` for its name alone, error with a version | the entry | the entry removed |
| a zip module of the project's named as a module a run already holds (§ 2) | error · `reserved-name` | the zip | another name |
| a step naming a physics by a name a step's own entries take ([`translation.md`](translation.md) § 4) | error · `reserved-name` | the step's `physics` | another name for the physics |
| a definition bearing a name femkit gives under `defs`, such as `frame` or `mesh` ([`translation.md`](translation.md) §§ 4, 9) | error · `reserved-name` | `definitions.<name>` | another name for the definition |
| a translator of the project's giving a form of a type femkit declares, such as `form/nodes` ([`workflow.md`](workflow.md) § 2.4) | error · `reserved-name` | the translator's `gives` | another type for the form |
| a formulation not declared | error · `no-such-formulation` | the ID, and the declared ones | a declared formulation |
| a condition, source or truncation kind not declared (truncations: not built yet, plan § 4, M9) | error · `no-such-kind` | the ID, and the declared ones | a declared kind |
| a physics whose `meaning` states nothing for the dimension of the component a study pairs it with | error · `no-meaning` | the physics | a meaning for that dimension |
| an axisymmetric physics paired with a frame stating no axis of revolution | error · `no-axis` | the component's frame | `[frame.symmetry]` |
| a condition or a source on a group of a level its kind does not stand on (§§ 4.3, 5.1) | error · `wrong-level` | the physics' key naming the group, once | a group the component promises at a level the kind stands on |
| a group that the paired component does not promise, named by a physics, a recipe or a study's table of an engine's own options | error · `not-promised` | the group | the group promised, or another pairing |
| a group a script reads, under any table, that the component of a study it reads does not promise ([`translation.md`](translation.md) § 9) | error · `not-promised` | the script's line | the group promised, or another pairing |
| an open problem without `radiation`, or a radiation boundary without a truncation in the study's `[solve]` | error · `no-radiation`, `no-truncation`, not built yet (plan § 4, M9) | the group | a `radiation` entry, or a truncation |
| a convention the formulation requires, left unchosen | error · `no-convention`, not built yet (plan § 4, M9) | the convention | `conventions` |
| a value varying in space in a form its field does not accept | error · `form-not-accepted`, not built yet (plan § 4, T, slice 4) | the field's key | a form the field accepts |
| a field's formula its grammar refuses ([`core.md`](core.md) § 11.1), or one naming a coordinate the frame lacks | error · `formula-refused`, not built yet (plan § 4, T, slice 4) | the field's key | the formula's term |
| an array over a dimension that is no coordinate of the frame, or of another dimension than the field's | error · `data-invalid`, not built yet (plan § 4, T, slice 4) | the field's key | the array's dimensions or unit |
| a field's data file whose SHA-256 differs (§ 3.7) | error · `digest-differs`, not built yet (plan § 4, T, slice 4) | the field's key | the digest the file has now |

A `wrong-level` finding names each study where it is wrong, with its
component, where the kind stands and what the group is.

### 13.2 A study: its steps, axes and validation card

| refused | kind · code | names | what resolves it |
|---|---|---|---|
| a study holding a second step, which is not built yet (plan § 4, after M9) | error · `not-built` | the step | one step |
| a step whose `kind` its formulation does not support | error · `unsupported-kind` | `steps.<s>.kind` | one of the step kinds the formulation supports |
| a step taking from one that is not another of the study's (§ 4.5) | error · `no-such-step` | `steps.<s>.takes_from` | another of the study's steps |
| a step taking a quantity that the formulation of the step it takes from does not derive (§ 4.5) | error · `no-such-quantity` | `steps.<s>.takes_from` | a quantity the formulation derives |
| steps taking from each other in a circle (§ 4.5) | error · `step-circle` | `steps.<s>.takes_from` | no circle |
| an element family that builds another function space than the unknown of a formulation the study's steps solve (§ 6.4) | error · `wrong-element` | `numerics.element.family` | a family that builds that space |
| an axis varying anything but a definition written as its value, a mesh recipe's value, numerics or a material dataset | error · `bad-axis` | the axis | a definition |
| an axis's unit missing where what it varies has a dimension, not reading, of another dimension, or stated where what it varies has none | error · `bad-axis-unit` | the axis's `unit` | the unit what it varies is written in |
| an axis's value its target refuses, such as a text where a number belongs, or a dataset its material does not hold | error · `bad-axis-value` | the axis's `values` | a number, or one of the datasets its material holds |
| a group stepping together that names an address no axis of the study has | error · `together-unknown` | `together.<name>` | an axis's address |
| an axis in two groups stepping together | error · `together-twice` | `together.<name>` | one group |
| a group stepping together whose axes hold different numbers of values | error · `together-lengths` | `together.<name>` | as many values each |
| a study an observables part reads that states no `[observe]` | error · `resource-unstated`, found by `project check` | the study, naming the part | `[observe.resources]`, stated (§ 5.1) |
| a name in a study's `[validation] validations` that names no validation | warning · `no-such-validation`, not built yet (plan § 4, H) | the name, at its key | one of the validations femkit declares, which the finding lists ([`validation.md`](validation.md) § 1) |

A `no-such-validation` warning makes no stage and holds nothing back, and
it is said whether the card is on or off.

### 13.3 Observables parts, translators and scripts

| refused | kind · code | names | what resolves it |
|---|---|---|---|
| an observables part naming a study the project lacks | error · `no-such-part` | the part's key | the study |
| an observable whose function `observe.py` lacks | error · `no-such-function` | the part's key | the function |
| an observable's function taking other than one argument | error · `takes-arguments` | the part's key | a function of one argument, `case` |
| an observable whose `type` or `unit` a typed value could not have | error · `bad-unit` | the part's key | a type and a unit a typed value has |
| an import `observe.py` may not make (§§ 2, 5.2) | error · `bad-import` | the script's line | the module's package in the project's `[packages]` |
| two parts reading one study that name one observable alike | error · `observable-twice` | the later part's observable | another name |
| a dimension two observables of one part name in two units (§ 5.2) | error · `dimension-two-units`, found by `project check` | the later observable's `observables.<name>.dims.<dimension>` | the earlier observable's unit, the finding's right value |
| an observable's `dims` naming a dimension of the loop of a study its part reads (§ 5.2) | error · `dimension-of-loop`, found by `project check` | `observables.<name>.dims.<dimension>` | another name for the dimension |
| a read of `defs`, in any script, naming none of the project's definitions ([`translation.md`](translation.md) § 9) | error · `no-such-definition` | the script's line | the definition |
| a read of `defs` naming nothing in a study the script reads, such as a material no case of it records ([`translation.md`](translation.md) § 9) | error · `no-such-name` | the script's line | a name the table holds |
| a name a script reads where it cannot read it, such as a length read as `defs.<name>` ([`translation.md`](translation.md) § 9) | error · `read-not-here` | the script's line | the script where the name can be read, or `defs.frame.<name>` for a length |
| a use of `defs` that is no chain of names written out, such as `getattr(defs, name)` ([`translation.md`](translation.md) § 9) | error · `defs-not-a-chain` | the script's line | a chain of names written out |
| an import a geometry script may not make ([`geometry.md`](geometry.md) § 2) | error · `bad-import` | the script's line | the module's package in the project's `[packages]`, or in the environment's definition |
| a standard form an observable or a translator takes that no chain of translators reaches from `form/nodes` ([`workflow.md`](workflow.md) § 2.4) | error · `no-such-form`, found by `project check` | the observable's `takes.forms`, or the translator's `takes` | a form a chain reaches, as the finding offers it |
| a translator's `translate.py` holding no function `translate` ([`workflow.md`](workflow.md) § 2.4) | error · `no-such-function`, found by `project check` | the script, at the function's line | a function `translate(source)` |
| a translator's `translate` taking other than one argument, `source` ([`workflow.md`](workflow.md) § 2.4) | error · `takes-arguments`, found by `project check` | the script, at the function's line | a function `translate(source)` |
| two translators of the project's giving one standard form ([`workflow.md`](workflow.md) § 2.4) | error · `chain-twice`, found by `project check` | the later translator's `gives` | one translator giving the form |

What `defs` reads, and each of its findings, are
[`translation.md`](translation.md) §§ 4 and 9's. The other findings of
this table say this:

- A `dimension-two-units` finding names the earlier observable and its
  unit. A `dimension-of-loop` finding names each such study.
- A `no-such-form` finding is one for each key, naming every such form
  there. For a misspelt form, its right value is the key's list with each
  put right where a reached form is near it, else the reached forms.
- A form a translator gives gets no right value, since its chain is cut
  above it. Nor does any form while a translator of the project's does
  not load, since that translator may give it.

### 13.4 Commands and prep

| refused | kind · code | names | what resolves it |
|---|---|---|---|
| a command's `--engine` naming an engine no definition declares (§ 11.1) | `UsageError` · `no-such-engine` | the name given | one engine of those declared |
| a command that needs `--engine` given none (§ 11.1) | `UsageError` · `engine-unchosen` | the study | each engine, or each pair, that can solve the study |
| `result compare` naming one engine twice (§ 11.1) | `UsageError` · `same-engine` | `--engine` | two engines |
| `study prep --engine` with an engine that has no route to the study's mesh, such as a component's own mesh in an engine with no route from one (§ 6.5) | `Refused` · `has-findings`, carrying the error `no-input` | the study's `mesh` | an engine whose route realises it, as `study list` shows them |
| prepping a study while a part it uses, an observables part that reads it, or a translator of the project's that serves it, has an error (§§ 5.1, 5.2; [`workflow.md`](workflow.md) § 2.4) | `Refused` · `has-findings` | the part | the part's file, as its finding says |
| prepping a study while a part it uses, or any observables part, does not load (§§ 5.1, 5.2) | `UsageError` · `unloadable`, the door's one refusal ([`projects.md`](projects.md) § 6) | the part | the part's file |
| a value a script reads under `defs` that no single number stands for at a case ([`translation.md`](translation.md) § 9) | `Refused` · `no-single-value`, at prep, naming the chain it reads | the script, such as `observables:<o>@observe.py` | `project check`, the definition written as one number, one value of the material in the case, or one name for each material |
| an `unsupported` line no customization covers, at prep ([`translation.md`](translation.md) § 5; § 7) | warning of prep's plan · `match-open`, one per such line | the line's origin, naming its row's reason and each solve it holds back | the held-back solve's next steps ([`jobs.md`](jobs.md) § 5.5) |
| an input femkit rendered from a form that fails femkit's check of it ([`translation.md`](translation.md) § 7.7) | defect, exit 1 | each miss, and the solve | none: femkit's renderer, a finalizer, an input writer or an engine's definition, each femkit's own |

What these say:

- A study with a part in error reads *needs attention* meanwhile, naming
  the part, and offers no prep.
- An observables part names the studies it reads in its own file, so
  femkit cannot tell which study one it cannot read would serve. So any
  observables part that does not load refuses the prep, and the study
  reads *needs attention* too.
- A `no-single-value` refusal covers:
  - a definition that is neither a whole number, nor a real, nor a complex
    one;
  - one material with two values of a property in the case;
  - two materials of the study sharing their own name;
  - a material's property the match resolves no single value of.

  A definition that is an array is not built yet (plan § 4, T, slice 4).
- `match-open` is no refusal. The solves it concerns are held back,
  `held_back`, every other stage is written, and prep exits 0 (§ 7).

### 13.5 A stage's run

| refused | kind · code | names | what resolves it |
|---|---|---|---|
| a case's geometry missing a group its contract promises, or one of another dimension | its geometry run `failed`, its check's reason | the axis point and the group | a script that keeps its promise at every point |
| two groups a converter keeps sharing a piece at a level its `keeps_shared` leaves out ([`geometry.md`](geometry.md) § 5.1) | its run `failed`, its check's reason · `shared-not-kept`, in `checked.json` | both groups, the piece's level and the tool | an engine whose route keeps such a piece, as [`geometry.md`](geometry.md) § 5.1 and the manual's chapter 7 say, or groups that share no piece |
| two groups that give one piece two values at a set ([`geometry.md`](geometry.md) § 5.1) | its run `failed`, *stopped before the command*, the groups check's reason · `two-values`, in `before.json` | both groups, what they set, both values and the set | one value for both: one of them changed, or one group's statement removed |
| a piece of a body group in which the formulation reads a property, which takes a material from no group and is held by none ([`geometry.md`](geometry.md) § 5.1; [`materials.md`](materials.md) § 6) | its run `failed`, *stopped before the command*, the groups check's reason · `unassigned`, in `before.json` | the body groups and the properties read | a material assigned to the body, or to a group that holds it |
| a translator's `translate` returning what its form's declaration does not hold, or what is not finite, or what the form's check or the store cannot read or write; raising; or running past its time limit ([`workflow.md`](workflow.md) § 2.4) | its translate run `failed`, its check's reason, and no set's form written | the translator and the case | the function, or the form's declaration |
| an observable's function returning what is not a finite number of its declared type, or an array with a coordinate its declaration does not name; raising; or running past its time limit | its observe run `failed`, its check's reason | the observable and the case, and for a coordinate its name and the function's line | the function |
| two observables of one part returned with different coordinates along one dimension (§ 5.2) | its observe run `failed`, the one check's refusal recorded in `returned`, before anything is written | both observables, the dimension and the case | the functions, returning one set of coordinates for the dimension |

### 13.6 Results and comparisons

| refused | kind · code | names | what resolves it |
|---|---|---|---|
| a case's observables file missing what its `schema` promises (§ 3.3) | warning · `unreadable` | the observe stage, by its address, naming the file and what it lacks | none: femkit's writer is its own |
| in `result compare`, a side's mesh report, or its observe run's record of what it took, not there or not reading (§ 11.1) | warning · `unreadable` | the observe stage, naming the file | none: femkit's writer is its own |
| a study's kept values that do not read, or are not in sync (§ 3.4) | info · `not-kept` | the first computed definition the cases rest on, or the axis whose function computes their values | `study prep`, which computes them again |
| a `CASE` naming no case of the study (§ 11.1) | `UsageError` · `no-such-case` | the start given | a case's ID, or a unique start of it |
| a comparison of results that do not solve the same stated problem (§ 10.1) | `Refused` · `not-comparable`, not built yet (plan § 4, M9) | the difference | — |
| a case one of the two engines compared has not solved | — | the case | that engine's solve of the case |

What these say:

- `unreadable` is said as a stage's record that does not read is
  ([`workflow.md`](workflow.md) § 4). For a case's observables, it stands
  on its observe stage's row of `result show`, and of `result compare`
  where that stage is named with it (§ 11.1), its sentence the reader's
  reason. For a side's mesh report, it stands on that side's row of
  `result compare`'s solves, its mesh none.
- A case one engine has not solved is not refused. Each of its observe
  stages there is named with its state, as § 11.1 says, and the others
  are compared.

### 13.7 An engine's map, benchmarks and proofs

| refused | kind · code | names | what resolves it |
|---|---|---|---|
| a key with no row in an engine's map, or a row the load check refuses ([`translation.md`](translation.md) § 8) | `DefinitionError` · `definition-invalid`, when the definitions load | the file, the map key, the level and the choice | none: the engine's map is femkit's own |
| a row of an engine's map no benchmark exercises (§ 4.3) | `DefinitionError` · `definition-invalid`, when the definitions load, not built yet (plan § 4, T, slice 5) | the row | a benchmark that exercises it |
| `formulation verify` with a benchmark's demo missing, out of date, changed, no demo of femkit's, or held by a job (§ 6.3) | `Refused` · `demo-not-current`, not built yet (plan § 4, T, slice 5) | each demo and its state | `project demos <template>` for that demo, or the job's `job cancel` |
| `formulation record` with a benchmark's demo not there, or its study never prepped in the engine (§ 6.3) | `Unstated` · `not-verified`, not built yet (plan § 4, T, slice 5) | the formulation | `formulation verify` |
| `formulation record` with a benchmark's observe stages in the engine not all finished (§ 6.3) | `Refused` · `benchmarks-unfinished`, not built yet (plan § 4, T, slice 5) | each benchmark and its stages' state | the benchmark's jobs launched |
| `formulation record` with a benchmark's demo differing from what was placed (§ 6.3) | `Refused` · `benchmark-changed`, not built yet (plan § 4, T, slice 5) | each file changed or added | `project demos <template>`, whose plan replaces the demo, then `formulation verify` |
| a benchmark whose observable is outside its tolerance of its reference, at `formulation record` (§ 6.3) | —, not built yet (plan § 4, T, slice 5) | the benchmark, the observable, its value, its reference and the tolerance | the engine's input writer, or the engine |

A benchmark outside its tolerance is not refused. The rows it exercises
are left unproven, every other is recorded, the outcome's `ok()` is false,
and `formulation record` exits 1 (§ 6.3).

### 13.8 Materials

A material's rules are [`materials.md`](materials.md)'s, and so is each
code it names beside a rule. These are the codes of its rules that it
names none for.

| refused | kind · code | names | what resolves it |
|---|---|---|---|
| a material's dataset without its source, convention or range ([`materials.md`](materials.md) § 3) | error · `not-stated` | the dataset's missing key | the missing field |
| a file to import stating no citation ([`materials.md`](materials.md) § 7) | `UsageError` · `no-source`, at `material import` | the file | a file stating its source |
| a dataset's model that is not on femkit's list of dispersion models ([`materials.md`](materials.md) § 3) | error · `no-such-model` | the dataset's `model` | a listed model |
| a value in none of the forms of the variable a dataset is written in, as the step supplies it ([`materials.md`](materials.md) § 6) | `Refused` · `not-a-form`, not built yet (plan § 4, M9) | the dataset | a value of the variable |
| a case outside a dataset's range ([`materials.md`](materials.md) § 6) | `Refused` · `out-of-range`, not built yet (plan § 4, M9) | the dataset | a case inside the range |

### 13.9 Customizations

| refused | kind · code | names | what resolves it |
|---|---|---|---|
| a customization that does not hold (§ 8.2) | error · `customization-invalid`, not built yet (plan § 4, M8) | the customization and the reason | the file, the range or the declaration |

A customization does not hold where:

- its file is missing, or its hash changed;
- its point is undeclared;
- the engine's version or interface lies outside its range;
- it covers nothing;
- it overrides a project's value without `physics = true`;
- it bears a name outside the rule of § 8.2.
