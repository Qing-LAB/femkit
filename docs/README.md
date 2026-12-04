# femkit documentation

**Role:** index
**Status:** current
**Authority:** the one list of documents, and the rules every document
follows; [`../PROJECT_CONTRACT.md`](../PROJECT_CONTRACT.md) says which
document wins

This is the one index. Every document in the repository has exactly one line
here (§ 5), added in the same change that adds, moves or removes it. A
document not listed here does not exist; review looks for files without a line
and lines without a file.

## 1. Structure

Documents are grouped by what a reader is working on; the header says what
kind of document each is.

| folder | holds |
|---|---|
| *(root)* | this index; [`design.md`](design.md) — mission, design values, scientific-data rules, settled choices |
| `contracts/` | one contract per package, named after it, with the exceptions [`contracts/framework.md`](contracts/framework.md) § 1 names |
| `reference/` | pages generated from the schema models by `femkit schema docs`; never edited by hand |
| `science/` | equations, assumptions, validity limits, citations, observable definitions |
| `decisions/` | ADRs, `NNNN-short-name.md`, one settled choice each |
| `process/` | how work is done: the order of work, design discipline, rules for code |
| `plans/` | one file, [`plans/plan.md`](plans/plan.md): everything not built yet |
| `manual/` | the user manual: for the person using femkit — what to type, what to write, what femkit shows — rich in examples and diagrams |
| `assets/` | images the documents and the README show |

## 2. Rules for documents

- **D1 — Header.** Every document begins with `Role`, `Status` and
  `Authority`. `Role` is one of the table below; `Status` says what is true
  now (`current`, or `current; what is not built yet is marked so`);
  `Authority` names what the document decides, and nothing else.
- **D2 — Present tense.** A document says what is true now. What is not built
  is marked so in one sentence that names its section of the plan; planned
  behavior is never described as if it existed.
- **D3 — One plan.** Every open item lives in [`plans/plan.md`](plans/plan.md)
  and nowhere else. A contract states its rule and points to the plan for
  status. The plan shrinks as work lands and keeps no record of it.
- **D4 — No history in the repository.** A review finding is fixed in the
  contract and the code; what the next step needs goes into the plan. No dated
  review, handover, evidence or changelog document is added. Superseded text
  is deleted, not archived; version control keeps it.
- **D5 — One home per fact.** A document links the authority and may summarize
  it in one sentence; it never carries a second field list, state table,
  formula, default or validation rule that could drift
  ([`../PROJECT_CONTRACT.md`](../PROJECT_CONTRACT.md) § 1).
- **D6 — Links.** A link is a relative path to the file. In a document written
  by hand, a section is named in plain text (`§ 4.2`), never as a `#` anchor,
  so a heading can change without breaking links; a generated reference page
  links its own headings, since one generator writes both.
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
| reference | generated from the schema models | promises, or text written by hand |
| process | how work is done, and the rules a review checks | rules of a single package |
| manual | for the person using femkit, in their words: what to type, write and see, step by step, each step an example the tests run, with diagrams | developer terms, femkit's internal names, a contract as the explanation, a rule no contract states |
| ADR | one decision: context, alternatives, reason, consequences | living interface documentation |
| plan | unfinished work, its order and its acceptance | claims that planned behavior exists; history |

## 3. How documents are written

- **E1 — Structure first, never append.** Before a document is changed, map
  its sections and its siblings', and put the new content where it belongs. A
  merge rewrites the combined content into one structure; it is never a
  concatenation.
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
  several short sentences (the person, 2026-12-02: "why the fuck you now
  cannot even speak correct english?").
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
- **M4 — Accurate, by test.** Every example marked as run is run by the basic
  tests in a temporary projects root, in its chapter's order, and must print
  what the manual shows — a moment femkit prints, which differs between two
  runs, compared as a name, in the form femkit printed it: one moment
  wherever the chapter shows it, and the one a later line types back; every command and option the manual names exists;
  every command femkit has appears in it; every link resolves
  ([`contracts/testing.md`](contracts/testing.md) § 3). An example is not a
  second home of a fact (D5): the tests hold it to femkit's real output. For
  the full list of a file's keys it links the generated reference pages.
- **M5 — The person's help points here.** A command's help, at its end, and
  a file femkit gives the person, at its head, name once the manual's
  chapter that explains them; a key's or an option's help is its sentence
  alone — on the page, with the field's own section of the manual where the
  manual explains it beyond that sentence. None cites a contract or the
  plan; a message says what is not built yet in plain words, never by the
  plan's section
  ([`contracts/core.md`](contracts/core.md) § 2).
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
  sentence. The lengths are `core/text.py`'s `LINE`, `HELP` and `SENTENCE`,
  and a test holds every help to them. What needs more is the manual's, which
  the command's help and the file's head name already:
  `(manual: 4 · Check it)`.
- **T3 — A refusal: what is wrong, then the fix.** It says what is wrong,
  then the command that fixes it; why only where it is not obvious.
- **T4 — The person's words.** Each concept has one word, the one the
  manual's glossary gives ([`manual/README.md`](manual/README.md), "Words
  femkit uses"), on the page, the command line, the files and the manual
  alike. No word of femkit's design reaches them — "the person",
  "declaration", "subject", "door", "residue", "femkit's own", "the one …",
  an operation, a request, an outcome, a contract's section, a module's
  name — unless it names a key they write; `core/text.py`'s `INTERNAL`
  lists those a test finds in a help.
- **T5 — Concrete.** A text names the file, the key, the value or the
  command: `config init --projects PATH`, not "the setting that names where
  projects go".
- **T6 — On topic.** No clause about how femkit works inside that the reader
  cannot act on.
- **T7 — True.** A text promises only what femkit does; one found untrue is
  made true.
- **T8 — One home.** A sentence said in two places is written once and read
  from there: a key's help is its field's description, which the template's
  comment, the command line, the editor's hover and the reference pages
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

- [`design.md`](design.md) — why femkit exists, its design values, the rules
  every stored scientific quantity follows, and the settled choices.
- [`process/conventions.md`](process/conventions.md) — the order of work,
  design discipline, rules for code and configuration, working practice.

### Manual

- [`manual/README.md`](manual/README.md) — what the manual is, the way from an
  idea to a result, how to read its examples, and the words femkit uses.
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
  material, a component, the physics, a mesh recipe, observables, a study.
- [`manual/4-check-it.md`](manual/4-check-it.md) — reading `project check`:
  states and their words, errors, warnings and notes, `right:` and the choices; the project
  as a graph; a file edited on the page, what the change does shown before
  it is saved.
- [`manual/5-studies-and-cases.md`](manual/5-studies-and-cases.md) — studies,
  cases, `study prep` and `case list`, new cases from a changed file, axes
  crossed and stepped together, and the engine chosen to solve them,
  `--engine`.
- [`manual/6-materials.md`](manual/6-materials.md) — a material's datasets — a
  value, a table, a formula — refractive index or permittivity, data that
  varies under a static study, the library and `GLOBAL/`, and importing from
  refractiveindex.info.
- [`manual/7-run-a-study.md`](manual/7-run-a-study.md) —
  running a study: the stages each case needs in the engine chosen — its
  geometry, mesh, solve and observables — `study prep` and `study flow`,
  each solve's input with where each value comes from, the three jobs that
  run them, a solve that failed or did not converge, `result show` and
  `case show`.

### Contracts

- [`contracts/framework.md`](contracts/framework.md) — packages and layers,
  which contract governs each concern, state machines, requests and outcomes,
  and the map of every fingerprint, from where it is made to where it is
  checked (§ 5.1).
- [`contracts/core.md`](contracts/core.md) — the building blocks every package
  uses: schema, directories, persistence, locks, event logs, processes, errors.
- [`contracts/api.md`](contracts/api.md) — how an operation is declared, and
  how the command line serves it.
- [`contracts/web.md`](contracts/web.md) — the web surface: its routes,
  access and serving, and the page — its vocabulary, declaration, layers,
  elements and styles, and the theme the person chooses.
- [`contracts/definitions.md`](contracts/definitions.md) — what femkit ships:
  the control environment, engine environments and each engine's plan —
  how the calculation's conceptual steps become its stages — manager and
  scheduler kinds.
- [`contracts/config.md`](contracts/config.md) — where configuration lives —
  femkit's one root, `FEMKIT_HOME`, and the two places outside it — what a
  machine record is, and the page's theme the person chooses.
- [`contracts/envs.md`](contracts/envs.md) — how an environment is installed,
  validated and entered, and the install script.
- [`contracts/projects.md`](contracts/projects.md) — the projects root and
  femkit's demos in it, a project's tree and parts, addresses, the one door
  every read and write passes through, and the check frame.
- [`contracts/materials.md`](contracts/materials.md) — the property list, the
  material format, the global and local libraries, a property's data for a
  case, importers.
- [`contracts/geometry.md`](contracts/geometry.md) — the geometry script, its
  contract, the mesh recipe as an engine-neutral description naming no
  mesher, the groups of a built geometry, the mesh's check, and each engine's plan for the
  mesh — its meshers and conversions, the report of each group's regions —
  ElmerGrid's and NGSolve's reading of Gmsh's mesh as measured, and
  importing.
- [`contracts/models.md`](contracts/models.md) — how a calculation is described
  once, a study naming no engine, solved by the engine chosen when it is
  solved, matched against that engine's declared and proven abilities —
  proven for accuracy on easy exact benchmarks, never a convergence rate —
  decided on, customized and prepared, its input writer handed each value in
  the engine's units with its origin, and its observables computed after
  each case's solve by the person's script, kept in the one store; each
  engine's parser — its input written, rendered with each value's origin
  above its line and checked, its run-status record, its read — results and
  analyses.
- [`contracts/workflow.md`](contracts/workflow.md) — the line between a
  study's structure, the flowchart, and its translation; the building
  blocks, declared as data, composed into a case's stages by the chosen
  engine's plan, each in an environment of its own; a study's workflow
  graph and where each axis is fed; a stage's identity, state, folder
  writing and its study's jobs, one for each case and one for its
  geometries, a sweep that keeps the mesh a loop in its solve; one prep step from a project to what its jobs run, writing
  every stage at once, each job ending with its next step; `study flow`,
  `case list`, `case show`, a change's impact and `project save`.
- [`contracts/translation.md`](contracts/translation.md) — how `study match`
  and `study prep` turn the person's engine-neutral files into one engine's
  instructions: the keys, each engine's map, the engine's grammar and each
  line's outcome — `exact`, `approximated`, `left_out`, `unsupported`; the
  folders, file names and naming rules it follows; each map checked when it
  loads and held complete by the tests; what the person's scripts read,
  `defs`, and the names offered while editing; how a new engine,
  formulation or key is added. Not built yet.
- [`contracts/jobs.md`](contracts/jobs.md) — machine records and the probe;
  calculation folders, run scripts, runs, the jobs launched from a machine
  and the monitor — batches and sequences, several jobs as one submission,
  each job's next step — and how
  femkit uses a scheduler.
- [`contracts/testing.md`](contracts/testing.md) — test tiers, isolation, what
  earns a test, and the runner: the one way the suite runs, and every run's
  log kept.

### Reference (generated)

- [`reference/definitions.md`](reference/definitions.md) — every field of the
  shipped definition files.
- [`reference/config.md`](reference/config.md) — every field of `config.toml`.
- [`reference/machines.md`](reference/machines.md) — every field of a machine
  record.
- [`reference/parts.md`](reference/parts.md) — every field of a project's parts:
  the project file, physics, studies, observables parts, and each part
  another package registers.
- [`reference/cases.md`](reference/cases.md) — every field of a case's
  `case.json`.
- [`reference/jobs.md`](reference/jobs.md) — every field of a job request
  and a run's records, and every file of a calculation folder, a launch
  folder and a run, with its writer and readers.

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
  observables functions, which femkit runs, and femkit reads no field; to
  be amended with plan § 4, V: the person's own figures, and a quick look
  at a case's field in the page.
- [`decisions/0003-ngsolve-stability-first-baseline.md`](decisions/0003-ngsolve-stability-first-baseline.md)
  — the NGSolve release and toolchain pinned, and why.
- [`decisions/0004-elmer-stability-first-baseline.md`](decisions/0004-elmer-stability-first-baseline.md)
  — the Elmer release and toolchain pinned, and why.
- [`decisions/0005-cuda-environments.md`](decisions/0005-cuda-environments.md)
  — GPU builds are separate `-cuda` environments, built on request.
- [`decisions/0006-toolchain-first.md`](decisions/0006-toolchain-first.md)
  — each environment declares its toolchain, proven before any source is
  fetched.
- [`decisions/0007-cmake-default-generator.md`](decisions/0007-cmake-default-generator.md)
  — femkit names no CMake generator; each project's default applies.
- [`decisions/0008-one-model-declared-abilities.md`](decisions/0008-one-model-declared-abilities.md)
  — one model, translated per engine through declared abilities, with every
  limitation shown, decided or customized; amended by 0033: only what an
  engine cannot take holds a solve back, with T, and decisions are
  withdrawn; by 0034: an engine's abilities are its map.
- [`decisions/0009-web-front-end.md`](decisions/0009-web-front-end.md)
  — the web front end is a React application with React Flow, built and
  shipped in the package.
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
  every run watched by a monitor; amended by 0026: a run starts clean; by
  0033: `project check` observes no group's place; by 0036: no install
  fingerprint in what a step is made from.
- [`decisions/0017-netgen-curves-ngsolve-geometry.md`](decisions/0017-netgen-curves-ngsolve-geometry.md)
  — curved geometry in NGSolve: Netgen meshes it, in a step of its own in
  `ngsolve`; amended by 0027: Netgen meshes for NGSolve at every order, as
  its plan says; by 0035: in a block of its own, never inside the solve.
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
  taking what it builds on at its launch; and by 0032: one job per case.
- [`decisions/0023-react-flow-draws-elk-places.md`](decisions/0023-react-flow-draws-elk-places.md)
  — the page's diagrams: React Flow draws, ELK places them from the graph's
  declared order, in a worker; its node editor's slots and copies amended
  2026-11-29 by `web.md` § 2.2's assignment rule.
- [`decisions/0024-codemirror-text-editor.md`](decisions/0024-codemirror-text-editor.md)
  — the page's text editor on CodeMirror 6: findings at their keys, each
  key's help on hover, its allowed values suggested as the person types.
- [`decisions/0025-one-engine-per-study-observables-after.md`](decisions/0025-one-engine-per-study-observables-after.md)
  — a study names no engine: the engine is chosen when it is solved,
  `study prep --engine`, one engine solves a run and each engine's solves
  are kept apart — the solve the one step bound to an engine, every other
  step in an environment of its own, the mesh recipe naming its mesher; no
  study is built on another; coupling across engines is to be studies
  feeding each other, after M9; observables come after the study — the person's script on each case's
  solve run, in femkit's `postprocess` environment with its project's packages,
  output translators between them where the script needs a standard form;
  every declared output kept as netCDF with its metadata; input writers,
  folder writing and translators each named once; amended by 0027: the
  recipe names no mesher, each engine's plan realising the mesh, its
  meshes its own and the geometry shared; no stage before an engine is
  chosen; and the observe stages ride no solve job; by 0032: a spectrum an
  observable over its case's loop, a case's observe stages riding its job;
  by 0033: no place handed with a group; by 0034: an observable's
  definitions and groups read from its code, not listed under `takes`; by
  0036: an observe stage made from no install fingerprint and no project's
  packages.
- [`decisions/0027-the-translation.md`](decisions/0027-the-translation.md)
  — the translation: the person's files and the flowchart the calculation's
  structure, engine-neutral, and its stages, folders and jobs made only when
  it is consolidated for a chosen engine, by the plan that engine declares —
  which building blocks realise each conceptual step, split or not, and
  how each option maps onto its settings; the mesh recipe an engine-neutral
  description each engine's plan realises its own way, the hand-over stage
  withdrawn into it, the block that makes the engine's mesh writing the
  report that is the one home of each group's regions as the engine names
  them; one prep writing every stage, a run taking what it builds on
  at its launch — the newest run, which must be finished, or through the run
  another share's run read — and recording which run it read; every group
  name an input uses held to the mesh's before the engine runs, since both
  engines drop a misspelt one; stages that do not chain, a study's meshing,
  solves and observing three jobs the person launches, each offered by its
  stages' states — amended by 0032; a value varying in space a field's formula in femkit's
  small grammar or data over the coordinates; the input writer returning the
  form of its input, spelling each value femkit hands it converted into the
  engine's units with its origin, naming groups, which femkit renders and
  checks against its own list; every job ending with its next step, a
  launch taking the members whose inputs finished, `--from` and `case
  show`; every program a stage runs in `programs.toml`; `--engine` one
  field; `result show` and `result compare`; a solve that did not converge
  `finished` with a warning; the first standard form, a solve's values at
  its nodes; accuracy on easy exact benchmarks, not convergence, their
  tolerances set from measurement, and benchmark projects under the
  projects root — amended by 0028: they are the demos; brought to what was measured on Gmsh 4.15.2, Elmer 26.2
  and NGSolve 6.2.2606, 2026-11-28; amended by 0033: no solve held back
  on an approximated or unproven line, no measuring of a mesh, no places;
  by 0034: each engine's map decides what its input holds, the input
  writer its grammar; by 0035: no step merged into another block, and for
  an engine whose input is a program, the case's tables read by femkit's
  main loop.
- [`decisions/0026-environments-under-condas-management.md`](decisions/0026-environments-under-condas-management.md)
  — environments under conda's management, named `femkit` and
  `femkit-<name>`, their prefix the one conda names so; the recipe decides
  what goes in, the person's settings set aside or refused — pip's and npm's
  too — and a recipe change rebuilds; one clean-start
  door for every call, run scripts included, femkit's own process isolated
  and keeping the shell but library injection; amends 0016.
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
- [`decisions/0030-developer-tools-opt-in.md`](decisions/0030-developer-tools-opt-in.md)
  — test tooling as opt-in records of any kind — conda, pip, step — of the
  environment the tests run in, the person's earlier tool's shape copied:
  `web`'s Playwright and pytest-playwright, by its own pip, and a step
  putting chromium inside the prefix, taken only with `--with-dev-tools`,
  bootstrap's too installing the web environment; presence read off disk;
  doctor's `opt-in:` row; the web tier run through the environment's own
  activation; a browser test skipping, naming the command.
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
  a job of their own; a job asking what its stages ask together; several
  jobs sent as one submission, their only relation; Runs drawing one job,
  chosen in its header; amends 0027, 0022 and 0025; amended by 0035: an
  engine's own loop run by femkit's main loop.
- [`decisions/0033-a-finding-is-a-fact.md`](decisions/0033-a-finding-is-a-fact.md)
  — femkit sets up the room: it shows the person's parts and how they
  connect, lets them edit and run them; a finding is a fact about the
  files — something missing, a name pointing at nothing, a wrong form, no
  translation, no value — and femkit never judges the geometry, the
  physics, the material data or the design: the places, the "not checked
  yet" state, the loss sign, the axis classes and a solve held back on an
  approximated or unproven line withdrawn; amends 0008, 0016, 0019, 0025
  and 0027; amended by 0034: a key with no row femkit's defect, never a
  finding.
- [`decisions/0034-the-translation-is-a-map.md`](decisions/0034-the-translation-is-a-map.md)
  — the translation is a map: the keys the person writes, each engine's
  complete map of them by level of group, checked when it loads, a grammar
  that decides nothing, four outcomes, a row written before a run checks
  it, and one namespace, `defs`, for the person's scripts, each stage handed
  only the values its scripts read; amends 0008, 0013, 0021, 0025, 0027 and
  0033; amended by 0035: for an engine whose input is a program, the
  grammar spells the case's tables, and a row's section names how the
  library applies its line.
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
  number for each program, not a stamp for an engine's package.
- [`decisions/0036-a-card-is-made-from-what-it-depends-on.md`](decisions/0036-a-card-is-made-from-what-it-depends-on.md)
  — a card is made from what it depends on, and nothing else: its inputs,
  the stages it takes from, the person's files, the engine and where it
  runs, each part's fingerprint kept apart by its name; never femkit's
  code, how its environment is installed, a whole plan or a part of a
  declaration it does not read; a serial number for each file of femkit's
  code, recorded with each copy in the folder's and each run's
  `prepared.json`, printed as the case's line, a newer serial marked; a
  femkit update changes no prepared folder, the person preparing again;
  one way to compute a fingerprint; amends 0016, 0021, 0025, 0027 and
  0035.

### Plan

- [`plans/plan.md`](plans/plan.md) — everything not built yet: where femkit
  stands, the person's workflow and the step that builds each part of it, how
  the work is done, the road of steps with their acceptance, questions and
  decisions not yet in a contract, framework debts, the bowtie model's data,
  and jobs across several nodes.
