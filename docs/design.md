# Design principles

**Role:** principle

**Status:** current

**Authority:** mission, durable design values, the rules every stored scientific quantity follows, and the one register of settled choices, each line naming the ADR or contract that states it

femkit's purpose, in the person's words (2026-11-27): "femkit provide the
hierarchical support and contractual agreement to bind all parties to work
on the problem". The hierarchy is the project, its parts, its studies, their
cases, each case's stages and runs, and its observables. The parties are the
person, who writes the problem — the definitions, the geometry script, the
physics, the mesh recipe, the study and `observe.py`; the engines, which
solve and write their output; the person's scripts, which read that output
and compute the results; and the environments and machines that run them.
The contracts say what each party gives and receives: femkit checks each
agreement before anything runs and each declared result after, and never
does a party's work.

femkit exists to make a finite-element result inspectable and reproducible,
from physical intent through visualization, on a workstation or an HPC cluster.

- Explicit beats inferred: units, regions, coordinate systems, solver
  capabilities, resource requests, and dataset choices are named.
- Portable descriptions contain science; machine records contain machine facts.
- An engine's input writer expresses the physical model; it never redefines it.
- Raw solver output is retained. Parsed summaries add a view; they do not
  replace evidence.
- Numerical convergence and physical parameter studies are different objects.
- Each engine's accuracy is validated on easy problems whose exact answer is
  known, and the two engines' consistency shown, before any physical study;
  femkit fits and manages no convergence rate — the engine's work and a
  research of its own — and a convergence study is the person's.
- Observable averages, profiles, powers, and pattern comparisons carry more
  scientific weight than a single mesh-node maximum.

## The structure and its translation

The person, 2026-11-28: "the flowchart is A HIGH LEVEL HIERARCHICAL
representation of the STRUCTURE OF THE CALCULATION. the implementation and
instances are created when it is actually consolideated to be based on a
selected engine". A calculation lives in two layers, and the line between
them is hard:

1. **The structure** — the person's files and the flowchart drawn from
   them: definitions, the geometry, the mesh's engine-neutral description,
   physics, materials, studies and observables, and the conceptual steps
   they make — the geometry, then the mesh, then the solve, then the
   observables — the same for every engine. It is high level,
   hierarchical, rich in metadata, flexible and engine-neutral: it names no
   stage, environment, program or job, and the flowchart shows no
   engine-specific instance — no engine on a study, no mesher on a mesh
   recipe, no conversion, translation or stage card.
2. **The translation and its execution** — the structure consolidated for
   a chosen engine, a conversion and, where the engine does better, an
   optimization, by the **plan** that engine declares as data: which of
   femkit's building blocks, the stage kinds, realise each conceptual step,
   in what order and in which environment, which steps merge or split, and
   how each option of the description maps onto the engine's settings.
   Stage instances, their folders and their jobs exist only once a study is
   consolidated so, and are shown in their own views — `study flow
   --engine`, the workflow and the runs. With studies coupled across
   engines, after M9, one consolidation may span several engines, one for
   each study.

Between them stands one check, engine-free: before any engine is assigned,
`project check` validates the structure — every required and dependent part
present and correct, every reference resolved, and every input matched to
the output it takes, in type and unit (an observable's `takes` to the
definitions and groups it reads, a physics' groups to what its component
promises) — and shows, as a fact, the engines that can solve each study.
It is the one thing done without an engine (the person, 2026-11-28: "the
only thing that make sense to me is to have a validation/check at higher
level that checks if we have all required/dependent components ready and
correct input/output matching before assigned to any engine"); prep and
every view of stages name their engine.


## Scientific data

These rules hold for every model, study and result femkit stores; the contract
that defines those files, [`contracts/models.md`](contracts/models.md), follows
them.

- Physical intent, a study's questions, one resolved case, the solver input
  prepared from it, one run and its interpretation are separate files, each
  with one writer. Prepared input is evidence, never the source of intent.
- A stored dimensional quantity has an explicit value and unit. Internally one
  documented convention holds — SI, with angles in degrees so that a written
  angle stays exact; conversion for display happens only at a surface.
- Geometry is written in one Cartesian, right-handed frame and declares its
  named regions. A plane is a point and a normal, never a label such as
  "YZ-like".
- Material data records its source, independent variable, interpolation rule,
  complex-value convention and valid range.
- Numerical controls and physical parameters are separate study axes.
- An option one engine needs lives under that engine's own name and never changes
  the meaning of a common field. What an engine cannot do is refused, never
  approximated silently.
- Every reported observable declares what it reads and what it gives, with
  its unit; how it reduces the solver's output is the person's own function,
  which reads the engine's files as the engine wrote them; femkit runs it,
  records it and checks what it returns.
- Process success, the solver's own convergence, accuracy against an exact
  answer, mesh convergence and physical validity are different statements: a
  run says the first two, femkit proves the third on easy benchmarks, and
  the last two are the person's judgement.
- Raw solver output stays beside parsed summaries.

## Settled choices

Every decision in force, once, with the ADR or contract section that states
it; a superseded decision is not listed. A new decision gets its line in the
same change that writes it into its ADR or contract.

| topic | choice |
|---|---|
| name | `femkit`, everywhere: the package, the command, the variables, the directories, the schema IDs ([ADR 0001](decisions/0001-project-name-femkit.md)) |
| engines | Elmer and Netgen/NGSolve, each built from pinned sources in its own environment: an established, deployed release before a feature-new one, and upstream sources never patched ([ADR 0003](decisions/0003-ngsolve-stability-first-baseline.md), [ADR 0004](decisions/0004-elmer-stability-first-baseline.md); [`contracts/definitions.md`](contracts/definitions.md) § 4) |
| GPU builds | an engine definition with a CUDA part is two environments: `<name>`, for CPUs and the default, and `<name>-cuda`, installed only on request ([ADR 0005](decisions/0005-cuda-environments.md); [`contracts/definitions.md`](contracts/definitions.md) § 4.5) |
| toolchains | each environment declares its own, proven inside the prefix before any source is fetched; every process femkit starts for an environment — femkit's own Python and a job's run script among them — begins from one clean start, a declared pass list, then enters by the manager's own `run` or the target's preamble and activation ([ADR 0006](decisions/0006-toolchain-first.md), [ADR 0026](decisions/0026-environments-under-condas-management.md); [`contracts/definitions.md`](contracts/definitions.md) § 4.6, [`contracts/envs.md`](contracts/envs.md) § 4.4) |
| build generator | femkit names no CMake generator; each project's own default applies ([ADR 0007](decisions/0007-cmake-default-generator.md); [`contracts/definitions.md`](contracts/definitions.md) § 4.2) |
| package manager | the conda family (conda and mamba; micromamba once its kind file is written), driven only through declared manager kinds: conda manages — every environment an ordinary named one, `femkit` and `femkit-<name>`, where it keeps environments, with its cache, its list and its activation — and the recipe decides, the person's settings that would change what goes in set aside by the manager's own flags or refused ([ADR 0026](decisions/0026-environments-under-condas-management.md); [`contracts/definitions.md`](contracts/definitions.md) § 6, [`contracts/envs.md`](contracts/envs.md) §§ 1, 4.4) |
| an installed environment | is read with the manager its manifest says built it; another manager named leaves it as built ([`contracts/envs.md`](contracts/envs.md) § 2) |
| definitions | engines, environments, managers and schedulers are data under a schema; adding an engine adds data and one small adapter ([`contracts/definitions.md`](contracts/definitions.md) § 1) |
| a shipped definition | is never overridden by a person's copy; a machine that needs another value gets it as a declared option, chosen in `config.toml` ([`contracts/definitions.md`](contracts/definitions.md) § 1) — the one exception the page's theme, which the person's `theme.toml` overlays as declared ([ADR 0029](decisions/0029-the-persons-theme.md); [`contracts/config.md`](contracts/config.md) § 3.3) |
| schedulers | SLURM first, its language declared in a scheduler kind file ([`contracts/jobs.md`](contracts/jobs.md) § 7) |
| design basis | state machines: state observed from durable facts, one closed table per machine, operations as event logs ([`contracts/framework.md`](contracts/framework.md) § 3) |
| layers | surfaces → registry → domains → core, the programs and readers that run inside an environment the lowest of the domains; each one-way rule has one home, held by design and by review, and no test reads code ([`contracts/framework.md`](contracts/framework.md) § 1, [`contracts/testing.md`](contracts/testing.md) § 3) |
| requests, records, outcomes | execution runs the request; what a machine record measured is shown, never a veto; a missing statement, or one that contradicts the record, is refused ([`contracts/framework.md`](contracts/framework.md) § 4) |
| refusals | each of a kind, with a code and the subject it is about; something the work needs and nobody stated is `Unstated`, naming what does not exist a `UsageError`, making what exists already `Refused` ([`contracts/core.md`](contracts/core.md) § 9) |
| results | each a report — its rows, findings and next steps as data — that the terminal writes and the page draws ([`contracts/web.md`](contracts/web.md) § 7.7) |
| surfaces | the command line (click) and the web page (flask, with a React application built in the `web` environment and shipped in the package), both generic adapters over the same operations ([ADR 0009](decisions/0009-web-front-end.md); [`contracts/api.md`](contracts/api.md), [`contracts/web.md`](contracts/web.md)) |
| serving | on a cluster login node the web server listens on a Unix socket; its token travels in the address's fragment, never in a cookie; a supervisor whose application exits by itself ends too ([`contracts/web.md`](contracts/web.md) §§ 4–5) |
| field visualization | interactive field rendering is ParaView's; an engine writes its own fields, ParaView-readable where its input writer asks for it, and femkit checks they are there and reads none of them; femkit runs the person's observables functions, which reduce each case's solution, and the analyses ([ADR 0002](decisions/0002-paraview-visualization-boundary.md), amended by [ADR 0025](decisions/0025-one-engine-per-study-observables-after.md)) |
| the person's files | femkit changes no file the person wrote, but through the page's plain text editor, saving exactly what they typed, for a project their own tools may not reach ([ADR 0018](decisions/0018-one-graph-from-description-to-execution.md)), and in a demo, femkit's, which `project demos` replaces on the person's yes, moving their changes aside with its runs, never deleting them ([ADR 0028](decisions/0028-one-root-demos-no-test-switches.md)); it writes only the new files they ask for — a template, an imported material, the library's first copy of femkit's materials, a file they upload into a folder they pick, replacing one there only on their confirmation — and its own outputs — cases, runs, results; it moves a project whole only on their command — renamed, or to the trash, never deleted — and edits nothing inside; `config set` sets femkit's own settings ([ADR 0015](decisions/0015-the-persons-files.md), [ADR 0031](decisions/0031-managing-projects.md); [`contracts/projects.md`](contracts/projects.md) § 7) |
| templates | one set, in `femkit/data/templates/`: the settings file's, and whole, working projects written by hand, which are also femkit's examples, its formulations' benchmarks and its tests' projects; a new project is a copy of one, or of one of the person's projects ([ADR 0015](decisions/0015-the-persons-files.md); [`contracts/projects.md`](contracts/projects.md) § 7) |
| the page | shows a project's structure, each part's text with the help of every key, its findings and the templates to copy; the graph and the help are derived from the files and the schemas, never stored ([ADR 0010](decisions/0010-describe-the-system.md) decision 4, [ADR 0015](decisions/0015-the-persons-files.md); [`contracts/web.md`](contracts/web.md) § 2) |
| where nodes stand | the page's alone, never project data and never stored: a position says nothing of what connects to what; the diagram arranges itself and the person moves blocks freely ([`contracts/projects.md`](contracts/projects.md) § 2, [`contracts/web.md`](contracts/web.md) § 2.2) |
| projects | one projects root, set in `config.toml`, holds the global material library and the projects; a command names a project as a whole; a project is one folder, which moves whole ([ADR 0011](decisions/0011-project-structure.md); [`contracts/projects.md`](contracts/projects.md) § 1) |
| a project's parts | a fixed tree, each part in its own file; a component is one geometry, its contract and its material assignment; physics and mesh recipes name groups, and a study pairs them with a component, the pairing checked before anything runs; an observables part reads studies; a name is a path, and a folder only groups ([ADR 0011](decisions/0011-project-structure.md), [ADR 0025](decisions/0025-one-engine-per-study-observables-after.md); [`contracts/projects.md`](contracts/projects.md) §§ 2–3) |
| the layout | each part kind's folder, file, schema, writer and scope, declared as data and read by the door, the graph, the checks and the page ([ADR 0011](decisions/0011-project-structure.md); [`contracts/projects.md`](contracts/projects.md) § 4) |
| one door | only `femkit/projects/` forms a path in a project or reads its files; each part loads on its own, and a broken one is a finding on it ([ADR 0011](decisions/0011-project-structure.md); [`contracts/projects.md`](contracts/projects.md) § 6) |
| project commands | `project new`, `project list`, `project check`, `project graph`; `project save` of the page alone; with F, not built yet: `project demos`, `project rename`, `project remove`, `project restore`, `project archive`, and `project upload` of the page alone ([ADR 0031](decisions/0031-managing-projects.md)) ([`contracts/models.md`](contracts/models.md) § 11.1; [`contracts/workflow.md`](contracts/workflow.md) § 7) |
| two layers | the person's files and the flowchart are the calculation's structure, engine-neutral; its stage instances, folders and jobs are made only when it is consolidated for a chosen engine, by that engine's declared plan, and shown in their own views (§ The structure and its translation above; [ADR 0027](decisions/0027-the-translation.md); [`contracts/workflow.md`](contracts/workflow.md) § 1, [`contracts/web.md`](contracts/web.md) § 2.2) |
| geometry | the person's Gmsh script, wrapped by a contract checked before and after it runs; one geometry stage per content, serving every engine's plan; each stage of a case wraps a tool so ([`contracts/workflow.md`](contracts/workflow.md)); a CAD file is imported by a script under the same contract ([ADR 0013](decisions/0013-geometry-scripts.md); [`contracts/geometry.md`](contracts/geometry.md) §§ 2–4, 9) |
| the mesh | the mesh recipe is an engine-neutral description — sizes, growth, geometry order, quality, tolerance — naming no mesher, or the component's own mesh where its contract declares one; each engine's plan realises it its own best way, its meshers and conversions each run in its own environment, each key it cannot honour exactly a match line; an engine's meshes are its own, every mesh passing one check, and the block that makes the engine's mesh writes the report that is the one home of each group's regions as the engine names them, which the solve's names check and an observe stage read; the solve's input names groups, and femkit holds every name it uses to the mesh's before the engine runs, since an engine drops a misspelt one without a word ([ADR 0027](decisions/0027-the-translation.md) decisions 1, 4; [`contracts/geometry.md`](contracts/geometry.md) §§ 5, 6, 8, [`contracts/workflow.md`](contracts/workflow.md) § 2.3, [`contracts/models.md`](contracts/models.md) § 9.1) |
| curved geometry in NGSolve | Netgen meshes for NGSolve, from the shared geometry's shapes, and the solve curves the mesh from them; whether in a meshing stage of its own or inside the solve's process is NGSolve's plan's, settled by measurement ([ADR 0017](decisions/0017-netgen-curves-ngsolve-geometry.md), [ADR 0027](decisions/0027-the-translation.md) decision 1; [`contracts/geometry.md`](contracts/geometry.md) § 8) |
| execution | the person's earlier tool's run design, copied: calculation folders, a run script that enters its environment as the target's record says, runs observed from their records, every launch an address on its machine, a monitor beside every run ([ADR 0016](decisions/0016-every-step-runs-from-a-run-folder.md); [`contracts/jobs.md`](contracts/jobs.md)) |
| workflow | one graph from description to execution: a case's stages declared as data, typed artifacts between them, each stage's calculation folder written from its listed context; each study its own stages, its geometries serving every engine that solves it and each engine's meshes and solves kept apart, every stage after the geometry its engine's plan's; the page draws it, and femkit does no stage's work itself ([ADR 0018](decisions/0018-one-graph-from-description-to-execution.md), [ADR 0020](decisions/0020-each-engine-its-own-stages.md), [ADR 0025](decisions/0025-one-engine-per-study-observables-after.md); [`contracts/workflow.md`](contracts/workflow.md)) |
| reading a project | a project's parts are read in sections, from what they share to what they compute — Definitions, Component, Physics, Mesh, Study, Results — and every block of a diagram shows one plain word of a closed list; loading and checking keep the chain's order ([ADR 0019](decisions/0019-section-order-block-states-axes-together.md); [`contracts/projects.md`](contracts/projects.md) § 4, [`contracts/web.md`](contracts/web.md) § 7.6) |
| getting ready to run | one prep step, `study prep`: the definitions computed and every value validated, the cases, and — once an engine is chosen — the machine, every stage of the engine's plan and their jobs, planned whole before anything is written — the command line's and the page's one entry; one prep writes every stage, since no stage's input depends on another stage's run, a run taking what it builds on at its launch and recording which run it read; a launch sends what prep wrote ([ADR 0022](decisions/0022-one-prep-step.md), [ADR 0027](decisions/0027-the-translation.md) decision 5; [`contracts/workflow.md`](contracts/workflow.md) § 7) |
| stages do not chain | a study's stages ride three jobs declared by stage kind — its meshing, its solves, its observing — each with the resources the study states for it, none by default, each launched whole by the person once its stages' states offer it, its launch taking the members whose inputs finished; every job ends with the next step, which its maker reads from its stages; no launch folder stores what follows it, and nothing runs because another stage finished; a run reads the newest run of each stage it takes from, which must be finished — an older run never stands in — or the one `--from` names, or the run another of its inputs' run read, and records which ([ADR 0027](decisions/0027-the-translation.md) decisions 2, 6, 9; [`contracts/workflow.md`](contracts/workflow.md) § 5, [`contracts/jobs.md`](contracts/jobs.md) §§ 1.2, 2) |
| a solver's input | femkit hands each engine's input writer every value converted into the engine's declared units by its one converter, each with its origin, the coordinates scaled once; the writer returns the form of its input — each parameter spelled in its engine's syntax — in prep's plan, writing and converting nothing; femkit renders the text with each origin as a comment directly above the value it gives and checks every spelled value and origin against its own list of what it rendered, a miss femkit's defect; what the engine used is read from the engine — its own reading of its input, or its log; a solve's identity everything its writer is handed that can change and its writer digest, never the text ([ADR 0027](decisions/0027-the-translation.md) decision 4; [`contracts/models.md`](contracts/models.md) § 9.1, [`contracts/core.md`](contracts/core.md) § 11.1) |
| a value varying in space | a field's formula in the part, in femkit's one small grammar — coordinates, definitions by name with their dimensions, `pi`, arithmetic, a closed list of functions — its dimension checked, never evaluated; or data over the coordinates, a definition's array or a netCDF file of the person's, its units stated and converted by femkit, handed by reference — or, where the engine's reader takes another form, rendered into it by the input writer — and interpolated by the engine, so `approximated`; which forms a field accepts declared in its formulation; each engine spells a formula by a syntax table, data, never code ([ADR 0027](decisions/0027-the-translation.md) decision 3; [`contracts/core.md`](contracts/core.md) § 11.1, [`contracts/models.md`](contracts/models.md) § 3) |
| shared values | definitions: each a typed number with its unit, or computed by a Python function in the project's `definitions.py` reading `defs.<name>`; femkit converts every unit, and no physical quantity in the person's files is written as text — a field's formula's quantities are the definitions it names ([ADR 0021](decisions/0021-definitions.md), [ADR 0027](decisions/0027-the-translation.md) decision 3; [`contracts/models.md`](contracts/models.md) § 3) |
| sweeps | axes are crossed, a crossing of classes saying why; a value computed from another is a computed definition; values no function relates step together in a named group of one class ([ADR 0019](decisions/0019-section-order-block-states-axes-together.md); [`contracts/models.md`](contracts/models.md) § 5.1) |
| the geometry file | `geometry.xao`, the OpenCASCADE shapes with their groups, written by the person's script where femkit names it ([ADR 0016](decisions/0016-every-step-runs-from-a-run-folder.md) decision 13; [`contracts/geometry.md`](contracts/geometry.md) §§ 2, 10) |
| calculations | one solver-neutral model in a closed list of formulations, each with its science document and benchmark set, matched against each environment's declared abilities; every limitation is shown, decided or customized at a declared extension point ([ADR 0008](decisions/0008-one-model-declared-abilities.md); [`contracts/models.md`](contracts/models.md) §§ 4, 6–8) |
| formulations | a family — the equations — and a step kind — the kind of calculation — each declared as data; several physics in one engine are solved in turn, as a study's steps, or together, joined by declared couplings ([`contracts/models.md`](contracts/models.md) § 4) |
| each step's environment | its own: definitions in `model_prep`, the geometry in `gmsh`, each meshing and conversion block in the one its engine's plan names for it, the solve in the engine's, a standard output translator in its declaration's and the person's own in `postprocess`, the observables in `postprocess` ([ADR 0025](decisions/0025-one-engine-per-study-observables-after.md) decision 1, [ADR 0027](decisions/0027-the-translation.md) decisions 1, 15; [`contracts/workflow.md`](contracts/workflow.md) § 2) |
| the engine that solves | named by no file: chosen when a study is solved, `study prep --engine`, and switched at any time; one engine solves a run, every engine the same cases, each engine's solves kept apart; what only one engine has stated under its name, `[solve.<engine>]`; physics in different engines are different studies, one taking another's result — after M9; comparing engines is an analysis of two engines' solves of one study ([ADR 0025](decisions/0025-one-engine-per-study-observables-after.md); [`contracts/models.md`](contracts/models.md) §§ 4.5, 5.1, 10.2) |
| a case | the component, the physics, the materials' data, the mesh recipe, the numerics and one axis point; nothing of an engine enters it — what is bound to one lives in the study's `[solve]`, under the engine's name — and nothing observed enters it ([ADR 0008](decisions/0008-one-model-declared-abilities.md); [`contracts/models.md`](contracts/models.md) § 5.3) |
| proof | an ability counts once proven in that environment by its formulation's benchmark set — easy problems whose exact answer is known, each solved on one reasonable mesh and held to that answer within an accuracy tolerance, the benchmark projects the demos in the projects root; no convergence rate is fitted; a result resting on an accepted unproven line is `unverified`, and comparisons refuse it ([ADR 0008](decisions/0008-one-model-declared-abilities.md), [ADR 0027](decisions/0027-the-translation.md) decisions 17–18; [`contracts/models.md`](contracts/models.md) §§ 4.3, 6.3, 10.1) |
| observables | after the study: an observables part reads any studies whose components promise the groups it takes; each observable is a typed value, as a definition is — the definitions and groups it takes, its type and unit — computed by the person's function in `observe.py`, in femkit's `postprocess` environment, with the packages its project declares; the function is handed `case` — the finished solve run, its values, its groups with their regions, its study and engine — and reads the engine's files itself, or a standard form of them an output translator gives — a party with its own contract — femkit reading a solve's log and status alone, converting nothing and checking what it returns; a stage of its own after each solve, so a solve never depends on what is observed ([ADR 0025](decisions/0025-one-engine-per-study-observables-after.md); [`contracts/models.md`](contracts/models.md) §§ 5.2, 9.1, 10.1) |
| stored outputs | every declared output femkit keeps — a study's computed definitions, each case's observables, what a translator gives — is one store, the one door for netCDF: one writer through xarray, one reader through netCDF4, one process-wide lock around netCDF-C; each value a number, a complex number or an array over the case's own dimensions, its `schema`, metadata and provenance in the file by the CF conventions, never in a file beside it, and no time, so the same result is the same bytes ([ADR 0025](decisions/0025-one-engine-per-study-observables-after.md) decision 6; [`contracts/models.md`](contracts/models.md) § 3) |
| names | "translator" is an output translator alone; an engine's code that writes its solver's input is its input writer; a stage turned into its calculation folder is folder writing ([ADR 0025](decisions/0025-one-engine-per-study-observables-after.md) decision 10) |
| coordinates | a physics and a mesh recipe carry each coordinate's unit; only the geometry script's own numbers are bare ([`contracts/models.md`](contracts/models.md) § 3) |
| materials | femkit's own format, one property list naming each property once and in each source, an engine's keyword for it a row of that engine's translation table; a project's own material first, then the global library's, `GLOBAL/` naming the global one; every case holds the data it used; an importer keeps the source and writes a new material, never into one ([ADR 0014](decisions/0014-materials.md); [ADR 0027](decisions/0027-the-translation.md) decision 25; [`contracts/materials.md`](contracts/materials.md)) |
| material data | a dataset without its source, convention or range is a finding while it is written, and refused by `study prep` ([`contracts/materials.md`](contracts/materials.md) § 3) |
| material forms | a dataset is a value, a table with its digest, or a dispersion model from a closed list — first `sellmeier` and `drude_lorentz`; its meaning, conventions and conversions are one science document ([`contracts/materials.md`](contracts/materials.md) §§ 2–3; [`science/material-data.md`](science/material-data.md)) |
| a prepared case's folder | a job's calculation folder, in the project's run folders ([`contracts/jobs.md`](contracts/jobs.md) § 1, [`contracts/projects.md`](contracts/projects.md) § 2) |
| femkit's own files | one root, femkit's home, `FEMKIT_HOME`, else `~/.local/share/femkit`: every folder femkit writes on its own account derives from it; outside it only the projects root and the `femkit` link the install script writes ([ADR 0028](decisions/0028-one-root-demos-no-test-switches.md); [`contracts/config.md`](contracts/config.md) § 2) |
| a test's femkit | the person's femkit with a home of its own, as every scratch run is, and, where it needs them, definitions of its own through its context — the same code reading another folder; no variable or branch of femkit's exists for a test, and femkit fills every context from its shipped definitions ([ADR 0028](decisions/0028-one-root-demos-no-test-switches.md); [`contracts/testing.md`](contracts/testing.md) § 2.1) |
| demos | each project template placed in the projects root as a demo, `demos/<template>`, an ordinary project the person opens and runs, and where an engine is proven on femkit's benchmarks; replaced only by `project demos`' plan, on the person's yes, what it takes out moved aside inside the demo, never deleted ([ADR 0028](decisions/0028-one-root-demos-no-test-switches.md); [`contracts/projects.md`](contracts/projects.md) § 7) |
| test tooling | an `opt_in` reason on each record of an environment's definition — today `web`'s Playwright, pytest-playwright and its chromium step — taken only with `--with-dev-tools`, inside the environment, the opt-in pip packages by its own pip; never counted against ready, a test needing it skipping with the command ([ADR 0030](decisions/0030-developer-tools-opt-in.md); [`contracts/definitions.md`](contracts/definitions.md) § 4.1) |
| the page's theme | the person's to choose: their `theme.toml`, in the shipped theme's own format, laid over it and read by the one theme model, with femkit's theme and a colour-blind preset written as templates to copy ([ADR 0029](decisions/0029-the-persons-theme.md); [`contracts/web.md`](contracts/web.md) § 10.3) |
