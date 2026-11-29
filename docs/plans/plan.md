# femkit plan

**Role:** plan
**Status:** current
**Authority:** open work only, its order and its acceptance; `docs/contracts/`
governs the code, and this plan never overrides a contract

## 1. Goal and where femkit stands

**Goal.** femkit makes a finite-element result inspectable and reproducible,
from physical intent through visualization, on a workstation or a cluster
([`../design.md`](../design.md)). This plan's end is the plasmonic bowtie
nanogap studied on a cluster: described once, solved by Elmer and by NGSolve,
each engine's accuracy validated on easy exact problems, and the two engines'
consistency shown, before any physical study (§ 4, the bowtie; its data,
§ 8).

**The person's model.** The person writes every part of a project — its
definitions, geometry script, materials, physics, mesh recipe, studies, and
observables with their script — in their own editor, and femkit changes none
of it. femkit starts
them from one set of project templates, checks what they wrote, and says
exactly what is wrong and what would be right. Then it turns the project into calculations:
geometry, mesh and solve, each run from a folder the person can open, the
solve in the engine chosen when the study is solved — no file names one;
then each case's observables, computed by the person's script from its
solution, and compared across cases and engines
([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)).

**Where it stands.** A project is written, checked and turned into cases,
and each case's geometry and mesh are made in folders of their own, run as
jobs on a workstation; nothing is solved yet. What comes next is the
translation (§ 4, T;
[ADR 0027](../decisions/0027-the-translation.md)): a study's flowchart
turned, for the engine chosen, into every stage folder its cases need — the
engine's meshing, the solve and the observables among them — run as the
study's jobs through `job launch`, built in five slices — `laplace_square`
in Elmer, then in NGSolve with `result compare`, then `two_material`, then
the field-formula and field-data benchmarks of the third template,
`charged_square`, then the match and the proof; then the jobs layer under
those jobs (§ 4, J).

**Built**, with the basic test tier covering it:

- the framework: operations, plan and apply, event logs, locks, every state
  machine declared as data, the generic command line; every result a report the
  terminal writes and the page draws ([`../contracts/web.md`](../contracts/web.md)
  § 7.7); every refusal with its kind, code and subject
  ([`../contracts/core.md`](../contracts/core.md) § 9); exact quantities, the
  unit table and its one grammar (§ 11 there);
- the installer: the install script, the control environment, engine
  environments built from pinned sources with their toolchain proven first and
  validated by their checks, the conda and mamba manager kinds (mamba 1.x and
  2.x); every environment an ordinary named one the manager keeps, `femkit`
  and `femkit-<name>`, its prefix asked of the manager; every process for an
  environment started clean, from one declared start, and entered by the
  manager's own `run` or activation; the machine probe, its record, `doctor`,
  per-machine activation settings; the `femkit` command linked from
  `~/.local/bin`, on the path of every shell;
- a project written by hand and checked before anything runs
  ([`../contracts/projects.md`](../contracts/projects.md),
  [`../contracts/models.md`](../contracts/models.md),
  [`../contracts/geometry.md`](../contracts/geometry.md),
  [`../contracts/materials.md`](../contracts/materials.md)): the shipped
  layout; every part kind's schema and check — the project file and its
  definitions — values, and Python functions in `definitions.py` run in
  `model_prep` — a component's contract and its assignment, physics, mesh
  recipes naming their mesher, studies naming no engine — the engines that
  can solve each shown as a fact, the engine chosen by `study prep
  --engine` — and observables parts reading studies, each observable
  computed by its function in `observe.py`, read without running it; one
  set of templates, `laplace_square` and `two_material`, each one study and
  an observables part reading it, each passing `project check` and
  its comments held to the schemas' help, which names the manual's chapter;
  `project new --from`, `project list|check|graph`, `study list`, `case
  list`; cases named by their content;
- materials ([`../contracts/materials.md`](../contracts/materials.md),
  [`../science/material-data.md`](../science/material-data.md)): the property
  list and its equivalent forms; datasets as values, tables with their digest,
  and the `sellmeier` and `drude_lorentz` models, with their signs and their
  passive data checked; the global library, seeded by the first `project new`,
  `GLOBAL/` and project-first lookup, femkit's changed shipped materials
  offered; a static step refusing data that varies; the conversions a
  frequency step will use, exact; `material import` of refractiveindex.info's
  files, each into a new material;
- running on a workstation ([`../contracts/jobs.md`](../contracts/jobs.md)):
  a calculation folder written by hand or by prep, `job
  prepare|launch|status|list|cancel`, batches and sequences, the run script
  and the monitor — the review's fixes written into `jobs.md` parked, to be
  read again against the folders T makes (§ 4, J);
- the workflow ([`../contracts/workflow.md`](../contracts/workflow.md)): a
  case's stages declared as data, each step in an environment of its own, a
  study's geometries and meshes its own, holding nothing of an engine,
  their identity and state; `study prep`, from a written study to the job
  that makes its geometries and meshes, planned whole before anything is
  written; `study flow`; its definitions computed and kept by the one store
  — but `project check` reading a built geometry (§ 4, T);
- the user manual ([`../manual/`](../manual/README.md)), chapters 1–7, its
  examples run against femkit's real output by the basic tests;
- the web server: `serve`, its supervisor and rotated log, the routes in token
  mode; the page — the landing, the Project workspace, Runs with Preview and
  Prep, Operations and the documents, light and dark, every design value in
  `theme.toml` (§ 4, G, what is left);

**Proven** on a workstation: a clean `env bootstrap` with conda, and again with
mamba 2.9.0, builds and validates `elmer` (seven checks) and `ngsolve` (six),
writes the machine record, and `doctor` reports the machine ready. The person's
cluster runs are open (M1, M7.1).

**Not built**, in the road's order (§ 4): a study's stage folders for an
engine — the mesh made by the engine's own plan, from the shared geometry;
the solve, its input written by its engine's input writer and checked; the
output translators and the observe stage — each riding one of the study's
three jobs; a value varying in space, a formula or data; the match against
an engine's abilities, a case's observables computed after its solve, read
back and compared (T); the jobs layer's parked fixes (J); jobs sent to a scheduler (M4); a case
taking a material's data at a wavelength, and analyses (M9); studies feeding
studies (after M9); the page's palette of the templates' parts, its job boxes
and the elements left (§ 4, G); the person's figures and a quick look at a
case's fields in the page (§ 4, V); sign-in, TLS and uploads.

## 2. The person's workflow

The whole way through, each line with the step of § 4 that builds it. The
chain behind it is [`../contracts/models.md`](../contracts/models.md) § 1.

| # | the person | femkit | built by |
|---|---|---|---|
| 1 | `bash scripts/install-env.sh bootstrap` | builds and proves the control environment and the default ones — `elmer`, `ngsolve`, `gmsh`, `model_prep` and `postprocess` — writes the machine record; `doctor` says ready | built; the cluster runs, M1 |
| 2 | `config set paths.projects '"/data/projects"'` | sets the projects root | built, and `config init` asks for it |
| 3 | `project new bowtie --from laplace_square`, a template, or `--from` a project of theirs | copies it whole, never over an existing project; on a new root, seeds the global material library | built |
| 4 | writes each part as text — in their own editor, or the page's when the project is remote — the manual beside them: a study, naming no engine; an observables part — `observables.toml` and `observe.py` — naming the studies it reads; `material import` brings a refractiveindex.info file in as a new material | each key of a template carries its help as its schema states it, naming the manual's chapter | built |
| 5 | `project check` | each finding names the file, the key, what is wrong and what would be right; the first finding is the next step; what needs the built geometry is "not checked yet" | built, the same in the page with its text editor; the templates to copy there, G |
| 6 | `study prep --dry-run`, then `study prep`, with `--engine` to choose the engine that solves; `case list` | plans the study whole — every value, one case per axis point, its stages, each job's fit — and writes nothing if any of it is refused; refused while errors stand | built |
| 7 | `job launch` on what prep wrote; `job list`, `job status`, `job cancel`; `study flow` | each case's geometry and mesh stages, the study's own, and the job that makes them — with `--engine`, the engine's own plan for the mesh — its meshing and any conversion, each in its environment — its report giving each group's regions as the engine names them; runs the geometry script in the `gmsh` environment and checks the promised groups; meshes in each mesher's environment — or passes the script's own mesh through — and checks each group; keeps every result to be looked at, with the line that opens it; `project check` then reads each group's place from the built geometry | built on a workstation, its review's fixes J; the engine's meshing plan and `project check` reading the built geometry, T; the page's workflow view, G |
| 8 | `study match STUDY --engine E` | each element exact, approximated or unsupported, proven or not, in the engine chosen; the person answers open lines under its name in the study's `[solve]`; an open line holds back that case's solve alone | T |
| 9 | on a fresh machine, where every line is `unproven`: `formulation verify --engine E`, the benchmark jobs launched, then `formulation record --engine E` | preps the studies of the demos the benchmark set names (`demos/<name>`, the one place the examples stand; a demo out of date or changed replaced first through its plan, on the person's yes) in that engine, every stage at once, on this machine; each job ends with the next, the last with `formulation record`, which records each ability whose easy exact benchmarks the engine reproduced within their accuracy tolerance | T (electrostatics), M9 (Maxwell) |
| 10 | nothing more to prep: line 6's `study prep --engine E` wrote every stage; `job launch` of the solve job, then of the observe job, each offered by its stages' states once the job before it finished — every job ending with that next step, a launch taking the members whose inputs finished | with the meshing job, each case's solve stage in that engine — its input the form its engine's input writer returns, naming each group, rendered by femkit with its provenance, shown in the preview and checked against femkit's own list before anything is written, its `stage.json` and `job.toml` — and an observe stage for each case and each observables part that reads the study, with the solve and observe jobs | T; the jobs layer under them, J |
| 11 | `job launch\|status\|cancel` through SLURM | submits, watches, cancels what prep wrote | M4; built on a workstation (line 7) |
| 12 | `job launch` of each study's solve job, then of its observe job (line 10); `result show --study S --engine E`, `result compare --study S --engine A --engine B`; `case show` | each case's observables, computed by the person's functions from its solution, in femkit's `postprocess` environment, after its solve, launched by the person; adding one runs its observe stage again, never the solve; each observable shown as a number, a complex number or an array; a comparison — the two engines' consistency; which run each stage read and what it was prepared with, in words | T; the jobs layer, J |
| 13 | looks at a case's fields: their own figures, drawn by `observe.py`; a quick look in the page | the figures kept as declared outputs and shown with the case; the field as a surface a standard translator makes, drawn by vtk.js — coloured, turned, cut by a plane; ParaView for the rest | V |
| 14 | analyses | the cross-engine check — an analysis of two engines' solves of one study's cases — spectra; fields to ParaView; a convergence study the person's own, mesh sizes on a study's axis computed in their script | M9 |
| 15 | the bowtie | the mesh, padding and layer ladder converged and cross-checked; then wavelength, gap, water or air; then tunneling | after M9 |
| 16 | studies feeding studies | physics in different engines: a study taking another study's result, case by case, and studies feeding each other until they settle | after M9 |

Throughout: `serve start` on a login node, over a socket reached with `ssh -L`
— built; its cluster run is the person's (M7.1).

## 3. How the work is done

The rules live in [`../process/conventions.md`](../process/conventions.md); in
one line each:

- **Order:** architecture, then framework and API, then the contract, and the
  code last (§ 1); a design change is proposed and agreed before it is
  written; a measured defect is fixed directly.
- **Discipline:** declarations, not branches; one fact, one home; the core is
  the only way to write a file, start a process or take a lock (§ 2, § 3).
- **Tests:** written from the contract and seen to fail with the rule broken,
  before the implementation ([`../contracts/testing.md`](../contracts/testing.md)
  § 3); the basic tier after every step, the field tier where the change
  reaches it.
- **The person decides**: environment changes, cluster runs, commits and pushes,
  and design changes (`conventions.md` § 6). A changed definition is solved whole, every `-cuda`
  environment included, before it is pushed. A note is a lead, never evidence.
- **Parallel helpers**, each on its own files in its own worktree; the main
  line integrates and reviews; long checks run in the background
  (`conventions.md` § 6).

**Review schedule** (`conventions.md` § 1, step 7, defines each review):

| when | what | by |
|---|---|---|
| every step | the unit against its contract, then its callers, then its domain; the manual's chapters it reaches against the behaviour; findings fixed; landed work removed from this plan | the author |
| every milestone's end | its acceptance and its tier green, then the independent review on separate aspects, and a review of the whole system | independent reviewers; the person agrees before work that depends on the milestone starts — milestones that depend on nothing run side by side |
| the milestones marked below (the person, 2026-11-29) | the systematic review (`conventions.md` § 1, step 7): one reviewer for each of the page, the configuration framework, the workflow and flowchart design, the translation layer, the engine environments, the jobs and their scheduling, the documentation and the manual, each reading its part whole — never a diff — for design and code quality, contract against code, obsolete designs, duplicated code, hand-written code that belongs in the framework, layers, and one API | eight independent reviewers, in parallel; findings triaged before the next milestone starts |

The systematic review is held at four points, so its pace follows what
changed: **R1** after F and T's slice 1 (the foundations and the first
translation, before slice 2); **R2** after T's slice 5 (the whole
translation, before J); **R3** after J and V (before M4); **R4** before the
bowtie. Each is an item of the checklist.
| before work that builds on existing code | a review of the whole system: every domain against its contract and the framework; each finding fixed, or scheduled at the start of the step that first works on its code | independent reviewers; the person agrees |
| before a branch merges into `main` | the basic tier, the field tier where the change reaches it, and a consistency review of every merged document | the author; the person agrees |

## 4. The road

A project is written and checked, its materials real data, and each case's
geometry and mesh made in folders of their own. Next is T, the translation,
on the bowtie's path, then J, the jobs that run what T makes; G runs beside
them, and V, seeing a case's fields, follows T and G; F — one root for
femkit's folders, no test-only switch, the demos in the projects folder,
colours the person tunes — lays the ground before T's slice 2. The
checklist below orders every open item. The translation comes first (the person, 2026-11-28): how a study's
stage folders group into jobs can only be defined once those folders are
complete for each engine and proven, so the jobs layer's parked fixes are
read again against the real folders.
Each later step is detailed when it starts; until then it carries its purpose,
what it needs, its acceptance, and the open items no contract holds — among
them findings that its start settles. Every step ends as § 3 says.

```mermaid
flowchart LR
    M1["M1 · the exact-answer<br/>check"] --> T["T · the translation:<br/>every stage folder per engine,<br/>launched, proven"]
    T --> J["J · jobs:<br/>running the folders"]
    G["G · the page, its text editor"]
    T --> V["V · seeing a case's fields:<br/>figures, a quick look"]
    G --> V
    J --> M4["M4 · SLURM"]
    M2["M2 · the scheduler<br/>read for real"] --> M4
    J --> M8["M8 · customizations,<br/>when a line needs one"]
    J --> M9["M9 · Maxwell<br/>and analysis"]
    M4 -.->|"cluster scale"| M9
    M9 --> B["the bowtie"]
    B --> R7["M7's remainder:<br/>sign-in, TLS, uploads"]
    F["F · one root, no test-only<br/>switch, demos, colours"]
    F --> T
```

### The checklist (the person, 2026-11-29: "a reasonable itemized checklist to finish in the logical priority and complexity and dependency")

In order. An item starts once each item it rests on is done; items in one
group with nothing between them run side by side. Size is relative
complexity: S small, M medium, L large. "Waits" names an answer the person
has not given yet; such an item is built only after it.

**Finish what is in flight**

1. [ ] T's slice 1, `laplace_square` on Elmer end to end (below, T). Being
   built; then merged, reviewed whole and its findings fixed. L.
2. [x] The page: each copy takes the wire nearest its own slot, a copy's
   number never reused; the project's banner, its own name and
   description; a card's note (`note = "…"`), femkit never writing it;
   Results cards in lime. Merged, not committed.
3. [ ] A commit, when the person asks.

**Foundations, which every later item rests on (F, its text written with
its contract)**

4. [ ] One root, `FEMKIT_HOME` (else `~/.local/share/femkit`), every folder
   femkit writes on its own account derived from it — `config/`,
   `locks/`, `cache/`, `state/`, `run/<host>/`; the five folder variables
   withdrawn; outside it only the projects root and the `femkit` link.
   Tests, the manual's tool and every run by hand set the root alone: one
   logic. Contract text being written, then reviewed, then built after 1
   is merged (it touches every test). M.
5. [ ] No test-only switch in femkit's code: `FEMKIT_DEFINITIONS_DIR`
   withdrawn; a test needing an edited definition loads it through the
   loader femkit uses. With 4. M.
6. [ ] The person's folders moved once into the root, on their word at that
   moment. After 4. S.
7. [ ] A page newer than its server says to restart the server, instead of
   failing to draw (seen 2026-11-29). S.
8. [ ] The study's card says nothing of an engine (`models.md` § 11.2): the
   graph's study facts still carry "engines that can solve it". After 1,
   which may already remove it. S.

**The demos (F)**

9. [ ] The demos' names say their subject (the person, 2026-11-29): each
   study by what it computes, `potential_distribution`; each result by its
   concrete quantity — `midpoint_potential`; the layered capacitor's one
   part split into `layer_potentials` and `layer_energies`; `two_material`
   becomes `layered_capacitor`. After 1. S. The person's yes,
   2026-11-29.
10. [ ] The demos in the projects folder, `demos/<name>`, ordinary projects
    to open, check and run: placed and replaced by `project demos
    [NAME…]` alone, through its plan — what replacing removes moved aside,
    never deleted — bootstrap naming it as the next step; the demos are `formulation
    verify`'s benchmark projects too, one place (the person, 2026-11-29),
    `benchmarks/` withdrawn. The scratch demo server retired. After 4 and
    9. M.

**The page, beside T (G)**

11. [ ] Copies balanced: one card at each end of a wire; a card carries a
    second wire of its node only when its node has fewer cards than wires;
    among those, the shortest total length, chosen again as cards move;
    held by a test that moves cards and reads where each wire ends. S–M.
    Written (`attach`); its browser test runs once 14 is in.
12. [ ] The person's theme: `config/theme.toml`, femkit's theme's own format,
    overriding anything it sets (colours, sizes, type), checked, applied at
    the page's next load;
    `theme.toml.default` and `theme-colorblind.toml.default` written at
    each install when absent or changed, never read; the colour-blind preset held by a test
    under simulated protanopia and deuteranopia; `config.toml.default`
    beside them (the person's yes). After 4. M.
13. [ ] Group wires' default colour apart from Results' lime: a mockup, the
    person's pick. With 12. S.
14. [ ] Developer tools as an opt-in install option (the person: a "[dev]"
    option, as their earlier tool's `--with-dev-tools`): the web
    environment's opt-in records, as the earlier tool's — `playwright` and
    `pytest-playwright` by the environment's own pip, Chromium installed
    into the environment's own folder — installed by `--with-dev-tools`
    alone; the page's checks femkit's own
    web-tier browser tests. Contract text with F's. 11–13 are checked by
    it. M.

**R1, the first systematic review** (§ 3): the eight parts, read whole,
after 1, 4–8 and 10, before slice 2. M.

**The translation, the rest (T)**

15. [ ] Slice 2: NGSolve, `result compare`, the reporting module. After 1,
    4 and R1. L.
16. [ ] Slice 3: the layered capacitor in both engines. After 15 and 9. M.
17. [ ] Slice 4: a field as a formula and as data, `charged_square`. After
    16. L.
18. [ ] Slice 5: matching, decisions, the proof. After 17. M.

**R2, the second systematic review** (§ 3): after 18, before J. M.

**After T**

19. [ ] J: jobs, the parked fixes (`run-0` among them) read again against
    T's folders; § 5's two questions answered at its start. After R2. L.
20. [ ] V: the person's figures on the page, and a quick look in the page
    (a VTK server or vtk.js, measured then). After T and 21. L.
21. [ ] G's remainder: the keyboard, the templates' palette, the match
    overlay, the narrow screen, the page's chapter. M.
**R3, the third systematic review** (§ 3): after 19 and 20, before M4. M.

22. [ ] M4 SLURM; M8 customizations; M9 Maxwell and analysis; then **R4,
    the fourth systematic review**, before the bowtie; the bowtie; M7's
    remainder.

### F — One root, no test-only switch, the demos, the person's colours, developer tools

**Purpose.** Everything femkit writes on its own account stands under one
root, so no run can split it (the person, 2026-11-29: "one root would solve
the split of dir, and all dir should derive from there"); a test, the
manual's tool and every run by hand differ from the person's only by which
folders femkit reads — its home by `FEMKIT_HOME`, its definitions by its
context — never by a switch or a branch ("your tset, scratch, whatever
should not be a hack to the framework"); femkit's examples stand in the
person's projects folder as demos, ready to open and run, and are the
formulations' benchmark projects too, in one place; the person tunes the
page's colours, with a preset safe for red–green colour blindness and
copies of femkit's defaults to restore from; and the developer tools —
Playwright and its Chromium, inside the web environment — are installed
only when asked ([ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md),
[ADR 0029](../decisions/0029-the-persons-theme.md), [ADR 0030](../decisions/0030-developer-tools-opt-in.md); their
contract text, reviewed, in `config.md`, `core.md`, `api.md`, `envs.md`,
`definitions.md`, `projects.md`, `models.md`, `testing.md`, `web.md` and
`framework.md`).

**Builds.** `core/dirs.py` to the one root, its rule and the withdrawn
variables one data file `dirs` and the install script both read; the
install script's `--bin`, its link record in the home; definitions read
through the context by every reader, `schema.provide` and the registry's
choices among them; `FEMKIT_DEFINITIONS_DIR` and `catalogue.data_root()`
withdrawn; the tests rebuilt on a home and a context of their own, the
canaries on the person's root; `tools/manual.py` on a home of its own (its own `HOME`, `FEMKIT_HOME` unset, so what femkit prints reads as the person's); the
demos — `project demos`, its plan and consent, `demos/<name>`, the demo
state table, one copy record shared with the materials library's seed, a
replaced demo's runs, cases, results and edited files moved aside, never
deleted (the person: "move runs aside"), bootstrap placing none and
naming `project demos`, `formulation verify` on the demos, refusing one
missing or not current with `project demos <name>` as its next step (with
T's slice 5); the person's `theme.toml`, femkit's theme's own
format read by the one theme model and overriding whatever it sets —
colours, sizes, type (the person: "allow all of it") —
`theme.toml.default` and `theme-colorblind.toml.default` written when
absent or changed, the colour-blind preset held by its test, one read-only
operation serving the theme to the page and the command line; the web
environment's opt-in records — `playwright`, `pytest-playwright` by the
environment's own pip, `python -m playwright install chromium` into the
environment's `share/ms-playwright` with its activation hook —
`--with-dev-tools` on `env install` and `env bootstrap`, doctor's opt-in
row, the page's checks as web-tier browser tests that skip naming the
command; the switch for the person: every server stopped with the femkit
that started it, before femkit is updated, their folders moved once by
hand as the manual's section says, then the install script and `doctor`. Rebuilt
after it: the schema docs, the page bundle, the manual's examples.

**Order.** After T's slice 1 is merged — F touches every test — and before
slice 2. The demos' renames (checklist item 9) come first, so the demos are
placed under their final names.

**Acceptance.** No folder of femkit's outside the root but the projects
root and the link; a withdrawn variable still set refused by name with what
to use instead; the basic tier run on a home and a context of its own, the
person's root untouched by it (the canary); a test proving an operation
follows a declaration by changing its own copy, its choices following too;
after a fresh bootstrap, `project demos` placing both, `project list`
showing them as demos, each opened, checked and run; a demo whose example changed replaced only
through `project demos`' plan, its runs moved aside and named in the plan;
`config init` with nothing to change asking nothing; the person's
`theme.toml` read at the page's next load, a wrong name or colour a
finding with its line; the colour-blind preset passing its test; a plain
install with no Playwright, `--with-dev-tools` putting it inside
`femkit-web` and nothing in `~/.cache`; the copies rule's browser test
passing; the person's folders switched and `doctor` ready.

### T — The translation: every stage folder, per engine, run as its study's jobs and proven

**Purpose.** A study's structure — the flowchart, the parts the person
wrote and their conceptual steps, engine-neutral (`workflow.md` § 1) — is
consolidated, for the engine chosen to solve it, by that engine's declared
plan into every stage folder its cases need, as
[ADR 0027](../decisions/0027-the-translation.md) decides, all written by one
prep (the person, 2026-11-28): the geometry, one for every engine; the
engine's meshing, its plan's blocks — Elmer's Gmsh meshing and ElmerGrid
conversion, NGSolve's Netgen — each in its own environment, the block that
makes the engine's mesh writing the report of each group's regions as the
engine names them (`geometry.md` § 8); the solve, its input the form its engine's input writer returns, naming each
group by its name, rendered by femkit in prep's plan, its provenance in it,
shown in its preview and checked against femkit's own list of what it
rendered before anything is written, and every group name it uses held to
the mesh's names before the engine starts (`models.md` § 9.1); each output
translator a part reading the study needs; and observe, the person's
`observe.py`. Each folder holds everything it runs and is checked against
its contract; each runs as one of its study's three jobs — its meshing
(geometries and the engine's meshes), its solves in one engine, its observing
in one engine — through `job launch` of the launch folder prep names, the
first time never a folder alone, every run started by `job launch`, the
launch-door gate kept. Stages do not chain: each run takes what it builds
on at its launch, from the newest run of each stage it takes from, which
must be finished, or the run `--from` names, or the run another of its
inputs' run read, and records which; each job's launch is offered by its
stages' states once the job before it finished, every job ending with that
next step, and the person makes it, the launch taking the members whose
inputs finished. `bash run.sh --dry-run` inside a folder prints what it
would run, once its environment is entered, writing nothing
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md),
[ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md),
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md),
[ADR 0027](../decisions/0027-the-translation.md)). After T,
`laplace_square`, `two_material` and `charged_square` are solved in Elmer
and in NGSolve and held to their exact answers for accuracy — the charged
square's source written as a field's formula and given again as data —
their observables computed by the template's script and kept in the one
store, one study's two engines' solves compared case by case for their
consistency, and each engine's abilities matched with every limitation
shown and proven on this machine; femkit fits no convergence rate
([ADR 0027](../decisions/0027-the-translation.md) decision 17).

**What the person does** (§ 2, lines 8–10 and 12; a sketch, its words settled
in the contracts). On a fresh machine every match line is `unproven`, so the
walk starts by proving the engine there:

```console
$ femkit formulation verify electrostatics --engine elmer    # the demos the benchmark set names, every stage of each, their jobs
$ femkit job launch ~/femkit-projects/demos/layered_capacitor/runs/potential_distribution/launch/mesh-elmer-potential_distribution-001
                                                 # it ends with the next step: the solve job's launch, once its meshes ran
$ femkit job launch …/layered_capacitor/runs/potential_distribution/launch/solves-elmer-potential_distribution-001        # ends with the observe job's launch
$ femkit job launch …/layered_capacitor/runs/potential_distribution/launch/observe-elmer-potential_distribution-001       # once every benchmark's ended: `formulation record`
$ femkit formulation record electrostatics --engine elmer    # each value against its reference; each ability within its accuracy, proven here
$ femkit study match check --engine elmer        # each element exact, approximated or unsupported, proven or not, and each line's `right:`
$ femkit study prep check --engine elmer         # every stage and its three jobs at once; each solve's input in the preview
$ femkit job launch …/runs/check/launch/mesh-elmer-check-001
$ femkit job launch …/runs/check/launch/solves-elmer-check-001          # offered once the meshes have run; takes those whose mesh finished
$ femkit job launch …/runs/check/launch/observe-elmer-check-001         # offered once the solves have run; ends with `result show`
$ femkit result show --study check --engine elmer
$ femkit case show 3f2a --study check            # which run each stage read, and what it was prepared with
$ femkit study prep check --engine ngsolve       # the same study, every stage in NGSolve; its jobs launched in turn
$ femkit result compare --study check --engine elmer --engine ngsolve   # the two engines' consistency, case by case
```

**Needs** M1's exact-answer check (beside the road); and every environment
rebuilt as a named one and validated, by the person
([ADR 0026](../decisions/0026-environments-under-condas-management.md)), so
the proof runs in them.

**The design** is ADR 0027 and the contracts it writes: `design.md`'s two
layers; `workflow.md` §§ 1–7 — the line between the structure and its
translation, the building blocks and each engine's plan composing them, the
mesh, convert, solve, translate and observe kinds, each kind's slots and
their sources, each input role's shape, `placed` and `through`, the solve's
`before`, the filler types with their slots' fields, how each environment
resolves and the flag that an engine fills one, `per`, `job` and
`batch`, the three jobs, one prep writing every stage, the stage states with
`waiting` before a job's launch and `held_back` for every held-back stage,
recorded by prep, the stage programs in `programs.toml`, every job's
maker's next steps, the first standard form, `case show`; `models.md` §§ 2
(benchmark projects), 3 (a value varying in space, a definition's `dims`),
4.3 (easy exact benchmarks, accuracy, the charged square), 5.1–5.2
(`[observe]`, `case.run`, `takes.forms`), 6 (abilities, the match, proof,
`formulation record`'s outcome), 7 (decisions, femkit's record of them, a
stale one a warning), 9 (what the input writer is handed, converted with
its origins, its form, femkit's renderer and check, the names check, the
effective parameters, each engine's input as measured, a solve that did not
converge, a solve's `stage.json`), 10.1, 11.1 (`--engine`, `result show`,
`result compare`, the flowchart naming no engine) and 13; `geometry.md`
§§ 3, 5–8 (the recipe naming no mesher, each engine's plan for the mesh,
the converters, the report); `definitions.md` § 4.8 (an engine's plan);
`web.md` §§ 2, 7.6 (what the flowchart never shows); `core.md` §§ 4, 11, 11.1;
`api.md` §§ 3–4; `jobs.md` §§ 1.1, 1.2, 2, 4, 5, 5.1, 5.5 — a program's
entry, a job whole the first time, a launch taking the members whose inputs
finished, a launched launch folder launched again, every job ending with
its maker's next steps, the run each share was read in, `--from`, a share
`placed` and `through`, `before`, a check's warnings, the dry run, the check
after a failure, `unready`; `projects.md` §§ 1–4, 7 (benchmark projects and
verify's record, `data/`, `computed/<study>/decisions.json` and
`held_back.json`, the person's translators, a part kind's `reads`, the third
template); `definitions.md` §§ 1, 2.2, 4.7, 4.8; `envs.md` § 4.4; `testing.md`
§ 3; and ADRs 0016–0018, 0020, 0022, 0025 and 0027. **Before any code**, a
review reads each of these contracts' rules against the code and lists, for
each, its module and function and whether it is built, differs or is
missing; the person agrees to that list, and the build goes by it, layer by
layer from the bottom, each module's tests first.

**Built in five slices, in order**, each a chain that runs end to end before
the next starts, each with its own acceptance and the manual's chapters it
reaches; the match is the last, so slices 1–4 write their solves with no
match in their identity, as no released femkit does — slice 5 makes them
anew with it.

**Slice 1 — `laplace_square` in Elmer, end to end**: one `study prep check
--engine elmer` writing every stage, the three jobs launched in turn,
`result show`.

- *The two layers and the plans* (`design.md`; `workflow.md` §§ 1–3;
  `definitions.md` § 4.8; `web.md` §§ 2, 7.6): `study prep` and `study
  flow` requiring `--engine`, refused `engine-unchosen` with each engine
  that can solve the study as a next step;
  `stages.toml`'s conceptual steps and the blocks realising the geometry and
  the observables for every engine; the `plan` of an engine's definition,
  read by one function, `definitions/meshers.py`'s `plan`, checked when it
  loads — Elmer's: `gmsh` then `elmergrid`, and `given` then `elmergrid`
  for a component's own mesh, each recipe key `exact`; the engines that can
  solve a study read from the plans; the flowchart — `project graph` and
  `project check` — showing no engine on a study, no mesher on a recipe and
  no match line, the engines that can solve a study shown by `study list`
  and the prep's fill alone.
- *The stages, the programs and the jobs* (`workflow.md` §§ 2.1, 3, 5–7;
  `jobs.md` §§ 1.1, 1.2, 5.5; `projects.md` § 4): each slot stated or
  sourced (`filler`, `plan`, `form`, `brings`), each input role its
  source, its shape (`one`, `many`), `placed` and `through`; the solve's
  `before`; the filler types and their rules (`plan`, `request`, `chain`),
  `key` and `lookup` withdrawn with the recipe's `mesher` and the
  hand-overs, each type's map of a slot to its declaration's field and how
  its environment resolves — a mesher's and a converter's `provided_by` and
  the requested engine through the catalogue, the person's translator's
  `postprocess` stated once on its filler type — and its flag that an
  engine fills it; every kind's `check` a program, the translate and observe
  kinds' the generic check of declared outputs, `stages/check_outputs.py`,
  reading the runner's `returned`; `per` with `reader` read from the
  layout's `reads`; `job` and `batch` on each kind; `stages.toml`'s
  `[jobs]`, each naming its study table by the field the study's schema
  declares, checked when the declarations load, no counts, no follow-on;
  every program a stage runs an entry of `programs.toml` stating `path` —
  the path rule admitting `core/process.py`, every path of one declared
  type, the monitor marked `every_run` — `jobs/files.toml`'s `programs =
  "engines/stages"`, its `source` and its `module = true` withdrawn; the
  word `engine` withdrawn from a kind's `environment`; one prep writing
  every stage, a stage taking from another job's reading `waiting` until
  that stage's newest run finished, then offering its job's launch; every
  job ending with its maker's next steps — the next job's launch, then
  `result show` — each maker registered by the one declared shape,
  `jobs.makers.Maker` in a module's `MAKERS`; a launch folder's state
  reading its members' readiness, `unready` while none has its inputs, a
  launch taking the members whose inputs finished and naming those it
  leaves out, its launch offered again once their inputs finish; a launched
  launch folder launched again to continue, `launched-once` withdrawn;
  launch folder names (`workflow.md` § 7); a job whole the first time;
  prep's words built from the stages' states; `study flow --engine`.
  `stages.toml`'s comment that the observe kind's job comes "with J" is
  corrected with the build: it is T's.
- *The run script and the runs* (`jobs.md` §§ 2, 4, 5): the one dry-run
  grammar, `bash run.sh --dry-run` typed inside the folder, printed after
  the environment is entered and verified — blocks 1 and 7 applying, a
  solve's provenance and parameters blocks printed from its input; `before`
  in block 12; every check run after the command, told its exit status, its
  warnings beside a passed verdict; `job launch` recording in each run it
  fills the run each share was read in, whether `--from` named it or which
  run led to it, `shared.json`, the share naming its run withdrawn; a share
  `placed`, a relative link `job launch` makes; a share read `through`
  another run's record; `job launch --from RUN` for a folder launched alone,
  and its refusals.
- *Elmer's mesh* (`geometry.md` §§ 3, 5, 6, 8; `workflow.md` §§ 2.1–2.3,
  4): the recipe's `mesher` withdrawn, a file writing it told so at that
  key (`WITHDRAWN`, its shape kept at 2, its `CHANGES` text for shape 2
  rewritten); the geometry writing `geometry.brep` always; the mesh kind
  per engine, filled by the mesher Elmer's plan names, its stage keyed by
  the engine and its plan; the convert kind, the hand-over kind withdrawn,
  filled by the converter `elmergrid` — `femkit/data/handovers/` becoming
  `femkit/data/converters/`, its `gives` and `partitions`, its program
  `elmer/convert.py` — riding the meshing job's next batch; its report step
  reading each group's number from `mesh.names`, recorded by its check,
  which holds it to the engine's mesh and to the Gmsh mesh's `regions.json`,
  shared, within the recipe's tolerance, the recipe its document; Elmer's
  mesh cut in place for the solve's ranks, `ElmerGrid 2 2 <folder> -metis
  N`, the count in the conversion's identity; `mesh/elmer` and
  `mesh/report`, `handover/report` withdrawn.
- *The solve* (`models.md` §§ 9–10; `core.md` § 11): what each input writer
  is handed, built by the framework — every value converted into the
  engine's declared base units by `Units.in_base`, each a parameter with its
  origin, the engine's declared defaults among them, the coordinates' one
  scaling from the frame's unit — and its schema, `engines/form.py`; Elmer's
  input writer for `electrostatics`, returning the form — each entry the
  parameter it spells, its blocks, its command, the files it writes, each
  parameter's default beside what the case asks, "nothing" an answer —
  converting nothing and naming no origin, naming each group by its name,
  `Use Mesh Names`, its mesh `Mesh DB "." "mesh"`, `Results Directory
  "results"`, no `Output File`, no restart, `Echo Keywords at End`;
  femkit's one renderer of a form, with its provenance block — each origin
  as femkit handed it — and parameters block and their markers; the check
  verifying every spelled value and origin and the entries every input
  states and none states, a miss femkit's defect, exit 1; the names check,
  `stages/check_names.py`, reading the `names` document and the shared
  report; the solve kind filled by its engine, its identity holding
  everything the writer is handed that can change (case,
  `[solve.<engine>]`, the engine's units, the stages it takes its mesh from,
  writer digest — the writer's modules and the renderer); a solve's `stage.json` at its fourth
  shape, `made_from` holding the case, engine, environment, fingerprint and
  writer digest once, `prepared` the rest and never the resources; the
  request's `prepared_for` and inputs' hashes written from it, checked at
  `job prepare` and by the run script; the artifact types Elmer's solve may
  write, declared in its definition, the form saying which this solve
  writes; Elmer's one reader of a solve's log and status, named in its
  definition, its check — its log's `ALL DONE` and `ERROR::` lines and its
  exit, never the exit alone; whether its solver converged, `not-converged`
  a warning of a passed run; run after a failure too — writing into
  `check.log` the effective parameters from Elmer's echo of what it
  resolved; the monitor reading a run's progress in Elmer's own words,
  warning when the wall is near by the steps it has taken (`jobs.md`
  § 4.3). Carried: the engine boundary — the documents crossing it defined
  once in `femkit/engines/`, the engines' version reader and the install's
  one, the check fingerprint narrowed first (§ 7).
- *Output translators and the observe stage* (`workflow.md` §§ 2.2, 2.4;
  `models.md` §§ 5.2, 8.4, 10.1): the first standard form, `form/nodes`, in
  `artifacts.toml`; Elmer's standard translator to it, from the VTU its
  solve writes, run by `person/translate.py`, its script's
  `translate(source)` held to the form by the one check and kept by the one
  store — its environment settled by measurement, `postprocess` with meshio
  5.3.5 or `elmer`; the `translate` kind filled by translators chosen by
  their chain, in the observe job; the observe stage, one per observables
  part reading the study, per case, per engine, its program
  `person/observe.py` running the part's `observe.py` in `postprocess`
  through the one runner, its time limit in its `programs.toml` entry, its
  check the generic one; its identity holding its solve's ID and never a
  run; its shares read at launch in the solve's newest run, which must be
  finished, or the run `--from` names, and, `through` that run, the
  engine's mesh report and the geometry's `groups.json` it read — each
  function handed `case`: the solve run's folder, its definitions, its
  groups with their regions from the report and their places as
  `groups.json` records them, written there by the geometry's check through
  the one place rule's module, `stages/places.py`, its study and engine,
  its standard forms; `observables.nc`, kept by the one store; a study an
  observables part reads stating no `[observe]` an error of `project check`
  at the study. `laplace_square`'s observables part reads `form/nodes`, so
  one script serves both engines.
- *The results and `case show`* (`models.md` §§ 10.1, 11.1; `workflow.md`
  § 7): the `results` domain with its contract; `result show --study S
  --engine E [CASE] [--target]`, each observable a number, a complex number
  or an array as a table, with its fidelity and whether its solve
  converged; `case show`, one case's stages, the run each of their runs
  read and what each was prepared with, in words; `case list` and `study
  flow` showing, beside each stage, the run its newest run read, and a
  solve's `converged`.

*Acceptance.* For `laplace_square` in Elmer: every stage folder of the
study's cases written by one `study prep check --engine elmer` — geometry,
Gmsh's mesh, ElmerGrid's conversion, solve, translate, observe — each holding everything it
runs, the observe stage's report and `groups.json` among its shares, its
observe stages drawn `waiting` from that first prep; the three jobs
launched in turn, each offered by its stages' states once the one before
finished and nothing run by itself; `study prep check` without `--engine`
refused, `engine-unchosen`, its next steps one per engine that can solve
it; `project
graph` drawing no engine, mesher or match line on any node; a recipe
writing `mesher` refused at that key in the withdrawn key's words; each
job's launch, its `job status` and
its `done` ending with its maker's next step — the solve job's launch, the
observe job's, then `result show`; a solve batch launched with one
conversion failed taking every other solve, the left-out one named with
the conversion it waits on and its launch offered again once that
conversion finished; a launch folder none of whose members' inputs finished reading
`unready`, and one launched launched again continuing it, its finished
members used; a job's member launched alone the first time refused, and
once it ran launched alone again; the conversion's report giving every
handed group's number as `mesh.names` holds it — Gmsh's physical tag — held
by its check to the shared `regions.json`; each solve's input naming its
groups, written before any meshing stage ran, shown in prep's preview, its
provenance and parameters blocks in it, each origin written by femkit, a
sweep's other cases shown as what differs; every value the input writer is
handed already in Elmer's units with its origin, an input writer that
returned a value or an origin of its own impossible by its form; every
spelled value and origin found by the check — a renderer made by the test
to drop a line, or a writer to leave a parameter unspelled or set an
`Output File`, a defect naming it, exit 1; an input naming a group its mesh
lacks stopped by the names check before ElmerSolver starts, *stopped before
the command*, naming the group — where Elmer itself would have exited 0
with a wrong answer; the solve reading its mesh through the link `mesh`,
writing nothing into the conversion's folder; the effective parameters in
each solve's `check.log`, read from Elmer's echo; Elmer's solve on two
ranks from its mesh cut in place giving the one-rank potential at the
probed points; a failed solve's check saying from its log why; a solve
whose solver did not converge read `finished` with `not-converged`, and
one past Elmer's iteration limit `failed` with its reason; the Laplace case
through the chain with M1's thresholds, each result exact to rounding;
the Laplace geometry made from its script in a calculation folder, a run
refused before it starts for a missing parameter or a file whose hash
differs, and after it for a promised group missing or empty; a sweep of a
parameter the script reads making one geometry and one mesh per value, of
one it does not read one in all; a mesh the script made passed through and
checked; `result show` giving a number, a complex number and an array as a
table, each with its fidelity; a solve launched
again, and then its observe stage, the observe run's `shared.json` naming
the solve's newest run and the report and groups that run read, through
the conversion's and Gmsh's runs, and `case
show` saying so in words; an observe stage launched with `--from` an older
solve run reading it and that run's report, its `shared.json` saying
`--from` named it; an observe stage launched alone again by hand giving
what its first run gave; an observable added running its observe stage
again and never the solve; a file edited in `final/` making the folder
`stale` and refused by the job; a study an observables part reads stating
no `[observe]` an error of `project check` at the study and prep refused
`has-findings` naming it; `bash run.sh --dry-run`, typed inside a folder,
printing what it would run after its environment is entered, writing
nothing, a solve's provenance among it; `study flow --engine elmer` showing
every stage of the Laplace study with its state, its folder and the run
each read; the manual's chapter on solving and observing begun with this
walk.

**Slice 2 — the same in NGSolve, and `result compare`**: `study prep check
--engine ngsolve`, its jobs launched in turn, and the two engines' solves of
the study compared case by case.

- *NGSolve's plan, measured first*: before any code, whether Netgen meshes
  femkit's geometry file as written — the geometry's `geometry.brep`, each
  group carried onto Netgen's shapes from `groups.json` by its pieces'
  centre and measure (`geometry.md` § 8) — and each recipe key's mapping
  onto Netgen's settings, `maxh`, local sizes, `grading`, curving, and how
  `quality` is held; then NGSolve's plan written in its definition, as the
  measurements show its best practice: a meshing block, the `netgen` mesher
  writing `mesh.vol`, its region map and its report, under the one mesh
  check, or Netgen inside the solve's own process — weighed against the
  person's look at the meshes before a solve (ADR 0022 decision 8), the
  mesh made again by every solve of one mesh content, the mesh's check and
  what the names check reads when no block before the solve makes the mesh,
  each said to the person with the measurement before it is written; and,
  for a component's own mesh, `given` then the converter `readgmsh` (the
  data's `layer`, renamed, femkit's layer withdrawn) — its program,
  `ngsolve/convert.py`, reading the pass-through's MSH 2.2 by Netgen's
  `ReadGmsh` to write the report of each group's region names, elements and
  measure, giving the solve the mesh it read, through its run; its check
  holding the report to `regions.json`. Until the match is built (slice 5),
  how a recipe key the plan approximates is shown before anything runs is
  settled here, never dropped.
- *The solve*: NGSolve's input writer for `electrostatics` — a script
  reading the engine's mesh its plan gives — Netgen's, with the geometry's
  shapes read again to curve it to the recipe's order, or a component's own
  `mesh.msh`, the share placed through the conversion's run, by `ReadGmsh`
  — naming its direct solver, printing each value it set, read
  back from its objects, before it solves; NGSolve's reader of a solve's
  log and status; the artifact types its solve may write, among them the
  file its script exports for its standard translator, chosen by
  measurement.
- *The translator*: NGSolve's standard translator to `form/nodes`, its
  environment settled by measurement; `laplace_square`'s one `observe.py`
  serving both engines' solves.
- *The comparison*: `result compare --study S --engine A --engine B
  [--target]`, pairing one study's two engines' solves case by case, by the
  case's ID — both values, their difference and its relative size, each
  side's fidelity, whether it converged, truncation and mesh, a case one
  engine has not solved named; the one `--engine` field's rule for each
  command — required, or two, `same-engine` refused.

*Acceptance.* For `laplace_square` in NGSolve, slice 1's acceptance where it
names no Elmer-only fact; Netgen meshing femkit's geometry, measured and
written into `geometry.md` § 8 before NGSolve's plan; the study's stages in
NGSolve exactly as its plan composes them, `study flow --engine ngsolve`
drawing them and no block the plan does not compose; NGSolve's report
giving every handed group's region name, its measure held to the region
map; for a component's own mesh, the solve reading the very MSH 2.2 its
conversion read, by `ReadGmsh`, and no `.vol` of it written; the charged
square's accuracy in NGSolve measured again on its own mesh of 0.1 m
(`models.md` § 4.3); an input
naming a group its mesh lacks stopped by the names check — where NGSolve
itself would have left the boundary free; the effective parameters in
`check.log` as the script printed them before it solved; one observables
script, reading `form/nodes`, serving both engines' solves of one study,
its values kept in the one store with their metadata; `result compare`
pairing the two engines' solves of each case — their consistency — with
`--target` as prep takes it, and naming a case one engine has not solved.

**Slice 3 — `two_material`**: the layered capacitor, in both engines, with
what an interface, a body's material and a reading part's own translators
need.

- *Materials and groups in the input*: each body's properties taken at the
  case under the property list's names for each engine (`materials.md`
  § 8); a condition on an interface; each group's place read back.
- *A built geometry read back* (`geometry.md` § 7): `project check` reading
  a built geometry's `groups.json` — each group's place as the geometry's
  check recorded it, and the coverage — a material on an outer face refused.
- *The person's translators and the held-back stages* (`workflow.md`
  §§ 2.4, 6): the `translator` part kind the translate kind brings, run in
  `postprocess` with the project's packages; two chains reaching one form
  refused, femkit's when they load and the person's with femkit's by
  `project check`; a chained translator riding a batch after the one it
  takes from; an observables part's `takes.forms` found reachable at prep
  from each solve's form, `form-unreached` a warning holding back that
  part's observe stages in that engine, and an observables part with an
  error holding back its own, `part-errors`; every held-back stage
  `held_back`, its finding recorded by prep in `held_back.json`, which
  `study flow` and `case list` read, running no writer; prep's task
  `hold`; the stage's next steps its own row's.

*Acceptance.* For `two_material` in Elmer and in NGSolve: slice 1's chain;
the right interface jump and the field's energy in each layer within the
benchmark's tolerance, 1e-9, of their exact values; each group's kind
observed from the built geometry and a material on an outer face refused by
`project check`; a person's translator chain reaching a form one of
femkit's reaches refused by `project check`; a chained translator riding a
batch after the one it takes from; a standard form no chain reaches holding
back that part's observe stages at prep, `form-unreached`, a warning, prep
exiting 0; an observables part with an error holding back its own observe
stages, `part-errors`; every held-back stage `held_back`, never `to_prep`,
`study flow` showing it from the record with no input writer run.

**Slice 4 — the field-formula and field-data benchmarks**: the third
template, `charged_square`, in both engines.

- *A value varying in space* (`core.md` § 11.1; `models.md` §§ 3, 4.3,
  6.1): the formula grammar beside the unit grammar, its functions in
  `units.toml`, each definition entering a case's formula with its value and
  its dimension; `Units.converted`, the one radian conversion, the tree
  handed with its operators; each engine's syntax table in its definition,
  and the one speller in `engines/form.py` — Elmer's `Variable Coordinate
  1, Coordinate 2` and `Real MATC "…tx(0)…"`, NGSolve's `x`, `y` — each
  function spelled held to the formula's values at given points; a
  formulation parameter's `varying`, `charge_density`'s `["formula",
  "data"]`; the checks at the field's key; data — a definition's DataArray,
  its `dims` declared, and the person's netCDF file in `data/`, read by the
  one door for netCDF by its CF model for its check, their units read and
  their factors handed as converted values; the data's reference copied
  into the solve's folder; NGSolve's `VoxelCoefficient` on a regular grid,
  how the array reaches its script measured; Elmer's `DataToFieldSolver`
  measured, its point file rendered by the writer from the data the core
  read; `groups.json`'s extent and the coverage check; data `approximated`,
  its interpolation among the input's parameters.
- *The template*: `charged_square`, three studies — `formula`, `array`,
  `file` — each a benchmark of `electrostatics` naming its `study`, on the
  mesh of 0.1 m, within 3e-2 of its exact potential, the basis measured
  (`models.md` § 4.3) and written into `science/electrostatics.md` § 9's
  section of it.

*Acceptance.* For `charged_square` in Elmer and in NGSolve: the `formula`
study within 3e-2 of its exact potential at both points, as measured; the
`array` and `file` studies within the same, their lines `approximated` and
their interpolation among their input's parameters — Elmer's held to it once
its reader of data is measured, a wider tolerance only on that measurement;
a field's formula of a sine of a length, of an unknown name or of another
dimension than its field's refused at its key by `project check`; an array
whose coordinates carry no length unit refused at its key; an array not
covering its groups refused once the geometry is built, a note before; an
array off a regular grid an `unsupported` line in NGSolve.

**Slice 5 — matching, decisions and the proof** (`models.md` §§ 6–7,
11.1): for `electrostatics` in `elmer` and `ngsolve` — abilities and
extension points, the proof record's schema, `case match` and `study match`,
each with the one `--engine` field, `study match` showing each line's
`right:`; decisions under the engine's name — engine-only options are M8's
— stating no digest, femkit keeping each one's ability digest and engine
version in `computed/<study>/decisions.json` at its first prep, a stale one
a warning, `decision-stale`, its solves held back; an open line holding
back only the solves it concerns, `held_back`, recorded, one warning per
open line, `match-open`, at the study's file where the decision goes,
naming the line and the solves it holds back, its `right:` the decision
table for an `approximated` line, prep exiting 0; the match's ability and
proof digests in a solve's identity — a benchmark's solves holding none;
`formulation verify --engine`, prepping the study of each demo its
benchmark set names (`demos/<name>`, ADR 0028 decision 5), a demo missing
or not current refused with `project demos <name>` as its next step, in
that engine, every stage at
once, on this machine — a `-cuda` twin proven by a benchmark study asking
GPUs; `formulation record --engine`, offered once every benchmark's observe
stages finished, holding each benchmark's observables to their exact
references within the benchmark's accuracy tolerance and writing each
ability proven, its outcome each value against its reference, its
refusals (`not-verified`, `benchmarks-unfinished`, `benchmark-changed`) and
its exit 1 where one failed; § 11.1's match columns of `case list`, in an
engine; on the workflow view of `study flow --engine`, each solve's worst
match line and, in the page once G is in, what resolves an open one —
never on the flowchart (`workflow.md` § 1).

*Acceptance.* Every line `unproven` on a fresh machine; the `electrostatics`
benchmark set — `two_material` and the charged square's three studies —
passing in both engines, each held for accuracy against its exact answer,
never a convergence rate, and each ability recorded as proven by
`formulation record`, its outcome each value beside its reference and
tolerance; a benchmark made by the test to miss its tolerance leaving its
abilities unproven, the others recorded, exit 1; a benchmark whose demo
the person changed refused by `formulation record`, `benchmark-changed`;
the benchmarks the demos under the projects root, `demos/<name>` (the
person, 2026-11-29: one place), opened and checked as any project, a
demo out of date or changed brought back only by `project demos <name>`'s
plan, what it removes moved aside; a proof
recorded making the solves whose match read it anew, and a benchmark's
solves not; an open match line holding back only the solves it concerns,
the rest written, prep exiting 0, one `match-open` warning per open line at
the study's file, naming the line and the solves it holds back and `study
match` and `formulation verify` as its next steps and, for an
`approximated` line, the decision table as its `right:`, which `study match`
shows beside the line; a decision stating no digest, femkit's record
keeping its ability's digest and engine version from its first prep,
changing no case ID and going stale, a warning holding its solves back,
when either changes; a match line for each translation status T can reach
— `exact`, `approximated`, `unsupported`; `engine-only` comes with M8's
engine-only options — and for `proven` and `unproven`, with a proof record
written by the test; the engine tier's calculation per engine, on the input
femkit rendered from its input writer's form; each contract T reaches read
against its code by the review with nothing left differing.

**Open**, carried from the workflow's building:

- **Settled at T's start**: how a decision reaches the study's
  `[solve.<engine>]` (`web.md` § 2), never by femkit writing the person's
  file (`projects.md` § 7); and whether raising `stage.json` to its fourth
  shape keeps the IDs of the geometry and mesh stages written at its third
  (`workflow.md` § 4), since an ID is the SHA-256 of a `made_from` that
  holds its shape's number today.
- **Measured on 2026-11-28**, written into the contracts with their numbers
  ([ADR 0027](../decisions/0027-the-translation.md), Context): ElmerGrid's
  formats, files, `mesh.names` and its partitioning in place; ElmerSolver's
  mesh by a fixed name through a link, its outputs' folder, its mapping by
  name, its exit codes and its echo; NGSolve's reading of MSH 2.2, its
  `.vol` crash, its `Inverse()`; a misspelt name dropped by both; MATC's and
  NGSolve's formula forms; `VoxelCoefficient`'s layout; both engines'
  accuracy on the charged square.
- **Not measured, measured by T before code relies on it**: what ElmerGrid
  does with an element two groups share, with two overlapping face groups on
  the square, and its numbering in 3-D; how NGSolve's input names a group
  that shares a piece with another, and what `ReadGmsh` does with such an
  element; each formula function's spelling beyond `sin`, `cos` and `pi`;
  how each engine's input states the coordinates' one scaling — Elmer's
  `Coordinate Scaling`, an NGSolve script scaling the mesh it loads — each
  held to a mesh in the frame's unit; Elmer's `DataToFieldSolver` run, its
  interpolation, and Elmer's own tables over one coordinate; how the array
  reaches NGSolve's script; the file NGSolve's script exports for its
  standard translator, and each standard translator's environment.
- **An environment change, the person's, not decided**: enabling Elmer/Ice's
  `GridDataReader`, in the source femkit builds Elmer from but not in its
  recipe, so Elmer reads a netCDF grid itself.
- **Questions for the person**, asked at T's start: whether a study's
  `[solve.<engine>]` — decisions, engine-only options, customizations,
  truncations, each one engine's — stays in the study's file, as ADR 0025
  decision 1 put it, or moves with the two layers to the translation's
  side; whether a component's own mesh is chosen by its contract alone —
  every engine's plan starting from it, the recipe giving its check's
  tolerance and quality — as `geometry.md` § 3 now writes it, where a
  recipe's `mesher = "given"` chose it before; where a definition that is an array may
  be cited beyond a field that accepts data — a geometry's inputs, an axis
  (`models.md` § 3); the standard library's modules in `observe.py` — `os`,
  `pathlib`, `json` — which `models.md` § 5.2 does not allow, a script
  reading an engine's files by their names alone; and the formula's
  dimension rule (`core.md` § 11.1), which refuses a function of a length —
  the person's own example, `sin(pi*x)*sin(pi*y)`, is written
  `rho0 * sin(pi*x/side) * sin(pi*y/side)`, its amplitude and its length
  each a definition — confirmed with the person before it is built.
- **Netgen for NGSolve** at every geometry order (slice 2): its meshing
  in the `ngsolve` environment, the geometry's BREP beside `.xao`, each
  group carried onto Netgen's shapes from `groups.json` by its pieces'
  centre and measure, measured to match one for one; its report written by
  the block that makes its mesh (`geometry.md` § 8). Each engine meshes its
  own way, so whether Elmer could take Netgen's mesh is no longer asked.
- **The geometry and mesh folders, left**: the pass-through's region map
  measured by the same code as Gmsh's meshing, not a copy of it; the order of
  the mesh a script declares checked; a mesher's honoured keys checked
  against the recipe's (`schema check`); the stage programs' documents'
  schemas — each document kind its own schema number now
  (`engines/stages/documents.py`, `CHANGES`), `inputs` raised to 2 with
  `definitions`, the others raised as their shapes changed since the stage
  programs were first built (`models.md` § 2); the `gmsh` environment
  validated again, its check programs changed, and its check's fingerprint
  covering the template files it reads (§ 7's debt on a command check's
  files); each stage program's argument order held to the roles its stage
  kind, mesher or converter declares, which it unpacks by position today,
  and its `stop()` written once beside it; `mesh/view`, each mesh's copy
  ParaView opens (ADR 0016 decision 15), its format chosen by measurement,
  written by Gmsh's mesher and declared in `artifacts.toml`.
- **The workflow's documents, left**: the reference pages rendering the rows
  of `stages.toml`, `artifacts.toml`, `programs.toml` and the meshers' and
  converters' files and each engine's plan, so `workflow.md` §§ 2.1–2.3's
  and `geometry.md` § 8's tables give way to them;
  `stage.json`'s model (`MadeFrom`, its `prepared` with T) on a reference
  page; the reference pages rendering each state table, so the contracts'
  and chapter 7's copies of the block words give way to them; the contracts'
  dated quotes of the person moved to the ADRs that record them (docs/README
  D4); the "newest finished run" of ADRs 0022 and 0025's status lines brought
  to the one wording, the newest run, which must be finished.
- **The manual**, brought along by each slice: per-command manual chapters,
  once `api.md` § 4 says so; a geometry chapter, with worked examples of a
  geometry script, a meshing script's pass-through among them, each run by
  the basic or engine tier so none goes stale (`geometry.md` § 2); a chapter
  on solving and observing — proving an engine on a fresh machine
  (`formulation verify`, the benchmark jobs launched, `formulation record`
  and its outcome), `study match` and a decision written as its `right:`
  shows, one `study prep` writing every stage and its preview of each input
  — its provenance and parameters blocks, a sweep's differences — the three
  jobs launched in turn, each offered once the one before finished,
  `waiting` and what it waits on, `bash run.sh --dry-run`, the effective
  parameters in a solve's `check.log`, a group name the mesh lacks stopped
  before the engine, a solve that did not converge, a field's formula and
  data, `[observe]`, `result show` and `result compare`, the benchmarks as
  accuracy on easy exact problems, each job's next step, a launch taking
  the members whose inputs finished, a launch folder launched again, `job
  launch --from` and `case show`; chapter 2's templates, `charged_square`
  among them; chapter 5's `--engine` and chapter 7's stages brought to one
  prep; chapter 3's mesh recipe written without `mesher`, as what mesh is
  wanted, each engine meshing it its own way, and its hand-over sentence —
  "in the solve's job, just before the solve" — replaced by the engine's
  plan; chapter 7's stages made only once an engine is chosen, the
  geometry shared and each engine's meshes its own, its job
  `mesh-elmer-<s>-NNN`; chapter 4's flowchart showing no engine on a study
  and no mesher on a recipe; `schema docs` and `web build` run again.
- **The templates**, brought along by slice 1: each recipe's `mesher` line
  and its comment removed, the studies' comment on `mesh` ("the recipe
  states the mesher that makes its mesh…") and the components' comment on
  `[outputs] mesh` ("a mesh recipe names the `given` mesher…") rewritten to
  the engine-neutral description and the contract as the one home of a
  component's own mesh, each still passing `project check`.
- After T, not in it: importing a CAD file (`geometry.md` § 9); seeing a
  case's fields (§ 4, V).

**Acceptance.** Each slice's acceptance, in order, its tier green; and the
review of T's contracts against their code with nothing left differing.

### J — Jobs: running the folders

**Purpose.** The stage folders T makes run as jobs on the workstation, by
the person's earlier tool's run design, copied
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)): the
jobs layer under a study's three jobs, which T declares and one prep
writes — its meshing, its solves, its observing, each launched by the
person once its stages' states offer it, stages never chaining
([ADR 0027](../decisions/0027-the-translation.md) decisions 2, 5, 6) —
`job prepare|launch|status|list|cancel`, batches and sequences, the run
script and the monitor. Each fix the jobs layer's review wrote into
`jobs.md` is read again against the folders T made, and kept, changed or
dropped. After J, a study's geometries, meshes, solves and observables are
made through its jobs on the workstation, each job prepared, launched,
watched and cancelled there.

**What the person does** (§ 2, lines 7, 10–12; a sketch, its words settled in
the contracts):

```console
$ femkit study prep check --engine elmer   # the cases, every stage, and the jobs that run them
$ femkit job launch ~/femkit-projects/square/runs/check/launch/mesh-check-001
$ femkit job list                  # every job launched here, its runs' states; job cancel <id> stops one
$ femkit study flow check --engine elmer   # each case's stages, their states and folders; the next job's launch
```

**Needs** T.

**The design** is `jobs.md` (the execution), with `workflow.md` § 5's
resources and § 7's jobs step, `core.md` §§ 5, 8, `api.md` §§ 2–4,
`config.md` § 2 and `envs.md` § 7, and ADRs 0016, 0022 and 0026. **Before
any code**, a review reads each of these contracts' rules — each parked fix
among them — against the code and the folders T made, and lists, for each,
its module and function and whether it is built, differs or is missing, and
each parked fix kept, changed or dropped; the person agrees to that list,
and the build goes by it, each module's tests first.

**Open**:

- **The jobs layer's parked fixes**, each read again against the folders T
  made, and kept, changed or dropped (the person, 2026-11-25: the project
  directory and the workflow come first, engine-specific scripts and
  execution after; 2026-11-28: the translation first): the review's fixes
  written into `jobs.md` §§ 1–5.5 — a folder's own states and its newest
  run's read from `run.toml`, launch asking what the state allows, a
  sequence's records before its job goes and `--in-job` read, a member
  another job has or one finished left out, the check's records read through
  the stage programs' documents, the shares' own names, the run script's
  `PIPE` handled, runs numbered `run-0` — are not built (T builds the run a
  share was read in, `shared.json`, `--from`, a share `placed` and one read
  `through` another run; a request's `before` and a check's warnings; a
  launch taking the members whose inputs finished, the launch folder's state
  reading their readiness, `unready`; a launched launch folder launched
  again to continue, `launched-once` withdrawn; and every job ending with
  its maker's next steps); two unfinished
  attempts lie in the worktrees `fix-a` and `fix-b`, unmerged. Also: `job
  list` offering `job cancel` only for a job left in the background, never
  one the command line waits on (§ 5.4); a sequence's walk reading `use` and
  `leave` from the state tables, by name, never a state's name as text
  (`launch.py`, `jobs/operations.py`); every outcome's next steps a field
  filled from its subject's machine, `report()` deciding none — `job
  prepare`'s launch by the folder's full path, and none for another
  machine's target, which a maker's own steps say (`PrepareOutcome`,
  `LaunchOutcome`, `CancelOutcome`); a `held` folder offering `job
  cancel` only while its job was left in the background; `held` observed
  first, as § 5.5's row 1 says, before `unprepared` and `stale`
  (`calculation.toml` checks it third). Departures from the earlier tool,
  neither measured nor the person's decision, settled with these fixes: the
  machine record written as TOML, where the earlier tool keeps it JSON; one
  consent question for every difference a probe finds, where it asks for
  each, default No, "so a weaker probe cannot erase a declared fact"; the
  launch mode taken from the record's scheduler, where it is never derived
  from it — a flag, else `launch.mode`, else a refusal (`jobs.md` §§ 5, 9);
  the run script taking no count, where the earlier tool's launch hands it
  `-np`/`-omp`, read flag, then the scheduler's, then the baked one —
  settled by T for the engine's mesh conversion alone, a partitioned mesh made for the
  count prep states, which its identity holds (`workflow.md` § 4);
  `started.json` written before the run's log and its exit trap, where
  `jobs.md`'s summary opens the log and the trap first. And a finished stage
  offering a new run as its next step, where it offers what it made to open
  (`calculation.toml`'s `[actions.finished]` and `run.toml`'s finished row
  two homes of a run's actions).
- **A study's jobs**, as T declares them (`workflow.md` § 5): settled at
  J's start, what each job's walk does with a member a later prep placed
  beside one already finished, and with one whose input another launch
  folder of its own job holds, left out at its launch (`jobs.md` § 1.2).
  Settled by the person (2026-11-28,
  [ADR 0027](../decisions/0027-the-translation.md) decisions 2, 5): stages
  do not chain — a case's observe stages never run in its study's solve job
  by themselves, and no launch folder stores a follow-on; one prep writes
  every stage, and the person launches each job once its stages' states
  offer it. Settled with T (decision 2): a member a launch left out because
  its input had not finished is offered again by its launch folder's
  launch once that input finishes, never launched alone the first time.
- **Left by the jobs layer**: the monitor inside a scheduler's job, tested;
  `Resources.wall`'s help and the templates' comment saying what `jobs.md`
  § 2 says of a wall; the person's machine record written again at schema 3
  (`job probe --write`); the GPU query and the time format of the probe, the
  run script and the monitor each written once; `{python}` and a run file's
  grammar each declared once, in `definitions/stages.py`, read by the jobs
  domain's request (`jobs.md` § 2); the field tier's small job run through
  `run.sh` (`testing.md` § 1); a manual chapter on running a job folder
  — `job.toml` written by hand, with a common mistake; `job prepare`,
  `--target` and probing again; launching in the background and waited on;
  `job status`, `job list`, `job cancel`; a run's states and their words; the
  check's records and its outputs read-only; the monitor's log; the
  launch-door gate — its examples run by the basic tier, the manual's index
  and chapters 1, 3–5 pointing to it.
- **Runs numbered from `run-0`, and a stage's first run opened at prepare**,
  as the earlier tool's prep opens `run-0` and copies its files in, where
  `jobs.md` § 1 has `job launch` open every run and `job prepare` none — read
  again against T's folders, kept or changed with the parked fixes.
- **Left by the workflow's reviews**: a study's `meshing` asking GPUs a
  finding, no stage inside using one (`workflow.md` § 5); a refusal `job
  prepare` gives about a request's key, passed through by prep, naming the
  study's key the person edits (`meshing.resources.partition`, not
  `resources.partition`); for a target whose scheduler cannot submit yet,
  until M4: a finding of prep's own wherever it withholds a launch, and
  `study flow` offering none; a key with a character outside the Basic
  Multilingual Plane quoted for TOML by `persist`, not `json.dumps`
  (`core/schema.py`'s `key_path`); the action names of `environment.toml`
  that spell command-line flags (`install --clean`) named by the action
  alone, the flag the request's.
- **Unification, left**: a `--target` and a folder's copy, and a member's
  and its job's records, compared by `record.of_this_machine` —
  `prepare.target` and `_member_target` compare identities apart from it,
  two unknown ones taken for one machine (`jobs.md` § 3, step 2). One
  machine per subject — launch folders apart from calculation folders, run
  states declared once in `run.toml` — goes with the parked fixes. The
  environments' records stating their `schema` (a file with none read as its
  first shape, `core.md` § 4).
- **The environments under conda's management** (the person, 2026-11-27;
  [ADR 0026](../decisions/0026-environments-under-condas-management.md);
  `envs.md` §§ 1, 3, 4.4, 7), left — every environment's rebuild as a named
  one, by the person, is T's need: the field tier run on conda and mamba for what is read in a manager's source or
  documentation but not measured — each kind's commands by `-n <name>`; its
  `env list --json` with conda's `envs_details` names, and its `info --json`
  `envs_dirs` (mamba 2's `envs directories`); `run -n` on mamba 1.x and 2.x;
  conda's `--no-pin`, its channels named by their full addresses and its
  `config --show-sources --json`, run; whether mamba 2 honours a person's
  `create_default_packages`, has a form that sets `pinned_packages` aside,
  and says where it read a setting (its kind then gaining `settings`);
  `conda shell.bash hook` and mamba's `shell hook --shell bash` evaluated in
  a run script; `conda activate NAME` and `source activate NAME` after a
  clean start in a batch job's shell, the preamble's `module` surviving the
  run script's clean start — the person's own HPC test; a manager's `run`
  keeping a socket open (for the web server's child, which `serve` starts on
  the web environment's own `python`); whether a site's module system needs
  a shell function beside `module` exported (`functions`, the scheduler
  kinds); the install script's `orphan` folder of the control environment's
  name, which its control state does not read yet. Questions for the person
  (§ 5): a shell where the manager's hook is not loaded names no manager;
  which environment receives a project's packages; and what femkit's own
  control process, which the `femkit` command now starts clean, reads of the
  shell it was typed in — a scheduler's commands and the GPU query found on
  `PATH` for `job probe`, and the loaded modules `config init` shows beside
  its question.
- Carried, internal: the environment file's schema apart from the
  environment it builds; this machine measured by one owner; `job probe`'s
  plan making no cache folder (§ 7).

**Acceptance.** A job prepared, launched, watched and ended on the
workstation, its monitor's log and closing record beside it; one launched
waited on, exiting 1 when its run failed; one cancelled from `job list`,
reading `failed`, *cancelled*; a killed run told from a failed one, and a run
whose process is gone written once, by `case list` as by `job status`, and
read the same from a copy of its folder; a launch cut short after its run
started never emptying it; a failed run's log kept in its folder; a sequence
whose geometry failed for one case making the other cases' meshes; the
Laplace and two-material studies made through their jobs in each engine —
their geometries and each engine's meshes through the meshing job's sequence,
their solves through the solve job and their observables through the
observe job, each launched by the person, each ending with its next step;
each parked fix kept, changed or dropped against T's folders, `run-0` among
them; `jobs.md` read against its code by the review with nothing left
differing.

### G — The page: the three diagrams and the text editor

**Purpose.** The person sees their project's structure, each part's text with
the help of every key, its findings and the templates to copy, and a study's
workflow and its runs, by mouse or keyboard; they edit a part's text in the
page's plain text editor, for a project their own tools may not reach, and see
what a save changes before it writes — the one write to their files. The
layout library is ELK ([ADR 0023](../decisions/0023-react-flow-draws-elk-places.md)).
Runs beside T and J, off the bowtie's path.

**Builds**, what is left of [`../contracts/web.md`](../contracts/web.md) §§ 2
and 6–12 (the rest built and seen in the person's Chrome in both themes —
the text editor on CodeMirror 6 and its save, ADR 0024, with what the change
does shown first, and chapter 4's section on it; the flowchart a node
editor, ADR 0023 decision 4, the person's design): the elements `Keys`,
`Confirm` and `Busy`; the keyboard past Tab and Enter — arrows through the
nodes, the declared shortcuts bound, Escape among them, and a card moved by
keyboard; the match overlay on the workflow view, with T, and the job boxes, with J; a fragment
edited by hand without its token keeping the tab's token, the gate showing
where to paste one; the palette of each template's parts (`web.md` § 8.3);
the block words' colour tokens in the page's styles, `web build` run again;
the narrow screen's drawers seen in a browser; the manual's chapter of the
page — its workspaces and the three diagrams — and chapter 1's "The web
page" made true. Left of the text editor: an address for `definitions.py`,
so the editor can save it; CodeMirror's own words (its search panel's) from
the declaration (`EditorState.phrases`); the artifact `geometry/groups` and
the document `groups` tied by a declaration, not two literals in
`geometry/steps.py`; a next step naming `project save`, of the page alone,
written by the command line as where it is in the page (`api.md` § 2,
`surfaces`). Carried: the docs viewer's test pointing femkit at a checkout
through what femkit already reads — its home, its context (F) — never a
variable only a test sets, and not by replacing `dirs.checkout`; a test's request time limit
set by the server's configuration, not by replacing `READ_TIMEOUT`.

**Acceptance.** The Laplace project shown in the page — every part, its help,
its findings, its templates — by mouse and by keyboard alone; a part edited and
saved in the page, its impact shown first — a promised group removed that a
physics names shown as broken, a stage made anew marked — and the file holding
exactly what was typed; the Laplace study's workflow drawn with each stage's
state; the page writing no other file the person wrote; the page still working on a project whose fields and
kinds are renamed; every workspace usable at the narrowest width the page
declares; the review finding no field, kind, operation, address or sentence
named in the page's code, no style outside its layers and no hand-written type
of server data; every element exercised in a browser; an independent review of
the whole page against `conventions.md` § 2.1.

### V — Seeing a case's fields: the person's figures and a quick look in the page

**Purpose.** The person sees a case's solution without leaving femkit for
the first look (the person's decision, 2026-11-28; § 6): (a) **their own
figures** — their `observe.py` draws them with matplotlib, in
`postprocess`, each a declared output of their observables part, kept in
the observe stage's run beside `observables.nc` and shown on the page with
the case; and (b) **a quick look in the page** — vtk.js draws a surface
that a standard translator makes from the engine's result file (the VTU
an Elmer solve writes, and what an NGSolve solve exports), coloured by a
quantity, turned, and cut by a plane. Interactive work on a field stays
ParaView's. It amends
[ADR 0002](../decisions/0002-paraview-visualization-boundary.md); the
decision's record is written with this step, before its code.

**What the person does** (a sketch, its words settled in the contracts):

```console
$ femkit result show --study check --engine elmer 3f2a   # each observable, and each figure the part drew, by its file
$ femkit serve start                                      # the page: the case's figures, and its field as a surface to turn and cut
```

**Needs** T — the observe stage and the standard translators — and G's
page.

**Measured** (2026-11-28): no femkit environment holds VTK — no `vtk`,
`vtk-base` or `pyvista` in `femkit`, `femkit-elmer`, `femkit-gmsh`,
`femkit-model_prep`, `femkit-ngsolve`, `femkit-postprocess` or
`femkit-web`; meshio 5.3.5 is in `femkit-elmer`, `femkit-ngsolve` and
`femkit-postprocess`, and reads and writes VTU in plain Python; vtk.js is
not in `frontend/package.json` — Kitware's separate JavaScript library,
running in the browser alone, using no installed VTK. Not measured: that
vtk.js draws a surface given as VTP polydata and does not read a VTU
volume — the step measures it first.

**Builds**: a figure as a declared output of an observables part — its
function in `observe.py`, its file and format, its check that the file was
written — kept in the observe run and named by `result show`, the page
showing it with the case; a standard translator from an engine's result
file to a surface the page draws, and its artifact type; the page's element
that draws it with vtk.js — colour by a quantity, rotate, a cut plane —
from the one element API and the page's data (`conventions.md` § 2.1);
vtk.js added to `frontend/` once the person approves the dependency.

**Open** — settled when the step starts, not in T: the surface translator's
way — meshio, already installed, a 2-D mesh being a surface already and a
3-D one's outer faces extracted; or VTK's Python geometry filter, a new
package in `postprocess`, an environment change the person approves; and
the surface's file format, by what vtk.js is measured to draw.

**Acceptance.** A case of `laplace_square` in each engine showing on the
page the figure its `observe.py` drew and its potential as a surface,
coloured by the potential, turned and cut by a plane, in the person's
Chrome; a figure its script promised and did not write failing its observe
run, naming it; the decision's record written and ADR 0002 amended by it.

### M4 — SLURM

**Purpose.** Jobs submitted to the cluster's scheduler: what `jobs.md` § 7
marks not built — header, submission, query, cancel, `launch --check` — with
the fit of a request against the record worded by `framework.md` § 4; and
`env validate --gpu` as a job (`envs.md` § 5), its request and run script, so
a GPU node validates an environment — moved here by the person
(2026-11-25): on a machine without a scheduler it adds nothing to running the
check directly. Its cluster run is the person's (M1). Open, from F's
review: on a cluster whose `FEMKIT_HOME` lies on a long, quota-driven
path, the web server's socket under `<home>/run/<host>/` may exceed the
operating system's limit on a socket's path; how the page's server is
reached there is settled at its start, measured on the person's cluster.
**Needs** J; M2.

**Acceptance.** A job submitted, queried and cancelled on the cluster;
`launch --check` naming a request the record cannot fit.

### M8 — Customizations

**Purpose.** The person's own addition at a declared point (`models.md` § 8),
built when a match line first needs one: `overlay`, `replace` and `step`
first, `hook` and `custom-input` when a real case needs them; their
combination rules; its name rule; steps in the run script (`jobs.md` § 4); a
post-processing job over an earlier run's outputs. Settled at M8's start: how
a customization, an uploaded one included, reaches the study (`web.md` § 5,
`models.md` § 8.2), never by femkit writing the person's file (`projects.md`
§ 7). With it, the study's `[solve.<engine>]` — what only one engine has,
under its name, applying only when that engine solves (`models.md` § 5.1):
engine-only options, customizations; truncations with M9. **Needs** T and J.

**Acceptance.** A case with an `unsupported` line prepared with a
customization covering it, the affected observable `customized`; two overlays
setting one keyword refused; a customization whose `interface` the input
writer no longer offers refused; a name starting with `.` or naming `..` refused; a
changed customization file making the preparation `stale`.

### M9 — Maxwell and analysis

**Purpose.** Frequency-domain Maxwell in both engines, and the analyses a
study needs. **Needs** T and J; M4 for cluster scale; M8 if a match line needs a
customization; whether absorbing layers are drawn by the geometry script or
added by the mesh step, the person's (`geometry.md` § 8).

**Carries**: `maxwell` — its data file and science document; the phasor sign
and peak or RMS; the `frequency` step kind, supplying the wavelength or
frequency, with which a case takes a material's table or model at its value —
the interpolation, the models, the equivalent form, the convention and the
passivity check, built as functions and checked
([`../contracts/materials.md`](../contracts/materials.md) § 6); a complex
constant as a dataset; whether refractiveindex.info's wavelengths are vacuum
wavelengths, measured before its data enters a spectrum
([`../science/material-data.md`](../science/material-data.md) § 4);
`radiation` and each engine's truncation — NGSolve's perfectly matched
layer, Elmer's first-order absorbing condition (its `VectorHelmholtz` has no
layer); the plane-wave source and its normalization; what Elmer computes
only inside its solve — its region-wise absorbed power — written by its
solve into its run, for a script to read; its benchmarks — TE and TM in 2-D, a
reflection benchmark per truncation, a lossy sphere against its series
solution, absorbed power positive — passing in both engines, each held for
accuracy against its exact answer within its stated tolerance, never a
convergence rate. Analysis, with its
own contract and the analysis part's schema — the cross-engine check an
analysis naming a study and two engines, comparing their solves of its
cases, each case with itself, on T's comparison of one case's two solves
(`models.md` § 10.2) — its results kept by the one store, netCDF with its
metadata in the file (`models.md` § 3), fields for viewing in ParaView's
form; comparisons by the pattern and not only the maximum — integrated and
averaged observables, the correlation of complex field or intensity
profiles, the shift of dominant peaks, sign and phase consistency, the
energy-balance residual — and spectra over a sweep's cases, their resonance
wavelength and linewidth; failed runs, and runs whose solver did not
converge, analyzable and labeled. Convergence analysis is withdrawn (the
person, 2026-11-28; [ADR 0027](../decisions/0027-the-translation.md)
decision 17): a convergence study is the person's, a study with mesh sizes
on an axis, computed in their own script, which femkit runs as any study.
After
M9: a step's `takes`, couplings and repeated steps (`models.md` § 4.5),
electromagnetic and Joule heating first; with them, the repeated steps'
method and relaxation, and whether a step may have a mesh of its own, its
field transfer stated in the coupling, done by the engine, reported and
proven by benchmark (ADR 0019 decisions 4–5); and studies feeding studies,
for physics in different engines — a study taking another study's result
as an input, case by case, and studies feeding each other in a loop until
they settle, stated where the studies are organized — with the first such
calculation (ADR 0025 decision 2).

**Acceptance.** A small analytic Maxwell model described once, matched against
both environments with every match line resolved, prepared reproducibly for
both, run as jobs, and reduced to comparable numerical tables — its field
files ready for ParaView — with no manual GUI action.

### Tests across T, M8 and M9

Each step's acceptance, and throughout: strict schema round trips and
unknown-key refusal; unit conversion and coordinate frames; region coverage,
overlap and gap refusals; material interpolation against fixed reference
points; mesh manifests and region maps complete, regions' measures compared
with their geometry's; fixtures of successful, failed and truncated solver
logs, for each engine's reader of a solve's log and status;
comparison tests that tell amplitude agreement from pattern change;
each benchmark held to its exact answer within its stated tolerance;
comparisons refused for `unverified` or `custom-input` observables and across
differing normalization, each side's fidelity shown; each engine's declared
output files found after a solve, femkit reading none of them and importing
no VTK in the control process.

### The bowtie

**Purpose.** The study this plan exists for (its data, § 8). **Needs** M9; M4
on the cluster.

**Acceptance.** The classical model converged over its numerical ladder and
cross-checked between Elmer and NGSolve before any physical study; then the
wavelength, gap and water-or-air studies; only after those, the
effective-tunneling study.

### Beside the road: M1, M2, M7.1

Each runs on its own, mostly as the person's cluster runs.

- **M1 — the installer on the cluster, and an exact-answer check.**
  - A check of each CPU environment with an exact answer (`definitions.md`
    § 5): Laplace on the unit square, 0 V left, 1 V right, insulated top and
    bottom, φ = x; Elmer runs Gmsh, ElmerGrid and ElmerSolver to a VTU field,
    NGSolve solves the same case. Proposed expectations: every nodal
    |φ − x| ≤ 1e-7, at least 200 cells and 50 interior points, area 1 ± 1e-8 —
    a linear field reproduced to rounding, which shows the solver runs, not
    that a translation is right; Elmer's case also threaded and on two ranks,
    the three agreeing.
  - An environment created from its saved lock (`envs.md` § 4.3) giving the
    same manifest, shown once.
  - A failed step showing the log's error lines with its last lines (mamba
    2.9.0 prints the error first and its progress after).
  - A check that dry-run solves every environment, each `-cuda` one included,
    with each manager kind (`conventions.md` § 6).
  - The driver's CUDA version, read on a GPU node, kept in the machine record
    and checked at install against each CUDA environment's toolkit — refused,
    naming both, when the driver is older (`framework.md` § 4); its contract
    first. The CUDA versions are the person's: 12.8 for `elmer-cuda` and 12.9
    for `ngsolve-cuda`, by ADRs 0003 and 0004; or 13 — untested for
    `ngsolve-cuda`, and for `elmer-cuda` only once Elmer's `FindAMGX.cmake`
    stops requiring the removed NVTX version 2.
  - Entering through the activate hook where the manager kind's `run` cannot
    start a command, that failure's text in the kind (`envs.md` § 4.4).
  - The person's runs: `env bootstrap` with the cluster's mamba module inside
    an allocation; `ngsolve-cuda` and `elmer-cuda` built and validated with
    `--gpu` on a GPU node — whether nvcc's host compiler and CMake's CUDA
    toolkit are found in the prefix without `CMAKE_CUDA_HOST_COMPILER` and
    `CUDAToolkit_ROOT`, Elmer finding AmgX through CMake 4.5's FindCUDA module,
    whether a CUDA build starts on a node without the driver; the GPU failure
    cases, each a failed check with its reason — an architecture not compiled
    for, device memory exhausted, ranks mapped to GPUs in a multi-rank GPU run;
    the `micromamba` kind file, a kind chosen by more than the executable's
    file name.
- **M2 — the scheduler read for real.** The SLURM readers
  (`femkit/schedulers/slurm.py`) have read no real output: the field test on
  the cluster's login node (`tests/field/test_job_probe.py`) is their first
  reading, and settles `sacctmgr`'s column names and the shape of `scontrol
  show node -o` there.
- **M7.1 — the web server on the cluster.** `serve` on a login node's Unix
  socket through `ssh -L`, `femkit-web` made by the cluster's mamba module
  where it keeps environments (the person's run); two `start`s at the same
  instant, one refused.

### After the bowtie: M7's remainder

Sign-in with PKCE, issuer-bound allow-list entries, the round-trip cookie and
server-side sessions; TLS from files with the key's mode checked, or behind one
proxy; `--no-auth`; the upload route (`web.md` § 5). Acceptance: the token in
no log, argument or environment of any process; no cookie in token mode; a
correct token served while a thousand wrong ones are in flight; `--no-auth` on
a socket, or with `web.trust_proxy`, refused; a sign-in configuration without
an allow-list refused, a removed account's session ended at once by one edit
of `config.toml`; the CSP holding on a headless load of the built page; a
connection from another account on a socket refused (`SO_PEERCRED`); no other
program able to take the address while a child respawns; a runtime folder
others can enter, or under a folder others can write, refused; an upload over
its quota, or naming a project outside the projects folder, refused;
`SECURITY.md` saying what femkit then stores — the token, the session key, a
provider's client secret — where, and that a browser extension with access to
the page can act as the person.

## 5. Questions for the person

Each step's questions are asked when it starts; those of the workflow and
its execution were answered on 2026-11-25, 2026-11-26 and 2026-11-27 (ADRs
0016–0022 and 0025), the road's order on 2026-11-28 (§ 4), and the
translation's questions that day — each engine meshing by its own plan,
stages that do not chain, a value varying in space a formula or data
([ADR 0027](../decisions/0027-the-translation.md)). Open: what
T's start settles and the questions under T, two of them below; J's, under
J; and two left by the environments under the manager's own management
(§ 4, J) and the observe stage (§ 4, T):

- In a shell where the manager's hook is not loaded — a cluster's module not
  loaded, conda not initialised — femkit finds no manager, and a command that
  needs one is refused: should the `femkit` launcher name the manager the
  install script found, which it would hand femkit's process alone?
- Which environment receives a project's packages: two stage kinds bring a
  part — `geometry` the component, in `gmsh`; `observe` the observables part,
  in `postprocess` — so "the environment of the stage kind that brings the
  person's scripts" names two; until the part kind whose scripts import the
  project's packages is named once, `postprocess` keeps its `projects = true`.

## 6. Decisions not yet in a contract

The register of decisions in force is [`../design.md`](../design.md)'s
settled choices, each line naming the ADR or contract that states it. One
is waiting:

- **Seeing a case's fields** (the person, 2026-11-28): the person's own
  figures, drawn by their `observe.py` with matplotlib in `postprocess`,
  declared outputs shown on the page with the case; and a quick look in the
  page, vtk.js drawing a surface a standard translator makes from the
  engine's result file — coloured by a quantity, turned, cut by a plane —
  vtk.js a new dependency the person approves when it is added. It amends
  [ADR 0002](../decisions/0002-paraview-visualization-boundary.md), whose
  status says so; its record is written with its step (§ 4, V).

The rest are written: the workflow's and its execution's decisions of 2026-11-25 are
[ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md),
[ADR 0017](../decisions/0017-netgen-curves-ngsolve-geometry.md),
[ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md),
[ADR 0019](../decisions/0019-section-order-block-states-axes-together.md),
[ADR 0020](../decisions/0020-each-engine-its-own-stages.md),
[ADR 0021](../decisions/0021-definitions.md) and
[ADR 0022](../decisions/0022-one-prep-step.md), with
their rules in `projects.md`, `workflow.md`, `jobs.md`, `geometry.md`,
`web.md`, `models.md`, `core.md` and `definitions.md`; and 2026-11-27's
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md),
with the person's answers and the technical details settled after its
two design reviews, in `models.md`, `geometry.md`, `projects.md`, `workflow.md`, `envs.md`,
`config.md`, `definitions.md`, `framework.md`, `core.md`, `api.md` and
`web.md`; and 2026-11-28's
[ADR 0027](../decisions/0027-the-translation.md), the translation — the
person's accuracy, not convergence, among it — in
`workflow.md`, `models.md`, `geometry.md`, `core.md`, `api.md`, `jobs.md`,
`projects.md`, `definitions.md`, `envs.md`, `materials.md`, `config.md`,
`testing.md`, `framework.md` and `web.md`, and the science documents —
brought the same day to what was measured on Gmsh 4.15.2, Elmer 26.2 and
NGSolve 6.2.2606 and to the last checks' findings.

## 7. Framework debts, not yet scheduled

Each makes a likely future change touch generic code; each is fixed when the
step that first needs it starts, or sooner if cheap.

- **`schema docs` renders a state machine's table schema**, not each machine
  (`core.md` § 7), so a machine's declaration and its contract can drift.
- **Nothing checks a schema's place names against `kinds.toml`**
  (`geometry.md` § 7).
- **The GPU stack is CUDA by name**: the `[cuda]` part and `<name>-cuda`
  environments (ADR 0005), the `nvidia-smi` query, the CUDA architecture
  setting. A second stack (ROCm) would need a small declared GPU-stack kind —
  its CMake variable, architecture query, visibility and model queries.
- **Check kinds are dispatched in seven places** (`checks.py`, the `Check`
  model's optional fields); `ranks` means "launch this many" for `command` and
  "what the log must report" for `ctest`. One model per kind, as a
  discriminated union, and one table of what each kind does.
- **A command check cannot be handed a definition's file.** The `gmsh`
  environment's check runs inside an environment that holds none of femkit's
  libraries, so it finds the Laplace template beside femkit's data, and hands
  the script the template's side, 1 m, and the mesher's format as numbers of
  its own, rather than through the definitions' loader and the unit table: a
  test's own definitions do not reach it, and a change of the template's side
  or the mesher's format is not followed, and the check's fingerprint misses
  the template's files. A check placeholder for a file the control process
  writes before the check runs would carry them.
- **The engine adapter is a set of module attributes** (`engines/__init__.py`);
  a missing one raises `AttributeError` (exit 1), not `DefinitionError`.
- **The engine-version rule is looser in code than in `definitions.md` § 5.3**:
  `engines/summary.py` accepts a summary without the engine's version entry, and
  Elmer's mesh check writes none.
- **The web's plan digest covers human text** (a step's `describe` carries the
  free space), so it can call a plan stale when no fact changed — made of facts
  before M7's remainder.
- **`doctor` prints the preamble's two commands under both the configuration
  and the record row**: said once, with J's machine facts.
- **Two rules no test reaches through femkit's own doors**: `web build`
  recording an empty `node --version` as not measured (no build runs in a
  tier), and the configuration checks catching only a file that does not load
  (no door makes `settings.load` fail otherwise); each gets its test when a
  door reaches it.

## 8. The bowtie model's data

What the bowtie model must state before it is prepared, beyond what every model
states (`models.md` § 3, § 5):

- **Geometry:** the main axis and the polarization axis; every dimension and
  the construction, its gap and lengths as definitions; named bodies,
  boundaries and interfaces; named edges and points (for mesh sizes at the
  tips), each a group its component's contract promises (`geometry.md` § 3);
  probe planes, as what an observable takes; no unwanted buried or
  overlapping interfaces.
- **Materials:** the complex relative permittivity of each metal with its
  source, its convention, wavelength range and interpolation rule; water or
  air; the effective tunneling region and its conductivity law, marked as a
  phenomenological model.
- **Numerical policy:** the outer-domain extent and each engine's
  truncation of it, under its name; the element family, degree and geometry order; the gap,
  metal-surface, bulk and layer mesh sizes in a frame unit fit for a nanometre
  gap; mesh growth and quality limits; solver tolerance and iteration limits.
- **Observables:** the complex field and its amplitude enhancement at the gap
  center; the gap-volume means of amplitude and intensity enhancement and of
  the |E/E₀|⁴ proxy; field profiles along the main axis and through the gap
  normal; samples on explicitly defined vertical center planes; the power
  absorbed in each metal body and the leakage region. A point maximum may be
  reported as a diagnostic, never as the only convergence criterion. Each is
  an observable of an observables part reading the studies; a profile or a
  plane's samples an array over the case's own dimensions, with their
  coordinates (`models.md` § 3). The resonance wavelength and linewidth are
  an analysis over a wavelength sweep's cases (`models.md` § 10.2), never a
  case's observable.
- **Studies:** numerical axes — gap resolution and the other mesh sizes, the
  outer-domain padding, the absorbing layer's thickness — and electrode
  length, a geometry-convergence axis; then the physical axes — wavelength,
  gap, water or air, the effective tunneling conductivity. Numerical and
  physical axes are separate studies, each solved by both engines.

## 9. Not scheduled: jobs across several nodes

A job runs on one node (`jobs.md` § 2). It stays that way unless one node turns
out to be too small for a real study, and the cluster's own documentation shows
that multi-node MPI is supported. The framework is ready for it: the request,
the record, the fit and the header can all be extended without changing how they
are built. What each piece would need:

- a `nodes` field in the request (`memory` and `gpus` are already per node);
- the partition's node limit, which the probe already reads, kept in the record;
- a fit worked out per node;
- one more line in the scheduler kind's header;
- the run's node list recorded in its outcome.

The real cost is not in femkit. The environment's MPI must start ranks through
the scheduler and use the cluster's fast network, not quietly fall back to TCP.
Showing that it does needs a validation job that runs across several nodes. That
may mean building against the cluster's own MPI, which is a deployment decision.
