# Definitions — what femkit ships

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the definition files shipped with femkit, their schemas,
and the boundary between declared data and engine code

## The short version

| rule | § |
|---|---|
| A **shipped definition** says what femkit supports: environments, the tools it drives, the checks that prove an install. It is reviewed source, never per-user or per-machine | 1 |
| Generic code reads declared fields and registered IDs; it never tests an engine, manager or scheduler **name** ([`conventions.md`](../process/conventions.md) § 2) | 1 |
| Every field's type, default and description is defined **once**, on a schema model; the reference page is generated from it | 2 |
| Unknown keys, wrong types and dangling references fail **at load**, before any plan or process | 2.2 |
| The control environment is two plain lists, **`channels.txt`** and **`control.txt`**, read by the install script, the package manager and Python alike | 3 |
| An engine environment declares packages, sources, builds and checks; nothing about a machine | 4, 5 |
| Everything in an environment comes from **conda-forge in one solve**, unless femkit builds it from a pinned source; nothing comes from the host, and pip installs nothing — but an opt-in record of test tooling, by the environment's own pip, when asked | 4.1 |
| How to drive a package manager or a scheduler is a **kind** file; adding a scheduler, or a manager of the conda family, is data plus, at most, a reader | 6 |

What is configured per user or per machine is not here: it is
[`config.md`](config.md). What a run writes is
[`jobs.md`](jobs.md).

## 1. What a shipped definition is

femkit ships these definitions under `femkit/data/`, beside its templates
([`projects.md`](projects.md) § 7):

```text
femkit/data/
├── channels.txt               the channel order every environment is solved with
├── control.txt                the control environment's packages, as `conda create --file` reads them
├── launcher.sh                the `femkit` command's text, which the install script fills and writes (envs.md § 7)
├── process.toml               how every process femkit starts for an environment begins, and what femkit's own Python sheds of the shell: the variables it passes and removes, how a shell function a scheduler kind declares is passed, the system PATH, what it sets, and the folders inside the prefix every install step there runs with (envs.md § 4.4)
├── naming.toml                every environment's name with the package manager: `femkit`, `femkit-<name>` (envs.md § 1)
├── home.toml                  femkit's home: its variable, its default, each folder's place — its model core/homerule.py's, read by core/dirs.py, the install script and tools/manual.py (config.md § 2)
├── where.toml                 where a process runs — a workstation, a login node, a scheduler job — and what each says: what to do after an install step there was killed, and bootstrap's warning (envs.md § 6.2)
├── commandline.toml           the command line's own words: its own options, its question for consent, its headings, what its progress says, the theme templates' prose (api.md § 4)
├── groups.toml                the command groups, in the order of work: each one's title, sentence, manual chapter, icon and accent, read by the command line and the page (api.md § 6)
├── environments/<name>.toml   one per environment, an engine's or a tool's (§ 4.7): today ngsolve,
│                              elmer, and the tools gmsh — geometry scripts and Gmsh's meshing —
│                              model_prep — a project's definitions.py, and nothing else — postprocess
│                              — every observables part's observe.py and every output translator the
│                              person writes (T) — and web
├── formulations/<family>.toml a formulation family, stated for every engine (models.md § 4)
├── meshers/<id>.toml          a mesher, the filler of a mesh block, which an engine's plan names (workflow.md
│                              § 2.3): gmsh and given; netgen with its measurement (plan § 4, T)
├── converters/<id>.toml       a converter, the filler of a convert block, which an engine's plan names
│                              (geometry.md § 8): elmergrid; readgmsh with NGSolve's plan (plan § 4, T)
├── stages.toml                a stage folder's made-from file. It also holds the conceptual steps, and the blocks every
│                              engine realises them by where no engine's plan does. It holds the filler types, each with how
│                              one is chosen. It holds the stage kinds: for each, each slot with its source, how many stages
│                              it makes, the study's table its resources are read from, and the part whose files it brings
│                              (workflow.md § 2.1)
├── programs.toml              every femkit program run inside an environment, the one registry, in one shape, each entry
│                              stating by one field what it is: one an operation starts, `module` or `command`, with its time
│                              limit, variables and environment; one a stage's job runs, `path`, named by its path from
│                              femkit/engines/ — the monitor among them — with its modules once and, for the person's Python,
│                              its time limit, its environment its stage's — the monitor marked `every_run`, copied beside every
│                              run — and the two modules every such program has, once, `core/process.py` admitted by the path
│                              rule (envs.md § 4.4; workflow.md § 2.1; `femkit/definitions/programs.py`)
├── artifacts.toml             the artifact types between stages (workflow.md § 2.2)
├── jobs/files.toml            every file of a calculation folder, a launch folder and a run; what the run script says when it
│                              stops (`[stops]`); what a folder a job still going holds says of that job (`[holds]`) (jobs.md §§ 1.1, 4, 5.5)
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

`step_kinds.toml` holds `stationary` alone; its `frequency` kind joins with
Maxwell (plan § 4, M9). Not built yet, decided by the person: couplings
(after M9; ADRs [0011](../decisions/0011-project-structure.md)–[0014](../decisions/0014-materials.md)),
and output translators (T; [ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)):

```text
femkit/data/
├── couplings/<coupling>.toml  a coupling joining formulation families (models.md § 4.5)
└── translators/<name>         a standard output translator: its declaration and its script (workflow.md § 2.4)
```

A definition changes only when femkit changes: it is reviewed, versioned
with the code, and covered by the same tests. A person tunes their own machine
through configuration, never by editing these files.

Generic code — planner, builder, check runner, doctor, job preparation, CLI —
acts on declared fields and on IDs registered by engine adapters. Adding an
engine adds one environment file and one engine package; it changes no framework
module.

Engine code lives in `femkit/engines/<engine>/` and provides only:

- **readers** — turn the engine's own output (a solver log, a result file) into
  named quantities, each registered under an ID;
- **a version reader**, `read_version` — only for an engine whose version
  command prints its version too irregularly for its last line to be it,
  Elmer's; the command itself is data (§ 4);
- **check programs** — small numerical problems that run inside the engine's
  environment and write the common summary (§ 5.3);
- **its conversions** — the programs of the converters its plan names,
  turning a mesh into the engine's own and writing its report, run inside
  its environment ([`geometry.md`](geometry.md) § 8);
- **its parser**, `parser.py` — Elmer's built, NGSolve's not yet (plan
  § 4, T) — the one module that knows the
  engine's formats, by the one API of `femkit/engines/parsing.py`
  ([`models.md`](models.md) § 9.1; [ADR 0027](../decisions/0027-the-translation.md)
  decision 22): its `write`, per formulation the engine declares, returns
  the form of its solver's input for a case, handed each value already in
  the engine's units with its origin and spelling it, run in femkit's own
  process at prep, which femkit renders as text and checks; its `status`,
  the solve stage's check, gives the one run-status record from the
  engine's log and exit code — whether it finished and whether its solver
  converged, its steps, residuals and norm, and what the engine used —
  never reading a field's values; its `read`, the read stage's program,
  gives the standard form from the engine's result files; with the
  fixtures it declares, which the one generic test of every parser runs;
- **finalizers** — M8: each applies a kind of customization
  ([`models.md`](models.md) § 9.1). An engine's environment definition
  also declares its plan (§ 4.8), its abilities — the forms of a value varying in space it writes among
  them — its extension points, its engine-only options, the artifact types
  a solve of it may write for each formulation, the units its input is
  written in, the default of each parameter no field states with why it
  holds, the entries every input of it states and those none states, its
  **translation** of femkit's convention — `[inputs.conditions]` and
  `[inputs.sources]`, for each kind it takes each parameter's keyword, the
  sign femkit's value takes there and the unit the keyword takes, and
  `[inputs.properties]`, the same for each material property it takes,
  by its name in the property list — every field written out and every
  row measured, a kind or a property with no row one it cannot take — its
  syntax table for a field's formula, how what it used is read — its own
  reading of its input before its solve, or its log after — and its
  `parser`: the path of its parser in `programs.toml` and the environment
  its read runs in ([`models.md`](models.md) §§ 6.1, 9.1). A formulation
  states femkit's convention, the one its translation starts from: each
  condition and source kind's `defines` — the quantity it fixes, the normal
  it is taken along and the sign its value takes, written out
  ([ADR 0027](../decisions/0027-the-translation.md) decision 24). Built in Elmer's: its
  plan, its parser, the artifact types its solve writes, its units, its
  defaults with their reasons, the entries every input states and none
  states, and its translation; its abilities, extension points, syntax table and how what it
  used is read not yet (plan § 4, T), its engine-only options with M8.

## 2. Schemas

### 2.1 One definition per field, one list of types

The catalogue's record (`definitions/catalogue.py`) holds one field per type of
shipped definition, each declaring where its files are, its model and its
loader: the catalogue, `schema check`, `schema docs` and the reference all read
that list, and no other keeps one.

Each definition type has one schema model. The model owns every field's type,
default, allowed values and description; no other module, document or command
keeps a list of those fields. A model lives in `femkit/definitions/` beside the
catalogue. Among those models are a mesher's and a converter's
(`meshers.py`) and the property list's (`properties.py`). `geometry` and
`materials` own their rules, but their models live here, since the
catalogue sits below those packages ([`framework.md`](framework.md) § 1).
A state table's model is the core's (`StateTable`), as are the home rule's
(`HomeRule`) and the command line's declaration's (`CommandLine`,
`commandline.toml` — [`api.md`](api.md) § 4), which the core reads. The
command groups' model (`groups.toml`, `Groups` — [`api.md`](api.md) § 6)
is here, and the command line and the page alike read it. A template has no model of
its own: it is a project, read through the part schemas
([`projects.md`](projects.md) § 7). The layout's model, the page's and the
jobs catalogue's live in the packages that read them (`projects`, `page.py`,
`jobs/layout.py`), and the theme's here, in `definitions/`, below the
`config` domain and the page, which both read it (`definitions/theme.py`);
`schema check` loads the files of those beside the table rather than
from it; each loads once per invocation (`ctx.cached`). A definition's identity is its file stem —
`environments/ngsolve.toml` defines the environment `ngsolve` — and the stem is
not repeated inside the file.

### 2.2 Loading

One loader reads every definition type. A definition loads completely or fails, naming the
file, the key path and the reason. It fails when:

- a key is unknown, a value has the wrong type, or a required key is missing;
- a reference names nothing. This is one of these:
  - a build's source, a check's build or source, or a reader or engine ID
    that no adapter registered;
  - a stage, mesher, converter or log-reader program, or a module one runs
    with, that `programs.toml` does not hold by its path or
    `femkit/engines/` does not hold;
  - a stage kind's `environment` that is no environment's name;
  - a slot of a kind that is stated nowhere, both stated and sourced, or
    naming a source its kind has not;
  - a filler type whose rule is not of the closed list, whose
    `declarations` names no type of shipped definition (§ 2.1), or that
    maps no field of its declaration to a slot a kind takes from it;
  - `stages.toml`'s `status` naming no artifact type;
  - a `programs.toml` entry stating none or more than one of `path`,
    `module` and `command`, a path outside `femkit/engines/` but
    `core/process.py`, two entries of one path, or more than one entry
    marked `every_run`;
  - a kind's `job` that no `[jobs]` declares (until plan § 4, checklist
    item 14b);
  - an input role `through` a role its kind has not;
  - an artifact type `artifacts.toml` does not declare;
  - an agreement group with one member;
- an ID repeats within its file, or a placeholder is not one its field
  accepts (§ 4.3);
- an engine's plan (§ 4.8) names a conceptual step `stages.toml` leaves
  to no plan, a kind no `stages.toml` declares or one the step it realises
  cannot hold, a filler no declaration holds or of another filler type than
  its kind's, a kind twice in one route, a block whose inputs neither the
  geometry nor a block before it gives by type, or a key the mesh recipe's
  schema does not hold; or leaves a key of it unmapped, so no option of the
  description is dropped without a status ([`workflow.md`](workflow.md)
  § 2; [`geometry.md`](geometry.md) § 6); two chains of femkit's output
  translators reach one standard form from one artifact type — the
  person's own, parts of a project, `project check` holds to the same rule
  with femkit's ([`workflow.md`](workflow.md) § 2.4);
- two engine environments' definitions declare one engine, so the engine
  `study prep --engine` names would not name one environment — the catalogue resolves an engine
  to its definition's environment alone ([`framework.md`](framework.md) § 5);
- two tool environments' definitions both take the packages projects
  declare (`projects`), since a project's scripts run in one environment
  (§ 4.7);
- the clean start removes a variable no pattern of its own pass list takes —
  such an entry removes nothing (`process.toml`, [`envs.md`](envs.md) § 4.4);
- a key the install script reads without a TOML parser — in a manager kind,
  a scheduler kind, `process.toml`, `naming.toml` and `home.toml`, each
  marked `line` in its model ([`core.md`](core.md) § 2) — is not written on
  one line of its table as `key = value`, or an inline table there writes
  its keys in another order than its model's: the script would read it wrong
  or skip it ([`envs.md`](envs.md) § 7);
- `where.toml` leaves out a place a process runs, or names another.

Loading reads only definition files, and the science documents a formulation
names (`models.md` § 4.3). It probes nothing, starts no process and
writes nothing; importing a schema module loads nothing.

**The definitions an operation reads are its context's.** The folder of
definitions is one field of the operation's context, `Context.definitions`
([`api.md`](api.md) § 2.4), which femkit fills by one function,
`Context.from_process`, from its shipped folder, `femkit/data/` — the
checkout's, `dirs.definitions()` — for every surface: the command line, the
page's server, a job's own femkit. No variable, setting or option fills it
otherwise. **Every
reader of shipped data reads under `ctx.definitions` alone**, none forming
`femkit/data/` on its own — the one list:

| reader | reads |
|---|---|
| the catalogue's loaders (`definitions/catalogue.py`), each once per invocation through `ctx.cached`, each loader it calls under the same folder | every type of its table (§ 2.1), the state tables among them |
| the layout's (`projects/layout.py`) | `project/layout.toml` |
| the page declaration's (`page.py`) | `web/page.toml` |
| the one theme model and its writer of the tokens as custom properties (`definitions/`) | `web/theme.toml`, `web/colorblind.toml` (the person's `<config>/theme.toml` is user configuration, which `config theme` reads through the same model — [`config.md`](config.md) § 3.3) |
| the jobs catalogue's (`jobs/layout.py`) | `jobs/files.toml` |
| the templates' (`catalogue.templates`) and the settings file's template (`config/settings.py`) | `templates/` |
| the shipped materials' — the door's seed of the global library (`projects/door.py`) and the materials domain's check of them | `materials/` |
| the launcher's source (`envs/control.py`) | `launcher.sh` |
| the `gmsh` environment's check (`engines/stages/environment_check.py`). From inside the environment, it finds the Laplace template beside femkit's data. It hands Gmsh's stage programs what Elmer's plan's geometry and mesh stages are handed. A basic test holds what it hands to femkit's own folder writing. This is plan § 7's debt on a command check's files. | `templates/laplace_square/` |
| the reference (`reference.py`, `schema check|docs`) | every one above |

Two shipped files are read outside the context. `commandline.toml`, the
command line's own words ([`api.md`](api.md) § 4): the core reads it where
no context is handed — a result's text, a plan's — from the checkout once,
when first asked (`commandline.declared()`); the catalogue loads the
context's copy by the same model for `schema check` and the reference. And,
since its readers run before or beside femkit's Python: `home.toml`,
femkit's home rule ([`config.md`](config.md) § 2) — read by `core/dirs.py`
once a process, when first asked, through its model in the core,
`HomeRule` — the catalogue loads the context's copy by the same model for
`schema check` and the reference — by
`scripts/install-env.sh` before Python runs, and by `tools/manual.py`,
which reads the data file, importing nothing of femkit's, to unset the
home's variable in a session; each reads the checkout's file, holding no
copy. `naming.toml` and `process.toml` the install script reads so too
([`envs.md`](envs.md) § 7).

`schema.provide`'s givers and the registry's choices — the names a field
may take from declared data — take the context they are asked under, so a
help or a refusal built under a test's context names its definitions' names.
A test builds its context by the same function with a folder of its own, a
copy it edited, and femkit's one code reads that folder as it reads the
shipped one ([`testing.md`](testing.md) § 2.1;
[ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md)).

### 2.3 Generated reference

`femkit schema docs` (in `femkit/reference.py`, beside the registry, because it
reads every domain's models) renders `docs/reference/` from the schema models
(the state tables are not rendered yet, [`core.md`](core.md) § 7) — each
model's docstring without the citations a developer reads it by, and each
field's meaning its help and what its other annotations say, never its
`doc`: the person reads these pages from the manual, and none cites a
contract ([`core.md`](core.md) § 2). The
committed pages are that output; a test renders them again and fails on any difference. Contracts,
guides and help text link to the reference instead of restating fields.
`femkit schema check` loads every shipped definition; a test runs it.
Beside the table, it checks what only the registry can:

- each state table's operations, by their names and their requests'
  fields;
- the layout, by its own rules ([`projects.md`](projects.md) § 4);
- each stage kind against the layout, as its one reader reads it: that the
  part kind it `brings` is one the layout declares, and that the file its
  program runs is a stage program of femkit's or one every such part
  holds;
- that each stage kind's `resources` is a table the study's schema
  declares. This is not built yet (plan § 4, checklist item 14b). Until
  then, it checks each job's `resources` in `[jobs]`;
- that `stages.toml`'s `closing` is a registered operation whose request
  takes its values;
- that each template is a project named by one step of the name rule;
- the page's declaration ([`web.md`](web.md) § 8.1);
- the theme, and the colour-blind preset by the same theme model: that
  each key is a colour the theme holds.

It checks the stage kinds against the layout because the layout's model
and reader are the projects domain's, above the catalogue. It checks the
`resources` and `closing` because the study's schema and the registry lie
above the catalogue too.

## 3. `channels.txt` and `control.txt`

The control environment holds Python and the libraries the femkit command
itself needs, and the test tooling the basic tier runs on — `pytest` and
`pytest-xdist`, which femkit's own code never imports, as the earlier tool's
host environment holds them ([`testing.md`](testing.md) § 1). It is declared in two plain lists, because the install script
creates it before any Python exists (the files themselves are the authority for
what they list):

```text
channels.txt          control.txt
conda-forge           # comments and blank lines allowed
                      python=3.12
                      pydantic>=2,<3
                      ...
```

- **`channels.txt`** is the one home of the **channel order** every environment
  is solved with: one bare channel name a line, nothing else, because the
  install script passes each line to the manager as a channel exactly as it
  stands; loading refuses a blank line, a comment or a space.
- **`control.txt`** is the control environment's packages, one constraint a
  line, the format every conda, mamba and micromamba version reads with
  `create --file`; it is the one home of the **Python minor** (its `python=`
  line), which every engine environment shares.

The control environment is made by the manager kind's `create` like any engine
environment, by its name, `femkit` ([`envs.md`](envs.md) § 1) — the declared
channels named on its command line, each by its full address as the kind's
`channel` writes one, none of the person's own ([`envs.md`](envs.md) § 4.4) —
with `--file control.txt` for its packages.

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
([`envs.md`](envs.md) § 4.1): what it states is the last non-empty line it
prints — unless its engine registers a version reader for output too irregular
for that, Elmer's `ElmerSolver -v`, whose `Version: 26.2-…` line is no last
line. `provides` lists what the audit finds beyond the toolchain's tools,
which the `toolchain` step proves (§ 4.6).

### 4.1 Where each part comes from

An environment holds what its file lists, and nothing from the host. Each part
has one source:

| what | listed in | installed by | from |
|---|---|---|---|
| compilers, the sysroot and every tool a build calls | `[toolchain] packages` (§ 4.6) | the package manager, conda or mamba | conda-forge |
| libraries, MPI, Python and its packages | `[packages] conda` | the package manager, in the same solve | conda-forge |
| the GPU compilers and libraries of the CUDA environment | `[cuda] packages` (§ 4.5) | the package manager, in the same solve | conda-forge |
| each engine, and anything femkit needs at a version, option or patch conda-forge does not offer | `[[sources]]`, `[[builds]]` (§ 4.2) | femkit's build steps, inside the prefix, with its toolchain | an archive pinned by its commit and SHA-256 |
| a package a project's observables scripts need, in `postprocess` (§ 4.7) | the project file's `[postprocess] packages` ([`models.md`](models.md) § 2) | the package manager, on each machine: in the create's solve, or into the prefix as it stands when a project adds it ([`envs.md`](envs.md) § 4.1) | conda-forge |
| a Python package conda-forge does not have | `[packages] pip` | nothing, unless the record is opt-in test tooling (below), which the environment's own pip installs inside the prefix when asked; any other pip record is refused. What a geometry script imports is what the `gmsh` environment's definition lists ([`geometry.md`](geometry.md) § 2) | PyPI, for an opt-in record alone |

The rule: everything comes from conda-forge, solved once and together, unless
femkit must build it. pip itself is in every environment with Python, but
femkit installs nothing with it — but an opt-in record of test tooling
(below) — because a package pip installs sits outside the
solve: the manager cannot pin it with the rest, rebuild it exactly, or keep it
from replacing a library the solve chose. The first install records the exact
solution (the lock, [`envs.md`](envs.md) § 4); `forbid` names what must be
absent from it, and is checked against that lock, never against the host.

**Opt-in records: test tooling a plain install leaves out.** A package or a
step that nothing needs to use femkit — the test tooling of the environment
the tests run in — is declared on its own record with `opt_in`, the reason a
plain install leaves it out, never in a second list beside the packages:
`opt_in` is a field on any record kind
([ADR 0030](../decisions/0030-developer-tools-opt-in.md)):

- a conda package of `[packages] conda`, `{ spec = "…", opt_in = "…" }` —
  never in the create's solve, so the saved lock and the install fingerprint
  stay the plain install's; delivered, when asked, by the manager's own
  `install` into the prefix as it stands, after the create, as a project's
  packages are ([`envs.md`](envs.md) § 4.1);
- a pip package of `[packages] pip`, `{ spec = "…", opt_in = "…" }` — the one
  exception to "femkit installs nothing with pip": an opt-in record may be a
  pip package, installed by the environment's own pip inside the prefix,
  in pip's isolated mode, the person's pip settings set aside ([`envs.md`](envs.md) § 4.4),
  since what it brings a plain install never holds. A pip record without
  `opt_in` is refused;
- a step, `[[steps]]`, for what the packages alone cannot put down — a
  browser download: an `argv`, run inside the prefix through the manager's
  own `run` ([`envs.md`](envs.md) § 4.4), and, where the step's effect must
  hold whenever the environment is entered, the activation `hook` it leaves
  — the variables the hook sets, by name and value, a value naming the
  prefix by `{prefix}` and nothing else — which femkit's code writes, as a
  file, where the manager kind says activation hooks go (`activate.hooks`,
  § 6), the step run with them set; and `leaves`, the file inside the
  prefix, by its path from it — `*` standing for any run of characters
  within one part — that is there once the step's work is whole, by which
  whether it ran is read off disk, as a package's record is. No shell string is
  data: an `argv` is a list of words, and a hook its variables.

Every record states `opt_in`: a package a plain install takes is its bare
constraint, and a pip package and a step exist only as opt-in records, since
a plain install installs nothing with pip and runs no step; a pip package or
a step without `opt_in` does not load, nor a step without `leaves`.
  What every step inside a prefix runs with beyond its activation — its
  temporary folder, pip's cache and npm's, each inside the prefix, so
  removing the environment removes them — is declared once, for every step,
  in `process.toml`'s step variables ([`envs.md`](envs.md) § 4.4), never by
  a step.

The `web` environment, the one the web tier's tests run in
([`testing.md`](testing.md) § 1), declares today's test tooling, as the
person's earlier tool declares its own — its file,
`femkit/data/environments/web.toml`, is the one home of the records and
their reasons: Playwright and pytest-playwright as opt-in pip packages, and
the step that puts chromium inside the prefix, its hook and the file it
leaves.

- **The browser goes inside the prefix.** `playwright install` writes to
  `~/.cache/ms-playwright` by default, outside every environment and kept
  after it is removed; the step runs with its hook's variables set, so the
  browser lands in the prefix's own `share/ms-playwright`, and the hook keeps
  them set whenever the environment is entered, written with the prefix as
  the manager's own variable names it, so a moved or cloned environment
  stays right. Removing the environment removes the browser.
- **No elevated privilege, ever.** `playwright install-deps`, which installs
  the system's packages as root, is never run; a system library the browser
  needs and the host lacks is a host prerequisite, like the package manager
  itself.
- **Outside the install fingerprint**, since a plain install never takes
  them; `forbid` holds the lock. Whether each opt-in record is
  there is read off disk — a conda package's record in `conda-meta/`, a pip
  package's `*.dist-info`, a step's by the file it `leaves` — never recorded
  in the manifest ([`envs.md`](envs.md) § 3.1).
- **The browser's step leaves Playwright's own mark.** Playwright writes
  `INSTALLATION_COMPLETE` into a browser's folder once that browser is
  downloaded and unpacked whole, and its install skips a browser whose
  folder holds it, so the step is run again at no cost (Playwright 1.65.2's
  `browserFetcher`, read in its package, not run; the folder
  `share/ms-playwright/chromium-1255/` holding it, seen in a web
  environment, 2026-11-30). Any revision's folder counts.

### 4.2 Builds

- Compilers come from the environment's toolchain (§ 4.6): entering the prefix
  sets each variable its `compilers` names. The `toolchain` step refuses, before
  any source is fetched, a compiler that resolves outside the prefix.
- **Option types come from TOML**: a boolean becomes `BOOL`, anything else
  `STRING`. After configuring, every declared option must be one the project
  read — absent from CMake's own list of variables it was given and never read —
  and present in the build's `CMakeCache.txt`. A misspelt option, or one dead
  where it is declared (inside a switch that is off), fails the build instead of
  being ignored.
- **Framework-owned options** — install prefix, generator, build type, RPATH
  policy, test enablement, package-registry refusal, CUDA architectures — are
  not declarable. The generator is left to CMake's own default (make, on
  Linux): every pinned project builds and tests itself that way, and femkit
  builds each as its authors do ([ADR 0007](../decisions/0007-cmake-default-generator.md)).
- `cuda_architectures = true` marks a build compiled for CUDA architectures in
  the CUDA environment (§ 4.5); they come from the user's configuration
  ([`config.md`](config.md) § 3), never from a device query.

### 4.3 Placeholders

The core's one grammar ([`core.md`](core.md) § 2.1). Each templated field
declares the names it accepts on its schema model
(`placeholders`), and `docs/reference/` lists them per field — build options
take `{prefix}`, `{source:<id>}` and `{build:<id>}`, for example. Any other
name fails at load, and an `<id>` must name a declared source or build. A
manager command must also pass each name it is rendered with — `{name}` on
an environment, `{file}` for a create from a lock — or it fails at load.

### 4.4 Threads

`thread_variables` are set to the run's threads per rank; `fixed_variables`
are set to their declared values. Together they keep a library from starting
threads nobody asked for — NGSolve's task manager uses `NGS_NUM_THREADS`, and
its BLAS would otherwise take every core through `OMP_NUM_THREADS`. A variable
may appear in only one of the two.

### 4.5 CUDA: a second environment

GPU acceleration helps a narrow class of finite-element work, and a CUDA build
costs a toolkit, extra sources and architecture pins
([ADR 0005](../decisions/0005-cuda-environments.md)). So a definition with a
`[cuda]` part is two environments, both made by the catalogue from the one file:

| environment | holds | default |
|---|---|---|
| `<name>` | the definition without its `[cuda]` part: CPU solvers, MPI, threads | as the file says |
| `<name>-cuda` | the definition with it | never: installed on request |

What the CUDA environment adds, all of it declared:

- `[cuda]`: `description`, appended to the environment's in `env list`;
  `packages`, conda constraints solved only for `<name>-cuda`; `executables`
  the audit finds only there; `[[cuda.sources]]` and `[[cuda.builds]]`, the
  sources and builds only it has — Elmer's AmgX. A build of the definition may
  name one of these in `after`; in `<name>` that entry is dropped.
- On a build of the definition: `cuda_architectures = true`, compiled for
  `build.cuda_architectures` in `<name>-cuda`; `[builds.cuda_options]`, cache
  entries added there — in `<name>` each boolean among them is set false and
  the rest are left out.
- A check with `device = true` exists only in `<name>-cuda`. An agreement
  group left with one check in `<name>` is dropped there.

What loading refuses:

- a build with `cuda_architectures` or `cuda_options`, or a device check, in a
  definition without the `[cuda]` part;
- a `[cuda]` part that adds nothing — no package, executable, source or build,
  and nothing marked for CUDA: its environment would be `<name>` under another
  name;
- `cuda_options` on a `[cuda]` build: it exists only in `<name>-cuda`, so all
  its cache entries go in `options`;
- one cache entry in both a build's `options` and its `cuda_options`: which
  value `<name>-cuda` gets would be a guess;
- in what `<name>` runs, anything only `[cuda]` declares: a check without
  `device` may not name a `[cuda]` build or source, and a build's plain
  `options` may not name one (its `cuda_options` may);
- a definition named `control`, the control environment's name
  ([`envs.md`](envs.md) § 1), or ending in `-cuda`.

The two are separate prefixes with their own fingerprints and states;
`build.cuda_architectures` enters only the CUDA one's. A job that asks for a GPU
runs in the CUDA environment ([`jobs.md`](jobs.md) § 3).

### 4.6 Toolchain

An environment with builds declares its own toolchain in `[toolchain]`:
environments may need different compilers, versions or patches, so none shares
another's ([ADR 0006](../decisions/0006-toolchain-first.md)):

| key | holds |
|---|---|
| `packages` | the compilers, the sysroot (the C library the builds link against, so the oldest glibc their binaries run on), and every tool a build calls — CMake, make, pkg-config, git, the shell utilities — solved into the environment |
| `tools` | the executables a build calls; the toolchain check requires each to resolve inside the prefix |
| `compilers` | language (`c`, `cxx`, `fortran`) → the variable the activation sets to its compiler; at least one |
| `mpi` | language → the MPI compiler wrapper the environment provides, for a language `compilers` names (a wrapper drives that compiler); declared, the toolchain check builds with them and runs two ranks |

Its packages are solved with the environment's, so they enter its lock and its
install fingerprint. The `toolchain` install step proves it on the machine
before any source is fetched ([`envs.md`](envs.md) § 4.1, § 4.5). Both shipped
engines pin gcc 14 (ADRs 0003, 0004), `sysroot_linux-64=2.28` — unpinned, the
compilers take the newest sysroot, whose startup objects need an x86-64-v3
processor — and CMake to its 4.5 series (ADR 0006).

### 4.7 A tool environment

An environment that runs no engine — what femkit's own surfaces need, such as
the web server and the tool its page is built with ([`web.md`](web.md)), or
Gmsh, for the geometry stage and Gmsh's meshing ([`workflow.md`](workflow.md) § 2) — states no `engine`;
its `version_command`, as every environment's (§ 4), states its version, read
by its last line. `femkit/data/environments/web.toml` is one: it states no engine, its
version is the last line `node --version` prints, it takes the control
environment's packages (`control_packages`) beside Node.js and flask, and it
provides `python`, `node`, `npm` and the module `flask` — its file the one
home of each value.

- A check program of its own states its version under the environment's own
  name — `gmsh`'s, `{"gmsh": …}` — since there is no engine to name it by (§ 5.3).
- `control_packages = true` takes the control environment's packages
  (`control.txt`), solved with its own: a tool environment that runs femkit's
  own code — `web` runs femkit's server — needs femkit's own libraries, and
  taking them by reference keeps the two lists one. A change of `control.txt`
  changes its install fingerprint.
- A femkit program an operation starts in a tool environment — the
  definitions' in `model_prep`, the page's build in `web` — is declared in
  `programs.toml`, with its time limit there, never in the environment's
  file ([`envs.md`](envs.md) § 4.4); a program a stage's job runs — the
  observe stage's in `postprocess` — is declared in the same
  `programs.toml`, by its path, with the modules it runs with, and takes its
  environment from its stage alone ([`workflow.md`](workflow.md) § 2.1).
- A tool environment whose definition states `projects = true` —
  `postprocess` — takes, beside its own, every package the projects under
  the projects root declare for their scripts, in their project files'
  `[postprocess] packages` ([`models.md`](models.md) § 2): each a conda
  constraint as the project writes it, every one once, from the declared
  channels on each machine — solved with its own when it is built, and a
  package a project adds later delivered into it as it stands by `env
  install` ([`envs.md`](envs.md) § 4.1) — so they enter its lock and its
  manifest records them, but never its install fingerprint, which is
  femkit's own set ([`envs.md`](envs.md) §§ 2, 4.3): a project's package
  never makes it `outdated`. Only new packages are taken: what goes into it
  is femkit's recipe alone ([`envs.md`](envs.md) § 4.4), so an entry naming a
  package its recipe declares or pins — its own constraints, the control
  environment's where it takes them, and Python (`EnvironmentDefinition.held`)
  — is never delivered, and the project file's check says so at that entry,
  `package-held`: a warning for the name alone, which the environment holds
  already; an error for a version it is held to, which the recipe decides. Each project file's `[postprocess]` is read
  alone, through the project file's schema, never by opening the project,
  by the models domain's one function (`models/project.py`, `declared`): a
  project whose other parts or keys do not load still declares its packages,
  and a project file whose table does not read adds none, noted in the
  install's report. With none declared, it is its definition alone. A project names, beside a package its scripts import by another
  name, that name (`{ conda = "scikit-image", module = "skimage" }`): what
  `observe.py` may import is the modules `postprocess` provides and those its
  own project's packages name — never another project's. The projects lie
  above the envs domain, so femkit's start hands it what reads them
  ([`api.md`](api.md) § 6). No other environment takes any — an engine's
  definition that states `projects` is refused, and a solver's, a geometry
  script's and `definitions.py`'s stay as femkit ships them.
- A tool environment has no `toolchain`, `sources`, `builds`, `agreements`,
  `cuda`, thread or fixed variables. It is `default` when every project needs
  it — `gmsh`, which every geometry and every Gmsh mesh runs in, and
  `model_prep` and `postprocess`, where the person's Python runs — and
  otherwise installed when a person asks (`env install web`).
- It installs as any environment does — the declared channels, the Python
  minor `control.txt` names (§ 3) when it provides `python`, a solved and saved lock, the audit of
  `provides`, its version command — by the manager, as every environment is
  ([`envs.md`](envs.md) § 4.4): femkit's own programs run in it as in an
  engine's — Gmsh's meshing in `gmsh` — so it shares their Python. Measured
  2026-11-25: `gmsh` declared with Python unpinned was solved to Python 3.15.2,
  beside 3.12.16 everywhere else. With no checks it is `ready` once
  its manifest is written; its checks, when it declares them, are `command`
  checks read by the generic readers (§ 5), since there is no engine adapter to
  read them: `gmsh`'s builds the Laplace square from its template's script,
  meshes it with Gmsh's meshing program, and counts the groups the mesh holds —
  each stage program called, handed its documents and given the
  modules it runs with exactly as Elmer's plan's geometry and mesh stages are,
  each stage in a folder of its own, a basic test holding the check to
  femkit's own folder writing for those stages.

### 4.8 An engine's plan

An engine's environment definition declares its **plan**: how the
calculation's conceptual steps — the geometry, the mesh, the solve, the
observables ([`workflow.md`](workflow.md) § 1) — become that engine's
stages, the translation of the structure into what runs, its best practice
(the person, 2026-11-28; [ADR 0027](../decisions/0027-the-translation.md)).
`stages.toml` realises the geometry and the observables the same way for
every engine; the plan declares the mesh and the solve:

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

[plan.solve]                           # the solve: the kind that realises it, and any step merged into it
kind = "solve"
merges = []                            # e.g. ["mesh"]: its meshing inside the solve's own process
loop = "femkit"                        # how it runs its case's loop: "femkit" | "engine"
```

- **A route** is the blocks that realise the mesh, in order, each a stage
  kind with its filler, each run in the environment its filler provides;
  the geometry orders a route makes are those all its blocks make, each
  block's filler found among the declarations of its kind's filler type —
  a mesh block's among the meshers, a conversion's among the converters,
  never by its name alone. An empty route with the mesh in the solve's
  `merges` is a plan whose solve meshes in its own process — the mesh
  merged into the solve — and a route of two blocks a step split; an
  empty route makes no geometry order until its plan declares those its
  solve meshes at, with NGSolve's plan (plan § 4, T).
- **The recipe's map** gives each key of the mesh recipe its status and the
  setting it becomes, in words. There is one map for each route, because
  what one route honours, another may not. The script's own mesh takes
  none. A key's status is `exact`, `approximated` with the approximation
  in words and its basis, or `unsupported`. The match reads each key's
  entry as a line ([`models.md`](models.md) § 6.2), and the blocks'
  programs apply the recipe in their tools' terms
  ([`geometry.md`](geometry.md) § 6). It is
  the one statement of what a route honours: a mesher declares no keys it
  honours of its own.
- **The solve** is the kind `[plan.solve] kind` names — a kind `stages.toml`
  declares, filled by the engine — so the conceptual step left to the plan
  names its block as the mesh's route names its blocks; `merges` the steps
  it takes into its own process.
- **The loop** (the person, 2026-12-02: "i believe this question is
  probably engine-specific. we have have a rigid mechanism … but also could
  allow customzied script if the engine is actually a fully customized
  script by itself"; [ADR 0032](../decisions/0032-one-job-per-case.md)
  decision 3) says how the solve runs its case's loop: the sets femkit
  forms at prep ([`models.md`](models.md) § 5.1). Its value is one of a
  closed list:
  - `femkit` is the rigid way that every engine can take. The engine's
    input is written for each set, and the engine runs on each set in turn,
    inside the solve's one run. That run is a run of sets
    ([`jobs.md`](jobs.md) § 5.6).
  - `engine` means that the engine's own solve loops. It is handed every
    set in one input, and it writes each set's files in the folder femkit
    names for it. This is for an engine whose solve is a script of its
    own: NGSolve's, which femkit writes, or one the person writes, once
    such an engine exists ([`models.md`](models.md) § 9.1).

  `engine` is declared only where measured. Elmer's is `femkit`. Whether
  Elmer loops in one run of its own is not measured. This is not built yet
  (plan § 4, checklist item 14b).
- **One function reads a plan**, `definitions/meshers.py`'s `plan`, for the
  graph, a stage's identity, folder writing and the `plan` filler rule
  ([`workflow.md`](workflow.md) §§ 2–5); a stage of a kind a plan composes
  holds the plan's SHA-256 in its identity. No code compares an engine's
  name.
- Elmer's is above, built; NGSolve's — Netgen from the geometry's shapes,
  as a meshing block or merged into its solve, and `given` then `readgmsh`
  for a component's own mesh — is written with slice 2, once measured
  ([`geometry.md`](geometry.md) § 8): not built yet (plan § 4, T).

## 5. Checks

A check runs one bounded calculation inside the environment and states the
numbers it must produce. The runner is generic; only readers know an engine.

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
| `ctest` | one named test from a build's test tree, located through CTest's own JSON listing; its working directory must lie inside the build tree. The test launches its own ranks; `ranks` states what its log must report (§ 5.2). With `upstream_verdict = false` the test's own pass or fail is set aside and only `expect` and its agreement judge it — for a test whose stored reference does not hold for the pinned libraries, which the definition says |
| `pytest` | named upstream test nodes, given relative to the source tree, from the deepest folder holding them all, with plugin autoloading and the invocation's pytest options off and the declared `plugins` loaded first (`-p`; e.g. `mpi4py.MPI`, so MPI starts before the tests import an MPI build); judged from their JUnit report |

Every check runs inside its environment through the manager, in a fresh
`{work}` folder of its own under the validate's operation directory, with the
environment's `thread_variables` set to `threads`, its `fixed_variables` set,
the femkit checkout as `PYTHONPATH` (nothing inherited), and the user's own
site-packages off (`PYTHONNOUSERSITE=1`), so nothing outside the prefix can
stand in for what it built. That is how a check program in
`femkit/engines/<engine>/checks/` runs there, under the import rule for
`engines` ([`framework.md`](framework.md) § 1). `run` may use
`{prefix}`, `{work}`, `{ranks}` and `{threads}`.

A check fails when it exits non-zero (except a `ctest` that sets its upstream
verdict aside), outlives its `timeout`, or its reader refuses the output;
otherwise its quantities are judged (§ 5.2).

### 5.2 What a check proves

- The run is the one asked for: the runner compares the `ranks` and `threads`
  the reader reports with the check's own. A check on more than one rank or
  thread fails unless they are reported, and any reported must equal the
  check's — so its outcome proves what was asked ran
  ([`framework.md`](framework.md) § 4). `expect` never names them; loading
  refuses it.
- Every `expect` entry is compared with the reader's quantities; a quantity the
  reader did not produce fails the check.
- Checks sharing an `agree` group must give the declared quantity within `rtol`
  of one another, every pair of members (element-wise for a list; the
  difference is relative to the larger of the two values). A group is judged
  when every member passed.
- A disagreement fails the group's `device = true` members when it has any —
  the CPU path is the reference — and every member otherwise. When a member
  without `device = true` did not pass, the device members fail too: their
  reference is gone.
- `device = true` marks a check that uses a GPU: it runs only when the person
  asks for the GPU (`validate --gpu`). Its expectations must prove the device
  did the work — data in device memory, solves the GPU library counted — so a
  silent fallback to the CPU fails it, with the reason
  ([`framework.md`](framework.md) § 4). How device and non-device outcomes decide an environment's state is
  [`envs.md`](envs.md) § 5.

### 5.3 Readers

A reader turns one finished check's output into quantities, or refuses it
with the reason. It opens no file: the runner reads for it, through the core
([`framework.md`](framework.md) § 1 rule 1), the files the check wrote in this
run that it asks for by name or pattern — in the folder the check writes into,
its `{work}` folder or a `ctest`'s working directory — and gives it the check's
ranks, threads and named tests, and the pinned `version` with what it is a
version of: the engine, or a tool environment's own name. Output older than
the start is not this run's: the start is the time of a marker the runner
writes into that folder, so both times come from the file system holding the
outputs. A reader refuses output that reports another version than the pinned
one.

| reader | owned by | reads |
|---|---|---|
| `summary` | the runner | `{work}/summary.json`, written by a check program for femkit: `quantities` as finite numbers or lists of them, plus the runtime `versions` it observed, whose entry for the engine — for a tool environment, its own name — must be there and be the pinned version (`femkit/engines/summary.py`) |
| `junit` | the runner | the `pytest` kind's JUnit report: exactly the named tests, once each, none failed, errored or skipped |
| an engine's | its package, as `READERS` | output femkit does not write, such as a solver's own test log; an environment may name only its engine's readers and the runner's |

## 6. Manager and scheduler kinds — how femkit talks to outside tools

A **kind** file declares everything femkit says to one family of external
tool: its command lines as argument templates, and how to read its answers.
Code keeps only the readers of answers too irregular for a pattern, registered
by ID and named in the kind.

| directory | one file per | declares |
|---|---|---|
| `managers/` | conda; mamba, 1.x and 2.x (every form measured on 1.5.9 and 2.9.0 by prefix; by name, the `environments` and `envs_dirs` queries, its shell hook and channels by their full addresses, not measured yet, plan § 4, J); micromamba once measured (plan § 4, M1) | each command on one environment by its name, `{name}` — the manager decides where it lies ([`envs.md`](envs.md) § 1): create from constraints (the control environment's: `--file control.txt`) / from a lock; run in an environment (and, not built yet, the text its `run` prints when it cannot start a command, [`envs.md`](envs.md) § 4.4); export the lock; create from a lock and remove, each naming the declared channels as a create does where the kind needs them (`channels_named`: conda does, mamba refuses them on a removal) ([`envs.md`](envs.md) § 4.4); `channel`, how one declared channel is named — by its full address, `https://conda.anaconda.org/{channel}`, which no channel alias or custom channel of the person's re-routes; report version, root and platform; `environments`: every environment the manager lists, by prefix, as JSON; `names`, where the manager says its own name for each (conda's `envs_details`), and `envs_dirs`, the folders where it keeps environments by their names — together where femkit takes an environment's prefix, the one the manager names so, and where it finds a folder in the way it does not list ([`envs.md`](envs.md) §§ 1, 3); `install`: the constraints that follow installed into an environment as it stands, naming the declared channels — what delivers a package a project adds into `postprocess` ([`envs.md`](envs.md) § 4.1; not measured yet on either kind); `settings`: the manager's own answer of which of the person's settings it read where (conda's `config --show-sources --json`), each of those that would change what goes into an environment set aside by the flags its solving commands carry (`neutralised`, saying how) or refused before any create (`refused`, with the value refused and what to change) ([`envs.md`](envs.md) § 4.4; none declared for mamba, not measured); `activate`: the kind's two ways a shell enters an environment by its name, between which this machine's `activation.command` chooses ([`config.md`](config.md) § 3.1) — the shell function, with the manager's own command that prints its hook for bash (`{exe} shell.bash hook` for conda), evaluated first, never a file derived from the binary's path, which on a cluster may be a module's wrapper; and the activate script (`source activate {name}`) and the `script` it finds on `PATH` ([`envs.md`](envs.md) § 6.2); `activate.hooks`, where in an environment's prefix the manager runs a
hook on entering it — `etc/conda/activate.d/` for conda, as the earlier tool's
hook is written there, whose `*.sh` scripts conda's activation, and so its
`run`, sources (conda 26.7.1's `activate.py` and its wrapper of `run`, read,
not run); for mamba, not measured, so none is declared and a step leaving a
hook is refused under it — the hook naming the prefix by the variable
`active` names, `$CONDA_PREFIX`: where femkit's code writes an opt-in step's
hook (§ 4.1); and `active`, the variable either form sets to the prefix it entered, which a run script reads to verify it entered the environment it was prepared for ([`jobs.md`](jobs.md) § 4) — `CONDA_PREFIX` for both kinds, the variable conda's activation sets; that mamba's forms set it is not measured. A kind sets none of the manager's own variables: the manager runs as the person set it up ([`envs.md`](envs.md) § 4.4) |
| `schedulers/` | local, slurm | the parts of the `SchedulerKind` model (`docs/reference/`) — its `passes` among them, the variables a job of the kind sees that a clean start passes, and its `functions`, the shell functions it needs passed ([`envs.md`](envs.md) § 4.4); [`jobs.md`](jobs.md) § 7 says what each is for |

The install script reads a manager kind's `create`, `channel`, `remove`,
`channels_named`, `environments`, `names` and `envs_dirs`, its
`[settings]`'s `argv` and each of its `[settings.refused]`, and a scheduler
kind's `passes` and `functions`, without a TOML parser: each is marked
`line` in its model ([`core.md`](core.md) § 2), so a kind that writes one
across lines, or a refused setting with `change` before `when`, does not
load ([`envs.md`](envs.md) § 7).

The manager in use and the scheduler a machine has are facts of that machine
([`jobs.md`](jobs.md) § 9); the language each one speaks is
here, once, for every machine of that kind. A manager kind assumes the conda
family's shape — an environment named by `-n`, constraints on one command line,
a lock printed to standard output; a manager of another shape (pixi, say)
would change this model, not just add a file.
