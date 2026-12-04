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

**Where it stands.** A project is written, checked and turned into cases.
For Elmer, a study is translated into every stage folder its cases need: the
shared geometry, Gmsh's meshing and ElmerGrid's conversion, the solve, the
read into a standard form and the person's observe stage. The solve's input
is rendered from femkit's conventions through Elmer's declared translation
table, each value's origin above its line, and checked. These run as the
study's three jobs, each ending with the next. The Laplace demo's centre
potential matches its exact 0.5 V at every mesh (T's slice 1,
[ADR 0027](../decisions/0027-the-translation.md)). F is built: one home for
femkit's files, the demos, managing projects, the person's theme and the
developer tools (ADRs 0028–0031). A stage is made from what it depends on
alone, each file of femkit's code carrying its own serial beside it
([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).
Next, in the checklist's order:
Laplace and then the layered capacitor in NGSolve, on femkit's library for
the engine, the second engine that tests femkit's engine-neutral layer
(14g, [ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)); the
message renderer (14f); the rest of the big picture's list (14d); one job per case, with a sweep that keeps the mesh a loop in
its solve (14b); the map (14e); then T's slices 2–5 — a component's own
mesh in NGSolve with
`result compare`, `layered_capacitor` in both engines, the field-formula
and field-data benchmarks of the third template, `charged_square`, then
the match and the proof; then the jobs layer under those jobs (§ 4, J).

What is built is said in each contract, section by section; what is not
built is said there too, pointing to the step of § 4 that builds it.

**Not built**, in the road's order (§ 4): NGSolve's plan, its
library, its main loop and the reporting module (14g); `result compare`; the person's own translators; a
prepared case's input hashes and the build each run entered; the monitor reading an
engine's progress; a value varying in space, a formula or data; the match
against an engine's map and its proof (T); the jobs layer's parked fixes (J); jobs sent to a scheduler (M4); a case
taking a material's data at a wavelength, and analyses (M9); studies feeding
studies (after M9); the page's palette of the templates' parts and the
elements left (§ 4, G); the person's figures and a quick look at a
case's fields in the page (§ 4, V); sign-in and TLS.

## 2. The person's workflow

The whole way through, each line with the step of § 4 that builds it. The
chain behind it is [`../contracts/models.md`](../contracts/models.md) § 1.

| # | the person | femkit | built by |
|---|---|---|---|
| 1 | `bash scripts/install-env.sh bootstrap` | builds and proves the control environment and the default ones — `elmer`, `ngsolve`, `gmsh`, `model_prep` and `postprocess` — writes the machine record; `doctor` says ready | built; the cluster runs, M1 |
| 2 | `config set paths.projects /data/projects` | sets the projects root | built, and `config init` asks for it |
| 3 | `project new bowtie --from laplace_square`, a template, or `--from` a project of theirs | copies it whole, never over an existing project; on a new root, seeds the global material library | built |
| 4 | writes each part as text — in their own editor, or the page's when the project is remote — the manual beside them: a study, naming no engine; an observables part — `observables.toml` and `observe.py` — naming the studies it reads; `material import` brings a refractiveindex.info file in as a new material | each key of a template carries its help as its schema states it, the file's head naming the manual's chapter once | built |
| 5 | `project check` | each finding names the file, the key, what is wrong and what would be right; the first error is the next step; a finding is a fact about the files — something missing, a name pointing at nothing, a wrong form — never a judgement of the geometry or the physics | built, the same in the page with its text editor; the templates to copy there, G |
| 6 | `study prep --dry-run`, then `study prep`, with `--engine` to choose the engine that solves; `case list` | plans the study whole — every value, one case per point of the axes that make cases, each with its loop, its stages, each job's fit — and writes nothing if any of it is refused; refused while an error stands on the study or a part it uses | built, but the loop (checklist item 14b) |
| 7 | `job launch` on what prep wrote; `job list`, `job status`, `job cancel`; `study flow` | each case's geometry and mesh stages — the geometry in the study's own job, each mesh in its case's (checklist item 14b) — with `--engine`, the engine's own plan for the mesh — its meshing and any conversion, each in its environment — its report giving each group's regions as the engine names them; runs the geometry script in the `gmsh` environment and checks the promised groups; meshes in each mesher's environment — or passes the script's own mesh through — and checks each group; keeps every result to be looked at, with the line that opens it | built on a workstation, Elmer's meshing plan with it (T's slice 1); its review's fixes J; NGSolve's plan, checklist item 14g; the page's workflow view, G |
| 8 | `study match STUDY --engine E` | says for each element whether the chosen engine's translation of it is exact, approximated, left out or unsupported, and whether the engine is proven on this machine. An unsupported line holds back only the solves it concerns; every other line is said in the solve's preview | T |
| 9 | when the person wants an engine proven on this machine: `formulation verify --engine E`, the benchmark jobs launched, then `formulation record --engine E` | preps the studies of the demos the benchmark set names (`demos/<name>`, the one place the examples stand; a demo out of date or changed replaced first through its plan, on the person's yes) in that engine, every stage at once, on this machine; each job ends with the next, the last with `formulation record`, which records each ability whose easy exact benchmarks the engine reproduced within their accuracy tolerance | T (electrostatics), M9 (Maxwell) |
| 10 | nothing more to prep: line 6's `study prep --engine E` wrote every stage; `job launch` of the geometry job, then of each case's job — or several as one submission (J) — each offered by its stages' states once what it reads has finished, every job ending with that next step ([ADR 0032](../decisions/0032-one-job-per-case.md); checklist item 14b) | with each case's meshing, each case's solve stage in that engine, running its loop — its input the form its engine's input writer returns, naming each group, rendered by femkit with its provenance, shown in the preview and checked against femkit's own list before anything is written, its `stage.json` and `job.toml` — and an observe stage for each case and each observables part that reads the study, each in its case's job | built for Elmer (T's slice 1), in three jobs by kind; one job per case, checklist item 14b; NGSolve's, checklist item 14g; the jobs layer under them, J |
| 11 | `job launch\|status\|cancel` through SLURM | submits, watches, cancels what prep wrote | M4; built on a workstation (line 7) |
| 12 | `job launch` of each case's job (line 10); `result show --study S --engine E`, `result compare --study S --engine A --engine B`; `case show` | each case's observables, computed by the person's functions from its solution, in femkit's `postprocess` environment, after its solve, launched by the person; adding one runs its observe stage again, never the solve; each observable shown as a number, a complex number or an array; a comparison — the two engines' consistency; which run each stage read and what it was prepared with, in words | `result show`, `case show` built (T's slice 1); `result compare`, T's slice 2; the jobs layer, J |
| 13 | looks at a case's fields: their own figures, drawn by `observe.py`; a quick look in the page | the figures kept as declared outputs and shown with the case; the field as a surface the engine's parser's read makes, drawn by vtk.js — coloured, turned, cut by a plane; ParaView for the rest | V |
| 14 | analyses | the cross-engine check — an analysis of two engines' solves of one study's cases — a spectrum's resonance and linewidth, the spectrum an observable over a case's loop; fields to ParaView; a convergence study the person's own, mesh sizes on a study's axis computed in their script | M9 |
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
| before work that builds on existing code | a review of the whole system: every domain against its contract and the framework; each finding fixed, or scheduled at the start of the step that first works on its code | independent reviewers; the person agrees |
| before a branch merges into `main` | the basic tier, the field tier where the change reaches it, and a consistency review of every merged document | the author; the person agrees |

The systematic review is held at four points, so its pace follows what
changed: **R1** after F and T's slice 1 (the foundations and the first
translation, before slice 2); **R2** after T's slice 5 (the whole
translation, before J); **R3** after J and V (before M4); **R4** before the
bowtie. Each is an item of the checklist.

## 4. The road

A project is written and checked, its materials real data, and each case's
geometry and mesh made in folders of their own. Next is T, the translation,
on the bowtie's path, then J, the jobs that run what T makes; G runs beside
them, and V, seeing a case's fields, follows T and G; F, landed 2026-11-30, lays the ground
for T's slice 2. The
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
    T --> H["H · hints: the scientific<br/>checks as suggestions"]
    M9 --> B["the bowtie"]
    B --> R7["M7's remainder:<br/>sign-in, TLS"]
```

### The checklist (the person, 2026-11-29: "a reasonable itemized checklist to finish in the logical priority and complexity and dependency")

In order. An item starts once each item it rests on is done; items in one
group with nothing between them run side by side. Size is relative
complexity: S small, M medium, L large. "Waits" names an answer the person
has not given yet; such an item is built only after it.

**Finish what is in flight**

1. [ ] A commit, when the person asks.

**Left from F** (its step review, its fixes and the text cleanup landed
2026-11-30: every text a user reads short and plain, its rules in
`docs/README.md` § 3.2 held by tests; no code for an earlier format or
layout, `conventions.md` § 2; group wires rose)

2. [ ] Browser tests of the project cards' actions (copy, rename, trash,
   archive download, upload, a demo's next step), of the older-page notice
   and its Copy control, of the breadcrumb's way back and its `Parts`, and
   of a stage's "made from" link followed into Project — a variant
   declaration handed to `create_app` as its definitions folder, as a
   context is (F); a demo card's look beyond its word, a mockup first. With
   G. S–M.
2b. [ ] The command line printing a page-only operation's next step as a
   command (`femkit project upload …` in a held folder's or a demo's
   refusal, chapter 2's demo-rename example): said as where it is on the
   page (`api.md` § 2). With G. S.
2c. [ ] `scripts/install-env.sh` cut to what must run before the control
   Python exists: finding the manager, making or rebuilding the control
   environment, the lock that keeps a rebuild from removing the environment
   a running femkit uses, and what decides whether to rebuild it. Everything
   else it does again today — the start lines, the control state, the
   settings refused, the launcher's text, the home's reading, the control
   digest, a shell word's quoting — done by femkit's Python alone, and the
   shell copies and the tests holding them equal dropped (the person,
   2026-12-02: the shell only as the frame, for what is OS-specific and
   plain — piping, processes; strings, logic and parsing in Python). Which
   pieces must stay in the shell is read from the script and measured, not
   assumed. The launcher's `{manager}`, added in 14c, is among the copies
   that go. The launcher is then filled by one function of femkit's Python.
   The manual's tool reaches it through femkit's command line, since it
   imports nothing of femkit's, and varies only the home and the
   environment. Today `tools/manual.py` fills it a third way and drops its
   `{sheds}` line, so the manual's examples run a launcher that differs from
   the one the install writes. The variable the launcher hands the manager
   in, `FEMKIT_ENV_MANAGER`, becomes a placeholder filled from
   `envs/manager.py`'s `VARIABLE`; today the launcher, the script and the
   manual's tool each spell it. Finding the manager reads the manager kinds' declared names and
   variables, never a list of its own, and looks for them in the earlier
   tool's order: `mamba`, then `micromamba`, then `conda`; Python reads the
   variables in the same order. Its own step review. M.

**R1, the first systematic review** (§ 3): its answers built; the questions
their step review left were answered on 2026-12-03 (checklist item 14c);
slice 2 starts once the person agrees. M.

**A finding is a fact** ([ADR 0033](../decisions/0033-a-finding-is-a-fact.md),
the person, 2026-12-02: "you are fucking setting up the fucking room")

What 14a's three reviews left is in slices 2 and 5 ("From 14a's review")
and § 7.

**The person's answers of 2026-12-03** (the translation is a map,
[ADR 0034](../decisions/0034-the-translation-is-a-map.md); R1's last
questions; the contracts are the person's to read too)

**NGSolve on femkit's library** ([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md);
the person, 2026-12-03: "get this running on ngsolve so that you can prove
your high level design and the translation layer/mechanism/framework works
as intended")

14g. [ ] Laplace, then the layered capacitor, in NGSolve on femkit's
    library: § 4, T, "NGSolve on femkit's library". Before 14f. L.

14f. [ ] The message renderer, before the rest of 14d's list (the person,
    2026-12-03: "renderer after this lands, before wave B"). A refusal's, a
    finding's and a file problem's sentence is written with named values,
    `"{name} would lie inside the project {project}"`, and one renderer
    forms each value by its type: a name, a number or a setting set apart
    as its file writes it; a path from `~`; a list each set apart and
    joined; a sentence's part as it is. No site writes backticks,
    `quoted()` or a join; the refusal keeps its values apart from its
    sentence, so `--json` and the page receive them as data and the page
    draws them as code from that data, not by splitting on backticks. Today
    about 300 sites each choose what to set apart (`project new`'s
    "inside the project" sets one project's name apart and not the
    other's). Contract first (`api.md` § 4.4, `core.md` §§ 9, 10), agreed,
    then built, with its step review. M. Its requirements, from the step
    review of 14d's fixes:
    - Every layer that writes a sentence a person reads: the stage
      programs (`engines/stages/check_*.py`, `report.py`, `monitor.py`),
      each parser's `write` (Elmer's `refused` lines reach `study prep`),
      `engines/person/functions.py` and `values.py` (whose literal 60 is
      `words.LONG` again), the scheduler readers, and `core/persist.py`
      below `words` — either a standard-library former beside the
      programs, as `process.py` is, or the values handed up as data and
      formed in the control process; the framework row names which, and
      `api.md` § 4.4 then names no exception.
    - One form per type: a name or a word typed; a value from a file, a
      text from a file decided once (`` `"x"` `` or `` `x` ``); a quantity
      `0.1 m`; a path from `~`; a command line's typed words
      (`text.show`); a value the person's Python returned; a typed text
      holding control characters, as its escapes (today the command
      line's own); none, `unset`. One cut length, never applied to a
      finding's `right` or `choices`, which have one writer
      (`projects/checking.py`, `core/schema.py`, `models/definitions.py`
      form them three ways today).
    - One "did you mean" (`schema.meant`; `core/schema.py`'s closed-list
      problem, `materials/assign.py` and `models/axes.py` write their
      own), one joiner, and a list of choices set apart item by item — a
      request's closed list (`operations.refused`, `commandline.neither`)
      and a file's alike. One sentence for a name that is none of a
      field's declared choices, built from its `choices`
      (`models/requests.py`, `materials/operations.py`, `envs/state.py`,
      `projects/operations.py` each write one).
    - A request's refusals told apart by code — a missing field, two
      options that clash, none of a pair — never by wording, the tests
      asserting codes and values; and `core.md` § 9 settles whether a
      missing choice of a request is `Unstated` (`jobs.md`'s
      `target-unchosen`) or a `UsageError`.
    - Names by meaning: the three public `written` (`core/words.py`,
      `core/commandline.py`, `models/axes.py`), the module beside
      `commandline.toml`'s `[words]`, and `core/schema.py`'s locals that
      shadow its imports. A label from a name (`core/view.py`'s two
      `replace("_", " ")`) through the one function.
    - `web.md` § 9.1 and `frontend/src/kernel/sentence.ts`: values drawn
      from data; the reference pages' Markdown spelled by their own
      generator, not by `quoted`. The renderer's contract section in
      `core.md`.
14d. [ ] The big picture: the whole system read against § 2's workflow once
    14c is in; then the person decides 14b, and where "The map" stands
    beside it. S.
    - Found by the step review of the person's answers of 2026-12-03, to be
      read with it:
      - A state is said in several vocabularies. The page and
        `project graph`, `study flow` and `project check` give the state
        name beside the block word, as ADR 0019 decision 2 says; `project
        list` turns a demo's state into words by code, and `env list`,
        `doctor` and `project demos` print the bare name. Names such as
        `uses_errors` and `to_prep` are design words (`docs/README.md` T4),
        and the glossary has no entry for a state or its words. One rule
        for every surface, drawn from the state table, is the person's to
        set.
      - The check's first line names the severities by position, beside the
        page declaration's labels; `doctor` writes its marks as literals
        beside `commandline.toml`'s `[marks]`.
      - On the command line, a step whose fill is narrowed to the engines
        that can solve the study writes `--engine ENGINE`, never the
        choices or the one value.
      - Each tool environment's contents are listed in several documents
        and the manual beside its definition's `provides`.
      - The manual names schema models (`ProjectFile`, `Packages`) where it
        points to the reference (manual M1), and shows no output of a
        project's packages being delivered, nor a `package-held` finding.
      - Two departures from the earlier tool in delivering a project's
        packages, neither measured nor the person's decision: what an
        environment lacks is read from its manifest's record, where the
        earlier tool reads the prefix's `conda-meta/`, as femkit itself does
        for an opt-in record; and a delivery hands the manager only what is
        lacking, where the earlier tool hands it the whole set and lets it
        decide.
    - Found by the step review of 14h and 14g (2026-12-03):
      - The study is an argument of `study prep STUDY` and `study flow
        STUDY`, and a required option of `result show --study S`.
      - A missing `--engine` is refused `engine-unchosen`, with each engine
        offered, by prep and `study flow`; `result show` refuses it as a
        plain missing field, with none offered. With two engines solved,
        after 14g, `result show` is where the person meets it.
      - A stage made anew after an edit in the person's own editor, or by
        prep after any change, says no reason; a save's impact alone names
        the entries that differ (`workflow.md` §§ 4, 10). With 14b, which
        finds a case's stages by its point, prep's plan can name them for
        every stage it makes anew.
      - Departure from the earlier tool, not measured: a run's messages as
        one JSON record a line ([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)
        departure 2), where the earlier tool's script prints marked blocks
        into its log.

**One job per case, a sweep that keeps the mesh a loop in its solve**
([ADR 0032](../decisions/0032-one-job-per-case.md), the person, 2026-12-02)

14b. [ ] Build one job per case, with each case's loop.
    - *Cases and loops*:
      - An axis may name a `function` that returns its values. Prep and
        `project check` run it.
      - Prep forms the cases from the axes whose values change what the
        geometry or the mesh is handed. Every other axis goes into each
        case's loop. `case.json` holds the case's `point` and its `loop`.
      - Each stage kind's documents are built from what it is handed. The
        solve's identity and its input writer hold every set of its loop,
        and never the case's ID. The read's and the observe stage's
        provenance name the case's point (`identity._provenance`).
      - Every engine's plan declares `[plan.solve] loop`. Elmer's and
        NGSolve's are `femkit`, with one input for each set.
      - The solve's run is a run of sets, copied from the earlier tool's
        run of points (`jobs.md` § 5.6). `job.toml` names the `sets`. Each
        set is named by its values, and its input is in `sets/<name>/`.
        The walk over the sets writes the run's own `ended.json` and
        `checked.json`. The run shows its count. A launch again takes over
        the sets that are done, and `--cold` runs every set.
      - Each observable's function is called at each set, and the
        observable is kept over the loop's dimensions.
      - The pass-through takes the promised groups' dimensions from the
        recipe document it is handed, and no longer shares `groups.json`
        for them (14a's review).
      - The preview shows its differences by set.
      - The kept values' dimension `point` is renamed `entry`.
      - From 14h's review: what a read's or an observe stage's document
        carries that its identity holds elsewhere, or that only tunes its
        run, leaves the documents its identity holds. The provenance, the
        engine and the environment are held once, in `made_from`; the
        observe program's time limit, `programs.toml`'s `timeout`, is
        handed with the run. So an edit to femkit's time limit makes no
        observe stage anew, and no part is held twice (ADR 0036
        decision 2).
    - *The jobs*:
      - Each stage kind names its `resources` table in `stages.toml`. Its
        `job` and `batch`, and the `[jobs]` table, are withdrawn.
      - Prep writes one launch folder for each case in the engine, named by
        the case's label and the engine, and one named `geometry` for the
        study's geometries. Each is a sequence of its stages. A batch
        inside it is named by its job's name and its kind.
      - Every prep writes each job again whole, except a job that is queued
        or running. It keeps the job's launch records and logs. Each job's
        maker is the prep that last wrote it.
      - A job's resources follow the rule of `jobs.md` § 1.2. Prep checks
        `queue-differs` (M4).
      - The walk leaves out a member whose input failed (`jobs.md` § 4.2).
      - Prep's outcome and its next steps are given for each job.
      - The `resource-unstated` check at prep is withdrawn.
    - *The page*:
      - The case boxes and the geometry box are the study's jobs. Each
        shows the word for its state, and its launch.
      - The `job` context chooses a box. Its `first` is declared in
        `page.toml`. The page draws the chosen box's members from the graph
        it holds. `BoxKind`'s `job` is withdrawn (`core/view.py`).
      - One drawing shows one job. The loop and its count show on the
        solve's card. A stage of another job that the job reads is drawn
        once, at the input it feeds.
      - The Cases panel moves from Project to Runs.
    - *The person's text*:
      - `study prep`'s help (`operations.py`), the study schema's
        descriptions (`models/study.py`), and both templates' head lines
        and resource comments
        (`femkit/data/templates/*/studies/potential_distribution.toml`).
      - The manual. In its README's Words table, *case*, *job*, *batch*
        and *prep* change, and *loop*, *set* and *geometry job* are added.
        Its lines on jobs change. Chapter 1's run and its job boxes change.
        Chapter 3's axes and loop, "the meshing job", and its resources
        bullets change. Chapter 4's line on the meshing job and its Runs
        chooser change. Chapter 5 changes. Chapter 6's study becomes one
        with only loop axes. Chapter 7's case IDs are made to match `case list`,
        and the docs README's chapter 7 line with them.
      - `schema docs` is run again.
      - The code's notes that still describe three jobs change:
        `workflow/__init__.py`, `identity.py`, `operations.py`,
        `models/observables.py` and `engines/elmer/convert.py`.
    - *Tests*:
      - The Laplace demo's three sizes run as one geometry job and three
        case jobs. Each is launched and finishes, with the centre potential
        0.5 V at each.
      - A study with no axis that makes cases has one case job.
      - A loop over a definition that the physics names runs inside one
        solve on one mesh, and its observable has the loop's dimension.
      - A set that fails makes the run failed and is named. Launching
        again takes over the sets that are done.
      - An axis's values come from its `function`.
      - An observable added after a case's job ran makes prep write the job
        again. Launching it again runs only the new stage.
      - The geometry job's end offers each case's launch.
      - A second engine's prep finds the geometry made.
      - The Runs chooser is checked in Chrome end to end.

    Before slice 2, which builds on these jobs. L.

**The translation, the rest (T)**

14e. [ ] The map: § 4, T, "The map" ([ADR 0034](../decisions/0034-the-translation-is-a-map.md)).
    After 14g, whose evaluation it takes; before slice 2. L.

15. [ ] Slice 2: a component's own mesh in NGSolve, and `result compare`.
    After 14e. L.
16. [ ] Slice 3: the layered capacitor in both engines. After 15. M.
17. [ ] Slice 4: a field as a formula and as data, `charged_square`. After
    16. L.
18. [ ] Slice 5: the match and the proof. After 17. M.
18b. [ ] H: the scientific checks as hints. They run after prep, in a
    module of their own (the person, 2026-12-02). After 16. M.

**R2, the second systematic review** (§ 3): after 18, before J. M.

**After T**

19. [ ] J: jobs, the parked fixes (`run-0` among them) read again against
    T's folders. After R2. L.
20. [ ] V: the person's figures on the page, and a quick look in the page
    (a VTK server or vtk.js, measured then). After T and 21. L.
21. [ ] G's remainder: the keyboard, the templates' palette, the narrow
    screen, the page's chapter. M.
**R3, the third systematic review** (§ 3): after 19 and 20, before M4. M.

22. [ ] M4 SLURM; M8 customizations; M9 Maxwell and analysis; then **R4,
    the fourth systematic review**, before the bowtie; the bowtie; M7's
    remainder.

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
its contract; each runs in one of its study's jobs — each case's, holding
that case's stages after its geometry in one engine, its loop inside its
solve, or the study's own, holding its geometries
([ADR 0032](../decisions/0032-one-job-per-case.md)) — through `job launch`
of the launch folder prep names, the
first time never a folder alone, every run started by `job launch`, the
launch-door gate kept. Stages do not chain: each run takes what it builds
on at its launch, from the newest run of each stage it takes from, which
must be finished, or the run `--from` names, or the run another of its
inputs' run read, and records which; each job's launch is offered by its
stages' states once what it reads has finished, every job ending with that
next step, and the person makes it. `bash run.sh --dry-run` inside a folder prints what it
would run, once its environment is entered, writing nothing
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md),
[ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md),
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md),
[ADR 0027](../decisions/0027-the-translation.md)). After T,
`laplace_square`, `layered_capacitor` and `charged_square` are solved in Elmer
and in NGSolve and held to their exact answers for accuracy — the charged
square's source written as a field's formula and given again as data —
their observables computed by the template's script and kept in the one
store, one study's two engines' solves compared case by case for their
consistency, and each engine's map applied with every limitation
shown and proven on this machine; femkit fits no convergence rate
([ADR 0027](../decisions/0027-the-translation.md) decision 17).

**What the person does** (§ 2, lines 8–10 and 12; a sketch, its words settled
in the contracts). On a fresh machine every match line is `unproven`; the
person may prove the engine there first, and nothing waits on it:

```console
$ femkit formulation verify electrostatics --engine elmer    # the demos the benchmark set names, every stage of each, their jobs
$ femkit job launch ~/femkit-projects/demos/layered_capacitor/runs/potential_distribution/launch/geometry
                                                 # the study's geometry; it ends with its case's job's launch
$ femkit job launch …/layered_capacitor/runs/potential_distribution/launch/elmer   # its one case: mesh, conversion, solve, read, observe
$ femkit job launch …/demos/laplace_square/runs/potential_distribution/launch/size-0.05m-elmer   # another demo's case, each alike; once every benchmark's ended: `formulation record`
$ femkit formulation record electrostatics --engine elmer    # each value against its reference; each ability within its accuracy, proven here
$ femkit study match potential_distribution --engine elmer   # each line exact, approximated, left out or unsupported, proven or not
$ femkit study prep potential_distribution --engine elmer         # every stage and its jobs at once: the geometry's, one per case; each solve's input in the preview
$ femkit job launch …/runs/potential_distribution/launch/geometry
$ femkit job launch …/runs/potential_distribution/launch/size-0.05m-elmer   # offered once the geometry has run; each case's job alike; the last ends with `result show`
$ femkit result show --study potential_distribution --engine elmer
$ femkit case show 3f2a --study potential_distribution            # which run each stage read, and what it was prepared with
$ femkit study prep potential_distribution --engine ngsolve       # the same study, every stage in NGSolve; its jobs launched in turn
$ femkit result compare --study potential_distribution --engine elmer --engine ngsolve   # the two engines' consistency, case by case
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
`batch`, the jobs — one job per case and each case's loop by
[ADR 0032](../decisions/0032-one-job-per-case.md) (checklist item 14b) —
one prep writing every stage, the stage states with
`waiting` before a job's launch and `held_back` for every held-back stage,
recorded by prep, the stage programs in `programs.toml`, every job's
maker's next steps, the first standard form, `case show`; `models.md` §§ 2
(benchmark projects), 3 (a value varying in space, a definition's `dims`),
4.3 (easy exact benchmarks, accuracy, the charged square), 5.1–5.2
(`[observe]`, `case.run`, `takes.forms`), 6 (abilities, the match, proof,
`formulation record`'s outcome), 7 (what prep does with each line), 9 (what the input writer is handed, converted with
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
verify's record, `data/`, `held_back.json`, the person's translators, a part kind's `reads`, the third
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

**Slice 1** landed on 2026-11-29: `laplace_square` in Elmer, end to end,
its review's findings fixed (what it left: `jobs.md` § 5.5 row 5, with J). Carried
into slice 2: a prepared case's input hashes, and the build each run entered
(`models.md` § 9.4), and the monitor reading an engine's progress (`jobs.md`
§ 4.3).

**NGSolve on femkit's library** (checklist item 14g; [ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)):
`laplace_square`, then `layered_capacitor`, solved in NGSolve on femkit's
translation tables as they are today, NGSolve meshing the shared geometry
with Netgen. NGSolve's way in was measured on 2026-12-03 (ADR 0035's
context): Netgen meshing `geometry.brep` with every group carried, φ = x at
three sizes, a mesh saved and loaded with its names, and a library of
functions taking tables under a fifteen-line script.

- *The person, 2026-12-04*: the engine's script, as prepared, runs
  standalone in the engine's environment and depends on nothing of
  femkit's own process. A module it needs beyond what its folder holds
  comes through pip or conda in the engine's environment, or as a zip
  module under the scripts folder. Not yet in a contract; this step writes
  it into ADR 0035 and `models.md` § 9.1 with the code.
- *From 14a's review*, built here since this step writes the code each
  touches:
  - One helper decides from a group's dimension whether an engine's input
    puts it in a body or a boundary. Every writer, conversion and mesher
    uses it; today Elmer's parser, `elmer/convert.py` and Gmsh's meshing
    each apply the rule (`framework.md` § 5).
  - `groups.json` gains each piece's centre and measure, for the carry of
    groups onto Netgen's shapes.
  - The mesh check runs `report.held` where its mesher makes the engine's
    mesh, as `geometry.md` § 5 says; the region map's check and the
    report's are then one function over each group's elements, never the
    same rule written twice.
- *Netgen's block* (`geometry.md` § 8): `femkit/data/meshers/netgen.toml`,
  run in `ngsolve`; its program, `stages/netgen.py`, a fixed program as
  Gmsh's meshing program is, reading the recipe and the groups through the
  documents module and the geometry's `geometry.brep`, naming each piece
  by its centre and measure before Netgen's geometry is built; `size` as
  `maxh`, `order` 1, every other recipe key `unsupported` until measured;
  writing `mesh.vol`, its region map and its report, with
  `stages/report.py`, under the one mesh check.
- *NGSolve's plan, parser and rows* in its environment file, as Elmer's
  are, until the map moves them (14e): the route from the geometry, one
  block, `netgen`, and no route for a component's own mesh until slice 2,
  so the plan's `given` route becomes optional (`definitions.md` § 4.8);
  `[parser]` naming its parser and its main loop, `solve`; the closed list
  of its sections with the level each lies at, `[inputs] sections`, each
  row's `section` checked against it when the definition loads
  (`translation.md` §§ 6.2, 6.4); Elmer's list comes with the map. No `loop` key: 14b adds it
  to every plan. The plan's `merges` withdrawn: an empty route refused when
  the plan loads, at its key, and the test of an empty route turned to hold
  that refusal.
- *The case's tables* (`models.md` § 9.1): NGSolve's `write` spelling
  `tables.toml` as sections and entries, each section at the level its
  definition gives it, by the layout of those levels and the schema
  number in `solve/tables.py`, each value in its row's unit with its row's sign applied by the
  grammar, once, at prep, in the section its row names; rendered, checked,
  previewed and dry-run as every input is, each value's origin above it;
  the parameters rows keyed by section and key, so the one `used` key,
  spelled by `parsing.used`, holds for both engines; Elmer's parser and
  `parsing.py` taking it in place of their own joins. `form.Handed` gains
  the step's name and the physics part's name (`models.md` § 9.1, "the
  step"), and the engine's sections with their levels, so a solve is made
  from them through what its writer is handed (`workflow.md` § 4).
- *The solve's programs* (`models.md` § 9.1): `ngsolve/solve/main.py`, an
  entry of `programs.toml`, its modules `femkit_ngsolve.py`, `tables.py`,
  `formulations/electrostatics.py` and `reporting.py`, each an entry of
  its own with its serial (`workflow.md` § 2.1); the form's command `{python}
  ngsolve/solve/main.py tables.toml {messages}`. The solve's request names
  the main loop the engine's definition names, `[parser] solve`, among its
  `programs`, so its prepare copies it with its modules and records each
  serial in `prepared.json`, the main loop by its role in the command
  (`jobs.md` § 3). `main.py` runs the tables' steps in order, each by one
  call, inside NGSolve's task manager on the run's threads, keeping each
  step's fields by name, recording an error that ends it, reading no wall.
  `femkit_ngsolve.py`'s functions take the case, the step, the physics and
  the mesh, and report each value they set, read back from NGSolve's
  objects where those hold it, by its section and key; `mesh` applies the
  coordinates' scaling; `setting` reads one entry. A `stationary` step's
  solve uses the solver its tables name. `formulations/electrostatics.py`
  answers the one `parts` call in femkit's convention. A study holds one
  step, so the steps run once. Which thread variable NGSolve reads is
  measured here.
- *The run's messages*: `femkit/engines/reporting.py`, the one writer and
  reader of `messages.jsonl` — `start`, `step`, `iteration`, `converged`,
  `values`, `norm`, `error`, `done` — in `core.md` § 6's event-log shape,
  each line flushed, a torn last line dropped; a module of the main loop's
  entry and of every parser's; `messages.jsonl` in the catalogue of a run's
  files (`data/jobs/files.toml`), as `run.log` is (`jobs.md` § 5.1); `{messages}` handed to the solve's check, `parsing.Run` holding
  the log, the exit code and the messages; NGSolve's `status` reading them
  into the one run-status record, an `error` record its reason. Elmer's
  parser reads none. `parsing._stop`, a copy of `documents.stop`, goes.
- *The read*: the main loop exporting `nodes.npz`, its layout as
  `models.md` § 9.1 states it; NGSolve's `read`, in `postprocess`, giving
  `form/nodes` — the file and the environment measured when built; the one
  generic parser test taking NGSolve by its fixtures; `laplace_square`'s
  one `observe.py` serving both engines' solves.
- *The manual and the page*: chapter 7 showing a study run in NGSolve, its
  tables and its check's lines; every line that says NGSolve is not built
  (the manual's README, lines 20–21; chapter 1, 815–820; chapter 3,
  897–903 and 1158–1159; chapter 5, 69–71 and 378–381), and every console
  block that lists Elmer alone as the engine that can solve a study
  (chapter 5, 62–63 and 308–309; chapter 3, 1596); the page's Runs
  drawing NGSolve's stages, checked in Chrome.
- *The evaluation*: where femkit's engine-neutral layer fitted NGSolve, had
  to bend, or broke, written into the map's step (14e) when this lands.

*Acceptance.* For `laplace_square` in NGSolve: `study prep
potential_distribution --engine ngsolve` writes the shared geometry,
Netgen's block, the solve, the read and observe, each in its environment,
and `study flow --engine ngsolve` draws exactly those; the preview and
`bash run.sh --dry-run` show the tables, each value with its origin above
it; `job launch` of the meshing job, then of the solving job, then of the
observing job, as for Elmer today, each ending with its next step; every
node of every case within round-off of φ = x, and `result show` giving the
centre's 0.5 V, in an engine test beside Elmer's; `case show` giving each
of femkit's programs the solve ran, with its serial; NGSolve's report
giving every promised group's region name and its elements; an input
naming a group its mesh lacks stopped by the names check, where NGSolve
itself would have left the boundary free; each value NGSolve used printed
by the solve's check beside what was asked, none "not reported"; a study
whose component writes its own mesh refused in NGSolve, `no-input` at its
`mesh`. Then `layered_capacitor`'s potential in NGSolve within round-off of
its exact field, linear in each layer, each body's permittivity a
coefficient. The step review passes.

**The map** ([`translation.md`](../contracts/translation.md);
[ADR 0034](../decisions/0034-the-translation-is-a-map.md); checklist item
14e): the translation as the keys, each engine's map, a grammar that decides
nothing and each line's outcome, after 14g and before slice 2. It takes
14g's evaluation: what of femkit's engine-neutral layer had to bend or
broke for NGSolve is answered in the map's shape (`translation.md` § 6.2).

- *The data*:
  - `femkit/data/engines/elmer/engine.toml` and
    `formulations/electrostatics.toml`, made from Elmer's environment file's
    `[plan]`, `[parser]` and `[inputs.*]`, which leave it; the environment
    file keeps `engine` and how it is installed;
  - a row for every key at every level Elmer's routes keep, and for every
    choice, `sources.charge_density` among them, written with the note "not
    checked by a run on elmer yet" until slice 4 measures it;
  - `[defaults]` and `fixed` as data with their section and keyword, with
    `when` where they hold for one choice; the element's compound choices;
    the `femkit.*` rows — the mesh's folder, the coordinates' scaling, the
    results' folder and the output's name — with their hooks;
  - the meaning's choice carrying the frame's axis of revolution
    (`axisymmetric` about `x` or `y`), Elmer's rows for each written with
    the note until its axisymmetric frame is measured (Left by R1, below);
  - converters' `hands` become `keeps`, in level names; each mesher
    declares `keeps` and its `[recipe]` rows, `given`'s `left_out`;
  - `stages.toml`'s engine filler reads `engine.toml`.
  - From 14h's review: the graph node's `made_from`, the flowchart's
    relation, is derived from the identity's parts, each document naming
    the parts its values are read from, once the documents hold only those
    values. Today `graph.py` builds it by hand beside the identity
    (`workflow.md` § 3).
- *The loader*: the map's schema model in `definitions/`, holding the closed
  lists, and the load check of `translation.md` § 8. A value whose unit the
  key's row cannot take, and a material's dataset that is no single value
  (a row's `forms`), are outcomes of the rows, no longer refusals while the
  stages are derived (`models/inputs.py`, `handed`).
- *The grammar*: Elmer's `write` rewritten to spell the rows it is handed,
  deciding nothing. Its check of the VTU's naming moves to the load check of
  the hook that spells it.
- *The case's lines*: what the grammar is handed carries each line's row,
  level, choice, form and origin. Each note and each `left_out` comment is
  written. Until slice 5, an `unsupported` line refuses `study prep` as
  today, now with its row's reason, naming the line by its origin.
- *`defs`*: the values document in `engines/stages/documents.py`; the
  module `project.definitions` and its one binding function; the static
  reader reading whole files, the project's own modules and chains of names;
  `defs.frame` and `defs.engine`; `[inputs.definitions]`,
  `takes.definitions`, `takes.groups` and `case.engine` withdrawn; the
  templates' geometry and observables scripts rewritten to read `defs`. The
  static reader holds a geometry script's imports to what `gmsh` provides
  and its project's `[gmsh] packages`, as it holds `observe.py`'s to
  `postprocess` and `[postprocess] packages`, so `project check` finds such
  an import before any job runs.
- *Names while editing*: the one list, the page's editor offering it,
  `project stubs` and `project defs`, with their rows in `groups.toml`.
- *The contracts* ADR 0034's consequences name, the manual's chapters 3, 4,
  5 and 7, and `schema docs` run again.
- *Tests*: `translation.md` § 8's — every map loads, a changed value changes
  the input, no key that no engine reads, each checked row's run — and the
  static reader's: a length read as `defs.<name>` in a geometry script, a
  read that is no chain of names, and a stage failing at once on a read the
  reader did not find.

*Acceptance.* The Laplace and layered demos in Elmer give their exact
answers as before. A study with a `charge_density` source preps in Elmer,
its line written with the note "not checked by a run on elmer yet". Elmer's
map loads complete. A geometry script and an observables script read only
through `defs`. The step review passes.

**Slice 2 — a component's own mesh in NGSolve, and `result compare`**:
what NGSolve needs beyond 14g, and the two engines' solves of one study
compared case by case. NGSolve's plan, main loop, library, parser and
reporting module come with 14g.

- *A component's own mesh*: NGSolve's given route, `given` then the
  converter `readgmsh` (the data's `layer`, renamed, femkit's layer
  withdrawn) — its program, `ngsolve/convert.py`, reading the
  pass-through's MSH 2.2 by Netgen's `ReadGmsh` to write the report of each
  group's region names and elements, giving the solve the mesh it read,
  through its run; its check holding the report to `regions.json`. The
  main loop reads the mesh its plan gives, by the library's `mesh`.
- *Netgen's keys beyond 14g*: each recipe key's mapping onto Netgen's
  settings — local sizes, `grading`, and curving to the recipe's order 2
  by the geometry's shapes read again — measured, then written into
  NGSolve's plan. Until the match is built (slice 5), how a recipe key the
  plan approximates is shown before anything runs is settled here, never
  dropped.
- *The comparison*: `result compare --study S --engine A --engine B
  [--target]`, pairing one study's two engines' solves case by case, by the
  case's ID — both values, their difference and its relative size, each
  side's fidelity, whether it converged, truncation and mesh, a case one
  engine has not solved named; the one `--engine` field's rule for each
  command — required, or two, `same-engine` refused.
- *Prep's `observe`*: it runs neither the definitions nor an input writer,
  as `api.md` § 3 says — today it computes the definitions, or reads them
  from femkit's cache — its basis holding what the plan computed from: the
  definitions' `kept_digest`, the input writers' texts.

*Acceptance.* For a component's own mesh, the solve reading the very MSH
2.2 its conversion read, by `ReadGmsh`, and no `.vol` of it written; the
charged square's accuracy in NGSolve measured again on its own mesh of
0.1 m (`models.md` § 4.3); one observables script, reading `form/nodes`,
serving both engines' solves of one study, its values kept in the one
store with their metadata; `result compare` pairing the two engines' solves
of each case — their consistency — with `--target` as prep takes it, and
naming a case one engine has not solved.

**Slice 3 — `layered_capacitor`**: the layered capacitor, in both engines, with
what an interface, a body's material and a reading part's own translators
need. Its potential in NGSolve comes with 14g; this slice adds
the rest.

- *Materials and groups in the input*: each body's properties taken at the
  case under each engine's own translation table (`materials.md`
  § 8; ADR 0027 decision 25); a condition on an interface, written where
  the group's dimension puts it in each engine's input.
- *The person's translators and the held-back stages* (`workflow.md`
  §§ 2.4, 6): the `translator` part kind the translate kind brings, run in
  `postprocess` with the project's packages; two chains reaching one form
  refused, femkit's when they load and the person's with femkit's by
  `project check`; a chained translator running after the one it takes
  from in its case's job; an observables part's `takes.forms` found reachable at prep
  from each solve's form, `form-unreached` a warning holding back that
  part's observe stages in that engine, and an observables part with an
  error holding back its own, `part-errors`; every held-back stage
  `held_back`, its finding recorded by prep in `held_back.json`, which
  `study flow` and `case list` read, running no writer; prep's task
  `hold`; the stage's next steps its own row's.

*Acceptance.* For `layered_capacitor` in Elmer and in NGSolve: slice 1's chain;
the right interface jump and the field's energy in each layer within the
benchmark's tolerance, 1e-9, of their exact values; a person's translator chain reaching a form one of
femkit's reaches refused by `project check`; a chained translator running
after the one it takes from in its case's job; a standard form no chain reaches holding
back that part's observe stages at prep, `form-unreached`, a warning, prep
exiting 0; an observables part with an error holding back its own observe
stages, `part-errors`; every held-back stage `held_back`, never `to_prep`,
`study flow` showing it from the record with no input writer run.

**Slice 4 — the field-formula and field-data benchmarks**: the third
template, `charged_square`, in both engines.

- *A value varying in space* (`core.md` § 11.1; `models.md` §§ 3, 4.3, 6.1):
  the formula grammar beside the unit grammar, its functions in `units.toml`,
  each definition entering a case's formula with its value and its dimension;
  `Units.converted`, the one radian conversion, the tree handed with its
  operators; each engine's syntax table in its definition, and the one speller
  in `engines/form.py` — Elmer's `Variable Coordinate 1, Coordinate 2` and
  `Real MATC "…tx(0)…"`, NGSolve's `x`, `y` — each function spelled held to
  the formula's values at given points; a formulation parameter's `varying`,
  `charge_density`'s `["formula", "data"]`; the checks at the field's key;
  data — a definition's DataArray, its `dims` declared, and the person's
  netCDF file in `data/`, read by the one door for netCDF by its CF model for
  its check, their units read and their factors handed as converted values;
  the data's reference copied into the solve's folder — the study's kept
  values entering the solve's identity as the values it is handed, never
  their file's bytes, which hold their provenance — the install that
  computed them and when (`models.md` § 3; ADR 0036 decision 2);
  NGSolve's `VoxelCoefficient` on a regular grid, how the array reaches its
  script measured; Elmer's `DataToFieldSolver` measured, its point file
  rendered by the writer from the data the core read; data `approximated`, its interpolation among the
  input's parameters.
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
whose coordinates carry no length unit refused at its key; an
array off a regular grid an `unsupported` line in NGSolve.

**Slice 5 — the match and the proof** (`models.md` §§ 6–7, 11.1): for
`electrostatics` in `elmer` and `ngsolve` — the match, each engine's map
applied to each case (`translation.md` §§ 2, 5), the extension points,
the proof record's schema, `case match` and `study match`, each with the
one `--engine` field; each line said in the solve's preview and written,
but a line the engine cannot take, which holds back only the solves it
concerns, `held_back`, recorded, one warning per such line, `match-open`,
naming the line and the solves it holds back, prep exiting 0; the match's
ability digests in a solve's identity; `formulation verify --engine`,
prepping the study of each demo its benchmark set names (`demos/<name>`,
ADR 0028 decision 5), a demo missing or not current refused with `project
demos <name>` as its next step, in that engine, every stage at once, on
this machine — a `-cuda` twin proven by a benchmark study asking GPUs;
`formulation record --engine`, offered once every benchmark's observe
stages finished, holding each benchmark's observables to their exact
references within the benchmark's accuracy tolerance and writing each
ability proven, its outcome each value against its reference, its
refusals (`not-verified`, `benchmarks-unfinished`, `benchmark-changed`)
and its exit 1 where one failed; § 11.1's match columns of `case list`, in
an engine; on the workflow view of `study flow --engine`, each solve's
worst match line — never on the flowchart (`workflow.md` § 1).

From 14a's review, with the match:
- A line the engine cannot take is shown before prep: by `study match`, and
  as a fact beside `project check`'s engines that can solve each study, so
  the `study prep --engine` it offers is not refused for a reason the files
  already show. Until then prep is refused, naming the line (`models.md`
  § 7). That refusal comes after prep's machine step; with the match it
  comes before it.
- The match line gives a held-back solve its next step: the customization
  that covers it. "The map" names the line by its origin already.
- A flux condition on a face between two bodies, measured in each engine on
  a charged sheet between two plates, whose answer is exact: the rows of
  `surface_charge` and `normal_flux` on such a face checked by that run
  (`docs/science/electrostatics.md` § 3; ADR 0034 decision 10).
- The manual's example of a refused prep is an `unsupported` line a person
  meets, with its wording as femkit prints it (chapter 7).

*Acceptance.* Every line `unproven` on a fresh machine, and every solve
written all the same, its preview saying so; the `electrostatics`
benchmark set — `layered_capacitor` and the charged square's three
studies — passing in both engines, each held for accuracy against its
exact answer, never a convergence rate, and each ability recorded as
proven by `formulation record`, its outcome each value beside its
reference and tolerance; a benchmark made by the test to miss its
tolerance leaving its abilities unproven, the others recorded, exit 1; a
benchmark whose demo the person changed refused by `formulation record`,
`benchmark-changed`; the benchmarks the demos under the projects root,
`demos/<name>` (the person, 2026-11-29: one place), opened and checked as
any project, a demo out of date or changed brought back only by `project
demos <name>`'s plan, what it removes moved aside; a proof recorded
making no solve anew; a line the engine cannot take holding back only the
solves it concerns, the rest written, prep exiting 0, one `match-open`
warning per such line, naming the line and the solves it holds back; a
match line for each translation status T can reach — `exact`,
`approximated`, `unsupported`; `engine-only` comes with M8's engine-only
options — and for `proven` and `unproven`, with a proof record written by
the test; the engine tier's calculation per engine, on the input femkit
rendered from its input writer's form; each contract T reaches read
against its code by the review with nothing left differing.

**Open**, carried from the workflow's building:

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
  how NGSolve's script states the coordinates' one scaling, held to a mesh
  in the frame's unit (Elmer's, `Coordinate Scaling`, measured 2026-11-28,
  `models.md` § 9.1); Elmer's `DataToFieldSolver` run, its
  interpolation, and Elmer's own tables over one coordinate; how the array
  reaches NGSolve's tables; whether NumPy's `.npz`, read in `postprocess`,
  serves NGSolve's read, as `models.md` § 9.1 now writes it, measured with
  checklist item 14g (Elmer's read runs in `postprocess`, `workflow.md`
  § 2.4).
- **An environment change, the person's, not decided**: enabling Elmer/Ice's
  `GridDataReader`, in the source femkit builds Elmer from but not in its
  recipe, so Elmer reads a netCDF grid itself.
- **Questions for the person**, asked at T's start: whether a study's
  `[solve.<engine>]` — engine-only options, customizations,
  truncations, each one engine's — stays in the study's file, as ADR 0025
  decision 1 put it, or moves with the two layers to the translation's
  side; whether a component's own mesh is chosen by its contract alone —
  every engine's plan starting from it — as `geometry.md` § 3 now writes it, where a
  recipe's `mesher = "given"` chose it before; where a definition that is an array may
  be cited beyond a field that accepts data — a geometry's inputs, an axis
  (`models.md` § 3); the standard library's modules in `observe.py` — `os`,
  `pathlib`, `json` — which `models.md` § 5.2 does not allow, a script
  reading an engine's files by their names alone; and the formula's
  dimension rule (`core.md` § 11.1), which refuses a function of a length —
  the person's own example, `sin(pi*x)*sin(pi*y)`, is written
  `rho0 * sin(pi*x/side) * sin(pi*y/side)`, its amplitude and its length
  each a definition — confirmed with the person before it is built.
- **Netgen for NGSolve**: its meshing a block of NGSolve's plan, run in
  the `ngsolve` environment, the geometry's BREP beside `.xao`, each group
  carried onto Netgen's shapes from `groups.json` by its pieces' centre and
  measure, measured on 2026-12-03 to match one for one; its report written
  by that block (`geometry.md` § 8). Order 1 with 14g, order 2 with
  slice 2. Each engine meshes its
  own way, so whether Elmer could take Netgen's mesh is no longer asked.
- **The geometry and mesh folders, left**: the order of
  the mesh a script declares checked; a mesher's honoured keys checked
  against the recipe's (`schema check`); the `gmsh` environment
  validated again, its check programs changed, and its check's fingerprint
  covering the template files it reads (§ 7's debt on a command check's
  files); each stage program's argument order held to the roles its stage
  kind, mesher or converter declares, which it unpacks by position today;
  `mesh/view`, each mesh's copy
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
  and its outcome), `study match`, one `study prep` writing every stage and its preview of each input
  — each value's origin above it, its parameters block, a sweep's differences — the
  geometry job and each case's job launched in turn, each offered once
  what it reads finished, a loop's sets and its observables over them
  (checklist item 14b),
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
  geometry shared and each engine's meshes its own, each case's job named
  by its label (checklist item 14b); chapter 4's flowchart showing no engine on a study
  and no mesher on a recipe; `schema docs` and `web build` run again.
- **The templates**, brought along by slice 1: each recipe's `mesher` line
  and its comment removed, the studies' comment on `mesh` ("the recipe
  states the mesher that makes its mesh…") and the components' comment on
  `[outputs] mesh` ("a mesh recipe names the `given` mesher…") rewritten to
  the engine-neutral description and the contract as the one home of a
  component's own mesh, each still passing `project check`.
- **Left by R1** (2026-12-02): Elmer's `full` and `Axi Symmetric` measured
  — which coordinate Elmer takes as the radius, for axes `x` and `y` —
  their rows prepared meanwhile, marked not measured; what Elmer writes on
  several ranks measured, and whether the outputs check still finds a
  solve's declared `<name>_t0001.vtu` there; whether `Element = "n:1"` on a
  second-order mesh solves at degree 2, one unknown per mesh node, rather
  than the degree stated, measured; and what is not measured said so where
  the person reads it — the preview, `case show` — not only in a
  definition's comment (`conventions.md` § 2, "What is not measured keeps
  working").
  With slice 2: `geometry.py` read from the layout, not written in
  `stages.toml`.
- **A card's output or error, taken by the workflow** (the person,
  2026-12-02: "we just need a mechanism that will take that card's
  output/error in the workflow"): for the translation card it is each
  line's outcome by the engine's map
  ([ADR 0034](../decisions/0034-the-translation-is-a-map.md); "The map",
  above), and the workflow takes it through one mechanism, nothing above it
  judging first (`conventions.md` § 2). Its three cases: Elmer's
  `charge_density` gets its row with "The map"; a material's dataset that
  is no single value is a row's `forms`, with "The map"; and a statement on
  a group sharing a piece with another is `engine.toml`'s `[groups]` row,
  `shared`, where it is applied settled with "The map", since the fact is
  known only once the geometry is built — NGSolve giving each element one
  name, and ElmerGrid's handling of an element in two groups, neither
  measured (`models.md` § 9.1; `geometry.md` § 8).
- **The observe card** (read in the code, not run): a study no observables
  part reads still gets a read stage in its observe job (`stages.toml`'s
  `[kinds.read]`, `job = "observe"`), so its prep asks for `[observe]`
  (`graph.job_resources`, `resource-unstated`) and names `project check`,
  which asks for it only of a study a part reads (`observables.py`) and so
  finds nothing — settled by [ADR 0032](../decisions/0032-one-job-per-case.md)
  decision 9, the read asking the solve's table, built with checklist item
  14b; the observe card's output and error with its design.
- After T, not in it: importing a CAD file (`geometry.md` § 9); seeing a
  case's fields (§ 4, V).

**Acceptance.** Each slice's acceptance, in order, its tier green; and the
review of T's contracts against their code with nothing left differing.

### H — Hints: the scientific checks as suggestions, after prep

**Purpose.** The person, 2026-12-02: "all the scientific checking and
validation should be separated as an independent module (may including the
ones you have removed) such that this can be used after the task is prep
and with parameter, geometry, context are clear, then it would have enough
to actually give user some SUGGESTION/HINT, rather than DECISION. that
would be something useful and actually helpful."

H is a module of its own. It runs once a study has been prepped for an
engine and its geometry has been built, when the values, the cases and the
groups as built are all known. It reads them and gives the person hints:
things they may want to look at, and why. A hint is never a finding, a
refusal or a state. It changes no case, holds nothing back and needs no
answer. Prep, launch and the checks of the files run the same with or
without it ([ADR 0033](../decisions/0033-a-finding-is-a-fact.md)).

**Needs** T's slices 1–3: prep, the built geometry, and a body's material
and an interface in both engines' input.

**Carries:**
- *Its own package*, `femkit/hints/`, with its own contract,
  `contracts/hints.md`, written when the step starts. It sits above the
  models and the workflow. Only femkit's surfaces import it; the checks,
  prep and the jobs never do.
- *Each hint is a declared rule*, written as data: what it reads, when it
  applies, its sentence, and what the person might do. The list is closed
  and grows by declaration, never by a branch in code.
- *What it reads*, without changing anything: prep's records (the cases
  and each value in SI), the built geometry, and the materials' data as
  written. It reads the geometry with a program of its own in the `gmsh`
  environment: which bodies each face touches, and the axis of
  revolution.
- *What it never does*: anything an engine or a mesher does. It measures
  no mesh, evaluates no material at a wavelength and grades no engine's
  method (the person, 2026-12-02: "if it actually takes calculation -
  that's engine's job").
- *Where the person sees it*: its own command, run after prep, and its own
  place on the page, beside the card a hint is about. Hints are kept apart
  from the findings and never look like them. The names and words are
  settled in its contract.
- *The first hints* come from the checks that ADR 0033 removed (14a)
  (still in the tree at d699735: the places in `models/study.py`, the loss
  sign in `materials/material.py`, the classes in `models/axes.py`, the
  axis crossing in `engines/stages/check_geometry.py`) and from the
  designs it withdrew. Each is a simple comparison on what the person
  wrote or on the built geometry:
  - a condition on a group whose faces lie between two bodies, or inside
    one;
  - a material on a face;
  - an outer face that no condition names, and what the engine assumes
    there by default;
  - a body that no material fills, or a face that two conditions name;
  - a drawing that crosses its axis of revolution;
  - material data whose loss has the sign that gives energy under the
    convention the data states: the sign of a table row's imaginary part,
    or of a model parameter;
  - a mesh-size axis crossed with a physical sweep, and how many cases
    that makes;
  - a data grid that does not cover the groups its field is applied to.

**Acceptance.** For each first hint, a small project built to show it gives
that hint, with its sentence and what the person might do, and prep and
launch go exactly as they would without it. The demos as shipped give only
the hints their setup calls for. The page shows each hint beside its card,
apart from the findings, checked in Chrome. The step review passes. M.

**Open**, for the person when the step starts: which hints come first, and
whether prep's closing message names the hints command.

### J — Jobs: running the folders

**Purpose.** The stage folders T makes run as jobs on the workstation, by
the person's earlier tool's run design, copied
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)): the
jobs layer under a study's jobs, which T declares and one prep
writes — one for each case and one for the study's geometries, each
launched by the person once its stages' states offer it, stages never
chaining across jobs ([ADR 0027](../decisions/0027-the-translation.md)
decisions 2, 5; [ADR 0032](../decisions/0032-one-job-per-case.md)) —
`job prepare|launch|status|list|cancel`, batches and sequences, several
jobs sent as one submission, the run script and the monitor. Each fix the jobs layer's review wrote into
`jobs.md` is read again against the folders T made, and kept, changed or
dropped. After J, a study's geometries, meshes, solves and observables are
made through its jobs on the workstation, each job prepared, launched,
watched and cancelled there.

**What the person does** (§ 2, lines 7, 10–12; a sketch, its words settled in
the contracts):

```console
$ femkit study prep potential_distribution --engine elmer   # the cases, every stage, and the jobs that run them
$ femkit job launch ~/femkit-projects/square/runs/potential_distribution/launch/geometry
$ femkit job list                  # every job launched here, its runs' states; job cancel <id> stops one
$ femkit study flow potential_distribution --engine elmer   # each case's stages, their states and folders; the next job's launch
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
  two homes of a run's actions). And the monitor's closing `[STATUS]`
  saying the run's records as they stand, where the earlier tool's monitor
  carries its run door and asks it (`jobs.md` § 4.3).
- **A study's jobs**, as T declares them (`workflow.md` § 5): settled at
  J's start, what each job's walk does with a member whose input another
  launch folder of its own job holds, left out at its launch (`jobs.md`
  § 1.2).
  Settled by the person (2026-11-28,
  [ADR 0027](../decisions/0027-the-translation.md) decisions 2, 5): stages
  do not chain — no launch folder stores a follow-on; one prep writes
  every stage, and the person launches each job once its stages' states
  offer it; "a case's observe stages never run in its study's solve job by
  themselves" withdrawn by the person's one job per case (2026-12-02,
  [ADR 0032](../decisions/0032-one-job-per-case.md)): a case's job runs its
  observe stages after its solve and read. Settled with T (decision 2): a member a launch left out because
  its input had not finished is offered again by its launch folder's
  launch once that input finishes, never launched alone the first time.
- **Several jobs, one submission** ([ADR 0032](../decisions/0032-one-job-per-case.md)
  decision 7; `jobs.md` § 1.2): several launch folders sent as one job,
  each launched inside it in turn as it would run alone, asking what they
  ask together by `jobs.md` § 1.2's rule; its header written before any
  launch, as the earlier tool's prep writes a sequence's, refused where it
  names two queues on a machine with a scheduler; the command that writes
  it, its launch folder's place and name, and its walk, designed from the
  earlier tool's sequence of groups.
- **Left by the jobs layer**: `job launch`'s rule that `--in-sequence` and
  `--in-job` go together and with `--foreground` declared on its request and
  checked at its door with the other declared relations (`operations.paired`,
  a relation of its own beside `contradicts` and `either`), not in
  `launching` (`_flags`; `conventions.md` § 2), and each flag a refusal names written by
  `commandline.written`, never typed (`SEQUENCE_FLAGS`); the monitor inside a
  scheduler's job, tested; `Resources.wall`'s help and the templates' comment
  saying what `jobs.md` § 2 says of a wall; the person's machine record
  written again at schema 3 (`job probe --write`); the GPU query and the time
  format of the probe, the run script and the monitor each written once — the
  monitor's `now()` by `core/clock.py`, copied beside a stage's job as
  `process.py` is; `{python}` and a run file's grammar each declared once, in
  `definitions/stages.py`, read by the jobs domain's request (`jobs.md` § 2);
  the field tier's small job run through `run.sh` (`testing.md` § 1); a manual
  chapter on running a job folder — `job.toml` written by hand, with a common
  mistake; `job prepare`, `--target` and probing again; launching in the
  background and waited on; `job status`, `job list`, `job cancel`; a run's
  states and their words; the check's records and its outputs read-only; the
  monitor's log; the launch-door gate — its examples run by the basic tier,
  the manual's index and chapters 1, 3–5 pointing to it.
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
- **Unification, left**: a `--target` naming another record than the
  folder's copy, or a member's than its job's, refused whatever machine
  either is of, as `jobs.md` § 3, step 2 and the earlier tool's rule say —
  `prepare.target` and `_member_target` compare identities instead (R1,
  2026-12-01). One
  machine per subject — launch folders apart from calculation folders, run
  states declared once in `run.toml` — goes with the parked fixes. The
  environments' records stating their `schema`; one with none or another
  does not read (`core.md` § 4).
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
  name, which its control state does not read yet. Answered on 2026-12-03 (checklist item 14c): the `femkit` launcher hands
  femkit the manager the install script found, and each environment gets the
  project's packages listed under its name. Open for the person: what femkit's own
  control process, which the `femkit` command now starts clean, reads of the
  shell it was typed in — a scheduler's commands and the GPU query found on
  `PATH` for `job probe`, and the loaded modules `config init` shows beside
  its question.
- **`jobs.md` § 5.5 row 5** declared in the state table (`core.md` § 7
  letting a state offer another subject's next steps in place of its own
  actions), and with it `jobs/launch.py`'s two refusals still written by
  hand, `unready` and `regrouped`, whose next steps are another folder's.
- **Left by R1** (2026-12-01; the jobs reviewer's report): the femkit command
  lines and flag spellings the jobs domain writes by hand — the sequence's
  walk in `jobs/script.py`, `SEQUENCE_FLAGS`, `_flags`, `--from`,
  `--foreground`, `TARGET` — formed by `core/commandline.py`, and the
  monitor's flags exported by the monitor alone; states compared as text in
  `folders.py` (`newest_is`, the binding's run states) and `operations.py`
  (`_said`); whether a folder's newest run finished, asked alike by
  `folders.made_with`, `unfinished_input` and `left_waiting`, the binding's
  `newest_finished`, `launch._share` and `workflow/state.finished`, made one
  predicate of a run's facts; a queue's SLURM wall limit read by the record's own reader
  (`schedulers/slurm.py`), not `request.wall_seconds`, one wall reader per
  scheduler kind; `jobs.md` § 5.3's actions of each run state against
  `run.toml`'s; the two `_reached` (`operations.py`, `addresses.py`) made
  one; the record's memory unit stated once and the probe's kB converted by
  `core/units.py`; the magic numbers in `slurm.py`, `probe.py` and
  `script.py`; `prepare.py`'s hand override of `held` going with the table's
  order.
- **What the held state's order leaves today** (the step review of 14h's
  follow-up, 2026-12-04; verified by reading), fixed with `held` observed
  first, above. A running stage whose file was edited reads `stale`, so
  `study prep` would place it in a second job. A waiting stage whose folder
  is `held` is placed, and `prepare.allowed` refuses `held`, so `study
  prep` is refused whole while a meshing job is going. `launch.py` leaves a
  held member out on any refusal; a member edited by hand is refused, never
  left out. `folders.restate` reads the table's state with no override, so
  its refusal of a held folder fails the same way; it takes the same fix.
  A launched job whose member was prepared again since dead-ends: its
  launch calls `_apart` before it leaves out a finished member, refuses
  `prepared-apart`, and names `job prepare` of the launched job, which is
  refused `not-allowed`; a launched job's walk leaves such a member out, as
  a finished one. The `in_launch` row offers `job prepare` of its job's
  folder, which keeps the job whole, beside "prepare it again, on its own".
  Its tests take the real shape of a batch's part, and run `study prep`
  while a job is going.
- **Left by R1, its merged tree's review** (2026-12-02): `jobs.md` departing
  from the earlier tool where no line says so and why, against its own
  opening — the machine record in TOML, one consent question, `--set`
  declaring command paths alone, the run script taking no count,
  `started.json` written before the log and the traps — each stated with its
  measured reason, or the earlier design restored; ADR 0026's femkit
  evaluating the manager's shell hook itself, with no measurement or decision
  quoted for it; a run's words in three homes — `run.toml`'s `[states]`,
  `files.toml`'s `[stops]`, `jobs/runs.py` — made one, and `in_launch`,
  `held`'s twin (`jobs.md` § 5.5, `calculation.toml`), built; the launch's
  "in the background" said by the jobs domain with the launch mode; the
  monitor reading `checked.json` through `documents.read`, and `ended.json`
  given a documents shape; `core.md` § 7's `[[rules]]` rows given optional
  words and `Machine.observe` saying the rule that held, so `run.toml` words
  each piece of a failed run's evidence and `_failed` goes.
- Carried, internal: the environment file's schema apart from the
  environment it builds; this machine measured by one owner; `job probe`'s
  plan making no cache folder (§ 7).

**Acceptance.** A job prepared, launched, watched and ended on the
workstation, its monitor's log and closing record beside it; one launched
waited on, exiting 1 when its run failed; one cancelled from `job list`,
reading `failed`, *cancelled*; a killed run told from a failed one, and a run
whose process is gone written once, by `case list` as by `job status`, and
read the same from a copy of its folder; a launch cut short after its run
started never emptying it; a failed run's log kept in its folder; a
geometry job one of whose geometries failed making the others, each case
whose geometry finished launched; the
Laplace and two-material studies made through their jobs in each engine —
the geometry their cases share through its own job, each case's meshing,
solve and observables through that case's job, several cases' jobs as one
submission, each launched by the person, each ending with its next step;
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
nodes and a card moved by keyboard; a fragment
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
set by the server's configuration, not by replacing `READ_TIMEOUT`. Left
by R1: the controls of `views/Documents.tsx` on `Entry` and `Press`;
`Workspace.css`'s surfaces reduced to arrangement; `Help.css`'s own focus
look; `web.md`'s sketches
brought to the page — no geometry-made mark on the flowchart; the Runs
view's job chooser is checklist item 14b's.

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
that the engine's parser's read makes from its result file (the VTU
an Elmer solve writes, and what an NGSolve solve exports), coloured by a
quantity, turned, and cut by a plane. Interactive work on a field stays
ParaView's. It amends
[ADR 0002](../decisions/0002-paraview-visualization-boundary.md); the
decision's record is written with this step, before its code.

**What the person does** (a sketch, its words settled in the contracts):

```console
$ femkit result show --study potential_distribution --engine elmer 3f2a   # each observable, and each figure the part drew, by its file
$ femkit serve start                                      # the page: the case's figures, and its field as a surface to turn and cut
```

**Needs** T — the observe stage and each engine's parser's read — and G's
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
showing it with the case; the engine's parser's read of its result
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
**Needs** J; M2. Put to the person at its start: a case's job whose
tables name two queues is refused at prep (`queue-differs`, `workflow.md` § 7), where
the earlier tool sends each group alone — whether such a case's job is
split where its queues differ.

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
the interpolation, the models, the equivalent form and the convention, built
as functions and checked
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
energy-balance residual — and spectra, each an observable over a case's
loop, their resonance wavelength and linewidth; failed runs, and runs whose solver did not
converge, analyzable and labeled. Convergence analysis is withdrawn (the
person, 2026-11-28; [ADR 0027](../decisions/0027-the-translation.md)
decision 17): a convergence study is the person's, a study with mesh sizes
on an axis, computed in their own script, which femkit runs as any study.
After
M9: a step's `takes_from`, couplings and repeated steps (`models.md` § 4.5),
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
unknown-key refusal; unit conversion and coordinate frames; material
interpolation against fixed reference points; mesh manifests and region
maps complete; fixtures of successful, failed and truncated solver
logs, for each engine's reader of a solve's log and status;
comparison tests that tell amplitude agreement from pattern change;
each benchmark held to its exact answer within its stated tolerance;
comparisons refused across differing normalization, each side's fidelity
shown; each engine's declared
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
  show node -o` there; and, on a machine with a record, `config init`'s
  questions and plan shown and chapter 7's Elmer preview block checked —
  neither can be one of the manual's run examples.
- **M7.1 — the web server on the cluster.** `serve` on a login node's Unix
  socket through `ssh -L`, `femkit-web` made by the cluster's mamba module
  where it keeps environments (the person's run); two `start`s at the same
  instant, one refused.

### After the bowtie: M7's remainder

Sign-in with PKCE, issuer-bound allow-list entries, the round-trip cookie and
server-side sessions; TLS from files with the key's mode checked, or behind one
proxy; `--no-auth` (an upload into a project is built, F). Acceptance: the token in
no log, argument or environment of any process; no cookie in token mode; a
correct token served while a thousand wrong ones are in flight; `--no-auth` on
a socket, or with `web.trust_proxy`, refused; a sign-in configuration without
an allow-list refused, a removed account's session ended at once by one edit
of `config.toml`; the CSP holding on a headless load of the built page; a
connection from another account on a socket refused (`SO_PEERCRED`); no other
program able to take the address while a child respawns; a runtime folder
others can enter, or under a folder others can write, refused;
`SECURITY.md` saying what femkit then stores — the token, the session key, a
provider's client secret — where, and that a browser extension with access to
the page can act as the person.

## 5. Questions for the person

Each step's questions are asked when it starts; those of the workflow and
its execution were answered on 2026-11-25, 2026-11-26 and 2026-11-27 (ADRs
0016–0022 and 0025), the road's order on 2026-11-28 (§ 4), and the
translation's questions that day — each engine meshing by its own plan,
stages that do not chain, a value varying in space a formula or data
([ADR 0027](../decisions/0027-the-translation.md)). The questions R1's
answers and their step reviews left, with the launcher's manager and the
environment that receives a project's packages, were answered on
2026-12-03; their work is checklist item 14c. Open: what T's start settles
and the questions under T, and J's, under J.

## 6. Decisions not yet in a contract

The register of decisions in force is [`../design.md`](../design.md)'s
settled choices, each line naming the ADR or contract that states it. One
is waiting:

- **Seeing a case's fields** (the person, 2026-11-28): the person's own
  figures, drawn by their `observe.py` with matplotlib in `postprocess`,
  declared outputs shown on the page with the case; and a quick look in the
  page, vtk.js drawing a surface the engine's parser's read makes from the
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

- **The script's own mesh is checked twice** (14a's review): the geometry's
  check finds each promised group in it, and the mesh check finds them again
  after the pass-through copies it unchanged; a group's elements are counted
  in three programs (`check_geometry.py`, `pass_mesh.py`, `mesh.py`). One
  owner, one count.
- **Two keys named like the translation's words** (ADR 0034's review):
  a formulation's and a dispersion file's `section`, which points to the
  science document's section, becomes `science`, so `section` means an
  engine input's section alone; an environment file's `[[sources]]`, its
  pinned archives, becomes `[[archives]]`, so `sources` means a physics'
  sources alone. With "The map" (§ 4, T), whose files are written beside
  them.
- **A part reference's `a|b` alternatives have no shipped user** since the
  places went (ADR 0033): `core.md`'s grammar and its readers in
  `models/graph.py`, `models/parts.py` and `projects/door.py` keep them, and
  `parts.py` repeats `door._kinds_of`. Removed, or kept by one helper, when
  next touched.

- **The jobs domain's catalogue of files lists three of femkit's programs**
  as rows of its own (14h's review): `monitor.py`, `documents.py` and
  `process.py`, each `copied`, beside `programs.toml`'s `every_run` and
  `beside` marks, which already say every run holds them. Since 14h, each
  folder's `prepared.json` names its copies by `copied`, and a launch copies
  those. The rows go, and the catalogue keeps the files femkit writes, when
  14g next touches the copies. With them, what `job launch` copies into a
  run has one home: `launch.opening` builds its own list, while the
  catalogue's `copied` flag is read only by `folders.own_files`.
- **Two tests replace a name of femkit's** (the step review of 14h's
  follow-up): `test_workflow.py` counts the input writer's calls by
  replacing `parser.write`, and breaks the graph by replacing
  `graph.derive` (testing.md § 2.1). Each tells what it checks by what it
  can observe instead — the files written, the `open` audit the kit counts,
  a broken definition through the test's own context — when next touched.
- **What a run left is listed even when its request does not read** (14h's
  review): `folders.own_files` then cannot tell its inputs, lists them as
  files the run left, and says nothing (`except DefinitionError: pass`,
  conventions § 3: "never a default chosen silently"). `job status` says
  instead that the run's `job.toml` does not read, when J next touches
  `job status`.
- **`schema docs` renders a state machine's table schema**, not each machine
  (`core.md` § 7), so a machine's declaration and its contract can drift.
- **The runner's "never twice on the same code" holds within one checkout
  only**: a tier run in a worktree and the same tree landed in the person's
  tree read as different checkouts (`testing.md` § 4, rule 3). Kept by
  practice — the landing shown by an empty diff, never a second run — until a
  record shared by the repository's worktrees is worth building.
- **A chapter of the manual is spelled by its file's name wherever it is
  linked**: each module's `*_SECTION` constants, a verb's `manual`, a part
  kind's chapter. A test holds each to a chapter and section the manual has,
  so none goes stale unseen, but renaming a chapter edits every one; the
  manual's chapters declared once, each by a name of its own, would make it
  one edit.
- **A JSON text that is no file is read and formed in several ways**:
  `persist.json_value` reads one (a page's schemas, an upload's request),
  while `core/view.py`, `core/eventlog.py`, `core/locks.py`, the server's
  and the supervisor's arguments and `app.py`'s request body (flask's
  `get_json`) parse or form their own; the page's bundle keeps its order, so
  `json_text`, which sorts keys, cannot form it. One reader and one writer,
  an ordered one beside the sorted, and a row in `framework.md` § 5.
- **`project new` without `--from` is refused by hand** (`projects/operations.py`,
  `no-source`, `--from` typed), its field optional, where the door's
  refusal of a missing field already offers one request for each of a
  field's `choices` (`projects.md` § 7).
- **A refusal's message types a flag by hand** in several domains —
  `projects/operations.py` (`--from`, `--with-runs`), `projects/location.py`
  (`--project`), `models/requests.py` (`--engine`) — beside the one mapping
  that writes it, `commandline.written`.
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
  libraries, so it finds the Laplace
  template beside femkit's data, and hands the script the template's side,
  1 m, and the mesher's format as numbers of its own, rather than through the
  definitions' loader and the unit table: a test's own definitions do not
  reach it, a change of the template's side or the mesher's format is not
  followed, and the check's fingerprint misses the template's files. Until a
  check placeholder carries a file the control process writes before the
  check runs, a basic test holds the check's documents and its calls to the
  stage programs against theirs. With T's slice 2, whose NGSolve checks meet
  the same need.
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
- **A domain's own defect type**: `models/inputs.py`'s `Defect`, raised by
  `workflow/operations.py` too, where `core.md` § 9 makes any exception that
  is not a refusal a defect.
- **`registry.py` and `reference.py` import each other**; six function-level
  imports in `reference.py` work around it.
- **`framework.md`'s package tree repeats build status**, which this plan
  holds.
- **The field tier, left by R1**: conda's settings guards (`subdir`,
  `subdirs`, `migrated_*`, `override_channels_enabled`) measured, with item
  2c, which keeps them in Python alone; the opt-in `pip install --isolated --no-cache-dir` measured through each
  manager kind's `run`, writing nothing into `~/.cache/pip`.
- **Two rules no test reaches through femkit's own doors**: `web build`
  recording an empty `node --version` as not measured (no build runs in a
  tier), and the configuration checks catching only a file that does not load
  (no door makes `settings.load` fail otherwise); each gets its test when a
  door reaches it.
- **A written file's head has two homes**, left by R1's answers' step
  review (2026-12-02): the theme templates' prose `config init` writes is
  read from the command line's own declaration (`commandline.toml`,
  `[templates]`), which holds only the command line's words, while an
  imported material's head is written in `materials/importer.py`; one home
  for the prose a file femkit writes opens with, beside its own kind's
  declaration, and one writer of it.
- **Which node heads a graph is said twice**: the command line's tables are
  headed by the project's own part (`GraphResult.heads`, the layout's
  project kind), the page's banner by the part kind `page.toml`'s
  `[canvas] listed` names; one fact the page and the command line both read,
  settled with G's canvas.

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
  gap; mesh growth; solver tolerance and iteration limits.
- **Observables:** the complex field and its amplitude enhancement at the gap
  center; the gap-volume means of amplitude and intensity enhancement and of
  the |E/E₀|⁴ proxy; field profiles along the main axis and through the gap
  normal; samples on explicitly defined vertical center planes; the power
  absorbed in each metal body and the leakage region. A point maximum may be
  reported as a diagnostic, never as the only convergence criterion. Each is
  an observable of an observables part reading the studies; a profile or a
  plane's samples an array over the case's own dimensions, with their
  coordinates (`models.md` § 3). The resonance wavelength and linewidth are
  an analysis of a spectrum, an observable over its case's loop
  (`models.md` §§ 10.1, 10.2), never computed set by set.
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
