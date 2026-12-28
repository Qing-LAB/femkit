# The femkit manual

**Role:** manual
**Status:** current; what is not built yet is marked so
**Authority:** none of its own: it shows what femkit does, and the basic
tests run each example and hold it to what femkit prints

This manual is for you, as you use femkit: what to type, what to write,
and what femkit says back, step by step. Every example you see run is real:
the tests run it and hold femkit to what it shows; what prints differently
on every machine is shown, not run (How to read the examples, below).

## The way from an idea to a result

You describe a calculation once, in a project of small files you write in
your own editor; your settings for this machine say how femkit runs things
here (chapter 1). femkit checks your files, says what is wrong and what
would be right, turns each study into calculations, and makes and solves
each calculation in the engine you choose, then computes your observables
from it. No file names a solver: you choose the one that solves a study
when you prep it, and may choose another later. Elmer and NGSolve solve
today, and `result compare` sets their answers side by side.

```mermaid
flowchart LR
    I["1 · install femkit<br/>and its solvers"] --> N["2 · start a project<br/>from a template"]
    N --> W["3 · write each part:<br/>geometry, materials, physics,<br/>mesh, observables, study"]
    M["6 · materials:<br/>values, tables, formulas,<br/>your library, imports"] --> W
    W --> C["4 · check it"]
    C -->|"findings"| W
    C --> X["5 · prep the study:<br/>its cases"]
    X --> G["7 · geometry, mesh and solve,<br/>in the engine you choose"]
    G --> O["your observables,<br/>from each case"]
    O --> R["Elmer's and NGSolve's<br/>solves compared"]
```

## Get started

These eight steps take you from a fresh machine to a solved demo and the
page. Each names the chapter that explains it in full.

1. **Install** — [chapter 1](1-install.md), which says first what you need.

   ```bash
   git clone https://github.com/Qing-LAB/femkit.git ~/femkit
   cd ~/femkit
   bash scripts/install-env.sh bootstrap
   ```

   It asks a few questions, shows its plan, then builds and proves femkit's
   environments and the `femkit` command.

2. **Check the machine** — [chapter 1](1-install.md). If bootstrap said
   `~/.local/bin` is not on your shell's path, first type the line it
   printed, and add it to your `~/.bashrc`. From then on, type `femkit …` in
   any folder, with nothing activated:

   ```bash
   femkit doctor
   ```

3. **Place the demos** — [chapter 2](2-start-a-project.md).

   ```bash
   femkit project demos
   femkit project check --project demos/laplace_square
   ```

   Two small electrostatics problems with exact answers, under `demos/` in
   your projects root; `project check` says what is wrong in one, if anything.

4. **Prep its study** — [chapters 5](5-studies-and-cases.md) and
   [7](7-run-a-study.md).

   ```bash
   femkit study prep --project demos/laplace_square potential_distribution --engine elmer
   ```

   The study becomes three cases, the same square on three mesh sizes, and
   four jobs: the geometry job, and one for each case that meshes, solves
   and observes it.

5. **Run the jobs** — [chapter 7](7-run-a-study.md).

   ```bash
   femkit job launch ~/femkit-projects/demos/laplace_square/runs/potential_distribution/local/jobs/geometry
   femkit job launch ~/femkit-projects/demos/laplace_square/runs/potential_distribution/local/jobs/size-0.1m-elmer
   femkit job launch ~/femkit-projects/demos/laplace_square/runs/potential_distribution/local/jobs/size-0.05m-elmer
   femkit job launch ~/femkit-projects/demos/laplace_square/runs/potential_distribution/local/jobs/size-0.025m-elmer
   ```

   `~/femkit-projects` stands for your projects root. Prep's last lines
   name the geometry job's launch; once it has ended, its last lines, and
   `femkit job status` on its folder, name each case's job. `bash job.sh`,
   typed in a job's folder, runs it too.

6. **See the results** — [chapter 7](7-run-a-study.md).

   ```bash
   femkit result show --project demos/laplace_square potential_distribution --engine elmer
   ```

   The potential at the square's centre is 0.5 V on every mesh: the exact
   answer. To solve the same study in NGSolve, take steps 4 to 6 again with
   `--engine ngsolve`: the geometry is made already, so prep's next step is
   each case's job, `size-0.1m-ngsolve` and the others.

7. **Open the page** — [chapter 1](1-install.md).

   ```bash
   femkit env install web   # once: the environment the page's server runs in
   femkit serve start       # builds the page where needed, then prints the address to open, with its token
   femkit serve stop
   ```

   The page shows each project as a flowchart and runs femkit's commands,
   each the same command as typed here (Each action, both ways, below).

8. **Start your own project** — [chapters 2](2-start-a-project.md) to
   [4](4-check-it.md).

   ```bash
   femkit project new mine --from laplace_square
   femkit project check --project mine
   ```

   Change its files in your own editor, or the page's, then check, prep and
   run it as above.

## Chapters

1. [Install and set up](1-install.md) — the install, the commands you type
   every day, your settings, and where femkit keeps its files.
2. [Start a project](2-start-a-project.md) — your projects root, femkit's
   demos, the templates, a copy of one of your own projects; renaming a
   project, the trash, a project as one zip, and a file sent from the page.
3. [Write each part](3-write-each-part.md) — the project file, a material,
   a component, the physics, a mesh recipe, a study, the translators your
   project brings, and observables, each with a whole example and a
   mistake.
4. [Check it](4-check-it.md) — reading `project check`: errors, warnings
   and notes, the file and key of each, what would be right; the project as
   a graph; editing a file on the page.
5. [Studies and cases](5-studies-and-cases.md) — what a case is and its
   loop, how `study prep` writes a study's cases, why a changed file makes
   new ones, and the engine you choose to solve them, `--engine`.
6. [Materials](6-materials.md) — a material's datasets — a value, a table, a
   formula — refractive index or permittivity, your library, and importing
   from refractiveindex.info.
7. [Run a study](7-run-a-study.md) — what a case is, kept apart from how
   it runs; the stages each case needs in the engine you choose — its
   geometry, mesh, solve and observables — `study prep` and `study flow`,
   each solve's input and where its values come from, the geometry job and
   each case's job, by `job launch` or `bash job.sh`, a second machine, a
   solve that failed or did not converge, where a solve is while it runs,
   `result show`, `result compare` and `case show`.

## How to read the examples

- In a `console` block, a line opening with `$ ` is what you type, and the
  lines under it are what femkit prints back. The tests run every such
  block, so it shows what femkit prints today; each chapter's blocks run in
  order, as one session, starting in your home folder on a machine where
  femkit is installed and nothing else is set.
- `femkit` is the command the install writes; it works in any folder of any
  shell that has `~/.local/bin` on its path, with nothing activated first
  (chapter 1). Inside a project's folder, a command works on that project;
  elsewhere, `--project PROJECT` names it (chapter 1).
- Every `--help` ends by naming the chapter here that explains it,
  `(manual: 4 · Check it)`, and every file femkit starts you with names its
  chapter once, in its first comment.
- The examples answer `--yes`, so a command that changes something runs
  without asking; typed without it, femkit shows its plan and asks whether
  to proceed first.
- Where femkit prints your home folder in full, the manual shows
  `/home/you`. The date and time in a log folder's name, such as
  `20261125T164608.901212Z`, is when the command ran.
- A change to a file is shown as a `diff`: remove the lines marked `-`, and
  write the lines marked `+` in their place.
- A block of `bash` lines is shown but not run by the tests: installing,
  `doctor`, the web page, and what prints differently on every machine —
  probing it, making and launching its stages (chapter 7); the text, or a
  `text` block under it, says what each prints, as it printed once on a
  machine of ours. Every block of Get started is one of these; its chapters
  show what each command prints.

## Each action, both ways

Every command you type is also an action on the page, and the two are one:
the same command, with the same plan shown first, the same findings and the
same next steps. The Project workspace's flowchart is `project graph`, and
its Findings tab `project check`. Runs is `study flow`, and its Prepare is
`study prep`. A project's card on the projects list carries
`project new --from` as its copy, `project rename`, `project archive` as
its download, `project upload` and `project remove`. Every other command is
a form under Operations. Where the page has a place of its own for an
action, the chapter that shows the command says where it is, and where a
chapter shows an action of the page, the command it is.

A few actions go one way only, each for a reason:

- The page alone saves a file you typed in its text editor (chapter 4), and
  sends a file of yours into a project (chapter 2): what they take is what
  you typed or sent there. In your shell, you edit or copy the file
  yourself.
- The command line alone starts, stops and restarts the page's own server
  (chapter 1): run from the page, it would stop the server that very page
  runs on. Where the page names one of these, it shows the command as a
  line to copy.
- The command line alone runs the commands that read your shell —
  `env bootstrap`, `env install`, `env validate`, `config init` and
  `job probe`: the page's server starts clean, and sees nothing of your
  shell, its modules, its path or your package manager. Where the page
  names one of these, it shows the command as a line to copy.

## Words femkit uses

Every text femkit shows — on the command line, on the page, in the comments
of the files it gives you — uses these words, each for one thing alone.

**Things**

| word | means | chapter |
|---|---|---|
| femkit's home | the folder femkit keeps your settings, machine records and logs in: `~/.local/share/femkit`, or the folder `FEMKIT_HOME` names | 1 |
| settings | your choices for this machine, in femkit's `config.toml`; `config show` prints them | 1 |
| environment | the installed programs a stage runs in — `gmsh`, `elmer`, `toolbox` — which conda lists as `femkit-<name>` | 1 |
| GPU environment | an engine environment's CUDA build, `elmer-cuda` or `ngsolve-cuda`, installed only when you ask for it; a study that asks for GPUs runs its engine's own stages there | 1, 3 |
| control environment | `femkit`, the environment femkit itself runs in | 1 |
| saved package list | the exact packages an environment was built from, kept so `env install` builds it again the same; `--clean` discards it | 1 |
| developer tools | the test tools an environment takes only on request, `--with-dev-tools` | 1 |
| engine | a solver, Elmer or NGSolve, chosen when you prep a study — `--engine elmer` — and never written in a file | 1, 5 |
| machine | where a study's stages run, known by its record: what `job probe` measured of it — its scheduler, queues and GPUs; `--machine` names one. Once a study is prepared for a machine, that never changes: a second machine is a second run folder, `runs/<study>/<machine>/`, with the same stages (chapter 7) | 1, 7 |
| plan | the numbered steps a command will take, shown before it changes anything; `--dry-run` shows the plan alone | 1 |
| next step | a command femkit prints under `next --`, ready to paste | 1 |
| the page | femkit's web page, served by `serve start` | 1 |
| format page | a page of `docs/formats/` listing every key of one kind of file — a part, `case.json`, your settings — with its type, default and help; femkit writes it from its own source | 1, 3 |
| projects root | the folder that holds all your projects and your global library | 1, 2 |
| global library | your materials, shared by every project, in the projects root's `materials/`; a name starting `GLOBAL/` is one of them | 2, 6 |
| template | a whole, working project femkit ships, which you copy to start | 2 |
| demo | a template placed in your projects root, under `demos/`, to open, check and run | 2 |
| trash | the projects root's `.trash/`, where `project remove` moves a project | 2 |
| project | a folder of small files that describe your calculations; its project file is `project.toml` | 2, 3 |
| part | one file of a project, or one folder of files: the project file, a material, a component, a physics, a mesh recipe, a study, a translator, an observables part | 3 |
| key | one setting in a file, `name = value`; `assign.high.material` is `material` under `[assign.high]` | 3 |
| definition | a named number with its unit, in the project file: written as a value, or computed by a function in `definitions.py` | 3 |
| component | one geometry: its script, `geometry.py`, and `component.toml`, which says what the script reads and the groups it promises | 3 |
| group | a named piece of a geometry — a body, a face, an edge or a point — that its script promises | 3 |
| material | a substance's properties, each given by one or more datasets | 3, 6 |
| dataset | one source's values for a property of a material: a value, a table or a formula | 6 |
| physics | the equations solved on a component, and their conditions on its groups | 3 |
| mesh recipe | the mesh a study wants — its element size, its order — naming no mesher | 3 |
| study | what to solve, on which component, with which mesh, and what varies; any engine solves it | 3, 5 |
| axis | one thing a study varies, with its values | 5 |
| case | one calculation on its own geometry and mesh: your study's settings at one point of the axes your geometry script or mesh recipe is handed, with its loop | 5 |
| loop | a case's axes that only its solve is handed — a voltage, a material's dataset: each set of their values is solved in turn, inside the case's one solve, on its one mesh | 5, 7 |
| set | one combination of the loop's values, named by them, `bias-2V`; your observables are kept over the loop | 5, 7 |
| translator | your `translate.py`, and the file naming the standard forms it takes and the one it gives, `translator.toml`: it turns one standard form into another your observables read, such as the potential along a line; femkit ships none yet | 3 |
| observables part | your `observe.py`, and the file naming what it computes from each solved case | 3 |
| observable | a number or an array your function computes from each solved case | 3, 7 |
| result | a case's observables, as `result show` shows them | 7 |
| finding | something `project check` says about your files: an error (`x`), a warning (`!`) or a note (`-`) | 4 |
| port | a connector on a card on the page, a dot a wire plugs into: a key of your file that names another part or a group, named by its group, or by its key; a stage's card has one dot each side, where every file it takes or gives meets | 1 |
| stage | one piece of a case's sequence — its geometry, mesh, solve, the engine's read of it, a translator of yours, or your observables — that runs one tool in a folder of its own, its stage folder | 7 |
| route | an engine's stages, from the geometry to the solve: Elmer meshes with Gmsh, converts the mesh with ElmerGrid, then solves; NGSolve meshes with Netgen, then solves | 3, 7 |
| job | what one script runs, from the job's own folder: the geometry job, or one case's stages after its geometry, in order — its mesh, its solve running its loop, its observables — named by the case's values and the engine, `size-0.05m-elmer` | 7 |
| geometry job | the job that makes a study's geometries, shared by every case and engine: `runs/<study>/<machine>/jobs/geometry/`, launched first | 7 |
| `job.sh` | a job's script, which `study prep` writes in the job's folder: `bash job.sh` there runs the job, with or without femkit installed, as `job launch` does | 7 |
| run | one go of a stage or a job, kept in a folder of its own with its logs | 7 |
| solver phase | a piece of a solve's work as its engine reports it — Elmer's assembly and solve of each solver, a piece femkit's main loop names — which `job status` and `case show` count while a solve runs | 7 |
| run script | `run.sh`, one stage's script, which `study prep` writes in the stage folder and each run of the stage executes; a job's script is `job.sh` | 7 |
| standard form | a solve's results in one file, the same whatever engine solved it, known by its type, `form/` and its name: `form/nodes`, the solution at the mesh's nodes, which every engine's read gives, or one a translator of yours gives; your `observe.py` reads each by its type | 3, 7 |
| tables | `tables.toml`, your case as femkit writes it for an engine that solves by femkit's own program, today NGSolve: each value under the section that says how it applies, with where it comes from above it | 7 |
| main loop | `main.py`, femkit's own program that solves a case from its tables, the same for every case and for every engine that solves by it, today NGSolve | 7 |
| solve entry | `solve.py`, the program such an engine's solve runs: it starts the main loop with the engine's own library and its module for each physics | 7 |
| map | an engine's table: for each key of your files, the line of the engine's input it becomes | 7 |
| outcome | what becomes of one value of your case in an engine's map: written, or `unsupported`, with the map's reason; said beside each solve by `case show` and `study flow`, and on the stage's card | 7 |
| held back | a solve prep writes no folder for, since a line of its case is one its engine cannot take; every other stage is written, those that take from it read `blocked`, *needs attention*, and prep offers the study in each other engine that takes every line. A mistake in your own files is never held back: prep refuses until you fix it | 7 |
| SHA-256 | a 64-character fingerprint of a file's bytes; it changes when any byte does | 3, 6 |

**What the commands do**

| word | means | chapter |
|---|---|---|
| check | read every file of a project and say what is wrong; changes nothing — `project check` | 4 |
| prep | turn a study into its cases, its stage folders and its jobs — the geometry job and one for each case — for one engine on one machine, and prepare each to run: its scripts written, femkit's programs copied in — `study prep`, the page's Prepare | 5, 7 |
| launch | start a job from its folder — `job launch`; `bash job.sh` in it does the same without femkit | 7 |
| probe | measure a machine and write its record — `job probe` | 1 |
| install, validate, clean | build an environment, prove it with its checks, remove it — `env install`, `env validate`, `env clean` | 1 |
| place | put femkit's demos in your projects root — `project demos` | 2 |
| remove, restore | move a project to the trash, and bring it back — `project remove`, `project restore` | 2 |
| archive | write a project as one zip — `project archive` | 2 |
| upload | send one file from the page into a project's folder | 2 |
| import | make a material from another source's file — `material import` | 6 |

## Where else to look

- Every key of every file, with its type and default, on the format
  pages: [parts](../formats/parts.md), [cases](../formats/cases.md),
  [settings](../formats/config.md). femkit writes them into the checkout's
  `docs/formats/` from its own source. `bootstrap` writes them at the
  install. After an update, `serve start` and `serve restart` write them
  again, and `femkit schema docs` does whenever you want. `femkit doctor`
  says while any differs from the femkit you run. A fresh clone, before
  its install, has none.
- The science behind each physics and material:
  [electrostatics](../science/electrostatics.md),
  [material data](../science/material-data.md).
