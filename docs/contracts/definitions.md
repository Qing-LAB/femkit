# Definitions — what femkit ships

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** this contract decides:

- the definition files shipped with femkit, their schemas, and how they
  load;
- a tool's one declaration;
- the files `schema docs` writes from the definitions, and what
  `schema check` checks;
- the control environment's two lists, `channels.txt` and `control.txt`;
- an engine's route, how the phases become its stages;
- a scheduler kind's file;
- the boundary between declared data and engine code.

Other documents decide these:

- what an environment's definition holds, its toolchain, its checks and
  the manager kinds: [`envs.md`](envs.md) §§ 3, 6;
- what is configured per user or per machine:
  [`config.md`](config.md);
- what a run writes: [`jobs.md`](jobs.md).

## The short version

| rule | § |
|---|---|
| A **shipped definition** says what femkit supports: environments, the tools it drives, and the checks that prove an install. It is reviewed source, never per-user or per-machine | 1 |
| A **tool** is declared once: what it reads, what it writes, its program and its check. Where it runs is the run layer's one table, and no other definition names an environment | 1 |
| Generic code reads declared fields and registered IDs. It never tests an engine, manager or scheduler **name** ([`conventions.md`](../process/conventions.md) § 2) | 1 |
| Every field's type, default and description is defined **once**, on a schema model. Its format page is generated from it | 2 |
| Every command loads the shipped definitions **once**, type by type in the catalogue's order, then checks between files once. Unknown keys, wrong types and dangling references fail **at load**, before any plan or process | 2.2 |
| Every reader of shipped data in femkit's Python reads it under the **context's** definitions, but for three files the core reads with no context. No reader keeps a copy of its own | 2.2 |
| `schema docs` **generates** the format pages, the page's generated inputs and the install script's data from the definitions. Git keeps the install script's data alone | 2.3 |
| The control environment is two plain lists, **`channels.txt`** and **`control.txt`**. The install script, the package manager and Python all read them | 3 |
| An engine's **route**, how the phases become its stages, lies in its `engine.toml` | 4 |
| How to talk to a scheduler is a **kind** file. Adding a scheduler is data plus, at most, a reader | 6 |

## 1. What a shipped definition is

femkit ships its definitions under `femkit/data/`, beside its templates
([`projects.md`](projects.md) § 7). The one list of them is the
catalogue's. § 2.1 says what the catalogue holds, and names each file read
beside it, and why.

A definition changes only when femkit changes. It is reviewed, versioned with
the code, and covered by the same tests. A person tunes their own machine
through configuration, never by editing these files.

Three kinds of definition are not built yet:

- couplings, after M9 ([`models.md`](models.md) § 4.5;
  [ADR 0019](../decisions/0019-section-order-block-states-axes-together.md)
  decisions 4–5);
- femkit's standard output translators, with T
  ([`workflow.md`](workflow.md) § 2.4;
  [ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md));
- the validations, `femkit/data/validations/`, with H
  ([`validation.md`](validation.md) § 2;
  [ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)).

**Generic code acts on declared fields**, and on IDs that engine adapters
register. Adding an engine adds files alone, and changes no framework
module. Generic code is:

- the planner and the builder;
- the check runner and doctor;
- prep;
- the command line.

**An engine** is one folder of data and one folder of code:

- Its folder of data, `femkit/data/engines/<engine>/`, is read by one
  loader ([`translation.md`](translation.md) § 3). It declares its route
  (§ 4), its parser's paths, and its map, how its input is written.
- Its code, `femkit/programs/engines/<engine>/`, holds only what data
  cannot say.

Both are listed once, file by file, with what each holds, in
[`translation.md`](translation.md) § 11. femkit's one program package
holds what every engine whose input is a program runs the same way
([`translation.md`](translation.md) § 12;
[ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 5).

**An environment** is installed as its own file says
([`envs.md`](envs.md) § 3). The file's fields are the
`EnvironmentDefinition` model's, on its format page
([`../formats/definitions.md`](../formats/definitions.md)).

**A tool is declared once, and names no environment.** A tool is what does
a stage's work:

- a mesher;
- a converter;
- an engine;
- a script of the person's that femkit's program runs, `definitions.py` at
  prep among them;
- a validation's tool, declared inside its validation's file and named by
  the validation's name and its own (not built yet, plan § 4, H).

Its declaration says four things: what it reads, what it writes, its
program and its check. Where it runs is the run layer's one table
([`jobs.md`](jobs.md) § 1.3;
[ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)).
No other shipped file names an environment. None of these names one:

- a stage kind;
- a tool;
- an engine's folder;
- a file type;
- an entry of `programs.toml`.

An operation's program runs where that table says its tool runs. An
environment's own checks and builds run in that environment, by what they
are.

**A formulation states femkit's convention**, the one its translation
starts from: each condition and source kind's `defines`, which writes out
the quantity it fixes, the normal it is taken along and the sign its value
takes ([`translation.md`](translation.md) § 7.1;
[ADR 0027](../decisions/0027-the-translation.md) decision 24).

## 2. Schemas

### 2.1 One definition per field, one list of types

The catalogue's record (`definitions/catalogue.py`, `Catalogue`) holds one
field for each type of shipped definition. Each field declares where its
files are, its model and its loader. The fields stand in the order the types
load: each type after every type it reads (§ 2.2). The catalogue,
`schema check` and `schema docs` all read that list, and no other module
keeps one.

A definition's name is its file stem, and the stem is not repeated inside
the file. `environments/ngsolve.toml` defines the family `ngsolve`: its
plain environment `ngsolve`, and the GPU environment its `[cuda]` part
names ([`envs.md`](envs.md) § 3.5).

Each definition type has one schema model. The model owns every field's
type, default, allowed values and description. No other module, document or
command keeps a list of those fields.

- A model lives in `femkit/definitions/`, beside the catalogue. Among those
  models are a mesher's and a converter's (`meshers.py`), and the property
  list's (`properties.py`).
- `geometry` and `materials` own their rules, but their models live here,
  since the catalogue sits below those packages
  ([`framework.md`](framework.md) § 1).
- An engine's folder holds two types: its `engine.toml`, the type
  `engines`, and its map of each formulation, the type `maps`, which the
  engines' loader is handed as they loaded
  ([`translation.md`](translation.md) § 3).

The other models are these:

- A state table's model is the core's (`StateTable`). So are the models of
  the three files the core reads with no context (§ 2.2):
  - the home rule's, `HomeRule`;
  - the command line's declaration's, `CommandLine`, for
    `commandline.toml` ([`api.md`](api.md) § 4);
  - the report lines', `Reports`, for `reports.toml`
    ([`web.md`](web.md) § 7.7).
- The command groups' model (`groups.toml`, `Groups`,
  [`api.md`](api.md) § 6) is here. The command line and the page both read
  it.
- A template has no model of its own. It is a project, read through the
  part schemas ([`projects.md`](projects.md) § 7).

**The files beside the catalogue.** These shipped files are no type of the
catalogue. Each has one reader of its own, and `schema check` loads each by
that reader (§ 2.3):

| file | its reader | why it lies beside the catalogue |
|---|---|---|
| `project/layout.toml` | `projects/layout.py` | its model and reader are the projects domain's, above the catalogue ([`projects.md`](projects.md) § 4) |
| `jobs/files.toml` | `jobs/layout.py` | its model and reader are the jobs domain's, above the catalogue ([`jobs.md`](jobs.md) § 1.1) |
| `web/page.toml` | `page.py` | it binds the operations the registry holds, above the catalogue ([`web.md`](web.md) § 8.1) |
| `web/theme.toml`, `web/colorblind.toml` | the theme model, `definitions/theme.py`, and its writer of the tokens as custom properties | they are the one shipped file a person's file overlays: one model reads femkit's theme, the preset and the person's `<config>/theme.toml` ([ADR 0029](../decisions/0029-the-persons-theme.md); [`config.md`](config.md) § 3.3; [`web.md`](web.md) § 10.1) |
| `templates/config.toml` | `config/settings.py` | it is the settings file's template, whose model, `UserConfig`, is the `config` domain's ([`config.md`](config.md) § 3) |
| `materials/<name>/` | the door's seed of the global library (`projects/door.py`), and the materials domain's check of them | they are materials written as a project's parts, read by the part schemas ([`materials.md`](materials.md) § 4) |
| `launcher.sh` | `envs/control.py`'s `launcher_text` | it is no definition: it is the `femkit` command's shell text, which `env bootstrap` fills ([`envs.md`](envs.md) § 8.3) |

### 2.2 Loading

Every command loads the shipped definitions once, through its context
(`ctx.cached`), in two passes:

1. Each type of the catalogue's list loads in the list's order, each file
   once. A type that needs another to read its own values, as a formulation
   reads its quantities by the unit table, is handed that type as it
   loaded.
2. Then every check between files runs once, over the types that loaded. A
   check whose other file did not load is left out: that file's own failure
   is already said.

`schema check` adds the checks only the registry can make, last (§ 2.3). A
definition loads completely or fails, naming the file, the key path and the
reason. A command is refused at the first type it reads that fails, with
every problem of that type, each file once. Two types are refused whole,
saying so, when a type they read did not load:

- the engines, when any engine's map did not load;
- the environments, when one of them takes the control environment's
  packages and those did not load.

A type that reads its quantities by the unit table, such as a formulation,
loads with its units unchecked when the table did not load. The table's own
failure is said where the table is read. A command that reads the whole
catalogue, as `schema check` does, names every file's problems together.

A file fails on its own when:

- a key is unknown, a value has the wrong type, or a required key is
  missing;
- an ID repeats within its file, or a placeholder is not one its field
  accepts ([`envs.md`](envs.md) § 3.4);
- in `stages.toml`, or a tool's declaration:
  - a tool's declaration, a validation's tool's among them (not built
    yet, plan § 4, H), lacks what it reads, what it writes, its program or
    its check;
  - a stage kind or a tool names an environment (§ 1);
  - a stage kind that brings no part, or a tool, names `{part_script}`,
    the script of the part a stage brings ([`workflow.md`](workflow.md)
    § 2.1);
- in `programs.toml`:
  - an entry keyed by its path states a `module`, a `command`, an
    `environment` or `sets`. Such an entry names its chain in
    `modules`, a check's program as a stage's does
    ([`envs.md`](envs.md) § 5.2);
  - an entry keyed by a name states `modules`, `beside` or `role`;
  - a module a program names is no entry of its own;
  - a path lies outside `femkit/programs/`, other than the core's modules
    that travel, `core/process.py`, `core/clock.py` and `core/sentence.py`;
  - two entries state one `role`, or a role of the closed list is stated
    by none. The closed list is the opener, the reader of "finished", the
    run of sets and the monitor ([`jobs.md`](jobs.md) § 1.1);
- in an environment's definition:
  - a build's source, or a check's build or source, is none the definition
    declares where it runs;
  - an agreement group has one member ([`envs.md`](envs.md) § 6.3);
  - it names an engine, a route, a parser or a row (§ 1;
    [`translation.md`](translation.md) § 11);
  - it writes again a package of a list it `includes`: a pin is written
    once ([`envs.md`](envs.md) § 3.2);
- in the run layer's table, `jobs/tools.toml`: it gives the geometry
  `engine`, which means nothing for a tool every engine shares
  ([`jobs.md`](jobs.md) § 1.3);
- in an engine's folder: what its one loader checks
  ([`translation.md`](translation.md) § 8), and a route that names a kind
  twice or has no stage (§ 4);
- in `process.toml`, the clean start removes a variable that no pattern of
  its own pass list takes. Such an entry removes nothing
  ([`envs.md`](envs.md) § 5);
- `where.toml` leaves out a place where a process runs, or names another.

Between files, or between a file and what femkit's code registers, loading
fails when a reference names nothing or two disagree:

- a check's reader, or an engine, names no ID an engine adapter
  registered;
- a stage, mesher or converter program, a validation's tool's program
  (not built yet, plan § 4, H), or a module one runs with, is not held by
  `programs.toml` by its path, or not by `femkit/programs/`;
- a validation's `looks_at` names a kind `stages.toml` does not declare
  before `validate` (not built yet, plan § 4, H;
  [`workflow.md`](workflow.md) § 2.1);
- the run layer's table, `jobs/tools.toml`, does one of these:
  - it names a tool no declaration holds;
  - it gives a tool a place that is no family's name and not `engine`, a
    family being the environments one definition makes
    ([`envs.md`](envs.md) § 3.5);
  - it gives an engine no family, so its map is one no environment uses
    ([`translation.md`](translation.md) § 8);
  - it leaves a stage kind without its row, or a tool a stage may run
    without its place: a mesher or a converter an engine's route names, or
    a validation's tool (not built yet, plan § 4, H;
    [`jobs.md`](jobs.md) § 1.3);
- `stages.toml`'s `status`, or any artifact type a file names, is one
  `artifacts.toml` does not declare;
- an engine's parser or solve entry, `[parser] path` or `solve`, is no
  path entry of `programs.toml`; or a formulation its `engine.toml` lists
  has a module that is not among those its solve entry's chain reaches
  ([`translation.md`](translation.md) §§ 11, 12.3);
- an engine's route (§ 4) does one of these
  ([`workflow.md`](workflow.md) § 2; [`mesh.md`](mesh.md) § 1):
  - it names a phase that `stages.toml` leaves to no route;
  - it names a kind that no `stages.toml` declares, or one that the phase
    it realises cannot hold;
  - it names a tool that no declaration holds, or one that is no tool of
    its kind;
  - it has a stage whose inputs neither the geometry nor a stage before it
    gives, by type;
- two of femkit's output translators give one type, or one gives a type
  `artifacts.toml` declares, such as `form/nodes`, which every read gives.
  Every chain starts at `form/nodes`, so either is two chains to one form.
  `project check` holds the project's own translators to the same rule
  ([`workflow.md`](workflow.md) § 2.4). femkit ships no translator, and
  the check of its own when they load is not built yet (plan § 4, T,
  *Open*).

Loading reads only definition files, and the science documents that a
formulation names ([`models.md`](models.md) § 4.3). It probes nothing,
starts no process and writes nothing. Importing a schema module loads
nothing.

**Who reads the shipped files.** Most readers read them through the
context. The core reads three files with no context, and two readers run
outside femkit's Python:

```mermaid
flowchart LR
    DA["femkit/data/,<br/>in the checkout"]
    subgraph IN["through the context"]
        CX["ctx.definitions"]
        LO["the catalogue's loaders,<br/>in its order"]
        BE["the readers of the files<br/>beside the catalogue"]
        GI["the givers of a field's names"]
        RF["schema check and schema docs"]
        CX --> LO
        CX --> BE
        CX --> GI
        CX --> RF
    end
    subgraph OUT["with no context"]
        CO["the core"]
        SD["scripts/install-env-data.sh"]
        IS["the install script"]
        MA["tools/manual.py"]
        SD --> IS
        SD --> MA
    end
    DA --> CX
    DA -->|"commandline.toml, reports.toml,<br/>home.toml, once"| CO
    DA -->|"channels.txt, control.txt,<br/>as they are"| IS
    RF -->|"schema docs writes"| SD
```

**The definitions an operation reads are its context's**,
`ctx.definitions`, which femkit fills from its shipped folder,
`femkit/data/` ([`api.md`](api.md) § 2.4;
[ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md) decision
3). **Every reader of shipped data in femkit's Python reads under
`ctx.definitions` alone**, and none forms `femkit/data/` on its own, but for
the three files below. The readers are these:

- the catalogue's loaders, for every type of its list, the state tables
  and the templates among them;
- each reader § 2.1 names beside the catalogue;
- `reference.py`, `schema check|docs`, which reads them all;
- the givers of the names a field may take from declared data, which the
  registry registers (`schema.provide`, [`api.md`](api.md) § 6). Each
  takes the context it is asked under. So a help or a refusal built under
  a test's context names its definitions' names
  ([`testing.md`](testing.md) § 2.1).

**Three files are read outside the context.** `commandline.toml`,
`reports.toml` and `home.toml` are types of the catalogue whose first
readers run where no context is handed. The core reads each from the
checkout, `paths.definitions()`, once, when first asked, by the file's
model. The catalogue loads the context's copy of each by the same model,
for `schema check` and the format pages.

- `commandline.toml` holds the command line's own words
  ([`api.md`](api.md) § 4). The core reads it (`commandline.declared()`)
  where no context is handed, such as for a result's text or a plan's.
- `reports.toml` holds each result's own report lines
  ([`web.md`](web.md) § 7.7). The core reads it (`reports.declared()`),
  since a report is built from its result's fields alone
  ([`api.md`](api.md) § 2.3).
- `home.toml` holds femkit's home rule ([`config.md`](config.md) § 2). Its
  readers are these:
  - `core/dirs.py`, which reads it once a process, through its model in
    the core, `HomeRule`;
  - the install script and `tools/manual.py`, which run before or beside
    femkit's Python and read it from the install script's data (below).

The context's copies of `commandline.toml` and `home.toml` also give the
install script's data ([`envs.md`](envs.md) § 8).

**Readers outside femkit's Python.** Two readers import nothing of
femkit's:

- **The install script** reads `channels.txt` and `control.txt` as they
  are, and its data, `scripts/install-env-data.sh`, which `schema docs`
  writes from the definitions (§ 2.3). It reads nothing else of femkit's.
  What the data holds is listed once, in [`envs.md`](envs.md) § 8.
- **`tools/manual.py`** reads from the install script's data:
  - the home's variable, which it unsets in a session, so femkit's home is
    the session's home folder's default place;
  - the variable the launcher hands femkit, and each manager kind's
    `activate.executable`, which it unsets, so a session names no manager;
  - the name of the `femkit` command `env bootstrap` writes, which a
    session types.

  It writes a session's `femkit` command by femkit's one writer of it,
  `envs/control.py`'s `launcher_text`, run on the control environment's
  Python in a process of its own.

Every reader outside the context reads the checkout's file, or what Python
wrote from it into the install script's data. None keeps a copy of its own.

### 2.3 Generated files — `schema docs`

`femkit schema docs` renders **the format pages**, `docs/formats/`, from
the schema models and the declarations. It is in `femkit/reference.py`,
beside the registry, because it reads every domain's models. It renders
each declared structure from its declaration under the context's
definitions, by one renderer:

- the catalogue's types, in their order, each beside its model;
- the home;
- the files of a stage folder, a job's folder and a run;
- the project's layout;
- each state table ([`core.md`](core.md) § 7).

No contract draws one again. The pages are written for the person to read:

- Each page's first line, above its title, says that `femkit schema docs`
  generated it, and that it is never edited by hand.
- A page holds each model's docstring, and each field's meaning: its help,
  and what its other annotations say.
- The person reads these pages from the manual. Contracts, guides and help
  text link to them instead of restating fields.

`schema docs` writes two more things from the same definitions, by the same
mechanism ([`framework.md`](framework.md) § 5):

- the page's generated inputs ([`web.md`](web.md) § 3);
- the install script's data, `scripts/install-env-data.sh`, from the
  definitions the script needs ([`envs.md`](envs.md) § 8).

Each file is written only where it differs from what the definitions give
now, so a second run writes nothing. `schema docs` owns two folders whole,
`docs/formats/` and `frontend/src/generated/`. A file there that it does
not write is removed, as a step of its plan, so a page femkit renames or
drops does not stay behind on a machine. It holds the subject `schema-docs`
alone while it writes ([`core.md`](core.md) § 5).

Git keeps only the install script's data of these files, which the script
reads before any femkit environment exists. The rest is written on each
machine, as [`framework.md`](framework.md) § 5 says.

`femkit schema check` loads every shipped definition, the catalogue's and
those beside it (§ 2.1), and lists every type and file it loaded. A test
runs it. Last, after every check between files (§ 2.2), it checks what only
the registry can:

- each state table's operations, by their names and their requests'
  fields;
- the command groups, one to one with the operations
  ([`api.md`](api.md) § 6);
- the report lines, against the operations and their results
  ([`web.md`](web.md) §§ 7.5, 7.7);
- the layout, by its own rules ([`projects.md`](projects.md) § 4), and
  that each module of femkit's it lets a script import is an entry of
  femkit's table of its programs ([`translation.md`](translation.md) § 9);
- each stage kind against the layout, as its one reader reads it: that the
  part kind it `brings` is one the layout declares, and that a kind naming
  `{part_script}` brings a part that holds a script. The person's script is
  named by `{part_script}` alone; the program a stage runs is always one of
  femkit's, held at load (§ 2.2);
- that the resource table the run layer's table names for each stage kind
  (`jobs/tools.toml`, [`jobs.md`](jobs.md) § 1.3) is a table that the
  study's schema declares;
- that the run layer's `[closing]` (`jobs/files.toml`,
  [`jobs.md`](jobs.md) § 1.2) is a registered operation whose request
  takes its values;
- that each template is a project named by one step of the name rule;
- each formulation's benchmarks: their templates, by `project check`, and
  their references, against the observables they name
  ([`models.md`](models.md) § 4.3);
- the page's declaration ([`web.md`](web.md) § 8.1);
- the theme, and the colour-blind preset by the same theme model: that each
  key is a colour the theme holds;
- each engine's map's rows of a key a part's schema declares, the study's
  numerics, against that schema ([`translation.md`](translation.md) § 8).
  Every key and choice the schema declares has a row, and no row names one
  it does not, so no choice of the study's is left without its row. The
  one exception is an element family that cannot build the space of the
  map's formulation's unknown. It has no row: the families' one list takes
  its choices out ([`models.md`](models.md) § 6.4; `keys.toml`'s `space`).

A type the catalogue loads is checked here, and not in loading, where what
it is checked against lies above the catalogue:

- the state tables' operations, the command groups and the report lines,
  against the registry's operations;
- the formulations' benchmarks, against their templates, by the projects
  domain's `project check`;
- the stage kinds, against the layout, whose model and reader are the
  projects domain's;
- the resource table the run layer's table names for each stage kind,
  against the study's schema;
- the templates, against the projects domain's name rule;
- the maps' numerics rows, against the study's schema, which is the models
  domain's.

## 3. `channels.txt` and `control.txt`

The control environment holds Python and the libraries that the femkit
command itself needs. It also holds the test tooling that the basic tier
runs on, `pytest` and `pytest-xdist`, which femkit's own code never imports
([`envs.md`](envs.md) § 3.7; [`testing.md`](testing.md) § 1). It is
declared in two plain lists, because the install script creates it before
any Python exists. The files themselves are the authority for what they
list.

- **`channels.txt`** is the one home of the **channel order** every
  environment is solved with. It holds one bare channel name a line, and
  nothing else, because the install script passes each line to the manager
  as a channel, exactly as it stands. Loading refuses a blank line, a comment
  or a space. The shipped file:

  ```text
  conda-forge
  ```

- **`control.txt`** holds the control environment's packages, one
  constraint a line. This is the format that every conda, mamba and
  micromamba version reads with `create --file`. Comments and blank lines
  are allowed. It is the one home of the **Python minor** (its `python=`
  line), which every engine environment shares. Its packages begin:

  ```text
  python=3.12
  click>=8.1,<9
  pydantic>=2,<3
  ...
  ```

The install script makes the control environment from these two lists
([`envs.md`](envs.md) § 8.2).

## 4. An engine's route

This section is the one part of an engine's `engine.toml` that is not about
its input: its **route**. The engine's folder, and the one list of its
files, are [`translation.md`](translation.md) §§ 3, 11.

An engine's route is its stages from the geometry to the solve: how the
phases of the flowchart become that engine's stages, by its best practice
([ADR 0027](../decisions/0027-the-translation.md)). The phases are the
geometry, the mesh, the solve and the observables
([`workflow.md`](workflow.md) § 2). `stages.toml` realises the geometry and
the observables the same way for every engine. The route declares the mesh
and the solve:

```mermaid
flowchart LR
    subgraph PH["the flowchart's phases, in order"]
        G["the geometry"]
        M["the mesh"]
        S["the solve"]
        O["the observables"]
    end
    subgraph EV["stages.toml, the same for every engine"]
        GK["the geometry kind"]
        OK["the read, translate and<br/>observe kinds"]
    end
    subgraph RO["the engine's route, in its engine.toml"]
        RM["route.mesh: the stages that realise<br/>the mesh, each a kind with its tool"]
        RS["route.solve: the kind that<br/>realises the solve"]
    end
    G --> GK
    M --> RM
    S --> RS
    O --> OK
```

Elmer's route, from its `engine.toml`, with notes:

```toml
[route.mesh.geometry]                  # its route to a mesh from the geometry
stages = [                             # in order, each a kind with its tool
  { kind = "mesh", tool = "gmsh" },          # Gmsh's meshing
  { kind = "convert", tool = "elmergrid" },  # ElmerGrid's conversion into Elmer's own mesh
]

[route.mesh.given]                     # its route to a mesh the component's script writes
stages = [{ kind = "mesh", tool = "given" }, { kind = "convert", tool = "elmergrid" }]

[route.solve]                          # the solve: the kind that realises it
kind = "solve"
loop = "femkit"                        # how it runs its case's loop: "femkit" | "engine"
cut = ["ElmerGrid", "2", "2", "{mesh}", "-metis", "{ranks}"]   # the mesh cut for the solve's process count
```

Each engine's routes are listed in [`mesh.md`](mesh.md) § 3.

- **A route to the mesh** is the stages that realise the mesh, in order.
  Each is a stage kind with its tool, and a node of its own before the
  solve. Where each runs is the run layer's one table (§ 1). It is no part
  of the stage: it never changes its record or its folder
  ([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
  decision 1). A stage that runs where the solve runs is still its own: no
  route places one stage inside another
  ([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)
  decision 10).
  - Each stage's tool is found among the declarations of its kind's tools:
    a mesh stage's among the meshers, and a conversion's among the
    converters. It is never found by its name alone.
  - A route of two stages is a phase split in two, as Elmer's Gmsh meshing
    and ElmerGrid's conversion are.
  - A route has at least one stage, and names no kind twice. Loading
    refuses a route that breaks either, at its key (§ 2.2).
  - The levels a route keeps in a frame are those that all its stages keep
    there, each tool's `keeps` for that frame's dimension
    ([`translation.md`](translation.md) § 5).
  - An engine may leave out its route to a mesh the component's script
    writes. No stage then makes that mesh, so a study whose components
    write their own is refused at prep in that engine, `no-input` at the
    study's `mesh` ([`workflow.md`](workflow.md) § 2.2).
- **What a route does with the recipe** is its mesher's program's: it
  applies each key in its tool's terms, and hands each value as written
  ([`mesh.md`](mesh.md) § 1).
- **The solve** is the kind that `[route.solve] kind` names: a kind that
  `stages.toml` declares, its tool the engine. So the phase left to the
  route names its stage, as the mesh's route names its stages.
- **The loop** says how the solve runs its case's loop: the sets that femkit
  forms at prep ([`models.md`](models.md) § 5.1;
  [ADR 0032](../decisions/0032-one-job-per-case.md) decision 3). Its value
  is one of a closed list:
  - `femkit` is the rigid way that every engine can take. The engine's
    input is written for each set, and the engine runs on each set in turn,
    inside the solve's one run. That run is a run of sets
    ([`jobs.md`](jobs.md) § 5.6).
  - `engine` means that the engine's own solve loops. Its writer input holds
    every set in one input, and it writes each set's files in the folder
    femkit names for it. This is for an engine whose input is a program,
    whose main loop is femkit's ([`translation.md`](translation.md) § 12.2;
    [ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md);
    [ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
    decision 5).

  `engine` is declared only where measured. Elmer's is `femkit`: whether
  Elmer loops in one run of its own is not measured. NGSolve's is `engine`,
  its own loop measured with NGSolve 6.2.2606 on the layered slab: one
  Netgen mesh of 501 nodes, read once, and the slab's bias and a layer's
  permittivity varied over 40 sets, each set's space, forms and direct
  solve built anew on that mesh:
  - each set's potential lies within 2e-15, relative, of the same set
    solved in a process of its own. Two processes of one set differ by as
    much, from the order of the threads' sums;
  - the process's peak memory went from 99.3 MiB after the first set to
    100.0 MiB after the 40th;
  - each set after the first took 0.004 s, where a process for one set
    takes 1.8 s on the workstation measured, its environment entered.
- **The cut**, `[route.solve] cut`, is for an engine that reads a mesh cut
  into one part per process. It is the command that cuts the solve's mesh
  for the process count prep fixed, rendered by the one closed list of what
  a command may name, `{ranks}` and the mesh, `{mesh}`, among it
  ([`workflow.md`](workflow.md) § 2.1). It is no stage: the solve's run
  script runs it in the solve's own run, only where the solve runs on more
  than one process ([`jobs.md`](jobs.md) § 4, block 11). So the conversion
  is the same whatever the count, and no stage's record holds a count.
  Elmer's is ElmerGrid's cut ([`mesh.md`](mesh.md) § 3). NGSolve's route
  states none.
- **One function reads a route.** The graph, folder writing and the
  engines that can solve a study (`solvers`) read a route through it
  ([`workflow.md`](workflow.md) §§ 2–5). No code compares an engine's name.
  A stage's record holds no route: the stages a route composes are each
  one's kind, its tool and the stages it takes from. So a change to one
  route makes no stage of another anew
  ([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).

## 5. Checks

A check, its kinds and readers, and what it proves are
[`envs.md`](envs.md) § 6.

## 6. Scheduler kinds — how femkit talks to a scheduler

How femkit drives a package manager, a manager kind, is
[`envs.md`](envs.md) § 3.8.

A scheduler kind file, `femkit/data/schedulers/<kind>.toml`, declares
everything femkit says to one scheduler: its command lines as argument
templates, and how to read its answers. femkit ships two, `local` and
`slurm`. Code keeps only the readers of answers too irregular for a
pattern. They are registered by ID and named in the kind. The kind's parts
are the `SchedulerKind` model's, on its format page
([`../formats/definitions.md`](../formats/definitions.md)), and
[`jobs.md`](jobs.md) § 7 says what each part declares.

The scheduler a machine has is a fact of that machine
([`jobs.md`](jobs.md) § 9). The language each one speaks is here, once, for
every machine of that kind.
