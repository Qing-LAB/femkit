# Configuration — what is set, what is measured, and where each lives

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** this contract decides:

- the five homes of what femkit keeps, and who writes each;
- femkit's one root, `FEMKIT_HOME`, and the rule that places each folder in
  it;
- what femkit writes outside its home, and which contract owns each;
- the user configuration, `config.toml`;
- the page's theme the person chooses.

## The short version

| rule | § |
|---|---|
| Information has **five homes**: shipped definitions, user configuration, machine records, install records and run files. Each home has one kind of writer | 1 |
| Nothing a person sets, and nothing a machine reports, is in the repository. It lives under femkit's home, in the person's own account | 1, 2 |
| **One root**, femkit's home: `FEMKIT_HOME`, else `~/.local/share/femkit`. Every folder femkit uses in it is declared in `femkit/data/home.toml`. Outside it lie the projects root, the environments the package manager keeps (the `femkit` command's launcher in femkit's own), the `femkit` link, and the files femkit generates in its checkout. A file is read from its one place only. Files are never merged, with one exception: the person's theme, the one declared overlay over femkit's (§ 3.3). `config path` says what chose the home | 2 |
| A test and a check by hand each give femkit a home of its own by `FEMKIT_HOME`. The manual's tool gives each session a home folder of its own, with `FEMKIT_HOME` unset. Nothing else differs | 2 |
| `config.toml` holds **how femkit itself behaves on this machine**. These are the person's choices: the projects root, the CUDA targets, the build jobs, the activation preamble and command, and the largest upload. It never holds what a project, a study or a job needs, which lives with it. It never holds where an environment lies, which is the package manager's ([`envs.md`](envs.md) § 3.1) | 3.1 |
| Each key's **help**, what its **absence** means and the **question** `config init` asks for it are declared once, on its field of `UserConfig`. The template's comments, the questions, `config show` and the format page read them there. Each key reaches what reads it along one path, a link of the chain [`framework.md`](framework.md) § 7 tells | 3.1, 3.2 |
| How a job's shell gets ready on a machine and enters an environment (`activation.preamble`, `activation.command`) has **no default**. `config init` asks for both on a terminal and proposes nothing. No record is written, no job is prepared and no web server starts until both are stated | 3.1, 3.2 |
| A **default is never written**. `build.jobs` unset means the CPUs this process may use, never a number fixed into the file | 3.2 |
| A **machine record** holds **facts**. Only `job probe`, run on that machine, writes it. A choice is never measured into it, only copied. `--machine` names a record, and a study's run folder is named by it: a run folder's machine, once set, never changes ([`jobs.md`](jobs.md) § 1). [`jobs.md`](jobs.md) § 9 states a record's contents | 1, 4 |
| The repository ships **templates**. `config init` turns them into the person's files and never overwrites what a person set | 3.2 |
| The page's **theme is the person's to choose**: `<config>/theme.toml`, in the shipped theme's own format, laid over it | 3.3 |
| `config init` writes **three files to copy from**, `*.toml.default`: the settings file's template, femkit's theme and a colour-blind preset. It writes each where it is absent or differs, and reports each `created`, `kept` or `rewritten`. femkit never reads them | 3.2, 3.3 |

## 1. The five homes

| home | holds | lives in | written by |
|---|---|---|---|
| shipped definitions | femkit's declarations, each listed once in [`definitions.md`](definitions.md) § 2.1 | the repository, `femkit/data/` | a femkit change, reviewed ([`definitions.md`](definitions.md)) |
| user configuration | The person's choices for this machine. The page's theme the person chose. The three files of femkit's defaults that the person copies from (§ 3.2) | `<config>/config.toml`, `<config>/theme.toml` and `<config>/*.toml.default` | `config.toml`: the person, through `config init` or `config set`. `theme.toml`: the person alone, by hand (§ 3.3). The `.default` files: `config init` (§ 3.2) |
| machine records | measured facts of a machine, each named by the machine's name, which `--machine` takes | this machine's record, `<config>/machine.toml`; every other machine's record, `<config>/machines/<name>.toml` | `job probe`, run on that machine ([`jobs.md`](jobs.md)) |
| install records | what was installed, and what its checks showed | inside each prefix, plus package locks under `<locks>` | the installer and the validator ([`envs.md`](envs.md) § 4) |
| run files | the stages' and jobs' requests, scripts and runs | the study's run folder for one machine, in the project ([`projects.md`](projects.md) § 2) | their writers, as the jobs domain's catalogue declares them ([`jobs.md`](jobs.md)) |

A writer never writes another writer's home. A probe never writes a choice.
`config set` never writes a fact. Prep never edits configuration.

The repository holds none of the last four homes. No committed file holds a
home path, a host name, a user name, a device model, a site name or a
credential.

## 2. femkit's home, and what lies outside it

**One root.** Everything femkit writes on its own account lies in one folder,
**femkit's home**, `<home>`. It is the folder `FEMKIT_HOME` names, else
`~/.local/share/femkit`. No other variable chooses a place, and femkit
consults no XDG variable
([ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md)
decision 1).

The home, and what femkit writes outside it, each with the contract that
owns it:

```mermaid
flowchart LR
    subgraph HOME["femkit's home: FEMKIT_HOME, else ~/.local/share/femkit"]
        HF["every folder femkit uses,<br/>as femkit/data/home.toml declares it"]
    end
    subgraph OUT["outside the home"]
        PR["the projects root, paths.projects:<br/>the projects and the demos, with their runs<br/>(projects.md)"]
        subgraph PM["where the package manager keeps environments (envs.md)"]
            EP["each environment's prefix,<br/>with femkit's install records in .femkit/<br/>and an opt-in step's hook"]
            FP["femkit's own prefix: the launcher, bin/femkit,<br/>and in .femkit/ the link's record and the stamp"]
        end
        LN["the femkit link, &lt;bin&gt;/femkit<br/>(envs.md)"]
        CK["the files femkit generates in its checkout<br/>(framework.md)"]
    end
    LN -->|"links to"| FP
```

**One declaration.** The home's rule is data, in `femkit/data/home.toml`. It
states the variable, the default, each folder of the home with what it
holds, and the folders whose every file `config path` lists. Its model is
`HomeRule` (`core/homerule.py`), whose fields its format page shows
([`../formats/definitions.md`](../formats/definitions.md)), and
`schema check` holds the file to it. Its readers are listed once, in
[`definitions.md`](definitions.md) § 2.2.

- Every folder femkit uses under the home is declared there, a folder inside
  one of the home's folders included. Code takes each folder from the
  declaration, never by a name of its own (`dirs.folder`).
- `schema docs` renders each folder, with its place and what it holds, into
  [`../formats/home.md`](../formats/home.md). This contract draws no second
  tree of them.
- Other documents write a folder of the home by its name in angle brackets:
  `<config>`, `<locks>`, `<cache>`, `<state>`, and `<runtime>` for this
  host's own folder under `run`, `<home>/run/<host>/`.
- What each file in a folder holds, and who writes it, is its owning
  contract's.

Two rules place what the folders hold:

- **A log is not a cache.** `<cache>` holds what femkit can make or fetch
  again, and may be emptied at any time. Emptying it loses nothing else. So
  the logs live apart from it, in `<state>`, and are kept until the person
  deletes them.
- **A running server's files are keyed by the host**, in `<runtime>`,
  since every login node sees a home that lies on a shared file system.

**How the home is read.**

- An empty `FEMKIT_HOME` counts as unset, so the default applies. `~` is
  expanded. A path that is still relative is refused, naming the variable,
  so no file is read from the working directory (`dirs.folder_from`).
- No two files of one kind are combined: each file is read from its one
  place. The one exception is the person's theme, a declared overlay over
  femkit's shipped theme (§ 3.3;
  [ADR 0029](../decisions/0029-the-persons-theme.md)).
- **`FEMKIT_HOME` crosses every clean start** (`process.toml`,
  [`envs.md`](envs.md) § 5). So every program femkit starts writes into the
  home it was started with:
  - the web server's supervisor and its child;
  - a check;
  - a run script, and what the run script starts.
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
  the environments, and `doctor` reports it ([`envs.md`](envs.md) § 7.2).

**What lies outside the home.** femkit writes these outside its home, each
owned by the contract named:

- **The projects root**, `paths.projects` in `config.toml` (§ 3;
  [`projects.md`](projects.md) § 1). It holds the person's research data and
  femkit's demos, wherever the person keeps it. Every stage folder, job
  folder and run of a project lies in that project, in its study's run
  folder for the machine it is prepared for ([`projects.md`](projects.md) § 2).
- **The environments.** Each lies where the package manager keeps it, never
  in a folder of femkit's ([`envs.md`](envs.md) § 3.1). Inside a prefix,
  femkit writes its install records under `.femkit/`
  ([`envs.md`](envs.md) § 4.3). It also writes an opt-in step's hook where
  the manager runs one on entering the environment
  ([`envs.md`](envs.md) § 3.7).
- **The `femkit` command.** Its launcher lies in femkit's own environment,
  `<prefix of femkit>/bin/femkit`. Beside it, in that prefix's `.femkit/`,
  lie the record of where the link lies and the stamp of the control
  environment's lists ([`envs.md`](envs.md) §§ 2.4, 8.3).
- **The `femkit` link**, `<bin>/femkit`, which puts the command on the
  account's shell path. Only `env bootstrap` writes it.
  [`envs.md`](envs.md) § 8.3 states where it lies and its default.
- **The files femkit generates in its checkout:** the install script's data,
  the format pages, the page's generated inputs and the built page. Each is
  written from its one source by its own command. Git keeps only the
  install script's data ([`framework.md`](framework.md) § 5).

Nothing else is written outside the home. femkit writes no shell start-up
file and none of the package manager's settings
([`envs.md`](envs.md) §§ 5.3, 8.3).

`FEMKIT_ENV_MANAGER`, the package manager femkit uses, is not a setting.
[`envs.md`](envs.md) § 8.1 states where it comes from.

## 3. User configuration — `config.toml`

### 3.1 What it holds

**What may be a key.** A key sets how femkit itself behaves on this machine,
and nothing else:

- where it keeps the projects;
- how it builds and starts programs;
- how its page takes uploads.

A value that a project, a study or a job needs is the person's, in that
project's files. It is never a key here, and never a command's flag
([`api.md`](api.md) § 4). Where an environment lies is no key either: the
package manager keeps femkit's environments where it keeps every other
([`envs.md`](envs.md) §§ 3.1, 5.3). A new key states which of femkit's own
behaviours it sets.

**Where each fact lives.** Each key has a field of `UserConfig`
(`femkit/config/settings.py`). These facts of the key are declared once, on
that field ([`core.md`](core.md) § 2):

- its help: the field's description;
- what its absence means, its default or what it blocks: its `unset`
  annotation;
- for a key `config init` asks for, its question: its `ask` annotation;
- what is measured here and shown beside its question (`beside`);
- what `config init` proposes it from (`propose`, § 3.2);
- for a list that a flag states empty, that flag and what an empty list
  says (`empty`, § 3.2);
- a value that would do (its `examples`). Every step that states the key
  shows it with the key's help;
- its option's spelling, where the option is not spelled as the key's name
  (`cli`: `activation.command` is `--activation`);
- its place in the manual (`manual`), where the manual explains the key
  beyond its help. `activation.command` and
  `build.cuda_architectures` point to chapter 1's install section, which
  explains them. The manual's settings section links there and holds no
  second copy of that text.

The measurements a `beside` or a `propose` names are code, each written
once. Each of these reads the facts on the field, and none restates them:

- the template's comments (§ 3.2);
- `config init`'s questions;
- `config show`;
- the command line's help;
- every step that states a key;
- [`../formats/config.md`](../formats/config.md).

The schema model is the authority for types and allowed values too.
`activation.command` is held as written. Which forms it may take, and where
a form the manager lacks is refused, is [`envs.md`](envs.md) § 3.8.

The table names what reads each key, not its help. How each key's value
travels to what reads it is one link of the chain
[`framework.md`](framework.md) § 7 tells whole.

| key | what reads it |
|---|---|
| `paths.projects` | every project operation, which finds the projects root by it ([`projects.md`](projects.md) § 1; [ADR 0011](../decisions/0011-project-structure.md) decision 1) |
| `build.cuda_architectures` | `env install`, for a build compiled for CUDA. Only a GPU environment has one, and a plain environment never reads it ([`envs.md`](envs.md) § 3.5) |
| `build.jobs` | `env install`, for every build's compile ([`envs.md`](envs.md) § 4) |
| `activation.preamble` | `job probe --write`, which copies it into the machine record's `settings`. From there it reaches each folder's run script, by the path [`framework.md`](framework.md) § 7.2 tells |
| `activation.command` | The same path. A run script enters an environment by it, after the preamble ([`envs.md`](envs.md) § 5.4) |
| both activation keys | Also read from `config.toml` by `env bootstrap`, for the lines it ends with where `femkit` is not on the shell's path ([`envs.md`](envs.md) § 7.3), and by `serve`, which starts the web server's child by them ([`web.md`](web.md) § 4) |
| `web.upload_max_mb` | `project upload`, and the web adapter's cap on an upload's body (below) |

**`web.upload_max_mb`** is the largest file one upload may send, in MB. It
has one meaning: a file's size limit. Its MB is the core's one megabyte, and
it becomes bytes through the core's units ([`core.md`](core.md) § 11). One
function, `settings.upload_limit`, reads it, in bytes, as each upload comes.
Both the operation's refusal and the web adapter's cap on an upload's body
use it ([`web.md`](web.md) § 5). While it is unset, every upload is refused,
naming the key ([`projects.md`](projects.md) § 7).

The web server's other keys are [`web.md`](web.md) § 5's: `[web.auth]`,
`web.tls`, `web.trust_proxy` and `web.public_name`. They are not built yet
(plan § 4, M7's remainder).

Every key is optional in the file, and its absence has the one consequence
its field states. Unknown keys are refused at load.

**The activation.** `activation.preamble` and `activation.command` have no
default, because nothing on the machine can reveal them. A login shell may
have the manager on `PATH` through a module that a batch job does not load.
A manager that answers here does not show that a batch job's shell can use
it. So femkit proposes neither. Unset and `[]` are different answers for the
preamble: unset means nobody has said, and `[]` means someone said nothing
is needed. Which form works on a machine is [`envs.md`](envs.md) § 5.4.

### 3.2 How it is made

`config init` makes the file and adds the keys it lacks. `config set`
changes one key. `env bootstrap` runs `config init` first
([`envs.md`](envs.md) § 7.3).

```mermaid
sequenceDiagram
    actor P as the person
    participant I as config init
    participant F as config.toml
    participant D as the .default files
    P->>I: config init, or env bootstrap, which runs it first
    I->>F: read the keys the file holds
    Note over I: each key the file lacks: given as an option,<br/>proposed from what is measured here,<br/>asked for, or left unset. Each value is checked by its field
    I->>P: on a terminal, the question of each key it asks for
    P->>I: an answer, or an empty one, which leaves the key unset
    I->>P: the plan: each key it adds, where its value came from, and each file it writes to copy
    P->>I: consent
    I->>F: each key added, under its help
    I->>D: each of the three, where it is absent or differs
    I->>P: each key added, kept or unset, and each file created, kept or rewritten
```

- **From the template.** `config init` writes the file from
  `femkit/data/templates/config.toml`, the settings file's template. The
  template is written as every template is ([`projects.md`](projects.md) § 7): its head
  names its chapter of the manual, `1-install.md`, once, and each key stands
  under its help (§ 3.1), commented out where the template leaves it unset.
- **The plan.** Like every changing command, `config init` first shows its
  plan ([`api.md`](api.md) § 3). The plan shows each key it will add, and
  where the value came from. A value is either given or proposed:
  - Given as an option: one option for each key, by its name or its `cli`
    spelling. A key whose field declares the flag that states it empty may
    be given by that flag (`InitRequest`, `config/requests.py`).
  - Proposed from what is found here, as the key's field says (§ 3.1). The
    GPU architectures the driver reports are measured.

  The plan also warns of each key `config init` asks for that stays unset.
  The warning says what that blocks and names the options, one step for
  each form of the command.

  The person consents to the plan, and `--yes` is that consent. Or the
  person runs it again with an option to change a value. `config init`
  reads this shell, its loaded modules and its GPUs, so it is offered on the
  command line alone ([`api.md`](api.md) § 2.2).
- **A default is never written.** A default applies while its key is unset.
  So an unattended run never fixes a value measured on one machine into the
  file for good. For example, `build.jobs` is the CPUs this process may use.
  On a cluster that is a login node's count, and inside an allocation it is
  the allocation's. A proposal is no default: while its key is unset,
  nothing applies. A proposal is written only when the person consents to
  the plan that shows it.
- **Questions.** Every question is asked as [`api.md`](api.md) § 3.1
  states: never under `--yes` or `--dry-run`, and never without a terminal.
  A key is asked for when its field declares its question (§ 3.1). Beside
  the question stand the key's help, what is measured here for it, and what
  its absence means. An empty answer leaves the key unset.
- **`paths.projects`** has no default: where the person keeps their
  projects is theirs to state, once, in `config.toml`
  ([ADR 0011](../decisions/0011-project-structure.md) decision 1). While it
  is unset, `config init` asks for it, saying what its absence blocks: no
  project can be listed, made or opened. `--projects` states it without the
  question. The folder need not exist: `project demos` or the first
  `project new` makes it ([`projects.md`](projects.md) § 1).
- **`activation.preamble` and `activation.command`** are never proposed
  (§ 3.1).
  - While the preamble is unset, `config init` asks for its lines. Beside
    the question it shows the loaded modules, when the shell lists them.
  - While the command is unset, `config init` asks for it. Its help says it
    is one of the forms the manager's kind declares (§ 3.1), with examples.
  - The preamble's question also takes `none`, which sets the list empty,
    as `--no-preamble` does. The question says so
    ([`api.md`](api.md) § 3.1).
  - `--preamble LINE` (repeatable) or `--no-preamble`, and
    `--activation COMMAND`, state them without the questions.
  - `--preamble` and `--no-preamble` given together are two options that
    clash, refused as [`api.md`](api.md) § 4.1 says.
- **Running `config init` again** adds only the keys the file lacks. It
  never replaces a value. It reports each key `added`, `kept` or `unset`.
  A key still unset is reported with what its absence means.
- **Where an added key goes.** A key that `config init` or `config set` adds
  goes directly under the line that shows it commented out, so it stands
  under its help. Where no line shows it, the key goes at its table's end.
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
  ([`api.md`](api.md) § 3). And since `env bootstrap` runs `config init`
  first, every bootstrap after femkit is updated brings the three files to
  the checkout's declarations. `config init`
  changes `config.toml` only as this section says. `config.toml.default`,
  copied over `config.toml`, restores every setting to its "when unset"
  rule. `paths.projects` and the activation keys are among them, and the
  person then states them again with `config init` or `config set`.
- **A setting's next step is built in one place**, `config/settings.py`,
  by its one builder, `settings.steps`. Where a command needs a key that is
  unset (§ 3.1 names what reads each key), the next step is one of these:
  - For a key the person states, it is `config init`, which asks for the key
    in words (`settings.asking`).
  - For a key `config init` proposes but cannot propose here, it is
    `config set`, one step for each form of it (`settings.setting`).
    An example is `build.cuda_architectures`.

  `config init`'s own report names each form of its options
  (`settings.options`). Each form is read from the field's declaration
  (§ 3.1). The flag that states a list empty is never spelled from the
  field's name. It is the one flag that `config init` and `config set` both
  take.

  The refusal is built in the same place: `settings.unset_refusal`, which
  every step that needs a key raises. It is `Unstated` · `setting-unset`,
  about the first key that is unset: one key, never several joined. Its next
  steps are the steps above.
- **`config set KEY VALUE...`** validates and writes one key, and keeps the
  file's comments and layout. It takes the value as `config init` takes its
  options: plain words, typed by the key's field (§ 3.1).
  - A key of one value takes one word:
    `config set paths.projects /data/projects`.
  - A list takes one word for each item:
    `config set build.cuda_architectures 80 90`.
  - A word may begin with `-` ([`api.md`](api.md) § 4.1).

  Giving no words never empties a list. A key whose field declares the flag
  that states it empty takes that flag, as `config init` does:
  `config set activation.preamble --no-preamble`. Its plan shows the list
  empty before the person consents. No other key is set empty.

  These requests are refused:
  - No words, more than one word for a key of one value, or the flag for
    another key. Each is refused about the key (`invalid-value`). Its next
    steps are each form of the command for that key (`settings.setting`).
  - Words beside the flag, `config set KEY WORDS --no-preamble`. These are
    two options that clash, refused as [`api.md`](api.md) § 4.1 says.
  - Words that the key's field does not take. They are refused at the key,
    as a file's value is. Where the refusal names values that would do, its
    next steps are the command with each of them, closest first. Otherwise
    its next steps are each form of the command for the key.
- **`config show`** prints every key with its value and where it came from:
  the file, or the "when unset" rule.

### 3.3 The page's theme — `theme.toml`, and its two templates

The person chooses the page's theme: its colours, sizes and type, all of it
([ADR 0029](../decisions/0029-the-persons-theme.md)). femkit's own theme is
the shipped `femkit/data/web/theme.toml` ([`web.md`](web.md) § 10.1). The
person's theme is a file in exactly that format, laid over it and read by
the one theme model, never a second declaration or schema.
[`web.md`](web.md) § 10.3 holds the file's rules: how it is merged, what is
checked, and how the page takes it.

| file | holds | written by | read by |
|---|---|---|---|
| `<config>/theme.toml` | What the person changes of femkit's theme, in the shipped theme's own format: any colour, size, space, type or other value the shipped theme holds. It is optional: where it is absent, the page draws femkit's theme | the person, by hand; never femkit | `config theme`. The page asks it each time it loads, and the command line prints it ([`web.md`](web.md) § 10.3) |
| `<config>/theme.toml.default` | femkit's whole theme. Every entry is commented out under its help, as a template shows a key it leaves unset ([`projects.md`](projects.md) § 7). So it sets nothing, as `config.toml.default` sets none | `config init`, where it is absent or differs (§ 3.2) | nothing of femkit's. The person copies it to `theme.toml` to start from femkit's theme, or to go back to it |
| `<config>/theme-colorblind.toml.default` | A preset that sets only the colours it changes, each under its help: the colours that carry meaning by their colour alone, held apart for a person with protanopia or deuteranopia ([`web.md`](web.md) § 10.3) | `config init`, where it is absent or differs (§ 3.2), from the shipped preset `femkit/data/web/colorblind.toml` | nothing of femkit's. The person copies it to `theme.toml` |

The person's theme is `theme.toml` alone, so changing a `.default` file
changes nothing.

## 4. Install records and run files

Their domain contracts own their contents. Their homes are these:

| file | home |
|---|---|
| an environment's manifest, check results and package lock | inside its prefix, and under `<locks>` ([`envs.md`](envs.md) § 4.3) |
| operation event logs and command logs | the operation directory ([`core.md`](core.md) § 6) |
| a stage's request and run script, a job's `job.sh` and scheduler header, the machine record's copy, runs | the study's run folder for the machine it is prepared for, as the project's layout declares it ([`projects.md`](projects.md) § 2; [`jobs.md`](jobs.md) § 1) |
