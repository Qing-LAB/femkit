# femkit documentation

**Role:** index
**Status:** current
**Authority:** the one list of documents, and the rules every document
follows; [`../PROJECT_CONTRACT.md`](../PROJECT_CONTRACT.md) says which
document wins

This is the one index. Every document in the repository, and every format
page `femkit schema docs` writes, has exactly one line here (§ 5), added in
the same change that adds, moves or removes it. A document not listed here
does not exist; review looks for files without a line and lines without a
file.

## 1. Structure

Documents are grouped by what a reader is working on; the header says what
kind of document each is.

| folder | holds |
|---|---|
| *(root)* | this index; [`design.md`](design.md) — mission, design values, the glossary, scientific-data rules, settled choices |
| `contracts/` | the contracts; [`contracts/framework.md`](contracts/framework.md) § 1's map says which sections each directory's work reads first, and § 2 which contract owns each concern |
| `formats/` | the format pages, generated from the schema models and the declarations by `femkit schema docs`: every field of each file femkit reads or writes, the folders of its home, and its state machines; never edited by hand, and never kept in git |
| `science/` | equations, assumptions, validity limits, citations, observable definitions |
| `decisions/` | ADRs, `NNNN-short-name.md`, one settled choice each |
| `process/` | how work is done: the order of work, design discipline, rules for code |
| `plans/` | one file, [`plans/plan.md`](plans/plan.md): everything not built yet |
| `manual/` | the user manual: for the person using femkit — what to type, what to write, what femkit shows — rich in examples and diagrams |
| `assets/` | images the documents and the README show |

`formats/` is never kept in git: `femkit schema docs` writes it from
femkit's own source on every machine
([`contracts/framework.md`](contracts/framework.md) § 5).

## 2. Rules for documents

- **D1 — Header.** Every document begins with `Role`, `Status` and
  `Authority`. A format page has one line above its title, saying that
  `femkit schema docs` generated it ([`definitions.md`](contracts/definitions.md)
  § 2.3). `Role` is one of the table below; `Status` says what is true
  now (`current`, or `current; what is not built yet is marked so`);
  `Authority` names what the document decides, and nothing else.
- **D2 — Present tense.** A document says what is true now. What is not built
  is marked so in one sentence that names its section of the plan; planned
  behavior is never described as if it existed.
- **D3 — One plan.** Every open item lives in [`plans/plan.md`](plans/plan.md)
  and nowhere else. A contract states its rule and points to the plan for
  status. The plan shrinks as work lands and keeps no record of it.
- **D4 — No history in the repository.** A document says what holds now,
  never how it came to be. Outside the ADRs, no document holds the date a
  thing was decided, written or measured, a quote of the person, or an
  account of what changed. The person's words belong to the commit message,
  and a decision's reason to its ADR. A measurement names the tool and the
  version it was measured with. A review finding is fixed in the contract and
  the code; what the next step needs goes into the plan. No review, handover,
  evidence or changelog document is added. Superseded text is deleted, not
  archived; version control keeps it.
- **D5 — One home per fact.** A document links the authority and may summarize
  it in one sentence; it never carries a second field list, state table,
  formula, default or validation rule that could drift
  ([`../PROJECT_CONTRACT.md`](../PROJECT_CONTRACT.md) § 1).
- **D6 — Links.** A link is a relative path to the file. In a document written
  by hand, a section is named in plain text (`§ 4.2`), never as a `#` anchor,
  so a heading can change without breaking links; a format page links its
  own headings, since one generator writes both.
- **D7 — Upstream is cited, not copied.** A document links upstream
  documentation, at a release where it matters, instead of restating it.

| role | contains | never contains |
|---|---|---|
| root contract | which document wins, the organizing rule, the zones | domain rules |
| guide | where a reader starts — what femkit is and its first commands, where a contributor starts, how to report a problem — linking the documents that hold the rules | a rule of its own; a second plan |
| index | this file: the document list and the document rules | rules for code |
| principle | durable reasons and design values | implementation status |
| contract | current interfaces, invariants, schemas, refusals; what is not built yet, marked so | work lists and dates |
| scientific background | equations, assumptions, validity limits, citations, observable definitions | software status |
| format page | generated from the schema models and the declarations by `femkit schema docs`, its first line saying so | promises, or text written by hand |
| process | how work is done, and the rules a review checks | rules of a single package |
| manual | for the person using femkit, in their words: what to type, write and see, step by step, each step an example the tests run, with diagrams | developer terms, femkit's internal names, a contract as the explanation, a rule no contract states |
| ADR | one decision: context, alternatives, reason, consequences | living interface documentation |
| plan | unfinished work, its order and its acceptance | claims that planned behavior exists; history |

## 3. How documents are written

- **E1 — Every edit rewrites its section.** Before a document is changed,
  map its sections and its siblings', and put the new content where it
  belongs. Then read the section it lands in whole, and rewrite it so it reads
  as written once, deleting what the change replaces. A clause, a parenthesis
  or a pointer is never added on top of the old text. A merge rewrites the
  combined content into one structure; it is never a concatenation.
- **E2 — Diagrams where they explain.** Ownership, data flow, state machines
  and sequences get a Mermaid diagram (GitHub renders it). A diagram never
  carries a field list a schema or table owns.
- **E3 — Plain language, full rigor.** Jargon is translated into plain words
  and concrete scenarios ("when you run X, Y happens"), and nothing is lost:
  every constraint, number, edge case and reason survives. A coined term is
  used only after the sentence that defines it.
- **E3a — Correct, complete sentences.** Each sentence has a subject and
  a verb and says one thing. A list of items is a bulleted list, not a
  chain of phrases joined by dashes, commas and semicolons; a long rule is
  several short sentences.
- **E4 — Scientific claims carry their basis.** An equation defines every
  symbol and unit convention near its first use. A default, threshold or
  tolerance states where it comes from: a derivation, a citation or a
  measurement. A merge keeps that basis and fills it in where it is thin.

### 3.1 The manual

The manual is the one document written for the person using femkit, not for
someone changing it. Beyond the rules above:

- **M1 — The reader is a scientist using femkit.** It speaks their words: no
  internal name of femkit's — an operation, the door, a schema, a part kind,
  an address, a plan and its apply, canonical units — and every word femkit
  prints is explained in plain words the first time the manual shows it
  (`a case is one calculation: your study's settings at one point of its
  sweep`). Physics is said in physics' own terms.
- **M2 — Examples everywhere.** Every instruction is a command and what femkit
  prints back; every file the person writes has a whole example, taken from a
  template, and an example of a mistake with what femkit says about it.
- **M3 — Diagrams everywhere.** Each chapter opens with a diagram of what it
  covers, and a diagram goes wherever a flow, a folder tree or how the files
  name each other is shown (E2).
- **M4 — Accurate, by test.** The basic tests hold the manual to femkit:
  its examples run and print what it shows, its commands and options exist,
  and its links resolve ([`contracts/testing.md`](contracts/testing.md)
  § 3). An example is not a second home of a fact (D5): the tests hold it
  to femkit's real output. For the full list of a file's keys, the manual
  links the format pages.
- **M5 — The person's help points here.** A command's help and a file
  femkit gives the person name once the manual's chapter that explains them
  ([`contracts/core.md`](contracts/core.md) § 2), and cite nothing else
  ([`process/conventions.md`](process/conventions.md) § 3). A message says
  what is not built yet in plain words.
- **M6 — Current.** A change to what the person types, writes or sees changes
  the manual in the same change
  ([`process/conventions.md`](process/conventions.md) § 1); what is not built
  yet is said plainly, in one sentence.

### 3.2 The texts femkit shows

Every text a person reads while using femkit is written for them, as the
manual is (M1): a command's help and each option's, a line femkit prints, a
refusal and its next steps, a label, hint or state's word on the page, and
the comment above a key in a file femkit gives them — the schema field's
description each of these is made from included. Beyond the rules above:

- **T1 — What it is, or what to do.** A text says what the thing is or what
  to do, where the person sees it; one idea per line.
- **T2 — Short.** A command's one-line help and a group's sentence fit one
  line of `--help`'s list; a command's help is that line and a sentence or
  two more; an option's or a key's help, a hint, a state's sentence, one
  sentence: 60 characters for a line of `--help`'s list, 240 for a command's
  whole help, 120 for one sentence. The review holds every help to them, as it holds the code's discipline
  ([`contracts/testing.md`](contracts/testing.md) § 3). What needs more is
  the manual's, which the command's help and the file's head name already:
  `(manual: 4 · Check it)`.
- **T3 — A refusal: what is wrong, then the fix.** It says what is wrong,
  then the command that fixes it; why only where it is not obvious.
- **T4 — The person's words.** Each concept has one word, the one
  [`design.md`](design.md)'s glossary names, on the page, the command line,
  the files and the manual alike; the manual's "Words femkit uses"
  ([`manual/README.md`](manual/README.md)) explains in the reader's terms
  each one they meet. No word of femkit's design reaches them — "the person",
  "declaration", "subject", "door", "residue", "femkit's own", "the one …",
  an operation, a request, an outcome, a contract's section, a module's
  name — unless it names a key they write. The review looks for these in
  every help.
- **T5 — Concrete.** A text names the file, the key, the value or the
  command: `config init --projects PATH`, not "the setting that names where
  projects go".
- **T6 — On topic.** No clause about how femkit works inside that the reader
  cannot act on.
- **T7 — True.** A text promises only what femkit does; one found untrue is
  made true.
- **T8 — One home.** A sentence said in two places is written once and read
  from there: a key's help is its field's description, which the template's
  comment, the command line, the editor's hover and the format pages
  show; a word on the page is the page declaration's or a state table's,
  never the page's code.
- **T9 — Words are not names.** Rewording changes no refusal code, key,
  command or option name, state name or field name — what programs and tests
  match on — and never the person's own words: a label from their mockup, a
  quote of them.

## 4. Moving or merging a document

Moving or merging a document is a review, not a file move:

1. Read it against the current code, and fix what has drifted or delete it.
2. Map its structure and its new siblings' (E1); decide the shape before
   writing.
3. Merge overlaps into one home instead of carrying duplicates (D5).
4. Move open work into the plan (D3).
5. Give it its header (D1) and its line in § 5, in the same change.
6. Repoint every inbound reference — documents, code comments, tests,
   generators — in the same change, each found with `grep`.

## 5. Index

### At the repository root

- [`../README.md`](../README.md) — what femkit is, and the first commands.
- [`../PROJECT_CONTRACT.md`](../PROJECT_CONTRACT.md) — which document wins, the
  organizing rule, and where each top-level entry belongs.
- [`../CONTRIBUTING.md`](../CONTRIBUTING.md) — where a contributor starts.
- [`../SECURITY.md`](../SECURITY.md) — the trust boundary, and how to report a
  problem.

### Principles and process

- [`design.md`](design.md) — why femkit exists, its design values, the one
  glossary of femkit's names, the rules
  every stored scientific quantity follows, and the settled choices.
- [`process/conventions.md`](process/conventions.md) — the order of work,
  design discipline, rules for code and configuration, working practice.

### Manual

- [`manual/README.md`](manual/README.md) — what the manual is, the way from an
  idea to a result, Get started — from a fresh machine to a solved demo and
  the page in eight steps — how to read its examples, and the words femkit
  uses.
- [`manual/1-install.md`](manual/1-install.md) — installing femkit and its
  engines, the commands typed every day, settings, where femkit keeps its
  files — one folder, `FEMKIT_HOME` — your theme, every command for environments, the machine record and the web
  page, and the developer tools.
- [`manual/2-start-a-project.md`](manual/2-start-a-project.md) — the projects
  root, femkit's demos and replacing one, the templates, project names and a
  copy of one of your projects; renaming, removing to the trash and
  restoring, a project as one zip, and a file uploaded from the page.
- [`manual/3-write-each-part.md`](manual/3-write-each-part.md) — each part of
  a project, a whole example and a mistake for each: the project file, a
  material, a component, the physics, a mesh recipe, the translators a
  project brings, observables, a study.
- [`manual/4-check-it.md`](manual/4-check-it.md) — reading `project check`:
  states and their words, errors, warnings and notes, `right:` and the choices; the project
  as a graph; a file edited on the page, what the change does shown before
  it is saved.
- [`manual/5-studies-and-cases.md`](manual/5-studies-and-cases.md) — studies,
  cases and their loops, `study prep` and `case list`, new cases from a
  changed file, axes crossed, looped and stepped together, and the engine
  chosen to solve them, `--engine`.
- [`manual/6-materials.md`](manual/6-materials.md) — a material's datasets — a
  value, a table, a formula — refractive index or permittivity, data that
  varies under a static study, the library and `GLOBAL/`, and importing from
  refractiveindex.info.
- [`manual/7-run-a-study.md`](manual/7-run-a-study.md) —
  running a study: what a case is apart from how it runs, the stages each
  case needs in the engine chosen — its geometry, mesh, solve, the read,
  your translators and observables — `study prep` and `study flow`, each
  solve's input with where each value comes from, the geometry job and each case's job, by
  `job launch` or `bash job.sh`, a second machine, a solve that failed or
  did not converge, where a solve is while it runs, `result show`,
  `result compare` and `case show`.

### Contracts

- [`contracts/framework.md`](contracts/framework.md) — packages and layers,
  which contract governs each concern, state machines, requests, the
  machine's record and results, the one way for each concern and the
  copies femkit allows, the
  map of every fingerprint (§ 5.1), and the chain from the person's files
  and settings to the run folders, in two layers (§ 7).
- [`contracts/core.md`](contracts/core.md) — what every package builds on:
  schema, directories, persistence, locks, event logs, state machines,
  processes, errors, findings, units, and the message renderer that forms
  every value in a sentence a person reads.
- [`contracts/api.md`](contracts/api.md) — how an operation is declared, and
  how the command line serves it.
- [`contracts/web.md`](contracts/web.md) — the web surface: its routes,
  access and serving, and the page — its vocabulary, declaration, layers,
  elements and styles, and the theme the person chooses.
- [`contracts/definitions.md`](contracts/definitions.md) — what femkit ships,
  and how it loads: the control environment's two lists, a tool declared
  once, each engine's route — how the phases become its stages — and the
  scheduler kinds.
- [`contracts/config.md`](contracts/config.md) — where configuration lives —
  femkit's one root, `FEMKIT_HOME`, and what lies outside it — what a
  machine record is, and the page's theme the person chooses.
- [`contracts/envs.md`](contracts/envs.md) — the one contract for femkit's
  environments and their deployment: what an environment is and its
  definition, the toolchain and its MPI, the manager kinds, the state
  machines, the install, the checks, `env`, `doctor` and `env bootstrap`,
  the install script and the control environment, and how every process,
  a run script's among them, enters an environment.
- [`contracts/projects.md`](contracts/projects.md) — the projects root and
  femkit's demos in it, a project's tree and parts, addresses, the one door
  every read and write passes through, and the check frame.
- [`contracts/materials.md`](contracts/materials.md) — the property list, the
  material format, the global and local libraries, a property's data for a
  case, importers.
- [`contracts/geometry.md`](contracts/geometry.md) — the geometry script, its
  contract, the groups of a built geometry, and importing.
- [`contracts/mesh.md`](contracts/mesh.md) — the mesh layer on one page;
  the mesh card, `mesh/<recipe>.toml`, an engine-neutral description naming
  no mesher; the mesh's check; and each engine's route to the mesh — its
  meshers and conversions, the report of each group's regions — ElmerGrid's
  and NGSolve's reading of Gmsh's mesh as measured.
- [`contracts/models.md`](contracts/models.md) — how a calculation is described
  once, a study naming no engine, solved by the engine chosen when it is
  solved, matched against that engine's map, its rows declared and proven —
  proven for accuracy on easy exact benchmarks, never a convergence rate —
  decided on, customized and prepared, its input writer handed each value in
  the engine's units with its origin, and its observables computed after
  each case's solve by the person's script, kept in the one store; each
  engine's parser — its input written, rendered with each value's origin
  above its line and checked, its run-status record, its read — results and
  analyses.
- [`contracts/workflow.md`](contracts/workflow.md) — the design layer: the
  flowchart's phases; the stage kinds, declared as data, composed into a
  case's stages by the chosen engine's route; each stage's record; a
  study's graph and where each axis is fed, a sweep that keeps the mesh a
  loop in its solve; `study prep`, writing every stage at once, `study
  flow`, `case list`, `case show`, a change's impact and `project save`.
- [`contracts/translation.md`](contracts/translation.md) — how the person's
  engine-neutral files become one engine's instructions: the keys, each engine's map, route and parser, the
  engine's grammar and each line's outcome — written, or `unsupported`
  with the engine's reason; the program package every engine whose input
  is a program shares; the folders, file names and naming rules it
  follows; each map checked when it loads and held complete by the tests;
  what the person's scripts read, `defs`, and the names offered while
  editing; how a new engine, formulation or key is added.
- [`contracts/jobs.md`](contracts/jobs.md) — the run layer whole: the one
  table of where each tool runs; machine records and the probe; stage
  folders and their writing; a study's jobs, each a job folder and its
  `job.sh`, run by hand or by `job launch`; each stage's `run.sh` and
  femkit's opener; runs, their records and states, and a stage's and a
  job's states read from them; the monitor; and how femkit uses a
  scheduler.
- [`contracts/validation.md`](contracts/validation.md) — validation on one
  page: a study's validation card, on or off by its key `enabled`, or not
  added; each validation declared as data with its tools, its stage beside
  the stage it looks at, which nothing takes from; its notices,
  information alone, saying what was measured, what was asked and what it
  cannot tell. Decided by ADR 0038; not built yet (plan § 4, H).
- [`contracts/testing.md`](contracts/testing.md) — test tiers, isolation, what
  earns a test, and the runner: the one way the suite runs, and every run's
  log kept.

### Format pages (generated)

Written on each machine by `femkit schema docs`, and never kept in git
(§ 1).

- [`formats/definitions.md`](formats/definitions.md) — the types of
  shipped definition in the order they load, and every field of the shipped
  definition files.
- [`formats/config.md`](formats/config.md) — every field of `config.toml`.
- [`formats/home.md`](formats/home.md) — femkit's home: every folder
  femkit uses in it, with its place and what it holds.
- [`formats/machines.md`](formats/machines.md) — every field of a machine
  record.
- [`formats/parts.md`](formats/parts.md) — the project's layout: each
  part kind, each folder that holds no part and each object type; and every
  field of a project's parts: the project file, physics, studies,
  observables parts, and each part another package registers.
- [`formats/cases.md`](formats/cases.md) — every field of a case's
  `case.json`.
- [`formats/jobs.md`](formats/jobs.md) — every file of a stage folder, a
  job's folder and a run, with its writer, its readers and whether a run
  takes a copy of it; and every field of a job request and a run's records.
- [`formats/states.md`](formats/states.md) — every state machine: each
  table's states, the rules that give them, what each allows and does, its
  tasks and its refusals.

### Science

- [`science/electrostatics.md`](science/electrostatics.md) — the electrostatic
  potential: its terms and symbols, equation, conditions and their signs, what
  each dimension means, derived quantities.
- [`science/electromagnetics.md`](science/electromagnetics.md) — the
  frequency-domain Maxwell problem, its validation ladder, and what a
  converged adaptive result requires.
- [`science/material-data.md`](science/material-data.md) — what a material's
  data means: the phasor conventions and the passive sign, the refractive
  index as permittivity, the spectral variables and their exact relations,
  tables, and the dispersion models.

### Decisions

- [`decisions/0001-project-name-femkit.md`](decisions/0001-project-name-femkit.md)
  — the name femkit, everywhere; amended by 0028: its user directories one
  folder, femkit's home.
- [`decisions/0002-paraview-visualization-boundary.md`](decisions/0002-paraview-visualization-boundary.md)
  — interactive field rendering is ParaView's; femkit exports and analyses;
  amended by 0025: each case's solution is reduced by the person's
  observables functions, which femkit runs, and femkit reads no field; by
  0027 decision 17: femkit computes no convergence table; to be amended
  with plan § 4, V: the person's own figures, and a quick look at a case's
  field in the page.
- [`decisions/0003-ngsolve-stability-first-baseline.md`](decisions/0003-ngsolve-stability-first-baseline.md)
  — the NGSolve release and toolchain pinned, and why.
- [`decisions/0004-elmer-stability-first-baseline.md`](decisions/0004-elmer-stability-first-baseline.md)
  — the Elmer release and toolchain pinned, and why.
- [`decisions/0007-cmake-default-generator.md`](decisions/0007-cmake-default-generator.md)
  — femkit names no CMake generator; each project's default applies.
- [`decisions/0008-one-model-declared-abilities.md`](decisions/0008-one-model-declared-abilities.md)
  — one model, translated per engine through declared abilities, with every
  limitation shown, decided or customized; amended by 0033: only what an
  engine cannot take holds a solve back, with T, and decisions are
  withdrawn; by 0034: an engine's abilities are its map; the environment
  it names `postprocess` is `toolbox` since the person's decision of
  2026-12-26.
- [`decisions/0009-web-front-end.md`](decisions/0009-web-front-end.md)
  — the web front end is a React application with React Flow; amended:
  built from its source where it is served, never kept in
  git.
- [`decisions/0010-describe-the-system.md`](decisions/0010-describe-the-system.md)
  — the page describes the system's structure; each part's detail is
  text.
- [`decisions/0011-project-structure.md`](decisions/0011-project-structure.md)
  — a project is parts in a fixed tree, reached through one door.
- [`decisions/0012-one-mesh-path.md`](decisions/0012-one-mesh-path.md)
  — Gmsh makes every mesh, in an environment of its own; amended by 0016
  and 0017, and by 0027: each engine's plan realises the mesh its own way.
- [`decisions/0013-geometry-scripts.md`](decisions/0013-geometry-scripts.md)
  — geometry is the person's Gmsh script, wrapped by a contract; amended by
  0034: femkit reads it without running it, to find what it reads of
  `defs`.
- [`decisions/0014-materials.md`](decisions/0014-materials.md)
  — materials in femkit's own format, named once and per engine,
  global and local libraries.
- [`decisions/0015-the-persons-files.md`](decisions/0015-the-persons-files.md)
  — femkit changes no file the person wrote; one set of templates starts
  them; amended by 0028: a demo, femkit's, replaced only through a plan
  naming what it removes, on the person's yes; widened by 0031: a file
  uploaded into a folder the person picks, and a project moved whole on
  their command.
- [`decisions/0016-every-step-runs-from-a-run-folder.md`](decisions/0016-every-step-runs-from-a-run-folder.md)
  — every step runs from a run folder by one machinery, the earlier tool's:
  judged by its check, made once per content, a case's geometry and mesh a sequence,
  every run watched by a monitor; amended: a run starts clean
  ([`contracts/envs.md`](contracts/envs.md) § 5.1); by
  0033: `project check` observes no group's place; by 0036: no install
  fingerprint in what a step is made from; by 0037: a job's `job.sh` runs
  its stages with no femkit, each run opened on the machine that runs it,
  the launch-door gate gone; where each tool runs one table; a second
  machine a second run folder.
- [`decisions/0017-netgen-curves-ngsolve-geometry.md`](decisions/0017-netgen-curves-ngsolve-geometry.md)
  — curved geometry in NGSolve: Netgen meshes it, in a step of its own in
  `ngsolve`; amended by 0027: Netgen meshes for NGSolve at every order, as
  its plan says; by 0035: in a block of its own, never inside the solve;
  and by the person's decision: Netgen handed `sizes` and `growth` as
  written, its words of giving up left in the run's log, and NGSolve's
  solve bending the mesh to the case's order from the geometry's shapes.
- [`decisions/0018-one-graph-from-description-to-execution.md`](decisions/0018-one-graph-from-description-to-execution.md)
  — one graph from description to execution: a workflow layer of declared
  stages between the project and its jobs; a plain text editor on the page;
  its decision 2 sharpened by 0027: the description is the structure,
  engine-neutral, and the workflow and execution its translation for a
  chosen engine.
- [`decisions/0019-section-order-block-states-axes-together.md`](decisions/0019-section-order-block-states-axes-together.md)
  — a project's parts read in sections, one plain state per
  block of the diagrams, axes that step together; a step's own mesh and the
  coupling loop's settings decided with the first coupling; amended by 0033:
  an axis has no class, a group no reason.
- [`decisions/0020-each-engine-its-own-stages.md`](decisions/0020-each-engine-its-own-stages.md)
  — each engine its own geometry and mesh stages, never shared between
  engines; each engine's meshing job holds its own; amended by 0025: a
  study's geometries and meshes serve every engine that solves it; and by
  0027: the geometry alone does, each engine's meshes its own again; by
  0032: one job per case, and one for the geometries, holding no engine's.
- [`decisions/0021-definitions.md`](decisions/0021-definitions.md) —
  definitions in place of parameters: each a typed number with its unit, or
  computed by a function in `definitions.py` reading `defs.<name>`, femkit
  converting units; no value written as text; amended by 0027: a field
  varying in space may be a formula; by 0034: `project.definitions` the one
  module every script of the person's imports; by 0036: the kept values
  rest on the definitions alone, `model_prep`'s install fingerprint their
  provenance, never compared.
- [`decisions/0022-one-prep-step.md`](decisions/0022-one-prep-step.md) —
  one prep step, `study prep`, from a written study to what its jobs run, as
  the earlier tool's `jobset prep`; one entry for the command line and the
  page; amended by 0027: three jobs, and one prep writing every stage, each
  taking what it builds on at its launch; by 0032: one job per case; and by
  0037: `--machine` for `--target`, and no `job prepare`.
- [`decisions/0023-react-flow-draws-elk-places.md`](decisions/0023-react-flow-draws-elk-places.md)
  — the page's diagrams: React Flow draws, ELK places them from the graph's
  declared order, in a worker; its node editor's slots and copies amended
  by `web.md` § 2.2's assignment rule.
- [`decisions/0024-codemirror-text-editor.md`](decisions/0024-codemirror-text-editor.md)
  — the page's text editor on CodeMirror 6: findings at their keys, each
  key's help on hover, its allowed values suggested as the person types.
- [`decisions/0025-one-engine-per-study-observables-after.md`](decisions/0025-one-engine-per-study-observables-after.md)
  — a study names no engine: one engine solves a run, chosen when the study
  is solved, `study prep --engine`, and no study is built on another; the
  observables come after the study, the person's script on each case's
  solve, in `postprocess` (`toolbox` since the person's decision of
  2026-12-26), every declared output kept as netCDF; amends
  0002, 0008, 0011, 0012, 0016, 0019, 0020, 0021 and 0022; amended by 0027,
  0032, 0033, 0034, 0036 and 0037, and by the person's decisions
  (2026-12-25): an error in an observables part refuses the prep of each
  study it reads, and holds back no stage; a translator of the project's
  declares the form it gives; a form no chain of translators reaches is an
  error, never held back.
- [`decisions/0027-the-translation.md`](decisions/0027-the-translation.md)
  — the translation: the person's files and the flowchart are the
  calculation's structure, engine-neutral, and its stages, folders and jobs
  are made only for a chosen engine, by that engine's plan; one prep writes
  every stage, and stages do not chain; each value reaches the engine's
  input with its origin; accuracy on easy exact benchmarks, never a
  convergence rate; amends 0014, 0016, 0017, 0020, 0021, 0022 and 0025, and
  sharpens 0018; amended by 0028, 0032, 0033, 0034, 0035, 0036 and 0037,
  and by the person's decision: a row writes its line or says why the
  engine lacks it, and no row is tied to a measured run; NGSolve takes
  lengths in your drawn unit, and the scaling goes to metres for every
  engine; held back is only what the engine cannot take, and an error in
  a part, a reading part's among them, refuses prep; a translator of the
  project's declares the form it gives, and a form no chain of translators
  reaches is an error (2026-12-25); the environment it names `postprocess`
  is `toolbox` since the person's decision of 2026-12-26.
- [`decisions/0028-one-root-demos-no-test-switches.md`](decisions/0028-one-root-demos-no-test-switches.md)
  — one root for femkit's files, `FEMKIT_HOME`, every folder derived from it,
  only the projects root and the `femkit` link outside it; a test, a check
  by hand and the manual's tool each with a home of its own and nothing else
  different; no switch for a test in femkit's code, an
  operation's definitions its context's, a test's context holding its own
  copy; each project template a
  demo in the projects root, replaced only by `project demos`' plan, what
  it takes out moved aside, never deleted, and the formulations' benchmark
  projects, one place; amends 0001, 0015 and 0027.
- [`decisions/0029-the-persons-theme.md`](decisions/0029-the-persons-theme.md)
  — the page's theme the person's to choose: their `theme.toml`, in the
  shipped theme's own format, laid over it and read by the one theme model,
  checked and applied when the page loads; femkit's theme, a colour-blind
  preset and the settings file's template written at every install as files
  to copy, never read.
- [`decisions/0031-managing-projects.md`](decisions/0031-managing-projects.md)
  — managing projects from the page and the command line, the earlier
  tool's shapes copied: a breadcrumb back to the projects list; `project
  rename`; `project remove`, to the trash, never deleted, and `project
  restore`; a project folder's actions from one declared table; copy from a
  card; `project archive`, a stored zip, its size and what cannot travel
  shown first, made as it is read — streamed into the command line's `--to`
  or downloaded through a one-time address, never written into femkit's home;
  `project upload`, one file into a folder the person picks, a file replaced
  only on their confirmation; widens 0015.
- [`decisions/0032-one-job-per-case.md`](decisions/0032-one-job-per-case.md)
  — one job per case, a sweep that keeps the mesh a loop inside its solve:
  an axis that changes what the geometry or the mesh is handed making
  cases, every other axis each case's loop, run on its one mesh as the
  engine's plan says — the earlier tool's run of points — its observables
  over the loop's dimensions; a job holding one case's stages after its
  geometry, written again by each prep, the study's geometries made once by
  a job of their own; a job asking what its stages ask together; Runs
  drawing one job, chosen in its header; amends 0027, 0022 and 0025;
  amended by 0035: an engine's own loop run by femkit's main loop; by 0037:
  a job a job folder and its `job.sh`, with no maker and no submission
  folder, and Runs one case's drawing.
- [`decisions/0033-a-finding-is-a-fact.md`](decisions/0033-a-finding-is-a-fact.md)
  — femkit sets up the room: it shows the person's parts and how they
  connect, lets them edit and run them; a finding is a fact about the
  files — something missing, a name pointing at nothing, a wrong form, no
  translation, no value — and femkit never judges the geometry, the
  physics, the material data or the design: the places, the "not checked
  yet" state, the loss sign, the axis classes and a solve held back on an
  approximated or unproven line withdrawn; amends 0008, 0016, 0019, 0025
  and 0027; amended by 0034: a key with no row femkit's defect, never a
  finding; and by the person's decision: a condition or a source stands
  at the levels its formulation declares, a kind on another level an error
  of `project check`, `potential` held on a body as well as a face, and an
  element family that cannot build the unknown's space an error too; and
  by 0038: a withdrawn check comes back as a validation the
  person adds, reporting for information alone.
- [`decisions/0034-the-translation-is-a-map.md`](decisions/0034-the-translation-is-a-map.md)
  — the translation is a map: the keys the person writes, each engine's
  complete map of them by level of group, checked when it loads, a grammar
  that decides nothing, four outcomes, a row written before a run checks
  it, and one namespace, `defs`, for the person's scripts, each stage handed
  only the values its scripts read; amends 0008, 0013, 0021, 0025, 0027 and
  0033; amended by 0035: for an engine whose input is a program, the
  grammar spells the case's tables, and a row's section names how the
  library applies its line; and by the person's decision: a map holds
  rows only at the levels a kind stands on and the choices that can be
  built; and a row writes its line or says why the engine lacks it, with
  no label of how and no run that checked it; and by 0038:
  plan § 4, H's word is "validation", "hint" a help line's on the page.
- [`decisions/0035-an-engine-script-is-a-library-and-tables.md`](decisions/0035-an-engine-script-is-a-library-and-tables.md)
  — an engine whose input is a program, NGSolve: femkit's main loop,
  running the case's steps in order, each by one call, and coupling their
  fields; one module for each physics, never generated, given its step's
  tables; femkit's library, one API, each function taking a table; the
  case reaching it as tables, a file of the form with each value's origin
  above it and each row's section naming how the library applies its
  line; a physics of the
  person's answering the same call; a block its own node, in its tool's
  environment, and no step merged into another; NGSolve meshing the shared
  geometry with Netgen; each engine's code carrying a version that only
  goes up; amends 0017, 0027, 0032 and 0034; amended by 0036: a serial
  number for each program, not a stamp for an engine's package, withdrawn;
  by 0037:
  the main loop, the tables' layout, a run's status and its read shared by
  every engine whose input is a program, a block run where the run layer's
  table says, and femkit's travelling programs one zip.
- [`decisions/0036-a-card-is-made-from-what-it-depends-on.md`](decisions/0036-a-card-is-made-from-what-it-depends-on.md)
  — a card is made from what it depends on, and nothing else: its inputs,
  the stages it takes from, the person's files and the engine, each part's
  fingerprint kept apart by its name; never femkit's code, how its
  environment is installed, a whole plan or a part of a declaration it
  does not read; a serial number for each file of femkit's code, recorded
  with each copy in the folder's and each run's `prepared.json`, printed as
  the case's line, a newer serial marked; a femkit update changes no
  prepared folder, the person preparing again; one way to compute a
  fingerprint; amends 0016, 0021, 0025, 0027 and 0035; amended by 0037:
  its environment, its machine, and process counts, threads and GPUs leave
  a stage's record, the machine naming the run folder instead; by the
  person: the serials withdrawn, femkit's code versioned by
  git alone.
- [`decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md`](decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
  — what a case is, kept apart from how it runs: two layers, a stage's
  record naming no environment, machine, process count or GPU; one table
  of where each tool runs, a family of environments by its name or
  `engine`, a family the environments one definition makes, its GPU
  environment named in its own file; each stage in its own environment,
  never merged, an engine's environment able to hold the other tools of
  its cases, so a case runs in one environment; a job using one environment
  of each family, the GPU one where a stage of it there asks for GPUs; a
  geometry job and a job for each case, each run by `bash job.sh` with no
  femkit, each run opened on its machine by its run script and femkit's
  opener, decided at prep, the launch-door gate gone; one program
  package for every engine whose input is a program; a machine, once set,
  never changed, a second machine a second run folder; Elmer's mesh cut for
  its processes in the solve's own run; fewer parts; one name for each
  thing; amends 0016, 0022, 0025, 0027, 0032, 0035 and 0036.
- [`decisions/0038-validation-is-information-you-ask-for.md`](decisions/0038-validation-is-information-you-ask-for.md)
  — validation is information you ask for: a study's validation
  card, on, off (the workflow bypassing it) or not added; each validation
  beside the stage it looks at, which nothing takes from, so it never stops
  a run or remakes a stage; its notices facts for an experienced
  scientist, never a finding, a grade or advice; the first, `mesh-sizes`,
  what the mesh layer's clean-up took out; amends 0033 and 0034. The
  card's switch is its key `enabled`, and an off card says *off*.

### Plan

- [`plans/plan.md`](plans/plan.md) — everything not built yet: where femkit
  stands, the person's workflow and the step that builds each part of it, how
  the work is done, the road of steps with their acceptance, questions and
  decisions not yet in a contract, framework debts, the bowtie model's data,
  and jobs across several nodes.
