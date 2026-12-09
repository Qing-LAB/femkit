# Definitions — what femkit ships

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the definition files shipped with femkit, and their schemas.
It also decides the boundary between declared data and engine code.

## The short version

| rule | § |
|---|---|
| A **shipped definition** says what femkit supports: environments, the tools it drives, and the checks that prove an install. It is reviewed source, never per-user or per-machine | 1 |
| Generic code reads declared fields and registered IDs. It never tests an engine, manager or scheduler **name** ([`conventions.md`](../process/conventions.md) § 2) | 1 |
| Every field's type, default and description is defined **once**, on a schema model. The reference page is generated from it | 2 |
| Unknown keys, wrong types and dangling references fail **at load**, before any plan or process | 2.2 |
| The control environment is two plain lists, **`channels.txt`** and **`control.txt`**. The install script, the package manager and Python all read them | 3 |
| An engine environment's file also declares the engine's **plan**: how the conceptual steps become its stages | 4 |
| How to talk to a scheduler is a **kind** file. Adding a scheduler is data plus, at most, a reader | 6 |

What an environment's definition holds, its toolchain, its checks and the
manager kinds are [`envs.md`](envs.md) § 3 and § 6.

What is configured per user or per machine is not here: it is
[`config.md`](config.md). What a run writes is [`jobs.md`](jobs.md).

## 1. What a shipped definition is

femkit ships these definitions under `femkit/data/`, beside its templates
([`projects.md`](projects.md) § 7):

```text
femkit/data/
├── channels.txt               the channel order every environment is solved with
├── control.txt                the control environment's packages, as `conda create --file` reads them
├── launcher.sh                the `femkit` command's text, which the install script fills and writes (envs.md § 8)
├── process.toml               how every process femkit starts for an environment begins, and what femkit's own
│                              Python sheds of the shell. It holds the variables it passes and removes, how a shell
│                              function a scheduler kind declares is passed, the system PATH, what it sets, and the
│                              folders inside the prefix that every install step there runs with (envs.md § 5)
├── naming.toml                every environment's name with the package manager: `femkit`, `femkit-<name>` (envs.md § 3.1)
├── home.toml                  femkit's home: its variable, its default and each folder's place. Its model is
│                              core/homerule.py's. core/dirs.py, the install script and tools/manual.py read it
│                              (config.md § 2)
├── where.toml                 where a process runs (a workstation, a login node, a scheduler job) and what each place
│                              says: what to do after an install step there was killed, and bootstrap's warning
│                              (envs.md § 7.3); and whether the web server listens on a Unix socket there (web.md § 4)
├── commandline.toml           the command line's own words: its own options, its question for consent, its headings,
│                              what its progress says, and the theme templates' prose (api.md § 4)
├── groups.toml                the command groups, in the order of work: each one's title, sentence, manual chapter,
│                              icon and accent. The command line and the page read it (api.md § 6)
├── environments/<name>.toml   one per environment, an engine's or a tool's (envs.md § 3). Today these are ngsolve, elmer,
│                              and the tools: gmsh, for geometry scripts and Gmsh's meshing; model_prep, for a
│                              project's definitions.py and nothing else; postprocess, for every observables part's
│                              observe.py and every output translator the person writes (T); and web
├── formulations/<family>.toml a formulation family, stated for every engine (models.md § 4)
├── meshers/<id>.toml          a mesher, the filler of a mesh block, which an engine's plan names (workflow.md
│                              § 2.3): gmsh and given; netgen with checklist item 14g
├── converters/<id>.toml       a converter, the filler of a convert block, which an engine's plan names
│                              (geometry.md § 8): elmergrid; readgmsh with slice 2
├── stages.toml                a stage folder's made-from file. It also holds the conceptual steps, and the blocks every
│                              engine realises them by where no engine's plan does. It holds the filler types, each with how
│                              one is chosen. It holds the stage kinds: for each, each slot with its source, how many stages
│                              it makes, the study's table its resources are read from, and the part whose files it brings
│                              (workflow.md § 2.1)
├── programs.toml              every femkit program run inside an environment: the one registry, in one shape. Its key
│                              says what an entry is. A program an operation starts is keyed by a name and states a
│                              `module` or a `command`, with its time limit, variables and environment; neither where
│                              only its time limit is declared here: an environment's own version command (`version`),
│                              and a source's download, which runs no command (`fetch`). A file a
│                              stage's job runs is keyed by its path from femkit/engines/, the monitor among them, and
│                              states its `version`: serial, date and SHA-256. A program states its modules once, each
│                              an entry of its own, and, for the person's Python, its time limit. Its environment is its
│                              stage's. The monitor is marked `every_run`, and is copied beside every run. The two
│                              modules every such program has are marked `beside`, once. The path rule admits
│                              `core/process.py` (envs.md § 5; workflow.md § 2.1; `femkit/definitions/programs.py`)
├── artifacts.toml             the artifact types between stages (workflow.md § 2.2)
├── jobs/files.toml            every file of a calculation folder, a launch folder and a run. It also holds what the run
│                              script says when it stops (`[stops]`), and what a folder that a job still going holds
│                              says of that job (`[holds]`) (jobs.md §§ 1.1, 4, 5.5)
├── managers/<kind>.toml       how to drive a package manager: conda, mamba (envs.md § 3.8)
├── schedulers/<kind>.toml     how to talk to a scheduler: local, slurm (§ 6)
├── units.toml                 the units a value may be written in, with exact factors, and the functions a formula may call (core.md §§ 11, 11.1)
├── properties.toml            the property list: names in femkit and each source (materials.md § 1)
├── dispersion.toml            the variables a material's data may vary with, and the dispersion models (materials.md § 2)
├── step_kinds.toml            the kinds of calculation and the variables each supplies (models.md § 4.2)
├── materials/<name>/          the shipped materials, seeding the global library (materials.md § 4)
├── importers/<source>.toml    how another library's files map onto femkit's (materials.md § 7)
├── states/<machine>.toml      each state machine declared as data (core.md § 7)
├── project/layout.toml        a project's parts, folders and object types (projects.md § 4)
├── web/page.toml              the web page's own structure (web.md § 8.1)
├── web/theme.toml             every design value of the page, both schemes, each colour with its help (web.md § 10.1)
├── web/colorblind.toml        the colour-blind preset: the theme's own format, setting only the colours it changes (web.md § 10.3)
└── templates/                 the settings file's template, and the project templates (projects.md § 7)
```

With the map (plan § 4, T, "The map"), the tree gains `engines/<engine>/`,
one engine's translation: its `engine.toml` and its map of each formulation
([`translation.md`](translation.md) § 3).

`step_kinds.toml` holds `stationary` alone. Its `frequency` kind joins with
Maxwell (plan § 4, M9). Two kinds of definition are not built yet, as the
person decided: couplings (after M9;
ADRs [0011](../decisions/0011-project-structure.md)–[0014](../decisions/0014-materials.md)),
and output translators
(T; [ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)):

```text
femkit/data/
├── couplings/<coupling>.toml  a coupling joining formulation families (models.md § 4.5)
└── translators/<name>         a standard output translator: its declaration and its script (workflow.md § 2.4)
```

A definition changes only when femkit changes. It is reviewed, versioned with
the code, and covered by the same tests. A person tunes their own machine
through configuration, never by editing these files.

Generic code acts on declared fields, and on IDs that engine adapters
register. Generic code is the planner, the builder, the check runner,
doctor, job preparation and the command line. Adding an engine adds one
environment file and one engine package. It changes no framework module.

Engine code lives in `femkit/engines/<engine>/`, and it provides only these:

- **Readers.** They turn the engine's own output (a solver log, a result
  file) into named quantities, each registered under an ID.
- **A version reader**, `read_version`. Only an engine whose version command
  prints its version too irregularly for its last line to be it has one:
  Elmer's. The command itself is data ([`envs.md`](envs.md) § 3.2).
- **Check programs.** They are small numerical problems that run inside the
  engine's environment and write the common summary ([`envs.md`](envs.md) § 6.4).
- **Its conversions.** These are the programs of the converters its plan
  names. They turn a mesh into the engine's own and write its report, and
  they run inside its environment ([`geometry.md`](geometry.md) § 8).
- **Its parser**, `parser.py`. Elmer's is built, and NGSolve's is not yet
  (plan § 4, checklist item 14g). It knows the engine's formats, by the
  one API of `femkit/engines/parsing.py` ([`models.md`](models.md) § 9.1;
  [ADR 0027](../decisions/0027-the-translation.md) decision 22). It has
  three functions:
  - Its `write`, for each formulation the engine declares, returns the form
    of its solver's input for a case. It is handed each value already in the
    engine's units, with its origin, and it spells it. It runs in femkit's
    own process at prep. femkit renders the form as text and checks it.
  - Its `status`, the solve stage's check, gives the one run-status record
    from the engine's log, the run's messages where femkit's program for
    the engine wrote them, and the exit code. The record says whether the solve
    finished and whether its solver converged. It gives its steps, residuals
    and norm, and what the engine used. It never reads a field's values.
  - Its `read`, the read stage's program, gives the standard form from the
    engine's result files.

  The parser comes with the fixtures it declares, which the one generic test
  of every parser runs.
- **Its main loop and its modules**, for an engine whose input is a
  program: femkit's main loop, its library, the tables' layout and one
  module for each formulation, every file femkit runs in its solve. The main
  loop is an entry of `programs.toml` that the engine's `[parser]` names as
  `solve`, and the rest are its modules, each an entry with its own serial
  ([`models.md`](models.md) § 9.1;
  [`workflow.md`](workflow.md) § 2.1). NGSolve's come with checklist item
  14g.
- **Finalizers**, with M8. Each applies a kind of customization
  ([`models.md`](models.md) § 9.1).

An engine's environment definition also declares these
([`models.md`](models.md) §§ 6.1, 9.1):

- its plan (§ 4);
- its abilities, among them the forms of a value varying in space that it
  writes;
- its extension points;
- its engine-only options;
- the artifact types that a solve of it may write, for each formulation;
- the units its input is written in;
- the default of each parameter that no field states, with why it holds;
- the entries that every input of it states, and those that none states;
- its **translation** of femkit's convention. `[inputs.conditions]` and
  `[inputs.sources]` give, for each kind it takes, each parameter's keyword,
  the sign that femkit's value takes there, and the unit the keyword takes.
  `[inputs.properties]` gives the same for each material property it takes,
  by its name in the property list. Every field is written out, and every
  row is measured. A kind or a property with no row is one it cannot take;
- its syntax table for a field's formula;
- how what it used is read: its own reading of its input before its solve,
  or its log after;
- its `parser`: the path of its parser in `programs.toml`, the environment
  its read runs in, and, for an engine whose input is a program, the path
  of its main loop, `solve`.

A formulation states femkit's convention, the one its translation starts
from. That is each condition and source kind's `defines`: the quantity it
fixes, the normal it is taken along, and the sign its value takes, written
out ([ADR 0027](../decisions/0027-the-translation.md) decision 24).

Built in Elmer's: its plan, its parser, the artifact types its solve writes,
its units, its defaults with their reasons, the entries every input states
and none states, and its translation. Not built yet (plan § 4, T): its
abilities, extension points, syntax table, and how what it used is read. Its
engine-only options come with M8. With the map (plan § 4, T, "The map"),
what this list holds moves to the engine's `engine.toml` and its maps (§ 4;
[`translation.md`](translation.md) § 3).

## 2. Schemas

### 2.1 One definition per field, one list of types

The catalogue's record (`definitions/catalogue.py`) holds one field for each
type of shipped definition. Each field declares where its files are, its
model and its loader. The catalogue, `schema check`, `schema docs` and the
reference all read that list, and no other module keeps one.

Each definition type has one schema model. The model owns every field's
type, default, allowed values and description. No other module, document or
command keeps a list of those fields. A model lives in `femkit/definitions/`,
beside the catalogue. Among those models are a mesher's and a converter's
(`meshers.py`), and the property list's (`properties.py`). `geometry` and
`materials` own their rules, but their models live here, since the catalogue
sits below those packages ([`framework.md`](framework.md) § 1).

The other models are these:

- A state table's model is the core's (`StateTable`). So are the home
  rule's (`HomeRule`) and the command line's declaration's (`CommandLine`,
  `commandline.toml`, [`api.md`](api.md) § 4), which the core reads.
- The command groups' model (`groups.toml`, `Groups`,
  [`api.md`](api.md) § 6) is here. The command line and the page both read
  it.
- A template has no model of its own. It is a project, read through the
  part schemas ([`projects.md`](projects.md) § 7).
- The layout's model, the page's and the jobs catalogue's live in the
  packages that read them (`projects`, `page.py`, `jobs/layout.py`).
- The theme's model is here, in `definitions/`, below the `config` domain
  and the page, which both read it (`definitions/theme.py`).

`schema check` loads the files of those beside the table, rather than from
it. Each loads once per invocation (`ctx.cached`). A definition's identity is
its file stem: `environments/ngsolve.toml` defines the environment
`ngsolve`. The stem is not repeated inside the file.

### 2.2 Loading

One loader reads every definition type. A definition loads completely or
fails, naming the file, the key path and the reason. It fails when:

- a key is unknown, a value has the wrong type, or a required key is
  missing;
- a reference names nothing. This is one of these:
  - a build's source, a check's build or source, or a reader or engine ID,
    that no adapter registered;
  - a stage, mesher, converter or log-reader program, or a module one runs
    with, that `programs.toml` does not hold by its path, or that
    `femkit/engines/` does not hold;
  - a stage kind's `environment` that is no environment's name;
  - a slot of a kind that is stated nowhere, that is both stated and
    sourced, or that names a source its kind does not have;
  - a filler type whose rule is not of the closed list, whose
    `declarations` names no type of shipped definition (§ 2.1), or that
    maps no field of its declaration to a slot that a kind takes from it,
    or that names among its `stage_parts` a field its declarations have
    not;
  - `stages.toml`'s `status` naming no artifact type;
  - a `programs.toml` entry keyed by its path that states no `version`, or
    states a `module`, a `command`, an `environment` or `sets`; one keyed by
    a name that states `modules`, `beside`, `every_run` or `version`; a
    module a program names that is no entry of its own; a path outside
    `femkit/engines/`, other than `core/process.py`; two paths whose files
    would lie in one folder under one name; or more than one entry marked
    `every_run`;
  - a kind's `job` that no `[jobs]` declares (until plan § 4, checklist
    item 14b);
  - an input role `through` a role its kind does not have;
  - an artifact type that `artifacts.toml` does not declare;
  - an agreement group with one member;
- an ID repeats within its file, or a placeholder is not one its field
  accepts ([`envs.md`](envs.md) § 3.4);
- an engine's plan (§ 4) does one of these
  ([`workflow.md`](workflow.md) § 2; [`geometry.md`](geometry.md) § 6):
  - it names a conceptual step that `stages.toml` leaves to no plan;
  - it names a kind that no `stages.toml` declares, or one that the step it
    realises cannot hold;
  - it names a filler that no declaration holds, or one of another filler
    type than its kind's;
  - it names a kind twice in one route;
  - it has a block whose inputs neither the geometry nor a block before it
    gives, by type;
  - it names a key that the mesh recipe's schema does not hold, or it leaves
    a key of that schema unmapped. So no option of the description is
    dropped without a status;
- two chains of femkit's output translators reach one standard form from
  one artifact type. The person's own translators are parts of a project,
  and `project check` holds them to the same rule with femkit's
  ([`workflow.md`](workflow.md) § 2.4);
- two engine environments' definitions declare one engine, so the engine
  that `study prep --engine` names would not name one environment. The
  catalogue resolves an engine to its definition's environment alone
  ([`framework.md`](framework.md) § 5);
- the clean start removes a variable that no pattern of its own pass list
  takes. Such an entry removes nothing (`process.toml`,
  [`envs.md`](envs.md) § 5);
- a key that the install script reads without a TOML parser is not written
  on one line of its table as `key = value`, or an inline table there writes
  its keys in another order than its model's. Such keys lie in a manager
  kind, a scheduler kind, `process.toml`, `naming.toml` and `home.toml`, each
  marked `line` in its model ([`core.md`](core.md) § 2). The script would
  read the key wrong, or skip it ([`envs.md`](envs.md) § 8);
- `where.toml` leaves out a place where a process runs, or names another.

With the map (plan § 4, T, "The map"), the loader also checks each engine's
map when it loads it ([`translation.md`](translation.md) § 8).

Loading reads only definition files, and the science documents that a
formulation names (`models.md` § 4.3). It probes nothing, starts no process
and writes nothing. Importing a schema module loads nothing.

**The definitions an operation reads are its context's.** The folder of
definitions is one field of the operation's context, `Context.definitions`
([`api.md`](api.md) § 2.4). femkit fills it by one function,
`Context.from_process`, from its shipped folder, `femkit/data/` (the
checkout's, `dirs.definitions()`). It does so for every surface: the command
line, the page's server, and a job's own femkit. No variable, setting or
option fills it otherwise. **Every reader of shipped data reads under
`ctx.definitions` alone**, and none forms `femkit/data/` on its own. This is
the one list:

| reader | reads |
|---|---|
| the catalogue's loaders (`definitions/catalogue.py`), each once per invocation through `ctx.cached`, each loader it calls under the same folder | every type of its table (§ 2.1), the state tables among them |
| the layout's (`projects/layout.py`) | `project/layout.toml` |
| the page declaration's (`page.py`) | `web/page.toml` |
| the one theme model, and its writer of the tokens as custom properties (`definitions/`) | `web/theme.toml`, `web/colorblind.toml`. The person's `<config>/theme.toml` is user configuration, which `config theme` reads through the same model ([`config.md`](config.md) § 3.3) |
| the jobs catalogue's (`jobs/layout.py`) | `jobs/files.toml` |
| the templates' (`catalogue.templates`), and the settings file's template (`config/settings.py`) | `templates/` |
| the shipped materials': the door's seed of the global library (`projects/door.py`), and the materials domain's check of them | `materials/` |
| the launcher's source (`envs/control.py`) | `launcher.sh` |
| the `gmsh` environment's check (`engines/stages/environment_check.py`). From inside the environment, it finds the Laplace template beside femkit's data. It hands Gmsh's stage programs what Elmer's plan's geometry and mesh stages are handed. A basic test holds what it hands to femkit's own folder writing. This is plan § 7's debt on a command check's files. | `templates/laplace_square/` |
| the reference (`reference.py`, `schema check|docs`) | every one above |

Two shipped files are read outside the context:

- `commandline.toml`, the command line's own words ([`api.md`](api.md)
  § 4). The core reads it where no context is handed, such as for a result's
  text or a plan's. It reads it from the checkout once, when first asked
  (`commandline.declared()`). The catalogue loads the context's copy by the
  same model, for `schema check` and the reference.
- `home.toml`, femkit's home rule ([`config.md`](config.md) § 2), since its
  readers run before or beside femkit's Python.
  - `core/dirs.py` reads it once a process, when first asked, through its
    model in the core, `HomeRule`. The catalogue loads the context's copy by
    the same model, for `schema check` and the reference.
  - `scripts/install-env.sh` reads it before Python runs.
  - `tools/manual.py` reads the data file, importing nothing of femkit's, to
    unset the home's variable in a session.

  Each reads the checkout's file, and holds no copy.

The install script reads more of them in the same way, before Python runs
([`envs.md`](envs.md) § 8): `naming.toml`, `process.toml`, `channels.txt`,
`control.txt`, `launcher.sh`, which it fills, the scheduler kinds, and the
manager kinds, by their files' names. Plan § 4's item 2c cuts the script to
what must run before Python exists.

`tools/manual.py` reads two more, importing nothing of femkit's. It fills
`launcher.sh` to write a session's `femkit` command. It reads each manager
kind's `activate.executable`, and the variable the launcher hands femkit, to
unset them in a session, so a session names no manager.

`schema.provide`'s givers, and the registry's choices, are the names a field
may take from declared data. They take the context they are asked under. So
a help or a refusal built under a test's context names its definitions'
names. A test builds its context by the same function, with a folder of its
own: a copy that it edited. femkit's one code reads that folder as it reads
the shipped one ([`testing.md`](testing.md) § 2.1;
[ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md)).

### 2.3 Generated reference

`femkit schema docs` renders `docs/reference/` from the schema models. It is
in `femkit/reference.py`, beside the registry, because it reads every
domain's models. The state tables are not rendered yet
([`core.md`](core.md) § 7). A page holds each model's docstring, without the
citations a developer reads it by. It holds each field's meaning: its help,
and what its other annotations say, never its `doc`. The person reads these
pages from the manual, and none cites a contract ([`core.md`](core.md) § 2).
The committed pages are that output. A test renders them again and fails on
any difference. Contracts, guides and help text link to the reference
instead of restating fields.

`femkit schema check` loads every shipped definition, and a test runs it.
Beside the table, it checks what only the registry can:

- each state table's operations, by their names and their requests'
  fields;
- the layout, by its own rules ([`projects.md`](projects.md) § 4);
- each stage kind against the layout, as its one reader reads it: that the
  part kind it `brings` is one the layout declares, and that the file its
  program runs is a stage program of femkit's or one that every such part
  holds;
- that each stage kind's `resources` is a table that the study's schema
  declares. This is not built yet (plan § 4, checklist item 14b). Until
  then, it checks each job's `resources` in `[jobs]`;
- that `stages.toml`'s `closing` is a registered operation whose request
  takes its values;
- that each template is a project named by one step of the name rule;
- the page's declaration ([`web.md`](web.md) § 8.1);
- the theme, and the colour-blind preset by the same theme model: that each
  key is a colour the theme holds.

It checks the stage kinds against the layout because the layout's model and
reader are the projects domain's, above the catalogue. It checks the
`resources` and `closing` because the study's schema and the registry lie
above the catalogue too.

## 3. `channels.txt` and `control.txt`

The control environment holds Python and the libraries that the femkit
command itself needs. It also holds the test tooling that the basic tier
runs on, `pytest` and `pytest-xdist`, which femkit's own code never imports,
as the earlier tool's host environment holds them
([`testing.md`](testing.md) § 1). It is declared in two plain lists, because
the install script creates it before any Python exists. The files themselves
are the authority for what they list:

```text
channels.txt          control.txt
conda-forge           # comments and blank lines allowed
                      python=3.12
                      pydantic>=2,<3
                      ...
```

- **`channels.txt`** is the one home of the **channel order** every
  environment is solved with. It holds one bare channel name a line, and
  nothing else, because the install script passes each line to the manager
  as a channel, exactly as it stands. Loading refuses a blank line, a comment
  or a space.
- **`control.txt`** holds the control environment's packages, one
  constraint a line. This is the format that every conda, mamba and
  micromamba version reads with `create --file`. It is the one home of the
  **Python minor** (its `python=` line), which every engine environment
  shares.

The install script makes the control environment from these two lists
([`envs.md`](envs.md) § 8.2).

## 4. An engine's plan

An environment's definition file, its toolchain, its CUDA part, a
tool environment and opt-in records are [`envs.md`](envs.md) § 3. This
section is the one part of an engine environment's file that is not about
installing it.

An engine's environment definition declares its **plan**: how the
calculation's conceptual steps become that engine's stages. The conceptual
steps are the geometry, the mesh, the solve and the observables
([`workflow.md`](workflow.md) § 1). The plan is the translation of the
structure into what runs, and its best practice (the person, 2026-11-28;
[ADR 0027](../decisions/0027-the-translation.md)). `stages.toml` realises
the geometry and the observables the same way for every engine. The plan
declares the mesh and the solve:

```toml
[plan.mesh.geometry]                   # its route for a mesh from the geometry
blocks = [                             # in order, each a kind with its filler
  { kind = "mesh", filler = "gmsh" },          # Gmsh's meshing, in the environment the mesher provides
  { kind = "convert", filler = "elmergrid" },  # ElmerGrid's conversion, cut in place for the solve's ranks
]

[plan.mesh.geometry.recipe]            # each recipe key on this route: its status, the setting it becomes
size = { status = "exact", setting = "Gmsh's Mesh.MeshSizeMax" }
growth = { status = "exact", setting = "a Threshold field over a Distance field from the group" }
# …each key of the recipe's schema

[plan.mesh.given]                      # its route for a mesh the component's script writes
blocks = [{ kind = "mesh", filler = "given" }, { kind = "convert", filler = "elmergrid" }]

[plan.mesh.given.recipe]               # the script's own mesh takes no recipe key
size = { status = "unsupported", setting = "the script's own mesh: no size is applied" }
# …each key of the recipe's schema

[plan.solve]                           # the solve: the kind that realises it
kind = "solve"
loop = "femkit"                        # how it runs its case's loop: "femkit" | "engine"
```

- **A route** is the blocks that realise the mesh, in order. Each block is a
  stage kind with its filler, and a node of its own before the solve. Each
  runs in the environment its filler provides. That may be the solve's
  environment, as Netgen's is `ngsolve`, and the block is still its own: no
  plan places one step inside another block
  ([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)
  decision 10).
  - The geometry orders a route makes are those that all its blocks make.
  - Each block's filler is found among the declarations of its kind's
    filler type: a mesh block's among the meshers, and a conversion's among
    the converters. It is never found by its name alone.
  - A route of two blocks is a step split in two, as Elmer's Gmsh meshing
    and ElmerGrid's conversion are.
  - A route has at least one block. A plan with an empty route is refused
    when it loads, at its key. This refusal is built with checklist item
    14g; until then the loader accepts an empty route
    (plan § 4).
  - A plan may leave out its route for a mesh the component's script
    writes. No block then makes that mesh, so a study whose components
    write their own is refused at prep in that engine, `no-input` at the
    study's `mesh` ([`workflow.md`](workflow.md) § 2.2). NGSolve's plan
    leaves it out until slice 2.
- **The recipe's map** gives each key of the mesh recipe its status, and the
  setting it becomes, in words. There is one map for each route, because
  what one route honours, another may not. The script's own mesh takes none.
  A key's status is `exact`, `approximated` (with the approximation in words
  and its basis), or `unsupported`. The match reads each key's entry as a
  line ([`models.md`](models.md) § 6.2). The blocks' programs apply the
  recipe in their tools' terms ([`geometry.md`](geometry.md) § 6). The map
  is the one statement of what a route honours: a mesher declares no keys it
  honours of its own.
- **The solve** is the kind that `[plan.solve] kind` names: a kind that
  `stages.toml` declares, filled by the engine. So the conceptual step left
  to the plan names its block, as the mesh's route names its blocks.
- **The loop** says how the solve runs its case's loop: the sets that femkit
  forms at prep ([`models.md`](models.md) § 5.1). The person, 2026-12-02: "i
  believe this question is probably engine-specific. we have have a rigid
  mechanism … but also could allow customzied script if the engine is
  actually a fully customized script by itself"
  ([ADR 0032](../decisions/0032-one-job-per-case.md) decision 3). Its value
  is one of a closed list:
  - `femkit` is the rigid way that every engine can take. The engine's
    input is written for each set, and the engine runs on each set in turn,
    inside the solve's one run. That run is a run of sets
    ([`jobs.md`](jobs.md) § 5.6).
  - `engine` means that the engine's own solve loops. It is handed every set
    in one input, and it writes each set's files in the folder femkit names
    for it. This is for an engine whose input is a program: NGSolve's
    main loop, which femkit ships
    ([`models.md`](models.md) § 9.1;
    [ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)).

  `engine` is declared only where measured. Elmer's is `femkit`, and so is
  NGSolve's. Whether Elmer loops in one run of its own, and whether
  NGSolve's main loop runs a case's sets, are not measured. This is not
  built yet (plan § 4, checklist item 14b).
- **One function reads a plan**, `definitions/meshers.py`'s `plan`. The
  graph, folder writing and the `plan` filler rule read a plan through it
  ([`workflow.md`](workflow.md) §§ 2–5). A stage's identity holds no plan:
  the blocks a plan composes are each stage's kind, its filler and the
  stages it takes from, so a change to one route makes no stage of another
  anew ([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).
  No code compares an engine's name.
- Elmer's plan is above, and it is built. NGSolve's has one block from the
  geometry, Netgen's meshing, `netgen`. With slice 2 it gains a route for a
  component's own mesh, `given` then `readgmsh`
  ([`geometry.md`](geometry.md) § 8). Its route from the geometry is not
  built yet (plan § 4, checklist item 14g), nor its route for a component's
  own mesh (plan § 4, T, slice 2).

With the map (plan § 4, T, "The map"), three things change here
([`translation.md`](translation.md) §§ 4–6):

- The plan lies in the engine's `engine.toml`.
- Meshers and converters state the levels they keep as `keeps`, in level
  names. A converter's `hands`, which states them as numbers, goes.
- The recipe's rows lie on each mesher, and every engine whose route uses
  that mesher shares them. The `given` mesher's rows are `left_out`.

## 5. Checks

A check, its kinds and readers, and what it proves are
[`envs.md`](envs.md) § 6.

## 6. Scheduler kinds — how femkit talks to a scheduler

How femkit drives a package manager, a manager kind, is
[`envs.md`](envs.md) § 3.8.

A scheduler kind file, `femkit/data/schedulers/<kind>.toml` (today `local`
and `slurm`), declares everything femkit says to one scheduler: its command
lines as argument templates, and how to read its answers. Code keeps only
the readers of answers too irregular for a pattern. They are registered by
ID and named in the kind. The kind's parts are the `SchedulerKind` model's
(`docs/reference/`). Among them are its `passes`, the variables a job of the
kind sees that a clean start passes, and its `functions`, the shell
functions it needs passed ([`envs.md`](envs.md) § 5.1). The install script
reads those two without a TOML parser, so each is marked `line` in its model
([`core.md`](core.md) § 2). [`jobs.md`](jobs.md) § 7 says what each part is
for.

The scheduler a machine has is a fact of that machine
([`jobs.md`](jobs.md) § 9). The language each one speaks is here, once, for
every machine of that kind.
