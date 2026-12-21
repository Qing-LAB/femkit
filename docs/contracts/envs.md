# Environments — what they are, how they are installed, checked and entered

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** every rule about femkit's environments and their deployment:
the environments and their definition files, the toolchain, the manager
kinds, the two state machines and a step's outcome, the install and its records, the
fingerprints and checks, the commands `env`, `doctor` and `env bootstrap`,
the install script and the control environment, and how every process, a
run script's among them, enters an environment

## The short version

| rule | § |
|---|---|
| **Two state machines, declared as data, and each step's outcome.** An environment's state is observed from its lock, the manager and its records, by ten ordered rules. The control environment's state is observed by `doctor`; its first three rules, by the install script before Python runs. Each step of an operation ends `done`, `failed` or `killed`, as its event log records it | 2 |
| **Each state allows a fixed set of actions.** Anything else is refused before it starts, naming the allowed commands | 2.2 |
| **A failed or interrupted install resumes** from its last finished step, while the install fingerprint is the same | 2.3 |
| **The definition file is the only place that says what an environment is.** It is shipped data under a schema. How to drive a package manager is a kind file. Which tool runs in which family of environments is the run layer's one table, never an environment's file | 3 |
| **Each environment is an ordinary named environment of the package manager**, `femkit` or `femkit-<name>`, kept where the manager keeps its environments. Its prefix is the one the manager names so, and is never formed | 3.1 |
| **Everything comes from conda-forge in one solve**, unless femkit builds it from a pinned source, or a project lists a pip package. Nothing comes from the host. **A pin is written once**: a recipe that holds another tool names that tool's list | 3.2, 3.6 |
| **Each environment declares its own toolchain**, `[toolchain]`: the compilers, the build tools and, if it runs on one, the MPI. It is proven inside the prefix before any source is fetched. Every start on several ranks uses its MPI's launch line | 3.3 |
| **A definition is a family of environments**: its plain environment, named as its file, and, from its `[cuda]` part, a GPU environment under the name that part gives, never by a suffix, installed only on request. A job uses one environment of each family ([`jobs.md`](jobs.md) § 1.3) | 3.5 |
| **The development tools are opt-in**: an `opt_in` field on each of their records, never a second list, taken only with `--with-dev-tools`. The basic tier's runner, in the control environment, is the one plain exception | 3.7 |
| **An install is one fixed sequence of steps**, logged as events. The manifest is written last: until it exists, the environment is not installed | 4 |
| **Every process femkit starts for an environment starts clean**, from `process.toml`. It enters only by the manager's own `run` or activation, by the environment's name | 5 |
| **Conda manages, the recipe decides.** Where an environment lies is the manager's. What goes into it is femkit's recipe alone | 5.3 |
| **A run script enters by the person's activation**, `activation.command`, after their preamble and the manager's own shell hook | 5.4 |
| **Two fingerprints**: one of what was built, and one of what was checked. Neither holds femkit's code. A changed check re-validates and never rebuilds | 6.1 |
| **An environment's checks prove its own tools**: bounded calculations with known answers, each run by a program of `programs.toml`. CPU checks decide whether an environment is usable. GPU checks, run only when asked for, decide whether its GPU path is qualified | 6 |
| **Every program femkit runs inside an environment is an entry of `programs.toml`**: an operation's, by its name; a stage's and every check's, by its path, with the chain of modules it runs with | 3.6, 5.2, 6.2 |
| `doctor` says whether this machine is ready. `env bootstrap` sets it up, in one plan with one consent | 7 |
| **Two shell files are written by hand**: the install script, `scripts/install-env.sh`, and the `femkit` command's template, `femkit/data/launcher.sh`. The script finds the manager, keeps the control environment current, and forwards every verb to Python. What it reads of femkit's declarations, Python writes for it. `env bootstrap` writes the `femkit` command and links it. The command survives a rebuild of femkit's own environment | 8 |

### The picture

```mermaid
flowchart LR
    S["bash scripts/install-env.sh &lt;verb&gt;<br/>(first time, or repair)"] -->|"finds the manager § 8.1<br/>keeps femkit current § 8.2"| C["control environment femkit"]
    A["femkit env &lt;verb&gt;<br/>(every day, any shell)"] --> F
    C -->|"python -I .../femkit/__main__.py env &lt;verb&gt;"| F["femkit: env, doctor, bootstrap § 7"]
    F -->|"observe § 2: the prefix the manager names"| E["femkit-ngsolve, femkit-elmer, femkit-gmsh,<br/>femkit-model_prep, femkit-postprocess, femkit-web"]
    F -->|"install § 4 · validate § 6<br/>started clean, entered by name § 5"| E
    F -->|"events and step logs"| L["&lt;state&gt;/operations/env-&lt;name&gt;/&lt;time&gt;/"]
    F -->|"exact package lists"| K["&lt;locks&gt;/&lt;name&gt;/&lt;fingerprint&gt;.txt"]
    E -.->|"manifest.json, checks.json"| F
```

## 1. What this document owns

How an environment is described, installed, checked, entered and repaired,
on any machine: the definitions, the machines, the install's steps and
records, the checks, the commands, and the install script. The person's
words that decided each rule stand with it, with their dates.

Not here, each with its owner:

- the keys of `config.toml`, the activation's among them, as keys:
  [`config.md`](config.md) § 3.1;
- the control environment's two lists, `channels.txt` and `control.txt`, and
  how every definition loads: [`definitions.md`](definitions.md) §§ 2–3;
- an engine's route, its map and its parser, which its folder holds:
  [`translation.md`](translation.md) § 11;
- where each tool runs, and so which environment each stage enters: the run
  layer's one table, [`jobs.md`](jobs.md) § 1.3;
- the scheduler kinds: [`definitions.md`](definitions.md) § 6;
- the run script and the machine record: [`jobs.md`](jobs.md).

**What femkit adds to the earlier tool.** The earlier tool's design is the
base: one registry, one door for every step, presence states observed from
disk, optionality as a field on each record. femkit adds or changes these
rules:

| rule | § |
|---|---|
| Ten observed states. Beyond the earlier tool's presence states (`orphan`, `ghost`, `broken`), femkit observes `busy`, `incomplete`, `outdated`, `unchecked` and `failing` | 2.1 |
| An install resumes from its last finished step | 2.3 |
| A step ends `done`, `failed` or `killed`. The earlier tool's `recovered`, `degraded` and `skipped` come from a step's fallback commands, its `optional` records and a step left out on purpose. femkit has none of these: a step has one command, every plain record is installed or the install fails, and a step not run is not planned | 2.3 |
| A changed recipe rebuilds the environment. It never installs only what is absent | 2.1 |
| Each install saves its exact package list. A later create is made from it | 4.1, 4.3 |
| Two fingerprints, of what was built and of what was checked | 6.1 |
| The toolchain is proven inside the prefix before any download | 3.3 |
| Each engine ships its checks, with agreement between CPU and GPU results | 6 |
| The Fortran libraries' limit is derived from the compiler's pin | 3.3 |
| MPI is part of the toolchain: each library with an MPI build is taken as that MPI's build, and every start on several ranks uses the environment's own launch line | 3.3 |
| Every call starts from a declared pass list of variables | 5.1 |
| The person's channels, pip and npm settings are set aside | 5.3 |
| The install script reads femkit's declarations from `scripts/install-env-data.sh`, which Python writes: the shell parses no TOML. The earlier tool's script read its Python floor from `pyproject.toml` with `sed`, and its rule is that a second copy of a fact drifts. This data is such a copy, kept for the shell, which must read it before Python exists. It cannot drift unnoticed: one generator writes it, and the basic tier does not start while it is not what the declarations give now | 8 |
| An environment's check proves the environment's own tools, as the earlier tool's do. femkit's stage programs are proven by the test tiers, never by an environment's check | 3.6, 6.3 |
| The manager is confirmed before every verb that changes an environment: `bootstrap`, `install`, `validate` and `clean`. The earlier tool confirms it only for the verbs that create one, since its confirmation guards against creating with the wrong manager. Here `validate` records into, and `clean` removes, the environment the named manager knows by its name, so another manager would act on another environment | 8.1 |
| `env bootstrap` writes the `femkit` command and links it from `~/.local/bin`, so femkit runs in any shell without entering an environment. The earlier tool ran as `python -m` after its environment's activation | 8.3 |

## 2. The state machines

### 2.1 An environment's state

The machine is data, `femkit/data/states/environment.toml`
([`core.md`](core.md) § 7). `envs/state.py` gathers its facts. Every
environment has it, an engine's or a tool's.

| fact | read from |
|---|---|
| `locked` | Another process holds the environment's subject lock alone ([`core.md`](core.md) § 5). The process holding it reads its own environment as not busy. A shared hold, such as a running web server's on `web` ([`web.md`](web.md) § 4), leaves the state as it is |
| `listed` | The manager lists a prefix it names by the environment's name (§ 3.1) |
| `orphan` | Where none is listed: a folder of the environment's name in one of the manager's `envs_dirs`, where its create would make it |
| `folder`, `environment` | The listed prefix is there. It holds the folder the manager kind marks each environment with (`environment`: `conda-meta/`) |
| `manifest`, `built_as_now` | `<prefix>/.femkit/manifest.json` reads. Its install fingerprint is the current one (§ 6.1) |
| `checked`, `cpu_failed` | `<prefix>/.femkit/checks.json` holds results for the current check fingerprint, for every check without `device = true`. One of those did not pass |

Three more facts are read beside the state, and never change it: which
opt-in items the prefix holds (§ 3.7), what the projects add that it lacks
(§ 3.6), and the last install (§ 2.3).

Observing starts one process, the manager's `environments` query, asked once
per invocation. Its `names` comes from the same answer. Where the manager
names no environment so, observing also asks its `envs_dirs`. It needs no
network and writes nothing. While no manager is named, it is refused, naming
the install script (§ 8.1). It reads the environments' definitions, the
manager kinds, the naming rule, the clean start and every scheduler kind
(§ 5.1), the control environment's package list and channel order, and
`config.toml`'s build settings. So a scheduler kind that does not load stops
`env list` and `doctor`'s environment rows. A definition of another kind that
does not load, such as a formulation, leaves every `env` command working. It
reads no project.

The first rule that matches is the state. The rules in their order, each
state's sentence and what each allows are the table's, rendered from it into
[`../formats/states.md`](../formats/states.md). femkit never makes an
environment over an `orphan` folder, and never installs into or removes an
`orphan` or a `broken` one (§ 2.2).

- **A changed recipe rebuilds.** An `outdated` environment is removed and
  built again from its definition, never patched. The person, asked on
  2026-12-01 whether a recipe change rebuilds an environment or installs into
  it: "Rebuild". The packages the projects add change no recipe, and are the
  one thing delivered into an environment as it stands (§ 3.6).
- `orphan`, `ghost` and `broken` are the earlier tool's presence states. With
  conda 26 the last two do not arise, because conda lists only folders that
  hold `conda-meta/history` (read in its `core/envs_manager.py`). They stand
  for a manager that lists otherwise.
- A `ready` or `failing` environment also reports its GPU qualification
  (§ 6.5).

How the states move. An arrow is a command, or a change made outside femkit.
`busy` is any state while another command holds the lock.

```mermaid
stateDiagram-v2
    [*] --> absent
    absent --> orphan : a folder of its name made outside femkit
    orphan --> absent : the person removes the folder
    broken --> absent : the person removes the folder
    ghost --> unchecked : install --clean reaches manifest
    absent --> incomplete : install, failed or interrupted
    absent --> unchecked : install reaches manifest
    incomplete --> unchecked : install resumes to manifest
    outdated --> unchecked : install removes and rebuilds
    unchecked --> ready : validate, every CPU check passes
    unchecked --> failing : validate, a CPU check fails
    failing --> ready : validate passes
    ready --> failing : validate fails
    ready --> outdated : install fingerprint changes
    failing --> outdated : install fingerprint changes
    ready --> unchecked : check fingerprint changes
    failing --> unchecked : check fingerprint changes
    ready --> absent : clean, from any installed state
```

`install` runs `validate` after `manifest`, so one command normally takes
`absent` straight to `ready` or `failing`. `unchecked` is what is left when
that validate did not run, or did not finish.

### 2.2 What each state allows

| state | `install` | `install --clean` | `validate` | `validate --gpu` | `clean` |
|---|---|---|---|---|---|
| `orphan` | refused: names the folder, to remove or move aside | refused, the same | refused | refused | refused, the same |
| `absent` | install | install, discarding the saved lock | refused | refused | nothing to do |
| `ghost` | refused: offers `install --clean` | install afresh, nothing removed first, discarding the saved lock | refused | refused | nothing to do |
| `broken` | refused: names the folder, to remove or move aside | refused, the same | refused | refused | refused, the same |
| `busy` | refused | refused | refused | refused | refused |
| `incomplete` | resume (§ 2.3) | remove, install | refused | refused | remove |
| `outdated` | remove, install | remove, install | refused | refused | remove |
| `unchecked` | deliver what the projects add that it lacks, then validate; else validate | remove, install | validate | refused | remove |
| `failing` | refused | remove, install | validate | validate the GPU checks | remove |
| `ready` | deliver what the projects add that it lacks; else nothing to do | remove, install | validate | validate the GPU checks | remove |

- Every refusal prints the allowed commands from this table. In `busy`, the
  refusal is the lock's `Busy` ([`core.md`](core.md) § 9), naming the command
  that holds the environment and what ends its hold. In `orphan` and
  `broken`, the step is `rm -rf <folder>`, with the folder named. femkit never
  runs it.
- `install` never discards a working build on its own. In `failing` it is
  refused, and offers `validate` and `install --clean`.
- `install --all` applies `install` to every environment whose definition has
  `default = true`.
- Only `ready` allows an environment to be **used**: by a stage, a check,
  `web build`, `web test`, `serve` or the definitions. One check, `envs.state.usable`,
  refuses any other state with that state's own next steps.

**A task is what is done to one environment.** The table's `[tasks]` names
them, each with its sentence and its guard. Its `[does]` lists, for each
state, the tasks in the order their steps run. No code decides which task
wins. Which command does a task is fixed by the one function that builds its
steps: `env install`'s tasks are `envs/install.py`'s `TASKS` (§ 4.2),
`remove` is `env clean`'s, and `use` is the one check `envs.state.usable`.

| task | does | when |
|---|---|---|
| `use` | a program runs in it | `ready` only |
| `validate` | runs its CPU checks and records them | not `--clean`, and nothing to deliver |
| `deliver` | installs the packages the projects add that it lacks, then validates | something lacking, not `--clean` |
| `resume` | resumes its install, skipping the steps done, then validates | resumable, not `--clean` |
| `build` | builds it from its definition, removing any old one first, then validates | `absent`, `ghost`, `outdated` |
| `restart` | removes what the last install left, builds again, then validates | `incomplete`, with `--clean` or not resumable |
| `rebuild` | removes it, builds again, then validates | `--clean` |
| `discard` | discards its saved package list, so its packages are solved afresh | `--clean` |
| `dev-tools` | installs the developer tools it lacks (§ 3.7) | `--with-dev-tools`, and an opt-in item missing |
| `remove` | removes it, by its name | `env clean`, and a build's first step where there is a prefix |

A task's sentence heads that environment's part of a plan and of its outcome
(`Machine.said`, [`core.md`](core.md) § 7): in `env install`'s preview and
outcome, and in `env bootstrap`'s plan. Each `{name}` in it is the
environment's value: `name`, `managed` (its name with the manager), `folder`
(its prefix) or `checks` (how many CPU checks it has). The steps beneath it
never name the environment again.

### 2.3 A step's outcome, and resume

Each step goes `pending → running → done`, or `→ failed`, or `→ killed`. The
three outcomes are the event log's, the same for every operation
([`core.md`](core.md) § 6), so this machine is not a table of its own. The
operation's log records each transition, with the step's inputs. An install
stops at its first failed step. A validate runs every check.

A step is `killed` when its command ends by `SIGKILL`: Python's `-9`, or
`137`, 128 and the signal's number, as a shell reports it. A compiler killed
under the build tool makes the build tool exit with its own code. That step
is `killed` too when its log holds the line the compiler driver prints for
it. Each toolchain declares that line, `[toolchain] killed` (§ 3.3), and a
CUDA part NVCC's, `[cuda] killed` (§ 3.5). Each line was measured where it is named:

- GCC's `… fatal error: Killed signal terminated program f951`, on a
  cluster's login node;
- NVCC's `nvcc error : 'cudafe++' died due to signal 9 (Kill signal)`, in a
  cluster allocation.

A compiler that says it in other words leaves its step `failed`. A killed
step counts as failed. What it says to do next depends on where it ran
(§ 7.3).

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> running : step-start logged
    running --> done : step-end, done
    running --> failed : step-end, failed
    running --> killed : ended by SIGKILL
    failed --> [*] : the operation stops
    killed --> [*] : the operation stops
    done --> [*] : the next step starts
```

**Resume.** The last install is the newest install's `events.jsonl` for the
environment; a validate's log is no install's. `install` on an `incomplete`
environment resumes when the last install had the current install
fingerprint and did not end done. Steps logged `done` in it, or in the
unbroken run of earlier unfinished installs with the same fingerprint, are
skipped. When the fingerprint differs, the leftover prefix is removed and the
install starts from `create`. An install that ended done leaves nothing to
resume: a prefix broken after it is removed and installed again. A crashed
command and a failed step resume the same way.

The `toolchain` step is the one exception. It proves the machine the install
runs on, and a resume may run on another, such as a login node and then an
allocation's node. So it runs again on every resume.

| attempt | fingerprint | steps run | ends | the next `install` skips |
|---|---|---|---|---|
| 1 | `a1` | `create`, `lock`, `forbid` ✗ | failed at `forbid` | `create`, `lock` |
| 2 | `a1` | `forbid`, `toolchain`, `fetch:netgen` ✗ | failed at `fetch:netgen` | `create`, `lock`, `forbid` (`toolchain` runs again) |
| 3 | `a1` | `toolchain`, `fetch:netgen` … `manifest` | done | — |
| (instead) | `b2` | `remove`, `create`, … | the definition changed, so nothing is skipped | — |

### 2.4 The control environment's state

The machine is data, `femkit/data/states/control.toml`. `doctor` observes it
from the facts `envs/control.py` gathers. The install script runs before
femkit's Python can be trusted to import, so it judges the first three rules
itself, by file tests and `sha256sum` alone (§ 8.2). The last two are about
the `femkit` command, which `env bootstrap` writes in Python (§ 8.3). A basic
test sets up the control prefix for each of the first three rules, and holds
the script's state, and the step its refusal names, to the table's.

| fact | read from |
|---|---|
| `prefix` | the manager names an environment `femkit` (§ 3.1), and its prefix is there |
| `environment` | the prefix holds the folder the named manager's kind marks an environment with (conda's `conda-meta/`) |
| `python` | its own `bin/python` can be run |
| `stamp`, `stamp_matches` | its stamp file is there; the stamp is the SHA-256 of `channels.txt` then `control.txt` |
| `command` | its `femkit` command is the one `env bootstrap` writes from this checkout (§ 8.3) |
| `linked` | a link is recorded, and the link the record names is a link to that command (§ 8.3) |

The first rule that holds over these facts is the state: `absent`,
`broken`, `outdated`, `unlinked`, otherwise `current`. The rules, each
state's sentence and what each allows are the table's, rendered from it into
[`../formats/states.md`](../formats/states.md). Rule 2 tests one kind's
folder, the named manager's, in the script and in `doctor` alike.

The stamp, `<prefix of femkit>/.femkit/control.sha256`, is written last when
the control environment is created. `catalogue.control_digest` and the
script's `control_digest` compute it alike. `doctor` calls the control
environment ready when it is `current`. What the script does in each state is
§ 8.2.

## 3. The registry: definitions as data

An environment is what its definition file says, and nothing else. Every
definition is reviewed source, shipped under `femkit/data/`, loaded under a
schema ([`definitions.md`](definitions.md) §§ 1–2). Generic code reads
declared fields, and never tests an engine's or a manager's name. Adding an
engine adds its environment's file, its folder, its package and its line
in the run layer's table ([`translation.md`](translation.md) § 11).

**An environment's file says how it is installed, and nothing of what runs
in it.** Which family of environments each tool runs in is the run layer's
one table: a family's name, or `engine`, the family of the engine a study
is prepared for. Which environment of a family a stage runs in is the run
layer's one choice, made once for its job ([`jobs.md`](jobs.md) § 1.3;
[ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)).
Nothing else says where a tool runs. An engine's environment may also hold
the other tools of its cases, so the table may name `engine` for any of
them, and a case then runs in one environment: contained, never merged.
Each stage still runs where the table says, and where a stage runs never
changes the stage (ADR 0037 decision 3). Today no engine's environment
holds them all.

### 3.1 The environments, their names and their prefixes

| environment | defined by | holds |
|---|---|---|
| `control` | `femkit/data/channels.txt`, `control.txt` ([`definitions.md`](definitions.md) § 3) | Python and the libraries the `femkit` command needs, the netCDF4 library among them ([`models.md`](models.md) § 3). No solver and no web server |
| `ngsolve`, `elmer` | `femkit/data/environments/<name>.toml` | One engine, with everything it builds and runs with on CPUs. Defaults |
| `ngsolve-cuda`, `elmer-cuda` | the same file's `[cuda]` part, under the name that part gives (§ 3.5) | The same engine with CUDA. On request |
| `gmsh` | `environments/gmsh.toml`, a tool environment (§ 3.6) | Gmsh with its Python module, and the packages the projects list: what a geometry script and Gmsh's meshing need. A default |
| `model_prep` | `environments/model_prep.toml` | numpy, scipy, the netCDF4 library and xarray: what a project's `definitions.py` needs ([`models.md`](models.md) § 3). A default |
| `postprocess` | `environments/postprocess.toml` | numpy, scipy, matplotlib, the netCDF4 library, xarray and meshio, and the packages the projects list: what `observe.py` needs ([`models.md`](models.md) §§ 5.2, 10.1). A default |
| `web` | `environments/web.toml` | The control environment's packages, by reference, with flask and Node.js ([`web.md`](web.md)). Its opt-in test tooling (§ 3.7). On request, or with `bootstrap --with-dev-tools` |

**Its name.** Each is an ordinary named environment of the package manager.
One rule names it, `femkit/data/naming.toml`, read by the catalogue
(`catalogue.managed`), and by the install script through its data (§ 8). The control environment is
`femkit`, and every other is `femkit-<name>`: `femkit-elmer`,
`femkit-ngsolve-cuda`, `femkit-web`. So the manager's own list shows every
one (`conda env list`), and the person's activation enters any by its name
(`conda activate femkit`). A definition is refused when it loads if it is
named `control`, if its name is the one another definition's `[cuda]` part
gives its GPU environment, or if its name is not a letter or digit followed
by letters, digits, `.`, `_` or `-`, since the name also names the
environment's lock and folders. A GPU environment's name follows the same
rule, and two `[cuda]` parts giving one name are refused too: every
environment the definitions make has a name of its own.

**Its prefix is the one the manager names so.** The manager kind's `create`
makes it by its name, and the manager decides where it lies: under its own
`envs/`, or wherever the person's `envs_dirs` keeps environments. Some things
need to know where it lies: its records (§ 4.3), a build's paths, a check's
`{prefix}`. They take one of the prefixes the kind's `environments` query
lists:

- where the kind declares where the manager states its own name for each
  listed prefix (`names`; conda's `envs_details`), the one it names so;
- where the manager states no name, a listed prefix in one of its
  `envs_dirs`, under the name there.

The answer is asked once per invocation (`Manager.prefix`). Nothing forms the
prefix, as `<root>/envs/<name>` would. No listed path is taken whose last
step only happens to be the name: an environment made by its path elsewhere
is no femkit environment. Two prefixes the manager names so are refused,
naming both. No command sets `PATH` or a library path by hand, or derives a
prefix from a binary's location.

### 3.2 An environment's definition

```toml
version = "6.2.2606"                   # what its version command must state
version_command = ["python", "-c", "import ngsolve; print(ngsolve.__version__)"]
description = "Netgen/NGSolve with MPI and threads"
default = true                         # part of `env install --all` and `bootstrap`
thread_variables = ["NGS_NUM_THREADS"]   # set to a run's threads per rank (§ 3.4)
fixed_variables = { OMP_NUM_THREADS = "1" }   # set to these values in every check and run
[packages]                             # besides its toolchain's
conda = ["mpi4py", "mumps-mpi", "hypre", "..."]
mpi = ["hdf5", "libnetcdf", "netcdf4"] # taken as the MPI's build, listed nowhere else (§ 3.3)
forbid = ["elmer", "amgx", "rocm"]     # families that must be absent from the solved lock

[toolchain]                            # its own compilers and build tools (§ 3.3); required with builds
packages = ["gcc_linux-64=14.4", "gxx_linux-64=14.4", "gfortran_linux-64=14.4", "sysroot_linux-64=2.28", "..."]
tools = ["cmake", "make", "..."]
compilers = { c = "CC", cxx = "CXX", fortran = "FC" }
fortran = { compiler = "gfortran_linux-64", runtime = "libgfortran5" }   # sets the Fortran libraries' limit
killed = ["Killed signal terminated program"]   # what its compiler driver prints for a killed compiler (§ 2.3)

[toolchain.mpi]                        # the MPI it runs on (§ 3.3)
packages = ["openmpi"]
build = "mpi_openmpi_*"
wrappers = { c = "mpicc", cxx = "mpicxx", fortran = "mpifort" }
launch = ["mpirun", "-np", "{ranks}"]

[provides]                             # what the audit finds inside the prefix, beyond what the toolchain step proves
executables = ["python"]
modules = ["ngsolve", "netgen"]

[cuda]                                 # the family's GPU environment (§ 3.5)
name = "ngsolve-cuda"                  # its name, never formed from the file's
description = "CUDA: device matrices and preconditioners for iterative solves"
packages = ["cuda-version=12.9", "cuda-compiler=12.9.1", "..."]
executables = ["nvcc"]
killed = ["died due to signal 9 (Kill signal)"]   # NVCC's line for a killed compiler (§ 2.3)

[[sources]]
id = "netgen"
archive = "https://codeload.github.com/NGSolve/netgen/tar.gz/<commit>"
sha256 = "<archive hash>"
commit = "<40-hex commit>"
release = "v6.2.2606"
into = "netgen"                        # path under the prefix's source tree
version_text = "v6.2.2606-0-a3e08f0"   # written as version.txt: stands in for `git describe` in an archive

[[builds]]
id = "ngsolve"
source = "ngsolve"
after = ["netgen"]
cuda_architectures = true              # in the GPU environment, compiled for build.cuda_architectures (§ 3.5)
rpath = ["lib"]

[builds.options]                       # CMake cache entries, TOML-typed (§ 3.4)
USE_MPI = true
NETGEN_DIR = "{prefix}/lib/cmake/netgen"

[builds.cuda_options]                  # set only in the GPU environment (§ 3.5)
USE_CUDA = true

[[checks]]                             # § 6.2
```

- Every environment states its `version_command`, run in its prefix by the
  `manifest` step, which requires `version`. What it states is the last
  non-empty line it prints. The exception is the environment of an engine
  that registers a version reader for output too irregular for that:
  Elmer's `ElmerSolver -v`, whose `Version: 26.2-…` line is not the last.
  Which engine an environment serves is the run layer's table's (§ 3).
- **An engine environment's file holds how the environment is installed**,
  and nothing of its engine's: no engine, route, parser or row. Those are
  the engine's folder's ([`translation.md`](translation.md) § 11, the one
  list of an engine's files).
- **A pin is written once.** A tool's packages and their versions are one
  list, in that tool's environment's file. A recipe that holds another
  tool too, as an engine's environment may hold Gmsh so that one activation
  runs a case (§ 3), names that tool's list, `includes = ["gmsh"]`, and
  never writes its pins again, as the earlier tool's recipes name one list.
  The named list is solved with the recipe's own, so it enters its lock and
  its install fingerprint, and moving a pin rebuilds every environment that
  names the list.

**Where each part comes from.** An environment holds what its file lists,
and nothing from the host:

| what | listed in | installed by | from |
|---|---|---|---|
| compilers, the sysroot, every tool a build calls, and the MPI | its `[toolchain]` (§ 3.3) | the package manager | conda-forge |
| libraries, Python and its packages | `[packages] conda`, and `[packages] mpi` for those taken as the MPI's build | the package manager, in the same solve | conda-forge |
| the GPU environment's compilers and libraries | `[cuda] packages` (§ 3.5) | the package manager, in the same solve | conda-forge |
| each engine, and anything needed at a version, option or patch conda-forge does not offer | `[[sources]]`, `[[builds]]` (§ 3.4) | femkit's build steps, inside the prefix, with its toolchain | an archive pinned by its commit and SHA-256 |
| a package a project's scripts need | the project file's `[packages]` (§ 3.6) | the package manager, in the create's solve or delivered later; a pip entry by the environment's own pip, after the solve | conda-forge, or PyPI for a pip entry |
| test tooling nobody needs to use femkit | a record with `opt_in` (§ 3.7) | only with `--with-dev-tools` | conda-forge, or PyPI for an opt-in pip package |

Everything comes from conda-forge, solved once and together, unless femkit
must build it. pip is in every environment with Python. femkit installs with
it an opt-in record (§ 3.7) and a pip package a project lists (§ 3.6), as
the person decided on 2026-12-04. A package pip installs sits
outside the solve: the manager cannot pin it with the rest, rebuild it
exactly, or keep it from replacing a library the solve chose. So it is
installed after the solve, and never enters the lock or the install
fingerprint. `forbid` names what must be
absent, checked against the saved lock, never against the host. A family `f`
matches a package named `f` or `f-…`.

### 3.3 The toolchain, and its MPI

Each environment with builds declares its own toolchain, the `[toolchain]`
table of its definition: the compilers and build tools its builds use, and,
in `[toolchain.mpi]`, the MPI it runs on. A tool environment has none. No
toolchain is shared: one engine's compilers or MPI can change, or a new
engine can bring others, without touching any other environment. Today
Elmer and NGSolve declare the same one, each in its own file
(`femkit/data/environments/<name>.toml`), the one home of its values; the
reasons for its pins are below.

| key | holds |
|---|---|
| `packages` | The compilers, the sysroot, and every tool a build calls. The sysroot is the C library the builds link against, so it sets the oldest glibc their binaries run on |
| `tools` | The executables a build calls. Each must resolve inside the prefix |
| `compilers` | Each language (`c`, `cxx`, `fortran`), mapped to the variable the activation sets to its compiler. At least one |
| `fortran` | With a Fortran compiler: the compiler's package, whose pin sets the Fortran libraries' limit, and the runtime package held below it (below) |
| `killed` | The line its compiler driver prints when a compiler it started is ended by `SIGKILL` (§ 2.3) |
| `[toolchain.mpi] packages` | the MPI itself |
| `[toolchain.mpi] build` | the build string of that MPI's build of a library |
| `[toolchain.mpi] wrappers` | each language's MPI compiler wrapper, for a language `compilers` names |
| `[toolchain.mpi] launch` | how a program starts on several ranks. Not empty, and it passes `{ranks}` |

**An environment on MPI** is one whose toolchain has `[toolchain.mpi]`. Then:

- Its MPI is solved into it.
- Each library it lists under `[packages] mpi` is taken as that MPI's build,
  `<name>=*=<build>`: `hdf5` becomes `hdf5=*=mpi_openmpi_*`. A library built
  both with and without MPI, such as HDF5 or NetCDF, would otherwise come as
  its serial build, which runs serially beside OpenMPI. A library listed
  there is listed nowhere else.
- Every start of one of its programs on several ranks uses the MPI's launch
  line, `{ranks}` filled in: the toolchain proof's two-rank run, a `command`
  check with `ranks > 1` (§ 6.2), and a stage's parallel line in its run
  script ([`jobs.md`](jobs.md) § 4). It is the environment's own `mpirun`, on
  a workstation and under a scheduler alike, never the scheduler's `srun`:
  the environment's MPI and a cluster's process manager need not agree. One
  function reads it, `envs/toolchain.py`'s `launch`. No setting of the
  person's names a launcher.

Loading refuses an environment with builds and no `[toolchain]`;
`[packages] mpi` without `[toolchain.mpi]`; a library in both
`[packages] mpi` and `conda`; a `command` check on several ranks in an
environment not on MPI; and a Fortran compiler without `fortran`, or
`fortran` without one.

**What the toolchain adds to the solve**, in order: its packages, its
Fortran limit (below), and, on MPI, the MPI and the libraries taken as its
build (`Toolchain.solved`). They are solved with the environment's own
packages, so they enter its lock and its install fingerprint. Moving a pin
rebuilds the environment whose toolchain holds it, and no other.

- **gcc 14.4** ([ADR 0003](../decisions/0003-ngsolve-stability-first-baseline.md),
  [ADR 0004](../decisions/0004-elmer-stability-first-baseline.md)).
- **`sysroot_linux-64=2.28`.** Unpinned, the compilers take the newest
  sysroot, 2.39. Its `Scrt1.o` needs an x86-64-v3 processor, and every
  program linked in the environment inherits that need. Measured on an
  x86-64-v2 workstation: Elmer's configure stopped at "GNU Fortran major
  version is too old", and Netgen's compile at a mangled ABI flag. 2.28 is the
  newest sysroot whose startup objects need only baseline x86-64. It raises
  the solved packages' glibc floor from 2.25 to 2.28. 2.17 is the fallback,
  for a host whose glibc is older than 2.28; its toolchain step would stop,
  saying so.
- **CMake's 4.5 series**, the one both environments were proven with. CMake
  removes compatibility with old projects on a schedule, and the pinned Mmg
  5.8.0 and ParMmg 1.5.0 declare 3.5
  ([`cmake_minimum_required`, CMake 4.5](https://cmake.org/cmake/help/v4.5/command/cmake_minimum_required.html)).
  So a later series could stop every Elmer install. Patch releases within
  4.5 are taken, and the saved lock records the exact one.
- **Fortran libraries no newer than the compiler.** A Fortran library ships
  module files that only the gfortran series that wrote them, or a newer one,
  can read. Every Fortran package names the Fortran runtime its compiler
  needs. So a toolchain with a Fortran compiler names the compiler's package
  and its runtime (`fortran`) and pins the compiler to a version, and femkit
  adds the runtime below the pin's next major to the solve:
  `gfortran_linux-64=14.4` gives `libgfortran5<15`. The limit is derived from
  the pin, never written by hand (`Toolchain.limits`). A Fortran toolchain
  that leaves the compiler's version open is refused at its definition.

**Proven before any source is fetched.** The `toolchain` step (§ 4.1) runs
`femkit/programs/toolchain.py` inside the prefix, and `envs/toolchain.py`
judges its one JSON report:

- every tool, compiler and MPI wrapper, and the launch line's launcher,
  resolves inside the prefix;
- a trivial program in each language `compilers` names compiles, links and
  runs (C, C++ and Fortran for both engines);
- on MPI, a program built with each wrapper runs on two ranks, started by
  the launch line.

A failure names the language and its first error line, such as "CPU ISA
level is lower than required", and no source is fetched. This is enough
because an environment is built on the machine that runs it: the workstation
builds its own, and a cluster builds its own with `bootstrap` there. A job is
a script that machine's installed engine runs.

### 3.4 Builds, placeholders and threads

- **Option types come from TOML**: a boolean becomes `BOOL`, anything else
  `STRING`. After configuring, every declared option must be one the project
  read (absent from CMake's list of unused variables) and present in the
  build's `CMakeCache.txt`. A misspelt option, or one dead where it is
  declared, fails the build instead of being ignored.
- **Framework-owned options** are not declarable: the install prefix, the
  generator, the build type, the RPATH policy, test enablement, the
  package-registry refusal and the CUDA architectures. The generator is left
  to CMake's own default (make, on Linux), as every pinned project builds and
  tests itself ([ADR 0007](../decisions/0007-cmake-default-generator.md)).
- **Builds run in `after` order.** `cuda_architectures = true` marks a build
  compiled for `build.cuda_architectures` in the GPU environment (§ 3.5).
  The architectures come from the person's configuration
  ([`config.md`](config.md) § 3.1), never from a device query.
- **Placeholders** use the core's one grammar ([`core.md`](core.md) § 2.1).
  Each templated field declares the names it accepts on its schema model, and
  the format pages list them. Build options take `{prefix}`,
  `{source:<id>}` and `{build:<id>}`; an `<id>` must name a declared source
  or build. A manager command must pass each name it is rendered with:
  `{name}` on an environment, and `{file}` for a create from a lock. Any
  other name fails at load.
- **Threads.** `thread_variables` are set to the run's threads per rank, and
  `fixed_variables` to their declared values. Together they keep a library
  from starting threads nobody asked for: NGSolve's task manager uses
  `NGS_NUM_THREADS`, and its BLAS would otherwise take every core through
  `OMP_NUM_THREADS`. A variable may appear in only one of the two.

### 3.5 A family: an environment and its GPU environment

**A definition is a family of environments**, every one of them made by
the catalogue from the one file. Its **plain** environment is named as the
file. A definition with a `[cuda]` part makes a second, its GPU
environment, from the same file (decided 2026-11-21); one without is a
family of one. The run layer's table names families, and a job uses one
environment of each family it runs in: the GPU environment where one of its
stages in that family asks for GPUs, else the plain one
([`jobs.md`](jobs.md) § 1.3; the person, 2026-12-20: "only one of them will
be used throughout a case/run because they only differ in whether the
user/run requires gpu support"). The GPU build stays in the engine
environment's own file, so its pins sit beside the normal ones and the two
builds stay in line. GPU acceleration pays in a narrow class of
work: large problems solved iteratively with a preconditioner on the
device, and matrix-free high-order operators. A CUDA build costs a toolkit,
extra sources and architecture pins. So a CPU-only machine installs nothing
for CUDA, and a cluster can run CPU jobs and GPU jobs side by side.

| environment | holds | default |
|---|---|---|
| `<name>`, the plain environment | the definition without its `[cuda]` part | as the file says |
| its GPU environment | the definition with it | never: installed on request, with `build.cuda_architectures` set |

**The GPU environment is named, never suffixed.** Its name is the one its
`[cuda]` part gives, `name`, beside the build it names. Nothing forms it
from the file's name. Today's are `elmer-cuda` and `ngsolve-cuda`.

- `[cuda]` holds the GPU environment's `name`; a `description`, added to
  the environment's own; `packages` solved only for the GPU environment;
  `executables` the audit finds only there; `killed`, the line its CUDA
  compiler driver prints for a killed compiler (§ 2.3); and
  `[[cuda.sources]]` and `[[cuda.builds]]`, which only it has, such as
  Elmer's AmgX. A build of the definition may name one of these in
  `after`; in `<name>`, that entry is dropped.
- A build's `cuda_options` are cache entries added in the GPU environment.
  In `<name>`, each boolean among them is set false, and the rest are left
  out.
- A check with `device = true` exists only in the GPU environment. An
  agreement group left with one check in `<name>` is dropped there.
- Loading refuses: a build with `cuda_architectures` or `cuda_options`, or a
  device check, without a `[cuda]` part; a `[cuda]` part that adds nothing;
  `cuda_options` on a `[cuda]` build; one cache entry in both a build's
  `options` and its `cuda_options`; and, in what `<name>` runs, anything only
  `[cuda]` declares.
- The two are separate prefixes, with their own fingerprints and states.
  The GPU environment is the definition with its `[cuda]` part added, so it
  holds every tool the plain one holds. Where a stage of a job in the
  family asks for GPUs, the job runs every one of its stages in the family
  there — an engine's own meshing and its conversion with its solve — and
  never enters the plain one ([`jobs.md`](jobs.md) § 1.3). A GPU
  environment a study needs and this machine lacks is said at prep, with
  its install command ([`jobs.md`](jobs.md) § 3).
  `validate --gpu` on `<name>` names its GPU environment (§ 6.5).
- Not measured yet (plan § 4, M1): whether a CUDA build starts on a node
  without the NVIDIA driver, and whether nvcc's host compiler and CMake's
  CUDA toolkit are found inside the prefix.

### 3.6 A tool environment, and a project's packages

An environment no engine runs in is a tool environment. Its version is the
last line its `version_command` prints.

- A tool environment has no `toolchain`, `sources`, `builds`, `agreements`,
  `cuda`, thread or fixed variables, so it is a family of one (§ 3.5). Its
  checks are `command` checks, each read by one of the runner's own
  readers (§ 6.4): it has no build to test
  and no engine to read with. It is `default` when every project needs it:
  `gmsh`, `model_prep` and `postprocess`. `web` is installed when asked.
- It installs as any environment does, from the declared channels, with a
  saved lock, the audit of `provides` and its version command. When it
  provides `python`, it takes the Python minor `control.txt` names. femkit's
  own programs run in it, so it shares their Python. Measured 2026-11-25:
  `gmsh` declared with Python unpinned was solved to Python 3.15.2, beside
  3.12.16 everywhere else.
- `control_packages = true` takes the control environment's packages,
  solved with its own. `web` runs femkit's server, so it needs femkit's own
  libraries. A change of `control.txt` changes its install fingerprint.
- Every femkit program that runs in it, a check's among them, is declared
  in `programs.toml` with the chain of modules it runs with (§§ 5.2, 6.2),
  never in the environment's file.
- A check program of its own states its version under the environment's own
  name, such as `{"gmsh": …}` (§ 6.4). With no checks, it is `ready` once its
  manifest is written. Its checks prove the environment's own tools
  (§ 6.3): `gmsh`'s builds a small geometry with Gmsh's own Python module,
  meshes it, and counts the groups the mesh holds. femkit's stage programs
  are proven by the test tiers ([`testing.md`](testing.md) § 1), never by an
  environment's check, so an edit to one never leaves an environment
  unchecked.

**A project's packages.** Which environments take them is
[`models.md`](models.md) § 2's, by the run layer's one table. Each takes,
beside its own packages, every package the projects under the projects
root list in their `[packages]`. No field of the definition says it, and
the list names no environment.

- A pip entry is installed by the environment's own pip (`programs.toml`'s
  `pip`), in pip's isolated mode (§ 5.3), after the manager's solve, as an
  opt-in pip package is (§ 3.7). It is there when its `*.dist-info` is in
  the prefix's `site-packages`, read by the same one reader. It never enters
  the lock or the install fingerprint.
- Every other entry is a conda constraint, from the declared channels, taken
  once on each machine. They are solved with the environment's own when it
  is built. A
  package a project adds later is delivered into the environment as it
  stands, by `env install` (the `deliver` step, § 4.1). What it lacks is read
  off disk: a package is there when a record of its name is in the prefix's
  `conda-meta/`, the name read from each record's file name,
  `<name>-<version>-<build>.json`, by the one reader that also finds an
  opt-in package (§ 3.7). Where one is lacking, the delivery hands
  the manager every package the projects list, and the
  manager decides what to install, as the earlier tool's does. Only absence
  starts a delivery: a project's new version of a package already there is
  taken by `env install NAME --clean`. Those solved with a create enter its
  lock (§ 4.3). They never enter its install fingerprint: a project's
  package never makes it `outdated`.
- **Only new packages are taken.** An entry is never delivered when it names
  a package the recipe declares or pins: the environment's own constraints,
  the control environment's where it takes them, and Python
  (`EnvironmentDefinition.held`). The project file's check says so at that
  entry, `package-held`: a warning for the name alone, an error for a version
  it is held to.
- Each project file's `[packages]` is read alone, through the project
  file's schema (`models/project.py`, `declared`). A project whose other
  parts do not load still declares its packages. A list that does not read
  adds none, and the install's report says so.
- A script may import the modules its environment provides, and those its
  own project's packages name, never another project's
  ([`models.md`](models.md) §§ 2, 5.2).
- The projects lie above the envs domain, so femkit's start hands this
  domain what reads them ([`api.md`](api.md) § 6).

### 3.7 The development tools: opt-in records

The development tools are what only someone changing or testing femkit
needs. The `web` environment is itself optional: installed by `env install
web` only where a machine serves the page or a person changes it, so
installing femkit never needs it, nor Node.js
([ADR 0009](../decisions/0009-web-front-end.md), decision 2). Inside it, and
in any environment, the test tooling lives as records a plain install leaves
out. The shape is the earlier tool's, copied.
The person, 2026-11-29: "can we make this as "[dev]" option such that for
normal user we don't need them?"; "conda playwright does not work. you will
need to install playwright into the conda env manually"; and "stop
reinventing wheels".

| tool | for | where | how it is taken |
|---|---|---|---|
| pytest, pytest-xdist | the basic tier, run on the control environment's own Python ([`testing.md`](testing.md) § 4) | `control.txt` ([`definitions.md`](definitions.md) § 3), and so `web`, which takes the control environment's packages | plainly, as the earlier tool's host environment holds its runner: the one plain exception |
| Playwright, pytest-playwright | the web tier, run in `web` by `femkit web test` ([`testing.md`](testing.md) § 4.1) | `web.toml`, pip records | opt-in |
| chromium | the browser the web tier drives | `web.toml`, a step that puts it inside the prefix | opt-in |
| Node.js and npm | `web build`, which builds the page's bundle from its source, and the commands that serve or test the page, which build it where it is missing or older than its sources ([`web.md`](web.md) § 3) | `web.toml`, a conda package | with `web` itself, which is optional (ADR 0009): where the page is served, the environment that serves it builds it |

- **`opt_in` is a field on any record**, the reason a plain install leaves it
  out, never a second list:
  - a conda package, `{ spec = "…", opt_in = "…" }`. It is never in the
    create's solve, so the saved lock and the install fingerprint stay the
    plain install's;
  - a pip package, `{ spec = "…", opt_in = "…" }`. A pip record without
    `opt_in` is refused;
  - a step, `[[steps]]`, for what packages alone cannot put down, such as a
    browser download. It holds an `argv`, a list of words; the activation
    `hook` it leaves, as variables by name and value, naming the prefix by
    `{prefix}` alone; and `leaves`, the file inside the prefix that is there
    once its work is whole (`*` matches within one part of the path). A step
    without `opt_in` or `leaves` does not load. No shell string is data.
- **Taken only when asked.** `env install NAME --with-dev-tools`,
  `env install --all --with-dev-tools` for each environment it installs that
  declares some, and `env bootstrap --with-dev-tools`, which also installs
  every environment that declares some, `web` among them (the person's yes,
  2026-11-30). The install script forwards the flag.
- **The `dev-tools` task** (§ 2.2) runs only where an opt-in item is absent:
  every one where the install makes the prefix anew, else each the prefix
  does not hold. It runs after the audit and before `manifest` where one is
  written; on a `ready` environment, alone, as it stands. In order:
  1. `dev-tools-conda`: each missing opt-in conda package, by the manager's
     own `install`, into the prefix as it stands. The lock is not saved
     again.
  2. `dev-tools-pip`: each missing opt-in pip package, by the environment's
     own pip (`programs.toml`'s `pip`), in pip's isolated mode (§ 5.3).
  3. `dev-tools-step:<n>`: every opt-in step, each through the manager's own
     `run`, since a step runs a tool the packages provide, which the task may
     have just put down anew. A step's hook is written first, as a file in
     the folder the kind's `activate.hooks` names, and the step runs with its
     variables. Under a kind that names no such folder, such a step is
     refused before anything runs (`Refused` · `no-hooks`).
- **The plan says what it leaves out.** Every install that makes the prefix
  anew without the flag, a rebuild among them, names the opt-in items it
  leaves out and the flag that puts them back (`opt-in-left-out`). The
  person, 2026-11-30: "explicit is better than implicit". Naming, with the
  flag, an environment that declares none is refused before anything runs
  (`UsageError` · `no-opt-in`); `--all --with-dev-tools` notes, in its plan,
  those it installs that declare none (`no-opt-in`). Each names the
  environments that declare some, with the command that takes them: the
  `install` row of the developer tools' own table,
  `femkit/data/states/developer_tools.toml`, whose states are `absent` and
  `present`, the one source of that step for these findings, `env list`
  and `doctor`'s opt-in row.
- **Inside the prefix, no elevated privilege.** The browser lies in the
  prefix's `share/ms-playwright`, where the step's hook points Playwright,
  and is removed with the environment. `playwright install-deps`, which
  installs system packages as root, is never run. A system library the
  browser needs and the host lacks is a host prerequisite.
- **Presence is read off disk, never recorded.** A conda package by its
  record in `conda-meta/`, a pip package by its `*.dist-info` in the
  prefix's `site-packages`, a step by the file it `leaves`
  (`opt_in_present`). The browser step leaves Playwright's own mark of a
  whole download, `INSTALLATION_COMPLETE` in the browser's folder (read in
  Playwright 1.65.2's `browserFetcher`, not run; seen in
  `share/ms-playwright/chromium-1255/` on 2026-11-30), so running it again
  costs nothing. The manifest records none of them.
- **Absent is a choice, never a defect.** `doctor` and `env list` say what is
  absent and the command that adds it (§ 7), never counted against ready. A
  test that needs an absent item skips, naming that command
  ([`testing.md`](testing.md) § 1).

Today the only opt-in records are `web.toml`'s, the one home of each record
and its reason: Playwright and pytest-playwright as pip packages, and the
step that puts chromium inside the prefix. An opt-in conda package never
enters the saved lock, which is the create's alone (§ 4.3).

### 3.8 Manager kinds

A manager kind file, `femkit/data/managers/<kind>.toml`, declares everything
femkit says to one package manager: each command as an argument template on
one environment by its name, `{name}`, and how to read its answers. The
manager in use is a fact of the machine (§ 8.1). A kind assumes the conda
family's shape: an environment named by `-n`, constraints on one command line,
and a lock printed to standard output. A manager of another shape would
change the model, not just add a file.

| key | what it is |
|---|---|
| `order` | its place in the install script's search, lowest first (§ 8.1). No two kinds share one: a repeat is refused when the kinds load, at each kind's `order` |
| `version`, `root`, `platform` | the manager's version, root and platform |
| `timeout` | how long femkit waits for one of its queries to the manager — its version, its information, its list of environments — in seconds |
| `environments` | every environment it lists, by prefix |
| `listing` | the same list, plain, for the install script: a row per environment, its name the first word and its prefix the last (§ 8.2) |
| `names` | where it states its own name for each listed prefix |
| `envs_dirs` | the folders where it keeps environments by their names |
| `run` | a command inside an environment (§ 5.2) |
| `activate` | how a shell enters one by its name (§ 5.4): `hook`, the command that prints its shell hook for bash; `with_hook` and `without_hook`, the two forms; `script`, the activate script found on `PATH`; `active`, the variable either sets to the prefix; `executable`, the variable its hook sets to the manager |
| `activate.hooks` | where in a prefix the manager runs a hook on entering it, for an opt-in step (§ 3.7) |
| `environment` | the folder that marks a prefix as an environment |
| `create`, `channel` | a create from constraints, and how one declared channel is named |
| `create_from_lock` | a create from a saved lock |
| `from_file` | what `create` adds to take its packages from a list, a package a line, as the install script makes the control environment from `control.txt` (§ 8.2) |
| `install` | a delivery into an environment as it stands, every package there frozen |
| `export_lock` | the exact package list |
| `remove` | a removal |
| `channels_named` | which commands also name the declared channels (§ 5.3) |
| `settings` | where the manager read the person's settings (`argv`), the keys its commands set aside (`neutralised`), and each one refused (`refused`), with the value it is refused at where only one is (`when`) and what to change (§ 5.3) |

Each kind file holds its values, each with its reason, or what was measured
of it, beside it. What differs between conda and mamba is § 9's.

**The activation's forms.** This is the one home of the rule. The forms
`activation.command` takes ([`config.md`](config.md) § 3.1) are the named
manager's kind's `with_hook` and `without_hook`, each without its `{name}`:
for conda, `conda activate` and `source activate`. `config.toml` holds the
text as written, since which manager is named is a fact of the machine. A
form the kind lacks is refused where it would be used, by one function,
`manager.unusable` (`UsageError` · `activation-unusable`, its subject
`activation.command`). Every place takes an environment's entry lines through
one method of the manager, `Manager.entry`: this machine's manager, or the
one a machine record names. It is given the environment by femkit's name for
it and the place's own context, writes the lines by `entering` (§ 5.4), and
raises that refusal. No caller spells the manager's kind, its path or the
environment's name with the manager. Its callers are `env bootstrap`, before
anything runs and for the lines it ends with; `study prep`, for the record
of the machine it prepares for; and `serve`, which starts the web server's
child by it (§ 5.5).
Each refusal offers each of the kind's forms:
as the person's own command again, with the form in its place, where the
form came on that command's line (bootstrap's `--activation`); otherwise as
the `config set` that writes it, on the record's machine where that is
another's. Prep's then offers `job probe --write`, which copies it into the
record. A new kind file brings its own forms, with no change to
code.

What has been measured:

- conda: each form, on conda 26.7.1, read in its source or run as the key's
  comment in the kind file says. Its delivery was measured by a dry run into
  `femkit-postprocess` (2026-11-28): the new package installed, nothing
  updated or downgraded. Its plain `env list` was run on 2026-12-08: `#`
  heads each comment line, and each environment is a row of its name, a mark
  where it is active or frozen, and its prefix.
- mamba 1.x and 2.x: every form measured on 1.5.9 and 2.9.0, by prefix. By
  name, the `environments` and `envs_dirs` queries, its shell hook and
  channels by their full addresses are not measured yet (plan § 4, J). Its
  delivery is not measured. That its forms set `CONDA_PREFIX` is not
  measured.
- micromamba gets a kind file once measured (plan § 4, M1). Until then the
  install script finds no micromamba.
- Where a manager's `run` does not enter an environment, femkit is to enter
  it by the person's activation instead (§ 5.2): not built yet (plan § 4,
  M1).

The install script reads no kind file. What it needs of each is in its
generated data, whose one list is § 8's.

## 4. The pipeline: install

### 4.1 The steps

An install is one sequence. `env install NAME --dry-run` prints it, with its
exact commands. Every command comes from data, never from an engine's name.

| step | does | command from | once per |
|---|---|---|---|
| `discard-lock` | with `--clean` only: delete the saved lock, so the constraints are solved again | — | environment |
| `remove` | remove the prefix by its name, when it is replaced: `outdated`, `--clean`, or an `incomplete` one that cannot resume. It is also `env clean`'s one step | the kind's `remove` | environment |
| `create` | create the environment by its name, from the saved lock for the current install fingerprint if there is one, else from the declared constraints (what the toolchain adds first, § 3.3, then the packages; `python=<minor>` added where it provides Python and does not take the control environment's packages). A plan made before the environment exists shows its prefix as `<prefix of femkit-NAME>` | the kind's `create` or `create_from_lock`, with `channel` for each line of `channels.txt` | environment |
| `deliver` | where a package the projects list has no record in its `conda-meta/`, install into the prefix as it stands every package they list (§ 3.6) | the kind's `install` | environment that takes them |
| `deliver-pip` | where a pip entry the projects list has no `*.dist-info` in the prefix's `site-packages`, install it by the environment's own pip, in pip's isolated mode, after the manager's solve (§ 3.6) | `programs.toml`'s `pip` | environment that takes them |
| `lock` | save the exact package list as `<locks>/<name>/<install fingerprint>.txt`: `@EXPLICIT` and one package URL a line, the form every manager's `create --file` reads | the kind's `export_lock` | environment |
| `forbid` | refuse if the lock holds a forbidden family | `packages.forbid` | environment |
| `toolchain` | prove the toolchain inside the prefix (§ 3.3) | its `[toolchain]`, and its MPI's launch line for the two-rank run | environment with builds |
| `fetch:<source>` | download the archive into the cache and verify its SHA-256, also before using a cached copy | `[[sources]]` | source |
| `unpack:<source>` | unpack it into the prefix's source tree, outer folders first, and write its version text | `[[sources]]` | source |
| `configure:<build>` | run CMake with the framework's and the declared options, then require each declared option read and in `CMakeCache.txt` (§ 3.4), and the compilers inside the prefix | `[[builds]]` | build, in `after` order |
| `compile:<build>` | `cmake --build`, `build.jobs` in parallel | — | build |
| `install:<build>` | `cmake --install` into the prefix | — | build |
| `audit` | every `provides` executable and module is found inside the prefix, and, with builds, each variable its toolchain's `compilers` names. The modules and compilers are found by `femkit/programs/audit.py`, run inside the prefix | `provides` | environment |
| `dev-tools-…` | with `--with-dev-tools` only (§ 3.7) | the opt-in records | environment that declares some |
| `manifest` | run the `version_command` and require the version it states (or its engine's version reader's); the manager's version must read. Write the manifest: the commit point | `version_command` | environment |
| `validate` | run the CPU checks (§ 6.5) as their own operation, with its own event log, shown under this step. The step is done once every check has run, whatever its verdict | the checks | environment |

- Every step after `create` asks the manager for the prefix it then lists.
  Every step inside the prefix runs through the one door (§ 5).
- The build steps have no time limit: a build takes as long as the machine
  needs. The quick steps (the toolchain proof, the audit, the version
  command) have one each, declared with its reason in `programs.toml`, and so
  does each check (§ 6.2). A download waits for the server's next bytes as
  long as `programs.toml`'s `fetch` says, and has no limit as a whole.
- A failed check leaves the environment installed but not `ready`. The
  install exits 1 when an environment it finished is not then `ready`, naming
  each check that failed.

### 4.2 Each task's steps, and one plan

`envs/install.py`'s `TASKS` is the one table that maps a task (§ 2.2) to the
function that builds its steps:

- `discard` is `discard-lock`.
- `build`, `restart` and `rebuild` are `remove` where there is a prefix,
  then `create` to `manifest`, then `validate`. The create is from the saved
  lock, unless `discard` is done too.
- `resume` is the same without `remove`, leaving out each step done (§ 2.3).
- `deliver` is `deliver`, `manifest`, then `validate`. It leaves the saved
  lock as it is (§ 4.3).
- `validate` is `validate`.
- `dev-tools` is its own steps, placed before `manifest` where another task
  writes one.

An environment's plan is its tasks' steps, in the order `[does]` lists the
tasks. A step that is a task alone (`discard-lock`, `validate`, `remove`)
says that task's sentence, so a removal reads the same wherever it is
planned. Each other step says its own part, beneath its task's sentence.

**Plan, then apply.** `env install` observes each environment and makes a
plan, recording its basis: the state, the install fingerprint and the prefix.
It prints the plan and asks, unless `--yes`; `--dry-run` stops there. Apply
takes each environment's lock, observes again, and, where any basis changed,
stops with `PlanStale`, exit 2, nothing touched. It then runs each
environment's steps in order, logged in
`<state>/operations/env-<name>/<time>/`. The first failed environment stops
the rest, which are reported "not reached". `env bootstrap`'s installs go on
instead (§ 7.3).

### 4.3 Records

| file | path | written by | holds | removed by |
|---|---|---|---|---|
| prefix | where the manager keeps `femkit-<name>` (§ 3.1) | `create` | the environment | `remove` |
| manifest | `<prefix>/.femkit/manifest.json` | `manifest`, atomically, last | the install fingerprint; the lock's SHA-256; the manager kind and version that built it; the version its command stated; which of the person's settings its commands set aside, each with where the manager read it (`settings`, § 5.3; none where the kind declares no way to read them); the time. A run's opener reads three of its keys by name, the install fingerprint, the lock's SHA-256 and the version, as the install the run entered ([`jobs.md`](jobs.md) § 4, block 9) | with the prefix |
| checks | `<prefix>/.femkit/checks.json` | each `validate`, atomically | the check fingerprint; each check's outcome, quantities, reason and log path | with the prefix |
| proofs | `<prefix>/.femkit/proofs.json` | `formulation record` ([`models.md`](models.md) § 6.3; not built yet, plan § 4, T) | — | with the prefix |
| source, build and toolchain trees | `<prefix>/.femkit/src/<source>/`, `build/<build>/`, `toolchain/` | `unpack`; `configure`, `compile`; `toolchain`, emptied first each time | — | with the prefix |
| lock | `<locks>/<name>/<install fp>.txt` | `lock`, after each create | the exact package list a build left: the recipe's packages, and the projects' packages it took. A later delivery and an opt-in item never enter it. Kept after `clean`, so a later install reproduces it, and delivers again what the projects add | `discard-lock` (`install --clean`) only |
| downloaded archive | `<cache>/sources/<sha256>.tar.gz` | `fetch` | — | never by femkit; the cache may be emptied |
| event log, step logs | `<state>/operations/env-<name>/<time>/events.jsonl`, `<step>.log` (`:` written as `-`) | every install, validate and clean | each transition, with the step's inputs | never by femkit |
| subject lock | `<locks>/env-<name>.lock` | held while a command acts | its holder | released on exit; a dead holder never counts |

The folders `<locks>`, `<cache>` and `<state>` are femkit's home's
([`config.md`](config.md) § 2).

## 5. One door: how every process enters an environment

Every process femkit starts for an environment begins from a **clean
start**, declared once as data, then enters the environment **only through
the manager's own `run` or activation, by the environment's name**. `PATH`
or a library path is never set by hand. The person, 2026-11-27: "make sure the
call has good practice in how each run/script call is guarded within env and
toolchain from outside does not leak into the work. and you better make sure
not handcrafted all the code but rather have framework/api design to handle
this … simple task".

The door covers:

- the manager's own commands: a query, a create, a removal, a lock's export,
  a delivery;
- every command inside an environment: femkit's programs, the checks, a
  build's steps, the version command, the toolchain proof, the audit,
  `web build`'s `npm` and `web test`'s test runner;
- femkit's own Python programs on an environment's Python: the web server's
  supervisor and child (§ 5.5);
- the run scripts the jobs domain writes, which run a stage's program, the
  person's `observe.py` and, with T, an output translator's script (§ 5.4).

### 5.1 The clean start

`femkit/data/process.toml` declares it, with the reason for each entry. Its
one owner, `envs/start.py`, reads it: `begin` for a process femkit starts,
`clean` for the invocation's, `lines` for the shell of a run script and of
the install script, which reads them from its data (§ 8). A process begins
with only:

- the invocation's variables that the pass list names: the person's
  identity, home, locale, proxies and conda configuration, the XDG variables
  (conda looks for a configuration file under `$XDG_CONFIG_HOME`), femkit's
  own, `FEMKIT_*` (its home, the manager it was handed and a job's own among
  them);
- what each scheduler kind adds: the variables a job of it sees (`passes`),
  and the shell functions it needs (`functions`, the module system's
  `module`), passed as bash passes an exported function;
- less any its remove list names: another active environment, a platform
  forced on the manager (`CONDA_SUBDIR`), its virtual packages overridden
  (`CONDA_OVERRIDE_*`), and package roots (`*_ROOT`). Every remove entry must
  be one a pass pattern would keep, or the file does not load.

`PATH` is the system's own, `/usr/bin:/bin`; the manager's wrapper needs a
shell. Then come the variables the start sets: `PYTHONNOUSERSITE=1`, and
`PYTHONDONTWRITEBYTECODE=1`, so Python writes no `__pycache__/` into a run
or femkit's checkout. Every step of an install run inside a prefix also
gets the step variables: its temporary folder, inside the prefix, so
removing the environment removes it and a small `/tmp` cannot fail a step. They are declared once, for every
such step, never by a step. pip keeps no cache (§ 5.3), and no install step
runs npm.

As shell, every exported variable the start does not keep is unset, and
every exported function but those declared is no longer exported. The shell
keeps the function, so a preamble's `module` may call it, but no child
inherits it. Whether that holds on a cluster's batch job is the person's own
test; it is not measured.

The start is a pass list, not a deny-list. A deny-list would have to know
every variable a build reads: Elmer's own CMake alone reads some forty-five
`*_ROOT` package roots; CMake reads `CC`, `CXX`, `FC`, the `*FLAGS` and
`CMAKE_PREFIX_PATH`; gcc reads `CPATH` and `LIBRARY_PATH`; the loader reads
`LD_LIBRARY_PATH` for the test programs both builds run while configuring. A
pass list is complete by construction, and the toolchain proof shows that
every tool a build calls resolves inside the prefix.

### 5.2 The manager's own `run`

A command inside an environment goes through the envs domain's door,
`envs/inside.py`. It resolves the manager and the environment's name, begins
the clean start with the program's declared variables, and runs the kind's
`run` by the name (`<manager> run -n femkit-elmer …`). The environment's
activation, and the variables its definition declares, then set the run
time. Nothing is filtered after it.

- Each kind's `run` is a form measured to start the command with the
  prefix's activation and to pass on its exit status. mamba's `run`, given
  conda's `--no-capture-output`, writes `exec -- …` into its run script,
  which bash refuses, so the mamba kind leaves that flag out.
- `job probe` records whether the manager's `run` enters the control
  environment here (`manager.run_enters`, [`jobs.md`](jobs.md) § 9.1). Where
  it does not, a command is to enter by the person's activation instead, the
  lines `manager.entering` writes (§ 5.4), as a run script and the web
  server's child do: not built yet (plan § 4, M1).
- **Every program femkit runs inside an environment is an entry of
  `femkit/data/programs.toml`** ([`definitions.md`](definitions.md) § 1):
  - a program an operation starts, by its name, with its entry, its time
    limit and the variables it passes or sets;
  - a program a stage's job runs, keyed by its path, which enters as every
    stage does, by its run script (§ 5.4);
  - a program of femkit's that an environment's check runs, keyed by its
    path, which `env validate` starts by that path, from
    `femkit/` (§ 6.2).

  No entry names an environment. A program runs where the run layer's
  table says its tool runs, and an environment's own checks and builds run
  in that environment, by what they are ([`jobs.md`](jobs.md) § 1.3;
  [`definitions.md`](definitions.md) § 1).

  Each entry keyed by its path names the modules its own file imports,
  each an entry in turn: its chain, which one function follows
  (`programs.reached`). No program femkit runs inside an environment is
  named anywhere else but by its key.
- A check runs with the femkit checkout as `PYTHONPATH`, nothing inherited,
  and the user's site-packages off. So nothing outside the prefix can stand
  in for what it built.

### 5.3 Conda manages, the recipe decides

The person, 2026-11-27: "why can't we leave conda's management as is, and
have our env fitting there? … as long as we strictly make sure all
components are placed within its own env dir, whereever conda manages it …
why would you take over what conda manages"; and, deciding it, "Conda
manages, recipe decides."

- **The manager keeps what it manages, as the person set it up:** where each
  environment lies, its package cache, its list of environments, and how a
  shell enters one. femkit sets none of the manager's own variables, and the
  person's `.condarc` and conda variables reach it. A cluster's small home
  quota is met by the manager's own `envs_dirs` and `pkgs_dirs`, never by
  femkit's.
- **What goes into an environment is femkit's recipe alone.** Every command
  that solves or installs (a create, a create from a lock, a delivery)
  carries the manager's own flags that set aside each of the person's
  settings that would change what goes in, as the kind declares (§ 3.8). For
  conda, read in conda 26.7.1's source and not run:
  - `--override-channels` sets aside their `channels` and
    `default_channels`;
  - `--no-default-packages` sets aside their `create_default_packages`, on a
    create from a lock too;
  - `--no-pin` sets aside their `pinned_packages`;
  - every channel is named by its full address,
    `https://conda.anaconda.org/<channel>`, which their `channel_alias`,
    `custom_channels` and `custom_multichannels` never re-route.
- **A setting that nothing sets aside refuses an install before any create**
  (`Refused` · `setting-refused`), naming the setting, the file the manager
  read it from, and what to change there: conda's
  `override_channels_enabled: false`; a `subdir` or `subdirs` forced in a
  file; a `migrated_channel_aliases` or `migrated_custom_channels`. Where
  they were read is the manager's own answer, the kind's `settings`. The
  manifest records which were found and set aside. The install script reads
  no setting: the control environment is made from `control.txt` by the
  kind's `create`, which sets the person's channels and packages aside as
  every create does, and `env bootstrap` refuses a setting nothing sets
  aside before any other create.
- **A conda removal and a create from a lock name the declared channels
  too.** Measured with conda 26.7.1: otherwise they check the terms of
  service of the `defaults` channels the manager's base configuration lists,
  which femkit never uses, and stop. femkit never accepts terms on the
  person's behalf.
- **pip's and npm's settings are set aside too.** The person, asked on
  2026-12-01 whether an environment ignores their own pip and npm settings as
  it ignores their conda ones: "Ignore both". The opt-in pip install runs
  with pip's own `--isolated` and `--no-cache-dir`, declared on its command in
  `programs.toml`. It reads no configuration file of the person's and no
  `PIP_*` variable, and keeps no cache (pip 26.2.2's source, read, not run).
  npm runs on femkit's own configuration and cache, with npm's own registry;
  the person's `~/.npmrc` and `npm_config_*` are never read.
- **mamba.** mamba 2.9.0 refuses `--no-default-packages`. Whether it honours
  a person's `create_default_packages`, whether it has a form that sets
  `pinned_packages` aside, and how it says where it read a setting are not
  measured. So a mamba install records no settings, and the lock and the
  `forbid` step show what a create brought.
- **Each component only in its own environment.** Nothing goes into the
  manager's `base`. femkit's own records stay in femkit's folders (§ 4.3).
- `conda env create -f` cannot keep the person's channels out: measured with
  conda 26.7, it adds them and ignores `nodefaults`. That is why the control
  environment is a package list for `create --file`. Whether a create's solve
  still differs under a setting no list above names, such as the solver
  chosen, is not measured; the saved lock fixes what a later create installs.

### 5.4 A run script: the person's activation

A run script the jobs domain writes ([`jobs.md`](jobs.md))
enters an environment the way the person enters any of the manager's, as
the record of the machine it runs on states it. The activation travels one
path, each step one writer:

1. `config.toml` holds the two keys ([`config.md`](config.md) § 3.1);
2. `job probe --write` copies them into the machine's record, its
   `settings` ([`jobs.md`](jobs.md) § 9.1);
3. `study prep` copies that record, `machine.toml`, into what it prepares
   for that machine; a machine, once set, never changes
   ([`jobs.md`](jobs.md));
4. the run script's entry lines are written from that copy, through
   `Manager.entry` (§ 3.8).

The run script runs the clean start as shell, then the preamble's lines,
then the activation of the environment by its name. One writer,
`manager.entering`, writes these lines for a run script, for bootstrap's
entry lines (§ 7.3), for the web server's child (§ 5.5), and for the line
that opens a stage's output; each place takes them through `Manager.entry`,
which refuses a form the kind lacks (§ 3.8).

- **`conda activate` or `mamba activate`.** The shell function exists once the
  manager's own hook for bash is evaluated. So the run script evaluates the
  kind's `activate.hook` first, from the manager the record names:
  `eval "$(conda shell.bash hook)"` for conda. It never evaluates a file
  guessed from where the manager lies, which on a cluster may be a module's
  wrapper. Where the manager is not there, the run script stops, naming it.
  The hook exports what activation needs (conda 26.7.1's `activate.py`, read,
  not run), so it needs nothing from outside the clean start. So the preamble
  holds only what this machine needs before the manager can be found, such as
  a `module load`, never the hook. Measured on the person's workstation,
  2026-12-08, with their settings (no preamble line, `conda activate`): in a
  shell holding only the system's `PATH`, `conda activate femkit` stops with
  `conda: command not found` (exit 127); after the hook, the same line enters
  `femkit`.
- **`source activate`.** The activate script is found on `PATH`, which after
  the clean start is the system's. So it works only where the preamble puts
  the manager's `bin` on `PATH`, as a cluster's module does. A run script
  whose preamble did not do so stops before it, saying that this is the
  cause.
- After the activation, the environment's own activation scripts and its
  declared thread and fixed variables set the run time. Nothing is removed
  after it. The run script then verifies, by the kind's `active` variable,
  that it entered the environment it was prepared for
  ([`jobs.md`](jobs.md)).
- An `activation.command` the named manager's kind has no form of is refused
  as § 3.8 says.

### 5.5 femkit's own process

femkit itself is no environment's work. The `femkit` command and the install
script's forward start it isolated (`python -I`): none of the person's Python
settings, no user site-packages, and never the folder it runs in on the
import path. It keeps the shell it is typed in, but for what `process.toml`'s
`femkit_sheds` names, library injection (`LD_PRELOAD`). So femkit sees the
machine it reads and probes as the person does: `PATH`, the loaded modules,
a scheduler's commands and the GPUs' tools. A machine whose scheduler
commands lie on no folder of that `PATH` states them to the probe
([`jobs.md`](jobs.md) § 9.2).

femkit starts one of its own Python programs on an environment's Python one
way: `dirs.femkit_argv`, the module run with `-P`, and `dirs.femkit_env`, the
clean start with the checkout alone as its `PYTHONPATH`. The web server's
supervisor runs so on the control environment's Python. Its child begins
from the same start, and must keep
the listening socket the supervisor hands it, and a manager's `run` closes
it: measured with conda 26.7.1, 2026-12-08, `conda run` gives its command no
inherited descriptor (`OSError`, `Errno 9`). So the child enters the web
environment as a run script does, by the lines `manager.entering` writes
from the person's activation (§ 5.4), then `exec`s the web environment's
Python as `dirs.femkit_argv` forms it, which keeps the descriptor: measured
the same day, `conda activate femkit-web && exec python …` after conda's hook
read the descriptor it was handed ([`web.md`](web.md) § 4).

## 6. Fingerprints and checks

### 6.1 Two fingerprints

`envs/fingerprints.py` makes both, each of its own content
([`framework.md`](framework.md) § 5.1).

| fingerprint | covers | when it differs from the record |
|---|---|---|
| **install** | the plain packages and `forbid`, with what the toolchain adds to the solve (§ 3.3); the sources; the builds; the channels; the Python minor, where it provides Python; `build.cuda_architectures`, where a build has `cuda_architectures = true`; and the manager kind. For an installed environment, the kind is the one its manifest records, so another manager named now leaves it as built. Never an opt-in record, nor a package a project declares | the environment is `outdated`: rebuild |
| **check** | the checks and agreements, the thread and fixed variables, and its MPI's launch line (§ 3.3; none where it runs on no MPI). A `command` check is held without its program's key, which names femkit's code. No file of femkit's: git keeps femkit's code (ADR 0036), so an edit to it, or a move of it, never leaves an environment `unchecked` | its results no longer count: `unchecked`, until validated |

`build.jobs`, and anything else that changes how fast and not what, is
outside both, as is every file of femkit's code. What an install proves rather than
builds from is outside both too: the toolchain's `tools`, `compilers` and
MPI wrappers, `provides` and `version`. A change to one of them is proven
by the next build.

| change | result |
|---|---|
| a pin in `packages.conda` or the toolchain's `packages`, a source's release or SHA-256, a CMake option; the Python minor `control.txt` names, for an environment with Python; any line of `control.txt`, for one that takes the control environment's packages | `outdated`: `install` removes and rebuilds |
| `build.cuda_architectures`, with a build compiled for CUDA | `outdated`; without one, nothing |
| a package a project declares | nothing: `install` delivers it as it stands |
| a check's tolerance, ranks or threads; the MPI's launch line | `unchecked`: `validate` only |
| `build.jobs` | nothing |

### 6.2 A check

A check runs one bounded calculation inside the environment, and states the
numbers it must produce. The runner, `femkit/envs/checks.py`, is generic, and
only readers know an engine.

```toml
[[checks]]
id = "hcurl-mpi"
kind = "command"
run = ["python", "programs/engines/ngsolve/checks/hcurl.py", "{work}", "{threads}"]   # its program by its key in programs.toml; distributes when ranks > 1
ranks = 2
threads = 1
read = "summary"                       # reader ID (§ 6.4)
expect = { relative_residual = { max = 1e-9 } }   # never the ranks or threads: the runner compares those
agree = "hcurl-field"                  # agreement group (§ 6.3)
timeout = 300                          # required: how long it may run, in seconds, its reason in a comment

[[checks]]
id = "amgx-gpu"
kind = "ctest"
build = "elmer"
test = "WinkelBmPoissonAMGX"
read = "elmer-solver-log"
expect = { reference_error = { max = 1e-5 }, amgx_solves = { min = 1 } }   # the device did the solves
agree = "winkel-poisson"
device = true
timeout = 600                          # the limit femkit kept for every check; not measured

[agreements.hcurl-field]
quantity = "field_l2_norm"
rtol = 1e-9
```

| kind | runs |
|---|---|
| `command` | `run`, started by the launch line of the MPI its environment runs on when `ranks > 1` (§ 3.3) |
| `ctest` | One named test from a build's test tree, found through CTest's own JSON listing (`programs.toml`'s `ctest-list`) and run by `programs.toml`'s `ctest`. Its working directory lies inside the build tree. The test starts its own ranks, and `ranks` states what its log must report. With `upstream_verdict = false`, the test's own pass or fail is set aside, and only `expect` and its agreement judge it: for a test whose stored reference does not hold for the pinned libraries, which the definition says |
| `pytest` | Named upstream test nodes, relative to the source tree, run from the deepest folder that holds them all. Plugin autoloading and the invocation's pytest options are off. The declared `plugins` load first (`-p`; e.g. `mpi4py.MPI`). Judged from their JUnit report |

Every check runs through the manager's `run` (§ 5.2), in a fresh `{work}`
folder under the validate's operation folder, with the environment's
`thread_variables` set to `threads` and its `fixed_variables` set. `run` may
use `{prefix}`, `{work}`, `{ranks}` and `{threads}`.

**What a check runs is an entry of `programs.toml`**, with its chain, as
every program femkit runs inside an environment is (§ 5.2): a `command`
check's program, keyed by its path and started by it, the `ctest` kind's
listing and its test's run, and the `pytest` kind's run. A check program
lies under `femkit/programs/`, an engine's in its `checks/`, and runs under
the programs layer's rule ([`framework.md`](framework.md) § 1). Its chain
is femkit's code, outside the check fingerprint (§ 6.1).

Every check states its `timeout`, in seconds, with its reason in a comment
beside it, as every other limit femkit keeps does (§ 4.1): no default stands
in for one. A check fails when it exits non-zero (except a `ctest` that sets
its upstream verdict aside), outlives its `timeout`, or its reader refuses
the output. Otherwise its quantities are judged.

### 6.3 What a check proves

- **The environment's own tools.** A check runs what the environment holds,
  its engine, its libraries or its tool, on a bounded calculation with a
  known answer, as the earlier tool's checks do. femkit's own stage programs
  are proven by the test tiers ([`testing.md`](testing.md) § 1), never by an
  environment's check (§ 3.6).
- **The run is the one asked for.** The runner compares the `ranks` and
  `threads` the reader reports with the check's own. A check on more than one
  rank or thread fails unless they are reported, and any reported must equal
  the check's ([`framework.md`](framework.md) § 4). `expect` never names them.
- Every `expect` entry is compared with the reader's quantities. A quantity
  the reader did not produce fails the check.
- **Agreement.** Checks that share an `agree` group must give the declared
  quantity within `rtol` of one another, for every pair. A list is compared
  element by element, relative to the larger of the two values. A group is
  judged when every member passed. A disagreement fails the group's
  `device = true` members when it has any, since the CPU path is the
  reference; otherwise it fails every member. When a member without
  `device = true` did not pass, the device members fail too: their reference
  is gone.
- **`device = true`** marks a check that uses a GPU. Its expectations must
  prove that the device did the work: data in device memory, and solves the
  GPU library counted. So a silent fallback to the CPU fails it, with the
  reason.

### 6.4 Readers

A reader turns one finished check's output into quantities, or refuses it
with the reason. It opens no file.

- The runner reads the files for it, through the core: those the check wrote
  in this run, in its `{work}` folder or a `ctest`'s working directory, that
  the reader asks for by name or pattern. Output older than a marker the
  runner writes into that folder at the start is not this run's.
- The runner gives it the check's ranks, threads and named tests, and the
  pinned `version`, with what it is a version of: the engine, or a tool
  environment's own name. A reader refuses output that reports another
  version.

| reader | owned by | reads |
|---|---|---|
| `summary` | the runner | `{work}/summary.json`, written by a check program for femkit: `quantities`, as finite numbers or lists of them, and the runtime `versions` it observed, whose entry for the engine, or the tool environment's name, must be the pinned version (`femkit/programs/summary.py`) |
| `junit` | the runner | the `pytest` kind's JUnit report: exactly the named tests, once each, none failed, errored or skipped |
| an engine's | its `readers.py`, as `READERS` ([`translation.md`](translation.md) § 11) | output femkit does not write, such as a solver's own test log. An environment may name only its engine's readers and the runner's |

### 6.5 `validate`, and the GPU qualification

Validation is execution ([`framework.md`](framework.md) § 4): it runs what
was asked, and asks nothing of the machine.

- `env validate NAME` runs the checks without `device = true`, each as a step
  of its own operation, then judges the agreement groups and writes
  `checks.json`. Every check runs, whatever the one before gave. Each ends
  `passed` or `failed`.
- `env validate NAME --gpu` runs the device checks and every check sharing an
  agreement group with one, and adds their results to the current CPU
  results. So it is refused while there are none (`unchecked`). It is
  refused on an environment with no device check, naming its GPU
  environment where its definition has a CUDA part. A GPU check run where
  no GPU is allocated runs anyway and fails, its reason saying the device
  was not there. Where a GPU is, is the machine record's
  ([`jobs.md`](jobs.md)); running a GPU validate there is below.
- Each validate replaces the outcomes of the checks it ran, and keeps the
  others recorded for the current check fingerprint. A device check kept from
  an earlier validate is judged again with its group.
- The environment is usable when every check without `device = true` passed
  (§ 2.1, rules 8–9). Device checks never make it unusable.
- **GPU qualification** is `none` when no device check is declared,
  `not-run` while one has no outcome, `passed` when every one passed, and
  `failed` otherwise. It is a summary, not a machine: it allows and refuses
  nothing. `passed` means what the device checks prove and no more. Both
  shipped ones are real-valued Poisson solves on one GPU, so it does not
  establish complex-valued electromagnetics, several GPUs, or production GPU
  use. Complex frequency-domain cases stay on the CPU until a CPU/GPU
  equivalence check for them passes.
- `validate` exits 1 unless the environment is then `ready`; `validate --gpu`
  unless it is also GPU-`passed`. Each failure is a finding, with one more
  for each check that caused it: its reason, with its log as the finding's
  file ([`core.md`](core.md) § 10).
- On a cluster, a validate that needs compute-node resources, such as
  `--gpu`, runs as a job. This is not built yet (plan § 4, M4).

## 7. Commands

### 7.1 `env`

| command | does |
|---|---|
| `env list` | Every environment: its definition, its name with the manager, its state and its GPU qualification. What the projects declare for it that `install` would deliver. For one with opt-in records, whether each opt-in item is in its prefix, and, where one is not, `env install NAME --with-dev-tools`. A folder of its name the manager does not list is said with the folder |
| `env install NAME… \| --all [--clean] [--with-dev-tools]` | §§ 2.2, 4 |
| `env validate NAME [--gpu]` | § 6.5 |
| `env clean NAME` | Remove the environment by its name, with its manifest and checks, and keep its lock, where its state's tasks hold `remove`. It is the install's own `remove` step, planned by the install's step builder and run through its one door, `run_step`: a removal ended by `SIGKILL` is `killed`, and its log is in the operation's folder |
| `env log NAME` | the last operation's steps and log paths |
| `env bootstrap` | § 7.3 |
| `doctor` | § 7.2 |

`env bootstrap`, `env install` and `env validate` read the shell they are
typed in: the manager it hands femkit, its `PATH` and its loaded modules
(§§ 5.5, 8.1). So they are offered on the command line alone, and the page
shows each as a command to copy ([`api.md`](api.md) § 2).

### 7.2 `doctor`

`doctor` gives one report, read from the same observations and action tables
as every other command, so it can never recommend what a state machine would
refuse. Each row has its state, what the state rests on, and, where something
is missing, the next command:

| row | ready when | otherwise |
|---|---|---|
| control environment | `current` (§ 2.4). The detail is the state's own sentence in its table, then where the link lies, from its record (§ 8.3) | `bash <checkout>/scripts/install-env.sh bootstrap`, by the script's absolute path, never with `--clean` |
| `config.toml` | found, loads, and states `activation.preamble` and `activation.command` | `config init`, which asks for each key unset |
| this machine's record | present, loads, and not `stale` ([`jobs.md`](jobs.md) § 9.3) | `job probe --write`; while an activation key is unset, the keys first |
| the generated files | every file `schema docs` writes is what femkit's definitions give now ([`definitions.md`](definitions.md) § 2.3) | how many differ, and `schema docs` |
| each default environment, and any other once installed | `ready`, and holding every package the projects declare for it | that state's allowed actions; for what it lacks, its `install` |
| an environment never installed and not a default | — | said as installed on request, with its `install`. Never counted |
| `<name> opt-in`, beside an installed environment with opt-in records | — | how many opt-in items are absent, each with its reason, and `env install NAME --with-dev-tools`. Never counted |

A row that cannot be observed is `unknown`, and its detail says why; the
report never stops short. While `config.toml` does not load, the record and
the environments are `unknown`. While no package manager is named, one
`environments` row says so, with the command that names one. A `FEMKIT_HOME`
that is not an absolute path is refused before any row
([`config.md`](config.md) § 2). A row of a machine's subject is named as its
table's `label` names it. `doctor` changes nothing. It exits 0 when every
counted row is ready, and 1 otherwise.

### 7.3 `env bootstrap`

Install time is when the person who knows the answers is there. Bootstrap
makes one plan, asks for one consent, then does six parts in order:

1. **`config init`**, with bootstrap's own copies of its options. Its
   questions ([`config.md`](config.md) § 3.2) come first. Every install reads
   `config.toml`, so if it is not written, nothing is installed. It also
   writes the three `*.toml.default` templates where they are absent or
   differ.
2. **The `femkit` command and its link** (§ 8.3), with `--bin`, bootstrap's
   own option, naming where the link goes. It is left alone only where the
   command holds exactly what this run writes, the manager this run was
   handed among it, and the record names this link, a link to it. Without a
   control environment it is refused (`Refused` · `control-absent`), with
   the step its state allows.
3. **Every default environment**, one install each, each planned against
   `config.toml` as bootstrap will write it. The plan shows each install's
   state and its tasks' sentences, and says now which installs will be
   refused, and why. A refused install is not started, and counts against the
   exit. A ready one is left alone, unless `--clean`. The installs do not
   depend on one another, so a failed one does not stop the next. With
   `--with-dev-tools`, every environment that declares opt-in records is
   installed too, with them (§ 3.7).
4. **This machine's record**, by `job probe --write`, after the installs. It
   is written when there is none, when it does not load, when it is stale
   against `config.toml` as bootstrap will write it, and when bootstrap
   installs any environment. The plan already shows what the probe could not
   measure, and each difference from the record. Where it keeps the record,
   the plan says so (info · `record-kept`), with the step the record table
   gives its state. While an activation key is unset, no record is written, and the
   plan says what each unset key blocks.
5. **The generated files**, by `schema docs`' plan within bootstrap's own:
   the format pages, the page's generated inputs and the install script's
   data, each where it differs from what femkit's definitions give now
   ([`definitions.md`](definitions.md) § 2.3). Git keeps none of them but
   the install script's data, so this part is what puts the others on a
   machine the install script sets up ([`framework.md`](framework.md)
   § 5). It runs on the control environment alone, and depends on no part
   before it.
6. **`doctor`** (§ 7.2).

- Before its plan, bootstrap is refused while no package manager is named,
  naming the install script, or the one named is of no kind femkit has
  (§ 8.1), and when `activation.command` has no form in the named manager's
  kind (§ 3.8).
- The outcome lists every part with its status (`done`, `failed`, `killed`,
  `refused`, `left alone`), the doctor report and one verdict. A part is
  `left alone` where the plan decided it has nothing to do: `config.toml`
  with nothing to add or write, a current `femkit` command, a ready environment,
  a kept record, a record not written while an activation key is unset, or
  generated files that are all current.
  The exit is 0 only when every part is done or left alone and `doctor`
  finds the machine ready.
- Where the `femkit` command is not on this shell's path — no link, or
  the link's folder not on `PATH` (§ 8.3) — it ends with the lines that
  enter the control environment the way the person enters any of the
  manager's environments, taken by `Manager.entry` (§ 5.4): the preamble,
  the activation of `femkit` by its name, and `femkit doctor`. While an
  activation key is unset, the lines name `config init`, which asks for it.
  Where `femkit` is on the path, it prints none: one way in, the command
  (the person, 2026-12-09).
- Its next step is `project demos`, or first, while `paths.projects` is
  unset, the step `settings.steps` gives for it, `config init`, which asks
  for it ([`config.md`](config.md) § 3.2). The demos are no part of bootstrap:
  the `projects` domain places them ([`projects.md`](projects.md) § 7).
  `env bootstrap`, in `jobs`, names that step from the projects domain's
  requests, which it may import, since `jobs` comes after `projects`
  ([`framework.md`](framework.md) § 1).

**On a cluster**, `bootstrap` and `install` run inside an interactive
allocation, not on a login node, whose limits kill large builds. Where the
process runs is read as the machine record reads it ([`jobs.md`](jobs.md)
§ 9.1). What each place says is its row of `femkit/data/where.toml`
([`definitions.md`](definitions.md) § 1); code never compares a place by its
name.

- Where the scheduler kind declares `interactive` ([`jobs.md`](jobs.md) § 7)
  and the process is in no job, bootstrap's plan warns before any install,
  naming that command, never a partition, and gives the same bootstrap to run
  inside the allocation as a step of its own.
- After a `killed` step (§ 2.3), the next step is the environment table's
  `install` row for the state it leaves. Then, on a login node, the finding
  names the allocation's command, or says to run inside a job; inside a
  scheduler job, it says to ask for more memory or lower `build.jobs`; on a
  workstation, to free memory or lower `build.jobs`.

## 8. The install script and the control environment

Two shell files are written by hand. `scripts/install-env.sh`, the install
script, is the one shell program that runs on its own. `femkit/data/launcher.sh`
is the template of the `femkit` command, which Python fills and writes
(§ 8.3). The install script exists because the control environment must
exist before Python can run. It sets up the frame and hands over, and each
piece lies where its job is done best. The person,
2026-12-08: "shell setup the framework, and let the best tool do the right
job"; and 2026-12-02: strings, logic and parsing in Python, the shell for
what is plain and hard in Python, such as processes. The person left the
split to this review, 2026-12-08: "i'm not going to read it through as you
are the experts to understand the advantage of shell script and python
script".

| piece | where | why |
|---|---|---|
| its own flags and usage; forwarding every other argument unchanged | the script | read before Python exists |
| finding the manager, and asking which (§ 8.1) | the script | no Python exists yet: file tests and the shell's own `type -P` |
| where the control environment lies: the row of the kind's plain `listing` whose first word is its name, its last word the prefix | the script | the manager's own answer, by its name; the plain table a shell reads, no JSON |
| the control state's first three rules (§ 2.4) | the script | judged before femkit's Python can be trusted to import: file tests and `sha256sum` |
| create and remove by the kind's commands; the stamp, written last; the yes before a rebuild; the line that recreates the environment if the create after a removal fails | the script | process work: Python cannot remove the environment it runs from |
| the `femkit` command and its link's record, carried across a removal | the script | both lie in the prefix the removal takes ([ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md)), and only the script is there on both sides of it. It copies the two files aside and back, whole, and writes neither: `envs/control.py` is their one writer |
| the control lock, held alone around a removal and the create after it | the script | `flock`, the kernel's own lock |
| starting femkit isolated, with the manager found (§ 5.5) | the script, by the flags and the entry `envs/control.py` holds, read from its data | the frame itself |
| what the script reads of femkit's declarations | `scripts/install-env-data.sh`, written by Python | the shell parses no TOML and no JSON: every rule and string stays in Python, which writes the result as plain assignments |
| the `femkit` command, its link, the link's record, `--bin`, the line that puts `<bin>` on the path | `envs/control.py`, a part `env bootstrap` composes (§ 8.3) | strings, paths, files and a record |
| the state's last two rules, and all five for `doctor` | `envs/control.py` (§ 2.4) | the same facts, read by Python once it runs |

**The script's data.** `scripts/install-env-data.sh` holds, as shell
assignments, all the script reads of femkit's declarations. This is the one
list of it; every other document points here:

- each manager kind, in the kinds' order: its name, its variable
  (`activate.executable`), the variable an active environment of it sets
  to its prefix (`activate.active`), the folder that marks an environment
  (`environment`), and the commands the script runs: `listing`, `create`,
  `channel`, `from_file` (how a create takes its packages from a list),
  `remove` and `channels_named`;
- the command group it forwards to, `env`, and the verbs that change
  environments: each `env` verb whose declared effect is not `reads`;
- the control environment's name (`naming.toml`), the paths of the two lists
  it is made from in the checkout, and the paths in its prefix the script
  tests or carries: `bin/python`, the stamp, the `femkit` command and the
  link's record (`envs/layout.py`, `envs/control.py`);
- how femkit is started on the control Python: its flags and its entry,
  `envs/control.py`'s `START_FLAGS` and `ENTRY`, which the `femkit` command
  is filled with too (§ 8.3);
- femkit's home rule (`home.toml`) and the control lock's name, for the
  lock's place;
- the line that lists the web servers running, `serve status`, as the
  command line writes it, which the script names when a running femkit
  holds the control lock (§ 8.2);
- the command line's own words for a refusal and the heading of its next
  steps, `refused`, `next` and `instead`, and for a question it cannot ask
  or that ends unanswered or declined, `no_terminal`, `no_answer` and
  `declined` (`commandline.toml`), so the script's refusals read as
  femkit's;
- the clean start's lines and what femkit's own process sheds, written by
  `envs/start.py`, their one writer (§§ 5.1, 5.5);
- the variable that hands femkit the manager.

`femkit schema docs` writes it from the declarations, beside the format
pages, by the same mechanism ([`framework.md`](framework.md) § 5). Unlike
them, it is kept in git, so a first install needs no Python. Nobody edits
it: it is derived, and the basic tier does not start while it is not what
the declarations give now ([`testing.md`](testing.md) § 2.1). The script reads nothing else of femkit's but
`channels.txt` and `control.txt`, plain lists.

It reads `--yes`/`-y`, `--clean`, `--dry-run` and `--help` for its own steps,
and forwards every argument unchanged. Every flag but these is Python's,
`--bin` among them (`env bootstrap`'s, § 8.3):
`bash scripts/install-env.sh <verb> --help` prints femkit's own help. Its
usage names its own four options, the verbs as examples and that line, and
never restates Python's.
`--dry-run` and `--help` change nothing, so each implies `--yes`, and
neither performs `--clean`'s removal.

### 8.1 Finding the manager

The script lists every manager in reach of a kind femkit has, in this order:

1. `FEMKIT_ENV_MANAGER`: a path, or a name looked up on `PATH`;
2. each kind's name on `PATH`. The manager loaded in this shell, by a
   cluster's module for instance, is the strongest sign of the one meant;
3. each kind's variable, `MAMBA_EXE` or `CONDA_EXE`, which an old
   `conda init` may have left;
4. the root above an active `CONDA_PREFIX`;
5. the usual install folders under `$HOME`, `/opt` and `/usr/local`, one
   list in the script, which is the only reader of it.

Within each, the kinds go in their declared `order` (§ 3.8). A new kind file
brings its name, its variable, the variable its active environment sets
(`activate.active`, which item 4 reads) and its place in the order.

A file reached two ways is listed once. A `FEMKIT_ENV_MANAGER` naming a
manager with no kind file is listed, with that reason, and never replaced
silently: a terminal asks, and `--yes` is refused. The first manager found
is proposed. For a verb that changes environments (`bootstrap`, `install`,
`validate`, `clean`), a terminal asks which to use, and Enter
takes the proposal; `--yes` takes it; other verbs take it and say so. The
earlier tool asks only before a create; § 1 says why femkit asks before
each of these four. It
asks even when it found only one: on a cluster, the one found may not be
the one meant, its module not loaded yet (the person, 2026-12-09: "user may
forgot to load modules on a HPC node"). With
none found, the script exits 2, listing what it found and where it looked,
and saying that on a cluster the manager's module is loaded first.

**How Python knows the manager.** The script hands Python the manager's full
path as `FEMKIT_ENV_MANAGER`; day to day, the `femkit` command does the same
(§ 8.3). Python's clean starts hold only the system's `PATH`, where a bare
name could find another manager or none. Python reads, in this order:

1. `FEMKIT_ENV_MANAGER`;
2. each kind's variable, in the kinds' `order`: the `MAMBA_EXE` or
   `CONDA_EXE` the manager's own shell hook sets, in a shell where the
   manager is initialised or the control environment is activated.

Python never searches. A command that needs the manager is refused only
when none of these is set (`Unstated` · `manager-unnamed`), or when the one
named is of no kind femkit has a file for (`UsageError` · `no-such-kind`).
Each names the install script's `list`, which lists every manager in reach
and runs femkit with the one it proposes.

### 8.2 What the script does in each state

The script finds the control environment's prefix in the manager's plain
listing, observes the first three rules of its state (§ 2.4), and acts:

| state | `bootstrap` | `bootstrap --clean` | any other verb |
|---|---|---|---|
| `absent` | create, then forward | create, then forward | refused: run `bootstrap` |
| `broken` | remove, create, then forward | remove, create, then forward | refused: run `bootstrap` |
| `outdated` | remove, create, then forward | remove, create, then forward | refused: run `bootstrap` |
| any other | forward | remove, create, then forward | forward |

- **Create** is the kind's `create` by the name, with `channel` for each line
  of `channels.txt` and the kind's `from_file` for `control.txt`, then
  the stamp, in the prefix the manager then lists. **Remove** is the kind's
  `remove`, with the channels where the kind names them there.
- **Where it lies.** The prefix is the last word of the one row of the
  kind's `listing` whose first word is the control environment's name: a row
  may carry a mark between the two, as conda marks the active environment's
  with `*`. Two such rows are refused, naming both, as Python refuses two
  prefixes named so (§ 3.1). The script's line for the control environment
  says the state it judged, or, where the first three rules pass, the
  prefix alone.
- **The lock.** The script holds the core's lock on the subject `control`,
  `<locks>/control.lock`, alone, with `flock -x -n`, only from before a
  removal until the create after it has written its stamp. It writes no line
  in the file. A create where nothing exists takes no lock. Every long-lived
  femkit process that runs from the control environment holds the lock
  shared, as a web server's supervisor does ([`web.md`](web.md) § 4). So the
  control environment is never removed under a femkit that runs from it. A
  hold the script cannot take is refused at once: a running femkit uses the
  control environment, such as the page's server, with the lock's file
  named, and `femkit serve status` to see the servers. Python's own refusals
  name each holder ([`core.md`](core.md) § 5).
- **The `femkit` command and the link's record** lie in the prefix
  (§ 8.3). The script copies both aside before a removal, and puts them back
  whole after the create. So a rebuilt control environment keeps its
  command, and the link still points to it.
- **Consent.** Before a verb that changes environments, the
  manager is confirmed on a terminal. A rebuild asks once more, and prints
  the command that recreates the environment, should the create after the
  removal fail. `--yes` answers both. Without a terminal and without `--yes`,
  the script refuses.
- **`--help` and `--dry-run`** never create or remove. On an `absent`,
  `broken` or `outdated` control environment, `bootstrap --help` prints the
  script's own usage and exits 0; another verb's `--help`, and `--dry-run`,
  are refused there, because making the environment would be the install
  that was not asked for.
- **The forward** never goes through `<manager> run`, which stands between
  Python and the terminal it asks on. It starts femkit as the `femkit`
  command starts it (§ 5.5), by the same flags and entry, read from its
  data, with `FEMKIT_ENV_MANAGER` set to the manager found. `bootstrap` is
  forwarded as `env bootstrap`.
- `--clean` is forwarded too, so `bootstrap --clean` also rebuilds every
  default environment. A GPU environment is rebuilt only by its own
  `env install NAME --clean`. No repair the script or `doctor` prints
  carries `--clean`. Only a line that repeats the person's own command does:
  after a failed control rebuild, with `--yes` too where there is no
  terminal to confirm on.
- Every line the script prints names it by its absolute path in the
  checkout, so it pastes from any folder. A line that repeats the person's
  own command gives it as typed, each argument quoted, so it pastes as it
  was typed. Its refusals are written in the command line's own words,
  `refused:` and `next -- instead:`, read from its data. Exit codes follow
  [`api.md`](api.md) § 4.3.

### 8.3 The `femkit` command and its link

Day to day, femkit runs as `femkit …`, in any shell and any folder, with
nothing activated. Every printed command uses that form
([`api.md`](api.md) § 4.4). `env bootstrap` writes the command and its link,
as a step of its plan, and so does no other verb. The part is
`envs/control.py`'s, beside the facts `doctor` reads: `linking` plans it,
`write_link` does it, and bootstrap composes it as one of its parts.

- **The launcher.** It writes `<prefix of femkit>/bin/femkit` from its one
  source, `femkit/data/launcher.sh`, filled by `envs/control.py`'s one
  function, `launcher_text`, with the checkout, the control Python, the
  manager this run was handed, the variable that hands it
  (`manager.VARIABLE`), the flags and the entry femkit is started by
  (`START_FLAGS` and `ENTRY`, the one home of both, which the install
  script's forward reads from its data), and the lines `femkit_sheds` gives
  (§ 5.5). `doctor` reads it back by the same function. The launcher hands
  femkit `FEMKIT_ENV_MANAGER` unless the shell sets it already, and runs
  `python -I <checkout>/femkit/__main__.py`. A launcher whose checkout is
  gone says so, and names the script to run from the checkout's new place.
  Bootstrap writes it again unless it holds exactly what this run writes, so
  a manager chosen anew in the install script reaches it.
- **Its quoting.** The checkout, the control Python and the manager may
  hold any character, so each is written as one single-quoted shell word,
  always quoted (`control.shell_word`). The command's text then has one
  shape whatever those paths are, and `doctor` holds a command to the one
  this checkout writes by that shape, the manager any one such word.
  Elsewhere, where nothing matches the text it writes, femkit quotes by
  `shlex.quote`, which leaves a plain word bare.
- **The link.** It links the launcher from `<bin>/femkit`, outside femkit's
  home. `<bin>` is the folder `env bootstrap --bin` names; else the folder of
  the link the record names; else `~/.local/bin` (`LINK_FOLDER`), a folder
  most shells put on the path once it exists. It makes `<bin>` where it is
  not there. It replaces only a link, or nothing; a file of the person's
  there is refused, naming it (`UsageError` · `not-a-link`), with the line
  that moves it aside, then bootstrap again.
- **The link's record.** The link is the account's, one per machine, as the
  control environment is ([ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md)).
  Its absolute path, one line, lies in
  `<prefix of femkit>/.femkit/control.link`, the one home of where the link
  lies, which every femkit home reads alike; one pair of functions in
  `envs/control.py` writes and reads it. Bootstrap rewrites it each time it
  writes the link, and removes an old link on a move only where it is still
  a link to the launcher. The install script carries it, with the command,
  across a rebuild of the control environment (§ 8.2). `doctor` reads it.
- Where `<bin>` is not on this shell's path, bootstrap says so (info ·
  `not-on-path`) and prints the one line that puts it there,
  `export PATH=<bin>:"$PATH"`, for the person's `~/.bashrc`, or points to
  the entry lines it ends with (§ 7.3). Nothing writes an activation of its
  own.
- Entering `femkit` by the person's activation (`conda activate femkit`)
  still works, and also puts `femkit` on the path.

## 9. What stays asymmetric, and why

Each difference below traces to something a tool actually does, not to how
the code grew.

- **conda and mamba.** The kinds differ where the managers differ, each
  measured (§ 3.8): mamba refuses `--no-default-packages` and channels on a
  removal, its `run` breaks with `--no-capture-output`, it states no names
  for its prefixes, and where it reads settings or runs hooks is not
  measured. So a mamba install records no settings, and an opt-in step with a
  hook is refused under it.
- **The control environment.** It must exist before Python, so it is made
  from two plain lists rather than a definition, a stamp stands in for the
  install fingerprint, and it has no checks. The script judges the first
  three rules of its state by file tests, before femkit's Python can be
  trusted (§§ 2.4, 8.2).
- **femkit's own process keeps the person's shell; every other starts
  clean.** femkit must see the machine as the person does to probe it. Work in
  an environment must not see it (§§ 5.1, 5.5).
- **A step enters by the manager's `run`; a run script by the person's
  activation.** femkit's steps run under femkit. A run script runs on its
  own, on whichever machine the job lands on, as that machine's record says
  a shell there enters an environment (§§ 5.2, 5.4).
- **The web server's child and the install script's forward avoid `run`.**
  The child needs its listening socket, which `run` closes, so it enters by
  the person's activation and `exec`s its Python. The forward needs the
  terminal, so it starts the control Python as the `femkit` command does
  (§§ 5.5, 8.2).
- **A project's conda packages enter the lock; its pip packages and opt-in
  items do not.** All are read off disk. A project's packages are part of
  what the environment is for its owner's work, so a create solves its
  conda packages with the rest; a pip package lies outside any solve.
  Opt-in items are a choice of this machine. None enters the install
  fingerprint (§§ 3.6, 3.7).

What is symmetric, and must stay so: every environment, an engine's or a
tool's, has the same machine, the same install steps, the same records and
the same door.

## 10. Where each part lives in the code

| part | module |
|---|---|
| the install script: finding the manager, the control environment's first three rules, its create, removal and lock, the forward (§§ 2.4, 8.1, 8.2) | `scripts/install-env.sh`, reading `scripts/install-env-data.sh` |
| the script's data, written from the declarations by `femkit schema docs` (§ 8) | `femkit/envs/control.py` (`script_data`), written by `femkit/reference.py` |
| the control environment's state for `doctor` (§ 2.4) | `femkit/envs/control.py` (`facts`, `machine`), over `femkit/data/states/control.toml` |
| the `femkit` command and its link: its one source and writer, how femkit is started, the default folder, the link's record, and bootstrap's part that writes them (§ 8.3) | `femkit/envs/control.py` (`launcher_text`, `START_FLAGS`, `ENTRY`, `LINK_FOLDER`, `link`, `linking`, `write_link`); `femkit/data/launcher.sh` |
| an environment's facts, rules, action table and opt-in presence (§ 2) | `femkit/envs/state.py`, over `femkit/data/states/environment.toml` |
| the install's steps, each task's step builder (`TASKS`), resume, `run_step`, the opt-in task's steps and hooks, the refused settings (§§ 2.3, 3.7, 4, 5.3) | `femkit/envs/install.py` |
| `env list`, `install`, `validate`, `clean`, `log` (§ 7.1), and their requests | `femkit/envs/operations.py`, `femkit/envs/requests.py` |
| fingerprints (§ 6.1) | `femkit/envs/fingerprints.py` |
| records and every path within a prefix (§ 4.3) | `femkit/envs/records.py`, `femkit/envs/layout.py` |
| the check runner (§ 6) | `femkit/envs/checks.py`; the runner's readers, `femkit/programs/summary.py` and `femkit/programs/junit.py`; check programs and engines' readers in `femkit/programs/engines/<engine>/`, each check's program an entry of `femkit/data/programs.toml`; the GPU helper NGSolve's GPU check uses, `femkit/programs/cuda.py` |
| the toolchain proof and its judgement, and the one reader of the launch line (§ 3.3) | `femkit/programs/toolchain.py`, `femkit/envs/toolchain.py` (`launch`) |
| the manager kind, the prefix the manager names so, a folder in its way, the person's settings, an environment's entry lines (§§ 3.1, 3.8, 5.3, 5.4) | `femkit/envs/manager.py` (`Manager.prefix`, `Manager.orphan`, `Manager.settings`, `Manager.entry`, over `entering` and `unusable`), over `femkit/data/managers/<kind>.toml` and `femkit/data/naming.toml` |
| the clean start and what femkit's own process sheds (§§ 5.1, 5.5) | `femkit/data/process.toml`, `femkit/envs/start.py`, the one writer of their lines, in the script's data too |
| a command inside an environment (§ 5.2) | `femkit/envs/inside.py`, over `femkit/data/programs.toml` |
| the definitions and their models (§ 3) | `femkit/definitions/models.py`, `femkit/definitions/catalogue.py` |
| what each place says after a killed step, and bootstrap's warning (§ 7.3) | `femkit/data/where.toml`, read by `catalogue.where`; the place from `femkit/config/probe.py` (`place`) |
| `doctor`, `env bootstrap` (§§ 7.2, 7.3); they read or write the machine record, which sits in `jobs`, above `envs` ([`framework.md`](framework.md) § 1) | `femkit/jobs/setup.py` |
