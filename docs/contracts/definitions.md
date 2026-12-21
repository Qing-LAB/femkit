# Definitions — what femkit ships

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the definition files shipped with femkit, and their schemas.
It also decides the boundary between declared data and engine code.

## The short version

| rule | § |
|---|---|
| A **shipped definition** says what femkit supports: environments, the tools it drives, and the checks that prove an install. It is reviewed source, never per-user or per-machine | 1 |
| A **tool** is declared once: what it reads, what it writes, its program and its check. Where it runs is the run layer's one table, and no other definition names an environment | 1 |
| Generic code reads declared fields and registered IDs. It never tests an engine, manager or scheduler **name** ([`conventions.md`](../process/conventions.md) § 2) | 1 |
| Every field's type, default and description is defined **once**, on a schema model. Its format page is generated from it | 2 |
| Every command loads the shipped definitions **once**, type by type in the catalogue's order, then checks between files once. Unknown keys, wrong types and dangling references fail **at load**, before any plan or process | 2.2 |
| The control environment is two plain lists, **`channels.txt`** and **`control.txt`**. The install script, the package manager and Python all read them | 3 |
| An engine's **route**, how the phases become its stages, lies in its `engine.toml` | 4 |
| How to talk to a scheduler is a **kind** file. Adding a scheduler is data plus, at most, a reader | 6 |

What an environment's definition holds, its toolchain, its checks and the
manager kinds are [`envs.md`](envs.md) § 3 and § 6.

What is configured per user or per machine is not here: it is
[`config.md`](config.md). What a run writes is [`jobs.md`](jobs.md).

## 1. What a shipped definition is

femkit ships its definitions under `femkit/data/`, beside its templates
([`projects.md`](projects.md) § 7). The one list of them is the catalogue's
(§ 2.1). It names each type, where its files lie, its model and its loader,
in the order the types load. § 2.1 also names each file read beside the
catalogue, and why. `femkit schema check` lists every type and file it
loaded. `femkit schema docs` renders the list into the format pages, each
type beside its model.

Two kinds of definition are not built yet, as the person decided:
couplings, after M9 ([`models.md`](models.md) § 4.5;
ADRs [0011](../decisions/0011-project-structure.md)–[0014](../decisions/0014-materials.md)),
and femkit's standard output translators, with T
([`workflow.md`](workflow.md) § 2.4;
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)).
Each engine is one folder of data, `femkit/data/engines/<engine>/`, read by
one loader ([`translation.md`](translation.md) § 3).

A definition changes only when femkit changes. It is reviewed, versioned with
the code, and covered by the same tests. A person tunes their own machine
through configuration, never by editing these files.

Generic code acts on declared fields, and on IDs that engine adapters
register. Generic code is the planner, the builder, the check runner,
doctor, prep and the command line. Adding an engine adds files
alone, and changes no framework module.

Engine code lives in `femkit/programs/engines/<engine>/`, and holds only what data
cannot say. An engine's folder of data, `femkit/data/engines/<engine>/`,
declares the rest: its route (§ 4), its parser's paths, and its map, how
its input is written. Both are listed once, file by file, with
what each holds, in [`translation.md`](translation.md) § 11. The main
loop, the tables' layout, the status and the read of every engine whose
input is a program are femkit's one program package, shared
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 5; [`translation.md`](translation.md) § 12).

How each environment is installed is its own file
([`envs.md`](envs.md) § 3), whose fields are the `EnvironmentDefinition`
model's, on its format page
([`../formats/definitions.md`](../formats/definitions.md)).

**A tool is declared once, and names no environment.** A tool is what does
a stage's work: a mesher, a converter, an engine, or a script of the
person's that femkit's program runs, `definitions.py` at prep among them.
Its declaration says four things: what it reads, what it writes, its
program and its check. Where it runs is the run layer's one table
([`jobs.md`](jobs.md) § 1.3;
[ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)).
Moving a tool is one name in that table. No other shipped file names an
environment: no stage kind, tool, engine's folder or file type, and no
entry of `programs.toml`. An operation's program runs where that table says
its tool runs, and an environment's own checks and builds run in that
environment, by what they are.

A formulation states femkit's convention, the one its translation starts
from. That is each condition and source kind's `defines`: the quantity it
fixes, the normal it is taken along, and the sign its value takes, written
out ([ADR 0027](../decisions/0027-the-translation.md) decision 24).

## 2. Schemas

### 2.1 One definition per field, one list of types

The catalogue's record (`definitions/catalogue.py`, `Catalogue`) holds one
field for each type of shipped definition. Each field declares where its
files are, its model and its loader. The fields stand in the order the types
load: each type after every type it reads (§ 2.2). The catalogue,
`schema check` and `schema docs` all read that list, and no
other module keeps one. A definition's name is its file stem:
`environments/ngsolve.toml` defines the family `ngsolve`: its plain
environment `ngsolve`, and the GPU environment its `[cuda]` part names
([`envs.md`](envs.md) § 3.5). The stem is not repeated inside the file.

Each definition type has one schema model. An engine's folder holds two
types: its `engine.toml`, the type `engines`, and its map of each
formulation, the type `maps`, which the engines' loader is handed as they
loaded ([`translation.md`](translation.md) § 3). The model owns every field's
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

**The files beside the catalogue.** These shipped files are no type of the
catalogue. Each has one reader of its own, and `schema check` loads each by
that reader (§ 2.3):

| file | its reader | why it lies beside the catalogue |
|---|---|---|
| `project/layout.toml` | `projects/layout.py` | its model and reader are the projects domain's, above the catalogue ([`projects.md`](projects.md) § 4) |
| `jobs/files.toml` | `jobs/layout.py` | its model and reader are the jobs domain's, above the catalogue ([`jobs.md`](jobs.md) § 1.1) |
| `web/page.toml` | `page.py` | it binds the operations the registry holds, above the catalogue ([`web.md`](web.md) § 8.1) |
| `web/theme.toml`, `web/colorblind.toml` | the theme model, `definitions/theme.py`, and its writer of the tokens as custom properties | they are the one shipped file a person's file overlays ([ADR 0029](../decisions/0029-the-persons-theme.md)). One model reads femkit's theme, the preset, and the person's `<config>/theme.toml`, which is user configuration that `config theme` reads ([`config.md`](config.md) § 3.3; [`web.md`](web.md) § 10.1) |
| `templates/config.toml` | `config/settings.py` | it is the settings file's template, whose model, `UserConfig`, is the `config` domain's ([`config.md`](config.md) § 3) |
| `materials/<name>/` | the door's seed of the global library (`projects/door.py`), and the materials domain's check of them | they are materials written as a project's parts, read by the part schemas ([`materials.md`](materials.md) § 4) |
| `launcher.sh` | `envs/control.py`'s `launcher_text` | it is no definition: it is the `femkit` command's shell text, which `env bootstrap` fills ([`envs.md`](envs.md) § 8.3) |

`commandline.toml` and `home.toml` are types of the catalogue, but their
first readers run where no context is handed. § 2.2 says how each is read.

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
reason. A command that meets a failure names every problem of every file
together.

A file fails on its own when:

- a key is unknown, a value has the wrong type, or a required key is
  missing;
- an ID repeats within its file, or a placeholder is not one its field
  accepts ([`envs.md`](envs.md) § 3.4);
- in `stages.toml`, or a tool's declaration:
  - a tool's declaration lacks what it reads, what it writes, its program
    or its check;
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
  - two entries state one `role`, or a role of the closed list, the
    opener, the reader of "finished", the run of sets and the monitor, is
    stated by none ([`jobs.md`](jobs.md) § 1.1;
    [`workflow.md`](workflow.md) § 2.1);
- in an environment's definition:
  - a build's source, or a check's build or source, is none the definition
    declares where it runs;
  - an agreement group has one member;
  - it names an engine, a route, a parser or a row (§ 1;
    [`translation.md`](translation.md) § 11);
  - it writes again a package of a list it `includes`: a pin is written
    once ([`envs.md`](envs.md) § 3.2);
- in the run layer's table, `jobs/tools.toml`: it gives the geometry
  `engine`, which means nothing for a tool every engine shares
  ([`jobs.md`](jobs.md) § 1.3);
- in an engine's folder, what its one loader checks
  ([`translation.md`](translation.md) § 8), and that its route names no
  kind twice in one route, and holds no route without a stage (§ 4);
- in `process.toml`, the clean start removes a variable that no pattern of
  its own pass list takes. Such an entry removes nothing
  ([`envs.md`](envs.md) § 5);
- `where.toml` leaves out a place where a process runs, or names another.

Between files, or between a file and what femkit's code registers, loading
fails when a reference names nothing or two disagree:

- a check's reader, or an engine, names no ID an engine adapter
  registered;
- a stage, mesher or converter program, or a module one runs with, is not
  held by `programs.toml` by its path, or not by `femkit/programs/`;
- the run layer's table names a tool no declaration holds, or gives a tool
  a place that is no family's name and not `engine`, a family being the
  environments one definition makes ([`envs.md`](envs.md) § 3.5); or it
  gives an engine no family, so its map is one no environment uses
  ([`translation.md`](translation.md) § 8);
- `stages.toml`'s `status`, or any artifact type a file names, is one
  `artifacts.toml` does not declare;
- an engine's parser or solve entry, `[parser] path` or `solve`, is no
  path entry of `programs.toml`; or a formulation its `engine.toml` lists
  has a module that is not among those its solve entry's chain reaches
  ([`translation.md`](translation.md) §§ 11, 12.3);
- an engine's route (§ 4) does one of these
  ([`workflow.md`](workflow.md) § 2; [`geometry.md`](geometry.md) § 6):
  - it names a phase that `stages.toml` leaves to no route;
  - it names a kind that no `stages.toml` declares, or one that the phase
    it realises cannot hold;
  - it names a tool that no declaration holds, or one that is no tool of
    its kind;
  - it has a stage whose inputs neither the geometry nor a stage before it
    gives, by type;
- two chains of femkit's output translators reach one standard form from
  one artifact type. The person's own translators are parts of a project,
  and `project check` holds them to the same rule with femkit's
  ([`workflow.md`](workflow.md) § 2.4). Translators come with plan § 4, T.

Loading reads only definition files, and the science documents that a
formulation names (`models.md` § 4.3). It probes nothing, starts no process
and writes nothing. Importing a schema module loads nothing.

**The definitions an operation reads are its context's.** The folder of
definitions is one field of the operation's context, `Context.definitions`
([`api.md`](api.md) § 2.4). femkit fills it by one function,
`Context.from_process`, from its shipped folder, `femkit/data/` (the
checkout's, `paths.definitions()`). It does so for every surface: the command
line, the page's server, and a job's own femkit. No variable, setting or
option fills it otherwise. **Every reader of shipped data reads under
`ctx.definitions` alone**, and none forms `femkit/data/` on its own. The
readers are the catalogue's loaders, for every type of its list, the state
tables and the templates among them; each reader § 2.1 names beside the
catalogue; and `reference.py`, `schema check|docs`, which reads them all.

Two shipped files are read outside the context:

- `commandline.toml`, the command line's own words ([`api.md`](api.md)
  § 4). The core reads it where no context is handed, such as for a result's
  text or a plan's. It reads it from the checkout once, when first asked
  (`commandline.declared()`). The catalogue loads the context's copy by the
  same model, for `schema check`, the format pages and the install script's
  data ([`envs.md`](envs.md) § 8).
- `home.toml`, femkit's home rule ([`config.md`](config.md) § 2), since its
  readers run before or beside femkit's Python.
  - `core/dirs.py` reads it once a process, when first asked, through its
    model in the core, `HomeRule`. The catalogue loads the context's copy by
    the same model, for `schema check` and the format pages.
  - `scripts/install-env.sh` reads it from its data (below).
  - `tools/manual.py` reads the data file, importing nothing of femkit's, to
    unset the home's variable in a session.

  Each reads the checkout's file, or, for the script, what Python wrote from
  it; none keeps a copy of its own.

The install script reads `channels.txt` and `control.txt` as they are, and
nothing else of femkit's but its data, `scripts/install-env-data.sh`, which
`femkit schema docs` writes from the definitions. What the data holds is
listed once, in [`envs.md`](envs.md) § 8.

`tools/manual.py` imports nothing of femkit's. It writes a session's
`femkit` command by femkit's one writer of it, `envs/control.py`'s
`launcher_text`, run on the control environment's Python in a process of
its own. It reads each manager kind's `activate.executable`, and the
variable the launcher hands femkit, to unset them in a session, so a
session names no manager.

`schema.provide`'s givers, and the registry's choices, are the names a field
may take from declared data. They take the context they are asked under. So
a help or a refusal built under a test's context names its definitions'
names. A test builds its context by the same function, with a folder of its
own: a copy that it edited. femkit's one code reads that folder as it reads
the shipped one ([`testing.md`](testing.md) § 2.1;
[ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md)).

### 2.3 Generated files — `schema docs`

`femkit schema docs` renders **the format pages**, `docs/formats/`, from
the schema models and the declarations. It is in `femkit/reference.py`,
beside the registry, because it reads every domain's models. It renders
each declared structure from its declaration under the context's
definitions, by one renderer: the catalogue's types in their order, the
home, the files of a stage folder, a job's folder and a run, the project's
layout, and each state table ([`core.md`](core.md) § 7). No contract draws
one again.

- Each page's first line, above its title, says that `femkit schema docs`
  generated it, and that it is never edited by hand.
- A page holds each model's docstring, without the citations a developer
  reads it by. It holds each field's meaning: its help, and what its other
  annotations say, never its `doc`.
- The person reads these pages from the manual, and none cites a contract
  ([`core.md`](core.md) § 2). Contracts, guides and help text link to them
  instead of restating fields.

It writes two more things from the same definitions, by the same mechanism
([`framework.md`](framework.md) § 5): the page's generated inputs
([`web.md`](web.md) § 3), and the install script's data,
`scripts/install-env-data.sh`, from the definitions the script needs
([`envs.md`](envs.md) § 8). Each file is written only where it differs
from what the definitions give now, so a second run writes nothing. It
owns two folders whole, `docs/formats/` and `frontend/src/generated/`: a
file there that it no longer writes is removed, as a step of its plan. So
a page femkit renamed or dropped does not stay behind on a machine. It
holds the subject `schema-docs` alone while it writes
([`core.md`](core.md) § 5).

**What git keeps of them.** Only the install script's data. The script
reads it before any femkit environment exists, so a first install needs no
Python. The basic tier does not start while it differs from what the
definitions give now ([`testing.md`](testing.md) § 2.1). The format
pages and the page's generated inputs are never kept in git
([`framework.md`](framework.md) § 5). Their first writer on a machine is
`env bootstrap`, whose last part before `doctor` runs `schema docs`' plan
within its own ([`envs.md`](envs.md) § 7.3). `web build` runs it again
before it builds, and the commands that serve or test the page run it
wherever a file still differs ([`web.md`](web.md) § 3). After an update,
`doctor` names them while any differs ([`envs.md`](envs.md) § 7.2). The person, 2026-12-14, of these pages: "they
should (1) be gone from git, and (2) renamed so that they do not mislead
me again".

`femkit schema check` loads every shipped definition, the catalogue's and
those beside it (§ 2.1), and a test runs it. Last, after every check between
files (§ 2.2), it checks what only the registry can:

- each state table's operations, by their names and their requests'
  fields;
- the layout, by its own rules ([`projects.md`](projects.md) § 4);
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
- the page's declaration ([`web.md`](web.md) § 8.1);
- the theme, and the colour-blind preset by the same theme model: that each
  key is a colour the theme holds;
- each mesher's rows against the mesh recipe's schema
  ([`geometry.md`](geometry.md) § 6;
  [`translation.md`](translation.md) § 6.5): they name no key the schema
  does not hold, and leave none without a row, so no setting of the recipe
  is dropped without its outcome;
- each engine's map's rows of a key a part's schema declares, the study's
  numerics, against that schema ([`translation.md`](translation.md) § 8):
  every key and choice it declares has a row, and no row names one it does
  not, so no choice of the study's is left without its outcome — but an
  element family that cannot build the space of the map's formulation's
  unknown, which has no row, its choices taken out by the families' one
  list ([`models.md`](models.md) § 6.4; `keys.toml`'s `space`).

It checks the stage kinds against the layout because the layout's model and
reader are the projects domain's, above the catalogue. It checks the
`resources` and `closing` because the study's schema and the registry lie
above the catalogue too,
and the meshers' rows because the recipe's schema is the geometry
domain's, and the maps' numerics rows because the study's schema is the
models domain's.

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

## 4. An engine's route

An environment's definition file, its toolchain, its CUDA part, a tool
environment and opt-in records are [`envs.md`](envs.md) § 3. An engine's
folder, and the one list of its files, are
[`translation.md`](translation.md) §§ 3, 11. This section is the one part
of an engine's `engine.toml` that is not about its input: its **route**.

An engine's route is its stages from the geometry to the solve: how the
phases of the flowchart become that engine's stages. The phases are the
geometry, the mesh, the solve and the observe
([`workflow.md`](workflow.md) § 2). The route is the translation of the
structure into stages, and its best practice (the person, 2026-11-28;
[ADR 0027](../decisions/0027-the-translation.md)). `stages.toml` realises
the geometry and the observe the same way for every engine. The route
declares the mesh and the solve:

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

- **A route to the mesh** is the stages that realise the mesh, in order.
  Each is a stage kind with its tool, and a node of its own before the
  solve. Where each runs is the run layer's one table (§ 1). It is no part
  of the stage: it never changes its record or its folder
  ([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
  decision 1). A stage that runs where the solve runs is still its own: no
  route places one stage inside another
  ([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)
  decision 10).
  - The geometry orders a route makes are those that all its stages make.
  - The levels a route keeps in a frame are those that all its stages keep
    there, each tool's `keeps` for that frame's dimension
    ([`translation.md`](translation.md) § 5).
  - Each stage's tool is found among the declarations of its kind's tools:
    a mesh stage's among the meshers, and a conversion's among the
    converters. It is never found by its name alone.
  - A route of two stages is a phase split in two, as Elmer's Gmsh meshing
    and ElmerGrid's conversion are.
  - A route has at least one stage. A route that is empty is refused when
    it loads, at its key.
  - An engine may leave out its route to a mesh the component's script
    writes. No stage then makes that mesh, so a study whose components
    write their own is refused at prep in that engine, `no-input` at the
    study's `mesh` ([`workflow.md`](workflow.md) § 2.2). An engine's
    route to it makes the orders its stages make: NGSolve's makes order 1
    alone, so such a study at order 2 is refused in NGSolve the same way
    (below).
- **What a route honours of the recipe** is its mesher's rows: each key of
  the mesh recipe with its outcome, and the setting it becomes, in words
  ([`translation.md`](translation.md) § 6.5). Every engine whose route uses
  that mesher shares them. The match reads each key's row as a line
  ([`models.md`](models.md) § 6.2). A key the study's recipe sets that the
  case's route does not take is said at prep as a note on its line, never a
  refusal ([`models.md`](models.md) § 7;
  [ADR 0034](../decisions/0034-the-translation-is-a-map.md) decisions 4,
  6). Netgen's rows take `sizes` and `growth`, each `approximated`
  ([`geometry.md`](geometry.md) § 6). Not built yet (plan § 4, T, slice 2,
  step 6): today NGSolve's route from the geometry takes no `sizes` and no
  `growth`, so a study that sets them meshes there without them, and prep
  says so.
  The stages' programs apply the recipe in their tools' terms
  ([`geometry.md`](geometry.md) § 6).
- **The solve** is the kind that `[route.solve] kind` names: a kind that
  `stages.toml` declares, its tool the engine. So the phase left to the
  route names its stage, as the mesh's route names its stages.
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
    ([`jobs.md`](jobs.md)).
  - `engine` means that the engine's own solve loops. Its writer input holds
    every set in one input, and it writes each set's files in the folder
    femkit names for it. This is for an engine whose input is a program,
    whose main loop is femkit's ([`translation.md`](translation.md) § 12.2;
    [ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md);
    [ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
    decision 5).

  `engine` is declared only where measured. Elmer's is `femkit`: whether
  Elmer loops in one run of its own is not measured. NGSolve's is `femkit`
  today, and `engine` with plan § 4, T, slice 2, step 8, which is not built
  yet. Its own loop is measured: on 2026-12-17, NGSolve 6.2.2606, the
  layered slab on one Netgen mesh of 501 nodes, its bias and a layer's
  permittivity varied over 40 sets, each set's space, forms and direct
  solve built anew on the mesh read once:
  - each set's potential lies within 2e-15, relative, of the same set
    solved in a process of its own. Two processes of one set differ by as
    much, from the order of the threads' sums;
  - the process's peak memory went from 99.3 MiB after the first set to
    100.0 MiB after the 40th;
  - each set after the first took 0.004 s, where a process for one set
    takes 1.8 s on the workstation measured, its environment entered.

  Until step 8 is built, a route declaring `engine` does not load.
- **The cut**, `[route.solve] cut`, is for an engine that reads a mesh cut
  into one part per process. It is the command that cuts the solve's mesh
  for the process count prep fixed, rendered by the one closed list of what
  a command may name, `{ranks}` and the mesh, `{mesh}`, among it
  ([`workflow.md`](workflow.md) § 2.1). It is no stage: the solve's run
  script runs it in the solve's own run, only where the solve runs on more
  than one process ([`jobs.md`](jobs.md) § 4, block 12). So the conversion
  is the same whatever the count, and no stage's record holds a count.
  Elmer's is ElmerGrid's cut ([`geometry.md`](geometry.md) § 8). NGSolve's
  route states none.
- **One function reads a route.** The graph, folder writing and prep's
  notes on the recipe read a route through it ([`workflow.md`](workflow.md)
  §§ 2–5). A stage's record holds no route: the stages a route composes are
  each one's kind, its tool and the stages it takes from, so a change to
  one route makes no stage of another anew
  ([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).
  No code compares an engine's name.
- Elmer's route is above. NGSolve's route from the geometry is one stage,
  Netgen's meshing, `netgen`. Its route from a component's own mesh is the
  pass-through, `given`, then Netgen's reader of Gmsh's mesh, `readgmsh`
  ([`geometry.md`](geometry.md) § 8). `readgmsh` makes order 1 alone, so a
  study whose component writes its own mesh at order 2 is refused at prep
  in NGSolve, `no-input`, the refusal naming that order.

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
(`docs/formats/`). Among them are its `passes`, the variables a job of the
kind sees that a clean start passes, and its `functions`, the shell
functions it needs passed ([`envs.md`](envs.md) § 5.1).
[`jobs.md`](jobs.md) § 7 says what each part is for.

The scheduler a machine has is a fact of that machine
([`jobs.md`](jobs.md) § 9). The language each one speaks is here, once, for
every machine of that kind.
