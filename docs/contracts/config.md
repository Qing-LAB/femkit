# Configuration — what is set, what is measured, and where each lives

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the homes of every non-source file femkit reads or writes —
femkit's one root, `FEMKIT_HOME`, and the two places outside it — who writes
each, how each is found, and the user configuration, the page's theme the
person chooses among it

## The short version

| rule | § |
|---|---|
| Information has **five homes**: shipped definitions, user configuration, machine records, install records, run files. Each has one kind of writer | 1 |
| Nothing a person sets and nothing a machine reports is in the repository; it lives under femkit's home, in the person's own account | 1, 2 |
| **One root**, femkit's home: `FEMKIT_HOME`, else `~/.local/share/femkit`. Every folder femkit writes on its own account derives from it; outside it lie only the projects root and the `femkit` link. A file is read from its one place only; files are never merged — but the person's theme, the one declared overlay over femkit's (§ 3.3); `config path` says what chose the home | 2 |
| A test and a check by hand each give femkit a home of its own by `FEMKIT_HOME`, and the manual's tool a home folder of its own, `FEMKIT_HOME` unset; nothing else differs | 2 |
| `config.toml` holds **how femkit itself behaves on this machine**, the person's choices: the projects root, CUDA targets, build jobs, the MPI launcher, the activation preamble and command, the largest upload — never what a project, a study or a job needs, which lives with it, and never where an environment lies, which is the package manager's ([`envs.md`](envs.md) § 1) | 3.1 |
| Each key's **help**, what its **absence** means and the **question** `config init` asks for it are declared once, on its field of `UserConfig`; the template's comments, the questions, `config show` and the reference page read them there | 3.1, 3.2 |
| How a job's shell gets ready on a machine and enters an environment (`activation.preamble`, `activation.command`) has **no default**: `config init` asks for both on a terminal and proposes nothing; no record is written and no job prepared until both are stated | 3.1, 3.2 |
| A **default is never written**: `build.jobs` unset means the CPUs this process may use, never a number fixed into the file | 3.2 |
| A **machine record** holds **facts**, written only by `job probe` on that machine; a choice is never measured into it, only copied. Its contents are [`jobs.md`](jobs.md) § 9 | 1 |
| The repository ships **templates**; `config init` turns them into the person's files and never overwrites what a person set | 3.2 |
| The page's **theme is the person's to choose**: `<config>/theme.toml`, in the shipped theme's own format, laid over it | 3.3 |
| `config init` writes **three files to copy from** — the settings file's template, femkit's theme and a colour-blind preset, `*.toml.default` — where one is absent or differs, each reported `created`, `kept` or `rewritten`, and femkit never reads them | 3.2, 3.3 |

## 1. The five homes

| home | holds | lives in | written by |
|---|---|---|---|
| shipped definitions | `channels.txt`, `control.txt`, `units.toml`, environments, manager and scheduler kinds, templates | the repository, `femkit/data/` | a femkit change, reviewed ([`definitions.md`](definitions.md)) |
| user configuration | choices for this machine; the page's theme the person chose; the three files of femkit's defaults the person copies from, never read | `<config>/config.toml`; `<config>/theme.toml`; `<config>/*.toml.default` | the person, through `config init` / `config set`; the person alone, by hand (§ 3.3); `config init` (§ 3.2) |
| machine records | measured facts of a machine | `<config>/machines/<name>.toml` | `job probe`, run on that machine ([`jobs.md`](jobs.md) § 9) |
| install records | what was installed and what its checks showed | inside each prefix, plus package locks under `<locks>` | the installer and validator ([`envs.md`](envs.md) § 4) |
| run files | a calculation's request, scripts and runs | the calculation folder | its writers as the jobs domain's catalogue declares them ([`jobs.md`](jobs.md) § 1.1) |

A writer never writes another's home: a probe never writes a choice, `config
set` never writes a fact, and preparing a job never edits configuration.

The repository holds none of the last four: no home path, host name, user name,
device model, site name or credential appears in a committed file.

## 2. femkit's home, and the two places outside it

**One root.** Everything femkit writes on its own account lies in one folder,
**femkit's home**, `<home>`: the folder `FEMKIT_HOME` names, else
`~/.local/share/femkit`. No other variable chooses a place, and no XDG
variable is consulted — the person's decision
([ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md)
decision 1).

| folder | holds |
|---|---|
| `<config>` = `<home>/config/` | what a person set and what a probe measured: `config.toml`; the page's theme the person chose, `theme.toml`, optional (§ 3.3); the three files `config init` writes for the person to copy and never reads, `config.toml.default` (§ 3.2), `theme.toml.default` and `theme-colorblind.toml.default` (§ 3.3); `machines/`; the web server's secrets, `secrets/` ([`web.md`](web.md) § 5; not built yet, plan § 4, M7's remainder) |
| `<locks>` = `<home>/locks/` | subject locks, `<locks>/<subject>.lock` ([`core.md`](core.md) § 5); package locks, `<locks>/<environment>/<install fingerprint>.txt` ([`envs.md`](envs.md) § 4.3) |
| `<cache>` = `<home>/cache/` | what femkit can make or fetch again, and may be emptied at any time: source archives, `sources/`; the page's build folder and npm's cache, `frontend/` ([`web.md`](web.md) § 3); the definitions' computed values, `definitions/` ([`models.md`](models.md) § 3) |
| `<state>` = `<home>/state/` | operation logs ([`core.md`](core.md) § 6): what each install, check and probe did, kept until the person deletes them; the web server's logs, `<state>/logs/` ([`web.md`](web.md) § 4); the address of each job launched from this machine, `<state>/jobs/` ([`jobs.md`](jobs.md) § 5.4) |
| `<runtime>` = `<home>/run/<host>/` | a running web server's pidfile, token and socket ([`web.md`](web.md) § 4); its sign-in session records, not built yet (plan § 4, M7's remainder). Keyed by the host, since a home on a shared file system is seen by every login node |

A log is not a cache: emptying `<cache>` loses nothing but what femkit makes
or fetches again, so the logs live apart from it, in `<state>`.

**Outside the home, exactly two things**, each with its own owner:

- the **projects root**, `paths.projects` in `config.toml` (§ 3;
  [`projects.md`](projects.md) § 1) — the person's research data, wherever
  they keep it, demos among them;
- the **`femkit` link** that puts the command on a shell's path, the
  account's, written by the install script alone; where it lies, its
  default and its record are [`envs.md`](envs.md) § 7's.

Where an environment lies is the package manager's ([`envs.md`](envs.md) § 1):
no folder of femkit's holds one.

- **One file, two readers.** The home's rule is data, `femkit/data/home.toml`:
  the variable, `FEMKIT_HOME`; the default, `.local/share/femkit` under the
  home folder; each folder's place under the home; and the folders `config
  path` lists every file of, `<config>` — of the others it lists the top
  level — this
  section the one home of what the file holds, its model `HomeRule`
  (`core/homerule.py`) the one home of its fields, which `schema check`
  holds it to: each key the install script reads marked `line` in that model
  ([`core.md`](core.md) § 2) and written as `key = value` on its one line,
  since the script reads them without a TOML parser, any other layout refused
  when the rule loads. Its readers read that one file, holding no
  copy of their own — `core/dirs.py`, by that model through the one TOML
  reader, once a process, when first asked, never at import
  ([`core.md`](core.md) § 3); `scripts/install-env.sh`, which needs the home
  before Python runs, for the control environment's lock in `<locks>`
  ([`envs.md`](envs.md) § 7); and `tools/manual.py`, which reads the data
  file, importing nothing of femkit's, to unset the home's variable in a
  session — the one list of them is
  [`definitions.md`](definitions.md) § 2.2's, as `naming.toml`'s and
  `process.toml`'s readers are.
- **How the home is read.** An empty `FEMKIT_HOME` is unset — an empty value
  is not set — so the default applies; `~` is expanded, and a path still
  relative is refused, naming the variable, so no file is read from the
  working directory (`dirs.folder_from`). No two files of one kind are
  combined: each file is read from its one place — the one exception the
  person's theme, a declared overlay over femkit's shipped one (§ 3.3;
  [ADR 0029](../decisions/0029-the-persons-theme.md)).
- **`FEMKIT_HOME` crosses every clean start**, so every program femkit
  starts, the web server's
  supervisor and child, a check, a run script and what it starts, writes into
  the home it was started with (`process.toml`, [`envs.md`](envs.md) § 4.4).
- **One logic for every run.** A test and a check by hand each give femkit
  a home of its own by setting `FEMKIT_HOME`; the manual's tool gives each
  session a home folder of its own, `HOME`, with `FEMKIT_HOME` unset, so
  femkit's home is that folder's default place; nothing else differs:
  femkit reads no other variable for it and takes no branch for it
  ([`testing.md`](testing.md) § 2.1). What a second home
  must never do to what it shares with the person's — the manager's
  environments, the projects root — is [`core.md`](core.md) § 5's.
- **`femkit config path`** prints the home and what chose it — `FEMKIT_HOME`
  or the default — each folder of it and what it holds, as the home's rule
  says — every file under `<config>`, the top-level entries of the others —
  and the projects root as `config.toml` states it, so which file is in
  effect is never a guess. The `femkit` link
  is the environments' and `doctor` reports it ([`envs.md`](envs.md) § 6.1).

`FEMKIT_ENV_MANAGER` is set by the install script to the manager it found; it
is not a setting. How Python learns the manager without it is
[`envs.md`](envs.md) § 7.1.

## 3. User configuration — `config.toml`

### 3.1 What it holds

**What may be a key.** A key sets how femkit itself behaves on this machine —
where it keeps the projects, how it builds and starts programs, how its
page takes uploads — and nothing else: a value a project, a study or a job
needs is the person's, in that project's files, and never a key here, nor
a command's flag ([`api.md`](api.md) § 4; the person, 2026-12-02: "this
should be femkit specific rather than project/task specific config"). A new
key states which of femkit's own behaviours it sets.

**Where each fact lives.** A key's help, what its absence means — its default,
or what it blocks — and, for a key `config init` asks for, its question are
declared once, on the key's field of `UserConfig` (`femkit/config/settings.py`):
its description, its `unset` annotation and its `ask` annotation
([`core.md`](core.md) § 2). So are what is measured here and shown beside its
question (`beside`), what `config init` proposes it from (`propose`, § 3.2), a
value that would do (its `examples`), which every step that states the key
shows with its help, and its option's spelling where its name is not that
(`cli`: `activation.command` is `--activation`); the measurements a `beside`
or a `propose` names are code, each once. The template's comments (§ 3.2),
`config init`'s questions, `config show`, the command line's help, every step
that states a key and [`../reference/config.md`](../reference/config.md) read
them there; nothing restates them. The schema model is the authority for types
and allowed values too. The table names what reads each key, not its help.

| key | what reads it |
|---|---|
| `paths.projects` | every project operation, which finds the projects root by it ([`projects.md`](projects.md) § 1); the person's decision ([ADR 0011](../decisions/0011-project-structure.md)) |
| `build.cuda_architectures` | a build compiled for CUDA ([`definitions.md`](definitions.md) § 4.5) — both CUDA environments have one; the default environments never read it |
| `build.jobs` | every build's compile |
| `launch.mpi` | a multi-rank check or job — the environment's own `mpirun` ([`jobs.md`](jobs.md) § 7) — and an MPI environment's toolchain check, which runs two ranks ([`envs.md`](envs.md) § 4.1). It must pass `{ranks}` and may not be empty: a launcher without it would run every job on the wrong number of processes. The same rule holds for a scheduler kind's `mpi_launch` |
| `activation.preamble` | `job probe --write`, which copies it into the machine record ([`jobs.md`](jobs.md) § 9.1), from which a run script runs it before it enters an environment ([`jobs.md`](jobs.md) § 4) |
| `activation.command` | the same, and a run script enters an environment by it. For `conda activate` and `mamba activate`, the manager's shell function exists only once its hook is evaluated: femkit evaluates it first, as the manager prints it — `<manager> shell.bash hook`, the kind's `activate.hook` — from the manager the record names ([`definitions.md`](definitions.md) § 6). For `source activate`, the activate script is found on `PATH`, which only the preamble puts it on after the clean start ([`envs.md`](envs.md) § 4.4). A form the named manager's kind does not have is refused by `env bootstrap` before anything runs, naming the kind's forms ([`envs.md`](envs.md) § 6.2) |
| `web.upload_max_mb` | `project upload`: the largest file one upload may send, in MB — one meaning, a file's size limit; unset, every upload is refused, naming the key ([`projects.md`](projects.md) § 7); a megabyte is 1 000 000 bytes, `settings.MB`. Read by one function, `settings.upload_limit`, in bytes, for the operation's refusal and the web adapter's cap on an upload's body ([`web.md`](web.md) § 5) alike |

The web server's other keys — `[web.auth]`, `web.tls`, `web.trust_proxy`,
`web.public_name` — are [`web.md`](web.md) § 5's, not built yet (plan § 4,
M7's remainder).

Every key is optional in the file, and its absence has the one consequence its
field states. Unknown keys are refused at load.

`activation.preamble` and `activation.command` have no default because nothing
on the machine can reveal them: a login shell may have the manager on `PATH`
through a module that a batch job does not load, and a manager answering here
does not say that a batch job's shell can use it — on a cluster whose module
puts `activate` on `PATH`, `source activate` is the form that works. Unset and `[]`
are different answers for the preamble — unset means nobody has said, `[]` means
someone said nothing is needed.

### 3.2 How it is made

- `config init` writes the file from `femkit/data/templates/config.toml`,
  the settings file's template, under [`projects.md`](projects.md) § 7's
  rule: its first comment names the settings file's chapter of the manual,
  `1-install.md`, once; the comment directly above each key is its help as
  its field states it (§ 3.1); and every key the template leaves unset is
  shown commented out under its help — held so by a test. Like every changing command it first
  shows its plan ([`api.md`](api.md) § 3): each key it will add and where the value came
  from — given as an option, one for each key, by its name or its `cli`
  spelling, and for a key whose field declares it empty that flag
  (`InitRequest`, `config/requests.py`) — or proposed
  from what is found here, as the key's field says (§ 3.1): the GPU
  architectures the driver reports, measured; the launcher the detected
  scheduler kind declares for `launch.mpi` ([`jobs.md`](jobs.md) § 7), the
  kind's, not the machine's. The person consents to the plan — `--yes` is
  that consent — or runs it again with an option to change a value.
- **A default is never written.** It applies while its key is unset, so an
  unattended run never fixes a value measured on one machine into the file for
  good — `build.jobs`, the CPUs this process may use, is a login node's on a
  cluster and an allocation's inside one. A proposal is no default: nothing
  applies while its key is unset, and it is written only on the consent to
  the plan that shows it. Where an environment lies is not a setting: the
  package manager keeps femkit's environments where it keeps every other
  ([`envs.md`](envs.md) § 1), so a cluster's small home quota is met by the
  manager's own configuration (`envs_dirs`, `pkgs_dirs`), never by femkit's.
- `paths.projects` has no default: it is the person's decision
  ([ADR 0011](../decisions/0011-project-structure.md)). While it is unset,
  `config init` asks for it on a terminal, saying what its absence blocks —
  no project can be listed, made or opened; an empty answer leaves it unset, and
  `--projects` states it without the question. The folder need not exist:
  `project demos` or the first `project new` makes it
  ([`projects.md`](projects.md) § 1).
- `activation.preamble` and `activation.command` are never proposed. While
  the preamble is unset, `config init` asks for its lines on a terminal,
  showing beside the question the loaded modules when the shell lists them;
  while the command is unset, it asks which of the three it is, saying what
  each means. An empty answer leaves the key unset. `--preamble LINE`
  (repeatable) or `--no-preamble` — a request naming both is refused,
  saying why, with no next step ([`api.md`](api.md) § 4.1) — and
  `--activation COMMAND` state them without the questions. Left unset, the
  report says what that blocks, naming the options, one step for each form of
  the command.
- **A setting's next step is built in one place**, `config/settings.py`:
  wherever another command needs a key the person states that is unset —
  `doctor`, `job probe`, `study prep`, `job prepare` — its step is `config
  init`, which asks for it in words (`settings.asking`); a key `config init`
  proposes but cannot here — `launch.mpi` on a workstation,
  `build.cuda_architectures` — is `config set`, one step for each form of it
  (`settings.setting`); `config init`'s own report names each form of its
  options (`settings.options`), each read from the field's declaration — the
  flag that states a list empty declared on its field (`empty`), never spelled
  from its name, the one flag `config init` and `config set` both take. So is its
  refusal, `settings.unset_refusal`, which every step needing a key raises:
  `Unstated` · `setting-unset`, about the first key unset — one key, never
  several joined — with those steps as its next ones.
- Every question is asked as [`api.md`](api.md) § 3.1 states: never under
  `--yes` or `--dry-run`, or without a terminal. A key is asked for when its
  field declares its question (§ 3.1), and beside the question stand the
  key's help, what is measured here for it — the loaded modules — and what
  its absence means.
- Re-running `config init` adds only keys the file lacks and reports each key
  `added`, `kept`, or `unset` — one still unset, with what its absence
  means; it never replaces a value.
- **Every `config init` also writes three files for the person to copy** —
  files femkit never reads ([ADR 0029](../decisions/0029-the-persons-theme.md)):
  `<config>/config.toml.default`, the settings file's template as femkit
  ships it, every key under its help and none set; and the theme's two,
  `<config>/theme.toml.default` and `<config>/theme-colorblind.toml.default`
  (§ 3.3). Each is written only where it is absent or differs from what the
  checkout gives, and reported `created`, `kept` or `rewritten`, so a
  `config init` with nothing to change has an empty plan
  ([`api.md`](api.md) § 3). `env bootstrap` runs `config init` first
  ([`envs.md`](envs.md) § 6.2), so every bootstrap after femkit is updated
  brings them to the checkout's declarations. It never writes `theme.toml`,
  and changes `config.toml` only as this section says. Copied over
  `config.toml`, `config.toml.default` restores every setting to its "when
  unset" rule — `paths.projects` and the activation keys among them, which
  the person then states again with `config init` or `config set`.
- A key `config init` or `config set` adds goes directly under the line that
  shows it commented out, so it stands under its help; where no line shows
  it, at its table's end.
- `config set KEY VALUE...` validates and writes one key, keeping the file's
  comments and layout. It takes the value as `config init` takes its
  options: plain words, typed by the key's field (§ 3.1) — one word for a
  key of one value, `config set paths.projects /data/projects`, and one for
  each item of a list, `config set build.cuda_architectures 80 90`; a word
  may begin with `-`, `config set launch.mpi mpirun -np {ranks}`
  ([`api.md`](api.md) § 4.1). Giving no words never empties a list: a key
  whose field declares the flag that states it empty takes that flag, as
  `config init` does — `config set activation.preamble --no-preamble` — its
  plan showing the list empty before consent, and no other key is set empty.
  No words, more than one for a key of one value, or the flag beside words
  or for another key, are refused about the key (`invalid-value`), each form
  of the command for that key its next steps (`settings.setting`); words its
  field does not take are refused at the key as a file's value is, its next
  steps the command with each value that would do where the refusal names
  them, closest first — `config set activation.command 'conda activate'`
  first for `conda activat` — else each form of the command for the key.
  `config show` prints every key with its value and where
  it came from: the file, or the "when unset" rule.

### 3.3 The page's theme — `theme.toml`, and its two templates

The person chooses the page's theme — its colours, sizes and type, all of it
([ADR 0029](../decisions/0029-the-persons-theme.md)). femkit's own is the
shipped `femkit/data/web/theme.toml` ([`web.md`](web.md) § 10.1); the
person's is a file in exactly its format, laid over it, read by the one
theme model — never a second declaration or schema.

| file | holds | written by | read by |
|---|---|---|---|
| `<config>/theme.toml` | what the person changes of femkit's theme, in the shipped theme's own format — any colour, size, space, type or other value it holds, each key overriding femkit's and every other kept; optional — absent, the page draws femkit's theme | the person, by hand, never femkit | `config theme`, which the page asks each time it loads and the command line prints ([`web.md`](web.md) § 10.3) |
| `<config>/theme.toml.default` | femkit's whole theme, every entry commented out under its help, as a template shows a key it leaves unset ([`projects.md`](projects.md) § 7) — as `config.toml.default` sets none | `config init`, where absent or differing (§ 3.2) | nothing of femkit's: the person copies it to `theme.toml` to start from femkit's theme, or to go back to it |
| `<config>/theme-colorblind.toml.default` | a preset that sets only the colours it changes — those that carry meaning by their colour alone, held apart for a person with protanopia or deuteranopia ([`web.md`](web.md) § 10.3) — each under its help | `config init`, where absent or differing (§ 3.2), from the shipped preset `femkit/data/web/colorblind.toml` | nothing of femkit's: the person copies it to `theme.toml` |

The file's rules — how it is merged, what is checked and how the page takes
it — are [`web.md`](web.md) § 10.3's. A `.default` file is never read, so
changing one changes nothing: the person's theme is `theme.toml` alone.

## 4. Install records and run files

Their contents are owned by their domain contracts; their homes are:

| file | home |
|---|---|
| manifest and check results of an environment | `<prefix>/.femkit/` — removed with the prefix |
| package lock (the solved package list) | `<locks>/<environment>/` — kept, so an environment can be recreated exactly |
| operation event logs and command logs | the operation directory ([`core.md`](core.md) § 6) |
| job request, run script, scheduler header, machine record copy, runs | the calculation folder |
