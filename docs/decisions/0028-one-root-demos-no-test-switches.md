# ADR 0028: one root for femkit's files; demos in the projects root; no switch for a test

**Role:** ADR

**Status:** accepted (2026-11-29), the person's, its five decisions answered
that day; built, but decision 5, which comes with T's slice 5 (plan § 4,
T). It amends
[ADR 0027](0027-the-translation.md) decision 18: the benchmark projects are
the demos; and it amends
[ADR 0001](0001-project-name-femkit.md): femkit's user directories are one
folder, femkit's home; and [ADR 0015](0015-the-persons-files.md) decision 1:
a demo, femkit's, is replaced — the person's changes to it with it — only
through a plan that names each, on the person's yes

**Authority:** the reasons and the alternatives only;
[`config.md`](../contracts/config.md) § 2, [`core.md`](../contracts/core.md)
§ 3, [`testing.md`](../contracts/testing.md) § 2,
[`definitions.md`](../contracts/definitions.md) § 2.2,
[`projects.md`](../contracts/projects.md) §§ 1, 4, 7,
[`envs.md`](../contracts/envs.md) §§ 5, 7.3, 8,
[`models.md`](../contracts/models.md) §§ 2, 6.3 and
[`web.md`](../contracts/web.md) §§ 4, 8.6 own the rules

## Context

femkit kept its files in six folders, each chosen by its own variable, else by
an XDG variable, else by a default: `FEMKIT_CONFIG_DIR`, `FEMKIT_DATA_DIR`,
`FEMKIT_CACHE_DIR`, `FEMKIT_STATE_DIR`, `FEMKIT_RUNTIME_DIR` and
`FEMKIT_BIN_DIR`. A demo server was started for the person with four of the
six pointed at a scratch folder and two not: its lock went to the person's own
data folder, its pidfile and token to the scratch folder, and the person's
`femkit serve status --port 8010` read `starting` with no token — the lock
held, no pidfile naming its holder (web.md § 4, rule 5). Nothing was wrong
with the server's design: several servers, on several ports, already run side
by side. What broke was that one femkit's folders could be split between two
places.

The tests isolated the person's machine the same way, by setting every one of
the six; and they could point femkit at an edited copy of its definitions by a
seventh variable that only a test set, `FEMKIT_DEFINITIONS_DIR`. Every project
template was copied by `project new --from` into a project of the person's;
none was there to look at before they made one.

The person, 2026-11-29:

> "first, our design allows multiple server running so there is no … need to
> reinvent wheel, second, one root would solve the split of dir, and all dir
> should derive from there (except possibly PROJECT_ROOT?). last, your tset,
> scratch, whatever should not be a hack to the framework otherwise there will
> be potential discrepancy and you are maintaining two logics and comparing
> apples with orange or two different apples. last, demos should exist in
> project dir as demos and user should be able to view them (you have used
> "created from example" feature in the main server, which i think is fine but
> user should be able to view demo already?)"

and, asked, chose the default home `~/.local/share/femkit`, a test's edited
definitions reaching an operation through its context — "Context through the
loader" — and a demo replaced when femkit's template changes.

## Decision

1. **One root.** One variable, `FEMKIT_HOME`, names femkit's home; unset, it
   is `~/.local/share/femkit`, and no XDG variable is consulted. Every folder
   femkit writes on its own account derives from it: `config/`, `locks/`,
   `cache/`, `state/`, `run/<host>/`. The other directory variables are
   gone, with no alias, and nothing reads them. Outside the home lie exactly two things: the
   projects root, `paths.projects`, as before; and the `femkit` link on the
   person's path, which `env bootstrap` writes in the folder its `--bin`
   option names, else `~/.local/bin`, recording where beside the `femkit`
   command it links, in the control environment's prefix
   (`<prefix of femkit>/.femkit/control.link`, [`envs.md`](../contracts/envs.md)
   § 8) — never in the home, since the link is the account's, one per
   machine, as the control environment is, and every home reads the same
   record — `FEMKIT_BIN_DIR` read by nothing. The home's rule is one
   shipped file. femkit reads it; the install script reads it from the data
   femkit writes for it, since the shell parses no TOML (the person,
   2026-12-08: "shell setup the framework, and let the best tool do the
   right job"; [`envs.md`](../contracts/envs.md) § 8). `FEMKIT_HOME`
   crosses every clean start. femkit has no released version, so no files
   or settings of an earlier one exist to protect: the old variables and
   places are simply not read, and femkit carries no code for them (the
   person, 2026-11-30: "no need to migrte. everything is new and we have no
   official version of anything").
2. **One logic for every run.** A test and a check by hand each give femkit
   a home of its own by `FEMKIT_HOME`, and the manual's tool a home folder of
   its own, `HOME`, with `FEMKIT_HOME` unset; nothing else differs. The canaries watch the person's real home and link.
3. **No switch for a test in femkit's code.** `FEMKIT_DEFINITIONS_DIR` is
   withdrawn. The definitions an operation reads are its context's — one
   field, filled by one function from femkit's shipped folder for every
   surface, the command line, the page and a job — and a test that needs an
   edited definition builds its context by the same function with its own
   copy: the same code reading another folder, as a home of its own is. The
   person chose this, "Context through the loader", over a test of the loader
   alone, so every test that proves an operation follows a declaration keeps
   proving it. femkit's code reads no variable only a test sets, takes no
   branch only a test takes, and no test replaces a name of femkit's.
   `FEMKIT_ENV_MANAGER`, which the install script sets for the person, and the
   variables a run script sets for its own programs — `FEMKIT_WALL_S`,
   `FEMKIT_LAUNCHED_BY`, `FEMKIT_JOB_STARTED` — are the product's own.
4. **Demos in the projects root.** femkit places each of its project templates
   in the projects root as a demo, `<projects>/demos/<template>` — an
   ordinary project the person opens, checks and runs, which `project list`
   and the page's project cards say is a demo. `project demos [NAME…]` is
   the one placer: with no name it places every missing demo and replaces
   every out-of-date one; one the person changed, femkit's example
   unchanged, it replaces only when named. `env bootstrap`, below the
   projects domain, ends naming it. When femkit's template changes, femkit
   replaces the demo, but only through `project demos`' plan and apply: the
   plan names what replacing moves aside — the person's changes, runs,
   results and cases — and where, and waits for the person's yes ("femkit
   replaces it … showing first what it removes … and waiting for your
   yes"). Replacing moves aside, never deletes (the person, the same day:
   "move runs aside"): every file not the shipped example's goes, as it
   stood, into the folder the layout declares inside the demo,
   `replaced/<moment>/`, so raw solver output is retained and a proof's
   evidence still exists. femkit knows a demo is
   out of date by the template's digest recorded in the demo's `.femkit/`
   when it was placed, against the shipped template's; `project list` says so
   and names the command. `demos/` is femkit's: a project of the person's is
   never placed or replaced there. Copying an example into a project of the
   person's, `project new --from`, stays.

5. **The demos are the benchmark projects — one place** (the person, the
   same day, asking "so the demos now stay in two places?" and choosing one
   place). `formulation verify --engine E` preps the study of each benchmark
   its formulation names in that template's demo, `demos/<template>`;
   `benchmarks/<formulation>/<benchmark>` is withdrawn. Before it preps, it
   holds each such demo to femkit's shipped template by the demo's record —
   each placed file's SHA-256 — and places none: a demo missing, out of
   date, changed or no demo of femkit's is refused, naming `project demos
   <template>`. `formulation record` refuses, `benchmark-changed`, a
   benchmark whose demo differs from what was placed, naming the same. The rule that a
   second verify never overwrites a file the person changed
   ([ADR 0027](0027-the-translation.md) decision 18) is withdrawn. femkit's
   templates stay inside its package, never edited.

## Alternatives not chosen

- **Moving the server's lock beside its pidfile** — what was first proposed
  after the demo server: it mends one pair of the six folders and leaves the
  split possible; servers already run side by side.
- **Keeping the per-folder variables beside `FEMKIT_HOME`**, or an alias for
  each: a second way to choose a place, and the split again.
- **The XDG layout, kept as the default** — the person chose one folder,
  `~/.local/share/femkit`.
- **Refusing a shell that still sets an old variable, or the old default
  folders left behind, with a section of the manual on moving them**: code
  and text for an earlier layout no released version ever had; the person
  declined it on 2026-11-30.
- **A test's definitions by a variable** — what came before: a second logic
  inside femkit, read by tests alone, and a test of femkit pointed elsewhere
  than the person's femkit is.
- **A test of the loader alone**, the operation tested only on the shipped
  definitions: some twenty-five tests that prove an operation follows a
  declaration — a state table's rows, a stage kind's slots — could no longer
  prove it.
- **A demo never replaced**, or replaced file by file keeping the person's
  changes, as femkit's shipped materials are offered and the benchmark
  projects are copied again: the person chose replacing, shown first.
- **Demos only through "create from example"**: the person wanted them there
  to look at before any project of theirs exists.
- **The benchmark projects in a folder of their own**, `benchmarks/`, beside
  the demos: two copies of one template under one root, which the person
  asked about and declined.

## Consequences

- `femkit/data/home.toml` holds the variable, its default and each folder's
  place under the home, read by `core/dirs.py`
  and the install script alike; `config path` shows the home, what chose it,
  its folders and the projects root, and `doctor` the link.
- A socket path too long for a Unix socket is shortened by giving femkit's
  home a shorter path, since every folder derives from it.
- Every lock stays in its home, and each promise holds within one home; no
  lock lies in a place every home shares, femkit having one user. A second
  home never installs into, delivers into, cleans or rebuilds the person's
  environments, and never writes the person's projects root; the engine
  tier's `env validate`, on the person's word, records its check results as
  it does for the person. The person accepted this on 2026-11-30, asked
  whether two homes on one machine need a lock they share: no machine-wide
  lock place — a second home only reads the person's environments.
- Each test that pointed femkit at an edited copy of its definitions keeps
  what it proves: it builds its context with the copy; a workstation is
  stated by a `PATH` with no scheduler's submit command on it, not by a
  definition deleted. A femkit process femkit itself starts — the page's
  server, a job's walk — fills its own context from the shipped folder.
- No function of femkit's exists for a test alone. What a lower layer is
  handed from above at femkit's start is registered by name — a part
  module's `Registration`, and what a domain hands the jobs domain, its
  makers, the project a launch folder lies in and the step a machine's
  setup ends with, in one declared shape, `jobs.makers.HandDown` — and the
  same name registered again replaces what it registered; a test registers
  its own under a name of its own and, at its end, that name with nothing,
  by the same calls, so what it added never reaches another test, and no
  `unregister` is kept. The web server's application and its HTTP server
  are handed every value by their caller — the operations, the repository
  the viewer shows, the threads and the read limit — the server's child
  passing femkit's own, a test its own: no default a test alone overrides.
- `catalogue.data_root()` is withdrawn into the context: the catalogue's
  loaders, the layout's, the page's, the theme's and the jobs catalogue's
  each read under `ctx.definitions`.
- `project demos` joins `project new` in the `projects` domain, the one
  command that places or replaces a demo, its states a declared table; `env
  bootstrap`, below it, ends naming it, the step the `projects` domain hands
  down at femkit's start in that one shape, checked against the registry. A demo's record and the global library's seed record are one
  shape with one reader and writer, `projects/placed.py`; the layout gains
  `[folders.replaced]`.
