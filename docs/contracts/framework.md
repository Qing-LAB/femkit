# The framework — layers and where each rule lives

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the package layout, the direction in which packages depend on
each other, and which contract governs each concern

## The short version

| rule | § |
|---|---|
| Packages depend downward only: **surfaces → registry → domains → core** | 1 |
| The **core** is the one implementation of files, processes, locks, logs, schemas and state machines ([`core.md`](core.md)) | 2 |
| Every operation is declared once and served by **generic surfaces** ([`api.md`](api.md)) | 2 |
| **State is observed, never stored.** Each machine is one closed table | 3 |
| Importing a module probes nothing, reads no user file, starts no process and writes nothing | 1 |
| **One way per concern.** Each concern's one mechanism is listed, and so is what adding a piece takes. The mechanism is found before any helper is written, and a new mechanism adds its row | 5, 6 |
| A map of **every fingerprint**: which command makes it, where it is kept, which command checks it, and what a difference does | 5.1 |
| A **request** is the person's, a **record** is the machine's, and an **outcome** is what happened. Execution runs the request. What the record measured is shown, and never vetoes it. A statement that is missing, that contradicts, or that names what the record does not list is refused. The outcome says what the machine did | 4 |

## 1. Packages and layers

```text
femkit/
├── core/          the building blocks (core.md), and the operation types (api.md)
├── data/          the shipped definitions (definitions.md)
├── engines/       the readers every engine has, and the toolchain program. `stages/`
│                  holds the stage programs femkit ships: the geometry's check, Gmsh's
│                  meshing, the mesh's check, the pass-through, the `gmsh`
│                  environment's check, a converter's check, the solve's names check
│                  and the generic check of declared outputs. It also holds the
│                  monitor beside every run (jobs.md § 4.3), and the documents every
│                  stage program reads and writes (`documents.py`). `person/` holds
│                  the programs that run the person's Python: `definitions.py`, the
│                  definitions' program, in `model_prep`; `observing.py`, the observe
│                  stage's, in `postprocess`; and, with T, `translating.py`, the
│                  output translators' runner. It also holds the modules they share.
│                  `functions.py` is the one static reader of a file of the person's
│                  functions, told the signature each must have. `values.py` is the
│                  one check of a returned typed value, and the one store's writer,
│                  through xarray (models.md § 3). `person/` is a namespace package,
│                  as `stages/` is. There is one package per engine. It holds the
│                  engine's readers, version probe and check programs, the
│                  conversions its plan names, and its **parser**, `parser.py`. An
│                  engine whose input is a program also holds `solve/`: femkit's main
│                  loop, its library, the tables' layout and one module for each
│                  formulation, each in `programs.toml` (models.md § 9.1). By the one API,
│                  `parsing.py`, the parser has a write, a status and a read. The
│                  write runs in femkit's own process at prep, with the standard
│                  library alone. The status is the solve stage's check. The read is
│                  the read stage's program. Elmer's is built, and NGSolve's comes
│                  with checklist item 14g. `form.py` is the one home of the form's schema: what a
│                  parser's write is handed and what it returns. It is also the home
│                  of the markers femkit renders into an input and, with T, of the
│                  one speller of a field's formula by an engine's syntax table.
│                  `reporting.py` (checklist item 14g) writes and reads a run's
│                  messages: how femkit's main loop for an engine whose input is a
│                  program tells its parser what it did.
├── schedulers/    the readers of each scheduler kind's answers (jobs.md § 7)
├── definitions/   the models and the loader of the shipped definitions
├── config/        the user's configuration (config.md)
├── envs/          each environment from its install to its removal. It holds the one
│                  door into an environment, from the clean start `data/process.toml`
│                  declares (envs.md)
├── jobs/          machine records and the probe, and this machine's setup (`doctor`,
│                  `env bootstrap`). It holds job requests, preparation, run scripts
│                  and runs (jobs.md). It is built for a machine without a scheduler
├── projects/      the projects root, and a project's tree and the one door to it,
│                  which every path and every read goes through. It holds the check
│                  frame every part kind's check is handed, and what femkit writes
│                  into a project (projects.md). It is built
├── materials/     the property list, the material format, the libraries, the
│                  importers, and a property's data for a case (materials.md). It is
│                  built, except a case taking a dataset at a variable's value
│                  (plan § 4, M9)
├── geometry/      the geometry script's contract, mesh recipes, what a built geometry
│                  holds, and the groups a conversion hands (geometry.md). The
│                  programs themselves are in `engines/`. It is built.
├── models/        calculations described once: the model, studies, observables
│                  parts, cases, the engines that can solve a study, the match
│                  against an engine's abilities, customizations and preparation
│                  (models.md). The parts, their checks, the cases, `project
│                  check`, `project graph` and what a solve's input writer is
│                  handed are built. The match and customizations are not built
│                  yet (plan § 4, T, M8, M9).
├── workflow/      the building blocks, declared as data, and a study's stages composed
│                  from the chosen engine's plan. It also holds a study's workflow
│                  graph, a stage's identity, state and folder writing, a change's
│                  impact, and the commands that read or make stages: `study prep`,
│                  `study flow`, `case list`, `case show` and `project save`
│                  (workflow.md). It is built for Elmer's plan. The translate stages
│                  and the held-back stages are not built yet (plan § 4, T).
├── results/       proofs, a case's observables read back, comparisons and analyses
│                  (models.md § 6.3, § 10). `result show` is built. Proofs,
│                  comparisons and analyses are not built yet (plan § 4, T, M9)
├── server/        `serve`: the web server's verbs, state machine, supervisor,
│                  pidfile and log (web.md § 4). Also `web build`, which builds the
│                  page's bundle, and `web test`, which runs its tests (web.md § 3)
├── registry.py    the one list of the operation modules, the part-schema modules, the
│                  modules that hand the jobs domain something, and those that bind a
│                  state machine. It also holds what the server loads before it
│                  starts, handed to it (api.md § 6)
├── reference.py   `schema check|docs`, which span every domain (definitions.md § 2.3)
├── page.py        the page declaration, checked against the operations, and the
│                  declaration's words bound to the theme's tokens (web.md
│                  §§ 8.1, 10.1). The one theme model lies in `definitions/`, below
│                  every domain that reads it. It reads femkit's theme and the
│                  person's alike
├── cli/           the generic command-line adapter (api.md § 4)
└── web/           the generic flask adapter (web.md), run in the `web`
                   environment, and its built front end
scripts/install-env.sh  the install script (envs.md § 8), the only shell code written by hand,
                   and install-env-data.sh, the data it reads, written by `schema docs`
tools/             developer tools that import nothing from femkit (testing.md § 4); `web test`
                   starts the test runner as a program, never importing it (testing.md § 4.1)
```

| layer | packages | may import |
|---|---|---|
| core | `core` | the standard library and declared third-party libraries |
| programs and readers | `engines`, `schedulers` | The standard library, `femkit.core.process`, `femkit.core.clock` and their own package, and nothing else, because their programs run inside an environment that holds no femkit dependency. A scheduler's readers, which run in the control process, also import `femkit.core.units`, and `femkit.core.schema`'s `Measure`, the value it measures. A check program also imports what its environment provides (ngsolve, mpi4py, …). An engine never imports another engine. These packages lie lowest of the domains, so the loader of the definitions reads their registries directly. A program run in a stage's job is stricter (below) |
| domains | `definitions`, `config`, `envs`, `jobs`, `projects`, `materials`, `geometry`, `models`, `workflow`, `results`, `server` | core, the programs and readers, and any domain earlier in this list |
| registry | `registry.py`, `reference.py`, `page.py` | every domain |
| surfaces | `cli`, `web` | everything below, and never each other |

**One way to do each thing.** The person decided this. Under rule 7, every
machine observed from facts is a table in `femkit/data/states/`
([`core.md`](core.md) § 7). Each rule below has one home. Design holds it
where it can: a module never given a project's folder cannot form a path in
it. Each milestone's independent review holds it too, by reading the source
against it. No test reads code ([`testing.md`](testing.md) § 3).

1. In the control process, only `core/persist.py` opens or writes a file.
   Code that runs inside an environment (`engines/`) holds to its own
   package's one writer, since it imports nothing of femkit's but `process`
   and `clock`.
2. Only `projects` forms a path inside a project
   ([`projects.md`](projects.md) § 6). Inside a calculation folder that the
   door hands over, the jobs domain writes under `runs/`, as it does in any
   calculation folder, and its run script writes its runs
   ([`jobs.md`](jobs.md) §§ 1–5).
3. Only `core/units.py` reads a quantity or converts a unit
   ([`core.md`](core.md) § 11). That includes every value an engine's input
   writer is handed: it is converted before the writer sees it, by the one
   rule of [`models.md`](models.md) § 9.1, so no engine converts one.
4. Only the property list names a material property: femkit's name for it,
   and each source's ([`materials.md`](materials.md) § 1). An engine's
   keyword for it is a row of that engine's map, beside its conditions, and
   nowhere else ([`translation.md`](translation.md) § 6). Until the map is
   built, it is a row of the engine's translation table
   ([`models.md`](models.md) § 6.1).
5. Only a declared importer reads another library's format
   ([`materials.md`](materials.md) § 7).
6. Only an engine's map says what that engine's input holds. Its parser's
   `write` spells it as a form and decides nothing. Only femkit's one
   renderer turns a form into text ([`translation.md`](translation.md)
   §§ 1, 7; [`models.md`](models.md) § 9.1). Until the map is built, the
   input writer holds these decisions (plan § 4, T, "The map").
7. Every rule, table and state machine that can be data is data
   (`femkit/data/`, [`definitions.md`](definitions.md) § 1). Code gathers
   facts and does the work.

- The control process never imports a solver library. Engine code that
  needs one runs inside the engine's environment, as a subprocess. An
  engine's input writer needs none: it turns a case's facts into the form of
  its input, which femkit renders as text. So it runs in femkit's own process
  at prep, and the plan holds the input ([`models.md`](models.md) § 9.1).
- **A program run in a stage's job**, such as a stage program in
  `engines/stages/` or an engine's conversion, runs where femkit's packages
  cannot be imported.
  - Beside it lie the two modules every such program has, declared once in
    `programs.toml`: `documents.py` (`engines/stages/`) and `process.py`
    (`core/process.py`, standard library only by design). The modules its
    entry there names lie beside it too: those of `engines/person/`, beside a
    program that runs the person's Python
    ([`workflow.md`](workflow.md) § 2.1).
  - It imports the standard library, what its environment provides, and
    those modules, by those names. It imports nothing else of femkit's.
  - It starts a process only through `process.run`. It writes a document
    only through `documents.write`, and a run's messages only through
    `reporting.py`, where its entry names it. It writes a file in another program's
    format, such as a mesh, only through the library whose format it is: to
    a name beside the file, then renamed whole into place.
  - `job prepare` copies the program and its two modules into the
    calculation folder, and `job launch` copies them from there into each
    run ([`jobs.md`](jobs.md) § 1.1). The monitor,
    `engines/stages/monitor.py`, is an entry of `programs.toml` too, and
    travels the same way. It is a standard-library program.
- Importing a module probes nothing, reads no user file, starts no process
  and writes nothing. Work starts when a function is called.
- **One name per domain.** The contract of package `p` is
  `docs/contracts/p.md`. Three contracts cover more than one package:
  - `api.md` covers `registry`, `cli` and `core/operations.py`.
  - `web.md` covers `web`, `server` and the page in `frontend/`.
  - `testing.md` covers `tests/` and `tools/`.

  There are three exceptions to the rule:
  - `doctor` and `env bootstrap` are declared in `jobs/setup.py`, because
    they read and write the machine record. Their rules are `envs.md`
    §§ 7.2–7.3, because they set up environments. The control environment's
    own machine is the envs domain's, `envs/control.py`.
  - Until its own contract is written, `results` is governed by `models.md`
    § 6.3 and § 10.
  - One contract governs a concern that runs across packages:
    `translation.md`. It says how prep turns the person's files into one
    engine's instructions: the keys, each engine's map in
    `femkit/data/engines/`, the grammar in each engine's parser, and each
    line's outcome. It also says what the person's scripts read, `defs`. The
    packages it spans keep their own contracts for everything else.

## 2. Where each concern is governed

| concern | contract |
|---|---|
| schemas and loading, directories, persistence, locks, event logs, the state-machine primitive, the process runner, refusals, issues, units | [`core.md`](core.md) |
| how an operation is declared, requests and results, plan and apply, the context, the command line's conventions, exit codes | [`api.md`](api.md) |
| routes, access and serving, and the page: its vocabulary, declaration, layers, elements and styles | [`web.md`](web.md) |
| the shipped definitions, their schemas and loading, and the scheduler kinds | [`definitions.md`](definitions.md) |
| configuration | [`config.md`](config.md) |
| environments and their deployment: definitions, the toolchain, manager kinds, installs, checks, `env`, `doctor` and `env bootstrap`, the install script, and how every process enters an environment | [`envs.md`](envs.md) |
| a project's tree, its parts, addresses, the one door, the check frame, and what femkit writes into a project | [`projects.md`](projects.md) |
| the property list, materials, libraries and importers | [`materials.md`](materials.md) |
| the geometry script's contract, mesh recipes, the groups of a built geometry, the mesh's check, and how each engine's plan realises the mesh | [`geometry.md`](geometry.md) |
| the line between a study's structure and its translation, the building blocks and how the chosen engine's plan composes them into a study's stages, each block's own environment, the artifacts, the meshers' and converters' place in them, a study's workflow graph, and a stage's identity, state, folder writing and jobs | [`workflow.md`](workflow.md) |
| an engine's plan, as a declaration | [`definitions.md`](definitions.md) § 4 |
| how prep turns the person's files into one engine's instructions: the keys, each engine's map, the engine's grammar, each line's outcome, their folders, file names and naming rules, `defs` (what each script of the person's reads), and the names offered while the person edits | [`translation.md`](translation.md) |
| a project's definitions: their tables, and `definitions.py` read without running it. Its functions run in `model_prep` by femkit's program there, which is declared in `programs.toml`. The models domain runs them through the envs domain's one door ([`envs.md`](envs.md) § 5), in `project check` and in `study prep`. An axis's values are computed among them. Each study's values are kept. The row also covers a typed value, a definition's and an observable's, and the one store. How every script reads them, `defs`, is [`translation.md`](translation.md) § 9's | [`models.md`](models.md) § 3 |
| calculations: physics, studies, observables parts, cases, formulations, proofs, the match report (each engine's map applied to a case, [`translation.md`](translation.md)), customizations, preparation, results and analyses | [`models.md`](models.md) |
| machine records and the probe, calculation folders, run scripts, runs, the jobs launched from a machine, the monitor, and schedulers | [`jobs.md`](jobs.md) |
| tests and the test runner | [`testing.md`](testing.md) |

The rules every change follows, whatever package it touches, are in
[`../process/conventions.md`](../process/conventions.md).

## 3. State machines

These state machines are built:

- the control environment ([`envs.md`](envs.md) § 2.4);
- an environment ([`envs.md`](envs.md) § 2);
- an install's steps ([`envs.md`](envs.md) § 2.3);
- the web server ([`web.md`](web.md) § 4);
- a record of this machine ([`jobs.md`](jobs.md) § 9.3);
- a part of a project ([`projects.md`](projects.md) § 8);
- a project folder, and a demo in the projects root
  ([`projects.md`](projects.md) § 7);
- a run ([`jobs.md`](jobs.md) § 5.2);
- a calculation folder ([`jobs.md`](jobs.md) § 5.5);
- a stage ([`workflow.md`](workflow.md) § 6).

Each of them but an install's steps is declared as data
([`core.md`](core.md) § 7).

A case's results are stages: those its engine's plan composes after its
geometry, which are its solve and each read and observe after it. Each one's
state is the stage table's, `waiting` among them
([`workflow.md`](workflow.md) § 6; [`models.md`](models.md) §§ 9.5, 10.1).
`held_back`, a fact prep computes and records, is not built yet, and neither
are the translate stages (T). A study's prep is the state of each of its
stages (`to_prep`, [`workflow.md`](workflow.md) § 6). A launch folder's state
reads its members' readiness ([`jobs.md`](jobs.md) § 5.5). The test runner's
tier-run states ([`testing.md`](testing.md) § 4.4) are a machine outside
femkit.

Every one of these machines follows the rules below. In Python, the primitive
that enforces them is [`core.md`](core.md) § 7, and an install's steps are a
fold over its event log ([`core.md`](core.md) § 6). The install script and the
test runner follow the same rules without importing femkit.

- **Observed.** State is computed from durable facts, by one pure function,
  each time it is asked. It is never written beside those facts.
- **One closed table.** Each machine has a closed set of states. Its
  observation rules are ordered and end in `otherwise`, so no observation
  falls through. It lists the actions each state allows.
- **Refused before acting.** An action the state does not allow is refused
  with exit code 2, and with the allowed actions as the next commands.
- **One source of "next".** Doctor, refusals and hints read the same table.
- **Event logs for steps.** Progress, failure, interruption and resume are
  folds over an operation's append-only log. One atomic write commits the
  result.

The page's own machines, an action's run and the page's state
([`web.md`](web.md) § 9.1), hold nothing durable. They keep the one closed
table, and live in the page.

## 4. Requests, records and outcomes

Every resource question has three owners, and each answers only its own
part. Resources are ranks, threads, memory, wall time, GPUs, and which
environment.

| | owner | written by | says |
|---|---|---|---|
| **request** | the person | `job.toml`, or a command's options (`env validate --gpu`) | what this work asks for |
| **record** | the machine | `job probe` on that machine ([`jobs.md`](jobs.md) § 9) | what the machine offers, as measured |
| **outcome** | what happened | the work itself: its exit, its log, its markers, and what the scheduler granted | what the machine actually did |

- **Execution runs the request, and its outcome proves it.** A check, a
  validate or a run does what was asked and nothing else. No probe decides
  whether it runs. Nothing falls back silently: work that asks for a GPU
  shows that it used one. A GPU check's expectations require the device to
  have done the work ([`envs.md`](envs.md) § 6.3). A run that
  asks for GPUs stops at its start, saying so, when it sees none
  ([`jobs.md`](jobs.md) § 4). When the machine cannot do what was asked, the
  outcome says so, with the reason and its log. So "no GPU was granted" and
  "the GPU build is broken" read differently.
- **Preparation compares the request with the record and shows the
  comparison; it never vetoes it.** What the record says the machine cannot
  do is a warning `Issue` ([`core.md`](core.md) § 10). The warning gives the
  numbers: every limit the request is over, and the node groups that would
  hold it. The work is prepared as asked. The machine, or its scheduler,
  decides, and its answer is the outcome.
- **What is refused is a missing statement, or one that contradicts the
  record.** These are refused:
  - a value the work needs that was stated nowhere;
  - a name the record does not list, such as a queue or a target;
  - two statements that contradict each other;
  - a record whose `settings` no longer match this machine;
  - a record that lists nothing a request could name, such as no queues on
    a machine with a scheduler; the refusal names the probe that renews it;
  - an environment to install whose CUDA toolkit needs a newer driver than
    the record measured, since what it builds could not run here. The driver
    is the machine's, and femkit never changes it. This refusal is not
    built: the record holds no driver version yet (plan § 4, M1).

  These are `Refusal`s ([`core.md`](core.md) § 9), because nothing could be
  prepared correctly from them. A contradicting statement is a `UsageError`,
  and a record that no longer matches is `Refused`.
- **A request is a count, never a model.** A GPU ask says how many. Which
  card, which node, and whether it works are the machine's. The record keeps
  the card it measured and shows it, and nothing compares it. What a run
  landed on is recorded in the run's `started.json`: the host, and the GPU
  model with no count ([`jobs.md`](jobs.md) § 4).
- **A silence is not a limit.** A limit the record does not state, or states
  as `unknown`, is not counted against a request.
- **Every resource is stated.** A request has no default resource. What it
  does not state is refused when the work needs it, and is never filled in.
  Each stage of a study asks only what the study's table for its kind
  states. A job asks what its stages ask, by [`jobs.md`](jobs.md) § 1.2's
  one rule (the person's earlier rule: "explicit job config is the only way
  allowed"; [`workflow.md`](workflow.md) § 5;
  [ADR 0032](../decisions/0032-one-job-per-case.md) decision 9).


## 5. The one way — for each concern

Each concern has one mechanism, and every caller uses it. Before a helper is
written, its concern is found here. A concern that is not here gains its
mechanism in the owner the table names, or in the core where every domain
needs it, and it gains a row here, in the same change. It never gains a local
copy ([`conventions.md`](../process/conventions.md) § 2). The review holds
this.

| concern | the one way | contract |
|---|---|---|
| a file written | `persist.atomic_write_text`, `persist.write_json` and `persist.write_toml`. Each writes a temporary file, fsyncs it, and renames it into place | [`core.md`](core.md) § 4 |
| a file femkit wrote, read back | `persist.read_record(file, model)`. It answers that the file is absent, gives it read, or says why not, and the file's `schema` is stated. A netCDF file of the one store is read this way too (below) | [`core.md`](core.md) § 4 |
| a declared file loaded | `schema.load_toml` and `schema.load_text`, or `schema.parse_text` then `schema.validate` for a file whose tables are each validated alone. Every number is read exactly, and every problem is reported at its key | [`core.md`](core.md) § 2 |
| the names a field may take from declared data: the importers, environments, templates and engines | `schema.provide` at start, and `schema.choices` to read them | [`core.md`](core.md) § 2; [`api.md`](api.md) § 6 |
| what a lower layer is handed from above it at femkit's start: a part schema, its check and its keys, what gives the packages the projects declare, a maker's next steps, the project a launch folder lies in, and the step a machine's setup ends with | The registry, `registry.operations`, hands down two things. **Part kinds.** Each module of `PARTS` registers what it has, in one shape, `REGISTERS` (`checking.Registration`). `registry.register_parts` registers it with the door and the check frame, by the module's name. A test makes the same call for a part kind of its own, under a name of its own. Each lower layer is handed every name's whole, and the same name registered again replaces what it registered. The project file's module also registers its `packages`. It reads each project file alone, by the door's read of one part's file on its own (`door.read_alone`, [`projects.md`](projects.md) § 6). It reads each table of packages named after an environment that takes them through the file's schema, and never opens the project (`models/project.py`, `declared`). `envs.state.provide` hands this to the envs domain. `env install` delivers what it gives, and `env list` and `doctor` say what an environment lacks of it. **What the jobs domain is handed**, in one declared shape, as a part kind's `Registration` is. Each module of the registry's `HANDING` declares `HANDS`, a `jobs.makers.HandDown` filled with what it has. Its `makers`, each a `jobs.makers.MakerSteps`, are the operation a launch folder's `maker.json` names, and its one function of next steps: `study prep`'s, the workflow's, and, with T, `formulation verify`'s, the results domain's. Its `places` are what a launch folder's own place gives its maker's action: the project it lies in. Its `setup` is the step a machine's setup ends with, `project demos`. `registry.register_hands` hands them down by the module's name; a test makes the same call for its own, under a name of its own. They go through the one `jobs.makers.provide`, every name's at once, and are held in that one module. `job launch`, `job status`, a `done` launch folder and `env bootstrap` ask it, and it never stores an answer | [`api.md`](api.md) § 6; [`envs.md`](envs.md) § 3.6; [`jobs.md`](jobs.md) § 1.1; [`envs.md`](envs.md) § 7.3; [`testing.md`](testing.md) § 2.1 |
| the packages a project's scripts need beyond their environment | The project file's table named after the environment. These tables alone say which environments take them (`models/project.py`: `tables`, `listed`, `modules`, `own`, `declared`). The envs domain is handed them (the row above), and `envs.state.added` is what an environment takes of them. The static reader is told their modules. No stage's identity holds them: they are how an environment is installed ([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)). No other place lists them | [`models.md`](models.md) § 2; [`envs.md`](envs.md) §§ 3.6, 4.1; [`workflow.md`](workflow.md) § 4 |
| a key a part's file may hold, and its help, on hover and as a suggestion | `checking.keys` → `view.Field.keys`, from the part schema and the `keys` each module of the registry's `PARTS` registers. A JSON schema fragment comes from `schema.fragment` | [`web.md`](web.md) § 8.3 |
| a field declared | Its schema model declares it once, with `as_quantity`, `as_reference`, `as_path` and the extras of [`core.md`](core.md) § 2. There is never a second list of fields | [`core.md`](core.md) § 2 |
| a quantity read | `Units.measure`. It reads `{value, unit}`, a plain number or a definition's name, exactly | [`core.md`](core.md) § 11 |
| a value shown | `Units.shown`, in a study's display units | [`core.md`](core.md) § 11 |
| a value inside a sentence a person reads — a refusal, a finding, a problem of a file — never as Python prints it | `core/words.py`: set apart in backticks (`quoted`), as its file writes it (`written`), several joined (`listed`), a declared name in words (`spoken`); as typed on a command line, `text.show`; a value a person's Python returned, as Python writes it, `engines/person/values.py`. Not yet every sentence: [`../plans/plan.md`](../plans/plan.md) § 4, 14f | [`api.md`](api.md) § 4.4 |
| the line a key of a TOML text stands at | `persist.key_line`. For a part's file, the door's `line_of` | [`core.md`](core.md) § 10 |
| what a key of a part's file is, in the person's words: the comment they wrote above it, or a definition's or an observable's `long_name` in the one store | the door's `comment`, over `persist.key_comments` | [`models.md`](models.md) § 3 |
| a unit converted | `core/units.py` alone. Memory's letters are `units.MEMORY_LETTERS`. The models domain converts every value an engine's input writer is handed, as it builds what the writer is handed, by the one rule [`models.md`](models.md) § 9.1 states. The coordinates' one scaling, from the component's frame unit to the engine's length unit, and the factors of a field's data are among those converted values, and are never scaled back. An angle goes into radians by the one exact radian conversion, `d * pi / 180`. A field's formula is handed as its tree, converted by `Units.converted`, with its operators kept. Each engine spells them by its declared syntax table, through the one speller in `engines/form.py`. A field's data and formula come with T | [`core.md`](core.md) §§ 11, 11.1; [`models.md`](models.md) § 9.1 |
| a process started, signalled, awaited | `core/process.py` | [`core.md`](core.md) § 8 |
| an operation's steps recorded, and its progress, failed step or interruption read back | `core/eventlog.py`: the log, and its one fold | [`core.md`](core.md) § 6 |
| a step shown under what is done to its subject, such as an environment's tasks in `env install` | The step's `under`, the heading it stands under, which its plan sets. Every renderer of steps says it once, above the steps after it that share it. `Plan.text` and the command line's progress each do so by `Step.opens`. The page's `Steps`, by which `Plan` and `Progress` show their steps, groups them by `kernel/steps.ts`'s `beneath`. A run's own steps are handed to the page in its start line | [`api.md`](api.md) §§ 3, 4.4; [`web.md`](web.md) §§ 1, 9.2 |
| a folder of femkit's: its home, the config, locks, cache, state and runtime folders derived from it, and the checkout | `core/dirs.py`: `home()` and `folders()`, from the one rule `femkit/data/home.toml` declares. The rule states the variable, its default and each folder's place. Its model, `core/homerule.py`'s `HomeRule`, loads it through the one TOML reader, and `schema check` checks it. The install script reads it from its data (below). The `femkit` link outside the home is `envs/control.py`'s (below). Where it lies is recorded beside the `femkit` command, in `<prefix of femkit>/.femkit/control.link`, and `doctor` reports it. It is never a variable | [`config.md`](config.md) § 2; [`envs.md`](envs.md) § 8 |
| a run apart from the person's: a test, a check by hand, the manual's tool | A home of its own: `FEMKIT_HOME`, or, for the manual's tool, a home folder of its own with `FEMKIT_HOME` unset. A test that needs them also has definitions of its own, through its context. Each is another folder for the same code. There is never a variable or a branch of femkit's for a test, and no name of femkit's is replaced | [`config.md`](config.md) § 2; [`testing.md`](testing.md) § 2.1 |
| the definitions an operation reads, and a definition of a test's own | The context's one field, `Context.definitions`. One function, `Context.from_process`, fills it from the shipped folder, `dirs.definitions()`, for every surface. Every reader of shipped data reads under it alone: the one list in definitions.md § 2.2, `schema.provide`'s givers among them. A test's context is made by the same function, with its own copy | [`api.md`](api.md) § 2.4; [`definitions.md`](definitions.md) § 2.2; [`testing.md`](testing.md) § 2.1 |
| the time now, as femkit writes it | `core/clock.py` | [`core.md`](core.md) § 1 |
| a subject held | `locks.subject_lock` | [`core.md`](core.md) § 5 |
| a request refused: a field missing, a word that is no number, a key it does not take, two fields that contradict each other, or none given of two it takes one of | `Operation.request_from`, with one refusal for both surfaces (`operations.refused`). Each field is said as `commandline.written` writes it. Fields that contradict each other are declared on the field (`contradicts`), refused at that door by its one check, `operations.paired`, once every field reads, and said by `commandline.contradicting`, with no next step. Fields of which the request takes exactly one are declared on the field (`either`), refused by the same check when none is given, said by `commandline.neither`, and offered again with each | [`api.md`](api.md) § 4; [`core.md`](core.md) § 9 |
| an operation | A `Verb` in `<domain>/requests.py`: its name, request, `on_machine`, and `effect`, the one statement of whether it reads, changes or removes. `@operation` with `observe`/`plan`/`apply`, and `outcome` where its plan foresees what it would show. The runner holds the locks, checks the basis, and carries the plan's issues | [`api.md`](api.md) §§ 2–3 |
| a request read from the command line, and an `Action` written as one | `core/commandline.py` | [`api.md`](api.md) § 4 |
| what a result shows | Its `report`, built from its own fields: `Text`, `Code`, `Table` from its row model, `Graph` and `Next`. Each surface has one renderer | [`web.md`](web.md) § 7.7 |
| a refusal | a kind of `core/errors.py`, with its `code`, `subject`, `next` and the `issues` it rests on | [`core.md`](core.md) § 9 |
| a finding | An `Issue`, at its file, line and key. A refusal becomes one by `Issue.of`. `door.finding_of`, built on it, places it at its part's file, key and line. A finding is never built by hand as `Issue(code=exc.code …)` | [`core.md`](core.md) § 10 |
| a finding at a line of the person's Python: what the static reader finds, a `Fault` | `checking.at_line`, the check frame's one maker. It makes an error at the file's line. Its subject is the file's address, `<kind>:<name>@<file>`, so its part counts it (`Opened.owner`) | [`projects.md`](projects.md) § 6; [`models.md`](models.md) §§ 3, 5.2 |
| a next step | A subject's next step is its state table's row (`Machine.next`, `[next_from]`), the one source. `view.command` writes the `Action` naming an operation; a table's row uses it, and so does a refusal naming what clears it. For another machine, `view.at` does. A remedy is never written by hand. A job's next steps, at its launch, its status and its `done`, are its maker's: asked of the maker (above), and read from its stages' rows | [`core.md`](core.md) § 7, [`web.md`](web.md) § 7.2; [`jobs.md`](jobs.md) § 1.1 |
| a step needing a setting, and its refusal while the setting is unset | `config/settings.py`: `asking`, `setting` and `options`, read from the field's declaration. `unset_refusal` gives `Unstated` · `setting-unset` about the first key unset, and every step needing one raises it. A setting another domain reads is read there, beside the others: `build_jobs`, `upload_limit`. The activation's two keys are one name there, `ACTIVATION`, which a machine record copies too | [`config.md`](config.md) § 3.2 |
| a subject's state, what code does in it, and what it refuses | A state table in `femkit/data/states/`, with its `[tasks]`, `[does]` and `[refuses]`. The bound machine comes from `catalogue.machine`, with `Machine.does` and `Machine.require` | [`core.md`](core.md) § 7 |
| where the web server listens when the person names neither a port nor the socket | Each place a process runs declares it, as `socket` in `femkit/data/where.toml`: a cluster's login node does. `server/operations.py` reads it in one function, `_socket_here`, for every `serve` verb | [`web.md`](web.md) § 4 |
| whether a record is this machine's | `record.of_this_machine` | [`jobs.md`](jobs.md) § 3 |
| a call into an environment: a manager command, femkit's programs, the person's `definitions.py`, `observe.py` and translators, a check, a build step, `web build`'s npm, `web test`'s test runner, the web server's child, or a run script the jobs domain writes | The clean start declared in `femkit/data/process.toml`, read by `envs/start.py` (`begin`, `clean`, `lines`), then the manager's own `run -n <name>`, or the activation by the name (`manager.entry`, below) where a descriptor must be kept or a script runs on its own. femkit's own process: what `femkit_sheds` names | [`envs.md`](envs.md) § 5; [`jobs.md`](jobs.md) § 4 |
| femkit's own Python program started on an environment's Python: the web server's supervisor and child, or a check program | `dirs.femkit_argv`, the module run with `-P`, and `dirs.femkit_env`, over the clean start (`start.clean`, above). The door adds one thing: the checkout alone as `PYTHONPATH`. It never filters on its own. The web server's child enters its environment first, by `manager.entry` (below) | [`envs.md`](envs.md) §§ 5.1, 5.5; [`core.md`](core.md) §§ 3, 8 |
| an environment's name with the manager, and where it lies | The one naming rule, `femkit/data/naming.toml`, read by `catalogue.managed`, and by the install script from its data; the prefix the manager names so, `Manager.prefix`; a folder in its way, `Manager.orphan` | [`envs.md`](envs.md) §§ 2.1, 3.1 |
| test tooling nothing needs to use femkit: the web tier's browser and its driver | An `opt_in` field on each record of the environment's definition; the `dev-tools` task; presence read off disk, by the one reader of `conda-meta/` (below) | [`envs.md`](envs.md) § 3.7; [`testing.md`](testing.md) § 1 |
| the person's own manager settings that would change what goes into an environment | The manager kind's `settings`: `Manager.settings`, `install.refuse_settings` | [`envs.md`](envs.md) § 5.3 |
| a program run inside an environment | `envs/inside.py`, with the program declared in `programs.toml`. Whether the environment may be used is `envs.state.usable` | [`envs.md`](envs.md) §§ 2.2, 5 |
| the lines that enter an environment: in a run script, bootstrap's lines, the line that opens an output, the web server's child, and, where the manager's `run` does not enter, any call (not built yet, plan § 4, M1) | `envs/manager.entry`, which every place takes them through: it resolves nothing itself, writes them by `entering` — the machine's preamble, then the activation of the environment by its name — and raises `unusable` (below) with the place's own context | [`envs.md`](envs.md) §§ 5.4, 5.5; [`jobs.md`](jobs.md) § 4 |
| an activation command the manager cannot enter by | `envs/manager.unusable`, the one refusal, raised by `manager.entry` for `env bootstrap`, `job prepare` and `serve`, offering each of the kind's forms | [`envs.md`](envs.md) § 3.8 |
| the package manager in use | Python reads `FEMKIT_ENV_MANAGER`, then each kind's `activate.executable` in the kinds' `order`, and never searches (`envs/manager.py`). The install script searches, before Python exists, in the same `order` | [`envs.md`](envs.md) §§ 3.8, 8.1 |
| whether a package is in an environment: an opt-in conda package, or a package a project lists | one reader of the prefix's `conda-meta/` records, by name (`envs/state.py`) | [`envs.md`](envs.md) §§ 3.6, 3.7 |
| the control environment before Python runs: where it lies, its first three rules, its create and removal, and its lock | `scripts/install-env.sh`, in bash: the kind's plain `listing`, file tests, `sha256sum` and `flock`. These are the second ways beside `Manager.prefix`, `envs/control.py`, the install's steps and `locks.subject_lock`, kept because no Python runs yet; a basic test holds the first three rules to `control.toml` | [`envs.md`](envs.md) §§ 2.4, 8, 9 |
| the `femkit` command and its link | `envs/control.py`: `launcher_text` fills the one source, `femkit/data/launcher.sh`, with how femkit is started (`START_FLAGS`, `ENTRY`, which the install script's forward reads from its data); `linking` plans the command, its link — in `LINK_FOLDER` under the home folder unless `--bin` or the record names another — and the link's record, and `write_link` writes them; `link` reads the record. `env bootstrap` composes it as one of its parts, and `doctor` reads it by the same facts | [`envs.md`](envs.md) § 8.3 |
| a program started on several ranks: a toolchain proof's two-rank run, a check, a stage's parallel line | Its environment's MPI's launch line, `[toolchain.mpi] launch`, read by one function, `envs/toolchain.launch` | [`envs.md`](envs.md) § 3.3 |
| a step ended by `SIGKILL`, the compiler's among them | the event log's `killed` outcome; `envs/install.py` reads the toolchain's declared `killed` lines in the step's log | [`envs.md`](envs.md) § 2.3; [`core.md`](core.md) § 6 |
| where this process runs, and what each place says: a workstation, a login node, a scheduler job | `config/probe.place`, read against the rows of `femkit/data/where.toml` (`catalogue.where`); no code compares a place by its name | [`envs.md`](envs.md) § 7.3; [`jobs.md`](jobs.md) § 9.1 |
| a document crossing into an environment | Its program's documents module: `engines/stages/documents.py` for the stages, the observe stage's among them, `engines/person/definitions.py` for the definitions, and `engines/toolchain.py` and `engines/audit.py` for an install's toolchain proof and audit, each report read back by `envs/inside.py`'s `reported`. Each kind of document has its schema and one writer, which writes it once, whole. A run's messages are no document: the reporting module writes and reads them (below) | [`models.md`](models.md) § 9.1 |
| the person's Python run: `definitions.py`, `observe.py`, an output translator's script | femkit's program for it in `engines/person/`. It is declared with its time limit, that limit's one home, in the one registry of femkit's programs, `programs.toml`. The definitions' program is declared by its name, and an operation starts it through `envs/inside.py`. The observe program, `person/observing.py`, and the translators' runner, `person/translating.py`, are declared by their paths, and a stage's job runs them by its run script. The program's environment has one home, which its step gives it, never both: the definitions' entry (`model_prep`), or a stage's slot in `stages.toml`. That slot is `postprocess` for observe and for a translator the person writes, and, for one femkit ships, its declaration's (T). The program runs each script in one process of its own, and holds what each function returns to its type. It is built for `definitions.py` and `observe.py`; the translators come with T | [`models.md`](models.md) §§ 3, 5.2, 8.4; [`workflow.md`](workflow.md) § 2.1 |
| a file of the person's functions, read without running it: the functions' names, the file's imports, and what each function reads | `engines/person/functions.py`, the one static reader. It is told three things. The first is the signature each function must have: no argument for a definition's function, one for an observable's. The second is what the file may import: the modules its environment declares, and, for `observe.py`, its project's packages. The third is which tables of the first argument it tracks, through every function the file calls: `observe.py`'s `case.defs` and `case.groups`, held to its `takes`. With the map (plan § 4, T, "The map"), it reads every script of the person's whole, and each module of the project's own packages that a script imports. It finds each read of `defs` as a chain of names written out. A stage's identity holds those reads, and the stage's values document hands the stage those values alone. `takes.definitions`, `takes.groups` and a component's `[inputs.definitions]` are then withdrawn | [`models.md`](models.md) §§ 3, 5.2; [`translation.md`](translation.md) § 9 |
| a value a function of the person's returned, a number or an xarray DataArray, held to its declaration: its type, its dimensions, a coordinate for each, and every value finite, but never its physical dimension, which is the person's promise | `engines/person/values.py`, the one check of a typed value | [`models.md`](models.md) § 3 |
| every declared output femkit keeps: a study's computed definitions, a case's observables, and what an output translator gives | The one store, the one door for netCDF. It has one writer, `engines/person/values.py`, inside the environment that computed the values, and one reader in the control process, `persist.read_record`. A file of the store is named `.nc` | [`models.md`](models.md) §§ 3, 10.1; [`core.md`](core.md) § 4 |
| the closest of the names there are: "did you mean `x`?" | `core/schema.py`'s `nearest`, which compares by each of a name's `forms`, and `meant`, the end of a finding's sentence, which writes the name as `shown` does. A schema's unknown key, a unit, and a name a part cites all use them | [`core.md`](core.md) § 2 |
| the environment an engine solves in, and an environment's `-cuda` twin by GPUs | The catalogue (`definitions/catalogue.py`). `engines` gives each engine `study prep --engine` may name, with the engine environment whose definition declares it. One environment alone declares each engine; two that declare one are refused when they load. The twin, `with_gpus`, is taken where GPUs are asked, and a job's environment takes it too | [`definitions.md`](definitions.md) § 2.2; [`envs.md`](envs.md) §§ 3.2, 3.5; [`jobs.md`](jobs.md) § 3, step 4 |
| what the flowchart shows, and what it never shows: the structure, and no engine-specific instance | The description's graph, `project graph`, built from the parts alone. It has no node, fact, tag or overlay of an engine, a stage or a match line. Every stage instance, its folder and its job are derived from the chosen engine's plan, and only `study flow --engine` draws them | [`../design.md`](../design.md); [`workflow.md`](workflow.md) § 1; [`web.md`](web.md) § 2.2 |
| how a conceptual step becomes an engine's stages: which building blocks realise it, in what order and environment, a step split into several blocks, how its solve runs a case's loop, and how each option of the description maps onto the engine's settings | The engine's plan, `[plan]` in its environment definition, read by one function, `definitions/meshers.py`'s `plan`. With the map, the plan lies in the engine's `engine.toml` ([`translation.md`](translation.md) § 6.4). The graph, a stage's identity, folder writing, the jobs and the `plan` filler rule derive a study's stages from it at prep. Nothing branches on an engine's name | [`definitions.md`](definitions.md) § 4; [`workflow.md`](workflow.md) §§ 2–5; [`geometry.md`](geometry.md) §§ 6, 8 |
| the engines that can solve a study, and whether one engine can. An engine can when its plan realises the study's mesh at each geometry order of its cases, and, with the map, when its `engine.toml` lists the study's formulation | `models/study.py`'s `solvers` and `takes`, over the plan's one reader (above). `takes` looks up each block's filler among its kind's filler type's declarations. `project check` reads them and shows them as a fact of each study (the person's decision). `study list`, `study prep --engine` and the engine each `study prep` action asks for read them alike. They are never drawn on the flowchart | [`models.md`](models.md) § 5.1; [`workflow.md`](workflow.md) § 2.2 |
| the values an action asks of the person before it runs | Its `fills`, each a request field's whole fill (`view.Fill.of`). For a state table's action, they are its row's `fills`, each a field of its operation's request, checked when the table loads. Where its subject narrows what a field may take, as `study.solvers` narrows the engines to those that can solve a study, the fill's fragment is a closed list of those names: `Fill.of(…, choices=…)` (`schema.narrowed`). A state table's comes from its binding's `choices`, read from the subject's facts | [`web.md`](web.md) § 7.2; [`core.md`](core.md) § 7 |
| a calculation folder's runs, their files and their state | `jobs/runs.py`, the run door. What a run left, apart from what its launch copied in, is `jobs/folders.py`'s `own_files`, since it reads the run's copy of `prepared.json`, whose model lies there, above the run door | [`jobs.md`](jobs.md) § 5 |
| the job still going that runs or holds a folder, whether one runs inside a folder, and the addresses of ended jobs under a folder that moved | `jobs.addresses.running`. `jobs.addresses.inside(folder)` is the one containment test: a project folder's `held`, a demo's, and an archive's left-out run use it. A job launched on another host that shares the home counts as running, since it cannot be asked from here. `jobs.addresses.moved(folder, to)` relocates or forgets them, as a step of every move's plan, and never another host's | [`jobs.md`](jobs.md) § 5.4; [`projects.md`](projects.md) § 7 |
| the run a stage read from another: a share's newest run, finished and taken at launch, the run `--from` names, or the run another share's run read, `through` it | `job launch` finds each share. Normally it is its folder's newest run, which must be finished; an older run never stands in. For a folder launched alone, it is the run `--from` names: any run of a stage it reads, one not finished read with a warning. For a share read `through` another, it is the run that run's `shared.json` names. `job launch` checks the share's SHA-256, and makes the link of a share `placed` by its fixed name. It writes `shared.json` into the run it fills: the run each share was read in, and whether `--from` named it or which run led to it, as the stage programs' documents declare. `case list`, `study flow` and `case show` show it in words; the person never reads it as JSON. A stage's identity never holds another stage's run | [`jobs.md`](jobs.md) §§ 2, 5, 5.1; [`workflow.md`](workflow.md) §§ 4, 5, 7 |
| what a built geometry holds, against what its contract promises | `geometry.steps.built` and `unheld`, over the `groups.json` that the geometry stage's check writes. `groups.json` holds each promised group's dimension and pieces, and an observe stage hands it as data. | [`geometry.md`](geometry.md) § 7 |
| whether a mesh holds what its component promises | The one check of a mesh, `stages/check_mesh.py`, every mesher's: each promised group in the region map by name, at its dimension, with elements. femkit measures nothing of the mesh. The geometry's check holds the script's own mesh to the same promise too, a second way recorded as a debt (plan § 7). | [`geometry.md`](geometry.md) § 5 |
| the groups a conversion hands its engine, and whether its report holds them | The converter's `hands`, applied by `geometry.steps.handed` into the `handed` document its stage is handed (`workflow.identity`). The one check of a report, `stages/report.py`'s `held`, holds the report to that document: each group with a region and elements; the conversion leaves out of its report a group the engine's mesh lost, and the check names it. The solve's writer is handed, with each group, whether that document holds it (`models.inputs.handed`, `form.Group.kept`). | [`geometry.md`](geometry.md) §§ 5, 8; [`models.md`](models.md) § 9.1 |
| where an engine's input puts a group | By its dimension: the frame's is a body, any other a boundary. Each engine's writer and conversion apply the rule today — Elmer's parser and `elmer/convert.py`, and Gmsh's meshing for a body's size. One helper for every engine comes with plan § 4, checklist item 14g. | [`models.md`](models.md) § 9.1; [`geometry.md`](geometry.md) § 7 |
| a line an engine cannot take, refused | The engine's writer names each such line in its form's `refused`. Once prep's stages step has asked every solve's writer, `models.inputs.writable` refuses it with them all in one refusal, `Refused` · `unsupported`, each line once. A material's dataset that is no single value and a value whose unit the engine's keyword cannot take are still refused while the stages are derived, `models.inputs.handed`, a second way that slice 5 moves into the writer's (plan § 4, T). | [`models.md`](models.md) §§ 7, 9.1 |
| a file of a project saved as typed, and the change's impact | `project save` and `workflow/impact.py`. Whether the file is unchanged since it was opened is `door.unchanged` | [`workflow.md`](workflow.md) § 10 |
| a template placed in the projects root as a demo, and replaced when femkit's template changes or the person asks | `project demos [NAME…]`, the `projects` domain's one placer. With no name, it places every missing demo and replaces every out-of-date one. It replaces a changed one only when named. It makes the copy `project new --from` makes, at `demos/<template>`, the folder's name being the layout's `demos`. A demo's state comes from the table `femkit/data/states/demo.toml` over its record's facts, and each state's next steps are its row's. A replacement moves every file that is not the shipped example's into the declared `replaced/<moment>/`, and never deletes. `env bootstrap`, below `projects`, ends with `project demos`, handed down by the registry as a maker's next steps are | [`projects.md`](projects.md) §§ 1, 4, 7; [`envs.md`](envs.md) § 7.3 |
| a project moved whole: renamed, to the trash, or back from it | `project rename`, `project remove` and `project restore`, the `projects` domain's. Each is one move that never replaces, `persist.move(…, replace=False)`. The plan refuses a move across file systems. Nothing inside is rewritten: a launch folder's maker finds its project from its own place. The trash is the layout's `trash`, `.trash/<flat name>-<moment>/` (`names.flat`, `clock.moment_name`), and femkit never empties it. Each command is a row of the project folder's table, `project_folder.toml`, and its refusals are that table's `[refuses]` | [`projects.md`](projects.md) § 7 |
| a file into a project from the page, and a project out of femkit as one file | An operation each, never a route. `project upload` is the page's alone. Its request's `upload` field is the file's description at plan, and the streamed body beside it at apply. `persist.write_stream` writes it into a folder of the person's; a part's own file is written only through `project save`'s plan. `project archive` is a changing operation. Its plan reads names and sizes alone, and its outcome is a file to take away (`FileOutcome`). Its operation's `stream`, `persist.zip_stream`, makes the file as it is read. A file grown since its plan is sent cut at its measured size, and `Operation.stream` names it in the operation's log. The archive is never written into femkit's home. The command line streams it into its own `--to`, the one function there owning that destination, never inside a folder the file is made from (`Operation.sources`). The page downloads it through a one-time address | [`api.md`](api.md) § 2.3; [`projects.md`](projects.md) § 7; [`web.md`](web.md) §§ 1, 5 |
| the way back to the projects list, and a project's actions on the page | The shell's breadcrumb, `Projects > <project> > <workspace>`. A project is shown only in a project's workspaces. Its words, and the workspace it leads back to, are the declaration's `breadcrumb`. Each project's row of `project list` carries its actions. The server builds them from `project_folder.toml`, as a graph node's are, and the one `Actions` element draws them. The page keeps no list of its own | [`web.md`](web.md) §§ 2.2, 8.1, 8.6; [`projects.md`](projects.md) § 7 |
| a copy femkit placed from its shipped data, and what of it changed since | One record shape, read and written by one module, `projects/placed.py`. It holds what was copied, the digest of femkit's files it came from, and each placed file's SHA-256, and nothing else. A demo's `.femkit/demo.json` and the global library's `materials/.femkit/shipped.json` are such records | [`projects.md`](projects.md) § 7; [`materials.md`](materials.md) § 4 |
| a path inside a project, and a project's tree walked: every file, link and folder, a link never followed | The door, `projects/door.py`, which walks the tree by one walker, `door.walk`. Inside a calculation folder, the jobs domain does | [`projects.md`](projects.md) § 6 |
| the order parts are read or checked | The layout, `layout.read_once`: by section, rank, place and name | [`projects.md`](projects.md) § 4 |
| the project layout read: by the door, the checks, the page, and `schema check`, which holds each stage kind's `brings` to it | Its one reader, `projects/layout.py` (`read` and `load`, once per invocation each). The file is never read raw, and the catalogue below it reads no layout. The folders holding no part are known by who writes them and whether they move: `Layout.person_writes`, `made` and `local`, never recomputed | [`projects.md`](projects.md) § 4; [`definitions.md`](definitions.md) § 2.3 |
| a stage kind, a mesher, a converter, an engine's plan | their declarations in `femkit/data/`, read by `definitions/` | [`workflow.md`](workflow.md) § 2; [`definitions.md`](definitions.md) § 4 |
| what fills a stage kind, how many stages it makes, the resources it asks | Each slot of the kind is stated once, by the kind or by naming its source. The slots are environment, inputs, outputs, program, check, and `before` where it has one. The source is its filler, the stage before it in its engine's plan, the input writer's form, or the part it brings. Each input role has its own source and its shape, `one` file or `many`. Where its program reads a share by a fixed name, the role is `placed`. For a share read of the run another input's run read, it is `through`. Each filler type has its rule of how one is chosen (`plan`, `request`, `chain`), read by one generic function each. It has its map of each slot to the field of its declaration that fills it, how its environment resolves, and the parts of its declaration a stage is made from, `stage_parts`. A mesher's or a converter's environment is its `provided_by`, an environment. For a kind the filler type lists in `own`, the environment is the one its declaration is: the requested engine's, as the catalogue resolves it. A femkit translator's environment is its `environment`. For the person's own translator, it is the environment its filler type names, `postprocess`, the one home of that rule. A filler type also has the programs it gives a kind's argument list by a placeholder, `programs` (`{parser}`, the engine's parser), and its flag that an engine fills it. Every `check` is a program. The kind's `per` is of a closed list: `case`; `engine`, where the engine's plan composes the kind; `reader`, by the layout's declared reading relation; and `translator`. `by_role` is stated where its program is handed each share by its role. Its `resources` is the study's table its stages ask, which is not built yet (plan § 4, checklist item 14b). All of this is stated in `stages.toml` and read by `definitions/stages.py` and the graph, never by a kind's or a filler's name. The translate kind and its filler type come with T. | [`workflow.md`](workflow.md) §§ 2.1, 3, 5; [`projects.md`](projects.md) § 4 |
| what a study varies: its cases, and each case's loop | The study's `axes` and `together` state it. An axis's values are written, or computed by its `function`. An axis makes cases where it changes what the geometry or the mesh is handed. Otherwise it is each case's loop. One rule forms both, in `femkit/models/axes.py` and `cases.py`, and there is never a branch on what an axis varies. The loop is run by the engine's plan's `[plan.solve] loop`. This is not built yet (plan § 4, checklist item 14b). | [`models.md`](models.md) §§ 5.1, 5.3; [`workflow.md`](workflow.md) § 2.1; [`definitions.md`](definitions.md) § 4 |
| a study's jobs and their resources | Prep forms the jobs from the workflow graph's boxes. There is one job for each case, and one for the study's geometries. There is one more for a case's stages that a later prep makes once the case's job was launched. Each job is a sequence of its stages' folders. Each prep forms a job that is not launched yet again whole. This is not built yet (plan § 4, checklist item 14b). The resources are the study's tables that each kind's `resources` names, by the field the study's schema declares. `schema check` checks them against that schema, reading the models' study schema that the catalogue lies below, so the study's tables are declared once. A job asks what its stages' tables ask, by [`jobs.md`](jobs.md) § 1.2's one rule, which is its one home. There are no default counts and no follow-on. What comes after a job is offered by its stages' states (`waiting`, then their job's launch), and is never stored in a launch folder. A job goes whole the first time, and a member goes alone only once it ran. A launch takes the members whose inputs finished, and names those it leaves out. The launch folder's state reads its members' readiness (`unready` while none has its inputs). A launched launch folder that is launched again continues it. | [`workflow.md`](workflow.md) §§ 5, 6; [`jobs.md`](jobs.md) §§ 1.2, 5.5 |
| what one job runs: one calculation folder, a batch, a sequence, or several jobs as one submission | The launch folder, in one shape for each. Its request, header, walk, launch record and log are declared in the jobs domain's catalogue, `femkit/data/jobs/files.toml`. A batch's members and a sequence's parts are calculation folders or, for a sequence, batches. A sequence is never inside a sequence. A submission's members are launch folders. A submission is not built yet (plan § 4, J). | [`jobs.md`](jobs.md) §§ 1.2, 4 |
| a run whose work is several engine runs: a loop's sets | A run of sets, the earlier tool's run of points. Each set is a run folder of its own below the run. The run has its index `sets.json`, its words, its state and its count. Launching it again takes over the sets done. This is one rule in the jobs domain, never a loop in a stage's program. It is not built yet (plan § 4, checklist item 14b). | [`jobs.md`](jobs.md) § 5.6; [`models.md`](models.md) § 9.1 |
| a program a stage's job runs, and the modules it runs with | Its entry in the one registry of femkit's programs, `programs.toml`. Every entry has one shape, and its key says what it is: a path for a file a stage's job runs, which states its `version` (serial, date and SHA-256 of that file alone), a name for a program an operation starts in an environment, which states a `module` or a `command`. By the path rule, a stage's program, and each module it runs with, is named by its path from `femkit/engines/`, never by its file's last name. The rule itself admits the one path outside it, `core/process.py`. Every such path is of one declared type, its shape declared once. The entry lists its modules once, each an entry of its own, and, for a runner of the person's Python, its time limit; its environment is its stage's. The two modules every such program has are marked `beside`, once. The monitor is marked by a declared flag, `every_run`: it is copied beside every run, outside every stage's identity. A program is named by its path in a kind, a filler's declaration or an engine's definition. `job prepare` copies it with its modules into the folder; the jobs domain's catalogue of files names no source of its own | [`workflow.md`](workflow.md) § 2.1; [`jobs.md`](jobs.md) § 1.1; [`envs.md`](envs.md) § 5 |
| a group's regions in an engine's mesh, as the engine names them | The report of the block of the engine's plan that makes its mesh, `mesh/report`. The block's program writes it beside the engine's mesh: Elmer's numbers from `mesh.names`, NGSolve's region names. Its check records it as its output, and holds it to the groups the conversion hands. Nothing copies it. The solve shares it, and the solve's names check holds every group name the input uses to it, before the engine runs. An observe stage reads the report its solve's run read, `through` that run, and hands it as `case.groups.<name>.regions`. With the map, it hands it as `defs.engine.groups.<name>.regions` ([`translation.md`](translation.md) § 9). The solve's input names groups, and its engine resolves the names when it runs. Elmer's is built, and NGSolve's comes with T | [`geometry.md`](geometry.md) § 8; [`models.md`](models.md) § 9.1 |
| everything engine-specific: a solver's input, its run's outcome, and its results read | The engine's package, `femkit/engines/<engine>/`, the one place an engine's formats are known: its **parser**, `parser.py`, and, for an engine whose input is a program, femkit's main loop, library and formulation modules in its `solve/`, whose `export` writes the file its read takes. It implements the one API of `femkit/engines/parsing.py`: `write`, `status` and `read`. femkit's one renderer renders and checks its form ([ADR 0027](../decisions/0027-the-translation.md) decision 22). Elmer's is built, and NGSolve's comes with checklist item 14g. With the map, its `write` is the engine's grammar, which spells what the map's rows say and decides nothing | [`models.md`](models.md) § 9.1; [`workflow.md`](workflow.md) §§ 2.1, 4; [`translation.md`](translation.md) § 7 |
| what an engine does with each key the person writes (written as stated, written another way, left out, or held back), and where its line goes | The engine's map, `femkit/data/engines/<engine>/`: its `engine.toml`, and a map for each formulation. `definitions/` loads it through the map's one schema model, and checks it when it loads. The mesh recipe's rows lie on each mesher. One list names the levels, in maps, meshers and converters. `study match` and prep apply the map; the grammar never decides. This comes with T, "The map" | [`translation.md`](translation.md) §§ 3–8 |
| the values a script of the person's reads | `defs`, the module `project.definitions`, standard library only. One function binds it: by `model_prep` for `definitions.py`, by the observe program and the translators' runner before each set's call, and otherwise from the values document in the folder the script runs in. The values document is defined in `engines/stages/documents.py`. Prep writes it into each stage's folder, with only the values the stage's scripts read. `engines/person/` owns it. This comes with T, "The map" | [`translation.md`](translation.md) § 9 |
| the names offered while the person edits a script | One list of the names under `defs`. `engines/person/` builds it from the keys, the project's `[definitions]` and an engine's map. The page's editor, `project stubs` and `project defs` read it. This comes with T, "The map" | [`translation.md`](translation.md) § 10 |
| what a solve was prepared for | Its `stage.json`. `made_from` holds what the solve is made from, each part once ([`workflow.md`](workflow.md) § 4). `prepared` holds the rest, none of those again. Each program's serial and date lie with its copy, in the folder's `prepared.json` ([`jobs.md`](jobs.md) § 3). Neither holds the solve's resources, which the request alone holds, nor the build of the environment a run entered, which the run records. The request's inputs' hashes are written from `stage.json`. `case show` shows it in words. The request's inputs' hashes come with T. | [`models.md`](models.md) § 9.4; [`workflow.md`](workflow.md) §§ 4, 7 |
| a run's outcome as the engine tells it: what the page and `case show` present for a run | The **run-status record**, `status.json` in the solve's run, in one shape for every engine (`stages/documents.py`, `status`). The engine's parser's `status` fills it. Elmer's is built, and NGSolve's comes with checklist item 14g | [`models.md`](models.md) § 9.1; [`jobs.md`](jobs.md) §§ 2, 4, block 13 |
| an engine whose input is a program telling its parser what it did | The reporting module, `femkit/engines/reporting.py`, the one writer and reader of a run's messages, `messages.jsonl`: one JSON record a line, the shape of the core's event logs, which a stage's program cannot import. A module of the main loop's entry and every parser's. femkit's main loop and library for the engine call it, and the parser's `status` reads the records, handed to the solve's check as `{messages}`. This comes with checklist item 14g, for NGSolve | [`models.md`](models.md) § 9.1; [`core.md`](core.md) § 6 |
| an engine whose input is a program: the case reaching it, and its program | The case's tables, `tables.toml`: a file of the form like any input, rendered, checked, previewed and dry-run as every input is, each value in the section its row names, under its key, as for every engine; the sections and their levels the engine's definition declares, those levels' layout in its `solve/tables.py`. femkit's programs for the solve, entries and modules of `programs.toml` in the engine's `solve/`: the main loop, running the case's steps in order, each by one call, and coupling their fields; the library, one API, each function taking a table; one module for each formulation, answering one call, never generated. A physics of the person's answers the same call. This comes with checklist item 14g | [`models.md`](models.md) § 9.1; [ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md) |
| the key a value is reported as used under, which joins what was asked to what the engine used | One function, `parsing.used`: the section and the keyword, `section :: keyword`, lower-cased. Every parser and the solve's check spell it through it; today `parsing.py` and Elmer's parser each join it. This comes with checklist item 14g | [`models.md`](models.md) § 9.1 |
| a fingerprint: of a file, of bytes, of a value | The core's three: `persist.sha256`, `persist.digest` and `persist.canonical_sha256`. A program inside a job, which cannot import the core, computes a file's with the documents module's one copy, of the same contract. No other place in femkit hashes, but the health route's proof, an HMAC and no fingerprint. Outside femkit's process, the install script, which runs before Python, computes the control environment's stamp with `sha256sum`, as `catalogue.control_digest` does, and a basic test holds the two equal, and the test runner digests the checkout itself. Each owner composes its own from these three: an environment's in `envs/fingerprints.py`, a placed copy's in `projects/placed.py`, a stage's in `workflow/identity.py` alone | [`core.md`](core.md) § 4 |
| what a stage is made from, and why it is made anew | `workflow/identity.py`, one rule for every kind: each part it depends on by its fingerprint, by its name, never folded into another's, and never femkit's code, how its environment is installed, a whole plan or a part of a declaration it does not read: the parts of its filler's declaration it reads are its filler type's `stage_parts`, each checked at load. Its ID is the SHA-256 of that list with the record's shape number. A save's impact names each part that differs, in the words each field declares | [`workflow.md`](workflow.md) § 4; [ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md) |
| which version of femkit's code made a stage | Each file femkit copies into a run is an entry of `programs.toml`, keyed by its path, and carries its version: a serial number that only goes up, its date, and the SHA-256 of its own file, held to it by a basic test. A folder's `prepared.json` records each copy's serial and date, written with the copies at every prepare, and each run keeps its own copy of it; never in what a stage is made from. `case show` prints the case's line from them | [`workflow.md`](workflow.md) §§ 2.1, 4; [`jobs.md`](jobs.md) § 3 |
| an element of a case matched against an engine's abilities and proofs | The match (`models`), one report per case and engine: the engine's map applied to the case ([`translation.md`](translation.md) §§ 2, 5). `case match`, `study match`, the solve's preview, `case list` and the graph read it alike. So does prep's hold-back of the solves that a line the engine cannot take concerns (`held_back`; one warning `match-open` per such line). The proofs of this machine's prefix are in `<prefix>/.femkit/proofs.json`, which `formulation record` writes. They are shown, and they never hold anything back. All of this comes with T. | [`models.md`](models.md) §§ 6.2, 6.3, 7 |
| a stage held back, and why | Prep alone decides it, once its input writers have run in its plan. The study's held-back record, `computed/<study>/held_back.json`, lists each held-back stage by its ID, with the finding that holds it. Every finding that holds a stage back is a warning, and prep exits 0. `study flow`, `case list`, `case show` and the page read the record, and run no writer. This comes with T | [`workflow.md`](workflow.md) § 6 |
| the engine a command names | The one request field `models.requests.engine`: its help, its choices (the catalogue's engines) and `no-such-engine`. Every command that names who solves takes it. Each command declares with it whether it is required, or whether it takes two of it. `study prep` and `study flow` are among those that require it; the one engine-free step is `project check`. An engine-keyed stage's actions carry it | [`models.md`](models.md) § 11.1 |
| a value varying in space | Either a field's formula or data. A formula is read by the one formula grammar, `Units.formula`, beside the unit grammar. Its functions are `units.toml`'s `[functions]`, and it is never evaluated. Each definition in a case's formula comes with its value and dimension, and the formula is handed to the input writer as its converted tree. Data is a definition's DataArray, with its `dims` declared, or the person's netCDF file. The one door for netCDF reads the file for its check. Its units and its coordinates' units are read there, and their factors into the engine's units are handed as converted values. The file is handed to the input writer as a reference to it, and it reaches the solve's folder as an input. Where the engine's reader takes another form, the data is also handed as the core's reader read it, and the writer renders it into that form. The models domain checks each against the field's declared `varying` and its dimension. This comes with T | [`core.md`](core.md) § 11.1; [`models.md`](models.md) § 3 |
| an engine's output turned into a standard form for a script | An output translator. Its declaration states what it takes, what standard form it gives, and, for a standard one, the environment it runs in. Its Python script has one function, `translate(source)`, whose signature is told to the one static reader. What it returns, an xarray Dataset in the form it gives, is held by the one check to that form's declaration, and kept by the one store. femkit ships it in `femkit/data/translators/`, or the person writes it, as a part kind of the project that the translate kind brings. The person's runs in `postprocess` with its project's packages, by the translator filler type's one environment rule. It runs as a stage of the `translate` kind, and takes standard forms alone. The first, `form/nodes`, is what each engine's parser's read gives. Two chains reaching one form from one type are refused: femkit's when they load, and the person's with femkit's at `project check`. Whether each form a part takes is reached is judged at prep, from each solve's form. femkit never converts the data itself. This comes with T | [`workflow.md`](workflow.md) §§ 2.2, 2.4 |
| an ability proven on a machine | `formulation verify` and `formulation record`. `formulation verify` preps each benchmark's study of a formulation in its template's demo, `demos/<template>`, in one engine, every stage at once, on this machine. It places no demo: a demo missing, out of date or changed, or no demo, is refused, naming `project demos <template>`. `formulation record` is offered once every benchmark's observe stages finished. It holds each benchmark's observables, read by the one reader, to their exact references within the benchmark's accuracy tolerance. It writes each ability whose benchmarks passed into the prefix's proof record. Its outcome is each value against its reference, never a convergence rate. A benchmark's solves hold no proof digest. This comes with T | [`models.md`](models.md) §§ 4.3, 6.3 |
| a study's results shown, and two engines' solves compared | `result show` and `result compare`, the results domain's. Each finds a study's observe stages for a machine as prep does (`--target`), and reads each case's `observables.nc` by the one reader. A comparison pairs one study's two engines' solves case by case, by the case's ID, and judges nothing. `result show` is built, and `result compare` comes with T | [`models.md`](models.md) §§ 10.1, 11.1 |
| what a case's stages read and were prepared with, shown | `case show`, the workflow's, beside `case list` and `study flow`. It shows, in words, each stage's state and folder, the run each of its runs read, from `shared.json`, and what it was prepared with: from `stage.json`, and each file of femkit's code by its serial, from `prepared.json`, the newest run's copy where it finished, else the folder's | [`workflow.md`](workflow.md) § 7 |
| the page talking to the server | `frontend/src/kernel/client.ts` alone. It forms each route by the grammar the declaration gives (`addresses`), which the web adapter and its door read too | [`web.md`](web.md) §§ 8.1, 9.1 |
| the page never a blank window: a piece of an old build gone from the server, or a view that cannot be drawn | `main.tsx`'s one answer to `vite:preloadError`, which reads the page again once per build. The shell's one holder around each workspace, `shell/Recover.tsx`, says what could not be drawn, with the control to read the page again | [`web.md`](web.md) § 9.1 |
| a file's text shown and edited, its findings at their keys, and its keys' help and suggestions | `elements/TextEditor.tsx`, on CodeMirror 6. A file's language is `kernel/editor.ts`'s `languageOf`, over the declaration's patterns. The key at a place of the text is `kernel/toml.ts`'s `keyAt` | [`web.md`](web.md) §§ 8.3, 9.2 |
| a sentence's backticks drawn as code, and a style text applied under the page's policy | `kernel/sentence.ts`, and `kernel/styles.ts`'s `adopt` | [`web.md`](web.md) §§ 9.2, 5 |
| what a shown plan's findings are about, marked on the diagrams | `kernel/marks.ts` | [`web.md`](web.md) § 2.4 |
| an action on the page | The action machine, declared in the page declaration (`action`) and run by `kernel/action.ts`. `kernel/flows.ts` keeps its dialogs apart from the press that opened them | [`web.md`](web.md) § 9.1 |
| the page's context, workspace and selection, and the address that mirrors them | `kernel/state.ts` | [`web.md`](web.md) § 9.1 |
| what the page holds while it is open: its state, its dialogs, its runs, its notices, its marks and its scheme | Each is a store of the one kernel primitive, `kernel/store.ts` | [`web.md`](web.md) § 9.1 |
| a key the page answers | the declaration's `shortcuts`, bound by `kernel/keys.ts` to the page's command | [`web.md`](web.md) §§ 8.1, 9.1 |
| a context's choices, and a document's address in the viewer | `kernel/choices.ts`, and `kernel/documents.ts` | [`web.md`](web.md) §§ 8.1, 2.3 |
| the scheme chosen, light or dark, and the notices kept | `kernel/scheme.ts`, over the declared schemes, and `kernel/notify.ts` | [`web.md`](web.md) §§ 10.2, 9.2 |
| a value written as TOML text on the page: a key's allowed value as its file writes it, in the text editor's help and suggestions | `kernel/toml.ts`'s `write` | [`web.md`](web.md) § 8.3 |
| what the bundle carries before any token: the gate's words, the mark, and the addresses | `frontend/src/generated/bundle.json`, written by `schema docs` from the declaration | [`web.md`](web.md) § 8.1 |
| something the page shows | the element of its vocabulary model (§ 9.2 of [`web.md`](web.md)) | [`web.md`](web.md) § 9.2 |
| a sentence the page says of what it draws: a wire, a port of an opened block, or a help's place in the manual | The declaration's `sentences`: the first of a list whose placeholders the values fill, picked by `kernel/declared.ts`'s `sentence` | [`web.md`](web.md) § 8.1 |
| a design value: colour, space, type, motion | `femkit/data/web/theme.toml`, loaded by the one theme model in `definitions/`. Its one writer writes it as custom properties: into `tokens.css` by `schema docs`, and the person's theme by `config theme` | [`web.md`](web.md) §§ 10.1, 10.3 |
| the page's theme the person chooses: a colour, a size, any value the theme holds | The shipped declaration, `theme.toml`, is the one home of every value's name, help and femkit's value. The person's `<config>/theme.toml` is in exactly its format, laid over it key by key. The `config` domain reads it, as user configuration, and the one theme model in `definitions/` checks it; an entry with a finding is left out. One read-only operation, `config theme`, answers with what the person's file changes, as the text the one writer of the tokens writes, and with its findings. page.toml names it for the page to ask when it loads, and the command line prints it. `kernel/theme.ts`'s `wear` applies it through `kernel/styles.ts`'s `adopt` | [`web.md`](web.md) § 10.3; [`config.md`](config.md) § 3.3 |
| femkit's defaults, written for the person to copy back | `config init` writes each, only where it is absent or differs, and reports it `created`, `kept` or `rewritten`. `<config>/config.toml.default` is the settings file's template as it ships, each key already under its help. `<config>/theme.toml.default` comes from the shipped theme, and `<config>/theme-colorblind.toml.default` from the shipped preset. Each key stands under the help femkit's theme gives it, written by the one writer of such a file, `persist.commented_text` (`definitions/theme.py`, `template`, `preset_template`). femkit never reads them | [`config.md`](config.md) §§ 3.2, 3.3 |
| the page's workspaces and context, each kind's icon, each word's colour, the canvas and its wires, the schemes, the forms of an address, the page's controls, its own words (`says`, `sentences`) and its door's (`door`), the keys it answers, and the operation it asks at load for the person's theme | `femkit/data/web/page.toml`, checked when it loads (`page.load`) | [`web.md`](web.md) § 8.1 |
| a sentence femkit says of its own, written as data: the command line's, a state's, a place's, the run script's, a stage's card's, or the page's, with its placeholders the values it is filled with | Its table of words, read by that table's model. The command line's is `commandline.toml`. A state's are its table's `[states]`, `[refuses]` and `[tasks]`. A place's is `where.toml`. The run script's are `jobs/files.toml`'s `[stops]` and `[holds]`. A stage's card's are `stages.toml`'s `[next]`, `[closing]` and `[shown]`. The page's are `page.toml`'s `says`, `sentences` and `door`. Each field is typed by the values it names, `schema.templated`. A state table's is checked against its binding's values, and the run script's at use. The page's and its door's are checked against the page's own lists, `page.TEMPLATES` and `page.DOOR_TEMPLATES`, at load. `text.said` fills them, and `kernel/declared.ts` fills the page's own sentences | [`core.md`](core.md) §§ 2.1, 7 |
| the command groups: each one's title, sentence, manual chapter, icon and accent, in the order of work, read by the command line and the page alike | `femkit/data/groups.toml`, loaded by the catalogue (`catalogue.groups`). `schema check` holds it to the operations, one to one | [`api.md`](api.md) § 6; [`web.md`](web.md) § 8.1 |
| the command line's own words (its own options, its question for consent, its headings, what its progress says, the mark a finding's line opens with, where in its file a finding is, and the theme templates' prose `config init` writes), and the chapter each command's help ends with | `femkit/data/commandline.toml`, read by one model, `core/commandline.py`'s `CommandLine` (`commandline.declared()`), and checked by `schema check`. A command's chapter is its verb's `manual` | [`api.md`](api.md) §§ 2, 4 |
| a help, a field's or a declared key's, wherever it is shown: an option's, a template's comment, a form's field, or the page's help of a key | `schema.help_text`, the one builder. `schema.described` makes a field's help with it, and `DeclaredKey.help` a declared key's. A help is its sentence and its closed values, never a chapter of the manual | [`core.md`](core.md) § 2 |
| where the person reads more: the manual's chapter, said once at the end of a command's help and at the head of a file femkit ships or writes with each key under its help, and, on the page, a field's own section, where the manual explains it beyond its sentence | `schema.pointer`. A file's head is read by `persist.head`, and `help_findings` holds it to its kind's chapter. A field's own section is its `manual` annotation, read by `view.explained` alone and opened by `Chapter.of` | [`core.md`](core.md) §§ 2, 4; [`projects.md`](projects.md) § 7; [`web.md`](web.md) § 7.1 |
| a verb or a state machine's binding found by its name | What femkit's start hands down: `view.provide` (by `registry.register_verbs`) and `states.provide` (the bindings of the registry's `MACHINES`). `view.verb` and `states.bindings` read them. A lookup before the start is a defect. A machine past another is found through its binding, `Binding.past` | [`api.md`](api.md) § 6; [`core.md`](core.md) § 7 |
| which surface offers an operation: the command line, the page | its `surfaces`, read by `registry.offered` | [`api.md`](api.md) § 2 |
| a file the server must load before it serves: the configuration, the declaration | `server/startup.register` | [`web.md`](web.md) § 4 |
| a file generated from femkit's models and declarations: the reference pages, the page's schemas, icons and tokens, and the install script's data | `reference.py`, written by `schema docs`, and checked by the reference test. The install script's data, `scripts/install-env-data.sh`, is shell assignments that `envs/control.py`'s `script_data` writes, so the script parses no TOML and no JSON | [`definitions.md`](definitions.md) § 2.3; [`envs.md`](envs.md) § 8 |
| a design value read by the page's code: a breakpoint, a duration | `kernel/tokens.ts`'s `measure` | [`web.md`](web.md) § 10.1 |
| a colour by a block word, a group or a severity | the element's `data-shows`, `data-group` and `data-severity`, bound in `tokens.css` | [`web.md`](web.md) § 10.1 |
| a workspace's or a panel's document, built from the context | `kernel/document.ts` | [`web.md`](web.md) § 9.1 |
| the operations running, and their progress | `kernel/runs.ts` | [`web.md`](web.md) § 9.1 |

### 5.1 Every fingerprint: where it is made, kept and checked

This is a map, for the person's reading. Each rule lives in the contract
its row links to, and only there. A fingerprint is a SHA-256: of a file, of
bytes, or of a value (the row "a fingerprint" above). Each one guards one
thing alone, and never holds another's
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
        JP["a prepare: job prepare,<br/>or study prep's"]
        JL["job launch"]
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
        SJ[("stage.json<br/>the stage's folder")]
        PJ[("prepared.json<br/>the stage's folder")]
        RJ[("prepared.json, shared.json,<br/>outputs.json — each run")]
        PT[("programs.toml<br/>femkit's own")]
    end
    EI --> MF
    PR --> MR
    PD --> PL
    SP --> KV
    SP --> CJ
    SP --> SJ
    JP --> PJ
    JL --> RJ
    RN --> RJ
    MF -.->|"its state, as env list says it"| PR
    MF -.->|"outdated or unchecked:<br/>model_prep refused"| SP
    MR -.->|"not installed or not ready there:<br/>a warning"| JP
    PL -.->|"changed or out of date:<br/>replaced only when asked"| PD
    MT -.->|"the table changed:<br/>a finding"| PC
    KV -.->|"the definitions changed:<br/>computed again"| SP
    CJ -.->|"another ID: a new case"| SP
    SJ -.->|"another ID:<br/>a new stage, a new folder"| SP
    PJ -.->|"a file changed since, by hand or not:<br/>stale, launch refused"| JL
    RJ -.->|"a shared file changed:<br/>launch refused"| JL
    RJ -.->|"what the run ran"| CS
    PT -.->|"a newer serial: marked"| CS
```

| what it guards | made by, and kept in | checked by | where it differs | the rule |
|---|---|---|---|---|
| a source archive an environment builds from | its definition's `[[sources]]`, as `sha256` | `env install`, as it downloads it, and before it uses a cached copy | the download is not kept; the step fails | [`envs.md`](envs.md) § 4.1 |
| what an environment installs: its packages, sources and builds | `env install`, in the environment's `.femkit/manifest.json` | every read of the environment's state: `env list`, `doctor`, and each command that starts a program in it, as `study prep` starts `model_prep` | `outdated`: that program is refused | [`envs.md`](envs.md) §§ 6.1, 2.1 |
| an environment's checks, and the code that judges them | `env validate`, in `.femkit/checks.json` | the same reads | `unchecked`: the same | [`envs.md`](envs.md) §§ 6.1, 2.1 |
| what a machine has installed: each environment's state, and its install fingerprint, kept for the person and never compared | `job probe --write`, in the machine's record, from `env list` | each prepare reads the state | a warning, never a refusal | [`jobs.md`](jobs.md) § 3, step 4 |
| a proof of an ability: everything it rests on, the environment's install fingerprint among them | `formulation record`, in the environment's `.femkit/proofs.json` | each match of a case against the engine | `unproven` again. Not built yet (plan § 4, T) | [`models.md`](models.md) § 6.3 |
| a copy femkit placed from its shipped data: a demo, the materials library's first copy | `project demos`, in the demo's `.femkit/demo.json`; for the library, the first `project new` or `project demos` that finds none, in `materials/.femkit/shipped.json`. Each holds the digest of femkit's files it came from, and each placed file's SHA-256 | each read of a demo's state: `project list`, the page, `project demos`' plan and `formulation verify`; for the library, `project check` | `changed` or `out_of_date`; replaced only when asked | [`projects.md`](projects.md) § 7; [`materials.md`](materials.md) § 4 |
| a material's table | the importer, or the person who pastes it, in the material's `material.toml`, as `sha256` | `project check` | a finding, `digest-differs` | [`materials.md`](materials.md) § 3 |
| what a study's computed definitions rest on: the study, `definitions.py`, the `[definitions]` table | `study prep`, in `computed/<study>/definitions.nc`, compared by its `kept_digest`. The environment's install fingerprint is written beside them for the person, and never compared | every reader before it uses them: `study prep`, `study flow`, `case list`, `study list`, a save's impact | computed again by `study prep`; the others wait for it | [`models.md`](models.md) § 3 |
| a case | `study prep`, in `cases/<study>/<id>/case.json`. Its ID is the SHA-256 of that file's canonical JSON | `study prep`, to know a case it wrote already | a new case | [`models.md`](models.md) § 5.3 |
| what a stage is made from: each part it depends on, by its name | `study prep`, in the stage's `stage.json`, as `made_from`. Its fingerprint, with the record's shape number, is the stage's ID, and names its folder | `study prep` and the graph form each ID and look for its folder. A save's impact compares the old and the new | a new stage, in a new folder; the old one stays | [`workflow.md`](workflow.md) § 4 |
| what a calculation folder holds: its request, its scripts, `machine.toml`, and each file of femkit's code copied in | each prepare, in the folder's `prepared.json`, written last | every read of the folder's state: `job launch`, `job status`, and every reader above the jobs domain | `stale`: a launch is refused; prepare again | [`jobs.md`](jobs.md) §§ 3, 5.5 |
| which version of femkit's code each copy is | `programs.toml`: each file's serial, date and SHA-256, held to its file by a basic test. Each prepare records each copy's serial in `prepared.json` | `case show`, against the record of each stage it shows | marked, `(now N)` or `(gone now)`; nothing else changes | [`jobs.md`](jobs.md) § 3; [`workflow.md`](workflow.md) § 7 |
| what a run ran | `job launch` copies the folder's `prepared.json` into the run, with the files it names | `case show`, for a stage whose newest run finished | marked, as above | [`jobs.md`](jobs.md) § 3; [`workflow.md`](workflow.md) § 7 |
| what one stage hands another | the run's check, in `outputs.json`: each output's SHA-256. `job launch`, in the reading run's `shared.json`: the run each share was read in, and its SHA-256 there | `job launch`, before the run that reads the share goes | refused, `shares-changed` | [`jobs.md`](jobs.md) §§ 2, 5 |

The request's inputs' own SHA-256s, which a launch would hold them to
(`input-changed`), are not built yet (plan § 4, T;
[`jobs.md`](jobs.md) § 3).

Beside the workflow, femkit guards its own working the same way:

| what it guards | made by, and kept in | checked by | where it differs | the rule |
|---|---|---|---|---|
| the plan the person saw | the plan's SHA-256, `Plan.digest`, which the page holds with its apply | the page's apply, which plans the request again | refused, `plan-differs`; nothing is written | [`api.md`](api.md) § 3 |
| a file the page's editor opened | its SHA-256 when the page opened it, in `project save`'s request | `project save` | refused, `file-changed`; nothing is written | [`projects.md`](projects.md) § 7 |
| a file uploaded from the page | its size and SHA-256, in `project upload`'s plan | `project upload`, as the file arrives | refused, `upload-differs`; nothing is written | [`projects.md`](projects.md) § 7 |
| the page's bundle | `web build`, in `static/build.json`: the SHA-256 over the declared sources, and of each bundle file | a basic test, without Node.js | the test fails; `web build` | [`web.md`](web.md) § 3 |
| the page's declaration and schemas the bundle was built from | `schema docs`, in the bundle; the server answers its own with `GET /api/page` | the page, when it loads | the page says it is newer than its server, with the step that restarts it | [`web.md`](web.md) §§ 8.1, 9.1 |
| a default file `config init` writes for the person to copy | `config init`, against the text it would write now | `config init` | `rewritten`; else `kept` | [`config.md`](config.md) § 3.2 |
| the code a test result is about | the test runner, `tools/testrun.py`, in each run's log: the digest of every file git keeps | `testrun.py status` | the count is said to be of other code | [`testing.md`](testing.md) § 4.5 |
| the control environment | the install script, in `<prefix of femkit>/.femkit/control.sha256`: the SHA-256 of `channels.txt` then `control.txt` | the install script, and `doctor` | `outdated`: the install script rebuilds it | [`envs.md`](envs.md) § 2.4 |

## 6. Adding a piece — what it takes, and nothing more

Each piece is made of declarations and the one ways above. Below, what is
never written by hand is said.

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
- **A stage kind, a mesher, a converter**:
  - its declaration in `femkit/data/` ([`workflow.md`](workflow.md) § 2).
    A kind's declaration states its slots, each stated or naming its
    source, its `filled_by`, `per` and `resources`, and the conceptual
    steps it may realise. A filler type's declaration states its rule of
    how one is chosen, from the closed list, the field of its declaration
    that fills each slot, and whether an engine fills it. A converter's
    states its `gives` and `partitions`;
  - its program under `femkit/engines/`, an entry of `programs.toml` by its
    path with the modules it runs with, and its documents' kind;
  - a new artifact type in `artifacts.toml`;
  - a stage kind's icon in `page.toml`, which refuses to load without it.

  No branch is written for a kind or a filler type, and no job, batch or
  count is named in code.
- **An engine's plan**: its `[plan]` in its environment definition
  ([`definitions.md`](definitions.md) § 4), and the meshers and
  converters it names, each a declaration with its program. The `[plan]`
  states:
  - the routes that realise the mesh, each block a kind with its filler,
    and a node of its own before the solve;
  - how its solve runs a case's loop (`[plan.solve] loop`);
  - each recipe key's status and setting.

  No branch is written on the engine's name. The plan adds no stage kind of
  its own, unless a block that no kind realises is needed; that block is
  then a kind, as above. With the map (plan § 4, T, "The map"), the `[plan]`
  lies in the engine's `engine.toml` ([`translation.md`](translation.md)
  § 6.4).
- **An engine's parser**:
  - one module, `femkit/engines/<engine>/parser.py`, implementing the
    unified API of `engines/parsing.py`;
  - an entry of `programs.toml` by its path, with the modules it runs with;
  - its declared fixtures, which the one generic test of every parser runs;
  - in the engine's environment definition, `parser` and what its input is
    written from ([`models.md`](models.md) §§ 6.1, 9.1);
  - for an engine whose input is a program, femkit's main loop for it, its
    library, its tables' layout and its formulation modules, in `solve/`,
    entries and modules of `programs.toml`, the main loop named in its
    definition's `[parser]`, `solve`.

  No module outside the engine's package learns the engine's formats, and
  nothing branches on its name. Adding an engine is adding its package and
  its declared plan. With the
  map (plan § 4, T, "The map"), `parser` and what the input is written from
  lie in the engine's `engine.toml` and its maps, and the environment
  definition keeps `engine` and how it is installed
  ([`translation.md`](translation.md) §§ 3, 11).
- **A formulation, in an engine whose input is a program**: its module,
  `solve/formulations/<formulation>.py`, answering the one `parts` call
  with femkit's library: an entry of `programs.toml` with its own serial,
  named among the main loop's modules. No line of the main loop or the
  library names it.
- **A function a field's formula may call**:
  - its row in `units.toml`'s `[functions]`: its name, its arguments, and
    how a dimension passes through it ([`core.md`](core.md) § 11.1);
  - each engine's spelling of it in its syntax table, measured against the
    formula's values at given points, its ability declared once it is
    measured ([`models.md`](models.md) § 6.1).
- **An output translator** is engine-neutral. It takes:
  - its declaration: the standard form it takes and the one it gives, and,
    for one femkit ships, its environment;
  - its script, a file of the person's Python (below), in
    `femkit/data/translators/` or the project. Its one function's
    signature, `translate(source)`, and its return, an xarray Dataset in the
    form it gives, are declared once, and told to the one static reader and
    the one check. The person's own translator is a part that the translate
    kind brings, run in `postprocess`.

  It has no program or check of its own (with T;
  [`workflow.md`](workflow.md) § 2.4).
- **A standard form**: its artifact type in `artifacts.toml`, with its
  dimensions, coordinates, variables and units. The one check holds a
  parser's read and a translator's return to it.
- **A group of operations** (a new first word of a command): its row in
  `femkit/data/groups.toml`, with its title, sentence, manual chapter, icon
  and accent token, placed in the order of work ([`api.md`](api.md) § 6;
  [`web.md`](web.md) § 8.1). `schema check` refuses an operation of no group,
  and a group of no operation.
- **A program in an environment**: its entry in `programs.toml`. An
  operation that starts it starts it through `envs/inside.py`; a stage that
  runs it runs it by its run script ([`envs.md`](envs.md) § 5;
  [`workflow.md`](workflow.md) § 2.1).
- **A file of the person's Python**:
  - its part kind's row in the layout, naming the file by its fixed name
    ([`projects.md`](projects.md) § 4);
  - its program in `engines/person/`, declared with its time limit in
    `programs.toml`: by its name for one an operation starts, and by its
    path for one a stage's job runs;
  - its environment, where its step declares it (§ 5);
  - the signature its functions must have, and the modules it may import,
    handed to the one static reader;
  - what each function returns, a typed value, held by the one check and
    kept by the one writer of typed values (§ 5).

  There is no second runner, reader, check or store.
- **An environment**: its definition, `femkit/data/environments/<name>.toml`:
  its packages, its own `[toolchain]` where it builds, its sources, builds
  and checks, each check with its `timeout` and reason
  ([`envs.md`](envs.md) § 3). An engine's adds its engine package. No code
  names it: the catalogue, the state machine, the install's steps and the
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
