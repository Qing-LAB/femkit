# Configuration — what is set, what is measured, and where each lives

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** where every file femkit reads or writes lives, other than its
source: femkit's one root, `FEMKIT_HOME`, and the two places outside it. Who
writes each file, and how each is found. The user configuration, the page's
theme the person chooses among it

## The short version

| rule | § |
|---|---|
| Information has **five homes**: shipped definitions, user configuration, machine records, install records and run files. Each home has one kind of writer | 1 |
| Nothing a person sets, and nothing a machine reports, is in the repository. It lives under femkit's home, in the person's own account | 1, 2 |
| **One root**, femkit's home: `FEMKIT_HOME`, else `~/.local/share/femkit`. Every folder femkit writes on its own account derives from it. Outside it lie only the projects root and the `femkit` link. A file is read from its one place only. Files are never merged, with one exception: the person's theme, the one declared overlay over femkit's (§ 3.3). `config path` says what chose the home | 2 |
| A test and a check by hand each give femkit a home of its own by `FEMKIT_HOME`. The manual's tool gives each session a home folder of its own, with `FEMKIT_HOME` unset. Nothing else differs | 2 |
| `config.toml` holds **how femkit itself behaves on this machine**. These are the person's choices: the projects root, the CUDA targets, the build jobs, the MPI launcher, the activation preamble and command, and the largest upload. It never holds what a project, a study or a job needs, which lives with it. It never holds where an environment lies, which is the package manager's ([`envs.md`](envs.md) § 1) | 3.1 |
| Each key's **help**, what its **absence** means and the **question** `config init` asks for it are declared once, on its field of `UserConfig`. The template's comments, the questions, `config show` and the reference page read them there | 3.1, 3.2 |
| How a job's shell gets ready on a machine and enters an environment (`activation.preamble`, `activation.command`) has **no default**. `config init` asks for both on a terminal and proposes nothing. No record is written and no job is prepared until both are stated | 3.1, 3.2 |
| A **default is never written**. `build.jobs` unset means the CPUs this process may use, never a number fixed into the file | 3.2 |
| A **machine record** holds **facts**. Only `job probe`, run on that machine, writes it. A choice is never measured into it, only copied. [`jobs.md`](jobs.md) § 9 states its contents | 1 |
| The repository ships **templates**. `config init` turns them into the person's files and never overwrites what a person set | 3.2 |
| The page's **theme is the person's to choose**: `<config>/theme.toml`, in the shipped theme's own format, laid over it | 3.3 |
| `config init` writes **three files to copy from**, `*.toml.default`: the settings file's template, femkit's theme and a colour-blind preset. It writes each where it is absent or differs, and reports each `created`, `kept` or `rewritten`. femkit never reads them | 3.2, 3.3 |

## 1. The five homes

| home | holds | lives in | written by |
|---|---|---|---|
| shipped definitions | `channels.txt`, `control.txt`, `units.toml`, environments, manager and scheduler kinds, templates | the repository, `femkit/data/` | a femkit change, reviewed ([`definitions.md`](definitions.md)) |
| user configuration | The person's choices for this machine. The page's theme the person chose. The three files of femkit's defaults that the person copies from, which femkit never reads | `<config>/config.toml`, `<config>/theme.toml` and `<config>/*.toml.default` | `config.toml`: the person, through `config init` or `config set`. `theme.toml`: the person alone, by hand (§ 3.3). The `.default` files: `config init` (§ 3.2) |
| machine records | measured facts of a machine | this machine's record, `<config>/machine.toml`; every other machine's record, `<config>/machines/<name>.toml` | `job probe`, run on that machine ([`jobs.md`](jobs.md) § 9) |
| install records | what was installed, and what its checks showed | inside each prefix, plus package locks under `<locks>` | the installer and the validator ([`envs.md`](envs.md) § 4) |
| run files | a calculation's request, scripts and runs | the calculation folder | its writers, as the jobs domain's catalogue declares them ([`jobs.md`](jobs.md) § 1.1) |

A writer never writes another writer's home. A probe never writes a choice.
`config set` never writes a fact. Preparing a job never edits configuration.

The repository holds none of the last four homes. No committed file holds a
home path, a host name, a user name, a device model, a site name or a
credential.

## 2. femkit's home, and the two places outside it

**One root.** Everything femkit writes on its own account lies in one folder,
**femkit's home**, `<home>`. It is the folder `FEMKIT_HOME` names, else
`~/.local/share/femkit`. No other variable chooses a place, and femkit
consults no XDG variable. This is the person's decision
([ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md)
decision 1).

| folder | holds |
|---|---|
| `<config>` = `<home>/config/` | What a person set and what a probe measured. `config.toml` holds the settings. `theme.toml` is the page's theme the person chose, and is optional (§ 3.3). `config.toml.default` (§ 3.2), `theme.toml.default` and `theme-colorblind.toml.default` (§ 3.3) are the three files `config init` writes for the person to copy; femkit never reads them. `machine.toml` is this machine's record, and `machines/` holds other machines' records. `secrets/` holds the web server's secrets ([`web.md`](web.md) § 5). The secrets are not built yet (plan § 4, M7's remainder) |
| `<locks>` = `<home>/locks/` | Subject locks, `<locks>/<subject>.lock` ([`core.md`](core.md) § 5). Package locks, `<locks>/<environment>/<install fingerprint>.txt` ([`envs.md`](envs.md) § 4.3) |
| `<cache>` = `<home>/cache/` | What femkit can make or fetch again. It may be emptied at any time. Source archives lie in `sources/`. The page's build folder and npm's cache lie in `frontend/` ([`web.md`](web.md) § 3). The definitions' computed values lie in `definitions/` ([`models.md`](models.md) § 3) |
| `<state>` = `<home>/state/` | Operation logs ([`core.md`](core.md) § 6): what each install, check and probe did, kept until the person deletes them. The web server's logs lie in `<state>/logs/` ([`web.md`](web.md) § 4). The address of each job launched from this machine lies in `<state>/jobs/` ([`jobs.md`](jobs.md) § 5.4) |
| `<runtime>` = `<home>/run/<host>/` | A running web server's pidfile, token and socket ([`web.md`](web.md) § 4). Its sign-in session records lie here too; they are not built yet (plan § 4, M7's remainder). The folder is keyed by the host, since every login node sees a home that lies on a shared file system |

A log is not a cache. Emptying `<cache>` loses nothing but what femkit makes
or fetches again. So the logs live apart from it, in `<state>`.

**Outside the home lie exactly two things**, each with its own owner:

- The **projects root**, `paths.projects` in `config.toml` (§ 3;
  [`projects.md`](projects.md) § 1). It holds the person's research data,
  femkit's demos among them, wherever the person keeps it.
- The **`femkit` link**, which puts the command on the account's shell path.
  Only the install script writes it. [`envs.md`](envs.md) § 7 states where it
  lies, its default and its record.

Where an environment lies is the package manager's choice
([`envs.md`](envs.md) § 1). No folder of femkit's holds an environment.

- **One file, two readers.** The home's rule is data, in
  `femkit/data/home.toml`. It holds:
  - the variable, `FEMKIT_HOME`;
  - the default, `.local/share/femkit` under the home folder;
  - each folder's place under the home;
  - the folders whose every file `config path` lists: `<config>`. Of the
    other folders, `config path` lists the top level.

  This section is the one home of what the file holds. Its model, `HomeRule`
  (`core/homerule.py`), is the one home of its fields, and `schema check`
  holds the file to that model. Each key the install script reads is marked
  `line` in that model ([`core.md`](core.md) § 2). Such a key is written as
  `key = value` on its one line, since the script reads it without a TOML
  parser. Any other layout is refused when the rule loads.

  Its readers read that one file and hold no copy of their own:
  - `core/dirs.py` reads it by that model, through the one TOML reader. It
    reads it once a process, when first asked, and never at import
    ([`core.md`](core.md) § 3).
  - `scripts/install-env.sh` reads it, because it needs the home before
    Python runs, for the control environment's lock in `<locks>`
    ([`envs.md`](envs.md) § 7).
  - `tools/manual.py` reads the data file, importing nothing of femkit's, to
    unset the home's variable in a session.

  [`definitions.md`](definitions.md) § 2.2 holds the one list of these
  readers, as it holds the readers of `naming.toml` and `process.toml`.
- **How the home is read.** An empty `FEMKIT_HOME` counts as unset, so the
  default applies. `~` is expanded. A path that is still relative is refused,
  naming the variable, so no file is read from the working directory
  (`dirs.folder_from`). No two files of one kind are combined: each file is
  read from its one place. The one exception is the person's theme, a
  declared overlay over femkit's shipped theme (§ 3.3;
  [ADR 0029](../decisions/0029-the-persons-theme.md)).
- **`FEMKIT_HOME` crosses every clean start.** So every program femkit starts
  writes into the home it was started with: the web server's supervisor and
  child, a check, a run script, and what the run script starts
  (`process.toml`, [`envs.md`](envs.md) § 4.4).
- **One logic for every run.** A test and a check by hand each give femkit a
  home of its own by setting `FEMKIT_HOME`. The manual's tool gives each
  session a home folder of its own, `HOME`, with `FEMKIT_HOME` unset, so
  femkit's home is that folder's default place. Nothing else differs: femkit
  reads no other variable for it and takes no branch for it
  ([`testing.md`](testing.md) § 2.1). A second home shares the manager's
  environments and the projects root with the person's home.
  [`core.md`](core.md) § 5 states what a second home must never do to them.
- **`femkit config path`** prints:
  - the home, and what chose it: `FEMKIT_HOME` or the default;
  - each folder of the home and what it holds, as the home's rule says:
    every file under `<config>`, and the top-level entries of the other
    folders;
  - the projects root, as `config.toml` states it.

  So which file is in effect is never a guess. The `femkit` link belongs to
  the environments, and `doctor` reports it ([`envs.md`](envs.md) § 6.1).

`FEMKIT_ENV_MANAGER`, the package manager femkit uses, is not a setting.
[`envs.md`](envs.md) § 7.1 states where it comes from.

## 3. User configuration — `config.toml`

### 3.1 What it holds

**What may be a key.** A key sets how femkit itself behaves on this machine,
and nothing else: where it keeps the projects, how it builds and starts
programs, and how its page takes uploads. A value that a project, a study or
a job needs is the person's, in that project's files. It is never a key
here, and never a command's flag ([`api.md`](api.md) § 4; the person,
2026-12-02: "this should be femkit specific rather than project/task
specific config"). A new key states which of femkit's own behaviours it
sets.

**Where each fact lives.** Each key has a field of `UserConfig`
(`femkit/config/settings.py`). These facts of the key are declared once, on
that field ([`core.md`](core.md) § 2):

- its help: the field's description;
- what its absence means, its default or what it blocks: its `unset`
  annotation;
- for a key `config init` asks for, its question: its `ask` annotation;
- what is measured here and shown beside its question (`beside`);
- what `config init` proposes it from (`propose`, § 3.2);
- a value that would do (its `examples`). Every step that states the key
  shows it with the key's help;
- its option's spelling, where the option is not spelled as the key's name
  (`cli`: `activation.command` is `--activation`);
- its place in the manual (`manual`), where the manual explains the key
  beyond its help. `activation.command`, `launch.mpi` and
  `build.cuda_architectures` point to chapter 1's install section, which
  explains them. The manual's settings section links there and holds no
  second copy of that text.

The measurements a `beside` or a `propose` names are code, each written
once. These read the facts on the field, and nothing restates them: the
template's comments (§ 3.2), `config init`'s questions, `config show`, the
command line's help, every step that states a key, and
[`../reference/config.md`](../reference/config.md). The schema model is the
authority for types and allowed values too. The table names what reads each
key, not its help.

| key | what reads it |
|---|---|
| `paths.projects` | every project operation, which finds the projects root by it ([`projects.md`](projects.md) § 1). It is the person's decision ([ADR 0011](../decisions/0011-project-structure.md)) |
| `build.cuda_architectures` | a build compiled for CUDA ([`definitions.md`](definitions.md) § 4.5). Both CUDA environments have one. The default environments never read it |
| `build.jobs` | every build's compile |
| `launch.mpi` | a multi-rank check or job, which runs the environment's own `mpirun` ([`jobs.md`](jobs.md) § 7). An MPI environment's toolchain check reads it too; that check runs two ranks ([`envs.md`](envs.md) § 4.1). The value must pass `{ranks}` and may not be empty: a launcher without it would run every job on the wrong number of processes. The same rule holds for a scheduler kind's `mpi_launch` |
| `activation.preamble` | `job probe --write`, which copies it into the machine record ([`jobs.md`](jobs.md) § 9.1). A run script runs it from the record before it enters an environment ([`jobs.md`](jobs.md) § 4) |
| `activation.command` | The same readers, and a run script enters an environment by it. For `conda activate` and `mamba activate`, the manager's shell function exists only once its hook is evaluated. So femkit evaluates the hook first, as the manager prints it: `<manager> shell.bash hook`, the kind's `activate.hook`, from the manager the record names ([`definitions.md`](definitions.md) § 6). For `source activate`, the activate script is found on `PATH`. After the clean start, only the preamble puts it there ([`envs.md`](envs.md) § 4.4). `env bootstrap` refuses a form that the named manager's kind does not have, before anything runs, naming the kind's forms ([`envs.md`](envs.md) § 6.2) |
| `web.upload_max_mb` | `project upload`. The key is the largest file one upload may send, in MB. It has one meaning: a file's size limit. While it is unset, every upload is refused, naming the key ([`projects.md`](projects.md) § 7). A megabyte is 1 000 000 bytes, `settings.MB`. One function, `settings.upload_limit`, reads it, in bytes. Both the operation's refusal and the web adapter's cap on an upload's body use it ([`web.md`](web.md) § 5) |

The web server's other keys are [`web.md`](web.md) § 5's: `[web.auth]`,
`web.tls`, `web.trust_proxy` and `web.public_name`. They are not built yet
(plan § 4, M7's remainder).

Every key is optional in the file, and its absence has the one consequence
its field states. Unknown keys are refused at load.

`activation.preamble` and `activation.command` have no default, because
nothing on the machine can reveal them. A login shell may have the manager
on `PATH` through a module that a batch job does not load. A manager that
answers here does not show that a batch job's shell can use it. On a
cluster whose module puts `activate` on `PATH`, `source activate` is the
form that works. Unset and `[]` are different answers for the preamble:
unset means nobody has said, and `[]` means someone said nothing is needed.

### 3.2 How it is made

- `config init` writes the file from `femkit/data/templates/config.toml`,
  the settings file's template, under [`projects.md`](projects.md) § 7's
  rule:
  - its first comment names the settings file's chapter of the manual,
    `1-install.md`, once;
  - the comment directly above each key is its help, as its field states it
    (§ 3.1);
  - every key the template leaves unset is shown commented out under its
    help. A test holds this.

  Like every changing command, it first shows its plan
  ([`api.md`](api.md) § 3). The plan shows each key it will add, and where
  the value came from. A value is either given or proposed:
  - Given as an option: one option for each key, by its name or its `cli`
    spelling. A key whose field declares the flag that states it empty may
    be given by that flag (`InitRequest`, `config/requests.py`).
  - Proposed from what is found here, as the key's field says (§ 3.1). The
    GPU architectures the driver reports are measured. For `launch.mpi`,
    the proposal is the launcher the detected scheduler kind declares
    ([`jobs.md`](jobs.md) § 7): the kind's launcher, not the machine's.

  The person consents to the plan, and `--yes` is that consent. Or the
  person runs it again with an option to change a value.
- **A default is never written.** A default applies while its key is unset.
  So an unattended run never fixes a value measured on one machine into the
  file for good. For example, `build.jobs` is the CPUs this process may use.
  On a cluster that is a login node's count, and inside an allocation it is
  the allocation's. A proposal is no default: while its key is unset,
  nothing applies. A proposal is written only when the person consents to
  the plan that shows it. Where an environment lies is not a setting. The
  package manager keeps femkit's environments where it keeps every other
  ([`envs.md`](envs.md) § 1). So a cluster's small home quota is met by the
  manager's own configuration (`envs_dirs`, `pkgs_dirs`), never by femkit's.
- `paths.projects` has no default: it is the person's decision
  ([ADR 0011](../decisions/0011-project-structure.md)). While it is unset,
  `config init` asks for it on a terminal. The question says what its
  absence blocks: no project can be listed, made or opened. An empty answer
  leaves it unset. `--projects` states it without the question. The folder
  need not exist: `project demos` or the first `project new` makes it
  ([`projects.md`](projects.md) § 1).
- `activation.preamble` and `activation.command` are never proposed.
  - While the preamble is unset, `config init` asks for its lines on a
    terminal. Beside the question it shows the loaded modules, when the
    shell lists them.
  - While the command is unset, `config init` asks which of the three forms
    it is, and says what each means.
  - An empty answer leaves the key unset.
  - `--preamble LINE` (repeatable) or `--no-preamble`, and
    `--activation COMMAND`, state them without the questions.
  - `--preamble` and `--no-preamble` given together are two options that
    clash. The refusal names both options and offers no next step
    ([`api.md`](api.md) § 4.1).
  - For a key left unset, the report says what that blocks and names the
    options, one step for each form of the command.
- **A setting's next step is built in one place**, `config/settings.py`.
  Other commands need keys: `doctor`, `job probe`, `study prep` and
  `job prepare`. Where such a key is unset, the next step is one of these:
  - For a key the person states, it is `config init`, which asks for the key
    in words (`settings.asking`).
  - For a key `config init` proposes but cannot propose here, it is
    `config set`, one step for each form of it (`settings.setting`).
    Examples are `launch.mpi` on a workstation, and
    `build.cuda_architectures`.

  `config init`'s own report names each form of its options
  (`settings.options`). Each form is read from the field's declaration. The
  flag that states a list empty is declared on its field (`empty`), and is
  never spelled from the field's name. It is the one flag that `config init`
  and `config set` both take.

  The refusal is built in the same place: `settings.unset_refusal`, which
  every step that needs a key raises. It is `Unstated` · `setting-unset`,
  about the first key that is unset: one key, never several joined. Its next
  steps are the steps above.
- Every question is asked as [`api.md`](api.md) § 3.1 states: never under
  `--yes` or `--dry-run`, and never without a terminal. A key is asked for
  when its field declares its question (§ 3.1). Beside the question stand
  the key's help, what is measured here for it (the loaded modules), and
  what its absence means.
- Running `config init` again adds only the keys the file lacks. It reports
  each key `added`, `kept` or `unset`. A key still unset is reported with
  what its absence means. It never replaces a value.
- **Every `config init` also writes three files for the person to copy.**
  femkit never reads them
  ([ADR 0029](../decisions/0029-the-persons-theme.md)):
  - `<config>/config.toml.default`, the settings file's template as femkit
    ships it: every key under its help, and none set;
  - the theme's two, `<config>/theme.toml.default` and
    `<config>/theme-colorblind.toml.default` (§ 3.3).

  Each is written only where it is absent or differs from what the checkout
  gives. Each is reported `created`, `kept` or `rewritten`. So a
  `config init` with nothing to change has an empty plan
  ([`api.md`](api.md) § 3). `env bootstrap` runs `config init` first
  ([`envs.md`](envs.md) § 6.2). So every bootstrap after femkit is updated
  brings the three files to the checkout's declarations. `config init` never
  writes `theme.toml`, and changes `config.toml` only as this section says.
  `config.toml.default`, copied over `config.toml`, restores every setting
  to its "when unset" rule. `paths.projects` and the activation keys are
  among them, and the person then states them again with `config init` or
  `config set`.
- A key that `config init` or `config set` adds goes directly under the line
  that shows it commented out, so it stands under its help. Where no line
  shows it, the key goes at its table's end.
- `config set KEY VALUE...` validates and writes one key, and keeps the
  file's comments and layout. It takes the value as `config init` takes its
  options: plain words, typed by the key's field (§ 3.1).
  - A key of one value takes one word:
    `config set paths.projects /data/projects`.
  - A list takes one word for each item:
    `config set build.cuda_architectures 80 90`.
  - A word may begin with `-`: `config set launch.mpi mpirun -np {ranks}`
    ([`api.md`](api.md) § 4.1).

  Giving no words never empties a list. A key whose field declares the flag
  that states it empty takes that flag, as `config init` does:
  `config set activation.preamble --no-preamble`. Its plan shows the list
  empty before the person consents. No other key is set empty.

  These requests are refused:
  - No words, more than one word for a key of one value, or the flag for
    another key. Each is refused about the key (`invalid-value`). Its next
    steps are each form of the command for that key (`settings.setting`).
  - Words beside the flag, `config set KEY WORDS --no-preamble`. These are
    two options that clash. The refusal names both options and offers no
    next step ([`api.md`](api.md) § 4.1).
  - Words that the key's field does not take. They are refused at the key,
    as a file's value is. Where the refusal names values that would do, its
    next steps are the command with each of them, closest first:
    `config set activation.command 'conda activate'` comes first for
    `conda activat`. Otherwise its next steps are each form of the command
    for the key.

  `config show` prints every key with its value and where it came from: the
  file, or the "when unset" rule.

### 3.3 The page's theme — `theme.toml`, and its two templates

The person chooses the page's theme: its colours, sizes and type, all of it
([ADR 0029](../decisions/0029-the-persons-theme.md)). femkit's own theme is
the shipped `femkit/data/web/theme.toml` ([`web.md`](web.md) § 10.1). The
person's theme is a file in exactly that format, laid over it and read by
the one theme model. It is never a second declaration or schema.

| file | holds | written by | read by |
|---|---|---|---|
| `<config>/theme.toml` | What the person changes of femkit's theme, in the shipped theme's own format. It may set any colour, size, space, type or other value the shipped theme holds. Each key it sets overrides femkit's, and every other key is kept. It is optional: where it is absent, the page draws femkit's theme | the person, by hand; never femkit | `config theme`. The page asks it each time it loads, and the command line prints it ([`web.md`](web.md) § 10.3) |
| `<config>/theme.toml.default` | femkit's whole theme. Every entry is commented out under its help, as a template shows a key it leaves unset ([`projects.md`](projects.md) § 7). So it sets nothing, as `config.toml.default` sets none | `config init`, where it is absent or differs (§ 3.2) | nothing of femkit's. The person copies it to `theme.toml` to start from femkit's theme, or to go back to it |
| `<config>/theme-colorblind.toml.default` | A preset that sets only the colours it changes, each under its help. They are the colours that carry meaning by their colour alone, held apart for a person with protanopia or deuteranopia ([`web.md`](web.md) § 10.3) | `config init`, where it is absent or differs (§ 3.2), from the shipped preset `femkit/data/web/colorblind.toml` | nothing of femkit's. The person copies it to `theme.toml` |

[`web.md`](web.md) § 10.3 holds the file's rules: how it is merged, what is
checked, and how the page takes it. A `.default` file is never read, so
changing one changes nothing. The person's theme is `theme.toml` alone.

## 4. Install records and run files

Their domain contracts own their contents. Their homes are these:

| file | home |
|---|---|
| manifest and check results of an environment | `<prefix>/.femkit/`, removed with the prefix |
| package lock (the solved package list) | `<locks>/<environment>/`, kept so an environment can be recreated exactly |
| operation event logs and command logs | the operation directory ([`core.md`](core.md) § 6) |
| job request, run script, scheduler header, machine record copy, runs | the calculation folder |
