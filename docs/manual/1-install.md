# 1 · Install and set up

**Role:** manual
**Status:** current; what is not built yet is marked so
**Authority:** none of its own: it shows what femkit does, and the basic
tests run each example and hold it to what femkit prints

This chapter takes you from a fresh machine to a femkit that is ready for
your first project: the install, the commands you type every day, the
settings you choose — your package manager, how a job enters an environment,
where your projects live — and where femkit keeps its own files.

```mermaid
flowchart LR
    G["git clone<br/>~/femkit"] --> B["bash scripts/install-env.sh bootstrap"]
    B --> C["control environment femkit<br/>(femkit's own Python)"]
    B --> E["conda environments<br/>femkit-elmer, femkit-ngsolve, femkit-gmsh,<br/>femkit-model_prep, femkit-postprocess"]
    B --> L["~/.local/bin/femkit:<br/>femkit in every shell with ~/.local/bin on its path"]
    B --> H["~/.local/share/femkit:<br/>femkit's home, its own files"]
    B --> R["this machine's record"]
    B --> F["~/femkit/docs/formats:<br/>every key of every file, with its help"]
    B --> D["doctor: ready?"]
    D --> N["project demos — chapter 2:<br/>femkit's demos, your first project"]
    D -.->|"projects root left unset"| P["config init<br/>your projects root"]
    P -.-> N
```

## What you need

Linux, Bash, `flock`, and the mamba or conda package manager. On a
cluster, load the manager's module in your shell first, and do the install
inside an interactive allocation: a login node's limits stop large
compilations.

femkit runs from its own folder — the copy of its repository you clone,
called the **checkout** — and is never installed into Python. This manual
puts the checkout at `~/femkit`. The install writes a `femkit` command into
femkit's own environment, which runs femkit from that checkout in whatever
folder you are in, and puts a link to it at `~/.local/bin/femkit`. If you
move the checkout, run the install script again from its new place; until
then `femkit` says the checkout is gone.

## Install

One script builds everything femkit needs, each piece in its own
environment — a self-contained folder of programs and libraries that your
own Python and packages never see. Each is an ordinary conda environment,
which conda keeps where it keeps all of yours and lists in `conda env list`;
femkit names each `femkit-…`:

- the **control environment**, `femkit`, femkit's own Python, which runs
  every `femkit` command;
- one **engine environment** for each solver — femkit calls a solver an
  **engine** — `elmer` for Elmer, with Elmer/Ice and its NetCDF readers,
  and `ngsolve` for NGSolve (`femkit-elmer` and `femkit-ngsolve` to conda),
  each compiled
  from pinned sources and then proven: before any source is downloaded, its
  compilers must build and run a small program on your machine, and
  afterwards the solver must solve small problems with known answers to
  within their tolerances;
- the `gmsh` environment, Gmsh's, where your geometry scripts run and where
  Gmsh meshes for an engine whose plan meshes with it (chapter 7), proven
  the same way on a small geometry of known size, with the packages your
  projects add for those scripts (below);
- the `model_prep` environment, where the functions of your
  `definitions.py` run (chapter 3), and the `postprocess` environment, where
  your observables scripts run — numpy, scipy, matplotlib, netCDF4, xarray
  and meshio, and the packages your projects add (below);
- **this machine's record**: what femkit measured about the machine — its
  cores, memory, GPUs, and on a cluster its scheduler and queues;
- the **format pages**, in the checkout's `docs/formats/`: every key of
  every file you write, with its type, default and help, written from
  femkit's own source. A fresh clone has none until `bootstrap` writes
  them. After an update, `serve start` and `serve restart` write them
  again, and `femkit doctor` says while any still differs.

```bash
git clone https://github.com/Qing-LAB/femkit.git ~/femkit
cd ~/femkit
bash scripts/install-env.sh bootstrap
```

The script first lists the package managers it finds and asks which to
use, proposing the first; Every day, below, says where it looks. Then
`bootstrap` asks what nothing on the machine can tell it, in this order:

- your **projects root**: the one folder that holds all your projects and
  your global library (chapter 2); an empty answer leaves it for
  `config init` to ask later;
- the shell lines a job runs before it can use the package manager
  (`activation.preamble`) — on a cluster, typically a `module load` line; on
  a workstation, often none: then type `none`;
- how a shell enters an environment here (`activation.command`):
  `source activate`, `conda activate` or `mamba activate`.

On a 4-core workstation the whole install took about an hour, most of it
compiling NGSolve and Elmer.

Where the environments go is conda's to decide, as for every environment of
yours: they take several gigabytes, so on a cluster with a small home folder,
point conda at project storage in your own conda settings (`envs_dirs` and
`pkgs_dirs` in `~/.condarc`) before you install.

Conda manages the environments; femkit's recipe decides what goes into them.
Conda keeps them where it keeps yours, with its own package cache, its list
and its activation, all as you set conda up. What each holds is femkit's
list alone: your own channels, pinned packages and the packages conda adds
to every new environment of yours are set aside for femkit's, and femkit
names its channel by its full address, so no mirror or alias of yours sends
it elsewhere. A setting of yours that nothing can set aside — conda's
`override_channels_enabled: false`, for instance, which forbids femkit to
name its own channels — stops each install before it makes anything:
`bootstrap`'s plan already says so, naming the setting, the file it is in
and what to change there.

Each environment records which of your settings it set aside.

What it can find out on the machine it proposes instead of asking: the GPU
architectures your graphics driver reports, which the GPU environments are compiled
for (`build.cuda_architectures`). The proposal is a line of the plan, written
only when you agree to the plan.

How a program starts on several processors is no setting of yours: each
engine's environment brings its own compilers and its own MPI, and starts a
program on several processors with its own `mpirun`, on a workstation and on
a cluster alike.

It shows its plan — every step it will take, including an install it would
refuse and why — and asks before it starts. To answer everything on the
command line and be asked nothing, give `--yes` with the answers:

```bash
bash scripts/install-env.sh bootstrap --yes --no-preamble --activation 'conda activate' --projects ~/femkit-projects
```

On a cluster, `--preamble 'module load conda'` (once per line) takes the
place of `--no-preamble`. The activation must be one your package manager
has: `bootstrap` refuses `mamba activate` with conda before it starts, naming
the ones it has.

`bootstrap` ends with a report of each part. Where `femkit` is not yet on
your shell's path, it also prints the lines that enter femkit's control
environment the way you enter any conda environment of yours. Then it
names your next step, `femkit project demos`, which places femkit's
examples in your projects root (chapter 2) — after `femkit config init`,
which asks for that folder, while you have not chosen it yet.

Your conda environments now include femkit's:

```bash
conda env list
```

```text
# conda environments:
#
base                     /home/you/miniforge3
femkit                   /home/you/miniforge3/envs/femkit
femkit-elmer             /home/you/miniforge3/envs/femkit-elmer
femkit-gmsh              /home/you/miniforge3/envs/femkit-gmsh
femkit-model_prep        /home/you/miniforge3/envs/femkit-model_prep
femkit-ngsolve           /home/you/miniforge3/envs/femkit-ngsolve
femkit-postprocess       /home/you/miniforge3/envs/femkit-postprocess
```

## Every day

Open a shell and type `femkit …`: nothing needs activating first.
`bootstrap` linked the command at `~/.local/bin/femkit`, a folder most shells
put on their path once it exists. To put the link in another folder — one
already on your path, say `~/bin` — give `bootstrap` `--bin` and that folder,
through the install script by its full path, which works whether or not
`femkit` is on your path yet:

```bash
bash ~/femkit/scripts/install-env.sh bootstrap --bin ~/bin
```

`bootstrap` notes where it put the link, beside the command it links, and
every later `bootstrap` links there again until a `--bin` names another
folder; it then moves the link, removing the old one only while it is still
its own. It never replaces a file of yours at the link: it stops and names
it. `femkit doctor` says where the link is. Where this shell's path lacks the
link's folder, `bootstrap` says so and prints the one line to add to your
`~/.bashrc`:

```text
  - ~/.local/bin is not on this shell's PATH: add this line to your ~/.bashrc, or enter the control environment by the lines bootstrap ends with
      export PATH=/home/you/.local/bin:"$PATH"
```

`femkit` uses the manager the install script found, in any shell: the
manager need not be set up there (`conda init`). The script looks first in
`FEMKIT_ENV_MANAGER`, then for a manager on your shell's path — the one a
cluster's module loads — then where an old `conda init` or an active
environment points, then in the usual install folders; at each place, mamba
before conda. It proposes the first it finds, and asks which manager before
a command that changes environments. On a cluster, whether `femkit` works
without the manager's module loaded is not measured yet. To use another
manager, give its full path in `FEMKIT_ENV_MANAGER` in your shell, or run
the install script's `bootstrap` again and choose it there:
`bootstrap` writes the `femkit` command with the manager it uses.

```bash
bash ~/femkit/scripts/install-env.sh bootstrap   # choose another manager
femkit doctor                                    # then see that every part is ready
```

Your manager's activation enters femkit's own environment as it enters any
of yours, by its name, `femkit` (with conda, `conda activate femkit`), and
also puts `femkit` on your path.

`femkit …` works in any folder. A command that works on one
project takes the project you are in — your shell inside its folder — or
names it with `--project` from anywhere else:

```bash
cd ~/femkit-projects/square
femkit project check                     # the project this folder is in
femkit project check --project square    # the same, from any folder
```

One command never takes the project you are in, `material import`
(chapter 6).

## Is the machine ready? — `doctor`

```bash
femkit doctor
```

`doctor` reads, and changes nothing. It reports one line for each thing
femkit needs — the control environment, your settings file, this machine's
record, and each environment — with its state and, for anything not ready,
the command that fixes it; where no environment can be looked at, one line,
`environments`, says why. An environment installed only when you ask for it
and not installed yet is said so, with its install, and never counts; nor
does the line of its own an environment with developer tools has beside it
(below). `doctor` exits with 0 only when every line that counts is ready, so
a script can ask it too.

## Help on every command

Every command and every command group answers `--help`:

```console
$ femkit --help
Usage: femkit [OPTIONS] COMMAND [ARGS]...

  femkit — a solver-neutral finite-element workbench.

Options:
  --help  Show this message and exit.

Commands:
  case      the cases of a study: list them, or show one in full
  config    your settings on this machine
  doctor    Check whether this machine is ready
  env       environments: bootstrap, install, validate, list, clean, log
  job       jobs and machine records: launch, status, cancel, probe
  material  materials: import one from another source's file
  project   projects: start one, check it, list, rename or remove them
  result    a study's results: show them, compare two engines' solves
  schema    check femkit's definitions; write the format pages
  serve     the web page's server: start, stop, status
  study     a project's studies: list them, prep one, show its workflow
  web       build the web page from its sources, and run its tests

  (manual: 1 · Install and set up)
```

```console
$ femkit project new --help
Usage: femkit project new [OPTIONS] NAME

  Make a project from a template or one of your projects. It copies the files
  you write, never what femkit or a run wrote. A missing projects root is
  made, and a missing global library, starting with a copy of femkit's
  materials.

  Arguments:
    NAME  the new project's name: its path under the projects root

Options:
  --from SOURCE  what to copy: a template, by its name, or one of your
                 projects, by its path: one of `laplace_square` or
                 `layered_capacitor`
  --json         print one JSON document on stdout
  --dry-run      print the plan; change nothing
  -y, --yes      proceed without asking
  --help         Show this message and exit.

  (manual: 2 · Start a project)
```

A command's help says what it does, then its **arguments** — the words it
needs, written in capitals in its usage line, such as `NAME` — and its
**options**, the words that open with `--`. A **template** is a whole,
working project femkit ships, which you copy to start your own (chapter 2).
`stdout` is the screen, unless you send it elsewhere. The last line,
`(manual: 2 · Start a project)`, names the chapter of this manual that
explains the command; each file femkit starts you with names its chapter
the same way, once, in its first comment.

Every command that changes something shows its **plan** first — the
numbered steps it will take — and asks on your terminal whether to proceed
before it acts. Two options change that:

- `--dry-run` shows the plan and changes nothing;
- `--yes` agrees in advance, so the command runs without asking.

The examples in this manual use `--yes`, so you see the plan, each step as
it runs, and the outcome in one go. Every command also takes `--json`, which
prints one JSON document instead, for a script to read.

## Your settings — `config`

femkit keeps your choices for this machine in one file, `config.toml`; each
setting in it is a **key**. `config show` prints every key, its value, and
what it means while it is unset. On a machine with no settings yet:

```console
$ femkit config show
[config show] no `config.toml`: every key is unset
  key                       value  when unset
  paths.projects            unset  no project can be listed, made or opened
  build.cuda_architectures  unset  a GPU environment cannot be installed
  build.jobs                unset  as many as the CPUs femkit may use here; on a cluster, your allocation's
  activation.preamble       unset  `job probe --write` and `serve start` are refused
  activation.command        unset  `job probe --write` and `serve start` are refused
  web.upload_max_mb         unset  uploads from the page are refused
```

Every line femkit prints opens with the command in brackets, here
`[config show]`. femkit keeps `config.toml`, as all its own files, in one
folder, its home, `~/.local/share/femkit` (below).

The one setting every project needs is `paths.projects`, your projects root.
`config set` writes one setting, its value typed as you would type it in any
command:

```console
$ femkit config set paths.projects ~/femkit-projects --dry-run
[config set] plan: 1 step
  1. set paths.projects: unset -> ~/femkit-projects
$ femkit config set paths.projects ~/femkit-projects --yes
[config set] plan: 1 step
  1. set paths.projects: unset -> ~/femkit-projects
[config set] 1 step; logs in `~/.local/share/femkit/state/operations/config/20261125T181904.913703Z`
[1/1] set paths.projects: unset -> ~/femkit-projects
[config set] set paths.projects: unset -> ~/femkit-projects, in `~/.local/share/femkit/config/config.toml`
```

With `--dry-run`, femkit prints the plan and stops. With `--yes`, it prints
the plan, then runs it: the line with `logs in` names the folder where it
keeps a log of what it did, then each step is counted as it runs — `[1/1]`,
the first of one — and the last line is the outcome. The folder need not
exist yet: `project demos` or your first project makes it (chapter 2).

A setting that holds a list takes one word for each item, as
`build.cuda_architectures 80 90`. A setting that holds one value takes one
word, so a value with spaces goes in quotes. femkit refuses anything else
rather than guess what you meant. A **refused** command changes nothing, and where there
is something to type instead, femkit prints it under `next -- instead:`, ready
to copy:

```console
$ femkit config set build.jobs 8 16 --yes
[config set] refused: `build.jobs` takes one value, and 2 were given: `8 16`; a value with spaces goes in quotes
next -- instead:
    femkit config set build.jobs VALUE   # VALUE e.g. 8
```

Giving no words never empties a list: `femkit config set activation.preamble
--no-preamble` states that a job here runs no shell lines first, by the option
`config init` takes too (below). Words beside `--no-preamble` contradict it:
femkit refuses the two together, naming both, and you keep the one you meant:

```console
$ femkit config set activation.preamble 'module load conda' --no-preamble --yes
[config set] refused: `VALUE...` and `--no-preamble` contradict each other: give one
```

`config show` now reads the file:

```console
$ femkit config show
[config show] read `~/.local/share/femkit/config/config.toml`
  key                       value              when unset
  paths.projects            ~/femkit-projects
  build.cuda_architectures  unset              a GPU environment cannot be installed
  build.jobs                unset              as many as the CPUs femkit may use here; on a cluster, your allocation's
  activation.preamble       unset              `job probe --write` and `serve start` are refused
  activation.command        unset              `job probe --write` and `serve start` are refused
  web.upload_max_mb         unset              uploads from the page are refused
```

`web.upload_max_mb` is the largest file, in MB, you may send into a project
from the web page (chapter 2); a megabyte, here as everywhere in femkit, is
1024 × 1024 bytes. `build.jobs` is how many compile jobs an
environment's build runs at once; while it is unset, as many as the CPUs
femkit may use here — on a cluster, your allocation's. Set it lower to
leave some for other work. `build.cuda_architectures` and `activation.command`
are answers the install asks for or proposes: Install, above, says what each
one is for.

Two more `config` commands:

```bash
femkit config init    # write config.toml from its template, adding only the keys it lacks
femkit config path    # where femkit keeps its files on this machine, and what chose that folder
```

`config init` is what `bootstrap` runs to write your settings, asking for
each one nothing on the machine reveals; it never replaces a value you set,
and `config set` changes one. Its options give the answers on the command
line instead, one for each key, and `bootstrap` takes the same:

```console
$ femkit config init --help
Usage: femkit config init [OPTIONS]

  Add the settings config.toml lacks. Asks for each one nothing here can
  measure, never replaces a value, and writes the .default files beside it to
  copy.

Options:
  --projects PROJECTS             paths.projects: the folder that holds your
                                  projects and your global library
  --cuda-architectures CUDA_ARCHITECTURES...
                                  build.cuda_architectures: the GPU
                                  architectures the GPU environments are built
                                  for
  --jobs JOBS                     build.jobs: how many compile jobs an install
                                  runs at once
  --preamble PREAMBLE...          activation.preamble: the shell lines a job
                                  runs here first, if any, such as a `module
                                  load`
  --activation COMMAND            activation.command: how a shell here enters
                                  an environment: a form your manager declares
  --upload-max-mb UPLOAD_MAX_MB   web.upload_max_mb: the largest file, in MB,
                                  you may upload from the page
  --no-preamble                   activation.preamble = []: this machine needs
                                  none
  --json                          print one JSON document on stdout
  --dry-run                       print the plan; change nothing
  -y, --yes                       proceed without asking
  --help                          Show this message and exit.

  (manual: 1 · Install and set up)
```

Every key, with its type, is listed in the [settings file's
format page](../formats/config.md).

## The page's look — your theme

The web page's colours, sizes and type are femkit's theme. You can change any
of them with a file of your own, `theme.toml`, beside your `config.toml` (the
folder `femkit config path` names): what it sets is laid over femkit's theme,
one value at a time, and everything it does not set stays femkit's. The page
reads it each time it loads — reload the page to see a change; nothing is
rebuilt or restarted.

`config init` — and so every `bootstrap` — writes three files beside it for
you to copy, each holding femkit's defaults; femkit itself never reads them,
and writes them again whenever femkit's own change:

```text
config.toml.default             the settings file as femkit ships it: every key under its help, none set
theme.toml.default              femkit's whole theme: every value commented out under one line saying what it colours
theme-colorblind.toml.default   a colour-blind preset: the colours that tell things apart by colour alone
```

To start from femkit's theme, copy `theme.toml.default` to `theme.toml` and
remove the `#` before each value you change. The colour-blind preset sets the
colours of the sections — each stage wearing the colour of the section it is
made from — the wires and the cards' states so they stay apart for a person
with protanopia or deuteranopia, in light and dark alike: copy `theme-colorblind.toml.default` to `theme.toml` to use it.
Delete `theme.toml` to go back to femkit's theme.

A theme of your own is written exactly as femkit's: here, the Mesh section's
cards — your mesh recipes, and the meshing and conversion stages made from
them — in another blue, in the light scheme alone, and a misspelt name:

<!-- write ~/.local/share/femkit/config/theme.toml -->
```toml
[color.named]
# the Mesh section, in a blue I tell apart
section-mesh = { light = "#0072b2" }
section-msh = { dark = "#56b4e9" }
```

`config theme` says what your file changes, and what it leaves out:

```console
$ femkit config theme
[config theme] `~/.local/share/femkit/config/theme.toml`: 1 value laid over femkit's theme
  key                             value
  color.named.section-mesh.light  "#0072b2"
  x left out: `section-msh` is no colour here; did you mean `section-mesh`?
      ~/.local/share/femkit/config/theme.toml, line 4: color.named.section-msh
      one of: `section-mesh`, `section-study`, `section-physics` or 81 more
```

`one of:` lists the names that would do there, the closest first. A value
with a mistake — a name femkit's theme does not hold, or a value that
is no colour, or a space off the 4-pixel grid — is left out, femkit's own
value kept in its place, and the rest of your file still taken; the page says
the same in a notification when it loads. A colour that leaves a text or a mark
too faint on its background is drawn as you wrote it, with a warning naming
both colours and their contrast.

## Where femkit puts things

femkit keeps everything it writes on its own account in one folder, **femkit's
home**, `~/.local/share/femkit`. Outside it lie only your projects root, the
`femkit` link, and femkit's environments. The environments are conda's, kept
where conda keeps all of yours (`envs_dirs` in your conda settings); what
femkit records of each lies inside that environment's own folder, and the
`femkit` command itself inside femkit's own environment:

```text
~/.local/share/femkit/       femkit's home
├── config/                  your settings, config.toml; this machine's record, machine.toml; and
│                            machines/, the records of other machines you copied here
├── locks/                   what keeps two commands from changing one thing at once, and the saved
│                            package list of each environment, to rebuild it as it was
├── cache/                   downloads and build files: safe to empty at any time
├── state/                   the log of every command that changed something, the web page's logs,
│                            and where each job you launched runs
└── run/                     a running web page's files, a folder for each machine
~/.local/bin/femkit          the link that puts `femkit` on your path (`--bin`, above)
~/femkit-projects/           your projects root: your projects and your global library
```

`femkit config path` prints the home on your machine, what chose it, each
folder of it with what is in it, and your projects root. Every folder femkit
uses in its home, each with what it holds, is listed in the [home's
format page](../formats/home.md).

### Another home: `FEMKIT_HOME`

To keep femkit's files elsewhere — on a cluster whose home folder is small —
name the folder in `FEMKIT_HOME`, in your `~/.bashrc`:

```bash
export FEMKIT_HOME=/scratch/you/femkit
```

Every folder above then lies under it: femkit never keeps one folder in one
place and another elsewhere, and everything femkit starts — the web page's
server, a job — writes into the home it was started with. A folder written
from `~` is your home folder's; a path that is not absolute is refused,
naming the variable, so femkit never takes its home from the folder you
happen to be in. The web page's server listens on a socket file in `run/`;
where the path to it is too long for a socket, `serve start` refuses and
offers `FEMKIT_HOME` at a shorter path.

**A home of its own for a trial.** `FEMKIT_HOME=/tmp/trial femkit …` runs
femkit as if on a fresh machine — no settings, no record, no logs of yours.
Such a home only reads your conda environments: never install, add
packages to, clean or rebuild one from it, nor write into your projects root — give it a
projects root of its own.

## The environments — `env`

Each step of a calculation runs in an environment of its own: a project's
definitions in `model_prep`, and each of a case's stages where chapter 7
says, by the route of the engine you choose when you prep the study.
`bootstrap` installs and checks the five default environments, `elmer`,
`ngsolve`, `gmsh`, `model_prep` and `postprocess`. These commands look after
them afterwards:

```bash
femkit env list                 # every environment, its name with conda, its state, and whether its GPU path is proven
femkit env install ngsolve      # install one; an interrupted install resumes where it stopped
femkit env install --all        # every default environment
femkit env validate ngsolve     # run its checks again: small problems with known answers
femkit env validate ngsolve --gpu   # the GPU checks, on a machine with a GPU
femkit env log ngsolve          # the last command run on it: each step, how it ended, its log
femkit env clean ngsolve        # remove it; install it again any time
femkit env bootstrap            # what the install script runs once femkit's own environment is ready
```

An environment is `ready` only when its checks pass on this machine. The
GPU environments are environments of their own, `ngsolve-cuda` and
`elmer-cuda` (`femkit-ngsolve-cuda` and `femkit-elmer-cuda` to conda),
installed only when you ask for them by name. A study that asks for GPUs
runs its engine's own stages in one of them (chapter 3), so a GPU machine
needs only that one of the engine's two. `web`, which the web page needs
(below), is also installed only when you ask for it, unless you ask `bootstrap` for
the developer tools it holds (below). `env install NAME --clean` rebuilds
one from scratch, its saved package list discarded.

### The GPU checks — `--gpu`

`env validate NAME --gpu` runs the checks that need a GPU, with the CPU checks
each is compared with, and adds their results to those of the CPU checks
already run — so it is refused until its CPU checks have run: an install runs
them, and so does `env validate NAME`. Run it
where a GPU is: without one, its checks fail, each saying the device was not
there. An environment with no GPU check refuses it; for `ngsolve` or `elmer`,
the refusal names its GPU environment, `ngsolve-cuda` or `elmer-cuda`. `env list`
says whether each environment's GPU path is proven.

An install's plan says, for each environment, what it does there, in a
sentence — "build it from its definition, removing any old one first, then
validate it" — with its steps below it. When femkit's recipe for an
environment changes — a new version, another package — the environment
reads `outdated`, and `env install` removes it and builds it again from
scratch: it never adds only what changed to the old one. The packages your
projects add are the one thing added to an environment as it stands.

To update femkit, pull the new version into the checkout (`git pull` in
`~/femkit`), then run `femkit doctor`: it names whatever the update left
out of date, each with the line that brings it current — the install
script's `bootstrap` for femkit's own environment, `env install` for any
other, `schema docs` for the format pages and the web page's generated
inputs. `serve restart` brings the web page up to date too.

femkit knows each environment by the name conda gives it, `femkit-…`, in the
folders where conda keeps environments. A folder of that name there which
conda does not list as an environment — left over from something else — is
in the way: `env list` says so, naming the folder, and femkit never makes an
environment over it nor removes it; remove it or move it aside yourself, and
install again.

Whatever femkit starts in an environment — an install's build, a check, your
`definitions.py`, the web page's server, a job — starts clean: it keeps your
home, your locale and your conda settings, and none of what your own shell
has set for other work — another active environment, your own Python's
settings, compilers and library paths, shell functions of your own — so
nothing of your shell reaches a solver but what the environment itself sets.
Then conda enters the environment, by its name, as it enters any of yours.
femkit itself, from the `femkit` command, keeps your shell, so it sees your
machine as you do — its modules, its scheduler, its GPUs — but never your
own Python's settings or packages.

## This machine's record — `job`

```bash
femkit job machines           # every machine record, or one with where each fact came from
femkit job probe              # measure this machine and show the record; --write keeps it
```

`job probe --write` writes the record after `activation.preamble` and
`activation.command` are set. It writes it as `machine.toml` in femkit's
settings folder, `~/.local/share/femkit/config/`. On a cluster, `--set` says where one of the
scheduler's commands is, when femkit cannot find it — your site's own submit
command, `--set scheduler.commands.submit=PATH`, is enough for femkit to know
the scheduler — and `--scheduler` names the scheduler when femkit still
cannot tell.

To prep studies on your workstation for a cluster, carry the
cluster's record over: on the cluster, `femkit job probe --write --name
cluster-a` writes it as `machines/cluster-a.toml` in femkit's settings
folder; copy that file into the same folder on your workstation, and
`femkit job machines` there lists it. `local` always names the machine a
command runs on, so `--name local` is refused: its record is
`machine.toml`.

## Computed definitions — `model_prep`

A project that computes a value in Python (chapter 3, `definitions.py`)
needs femkit's `model_prep` environment — numpy, scipy, netCDF4 and xarray,
nothing built — which `bootstrap` installs with the others:

```bash
femkit env install model_prep
```

`project check` and `study prep` say so when a project needs it and it is
not there.

## Your scripts' own packages

Your scripts run in femkit's environments:

- your geometry scripts (chapter 3, `geometry.py`) run in `gmsh`, which
  holds Gmsh and numpy;
- the scripts that compute your observables (chapter 3, `observe.py`) run
  in `postprocess`, which holds numpy, scipy, matplotlib, netCDF4, xarray
  and meshio.

A project whose scripts need more lists them once in its project file, in
`packages` (chapter 3): a conda package by its name, or a small table naming
a conda or a pip package with the name a script imports it by. The list
names no environment: every environment your scripts run in takes it, `gmsh`
and `postprocess`, and never `model_prep`, where `definitions.py` runs on
what femkit ships. A copy of the project carries them. Each machine
installs them:

```bash
femkit env install gmsh postprocess
```

This installs each environment's own set, and every conda package any
project under your projects root lists, in one solve; then each pip package,
by the environment's own pip.

`project check` checks what `observe.py` imports before anything runs. What a
geometry script imports is not checked before it runs yet: a package
missing from `packages` stops the script with Python's own message, in its
run's log.

Adding a package to a project later leaves the environment as it is.
`femkit env list` says it lacks a package your projects add, and `femkit
doctor` names it after `to add:`. The same `femkit env install` installs it
into the environment as it stands. A package added makes no stage anew: the
job of a geometry that failed for want of it is launched again, and the
geometry runs again in the same folder. A package femkit's own set already holds
— numpy, say — is never installed again where it is held, nor held to another version, and still goes
into each other environment your scripts run in that lacks it: `project check` says so at its line of
your project file.

## The web page — `serve`

femkit's web page runs its commands and shows each one's progress, and it
shows femkit's documents — this manual among them — with their tables and
diagrams drawn. It needs the `web` environment
(`femkit env install web`), and both activation settings: the page's server
enters the `web` environment as a job does, by your `activation.preamble`
and `activation.command`, so `serve start` is refused while either is unset,
naming `config init`. `serve start` builds the page from femkit's source
before it starts the server: the first time, and whenever an update of
femkit changed the page since. Where an update changed only the format
pages, it writes those, and builds nothing. `serve restart` does the same
before it restarts it. The first build takes the page's packages from npm's
registry, over the network.

```bash
femkit serve start        # start the page's server in the background and print the address to open
femkit serve status       # every server you run here: is it up, and does it answer
femkit serve status --port 8000   # that one server, and the address to open again, with its token
femkit serve stop         # stop it
femkit serve restart      # start it afresh, keeping its address
femkit serve foreground   # run it in this terminal; Ctrl-C stops it
```

On a workstation the page listens on `127.0.0.1`, port 8000 (`--port` to
change). On a cluster's login node it listens on a socket only your account
can open (`--socket`; `--tcp` for a port instead), which you reach from your
own computer through `ssh -L`. `--socket` and `--port` name two different
servers, so every `serve` command refuses them together, naming both. The
page shows your projects as cards; open
one to see it as a flowchart — a card for each file, its section told by the
card's colour, shape and icon (the legend button shows each), its state in its
badge, its findings counted; and a small card for each definition, with its
value — and Runs to see a study's stages in the engine chosen beside the
study — picked for you when only one engine can solve it, and where none
can, the chooser says why — one job at a time, chosen beside the engine by
its case's values, `size-0.05m`, each card with its state's word, with Prepare
after the choosers, which is `study prep` and shows prep's plan before it
writes anything. The project
file itself is no card: the Master list tab beside the flowchart lists it, then every
part by section — your definitions and materials first — each with its state's word
or value and its findings; press one to find its card. Each card says its facts
in your own names and values, then its ports — `domain vacuum` among them, a
group and what stands on it — each with a dot a wire plugs
into, on the side facing the cards its wires come from, and a finding counted
on the port it belongs to. A stage's card in Runs holds only its words, `mesh`,
`up to date`, `size 0.05 m`, with one dot on its left where the files it
takes come in and one on its right where the files it gives go out. One wire
joins two stages, however many files flow between them: a click on it lists
them, and a wire carrying more than one kind of file is drawn in the plain
wire colour. A file no stage reads is listed in its stage's Details. A card's state shows as its word, `up to date`;
the Details tab says its state's name beside it. A study's card names no engine — the engine is
chosen in Runs, beside the study; an observables part stands after the studies it
reads, a wire running from each study into its `studies` port. The wires
are coloured by what they carry. Drag any card anywhere: where it stands is the page's alone, kept
while the page is open and never saved, and Reset layout puts every card
back. In Runs each job is a drawing of its own: a job you choose for the
first time opens with all its cards in view, and one you come back to
stands as you left it. A card's copy button, or its menu, puts a copy of it elsewhere — the
same file, so selecting either lights both — and the wires are shared out
among the copies: each wire runs to one card at each end, a card takes more
than one of its wires only when there are fewer cards than wires — and then
every card takes one before any takes a second — and of the ways that keep
to this, the one with the shortest wires in all, chosen again as you move
cards. Put a copy of `height` beside each input that uses it and each takes
its own input's wire; a copy left far away still takes one while there are no
more cards than wires; copies too live only in the page. The project itself heads the
canvas in a small banner at its top-left, which stays put while you pan and
zoom: its name, its description, its note, and how many cards each section
holds; its button
folds it to its name. Any part's file, or any definition, may carry a note
of your own, `note = "what this is for"` — at the top of a part's file, or
under `[definitions.height]` — and its card shows it on one line under its
name, after a pencil, the whole note when the mouse rests on it and in
Details; femkit never writes it, and changing it changes no case. Click a wire to light
it and its two cards and read what names what, and at which key — moving the
mouse over the canvas lights nothing; a card's chevron folds it to its title.
Every other command is a form
under Operations, where a field's `?` opens this manual at the section that
explains it further, where one does. The commands that read your shell,
such as `env install` and `config init`, are typed in your shell: where the
page names one, it shows it as a line to copy. Light and dark are switched
from the top bar. The top bar opens with the way
back, `Projects › square › Parts`: Projects returns to the list of your
projects from anywhere, and the project's name to its flowchart. Each
project's card in that list carries what
you may do to it now — copy it, rename it, download it as one zip, upload a
file into one of its folders, or move it to the trash — each showing what it
will do before it does it. After you update femkit, `femkit serve
restart` builds the page anew where the update changed it, and restarts
its server. If `femkit web
build` built the page anew while its server ran, the page says the server
is older than the page. It shows the line to type that restarts that very
server, `femkit serve restart --port 8000` for the one on port 8000 or
`--socket` for the one on the socket, and draws nothing until it is
restarted.

To change a file on the page, open its card: the page's text editor shows
the file, each finding at its line, a key's help when the mouse rests on it,
and the values a key allows as you type. Save first shows what the change
affects — the stages it would make anew — and writes the file only when you
agree.

Not built yet on the page: saving your `definitions.py`, moving about by
keyboard beyond Tab and Enter, a palette of each template's parts to copy
into your project, and Runs drawing one job at a time, chosen in its
header.

## Commands for changing femkit itself

Four commands are for someone who changes femkit's own files, not for using
it:

```bash
femkit schema check    # load every definition femkit ships, and report each problem
femkit schema docs     # write the format pages, the web page's generated inputs and the install script's data from femkit's definitions again
femkit web build       # write those files, then build the web page from its sources, with the web environment
femkit web test        # run the web page's tests, in the web environment
```

`web build` installs the page's packages exactly as
`frontend/package-lock.json` pins them; `web build --relock` first works the
lock file out again from `frontend/package.json`, after you change a package
there.

`web test` runs every test of the page, from the checkout, inside the web
environment; given test files or tests under `tests/web`, it runs only
those. It ends with what the test runner says about the run: what passed,
and each test that failed with its reason. Every run's log is kept under the
checkout's `.test-progress/`. A run of every test on code that already ran
them all is refused, since its result stands; `--again` runs them anyway,
after the machine or an environment changed. The page's browser tests need
the developer tools (below). femkit's other tests run on the control
environment's own Python, as [`CONTRIBUTING.md`](../../CONTRIBUTING.md) says.

## Developer tools — `--with-dev-tools`

The web page's own tests drive it in a browser: Playwright, pytest-playwright
and a headless Chromium, a download of about 115 MB. Nobody needs them to use
femkit, so no install takes them unless you ask:

```bash
femkit env install web --with-dev-tools   # add them to the web environment, installing it first where it is not there
bash ~/femkit/scripts/install-env.sh bootstrap --with-dev-tools   # set up this machine with them: bootstrap installs web too
```

They go inside the web environment's own folder — the browser too, never
into `~/.cache` — and are removed with it; nothing needs administrator
rights. Run again, the flag takes only what is missing — the browser too,
when its download never finished. An install that makes `web` — a rebuild too — without the flag
leaves them out, and its plan says so, naming the flag. The flag on an
environment that has no developer tools is refused, naming those that have
some; with `--all`, which installs none that has any, the plan says so and
names them. Your own pip settings — a `pip.conf` of yours, an index mirror
in it — are not used for them, as your conda settings are not used for any
environment: the recipe decides what goes in.

Once `web` is installed, `femkit doctor` has a row `web opt-in` beside its
own: whether its developer tools are there and, where they are not, `femkit
env install web --with-dev-tools` — never counted against the machine being
ready. `femkit env list` names the ones missing, with the same command.

With them, `femkit web test` runs the web page's tests (above). A browser
test skips where the tools are absent, naming the command that adds them,
and where its browser cannot start — a cluster's login node lacks the
libraries a desktop browser needs — naming that. The developer tools are
for a workstation.

## What is not built yet

Solving through a cluster's scheduler is not built yet. Today
femkit installs and proves the solvers; starts and checks your projects;
preps a study for Elmer or NGSolve — its cases, the geometry job, and one job for each case
that meshes, solves and observes it — and runs them on a workstation, or by `bash job.sh` on
a machine without femkit: chapters 2 to 7.
