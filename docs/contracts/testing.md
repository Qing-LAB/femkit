# Testing — tiers, isolation, the runner, and what earns a test

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the test tiers and their boundaries; the isolation of the
person's machine (a home of its own, femkit's shipped definitions tested
through its doors or its loader, and no switch for a test) and its canaries;
the admission rule for a test; and the test runner: the one way the suite
runs, its progress log and kept history, its lock of one run per tier run,
and the states it reports

## The short version

| rule | § |
|---|---|
| **Four tiers**, one directory each: `basic` (no outside tool), `web` (the `web` environment), `field` (this machine's real manager and scheduler), `engine` (installed solvers) | 1 |
| Every test runs femkit with **a home of its own**, `FEMKIT_HOME`. This is the one mechanism every scratch run uses. Nothing else differs: no variable, branch or replaced name exists for a test | 2.1 |
| An operation reads its definitions from **its context**, which femkit fills from its shipped folder for every surface. A test that needs an edited definition makes its context by the same function, with its own copy: another folder, the same code | 2.1 |
| A basic or web test cannot reach the person's home, a package manager, a scheduler or a solver. Each of these is a **tripwire** that fails the test | 2.1 |
| **Canaries** measure the outcome. A run fails if its processes wrote into the person's home, or if it changed their link, environments, manager or checkout. A web worker fails if it ends with a server its tests started still running | 2.2 |
| No test input is **typed-in output** of a solver, manager or scheduler. Output is read where it is printed, in the field and engine tiers | 2.1 |
| A test exists only by naming the **failure it catches** that nothing else would. Its first lines say so, and say which contract owns the rule | 3 |
| Tests assert **results through the API**, never text grepped from source or a rendered file | 3 |
| Scientific validation tests are **protected**: their design may change, their existence may not | 3 |
| **The discipline** is seven rules: only through the runner; always spread; the run fits the moment; no waiting; results from the log; every log kept; one run per checkout | 4 |
| femkit's tests run **only through `tools/testrun.py`**. The suite refuses a pytest session the runner did not start | 4.1 |
| The runner streams every result to a **progress log** that outlives the run. **Every run's log and console text is kept** in `history/`, finished or not, and nothing overwrites it | 4.2 |
| **One run per tier run.** A tier run is what the runner keeps one log and one lock for: a tier, `custom` or `lf` (§ 4.1). A second run of a tier run that is running is refused. The lock lives as long as the run | 4.3 |
| `status` prints a count as a result **only** when the log proves one complete run, and says when that run was of other code. A killed, stopped, stalled or unwritable run says what it is | 4.4, 4.5 |
| A spread run starts the tests that **tell most first**: the last run's failures, then new tests, then the slowest | 4.6 |

## 1. Tiers

| tier | answers | needs | directory |
|---|---|---|---|
| **basic** | does femkit decide and write what its contracts say? | the control environment only | `tests/basic/` |
| **web** | does the web surface serve, check and refuse what its contract says? And does the page, in a browser, draw and do what it says? | the `web` environment's Python, `femkit-web`'s, its prefix the one the manager names so ([`envs.md`](envs.md) § 3.1). It holds flask (`env install web`; [`web.md`](web.md)). Its browser tests need its opt-in test tooling too (`env install web --with-dev-tools`) | `tests/web/` |
| **field** | does it work with **this** machine: its manager, its scheduler, its records? | this machine's manager, and network for a small package solve. On a cluster, its scheduler | `tests/field/` |
| **engine** | do the installed solvers give the right numbers, and does a real job run end to end? | installed engine environments, and their CPUs and GPUs | `tests/engine/` |

- **Basic** drives operations the way a person does. It loads definitions,
  plans, observes states from records written by the real writers, and
  prepares a job. It checks what comes back and what is written. It loads
  every engine's map and holds it complete, and holds that a changed value
  changes the input in its row's line alone
  ([`translation.md`](translation.md) § 8, tests 1 to 3).
- **Field** first proves the toolchain on this machine. Each default engine
  environment's packages are solved by the install's own `create` step, and
  put through its own `toolchain` step
  (`tests/field/test_toolchain_on_this_machine.py`;
  [`envs.md`](envs.md) § 3.3). It then probes the machine
  (`tests/field/test_job_probe.py`). Not built yet:
  - a tiny environment from a test definition in `tests/field/data/`,
    walked through its states: `absent → ready`; a changed definition →
    `outdated`; an interrupted install → `incomplete` → resumed (plan § 4,
    J);
  - a small job run by hand, `bash job.sh` in its job folder (plan § 4, J);
  - on a cluster, asking the scheduler without submitting
    (`job launch --check`, plan § 4, M4).
- **Engine** runs femkit's work inside the person's installed
  environments, which it only reads (§ 2.1). It spends the machine's cores,
  and runs on the person's word. It holds eight kinds of test:
  - **One real calculation per engine**, made as chapter 7 of the manual
    makes it: `study prep`, each job through `job launch`, then
    `result show`. Every node's value the read wrote is held to the exact
    answer. Elmer's solves the Laplace square
    (`tests/engine/test_calculations.py`). NGSolve's solves it drawn in
    centimetres, its script meshing it, so its mesh reaches the solve
    through the pass-through and `readgmsh` (the same file). NGSolve's of
    the template as it is, on Netgen's mesh, is not built yet (plan § 4, T).
    One study is solved in both engines on one mesh and compared by
    `result compare`: the Laplace square meshing itself at order 1, so
    Elmer and NGSolve read the very same MSH, and every difference the
    comparison holds is round-off (the same file;
    [`models.md`](models.md) § 11.1).
  - **A body held at a potential, in each engine**, made the same way to
    its read: the layered capacitor's slab, its left side at 0 V and its
    right layer a body held at 1 V with no material, each node within
    round-off of φ = min(2x, 1) on both sides of the face between the
    layers (`tests/engine/test_calculations.py`;
    [`models.md`](models.md) § 9.1).
  - **The layered capacitor's benchmark, in each engine**, made the same
    way to `result show`: the template as it ships, its five observables
    computed by its own scripts from `form/nodes`, each within the
    benchmark's relative tolerance of its reference value
    (`tests/engine/test_calculations.py`;
    [`../science/electrostatics.md`](../science/electrostatics.md) § 9.1).
  - **A chain of two output translators of the project's**, made the same
    way to `result show`: the Laplace square's field along its middle
    handed through both to an observable, its value at the centre −bias/side
    within round-off, on one case and on a case whose solve loops over the
    bias, at each set (`tests/engine/test_calculations.py`;
    [`workflow.md`](workflow.md) § 2.4).
  - **A mesh curved in NGSolve**, made the same way to its read: the
    annulus of radii 1 and 2 mm, its inner circle at 0 V and its outer at
    1 V, at geometry orders 1 and 2. Each solve reports the order and the
    shapes it used, and the order-2 solve's largest nodal error against
    the exact φ = ln(r/a)/ln(b/a) is at least `CURVED_GAIN` times smaller
    than order 1's (`tests/engine/test_calculations.py`; [`mesh.md`](mesh.md)
    § 3).
  - **femkit's programs that run inside an environment**, on the templates'
    geometries and on shapes whose measures are known exactly:
    - the geometry stage's check; Gmsh's meshing, Netgen's meshing and the
      pass-through, each with the mesh's check; Elmer's conversion of a
      mesh; and NGSolve's, `readgmsh`, with its check holding each group
      it keeps, a piece two groups share among them
      ([`mesh.md`](mesh.md) §§ 2, 3; [`geometry.md`](geometry.md) §§ 5, 5.1);
    - NGSolve's solve entry, running femkit's main loop with femkit's
      library for NGSolve and its electrostatics module: the Laplace square
      solved to its exact field at every node, and a run that an error ends
      recording it ([`translation.md`](translation.md) § 12;
      [`models.md`](models.md) § 9.1);
    - the programs for the person's Python: the one store's writer in
      `model_prep`, the check of an array a function returns in
      `postprocess`, and a project's computed definitions as `project check`
      and `study prep` run them ([`models.md`](models.md) § 3); and the
      translators' runner, a result its form's check refuses, or cannot
      read, failing its run, naming the translator and the case, no set's
      form written (`tests/engine/test_person.py`;
      [`workflow.md`](workflow.md) § 2.4).
  - **Each engine's parser**, in the environment its stage runs it in: its
    read on the read fixtures it declares; and NGSolve's write, status and
    read around its main loop ([`models.md`](models.md) § 9.1).
  - **An environment's own check**, run as `env validate` runs it, its
    records kept in the test's own folder ([`envs.md`](envs.md) § 6.2).
- **The web tier's browser tests** (`tests/web/test_canvas.py`,
  `tests/web/test_page_reads.py`) drive the built page in a headless
  chromium, through Playwright and pytest-playwright. These are the `web`
  environment's opt-in test tooling, which a plain install leaves out
  ([`envs.md`](envs.md) § 3.7).
  - The tooling lives in the environment the tier runs in, not in one of its
    own. The browser tests start the real server, so the process running
    them needs femkit's own imports and flask, which are the `web`
    environment's.
  - The tier runs inside that environment, through its own activation
    (§ 4.1). So the activation hook the browser step left points Playwright
    at the prefix's browser. The tests set nothing of it themselves.
  - Each browser test skips, naming what to do, where the tooling cannot
    serve it. When a package is absent, or no browser is in the prefix, it
    names `femkit env install web --with-dev-tools`. When a browser is
    present but cannot start, because the system lacks the libraries a
    desktop browser needs, as on a cluster's login node, it names the
    launch's error, as a host prerequisite. The runner counts each such skip
    as it counts every skip (§ 4.4). No other web test is touched.
  - The developer tools are for a workstation.

A tier passes before the next is worth running.

## 2. Isolation

### 2.1 By construction

**A home of its own — the one mechanism.** Every test, in every tier, runs
femkit with `FEMKIT_HOME` set to a folder of the test's own
([`core.md`](core.md) § 3). This is the way every run apart from the
person's gives femkit a home, a check by hand among them
([`config.md`](config.md) § 2). The manual's tool runs each chapter's
session with a home folder of its own, `HOME`, and with `FEMKIT_HOME` unset.
So femkit's home is that session's default place, and what femkit prints
reads as the person's femkit prints it. Nothing else differs between a
test's femkit and the person's. This is the person's decision
([ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md) decisions
2–3). Every `env bootstrap` that a test runs, through the install script or
not, either names a link folder of the test's own, `--bin`, or runs with a
home folder of its own, `HOME`.

- **No switch for a test in femkit's code.** A test changes only which
  folders femkit reads: its home, by `FEMKIT_HOME`, and its definitions, by
  its context (below). It never changes a branch. femkit reads no variable
  that only a test sets, and takes no branch that only a test takes.
  - No test replaces a name of femkit's, such as a function, a constant or a
    list of the registry's, to change what femkit reads or does (§ 3). A
    test that needs a part kind, a check or a verb of its own adds it
    through the registry's public registration. It does so within its own
    process, under a name of its own. This is the very call by which a
    package's part kinds and its operations' verbs are registered at
    femkit's start, by the module's name
    ([`api.md`](api.md) § 6). There is one logic.
  - A registration lasts as long as its process. The same name registered
    again replaces what it registered. So the kit (`own_parts`,
    `own_verbs`) registers the test's name with nothing at its
    end, by the same call. What the test added never reaches a test its
    process runs after it. What femkit's own names registered is never
    touched: femkit keeps no function to take a registration back.
  - A reading is counted from what the process is observed to do, by the
    interpreter's own audit events, which the kit counts: each file opened,
    `open`, and each folder listed, `os.scandir` and `os.listdir`. So a
    test holds what one invocation reads: each file opened once
    ([`api.md`](api.md) § 2.4), and no folder femkit or a run writes listed
    but those the layout's forms name ([`projects.md`](projects.md) § 4).
    A request's record of what its read rests on takes the same events, and
    a check of it opens no file and lists no folder
    ([`api.md`](api.md) § 2.4).
    It counts on a project shaped as the case the reads were measured on: a
    demo replaced three times, with three cases run. A time limit or a
    thread count of the server's, and the documents the viewer shows, are
    each handed by the server's caller, as the server's child hands
    femkit's own. None is set by replacing the name that holds it.
  - The runner's own tests, `tests/basic/test_testrun.py`, replace names of
    the runner, which is no part of femkit (§ 4.1).
  - A test that needs another machine states it through what states a
    machine for the person: `PATH` and the stand-ins on it, the manager
    named, a machine record, `config.toml`, the projects root, and the files
    of the projects in it. A workstation is a `PATH` that holds no scheduler
    kind's submit command.
- **Definitions through the context, filled by one function.** Every
  operation reads femkit's definitions from its context alone,
  `Context.definitions` ([`api.md`](api.md) § 2.4), through the one loader
  ([`definitions.md`](definitions.md) § 2.2). femkit fills the context by
  one function, `Context.from_process`, from its shipped folder,
  `femkit/data/`. It does so for every surface: the command line and the
  page's server. No variable, setting or option fills it otherwise.
  - A test that needs an edited definition copies the shipped definitions
    into its folder, and edits the copy as its files hold it. It builds its
    context by the same function, with that folder. It then drives the
    operation through the registry as a surface does, or hands a surface's
    adapter that context. This is the same code reading another folder, as
    a home of its own is the same code reading another home (the person's
    choice, [ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md)
    decision 3).
  - So a test proves that an operation follows a declaration by changing
    the declaration and seeing the operation follow it. A declaration may be
    a state table's rows, a stage kind's declaration, or a layout's kinds.
  - A rule the loader alone decides, such as a definition it refuses or a
    check across files, is tested on the loader's answer, handed the same
    folder.
  - A femkit process that femkit itself starts, such as the page's server,
    fills its own context from the shipped folder. So what a test proves
    with definitions of its own, it proves in the process it drives.

No test reads or writes the person's home, link, records or projects. Only
the engine tier reaches the person's environments. It does so on the
person's word, through their own manager, which names each environment by
its name, `femkit-<name>` ([`envs.md`](envs.md) § 3.1). It only reads them:
every program it starts there begins from the clean start
([`envs.md`](envs.md) § 5), with `HOME` a folder of the test's own, and
writes into the test's folder. No test installs into, delivers into,
cleans or rebuilds one, and none writes into its prefix: an environment's
check runs as `env validate` runs it, its records kept in the test's folder
(§ 1). This is what "never changes them" means for a run under another home
([`core.md`](core.md) § 5), and the environments canary (§ 2.2) holds it.
The kit's helpers act only inside a test. Called from a script of one's
own, outside this isolation, they refuse before anything runs, since
femkit's home would then be the person's own.

No test writes into the checkout. The files femkit generates there
([`definitions.md`](definitions.md) § 2.3) are written before any test,
as the person's own commands write them. The basic tier's session asks
`schema docs` for its plan once, under a home of its own, before its first
test. Where the plan writes a file git keeps, the install script's data,
the tier does not start: it names the file, and says to run `schema docs`
and commit what it writes. Otherwise it applies the plan, writing only
files git never keeps. `web test` brings the page up to date before the
web tier ([`web.md`](web.md) § 3). So a test that applies `env bootstrap` or `web
build` with the shipped definitions finds those files current, and writes
nothing there. A test that needs them to differ edits its own definitions,
and only plans.

In the **basic** and **web** tiers, `PATH` starts with a directory of
tripwires, one for every outside program femkit can start.

- Every scheduler kind's commands are among them, and every job variable is
  cleared. So these tiers stand on a SLURM login node, as femkit observes
  one. That is stated beside the tripwires and checked before each test, so
  a change to them never moves every test to another machine unseen.
- The tripwires cover the managers, MPI and scheduler commands, CMake and
  CTest, `nvidia-smi`, and every executable an environment definition names:
  the solvers, and the `web` environment's Node.js.
- A tripwire logs its call and exits 97. A test that reached one fails,
  naming the call.
- `FEMKIT_ENV_MANAGER` points at a tripwire too.
- No scheduler kind's job variables are set. So the basic tier gives the
  same answers run inside an allocation as anywhere else.

No tier feeds a reader text typed by hand, as if a solver, manager or
scheduler had printed it. A reader is tested on real output, in the tier
that produces it. There is one exception, the person's decision. Output
measured from the real program, which this machine's field tier cannot
produce, may stand in the basic tier. Examples are another version's answer,
or a compiler the system killed. It is quoted as measured, with the program
and its version, or the machine it came from, noted beside it.

### 2.2 Canaries — the outcome, measured

Isolation by construction is a claim. Five session-wide canaries measure
it. The home canary watches what the run's own processes do in the person's
home, by the writer. Each of the other four fingerprints something of the
person's when the run starts, and again when it ends. A difference fails the
run, naming what changed:

| canary | what it measures | catches |
|---|---|---|
| home | the person's real home, as the run's own processes reach it. The home is `FEMKIT_HOME` as the shell the run starts from sets it, else its default ([`config.md`](config.md) § 2). The canary sees every file or folder inside it that a test's process makes, writes, moves or removes, or whose times or mode it changes, as the interpreter's audit events report it in that process. It also sees every process a test starts whose environment gives femkit a home inside it (`FEMKIT_HOME`, else its default under `HOME`), since such a process could write there. Told by the writer, never guessed from the home's contents. What the person's own processes write there while the run goes, such as their server's log, or an operation they start from the page, is no process of the run's, and is never counted | a test writing past its own home: a setting, a record, a run's log, a download, a server's files or a lock. Or a test starting a femkit whose home is the person's |
| link | the person's `femkit` link and its folder, where its record says it lies. That record is the one [`envs.md`](envs.md) § 8 owns. It is read in the person's control environment, whose prefix is asked of the person's manager before the isolation, as the environments canary's is. Without a record, the place is `env bootstrap`'s default. The canary reads the folder's entries, with their modification times | a test that ran `env bootstrap` without a link folder of its own |
| environments | each environment femkit manages here: `femkit` and each `femkit-<name>`. Its prefix is the one the person's own manager names so, asked once before the run's isolation ([`envs.md`](envs.md) § 3.1). The canary reads the entry count and modification time of its `conda-meta/` and `.femkit/` | a test that reached the real manager and installed into, or removed, an environment |
| checkout | the code digest of § 4.5 | a test writing into the repository, or a person editing it while a run is going |
| manager | the person's own package manager: the modification times of its list of environments (`~/.conda/environments.txt`) and of the package caches it names (its `pkgs_dirs`). They are asked of it once, before the run's isolation, never formed from where its executable lies | a test that reached the person's manager: their cache filled, or a test's prefix registered as theirs (`envs.md` § 5) |

- The person's real home and link are resolved once, before the run's own
  isolation is set. No test can move them.
- The home canary is the kit's (`tests/kit.py`, `writes_into`). It is one
  audit hook for each process of the run, the hook that counts a reading
  (§ 2.1). What it finds during a test fails that test when the test ends,
  naming each path or command. What it finds outside a test, in a session's
  fixture, fails the run in teardown. A process that a test starts with the
  test's own home writes under that home, as femkit does. femkit writing
  outside the home it was given is for the home rule's own tests
  ([`core.md`](core.md) § 3).
- The link canary's default place, where the person's control environment
  records none, is `env bootstrap`'s `--bin` default, `tests/kit.py`'s
  `LINK_DEFAULT`, read from its one home, `envs/control.py`'s
  `LINK_FOLDER`. A test of bootstrap's link step holds it to where
  bootstrap links.
- A canary that cannot read its side does not pass. It cannot read its side
  when there is no git, a directory is unreadable, or no manager is named in
  the shell the run starts from, to ask where the person's environments and
  caches are. It then warns that it is **disarmed**, so "no alarm" and "no
  canary" never read alike.
- A canary fires in the session's teardown; the home canary fires at the
  end of the test that reached it. The runner records that as a failure
  (§ 4.4), never as a clean run. The fix is always in the test that reached
  out, never a relaxed canary.
- **A server a test starts ends with it.** A web test may start a server:
  `serve start`, `serve foreground`, or a browser test's server. The server
  is stopped when the test ends, pass or fail, by a finalizer. The
  finalizer is the web tier's own, around every web test. It is never a line
  after the test's assertions, which a failure skips.
  - The finalizer stops every process of this account that runs femkit's
    web server: its supervisor, or the server program `programs.toml`
    declares. It stops each one whose home, `FEMKIT_HOME` as the process was
    started, lies in the test's folder, or is the home the test gives femkit
    as it ends. That home may be a shorter one, which a socket's path needs
    ([`web.md`](web.md) § 4). No test or fixture keeps a copy of that
    stopping of its own.
  - No web worker ends with such a server still running. When a worker's
    session ends, each such process under a home of that worker's tests is
    stopped. It fails the run in teardown, as a canary does. It is named by
    its process ID, its home (its test's folder) and its command. So a
    server a failed test left never runs on over a folder pytest has since
    removed.
  - Both find a server by its own process, never by its pidfile, which a
    failure may have left unwritten or removed.

## 3. What earns a test

- **Admission.** A test names a failure it would catch that no other test,
  type or validator already makes impossible. Unifying an API should remove
  tests, not add them.
- **First lines.** Its docstring states that failure, and the contract
  section owning the rule. A rule no contract states is not tested. It is
  first written into its contract, or dropped.
- **Tests check the API.** A test asserts on what an operation returns, the
  records and files it writes, and the outcome of running what it
  generated. It does so through the interfaces femkit offers, never by
  reading source code or grepping a rendered file for a line.
- **Logic, protocol and design agreement, never femkit's own text** (the
  person, 2026-12-16: "tests are for logic, protocol, design agreement, not
  for … text strcmp"; pinning text "is just a laziness to look at the
  appearance rather than identify what's really important"). A test never
  compares femkit's own text: what it prints, a message's wording, a command
  as it is shown, a file of its own read as text rather than as data, a
  rendered page, its source. It asserts the value, the state, the code, the
  request or the record that carries the rule. An engine's input and output
  are another matter: they are an outside program's protocol, as its manual
  states it, and comparing them is how a test finds femkit disagreeing with
  that program.
- **Through femkit's own doors, from one kit.** A test reaches femkit as a
  person or a surface does: an operation through the registry; an outside
  program through a stand-in on `PATH`, or named by `FEMKIT_ENV_MANAGER`; a
  terminal through a pseudo-terminal. It never calls or replaces a private
  name of femkit's, one with a leading underscore. What tests share is
  written once, in `tests/kit.py`:
  - a context, and an operation called as a surface calls it;
  - a lock held by another process;
  - an environment left as an install leaves it;
  - a machine record;
  - part schemas and checks of a test's own, registered as a package's are;
  - a projects root, a copy of a template, and a file of it changed;
  - each fixture more than one file uses.

  A test file takes these from the kit. It never takes them from another
  test file, nor keeps a second copy of its own. It never replaces a name
  of femkit's, the registry's list of part modules among them, to change
  what femkit reads.
- **The code's discipline is the review's.** Rules about the code itself
  are held by design where design can hold them, and by each milestone's
  independent review, which reads the source against them
  ([`../process/conventions.md`](../process/conventions.md) § 1). These
  rules include the one-way rules and the layers
  ([`framework.md`](framework.md) § 1), no duplicated or hand-made code,
  and the page naming no field ([`web.md`](web.md) § 12). No test reads
  code: this is the person's decision. There is one exception, theirs too,
  in three parts:
  - A generated file git keeps is checked against its source, so a change
    made without regenerating fails. The install script's data is the one
    such file: the basic tier does not start while `schema docs` would
    write it again (§ 2.1; [`definitions.md`](definitions.md) § 2.3). Git never keeps the format
    pages, the page's generated inputs or the built page. No test compares
    them to their source, since the repository holds no copy of them to
    fall behind it: each is written again where it is used
    ([`framework.md`](framework.md) § 5). Whether the built page is older
    than its sources is `serve`'s plan's answer, tested through the API as
    any plan is ([`web.md`](web.md) §§ 3, 12). A test asks git whether it
    ignores every path femkit generates but the install script's data, so
    none is kept by mistake.
  - The manual is held to what femkit does. Every example it marks as run
    is run through the command line, as the person types it, in a temporary
    projects root, in its chapter's order, and must print what it shows. A
    moment femkit prints differs between two runs, so it is compared as a
    name, in the form femkit printed it: one moment wherever the chapter
    shows it, and the one a later line types back.
    Every command and option it names is one femkit has. Every command
    femkit has appears in it. Every link resolves: a link into
    `docs/formats/` names a page `schema docs` renders, since git keeps
    none of them ([`../README.md`](../README.md) § 3.1).
  - The map of the packages is held to the tree. Every directory git keeps
    under the folders it maps has a row, and every section a row cites is
    one its document holds ([`framework.md`](framework.md) § 1). The test
    reads the list of files and the documents, never a file's code.
- **Colours a person must tell apart are measured, never judged by eye.**
  The colour-blind preset promises that every colour carrying meaning by
  its colour alone stays apart, within its set, for a person blind to some
  hues. The sets are those [`web.md`](web.md) § 10.3 reads from the page
  declaration, and the test reads them the same way. The test simulates each
  colour as that person sees it: protanopia and deuteranopia, by the
  matrices of Machado, Oliveira and Fernandes (2009, *IEEE Trans. Vis.
  Comput. Graphics* 15(6), 1291–1298), at full severity, applied to linear
  sRGB. It holds every pair within one set, in each scheme, to a CIEDE2000
  colour difference (ΔE₀₀, CIE 142-2001; Sharma, Wu and Dalal 2005) of at
  least a stated minimum. That minimum's value and its basis are written
  beside the test (`tests/basic/test_theme.py`).
- **Proven to fail.** Before a test is trusted, the rule it guards is broken
  in the code, and the test is seen to fail.
- **Retired with its design.** When a design is replaced, its tests are
  deleted, and new ones are written from the new contract.
- **Science is protected.** A test asserting a physical result stays: for
  example, an analytic benchmark's exact answer held within its accuracy
  tolerance, a tolerance with a stated source. Its design may change; its
  existence may not.
- **Every failure is real.** A red test is diagnosed against its contract,
  and fixed in the code or the test. None is skipped, filtered out or called
  flaky.

## 4. Running the suite — `tools/testrun.py`

**The discipline** (the person, 2026-11-29: "discipline the test process so
we benefit from parallelism and good log practice") is seven rules. Where the
runner or a test can hold one, it does, and the section named says how.

| rule | held by | § |
|---|---|---|
| 1. **Only through the runner.** Every test session is `tools/testrun.py run …`: a tier, a file, one test, a helper's check. | the suite: `tests/conftest.py` refuses a session the runner did not start | 4.1 |
| 2. **Always spread.** `basic` and `web` run over every core but one, at most 8. `field` and `engine` run in one process, by design. A set of single tests runs in one process, where start-up outweighs the spread. | the runner's defaults | 4.6 |
| 3. **The run fits the moment.** After a change, run the targeted set of what it touches (`run tests/basic/test_x.py`). After fixing failures, use `run lf`. Run a whole tier once per tree: at a step's end, in the worktree that holds it, before it lands. Never run it twice on the same code. Work landed in the person's tree, or committed, is the tree that ran: an empty diff against it shows that, not another run. A run on the person's own tree is only for a change made there. | the runner refuses a whole tier whose last finished run was of the same code (`--again` where the machine changed) | 4.5, 4.7 |
| 4. **No waiting.** A whole tier runs in the background while other work goes on. A spread run starts with the last run's failures, then new tests, then the slowest. | practice; the runner's order | 4.1, 4.6 |
| 5. **Results come from the log, never from console text.** `status [tier run] [--fails]` and `failed` read it. `run` ends by printing what the log says. A report names the tier run and its log or kept file, and quotes each failure's recorded reason. | the runner's reading; practice for reports | 4.4 |
| 6. **Every run's log is kept** in `history/`, finished or not. femkit never deletes it. | the runner | 4.2 |
| 7. **One run at a time per checkout.** Work in parallel runs in worktrees of its own, each with its own progress folder and locks. | the runner's checkout lock | 4.3 |

### 4.1 Commands

```bash
python tools/testrun.py run basic                  # the default tier, over the cores
femkit web test                                    # the web tier, inside the web environment: below
python tools/testrun.py run field                  # this machine's manager/scheduler
python tools/testrun.py run engine                 # installed engines, on the person's word
python tools/testrun.py run tests/basic/test_x.py  # a targeted set: the tier run `custom`
python tools/testrun.py run tests/basic/test_x.py::test_y   # one test, likewise
python tools/testrun.py run tests/basic -- -k words -x      # pytest's own options after `--`: `custom`
python tools/testrun.py run lf                     # only the last run's failures
python tools/testrun.py run basic --again          # a tier again on unchanged code: the machine changed (§ 4.5)
python tools/testrun.py status [TIER_RUN] [--fails]  # what each tier run's log supports saying
python tools/testrun.py status --history [TIER_RUN]  # every kept run, one line each
python tools/testrun.py failed TIER_RUN            # failed test IDs, to pass back to pytest
```

The runner runs from the repository root, and is started in the
background: on the control environment's own Python, or, for the web tier,
by `femkit web test`.

- The web tier runs inside the web environment. `femkit web test` starts
  the runner there through femkit's one door into an environment
  ([`envs.md`](envs.md) § 5): the manager's own `run`, from the clean
  start, in the checkout's root. The runner is declared as a program of
  `web` in `femkit/data/programs.toml`, as npm is for `web build`. Its plan
  brings the page up to date first ([`web.md`](web.md) § 3), in femkit's
  own process, before the tier's tripwires stand. So the tier runs on the
  page as its sources give it, with its generated inputs as the control
  environment's `schema docs` writes them.
  - Given test files or tests under `tests/web`, it runs those, the tier
    run `custom`. `--again` runs the whole tier again (§ 4.5).
  - It uses the environment as any program does: only while `ready`, and
    held in use while the tests run ([`envs.md`](envs.md) § 2.2).
  - It ends by printing the runner's own last words, the last lines of its
    step's log, as every step's are shown: its reading of its log (rule 5),
    or why it did not run. femkit writes no line of the runner's.
  - This section is the one home of that command, and every other place
    names this section for it.
- Where femkit itself cannot start, the manager's own `run` of the runner,
  typed by hand, runs the same tier — with conda,
  `conda run --no-capture-output -n femkit-web python tools/testrun.py run web`;
  with another manager, as its kind's `run` writes it
  (`femkit/data/managers/<kind>.toml`).
- Either way the environment's activation, and the hook the browser step
  leaves, apply to the tests. The web environment is another than the control one
  the suite otherwise runs on, and nothing is activated in the person's
  shell (§ 1; [`envs.md`](envs.md) § 3.7).
- The runner itself never enters an environment. It runs where it is
  started, and its docstring names this section for this.
- A pytest plugin, `tools/progress_plugin.py`, writes the log.

What the runner keeps one log and one lock for is a **tier run**. A tier run
is a tier; or `custom`, a targeted set or any run given pytest's own
options; or `lf`.

**Only through the runner** (the person, 2026-11-29: "make sure our test will
always stay with this script rather than using handcrafted test code").
femkit's tests run only when this runner starts them.

- The runner marks the pytest process it starts with the variable
  `FEMKIT_TESTRUN`, the run's ID, which pytest's workers inherit.
- `tests/conftest.py` refuses a session without it, as its first act,
  before it imports anything of femkit's or asks the machine anything.
  pytest then exits 4, and prints the runner's commands.
- pytest typed by hand, an editor's test button and a script of one's own
  are refused alike. Whatever one of them would have selected, such as a
  file, one test or a `-k`, the runner selects.
- femkit itself never reads the variable. It says who started a test
  session, and no test branches on it.
- The runner's own tests (§ 4.8) start pytest on test files of their own,
  outside `tests/`, where no `conftest.py` of femkit's is loaded.

The runner and its plugin use the standard library and pytest only, and
import nothing from `femkit`. The instrument that reports femkit's failures
must keep working when femkit is broken. They follow the framework's
state-machine rules all the same ([`framework.md`](framework.md) § 3,
[`core.md`](core.md) § 7): state is read from a log, by one closed table,
with one lock per subject.

### 4.2 The progress log

Each tier run has one log, `.test-progress/<tier run>.jsonl`, in the checkout
and ignored by git. It is a stable path any shell or session can read, never
a temporary file. The plugin appends one record per result and flushes it at
once, so the log is current while the run is going. pytest's own output is
no substitute: a pipe buffers it until the process exits, and a `tail` cuts
the failure list short.

| record | written | fields |
|---|---|---|
| `start` | when the run begins | `pid`, `time`, `code` (§ 4.5), `asked` (pytest's arguments) |
| `collected` | once, when the run's tests are known | `n` |
| `begin` | when a test starts | `nodeid` |
| `test` | a test's call; a setup that failed or skipped; a teardown that failed (its ID suffixed ` [teardown]`); a worker crash | `nodeid`, `outcome` (`passed`, `failed`, `skipped`, `xfailed`), `reason`, `duration` |
| `collect` | a file that failed to import, or skipped itself whole | `nodeid`, `outcome`, `reason` |
| `done` | when pytest exits | `exitstatus`; `lost`, where records could not be written |

Every record carries `run`, the ID of the run that wrote it, and `time`. A
failure's `reason` is the first of pytest's `E` lines in its text: the
exception and its message, such as `AssertionError: run-001/`. Where it has no
`E` line, its reason is its last line: a worker's crash, or a failure given
without a traceback. A skip's or an expected failure's reason is the reason
it gives. A `start` or `done` that the runner wrote in pytest's place
carries `by = "runner"`.

- **A log outlives its run.** A new pytest session empties the log only when
  its last record is `done`. Otherwise, it appends its own `start` after it:
  the last run may still be writing, or may have been killed. The older
  records are evidence, and are never wiped. `status` reads the last
  generation, from the last `start`.
- **Every run's record is kept** (the person, 2026-11-29: "don't want to
  lose log of tests"). A tier run starts by holding its lock (§ 4.3), so no
  run of it is writing its log.
  - The runner first moves that log and its console text (`.out`) into
    `.test-progress/history/<tier run>-<the moment its first run started>.jsonl`
    and `.out`. It moves them finished or not: an unfinished log is the
    fragment of a run that is gone, kept as it stands.
  - A name already taken is never reused (`-2`, `-3` follow it).
  - When the move fails, as on a full disk, the run is refused and nothing
    runs, since the new run would write over that record.
  - femkit never deletes the history; the person does.
  - `status --history` reads each kept run as `status` reads a log (§ 4.4).
- **The runner closes its run.** pytest may exit without writing its run's
  `done`: killed, or stopped before its plugin started, as by a
  `conftest.py` that refused or failed to import, or a usage error. The
  runner then appends what is missing: a `start` where pytest wrote none,
  then `done` with pytest's exit status, negative where a signal killed it.
  Only a runner and its pytest killed together leave a run with no `done`
  (`abandoned`, § 4.4).
- **A record that cannot be written is counted.** Logging never stops a
  run. A record the plugin cannot write, as on a full disk, is counted.
  `done` carries the count as `lost`, which `status` reads as `unusable`.
- **One writer.** A run spread over workers (§ 4.6) is written by the one
  process the runner started. The workers stay silent, and their results
  are relayed to it, so the log reads exactly as a one-process run's.
- **The full text.** The run holding the tier run's lock (§ 4.3) also keeps
  pytest's own console output of its run, at `.test-progress/<tier run>.out`.
  It holds the full tracebacks, and whatever never becomes a record (§ 4.4,
  `unexplained`). A line the runner cannot write there, or to its own terminal
  once that is gone, is dropped there only. The run goes on, and the runner
  says at the end what it could not keep.

### 4.3 One run per tier run, one run per checkout

Two runs of one tier run writing one log make its counts meaningless. More
tests "ran" than were collected, two runs' failures mix, and the first run's
`done` is reported while the second still runs. So `run` takes an exclusive
`flock` on `.test-progress/<tier run>.lock`, and holds it for the run's
life. The kernel releases it however the process ends: normally, on Ctrl-C,
or when killed. So there is no stale lock to detect or clean up. The lock
file holds the holder's pid only so a refusal can name it. Nothing is
decided from it.

- A second `run` of a tier run that is running is **refused** (exit 2). The
  refusal names the holder, and `status <tier run>` to watch it.
- **One run at a time per checkout.** Every run also holds
  `.test-progress/checkout.lock` for its life. A run of another tier run in
  the same checkout is refused too, naming the run going. Two runs side by
  side share the cores each was sized for, and slow each other. Work in
  parallel, such as a helper's or a review's, runs in a worktree of its
  own, with its own progress folder and locks.
- `--force` runs anyway, and says so. A run of the same tier run then
  appends to one generation, which `status` reports as `interleaved`. Once
  both have ended, the tier run's next run starts a clean log.
- A part of a tier is the tier run `custom`: files named after a tier, or
  any targeted set. It is never logged under the tier's name: twelve tests
  are not the basic tier. `status` shows what was asked.
- **The lock lives as long as the run.** The runner hands its lock to the
  pytest process it starts. So a runner killed on its own leaves its tier
  run locked until pytest ends too, and no second run starts beside a run
  still going. pytest's workers do not inherit the lock, and femkit forks no
  process that would.
- **Whether a lock is held is read, never taken.** `status` reads the
  kernel's table of held locks (`/proc/locks`). A probe that took the lock,
  even for a moment, could refuse a run starting then. Anything else that
  asks whether a run is going reads it the same way, and so sees a run
  exactly while its lock is held. One such reader is a guard against editing
  the checkout under a run (§ 4.5).
- **Stopping a run.** pytest runs in a process group of its own, and the
  runner passes on what it is sent. The first interrupt (Ctrl-C), terminate
  or hang-up reaches pytest and its workers as one interrupt. pytest stops
  the test going, prints its summary and writes `done` (exit 2), and the
  run reads `partial`. A second one kills them, and the runner closes the
  run (§ 4.2).

### 4.4 What `status` may say

A tier run's state is observed from its log's last generation each time
`status` runs, by one closed table. The rows are checked in order. The first
that matches is the state.

A run is **alive** while its tier run's lock is held (§ 4.3). Otherwise its
writer's pid and its clock decide. That is when its lock is free, or there
is no lock beside the log: a kept run, a `--force` run, or a log of a test's
own. It is then alive while the pid exists and the log changed within the
silence limit.

| state | observed when | counts printed as a result? |
|---|---|---|
| `no-data` | no log | — |
| `running` | no `done` and no `collected`: the run is collecting the tests. The run is alive | progress only |
| `unusable` | no `start` (the file was cut under a writer); or no `collected`: collection never finished, or pytest exited before its tests were collected; or `done` with `lost` records | no |
| `interleaved` | records from more than one `run` | no |
| `partial` | `done`, but fewer tests ran than were collected: a file that failed to collect, an interrupt, a signal, or a dead worker. The reason is named | no |
| `unexplained` | `done` with a non-zero exit and no failure recorded: a canary, an internal error or a plugin error. Read `<tier run>.out` | no |
| `done` | `done`, every collected test accounted for | yes |
| `running` | no `done`; the run is alive, and its log changed within the silence limit | progress only |
| `stalled` | no `done`; the run's lock is held, but its log has been silent past the limit. A test hangs, or runs past the limit | no. The tests in flight are named |
| `abandoned` | no `done`; the run is not alive. No lock is held, and its pid is gone or its log silent past the limit | no. It is a fragment |

- **In flight.** The plugin records when each test begins. For a run going,
  `status` names each test begun and not yet ended, with how long it has
  run. For a `stalled` run, they are the tests the hang is in.
- **The slowest tests.** For a run that finished, `status` names its slowest
  tests and their times. Where a run's time goes is read, not guessed.
- **Where it is written.** For each tier run, `status` names its log, its
  console text, and how many runs of it `history/` keeps: what a report
  cites. `run` ends with this same reading of its own log, `--fails`
  included. Where something failed, it adds the next step, `run lf`. The
  last word of a run is its log's, never the console text's.
- **`ran` counts distinct test IDs, not records.** A teardown failure or a
  crash reported against a test that already has a record is a failure,
  never a second test.
- **A file that fails to collect is a failure.** It is counted in FAIL,
  named by `--fails`, and never counted in `ran`.
- **A skip is not a pass, and an expected failure is neither.** Each is
  counted apart, and listed by reason. An expected failure that passes fails
  the run (`xfail_strict`).
- **The exit code outranks the counts.** A non-zero exit with nothing
  recorded as failed is `unexplained`, never `FAIL 0`.
- **A held lock settles a run's life; a pid only rules a writer out.** The
  kernel holds a run's lock exactly while the run lives. So a silent run
  whose lock is held is `stalled`, never called dead. Without a held lock, a
  missing process settles it. A live pid does not, because pids are reused,
  so the log's own clock decides. A log silent past the limit belongs to a
  run that is not writing any more. The limit is 30 minutes, far above the
  slowest single test. Calling a live run dead is the worse error, so the
  limit is generous.
- `status` exits non-zero when any tier run it shows cannot be trusted:
  `unusable`, `interleaved`, `partial`, `unexplained`, `stalled`,
  `abandoned`, or a `done` of other or unknown code (§ 4.5).

### 4.5 Which code a result is about

`start` records a digest of every file git would keep: the tracked files,
and the untracked files that are not ignored. Each file is digested by name
and bytes, and a link by its target. The digest is computed with the
person's git settings left out. `status` recomputes it for each `done`:

- the same digest: the result is about the code in the checkout;
- a different one: `done, on other code`. It is not today's result;
- none could be computed: `done, on unknown code`.

A commit changes no bytes, so a result stays valid across it. `status` also
prints when each run started.

**A whole tier is not run twice on the same code.** A `run` of a tier whose
last run reached `done` on the digest the checkout has now is refused
(exit 2). The refusal names that result, which stands: a second full run
would tell nothing new. `--again` runs it anyway, for the case the digest
cannot see: the machine or an environment changed, and the code did not. A
targeted set and `lf` are never refused so.

The checkout is not edited while a run of it is going: the result would be
of neither version. The checkout canary (§ 2.2) compares this digest at the
run's start and end, and fails a run whose files changed under it.

### 4.6 Spreading a run over the cores

`basic` runs over pytest-xdist workers: by default every core but one, at
most 8 (the person, 2026-11-29: "i don't want to waste time on waiting on
tests"). Measured that day on a 4-core workstation, the basic tier took 16
minutes in one process and 6½ over three workers, with the same results.
`--workers 1` is one process. `field` and `engine` always run in one
process, one test at a time, so no two installs or calculations compete for
the machine. A targeted set spreads as `basic` does, except a set naming
only single tests (`file::test`). That set runs in one process unless
`--workers` is given, since the workers' start-up outweighs the spread
there. Measured on 2026-11-29 on the same workstation: one test took 3.7 s
in one process and 7.5 s over three workers; a file of 47 tests took 14.2 s
in one process and 11.6 s over three.

- A file whose tests share a fixture wider than one test runs whole, in
  order, in one worker (`--dist loadgroup`, the group named by the file's
  `xdist_group` mark). Every other test runs on whichever worker is free.
- A worker that dies ends the run (`--max-worker-restart 0`). The test it
  was running is recorded as failed, with the crash as its reason. The tests
  no worker reached leave `ran` short, and the run reads `partial`.
- A test's ID and its place in the collection never depend on the process.
  No clock, pid, random draw, unsorted set or temporary path is in its
  parameters, because xdist refuses a run whose workers disagree.
- A targeted set is handed to pytest ordered by directory, so a
  subdirectory's `conftest.py` binds every file in it. pytest's own options,
  after `--`, follow it in the order given.
- **The tests that tell most start first.** Before a spread run starts, the
  runner fixes its order from each test's most recent record in the kept
  logs: the newest kept run of each tier run, and each tier run's current
  log.
  - First come the tests whose last record failed, then the tests with no
    record (new ones), then the rest, slowest first.
  - A group (`xdist_group`) is placed as one, by its tests' total time, its
    tests in their order.
  - The runner writes the order once, under the lock, to
    `.test-progress/<tier run>.order.json`. It is derived from the logs and
    rewritten each run. Every worker reads that one file, so no two workers
    disagree.

  So a failure of the last run is seen in the run's first seconds, and the
  slowest tests no longer start last, alone, at the end. Measured on
  2026-11-29 on the 4-core workstation, over three workers: in collection
  order, the basic tier took 396.6 s, its one failure was recorded 71 s in,
  and its slowest test (99.6 s) ran alone at the end. In this order, the
  same 1484 tests, the code differing by one line of `status`'s display,
  took 378.8 s. The failure was recorded 5 s in, and all three workers ended
  together. The slow tests, started side by side, slowed each other by 25 s
  of their time. A run in one process keeps the collection order.
- **IDs are plain everywhere.** The plugin takes xdist's `@group` suffix off
  every result relayed from a worker, before anything else reads it. So the
  terminal's summary, pytest's last-failed list (`run lf`), the log,
  `failed` and `status --fails` all carry IDs pytest accepts back.

### 4.7 Rerunning failures, and the working loop

- `run lf` reruns the last run's failures, in one process. It does so only
  when pytest's last-failed list names a test file in the checkout. When it
  names none, `run lf` runs nothing and says so; pytest's own
  `--last-failed` would run every test.
- The loop: run the tests of what changed and of what it touches, read
  `status --fails`, fix, and `run lf`. A whole tier runs at a milestone that
  reaches it, and starts with the failures its last run left (§ 4.6). So the
  fix is confirmed or refuted while the rest of the tier still runs.
- No conclusion is drawn from a truncated view: `status --fails` lists every
  failure, one line each.
- A failure in a test the change seems not to touch is checked against
  `HEAD`, in a throwaway `git worktree`, before it is called pre-existing.

### 4.8 The runner's own tests

`tests/basic/test_testrun.py` holds one test per row of the § 4.4 table, and
one per counting rule. They are built from logs in the record format of
§ 4.2: femkit's own format, so typed records are fair input.

The rules only a live run shows run a real pytest session, through the
plugin, or through the runner itself. The runner runs in process, its
progress folder moved into the test's own folder; or as a process of its
own, copied with its plugin into a folder of the test's own, so that it
keeps its log there. These rules are: a log is emptied only after `done`; a
teardown failure is recorded; a spread run reads as one run, with plain IDs
in pytest's last-failed list; a dead worker leaves the run `partial`; and
`run lf` with nothing to rerun runs nothing.

Each way a run can end has its test, each seen to fail without the rule it
holds:

- a runner killed alone: its lock stays held, and a second run is refused;
- a runner told to stop: pytest stops, `partial`;
- pytest killed under a live runner: `partial`, by a signal;
- a `conftest.py` that stops pytest before its plugin starts: `unusable`,
  the exit named;
- a file that fails to collect: `partial`, the file named;
- a hung test: `stalled`, the test named;
- a record that cannot be written: `unusable`, the count named;
- a console that cannot be written: the run goes on;
- a history entry that cannot be made: the run refused;
- a killed run's log and console text, kept whole by the next run.

The refusal of a session the runner did not start is tested on the suite's
own `conftest.py`. The discipline the runner holds has its tests too: one run
per checkout, no whole tier twice on the same code, a set of single tests in
one process, and a run ending on its log's reading.
