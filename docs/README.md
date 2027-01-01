# femkit documentation

**Role:** index
**Status:** current
**Authority:** the one list of documents, and the rules every document
follows; [`../PROJECT_CONTRACT.md`](../PROJECT_CONTRACT.md) says which
document wins

This is the one index. Every document in the repository, and every format
page `femkit schema docs` writes, has exactly one line here (§ 5), added in
the same change that adds, moves or removes it. A document not listed here
does not exist. A review looks for files without a line, and for lines
without a file.

## 1. Structure

Documents are grouped by what a reader is working on. Each document's
header says what kind of document it is (D1).

| folder | holds |
|---|---|
| *(root)* | this index; [`design.md`](design.md) — mission, design values, the glossary, scientific-data rules, settled choices |
| `contracts/` | the contracts; [`contracts/framework.md`](contracts/framework.md) § 1's map says which sections each directory's work reads first, and § 2 which contract owns each concern |
| `formats/` | the format pages: every field of each file femkit reads or writes, the folders of its home, and its state machines. `femkit schema docs` writes them on every machine, from the schema models and the declarations. They are never edited by hand, and never kept in git ([`contracts/framework.md`](contracts/framework.md) § 5) |
| `science/` | equations, assumptions, validity limits, citations, observable definitions |
| `decisions/` | ADRs, `NNNN-short-name.md`, one settled choice each |
| `process/` | how work is done: the order of work, design discipline, rules for code |
| `plans/` | one file, [`plans/plan.md`](plans/plan.md): everything not built yet |
| `manual/` | the user manual: for the person using femkit — what to type, what to write, what femkit shows — rich in examples and diagrams |
| `assets/` | images the documents and the README show |

## 2. Rules for documents

- **D1 — Header.** Every document begins with `Role`, `Status` and
  `Authority`. A format page has one line above its title, saying that
  `femkit schema docs` generated it
  ([`definitions.md`](contracts/definitions.md) § 2.3). `Role` is one of the
  table below. `Status` says what is true now: `current`, or
  `current; what is not built yet is marked so`. `Authority` names what the
  document decides, and nothing else.
- **D2 — Present tense.** A document says what is true now. What is not built
  is marked so in one sentence that names its section of the plan. Planned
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
  the code. What the next step needs goes into the plan. No review, handover,
  evidence or changelog document is added. Superseded text is deleted, not
  archived, since version control keeps it.
- **D5 — One home per fact.** A document links the authority, and may
  summarize it in one sentence. It never carries a second field list, state
  table, formula, default or validation rule that could drift
  ([`../PROJECT_CONTRACT.md`](../PROJECT_CONTRACT.md) § 1).
- **D6 — Links.** A link is a relative path to the file. In a document written
  by hand, a section is named in plain text (`§ 4.2`), never as a `#` anchor,
  so a heading can change without breaking links. A format page links its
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
| format page | what `femkit schema docs` writes (§ 1; D1) | promises, or text written by hand |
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
  chain of phrases joined by dashes, commas and semicolons. A long rule is
  several short sentences.
- **E4 — Scientific claims carry their basis.** An equation defines every
  symbol and unit convention near its first use. A default, threshold or
  tolerance states where it comes from: a derivation, a citation or a
  measurement. A merge keeps that basis and fills it in where it is thin.

### 3.1 The manual

The manual is the one document written for the person using femkit, not for
someone changing it. Beyond the rules above:

- **M1 — The reader is a scientist using femkit.** It speaks their words. It
  uses no internal name of femkit's, such as:
  - an operation;
  - the door;
  - a schema;
  - a part kind;
  - an address;
  - a plan and its apply;
  - canonical units.

  Every word femkit prints is explained in plain words the first time the
  manual shows it (`a case is one calculation: your study's settings at one
  point of its sweep`). Physics is said in physics' own terms.
- **M2 — Examples everywhere.** Every instruction is a command and what femkit
  prints back. Every file the person writes has a whole example, taken from a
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
  ([`process/conventions.md`](process/conventions.md) § 1). What is not built
  yet is said plainly, in one sentence.

### 3.2 The texts femkit shows

Every text a person reads while using femkit is written for them, as the
manual is (M1). These texts are:

- a command's help, and each option's;
- a line femkit prints;
- a refusal and its next steps;
- a label, a hint or a state's word on the page;
- the comment above a key in a file femkit gives them;
- the schema field's description that any of these is made from.

Beyond the rules above:

- **T1 — What it is, or what to do.** A text says what the thing is or what
  to do, where the person sees it. Each line holds one idea.
- **T2 — Short.** Each text fits its length:
  - a command's one-line help, and a group's sentence: one line of
    `--help`'s list, at most 60 characters;
  - a command's whole help: that line and a sentence or two more, at most
    240 characters;
  - an option's or a key's help, a hint or a state's sentence: one
    sentence, at most 120 characters, the limit of any one sentence
    wherever it stands.

  The review holds every help to these lengths, as it holds the code's
  discipline ([`contracts/testing.md`](contracts/testing.md) § 3). What
  needs more belongs in the manual, whose chapter the command's help and
  the file's head already name: `(manual: 4 · Check it)`.
- **T3 — A refusal: what is wrong, then the fix.** It says what is wrong,
  then the command that fixes it. It says why only where that is not
  obvious.
- **T4 — The person's words.** Each concept has one word, the one
  [`design.md`](design.md)'s glossary names, on the page, the command line,
  the files and the manual alike. The manual's "Words femkit uses"
  ([`manual/README.md`](manual/README.md)) explains, in the reader's terms,
  each one they meet. No word of femkit's design reaches them, unless it
  names a key they write. Such words are:
  - "the person", "declaration", "subject", "door", "residue",
    "femkit's own" and "the one …";
  - an operation, a request or an outcome;
  - a contract's section;
  - a module's name.

  The review looks for these in every help.
- **T5 — Concrete.** A text names the file, the key, the value or the
  command: `config init --projects PATH`, not "the setting that names where
  projects go".
- **T6 — On topic.** A text holds no clause about how femkit works inside
  that the reader cannot act on.
- **T7 — True.** A text promises only what femkit does. A text found untrue
  is made true.
- **T8 — One home.** A sentence said in two places is written once and read
  from there. A key's help is its field's description, which the template's
  comment, the command line, the editor's hover and the format pages show.
  A word on the page is the page declaration's or a state table's, never
  the page's code.
- **T9 — Words are not names.** Rewording changes no refusal code, key,
  command or option name, state name or field name, since programs and
  tests match on them. It never changes the person's own words either, such
  as a label from their mockup or a quote of them.

## 4. Moving or merging a document

Moving or merging a document is a review, not a file move:

1. Read it against the current code, and fix what has drifted or delete it.
2. Map its structure and its new siblings' (E1). Decide the shape before
   writing.
3. Merge overlaps into one home instead of carrying duplicates (D5).
4. Move open work into the plan (D3).
5. Give it its header (D1) and its line in § 5, in the same change.
6. Repoint every inbound reference in the same change, each found with
   `grep`, wherever it stands:
   - in the documents;
   - in the data femkit reads, such as a help's chapter of the manual or a
     formulation's science document;
   - in the tests;
   - in the generators.

   A note in code holds none, since code cites no document
   ([`process/conventions.md`](process/conventions.md) § 3).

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
  glossary of femkit's names, the rules every stored scientific quantity
  follows, and the settled choices.
- [`process/conventions.md`](process/conventions.md) — the order of work,
  design discipline, rules for code and configuration, working practice.

### Manual

- [`manual/README.md`](manual/README.md) — what the manual is, the way from an
  idea to a result, Get started — from a fresh machine to a solved demo and
  the page in eight steps — how to read its examples, and the words femkit
  uses.
- [`manual/1-install.md`](manual/1-install.md) — installing femkit and its
  engines, the commands typed every day, settings, where femkit keeps its
  files — one folder, `FEMKIT_HOME` — your theme, every command for
  environments, the machine record and the web page, and the developer
  tools.
- [`manual/2-start-a-project.md`](manual/2-start-a-project.md) — the projects
  root, femkit's demos and replacing one, the templates, project names and a
  copy of one of your projects; renaming, removing to the trash and
  restoring, a project as one zip, and a file uploaded from the page.
- [`manual/3-write-each-part.md`](manual/3-write-each-part.md) — each part of
  a project, a whole example and a mistake for each: the project file, a
  material, a component, the physics, a mesh recipe, the translators a
  project brings, observables, a study.
- [`manual/4-check-it.md`](manual/4-check-it.md) — reading `project check`:
  states and their words, errors, warnings and notes, `right:` and the
  choices; the project as a graph; a file edited on the page, what the
  change does shown before it is saved.
- [`manual/5-studies-and-cases.md`](manual/5-studies-and-cases.md) — studies,
  cases and their loops, `study prep` and `case list`, new cases from a
  changed file, axes crossed, looped and stepped together, and the engine
  chosen to solve them, `--engine`.
- [`manual/6-materials.md`](manual/6-materials.md) — a material's datasets — a
  value, a table, a formula — refractive index or permittivity, data that
  varies under a static study, the library and `GLOBAL/`, and importing from
  refractiveindex.info.
- [`manual/7-run-a-study.md`](manual/7-run-a-study.md) — running a study:
  what a case is apart from how it runs, the stages each case needs in the
  engine chosen — its geometry, mesh, solve, the read, your translators and
  observables — `study prep` and `study flow`, each solve's input with where
  each value comes from, the geometry job and each case's job, by
  `job launch` or `bash job.sh`, a second machine, a solve that failed or
  did not converge, where a solve is while it runs, `result show`,
  `result compare` and `case show`.

### Contracts

- [`contracts/framework.md`](contracts/framework.md) — packages and layers,
  which contract governs each concern, state machines, requests, the
  machine's record and results, the one way for each concern and the
  copies femkit allows, the map of every fingerprint (§ 5.1), and the chain
  from the person's files and settings to the run folders, in two layers
  (§ 7).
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
  every read and write passes through, the check frame, what femkit writes
  into a project, and the states of a part.
- [`contracts/materials.md`](contracts/materials.md) — the property list, the
  variables and dispersion models, the material format, the global library
  and a project's own, how a material is found, how a component assigns
  materials, a property's data for a case, the importers, and that no
  material states an engine's keyword for a property.
- [`contracts/geometry.md`](contracts/geometry.md) — what a component is, the
  geometry script and its contract, the groups of a built geometry, groups
  that share a piece and their checks, importing a CAD file, and the
  geometry's file format.
- [`contracts/mesh.md`](contracts/mesh.md) — the mesh card,
  `mesh/<recipe>.toml`, an engine-neutral description naming no mesher; the
  mesh's check; and each engine's route to the mesh: its meshers, its
  conversions, how each card key maps onto their settings, the report of
  each group's regions, and what ElmerGrid, Netgen's reader of Gmsh's mesh
  and Netgen's meshing keep, as measured.
- [`contracts/models.md`](contracts/models.md) — how a calculation is described
  once, with no engine: what a project adds to its tree, its definitions,
  the typed value and the one store, a physics, how a quantity is written
  and shown, the formulations with their step kinds and benchmarks, and
  several physics in one study; studies, observables parts, how a study's
  axes make cases or each case's loop, and a case's ID; a case matched
  against the map of the engine chosen to solve it, the match report, and
  each engine's rows proven for accuracy on easy exact benchmarks, never a
  convergence rate; what prep does with each line,
  customizations, and each solve's preparation, its record, its review and
  its locks; the observables computed after each engine's solve by the
  person's script; analyses; the commands of the `models` and `results`
  domains, the project as a graph, where each part lives, and the refusals
  of its rules.
- [`contracts/workflow.md`](contracts/workflow.md) — the design layer: the
  flowchart's phases; the stage kinds, declared as data, composed into a
  case's stages by the chosen engine's route; the typed artifacts, the
  meshers and converters as the route's tools, the read and the output
  translators; a study's graph and where each axis enters it; each stage's
  record and its ID; what holds a stage back; `study prep`, writing every
  stage at once, `study flow`, `case list`, `case show`, `project save`
  and a change's impact.
- [`contracts/translation.md`](contracts/translation.md) — how the person's
  engine-neutral files become one engine's instructions, and how each
  engine's run and results are read back: the keys, each engine's map, and
  each line's outcome — written, or `unsupported` with the
  engine's reason; the writer input, each value in the engine's units with
  its origin; the engine's grammar and the form it returns, rendered with
  each value's origin above its line and checked; each engine's parser and
  its one API — its reading of a run, the run-status record, its read into
  the standard form; the program package every engine whose input is a
  program shares; femkit's library for NGSolve; what each engine was
  measured to do with its input, its log and its results; the folders, file
  names and naming rules it follows; each map checked when it loads and
  held complete by the tests; what the person's scripts read, `defs`, and
  the names offered while editing; how a new engine, formulation or key is
  added.
- [`contracts/jobs.md`](contracts/jobs.md) — the run layer whole: the one
  table of where each tool runs; machine records and the probe; stage
  folders and their writing; a study's jobs, each a job folder and its
  `job.sh`, run by hand or by `job launch`; each stage's `run.sh` and
  femkit's opener; runs, their records and states, and a stage's and a
  job's states read from them; the monitor; and how femkit uses a
  scheduler.
- [`contracts/validation.md`](contracts/validation.md) — validation,
  information you ask for: a study's validation card, on or off by its key
  `enabled`, or not added; each validation declared as data with its
  tools, its stage beside the stage it looks at, which nothing takes from;
  its notices, information alone, saying what was measured, what was asked
  and what it cannot tell. Decided by ADR 0038; not built yet (plan § 4,
  H).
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
  — the name femkit, everywhere; amended by 0028.
- [`decisions/0002-paraview-visualization-boundary.md`](decisions/0002-paraview-visualization-boundary.md)
  — field visualization is outside femkit: the engines write files
  ParaView reads, and the person opens them there; amended by 0025 and
  0027; to be amended with plan § 4, V.
- [`decisions/0003-ngsolve-stability-first-baseline.md`](decisions/0003-ngsolve-stability-first-baseline.md)
  — the NGSolve release and toolchain pinned, and why; amended by 0017.
- [`decisions/0004-elmer-stability-first-baseline.md`](decisions/0004-elmer-stability-first-baseline.md)
  — the Elmer release and toolchain pinned, and why.
- [`decisions/0007-cmake-default-generator.md`](decisions/0007-cmake-default-generator.md)
  — femkit names no CMake generator; each project's default applies.
- [`decisions/0008-one-model-declared-abilities.md`](decisions/0008-one-model-declared-abilities.md)
  — one model, translated per engine through declared abilities, with every
  limitation shown or customized; the environment it names
  `postprocess` is `toolbox` ([`contracts/envs.md`](contracts/envs.md)
  § 3.1); amended by 0012, 0015, 0025, 0033 and 0034.
- [`decisions/0009-web-front-end.md`](decisions/0009-web-front-end.md)
  — the web front end is a React application with React Flow, built from
  its source where it is served, and never kept in git.
- [`decisions/0010-describe-the-system.md`](decisions/0010-describe-the-system.md)
  — the page describes the system's structure; each part's detail is
  text; amended by 0015.
- [`decisions/0011-project-structure.md`](decisions/0011-project-structure.md)
  — a project is parts in a fixed tree, reached through one door; amended
  by 0015 and 0025.
- [`decisions/0012-one-mesh-path.md`](decisions/0012-one-mesh-path.md)
  — Gmsh's meshing, in an environment of its own, the path Elmer's route
  takes; amends 0008; amended by 0016, 0017, 0020, 0025 and 0027.
- [`decisions/0013-geometry-scripts.md`](decisions/0013-geometry-scripts.md)
  — geometry is the person's Gmsh script, wrapped by a contract; amended by
  0015, 0018 and 0034.
- [`decisions/0014-materials.md`](decisions/0014-materials.md)
  — materials in femkit's own format, named once and per engine, global
  and local libraries; amended by 0027.
- [`decisions/0015-the-persons-files.md`](decisions/0015-the-persons-files.md)
  — femkit changes no file the person wrote; one set of templates starts
  them; amends 0008, 0010, 0011 and 0013; amended by 0018, 0028 and 0031.
- [`decisions/0016-every-step-runs-from-a-run-folder.md`](decisions/0016-every-step-runs-from-a-run-folder.md)
  — every step runs from a run folder by one machinery: judged by its
  check, made once per content, every run watched by a monitor; amends
  0012; amended by 0021, 0022, 0025, 0027, 0032, 0033, 0036 and 0037.
- [`decisions/0017-netgen-curves-ngsolve-geometry.md`](decisions/0017-netgen-curves-ngsolve-geometry.md)
  — curved geometry in NGSolve: Netgen meshes it, in a step of its own in
  `ngsolve`; amends 0003 and 0012; amended by 0020, 0027 and 0035.
- [`decisions/0018-one-graph-from-description-to-execution.md`](decisions/0018-one-graph-from-description-to-execution.md)
  — one graph from description to execution: a workflow layer of declared
  stages between the project and its jobs; a plain text editor on the
  page; amends 0013 and 0015; amended by 0020 and 0027.
- [`decisions/0019-section-order-block-states-axes-together.md`](decisions/0019-section-order-block-states-axes-together.md)
  — a project's parts read in sections, one plain state per block of the
  diagrams, axes that step together; a step's own mesh and the coupling
  loop's settings decided with the first coupling; amended by 0021, 0025
  and 0033.
- [`decisions/0020-each-engine-its-own-stages.md`](decisions/0020-each-engine-its-own-stages.md)
  — each engine its own mesh stages, never shared between engines; amends
  0012, 0017 and 0018; amended by 0025, 0027 and 0032.
- [`decisions/0021-definitions.md`](decisions/0021-definitions.md) —
  definitions in place of parameters: each a typed number with its unit, or
  computed by a function in `definitions.py` reading `defs.<name>`, femkit
  converting units; no value written as text; amends 0016 and 0019;
  amended by 0022, 0025, 0027, 0034 and 0036.
- [`decisions/0022-one-prep-step.md`](decisions/0022-one-prep-step.md) —
  one prep step, `study prep`, from a written study to what its jobs run;
  one entry for the command line and the page; amends 0016 and 0021;
  amended by 0025, 0027, 0032 and 0037.
- [`decisions/0023-react-flow-draws-elk-places.md`](decisions/0023-react-flow-draws-elk-places.md)
  — the page's diagrams: React Flow draws, ELK places them from the graph's
  declared order, in a worker.
- [`decisions/0024-codemirror-text-editor.md`](decisions/0024-codemirror-text-editor.md)
  — the page's text editor on CodeMirror 6: findings at their keys, each
  key's help on hover, its allowed values suggested as the person types.
- [`decisions/0025-one-engine-per-study-observables-after.md`](decisions/0025-one-engine-per-study-observables-after.md)
  — a study names no engine: one engine solves a run, chosen when the study
  is solved, `study prep --engine`, and no study is built on another; the
  observables come after the study, the person's script on each case's
  solve, in `toolbox`, the environment it names `postprocess`
  ([`contracts/envs.md`](contracts/envs.md) § 3.1), every declared output
  kept as netCDF; amends 0002, 0008, 0011, 0012, 0016, 0019, 0020, 0021 and
  0022; amended by 0027, 0032, 0033, 0034, 0036 and 0037.
- [`decisions/0027-the-translation.md`](decisions/0027-the-translation.md)
  — the translation: the person's files and the flowchart are the
  calculation's structure, engine-neutral, and its stages, folders and jobs
  are made only for a chosen engine, by that engine's route; one prep writes
  every stage, and stages do not chain; each value reaches the engine's
  input with its origin; accuracy on easy exact benchmarks, never a
  convergence rate; the environment it names `postprocess` is `toolbox`
  ([`contracts/envs.md`](contracts/envs.md) § 3.1); amends 0002, 0012,
  0014, 0016, 0017, 0018, 0020, 0021, 0022 and 0025; amended by 0028, 0032,
  0033, 0034, 0035, 0036 and 0037.
- [`decisions/0028-one-root-demos-no-test-switches.md`](decisions/0028-one-root-demos-no-test-switches.md)
  — one root for femkit's files, `FEMKIT_HOME`, every folder derived from it,
  only the projects root and the `femkit` link outside it; a test, a check
  by hand and the manual's tool each with a home of its own and nothing else
  different; no switch for a test in femkit's code, an operation's
  definitions its context's, a test's context holding its own copy; each
  project template a demo in the projects root, replaced only by
  `project demos`' plan, what it takes out moved aside, never deleted, and
  the formulations' benchmark projects, one place; amends 0001, 0015 and
  0027.
- [`decisions/0029-the-persons-theme.md`](decisions/0029-the-persons-theme.md)
  — the page's theme the person's to choose: their `theme.toml`, in the
  shipped theme's own format, laid over it and read by the one theme model,
  checked and applied when the page loads; femkit's theme, a colour-blind
  preset and the settings file's template written at every install as files
  to copy, never read.
- [`decisions/0031-managing-projects.md`](decisions/0031-managing-projects.md)
  — managing projects from the page and the command line: a breadcrumb
  back to the projects list; `project rename`; `project remove`, to the
  trash, never deleted, and `project restore`; a project folder's actions
  from one declared table; copy from a card; `project archive`, a stored
  zip, its size and what cannot travel shown first, made as it is read —
  streamed into the command line's `--to` or downloaded through a one-time
  address, never written into femkit's home; `project upload`, one file
  into a folder the person picks, a file replaced only on their
  confirmation; amends 0015.
- [`decisions/0032-one-job-per-case.md`](decisions/0032-one-job-per-case.md)
  — one job per case, a sweep that keeps the mesh a loop inside its solve:
  an axis that changes what the geometry or the mesh is handed making
  cases, every other axis each case's loop, run on its one mesh as the
  engine's route says, its observables over the loop's dimensions; a job
  holding one case's stages after its geometry, written again by each
  prep, the study's geometries made once by a job of their own; a job
  asking what its stages ask together; Runs drawing one job, chosen in its
  header; amends 0016, 0020, 0022, 0025 and 0027; amended by 0035 and 0037.
- [`decisions/0033-a-finding-is-a-fact.md`](decisions/0033-a-finding-is-a-fact.md)
  — femkit sets up the room: it shows the person's parts and how they
  connect, lets them edit and run them; a finding is a fact about the
  files — something missing, a name pointing at nothing, a wrong form, no
  translation, no value — and femkit never judges the geometry, the
  physics, the material data or the design: the places, the "not checked
  yet" state, the loss sign, the axis classes and a solve held back on an
  approximated or unproven line withdrawn; amends 0008, 0016, 0019, 0025
  and 0027; amended by 0034 and 0038.
- [`decisions/0034-the-translation-is-a-map.md`](decisions/0034-the-translation-is-a-map.md)
  — the translation is a map: the keys the person writes, each engine's
  complete map of them by level of group, checked when it loads, a grammar
  that decides nothing, each row writing its line or saying why the engine
  lacks it, none naming a run that checked it, and one namespace, `defs`,
  for the person's scripts, each stage handed only the values its scripts
  read; amends 0008, 0013, 0021, 0025, 0027 and 0033; amended by 0035,
  0037 and 0038.
- [`decisions/0035-an-engine-script-is-a-library-and-tables.md`](decisions/0035-an-engine-script-is-a-library-and-tables.md)
  — an engine whose input is a program, NGSolve: femkit's main loop,
  running the case's steps in order, each by one call, and coupling their
  fields; one module for each physics, never generated, given its step's
  tables; femkit's library, one API, each function taking a table; the
  case reaching it as tables, a file of the form with each value's origin
  above it and each row's section naming how the library applies its line;
  a physics of the person's answering the same call; a block its own node,
  in its tool's environment, and no step merged into another; NGSolve
  meshing the shared geometry with Netgen; amends 0017, 0027, 0032 and
  0034; amended by 0036 and 0037.
- [`decisions/0036-a-card-is-made-from-what-it-depends-on.md`](decisions/0036-a-card-is-made-from-what-it-depends-on.md)
  — a card is made from what it depends on, and nothing else: its inputs,
  the stages it takes from, the person's files and the engine, each part's
  fingerprint kept apart by its name; never femkit's code, how its
  environment is installed, a whole plan or a part of a declaration it
  does not read; a femkit update changes no prepared folder, the person
  preparing again; one way to compute a fingerprint; amends 0016, 0021,
  0025, 0027 and 0035; amended by 0037.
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
  opener, decided at prep, with no launch-door gate; one program package
  for every engine whose input is a program; a machine, once set, never
  changed, a second machine a second run folder; Elmer's mesh cut for its
  processes in the solve's own run; fewer parts; one name for each thing;
  amends 0016, 0022, 0025, 0027, 0032, 0034, 0035 and 0036.
- [`decisions/0038-validation-is-information-you-ask-for.md`](decisions/0038-validation-is-information-you-ask-for.md)
  — validation is information you ask for: a study's validation card is
  on, off or not added, off being the workflow bypassing it; each validation
  beside the stage it looks at, which nothing takes from, so it never stops
  a run or remakes a stage; its notices facts for an experienced
  scientist, never a finding, a grade or advice; the first, `mesh-sizes`,
  what the mesh made beside the sizes asked; amends 0033 and 0034.

### Plan

- [`plans/plan.md`](plans/plan.md) — everything not built yet: where femkit
  stands, the person's workflow and the step that builds each part of it, how
  the work is done, the road of steps with their acceptance, questions and
  decisions not yet in a contract, framework debts, the bowtie model's data,
  and jobs across several nodes.
