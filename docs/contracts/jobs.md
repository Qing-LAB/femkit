# Jobs — requests, run scripts, runs and schedulers

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** machine records and the probe, the job request, preparation,
the run script, the run state machine, and how femkit uses a scheduler

## The short version

| rule | § |
|---|---|
| A **job** runs one command in one environment, with stated resources, on one node. A **calculation folder** holds the job's request, its scripts and its runs. This contract runs any calculation folder. It knows nothing of geometry, meshes or projects: a stage of a case's pipeline is one calculation folder ([`workflow.md`](workflow.md)) | 1, 2 |
| One writer makes a calculation folder. Every file of a calculation folder, a launch folder and a run is declared once, with its writer and its readers | 1 |
| A **batch** is one job that runs calculation folders that take nothing from each other, one after another. A **sequence** is one job that launches batches or single folders in turn. A study's case is a sequence of its stages, in their order ([`workflow.md`](workflow.md) § 5). **A job asks what its members ask together**: the largest counts and memory, the sum of their walls, and one queue. Each job keeps its request, header, walk (the script that runs its members in turn), launch record and log in a launch folder. Its members' runs stay where they always are. **Several jobs may be sent as one submission**, and that is their only relation (not built) | 1.2, 4.1, 4.2 |
| `job prepare` reads the request, **the calculation's own copy of its target's machine record**, and the scheduler kind. The copy is taken at the first prepare and never changed. `job prepare` writes a self-contained run script for the request as stated, and shows how the request fits the record | 3 |
| The run script is a **closed list of blocks**, taken from the person's earlier, cluster-proven run script. It opens its log and its exit trap before anything can stop it. It starts clean from the declared pass list ([`envs.md`](envs.md) § 5). It enters the environment as the target's record says: the record's preamble, verbatim, then its activation of the environment by its name ([`envs.md`](envs.md) § 5.4). It verifies the environment it entered. It runs the command on the environment's own `python`. It arranges no file. A **monitor** runs beside it | 4 |
| **Two facts, two files.** `ended.json` says how the command ended. `checked.json` holds the contract's verdict on what the command left. A run finishes when both say so | 4, 5 |
| A run is **one start**, and only `job launch` starts one. What the person brings is copied into a run. What a stage of the workflow made is **shared**: it is read where it was made, checked by its SHA-256. It is read in that folder's newest run at launch, which must be finished; or in the run `--from` names; or in the run that another share's run read. The run it was read in is recorded | 1, 2, 5 |
| A launch takes the members whose inputs finished, and names those it leaves out. **Every job ends with the next step.** That step is its maker's: it is asked of the maker, and never stored | 1.1, 1.2, 5 |
| A **run of sets** is one run whose work is several engine runs, as in the earlier tool's run of points. Each set is a run folder of its own below the run, and is *done*, *failed*, *not done* or *not run*. The run is finished once every set is done, and it shows its count. Launching it again takes over the sets that are done (not built) | 5.6 |
| A run's state is **observed** from its records, by the earlier tool's order of evidence. Its start counts before its launch record. The job's word, whether the job is still going, is **asked once, written once**, by whichever reader asks first. The states are `pending`, `queued`, `running`, `finished`, `failed` and `unreadable`. A calculation folder's state is declared too. It reads the folder's preparation, the job that holds it, and its newest run | 5 |
| **Every launch leaves an address** on this machine, as a server leaves its pidfile. `job list` shows each job and its runs' states. `job cancel ID` stops one. A launch here goes to the background, or is **waited on** and exits by how its runs ended | 5, 5.4 |
| **One job per launch**, on the person's command. femkit never submits in a loop, never retries, and never changes what a job asks for | 6 |
| What a scheduler is told comes from its **kind file**, made of closed lists of parts. Only the scheduler's irregular answers have readers, in `femkit/schedulers/` | 7 |
| A **machine record** holds what one machine offers, measured by `job probe` on it: its scheduler, queues, node groups, installed environments, where femkit is, and the settings a run script needs. This machine's record is `<config>/machine.toml`. A record of another machine is `<config>/machines/<name>.toml`. A record is shown, never a veto | 9 |

Turning a scientific model into solver input is not this contract's work.
That work produces the inputs a job request names. The shape of every part
below is the person's earlier tool's, proven on the cluster. femkit departs
from it only where a line here says so, and says why.

The fixes the jobs review wrote into §§ 1–5.5 are not built yet. Each will be
read again against the stage folders the translation makes, and then kept,
changed or dropped (plan § 4, J).

## 1. The calculation folder

```text
<calculation>/
├── job.toml          the request: written by a person, or by femkit's one writer (below)
├── <inputs>          the files the command reads, as the request lists them
├── <maker's files>   what the folder's maker keeps beside the request, such as a stage's stage.json
├── machine.toml      the calculation's own copy of its target's record, taken at its first prepare (§ 3)
├── <programs>        femkit's programs the request names, and the monitor, copied in by prepare
├── run.sh            the run script (§ 4)
├── submit.sh         the scheduler header that starts run.sh (targets with a scheduler)
├── prepared.json     what prepare resolved, written last
└── run-0/            one start: copies of job.toml, the inputs, run.sh (with the paths of
                      what it shares written in), submit.sh, the programs and
                      prepared.json; its outputs, its log, the monitor's log and its
                      records (§ 5.1)
```

Runs are numbered as the earlier tool numbers them: `run-0`, `run-1`, … Each
run takes the next unused number, not padded. `job launch` opens each run it
fills, the first one included. The earlier tool's prep put the request, the
inputs and the programs into its first run; femkit's calculation folder holds
them instead. So `job prepare` opens no run. What a run shares is found when
`job launch` fills the run, never at prepare.

A calculation folder is written in one of two ways:

- by a person, anywhere: a solver run on inputs they wrote;
- by femkit: a stage of a case's pipeline ([`workflow.md`](workflow.md) § 5),
  at the path its project's door forms ([`projects.md`](projects.md) § 2).

A job reads nothing outside its run but the files its request shares (§ 2).
A job command names a calculation folder by its path from the folder the
command runs in. Every next step femkit prints names the folder by its full
path, so the line runs wherever it is typed. The page sends full paths too.
A step meant for another machine carries the machine it runs on (`Action.on`,
[`web.md`](web.md) § 7.2). Examples are `job prepare --target`'s own step for
its target, and a maker's step. Such a step is a line for that machine, and
is never run here.

### 1.1 How femkit writes one

- **One writer.** femkit writes a calculation folder through one function,
  `jobs.folders.write(folder, request, files)`. Before the folder's first
  prepare, it writes the request, its inputs and the maker's files. The
  maker's files are these:
  - **A launch folder's `maker.json`**,
    `{"action": <the Action that writes it again>}`.
    - The action is held without its project. The maker finds the project
      from the launch folder's own place, through the door. So a project
      renamed, removed and restored, or a demo replaced, keeps its jobs'
      next steps ([`projects.md`](projects.md) § 7).
    - The projects domain says where a folder lies. It is handed down at
      femkit's start beside the makers, in one shape
      (`jobs.makers.HandDown`, its `places`; [`api.md`](api.md) § 6). So
      the action offered and asked carries the project it lies in now.
    - `maker.json` is declared in the catalogue, so the jobs domain offers
      the action without knowing what it does. It holds nothing that
      follows the job: what follows is read from the maker's own states
      ([`workflow.md`](workflow.md) § 5).
    - **Every job ends with the next step.** `job launch`, `job status` and
      a launch folder that reads `done` end with the next steps that the
      operation `maker.json` names would end with now. The jobs domain asks
      them of that operation's one function. The maker's domain hands that
      function to the jobs domain at femkit's start, keyed by the operation
      ([`framework.md`](framework.md) § 5). The earlier tool's `launch` and
      `status` end with the task's next step in the same way.
    - A maker femkit does not have says so: `maker-unknown` (§ 1.2). A
      maker that refuses says why, with a warning carrying its refusal's
      code and steps. That warning is never taken for no steps.
  - **A stage's `stage.json`**, declared by the workflow in `stages.toml`
    (`made_from`). The catalogue holds only its slot.

  Nothing else writes into a calculation folder but `job prepare`,
  `job launch`, a run's script and the records of § 5.1.

  The maker writes its request again, its resources alone
  (`jobs.folders.restate`), where the folder's state allows `prepare`: no
  job holds the folder, and no run of it goes. Otherwise it is refused as a
  prepare is there, in its state's own words (§ 5.5): `held`, naming the
  job; or `not-allowed`, about a run that goes. The refusal carries its
  state's next steps. How a folder runs may change, never what it runs. The
  earlier tool likewise prepares a stage again when only how it runs
  changes. The folder is then `stale`, and is prepared again (§ 3).
- **One catalogue.** Every file of a calculation folder, a launch folder
  (§ 1.2) and a run is declared once, in `femkit/data/jobs/files.toml`. Its
  entry gives the file's name, its writer, its readers, and whether a run's
  copy of it is made. The earlier tool keeps one catalogue of a run's files
  in the same way.
  - The catalogue is the file which `jobs/layout.py` reads through the
    per-invocation cache. Every name the code reads is declared there, or
    the catalogue does not load.
  - It also holds what the jobs domain says beside those files: each reason
    the run script stops with (§ 4), and what a folder held by a job still
    going says of that job (§ 5.5, `held`).
  - `schema docs` renders each file's row, its writer and its readers, into
    `docs/reference/` (parked with the jobs fixes). This section's tree and
    § 5.1's records are a summary of that page.
- **Programs.** A request may name femkit's own programs, `programs`, by
  their path in `femkit/engines/`. A program may be a stage program, the
  person's runner, the generic check of declared outputs, an engine's
  conversion, or the engine's reader of a solve's log. Each is an entry of
  the one registry of femkit's programs, `femkit/data/programs.toml`, keyed
  by its path ([`workflow.md`](workflow.md) § 2.1;
  [`envs.md`](envs.md) § 5).
  - `job prepare` copies each program into the calculation folder, under
    its file's last name. With it go the modules its entry names, the two
    modules every such program has, and the monitor. Each of these is
    declared in the registry, with where it lies. `job prepare` records
    each one's SHA-256, serial and date in `prepared.json` (§ 3).
  - `job launch` copies into each run each file of femkit's code that
    `prepared.json`'s `copied` names, and `prepared.json` itself, from the
    calculation folder, never as femkit holds them now. The
    earlier tool copies its bundles beside the deck at prep in the same way
    ([ADR 0027](../decisions/0027-the-translation.md) decision 8).
  - The catalogue of files names each such file, its writer and its
    readers. It never says where the file comes from: that is the
    registry's.
  - A program the registry does not hold is refused, `no-such-program`.
  - A run never reads femkit's checkout. A checkout changed between prepare
    and launch never reaches a run.
- **One process.** A request may state `one_process = true`, as the earlier
  tool marks an engine that runs one process. Such a request states
  `ranks = 1`, and `job prepare` refuses another count. Inside a job that
  holds more ranks, it runs with its own one (§ 1.2).

### 1.2 Batches and sequences

- **A job goes whole the first time**, through `job launch` of its launch
  folder, as the earlier tool's group goes whole. A member or part is
  launched alone only again, once it ran, finished or failed (§ 5.5, rows 8
  and 10). This one rule is the workflow's too
  ([`workflow.md`](workflow.md) § 5).
- **A batch** is calculation folders that take nothing from each other, run
  in one job. On disk a batch is nothing new. Each member is prepared as it
  would be alone, with its own request, scripts and runs. The batch's one
  job keeps its request, its header, its walk, its launch record and its log
  in a **launch folder** of its own. The walk is the script that runs each
  member's run script in that member's own new run, one after another. A
  member that fails does not stop the others (§ 4.1).
- **A sequence** is batches or single calculation folders, in the order in
  which each takes from those before it. It is sent as one job. Its walk
  launches each part inside the job with femkit's own `job launch`, waited
  on (§ 4.2). Each part is planned when its turn comes. So it takes what it
  shares from runs that the parts before it have just finished, under every
  check a launch has.
- **A launch folder states its job's resources**, explicitly, in its
  request. One job is one batch with one set of resources, and every member
  and part inside it runs with what the job holds (the person, 2026-11-25).
  Each member's and part's request states the job's queue, wall and memory.
  Its counts fit inside the job's: `ranks × threads` no more than the job's
  cores, and `gpus` no more than the job's. `job prepare` refuses a request
  that differs, naming each value.
- **What a job asks is what its members and parts ask together.** This is
  the earlier tool's rule for a sequence, and this is its one statement
  ([ADR 0032](../decisions/0032-one-job-per-case.md) decision 9):
  - one queue, which every member names;
  - the largest ranks, threads, GPUs and memory that any member asks;
  - the sum of the members' walls, because they run one after another.

  The job's fit names each member that asks less than the job holds. The
  rest of the job's cores and GPUs are idle while that member runs.
  Whoever writes a launch folder derives its resources this way, from what
  each member needs. It does not derive them from the member's request,
  which states the job's. For a study's jobs, the workflow derives them
  from the study's tables of what each stage asks
  ([`workflow.md`](workflow.md) § 5).
- **Two queues make no job.** On a machine with a scheduler, members that
  name two queues, or GPU members that ask two different counts, cannot
  share one header. What writes the launch folder refuses them. For a
  study's jobs, that is `study prep` ([`workflow.md`](workflow.md) § 7).
  The earlier tool refuses such a sequence at prep in the same way. A
  machine with no scheduler writes no header (not built, plan § 4, M4).
- **A launch takes the members whose inputs finished.** It leaves out these
  members, and names each:
  - a member whose shared input did not finish, with the input it waits
    on. A batch's own launch leaves it out, and so does a part's launch
    inside a sequence;
  - a member that a job still going has, held, queued or running;
  - a member whose newest run finished, whose outputs the parts after it
    take. This happens when a sequence is written again for the parts an
    earlier job left.

  The walk goes on to the next part. Once a member it left out has its
  inputs finished, the launch folder offers its launch again, which
  continues it (below). So one failed input never holds back the members
  that have theirs. A launch none of whose members' inputs finished is
  refused, `shares-unfinished`, naming each input. A stage depends on its
  own inputs alone (the person, 2026-11-25). So a batch of independent
  members never fails as a whole. Only a part's refused launch, or a stop
  signal, ends a sequence's job. A calculation folder launched outside a
  sequence after its run finished makes a new run (§ 5.3).
- **Several jobs may be sent as one submission** (the person, 2026-12-02:
  "several jobs can be combined for one submission but that's pretty much
  their only relation"; [ADR 0032](../decisions/0032-one-job-per-case.md)
  decision 7). This is the earlier tool's sequence of groups, named at one
  prep.
  - The submission is one job. It launches each of its launch folders in
    turn, and each runs as it would run alone.
  - Its header is written before any launch, never by the launch. It asks
    what its jobs ask together, by the rule above.
  - It keeps its header, walk, launch record and log in a launch folder of
    its own, whose members are launch folders. This is the one place where
    a launch folder is a member. A batch and a sequence refuse one
    (`member-is-launch`, `part-is-sequence`, § 3).
  - A job whose inputs have not finished is left out and named, and the
    next job goes on.

  It is not built yet. Neither is the command that writes it, nor its
  folder's place and name. The jobs layer designs these from the earlier
  tool's (plan § 4, J). Until then, a launch sends one job.
- **Once every member or part finished**, the launch folder reads `done`
  (§ 5.5). `job status`, `job list` and a launch waited on then end with its
  maker's next steps (§ 1.1). No launch folder stores what follows it. A
  study's next job is offered by the states of its own stages, which wait
  on this job's stages ([`workflow.md`](workflow.md) §§ 5–6). Nothing runs
  it but the person.
- **Launched again to continue**, as the earlier tool launches a group again
  whole. A job that ended (stopped at its wall, failed, or cancelled) is
  continued by `job launch` of its launch folder again. Its walk uses each
  member or part that finished, and runs the rest anew, each in a new run.
  The folder keeps each launch's record and log.
  - Its maker may write it again: its request, its members and its header.
    Each launch's record and log are kept. A study's prep does this when it
    writes a case's job from the study as it stands
    ([`workflow.md`](workflow.md) § 5). Launching the folder again then runs
    what has not finished.
  - What wrote a launch folder is named by its maker's file, `maker.json`.
    So `job status` offers that maker's action without knowing what wrote
    the folder (§ 1.1), for a folder whose members changed (§ 5.5).
  - An action naming an operation femkit does not have is never offered.
    `job status` says so with a warning, `maker-unknown`, naming the
    operation. No old name is kept to map it (conventions § 2).
  - A member or part that a job still going holds is prepared or launched
    by nothing but that job's own sequence (§§ 3, 5), as in the earlier
    tool.

## 2. The job request — `job.toml`

```toml
environment = "elmer"                  # an environment, by name
command = ["ElmerSolver", "case.sif"]
inputs = ["case.sif"]                  # copied into each run
name = "bowtie-gap"

[resources]
ranks = 4
threads = 2                            # per rank
gpus = 0                               # per node, a count; 0 states "no GPU"
wall = "02:00:00"
memory = "16G"                         # per node
partition = "<partition>"              # the queue, on a machine with a scheduler
qos = "<qos>"                          # where the record lists QOS for the partition
```

A request femkit writes for a stage may add:

```toml
programs = ["stages/check_mesh.py"]              # femkit's own, by their path in femkit/engines/, copied in by prepare (§ 1)
one_process = true                               # § 1
outputs = ["mesh.msh", "regions.json"]           # what its contract promises; made read-only once checked
check = ["{python}", "check_mesh.py", "recipe.json", "regions.json"]   # the contract's check of them
shares = [{ folder = "../../geometry/3f2a…", file = "geometry.xao" }] # made by another calculation folder
sets = ["wavelength-500nm", "wavelength-600nm"]  # a run of sets, each set's input in sets/<name>/ (§ 5.6; not built)
```

A share may be placed by its fixed name, or read through another share's run
(below):

```toml
before = ["{python}", "check_names.py", "names.json", "{share:report.json}"]   # run before the command; must pass
shares = [
  { folder = "../../convert/9c1e…", file = "report.json" },
  { folder = "../../mesh/77b0…", file = "mesh.msh", through = ["../../convert/9c1e…"], placed = true },
]   # NGSolve's solve of a component's own mesh: the mesh its conversion's run read, a link `mesh.msh` in
    # the run; Elmer's shares its conversion's folder `mesh` itself, placed as `mesh`
```

A batch's or a sequence's request, in its launch folder, holds `members` or
`sequence`, as paths from its folder, and its job's resources (§ 1.2):

```toml
name = "size-0.05m-elmer"                       # one case's job: its stages in order
sequence = ["../../mesh/77b0…", "../../convert/9c1e…", "../../solve/4d5e…", "../../read/a1b2…",
            "../../observe/c3d4…"]
[resources]
…
```

The schema model is the authority for every field (`docs/reference/`). Each
`[resources]` field declares its roles on itself, in `roles`:

- shared by a job and every member inside it: `partition`, `qos`, `wall`,
  `memory`;
- read only where a scheduler is: `partition`, `qos`, `memory`;
- the queue: `partition`, `qos`.

The fit, a member's statement and a stage's folder writing read these roles
(`Resources.holding`, `Resources.shared`). None of them keeps a list of the
names written again. The request holds only what this calculation asks for,
and nothing about a machine.

- **Every resource is stated**, and none is defaulted
  ([`framework.md`](framework.md) § 4). `ranks`, `threads` and `gpus` are
  always stated. `wall`, `memory` and the queue are stated on a machine with
  a scheduler. On a machine without one, the queue and memory are not read,
  and preparation says so. So one request serves a cluster and the
  workstation. There, a stated wall is the run's own, and the run is told it
  (§ 4, block 10).
- **One node.** A job runs on one node. `memory` and `gpus` are stated per
  node, as the record measures nodes and the scheduler grants them. So a job
  across several nodes would add a node count, without changing what either
  field means.
- **A GPU ask is a count.** No field names a card.
- **One spelling each.** `wall` is `[D-]HH:MM:SS`, with at least three
  parts. `04:30` is refused, because a scheduler reads it as four minutes
  thirty. `memory` is a positive whole number with its unit (`K`, `M`, `G`,
  `T`, `P`). A bare number is megabytes to SLURM, and `--mem=0` means the
  whole node.
- `partition` and `qos` together name one of the target's queues (§ 9.1).
  Which queue to spend the wall time in is the person's judgement.
- **`{share:FILE}` names a shared file** in a `command` or `check`. It is a
  placeholder of the core's one grammar ([`core.md`](core.md) § 2.1). At
  launch it is written as the file's path from the run's folder (§ 5).
- **`{python}` is the environment's own `python`**, the one block 9 verifies
  (§ 4). It is a placeholder of the core's one grammar
  ([`core.md`](core.md) § 2.1). Its name is declared once, in
  `femkit/definitions/stages.py`, the lowest layer that reads it. The
  request reads it from there (not built yet, plan § 4, J). So a command
  never finds a `python` on `PATH`. The earlier tool runs everything on its
  environment's `python` by its path, since a site's `python` can stay first
  on `PATH` after an activation.
- **What the person brings is copied; what the workflow made is shared**
  (the person, 2026-11-25).
  - **Copied.** An input is a file of the calculation folder, copied into
    each run. This is the person's earlier rule: every file is a real copy,
    since a link dangles once a folder is synced elsewhere, and an engine
    may write into a file it continues from. A file an engine continues
    from is an input too, and copied.
  - **Shared.** A file another calculation folder made, such as a geometry
    or a mesh, is shared. The request names that folder and the file. The
    run reads the file where it was made, in that folder's newest run,
    which must be finished. An older run never stands in (the person's
    earlier rule). The run reads the file by its path from the run's own
    folder, which `job launch` writes into the run's copy of `run.sh`.
  - **A shared file takes no name in the run.** A run's inputs, programs
    and outputs each have their own name, and the shares theirs. So a stage
    can share a file and write one of the same name. The pass-through
    mesher shares the script's `mesh.msh` and writes its own
    ([`workflow.md`](workflow.md) § 2.3).
  - **But a share `placed`** takes its `file`'s name in the run. This is
    for a program that reads a share by a fixed name. ElmerSolver reads its
    mesh as `Mesh DB "." "mesh"`, the folder `mesh` in the folder it runs
    in, and takes no option naming another. A placed share is a symbolic
    link to the shared file or folder. A shared folder's every file is
    recorded in its run's `outputs.json` and checked. `job launch` makes the
    link as it fills the run. The link is relative, so it holds wherever the
    project moves. The run script arranges no file (§ 4). The share is still
    read in place, and each file's SHA-256 is checked as any share's is (the
    person's decision, ADR 0016 decision 10: what the workflow made is read
    where it was made).
  - Measured 2026-11-28, with ElmerSolver of Elmer 26.2, run from a folder
    holding a link `mesh` to a mesh folder, relative or absolute, serially
    and on two ranks. It reads the mesh through the link. Unless its input
    names a results folder, it writes its default outputs into the mesh
    folder, the link's target. So an input that would write there is
    refused before it is written ([`models.md`](models.md) § 9.1).
  - A request states `placed` per share, from its stage kind's role
    ([`workflow.md`](workflow.md) § 2.1).
  - A shared file lies beside the run, in the same project's run folders,
    so its path holds wherever the project moves. `job launch` first checks
    its SHA-256 against that run's `outputs.json`. The file was made
    read-only when its run finished. So a run can never read a shared file
    that changed.
  - **A share read through another run**, `through`, lists the folders
    whose runs lead to it. The launch reads a run of the first `through`
    folder. That run's `shared.json` names the run it read of the next
    folder, and so on through each folder `through` lists. The share is
    read in the run so named of its own folder, never in that folder's
    newest run. So an observe stage reads the engine's mesh report and the
    geometry's `groups.json` of the very mesh its solve's run read. And
    NGSolve's solve of a component's own mesh reads the very mesh its
    conversion read ([`workflow.md`](workflow.md) § 2.1). With the map
    (plan § 4, T, "The map"), the observe stage's script reads the regions
    of that mesh report as `defs.engine.groups.<group>.regions`
    ([`translation.md`](translation.md) § 9).
  - **The run a share was read in is recorded.** `job launch` writes
    `shared.json` into each run it fills. For each share it holds the
    share's folder; the run it was read in; whether `--from` named that run,
    or which run's record led to it; the file; and its SHA-256. The earlier
    tool's run records the run it continues from in the same way. So a run
    says which run it read, however many runs that folder has later. A
    stage launched again reads the newest run at that time
    ([ADR 0027](../decisions/0027-the-translation.md) decisions 5, 9).
  - **`job launch DIR --from RUN`** names another run to read, as the
    earlier tool's `--from` names the run a stage continues from. It is for
    a calculation folder launched alone. `RUN` is a run of a folder its
    request shares from, given by its path. It is read in place of that
    folder's newest run. Any run of it may be named, finished or not, as the
    earlier tool's `--from` takes the run it names. One not finished is a
    warning of the launch, naming its state. Each file it holds is checked
    against its `outputs.json` where it has one, as any share is. The run
    read is recorded as named by `--from`. A share read through it follows
    from it.
  - A request names a share by its folder alone, never by a run of it.
  - An output whose artifact is a folder is shared file by file. Each file
    is recorded in `outputs.json` by its path from the run.
- **`before`** is a command run before `command`, in the same environment
  and run. It is femkit's own program, as `check` is. Where it does not exit
  0, the command is not run. `ended.json` records its status and its reason,
  *stopped before the command*, with what it found. The check then runs, as
  after any failure. A solve's names check is one such program
  ([`workflow.md`](workflow.md) § 2.1).
- **A check is the contract's verdict.** `check` is a command run after
  `command`, however the command ended, in the same environment and run. It
  is given the inputs, what the command left, and the command's exit status
  in `FEMKIT_COMMAND_STATUS`. So a failed solve's check reads its log and
  says why it failed ([ADR 0027](../decisions/0027-the-translation.md)
  decision 11). A check never passes a run whose command did not exit 0. It
  writes two records:
  - its verdict, `checked.json`: passed, or failed with its reason. A passed
    run may carry warnings, each with its code and sentence, which every
    reader shows beside the run's `finished`. One such warning is a solve
    whose solver did not converge (`not-converged`,
    [`models.md`](models.md) § 9.1);
  - when passed, each output's SHA-256, in `outputs.json`, for exactly the
    outputs the request lists. An output may be a folder, as an artifact
    type may be ([`workflow.md`](workflow.md) § 2.2). The request lists it
    by the folder's name. It is recorded file by file, each by its path
    from the run, under that folder, with at least one file.

  It then makes the outputs read-only. It writes its records in the shapes
  `femkit/engines/stages/documents.py` declares. A check that only exits 0
  leaves its run `failed` (§ 5.2). femkit's own checks write their records
  through that module. How the command ended and what its contract found
  are two facts, in two files. A geometry script that exits 0 having made no
  geometry reads `failed`. It says that the script ran and its result did
  not hold.
- **A prepared case's request** (not built yet, plan § 4, T) lists:
  - each input, with its SHA-256 and whether it was generated or customized
    (`{ path = "case.sif", sha256 = "…", origin = "customized" }`);
  - the steps to run before and after the command (`steps.before`,
    `steps.after`).

  It names its environment by name alone, as every request does. Which
  build of it a run entered is the run's own record, `started.json`
  (§ 4, block 9), never a reason to stop
  ([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).

  Folder writing writes each of these from the solve's `stage.json`, the one
  home of what the solve was prepared for. The request carries what this
  domain checks. It is never a second record that a reader above this
  domain reads ([`models.md`](models.md) § 9.4). `job prepare` refuses an
  input whose hash differs, naming `study prep`.

## 3. Prepare

`job prepare DIR [--target NAME]` runs the steps below.

- A refusal writes nothing. A refusal is a missing statement; a statement
  that contradicts the record ([`framework.md`](framework.md) § 4); or an
  input whose hash differs from its request.
- Everything the record says about the request is shown as a warning, and
  the job is prepared as asked.
- Nothing here probes a machine.
- A batch or a sequence is prepared whole, every part for its target. So no
  part runs a script made for another machine.

**A prepare planned in memory.** The same steps run on a request that a
maker holds, for a folder it has not written yet. The request, its files and
the target's record are given, not read from disk. So a maker that writes
many folders, `study prep` ([`workflow.md`](workflow.md) § 7), plans every
prepare before it writes any. Every refusal below comes first, and the
folder and its prepared files are then written together
(`jobs.prepare.planned`).

1. **Request.** Load `job.toml`. For a prepared case (§ 2), refuse an input
   whose SHA-256 differs from the request's, naming `study prep`.
2. **Target.** **The calculation's own copy of its target's record**,
   `machine.toml`, is the record every later prepare and launch reads. So
   what a calculation was prepared for never changes under it. This is the
   person's earlier rule: the copy is taken at the first prepare and never
   changed, whatever was probed since.
   - The first prepare takes the copy. It takes it from the record
     `--target` names. Without `--target`, it takes `local`, this machine's
     own record, `<config>/machine.toml`, when no record of another machine
     is present in `<config>/machines/`. When one is, the first prepare is
     refused, and lists every record with the `--target` line for each.
     Being asked costs one flag; preparing for the wrong machine costs a
     queue wait.
   - A later prepare reads the copy, and needs no `--target`. A later
     prepare naming another record is refused, since a second target is a
     second calculation. This is the earlier tool's rule, whatever machine
     that record is of.
   - A target with no record, `local` included, is refused, naming
     `job probe --write`.
   - A record, or a copy, that does not load is refused with its reason. It
     is never replaced by the next source.
   - A record of this machine that is `stale` (§ 9.3) is refused at the
     first prepare, the one that takes it. A later prepare reads the copy,
     and asks nothing more of the record.
3. **Statements.** Each of these is refused, naming what to state:
   - a resource § 2 requires that is stated nowhere, or is mis-spelled;
   - with a scheduler: a record that lists no queues, naming the probe that
     renews it; no queue named; or a (partition, QOS) pair that is not one
     of the record's `queues`. The refusal lists the record's queues, with
     the request's fit on each;
   - a record whose `activation.preamble` or `activation.command` is unset;
   - `one_process` with `ranks` other than 1;
   - a member or part whose queue, wall or memory is not its launch
     folder's, or whose counts do not fit inside them (§ 1.2).
4. **Environment.** This step looks at the request's environment, and, with
   `gpus > 0`, its CUDA environment, `<name>-cuda`
   ([`envs.md`](envs.md) § 3.5). It reads the record's
   `environments`, which is `env list` on the target as of the record's
   `measured` time (§ 9.1). Each of these is a warning:
   - the environment is not installed there;
   - it is in a state other than `ready`;
   - with `gpus > 0`, it is not GPU-qualified (`passed`,
     [`envs.md`](envs.md) § 6.5).

   Each warning names what settles it on the target: the listed state's own
   next steps from the environment table ([`envs.md`](envs.md) § 2.2), or
   `env validate NAME --gpu` on a GPU node. When the
   record could not list environments, nothing is said. The run script stops,
   saying so, if the environment is not there (§ 4). Whether an environment
   was built for another platform than a partition's nodes is shown with the
   scheduler's targets (plan § 4, M4).
5. **Fit.** This step shows how the request sits on the record, since one
   node must hold all of it.
   - With a scheduler, it goes node group by node group of the named
     partition. It shows how many nodes hold the whole request, of how many,
     as a share never rounded to none or all. The whole request is
     `ranks × threads` cores, the memory, and the GPUs, counted whatever
     their type. It shows every limit of the queue the request is over, with its
     numbers. When no node holds the request, it shows which node groups
     lack what, each lack once.
   - Without a scheduler, it shows the `host`.

   A limit the record does not state, or states as `unlimited` or
   `unknown`, is not counted. A misfit is a warning. The request is never
   changed, and the scheduler's answer at submission is shown.
6. **Render.** Write `run.sh` (§ 4), and, for a scheduler, `submit.sh` from
   its kind's header (§ 7). Both use the request, the record's facts and its
   `settings` (§ 9). Render a batch's and a sequence's header too, from the
   resources its request states (§ 1.2). A batch's and a sequence's walk is
   written by the launch that sends it (§ 5).
7. **Commit.** Take the record's copy, on a first prepare. Copy into the
   folder the programs the request names, and the monitor. Write the
   scripts. Then write `prepared.json`, last. It holds:
   - the target's name;
   - `request`, the SHA-256 of `job.toml` as prepared, so a launch refuses a
     request changed since (`prepared-stale`, § 5);
   - the environment, by its name, none for a batch or a sequence;
   - the resolved resources;
   - the SHA-256 of each script, each program, its modules and the
     monitor, and `machine.toml`, so a launch refuses any of them changed
     since;
   - `copied`: each file of femkit's code it copied in, by its name in the
     folder, with its path in `programs.toml` and the serial and the date
     its entry carries ([`workflow.md`](workflow.md) § 2.1). A program the
     request's command, `before` or check names carries that role:
     `command`, `before` or `check`. So the folder says which version of
     each file of femkit's it holds;
   - for a member of a batch or a part of a sequence, the launch folder it
     is prepared with.

Preparing again writes the scripts again, and copies femkit's files as they
are now. Earlier runs keep the copies they ran, and each keeps its copy of
`prepared.json` (§ 5). A prepared folder runs what it was prepared with: a
femkit update changes nothing in it. `case show` compares each copy's serial
with the one femkit carries now and marks a newer one
([`workflow.md`](workflow.md) § 7). To run with the newer code, the person
prepares again. [`framework.md`](framework.md) § 5.1 maps `prepared.json`
beside every other fingerprint.

| refusal | kind · code | subject |
|---|---|---|
| no record chosen while another machine's is present | `Unstated` · `target-unchosen` | `--target`; next: one `job prepare … --target NAME` per record |
| `--target` names no record there is | `UsageError` · `no-record` | `--target`; next: `job machines`, `job probe --write` |
| the target `local` has no record: there is no `<config>/machine.toml` | `Unstated` · `no-record` | `local`; next: `job probe --write` |
| a record or the copy does not load | `DefinitionError` · its own | the file |
| a record that is `stale` (§ 9.3), at the first prepare | `Refused` · `stale` | the record; next: what its state allows |
| `--target` names another record than the copy's | `Refused` · `target-other` | `--target`; next: `job prepare` without it |
| a statement missing or mis-spelled | `Unstated` · `resource-unstated`, or `UsageError` | the key |
| no queue, or a queue the record does not list | `Unstated` · `queue-unstated`, `Refused` · `queue-unknown` | `partition`, `qos` |
| the record's activation unset | `Unstated` · `setting-unset` ([`config.md`](config.md) § 3.2) | the first setting unset. Next: `config init`, which asks for the activation |
| `ranks > 1` in an environment on no MPI | `Refused` · `no-mpi` | `resources.ranks`: only an environment whose toolchain has an MPI starts several ranks ([`envs.md`](envs.md) § 3.3) |
| the record names a manager femkit has no kind file for | `Unstated` · `manager-unknown` | the record. Next: `job probe --write` |
| the record's activation command has no form in its manager's kind | `UsageError` · `activation-unusable` ([`envs.md`](envs.md) § 3.8) | `activation.command`. Next: each of the kind's forms, by `config set` on that machine, then `job probe --write` |
| `one_process` with `ranks` other than 1 | `Refused` · `one-process` | `resources.ranks` |
| a member or part whose queue, wall or memory is not its launch folder's, or whose counts do not fit inside them | `Refused` · `member-differs` | the member, each value |
| an input whose hash differs | `Refused` · `input-changed` | the input; next: `study prep`. This holds for a prepared case (plan § 4, T) |
| a share `placed` under a name the run would already hold: an input, a program or another placed share of that name (§ 2) | `UsageError` · `placed-twice` | the share |
| a state that allows no prepare, in its own words (§ 5.5). The folder is held by a job still going; or its newest run is queued or running; or its newest run's launch record is unreadable; or it is a launch folder launched | `Refused` · `held`; `not-allowed`, about the run; `unreadable`, about its launch record; `not-allowed` | the folder, or the run or record said; next: what its state allows |
| no request; an environment, a program or a scheduler kind that does not exist; a member that is itself a launch folder; a part that is itself a sequence | `UsageError` · `no-request`, `no-such-environment`, `no-such-program`, `no-such-kind`, `member-is-launch`, `part-is-sequence` | the folder or the key |
| a lock held | `Busy` | the folder's lock (§ 5) |

## 4. The run script

The run script is self-contained.

- It takes no count as an argument. The request is the one source of the
  counts, which prepare writes into the script.
- It reads only three things: what the scheduler granted; its own run
  directory, which `job launch` has already filled (§ 5); and the files its
  request shares, by the paths written into it.
- It creates no directory, copies no file and changes directory nowhere.
  Anything that computes, decides or arranges files is femkit's Python, on
  the host, before the script starts.

Before it enters its environment, it starts clean, as every process femkit
starts for an environment does ([`envs.md`](envs.md) § 5). It is started
in a shell: the scheduler's, or the one `job launch` starts it from. Of that
shell's variables it keeps only those the declared start passes, with the
job variables its scheduler kind declares, and none that the start removes.
`PATH` is the system's. The shell's functions stay, a batch job's `module`
among them. Then the target's preamble runs as the record states it, and the
activation enters the environment, as the target's record says. After the
activation nothing is filtered.

What the script says when it stops is the catalogue's `[stops]`
(`femkit/data/jobs/files.toml`, § 1.1).

- `[stops]` holds every reason the script stops with, each by its name.
  Among them are a wrong argument or folder, a second start, the gate, and a
  walk's refused part.
- Each reason's sentence is said there. No such sentence is written in code.
- The values a sentence names are filled in as the script is written, or
  expanded as it runs. The values a sentence may name are those its reason
  names.
- A script that would stop for a reason the catalogue lacks, or with a
  sentence naming a value its reason does not give, is not written:
  `DefinitionError` at the catalogue's key, `stops.<reason>`.

Its blocks, in order, form a closed list. Adding one is a change to this
contract:

| # | block |
|---|---|
| 1 | Strict mode (`set -euo pipefail`). Its one argument is its run directory. It stops unless it runs there: the directory is checked, never changed to. `-h` prints its usage. **The one dry-run grammar** is `bash run.sh --dry-run`, typed inside the folder that holds the script. That folder is a run's folder, whose copy of the script holds each share's path as its launch wrote it. Or it is the calculation folder, where each share reads as its request names it, not yet found. A dry run takes no directory: the folder it is started in is the one it would run in, checked to hold this script. It asks for what the script would run, printed at the end of block 9. Blocks 2 to 6 then pass, writing nothing: no start refused or recorded, no gate, no log, no record. It exits 0. The earlier tool's dry run likewise passes its start's records and stops after its environment is entered ([ADR 0027](../decisions/0027-the-translation.md) decision 11). Any other argument is refused, exit 1 |
| 2 | **One start per run.** Refused when the directory already holds `started.json` |
| 3 | **The launch-door gate.** Refused, exit 2, writing nothing, unless `FEMKIT_LAUNCHED_BY` holds `job launch`'s claim, `femkit job launch`. `job launch` sets it in the started process's environment here, and on the submission line with a scheduler. Only `job launch` starts a run. A run's records are its launch's, and a start made without them is one that no reader can place (the person's earlier rule) |
| 4 | Write `started.json` (§ 5.1), the script's first write. It holds the time and the host. From the kind's job variables, it holds the scheduler job ID, and the ranks, cores per rank, cores on the node, GPUs and nodes granted. Set `FEMKIT_JOB_STARTED`, the job's start in epoch seconds, to now, unless the job's header or walk has set it |
| 5 | **The run's log.** The script's standard output and error are teed into `run.log`, so a scheduler's output file holds them too. A `PIPE` from the tee is handled: its line is appended to `run.log` directly, and `PIPE` is ignored from then on. The lines a stop writes are appended to `run.log` directly too. Otherwise a stop that kills the tee would kill the script by a broken pipe (measured with the earlier tool). `PIPE` is handled, not ignored from the start. An ignored signal is inherited by every child, the command included, where a handled one is reset to its default (the earlier tool's rule) |
| 6 | Traps. One EXIT trap runs however the script ends. When the script stopped on its own before writing `ended.json`, the trap writes it, with that status and its reason, *stopped before its end*. The script stops on its own when a block failed under `set -e`, or stopped with a reason. The trap then stops the monitor, and waits up to 10 seconds for its closing lines. Within the same 10 seconds, it first waits for the monitor to have opened its log, so a run that ends at once still leaves a closing record. One handler serves every signal that stops a run: HUP, INT, QUIT, ALRM, TERM, XCPU, XFSZ, VTALRM, PROF. It logs the signal and exits 128 + its number, **without** `ended.json`. A forced stop is told by the scheduler, by the job found gone, or by the monitor's closing record (§ 5.2), never by a record the script writes. USR1 and USR2 are logged, and the run goes on |
| 7 | With `gpus > 0`, add the GPU model the driver reports to `started.json` (no count). With no device visible, stop with that reason. What is visible is read from the scheduler's GPU grant, else `CUDA_VISIBLE_DEVICES`, else the driver's own list. **It applies to a dry run.** The model is printed rather than recorded. A dry run where no device is visible stops as a start would, saying why, exit 1. So what a dry run prints was found where it would run |
| 8 | **Start clean.** Every exported variable that the declared start does not pass, or removes, is unset. Every exported shell function that the target's scheduler kind does not declare is no longer exported. The shell keeps it, and a preamble's `module` may call it. `PATH` is the system's own ([`envs.md`](envs.md) § 5). These are the lines `envs/start.py` writes from `process.toml` and from the target's scheduler kind's `passes` and `functions`. Then **enter the environment**, with unset variables allowed (`set +u`; `-e` stays on), since a site's or a package's activation scripts read variables that may be unset. First comes the target's `activation.preamble`, from the record's `settings`, verbatim. Before it runs, every absolute path that a bare `source X` or `. X` line of it names is checked to be readable. A missing one stops the run, naming it, so a preamble written for another machine fails here, not halfway. A relative path, or one built from a variable, is left as written. Next comes the target's activation of the environment by its name with the manager, `femkit-<name>` ([`config.md`](config.md) § 3.1; [`envs.md`](envs.md) § 3.1), each form as [`envs.md`](envs.md) § 5.4 says: for a shell function, such as `conda activate`, the manager kind's own hook (`activate.hook`) is evaluated first, from the manager the record names, which a missing manager stops, naming it; for the activate script, `source activate`, its script is found on `PATH` once the preamble ran, or the run stops, saying that nothing put it there after the clean start. A failed activation stops the run, naming the environment. Then `set -u` again |
| 9 | **Verify the environment entered.** The variable that the manager kind's activation sets (`activate.active`, [`envs.md`](envs.md) § 3.8), `CONDA_PREFIX`, names an environment of the name entered: its last step is that name. The environment's own `python`, `$CONDA_PREFIX/bin/python`, is there, and is `{python}` from here on (§ 2). The command's program resolves inside the prefix. With `ranks > 1`, so does the launcher, the first word of its environment's launch line ([`envs.md`](envs.md) § 3.3). Otherwise the script stops with the reason. It then records the build it entered, from the prefix's manifest, in `started.json`: its install fingerprint, its lock hash and its engine version. It never stops on them, as the earlier tool's run enters its environment by name and checks only its `python` and its program (not built yet, plan § 4, T). With `--dry-run`, it then prints what it would run, and exits 0. It prints the command as it would start it, through its environment's launch line where it would. It prints each count and its source, the environment it entered and its `python`, and the check. For an input femkit rendered, it prints each entry with the origin femkit wrote directly above it, and the parameters block, read by their markers ([`models.md`](models.md) § 9.1). Where the request states `before`, it prints the program run before the command, with each input of the folder its words name printed whole. A solve's names check is such a program. Its `names.json`, the names it holds to the mesh's, is printed whole. What a dry run prints was found where it would run, after the preamble and the activation. A dry run stops where a start would stop, from block 7 on, saying why and writing nothing |
| 10 | Export each of the environment's `thread_variables`, set to `threads`, and its `fixed_variables`, set to their values ([`envs.md`](envs.md) § 3.4). An engine's own settings are its environment's, which its activation and its definition give. Export the wall the job states, in seconds, as `FEMKIT_WALL_S`, counted from `FEMKIT_JOB_STARTED`. It is a sent job's wall, or a run here's own `wall` when its request states one. The earlier tool tells a run its wall in the same way. A member or a part is told its job's wall. Whether an engine can stop on it is not measured |
| 11 | **Start the monitor** (§ 4.3) on `{python}`, at `nice 19`, in the background. It watches the run script's own PID, and is given the cores the run uses, `ranks × threads`. Its start, and any error loading it, are written to `run.log` |
| 12 | When the request states `before`, run it on `{python}`, its output to the run's log. Where it does not exit 0, keep its status and reason for block 14, and go to block 13 without the command (§ 2). Then run the command as a child, through its environment's launch line when `ranks > 1` ([`envs.md`](envs.md) § 3.3). Its output goes to the run's log, and its exit status is kept. Under a scheduler no binding or mapping options are added: the scheduler has placed the job. For a prepared case, the steps its request lists run before and after the command, each with its own log ([`models.md`](models.md) § 8.3; not built yet, plan § 4, M8) |
| 13 | When the request states a `check`, run it, however the command exited. It runs on `{python}`, with the command's exit status in `FEMKIT_COMMAND_STATUS`, and its output goes to `check.log`. The check writes `checked.json`. When it passed, and never for a command that did not exit 0, it also writes `outputs.json` and makes the outputs read-only (§ 2). It writes in the shapes the stage programs' documents declare (`femkit/engines/stages/documents.py`). After a failure, it reads what it can of why into `checked.json`'s reason: a solve's log, by its engine's reader ([ADR 0027](../decisions/0027-the-translation.md) decision 11). A solve's check also writes the effective parameters into `check.log`: each parameter's default, what the input asked, and what the engine used. It reads them from what the engine wrote of its own reading of its input before its solve started, where it has one. Otherwise it reads them from what its log reports after ([`models.md`](models.md) § 9.1). The script records nothing of the check. It keeps the check's exit status, 0 when it held, for block 14 |
| 14 | Write `ended.json`, the command's exit status, as the script's last act. Exit with that status, or with 1 when it was 0 and the check did not pass. So whoever started the script reads from its exit whether the run finished |

The exit status alone never says a run did what was asked. Measured
2026-11-25: ElmerSolver 26.2 exits 0 when a solver module it names fails to
load, its log ending with the loader's errors. A run's `check`, and for a
solve its engine's parser's status ([`models.md`](models.md) § 9.1), is what
makes `finished` mean finished.

### 4.1 A batch's walk

The launch that sends the batch writes its walk into its launch folder, as
`run.sh`. The walk holds:

- blocks 1, 3, 5 and 6 as above, its log the launch folder's `log`;
- `FEMKIT_JOB_STARTED`, set once for every member;
- then each member's own run script, one after another, each started in the
  member's run that the launch opened. Each member's output goes to that
  run's log.

A member that fails leaves the rest to run. A stop signal stops the member
that runs, with its whole process group, and no later member starts. The
walk exits 0 once every member has ended, however each ended; each member's
run says how. It exits 128 + the signal's number when stopped. It enters no
environment and starts no monitor: each member enters its own environment
and starts its own monitor.

### 4.2 A sequence's walk

The launch that sends the sequence writes its walk into its launch folder,
as `run.sh`. The walk holds:

- blocks 1, 3, 5 and 6 as above, and `FEMKIT_JOB_STARTED`, set once;
- then it enters femkit's control environment, as block 8 enters any: a
  clean start, the target's preamble, then the target's activation of the
  control environment by its name, `femkit`. It verifies that environment as
  block 9 does, its `python` the control environment's own. The earlier
  tool's walk enters its own environment before its first batch in the same
  way;
- then, for each part in order, femkit's own `job launch` of that part. The
  `femkit` command of the prefix it entered runs it
  ([`envs.md`](envs.md) § 8), from the checkout that command names. The
  job's node must see that checkout, as it sees a cluster's shared home. The
  launch is given
  `--foreground --yes --in-sequence <the launch folder> --in-job <the job>`.
  `<the job>` is the job's ID as the walk's shell knows it: the
  scheduler's, or, run here, `<host>-<pid>`, `$HOSTNAME-$$`. The earlier
  tool's walk names it the same way. So each part's runs join the
  job's entry.

The sequence's launch record is written before the job goes, since its parts
read it (§ 5).

- **A part's launch inside it** runs here, on the job's node, whatever the
  target's scheduler: `--in-job` says it is inside its job already. It is
  planned, shown, sent and recorded as any launch, and it asks nothing.
  - The walk alone types `--in-sequence` and `--in-job`. They are left out
    of `job launch`'s help and the page's form, declared `hidden`
    ([`api.md`](api.md) § 4.1). They are refused with any launch but a
    waited-on one.
  - The part runs its runs in the foreground, in its own process group,
    which is the walk's. So a stop signal to the walk's process group
    reaches the part that runs.
  - It exits 0 once its runs have ended and all finished. It exits 1 when
    one did not, or when femkit itself failed, with its traceback in the
    walk's log. It exits 2 when refused. A member left out (§ 1.2) is no
    refusal.
- **The walk stops on a refused part or a stop signal**, never on a part
  whose runs failed. The earlier tool's walk stops on any step that does not
  exit 0. Here, a member whose input did not finish is left out and named,
  and the walk goes on (§ 1.2). This holds for a part of a member too. So a
  failed solve leaves out the read and observe stages after it, each named,
  and one failed observe stage never holds back another
  ([ADR 0032](../decisions/0032-one-job-per-case.md), departures). The
  walk's log holds every part's launch as it printed it.
- **Each run a part sends records the job it rides**, from `--in-job`:
  - run here, the walk's process. The ID's host must be this machine's, and
    its process must be there; otherwise the part is refused, naming the
    flag;
  - with a scheduler, that job's ID, the line that sent it, and where its
    scheduler writes the job's error file.

  So every reader reads a part's run as a run of that job. A job cancelled
  or killed reads its runs `failed`, as any job's do. The part adds the runs
  it started to its entry of the sequence's launch record. It does so under
  the sequence folder's own hold, taken for that write alone.

### 4.3 The monitor

The monitor is the earlier tool's, copied. It is one standard-library
program, `femkit/engines/stages/monitor.py`. It is copied into the
calculation folder with the other programs, and started beside every run
(block 11). It observes, and never decides.

It wakes every 10 seconds. It reads what the run's log gained. It samples
what the run uses against what the job **holds**, never against the node:
its CPU time against the cores the job holds, and its memory against the
limit, where the scheduler's grant has one. Inside a scheduler's job, it
samples the job's own control group. For a run here, it samples the run
script's process tree, against the cores the run uses. It writes
`monitor.log`, one line per record. It writes `util.csv`, a row each time a
reading moved by a tenth of its last value, or 300 seconds passed:

| tag | when | says |
|---|---|---|
| `[MACHINE]` | first | the node, its cores, memory and GPUs |
| `[MONITOR] start` | at start | the interval, the watched PID, the first reading |
| `[STATUS]` | when the run's log grew, and once at the end | what it read; with `FEMKIT_WALL_S`, the time left before the wall |
| `[WALL]` | once, when the wall cannot be counted | why |
| `[MONITOR] job ended` | the first closing line | why it stopped: `stopped by SIGTERM`, or `watched pid N gone`. This is the closing record the state rules read (§ 5.2) |
| `[STATUS]` | after it | the run's records as they stand: `ended.json`'s status and reason, `checked.json`'s verdict, or neither. It never says a state of its own: the run's state is the run door's (§ 5.2). The earlier tool's monitor asks its run door. femkit's monitor runs on the environment's own `python`, with the standard library and femkit's stage programs' modules alone, which hold no run door |
| `[UTIL-SUMMARY]`, `[UTIL-BASIS]` | at the end | the CPU use's mean and range; what every percentage is a fraction of |

It stops on `SIGTERM`, `SIGINT` or `SIGHUP`, as the run script's exit trap
or a person sends them, or when the watched PID is gone. A stop that comes
after it opens its log, and before the log holds `[MACHINE]` and `[MONITOR]
start`, is held back until it does. The exit trap sends its stop only once
the log is there (block 6). So even a run that ends at once leaves the
machine line and the start before the closing record. A stop that a person
or a scheduler sends before the log is opened ends the monitor with its
closing lines alone. Measured 2026-12-03, on a loaded machine: a run
that ended at once left a log that held the monitor's closing lines alone,
without the machine line and the start. Two things join with each engine's parser, which is not built
yet (plan § 4, T): reading a run's progress in the engine's own words, and
warning when the wall is near, by the steps the run has taken. Telling
channels outside the run, as the earlier tool's notifications do, is not
scheduled.

## 5. Runs

`job launch DIR` opens the next run (§ 1). Or it fills again a run that a
refused or interrupted launch opened and never started (`pending`, § 5.2),
emptied whole first. Then, for that run, it:

1. copies into it, from the calculation folder, `job.toml`, the inputs,
   `run.sh`, each file of femkit's that `prepared.json` records,
   `prepared.json` itself, and, with a scheduler, `submit.sh` (§ 3);
2. finds each file the request shares. It looks in the newest run of the
   file's folder, which must be finished. With `--from`, it looks in the run
   `--from` names. For a share read `through` another, it looks in the run
   that the other share's run names in its `shared.json` (§ 2);
3. checks each shared file's SHA-256 against that run's `outputs.json`;
4. writes each shared file's path, from the run's folder, into the run's
   copy of `run.sh`;
5. makes the link of a share `placed`;
6. records which run each share was read in, in the run's `shared.json`
   (§ 2).

For a batch, it opens a run for each member whose inputs finished. It names
each member it leaves out, and the input that member waits on (§ 1.2). It
writes the walk. For a sequence, it writes the walk alone: each part's runs
are opened by the part's own launch, when its turn comes. A batch's or a
sequence's launch record (§ 5.1) is written before the job goes, since the
job reads it; the earlier tool writes it the same way. A sequence's launch
then ends its hold on every folder, since each part's launch takes its own.

Then it starts the job, with `FEMKIT_LAUNCHED_BY` set, from the clean start
([`envs.md`](envs.md) § 5.1), which passes femkit's own `FEMKIT_HOME` and
`FEMKIT_ENV_MANAGER` and nothing else of femkit's. It starts the job in one of three ways:

- **Here, in the background**, the default. The job runs in a new process
  session, so closing the terminal does not end it. The launch returns once
  the process exists. It says *started in the background*, and names the
  folder, the log, and the line that stops the job, `job cancel <id>`.
- **Here, waited on**, with `--foreground`. The job runs in the launch's own
  process group, so Ctrl-C reaches it. When the process ends, the launch
  reads each run's state, says it, and removes its address. It exits 0 when
  every run finished. It exits 1 when any did not, or when a run's state
  could not be read. This is the earlier tool's rule, so a script that
  trusts the exit status is told what happened. Stopped at its terminal,
  the launch waits up to twice the run script's 10 seconds for the run to
  close. It then reads each run once, and says how it ended. A run not
  ended by then keeps the address, for `job list`.
- **With a scheduler**, by one submission made from inside the run folder,
  so the header's relative output names land in it (not built yet, plan
  § 4, M4). `--foreground` is refused there, except inside a job (§ 4.2).

Then it writes `launched.json` into each run it started, and, for a batch or
a sequence, into its launch folder. `launched.json` names the job, known
once its start succeeded. It also writes the job's address (§ 5.4). The
launch ends with its next steps: `job status` of the folder; for a job in
the background, the line that stops it; and, for a launch folder, its
maker's next steps (§ 1.1). A launch waited on reads those once its runs
have ended.

| refusal | kind · code | subject |
|---|---|---|
| a state that does not allow `launch`, in its own words (§ 5.5). The folder is not prepared; or a file `prepared.json` records changed since (`stale`); or it is held by a job still going, other than the sequence launching it; or its newest run is `unreadable`; or its newest run is `queued` or `running`; or it is in any other such state. A launch folder launched before is launched again, which continues it (§ 1.2) | `Refused` · `not-prepared`; `prepared-stale`, about the file; `held`; `unreadable`, about its launch record; `not-allowed`, about the run; `not-allowed` | the folder, or the file, record or run said; next: what its state allows (§ 5.5) |
| a member or part prepared for another target, or apart from it | `Refused` · `prepared-apart` | the member |
| the target has a scheduler, outside a job (plan § 4, M4) | `Refused` · `not-built` | the target |
| this machine's identity is not the target's | `Refused` · `not-this-machine` | the target |
| no request, or a scheduler kind that does not exist | `UsageError` · `no-request`, `no-such-kind` | the folder or the kind |
| an input the request lists is not in the folder | `UsageError` · `no-such-input` | the input |
| a calculation folder launched alone that shares from a folder whose newest run has not finished; or a launch folder none of whose members' inputs finished. A member whose input did not finish is left out, never a refusal (§ 1.2) | `Refused` · `shares-unfinished` | the folder; next: what that folder's state allows |
| `--from` on a launch folder. It speaks for one folder, as the earlier tool's does for one stage | `UsageError` · `from-in-job` | `--from`; next: the member launched alone again, once it ran |
| `--from` naming no run of a folder the request shares from | `UsageError` · `from-not-shared` | `--from`; next: `job status` of that folder |
| `--from` naming a run not `finished`. This is not refused: it is a warning of the launch, `from-unfinished`, naming its state, and the run is read as named | — | `--from` |
| a file it shares has no SHA-256 in that run's `outputs.json`, or another one | `Refused` · `shares-changed` | the file |
| a share read `through` another, whose run's `shared.json` names no run of the folder it leads to. That run was written before shares were recorded, or read another folder | `Refused` · `through-unrecorded` | the share; next: the run it is read through, launched again |
| `--in-sequence` or `--in-job` without `--foreground`, or one without the other; `--foreground` with a scheduler, outside a job | `UsageError` · `in-sequence-alone`, `foreground-scheduler` | the flag |
| `--in-job` naming no process of this host that is still there | `UsageError` | `--in-job` |
| a lock held | `Busy` | the folder's lock |

Inside a sequence, three kinds of member are left out, rather than refusing
the part: a member that a job still going has; one whose newest run
finished; and one whose shared input did not finish. At a batch's own
launch, a member whose shared input did not finish is left out (§ 1.2).

- **Locks.** `job prepare` and `job launch` take the calculation folder's
  own lock,
  `job-<the first 16 hexadecimal digits of the SHA-256 of its resolved path>`
  ([`core.md`](core.md) § 5). For a batch or a sequence, they take its
  lock, and every member's or part's lock too. They take it
  whether or not the folder lies in a project, since only the jobs domain
  writes inside a calculation folder.
  - A launch holds the locks while it opens and starts runs and writes
    their records. It ends its hold before it waits on a run
    ([`api.md`](api.md) § 3). A sequence's launch ends its hold before its
    job goes (above). A part inside the sequence takes the sequence
    folder's hold for the one write it makes there (§ 4.2).
  - `job cancel` takes no lock, as the earlier tool's stop takes none:
    `cancel.json` has one writer and is written whole.
  - The run door takes the calculation folder's lock for the one write it
    makes (§ 5.1).
- A submission the scheduler refuses leaves the run it opened `pending`, and
  shows the scheduler's answer.
- A submission that succeeds without a job ID femkit can read writes
  `launched.json` with no ID and the scheduler's answer, and writes no
  address. That run reads by its files alone. `job status` shows the answer,
  so the person can find the job.

### 5.1 Facts

Each record is one JSON file, written whole by one writer, as the catalogue
declares it (§ 1). The writers are these: in a run, the run script writes
`started.json` and `ended.json`; the check, `checked.json` and
`outputs.json`; the monitor, `monitor.log`; `job launch`, `shared.json` as
it fills the run, and `launched.json`; `job cancel`, `cancel.json`; and the
first reader that finds the job over, `gone.json`. A run's messages,
`messages.jsonl`, are no record of this kind: as `run.log` is, they are
appended while the run goes, one line at a time, by the reporting module
alone, and the catalogue declares them as it does the log
([`models.md`](models.md) § 9.1; not built yet, plan § 4, checklist item
14g). The earlier tool writes
that answer into its launch record. femkit writes it beside the record, so
no record is ever written twice. In a launch folder, `job launch` writes the
launch record, `launch.json`, before the job goes, and `launched.json` once
the job went. Each part of a sequence adds its runs to the launch record.

| fact | from |
|---|---|
| started | `started.json`. It holds `time`, `host`, and each job role of § 7's `job_variables` that the kind declares and the job's variables hold. With `gpus > 0`, it holds `gpu_model`, where the driver names one. It holds the build of the environment the run entered, `environment`: its install fingerprint, lock hash and engine version (§ 4, block 9; not built yet, plan § 4, T) |
| launched | `launched.json`, in a run and in a launch folder, written once the start succeeded. It holds `time`. It holds `identity`, the host it was launched from: its name, which the run door compares, never a record's identity. It holds the job. For a run here, that is its host, process ID, start time and the kernel's boot ID. For a member or a part, these are the walk's, and a part's come from its `--in-job` (§ 4.2). With a scheduler (M4), the job is the job ID, the line that sent it, where the job's error file is, and the queue, wall and memory it was sent with |
| launch record | `launch.json`, in a batch's or a sequence's launch folder, written before the job goes. It holds when, the host it was launched from, and its members or parts in order. For each part launched, it holds its runs, which that part's launch adds |
| ended | `ended.json`. It holds `status`: the command's exit status; or the script's own, when it stopped before its end; or `before`'s, when that stopped the command (§ 2). It holds `time`, and `reason`, null when there is none |
| checked | `checked.json`, written by the check. It holds `passed`; `reason`, null when passed; and `warnings`, each a code and its sentence, a passed run's alone. Its schema is the stage programs' documents' (`documents.py`, `checked`) |
| outputs | `outputs.json`, written by the check once it passed. It holds `files`: each output the request lists, with its SHA-256 (`documents.py`, `outputs`). There is none without a check. So a request with outputs and no check is shared from by none |
| shared | `shared.json`, written by `job launch` as it fills the run, before the job goes, where its request shares a file. For each share it holds the share's folder; the run it was read in, and whether `--from` named it or which run's record it was read through; its file and its SHA-256 there; and its link's name, where it is placed (`documents.py`, `shared`). A program in the run reads it: the observe program reads its solve run's folder from it. `case list`, `study flow` and `case show` show it in words ([`workflow.md`](workflow.md) § 7). It is the earlier tool's `.continued-from` |
| the monitor's closing record | `[MONITOR] job ended`, in `monitor.log` (§ 4.3): the run's process went, and the monitor saw it |
| the job's word | **Asked once, written once** (the person's earlier rule). Every reader of a run that reads it live reads it through the one run door, `jobs/runs.py`. Those readers are `job status`, `job list`, a launch, and every reader above the jobs domain that reads a run's state ([`workflow.md`](workflow.md) § 6). The run door asks, on the machine the job was launched from, whether the job is still going. It asks a run here by its process (host, process ID, start time, boot ID). It asks a queue job by the scheduler's query, at most once per ten seconds per job. A job found over with no `ended.json` is written into each of its runs, as `gone.json`: when, where it asked, and what it found. That very look writes it, under its calculation folder's lock, taken for that write alone. So the run reads `failed` from then on, wherever the folder is copied. A lock held, or a disk that refuses the write, is said on the run's line, never a crash. A run launched from another machine is not asked, and reads as its files say. With a scheduler, its own final line in the job's error file (`*** JOB … CANCELLED … DUE TO TIME LIMIT ***`), read by the kind's reader, is the job's word too |
| cancel requested | `cancel.json`, holding `time`. `job cancel` writes it once its signal was sent, or the scheduler accepted the cancel. It gives the words a stopped run's state carries |

### 5.2 Observation — the first rule that matches

The earlier tool's order of evidence is declared as data, in
`femkit/data/states/run.toml` ([`core.md`](core.md) § 7):

| # | when | state |
|---|---|---|
| 1 | `launched.json` is there and does not read | `unreadable`, naming the file |
| 2 | `ended.json` with status 0, and either no check in the run, or `checked.json` passed with `outputs.json` recording exactly the outputs the run's own `job.toml` lists. A folder it lists is recorded by the files under it, one at least (§ 2) | `finished`, with each warning its check recorded beside it (§ 2) |
| 3 | `ended.json` with another status, or not reading; `checked.json` failed, or not reading; `outputs.json` missing, not reading, or recording other outputs than the request lists; or `ended.json` with status 0, a check stated, and no `checked.json`: the check stopped before its verdict | `failed`, in words |
| 4 | the job's word says it is over: `gone.json`, read or not, or the scheduler's line | `failed`: *stopped before its end*, with that word. It says *never started* when the run holds no `started.json`, and *cancelled* where `cancel.json` is there |
| 5 | the monitor's closing record | `failed`: *stopped before its end: no exit recorded*. It says *cancelled* where `cancel.json` is there |
| 6 | started, sent with a wall, and its newest own write older than that wall. Its own writes are its log, the monitor's log and its outputs, never a record femkit writes of it | `failed`: *nothing was written for longer than its time limit* |
| 7 | `started.json`, read or not | `running`, with how long since the run last wrote. Read from another machine, it adds *ask on* that machine |
| 8 | launched, not started | `queued` |
| 9 | otherwise: opened, never launched | `pending` |

What a person reads beside a run's state is its words. For `pending` and
`queued`, they are the state's own sentence in `run.toml`. *stopped before
its end* is the catalogue's `[stops].before-end` (§ 4). The rest is still
said by the run door's code: which rule of `failed` held, and its evidence.
Two things are not built yet: a rule's own words in the table, and observing
that returns the rule that held ([`core.md`](core.md) § 7; plan § 4, J).

A run's start comes before its launch record. A launch cut short after the
run started leaves no `launched.json`. That run reads `running`, never
`pending`, so no launch empties it. Silence is not death: a run whose log
has not grown is `running` until a rule above says otherwise. A member its
walk never reached reads `queued` while the job goes. It reads *failed —
never started* once the job's word says the job is over.

### 5.3 A run's actions

A run's actions are declared in the same file, `run.toml`, the one home of a
run's states and what each allows. A calculation folder past its own states
is its newest run's (§ 5.5). Each action names the run's calculation folder.

| state | allows |
|---|---|
| `pending` | `launch`, filling it again; `prepare` |
| `queued`, `running` | `status` |
| `finished` | `launch`, a new run as asked; `prepare`; `status` |
| `failed` | `launch`, a new run as asked; `prepare`; `status` |
| `unreadable` | `status`, naming the file |

What a sequence's walk does with a folder in each state is the jobs domain's
own `[tasks]`, by state, never an action (core.md § 7; plan § 4, J). It may
take a finished folder's outputs, or run a folder another job has left to it
(§ 1.2).

The person's `job launch` runs a folder again as asked, however its last run
ended, as the earlier tool's launch does. Cancelling is a job's, not a run's
(§ 5.4).

### 5.4 The jobs launched from this machine — `job list`, `job cancel`

Every launch leaves an **address**, the way a server leaves its pidfile
([`web.md`](web.md) § 4). The address is one file per job, in femkit's
state directory, `<state>/jobs/` ([`config.md`](config.md) § 2). It is
written the moment the job goes: for a run here, once its process exists;
for a queue job, once the scheduler gives its ID. It holds an address, never
a state:

- its `id`: `<host>-<pid>` for a job here, or the scheduler's ID with its
  cluster for a queue job;
- how it went: here, in the background or waited on; or to a queue;
- the host;
- the process ID and its start time, or the job ID and cluster;
- the calculation or launch folder;
- each run it started, by its path;
- for a sequence, each part, in order;
- when it went.

A part's launch inside a sequence writes no address of its own, and adds
nothing to the sequence's. Its runs are in the sequence's launch record
(§ 5.1), where `job list` reads them.

- **Under a folder.** The jobs domain answers two questions about a folder
  that holds calculation folders, such as a project or a demo. One function
  answers each.
  - Whether a job launched from this machine still runs in it:
    `jobs.addresses.inside(folder)`, the one containment test. It gives a
    project folder's `held` ([`projects.md`](projects.md) § 7).
  - When that folder moves: `jobs.addresses.moved(folder, to)`. It rewrites
    the folder and runs of each ended job's address that lie under it to
    their new place. For a folder moved to the trash, it forgets the
    address instead. Each move's plan names this step.

  A job launched on another host cannot be asked from here whether it still
  runs. That happens with a home on a file system every login node shares
  ([`config.md`](config.md) § 2). Such a job holds the folder, *on HOST: ask
  there*. Its address is never relocated or forgotten here, as `job list`
  never removes it.
- **`job list`** shows every address: its ID, how and when it went, its
  folder, and each run with its state. It reads each run's state through the
  run door (§ 5.1), which writes the job's word for a job found over. Each
  run comes with its `job status` line.
  - For a sequence, it shows each part not reached yet as *not launched
    yet*.
  - While a job left in the background goes, it shows the job's
    `job cancel` line. A job waited on is stopped at its terminal, and the list
    says so.
  - A job that has ended is shown once, with how each run ended. For a
    launch folder's job, it shows its maker's next steps too, asked of its
    maker as `job status` asks them (§ 1.1). So the list ends with what
    follows each ended job. Then the job's address is removed. This is the
    one other write a read makes ([`api.md`](api.md) § 2).
  - A job launched on another host is said so, *on HOST: run job list
    there*. It is never removed or signalled here.
  - An address that does not read is said, with its path, and kept.
- **`job cancel ID`** is the line a launch prints beside a job it left in
  the background. It shows what it will stop, and asks. `--yes` answers in
  advance.
  - A job here is first checked to be the process launched (host, process
    ID, start time). `SIGTERM` then goes once to its process group, through
    the core's one signal for a run launched earlier
    ([`core.md`](core.md) § 8). The run script's handler logs it, and
    `mpirun` stops its ranks. A walk's process group holds its members' and
    its part's runs.
  - For a queue job, it uses its kind's cancel (plan § 4, M4).
  - It writes `cancel.json` into each run the job holds that has not ended.
    The run reads `failed`, *cancelled*, once the job's word or the
    monitor's closing record says it is over.
  - A job waited on is stopped at its terminal, with Ctrl-C, and
    `job cancel` says so.

| refusal | kind · code | subject |
|---|---|---|
| no address with that ID | `UsageError` · `no-such-job` | the ID; next: `job list` |
| a job launched on another host | `Refused` · `other-host` | the host |
| a job waited on | `Refused` · `waited-on` | the ID: stop it at its terminal |
| the process is not the one launched | `Refused` · `not-the-job` | the ID; next: `job list` |
| its address does not read | `Refused` · `unreadable` | the file |

### 5.5 A calculation folder's state — `femkit/data/states/calculation.toml`

A calculation folder's state is declared as data ([`core.md`](core.md) § 7).
It is read over the folder's facts:

- `prepared.json`, and the SHA-256s it records;
- the addresses of the jobs still going (§ 5.4);
- its newest run's state (§ 5.2);
- for a launch folder, its members' **readiness**: which members have every
  input they share from outside their own job finished, in the newest run
  of the folder that makes it.

The first rule that matches gives the state. `job prepare`, `job launch`,
`job status` and every reader above the jobs domain read it:

| # | when | state | allows — each its next step |
|---|---|---|---|
| 1 | a job still going holds it, and has not started its run. The folder holds a run the job opened, or is a sequence part the job has not reached, or a member of one | `held` — *runs in job <id>* | `job list`, `job cancel <id>` |
| 2 | no `prepared.json`, or one that does not read | `unprepared` | `job prepare` |
| 3 | a file `prepared.json` records differs from it | `stale` | `job prepare` |
| 4 | a launch folder whose `launch.json` is there, every member and part it names with its newest run `finished` | `done` | `job status`; and its maker's next steps, asked of its maker (§ 1.1). The launch folder stores none |
| 5 | a launch folder whose `launch.json` is there | `launched` | `job status`; and `job launch` again, which continues it (§ 1.2). Where a member it left out waits on an input not finished, that input's folder's next steps stand in place of `job launch`. They are another subject's, never shown beside its own ([`core.md`](core.md) § 7). Such a member is a calculation folder of it, at any level, whose newest run has not finished, and which shares, from outside its job, a file whose folder's newest run has not finished. Launched again, the launch folder would leave it out again |
| 6 | a launch folder not launched yet, a member or part of which has been prepared apart since. This holds at any level, a batch's member inside a sequence included. Its members changed, as in the earlier tool's `ready.regrouped` | `regrouped` | the action its `maker.json` names (§ 1.2), which forms the job again: `calculation.toml`'s `again`, as `launched`'s is. `job launch` refuses it, `prepared-apart` |
| 7 | a launch folder not launched yet, none of whose members has its inputs finished. For a sequence, none of its first part's members has | `unready`. It is named apart from a stage's `waiting`, since a stage past its own states reads this table, and two states of one name cannot share that chain ([`core.md`](core.md) § 7) | `job prepare`, as a job not launched yet is prepared again when the study restates it ([`workflow.md`](workflow.md) § 5). `job launch` is refused, `shares-unfinished`, its next steps those of the folder the first such input is made in (§ 5). A state's next steps are its own row's or another subject's, never both ([`core.md`](core.md) § 7) |
| 8 | a member or part prepared with a launch folder that is there, whole, and not launched yet, whatever runs it made before. Whole means every member and part it names is still prepared with it. A member or part whose launch folder is not there or not whole is in no job, and is placed again: a prep cut short, or a member taken out | `in_launch` — *goes in job <launch folder>* | `job launch` of the launch folder that holds it, or, for a batch inside a sequence, of the sequence. It is never `job launch` of the member alone: a group goes whole the first time, as in the earlier tool, and a member is launched alone only again, once it ran (row 10). And `job prepare`, which takes it out of that job; that job's launch then refuses it, `prepared-apart` |
| 9 | no run | `prepared` | `job launch`, `job prepare` |
| 10 | otherwise | `ran`: shown as its newest run's state | the run's (§ 5.3) |

A folder held comes first: while a job holds it, nothing but that job
touches it, whatever else is true of it.

What a state does not allow, a launch or a prepare, is refused in
`calculation.toml`'s own words (`[refuses]`, [`core.md`](core.md) § 7):

- not prepared: `not-prepared`;
- changed since: `prepared-stale`, about the file that changed;
- held: `held`, naming the job;
- a newest run whose launch record does not read: `unreadable`;
- a newest run that goes: `not-allowed`, about that run.

Each refusal carries the state's next steps. Only `unready`'s and
`regrouped`'s launch refusals are written by `job launch`, since their next
steps are another folder's (row 5, plan § 4, J). Past its own states, the
folder's state is its newest run's. `run.toml` is the one home of a run's
states and actions, read here, never declared twice. `job status DIR` shows
the folder's state in its words, and each run's beside it. For a launch
folder, it shows each member's or part's. It shows the files each run left,
and what its state allows.

A stage past its own states is drawn in its folder's state
([`workflow.md`](workflow.md) § 6). So each of these states, and each of a
run's, has its block word ([`web.md`](web.md) § 7.6), declared in
`calculation.toml`'s and `run.toml`'s `[shows]`:

| states | block word |
|---|---|
| `held`, `queued`, and a launch folder's `unready` | *waiting* |
| `unprepared`, `stale`, `regrouped`, `in_launch`, `prepared`, `pending` | *needs update* |
| `launched`, `running` | *running* |
| `done`, `finished` | *up to date* |
| `failed` | *failed* |
| `unreadable` | *needs attention* |

### 5.6 A run of sets — the earlier tool's run of points

This is not built yet (plan § 4, checklist item 14b).

A solve that runs its case's loop the `femkit` way
([`models.md`](models.md) § 9.1) has a request that names **sets**:

- `sets` lists each set's name, in order. A set is named by its values, as
  a case's label names a case, for example `wavelength-650nm`.
- Each set's input is in the calculation folder's `sets/<name>/`.

Such a run is still **one run**: one launch, one job, one run folder and
one state. Its work is one engine run for each set. Each **set** is a
folder of its own below the run's folder, `<run>/<name>/`. It holds its
input, its run script and its records, as any run does (§§ 4, 5.1). This
is how the earlier tool's run of points holds its points.

The launch writes the run's index, `sets.json`. It lists each set's name in
order and, for a set taken over, the run it was computed in. It is declared
in the catalogue (§ 1.1). The run's walk runs each set's script in turn, as
a batch's walk runs its members (§ 4.1).

The earlier tool's words are used, each in one sense:

| word | what it is |
|---|---|
| **ran** | its command exited 0 (`ended.json`). A set **taken over** ran |
| **done** | it ran and its check passed, so `outputs.json` lists its outputs. For a solve, the check reads the set's entry in the engine's status |
| **failed** | its command did not exit 0, or it stopped before its end |
| **not done** | it ran to its end and its check did not pass |
| **not run** | the run ended and its walk never started it, so it has no `started.json`: *the run ended before it reached this set*. It is never *failed*, because it did not run |
| **short of done** | failed, not done or not run |

- **Sets take nothing from each other.** No set starts from another's
  files. So the walk goes past a set that is short of done to the next one,
  and no set waits on another. The earlier tool's rounds, chains and
  planned points have no use here; every set is one phase.
- **The run's state** is read by the same rule as every run's
  (`femkit/data/states/run.toml`). The walk writes the run's own
  `ended.json` and `checked.json` from its sets.
  - The run exits 0, and its check passes, once every set is done.
  - Otherwise its check names the first set that is short of done, in
    order, by its word and the reason, for example *wavelength-650nm:
    failed -- exit 1*. Where more than one set is short of done, it adds
    *k of N sets short of done*.
- **The count** is shown wherever the run is shown: `job status`,
  `study flow` and `case show`. For example: *7 of 12 sets done, 1 failed,
  2 not run, 1 not done*. Each word is said only where there are sets with
  it.
- **The wall** is the job's, and every set is told it (§ 4, block 10). The
  request states what every set needs together
  ([`workflow.md`](workflow.md) § 5); this is the earlier tool's `each`.
- **Launching again** a run that is not finished, because it stopped at
  its wall or a set is short of done, opens a new run.
  - The new run **takes over** each set that is done in the newest run. It
    copies the set whole, and the set's record names the run that computed
    it, one hop back.
  - The walk then runs the rest.
  - With `--cold`, every set runs anew.

  A finished run that is launched again runs every set, as `job launch`
  runs a folder again when asked (§ 5.3).
- **What takes from a run of sets** takes from a finished run, with every
  set done, as from any run (§ 5).

A solve whose engine loops by itself (`engine`) is one engine run, never a
run of sets. Its status record's entry for each set is said in the same
words, and launching it again runs every set. This is not built yet; it
comes once NGSolve's own loop over sets is measured, and NGSolve's plan
says `femkit` until then (plan § 4, checklist item 14b).

## 6. Rules

- **One job per launch.** A launch submits at most one job, on the person's
  command. A batch and a sequence are each one job, however many parts they
  run. There is no batch submission, no automatic retry and no
  resubmission.
- A request is never adjusted to fit, and a misfit is never refused. It is
  shown at preparation, and the scheduler decides
  ([`framework.md`](framework.md) § 4).
- No test submits, queries or cancels a real scheduler job
  ([`testing.md`](testing.md) § 2).

## 7. Scheduler kinds — `femkit/data/schedulers/`

A kind file declares, for every machine with that scheduler, the parts
below. Each part comes from a closed list that its schema model holds:

| part | declares |
|---|---|
| `commands` | the job commands by role, `submit`, `query`, `cancel` and `cluster`, by their usual names. A kind with commands is detected when its `submit` is found or declared. The others are located, and the probe records where each is (§ 9.2) |
| `probe` | the commands that measure a machine of this kind, by role. For `slurm`, they are `control` and `accounts`. `control` is `scontrol`: the cluster name, each partition's policy, and every node, from which the node groups are counted exactly. `accounts` is `sacctmgr`: QOS limits and the account's associations. Its readers know what to ask of each |
| `header` | the directive prefix, and one directive per value, from a closed list: `name`; `nodes`, fixed (`-N 1`, § 2); `ranks` (`-n`); `threads` (`-c`, cores per rank); `gpus` (`--gres=gpu:{gpus}`, per node); `memory` (`--mem`, per node); `wall`; `partition`; `qos`, left out when the queue has none; `stdout` and `stderr`, relative names with the job ID, so they land in the run folder |
| `submit` | the submit line, and the pattern of the job ID it answers |
| `check` | optional: the word that asks without submitting (`--test-only`), added to the same submit line. `job launch --check` uses it. Its answer is read for a start time, and shown verbatim when none can be read |
| `query` | the line that asks one job's state and the scheduler's reason (`squeue --noheader --jobs={id} --format=%T\|%r`), and the closed list of **ended** state words. Any other listed state is alive |
| `cancel` | its line |
| `interactive` | the command that opens an interactive allocation (`salloc`). `env bootstrap` names it in its plan when it runs outside any job on a machine of this kind. An install names it after a step was killed ([`envs.md`](envs.md) § 7.3). It is never named with a partition |
| `job_variables` | the scheduler's variable for each of femkit's job roles: job ID, ranks, cores per rank, cores on the node, GPUs, nodes |
| `passes` | the variables a job of this kind sees, as name patterns (`SLURM_*`), that a clean start passes ([`envs.md`](envs.md) § 5). A run script's block 8 keeps them. So does a command femkit starts for an environment inside such a job |
| `functions` | the shell functions a job of this kind needs passed, by name: the module system's `module`, which a preamble's `module load` calls. A clean start passes these and no other. A run script's block 8 keeps them exported ([`envs.md`](envs.md) § 5) |

What a kind declares for a job is not used yet: its `header`, `submit`,
`check`, `query` and `cancel`. A submission through a scheduler is not built
(plan § 4, M4). Its probe commands and readers are built.

`local` declares no commands, header, submission or probe. Adding a
scheduler is one kind file and its readers. The readers of its answers live
in `femkit/schedulers/<kind>.py`. They are registered by ID, and checked when
the kind loads, as engine readers are. The `slurm` readers are tested on the
cluster's own output in the field tier ([`testing.md`](testing.md) § 2.1).
None of that output is committed, because it names the site's nodes and
partitions.

## 8. Commands

| command | does |
|---|---|
| `job prepare DIR [--target NAME]` | § 3 |
| `job launch DIR [--from RUN] [--foreground] [--check] [--in-sequence SEQ --in-job ID]` | § 5: in the background, or waited on. `--from` reads a calculation folder's shares from the run it names (§ 2). `--check` asks the scheduler without submitting (not built yet, plan § 4, M4). `--in-sequence` and `--in-job`, typed by a sequence's walk alone, launch a part inside its job (§ 4.2) |
| `job status DIR` | the folder's state and each run's, in their words, and the files each run left (§ 5.5). For a queued job, the scheduler's state and reason |
| `job list` | every job launched from this machine, and its runs' states (§ 5.4) |
| `job cancel ID [--yes]` | stop one job `job list` shows (§ 5.4) |
| `job probe [--write] [--name NAME] [--set KEY=VALUE] [--scheduler KIND]` | measure this machine (§ 9.2) |
| `job machines [NAME]` | every record: this machine's and each in `<config>/machines/`. Or one record, with the source of each fact (§ 9.3) |

`doctor` and `env bootstrap` ([`envs.md`](envs.md) §§ 7.2, 7.3) are
declared here too, in `femkit/jobs/setup.py`. `doctor` reads this machine's
record. `env bootstrap` writes it with `job probe --write` after its
installs.

## 9. Machine records — `<config>/machine.toml` and `<config>/machines/<name>.toml`

A machine record lies in one of two places:

- **This machine's own record**, named `local`, is `<config>/machine.toml`.
  `job probe --write` writes it.
- **A record of another machine**, named `NAME`, is
  `<config>/machines/NAME.toml`. `job probe --write --name NAME` writes such
  a file, to be copied to the machine that prepares jobs for this one
  (§ 9.2, § 9.3). `NAME` is never `local`, this machine's own name. A file
  named so in `machines/` is no record: it does not load, and says why.

### 9.1 What a record holds

The record of one machine, as measured on it:

| part | holds |
|---|---|
| `schema` | the record's schema version, read before anything else |
| `measured` | when the probe ran: the moment its apply makes the record, which its plan never holds ([`api.md`](api.md) § 3). And where it ran: a workstation, a cluster's login node, or inside a scheduler job |
| `identity` | the scheduler's cluster name (`ClusterName`), or the host name of a machine without one. It is how a command knows it is running on that machine |
| `host` | the machine the probe ran on: operating system, architecture, cores, memory, and GPUs (model, compute capability, memory) as the driver reports them |
| `manager` | kind, path, version, root, and its platform (`linux-64`, `linux-aarch64`): what an environment built here is for. And `run_enters`: whether `<manager> run -n femkit` actually runs inside the prefix the manager lists for the control environment here. It is measured by running it once. It is `unknown`, with why, when that run fails or names no prefix |
| `scheduler` | kind (from `schedulers/`), and the path of each command its kind names |
| `partitions` | each partition's limits: `MaxTime`, `MaxCPUsPerNode`, `DefMemPerCPU` or `DefMemPerNode`, each kept as stated and never converted into the other, and the QOS it allows or denies. And its **node groups**: count, cores, memory, GPUs per node as `{type: count}`, architecture |
| `queues` | each (partition, QOS) pair **this account may submit to**, from the scheduler's association records, with its effective limits. These are the shorter of the partition's `MaxTime` and the QOS's `MaxWall`; the QOS's per-job cpu, memory and GPU caps (`MaxTRESPerJob`); and `MaxSubmitJobsPerUser`. That last is shown and never counted, since femkit submits one job per launch. When the account's QOS list cannot be read, each partition is one queue with no QOS, and the record says so |
| `environments` | `env list` on this machine when the probe ran: each environment with its state, install fingerprint, the version its version command stated (`version`, from its manifest) and GPU qualification. Its platform is the record's `manager.platform`, since this machine's manager built it. An empty table means none is installed. One that could not be listed is `unknown`, with the reason. With M4, it holds each engine environment's proofs too, so a match made on another machine for this one reads them ([`models.md`](models.md) § 6.3; not built) |
| `settings` | a copy of this machine's `config.toml` values that a job run here needs: `activation.preamble`, `activation.command`. Each is under its own key and with its own type, as `config.toml` writes it ([`config.md`](config.md) § 3.1) |

Rules the record follows:

- **The record is shown, never a veto** ([`framework.md`](framework.md)
  § 4). Preparation reads it to say how a request sits on the machine. A GPU
  card's type, like any model name, is shown and never compared: a GPU ask
  is a count.
- **A partition is a queue, not a machine type.** One partition can hold
  nodes with whole GPUs, nodes with GPU slices and nodes with no GPU. Its
  node groups are the measurement. femkit derives no single "node size" from
  them.
- **Compute nodes are measured through the scheduler**, never from the login
  node the probe runs on. `host` describes where the probe ran. On a
  cluster, preparation checks a job against `partitions` and `queues`, never
  `host`.
- **Nothing about a site is in femkit.** No partition, QOS, queue name or
  limit is named in code or shipped data. Every one comes from the
  scheduler's answers, read by the commands and readers its kind declares
  (§ 7).
- **A limit has three answers.** It is a number; or `unlimited`, when the
  scheduler was asked and states none (`UNLIMITED`, `infinite`, an empty
  `MaxWall`); or `unknown`, with the reason it could not be read. Neither of
  the last two is counted against a request or read as zero. Every other
  fact is a value or `unknown` with its reason. Each fact carries its
  **source**: the command that measured it, `declared`, or `config.toml`
  for `settings`.
- **How the scheduler is read.**
  - Memory is kept in whole MiB as the scheduler reports it, and converted
    only for display.
  - Every node is read (`scontrol show node`), so node groups are exact. No
    `48+` range stands for a group, and nothing is cut to a column width.
  - In a GPU entry the affinity tail is dropped, and other generic
    resources are ignored. A count without a type is type `gpu`. A node
    that states none (`(null)`) has measured `{}`, never `unknown`.
  - A GPU entry whose count does not read makes that node's GPUs
    `unknown`. A node's cores or memory that is no number is `unknown`.
    Each names what the scheduler wrote. A count is never guessed.
- **Which queues.** Associations are those of the user running the probe.
  One that names no partition holds on every partition. `no_submit` is not a
  QOS. A pair the partition denies (`AllowQos`, `DenyQos`) is not a queue.
  Each optional column is its own query, so one column a site's scheduler
  does not know cannot cost the others. Columns are read by name, never by
  position.
- **`environments` is a dated snapshot**: what `env list` answered at
  `measured`. It is shown, never taken for an environment's live state,
  which is observed on the machine itself ([`framework.md`](framework.md)
  § 3). One reader, `record.listed`, says whether the record lists an
  environment, and as what, for a prepare's warning. From a workstation it is the only view of a cluster's
  environments.
- **One schema version.** A record states its version. A record of another
  version does not load. `job machines` then names its version, and the
  probe that rewrites it, run on that machine. Unknown keys do not load:
  only the probe writes records, never a person.
- The probe copies `settings` as they are; it does not choose them. They let
  a job be prepared on one machine for another. After a change to the
  machine's `config.toml` or its environments, the record is probed again.

### 9.2 Probing, declaring and writing

`job probe` measures the machine it runs on, and prints:

- the record: every part of § 9.1, a queue's memory cap,
  `MaxSubmitJobsPerUser` and a partition's policy among them;
- any facts it could not measure, and why;
- the exact command that would write what was shown.

It writes nothing without `--write`. It names the log of its run either way.

| option | does |
|---|---|
| `--write` | write `<config>/machine.toml`, this machine's own record, `local` |
| `--write --name NAME` | write `<config>/machines/NAME.toml`, another machine's record: the record that another machine prepares this one by, once it is copied there (§ 9.3). `local` stays this machine's name. The request itself refuses it as a name (`invalid-request`), and the probe asks for another |
| `--set KEY=VALUE` (repeatable) | **declare** where a scheduler command is, when the probe cannot find it: a site's own submit wrapper, `--set scheduler.commands.submit=PATH`. Only command paths are declarable. Nothing in `identity`, `partitions`, `queues`, `environments` or `settings` is, because a queue list typed on another machine is a guess. An unknown key or a mistyped value is refused by name. The declared value's source is `declared` |
| `--scheduler KIND` | name the scheduler kind instead of detecting it. Its commands are still located |
| `--yes` | accept every difference from an existing record without asking |

- **Detection.** A kind with commands is detected when its `submit` command is
  found or declared. A declared one, `--set scheduler.commands.submit=PATH`,
  stands for every kind with commands. So `--scheduler` is needed only where
  two kinds have them. When no kind is detected, the kind is `local`. When two
  are, the probe refuses, and asks for `--scheduler`. Each other command the
  kind names is located. One that is not found makes the facts it measures
  `unknown`, naming the command. A kind with commands whose `submit` is not
  found refuses `--write`, naming `--set scheduler.commands.submit=PATH`.
- **Replacing a record.** Every difference from the existing record is
  shown, partitions and queues field by field, as one block. Then one
  question is asked. No, or no answer, writes nothing; `--yes` accepts.
  `settings` are copied, never asked about, and their change is shown:
  declining them would write a record that is stale at once. A file there
  that does not load is said, with its reason, and replaced only on
  consent.
- **Refusals.** `--write` is refused while this machine's
  `activation.preamble` or `activation.command` is unset
  ([`config.md`](config.md) § 3.1), naming `config init`. Every job prepared
  for the record needs both.
- **Run it where it will be used.** On a cluster, run it on a login node:
  the scheduler's commands describe the compute nodes from there.
- **Reading a record never probes.** Every command but `job probe` reads
  records only.

### 9.3 Carrying a record, and which one is read

To prepare jobs on a workstation for a cluster:

1. On the cluster: `femkit job probe --write --name cluster-a`. This writes
   the cluster's `<config>/machines/cluster-a.toml`.
2. Copy `machines/cluster-a.toml` into the workstation's `<config>/machines/`.
3. On the workstation, `femkit job machines` shows that it arrived and
   loads.

- `job machines` shows this machine's record, `<config>/machine.toml`, and
  every record in `<config>/machines/`. For each, it shows the name, the
  path, when and where it was measured, and a one-line summary (scheduler,
  node groups, queue count). A record that does not load is listed and
  marked with the reason, never skipped: a skipped record looks exactly like
  one never copied. `job machines NAME` prints one record, with the source
  of each fact.
- `local` is always the machine the command runs on. Its record is
  `<config>/machine.toml`.
- **Stale.** A record whose identity is this machine's is marked `stale`
  when its `settings` differ from this machine's `config.toml`: a run script
  built from it would contradict this machine.
  - When only its `environments` differ from what `env list` reports now,
    it is not stale. Preparation and `job machines NAME` say so beside the
    environment, naming `job probe --write`.
  - The comparison asks no scheduler, so it runs on every `job machines`,
    `job machines NAME`, `doctor` and `job prepare`. A change in the
    cluster's partitions or queues is not detected this way. That is why
    every record shows when it was measured.
  - A record of another machine cannot be compared from here, and is never
    marked `stale`.
- **A record of this machine has a state.** It is declared as data in
  `femkit/data/states/record.toml` ([`core.md`](core.md) § 7), over the
  facts `jobs/record.py` gathers. The first rule that holds gives the state:
  - `absent`: its file is not there. For this machine's own record,
    `local`, that is no `<config>/machine.toml`;
  - `unloadable`: its file does not load;
  - `stale`: as above;
  - otherwise `current`.

  Every state allows `job probe --write`, with `--name` for a record named
  other than `local`. This action is declared in each state's row. `doctor`
  and `job machines` name it for a record that is not `current`.

  `job machines` observes every record by these rules. A record that does
  not load is `unloadable`, whichever machine it was of, and its probe is
  run on that machine. A record that loads and names another machine is
  never compared, so its settings never drift, and it is `current`.
  `job machines` lists each record with its state, by the name `record.toml`
  declares. That file is the one home of those words: `job machines` keeps
  no second set of its own.
- A calculation keeps a copy of the record it was prepared for, taken at its
  first prepare, and its runs read that copy (§ 3). A newer record reaches
  calculations not yet prepared.
