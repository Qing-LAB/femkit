# Environments — lifecycle, installer and install script

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the environment's state machine, the install's step machine,
the install records, the checks as far as they decide state, and
`scripts/install-env.sh` with the control environment's state machine

## The short version

| rule | § |
|---|---|
| There is **control**, which runs femkit, and one environment per engine definition, plus a `-cuda` one for a definition with a CUDA part (today `ngsolve`, `elmer`, `ngsolve-cuda`, `elmer-cuda`). There is one per tool definition (today `gmsh`, `model_prep`, `postprocess` and `web`). Each is an **ordinary named environment of the package manager**, `femkit` or `femkit-<name>`, kept where the manager keeps its environments. Its prefix is **the one the manager names so**, and is never formed | 1 |
| **Conda manages, the recipe decides.** Where an environment lies, the package cache, the list of environments and activation are the manager's. What goes into an environment is femkit's recipe alone. The person's settings that would change it are set aside by the manager's own flags, or refused before any create | 4.4 |
| Every process femkit starts for an environment **starts clean**, from the start `femkit/data/process.toml` declares. It **enters only through the manager's own `run` or activation**, by the environment's name. femkit's own Python, through the `femkit` command, runs isolated. It keeps the shell it is typed in, but for what that file's `femkit_sheds` names | 4.4 |
| An environment's state is **observed** from its lock, what the manager lists and names, its prefix and its records, by ten ordered rules. The earlier tool's presence states, `orphan`, `ghost` and `broken`, are among them. The first rule that matches is the state. Its operation log decides only what a resume may skip | 3, 4.2 |
| Each state allows a fixed set of actions. Anything else is refused before it starts, with the allowed commands | 3.3 |
| An install is a fixed sequence of steps, logged as events. A failed or interrupted install **resumes** from its last finished step | 4 |
| The **manifest** is written last. Until it exists, the environment is not installed | 4.3 |
| **Two fingerprints**: one of what was built, and one of what was checked, which covers the checks and the code that decides their verdicts. A changed check re-validates, and never rebuilds | 2 |
| CPU checks decide whether an environment is usable. GPU checks, run only when asked for, decide whether its GPU path is qualified | 5 |
| `scripts/install-env.sh` finds the manager and keeps the control environment `femkit` current. It links its `femkit` command from the folder its `--bin` names, `~/.local/bin` by default, and records where. That command hands femkit the manager the script found. The script forwards every verb to `python -m femkit env`, as that command starts femkit, and runs each of its own manager commands from the clean start | 7 |

### The picture

How a command reaches an environment, and what it leaves on disk:

```mermaid
flowchart LR
    subgraph shell["first time, or repair"]
        S["bash scripts/install-env.sh &lt;verb&gt;"]
    end
    subgraph daily["every day, in any shell"]
        A["femkit env &lt;verb&gt;, in any folder<br/>(~/.local/bin/femkit)"]
    end
    S -->|"finds the manager § 7.1<br/>keeps femkit current § 7.2<br/>writes its bin/femkit, links it § 7"| C["control environment femkit<br/>where the manager keeps it"]
    C -->|"&lt;prefix of femkit&gt;/bin/python -m femkit env &lt;verb&gt;"| F["femkit env operations § 6"]
    A -->|"&lt;prefix of femkit&gt;/bin/femkit"| F
    F -->|"observe § 3: the prefix the manager names"| E["engine and tool environments<br/>femkit-ngsolve, femkit-elmer, femkit-gmsh,<br/>femkit-model_prep, femkit-postprocess, femkit-web"]
    F -->|"install § 4 · validate § 5 · clean<br/>started clean, entered by name § 4.4"| E
    F -->|"events and step logs"| L["&lt;state&gt;/operations/env-&lt;name&gt;/&lt;time&gt;/"]
    F -->|"exact package lists"| K["&lt;locks&gt;/&lt;name&gt;/&lt;fingerprint&gt;.txt"]
    E -.->|"manifest.json, checks.json"| F
```

The three questions every command answers in this order:

| question | answered by | § |
|---|---|---|
| Can Python run at all? | the install script's control state | 7.2 |
| What state is each environment in? | the ten observation rules | 3.2 |
| What may this command do in that state? | the action table; anything else is refused with the allowed commands | 3.3 |

## 1. The environments

| environment | defined by | holds |
|---|---|---|
| `control` | `femkit/data/channels.txt`, `control.txt` | Python and the libraries the `femkit` command needs. The netCDF4 library is among them, to read every file of the one store, without xarray ([`models.md`](models.md) § 3). It holds no solver and no web server |
| `gmsh` | `femkit/data/environments/gmsh.toml`, a tool environment ([`definitions.md`](definitions.md) § 4.7) | Gmsh with its Python module, on the Python every environment shares. It also holds the packages the projects list for the scripts that run in it ([`models.md`](models.md) § 2). A person's geometry scripts and Gmsh's meshing run here ([`workflow.md`](workflow.md) § 2). It is a default, since every project's geometry runs here |
| `web` | `femkit/data/environments/web.toml`, a tool environment ([`definitions.md`](definitions.md) § 4.7) | Everything the web surface needs: the control environment's packages, by reference, with flask to serve the page and Node.js to build it ([`web.md`](web.md)). It is installed on request, `env install web`. It is never installed by `--all` or `bootstrap`, except by `bootstrap --with-dev-tools` (§ 6.2). It may also hold, opt-in, the test tooling the web tier's browser tests drive: Playwright, pytest-playwright and a headless chromium inside its prefix ([`testing.md`](testing.md) § 1). It takes these only with `--with-dev-tools` (§ 4.1) |
| `model_prep` | `femkit/data/environments/model_prep.toml`, a tool environment ([`definitions.md`](definitions.md) § 4.7) | numpy, scipy, the netCDF4 library and xarray, through which the one store writes, on the Python every environment shares. A project's `definitions.py` runs here, and nothing else, through femkit's program that writes their values ([`models.md`](models.md) § 3). It is a default |
| `postprocess` | `femkit/data/environments/postprocess.toml`, a tool environment ([`definitions.md`](definitions.md) § 4.7) | numpy, scipy, matplotlib, the netCDF4 library, xarray and meshio, on the Python every environment shares. It also holds the packages the projects list for the scripts that run in it ([`models.md`](models.md) § 2). Every observables part's `observe.py` runs here, through femkit's observe program ([`models.md`](models.md) §§ 5.2, 10.1). femkit declares, installs and validates it as it does every tool environment. It is a default |
| `ngsolve`, `elmer` | `femkit/data/environments/<name>.toml` | One engine, with everything it builds and runs with on CPUs, and nothing for analysing what it solved. Both are defaults |
| `ngsolve-cuda`, `elmer-cuda` | the same file's `[cuda]` part ([`definitions.md`](definitions.md) § 4.5) | The same engine with CUDA. Each is installed on request, never by `--all` or `bootstrap` |

**A project's own packages.** An environment with a table of its name in
the project file takes the packages the projects list there, less those
femkit's recipe holds ([`definitions.md`](definitions.md) § 4.7). Which
environments have one is [`models.md`](models.md) § 2. They are installed
as § 4.1 says.

**An engine environment's file** also holds, today, its engine's plan, its
`parser` and its input tables ([`definitions.md`](definitions.md) § 4.8;
[`models.md`](models.md) § 6.1). With the map (plan § 4, T, "The map"), these
move to the engine's `engine.toml` and its maps, and the environment's file
keeps `engine` and how the environment is installed
([`translation.md`](translation.md) § 3).

**Each is an ordinary named environment of the package manager.** The
manager kind's `create` makes it by its name, `<manager> create -n <name>`.
The manager decides where it lies: under its own `envs/`, or wherever the
person's configuration (`envs_dirs`) keeps environments. That is the
manager's business, never femkit's. Its name comes from one rule, declared in
`femkit/data/naming.toml` and read by the catalogue (`catalogue.managed`) and
by the install script. The control environment is `femkit`, and every other
is `femkit-<name>`: `femkit-elmer`, `femkit-ngsolve`, `femkit-gmsh`,
`femkit-model_prep`, `femkit-postprocess`, `femkit-web`, `femkit-elmer-cuda`.
So `conda env list` lists every one, and `conda activate femkit` enters the
control environment.

**Its prefix is the one the manager names so.** Some things need to know
where an environment lies: its records (§ 4.3), a build's paths, a check's
`{prefix}`. They take one of the prefixes that the manager kind's
`environments` query lists (`<manager> env list --json`,
[`definitions.md`](definitions.md) § 6): the one the manager itself names by
the environment's name. It is found this way:

- Where the kind declares where the manager states its own name for each
  listed prefix (`names`), that name decides. For conda this is
  `envs_details`: a prefix's name is its folder's name where it lies in one
  of conda's `envs_dirs`, and empty elsewhere.
- Where the manager states no name, it is a listed prefix in one of the
  folders where the manager keeps environments (its `envs_dirs` query),
  under the name there.

The answer is asked once per invocation (`manager.Manager.prefix`). Nothing
forms the prefix, as `<root>/envs/<name>` would. No listed path is taken
whose last step only happens to be the name: an environment made by its path
elsewhere is no femkit environment. Two prefixes the manager names so are
refused, naming both. Everything that enters an environment enters it by its
name, through the manager's own `run` or activation (§ 4.4). No command sets
`PATH` or library paths by hand, or derives a prefix from a binary's
location.

## 2. Fingerprints

| fingerprint | covers | when it changes |
|---|---|---|
| **install** | The environment's packages, sources and builds, as femkit declares them. It never covers a package a project declares: an environment that takes the projects' packages is installed with them beside its own, and a later install delivers a new one into it as it stands (§ 4.1; [`definitions.md`](definitions.md) § 4.7). It covers the channels (`channels.txt`) and, for an environment that provides Python, the Python minor (`control.txt`): every fact its create's constraints are made of. It covers `build.cuda_architectures` when a build has `cuda_architectures = true`. It covers the manager kind. For an installed environment, the kind is read as its manifest records the manager that built it, so another manager named now leaves it as built. An install records the kind of the manager that runs it | the environment is `outdated` and must be rebuilt |
| **check** | The environment's checks and agreements, its thread and fixed variables, and every file of the code that decides their verdicts. That code is the runner, `femkit/envs/checks.py`, which runs and judges them. It is also what each check runs: for `python -m <module>`, every file of that module's package, as the checkout holds it. And it is the module of each reader its checks name. Nothing else is covered: a file no check runs or reads, such as an engine's mesh converter, re-validates nothing | its check results no longer count, and it is `unchecked` until validated |

`build.jobs`, and anything else that changes how fast and not what, is
outside both.

```mermaid
flowchart LR
    subgraph install["install fingerprint"]
        direction TB
        i1["packages, the toolchain's with them:<br/>conda, pip, forbid"]
        i2["sources: URL, SHA-256, commit"]
        i3["builds: options, cuda_architectures, after"]
        i4["channels.txt, control.txt:<br/>channels, Python minor if it provides Python"]
        i5["build.cuda_architectures<br/>(only with a build compiled for CUDA)"]
        i6["manager kind"]
    end
    subgraph check["check fingerprint"]
        direction TB
        c1["checks, agreements"]
        c2["thread and fixed variables"]
        c3["what decides a verdict: the runner,<br/>each check program's package, each reader"]
    end
    install -->|"differs from the manifest"| O["outdated: rebuild"]
    check -->|"differs from checks.json"| U["unchecked: validate again"]
```

| change | install fp | check fp | result |
|---|---|---|---|
| a pin in `packages.conda` | ✓ | | `outdated` → `install` removes and rebuilds |
| a package a project under the projects root declares, added to an environment that takes the projects' packages ([`models.md`](models.md) § 2) | | | nothing: `install` delivers it into the prefix as it stands (§§ 3.3, 4.1) |
| a source's release or SHA-256 | ✓ | | `outdated` |
| a CMake option | ✓ | | `outdated` |
| `build.cuda_architectures` (env with a build compiled for CUDA) | ✓ | | `outdated` |
| `build.cuda_architectures` (env without one) | | | nothing |
| a check's tolerance, ranks or threads | | ✓ | `unchecked` → `validate` only |
| a file of a check program's package, or a reader a check names | | ✓ | `unchecked` |
| an engine's mesh converter, or any file no check runs or reads | | | nothing |
| whether a tool environment provides Python | ✓ | | `outdated` |
| `build.jobs` | | | nothing |

## 3. Environment state machine

The machine is data, `femkit/data/states/environment.toml`
([`core.md`](core.md) § 7). It holds the states, the rules below as
conditions over the facts `envs/state.py` gathers and names, and the action
table of § 3.3. The tables here say what it holds. Every environment has this
machine, an engine's or a tool's.

### 3.1 Facts

Every fact is read from disk, except what the manager lists and names, which
is asked once per invocation (§ 1). So observing starts the manager's
`environments` query, and no other process. Where its kind declares a `names`
query, that comes from the same answer. Where the manager names no
environment so, observing also starts its `envs_dirs` query. Observing needs
no network, and writes nothing. While no manager is named, it is refused,
naming the install script (§ 7.1).

It reads these definitions, and no others:

- the environments';
- the manager kinds;
- the naming rule (§ 1);
- the clean start every manager command begins from, and every scheduler
  kind, whose variables it passes (§ 4.4); each kind's readers are checked as
  the kinds load;
- for each install fingerprint, the control environment's package list and
  the channel order.

Of the settings, it reads `config.toml`, whose build settings the
fingerprint holds (§ 2). So a scheduler kind that does not load stops
`env list` and `doctor`'s environment rows. A definition of another kind that
does not load, such as a formulation, leaves every `env` command working.

It reads no project: a package a project declares changes no environment's
state. `install` reads what the projects declare. `env list` and `doctor`
read it beside the state, to say what is to be delivered (§§ 3.3, 4.1, 6;
[`definitions.md`](definitions.md) § 4.7).

| fact | read from |
|---|---|
| lock held | Another process holds the environment's subject lock alone ([`core.md`](core.md) § 5). The process holding it reads its own environment as not busy. A lock held shared, by a program using the environment as a running web server uses `web` ([`web.md`](web.md) § 4), leaves its state as it is. `install`, `clean` and `validate` need the lock alone, so they are refused while it is held, naming each user and the command that ends its use |
| listed | the manager lists a prefix it names by the environment's name (§ 1) |
| orphan | Where the manager lists none: a folder of the environment's name in one of the folders where the manager keeps environments by their names (`envs_dirs`). That is where its create would make the environment, and where its `run` and activation would find it |
| prefix | What is at the prefix it lists: nothing, a plain folder, or a manager environment. A manager environment holds the folder a manager kind marks each environment it makes with, its `environment` ([`definitions.md`](definitions.md) § 6): `conda-meta/` for conda and mamba alike |
| manifest | `<prefix>/.femkit/manifest.json`: missing, unreadable, or its install fingerprint |
| checks | `<prefix>/.femkit/checks.json`: missing, or its check fingerprint and outcomes |
| opt-in present | For an environment whose definition declares opt-in records, which of them are in the prefix (`opt_in_present`). A conda package is found by its record in `conda-meta/`, and a pip package by its `*.dist-info` in the prefix's `site-packages`, as the audit finds packages. A step is found by the file it `leaves` ([`definitions.md`](definitions.md) § 4.1). It is read beside the state, and never changes it (§ 4.1) |
| last install | The newest install's `events.jsonl` for this environment; a validate's log is no install's. It gives the install fingerprint, the finished steps, and how the install ended. It is read only to decide what a resume may skip (§ 4.2), and no rule below reads it |

### 3.2 Observation — the first rule that matches

| # | when | state | meaning |
|---|---|---|---|
| 1 | the lock is held | `busy` | another command is working on it |
| 2 | the manager lists no environment of its name, and a folder of its name lies where the manager keeps environments | `orphan` | A folder the manager does not list as an environment stands where it would be made. femkit never makes an environment over it, and never removes it |
| 3 | the manager lists no environment of its name | `absent` | not installed |
| 4 | the folder the manager lists is not there | `ghost` | the manager lists a folder that is gone |
| 5 | the folder the manager lists is not a manager environment | `broken` | a folder that is no environment, which femkit never installs into nor removes |
| 6 | no readable manifest | `incomplete` | an install started and did not finish |
| 7 | manifest's install fingerprint ≠ current | `outdated` | its definition or build configuration changed since it was built |
| 8 | no check results for the current check fingerprint, or none for some check without `device = true` | `unchecked` | It is installed, but its current CPU checks have not all run |
| 9 | a check without `device = true` did not pass | `failing` | It is installed, but a required check fails |
| 10 | otherwise | `ready` | usable |

An `outdated` environment is rebuilt, never patched. Its recipe changed: its
definition, the control environment's package list, or the build settings
its fingerprint holds (§ 2). So `install` removes it and builds it again from
its definition. It never installs into the old prefix only what is now
absent, as the earlier tool does. This is the person's decision, 2026-12-01:
"Rebuild" ([ADR 0026](../decisions/0026-environments-under-condas-management.md)).
The packages the projects add are the one thing delivered into an
environment as it stands (§ 4.1), since they change no recipe.

`orphan`, `ghost` and `broken` are the earlier tool's presence states: a
folder in the manager's way that it does not list, a listing with no folder,
and a listed folder that is no environment. With conda 26 the last two do
not arise, because conda lists only folders that hold `conda-meta/history`
(read in its `core/envs_manager.py`). They stand for a manager that lists
otherwise.

```mermaid
flowchart TD
    start(["observe NAME"]) --> r1{"lock held?"}
    r1 -->|yes| busy["busy"]
    r1 -->|no| r2{"the manager names<br/>a prefix so?"}
    r2 -->|no| r2b{"a folder of its name<br/>where it keeps them?"}
    r2b -->|yes| orphan["orphan"]
    r2b -->|no| absent["absent"]
    r2 -->|yes| r4{"the folder is there?"}
    r4 -->|no| ghost["ghost"]
    r4 -->|yes| r5{"conda-meta/?"}
    r5 -->|no| broken["broken"]
    r5 -->|yes| r6{"a readable manifest?"}
    r6 -->|no| incomplete["incomplete"]
    r6 -->|yes| r7{"manifest install fp<br/>= current?"}
    r7 -->|no| outdated["outdated"]
    r7 -->|yes| r8{"checks.json for the current<br/>check fp, every CPU<br/>check recorded?"}
    r8 -->|no| unchecked["unchecked"]
    r8 -->|yes| r9{"every check without<br/>device = true passed?"}
    r9 -->|no| failing["failing"]
    r9 -->|yes| ready["ready"]
```

The rules are ordered, so every combination of facts has exactly one state.
A `ready` or `failing` environment also reports its **GPU qualification**:
`none`, `not-run`, `passed` or `failed` (§ 5).

### 3.3 Actions

| state | `install` | `install --clean` | `validate` | `validate --gpu` | `clean` |
|---|---|---|---|---|---|
| `orphan` | refused: names the folder, to remove or move aside | refused, the same | refused | refused | refused, the same |
| `absent` | install | install, discarding the saved lock | refused | refused | nothing to do |
| `ghost` | refused: offers `install --clean` | install afresh, nothing removed first, discarding the saved lock | refused | refused | nothing to do |
| `broken` | refused: names the folder, to remove or move aside | refused, the same | refused | refused | refused, the same |
| `busy` | refused | refused | refused | refused | refused |
| `incomplete` | resume (§ 4.2) | remove, install | refused | refused | remove |
| `outdated` | remove, install | remove, install | refused | refused | remove |
| `unchecked` | validate, delivering first what the projects add that it lacks (§ 4.1) | remove, install | validate | refused | remove |
| `failing` | refused | remove, install | validate | validate the GPU checks | remove |
| `ready` | deliver what the projects add that it lacks (§ 4.1), else nothing to do | remove, install | validate | validate the GPU checks | remove |

`install` never decides on its own to discard a working build. In `failing`
it is refused, and offers `validate` and `install --clean`. Every refusal
prints the allowed commands from this table, with two exceptions:

- In `busy`, the refusal is the lock's `Busy` ([`core.md`](core.md) § 9),
  naming the command that holds the environment and what ends its hold
  (core.md § 5).
- In `orphan` and `broken`, the step is the folder's removal,
  `rm -rf <folder>`, with the folder named. femkit never runs it.

`install --all` applies `install` to every environment whose definition has
`default = true`.

What `install` does in a state is the environment table's own `[tasks]` and
`[does]` ([`core.md`](core.md) § 7):

- In `unchecked`, it validates.
- In `ready` and `unchecked`, where the projects under the projects root
  declare a package for it that its manifest does not record, it delivers
  that package into the prefix as it stands, then validates (§ 4.1). It
  never removes or rebuilds.
- With `--clean`, it discards the saved lock and builds, in `absent` and
  `ghost` too.
- In `incomplete`, it resumes from the steps the last attempt finished for
  the current fingerprint (§ 4.2).
- In `orphan` and `broken`, it does nothing.

What `clean` does in each installed state, `remove`, is in the same table. A
state's next-step row is never run as code. The table's guards keep a task
apart from one that already does it: a delivery validates, so `validate`
holds only where nothing is delivered.

**A task is the unit of what is done to one environment.** Its sentence is
the table's (`Machine.said`; [`core.md`](core.md) § 7). Each `{name}` in the
sentence is the environment's value: `name`, `managed` (its name with the
manager), `folder` (its prefix), or `checks` (how many CPU checks it has).
The sentence heads that environment's part of a plan and of its outcome:

- each environment's row of `env install`'s outcome and of its preview;
- after the environment's name, the heading its steps stand under, in the
  plan and as they run (`under`, [`api.md`](api.md) § 3);
- `env bootstrap`'s step for it (§ 6.2).

The steps the task is made of stand beneath it, and none names the
environment again (§ 4.1).

Which states allow the environment to be **used** is declared in the same
table. A stage, a check, `web build`, `serve` and the definitions use it. One
`envs` check refuses any other state with that state's own next steps, never
with an `env install` written by hand.

How the states move: an arrow is a command, or a change made outside femkit.
`busy` is any state while another command holds the lock. `clean` leads from
every installed state back to `absent`, and `install --clean` leads from
every installed state through a rebuild.

```mermaid
stateDiagram-v2
    [*] --> absent
    absent --> orphan : a folder of its name made outside femkit
    orphan --> absent : the person removes the folder
    ghost --> unchecked : install --clean reaches manifest
    broken --> absent : the person removes the folder
    absent --> incomplete : install, failed or interrupted
    absent --> unchecked : install reaches manifest
    incomplete --> incomplete : install resumes, fails again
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
    incomplete --> absent : clean
    outdated --> absent : clean
    unchecked --> absent : clean
    failing --> absent : clean
    ready --> absent : clean
```

`install` runs `validate` after `manifest` (§ 4.1). So one command normally
takes `absent` straight on to `ready` or `failing`. `unchecked` is what is
left when that validate did not run, or did not finish.

## 4. Install

### 4.1 Steps

`env install NAME --dry-run` prints these, with their exact commands:

| step | does | once per |
|---|---|---|
| `discard-lock` | with `--clean` only: delete the saved lock, so the constraints are solved again | environment |
| `remove` | Remove the prefix first, when it is replaced: `outdated`, `--clean`, or an `incomplete` one that cannot resume. It is also `env clean`'s one step (§ 6) | environment |
| `create` | Create the environment by its name (§ 1). It is made from the saved lock for the current install fingerprint if there is one, otherwise from the declared constraints. Every setting of the person's that would change what goes in is set aside. While a setting that nothing sets aside holds, a plan holding a create or a delivery is refused before it starts (§ 4.4). The manager decides where the prefix lies, and each later step asks it. A plan made before the environment exists shows that prefix as `<prefix of femkit-NAME>`, and each step runs with the one the manager then lists | environment |
| `deliver` | Install into the prefix, as it stands, the packages the projects under the projects root list under this environment's name that its manifest does not record. Only new packages are taken: none that femkit's recipe declares or pins for it, under any version ([`definitions.md`](definitions.md) § 4.7). They are installed by the manager kind's `install`, from the declared channels alone, with the person's settings set aside as a create sets them aside (§ 4.4). Then come `lock` and `manifest` again, recording them, and `validate`. The step never removes or creates. After a create from a saved lock, it installs every one they declare, since the lock may be older than they are | environment that takes the projects' packages ([`models.md`](models.md) § 2) |
| `lock` | Export the exact package list. Save it under `<locks>/<name>/<install fingerprint>.txt`, as `@EXPLICIT` and one package URL a line: the form every manager's `create --file` reads, without the manager's own header | environment |
| `forbid` | refuse if the lock contains a forbidden package family | environment |
| `toolchain` | Prove the toolchain inside the prefix before any source is fetched (§ 4.5). Every tool and compiler resolves inside it. A trivial program in each language its `compilers` names compiles, links and runs; for both shipped engines these are C, C++ and Fortran. When the toolchain names MPI wrappers, a program built with each runs on two ranks with `launch.mpi`. Each finding is said when the program ends: what was proven, then each problem | environment with builds |
| `fetch:<source>` | download the archive into the cache and verify its SHA-256 | source |
| `unpack:<source>` | unpack it into the prefix's source tree and write its version text | source |
| `configure:<build>` | Run CMake with the framework's and the declared options. Then require every declared option to be read by the project (absent from CMake's list of unused variables) and present in `CMakeCache.txt` | build, in `after` order |
| `compile:<build>` | build | build |
| `install:<build>` | install into the prefix | build |
| `audit` | Every `provides` executable and module is found **inside** the prefix. For an environment with builds, each of its toolchain's compiler variables resolves inside it. The modules and the compilers are found by the audit's program, `femkit/engines/audit.py`, run inside the prefix | environment |
| `manifest` | Run the environment's `version_command`, and require the version it states. Write the manifest (§ 4.3): the commit point | environment |
| `dev-tools` | With `--with-dev-tools` only: a declared task of the environment's table, run only where an opt-in item is absent. First `dev-tools-conda`, each opt-in conda package by the manager's own `install`. Then `dev-tools-pip`, each opt-in pip package by the environment's own pip. Then `dev-tools-step:<n>`, each opt-in step by its place in the definition, with its hook, each through the manager's own `run`. It runs before `manifest` (below; [`definitions.md`](definitions.md) § 4.1) | environment with opt-in records |
| `validate` | Run the CPU checks (§ 5) as their own operation, with its own event log, shown indented under this step. The step is done once every check has run, whatever its verdict | environment |

**Opt-in test tooling.** A record of an environment's definition that states
`opt_in` is test tooling a plain install leaves out
([`definitions.md`](definitions.md) § 4.1). Such a record is a conda
package, a pip package or a step. Today the only such records are the `web`
environment's: Playwright, pytest-playwright, and the step that puts chromium
inside the prefix. The web tier's browser tests drive them
([ADR 0030](../decisions/0030-developer-tools-opt-in.md)).

- **A declared task, before the manifest.** `dev-tools` is a task of the
  environment's table, `environment.toml`'s `[tasks]`. Three things guard
  it: the request's `--with-dev-tools`, the definition's opt-in records, and
  an opt-in item absent ([`core.md`](core.md) § 7). Absent means absent from
  the prefix the install leaves. Where the install makes the prefix anew,
  every opt-in item is absent. Otherwise, each opt-in item the prefix does
  not hold is absent, read off disk: a package by its record, a step by the
  file it `leaves`. The task then does three things, in order:
  1. It delivers each opt-in conda package missing, by the manager's own
     `install`, into the prefix as it stands, after the create and never in
     its solve. A project's packages are delivered the same way, but here
     the lock is not saved again, so the saved lock stays the plain
     install's ([`definitions.md`](definitions.md) § 4.1).
  2. It installs each opt-in pip package missing, by the environment's own
     pip, the program `pip` of `programs.toml`.
  3. It runs every opt-in step. Each runs whenever the task runs, since it
     runs a tool the packages provide, which the task may have just put down
     anew. The browser's step skips a browser already whole
     ([`definitions.md`](definitions.md) § 4.1). A step's hook is written
     first, where the manager kind says ([`definitions.md`](definitions.md)
     § 6), and the step runs with its hook's variables. Each runs through
     the manager's own `run`, from the clean start (§ 4.4), with the
     variables every step inside a prefix is handed: its temporary folder,
     pip's cache and npm's cache, each inside the prefix. These variables
     are declared once, in `process.toml`'s step variables, and never by a
     step.

  With nothing absent, the task does nothing. A step that leaves a hook,
  under a manager kind that declares no place for one, is refused before
  anything runs: `Refused` · `no-hooks`. The task runs after the audit and
  before `manifest`. `manifest` stays the commit point, and records nothing
  of the opt-in items: their presence is read off disk. The action table
  carries the flag. A `ready` environment asked `install --with-dev-tools`
  does the `dev-tools` task alone, as it stands, with nothing removed or
  created.
- **`env install --all --with-dev-tools`** takes the opt-in records of each
  environment it installs that declares some. It leaves every other as a
  plain install would, and its plan says so in one note, `no-opt-in`. The
  note names the environments it installs that declare none, and those that
  declare some, each with the command that takes them. It is never silent
  where no environment it installs declares any. Naming, with the flag, an
  environment whose definition declares no opt-in record is refused before
  anything runs, `UsageError` · `no-opt-in`, in the same words.
- **A plain install never takes them**, and neither does a rebuild
  (`outdated`, `--clean`) without the flag. The plan of every install that
  makes the prefix anew names the opt-in items it leaves out, and the flag
  that puts them back (`opt-in-left-out`).
- **Nothing needs elevated privilege**, and nothing reaches the person's
  home. The browser lies in the prefix's `share/ms-playwright`, and is
  removed with the environment.
- **Absent is a choice, never a defect.** Whether each opt-in item is in the
  prefix is a fact read off disk, as the audit reads it: § 3.1's
  `opt_in_present`. A conda package is read by its record in `conda-meta/`,
  a pip package by its `*.dist-info` in the prefix's `site-packages`, and a
  step's result by the file it `leaves`. The browser is read by Playwright's
  own mark of a whole download. `doctor` and `env list` say what is absent
  and how to add it (§ 6), and never count it against readiness. A test that
  needs an absent item skips, naming the command that puts it down
  ([`testing.md`](testing.md) § 1).

A failed check leaves the environment installed but not `ready`: the step
`validate` is done. The install exits 1 when an environment it finished is
not then `ready`, naming each check that failed.

The build steps, `configure`, `compile` and `install`, have no time limit. A
build takes as long as the machine needs, and femkit never cuts one off. Only
the quick steps (the toolchain check, the audit, the version command) and the
checks have one.

**Each task builds its steps by one function.** `envs/install.py`'s `TASKS`
is the one table that maps a task of § 3.3 to its function. No code decides
which task wins: the table's `[does]` and its guards decide that (§ 3.3).
The tasks build these steps:

- `discard` is `discard-lock`.
- `build`, `restart` and `rebuild` are `remove`, where there is a prefix,
  then `create` to `manifest`, then `validate`. The create is from the saved
  lock, unless `discard` is done too.
- `resume` is the same without `remove`. It leaves out each step the last
  attempt finished, but `toolchain` (§ 4.2).
- `deliver` is `deliver`, `lock`, `manifest`, then `validate`.
- `validate` is `validate`.
- `dev-tools` is its own steps (above).

An environment's plan is each task's steps, in the order its table's `[does]`
lists the tasks. The `dev-tools` task's steps are placed before the
`manifest`, where another task writes one. A step that is a task alone says
that task's sentence ([`core.md`](core.md) § 7), so a removal reads the same
wherever it is planned. Those steps are `discard-lock`, `validate`, and
`remove`, which is a build's first step and `env clean`'s one (§ 6). Each
other step says its own part, beneath its task's sentence (§ 3.3).

Which steps a plan holds, by state:

```mermaid
flowchart TD
    s(["env install NAME [--clean]"]) --> st{"state"}
    st -->|busy| refusedB["refused: another command holds it"]
    st -->|failing, no --clean| refusedF["refused: offers validate, install --clean"]
    st -->|"ready, no --clean, nothing lacking"| nothing["nothing to do"]
    st -->|"ready or unchecked, no --clean,<br/>a package the projects add lacking"| deliver["deliver<br/>(the manager's install)"] --> relock["lock"] --> remanifest["manifest"] --> val
    st -->|unchecked, no --clean| val["validate"]
    st -->|absent| create
    st -->|"incomplete, same fingerprint"| resume["skip every step already done<br/>(§ 4.2)"]
    st -->|"incomplete, other fingerprint;<br/>outdated"| remove
    st -->|"--clean"| discard["discard-lock"]
    discard -->|"prefix exists"| remove
    discard -->|absent| create
    remove --> create
    resume --> first["first unfinished step"]

    create["create<br/>(saved lock, else constraints)"] --> lock["lock"] --> forbid["forbid"]
    forbid --> tc["toolchain<br/>proven inside the prefix (§ 4.5)"] --> fetch["fetch:&lt;source&gt;<br/>one per source"] --> unpack["unpack:&lt;source&gt;<br/>outer folders first"]
    unpack --> cfg["configure:&lt;build&gt;"] --> comp["compile:&lt;build&gt;"] --> inst["install:&lt;build&gt;"]
    inst -->|"next build, in after order"| cfg
    inst -->|"last build"| audit["audit"] --> manifest["manifest<br/>(commit point)"] --> val
```

Every step's command is fixed by data, never by an engine's name:

| step | the command comes from | checked after |
|---|---|---|
| `remove`, `create`, `deliver`, `lock` | the manager kind file (`femkit/data/managers/<kind>.toml`) | — |
| `forbid` | `packages.forbid`. A family `f` matches a package named `f` or `f-…` | — |
| `fetch`, `unpack` | `[[sources]]`: URL, SHA-256, `into`, version text | the archive's SHA-256 |
| `configure` | framework options + `[[builds]].options`, run through `<manager> run -n <name>` | every declared option read by the project and in `CMakeCache.txt`, and the compilers inside the prefix |
| `compile`, `install` | `cmake --build` / `cmake --install`, `build.jobs` in parallel | — |
| `toolchain` | `[toolchain]`: its compilers, MPI wrappers and tools, and `launch.mpi` for the two-rank run | each tool and compiler inside the prefix, and each trivial program compiled, linked and run |
| `audit` | `provides`: executables and Python modules | Each is found inside the prefix. With builds, so is each variable `[toolchain].compilers` names |
| `manifest` | the environment's `version_command` ([`definitions.md`](definitions.md) § 4): the last line it prints, or what its engine's version reader reads where that output is irregular | The stated version equals `version`, and the manager's version reads. Otherwise the step fails, and its log says why |

### 4.2 Step machine and resume

Each step goes `pending → running → done`, or `→ failed`, or `→ killed`. A
step is `killed` when its command is ended by `SIGKILL` (§ 6.2), and that
counts as failed. An install stops at its first failed step; a validate runs
every check (§ 5). The operation log records each transition, with the
step's inputs.

`install` on an `incomplete` environment resumes when the last install had
the **current** install fingerprint and did not end done. A validate is no
install. Steps that logged `done` in that install, or in the unbroken run of
earlier unfinished installs with the same fingerprint, are skipped, and the
rest run. An install that ended done leaves nothing to resume: a prefix
broken after it is removed and installed again. When the fingerprint
differs, the leftover prefix is removed, and the install starts from
`create`. A crashed command and a failed step resume the same way. The
`toolchain` step is the one exception. It proves the machine the install runs
on, and a resume may run on another, such as a cluster's login node and then
an allocation's node. So it runs again on every resume.

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> running : step-start logged
    running --> done : step-end, outcome done
    running --> failed : step-end, outcome failed
    failed --> [*] : the operation stops, operation-end failed
    done --> [*] : the next step starts
```

An example: two attempts, then a resume.

| attempt | fingerprint | steps run | ends | the next `install` skips |
|---|---|---|---|---|
| 1 | `a1` | `create`, `lock`, `forbid` ✗ | failed at `forbid` | `create`, `lock` |
| 2 | `a1` | `forbid`, `toolchain`, `fetch:netgen` ✗ | failed at `fetch:netgen` | `create`, `lock`, `forbid` (`toolchain` runs again) |
| 3 | `a1` | `toolchain`, `fetch:netgen` … `manifest` | done | — |
| (instead) | `b2` | `remove`, `create`, … | the definition changed, so nothing is skipped | — |

One `env install` over several environments, as one operation:

```mermaid
sequenceDiagram
    actor P as person
    participant CLI as femkit
    participant Op as env.install
    participant D as disk
    P->>CLI: env install ngsolve elmer
    CLI->>Op: plan(request)
    Op->>D: observe each environment
    Op-->>CLI: plan: steps, and the basis (state, install fp, prefix) per environment
    CLI->>P: print the plan and ask, unless --yes. With --dry-run it stops here
    P->>CLI: yes
    CLI->>D: take the locks env-ngsolve, env-elmer
    CLI->>Op: apply(plan)
    Op->>D: observe every environment again
    alt any basis changed
        Op-->>CLI: PlanStale, exit 2, nothing touched
    else unchanged
        loop each environment in order
            Op->>D: run its steps, logged in operations/env-NAME/TIME/
        end
        Note over Op: the first failed environment stops the rest: "not reached"
        Op-->>CLI: outcome per environment, with its log
    end
    CLI->>P: result and the next commands
```

### 4.3 Records

| record | written | holds |
|---|---|---|
| lock | step `lock` | The exact package list, keyed by install fingerprint. It is saved again after a `deliver`, so it holds what a project added. It is kept after `clean`, so a later install reproduces it. `install --clean` discards it |
| manifest | step `manifest`, atomically, last | It holds the install fingerprint, the lock's hash, the manager kind and version, and the version its version command stated. It holds the packages the projects declare that it was created with, or that were delivered beside its own (`projects`, § 4.1). It holds which of the person's own settings its commands set aside, each with where the manager read it, and none where the kind declares no way to read them (`settings`, § 4.4). It holds the time |
| checks | each `validate`, atomically | The check fingerprint, and each check's outcome, quantities, reason and log path. The GPU qualification is derived from them (§ 5) |

Where every file lives, and what removes it:

| file | path | written by | removed by |
|---|---|---|---|
| prefix | where the manager keeps `femkit-<name>` (§ 1) | `create` | `remove`, `clean` |
| manifest | `<prefix>/.femkit/manifest.json` | `manifest` | with the prefix |
| checks | `<prefix>/.femkit/checks.json` | `validate` | with the prefix |
| proofs | `<prefix>/.femkit/proofs.json` | `formulation record` ([`models.md`](models.md) § 6.3; not built yet, plan § 4, T) | with the prefix |
| source tree | `<prefix>/.femkit/src/<source>/` | `unpack` | with the prefix |
| build tree | `<prefix>/.femkit/build/<build>/` | `configure`, `compile` | with the prefix |
| toolchain programs | `<prefix>/.femkit/toolchain/` | `toolchain`, emptied first each time | with the prefix |
| lock | `<locks>/<name>/<install fp>.txt` | `lock` | `discard-lock` (`install --clean`) only |
| downloaded archive | `<cache>/sources/<sha256>.tar.gz` | `fetch` | never by femkit; the cache may be emptied |
| event log | `<state>/operations/env-<name>/<time>/events.jsonl` | every install, validate, clean | never by femkit |
| step log | `<state>/operations/env-<name>/<time>/<step>.log` (`:` written as `-`) | each step | never by femkit |
| subject lock | `<locks>/env-<name>.lock` | held while a command acts | released on exit. A dead holder never counts |

```mermaid
flowchart LR
    subgraph pre["the prefix of femkit-&lt;name&gt;, where the manager keeps it"]
        cm["conda-meta/"]
        mf[".femkit/manifest.json"]
        ck[".femkit/checks.json"]
        src[".femkit/src/, .femkit/build/, .femkit/toolchain/"]
    end
    subgraph data["&lt;locks&gt; — kept"]
        lk["&lt;name&gt;/&lt;fp&gt;.txt"]
        sl["env-&lt;name&gt;.lock"]
    end
    subgraph cache["&lt;cache&gt; — may be emptied"]
        ar["sources/&lt;sha256&gt;.tar.gz"]
    end
    subgraph state["&lt;state&gt; — kept"]
        ev["operations/env-&lt;name&gt;/&lt;time&gt;/<br/>events.jsonl, &lt;step&gt;.log"]
    end
    mf -->|"rules 6–7"| st(("state"))
    ck -->|"rules 8–9"| st
    cm -->|"rule 5"| st
    sl -->|"rule 1"| st
    ev -->|"resume § 4.2"| plan(("install plan"))
    lk -->|"create from lock"| plan
```

### 4.4 Entering an environment: a clean start, then the manager's own way in

**One door.** Every process femkit starts for an environment begins the one
way. It begins from a **clean start**, declared once as data in
`femkit/data/process.toml` ([`definitions.md`](definitions.md) § 1). Its one
owner, `envs/start.py`, reads it: `begin` for a process femkit starts,
`clean` for the invocation's, and `lines` for the shell of a run script. The
process then enters the environment **only through the manager's own `run`
or activation, by the environment's name** (§ 1). `PATH` or a library path is
never set by hand.

The door covers these:

- the manager's own commands: a query, a create, a removal, a lock's export,
  a delivery;
- every command inside an environment: femkit's programs (the definitions'
  in `model_prep`, the toolchain proof, the audit, the probe's), the checks,
  a build's `configure`, `compile` and `install`, the version command, and
  `web build`'s `npm`;
- femkit's own Python programs on an environment's Python: the web server's
  supervisor on the control environment's, and its child on the web
  environment's ([`web.md`](web.md) § 4). Each begins from the clean start,
  with femkit's checkout alone as its import path: `dirs.femkit_env`, the
  door's one addition for femkit's own code (§ 7);
- the run scripts the jobs domain writes, which run the same start as shell
  before their preamble and their activation ([`jobs.md`](jobs.md) § 4,
  block 8). A stage's program, the person's `observe.py` and an output
  translator's script (with T) run in those.

femkit itself is no environment's work. The `femkit` command and the install
script's forward start it isolated: `-I`, none of the person's Python
settings, and no user site-packages. They keep the shell it is typed in, but
for what `process.toml`'s `femkit_sheds` names, which is library injection.
So femkit sees the machine it reads and probes as the person does: `PATH`,
the loaded modules, a scheduler's commands and the GPUs' tools (§ 7,
`envs/start.py`'s `own_lines`).

A command inside an environment goes through the door of the envs domain,
`envs/inside.py`. It resolves the manager and the environment's name, begins
the clean start with the program's declared extra variables, and holds any
fallback. Each femkit program is declared as data in
`femkit/data/programs.toml` ([`definitions.md`](definitions.md) § 1), with
its environment, its entry, its time limit and the variables it passes or
sets. Its documents are defined once, under `femkit/engines/`.

A femkit program that a stage's job runs is an entry of the same registry,
in the same shape. Such programs are the observe program, the generic check
of declared outputs, each engine's mesh converter and its parser, and, with
T, the translators' runner.

- Its entry states `path` where an operation's program states `module` or
  `command`. That one field says which it is.
- It is named by its path from `femkit/engines/`. The path rule admits
  `core/process.py` alone beside.
- The modules it runs with are listed once there. For one that runs the
  person's Python, its time limit is there alone. The monitor, marked
  `every_run`, and the two modules every such program has are declared there
  too ([`workflow.md`](workflow.md) § 2.1).
- Its environment, `postprocess` for the observe program, is its stage's
  alone, and is never declared in its entry
  ([`workflow.md`](workflow.md) § 2.1;
  [ADR 0027](../decisions/0027-the-translation.md) decision 8). It enters
  the environment as every stage does, by its run script
  ([`jobs.md`](jobs.md) § 4).

The web server's child alone runs on its environment's own `python`, with
the listening socket handed to it, and not through the manager's `run`.
Whether a manager's `run` keeps a socket open for its command is not
measured.

- **The clean start.** A process begins with only these variables:
  - the invocation's variables that `process.toml`'s pass list names;
  - what each scheduler kind adds: the variables a job of it sees
    (`passes`), and the shell functions it needs (`functions`, the module
    system's `module`), passed as bash passes an exported function;
  - and, of those, none that its remove list names.

  `PATH` is the system's own. Then come the variables the start sets. A step
  of an install run inside a prefix also gets `process.toml`'s step
  variables: its temporary folder, pip's cache and npm's cache, each inside
  the prefix, so removing the environment removes them. These are declared
  once for every such step: a build's `configure`, `compile` and `install`,
  the toolchain proof, the audit, the version command, and the `dev-tools`
  task's steps.

  The lists, and the reason for each entry, are `process.toml`'s alone, their
  one home. In kind, they are these:
  - **Passed:** the person's identity, home, locale, proxies and conda
    configuration. The XDG variables are among it, since conda looks for a
    configuration file of the person's under `$XDG_CONFIG_HOME` (conda
    26.7.1's `SEARCH_PATH`, read, not run). femkit's own variables pass too:
    its home, `FEMKIT_HOME`, so every program femkit starts writes into the
    home it was started with ([`config.md`](config.md) § 2); the manager the
    install script found, `FEMKIT_ENV_MANAGER`; and a job's own.
  - **Removed:** another active environment, a platform forced on the
    manager, its virtual packages overridden, and a package root an outside
    toolchain names. Every remove entry must be one a pass pattern would
    keep, or the file does not load.
  - **Not passed**, because no pattern passes it: everything else. That
    includes the outside Python, library injection, an outside compiler and
    its flags, and any shell function no scheduler kind declares.

  As shell, every exported variable the start does not keep is unset. Every
  exported function but those declared is no longer exported: the shell
  keeps it, so a preamble's `module` may call one, but no child inherits it.

  The start is a pass list, not a deny-list, because a deny-list would have
  to know every variable a build reads. Elmer's own CMake alone reads some
  forty-five `*_ROOT`/`*ROOT` package roots. CMake reads `CC`, `CXX`, `FC`,
  the `*FLAGS`, `CMAKE_PREFIX_PATH` and `<Package>_ROOT`. gcc reads `CPATH`
  and `LIBRARY_PATH`. The loader reads `LD_LIBRARY_PATH` for the test
  programs both builds run while configuring
  ([ADR 0006](../decisions/0006-toolchain-first.md)). The system `PATH` stays
  because the manager's own wrapper needs a shell. The toolchain check proves
  that every tool a build calls resolves inside the prefix.
- **Then the manager's own way in, and nothing filtered after it.** A
  command inside an environment runs through the manager kind's `run`, by
  the environment's name (`<manager> run -n femkit-elmer …`). A run script
  enters by the activation the machine's record states, by the name
  (`conda activate femkit-elmer`). The environment's activation scripts, and
  the variables its definition declares, its thread and fixed variables,
  then set the run time ([`jobs.md`](jobs.md) § 4). Nothing is removed after
  the activation.
  - The shell function `conda activate` exists once the manager's own hook
    for bash is evaluated. A run script evaluates the hook from the manager
    its target's record names, by the manager's way:
    `eval "$(<manager> shell.bash hook)"` for conda, the kind's
    `activate.hook`. It never evaluates a file guessed from where the manager
    lies. Where the manager is not there, the run script stops, naming it.
    The hook exports what `conda activate` needs (conda 26.7.1's
    `activate.py`, read, not run), so it needs nothing from outside the clean
    start.
  - The activate script, `source activate`, is found on `PATH`, which after
    the clean start is the system's. So it works only where the preamble puts
    the manager's `bin` on `PATH`, as a cluster's module does. A run script
    whose preamble did not do so stops before it, saying that this is the
    cause ([`jobs.md`](jobs.md) § 4, block 8).
  - `conda run` (`cli/main_run.py`) hands its command the variables it was
    given, with the environment's activation added.
- **Conda manages, the recipe decides**
  ([ADR 0026](../decisions/0026-environments-under-condas-management.md)).
  The person: "why can't we leave conda's management as is, and have our env
  fitting there? … as long as we strictly make sure all components are
  placed within its own env dir, whereever conda manages it … why would you
  take over what conda manages"; and, deciding it, "Conda manages, recipe
  decides".

  So the manager keeps everything it manages as the person set it up: where
  each environment lies, its package cache, its list of environments, and
  how a shell enters one. Every femkit environment is one that
  `conda env list` lists. femkit sets none of the manager's own variables,
  and the person's `.condarc` and conda variables reach it (the clean start
  passes them).

  What goes **into** an environment comes from femkit's recipe alone. Every
  command that solves or installs carries the manager's own flags that set
  aside each of the person's settings that would change what goes in, as its
  kind file declares ([`definitions.md`](definitions.md) § 6). Such commands
  are a create, a create from a saved lock, and a delivery. For conda, read
  in conda 26.7.1's source and not run, the flags are these:
  - `--override-channels` sets aside their `channels` and
    `default_channels`;
  - `--no-default-packages` sets aside their `create_default_packages`, on a
    create from a lock too, since conda adds them to any create otherwise;
  - `--no-pin` sets aside their `pinned_packages`;
  - every channel is named by its full address,
    `https://conda.anaconda.org/<channel>`, which their `channel_alias`,
    `custom_channels` and `custom_multichannels` never re-route.

  A platform forced by `CONDA_SUBDIR`, and virtual packages overridden by
  `CONDA_OVERRIDE_*`, never reach the manager: the clean start removes them.

  A setting that nothing sets aside refuses an install before any create
  (`Refused` · `setting-refused`). The refusal names the setting, the file the
  manager read it from, and what to change there. These settings are:
  - conda's `override_channels_enabled: false`, under which conda refuses
    `--override-channels`;
  - a `subdir` or `subdirs` forced in a file;
  - a `migrated_channel_aliases` or `migrated_custom_channels`, which
    re-route a channel named by its address.

  The install script refuses them too, before it makes the control
  environment (§ 7.3). Where the person's settings were read is the manager's
  own answer (`conda config --show-sources --json`, its kind's `settings`).
  The install's manifest records which settings were found and set aside
  (§ 4.3).

  mamba 2.9.0 refuses `--no-default-packages`. Three things are not measured
  for mamba: whether it honours a person's `create_default_packages`,
  whether it has a form that sets `pinned_packages` aside, and how it says
  where it read a setting. So a mamba install records none, and the lock and
  the `forbid` step show what a create brought.

  Each component is installed only into its own environment. Nothing goes
  into the manager's `base`. Nothing is installed with pip but an opt-in
  record of test tooling, by the environment's own pip, inside its prefix
  (§ 4.1). femkit's own records, its locks, manifests and logs, stay in
  femkit's folders (§ 4.3).

  **pip's and npm's settings of the person's are set aside too**, as conda's
  are. This is the person's decision, 2026-12-01: "Ignore both"
  ([ADR 0026](../decisions/0026-environments-under-condas-management.md)).
  - The opt-in install runs pip with its own `--isolated`, declared on its
    command in `programs.toml`. pip then reads no configuration file of the
    person's (`~/.config/pip/pip.conf`, `~/.pip/pip.conf`), and no `PIP_*`
    variable, which no clean start passes in any case. It reads only the
    machine's own configuration and the environment's. Since that also
    ignores the prefix's cache variable, pip runs with `--no-cache-dir` too.
    So pip keeps no cache, and never one in the person's home (pip 26.2.2's
    `configuration.py` and `cli/main.py`, read, not run).
  - npm runs on femkit's own configuration and cache, in femkit's cache, with
    npm's own registry, declared beside it (`programs.toml`). The person's
    `~/.npmrc` is never read, and no clean start passes their
    `npm_config_*` variables.

  A conda removal and a create from a saved lock name the declared channels
  too. Measured with conda 26.7.1: otherwise a removal checks the terms of
  service of the `defaults` channels the manager's base configuration lists,
  which are channels femkit never uses, and stops. femkit never accepts terms
  on the person's behalf. A mamba removal names no channels: mamba 2.9.0
  refuses channels on `env remove` (exit 109). Each kind file says which it
  does (`channels_named`, [`definitions.md`](definitions.md) § 6).

  Measured with conda 26.7: `conda env create -f` cannot keep the person's
  channels out; it adds them, and ignores `nodefaults`. That is why the
  control environment is a package list for `create --file`
  ([`definitions.md`](definitions.md) § 3). Whether a create's solve still
  differs under a setting that no list above names, such as the solver
  chosen, is not measured. The saved lock fixes what a later create
  installs.
- Every step that runs inside a prefix goes through the manager kind's
  `run`: `configure`, `compile`, `install`, the audit, the version command,
  and a check. Each kind's `run` is a form measured to start the command with
  the prefix's activation, and to pass on its exit status. mamba 2.9.0's
  `run`, given conda's `--no-capture-output`, writes `exec -- …` into its run
  script, which bash refuses, and the command never starts. So the mamba kind
  leaves that flag out (measured on mamba 1.5.9 and 2.9.0, by prefix; by
  name, not measured yet). Where a machine's `run` still cannot start a
  command, the step would enter through the kind's shell hook (its
  `activate`, § 6.2), and `job probe` would record
  `manager.run_enters = false` ([`jobs.md`](jobs.md) § 9.1). That fallback
  is not built yet (plan § 4, M1).

### 4.5 The toolchain and the host

An environment with builds is built in two stages: its toolchain, proven on
this machine, then the engine, with that toolchain only
([`definitions.md`](definitions.md) § 4.6;
[ADR 0006](../decisions/0006-toolchain-first.md)).

- **The proof** is the `toolchain` step (§ 4.1).
  `femkit/engines/toolchain.py` runs inside the prefix and measures where
  each tool and compiler resolves, and whether each trivial program compiles,
  links and runs. It reports one JSON object, and `envs/toolchain.py` judges
  it. A failure names the language and its first error line, such as "CPU
  ISA level is lower than required", and no source is fetched.
- **Why this is enough:** an environment is built on the machine that runs
  it. The workstation builds its own, and a cluster builds its own with
  `bootstrap` there. A job is a script that the machine's installed engine
  runs. So proving the toolchain where the build happens proves that the
  environment runs there.

## 5. Validate

Validation is execution ([`framework.md`](framework.md) § 4). The request is
`validate` or `validate --gpu`. It runs what was asked, and asks nothing of
the machine. A GPU check run where no GPU is allocated runs anyway and
fails, and its reason and log say the device was not there. So
`validate --gpu` belongs where a GPU is allocated. Where a GPU is, the
machine's record, is [`jobs.md`](jobs.md) § 9. Placing a GPU validate on it,
`job prepare`, is [`jobs.md`](jobs.md) § 3.

`env validate NAME` runs the checks without `device = true` through the
generic runner ([`definitions.md`](definitions.md) § 5), each as a step of
its own operation. Then it judges the agreement groups, and writes the check
results. Every check runs, whatever the one before it gave, so the record
covers them all. A check that fails is a finished step, and its verdict is in
the results. Each check ends `passed` or `failed`.

- `validate --gpu` runs the device checks, and every check sharing an
  agreement group with one, so each group is judged. It adds GPU results to
  the current CPU results, typically on a GPU node after a CPU validate
  elsewhere. So the action table refuses it while there are no CPU results
  (`unchecked`, § 3.3).
- `validate --gpu` on an environment that declares no GPU check is refused:
  there is nothing to run, and its qualification is `none`. On a CPU
  environment whose definition has a CUDA part, the refusal names its
  `-cuda` environment ([`definitions.md`](definitions.md) § 4.5).
- Each validate replaces the outcomes of the checks it ran, and keeps the
  others recorded for the current check fingerprint.
- The environment is usable when every check without `device = true` passed
  (§ 3.2 rules 8–9). Device checks never make it unusable.
- **GPU qualification** is one of four words:
  - `none` when no device check is declared;
  - `not-run` while some device check has no outcome;
  - `passed` when every one passed;
  - `failed` otherwise.

  It is a summary of the device checks' outcomes, not a machine of its own
  ([`core.md`](core.md) § 7). It allows and refuses nothing: what may be done
  is the environment's machine's (§ 3.3). `passed` means what the device
  checks prove, and no more. Both shipped ones are real-valued Poisson
  solves on one GPU. So it does not establish complex-valued
  electromagnetics, several GPUs, or production GPU use. Complex
  frequency-domain cases stay on the CPU until a CPU/GPU equivalence check
  for them passes.
- `validate` exits 1 unless the environment is then `ready`.
  `validate --gpu` exits 1 unless it is then `ready` and its GPU
  qualification is `passed`. Each failure is a finding, with one more finding
  for each check that caused it: its reason, with its log as the finding's
  file ([`core.md`](core.md) § 10). The CPU checks are the cause when the
  environment is not `ready`, and the device checks when the GPU fails.
- A device check kept from an earlier validate is judged again with its
  agreement group, so a reference that now fails fails it too
  ([`definitions.md`](definitions.md) § 5.2).
- A `command` check on several MPI ranks needs `launch.mpi`, since a `ctest`
  starts its own ranks. With it unset, `validate`, and an `install` that
  would validate, are refused before anything starts.

```mermaid
flowchart TD
    v(["env validate NAME [--gpu]"]) --> ask{"--gpu?"}
    ask -->|no| cpu["the checks without device = true"]
    ask -->|yes| dev["the device checks and<br/>their agreement partners"]
    cpu --> run["run each through the generic runner:<br/>passed / failed"]
    dev --> run
    run --> agree["judge agreement groups<br/>after their members"]
    agree --> rec["write checks.json: these outcomes,<br/>the others kept, current check fp"]
    rec --> s{"every CPU check passed?"}
    s -->|yes| ready["ready; GPU: none / not-run / passed / failed"]
    s -->|no| failing["failing"]
```

On a cluster, validation that needs compute-node resources runs as a job
([`jobs.md`](jobs.md)); `validate --gpu`, for one, needs a GPU node. The job
asks for the resources, and runs `env validate` there. This is not built yet
(plan § 4, M4).

## 6. Commands

| command | does |
|---|---|
| `env list` | Every environment, with its definition, its name with the manager, its state and its GPU qualification. It adds what the projects declare for it that `env install` would deliver (§ 4.1), said with that step. For an environment whose definition declares opt-in records, it says whether each opt-in item is in its prefix: a package, or a step by its words. Where one is not, it gives `env install NAME --with-dev-tools`. A folder of an environment's name that the manager does not list is said with the folder (§ 3) |
| `env install NAME… \| --all [--clean] [--with-dev-tools]` | § 3.3, § 4. `--with-dev-tools` also takes each named environment's opt-in test tooling (§ 4.1) |
| `env validate NAME [--gpu]` | § 5 |
| `env bootstrap [--clean] [--with-dev-tools]` + `config init`'s options | Set up this machine: `config init`, then every default environment installed, then this machine's record, then `doctor`, ending with `project demos` (§ 6.2). With `--clean`, the environments are rebuilt. With `--with-dev-tools`, every environment declaring opt-in records is installed too, with them |
| `doctor` | whether this machine is ready (§ 6.1) |
| `env clean NAME` | Remove the environment, by its name, with its manifest and checks, and keep its lock. It does so where its state's tasks hold `remove` (§ 3.3). It is the install's own `remove` step, planned by the install's step builder and run through its one door, `run_step`. So a removal ended by `SIGKILL` is `killed` (§ 4.2), and its log is in the operation's folder |
| `env log NAME` | the last operation's steps and log paths |

### 6.1 `doctor` — is this machine ready?

`doctor` gives one report, read from the same observations and action tables
as every other command, so it can never recommend what a state machine would
refuse. Each row has its state and, where something is missing, the next
command:

| subject | ready when | otherwise |
|---|---|---|
| control environment | `current` (§ 7.2): Python runs femkit from it, its `femkit` command there names this checkout, and the link the install script recorded links that command (§ 7). The row's detail says where the link lies, from the control environment's record (§ 7) | The step its state allows: `bash <checkout>/scripts/install-env.sh bootstrap`, naming the script by its absolute path. It never carries `--clean`, which also rebuilds every default environment |
| `config.toml` | found, loads, and states `activation.preamble` and `activation.command` ([`config.md`](config.md) § 3.1) | `config init`, which asks for each key unset. When it does not load, its state names each problem |
| this machine's record | present, loads, and not `stale` ([`jobs.md`](jobs.md) § 9.3) | `job probe --write`. While either activation key is unset, the keys are stated first, since the probe is refused until then |
| each default engine environment, and any other once installed | `ready` (§ 3.2), and holding every package the projects declare for it: the one answer of what it lacks (§ 4.1). A CUDA environment never installed is not counted | That state's allowed actions (§ 3.3). For what it lacks, its `install`, which delivers it |

An installed environment whose definition declares opt-in records has an
`opt-in` row beside its own, `<name> opt-in`. The row says how many of its
opt-in items are not in its prefix: its packages, and its steps by the file
each `leaves` (§ 4.1). It names each with its reason, a step by its words,
and gives `env install NAME --with-dev-tools` to add them. The row is never
counted against the machine's readiness (its `counted` is false). An
environment not installed has no such row: its own row says so.

Each row's state is its machine's. What the state rests on is its detail
beside it: which keys are unset, what drifted, whose checkout the `femkit`
command runs. A row that cannot be observed is `unknown`, and its detail says
why; the report never stops short. A `FEMKIT_HOME` that is not an absolute
path ([`config.md`](config.md) § 2) is refused before any row, as it is for
every command that reads the home, since no row could say where anything is.
While `config.toml` does not load, the record and the engine environments
are `unknown`. While no package manager is named, one `environments` row
says so, with the command that names one. A row of a machine's subject is
named as its table names it, `label`: the control environment, this
machine's record, the environments ([`core.md`](core.md) § 7). The row of
`config.toml` is named by its file, and an opt-in row by its environment.

It changes nothing. It exits 0 when every row is ready, and 1 otherwise, so a
script can ask. It is the last step of `env bootstrap` (§ 6.2).

### 6.2 `env bootstrap` — set up this machine

Install time is when the person who knows the answers is there. Bootstrap
makes one plan and asks for one consent. Then it does four parts, in order:

1. **`config init`**, with bootstrap's own copies of its options. Its
   questions ([`config.md`](config.md) § 3.2) are asked first. Every install
   reads `config.toml`, so if it is not written, nothing is installed. It
   writes the three templates where one is absent or differs from what the
   checkout gives: the settings file's, femkit's theme, and the colour-blind
   preset, as `<config>/*.toml.default`. femkit never reads these files; they
   are for the person to copy. Each is reported `created`, `kept` or
   `rewritten` ([`config.md`](config.md) §§ 3.2, 3.3). So every bootstrap,
   the first and each after femkit is updated, leaves them as the checkout
   declares them.
2. **Every default environment**, one install each. Each is planned against
   `config.toml` as bootstrap will write it. So the plan already shows each
   install: its state, then what it does there in its tasks' sentences
   (§ 3.3), and its number of steps (`env install NAME --dry-run` lists
   them). It also says now which installs will be refused, and why: an
   environment with MPI while `launch.mpi` is unset, for instance. A refused
   install is not started, and counts against the exit. A ready one is left
   alone, unless `--clean`. The installs do not depend on one another, so a
   failed one does not stop the next.
3. **This machine's record**, written by `job probe --write` after the
   installs, so its environments are the ones now here. It is written in
   four cases:
   - when there is none;
   - when it does not load;
   - when it is stale against `config.toml` as bootstrap will write it
     (`jobs.md` § 9.3);
   - when bootstrap installs any environment.

   In the first three cases, writing it is the step the record's state
   allows. A current record is kept only when nothing is installed; otherwise
   `job probe --write` measures it again. The plan measures it already. So,
   before the one consent, the plan shows what the probe could not measure
   and why, and each difference from the record there (`jobs.md` § 9.2), or
   the probe's refusal. The outcome shows those of the measurement written,
   after the installs. While `activation.preamble` or `activation.command`
   stays unset, no record is written, and the plan says so: what each unset
   key blocks, as `config init` says it ([`config.md`](config.md) § 3.1).
4. **`doctor`** (§ 6.1).

The demos are no part of bootstrap. `env bootstrap`, in `jobs`, lies below
the `projects` domain that places them ([`framework.md`](framework.md) § 1).
So its outcome ends with `project demos` as its next step. That command's own
plan places the missing demos, and replaces those out of date, on the
person's yes ([`projects.md`](projects.md) § 7). The step reaches bootstrap by
the registry's one hand-down to the jobs domain ([`api.md`](api.md) § 6). The
`projects` domain declares it as the `setup` of its `HANDS`, the one shape
(`jobs.makers.HandDown`) that every module handing the jobs domain something
fills. The registry hands it down at femkit's start, by the one
`jobs.makers.provide`: no import, no file of its own, and no new hook.
Bootstrap's own outcome says whether the step is ready to be taken. Where
`paths.projects` is still unset in the `config.toml` bootstrap wrote, its
next steps are `config set paths.projects`, then `project demos`.

With `--with-dev-tools`, part 2 also installs every environment whose
definition declares opt-in records, each with them. `web` is among them,
which bootstrap otherwise never installs. Part 2 also takes them into an
environment already there (§ 4.1). Without the flag, bootstrap installs no
opt-in record. The install script forwards the flag as it forwards every
argument of Python's:
`bash scripts/install-env.sh bootstrap --with-dev-tools`.

An `activation.command` that the named manager's kind has no form of is
refused before anything runs, naming the kind's forms. The entry lines below,
and every run script on this machine, enter an environment by it.

The outcome lists every part with its status (`done`, `failed`, `killed`,
`refused`, `left alone`), the doctor report, and one verdict. The exit is 0
only when every part is done and `doctor` finds the machine ready.

Bootstrap ends with the lines that enter femkit's control environment, the
way a person enters any of the manager's environments. A new shell does not
need them, since `femkit` is on its path (§ 7). The lines are the preamble,
the activation the person stated (`activation.command`,
[`config.md`](config.md) § 3.1) of `femkit` by its name, and `femkit doctor`.
`source activate` is one line, `source activate femkit`. `conda activate` or
`mamba activate` comes after the manager's own hook for bash, evaluated
first: `eval "$(<manager> shell.bash hook)"`, the kind's `activate.hook`,
from the manager this machine names. While `activation.command` is unset,
the activation line says so, and names `config init --activation`. While no
package manager is named, bootstrap is refused before its plan, naming the
install script: no environment can be found or made but by the manager
(§§ 1, 7.1).

On a cluster, `bootstrap` and `install` run inside an interactive
allocation, not on a login node, whose limits kill large builds. When the
machine's scheduler kind declares `interactive` ([`jobs.md`](jobs.md) § 7)
and the process is in no job (the kind's job-ID variable is unset),
bootstrap's plan warns before any install. The warning names that command,
never a partition. As a step of its own, the plan gives the same bootstrap to
run inside the allocation.

A step whose own command ends by `SIGKILL` (exit `-9`, or `137` as a shell
reports it) is `killed`. Its next step is the environment table's `install`
row for the state the killed step leaves ([`core.md`](core.md) § 7), never a
command written by hand. Where the process runs is read as the machine
record reads it ([`jobs.md`](jobs.md) § 9.1). What each place says is its row
of `femkit/data/where.toml` ([`definitions.md`](definitions.md) § 1); code
never compares a place by its name. A place's row says what to do after a
killed step there. At a place whose row names an allocation, where the
scheduler kind declares `interactive`, it says what to do instead: that
command, as a step before the install again. It also gives bootstrap's
warning before any install. So:

- on a login node, the finding names the same command, or, for a kind that
  declares none, says to run inside a job;
- inside a scheduler job, it says to ask the allocation for more memory, or
  to lower `build.jobs`;
- on a workstation, it says to free memory, or to lower `build.jobs`.

A compiler killed under the build tool makes the build tool exit with its own
code. That step is `killed` too when its log holds the line its compiler
driver prints for it, and the same finding follows. The lines, each as
measured there, are these:

- GCC's `… fatal error: Killed signal terminated program f951`, on a
  cluster's login node;
- NVCC's `nvcc error : 'cudafe++' died due to signal 9 (Kill signal)`, in a
  cluster allocation.

A compiler that says it in other words leaves its step `failed`, and the
warning before the installs is what covers it.

## 7. The install script and the control environment

`scripts/install-env.sh` is the one shell program. It exists because the
control environment must exist before Python can run, and it does only
this:

1. It finds the package manager (§ 7.1), and asks the person to confirm it
   (`--yes` skips the question).
2. It makes sure the control environment, the manager's environment
   `femkit`, exists and is current (§ 7.2, § 7.3), and that `femkit` is on
   the path.
3. It forwards its arguments verbatim to the control environment's own
   `python -m femkit env …`.

The script reads `--yes`/`-y`, `--clean`, `--dry-run` and `--help` for its
own steps, and forwards every argument unchanged. Every other flag is
Python's: `bash scripts/install-env.sh <verb> --help` prints femkit's own
help, `--with-dev-tools` among the flags, forwarded as it stands (§ 4.1). One
option is the script's alone, and is never forwarded: `--bin DIR`, the folder
of the `femkit` link (below). It is not a variable femkit reads. The script's
own usage lists it beside its other own flags.

**A plan is not a change.** `--dry-run` and `--help` change nothing, so each
implies `--yes`: no question stops a pipe asking what the script would do.
Neither performs `--clean`'s removal. The manager found is still said.

The script reads femkit's home by the one rule `femkit/data/home.toml`
declares, the file `core/dirs.py` reads ([`config.md`](config.md) § 2). By
that rule, `FEMKIT_HOME` set empty counts as unset, `~` is expanded, a
relative path is refused, and unset means the default. The script needs the
home for the place it uses before Python runs: the control environment's
lock in `<locks>` (§ 7.3).

**`femkit` in every shell.** Day to day, femkit runs as `femkit …`, in any
shell and any folder, with nothing activated. Every printed command uses
that form ([`api.md`](api.md) § 4.4).

**The launcher and its link.** `femkit` is a launcher that the script writes
into the control environment, `<prefix of femkit>/bin/femkit`, each time it
runs. The script links it from `<bin>/femkit`, outside femkit's home
([`config.md`](config.md) § 2). `<bin>` is chosen in this order:

1. the folder `--bin` names;
2. else the folder the script linked in last;
3. else `--bin`'s default, `~/.local/bin`.

The script declares that default with the option itself, in its usage. The
link is the script's, so its default is too, and never the home's rule.
`~/.local/bin` is a folder most shells put on the path once it exists, and
the script makes `<bin>` where it is not there.

The link is the account's, one per machine, as the control environment is.
The script records the link's absolute path beside the launcher, in the
control environment's prefix: `<prefix of femkit>/.femkit/control.link`.

- It rewrites the record on every run that writes the link.
- It reads the old record before a rebuild removes the prefix, so a rebuilt
  control environment is linked where it was.
- A `--bin` naming another folder moves the link. The old link is removed
  only where it is still a link to the launcher.

That record is the one home of where the link lies, and this section is the
one place that says so; every other document links here. `doctor` reads the
record to observe and report the link (§§ 6.1, 7.2). Every home sees the
same record, and no variable of femkit's names the folder. The record is one
line, the link's absolute path, written as Python writes a path (§ 7.2).

Where `<bin>` is not on this shell's path, bootstrap prints the one line that
puts it there, `export PATH=<bin>:"$PATH"`, for the person's `~/.bashrc`. Or
it points to the lines `env bootstrap` ends with, which enter the control
environment by the activation the person stated (§ 6.2). The script writes no
activation of its own: the one writer of an environment's entry lines is
`manager.entering` ([`framework.md`](framework.md) § 5).

**What the launcher does.** The launcher is a bash script made from its one
source, `femkit/data/launcher.sh`. It starts femkit's control Python as
femkit's own process starts (§ 4.4), which is no environment's work:

- It keeps the shell it is typed in: its `PATH`, the loaded modules, a
  scheduler's commands. It sheds only what `process.toml`'s `femkit_sheds`
  names, library injection. The script writes these lines into it from
  `process.toml`. They are the very lines `envs/start.py`'s `own_lines`
  writes, which doctor fills the launcher with to read it back. So femkit
  sees the machine it reads and probes as the person does, while every
  process femkit starts for an environment begins from the clean start.
- It hands femkit's own process the manager the install script found, as
  `FEMKIT_ENV_MANAGER`, by its full path, unless the shell sets that
  variable already (§ 7.1). So a shell where the manager's hook is not loaded
  still works.
- It runs the control environment's own Python on femkit, from the checkout
  the script ran from: `python -I <checkout>/femkit/__main__.py`. It is
  isolated: no user site-packages, and never the folder it runs in on
  Python's import path, so no file of the person's stands in for a module
  femkit imports. `femkit/__main__.py`, run by its path, puts its own
  checkout on femkit's import path.

`conda activate femkit`, the way into any of the manager's environments,
still works, and also puts `femkit` on the path.

femkit starts one of its own Python programs one way, on whichever
environment's Python: the web server's supervisor and its child
([`web.md`](web.md) § 4), or a check program inside a prefix (§ 4.4). That
way is `dirs.femkit_argv`, the module run with `-P`, and `dirs.femkit_env`,
the clean start with the checkout alone as its `PYTHONPATH`, the door's one
addition for femkit's own code.

Whether the launcher is there, names this checkout, and is linked is a fact
of the control environment's state (§ 7.2). A launcher whose checkout is
gone says so, and names the script to run from the checkout's new place.

The control process itself reads, in the shell it was typed in, what it
finds on `PATH`: a scheduler's commands for `job probe`, and the GPU query.
It reads there too the loaded modules `config init` shows beside its
question. It sees them as the person sees them. A machine whose scheduler
commands lie on no folder of that `PATH` states them to the probe
(`--set scheduler.commands.submit=PATH`, [`jobs.md`](jobs.md) § 9.2).

### 7.1 Finding the manager

The script lists every manager in reach, in this order:

1. `FEMKIT_ENV_MANAGER`: a path, or a name looked up on `PATH`;
2. `conda`, `mamba`, `micromamba` on `PATH`. The manager loaded in this
   shell, by a cluster's module for instance, is the strongest sign of the
   one meant;
3. `MAMBA_EXE` / `CONDA_EXE`, which an old `conda init` may have left
   behind;
4. the root above an active `CONDA_PREFIX`;
5. the usual install roots under `$HOME` and `/opt`.

A file reached two ways is listed once. Only a manager with a kind file in
`femkit/data/managers/` can be driven. The others are listed, with that
reason. A Miniforge install puts `mamba` beside `conda`.

The first manager that can be driven is proposed. For a verb that creates or
removes an environment (`bootstrap`, `install`, `clean`), a terminal asks
which to use, and Enter takes the proposal. `--yes` takes the proposal. Other
verbs take it, and say so. A `FEMKIT_ENV_MANAGER` naming one that cannot be
driven is never replaced silently: a terminal asks, and `--yes` is refused.
With none that can be driven, the script exits 2. It lists what was found and
where it looked, and says that on a cluster the manager's module is loaded in
this shell first.

The script and Python drive the same manager the same way. The script
creates and removes the control environment with the commands of that
manager's kind file (`create`, `channel`, `remove`), by its name, as Python
does every other environment. Each command starts from the same clean start
(§ 4.4), read from `process.toml` and the scheduler kinds as Python reads
them: one reading of the same data. The script reads those files, the naming
rule and the home's rule without a TOML parser, each key's value from its one
line. So each key it reads is declared so in its model, by the `line` extra
([`core.md`](core.md) § 2). `schema check` refuses a file that writes such a
key otherwise, which the script would read wrong or skip: a value across two
lines, or a manager kind's refused setting with its keys in another order.

The script asks the manager for the control environment's prefix as Python
asks for any (§ 1). It takes the listed prefix the manager names `femkit` in
its `names` answer. Where the manager says none, it takes a listed one in one
of its `envs_dirs`, under that name. It never takes a listed path elsewhere
whose last step is `femkit`.

**How Python knows the manager.** The script prints the manager and the rule
that found it, and hands Python the manager's full path as
`FEMKIT_ENV_MANAGER`. Python runs the manager from clean starts whose `PATH`
holds only the system's (§ 4.4), where a bare name could find another manager
or none. Day to day, the `femkit` launcher hands it the same way, unless the
shell sets `FEMKIT_ENV_MANAGER` already (§ 7). Python reads, in this order:

1. `FEMKIT_ENV_MANAGER`;
2. the `MAMBA_EXE` or `CONDA_EXE` the manager's own shell hook sets, in a
   shell where the manager is initialised, or the control environment
   activated.

Python never searches. A command that needs the manager is refused, naming
the install script, only when none of these is set.

### 7.2 Control state — observed by the script

The machine is data, `femkit/data/states/control.toml`
([`core.md`](core.md) § 7). `doctor` observes the control environment by it,
from the facts `envs/control.py` gathers. The script runs before femkit can,
so it holds the same rules in bash (`control_state`). A basic test sets up
the control prefix in every way its facts can combine. It holds the script's
state, and the next step its refusal names, to the table's.

| # | when | state |
|---|---|---|
| 1 | the manager names no environment `femkit` (§ 1) | `absent` |
| 2 | no `conda-meta/`, no `bin/python`, or no stamp file | `broken` |
| 3 | the stamp's SHA-256 ≠ that of `channels.txt` then `control.txt` | `outdated` |
| 4 | its `femkit` command is missing, or is not the one the script writes from this checkout (§ 7), or no link is recorded, or the link the record names is not a link to it | `unlinked` |
| 5 | otherwise: Python runs femkit from it, its `femkit` command runs this checkout, and `femkit` is linked | `current` |

`doctor` calls the control environment ready when it is `current`, and names
the step its state allows otherwise.

The stamp, `<prefix of femkit>/.femkit/control.sha256`, is written last when
the control environment is created. It records the SHA-256 of
`channels.txt` followed by `control.txt`, the files the environment was made
from. femkit's `catalogue.control_digest` and the script's `control_digest`
compute it alike. The script resolves femkit's home by the rule of
[`config.md`](config.md) § 2, as Python does. It writes every path as Python
writes a path, with no empty or `.` step and no `/` at its end: the home,
`<bin>`, and the link the record names. So every place the script forms, the
`femkit` command's text and the link's record among them, is the text femkit
forms.

### 7.3 Actions

```mermaid
flowchart TD
    s(["bash scripts/install-env.sh VERB args"]) --> h{"VERB is help?"}
    h -->|yes| usage["print usage, exit 0"]
    h -->|no| m["find the manager § 7.1"]
    m --> conf{"VERB creates or removes<br/>environments?"}
    conf -->|"yes, no --yes"| ask["confirm the manager on a terminal<br/>(no terminal: refused)"]
    conf -->|no| lk
    ask --> lk["hold the control lock, shared<br/>(held alone elsewhere: refused)"]
    lk --> cs{"control state § 7.2"}
    cs -->|"current or unlinked"| fw
    cs -->|"absent, VERB = bootstrap"| create["hold it alone<br/>create femkit, write the stamp"] --> fw
    cs -->|"outdated or broken, or --clean,<br/>VERB = bootstrap"| re["hold it alone (in use: refused)<br/>confirm the rebuild<br/>remove, create, stamp"] --> fw
    cs -->|"absent, broken or outdated,<br/>bootstrap --help"| usage2["print the script's usage, exit 0"]
    cs -->|"absent, broken or outdated,<br/>other VERB or --dry-run"| rf["refused: run bootstrap"]
    fw["write the femkit command, link it from &lt;bin&gt;, record the link; hold the lock shared<br/>&lt;prefix of femkit&gt;/bin/python -m femkit env VERB args"]
```

| state | `bootstrap` | `bootstrap --clean` | any other verb |
|---|---|---|---|
| `absent` | create, then forward | create, then forward | refused: run `bootstrap` |
| `broken` | remove, create, then forward | remove, create, then forward | refused: run `bootstrap` |
| `outdated` | remove, create, then forward | remove, create, then forward | refused: run `bootstrap` |
| `unlinked` | forward | remove, create, then forward | forward |
| `current` | forward | remove, create, then forward | forward |

Every run but a `--dry-run` or `--help` writes the `femkit` command, its link
and the link's record before it forwards. So an `unlinked` control
environment is `current` once forwarded. The link is the script's alone. It
replaces only a link, or nothing, at `<bin>/femkit`. A file of the person's
there is refused, naming it, and never overwritten.

- **The control environment's lock.** The script holds the core's lock on
  the subject `control`: `<locks>/control.lock`, as `core/locks.py` would
  take it ([`core.md`](core.md) § 5), with `flock -n`. It holds the lock
  shared from before it observes the state until the forwarded command ends.
  It holds it alone while it creates or removes the environment. Every
  long-lived femkit process that runs from the control environment holds it
  shared too: a web server's supervisor does, as it holds the `web`
  environment's ([`web.md`](web.md) § 4). So, within one home, the control
  environment is never removed under a femkit that runs from it, and nothing
  runs from it while it is made. A lock holds off its own home's commands
  alone, and a second home never rebuilds an environment
  ([`core.md`](core.md) § 5). A hold the script cannot take is refused at
  once, and never waited for. The refusal names each live holder as the
  lock's file names it, and what ends its hold, then the same command again.

`--clean` is forwarded too, so `bootstrap --clean` also rebuilds every
default environment (`env bootstrap --clean`). A `-cuda` environment is
rebuilt only by its own `env install NAME --clean`. No repair the script or
`doctor` prints carries `--clean`. Only a line that repeats the person's own
command carries their `--clean`. It does so in two cases. After a failed
control rebuild, the line carries `--clean`, and never `--yes`. Where there is
no terminal to confirm on, it carries `--yes` too, which is the consent the
question would have asked for.

- **Create** is the kind's `create` by the name, then the stamp, in the
  prefix the manager then lists. For conda it is
  `<manager> create -y -n femkit --override-channels --no-default-packages --no-pin`,
  then `-c https://conda.anaconda.org/<channel>` for each line of `channels.txt`,
  then `--file control.txt`. **Remove** is the kind's `remove`,
  `<manager> remove --all -y -n femkit --override-channels`, with each
  channel where the kind names its channels there. These are the kind's
  declared forms, and a basic test holds the script's commands and the
  kinds' forms together. The field tests run them on each kind. Before
  either, a setting of the person's that nothing the create carries sets
  aside is refused, as Python refuses it (§ 4.4), naming the setting and the
  file the manager read it from.
- **Forward** is
  `<prefix of femkit>/bin/python -I <checkout>/femkit/__main__.py env <the arguments>`,
  the `femkit` command's own form (§ 7). It is started as that command starts femkit: the shell
  kept, but for what `femkit_sheds` names, and `FEMKIT_ENV_MANAGER` set to
  the manager the script found. femkit runs from its checkout, is never
  installed into an environment, and imports none of the person's own Python
  packages. Every line the script prints names the script by its absolute
  path in the checkout, `bash <checkout>/scripts/install-env.sh …`, as
  femkit's own steps do, so it pastes from any folder. The forward never goes
  through `<manager> run`, for two reasons. Some managers' `run` writes a
  shell stub that dies on `exec: --: invalid option`, a cluster's mamba
  module among them. And `run` stands between Python and the terminal it
  asks on (§ 6.2). femkit is pure Python, and needs no activation to run.
  `bootstrap` is forwarded as `env bootstrap`, which sets up the rest
  (§ 6.2).
- Before a verb that creates or removes environments (`bootstrap`,
  `install`, `clean`), the manager is confirmed on a terminal. A rebuild of
  the control environment asks once more. It prints the command that
  recreates the environment, should the create after the removal fail.
  `--yes` answers both in advance. Without a terminal and without `--yes`,
  the script refuses. Other verbs ask nothing.
- `--help` and `--dry-run` never create or remove, and never write the
  `femkit` command, its link or the link's record. On a control environment
  that is `absent`, `broken` or `outdated`, `bootstrap --help` prints the
  script's own usage and exits 0, since femkit's help needs the control
  environment. Another verb's `--help`, and `--dry-run`, are refused there,
  because making the environment would be the install that was not asked
  for. On a `current` or `unlinked` one, both are forwarded, a
  `--clean` among the arguments included.
- Exit codes follow [`api.md`](api.md) § 4.3.

## 8. Where each part lives in the code

```mermaid
flowchart TD
    sh["scripts/install-env.sh<br/>§ 7"] -->|forwards| cli["femkit/cli<br/>generic adapter"]
    cli --> ops["envs/operations.py<br/>list, install, validate, clean, log"]
    cli --> setup["jobs/setup.py<br/>doctor, bootstrap"]
    setup --> control["envs/control.py<br/>the control environment"]
    setup --> ops
    ops --> state["envs/state.py<br/>facts, BINDING, observe"]
    ops --> inst["envs/install.py<br/>plan_steps, STEP_KINDS, run_step"]
    state --> fp["envs/fingerprints.py"]
    state --> rec["envs/records.py<br/>Manifest, ChecksRecord"]
    state --> lay["envs/layout.py<br/>every path"]
    inst --> mgr["envs/manager.py<br/>manager kind → argv"]
    inst --> eng["engines/&lt;engine&gt;<br/>version probe, check programs, readers"]
    state --> cat["definitions/catalogue.py<br/>femkit/data/*.toml under schema"]
    ops --> core["core: operations, states, eventlog, locks, persist"]
```

| part | module |
|---|---|
| control state, actions, forwarding, the `femkit` link and its record (§ 7) | `scripts/install-env.sh`. The record is read by `femkit/envs/control.py` (`link`) |
| the `femkit` command (§ 7): its one source, which the script fills and doctor reads it by | `femkit/data/launcher.sh`. It is filled in `scripts/install-env.sh` (`write_launcher`) and `femkit/envs/control.py` (`launcher_text`), with the checkout, the Python, the manager the script found, and what femkit's own process sheds (`femkit_sheds`) |
| facts, observation rules, action table (§ 3) | `femkit/envs/state.py` |
| fingerprints (§ 2) | `femkit/envs/fingerprints.py` |
| install steps, each task's step builder (`TASKS`), resume, and validate after `manifest` (§ 4.1, § 4.2); `env clean`'s `remove` step through `run_step` (§ 6) | `femkit/envs/install.py`, `femkit/envs/operations.py` |
| what each place a process runs in says after a killed step, and bootstrap's warning (§ 6.2); and whether the web server listens on a socket there ([`web.md`](web.md) § 4) | `femkit/data/where.toml`, read by `femkit/definitions/catalogue.py` (`where`). Where the process runs comes from `femkit/config/probe.py` (`place`) |
| the opt-in test tooling (§ 4.1): its presence read off disk, the `dev-tools` task's steps and hooks | `femkit/envs/state.py` (`opt_in_present`), `femkit/envs/install.py` (`dev_tools_steps`, `hook_text`), `femkit/envs/operations.py` |
| records (§ 4.3) | `femkit/envs/records.py`, and `femkit/envs/layout.py` (every path within a prefix) |
| `validate` and the check runner (§ 5) | `femkit/envs/checks.py`, `femkit/envs/operations.py`. The check programs and readers are in `femkit/engines/<engine>/` |
| `env list`, `install`, `validate`, `clean`, `log` (§ 6) | `femkit/envs/operations.py` |
| the toolchain step's program and judgement (§ 4.5) | `femkit/engines/toolchain.py` (runs inside the prefix, measures), `femkit/envs/toolchain.py` (judges) |
| the clean start every process for an environment begins from (§ 4.4): its declaration, and its one reader with `begin` for a process femkit starts, `clean` for the invocation's, and `lines` for the shell of a run script; and what femkit's own process sheds of the shell, `own_lines`, for the `femkit` command and the script's forward | `femkit/data/process.toml`; `femkit/envs/start.py`; and `scripts/install-env.sh` (`start_lines`, `own_lines`), which runs before Python |
| an environment's name with the manager, and its prefix the manager names so (§ 1), and a folder in its way it does not list (§ 3) | `femkit/data/naming.toml`, read by `femkit/definitions/catalogue.py` (`managed`) and `scripts/install-env.sh`; and `femkit/envs/manager.py` (`Manager.prefix`, `Manager.orphan`) |
| the person's settings set aside or refused (§ 4.4) | the manager kind's `settings`; `femkit/envs/manager.py` (`Manager.settings`) and `femkit/envs/install.py` (`refuse_settings`) |
| `doctor`, `env bootstrap` (§ 6.1, § 6.2) | `femkit/jobs/setup.py`. Both read or write this machine's record, which sits in `jobs`, above `envs` ([`framework.md`](framework.md) § 1) |
| an environment's activation lines, by its name (§ 6.2) | `femkit/envs/manager.py`, from the manager kind's `activate` |
