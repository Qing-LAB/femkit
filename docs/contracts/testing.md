# Testing — tiers, isolation, the runner, and what earns a test

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** test tiers and their boundaries, isolation of the person's
machine — a home of its own, femkit's shipped definitions tested through its
doors or its loader, no switch for a test — and its canaries, the admission
rule for a test, and the test runner —
its progress log, its one-run-per-tier-run lock and the states it reports

## The short version

| rule | § |
|---|---|
| **Four tiers**, one directory each: `basic` (no outside tool), `web` (the `web` environment), `field` (this machine's real manager and scheduler), `engine` (installed solvers) | 1 |
| Every test runs femkit with **a home of its own**, `FEMKIT_HOME` — the one mechanism every scratch run uses — and nothing else differs: no variable, branch or replaced name exists for a test | 2.1 |
| An operation reads its definitions from **its context**, which femkit fills from its shipped folder for every surface; a test that needs an edited definition makes its context by the same function with its own copy — another folder, the same code | 2.1 |
| A basic or web test cannot reach the person's home, a package manager, a scheduler or a solver: each is a **tripwire** that fails the test | 2.1 |
| **Canaries** measure the outcome: a run that changed the person's home, link, environments, manager or checkout fails | 2.2 |
| No test input is **typed-in output** of a solver, manager or scheduler; output is read where it is printed — in the field and engine tiers | 2.1 |
| A test exists only by naming the **failure it catches** that nothing else would; it says so, and which contract owns the rule, in its first lines | 3 |
| Tests assert **results through the API**, never text grepped from source or a rendered file | 3 |
| Scientific validation tests are **protected**: their design may change, their existence may not | 3 |
| `tools/testrun.py` streams every result to a **progress log** that outlives the run; a log holding an unfinished run is never wiped | 4.2 |
| **One run per tier run**: a second run of a tier run that is running is refused | 4.3 |
| `status` prints a count as a result **only** when the log proves one complete run, and says when that run was of other code | 4.4, 4.5 |

## 1. Tiers

| tier | answers | needs | directory |
|---|---|---|---|
| **basic** | does femkit decide and write what its contracts say? | the control environment only | `tests/basic/` |
| **web** | does the web surface serve, check and refuse what its contract says — and does the page, in a browser, draw and do what it says? | the `web` environment's Python — `femkit-web`'s, its prefix the one the manager names so ([`envs.md`](envs.md) § 1) — which holds flask (`env install web`; [`web.md`](web.md)); its browser tests its opt-in test tooling too (`env install web --with-dev-tools`) | `tests/web/` |
| **field** | does it work with **this** machine — its manager, its scheduler, its records? | this machine's manager (and network for a small package solve); on a cluster, its scheduler | `tests/field/` |
| **engine** | do the installed solvers give the right numbers, and does a real job run end to end? | installed engine environments; their CPUs and GPUs | `tests/engine/` |

- **Basic** drives operations the way a person does — load definitions, plan,
  observe states from records written by the real writers, prepare a job — and
  checks what comes back and what is written.
- **Field** first proves the toolchain on this machine: each default engine
  environment's packages, solved by the install's own `create` step and put
  through its own `toolchain` step (`tests/field/test_toolchain_on_this_machine.py`; [`envs.md`](envs.md)
  § 4.5), and probes the machine (`tests/field/test_job_probe.py`). Not built
  yet: a tiny environment from a test definition in `tests/field/data/`,
  walked through its states (`absent → ready`, a changed definition →
  `outdated`, an interrupted install → `incomplete` → resumed); a small job
  run through `run.sh` (J); on a cluster, asking the scheduler without
  submitting (`job launch --check`, M4).
- **Engine** runs `env validate` on installed engines and one real calculation
  per engine through `job launch`, checked against analytic or published
  values; and femkit's own programs that run inside an environment — the
  geometry stage's check, Gmsh's meshing, each engine's mesh converter
  ([`geometry.md`](geometry.md) §§ 5, 7, 8) — on the templates' geometries
  and on shapes whose measures are known exactly. It spends the machine's
  cores and runs on the person's word. Being built with the translation (plan § 4, T):
  `tests/engine/`.

- **The web tier's browser tests** (`tests/web/test_canvas.py`) drive the
  built page in a headless chromium through Playwright and pytest-playwright,
  the `web` environment's opt-in test tooling, which a plain install leaves
  out ([`envs.md`](envs.md) § 4.1). The tooling lives in the environment the
  tier runs in, not one of its own: the browser tests start the real server,
  so the process running them needs femkit's own imports and flask, which
  are the `web` environment's. The tier runs inside that environment through
  its own activation (§ 4.1), so the activation hook the browser step left
  points Playwright at the prefix's browser; the tests set nothing of it
  themselves. Each browser test skips, naming what to do, where the tooling
  cannot serve it — a package absent, or no browser in the prefix: `femkit
  env install web --with-dev-tools`; a browser present that cannot start —
  the system lacks the libraries a desktop browser needs, as on a cluster's
  login node: the launch's error, named as a host prerequisite — the runner
  counting each skip as every skip (§ 4.4); no other web test is touched.
  The developer tools are for a workstation. Not built yet (plan § 4, F).

A tier passes before the next is worth running.

## 2. Isolation

### 2.1 By construction

**A home of its own — the one mechanism.** Every test, in every tier, runs
femkit with `FEMKIT_HOME` set to a folder of the test's own
([`core.md`](core.md) § 3), and each variable `home.toml`'s withdrawn list
names unset, as the person's shell is once they unset theirs: the way every
run apart from the person's gives femkit a home, a check by hand among them
([`config.md`](config.md) § 2). The manual's tool runs each chapter's
session with a home folder of its own, `HOME`, and `FEMKIT_HOME` unset, so
femkit's home is that session's default place and what femkit prints reads as
the person's femkit prints it. Nothing else differs between a test's femkit
and the person's — the person's decision
([ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md) decisions
2–3). Not built yet (plan § 4, F).

- **No switch for a test in femkit's code.** A test changes only which
  folders femkit reads — its home, by `FEMKIT_HOME`; its definitions, by its
  context (below) — never a branch: femkit reads no variable only a test sets
  and takes no branch only a test takes. No
  test replaces a name of femkit's — a function, a constant, a list of the
  registry's — to change what femkit reads or does (§ 3). A test that needs another machine
  states it through what states a machine for the person: `PATH` and the
  stand-ins on it — a workstation is a `PATH` holding no scheduler kind's
  submit command — the manager named, a machine record, `config.toml`, the
  projects root and the files of the projects in it.
- **Definitions through the context, filled by one function.** Every
  operation reads femkit's definitions from its context alone,
  `Context.definitions` ([`api.md`](api.md) § 2.4), through the one loader
  ([`definitions.md`](definitions.md) § 2.2); femkit fills it by one
  function, `Context.from_process`, from its shipped folder, `femkit/data/`,
  for every surface — the command line, the page's server, a job's own
  femkit — and no variable, setting or option fills it otherwise
  (`FEMKIT_DEFINITIONS_DIR` is withdrawn). A test that needs an edited
  definition copies the shipped definitions into its folder, edits the copy
  as its files hold it, builds its context by the same function with that
  folder, and drives the operation through the registry as a surface does —
  or hands a surface's adapter that context — the same code reading another
  folder, as a home of its own is the same code reading another home (the
  person's choice, [ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md)
  decision 3). So a test
  proves an operation follows a declaration — a state table's rows, a stage
  kind's slots, a layout's kinds — by changing the declaration and seeing the
  operation follow it. A rule the loader alone decides — a definition it
  refuses, a check across files — is tested on the loader's answer, handed
  the same folder. A femkit process femkit itself starts — the page's
  server, a job's walk — fills its own context from the shipped folder: what
  a test proves with definitions of its own, it proves in the process it
  drives.

No test reads or writes the person's home, link, records or
projects, and only the engine tier reaches the person's environments: on the
person's word, through their own manager, which names each by its name,
`femkit-<name>` ([`envs.md`](envs.md) § 1) — its `HOME` a folder of the test's
own — and `env validate` writes each prefix's check results there exactly as it
does for the person. That is the one thing a test writes into the person's
environments: no test installs into, delivers into, cleans or rebuilds one —
what "never changes them" means for a run under another home
([`core.md`](core.md) § 5). In that tier the environments canary (§ 2.2)
watches `conda-meta/` and the manifest, not the check results. The kit's helpers act
only inside a test: called from a script of one's own, outside this isolation,
they refuse before anything runs, since femkit's home would then be the
person's own.

In the **basic** and **web** tiers, `PATH` starts with a directory of
tripwires for every outside program femkit can start. With every scheduler
kind's commands among them and every job variable cleared, these tiers stand on
a SLURM login node, as femkit observes one; that is stated beside the tripwires
and checked before each test, so a change to them never moves every test to
another machine unseen. The tripwires cover the managers, MPI and
scheduler commands, CMake and CTest, `nvidia-smi`, and every executable an
environment definition names — the solvers, and the `web` environment's
Node.js. A tripwire logs its call and exits 97; a test that reached one
fails, naming the call. `FEMKIT_ENV_MANAGER` points at a tripwire too. No
scheduler kind's job variables are set, so the basic tier gives the same answers
run inside an allocation as anywhere else.

No tier feeds a reader text typed by hand as if a solver, manager or scheduler
had printed it. A reader is tested on real output, in the tier that produces it.
One exception, the person's decision: output measured from the real program
that this machine's field tier cannot produce — another version's answer, a
compiler the system killed — may stand in the basic tier, quoted as measured,
with the program and its version, or the machine it came from, noted beside
it.

### 2.2 Canaries — the outcome, measured

Isolation by construction is a claim; five session-wide canaries measure it.
Each fingerprints something of the person's when the run starts and again when
it ends, and a difference fails the run, naming what changed:

| canary | fingerprint | catches |
|---|---|---|
| home | the person's real home — `FEMKIT_HOME` as the shell the run starts from sets it, else its default ([`config.md`](config.md) § 2): every file under its `config/`, with names, sizes and modification times; and each entry within two levels of each of its other folders, with its modification time — anything made deeper changes its folder's | a test writing past its own home: a setting, a record, a run's log, a download, a server's files or a lock |
| link | the person's `femkit` link and its folder, where the record beside the launcher in the person's control environment says the install script linked it — its prefix asked of the person's manager before the isolation, as the environments canary's is — else the default `home.toml` declares ([`envs.md`](envs.md) § 7): the folder's entries, with their modification times | a test that ran the install script without a link folder of its own |
| environments | for each environment femkit manages here — `femkit` and each `femkit-<name>`, its prefix the one the person's own manager names so, asked once before the run's isolation ([`envs.md`](envs.md) § 1): entry count and modification time of its `conda-meta/` and `.femkit/` | a test that reached the real manager and installed into, or removed, an environment |
| checkout | the code digest of § 4.5 | a test writing into the repository — or a person editing it while a run is going |
| manager | the person's own package manager: the modification times of its list of environments (`~/.conda/environments.txt`) and of the package caches it names (its `pkgs_dirs`), asked of it once before the run's isolation, never formed from where its executable lies | a test that reached the person's manager — their cache filled, a test's prefix registered as theirs (`envs.md` § 4.4) |

- The person's real home and link are resolved once, before the run's own
  isolation is set; no test can move them. Not built yet (plan § 4, F).
- A canary that cannot read its side (no git, an unreadable directory, no
  manager named in the shell the run starts from to ask where the person's
  environments and caches are) does not pass: it warns that it is
  **disarmed**, so "no alarm" and "no canary" never read alike.
- A canary fires in the session's teardown. The runner records that as a
  failure (§ 4.4), never as a clean run. The fix is always in the test that
  reached out, never a relaxed canary.

## 3. What earns a test

- **Admission.** A test names a failure it would catch that no other test,
  type or validator already makes impossible. Unifying an API should remove
  tests, not add them.
- **First lines.** Its docstring states that failure and the contract section
  owning the rule. A rule no contract states is not tested; it is first written
  into its contract or dropped.
- **Tests check the API.** A test asserts on what an operation returns, the
  records and files it writes, and the outcome of running what it generated —
  through the interfaces femkit offers, never by reading source code or
  grepping a rendered file for a line.
- **Through femkit's own doors, from one kit.** A test reaches femkit as a
  person or a surface does: an operation through the registry, an outside
  program through a stand-in on `PATH` or named by `FEMKIT_ENV_MANAGER`, a
  terminal through a pseudo-terminal — never by calling or replacing a private
  name of femkit's (one with a leading underscore). What tests share — a
  context, an operation called as a surface calls it, a lock held by another
  process, an environment left as an install leaves it, a machine record, part
  schemas and checks of a test's own registered as a package's are, a projects
  root, a copy of a template and a file of it changed, each fixture more than
  one file uses — is written once, in `tests/kit.py`; a test file takes it
  from there, never from another test file nor a second copy of its own, and
  never replaces a name of femkit's (the registry's list of part modules
  among them) to change what femkit reads.
- **The code's discipline is the review's.** Rules about the code itself — the
  one-way rules and the layers ([`framework.md`](framework.md) § 1), no
  duplicated or hand-made code, the page naming no field
  ([`web.md`](web.md) § 12) — are held by design where it can hold them, and
  by each milestone's independent review, which reads the source against them
  ([`../process/conventions.md`](../process/conventions.md) § 1). No test reads
  code — the person's decision — with one exception, theirs too: a
  generated file is checked against its source — the reference pages rendered
  again and compared ([`definitions.md`](definitions.md) § 2.3), the page's
  bundle against the hashes of its sources ([`web.md`](web.md) § 3) — so a
  change made without regenerating fails; and the manual is held to what
  femkit does: every example it marks as run is run through the command line,
  as the person types it, in a temporary projects root, in its chapter's
  order, and must print what it shows; every command and option it names is
  one femkit has; every command femkit has appears in it; every link resolves
  ([`../README.md`](../README.md) § 3.1).
- **Colours a person must tell apart are measured, never judged by eye.**
  The colour-blind preset promises that every colour carrying meaning by
  its colour alone stays apart, within its set, for a person blind to some
  hues — the sets [`web.md`](web.md) § 10.3 reads from the page
  declaration, read so by the test too. The test simulates each
  colour as that person sees it — protanopia and deuteranopia, by the matrices of Machado, Oliveira
  and Fernandes (2009, *IEEE Trans. Vis. Comput. Graphics* 15(6), 1291–1298)
  at full severity, applied to linear sRGB — and holds every pair within one
  set, in each scheme, to a CIEDE2000 colour difference (ΔE₀₀, CIE 142-2001;
  Sharma, Wu and Dalal 2005) of at least a stated minimum, its value and its
  basis written beside the test. Not built yet (plan § 4, F).
- **Proven to fail.** Before a test is trusted, the rule it guards is broken in
  the code and the test is seen to fail.
- **Retired with its design.** When a design is replaced, its tests are deleted
  and new ones are written from the new contract.
- **Science is protected.** A test asserting a physical result — an analytic
  benchmark's exact answer held within its accuracy tolerance, a tolerance
  with a stated source — stays; its
  design may change, its existence may not.
- **Every failure is real.** A red test is diagnosed against its contract and
  fixed in the code or the test; none is skipped, filtered out or called flaky.

## 4. Running the suite — `tools/testrun.py`

### 4.1 Commands

```bash
python tools/testrun.py run basic                  # the default tier, over the cores
conda run -n femkit-web python tools/testrun.py run web   # inside the web environment, through its own activation (mamba's `run` likewise)
python tools/testrun.py run field                  # this machine's manager/scheduler
python tools/testrun.py run engine                 # installed engines, on the person's word
python tools/testrun.py run tests/basic/test_x.py  # a targeted set: the tier run `custom`
python tools/testrun.py run lf                     # only the last run's failures
python tools/testrun.py status [TIER_RUN] [--fails]  # what each tier run's log supports saying
python tools/testrun.py failed TIER_RUN            # failed test IDs, to pass back to pytest
```

The runner runs from the repository root in the control environment and is
started in the background. A pytest plugin, `tools/progress_plugin.py`, writes
the log. What it keeps one log and one lock for is a **tier run**: a tier,
`custom` — a targeted set — or `lf`.

The runner and its plugin use the standard library and pytest only, and import
nothing from `femkit`: the instrument that reports femkit's failures must keep
working when femkit is broken. They follow the framework's state-machine rules
all the same ([`framework.md`](framework.md) § 3, [`core.md`](core.md) § 7): state read from a log, one
closed table, one lock per subject.

### 4.2 The progress log

Each tier run has one log, `.test-progress/<tier run>.jsonl`, in the checkout and
ignored by git — a stable path any shell or session can read, never a temporary
file. The plugin appends one record per result and flushes it at once, so the
log is current while the run is going. pytest's own output is no substitute:
a pipe buffers it until the process exits, and a `tail` cuts the failure list
short.

| record | written | fields |
|---|---|---|
| `start` | when the run begins | `pid`, `time`, `code` (§ 4.5), `asked` (pytest's arguments) |
| `collected` | once, when the run's tests are known | `n` |
| `test` | a test's call; a setup that failed or skipped; a teardown that failed (ID suffixed ` [teardown]`); a worker crash | `nodeid`, `outcome` (`passed`, `failed`, `skipped`, `xfailed`), `reason`, `duration` |
| `collect` | a file that failed to import, or skipped itself whole | `nodeid`, `outcome`, `reason` |
| `done` | when pytest exits | `exitstatus` |

Every record carries `run`, the ID of the run that wrote it, and `time`. A
`reason` is the last line of a failure's text, or the skip or expected-failure
reason.

- **A log outlives its run.** A new run empties the log only when its last
  record is `done`. Otherwise — a run still writing, or one that was killed —
  the new run appends its own `start` after it: the older records are evidence
  and are never wiped. `status` reads the last generation, from the last
  `start`.
- **One writer.** A run spread over workers (§ 4.6) is written by the one
  process the runner started; the workers stay silent and their results are
  relayed to it, so the log reads exactly as a one-process run's.
- **The full text.** The run holding the tier run's lock (§ 4.3) also keeps
  pytest's own console output of its last run at `.test-progress/<tier run>.out`: the full
  tracebacks, and whatever never becomes a record (§ 4.4, `unexplained`).

### 4.3 One run per tier run

Two runs of one tier run writing one log make its counts meaningless: more tests
"ran" than were collected, two runs' failures mixed, the first run's `done`
reported while the second still runs. So `run` takes an exclusive `flock` on
`.test-progress/<tier run>.lock` and holds it for the run's life. The kernel
releases it however the process ends — normally, on Ctrl-C, when killed — so
there is no stale lock to detect or clean up. The lock file holds the holder's
pid only so a refusal can name it; nothing is decided from it.

- A second `run` of a tier run that is running is **refused** (exit 2), naming
  the holder and `status <tier run>` to watch it.
- `--force` runs anyway and says so: both runs append to one generation, which
  `status` reports as `interleaved`; once both have ended, the tier run's next run
  starts a clean log.
- Different tier runs run side by side, each with its own log and lock.
- A part of a tier — files named after a tier, or any targeted set — is the
  tier run `custom`, never logged under the tier's name: twelve tests are not the
  basic tier. `status` shows what was asked.

### 4.4 What `status` may say

A tier run's state is observed from its log's last generation each time `status`
runs, by one closed table. The rows are checked in order; the first that
matches is the state.

| state | observed when | counts printed as a result? |
|---|---|---|
| `no-data` | no log | — |
| `running` | no `done` and no `collected` — collecting the tests; the writer's pid exists and the log changed within the silence limit | progress only |
| `unusable` | no `start` (the file was cut under a writer), or no `collected` (collection never finished) | no |
| `interleaved` | records from more than one `run` | no |
| `partial` | `done`, but fewer tests ran than were collected | no |
| `unexplained` | `done` with a non-zero exit and no failure recorded — a canary, an internal or a plugin error; read `<tier run>.out` | no |
| `done` | `done`, every collected test accounted for | yes |
| `running` | no `done`; the writer's pid exists and the log changed within the silence limit | progress only |
| `abandoned` | no `done`; the writer's pid is gone, or the log has been silent past the limit | no — a fragment |

- **`ran` counts distinct test IDs, not records.** A teardown failure or a
  crash reported against a test that already has a record is a failure, never
  a second test.
- **A file that fails to collect is a failure**: counted in FAIL, named by
  `--fails`, never counted in `ran`.
- **A skip is not a pass, and an expected failure is neither.** Each is counted
  apart and listed by reason. An expected failure that passes fails the run
  (`xfail_strict`).
- **The exit code outranks the counts.** A non-zero exit with nothing recorded
  as failed is `unexplained`, never `FAIL 0`.
- **A pid only rules a writer out.** A missing process settles it; a live pid
  does not, because pids are reused. The log's own clock decides: a log silent
  past the limit (30 minutes, far above the slowest single test) belongs to a
  run that is not writing any more. Calling a live run dead is the worse error,
  so the limit is generous.
- `status` exits non-zero when any tier run it shows cannot be trusted:
  `unusable`, `interleaved`, `partial`, `unexplained`, `abandoned`, or a
  `done` of other or unknown code (§ 4.5).

### 4.5 Which code a result is about

`start` records a digest of every file git would keep — tracked, and untracked
but not ignored — by name and bytes, a link by its target, computed with the
person's git settings left out. `status` recomputes it for each `done`:

- the same digest: the result is about the code in the checkout;
- a different one: `done, on other code` — it is not today's result;
- none could be computed: `done, on unknown code`.

A commit changes no bytes, so a result stays valid across it. `status` also
prints when each run started, so a repeated run of unchanged code can be seen
to tell nothing new; the runner never skips one on its own.

The checkout is not edited while a run of it is going: the result would be of
neither version. The checkout canary (§ 2.2) compares this digest at the run's
start and end and fails a run whose files changed under it.

### 4.6 Spreading a run over the cores

`basic` runs over pytest-xdist workers — by default a quarter of the cores, at
most 8; `--workers 1` is one process. `field` and `engine` always run in one
process, one test at a time, so no two installs or calculations compete for the
machine.

- A file whose tests share a fixture wider than one test runs whole, in order,
  in one worker (`--dist loadgroup`, the group named by the file's
  `xdist_group` mark).
  Every other test runs on whichever worker is free.
- A worker that dies ends the run (`--max-worker-restart 0`). The test it was
  running is recorded as failed with the crash as its reason; the tests no
  worker reached leave `ran` short, and the run reads `partial`.
- A test's ID and its place in the collection never depend on the process —
  no clock, pid, random draw, unsorted set or temporary path in its
  parameters — because xdist refuses a run whose workers disagree.
- A targeted set is handed to pytest ordered by directory, so a subdirectory's
  `conftest.py` binds every file in it.
- IDs are reported without xdist's `@group` suffix, so `failed` and
  `status --fails` print IDs pytest accepts back.

### 4.7 Rerunning failures, and the working loop

- `run lf` reruns the last run's failures, in one process, and only when
  pytest's last-failed list names a test file in the checkout. When it names
  none it runs nothing and says so; pytest's own `--last-failed` would run
  every test.
- The loop: run the tests of what changed and of what it touches, read
  `status --fails`, fix, `run lf`. A whole tier runs at a milestone that
  reaches it.
- No conclusion is drawn from a truncated view: `status --fails` lists every
  failure, one line each.
- A failure in a test the change seems not to touch is checked against `HEAD`
  in a throwaway `git worktree` before it is called pre-existing.

### 4.8 The runner's own tests

`tests/basic/test_testrun.py` holds one test per row of the § 4.4 table and
per counting rule, built from logs in the record format of § 4.2 — femkit's own
format, so typed records are fair input. The rules only a live run shows run a
real pytest session through the plugin: a log is emptied only after `done`, a
teardown failure is recorded, a spread run reads as one run, a dead worker
leaves the run `partial`, and `run lf` with nothing to rerun runs nothing.
