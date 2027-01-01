# The framework — layers and where each rule lives

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the package layout, the direction in which packages depend on
each other, and which contract governs each concern

## The short version

| rule | § |
|---|---|
| **The map.** Each directory has one row, saying what it owns, its layer and the sections to read first. | 1 |
| **Packages depend downward only**: surfaces → registry → domains → programs and readers → core. Inside each layer, every module has one place in one order, and imports only what lies below it. An import inside a function goes downward alone, with its reason beside it. | 1, 1.1 |
| Importing a module probes nothing, reads no user file, starts no process and writes nothing. | 1 |
| **One way up.** A lower module uses a higher one's answer only through a slot it declares itself, filled by its caller or, at femkit's start, by the registry. | 1.1 |
| **The lowest owner, a plain name.** A piece lives at the lowest layer that owns its concern, and is named for what it does, never after one of its users. A module is imported by its own name, and never renamed. | 1.1 |
| The **core** is the one implementation of files, processes, locks, logs, schemas and state machines ([`core.md`](core.md)). | 2 |
| Every operation is declared once and served by **generic surfaces** ([`api.md`](api.md)). | 2 |
| **State is observed, never stored.** Each machine is one closed table. | 3 |
| A **request** is the person's, the **machine's record** is what it measured, and a **result** is what happened. Execution runs the request. What the record measured is shown, and never vetoes it. A statement that is missing, that contradicts, or that names what the record does not list is refused. The result says what the machine did. | 4 |
| **One way per concern.** Each concern's one mechanism is listed. The mechanism is found before any helper is written, and a new mechanism adds its row. | 5 |
| A fact has a **second home** only as one of three kinds of copy: a snapshot frozen by rule, a generated file, or what an engine needs to run on its own. Each is named with its reason and its check. | 5 |
| A map of **every fingerprint**: which command makes it, where it is kept, which command checks it, and what a difference does. | 5.1 |
| **What adding a piece takes** is listed: its declarations and the one ways, and what is never written by hand for it. | 6 |
| **The chain** from the person's files and settings to the run folders, told once, in two layers: what a case is, and how it runs. Each setting's way to where it is read, and each step with its layer and its owner. | 7 |

## 1. Packages and layers

**The map.** Each directory git keeps under `femkit/`, `frontend/src/`,
`scripts/`, `tools/` and `tests/`, tracked or new, has one row in the table
below. The row says what the directory owns, its layer, and the contract
sections to read before working in it.

- A row marked "and below" stands also for every directory under it, such
  as a template's parts.
- A file whose owner differs from its directory's has a row of its own.
- A brief for work in a directory starts from its row
  ([`../process/conventions.md`](../process/conventions.md) § 1).
- A folder git never keeps has no row. The built page,
  `femkit/web/static/`, and the page's generated inputs,
  `frontend/src/generated/`, are written where they are used, by the
  commands that own them (§ 5; [`web.md`](web.md) § 3).

A basic test holds every such directory to a row, and every section a row
cites to one that exists ([`testing.md`](testing.md) § 3).

| directory or file | what it owns | layer | read first |
|---|---|---|---|
| `femkit/` | the package, and its entry, `python -m femkit`, which the `femkit` command runs | surfaces | [`api.md`](api.md) § 4 |
| `femkit/registry.py` | the one list of the operation modules, the part-schema modules and those that bind a state machine; the one place that hands the design layer the run layer's answers; what the server loads before it starts | registry | [`api.md`](api.md) § 6 |
| `femkit/reference.py` | `schema check` and `schema docs`, which span every domain | registry | [`definitions.md`](definitions.md) § 2.3 |
| `femkit/page.py` | the page declaration, checked against the operations, and its words bound to the theme's tokens; it reads femkit's theme and the person's alike | registry | [`web.md`](web.md) §§ 8.1, 10.1 |
| `femkit/core/` | what every package builds on: schemas, directories, persistence, locks, event logs, state machines, processes, errors, issues, next steps and their help, units, the message renderer, the command line's spelling, what a read rests on, a Python file read without running it | core | [`core.md`](core.md) § 1 |
| `femkit/core/operations.py` | the operation types: an operation's declaration, its request, its answer and its context | core | [`api.md`](api.md) § 2 |
| `femkit/data/` | the shipped definitions, each type's files listed once by the catalogue | data | [`definitions.md`](definitions.md) §§ 1, 2 |
| `femkit/data/converters/` | each converter, a tool of a route | data | [`mesh.md`](mesh.md) § 3; [`workflow.md`](workflow.md) § 2.3 |
| `femkit/data/engines/`, and below | each engine's folder: its `engine.toml` and its map of each formulation it solves | data | [`translation.md`](translation.md) §§ 3, 6, 11 |
| `femkit/data/environments/` | each family of environments' definition | data | [`envs.md`](envs.md) § 3 |
| `femkit/data/formulations/` | each formulation family, with femkit's convention | data | [`models.md`](models.md) § 4 |
| `femkit/data/importers/` | each importer of another library's format | data | [`materials.md`](materials.md) § 7 |
| `femkit/data/jobs/` | the run layer's tables: where each tool runs, and every file of a stage folder, a job folder and a run | data | [`jobs.md`](jobs.md) §§ 1.1, 1.3 |
| `femkit/data/managers/` | each kind of environment manager | data | [`envs.md`](envs.md) § 3 |
| `femkit/data/materials/`, and below | femkit's shipped materials, copied into a new projects root's library | data | [`materials.md`](materials.md) § 4 |
| `femkit/data/meshers/` | each mesher, the mesh stage's tool | data | [`mesh.md`](mesh.md) § 1; [`workflow.md`](workflow.md) § 2.3 |
| `femkit/data/project/` | a project's layout: its folders, who writes each and what each holds | data | [`projects.md`](projects.md) § 4 |
| `femkit/data/schedulers/` | each scheduler kind | data | [`jobs.md`](jobs.md) § 7 |
| `femkit/data/states/` | every state machine, one closed table each | data | § 3; [`core.md`](core.md) § 7 |
| `femkit/data/templates/`, and below | the demos' projects, and the settings file's template | data | [`projects.md`](projects.md) § 7; [`config.md`](config.md) § 3 |
| `femkit/data/web/` | the page's declaration, femkit's theme and the colour-blind preset | data | [`web.md`](web.md) §§ 8, 10 |
| `femkit/definitions/` | the models and the loader of the shipped definitions: the catalogue, a tool's one declaration, the theme's model | domains | [`definitions.md`](definitions.md) § 2 |
| `femkit/config/` | the person's configuration | domains | [`config.md`](config.md) § 3 |
| `femkit/envs/` | each environment from its install to its removal, and the one door into an environment | domains | [`envs.md`](envs.md) §§ 5, 10 |
| `femkit/projects/` | the projects root, a project's tree and the one door to it, which every path and every read goes through; the check frame; what femkit writes into a project; the states of a part | domains, the design layer | [`projects.md`](projects.md) §§ 4–8 |
| `femkit/materials/` | the property list, the material format, the libraries, the importers, and a property's data for a case | domains, the design layer | [`materials.md`](materials.md) § 1 |
| `femkit/geometry/` | the geometry script's contract, mesh recipes, and what a built geometry holds | domains, the design layer | [`geometry.md`](geometry.md) §§ 3, 5; [`mesh.md`](mesh.md) § 1 |
| `femkit/models/` | calculations described once: the model, studies, observables parts, output translators, cases, the match against an engine's map, customizations and preparation | domains, the design layer | [`models.md`](models.md) §§ 1, 12 |
| `femkit/workflow/` | the stage kinds and a study's stages composed from the chosen engine's route; a study's graph; a stage's record; a change's impact that reads no run; `case list` | domains, the design layer | [`workflow.md`](workflow.md) §§ 1, 11; § 7.1 |
| `femkit/jobs/` | the run layer: where each tool runs, machine records and the probe, stage and job folders and their writing, run scripts, runs, a stage's and a job's states; and the commands that read both layers, `study prep`, `study flow`, `case show` and `project save` | domains, the run layer | [`jobs.md`](jobs.md) § 1; § 7.1 |
| `femkit/jobs/setup.py` | `doctor` and `env bootstrap`, which read and write the machine's record | domains, the run layer | [`envs.md`](envs.md) §§ 7.2, 7.3 |
| `femkit/results/` | a case's observables read back, proofs, comparisons and analyses | domains | [`models.md`](models.md) §§ 6.3, 10 |
| `femkit/server/` | `serve`: the web server's verbs, state machine, supervisor, pidfile and log; `web build` and `web test` | domains | [`web.md`](web.md) §§ 3, 4 |
| `femkit/programs/` | what runs inside an environment, and what it shares (§ 1.1): the documents that cross into a run and back, the monitor's names of a job's start, wall and end among them; the one store and the comparison of two of its files; what a check program prints and reports, read back; an engine's mesh report, and a group's regions in a mesh Netgen made; the install's audit and toolchain programs | programs and readers | § 1.1; [`models.md`](models.md) §§ 3, 11.1; [`translation.md`](translation.md) § 13.7; [`envs.md`](envs.md) § 6 |
| `femkit/programs/stages/` | the programs a stage's job runs: the opener, the one reader of whether a run finished, the monitor, the run of sets, the checks, the meshers and the carrying of a geometry's groups | programs and readers | [`jobs.md`](jobs.md) § 4; [`workflow.md`](workflow.md) § 2; [`mesh.md`](mesh.md) § 2; [`geometry.md`](geometry.md) § 5 |
| `femkit/programs/runners/` | the programs that run the person's Python, the definitions', the geometry's, the observe stage's and the translate stage's, and the one way they run it, `binding.py`, which hands a script its values | programs and readers | [`models.md`](models.md) § 3; [`jobs.md`](jobs.md) § 1.3 |
| `femkit/programs/runners/project/` | `project.definitions`, the one module every script of the person's imports, and its package: what it reads under `defs` | programs and readers | [`translation.md`](translation.md) § 9 |
| `femkit/programs/engines/` | what every engine's adapter shares: the form of an engine's input, the parser's API, and the messages an engine whose input is a program writes | programs and readers | [`translation.md`](translation.md) §§ 1, 13 |
| `femkit/programs/engines/fixtures/` | the one case every parser's write fixture states, before any engine, its mesh named by each engine's route, read by the one generic test of a parser | programs and readers | [`translation.md`](translation.md) § 13.6; [`testing.md`](testing.md) § 2 |
| `femkit/programs/engines/program/` | femkit's one program package, shared by every engine whose input is a program: the tables' layout, the main loop and the one call a formulation's module answers, and on them the reading pass, the status and the read each such engine's parser names as its own | programs and readers | [`translation.md`](translation.md) §§ 12, 13 |
| `femkit/programs/engines/elmer/` | Elmer's parser, its readers and its conversion | programs and readers | [`translation.md`](translation.md) §§ 6, 7, 13, 14.2; [`mesh.md`](mesh.md) § 3 |
| `femkit/programs/engines/elmer/checks/` | Elmer's check programs | programs and readers | [`envs.md`](envs.md) § 6 |
| `femkit/programs/engines/elmer/fixtures/`, and below | what Elmer's runs wrote, read by the tests of its parser | programs and readers | [`testing.md`](testing.md) § 2 |
| `femkit/programs/engines/ngsolve/` | NGSolve's parser; femkit's library for NGSolve; its solve entry, which hands the library and its formulations' modules to femkit's main loop; and its conversion of a component's own mesh, `convert.py`, `readgmsh`'s program | programs and readers | [`translation.md`](translation.md) §§ 6, 7, 11, 12, 13, 14.3; [`mesh.md`](mesh.md) § 3 |
| `femkit/programs/engines/ngsolve/checks/` | NGSolve's check programs | programs and readers | [`envs.md`](envs.md) § 6 |
| `femkit/programs/engines/ngsolve/fixtures/` | what NGSolve's runs wrote, read by the tests of its parser | programs and readers | [`testing.md`](testing.md) § 2 |
| `femkit/programs/engines/ngsolve/formulations/` | NGSolve's module for each formulation, answering the one call of the main loop | programs and readers | [`translation.md`](translation.md) § 12.3 |
| `femkit/schedulers/` | the readers of each scheduler kind's answers | programs and readers | [`jobs.md`](jobs.md) § 7 |
| `femkit/cli/` | the generic command-line adapter | surfaces | [`api.md`](api.md) § 4 |
| `femkit/web/` | the generic flask adapter, run in the `web` environment | surfaces | [`web.md`](web.md) §§ 1, 4, 5 |
| `frontend/src/` | the page's entry | the page | [`web.md`](web.md) §§ 6, 9 |
| `frontend/src/kernel/` | the page's kernel: the client, the store, documents, choices, actions and their states, the theme's tokens | the page | [`web.md`](web.md) § 9.1 |
| `frontend/src/elements/` | the elements, one for each need | the page | [`web.md`](web.md) §§ 7, 9.2 |
| `frontend/src/views/` | the views | the page | [`web.md`](web.md) §§ 2.1, 9.3 |
| `frontend/src/shell/` | the shell around the views | the page | [`web.md`](web.md) § 9.4 |
| `frontend/src/styles/` | the page's own styles | the page | [`web.md`](web.md) § 10.1 |
| `scripts/` | the install script, and the data it reads, written by `schema docs` | the install | [`envs.md`](envs.md) § 8 |
| `tools/` | developer tools that import nothing from femkit: the test runner, its progress log, and the manual's runner | tools | [`testing.md`](testing.md) § 4; [`../README.md`](../README.md) § 3.1 |
| `tests/` | the kit every test takes what it shares from | tests | [`testing.md`](testing.md) §§ 2, 3 |
| `tests/basic/`, and below | the basic tier | tests | [`testing.md`](testing.md) § 1 |
| `tests/engine/` | the engine tier | tests | [`testing.md`](testing.md) § 1 |
| `tests/field/` | the field tier | tests | [`testing.md`](testing.md) § 1 |
| `tests/web/` | the web tier | tests | [`testing.md`](testing.md) § 1; [`web.md`](web.md) § 12 |

| layer | packages | may import |
|---|---|---|
| core | `core` | the standard library and declared third-party libraries |
| programs and readers | `programs`, `schedulers` | the standard library, the core's three modules that travel, the modules below their own in their package's order, and what the environment a program runs in provides (below) |
| domains | `definitions`, `config`, `envs`, `projects`, `materials`, `geometry`, `models`, `workflow`, `jobs`, `results`, `server` | core, the programs and readers, and any domain earlier in this list |
| registry | `page.py`, `reference.py`, `registry.py` | every domain |
| surfaces | `cli`, `web` | everything below, and never each other |

```mermaid
flowchart TB
    SU["surfaces"]
    RE["registry"]
    DO["domains"]
    PR["programs and readers"]
    CO["core"]
    SU -->|imports| RE
    RE -->|imports| DO
    DO -->|imports| PR
    PR -->|imports| CO
```

An arrow points the way imports go. Each layer's packages are the table's,
and the order inside each layer is § 1.1's.

**The domains' order follows the two layers** (§ 7.1): the design layer's
packages, then `jobs`, the run layer's, which imports them and is imported
by none of them.

**What the programs and readers import.** They import:

- the standard library;
- the three modules of the core that travel: `femkit.core.process`,
  `femkit.core.clock` and the message renderer, `femkit.core.sentence`
  ([`core.md`](core.md) § 12);
- the modules below their own in their package's order (§ 1.1);
- the libraries the environment a program runs in provides, such as the
  store's netCDF4, NumPy and xarray, or a check program's ngsolve and
  mpi4py. § 1.1, rule 1, says where such a library is imported inside a
  function.

They never import a library only femkit's control environment holds, such
as click, pydantic, tomlkit or pyyaml, because their programs run inside an
environment that holds none of those.

Some of their modules also serve femkit's own process. They keep the same
imports, so one file serves both:

- a parser's `write`, at prep, and its reading pass, for the run door
  ([`jobs.md`](jobs.md) § 5.6);
- the form, `engines/form.py`, and the parser's API, `engines/parsing.py`;
- the one store, `store.py` ([`models.md`](models.md) § 3), and the
  comparison, `compare.py` ([`models.md`](models.md) § 11.1);
- the readers of what a program reports back: `documents.py`,
  `outputs.py`, `summary.py`, `junit.py`, `toolchain.py`, `audit.py` and
  `engines/reporting.py`.

A scheduler's readers, which run in the control process, also import
`femkit.core.units`, and `femkit.core.schema`'s `Measure`, the value it
measures. An engine never imports another engine. The domains import each
engine's adapter by the engine's name, as `femkit/data/engines/` declares
it: the definitions' catalogue imports
`femkit.programs.engines.<name>.readers`, and never searches folders. A
program a run carries is stricter (below).

**One way to do each thing.** Each rule below has one home. Design holds it
where it can: a module never given a project's folder cannot form a path in
it. Each milestone's independent review holds it too, by reading the source
against it. No test reads code ([`testing.md`](testing.md) § 3).

1. In the control process, only `core/persist.py` opens or writes a file.
   Code that runs inside an environment (`programs/`) holds to its own
   package's one writer, since it imports nothing of femkit's but
   `process`, `clock`, `sentence` and its own package. A module of
   `programs/` that femkit's process also calls is handed what `persist`
   read: the one store's reader is handed a file's bytes.
2. Only `projects` forms a path inside a project
   ([`projects.md`](projects.md) § 6). Inside the run folder that the door
   hands over, the jobs domain writes the stage and job folders, and each
   run script writes its runs ([`jobs.md`](jobs.md)).
3. Only `core/units.py` reads a quantity or converts a unit
   ([`core.md`](core.md) § 11). That includes every value of an engine's
   writer input: it is converted before the writer sees it, by the one
   rule of [`translation.md`](translation.md) § 6.4, so no engine converts
   one.
4. Only the property list names a material property: femkit's name for it,
   and each source's ([`materials.md`](materials.md) § 1). An engine's
   keyword for it is a row of that engine's map, beside its conditions, and
   nowhere else ([`translation.md`](translation.md) § 6).
5. Only a declared importer reads another library's format
   ([`materials.md`](materials.md) § 7).
6. Only an engine's map says what that engine's input holds. Its parser's
   `write` spells it as a form and decides nothing. Only femkit's one
   renderer turns a form into text ([`translation.md`](translation.md) §§ 1, 7).
7. Every rule, table and state machine that can be data is data
   (`femkit/data/`, [`definitions.md`](definitions.md) § 1). Code gathers
   facts and does the work. So every machine observed from facts is a
   table in `femkit/data/states/` (§ 3).

Two more rules stand beside these:

- **No solver library in the control process.** Engine code that needs one
  runs inside the engine's environment, as a subprocess. An engine's input
  writer needs none: it turns a case's writer input into the form of its
  input, which femkit renders as text. So it runs in femkit's own process
  at prep, and prep's plan holds the input
  ([`translation.md`](translation.md) § 13.1; [`models.md`](models.md) § 9.3).
- **Importing does nothing.** Importing a module probes nothing, reads no
  user file, starts no process and writes nothing. Work starts when a
  function is called.

**A program a run carries**, such as a stage program in `programs/stages/`,
the opener or an engine's conversion, runs where femkit's control
environment is not. A prepared folder runs on its own in its environment,
with nothing of femkit's own process
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 4). So such a program holds to these rules:

- **What travels with it.** The modules every such program has travel
  beside it, declared once in `programs.toml`: `programs/documents.py`,
  `core/process.py`, `core/clock.py` and `core/sentence.py`. Each uses the
  standard library alone, by design, so a program writes a moment, a value
  in a sentence and a number, and reads a number the store holds, as
  femkit does ([`core.md`](core.md) § 12). Every module its entry's chain
  reaches travels too.
- **The travelling zip.** Every program a run carries travels with those
  modules in one zip, which one builder makes from `programs.toml`. A run
  asks once, as it starts, whether the zip loads ([`jobs.md`](jobs.md)
  § 1.1).
- **One name for each module, in a run as in femkit's own process.** Each
  module travels at its path under `femkit/`, and is imported by its full
  name, `from femkit.programs import documents`, exactly as femkit's own
  process imports it. The zip runs its entry by its module's name
  ([`jobs.md`](jobs.md) § 1.1). So no module needs a second way to import.
  None of femkit's modules clashes with a module of the person's, since a
  zip module of the project's may be named neither `femkit` nor `project`
  ([`models.md`](models.md) § 2).
- **What it imports.** It imports the standard library, what its
  environment provides, and those modules. It imports nothing else of
  femkit's.
- **One way for each thing it does.** It starts a process only through
  `process.run`. It writes a document only through `documents.write`, and a
  run's messages only through `engines/reporting.py`, where its entry names
  it. It forms a value in a sentence only through the message renderer. It
  writes a file in another program's format, such as a mesh, only through
  the library whose format it is: to a name beside the file, then renamed
  whole into place.
- **A script of the person's in a run.** A module it needs beyond what its
  environment holds comes as a conda or pip package in that environment,
  or as a zip module in the project's `modules/` folder. Of femkit's own
  modules, it imports only those [`translation.md`](translation.md) § 9
  lets it, and its run's zip carries each one it imports.

### 1.1 The order inside each layer, and names

Four rules hold for every module femkit holds, the page's included:

1. **One place in one order.** Every module has one place: its layer, and
   its place in its layer's order below. It imports only the layers below
   its own and the modules before it in its own. It never imports a module
   above it, not even inside a function. It may name a higher module's type
   only to annotate a value handed to it from above, never to call it. No
   two modules import each other. An import inside a function goes
   downward alone, with its reason beside it, for one of three reasons:
   - start-up time;
   - keeping the web server's supervisor to the core's file and process
     building blocks ([`web.md`](web.md) § 4; [`core.md`](core.md) § 1);
   - a library a run's environment provides, in a module also imported
     outside that environment, or loaded when a run chooses: after the run
     sets a value the library reads as it loads, or once the run's messages
     are open, so a failure to load is recorded there (§ 1, the programs
     and readers).
2. **One way up.** A lower module that needs a higher one's answer uses
   it only through a slot it declares itself, and the caller fills the
   slot. The slot is the lower module's own field, parameter or type, such
   as a file's model naming how its bytes read (`READER`), or the module a
   script is given (`python.Given`). Where no caller hands it, femkit's
   start fills the slot, by the registry (§ 5, the row "what a lower layer
   is handed at femkit's start"). There is no other way up.
3. **The lowest owner, a plain name.** A piece lives at the lowest layer
   that owns its concern (§ 2) among those all its users reach. It is named
   for what it does. No folder and no module is named after one of its
   users: a piece the stage programs, the engines and the domains all use is
   no stage program's.
   - A module is imported by its own name, and one way in a file: as the
     module, or by the names it gives. It is never renamed. Where a name of
     the file's own would hide a module, the file renames its own name, or
     imports the module's names.
   - A script of the person's, a template's among them, imports as its
     author writes it (`import numpy as np`), femkit's modules among them.
     It imports `project.definitions` the one way
     [`translation.md`](translation.md) § 9 says,
     `import project.definitions as defs`. That module names each of its
     own names with two underscores, its imports among them, so none hides
     a name of the person's.
4. **One name in a run and at home.** What travels with a run is imported
   by the same full name in a run and in femkit's own process (§ 1, "A
   program a run carries"). So is a module of femkit's that a script of the
   person's imports, in a run, at prep and run by hand
   ([`translation.md`](translation.md) § 9).

The orders are these:

- **The core:** one line, [`core.md`](core.md) § 1's table, in its order.
- **The programs layer**, under `femkit/programs/`, in two levels. The
  second imports the first. It holds the programs and the engines side by
  side, neither importing the other. Inside each group, a module imports
  only those before it in the list.
  - **Level 1, what crosses into a run and back:**
    - `documents.py`, which holds:
      - the documents a stage's programs are handed and leave;
      - the names a job's start, wall and end are written under;
      - how long the run script waits for the monitor's close;
      - the two ways a loop runs;
      - what a check is handed beside the documents, its command's exit
        status;
      - a set's words, and the code of a run short of done, said in a
        run's verdict;
      - the words a run's progress is said in: where a solve is, and a
        loop's count;
    - `store.py`, the one store ([`models.md`](models.md) § 3);
    - `compare.py`, two of its files compared
      ([`models.md`](models.md) § 11.1);
    - `summary.py` and `junit.py`, a check's results;
    - `outputs.py`, what a check program prints and reports, read back by
      its engine's reader;
    - `mesh_report.py`, an engine's mesh report;
    - `netgen_regions.py`, a group's regions in a mesh Netgen made;
    - `cuda.py`, the GPU helper NGSolve's GPU check uses: the device used,
      and data proven in its memory.
  - **Level 2, the programs:**
    - `stages/`, the programs a stage's job runs;
    - `runners/`, the programs that run the person's Python, after
      `runners/project/`, the module the person's scripts import, and
      `runners/binding.py`;
    - `toolchain.py` and `audit.py`, the install's programs.
  - **Level 2, the engines,** under `engines/`:
    - first what every engine's adapter shares, `form.py`, `reporting.py`
      and `parsing.py`;
    - then `engines/program/`, the package every engine whose input is a
      program shares;
    - then each engine's own folder, `elmer/` and `ngsolve/`, neither
      importing the other.

  `schedulers/`, the readers of a scheduler's answers, lies beside the
  first level.
- **The domains:** § 1's table, in its order. Inside a domain, no two
  modules import each other.
- **The registry:** `page.py`, then `reference.py`, then `registry.py`.
- **The page:** its kernel, then its elements, its views and its shell
  ([`web.md`](web.md) § 9).

Each step review reads the imports against these orders
([`../process/conventions.md`](../process/conventions.md) § 3). No test
reads code ([`testing.md`](testing.md) § 3).

## 2. Where each concern is governed

| concern | contract |
|---|---|
| the core, each of its modules as [`core.md`](core.md) § 1 lists them: schemas and loading, directories, persistence, locks, event logs, the state-machine primitive, the process runner, refusals, issues, units, the message renderer, the time, a help and a next step, a report's elements, and what a read rests on | [`core.md`](core.md) |
| how an operation is declared, requests and results, plan and apply, the context, the command line's conventions, exit codes, and the registry | [`api.md`](api.md) |
| routes, access and serving, and the page: its vocabulary, declaration, layers, elements and styles | [`web.md`](web.md) |
| the shipped definitions, their schemas and loading, a tool's one declaration, and a scheduler kind's file and its loading | [`definitions.md`](definitions.md) |
| configuration | [`config.md`](config.md) |
| environments and their deployment: definitions, the toolchain, manager kinds, installs, checks, `env`, `doctor` and `env bootstrap`, the install script, and how every process enters an environment | [`envs.md`](envs.md) |
| the projects root, a project's tree, its parts, addresses, the one door, the check frame, what femkit writes into a project, and the states of a part | [`projects.md`](projects.md) |
| the property list, the variables and dispersion models, the material format, the global library and a project's own, how a material is found, how a component assigns materials, a property's data for a case, the importers, and that no material states an engine's keyword for a property | [`materials.md`](materials.md) |
| what a component is, the geometry script and its contract, the groups of a built geometry, groups that share a piece and their checks, importing a CAD file, and the geometry's file format | [`geometry.md`](geometry.md) |
| mesh recipes, the mesh's check, and how each engine's route realises the mesh | [`mesh.md`](mesh.md) |
| the design layer: the phases, the stage kinds and how the chosen engine's route composes them into a study's stages, the artifacts, the tools' place in a route, the read and the output translators, a study's graph, each stage's record, what holds a stage back, the commands `study prep`, `study flow`, `case list`, `case show` and `project save`, and a change's impact | [`workflow.md`](workflow.md) |
| an engine's route: its declaration, the route's one owner | [`definitions.md`](definitions.md) § 4 |
| validation: a study's validation card, each validation's declaration and tools, its stage beside the stage it looks at, which nothing takes from, and its notices, information alone (not built yet, plan § 4, H) | [`validation.md`](validation.md) |
| how prep turns the person's files into one engine's instructions, and how each engine's run and results are read back: the keys, each engine's map, the writer input, the engine's grammar and the form it returns, rendered and checked, each line's outcome, each engine's parser and its one API, the run-status record, the program package every engine whose input is a program shares, femkit's library for NGSolve, what each engine was measured to do, their folders, file names and naming rules, `defs` (what each script of the person's reads), and the names offered while the person edits | [`translation.md`](translation.md) |
| a project's definitions: their tables, `definitions.py` read without running it and its functions run, an axis's values among them, and each study's kept values. The row also covers a typed value, a definition's and an observable's, and the one store. How every script reads them, `defs`, is [`translation.md`](translation.md) § 9's | [`models.md`](models.md) § 3 |
| calculations: what a project adds to its tree, physics, how a quantity is written and shown, a value varying in space, formulations with their step kinds and benchmarks, several physics in one study, studies, observables parts, cases and their IDs, the match report (each engine's map applied to a case, [`translation.md`](translation.md)), proofs, what prep does with each line, customizations, preparation (what prep writes for each solve, its record, its review and its locks), the observables computed after each solve, analyses, the commands of the `models` and `results` domains, the project as a graph, where each part lives, and the refusals of its rules | [`models.md`](models.md) |
| the run layer whole: the one table of where each tool runs, machine records and the probe, stage folders and their writing, a study's jobs and their `job.sh`, run scripts and the opener, runs and their records, a stage's and a job's states, the jobs launched from a machine, the monitor, and schedulers, with what each part of a scheduler kind declares | [`jobs.md`](jobs.md) |
| tests and the test runner | [`testing.md`](testing.md) |

The rules every change follows, whatever package it touches, are in
[`../process/conventions.md`](../process/conventions.md).

## 3. State machines

Every machine femkit observes from durable facts is one table in
`femkit/data/states/`. The one list of them, each with the module that
binds it, is rendered from them into
[`../formats/states.md`](../formats/states.md) ([`core.md`](core.md)
§ 7). Three machines lie outside that list, each named with its reason in
[`core.md`](core.md) § 7:

- an install's steps;
- the page's own machines;
- the test runner's tier-run states.

What code does with a subject in each state, what it refuses there and
what it offers next are its table's. No state is decided, compared as text
or given a next step by hand. A case's results are its stages after its
geometry, each in the stage table's state, and a job's state comes from
its stages' ([`jobs.md`](jobs.md) § 5.5; [`models.md`](models.md) § 10.1).

Every one of these machines follows the rules below. In Python, the
primitive that enforces them is [`core.md`](core.md) § 7. The install script and the
test runner follow the same rules without importing femkit.

- **Observed.** State is computed from durable facts, by one pure function,
  when it is first asked in an invocation, and held for that invocation
  alone ([`api.md`](api.md) § 2.4). It is never written beside those facts.
- **One closed table.** Each machine has a closed set of states. Its
  observation rules are ordered and end in `otherwise`, so no observation
  falls through. It lists the actions each state allows.
- **Refused before acting.** An action the state does not allow is refused
  with exit code 2, and with the allowed actions as the next commands.
- **One source of "next".** Doctor, refusals and hints read the same table.
- **Event logs for steps.** Progress, failure, interruption and resume are
  folds over an operation's append-only log. One atomic write commits the
  result.

The page's own machines keep the one closed table too.

## 4. Requests, the machine's record, and results

Every resource question has three owners, and each answers only its own
part. Resources are ranks, threads, memory, wall time, GPUs, and which
environment.

| | owner | written by | says |
|---|---|---|---|
| **request** | the person | the study's resource tables, which prep writes into each job's request and its scheduler header, or a command's options (`env validate --gpu`) | what this work asks for |
| **the machine's record** | the machine | `job probe` on that machine ([`jobs.md`](jobs.md) § 9) | what the machine offers, as measured |
| **result** | what happened | the work itself: its exit, its log, its markers, and what the scheduler granted | what the machine actually did |

- **Execution runs the request, and its result proves it.** A check, a
  validate or a run does what was asked and nothing else. No probe decides
  whether it runs. Nothing falls back silently: work that asks for a GPU
  shows that it used one. A GPU check's expectations require the device to
  have done the work ([`envs.md`](envs.md) § 6.3). A run that asks for GPUs
  stops at its start, saying so, when it sees none ([`jobs.md`](jobs.md)
  § 4). When the machine cannot do what was asked, the result says so, with
  the reason and its log. So "no GPU was granted" and "the GPU build is
  broken" read differently.
- **Preparation compares the request with the record, shows the
  comparison, and never vetoes it.** What the record says the machine cannot
  do is a warning `Issue` ([`core.md`](core.md) § 10). The warning gives the
  numbers: every limit the request is over, and the node groups that would
  hold it. The work is prepared as asked. The machine, or its scheduler,
  decides, and its answer is the result.
- **What is refused is a missing statement, or one that contradicts the
  record.** These are refused:
  - a value the work needs that was stated nowhere;
  - a name the record does not list, such as a queue or a machine;
  - two statements that contradict each other;
  - a record whose `settings` no longer match this machine;
  - a record that lists nothing a request could name, such as no queues on
    a machine with a scheduler: the refusal names the probe that renews
    it;
  - an environment to install whose CUDA toolkit needs a newer driver than
    the record measured, since what it builds could not run here. The driver
    is the machine's, and femkit never changes it. This refusal is not
    built: the record holds no driver version yet (plan § 4, M1).

  These are `Refusal`s ([`core.md`](core.md) § 9), because nothing could be
  prepared correctly from them. A contradicting statement is a `UsageError`,
  and a record that no longer matches is `Refused`.
- **A request is a count, never a model.** A GPU ask says how many. Which
  device, which node, and whether it works are the machine's. The record
  keeps the device it measured and shows it, and nothing compares it. What
  a run landed on is recorded in the run's start record: the host, and the
  GPU model with no count ([`jobs.md`](jobs.md) § 4).
- **A silence is not a limit.** A limit the record does not state, or states
  as `unknown`, is not counted against a request.
- **Every resource is stated.** A request has no default resource. What it
  does not state is refused when the work needs it, and is never filled in.
  Each stage of a study asks only what the study's table for its kind
  states. A job asks what its stages ask, by [`jobs.md`](jobs.md) § 1.2's
  one rule ([ADR 0027](../decisions/0027-the-translation.md) decision 6;
  [ADR 0032](../decisions/0032-one-job-per-case.md) decision 9). Prep
  writes it into the job's request and its scheduler header, and a
  launch may restate only the wall
  ([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
  decision 6).

## 5. The one way — for each concern

Each concern has one mechanism, and every caller uses it. Before a helper is
written, its concern is found here. A concern that is not here gains its
mechanism in the owner the table names, or in the core where every domain
needs it. It gains a row here in the same change, and never a local copy
([`conventions.md`](../process/conventions.md) § 2). The review holds this.

Each row names the one way, and the contract that holds its rules. Whether
it is built is said once, in that contract, which names the plan's item
where it is not.

| concern | the one way | contract |
|---|---|---|
| a file written | `persist.atomic_write_text`, `persist.write_json`, `persist.write_toml`: a temporary file, synced, renamed into place | [`core.md`](core.md) § 4 |
| a file femkit wrote, read back, a netCDF file of the one store among them | `schema.read_record(file, model)`, beside the schema's loading, the file's bytes read through `persist`. A file whose model states a `READER` has its bytes handed to that reader: a file of the store's, to the store's one reader, `programs/store.py`, which its model, `StoredFile`, names | [`core.md`](core.md) § 4; [`models.md`](models.md) § 3 |
| a declared file loaded | `schema.load_toml` and `schema.load_text`, or `schema.parse_text` then `schema.validate` | [`core.md`](core.md) § 2 |
| the names a field may take from declared data | `schema.provide` at femkit's start, `schema.choices` to read them | [`core.md`](core.md) § 2; [`api.md`](api.md) § 6 |
| what a lower layer is handed at femkit's start | the registry, `femkit/registry.py`, which fills once, as femkit starts, each slot a lower module declares. Each slot and what fills it is [`api.md`](api.md) § 6's | [`api.md`](api.md) § 6; [`testing.md`](testing.md) § 2.1 |
| the packages a project's scripts need beyond their environment | the project file's one `[packages]` list, read by `models/project.py` alone, delivered by `env install` into the environments [`models.md`](models.md) § 2 names | [`models.md`](models.md) § 2; [`envs.md`](envs.md) §§ 3.6, 4.1 |
| a key a part's file may hold, and its help | `checking.keys`, which gives `view.Field.keys`, and a JSON schema fragment by `schema.fragment` | [`web.md`](web.md) § 8.3 |
| a field declared | its schema model, once, with `as_quantity`, `as_reference` and `as_path` | [`core.md`](core.md) § 2 |
| a quantity read | `Units.measure` | [`core.md`](core.md) § 11 |
| a number the one store holds, read as an exact number | `sentence.stored`: a double as its shortest decimal, a complex one part by part | [`core.md`](core.md) § 12 |
| an exact complex number | `sentence.Complex`, the one: a material's complex data, a definition's complex value, a complex number the store holds | [`core.md`](core.md) § 12 |
| a number a person reads: in a sentence, a report's line or cell, a card's fact, a step's description, a program's line in its log | `sentence.number_text`, the one writer, real or complex, `1.5 - 0.25i V`, which travels beside every program a run carries. A number in a sentence's words, not set apart, takes `number_text`'s form in words, `sentence.numeral`. A quantity is shown by `Units.shown`, in the unit `Units.displayed` gives, and which unit each value shows in is [`models.md`](models.md) § 3's. None of these writes a file's number | [`core.md`](core.md) §§ 11, 12; [`models.md`](models.md) § 3 |
| a number in a file femkit writes: TOML, JSON, the one store | its file's form, each value in its own type, by `persist`'s functions, and by `sentence.toml_line` for a value on one line. A number with its unit that a file's text names, such as a case's point in a stored file's provenance or a case's label, is written by `sentence.file_number`. A file's number never follows the rule a person reads a number by | [`core.md`](core.md) § 4 |
| a value inside a sentence a person reads | the message renderer, `core/sentence.py`. A sentence is a template with named values, kept apart for `--json` and the page, and each value is formed by its type. The renderer uses the standard library alone, and travels beside every program a run carries, as `process.py` and `clock.py` do | [`core.md`](core.md) § 12 |
| the line a key of a TOML text stands at | `persist.key_line`, and for a part's file the door's `line_of` | [`core.md`](core.md) § 10 |
| what a key of a part's file is, in the person's words | the door's `comment`, over `persist.key_comments` | [`models.md`](models.md) § 3 |
| a size in bytes | `core/units.py`, one meaning of a megabyte | [`core.md`](core.md) § 11; [`config.md`](config.md) § 3.1 |
| a unit converted | `core/units.py` alone, by `Units`: `convert`, `in_si`, `nearest`, `nearest_in_base` and `between`, and, for a field's formula, `converted`, which `programs/engines/form.py` spells. The models domain converts every value of an engine's writer input, as the engine's `lengths` says | [`core.md`](core.md) §§ 11, 11.1; [`translation.md`](translation.md) §§ 6.4, 7.1 |
| a process started, signalled, awaited | `core/process.py` | [`core.md`](core.md) § 8 |
| an operation's steps recorded, and its progress read back | `core/eventlog.py`: the log, and its one fold | [`core.md`](core.md) § 6 |
| a step shown under what is done to its subject | the step's `under`, said once by `Step.opens`, and on the page by `kernel/steps.ts`'s `beneath` | [`api.md`](api.md) §§ 3, 4.4; [`web.md`](web.md) §§ 1, 9.2 |
| a folder of femkit's | `core/dirs.py`'s `home()`, `folders()` and `folder(name)`, from `femkit/data/home.toml` | [`config.md`](config.md) § 2; [`envs.md`](envs.md) § 8 |
| a run apart from the person's: a test, a check by hand, the manual's tool | a home of its own, `FEMKIT_HOME`, never a variable or a branch for a test | [`config.md`](config.md) § 2; [`testing.md`](testing.md) § 2.1 |
| the definitions an operation reads | `Context.definitions`, filled by `Context.from_process`, each type loaded once in the catalogue's order | [`api.md`](api.md) § 2.4; [`definitions.md`](definitions.md) § 2.2; [`testing.md`](testing.md) § 2.1 |
| the time now, as femkit writes it | `core/clock.py`, which travels beside every program a run carries (§ 1) | [`core.md`](core.md) § 6 |
| a subject held | `locks.subject_lock` | [`core.md`](core.md) § 5 |
| a request refused | `Operation.request_from`, one refusal for both surfaces, with the fields' declared `contradicts` and `either` checked by `operations.paired` | [`api.md`](api.md) § 4; [`core.md`](core.md) § 9 |
| an operation | a `Verb` in `<domain>/requests.py`, and `@operation` with `observe`, `plan` and `apply`. A domain's operations module serves the surfaces alone | [`api.md`](api.md) §§ 2–3 |
| what a plan rests on | its operation's `observe`, the one place those facts are read, before the plan and again under the apply's locks | [`api.md`](api.md) § 3 |
| what `study prep`'s plan rests on | its basis, read by its `observe`, which runs no computation: the plan alone computes. Each fact is keyed by the file or folder it is about, never by femkit's own code or shipped definitions | [`workflow.md`](workflow.md) § 7 |
| a request read from the command line | `core/commandline.py` | [`api.md`](api.md) § 4 |
| what a result shows | its `report`: `Text`, `Code`, `Table`, `Graph` and `Next`, one renderer for each surface | [`web.md`](web.md) § 7.7 |
| a column of a report's table whose name is data: an observable's, a coordinate's | `view.column(model, key, name=…, operation=…, **values)`, the one maker of a column. Its label is the name. Its help is the line of the operation's words in `reports.toml` that the field declares (`column`), filled with the values, and `schema check` holds each such line | [`web.md`](web.md) § 7.5 |
| a refusal | a kind of `core/errors.py`, with its `code`, `subject`, `next` and `issues` | [`core.md`](core.md) § 9 |
| a finding | an `Issue` at its file, line and key, made by `Issue.of`, and by `door.finding_of` for a part | [`core.md`](core.md) § 10 |
| a finding at a line of the person's Python | `checking.at_line` | [`projects.md`](projects.md) § 6; [`models.md`](models.md) §§ 3, 5.2 |
| a next step | its subject's state table row (`Machine.next`, `[next_from]`), written by `actions.command`, or by `actions.at` for another machine. A step whose situation is no table's state is written by `actions.command` where it is found ([`api.md`](api.md) § 2.3). A job's next steps come from its stages' rows. A job run by `bash job.sh` ends with the next line to type, which prep composes | [`core.md`](core.md) § 7; [`web.md`](web.md) § 7.2; [`jobs.md`](jobs.md) |
| a step needing a setting | `config/settings.py`: `steps`, the one builder, over `asking` and `setting`, with `options` and `unset_refusal`. The activation's two keys have one name, `ACTIVATION` | [`config.md`](config.md) § 3.2 |
| a subject's state, what code does in it, and what it refuses | its table in `femkit/data/states/`, bound by `catalogue.machine`, with `Machine.does` and `Machine.require` | [`core.md`](core.md) § 7 |
| what a read rests on, and whether it still stands | `core/reading.py`: `recorded()`, what one request opens and lists, and `RestsOn.still()`. On the web, its tag is the answer's `ETag`, and the command line keeps none | [`api.md`](api.md) § 2.4; [`web.md`](web.md) §§ 1, 9.1 |
| a subject's state as a view shows it, by its address: a part's, a stage's, a job's | one shape, `states.Seen`: its state, the state's word and its next steps, with the facts it was observed from. The opened project answers in it for each part, and the opened run folder for each stage and job, each for one invocation. `ctx.fresh()` starts new ones | [`core.md`](core.md) § 7; [`api.md`](api.md) § 2.4 |
| where the web server listens when no port or socket is named | `socket` in `femkit/data/where.toml`, read by `server/operations.py`'s `_socket_here` | [`web.md`](web.md) § 4 |
| whether a machine's record is this machine's | `record.of_this_machine` | [`jobs.md`](jobs.md) § 9 |
| a call into an environment | the clean start of `femkit/data/process.toml`, read by `envs/start.py`, whose settings keep Python from writing `__pycache__/` into a run. Then the manager's `run -n <name>`, or the activation by `Manager.entry` | [`envs.md`](envs.md) § 5; [`jobs.md`](jobs.md) |
| femkit's own Python program started on an environment's Python | `dirs.femkit_argv` and `dirs.femkit_env`, over the clean start | [`envs.md`](envs.md) §§ 5.1, 5.5; [`core.md`](core.md) §§ 3, 8 |
| an environment's name with the manager, and where it lies | `femkit/data/naming.toml`, read by `catalogue.managed`, with `Manager.prefix` and `Manager.orphan` | [`envs.md`](envs.md) §§ 2.1, 3.1 |
| test tooling nothing needs to use femkit | an `opt_in` record of the environment's definition, and the `dev-tools` task | [`envs.md`](envs.md) § 3.7; [`testing.md`](testing.md) § 1 |
| the person's manager settings that would change an environment | `Manager.settings`, `install.refuse_settings` | [`envs.md`](envs.md) § 5.3 |
| a program run inside an environment by an operation | `envs/inside.py`, the program an entry of `programs.toml`, with `envs.state.usable` | [`envs.md`](envs.md) §§ 2.2, 5 |
| the lines that enter an environment | `Manager.entry` (`envs/manager.py`), by `entering` | [`envs.md`](envs.md) §§ 5.4, 5.5; [`jobs.md`](jobs.md) |
| an activation command the manager cannot enter by | `envs/manager.unusable`, raised by `Manager.entry` for `env bootstrap`, `study prep` and `serve` | [`envs.md`](envs.md) § 3.8 |
| the package manager in use | `FEMKIT_ENV_MANAGER`, else each kind's `activate.executable` in the kinds' `order` (`envs/manager.py`) | [`envs.md`](envs.md) §§ 3.8, 8.1 |
| whether a package is in an environment | one reader of the prefix's `conda-meta/` (`envs/state.py`) | [`envs.md`](envs.md) §§ 3.6, 3.7 |
| the control environment before Python runs | `scripts/install-env.sh`, in bash, held to `control.toml` by a basic test | [`envs.md`](envs.md) §§ 2.4, 8, 9 |
| the `femkit` command and its link | `envs/control.py`, the one writer, from `femkit/data/launcher.sh` | [`envs.md`](envs.md) § 8.3 |
| a program started on several ranks | its environment's `[toolchain.mpi] launch`, read by `envs/toolchain.launch` | [`envs.md`](envs.md) § 3.3 |
| a step ended by `SIGKILL` | the event log's `killed` outcome, read by `envs/install.py` from the toolchain's declared lines | [`envs.md`](envs.md) § 2.3; [`core.md`](core.md) § 6 |
| where this process runs: a workstation, a login node, a scheduler's job | `config/probe.place`, over `femkit/data/where.toml` | [`envs.md`](envs.md) § 7.3; [`jobs.md`](jobs.md) § 9 |
| a document crossing into an environment | its program's documents module, one writer for each kind: `programs/documents.py` for a stage, each document's name and shape there alone | [`translation.md`](translation.md) § 13.7 |
| the person's Python run: `definitions.py`, `geometry.py`, `observe.py`, a translator's script | femkit's program for it in `programs/runners/`, an entry of `programs.toml` with its time limit, the geometry's none. Each runs it by the one way, `programs/runners/binding.py` (§ 6) | [`models.md`](models.md) §§ 3, 5.2, 8.4; [`geometry.md`](geometry.md) § 2 |
| a script of the person's read without running it | `core/python.py`, the one static reader of a Python file. `models/scripts.py` tells it what a script may import and whose names to find, the modules of femkit's by the script's row of the project layout (`[defs.scripts]`'s `femkit`). `models/defs.py` holds what it reads under `defs` to where each name can be read | [`models.md`](models.md) §§ 3, 5.2; [`translation.md`](translation.md) § 9 |
| a value a function of the person's returned, held to its declaration | `programs/store.py`, the one check of a typed value, which also holds a part's observables to one set of coordinates along each dimension they share before its file is written | [`models.md`](models.md) §§ 3, 5.2 |
| a dataset a read or a translator returned, held to its standard form | `programs/store.py`, the one check of a standard form, against the `form` of the form's one row. A form a translator gives has its row in that translator's `translator.toml`. `form/nodes`, which every read gives, has its row in `artifacts.toml` | [`workflow.md`](workflow.md) §§ 2.2, 2.4 |
| every declared output femkit keeps | the one store, a file named `.nc`, whole in one module, `programs/store.py`, with its one writer and its one reader. In the control process, `schema.read_record` hands that reader a file's bytes, as the file's model names it, and validates its answer into that model, built on the one typed model of a stored variable in `models/typed.py` | [`models.md`](models.md) §§ 3, 10.1; [`core.md`](core.md) § 4 |
| the closest of the names: "did you mean `x`?" | `core/schema.py`'s `nearest` and `meant` | [`core.md`](core.md) § 2 |
| where a tool runs | the run layer's one table: each tool's family of environments by its name, or `engine`, and each engine's family. Every program femkit runs, the definitions' program among them, runs where the table says, and `programs.toml` names no environment. The table is read into a stage's request, never its record | [`jobs.md`](jobs.md) § 1.3; [`envs.md`](envs.md) §§ 3.2, 3.5 |
| a family's environments: its plain one, and its GPU environment | the family's definition, its GPU environment named by its `[cuda]` part. The definitions' catalogue makes them, and is the one place that answers which family an environment is of and which of its environments gives a GPU, for every reader: the choice below, `env validate --gpu`, and an engine's readers of its checks and its install | [`envs.md`](envs.md) §§ 3.1, 3.5, 6.5 |
| which environment of a family a stage runs in | one choice, folder writing's (`jobs.writing.environment`), by the run layer's rule, made as a job's stages are placed (`jobs.flow.on`). Every reader takes its answer, and never chooses again | [`jobs.md`](jobs.md) §§ 1.3, 3 |
| what the flowchart shows | the description's graph, `project graph`, from the parts alone. A study's stages show only in Runs, by `study flow --engine` | [`../design.md`](../design.md); [`workflow.md`](workflow.md); [`web.md`](web.md) § 2.2 |
| a project's check, wherever another domain needs it | `models/check.py`, the one check of a project: its parts, its studies and their findings | [`api.md`](api.md) § 2; [`models.md`](models.md) § 12 |
| what a command on one study's stages chooses: its engine and its machine | the engine by `workflow/chosen.py`, refused one way, `engine-unchosen`. The machine is the run layer's, by `jobs/prepare.py`'s `machine` and `choose`, its run folder held to it, `machine-differs` | [`api.md`](api.md) § 2; [`workflow.md`](workflow.md) § 11; [`jobs.md`](jobs.md) §§ 1, 3 |
| how the phases become an engine's stages | the engine's route, in its `engine.toml`, read by the one loader of an engine. The derivation answers the stages, or why they cannot form | [`definitions.md`](definitions.md) § 4; [`workflow.md`](workflow.md) |
| a stage folder, or a job folder, the study's files no longer make | listed by prep's outcome and by `study flow`. femkit removes none | [`workflow.md`](workflow.md); [`jobs.md`](jobs.md) § 1.2 |
| the engines that can solve a study | `models/study.py`'s `solvers`, over the engine's loader | [`models.md`](models.md) § 5.1 |
| how an engine takes lengths: the mesh in your unit with the factor to metres, or every value in your drawn unit | the engine's `lengths` in `engine.toml`, `scaled` or `drawn`, with the match's `inputs.drawn`, `inputs.base` and `inputs.written_in`, each unit rewritten by `Units.with_length` | [`translation.md`](translation.md) § 6.4; [`core.md`](core.md) § 11 |
| the values an action asks of the person | its `fills`, each by `actions.Fill.of`, narrowed by `schema.narrowed`. A fill its subject narrows to no name gives no step | [`web.md`](web.md) § 7.2; [`core.md`](core.md) § 7 |
| a run folder read: its stage and job folders, their records, their runs and their states | the run door, the opened run folder, `jobs/folder.py`: one object for each run folder an invocation reads, opened from the opened project with a study and a machine (`door.run_folder`), or from a folder alone. It is the one gatherer of a stage's facts, and reads a run through `jobs/runs.py`, the reader of one run. Whether a run finished is `run.toml`'s, read by the one reader that the opener shares | [`jobs.md`](jobs.md) §§ 1, 5.2, 5.5 |
| a job still going, and the folders it holds | one reader in `jobs/runs.py`: the one test of a job going, however the job was started, and the one containment test, which a rename, a save's impact and `in_job` ask. `jobs.addresses.moved` serves a folder that moves. `job list`, the jobs launched from this machine, asks each of the same test | [`jobs.md`](jobs.md) §§ 4.2, 5.1, 5.4; [`projects.md`](projects.md) §§ 4, 7 |
| what a stage takes from an earlier stage, and the run it reads | the opener, as the run starts, which records each file it takes in the run's `shared.json`. `runs.shared` reads that back, and `runs.came_from` the run and the file each share came from, which `case show` says and `result compare` reads a side's mesh report by | [`jobs.md`](jobs.md); [`workflow.md`](workflow.md) |
| a file a tool reads and passes on unwritten, as `readgmsh` does a component's own mesh and Netgen the geometry's shapes | the tool's `gives`, a file it reads. A stage that takes it takes it, by `takes_from`, from the run the tool's run took it from, as the solve takes the geometry's groups, and the flowchart draws its wire from where the file comes. It is never copied | [`mesh.md`](mesh.md) § 3; [`workflow.md`](workflow.md) §§ 2.1, 2.3; [`jobs.md`](jobs.md) § 2 |
| what a built geometry holds, against its contract | `geometry.steps.built` and `unheld`, over `groups.json` | [`geometry.md`](geometry.md) § 5 |
| a built geometry's groups carried onto a mesher's shapes | `programs/stages/carry.py` | [`mesh.md`](mesh.md) § 3 |
| whether a mesh holds what its component promises | `programs/stages/check_mesh.py`, every mesher's | [`mesh.md`](mesh.md) § 2 |
| a study's validation card, and each validation | the study's `[validation]` table, which decides which validation stages prep makes. Each validation has one declaration in `femkit/data/validations/`, loaded with femkit's other declarations, and its tools are placed by the run layer's table | [`validation.md`](validation.md) §§ 1, 2 |
| a stage beside the stage it looks at, which nothing takes from | the validate kind: its `per`, `validation`, and its input source, the stage it looks at | [`workflow.md`](workflow.md) § 2.1; [`validation.md`](validation.md) § 3 |
| a stage that counts for no job's end | its kind's row in the run layer's table, `job_end`. Prep renders it into `job.sh`'s end, and `job launch --foreground` reads it. One test says whether a stage keeps a job's row 4 from holding, and the job's state table, `jobs/stages.py`'s `is_open` and its `first`'s fallback all read it. Row 3's `all_finished` reads every stage finished on its own | [`jobs.md`](jobs.md) §§ 1.3, 4.2, 5.5 |
| a validation's notices, written and read | their one shape in `programs/documents.py`, written by its tool's program, read by one reader for `case show` and the page | [`validation.md`](validation.md) § 5 |
| a mesh's element edges and their lengths, measured | one module of the programs layer's first level, on the standard library alone, which each validation's tool that reads a mesh imports | [`validation.md`](validation.md) § 7 |
| a validation's stage newly finished while the page was open | the one stack, `Notifications`, fed when a document read again or checked anew holds that stage `finished`, where it was not: one row for each stage | [`web.md`](web.md) § 9.2; [`validation.md`](validation.md) § 6 |
| a tool's own failure that it neither raises nor exits with | its own words in the run's log, `{log}`, read by its stage's check, which is the run's one verdict and the one writer of its reason. Elmer's `ERROR::` lines and `ALL DONE` are read by its parser's status. femkit judges no mesh and no solve | [`translation.md`](translation.md) §§ 13.3, 14.2 |
| the levels a conversion keeps, and whether its report holds them | the converter's declared levels, applied by `geometry.steps.handed`, and `programs/mesh_report.py`'s `held` | [`mesh.md`](mesh.md) §§ 2, 3; [`translation.md`](translation.md) § 7.1 |
| a group's level, from its dimension | `documents.placed`, by `documents.codimension`, of the four levels `documents.LEVELS`, none for a dimension the frame holds no group of. A level's dimension in a frame is `documents.dimension_of` | [`translation.md`](translation.md) § 4; [`geometry.md`](geometry.md) § 5 |
| a group as a message calls it: a body, a face; below that by its own dimension, an edge, a point | `documents.called`, beside the levels, read by the models domain: its findings, and the match's reasons, as words in a sentence | [`translation.md`](translation.md) § 4 |
| the levels a condition or a source kind stands on | its formulation's `levels`, of those four, beside its `defines`. A study's pairing holds them, `wrong-level`, and so does the load check of each map, which holds rows at those levels alone | [`models.md`](models.md) §§ 4.3, 5.1; [`translation.md`](translation.md) § 8 |
| which bodies a physics holds | one function of the models domain, which derives them from the formulation's declaration: the bodies a condition stands on whose kind's `defines.quantity` is the unknown's `symbol`. The material findings, the cases and the writer input each take them from it | [`models.md`](models.md) § 4.3; [`materials.md`](materials.md) § 6 |
| the space each element family builds | one list, the element families with the space each builds, in `femkit/definitions/formulations.py`. A formulation's `Unknown.space` and a study's element family both read it | [`models.md`](models.md) § 6.4 |
| the keys an engine's map has a row for | their one declaration, `femkit/data/keys.toml`, read by `definitions/engines.py`'s two readers, `declared` and `schema_keys`, for the load check of an engine, `schema check` and the match (`models/inputs.py`) | [`translation.md`](translation.md) §§ 4, 8 |
| a line an engine cannot take | its map's row saying why the engine lacks it, `unsupported`. Prep holds back the solves it concerns, and never refuses | [`translation.md`](translation.md) §§ 5, 7.1; [`models.md`](models.md) § 7 |
| a file saved as typed, and the change's impact | `project save` (`jobs/study.py`), which says each line with the run facts it reads. The comparisons that read no run are `workflow/impact.py`'s, beside `door.unchanged` | [`workflow.md`](workflow.md) § 10 |
| a template placed as a demo, and replaced | `project demos`, the projects domain's one placer, over `demo.toml` | [`projects.md`](projects.md) §§ 1, 4, 7; [`envs.md`](envs.md) § 7.3 |
| a project moved whole | `project rename`, `project remove` and `project restore`, each one `persist.move(…, replace=False)` | [`projects.md`](projects.md) § 7 |
| a file into a project from the page, and a project out as one file | `project upload` and `project archive`, operations, never routes, over `persist.write_stream` and `persist.zip_stream` | [`api.md`](api.md) § 2.3; [`projects.md`](projects.md) § 7; [`web.md`](web.md) §§ 1, 5 |
| the way back to the projects list, and a project's actions on the page | the shell's breadcrumb, and each project's actions from `project_folder.toml` | [`web.md`](web.md) §§ 2.2, 8.1, 8.6; [`projects.md`](projects.md) § 7 |
| a copy femkit placed from its shipped data | one record shape, `projects/placed.py` | [`projects.md`](projects.md) § 7; [`materials.md`](materials.md) § 4 |
| a path inside a project, and its tree walked | the door, `projects/door.py`. `door.walk` is the one walker, and opening a project walks the person's folders alone. What femkit and a run write is found by the layout's forms, and a stage's or a job's folder is read back by the same form, by `door.stage_at` and `door.job_at`. Inside the run folder, a path is the jobs domain's | [`projects.md`](projects.md) §§ 4, 6 |
| the order parts are read or checked | the layout, `layout.read_once` | [`projects.md`](projects.md) § 4 |
| the project layout read | `projects/layout.py`, `read` and `load` | [`projects.md`](projects.md) § 4; [`definitions.md`](definitions.md) § 2.3 |
| a stage kind, a tool, an engine | their declarations in `femkit/data/`, read by `definitions/` | [`definitions.md`](definitions.md); [`workflow.md`](workflow.md); [`translation.md`](translation.md) |
| what a tool reads and writes, and what runs it | the tool's one declaration: what it reads, what it writes, its program and its check | [`definitions.md`](definitions.md) § 1; [`workflow.md`](workflow.md) |
| what a study varies: its cases, and each case's loop | the study's `axes` and `together`, by one rule in `models/axes.py` and `cases.py` | [`models.md`](models.md) §§ 5.1, 5.3 |
| a study's jobs, and what each asks | prep writes the geometry job and one job for each case, each a job folder with its `job.sh`, its request and its scheduler header, by [`jobs.md`](jobs.md)'s one rule | [`jobs.md`](jobs.md) |
| what one job runs, and how it is started | its `job.sh`, which runs its stages' `run.sh` in order: by `bash job.sh`, or by `job launch`, which starts it or submits it through `submit.sh` | [`jobs.md`](jobs.md) |
| a run whose work is several engine runs: a loop's sets | a run of sets, one rule in the jobs domain: one run, whose work is one engine run for each set, each set in a folder of its own below the run's | [`jobs.md`](jobs.md) § 5.6; [`translation.md`](translation.md) § 7.2 |
| a case's loop run by the engine itself | the route's `loop = "engine"`, declared only where measured: one engine run, whose writer input holds every set, writing each set's files in the folder femkit names for it, with a status record for each set | [`definitions.md`](definitions.md) § 4; [`translation.md`](translation.md) § 12.2; [`jobs.md`](jobs.md) § 5.6 |
| a set's state: done, failed, not done, running or not run | `set.toml`, the rule's one home, read by the run door. Two copies code its rows again, each named below with its check: the run of sets' own program, `programs/stages/sets.py`, which is also the monitor's reader of a run of sets, and the status of a loop the engine runs, in `programs/engines/parsing.py`. A set's words, and the code and sentence of a run short of done, are `programs/documents.py`'s | [`jobs.md`](jobs.md) §§ 4.3, 5.6; [`translation.md`](translation.md) § 13.4 |
| a program femkit runs in an environment, and the modules it runs with | its entry in `programs.toml`, its chain followed by `definitions/programs.reached`. Every file of femkit's a folder holds for them, `definitions/programs.holds`, is read with each package's `__init__.py` by `catalogue.program_files`, for the one travelling zip and for `project stubs` alike | [`jobs.md`](jobs.md) § 1.1; [`envs.md`](envs.md) § 5 |
| a group's regions in an engine's mesh | `mesh/report`, written by the stage that makes the engine's mesh | [`mesh.md`](mesh.md) § 3; [`translation.md`](translation.md) § 7.1 |
| which groups of a built geometry share a piece | one function, `programs/mesh_report.py`'s `sharing`, over the geometry's `groups.json`, each piece by its dimension and its tag. The geometry's check says it, and the converter's check and the solve's groups check read it | [`geometry.md`](geometry.md) §§ 5, 5.1 |
| whether a converter keeps a shared piece in each of its groups | its `keeps_shared`, as measured, carried in its `handed` and held by its check against the built geometry's groups | [`geometry.md`](geometry.md) § 5.1; [`workflow.md`](workflow.md) § 2.3 |
| what a solve states on its groups, held before the engine | one check, the solve's `before`, `programs/stages/check_groups.py`, over the `on_groups` document and the built geometry's groups | [`geometry.md`](geometry.md) § 5.1; [`workflow.md`](workflow.md) § 2.1 |
| a group in NGSolve | the union of its regions, as the mesh report lists them, selected by NGSolve's own selection by name, each name escaped. A piece two groups share is named after both | [`geometry.md`](geometry.md) § 5.1; [`translation.md`](translation.md) § 14.3 |
| a group's regions and elements counted in a mesh NGSolve reads | one function in `programs/netgen_regions.py`, which Netgen's mesher and NGSolve's conversion, `readgmsh`, both name in `programs.toml` | [`mesh.md`](mesh.md) § 3 |
| the mesh an engine's library reads | by the name its file is linked under, which the tables name and `artifacts.toml` declares for each type, from one table of the library's readers, each read by the engine tier's NGSolve runs. It is never a branch on an engine's name | [`translation.md`](translation.md) §§ 12.1, 14.3 |
| everything engine-specific | the engine's files, [`translation.md`](translation.md) § 11's one list, and its parser, by `engines/parsing.py`'s one API: `write`, `progress`, `status` and `read` | [`translation.md`](translation.md) §§ 7, 13 |
| what an engine does with each key the person writes | its map in `femkit/data/engines/<engine>/`, checked when it loads. The match in `models` applies its rows, and the grammar only spells | [`translation.md`](translation.md) §§ 3–8 |
| a tool's own options, handed as written | one table named after the tool in the person's file. It is handed to that tool's stage alone, as written, after femkit's own, and femkit reads nothing inside it. A part holding such tables is a `schemas.ToolOptions`. Its one check is the check frame's `checking.tool_tables` (`no-such-tool`), and its keys on the page are `checking.tool_keys` | [`mesh.md`](mesh.md) § 1; [`models.md`](models.md) §§ 5.1, 5.3; [`projects.md`](projects.md) § 6; [`translation.md`](translation.md) §§ 6.4, 7, 12.1 |
| what a section of an input is written for | one closed list held with the form of an engine's input, `femkit/programs/engines/form.py`, `WRITTEN_FOR`, read by the map's schema model, the match and the grammar | [`translation.md`](translation.md) §§ 3, 6.4 |
| the levels a route keeps | `engines.common`, over each stage's `keeps` (`engines.stages_kept`). The load check and the match read it, and a line on a level the route drops is `unsupported` | [`translation.md`](translation.md) § 5 |
| femkit's own values: the mesh's name, the coordinates' scaling, each written artifact's file, the mesh's report, the geometry order, and the shapes where the route gives them; each handed where the engine has a row of it and the case has it | the match, `models/inputs.py`, the one place that pairs each with its key in `keys.toml` | [`translation.md`](translation.md) § 4 |
| the entries a written line makes, and each one's parameters row | `form.spelled` and `form.parameter`, every engine's grammar's one way | [`translation.md`](translation.md) § 7 |
| a name a physics never takes, a step's own entry | the tables' layout, `tables.taken`, read by the study's check, `reserved-name` | [`translation.md`](translation.md) § 4 |
| the values a script of the person's reads | `defs`, the module `project.definitions`, travelling in the zip, bound by one function, which femkit's program that runs the script calls before it runs it | [`translation.md`](translation.md) § 9 |
| where each name under `defs` can be read | the table of [`translation.md`](translation.md) § 9, declared once as data beside each script's file in the project's layout, `femkit/data/project/layout.toml`. The static reader and the list both read it | [`translation.md`](translation.md) §§ 9, 10 |
| the names under `defs`, for a study | `models/defs.py`, the one builder of femkit's tables under `defs`, from the layout's `[defs]`, the recipe's schema and the study's parts. The check of each chain a script reads (`scripts.held_to`) and the list offered while the person edits read it, and the values each stage is handed take its names | [`translation.md`](translation.md) §§ 9, 10 |
| the definitions a chain of `defs` reads | `scripts.definitions_of`. A case's component, its axes, the graph and a stage's values take it | [`translation.md`](translation.md) § 9 |
| the project's own zip modules | the layout's `[folders.modules]`, read by the door. Each zip is read by `persist.zip_members`, and each module by the one static reader as a script's own (`models/scripts.py`). A stage carries those its script imports under `documents.MODULES`, which `binding.put_on_path` puts on Python's path | [`models.md`](models.md) § 2; [`translation.md`](translation.md) § 9 |
| the names offered while the person edits a script | one list of the names under `defs`, `defs.listed`, built in `models/defs.py` on its one tree of them. `project defs` prints it, `project stubs` writes it as a stub, and each script's file carries it as its keys on the page (`NodeFile.keys`). The page finds a name in the text by its language's way, in the editor's `LANGUAGES`, a script's by `kernel/python.ts`'s `chainAt` | [`translation.md`](translation.md) § 10; [`web.md`](web.md) § 8.3 |
| what a stage folder was prepared with | `prepared.json`, the one record of a folder's preparation, written last by prep: each prepared file's SHA-256. The stage's record, `stage.json`, holds none of it | [`jobs.md`](jobs.md) § 3; [`models.md`](models.md) § 9.4 |
| a run's result as the engine tells it | the run-status record, `status.json`, one shape for every engine, filled by the parser's `status` | [`translation.md`](translation.md) § 13.4; [`jobs.md`](jobs.md) |
| where a solve is while it runs | the parser's reading pass, `progress`, which its status ends. The monitor runs it at each wake on what the run gained, by `parsing.read_on`, and writes where the solve is into `progress.json`, which `job status` and `case show` show | [`translation.md`](translation.md) § 13.3; [`jobs.md`](jobs.md) § 4.3 |
| the install of its environment a run entered | the opener, which reads the prefix's manifest as it starts. The run script records it in `started.json`, and never stops on it | [`jobs.md`](jobs.md) §§ 4, 4.1, 5.1; [`envs.md`](envs.md) § 4.3 |
| how a parser's status ends: the run's result and its reason | `parsing.ended`, the one tail every parser's status ends by | [`translation.md`](translation.md) § 13.2 |
| the standard form `form/nodes` built from what a read found | `parsing.nodes`, the one builder every parser's read gives it by, each name by the form's declaration in `artifacts.toml` | [`translation.md`](translation.md) § 13.2 |
| an engine whose input is a program telling its parser what it did | `femkit/programs/engines/reporting.py`, the one writer and reader of `messages.jsonl` | [`translation.md`](translation.md) § 12.4; [`core.md`](core.md) § 6 |
| an engine whose input is a program: the case reaching it, and its program | the case's tables, `tables.toml`, a file of the form, and femkit's program package, with the engine's library and one module for each formulation | [`translation.md`](translation.md) §§ 12, 14.3 |
| the key a value is reported as used under | `parsing.used`, `section :: keyword`, and its inverse `parsing.section_and_keyword` | [`translation.md`](translation.md) § 13.4 |
| a fingerprint: of a file, of bytes, of a value | `persist.sha256`, `persist.digest` and `persist.canonical_sha256`, and in a program a run carries, the documents module's copy | [`core.md`](core.md) § 4 |
| what a stage is made from, and why it is made anew | `workflow/identity.py`, one rule for every kind: the stage's record, each part by its own fingerprint and name. Its stage ID is the record's SHA-256 | [`workflow.md`](workflow.md) §§ 3–4; [ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md) |
| a case matched against an engine's map | the match, in `models`: one report for each case and engine | [`models.md`](models.md) §§ 6.2, 6.3, 7 |
| a stage held back, and why | prep alone writes it, in the study's `computed/<study>/held_back.json`, by `workflow/held_back.py`, its one model, writer and reader. The opened run folder reads it for a stage's state, and `case show` for a stage no folder holds | [`workflow.md`](workflow.md) § 6 |
| what a stage's lines became, said beside it | `identity.outcomes`, from its record alone: each line its engine lacks. `identity.outcomes_said` says them in words, for `case show` and for a stage's card in `study flow` and on the page | [`translation.md`](translation.md) § 5; [`models.md`](models.md) § 10.1 |
| the engines that can solve a held-back solve's case | `workflow/graph.py`'s `elsewhere`, the study's `solvers` whose map takes every line of the case (`inputs.takes_every_line`), found at prep and kept in the held-back record | [`jobs.md`](jobs.md) § 5.5 |
| the engine a command names | the one request field, `models.requests.engine` | [`models.md`](models.md) § 11.1 |
| a value varying in space | a field's formula, by `Units.formula`, or data, a file of the one store, read by its reader, `store.read` | [`core.md`](core.md) § 11.1; [`models.md`](models.md) § 3 |
| a standard form turned into another | an output translator of the project's, `translators/<t>/`. Its declaration, its schema, its check and the chain from `form/nodes` are `models/translators.py`'s. Its script's `translate(source)` is run by `programs/runners/translating.py`. An engine's output reaches the first form, `form/nodes`, through its parser's read alone (above) | [`workflow.md`](workflow.md) § 2.4 |
| a row of an engine's map proven on a machine | `formulation verify` and `formulation record` | [`models.md`](models.md) §§ 4.3, 6.3 |
| a study's results shown, and two engines' solves compared | `result show` and `result compare`, in the machine's run folder (`--machine`), each reading a case's observables by one reader, `results/readings.py`, which also pairs two engines' runs of one case | [`models.md`](models.md) §§ 10.1, 11.1 |
| two files of the one store compared | `programs/compare.py`, the one comparison, on the plain data the store's reader gives. `result compare` calls it, and converts once into the shown unit by `Units.between` | [`models.md`](models.md) § 11.1; [`core.md`](core.md) § 11 |
| what a case's stages read and were prepared with, shown | `case show` | [`workflow.md`](workflow.md) |
| the page talking to the server | `frontend/src/kernel/client.ts` alone, the server's grammar received as data | [`web.md`](web.md) §§ 8.1, 9.1 |
| the page never a blank window | `main.tsx`'s one answer to `vite:preloadError`, and the shell's `shell/Recover.tsx` | [`web.md`](web.md) § 9.1 |
| a file's text shown and edited on the page | `elements/TextEditor.tsx`, on CodeMirror 6, with `kernel/editor.ts`'s `languageOf` and `kernel/toml.ts`'s `keyAt` | [`web.md`](web.md) §§ 8.3, 9.2 |
| a sentence drawn, each value from the data and femkit's own backticks as code, and a style applied | `kernel/sentence.ts`, and `kernel/styles.ts`'s `adopt` | [`web.md`](web.md) §§ 9.1, 9.2, 5 |
| what a shown plan's findings are about, marked on the diagrams | `kernel/marks.ts` | [`web.md`](web.md) § 2.4 |
| an action on the page | the action machine, declared in the page declaration and run by `kernel/action.ts`, with `kernel/flows.ts` for its dialogs | [`web.md`](web.md) § 9.1 |
| the page's context, workspace and selection, and their address | `kernel/state.ts` | [`web.md`](web.md) § 9.1 |
| what the page holds while it is open | a store of the one kernel primitive, `kernel/store.ts` | [`web.md`](web.md) § 9.1 |
| a key the page answers | the declaration's `shortcuts`, bound by `kernel/keys.ts` | [`web.md`](web.md) §§ 8.1, 9.1 |
| a context's choices, and a document's address in the viewer | `kernel/choices.ts`, and `kernel/documents.ts` | [`web.md`](web.md) §§ 8.1, 2.3 |
| the scheme chosen, and the notifications kept | `kernel/scheme.ts`, and `kernel/notify.ts` | [`web.md`](web.md) §§ 10.2, 9.2 |
| a value written as TOML text on the page | `kernel/toml.ts`'s `write` | [`web.md`](web.md) § 8.3 |
| what the bundle carries before any token | `frontend/src/generated/bundle.json`, written by `schema docs` | [`web.md`](web.md) § 8.1 |
| something the page shows | the element of its vocabulary model | [`web.md`](web.md) § 9.2 |
| a sentence the page says of a wire or a help it draws | the declaration's `sentences`, picked by `kernel/declared.ts`'s `sentence` | [`web.md`](web.md) § 8.1 |
| what a card says | its node's words, built by the operation that draws the graph from the two views, femkit's own words from `stages.toml`'s `[shown]`. The page draws them and adds nothing | [`web.md`](web.md) § 7.6; [`workflow.md`](workflow.md) § 2.1 |
| a design value: colour, space, type, motion | `femkit/data/web/theme.toml`, through the one theme model and its one writer | [`web.md`](web.md) §§ 10.1, 10.3 |
| the page's theme the person chooses | their `<config>/theme.toml`, laid over the shipped one key by key, with `config theme` and `kernel/theme.ts`'s `wear` | [`web.md`](web.md) § 10.3; [`config.md`](config.md) § 3.3 |
| femkit's defaults, written for the person to copy | `config init`, by the one writer of such a file, `persist.commented_text` | [`config.md`](config.md) §§ 3.2, 3.3 |
| the page's workspaces, context, icons, colours, canvas, schemes, address forms, controls, words and keys | `femkit/data/web/page.toml`, checked when it loads | [`web.md`](web.md) § 8.1 |
| a sentence femkit says of its own | its table of words: `commandline.toml`, a state's table, `where.toml`, `jobs/files.toml` (the run script's stops, `[stops]`, and the lines a job ends with, `[next]` and `[closing]`), `stages.toml`'s `[shown]` (a card's own words), `reports.toml` (each operation's own report lines and its columns' help) and `page.toml` (the page). The message renderer fills each, except the run script's stops, which the shell fills as the run goes ([`jobs.md`](jobs.md) § 4) | [`core.md`](core.md) §§ 2.1, 7, 12; [`jobs.md`](jobs.md) §§ 1.2, 4; [`web.md`](web.md) §§ 7.6, 7.7 |
| the command groups | `femkit/data/groups.toml`, read by `catalogue.groups` | [`api.md`](api.md) § 6; [`web.md`](web.md) § 8.1 |
| the command line's own words | `femkit/data/commandline.toml`, read by `core/commandline.py`'s `CommandLine` | [`api.md`](api.md) §§ 2, 4 |
| a help, a field's or a declared key's | `schema.help_text`, the one builder | [`core.md`](core.md) § 2 |
| where the person reads more | `schema.pointer`, a file's head by `persist.head`, and a field's own section by `help.explained` | [`core.md`](core.md) §§ 2, 4; [`projects.md`](projects.md) § 7; [`web.md`](web.md) § 7.1 |
| a verb or a state machine's binding found by its name | `actions.provide` and `states.provide` at femkit's start, then `actions.verb` and `states.bindings` | [`api.md`](api.md) § 6; [`core.md`](core.md) § 7 |
| which surface offers an operation | its `surfaces`, read by `registry.offered` | [`api.md`](api.md) § 2 |
| a file the server loads before it serves | `server/startup.register` | [`web.md`](web.md) § 4 |
| the web server's log | one writer in `server/`, every line in one shape | [`web.md`](web.md) § 4 |
| a file generated from femkit's declarations | `reference.py`, by `schema docs`, which `env bootstrap`, `web build` and the commands that serve or test the page run within their own. The install script's data is written by `envs/control.py`'s `script_data`, and the basic tier's start holds it current | [`definitions.md`](definitions.md) § 2.3; [`envs.md`](envs.md) § 8 |
| the page built from its source | `web build`, in `server/build.py`, which the commands that serve or test the page run where it is missing or older than its sources | [`web.md`](web.md) § 3 |
| an operation run within another's | one step of the outer plan, holding the inner plan, shown under it | [`api.md`](api.md) §§ 2, 3 |
| a fact held in a second place | one of three kinds of copy, and no other (below) | this section |
| a design value read by the page's code | `kernel/tokens.ts`'s `measure` | [`web.md`](web.md) § 10.1 |
| a colour by a word of the page declaration | the element's `data-<attribute>`, bound to its token in `tokens.css` by `page.bindings` | [`web.md`](web.md) § 10.1 |
| a workspace's or a panel's document | `kernel/document.ts` | [`web.md`](web.md) § 9.1 |
| the operations running, and their progress | `kernel/runs.ts` | [`web.md`](web.md) § 9.1 |

**The copies femkit allows** are of three kinds, and no other. Any other
second home is a defect, fixed where it is found. Each copy below is named
with its reason and its check.

- **Snapshots, frozen by rule.** A run reads what it was prepared with,
  never what changed since. The snapshots are:
  - the machine's record's copy of the activation;
  - prep's copy of the machine's record;
  - each run's copies of its request and `prepared.json`;
  - a case's values in `case.json`, a stage's record and its documents.

  Each is held by the SHA-256 recorded with it (§ 5.1).

  `finished.json` is a snapshot too: the one reader's answer of whether a
  run finished, recorded in the run at its end ([`jobs.md`](jobs.md)
  § 5.2).
  - Its reason: `job.sh` enters no environment and runs no Python, so it
    reads the answer rather than asking the reader. The facts of
    `run.toml`'s rule 1 never change once a run ended, so the answer never
    goes stale.
  - Its check: a basic test holds the reader's answers to `run.toml`'s
    rule 1 over the same fixtures.
- **Generated files, from one source.** Their readers cannot read the
  source: a shell before Python runs, a person reading documents, a
  browser, the person's own editor, and a script run by hand outside
  femkit. Each is written by its one generator, and is never the project's
  data. The generated files are:
  - `scripts/install-env-data.sh`;
  - the format pages, `docs/formats/`;
  - the page's generated inputs, its tokens among them;
  - the built page;
  - in a project, `.femkit/python/`: a copy of femkit's module every
    script imports, beside a stub generated from the list of the names
    under `defs`, and a copy of each module of femkit's a script may
    import, with every module its chain reaches and those every program
    has. `project stubs` writes them again on each run of it
    ([`translation.md`](translation.md) §§ 9, 10).

  Git keeps them as follows:
  - **Git keeps only what is read before femkit can write it:** the
    install script's data, which the basic tier's start holds current
    ([`testing.md`](testing.md) § 2.1).
  - **The rest is never kept in git.** It changes whenever its source
    does, and is never lost: its command writes it again where it is used.
    `env bootstrap` writes the format pages and the page's generated
    inputs on every machine the install script sets up. The commands that
    build, serve or test the page write them again wherever they differ,
    and build the page where it is missing or older than its sources
    ([`envs.md`](envs.md) § 7.3; [`web.md`](web.md) § 3).
    [ADR 0009](../decisions/0009-web-front-end.md) decision 3 records this
    decision.
  - **Not copies, so kept in git**, though a command writes or checks
    part of each:
    - `frontend/package-lock.json`, the versions `web build --relock`
      chose, a decision;
    - the manual's chapters, whose prose is the person's, though
      `tools/manual.py` writes femkit's output back into their examples.
- **What an engine needs to run on its own.** A program a run carries
  imports nothing of femkit's. So femkit's travelling zip carries the
  programs a run carries, with every module their chains reach and those
  beside every program, and the documents module's copy of the file
  fingerprint. Such a program codes some rules again, or repeats some
  names, each below with its check:
  - **The one reader of "finished"** codes `run.toml`'s rule 1 itself, on
    the standard library and the zip's own modules, and travels in the zip
    ([`jobs.md`](jobs.md) § 5.2). The same basic test holds it to rule 1,
    as a test holds the install script's judge to its table,
    `control.toml` ([`core.md`](core.md) § 7).
  - **The run of sets' program**, `programs/stages/sets.py`, codes
    `set.toml`'s rows itself, so a run of sets takes over and closes its
    sets with no femkit ([`jobs.md`](jobs.md) § 5.6). A basic test holds
    its word for a set to the table's over the same records.
  - **The status of a loop the engine runs**, in
    `programs/engines/parsing.py`, codes the same rows again from each
    set's run-status record, so the run's check names a set short of done
    in a run of sets' words ([`translation.md`](translation.md) § 13.4). A
    basic test holds the run door's word for each set of such a run to the
    set the check names.
  - **The stage programs' install document** names a prefix's manifest's
    install fingerprint, lock's SHA-256 and version itself, by the
    manifest's own names (`documents.py`, `install`). The opener reads the
    manifest by them, with the standard library alone, since a run cannot
    import the envs domain ([`jobs.md`](jobs.md) § 4.1). A basic test
    holds its reading to the envs domain's model of the manifest over the
    same file.
  - **femkit's library for NGSolve reads a mesh** by the name its file is
    linked under, from one table, `MESH_READERS`. Its keys repeat the file
    names `artifacts.toml` declares for Netgen's mesh and Gmsh's, since a
    run cannot read the definitions ([`translation.md`](translation.md)
    § 14.3). The engine tier's NGSolve runs hold it: each reads its mesh by
    that table.
  - **femkit's library for NGSolve names each call that takes your own
    options**, `space`, `bilinearform`, `linearform` and `inverse`,
    repeating `engine.toml`'s `[calls]`, since a run cannot read the
    definitions ([`translation.md`](translation.md) § 12.1). Its check:
    the library refuses your own options for a call it does not name. So a
    call `engine.toml` names that the library lacks stops the solve that
    states it, and is never left out.

### 5.1 Every fingerprint: where it is made, kept and checked

This is a map, for the person's reading. Each rule lives in the contract
its row links to, and only there, which also says whether it is built. A
fingerprint is a SHA-256: of a file, of bytes, or of a value (the row "a
fingerprint" above). Each one guards one thing alone, and never holds
another's
([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).

In the picture, a solid arrow is a command writing a record. A dashed
arrow is a record checked by a command, and says what a difference does.

```mermaid
flowchart LR
    subgraph C["what the person does, in order"]
        direction TB
        EI["env install,<br/>env validate"]
        PR["job probe --write"]
        PD["project demos"]
        PC["project check"]
        SP["study prep"]
        OP["a run's start, by job launch<br/>or bash job.sh: the opener"]
        RN["the run's check"]
        CS["case show"]
    end
    subgraph K["the records, and where each lies"]
        direction TB
        MF[("manifest.json, checks.json<br/>in the environment")]
        MR[("machine.toml<br/>the machine's record")]
        PL[("demo.json, shipped.json<br/>beside the copy")]
        MT[("a table's sha256<br/>in its material.toml")]
        KV[("definitions.nc<br/>computed/&lt;study&gt;/")]
        CJ[("case.json<br/>cases/&lt;study&gt;/&lt;id&gt;/")]
        SJ[("stage.json, the record<br/>the stage's folder")]
        PJ[("prepared.json<br/>the stage's folder")]
        RJ[("started.json, prepared.json,<br/>shared.json, outputs.json — each run")]
    end
    EI --> MF
    PR --> MR
    PD --> PL
    SP --> KV
    SP --> CJ
    SP --> SJ
    SP --> PJ
    OP --> RJ
    RN --> RJ
    MF -.->|"its state, as env list says it"| PR
    MF -.->|"outdated or unchecked:<br/>model_prep refused"| SP
    MF -.->|"three of its keys read:<br/>the install, recorded, never compared"| OP
    MR -.->|"not installed or not ready there:<br/>a warning"| SP
    PL -.->|"changed or out of date:<br/>replaced only when asked"| PD
    MT -.->|"the table changed:<br/>a finding"| PC
    KV -.->|"the definitions changed:<br/>computed again"| SP
    CJ -.->|"another ID: a new case"| SP
    SJ -.->|"another ID:<br/>a new stage, a new folder"| SP
    PJ -.->|"a file changed since, by hand or not:<br/>the run refused, prepared-changed"| OP
    RJ -.->|"a file taken from changed:<br/>the run refused, shares-changed"| OP
    RJ -.->|"what the run ran"| CS
```

| what it guards | made by, and kept in | checked by | where it differs | the rule |
|---|---|---|---|---|
| a source archive an environment builds from | its definition's `[[sources]]`, as `sha256` | `env install`, as it downloads it, and before it uses a cached copy | the download is not kept, and the step fails | [`envs.md`](envs.md) § 4.1 |
| what an environment installs: its packages, sources and builds | `env install`, in the environment's `.femkit/manifest.json` | every read of the environment's state: `env list`, `doctor`, and each command that starts a program in it, as `study prep` starts `model_prep` | `outdated`: that program is refused | [`envs.md`](envs.md) §§ 6.1, 2.1 |
| an environment's checks, as its definition declares them | `env validate`, in `.femkit/checks.json` | the same reads | `unchecked`: the same | [`envs.md`](envs.md) §§ 6.1, 2.1 |
| what a machine has installed: the facts each environment's state is observed from, never the state, and its install fingerprint, kept for the person and never compared | `job probe --write`, in the machine's record, from `env list` | `study prep` observes the state from those facts | a warning, never a refusal | [`jobs.md`](jobs.md) § 9 |
| a proof of a row of an engine's map: everything it rests on, the environment's install fingerprint among them | `formulation record`, in the environment's `.femkit/proofs.json` | `formulation record`, against the rows it records | the row is left unproven | [`models.md`](models.md) § 6.3 |
| a copy femkit placed from its shipped data: a demo, the materials library's first copy | `project demos`, in the demo's `.femkit/demo.json`. For the library, the first `project new` or `project demos` that finds none, in `materials/.femkit/shipped.json`. Each holds the digest of femkit's files it came from, and each placed file's SHA-256 | each read of a demo's state: `project list`, the page and `project demos`' plan; `formulation verify` too, not built yet (plan § 4, T). For the library, `project check` | `changed` or `out_of_date`, replaced only when asked | [`projects.md`](projects.md) § 7; [`materials.md`](materials.md) § 4 |
| a material's table | the importer, or the person who pastes it, in the material's `material.toml`, as `sha256` | `project check` | a finding, `digest-differs` | [`materials.md`](materials.md) § 3 |
| what a study's computed definitions rest on: the study, `definitions.py`, the `[definitions]` table | `study prep`, in `computed/<study>/definitions.nc`, compared by its `kept_digest`. The environment's install fingerprint is written beside them for the person, and never compared | every reader before it uses them: `study prep`, `study flow`, `case list`, `study list`, a save's impact | computed again by `study prep`, which the others wait for | [`models.md`](models.md) § 3 |
| a case | `study prep`, in `cases/<study>/<id>/case.json`. Its ID is the SHA-256 of that file's canonical JSON | `study prep`, to know a case it wrote already | a new case | [`models.md`](models.md) § 5.3 |
| what a stage is made from: each part it depends on, by its name, never where it runs | `study prep`, in the stage's record, `stage.json`. Its fingerprint, with the record's shape number, is the stage ID, and names its folder | `study prep` and the graph form each stage ID and look for its folder. A save's impact compares the old and the new | a new stage, in a new folder, and the old one stays | [`workflow.md`](workflow.md) |
| what a stage folder was prepared with: its request, its inputs, its run script, and the travelling zip of femkit's programs | `study prep`, each file's SHA-256 in the folder's `prepared.json`, written last | the opener, as it copies them into the run, and every reader of the folder | a file changed since prep: the run is refused, `prepared-changed`, naming the file, and the next step is prep again | [`jobs.md`](jobs.md) §§ 3, 4.1 |
| the install of its environment a run entered: the install fingerprint and the lock's SHA-256 | the opener, as the run starts, from the prefix's manifest. The run script records them in the run's `started.json` | nothing: kept for the person, never compared | — | [`jobs.md`](jobs.md) §§ 4, 5.1 |
| what a run ran | the opener, as the run starts, copies the folder's `prepared.json` into it | `case show`, for a stage whose newest run finished, and the stage's state | its folder's zip and run script refreshed by prep since: `refreshed` | [`jobs.md`](jobs.md); [`workflow.md`](workflow.md) |
| what one stage hands another | the run's check, in `outputs.json`: each output's SHA-256. The opener, in the reading run's `shared.json`: the run each file was taken from, and its SHA-256 there | the opener, before the reading run goes | the run is refused, `shares-changed` | [`jobs.md`](jobs.md) § 4.1 |

Beside the workflow, femkit guards its own working the same way:

| what it guards | made by, and kept in | checked by | where it differs | the rule |
|---|---|---|---|---|
| the plan the person saw | the plan's SHA-256, `Plan.digest`, which the page holds with its apply | the page's apply, which plans the request again | refused, `plan-differs`, and nothing is written | [`api.md`](api.md) § 3 |
| a file the page's editor opened | its SHA-256 when the page opened it, in `project save`'s request | `project save` | refused, `file-changed`, and nothing is written | [`projects.md`](projects.md) § 7 |
| a file uploaded from the page | its size and SHA-256, in `project upload`'s plan | `project upload`, as the file arrives | refused, `upload-differs`, and nothing is written | [`projects.md`](projects.md) § 7 |
| the built page | `web build`, in `static/build.json`: the SHA-256 over its declared sources, the generated inputs among them | the commands that serve or test the page, in their plan, the generated inputs taken as `schema docs` gives them now | the page is built again before the server starts or the tests run | [`web.md`](web.md) § 3 |
| the page's declaration and schemas the bundle was built from | `schema docs`, in the bundle. The server answers its own with `GET /api/page` | the page, when it loads | the page says it is newer than its server, with the step that restarts it | [`web.md`](web.md) §§ 8.1, 9.1 |
| a default file `config init` writes for the person to copy | `config init`, against the text it would write now | `config init` | `rewritten`, else `kept` | [`config.md`](config.md) § 3.2 |
| the code a test result is about | the test runner, `tools/testrun.py`, in each run's log: the digest of every file git keeps | `testrun.py status` | the count is said to be of other code | [`testing.md`](testing.md) § 4.5 |
| the control environment | the install script, in `<prefix of femkit>/.femkit/control.sha256`: the SHA-256 of `channels.txt` then `control.txt` | the install script, and `doctor` | `outdated`: the install script rebuilds it | [`envs.md`](envs.md) § 2.4 |

## 6. Adding a piece — what it takes, and nothing more

Each piece is made of declarations and the one ways above. Each entry below
lists what a piece takes, and says what is never written by hand for it.

- **An operation**:
  - its `Verb`, with the manual's chapter that explains it, and its request
    model, in `<domain>/requests.py`;
  - the operation in its domain, with `@operation`;
  - its result model, with its `report`;
  - its next steps, from its subjects' tables.

  It needs no command-line or page code: both are generic
  ([`api.md`](api.md) § 2).
- **A state machine**:
  - its table in `femkit/data/states/`: states, rules, actions, `[tasks]`
    and `[does]`, `[refuses]` where a state says its own refusal, and
    `[shows]` where it is drawn;
  - its `Binding`, naming the facts code gathers ([`core.md`](core.md) § 7);
  - its module, as a line of the registry's `MACHINES`
    ([`api.md`](api.md) § 6).

  No state is compared as text, and no remedy is written beside it.
- **A part kind or an object type**:
  - its schema model;
  - its row in the layout: folder, file, section and rank
    ([`projects.md`](projects.md) § 4);
  - its icon in `page.toml`.

  No order or kind is named in code.
- **A stage kind, or a tool: a mesher, a converter**:
  - its declaration in `femkit/data/` ([`definitions.md`](definitions.md)
    § 1; [`workflow.md`](workflow.md)). A tool's one declaration states what
    it reads, what it writes, its program and its check. A kind's states
    its phase, its `per` and the section it is made from, whose look its
    cards wear;
  - its row in the run layer's table, `femkit/data/jobs/tools.toml`: where
    its tool runs, and for a kind the study's table its resources come from
    and whether it runs one process ([`jobs.md`](jobs.md) § 1.3);
  - its program under `femkit/programs/`, an entry of `programs.toml` by its
    path with the modules it runs with, and its documents' kind;
  - a new artifact type in `artifacts.toml`, with its words. Its category,
    the name before its `/`, gives its colour on the page, and a new
    category adds its colour to `page.toml` ([`web.md`](web.md) § 8.1);
  - a stage kind's icon in `page.toml`, which refuses to load without it.

  No branch is written for a kind or a tool, and no job or count is named
  in code.
- **An engine, or a formulation, a key, a choice, a section, a mesher or a
  converter of one**: the files [`translation.md`](translation.md) § 11
  lists, the one list of what each brings. For an engine whose input is a
  program, the main loop, the tables' layout, the reading pass, the status
  and the read are femkit's already
  ([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
  decision 5; [`translation.md`](translation.md) § 12).

  No module outside the engine's package learns the engine's formats, no
  page file changes, and nothing branches on its name. A route adds no
  stage kind of its own, unless it needs a stage that no kind realises.
  Then that stage's kind is added, as above.
- **A validation** (not built yet, plan § 4, H):
  - its one declaration in `femkit/data/validations/`, naming the kind it
    looks at, what it compares, femkit's words for it, and its tools, one
    for each artifact type it reads that differs between routes, each
    tool's program an entry of `programs.toml` by its path;
  - a row for each tool in the run layer's table
    ([`validation.md`](validation.md) § 2).

  It adds no stage kind, artifact type or page file: the `validate` kind,
  the notices' type and their card are one for every validation. No branch
  is written on its name.
- **A function a field's formula may call**:
  - its row in `units.toml`'s `[functions]`: its name, its arguments, and
    how a dimension passes through it ([`core.md`](core.md) § 11.1);
  - each engine's spelling of it in its syntax table, written once it is
    measured against the formula's values at given points
    ([`translation.md`](translation.md) § 14.5).
- **An output translator** is engine-neutral. It takes:
  - its declaration: the standard forms it takes, and the one it gives,
    declared there by its row ([`workflow.md`](workflow.md) §§ 2.2, 2.4);
  - its row in the run layer's table of where each tool runs
    ([`jobs.md`](jobs.md) § 1.3);
  - its script, a file of the person's Python (below), in
    `femkit/data/translators/` or the project. Its one function's
    signature, `translate(source)`, and its return, an xarray Dataset in the
    form it gives, are declared once, and told to the one static reader and
    the one check. The person's own translator is a part that the translate
    kind brings.

  It has no program or check of its own ([`workflow.md`](workflow.md)
  § 2.4).
- **A standard form**: its one row, an artifact type's, with its `form`
  ([`workflow.md`](workflow.md) § 2.2). For a form a translator gives,
  femkit's or the project's, that row lies under `gives` in the
  translator's `translator.toml`, and nowhere else. `artifacts.toml` keeps
  those no translator gives, `form/nodes`. The one check holds a parser's
  read and a translator's return to its `form`.
- **A group of operations** (a new first word of a command): its row in
  `femkit/data/groups.toml`, with its title, sentence, manual chapter, icon
  and accent token, placed in the order of work ([`api.md`](api.md) § 6;
  [`web.md`](web.md) § 8.1). `schema check` refuses an operation of no group,
  and a group of no operation.
- **A program femkit runs in an environment**, an environment's check
  among them: its entry in `programs.toml`, with the modules it runs with.
  An operation that starts it starts it through `envs/inside.py`. A stage
  that runs it runs it by its run script, from the travelling zip
  ([`envs.md`](envs.md) § 5; [`jobs.md`](jobs.md)).
- **A file of the person's Python**:
  - its part kind's row in the layout, naming the file by its fixed name
    ([`projects.md`](projects.md) § 4);
  - its program in `programs/runners/`, declared with its time limit in
    `programs.toml`: by its name for one an operation starts, and by its
    path for one a run carries. Each runs the script by the one way, the
    runners' shared module, `programs/runners/binding.py`, using what it
    needs of it:
    - the values it reads, bound;
    - the project's modules, on Python's path;
    - the script, loaded;
    - for the observe and translate programs, the standard forms handed by
      type, each call within its time limit, and what a call raised, said
      as what ended any program's work, `documents.ended`.

    The definitions' program says what a definition's function or the
    script's import raised in its own finding, at its line;
  - where it runs: its row in the run layer's table, the definitions'
    program's among them ([`jobs.md`](jobs.md) § 1.3);
  - the signature its functions must have, and the modules it may import,
    handed to the one static reader;
  - what each function returns, a typed value, held by the one check and
    kept by the one writer of typed values (§ 5).

  There is no second runner, reader, check or store.
- **An environment**: its definition, `femkit/data/environments/<name>.toml`:
  its packages, its own `[toolchain]` where it builds, its sources, builds
  and checks, each check with its `timeout` and reason, and each a program
  of `programs.toml` that proves the environment's own tools
  ([`envs.md`](envs.md) §§ 3, 6.2). An engine's adds its engine package. No
  code names it: the catalogue, the state machine, the install's steps and the
  checks are the same for every environment.
- **A package manager kind**: its file, `femkit/data/managers/<kind>.toml`,
  every command and answer declared ([`envs.md`](envs.md) § 3.8), then
  `schema docs`, which writes what the install script reads of it. No line
  of Python or shell names it.
- **A scheduler kind**: its file in `femkit/data/schedulers/`
  ([`definitions.md`](definitions.md) § 6), and its module where it needs
  one. No branch is written on its name.
- **A setting**: its field on `UserConfig`, with its declaration of `ask`,
  `propose` and `empty` ([`config.md`](config.md) § 3.1). Its steps come
  from `config/settings.py`.
- **A page workspace, panel or group**: its entry in `page.toml`. A view
  only arranges elements ([`web.md`](web.md) §§ 8.1, 9.3).
- **A page element**: one component that renders one vocabulary model, its
  sheet using tokens alone ([`web.md`](web.md) § 9.2).
- **A design value**: a token in `theme.toml`, then `schema docs`. It is
  never a number or a colour in a stylesheet or the page's code
  ([`web.md`](web.md) § 10.1).

## 7. The chain

This section tells how the person's files and settings become run folders,
and what reads what on the way. It is the one telling of the chain:
`design.md`'s two layers, [`models.md`](models.md) § 1,
[`workflow.md`](workflow.md) § 1, [`web.md`](web.md) § 2.4 and the plan's
§ 2 point here. Each step's rules live in the contract its row names.

### 7.1 Two layers

Everything femkit holds lies in one of two layers
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)).
This section is their one overview: what each layer holds, the one rule
between them, and one study told through both. Each object's rules live in
the contract its row names.

#### The design layer — what a case is

It is decided by the person's files and the engine they choose, and by
nothing else.

| object | what it is | made from | owner |
|---|---|---|---|
| project | the person's parts: components, materials, physics, mesh recipes, studies, output translators, observables, definitions | the person's files | [`projects.md`](projects.md), [`models.md`](models.md) |
| study | what is computed: its steps, and its axes, each a key and its values | its file | [`models.md`](models.md) § 5 |
| case | one point of the axes that change what the geometry or the mesh is handed, with its **loop**: the sets of every other axis's values. It is named by its content, and is engine-neutral | the study and the parts it names | [`models.md`](models.md) § 5.3 |
| route | the stage kinds an engine chains, in order: geometry, mesh, a conversion where the engine needs one, solve, read; then each translate stage a part reading the study needs, and observe | the engine's declaration, and, for the translates, the chain of types from `form/nodes` | [`translation.md`](translation.md); [`definitions.md`](definitions.md) § 4; [`workflow.md`](workflow.md) § 2.4 |
| stage | one step of one case for one engine: its kind, the stages it takes from, the documents it is handed, and its **record**, what it is made from, whose hash is its stage ID. The geometry is shared by every engine. A validation's stage, where the study's card chooses it, takes from the stage it looks at, and nothing takes from it (not built yet, plan § 4, H) | the case, the route and the stages it takes from; for a validation's, the stage it looks at and its validation's tool | [`workflow.md`](workflow.md) § 4; [`validation.md`](validation.md) § 3 |

#### The run layer — how it runs

It is decided by the person's settings, the machine and the environments.
Each of its objects is made from a design-layer object and run facts.

| object | what it is | made from | owner |
|---|---|---|---|
| the tool table | where each tool runs: a family of environments by its name, or `engine`, the family of the engine prepared for | femkit's one table | [`jobs.md`](jobs.md) § 1.3 |
| machine | the facts of one machine: its scheduler, its node groups, its environments. It is set once for a run folder | its record | [`jobs.md`](jobs.md) § 9 |
| run folder | one study's runs on one machine. An invocation reads it through one object, the opened run folder: its stage and job folders found by the layout's forms, each record and run read once, and each state held once observed | the study and the machine | [`jobs.md`](jobs.md) § 1 |
| the stage placed | a stage on one machine: the stage, the environment its job uses of its tool's family, and its folder in the machine's run folder (`jobs.writing.Placed`). The stage holds neither | a stage, its job's stages, the machine, the tool table and the study's resources | [`jobs.md`](jobs.md) §§ 1, 1.3 |
| stage folder | a stage prepared to run: its request names its environment and its resources | the stage placed, and the study's resources | [`jobs.md`](jobs.md) §§ 2–3 |
| job | what is launched: the geometry job, holding every geometry stage, and one job for each case and engine, holding that case's other stages in order. Its request holds the resources, and `job.sh` runs it, with or without femkit | a case (or the study's geometries), the machine and the study's resources | [`jobs.md`](jobs.md) §§ 1.2, 4.2 |
| run | one start of a stage folder, `run-NNN`, and its records | a stage folder and its start | [`jobs.md`](jobs.md) §§ 4–5.2 |
| states | a stage's state and a job's, each from its table, read off the runs' records | the runs | [`jobs.md`](jobs.md) § 5.5 |

#### The one rule: the run layer reads the design layer, never the reverse

In the picture, a solid arrow runs inside a layer, from an object to the next
one in the chain. The dashed arrow is where the layers meet: the run layer
reads a stage, and never writes it.

```mermaid
flowchart LR
    subgraph DL["the design layer"]
        direction LR
        P["project"] --> S["study"] --> C["case"] --> ST["stage<br/>its record gives its ID"]
        R["the engine's route"] --> ST
    end
    subgraph RL["the run layer"]
        direction LR
        TT["tool table"] --> SF["stage folder"]
        M["machine"] --> SF
        RS["resources"] --> SF
        SF --> RU["run"] --> SS["state"]
        SF --> J["job<br/>its stage folders, in order"]
    end
    ST -.->|"read, never written"| SF
```

- **A run fact** is any of these:
  - an environment, a machine, a job or a script;
  - a process count, threads, GPUs, a wall, memory or a queue;
  - a path of femkit's code;
  - femkit's own time limits.

  No design-layer object holds one, and no stage's record is made from one.
- So a run fact never makes a stage anew, and never changes a case or its
  ID. A design fact makes anew exactly the stages made from it, and those
  that take from them.
- A second machine is a second run folder with the same stages, each with
  the same record. Another environment holding a tool changes no stage.
- The packages a project's scripts need are one list of the person's that
  names no environment. The run layer delivers them
  ([`models.md`](models.md) § 2).

#### The rule in the packages

The design layer's packages are `projects`, `materials`, `geometry`,
`models` and `workflow`. The run layer's is `jobs`. In § 1's order `jobs`
comes after them: it imports them, and none of them imports it.

```mermaid
flowchart BT
    U["results, server and the surfaces,<br/>which read both layers"] -->|imports| J["the run layer: jobs"]
    J -->|"imports, and is imported by none of them"| D["the design layer:<br/>projects, materials, geometry, models, workflow"]
```

Where the two layers meet, each situation has one answer:

| where they meet | the answer | example |
|---|---|---|
| a command that reads both layers | it lives in `jobs`, or a package after it, and calls the design layer | `study prep` derives the stages in `workflow` and writes their folders in `jobs`. `study flow`, `case show`, a stage's state and a save's impact read runs, so they lie in `jobs`. `result show` reads them too, and lies in `results`, after `jobs` |
| a type the person's files declare, which the run layer reads | the design layer's schema owns it | `[solve.resources] ranks = 4` is the study schema's type, in `models`. `jobs` reads it to write a job's request |
| a name made from a case | the design layer owns it | `size-0.05m`, a case's label, is the models domain's. `jobs` names the job folder `size-0.05m-elmer` from it |
| a design package that must say a run fact | the registry hands it the run layer's answer (`registry.py`, the one place that binds modules across domains). It never imports `jobs`, and never reads the run layer's table itself | `project remove` refuses while a job runs in the project's folder: `projects` asks, and `jobs` answers. `project check` says what `observe.py` may import where the run layer's table runs it: the check frame asks, and `jobs` answers |

So the design layer works with no run layer: the person's files, the
flowchart, the check and the cases need no machine and no job. And the run
layer can change, a scheduler or a cluster added, without touching it.

#### One study through both layers

The Laplace square's study has two axes. The mesh size, `0.1`, `0.05` and
`0.025` m, is handed to the mesh. The bias on the right side, `1` and `2` V,
is handed only to the solve. The study is prepared for Elmer and for
NGSolve, on the workstation and on a cluster.

**The design layer.** The mesh size makes three cases, `size-0.1m`,
`size-0.05m` and `size-0.025m`. The bias makes each case's loop, two sets,
1 V and 2 V. So the study has one geometry, three meshes for each engine,
and one solve for each case and engine, holding both biases. Each case's
stages:

```mermaid
flowchart LR
    G["geometry<br/>one, shared by every case and engine"]
    subgraph E["Elmer, for each of the 3 cases"]
        direction LR
        EM["mesh"] --> EC["convert"] --> ES["solve<br/>2 sets"] --> ER["read"] --> EO["observe"]
    end
    subgraph N["NGSolve, for each of the 3 cases"]
        direction LR
        NM["mesh"] --> NS["solve<br/>2 sets"] --> NR["read"] --> NO["observe"]
    end
    G --> EM
    G --> NM
```

**The run layer, the workstation's run folder.** Each job lists its stages
in order, each in the environment its tool runs in:

| job | its stages |
|---|---|
| `geometry` | the one geometry stage, in `gmsh` |
| `size-0.1m-elmer`, and one for each other case | mesh (`gmsh`), convert (`elmer`), solve (`elmer`), read (`toolbox`), observe (`toolbox`) |
| `size-0.1m-ngsolve`, and one for each other case | mesh (`ngsolve`), solve (`ngsolve`), read (`toolbox`), observe (`toolbox`) |

Each job is run by `bash job.sh`, here or copied anywhere, or by
`femkit job launch`, with the same records.

**The run layer, the cluster's run folder.** It holds the same stages, with
the same IDs, and its own jobs, each with a `submit.sh`.

The table shows what each change touches:

| change | layer | what it makes anew |
|---|---|---|
| `geometry.py` edited | design | the geometry, and every stage after it, in every case and engine |
| a third bias, `3` V | design | each case's loop, so each case is a new case: its geometry and meshes are found made, and its solve is made anew |
| a fourth mesh size | design | one new case, with its own mesh and solve, the others untouched |
| the read moved to `engine` in the tool table | run | nothing: each read's stage folder names its new environment |
| 8 processes for the solves | run | nothing: each case job's request changes, and Elmer cuts its mesh in the solve's own run |
| the cluster | run | nothing: a second run folder, its stages the same |

### 7.2 The parameter flow

The table follows every setting and key of the person's: the operation
that reads it, where it lands, who reads it there, and where the page sets
it. Each row has one owner. On the page, the person's files are written
in the text editor. A row marked — is set on the command line alone.

| the person's setting or key | read by | lands in | read there by | set on the page by | owner |
|---|---|---|---|---|---|
| `FEMKIT_HOME`, femkit's home, else `~/.local/share/femkit` | every command, through `core/dirs.py`, read again on every call | every folder of femkit's home: `<config>`, `<cache>`, `<state>`, `<locks>` and `<runtime>`, and the environment of every program femkit starts, since it crosses the clean start | each of those programs, the web server's and a run script's among them, which writes into the same home | — | [`config.md`](config.md) § 2; [`core.md`](core.md) § 3 |
| `config.toml` `paths.projects` | every operation on a project | — | — | — | [`config.md`](config.md) § 3 |
| `config.toml` `activation.preamble` and `activation.command` | `env bootstrap`, which writes them first and ends with their lines where `femkit` is not on the shell's path; `serve start`, which starts the web server's child by them; `job probe --write` | the machine's record's `settings`, then prep's copy of the record; for `serve start`, its child's entry lines | each run script's entry lines (`Manager.entry`, `start.lines`) | — | [`config.md`](config.md) § 3; [`jobs.md`](jobs.md) § 9; [`envs.md`](envs.md) §§ 5.4, 7.3; [`web.md`](web.md) § 4 |
| the package manager, `FEMKIT_ENV_MANAGER`, which the `femkit` command sets | `job probe --write`, `env install` | the machine's record's `manager` | the same entry lines | — | [`envs.md`](envs.md) § 8.1 |
| `config.toml` `build.jobs` and `build.cuda_architectures` | `env install` | the build steps | — | — | [`config.md`](config.md) § 3; [`envs.md`](envs.md) § 4 |
| `config.toml` `web.upload_max_mb` | `project upload`, and the web adapter's cap on an upload's body, each through `settings.upload_limit`, read as each upload comes | — | — | — | [`config.md`](config.md) § 3.1; [`web.md`](web.md) § 5 |
| `<config>/theme.toml` | `config theme`, read when asked | its answer: the values the person's file sets, and its findings | the page, when it loads, which lays the values over femkit's theme | — | [`config.md`](config.md) § 3.3; [`web.md`](web.md) § 10.3 |
| the machine's record: its scheduler, partitions, and the facts its environments' states are observed from | prep's machine step | prep's copy of the record | the run scripts, for the run. A warning reads the newest record, for what is shown | — | [`jobs.md`](jobs.md) § 9 |
| `project.toml` `[definitions]`, with `definitions.py` | prep's definitions step, where the run layer's table runs it ([`jobs.md`](jobs.md) § 1.3) | `computed/<study>/definitions.nc` | the cases | the text editor | [`models.md`](models.md) § 3 |
| `project.toml`'s `[packages]` | `env install` | the environments [`models.md`](models.md) § 2 names | — | the text editor | [`envs.md`](envs.md) § 3.6 |
| `studies/<study>.toml`'s axes | prep's cases step | `cases/<study>/<id>/case.json`, one for each point | the stages | the text editor | [`models.md`](models.md) § 5 |
| `studies/<study>.toml`'s numerics and its mesh | prep's stages step | the solve's writer input, and the mesh's `recipe.json` | the writer, and the mesher | the text editor | [`translation.md`](translation.md) § 7.1; [`mesh.md`](mesh.md) § 1 |
| `studies/<study>.toml`'s resources, `[meshing]`, `[solve]` and `[observe]` | prep's jobs step | each job's request and its scheduler header | `job.sh` and `submit.sh`: ranks, threads, wall, and a solve's process count, for Elmer's partition in its run. A launch may restate the wall alone | the text editor | [`jobs.md`](jobs.md) |
| `studies/<study>.toml`'s `[validation]` (not built yet, plan § 4, H) | prep's stages step | which validation stages prep makes. No record holds the card | each validation's stage, whose program writes its notices | the text editor | [`validation.md`](validation.md) §§ 1, 3 |
| `studies/<study>.toml`'s `display` | `result show`, `result compare` | — | — | the text editor | [`models.md`](models.md) § 5.1 |
| `components/<component>/component.toml` (its frame, groups, `[assign]` and files) and `geometry.py` | prep's stages step | the geometry stage's `contract.json`, its `inputs.json` of the values its script reads and its values document derived from it, `values.json`, and the `geometry.py` it brings | the geometry script and its check | the text editor | [`geometry.md`](geometry.md) §§ 2–3; [`translation.md`](translation.md) § 9 |
| `mesh/<recipe>.toml` | prep's stages step | the mesh stage's `recipe.json` | the mesher and its check | the text editor | [`mesh.md`](mesh.md) § 1 |
| `physics/<physics>.toml` and `materials/`, through `[assign]` | prep's stages step, then the match, then the writer | the solve's input (`case.sif`, `tables.toml`), each value's origin above its line | the engine, and the solve's check | the text editor | [`translation.md`](translation.md) §§ 7.1, 7.6 |
| `translators/<t>/`: `translator.toml` and `translate.py` | prep's stages step | the translate stage's `translate.json`, its attributes document, `attributes.json`, its values document, `values.json`, and the `translate.py` it brings | femkit's translators' runner | the text editor | [`workflow.md`](workflow.md) § 2.4; [`translation.md`](translation.md) § 9 |
| `observables/<part>/`: `observables.toml` and `observe.py` | prep's stages step | the observe stage's `observe.json`, its attributes document, `attributes.json`, its values document, `values.json`, and the `observe.py` it brings | femkit's observe program | the text editor | [`models.md`](models.md) § 10.1; [`translation.md`](translation.md) § 9 |
| `STUDY`, a request's argument | prep, `study flow`, `result show`, `result compare` | which study's cases, stages and jobs | — | Runs' study chooser | [`workflow.md`](workflow.md) § 7 |
| `CASE`, a request's argument, declared once for both commands | `result show`, `result compare` | which case is shown, or compared, alone, its arrays whole. Without it, every case is shown, or compared | — | the forms of `result show` and `result compare` under Operations | [`models.md`](models.md) § 11.1 |
| `--engine`, a request's field | prep, `study flow` and `result show`, and `result compare` twice | which route composes the stages, which map writes the input, the jobs' names, and the record of each stage made for the engine | — | Runs' engine chooser, and, from the Project workspace's study, Prepare's fill | [`models.md`](models.md) § 11; [ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md) |
| `--machine`, a request's field | every command that reads or writes a study's run facts: prep's machine step, `study flow`, `case show`, `result show` and `result compare`. The job commands name a job folder, which lies in one machine's run folder. `case list` takes none: it shows cases alone, the design layer | which machine's run folder ([`jobs.md`](jobs.md) § 1) the jobs are written in or read from, and which record it copies. A run folder whose copy of its machine's record is another machine's is refused, `machine-differs`, naming both | every next step femkit composes for that run folder, which carries the same `--machine` | Runs' machine chooser | [`jobs.md`](jobs.md) §§ 1, 3 |
| `--wall`, given to `job launch`: the one value a launch restates, for that launch alone | `job launch` | here, the wall of the job's runs; the job's start record, which holds the wall it runs under; with a scheduler, its submission, not built yet (plan § 4, M4) | the run scripts and the monitor, by `FEMKIT_WALL_S`; the one test of a job going, which reads a start on another host ended once its start plus that wall has passed, and the reader of a run read from another host, for the start of its job it ran in | the form of `job launch` under Operations | [`jobs.md`](jobs.md) § 5; [`api.md`](api.md) § 4 |
| `--from RUN`, given to `job launch` or to `bash job.sh` | the opener | the run's `shared.json`, as the run named | the run's programs, `study flow` and `case show` | the form of `job launch` under Operations | [`jobs.md`](jobs.md) |
| `--cold`, given to `job launch` or to `bash job.sh` | `job launch` and `job.sh`: `job launch` passes it to `job.sh`, and `job.sh` passes it to each stage's run script | the job's start record, which says the start was cold | `job.sh`, which runs every stage again, finished ones included, with the programs prep wrote; each run script, which runs every set of its loop again; a stage's state, read off that start record | the form of `job launch` under Operations | [`jobs.md`](jobs.md) §§ 4.2, 5, 5.1, 5.6 |

### 7.3 The chain, step by step

The table gives the order the code runs, each step with what it gives,
its layer and its owner. Prep's steps 3 to 6 need no machine: only folder
writing, step 8, waits for it.

| # | step | where in the code | what it gives | layer | owner |
|---|---|---|---|---|---|
| 1 | open the person's files, once | the projects door | `Opened` | design | [`projects.md`](projects.md) § 6 |
| 2 | check them | the check frame, and each part kind's check | the findings | design | [`projects.md`](projects.md) § 6 |
| 3 | prep: the definitions | prep's definitions program, where [`jobs.md`](jobs.md) § 1.3 runs it | `computed/<study>/definitions.nc` | design | [`models.md`](models.md) § 3 |
| 4 | prep: the cases | `models/cases.py` | a `MadeCase` for each point, its `case.json` | design | [`models.md`](models.md) § 5.3 |
| 5 | prep: the stages | `graph.derive`, for the engine chosen, the match applying the engine's rows to each set of a case's values | each stage's `Made`: its kind, what it takes from, its documents, the solve's lines with their rows and outcomes, its writer input and its record, or why the stages cannot form | design | [`workflow.md`](workflow.md); [`models.md`](models.md) § 6.2 |
| 6 | prep: each solve's input | a solve with a line the match gave `unsupported` is held back, its record kept in the held-back record. For every other, the parser's `write` spells what the match gave, and femkit renders and checks the form | the form, then the text, every line found | design | [`translation.md`](translation.md) §§ 2, 7 |
| 7 | prep: the machine | `prepare.choose` | the machine's run folder, and the record it copies | run | [`jobs.md`](jobs.md) |
| 8 | prep: the jobs | folder writing | each stage's folder with its documents, record and `run.sh`; each job's folder with its request, scheduler header, `submit.sh` and `job.sh`; femkit's travelling zip; each folder's `prepared.json` | run | [`jobs.md`](jobs.md) |
| 9 | launch | either `job launch`, which starts or submits `job.sh`, or `bash job.sh` in a job's folder, with no femkit | the job's start record, and each stage's `run.sh`, in order | run | [`jobs.md`](jobs.md) |
| 10 | a run | `run.sh`, then the opener | `run-NNN`, its start record and its log; the environment entered by the person's activation; the prepared files copied in, each checked against `prepared.json`; what the stage takes from linked and recorded; `before`, the tool and the check run; the run's records written | run | [`jobs.md`](jobs.md) §§ 4, 4.1; [`envs.md`](envs.md) § 5 |
| 11 | read | the parser's `read`, a stage's program | `form/nodes` in the one store | run | [`translation.md`](translation.md) § 13.5, which owns what it reads |
| 12 | translate | femkit's translators' runner, a stage's program, on each translator a part reading the study needs, each after the one it takes from | each form a translator gives, in the one store | run | [`workflow.md`](workflow.md) § 2.4 |
| 13 | observe | femkit's observe program, a stage's program | the person's observables | run | [`models.md`](models.md) § 10.1, which owns what it reads |
| 14 | each job's end | `job.sh`'s last line, and the stages' state tables | the next step: the next job's launch, or `result show` | run | [`jobs.md`](jobs.md) |
| 15 | the results | `result show`, `result compare`, `case show`, `study flow` | the records and the one store, read back, and a validation's notices, in `case show` and on the page (not built yet, plan § 4, H) | — | [`workflow.md`](workflow.md) § 7; [`models.md`](models.md) § 11; [`validation.md`](validation.md) § 6 |

Not built at all yet, each with its place in the chain kept, and its owner,
which names its plan item:

- the match's report, `study match` and `case match`
  ([`models.md`](models.md) § 6.2);
- `formulation verify`, `formulation record` and the proofs
  ([`models.md`](models.md) § 6.3);
- analyses ([`models.md`](models.md) § 10.2), and studies feeding studies
  (plan § 4, after M9);
- a validation's stage: its tool's program, a stage's program, run as
  step 10 runs every stage, in its case's job, placed as
  [`workflow.md`](workflow.md) § 2.1 says, writing its notices
  ([`validation.md`](validation.md) § 3).
