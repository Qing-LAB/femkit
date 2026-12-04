# Models — one calculation, described once, solved in a chosen environment

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** how a calculation is described without reference to any
engine: its definitions, its physics, its studies, its observables and its
analyses. It also decides how a study's cases are made, and how a case is
matched against the declared abilities of the engine chosen to solve it,
with every limitation shown. It decides how abilities are proven, and how a
person covers a line the engine cannot take and adds their own steps. It
decides how a case is prepared and handed to a job, how a case's
observables are computed after its solve, and how results are analysed. A
project's tree, its parts and the one door are [`projects.md`](projects.md)'s.
The geometry, its contract and its meshes are [`geometry.md`](geometry.md)'s.
Materials are [`materials.md`](materials.md)'s. The reasons are
[ADR 0008](../decisions/0008-one-model-declared-abilities.md), ADRs
[0011](../decisions/0011-project-structure.md)–[0014](../decisions/0014-materials.md)
and [0025](../decisions/0025-one-engine-per-study-observables-after.md).

## The short version

| rule | § |
|---|---|
| A person describes **physics**: definitions, a formulation, and conditions and sources on named groups. They never write solver input. A **study** asks the questions and names no engine. The engine that solves it is chosen when it is solved, with `study prep --engine`, and one engine solves a run. Every other step runs in an environment of its own | 3, 5 |
| A project's parts, their files, and the one door they are read and written through are [`projects.md`](projects.md)'s. The geometry and its meshes are [`geometry.md`](geometry.md)'s. Materials are [`materials.md`](materials.md)'s | 2 |
| The physics a project may state is a closed list of **formulations**. Each is solver-neutral and has its benchmark set | 4 |
| Physics solved together, or in turn, are steps of one study, solved by one engine. Physics in **different engines are different studies**, one feeding another. That is not built until after M9 | 4.5 |
| An **observables part** reads studies after they solve: any study whose components promise the groups it takes. Each observable is a typed value, as a definition is: what it takes, its type and its unit. The person's function in `observe.py` computes it, in femkit's `postprocess` environment. **Analyses** compare and report across cases, studies and engines. The cross-engine check, which compares two engines' solves of one study, is one of them | 5.2, 10 |
| A **case** is the component, the physics, the materials' data, the mesh recipe, the numerics and one axis point. It holds nothing about an engine or an observable, so every engine solves the same cases. Each study's cases are its own, never shared with another study's. A case's ID is the hash of its content, canonical and unit-exact | 5.3 |
| Each **engine environment declares its abilities** as data. Matching a case gives a **match report**. For each element, it says how exactly the chosen engine's input writer expresses it, and whether that is proven | 6 |
| An ability counts only once benchmark runs have **proven** it in that environment. A benchmark is an easy problem whose exact answer is known, and each engine's result is held to that answer within an accuracy tolerance. The proof is recorded beside the environment, keyed to everything it rests on. femkit fits no convergence rate | 4.3, 6.3 |
| Nothing is approximated silently. A line that is `approximated` or `unproven` is written, and the solve's preview says so. An element the engine cannot take holds back the solves it concerns, until a **customization** or another engine takes it. That comes with T; until then such an element refuses `study prep` (§ 7). A customization is stated under the engine's name in the study's `[solve]`, as `[solve.<engine>]` | 7, 8 |
| A **mesh recipe** is an engine-neutral description. The engine chosen to solve realises it by its **plan**: its meshers and conversions, each in its own environment. Elmer's plan is Gmsh's meshing, then ElmerGrid's conversion; NGSolve's is Netgen. Each engine's meshes are its own. The block that makes an engine's mesh writes a report of each group's regions as the engine names them. A recipe key the plan does not honour exactly is a match line. A mesh the plan cannot make refuses the prep, at the study's `mesh` | 5.1, 6.5, 9.2 |
| A **value varying in space** is either a field's formula in the part, in femkit's one small grammar, or data over the coordinates. femkit checks it, and each engine's input writer writes it in the engine's own form. Data is interpolated, so it is `approximated` | 3 |
| `study prep` writes **the solve's stage** with every other stage. The solve takes the engine's mesh at its launch. femkit hands the engine's **input writer** each value converted into the engine's units, with its origin. The writer returns the **form** of its input: it spells each value and names each group by its name. femkit renders the form as text in prep's plan, with each value's provenance in it, and **checks** the text against its own list of every line it wrote. Prep's **preview** is the review. A solve is held back while a line of its case is `unsupported` and no customization covers it. That comes with T; until then such a line refuses `study prep` (§ 7). Otherwise the solve is in one of the stage table's states | 9 |
| A case's observables are computed **after each engine's solve of it**, in a stage of their own, by the person's script. The script is handed one object, `case`: the finished solve run, its values, its groups as built, its study and its engine. What the engine writes, and what the script reads of it, are theirs. femkit reads only a solve's log and status, and checks what each function returns. A solve depends on nothing observed. Every result says how faithful it is. Comparisons show fidelity, pair two engines' solves of one case, and refuse what does not solve the same stated problem | 10 |
| The project is also a **graph**, derived from its parts and addressed in one grammar. A surface renders it. A surface writes a part only as the person typed it in the page's text editor | 11 |

## 1. The chain

```mermaid
flowchart LR
    P["project.toml<br/>definitions"] --> C
    C["component<br/>geometry script + contract ·<br/>materials assigned"] --> X
    PH["physics"] --> X
    MR["mesh recipe"] --> X
    S["study<br/>steps, numerics, axes"] --> X["study prep:<br/>definitions, cases"]
    X --> K["case<br/>component + physics + materials'<br/>data + recipe + numerics + point"]
    K --> F["case match<br/>against the chosen engine's<br/>declared abilities and proofs"]
    F --> R{"a line the engine<br/>cannot take?"}
    R -->|"yes: customize,<br/>or another engine"| S
    R -->|no| Q["study prep: the solve's stage<br/>the input's form rendered<br/>and checked"]
    Q --> J["study prep's preview: the review;<br/>job launch (jobs.md)"]
    S --> OB["observables part<br/>the studies it reads ·<br/>observe.py"]
    J --> E["observe, per case and set:<br/>the solution through<br/>the part's functions"]
    OB --> E
    E --> A["analyses<br/>comparisons — the cross-engine<br/>check"]
```

A person writes these files:

- the project's definitions;
- a component: its geometry script, the groups it promises, and which
  material fills each group;
- physics;
- mesh recipes;
- one or more studies;
- the observables parts that read them.

No file names an engine. The engine that solves a study is chosen when it is
solved, with `study prep <study> --engine <engine>`, and it may be switched
at any time.

`study prep` writes the study's cases. `case match` matches a case against
what the chosen engine declares it can do, and has proven it can do. It
lists every element of the case with its status. An element the engine
cannot take holds that case's solve back, until a customization or another
engine takes it. Until T builds this, such an element refuses `study prep`
(§ 7).

`study prep` writes each case's solve stage with every other stage of the
study. For each solve, it:

- has the engine's input writer fill the form of its input;
- renders the input from the form, and checks it;
- applies the customizations;
- writes the job request.

Its preview shows the person what will run before it runs
([`jobs.md`](jobs.md)). The solve takes the engine's mesh when it is
launched, once the engine's meshing stages have run.

After a case is solved, and once the person launches it, each observables
part that reads its study computes its observables from the solution, in a
stage of its own. Analyses compare them.

## 2. The project

A project's tree is [`projects.md`](projects.md) § 2's: every folder and
file, its writer, the door that reads it, and whether it moves with the
project. This contract adds the following.

- **One writer each.** femkit renders a solve's input from its engine's
  input writer's form. That input is evidence of what the writer wrote, and
  it is never edited. Each file lies at the top of the solve's calculation
  folder, under the name the form gives it. Its SHA-256 is in the solve's
  `stage.json` (§ 9.4). A file of the folder that differs from what its
  preparation recorded makes the folder `stale` (§ 9.5), and the job
  refuses it ([`jobs.md`](jobs.md)). What a person wants changed is a
  customization (§ 8). Its engine's finalizers apply it into files of their
  own. Customizations come with M8.
- **Cases and preparations belong to their study.** Each study's cases are
  its own, in its own folder, `cases/<study>/<id>/case.json`. femkit never
  shares a case between studies. Every engine solves the same cases, from
  the study's geometries, in the study's run folders, `runs/<study>/`. Each
  engine's meshes, its solves, and what is observed of them are its own,
  keyed by the engine ([`projects.md`](projects.md) § 2;
  [`workflow.md`](workflow.md) § 4; [`jobs.md`](jobs.md) § 1). Results are
  compared only by an analysis the person writes (§ 10.2).
- **Intent is never read back from input.** Prepared input is evidence,
  never the source of intent ([`../design.md`](../design.md), scientific
  data).
- **Every file carries its shape.** A JSON file femkit writes carries
  `schema`, an integer raised when its shape changes. These files are:
  - `case.json`;
  - a stage's `stage.json`, with a solve's preparation in it (§ 9.4);
  - the documents of the geometry and mesh stages: the geometry's record,
    a mesh's region map and an engine's mesh report;
  - the proof record (§ 6.3);
  - the script's inputs ([`geometry.md`](geometry.md) § 2).

  Every part's file the person writes states it too, as its first key,
  `schema`. It is the number of its part kind's shape:

  - `schema = 3` for a study and a mesh recipe;
  - `schema = 2` for an observables part;
  - `schema = 1` for every other kind.

  A file stating another number does not load. It gets the finding every
  file that does not match its schema gets, at `schema`, naming the number
  femkit reads. femkit never rewrites the file.
- **The packages its scripts need travel with it.** The project file lists,
  in `packages`, the conda packages its scripts import beyond what femkit's
  environment holds. It lists them under the name of the environment that
  takes them:

  - `[postprocess] packages`, for its observables scripts, and, with T,
    its own output translators;
  - `[gmsh] packages`, for its component (geometry) scripts.

  These tables are the one place that says which environments take a
  project's packages: each is named after the environment those scripts run
  in. The project file's schema declares them (`models/project.py`,
  `tables`). `schema check` holds each to be named after a tool environment
  that a stage kind runs the person's scripts in, and each such environment
  to have one ([`definitions.md`](definitions.md) § 2.3). An environment
  takes what the projects list under its name, less what femkit's recipe
  holds (below). A plain entry is a conda
  package's name, and its module has the same name. Where the name it is
  imported by differs, the entry is a table that states it:
  `packages = ["pint", { conda = "scikit-image", module = "skimage" }]`. So
  a project copied to another machine says what its scripts need and what
  they import.

  - **A package femkit's recipe declares or pins is held.** An entry naming
    one is a finding at it, `package-held`. It is a warning for the bare
    name, which femkit already provides, and an error with a version. Such
    an entry is never delivered, so no project changes what femkit's
    environment holds.
  - **Each machine installs them** into the environment that takes them.
    `env install postprocess` installs femkit's set and every package that
    any project under the projects root lists under `[postprocess]`.
    `env install gmsh` does the same with `[gmsh]`
    ([`envs.md`](envs.md) §§ 1–2).
  - `observe.py`'s imports are checked against the environment's modules
    and its own project's packages, before any solve (§ 5.2).
  - A stage's identity holds no project's packages: they are how its
    environment is installed, never what the stage is made from. So no
    package makes a stage anew ([`workflow.md`](workflow.md) § 4;
    [ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).
  - A proof never rests on them (§ 6.3).

  No other environment takes a project's packages. A solver's environment,
  and `model_prep`, where `definitions.py` runs, stay as femkit ships them.
  How they are installed is [`definitions.md`](definitions.md) § 4.7.
- **A case is named by its content**, its ID (§ 5.3), within its study.
  `{value = 500, unit = "nm"}` and `{value = 0.5, unit = "µm"}` give the
  same ID. Renaming a group or a material changes the case and its ID. The
  old preparations then become `orphaned`, and they keep their runs.
- **Benchmarks** (§ 4, § 6.3) are femkit's project templates
  ([`projects.md`](projects.md) § 7) that a formulation names. Each holds
  its materials as its own, so a proof never depends on a person's library.
  They are run where the person finds every template: in its demo,
  `demos/<template>` under the projects root. That is one place, and the
  person's choice ([`projects.md`](projects.md) §§ 1, 7;
  [ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md) decision
  5). The templates themselves stay inside femkit's package, and are never
  edited. A benchmark names its template. Where the template holds more
  than one study, the benchmark also names the study it solves (§ 4.3).
  What a benchmark's reference rests on is a definition of its template:
  the layered capacitor's interface position is `interface` in its project
  file. So a test computes the reference from the template itself.

## 3. Definitions and physics

**Definitions** ([ADR 0021](../decisions/0021-definitions.md)).
`project.toml`'s `[definitions]` holds each shared value by its name. Its
address is `project:definitions.<name>` ([`projects.md`](projects.md) § 5).
Each is a table of these keys:

- `type`: the number's type, `int`, `float` (a 64-bit double) or `complex`;
- `unit`: any unit of femkit's table, or a product of them, such as
  `"nm"`, `"F/m"` or `"C^2/(N m^2)"`; or `"1"` for a dimensionless value.
  It is never left out, and an `int` takes `"1"` alone;
- exactly one of `value` and `function`. `value` is a number of its type,
  a complex one written `[real, imaginary]`. `function` is the name of the
  function in the project's `definitions.py` that computes it
  ([`projects.md`](projects.md) § 2).

A written value is read exactly. A computed one is recorded as its function
returned it:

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

- **`project.definitions` is femkit's.** It is built in memory at each
  call, and it is never a file of the project. It holds every definition as
  a plain number of its type, in SI, an angle in degrees, as
  [`core.md`](core.md) § 11 converts it. The computed ones come in the
  order their reads of `defs.<name>` give. A function takes no arguments,
  reads each definition as `defs.<name>`, and returns a plain number of its
  definition's type, in SI. The person's code never converts a unit. With
  the map (plan § 4, T, "The map"), every script of the person's reads its
  values this one way, as `project.definitions`
  ([`translation.md`](translation.md) § 9).
- **Checked before anything runs.** Each of these is a finding at the
  definition or at the line:
  - a definition with both or neither of `value` and `function`;
  - a value not of its type. An `int` holds a whole number. A `float` may
    be written `10`, and is a double;
  - a unit outside the table;
  - a `defs.<name>` naming no definition;
  - a circle of definitions;
  - a function the file lacks;
  - an import of anything but `project.definitions`, `math`, `cmath` and
    the modules `model_prep`'s definition declares it provides: numpy,
    scipy, netCDF4, and xarray, for a definition that is an array
    ([`definitions.md`](definitions.md) § 4). That definition is the one
    list of them;
  - anything at the file's top level but imports and functions.

  The file is read without running it, by the one static reader of a file
  of the person's functions. That reader is told the signature each
  function must have: here, no argument ([`framework.md`](framework.md)
  § 5).

  **When it runs**, each of these is a finding at the file and the line: a
  result that is not a finite number of its declared type, an exception,
  and a call past the time limit. A definition's dimension is the person's
  promise, written as its unit.
- **No physical quantity is written as text** in the parts or the
  materials: not a recipe's size, nor a condition's value. A quantity is
  written as `{value, unit}`, its number's type the field's own, or as the
  name of a definition. Only a typed value (next) carries `type`. A job's
  resources keep the scheduler's spellings ([`jobs.md`](jobs.md) § 2). The
  one text that is an expression is a field's formula. It is the form of a
  value varying in space, never a material's dispersion model. Its
  quantities are the definitions it names, each by its name (below). No
  string is evaluated as Python.
- **One typed value**, a definition's and an observable's (§ 5.2) alike. It
  has a `type`, the type of its numbers, and a `unit`, as above. It is one
  number, or an array with named dimensions and coordinates, as an xarray
  DataArray holds it, over the case's own dimensions. Examples are a
  profile along a line and a map on a plane, which an observable declares
  with `dims` (§ 5.2).
  - A spectrum is an observable over its case's loop. femkit adds the
    loop's dimensions to what the function returns at each set (§§ 5.1,
    10.1). This is not built yet (plan § 4, checklist item 14b).
  - A function computing a typed value returns a plain number of its type,
    or a DataArray of it, in SI, its coordinates too. Its declared unit
    states its dimension, which is the person's promise, and shows it
    ([ADR 0021](../decisions/0021-definitions.md) decision 4).
  - One check holds what a function returns to its declaration: its type,
    its dimensions by name, a coordinate for each, and every value finite.
    It runs before anything is written. No check reads a value's
    dimension.
  - A definition may be an array. It declares its `dims`, as an observable
    does: each named dimension with its coordinate's unit. Its function
    returns a DataArray over exactly them, built with xarray, which
    `model_prep` provides. The same check holds it. A definition over the
    coordinates has the dimensions `x`, `y` and, in 3-D, `z`, each a
    length:

    ```toml
    [definitions.rho_grid]
    type = "float"
    function = "rho_grid"
    unit = "C/m^3"
    dims = { x = "m", y = "m" }
    ```

    A field that accepts data may cite it (below). Where else an array may
    be cited is not settled (plan § 4, T): in a geometry's inputs, in a
    field that takes no data, or on an axis. There a definition is one
    number.
- **One store for every declared output femkit keeps.** These outputs are
  a study's computed definitions, each case's observables (§ 10.1) and
  what each output translator gives ([`workflow.md`](workflow.md) § 2.4).
  The store is netCDF, through one door ([`framework.md`](framework.md)
  § 5).
  - It has one writer, through xarray, inside the environment that
    computed the values.
  - It has one reader in the control process, `persist.read_record`
    ([`core.md`](core.md) § 4), through netCDF4, which needs no xarray.
  - Any tool opens the file (`xarray.open_dataset`).
  - The reader holds the one lock around the netCDF-C library
    ([`core.md`](core.md) § 4). The writer holds none: it runs in a process
    of its own, with one thread.

  The file's metadata is in the file, by the CF conventions, never in a
  file beside it. So the numbers and their description cannot drift apart:
  - Each variable carries its `units`, the SI unit its values are in, and
    its `declared_unit`. Its description is its `long_name`: the comment
    above its table, else its name. It carries its declared type and its
    dimensions, and each coordinate carries its `units`.
  - The file carries its `schema`, which the reader checks.
  - The file carries its provenance as global attributes. They say what it
    applies to: the study, and, for a case's results, the case's point, the
    engine, the environment and the run. The case's point is its values of
    the axes that make cases, never its ID, which its loop changes
    (§ 5.3); until checklist item 14b they name the case's ID (plan § 4,
    T). They also hold the SHA-256 of the script that computed it
    ([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
    decision 6).
- **The functions run** in `model_prep`, a default environment femkit
  declares. It holds numpy, scipy, the netCDF4 library and xarray. They run
  through femkit's own program in it, `femkit/engines/person/definitions.py`.
  That program:
  - builds `project.definitions` for each set of constants;
  - calls the functions in their order, in one process for the file;
  - holds each result by the one check of a typed value;
  - writes their values through the one store's writer;
  - does all this within the time limit its entry in `programs.toml`
    declares.

  An axis sweeps a constant, never a computed definition. Each case records
  the values it got. That record is the one source of a case's values, a
  geometry script's included. An axis's values may be computed too, by a
  function of `definitions.py` that the axis's `function` names (§ 5.1).
  That function runs the same way, from the constants as written, before
  any point is formed. This is not built yet (plan § 4, checklist item
  14b).
- **Where they run.** This is the second exception to § 8.4, beside the
  geometry script ([ADR 0022](../decisions/0022-one-prep-step.md)).
  - They run in `project check`, which computes and validates them and
    writes nothing. There, each of these is a finding at the definition's
    key, or at the axis's `function`, with its file and line said: a
    function that fails, a result not of its type, and a call past the time
    limit.
  - They also run in `study prep`'s definitions step, in its plan, its
    preview included. That step keeps their values for its study.
  - They never run when a file is saved.
  - A plan runs them once, cached in femkit's cache by what they rest on
    ([`api.md`](api.md) § 3).

  Every other reader takes a computed value from the kept values, where
  those are in sync: `study flow`, `case list`, `study list` and a save's
  impact. Otherwise the stages that rest on the value have no identity yet,
  and are not drawn. One finding, `not-kept`, says they wait for
  `study prep` ([`workflow.md`](workflow.md) § 3).

  `project check` computes the constants as written, as one set. Prep
  computes every point of the study's cases and every set of their loops
  (§ 5.1). A project with no computed definition keeps no file and needs no
  `model_prep`. Each case records the values it got as its resolved content
  (§ 5.3), with no field of its own. A finding about `definitions.py` is
  the project's, with the file and the line.
- **The kept values** are one file per study,
  `computed/<study>/definitions.nc`, of the one store (above). Prep writes
  it whole. It holds:
  - the values, along one dimension, `entry`. There is one entry per
    distinct set of the constants that the study's cases and their loops
    give. The dimension is named `point` until checklist item 14b. Each
    constant is a variable. Each computed definition is a variable of its
    declared type, a complex one by netCDF4's complex convention. Every
    value is in SI, with its metadata;
  - what the values rest on: the study they are kept for; the SHA-256 of
    `definitions.py`, the script that computed them, said once; and the
    SHA-256 of the `[definitions]` table. Every reader compares these
    before using the file. A mismatch is stale, and a stale file is never
    used silently. So the values are computed again only when the
    definitions change (the person, 2026-12-04: "kept values recompute
    only when definitions change");
  - their provenance, for the person reading the file: the environment
    that computed them, `model_prep`, with its install fingerprint; and
    when they were computed, `date_created` (the name the ACDD conventions
    give it), a moment as `core/clock.py` writes it. None of it is ever
    compared, and nothing rests on it. So a rebuilt `model_prep` leaves
    the values in sync, and values computed earlier and kept in femkit's
    cache are as much in sync as new ones. What is compared, prep's basis,
    is their one digest, `kept_digest`, of their values and what they rest
    on.

  The conversion of each value is [`core.md`](core.md) § 11's.

**A physics** is one file of the project, `physics/<p>.toml`. It states its
parts on named groups. It never names a component, so it serves every
component whose contract promises the groups it names
([`geometry.md`](geometry.md) § 3):

| part | holds | rule |
|---|---|---|
| `formulation` | One formulation family (§ 4) | The family supports the step kind each study asks of it |
| `meaning` | For each dimension of the components it serves, keyed by the dimension: what that dimension means for the formulation (§ 4). In 2-D, that is per unit depth or axisymmetric, or TE or TM | It is chosen, never assumed. A study pairing it with a component of a dimension it does not state is a finding. So one physics serves a 3-D and a 2-D component by stating both |
| `conventions` | What the formulation requires to be chosen. For a frequency-domain problem, that is `phasor` (`"exp(-iwt)"` or `"exp(+iwt)"`: the sign s of [`electromagnetics.md`](../science/electromagnetics.md)) and `amplitude` (`"peak"` or `"rms"`) | Never defaulted |
| `conditions` | Keyed by the group: a condition of a kind the formulation allows, on any group the component promises. Examples are a held potential, an insulating face, and `interface` (continuity, stated) on a face between two materials. A condition of a face kind may stand on any face: an outer face, or a face between two bodies. What each kind means there is its formulation's science document's to say: for electrostatics, [`electrostatics.md`](../science/electrostatics.md) § 3. Each condition states its `kind` and the parameters its kind lists (`value`) | femkit writes each condition stated, and no other. A natural condition is stated, never implied. The group's dimension says where the engine's input puts it ([`geometry.md`](geometry.md) § 7) |
| `radiation` | For an open problem: the groups through which waves leave to infinity, and the material beyond them | How the domain is truncated there is each engine's choice, under its name in the study's `[solve]` (§ 5.1) |
| `sources` | Each source, by its name. It states its `kind`, one the formulation allows, and the group it is `on`. It also states every parameter the formulation lists for it. For a plane wave, these are total or scattered field, amplitude, polarization, direction, the background medium and the phase reference point | — |

Which material fills each group is the component's, never a physics'
([`materials.md`](materials.md) § 5). Every physics a component is paired
with uses it.

- **Units.** Every dimensional value is written in the one quantity form
  ([`core.md`](core.md) § 11): `{value = 1, unit = "nm"}`, or a
  definition's name. A value computed from others is a function in
  `definitions.py`. A physics and a mesh recipe serve any component. So a
  coordinate in them is a length with its unit, measured from the origin of
  the component a study pairs it with. Only the geometry script's own
  numbers are bare, in its contract's unit ([`geometry.md`](geometry.md)
  § 3).

  Internally, each quantity has a canonical unit: SI, and degrees for
  angles, so that a written angle stays exact. It is held as an exact
  rational (§ 5.3). femkit converts each value into the units an engine's
  definition declares before the engine's input writer is handed it, so no
  engine converts one (§ 9.1). Conversion for display happens only at a
  surface, in the study's display units. Unknown keys are refused. The
  grammar, the unit table and the canonical units are
  [`core.md`](core.md) § 11's.
- **A value varying in space**, such as a source's density or a boundary's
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
    evaluates it, neither itself nor as Python. Each engine's input writer
    writes it in its engine's own form: Elmer's MATC expression, NGSolve's
    CoefficientFunction (§ 9.1);
  - **data**: an array over the coordinates, with its unit. It is one of
    two things:
    - a definition whose function in `definitions.py` returns a DataArray
      whose dimensions are each a coordinate, one or several of `x`, `y`
      and, in 3-D, `z`. It is cited by its name, as any definition is;
    - a netCDF file the person brings into the project's `data/` folder
      ([`projects.md`](projects.md) § 2), `{data = "rho.nc", variable = "rho", sha256 = "…"}`.
      It is in the one store's form: the variable's `units`, and each
      coordinate a variable of its own with its `units` (§ 3, the one
      store).

    **Its units are stated, and the core converts.** femkit reads the
    variable's and each coordinate's `units` by the one reader. Beside the
    data, the input writer is handed the factors: one from the data's unit
    to the engine's, and one from each coordinate's unit to the engine's
    length unit. Each is a converted parameter with its origin, as every
    value is (§ 9.1). So no engine converts a unit of data either.

    The data reaches the input writer as a reference to its file: the
    person's file, or the study's kept values with its variable and the
    case's point. Each is copied into the solve's folder as an input, as
    what the person brings is ([`workflow.md`](workflow.md) § 5; § 9.1).
    The engine's reader may take data in another form than the file:
    Elmer's `DataToFieldSolver` reads a file of points `x y z value`. Then
    the data itself is handed too, read by the core's one netCDF reader,
    and the writer renders it into that form, as a file of its input. That
    file is the person's input, rendered as every other value of the case
    is. It is never a solver's output read.

    Each engine interpolates the data onto its mesh. So a line resting on
    it is `approximated`, never `exact` (§ 6.2). The input writer records
    the interpolation among the parameters its input states (§ 9.1).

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
  complex value. This is not built (plan § 4, T). Until then a field takes
  a constant alone.
- **Complex values follow the physics' convention.** A material's data is
  converted from its source's convention when prep makes a case
  ([`materials.md`](materials.md) § 6).
- `project check` applies every rule of this table and of the formulation,
  and each study's pairing ([`projects.md`](projects.md) § 3). It changes
  no file except a job's word, which any reader of a run writes once
  ([`jobs.md`](jobs.md) § 5.1).

The Laplace square is the template `laplace_square`
(`femkit/data/templates/laplace_square/`, [`projects.md`](projects.md)
§ 7). It is a square of side `side`. Its left side is held at 0 V, and its
right side at `bias`. Its top and bottom are insulating. It is filled with
the project's own `vacuum`. Its project file and its physics, in short:

```toml
# project.toml
schema = 1
description = "Laplace on a square: 0 V on the left, the bias on the right, insulated top and bottom"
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

Its component's contract is [`geometry.md`](geometry.md) § 3's. It has
`dimension = 2` and `unit = "m"`, and `side` is its one input. Its groups
are `domain = 2`, and `left`, `right` and `sides`, each `1`.
`[assign.domain]` names `material = "vacuum"`.

## 4. Formulations: families and step kinds

A formulation is one physical problem stated without reference to any
engine. It is cut in two, so the physics is written once, whatever is asked
of it:

- **a family**: the equations, their unknown, the properties they read, and
  the conditions and sources they allow. It is declared as data, one file
  per family, `femkit/data/formulations/<family>.toml`, with its science
  document. A physics names its family (§ 3).
- **a step kind**: the kind of calculation, such as a static field, a field
  at one frequency, the structure's resonances, or a field in time. It is
  declared as data in one list, `femkit/data/step_kinds.toml`. A study's
  step names a physics and a kind (§ 5.1), and the family must support that
  kind.

The person's decision: one physics file serves a frequency sweep and an
eigenvalue study of the same structure. A new kind of calculation is a new
step kind, never a copy of every physics file. Both lists are closed. What
is not declared is refused, naming what is.

### 4.1 The family tree

```mermaid
flowchart TB
    F["formulation family<br/>the equations · the unknown ·<br/>its science document"]
    F --> K["step kinds it supports<br/>stationary · frequency ·<br/>eigenvalues · transient"]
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
| `maxwell` | Maxwell's equations, time-harmonic | electric field **E**, in H(curl), in V/m | `frequency`; `eigenvalues` later | [`electromagnetics.md`](../science/electromagnetics.md) | not built (plan § 4, M9) |

A family is one physics. Several physics are joined by steps and couplings
(§ 4.5), never by a family of their own. Families to come are added to this
table as they are declared. None is named here before it is declared.

### 4.2 Step kinds — `femkit/data/step_kinds.toml`

| kind | the calculation | the variable it supplies | what it produces, for a later step | state |
|---|---|---|---|---|
| `stationary` | a field that does not change in time | none | the field | built, as electrostatics' one kind |
| `frequency` | a field oscillating at one frequency, the phasor of its convention | the frequency, or the vacuum wavelength, from a named definition | the field; absorbed power and the other derived quantities | not built (M9) |
| `eigenvalues` | the frequencies and fields the structure supports without a source | none; it finds them | each mode: its frequency and its field | not built; named for the tree |
| `transient` | a field in time | time | the field at each time | not built; named for the tree |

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

Each family states:

- the unknown, its function space and its unit: potential φ in H¹ (V),
  electric field **E** in H(curl) (V/m);
- the equation, with every symbol and unit defined near its first use, in
  its science document (`docs/science/`: `electrostatics.md` for
  `electrostatics`, [`electromagnetics.md`](../science/electromagnetics.md)
  for `maxwell`);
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
  forms beside a constant it accepts, `formula` and `data` (§ 3; not built,
  plan § 4, T). Each kind may stand on any group the component promises
  ([`geometry.md`](geometry.md) § 7);
- the conventions a physics must choose;
- the derived quantities it defines, such as **E**, **D**, energy density,
  Poynting flux and absorbed power, each in its science document;
- its **benchmark set**, per step kind it supports (§ 6.3). Its benchmarks
  are **easy problems whose exact answer is known**. Each is a project
  holding:
  - its study, which each engine solves on one stated, reasonable mesh. It
    states under each engine's name what that engine chooses (a
    truncation, say);
  - an observables part reading it;
  - its exact reference values.

  The problems are chosen so that each ability they prove is one an error
  would show in. They are held for **accuracy**: each engine's result must
  lie within the benchmark's tolerance of the exact answer. The
  tolerance's basis is in its science section. (The person, 2026-11-28:
  femkit guarantees accuracy on reasonable example designs. It never
  predicts, fits or manages a convergence rate, which is the engine's work
  and research; [ADR 0027](../decisions/0027-the-translation.md) decision
  17.)

  A solution that an engine's input writer reproduces, whatever it gets
  wrong, proves nothing. φ = x on a square is reproduced exactly by linear
  elements, and it does not depend on ε. So a set holds:
  - a layered capacitor, for interfaces and ε. The elements hold its exact
    solution, so only the solver's rounding remains;
  - an easy problem whose source is a field's formula (§ 3): a smooth field
    a reasonable mesh resolves, its exact answer known in closed form. It
    is held to that answer within its stated tolerance, on its stated mesh.
    This is the charged square (below);
  - the same problem with its source given as data. It is held to the
    exact answer within a tolerance that includes the interpolation's
    error;
  - for `maxwell` in the frequency kind: TE and TM cases in 2-D, a
    reflection benchmark for each truncation, and a lossy, open problem
    with a known answer. That last is scattering by a lossy sphere, against
    its series solution, its absorbed power positive. So a wrong phasor
    sign or truncation shows.

  A person who wants a convergence study writes a study with mesh sizes on
  an axis, and computes it in their own script. femkit runs it as any
  study.

Loading a formulation checks that each ability any environment declares for
it is exercised by at least one benchmark. An ability that is not could
never be proven, and is refused.

Here is `electrostatics` in its keys, in part. The whole file is
`femkit/data/formulations/electrostatics.toml`, and every key is in
[`../reference/definitions.md`](../reference/definitions.md).

- Each property, condition, source and derived quantity carries the one
  plain sentence a person reads beside it: a tooltip in the page, a hint in
  a finding, a line of the reference. A property's sentence is the property
  list's, with what the formulation adds.
- Each also carries the section of the science document that defines it.
  Loading refuses a section the document lacks.
- Abilities name its kinds from each environment's definition (§ 6.1).
- Its benchmark set is a table of its own here:

```toml
description = "the electrostatic potential: -div(eps grad phi) = rho"
kinds = ["stationary"]                           # the step kinds it supports (§ 4.2)
science = "docs/science/electrostatics.md"
unknown = { name = "potential", space = "H1", unit = "V" }
meanings = { 2 = ["per unit depth", "axisymmetric"], 3 = ["full"] }
conventions = []

[properties.relative_permittivity]               # a name of the property list (materials.md § 1)
note = "a real, positive number"                 # what this formulation adds to the list's sentence
section = "1-terms-and-symbols"
complex = false

[conditions.surface_charge]
description = "a free charge sits on the face (a conductor's surface, or a charged sheet); femkit writes the outgoing flux as -sigma"
section = "3-conditions-on-a-face"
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

[benchmarks.charged_square_formula]                       # with T (plan § 4, T)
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

- **`constants`**: each physical constant the equation uses, such as
  `vacuum_permittivity`. It is given to every engine as stated there, never
  as an engine's own value.
- **A benchmark** names one of femkit's project templates by its bare name
  (`project = "layered_capacitor"`, [`projects.md`](projects.md) § 7). The
  template holds its project file, its component with its geometry script,
  its materials, its physics, its study, and the observables parts that
  read it. The benchmark also states:
  - the kinds and properties it exercises;
  - a relative tolerance, whose basis is in its section of the science
    document;
  - the exact value each observable of those parts must reproduce within
    it: its accuracy.

  `schema check` loads each project. It refuses a project that
  `project check` faults. It refuses a reference that names no observable
  of those parts, or that is in another dimension than the observable's
  unit. Where a template holds more than one study, each benchmark of it
  names the `study` it solves. Where it holds one, the benchmark names
  none.
- **The charged square** is the template `charged_square`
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

  **Its tolerance's basis** was measured 2026-11-28 on that mesh (Gmsh
  4.15.2, 144 nodes, 246 triangles). The runs used ε = 1 in place of ε₀,
  since the problem is linear in it. The errors were:
  - Elmer 26.2, its source the MATC expression of § 6.1: −1.9e-2 V at
    (s/2, s/4), and −8.2e-3 V at (s/4, s/4). On a mesh of 0.05 m they are
    smaller, −3.9e-3 and −2.8e-3. So the error is the mesh's, and not a
    spelling's;
  - NGSolve 6.2.2606, its source a CoefficientFunction: −1.0e-2 V and
    −1.8e-3 V.

  The largest, 1.6e-2 relative, is held under 3e-2 with room. A misspelt
  formula, by contrast, moves the potential by tenths of a volt: a sign, a
  factor π², a sine for a cosine. NGSolve's figures were measured on Gmsh's
  mesh. NGSolve's plan meshes with Netgen ([`geometry.md`](geometry.md)
  § 8). So its accuracy on its own mesh of 0.1 m is measured again with the
  plan (plan § 4, T). The tolerance is held unless that measurement says
  otherwise.

  Given as data, NGSolve's `VoxelCoefficient` on the 101 × 101 grid gave
  −1.02e-2 V at (s/2, s/4). The interpolation added 1.2e-4 V, within the
  same tolerance. Elmer's reader of data is not run yet (§ 6.1). The data
  benchmarks hold it to the same tolerance once it is run, and to a wider
  one only on that measurement. Its section of the science document states
  this basis.

  A boundary's value given as a field's formula is exercised by no
  benchmark yet. So no engine declares that form, and no condition's
  `value` accepts it (the check of the abilities, above). The template, its
  benchmarks and its section are not built (plan § 4, T).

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
- **An engine** declares its abilities per family and step kind (§ 6.1).
  An engine that solves `maxwell` at a frequency, but not its eigenvalues,
  says so. A study asking an engine for what it does not declare is a match
  line in that engine.

### 4.5 Multiphysics: steps, couplings and studies

Several physics in one engine are solved in one study, whose steps one
engine solves together (§ 5.1). They are solved in one of two ways, each
declared as data:

- **In turn.** A study's steps are named, and each solves one physics. A
  step takes from another what that step produced, by its name, in its
  `takes_from`. It takes what the other step's kind declares it produces
  (§ 4.2), and what its own family declares it can accept. For example,
  the `thermal` step takes the `optics` step's absorbed power density from
  it, as its heat source. A step runs after every step it takes from. The
  order the file writes them in means nothing. femkit settles the order:
  each step after every step it takes from, and steps that take nothing
  from each other by their names' order. One function of the models
  domain, beside the check of each hand-off, gives it, built with a second
  step (plan § 4, M9). The order inside steps repeated in a circle is
  settled with repeated steps. (`takes` is used only for what an
  observable or an output translator takes.)

  ```toml
  [steps.optics]
  physics = "optics"                          # family maxwell
  kind = "frequency"

  [steps.thermal]
  physics = "thermal"                         # family heat
  kind = "stationary"
  takes_from = { heat_source = "optics.absorbed_power_density" }   # a step's name, then what its kind produces
  ```

  femkit checks each hand-off before anything runs. The step taken from
  exists, its kind produces the quantity, and the quantity's dimension is
  what the later family accepts. Steps that take from each other in a
  circle are refused, unless the study repeats them (next sentence). The
  later result may need to feed back, as when the temperature changes the
  metal's permittivity. Then the study repeats its steps in turn, until the
  change between two rounds is below the tolerance it states. It says how
  many rounds it allows. Once repeated steps are built, it also states the
  loop's method and its relaxation (plan § 4, after M9).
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
  holds every step, its physics and its couplings (§ 5.3).
- **How an engine runs them.** Each engine runs a study's steps its own
  way, from the same list: Elmer by a numbered solver section for each, in
  order; NGSolve by femkit's main loop, which solves each step by one call
  and feeds each step's fields to the steps that take them (§ 9.1;
  [ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)).
- **A step on a mesh of its own** is not decided (plan § 4, after M9;
  [ADR 0019](../decisions/0019-section-order-block-states-axes-together.md)
  decision 4).
- **Engines** declare which couplings they support, as they declare
  families and step kinds (§ 6.1). A study asking for one that the engine
  solving it lacks is a match line.
- **Across engines, studies.** Physics solved together, as tightly coupled
  equations, are steps of one study, solved by one engine, on its one mesh.
  Nothing couples two engines inside a study. Physics in different engines
  are different studies. One study may take a result of another study as an
  input, case by case. Studies may feed each other in a loop until they
  settle. This is stated where the studies are organized
  ([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
  decision 2). It is not built (plan § 4, after M9). Until then a study
  takes no other study's result.
- **Built**: named steps, and each hand-off checked. The check holds that
  the step taken from is another of the study's, that its formulation
  derives the quantity, and that no steps take from each other in a circle.
  **Not built yet**: what a family accepts from another, couplings and
  repeated steps (plan § 4, after M9). The first multiphysics declared are
  two, each with its science document and benchmarks:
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
the physics. It is the problem's design, and it names no engine. The engine
that solves it is chosen when it is solved, with
`study prep <study> --engine <engine>` ([`workflow.md`](workflow.md) § 7),
and it may be switched at any time. One engine solves a run, every engine
solves the same cases, and each engine's solves are kept apart
([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 1). A study names no observables: an observables part names the
studies it reads (§ 5.2).

**Each step's environment is its own**, by the one rule of
[`workflow.md`](workflow.md) § 2. Only the solve, and the blocks the chosen
engine's plan composes for the mesh, are bound to an engine. Each runs in
the environment its plan names. The study's `[solve]` alone holds what is
an engine's. A conversion takes from it only the solve's rank count, where
the conversion cuts the engine's mesh ([`geometry.md`](geometry.md) § 8).
The study's definitions, geometries, translate stages and observables each
run in an environment of their own, whatever the engine.

| part | holds |
|---|---|
| `component` | The component it solves |
| `steps` | Each step, by its name: one physics, or several joined by couplings, and the kind of calculation (§ 4). A step taking what another produced runs after it, and the file's order means nothing. Steps are repeated until they settle, where the study says so (§ 4.5). The one engine that solves the run solves every step. A study holds one step until several are built (plan § 4, M9): each step after the first is an error, `not-built`, at its key, and the error refuses prep |
| `mesh` | The mesh recipe it uses: the mesh's engine-neutral description, for every engine, naming no mesher ([`geometry.md`](geometry.md) § 6). Which engines can realise it is a fact of the translation: those whose plan makes a mesh at each geometry order of the study's cases. `study list` shows it. It is never a finding of the file, which names no engine, nor anything the flowchart draws. Prep with an engine whose plan cannot realise it is refused, with the error at `mesh` ([`workflow.md`](workflow.md) § 2.2) |
| `numerics` | The element family and its degree: common fields, each mapped to the engine with a match status (§ 6.4). The linear solver and its tolerance. The adaptivity block, when the mesh adapts: error limit, smallest element, depth |
| `axes` | What varies. An axis varies a definition written as its value, a mesh recipe's value, a numerics field or a material assignment's dataset. Each of these is an input a card declares. An axis makes cases, or it is its case's loop (below). Each axis is keyed by the address of what it varies ([`projects.md`](projects.md) § 5). Its values are plain numbers, with its `unit` stated once on the axis (`values = [0.1, 0.05, 0.025]`, `unit = "m"`; [ADR 0021](../decisions/0021-definitions.md)). In place of `values`, an axis may state `function`: the name of the function in the project's `definitions.py` that returns them, as a list of plain numbers in SI, computed at prep (§ 3). femkit converts the values to what the varied field reads |
| `together` | Groups of axes that step together, each by its name. A group's `axes` are two or more addresses of the study's axes, with as many values each ([ADR 0019](../decisions/0019-section-order-block-states-axes-together.md)) |
| `solve` | What belongs to the solve, whatever engine solves. `resources` is what each of its solves and their reads asks for one set of the case's loop ([`jobs.md`](jobs.md) §§ 1.2, 2; [`workflow.md`](workflow.md) § 5). It is stated, never derived. It is required, as `[meshing]` is, because every prep names an engine and writes the study's solves. So a study stating no `[solve]` does not load, and the finding is at `solve`, which `project check` shows. Its solves run in the environment the chosen engine resolves to: that engine's definition's, or its `-cuda` twin where these resources ask GPUs ([`framework.md`](framework.md) § 5; [`jobs.md`](jobs.md) § 3, step 4). What only one engine has goes under that engine's name, `[solve.<engine>]`, and applies only when that engine solves. That is its engine-only options (§ 6.4), its customizations (§ 8) and its truncation of each radiation boundary. A truncation is an absorbing condition, or a perfectly matched layer with its profile, its parameters and the condition on its outer face ([`geometry.md`](geometry.md) § 8). Each may be limited by axis values where it says so, to the cases, or the sets of a case's loop, whose values it names. These are not built yet, and this is said here once. Engine-only options and customizations join with M8, and truncations with M9. Until then `[solve]` holds `resources` alone |
| `meshing` | `resources` alone: what its geometries, and the engine's meshing and conversion stages, ask in each engine ([ADR 0022](../decisions/0022-one-prep-step.md) decision 10, as [ADR 0032](../decisions/0032-one-job-per-case.md) decision 9 amends it; [`workflow.md`](workflow.md) § 5). It is stated, never derived. It holds nothing of an engine's |
| `observe` | `resources` alone: what its translate and observe stages ask in each engine, for one set of the case's loop ([`workflow.md`](workflow.md) § 5). It is stated where an observables part reads the study, and it is never derived or defaulted. A study that an observables part reads, and that states none, is an error of `project check` at the study, `resource-unstated`, naming the part. So prep, which refuses it (`has-findings`), never refuses it without `project check` saying where ([`workflow.md`](workflow.md) § 7; [ADR 0027](../decisions/0027-the-translation.md) decision 6) |
| `display` | A list of units. A value shows in the first listed unit of its dimension, else in its canonical unit (`["nm"]` for a nanogap) |

- **No key names an engine.** The engine is chosen when the study is
  solved, `femkit study prep STUDY --engine ENGINE`. A study's file that
  writes `engine` does not load: it is an unknown key, with the finding at
  it ([`core.md`](core.md) § 2).
- **A value computed from another is a computed definition**, not an axis.
  For example, the mesh in the gap at a tenth of the gap is a definition
  whose function in `definitions.py` returns `defs.gap / 10`. The recipe's
  `sizes.gap` names it, and the gap alone is swept
  ([`geometry.md`](geometry.md) § 6; § 3).
- **Axes that step together** are for values no function relates, such as
  each fabricated sample's gap with its measured tip radius. The n-th case
  takes each one's n-th value: three cases, not nine. Each of these is a
  finding at its key: an address no axis of the study has, an axis in two
  groups, and axes holding different numbers of values.

  ```toml
  [together.samples]
  axes = ["project:definitions.gap", "project:definitions.tip_radius"]
  ```

- **Several axes are crossed**: every value of each is taken with every
  value of the others. A group stepping together is crossed as one axis, at
  the place of its first axis as the study writes them. That order is the
  order of the cases and of each loop's sets.

- **An axis's values are checked in their key's place.** A computed axis's
  values are checked once its function has run. What its function returns
  is checked as a computed definition's result is (§ 3): a list of finite
  numbers, never empty. The check depends on what the axis varies:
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

- **An axis that changes what the geometry or the mesh is handed makes
  cases. Every other axis is its case's loop** (the person, 2026-12-02:
  "those paramters that differentiate the jobs, better be constrained to
  the input/output declaration of the cards"; "this is all done with one
  mesh as appropriate so the only sweep/loop is within the solver/study";
  [ADR 0032](../decisions/0032-one-job-per-case.md) decisions 1–2). This
  is not built yet (plan § 4, checklist item 14b).

  This rule is the one statement of which axes make cases. It is read from
  the documents femkit hands the geometry and the mesh, the component's
  inputs and the recipe ([`workflow.md`](workflow.md) § 4). It is never
  read from a step's or a kind's name.
  - A mesh size, a gap or a tip radius makes cases, each with its own
    geometry or mesh and its own job.
  - A wavelength, a material's dataset or an element's degree makes no
    case.
  - Each case runs every **set** of its loop inside its one solve, on its
    one mesh, as the engine's plan says
    ([`definitions.md`](definitions.md) § 4.8, `[plan.solve] loop`). The
    sets are every combination of the loop's axes, or their values stepped
    together, by the rules above that form the cases.
  - An axis that steps together with one that makes cases makes cases too:
    each case holds its values of the group.
  - Which axes make cases is the same in every engine. So every engine
    solves the same cases and the same loop.
  - A study with no axis that makes cases has one case.

- **The pairing is checked before anything runs, and said once, in the
  file that needs changing**, at the key that names what is wrong. Its
  findings are:
  - a group the component does not promise, at the physics' or the
    recipe's key naming it. For a group an observables part takes that the
    component of a study it reads does not promise, the finding is at the
    observable's `takes.groups` (§ 5.2). Its choices are the groups the
    component promises, and the closest is offered ("did you mean
    `sides`?");
  - a dimension the physics states no meaning for, at its `meaning.<d>`;
  - an axisymmetric physics paired with a frame stating no axis of
    revolution, at the component's `frame.symmetry`
    ([`geometry.md`](geometry.md) § 3);
  - a property a material lacks, at the material's.

  The step kind is the step's own, checked whether or not its component is
  there. A part the study uses that does not load says so on itself. What
  the study pairs with it is checked once it loads. femkit never judges
  whether a group suits what is stated on it
  ([`geometry.md`](geometry.md) § 7).

- **A study that uses a broken part** reads *needs attention*, and offers
  no prep until the part is fixed. The parts it uses are those of § 5.3.
  What the study shows, and why, is [`projects.md`](projects.md) § 8.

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

[solve.resources]                       # what each solve and its read ask for one set, whatever engine solves; jobs.md § 2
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

- **What only one engine has goes under its name** in `[solve]`, as
  `[solve.<engine>]`. It is recorded in that engine's solves' `stage.json`
  (§ 9.4) and in every result. A perfectly matched layer under one engine's
  name and an absorbing condition under another's are two numerical
  approximations of one stated radiation condition, and their analysis
  shows it (§ 10.2). This comes with M8 and M9.

### 5.2 Observables

An **observables part** is a folder of the project, `observables/<o>/`. It
holds its file, `observables.toml`, and its script, `observe.py`
([`projects.md`](projects.md) § 2;
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)).
It reads studies after they solve, since a study names no observables, and
it ranks after them ([`projects.md`](projects.md) § 4). Each observable is
a typed value, declared as a definition is (§ 3): what it takes and what it
gives. Its function in `observe.py` computes it. There is no observable
without its function. Every part's `observe.py` runs in one environment,
femkit's `postprocess` ([`envs.md`](envs.md) § 1), which the part does not
name. `observables.toml` holds:

| key | holds |
|---|---|
| `schema` | The shape of the file, `2` (§ 2) |
| `studies` | The studies it reads, by name: any whose components promise the groups it takes (below) |
| `observables.<name>` | Each observable, by its name, its help the comment above its table. `function` is the name of its function in `observe.py`. `takes` is what the function uses. Its `definitions` are the project's definitions, by name (§ 3). Its `groups` are groups of the components of the studies it reads, by name ([`geometry.md`](geometry.md) § 3). Its `forms` are the standard forms of the solve's output it reads, each by the artifact type an output translator gives ([`workflow.md`](workflow.md) § 2.4); these come with T. What it gives is a typed value: `type` and `unit`, and, for an array over the case's own dimensions, `dims`. `dims` names each dimension with its coordinate's unit (`dims = { x = "nm" }`, a profile along a line) (§ 3; [ADR 0021](../decisions/0021-definitions.md)). That value is what its function returns at one set of its case's loop. femkit adds the loop's dimensions (§ 10.1), so a spectrum is an observable |

Two parts of the layered capacitor's template, each reading its one study,
in short:

```toml
# observables/layer_potentials/observables.toml
schema = 2
studies = ["potential_distribution"]    # the studies it reads

# the potential on the interface, halfway up
[observables.potential_middle]
function = "potential_middle"
type = "float"
unit = "V"

[observables.potential_middle.takes]
definitions = ["interface", "height"]
```

```toml
# observables/layer_energies/observables.toml
schema = 2
studies = ["potential_distribution"]

# the field's energy in the first layer, per metre of depth
[observables.energy_low]
function = "energy_low"
type = "float"
unit = "J/m"

[observables.energy_low.takes]
groups = ["low"]
```

- **What a function is handed.** `observe.py` holds a function per
  observable. Each takes one argument, `case`, the one object femkit hands
  it. femkit calls the function once for each set of its case's loop
  (§ 5.1). The function computes one set's value, and femkit puts the
  values together (§ 10.1). The object holds:

  | attribute | holds |
  |---|---|
  | `case.run` | The solve run it reads: its folder, a `pathlib.Path`. It is the solve's newest run when its observe stage was launched, which must be finished, or the run `job launch --from` named. That launch recorded it. For a case with a loop, it is the folder of the set it is called at. The files its form says the solve writes lie there, each checked by its SHA-256 before the script runs ([`jobs.md`](jobs.md) § 2; [`workflow.md`](workflow.md) § 5) |
  | `case.defs.<name>` | Each definition its `takes.definitions` names, at the case's point and at the set of its loop it is called at. Each is in SI, as `definitions.py` reads `defs.<name>` (§ 3). Each is a plain number of its type, or an xarray DataArray where the definition is an array |
  | `case.groups.<name>` | Each group its `takes.groups` names. `.regions` is the group's regions as the engine names them in the mesh that solve read: Elmer's whole numbers, NGSolve's region names. It is a list, as the engine's mesh report holds them, the one home of them ([`geometry.md`](geometry.md) § 8). `.dimension` is its dimension, as the geometry stage's check recorded it in `groups.json` ([`geometry.md`](geometry.md) § 7). femkit's observe program reads each from the report, and from the `groups.json` its stage shares through the solve run. So both are of the very mesh that run read ([`workflow.md`](workflow.md) § 2.2) |
  | `case.study`, `case.engine` | The study, and the engine whose solve of the case it reads, each by its name, as text |
  | `case.forms["<form>"]` | Each standard form its `takes.forms` names, by that declared name: `case.forms["form/nodes"]`. It is a mapping, since a form's name holds a `/`, which no attribute takes. Each form is the file of the set it is called at, a `pathlib.Path` in its run, that its read stage or translate stage wrote. Each is checked by its SHA-256 ([`workflow.md`](workflow.md) §§ 2.2, 2.4). Each field in it is named by the formulation's declared name, such as `potential`, electrostatics' `unknown`, never by an engine's. So one script reads every engine's solves. This comes with T |

  The object holds nothing else. `takes` is the one statement of what a
  function uses, and `project check` holds each function to it. The static
  reader tracks each `case.defs.<name>` and `case.groups.<name>` that a
  function reads. It tracks the function's own reads, and its reads
  through a function of the file it calls, handing it `case` first. A read
  its `takes` does not list is a finding, `not-taken`, at that `takes` key,
  before any solve ([`../process/conventions.md`](../process/conventions.md)
  § 7).

  The engine writes its own files in its run. An output translator turns
  one into a standard form, where a part names one. The script reads what
  it needs, loading, extracting and interpolating as it likes. femkit
  itself reads nothing inside the solver's data. It neither samples,
  converts nor verifies it (§ 10.1).

  With the map (plan § 4, T, "The map"), `case.defs`, `case.groups`,
  `case.engine`, `takes.definitions`, `takes.groups` and the finding
  `not-taken` give way to `defs`, read as every script reads it, and
  `case` keeps `run`, `forms` and `study`
  ([`translation.md`](translation.md) § 9).

  The two observables above, in short, each in its part's `observe.py`:

  ```python
  # observables/layer_potentials/observe.py
  def potential_middle(case):
      """The potential on the interface, halfway up."""
      x, y = case.defs.interface, case.defs.height / 2             # in SI, as definitions.py reads them
      return float(potential_at(case.run, case.engine, x, y))      # a float, in V, as declared


  def potential_at(run, engine, x, y): ...     # the person's own reader of each engine's files in its run
  ```

  ```python
  # observables/layer_energies/observe.py
  def energy_low(case):
      """The field's energy in the first layer, per metre of depth."""
      return float(sum(energy_in(case.run, case.engine, region)    # in J/m, as declared
                       for region in case.groups.low.regions))      # the engine's own IDs of `low` here


  def energy_in(run, engine, region): ...      # the person's own reader of each engine's files in its run
  ```

- **What femkit checks is what a function returns.** It must return a
  typed value (§ 3): a plain number of its declared type, or an xarray
  DataArray of it with exactly the dimensions its `dims` names, each with
  its coordinate, in SI. The one check holds it before the one store writes
  it, as it holds a definition's result. Its dimension is the person's
  promise, written as its unit, as a definition's is. Each of these is
  refused: a value that does not match its declaration or is not finite, an
  exception, and a call past the time limit. Its observe stage's run then
  fails, naming the observable and the case.
- **What `observe.py` may import** is:
  - what `postprocess`'s definition declares it provides: numpy, scipy,
    matplotlib, netCDF4, xarray and meshio;
  - the modules of the packages its project lists under `[postprocess]`,
    each by the name the project states it is imported by (§ 2).

  It is never a package installed into the environment by hand or with
  pip. An import of anything else is a finding at its line, before any
  solve. The file is read without running it, as `definitions.py`'s
  imports are (§ 3). A statement at its top level that is neither an
  import nor a function is a finding too. Where `observe.py` runs has one
  home, the observe stage kind's declaration, `environment = "postprocess"`
  ([`workflow.md`](workflow.md) § 2.1). The check reads what it may import
  from there. A finding in `observe.py` is its part's: its subject is the
  file's address, `observables:<o>@observe.py`
  ([`projects.md`](projects.md) § 5). It counts in the part's state.
- **The studies it reads** are any whose components promise the groups it
  takes. So one part serves the bowtie's convergence and sweep studies
  alike. It reads each solve of their cases, whatever engine solved it, in
  one of two ways. It reads a standard form that every engine's output
  reaches through output translators, or the person writes its script to
  read each engine's files.
- **Checked before anything runs.** Each of these is a finding at its key.
  It is given once per key and code, however many values or studies show
  it, and its one message names the studies ([`core.md`](core.md) § 10):
  - a study `studies` names that the project does not have;
  - a `function` that `observe.py` lacks, or one that does not take one
    argument. The file is read without running it, by the one static
    reader that `definitions.py` is read by (§ 3), told this signature;
  - a definition `takes` names that the project does not have;
  - a read of `case` its `takes` does not list (above);
  - a group a component of the studies it reads does not promise (§ 5.1);
  - a form no output translator gives;
  - a `type` or `unit` a typed value could not have (§ 3);
  - an import outside what it may import (above).

  Whether each form it takes is reached from what a solve writes is judged
  at prep, from each solve's form, since what a solve writes is its form's
  to say. An unreached form is a warning of prep's, `form-unreached`, at
  `takes.forms`, naming the engine. It holds back that part's observe
  stages in that engine, `held_back`, before any solve runs
  ([`workflow.md`](workflow.md) §§ 2.4, 6; with T).
- **Names are unique across the parts that read one study.** So a
  benchmark's reference and an analysis name an observable by its name
  alone. Two parts reading one study that share a name are a finding at the
  later part's observable, in the reading order
  ([`projects.md`](projects.md) § 4).
- **An error in it holds back its own observe stages alone.** It is no
  part a study uses (§ 5.3). So prep makes the study's cases, each engine's
  solves and the other parts' observe stages while it has an error. Its own
  observe stages read `held_back`. Prep's warning `part-errors` names the
  part as what holds them back, and prep exits 0
  ([`workflow.md`](workflow.md) §§ 6, 7).
- **It changes nothing a solve is made from.** An observables part enters
  no case, no solve's identity and no solve's preparation (§§ 9.4, 9.5).
  Adding or changing an observable runs its observe stage again, never the
  solve (§ 10.1).

Built: the part, its file and its checks, its observe stage, the script's
run and its results, and running it again by hand, which is launching its
observe stage alone again (§ 10.1). A form no output translator gives, and
one judged unreached at prep, come with T.

### 5.3 Cases

- **A case is the component, the steps' physics, the materials' data, the
  mesh recipe, the numerics, one point of the axes that make cases, and its
  loop.** Its loop is the sets of the axes that make no case, the same for
  each case (§ 5.1). Nothing bound to an engine, and nothing an observables
  part says, enters a case. So adding an observable changes no case ID.
  Every engine solves the same cases, so switching engines changes none.
- **Each study's cases are its own.** `study prep` writes them, in its
  cases step, in the study's folder, `cases/<study>/<id>/case.json`. femkit
  never shares a case between studies, so two studies of the same content
  each write their own.
- Prep writes one `case.json` per point the study lacks. Each holds its
  loop. The loop is not built yet (plan § 4, checklist item 14b). A case is
  complete: every default the schema has is written into it, and every
  material's data is worked out for it ([`materials.md`](materials.md)
  § 6). So nothing about a case depends on femkit's version or a person's
  settings. Prep is refused, naming the part, while a part the study uses
  does not load, or `project check` has an error on one. This is the
  part's state `errors` ([`projects.md`](projects.md) § 8), one predicate.
  A warning or a note stops nothing. The parts a study uses are
  those its cases rest on: the project file and its definitions, the study,
  its component, the physics of its steps, its mesh recipe and the
  materials they assign. An observables part reading the study is never one
  of them (§ 5.2).
- **`case.json`** holds `schema`, `component`, `steps`, `mesh`, `numerics`,
  `point` and `loop`, each resolved:
  - `component`: its geometry script's SHA-256, the values of the inputs
    its contract declares, and each declared file's SHA-256
    ([`geometry.md`](geometry.md) § 3). It also holds its frame (its
    dimension and unit), its promised groups, and its assignment with each
    dataset's name and content ([`materials.md`](materials.md) § 6);
  - `steps`: each step by its name, with its kind, its physics, and what it
    takes from another step. Of the physics' `meaning`, only the
    component's dimension's is held;
  - `mesh`: the recipe resolved;
  - `numerics`;
  - `point`: each address of an axis that makes cases, and its value. The
    axis point is applied: a definition's value is replaced, and every
    value resting on it is taken again from it;
  - `loop`: its sets, in their order. Each set is a table of each loop
    axis's address to its value, with every value resting on it at that
    set. The loop holds none where the study's axes all make cases.
- **A value varying in space**, in a case. A field's formula is held as
  [`core.md`](core.md) § 11.1 says a case holds it. Data is held as its
  unit, its coordinates' extents and the SHA-256 of its values: the
  person's file's, or the kept array's.
- **Every value in exact form.** Every quantity is written as
  `{"value": "<p/q>", "dimension": {"<base>": <power>}}`: its exact value
  in its dimension's canonical units ([`core.md`](core.md) § 11). The
  quantities are a definition, a coordinate, a condition's or source's
  parameter, a material's value or range, and a mesh size. A coordinate is
  a length, since no file but the script writes a bare one (§ 3). Every
  other number, such as a degree or a direction's component, is written as
  its exact value in text (`"2"`, `"-1/2"`). So `-1` and `-1.0` are one
  value. Every schema default is written.
- **`case.json` is a typed model.** Its component, steps, mesh and
  numerics are each a model derived from its part's own schema (`in_case`:
  the same fields, each quantity held exact). So each field stays declared
  once, in its part's file. Its point is a table of each axis's address to
  its exact value, and its loop is a list of such tables. Its writer, the
  workflow's readers, a stage's `stage.json` and the reference page read
  the model, never a table read back by its keys' names.
- **The case ID** is the SHA-256 of `case.json`'s canonical JSON: keys
  sorted, no whitespace, UTF-8. So two spellings of one value give one ID.
  - It serves the prep of the same study alone, to know a case it wrote
    already.
  - It enters no stage's identity. A stage's identity holds of its case
    what the stage is handed ([`workflow.md`](workflow.md) § 4). So a case
    whose loop changed is a new case, and its geometry and mesh are found
    made. Not built yet: until checklist item 14b, a solve's identity holds
    the case's ID, and a read's and an observe stage's documents name it in
    their provenance (plan § 4, T).
  - The prep's plan holds a step for each case it adds. A step that its
    materials' changed data makes names the case it renews
    ([`materials.md`](materials.md) § 6). The prep's outcome is the cases
    it keeps ([`workflow.md`](workflow.md) § 7).
  - A case the study no longer makes is never deleted. Its preparations
    become `orphaned` (§ 9.5).
- `case list` shows each study's cases under it. It shows their axis
  values, how many sets their loop holds, and whether the study makes each
  now. It shows each case's match and preparation state in each engine that
  solves it (T). A case may be named by a unique prefix of its ID. The
  cases the study makes come first, then those it no longer makes. Within
  each, they come in the study's own order: axis by axis as it declares
  them, each value where its list puts it.
- Execution benchmarks, such as ranks and threads, are job requests, not
  cases: the same case run on different resources must give the same
  answer.

## 6. Abilities, proof and the match report

An environment's declared abilities, the match and its report, and the
proof of an ability are not built yet (plan § 4, T). With the map (plan § 4,
T, "The map"), an engine's abilities become its map
([`translation.md`](translation.md) §§ 5–6).

### 6.1 Abilities are declared per environment

Each engine environment's definition ([`definitions.md`](definitions.md)
§ 4) declares what it can do, per formulation it can solve. A `-cuda`
environment's `[cuda]` part adds what only it can do, such as AmgX. It is
declared as data, and read by generic code:

- per formulation family:
  - the step kinds and couplings it solves (§ 4);
  - the element families, degrees and geometry orders;
  - the condition, source, truncation and material kinds;
  - the linear solvers;
  - the artifact types a solve of it writes for that formulation. These
    are its own files, declared once here, as a mesher declares what it
    writes. Each solve's form says them, and femkit's check holds them
    (§ 9.1). So a solve's outputs are known with no input written
    ([`workflow.md`](workflow.md) § 2.1). Its parser's read and an output
    translator bind to them ([`workflow.md`](workflow.md) §§ 2.2, 2.4);
- once for the engine, whatever the formulation:
  - its **parser**, `[parser]`: its path in `programs.toml`, and the
    environment its read runs in ([`workflow.md`](workflow.md) § 2.1;
    § 9.1). The parser knows its engine's formats, with, for an engine
    whose input is a program, femkit's main loop, whose export its read
    takes. Its status is the solve stage's check, and its read is the read
    stage's program. There is one for the engine, since its formats are the
    engine's. For an engine whose input is a program, `[parser]` also names
    its main loop, `solve`, by its path in `programs.toml` (§ 9.1);
  - the **units** its input is written in: each base dimension's unit, SI
    for both engines femkit ships. femkit converts a value into them before
    the input writer is handed it, by the one rule of § 9.1;
  - the **default** of each parameter its input reads that no field
    states, with why it holds. It is handed as every other value is;
  - the entries every input of it states, and those none states. femkit's
    check of the rendered input holds them (§ 9.1). Elmer's inputs all
    state `Results Directory`, and none states an `Output File` or a
    restart;
  - its **syntax table** for a field's formula: its spelling of each
    operator, of each function of `units.toml`'s `[functions]`, of `pi` and
    of each coordinate, and the line that names the coordinates a formula
    reads. It is data, and the tree femkit hands is spelled by it
    ([`core.md`](core.md) § 11.1);
  - how what it used is read (§ 9.1). Measured 2026-11-28: Elmer 26.2
    reads no account of its input before its solve. With
    `Echo Keywords at End = Logical True` in its Simulation section, it
    prints every value it resolved after the solve, each with its section:
    `body 1 :: target bodies Integer 7`,
    `boundary condition 2 :: potential Real 1.000E+00`. So its values are
    read from its log afterwards. NGSolve 6.2.2606 prints nothing by
    itself. So femkit's library for it reports what it used, read back
    from NGSolve's own objects, before it solves, through the reporting
    module (§ 9.1);
- for each ability, how exactly it holds:
  - **exact**: as the formulation states it;
  - **approximated**: with an approximation ID, the approximation in
    words, its basis (a derivation, a citation or a measurement), and the
    study axis that bounds its error, where there is one.

  Anything not declared is absent;
- the forms a value varying in space may take in its input (§ 3):
  - a field's formula: `exact` where its input writer writes every
    function the formula calls, each listed;
  - data: always `approximated`, with the approximation's ID, the
    interpolation in words and its basis, since the engine interpolates
    the array onto its mesh.

  A formula's form in each engine was measured 2026-11-28, written by hand
  and held to its values:
  - Elmer 26.2's MATC expression:
    `Charge Density = Variable Coordinate 1, Coordinate 2`, then
    `Real MATC "2*pi^2*sin(pi*tx(0))*cos(pi*tx(1))"`. The coordinates the
    formula reads are named first, and read as `tx(0)`, `tx(1)`;
  - NGSolve 6.2.2606's CoefficientFunction of its coordinates `x` and `y`.

  NGSolve's data form was measured too:
  `VoxelCoefficient(start, end, values, linear=True)`. `values` has shape
  (ny, nx), x running fastest, sampled at `linspace(start, end, N)` along
  each coordinate, both ends included. It was measured exact at the samples
  for a linear field, and wrong when the array is sampled at cells' centres
  or transposed. So NGSolve takes data on a regular grid alone, each
  coordinate evenly spaced. An array not so is `unsupported` in it.

  Elmer's `DataToFieldSolver`, in Elmer as femkit builds it, reads a file
  of points, `x y z value`, and fits them onto the mesh by a Galerkin
  projection. This was found in its source, not run. So Elmer's data line
  is `unsupported` until T measures it. Elmer's own tables over one
  coordinate are not measured. Elmer's netCDF reader, `GridDataReader`, is
  in Elmer's source but not in femkit's recipe. Enabling it is an
  environment change, and the person's (plan § 4, T);
- its **translation** of femkit's convention, as tables:
  - `[inputs.conditions]` and `[inputs.sources]`. For each condition and
    source kind it takes, a row gives each parameter's keyword, the sign
    femkit's value takes there, and the unit the keyword takes, every field
    written out. The formulation's `defines` states femkit's sign. A kind
    with no parameter it takes has an empty row. A kind with no row is one
    it cannot take (§ 9.1;
    [ADR 0027](../decisions/0027-the-translation.md) decision 24).
  - `[inputs.properties]`, beside them. For each material property it
    takes, by its name in the property list, a row gives its keyword, the
    sign femkit's value takes there, and the unit the keyword takes, every
    field written out. This is the one home of an engine's name for a
    property ([`materials.md`](materials.md) § 8;
    [ADR 0027](../decisions/0027-the-translation.md) decision 25). A
    property with no row is one it cannot take.

  Every row is measured. Its parser's generic test holds each run to the
  line its writer writes, and to the exact solution femkit's convention
  gives (`fixtures/measured.json` beside the parser).

  **Measured 2026-11-29 with Elmer 26.2**, each input rendered by femkit.
  The unit square was meshed at 0.1 m, with ε_r = 1. Its left side was held
  at 0 V, its top and bottom were insulating, and the kind under test stood
  on its right side:
  - `Potential = 1.0` gives 1 V along that side.
  - `Surface Charge Density = s` with s = ε₀ (8.8541878188e-12) gives 1 V
    there, and 0.5 V at x = 0.5 m. So Elmer holds n · D = −s. The free
    charge σ of `surface_charge` is n · D = −σ
    (`docs/science/electrostatics.md` § 3). So Elmer takes σ as femkit
    states it: `sign = 1`.
  - `normal_flux`, n · D = q, takes −q: `sign = -1`. It is spelled
    `Surface Charge Density = Real $ -(q)`, which Elmer evaluates as it
    reads its input. For q = ε₀ it gives −1 V along that side, as
    n · D = q gives. Its echo reports the value it used, `-8.854E-12`.
    (`Real MATC "-(q)"` gives the same field, and its echo names no value.)
  - On the same square with ε_r = 1 for x < 0.5 m and 4 beyond, its sides
    at 0 V and 1 V, a Boundary Condition section naming the face x = 0.5 m
    alone gives 0.8 V along it: the two layers in series. So `interface` is
    an empty row.

  The same runs hold `relative_permittivity`'s row,
  `Relative Permittivity = e`, `sign = 1`, `unit = "1"`. The charge s = ε₀
  on ε_r = 1 gives 1 V, σ / (ε₀ ε_r). So Elmer takes the value as the
  relative permittivity, neither scaled by ε₀ nor negated. The two layers
  give 0.8 V, the ratio of their permittivities as femkit states them. No
  source is measured, so Elmer takes none.

  Beside them, the rest of femkit's vocabulary that an input spells has a
  table each:
  - `[inputs.constants]`: for each constant of a formulation it takes, a
    row of the same shape as a property's;
  - for each word of femkit's that becomes a word of the engine's: its
    keyword, and the engine's own word as its input writer writes it.
    `[inputs.meanings]` holds each dimension's meaning (§ 3).
    `[inputs.steps]` holds each step kind (§ 4.2). `[inputs.elements]`
    holds each element family, by each degree it writes.

  Its writer spells each by its row. A word its table has no row for at all
  is named in its form's `refused`, as a condition with no row is. A row of
  these tables is measured where the parser's `fixtures/measured.json`
  records the line a run held for it, which the generic test holds.
  Otherwise it is declared not measured: it is written as before, and
  refused for nothing.

  The runs above, their inputs written by femkit's writer of that day, hold
  Elmer's measured rows:
  - `per unit depth` as `Coordinate System = Cartesian`: the potential is
    linear across the square, 0.5 V at x = 0.5 m;
  - `stationary` as `Simulation Type = Steady state`;
  - a `lagrange` element of degree 1 as `Element = "n:1"` (and § 9.1,
    measured 2026-11-28);
  - `vacuum_permittivity` as `Permittivity Of Vacuum`, `sign = 1`,
    `unit = "F/m"`: the charge s = ε₀ gives 1 V, s / (ε₀ ε_r), with the ε₀
    femkit handed.

  `full` as `Cartesian` and `axisymmetric` as `Axi Symmetric` are
  declared, not measured (§ 9.1).

  With the map (plan § 4, T, "The map"), these tables become the engine's
  map: one file per formulation, with a row for each key at each level and
  choice ([`translation.md`](translation.md) §§ 5–6);
- its extension points (§ 8);
- its engine-only options, and what each does.

Each declared ability has a digest, the hash of its declaration, so a proof
names exactly what it answered. How an engine realises the mesh is no
ability of its definition. It is the engine's plan
([`definitions.md`](definitions.md) § 4.8): the routes that make its mesh,
the geometry orders they make, the dimensions whose groups each conversion
hands, and each recipe key's status, which the match reads as a line
([`geometry.md`](geometry.md) §§ 6, 8).

### 6.2 The match report

`case match CASE --study S --engine E` matches a case against the
environment that engine's solves run in (§ 5.1). It matches it with the
study's `[solve]`, and with what the study states under the engine's name.
It prints the match report, and writes nothing. `study match STUDY --engine E`
does this for every case of a study. It shows, for each element, the worst
line across them ([ADR 0027](../decisions/0027-the-translation.md) decision
12). The report has one line per element:

- the engine's plan for the mesh, by each recipe key and the geometry
  order;
- each group the physics uses;
- each material assignment, convention, condition, radiation boundary and
  its truncation, and source;
- a value varying in space, by its form;
- each numerics item.

Each line has two facts:

| fact | values | meaning |
|---|---|---|
| translation | `exact` | written into the engine's input, by its input writer, as the case states it |
| | `approximated` | the environment does a stated approximation |
| | `unsupported` | the environment cannot do it |
| | `engine-only` | an option from the environment's own block; it never changes a common field |
| | `customized` | covered by a customization (§ 8) |
| proof | `proven` | proven in this environment, as § 6.3 records |
| | `unproven` | not proven in this environment |

With the map (plan § 4, T, "The map"), the match is the engine's map
applied to a case, and its translation fact gains `left_out`
([`translation.md`](translation.md) §§ 2, 5).

The mesh's lines are its engine's plan's ([`geometry.md`](geometry.md)
§§ 6, 8):

- No route making the case's geometry order is `unsupported`. That line is
  [`workflow.md`](workflow.md) § 2.2's. An example is a component's own
  mesh at order 2 in NGSolve.
- Each recipe key carries the status the plan's map gives it: Netgen's
  `growth` is `unsupported` until it is measured
  ([`geometry.md`](geometry.md) § 6).
- A group that a physics or an assignment states something on, and that
  the plan's conversion does not hand, is `unsupported` on that group's
  line (§ 9.1).

An observable is no line. It is computed after the solve, from the groups
as the built geometry holds them (§ 5.2).

Proof applies to declared abilities only: an `engine-only` or `customized`
line has no proof fact. On a fresh machine every line is `unproven`. No
proof is recorded in its environments' prefixes until `formulation verify`,
the benchmark jobs launched, and `formulation record` have run there
(§ 6.3). What prep does with each line is § 7's. The match report a solve
was prepared with is kept in its `stage.json` (§ 9.4).

### 6.3 Proof

An ability counts as proven in an environment once that environment's
input writer and solve have reproduced, in runs, the formulation's
benchmarks that exercise it (§ 4.3). Each is an easy problem's exact
answer, held within its accuracy tolerance. The runs go in three steps:

1. `formulation verify FORMULATION --engine E` preps the study of each of
   the formulation's benchmarks, in the demo of its template,
   `demos/<template>` ([`projects.md`](projects.md) § 7). It preps in the
   engine `--engine` names, one engine a run, as `study prep --engine` does
   (§ 11.1). It preps for this machine; another target's comes with M4
   (plan § 4, M4).
   - **Before it preps, it holds each such demo to femkit's shipped
     template**, by the demo's state ([`projects.md`](projects.md) § 7). It
     reads that state from the demo's record, `.femkit/demo.json`. It
     places no demo: `project demos` is the one placer.
   - A demo that is `missing`, `out_of_date`, `changed` or `not_a_demo` is
     refused, `Refused` · `demo-not-current`. The refusal names each, with
     `project demos <template>` for that demo alone. That command's own
     plan places the demo, or shows what replacing it moves aside, and
     waits for the person's yes: one consent for one plan
     ([`api.md`](api.md) §§ 3, 4.2).
   - A demo that is `held` is refused, naming its job.
   - Its `[solve]`'s resources choose the engine's environment: the
     `-cuda` twin where they ask GPUs (§ 5.1). So an environment's `-cuda`
     twin is proven by a benchmark study that asks GPUs.
   - Like prep, it writes every stage of each benchmark at once (§ 9.3),
     and their jobs: one for each case, and one for its geometries. Its
     outcome names the jobs ([`workflow.md`](workflow.md) § 5).

   A benchmark is the study a formulation's benchmark names, in its
   template's demo. Whichever command preps it, it is prepped and run as
   any study.
2. The person launches each benchmark's jobs: its geometry job, then each
   case's job. Each is offered by its stages' states once what it reads has
   finished. Each launch sends one job, or several as one submission
   ([`jobs.md`](jobs.md) § 1.2).
3. `formulation record FORMULATION --engine E` is a verb of its own, since
   it writes into an environment's prefix, where `verify` writes into the
   projects root ([ADR 0027](../decisions/0027-the-translation.md) decision
   12).
   - It reads each benchmark study's observables in that engine, computed
     by its observables part from the finished runs (§ 10.1).
   - It holds each to its exact reference, within the benchmark's accuracy
     tolerance: never a rate over a mesh ladder.
   - It records each ability whose benchmarks all passed, in the
     environment each study solved in, in that environment's
     `<prefix>/.femkit/proofs.json`. The record cites the runs, each by its
     demo, its stage's ID and its run. So a run of a demo replaced since is
     found where the replacement moved it, observed in the demo's
     `replaced/<moment>/`. The evidence a proof cites is moved aside, never
     deleted ([`projects.md`](projects.md) § 7).

   It is the next step the benchmark jobs end with. It is offered once
   every benchmark of the formulation has its observe stages in the engine
   finished ([`workflow.md`](workflow.md) § 5).

   **Its outcome** lists, for each benchmark, each observable: the value
   observed, its exact reference, the tolerance, and whether it passed.
   Then it lists each ability recorded, and each left unproven with the
   benchmark that failed it. `ok()` is true, exit 0, when every benchmark
   passed. It is false, exit 1, when one did not. The abilities that
   benchmark exercises are then left unproven, and every other is recorded
   ([`api.md`](api.md) § 4.3).

   **Refused**, writing nothing:
   - a benchmark's demo not there, or its study never prepped in the
     engine: `Unstated` · `not-verified`, next
     `formulation verify FORMULATION --engine E`;
   - a benchmark whose observe stages in the engine have not all finished:
     `Refused` · `benchmarks-unfinished`, naming each with its state and
     its next step;
   - a benchmark whose demo differs from what was placed: a file whose
     SHA-256 is not its record's, or one added. Its proof would rest on a
     problem femkit's reference does not answer. It is refused
     `Refused` · `benchmark-changed`, naming each file. Its next steps are
     `project demos <template>`, whose plan replaces the demo, then
     `formulation verify`.

**A proof is per machine.** It lies in the prefix of the machine whose
environment ran the benchmarks, and the match reads this machine's. A job
prepared on one machine for another reads the proofs that machine's record
carries, beside its environments' fingerprints ([`jobs.md`](jobs.md)
§ 9.1). This is written for M4, and not built in T. Until then a match for
another target reads every line `unproven`, and says so.

A proof is keyed to everything it rests on:

- the environment's install fingerprint and its lock's hash;
- the SHA-256 of each file of its engine's writer and parser, the reader of
  a solve's log and status, and its finalizers;
- the ability's digest;
- the install fingerprint and lock hash of each environment that made the
  benchmarks' geometry and meshes: `gmsh`, and the environment of each
  mesher and converter they used;
- the engine's plan, by its SHA-256;
- the observables part's file and script, by their SHA-256;
- femkit's own `postprocess` set: the packages its definition declares,
  and the versions its lock solved them to, never a package a project adds
  (§ 2);
- each output translator its observables read through, by its
  declaration's and its script's SHA-256.

Any of them changing makes the ability `unproven` again. The record's
schema is `models`'. It goes with the prefix when the environment is
removed.

### 6.4 Engine-only options and common numerics

An option only one engine has, such as a preconditioner or a reordering,
lives under its name in the study's `[solve]`, as `[solve.<engine>]`. It
appears as an `engine-only` line when that engine solves. It never changes
the meaning of a common field. What changes the discrete problem is a
common numerics field: the element family and degree, the geometry order
and curving, and the mesh. The geometry order is the exception: it is the
mesh recipe's ([`geometry.md`](geometry.md) § 6). Each common field is
mapped to each engine with its match status. Two engines given the same
words must solve the same discrete problem, or say they do not: NGSolve's
H(curl) space of a degree differs by its type from Elmer's Whitney and
second-kind bases of the same degree.

### 6.5 Meshes

Every mesh is made for the engine that solves, by that engine's plan, from
the case's geometry and its study's mesh recipe. The plan names its
meshers and conversions, each in its own environment
([`geometry.md`](geometry.md) §§ 5, 6, 8;
[`definitions.md`](definitions.md) § 4.8;
[ADR 0027](../decisions/0027-the-translation.md) decision 1):

- Elmer's: Gmsh's meshing in `gmsh`, then ElmerGrid's conversion in
  `elmer`, at orders 1 and 2;
- NGSolve's: Netgen, from the geometry's shapes, in `ngsolve`, at order 1
  (plan § 4, checklist item 14g); curved by the solve at order 2, and a
  component's own mesh, with slice 2.

An engine chosen whose plan cannot make the study's mesh refuses the prep,
with its error at the study's `mesh` (§ 5.1). Nothing is rescaled after a
solve. femkit converts every value into the engine's declared units before
its input writer is handed it, the coordinates' scaling from the frame's
unit among them. So the engine reads its mesh and every value in one
system, and writes what it computes in it. The scaling is recorded in the
solve's `stage.json`, under `prepared`, and each value it is handed enters
its identity with its unit (§§ 9.1, 9.4).

## 7. What prep does with each line

This is not built yet: it comes with the match (plan § 4, T). Prep writes
what the person wrote, and says how the engine takes it
([ADR 0033](../decisions/0033-a-finding-is-a-fact.md) decision 6):

- **`exact`, `engine-only`, `customized`**: prep writes it, and says
  nothing.
- **`approximated` or `unproven`**: prep writes it all the same. It says
  the line in the solve's preview, in `study match` and in the solve's
  fidelity (§ 10.1). It names the approximation by its ID, or says that no
  proof is recorded in this environment.
- **`unsupported`, no customization covering it**: no input can be written
  for it, so the solves it concerns are held back.
  - Every other stage is written all the same, and the solve stage reads
    `held_back`.
  - Prep's plan and outcome carry one warning, `match-open`, for each such
    line. Its message names the line, and each solve it holds back.
  - Prep exits 0, with its warnings shown.
  - The warning's next steps are `study match STUDY --engine E`, a
    customization (§ 8), or another engine ([`workflow.md`](workflow.md)
    §§ 6, 7).

With the map (plan § 4, T, "The map"), a line is `unsupported` where its
row of the engine's map says so ([`translation.md`](translation.md) § 5).

Until T builds this, prep does less. A line that an engine's writer names
as one it cannot write (§ 9.1) refuses the whole `study prep`,
`Refused` · `unsupported`.

- The one refusal lists every such line and why. Each line appears once,
  however many solves it stands in. The first is its subject. It has no
  next step.
- Nothing of the study is written.
- It comes at prep's stages step, after the machine step. On a machine
  femkit holds no record of, prep asks for `job probe` first, and the
  refusal comes after it.
- `study flow`, `result show` and a job's next steps still show the study.

Two such lines are still refused earlier, while the study's stages are
derived, so they stop those commands too:

- a material's dataset that is no single value;
- a value whose unit the engine's keyword cannot take.

Slice 5 moves both into the writer's names (plan § 4, T). Every other text
on what prep does with such a line points here.

## 8. Customizations

### 8.1 Kinds

A customization is the person's own addition to a study's preparation in
one engine. It is made at a point that engine's package declares, and
stated under that engine's name. From lightest to heaviest:

| kind | does | e.g. for Elmer | e.g. for NGSolve |
|---|---|---|---|
| `overlay` | sets or adds an engine option in a named place, merged by name | a keyword in a SIF section, merged by section and keyword. femkit holds the SIF as a structure, never as text to patch | an entry in a section of the case's tables, merged by section and key |
| `hook` | the person's code, called by the input inside the job | a user solver module, compiled into the job with the environment's own compiler wrapper | a Python module of the person's whose functions femkit's main loop calls before or after a step (§ 9.1) |
| `replace` | the person supplies one generated artifact | their own mesh, or one SIF section | their own mesh, or a physics module of their own, answering the same `parts` call as femkit's (§ 9.1) |
| `step` | a program run in the job before or after the solve | a conversion, an extra post-processing | the same |
| `custom-input` | the person supplies the whole input | their own SIF and mesh | their own tables and mesh |

What a `hook` or `step` adds to what the solve writes is a file the engine
does not write by itself. It lies in the solve's run, with everything else
the engine writes. The solve's fidelity is then `customized` (§ 10.1).

### 8.2 Declaration

Each customization is declared under its engine's name in the study's
`[solve]`, as `[solve.<engine>]`, with an ID. It is a file or a folder of
pieces under `custom/`, written by the person. How an uploaded file
([`web.md`](web.md) § 5) becomes one is settled at M8's start (plan § 4,
M8). It is never settled by femkit writing the person's file
([ADR 0015](../decisions/0015-the-persons-files.md)). A declaration holds:

| field | holds |
|---|---|
| `point` | the extension point the engine package declares |
| `files` | its file or folder under `custom/`. Each file's SHA-256 is recorded in the solve's `stage.json` (§ 9.4) |
| `versions` | the engine versions it was written against |
| `interface` | the input writer's interface version it was written against: the section names an overlay sets, the call a hook receives |
| `covers` | the match lines it resolves, by address |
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
  - an `interface` the input writer no longer offers;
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
  (§ 9.1), so a mesh that renumbers bodies breaks nothing. A hook receives
  the case document and, in its run, the engine's mesh report, the one home
  of each group's regions as its engine names them (§ 9.2).
- `step` customizations become the job request's steps before and after
  the solve, which the run script runs ([`jobs.md`](jobs.md) § 4 gains them
  with M8).

### 8.4 Code a person supplies

A `hook`, `step` or `custom-input` runs only inside a job the person
reviewed, in the environment, through the same run script as femkit's own
steps ([`jobs.md`](jobs.md) § 4). It is never imported, compiled or run by
an upload, a check, a match or a preparation. An NGSolve hook's functions
are found by parsing it, not by importing it. There are four exceptions:

1. A component's geometry script. It runs only as the first step of a
   case's pipeline, in its geometry stage's calculation folder, in the
   `gmsh` environment ([`workflow.md`](workflow.md) § 2.1). Its contract is
   checked before and after ([`geometry.md`](geometry.md) § 3;
   [ADR 0013](../decisions/0013-geometry-scripts.md)).
2. The project's `definitions.py`. Its functions run in `project check`
   and in `study prep`, in one process of their own, in `model_prep`, with
   a time limit. They are never imported into femkit. The file is read
   first, without running it, for what it imports and uses (§ 3;
   [ADR 0021](../decisions/0021-definitions.md),
   [ADR 0022](../decisions/0022-one-prep-step.md)).
3. An observables part's `observe.py`. femkit runs its functions only in
   its observe stage, after a case's solve, in that stage's calculation
   folder, in `postprocess`, in one process of their own, with a time
   limit. Its hash is recorded. It is read for its functions without
   running it (§§ 5.2, 10.1;
   [ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)).
4. With T, an output translator. It runs as `observe.py` is run, in its
   translate stage. The person's own runs in `postprocess`, as `observe.py`
   does ([`workflow.md`](workflow.md) § 2.4).

### 8.5 Developing post-processing

A case's post-processing is an observables part's script. A changed
observable runs its observe stage again, on the solve's kept run, which it
never rewrites. It never runs the solve again (§ 10.1). A post-processing
`step` or `hook` of the solve itself is developed by a job of its own,
whose inputs are an earlier run's outputs. So it runs reviewed, and never
rewrites the earlier run.

## 9. Preparation

### 9.1 The engine boundary: each engine's parser

**Each engine has one parser** (the person, 2026-11-28: "it should be a
modularized approach called parser which will be engine specific and with
unifed api and contract of what to exposed eventually to the user";
[ADR 0027](../decisions/0027-the-translation.md) decision 22). It is one
module of the engine's package, `femkit/engines/<engine>/parser.py`. It is
the only code that knows the engine's formats. It implements one unified
API, declared once, `femkit/engines/parsing.py`:

| function | takes | gives | runs |
|---|---|---|---|
| `write(handed)` | A case's structure, as the framework built it: its groups by name, materials, physics, numerics, a field's formula or data. Each value is converted into the engine's units, with its origin (`form.Handed`, below) | The **form** of the engine's input (`form.Form`, below). femkit renders it and checks it: Elmer's input file; for an engine whose input is a program, NGSolve, the case's tables, which femkit's main loop for the engine reads (below) | In femkit's own process, at prep, in its plan |
| `status(run)` | The run, as `parsing.Run` holds it: the engine's log, the command's exit code, and the run's messages, none where it wrote none (below). `parsing.py`'s generic status then joins the record with the run's parameters as the form asked them | The **run-status record** (below) | In the solve's run, after its command, however it ended: the solve stage's check |
| `read(source)` | The engine's result files: those its solve's form says it writes, each by its role and SHA-256. Also the run-status record, and each handed group's regions from the engine's mesh report the solve read (`parsing.Source`) | The **standard form**, `form/nodes`: an xarray Dataset, held by the one check to the form's declaration and kept by the one store. It is the same for every engine, and it is what the person's `observe.py` reads | As a stage of the `read` kind, in the environment its engine's definition names for its read: `postprocess` for Elmer, where meshio reads VTU, and for NGSolve, where NumPy reads the nodes its main loop exported ([`workflow.md`](workflow.md) § 2.1) |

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

- for `write`: a handed case, and the entries its form must hold;
- for `status`: a log the engine wrote, measured, with its exit code and
  the record it must give;
- for `read`: result files the engine wrote, measured, each by the role its
  read is handed it under, with the log of the run that wrote them and each
  group's regions. It also holds the standard form they must give: its
  nodes, its groups, and a coordinate's least or greatest over a group's
  nodes, `left.x.max`. The read runs as its stage runs it, in the
  environment its engine's definition names for its read, so in the engine
  tier ([`testing.md`](testing.md) § 1).

So adding an engine is its package and its declared plan, and the test
takes it without an edit.

Engine code imports only the standard library, `femkit.core.process`,
`femkit.core.clock` and its own package ([`framework.md`](framework.md)
§ 1). What a read needs of its environment is imported in the function that
reads. In a job, engine code runs with `form.py`, `parsing.py` and the
stage programs' modules beside it, and `reporting.py`, which writes and
reads a run's messages (below). Every document crossing the boundary is
defined once, in the standard library only, with a `schema` number, in
`femkit/engines/`:

- what `write` is handed, and the form it returns, with the markers femkit
  renders: in `femkit/engines/form.py`, the one home of the form's schema,
  as the check summary is in `femkit/engines/summary.py`
  ([`definitions.md`](definitions.md) § 5.3);
- the run-status record and every stage program's documents: in
  `femkit/engines/stages/documents.py`. That module builds and checks each,
  and lies beside every femkit program that runs in a job;
- for an engine whose input is a program, the case's tables: the levels
  their sections lie at and their schema number, in the engine's
  `solve/tables.py`, which its parser's `write` and its library both
  import (below). The sections themselves are the closed list its
  definition declares ([`translation.md`](translation.md) § 6.4).

"The input writer" in what follows is the parser's `write`, and "the reader
of a solve's log" is its `status`. Elmer's parser is built; NGSolve's is
not yet (plan § 4, checklist item 14g). With the map (plan § 4, T, "The map"), the input
writer becomes the engine's grammar, which spells what the engine's map
decides and decides nothing itself ([`translation.md`](translation.md)
§ 7).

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
- `norm`: a result norm by each solve, where the engine gives one.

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

**The reporting module, for an engine whose input is a program.** It is
written now, and built with NGSolve's parser (plan § 4, checklist item
14g) (the person, 2026-11-28:
"since ngsolver will involve more scripting, then the script should provide
unified api to log/provide output messages for the parser for ngsolver (as
a presentation of results in the UI) to understand, mimicing/mirroring what
elmer provides, other than the actual data storage"). It is a small
standard-library module of femkit's, `femkit/engines/reporting.py`, a
module of the main loop's entry in `programs.toml` and of every parser's.
femkit's main loop and library for the engine call it:

| call | records |
|---|---|
| `start(engine)` | the file's first record: the schema of its records, and the engine |
| `step(name)` | a step begins, by its name; the one before ends, its time measured from the clock of the process |
| `iteration(n, residual, solve=None)` | a solver iteration's number and residual |
| `converged(flag, solve=None)` | whether a solve converged |
| `values(entries)` | the values the engine used, each with its section and its key in the tables, read back from the engine's own objects before it solves, where they hold it |
| `norm(value, solve=None)` | a result norm |
| `error(message)` | the run ends on an error, with its message. The main loop records it when an exception ends the run, which then fails |
| `done()` | the main loop reached its end |

Its records are **the run's messages**, `messages.jsonl`, a record of the
run as its log is, never a document of the documents module, which writes
each document once, whole. The module is their one home: it writes them
and reads them, **one JSON record a line**,
`{"record": "step", "name": "assemble", "time": 0.12}`, the shape of
femkit's event logs ([`core.md`](core.md) § 6). Each record is flushed at
once. A run of NGSolve's is one process with 14g; with ranks, not built,
the first rank alone writes. A last line cut short, by a run stopped while
writing it, is dropped, as the earlier tool drops a block with no end. The
records go to a file of their own rather than as a prefix in the run's
log, since the engine's libraries write to the same log unprompted. The
solve's check is handed the file, `{messages}` ([`workflow.md`](workflow.md)
§ 2.1), and `parsing.Run` holds its records beside the log and the exit
code: none, where the run wrote none, as Elmer's runs write none. That
engine's parser's `status` reads them into the same run-status record as
Elmer's parser reads Elmer's log into. An `error` record is the run's
reason. `done()` absent is a run stopped before its end.

**An engine whose input is a program**
([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md);
the person, 2026-12-03: "a set of standard api … to correctly define
boundary conditions through a data table rather than … a script generator
from scratch", and "a master/main loop … which would have a
table/registration of groups of equations with the sequence how to solve
each one … and feed back their results which will be coupled at the main
loop"). NGSolve's input is a Python program. femkit writes no code for it.
What femkit writes for a case is its tables. The program that reads them is
femkit's own, the same text for every case.

- **The tables**, `tables.toml`, are the form's one file. They are
  rendered and checked as every input is (below): sections and their
  entries, each value's origin written as a comment directly above it, and
  the parameters block between its markers. So the preview, the second gate
  and `bash run.sh --dry-run` show and hold them as they do Elmer's
  `case.sif`. NGSolve's parser's `write` places each section at the level
  its definition's `sections` gives it, by the layout of those levels,
  `solve/tables.py`:
  - `[case]`: the tables' schema number, the mesh's file, the dimension,
    the coordinates' scaling, the steps in the order to solve them
    (`steps`), and the file the solve exports to;
  - `[constants]`: each constant the physics take;
  - `[steps.<step>]`: the step's kind, its physics and, from M9, the steps
    it takes from (`takes_from`);
  - `[steps.<step>.<physics>]`: the physics' formulation and the meaning
    of its dimension;
  - `[steps.<step>.numerics]`: its element and its solver, in NGSolve's
    words;
  - `[steps.<step>.<physics>.<section>.<group>]`: each value applied on a
    group, in the section that names how femkit's library applies it:
    `fixed`, `flux`, `source`, `coefficient` or `natural` (below).

  ```toml
  [steps.potential.electrostatics.fixed.right]
  # from physics:electrostatics:conditions.right.value, from project:definitions.bias: potential, phi = value (femkit); value = value (ngsolve)
  value = 1.0
  ```

  Each value is in its row's unit, and its row's sign is applied by the
  grammar at prep ([`translation.md`](translation.md) § 2). The comment
  above it keeps the value as written. The library applies no unit and no
  sign. A condition the weak form holds with no term of its own, such as
  an insulating face, is its section alone, with no entry, as Elmer's
  condition with no value writes its section alone. Each parameters row
  names its value by its section and its key. So the value's `used` key,
  `steps.potential.electrostatics.fixed.right :: value`, is the one every
  engine's check joins by.
- **The solve's programs** are femkit's, by the one registry
  ([`workflow.md`](workflow.md) § 2.1). The main loop,
  `ngsolve/solve/main.py`, is an entry of `programs.toml`, which NGSolve's
  definition names for its solve (`[parser] solve`, § 6.1). Its modules
  are femkit's library, `ngsolve/solve/femkit_ngsolve.py`; the tables'
  layout, `ngsolve/solve/tables.py`; one module for each formulation,
  `ngsolve/solve/formulations/<formulation>.py`; and `reporting.py`.
  `job prepare` copies each into the calculation folder, under its file's
  last name, with the modules beside every program, and records its
  SHA-256 and serial ([`jobs.md`](jobs.md) §§ 1.1, 3). Each is an entry
  with its own serial, recorded with its copy, never in what the solve is
  made from
  ([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).
  The form's `command` names the main loop by its path,
  `{python} ngsolve/solve/main.py tables.toml {messages}`, rendered as
  every program's argument is: `{python} main.py tables.toml
  messages.jsonl`. So the messages' name has one home, the catalogue of a
  run's files, as the check is handed it. The load checks
  that each formulation NGSolve's definition declares has its module among
  the main loop's.
- **The main loop**, `main.py`:
  1. reads the tables, with `load`, and the mesh, with `mesh`;
  2. runs down the tables' steps, in their order. For each step, it takes
     each of its physics' parts from the module of the formulation the
     tables name for that physics, and solves the step by the one call
     `solve(case, step, mesh, parts)`, inside NGSolve's task manager, on the
     threads the run was given: the environment's thread variables, which
     the run script exports ([`jobs.md`](jobs.md) § 4, block 10). Which
     variable NGSolve reads is measured with 14g;
  3. keeps every field a step returns, by its name, and hands a later step
     the fields its `takes_from` names (§ 4.5);
  4. repeats the steps, where the study repeats them, until the change
     between two rounds is below the study's tolerance, in at most the
     rounds it allows (§ 4.5; built after M9);
  5. exports the fields, and ends with the reporting module's `done()`. An
     exception that ends it is recorded by `error()`.

  It reads no wall. A run past its wall is stopped as every engine's is,
  and whether an engine can stop on it is not measured
  ([`jobs.md`](jobs.md) § 4, block 10).

  Where NGSolve's plan declares the engine's own loop over a case's sets
  ([ADR 0032](../decisions/0032-one-job-per-case.md) decision 3), the main
  loop also runs the steps for each set. That is not measured yet, and
  NGSolve's plan says `femkit` until it is.
- **One module for each formulation** answers one call,
  `parts(case, step, physics, mesh, fields)`. Given its step's and its
  physics' tables, the mesh and the fields earlier steps produced, by name,
  it returns its parts: its unknowns' spaces, its terms, and its fixed
  values, built with the library's functions. It states only that
  formulation's weak form, in femkit's convention, as its science document
  writes it, and is never generated. The main loop finds it by the
  formulation the tables name for the physics, never by the physics' own
  name, which is the person's. The library never calls a module.
- **A step's solve**, the library's `solve`, assembles the parts it is given
  into one system, with each coupling's terms once couplings are built
  (§ 4.5). It solves the system as the step's kind says, with the solver
  its tables name, and returns the step's fields by their names. A
  `stationary` step is built first; each other kind comes with the first
  physics that needs it.

**femkit's library**, `femkit_ngsolve.py`, holds one API. The main loop
and every module build through it. Each function takes the case, then the
step and the physics where it reads their tables, then the mesh, and
builds one piece in NGSolve's own objects:

| function | takes | builds |
|---|---|---|
| `load(path)` | the tables file | the case: the tables, read by Python's `tomllib`, its schema number checked against the tables' layout |
| `mesh(case)` | `[case]`'s mesh and scaling | the mesh its plan made, with every group's name, its coordinates scaled into the engine's length unit. How Netgen's mesh is scaled is measured with 14g. Order 1 with 14g; a curved mesh comes with slice 2 |
| `setting(case, step, physics, key)` | the physics' own section | one of its settings, such as the meaning of its dimension |
| `space(case, step, physics, mesh, unknown)` | the step's numerics; the physics' `fixed` sections | the unknown's space, its element and order from the numerics, held on every fixed face |
| `coefficient(case, step, physics, mesh, property)` | the physics' `coefficient` sections | the property as a coefficient over the bodies |
| `constant(case, name)` | `[constants]` | the constant's value |
| `fixed(case, step, physics, mesh, solution)` | the physics' `fixed` sections | the unknown's field set to each face's value |
| `fluxes(case, step, physics, mesh, test)` | the physics' `flux` sections | the sum of each face's term |
| `sources(case, step, physics, mesh, test)` | the physics' `source` sections | the sum of each body's term |
| `solve(case, step, mesh, parts)` | the step's kind and numerics | the step's solve: its fields by name |
| `export(case, mesh, fields)` | `[case]`'s export file | `nodes.npz`: `x`, `y` and, in 3-D, `z`, each node's coordinate in the engine's length unit; one array for each field, by its name; and `in_<group>` for each group, whether each node lies in it. This is the file's one home; NGSolve's read takes it so |

Each function reports, through the reporting module's `values`, every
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
  a step, a physics and the numerics. They are the closed list of its
  input's sections, each with its level, and a row names its section and
  its key as Elmer's names its section and keyword
  ([`translation.md`](translation.md) §§ 6.2, 6.4). A word's row — a
  dimension's meaning, a step kind, an element's family and degree — names
  its key in the tables and NGSolve's word, as Elmer's names its keyword
  and its word.
- **One step first.** What femkit hands an engine, `form.Handed`, holds one
  physics and one step, as a study holds one step until several are built
  (§ 4.5; plan § 4, M9). So the tables hold one step with one physics, and
  the main loop runs once. The tables' sections already name the step and
  the physics. So more steps, and a step of several physics, fill the same
  file. What femkit hands for them is designed with couplings (after M9).
- **A physics of the person's** is a module of their own answering the
  same `parts` call, with the same library. The main loop runs it as one of
  its step's physics. A study naming one is a customization (§ 8), not
  built yet (plan § 4, M8).
- **Its read** takes `nodes.npz`, the file the main loop exported, and
  gives the standard form from it, in `postprocess`. Which file and which
  environment were chosen, not measured; they are measured when it is
  built.

**Each program's version**: the parser, the main loop and its modules
are entries of `programs.toml`, each with its serial number
([`workflow.md`](workflow.md) § 2.1;
[ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).

Not built yet: NGSolve's programs, with checklist item 14g (plan § 4).

**What it is handed** ([ADR 0027](../decisions/0027-the-translation.md)
decision 4, the earlier tool's parameters, each handed with its reason) is
one fixed set of facts, the same for every engine, which the framework
builds.

- Every value is handed **in the unit the engine takes it in**, converted
  by femkit's one converter of units ([`core.md`](core.md) § 11). This is
  the one rule, stated here alone:
  - a value that a row of the engine's translation table holds (§ 6.1) is
    handed in the unit its row says its keyword takes;
  - any other value, such as the coordinates' scaling, or a value its
    writer refuses for want of a row, is handed in the base units the
    engine's definition declares, `Units.in_base`.
- Each value is a **parameter** with its **origin**. The origin is the
  address of the field that states it and, where that field names a
  definition, the definition's: `physics:electrostatics:conditions.right.value`
  from `project:definitions.bias`. For a parameter no field states, the
  origin is the engine's declared default, with why it holds.

What an engine cannot use, it leaves unread. It is never a branch of the
framework:

| it is handed | holds |
|---|---|
| the case | Every value of `case.json` (§ 5.3) that the physics, the materials and the numerics name ([ADR 0032](../decisions/0032-one-job-per-case.md) decision 1), converted. Each is taken at the set of its loop the input is written for, or at each set (below). Its dimension's meaning is handed, which its writer spells by its row of the engine's `[inputs.meanings]`. A field's formula is handed as its tree, converted by the core, and handed with its operators ([`core.md`](core.md) § 11.1). Data is handed as a reference to its file: the person's netCDF file, or the study's kept values with its variable and the case's point. The reference names the file by its name in the solve's folder, where it is copied as an input. The reference comes with the factors from its unit and its coordinates' to the engine's. Where the engine's reader takes data in another form, the data itself is handed too, read by the core's one netCDF reader (§ 3). The component's frame is handed with **the coordinates' scaling**: the factor from the frame's unit to the engine's length unit. It is one converted value with its origin, the frame's `unit`, since the engine's mesh is in the frame's unit |
| the step | The study's step the solve solves: its name, its kind, and the physics part it solves, by its name, with that part's formulation (§ 4.5). NGSolve's tables are keyed by the two names, `[steps.<step>.<physics>]`. Elmer's input reads the kind alone |
| the materials | Each assigned group's properties, taken at the case ([`materials.md`](materials.md) § 6). Each is handed by its name in the property list, converted by the rule above. Its origin names the dataset, femkit's property and the engine's translation: `material:dielectric_2, its dataset demo_value: relative_permittivity = value (femkit); Relative Permittivity = value (elmer)` ([`materials.md`](materials.md) § 8). A property whose dataset is no single value is refused by name, `unsupported` (§ 7) |
| the conditions and sources | Each condition and source the physics states, in femkit's convention. That convention is what its kind fixes, its formulation's `defines`: the quantity, the normal and the sign its value takes, each written out ([ADR 0027](../decisions/0027-the-translation.md) decision 24). Each value is converted by the rule above. Its origin names the field, femkit's definition and the engine's translation: `normal_flux, n.D = value, n outward (femkit); Surface Charge Density = -value (elmer)` |
| the engine's translation | Its definition's tables, every field written out, each row measured or declared not measured (§ 6.1). `[inputs.conditions]` and `[inputs.sources]` give, for each kind it takes, each parameter's keyword, the sign femkit's value takes there, and the unit the keyword takes. `[inputs.properties]` and `[inputs.constants]` give the same for each material property and each constant it takes. `[inputs.meanings]`, `[inputs.steps]` and `[inputs.elements]` give each word's keyword and the engine's own word. Its writer applies them generically. A kind, a property, a constant, a meaning, a step kind or an element with no row is one it cannot take. Its writer refuses it by name, `unsupported`, and prep is refused (§ 7). For an engine whose input is a program, its sections, each with its level ([`translation.md`](translation.md) § 6.4; checklist item 14g). So a solve is made from what it reads of its engine's definition through these alone ([`workflow.md`](workflow.md) § 4) |
| the groups | Each group the physics and the assignment name, by its name, with its dimension, and whether the engine's mesh keeps it. The mesh keeps it where the conversion that makes that mesh hands it ([`geometry.md`](geometry.md) § 8). Every group is kept where no conversion makes the mesh. A group is a body where its dimension is the frame's, and a boundary otherwise ([`geometry.md`](geometry.md) § 7). Its name is what its engine resolves to its own region numbers when it runs. Its writer refuses by name, `unsupported`, anything stated on a group the engine's mesh does not keep, such as a condition on a point, in Elmer (§ 7). So does a material on a boundary or a condition on a body, where femkit's translation for the engine writes a material in a body's section alone and a condition in a boundary's alone, as for Elmer. This is the one statement of what an engine's writer does with a group; every other text points here. The writer is never handed its region IDs. Only the run of the block that makes the engine's mesh tells them, and that block's report alone holds them ([`geometry.md`](geometry.md) § 8) |
| the numerics | The study's numerics, as the case holds them: the element's family and its degree, and the linear solver's kind and tolerance. The family and the degree are each a value of its own. So a writer refuses by name a family it cannot write, and never assumes one (the person, 2026-11-29, as in [ADR 0027](../decisions/0027-the-translation.md) decision 24: "explicit is better than implicit") |
| the engine's statements | The engine-only options and truncations the study states under the engine's name, `[solve.<engine>]`, and the match report's lines |
| the mesh | The name the solve's run reads its mesh by: its share's placed name. That is `mesh` for Elmer's folder, `mesh.msh` for Gmsh's file, and `mesh.vol` for Netgen's ([`jobs.md`](jobs.md) § 2) |
| what it writes | Each artifact type the engine's definition says a solve of the formulation writes (§ 6.1), with its file as `artifacts.toml` declares it. `artifacts.toml` is the one home of that path ([`workflow.md`](workflow.md) § 2.2). The writer names its solve's outputs by it. For Elmer, the results folder and output name, `Results Directory "results"` and `Output File Name = "case"`, come from `results/case_t0001.vtu` |
| the engine's defaults | Each parameter its input reads that no field states, with the default its definition declares and why it holds (§ 6.1) |
| the engine's syntax | Its syntax table for a field's formula, from its definition (§ 6.1). The one speller of a formula, in `femkit/engines/form.py`, writes a tree by it. The writer calls that speller, and never spells an operator in code |

**A case's loop is run as the engine's plan says**
([`definitions.md`](definitions.md) § 4.8, `[plan.solve] loop`;
[ADR 0032](../decisions/0032-one-job-per-case.md) decision 3). This is not
built yet (plan § 4, checklist item 14b).

- **Where the plan says `femkit`**, the write is handed the case at one
  set, once for each set, in the loop's order. Each form is rendered and
  checked as any form is. So the solve's input is one input for each set,
  and femkit's run of the solve runs the engine on each in turn. This is a
  run of sets, the earlier tool's run of points. Each set's files are in a
  folder of their own in the run, named by its values. The run's state,
  its count and its launch again are [`jobs.md`](jobs.md) § 5.6's. The
  status is read for each set.
- **Where it says `engine`**, the write is handed the case with every set.
  Each set's values are its parameters, and each set's origin is its place.
  The write's one form loops over the sets, and writes each set's files in
  the folder femkit names for it. Its status gives a record for each set.

A case with no loop is one set, and its solve's run holds no set's folder.
The read gives one standard form for each set. Elmer's plan says `femkit`.
Whether Elmer loops in one run of its own is not measured. NGSolve's way
comes with its plan (plan § 4, T).

**What it returns — the form**:

| slot | holds |
|---|---|
| `files` | Each file of the input, by its name: its **members** in order, with the file's comment marker: the engine's syntax for a line femkit adds. A member is one of two things. A **section** is its heading and its entries. Each entry holds the parameters it spells, by the handles they were handed under: one, or several where one line of the engine's spells several values, as Elmer's `Element = "n:1"` spells the element's family and its degree. Each entry also holds its line: its keyword and the handed values, in the engine's own syntax. It never holds a value it computed, or an origin of its own. A **block** is text no entry says, written as it is |
| `command` | The argument list that runs the solver on them, in the core's one grammar ([`core.md`](core.md) § 2.1): `{python}` for a script |
| `writes` | The artifact types this solve writes, of those its engine's definition declares (§ 6.1) |
| `parameters` | A row for each parameter the engine reads that the formulation, the numerics or the engine's statements name, by its handle. Each row gives its name in the engine, its declared default, and what the case asks, those left at the default among them, and each data's interpolation. These are the earlier tool's effective parameters, as asked |
| `refused` | Each element it cannot write: a finding naming the element by its address. An input writer behind its engine's declared abilities is refused, never silent |

**"Nothing" is an answer.** A slot an engine has nothing for holds its
empty value: no block, no parameter of its own, no file beside its input.
The plan records it as nothing. It is never a slot left out, and never a
branch of the framework.

- **Pure, and the engine's.** It writes nothing and reads nothing, so the
  same facts give the same form. It converts nothing and names no origin.
  It spells what it is handed, as the earlier tool's engine is handed each
  parameter with its note and returns its line. It is its engine's
  parser's `write`. There is one parser for each engine, which the engine's
  definition names (`[parser]`, § 6.1). It writes each formulation the
  engine declares, and refuses by name one it does not. The interface
  version a customization names (§ 8.2) is settled with customizations
  (plan § 4, M8). Its **writer** is its files: the parser,
  `femkit/engines/form.py` and femkit's renderer. They are femkit's code, so
  a solve's identity holds none of them, only everything the writer is
  handed that can change ([`workflow.md`](workflow.md) § 4), and never the
  text; the serial of each file a solve runs is recorded with its copy
  ([`jobs.md`](jobs.md) § 3).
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
  row's default and what the case asks, fenced by markers declared once in
  `femkit/engines/form.py`. So a person opening the input reads where each
  value came from beside the value, with no record to look up.
- **It runs at prep, in femkit's own process**, as a declared pure
  computation of the plan ([`api.md`](api.md) § 3). `study prep`'s stages
  step calls the input writer for each solve it would write, and renders
  its form. So the plan holds every file's text. The preview shows the
  input and every refusal before anything is written. Apply writes exactly
  that text ([`workflow.md`](workflow.md) § 7). Nothing in it waits on
  another stage's run, since the input names its groups. So prep writes
  every solve with the other stages
  ([ADR 0027](../decisions/0027-the-translation.md) decision 5).
- **The check, the second gate.** In the same plan, femkit verifies every
  spelled value and its origin.
  - Each parameter it handed that the formulation, the numerics or the
    engine's statements name is spelled by an entry, or named in
    `refused`. None is dropped silently.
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
    mesh folder, which the solve shares (below).
  - The file apply writes is the text the check read, its SHA-256 in the
    plan.
- **What the engine used is read from the engine, never echoed.** The
  **effective parameters** are each row of the form's `parameters`: its
  default, what the case asked, and what the engine used. Where the engine
  has its own reading of its input, they are written into its run's log
  before the solve starts. An NGSolve script reads back its own objects
  once set, before it solves, as the earlier tool's script reads back its
  own. Where the engine has none, what it used is read from its log after.
  Either way, the solve's check, its engine's reader of a solve's log and
  status, reads them, beside whether the solve finished and its solver
  converged. It writes them into its log, the run's `check.log`, with
  `not reported` where neither says ([`jobs.md`](jobs.md) § 4, block 13).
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
    from its run's folder, with its mesh shared as a link named `mesh`
    ([`jobs.md`](jobs.md) § 2). ElmerSolver reads it serially and on two
    ranks alike.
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
    `results/case_t0001.vtu` on one rank. The VTU is written by the
    `ResultOutputSolver` its input names, with `Output Format = vtu` and
    `Output File Name = "case"`; there is no VTU otherwise. That file is
    the one `artifacts.toml` declares for `solve/elmer-vtu`. Elmer's
    parser takes the folder and the name it writes from it, and refuses by
    name a file not of that form. On two ranks it is
    `results/case_t0001.pvtu`, with one piece per rank,
    `case_2np1_t0001.vtu` and `case_2np2_t0001.vtu` (as measured earlier
    that day, confirmed).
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

    Without it, the VTU carries no cell data. meshio 5.3.5 in
    `postprocess` reads the one-rank `.vtu`: its `potential` at each node,
    its cells and their `GeometryIds`. It does not read the `.pvtu`: it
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
    Elmer's definition's `[inputs.elements]` row spells a first-degree
    Lagrange element so: the one line spelling the element's family and its
    degree, each handed. Its writer refuses by name another degree, and any
    family but `lagrange` (§ 6.1).
  - **Its coordinate system** has no measurement, for a 3-D frame, `full`,
    or for `axisymmetric`. These are `Coordinate System = Cartesian` and
    `Axi Symmetric`, as its writer wrote them before its table held them.
    No 3-D run and no axisymmetric run of femkit's is recorded. Which
    coordinate Elmer takes as the radius, against the axis the component's
    `[frame.symmetry]` names, is not measured. The axis is not handed to
    its writer (plan § 4, T).
- **NGSolve's script, measured 2026-11-28 and 2026-12-03 with
  NGSolve 6.2.2606.** Its library reads the mesh its plan's route made
  ([`geometry.md`](geometry.md) § 8): Netgen's `mesh.vol` on the route from
  the geometry, every group's name kept; the MSH 2.2 shared as `mesh.msh`,
  by Netgen's `ReadGmsh`, on the route from a component's own mesh. A
  matrix's `Inverse()`, without a solver named, aborts the process unless
  MPI was started. So a solve's tables always name its direct solver,
  `sparsecholesky` or `umfpack`, from its solver's row, and the library
  holds no solver of its own.
- **A value varying in space** reaches the engine in its own form:
  - a field's formula, as Elmer's MATC expression in the SIF and as
    NGSolve's CoefficientFunction in the script. It is the tree femkit
    converted, spelled by the engine's syntax table. Each definition in it,
    and an angle a function reads, is already converted by femkit
    ([`core.md`](core.md) § 11.1). Its coordinates are the engine's own, in
    its length unit, since the engine reads its mesh scaled by the one
    factor it is handed. So the writer converts and scales nothing;
  - data, in the form the engine's reader takes: NGSolve's
    `VoxelCoefficient` on a regular grid, and Elmer's file of points for
    `DataToFieldSolver`, which its writer renders from the data it is
    handed (§ 3).

  Each form measured is § 6.1's. Not measured yet:
  - each function's spelling beyond `sin`, `cos` and `pi`, held to the
    formula's values at given points before an ability declares it;
  - how NGSolve's script states the coordinates' scaling. Elmer's,
    `Coordinate Scaling`, is measured above;
  - Elmer's `DataToFieldSolver` run;
  - how the array reaches NGSolve's script: the netCDF file read there, or
    a form its writer renders (plan § 4, T).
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
  - NGSolve selects a region by its name.

  **A misspelt name is dropped by both engines without a word.** Elmer
  exits 0 with a wrong answer: the misspelt boundary is left free, and the
  potential is 1 V everywhere. It says so only at `Max Output Level = 20`
  (`Could not map name to Body nor BC`). NGSolve leaves the boundary free,
  its held degrees of freedom fewer (133 free of 144, against 122). So
  femkit checks, before the engine runs, that every group name the input
  uses is among the names of the mesh the solve reads, as the engine's mesh
  report lists them: Elmer's `mesh.names`, NGSolve's region names. This is
  the solve stage's names check, a program run in its run before the
  engine (`before`). Its refusal names each name missing
  ([`workflow.md`](workflow.md) § 2.1; [`jobs.md`](jobs.md) § 2). At
  `project check`, the names a physics uses are already held to the
  component's promised groups (§ 5.1).

  **A group sharing a piece with another.** NGSolve gives each element one
  name. How its input names such a group, read by the engine at run time,
  is not measured. Nor is what ElmerGrid does with an element in two
  groups. T measures both, the latter with two overlapping face groups on
  the square. Until each is measured, a statement on a group sharing a
  piece with another is an `unsupported` line in that engine.

**What femkit reads of a solve** is its log and its status, through its
engine's reader: whether it finished, whether its solver converged (the
engine's own word), and what it reports of the values it used. It also
reads whether the files its form says it writes are there (§ 6.1).

**A solve that finished without converging is `finished`, with a
warning.** Its command exited 0 and its outputs are there, so its check
passes. The check writes `not-converged` among its warnings, and
`converged`, true, false or `not reported`, in its record
([`jobs.md`](jobs.md) § 2). This is the earlier tool's rule, with
"converged" a column of its own. `case list`, `case show`, `result show`
and `result compare` show it beside each solve, and its fidelity says it
(§ 10.1). Where the engine stops on it, as Elmer's linear solver past its
iteration limit does, the run is `failed`, with the engine's reason.

femkit never reads a field's values. A field reaches a result only through
the person's script, or through a standard form an output translator gives.
Each is a party with its own contract (§ 10.1).

### 9.2 Geometry and the engine's mesh

A case's geometry is the first stage of its pipeline
([`workflow.md`](workflow.md) §§ 2–5). It is a calculation folder of its
own, in the study's run folders. It is made once per content, and shared by
the study's cases that need the same one. It is the study's own, and holds
nothing of an engine. So every engine that solves the study reads the same
one, and two studies never share one
([ADR 0020](../decisions/0020-each-engine-its-own-stages.md), as
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 1 amends it).

The mesh is the engine's: its plan realises the study's recipe its own best
way ([`geometry.md`](geometry.md) § 8;
[ADR 0027](../decisions/0027-the-translation.md) decision 1). Elmer's is a
Gmsh meshing stage, then an ElmerGrid conversion, each in its own
environment, keyed by the engine, in its case's job
([`workflow.md`](workflow.md) § 5). NGSolve's is Netgen, in a meshing block
of its plan, run in the `ngsolve` environment.

The block that makes the engine's mesh writes the report of each handed
group's regions, as the engine names them. The solve's names check reads
the report. An observe stage hands it as `case.groups.<name>.regions`. The
block's own check holds it to the engine's mesh. The solve shares the
engine's mesh and the report at its launch. Its input names groups, so prep
writes it whether or not any meshing stage has run (§ 9.1).

### 9.3 prepare and finalize

`study prep --engine E` writes each case's solve stage in the engine `E`,
with every other stage of the study, as a stage kind of its stages step
([ADR 0022](../decisions/0022-one-prep-step.md);
[`workflow.md`](workflow.md) § 7). A line of its case that is `unsupported`
refuses the prep, until T holds the solve back instead (§ 7).

- femkit renders the input from the engine's input writer's form, in the
  plan. That is the one run of that writer for the solve.
- It checks the input before anything is written (§ 9.1).
- It writes each file at the top of the solve's folder, by the name the
  form gives it.
- It also writes `stage.json` and `job.toml`.

With M8, the engine package's finalizers apply the customizations, and
they are checked the same way. The finalizers merge overlays by name, swap
replaced artifacts, and place hooks where the rendered input calls them.

`job.toml` carries all the job needs, and nothing it must read elsewhere.
It holds the prepared case's fields of [`jobs.md`](jobs.md) § 2, with the
counts of the study's `[solve.resources]` and its job's queue, wall and
memory ([`workflow.md`](workflow.md) § 5). For a loop femkit runs, it also
holds the loop's sets ([`jobs.md`](jobs.md) § 5.6). The request names the
chosen engine's environment (`elmer`), and `gpus > 0` selects its `-cuda`
twin, as the catalogue resolves it ([`framework.md`](framework.md) § 5;
[`jobs.md`](jobs.md) § 3, step 4).

### 9.4 What a solve was prepared for — `stage.json`

A solve stage's `stage.json` holds what it is made from
([`workflow.md`](workflow.md) § 4), each held there once:

- its case's values it is handed, every set of its loop among them;
- its engine, and the environment it resolves to;
- the IDs of the stages it takes its mesh from;
- what its writer is handed of the engine's definition: its rows, its
  units, its syntax and, for NGSolve, its sections.

It holds no install fingerprint and none of femkit's code: how the
environment is installed, and which build of femkit wrote the input, are
not what a solve is made from. The serial of each of femkit's files it runs
is recorded with its copy, in the folder's `prepared.json`
([`jobs.md`](jobs.md) § 3;
[ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).

Beside these, it holds `prepared`: the one record of what the solve was
prepared for and what it made
([ADR 0027](../decisions/0027-the-translation.md) decision 10). It holds
none of those again. It holds:

- the study. Which build of its environment a run entered, its lock hash
  and engine version among it, is the run's own record, `started.json`
  ([`jobs.md`](jobs.md) § 4, block 9), never the stage's;
- the match report as it stood, every customization applied, each with its
  hash, the truncation and the engine-only options. It never holds its
  resources, which its request alone holds ([`jobs.md`](jobs.md) § 2);
- the input writer's interface version, the abilities' digests, where each
  material was found (the project or the library) with its file's hash,
  and the coordinates' scaling. It holds nothing an observables part says
  (§ 5.2);
- every file of the input as femkit rendered it, with its SHA-256. With
  M8, it also holds each file a customization changed, and which differ;
- the command, its declared variables, and the files its form says the
  solve writes.

Each value's origin, and the parameters as asked, are in the input itself
(§ 9.1). What the engine used is in its run's `check.log`. Each group's
regions are in the engine's mesh report alone. No copy of any of them is
here. `case show` shows `stage.json` in words ([`workflow.md`](workflow.md)
§ 7), so the person never reads it as JSON. Built: the study, each file of
the input with its SHA-256, the command, the files its form says the solve
writes, and the coordinates' scaling. The rest joins with the match
(plan § 4, T) and customizations (M8).

**The request and `prepared.json` refer to it.** `job.toml` lists each
input with its SHA-256, and whether it was generated or customized. Folder
writing writes these from `stage.json`. They are what the jobs domain
checks and the run script verifies
([`jobs.md`](jobs.md) §§ 2, 4). `prepared.json` records the request's
SHA-256 with the files it records, so a request changed since makes the
folder `stale` ([`jobs.md`](jobs.md) § 3). No reader above the jobs domain reads
the request's copy. Every reader of what a solve was prepared for reads
`stage.json`. Not built yet (plan § 4, T): the request's inputs' hashes.

### 9.5 A solve's state

A case's solve is a stage, so its state is the stage table's
([`workflow.md`](workflow.md) § 6): one machine per subject
([`core.md`](core.md) § 7), over these facts:

- **a part the case rests on does not load, or has an error**: prep is
  refused, naming the file: `has-findings` for an error, and the door's
  `unloadable` for a file that does not load
  ([`projects.md`](projects.md) § 6; [`workflow.md`](workflow.md) § 7);
- **the study no longer makes the case**: its stages are no longer drawn.
  `case list` shows the case as no longer made, its stages kept with their
  runs (§ 5.3);
- **a line of its case is `unsupported` in its engine**, and no
  customization covers it: `held_back`, recorded by the prep that found it
  (§ 7; [`workflow.md`](workflow.md) § 6);
- **the newest run of the stage it takes its mesh from has not finished**:
  `waiting`, as [`workflow.md`](workflow.md) § 6 says it. The solve is
  written and placed in its job all the same;
- **no folder**: `to_prep`;
- **otherwise, its folder's state.** A change to what the solve is made
  from, which [`workflow.md`](workflow.md) § 4 alone lists, makes a new
  stage, never a `stale` one.

  A file of the folder that differs from what `prepared.json` records
  reads `stale` ([`jobs.md`](jobs.md) § 5.5), and prep prepares it again.
  Nothing an observables part says enters it (§ 5.2).

A job runs the preparation it was given: its own request and inputs,
checked by their hashes ([`jobs.md`](jobs.md)). `case list` is where a
solve that went `stale` after its job was made is seen.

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
prep wrote (ADR 0022). `job prepare` is for a folder outside prep's jobs.

### 9.7 Locks

Every operation that writes in a project, `study prep` or an analysis,
holds the project's lock. `study prep` also holds each stage folder's lock
as it prepares it. (A write to the global library is
[`materials.md`](materials.md) § 4's.) Each lock's subject is computed from
the path in the request ([`core.md`](core.md) § 5). A calculation folder in
a project is written by the jobs domain alone, under the folder's own lock.
A run's records are written by their one writer each ([`jobs.md`](jobs.md)
§§ 5, 5.1). `formulation verify` holds the locks of the demos it preps or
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
  again ([`workflow.md`](workflow.md) § 5). An observe stage launched alone
  again, once it ran, reads the newest run of what it takes from, which
  must be finished ([`workflow.md`](workflow.md) §§ 5, 6;
  [ADR 0027](../decisions/0027-the-translation.md) decisions 5, 19;
  [ADR 0032](../decisions/0032-one-job-per-case.md)).
  - **Its inputs** are the solve's newest run when it is launched, which
    must be finished, and which its run records. From that run, it takes
    the files the solve's form says it writes, each by the SHA-256 that
    run's check recorded, never the folder whole ([`jobs.md`](jobs.md) § 2;
    decision 9). It takes the engine's mesh report, and the geometry's
    `groups.json`, that the solve run read, through its record. It takes
    what each function's `takes` names: the standard forms its translate
    stages wrote, the case's values of its definitions, and the groups. The
    groups come with their dimensions, as `groups.json` records them, and
    their regions in the engine's mesh, from the report. Each function is
    handed them as `case` (§ 5.2).
  - **Its program** is femkit's. It runs the part's `observe.py` in
    `postprocess`, in one process with its time limit, and records the
    script's hash. It calls each observable's function once for each set
    of the case's loop, with `case` holding the case's values and the
    solve's files at that set. It checks what each returns (§ 5.2).
  - **Its outputs** are each observable's typed value over the loop's
    dimensions. Each loop axis is one dimension, named as a case's label
    names it ([`workflow.md`](workflow.md) § 7, step 5), with its values in
    SI as the coordinate. A group stepping together is one dimension, named
    by the group, and each of its axes is a coordinate on it
    ([ADR 0032](../decisions/0032-one-job-per-case.md) decision 4). The
    loop's dimensions are not built yet (plan § 4, checklist item 14b).
    The outputs are kept in its run as the case's results, `observables.nc`,
    by the one store of typed values (§ 3). Beside them is what the solve's
    run records: its truncation, the mesh's key, whether it finished and
    whether it converged, and its fidelity (below).
- **Its identity** is [`workflow.md`](workflow.md) § 4's. It holds no run
  of its solve. Adding or changing an observable makes the observe stage
  anew, and never the solve, since a solve depends on nothing observed
  (§ 9.5). A solve launched again leaves the observe stage as it is. The
  stage launched again reads the solve's newest run then, which must be
  finished, or the run `job launch --from` names ([`jobs.md`](jobs.md)
  § 2).
- **The solve's files are the engine's.** What a solve writes in its run,
  and in what form, is its engine's, which its definition declares
  (§ 6.1). A standard form of it is an output translator's, a party with
  its own contract ([`workflow.md`](workflow.md) § 2.4). What a script
  reads, and how, is the person's. femkit hands the locations and checks
  the values the script returns. It converts nothing itself. What only the
  solver computes, such as Elmer's region-wise absorbed power, reaches an
  observable as its solve writes it (plan § 4, M9).
- **Run by hand** means launching the observe stage's folder alone again,
  once it ran, as any member is launched alone again
  ([`jobs.md`](jobs.md) § 1.2). It is a new run of the same functions on
  the solve's newest run, which must be finished, or on the run `--from`
  names. It is never a second way of running the person's functions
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
- **Fidelity.** A solve's fidelity is its worst line's: `exact`,
  `approximated` (naming each approximation, a truncation included),
  `customized`, `unproven` (no proof recorded in its environment), or
  `custom-input`. While no match exists for it, it is `not matched`: that
  is before slice 5 builds the match (plan § 4, T). That is said wherever
  its value is shown, `result show` and `case show` among them, and
  `result compare` reads it so. Each observable computed from the solve
  carries its fidelity, beside whether its solver converged. `not converged`
  is named wherever the value is shown (§ 9.1). With the map (plan § 4, T,
  "The map"), a solve's fidelity also names each `left_out` line, and each
  line whose row no run has checked yet ([`translation.md`](translation.md)
  § 5).
- **What a run says, and what femkit proves.**
  - Process success and the solver's own convergence are a run's: the
    engine's word, read from its log.
  - Accuracy against an exact answer is femkit's proof of an ability, on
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
  node indices. It shows each side's fidelity, truncation and mesh beside
  the difference. It refuses a pair that does not solve the same stated
  problem (its conventions, its excitation normalization), and names the
  difference.

  **Two engines' solves of one study** are paired case by case, each case
  with itself, by its ID: the same case, its geometry and mesh the study's,
  solved by each engine. A case one engine has not solved, or whose observe
  stage has not run, is named with its stage's state, never compared. The
  others remain comparable. A benchmark is compared against its reference
  solution as its proof (§ 6.3).

Built: the observe stage, its identity, running it by hand, its results
kept, each solve's fidelity `not matched`, and whether it converged. The
comparisons are not built yet (plan § 4, T).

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
decision 3). Every engine solves from the study's geometries and meshes.
One engine may need another mesh: NGSolve, at a geometry order above 1,
needs Netgen's, which Elmer cannot take today. Then the two solve different
meshes of the one geometry, each engine's accuracy proven on its own
benchmarks, and the check compares them as they are. Whether a difference
is the meshes' is a study the person writes (plan § 4, T, M9).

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
| `project graph [--study S] [--mermaid]` | The project as a graph (§ 11.2), with its issues: the very check `project check` runs, its definitions computed. With a study, each group is wired through the study's pairing ([`web.md`](web.md) § 7.6). It is the structure, engine-neutral: no engine, stage or match line is on it ([`workflow.md`](workflow.md) § 1) | Nothing | `models` |
| `material import SOURCE FILE --as NAME --library\|--project PROJECT` | A new material from another source's file, never over or into one ([`materials.md`](materials.md) § 7). It takes exactly one of `--library` and `--project PROJECT` | The new material's folder, in the library or the project's `materials/` | `materials` |
| `study list` | A project's studies. For each, it says whether `study prep` can make its cases now and, if not, why. A study that uses a broken part reads *needs attention*, with one line naming the part, and offers no prep (§ 5.1). It also gives the engines that can solve each study: those whose plan realises its mesh (§ 5.1). These are the page's study and engine choosers ([`web.md`](web.md) § 8.6) | Nothing | `models` |
| `study prep STUDY --engine E` | Prep: a study's definitions computed and validated, its cases, every stage and their jobs, planned whole before anything is written. `--engine` names the engine that solves, and is required. Every stage its plan composes is written at once. A prep naming no engine is refused, `engine-unchosen`. Its next steps are prep with each engine that can solve the study ([`workflow.md`](workflow.md) § 7; [ADR 0022](../decisions/0022-one-prep-step.md)) | `cases/<study>/`, `computed/`, `runs/<study>/` | `workflow` |
| `study flow STUDY --engine E` | The study's workflow graph, drawn for the engine `--engine` names: every stage its plan composes. `--engine` is required, as prep's is ([`workflow.md`](workflow.md) §§ 1, 7) | Nothing | `workflow` |
| `case list` | Each study's cases under it, with their axis values, and whether the study makes each now. For a case it no longer makes, it shows the material data that changed. For each case, it shows its materials: where each name finds its material now, the dataset and its source ([`materials.md`](materials.md) §§ 4, 6). It shows each case's stages and their states ([`workflow.md`](workflow.md) § 6), and their match and preparation state in each engine that solves them. It names a study whose cases prep cannot make now, and why | No file, but a job's word ([`jobs.md`](jobs.md) § 5.1) | `workflow`, which reads stages ([`workflow.md`](workflow.md) § 7) |
| `case match CASE --study S --engine E`, `study match STUDY --engine E` | The match report in that engine (§ 6.2) | Nothing | `models` |
| `formulation verify FORMULATION --engine E`, `formulation record FORMULATION --engine E` | `formulation verify` preps a benchmark set's studies in that engine, on this machine, each in its template's demo. A demo missing, out of date, changed or no demo is refused, naming `project demos <template>` ([`projects.md`](projects.md) § 7). `formulation record` records its proofs from their finished runs' observables, each held to its exact reference within its accuracy tolerance. Its outcome is each value against its reference. It exits 1 where one failed (§ 6.3) | The benchmarks' stages in their demos. The proof record in the engine's environment | `results` |
| `analysis run` | An analysis (§ 10.2) | `results/` | `results` |
| `result show --study S --engine E [CASE] [--target NAME]`, `result compare --study S --engine A --engine B [--target NAME]` | `result show` shows a study's observables in one engine: one case's, or every case's. `result compare` compares one study's two engines' solves, case by case (§ 10.1, below). Each finds the study's observe stages for the machine `--target` names, chosen as `study prep` chooses it ([`workflow.md`](workflow.md) § 7) | Nothing | `results` |
| `case show CASE [--study S]` | One case in full, in words: each stage, the run each of its runs read, and what it was prepared with. `CASE` is a case's ID, or a unique prefix of it, found among every study's written cases. `--study` is asked only where `CASE` names cases of several studies ([`workflow.md`](workflow.md) § 7) | Nothing, but a job's word | `workflow` |

A case's observables are computed by its observe stage. `study prep`
writes it with every other stage, and its case's job runs it after the
case's solve and read (§ 10.1).

- **`--engine` is one request field**, `models.requests.engine`, as a
  target is `jobs.requests.target`. Its help, its choices (the catalogue's
  engines) and its refusal of a name no engine environment declares
  (`no-such-engine`) are written once. Every command that names who solves
  takes it: `study prep`, `study flow`, `case match`, `study match`,
  `formulation verify`, `formulation record`, `result show` and
  `result compare` ([ADR 0027](../decisions/0027-the-translation.md)
  decision 14). Each command's request declares, with that one field, what
  its absence means. This is the one rule for a missing `--engine`:
  - It is **required** for `study prep` and `study flow`, since every stage
    instance is an engine's translation's ([`workflow.md`](workflow.md)
    § 1). A missing one is refused `engine-unchosen`, with each engine that
    can solve the study as a next step.
  - For `case match`, `study match`, `formulation verify`,
    `formulation record` and `result show`, a missing one is refused as any
    missing field is ([`api.md`](api.md) § 4.1).
  - `result compare` takes **two**, each required and different (a list of
    the field, of length two). The same engine twice is refused,
    `UsageError` · `same-engine`.

  A stage keyed by its engine carries it in every action it offers, so its
  next steps never ask it again (`Binding.values`, [`core.md`](core.md)
  § 7).
- **What `result show` shows** (decision 13). For one case, it shows a row
  for each observable of each part reading the study, in the reading
  order. Each row gives:
  - its name;
  - its value in the study's display units ([`core.md`](core.md) § 11);
  - its unit;
  - its fidelity (§ 10.1);
  - whether its solve converged, a column of its own (§ 9.1).

  A number shows as itself. A complex number shows as its real and
  imaginary parts, in the one unit. An array over the case's own dimensions
  shows as a table of its own under the row: a column for each dimension's
  coordinate, in its unit, and one for the value. It is the whole array,
  never a sample of it, read from `observables.nc` by the one reader
  ([`core.md`](core.md) § 4). Without a case, it shows a row for each case
  of the study the engine has solved: its axis values, and each
  number-valued observable as a column, with an array named with the case
  to show it. A case the engine has not solved, or whose observe stage has
  not run, is named with its stage's state, never shown empty. It changes
  nothing.
- **What `result compare` does** (decision 13). Its request is a study,
  `--study S`, and two engines, `--engine A --engine B`. It reads each
  case's observables in each engine, by the one reader. It pairs the two
  solves of each case the study makes, by the case's ID: one study, one
  case, two engines' solves, never two studies. Its outcome goes case by
  case, in the study's order, and, for each case, through each
  number-valued observable of each part reading the study, in the reading
  order. It holds:
  - the observable's name;
  - A's value and B's, in the study's display units;
  - their difference, A − B, in that unit, and its relative size,
    |A − B| / max(|A|, |B|), a complex value's by its modulus;
  - each side's fidelity (§ 10.1), whether its solve converged, its
    truncation and its mesh. Its mesh is the engine's mesh report's
    elements of each group the observable takes, as each engine holds
    them. The two engines' meshes differ, each its plan's.

  An array is compared value by value where both sides hold the same
  coordinates. Its largest difference is shown, and the whole is kept in
  the outcome's table. An array whose coordinates differ is named, never
  interpolated, since resampling is a party's work, not femkit's. A case
  one engine has not solved, or whose observe stage has not run there, is
  named with that stage's state, and every other case is compared. It
  judges nothing: no tolerance, no verdict. What agreement means is an
  analysis's (§ 10.2), and M9's cross-engine check builds on this pairing.
  It changes nothing.

- **Each command is declared in the lowest package that can do it**
  ([`api.md`](api.md) § 6). `project new`, `project list`,
  `project demos`, `project rename`, `project remove`, `project restore`,
  `project archive` and `project upload` need nothing above the door, so
  `projects` declares them. `project graph` reads every part's rules,
  which live above the door, and the door cannot import them. So `models`
  declares it, and `project check` too, which runs the very check it runs.
  `case list` reads stages, which live above `models`, so `workflow`
  declares it. The rules it applies are still this contract's.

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
  - each study, as written;
  - each observables part, after the studies it reads;
  - each analysis.

  The graph carries no mark of the translation. No engine is on a study,
  nor anything of its cases prepared or done. A component carries no mark
  of whether its geometry is built. Each of these is a fact of its stages'
  runs, which the workflow view shows (`study flow`;
  [`workflow.md`](workflow.md) § 1). The engines that can solve a study
  are a fact that `project check` shows, and `study list`. `project check`'s
  outcome names, for each study, the engines whose plan realises its mesh
  (the person's decision). They are never a node, wire or tag of the
  flowchart.

  Wires are the references between parts, each from what is named to what
  names it. So the wire between a study and an observables part that reads
  it runs from the study to the part, by the data itself. A global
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
  - Inside an observables part: each observable, what it takes (its
    definitions and groups, each wired as any reference), and what it
    gives, its type and unit. Each group an observables part takes is wired
    from the component of each study it reads. Its pairing is its own,
    whatever study is in view.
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
  The stages made from a node are those whose `made_from` names it
  ([`workflow.md`](workflow.md) § 3): one relation, declared on the stage.
- **Where a node is drawn is the page's, never the project's data**
  ([`web.md`](web.md) § 2.2). The graph document carries no position, and
  none is stored.

### 11.3 The web interface

The web interface renders this graph and every operation's forms. It runs
only these operations. It writes a part only as the person typed it in its
text editor ([`web.md`](web.md)).

## 12. Where each part lives

| part | home |
|---|---|
| a project's tree, the one door, what femkit writes | `femkit/projects/` ([`projects.md`](projects.md)) |
| materials, the library, importers, a property's data for a case | `femkit/materials/` ([`materials.md`](materials.md)) |
| the script's contract, mesh recipes, the groups a conversion hands | `femkit/geometry/` ([`geometry.md`](geometry.md)). The programs that run in an environment lie elsewhere: the stage programs in `femkit/engines/stages/`, and each engine's conversions in its package. Their documents are in `femkit/engines/stages/documents.py` |
| stages, the workflow graph, folder writing, a change's impact | `femkit/workflow/` ([`workflow.md`](workflow.md)) |
| physics, study, observables part and case schemas; making a study's cases, and case IDs; a value varying in space, checked; matching and the match report; customization resolution; the input writer's form rendered as text by femkit's one renderer, and the check of the text against femkit's list of what it rendered; a solve's preparation record; the proof record's schema; the graph | `femkit/models/` ([`framework.md`](framework.md) § 1) |
| output translators: femkit's standard ones, and the person's own, a part kind of the project, run in `postprocess`; each run by the one runner of the person's Python | `femkit/data/translators/`; the project's own; `femkit/engines/person/` ([`workflow.md`](workflow.md) § 2.4). They come with T |
| the observe stage: its kind declared with the others, its program femkit's, an entry of `programs.toml` | `femkit/data/stages.toml`, `femkit/data/programs.toml`; `femkit/engines/person/` ([`workflow.md`](workflow.md) § 2.1; [`framework.md`](framework.md) § 1) |
| `formulation verify`, `result show`, `result compare`, analyses | `femkit/results/`, a domain after `models`, since it reads runs |
| formulations, the property list, dispersion models, the meshers and converters, the project layout | `femkit/data/`, under schema ([`definitions.md`](definitions.md) § 1) |
| units: the grammar, exact values, the unit table | `femkit/core/units.py`, `femkit/data/units.toml` ([`core.md`](core.md) § 11) |
| abilities, extension points, engine-only options, the engine's plan | Each environment definition, its `[cuda]` part adding to its CUDA environment ([`definitions.md`](definitions.md) § 4). With the map (plan § 4, T, "The map"), an engine's map and its plan lie in `femkit/data/engines/<engine>/` ([`translation.md`](translation.md) § 3) |
| the documents crossing into an environment | `femkit/engines/`, standard library only. The stages' documents are in `femkit/engines/stages/documents.py` (§ 9.1) |
| each engine's parser, `parser.py`, which knows its engine's formats, by the one API of `femkit/engines/parsing.py`, with, for an engine whose input is a program, femkit's main loop, library, tables' layout and formulation modules, entries and modules of `programs.toml`. Its `write` returns its form, and runs in femkit's own process at prep. Its `status`, the solve's check, and its `read`, the read stage's program, run inside an environment. It is an entry of `programs.toml` by its path, which its environment's definition names (`[parser]`). Also the fixtures it declares, and finalizers (M8) | `femkit/engines/<engine>/` (§ 9.1) |
| the form's schema (what an input writer is handed, and what it returns), and the markers of the blocks femkit renders into an input, once | `femkit/engines/form.py` (§ 9.1) |
| a field's formula: its grammar and its functions | `femkit/core/units.py`, `femkit/data/units.toml` ([`core.md`](core.md) § 11.1) |
| the netCDF files of a field's data the person brings | the project's `data/` ([`projects.md`](projects.md) § 2) |
| the proof record | `<prefix>/.femkit/proofs.json` ([`envs.md`](envs.md) § 4.3) |
| a benchmark's project | Its template's demo, `demos/<template>/` under the projects root, a project like any other ([`projects.md`](projects.md) §§ 1, 7) |
| every field of each part and of a case's `case.json`, listed | Generated from their schemas: [`../reference/parts.md`](../reference/parts.md), [`../reference/cases.md`](../reference/cases.md) |

## 13. Refusals

Each row's kind is one of two things. Where a command refuses, it is a
refusal's kind ([`core.md`](core.md) § 9). Where `project check` or prep's
plan finds it, it is a finding's severity ([`core.md`](core.md) § 10). Each
comes with its code. A defect is femkit's own code failing: an exception,
exit 1 ([`api.md`](api.md) § 4.3). A row marked (T), (M8) or (M9) is not
built yet (plan § 4).

| refused | kind · code | names | what resolves it |
|---|---|---|---|
| an unknown key; a dimensional value without its unit | error · `unloadable`, the part's file not loading | the key | the schema's key; the value with its unit |
| a part's file stating another shape than femkit reads (§ 2) | error · `unloadable` | `schema` | the file in the shape femkit reads |
| a physics whose `meaning` states nothing for the dimension of the component a study pairs it with; an axisymmetric physics paired with a frame stating no axis of revolution | error · `no-meaning`; error · `no-axis` | the physics; the component's frame | a meaning for that dimension; `[frame.symmetry]` |
| a command's `--engine` naming an engine no definition declares | `UsageError` · `no-such-engine` | the name given | one engine of those declared |
| `result compare` naming one engine twice | `UsageError` · `same-engine` (T) | `--engine` | two engines |
| `study prep --engine` with an engine whose plan makes no mesh at a geometry order of the study's cases, such as a component's own mesh at order 2 in NGSolve | `Refused` · `has-findings`, carrying the error `no-input` | the study's `mesh` | an engine whose plan realises it, as `study list` shows them |
| a study holding a second step, while one step a study is all that is built | error · `not-built` | the step | one step |
| prepping a study while a part it uses has an error. The study meanwhile reads *needs attention*, naming the part, and offers no prep (§ 5.1) | `Refused` · `has-findings` | the part | the part's file, as its finding says |
| prepping a study while a part it uses does not load. The study meanwhile reads *needs attention* too (§ 5.1) | `UsageError` · `unloadable`, the door's one refusal ([`projects.md`](projects.md) § 6) | the part | the part's file |
| a study an observables part reads that states no `[observe]` | error · `resource-unstated`, found by `project check` | the study, naming the part | `[observe.resources]`, stated (§ 5.1) |
| a group a physics or a recipe names that the paired component does not promise, or that an observable takes that a component of its studies does not | error · `not-promised` | the group | the group promised, or another pairing |
| an observables part naming a study the project lacks; an observable whose function `observe.py` lacks or takes other than one argument, which takes a definition the project lacks, whose function reads of `case` what its `takes` does not list, or whose `type` or `unit` a typed value could not have; an import `observe.py` may not make; two parts reading one study that name one observable alike. With the map (plan § 4, T, "The map"), `not-taken` goes, since an observable no longer lists what it reads ([`translation.md`](translation.md) § 9) | error · `no-such-part`, `no-such-function`, `takes-arguments`, `no-such-definition`, `not-taken`, `bad-unit`, `bad-import`, `observable-twice` | the part's key; the later part's observable | the study, the function, the definition, the read listed in `takes`, another name, as the finding names them |
| a standard form an observable takes that no output translator gives | error · `no-such-form` (T) | `takes.forms` | a form a translator gives |
| a standard form an observable takes that no chain of output translators reaches from what a solve's form says it writes. It is not refused: that part's observe stages in that engine are held back, `held_back`, and prep exits 0 | warning of prep's plan · `form-unreached` (T) | `takes.forms`, naming the engine and the stages it holds back | an output translator, or another engine |
| an observables part with an error, at prep. It is not refused: its own observe stages are held back, `held_back`, and prep exits 0 (§ 5.2) | warning of prep's plan · `part-errors` (T) | the part, naming the stages it holds back | the part's file, as `project check` says |
| two chains of output translators reaching one standard form from one artifact type: the person's with femkit's, or the person's among themselves | error · `chain-twice` (T), found by `project check` | the later translator's `gives` | one chain |
| an observable's function returning what is not a finite number of its declared type, raising, or running past its time limit, when its observe stage runs | its run `failed`, its check's reason | the observable and the case | the function |
| an open problem without `radiation`, or a radiation boundary without a truncation in the study's `[solve]` | error · `no-radiation`, `no-truncation` (M9) | the group | a `radiation` entry, a truncation |
| a material property without source, convention or range; a case outside a property's range | error · `no-source`, `out-of-range` | the material and property | the missing field; a case inside the range |
| a formulation, condition, source or truncation kind not declared | error · `no-such-formulation`, `no-such-kind` | the ID and the declared ones | a declared kind |
| a declared ability no benchmark exercises | `DefinitionError` · `definition-invalid`, when the definitions load (T) | the ability | a benchmark that exercises it |
| a convention the formulation requires, left unchosen | error · `no-convention` (M9) | the convention | `conventions` |
| an axis varying anything but a definition written as its value, a mesh recipe's value, numerics or a material dataset | error · `bad-axis` | the axis | a definition |
| a group stepping together that names an address no axis of the study has, an axis in two groups, or axes holding different numbers of values | error · `together-unknown`, `together-twice`, `together-lengths` | the group, `together.<name>` | an axis's address; one group; as many values each |
| an `unsupported` line no customization covers, at prep. With T it is not refused: the solves it concerns are held back, `held_back`, every other stage is written, and prep exits 0. Until then prep is refused (§ 7). With the map (plan § 4, T, "The map"), a line is `unsupported` where its row says so ([`translation.md`](translation.md) § 5) | warning of prep's plan · `match-open` (T), one per such line; until then `Refused` · `unsupported`, naming each line | with T, the study's file, naming the line and each solve it holds back; until then each line, the first its subject | with T, a customization or another engine; until then none |
| a value varying in space in a form its field does not accept; a field's formula its grammar refuses ([`core.md`](core.md) § 11.1) or naming a coordinate the frame lacks; an array over a dimension that is no coordinate of the frame, or of another dimension than the field's; a file whose SHA-256 differs (§ 3) | error · `form-not-accepted`, `formula-refused`, `data-invalid`, `digest-differs` (T) | the field's key | a form the field accepts; the formula's term; the array's dimensions or unit; the digest the file has now |
| an input femkit rendered from a form, in which the check does not find a line femkit's list holds, or which lacks an entry the engine's definition says every input states, or holds one it says none states (§ 9.1) | defect, exit 1 | each line missing or entry wrong, and the solve | none: femkit's renderer, a finalizer, an input writer or an engine's definition, femkit's own |
| a solve whose input names a group its mesh's names lack, found by its names check before the engine starts (§ 9.1) | its run `failed`, *stopped before the command*, the check's reason | each name missing, and the solve | none: the engine's conversion or meshing, or the input writer, femkit's own, since `project check` held the names to the promised groups |
| `formulation verify` with a benchmark's demo missing, out of date, changed, no demo of femkit's, or held by a job (§ 6.3) | `Refused` · `demo-not-current` (T) | each demo and its state | `project demos <template>`, for that demo; the job's `job cancel` |
| `formulation record` with a benchmark's demo not there or its study never prepped in the engine; with a benchmark's observe stages in the engine not all finished; with a benchmark's demo differing from what was placed (§ 6.3) | `Unstated` · `not-verified`; `Refused` · `benchmarks-unfinished`; `Refused` · `benchmark-changed` (T) | the formulation; each benchmark and its stages' state; each file changed or added | `formulation verify`; the benchmark's jobs launched; `project demos <template>`, whose plan replaces the demo, then `formulation verify` |
| a benchmark whose observable is outside its tolerance of its reference, at `formulation record`. It is not refused: the abilities it exercises are left unproven, every other is recorded, the outcome's `ok()` is false, and it exits 1 (§ 6.3) | — (T) | the benchmark, the observable, its value, its reference and the tolerance | the engine's input writer, or the engine |
| an input writer refusing an element its engine's abilities declare it writes (§ 9.1). With the map (plan § 4, T, "The map"), a key with no row is femkit's defect when the map loads ([`translation.md`](translation.md) § 8) | defect, exit 1 (T) | the element | none: the engine's declaration or its input writer, femkit's own code |
| a customization: missing file, changed hash, undeclared point, engine version or interface outside its range, covering nothing, overriding a project's value without `physics = true`, a name outside the rule of § 8.2 | error · `customization-invalid` (M8) | the customization and the reason | the file, the range, the declaration |
| a comparison of results that do not solve the same stated problem | `Refused` · `not-comparable` (T) | the difference | — |
| a case one of the two engines compared has not solved. It is not refused: it is named with its stage's state, and the others are compared | — | the case | that engine's solve of the case |
| a case's geometry missing a group its contract promises, or one of another dimension | its geometry run `failed`, its check's reason | the axis point and the group | a script that keeps its promise at every point |
| a dispersion model not on the list; a dataset varying with a variable the step does not supply | `Refused` · `not-a-form`; error · `dataset-varies` | the model; the dataset | a listed model; a dataset for the formulation |
