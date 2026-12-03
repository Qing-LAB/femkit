# The framework — layers and where each rule lives

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** package layout, dependency direction, and the map from a
concern to the contract that governs it

## The short version

| rule | § |
|---|---|
| Packages depend downward only: **surfaces → registry → domains → core** | 1 |
| The **core** is the one implementation of files, processes, locks, logs, schemas and state machines ([`core.md`](core.md)) | 2 |
| Every operation is declared once and served by **generic surfaces** ([`api.md`](api.md)) | 2 |
| **State is observed, never stored**; each machine is one closed table | 3 |
| Importing a module probes nothing, reads no user file, starts no process and writes nothing | 1 |
| **One way per concern**: each concern's one mechanism, and what adding a piece takes, listed — found before any helper is written, its row added with any new mechanism | 5, 6 |
| A **request** is the person's, a **record** is the machine's, an **outcome** is what happened: execution runs the request; what the record measured is shown and never vetoes it; a statement missing, contradicting, or naming what the record does not list is refused; the outcome says what the machine did | 4 |

## 1. Packages and layers

```text
femkit/
├── core/          building blocks (core.md); operation types (api.md)
├── data/          shipped definitions (definitions.md)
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
│                  conversions its plan names, and its **parser**, `parser.py`, the
│                  one module that knows the engine's formats. By the one API,
│                  `parsing.py`, the parser has a write, a status and a read. The
│                  write runs in femkit's own process at prep, with the standard
│                  library alone. The status is the solve stage's check. The read is
│                  the read stage's program. Elmer's is built, and NGSolve's comes
│                  with T. `form.py` is the one home of the form's schema: what a
│                  parser's write is handed and what it returns. It is also the home
│                  of the markers femkit renders into an input and, with T, of the
│                  one speller of a field's formula by an engine's syntax table.
│                  `reporting.py` (slice 2) holds the messages a script engine's
│                  solve tells its parser.
├── schedulers/    readers of each scheduler kind's answers (jobs.md § 7)
├── definitions/   models and loader of the shipped definitions
├── config/        user configuration (config.md)
├── envs/          environment lifecycle; the one door into an environment, from the clean
│                  start `data/process.toml` declares (envs.md)
├── jobs/          machine records and the probe; this machine's setup (`doctor`,
│                  `env bootstrap`); job requests, preparation, run scripts, runs
│                  (jobs.md) — built for a machine without a scheduler
├── projects/      the projects root, a project's tree and the one door to it:
│                  every path, every read; the check frame every part kind's check
│                  is handed; what femkit writes into a project (projects.md) —
│                  built
├── materials/     the property list, the material format, libraries, importers,
│                  a property's data for a case (materials.md) — built but a case
│                  taking a dataset at a variable's value (plan § 4, M9)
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
├── results/       proofs, a case's observables read back, comparisons, analyses
│                  (models.md § 6.3, § 10) — `result show` built; proofs,
│                  comparisons and analyses not yet (plan § 4, T, M9)
├── server/        `serve`: the web server's verbs, state machine, supervisor,
│                  pidfile and log (web.md § 4); `web build`, the page's
│                  bundle (web.md § 3)
├── registry.py    the one list of operation modules, of part-schema modules, of the modules
│                  handing the jobs domain something and of those binding a state machine; what
│                  the server loads before it starts, handed to it (api.md § 6)
├── reference.py   `schema check|docs`: they span every domain (definitions.md § 2.3)
├── page.py        the page declaration, checked against the operations, and the
│                  declaration's words bound to the theme's tokens (web.md
│                  §§ 8.1, 10.1); the one theme model lies in `definitions/`,
│                  below every domain that reads it, femkit's theme and the
│                  person's alike
├── cli/           the generic command-line adapter (api.md § 4)
└── web/           the generic flask adapter (web.md), run in the `web`
                   environment; its built front end
scripts/install-env.sh  the install script (envs.md § 7) — the only shell code
tools/             developer tools that import nothing from femkit (testing.md § 4)
```

| layer | packages | may import |
|---|---|---|
| core | `core` | the standard library and declared third-party libraries |
| programs and readers | `engines`, `schedulers` | the standard library, `femkit.core.process`, `femkit.core.clock` and their own package only — a scheduler's readers, which run in the control process, `femkit.core.units` too, and `femkit.core.schema`'s `Measure`, the value it measures — because their programs run inside an environment that holds no femkit dependency — a check program also imports what its environment provides (ngsolve, mpi4py, …); an engine never imports another engine. Lowest of the domains, so the loader of the definitions reads their registries directly. A program run in a stage's job is stricter (below) |
| domains | `definitions`, `config`, `envs`, `jobs`, `projects`, `materials`, `geometry`, `models`, `workflow`, `results`, `server` | core, the programs and readers, and any domain earlier in this list |
| registry | `registry.py`, `reference.py`, `page.py` | every domain |
| surfaces | `cli`, `web` | everything below; never each other |

**One way to do each thing.** Decided by the person; under rule 7, every machine observed from facts is a
table in `femkit/data/states/` ([`core.md`](core.md) § 7). Each rule below
has one home, held by design where it can be — a module never given a
project's folder cannot form a path in it — and
by each milestone's independent review, which reads the source against it; no
test reads code ([`testing.md`](testing.md) § 3):

1. in the control process, only `core/persist.py` opens or writes a file —
   code that runs inside an environment (`engines/`) holds to its own
   package's one writer, since it imports nothing of femkit's but `process`
   and `clock`;
2. only `projects` forms a path inside a project ([`projects.md`](projects.md) § 6) —
   inside a calculation folder the door hands over, under `runs/`, the jobs
   domain writes, as it does in any calculation folder, and its run script
   writes its runs ([`jobs.md`](jobs.md) §§ 1–5);
3. only `core/units.py` reads a quantity or converts a unit
   ([`core.md`](core.md) § 11) — every value an engine's input writer is
   handed among them, converted before the writer sees it by the one rule
   of [`models.md`](models.md) § 9.1, so no engine converts one;
4. only the property list names a material property — femkit's name for it,
   and each source's ([`materials.md`](materials.md) § 1); an engine's
   keyword for it is a row of that engine's translation table, beside its
   conditions, and nowhere else ([`models.md`](models.md) § 6.1);
5. only a declared importer reads another library's format
   ([`materials.md`](materials.md) § 7);
6. only an engine's input writer says what that engine's input holds — its
   form — and only femkit's one renderer turns a form into text
   ([`models.md`](models.md) § 9.1);
7. every rule, table and state machine that can be data is data
   (`femkit/data/`, [`definitions.md`](definitions.md) § 1); code gathers facts
   and does the work.

- The control process never imports a solver library; engine code that needs
  one runs inside the engine's environment as a subprocess. An engine's input
  writer needs none — it turns a case's facts into the form of its input,
  which femkit renders as text — and runs in femkit's own process at prep,
  so the plan holds the input ([`models.md`](models.md) § 9.1).
- **A program run in a stage's job** — a stage program in `engines/stages/`,
  an engine's conversion — runs where femkit's packages
  are not importable: beside it lie the two modules every such program has,
  `documents.py` (`engines/stages/`) and `process.py` (`core/process.py`,
  standard library only by design), declared once in `programs.toml` — and
  the modules its entry there names, those of `engines/person/` beside a program that
  runs the person's code ([`workflow.md`](workflow.md) § 2.1) — and it
  imports
  the standard library, what its environment provides, and those, by those
  names — nothing else of femkit's. It starts a process only through `process.run`; it writes a
  document only through `documents.write`, and a file in another program's
  format — a mesh — only through the library whose format it is, to a name
  beside it renamed in whole. `job prepare` copies the program and its two
  modules into the calculation folder, and `job launch` from there into each
  run ([`jobs.md`](jobs.md) § 1.1); the monitor, `engines/stages/monitor.py`,
  an entry of `programs.toml` too, travels the same way, a standard-library
  program.
- Importing a module probes nothing, reads no user file, starts no process and
  writes nothing; work starts when a function is called.
- One name per domain: the contract of package `p` is `docs/contracts/p.md`.
  `api.md` covers `registry`, `cli` and `core/operations.py`; `web.md`
  covers `web`, `server` and the page in `frontend/`; `testing.md` covers
  `tests/` and `tools/`. One exception: `doctor` and
  `env bootstrap` are declared in `jobs/setup.py`, because they read and write
  the machine record, and their rules are `envs.md` § 6.1–6.2, because they set
  up environments; the control environment's own machine is the envs domain's,
  `envs/control.py`.
  One more exception, until its own contract is written: `results` is
  governed by `models.md` § 6.3 and § 10.

## 2. Where each concern is governed

| concern | contract |
|---|---|
| schemas and loading, directories, persistence, locks, event logs, state-machine primitive, process runner, refusals, issues, units | [`core.md`](core.md) |
| operation declaration, requests and results, plan/apply, context, CLI conventions, exit codes | [`api.md`](api.md) |
| routes, access, serving, the page: its vocabulary, declaration, layers, elements and styles | [`web.md`](web.md) |
| shipped definitions and kinds | [`definitions.md`](definitions.md) |
| configuration | [`config.md`](config.md) |
| environments, installs, the install script | [`envs.md`](envs.md) |
| a project's tree, its parts, addresses, the one door, the check frame, what femkit writes into a project | [`projects.md`](projects.md) |
| the property list, materials, libraries, importers | [`materials.md`](materials.md) |
| the geometry script's contract, mesh recipes, the groups of a built geometry, the mesh's check, and how each engine's plan realises the mesh | [`geometry.md`](geometry.md) |
| the line between a study's structure and its translation; the building blocks and how the chosen engine's plan composes them into a study's stages, each block's own environment, artifacts, meshers' and converters' place in them, a study's workflow graph, a stage's identity, state, folder writing and jobs | [`workflow.md`](workflow.md) |
| an engine's plan, as a declaration | [`definitions.md`](definitions.md) § 4.8 |
| a project's definitions: their tables, and `definitions.py` read without running it. Its functions run in `model_prep` by femkit's program there, which is declared in `programs.toml`. The models domain runs them through the envs domain's one door ([`envs.md`](envs.md) § 4.4), in `project check` and in `study prep`. An axis's values are computed among them. Each study's values are kept. The row also covers a typed value, a definition's and an observable's, and the one store. | [`models.md`](models.md) § 3 |
| calculations: physics, studies, observables parts, cases, formulations, environment abilities and proofs, the match report, customizations, preparation, results and analyses | [`models.md`](models.md) |
| machine records and the probe, calculation folders, run scripts, runs, the jobs launched from a machine, the monitor, schedulers | [`jobs.md`](jobs.md) |
| tests and the test runner | [`testing.md`](testing.md) |

The rules every change follows, whatever package it touches, are
[`../process/conventions.md`](../process/conventions.md).

## 3. State machines

Built: the control environment ([`envs.md`](envs.md) § 7), an environment
([`envs.md`](envs.md) § 3), an install's steps ([`envs.md`](envs.md) § 4), the
web server ([`web.md`](web.md) § 4), a record of this machine
([`jobs.md`](jobs.md) § 9.3) and a part of a project
([`projects.md`](projects.md) § 8), a project folder and a demo in the projects root ([`projects.md`](projects.md) § 7) — each but an install's steps declared as
data ([`core.md`](core.md) § 7), a run ([`jobs.md`](jobs.md) § 5.2) and a
calculation folder ([`jobs.md`](jobs.md) § 5.5) and a stage
([`workflow.md`](workflow.md) § 6) among them. A case's results are
stages — the stages its engine's plan composes after its geometry, its
solve and each read and observe after it — each its state the stage
table's, `waiting` among them ([`workflow.md`](workflow.md) § 6;
[`models.md`](models.md) §§ 9.5, 10.1); `held_back`, a fact prep computes
and records, and the translate stages are not built yet (T); a study's prep is the state of each of its stages (`to_prep`, [`workflow.md`](workflow.md) § 6); a launch folder's state reads its members' readiness ([`jobs.md`](jobs.md) § 5.5). The test runner's tier-run states ([`testing.md`](testing.md)
§ 4.4) are a machine outside femkit.

Every one follows these rules. In Python the primitive that enforces them is
[`core.md`](core.md) § 7, and an install's steps are a fold over its event log
([`core.md`](core.md) § 6); the install script and the test runner follow the
same rules without importing femkit:

- **Observed.** State is computed from durable facts by one pure function each
  time it is asked; it is never written beside those facts.
- **One closed table.** A closed set of states; ordered observation rules that
  end in `otherwise`, so no observation falls through; the actions each state
  allows.
- **Refused before acting.** An action the state does not allow is refused
  with exit code 2 and the allowed actions as the next commands.
- **One source of "next".** Doctor, refusals and hints read the same table.
- **Event logs for steps.** Progress, failure, interruption and resume are
  folds over an operation's append-only log; one atomic write commits the
  result.

The page's own machines — an action's run and the page's state
([`web.md`](web.md) § 9.1) — hold nothing durable; they keep the one closed
table, and live in the page.

## 4. Requests, records and outcomes

Every resource question — ranks, threads, memory, wall time, GPUs, which
environment — has three owners, and each answers only its own part:

| | owner | written by | says |
|---|---|---|---|
| **request** | the person | `job.toml`, a command's options (`env validate --gpu`) | what this work asks for |
| **record** | the machine | `job probe` on that machine ([`jobs.md`](jobs.md) § 9) | what the machine offers, as measured |
| **outcome** | what happened | the work itself: its exit, its log, its markers, what the scheduler granted | what the machine actually did |

- **Execution runs the request, and its outcome proves it.** A check, a
  validate or a run does what was asked and nothing else; no probe decides
  whether it runs. Nothing falls back silently: work that asks for a GPU shows
  it used one — a GPU check's expectations require the device to have done the
  work ([`definitions.md`](definitions.md) § 5.2), and a run asking for GPUs
  stops at its start, saying so, when it sees none ([`jobs.md`](jobs.md) § 4).
  When the machine cannot do what was asked, the outcome says so with the
  reason and its log, so "no GPU was granted" and "the GPU build is broken"
  read differently.
- **Preparation compares the request with the record and shows the
  comparison; it never vetoes it.** What the record says the machine cannot
  do is a warning `Issue` ([`core.md`](core.md) § 10) with the numbers — every
  limit the request is over and the node groups that would hold it — and the
  work is prepared as asked. The machine, or its scheduler, decides; its
  answer is the outcome.
- **What is refused is a missing statement, or one that contradicts the record**: a
  value the work needs that was stated nowhere, a name the record does not
  list (a queue, a target), two statements that contradict each other, a
  record whose `settings` no longer match this machine, a record that lists
  nothing a request could name (no queues on a machine with a scheduler,
  naming the probe that renews it), or an environment to install whose CUDA
  toolkit needs a newer driver than the record measured, since what it builds
  could not run here (the driver is the machine's; femkit never changes it) —
  not built: the record holds no driver version yet (plan § 4, M1).
  These are `Refusal`s
  ([`core.md`](core.md) § 9) — a contradicting statement a `UsageError`, a
  record that no longer matches `Refused` — because nothing could be prepared
  correctly from them.
- **A request is a count, never a model.** A GPU ask is how many; which card,
  which node and whether it works are the machine's. The record keeps the card
  it measured and shows it; nothing compares it. What a run landed on — host,
  and the GPU model with no count — is recorded in the run's `started.json`
  ([`jobs.md`](jobs.md) § 4).
- **A silence is not a limit.** A limit the record does not state, or states
  as `unknown`, is not counted against a request.
- **Every resource is stated.** A request has no default resource. What it
  does not state is refused when the work needs it, and never filled in.
  Each stage of a study asks only what the study's table for its kind
  states. A job asks what its stages ask, by [`jobs.md`](jobs.md) § 1.2's
  one rule (the person's earlier rule: "explicit job config is the only way
  allowed"; [`workflow.md`](workflow.md) § 5;
  [ADR 0032](../decisions/0032-one-job-per-case.md) decision 9).


## 5. The one way — for each concern

Each concern has one mechanism, and every caller uses it. Before a helper is
written, its concern is found here; a concern that is not here gains its
mechanism in the owner the table names — the core where every domain needs
it — and a row here, in the same change; never a local copy
([`conventions.md`](../process/conventions.md) § 2). The review holds it.

| concern | the one way | contract |
|---|---|---|
| a file written | `persist.atomic_write_text`, `persist.write_json`, `persist.write_toml` — temp, fsync, rename | [`core.md`](core.md) § 4 |
| a file femkit wrote, read back | `persist.read_record(file, model)` — absent, read, or why not; its `schema` stated — a netCDF file of the one store among them (below) | [`core.md`](core.md) § 4 |
| a declared file loaded | `schema.load_toml`, `schema.load_text` — every number exact, every problem at its key; a key the install script reads without a TOML parser held to its one line by its field's `line` extra | [`core.md`](core.md) § 2; [`envs.md`](envs.md) § 7 |
| the names a field may take from declared data — the importers, environments, templates, engines | `schema.provide` at start, `schema.choices` to read them | [`core.md`](core.md) § 2; [`api.md`](api.md) § 6 |
| what a lower layer is handed from above it at femkit's start — a part schema, its check and its keys; what gives the packages the projects declare; a maker's next steps, the project a launch folder lies in, the step a machine's setup ends with | the registry, `registry.operations`: what each module of `PARTS` registers, one shape, `REGISTERS` (`checking.Registration`), filled with what it has — registered with the door and the check frame by `registry.register_parts`, by the module's name, the call a test makes for a part kind of its own under a name of its own, each lower layer handed every name's whole and the same name registered again replacing what it registered, and its `packages`, the project file's — each project file read alone, by the door's read of one part's file on its own (`door.read_alone`, [`projects.md`](projects.md) § 6), and its `[postprocess]` through its schema, never the project opened (`models/project.py`, `declared`) — handed to the envs domain by `envs.state.provide`, which only `env install` reads; and what the jobs domain is handed from above it, in one declared shape, as a part kind's `Registration` is: each module of the registry's `HANDING` declares `HANDS`, a `jobs.makers.HandDown` filled with what it has — its `makers`, each a `jobs.makers.MakerSteps`, the operation a launch folder's `maker.json` names and its one function of next steps (`study prep`'s, the workflow's; `formulation verify`'s, the results domain's, with T); its `places`, what a launch folder's own place gives its maker's action, the project it lies in; its `setup`, the step a machine's setup ends with, `project demos` — handed by `registry.register_hands`, by the module's name, the call a test makes for its own under a name of its own, through the one `jobs.makers.provide`, every name's at once, held in that one module, which `job launch`, `job status`, a `done` launch folder and `env bootstrap` ask, never storing an answer | [`api.md`](api.md) § 6; [`definitions.md`](definitions.md) § 4.7; [`jobs.md`](jobs.md) § 1.1; [`envs.md`](envs.md) § 6.2; [`testing.md`](testing.md) § 2.1 |
| a key a part's file may hold, and its help — on hover, as a suggestion | `checking.keys` → `view.Field.keys`, from the part schema and the `keys` each module of the registry's `PARTS` registers; a JSON schema fragment, `schema.fragment` | [`web.md`](web.md) § 8.3 |
| a field declared | its schema model, once — `as_quantity`, `as_reference`, `as_path`, the extras of [`core.md`](core.md) § 2 — never a second list of fields | [`core.md`](core.md) § 2 |
| a quantity read | `Units.measure` — `{value, unit}`, a plain number or a definition's name, exact | [`core.md`](core.md) § 11 |
| a value shown | `Units.shown`, in a study's display units | [`core.md`](core.md) § 11 |
| the line a key of a TOML text stands at | `persist.key_line`; for a part's file, the door's `line_of` | [`core.md`](core.md) § 10 |
| what a key of a part's file is, in the person's words — the comment they wrote above it, a definition's or an observable's `long_name` in the one store | the door's `comment`, over `persist.key_comments` | [`models.md`](models.md) § 3 |
| a unit converted | `core/units.py` alone; memory's letters `units.MEMORY_LETTERS`; every value an engine's input writer is handed converted by the models domain as it builds what the writer is handed, by the one rule [`models.md`](models.md) § 9.1 states — the coordinates' one scaling, from the component's frame unit to the engine's length unit, and the factors of a field's data, converted values among them, never scaled back; an angle into radians by the one exact radian conversion, `d * pi / 180`; a field's formula handed as its tree, converted by `Units.converted`, its operators kept, each engine spelling them by its declared syntax table through the one speller in `engines/form.py` — a field's data and formula with T | [`core.md`](core.md) §§ 11, 11.1; [`models.md`](models.md) § 9.1 |
| a process started, signalled, awaited | `core/process.py` | [`core.md`](core.md) § 8 |
| an operation's steps recorded, and its progress, failed step or interruption read back | `core/eventlog.py` — the log and its one fold | [`core.md`](core.md) § 6 |
| a step shown under what is done to its subject — an environment's tasks in `env install` | the step's `under`, the heading it stands under, set by its plan and said once above the steps after it that share it by every renderer of steps — `Plan.text` and the command line's progress, each by `Step.opens`, the page's `Steps`, which `Plan` and `Progress` show their steps by, grouping them by `kernel/steps.ts`'s `beneath`; a run's own steps handed to the page in its start line | [`api.md`](api.md) §§ 3, 4.4; [`web.md`](web.md) §§ 1, 9.2 |
| a folder of femkit's — its home, and the config, locks, cache, state and runtime folders derived from it; the checkout | `core/dirs.py`: `home()` and `folders()`, from the one rule `femkit/data/home.toml` declares — the variable, its default, each folder's place — loaded by its model, `core/homerule.py`'s `HomeRule`, through the one TOML reader and checked by `schema check`, which the install script reads too, no copy of its own; the `femkit` link outside the home the install script's, where it lies recorded beside the `femkit` command, `<prefix of femkit>/.femkit/control.link`, and reported by `doctor`, never a variable | [`config.md`](config.md) § 2; [`envs.md`](envs.md) § 7 |
| a run apart from the person's — a test, a check by hand, the manual's tool | a home of its own — `FEMKIT_HOME`, or for the manual's tool a home folder of its own with `FEMKIT_HOME` unset — and, for a test that needs them, definitions of its own through its context: another folder for the same code, never a variable or branch of femkit's for a test, no name of femkit's replaced | [`config.md`](config.md) § 2; [`testing.md`](testing.md) § 2.1 |
| the definitions an operation reads, and a definition of a test's own | the context's one field, `Context.definitions`, filled by one function, `Context.from_process`, from the shipped folder, `dirs.definitions()`, for every surface; every reader of shipped data reading under it alone, the one list in definitions.md § 2.2, `schema.provide`'s givers among them; a test's context made by the same function with its own copy | [`api.md`](api.md) § 2.4; [`definitions.md`](definitions.md) § 2.2; [`testing.md`](testing.md) § 2.1 |
| the time now, as femkit writes it | `core/clock.py` | [`core.md`](core.md) § 1 |
| a subject held | `locks.subject_lock` | [`core.md`](core.md) § 5 |
| a request refused — a field missing, a word no number, a key it does not take, two fields that contradict each other | `Operation.request_from`, one refusal for both surfaces (`operations.refused`), each field as written by `commandline.written`; two that contradict each other said by `commandline.contradicting`, with no next step | [`api.md`](api.md) § 4; [`core.md`](core.md) § 9 |
| an operation | a `Verb` (name, request, `on_machine`, `effect` — the one statement of whether it reads, changes or removes) in `<domain>/requests.py`; `@operation` with `observe`/`plan`/`apply`, and `outcome` where its plan foresees what it would show; the runner holds the locks, checks the basis, carries the plan's issues | [`api.md`](api.md) §§ 2–3 |
| a request read from the command line, an `Action` written as one | `core/commandline.py` | [`api.md`](api.md) § 4 |
| what a result shows | its `report`, built from its own fields — `Text`, `Code`, `Table` from its row model, `Graph`, `Next`; one renderer per surface | [`web.md`](web.md) § 7.7 |
| a refusal | a kind of `core/errors.py` with its `code`, `subject`, `next` and the `issues` it rests on | [`core.md`](core.md) § 9 |
| a finding | an `Issue`, at its file, line and key; a refusal as one by `Issue.of`, placed at its part's file, key and line by `door.finding_of`, built on it — never `Issue(code=exc.code …)` by hand | [`core.md`](core.md) § 10 |
| a finding at a line of the person's Python — what the static reader finds, a `Fault` | `checking.at_line`, the check frame's one maker: an error at the file's line, its subject the file's address, `<kind>:<name>@<file>`, so its part counts it (`Opened.owner`) | [`projects.md`](projects.md) § 6; [`models.md`](models.md) §§ 3, 5.2 |
| a next step | a subject's next step is its state table's row (`Machine.next`, `[next_from]`) — the one source; `view.command` writes the `Action` naming an operation, which a table's row and a refusal naming what clears it both use; for another machine `view.at`; never a remedy written by hand; a job's next steps, at its launch, its status and its `done`, its maker's, asked of the maker (above) and read from its stages' rows | [`core.md`](core.md) § 7, [`web.md`](web.md) § 7.2; [`jobs.md`](jobs.md) § 1.1 |
| a step needing a setting, and its refusal while the setting is unset | `config/settings.py` — `asking`, `setting`, `options`, read from the field's declaration; `unset_refusal`, `Unstated` · `setting-unset` about the first key unset, raised by every step needing one; a setting another domain reads, read there beside the others — `launcher`, `build_jobs`, `upload_limit` | [`config.md`](config.md) § 3.2 |
| a subject's state, what code does in it, and what it refuses | a state table in `femkit/data/states/`, its `[tasks]` and `[does]`, and its `[refuses]`; the bound machine from `catalogue.machine`, `Machine.does`, `Machine.require` | [`core.md`](core.md) § 7 |
| whether a record is this machine's | `record.of_this_machine` | [`jobs.md`](jobs.md) § 3 |
| a call into an environment — a manager command, femkit's programs, the person's `definitions.py`, `observe.py` and translators, a check, a build step, `web build`'s npm, the web server's supervisor and child, a run script the jobs domain writes | the clean start declared in `femkit/data/process.toml` — what passes, what is removed, how a scheduler kind's declared shell function passes, the system `PATH` — and each scheduler kind's `passes` and `functions`, read by its one owner, `envs/start.py`: `begin` for a process femkit starts (the manager's own commands, `Manager.environment`; a command inside an environment, `envs/inside.py`), `clean` for the invocation's, `lines` for a run script's shell (block 8) — the install script writing the same lines from the same data; femkit's own process, through the `femkit` command and the install script's forward, isolated (`-I`) and keeping the shell but what `femkit_sheds` names, so it sees the machine it probes (`own_lines`); then the manager's own `run -n <name>` or activation by the name; never `PATH` or a library path set by hand, never a list of variables in code | [`envs.md`](envs.md) § 4.4; [`jobs.md`](jobs.md) § 4 |
| femkit's own Python program on an environment's Python — the web server's supervisor and child, a check program — started | `dirs.femkit_argv`, the module run with `-P`, and `dirs.femkit_env` over the clean start (`start.clean`, above): the door's one addition, the checkout alone as `PYTHONPATH`, never a filter of its own | [`envs.md`](envs.md) §§ 4.4, 7; [`core.md`](core.md) §§ 3, 8 |
| an environment's name with the manager, and where it lies | the one naming rule, `femkit/data/naming.toml` — `femkit`, `femkit-<name>` — read by `catalogue.managed` and the install script; its prefix the listed one the manager names so — its own name for it, or in one of its `envs_dirs` under the name — `Manager.prefix`, never formed nor taken from a listed path's last step; a folder in its way it does not list, `Manager.orphan` | [`envs.md`](envs.md) §§ 1, 3 |
| test tooling nothing needs to use femkit — the web tier's browser and its driver | an `opt_in` reason on each record of the environment's definition that the tests run in — a conda or pip package, or a step — never a second list; taken only with `--with-dev-tools`, the opt-in pip packages by the environment's own pip inside the prefix and each opt-in step through the manager's `run`, the browser inside the prefix, no elevated privilege; each item's presence read off disk — a package by its record, a step by the file it `leaves` — doctor's `opt-in:` row and `env list` saying what is absent and the command, never counted against ready; a test needing it skipping, naming the command | [`definitions.md`](definitions.md) § 4.1; [`envs.md`](envs.md) §§ 4.1, 6; [`testing.md`](testing.md) § 1 |
| the person's own manager settings that would change what goes into an environment | the manager kind's `settings`: each set aside by the flags its solving commands carry, or refused before any create — `Manager.settings`, `install.refuse_settings`; what was set aside recorded in the manifest | [`envs.md`](envs.md) § 4.4 |
| a program run inside an environment | `envs/inside.py`, the program declared in `programs.toml`; whether the environment may be used, `envs.state.usable` | [`envs.md`](envs.md) §§ 3.3, 4.4 |
| the lines that enter an environment — in a run script, bootstrap's lines, the line that opens an output | `envs/manager.entering`: the machine's preamble, then the activation of the environment by its name | [`envs.md`](envs.md) § 6.2, [`jobs.md`](jobs.md) § 4 |
| a document crossing into an environment | its program's documents module — `engines/stages/documents.py` for the stages, the observe stage's among them, `engines/person/definitions.py` for the definitions — each kind its schema and one writer | [`models.md`](models.md) § 9.1 |
| the person's Python run — `definitions.py`, `observe.py`, an output translator's script | femkit's program for it in `engines/person/`, declared with its time limit, the one home of that limit, in the one registry of femkit's programs, `programs.toml` — the definitions' by its name, which an operation starts through `envs/inside.py`; the observe program's, `person/observing.py`, and the translators' runner's, `person/translating.py`, by their paths, which a stage's job runs by its run script; its environment the one home its step gives it — the definitions' entry (`model_prep`), a stage's slot in `stages.toml` (`postprocess` for observe and for a translator the person writes; one femkit ships, its declaration's, T), never both; it runs each script in one process of its own and holds what each function returns to its type — built for `definitions.py` and `observe.py`; the translators with T | [`models.md`](models.md) §§ 3, 5.2, 8.4; [`workflow.md`](workflow.md) § 2.1 |
| a file of the person's functions read without running it — their names, their imports, what each reads | `engines/person/functions.py`, the one static reader, told the signature each function must have — none for a definition's, one argument for an observable's — what its file may import: its environment's declared modules, and for `observe.py` its project's packages — and the tables of the object a function is handed first whose reads it tracks, through each function it calls: `observe.py`'s `case.defs` and `case.groups`, held to its `takes` | [`models.md`](models.md) §§ 3, 5.2 |
| a value a function of the person's returned — a number or an xarray DataArray — held to its declaration: its type, its dimensions, a coordinate for each, every value finite; never its physical dimension, the person's promise | `engines/person/values.py`, the one check of a typed value | [`models.md`](models.md) § 3 |
| every declared output femkit keeps — a study's computed definitions, a case's observables, what an output translator gives | the one store, the one door for netCDF: one writer, `engines/person/values.py`, inside the environment that computed them, and one reader in the control process, `persist.read_record`; a file of the store named `.nc` | [`models.md`](models.md) §§ 3, 10.1; [`core.md`](core.md) § 4 |
| the closest of the names there are — "did you mean `x`?" | `core/schema.py`, `nearest` — compared by each of a name's `forms` — and `meant`, the end of a finding's sentence, as `shown` writes the name; a schema's unknown key, a unit, a name a part cites alike | [`core.md`](core.md) § 2 |
| the environment an engine solves in, and an environment's `-cuda` twin by GPUs | the catalogue (`definitions/catalogue.py`): `engines`, each engine `study prep --engine` may name with the engine environment whose definition declares it — one alone, two declaring one refused when they load; the twin, `with_gpus`, where GPUs are asked, which a job's environment takes too | [`definitions.md`](definitions.md) §§ 2.2, 4, 4.5; [`jobs.md`](jobs.md) § 3, step 4 |
| what the flowchart shows, and what it never shows — the structure, and no engine-specific instance | the description's graph, `project graph`, built from the parts alone: no node, fact, tag or overlay of an engine, a stage or a match line; every stage instance, its folder and its job derived from the chosen engine's plan and drawn by `study flow --engine` alone | [`../design.md`](../design.md); [`workflow.md`](workflow.md) § 1; [`web.md`](web.md) § 2.2 |
| how a conceptual step becomes an engine's stages: which building blocks realise it, in what order and environment, which steps merge or split, how its solve runs a case's loop, and how each option of the description maps onto the engine's settings | the engine's plan, `[plan]` in its environment definition, read by one function, `definitions/meshers.py`'s `plan`; the graph, a stage's identity, folder writing, the jobs and the `plan` filler rule derive a study's stages from it at prep, never a branch on an engine's name | [`definitions.md`](definitions.md) § 4.8; [`workflow.md`](workflow.md) §§ 2–5; [`geometry.md`](geometry.md) §§ 6, 8 |
| the engines that can solve a study — those whose plan realises its mesh at each geometry order of its cases — and whether one engine can | `models/study.py`, `solvers` and `takes`, over the plan's one reader (above), `takes` looking each block's filler up among its kind's filler type's declarations: read by `project check`, which shows them as a fact of each study (the person's decision), `study list`, `study prep --engine` and the engine each `study prep` action asks for alike — never drawn on the flowchart | [`models.md`](models.md) § 5.1; [`workflow.md`](workflow.md) § 2.2 |
| the values an action asks of the person before it runs | its `fills`, each a request field's whole fill (`view.Fill.of`); for a state table's action, its row's `fills`, each a field of its operation's request, checked when the table loads; where its subject narrows what a field may take — the engines that can solve a study, `study.solvers` — the fill's fragment a closed list of those names, `Fill.of(…, choices=…)` (`schema.narrowed`), a state table's from its binding's `choices`, read from the subject's facts | [`web.md`](web.md) § 7.2; [`core.md`](core.md) § 7 |
| a calculation folder's runs, their files and their state | `jobs/runs.py`, the run door | [`jobs.md`](jobs.md) § 5 |
| the job still going that runs or holds a folder; whether one runs inside a folder; the addresses of ended jobs under a folder that moved | `jobs.addresses.running`; `jobs.addresses.inside(folder)`, the one containment test — a project folder's `held`, a demo's, an archive's left-out run — a job launched on another host that shares the home counted as running, since it cannot be asked from here; `jobs.addresses.moved(folder, to)`, which relocates or forgets them, a step of every move's plan, never another host's | [`jobs.md`](jobs.md) § 5.4; [`projects.md`](projects.md) § 7 |
| the run a stage read from another — a share's newest run, which must be finished, taken at launch; the run `--from` names; or the run another share's run read, `through` it | `job launch`, which finds each share in its folder's newest run, which must be finished — an older run never stands in — or, for a folder launched alone, the run `--from` names — any run of a stage it reads, one not finished read with a warning — or, for a share read `through` another, the run that run's `shared.json` names — checks its SHA-256, makes the link of a share `placed` by its fixed name, and writes into the run it fills `shared.json`, the run each was read in and whether `--from` named it or which run led to it, declared in the stage programs' documents; shown in words by `case list`, `study flow` and `case show`, never read as JSON by the person; a stage's identity never holds another's run | [`jobs.md`](jobs.md) §§ 2, 5, 5.1; [`workflow.md`](workflow.md) §§ 4, 5, 7 |
| what a built geometry holds, against what its contract promises | `geometry.steps.built` and `unheld`, over the `groups.json` that the geometry stage's check writes. `groups.json` holds each promised group's dimension and pieces, and an observe stage hands it as data. | [`geometry.md`](geometry.md) § 7 |
| whether a mesh holds what its component promises | The one check of a mesh, `stages/check_mesh.py`, every mesher's: each promised group in the region map by name, at its dimension, with elements. femkit measures nothing of the mesh. The geometry's check holds the script's own mesh to the same promise too, a second way recorded as a debt (plan § 7). | [`geometry.md`](geometry.md) § 5 |
| the groups a conversion hands its engine, and whether its report holds them | The converter's `hands`, applied by `geometry.steps.handed` into the `handed` document its stage is handed (`workflow.identity`). The one check of a report, `stages/report.py`'s `held`, holds the report to that document: each group with a region and elements; the conversion leaves out of its report a group the engine's mesh lost, and the check names it. The solve's writer is handed, with each group, whether that document holds it (`models.inputs.handed`, `form.Group.kept`). | [`geometry.md`](geometry.md) §§ 5, 8; [`models.md`](models.md) § 9.1 |
| where an engine's input puts a group | By its dimension: the frame's is a body, any other a boundary. Each engine's writer and conversion apply the rule today — Elmer's parser and `elmer/convert.py`, and Gmsh's meshing for a body's size. One helper for every engine comes with slice 2 (plan § 4, T). | [`models.md`](models.md) § 9.1; [`geometry.md`](geometry.md) § 7 |
| a line an engine cannot take, refused | The engine's writer names each such line in its form's `refused`. Once prep's stages step has asked every solve's writer, `models.inputs.writable` refuses it with them all in one refusal, `Refused` · `unsupported`, each line once. A material's dataset that is no single value and a value whose unit the engine's keyword cannot take are still refused while the stages are derived, `models.inputs.handed`, a second way that slice 5 moves into the writer's (plan § 4, T). | [`models.md`](models.md) §§ 7, 9.1 |
| a file of a project saved as typed, and the change's impact | `project save`; `workflow/impact.py`; the file unchanged since opened, `door.unchanged` | [`workflow.md`](workflow.md) § 10 |
| a template placed in the projects root as a demo, and replaced when femkit's template changes or the person asks | `project demos [NAME…]`, the `projects` domain's, the one placer: with no name, every missing demo placed and every out-of-date one replaced, a changed one only when named; the copy `project new --from` makes, at `demos/<template>`, the folder's name the layout's `demos`; its state by the table `femkit/data/states/demo.toml` over its record's facts, each state's next steps its row's; a replacement moving every file not the shipped example's into the declared `replaced/<moment>/`, never deleting; `env bootstrap`, below `projects`, ending with `project demos`, handed down by the registry as a maker's next steps are | [`projects.md`](projects.md) §§ 1, 4, 7; [`envs.md`](envs.md) § 6.2 |
| a project moved whole — renamed, to the trash, or back from it | `project rename`, `project remove`, `project restore`, the `projects` domain's: one move that never replaces, `persist.move(…, replace=False)`, a move across file systems refused by the plan; nothing inside rewritten, a launch folder's maker finding its project from its own place; the trash the layout's `trash`, `.trash/<flat name>-<moment>/` — `names.flat`, `clock.moment_name` — never emptied by femkit; each a row of the project folder's table, `project_folder.toml`, its refusals that table's `[refuses]` | [`projects.md`](projects.md) § 7 |
| a file into a project from the page, and a project out of femkit as one file | an operation each, never a route: `project upload`, the page's alone, its request's `upload` field the file's description at plan and the streamed body beside it at apply, written by `persist.write_stream` into a folder of the person's, a part's own file only through `project save`'s plan; `project archive`, a changing operation whose plan reads names and sizes alone and whose outcome is a file to take away (`FileOutcome`), made as it is read by its operation's `stream`, `persist.zip_stream` — a file grown since its plan sent cut at its measured size, `Operation.stream` naming it in the operation's log — never written into femkit's home — the command line streaming it into its own `--to`, the one function there owning that destination, never inside a folder the file is made from (`Operation.sources`), the page downloading it through a one-time address | [`api.md`](api.md) § 2.3; [`projects.md`](projects.md) § 7; [`web.md`](web.md) §§ 1, 5 |
| the way back to the projects list, and a project's actions on the page | the shell's breadcrumb, `Projects > <project> > <workspace>`, a project shown only in a project's workspaces, its words and the workspace it leads back to the declaration's `breadcrumb`; each project's row of `project list` carrying its actions, built by the server from `project_folder.toml` as a graph node's are and drawn by the one `Actions` element — no list of the page's | [`web.md`](web.md) §§ 2.2, 8.1, 8.6; [`projects.md`](projects.md) § 7 |
| a copy femkit placed from its shipped data, and what of it changed since | one record shape, read and written by one module, `projects/placed.py`: what was copied, the digest of femkit's files it came from, each placed file's SHA-256, nothing else — a demo's `.femkit/demo.json`, the global library's `materials/.femkit/shipped.json` | [`projects.md`](projects.md) § 7; [`materials.md`](materials.md) § 4 |
| a path inside a project; a project's tree walked — every file, link and folder, a link never followed | the door, `projects/door.py`, its tree by one walker, `door.walk`; inside a calculation folder, the jobs domain | [`projects.md`](projects.md) § 6 |
| the order parts are read or checked | the layout, `layout.read_once` — section, rank, place, name | [`projects.md`](projects.md) § 4 |
| the project layout read — by the door, the checks, the page, and `schema check`, which holds each stage kind's `brings` to it | its one reader, `projects/layout.py` (`read`, `load`, once per invocation each), never the file read raw: the catalogue below it reads no layout; the folders holding no part by who writes them and whether they move, `Layout.person_writes`, `made` and `local`, never recomputed | [`projects.md`](projects.md) § 4; [`definitions.md`](definitions.md) § 2.3 |
| a stage kind, a mesher, a converter, an engine's plan | their declarations in `femkit/data/`, read by `definitions/` | [`workflow.md`](workflow.md) § 2; [`definitions.md`](definitions.md) § 4.8 |
| what fills a stage kind, how many stages it makes, the resources it asks | Each slot of the kind is stated once, by the kind or by naming its source. The slots are environment, inputs, outputs, program, check, and `before` where it has one. The source is its filler, the stage before it in its engine's plan, the input writer's form, or the part it brings. Each input role has its own source and its shape, `one` file or `many`. Where its program reads a share by a fixed name, the role is `placed`. For a share read of the run another input's run read, it is `through`. Each filler type has its rule of how one is chosen (`plan`, `request`, `chain`), read by one generic function each. It has its map of each slot to the field of its declaration that fills it, and how its environment resolves. A mesher's or a converter's environment is its `provided_by`, an environment. For a kind the filler type lists in `own`, the environment is the one its declaration is: the requested engine's, as the catalogue resolves it. A femkit translator's environment is its `environment`. For the person's own translator, it is the environment its filler type names, `postprocess`, the one home of that rule. A filler type also has the programs it gives a kind's argument list by a placeholder, `programs` (`{parser}`, the engine's parser), and its flag that an engine fills it. Every `check` is a program. The kind's `per` is of a closed list: `case`; `engine`, where the engine's plan composes the kind; `reader`, by the layout's declared reading relation; and `translator`. `by_role` is stated where its program is handed each share by its role. Its `resources` is the study's table its stages ask, which is not built yet (plan § 4, checklist item 14b). All of this is stated in `stages.toml` and read by `definitions/stages.py` and the graph, never by a kind's or a filler's name. The translate kind and its filler type come with T. | [`workflow.md`](workflow.md) §§ 2.1, 3, 5; [`projects.md`](projects.md) § 4 |
| what a study varies: its cases, and each case's loop | The study's `axes` and `together` state it. An axis's values are written, or computed by its `function`. An axis makes cases where it changes what the geometry or the mesh is handed. Otherwise it is each case's loop. One rule forms both, in `femkit/models/axes.py` and `cases.py`, and there is never a branch on what an axis varies. The loop is run by the engine's plan's `[plan.solve] loop`. This is not built yet (plan § 4, checklist item 14b). | [`models.md`](models.md) §§ 5.1, 5.3; [`workflow.md`](workflow.md) § 2.1; [`definitions.md`](definitions.md) § 4.8 |
| a study's jobs and their resources | Prep forms the jobs from the workflow graph's boxes. There is one job for each case, and one for the study's geometries. There is one more for a case's stages that a later prep makes once the case's job was launched. Each job is a sequence of its stages' folders. Each prep forms a job that is not launched yet again whole. This is not built yet (plan § 4, checklist item 14b). The resources are the study's tables that each kind's `resources` names, by the field the study's schema declares. `schema check` checks them against that schema, reading the models' study schema that the catalogue lies below, so the study's tables are declared once. A job asks what its stages' tables ask, by [`jobs.md`](jobs.md) § 1.2's one rule, which is its one home. There are no default counts and no follow-on. What comes after a job is offered by its stages' states (`waiting`, then their job's launch), and is never stored in a launch folder. A job goes whole the first time, and a member goes alone only once it ran. A launch takes the members whose inputs finished, and names those it leaves out. The launch folder's state reads its members' readiness (`unready` while none has its inputs). A launched launch folder that is launched again continues it. | [`workflow.md`](workflow.md) §§ 5, 6; [`jobs.md`](jobs.md) §§ 1.2, 5.5 |
| what one job runs: one calculation folder, a batch, a sequence, or several jobs as one submission | The launch folder, in one shape for each. Its request, header, walk, launch record and log are declared in the jobs domain's catalogue, `femkit/data/jobs/files.toml`. A batch's members and a sequence's parts are calculation folders or, for a sequence, batches. A sequence is never inside a sequence. A submission's members are launch folders. A submission is not built yet (plan § 4, J). | [`jobs.md`](jobs.md) §§ 1.2, 4 |
| a run whose work is several engine runs: a loop's sets | A run of sets, the earlier tool's run of points. Each set is a run folder of its own below the run. The run has its index `sets.json`, its words, its state and its count. Launching it again takes over the sets done. This is one rule in the jobs domain, never a loop in a stage's program. It is not built yet (plan § 4, checklist item 14b). | [`jobs.md`](jobs.md) § 5.6; [`models.md`](models.md) § 9.1 |
| a program a stage's job runs, and the modules it runs with | its entry in the one registry of femkit's programs, `programs.toml`, one shape for every entry, which states by one field what it is — `path` for a program a stage's job runs, `module` or `command` for one an operation starts in an environment; by the path rule, a stage's program and each module it runs with named by its path from `femkit/engines/`, never by its file's last name, the one path outside it, `core/process.py`, admitted by the rule itself; every such path of one declared type, its shape declared once; its modules listed once and, for a runner of the person's Python, its time limit, its environment its stage's; the two modules every such program has declared there once; the monitor marked by a declared flag, `every_run` — copied beside every run, outside every stage's identity; named by path in a kind, a filler's declaration or an engine's definition; copied with its modules into the folder by `job prepare`, the jobs domain's catalogue of files naming no source of its own | [`workflow.md`](workflow.md) § 2.1; [`jobs.md`](jobs.md) § 1.1; [`envs.md`](envs.md) § 4.4 |
| a group's regions in an engine's mesh, as the engine names them | the report of the block of the engine's plan that makes its mesh, `mesh/report`, written by its program beside the engine's mesh — Elmer's numbers from `mesh.names`, NGSolve's region names — and recorded as its output by its check, which holds it to the groups the conversion hands; nothing copies it: the solve shares it, and its names check holds every group name the input uses to it before the engine runs; an observe stage reads the report its solve's run read, `through` that run, and hands it as `case.groups.<name>.regions`; the solve's input names groups, its engine resolving names when it runs — Elmer's built, NGSolve's with T | [`geometry.md`](geometry.md) § 8; [`models.md`](models.md) § 9.1 |
| everything engine-specific — a solver's input, its run's outcome, its results read | the engine's **parser**, `femkit/engines/<engine>/parser.py`, the one place an engine's formats are known, implementing the one API of `femkit/engines/parsing.py` — `write`, `status`, `read` — its form rendered and checked by femkit's one renderer ([ADR 0027](../decisions/0027-the-translation.md) decision 22) — Elmer's built, NGSolve's with T | [`models.md`](models.md) § 9.1; [`workflow.md`](workflow.md) §§ 2.1, 4 |
| what a solve was prepared for | Its `stage.json`. `made_from` holds, once, the case's values the solve is handed, its engine, environment, fingerprint and writer digest. Those values include its loop's sets, and never the case's ID. `prepared` holds the rest, none of those again. Neither holds the solve's resources, which the request alone holds. The request's `prepared_for` and inputs' hashes are written from `stage.json`, and `prepared.json` records `stage.json`'s hash. `case show` shows it in words. The request's `prepared_for` and inputs' hashes come with T. | [`models.md`](models.md) § 9.4; [`workflow.md`](workflow.md) §§ 4, 7 |
| a run's outcome as the engine tells it — what the page and `case show` present for a run | the **run-status record**, `status.json` in the solve's run, one shape for every engine (`stages/documents.py`, `status`), filled by its parser's `status` — Elmer's built, a script engine's with T | [`models.md`](models.md) § 9.1; [`jobs.md`](jobs.md) §§ 2, 4, block 13 |
| a script engine telling its parser what it did | the reporting module, `femkit/engines/reporting.py`, which the script femkit writes calls and its parser's `status` reads — with T, for NGSolve | [`models.md`](models.md) § 9.1 |
| an element of a case matched against an engine's abilities and proofs | The match (`models`), one report per case and engine. `case match`, `study match`, the solve's preview, `case list` and the graph read it alike. So does prep's hold-back of the solves that a line the engine cannot take concerns (`held_back`; one warning `match-open` per such line). The proofs of this machine's prefix are in `<prefix>/.femkit/proofs.json`, which `formulation record` writes. They are shown, and they never hold anything back. All of this comes with T. | [`models.md`](models.md) §§ 6.2, 6.3, 7 |
| a stage held back, and why | prep alone decides it, its input writers having run in its plan: the study's held-back record, `computed/<study>/held_back.json`, each held-back stage by its ID with the finding that holds it — every finding that holds a stage back a warning, prep exiting 0 — which `study flow`, `case list`, `case show` and the page read, running no writer — with T | [`workflow.md`](workflow.md) § 6 |
| the engine a command names | the one request field `models.requests.engine`: its help, its choices — the catalogue's engines — and `no-such-engine`, taken by every command that names who solves, each command declaring with it whether it is required or two of it — `study prep` and `study flow` among the required, the one engine-free step being `project check`; an engine-keyed stage's actions carrying it | [`models.md`](models.md) § 11.1 |
| a value varying in space | a field's formula, read by the one formula grammar, `Units.formula`, beside the unit grammar, its functions `units.toml`'s `[functions]`, never evaluated, each definition in a case's formula with its value and dimension, handed to the input writer as its converted tree; or data — a definition's DataArray, its `dims` declared, or the person's netCDF file, read by the one door for netCDF for its check, its units and its coordinates' read there and their factors into the engine's units handed as converted values, and handed to the input writer as a reference to its file, which reaches the solve's folder as an input — and, where the engine's reader takes another form, as the data the core's reader read, which the writer renders into that form; each checked by the models domain against the field's declared `varying` and its dimension — with T | [`core.md`](core.md) § 11.1; [`models.md`](models.md) § 3 |
| an engine's output turned into a standard form for a script | an output translator: its declaration — what it takes, what standard form it gives, and for a standard one the environment it runs in — and its Python script, one function, `translate(source)`, its signature told to the one static reader and what it returns, an xarray Dataset in the form it gives, held by the one check to that form's declaration, kept by the one store — whether femkit ships it in `femkit/data/translators/` or the person writes it, a part kind of the project the translate kind brings, run in `postprocess` with its project's packages — the translator filler type's one environment rule; run as a stage of the `translate` kind, taking standard forms alone — the first, `form/nodes`, each engine's parser's read gives; two chains reaching one form from one type refused, femkit's when they load and the person's with femkit's at `project check`; whether each form a part takes is reached judged at prep from each solve's form; never femkit converting the data itself — with T | [`workflow.md`](workflow.md) §§ 2.2, 2.4 |
| an ability proven on a machine | `formulation verify`, which preps each benchmark's study of a formulation in its template's demo, `demos/<template>`, in one engine, every stage at once, on this machine — placing none: a demo missing, out of date, changed or no demo refused naming `project demos <template>`; and `formulation record`, offered once every benchmark's observe stages finished, which holds each benchmark's observables, read by the one reader, to their exact references within the benchmark's accuracy tolerance and writes each ability whose benchmarks passed into the prefix's proof record, its outcome each value against its reference — never a convergence rate; a benchmark's solves holding no proof digest — with T | [`models.md`](models.md) §§ 4.3, 6.3 |
| a study's results shown, and two engines' solves compared | `result show` and `result compare`, the results domain's, each finding a study's observe stages for a machine as prep does (`--target`) and reading each case's `observables.nc` by the one reader; a comparison pairs one study's two engines' solves case by case, by the case's ID, judging nothing — `result show` built, `result compare` with T | [`models.md`](models.md) §§ 10.1, 11.1 |
| what a case's stages read and were prepared with, shown | `case show`, the workflow's, beside `case list` and `study flow`: each stage's state and folder, the run each of its runs read, from `shared.json`, and what it was prepared with, from `stage.json`, in words | [`workflow.md`](workflow.md) § 7 |
| the page talking to the server | `frontend/src/kernel/client.ts` alone, each route by the grammar the declaration gives (`addresses`), which the web adapter and its door read too | [`web.md`](web.md) §§ 8.1, 9.1 |
| the page never a blank window — a piece of an old build gone from the server, a view that cannot be drawn | `main.tsx`'s one answer to `vite:preloadError`, reading the page again once per build; the shell's one holder around each workspace, `shell/Recover.tsx`, saying what could not be drawn with the control to read the page again | [`web.md`](web.md) § 9.1 |
| a file's text shown, edited, its findings at their keys, its keys' help and suggestions | `elements/TextEditor.tsx` on CodeMirror 6; a file's language, `kernel/editor.ts`'s `languageOf` over the declaration's patterns; the key at a place of the text, `kernel/toml.ts`'s `keyAt` | [`web.md`](web.md) §§ 8.3, 9.2 |
| a sentence's backticks drawn as code; a style text applied under the page's policy | `kernel/sentence.ts`; `kernel/styles.ts`, `adopt` | [`web.md`](web.md) §§ 9.2, 5 |
| what a shown plan's findings are about, marked on the diagrams | `kernel/marks.ts` | [`web.md`](web.md) § 2.4 |
| an action on the page | the action machine, declared in the page declaration (`action`) and run by `kernel/action.ts`; its dialogs kept apart from the press that opened them, `kernel/flows.ts` | [`web.md`](web.md) § 9.1 |
| the page's context, workspace and selection, and the address that mirrors them | `kernel/state.ts` | [`web.md`](web.md) § 9.1 |
| what the page holds while it is open — its state, its dialogs, its runs, its notices, its marks, its scheme | each a store of the one kernel primitive, `kernel/store.ts` | [`web.md`](web.md) § 9.1 |
| a key the page answers | the declaration's `shortcuts`, bound by `kernel/keys.ts` to the page's command | [`web.md`](web.md) §§ 8.1, 9.1 |
| a context's choices; a document's address in the viewer | `kernel/choices.ts`; `kernel/documents.ts` | [`web.md`](web.md) §§ 8.1, 2.3 |
| the scheme chosen — light or dark; the notices kept | `kernel/scheme.ts`, over the declared schemes; `kernel/notify.ts` | [`web.md`](web.md) §§ 10.2, 9.2 |
| a value written as TOML text on the page — a key's allowed value as its file writes it, in the text editor's help and suggestions | `kernel/toml.ts`, `write` | [`web.md`](web.md) § 8.3 |
| what the bundle carries before any token — the gate's words, the mark, the addresses | `frontend/src/generated/bundle.json`, written by `schema docs` from the declaration | [`web.md`](web.md) § 8.1 |
| something the page shows | the element of its vocabulary model (§ 9.2 of [`web.md`](web.md)) | [`web.md`](web.md) § 9.2 |
| a sentence the page says of what it draws — a wire, a port of an opened block, a help's place in the manual | the declaration's `sentences`, the first of a list whose placeholders the values fill: `kernel/declared.ts`, `sentence` | [`web.md`](web.md) § 8.1 |
| a design value — colour, space, type, motion | `femkit/data/web/theme.toml`, loaded by the one theme model in `definitions/` and written as custom properties by its one writer — into `tokens.css` by `schema docs`, and the person's theme by `config theme` | [`web.md`](web.md) §§ 10.1, 10.3 |
| the page's theme the person chooses — a colour, a size, any value the theme holds | the shipped declaration, `theme.toml`, the one home of every value's name, help and femkit's value; the person's `<config>/theme.toml` in exactly its format, laid over it key by key, read by the `config` domain — user configuration — and checked by the one theme model in `definitions/`, an entry with a finding left out; one read-only operation, `config theme`, which page.toml names for the page to ask when it loads and the command line prints, its answer what the person's file changes as the text the one writer of the tokens writes, and its findings; applied by `kernel/theme.ts`'s `wear` through `kernel/styles.ts`'s `adopt` | [`web.md`](web.md) § 10.3; [`config.md`](config.md) § 3.3 |
| femkit's defaults, written for the person to copy back | `config init`, each only where absent or differing, reported `created`, `kept` or `rewritten`: `<config>/config.toml.default`, the settings file's template as it ships, each key under its help already; `<config>/theme.toml.default` from the shipped theme and `<config>/theme-colorblind.toml.default` from the shipped preset, each key under the help femkit's theme gives it, by the one writer of such a file, `persist.commented_text` (`definitions/theme.py`, `template`, `preset_template`); never read by femkit | [`config.md`](config.md) §§ 3.2, 3.3 |
| the page's workspaces and context, each kind's icon, each word's colour, the canvas and its wires, the schemes, the forms of an address, the page's controls, its own words (`says`, `sentences`) and its door's (`door`), the keys it answers, and the operation it asks at load for the person's theme | `femkit/data/web/page.toml`, checked when it loads (`page.load`) | [`web.md`](web.md) § 8.1 |
| a sentence femkit says of its own, written as data — the command line's, a state's, a place's, the run script's, a stage's card's, the page's — its placeholders the values it is filled with | its table of words, read by that table's model: `commandline.toml`, a state table's `[states]`, `[refuses]` and `[tasks]`, `where.toml`, `jobs/files.toml`'s `[stops]` and `[holds]`, `stages.toml`'s `[next]`, `[closing]` and `[shown]`, `page.toml`'s `says`, `sentences` and `door`; each field typed by the values it names, `schema.templated` — a state table's checked against its binding's values, the run script's at use, the page's and its door's against the page's own lists, `page.TEMPLATES` and `page.DOOR_TEMPLATES`, at load — filled by `text.said`, the page's own sentences by `kernel/declared.ts` | [`core.md`](core.md) §§ 2.1, 7 |
| the command groups — each one's title, sentence, manual chapter, icon and accent, in the order of work — read by the command line and the page alike | `femkit/data/groups.toml`, loaded by the catalogue (`catalogue.groups`), held to the operations one to one by `schema check` | [`api.md`](api.md) § 6; [`web.md`](web.md) § 8.1 |
| the command line's own words — its own options, its question for consent, its headings, what its progress says, the mark a finding's line opens with, where in its file a finding is, the theme templates' prose `config init` writes — and the chapter each command's help ends with | `femkit/data/commandline.toml`, read by one model, `core/commandline.py`'s `CommandLine` (`commandline.declared()`), checked by `schema check`; a command's chapter its verb's `manual` | [`api.md`](api.md) §§ 2, 4 |
| a help — a field's or a declared key's, wherever it is shown: an option's, a template's comment, a form's field, the page's help of a key | `schema.help_text`, the one builder: `schema.described` makes a field's with it, `DeclaredKey.help` a declared key's — its sentence and its closed values, never a chapter of the manual | [`core.md`](core.md) § 2 |
| where the person reads more: the manual's chapter, said once — at the end of a command's help, at the head of a file femkit ships or writes with each key under its help; and, on the page, a field's own section, where the manual explains it beyond its sentence | `schema.pointer`; a file's head read by `persist.head` and held to its kind's chapter by `help_findings`; a field's own section its `manual` annotation, read by `view.explained` alone, opened by `Chapter.of` | [`core.md`](core.md) §§ 2, 4; [`projects.md`](projects.md) § 7; [`web.md`](web.md) § 7.1 |
| a verb or a state machine's binding found by its name | what femkit's start hands down, `view.provide` (by `registry.register_verbs`) and `states.provide` (the bindings of the registry's `MACHINES`), read by `view.verb` and `states.bindings`; a lookup before the start a defect; a machine past another found through its binding, `Binding.past` | [`api.md`](api.md) § 6; [`core.md`](core.md) § 7 |
| which surface offers an operation — the command line, the page | its `surfaces`, read by `registry.offered` | [`api.md`](api.md) § 2 |
| a file the server must load before it serves — the configuration, the declaration | `server/startup.register` | [`web.md`](web.md) § 4 |
| a file generated from femkit's models — the reference pages, the page's schemas, icons and tokens | `reference.py`, written by `schema docs`, checked by the reference test | [`definitions.md`](definitions.md) § 2.3 |
| a design value read by the page's code — a breakpoint, a duration | `kernel/tokens.ts`, `measure` | [`web.md`](web.md) § 10.1 |
| a colour by a block word, a group or a severity | the element's `data-shows`, `data-group`, `data-severity`, bound in `tokens.css` | [`web.md`](web.md) § 10.1 |
| a workspace's or a panel's document, built from the context | `kernel/document.ts` | [`web.md`](web.md) § 9.1 |
| the operations running, and their progress | `kernel/runs.ts` | [`web.md`](web.md) § 9.1 |

## 6. Adding a piece — what it takes, and nothing more

Each is declarations and the one ways above; what is never written by hand is
said.

- **An operation**: its `Verb` — with the manual's chapter that explains
  it — and request model in `<domain>/requests.py`;
  the operation in its domain with `@operation`; its result model with its
  `report`; its next steps from its subjects' tables. No command-line or page
  code — both are generic ([`api.md`](api.md) § 2).
- **A state machine**: its table in `femkit/data/states/` — states, rules,
  actions, `[tasks]` and `[does]`, `[refuses]` where a state says its own
  refusal, `[shows]` where it is drawn — and its
  `Binding` naming the facts code gathers ([`core.md`](core.md) § 7), its
  module a line of the registry's `MACHINES` ([`api.md`](api.md) § 6). No state
  compared as text, no remedy written beside it.
- **A part kind or an object type**: its schema model and its row in the
  layout — folder, file, section, rank ([`projects.md`](projects.md) § 4); its
  icon in `page.toml`. No order or kind named in code.
- **A stage kind, a mesher, a converter**:
  - its declaration in `femkit/data/` ([`workflow.md`](workflow.md) § 2).
    A kind's declaration states its slots, each stated or naming its
    source, its `filled_by`, `per` and `resources`, and the conceptual
    steps it may realise. A filler type's states its rule of how one is
    chosen, of the closed list, the field of its declaration that fills
    each slot, and whether an engine fills it. A converter's states its
    `gives` and `partitions`;
  - its program under `femkit/engines/`, an entry of `programs.toml` by its
    path with the modules it runs with, and its documents' kind;
  - a new artifact type in `artifacts.toml`;
  - a stage kind's icon in `page.toml`, which refuses to load without it.

  No branch per kind or filler type, and no job, batch or count named in
  code.
- **An engine's plan**: its `[plan]` in its environment definition
  ([`definitions.md`](definitions.md) § 4.8), and the meshers and
  converters it names, each a declaration with its program. The `[plan]`
  states:
  - the routes that realise the mesh, each block a kind with its filler;
  - the steps it merges into its solve;
  - how its solve runs a case's loop (`[plan.solve] loop`);
  - each recipe key's status and setting.

  No branch on the engine's name, and no stage kind of its own unless a
  block no kind realises is needed — then a kind, as above.
- **An engine's parser**: one module, `femkit/engines/<engine>/parser.py`,
  implementing the unified API of `engines/parsing.py`; an entry of
  `programs.toml` by its path, with the modules it runs with; its declared
  fixtures, which the one generic test of every parser runs; and, in the
  engine's environment definition, `parser` and what its input is written
  from ([`models.md`](models.md) §§ 6.1, 9.1). No other module learns the
  engine's formats, and no branch on its name; adding an engine is its
  parser and its declared plan.
- **A function a field's formula may call**: its row in `units.toml`'s
  `[functions]` — its name, its arguments, how a dimension passes through
  it ([`core.md`](core.md) § 11.1) — and each engine's spelling of it in
  its syntax table, measured against the formula's values at given points,
  its ability declared once it is ([`models.md`](models.md) § 6.1).
- **An output translator**: engine-neutral — its declaration, the standard
  form it takes and the one it gives, and for one femkit ships its
  environment — and its script, a file of the person's Python (below) whose
  one function's signature, `translate(source)`, and return, an xarray
  Dataset in the form it gives, are declared once and told to the one
  static reader and the one check, in `femkit/data/translators/` or the
  project, the person's own a part the translate kind brings, run in
  `postprocess`; no program or check of its own (with T;
  [`workflow.md`](workflow.md) § 2.4). **A standard form**: its artifact type
  in `artifacts.toml` with its dimensions, coordinates, variables and
  units, which the one check holds a parser's read and a translator's
  return to.
- **A group of operations** (a new first word of a command): its row in
  `femkit/data/groups.toml` — title, sentence, manual chapter, icon and
  accent token, placed in the order of work ([`api.md`](api.md) § 6;
  [`web.md`](web.md) § 8.1); `schema check` refuses an operation of no group
  and a group of no operation.
- **A program in an environment**: its entry in `programs.toml` — started
  through `envs/inside.py` where an operation starts it, run by a stage's
  run script where a stage runs it ([`envs.md`](envs.md) § 4.4;
  [`workflow.md`](workflow.md) § 2.1).
- **A file of the person's Python**: its part kind's row in the layout,
  naming the file by its fixed name ([`projects.md`](projects.md) § 4); its
  program in `engines/person/`, declared with its time limit in
  `programs.toml` — by its name for one an operation starts, by its path for
  one a stage's job runs — its environment where its step declares it
  (§ 5); the signature its
  functions must have and the modules it may import, handed to the one
  static reader; what each returns, a typed value, held by the one check and
  kept by the one writer of typed values (§ 5). No second runner, reader,
  check or store.
- **A setting**: its field on `UserConfig` with its declaration — `ask`,
  `propose`, `empty` — ([`config.md`](config.md) § 3.1); its steps come from
  `config/settings.py`.
- **A page workspace, panel or group**: its entry in `page.toml`; a view only
  arranges elements ([`web.md`](web.md) §§ 8.1, 9.3).
- **A page element**: one component rendering one vocabulary model, its sheet
  using tokens alone ([`web.md`](web.md) § 9.2).
- **A design value**: a token in `theme.toml`, then `schema docs` — never a
  number or colour in a stylesheet or the page's code ([`web.md`](web.md)
  § 10.1).
