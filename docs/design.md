# Design principles

**Role:** principle

**Status:** current; what is not built yet is marked so

**Authority:** this document decides:

- what femkit is for;
- its design values;
- the one glossary of its names;
- the rules every stored scientific quantity follows.

It also lists every settled choice, each with the decision record (ADR) or
the contract that states it. "You" is the scientist who uses femkit.

## What femkit is for

femkit helps you build a finite-element calculation, run it, and trust what
comes out. Every result can be traced back to the files it came from, and
made again. Every design of femkit's is judged against this section first.

**It serves two uses.**

1. **Showing a calculation as a workflow.** femkit shows your calculation as
   a chain you can follow, from the geometry to the results. You see what
   each part holds, what feeds what, what has run, and what came out.
2. **Designing and tuning a calculation.** You put a calculation together,
   change any part of it, run it again, and compare. Where femkit's own
   pieces are not enough, you add your own scripts. Where one physics is not
   enough, you join several.

What the second use has today, and what is still to come:

- You write and change every part as text, in your own editor or on the
  page. A change runs again only what depends on it.
- Your scripts make the geometry, compute values, turn a solve's results into
  another form, and compute your results.
- You can compare two engines on one study. Comparing cases or studies is not
  built yet (plan § 4, M9).
- Submitting to a cluster's scheduler is not built yet (plan § 4, M4). There
  you start a job by hand.
- Your own code inside a solve is not built yet (plan § 4, M8).
- Several physics in one calculation, and calculations that feed each other,
  are not built yet (plan § 4, after M9).
- How you will design and tune on the page, beyond editing text, is not
  designed yet (plan § 5).

**Who does what.**

- You write the problem: the values, the geometry, the materials, the
  physics, the mesh you want, what to compute, and your scripts. The science
  is yours, and so is judging it.
- The engine, Elmer or NGSolve, solves it.
- femkit translates your description for the engine you choose, connects the
  steps, and runs them on your workstation or a cluster. It checks that each
  step gets what it needs and gives what it promised.
- femkit never does the work of an engine, a mesher or your scripts.

**How it is shaped.**

- You describe a calculation once, without naming an engine. Any engine that
  can solve it takes the same description.
- What you compute is kept apart from how and where it runs (*Two layers*,
  below).
- Engines, schedulers and environments are described in data files. Adding
  one adds a description, and a small piece of code where it needs one. The
  code they all share stays as it is.

**What goes first when two good things conflict.**

- **A mistake in a file your study needs stops `study prep`**, before anything
  is computed from it. Its observables and translators count too. This holds
  even where part of the study could still run.
- **A doubt about the science never stops a run.** The same holds for a doubt
  about what a tool made, such as the sizes in a mesh. femkit reports it if
  you ask, and you judge. These reports are not built yet (plan § 4, H).
- **Fewer pieces are better than more.** femkit gains a piece, or an option
  of its own, only when something you need fails without it. A tool's own
  options are different: you set them yourself, and femkit passes them on as
  you wrote them.

Your way through femkit, step by step, is [`plans/plan.md`](plans/plan.md)
§ 2.

## Design values

- **Say it, don't guess it.** Units, regions, coordinates, what an engine can
  do, the computing resources and the choice of data are all named.
- **Science and machines are described apart.** A description of a problem
  holds no fact about a computer.
- **Translating never changes the physics.** An engine's input says what you
  wrote, and nothing else.
- **The engine's own output is kept.** A summary is added beside it, and never
  replaces it.
- **Accuracy is shown on easy problems.** Each engine is tested on problems
  whose exact answer is known, and the engines are compared with each other.
  femkit fits no convergence rate. A convergence study is yours to write.
- **One point proves little.** An average, a profile, a power or a compared
  pattern says more than the largest value at one mesh node.

## Two layers

A calculation has two layers
([ADR 0037](decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)):

- The **design layer** is *what* is computed. Your files decide it, with the
  engine you choose. No engine enters it before the stages are made.
- The **run layer** is *how and where* it runs. Your settings, the machine
  and the environments decide it.

```mermaid
flowchart LR
    F["your files"] --> D["design layer<br/>what is computed"]
    E["the engine you choose"] --> D
    D -->|"is read by"| R["run layer<br/>how and where it runs"]
    M["your settings, the machine,<br/>the environments"] --> R
    R --> O["runs and results"]
```

The run layer reads the design layer and never changes it. So moving a
calculation to another machine changes nothing in what it computes.

The flowchart shows the design layer alone. The stages, folders and jobs are
made when you prepare the study for an engine.
[`contracts/framework.md`](contracts/framework.md) § 7 says what each layer
holds and how one leads to the other.

**The check comes before any engine.** `project check` needs no engine. It
checks that:

- every part the calculation needs is there and can be read;
- every name points at something that exists;
- every input fits what it is given, in type and unit.

It also tells you which engines can solve each study. Everything it reports
as wrong is a fact about your files: something missing, a name that points at
nothing, a wrong form, or no value. It never judges your geometry, your physics or your
design ([ADR 0033](decisions/0033-a-finding-is-a-fact.md)).

## Names

Each name below has one meaning, in the contracts, the code and on the page.
The third column lists the words it replaces. Where the code still uses one
of those, the plan's item 14m lists it. The manual explains the names you
meet, in its "Words femkit uses" ([`manual/README.md`](manual/README.md)).

"Step" and "stage" are different things. A **step** is a piece of physics in
your study. A **stage** is a piece of work in the chain that computes a case.

### What is computed

| name | what it is | replaces |
|---|---|---|
| **case** | One combination of the values that change the geometry or the mesh. | — |
| **set** | One entry of a case's loop: one combination of the other values. | point, entry |
| **step** | One piece of physics in a study, `[steps.<name>]`. | — |
| **phase** | One of the flowchart's four parts: geometry, mesh, solve, observables. | conceptual step |
| **stage** | One piece of a case's work, which runs one tool in one folder. | step, block, building block |
| **tool** | What does a stage's work: a mesher, a converter, an engine or your script. | filler, filler type, maker, provider |
| **route** | The stages an engine needs, from the geometry to the solve. | the engine's `plan` |
| **solver phase** | A part of a solve's work, as the engine's parser names it, which the monitor counts. | a solve's phase |
| **record** | What a stage is made from, written in its `stage.json`. | `made_from`, identity, card, a maker's file |
| **stage ID** | The SHA-256 of a stage's record. "Fingerprint" is the word for files and installs. | — |
| **takes from** | A stage uses what an earlier stage made. | share, placed, through |
| **design layer** | What is computed. | description, structure, translation |
| **run layer** | How and where it runs. | execution |

### Translating for an engine

| name | what it is | replaces |
|---|---|---|
| **map** | An engine's table, which says how it takes each thing you write. | abilities |
| **row** | One line of a map, for one key. | a recipe's `status`, a match line |
| **outcome** | What becomes of a key: written, or `unsupported` with the reason. | fidelity |
| **hook** | A row's own code, for what data cannot say. | — |
| **writer input** | What femkit hands to the code that writes an engine's input. | handed, `Handed` |
| **level** | How many dimensions a group lies below its component's frame: `body`, `boundary`, `two_below` or `three_below` ([`contracts/translation.md`](contracts/translation.md) § 4). | a section's level |
| **keeps** | The levels of group that a mesher or a converter does not lose. A route keeps those that all its stages keep. | hands, `KEPT` |
| **written for** | What a section of an engine's input is written once for: the case, each step, each physics or each group ([`contracts/translation.md`](contracts/translation.md) § 6.4). | a section's level |

### Running

| name | what it is | replaces |
|---|---|---|
| **stage folder** | The folder one stage runs in. | calculation folder, step folder |
| **run** | One execution of a stage, in its folder `run-NNN`. | — |
| **result** | How a run ended. | a run's "outcome" |
| **run script**, `run.sh` | The script that runs one stage. | — |
| **job** | What one launch runs: a study's geometry job, or the job of one case. | launch folder, batch, sequence, submission, walk |
| **job folder** | A job's folder. | launch folder |
| **`job.sh`** | The script that runs a job. | walk |
| **linked** | An earlier stage's file, made available in a run's folder by a link. | share, placed, through |
| **opener** | femkit's small program that, as a run starts, links the files it needs and records what it read. | filling program, `opening`, fill |
| **machine** | Where a job runs, with the record of what that computer has. | target, record |
| **environment** | The set of installed software a tool runs in. | `provided_by`, `own`, `within`, `parser.read` |
| **family** of environments | The environments one definition makes: the plain one and its GPU one ([`contracts/envs.md`](contracts/envs.md) § 3.5). A formulation's family is another thing ([`contracts/models.md`](contracts/models.md) § 4). | category, variant |
| **plain environment** | A family's environment without GPU support, named as its file. | — |
| **GPU environment** | A family's environment with GPU support, named by its `[cuda]` part. | twin, the "-cuda twin" |

### States and messages

| name | what it is | replaces |
|---|---|---|
| **in a job** | A folder that a running job is using. | held |
| **held back** | A stage that the chosen engine cannot take; its state is `held_back`. | held |
| **blocked** | A stage that needs a held-back or a blocked stage; its state is `blocked`. | — |
| **open stage** | A stage its job can still run: not finished, not held back and not blocked ([`contracts/jobs.md`](contracts/jobs.md) § 5.5). | runnable |
| **`match-open`** | The warning that a line is `unsupported` and no customization covers it, so its solve is held back ([`contracts/models.md`](contracts/models.md) § 7). | — |
| **validation** | A report on what a tool made, set beside what you asked for ([`contracts/validation.md`](contracts/validation.md); not built yet, plan § 4, H). It is not `env validate`, the check of a value, or the proof of an engine's accuracy. | a check of the person's design |
| **validation card** | A study's `[validation]` table, where you choose its validations, and the card the flowchart draws of it. | — |
| **notice** | One thing a validation reports. It is information, never an error, and not one of the page's notifications. | — |

### The page and the documents

| name | what it is | replaces |
|---|---|---|
| **card** | A box on the page. | — |
| **port** | A connector on a card: something the card takes or gives. | slot |
| **the API** | The one way into femkit, for the command line and the page alike. | door, as that entry |
| **format page** | A page of `docs/formats/`, which lists every field of one kind of file. `femkit schema docs` writes it, and git never keeps it. | reference page, the reference |

## Scientific data

These rules hold for every model, study and result femkit stores.
[`contracts/models.md`](contracts/models.md) defines the files that follow
them.

- **Each thing has its own file.** What you want, the questions you ask, one
  worked-out case, the engine's input, one run and its interpretation are
  separate files, each with one writer. The engine's input is evidence of
  what femkit wrote for it. It is never where your intent is read from.
- **Every quantity with a dimension has a value and a unit.** Inside, femkit uses SI, with
  angles in degrees so that an angle you write stays exact. Values are
  converted for display only where they are shown.
- **Geometry has one frame.** It is Cartesian and right-handed, and its
  regions have names. A plane is a point and a normal, never a label such as
  "YZ-like".
- **Material data says where it comes from.** It states its source, its
  variable, how it is interpolated, the sign convention of its complex
  values, and the range it holds in.
- **An engine's own option is named after that engine.** It never changes
  what a shared setting means.
- **Nothing is approximated silently.** femkit says how an engine takes each
  thing you wrote. What the engine cannot take is not written, and you are
  told why.
- **Every observable states what it takes and what it gives, with its unit.**
  How it gets from one to the other is your own function. femkit runs it,
  records it and checks what it returns
  ([`contracts/models.md`](contracts/models.md) § 5.2).
- **"It worked" has five meanings, kept apart:**
  - the program finished, which a run tells you;
  - the solver converged, which a run tells you;
  - the engine is accurate, which femkit shows on easy problems with an exact
    answer;
  - the mesh is fine enough, which you judge;
  - the physics is right, which you judge.

## Settled choices

Every decision in force is here once, in short. The ADR or the contract named
beside it states it in full. A decision that was replaced is not listed. A
new one gets its row in the change that writes it into its ADR or contract.

### Your projects and files

| topic | choice | stated in |
|---|---|---|
| projects | One folder, the projects root, holds your projects and the materials they share. A project is one folder, which moves whole. | [ADR 0011](decisions/0011-project-structure.md); [`projects.md`](contracts/projects.md) § 1 |
| a project's parts | Each part has its own file in a fixed tree. Physics and mesh recipes name groups, and a study pairs them with a component. | [ADR 0011](decisions/0011-project-structure.md), [ADR 0025](decisions/0025-one-engine-per-study-observables-after.md); [`projects.md`](contracts/projects.md) §§ 2–3 |
| the layout | One table in data says where each kind of part lies, its format and who writes it. All of femkit reads that table. | [ADR 0011](decisions/0011-project-structure.md); [`projects.md`](contracts/projects.md) § 4 |
| one way in | Only `femkit/projects/` finds and reads a project's files. The run layer writes only inside the run folder it is handed. | [ADR 0011](decisions/0011-project-structure.md); [`projects.md`](contracts/projects.md) § 6 |
| a broken part | Each part loads on its own, so a broken one is reported and the others still load. | [ADR 0011](decisions/0011-project-structure.md); [`projects.md`](contracts/projects.md) § 6 |
| the files you write | femkit never changes them, with three exceptions. The page's editor saves exactly what you typed, and an upload or `project demos` replaces a file only when you say yes. | [ADR 0015](decisions/0015-the-persons-files.md), [ADR 0018](decisions/0018-one-graph-from-description-to-execution.md), [ADR 0028](decisions/0028-one-root-demos-no-test-switches.md); [`projects.md`](contracts/projects.md) § 7 |
| moving and deleting | femkit moves a project only when you ask, and deletes none. | [ADR 0031](decisions/0031-managing-projects.md); [`projects.md`](contracts/projects.md) § 7 |
| project commands | `project new` to `project archive` manage projects. Saving and uploading a file are the page's alone. | [ADR 0031](decisions/0031-managing-projects.md); [`projects.md`](contracts/projects.md) § 7, [`models.md`](contracts/models.md) § 11.1, [`workflow.md`](contracts/workflow.md) § 7 |
| templates | Project templates are whole, working projects, and a new project is a copy of one or of a project of yours. They also serve as femkit's examples, benchmarks and test projects. | [ADR 0015](decisions/0015-the-persons-files.md); [`projects.md`](contracts/projects.md) § 7 |
| demos | Each project template is also placed among your projects as a demo you can open and run. What replacing one takes out is moved aside inside it, never deleted. | [ADR 0028](decisions/0028-one-root-demos-no-test-switches.md); [`projects.md`](contracts/projects.md) § 7 |
| extra packages | A project lists once the packages its scripts need, and names no environment for them. femkit adds them on each machine, and never one its own recipe holds. | [ADR 0025](decisions/0025-one-engine-per-study-observables-after.md), [ADR 0037](decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md) decision 3; [`models.md`](contracts/models.md) § 2, [`envs.md`](contracts/envs.md) § 3.6 |
| what femkit reports as wrong | Only facts about your files: something missing, a name that points at nothing, a wrong form, or no value. femkit never judges the science. | [ADR 0033](decisions/0033-a-finding-is-a-fact.md), [ADR 0034](decisions/0034-the-translation-is-a-map.md); [`projects.md`](contracts/projects.md) § 6, [`models.md`](contracts/models.md) § 13 |

### Describing a calculation

| topic | choice | stated in |
|---|---|---|
| shared values | A definition is a number with its unit, or is computed by a Python function of yours. No physical quantity is written as text. | [ADR 0021](decisions/0021-definitions.md), [ADR 0027](decisions/0027-the-translation.md) decision 3; [`models.md`](contracts/models.md) § 3 |
| a value that varies in space | It is a formula in femkit's small grammar, or data over the coordinates. femkit checks a formula's dimension, and the engine evaluates it. This is not built yet (plan § 4, T, slice 4). | [ADR 0027](decisions/0027-the-translation.md) decision 3; [`models.md`](contracts/models.md) § 3.7, [`core.md`](contracts/core.md) § 11.1 |
| coordinates | A physics and a mesh recipe state the unit of each coordinate. Only the numbers inside your geometry script are bare. | [`models.md`](contracts/models.md) § 3 |
| geometry | Your Gmsh script makes it, and femkit checks what it promised before and after it runs. One geometry serves every engine. | [ADR 0013](decisions/0013-geometry-scripts.md); [`geometry.md`](contracts/geometry.md) §§ 2–4 |
| a CAD file | A script of yours imports it, and is checked in the same way. | [ADR 0013](decisions/0013-geometry-scripts.md); [`geometry.md`](contracts/geometry.md) § 6 |
| the geometry file | It is `geometry.xao`, which holds the shapes with their groups. Your script writes it where femkit says. | [ADR 0016](decisions/0016-every-step-runs-from-a-run-folder.md) decision 13; [`geometry.md`](contracts/geometry.md) §§ 2, 7 |
| the mesh | Your recipe says what mesh you want and names no mesher. Each engine makes its own mesh from it, and every group the solve names must be in that mesh. | [ADR 0027](decisions/0027-the-translation.md) decisions 1, 4; [`mesh.md`](contracts/mesh.md) §§ 1–3, [`translation.md`](contracts/translation.md) § 14.6 |
| curved shapes in NGSolve | Netgen makes the mesh from the geometry's shapes. The solve bends it to the same shapes, to the order you state. | [ADR 0017](decisions/0017-netgen-curves-ngsolve-geometry.md), [ADR 0035](decisions/0035-an-engine-script-is-a-library-and-tables.md) decisions 10 and 11; [`mesh.md`](contracts/mesh.md) § 3.4 |
| materials | femkit has one material format and one list of properties. A project's own material comes before the shared one of the same name. | [ADR 0014](decisions/0014-materials.md), [ADR 0027](decisions/0027-the-translation.md) decision 25, [ADR 0034](decisions/0034-the-translation-is-a-map.md); [`materials.md`](contracts/materials.md) |
| importing a material | An importer keeps the source and always writes a new material. | [ADR 0014](decisions/0014-materials.md); [`materials.md`](contracts/materials.md) § 7 |
| incomplete material data | Data without its source, convention or range is reported while you write, and refused by `study prep`. | [`materials.md`](contracts/materials.md) § 3 |
| forms of material data | A property is a value, a table, or a dispersion model from a fixed list, which starts with `sellmeier` and `drude_lorentz`. | [`materials.md`](contracts/materials.md) §§ 2–3; [`science/material-data.md`](science/material-data.md) |
| equations | The equations femkit can describe are a fixed list, each with its science document and its test problems. | [ADR 0008](decisions/0008-one-model-declared-abilities.md); [`models.md`](contracts/models.md) §§ 4, 6 |
| several physics | One engine solves them in turn, as a study's steps, or together, joined by a coupling. Neither is built yet (plan § 4, after M9). | [`models.md`](contracts/models.md) §§ 4.5, 5.1 |
| physics in different engines | They are different studies, and one takes the other's result. This is not built yet (plan § 4, after M9). | [ADR 0025](decisions/0025-one-engine-per-study-observables-after.md); [`models.md`](contracts/models.md) § 4.5 |
| sweeps | Every axis is combined with every other. Values that must change together, with no formula between them, form a named group. | [ADR 0019](decisions/0019-section-order-block-states-axes-together.md); [`models.md`](contracts/models.md) § 5.1 |
| a case | It holds the component, the physics, the material data, the mesh recipe, the numerics and one point of the sweep. Of an engine, it holds only the options you wrote under that engine's name. It holds no observable. | [ADR 0008](decisions/0008-one-model-declared-abilities.md); [`models.md`](contracts/models.md) § 5.3 |
| observables | An observables part names the studies it reads. Your function in `observe.py` computes each value after the solve, and adding one never solves again. | [ADR 0025](decisions/0025-one-engine-per-study-observables-after.md); [`models.md`](contracts/models.md) §§ 5.2, 10.1 |
| stored results | Every declared output, such as an observable's value, is kept in a netCDF file with its units and its origin, written and read in one way. | [ADR 0025](decisions/0025-one-engine-per-study-observables-after.md) decision 6; [`models.md`](contracts/models.md) § 3.3 |

### Translating it for an engine

| topic | choice | stated in |
|---|---|---|
| choosing the engine | No file of yours chooses one. You choose with `study prep --engine`, and can switch at any time. Each engine's solves are kept apart. | [ADR 0025](decisions/0025-one-engine-per-study-observables-after.md); [`models.md`](contracts/models.md) § 5.1 |
| an engine's own options | They stand in a table named after the engine, such as `[elmer.solver]`. femkit hands them to that engine alone, as you wrote them. | [ADR 0025](decisions/0025-one-engine-per-study-observables-after.md); [`models.md`](contracts/models.md) §§ 5.1, 6.4 |
| the translation | Each engine has a map, in data, that says how it takes each key you write. The code that writes the input decides nothing. | [ADR 0034](decisions/0034-the-translation-is-a-map.md); [`translation.md`](contracts/translation.md) |
| what an engine cannot take | It is always shown. You solve it with another engine, or add code of your own at a declared place, which is not built yet (plan § 4, M8). | [ADR 0008](decisions/0008-one-model-declared-abilities.md), [ADR 0034](decisions/0034-the-translation-is-a-map.md); [`models.md`](contracts/models.md) §§ 7–8 |
| a solver's input | Values are converted to the engine's units first. Each line of the input shows where its value came from, and femkit checks the input against its own list. | [ADR 0027](decisions/0027-the-translation.md) decision 4; [`translation.md`](contracts/translation.md) § 7 |
| an engine driven by a program | NGSolve takes a program as its input. femkit writes the case as tables, and one shared program reads them and runs the steps. | [ADR 0035](decisions/0035-an-engine-script-is-a-library-and-tables.md), [ADR 0037](decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md) decision 5; [`translation.md`](contracts/translation.md) § 12 |
| words for translating | A "translator" turns one standard form of a solve's results into another, and nothing else. The code that writes an engine's input is its parser's `write`. | [ADR 0025](decisions/0025-one-engine-per-study-observables-after.md) decision 10, [ADR 0034](decisions/0034-the-translation-is-a-map.md) |
| proof | A row of a map counts as proven when its easy problems with exact answers pass in that environment. This is not built yet (plan § 4, T, slice 5). | [ADR 0008](decisions/0008-one-model-declared-abilities.md), [ADR 0027](decisions/0027-the-translation.md) decisions 17–18; [`models.md`](contracts/models.md) § 6.3 |
| comparing engines | You solve one study in two engines and compare the two. | [ADR 0025](decisions/0025-one-engine-per-study-observables-after.md); [`models.md`](contracts/models.md) §§ 10.1, 10.2 |
| validation | A study can ask for reports on what the tools made. A report says what was asked, what was measured and what it cannot tell, and never stops anything. It is not built yet (plan § 4, H). | [ADR 0038](decisions/0038-validation-is-information-you-ask-for.md); [`validation.md`](contracts/validation.md) |

### Running it

| topic | choice | stated in |
|---|---|---|
| two layers | What is computed is kept apart from how and where it runs (*Two layers*, above). | [ADR 0027](decisions/0027-the-translation.md), [ADR 0037](decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md) decision 1; [`framework.md`](contracts/framework.md) § 7 |
| the chain | One graph leads from your description to the runs. Each study has its own stages, and femkit does no stage's work itself. | [ADR 0018](decisions/0018-one-graph-from-description-to-execution.md), [ADR 0020](decisions/0020-each-engine-its-own-stages.md); [`workflow.md`](contracts/workflow.md) |
| when a stage is made again | Only when something it depends on changes: its inputs, the stages before it, your files or the engine. Where it runs and femkit's own code do not count. | [ADR 0036](decisions/0036-a-card-is-made-from-what-it-depends-on.md), [ADR 0037](decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md) decisions 1 and 8; [`workflow.md`](contracts/workflow.md) § 4 |
| getting ready to run | One command, `study prep`, prepares everything. It plans the whole study before it writes anything. | [ADR 0022](decisions/0022-one-prep-step.md), [ADR 0027](decisions/0027-the-translation.md) decision 5; [`workflow.md`](contracts/workflow.md) § 7 |
| jobs | A study has one geometry job, and one job for each case and engine. You launch each one; none starts another. | [ADR 0032](decisions/0032-one-job-per-case.md), [ADR 0037](decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md) decisions 4 and 6; [`jobs.md`](contracts/jobs.md) §§ 1–2 |
| how a job runs | Each stage runs in its own folder and keeps its own records. `bash job.sh` runs a job with or without femkit. | [ADR 0016](decisions/0016-every-step-runs-from-a-run-folder.md), [ADR 0037](decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md) decisions 4, 6 and 7; [`jobs.md`](contracts/jobs.md) |
| moving to another machine | A study's run folder is made for one machine, and is what you copy to it. | [ADR 0037](decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md) decisions 6 and 7; [`jobs.md`](contracts/jobs.md) § 1, [`projects.md`](contracts/projects.md) § 2 |
| where each tool runs | One table says which environment each tool runs in, and no stage is merged into another. An engine's environment may also hold the other tools, so that a whole case can run in it. | [ADR 0027](decisions/0027-the-translation.md) decisions 1, 15, [ADR 0037](decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md) decisions 2–3; [`jobs.md`](contracts/jobs.md) § 1.3 |
| what you ask of a machine | femkit runs what you asked for, and only warns where you ask for more than it measured. It refuses where something needed is left out, or where you name something the machine's record does not list, such as a queue. | [`framework.md`](contracts/framework.md) § 4 |
| schedulers | SLURM comes first, described in a data file. Submitting to it is not built yet (plan § 4, M4). | [`jobs.md`](contracts/jobs.md) § 7 |

### The engines and their environments

| topic | choice | stated in |
|---|---|---|
| engines | Elmer and NGSolve, each built in its own environment from fixed versions of its source. femkit prefers an established release to a newer one, and never patches the source. | [ADR 0003](decisions/0003-ngsolve-stability-first-baseline.md), [ADR 0004](decisions/0004-elmer-stability-first-baseline.md); [`envs.md`](contracts/envs.md) § 3.2 |
| GPU builds | An engine's GPU environment stands beside its plain one, from the same file, and is installed only when you ask. | [ADR 0037](decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md) decisions 2 and 6; [`envs.md`](contracts/envs.md) § 3.5, [`jobs.md`](contracts/jobs.md) § 1.3 |
| compilers and MPI | Each environment that builds an engine has its own, tested before any source is downloaded. Each version is written in one place. | [ADR 0037](decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md) decision 2; [`envs.md`](contracts/envs.md) § 3.3 |
| entering an environment | Every program starts from a clean shell state. It enters by the package manager's `run`, or by the activation you set. | [`envs.md`](contracts/envs.md) §§ 5.4, 5.5 |
| the build tool | femkit does not choose CMake's generator. Each project's own default is used. | [ADR 0007](decisions/0007-cmake-default-generator.md); [`envs.md`](contracts/envs.md) § 3.4 |
| the package manager | The conda family. Conda installs, and femkit's recipe decides what. | [`envs.md`](contracts/envs.md) §§ 3.8, 5.3 |
| an installed environment | It is read with the package manager that built it. | [`envs.md`](contracts/envs.md) § 6.1 |
| development tools | They are installed only with `--with-dev-tools`, except what runs the basic tests, which femkit's own environment always has. | [`envs.md`](contracts/envs.md) § 3.7; [`testing.md`](contracts/testing.md) § 4.1 |

### The page and the command line

| topic | choice | stated in |
|---|---|---|
| two ways to use femkit | The command line and the web page run the same operations, but for a few that belong to one of them. The page is built on your machine and never kept in git. | [ADR 0009](decisions/0009-web-front-end.md); [`api.md`](contracts/api.md), [`web.md`](contracts/web.md) |
| what the page shows | It shows a project's structure, each part's text with help for every key, what is wrong, and the templates to copy. All of it is worked out from your files each time. | [ADR 0010](decisions/0010-describe-the-system.md) decision 4, [ADR 0015](decisions/0015-the-persons-files.md); [`web.md`](contracts/web.md) § 2 |
| the order of the sections | Definitions, Component, Physics, Mesh, Study, Results: from what the parts share to what they compute. | [ADR 0019](decisions/0019-section-order-block-states-axes-together.md); [`projects.md`](contracts/projects.md) § 4, [`web.md`](contracts/web.md) § 7.6 |
| a card's state | Every card shows one plain word, from a fixed list. | [ADR 0019](decisions/0019-section-order-block-states-axes-together.md); [`web.md`](contracts/web.md) § 7.6 |
| the diagrams | React Flow draws the cards and wires, and ELK suggests where they start. | [ADR 0023](decisions/0023-react-flow-draws-elk-places.md); [`web.md`](contracts/web.md) §§ 2.2, 2.4, 10.1 |
| where cards stand | You move cards freely. Their places mean nothing and are not stored. | [ADR 0023](decisions/0023-react-flow-draws-elk-places.md); [`projects.md`](contracts/projects.md) § 2, [`web.md`](contracts/web.md) § 2.2 |
| the text editor | CodeMirror 6 shows and edits a part's file. It marks each problem at its key, shows help, suggests values, and saves exactly what you typed. | [ADR 0024](decisions/0024-codemirror-text-editor.md); [`web.md`](contracts/web.md) § 9.2 |
| looking at fields | ParaView draws fields, and the engine writes them. femkit checks that the files are there. | [ADR 0002](decisions/0002-paraview-visualization-boundary.md), [ADR 0025](decisions/0025-one-engine-per-study-observables-after.md) |
| the theme | You may set your own in `theme.toml`, over femkit's. A colour-blind theme is among the templates to copy. | [ADR 0029](decisions/0029-the-persons-theme.md); [`web.md`](contracts/web.md) § 10.3 |
| serving the page | On a cluster's login node the page is served through a Unix socket. Its access token travels in the part of the address the browser never sends, and never in a cookie. | [`web.md`](contracts/web.md) §§ 4–5 |
| refusals | Each has a kind, a code and the thing it is about. The kind says what sort of problem it is, such as a statement that is missing or a name that does not exist. | [`core.md`](contracts/core.md) § 9 |
| reports | An operation returns its rows, problems and next steps as data. The command line prints them, and the page draws them. | [`web.md`](contracts/web.md) § 7.7 |

### How femkit itself is built

| topic | choice | stated in |
|---|---|---|
| name | `femkit`, everywhere. | [ADR 0001](decisions/0001-project-name-femkit.md) |
| descriptions in data | Engines, environments, package managers and schedulers are data files of a fixed form. Adding an engine adds data and one small piece of code. | [`definitions.md`](contracts/definitions.md) § 1 |
| changing a shipped description | You don't replace one with a copy. A machine that needs another value sets a declared option in `config.toml`. The page's theme is the one exception. | [ADR 0029](decisions/0029-the-persons-theme.md); [`definitions.md`](contracts/definitions.md) § 1, [`config.md`](contracts/config.md) § 3.3 |
| states | A state is worked out from files that last, by one table for each kind of thing. | [`framework.md`](contracts/framework.md) § 3 |
| layers of the code | Each layer of the code uses only those below it. Design and review hold this rule, and no test reads the code. | [`framework.md`](contracts/framework.md) § 1, [`testing.md`](contracts/testing.md) § 3 |
| femkit's own files | They lie in one folder, `FEMKIT_HOME` or else `~/.local/share/femkit`. The few files elsewhere are listed in one place. | [ADR 0028](decisions/0028-one-root-demos-no-test-switches.md); [`config.md`](contracts/config.md) § 2 |
| tests | A test runs the same femkit you run, with a home folder of its own. Nothing in femkit exists only for a test. | [ADR 0028](decisions/0028-one-root-demos-no-test-switches.md); [`testing.md`](contracts/testing.md) § 2.1 |
| names | One glossary, *Names* above. | this document |
