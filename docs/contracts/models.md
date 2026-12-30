# Models — one calculation, described once, solved in a chosen environment

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** how a calculation is described without reference to any
engine: its definitions, its physics, its studies, its observables and its
analyses. It also decides how a study's cases are made, and how a case is
matched against the map of the engine chosen to solve it,
with every limitation shown. It decides how an engine's rows are proven, and
how a person covers a line the engine cannot take and adds their own steps.
It decides how a case is prepared for its stages, how a case's
observables are computed after its solve, and how results are analysed. A
project's tree, its parts and the one door are [`projects.md`](projects.md)'s.
The geometry and its contract are [`geometry.md`](geometry.md)'s, and its
meshes [`mesh.md`](mesh.md)'s.
Materials are [`materials.md`](materials.md)'s. The reasons are
[ADR 0008](../decisions/0008-one-model-declared-abilities.md), ADRs
[0011](../decisions/0011-project-structure.md)–[0014](../decisions/0014-materials.md)
and [0025](../decisions/0025-one-engine-per-study-observables-after.md).

## The short version

| rule | § |
|---|---|
| A person describes **physics**: definitions, a formulation, and conditions and sources on named groups. They never write solver input. A **study** asks the questions and names no engine, environment or machine. The engine that solves it is chosen when it is solved, with `study prep --engine`, and one engine solves a run. A table named after an engine, `[elmer.solver]` or `[ngsolve.inverse]`, holds that engine's own options by its own names, handed to it alone as written. Where each stage runs is the run layer's | 3, 5 |
| A project's parts, their files, and the one door they are read and written through are [`projects.md`](projects.md)'s. The geometry is [`geometry.md`](geometry.md)'s, and its meshes are [`mesh.md`](mesh.md)'s. Materials are [`materials.md`](materials.md)'s | 2 |
| The physics a project may state is a closed list of **formulations**. Each is solver-neutral and has its benchmark set | 4 |
| Physics solved together, or in turn, are steps of one study, solved by one engine. Physics in **different engines are different studies**, one feeding another. That is not built until after M9 | 4.5 |
| An **observables part** reads studies after they solve: any study whose components promise the groups it takes. Each observable is a typed value, as a definition is: what it takes, its type and its unit. The person's function in `observe.py` computes it, run by femkit's observe program. **Analyses** compare and report across cases, studies and engines. The cross-engine check, which compares two engines' solves of one study, is one of them | 5.2, 10 |
| A **case** is the component, the physics, the materials' data, the mesh recipe, the numerics and one axis point. It holds nothing about an observable, and of an engine only each engine's own options as written, so every engine solves the same cases. Each study's cases are its own, never shared with another study's. A case's ID is the hash of its content, canonical and unit-exact | 5.3 |
| Each **engine's map** holds a row for each key at each level it may stand on and each choice that can be built, as [`translation.md`](translation.md) § 8 holds it. The **match** applies the chosen engine's rows to a case's values. Its **match report** says, for each line, whether the engine's map writes it, or why the engine lacks it | 6 |
| A row counts as proven only once benchmark runs have **proven** it in that environment. A benchmark is an easy problem whose exact answer is known, and each engine's result is held to that answer within an accuracy tolerance. The proof is recorded beside the environment, keyed to everything it rests on. femkit fits no convergence rate | 4.3, 6.3 |
| A line the engine's map lacks is `unsupported`, with the map's reason: it holds back the solves it concerns, until a **customization** or another engine takes it, and prep exits 0. **Whether a written line does what you meant is yours to see.** A customization is stated under the engine's name in the study's `[solve]`, as `[solve.<engine>]` | 7, 8 |
| A **mesh recipe** is an engine-neutral description. The engine chosen to solve realises it by its **route**: its meshers and conversions, each a stage of its own. Elmer's route is Gmsh's meshing, then ElmerGrid's conversion; NGSolve's is Netgen. Each engine's meshes are its own. The stage that makes an engine's mesh writes a report of each group's regions as the engine names them. A mesh the engine has no route to refuses the prep, at the study's `mesh` | 5.1, 6.5, 9.2 |
| A **value varying in space** is either a field's formula in the part, in femkit's one small grammar, or data over the coordinates. femkit checks it, and each engine's input writer writes it in the engine's own form | 3 |
| `study prep` writes **the solve's stage** with every other stage. The solve's run takes the engine's mesh when it opens. The match gives the engine's parser its **writer input**: each value converted into its row's unit, with its row and its origin. The parser's `write`, the engine's **grammar**, only spells them: it returns the **form** of the input, each value spelled and each group named by its name. femkit renders the form as text in prep's plan, with each value's provenance in it, and **checks** the text against its own list of every line it wrote. Prep's **preview** is the review. A solve is held back while a line of its case is `unsupported` and no customization covers it (§ 7). For an engine whose input is a program, the form is the case's tables, which **femkit's one program package** reads, and the engine brings its library and one module per formulation | 9 |
| A case's observables are computed **after each engine's solve of it**, in a stage of their own, by the person's script. The script is handed one object, `case`: the finished solve run, the standard forms it takes and its study. It reads every other value through `defs`, its groups as built and its engine among them. What the engine writes, and what the script reads of it, are theirs. femkit reads only a solve's log and status, and checks what each function returns. A solve depends on nothing observed. Comparisons pair two engines' solves of one case, and refuse what does not solve the same stated problem | 10 |
| The project is also a **graph**, derived from its parts and addressed in one grammar. A surface renders it. A surface writes a part only as the person typed it in the page's text editor | 11 |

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
- the solve's input: the engine's parser's writer input, the form it
  returns, and femkit's rendering and check of it (§ 9);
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
  (§§ 9.1, 9.3). It is evidence of what that writer wrote, never the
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
why, `unreadable` (§ 13; [`core.md`](core.md) § 4):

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
§ 3). It changes no file except a job's word, which any reader of a run
writes once ([`jobs.md`](jobs.md) § 5.1).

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
  writer is handed it, so no engine converts one (§ 9.1).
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
  femkit's library builds a CoefficientFunction from (§ 9.1);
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
  value is (§ 9.1). So no engine converts a unit of data either.

  The data reaches the input writer as a reference to its file: the
  person's file, or the study's kept values with its variable and the
  case's point. Each is copied into the solve's folder as an input, as
  what the person brings is ([`jobs.md`](jobs.md) § 2; § 9.1).
  The engine's reader may take data in another form than the file:
  Elmer's `DataToFieldSolver` reads a file of points `x y z value`. Then
  the data itself is handed too, read by the core's one netCDF reader,
  and the writer renders it into that form, as a file of its input. That
  file is the person's input, rendered as every other value of the case
  is. It is never a solver's output read.

  Each engine interpolates the data onto its mesh. The input writer
  records the interpolation among the parameters its input states
  (§ 9.1).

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
slice 4). Until then a field takes a constant alone.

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

The last two are each not declared yet (plan § 4, M9).

### 4.3 A family's declaration

#### What a family states

Each family states:

- the unknown, its symbol, its function space and its unit: potential φ,
  `phi`, in H¹ (V); electric field **E**, `E`, in H(curl) (V/m). The symbol
  is its science document's, written as each kind's `defines` writes a
  quantity (§ 9.1). The space is one an element family builds (§ 6.4);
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

- Elmer 26.2, its source the MATC expression of § 6.1: −1.9e-2 V at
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
of 0.05 m they are −1.3e-3 V and −1.4e-3 V. The run through femkit's chain
comes with the template (plan § 4, T, slice 4).

Given as data, NGSolve 6.2.2606's `VoxelCoefficient` on the 101 × 101 grid
gave −1.02e-2 V at (s/2, s/4). The interpolation added 1.2e-4 V, within
the same tolerance. Elmer's reader of data is not run yet (§ 6.1; plan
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
    `takes_from`. It takes what the other step's kind declares it produces
    (§ 4.2), and what its own family declares it can accept. For example,
    the `thermal` step takes the `optics` step's absorbed power density
    from it, as its heat source. The word `takes` is kept for what an
    observable or an output translator takes.
  - A step runs after every step it takes from. The order the file writes
    them in means nothing. femkit settles the order: each step after every
    step it takes from, and steps that take nothing from each other by
    their names' order. One function of the models domain gives it, beside
    the check of each hand-off, and it is built with a second step (plan
    § 4, M9). The order inside steps repeated in a circle is settled with
    repeated steps.

  ```toml
  [steps.optics]
  physics = "optics"                          # family maxwell
  kind = "frequency"

  [steps.thermal]
  physics = "thermal"                         # family heat
  kind = "stationary"
  takes_from = { heat_source = "optics.absorbed_power_density" }   # a step's name, then what its kind produces
  ```

  - femkit checks each hand-off before anything runs. The step taken from
    exists, its kind produces the quantity, and the quantity's dimension
    is what the later family accepts.
  - Steps that take from each other in a circle are refused, unless the
    study repeats them. The later result may need to feed back, as when
    the temperature changes the metal's permittivity. Then the study
    repeats its steps in turn, until the change between two rounds is
    below the tolerance it states. It says how many rounds it allows. Once
    repeated steps are built, it also states the loop's method and its
    relaxation (plan § 4, after M9).
- **Together.** Physics whose equations must be solved in one system are
  joined in one step by **couplings**. Each coupling is declared as data,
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
  decision 2). It is not built (plan § 4, after M9). Until then a study
  takes no other study's result.
- **Built**: named steps, and each hand-off checked. The check holds that
  the step taken from is another of the study's, that its formulation
  derives the quantity, and that no steps take from each other in a circle.
  **Not built yet**: what a family accepts from another, couplings and
  repeated steps (plan § 4, after M9). The first multiphysics to be
  declared are two, each with its science document and benchmarks:
  - electromagnetic heating: an optics step's absorbed power taken by a
    heat step, in turn;
  - Joule heating: a coupling of electric and thermal physics in one
    stationary step.

**Scope.** Symmetry planes and periodicity are conditions a family lists
when it allows them. Until then a component is solved whole.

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
  So a second step and a step of several physics change no shape (§ 9.1).
  The match reads the case's steps so, each physics by the name the study
  gives it.
- `case.json` keeps its steps as a table by their names, each with its
  physics resolved (§ 5.3). So the lists change no case's ID.
- The one engine that solves the run solves every step. How a step takes
  what another produced, the order the steps run in and when they repeat
  are § 4.5's.
- A study holds one step until several are built (plan § 4, M9). Each step
  after the first is an error, `not-built`, at its key, and the error
  refuses prep.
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

**Built**:

- the part, its file and its checks, `no-such-form` among them;
- its observe stage, the script's run and its results, and running it
  again by hand (§ 10.1);
- prep of each study it reads refused while it has an error, and of every
  study while it does not load.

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
  and femkit's check holds them (§ 9.1;
  [`workflow.md`](workflow.md) § 2.2).
- **Its parser**, which `engine.toml` names. It knows its engine's
  formats. Its status is the solve stage's check, and its read is
  the read stage's program (§ 9.1). For an engine whose input is a
  program, its reading pass, its status and its read are femkit's one
  program package's, shared ([`translation.md`](translation.md) §§ 6.4,
  11, 12).
- **Its units** and how it takes lengths. The match converts each value
  into the unit its row gives before it enters the writer input (§ 9.1;
  [`translation.md`](translation.md) § 6.4).
- **Its defaults**, each with why it holds, and what every input states
  and what none states. femkit's check of the rendered input holds both
  (§ 9.1; [`translation.md`](translation.md) §§ 6.3, 6.4).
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

#### How what the engine used is read

Measured with Elmer 26.2 and NGSolve 6.2.2606 (§ 9.1):

- Elmer reads no account of its input before its solve. With
  `Echo Keywords at End = Logical True` in its Simulation section, it
  prints every value it resolved after the solve, each with its section:
  `body 1 :: target bodies Integer 7`,
  `boundary condition 2 :: potential Real 1.000E+00`. So its values are
  read from its log afterwards.
- NGSolve prints nothing by itself. So femkit's library for it reports
  what it used, read back from NGSolve's own objects, before it solves,
  through the run's messages ([`translation.md`](translation.md) § 12.4).

#### A value varying in space, in each engine

A value varying in space may take two forms in an engine's input (§ 3.7).
A field's formula is written where the grammar spells every function the
formula calls, each listed. Data is interpolated by the engine onto its
mesh. Writing either form is not built yet (plan § 4, T, slice 4).

**A formula's form** in each engine was measured, written by hand and held
to its values:

- Elmer 26.2's MATC expression:
  `Charge Density = Variable Coordinate 1, Coordinate 2`, then
  `Real MATC "2*pi^2*sin(pi*tx(0))*cos(pi*tx(1))"`. The coordinates the
  formula reads are named first, and read as `tx(0)`, `tx(1)`;
- NGSolve 6.2.2606's CoefficientFunction of its coordinates `x` and `y`.

**NGSolve 6.2.2606's form of data** was measured too:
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
  is `unsupported` until it is measured.
- Elmer's own tables over one coordinate are not measured.
- Elmer's NetCDF readers, `GridDataReader` and `UGridDataReader`, are in
  femkit's Elmer, built with Elmer/Ice and NetCDF
  ([ADR 0004](../decisions/0004-elmer-stability-first-baseline.md)). How a
  case's data reaches them is not measured.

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
  spells what the match gives (§ 9.1).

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
its unit, as each value does (§§ 9.1, 9.4).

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
  (§ 9.1), so a mesh that renumbers bodies breaks nothing.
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

**Each engine has one parser** (the person, 2026-11-28: "it should be a
modularized approach called parser which will be engine specific and with
unifed api and contract of what to exposed eventually to the user";
[ADR 0027](../decisions/0027-the-translation.md) decision 22). It is one
module of the engine's package, `femkit/programs/engines/<engine>/parser.py`. It is
the only code that knows the engine's formats. It implements one unified
API, declared once, `femkit/programs/engines/parsing.py`:

| function | takes | gives | runs |
|---|---|---|---|
| `write(input)` | The **writer input**: the lines the match gives for a case, its groups by name, materials, physics, numerics, a field's formula or data. Each value is converted into its row's unit, with its row and its origin (below) | The **form** of the engine's input (`form.Form`, below), spelled and nothing decided. femkit renders it and checks it: Elmer's input file; for an engine whose input is a program, NGSolve, the case's tables, which femkit's main loop reads ([`translation.md`](translation.md) § 12) | In femkit's own process, at prep, in its plan |
| `progress(run, carry)` | A part of the run, as `parsing.Run` holds it: the engine's log, or the run's messages, from where its last pass over the same folder stopped, the whole run where none did; and what that pass carried on, `carry`, none for the run's start | Its reading pass, `parsing.Reading`: each step of the run, with its time, as the run-status record's `steps` hold them; each solver phase, with its time once it is done, none for one underway or one an error ended, and the solver phase underway — Elmer's assembly and solve of each solver, never its run's total time; the pieces femkit's main loop names as it begins each; each iteration with its solve and its residual, and the last iteration read, its solve none where the engine has not named it yet, as Elmer's log names a linear solve's only after its iterations; each solve's convergence and norm so far; the values the engine used, as far as it reported them; the first error the engine reported; whether the run reached its end; and so whether it ended, at its end or on an error, and whether it ended well, at its end without one; when it began and when it ended, by the times the engine's records hold, where they hold one, as the run's messages do and Elmer's log does not; and what it carries to its next pass over what follows, `carry`, in its own words, so the parts read one after another say where the run is as one pass over it does. A log is read through its last newline, so a line the engine has not ended yet is read once it has, as the run's messages drop a torn last record ([`translation.md`](translation.md) § 12.4); a folder whose messages do not read is given that as its error (`parsing.reading_of`). For a loop the engine runs, the same pass reads each set's messages. The monitor reads it while the run goes, each time on what the run gained, its record holding the reading so far (`parsing.read_on`; [`jobs.md`](jobs.md) § 4.3), and the run door a set's end where the run's check has not written the set's record ([`jobs.md`](jobs.md) § 5.6) | In the solve's run, beside it, by the monitor, through the parser's one command line, as the check runs its status; in femkit's own process, by the run door |
| `status(run)` | The run, as `parsing.Run` holds it: the engine's log, the command's exit code, and the run's messages, none where it wrote none. `parsing.py`'s generic status then joins the record with the run's parameters as the form asked them. For an engine whose input is a program, the status is femkit's one program package's, shared ([`translation.md`](translation.md) § 12.5) | The **run-status record** (below) | In the solve's run, after its command, however it ended: the solve stage's check |
| `read(source)` | The engine's result files: those its solve's form says it writes, each by its role and SHA-256. Also the run-status record, and each group's regions from the engine's mesh report the solve read (`parsing.Source`) | The **standard form**, `form/nodes`: an xarray Dataset, held by the one check to the form's declaration and kept by the one store. It is the same for every engine, and it is what the person's `observe.py` reads | As a stage of the `read` kind, where the run layer's table runs it ([`jobs.md`](jobs.md)): there meshio reads Elmer's VTU, and NumPy the nodes NGSolve's library exported. For an engine whose input is a program, the read is the program package's, shared ([`translation.md`](translation.md) § 12.5) |

**What every parser shares lies in `parsing.py`**, beside the API. That is
what its reading pass gives, `Reading`; the one reading of a folder of a
run as it stands, `reading_of`, which the run door reads a set by; the one
reading of a folder on from where the last stopped, `read_on`, which the
monitor's pass reads by, into the monitor's record, each part read through
`reading_of`; the one builder of the standard form, `form/nodes`, from a
read's nodes, fields and groups, by the form's declaration in
`artifacts.toml`; and the one ending of every status, which turns what it
found into the record's
outcome and reason: an error, whether the run reached its end, the
command's exit and each solve's convergence. `parsing.py` applies no row
of a map: the match does (§ 6.2). Each parser holds its syntax, its reading
of its engine's log and its reading of its result files, and nothing else.
For an engine whose input is a program, both readings are femkit's program
package's ([`translation.md`](translation.md) § 12.5).

**A parser's reading of its run is one pass, `progress`.** It reads the
engine's log, or the run's messages, as far as they go, from where its last
pass stopped. Its `status` is that pass over the whole run, ended with the
run's result, by `parsing.py`'s one ending, each
reason in the parser's own words. The monitor runs the same pass while the
run goes, on what the run gained at each wake, to say where the run is in
the engine's own words ([`jobs.md`](jobs.md) § 4.3). So the monitor has no
reader of its own, as the earlier tool's monitor has none.

**What a parser must expose to the person** is the contract every parser
is held to:

- the standard form: each node's coordinates, each field the formulation
  names, by its declared name (`potential`), and each node's groups, by
  their names;
- the run-status record;
- the values the engine used;
- each group, by its name.

femkit holds every parser to it by **one generic test** of any parser, over
the fixtures it declares, `FIXTURES` in its module:

- for `write`: a case's lines, before any engine, which the match turns
  into the writer input, and the entries its form must hold. The case is
  one for every parser, held once in `femkit/programs/engines/fixtures/`, its mesh
  named as each engine's route names it;
- for `status`: a log the engine wrote, measured, with its exit code and
  the record it must give;
- for `progress`, over the same logs: their parts read one after another,
  as the monitor's pass reads a run that grows, say where the run is as one
  pass over the whole does;
- for `read`: result files the engine wrote, measured, each by the role its
  read is handed it under, with the log of the run that wrote them and each
  group's regions. It also holds the standard form they must give: its
  nodes, its groups, and a coordinate's least or greatest over a group's
  nodes, `left.x.max`. The read runs as its stage runs it, where the run
  layer's table runs it, so in the engine tier
  ([`testing.md`](testing.md) § 1).

So adding an engine is its files ([`translation.md`](translation.md) § 11),
and the test takes it without an edit.

What engine code imports is [`framework.md`](framework.md) §§ 1 and
1.1's. What a read needs of its environment is imported in the function that
reads ([`framework.md`](framework.md) § 1.1, rule 1). In a job, engine code runs with `form.py`, `parsing.py` and the
stage programs' modules beside it, and `reporting.py`, which writes and
reads a run's messages ([`translation.md`](translation.md) § 12.4). Every
document crossing the boundary is
defined once, in the standard library only, with a `schema` number, in
`femkit/programs/`:

- the writer input, and the form `write` returns, with the markers femkit
  renders: in `femkit/programs/engines/form.py`, the one home of the form's schema,
  as the check summary is in `femkit/programs/summary.py`
  ([`envs.md`](envs.md) § 6.4);
- the run-status record and every stage program's documents: in
  `femkit/programs/documents.py`. That module builds and checks each,
  and lies beside every femkit program that runs in a job;
- for an engine whose input is a program, the case's tables: their
  sections, what each is written for and their schema number, in the
  tables' layout of femkit's one program package, their one home
  ([`translation.md`](translation.md) § 12.1).

"The input writer" in what follows is the parser's `write`, the engine's
grammar: it spells what the match gives, and decides nothing
([`translation.md`](translation.md) § 7). "The reader of a solve's log" is
its reading pass, `progress`, and its `status`, which ends it. Elmer's parser and NGSolve's are each the grammar
[`translation.md`](translation.md) § 7 makes it.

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
  `section :: keyword` as the input femkit wrote names it: Elmer's, as
  its echo of its keywords gives them; NGSolve's, the section and key of
  its tables, as femkit's library reports them. One function,
  `parsing.used`, spells that key, lower-cased as Elmer's echo writes it,
  for every parser and for the solve's check, which joins each parameters
  row to what was used by it;
- `norm`: a result norm by each solve, where the engine gives one;
- for a loop the engine runs, each set has a record of its own, of this
  shape, in the set's folder, from that set's messages and the values it
  used: `set.toml`'s rows read a set's state from it, and the read takes
  it as it takes a set's of a run of sets ([`jobs.md`](jobs.md) § 5.6).
  The run's own record holds what ran before the first set and after the
  last, and fails where a set is short of done, naming the first such
  set as a run of sets does.

Elmer's parser fills it from Elmer's own log, in the forms measured
2026-11-28 with Elmer 26.2:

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

The record is separate from the result data. That data stays in the
engine's files, and reaches a script through the parser's read.

**For an engine whose input is a program**, the run's messages,
`messages.jsonl`, stand in for the log Elmer's parser reads. femkit's main
loop and the engine's library write them through the reporting module, and
the program package's status reads them into this same record
([`translation.md`](translation.md) §§ 12.4, 12.5).

**An engine whose input is a program**
([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md);
the person, 2026-12-03: "a set of standard api … to correctly define
boundary conditions through a data table rather than … a script generator
from scratch"). NGSolve runs femkit's main loop on the case's tables, never
a program femkit writes for a case. The tables' layout, the main loop and
the one call each formulation's module answers are femkit's one program
package's ([`translation.md`](translation.md) § 12). NGSolve brings its
library, one module for each formulation it solves, and its solve entry,
which hands them to the main loop.

**femkit's library**, `femkit_ngsolve.py`, holds one API. The main loop
calls five of its functions, and every module builds through it
([`translation.md`](translation.md) § 12.3). Each function takes the case,
then the step and the physics where it reads their tables, then the mesh,
and builds one piece in NGSolve's own objects:

| function | takes | builds |
|---|---|---|
| `load(path)` | the tables file | the case: the tables, read by Python's `tomllib`, its schema number checked against the tables' layout |
| `mesh(case)` | `[case]`'s mesh, its order and, where the route gives them, its shapes | the mesh its route gives, with every group's name, read by the name its file is linked under, as `artifacts.toml` declares each type's file, from one table of the library's readers: Netgen's `mesh.vol` loaded, Gmsh's `mesh.msh` read by `ReadGmsh`. The engine tier's NGSolve runs read each: `mesh.vol` on the route from the geometry, `mesh.msh` on a component's own mesh. It is read as it is, in your drawn unit. Where `[case]` names the shapes, they are set as the mesh's geometry and the mesh bent to the order by Netgen's `Curve`; without them, the mesh is used as it is ([`mesh.md`](mesh.md) § 3). It reports the order read back from the mesh where it bent it, and as handed otherwise. A shapes' file that does not read stops it, with Netgen's own error |
| `setting(case, step, physics, key)` | `[case]`, where no step is named; the step's own section, where no physics is; else the physics' own | one of its settings, such as the steps' order, a step's kind or the meaning of a physics' dimension |
| `space(case, step, physics, mesh, unknown)` | the step's numerics; the physics' `fixed` sections | the unknown's space, its element and order from the numerics, held on every fixed face, its Dirichlet boundaries; and on every fixed body, the body's unknowns taken out of its free ones (below). A fixed group is a face or a body by its level, and held on the union of its regions |
| `coefficient(case, step, physics, mesh, property)` | the physics' `coefficient` sections | the property as a coefficient over the bodies: on each body region, the value of each group that holds the region and gives one, one value there, since the groups check stopped two; on a region a held body covers, where no answer depends on it, the value of the first such group by name |
| `constant(case, name)` | `[constants]` | the constant's value |
| `fixed(case, step, physics, mesh, solution)` | the physics' `fixed` sections | the unknown's field set to each fixed face's value on the union of its regions, and to each fixed body's throughout them (below): one value on a shared region, since the groups check stopped two |
| `fluxes(case, step, physics, mesh, test)` | the physics' `flux` sections | the sum of each face's term, its value times the test function over the union of its regions: on a region two faces share, both terms, as Elmer adds them ([`geometry.md`](geometry.md) § 5.1) |
| `sources(case, step, physics, mesh, test)` | the physics' `source` sections | the sum of each body's term over the union of its regions: on a region two bodies share, both terms |
| `solve(case, step, mesh, parts)` | the step's kind and numerics | the step's solve: its fields by name |
| `export(case, mesh, fields)` | `[case]`'s export file | `nodes.npz`, the export, in the one form femkit's program package gives it, which its read takes ([`translation.md`](translation.md) § 12.5) |

Each function takes a group as the union of its regions, as the mesh
report `[case]` names lists them, each region's name escaped as NGSolve's
selection by name needs ([`geometry.md`](geometry.md) § 5.1); the value it
reads back from NGSolve's objects is read at a point of those regions.

It solves inside NGSolve's task manager, which reads `NGS_NUM_THREADS`, the
thread variable of the environment it runs in, and takes every core where it
is unset (measured 2026-12-09). Each function reports, through the
reporting module's `values`, every
value it reads from the tables, once it is applied: read back from
NGSolve's objects where they hold it, and otherwise as it was handed to
NGSolve. So the run-status record's `used` holds what NGSolve used, and the
solve's check prints it beside what was asked, as for Elmer. A value no
function read is "not reported". A section with no entry reports nothing,
since nothing is set. The terms each function builds are the formulation's
weak form in femkit's convention, so NGSolve's sign rows are measured
against them ([`translation.md`](translation.md) § 6.2).

- **NGSolve's sections** name how femkit's library applies a value:
  `fixed` (`fixed`, and `space` holds the face), `flux` (`fluxes`),
  `source` (`sources`), `coefficient` (`coefficient`), and `natural`,
  which no function takes; beside the sections of the case, the constants,
  a step, a physics and the numerics. They are the closed list the tables'
  layout holds, each with what it is written for
  ([`translation.md`](translation.md) § 12.1).
- **The read of its export** takes `nodes.npz`, the file the main loop
  exported, and gives the standard form from it, where NumPy loads it
  (measured 2026-12-09, in `toolbox`, then named `postprocess`). It is
  femkit's program package's, shared ([`translation.md`](translation.md)
  § 12.5).

**Each program**: the parser, the solve entry, the main loop and the
modules they run with are entries of `programs.toml`
([`workflow.md`](workflow.md) § 2.1).

**The writer input** ([ADR 0027](../decisions/0027-the-translation.md)
decision 4, the earlier tool's parameters, each handed with its reason) is
one fixed set of facts, the same for every engine, which the match builds
from the case and the engine's map (§ 6.2), `form.WriterInput`.

- Every value is **in its row's unit, with its row's sign**, converted by
  femkit's one converter of units ([`core.md`](core.md) § 11), as the
  engine's `lengths` says ([`translation.md`](translation.md) § 6.4, the
  rule's one home).
- Each value is a **parameter** with its **row** and its **origin**. The
  origin is the address of the field that states it and, where that field
  names a definition, the definition's:
  `physics:electrostatics:conditions.right.value` from
  `project:definitions.bias`. For a parameter no field states, the origin
  is the engine's declared default, with why it holds. An origin's words
  and a default's reason are femkit's sentences: the input carries them
  above each line, and the solve's writer input holds neither
  ([`workflow.md`](workflow.md) § 4).

What an engine cannot use, it leaves unread. It is never a branch of the
framework:

| it holds | what |
|---|---|
| the case | Every value of `case.json` (§ 5.3) that the physics, the materials and the numerics name ([ADR 0032](../decisions/0032-one-job-per-case.md) decision 1), converted. Each is taken at the set of its loop the input is written for, or at each set (below). Its dimension's meaning is handed with the row of its choice. A field's formula is handed as its tree, converted by the core, and handed with its operators ([`core.md`](core.md) § 11.1). Data is handed as a reference to its file: the person's netCDF file, or the study's kept values with its variable and the case's point. The reference names the file by its name in the solve's folder, where it is copied as an input. The reference comes with the factors from its unit and its coordinates' to the engine's. Where the engine's reader takes data in another form, the data itself is handed too, read by the core's one netCDF reader (§ 3). The component's frame is handed with **the coordinates' scaling**: the factor from the frame's unit to metres. It is one converted value with its origin, the frame's `unit`, since the engine's mesh is in the frame's unit: Elmer is told it, and NGSolve writes its exported coordinates by it ([`translation.md`](translation.md) §§ 6.4, 12.5) |
| the steps | The study's steps the solve solves, a list in their order: each step's name, its kind, and its physics, a list, each by its name with its formulation (§§ 4.5, 5.1). NGSolve's tables are keyed by the two names, `[steps.<step>.<physics>]`. Elmer's input reads each step's kind alone |
| the materials | Each assigned group's properties, taken at the case ([`materials.md`](materials.md) § 6). Each is handed by its name in the property list, converted by the rule above. Its origin names the dataset, femkit's property and the engine's translation: `material:dielectric_2, its dataset demo_value: relative_permittivity = value (femkit); Relative Permittivity = value (elmer)` ([`materials.md`](materials.md) § 8). A property whose dataset is no single value takes the hook its row's `forms` gives for its form, or its `lacks` ([`translation.md`](translation.md) § 6.2; § 7). In a body the physics holds (§ 4.3), each property is unspecified and none is read of its material: it holds the placeholder the property's `body` row states, where the engine needs one, its origin naming the placeholder and why the engine needs it, which femkit writes above its line ([`materials.md`](materials.md) § 6; below, "A body held at a potential") |
| the conditions and sources | Each condition and source the physics states, in femkit's convention. That convention is what its kind fixes, its formulation's `defines`: the quantity, the normal and the sign its value takes, each written out ([ADR 0027](../decisions/0027-the-translation.md) decision 24). Each value is converted by the rule above. Its origin names the field, femkit's definition and the engine's translation: `normal_flux, n.D = value, n outward (femkit); Surface Charge Density = -value (elmer)` |
| the rows | Each line's row, as the match found it: its level or its choice, as the map keys it, its section, its keyword or its word, its sign, its unit and its hook, and for a row the engine lacks, why ([`translation.md`](translation.md) § 6.2). The grammar spells by them and decides nothing. A line `unsupported` never reaches it, since its solve is held back (§ 7). So a solve is made from what it reads of its engine's map through these alone ([`workflow.md`](workflow.md) § 4) |
| the groups | Each group the physics and the assignment name, by its name, with its dimension and its level, one of the four levels read from its dimension, `body`, `boundary`, `two_below` or `three_below` ([`translation.md`](translation.md) § 4; [`geometry.md`](geometry.md) § 5). Its name is what its engine resolves to its own region numbers when it runs. Where a line on a group stands is its row's for the group's level, as the match found it. A condition or a source reaches it only on a level its kind stands on (§ 4.3). A line on a level the route does not keep is `unsupported`, its reason naming the stage that drops the level. A material on a boundary, or a potential on a body, is that level's row: a material on a boundary is a row both engines lack, so its solve is held back, and a potential on a body is written as each engine holds a body (below) ([`translation.md`](translation.md) §§ 5, 6.5). A group of points in Netgen's 2-D mesh is a level Netgen's meshing keeps no name of ([`mesh.md`](mesh.md) § 3). This is the one statement of what the writer input holds of a group; every other text points here. It holds no region ID. Only the run of the stage that makes the engine's mesh tells them, and that stage's report alone holds them ([`mesh.md`](mesh.md) § 3) |
| the numerics | The study's numerics, as the case holds them: the element's family and its degree, and the linear solver's kind and tolerance. The family and the degree are each a value of its own, and each has its row. So none is assumed (the person, 2026-11-29, as in [ADR 0027](../decisions/0027-the-translation.md) decision 24: "explicit is better than implicit") |
| the engine's own options | Each option the study states in its table named after the engine (§ 5.1), its own alone: its place, its name, its value as written, and for a place written for each group, its group. Each is handed with its origin, its key in the study: `study:potential_distribution:elmer.solver."Linear System Max Iterations"`. The truncations the study states under `[solve.<engine>]` come with M9 |
| the mesh | The name the solve's run reads its mesh by: the name it is linked under in the run. That is `mesh` for Elmer's folder, `mesh.msh` for Gmsh's file, and `mesh.vol` for Netgen's ([`jobs.md`](jobs.md)). With it, the geometry order of the case's mesh: the recipe's, or the order the component's contract declares for its own mesh; and, where the route gives them, the name the geometry's shapes are linked under ([`translation.md`](translation.md) §§ 4, 12.1) |
| what it writes | Each artifact type the engine's map says a solve of the formulation writes (§ 6.1), with its file as `artifacts.toml` declares it. `artifacts.toml` is the one home of that path ([`workflow.md`](workflow.md) § 2.2). The writer names its solve's outputs by it. For Elmer, the results folder, `Results Directory "results"`, comes from the artifact's folder `results`, and the output name, `Output File Name = "case"`, is Elmer's declared default `output_name` |
| the engine's defaults | Each parameter its input reads that no field states, with the default its definition declares and why it holds (§ 6.1) |
| the engine's syntax | Its syntax table for a field's formula ([`translation.md`](translation.md) § 6.4), by which the one speller of a formula writes a tree. The writer calls that speller, and never spells an operator in code. Not built yet (plan § 4, T, slice 4) |

**A case's loop is run as the engine's route says**
([`definitions.md`](definitions.md) § 4, `[route.solve] loop`;
[ADR 0032](../decisions/0032-one-job-per-case.md) decision 3).

- **Where the route says `femkit`**, the writer input holds the case at
  one set, once for each set, in the loop's order. Each form is rendered and
  checked as any form is. So the solve's input is one input for each set,
  and femkit's run of the solve runs the engine on each in turn. This is a
  run of sets, the earlier tool's run of points. Each set's files are in a
  folder of their own in the run, named by its values. The run's state,
  its count and its launch again are [`jobs.md`](jobs.md)'s. The status is
  read for each set.
- **Where it says `engine`**, the writer input holds the case with every
  set: the first set's lines, and each set's lines by its name. Each set's
  values are its parameters, and each set's origin is its place. A line of
  a set whose values differ from the first set's is handed under the
  set's name, so femkit's check holds the writer to spelling it there, and
  every other line once. The one form holds every set: for an engine whose
  input is a program, the tables hold each set's entries that differ from
  the first set's ([`translation.md`](translation.md) § 12.1). The engine
  runs every set in one run, and writes each set's files in the folder
  femkit names for it. Its status gives a record for each set.

A case with no loop is one set, and its solve's run holds no set's folder.
The read gives one standard form for each set. Which way each engine's
route says, and what was measured of it, is
[`definitions.md`](definitions.md) § 4's.

**What it returns — the form**:

| slot | holds |
|---|---|
| `files` | Each file of the input, by its name: its **members** in order, with the file's comment marker: the engine's syntax for a line femkit adds. A member is one of two things. A **section** is its heading and its entries. Each entry holds the parameters it spells, by the handles they were handed under: one, or several where one line of the engine's spells several values, as Elmer's `Element = "n:1"` spells the element's family and its degree. Each entry also holds its line: its keyword and the handed values, in the engine's own syntax. It never holds a value it computed, or an origin of its own. An entry may instead be a line of the grammar's own, which spells no parameter — a section's number, a link from one section to another, a key of the tables' layout. A **block** is text no entry says, written as it is |
| `command` | The argument list that runs the solver on them, in the core's one grammar ([`core.md`](core.md) § 2.1): `{python}` and `{solve}` for an engine whose input is a program |
| `writes` | The artifact types this solve writes, of those its engine's map declares (§ 6.1) |
| `parameters` | A row for every line the engine reads, by its handle, in the order the match gives the lines ([`translation.md`](translation.md) § 7): one for each entry the grammar writes for a value of yours, of femkit's own, of a default or of a fixed line. Each row gives its name in the engine, its declared default, and what the case asks: a default and a fixed line their value as both, so what the case left at the default reads so; a held body's placeholder the map's value as its default, and nothing asked; and each data's interpolation. These are the earlier tool's effective parameters, as asked. They are derived from the writer input, and the solve's `parameters` document holds them for its check ([`workflow.md`](workflow.md) § 4) |

The form refuses nothing: the match gave every line its outcome before the
grammar ran ([`translation.md`](translation.md) § 7).

**"Nothing" is an answer.** A slot an engine has nothing for holds its
empty value: no block, no parameter of its own, no file beside its input.
The plan records it as nothing. It is never a slot left out, and never a
branch of the framework.

- **Pure, and the engine's.** It writes nothing and reads nothing, so the
  same facts give the same form. It converts nothing, applies no row and
  names no origin. It spells its writer input, as the earlier tool's engine
  is handed each parameter with its note and returns its line. It is its
  engine's parser's `write`. There is one parser for each engine, which its
  `engine.toml` names (`[parser]`, § 6.1). An engine that does not solve a
  study's formulation is no engine that can solve the study, so its grammar
  never meets it ([`translation.md`](translation.md) § 5).
  The interface
  version a customization names (§ 8.2) is settled with customizations
  (plan § 4, M8). Its **writer** is its files: the parser,
  `femkit/programs/engines/form.py` and femkit's renderer. They are femkit's code, so
  a solve's record holds none of them, only its writer input
  ([`workflow.md`](workflow.md) § 4), and never the text.
  It imports no solver library.
- **femkit renders it.** femkit's one renderer turns a form into text. It
  writes each file's members in order:
  - a section: its heading, then each entry's line as the engine spelled
    it, with **its origin written as a comment directly above it**, in the
    file's marker, as femkit handed it. That is one comment line, giving
    each value's origin in turn where the line spells several. This is the
    earlier tool's way (its W2), never a separate block of origins;
  - a block, as it is.

  Then it writes one block of its own, the **parameters** block: each
  row's default and what the case asks, and, for a loop the engine runs,
  each set's own rows after the first set's, each said at its set, fenced
  by markers declared once in `femkit/programs/engines/form.py`. So a person opening the input reads where each
  value came from beside the value, with no record to look up.
- **It runs at prep, in femkit's own process**, as a declared pure
  computation of the plan ([`api.md`](api.md) § 3). `study prep`'s stages
  step runs the match and the input writer for each solve it would write,
  and renders its form. So the plan holds every file's text. The preview
  shows the input, every note and every held-back solve before anything is
  written. Apply writes exactly
  that text ([`workflow.md`](workflow.md) § 7). Nothing in it waits on
  another stage's run, since the input names its groups. So prep writes
  every solve with the other stages
  ([ADR 0027](../decisions/0027-the-translation.md) decision 5).
- **The check, the second gate.** In the same plan, femkit verifies every
  spelled value and its origin.
  - Each parameter it handed that the formulation, the numerics or the
    engine's statements name is spelled by an entry. None is dropped
    silently.
  - femkit keeps its own list of every line it rendered: each entry's line,
    and its origin's line above it. It finds each, verbatim, in the text
    apply writes: the input's files and, once customizations exist (M8),
    the files their finalizers write. It never finds them through a parse
    of that text by the code that wrote it. A renderer's or a finalizer's
    bug leaves no trace in what it failed to write. So only two sources
    compared see a line dropped or a value mangled, as the earlier tool's
    check compares the layout it walked with the deck's text.
  - A block contributes no line to that list. So an input writer writes
    one only where no entry can say it.
  - A failed check is femkit's defect. The input writer and the renderer
    are femkit's own code, never the person's to resolve. It is raised as
    an exception, exit 1 ([`api.md`](api.md) § 4.3), naming each line the
    list holds that the text lacks (§ 13).
  - The same check holds the entries the engine's definition says every
    input states, and those none states. It holds the files the form says
    the solve writes to those its definition declares a solve of the
    formulation writes: each of them, and none other (§ 6.1). Every Elmer
    input sets `Results Directory "results"`, and sets no `Output File` and
    no restart. That is because Elmer writes its default outputs into its
    mesh folder, which the solve takes, linked (below).
  - The file apply writes is the text the check read, its SHA-256 in the
    plan.
- **What the engine used is read from the engine, never echoed.** The
  **effective parameters** are each row of the form's `parameters`: its
  default, what the case asked, and what the engine used. Where the engine
  has its own reading of its input, they are written into its run's log
  before the solve starts. femkit's library for NGSolve reads back
  NGSolve's own objects once set, before it solves, as the earlier tool's
  script reads back its own. Where the engine has none, what it used is read from its log after.
  Either way, the solve's check, its engine's reader of a solve's log and
  status, reads them, beside whether the solve finished and its solver
  converged. It writes them into its log, the run's `check.log`, with
  `not reported` where neither says ([`jobs.md`](jobs.md)).
  Which way each engine takes is declared in its definition, measured
  2026-11-28 (§ 6.1):
  - Elmer's input sets `Echo Keywords at End = Logical True`. Its log then
    holds every value it resolved, each with its section and the region
    numbers its names became, beside its residuals and its `Result Norm`;
  - NGSolve prints nothing by itself. So femkit's library for it reports
    each value it set, read back from its objects, before it solves
    (§ 9.1).

  Elmer's `Result Norm` differs with the number of parts its mesh is cut
  into: 0.5913 on one rank and 0.5808 on two, while the potential at the
  probed points is the same. So it is shown as the engine's word, and never
  compared across rank counts.
- **Elmer's input, measured 2026-11-28 with Elmer 26.2.**
  - **Its mesh.** ElmerSolver names its mesh `Mesh DB "." "mesh"`, a folder
    relative to the folder it runs in. It takes no option naming another.
    Started from another folder, it does not find it. So the solve runs
    from its run's folder, with its mesh linked there as `mesh`
    ([`jobs.md`](jobs.md)). ElmerSolver reads it so serially, and on two
    ranks once the mesh is cut for them ([`mesh.md`](mesh.md)
    § 3).
  - **Its results folder.** Without a results folder, it writes its default
    outputs, `case.result`, `case.ep` and its VTU, into the mesh folder,
    the link's target. It writes an `Output File` there even when a results
    folder is set. So every input sets a results folder,
    `Results Directory "results"`: the folder of the VTU's file, as
    `artifacts.toml` declares it (below). Every input sets no
    `Output File` and no restart, and the check holds it (above).
  - An unknown keyword written without its type stops it before it
    solves.
  - **Its exit.** It exits 0 when it ran through. It exits 1 for an error
    it catches, `STOP 1`, with its log's `ERROR::` lines: an unknown
    keyword, a missing `mesh.names`, a linear solver past its iteration
    limit (`IterSolve: Numerical Error: Too many iterations were needed.`).
    It exits 2 for an error at run time. It exits 0 when a solver module it
    names fails to load (measured 2026-11-25). So its reader reads its
    log's `ALL DONE` and `ERROR::` lines, never the exit alone.
  - **A linear solve that stops at its iteration limit**, measured
    2026-11-28 with Elmer 26.2 on the Laplace square. While
    `Linear System Abort Not Converged = False` lets the run go on, it
    exits 0, its log ends `ALL DONE`, and its results are written. It says
    so only from `Max Output Level = 6` up:
    `IterSolve: Linear iteration did not converge to tolerance`, absent at
    5. So every Elmer input states `Max Output Level = 6`, its declared
    default, and that line is the reader's marker of `not-converged`.
    Elmer's own default, the solve aborting there, is the `failed` run
    above.
  - **Its results.** With `Results Directory "results"`, its VTU is
    `results/case_t0001.vtu` on one rank; on N ranks it is
    `results/case_t0001.pvtu` with one piece for each rank,
    `case_<N>np<k>_t0001.vtu` (measured 2026-12-11, Elmer 26.2). So the
    artifact is the folder, the same for any process count, and Elmer's read
    takes the one VTU or each piece. The VTU is written by the
    `ResultOutputSolver` its input names, with `Output Format = vtu` and
    `Output File Name = "case"`; there is no VTU otherwise. That folder is
    the one `artifacts.toml` declares for `solve/elmer-vtu`. Elmer's
    parser takes the folder from it, `Results Directory "results"`, and the
    name it writes from its declared `output_name`.
  - **Its cells' IDs.** With `Save Geometry Ids = Logical True` in that
    solver's section, each cell of the VTU carries the integer
    `GeometryIds`:
    - a body's cell carries its Body section's number in the input (`1`,
      where the mesh numbers the body 7);
    - a boundary's cell carries its Boundary Condition section's number
      plus 100 (`101`–`103`, whatever the mesh's 11 to 13). The offset,
      `BC Id Offset`, is raised tenfold while it is not above the number of
      bodies (`VtuOutputSolver.F90`);
    - or a cell carries the section's own `Geometry Id`, where the section
      states one.

    Without it, the VTU carries no cell data. meshio 5.3.5, in
    `toolbox`, then named `postprocess`, reads the one-rank `.vtu`: its
    `potential` at each node, its cells and their `GeometryIds`. It does not read the `.pvtu`: it
    reads each piece of it alone.
  - **The coordinates' scaling.** `Coordinate Scaling = 0.001` in its
    Simulation section multiplies the mesh's coordinates as it reads them
    (`MapCoordinates: Scaling coordinates: 1.000E-03 1.000E-03 1.000E+00`).
    The square meshed in millimetres and so scaled gives the metre square's
    potential at (0.25 m, 0.5 m), 0.25 V, against 2.5e-4 V unscaled. Its
    VTU's coordinates are the scaled ones, in metres.
  - **Its direct solver.** `Linear System Solver = Direct` with
    `Linear System Direct Method = MUMPS` runs on one rank and on two.
    UMFPACK and Banded run on one rank too. Each gives the probed
    potential to the digits Elmer prints.
  - **Its element.** `Element = "n:1"` in the solver's section puts one
    nodal unknown on each node of the mesh's own elements, and gives the
    same `Result Norm` as none. `Element = "p:1"` stops it at once
    (`StatElecSolver_init: No support for p-elements in solver!`). So
    Elmer's element row spells a first-degree
    Lagrange element so: the one line spelling the element's family and its
    degree, each handed. Another degree is `unsupported` by its row
    (§ 6.1); a family that cannot build electrostatics' H¹ is an error of
    `project check`, `wrong-element`, and has no row (§ 6.4).
  - **Its coordinate system** has no measurement, for a 3-D frame, `full`,
    or for `axisymmetric`. These are `Coordinate System = Cartesian` and
    `Axi Symmetric`, as its writer wrote them before its rows held them.
    No 3-D run and no axisymmetric run of femkit's is recorded. Which
    coordinate Elmer takes as the radius, against the axis the component's
    `[frame.symmetry]` names, is not measured. The axis is not handed to
    its writer (plan § 4, item 18d).
- **NGSolve, measured 2026-11-28 and 2026-12-03 with NGSolve 6.2.2606.**
  femkit's library reads the mesh its route made
  ([`mesh.md`](mesh.md) § 3): Netgen's `mesh.vol` on the route from
  the geometry, every group's name kept; the MSH 2.2 linked as `mesh.msh`,
  by Netgen's `ReadGmsh`, on the route from a component's own mesh,
  measured 2026-12-17. A
  matrix's `Inverse()`, without a solver named, aborts the process unless
  MPI was started. So a solve's tables always name its direct solver,
  `sparsecholesky` or `umfpack`, from its solver's row, and the library
  holds no solver of its own.
- **NGSolve's tables, measured 2026-12-09 with NGSolve 6.2.2606.** Each row
  of its definition's translation was written by its parser, rendered, and
  solved by femkit's main loop on a Netgen mesh of the unit square: its
  left side at 0 V, its top and bottom insulating, the kind on its right
  side:
  - `potential`, in a `fixed` section, holds 1 V there;
  - `surface_charge` of ε0, in a `flux` section, holds 1 V, its sign -1,
    and `normal_flux` of ε0 holds -1 V, its sign 1, since the library's
    weak form adds Φ = n · D outward on a face
    ([`translation.md`](translation.md) § 6.2);
  - two bodies of relative permittivity 1 and 4, the face between them
    `interface`, a `natural` section alone, hold 0.8 V on that face, the
    layers in series;
  - `full`, on the unit cube held at 0 V and 1 V on two opposite faces,
    gives φ = x at every node within 9e-16 V.

  Through femkit, `laplace_square` gives 0.5 V at the centre of every case,
  within 2e-15 V, and `layered_capacitor` its exact field at every node,
  within 7e-16 V. Every value NGSolve used, read back from its objects, is
  printed by the solve's check beside what was asked, none "not reported".
- **A value varying in space** reaches the engine in its own form (not
  built yet: plan § 4, T, slice 4):
  - a field's formula, as Elmer's MATC expression in the SIF, and in
    NGSolve's tables as the form femkit's library builds a
    CoefficientFunction from. It is the tree femkit converted, spelled by
    the engine's syntax table. Each definition in it,
    and an angle a function reads, is already converted by femkit
    ([`core.md`](core.md) § 11.1). Its coordinates are the engine's own:
    in metres for an engine that takes lengths `scaled`, since it reads its
    mesh scaled by the one factor it is handed, and in your drawn unit for
    one that takes them `drawn`. So the writer converts and scales
    nothing;
  - data, in the form the engine's reader takes: NGSolve's
    `VoxelCoefficient` on a regular grid, and Elmer's file of points for
    `DataToFieldSolver`, which its writer renders from the data it is
    handed (§ 3).

  Each form measured is § 6.1's. Not measured yet:
  - each function's spelling beyond `sin`, `cos` and `pi`, held to the
    formula's values at given points before a row declares it;
  - Elmer's `DataToFieldSolver` run;
  - how the array reaches NGSolve's library: the netCDF file read there,
    or a form its grammar renders (plan § 4, T).
- **Groups by name.** Each input names each group by its name, and its
  engine resolves the name to its own numbers when it runs. Measured
  2026-11-28 on the Laplace square:
  - Elmer 26.2's SIF has `Use Mesh Names = True` in its Simulation
    section, and `Name = "<group>"` in each Body and Boundary Condition. It
    maps each section to the body or boundary of that name, through the
    `mesh.names` ElmerGrid wrote. It does so whatever the sections'
    numbers, the names winning over their order, and without regard to case
    (`Left` mapped `left`), on one rank and on a mesh cut for two. Without
    `mesh.names` it stops at once.
  - NGSolve selects a region by its name. femkit's library selects a
    group as the union of its regions, as the mesh report lists them
    ([`geometry.md`](geometry.md) § 5.1).

  **A misspelt name is dropped by both engines without a word.** Elmer
  exits 0 with a wrong answer: the misspelt boundary is left free, and the
  potential is 1 V everywhere. It says so only at `Max Output Level = 20`
  (`Could not map name to Body nor BC`). NGSolve leaves the boundary free,
  its held degrees of freedom fewer (133 free of 144, against 122). So no
  name reaches the engine that its mesh lacks, by three checks femkit has:
  `project check` holds each name a physics uses to the component's
  promised groups (§ 5.1); the stage that makes the engine's mesh holds
  every promised group of each level it keeps in its report
  ([`mesh.md`](mesh.md) §§ 2, 3); and a line on a group of a level
  the route does not keep is `unsupported` ([`translation.md`](translation.md)
  § 5).

  **A group sharing a piece with another** is [`geometry.md`](geometry.md)
  § 5.1's: what a statement means on a shared piece, what each route keeps
  of one, as measured, the converter's check that stops where its tool
  does not keep one, and the groups check that stops, before the engine, a
  solve that gives one piece two values or leaves a body piece with no
  material.
- **A body held at a potential.** A condition whose kind fixes the
  unknown itself, standing on a body (§ 4.3), holds every unknown of the
  body at its value, its surface's among them
  ([`electrostatics.md`](../science/electrostatics.md) § 3.1). Each engine
  states it its own way, by the kind's `body` row:
  - Elmer, in the body's Body Force section, by the variable's own name,
    `Potential = v`: a Dirichlet condition for a body, as the ElmerSolver
    Manual states it ("Dirichlet-like conditions for bodies", § 8.1,
    p. 47).
  - NGSolve, in the body's `fixed` section of its tables, as a face's. A
    face is held through the H¹ space's Dirichlet boundaries, which take
    boundary names alone. A body's unknowns are held another way: they are
    taken out of the solve's free unknowns, the space's unknowns on the
    body's region, `FESpace.GetDofs(region)`, cleared from its
    `FreeDofs()`, in the library's `space`; cleared there, in place, they
    stay cleared for the solve (measured 2026-12-15 with NGSolve
    6.2.2606). femkit's library sets the field on the body's region as on
    a face, `GridFunction.Set(..., definedon=region)`, in its `fixed`.

  The engine tier holds both rows on the layered capacitor's slab, its
  left side at 0 V and its right layer a body held at 1 V, which gives
  φ = min(2x, 1), 2x in its left layer.
  First-degree elements hold that answer, the mesh conforming at
  x = 0.5 m, so every node lies within round-off of it: at most
  3.3e-16 V in Elmer 26.2 and 5.6e-17 V in NGSolve 6.2.2606
  (2026-12-15; [`testing.md`](testing.md) § 1).
  Each property of the held body is unspecified, never read of the
  person's material ([`materials.md`](materials.md) § 6). An engine whose
  input needs a value there to assemble its system, though no answer
  depends on it, is given its map's placeholder, which every property's
  `body` row states, ready before any study needs it
  ([`translation.md`](translation.md) § 6.2, `unspecified`): Elmer's
  Material section of that body, since Elmer's electrostatics solver stops
  on a body whose material holds no permittivity (measured 2026-12-15),
  and NGSolve's `coefficient` section of it, since femkit's library builds
  a coefficient over every body of the mesh and refuses a body with no
  value. Each is marked unspecified in the comment above its line. In
  Elmer a placeholder of 1 and one of 7 gave the same answer.

**What femkit reads of a solve** is its log and its status, through its
engine's reader: whether it finished, whether its solver converged (the
engine's own word), and what it reports of the values it used. It also
reads whether the files its form says it writes are there (§ 6.1).

**A solve that finished without converging is `finished`, with a
warning.** Its command exited 0 and its outputs are there, so its check
passes. The check writes `not-converged` among its warnings, and
`converged`, true, false or `not reported`, in its record
([`jobs.md`](jobs.md) § 2). This is the earlier tool's rule, with
"converged" a column of its own. `study flow`, `case show`, `result show`
and `result compare` show it beside each solve (§ 10.1). Where the engine stops on it, as Elmer's linear solver past its
iteration limit does, the run is `failed`, with the engine's reason.

femkit never reads a field's values. A field reaches a result only through
the person's script, or through a standard form: its parser's read's, or
one an output translator gives. Each is a party with its own contract
(§ 10.1).

### 9.2 Geometry and the engine's mesh

A case's geometry is the first stage of its sequence
([`workflow.md`](workflow.md) §§ 2–5). It is a stage folder of its own, in
the study's run folder. It is made once per content, and taken from by the
study's cases that need the same one. It is the study's own, and holds
nothing of an engine. So every engine that solves the study reads the same
one, and two studies never share one
([ADR 0020](../decisions/0020-each-engine-its-own-stages.md), as
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 1 amends it).

The mesh is the engine's: its route realises the study's recipe its own
best way ([`mesh.md`](mesh.md) § 3;
[ADR 0027](../decisions/0027-the-translation.md) decision 1). Elmer's is a
Gmsh meshing stage, then an ElmerGrid conversion, each keyed by the engine,
in its case's job ([`jobs.md`](jobs.md)). NGSolve's is Netgen, in a meshing
stage of its route.

The stage that makes the engine's mesh writes the report of each group's
regions it keeps, as the engine names them. NGSolve's library selects each
group by its regions there. An observe stage's run adds it to its values document, where its
script reads it as `defs.engine.groups.<group>.regions`
([`translation.md`](translation.md) § 9). The stage's own check holds it to
the engine's mesh. The solve's run takes the
engine's mesh and the report when it opens, linked. Its input names groups,
so prep writes it whether or not any meshing stage has run (§ 9.1).

### 9.3 prepare and finalize

`study prep --engine E` writes each case's solve stage in the engine `E`,
with every other stage of the study, as a stage kind of its stages step
([ADR 0022](../decisions/0022-one-prep-step.md);
[`workflow.md`](workflow.md) § 7). A line of its case that is
`unsupported` holds the solve back (§ 7).

- femkit renders the input from the engine's input writer's form, in the
  plan. That is the one run of that writer for the solve.
- It checks the input before anything is written (§ 9.1).
- It writes each file at the top of the solve's folder, by the name the
  form gives it.
- It also writes its record, `stage.json`, and its request, `job.toml`.

With M8, the engine package's finalizers apply the customizations, and
they are checked the same way. The finalizers merge overlays by name, swap
replaced artifacts, and place hooks where the rendered input calls them.

The request, `job.toml`, carries all the stage's run needs, and nothing it
must read elsewhere. It is the run layer's: what it holds is
[`jobs.md`](jobs.md) § 2's, and where the solve runs § 1.3's. None of it
enters the record (§ 9.4).

### 9.4 What a solve was prepared for — `stage.json`

A solve stage's record, `stage.json`, holds what it is made from
([`workflow.md`](workflow.md) § 4), each held there once:

- its kind, and the IDs of the stages it takes from: its mesh's, and the
  geometry's whose groups its groups check reads;
- its writer input: every value of it, at every set of its loop, each with
  its unit, its line's origin and the row of the engine's map it is
  written by ([`translation.md`](translation.md) § 5): of each row, its
  level or its choice, its section, its keyword or its word, its sign, its
  unit and its hook, and the reason of a row the engine lacks, which only a
  held-back solve holds. Its `on_groups`, written from it, is derived, as
  its `parameters` is; never the sentences femkit writes beside them
  (§ 9.1). The units and the syntax the engine takes reach it there;
- its engine, by its name.

It holds nothing of how the solve runs: no environment, no machine, no
process count, no threads and no GPUs. Where and how the solve runs is the
run layer's, its request's and its `prepared.json`'s
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 1; [`jobs.md`](jobs.md)). So how fast it ran says nothing about
whether it may be continued. It holds no install fingerprint and none of
femkit's code: no path of femkit's programs and no schema number of
femkit's own documents. How the environment is installed, and which build
of femkit wrote the input, are not what a solve is made from.
The sections of an engine's input are its grammar's and, for an engine
whose input is a program, the tables' layout's: femkit's code, never part
of it.

**What it was prepared with** is its folder's one record of preparation,
`prepared.json`, beside its request, and never its record
([`jobs.md`](jobs.md) §§ 2, 3;
[ADR 0027](../decisions/0027-the-translation.md) decision 10). Among it are
each file of the input as femkit rendered it, with its SHA-256. A file
changed since prep refuses the run, `prepared-changed` ([`jobs.md`](jobs.md) § 4.1).
Which install of its environment a run entered is the run's own start
record, never the stage's ([`jobs.md`](jobs.md) § 5.1).

Each value's origin, and the parameters as asked, are in the input itself
(§ 9.1). What the engine used is in its run's `check.log`. Each group's
regions are in the engine's mesh report alone. No copy of any of them is
in the record. `case show` shows the record and the preparation in words
([`workflow.md`](workflow.md) § 7), so the person never reads them as JSON.

### 9.5 A solve's state

A case's solve is a stage, so its state is the run layer's stage table's
([`jobs.md`](jobs.md) § 5.5).

### 9.6 Review

Prep's plan shows, for each solve stage, all that is known before it
writes:

- the match report;
- every customization, with its hash;
- the input as femkit rendered it, with each value's origin above it, and
  its parameters block;
- its command, and the check's verdict.

It shows every job's fit too. For a sweep, it shows one case's input whole,
and, for each other case, what differs from it
([ADR 0027](../decisions/0027-the-translation.md) decision 16). Its preview
is the review a person consents to before anything runs. Launch sends what
prep wrote ([ADR 0022](../decisions/0022-one-prep-step.md);
[`jobs.md`](jobs.md)).

### 9.7 Locks

Every operation that writes in a project, `study prep` or an analysis,
holds the project's lock. `study prep` also holds each stage folder's lock
as it prepares it. (A write to the global library is
[`materials.md`](materials.md) § 4's.) Each lock's subject is computed from
the path in the request ([`core.md`](core.md) § 5). A stage folder in a
project is written by the jobs domain alone, under the folder's own lock.
A run's records are written by their one writer each
([`jobs.md`](jobs.md)). `formulation verify` holds the locks of the demos it preps or
places. `formulation record` holds the lock of each environment whose
proofs it records (`env-<name>`), since it writes into the prefix.

## 10. Results and analyses

### 10.1 A case's results: the observe stage

- **Each observables part is evaluated per case and per engine's solve of
  it, after the case is solved and once the person launches it.** It is
  evaluated in a stage of its own, `observe` ([`workflow.md`](workflow.md)
  § 2.1). There is one for each solve of each case of each study the part
  reads, keyed by the engine as its solve is. So each engine's results are
  kept apart, and switching engines reuses what each engine already made.

  `study prep STUDY --engine E` writes the observe stages with every other
  stage. Each is in its case's job, after the solve and the read it takes
  from, so a case's job runs on to its observables. An observe stage that a
  later prep adds, for an observable added, runs when its job is launched
  again: the job's finished stages are kept, and the rest runs
  ([`jobs.md`](jobs.md); [ADR 0027](../decisions/0027-the-translation.md)
  decisions 5, 19; [ADR 0032](../decisions/0032-one-job-per-case.md)).
  - **Its inputs** are taken from the solve run its forms were read from,
    or, for a part that takes no form, the solve's newest finished run when
    its run opens ([`workflow.md`](workflow.md) § 2.1), and its run records
    which. From that run, it takes the
    files the solve's form says it writes, each by the SHA-256 that run's
    check recorded, never the folder whole ([`jobs.md`](jobs.md); decision
    9). It takes the engine's mesh report, and the geometry's `groups.json`,
    that the solve run read, through its record. It takes the standard forms
    its part's `takes.forms` names, which its read stage wrote, or its
    translate stages. Its
    values document holds what its script reads under `defs`, at each set
    of the case's loop; its run adds each group's regions in the engine's
    mesh, from the report ([`translation.md`](translation.md) § 9). Each
    function is handed the run as `case` (§ 5.2).
  - **Its program** is femkit's. It runs the part's `observe.py` in its
    environment, in one process with its time limit, and records the
    script's hash. It calls each observable's function once for each set
    of the case's loop, `defs` bound to that set's values and `case`
    holding the solve's files at that set. It checks what each returns
    (§ 5.2).
  - **Its outputs** are each observable's typed value over the loop's
    dimensions. Each loop axis is one dimension, named as a case's label
    names it (§ 5.3), with its values in
    SI as the coordinate, and the unit its axis is written in as the
    coordinate's declared unit (§ 3). A group stepping together is one
    dimension, named by the group, and each of its axes is a coordinate on
    it, in the order `[together]` lists them
    ([ADR 0032](../decisions/0032-one-job-per-case.md) decision 4). The
    loop's dimensions come first, in the order the study crosses them, then
    the observable's own.
    The outputs are kept in its run as the case's results, `observables.nc`,
    by the one store of typed values (§ 3). Beside them is what the solve's
    run records: its truncation, the mesh's key, whether it finished and
    whether it converged.
- **Its record** is [`workflow.md`](workflow.md) § 4's. It holds no run
  of its solve. Adding or changing an observable makes the observe stage
  anew, and never the solve, since a solve depends on nothing observed
  (§ 5.2). A solve run again leaves the observe stage as it is. The stage
  run again takes the solve's newest finished run then, or the run
  `--from` names ([`jobs.md`](jobs.md)).
- **The solve's files are the engine's.** What a solve writes in its run,
  and in what form, is its engine's, which its definition declares
  (§ 6.1). A standard form of it is its parser's read's, `form/nodes`, or
  an output translator's, each a party with its own contract
  ([`workflow.md`](workflow.md) § 2.4). What a script reads, and how, is
  the person's. femkit hands the locations and checks the values the
  script returns. It converts nothing itself. What only the solver
  computes, such as Elmer's region-wise absorbed power, reaches an
  observable as its solve writes it (plan § 4, M9).
- **Run by hand** means running the observe stage's run script again,
  `bash run.sh` in its folder, as any stage's runs again
  ([`jobs.md`](jobs.md)). It is a new run of the same functions on the
  solve's newest finished run, or on the run `--from` names. It is never a
  second way of running the person's functions
  ([ADR 0027](../decisions/0027-the-translation.md) decision 19).
- **Raw output stays.** The solve's run keeps everything its engine wrote.
  An observe stage's script reads it, and never rewrites it. A reader never
  substitutes zero or an empty array for missing output.
- **Fields for viewing** are the engine's own output, written in a
  ParaView-readable form where its input writer asks for one. They are
  declared as its definition declares what its solve writes (§ 6.1).
  femkit checks that they are there, and reads none of them
  ([ADR 0002](../decisions/0002-paraview-visualization-boundary.md), as
  [ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
  decision 8 amends it).
- **Its outcomes.** A solve's lines' outcomes are in its record
  ([`translation.md`](translation.md) § 5): each line its engine lacks,
  `unsupported`, by its origin, and, once built, each line covered by a
  customization, `customized`, and each input the person wrote,
  `custom-input`. `case show` and a stage's card say them
  ([`translation.md`](translation.md) § 5). `not converged` is named
  wherever a value is shown (§ 9.1). Not built yet: `customized` and
  `custom-input` (plan § 4, M8).
- **What a run says, and what femkit proves.**
  - Process success and the solver's own convergence are a run's: the
    engine's word, read from its log.
  - Accuracy against an exact answer is femkit's proof of a row, on
    its formulation's easy benchmarks (§§ 4.3, 6.3).
  - Mesh convergence and physical validity are the person's judgement, on
    studies they write. A convergence study is a study with mesh sizes on
    an axis, computed in the person's own script. It is never femkit's to
    fit or manage ([`../design.md`](../design.md);
    [ADR 0027](../decisions/0027-the-translation.md) decision 17).
- **Comparisons.** `result show` prints a case's observables, and changes
  nothing. A comparison, in an analysis (§ 10.2) or `result compare` for
  one look (§ 11.1), compares one observable of one part across cases,
  studies or the engines that solved them. It never compares fields by raw
  node indices. It shows each side's truncation and mesh beside the
  difference. It refuses a pair that does not solve the same stated
  problem (its conventions, its excitation normalization), and names the
  difference.

  **Two engines' solves of one study** are paired case by case, each case
  with itself, by its ID: the same case, its geometry and mesh the study's,
  solved by each engine. An observe stage that has not finished in one
  engine, as where that engine has not solved its case, is named with its
  state, never compared (§ 11.1). The others remain comparable. A
  benchmark is compared against its reference solution as its proof
  (§ 6.3).

Built: the observe stage, its record, running it by hand, its results
kept, whether its solve converged, and `result compare` (§ 11.1). Not
built yet: the comparisons of an analysis (plan § 4, M9).

### 10.2 Analyses

An analysis, `analyses/<analysis>.toml`, names the studies whose
observables it reads. It declares what to make of their results: a
comparison across studies, a curve across a study's cases, or an export. A
spectrum is an observable over its case's loop (§ 10.1). What an analysis
makes is never a convergence rate, which is the engine's work and the
person's study ([ADR 0027](../decisions/0027-the-translation.md) decision
17).

**Comparing engines is an analysis.** The cross-engine check names one
study and two engines. It compares the two engines' solves of the study's
same cases, on the observables of a part that reads it, each case paired
with itself. That pairing is the one `result compare` defines, and the
check builds on it (§§ 10.1, 11.1;
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 3). Each engine solves the study's cases on its own route's mesh
of the one geometry (§ 6.5), each engine's accuracy proven on its own
benchmarks, and the check compares them as they are. Whether a difference
is the meshes' is a study the person writes.

`analysis run ANALYSIS` reads the cases' results and writes
`results/<analysis>/`. It changes no run. An analysis whose results changed
since is out of date. Not built yet (plan § 4, M9).

## 11. Surfaces

### 11.1 Commands

Every command reaches the project through its one door
([`projects.md`](projects.md) § 6). Its parts and values are named by
address (§ 5 there). The `project` names are the person's decision. No
command changes a file the person wrote, but `project save`, of the page
alone, which writes what they typed (§ 7 there). The person writes every
part as text. These commands read it, check it, start it from a template,
or write femkit's own outputs.

| command | does | changes | declared in |
|---|---|---|---|
| `project new NAME --from SOURCE`, `project list` | `project new` makes a new project: a copy of one of femkit's templates, or of one of the person's projects ([`projects.md`](projects.md) § 7). `project list` lists the projects under the root, each with its studies. For a demo, it says that it is one, and whether femkit's template is newer | `project new`: the new project; the root, when it does not exist yet; and the root's global library, holding femkit's shipped materials and its record of them, when the root has none ([`materials.md`](materials.md) § 4). `project list`: nothing | `projects` |
| `project demos [NAME…]` | The one placer of demos, `demos/<template>`. With no name, it places every demo that is missing, and replaces every one out of date: femkit's template changed, and none of the person's files did. A demo the person changed is replaced only when named, whether femkit's template changed since or not. Its plan names what replacing moves aside into the demo's `replaced/`, in a folder named by the moment the replacement runs. Nothing is deleted ([`projects.md`](projects.md) § 7) | Each demo placed or replaced, with its record. The root and its global library, where they are not there yet | `projects` |
| `project rename NEW`, `project remove`, `project restore --trashed ENTRY [--as NEW]`, `project list --trash` | The project, named by `--project` or by the folder the command runs in, moved through plan and apply. `project rename` moves it to its new name. `project remove` moves it whole to the trash, `.trash/<name>-<moment>/`, and never deletes it. `project restore` moves one trash entry back, under its name or `--as`'s. `project list --trash` lists the trash. Each follows the project folder's table: each is refused while a job runs in the project, and for a demo, each refusal with its next step ([`projects.md`](projects.md) § 7) | The project's folder moved, and the ended jobs' addresses under it. Nothing inside it | `projects` |
| `project archive [--with-runs]` | A changing operation. Its plan is read off names and sizes alone. It shows the contents, the exact size, what is left out, the links that cannot travel, and the `rsync` line. Its outcome is the zip, stored, made as it is read. The zip holds every file of the project but femkit's and a run's folders. `--with-runs` adds those, but never `.femkit/`. A run still going is left out, and named. The command line streams the zip into its own `--to FILE`, and the page downloads it ([`projects.md`](projects.md) § 7) | The file at `--to`, on the command line. Nothing in femkit's home or the project | `projects` |
| `project upload` (the page alone) | One file the person sends from the page, into a folder of the project that the layout declares as the person's. Its plan is made from the file's description: name, size, SHA-256. A file there is replaced only on the person's confirmation. A part's own file is replaced only through `project save`'s plan ([`projects.md`](projects.md) § 7) | That one file | `projects` |
| `project check` | Every rule of § 3 and the formulation's, and each study's pairing. Each finding comes with its file, its key and what would be right ([`core.md`](core.md) § 10). It checks the structure alone, and assigns no engine ([`workflow.md`](workflow.md) § 1). As a fact beside the findings, it shows the engines that can solve each study, by the one rule `solvers` (§ 5.1). This is the person's decision: the one engine-free check shows which engines the structure is ready for | No file | `models`, beside `project graph`, with its verb beside its request in `projects`. Both run the one check |
| `project graph [--study S] [--mermaid]` | The project as a graph (§ 11.2), with its issues: the very check `project check` runs, its definitions computed. With a study, each group is wired through the study's pairing ([`web.md`](web.md) § 7.6). It is the structure, engine-neutral: no engine, stage or line's outcome is on it ([`workflow.md`](workflow.md) § 1) | Nothing | `models` |
| `project defs [--study S]` | The one list of the names a script reads under `defs` ([`translation.md`](translation.md) § 10): each with what it holds, its unit, the scripts that can read it and its sentence. Without a study, the project's definitions and each length in each component's frame, and an `info` finding, `study-unchosen`, that a study adds the rest | Nothing | `models`, built on the one tree of the names (`models/defs.py`) |
| `project stubs` | A changing operation: the module every script imports, `project.definitions`, and its stub of the names of every study together, into the project's `.femkit/python/project/`, and the modules of femkit's a script may import into `.femkit/python/femkit/`, the folder written again whole each time ([`translation.md`](translation.md) §§ 9, 10) | `.femkit/python/`, femkit's, never the project's data | `models` |
| `material import SOURCE FILE --as NAME --library\|--project PROJECT` | A new material from another source's file, never over or into one ([`materials.md`](materials.md) § 7). It takes exactly one of `--library` and `--project PROJECT` | The new material's folder, in the library or the project's `materials/` | `materials` |
| `study list` | A project's studies. For each, it says whether `study prep` can make its cases now and, if not, why. A study that uses a broken part reads *needs attention*, with one line naming the part, and offers no prep (§ 5.1). It also gives the engines that can solve each study: those whose route realises its mesh (§ 5.1). These are the page's study and engine choosers ([`web.md`](web.md) § 8.6) | Nothing | `models` |
| `case match CASE [--study S] --engine E`, `study match STUDY --engine E` | The match report in that engine (§ 6.2). `--study` is asked only where `CASE` names cases of several studies, as for `case show` | Nothing | `models` |
| `formulation verify FORMULATION --engine E`, `formulation record FORMULATION --engine E` | `formulation verify` preps a benchmark set's studies in that engine, on this machine, each in its template's demo. A demo missing, out of date, changed or no demo is refused, naming `project demos <template>` ([`projects.md`](projects.md) § 7). `formulation record` records its proofs from their finished runs' observables, each held to its exact reference within its accuracy tolerance. Its outcome is each value against its reference. It exits 1 where one failed (§ 6.3) | The benchmarks' stages in their demos. The proof record in the engine's environment | `results` |
| `analysis run` | An analysis (§ 10.2) | `results/` | `results` |
| `result show STUDY --engine E [CASE] [--machine NAME]`, `result compare STUDY --engine A --engine B [CASE] [--machine NAME]` | `result show` shows a study's observables in one engine: one case's, or every case's. `result compare` compares one study's two engines' solves, case by case: one case's, or every case's (§ 10.1, below). Each reads the study's run folder for the machine `--machine` names, chosen as `study prep` chooses it ([`workflow.md`](workflow.md) § 7; [`jobs.md`](jobs.md) § 3, step 2) | Nothing | `results` |

`study prep`, `study flow` and `case show` are declared in `jobs`, and
`case list` in `workflow`. What each does, what it changes and the options it takes,
`--machine` among them, are [`workflow.md`](workflow.md) § 7's, and no
table here repeats them. The rules `case list` applies are this
contract's (§ 5.3).

A case's observables are computed by its observe stage. `study prep`
writes it with every other stage, and its case's job runs it after the
case's solve and read (§ 10.1).

- **`--engine` is one request field**, `models.requests.engine`, as a
  machine is one request field of the jobs domain's, `jobs.requests.machine`
  ([`jobs.md`](jobs.md) § 1). Its help, its choices (the catalogue's
  engines) and its refusal of a name no engine's definition declares
  (`no-such-engine`) are written once. Every command that names who solves
  takes it: `study prep`, `study flow`, `case match`, `study match`,
  `formulation verify`, `formulation record`, `result show` and
  `result compare` ([ADR 0027](../decisions/0027-the-translation.md)
  decision 14). Each command's request declares, with that one field, what
  its absence means. This is the one rule for a missing `--engine`:
  - It is **required** for `study prep` and `study flow`, since every stage
    instance is an engine's translation's ([`workflow.md`](workflow.md)
    § 1), and for `case match`, `study match`, `formulation verify`,
    `formulation record` and `result show`.
  - `result compare` takes **two**, each required and different (a list of
    the field, of length two). The same engine twice is refused,
    `UsageError` · `same-engine`.
  - A missing one is refused one way, in every command, `UsageError` ·
    `engine-unchosen`. Its next steps are each way of completing the field
    from the engines that can solve the study, in the order the engines'
    definitions list them, by name: for a command that takes one engine,
    each of them. For `result compare`, each pair of different engines.
    Each engine already named that can solve the study is kept in the place
    it was named, the first time it was named. Each other place is filled
    from the engines that can solve the study and are not named, in the
    order their definitions list them. So a lone `--engine ngsolve` is
    offered back as `--engine ngsolve --engine elmer`, and with none named,
    each pair comes in the definitions' order. Where fewer than two engines
    can solve the study, `result compare`'s refusal has no next step, and
    its sentence names those that can, or none. The field declares that
    refusal once, and no command writes it again.
  - `no-such-engine` and `same-engine` offer the same next steps:
    `--engine elmr --engine ngsolve` is offered back as
    `--engine elmer --engine ngsolve`, and `--engine elmer --engine elmer`
    as `--engine elmer --engine ngsolve`.

  A stage keyed by its engine carries it in every action it offers, so its
  next steps never ask it again (`Binding.values`, [`core.md`](core.md)
  § 7).
- **What `result show` shows** (decision 13). Its outcome is data: every
  value, every coordinate and every unit it holds is a number or a name,
  never a text written for a person. Only its report writes them, each
  number by the one way, a complex one `1.5 - 0.25i V`
  ([`core.md`](core.md) § 12, `number_text`; [`api.md`](api.md) § 2.3). It
  reads `observables.nc` by the one reader and its typed model
  ([`core.md`](core.md) § 4; § 3). It reads each number by the one rule of
  a number the store holds, `stored`, and converts it by the one
  conversion between two units, `between` ([`core.md`](core.md) §§ 12,
  11). It
  changes nothing.

  `CASE` names one case, by its ID or a unique start of it. A start naming
  no case of the study is refused, `UsageError` · `no-such-case`. One
  selection chooses the case, and refuses it, for `result show` and
  `result compare` alike, and the argument is declared once for both.

  For one case, it holds a row for each observable of each part reading
  the study, in the reading order. Each row holds:
  - the case's point: each axis's value, a number with the unit its axis
    is written in, or a name;
  - its name;
  - its value, a number, and the unit it is in, the one § 3 shows an
    observable's value in. A complex value is its real and imaginary
    parts, `[real, imaginary]`, as a definition writes one (§ 3);
  - for an array, in place of a value, the dimensions it lies over, in
    their order;
  - whether its solve converged, a column of its own (§ 9.1).

  An array over the case's own dimensions is held whole, as a table of its
  own under the rows, never a sample of it:
  - its heading names the observable, the case and the dimensions it lies
    over, as its row names them;
  - it has a column for each coordinate along each dimension, in the
    dimensions' order, by the store's one rule (§ 3): a dimension's own
    coordinate, or, for a group of axes stepping together, each of its axes,
    in the order `[together]` lists them, so each row says the values that
    gave it. Each column is named by its coordinate, its help one of the
    operation's own lines ([`web.md`](web.md) § 7.5);
  - it has one column for the value.

  Each point is held as data: each coordinate a number in the unit it was
  declared in, or a name as itself, and the value a number in its row's
  unit, each column's unit beside it. With `dims = { x = "nm" }`, a
  coordinate the store holds as `5e-09 m` is the number 5 in `nm`, and
  shows as `5 nm`.

  Without a case, it holds a row for each case of the study the engine has
  solved: its point, as data, and each observable as a column named by it
  ([`web.md`](web.md) § 7.5), whose cell holds the observable's value in
  its unit, or, for an array, the dimensions it lies over. A case with an
  array has a next step that shows it alone, whole.

  An observe stage that gave no values is never shown empty, in
  `result show` and `result compare` alike, for one case or every case.
  Such a stage has not finished, as when the engine has not solved its
  case; or it finished, and its observables do not read. It has a row of
  its own, never one row for its case alone:
  - the row names the case, its point and the stage's observables part;
  - it holds that stage's state, or, where its observables do not read,
    the finding that says why, `unreadable` (§ 13).

  So a case whose two parts gave no values reads two rows, each naming its
  part.
- **What `result compare` does** (decision 13). Its request is a study, its
  first argument, two engines, `--engine A --engine B`, and, as
  `result show`'s, one case, `CASE`, or every case without it. It reads each
  case's observables in each engine, by the one reader. It pairs the two
  solves of each case the study makes, by the case's ID: one study, one
  case, two engines' solves, never two studies. Its outcome goes case by
  case, in the study's order, and, for each case, through each number-valued
  observable of each part reading the study, in the reading order. It holds:
  - the observable's name;
  - A's value and B's, each a number in the unit § 3 shows it in, held as
    `result show` holds a value. A is the engine named first;
  - their difference, A − B, in that unit, a count's a whole number, and
    its relative size, |A − B| / max(|A|, |B|), a complex value's by its
    modulus. Where A and B are both 0, the relative size is 0: they agree
    exactly. A − B is exact: computed from the two numbers the store
    holds, each read by `sentence.stored`, in the unit both are stored in,
    then converted into the shown unit once, by `Units.between`
    ([`core.md`](core.md) § 11), never from two values rounded first;
  - whether each side's solve converged, its truncation and its mesh. Its
    truncation is none until a study states one (plan § 4, M9), and none
    is said as nothing. Its mesh is, for
    each group the part's script reads (the one static reader finds them,
    [`translation.md`](translation.md) § 9), that group's elements as the
    engine's mesh report holds them, never the values document, as each
    engine holds them. The report is the one its observe run took, as the
    run's record of what it took names it. Where that record does not
    read or names no report, or the report is not there or does not read,
    that side's mesh is none and its row holds the finding that says why,
    `unreadable` (§ 13), never an empty mesh.
    The two engines' meshes differ, each its route's, unless both read a
    component's own mesh ([`geometry.md`](geometry.md) § 3).

  An array is compared value by value where both sides hold the same
  coordinates. Its largest difference is the largest in size, |A − B|,
  held with its sign and the point, its coordinates, it lies at. For one
  case, every compared array is kept whole, as `result show` keeps an
  array whole for one case: a row for each point, its coordinates, as
  `result show` holds them, then A, B and A − B. For every case, each
  array is one row holding its largest difference and its point, and no
  other point; each case holding an array compared has a next step that
  compares that case alone, naming both engines and the machine, as
  `result show`'s next step shows one case alone. An array whose
  coordinates differ is named, never interpolated, since resampling is a
  party's work, not femkit's. An observe stage that gave no values in one
  engine is named as `result show` names it (above), with that engine.
  Its part's observables are not compared for that case, and every other
  part's are. It judges nothing: no tolerance, no verdict. What agreement
  means is an analysis's (§ 10.2), and M9's cross-engine check builds on
  this pairing. It changes nothing. It reads each case's observables by
  `result show`'s one reader, shared, never copied
  (`results/readings.py`). Its outcome is data, as `result show`'s is, and
  only its report writes it, each number by the one way, `number_text`
  ([`core.md`](core.md) § 12).
- **The comparison itself is one function, `femkit/programs/compare.py`,**
  in the programs layer's first level beside the store
  ([`framework.md`](framework.md) § 1.1), so `result compare`, a later
  analysis and a script of the person's call the same one by one name
  ([`translation.md`](translation.md) § 9 says which scripts may). It
  takes two files' contents as the store's reader gives them, plain data
  (§ 3), and needs nothing of femkit's but the store's rule of
  coordinates, so it imports no model and no unit table. For each value
  both hold in one unit, it gives A, B, A − B exact, a fraction or a
  `Complex` read by `sentence.stored`, and the relative size. An array it
  compares point by point where both hold the same coordinates, as stored,
  and keeps its largest difference with its sign and its point. It names
  every mismatch: a value one side lacks, two units, two sets of
  dimensions or of coordinates. `result compare` hands it both sides'
  contents, then converts A, B and A − B into the shown unit once each.

- **Each command is declared in the lowest package that can do it**
  ([`api.md`](api.md) § 6). `project new`, `project list`,
  `project demos`, `project rename`, `project remove`, `project restore`,
  `project archive` and `project upload` need nothing above the door, so
  `projects` declares them. `project graph` reads every part's rules,
  which live above the door, and the door cannot import them. So `models`
  declares it, and `project check` too, which runs the very check it runs.

- **The check frame** every part kind's check is handed, and the run over
  a project's parts in the chain's order, are [`projects.md`](projects.md)
  § 6's (`femkit/projects/checking.py`). The rules each part kind's check
  applies are its owner's: this contract's for the project file, physics,
  studies and observables parts.

- **Two tiers of validity.** A part that does not load, such as one with a
  wrong type or a reference to a part or group that does not exist, is a
  finding on it, and every other part is still read. An incomplete project
  is allowed while it is being written, and shown as findings.
  `study prep` refuses it.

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
    has one: a card of its own ([`validation.md`](validation.md) § 6;
    [`web.md`](web.md) § 7.6; not built yet, plan § 4, H);
  - each translator of the project's, after the studies and before the
    observables parts that read what it gives ([`projects.md`](projects.md)
    § 4);
  - each observables part, after the studies it reads;
  - each analysis.

  The graph carries no mark of the translation. No engine is on a study,
  nor anything of its cases prepared or done. A component carries no mark
  of whether its geometry is built. Each of these is a fact of its stages'
  runs, which the workflow view shows (`study flow`;
  [`workflow.md`](workflow.md) § 1). The engines that can solve a study
  are a fact that `project check` shows, and `study list`. `project check`'s
  outcome names, for each study, the engines whose route realises its mesh
  (the person's decision). They are never a node, wire or tag of the
  flowchart.

  Wires are the references between parts, each from what is named to what
  names it. So the wire between a study and an observables part that reads
  it runs from the study to the part, by the data itself, and the wire of
  a form a translator of the project's gives runs from that translator to
  the node holding the key that takes it. A global
  library's material that the project names is a node too,
  `material:GLOBAL/<name>`, grouped as the library's. An assignment's wire
  reaches the material its name finds ([`materials.md`](materials.md)
  § 4).
- **Detail.**
  - Inside a component: the groups its contract promises, and the
    materials assigned to them.
  - Inside a physics: its groups, and the conditions and sources on them.
  - Inside a study: its axes, each wired to what it varies (the
    definition, the recipe's value), and its groups that step together.
  - Inside an observables part: each observable, the standard forms it
    takes, and what it gives, its type and unit.
  - Inside a translator: the forms it takes, each a wire into its `takes`,
    and the form it gives, with what its declaration says that form holds
    (the form it gives not built yet: plan § 4, T, *Open*).
  - What a script reads is wired from what femkit's static reader finds in
    it, never from a list the person writes
    ([`translation.md`](translation.md) § 9): a wire runs from each
    definition and each group a script reads to the part whose script reads
    it, a group from the component of each study an observables part reads,
    or a translator serves, one wire for each group a script reads. Its
    pairing is its own, whatever study is in view. Its `in` port is that
    part's, typed as the name read, `definition` or `group`, and its `key`
    is a chain that reads it, such as `frame.side`.
- **Ports are typed by the schema.** A field that refers to another part
  or a group carries its target type as a schema annotation
  ([`core.md`](core.md) § 2): `group`, `material`, `definition`. It becomes
  a port of that type. The loader reads the same annotation, so the graph
  and the check cannot disagree.
- **Each node shows its part's text**, or a component's script, beside the
  help of every key it may hold ([`web.md`](web.md) § 8.3).
- **The next step.** `project check` gives errors first, then warnings,
  then notes, each group in the chain's order. Each finding is a whole
  sentence, with its file and key on the line under it. The first is the
  project's next step. While an error stands, the parts' next steps are not
  offered beside it: a `study prep` above an error the person must fix
  first would contradict it. With none, the parts' next steps follow the
  findings. A new project is checked as any other. Each finding's fixes
  follow the vocabulary's rule ([`web.md`](web.md) § 7.4).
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
each; each directory's owner is [`framework.md`](framework.md) § 1's map.

| part | home |
|---|---|
| physics, study, observables part and case schemas; making a study's cases, and case IDs; a value varying in space, checked; matching and the match report; customization resolution; the input writer's form rendered as text by femkit's one renderer, and the check of the text against femkit's list of what it rendered; a solve's preparation record; the proof record's schema; the graph | `femkit/models/` ([`framework.md`](framework.md) § 1) |
| output translators: the person's own, a part kind of the project, run where `observe.py` runs, each declaring the form it gives in its `translator.toml`: its schema, its check and the chain from `form/nodes`; its script's check; its runner, by the one way femkit's runners run the person's Python; and femkit's standard ones | the project's own, `translators/<t>/`; `femkit/models/translators.py`; `femkit/models/defs.py`; `femkit/programs/runners/translating.py` ([`workflow.md`](workflow.md) §§ 2.2, 2.4). femkit's own, `femkit/data/translators/`, not built yet (plan § 4, T, *Open*) |
| the observe and translate stages: their kinds declared with the others, their programs femkit's, each an entry of `programs.toml` | `femkit/data/stages.toml`, `femkit/data/programs.toml`; `femkit/programs/runners/` ([`workflow.md`](workflow.md) § 2.1; [`framework.md`](framework.md) § 1) |
| `formulation verify`, `result show`, `result compare`, analyses | `femkit/results/`, a domain after `models`, since it reads runs |
| formulations, the property list, dispersion models, the meshers and converters, the project layout | `femkit/data/`, under schema ([`definitions.md`](definitions.md) § 1) |
| units: the grammar, exact values, the unit table | `femkit/core/units.py`, `femkit/data/units.toml` ([`core.md`](core.md) § 11) |
| a typed value's declaration, and the one typed model of a stored variable that each file of the one store is read by | `femkit/models/typed.py` (§ 3); the store's vocabulary and its rule of coordinates in its one writer, `femkit/programs/store.py` |
| an engine's map, its route, and what holds for every formulation it solves | `femkit/data/engines/<engine>/`, its files listed once in [`translation.md`](translation.md) § 11; its extension points come with M8 |
| the documents crossing into an environment | `femkit/programs/`, standard library only. The stages' documents are in `femkit/programs/documents.py` (§ 9.1) |
| an engine's code: its parser, `parser.py`, which knows its engine's formats, by the one API of `femkit/programs/engines/parsing.py` (§ 9.1), and the rest of its files | `femkit/programs/engines/<engine>/`, its files listed once in [`translation.md`](translation.md) § 11 |
| the main loop, the tables' layout, the reading pass, the status and the read of every engine whose input is a program | femkit's one program package, `femkit/programs/engines/program/` ([`translation.md`](translation.md) § 12) |
| the form's schema (the writer input, and what an input writer returns), and the markers of the blocks femkit renders into an input, once | `femkit/programs/engines/form.py` (§ 9.1) |
| a field's formula: its grammar and its functions | `femkit/core/units.py`, `femkit/data/units.toml` ([`core.md`](core.md) § 11.1) |
| the netCDF files of a field's data the person brings | the project's `data/` ([`projects.md`](projects.md) § 2) |
| the proof record | `<prefix>/.femkit/proofs.json` ([`envs.md`](envs.md) § 4.3) |
| a benchmark's project | Its template's demo, `demos/<template>/` under the projects root, a project like any other ([`projects.md`](projects.md) §§ 1, 7) |
| the one check of a project, which `project check` and `project graph` run, and what every reader of a study shares of it: the project opened and checked, each study and whether prep can make its cases, one study by its name | `femkit/models/check.py`; the operations module serves the surfaces alone ([`api.md`](api.md) § 2) |
| every field of each part and of a case's `case.json`, listed | Generated from their schemas: [`../formats/parts.md`](../formats/parts.md), [`../formats/cases.md`](../formats/cases.md) |

## 13. Refusals

Each row's kind is one of two things. Where a command refuses, it is a
refusal's kind ([`core.md`](core.md) § 9). Where `project check` or prep's
plan finds it, it is a finding's severity ([`core.md`](core.md) § 10). Each
comes with its code. A defect is femkit's own code failing: an exception,
exit 1 ([`api.md`](api.md) § 4.3). A row marked (T), (H), (M8) or (M9) is not built
yet (plan § 4).

| refused | kind · code | names | what resolves it |
|---|---|---|---|
| an unknown key; a dimensional value without its unit | error · `unloadable`, the part's file not loading | the key | the schema's key; the value with its unit |
| a part's file stating another shape than femkit reads (§ 2) | error · `unloadable` | `schema` | the file in the shape femkit reads |
| a table of a tool's own options, in a mesh recipe or a study, named after no tool that takes them; in a study, a table of an engine's naming a place the engine has not; an entry of a place written for each group that is no group's table; a group's table in any other place (§ 5.1; [`mesh.md`](mesh.md) § 1) | error · `no-such-tool`; error · `no-such-place`; error · `group-needed`; error · `no-group-here` | the table's key | a tool that takes options, as the finding names them; a place the engine has; the entry in its group's table; the entries in the place's own table |
| a name in a study's `[validation] validations` that names no validation (H) | warning · `no-such-validation`: it makes no stage, holds nothing back, and is said whether the card is on or off | the name, at its key | one of the validations femkit declares, which the finding lists ([`validation.md`](validation.md) § 1) |
| a physics whose `meaning` states nothing for the dimension of the component a study pairs it with; an axisymmetric physics paired with a frame stating no axis of revolution | error · `no-meaning`; error · `no-axis` | the physics; the component's frame | a meaning for that dimension; `[frame.symmetry]` |
| a command's `--engine` naming an engine no definition declares | `UsageError` · `no-such-engine` | the name given | one engine of those declared |
| `result compare` naming one engine twice | `UsageError` · `same-engine` | `--engine` | two engines |
| `study prep --engine` with an engine that has no route to the study's mesh, such as a component's own mesh in an engine that leaves out its route from one | `Refused` · `has-findings`, carrying the error `no-input` | the study's `mesh` | an engine whose route realises it, as `study list` shows them |
| a study holding a second step, while one step a study is all that is built | error · `not-built` | the step | one step |
| a step whose `kind` its formulation does not support | error · `unsupported-kind` | `steps.<s>.kind` | one of the step kinds the formulation supports |
| a step taking from one that is not another of the study's; a quantity its formulation does not derive; steps taking from each other in a circle (§ 4.5) | error · `no-such-step`; error · `no-such-quantity`; error · `step-circle` | `steps.<s>.takes_from` | another of the study's steps; a quantity the formulation derives; no circle |
| a package femkit's recipe declares or pins, in the project's `[packages]` (§ 2) | warning · `package-held` for its name alone; error with a version | the entry | the entry removed |
| a zip module of the project's named as a module a run already holds: one of Python's standard library, `project` or `femkit` (§ 2) | error · `reserved-name` | the zip | another name |
| a step naming a physics by a name a step's own entries take ([`translation.md`](translation.md) § 4); a definition bearing a name femkit gives under `defs`, such as `frame` or `mesh` ([`translation.md`](translation.md) §§ 4, 9); a translator of the project's giving a form of a type femkit declares, such as `form/nodes` ([`workflow.md`](workflow.md) § 2.4) | error · `reserved-name` | the step's `physics`; the definition, `definitions.<name>`; the translator's `gives` | another name for the physics; another name for the definition; another type for the form |
| prepping a study while a part it uses, an observables part that reads it, or a translator of the project's that serves it, has an error. The study meanwhile reads *needs attention*, naming the part, and offers no prep (§§ 5.1, 5.2; [`workflow.md`](workflow.md) § 2.4) | `Refused` · `has-findings` | the part | the part's file, as its finding says |
| prepping a study while a part it uses, or any observables part, does not load: an observables part names the studies it reads in its own file, so femkit cannot tell which study one it cannot read would serve. The study meanwhile reads *needs attention* too (§§ 5.1, 5.2) | `UsageError` · `unloadable`, the door's one refusal ([`projects.md`](projects.md) § 6) | the part | the part's file |
| a study an observables part reads that states no `[observe]` | error · `resource-unstated`, found by `project check` | the study, naming the part | `[observe.resources]`, stated (§ 5.1) |
| a group a physics, a recipe or a study's table of an engine's own options names that the paired component does not promise; one a script reads, under any table, that the component of a study it reads does not promise | error · `not-promised` | the group; for a script, its line | the group promised, or another pairing |
| a condition or a source on a group of a level its kind does not stand on, as its formulation declares (§§ 4.3, 5.1) | error · `wrong-level` | the physics' key naming the group, once, naming each study where it is wrong with its component, where the kind stands and what the group is | a group the component promises at a level the kind stands on |
| an element family that builds another function space than the unknown of a formulation the study's steps solve (§ 6.4) | error · `wrong-element` | the study's `numerics.element.family` | a family that builds that space |
| an observables part naming a study the project lacks; an observable whose function `observe.py` lacks or takes other than one argument, or whose `type` or `unit` a typed value could not have; an import `observe.py` may not make; two parts reading one study that name one observable alike | error · `no-such-part`, `no-such-function`, `takes-arguments`, `bad-unit`, `bad-import`, `observable-twice` | the part's key; the later part's observable; for an import, the script's line | the study, the function, another name, as the finding names them |
| a read of `defs`, in any script, that names nothing: none of the project's definitions, as `defs.<name>` or `defs.frame.<name>`; or another name that names nothing in a study the script reads, such as a material no case of it records, or a condition or a source its physics does not hold; each naming every such study ([`translation.md`](translation.md) § 9) | error · `no-such-definition`, `no-such-name` | the script's line | the definition; a name the table holds |
| a name a script reads where it cannot read it, such as a length read as `defs.<name>` or `defs.engine` read in a geometry script; a use of `defs` that is no chain of names written out, such as `getattr(defs, name)` or another name for the module ([`translation.md`](translation.md) § 9) | error · `read-not-here`, `defs-not-a-chain` | the script's line | the script where the name can be read, and for a length `defs.frame.<name>`; a chain of names written out |
| an import a geometry script may not make ([`geometry.md`](geometry.md) § 2) | error · `bad-import` | the script's line | the module's package in the project's `[packages]`, or in the environment's definition |
| a standard form an observable or a translator of the project's takes that no chain of translators reaches from `form/nodes`, which every engine's read gives: no read and no translator gives it, or the translator that gives it takes a form not reached in turn ([`workflow.md`](workflow.md) § 2.4) | error · `no-such-form`, found by `project check`, one for each key naming every such form there | the observable's `takes.forms`; the translator's `takes` | for a misspelt form, the key's list with each put right where each has a reached form near it, else the reached forms; for a form a translator gives, nothing: its chain is cut above it; nor for any while a translator of the project's does not load, which may give it |
| a translator's `translate.py` holding no function `translate`, or one taking other than one argument, `source` ([`workflow.md`](workflow.md) § 2.4) | error · `no-such-function`, `takes-arguments`, found by `project check` | the script, at the function's line | a function `translate(source)` |
| two translators of the project's giving one standard form: every chain starts at `form/nodes`, so they are two chains to it ([`workflow.md`](workflow.md) § 2.4) | error · `chain-twice`, found by `project check` | the later translator's `gives` | one translator giving the form |
| a translator's `translate` returning what its form's declaration does not hold, or a value that is not finite, or what the form's check or the store cannot read or write; raising; or running past its time limit, when its translate stage runs ([`workflow.md`](workflow.md) § 2.4) | its run `failed`, its check's reason; no set's form written | the translator and the case | the function, or the form's declaration |
| an observable's function returning what is not a finite number of its declared type, or an array with a coordinate its declaration does not name; raising; or running past its time limit, when its observe stage runs | its run `failed`, its check's reason | the observable and the case; for a coordinate, its name and the function's line | the function |
| a dimension two observables of one part name in two units: the later observable's `dims` gives it another unit than an earlier one gave it (§ 5.2) | error · `dimension-two-units`, found by `project check` | the part, at the later observable's `observables.<name>.dims.<dimension>`, naming the earlier observable and its unit | one unit for the dimension in the part: the earlier one's, the finding's right value |
| an observable's `dims` naming a dimension of the loop of a study its part reads (§ 5.2) | error · `dimension-of-loop`, found by `project check` | the part, at `observables.<name>.dims.<dimension>`, naming each such study | another name for the dimension |
| two observables of one part returned with different coordinates along one dimension, when its observe stage runs (§ 5.2) | its run `failed`, the one check's refusal recorded in `returned`, before anything is written | both observables, the dimension and the case | the functions, returning one set of coordinates for the dimension |
| a file of the one store missing what its `schema` promises: a variable's `units` or `declared_unit`, a value's `long_name` or `declared_type`, a dimension of an observable with no coordinate along it (§ 3). In `result compare`, also a side's mesh report, or its observe run's record of what it took, not there or not reading (§ 11.1) | warning · `unreadable`, as a stage's record that does not read is ([`workflow.md`](workflow.md) § 4): for a case's observables, on its observe stage's row of `result show`, and of `result compare` where that stage is named with it (§ 11.1), its sentence the reader's reason; for a side's mesh report, on that side's row of `result compare`'s solves, its mesh none; for a study's kept values, they are not kept, `not-kept`, and prep computes them again | the observe stage, by its address, naming the file and what it lacks; for kept values, the study | none: femkit's writer, its own |
| an open problem without `radiation`, or a radiation boundary without a truncation in the study's `[solve]` | error · `no-radiation`, `no-truncation` (M9) | the group | a `radiation` entry, a truncation |
| a material property without source, convention or range; a case outside a property's range | error · `no-source`, `out-of-range` | the material and property | the missing field; a case inside the range |
| a formulation, condition, source or truncation kind not declared | error · `no-such-formulation`, `no-such-kind` | the ID and the declared ones | a declared kind |
| a row of an engine's map no benchmark exercises | `DefinitionError` · `definition-invalid`, when the definitions load (T) | the row | a benchmark that exercises it |
| a convention the formulation requires, left unchosen | error · `no-convention` (M9) | the convention | `conventions` |
| an axis varying anything but a definition written as its value, a mesh recipe's value, numerics or a material dataset | error · `bad-axis` | the axis | a definition |
| an axis's unit missing where what it varies has a dimension, one that does not read or is of another dimension, or one stated where what it varies has none | error · `bad-axis-unit` | the axis's `unit` | the unit what it varies is written in |
| a value a script reads under `defs` that no single number stands for at a case: a definition that is neither a whole number, nor a real, nor a complex one; one material with two values of a property in the case; two materials of the study sharing their own name; a material's property the match resolves no single value of ([`translation.md`](translation.md) § 9) — an array comes with plan § 4, T, slice 4 | `Refused` · `no-single-value`, at prep, naming the chain it reads | the script, such as `observables:<o>@observe.py` | `project check`; the definition written as one number; one value of the material in the case; one name for each material |
| an axis's value its target refuses: a text where a number belongs, a dataset its material does not hold | error · `bad-axis-value` | the axis's `values` | a number; for a dataset, the datasets its material holds |
| a group stepping together that names an address no axis of the study has, an axis in two groups, or axes holding different numbers of values | error · `together-unknown`, `together-twice`, `together-lengths` | the group, `together.<name>` | an axis's address; one group; as many values each |
| an `unsupported` line no customization covers, at prep: a line whose row says so ([`translation.md`](translation.md) § 5). It is not refused: the solves it concerns are held back, `held_back`, every other stage is written, and prep exits 0 (§ 7) | warning of prep's plan · `match-open`, one per such line | the line's origin, naming its row's reason and each solve it holds back | the held-back solve's next steps ([`jobs.md`](jobs.md) § 5.5) |
| a value varying in space in a form its field does not accept; a field's formula its grammar refuses ([`core.md`](core.md) § 11.1) or naming a coordinate the frame lacks; an array over a dimension that is no coordinate of the frame, or of another dimension than the field's; a file whose SHA-256 differs (§ 3) | error · `form-not-accepted`, `formula-refused`, `data-invalid`, `digest-differs` (T) | the field's key | a form the field accepts; the formula's term; the array's dimensions or unit; the digest the file has now |
| an input femkit rendered from a form, in which the check does not find a line femkit's list holds, or which lacks an entry the engine's definition says every input states, or holds one it says none states (§ 9.1) | defect, exit 1 | each line missing or entry wrong, and the solve | none: femkit's renderer, a finalizer, an input writer or an engine's definition, femkit's own |
| two groups a converter keeps sharing a piece at a level its `keeps_shared` leaves out, found by its check once it made the engine's mesh, whether or not a study uses them ([`geometry.md`](geometry.md) § 5.1) | its run `failed`, its check's reason · `shared-not-kept`, in `checked.json` | both groups, the piece's level and the tool | an engine whose route keeps such a piece, as [`geometry.md`](geometry.md) § 5.1's table and the manual's chapter 7 say; or groups that share no piece |
| two groups that give one piece two values at a set: each fixing the unknown, on a piece both cover, a piece they share or a face of a body one of them holds; or each a material whose property the formulation reads, on a body piece they share ([`geometry.md`](geometry.md) § 5.1) | its run `failed`, *stopped before the command*, the groups check's reason · `two-values`, in `before.json` | both groups, what they set, both values and the set | one value for both: one of them changed, or one group's statement removed |
| a piece of a body group, in which the formulation reads a property, that takes a material from no group and is held by none ([`geometry.md`](geometry.md) § 5.1; [`materials.md`](materials.md) § 6) | its run `failed`, *stopped before the command*, the groups check's reason · `unassigned`, in `before.json` | the body groups and the properties read | a material assigned to the body, or to a group that holds it |
| `formulation verify` with a benchmark's demo missing, out of date, changed, no demo of femkit's, or held by a job (§ 6.3) | `Refused` · `demo-not-current` (T) | each demo and its state | `project demos <template>`, for that demo; the job's `job cancel` |
| `formulation record` with a benchmark's demo not there or its study never prepped in the engine; with a benchmark's observe stages in the engine not all finished; with a benchmark's demo differing from what was placed (§ 6.3) | `Unstated` · `not-verified`; `Refused` · `benchmarks-unfinished`; `Refused` · `benchmark-changed` (T) | the formulation; each benchmark and its stages' state; each file changed or added | `formulation verify`; the benchmark's jobs launched; `project demos <template>`, whose plan replaces the demo, then `formulation verify` |
| a benchmark whose observable is outside its tolerance of its reference, at `formulation record`. It is not refused: the rows it exercises are left unproven, every other is recorded, the outcome's `ok()` is false, and it exits 1 (§ 6.3) | — (T) | the benchmark, the observable, its value, its reference and the tolerance | the engine's input writer, or the engine |
| a key with no row in an engine's map, or a row the load check refuses ([`translation.md`](translation.md) § 8) | `DefinitionError` · `definition-invalid`, when the definitions load | the file, the map key, the level and the choice | none: the engine's map, femkit's own |
| a customization: missing file, changed hash, undeclared point, engine version or interface outside its range, covering nothing, overriding a project's value without `physics = true`, a name outside the rule of § 8.2 | error · `customization-invalid` (M8) | the customization and the reason | the file, the range, the declaration |
| a comparison of results that do not solve the same stated problem | `Refused` · `not-comparable` (T) | the difference | — |
| a case one of the two engines compared has not solved. It is not refused: each of its observe stages there is named with its state, as § 11.1 says, and the others are compared | — | the case | that engine's solve of the case |
| a case's geometry missing a group its contract promises, or one of another dimension | its geometry run `failed`, its check's reason | the axis point and the group | a script that keeps its promise at every point |
| a dispersion model not on the list; a dataset varying with a variable the step does not supply | `Refused` · `not-a-form`; error · `dataset-varies` | the model; the dataset | a listed model; a dataset for the formulation |
