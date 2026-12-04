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
| An engine environment declares packages, sources, builds and checks. It declares nothing about a machine | 4, 5 |
| Everything in an environment comes from **conda-forge in one solve**, unless femkit builds it from a pinned source. Nothing comes from the host. pip installs nothing, except an opt-in record of test tooling, which the environment's own pip installs when asked | 4.1 |
| How to drive a package manager or a scheduler is a **kind** file. Adding a scheduler, or a manager of the conda family, is data plus, at most, a reader | 6 |

What is configured per user or per machine is not here: it is
[`config.md`](config.md). What a run writes is [`jobs.md`](jobs.md).

## 1. What a shipped definition is

femkit ships these definitions under `femkit/data/`, beside its templates
([`projects.md`](projects.md) § 7):

```text
femkit/data/
├── channels.txt               the channel order every environment is solved with
├── control.txt                the control environment's packages, as `conda create --file` reads them
├── launcher.sh                the `femkit` command's text, which the install script fills and writes (envs.md § 7)
├── process.toml               how every process femkit starts for an environment begins, and what femkit's own
│                              Python sheds of the shell. It holds the variables it passes and removes, how a shell
│                              function a scheduler kind declares is passed, the system PATH, what it sets, and the
│                              folders inside the prefix that every install step there runs with (envs.md § 4.4)
├── naming.toml                every environment's name with the package manager: `femkit`, `femkit-<name>` (envs.md § 1)
├── home.toml                  femkit's home: its variable, its default and each folder's place. Its model is
│                              core/homerule.py's. core/dirs.py, the install script and tools/manual.py read it
│                              (config.md § 2)
├── where.toml                 where a process runs (a workstation, a login node, a scheduler job) and what each place
│                              says: what to do after an install step there was killed, and bootstrap's warning
│                              (envs.md § 6.2); and whether the web server listens on a Unix socket there (web.md § 4)
├── commandline.toml           the command line's own words: its own options, its question for consent, its headings,
│                              what its progress says, and the theme templates' prose (api.md § 4)
├── groups.toml                the command groups, in the order of work: each one's title, sentence, manual chapter,
│                              icon and accent. The command line and the page read it (api.md § 6)
├── environments/<name>.toml   one per environment, an engine's or a tool's (§ 4.7). Today these are ngsolve, elmer,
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
│                              `module` or a `command`, with its time limit, variables and environment. A file a
│                              stage's job runs is keyed by its path from femkit/engines/, the monitor among them, and
│                              states its `version`: serial, date and SHA-256. A program states its modules once, each
│                              an entry of its own, and, for the person's Python, its time limit. Its environment is its
│                              stage's. The monitor is marked `every_run`, and is copied beside every run. The two
│                              modules every such program has are marked `beside`, once. The path rule admits
│                              `core/process.py` (envs.md § 4.4; workflow.md § 2.1; `femkit/definitions/programs.py`)
├── artifacts.toml             the artifact types between stages (workflow.md § 2.2)
├── jobs/files.toml            every file of a calculation folder, a launch folder and a run. It also holds what the run
│                              script says when it stops (`[stops]`), and what a folder that a job still going holds
│                              says of that job (`[holds]`) (jobs.md §§ 1.1, 4, 5.5)
├── managers/<kind>.toml       how to drive a package manager (conda, mamba)
├── schedulers/<kind>.toml     how to talk to a scheduler (local, slurm)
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
  Elmer's. The command itself is data (§ 4).
- **Check programs.** They are small numerical problems that run inside the
  engine's environment and write the common summary (§ 5.3).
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

- its plan (§ 4.8);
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
  accepts (§ 4.3);
- an engine's plan (§ 4.8) does one of these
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
  [`envs.md`](envs.md) § 4.4);
- a key that the install script reads without a TOML parser is not written
  on one line of its table as `key = value`, or an inline table there writes
  its keys in another order than its model's. Such keys lie in a manager
  kind, a scheduler kind, `process.toml`, `naming.toml` and `home.toml`, each
  marked `line` in its model ([`core.md`](core.md) § 2). The script would
  read the key wrong, or skip it ([`envs.md`](envs.md) § 7);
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
([`envs.md`](envs.md) § 7): `naming.toml`, `process.toml`, `channels.txt`,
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

The control environment is made by the manager kind's `create`, like any
engine environment, by its name, `femkit` ([`envs.md`](envs.md) § 1). The
declared channels are named on its command line, each by its full address,
as the kind's `channel` writes one, and none of the person's own channels
([`envs.md`](envs.md) § 4.4). Its packages come from `--file control.txt`.

## 4. Engine environment

```toml
engine = "ngsolve"                     # registered engine adapter ID
version = "6.2.2606"                   # what its version command must state
version_command = ["python", "-c", "import ngsolve; print(ngsolve.__version__)"]
description = "Netgen/NGSolve with MPI and threads"
default = true                         # part of `env install --all`
thread_variables = ["NGS_NUM_THREADS"]   # set to a run's threads per rank
fixed_variables = { OMP_NUM_THREADS = "1" }   # set to these values in every check and run

[packages]                             # besides its toolchain's
conda = ["openmpi", "mumps-mpi", "hypre", "..."]
forbid = ["elmer", "amgx", "rocm"]     # families that must be absent from the solved lock

[toolchain]                            # its own compilers and build tools (§ 4.6)
packages = ["gcc_linux-64=14", "gxx_linux-64=14", "gfortran_linux-64=14", "sysroot_linux-64=2.28", "cmake=4.5", "..."]
tools = ["cmake", "make", "..."]
compilers = { c = "CC", cxx = "CXX", fortran = "FC" }
mpi = { c = "mpicc", cxx = "mpicxx", fortran = "mpifort" }

[provides]                             # what the audit finds inside the prefix, beyond the toolchain's tools
executables = ["python", "mpirun"]
modules = ["ngsolve", "netgen"]

[cuda]                                 # the CUDA environment, ngsolve-cuda (§ 4.5)
description = "CUDA: device matrices and preconditioners for iterative solves"
packages = ["cuda-version=12.9", "cuda-compiler=12.9.1", "..."]
executables = ["nvcc"]

[[sources]]
id = "netgen"
archive = "https://codeload.github.com/NGSolve/netgen/tar.gz/<commit>"
sha256 = "<archive hash>"
commit = "<40-hex commit>"
release = "v6.2.2606"
into = "netgen"                        # path under the prefix's source tree
version_text = "v6.2.2606-0-a3e08f0"   # written as version.txt: stands in for `git describe` in an archive

[[builds]]
id = "ngsolve"
source = "ngsolve"
after = ["netgen"]
cuda_architectures = true              # in the CUDA environment, compiled for build.cuda_architectures (§ 4.5)
rpath = ["lib"]

[builds.options]                       # CMake cache entries, TOML-typed
USE_MPI = true
NETGEN_DIR = "{prefix}/lib/cmake/netgen"

[builds.cuda_options]                  # set only in the CUDA environment (§ 4.5)
USE_CUDA = true
```

Every environment, an engine's or a tool's (§ 4.7), states its
`version_command`: the command, run in its prefix, that states its version.
The install's `manifest` step runs it and requires `version`
([`envs.md`](envs.md) § 4.1). What the command states is the last non-empty
line it prints. The exception is an engine that registers a version reader
for output too irregular for that: Elmer's `ElmerSolver -v`, whose
`Version: 26.2-…` line is not the last line. `provides` lists what the audit
finds beyond the toolchain's tools, which the `toolchain` step proves
(§ 4.6).

With the map (plan § 4, T, "The map"), an engine environment's `[plan]`,
`[parser]` and `[inputs.*]` move to the engine's `engine.toml`, and the
environment file keeps `engine` and how the environment is installed
([`translation.md`](translation.md) § 3).

### 4.1 Where each part comes from

An environment holds what its file lists, and nothing from the host. Each
part has one source:

| what | listed in | installed by | from |
|---|---|---|---|
| compilers, the sysroot, and every tool a build calls | `[toolchain] packages` (§ 4.6) | the package manager, conda or mamba | conda-forge |
| libraries, MPI, Python and its packages | `[packages] conda` | the package manager, in the same solve | conda-forge |
| the GPU compilers and libraries of the CUDA environment | `[cuda] packages` (§ 4.5) | the package manager, in the same solve | conda-forge |
| each engine, and anything femkit needs at a version, option or patch that conda-forge does not offer | `[[sources]]`, `[[builds]]` (§ 4.2) | femkit's build steps, inside the prefix, with its toolchain | an archive pinned by its commit and SHA-256 |
| a package that a project's scripts need, in the environment that runs them (§ 4.7) | the project file's table named after that environment ([`models.md`](models.md) § 2) | the package manager, on each machine. It goes in the create's solve, or into the prefix as it stands when a project adds it ([`envs.md`](envs.md) § 4.1) | conda-forge |
| a Python package that conda-forge does not have | `[packages] pip` | nothing, unless the record is opt-in test tooling (below). The environment's own pip installs that inside the prefix, when asked. Any other pip record is refused. What a script imports is what its environment's definition lists, and what its own project's packages for that environment name ([`models.md`](models.md) § 2) | PyPI, for an opt-in record alone |

The rule: everything comes from conda-forge, solved once and together, unless
femkit must build it. pip itself is in every environment with Python, but
femkit installs nothing with it, except an opt-in record of test tooling
(below). The reason is that a package pip installs sits outside the solve.
The manager cannot pin it with the rest, rebuild it exactly, or keep it from
replacing a library the solve chose. The first install records the exact
solution (the lock, [`envs.md`](envs.md) § 4). `forbid` names what must be
absent from it, and it is checked against that lock, never against the host.

**Opt-in records: test tooling a plain install leaves out.** A package or a
step that nothing needs in order to use femkit, such as the test tooling of
the environment the tests run in, is declared on its own record with
`opt_in`. `opt_in` is the reason a plain install leaves it out. It is never
declared in a second list beside the packages: `opt_in` is a field on any
record kind ([ADR 0030](../decisions/0030-developer-tools-opt-in.md)):

- **A conda package** of `[packages] conda`,
  `{ spec = "…", opt_in = "…" }`. It is never in the create's solve, so the
  saved lock and the install fingerprint stay the plain install's. When
  asked, the manager's own `install` delivers it into the prefix as it
  stands, after the create, as a project's packages are
  ([`envs.md`](envs.md) § 4.1).
- **A pip package** of `[packages] pip`, `{ spec = "…", opt_in = "…" }`.
  This is the one exception to "femkit installs nothing with pip". An opt-in
  record may be a pip package. The environment's own pip installs it inside
  the prefix, in pip's isolated mode, with the person's pip settings set
  aside ([`envs.md`](envs.md) § 4.4), since what it brings a plain install
  never holds. A pip record without `opt_in` is refused.
- **A step**, `[[steps]]`, for what the packages alone cannot put down, such
  as a browser download. It holds:
  - an `argv`, run inside the prefix through the manager's own `run`
    ([`envs.md`](envs.md) § 4.4);
  - where the step's effect must hold whenever the environment is entered,
    the activation `hook` it leaves. The hook is the variables it sets, by
    name and value. A value names the prefix by `{prefix}`, and by nothing
    else. femkit's code writes the hook as a file, where the manager kind
    says activation hooks go (`activate.hooks`, § 6), and runs the step with
    those variables set;
  - `leaves`: the file inside the prefix, by its path from it, that is there
    once the step's work is whole. `*` stands for any run of characters
    within one part. Whether the step ran is read off disk by this file, as
    a package's record is.

  No shell string is data: an `argv` is a list of words, and a hook is its
  variables.

Every record states `opt_in`. A package that a plain install takes is its
bare constraint. A pip package and a step exist only as opt-in records,
since a plain install installs nothing with pip and runs no step. A pip
package or a step without `opt_in` does not load, nor does a step without
`leaves`.

What every step inside a prefix runs with, beyond its activation, is
declared once for every step, in `process.toml`'s step variables
([`envs.md`](envs.md) § 4.4), never by a step. That is its temporary folder,
pip's cache and npm's, each inside the prefix, so removing the environment
removes them.

The `web` environment is the one the web tier's tests run in
([`testing.md`](testing.md) § 1). It declares today's test tooling, as the
person's earlier tool declares its own. Its file,
`femkit/data/environments/web.toml`, is the one home of the records and
their reasons: Playwright and pytest-playwright as opt-in pip packages, and
the step that puts chromium inside the prefix, with its hook and the file it
leaves.

- **The browser goes inside the prefix.** By default, `playwright install`
  writes to `~/.cache/ms-playwright`, outside every environment, where it is
  kept after the environment is removed. The step runs with its hook's
  variables set, so the browser lands in the prefix's own
  `share/ms-playwright`. The hook keeps them set whenever the environment is
  entered. It is written with the prefix as the manager's own variable names
  it, so a moved or cloned environment stays right. Removing the environment
  removes the browser.
- **No elevated privilege, ever.** `playwright install-deps`, which installs
  the system's packages as root, is never run. A system library that the
  browser needs and the host lacks is a host prerequisite, like the package
  manager itself.
- **Outside the install fingerprint**, since a plain install never takes
  them. `forbid` holds the lock. Whether each opt-in record is there is read
  off disk, and never recorded in the manifest
  ([`envs.md`](envs.md) § 3.1): a conda package's record in `conda-meta/`,
  a pip package's `*.dist-info`, and a step's by the file it `leaves`.
- **The browser's step leaves Playwright's own mark.** Playwright writes
  `INSTALLATION_COMPLETE` into a browser's folder once that browser is
  downloaded and unpacked whole. Its install skips a browser whose folder
  holds it, so the step is run again at no cost. This was read in Playwright
  1.65.2's `browserFetcher`, in its package, and not run. The folder
  `share/ms-playwright/chromium-1255/` was seen holding it, in a web
  environment, 2026-11-30. Any revision's folder counts.

### 4.2 Builds

- Compilers come from the environment's toolchain (§ 4.6). Entering the
  prefix sets each variable that its `compilers` names. The `toolchain` step
  refuses, before any source is fetched, a compiler that resolves outside the
  prefix.
- **Option types come from TOML**: a boolean becomes `BOOL`, and anything
  else `STRING`. After configuring, every declared option must be one the
  project read, and it must be present in the build's `CMakeCache.txt`. An
  option the project read is one absent from CMake's own list of variables
  it was given and never read. A misspelt option, or one dead where it is
  declared (inside a switch that is off), fails the build instead of being
  ignored.
- **Framework-owned options** are not declarable: the install prefix, the
  generator, the build type, the RPATH policy, test enablement, the
  package-registry refusal and the CUDA architectures. The generator is left
  to CMake's own default (make, on Linux). Every pinned project builds and
  tests itself that way, and femkit builds each as its authors do
  ([ADR 0007](../decisions/0007-cmake-default-generator.md)).
- `cuda_architectures = true` marks a build that is compiled for CUDA
  architectures in the CUDA environment (§ 4.5). The architectures come from
  the user's configuration ([`config.md`](config.md) § 3), never from a
  device query.

### 4.3 Placeholders

Placeholders use the core's one grammar ([`core.md`](core.md) § 2.1). Each
templated field declares the names it accepts on its schema model
(`placeholders`), and `docs/reference/` lists them for each field. For
example, build options take `{prefix}`, `{source:<id>}` and `{build:<id>}`.
Any other name fails at load, and an `<id>` must name a declared source or
build. A manager command must also pass each name it is rendered with, or it
fails at load: `{name}` on an environment, and `{file}` for a create from a
lock.

### 4.4 Threads

`thread_variables` are set to the run's threads per rank. `fixed_variables`
are set to their declared values. Together they keep a library from starting
threads that nobody asked for. NGSolve's task manager uses
`NGS_NUM_THREADS`, and its BLAS would otherwise take every core through
`OMP_NUM_THREADS`. A variable may appear in only one of the two.

### 4.5 CUDA: a second environment

GPU acceleration helps a narrow class of finite-element work, and a CUDA
build costs a toolkit, extra sources and architecture pins
([ADR 0005](../decisions/0005-cuda-environments.md)). So a definition with a
`[cuda]` part is two environments, both made by the catalogue from the one
file:

| environment | holds | default |
|---|---|---|
| `<name>` | the definition without its `[cuda]` part: CPU solvers, MPI, threads | as the file says |
| `<name>-cuda` | the definition with it | never: installed on request |

What the CUDA environment adds, all of it declared:

- `[cuda]` holds:
  - `description`, appended to the environment's own in `env list`;
  - `packages`, conda constraints solved only for `<name>-cuda`;
  - `executables` that the audit finds only there;
  - `[[cuda.sources]]` and `[[cuda.builds]]`, the sources and builds that
    only it has, such as Elmer's AmgX. A build of the definition may name
    one of these in `after`. In `<name>`, that entry is dropped.
- On a build of the definition, `cuda_architectures = true` compiles it for
  `build.cuda_architectures` in `<name>-cuda`. `[builds.cuda_options]` are
  cache entries added there. In `<name>`, each boolean among them is set
  false, and the rest are left out.
- A check with `device = true` exists only in `<name>-cuda`. An agreement
  group that is left with one check in `<name>` is dropped there.

What loading refuses:

- a build with `cuda_architectures` or `cuda_options`, or a device check, in
  a definition without the `[cuda]` part;
- a `[cuda]` part that adds nothing: no package, executable, source or
  build, and nothing marked for CUDA. Its environment would be `<name>`
  under another name;
- `cuda_options` on a `[cuda]` build. That build exists only in
  `<name>-cuda`, so all its cache entries go in `options`;
- one cache entry in both a build's `options` and its `cuda_options`. Which
  value `<name>-cuda` gets would be a guess;
- in what `<name>` runs, anything that only `[cuda]` declares. A check
  without `device` may not name a `[cuda]` build or source. A build's plain
  `options` may not name one, though its `cuda_options` may;
- a definition named `control`, the control environment's name
  ([`envs.md`](envs.md) § 1), or one whose name ends in `-cuda`.

The two are separate prefixes, with their own fingerprints and states.
`build.cuda_architectures` enters only the CUDA one's. A job that asks for a
GPU runs in the CUDA environment ([`jobs.md`](jobs.md) § 3).

### 4.6 Toolchain

An environment with builds declares its own toolchain in `[toolchain]`.
Environments may need different compilers, versions or patches, so none
shares another's ([ADR 0006](../decisions/0006-toolchain-first.md)):

| key | holds |
|---|---|
| `packages` | The compilers, the sysroot, and every tool a build calls: CMake, make, pkg-config, git, the shell utilities. They are solved into the environment. The sysroot is the C library that the builds link against, so it sets the oldest glibc their binaries run on |
| `tools` | The executables a build calls. The toolchain check requires each to resolve inside the prefix |
| `compilers` | Each language (`c`, `cxx`, `fortran`), mapped to the variable that the activation sets to its compiler. There is at least one |
| `mpi` | Each language, mapped to the MPI compiler wrapper the environment provides, for a language that `compilers` names (a wrapper drives that compiler). Where it is declared, the toolchain check builds with the wrappers and runs two ranks |

Its packages are solved with the environment's, so they enter its lock and
its install fingerprint. The `toolchain` install step proves it on the
machine before any source is fetched ([`envs.md`](envs.md) § 4.1, § 4.5).
Both shipped engines pin gcc 14 (ADRs 0003, 0004), `sysroot_linux-64=2.28`,
and CMake to its 4.5 series (ADR 0006). The sysroot is pinned because,
unpinned, the compilers take the newest sysroot, whose startup objects need
an x86-64-v3 processor.

### 4.7 A tool environment

An environment that runs no engine states no `engine`. Examples are what
femkit's own surfaces need, such as the web server and the tool its page is
built with ([`web.md`](web.md)), and Gmsh, for the geometry stage and Gmsh's
meshing ([`workflow.md`](workflow.md) § 2). Its `version_command`, as every
environment's (§ 4), states its version, read by its last line.

`femkit/data/environments/web.toml` is one such environment. It states no
engine, and its version is the last line that `node --version` prints. It
takes the control environment's packages (`control_packages`) beside Node.js
and flask. It provides `python`, `node`, `npm` and the module `flask`. Its
file is the one home of each value.

- A check program of its own states its version under the environment's own
  name, such as `gmsh`'s, `{"gmsh": …}`, since there is no engine to name it
  by (§ 5.3).
- `control_packages = true` takes the control environment's packages
  (`control.txt`), solved with its own. A tool environment that runs
  femkit's own code needs femkit's own libraries: `web` runs femkit's
  server. Taking them by reference keeps the two lists one. A change of
  `control.txt` changes its install fingerprint.
- A femkit program that an operation starts in a tool environment is
  declared in `programs.toml`, with its time limit there, never in the
  environment's file ([`envs.md`](envs.md) § 4.4). Examples are the
  definitions' program in `model_prep`, and the page's build in `web`. A
  program that a stage's job runs, such as the observe stage's in
  `postprocess`, is declared in the same `programs.toml`, by its path, with
  the modules it runs with. It takes its environment from its stage alone
  ([`workflow.md`](workflow.md) § 2.1).
- **A project's own packages.** A tool environment with a table of its name
  in the project file takes, beside its own packages, every package that the
  projects under the projects root list there. Which environments have one,
  and which of the person's scripts each serves, is [`models.md`](models.md)
  § 2. No field of the environment's definition says it; its file's comment
  points there.

  Each package is a conda constraint, as the project writes it. Each is
  taken once, from the declared channels, on each machine. They are solved
  with the environment's own packages when it is built. A package that a
  project adds later is delivered into the environment as it stands, by
  `env install` ([`envs.md`](envs.md) § 4.1). So they enter its lock, and its
  manifest records them. They never enter its install fingerprint, which is
  femkit's own set ([`envs.md`](envs.md) §§ 2, 4.3): a project's package
  never makes it `outdated`.
  - **Only new packages are taken.** What goes into an environment is
    femkit's recipe alone ([`envs.md`](envs.md) § 4.4). So an entry is never
    delivered when it names a package that the recipe declares or pins: the
    environment's own constraints, the control environment's where it takes
    them, and Python (`EnvironmentDefinition.held`). The project file's check
    says so at that entry, `package-held`. It is a warning for the name
    alone, which the environment holds already. It is an error for a version
    it is held to, which the recipe decides.
  - **Each project file's table is read alone**, through the project
    file's schema, never by opening the project. The models domain's one function reads it (`models/project.py`,
    `declared`). So a project whose other parts or keys do not load still
    declares its packages. A project file whose table does not read adds
    none, and the install's report notes it. With none declared, the
    environment is its definition alone.
  - **What a script may import**: the modules its environment provides, and
    those its own project's packages for that environment name, never
    another project's ([`models.md`](models.md) §§ 2, 5.2).
  - The projects lie above the envs domain, so femkit's start hands this
    domain what reads them ([`api.md`](api.md) § 6).
- A tool environment has no `toolchain`, `sources`, `builds`, `agreements`,
  `cuda`, thread or fixed variables. It is `default` when every project
  needs it: `gmsh`, which every geometry and every Gmsh mesh runs in, and
  `model_prep` and `postprocess`, where the person's Python runs. Otherwise
  it is installed when a person asks (`env install web`).
- It installs as any environment does, by the manager
  ([`envs.md`](envs.md) § 4.4). It uses the declared channels, and the
  Python minor that `control.txt` names (§ 3) when it provides `python`. It
  gets a solved and saved lock, the audit of `provides`, and its version
  command. femkit's own programs run in it as in an engine's, such as Gmsh's
  meshing in `gmsh`, so it shares their Python. Measured 2026-11-25: `gmsh`
  declared with Python unpinned was solved to Python 3.15.2, beside 3.12.16
  everywhere else.
- With no checks, it is `ready` once its manifest is written. Its checks,
  when it declares them, are `command` checks read by the generic readers
  (§ 5), since there is no engine adapter to read them. `gmsh`'s check
  builds the Laplace square from its template's script, meshes it with
  Gmsh's meshing program, and counts the groups the mesh holds. Each stage
  program is called, handed its documents and given the modules it runs
  with, exactly as Elmer's plan's geometry and mesh stages are, each stage in
  a folder of its own. A basic test holds the check to femkit's own folder
  writing for those stages.

### 4.8 An engine's plan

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

A check runs one bounded calculation inside the environment, and states the
numbers it must produce. The runner is generic, and only readers know an
engine.

```toml
[[checks]]
id = "hcurl-mpi"
kind = "command"
run = ["python", "-m", "femkit.engines.ngsolve.checks.hcurl", "{work}", "{threads}"]   # distributes when ranks > 1
ranks = 2
threads = 1
read = "summary"                       # reader ID
expect = { relative_residual = { max = 1e-9 } }   # the ranks and threads reported: the runner's to compare
agree = "hcurl-field"                  # agreement group, § 5.2
timeout = 300

[[checks]]
id = "amgx-gpu"
kind = "ctest"
build = "elmer"
test = "WinkelBmPoissonAMGX"
read = "elmer-solver-log"
expect = { reference_error = { max = 1e-5 }, amgx_solves = { min = 1 } }   # the device did the solves
agree = "winkel-poisson"
device = true

[agreements.hcurl-field]
quantity = "field_l2_norm"
rtol = 1e-9
```

### 5.1 Check kinds

| kind | runs |
|---|---|
| `command` | `run`, through `launch.mpi` ([`config.md`](config.md) § 3.1) when `ranks > 1` |
| `ctest` | One named test from a build's test tree, located through CTest's own JSON listing. Its working directory must lie inside the build tree. The test launches its own ranks, and `ranks` states what its log must report (§ 5.2). With `upstream_verdict = false`, the test's own pass or fail is set aside, and only `expect` and its agreement judge it. This is for a test whose stored reference does not hold for the pinned libraries, which the definition says |
| `pytest` | Named upstream test nodes, given relative to the source tree, from the deepest folder that holds them all. Plugin autoloading and the invocation's pytest options are off. The declared `plugins` are loaded first (`-p`; e.g. `mpi4py.MPI`, so MPI starts before the tests import an MPI build). The tests are judged from their JUnit report |

Every check runs inside its environment through the manager, in a fresh
`{work}` folder of its own under the validate's operation directory. It runs
with:

- the environment's `thread_variables` set to `threads`;
- its `fixed_variables` set;
- the femkit checkout as `PYTHONPATH`, with nothing inherited;
- the user's own site-packages off (`PYTHONNOUSERSITE=1`).

So nothing outside the prefix can stand in for what it built. That is how a
check program in `femkit/engines/<engine>/checks/` runs there, under the
import rule for `engines` ([`framework.md`](framework.md) § 1). `run` may
use `{prefix}`, `{work}`, `{ranks}` and `{threads}`.

A check fails when it exits non-zero (except a `ctest` that sets its
upstream verdict aside), outlives its `timeout`, or its reader refuses the
output. Otherwise its quantities are judged (§ 5.2).

### 5.2 What a check proves

- **The run is the one asked for.** The runner compares the `ranks` and
  `threads` that the reader reports with the check's own. A check on more
  than one rank or thread fails unless they are reported, and any reported
  must equal the check's. So its outcome proves that what was asked ran
  ([`framework.md`](framework.md) § 4). `expect` never names them, and
  loading refuses it if it does.
- Every `expect` entry is compared with the reader's quantities. A quantity
  the reader did not produce fails the check.
- Checks that share an `agree` group must give the declared quantity within
  `rtol` of one another, for every pair of members. A list is compared
  element by element, and the difference is relative to the larger of the
  two values. A group is judged when every member passed.
- A disagreement fails the group's `device = true` members when it has any,
  since the CPU path is the reference. Otherwise it fails every member. When
  a member without `device = true` did not pass, the device members fail
  too: their reference is gone.
- `device = true` marks a check that uses a GPU. It runs only when the
  person asks for the GPU (`validate --gpu`). Its expectations must prove
  that the device did the work: data in device memory, and solves that the
  GPU library counted. So a silent fallback to the CPU fails it, with the
  reason ([`framework.md`](framework.md) § 4). How device and non-device
  outcomes decide an environment's state is [`envs.md`](envs.md) § 5.

### 5.3 Readers

A reader turns one finished check's output into quantities, or refuses it
with the reason. It opens no file.

- The runner reads the files for it, through the core
  ([`framework.md`](framework.md) § 1 rule 1). These are the files the check
  wrote in this run that the reader asks for by name or pattern. They lie in
  the folder the check writes into: its `{work}` folder, or a `ctest`'s
  working directory.
- The runner gives it the check's ranks, threads and named tests. It also
  gives it the pinned `version`, with what it is a version of: the engine,
  or a tool environment's own name.
- Output older than the start is not this run's. The start is the time of a
  marker that the runner writes into that folder, so both times come from
  the file system that holds the outputs.
- A reader refuses output that reports another version than the pinned one.

| reader | owned by | reads |
|---|---|---|
| `summary` | the runner | `{work}/summary.json`, written by a check program for femkit. It holds `quantities`, as finite numbers or lists of them, and the runtime `versions` it observed. Its entry for the engine, or for a tool environment its own name, must be there and be the pinned version (`femkit/engines/summary.py`) |
| `junit` | the runner | the `pytest` kind's JUnit report: exactly the named tests, once each, none failed, errored or skipped |
| an engine's | its package, as `READERS` | output that femkit does not write, such as a solver's own test log. An environment may name only its engine's readers and the runner's |

## 6. Manager and scheduler kinds — how femkit talks to outside tools

A **kind** file declares everything femkit says to one family of external
tool: its command lines as argument templates, and how to read its answers.
Code keeps only the readers of answers too irregular for a pattern. They are
registered by ID and named in the kind.

| directory | one file per | declares |
|---|---|---|
| `managers/` | conda. mamba, 1.x and 2.x: every form measured on 1.5.9 and 2.9.0 by prefix. By name, the `environments` and `envs_dirs` queries, its shell hook and channels by their full addresses are not measured yet (plan § 4, J). micromamba, once measured (plan § 4, M1) | Each command on one environment by its name, `{name}`. The manager decides where the environment lies ([`envs.md`](envs.md) § 1). The commands are these. Create from constraints (the control environment's: `--file control.txt`), or from a lock. Run in an environment. Not built yet: the text its `run` prints when it cannot start a command ([`envs.md`](envs.md) § 4.4). Export the lock. Create from a lock, and remove: each names the declared channels as a create does, where the kind needs them (`channels_named`: conda does, and mamba refuses them on a removal) ([`envs.md`](envs.md) § 4.4). `channel`: how one declared channel is named, by its full address, `https://conda.anaconda.org/{channel}`, which no channel alias or custom channel of the person's re-routes. Report the version, root and platform. `environments`: every environment the manager lists, by prefix, as JSON. `names`: where the manager says its own name for each (conda's `envs_details`). `envs_dirs`: the folders where it keeps environments by their names. Together these say where femkit takes an environment's prefix, the one the manager names so, and where it finds a folder in the way that the manager does not list ([`envs.md`](envs.md) §§ 1, 3). `install`: the constraints that follow, installed into an environment as it stands, naming the declared channels. This is what delivers a package a project adds into the environment that takes it ([`envs.md`](envs.md) § 4.1; not measured yet on either kind). `settings`: the manager's own answer of which of the person's settings it read where (conda's `config --show-sources --json`). Each setting that would change what goes into an environment is set aside by the flags its solving commands carry (`neutralised`, saying how), or refused before any create (`refused`, with the value refused and what to change) ([`envs.md`](envs.md) § 4.4; none declared for mamba, not measured). `activate`: the kind's two ways a shell enters an environment by its name. This machine's `activation.command` chooses between them ([`config.md`](config.md) § 3.1). The first is the shell function, with the manager's own command that prints its hook for bash (`{exe} shell.bash hook` for conda), evaluated first. It is never a file derived from the binary's path, which on a cluster may be a module's wrapper. The second is the activate script (`source activate {name}`) and the `script` it finds on `PATH` ([`envs.md`](envs.md) § 6.2). `activate.hooks`: where in an environment's prefix the manager runs a hook on entering it. For conda it is `etc/conda/activate.d/`, as the earlier tool's hook is written there. conda's activation, and so its `run`, sources its `*.sh` scripts (conda 26.7.1's `activate.py` and its wrapper of `run`, read, not run). For mamba it is not measured, so none is declared, and a step that leaves a hook is refused under it. The hook names the prefix by the variable that `active` names, `$CONDA_PREFIX`. This is where femkit's code writes an opt-in step's hook (§ 4.1). `active`: the variable that either form sets to the prefix it entered. A run script reads it to verify that it entered the environment it was prepared for ([`jobs.md`](jobs.md) § 4). It is `CONDA_PREFIX` for both kinds, the variable conda's activation sets. That mamba's forms set it is not measured. A kind sets none of the manager's own variables: the manager runs as the person set it up ([`envs.md`](envs.md) § 4.4) |
| `schedulers/` | local, slurm | The parts of the `SchedulerKind` model (`docs/reference/`). Among them are its `passes`, the variables a job of the kind sees that a clean start passes, and its `functions`, the shell functions it needs passed ([`envs.md`](envs.md) § 4.4). [`jobs.md`](jobs.md) § 7 says what each is for |

The install script reads these without a TOML parser:

- a manager kind's `create`, `channel`, `remove`, `channels_named`,
  `environments`, `names` and `envs_dirs`;
- its `[settings]`'s `argv`, and each of its `[settings.refused]`;
- a scheduler kind's `passes` and `functions`.

Each is marked `line` in its model ([`core.md`](core.md) § 2). So a kind
that writes one of them across lines does not load, nor does a refused
setting with `change` before `when` ([`envs.md`](envs.md) § 7).

The manager in use, and the scheduler a machine has, are facts of that
machine ([`jobs.md`](jobs.md) § 9). The language each one speaks is here,
once, for every machine of that kind. A manager kind assumes the conda
family's shape: an environment named by `-n`, constraints on one command
line, and a lock printed to standard output. A manager of another shape
(pixi, say) would change this model, not just add a file.
