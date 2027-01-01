# femkit plan

**Role:** plan
**Status:** current
**Authority:** open work only, its order and its acceptance; `docs/contracts/`
governs the code, and this plan never overrides a contract

## 1. Goal and where femkit stands

**Goal.** What femkit is for is [`../design.md`](../design.md)'s first
section: showing a finite-element calculation as a workflow, and designing
and tuning one. This plan's end is the plasmonic bowtie
nanogap studied on a cluster: described once, solved by Elmer and by NGSolve,
each engine's accuracy validated on easy exact problems, and the two engines'
consistency shown, before any physical study (§ 4, the bowtie; its data,
§ 8).

**The person's model.** The person writes every part of a project — its
definitions, geometry script, materials, physics, mesh recipe, studies,
the translators that turn one standard form into another, and observables
with their script — in their own editor, and femkit changes none
of it. femkit starts
them from one set of project templates, checks what they wrote, and says
exactly what is wrong and what would be right. Then it turns the project into calculations:
geometry, mesh and solve, each run from a folder the person can open, the
solve in the engine chosen when the study is solved — no file names one;
then each case's observables, computed by the person's script from its
solution, and compared across cases and engines
([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)).

**Where it stands.** A project is written, checked and turned into cases.
A study is prepped, for Elmer or for NGSolve, into every stage folder its
cases need: the shared geometry; the engine's meshing, Gmsh's then
ElmerGrid's conversion for Elmer, Netgen's for NGSolve; the solve, its
input rendered from femkit's conventions with each value's origin above its
line, and checked; the read into a standard form; the person's output
translators, each turning one standard form into another; and the
person's observe stage. These run as the study's jobs, the geometry job
and one job for each case, each ending with the next.
`laplace_square` and `layered_capacitor` each solve to its exact field in
both engines
([ADR 0027](../decisions/0027-the-translation.md),
[ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)).
One home holds femkit's files; the demos, managing projects, the person's
theme and the developer tools are built (ADRs 0028, 0029 and 0031). A stage is made
from what it depends on alone
([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).
The design layer stands apart from the run layer, a stage's record holding
nothing of where it runs
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)).
Each engine has its map of the keys the person writes, each line's outcome
kept in its solve's record, a solve its engine cannot take held back alone,
and every script of the person's reads through `defs`
([ADR 0034](../decisions/0034-the-translation-is-a-map.md)). A component's
own mesh runs in NGSolve, a geometry at order 2 runs there curved, and
`result compare` sets two engines' solves of a study side by side, case by
case. NGSolve runs a case's loop itself, every set in one engine run, each
set solved into its own folder with its own record. A solve's monitor
records where it is in its engine's own terms, which `job status` and
`case show` show. Every tool option is a
setting the person makes, handed to the tool as written
([`mesh.md`](../contracts/mesh.md), [`translation.md`](../contracts/translation.md)).
An environment's GPU build is a member
of its family, chosen once for a job by what the job asks. The validation
card is designed, not built
([ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)).

What is built is said in each contract, section by section; what is not
built is said there too, pointing to the step of § 4 that builds it. What
comes next is § 4's "Now, in order".

## 2. The person's workflow

The whole way through, each line with the step of § 4 that builds it. The
chain behind it, each step with its layer and its owner, is
[`../contracts/framework.md`](../contracts/framework.md) § 7.

| # | the person | femkit | built by |
|---|---|---|---|
| 1 | `bash scripts/install-env.sh bootstrap` | builds and proves the control environment and the default ones ([`envs.md`](../contracts/envs.md) § 3.1), writes the machine record; `doctor` says ready | built; the cluster runs, M1 |
| 2 | `config init`, when bootstrap left the projects root unset | asks for the projects root, and sets it | built |
| 3 | `project demos`, to see the examples work first; `project new bowtie --from laplace_square`, a template, or `--from` a project of theirs | places the demos under `demos/`, an out-of-date one replaced, the person's own files moved aside; copies a template or project whole, never over an existing project; on a new root, seeds the global material library | built |
| 4 | writes each part as text — in their own editor, or the page's when the project is remote — the manual beside them: a study, naming no engine, with a validation card where they want femkit to report what the tools made; an observables part — `observables.toml` and `observe.py` — naming the studies it reads; `material import` brings a refractiveindex.info file in as a new material | each key of a template carries its help as its schema states it, the file's head naming the manual's chapter once | built; the validation card, H |
| 5 | `project check` | each finding names the file, the key, what is wrong and what would be right; the first error is the next step; a finding is a fact about the files — something missing, a name pointing at nothing, a wrong form — never a judgement of the geometry or the physics | built, the same in the page with its text editor; the templates to copy there, G |
| 6 | `study prep --dry-run`, then `study prep`, with `--engine` to choose the engine that solves; `case list` | plans the study whole — every value, one case per point of the axes that make cases, each with its loop, its stages, each job's fit — and writes nothing if any of it is refused; refused while an error stands on the study, a part it uses, an observables part that reads it or a translator of the project's that serves it, or while an observables part does not load | built |
| 7 | `job launch` on what prep wrote, or `bash job.sh` in a job's folder, with no femkit installed; `job list`, `job status`, `job cancel`; `study flow` | each case's geometry and mesh stages — the geometry in the study's own job, each mesh in its case's — with `--engine`, the engine's own route for the mesh — its meshing and any conversion, each in its environment — its report giving each group's regions as the engine names them; runs the geometry script in the `gmsh` environment and checks the promised groups; meshes in each mesher's environment — or passes the script's own mesh through — and checks each group; keeps every result to be looked at, with the line that opens it | built on a workstation, for Elmer and NGSolve, NGSolve's from a component's own mesh too; its review's fixes J; the page's workflow view, G |
| 8 | `study match STUDY --engine E` | says for each element whether the chosen engine's map writes it, or why the engine lacks it. A line the engine lacks holds back only the solves it concerns, already at `study prep`; every written line is shown in the solve's preview | `study match`, T's slice 5; the hold at prep and each stage's outcomes in `case show` and on its card, built |
| 9 | when the person wants an engine proven on this machine: `formulation verify --engine E`, the benchmark jobs launched, then `formulation record --engine E` | preps the studies of the demos the benchmark set names (`demos/<name>`, the one place the examples stand; a demo out of date or changed replaced first through its plan, on the person's yes) in that engine, every stage at once, on this machine; each job ends with the next, the last with `formulation record`, which records each row of the engine's map whose easy exact benchmarks the engine reproduced within their accuracy tolerance | T (electrostatics), M9 (Maxwell) |
| 10 | nothing more to prep: line 6's `study prep --engine E` wrote every stage; `job launch` of the geometry job, then of each case's job, each offered by its stages' states once what it reads has finished, every job ending with that next step ([ADR 0032](../decisions/0032-one-job-per-case.md)) | with each case's meshing, each case's solve stage in that engine, running its loop — its input the form its engine's input writer returns, naming each group, rendered by femkit with its provenance, shown in the preview and checked against femkit's own list before anything is written, its `stage.json` and `job.toml` — the read of its results, a translate stage for each translator of the project's that the parts reading the study need, and an observe stage for each case and each observables part that reads the study, each in its case's job | built for Elmer and NGSolve, one job per case; the jobs layer under them, J |
| 11 | `job launch\|status\|cancel` through SLURM | submits, watches, cancels what prep wrote | M4; built on a workstation (line 7) |
| 12 | `job launch` of each case's job (line 10); `result show S --engine E`, `result compare S --engine A --engine B`; `case show` | each case's observables, computed by the person's functions from its solution, in femkit's `toolbox` environment, after its solve, launched by the person; adding one runs its observe stage again, never the solve; each observable shown as a number, a complex number or an array; a comparison — the two engines' consistency; which run each stage read and what it was prepared with, in words; where the study's validation card is on, each validation's notices, for information alone | `result show`, `case show` and `result compare` built; the jobs layer, J; the notices, H |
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
  code last (§ 1); a change to an established design is proposed and agreed
  before it is written, and one where none is established is created and read
  by the person before it lands; a measured defect is fixed directly.
- **Discipline:** declarations, not branches; one fact, one home; the core is
  the only way to write a file, start a process or take a lock (§ 2, § 3).
- **Tests:** written from the contract and seen to fail with the rule broken,
  before the implementation ([`../contracts/testing.md`](../contracts/testing.md)
  § 3); the basic tier after every step, the field tier where the change
  reaches it.
- **The person decides**: environment changes, cluster runs, commits and pushes,
  and changes to an established design (`conventions.md` §§ 1, 6). A changed
  definition is solved whole, every GPU environment included, before it is
  pushed. A note is a lead, never evidence.
- **In series**: a step's contract first where it changes (a framework
  created where none is established is read before it lands), its test
  design, one builder in its own worktree, one review at its end; long checks
  run in the background (`conventions.md` § 6).

**Reviews** are `conventions.md` § 1, step 7's. The systematic review is
held at **R3**, after J and V (before M4), which reads the rest of T with
them, and at **R4**, before the bowtie. Each is an item of the
checklist.

## 4. The road

T, the translation, is under way on the bowtie's path: its slices 1 to 3
are built. H, validation, comes next; J, the jobs that run what T makes,
follows T; G runs beside them, and V, seeing a case's fields, follows T
and G. The checklist below orders every open item.
The translation comes first (the person, 2026-11-28): how a study's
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
    T --> H["H · validation: notices<br/>beside your workflow"]
    M9 --> B["the bowtie"]
    B --> R7["M7's remainder:<br/>sign-in, TLS"]
```

### Now, in order

The one list of what comes next. Updated at every step:
an item done is struck from it the moment it lands; an item that waits names
what it waits for. Each item's design stands in its entry below.

1. [ ] **16b**, the documents and the notes in code held to their rules;
   then **18b**, H, and **17**, slice 4; then **18**, slice 5; **18c**, the
   science checks; **18d**, axisymmetric electrostatics.
2. [ ] **19 J, 20 V, 21 G's remainder** (2 and 2b with it), then **R3**
   with 14m's drift.
3. [ ] **22 M4**, M8, M9, R4, the bowtie.

### The checklist (the person, 2026-11-29: "a reasonable itemized checklist to finish in the logical priority and complexity and dependency")

In order. An item starts once each item it rests on is done; items in one
group with nothing between them run side by side. Size is relative
complexity: S small, M medium, L large. "Waits" names an answer the person
has not given yet; such an item is built only after it.

**Left from F**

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

**The drift left by the read path's steps**

14m. [ ] The drift 14i's review found, cleared in one batch at the next
    milestone review. Each breaks a written rule's letter, and none changes
    an answer today:
    - One-line JSON written and read by hand beside `persist.json_text` and
      `json_value`: the event log, the lock's line, the supervisor's
      arguments, a request's copy in `actions`, a kept definition's axes.
    - Joins and words written by hand in tables' cells, beside the message
      renderer's one joiner (`core.md` § 12): prep's table (`to write`,
      `now`, `before`), `case show`'s cells, the run's read words in
      `jobs/flow.py`.
    - Three controls with one icon and close words: the editor's Reload,
      a view's Refresh, and Reload the page (README § 3.2 T4).
    - Second readers beside the opened run folder: `runs_going` reading a
      run's records itself, `job launch`'s basis listing runs itself.
    - `schema docs`' `observe` computing the texts it would write
      (`femkit/reference.py`, `_stale` → `generated`), where `study prep`'s
      reads facts and computes nothing (framework.md § 5).
    - The engine a command was asked, held on a run folder the context
      shares: the first caller's wins.
    - Repeated reads in one request: a demo's facts walking its files again
      beside the opened project; a save's other side listing `cases/` again.
    - A card's values by two writers: a definition's plain (`definitions.shown`),
      an object's set apart by the message renderer.
    - `models/graph.py` `_varied` naming the object types `axis` and
      `together` (framework.md § 6).
    - The one test of a job going, `runs.job_going`, an ordered list of
      rules, the first that holds answering, coded by hand where a declared
      table belongs (framework.md § 1, rule 7; core.md § 7); 14r added to
      its rule 4.
    - The words design.md's glossary replaced, still in the code and its
      files' keys: `shares`, `placed`, `through` for "takes from, linked"
      in the request's keys, and `placed` again in `jobs.writing.Placed`;
      `outcome` for a run's result in `status.json`; `handed` for what a
      converter keeps (`geometry.steps.handed`); "structure"
      and "the description's graph" for the design layer.
    - The ADRs' status lines still naming checklist item 14b as not built
      (0016, 0022, 0025, 0027, 0032, 0035, 0036), each read against what
      ADR 0037 says is built; ADR 0036's saying the observe document holds
      its runner's time limit, which it does not.
    - From 14e's close:
      - the handle kinds spelled twice: `layout.toml`'s `[defs.given]`,
        and literals in `models/inputs.py` (`"material"`, `"group"`) and
        `models/defs.py` (`BY_GROUP`, `"group"`);
      - the values document's "first set" rule spelled twice:
        `programs/runners/project/definitions.py` and
        `programs/runners/drawing.py`;
      - `job.sh`'s sentences for each stage written in `jobs/script.py`,
        the held-back one among them, beside `jobs/files.toml`'s table of
        words;
      - `models/operations.py` joining `project defs`' "read by" cell
        with `", ".join`, beside the message renderer's one joiner;
      - `tests/basic/test_translation.py` branching on an engine's name
        (`if engine == "ngsolve"`).
      - `study prep`'s `no-single-value` refusal offering `project check` as its
        one next step, which cannot see it: a value with no single number
        is a fact of a case, which prep alone computes
        (`workflow/identity.py`, `handed_whole`).
    - Results whose fields hold values written as text, where `api.md`
      § 2.3 holds data: prep's values (`PrepValue.at` and `.values`), the
      point of prep's case rows, of `case list`'s (`CaseRow.point`) and of
      `case show`'s, and a run's result in `case show`
      (`ShownRun.outcome`).
    - The page joining a port's names itself (`Graph.tsx`, `Inspector.tsx`,
      `page.toml`'s `says.and`), beside the message renderer's one joiner,
      older than 14v.
    - Other operations' stale refusals naming their basis's keys, which for
      `project save` (`files`) and `env install` are no file: their facts
      keyed by the file or the subject each is about, as `study prep`'s are
      (api.md § 3).
    - Tests quoting a contract sentence the contracts no longer hold word
      for word: 143 of the 727 quoted, counted 2026-12-18, most reworded in
      the plain-English rewrites; each quote brought to its contract's
      words, or the test to the rule that replaced it (the person,
      2026-12-19: no audit of its own, the quotes on this list).
    - From slice 2's step 4b: the stage programs reading their arguments
      two ways, `programs/stages/check_report.py` and `check_mesh.py` by
      `argparse`, the others by counting `sys.argv`.
    - From slice 2's step 9: a document printed on standard output spelled
      in two programs, the opener's install and a check program's outputs
      each by their own lines, where one way belongs in the documents
      module, beside `write`; the monitor's closing words spelled twice,
      the documents module's `CLOSED`, which the run door reads, and the
      monitor's own line that writes it, where the monitor writing
      `CLOSED` is the one home.
    - From slice 2's close: a solver phase still called a step in the code
      and its files' keys, the run's messages' `step(name)`
      (translation.md § 12.4) and the run-status record's `steps`, where
      the glossary keeps "step" for a study's physics step.
    - From the environment's rename to `toolbox`: the environments a
      Laplace study in Elmer runs in, written four times in the tests
      (`SOLVING` in `test_api.py`, `ENVIRONMENTS` in `test_jobs.py`,
      `SOLVED` in `test_workflow.py`, `STAGED` in
      `test_prep_definitions.py`), where `testing.md` § 3 keeps each
      fixture more than one file uses in `tests/kit.py`; and the engine
      tests that run a read, translate or observe stage's program naming
      its environment (`test_ngsolve_solve.py`'s NGSolve read,
      `test_person.py`'s observe and translate runners), where
      `test_elmer.py` takes it from the run layer's table.
    - From `jobs.md` § 4's rewrite, names with no user in the run layer:
      - the catalogue's stop `dry-run-elsewhere`, which no script says;
      - the run script's block 9 exporting a wall its stage's request
        states (`jobs/script.py`, `variables`), where a stage's request
        states its counts alone (`jobs.md` § 2).
    S.

**The documents and the notes in code, held to their rules**

16b. [ ] Every document held to `docs/README.md` §§ 2–3, above all D4, D5
    and E1, one document at a time. Where a rewrite takes out the person's
    words, a decision whose reason no ADR records gets it in an ADR. These
    are known:
    - an error in a reading part or in a project's translator refusing
      prep, with a form no chain of translators reaches being an error
      (`workflow.md` §§ 2.4, 6);
    - the name `toolbox` (`envs.md` § 3.1);
    - the generated pages named and marked as generated, so that they do not
      mislead (`definitions.md` § 2.3);
    - `config.toml` holding femkit's own behaviours alone, never a value a
      project, a study or a job needs (`config.md` § 3.1);
    - the environments' own decisions:
      - a changed recipe rebuilding the environment (`envs.md` § 2.1);
      - pip installing an opt-in record and a project's pip package
        (`envs.md` § 3.2);
      - a GPU environment made from its plain environment's file
        (`envs.md` § 3.5);
      - the development tools opt-in, Playwright by pip, and
        `env bootstrap --with-dev-tools` installing every environment that
        declares some (`envs.md` § 3.7);
      - an install's plan naming the opt-in items it leaves out
        (`envs.md` § 3.7);
      - one door: every process started clean, through one framework
        (`envs.md` § 5);
      - the manager keeping what it manages while the recipe decides, and
        the person's pip and npm settings set aside (`envs.md` § 5.3);
      - no entry lines where the `femkit` command is on the path
        (`envs.md` § 7.3);
      - the shell setting up the frame, and Python doing the rest
        (`envs.md` § 8); ADR 0028 decision 1 quotes the person's words
        only for the home's rule;
      - the manager asked for even when only one is found
        (`envs.md` § 8.1);
    - the materials' own decisions:
      - a property in a body the physics holds is unspecified, and asking
        for it gives nothing, never an error (`materials.md` § 6);
      - two materials giving one body piece two values stopped before the
        engine, as two values that fix the unknown are (`materials.md` § 6;
        `geometry.md` § 5.1);
    - the geometry's own decision: groups that share a piece handled by
      one fact, one declaration and two checks, each with one home
      (`geometry.md` § 5.1);
    - the models' own decisions:
      - the store's one lock around the netCDF-C library, in a process
        with several threads, the crash it guards against not measured
        (`models.md` § 3.3). ADR 0025 decision 6 holds the lock, without
        its reason;
      - a formulation cut into a family and a step kind (`models.md` § 4),
        amending ADR 0008's scope, which makes eigenproblems and coupled
        problems formulations of their own;
      - a step of one physics naming it by one name, while femkit holds a
        step's physics as a list (`models.md` § 5.1);
      - one dimension, one set of coordinates and one unit in an
        observables part (`models.md` § 5.2);
      - a command on a whole project named `project …`, whichever package
        declares it (`models.md` § 11.1);
    - the translation's own decisions:
      - every property's `body` row of a map stating its placeholder always,
        ready before any study needs it (`translation.md` § 6.2);
      - a parser's reading of its run is one pass, `progress`, which its
        status ends and the monitor runs, so the monitor has no reader of
        its own (`translation.md` § 13.3);
    - the workflow's own decisions:
      - the stage folders no current case uses, and the job folders that
        hold no stage the study still makes, listed, and femkit removing
        none (`workflow.md` § 4);
      - another engine's run ending between a plan and its apply making no
        apply stale (`workflow.md` § 7);
    - the run layer's own decisions:
      - a run folder found, on the machine it was prepared for, by that
        machine's identity, whatever its record is named there, so a study
        prepared for a cluster and copied there is that cluster's run
        folder, and no second one is made (`jobs.md` § 1);
      - newer femkit code reaching a finished stage only when the person
        asks: prep refreshes its programs, and they run only once its job
        is launched with `--cold` (`jobs.md` § 3);
      - every command given its environment's own `python` by `{python}`,
        never a `python` found on `PATH`, where a site's `python` can stay
        first after an activation (`jobs.md` § 2);
      - a `PIPE` from a run's tee handled, never ignored from the run's
        start, so the command inherits no ignored signal (`jobs.md` § 4,
        block 4);
      - every run told its job's wall in seconds, `FEMKIT_WALL_S`, counted
        from `FEMKIT_JOB_STARTED` (`jobs.md` § 4, block 9);
      - where a solve is, and the wall's warning, read by every reader from
        the monitor's record, `progress.json`, never by a reader of the
        run's log of its own (`jobs.md` § 4.3);
      - a job's start on another host, which cannot be asked from here,
        holding what a job going holds until its start plus its stated wall
        has passed, and ended on every host after that moment: a start
        killed outright, which writes no end of its own, never holds its
        folder for ever, and a prep or a rename on another node waits for
        it as long as it may run by that wall (`jobs.md` § 5.1, rule 4);
      - the sets of a run of sets taking nothing from each other, so the
        run goes past a set short of done to the next one, and no set waits
        on another (`jobs.md` § 5.6);
    - the page's own decisions:
      - a stage's card having one connector a side at most, where every
        file it takes or gives meets, and one curve joining two stages,
        however many files flow between them (`web.md` § 2.2);
      - a stage's port having no words and no row, so a stage's card holds
        its words alone (`web.md` § 2.2);
      - Runs' next step standing after the choosers it acts on
        (`web.md` § 2.2);
      - the engine and the job standing in the Runs header alone, no card
        saying either (`web.md` § 2.2);
      - the pointer passing over a card or a wire lighting nothing
        (`web.md` § 2.2).

    Each ADR's list of what it amends and its status agree with the other
    ADRs' statuses, both ways.

    With it, every note in code is held to `conventions.md` § 3. Two kinds
    are known to fall short.

    The first kind is notes that state a tool's behaviour without the
    tool's version. Among them:
    - the `killed` notes of `elmer.toml` and `ngsolve.toml`, GCC's and
      NVCC's words, which `envs.md` § 2.3 quotes too, and
      `test_bootstrap.py`'s `NVCC_KILLED`;
    - the `killed` field's description and notes in
      `definitions/models.py`;
    - `elmer/parser.py`'s module note;
    - `definitions/meshers.py`'s `keeps_shared`, and the converters
      `elmergrid.toml` and `readgmsh.toml`;
    - `stages/carry.py`;
    - `programs.toml`'s timing of a definitions run.

    The second is notes loose about what their code reads. Among them:
    - `meshers/given.toml`'s "the geometry's groups": the pass-through maps
      the promised groups its recipe document hands it, never the
      geometry's `groups.json`;
    - the description of `by_role` in `definitions/stages.py`, which names
      the read and the observe kinds, where the translate kind is so too;
    - the note of `mesh_route` in `definitions/engines.py`, which calls it
      the one reader of a route, where `composed`, the graph and `study
      prep` read its solve table, and the load checks `routed`, `keeps` and
      `_tools_routed` its mesh routes, themselves.
    M.

**The translation, the rest (T)**

17. [ ] Slice 4: a field as a formula and as data, `charged_square`. L.
18. [ ] Slice 5: the match and the proof. A proof is checked by kind, but a
    map's rows are per level and choice: so a benchmark's `exercises` names
    a kind's level, or its choice, where the kind has rows at more than
    one. The square whose right half is held at 1 V, φ = 2x in its left
    half (14e, step 4b), joins the electrostatics benchmark set, so
    `potential`'s row on a body can be proven. After 17. M.
18b. [ ] H: the validation card, a study's `[validation]`, whose
    validations run beside the stages they look at and report notices, for
    information alone (`contracts/validation.md`, ADR 0038; the person,
    2026-12-22). The first: `mesh-sizes`. M.
18c. [ ] The science checks, last: each engine's accuracy on exact answers,
    and Elmer against NGSolve. Every accuracy assertion and tolerance of
    14b, 14e, the slices and the engine tier is this item's; each keeps its
    runs, as proof that the chain works — prep, launch, check, read:
    - 14b: the Laplace demo's centre potential, 0.5 V, in each of its three
      case jobs;
    - 14e: the Laplace and layered demos giving their exact answers in
      Elmer, and in NGSolve through femkit's program package;
    - the engine tier's φ = x assertion, every node's potential held to its
      exact value (`tests/engine/test_calculations.py`), which moves here
      from that tier's test;
    - 14e step 4b: the held run, the layered capacitor's slab with its
      right layer a body held at 1 V, every node within `ROUND_OFF` of
      φ = min(2x, 1) in each engine (`tests/engine/test_calculations.py`);
    - slice 2: the Laplace square's loop over its bias, on one mesh, each
      set's potential within round-off of φ = bias · x at every node, its
      centre 0.5 V per volt of bias, in each engine
      (`tests/engine/test_calculations.py`);
    - slice 3: `layered_capacitor`'s interface jump and the field's energy
      in each layer within the benchmark's tolerance, 1e-9, of their exact
      values, in both engines;
    - slice 4: `charged_square`'s `formula` study within 3e-2 of its exact
      potential at both points, as measured, in NGSolve on Netgen's own
      mesh of 0.1 m too (measured directly on 2026-12-17, `models.md`
      § 4.3), and its `array` and `file`
      studies within the same — Elmer's held to it once its reader of data
      is measured, a wider tolerance only on that measurement; the basis of
      3e-2 measured and written into `science/electrostatics.md` § 9's
      section of it;
    - slice 5: the `electrostatics` benchmark set — `layered_capacitor` and
      the charged square's three studies — passing in both engines, each
      held for accuracy against its exact answer, never a convergence rate,
      each row they exercise recorded as proven;
    - one study's two engines' solves consistent, case by case, by `result
      compare`.

    After 18 and 18b. M.
18d. [ ] Axisymmetric electrostatics in both engines (the person,
    2026-12-15: "the geometry is a 2d presentation of a 3d problem and it
    needs that information. elmer is already designed to do this
    translation while ngsolve needs explicit handling … for now I am ok to
    handle this within the ngsolve script, such that when this information
    is provided the ngsolve card/module/script handle it with correct
    process"). The drawing and its mesh are a flat 2-D one's; what differs
    is the equation solved on it, each integral weighted by the radius
    (science § 6). Elmer states it by one line, `Coordinate System = Axi
    Symmetric`, its own code doing the rest: which coordinate it takes as
    the radius measured (Left by R1, below). NGSolve has no such line:
    its electrostatics module, `formulations/electrostatics.py`, given the
    physics' meaning `axisymmetric` and the frame's axis, weights each of
    its integrals by the radius, the frame's other coordinate; its row
    writes its line. Both held on a coaxial cable's exact potential, its
    inner face at 1 V and r = 1 mm, its outer at 0 V and r = 2 mm, φ(1.5
    mm) = ln(2/1.5)/ln 2 ≈ 0.415 V, where the flat reading gives 0.5 V; and
    against each other. Settled with it: what the person's observables are
    told of the meaning, an integral over the drawing standing for one
    radian of the solid. Until then NGSolve's row stays `unsupported`, its
    reason naming both ways that work today: the drawing revolved into 3-D
    in the geometry script, `full`, or the study solved in Elmer. After
    18c. M.

**After T**

19. [ ] J: jobs, the parked fixes read again against T's folders, less
    what the run layer already settles; among them, which record each step
    of prep reads: what runs reads the run folder's copy, what is only
    shown reads the machine's newest record (`jobs.md` § 3, step 2). L.
20. [ ] V: the person's figures on the page, and a quick look in the page
    (a VTK server or vtk.js, measured then). After T and 21. L.
21. [ ] G's remainder: the keyboard, the templates' palette, the narrow
    screen, the results view, a list field's items offered the field's
    choices and a field of a fixed number of items shown as that many
    slots (`result compare`'s two engines), the page's chapter, and each chapter of the
    manual saying where its actions are on the page. With them, the page's
    two drawings
    ([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
    decision 1; `web.md`):
    - The workflow is drawn with no machine. Each stage's card holds its
      design facts, and a run part that only the run layer fills.
    - Runs lays the run's facts over the same drawing, one case's job at a
      time: its one choice is the case; the Cases panel is split, its case
      columns staying in Project and its stage and state columns going to
      Runs. The loop and its count show on the solve's card, and a stage of
      another job that the job reads is drawn once, at the input it feeds.
    - A solve's card shows its map line by line: the input as written, each
      line's origin and its outcome.
    - A stage's node carries its program, its check, its log and the
      monitor's readings, and selecting a stage marks its parts in the
      flowchart and the other stages of its job (`web.md` §§ 2.1, 2.4).
    - A part selected chooses, in Runs, the first job holding a stage made
      from it (`web.md` § 2.4).
    - Choosing another engine or machine in Runs keeps the job of the same
      case where the new choice has one, in place of clearing the job's
      choice (`web.md` § 2.2).
    - Adding an engine changes no page file and needs no rebuild: each file
      type's short name lies with the file type in `artifacts.toml`, its
      colour by its category (`web.md` § 8.1), served as the page runs;
      each card gives its own section.
    - Selecting a definition on the page marks each stage it feeds. For
      that, each stage's record keeps the address each of its values comes
      from, so a node's `record` list is derived from the record, never
      built beside it in `graph.py` (`workflow.md` § 3). Every stage is
      then made anew at the next prep.
    - What every card says, its words and its state, is `web.md` § 7.6's.
    - Runs is checked in Chrome end to end.
    M.
**R3, the third systematic review** (§ 3): after 19 and 20, before M4. M.

22. [ ] M4 SLURM, with a proof per machine read for `--machine` from that
    machine's record (`models.md` § 6.3); M8 customizations; M9 Maxwell and
    analysis; then **R4, the fourth systematic review**, before the bowtie;
    the bowtie; M7's remainder.

### T — The translation: every stage folder, per engine, run as its study's jobs and proven

**Purpose.** A study's structure — the flowchart, the parts the person
wrote and their phases, engine-neutral (`workflow.md` § 1) — is
consolidated, for the engine chosen to solve it, by that engine's declared
route into every stage folder its cases need, as
[ADR 0027](../decisions/0027-the-translation.md) decides, all written by one
prep (the person, 2026-11-28): the geometry, one for every engine; the
engine's meshing, its route's stages — Elmer's Gmsh meshing and ElmerGrid
conversion, NGSolve's Netgen — each in its own environment, the stage that
makes the engine's mesh writing the report of each group's regions as the
engine names them (`mesh.md` § 3); the solve, its input the form its engine's input writer returns, naming each
group by its name, rendered by femkit in prep's plan, its provenance in it,
shown in its preview and checked against femkit's own list of what it
rendered before anything is written, no group name it uses missing from
the engine's mesh, and what it states on its groups held to the built
geometry before the engine starts (`translation.md` § 7; `geometry.md`
§ 5.1); each output
translator a part reading the study needs; and observe, the person's
`observe.py`. Each folder holds everything it runs and is checked against
its contract; each runs in one of its study's jobs — each case's, holding
that case's stages after its geometry in one engine, its loop inside its
solve, or the study's own, holding its geometries
([ADR 0032](../decisions/0032-one-job-per-case.md)) — through `job launch`
of the job prep names, or by `bash job.sh` in the job's folder with no
femkit installed
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 4). Stages do not chain across jobs: as each
run starts, femkit's opener links what it takes from the newest finished
run of each stage it takes from, or the run `--from` names, or the run
another of its inputs' run read, and records which; each job's launch is
offered by its stages' states once what it reads has finished, every job
ending with that next step, and the person makes it. `bash job.sh
--dry-run` shows what would be linked and run, writing nothing
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md),
[ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md),
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md),
[ADR 0027](../decisions/0027-the-translation.md)). After T,
`laplace_square`, `layered_capacitor` and `charged_square` are solved in Elmer
and in NGSolve — the charged square's source written as a field's formula
and given again as data — their observables computed by the template's
script and kept in the one store, one study's two engines' solves compared
case by case, and each engine's map applied with every limitation shown;
femkit fits no convergence rate
([ADR 0027](../decisions/0027-the-translation.md) decision 17).

**What the person does** (§ 2, lines 8–10 and 12; a sketch, its words settled
in the contracts). The person may prove the engine on a fresh machine first,
and nothing waits on it:

```console
$ femkit formulation verify electrostatics --engine elmer    # the demos the benchmark set names, every stage of each, their jobs
$ femkit job launch ~/femkit-projects/demos/layered_capacitor/runs/potential_distribution/<machine>/jobs/geometry
                                                 # the study's geometry; it ends with its case's job's launch
$ femkit job launch …/layered_capacitor/runs/potential_distribution/<machine>/jobs/elmer   # its one case: mesh, conversion, solve, read, observe
$ femkit job launch …/demos/laplace_square/runs/potential_distribution/<machine>/jobs/size-0.05m-elmer   # another demo's case, each alike; once every benchmark's ended: `formulation record`
$ femkit formulation record electrostatics --engine elmer    # each value against its reference; each row within its accuracy, proven here
$ femkit study match potential_distribution --engine elmer   # each line written, or why the engine lacks it
$ femkit study prep potential_distribution --engine elmer         # every stage and its jobs at once: the geometry's, one per case; each solve's input in the preview
$ femkit job launch …/runs/potential_distribution/<machine>/jobs/geometry
$ femkit job launch …/runs/potential_distribution/<machine>/jobs/size-0.05m-elmer   # offered once the geometry has run; each case's job alike, or `bash job.sh` in its folder; the last ends with `result show`
$ femkit result show potential_distribution --engine elmer
$ femkit case show 3f2a --study potential_distribution            # which run each stage read, and what it was prepared with
$ femkit study prep potential_distribution --engine ngsolve       # the same study, every stage in NGSolve; its jobs launched in turn
$ femkit result compare potential_distribution --engine elmer --engine ngsolve   # the two engines' consistency, case by case
```

**Needs** M1's exact-answer check (beside the road).

**The design** is ADR 0027 and the contracts it writes: `design.md`'s two
layers; `workflow.md` — the design layer, the stage kinds and each engine's
route composing them, the mesh, convert, solve, translate and observe
kinds, each input's shape, the solve's `before`, the tools' declarations,
`per`, one prep writing every stage, the stage programs in
`programs.toml`, the first standard form, `case show`; `jobs.md` — the run
layer, the jobs, one job per case and each case's loop by
[ADR 0032](../decisions/0032-one-job-per-case.md),
the stage states with `waiting` before a job's launch and `held_back` for
every held-back stage, recorded by prep, every job's next steps; `models.md` §§ 2
(benchmark projects), 3 (a value varying in space, a definition's `dims`),
4.3 (easy exact benchmarks, accuracy, the charged square), 5.1–5.2
(`[observe]`, `case.run`, `takes.forms`), 6 (the map's rows, the match, proof,
`formulation record`'s outcome), 7 (what prep does with each line), 9 (the writer input, converted with
its origins, its form, femkit's renderer and check, the groups check, the
effective parameters, each engine's input as measured, a solve that did not
converge, a solve's `stage.json`), 10.1, 11.1 (`--engine`, `result show`,
`result compare`, the flowchart naming no engine) and 13; `geometry.md`
§§ 3, 5; `mesh.md` §§ 1–3 (the recipe naming no mesher, each engine's
route for the mesh, the converters, the report); `definitions.md` § 4 (an engine's route);
`web.md` §§ 2, 7.6 (what the flowchart never shows); `core.md` §§ 4, 11, 11.1;
`api.md` §§ 3–4; `translation.md`, the translation layer whole; `jobs.md`
— a program's entry, a job launched again keeping its finished stages,
every job ending with its next step, the run each input was taken from, `--from`, `before`, a check's warnings, the dry
run, the check after a failure; `projects.md` §§ 1–4, 7 (benchmark projects and
verify's record, `data/`, `held_back.json`, the person's translators, a part kind's `reads`, the third
template); `definitions.md` §§ 1, 2.2, 4; `envs.md` §§ 3.6, 5; `testing.md`
§ 3; and ADRs 0016–0018, 0020, 0022, 0025, 0027, 0034 and 0035. Each
slice's steps are built to them in series, each with one test design, one
builder and one review (§ 3).

**Built in five slices, in order**, each a chain that runs end to end before
the next starts, each with its own acceptance and the manual's chapters it
reaches. `study match`, `case match` and the proof are slice 5's. Slices
1 to 3 are built.

**Slice 4 — the field-formula and field-data benchmarks**: the third
template, `charged_square`, in both engines.

- *A value varying in space* (`core.md` § 11.1; `models.md` §§ 3, 4.3, 6.1;
  `translation.md` § 14.5):
  the formula grammar beside the unit grammar, its functions in `units.toml`,
  each definition entering a case's formula with its value and its dimension;
  `Units.converted`, the one radian conversion, the tree handed with its
  operators; each engine's syntax table in its definition, and the one speller
  in `programs/engines/form.py` — Elmer's `Variable Coordinate 1, Coordinate 2` and
  `Real MATC "…tx(0)…"`, NGSolve's `x`, `y` — each function spelled held to
  the formula's values at given points; a formulation parameter's `varying`,
  `charge_density`'s `["formula", "data"]`; the checks at the field's key;
  data — a definition's DataArray, its `dims` declared, and the person's
  netCDF file in `data/`, read by the one door for netCDF by its CF model for
  its check, their units read and their factors handed as converted values;
  the data's reference copied into the solve's folder — the study's kept
  values entering the solve's record as the values it is handed, never
  their file's bytes, which hold their provenance — the install that
  computed them and when (`models.md` § 3; ADR 0036 decision 2);
  NGSolve's `VoxelCoefficient` on a regular grid, how the array reaches its
  script measured; Elmer's `DataToFieldSolver` measured, its point file
  rendered by the writer from the data the core read; data's interpolation among the
  input's parameters. The solve's groups check (`geometry.md` § 5.1, item 4) given such a value: today
  its `on_groups` holds a value that is one number alone, and folder writing leaves any other out
  (`writing.on_groups_of`), so two groups giving one shared piece a formula and a number would pass
  unchecked, and a body filled by a formula alone would read `unassigned` — the check then holds a
  group a value fills whatever its form, and says where two values on one piece are not both numbers
  (the review of slice 2's step 4b, 2026-12-18).
- *The template*: `charged_square`, three studies — `formula`, `array`,
  `file` — each a benchmark of `electrostatics` naming its `study`, on the
  mesh of 0.1 m (`models.md` § 4.3).
- *Its start*: its design written again from the person's decision of
  2026-12-06, a value varying in space a Python function of theirs, with
  no formula language in femkit (§ 6), which this entry, written before
  it, does not follow; and put to the person: where a definition that is
  an array may be cited beyond a field that accepts data — a geometry's
  inputs, an axis (`models.md` § 3).

*Acceptance.* For `charged_square` in Elmer and in NGSolve, NGSolve's on
Netgen's own mesh of 0.1 m, moved here from slice 2: the `formula`,
`array` and `file` studies solved, the `array` and `file` lines
written with their interpolation among their input's parameters;
a field's formula of a sine of a length, of an unknown name or of another
dimension than its field's refused at its key by `project check`; an array
whose coordinates carry no length unit refused at its key; an
array off a regular grid an `unsupported` line in NGSolve.

**Slice 5 — the match report and the proof** (`models.md` §§ 6.2–6.3,
11.1). Each row of a map writes its line or says why the engine lacks it,
with no label of how a line is written and no run tied to each row
(`translation.md` §§ 5, 8; ADR 0034). For `electrostatics` in `elmer` and
`ngsolve` — `case match` and `study match`, each with the one `--engine`
field, reporting each line's outcome by the map (`translation.md` §§ 2,
5); `case list` showing each case's match in each engine that solves it
(`models.md` § 5.3); prep's preview showing each solve's match report and
its command (`models.md` § 9.6); the load check refusing a map's row no benchmark
exercises (`models.md` § 4.3); the proof record's schema; each row's digest
in a solve's record;
`formulation verify --engine`,
prepping the study of each demo its benchmark set names (`demos/<name>`,
ADR 0028 decision 5), a demo missing or not current refused with `project
demos <name>` as its next step, in that engine, every stage at once, on
this machine — a GPU environment proven by a benchmark study asking GPUs;
`formulation record --engine`, offered once every benchmark's observe
stages finished, holding each benchmark's observables to their exact
references within the benchmark's accuracy tolerance and writing each
row proven, its outcome each value against its reference, its
refusals (`not-verified`, `benchmarks-unfinished`, `benchmark-changed`)
and its exit 1 where one failed.

From 14a's review, with the match:
- A line the engine cannot take is shown before prep: by `study match`, and
  as a fact beside `project check`'s engines that can solve each study, so
  the `study prep --engine` it offers holds back nothing the files already
  show.
- The match's line gives a held-back solve its next step: the customization
  that covers it. "The map" names the line by its origin already.
- A flux condition on a face between two bodies, held in each engine on a
  charged sheet between two plates, whose answer is exact
  (`docs/science/electrostatics.md` § 3; ADR 0034 decision 10).

*Acceptance.* `formulation record` run on
the `electrostatics` benchmark set — `layered_capacitor` and the charged
square's three studies — in both engines, its outcome each value beside
its reference and tolerance; a benchmark made by the test to miss its
tolerance leaving the rows it exercises unproven, the others recorded, exit 1; a
benchmark whose demo the person changed refused by `formulation record`,
`benchmark-changed`; the benchmarks the demos under the projects root,
`demos/<name>` (the person, 2026-11-29: one place), opened and checked as
any project, a demo out of date or changed brought back only by `project
demos <name>`'s plan, what it removes moved aside; a proof recorded
making no solve anew; a line of the match for each outcome T can
reach — written, `unsupported`; the engine tier's calculation per engine, on
the input femkit rendered from its input writer's form; each contract T
reaches read against its code by the review with nothing left differing.

**Open**, carried from the workflow's building:

- **Not measured, measured by T before code relies on it**: what ElmerGrid
  does with an element two groups share, with two overlapping face groups on
  the square, and its numbering in 3-D; each formula function's spelling
  beyond `sin`, `cos` and `pi`;
  Elmer's `DataToFieldSolver` run, its
  interpolation, and Elmer's own tables over one coordinate; how the array
  reaches NGSolve's tables.
- **femkit's own output translators**, in `femkit/data/translators/`,
  their check when they load and their forms served as file types
  (`workflow.md` §§ 2.2, 2.4; `definitions.md` § 2.2; `web.md` § 8.1),
  come with the first one femkit ships, when a written need asks for one.
- **A translator's keys' place in the manual**: chapter 3's section on
  the translators a project brings explains `takes` and `gives` beyond
  their sentences, so each states that section in its `manual`, as the
  fields the manual explains of every other part kind do (`core.md` § 2),
  the section chosen with the person; and an observable's `takes.forms`
  help names a form a translator gives beside `form/nodes`, as a
  translator's `takes` help does.
- **Marked not built in the contracts, held here**:
  - the store's provenance naming the environment and the run that
    computed a study's kept values (`models.md` § 3);
  - a complex field's formula or array, where its field allows a complex
    value (`models.md` § 3);
  - the flowchart's detail inside a translator, the form it gives with what
    its declaration says that form holds, an object type of the layout's
    with its page words and icon (`models.md` § 11.2);
  - where each material was found, the project's or the library's, with the
    dataset and its source, in every run's log and in every result
    (`materials.md` § 4; ADR 0014 decision 3);
  - the load check of `stages.toml` refusing a solve source on a kind that
    no solve comes before (`workflow.md` § 2.1);
  - a save's impact naming the stages it makes impossible, `made-impossible`
    (`workflow.md` § 10): its comparison looks for the refusal of an engine
    with no route among `project check`'s findings, where no check makes
    it;
  - the `unreadable` warning of a stage folder whose `stage.json` does not
    read offering `job status` of its folder as its next step
    (`workflow.md` § 7);
  - an engine held to the formulations its `engine.toml` lists, among the
    engines that can solve a study and at `study prep --engine`
    (`translation.md` § 5): `solvers` checks only the route to the mesh,
    and the match looks up the formulation's map unchecked, so such an
    engine fails there instead of being refused.
- **The geometry and mesh folders, left**: each stage program's argument
  order held to the roles its stage kind, mesher or converter declares,
  which it unpacks by position today; `mesh/view`, each mesh's copy
  ParaView opens (ADR 0016 decision 15), its format chosen by measurement,
  written by Gmsh's mesher and declared in `artifacts.toml`. Netgen's mesh,
  `mesh/netgen-vol`, declares no `opened`: whether Netgen's mesher writes
  a copy too is the person's question when the item is built.
- **The workflow's documents, left**: the format pages rendering the rows
  of `stages.toml`, `artifacts.toml`, `programs.toml` and the meshers' and
  converters' files and each engine's route, so `workflow.md` §§ 2.1–2.3's
  and `mesh.md` § 3's tables give way to them;
  `stage.json`'s model (`StageFile`, in `workflow/identity.py`) on a format
  page, so `models.md` § 9.4's list of a solve's record gives way to it, its
  two facts no other document holds moved to `workflow.md` § 4 first; the
  format pages rendering each state table with the meaning of each fact its
  rules read, so the contracts' copies (`jobs.md` §§ 5.2, 5.5, 5.6 and 9.3,
  `envs.md` §§ 2.1 and 2.2, `projects.md` § 7's demo, project folder and
  trash entry, `web.md` § 4's server) and chapter 7's of the card words give way to
  them; `jobs.md` § 5.1's lists of a run's records, which the format pages
  render; the "newest finished run" of ADRs 0022 and 0025's status lines
  brought to the one wording, the newest run, which must be finished.
- **The manual**, brought along by each slice:
  - a field's formula and data, and chapter 2's templates with
    `charged_square` among them (slice 4);
  - proving an engine on a fresh machine, and `study match` (slice 5).
    Proving an engine covers:
    - `formulation verify`;
    - the benchmark jobs launched;
    - `formulation record` and its outcome;
    - the benchmarks as accuracy on easy exact problems;
  - a geometry chapter (`geometry.md` § 2), with worked examples of a
    geometry script, each run by the basic or engine tier so none goes
    stale:
    - naming faces again after a split;
    - a finer size near a point;
    - a structured layer by extrusion;
    - a transfinite block;
    - a rounded tip;
    - a STEP file imported with its bodies' names, by a script of the
      chapter's own, before femkit's standard import script;
    - a meshing script's pass-through;
  - per-command manual chapters, once `api.md` § 4 says so;
  - `schema docs` and `web build` run again with each.
- **Left by R1** (2026-12-02): Elmer's `full` and `Axi Symmetric` measured
  — which coordinate Elmer takes as the radius, for axes `x` and `y`; what
  Elmer writes on several ranks measured, and whether the outputs check
  still finds a solve's declared `<name>_t0001.vtu` there, with ElmerGrid's
  partitioner check, `cut`, added to Elmer's recipe beside its Hypre and
  MUMPS checks (the person's choice, 2026-12-06), Elmer's environment
  check then run once more; whether
  `Element = "n:1"` on a second-order mesh solves at degree 2, one unknown
  per mesh node, rather than the degree stated, measured — Elmer's degree
  is its mesh's (its quadratic elements, ElmerSolver Manual appendix D;
  ElmerGrid keeping Gmsh's second order).
- **Left by the clean-up's review** (2026-12-22): the unit of a value whose
  row states none, in both ways an engine takes lengths
  (`translation.md` § 6.4). In `drawn`, such a value goes in the engine's
  base units with your drawn unit as their length, so a farad in it is
  re-expressed in millimetres too, while a row's unit keeps its farad and
  reads only its metres as millimetres (F/mm). In `scaled`, the mesh is
  scaled to metres while such a value goes in the engine's own base units,
  which differ only for an engine whose length is not metres. No row
  today hands such a value with a dimension, and both engines declare
  metres, so no answer differs. It is settled when a row first needs it.
- **A card's output or error, taken by the workflow** (the person,
  2026-12-02: "we just need a mechanism that will take that card's
  output/error in the workflow"): for the translation card it is each
  line's outcome by the engine's map
  ([ADR 0034](../decisions/0034-the-translation-is-a-map.md)), and the
  workflow takes it through one mechanism, nothing above it judging first
  (`conventions.md` § 2). Left: a material's dataset that is no single
  value, a row's `forms` (slice 4); the observe card's output and its
  error, with its design.
- After T, not in it: importing a CAD file (`geometry.md` § 6); seeing a
  case's fields (§ 4, V).

**Acceptance.** Each slice's acceptance, in order, its tier green; and the
review of T's contracts against their code with nothing left differing.

### H — Validation: information beside your workflow, when you ask for it

**Purpose.** As
[ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)
decides, after [ADR 0033](../decisions/0033-a-finding-is-a-fact.md): what
the mesh and
translation layers' clean-up took out comes back as validations the person
adds to a study, which report what the tools made, for information alone,
and never stop a run.

**The design** is [`contracts/validation.md`](../contracts/validation.md),
decided by ADR 0038: a study's `[validation]` card, on or off by its
key `enabled` (off, the workflow bypassing it),
or not added; each validation declared as data,
with its tools; its stage taking from the stage it looks at, which nothing
takes from; notices with no grade, shown in `case show`, on its stage's
card, and once for each stage on the page's one stack of notifications.

**Needs** nothing unbuilt: the mesh layer's stages (T, slice 2), the
translate stage (T, slice 3), and a job's open stages with the state
`blocked` (jobs.md § 5.5) are built.

**Carries**, each as the contract named says:
- the card: `[validation]` in the study's schema, `enabled` and
  `validations` (validation.md § 1; models.md § 5.1): `enabled` a strict
  yes or no, as the schema's `Number` is strict, so `enabled = "yes"` is
  the error validation.md § 1 says; `validations` unset where not
  written, which prep reads as every validation, so the card shows it
  only where written; its object type
  `validation` in the project layout, its `says` `validations`, drawn as
  a card of its own by `canvas.cards`; the card's *on* or *off*, as prep
  reads `enabled`, a fact `project graph` builds in `[shown]`'s words
  (projects.md § 4; web.md §§ 7.6, 8.1); and its one finding, the
  warning `no-such-validation` (models.md § 13);
- the two study templates, `laplace_square`'s and `layered_capacitor`'s,
  showing the card commented out, `# [validation]` with
  `# enabled = true` and `validations`, each under its help, as other
  unused tables are shown (projects.md § 7); no demo ships it enabled,
  and both demos read out of date once, until refreshed from their
  templates;
- the validations' catalogue, `femkit/data/validations/`, loaded with
  femkit's other declarations, each tool declared as every tool is, and
  its load checks: a tool's program held by `programs.toml`, `looks_at`
  naming a kind declared before `validate`, and each tool's row in the run
  layer's table, which the check of meshers' and converters' rows gains
  (definitions.md §§ 1, 2.2);
- the `validate` kind, declared last in `stages.toml`: the `per` value
  `validation`, its input source, the stage it looks at, and its document
  `validated`; each of its stages placed as workflow.md § 2.1 says; the
  kinds a route composes leave it out, and the solve's route source keeps
  the route's last mesh stage, never a validation's stage placed after it
  (workflow.md §§ 2.1, 3, 4, 7);
- the run layer's table: the kind's row, `[meshing]`, one process and its
  wall, and `job_end`, `false` for it and `true` for every other kind;
  and `[validations.<name>]`, each tool's family (jobs.md § 1.3);
- a job's end: which stages count, rendered into `job.sh`'s end by prep
  (jobs.md § 4.2) and read by `job launch --foreground` (§ 5); the job's
  state `ended`, row 4 of `states/job.toml`; one test of a stage that
  keeps row 4 from holding (jobs.md § 5.5), read alike by row 4, by
  `jobs/stages.py`'s `is_open`, for a job's state, a stage not run and a
  waiting stage, and by `first`'s fallback there, which takes the first
  such stage where it took the first stage not finished; row 3's fact,
  `all_finished`, then read on its own as every stage finished, where it
  is `first` found none, so row 3 never holds where row 4 should; every
  reader of a job's end reading `ended` as it reads `finished`:
  `job.sh`'s exit, `jobs/launch.py`'s `waited`, `jobs/study.py`'s
  `following`, and `jobs/writing.py`'s `job_steps`, which gives a job's
  closing line; and prep's next steps offering a launch only where a
  job's state offers one (jobs.md §§ 4.2, 5, 5.5);
- `validated` and the notices' shape in `programs/documents.py`, their one
  reader, and the artifact type `validation/notices` with its `says`
  (workflow.md § 2.2; validation.md § 5);
- `mesh-sizes`: its declaration, its two tools, and their programs in
  `femkit/programs/validations/`, each reading as validation.md § 7 says,
  neither reading `mesh/regions`. Its pieces:
  - their one way to measure: a module of the programs layer's first
    level, on the standard library alone, which both programs import. It
    finds a set of elements' edges, each counted once, and their three
    lengths, the median by `statistics.median`; framework.md § 5 holds its
    row;
  - the Netgen tool's elements of a group, through
    `programs/netgen_regions.py`, which today picks a group's elements by
    its regions only to count them, so it gains the elements themselves;
  - the pieces two sized groups share, through `programs/mesh_report.py`'s
    `sharing`, handed the sized groups' names;
  - the Gmsh tool's elements of a group, through the one reader § 7's debt
    "The script's own mesh is checked twice" asks for, built here as the
    step that first needs it, `check_geometry.py`, `pass_mesh.py` and
    `gmsh_mesh.py` reading it too;
  - once the two folders exist, their rows in framework.md § 1's map and
    their places in § 1.1's order, with the measuring module's and the
    Gmsh reader's places in its first level;
- what the commands say: the validation stages among prep's, prep's line
  where the card is off and where a chosen validation looks at no stage,
  and the notices in `case show` (workflow.md § 7; validation.md § 6);
- on the page: the kind's icon, and the colour of the files' category
  `validation` (web.md § 8.1); the notices in a stage's run part, beside
  its validation's `limits` (§ 7.6); the stack's entry for a validation's
  stage newly finished, of the tone `info`, keyed by the stage's address
  and staying as § 9.2 says, which `kernel/notify.ts` takes on; and the
  page's key `notices` renamed `notifications`, with `kernel/notify.ts`'s
  words;
- every copy of the open-stage wording, brought to jobs.md § 5.5's:
  design.md's glossary; the notes of `states/job.toml` and of
  `states/stage.toml`'s `[next_from.not_run]`; the notes of
  `jobs/stages.py` and of `jobs/folder.py`'s `job`; the docstring of
  `tests/basic/test_jobs.py`'s
  `test_launch_refuses_what_its_table_names_and_opens_no_run`; and the
  manual's chapter 7, where a job "has two states of its own";
- the manual: the card, in chapter 3's study section, with what its
  `validations` left unwritten means: when femkit ships a new validation,
  the study gains its stage at its next prep, and each of its finished
  jobs offers a launch that runs that validation alone, every finished
  stage kept (validation.md § 1); the warning `no-such-validation`, in
  chapter 4; a validation's stage in a case's job, its notices in
  `case show` and on the page, prep's lines and a job reading `ended`, in
  chapter 7; and each new word the person meets, in the word list.

**Later validations**, each by its own file, once the person asks for it
and once it rests on something observed. Those that look at no single
stage, such as an axis crossing, need a design first:
- a condition on a group whose faces lie between two bodies, or inside
  one;
- an outer face that no condition names, and what the engine assumes
  there by default;
- a drawing that crosses its axis of revolution;
- a `potential` or a flux on a face lying on an axisymmetric frame's axis
  (`science/electrostatics.md` § 6);
- material data whose loss has the sign that gives energy under the
  convention the data states;
- a data grid that does not cover the groups its field is applied to;
- `tool-words`: a tool's words of giving up in its run's log, quoted whole
  (Netgen's "SURFACE MESHING ERROR OCCURRED IN",
  `libsrc/meshing/basegeom.cpp`; Netgen can write it and still exit
  normally). It waits on a run's log becoming a file a stage can take,
  which the opener links only from a run's recorded outputs
  ([`jobs.md`](../contracts/jobs.md) § 4.1).

**Acceptance**, at a small scale: each run easy on the computer, and just
large enough to prove each rule of the design. A small project, run
through femkit in both engines, shows each notice `mesh-sizes` gives: a
sized group's edges, the whole mesh's, a piece two sized groups share with
different sizes, and a group asking a size larger than the card's `size`,
each with what was measured and what it cannot tell. The same project with
the card off and with no card: every other stage's ID and state the same,
and the job's end the same; prep says in one line that the card is off. A
name in `validations` that names no validation is the warning
`no-such-validation`, and prep goes on. A validation's stage made to fail
leaves the job `ended`, with its closing step offered, and `job launch
--foreground` exits 0; a plain `job launch` then runs that validation
alone; the card turned on after a job finished makes its job offer a
launch, which runs the validation alone. A component whose script writes
its own mesh gets no validation stage, and prep says so in one line. The
page shows the card and its notices, apart from the findings, and the
stack's one entry for each stage, checked in Chrome. The step review
passes. M.

### J — Jobs: running the folders

**Purpose.** The stage folders T makes run as jobs on the workstation, by
the person's earlier tool's run design, copied
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)): the
jobs layer under a study's jobs, which T declares and one prep
writes — one for each case and one for the study's geometries, each
launched by the person once its stages' states offer it, stages never
chaining across jobs ([ADR 0027](../decisions/0027-the-translation.md)
decisions 2, 5; [ADR 0032](../decisions/0032-one-job-per-case.md);
[ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md))
— `job launch|status|list|cancel`, `bash job.sh`, the run scripts and the
monitor. Each fix the jobs layer's review wrote into `jobs.md` is read
again against the run layer as built, and kept, changed or dropped. After J, a study's geometries, meshes,
solves and observables are made through its jobs on the workstation, each
job prepared, launched, watched and cancelled there.

**What the person does** (§ 2, lines 7, 10–12; a sketch, its words settled in
the contracts):

```console
$ femkit study prep potential_distribution --engine elmer   # the cases, every stage, and the jobs that run them
$ femkit job launch ~/femkit-projects/square/runs/potential_distribution/<machine>/jobs/geometry
$ femkit job list                  # every job launched here, its runs' states; job cancel <its folder> stops one
$ femkit study flow potential_distribution --engine elmer   # each case's stages, their states and folders; the next job's launch
```

**Needs** T.

**The design** is `jobs.md` (the run layer), with `core.md` §§ 5, 8,
`api.md` §§ 2–4, `config.md` § 2 and `envs.md` § 5, and ADRs 0016, 0022
and 0037. **Before
any code**, a review reads each of these contracts' rules — each parked fix
among them — against the code and the folders T made, and lists, for each,
its module and function and whether it is built, differs or is missing, and
each parked fix kept, changed or dropped; the person agrees to that list,
and the build goes by it, each module's tests first.

**Open**:

- **The jobs layer's parked fixes**, each read again against the run
  layer as built, and kept, changed or dropped (the person, 2026-11-25:
  the project directory and the workflow come first, engine-specific
  scripts and execution after; 2026-11-28: the translation first): the
  check's records read through the stage programs' documents, and the run
  script's `PIPE` handled, are not built. Also: `job list` offering
  `job cancel` only for a job left in the background, never one the
  command line waits on; a folder in a job offering `job cancel` only
  while its job was left in the background. Departures from the earlier
  tool, neither measured nor the person's decision, settled with these
  fixes: the machine's record written as TOML, where the earlier tool keeps
  it JSON; one consent question for every difference a probe finds, where
  it asks for each, default No, "so a weaker probe cannot erase a declared
  fact"; the launch mode taken from the record's scheduler, where it is
  never derived from it — a flag, else `launch.mode`, else a refusal
  (`jobs.md` § 9), settled with the person's wish (2026-12-06) that a
  launch's background or foreground be a default they set when asked, and
  a bare `job launch`; and the monitor's closing `[STATUS]` saying the run's
  records as they stand, where the earlier tool's monitor carries its run
  door and asks it (`jobs.md`).
- **Which record each step of prep reads** (`jobs.md` § 3, step 2): what
  runs reads the run folder's copy of the machine's record — the refusals
  of step 3, the scripts of step 6 with the activation and the manager
  they enter by; what is only shown reads the machine's
  newest record — the environments of step 4 and the fit of step 5. Today
  every step reads the newest record this machine keeps of the folder's
  machine, the scripts included, and the copy only where it keeps none; so
  a probe since a folder's first prep changes the scripts a later prep
  writes.
- **This machine's own record refused where it does not load**, for a run
  folder found by its identity (`jobs.md` § 3, step 2): prep passes over it
  and reads the run folder's copy.
- **The job's fit naming each stage that asks less than the job holds**,
  whose share of the job's cores and GPUs sits idle while it runs
  (`jobs.md` § 1.2): prep's fit holds the job's request to the machine's
  record alone, and names no stage.
- **A run's outputs among its own writes** (`jobs.md` § 5.2, rule 5): the
  catalogue marks them `own`, but the reader of one run looks only at the
  files the catalogue names by name. While the monitor runs, its
  `util.csv`, written at least every 300 seconds, keeps rule 5 from
  holding for a wall of 300 seconds or more. So a person meets it with a
  shorter wall, or a run whose monitor stopped: such a run, writing only
  its outputs, reads `failed` while it still writes.
- **Left by the jobs layer**: the monitor inside a scheduler's job,
  tested; `Resources.wall`'s help and the templates' comment saying what
  `jobs.md` says of a wall; the GPU query of the probe, the run script and
  the monitor written once, its time limit declared with it, where the
  monitor holds a literal 30 s; `{python}` and a run file's grammar each
  declared once, in `definitions/stages.py`, read by the jobs domain's
  request; the field tier's small job run through `job.sh`, and its tiny
  environment, from a test definition, walked through its states — absent
  to ready, a changed definition outdated, an interrupted install
  incomplete, then resumed (`testing.md` § 1); a manual chapter on running a job — a stage's request written by
  hand, with a common mistake; `--machine` and probing again; launching in
  the background and waited on; `job status`, `job list`, `job cancel`; a
  run's states and their words; the check's records and its outputs
  read-only; the monitor's log; a job's folder run by `bash job.sh` — its
  examples run by the basic tier, the manual's index and chapters 1, 3–5
  pointing to it.
- **Left by the workflow's reviews**: a study's `meshing` asking GPUs a
  finding, no stage inside using one (`jobs.md`); a refusal prep gives
  about a request's key naming the study's key the person edits
  (`meshing.resources.partition`, not `resources.partition`); for a
  machine whose scheduler cannot submit yet,
  until M4: a finding of prep's own wherever it withholds a launch, and
  `study flow` offering none; a key with a character outside the Basic
  Multilingual Plane quoted for TOML by `persist`, not `json.dumps`
  (`core/schema.py`'s `key_path`); the action names of `environment.toml`
  that spell command-line flags (`install --clean`) named by the action
  alone, the flag the request's.
- **Unification, left**: the environments' records stating their
  `schema`; one with none or another does not read (`core.md` § 4).
- **The environments under conda's management** (the person, 2026-11-27;
  `envs.md` §§ 3.1, 2, 5, 8), left: the field tier run on conda and mamba for what is read in a manager's source or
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
  run script's clean start — the person's own HPC test; the web server's
  child entering `femkit-web` by the cluster's activation and keeping its
  socket (measured with conda on the workstation, `envs.md` § 5.5); whether a site's module system needs
  a shell function beside `module` exported (`functions`, the scheduler
  kinds); the install script's `orphan` folder of the control environment's
  name, which its control state does not read yet.
- **Left by R1** (2026-12-01; the jobs reviewer's report): the `--from`
  and `--foreground` spellings the jobs domain writes by hand formed by
  `core/commandline.py`, and the monitor's flags exported by the monitor
  alone; a queue's SLURM wall limit read by the record's own reader
  (`schedulers/slurm.py`), not `request.wall_seconds`, one wall reader per
  scheduler kind; the record's memory
  unit stated once and the probe's kB converted by `core/units.py`; the
  magic numbers in `slurm.py`, `probe.py` and `script.py`.
- **Left by R1, its merged tree's review** (2026-12-02): `jobs.md` departing
  from the earlier tool where no line says so and why, against its own
  opening — the machine's record in TOML, one consent question, `--set`
  declaring command paths alone — each stated with its measured reason, or
  the earlier design restored; the launch's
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
solve and observables through that case's job, each launched by the person,
each ending with its next step;
each parked fix kept, changed or dropped against T's folders; `jobs.md`
read against its code by the review with nothing left differing.

### G — The page: the two drawings and the text editor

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
the card words' colour tokens in the page's styles, `web build` run again;
the narrow screen's drawers seen in a browser; the manual's chapter of the
page — its workspaces and the two drawings — and chapter 1's "The web
page" made true; each assignment's dataset and its source shown beside it
(`materials.md` § 4). Left of the text editor: an address for `definitions.py`,
so the editor can save it; CodeMirror's own words (its search panel's) from
the declaration (`EditorState.phrases`); the artifact `geometry/groups` and
the document `groups` tied by a declaration, not two literals in
`geometry/steps.py`; a next step naming `project save`, of the page alone,
written by the command line as where it is in the page (checklist 2b).
Carried: the docs viewer's test pointing femkit at a checkout
through what femkit already reads — its home, its context (F) — never a
variable only a test sets, and not by replacing `paths.checkout`; a test's request time limit
set by the server's configuration, not by replacing `READ_TIMEOUT`. Left
by R1: the controls of `views/Documents.tsx` on `Entry` and `Press`;
`Workspace.css`'s surfaces reduced to arrangement; `Help.css`'s own focus
look; `web.md`'s sketches
brought to the page — no geometry-made mark on the flowchart; the page's two
drawings, with Runs' one case choice, are checklist item 21's.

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
`toolbox`, each a declared output of their observables part, kept in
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
$ femkit result show potential_distribution --engine elmer 3f2a   # each observable, and each figure the part drew, by its file
$ femkit serve start                                      # the page: the case's figures, and its field as a surface to turn and cut
```

**Needs** T — the observe stage and each engine's parser's read — and G's
page.

**Measured** (2026-11-28): no femkit environment holds VTK — no `vtk`,
`vtk-base` or `pyvista` in `femkit`, `femkit-elmer`, `femkit-gmsh`,
`femkit-model_prep`, `femkit-ngsolve`, `femkit-toolbox` (then named
`femkit-postprocess`) or `femkit-web`; meshio 5.3.5 is in `femkit-elmer`,
`femkit-ngsolve` and `femkit-toolbox`, and reads and writes VTU in plain
Python; vtk.js is not in `frontend/package.json` — Kitware's separate
JavaScript library, running in the browser alone, using no installed
VTK. Not measured: that vtk.js draws a surface given as VTP polydata and
does not read a VTU volume — the step measures it first.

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
package in `toolbox`, an environment change the person approves; and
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
`env validate --gpu` as a job (`envs.md` § 6.5), its request and run script, so
a GPU node validates an environment — moved here by the person
(2026-11-25): on a machine without a scheduler it adds nothing to running the
check directly. Its cluster run is the person's (M1). Open, from F's
review: on a cluster whose `FEMKIT_HOME` lies on a long, quota-driven
path, the web server's socket under `<home>/run/<host>/` may exceed the
operating system's limit on a socket's path; how the page's server is
reached there is settled at its start, measured on the person's cluster.
**Needs** J; M2. Put to the person at its start: a case's job whose
tables name two queues is refused at prep (`queue-differs`, `jobs.md` § 3), where
the earlier tool sends each group alone — whether such a case's job is
split where its queues differ.

- Prep showing, with the scheduler's targets, an environment built for
  another platform than a partition's nodes (`jobs.md` § 3, step 4).
- A run's start record naming where the scheduler writes the job's error
  file, as ADR 0037 decision 6 holds (`jobs.md` § 5.1).
- A proof is per machine (`models.md` § 6.3): another machine's proofs are
  those its record carries, beside its environments' fingerprints.
- Each engine told its wall through its own channel, with a slack, as the
  earlier tool does — read from each engine's manual first, then measured;
  today femkit sets `FEMKIT_WALL_S` alone (14b's review; the person,
  2026-10: every engine is told its wall, "mandatory for all engines").
- The monitor's warning when the wall is near, built with T's slice 2,
  step 9, is given only where a scheduler holds a job to its wall
  (`jobs.md` § 4.3), so it is proven here. With it, the moment the wall
  falls: the monitor's record, `progress.json`, holds it as the job's start
  and its wall give it, a copy of what the job's start record holds (step
  9's review): its readers take it from that record, and the monitor's
  record holds the warning alone.

**Acceptance.** A job submitted, queried and cancelled on the cluster;
`launch --check` naming a request the record cannot fit; a solve told a
wall shorter than its pace recording one warning, and one with room
none.

### M8 — Customizations

**Purpose.** The person's own addition at a declared point (`models.md` § 8),
built when a line of the match first needs one: `overlay`, `replace` and `step`
first, `hook` and `custom-input` when a real case needs them; their
combination rules; its name rule; steps in the run script (`jobs.md` § 4); a
post-processing job over an earlier run's outputs. With them, a prepared
case's request (`jobs.md` § 2): each input marked generated or customized,
a person's steps before and after the command, and prep refusing an input
whose hash differs, `input-changed` — moved here from T's slice 2, since
until customizations every input is femkit's own text, guarded by
`prepared.json` and `prepared-changed` (the person, 2026-12-17: "your
recommendations, go ahead"). Settled at M8's start: how
a customization, an uploaded one included, reaches the study (`web.md` § 5,
`models.md` § 8.2), never by femkit writing the person's file (`projects.md`
§ 7); and, put to the person, whether customizations and truncations stay
in the study's `[solve.<engine>]`, as ADR 0025 decision 1 put it, beside
the study's table of that engine's own options (`models.md` § 5.1), or
move to the translation's side. With it, the study's `[solve.<engine>]`,
holding customizations, and truncations with M9, each applying only when
that engine solves (`models.md` § 5.1). M8 starts from the lightest: the
engine's own options, built (`models.md` § 5.1), and the map's hooks
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 11); its start weighs whether those, with the person's scripts
reading `defs`, are enough before any of the five kinds is built. **Needs**
T and J.

**Acceptance.** A case with an `unsupported` line prepared with a
customization covering it, the affected observable `customized`; two overlays
setting one keyword refused; a customization whose `interface` the input
writer no longer offers refused; a name starting with `.` or naming `..` refused; a
changed customization file making the preparation `stale`; a prepared
case's customized input edited since its prep refused at the next prep,
`input-changed`.

### M9 — Maxwell and analysis

**Purpose.** Frequency-domain Maxwell in both engines, and the analyses a
study needs.

**Needs:**

- T and J;
- M4 for cluster scale;
- M8 if a line of the match needs a customization;
- the person's decision on how the layers of a perfectly matched layer are
  made (`mesh.md` § 3).
  They are layer domains NGSolve needs to truncate an open domain, and
  Elmer does not. Two ways are open:
  - the route of the engine that needs them makes them, from the open
    boundary;
  - or the geometry script draws them, and they are used only when that
    engine solves.

**Carries**: `maxwell` — its data file and science document; the phasor sign
and peak or RMS; the `frequency` step kind, supplying the wavelength or
frequency, with which a case takes a material's table or model at its value —
the interpolation, the models, the equivalent form and the convention, built
as functions and checked
([`../contracts/materials.md`](../contracts/materials.md) § 6); a complex
constant as a dataset; how each engine writes one value as several
keywords, a complex value's real and imaginary parts or a tensor's
components, measured and its rows joined to the engine's map
([`../contracts/materials.md`](../contracts/materials.md) § 8); whether
refractiveindex.info's wavelengths are vacuum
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
converge, analyzable and labeled. Convergence analysis is not femkit's
([ADR 0027](../decisions/0027-the-translation.md) decision 17): a
convergence study is the person's, a study with mesh sizes on an axis,
computed in their own script, which femkit runs as any study.

After M9:

- several steps in one study and their order, a step kind's declared
  products and a later family's acceptance of a quantity by its dimension,
  couplings and repeated steps (`models.md` §§ 4.2, 4.5, 5.1),
  electromagnetic and Joule heating first; with them, the repeated steps'
  method and relaxation, and whether a step may have a mesh of its own,
  its field transfer stated in the coupling, done by the engine, reported
  and proven by benchmark (ADR 0019 decisions 4–5);
- studies feeding studies, for physics in different engines: a study
  taking another study's result as an input, case by case, and studies
  feeding each other in a loop until they settle, stated where the studies
  are organized, with the first such calculation (ADR 0025 decision 2);
- the step kind `eigenvalues` (`models.md` § 4.2).

**Acceptance.** A small analytic Maxwell model described once, matched against
both environments with every line of the match resolved, prepared reproducibly for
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
comparisons refused across differing normalization; each engine's declared
output files found after a solve, femkit reading none of them and importing
no VTK in the control process.

### The bowtie

**Purpose.** The study this plan exists for (its data, § 8). Its ladder may
refine the gap's mesh adaptively (`science/electromagnetics.md`), so the
study's adaptivity block (`models.md` § 5.1) is built with it. **Needs** M9;
M4 on the cluster.

**Acceptance.** The classical model converged over its numerical ladder and
cross-checked between Elmer and NGSolve before any physical study; then the
wavelength, gap and water-or-air studies; only after those, the
effective-tunneling study.

### Beside the road: M1, M2, M7.1

Each runs on its own, mostly as the person's cluster runs.

- **M1 — the installer on the cluster, and an exact-answer check.**
  - A check of each CPU environment with an exact answer (`envs.md`
    § 6.2): Laplace on the unit square, 0 V left, 1 V right, insulated top and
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
  - A check that dry-run solves every environment, each GPU environment included,
    with each manager kind (`conventions.md` § 6).
  - The driver's CUDA version, read on a GPU node, kept in the machine record
    and checked at install against each GPU environment's toolkit — refused,
    naming both, when the driver is older (`framework.md` § 4); its contract
    first. The CUDA versions are the person's: 12.8 for `elmer-cuda` and 12.9
    for `ngsolve-cuda`, by ADRs 0003 and 0004; or 13 — untested for
    `ngsolve-cuda`, and for `elmer-cuda` only once Elmer's `FindAMGX.cmake`
    stops requiring the removed NVTX version 2.
  - Entering by the person's activation, the lines `manager.entering`
    writes, where the probe records that the kind's `run` does not enter
    (`run_enters` false, `envs.md` § 5.2).
  - mamba's forms the install script and Python use, measured with the
    cluster's module: its plain `env list` row (name first, prefix last);
    whether it honours `override_channels_enabled`, `subdir`, `subdirs` and
    the `migrated_*` settings, and how it says where it read them; `run` without `--no-capture-output` streaming a step's output;
    a create over an existing name; a removal, with and without the declared
    channels; the module's manager on `PATH` against `MAMBA_EXE`; `flock` on
    the cluster's home and project file systems (`envs.md` §§ 3.8, 8).
  - The person's runs: `env bootstrap` with the cluster's mamba module inside
    an allocation; `ngsolve-cuda` and `elmer-cuda` built and validated with
    `--gpu` on a GPU node — whether nvcc's host compiler and CMake's CUDA
    toolkit are found in the prefix without `CMAKE_CUDA_HOST_COMPILER` and
    `CUDAToolkit_ROOT`, Elmer finding AmgX through CMake 4.5's FindCUDA module,
    whether a CUDA build starts on a node without the driver; the GPU failure
    cases, each a failed check with its reason — an architecture not compiled
    for, device memory exhausted, ranks mapped to GPUs in a multi-rank GPU run;
    the `micromamba` kind file, a kind chosen by more than the executable's
    file name; and a study whose solve asks a GPU prepped and launched through
    femkit on a GPU node, its engine's own meshing and conversion running in
    the GPU environment beside its solve (`jobs.md` § 1.3) — the earlier
    tool's CPU-only run inside its GPU build once failed on every rank on the
    cluster, where its input left the GPU switch unset.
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
  instant, one refused. `serve start` there builds the page on the login
  node: npm's registry reached from it, with the person's
  `~/.npmrc` set aside (2026-12-01), and its memory enough for the build.
  Neither is measured yet.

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

Each step's questions are asked when it starts, each written in its
step's entry: T's slice 4's, M8's, M4's, M9's, V's, and J's parked fixes.

These belong to no step yet:

- **Designing and tuning a calculation**, femkit's second use
  ([`../design.md`](../design.md), *What femkit is for*). Editing each part
  as text is built, and so are the person's scripts for the geometry, the
  computed values, the translators and the observables. The person's own
  code inside a solve is M8, and several physics in one calculation comes
  after M9 (§ 4). To settle:
  - how a calculation is put together and tuned on the page beyond editing
    text, where [ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md)
    decision 6 allows no structured editing;
  - whether M8 and several physics in one calculation move earlier in § 4's
    order.

## 6. Decisions not yet in a contract

The register of decisions in force is [`../design.md`](../design.md)'s
settled choices, each line naming the ADR or contract that states it.
These are waiting, each the person's, each to be written into the contract
named with it:

- **Seeing a case's fields** (the person, 2026-11-28): the person's own
  figures, drawn by their `observe.py` with matplotlib in `toolbox`,
  declared outputs shown on the page with the case; and a quick look in the
  page, vtk.js drawing a surface the engine's parser's read makes from the
  engine's result file — coloured by a quantity, turned, cut by a plane —
  vtk.js a new dependency the person approves when it is added. It amends
  [ADR 0002](../decisions/0002-paraview-visualization-boundary.md), whose
  status says so; its record is written with its step (§ 4, V).
- **NGSolve's modules, well rounded** (the person, 2026-12-15: "this is
  actually the next part of the project: modularize ngsolve so that we
  provide well rounded and flexible ngsolve modules that can be fed with
  the information and combined to solve a problem. this is a later
  development"). Elmer is an application whose own solvers turn a line
  into the work, such as its axisymmetric coordinates; NGSolve is a
  toolkit, and what its solvers do is femkit's library and modules
  ([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)).
  How those modules are made flexible and combined, taking the frame's
  meaning and the like as information, is designed as a whole when that
  development starts; until then each need is handled in its formulation's
  module (§ 4, 18d). Its ADR is written with it. An iterative solve the
  same (the person, 2026-12-15: "eventually ngsolve card/module can
  provide such options to switch automatically from made-api/modules but
  for now, we can leave this as manual switch"): until a model first needs
  it, NGSolve's row stays `unsupported`; then it is built as the person's
  switch, `numerics.solver.kind = "iterative"` with the preconditioner
  named by NGSolve's own name, never femkit's guess, and femkit's library
  adds only the check that the solve converged, since NGSolve's own
  `CGSolver` prints a warning at its step limit and goes on
  (`krylovspace.py`, 6.2.2606).
- **A value that varies in space is a function of the person's** (the
  person's decisions of 2026-12-06, as the progress log recorded them): one
  Python function in `definitions.py` with its unit, `def charge(x, y)`;
  coordinates in metres, results in SI, femkit converting; no expression
  language anywhere in femkit, the translation files included; xarray in
  NGSolve's environment. And, 2026-12-07, Elmer's route: Elmer/Ice's NetCDF reader, `UGridDataReader`, each value going to
  Elmer's node by its global number, with no search and no interpolation,
  the file written by femkit with xarray; a small `femkit_elmer` module, the
  counterpart of `femkit_ngsolve`, giving a script in Elmer's environment
  the same two calls; and the person's yes to computing Elmer's numbers
  inside the solve's own stage. Its record was drafted and never landed. The
  contracts still state the earlier design of 2026-11-28, a formula
  language of femkit's own (`core.md` § 11.1; `models.md` §§ 3, 6.1;
  `translation.md` §§ 6, 14.5), and so do slice 4's entry and its acceptance
  (§ 4, T). Slice 4 starts by writing its design again from this decision, into
  those contracts and an ADR, agreed before any code.
- **No file written by hand where a tool writes it** (the person's rule of
  2026-12-07, as the progress log recorded it): no file written by hand
  where a public tool or the engine itself writes it. For `conventions.md`
  § 3.
- **Redundancy an engine's flexibility needs** (the person, 2026-12-09):
  "Redundancy is allowed when it is necessary to accommodate the
  flexibility to support different engines or for expand into other
  engines". `framework.md` § 5's three kinds of copy name a narrower one,
  what an engine needs to run on its own. For `framework.md` § 5.
- **Environment work accepted from a clean start** (the person,
  2026-12-08): "all env should be rebuilt from clean start, so that we
  validate the bootstrap and deployment process and validate all intended
  use": every femkit environment, the control and the page's too, rebuilt
  by the install script as a first install meets it, then every built use
  walked; the person's `config.toml` and machine record moved aside and
  kept, never deleted. For `conventions.md` § 6.
- **Every configuration file says what it is** (the person's direction of
  2026-12-05, as the progress log recorded it): every configuration file
  says what it is, so the person knows what in a folder to be careful
  with. For `definitions.md` § 2.3 and `projects.md`
  § 7, where a file femkit writes opens with its head.

## 7. Framework debts, not yet scheduled

Each makes a likely future change touch generic code; each is fixed when the
step that first needs it starts, or sooner if cheap. A fact written twice,
or a name with no user, is drift, and goes on 14m's list (§ 4).

- **The install fingerprint hashes the package declaration's shape**
  (14b, 2026-12-11): `fingerprints.install` takes the plain packages' model
  whole, so a key added to it moves every environment's fingerprint while
  nothing any of them is built from changed. `includes` did so, and is left
  out by name. The fix, the facts `envs.md` § 6.1 names hashed one by one,
  moves every fingerprint once: it goes with the next rebuild of every
  environment from a first install.

- **The script's own mesh is checked twice** (14a's review): the geometry's
  check finds each promised group in it, and the mesh check finds them again
  after the pass-through copies it unchanged; a group's elements are counted
  in three programs (`check_geometry.py`, `pass_mesh.py`, `gmsh_mesh.py`).
  One owner, one count. H's Gmsh tool is the step that first needs it
  (§ 4, H), and builds the one reader.
- **Two keys named like the translation's words** (ADR 0034's review):
  a formulation's and a dispersion file's `section`, which points to the
  science document's section, becomes `science`, so `section` means an
  engine input's section alone; an environment file's `[[sources]]`, its
  pinned archives, becomes `[[archives]]`, so `sources` means a physics'
  sources alone. "The map" landed without it.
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
- **`project new` without `--from` is refused by hand** (`projects/operations.py`,
  `no-source`, `--from` typed), its field optional, where the door's
  refusal of a missing field already offers one request for each of a
  field's `choices` (`projects.md` § 7).
- **The GPU stack is CUDA by name**: the `[cuda]` part and the GPU
  environment it names (`envs.md` § 3.5), the `nvidia-smi` query, the CUDA architecture
  setting. A second stack (ROCm) would need a small declared GPU-stack kind —
  its CMake variable, architecture query, visibility and model queries.
- **Check kinds are dispatched in seven places** (`checks.py`, the `Check`
  model's optional fields); `ranks` means "launch this many" for `command` and
  "what the log must report" for `ctest`. One model per kind, as a
  discriminated union, and one table of what each kind does.
- **The web's plan digest covers human text** (a step's `describe` carries the
  free space), so it can call a plan stale when no fact changed — made of facts
  before M7's remainder.
- **`doctor` prints the preamble's two commands under both the configuration
  and the record row**: said once, with J's machine facts.
- **A domain's own defect type**: `models/inputs.py`'s `Defect`, raised by
  `workflow/operations.py` too, where `core.md` § 9 makes any exception that
  is not a refusal a defect.
- **The field tier, left by R1**: conda's settings guards (`subdir`,
  `subdirs`, `migrated_*`, `override_channels_enabled`) measured; the opt-in `pip install --isolated --no-cache-dir` measured through each
  manager kind's `run`, writing nothing into `~/.cache/pip`.
- **Two rules no test reaches through femkit's own doors**: `web build`
  recording an empty `node --version` as not measured (no build runs in a
  tier), and the configuration checks catching only a file that does not load
  (no door makes `settings.load` fail otherwise); each gets its test when a
  door reaches it.
- **A loop the engine runs keeps a first set's line a later set does not
  write** (slice 2, step 8's review): its one writer input is the first
  set's lines with each set's differing lines over them
  (`models/inputs.py`, `engine_loop_input`, each line matched by where it
  is written and what states it, its keyword and word among them), so a
  line the first set writes and a later set does not — a row or default
  whose `when` names a choice an axis varies, or a row whose keyword or
  word differs between such choices — stays at the later set. No engine
  reaches it today: NGSolve's only `when`s name the solver's kind, which no
  axis can vary (a text, `bad-axis-value`), and its rows for a choice an
  axis can vary, the element's degree, write one keyword and one word.
  Fixed when an engine whose route says `engine` gains such a row or
  default: each set states every line it lacks, or its tables say so.
- **A written file's head has two homes**, left by R1's answers' step
  review (2026-12-02): the theme templates' prose `config init` writes is
  read from the command line's own declaration (`commandline.toml`,
  `[templates]`), which holds only the command line's words, while an
  imported material's head is written in `materials/importer.py`; one home
  for the prose a file femkit writes opens with, beside its own kind's
  declaration, and one writer of it.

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
