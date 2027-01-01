# Jobs — the run layer: where tools run, stage folders, jobs, runs and machines

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the run layer, whole: how a case runs
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 1). It reads the design layer and changes nothing in it. This
contract decides:

- a study's run folder for a machine, and the one object every read of it
  goes through;
- folder writing, which turns a stage into its stage folder, and the one
  zip of femkit's programs;
- the one table of where each tool runs;
- a study's jobs;
- a stage's request and a job's, and their preparation;
- the run script, the opener, `job.sh` and the monitor;
- a run's records, and the one test of a job going;
- launching a job, and the jobs launched from this machine;
- a run's, a stage's and a job's state, and a run of sets;
- the run layer's commands;
- what each part of a scheduler kind declares, and its readers;
- machine records, the probe, and how a record is carried to another
  machine.

Other documents decide these:

- the design layer, what a study's stages are:
  [`workflow.md`](workflow.md);
- turning a model into solver input, and each engine's parser:
  [`translation.md`](translation.md);
- the chain from the person's files to their runs, and its two layers:
  [`framework.md`](framework.md) § 7;
- a request and a machine's record, each shown and never a veto:
  [`framework.md`](framework.md) § 4;
- a state observed, never stored: [`framework.md`](framework.md) § 3;
- the form of a state table: [`core.md`](core.md) § 7;
- locks: [`core.md`](core.md) § 5;
- plan and apply, and the options every command has: [`api.md`](api.md)
  §§ 3, 4.2;
- the fields of each record: [`../formats/jobs.md`](../formats/jobs.md)
  and [`../formats/machines.md`](../formats/machines.md);
- `config.toml`'s activation: [`config.md`](config.md) § 3.1;
- an environment's state, its family, the clean start, `doctor` and
  `env bootstrap`: [`envs.md`](envs.md) §§ 2.1, 3.5, 5, 7.2, 7.3;
- a scheduler kind among femkit's definitions:
  [`definitions.md`](definitions.md) § 6;
- the test tiers: [`testing.md`](testing.md).

## The short version

| rule | § |
|---|---|
| **The run layer reads each stage the design layer makes**, and decides where it runs, on which machine, in which job and with what resources. | 1, 1.2, 1.3, 2 |
| **A study prepared for a machine has one run folder**, `runs/<study>/<machine>/`, whose machine, once set, never changes. | 1 |
| **A second machine is a second run folder**, with the same stages by the same IDs. | 1 |
| **The study's run folder is what the person copies**: a stage folder or a job folder moved alone is not portable. | 1 |
| **Every read of a run folder goes through one object**, which finds its folders by the layout's forms, reads each record once and holds each state once observed. | 1 |
| **Each stage folder and job folder keeps a copy of its machine's record**, taken at its first prep. | 1 |
| **One table, and nothing else, says where every tool runs**: a family of environments by its name, or `engine`, the family of the engine the study is prepared for. | 1.3 |
| **A job uses one environment of each family**: its GPU environment where a stage of the job in that family asks for GPUs, else its plain one. | 1.3 |
| **A study has two kinds of job**: its geometry job, and one job for each case, named by its label and its engine, as `size-0.05m-elmer`, or by its engine alone where no axis makes cases. | 1.2 |
| **`study prep` is the one command that prepares**: it writes each stage's request and each job's from the study's tables. | 1.2, 3 |
| **A launch sends what prep wrote**, and may restate only the wall. | 1.2, 5 |
| **Prep never writes again a job that is queued or running.** | 1.2 |
| **Process counts, threads and GPUs are the run's alone**: prep fixes them, and they never enter a stage's record. | 2 |
| **A mesh an engine needs cut for its process count**, as Elmer's, is cut in the solve's own run. | 2, 4 |
| **femkit's programs travel as one zip**, and a run never reads femkit's checkout. | 1.1 |
| **Each run script opens its own run**: it makes `run-NNN`, writes its start record and opens its log, then enters its environment and runs femkit's opener. | 4 |
| **Each file a stage takes is found from the stage it is first taken from**: that stage's newest run, which must have finished, or the run `--from` names in its place, then each record on the way to the run that made the file. | 2, 4.1 |
| **The opener checks each taken file by SHA-256**, links it and records what it took, and an older run never stands in. | 2, 4.1 |
| **A job's `job.sh` runs its stages' run scripts in order**, and `bash job.sh` in the job's folder runs the job with no femkit installed. | 4.2, 4.4 |
| **`femkit job launch` starts the same `job.sh`**; submitting it to a scheduler, through `submit.sh`, is not built yet (plan § 4, M4). | 4.4, 5 |
| **A run is one start**, and its start record is its address. | 4, 5.1 |
| **The job's word says whether a run with no `ended.json` is over**: its process is asked on its host and the answer written once, so a run started by hand never reads `running` forever; reading the scheduler's own word is not built yet (plan § 4, M4). | 5.1 |
| **`job.sh` writes its start's end record as it ends**, so a job that ended reads so on every host. | 4.2, 5.1 |
| **"Finished" has one home**, rule 1 of `run.toml`, and one reader, which travels in femkit's zip and which femkit, the opener and a run's end share. | 5.2 |
| **A job launched again keeps its finished stages**, and runs the rest. | 5.3 |
| **A stage's state is its newest run's**, past its own states: held back, blocked by a held-back stage, in a job, waiting, not prepared, not run, refreshed. | 5.5 |
| **A job's state comes from its stages' states and its own newest start**, reading past its held-back stages and those they block, as `job.sh` runs past them. | 5.5 |
| **One job per launch**, with no batch submission, no automatic retry and no resubmission. | 6 |
| **A scheduler is used through its kind file and its readers**; the parts a submission needs, a job's header among them, are not built yet (plan § 4, M4). | 7 |
| **A machine's record holds what it offers**, as `job probe` found it on that machine. | 9, 9.2 |
| **Prep reads a record to say how a request sits on the machine**, and the record is shown, never a veto ([`framework.md`](framework.md) § 4). | 9.1 |

## 1. A study's run folder

A study prepared for a machine has one **run folder**,
`runs/<study>/<machine>/`. It holds a **stage folder** for each stage prep
writes, `<kind>/<id>/`, named by the stage's ID
([`workflow.md`](workflow.md) § 4). It also holds a **job folder** for each
of the study's jobs, `jobs/<job>/` (§ 1.2). The projects domain forms each
path, as the layout declares it ([`projects.md`](projects.md) §§ 4, 6).
`study prep` writes every stage folder and job folder (§ 1.1).

```mermaid
flowchart TB
  S["the study's stages,<br/>each by its ID"]
  S -->|"prepared for this machine"| R["runs/&lt;study&gt;/local/"]
  S -->|"prepared for cluster-a"| R2["runs/&lt;study&gt;/cluster-a/<br/>the same stages, by the same IDs,<br/>and jobs of its own"]
  R --> JG["jobs/geometry/<br/>the geometry job"]
  R --> JC["jobs/size-0.05m-elmer/<br/>a case's job"]
  R --> FG["geometry/&lt;id&gt;/"]
  R --> FM["mesh/&lt;id&gt;/"]
  R --> FC["convert/&lt;id&gt;/"]
  R --> FS["solve/&lt;id&gt;/"]
  R --> FR["read/&lt;id&gt;/"]
  R --> FO["observe/&lt;id&gt;/"]
  JG -.->|"lists"| FG
  JC -.->|"lists, in order"| FM
  JC -.-> FC
  JC -.-> FS
  JC -.-> FR
  JC -.-> FO
```

#### A machine, once set, never changes

The run folder's machine is the one its path names. No prep prepares a
folder of it for another machine
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 7).

- **A second machine is a second run folder.** A study prepared for the
  cluster and for this machine has two run folders, each set once. The
  design layer is untouched: a stage has the same ID in both
  ([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
  decisions 1, 7).
- **The study's run folder is what the person copies.** A stage folder or a
  job folder moved alone is not portable, since the links its runs hold
  point into the run folder (§ 4.1).

#### Which run folder is a machine's

- **A run folder is named by the record's name**: `local` for this
  machine's own record, `NAME` for `<config>/machines/NAME.toml` (§ 9).
- **On the machine a run folder was prepared for, it is found by that
  machine's identity**, never by the record's name there. Prep and every
  reader take the run folder whose copy of its machine's record names this
  machine's identity (§ 9.3). So a study prepared on the workstation for
  `cluster-a` and copied to the cluster is that cluster's run folder there,
  whatever its own record is named, and no second one is made.
- **Two run folders of this machine.** Where two run folders' copies name
  this machine's identity, a command not given `--machine` is refused,
  `machine-unchosen`, naming both, with a step for each (§ 3).
- **A command names the machine by `--machine`.** Every command that reads
  a study's run facts takes it, as one request field,
  `jobs.requests.machine`; [`framework.md`](framework.md) § 7.2 lists those
  commands. A job command names a folder, whose path names its run folder.
  `case list` shows cases alone, the design layer, and takes no `--machine`
  ([`workflow.md`](workflow.md) § 7).

#### A run folder carries its machine's record

Each stage folder and job folder of a run folder keeps a copy of the
machine's record, taken at its first prep. What reads that copy, and which
record each step of a later prep reads, is § 3, step 2's.

Every command that takes the machine holds its run folder to it, however the
machine is chosen: named by `--machine`, found by its identity, or `local`
(above; § 3, step 2). A run folder whose copy names another machine than the
record taken here is refused, `machine-differs`, naming both. Prep,
`case show`, `result show` and `result compare` refuse it; `study flow`
carries the refusal as a warning ([`workflow.md`](workflow.md) § 7). So a
project moved whole, with its runs, to another machine is never read there as
that machine's. The machine is told by its identity, by the one rule of
`record.of_this_machine` (§ 9.3).

#### What its folders hold

Every file of a stage folder, a job folder and a run is declared in the run
layer's catalogue, which `schema docs` renders into
[`../formats/jobs.md`](../formats/jobs.md) (§ 1.1).

- **A stage folder holds no scheduler header.** The header lies in its
  job's folder, since a job is what is sent (§ 4.4).
- **femkit's programs lie in a stage folder as one zip** (§ 1.1).
- **A job folder** holds `job.sh`, the job's request and the job's own
  records (§ 4.2).
- **Runs are numbered from 1, in three digits**: `run-001`, `run-002`, …
  The number is padded so that a folder's runs list in their order. Each
  run takes the next unused number. The catalogue's `run-NNN` is the one
  home of that name (§ 1.1).
- **The prepared files stay in the stage folder**, beside the request,
  where each prep writes them. Each run takes copies of them when it opens
  (§ 4.1). So every run, the first included, is a copy of them, and
  preparing a folder opens no run.

#### The opened run folder

femkit reads a run folder through one object, the opened run folder: the
run door ([`framework.md`](framework.md) § 5). It lies in its own module,
`jobs/folder.py`, above the stage and job tables of `jobs/stages.py`
(§ 5.5). Those lie past the run table, and `jobs/runs.py` reads one run
(§ 5.2) and one job's start and end records (§ 5.1).

Every reader of a study's stages, jobs and runs on a machine reads them
through it:

- `study prep` and `study flow`;
- `case show`, `result show` and `result compare`;
- a save's impact;
- the job commands of § 8.

It holds to these rules:

- **Opened from the project, or from a folder alone.** From the opened
  project, it is opened with a study and a machine, at the run folder the
  door forms, `runs/<study>/<machine>/` ([`projects.md`](projects.md) § 6).
  From a folder alone, it is opened as a job command names one (§ 8), and as
  a run folder copied with no project is read. The machine is then read from
  the folder's path, and the study is known where a project holds the
  folder. Opened either way, it is the same object.
- **Its folders found by the layout's forms.** Its stage folders,
  `<kind>/<id>/`, and its job folders, `jobs/<name>/`, are found where the
  layout's forms put them ([`projects.md`](projects.md) § 4). It never
  walks the project's files.
- **Each file read once.** Each of these is read once, when first asked:
  - a stage's request;
  - its `stage.json`;
  - its `prepared.json`;
  - its copy of the machine's record;
  - each run's records.

  They are held for the invocation: a command, or a call the page makes
  ([`api.md`](api.md) § 2.4). Each state is held once observed. So a stage
  that every later stage of its job asks about is observed once, and every
  caller reads the same state.
- **A stage placed where prep would write it is held apart from the stage
  as it lies**, since prep's placement answers by prep's own match. Prep's
  basis reads each stage as it lies, and its plan each as placed. A stage
  asked once it was placed answers as placed
  ([`workflow.md`](workflow.md) § 7).
- **One gatherer of a stage's facts** (§ 5.5). It takes them from the run
  folder itself: the machine from its path, the job from the stage's
  `prepared.json`, and the engine from its `stage.json`. Where its
  `prepared.json` names no job, as after a prep cut short, its job is the
  one prep places it in: the job whose request lists it. A stage that prep
  has not written yet has no folder to read. Its facts are taken from the
  stage as the design layer derives it, which the run layer reads, placed
  where prep would write it ([`framework.md`](framework.md) § 7.1).
- **Its next steps.** A stage's next steps carry the run folder's
  `--machine`, read from its path (above), and the stage's engine, read from
  its `stage.json`. A stage keyed by no engine, a geometry, carries the
  engine the command was asked, where it was asked one
  ([`models.md`](models.md) § 11.1).

#### One rule for every path femkit composes into a step

- **A step for the machine the command runs on** names a folder by its full
  path there, so the line runs wherever it is typed. The page sends full
  paths too.
- **A step for another machine** carries the machine it runs on
  (`Action.on`, [`web.md`](web.md) § 7.2), such as the launch of a job
  prepared for that machine. Such a step is a line for that machine, and is
  never run here. It names a folder from the project's own folder,
  `runs/…`, the line typed in the project's folder there. femkit says so
  above the lines it prints, since that machine's projects root is not this
  one's.
- **Nothing stores a path for a machine.** On the cluster, a run folder
  found by its machine's identity is this machine's, and `job status` there
  names its folders by their full paths, never by a path stored for another
  machine. A job's request names each folder of a step it ends with by its
  path from the job's own folder, as it names its stages, and each reader
  names it by this rule as it reads (§ 1.2). `job.sh` names each from its
  own folder as it runs, so a run folder copied anywhere prints lines that
  work there (§ 4.2).
- **Every next step carries the run folder's `--machine`**, and `--project`
  where the others do: the line a job ends with (§ 1.2), prep's closing
  steps, and a stage's actions.

### 1.1 How femkit writes one

#### One writer

femkit writes a stage folder through one function, `jobs.folders.write`. It
writes a new folder whole: the request, its inputs and the stage's record,
`stage.json`, which the workflow declares in `stages.toml`
([`workflow.md`](workflow.md) § 4), with the files its first prep writes
(§ 3). The catalogue holds only a slot for the stage's record, `<record>`.
It writes a new job folder the same way.

Nothing else writes into a stage folder but these:

- prep, which writes its files into a folder already written (§ 3,
  step 7);
- the run script and the opener (§§ 4, 4.1);
- the records of § 5.1.

#### Folder writing

**Folder writing** turns a stage of the design layer into its stage folder.
One folder writing serves every kind. It uses the stage's kind and its tool
([`workflow.md`](workflow.md) § 2.1), and the context below. Every value
folder writing reads is in this table and the detail below it, and nothing
else reaches it. The documents it writes are those the stage's record holds,
each built by its kind's one builder ([`workflow.md`](workflow.md) § 4).

| kind | context read |
|---|---|
| geometry | The part's files it brings, and the values its script reads. |
| mesh | The geometry stage's outputs its mesher reads, the recipe resolved, and the mesher's declaration. |
| convert | The mesh it takes, the geometry's groups, its `handed` document, and the converter's declaration. |
| solve | The route's mesh, report and shapes, the geometry's groups, and what prep's plan holds for the case. |
| translate | The part's files it brings, the standard forms it takes, the values its script reads, the modules it imports, and the case's loop. |
| read | The solve's files and the mesh report it takes. |
| observe | The part's files it brings, the standard forms, the solve's files and the mesh report it takes, the values its script reads, the modules it imports, and the case's loop. |
| validate | The files its tool reads, its `validated` document and its tool's declaration (not built yet, plan § 4, H). |
| every kind | The stage's kind, the environment its job uses of its tool's family (§ 1.3), the machine's record (§ 3), and the study's resource table its kind asks (§ 1.2). |

Each kind's inputs from earlier stages, by their roles and sources, are
[`workflow.md`](workflow.md) § 2.1's (*Each kind*, and *Where each input
comes from*). Which run each is taken from is the opener's, at the run's
start, never prep's (§ 4.1). Folder writing reads these too:

- **The geometry.** It reads the component's contract, its script, its
  declared files, and each zip module of the project's that its script
  imports. It reads the values its script reads, as its values document
  (below): lengths in the frame's unit, computed ones included. The case
  records them, and is their one source ([`geometry.md`](geometry.md) § 2).
- **The conversion.** It reads the groups the conversion keeps, with its
  converter's `keeps_shared`, as its `handed` document, which its check
  holds the report to ([`mesh.md`](mesh.md) § 3.1;
  [`geometry.md`](geometry.md) § 5.1; [`workflow.md`](workflow.md) § 2.3).
- **The solve.** It reads what prep's plan holds for the case:
  - the `on_groups` document, derived from the writer input, which the
    groups check reads ([`geometry.md`](geometry.md) § 5.1 says what it
    holds);
  - the writer input ([`workflow.md`](workflow.md) § 4), with the
    `parameters` derived from it, which the check reads;
  - every file of the input as femkit rendered it from its engine's form;
  - the form's command, and the files it says the solve writes.

  The input is one for each set of the case's loop, or one holding every
  set, as the engine's route runs the loop
  ([`translation.md`](translation.md) § 7.2). Each field's data the case
  cites is copied into the folder as an input, as what the person brings
  is: the person's netCDF file from `data/`, or the study's kept values,
  `computed/<study>/definitions.nc` (not built yet, plan § 4, T, slice 4).
- **A translate stage.** It reads the part's files it brings,
  `translator.toml` and `translate.py`. Its function is called at each set
  of the case's loop ([`workflow.md`](workflow.md) § 2.4).
- **An observe stage.** It reads the part's files it brings,
  `observables.toml` and `observe.py`. Each function is called at each set
  of the case's loop ([`models.md`](models.md) §§ 5.2, 10.1).
- **A translate stage and an observe stage alike** read the values their
  script reads, as their values document (below), and the case's loop.
  They read each zip module of the project's that their script imports, and
  each module of femkit's that it imports, named in the request's
  `imports` ([`translation.md`](translation.md) § 9).
- **A validate stage.** It reads its `validated` document and its tool's
  declaration ([`validation.md`](validation.md) § 3; not built yet, plan
  § 4, H).

**The values document.** A stage whose kind runs the person's script is
handed its values document, `values.json`, which
[`workflow.md`](workflow.md) § 4 derives from its record
([`translation.md`](translation.md) § 9).

#### What it writes

Folder writing writes the stage's request (§ 2), its input documents and
`stage.json`. Among the request's fields, it writes these:

- the command and the check from the tool's declaration, a form's command
  among them, and Elmer's cut (§ 4, block 11), each rendered by the one
  closed list of what a command may name ([`workflow.md`](workflow.md)
  § 2.1);
- the `programs` they name, and the `imports` of the person's script it
  brings (*Programs*, below);
- `one_process`, where the run layer's table says so (§ 1.3);
- the inputs and the outputs;
- a file taken for each input from an earlier stage, handed by its role
  where the kind is `by_role`;
- the stage's counts (§ 2).

The solve's input is written byte for byte as prep's plan holds it: the
text the preview showed, in which the check found every line
([`translation.md`](translation.md) § 7.7).

No stage folder holds anything of another stage's run. So every stage is
written by one prep, whether or not the stages it takes from have run
([ADR 0027](../decisions/0027-the-translation.md) decision 5).

#### One catalogue

Every file of a stage folder, a job folder and a run is declared once, in
`femkit/data/jobs/files.toml`. Its entry gives the file's name, its writer,
its readers, and whether a run takes a copy of it.

- **Read once.** The catalogue is the file `jobs/layout.py` reads through
  the per-invocation cache. Every name the code reads is declared there.
  The stage programs' documents name each record a run holds in a file of
  its own. The catalogue is refused as it loads where:
  - such a record is held by no file, or by two;
  - a file names as its record one that is no such record.
- **What the jobs domain says beside those files.** It also holds each
  reason the run script stops with (§ 4), and the lines a job ends with
  (§ 1.2). What a stage a job holds says of that job is said once, in the
  stage table's row `in_job` (§ 5.5).
- **What a run copies.** Each file's row says whether a run takes a copy of
  it as it opens (`copied`), and `jobs/folders.copies` reads it there.
- **Rendered once.** `schema docs` renders each file's row, its writer, its
  readers and whether a run takes a copy of it, into
  [`../formats/jobs.md`](../formats/jobs.md). No contract draws a folder's
  files again.

#### Programs — `programs.toml`

A request names femkit's own programs, `programs`, by their path from
`femkit/`. Apart from them, it names the modules of femkit's that the
person's script its stage brings imports, `imports`, the same way
([`translation.md`](translation.md) § 9). A program may be any of these:

- a stage program;
- the person's runner;
- the generic check of declared outputs;
- an engine's conversion;
- an engine's solve entry, which runs femkit's main loop for an engine
  whose input is a program;
- the engine's reader of a solve's log or messages;
- a validation's tool's program (not built yet, plan § 4, H).

Each is an entry of femkit's one table of its programs,
`femkit/data/programs.toml` ([`envs.md`](envs.md) § 5.2). Where each runs
is § 1.3's.

- **Keyed by its path only.** A program a stage runs is keyed by its path
  from `femkit/`, such as `"programs/stages/check_mesh.py"`, its one name,
  and so is every module that travels, `"core/process.py"` among them. An
  entry for a program an operation starts inside an environment is keyed
  by a name, and states its `module` or its `command`. Each entry is
  checked when it loads.
- **One name in a run and at home.** Each module that travels is imported
  by its full name, as [`framework.md`](framework.md) § 1 says. So no
  module of femkit's shadows one its environment provides: Gmsh's
  meshing program may import `gmsh` whatever its own file is named. The
  person's own files that a stage brings keep their names, `observe.py`
  and `translate.py`, and femkit's runners of them are named apart:
  `observing.py` and `translating.py`.
- **The modules every such program has are declared once there**, each
  marked `beside` ([`framework.md`](framework.md) § 1 names them).
- **Every other module travels by its own word.** An entry names in
  `modules` only the modules its own file imports, beyond those beside.
  Each of them is an entry too. One function follows the chain from each
  program, `definitions/programs.reached`, which loading, prep and
  `project stubs` read
  ([ADR 0035](../decisions/0035-an-engine-script-is-a-library-and-tables.md)
  decision 12). A chain that names a path `programs.toml` does not hold is
  refused when it loads.
- **A time limit for the person's Python.** For a program that runs the
  person's Python, its entry states `timeout`, the time limit of each call
  into it, its one home. The geometry's runner,
  `programs/runners/drawing.py`, which binds `project.definitions` and runs
  a component's script whole ([`geometry.md`](geometry.md) § 2), states
  none: the job's wall bounds a geometry.
- **What every run carries is marked by what it does.** The opener, the
  reader of "finished", the run of sets and the monitor each state their
  `role` in their entry, one of that closed list. Every run carries them,
  no stage names them, and the run script names each by its role, never
  by its path.

#### The one zip

femkit's programs travel as **one zip** in each stage folder, built by one
builder from `programs.toml` and the stage's request. It holds these:

- the programs the request names;
- the modules its `imports` names;
- the programs every run carries;
- the modules marked `beside`, which every program has (above);
- every module their chains reach.

So no program and no script of the person's meets a missing import in a run
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 6). Prep writes the zip into the stage folder, and each run takes
its copy (§ 4.1). The run asks once whether it loads (§ 4, block 8).

**How a run starts a program.** Every program of femkit's starts in a run by
one command form, `{python} {zip} <entry> [arguments]`. `{zip}` is the
run's copy of the zip, a name of the one closed list of what a command may
name ([`workflow.md`](workflow.md) § 2.1), and `<entry>` is the program's
key.

- The zip holds each module at its path under `femkit/`, with the
  `__init__.py` of each package on its way, which the builder adds from the
  paths alone, and a small standard-library `__main__.py`.
- That `__main__.py` puts the zip's root alone on Python's path, and runs
  the entry by its module's name.
- Each package's `__init__.py` that travels holds its docstring alone.
- A program `programs.toml` does not hold is refused, `no-such-program`.
- Each program lies at its own path in the zip, so two programs of one
  name, such as each engine's `parser.py`, never clash.

**A run never reads femkit's checkout.** A checkout changed between prep and
a run never reaches the run.

#### One process

A request may state `one_process = true`, where the run layer's table marks
its stage's kind so (§ 1.3). Such a request states `ranks = 1`, and prep
refuses another count. It runs with its own one process inside a job that
holds more (§ 1.2).

### 1.2 Jobs — the geometry job and a case's job

**A study's jobs are the boxes of its graph**
([ADR 0032](../decisions/0032-one-job-per-case.md) decisions 5–6;
[`workflow.md`](workflow.md) § 3). Each is one job folder, written by prep:

- **The geometry job**, `geometry`, holds the study's geometries. A
  geometry is made once, for every case and every engine whose geometry it
  is. No engine keys it.
- **A case's job** holds that case's stages after its geometry, in one
  engine:
  - its mesh and conversion stages;
  - its solve, running its loop;
  - its read, translate and observe stages;
  - where the study's validation card is on, its validations' stages, each
    after the phase of the stage it looks at ([`workflow.md`](workflow.md)
    § 2.1; not built yet, plan § 4, H).

  It is named by the case's label and the engine, `size-0.05m-elmer`, or by
  the engine alone, `elmer`, where no axis makes cases
  ([`models.md`](models.md) § 5.3).

A job's `job.sh` runs its stages' run scripts in order, each after the
stages in its job that it takes from (§ 4.2).

#### Decided at prep

Prep writes each job's request from the study's tables, as it writes each
stage's request (§ 3). Its scheduler header is not built yet (plan § 4,
M4). A launch sends what prep wrote, and may restate only the wall (§ 5).
So a queued job never changes when the study is edited
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 6).

- **Every prep writes each job again whole**, from the study as it stands.
  It keeps the job's start and end records and its log.
- **A job that is queued or running is left as it is**, and prep names it.
  Prep reads that by the one test of a job going (§ 5.1), so a job started
  by hand is left as one started by `job launch` is (§ 5.5).
- **A job whose newest start has its end record has ended**, wherever it
  ran, and is written again.
- **A job folder that holds no stage the study still makes is listed**, as
  the stage folders no current case uses are
  ([`workflow.md`](workflow.md) § 4). femkit removes none.

#### What a job asks

**What a job asks is what its stages ask together.** This is the rule's one
statement ([ADR 0032](../decisions/0032-one-job-per-case.md) decision 9).
Each stage asks the study's table that the run layer's table names for its
kind (§ 1.3). A job asks:

- one queue, which every table its stages ask names;
- the largest ranks, threads, GPUs and memory that any of its stages asks;
- the sum of its stages' walls, since they run one after another.

A table's wall is what one stage of its kinds needs for one set of its
case's loop. `[solve]`'s wall covers one set's solve and its read together:
a read adds no wall of its own. A stage counts its wall once for each set
it runs.

Every table is stated, and nothing has resources by default
([ADR 0027](../decisions/0027-the-translation.md) decision 6;
[`framework.md`](framework.md) § 4). `[meshing]` and `[solve]` are
required, and `[observe]` where an observables part reads the study
([`models.md`](models.md) § 5.1).

#### Inside a job

Each stage runs with its own counts, which its request states (§ 2):

- a stage of a kind that runs one process states one rank, its table's
  cores (its `ranks × threads`) as its threads, and no GPU;
- a solve states its table's counts.

The job's request states the job's queue, wall and memory, and the counts
it holds. While a stage runs that asks less than the job holds, the rest of
the job's cores and GPUs are idle. The job's fit naming each such stage is
not built yet (plan § 4, J).

#### One queue

On a machine with a scheduler, tables that one job's stages ask and that
name different queues cannot share one header. Prep refuses that job,
`queue-differs`, naming the tables (not built yet, plan § 4, M4). A
machine with no scheduler writes no header and reads no queue.

#### Stages do not chain across jobs

The person launches each job once what it reads has finished, when its
stages' states offer it: the geometry job, then each case's job. Nothing
runs because another job finished
([ADR 0027](../decisions/0027-the-translation.md) decision 2).

Within a job, a stage runs behind the stage it takes from:

- a solve behind its conversion;
- a read behind its solve;
- an observe stage behind the read or translate stage it takes a form from.

This is a dependency of data that the person launched whole
([ADR 0032](../decisions/0032-one-job-per-case.md) decision 5).

#### A stage whose input did not finish is left out

A stage whose input did not finish is left out of its job's run, named on
the job's log, and the job goes on to the next stage. So a failed solve
leaves out the read and observe stages after it, each named, and one failed
observe stage never holds back another. Launching the job again continues
it (§ 5.3).

#### The line a job ends with

Prep composes, in one function, both ways to run each job,
`femkit job launch <its folder>` and `bash job.sh` in its folder, and the
line each job ends with.

- **The geometry job** ends with the launch of each job of the study's
  current cases in the run folder that holds a stage taking from one of its
  stages, whatever engine it was prepared for: every prepped engine's. It
  never offers a job of a case the study does not make, which the same prep
  lists as unused. Nor does it offer a job whose stages take from another
  geometry stage, which an edit made anew.
- **A case's job** ends with
  `femkit result show STUDY --engine E --machine M`, the study's closing
  step ([`workflow.md`](workflow.md) § 7).

The words of these lines, `[next]` and `[closing]`, are declared in the run
layer's catalogue, `femkit/data/jobs/files.toml`, beside `[stops]` (§ 1.1).
Prep writes the line into the job's request, and renders it into `job.sh`'s
end (§ 4.2). `job status`, `job list` and a launch waited on end with it
too. Prep's outcome prints both ways to run each job
([`workflow.md`](workflow.md) § 7).

### 1.3 Where each tool runs — one table

A **tool** is what does a stage's work ([`workflow.md`](workflow.md) § 2.1
names each). **One table says where every tool runs**,
`femkit/data/jobs/tools.toml`, and nothing else says it
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decisions 2–3).

- **Its value for a tool is a family** of environments, by its name, or
  `engine`, a reserved name: the family of the engine the study is
  prepared for.
- **A family is the environments one definition makes**: its **plain**
  environment, named as its file, and its GPU environment, where the
  definition has a `[cuda]` part. A definition without one is a family of
  one ([`envs.md`](envs.md) § 3.5).
- **Which environment of a family a stage runs in is its job's** (below).
- **Moving a tool is changing one name in this table.** It changes no
  stage, no record and no stage ID.

#### The geometry runs in `gmsh`

The geometry is shared by every engine and belongs to none, so `engine` has
no meaning for it, and no engine runs it
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 2).

#### Every other tool's place

Every other tool's place is its row in the table, with its reason beside
it:

- each mesher's;
- each converter's;
- each engine's;
- each stage kind's;
- femkit's own programs';
- each validation's tools', under `[validations.<name>]`, each found by its
  validation's name and its own ([`validation.md`](validation.md) § 2; not
  built yet, plan § 4, H).

Of them, `model_prep`, where prep's definitions program runs, takes no
project packages ([`models.md`](models.md) § 2).

#### Where femkit's programs run

No entry of `programs.toml` names an environment. A stage's program runs
where its stage's tool runs, and an operation's program where this table
says its tool runs. An environment's own checks and builds run in that
environment, by what they are.

#### A file opened for viewing

A file type opened for viewing opens with its tool, in the plain
environment of the family the table names for that tool: Gmsh's files in
`gmsh` ([`workflow.md`](workflow.md) § 2.2). A view asks for no GPU.

#### Each kind's resources

The table holds each stage kind's resources too:

- `resources`, the study's resource table that stages of the kind ask
  (§ 1.2);
- `one_process`, whether the kind runs one process (§ 1.1);
- `wall`, whether a stage of the kind adds its table's wall to its job's
  (§ 1.2);
- `job_end`, whether a stage of the kind counts toward its job's end
  (§§ 4.2, 5, 5.5; not built yet, plan § 4, H).

These say how a stage runs, so they lie beside each tool's family, never in
the design layer's `stages.toml`.

Every kind counts toward its job's end but `validate`, since a
validation's notices are information alone
([ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)
decision 3). The validate kind asks `[meshing]`, runs one process and adds
its wall, so a validation never shortens the time the solve has
([`validation.md`](validation.md) § 4; not built yet, plan § 4, H). So
every kind built counts toward its job's end.

#### Contained, never merged

Each tool keeps its own environment
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 3). An engine's environment may also hold the other tools of its
cases, so the table may name `engine` for any of them, and a case then runs
in one environment ([`envs.md`](envs.md)). Which tools an environment holds
never changes where a tool runs, nor any stage.

#### Each engine's family

The table names each engine's family, `elmer` and `ngsolve`. So a new
engine, or a new environment, is a declaration: its definition, with a
`[cuda]` part where it has a GPU build ([`envs.md`](envs.md) § 3.5), and its
line in this table.

#### One environment of each family, for the whole job

Every stage of a job that the table places in one family runs in the same
environment of it
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 6):

- its GPU environment, where any of those stages, a stage prep holds back
  among them, asks for GPUs: its request states `gpus` above 0 (§ 1.2);
- its plain environment otherwise.

The GPU environment holds every tool the plain one holds
([`envs.md`](envs.md) § 3.5), for the family's CPU work too. Four cases
show the rule:

- In a case's job whose `[solve.resources]` asks for GPUs, NGSolve's solve
  asks for them. So Netgen's meshing, or `readgmsh` on the route from a
  component's own mesh, and the solve run in `ngsolve-cuda`. The read,
  translate and observe stages run in `toolbox`, as in any job. Of
  NGSolve's family, that machine needs `ngsolve-cuda` alone.
- A stage of a kind that runs one process asks for no GPU (§ 1.2). So the
  geometry job, and each family of a case's job other than its engine's,
  runs in its plain environment.
- Every case's job of a study in one engine asks the same tables (§ 1.2).
  So a stage two cases share, which lies in the first one's job
  ([`workflow.md`](workflow.md) § 3), runs where the other's job would run
  it.
- A stage that asks for GPUs, whose tool's family has no GPU environment,
  is refused at prep, `no-such-environment`, naming the family (§ 3).

#### One function chooses

One function chooses the environment a stage runs in: folder writing's
(§ 1.1). Every reader of where a stage runs takes its answer, and none
chooses again:

- the request it writes (§ 2);
- prep's warnings (§ 3, step 4);
- every view of a run folder: `study flow`, `case show` and the page's
  Runs.

A view reads it where § 1's one gatherer reads every fact of a stage: from
its folder once prep wrote it, which a finished stage keeps (below); for a
stage prep has not written yet, from where it is placed.

#### Where prep reads the table

Prep reads the table when it places a stage on the machine. The stage
placed is the stage, the environment its job uses of its tool's family, and
its folder: the run layer's own object (`jobs.writing.Placed`,
[`framework.md`](framework.md) § 7.1). Prep then writes the stage's
request, which names the environment by its name (§ 2). No stage, and no
stage's record, holds it ([`workflow.md`](workflow.md) § 4). A finished
stage keeps the environment its request names: prep uses it as it is (§ 3).

## 2. The request — `job.toml`

Prep writes a request, `job.toml`, into each stage folder and each job
folder (§ 3). A request holds only what its stage or job asks for, and
nothing about a machine. Its schema model, `jobs.request.JobRequest`, is
the authority for every field. `schema docs` renders it into
[`../formats/jobs.md`](../formats/jobs.md).

#### A stage's request

A stage's request runs one command in one environment. An Elmer solve's,
as prep writes it:

```toml
name = "solve-4d5e6f7a8b9c"            # its kind, and its ID's first 12 hexadecimal digits
environment = "elmer"                  # by name: the one its job uses of its tool's family (§ 1.3)
command = ["ElmerSolver", "case.sif"]
inputs = ["case.sif", "on_groups.json", "parameters.json"]   # copied into each run
programs = ["programs/engines/elmer/parser.py", "programs/stages/check_groups.py"]   # femkit's own, by their paths from femkit/ (§ 1.1)
outputs = ["results", "status.json"]   # what its tool promises; made read-only once checked
before = ["{python}", "{zip}", "programs/stages/check_groups.py", "on_groups.json", "{share:groups.json}", "before.json"]
check = ["{python}", "{zip}", "programs/engines/elmer/parser.py", "status", "parameters.json", "run.log", "messages.jsonl", "status.json", "checked.json", "outputs.json", "results"]
cut = ["ElmerGrid", "2", "2", "{share:mesh}", "-metis", "4"]   # its mesh cut for its ranks, in its own run (§ 4, block 11)
parser = "programs/engines/elmer/parser.py"   # a solve's: its engine's parser

[resources]
ranks = 4
threads = 2                            # per rank
gpus = 0                               # per node, a count; 0 states "no GPU"

[[shares]]                             # each file it takes from an earlier stage (below)
folder = "../../convert/9c1e…"
file = "mesh"
placed = true                          # under the fixed name its program reads it by

[[shares]]
folder = "../../convert/9c1e…"
file = "report.json"

[[shares]]
folder = "../../geometry/3f2a…"
file = "groups.json"
takes_from = ["../../convert/9c1e…", "../../mesh/77b0…"]   # from the geometry run its mesh was made from
```

A stage may state these too, as its kind, its part's script or its case's
loop asks:

```toml
one_process = true                     # its kind runs one process (§ 1.1)
imports = ["programs/compare.py"]      # a translate or an observe stage's: femkit's modules its part's script imports (§ 1.1)
sets = ["wavelength-500nm", "wavelength-600nm"]   # a solve's, where its case has a loop: a run of sets, each set's input in sets/<name>/ (§ 5.6)
loop = "engine"                        # a solve's, with sets: the engine runs them itself, in one engine run (§ 5.6)
```

A share may state `linked` too: the name it stands under in the run, where
the run holds another file of its own name (*What a run takes*, below).

- **Its environment is named, never an install.** Which install of it a run
  entered is the run's own record (§ 4, block 8), never a reason to stop
  ([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).
- **A solve names its engine's parser**, `parser`, by its path in
  `programs.toml`. The run script hands it to the monitor (§ 4, block 10),
  which reads the run's progress through it (§ 4.3). Where the engine runs
  a loop itself, the run door reads each of its sets through the parser too
  (§ 5.6).

#### A job's request

A job's request, in its job folder, lists its stages in order, by their
paths from its folder. It states the job's resources and the line the job
ends with, `next` (§ 1.2):

```toml
name = "size-0.05m-elmer"
stages = ["../../mesh/77b0…", "../../convert/9c1e…", "../../solve/4d5e…", "../../read/a1b2…", "../../observe/c3d4…"]

[resources]
ranks = 4
threads = 2
gpus = 0
wall = "02:00:00"
memory = "16G"                         # per node
partition = "<partition>"              # the queue, on a machine with a scheduler
qos = "<qos>"                          # where the record lists QOS for the partition

[[next]]                               # the study's closing step (§ 1.2)
operation = "result.show"

[next.request]
project = "laplace_square"
study = "potential_distribution"
engine = "elmer"
machine = "local"
```

#### What a request asks of the machine

A stage's request states its own counts alone. A job's states these
(§ 1.2):

- the largest counts its stages ask;
- its queue;
- its wall;
- its memory.

Every request is held to these rules:

- **Every resource is stated, and none is defaulted**
  ([`framework.md`](framework.md) § 4).
  - `ranks`, `threads` and `gpus` are always stated.
  - A job's `wall`, `memory` and queue are stated on a machine with a
    scheduler.
  - On a machine without one, the queue and memory are not read (§ 3,
    step 3), and a stated wall is the job's own, which its runs are told
    (§ 4, block 9). So one request serves a cluster and the workstation.
- **One node.** A job runs on one node. `memory` and `gpus` are stated per
  node, as the record measures nodes and the scheduler grants them.
- **A GPU ask is a count.** No field names a card
  ([`framework.md`](framework.md) § 4).
- **One spelling each.**
  - `wall` is `[D-]HH:MM:SS`, with at least three parts. `04:30` is
    refused, because a scheduler reads it as four minutes thirty.
  - `memory` is a positive whole number with its unit: `K`, `M`, `G`, `T`
    or `P`. A bare number is megabytes to SLURM, and `--mem=0` means the
    whole node.
- **`partition` and `qos` together name one of the machine's queues**
  (§ 9.1). Which queue to spend the wall time in is the person's to judge.
- **Process counts, threads and GPUs are the run's alone.** Prep fixes them
  in the request from the study's tables. They never enter a stage's record
  ([`workflow.md`](workflow.md) § 4).
  - So a mesh an engine needs cut for its process count is cut in the
    solve's own run, for the count prep fixed.
  - The cut is written there, never into the mesh it links: Elmer's, by its
    `cut` (§ 4, block 11).

#### Its placeholders

A request's `command`, `before`, `check` and `cut` may name three
placeholders of the core's one grammar ([`core.md`](core.md) § 2.1):

- **`{python}` is the environment's own `python`**, the one block 8
  verifies (§ 4;
  [ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)
  decision 5).
  - So a command never finds a `python` on `PATH`, where a site's `python`
    can stay first after an activation.
  - Its name is declared in `femkit/definitions/stages.py`, the lowest
    layer that reads it. The request reading it from there, so that it is
    declared once, is not built yet (plan § 4, J).
- **`{zip}` is the run's copy of femkit's zip**, which starts the program
  its next word names (§ 1.1).
- **`{share:NAME}` names a file the stage takes**, by the name it stands
  under in the run: its own, or its share's `linked` (below). It names the
  file's link in the run (§ 4.1).

These are refused when the request loads:

- any other placeholder;
- an argument to `{python}` or `{zip}`;
- a `{share:NAME}` that names no file the request takes.

#### What a run takes

What the person brings is copied; what the workflow made is taken
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)
decision 10).

- **Copied.** An input is a file of the stage folder, copied into each run.
  Every such file is a real copy, since a link dangles once a folder is
  synced elsewhere, and an engine may write into a file it continues from.
- **Taken.** A file another stage made, such as a geometry or a mesh, is
  taken from that stage.
  - The request names the stage's folder and the file, never a run of it.
  - The opener links the file into the run from that stage's newest
    finished run, when the run starts (§ 4.1).
  - An older run never stands in
    ([ADR 0027](../decisions/0027-the-translation.md) decision 9).
- **Linked.** Each taken file is a symbolic link in the run, relative, so
  it holds wherever the run folder moves.
  - It is read in place.
  - Its SHA-256 is checked against its run's `outputs.json`. That run's
    check made it read-only when the run finished.
  - A link read in place is never written over, so a file the stage gives
    under the same name stands apart from it (below).

An output whose artifact is a folder, such as Elmer's mesh, is taken file
by file. Each file is recorded in `outputs.json` by its path from the run.
The run holds the folder as a folder of its own, with a link to each file
(§ 4.1). How ElmerSolver reads a mesh linked in, and where it writes beside
it, is [`translation.md`](translation.md) § 14.2's.

**A taken file's name in the run** is fixed by prep and written into the
request. One rule says it, `documents.in_run`, which the request, the
opener and the run script share. The run's `shared.json` records it
(§ 5.1).

- **A placed file** stands under its own name, which its program reads it
  by, as ElmerSolver reads its mesh as the folder `mesh`. Where the run
  holds that name already, prep refuses it, `placed-twice`.
- **A file not placed** stands under its own name. Where the run holds
  another file of that name, its role in its stage stands before it, as a
  folder: the share's `linked`. That other file is one of these:
  - what the stage gives;
  - an input;
  - another file the stage takes.
- So the pass-through, which gives the `mesh.msh` it passes on, takes the
  script's `mesh.msh` as `given/mesh.msh`, and its program is handed that
  name ([`workflow.md`](workflow.md) § 2.3).

**A file taken from the run another run took from.** Where a file must come
from the run another run read, its share lists the folders of the stages
whose runs lead to it, `takes_from`. Which roles take so is
[`workflow.md`](workflow.md) § 2.1's (*The run it takes from*).

- The opener reads a run of the first of them, as above.
- That run's `shared.json` names the run it took of the next, and so on, to
  a run of the share's own folder.
- The file is taken from the run so named, never from its stage's newest
  run.

An Elmer solve's run takes its files this way, its `groups.json` from the
geometry run its mesh was made from:

```mermaid
flowchart LR
  F["the solve's stage folder"] -->|"case.sif and each other input, copied"| R["the solve's run"]
  C["the conversion's newest finished run"] -->|"mesh and report.json, linked"| R
  C -.->|"its shared.json names"| M["the mesh run it read"]
  M -.->|"its shared.json names"| G["the geometry run it read"]
  G -->|"groups.json, linked"| R
```

**The run each file was taken from is recorded**, in the run's
`shared.json` (§ 5.1). So a run says which run it read, however many runs
that stage has later
([ADR 0027](../decisions/0027-the-translation.md) decisions 5, 9).

**`--from RUN`** names another run to take from, in place of that stage's
newest finished run.

- `job launch` and `bash job.sh` pass it on to the opener of each stage
  that takes from that run's stage (§ 4.2).
- Any run of it may be named, finished or not. One not finished is a
  warning, `from-unfinished`. A launch's warning names its state (§ 5).
- A file taken through it follows from it.

#### `before` and `check`

`before` and `check` are femkit's own programs, run in the same
environment and the same run as the command.

- **`before` runs before the command.** Where it does not exit 0, the
  command is not run, and `ended.json` records its status and its reason,
  *stopped before the command*.
  - The program writes its own verdict, `before.json`: whether it passed,
    and its reason, a code and its sentence, as a check's is.
  - The check then runs, as after any failure.
  - A solve's groups check is one such program
    ([`geometry.md`](geometry.md) § 5.1).
- **`check` is the tool's verdict.** It runs after the command, however
  the command ended.
  - It is given the inputs, what the command left, and the command's exit
    status in `FEMKIT_COMMAND_STATUS`.
  - So a failed solve's check reads what its engine left, through the
    engine's parser, and says why it failed: Elmer's log, or the run's
    messages for an engine whose input is a program
    ([ADR 0027](../decisions/0027-the-translation.md) decision 11;
    [`translation.md`](translation.md) § 13.3).
  - A check never passes a run whose command did not exit 0.

A check writes two records, in the shapes `femkit/programs/documents.py`
declares:

- its verdict, `checked.json`: passed, or failed with its reason. A passed
  run may carry warnings, each with its code and sentence, which every
  reader shows beside the run's `finished`. A solve whose solver did not
  converge carries one, `not-converged`
  ([`translation.md`](translation.md) § 13.8);
- when passed, each output's SHA-256, in `outputs.json`, for exactly the
  outputs the request lists. An output may be a folder, as an artifact
  type may be ([`workflow.md`](workflow.md) § 2.2). It is recorded file by
  file, each by its path from the run, with at least one file.

It then makes the outputs read-only. A check that only exits 0 leaves its
run `failed` (§ 5.2). How the command ended and what its tool's check found
are two facts, in two files. So a geometry script that exits 0 having made
no geometry reads `failed`.

#### A prepared case's request

A prepared case's request, with customizations, lists each input with its
SHA-256 and whether it was generated or customized
(`{ path = "case.sif", sha256 = "…", origin = "customized" }`). It lists the
steps to run before and after the command (`steps.before`, `steps.after`),
and prep refuses an input whose hash differs, `input-changed`. That is not
built yet (plan § 4, M8; [`models.md`](models.md) § 8).

Without customizations, every input is femkit's own text. Each input's
SHA-256 lies in the folder's `prepared.json`, and a run of an input changed
since is refused, `prepared-changed` (§§ 3, 4.1).

## 3. Preparing — what `study prep` does for each folder

`study prep` is the one command that prepares
([`workflow.md`](workflow.md) § 7). It prepares each stage folder and each
job folder it writes, by the steps below.

- **It plans before it writes.** Every step runs in prep's plan, before
  anything is written. So every refusal comes first.
- **A refusal writes nothing.** *Its refusals*, below, lists each.
- **What the record says the machine cannot do is never a refusal.** It is
  shown as a warning, and the folder is prepared as asked. A missing
  statement, or one that contradicts the record, is refused
  ([`framework.md`](framework.md) § 4).
- **Nothing here probes a machine.**

Step 2 runs once for the whole prep, as its machine step
([`workflow.md`](workflow.md) § 7, step 5). The other steps run for each
folder, in its folder writing, step 6 there. Step 4 is a stage folder's
alone, and step 5 a job folder's alone.

#### Step 1 · Request

For a prepared case (§ 2), prep refuses an input whose SHA-256 differs from
the request's, `input-changed` (not built yet, plan § 4, M8).

#### Step 2 · Machine

**The machine** is the one `--machine` names. Without `--machine`, it is
the machine whose run folder of the study keeps a copy naming this
machine's identity (§ 1). With none such, it is `local`, this machine's own
record, `<config>/machine.toml`, where no record of another machine is in
`<config>/machines/`. Where a record of another machine is there, prep is
refused, `machine-unchosen`, and lists every record with the `--machine`
line for each. Being asked costs one flag; preparing for the wrong machine
costs a queue wait.

**The record prep reads** depends on how its run folder is found.

- **For a run folder whose copy names this machine's identity** (§ 1),
  found so or named by `--machine`, prep reads the record of its machine's
  name, where this machine keeps one. Where it keeps none, prep reads this
  machine's own record, where that names the same identity, and the run
  folder's copy otherwise.
- **For any other run folder**, prep reads the record of its machine's
  name. Where there is none, prep is refused, `no-record`.
  - For a machine `--machine` names, the refusal names `job machines`, and
    `job probe --write --name NAME` on that machine, with no `--name` for
    `local` (§ 9.3).
  - For `local`, chosen without `--machine`, it names the steps that write
    the record: `config init` while its activation is unset, then
    `job probe --write`.

The record is held to these:

- A record, or a copy, that does not load is refused with its reason. It
  is never replaced by the next source. For a run folder found by its
  identity, this machine's own record that does not load is passed over
  for the copy: its refusal there is not built yet (plan § 4, J).
- A record of this machine that is `stale` (§ 9.3) is refused, where prep
  reads it from its file. A prep that reads the copy asks nothing more of
  the record.
- A run folder whose copy names another machine than the record prep
  reads is refused, `machine-differs`, naming both (§ 1).
- The record must state its activation, `activation.preamble` and
  `activation.command`, and name a manager kind femkit has. Otherwise prep
  is refused, `setting-unset` or `manager-unknown`.

**The folder's own copy of its machine's record**, `machine.toml`, is
taken at the folder's first prep, from the record prep reads. No later
prep or probe changes it
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)
decision 14). Another machine is another run folder (§ 1), never another
copy in the same folder. These read the copy, as the record of the
machine the folder is for:

- a launch, which refuses a job prepared for another machine,
  `not-this-machine`, and reads its scheduler kind from it (§ 5);
- each run, whose opener checks the copy unchanged against
  `prepared.json`;
- each next step femkit composes for a folder, which carries the machine
  the folder was prepared for where that is another machine (§ 1);
- every command that takes the machine, which holds the run folder to it
  (§ 1).

**Which record each step reads.** The steps whose outcome runs read each
folder's own copy: the refusals of step 3, and the scripts of step 6 with
the activation and the manager they enter by. The steps whose outcome is
only shown read the machine's newest record: the environments of step 4
and the fit of step 5.
So a folder prepared before an environment was rebuilt, or before the
machine was probed again, says what the machine holds now, and runs what
it was prepared for. That split is not built yet (plan § 4, J): every step
reads the record above.

#### Step 3 · Statements

Each of these is refused:

- a resource table the study lacks for a stage's kind,
  `resource-unstated`;
- `one_process` with `ranks` other than 1, `one-process` (§ 1.1);
- a scheduler kind femkit does not know, `no-such-kind`;
- with a scheduler, a job's `wall` or `memory` stated nowhere,
  `resource-unstated`;
- with a scheduler, no queue named, or a record that lists no queues,
  `queue-unstated`. The latter names the probe that renews the record;
- with a scheduler, a (partition, QOS) pair that is not one of the
  record's `queues`, `queue-unknown`. The refusal lists the record's
  queues, with the request's fit on each.

A resource spelt otherwise than § 2 says is refused before, when the
study's file does not load, `unloadable` ([`workflow.md`](workflow.md)
§ 7). Without a scheduler, prep says of a job's memory and queue that they
are not read, `not-read`.

#### Step 4 · Environment

This step looks at the environment each stage's request names: the one
its job uses of its tool's family (§ 1.3). It chooses none itself. It reads
the record's `environments`, which is `env list` on that machine as of the
record's `measured` time (§ 9.1). It observes each environment's state
there from the facts the record holds. Each of these is a warning:

- the environment is not installed there, `not-installed`, with the
  command that installs it;
- it is in a state other than `ready`, `not-ready`;
- for a stage that asks for GPUs, its environment is not GPU-qualified,
  `not-gpu-qualified` ([`envs.md`](envs.md) § 6.5).

Each warning names what settles it on that machine: the observed state's
own next steps from the environment table ([`envs.md`](envs.md) § 2.2), or
`env validate NAME --gpu` on a GPU node.

- Where the record could not list environments, nothing is said.
- Where the record is this machine's, an environment whose state here now
  differs from the record's is said, `record-environments`, with the probe
  that renews the record.
- The run script stops, saying so, if the environment is not there (§ 4).
- Whether an environment was built for another platform than a
  partition's nodes is shown with the scheduler's targets (not built yet,
  plan § 4, M4).

#### Step 5 · Fit

This step shows how each job's request sits on the record, since one node
must hold all of it.

- **With a scheduler**, it goes node group by node group of the named
  partition. It shows how many nodes hold the whole request, of how many,
  as a share never rounded to none or all.
  - The whole request is `ranks × threads` cores, the memory, and the
    GPUs, counted whatever their type.
  - It shows every limit of the queue the request is over, with its
    numbers, `over-queue`.
  - Where no node holds the request, it shows which node groups lack what,
    each lack once, `fits-no-node`.
- **Without a scheduler**, it shows the `host`. A request for more cores
  or GPUs than the host has is a warning, `over-host`.

A misfit is a warning, and the request is never changed. A limit the
record does not state, or states as `unlimited` or `unknown`, is not
counted ([`framework.md`](framework.md) § 4).

#### Step 6 · Render

Prep renders each stage's `run.sh` (§ 4), and each job's `job.sh` (§ 4.2)
and, on a machine with a scheduler, its `submit.sh` (§ 4.4). Each is
rendered from its request and the record step 2 reads (§ 9):

- a `run.sh` from the machine's name, its scheduler's kind, its identity,
  its manager and its `settings`;
- a `job.sh` and a `submit.sh` from the machine's name, its scheduler's
  kind and its identity.

Rendering holds to these:

- `submit.sh` is written without its scheduler's header, which is not
  built yet (plan § 4, M4). Prep says so, `no-header`.
- A run script enters its environment by the record's activation, with the
  manager it names (§ 4, block 7). An activation command that has no form
  in its manager's kind is refused, `activation-unusable`.
- A stage that asks for more than one rank, in an environment on no MPI,
  is refused, `no-mpi`. Only an environment whose toolchain has an MPI
  starts several ranks ([`envs.md`](envs.md) § 3.3).

#### Step 7 · Commit

Each folder's plan is one `jobs.prepare.Writing`: its request, and the
files prep writes beside it:

- the record's copy, on the folder's first prep (step 2);
- for a stage, femkit's zip (§ 1.1) and its run script;
- for a job, its `job.sh` and, with a scheduler, its `submit.sh`;
- `prepared.json`, last.

A new folder is written whole, with its request and its inputs, by the one
writer, `jobs.folders.write` (§ 1.1). Into a folder there already,
`jobs.prepare.commit` writes its request first, then these, in this order.

`prepared.json` is the one record of a folder's preparation. A stage's
record holds none of it ([`workflow.md`](workflow.md) § 4). Its fields are
[`../formats/jobs.md`](../formats/jobs.md)'s:

- the machine;
- the resolved resources;
- the SHA-256 of the request as prepared, and of each other file prep
  wrote or a run copies;
- for a stage, its environment and its job.

The opener checks each run's copies against it (§ 4.1).
[`framework.md`](framework.md) § 5.1 maps it beside every other
fingerprint.

#### Preparing again

Preparing again a job folder whose job does not go (§ 1.2), or a stage
folder whose task is `prepare` (§ 5.5), writes its request and its
prepared files again, where any of them differs from what this prep makes:
a stage's zip, made again from femkit's code (§ 1.1), and its scripts. A
finished stage is used as it is, below.

- Earlier runs keep the copies they ran, and each keeps its copy of
  `prepared.json` (§ 4.1).
- So a prepared folder runs what it was prepared with. A femkit update
  reaches it only through a prep.

#### A finished stage refreshed

Prep uses a finished stage as it is (§ 5.5, `use`), and refreshes its
programs to femkit's current code:

- its zip, of the programs and the modules its own request names;
- its run script, rendered from that request for the machine, by the
  record step 2 reads, and for the environment its `prepared.json` names,
  as prep renders every run script;
- its `prepared.json`, recording both new SHA-256s.

The run script and the programs it runs are one piece of femkit's code in
two files, so they are refreshed together and always fit.

- **Nothing else of its folder is written.** These stay:
  - its request and its inputs;
  - its machine's copy;
  - its record and its stage ID.

  Each earlier run keeps its own copy of the zip, the run script and
  `prepared.json`, so its history stands.
- **A stage is left as it is**, zip and run script together, where one of
  these holds:
  - its request or its `prepared.json` does not read;
  - its request names a program or a module femkit holds no more;
  - its run script can no longer be written from its request.
- **A refreshed stage runs the newer code only once its job is launched
  with `--cold`**, which runs it again (§ 5). A plain launch keeps it.
- **Its state says so.** Where the stage's folder holds that newer code,
  its state, `refreshed`, offers its job's launch with `--cold` (§ 5.5;
  [ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).

#### Its refusals

| refusal | kind · code | subject | next step |
|---|---|---|---|
| Two run folders of the study name this machine's identity, and no machine is named. | `Unstated` · `machine-unchosen` | `--machine` | The command again, with `--machine` for each. |
| No machine is named, and a record of another machine is there. | `Unstated` · `machine-unchosen` | `--machine` | The command again, with `--machine` for each record. |
| `--machine` names no record there is. | `UsageError` · `no-record` | `--machine` | `job machines`, then `job probe --write --name NAME` on that machine, with no `--name` for `local`. |
| This machine has no record of its own, `<config>/machine.toml`. | `Unstated` · `no-record` | `local` | `config init` while its activation is unset, then `job probe --write`. |
| A record, or a copy, does not load. | `DefinitionError` · `definition-invalid` | The file. | None: for a record of another schema version, its sentence names the probe that rewrites it. |
| This machine's record, read from its file, is `stale` (§ 9.3). | `Refused` · `stale` | The record. | What its state allows. |
| A run folder's copy names another machine than the record prep reads (§ 1). | `Refused` · `machine-differs` | The run folder. | `job machines`. |
| The record's activation is unset. | `Unstated` · `setting-unset` ([`config.md`](config.md) § 3.2) | The first setting unset. | `config init` on that machine, which asks for it, then `job probe --write`. |
| The record names a manager femkit has no kind file for. | `Unstated` · `manager-unknown` | The record. | `job probe --write`. |
| The record names a scheduler kind femkit does not know. | `UsageError` · `no-such-kind` | The kind. | None. |
| The study has no resource table for a stage's kind. | `Unstated` · `resource-unstated` | The table. | `project check`. |
| With a scheduler, a job states no `wall` or no `memory`. | `Unstated` · `resource-unstated` | The key. | None. |
| With a scheduler, a job names no queue. | `Unstated` · `queue-unstated` | `resources.partition` | None. |
| With a scheduler, the record lists no queues. | `Unstated` · `queue-unstated` | `resources.partition` | `job probe --write`. |
| A job names a queue the record does not list. | `Refused` · `queue-unknown` | `resources.partition`, or `resources.qos` where the partition is listed. | None. |
| A request states `one_process` with `ranks` other than 1. | `Refused` · `one-process` | `resources.ranks` | None. |
| A stage asks for more than one rank in an environment on no MPI. | `Refused` · `no-mpi` | `resources.ranks` | None. |
| The record's activation command has no form in its manager's kind. | `UsageError` · `activation-unusable` ([`envs.md`](envs.md) § 3.8) | `activation.command` | Each of the kind's forms, by `config set` on that machine, then `job probe --write`. |
| With a scheduler, a job's stages' tables name different queues (§ 1.2). | `Refused` · `queue-differs` | The study's tables. | None. |
| A prepared case's input's hash differs. | `Refused` · `input-changed` | The input. | `study prep`. |
| A file taken under its fixed name, `placed`, is a name the run holds already (§ 2). | `UsageError` · `placed-twice` | The role it is taken for. | None. |
| No environment or program has that name. | `UsageError` · `no-such-environment`, `no-such-program` | The name. | `env list`, for an environment. |
| A stage asks for GPUs, and its tool's family has no GPU environment (§ 1.3). | `UsageError` · `no-such-environment` | The family. | `env list`. |
| A lock prep takes is held. | `Busy` · `held` | The project, or a folder prep writes. | The commands that end its hold ([`core.md`](core.md) § 5). |

- `queue-differs` is not built yet (plan § 4, M4).
- `input-changed` is not built yet (plan § 4, M8).

A stage folder that a job going holds is never prepared: prep leaves it to
that job (§ 5.5).

## 4. The run script

The run script, `run.sh`, is one stage's script. Prep writes it in the
stage folder (§ 3, step 6), and `job.sh` starts it there (§ 4.2).

#### What it reads

- **It takes no count as an argument.** The request is the one source of
  the counts, which prep writes into the script.
- **It reads only four things:**
  - what its job tells it: the scheduler's grant, the job's wall, the
    job's start and that start's number (§§ 4.2, 4.4);
  - its stage folder's prepared files;
  - through the opener's links, the files its stage takes (§ 4.1);
  - through the opener, its environment's manifest, which names the
    install it entered (block 8).

#### Its run, and the records the scripts write

It opens its own run. It makes `run-NNN`, the next free number, and
changes into it, before anything else is written. Its start record and its
log open before it enters its environment, so a failed activation is
written in the run
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 6). Everything else that arranges files is the opener's, in
Python (§ 4.1).

§ 5.1 says what each record a script writes tells: a run's
`started.json` and `ended.json`, and a job's start and end records.

#### What it says when it stops

What the run script and `job.sh` say when they stop is the catalogue's
`[stops]` (`femkit/data/jobs/files.toml`, § 1.1).

- `[stops]` holds every reason a script stops with, each by its name.
  Among them are a wrong argument or folder, and an environment that is
  not there.
- Each reason's sentence is said there. No such sentence is written in
  code. `schema docs` renders each reason with its sentence into
  [`../formats/jobs.md`](../formats/jobs.md).
- The values a sentence names are filled in as the script is written, or
  expanded as it runs. A sentence may name only the values its reason
  gives.
- A script that would stop for a reason the catalogue lacks, or with a
  sentence naming a value its reason does not give, is not written:
  `DefinitionError` at the catalogue's key, `stops.<reason>`.

#### Its blocks

Its blocks, in order, form a closed list. Adding one is a change to this
contract.

| # | block | what it does |
|---|---|---|
| 1 | Its arguments | It runs in strict mode, in its own stage folder, and reads its arguments. |
| 2 | Make the run | It makes `run-NNN`, the next free number, and changes into it. |
| 3 | `started.json` | It writes the run's first record, its address. |
| 4 | The run's log | It tees its output and its errors into `run.log`. |
| 5 | Traps | It sets the trap that writes a failure into the run, and the handler of every stop signal. |
| 6 | The GPUs asked for | Where the request asks for GPUs, it records the driver's GPU model, and stops where no device is visible. |
| 7 | Start clean, and enter the environment | It starts clean, then enters the environment by the machine's preamble and activation. |
| 8 | Verify the environment, and open the run | It verifies the environment it entered, then runs the opener. |
| 9 | Variables and the wall | It exports the environment's thread and fixed variables; the job's wall reaches it from `job.sh`. |
| 10 | The monitor | It starts the monitor beside the run. |
| 11 | The command | It runs the cut where one is stated, then `before`, then the command. |
| 12 | The check | It runs the check, however the command ended. |
| 13 | `ended.json`, and the end | It records how the command ended, asks whether the run finished, and exits. |

The diagram below shows the blocks in order, and where a stop leads.

```mermaid
flowchart TD
  B1["1 · its arguments"] --> B2["2 · make run-NNN"]
  B2 --> B3["3 · started.json"] --> B4["4 · the run's log"]
  B4 --> B5["5 · traps"] --> B6["6 · the GPUs asked for"]
  B6 --> B7["7 · start clean, enter the environment"]
  B7 --> B8["8 · verify it, run the opener"]
  B8 -->|"--dry-run"| D["say what it would run, exit 0"]
  B8 --> B9["9 · variables and the wall"] --> B10["10 · the monitor"]
  B10 --> B11["11 · the cut, before, the command"]
  B11 --> B12["12 · the check"] --> B13["13 · ended.json, then finished.json"]
  B13 --> X["exit: the status ended.json records,<br/>or 1 where the check did not pass"]
  B1 -.->|"a wrong argument or folder"| R["said, exit 1, no run made"]
  B6 & B7 & B8 -.->|"a reason to stop"| T["the exit trap writes ended.json:<br/>stopped before its end"]
  S["a stop signal, once block 5 set its handler"] -.-> H["logged, exit 128 + its number,<br/>no ended.json"]
```

#### Block 1 · Its arguments

The script runs in strict mode, `set -euo pipefail`. It runs in its stage
folder, which it checks: started elsewhere, it says so, `elsewhere`, and
exits 1. It takes these arguments, each once:

- `-h` or `--help` prints its usage, and it exits 0;
- `--from RUN` names a run to take from, which it passes on to the opener
  (§ 4.1). A `RUN` that is no folder there stops it, `from-missing`;
- `--cold` runs every set of a run of sets anew (§ 5.6);
- `--dry-run` is **the one dry-run grammar**
  ([ADR 0027](../decisions/0027-the-translation.md) decision 11).

Any other argument, or one given twice, is refused with its usage, exit 1.
These stops come before any run is made, so they are said on standard
error alone.

**A dry run** makes no run. Blocks 2 to 5 pass, writing nothing. At the
end of block 8, it says what the script would run, and exits 0.

#### Block 2 · Make the run

It makes `run-NNN`, the next number no folder holds, by one make that fails
where the folder is there already, and takes the next number then. So two
starts never share one run: **a run is one start**. It changes into the
run, the script's one change of folder. A dry run makes no run, and stays
in its stage folder.

#### Block 3 · `started.json`

It writes `started.json`, the run's first record. It is **the run's
address**, by which femkit asks once whether the run still goes. Beside
the address, it records what its job tells it, from these variables
(§ 5.1 says what each field tells):

- the wall, `FEMKIT_WALL_S`, where it is told one (§ 4.2);
- the number of the job's start it runs in, `FEMKIT_JOB_START_NUMBER`
  (§ 4.2);
- what the scheduler granted, in femkit's names, `FEMKIT_JOB_*` (§ 4.4).

It then sets `FEMKIT_JOB_STARTED`, the job's start in epoch seconds: the
one `job.sh` set, or now where none was set. A dry run records nothing.

#### Block 4 · The run's log

The script's standard output and its errors are teed into `run.log`, so a
scheduler's output file holds them too
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md),
alternatives). A dry run opens no log.

- **A `PIPE` from the tee is handled.** Its handler appends its line to
  `run.log` directly, and ignores `PIPE` from then on. Otherwise a stop
  that kills the tee would kill the script by a broken pipe.
- **The lines a stop writes are appended to `run.log` directly too.**
- **`PIPE` is handled, never ignored from the start.** An ignored signal
  is inherited by every child, the command included, where a handled one
  is reset to its default.

That handler is not built yet (plan § 4, J): the script ignores `PIPE`
from its start.

#### Block 5 · Traps

A dry run sets no trap. A start sets these:

- **One exit trap**, which runs however the script ends.
  - Where the script stopped on its own before writing `ended.json`, the
    trap writes it, with that status and its reason, *stopped before its
    end*. The script stops on its own where a block failed under
    `set -e`, or where it stopped with a reason, a failed activation or a
    failed opener among them. So a failure is always written in the run.
  - It then stops the monitor, where block 10 started it, and waits up to
    10 seconds for its closing lines. Within the same 10 seconds, it
    first waits for the monitor to have opened its log, so a run that ends
    at once still leaves a closing record (§ 4.3).
- **One handler for every signal that stops a run**: HUP, INT, QUIT,
  ALRM, TERM, XCPU, XFSZ, VTALRM and PROF. It logs the signal, and exits
  128 + its number, **without** `ended.json`
  ([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)
  decision 6). A forced stop is told by the scheduler, by the job found
  gone, or by the monitor's closing record (§ 5.2), never by a record the
  script writes.
- **USR1 and USR2** are logged, and the run goes on.

#### Block 6 · The GPUs asked for

With `gpus > 0`, it adds the GPU model the driver reports to
`started.json`, with no count. What is visible is read from the
scheduler's GPU grant, else `CUDA_VISIBLE_DEVICES`, else the driver's own
list. With no device visible, it stops with that reason, `no-gpu`.

**It applies to a dry run.** The model is printed rather than recorded. A
dry run where no device is visible stops as a start would, saying why,
exit 1.

#### Block 7 · Start clean, and enter the environment

**It starts clean**, as every process femkit starts for an environment
does ([`envs.md`](envs.md) § 5.1). It is started in its job's shell, which
the scheduler, `job launch` or the person started. It runs, as shell, the
lines `envs/start.py` writes from `process.toml` and from the scheduler
kind's `passes` and `functions`:

- of that shell's variables, it keeps only those the declared start
  passes, with the job variables its scheduler kind declares;
- `PATH` is the system's own;
- the shell's functions stay, a batch job's `module` among them, and only
  those the scheduler kind declares stay exported.

**Then it enters the environment**
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)
decision 5). In order:

1. **The checks before the preamble.**
   - Every absolute path that a bare `source X` or `. X` line of the
     preamble names is checked readable. A missing one stops the run,
     naming it, `unreadable-source`. So a preamble written for another
     machine fails here, not halfway. A relative path, or one built from a
     variable, is left as written.
   - For an activation by a shell function, such as `conda activate`, the
     manager the record names must be there, or the run stops, naming it,
     `no-manager`.
2. **The machine's preamble**, `activation.preamble`, from the record's
   `settings`, verbatim, with unset variables allowed, `set +u`, while
   `-e` stays on. A site's or a package's activation scripts read
   variables that may be unset.
3. **The machine's activation** of the environment by its name with the
   manager, `femkit-<name>` ([`config.md`](config.md) § 3.1;
   [`envs.md`](envs.md) § 3.1), in each form as [`envs.md`](envs.md)
   § 5.4 says:
   - for a shell function, the manager kind's own hook, `activate.hook`,
     is evaluated first;
   - for the activate script, `source activate`, a script that nothing
     put on `PATH` after the clean start stops the run, saying so,
     `no-script`.
4. **`set -u` again.**

A failed activation stops the run, naming the environment,
`no-environment`, and is written in the run (block 5). After the
activation, nothing is filtered.

#### Block 8 · Verify the environment, and open the run

**It verifies the environment entered.** Where any of these fails, the
script stops with its reason:

- The variable the manager kind's activation sets (`activate.active`,
  [`envs.md`](envs.md) § 3.8), `CONDA_PREFIX` for conda, names an
  environment whose last step is the name entered: `wrong-environment`.
- The environment's own `python`, `$CONDA_PREFIX/bin/python`, is there:
  `no-python`. It is `{python}` from here on (§ 2).
- The command's program resolves inside the prefix, and so does the
  launcher where `ranks > 1`, the first word of its environment's launch
  line ([`envs.md`](envs.md) § 3.3): `not-found` or `outside`.

**Then it runs the opener** on `{python}`, from the stage folder's zip
(§ 4.1). This is the run's one check that femkit's programs load here.
Where the opener does not exit 0, the script stops with the opener's
reason. From then on, `{zip}` is the run's own copy of the zip.

**The install it entered.** The opener hands back the install the run
entered, read from the prefix's manifest, `<prefix>/.femkit/manifest.json`
([`envs.md`](envs.md) § 4.3):

- its install fingerprint;
- its lock's SHA-256;
- the version its environment's command stated.

It reads those three keys by name and nothing else of the manifest, so the
envs domain's model of it may add fields freely. That reading is a named
copy of the model's names ([`framework.md`](framework.md) § 5).

- The run script adds the three to `started.json` as `install`, as it
  adds a GPU's model (block 6), so the record keeps its one writer.
- The run's log names the install it entered.
- A manifest missing or not read is recorded so, with why, and the run
  goes on.
- The run never stops on the install: it is a fact of the run
  ([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)
  decision 2).

**The dry run.** With `--dry-run`, the opener says what it would copy and
link, and the install it would record, and writes nothing. The script then
says what it would run, and exits 0. It says:

- what runs before the command, where the request states `before`, with
  each input of the folder its words name, printed whole: each set's own,
  for a run of sets. A solve's groups check is such a program, so its
  `on_groups.json`, what it holds to the built geometry, is printed whole;
- the command as it would start it, through its environment's launch line
  where it would;
- the check;
- each count, and its source;
- the wall it is told;
- the environment it entered, its prefix and its `python`, with the
  preamble's lines and the activation's;
- each file it takes, and from which stage;
- for each input femkit rendered, each entry with the origin femkit wrote
  directly above it, and the parameters block, read by their markers
  ([`translation.md`](translation.md) § 7.6).

What a dry run says was found where it would run, after the preamble and
the activation. A dry run stops where a start would stop, from block 6
on, saying why and writing nothing.

#### Block 9 · Variables and the wall

- **The environment's variables.** It exports each of the environment's
  `thread_variables`, set to `threads`, and its `fixed_variables`, set to
  their values ([`envs.md`](envs.md) § 3.4). An engine's own settings are
  its environment's, which its activation and its definition give
  ([`envs.md`](envs.md) § 5.4).
- **The wall.** A run is told its job's wall, in seconds, as
  `FEMKIT_WALL_S`, counted from `FEMKIT_JOB_STARTED`. `job.sh` exports
  the wall, where the job has one, and its start, each once, for every
  stage (§ 4.2).
- **Whether an engine can stop on the wall** is not measured.

#### Block 10 · The monitor

It starts the monitor (§ 4.3) on `{python}`, from the run's zip, at
`nice 19`, in the background. It hands the monitor:

- the run script's own PID, to watch;
- the cores the run uses, `ranks × threads`;
- the GPUs it asks, where it asks any;
- inside a scheduler's job, that it runs in one;
- the records a set's word is read from (§ 5.6), the run's own
  `ended.json` and `checked.json` among them, which its closing `[STATUS]`
  reads;
- where the request names a `parser` (§ 2):
  - that parser, by its path in the run's zip;
  - the run's messages;
  - the monitor's records, `progress.json` and `reading.json`;
  - for a loop, its sets and how the loop runs;
  - for a run of sets, the run's index, `sets.json`, which says the sets
    taken over (§ 5.6).

Its start, and any error loading it, are written to `run.log`.

#### Block 11 · The command

It runs these in order, each only once what ran before it exited 0:

1. **The cut**, where the request states one and `ranks > 1`, as Elmer's
   solve does. The cut is its engine's route's
   ([`definitions.md`](definitions.md) § 4). Its output goes to the run's
   log. It writes its `partitioning.<N>/` into the run's own mesh folder,
   beside the linked files, never into the conversion's run (§ 4.1).
   Where it does not exit 0, its status and its reason, `cut-failed`, are
   kept for block 13.
2. **`before`**, where the request states it, on `{python}`, its output
   to the run's log. Where it does not exit 0, its status and its reason
   are kept for block 13, and the command is not run (§ 2).
3. **The command**, as a child, through its environment's launch line
   where `ranks > 1` ([`envs.md`](envs.md) § 3.3). Its output goes to the
   run's log, and its exit status is kept. Under a scheduler, no binding
   or mapping options are added: the scheduler has placed the job.

Either way, the script goes on to block 12.

- **A run of sets** runs the cut once. The run then takes over each set
  done in its newest run, and runs each other set in turn, in its own
  folder, with its own `before`, command and check (§ 5.6).
- **For a prepared case**, the steps its request lists run before and
  after the command, each with its own log ([`models.md`](models.md)
  § 8.3; not built yet, plan § 4, M8).

#### Block 12 · The check

When the request states a `check`, the script runs it, however the
command exited. It runs on `{python}`, with the command's exit status in
`FEMKIT_COMMAND_STATUS`, and its output goes to `check.log`.

- What it reads and writes, and when it passes, are § 2's (*`before` and
  `check`*). A solve's check also writes the effective parameters into
  `check.log` ([`translation.md`](translation.md) § 14.1).
- The script records nothing of the check. It keeps the check's exit
  status, 0 where it held, for block 13.
- For a run of sets, each set's check ran in its own folder (block 11).
  The run's own verdict and outputs are then written from its sets
  (§ 5.6). Where the run's blocks before its sets, the cut among them,
  exited 0, that writing's exit is the run's status.

#### Block 13 · `ended.json`, and the end

It writes `ended.json`: how the command ended, with the reason a step of
block 11 kept (§ 5.1). Then, with the environment still entered, the one
reader of "finished" (§ 5.2) reads the run's records on `{python}`. Where
the run finished, it writes its answer, `finished.json`. These are the
script's last acts.

It exits with the status `ended.json` records, or with 1 where that was 0
and the check did not pass. So whoever started the script reads from its
exit whether the run finished.

**The exit status alone never says a run did what was asked.**
ElmerSolver exits 0 when a solver module it names fails to load
([`translation.md`](translation.md) § 14.2). A run's `check`, and for a
solve its engine's parser's status ([`translation.md`](translation.md)
§ 13.3), is what makes `finished` mean finished.

### 4.1 The opener

The **opener** is femkit's program that opens a run's inputs. It is a
program of the zip (§ 1.1), which imports the standard library and the
zip's own modules alone. It runs on the environment's own `python`, once
the environment is entered (§ 4, block 8). It does what the steps below say,
and nothing else.

#### Where a run is opened

A run is opened on the machine that runs it, by its run script, at its
start. The run script makes `run-NNN` and changes into it itself, since no
Python runs before the activation, and the log opens first (§ 4). The
opener then links what the stage takes, as step 2 finds it, at that
start
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decisions 4 and 6, departures 2 to 4).

#### Its six steps

For its run, the opener:

1. **copies in** each file the catalogue marks `copied` (§ 1.1), from the
   stage folder:
   - the request;
   - the inputs;
   - femkit's zip;
   - the run script;
   - `prepared.json`, last.

   A set's input, in `sets/<name>/`, goes into `<name>/` (§ 5.6). It
   checks each of them but `prepared.json`, and the folder's copy of its
   machine's record where it lies, against the SHA-256 `prepared.json`
   holds (§ 3, step 7). So each run keeps what it ran with, whatever a
   later prep writes;
2. **finds** the run each file the stage takes comes from:
   - for a file taken from a stage, that stage's newest run, which must
     have finished, by the one reader of "finished" (§ 5.2);
   - for a file taken from the run another run took from, the newest run
     of the first stage its `takes_from` lists, found the same way, and
     then the run each record on the way names (§ 2);
   - in place of that newest run, the run `--from` names, where it is a
     run of that stage (§ 2). One not finished is read as named, with a
     warning, `from-unfinished`;
3. **checks** its SHA-256 against that run's `outputs.json`;
4. **links** it into the run, under the name prep wrote into the request
   (§ 2). A folder the stage takes, such as Elmer's mesh folder, becomes a
   folder of the run's own, holding a link to each of its files. So a cut
   writes its `partitioning.<N>/` beside the linked files, in the run alone
   (§ 4, block 11), never into the conversion's run, as a mesh folder that
   is itself a link would take it. How Elmer's cut and its solve meet
   such a folder is measured in [`translation.md`](translation.md) § 14.2;
5. **records** what it took, in the run's `shared.json` (§ 5.1);
6. **reads the install** of the environment the run entered, from the
   prefix's manifest, and hands it back to the run script, which records
   it (§ 4, block 8). It never refuses on it.

#### Its refusals

The opener refuses a run at its start in three ways. Each is said with its
code, which the run script records as the run's reason (§ 5.1):

- `prepared-changed`: a file it copies, or the folder's copy of its
  machine's record, changed since prep. It names the file, with prep again
  as its next step (step 1).
- `shares-changed`: a file it takes changed since the run that made it
  finished, or that run records no SHA-256 of it, or the record that leads
  to it names no run of its stage. It names the stage and the file (steps
  2 and 3).
- `shares-unfinished`: the stage a file is first taken from, as step 2
  finds it, has no finished newest run, so there is nothing to take. An
  older run of it never stands in (§ 2). It links nothing more, and names
  that stage and the file.

On each of these refusals, the run script stops before the command with
the opener's reason (§ 4, block 8), and its exit trap writes it in the run
(§ 4, block 5). `job.sh` leaves out a stage that takes from a stage with
no finished newest run, unless `--from` names a run of it (§ 4.2).

### 4.2 A job's script — `job.sh`

Prep writes `job.sh` in the job's folder, from the job's request (§ 3,
step 6). It is one script, the same with or without a scheduler (§ 4.4).
It enters no environment, so it runs no Python. It starts no monitor of
its own, and runs no command in an environment itself: each run script
enters its stage's environment and starts its monitor.

#### How it opens

It opens as a run script does (§ 4, blocks 1, 4 and 5), with its one start
among them. In order:

1. **Its arguments**, in strict mode, in its own folder, checked:
   `--dry-run`, `--from RUN` and `--cold` (§ 5). It passes `--from` and
   `--cold` on to its stages' run scripts, and `--dry-run` asks each its
   own dry run (§ 4.4). `--cold` runs every stage anew, finished ones
   included, and every set of a run of sets (§ 5.6).
2. **One start** (below), with the exit trap that writes its end.
3. **Its log**, the job's own, `job.log`, teed as a run's is.
4. **One handler for every stop signal.** It logs the signal and exits
   128 + its number, and the exit trap writes the end on the way out
   (*Its end record*, below).
5. **Its process.** It prints its process ID and the line that stops it,
   `femkit job cancel <its folder>` (§ 5.4), with the plain
   `kill -TERM -<pgid>` beside it, for a machine with no femkit. It sets
   `FEMKIT_JOB_STARTED` once, for every stage.

#### One start

**A job is one start**
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 6). `job.sh` writes a start record of the job in its folder,
`start-NNN.json`, the next number. It is the start's address, by which
femkit asks whether the start still goes. What it records is § 5.1's. The
wall it records is the one a launch restated (§ 5), else its request's
(§ 2), and every stage is told the same wall (§ 4, block 9).

It then exports its number, `FEMKIT_JOB_START_NUMBER`, so each run names
the start it runs in (§ 4, block 3). Prep reads the same record, and its
end record, so it never writes again a job that is running (§ 1.2).

- **A requeue starts nothing.** A second start of the same scheduler job,
  a requeue, is one whose `FEMKIT_JOB_ID` is the newest start record's job
  ID. It prints one line saying why to standard error, `requeued`, which
  the scheduler keeps in the job's error file. It writes nothing, and
  exits 2.
- **Any other start is a new start**: one with no `FEMKIT_JOB_ID`, or
  another one, as a `bash job.sh` the person types is.
- **A dry run writes no start record.**

#### Each stage, in its order

For each stage, in its order, `job.sh` does one of four things:

- **Held back.** A stage prep held back has no folder. It is named so,
  and not run ([`workflow.md`](workflow.md) § 6).
- **Kept.** A stage whose newest run finished is kept: what it made is
  taken, and it does not run again. With `--cold`, it runs.
- **Left out.** A stage that takes from a stage whose newest run did not
  finish is left out, named with what it waits on. The stages that take
  from a held-back stage are among them. A stage whose run `--from` names
  is taken from as named, finished or not (§ 2).
- **Runs.** Every other stage runs: its run script runs in its stage
  folder, and makes its next run.

```mermaid
flowchart TD
  S["the next stage, in its order"] --> H{"held back at prep?"}
  H -- yes --> HB["held back: named, not run"]
  H -- no --> K{"its newest run finished,<br/>and no --cold?"}
  K -- yes --> KEPT["kept: what it made is taken"]
  K -- no --> W{"a stage it takes from has no finished newest run,<br/>and --from names no run of it?"}
  W -- yes --> OUT["left out: named, with what it waits on"]
  W -- no --> RUN["runs: its run script makes its next run"]
  HB & KEPT & OUT & RUN --> N{"another stage?"}
  N -- yes --> S
  N -- no --> E["what did not finish, then the next line"]
  E --> X{"every stage that counts finished?"}
  X -- yes --> X0["exit 0"]
  X -- no --> X1["exit 1"]
  X0 & X1 --> T["the exit trap writes end-NNN.json"]
  SIG["a stop signal: the stage that runs stops"] -.->|"exit 128 + its number"| T
```

The job's state reads past a held-back stage and every stage that takes
from it, as `job.sh` runs past them (§ 5.5, *a job's open stages*).

`job.sh` asks no state table: whether a stage is kept, left out or runs
rests on whether a run finished. It reads the answer the one reader of
"finished" recorded at the run's end, `finished.json` in the stage's
newest run (§ 4, block 13; § 5.2). A run stopped before its end recorded
none, so it has not finished. Each stage held back, kept, left out or run
is written on the job's log, with why.

**A stage that fails does not stop the job.** The stages after it that
take from it are left out, and the rest run (§ 1.2;
[ADR 0032](../decisions/0032-one-job-per-case.md), departures). A stop
signal stops the stage that runs, with its whole process group, and no
later stage starts.

#### Its end

- **What did not finish.** Where a stage ran and did not finish, it says
  so: which stage, its run's log, and that launching the job again runs
  what has not finished (§ 5.3).
- **The next line.** It ends with the job's next line to type (§ 1.2). It
  names every folder it prints, its own and those of the lines it ends
  with, from its own folder as it runs, by its full path there (§ 1). So
  a run folder copied anywhere prints lines that work there.
- **Its exit.** It exits 0 only when every stage that counts toward its
  end (§ 1.3, `job_end`) finished: kept, or run and finished. Otherwise
  it exits 1: such a stage failed, was left out or was held back. Stopped
  by a signal, it exits 128 + the signal's number. This is the rule of
  `job launch --foreground` (§ 5), so whoever started the job reads from
  its exit whether it finished.
- **A stage that does not count**, a validation's, is named where it
  failed, with its run's log, and changes no end. Prep rendering which
  stages count into `job.sh` from the table is not built yet (plan § 4,
  H): every stage counts.

#### Its end record

As it ends, `job.sh` writes the end record of its start, `end-NNN.json`,
in its folder. NNN is its start record's number, so the record names the
start it ends by its name. A later start has no end record until it ends
itself, so it is never read as ended.

- **It records how `job.sh` ended** (§ 5.1).
- **It names no stage.** What this start did with each stage is on the
  job's log, with why. `job.sh` reads whether a stage finished in its
  newest run's `finished.json`; femkit asks the one reader of "finished"
  (§ 5.2).
- **Its exit trap writes it.** The trap is set as soon as the start record
  is written, so every end after that writes the end record once:
  - its own end, once every stage was held back, kept, left out or run;
  - a line of its own that failed under strict mode;
  - a stop signal, such as `job cancel`'s, or a scheduler's at its wall.

Bash runs a trap only once the command it waits on has ended (the Bash
Reference Manual, § 3.7.6, *Signals*). So when the end is written, the
stage that ran has stopped, and every run the job started has ended. A
dry run, a requeue's second start and a start refused before its record
write no end.

**A start cut off has no end record.** A process killed outright runs no
trap:

- one sent `SIGKILL`;
- one a scheduler kills once its grace time is over;
- one on a node that lost power or restarted.

How every host then reads that start ended, by its cut-off record or by
its wall, is § 5.1's (rules 3 and 4).

**A job's end is unlike a run's.** A run's `ended.json` is never written
on a stop signal (§ 4, block 5). A run's end says how its command ended,
which a signal cuts short, and rule 1 of "finished" reads it (§ 5.2). A
job's end says only that `job.sh` is over, and how. It judges no stage. A
stop signal is how a cancel ends a job, so its end is written then too.

### 4.3 The monitor

The monitor is one program, `femkit/programs/stages/monitor.py`, which
travels with femkit's programs (§ 1.1) and is started beside every run
(§ 4, block 10)
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)
decision 9). It imports the standard library and the zip's own modules
alone. It observes, and never decides.

#### What it samples

It wakes every 10 seconds. At each wake:

- it reads what the run's log gained;
- it samples what the run uses against what the job **holds**, never
  against the node: its CPU time against the cores the job holds, and its
  memory against the limit, where the scheduler's grant has one. Inside a
  scheduler's job, it samples the job's own control group, against the
  cores its affinity mask holds. For a run here, it samples the run
  script's process tree, against the cores the run uses.

It writes two files:

- `monitor.log`, each line under one of the tags below;
- `util.csv`, a row each time a reading moved by a tenth of its last
  written value, or 300 seconds passed.

#### What `monitor.log` holds

| tag | when | says |
|---|---|---|
| `[MACHINE]` | First. | The node, its cores and its memory, and its GPUs where the run asks for them. |
| `[MONITOR] start` | At its start. | The interval, the watched PID and the memory first read. |
| `[STATUS]` | While the run goes, as it moves (below). | Where a solve is, or what the log gained, with what the run uses. |
| `[WALL]` | Inside a scheduler's job alone: once where the wall cannot be counted, and once where it is near (*The wall near*, below). | Why it cannot be counted, or that it is near. |
| `[MONITOR] job ended` | Its first closing line. | Why it stopped, `stopped by SIGTERM` or `watched pid N gone`. |
| `[STATUS]` | After it. | The run's records as they stand (below). |
| `[UTIL-SUMMARY]`, `[UTIL-BASIS]` | At the end. | The CPU use's mean and range, and what every percentage is a fraction of. |

- **`[STATUS]` while the run goes** is written when the run's log grew,
  or, for a solve, when where it is moved. For a solve it says where the
  solve is (below), and for any other stage what its log gained. Each
  line of where a solve is, or of what the log gained, ends with the run's
  CPU share and memory. Inside a scheduler's job, where `FEMKIT_WALL_S` is
  stated, it ends with the time left before the wall too.
- **`[MONITOR] job ended`** is the closing record the state rules read
  (§ 5.2).
- **The closing `[STATUS]`** says `ended.json`'s status and reason,
  `checked.json`'s verdict, or neither. It never says a state of its own:
  the run's state is the one reader of runs' (§ 5.2). The monitor runs on
  the environment's own `python`, and the zip's modules it imports hold no
  reader of runs.
- **`[UTIL-SUMMARY]`** says that the run ended before the first wake,
  where it did.

#### How it stops

It stops on `SIGTERM`, `SIGINT` or `SIGHUP`, as the run script's exit
trap or a person sends them, or when the watched PID is gone.

- A stop that comes after it opens its log, and before the log holds
  `[MACHINE]` and `[MONITOR] start`, is held back until it does.
- The exit trap sends its stop only once the log is there (§ 4, block 5).
  So even a run that ends at once leaves the machine line and the start
  before the closing record.
- A stop that a person or a scheduler sends before the log is opened ends
  the monitor with its closing lines alone.

#### Where a solve is, in the engine's words

For a solve, the run script hands the monitor the parser its request
names (§ 2; § 4, block 10). Each time the run's log or its messages grow,
the monitor runs the parser's reading pass, `progress`, on what they
gained. The parser's status reads the whole run with the same pass once,
as the run ends ([`translation.md`](translation.md) § 13.3).

- The monitor runs the pass by the parser's one command line, from the
  run's zip, on `{python}`, as the solve's check runs the parser's status.
- The monitor is a stage program, which imports no engine's module
  ([`framework.md`](framework.md) § 1.1).
- A parser that fails stops no monitor.

Each `[STATUS]` line then says where the run is:

- the solver phase underway, and how many are done, each as the parser's
  pass names it ([`translation.md`](translation.md) § 13.3). It is never a
  study's physics step, nor a phase of the flowchart. Where the engine
  reports a solver phase only once it ended, as Elmer's log does, the line
  says the last one done;
- its last iteration, the solve it belongs to and its residual, where the
  engine reports them;
- for a loop, the set it read, and how many sets are done of how many.

#### Which set it reads

A loop is one run (§ 5.6;
[ADR 0032](../decisions/0032-one-job-per-case.md)), with one monitor,
which picks the set it reads:

- **A run of sets** is read through `programs/stages/sets.py`, which codes
  `set.toml`'s rows for a run that goes (§ 5.6). A set is done by its word
  there, and has ended where its `ended.json` is there. The set read is
  the set underway, the one running. Between two sets, and after the last,
  it is the last set that ended, by when its `ended.json` was written. So
  a run's record says where it got to: a set taken over keeps its earlier
  run's time, and a set this run ended is read after it.
- **A loop the engine runs** is read by `progress`, set by set, from each
  set its engine began. A set has ended where its messages reached their
  end or hold an error, and is done where they reached their end without
  one, as § 5.6 reads it. The set read is the first that has not ended,
  else the last that ended.
- **Before any set began**, the run's own folder is read.

#### Its record of what it read — `reading.json`

The pass is a program started at each wake, which keeps nothing from one
wake to the next. So the monitor keeps a record of its reading,
`reading.json`, which the pass reads and writes whole. For each folder
read, it holds:

- how far the log and the messages were read, in bytes, each through its
  last newline: a line not yet ended is read once it is;
- where the run is, as far as it was read:
  - the solver phase underway, how many are done, and the last one done;
  - the last iteration;
  - the first error;
  - whether the run reached its end, and so whether it ended and ended
    well;
  - when it began and when it ended, where the engine's records hold the
    time;
- what the parser carries to its next pass, its own and in its own words,
  such as Elmer's iterations not yet named by their solve.

How it is kept:

- Each pass reads only what each file gained since, takes up the parser's
  reading where it stopped, and writes the record anew.
- A run's log and messages are written by that run alone, from its start
  (§ 4, block 2: a run is one start), so a file only grows.
- The record holds counts and the last of each, never every iteration, so
  it stays small however long the log grows.
- A folder not yet in the record is read from its start.
- No reader but the monitor and its pass reads `reading.json`.

**Where the pass does not run**, or leaves a record that does not read,
the monitor says why once, on a `[STATUS]` line, and that wake says what
the log gained, as for a stage that is no solve. It reads again at the
next wake its files changed: it observes, and never stops a run. As it
closes, after its closing lines, it reads where the solve is once more, so
a run shorter than its interval leaves its record too.

#### The wall near, where a wall is enforced

Inside a scheduler's job, which holds a job to its wall, the monitor warns
once, on a `[WALL]` line. It asks at every wake, from its last reading and
the pace it measured:

- for a loop, whether the sets left, those not yet ended, need more than
  the time left, at the pace of the sets it timed (below);
- otherwise, and for a loop none of whose sets it timed yet, whether the
  time left falls below the longest solver phase the run has taken so
  far.

It times these:

- each solver phase, by its own clock: from the end of one to the end of
  the next, the first from the monitor's start;
- each set, by the set's own records, over the sets this run computed,
  never one taken over (`sets.json`, § 5.6):
  - a set of a run of sets, from when its `started.json` was written to
    when its `ended.json` was, so its time holds its check too;
  - a set of a loop the engine runs, from its messages' first record to
    the one that ended it, by the times they hold, as the parser's pass
    gives them.

A set not yet ended is not timed. A run that states no solver phases and
runs no loop is never warned. The warning stops nothing and asks nothing.

**No wall is counted where none is enforced.** On a machine without a
scheduler, such as a workstation, nothing holds a job to its wall (§ 5.1,
rule 4). There the monitor shows progress alone, with no time left, no
`[WALL]` line and no warning. The run door still holds a silent run to its
wall on any machine (§ 5.2, rule 5), from the run's newest write, not from
the monitor's count.

#### Its record of a solve — `progress.json`, and where it is shown

What the monitor reads of a solve, and its warning, are also a record,
`progress.json`, so a reader takes them as data, never from the log's
text.

- The monitor writes it whole, through the documents module, each time
  where the run is moves, and when it warns.
- It holds where the solve is, the set it read for a loop, the moment the
  wall falls where one is enforced, and the warning once given. Its fields
  are its schema's, `Progress`, rendered in
  [`../formats/jobs.md`](../formats/jobs.md).
- It holds no count of a loop's sets: every reader shows the run door's
  (§ 5.6), and the monitor's own count is in its line alone.
- The catalogue declares it and `reading.json` (§ 1.1).

Where a running run is shows beside its state's words (§ 5.2, rule 6), in
`job status` (§ 8) and wherever a run's words are shown. `case show` shows
where a stage's newest run is or got to ([`workflow.md`](workflow.md)
§ 7), a solver phase a run that is over did not finish said as not
finished. Each reads that record, and says it in one form of words, the
documents module's. So a long solve shows how far it has got.

Every reader takes where a solve is from the monitor's record. Of what it
holds, the warning is a thing only the monitor knows. The moment the wall
falls is the job's start plus its wall, which the job's start record holds
too (§ 5.1). Its readers show it from the monitor's record. Their taking
it from the job's start record, so that the monitor's record holds the
warning alone, is not built yet (plan § 4, M4).

### 4.4 A job on its own — by hand, through a scheduler, and its dry run

A job runs with no femkit installed on the machine
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 4).

#### By hand

`bash job.sh`, typed in a job's folder, runs the job: the study's geometry
job first, then each case's job. `femkit job launch` starts the same
script, here, or through its scheduler header (§ 5). Both ways run the
same code and leave the same records, and femkit reads them afterwards.
`--from RUN` works by hand too: `job.sh` passes it on, through each run
script, to the opener (§ 2).

#### Through a scheduler, one unchanged `job.sh`

On a machine with a scheduler, prep writes `submit.sh` in the job's
folder, from the job's request. Its header, from its kind's (§ 7), is not
built yet (plan § 4, M4). `submit.sh` exports what the scheduler granted
under femkit's name for each role, `FEMKIT_JOB_` and the role in capitals,
from its kind's `job_variables` (§ 7):

- `FEMKIT_JOB_ID`;
- `FEMKIT_JOB_RANKS`;
- `FEMKIT_JOB_CORES_PER_RANK`;
- `FEMKIT_JOB_CORES_ON_NODE`;
- `FEMKIT_JOB_GPUS`;
- `FEMKIT_JOB_NODES`.

It then runs `job.sh`. These rules hold:

- **`job.sh` and the run scripts read only those names.** So a job typed
  by hand inside an allocation is a start by hand.
- **`job.sh` is the same with a scheduler and without**, for one folder
  and one record. `submit.sh` is the one addition.
- **A hand-typed `sbatch submit.sh` finds everything on disk.**
- **No stage has a scheduler header of its own**: a job is what is sent.

#### Its dry run

`bash job.sh --dry-run` shows, stage by stage, what the job would keep,
leave out, link and run, by each run script's own dry run (§ 4, block 1),
and writes nothing. A stage it would run counts as finished for the stages
after it: a stage that takes from one would run after it, and its run
script's own dry run, which can link nothing that stage has not made yet,
is not asked. It exits 0 where it leaves no stage out and holds none back.

#### A start by hand

- **A job started by hand has no address** (§ 5.4). `job status` of its
  folder reads whether it goes by the one test of a job going (§ 5.1): its
  start's end record or cut-off record, and, where there is neither, the
  process its start record names. So the stages such a job holds read
  `in_job` while it goes, as they do for a job `job launch` started
  (§ 5.5), and `job cancel` of its folder stops it (§ 5.4).
- **A start by hand is a start.** No run script refuses a start that
  `job launch` did not make. The context a run needs is in the job's
  folder: its start record names the job, and each run records what it
  took
  ([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
  decisions 4 and 6, departure 1).

## 5. Launching a job

`job launch JOB` launches a job folder: a job is the unit you launch
(§ 5.3). The launch asks the job's state table what its launch does there
(§ 5.5), and a state that allows none refuses it in its own words.
Otherwise the launch starts `job.sh` from the clean start
([`envs.md`](envs.md) § 5.1). The clean start passes femkit's own
variables, `FEMKIT_*`, among those `femkit/data/process.toml` declares.

#### Where the job goes

A launch starts the job in one of three ways:

- **Here, in the background**, the default. The job runs in a new process
  session, so closing the terminal does not end it. The launch returns once
  the process exists. It says *started in the background*, with the job's
  ID and its folder.
- **Here, waited on**, with `--foreground`. The job runs in the launch's
  own process group, so Ctrl-C reaches it. `--foreground` on a machine with
  a scheduler is refused (*Its refusals*, row 7). When the process ends, the
  launch reads each stage's state, says it, and removes the job's address
  (*A launch waited on*, below).
- **With a scheduler**, by one submission of `submit.sh` (*With a
  scheduler*, below).

#### A launch waited on

- **Its exit.** A launch waited on exits 0 when every stage that counts
  toward the job's end finished (§ 1.3, `job_end`). It exits 1 otherwise:
  a stage that counts did not finish, a state could not be read, or the
  job had not ended when the launch read it. So a script that trusts the
  exit status is told what happened
  ([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)
  decision 8). That a stage may not count is not built yet (plan § 4, H):
  every stage counts.
- **Stopped at its terminal**, the launch waits for the job to close, up to
  twice the 10 seconds the run script waits for its monitor's closing
  lines (§ 4, block 5). It then reads each stage once, and says how it
  ended.
- **A job not ended by then** keeps its address, for `job list` (§ 5.4).
  The launch says the job has not ended yet.

#### What it passes on

- **`--cold`** runs every stage and every set of the job anew, finished
  ones included, with the programs prep wrote (§§ 4.2, 5.6). It is the one
  way newer femkit code reaches a finished stage (§ 3). A plain launch
  keeps what finished. A job every stage of which finished is launched with
  `--cold` alone. `job.sh` takes `--cold` too.
- **`--wall`** restates the job's wall for this launch alone: the one
  thing a launch may restate (§ 1.2). The launch sets it in `job.sh`'s
  environment, as `FEMKIT_WALL_S`, and the runs take it. `job.sh` takes no
  `--wall`: it keeps an outer `FEMKIT_WALL_S` over its request's (§ 4.2;
  § 4, block 9). With a scheduler, the wall goes with the submission too,
  not built yet (plan § 4, M4).
- **`--from RUN`** is passed on to `job.sh` (§ 4.2).

#### What it writes, and its next steps

The launch then writes the job's address (§ 5.4). It writes no other
record: the job's start and end records, and each run's, are its scripts'
(§§ 4.2, 5.1).

The launch ends with its next steps:

- `job status` of the job;
- for a job in the background, the line that stops it,
  `job cancel <its folder>`;
- for a launch waited on, once the job ended, the job's next line (§ 1.2);
- for a launch waited on whose job had not ended, `job list`.

#### With a scheduler

Submitting to a scheduler is not built yet (plan § 4, M4), so a launch on
a machine with a scheduler is refused, `not-built`. Its rules:

- The submission is made from inside the job's folder, so the header's
  relative output names land in it.
- A submission the scheduler refuses writes no address, and shows the
  scheduler's answer.
- A submission that succeeds without a job ID femkit can read writes no
  address. Its runs are read by their files alone. `job status` shows the
  scheduler's answer, so the person can find the job.

#### Its refusals

The launch checks these refusals in order:

| # | refusal | kind · code | subject |
|---|---|---|---|
| 1 | The wall is mis-spelled (§ 2). | `UsageError` · `invalid-request` | the operation, `job.launch` |
| 2 | There is no job folder there. | `UsageError` · `no-request` | the folder |
| 3 | The job's request, `job.toml`, does not load. | `DefinitionError` · `definition-invalid` | the file |
| 4 | The job's state allows no launch. | `Refused` · `in-job`, `not-allowed`, `waiting`, `not-prepared` or `held-back` | the job folder |
| 5 | The job folder's copy of its machine's record is not there, or does not load. | `DefinitionError` · `definition-invalid` | the file |
| 6 | The machine's scheduler kind does not exist. | `UsageError` · `no-such-kind` | the kind |
| 7 | `--foreground` is given on a machine with a scheduler. | `UsageError` · `foreground-scheduler` | the flag |
| 8 | The machine has a scheduler. | `Refused` · `not-built` | the job folder |
| 9 | The job is prepared for another machine than this one. | `Refused` · `not-this-machine` | the job folder |
| 10 | `--from` names no run of a stage the job takes from. | `UsageError` · `from-not-taken` | `--from` |
| 11 | A lock is held. | `Busy` · `held` | the lock |

- **Row 1.** It is refused as the request is read, before the job folder
  is. Its sentence names `--wall` ([`api.md`](api.md) § 4.1).
- **Row 2.** Its next step is `job list`.
- **Row 4.** Each state that allows no launch refuses it in its own words
  (§ 5.5). Its next steps are what that state allows. Its sentence names
  one of these:
  - the job, for a state of the job's own;
  - the stage the job's state is read from, for a state of a stage's
    table: its first open stage, or its first held-back or blocked stage;
  - the job and that state, for a state with no refusal of its own
    ([`core.md`](core.md) § 7).

  The states are these:
  - a job going, `in-job`;
  - a job with nothing to run, launched without `--cold`, `not-allowed`;
  - a job whose first open stage waits on another job, `waiting`, or is
    not prepared, `not-prepared`;
  - a job whose first open stage is in a state with no refusal of its own,
    as when its newest run goes outside any job, `not-allowed`;
  - a job with no open stage, whose every stage that keeps it from
    `ended` is held back or blocked, `held-back`.
- **Row 9.** This machine's identity is not the job's machine's. Where
  this machine has no record of its own that loads, its next steps write
  one (§ 9.2).
- **Row 10.** Its next steps are `job status` of each stage folder the job
  takes from. A `--from` naming a run that is not `finished` is no
  refusal: the launch warns, `from-unfinished`, naming the run's state,
  and the run is taken as named.
- **Row 11.** The lock is a folder's own, taken as the launch applies
  (*Locks*, below).

#### Locks

- **Prep and `job launch` take each folder's own lock**,
  `job-<the first 16 hexadecimal digits of the SHA-256 of its resolved path>`
  ([`core.md`](core.md) § 5).
- **`job launch` takes the job folder's lock and each of its stage
  folders'**, while it starts the job and writes the address. It ends its
  hold before the job goes on, and before it waits on the job
  ([`api.md`](api.md) § 3).
- **`job.sh`, the run scripts and the opener take no lock.** A job's stages
  run one after another, and each record has one writer.
- **`job cancel` takes no lock**
  ([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)
  decision 8). `cancel.json` has one writer and is written whole.

### 5.1 The records, and a job going

Each record is one JSON file, written whole by one writer, as the catalogue
declares it (§ 1.1). Each record's fields are its schema's, and
`schema docs` renders them, with each record's writer and readers, into
[`../formats/jobs.md`](../formats/jobs.md). This section says what each
record tells, and the fields this contract's rules read.

| fact | file | written by |
|---|---|---|
| started | `started.json`, in the run | the run script, as the run opens (§ 4, block 3) |
| ended | `ended.json`, in the run | the run script, at its end or on a stop before it (§ 4, blocks 5 and 13) |
| checked | `checked.json`, in the run | the check (§ 4, block 12) |
| before | `before.json`, in the run | the program the request's `before` names (§ 2) |
| outputs | `outputs.json`, in the run | the check, once it passed |
| finished | `finished.json`, in the run | the one reader of "finished", at the run's end (§ 5.2) |
| taken | `shared.json`, in the run | the opener, as the run opens (§ 4.1) |
| the job's word | `gone.json`, in the run | the first reader on the run's host that finds it over |
| cancel requested | `cancel.json`, in the run | `job cancel` (§ 5.4) |
| the monitor's closing record | `[MONITOR] job ended`, in `monitor.log` | the monitor (§ 4.3) |
| a job's start | `start-NNN.json`, in the job's folder | `job.sh`, at each start (§ 4.2) |
| a job's end | `end-NNN.json`, in the job's folder | `job.sh`'s exit trap, as that start ends (§ 4.2) |
| a start cut off | `gone-NNN.json`, in the job's folder | the one test of a job going, on the job's own host (rule 3) |

A run's messages, `messages.jsonl`, are no record of this kind. As
`run.log` is, they are appended while the run goes, one line at a time, by
the reporting module alone. The catalogue declares them as it does the log
([`translation.md`](translation.md) § 12.4).

#### `started.json`

`started.json` is the run's address: its `host`, and the run script's
process, by its `pid`, its `start` time and the kernel's `boot` ID. Beside
the address, this contract's rules read these fields:

- `time`, when the run started;
- `wall`, the wall it was told, in seconds, where it has one (§ 5.2,
  rule 5);
- `job_start`, with a job, the number of the job's start it runs in
  (§ 4.2): a run read from another host is over once that start has ended
  (*The job's word*, below);
- with a scheduler, `id`, the job ID, and `cluster`, its machine's identity
  (§ 9.1);
- `install`, the install of the environment the run entered, or why none
  was read (§ 4, block 8).

Recording, with a scheduler, where the scheduler writes the job's error
file is not built yet (plan § 4, M4).

#### `ended.json`

- **`status`** is the command's exit status. Where the script stopped
  before its end, it is the script's own. Where a step before the command
  stopped it, it is that step's: the cut's or `before`'s (§ 4, block 11).
- **`reason`** is none where there is none, else a code and its sentence,
  as `checked.json`'s is. The opener's refusals, `prepared-changed`,
  `shares-changed` and `shares-unfinished`, are among its reasons (§ 4.1),
  and so is the cut's, `cut-failed`.
- **`time`** is when it ended.

#### `checked.json`, `before.json` and `outputs.json`

Their shapes are the stage programs' documents' (`documents.py`).

- **`checked.json`**, the check's verdict, holds these:
  - `passed`;
  - `reason`, none when passed, else a code and its sentence;
  - `warnings`, each a code and its sentence, a passed run's alone.
- **`before.json`**, the verdict of the program the request runs before its
  command, holds `passed` and `reason`, as `checked.json` does. `case show`
  says it for a run *stopped before the command*.
- **`outputs.json`** holds `files`: each output the request lists, with its
  SHA-256. Only a check that passed writes it, so a request with outputs
  and no check is taken from by none.

#### `finished.json`

`finished.json` is the answer of the one reader of "finished", written in
a run that finished, at its end. § 5.2 says it, as one of rule 1's two
named copies.

#### `shared.json` — what a run took

The opener writes `shared.json` as the run opens, before its command,
where its stage takes a file (§ 4.1). For each file taken, it names these
(`documents.py`, `shared`):

- the run the file was taken from;
- whether `--from` named it, or which run's record led to it;
- the name the file is linked under in the run (§ 2).

Its readers are these:

- The opener of a run that takes through this run reads it (§ 2).
- The observe program reads its solve run's folder from it.
- `study flow` and `case show` show it in words
  ([`workflow.md`](workflow.md) § 7).

#### `cancel.json`

`cancel.json` holds `time`. `job cancel` writes it into a run it stops
(§ 5.4). It gives the word a stopped run's state carries, *cancelled*
(§ 5.2).

#### The monitor's closing record

`[MONITOR] job ended`, in `monitor.log`, says that the run's process went,
and the monitor saw it (§ 4.3). Rule 4 of a run's state reads it (§ 5.2).

#### A job's start, its end, and a start cut off

- **A job's start**, `start-NNN.json`, is the start's address: its `host`,
  and `job.sh`'s process, by its `pid`, `start` and `boot`. The one test of
  a job going reads the newest (*A job going — the one test*, below).
  Beside the address, this contract's rules read these fields:
  - `time` and `wall`, when it started and the wall it runs under, in
    seconds, where it has one: a host that cannot ask its process reads
    from them when it must have ended (rule 4);
  - `cold`, whether it was launched with `--cold`, so a reader knows the
    job runs its finished stages again (§ 5.5);
  - with a scheduler, `id`, the job ID, and `cluster`, the identity of the
    run folder's machine (§ 9.1).
- **A job's end**, `end-NNN.json`, NNN its start's number, records how
  `job.sh` ended: its fields are `JobEnded`'s, on the format page. A start
  cut off with no trap has none. Read or not, it says the job ended
  (rule 1).
- **A start cut off** gets its cut-off record, `gone-NNN.json`, for a start
  whose process was found gone with no end record (rule 3). It holds when
  and where it was found gone. Read or not, it says the job ended
  (rule 1).

#### The job's word

The job's word says whether a run with no `ended.json` is over. It is
**asked once, and written once**
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)
decision 7).

- **Who reads it.** Every reader of a run that reads it live reads it
  through the opened run folder (§ 1). The opened run folder reads each run
  once, through the one reader of runs, `jobs/runs.py`. Its readers are
  `job status`, `job list`, `job cancel`, a launch, prep, and every reader
  above the jobs domain that reads a stage's state
  ([`workflow.md`](workflow.md) § 7).
- **A run on this host** is asked by the address its `started.json` holds:
  its process, by host, process ID, start time and boot ID. Its own process
  answers, whatever its job's start says.
- **A run found over** with no `ended.json` gets the answer written into
  it, as `gone.json`: when, where it asked, and what it found.
  - The look that finds it over writes it, under its stage folder's lock,
    taken for that write alone. So the run reads `failed` from then on,
    wherever the folder is copied, and a run started by hand never reads
    `running` forever.
  - A lock held, or a disk that refuses the write, is said on the run's
    line, never a crash.
  - The word lies beside the run's records, so no record is ever written
    twice.
- **A run started on another host** is not asked, and reads as its files
  say. Nothing is written into it from here: a host that cannot ask a run's
  process writes no word of it, and the job's records say it for every
  host.
  - Among its files is the start of its job it ran in, which its
    `started.json` names by its number. That start lies in the job folder
    its `prepared.json` names: its own copy, or, for a run stopped before
    its opener copied it, its stage folder's (§ 4.1).
  - Once that start has its end record or its cut-off record, read or not,
    or its wall has passed (rule 4, below), the run is over too. `job.sh`
    writes its end only once the stage it ran has stopped (§ 4.2), and a
    start cut off stopped its runs with it.
  - A run of a start past its stated wall reads over with its job, as
    rule 4 reads the job. One that nothing holds to that wall, and that
    still writes, reads `failed` here all the same. Its stage is offered to
    prep again, while its run goes on with its own copies (§ 4.1).
- **With a scheduler**, the scheduler's own final line in the job's error
  file (`*** JOB … CANCELLED … DUE TO TIME LIMIT ***`), read by the kind's
  reader, is the job's word too. It is not built yet (plan § 4, M4).

A run killed outright still ends by its wall (§ 5.2, rule 5;
[ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 6).

#### A job going — the one test

Whether a job goes has one reader, in `jobs/runs.py`, beside the reader of
one run: **the one test of a job going**. Every place that asks whether a
job goes asks it:

- a stage `in_job` and a job `running` (§ 5.5);
- prep (§ 1.2);
- `job cancel` and `job list` (§ 5.4);
- whether a job goes in a folder (§ 5.4).

The opened run folder asks it once for each job folder in an invocation
(§ 1). It hands the test the address the newest launch of that folder
wrote, where one did; `job list` hands it each address. The test reads the
job folder's newest start record, by its number, and that start's end
record or cut-off record (§ 4.2). It asks a process only where they leave
the answer open.

**Before its start record.** A job `job launch` started is going by the
address the launch wrote (§ 5.4), until a start record names the process
the address names. Until one does, that process is asked on its host, and
one launched on another host may go. A launch's process gone with no start
record of its own leaves the answer to its folder's start records.

**Past that, the first of these rules that holds gives the answer:**

1. **The newest start has its end record, or its cut-off record**, read or
   not: the job has ended, and no process is asked. `job.sh` writes the end
   record at its end, and the test writes the cut-off record for a start
   cut off (rule 3). So each says the same on every host that reads the
   folder, and in a copy of the folder anywhere.
2. **No start record, or the newest does not read, or names no process**:
   no job goes.
3. **Started on this host**: its process is asked, by the address its start
   record holds: host, process ID, start time and boot ID. The job goes
   while that process lives. A process gone with no end record was cut off
   (§ 4.2). The test then writes that start's cut-off record once,
   `gone-NNN.json`, under the job folder's lock taken for that write alone,
   with when and where it found the process gone. The same function writes
   a run's `gone.json`. A lock held, or a disk that refuses the write, is
   said as for a run's word, naming the file, and the job reads ended in
   that read all the same: never a crash.
4. **Started on another host**: it cannot be asked from here, and may go
   until its start plus the wall its start record holds has passed
   (*Rule 4, a start on another host*, below).

With a scheduler, a job sent and not ended is asked of the scheduler's
query in place of its process, at most once per ten seconds per job. It is
not built yet (plan § 4, M4).

```mermaid
flowchart TD
  L{"a launch's address names a process<br/>that no start record names yet?"}
  L -->|"yes, on another host"| LM["may go"]
  L -->|"yes, here, and it lives"| LG["goes"]
  L -->|"no, or here and gone"| R1{"rule 1: the newest start has<br/>its end record or cut-off record?"}
  R1 -->|yes| E1["ended: no process asked"]
  R1 -->|no| R2{"rule 2: no start record,<br/>or it does not read, or names no process?"}
  R2 -->|yes| N2["no job goes"]
  R2 -->|no| R3{"rule 3: started on this host?"}
  R3 -->|yes| P{"its process lives?"}
  P -->|yes| G3["goes"]
  P -->|no| C3["cut off: gone-NNN.json written once;<br/>ended"]
  R3 -->|no| R4{"rule 4: its start plus its wall<br/>has passed?"}
  R4 -->|yes| E4["ended, on every host"]
  R4 -->|"no, or it has no wall"| MAY["may go: on HOST, ask there"]
```

#### Rule 4, a start on another host

- **Until its wall has passed**, a start on another host holds what a job
  going holds, said *on HOST: ask there*, the host its start record names.
  `job status` says so. Such a job holds what it holds until its stated
  wall, so a prep or a rename on another node waits for it as long as it
  may run by that wall.
- **Once its wall has passed**, the job has ended, on every host. A start
  killed outright, by a scheduler at its wall or with its node, writes no
  end of its own (§ 4.2), and no host may ask it again.
- **The wall trusted is the one its start record states**, as a run's
  rule 5 trusts a run's (§ 5.2). A scheduler holds a job sent to it to its
  wall. Nothing holds a job started by hand to its wall, one inside an
  allocation with a longer limit among them. So such a job running past
  its stated wall reads ended here all the same.
- **Nothing is written of it**: the moment is read from the start record
  each time.
- **A start with no wall** may go for as long as its host does not ask.
- **On its own host**, its process answers (rule 3), whatever its wall.

#### What the test writes, and what a read rests on

- **The test writes one thing**: the cut-off record of a start, once, on
  the job's own host (rule 3). Every other record of a job is its
  script's, and its state is never stored (§ 5.5).
- **The test opens the end record by its name**, there or not. So a read
  rests on it, and the page's check sees it once it is written
  ([`api.md`](api.md) § 2.4).
- **A read that says a job may go by rule 4** rests on the clock too: it
  adds the moment that job's wall passes.

### 5.2 A run's state — the first rule that matches

A run's state is one table, declared as data in
`femkit/data/states/run.toml` ([`core.md`](core.md) § 7). Its rules weigh
the evidence in order
([ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)
decision 7), and the first rule that holds gives the state:

| # | when | state |
|---|---|---|
| 1 | The run ended with status 0, and it states no check, or its check passed and recorded exactly its outputs. | `finished` |
| 2 | It ended otherwise, or its check failed, stopped before its verdict or recorded other outputs. | `failed` |
| 3 | The job's word says it is over. | `failed`: *stopped before its end* |
| 4 | The monitor's closing record is there. | `failed`: *stopped before its end: no exit recorded* |
| 5 | It was started with a wall, and its newest own write is older than that wall. | `failed`: *stopped before its end: nothing was written for longer than its time limit* |
| 6 | Otherwise, its `started.json` read or not. | `running` |

- **Rule 1.** `ended.json` has status 0, and either there is no check in
  the run, or `checked.json` passed with `outputs.json` recording exactly
  the outputs the run's own request lists. A folder it lists is recorded
  by the files under it, one at least (§ 2). For a run of sets, the
  outputs are each set's, below the set's folder (§ 5.6). The state
  carries each warning its check recorded beside it (§ 2).
- **Rule 2.** It holds where any of these holds:
  - `ended.json` has another status, or does not read;
  - `checked.json` failed, or does not read;
  - `ended.json` has status 0, a check is stated, `checked.json` passed,
    and `outputs.json` is missing, does not read, or records other outputs
    than the request lists;
  - `ended.json` has status 0, a check is stated, and there is no
    `checked.json`: the check stopped before its verdict.

  Its words say which held, with its evidence.
- **Rule 3.** The job's word (§ 5.1) is `gone.json`, read or not. For a
  run started on another host, it is the start of its job it ran in having
  ended. The scheduler's line is the job's word too, not built yet (plan
  § 4, M4). The state's words add the word: what `gone.json` found, *its
  job ended*, or *its job's time limit passed*.
- **Rule 5.** A run's own writes are the files the catalogue marks `own`
  (§ 1.1):
  - its logs and its messages;
  - its outputs;
  - the records it writes, `shared.json` alone left out.

  A record another writes of it, `gone.json` or `cancel.json`, is never
  one. Reading the run's outputs among its own writes is not built yet
  (plan § 4, J): the reader of one run looks only at the files the
  catalogue names by name.
- **Rules 3 to 5** add *cancelled* where `cancel.json` is there.
- **Rule 6.** Its words give the moment the run last wrote, never how long
  ago, so an answer the page holds stays true
  ([`api.md`](api.md) § 2.4). For a solve, they say where it is, from its
  monitor's record (§ 4.3). Read from another machine, they add
  *started on HOST: ask on that machine*.

A run is made once, by its own script, and ends once. Once `finished` or
`failed`, it stays so: its job launched again makes a new run (§ 5.3).

```mermaid
stateDiagram-v2
    [*] --> running: its run script makes it, rule 6
    running --> finished: rule 1, it ended with status 0 and passed its check
    running --> failed: rules 2 to 5, it ended otherwise, its check did not pass, its job is over, its monitor closed with no exit, or nothing was written past its wall
    finished --> [*]
    failed --> [*]
```

#### The one reader of "finished"

**"Finished" has one home**: rule 1 of `run.toml`. **One reader** of it,
`programs/stages/finished.py`, says whether a run finished.

- It codes the rule once, in a function over a run's records as they were
  read. The opened run folder asks it, having read each record once (§ 1).
- Beside it, a function reads a run's files and asks the first. The opener
  and a run's end ask that one, since a run carries it.
- Whether a stage's newest run finished is asked of this reader, and of
  nothing else. No code compares a state by its name as text
  ([`core.md`](core.md) § 7).

Rule 1 has two named copies. Each is of a kind
[`framework.md`](framework.md) § 5 allows, and § 5 there names each with
its reason and its check:

- **The reader codes rule 1 itself**, and travels in femkit's zip (§ 1.1).
  It imports the standard library and two of the zip's own modules,
  `documents` and `clock`, so it runs on its own in any environment. It is
  a copy of the third kind, what runs on its own.
- **`finished.json` is a snapshot, frozen by rule.** At a run's end, the
  reader records its answer in the run, with the time (§ 4, block 13).
  `job.sh` reads it (§ 4.2). It is the one state's answer femkit stores
  ([`core.md`](core.md) § 7).

#### What a person reads beside it

What a person reads beside a run's state is its words. *stopped before its
end* is the catalogue's `[stops].before-end` (§ 4). The rest is said by
the code of the one reader of runs: which rule of `failed` held, and its
evidence. Two things are not built yet: a rule's own words in the table,
and observing that returns the rule that held ([`core.md`](core.md) § 7;
plan § 4, J).

#### Silence is not death

A run whose log has not grown is `running` until a rule above says
otherwise. A run is made by its own script, so a stage a job has not
reached has no run of that start. Such a stage reads its own state
(§ 5.5), never *failed*.

#### What a read of a run rests on

- **Rules 5 and 6** rest on the clock, and on the times of a run's own
  files, which the reader of one run looks at without opening them. So it
  adds each such file to what the read rests on, with its time as it read
  it, and the moment rule 5 would hold ([`api.md`](api.md) § 2.4).
- **Rule 6's words** say the moment the run last wrote, so they add none of
  those. Where they say where a solve is, they add its monitor's record.
- **Rule 3**, for a run read from another host, rests on its job's records
  too, each opened by its name. For a start on another host, it rests on
  the moment its wall passes, which it adds.

### 5.3 Launching a job again

**A job is the unit you launch**
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 6). A stage is run again by launching its job again: its finished
stages are kept, and the rest run, each in a new run (§ 4.2).

- A job that stopped at its wall, failed or was cancelled is continued so.
- So is a job whose stage waited on another job's input that has since
  finished.
- There is no launch of a stage by itself, and no scheduler header for a
  stage.

A stage that finished runs again in two ways alone:

- once what it is made from changed, which makes it a new stage, in a new
  folder ([`workflow.md`](workflow.md) § 4);
- when its job is launched with `--cold`, which runs it again in a new run
  of its folder (§ 5).

Each launch of the job keeps its start and end records and its log beside
the earlier ones.

### 5.4 The jobs launched from this machine — `job list`, `job cancel`

#### A job's address

Every launch leaves an **address**, the way a server leaves its pidfile
([`web.md`](web.md) § 4;
[ADR 0016](../decisions/0016-every-step-runs-from-a-run-folder.md)
decision 8). The address is one file per job, `<state>/jobs/<id>.json`, in
femkit's state directory ([`config.md`](config.md) § 2). It is written the
moment the job goes, once its process exists. It holds only where to ask
whether the job still goes, the host and the job's process, with how the
job went, in the background or waited on; never a state and never a run.
Its fields are `JobAddress`'s, on [`../formats/jobs.md`](../formats/jobs.md).

A scheduler's job, its address written once the scheduler gives its ID and
holding that ID with its cluster, is not built yet (plan § 4, M4).

#### A job is read from its folders

A job's runs are read from its folders: its start, end and cut-off
records, and each stage's runs. A job's state comes from its stages'
states and its own newest start, with that start's end record or cut-off
record (§ 5.5). So a job reads the same
whether `job launch` started it or `bash job.sh` did. A job started by hand
has no address, and is read by `job status` of its folder (§ 4.4).

#### Under a folder

The jobs domain answers two questions about a folder that holds run
folders, such as a project or a demo. One function answers each.

- **Whether a job still goes in it**, started by `job launch` or by hand.
  Each job folder under it is read by the one test of a job going (§ 5.1).
  A job whose newest start has its end record holds nothing, on any host.
  This is the one containment test. A project folder's `in_job`
  ([`projects.md`](projects.md) § 7), a rename and a save's impact read it.
  - The job folders are found by the layout's job form, in the folder's
    `runs/` and in each old copy under `replaced/`, which the layout
    declares holds the run folders as they stood
    ([`projects.md`](projects.md) § 4).
  - The form is followed down to each job folder under a `jobs/`, whatever
    study it names, so a job of a study since renamed or removed is found
    too. Nothing else of the folder is listed.
- **When that folder moves**: `jobs.addresses.moved(folder, to, forget)`,
  `to` where the folder now lies. It reads whether each job ended there,
  and rewrites the folder of each ended job's address that lies under it to
  its new place. For a folder moved to the trash, `to` its trash entry, it
  forgets the address instead. It answers the jobs it relocated or forgot,
  which the move's outcome names, and no other. Each move's plan names this
  step.

A job started on another host, whose newest start has neither its end
record nor its cut-off record, holds the folder until its wall has passed
(§ 5.1, rule 4). That happens with a home on a file system every login node
shares ([`config.md`](config.md) § 2). While it may go, its address is
never relocated or forgotten here, as `job list` never removes it.

#### `job list`

`job list` shows every address, with these:

- its ID, how it went and when;
- its folder;
- the job's state;
- each of its stages, with its state.

It reads each job so:

- It asks the one test of a job going whether each job still goes, handed
  the address (§ 5.1). So a job launched whose start record is not written
  yet goes by its address.
- It reads each job through the opened run folder of its folder (§ 1),
  which reads each run's state through the one reader of runs and writes
  the job's word for a run found over (§ 5.1).
- Each job comes with its `job status` line.

What it says of each job depends on how the job stands:

- **A job going, left in the background**, comes with its
  `job cancel <its folder>` line, its state's own (§ 5.5).
- **A job going, waited on**, is stopped at its terminal. The list says it
  is waited on, with no cancel line.
- **A job that has ended** is shown once, with how each stage ended, and
  the job's next line (§ 1.2). Then the job's address is removed. This is
  the one other write a read makes ([`api.md`](api.md) § 2).
- **A job launched on another host** is read by the same test. Where it has
  ended by rule 1 or rule 4 (§ 5.1), it is shown once, and its address
  removed, as here. Otherwise it is said so, *on HOST: run job list there*,
  and it is never removed or signalled here.
- **An address that does not read** is said, with its path, and kept.

#### `job cancel`

`job cancel JOB` names a job folder, and stops the job its newest start
record names (§ 5.1), whether `job launch` or a person started it. Before
that record is written, it stops the process the launch's address names.
It is the line a launch prints beside a job it left in the background, and
the line `job.sh` prints (§ 4.2). It shows what it will stop, and asks;
`--yes` answers in advance. It takes no lock (§ 5, *Locks*).

- **A job here** is first checked to be the process its start record names
  (host, process ID, start time). `SIGTERM` then goes once to its process
  group, through the core's one signal for a run launched earlier
  ([`core.md`](core.md) § 8). The run script's handler logs it, and
  `mpirun` stops its ranks. The job's process group holds its stages' runs.
- **A scheduler's job** is stopped by its kind's cancel, and `cancel.json`
  written once the scheduler accepted it. It is not built yet (plan § 4,
  M4).
- **What it writes.** Once its signal was sent, it writes `cancel.json`
  into each run of the job's stages that goes and has not ended. The run
  reads `failed`, *cancelled*, once the job's word or the monitor's closing
  record says it is over (§ 5.2). The stages the job never reached read
  their own state (§ 5.5), never *failed*.
- **A job waited on**, which `job launch --foreground` started, is stopped
  at its terminal, with Ctrl-C. `job cancel` refuses it, since its address
  says it is waited on.

It checks these refusals in order:

| # | refusal | kind · code | subject |
|---|---|---|---|
| 1 | There is no job folder there. | `UsageError` · `no-request` | the folder |
| 2 | The job's request, `job.toml`, does not load. | `DefinitionError` · `definition-invalid` | the file |
| 3 | Its newest start record does not read. | `Refused` · `unreadable` | the file |
| 4 | The job was started on another host, and may still go. | `Refused` · `other-host` | the host |
| 5 | The job does not go. | `Refused` · `not-allowed` | the job folder |
| 6 | The job is waited on. | `Refused` · `waited-on` | the job folder |
| 7 | The process is not the one its start record names. | `Refused` · `not-the-job` | the job folder |

- **Row 1.** Its next step is `job list`.
- **Row 4.** Its newest start has neither its end record nor its cut-off
  record, and its wall has not passed (§ 5.1, rule 4). Its sentence says
  to cancel it there.
- **Row 5.** A job not going is one whose state does not offer
  `job cancel` (§ 5.5), and it is refused in its state's words. One whose
  newest start has its end record or its cut-off record is among them,
  wherever it was started, and so is one started on another host whose
  wall has passed. A refusal row of a state's table answers a launch alone
  ([`core.md`](core.md) § 7), so this refusal is `not-allowed`.
- **Row 6.** Its sentence says to stop it at its terminal, with Ctrl-C.
- **Row 7.** Its sentence says that job has ended. Its next step is
  `job status` of its folder.

### 5.5 A stage's state, and a job's

A stage's state and a job's are each one table, declared as data in
`femkit/data/states/` ([`core.md`](core.md) § 7): `states/stage.toml` and
`states/job.toml`.

- **Read once.** Each is read over its subject's facts, gathered once by
  the opened run folder (§ 1). The first rule that holds gives the state.
- **Held for the invocation.** The opened run folder holds each state: a
  later stage of the job, the job's own state and every view read the state
  held, and never observe it again.
- **One shape.** Each is seen in the one shape every view gives, by its
  address ([`core.md`](core.md) § 7).
- **Its readers.** `study prep`, `job launch`, `job status`, `job list`,
  `job cancel` and every reader above the jobs domain read these tables,
  and no code decides by a state's name.
- **Not `job.sh`.** `job.sh` reads none of them. It asks only whether a run
  finished (§ 4.2), which the tables read the same way (§ 5.2).

#### A stage

A stage's table is `states/stage.toml`. Its own states come first. Past
them, **a stage's state is its newest run's** (`past = "run"`, § 5.2),
with that state's words and actions.

Its facts are gathered by the one gatherer (§ 1), which says where it
reads a stage's machine, its job and its engine, and how it gathers a stage
prep has not written yet. Beside those three, it reads these:

- whether a job going holds it: its job, asked of the one test of a job
  going (§ 5.1);
- the study's held-back record ([`workflow.md`](workflow.md) § 6);
- the newest run of each stage it takes from, as held;
- its folder and its `prepared.json`;
- its newest run, with that run's copy of `prepared.json`.

The table's rows follow, the first that holds giving the state:

| # | when | state | its words | allows | `study prep` | its block shows |
|---|---|---|---|---|---|---|
| 1 | The study's held-back record names it, or prep holds it back. | `held_back` | *held back at prep: its engine cannot take it* | its own steps (below) | `hold` | *needs attention* |
| 2 | A stage it takes from is held back or blocked. | `blocked` | *a stage it takes from is held back or blocked* | the steps of the held-back stage it is blocked by | `write`, `prepare` | *needs attention* |
| 3 | A job going holds it, and has not started its run. | `in_job` | *in a job going: it runs when the job reaches it* | `job cancel <job folder>` | `leave` | *waiting* |
| 4 | A stage it takes from, in another job, has no finished newest run. | `waiting` | *a stage it takes from, in another job, has no finished newest run* | the steps of that stage | `write`, `prepare` | *waiting* |
| 5 | It has no folder, or no `prepared.json` that reads. | `to_prep` | *not prepared yet for this machine* | `study prep` | `write`, `prepare` | *needs update* |
| 6 | It is prepared, with no run. | `not_run` | *prepared, not run* | its job's steps | `prepare` | *needs update* |
| 7 | Its newest run finished, and prep refreshed its programs since. | `refreshed` | *finished; femkit's newer programs run once its job is launched with --cold* | `job launch --cold <its job>` | `use`, `refresh` | *up to date* |
| — | Otherwise. | its newest run's (§ 5.2) | the run's | the run's | by the run's state (below) | the run's |

- **Row 1, `held_back`.** At prep, prep holds it back where the engine
  prep was asked for cannot take it ([`workflow.md`](workflow.md) § 6). It
  comes first: a held-back stage never runs, so no job going runs it,
  though its job lists it. Its steps are below (*A held-back stage's next
  steps*).
- **Row 2, `blocked`.** It never runs in this engine while so: `job.sh`
  leaves out every stage that takes from a held-back one, directly or
  through another (§ 4.2), so no job going runs it either. Its next steps
  are those of the held-back stage it is blocked by, through any blocked
  stage between them (`[next_from.blocked]`). So a read and an observe
  stage that take from a held-back solve read `blocked`, *needs
  attention*, and offer the held-back solve's steps.
- **Row 3, `in_job`.** It holds where all of these hold:
  - its job goes, by the one test of a job going (§ 5.1);
  - its newest run did not finish, or the job was launched `--cold`, which
    runs it again (§ 4.2);
  - its newest run, where it has one, started before the job's newest
    start.

  A finished stage is kept (§ 4.2), never held. A scheduler holding its
  job queued holds it too, which is not built yet (plan § 4, M4).
- **Row 4, `waiting`.** Its next steps are those of the first stage of
  another job it takes from that has not finished (`[next_from.waiting]`).
- **Row 6, `not_run`.** Its next steps are its job's: what the job's own
  state allows (`job.toml`), so a stage never offers a launch its job
  refuses. They are those of its job's first open stage before it
  (`[next_from.not_run]`). Where it is that first open stage, its own step
  stands, its job's launch.
- **Row 7, `refreshed`.** Its folder's `prepared.json` records another
  SHA-256 of femkit's zip, or of its run script, than its newest run's copy
  of it: prep refreshed its programs since (§ 3).
- **Past the rows**, prep's task follows the run's state: `finished`,
  `use` and `refresh`; `failed`, `prepare`; `running`, `leave`.

A stage a killed job never reached reads its own state: `not_run` where it
has no run, never *failed*.

#### What `study prep` does to a stage

What `study prep` does to a stage is the table's `[tasks]`, each with its
own sentence, which prep's plan and outcome say:

- `write`, where it has no folder: its folder, its documents, its record
  and its request;
- `prepare`, where its prepared files differ from those this prep writes,
  or are not there (§ 3);
- `use`: it finished, so it is used as it is, never made again;
- `refresh`: where its zip, its run script or its `prepared.json` differ
  from those femkit's current code makes, the three written anew, and
  nothing else (§ 3): its stage, its record and its runs untouched;
- `leave`: a job going holds it;
- `hold`: it records the finding that holds it back, as a warning of prep's
  plan and outcome, and writes no folder for it. Every other stage of the
  study is written all the same, those that take from it among them, which
  read `blocked`.

Every state, a stage's own and each of its newest run's, gives prep a task,
so no stage's state refuses prep ([`workflow.md`](workflow.md) § 7).

#### A held-back stage's next steps

A held-back stage's next steps are its row's actions in `stage.toml`,
their one statement. Prep's warning that holds it back, its record and
every other text point here ([`workflow.md`](workflow.md) § 6;
[`models.md`](models.md) § 7). It offers only steps that exist.

- **For a line its engine cannot take**, its step is the study's prep, its
  engine asked of the person among the other engines that can solve the
  study (`fills`, [`core.md`](core.md) § 7). The line and its row's reason
  are said with it.
- **Where no engine can**, the line and its reason are said alone, with no
  step.
- **An engine can solve it here** where it is one of the study's `solvers`
  ([`models.md`](models.md) § 5.1) and its map takes every line of the
  stage's case: the match of the case in that engine holds nothing back.
  That match reads the maps alone, and runs no engine's `write`. Prep finds
  those engines and keeps them in the held-back record, which every reader
  reads.
- **`study match STUDY --engine ENGINE` and a customization** join these
  steps. Neither is built yet (plan § 4, T, slice 5; M8).

The values in each action, such as `STUDY` and `ENGINE`, come from the
stage itself, through the table's binding to femkit's code
([`core.md`](core.md) § 7). Each name is checked when the table loads.

A mistake in the person's own files is never held back. A part with an
error refuses prep, `has-findings`, and no stage is written
([`workflow.md`](workflow.md) § 7). A standard form that no chain of
translators reaches is such a mistake, the same in every engine
([`workflow.md`](workflow.md) § 2.4).

#### How a stage moves

The diagram shows the stage's states, and the events that move a stage
between them. Each state is read anew from the facts at each read, by the
first row that holds; an arrow is what changes those facts.

```mermaid
stateDiagram-v2
    [*] --> held_back: prep, in an engine that cannot take it
    [*] --> blocked: prep, where a stage it takes from is held back or blocked
    [*] --> waiting: a stage it takes from, in another job, has not finished
    [*] --> to_prep: the study makes it, a new case, a changed file or the validation card turned on
    to_prep --> not_run: study prep writes and prepares it
    waiting --> not_run: that stage finishes, prep having prepared it
    waiting --> to_prep: that stage finishes, before any prep
    not_run --> in_job: job launch
    in_job --> running: the job reaches it, its run starts
    in_job --> not_run: the job ends before reaching it
    running --> finished: rule 1 of its run
    running --> failed: rules 2 to 5 of its run
    note right of running: running, finished and failed are its newest run's states, section 5.2
    failed --> in_job: job launch again
    finished --> refreshed: study prep with femkit's newer programs
    finished --> in_job: its job launched cold
    refreshed --> in_job: its job launched cold
    held_back --> not_run: a prep in its engine no longer holds it back
    blocked --> not_run: no stage it takes from is held back or blocked
```

No launch moves a held-back or a blocked stage: neither ever runs while it
is so. Only a prep in its engine frees it, once that engine takes what held
it back. Its next step, the study's prep in another engine, makes that
engine's own stages and leaves this one as it is
([`workflow.md`](workflow.md) § 4).

#### A job

A job's table is `states/job.toml`. **A job's state comes from its stages'
states, as the opened run folder holds them, and whether it goes, by its
newest start and that start's end record or cut-off record (§ 5.1).**

- It is never stored. Only the records it rests on are:
  - its start and end records, which `job.sh` writes;
  - its cut-off records, which the one test of a job going writes;
  - its stages' runs.
- The opened run folder derives it from them each time it is asked, once in
  an invocation. So `job status` typed again, or the page's Refresh, reads
  them all anew ([`api.md`](api.md) § 2.4).

#### A job's open stages

**A job's open stages** are those it can still run. Each is a stage of it
that keeps row 4 below from holding, and is neither `held_back` nor
`blocked`. A stage keeps row 4 from holding where it counts toward the
job's end and has not finished, or does not count and has no run.
`job.sh` runs past a held-back stage and every stage that takes from it
(§ 4.2). The job's state reads past them the same way. So a held-back
stage never stops a launch of the stages that do not take from it.

#### The job's table

The table's rows follow, the first that holds giving the state:

| # | when | state | allows | `job launch` | its block shows |
|---|---|---|---|---|---|
| 1 | A scheduler holds it, not started. | `queued` | `job status`, `job cancel <job folder>` | refused, `in-job` | *waiting* |
| 2 | It goes, by the one test of a job going (§ 5.1). | `running` | `job status`, `job cancel <job folder>` | refused, `in-job` | *running* |
| 3 | Every stage of it finished. | `finished` | its next line (§ 1.2) | `start` with `--cold` alone | *up to date* |
| 4 | Every stage that counts finished, every other ended, and one of those did not finish. | `ended` | its next line (§ 1.2) | `start`, never offered | *up to date* |
| — | Otherwise, where it has an open stage. | the state of its first open stage, in its order | that stage's steps | `start` or refused, by that stage's state | that stage's |
| — | Otherwise. | the state of its first held-back or blocked stage, in its order | that stage's steps | refused, `held-back` | that stage's |

- **Row 1, `queued`**, is not built yet (plan § 4, M4). Its address names a
  job sent, the one test of a job going says it goes, and it has no start
  record of that launch.
- **Row 2, `running`.** The test says it goes in three cases:
  - it was launched, and its start record is not written yet;
  - its newest start has neither its end record nor its cut-off record,
    and still goes;
  - it was started on another host, and may still go, its wall not passed.
- **Row 3, `finished`.** A launch without `--cold` is refused,
  `not-allowed`: there is nothing to run. Its launch with `--cold` is
  allowed, and never offered as its next step: a stage prep refreshed
  offers it (row 7 of the stage's table).
- **Row 4, `ended`**, is not built yet (plan § 4, H). Its words are *every
  stage that counts finished; a validation's did not*. It holds where every
  stage of it that counts toward its end (§ 1.3, `job_end`) finished, and
  every stage that does not has a run that ended, one of them not
  finished. Its launch, `start`, is never offered as a next step
  ([`core.md`](core.md) § 7). It runs the stages that did not finish, every
  finished one kept. Its launch with `--cold` is allowed too.
- **Past row 4, with an open stage.** Where its first open stage is
  `not_run` or `failed`, the launch starts the job. `waiting` and `to_prep`
  refuse it by their own codes, `waiting` and `not-prepared`. A state with
  no refusal of its own, such as `running` for a newest run going outside
  any job, refuses it with `not-allowed`, naming that state
  ([`core.md`](core.md) § 7).
- **Past row 4, with none.** Every stage that keeps row 4 from holding is
  held back or blocked.

A stage that does not count toward its job's end, a validation's, is not
built yet (plan § 4, H). Where every stage that counts finished, one that
failed leaves its job `ended`. The job ends with its next line, as a
finished job does, and the failure is shown on the stage's own card. That
card's next step, its job's launch, runs that stage alone. One that has no
run, as when the study's validation card is turned on after the job
finished and the study is prepared again, makes its job offer its launch,
which runs it and keeps every finished stage.

So a job no longer going is never *running* itself, on any host, and no
process is asked for it. It is `finished` where row 3 holds, `ended` where
row 4 holds, and otherwise in the state of its first open stage. Where it
has none, it is in the state of its first held-back or blocked stage. A job
is offered for launch only once what its first open stage waits on has
finished.

`job status DIR` shows a job's state in its words, and each stage's beside
it, with each run's and the files each run left. For a stage folder, it
shows the stage's.

How a job's state is read, row by row:

```mermaid
flowchart TD
    Q{"a scheduler holds it, not started?<br/>row 1, not built yet"} -- yes --> QUEUED["queued<br/>launch refused, in-job"]
    Q -- no --> G{"does it go?<br/>row 2, the one test of a job going"}
    G -- yes --> RUNNING["running<br/>launch refused, in-job"]
    G -- no --> F{"every stage finished?<br/>row 3"}
    F -- yes --> FINISHED["finished<br/>launch only with --cold"]
    F -- no --> E{"every stage that counts finished,<br/>every one that does not has a run that ended,<br/>one of them not finished?<br/>row 4, not built yet"}
    E -- yes --> ENDED["ended<br/>launch runs what did not finish"]
    E -- no --> O{"has it an open stage?<br/>one that keeps row 4 from holding,<br/>neither held back nor blocked"}
    O -- yes --> OPEN["the state of its first open stage<br/>not_run or failed: launch starts the job<br/>waiting or to_prep: launch refused in its words<br/>a state with no refusal of its own: refused, not-allowed"]
    O -- no --> HELD["the state of its first held-back or blocked stage<br/>launch refused, held-back"]
```

#### How a job moves

The diagram below shows the job's states, and the events that move a job
between them. As a stage's, each is read anew from the facts at each read,
by the table above; an arrow is what changes those facts.

- `to_prep`, `waiting`, `not_run` and `failed` are its first open stage's
  state, and `held_back` its first held-back or blocked stage's, as the
  table's last two rows say.
- Every prep writes the job again whole (§ 1.2). A job not going then reads
  what its stages now give: `to_prep`, `not_run`, `waiting` or
  `held_back`, or `finished` where nothing of it changed.
- The arrows drawn from a prep are the moves a person meets most.

```mermaid
stateDiagram-v2
    [*] --> to_prep: the study makes its stages
    [*] --> waiting: its first open stage takes from another job's stage, not finished
    to_prep --> not_run: study prep writes and prepares its stages
    waiting --> not_run: that stage finishes, prep having prepared this job
    not_run --> queued: job launch under a scheduler, not built yet
    queued --> running: the scheduler starts it
    waiting --> to_prep: that stage finishes, before any prep of this job
    not_run --> running: job launch, or bash job.sh
    running --> finished: every stage finished
    running --> ended: every stage that counts finished, a validation's failed, not built yet
    running --> failed: a stage that counts failed
    running --> held_back: every stage it can run that counts finished, the rest held back or blocked
    running --> not_run: cancelled before its first open stage started
    failed --> running: job launch again, its finished stages kept
    ended --> running: job launch, offered by its validation's card and not by the job, running what did not finish
    finished --> running: job launched cold
    finished --> not_run: study prep adds a stage to it, a changed file, a new observables part, the validation card turned on or a validation new
    finished --> held_back: study prep holds back a stage of it, every stage it can run finished
    held_back --> not_run: a prep in its engine no longer holds it back
```

Each of these states has its block word ([`web.md`](web.md) § 7.6),
declared in each table's `[shows]`: *waiting*, *needs update*, *running*,
*up to date*, *failed* or *needs attention*.

### 5.6 A run of sets

A solve that runs its case's loop the `femkit` way
([`translation.md`](translation.md) § 7.2) has a request that names
**sets** ([ADR 0032](../decisions/0032-one-job-per-case.md)):

- `sets` lists each set's name, in order. A set is named by its values, as
  a case's label names a case, for example `wavelength-650nm`.
- Each set's input is in the stage folder's `sets/<name>/`, with its own
  `parameters` and its own `on_groups`, that set's alone. `parameters` is
  what was asked of it, which its check compares with what the engine
  used. `on_groups` is what its groups check holds to the built geometry,
  so a set the check stops stops alone
  ([`geometry.md`](geometry.md) § 5.1, item 4).
- `used`, holding every set's values, is the solve's, once.

#### One run, a folder for each set

Such a run is **one run**: one start, one run folder and one state. Its
work is one engine run for each set. Each **set** is a folder of its own
below the run's folder, `<run>/<name>/`. It holds its input and its
records, as any run does (§§ 4, 5.1), and the run's own script runs it.

The run writes its index, `sets.json`, which the catalogue declares
(§ 1.1). It lists each set's name in order and, for a set taken over, the
run it was computed in: the one record of a take-over. A set taken over
twice names the run that computed it, never a run it was only copied
through. The run runs each set's script in turn, as `job.sh` runs its
stages (§ 4.2).

#### A set's state

Each word below is used in one sense. A set **ran** when its command
exited 0 (`ended.json`), and a set **taken over** ran. A set's state is one
table, `set.toml` ([`core.md`](core.md) § 7), whose first row that holds
gives it:

| # | word | when |
|---|---|---|
| 1 | **done** | It ran and its check passed. |
| 2 | **failed** | Its command did not exit 0, or it stopped before its end. |
| 3 | **not done** | It ran to its end and its check did not pass. |
| 4 | **running** | It started and has not ended, and its run goes. |
| 5 | **not run** | Otherwise: the run never started it. |

- **Row 1.** Its check passed, so `outputs.json` lists its outputs. For a
  solve, the check reads the set's own run-status record
  ([`translation.md`](translation.md) § 13.4).
- **Row 2.** A set that started and has not ended, in a run that is over
  (§ 5.2), stopped with its run.
- **Row 4.** It has `started.json` and no `ended.json`.
- **Row 5.** It has no `started.json`. Once the run ended, it says *the run
  ended before it reached this set*. It is never *failed*, because it did
  not run.
- **A set that did not converge is done, with a warning.** femkit says what
  it detects and never refuses for the person: the engine's status reads
  such a run finished, with a warning
  ([`translation.md`](translation.md) § 13.8;
  [ADR 0027](../decisions/0027-the-translation.md) decision 20).

A set **short of done** is failed, not done or not run.

So no set of a run that is over reads *running*. A set the run was in when
`job cancel`, a wall or a lost node stopped it reads *failed*, and the sets
it never reached read *not run*. The run's own program of sets, `sets.py`,
reads its own sets as the run goes, and an earlier run's only for those
done, which it takes over, so it reads no run over.

#### What the run does with its sets

- **Sets take nothing from each other.** No set starts from another's
  files. So the run goes past a set that is short of done to the next one,
  and no set waits on another. Every set stands alone.
- **The run's state** is read by the same rule as every run's
  (`femkit/data/states/run.toml`). The run writes its own `ended.json` and
  `checked.json` from its sets.
  - The run exits 0, and its check passes, once every set is done.
  - Otherwise its check, `set-short`, names the first set that is short of
    done, in order, by its word and the reason, for example
    *wavelength-650nm: failed -- exit 1*. Where more than one set is short
    of done, it adds *k of N sets short of done*.
- **The count** is shown wherever the run is shown: `job status`,
  `study flow` and `case show`. For example: *7 of 12 sets done, 3 taken
  over, 1 failed, 1 not done, 3 not run*. The sets done are always
  counted, and those taken over are among them. Each other word is said
  only where there are sets with it.
- **The wall** is the job's, and every set is told it (§ 4, block 9). The
  study's table states what one set needs, and the job asks it once for
  each set (§ 1.2;
  [ADR 0032](../decisions/0032-one-job-per-case.md) decision 9).
- **Launching again** a job whose solve's run is not finished, because it
  stopped at its wall or a set is short of done, opens a new run of it.
  - The new run **takes over** each set that is done in the newest run. It
    copies the set whole, and `sets.json` names the run that computed it.
  - The run takes over as it starts, never the launch, because `bash job.sh`
    runs with no femkit
    ([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
    decision 4).
  - The run then runs the rest.
  - With `--cold`, given to `job launch` or to `bash job.sh`, every set
    runs anew.
- **What takes from a run of sets** takes from a finished run, with every
  set done, as from any run (§ 4.1). The read gives one standard form for
  each set, and the observe stage keeps one store, each observable over the
  loop's dimensions.

#### A loop the engine runs

A solve whose engine loops by itself (`engine`) is one engine run, never a
run of sets. Which engine's route loops by itself is
[`definitions.md`](definitions.md) § 4's.

- **Its request** names its sets as a run of sets' does, and says so,
  `loop = "engine"`.
- **Its run** starts the engine once, and the engine writes each set's
  files in the set's folder below the run's.
- **Its input** lies in the stage folder once, every set in it, with one
  `on_groups` holding every set's, which its groups check reads once
  ([`geometry.md`](geometry.md) § 5.1, item 4). Each set's own
  `parameters` lies in `sets/<name>/`, as a run of sets' does.
- **Its check** runs once, handed each set's outputs below the set's
  folder.

Each set's state is read by `set.toml`'s rows, so it is said in the same
words. It is read from the first of these that is there:

- **That set's run-status record**, in its folder, which the run's check
  writes ([`translation.md`](translation.md) § 13.4):
  - done where it reads and does not say the set failed;
  - failed where it says the set failed, or does not read.
- **The set's messages**, where the check has not written that record, as
  the run still goes or stopped before its check. They are read through
  the parser's reading pass, `progress`, the request's `parser`'s (§ 2):
  - done where they reached their end without an error;
  - failed where they hold an error, or do not read;
  - running where they are there and the run goes;
  - failed where they are there and the run is over.

Where neither is there, the set is not run.

So a set the engine finished reads done before the run's check, which then
holds it to its outputs: failed where it did not write one. The run's check
names the first set short of done in the same words. Launching it again
runs every set.

## 6. Rules

- **One job per launch.** A launch submits at most one job, on the person's
  command. A job is one job, however many stages it runs. There is no batch
  submission, no automatic retry and no resubmission
  ([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
  decision 6).
- **A request is never adjusted to fit, and a misfit is never refused.**
  Prep shows it (§ 3, step 5), and the scheduler decides
  ([`framework.md`](framework.md) § 4).
- **No test submits, queries or cancels a real scheduler job.** In the
  basic and web tiers, every scheduler command is a tripwire
  ([`testing.md`](testing.md) § 2.1).

## 7. Scheduler kinds — `femkit/data/schedulers/`

A scheduler kind's file declares how femkit reads and uses one scheduler,
for every machine that has it. It is one of femkit's definitions
([`definitions.md`](definitions.md) § 6). femkit ships two kinds: `slurm`,
and `local`, which declares no part, for a machine with no scheduler.

| part | declares |
|---|---|
| `commands` | The job commands, by role: `submit`, `query`, `cancel` and `cluster`. |
| `probe` | The commands that measure a machine of this kind, by role. |
| `job_variables` | The scheduler's variable for each of femkit's job roles. |
| `passes` | The variables a job of this kind sees, by name pattern. |
| `functions` | The shell functions a job of this kind needs passed, by name. |
| `interactive` | The command that opens an interactive allocation. |
| `header` | A job's header: the directive prefix, and one directive per value. |
| `submit` | The submit line, and the pattern of the job ID it answers. |
| `check` | The word that asks the scheduler without submitting. |
| `query` | The line that asks one job's state and the scheduler's reason. |
| `cancel` | The line that cancels one job. |

The first six parts are built, each a field of the kind's schema model,
`SchedulerKind` ([`../formats/definitions.md`](../formats/definitions.md)).
The last five are the parts a submission needs (below).

#### `commands` and `probe`

- **Each command is named by its usual name**, as `slurm` names `sbatch`
  for `submit`. How the probe detects a kind by its `submit`, and where it
  finds the others, is § 9.2's.
- **`slurm`'s probe commands** are `control`, which is `scontrol`, and
  `accounts`, which is `sacctmgr`. `scontrol` answers the cluster's name,
  each partition's policy and every node, from which the node groups are
  counted exactly.
  `sacctmgr` answers the QOS limits and the account's associations. The
  kind's readers know what to ask of each (§ 9.1).

#### `job_variables`, `passes` and `functions`

- **`job_variables`** names the variable for each role:
  - the job ID;
  - ranks;
  - cores per rank;
  - cores on the node;
  - GPUs;
  - nodes.

  A job's `submit.sh` exports each under femkit's name for its role
  (§ 4.4). The probe reads the job ID's variable to tell where it runs
  (§ 9.1, `measured`).
- **`passes`** names the variables by pattern, as `SLURM_*`. A clean start
  passes them ([`envs.md`](envs.md) § 5). A run script's block 7 keeps
  them, and so does a command femkit starts for an environment inside such
  a job.
- **`functions`** names the shell functions a job needs passed, as
  `slurm`'s names the module system's `module`, which a preamble's
  `module load` calls. A clean start passes these functions and no other
  ([`envs.md`](envs.md) § 5). A run script's block 7 keeps them exported.

#### `interactive`

`slurm`'s `interactive` is `salloc`. Where `env bootstrap` and an install
name it is [`envs.md`](envs.md) § 7.3's.

#### The parts a submission needs

The five parts a submission needs, `header`, `submit`, `check`, `query`
and `cancel`, are not built yet (plan § 4, M4). Three of them hold more
than the table says:

- **`header`** holds one directive per value, from a closed list. A job's
  `submit.sh` is made of it (§ 4.4):
  - `name`;
  - `nodes`, fixed (`-N 1`, § 2);
  - `ranks` (`-n`);
  - `threads` (`-c`, cores per rank);
  - `gpus` (`--gres=gpu:{gpus}`, per node);
  - `memory` (`--mem`, per node);
  - `wall`;
  - `partition`;
  - `qos`, left out where the queue has none;
  - `stdout` and `stderr`, relative names with the job ID, so they land in
    the job's folder.
- **`check`** is optional. It is added to the same submit line, as
  `--test-only`, and `job launch --check` asks by it. Its answer is read for
  a start time, and shown as it is written where none can be read.
- **`query`** is a line such as
  `squeue --noheader --jobs={id} --format=%T|%r`. It comes with the closed
  list of **ended** state words. Any other state the query lists is
  alive.

#### A kind's readers

- **The readers of a kind's answers** live in `femkit/schedulers/<kind>.py`,
  named after the kind's file.
- **A kind is checked against its readers as it loads.** A kind that
  declares `commands` or `probe` loads only where it has readers, and its
  `probe` roles are the ones they read.
- **Adding a scheduler** is one kind file and its readers.
- **The `slurm` readers are tested on the cluster's own output** in the
  field tier ([`testing.md`](testing.md) § 2.1). None of that output is
  committed, because it names the site's nodes and partitions.

## 8. Commands

The options every command has, `--json`, and `--dry-run` and `--yes` on
one that changes something, are [`api.md`](api.md) § 4.2's.

| command | does |
|---|---|
| `job launch JOB [--from RUN] [--wall WALL] [--cold] [--foreground]` | Starts a job, in the background or waited on (§ 5). |
| `bash job.sh [--dry-run] [--from RUN] [--cold]` | Runs the job in its folder, with no femkit (§ 4.4). |
| `job status DIR` | Shows a job's or a stage's state in its words, each stage's and each run's, and the files each run left (§ 5.5). |
| `job list` | Lists every job launched from this machine, with its state and its stages' states (§ 5.4). |
| `job cancel JOB` | Stops the job a job folder's newest start record names (§ 5.4). |
| `job probe [--write] [--name NAME] [--set KEY=VALUE] [--scheduler KIND]` | Measures this machine, and writes its record with `--write` (§ 9.2). |
| `job machines [NAME]` | Lists every machine record, or shows one with each fact's source (§ 9.3). |

- **`job launch`'s options** are these:
  - `--from` takes from the run it names (§ 2);
  - `--wall` restates the job's wall for this launch (§ 5);
  - `--cold` runs every stage and every set of the job anew, finished ones
    included (§§ 4.2, 5.6);
  - `--foreground` waits on the job (§ 5).
- **`job launch --check`**, which asks the scheduler without submitting, is
  not built yet (plan § 4, M4).
- **`job status`** shows where a running solve is, from its monitor's
  record (§ 4.3). A queued job's state and reason, as the scheduler gives
  them, are not built yet (plan § 4, M4).
- **`study prep`** prepares, with `--machine` naming the machine (§ 3;
  [`workflow.md`](workflow.md) § 7).
- **`doctor` and `env bootstrap`** ([`envs.md`](envs.md) §§ 7.2, 7.3) are
  declared in the run layer's code too, `femkit/jobs/setup.py`. `doctor`
  reads this machine's record. `env bootstrap` writes it with
  `job probe --write` after its installs.

## 9. Machine records — `<config>/machine.toml` and `<config>/machines/<name>.toml`

A **machine** is where a job runs. Its **record** is what the probe
found of it (§ 9.2). A record lies in one of two places:

- **This machine's own record**, named `local`, is `<config>/machine.toml`.
  `job probe --write` writes it.
- **A record of another machine**, named `NAME`, is
  `<config>/machines/NAME.toml`. `job probe --write --name NAME`, run on
  that machine, writes it, to be copied to the machine that prepares its
  jobs (§ 9.3).

`NAME` is never `local`, this machine's own name. A file named so in
`machines/` is no record: it does not load, and says why.

### 9.1 What a record holds

A record holds what the probe found on one machine: each fact measured
there, declared, or copied from its `config.toml` (`sources`, below). Its
keys are the `MachineRecord` model's, on its format page
([`../formats/machines.md`](../formats/machines.md)).

| part | holds |
|---|---|
| `schema` | The record's schema version, read before anything else. |
| `measured` | When and where the probe ran. |
| `identity` | What tells a command it runs on that machine. |
| `host` | The machine the probe ran on, as its system reports it. |
| `manager` | The package manager there, and what an environment built there is for. |
| `scheduler` | The scheduler kind, and the path of each command it names. |
| `partitions` | Each partition's limits and its node groups. |
| `queues` | Each queue this account may submit to, with its effective limits. |
| `environments` | What `env list` answered there when the probe ran. |
| `settings` | A copy of the `config.toml` values that a job run there needs. |
| `sources` | Where each fact came from. |
| `notes` | What the probe could not do, and why. |

#### `measured`

- **When** is the moment the probe's apply makes the record, which its plan
  never holds ([`api.md`](api.md) § 3).
- **Where** is one of three places. It is a scheduler job where the kind's
  job ID variable is set. Otherwise it is a login node on a machine whose
  kind has commands, and a workstation on one whose kind has none.

#### `identity`

`identity` is the scheduler's cluster name, `ClusterName`, or the host
name of a machine without one. How a command tells its own machine by it
is § 9.3's.

#### `host`

`host` holds these, as the system the probe ran on reports them:

- the operating system;
- the architecture;
- the cores;
- the memory;
- the GPUs as the driver reports them: model, compute capability and
  memory.

#### `manager`

- **`manager` holds** these of the manager:
  - its kind;
  - its path;
  - its version;
  - its root.
- **Its platform**, `linux-64` or `linux-aarch64`, is what an environment
  built there is for.
- **`run_enters`** says whether `<manager> run -n femkit` runs inside the
  prefix the manager lists for the control environment there
  ([`envs.md`](envs.md) § 5.2). It is measured by running it once. It is
  `unknown`, with why, where that run fails or names no prefix.

#### `partitions` and `queues`

- **A partition's limits** are these:
  - `MaxTime`;
  - `MaxCPUsPerNode`;
  - `DefMemPerCPU` or `DefMemPerNode`, each kept as stated, never
    converted into the other;
  - the QOS it allows or denies.
- **A partition's node groups** each hold these:
  - a count;
  - cores;
  - memory;
  - GPUs per node, as `{type: count}`;
  - an architecture.
- **A queue** is a (partition, QOS) pair from the scheduler's association
  records. Its effective limits are these:
  - the shorter of the partition's `MaxTime` and the QOS's `MaxWall`;
  - the QOS's per-job cpu, memory and GPU caps, `MaxTRESPerJob`;
  - `MaxSubmitJobsPerUser`, shown and never counted, since femkit submits
    one job per launch (§ 6).
- **Where the account's QOS list cannot be read**, each partition is one
  queue with no QOS, and the record's notes say so.

#### `environments`

- **`environments` lists each environment femkit defines**, with the facts
  its state is observed from there ([`envs.md`](envs.md) § 2.1), never the
  state's name ([`core.md`](core.md) § 7). Beside those facts, it holds
  for each environment:
  - its install fingerprint and the version its version command stated,
    both from its manifest;
  - its GPU qualification.
- **The environments' platform** is the record's `manager.platform`,
  since that machine's manager built them.
- **Where the listing cannot run**, the part is `unknown`, with the reason.
- **It is a dated snapshot**: what `env list` answered at `measured`. It is
  shown, never taken for an environment's live state, which is observed on
  the machine itself ([`framework.md`](framework.md) § 3). From a
  workstation, it is the only view of a cluster's environments.
- **One reader, `record.listed`**, says whether the record lists an
  environment, and its state, observed from its facts by the environment
  table (`Machine.observe_named`). Prep reads it for its warnings (§ 3,
  step 4), and `job machines` and `job probe` to show that state beside
  each environment.
- **A record holding each engine environment's proofs**, so that a match
  made on another machine for this one reads them, is not built yet
  (plan § 4, M4; [`models.md`](models.md) § 6.3).

#### `settings`

- **`settings` holds** `activation.preamble` and `activation.command`,
  each under its own key and with its own type, as `config.toml` writes it
  ([`config.md`](config.md) § 3.1).
- **The probe copies them as they are**, and chooses none. They let a job
  be prepared on one machine for another.
- **After a change** to the machine's `config.toml` or its environments,
  the record is probed again.

#### `sources`

A fact's source is the command that measured it, `declared`, or
`config.toml` for `settings`.

#### The rules a record follows

- **The record is shown, never a veto** ([`framework.md`](framework.md)
  § 4). Prep reads it to say how a request sits on the machine.
- **A GPU card's type**, like any model name, is shown and never compared.
  A GPU ask is a count.
- **A partition is a queue, not a machine type.** One partition can hold
  nodes with whole GPUs, nodes with GPU slices and nodes with no GPU. Its
  node groups are the measurement. femkit derives no single "node size"
  from them.
- **Compute nodes are measured through the scheduler**, never from the
  host the probe runs on. `host` describes where the probe ran. On a
  cluster, prep checks a job against `partitions` and `queues`, never
  `host`.
- **Nothing about a site is in femkit.** No partition, QOS, queue name or
  limit is named in code or shipped data. Every one comes from the
  scheduler's answers, read by the commands and readers its kind declares
  (§ 7).
- **A limit has three answers.** It is a number. It is `unlimited` where
  the scheduler was asked and states none: `UNLIMITED`, `infinite`, or an
  empty `MaxWall`. Or it is `unknown`, with the reason it could not be
  read. Neither of the last two is counted against a request or read as
  zero.
- **Every other fact** is a value, or `unknown` with its reason.
- **One schema version.** A record of another version does not load.
  `job machines` then names its version, and the probe that rewrites it,
  run on that machine.
- **Unknown keys do not load.** Only the probe writes a record, never a
  person.

#### How a scheduler's answers are read

These rules bind every kind's readers. The examples are `slurm`'s.

- **Memory** is kept in whole MiB as the scheduler reports it, and
  converted only for display.
- **Every node is read** (`scontrol show node`), so node groups are exact.
  No `48+` range stands for a group, and nothing is cut to a column width.
- **A GPU entry** loses its affinity tail, and other generic resources are
  ignored. A count without a type is type `gpu`. A node that states none,
  `(null)`, has measured `{}`, never `unknown`.
- **A count is never guessed.** A GPU entry whose count does not read makes
  that node's GPUs `unknown`. A node's cores or memory that is no number is
  `unknown`. Each names what the scheduler wrote.
- **Which queues.** Associations are those of the user running the probe.
  One that names no partition holds on every partition. `no_submit` is not
  a QOS. A pair the partition denies, by `AllowQos` or `DenyQos`, is not a
  queue.
- **Each optional column is its own query**, so one column a site's
  scheduler does not know cannot cost the others. Columns are read by name,
  never by position.

### 9.2 Probing, declaring and writing

`job probe` measures the machine it runs on, and prints:

- the record: every part of § 9.1, a queue's memory cap,
  `MaxSubmitJobsPerUser` and a partition's policy among them;
- any facts it could not measure, and why;
- the exact command that would write what was shown.

It writes no record without `--write`. It writes an event log either way:
without `--write`, its plan is empty, and an empty plan is still applied
([`api.md`](api.md) § 3).

| option | does |
|---|---|
| `--write` | Writes `<config>/machine.toml`, this machine's own record. |
| `--write --name NAME` | Writes the record as `<config>/machines/NAME.toml` instead (§ 9). |
| `--set KEY=VALUE`, repeatable | Declares where a scheduler command is, where the probe cannot find it. |
| `--scheduler KIND` | Names the scheduler kind instead of detecting it. |

- **`--set`** declares a command by its role in the kind:
  `scheduler.commands.ROLE=PATH` or `scheduler.probe.ROLE=PATH`. A site's
  own submit wrapper is declared as `--set scheduler.commands.submit=PATH`.
  The declared value's source is `declared`.
- **Only command paths are declarable.** Nothing in `identity`,
  `partitions`, `queues`, `environments` or `settings` is, because a queue
  list typed on another machine is a guess.
- **`--scheduler`** still locates the kind's commands.

#### Detecting the scheduler

- **A kind with commands is detected** where its `submit` command is found
  or declared. A declared one stands for every kind with commands, so
  `--scheduler` is needed only where two kinds have them.
- **Where no kind is detected**, the kind is `local`.
- **Each other command the kind names is located.** One that is not found
  makes the facts it measures `unknown`, naming the command.

#### Replacing a record

- **Every difference from the existing record is shown**, partitions and
  queues field by field, as one block. Then one question is asked. No, or
  no answer, writes nothing. `--yes` accepts in advance
  ([`api.md`](api.md) § 4.2).
- **`settings` are copied, never asked about apart**, and their change is
  shown. Declining them would write a record that is stale at once.
- **A file there that does not load** is said, with its reason, and
  replaced only on consent.

#### Where it runs

- **Run it where it will be used.** On a cluster, run it there, on a
  login node or inside an allocation. `env bootstrap` runs it inside an
  allocation ([`envs.md`](envs.md) § 7.3).
- **The scheduler is asked the same way from either**, and `measured` says
  which (§ 9.1). A command not found there makes the facts it measures
  `unknown` (*Detecting the scheduler*, above).
- **Reading a record never probes.** Only `job probe` writes a machine's
  record, typed by the person or run by `env bootstrap` (§ 8). Every other
  command reads records only.

#### Its refusals

The probe checks these refusals in order:

| # | refusal | kind · code | subject |
|---|---|---|---|
| 1 | `--name` is `local` or of another form, or `--set` is of another form. | `UsageError` · `invalid-request` | the operation, `job.probe` |
| 2 | `--write` is given while this machine's activation is unset. | `Unstated` · `setting-unset` ([`config.md`](config.md) § 3.2) | the first setting unset |
| 3 | `--scheduler` names a kind femkit does not know. | `UsageError` · `no-such-kind` | the kind |
| 4 | No kind is named, and two kinds with commands are detected. | `Unstated` · `scheduler-unknown` | `scheduler` |
| 5 | `--set` names a role the kind does not have. | `UsageError` · `no-such-role` | the key |
| 6 | `--write` is given, and the kind's `submit` command is not found. | `Unstated` · `command-not-found` | `scheduler.commands.submit` |

- **Row 1.** For `local`, its sentence says the probe writes this
  machine's own record without `--name`.
- **Row 2.** Every job prepared for the record needs both
  `activation.preamble` and `activation.command`
  ([`config.md`](config.md) § 3.1). Its next step is `config init`.
- **Row 4.** Its next step is the probe again, with `--scheduler`.
- **Row 6.** Its next step is the probe again, with `--write`, the kind
  named by `--scheduler`, and `--set scheduler.commands.submit=PATH`.

### 9.3 Carrying a record, and which one is read

To prepare jobs on a workstation for a cluster:

1. On the cluster: `femkit job probe --write --name cluster-a`. This writes
   the cluster's `<config>/machines/cluster-a.toml`.
2. Copy `machines/cluster-a.toml` into the workstation's `<config>/machines/`.
3. On the workstation, `femkit job machines` shows that it arrived and
   loads. `femkit study prep STUDY --engine E --machine cluster-a` then
   writes the study's run folder for it, `runs/<study>/cluster-a/`, which
   is what is copied to the cluster (§ 1).

```mermaid
flowchart LR
  P["on the cluster:<br/>job probe --write --name cluster-a"] --> F["machines/cluster-a.toml"]
  F -->|"copied"| W["on the workstation:<br/>study prep STUDY --machine cluster-a"]
  W --> R["runs/&lt;study&gt;/cluster-a/<br/>each folder with its copy of the record"]
  R -->|"copied whole"| C["on the cluster:<br/>found by its copy's identity (§ 1);<br/>bash job.sh; job launch there not built yet (M4)"]
```

#### `job machines`

- **`job machines` lists** this machine's record, `<config>/machine.toml`,
  and every record in `<config>/machines/`.
- **For each, it shows** the name, the state, a one-line summary
  (scheduler, node groups, queue count), and when and where it was
  measured.
- **A record that does not load is listed**, with the reason, never
  skipped: a skipped record looks exactly like one never copied.
- **`job machines NAME`** prints one record, with the source of each fact.
  A `NAME` with no record is refused, `UsageError` · `no-such-record`.

#### Which machine a record describes

`local` is always the machine the command runs on. Its record is
`<config>/machine.toml`. Any record is told this machine's by its identity,
never by its name, in one function, `record.of_this_machine`. So on the
cluster, its own record `cluster-a` is this machine's, as `local` is.

#### Stale

A record whose identity is this machine's is **stale** where its `settings`
differ from this machine's `config.toml`. A run script built from it would
contradict this machine.

- **Where only its `environments` differ** from what `env list` reports
  now, it is not stale. Prep (§ 3, step 4) and `job machines NAME` say so
  beside the environment, naming `job probe --write`.
- **The comparison asks no scheduler**, so it runs on every
  `job machines`, `job machines NAME`, `doctor` and `study prep`. A change
  in the cluster's partitions or queues is not found this way. That is why
  every record shows when it was measured.
- **A record of another machine** cannot be compared from here, and is
  never stale.

#### A record's state

A record's state is declared as data in `femkit/data/states/record.toml`
([`core.md`](core.md) § 7), over the facts `jobs/record.py` gathers. The
first rule that holds gives the state:

- `absent`: its file is not there. For this machine's own record, `local`,
  that is no `<config>/machine.toml`.
- `unloadable`: its file does not load.
- `stale`: as above.
- `current`: otherwise.

These rules hold:

- **Every state allows `job probe --write`**, with `--name` for a record
  named other than `local`. This action is declared in each state's row.
  `doctor` and `job machines` name it for a record that is not `current`.
- **`job machines` observes every record by these rules.** A record that
  does not load is `unloadable`, whichever machine it was of, and its probe
  is run on that machine. A record that loads and names another machine is
  never compared, so its settings never drift, and it is `current`.
- **`record.toml` is the one home of the states' words.** `job machines`
  lists each record with its state by the name `record.toml` declares, and
  keeps no second set of its own.

#### The copy in a run folder

What each folder of a run folder keeps of its machine's record is § 1's.
Which record each step of prep reads, and what reads the copy, is § 3,
step 2's.
