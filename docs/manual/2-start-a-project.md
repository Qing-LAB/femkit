# 2 · Start a project

**Role:** manual
**Status:** current
**Authority:** none of its own: it shows what femkit does, and the basic
tests run each example and hold it to what femkit prints

A project is one folder of files you write: what you simulate, on which
geometry, with which materials, and what you vary. You never start from an
empty folder: you look at femkit's **demos** — its examples, ready to open,
check and run — then copy a **template** — a whole, working project femkit
ships — or one of your own projects, and change the copy. A project you no
longer want goes to a trash you can take it back from; one you want
elsewhere goes as one zip.

```mermaid
flowchart LR
    D["project demos"] --> DM["~/femkit-projects/demos/&lt;template&gt;<br/>femkit's examples, to look at and run"]
    T["a template<br/>laplace_square, layered_capacitor"] --> N["project new NAME --from …"]
    O["one of your projects"] --> N
    N --> P["~/femkit-projects/NAME/<br/>your copy, to change"]
    D -.->|"the first time only"| R["~/femkit-projects/<br/>the projects root, and its<br/>global library"]
    N -.->|"the first time only"| R
    P --> M["project rename · project remove<br/>project restore · project archive"]
```

## Your projects root

All your projects live in one folder, your **projects root**, which you
chose when you installed femkit (chapter 1). If you have not set it yet:

```console
$ femkit config set paths.projects ~/femkit-projects --yes
[config set] plan: 1 step
  1. set paths.projects: unset -> ~/femkit-projects
[config set] 1 step; logs in `~/.local/share/femkit/state/operations/config/20261130T170642.272266Z`
[1/1] set paths.projects: unset -> ~/femkit-projects
[config set] set paths.projects: unset -> ~/femkit-projects, in `~/.local/share/femkit/config/config.toml`
```

Until your first project exists, the folder need not exist either, and
femkit says so:

```console
$ femkit project list
[project list] refused: the projects root `~/femkit-projects` (`paths.projects`) is not a folder: `project demos` or a first `project new` makes it
next -- instead:
    femkit project demos   # placing the demos makes it
    femkit project new NAME --from SOURCE   # or your first project makes it
    femkit config set paths.projects VALUE   # the folder that holds your projects; VALUE e.g. /path/to/projects
```

Under `next -- instead:`, femkit prints the commands that would get you
further, ready to copy, each with a comment after `#` saying what it is for:
here, placing femkit's demos, making the first project, or choosing another
root. A word in capitals — `NAME`, `SOURCE` — or a made-up path such as
`/path/to/projects` is yours to fill in. Most refusals end this way.

## femkit's demos

Each template femkit ships is also a **demo**: a copy of it femkit places
in your projects root, in `demos/`, for you to open, check and run before you
write anything — an ordinary project in every way. `project demos` places
them; `env bootstrap` ends by naming it (chapter 1):

```console
$ femkit project demos --yes
[project demos] plan: 4 steps
  1. make the projects root ~/femkit-projects
  2. make the global library ~/femkit-projects/materials, with a copy of femkit's materials: vacuum
  3. place the demo laplace_square at ~/femkit-projects/demos/laplace_square
  4. place the demo layered_capacitor at ~/femkit-projects/demos/layered_capacitor
[project demos] 4 steps; logs in `~/.local/share/femkit/state/operations/project.demos/20261130T220141.802737Z`
[1/4] make the projects root ~/femkit-projects
[2/4] make the global library ~/femkit-projects/materials, with a copy of femkit's materials: vacuum
[3/4] place the demo laplace_square at ~/femkit-projects/demos/laplace_square
[4/4] place the demo layered_capacitor at ~/femkit-projects/demos/layered_capacitor
[project demos] 2 demos placed and 0 replaced in `~/femkit-projects`
  name               state    does
  laplace_square     missing  placed
  layered_capacitor  missing  placed
next -- check each:
    femkit project check --project demos/laplace_square   # check it
    femkit project check --project demos/layered_capacitor   # check it
```

The first `project demos` — or your first project, whichever comes first —
makes the projects root, and with it your **global library**, named so
since every one of your projects can use it. It starts with a copy of the
materials femkit ships — its **shipped materials**, today one, `vacuum` —
which are yours from then on. Chapter 6 is about materials.

`project list` shows the demos among your projects, each with its **state**:
`current` while it is as femkit placed it:

```console
$ femkit project list
[project list] 2 projects in `~/femkit-projects`
  name                     studies                 demo
  demos/laplace_square     potential_distribution  current
  demos/layered_capacitor  potential_distribution  current
```

A demo is named by its folder, `demos/laplace_square`, as any project is:
`femkit project check --project demos/laplace_square` checks it, and chapter
7 runs it. You may change it, as a project of yours — but `demos/` is
femkit's: you make no project of your own there, and a demo is never
renamed or moved to the trash. To make one yours, copy it (below).

## The templates

femkit ships two templates, each a small electrostatics problem whose exact
answer is known:

| template | what it is |
|---|---|
| `laplace_square` | a square of vacuum, 0 V on its left side and a bias on its right, insulated top and bottom; the potential rises linearly, so the centre holds half the bias on any mesh. Its study `potential_distribution` solves for the potential across the square on three meshes, each finer than the last; its observables part `midpoint_potential` reads the potential at the centre. |
| `layered_capacitor` | a capacitor of two layers: two materials side by side between the same two potentials, relative permittivities 1 and 4, with the face between them named. Its study `potential_distribution` solves for the potential through both layers, one calculation; its observables parts read it — `layer_potentials` the potential at three points, `layer_energies` the energy stored in each layer — each with an exact answer to compare. |

`project new` needs to know what to copy; without `--from` it lists the
templates:

```console
$ femkit project new square
[project new] refused: name what to copy with `--from`: a template or one of your projects; the templates: `laplace_square` and `layered_capacitor`
next -- instead:
    femkit project new square --from laplace_square
    femkit project new square --from layered_capacitor
```

`--dry-run` shows what it would do:

```console
$ femkit project new square --from laplace_square --dry-run
[project new] plan: 1 step
  1. copy 10 files of laplace_square to ~/femkit-projects/square
```

The root and its library are there already, made with the demos; on a root
without them, the first project makes them, as `project demos` did. Then it
copies the template:

```console
$ femkit project new square --from laplace_square --yes
[project new] plan: 1 step
  1. copy 10 files of laplace_square to ~/femkit-projects/square
[project new] 1 step; logs in `~/.local/share/femkit/state/operations/project-square/20261130T220146.468271Z`
[1/1] copy 10 files of laplace_square to ~/femkit-projects/square
[project new] made `~/femkit-projects/square` from `laplace_square`: 10 files
  copied
  components/square/component.toml
  components/square/geometry.py
  definitions.py
  materials/vacuum/material.toml
  mesh/uniform.toml
  observables/midpoint_potential/observables.toml
  observables/midpoint_potential/observe.py
  physics/electrostatics.toml
  project.toml
  studies/potential_distribution.toml
next -- check the new project:
    femkit project check --project square   # check it
```

A second project, from the other template:

```console
$ femkit project new layers --from layered_capacitor --yes
[project new] plan: 1 step
  1. copy 13 files of layered_capacitor to ~/femkit-projects/layers
[project new] 1 step; logs in `~/.local/share/femkit/state/operations/project-layers/20261130T220147.649312Z`
[1/1] copy 13 files of layered_capacitor to ~/femkit-projects/layers
[project new] made `~/femkit-projects/layers` from `layered_capacitor`: 13 files
  copied
  components/slab/component.toml
  components/slab/geometry.py
  definitions.py
  materials/dielectric_1/material.toml
  materials/dielectric_2/material.toml
  mesh/uniform.toml
  observables/layer_energies/observables.toml
  observables/layer_energies/observe.py
  observables/layer_potentials/observables.toml
  observables/layer_potentials/observe.py
  physics/electrostatics.toml
  project.toml
  studies/potential_distribution.toml
next -- check the new project:
    femkit project check --project layers   # check it
```

Your projects root now holds this:

```text
~/femkit-projects/
├── materials/                       your global library
│   └── vacuum/material.toml
├── demos/                           femkit's demos, ordinary projects
│   ├── laplace_square/
│   └── layered_capacitor/
├── square/                          one project
│   ├── project.toml                 the project file
│   ├── components/square/
│   │   ├── component.toml           what the geometry script promises, and the material of each group
│   │   └── geometry.py              the geometry script
│   ├── materials/vacuum/material.toml   the project's own vacuum
│   ├── mesh/uniform.toml            a mesh recipe: the mesh you want, whatever meshes it
│   ├── observables/midpoint_potential/  an observables part: what each solved case gives
│   │   ├── observables.toml         the studies it reads, and each observable
│   │   └── observe.py               the functions that compute them
│   ├── physics/electrostatics.toml  the physics: the equation and the conditions on each boundary
│   └── studies/
│       └── potential_distribution.toml  a study: what is solved, on which geometry, and what varies
└── layers/                          another project
    └── …
```

Chapter 3 goes through each of these files. The Laplace template carries a
`vacuum` of its own beside your library's; a project's own material comes
first (chapter 6).

On the page, the projects list is `project list`: a card for each project,
and a card for each template that starts a new project from it,
`project new`. Each project's card carries its copy, `project new --from`
that project.

`project list` shows your projects, each with its studies:

```console
$ femkit project list
[project list] 4 projects in `~/femkit-projects`
  name                     studies                 demo
  demos/laplace_square     potential_distribution  current
  demos/layered_capacitor  potential_distribution  current
  layers                   potential_distribution
  square                   potential_distribution
```

## Names

A project's name is its folder's name: lower-case letters, digits and `_`,
starting with a letter. A name with `/` puts the project inside folders of
your own, to keep related projects together:

```console
$ femkit project new gaps/narrow --from laplace_square --yes
[project new] plan: 1 step
  1. copy 10 files of laplace_square to ~/femkit-projects/gaps/narrow
[project new] 1 step; logs in `~/.local/share/femkit/state/operations/project-gaps.narrow/20261130T220150.026613Z`
[1/1] copy 10 files of laplace_square to ~/femkit-projects/gaps/narrow
[project new] made `~/femkit-projects/gaps/narrow` from `laplace_square`: 10 files
  copied
  components/square/component.toml
  components/square/geometry.py
  definitions.py
  materials/vacuum/material.toml
  mesh/uniform.toml
  observables/midpoint_potential/observables.toml
  observables/midpoint_potential/observe.py
  physics/electrostatics.toml
  project.toml
  studies/potential_distribution.toml
next -- check the new project:
    femkit project check --project gaps/narrow   # check it
$ femkit project list
[project list] 5 projects in `~/femkit-projects`
  name                     studies                 demo
  demos/laplace_square     potential_distribution  current
  demos/layered_capacitor  potential_distribution  current
  gaps/narrow              potential_distribution
  layers                   potential_distribution
  square                   potential_distribution
```

A name that breaks the rule is refused, and so is a name already taken —
femkit never makes a project over anything that is there — and one in
`demos/`, femkit's.

```console
$ femkit project new Square_2 --from laplace_square --yes
[project new] refused: `Square_2` is not a project's name: steps of lowercase letters, digits and `_`, each starting with a letter, joined by `/`
$ femkit project new square --from laplace_square --yes
[project new] refused: `~/femkit-projects/square` already exists; choose another name
$ femkit project new demos/square --from laplace_square --yes
[project new] refused: `demos/square` would lie in `demos/`, which holds the demos: only `project demos` places projects there
```

## From one of your own projects

`--from` also takes one of your projects, by its name. It copies every file
you wrote, and the folder `custom/`, where your own files go — scripts,
notes, plots — and nothing else. Say you keep notes in the project folder
itself and a plotting script in `custom/`:

<!-- write ~/femkit-projects/layers/notes.txt -->
```text
try a thinner first layer next
```

<!-- write ~/femkit-projects/layers/custom/plot.py -->
```python
print("my own plotting script")
```

```console
$ femkit project new layers_thin --from layers --yes
[project new] plan: 1 step
  1. copy 14 files of layers to ~/femkit-projects/layers_thin, leaving out what the notes below name
[project new] 1 step; logs in `~/.local/share/femkit/state/operations/project-layers_thin/20261130T220155.716594Z`
[1/1] copy 14 files of layers to ~/femkit-projects/layers_thin, leaving out what the notes below name
[project new] made `~/femkit-projects/layers_thin` from `layers`: 14 files
  copied
  components/slab/component.toml
  components/slab/geometry.py
  custom/plot.py
  definitions.py
  materials/dielectric_1/material.toml
  materials/dielectric_2/material.toml
  mesh/uniform.toml
  observables/layer_energies/observables.toml
  observables/layer_energies/observe.py
  observables/layer_potentials/observables.toml
  observables/layer_potentials/observe.py
  physics/electrostatics.toml
  project.toml
  studies/potential_distribution.toml
  - not copied: femkit ignores this file: it is no part of the project
      notes.txt
next -- check the new project:
    femkit project check --project layers_thin   # check it
```

The copy keeps `custom/plot.py`, and leaves out `notes.txt`, saying so in a
**note** — a line opening with `-`, the file it is about under it. Each file
a project is made of is one of its **parts** (chapter 3); femkit reads only
those, so a file that is none of them is not copied. Your notes belong in
`custom/`.
Whatever femkit itself writes into a project — its cases (chapter 5), its
stages and jobs under `runs/` (chapter 7), and later its results — is never
copied either, nor the backup files an
editor keeps beside the file you edit: a copy starts clean.

`--from demos/laplace_square` copies a demo in the same way: what you see
in it, made yours.

## When a demo changes

A demo you changed reads `changed`. Say you note something in one:

<!-- edit ~/femkit-projects/demos/laplace_square/mesh/uniform.toml -->
```diff
 # your note about it, shown on its card on the page
-# note = ""
+note = "try a finer size"
```

```console
$ femkit project list
[project list] 6 projects in `~/femkit-projects`
  name                     studies                 demo
  demos/laplace_square     potential_distribution  changed
  demos/layered_capacitor  potential_distribution  current
  gaps/narrow              potential_distribution
  layers                   potential_distribution
  layers_thin              potential_distribution
  square                   potential_distribution
next -- for the demos:
    femkit project demos laplace_square   # replace it with femkit's template
```

`project demos` alone leaves a demo you changed as it is; naming it puts
femkit's example back. On the page, a demo's card shows its state and
carries this same command as its action. Nothing is deleted: every file
that is not femkit's example as it placed it — your changed and added
files, and the demo's cases, runs and results — is moved, as it stood, into
the demo's folder `replaced/`, under the moment it was moved:

```console
$ femkit project demos laplace_square --yes
[project demos] plan: 1 step
  1. replace the demo laplace_square, moving 1 file aside into ~/femkit-projects/demos/laplace_square/replaced, listed below
[project demos] 1 step; logs in `~/.local/share/femkit/state/operations/project-demos.laplace_square/20261130T220158.051765Z`
[1/1] replace the demo laplace_square, moving 1 file aside into ~/femkit-projects/demos/laplace_square/replaced, listed below
[project demos] 0 demos placed and 1 replaced in `~/femkit-projects`
  name            state    does      aside
  laplace_square  changed  replaced  ~/femkit-projects/demos/laplace_square/replaced/20261130T220158.086500Z
  name            moved
  laplace_square  mesh/uniform.toml
next -- check each:
    femkit project check --project demos/laplace_square   # check it
```

femkit never deletes what is in `replaced/`: remove a moment you no longer
want yourself. When femkit's own template changes — a newer femkit — its
demo reads `out of date`, and `project demos` replaces it the same way; if
you changed it too, it reads `changed`, and only naming it does.

## Rename, remove, restore

`project rename` gives a project a new name, its folder moved whole and
nothing inside it changed — every path in a project is relative, so it
works under its new name as before, its jobs too:

```console
$ femkit project rename thin --project layers_thin --yes
[project rename] plan: 1 step
  1. move ~/femkit-projects/layers_thin to ~/femkit-projects/thin
[project rename] 1 step; logs in `~/.local/share/femkit/state/operations/project.rename/20261130T170701.536712Z`
[1/1] move ~/femkit-projects/layers_thin to ~/femkit-projects/thin
[project rename] `layers_thin` renamed: `~/femkit-projects/thin`
next -- then:
    femkit project check --project thin   # check it
```

`project remove` moves a project whole to the projects root's trash,
`.trash/`, under its name and the moment it was removed. femkit never
empties the trash:

```console
$ femkit project remove --project thin --yes
[project remove] plan: 1 step
  1. move thin (14 files) to the trash, ~/femkit-projects/.trash
[project remove] 1 step; logs in `~/.local/share/femkit/state/operations/project-thin/20261130T220200.336920Z`
[1/1] move thin (14 files) to the trash, ~/femkit-projects/.trash
[project remove] `thin` moved to the trash: `~/femkit-projects/.trash/thin-20261130T220200.353455Z`
next -- then:
    femkit project restore --trashed thin-20261130T220200.353455Z   # bring it back
    femkit project list --trash   # list the trash
$ femkit project list --trash
[project list] 1 entry in the trash of `~/femkit-projects`
  entry                         name  removed
  thin-20261130T220200.353455Z  thin  2026-11-30T22:02:00+00:00
next -- bring one back:
    femkit project restore --trashed thin-20261130T220200.353455Z   # bring it back
```

Each entry is named by the project's name and the moment it was removed, in
UTC, which `removed` shows to read. `project restore` brings an entry back,
under the name it was removed from, or another with `--as` — type the entry
`project list --trash` shows you:

```console
$ femkit project restore --trashed thin-20261130T220200.353455Z --as thin_again --yes
[project restore] plan: 1 step
  1. move ~/femkit-projects/.trash/thin-20261130T220200.353455Z back to ~/femkit-projects/thin_again
[project restore] 1 step; logs in `~/.local/share/femkit/state/operations/project-thin_again/20261201T220604.690970Z`
[1/1] move ~/femkit-projects/.trash/thin-20261130T220200.353455Z back to ~/femkit-projects/thin_again
[project restore] `thin-20261130T220200.353455Z` restored: `~/femkit-projects/thin_again`
next -- then:
    femkit project check --project thin_again   # check it
```

Neither moves a demo — `project demos` alone places and replaces one — nor a
project a job still runs in. The refusal names what
you can do instead — for a project a job runs in, its archive and the job's
`job cancel`, or, for a job started on another machine that shares this home
and not recorded as ended, where to ask:

```console
$ femkit project rename mine --project demos/layered_capacitor --yes
[project rename] refused: `demos/layered_capacitor` is a demo, never renamed or removed; only `project demos` places and replaces it
next -- instead:
    femkit project new NAME --from demos/layered_capacitor   # copy it to a new project
    femkit project archive --project demos/layered_capacitor   # write it as one zip
    femkit project upload --project demos/layered_capacitor --folder FOLDER --file FILE   # upload a file into it
    femkit project check --project demos/layered_capacitor   # check it
```

The last of these, `project upload`, is the page's alone: on the page, it
is the project card's upload (below); in your shell, you copy the file in
yourself.

A folder of yours where a demo goes is yours: rename it out of the way, or
move it to the trash as any project. To bring it back from the trash, give
it a name of yours with `--as`, since `demos/` is femkit's.

On the page, a project's card on the projects list carries its rename and
its move to the trash, each showing its plan first.

## A project as one zip

`project archive` writes a project as one zip to take elsewhere, into the
file `--to` names as it reads the files, never over a file there: every
file you put in the project — but not what femkit and the runs wrote, its
cases, runs and results, unless you add `--with-runs`. The zip is
**stored**, not compressed — a calculation's files barely compress — so its
exact size is known before it is written. Its plan says how large the zip
will be, what it leaves out, and each link in the project that points
outside it, which cannot travel; it ends with the `rsync` line that copies
the same folder without a zip, typed on the computer it goes to — for a
large project, the better tool — your user name and machine in it:

```bash
femkit project archive --project square --to ~/square.zip --yes
```

```text
[project archive] plan: 1 step
  1. write square.zip: 10 files, 21999 bytes, uncompressed
[project archive] 1 step; logs in ~/.local/share/femkit/state/operations/project.archive/20261130T220205.517032Z
[1/1] write square.zip: 10 files, 21999 bytes, uncompressed
[project archive] wrote square.zip to ~/square.zip
[project archive] square.zip: 10 files, 21999 bytes, stored
next -- or copy the same files without a zip, on the machine they go to:
    rsync -a --exclude=/.femkit/ --exclude=/cases/ --exclude=/computed/ --exclude=/replaced/ --exclude=/results/ --exclude=/runs/ you@yourmachine:/home/you/femkit-projects/square/ square/
```

`--to` names a file outside the project: a zip inside the project it holds
is refused. A file that grows while the zip is made goes in as it was when
the plan measured it, and the operation's log names it.

On the web page, the same archive comes from the project's card, as your
browser's download. Unzipped under another computer's projects root, the
project works there as here.

## A file from the web page

On the web page you can also send a file of yours into a project — when the
project lies on a machine your own tools do not reach. You pick the folder
it goes into — the project's own; a kind of part's, such as `materials/`, so
the project can gain a new part; a part's; `custom/`; or a folder inside one
of them, never one femkit writes — and see first what it writes, its size and
whether it replaces a file there, which it does only on your yes. A file
that would replace one of your parts' own files goes
through the page's text editor instead, which shows first what the change
does (chapter 4). A file's name is letters, digits, `.`, `_` and `-`, not
starting with `.` or `-`. The largest file an upload takes is your setting
`web.upload_max_mb` (chapter 1); while it is unset, no upload is taken.
The upload is the page's alone: in your shell, you copy the file into the
project yourself.

## Your files are yours

femkit never changes a file you wrote. You change your files in your own
editor; femkit reads them, checks them (chapter 4), and says what is wrong
and what would be right. What it writes is its own — cases, runs and
results — and what you ask for: a copy, a demo, a file you send from the
page. It moves a project whole only when you ask, `project rename` or
`project remove`, and deletes none: the trash and a demo's `replaced/` keep
what they hold until you remove it yourself.
