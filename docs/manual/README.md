# The femkit manual

**Role:** manual
**Status:** current; what is not built yet is marked so
**Authority:** none of its own: it shows what femkit does, and the basic
tests run each example and hold it to what femkit prints

This manual is for you, as you use femkit: what to type, what to write,
and what femkit says back, step by step. Every example in it is real: the
tests run each one, in order, on a fresh machine of their own, and check
that femkit prints exactly what the manual shows.

## The way from an idea to a result

You describe a calculation once, in a project of small files you write in
your own editor; femkit checks them, says what is wrong and what would be
right, turns each study into calculations, and makes and solves each
calculation in the engine you choose, then computes your observables from
it. No file names a solver: you choose the one that solves a study when you
prep it, and may choose another later. Elmer solves today; NGSolve, and
comparing the two, are not built yet ([plan](../plans/plan.md) § 4, T).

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
    O -.-> R["Elmer's and NGSolve's<br/>solves compared"]:::later
    classDef later stroke-dasharray: 5 5
```

The dashed steps are not built yet.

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

2. **Check the machine** — [chapter 1](1-install.md).

   ```bash
   femkit doctor
   ```

   From now on, type `femkit …` in any folder, with nothing activated. If
   bootstrap said `~/.local/bin` is not on your shell's path, type the line
   it printed, and add it to your `~/.bashrc`.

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
   three jobs that mesh, solve and observe them.

5. **Run the three jobs** — [chapter 7](7-run-a-study.md).

   ```bash
   femkit job launch ~/femkit-projects/demos/laplace_square/runs/potential_distribution/launch/mesh-elmer-potential_distribution-001
   femkit job launch ~/femkit-projects/demos/laplace_square/runs/potential_distribution/launch/solves-elmer-potential_distribution-001
   femkit job launch ~/femkit-projects/demos/laplace_square/runs/potential_distribution/launch/observe-elmer-potential_distribution-001
   ```

   `~/femkit-projects` stands for your projects root. Launch each job once
   the one before it has ended: `femkit job status` on its folder says so.

6. **See the results** — [chapter 7](7-run-a-study.md).

   ```bash
   femkit result show --project demos/laplace_square --study potential_distribution --engine elmer
   ```

   The potential at the square's centre is 0.5 V on every mesh: the exact
   answer.

7. **Open the page** — [chapter 1](1-install.md).

   ```bash
   femkit env install web   # once: the environment the page's server runs in
   femkit serve start       # prints the address to open, with its token
   femkit serve stop
   ```

   The page shows each project as a flowchart and runs femkit's commands.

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
   a component, the physics, a mesh recipe, a study, and observables, each
   with a whole example and a mistake.
4. [Check it](4-check-it.md) — reading `project check`: errors, warnings
   and notes, the file and key of each, what would be right; the project as
   a graph; editing a file on the page.
5. [Studies and cases](5-studies-and-cases.md) — what a case is, how `study
   prep` writes a study's cases, why a changed file makes new ones, and the
   engine you choose to solve them, `--engine`.
6. [Materials](6-materials.md) — a material's datasets — a value, a table, a
   formula — refractive index or permittivity, your library, and importing
   from refractiveindex.info.
7. [Run a study](7-run-a-study.md) — the stages each case needs
   in the engine you choose — its geometry, mesh, solve and observables —
   `study prep` and `study flow`, each solve's input and where its values
   come from, the three jobs that run them, a solve that failed or did not
   converge, `result show` and `case show`.

## How to read the examples

- In a `console` block, a line opening with `$ ` is what you type, and the
  lines under it are what femkit prints back. The tests run every such
  block, so it shows what femkit prints today; each chapter's blocks run in
  order, as one session, starting in your home folder on a machine where
  femkit is installed and nothing else is set.
- `femkit` is the command the install writes; it works in any folder of any
  shell that has `~/.local/bin` on its path, with nothing activated first
  (chapter 1). Inside a project's folder, a command works on that project;
  elsewhere, `--project PROJECT` names it. `material import` is the one
  exception: it never takes the folder you are in, and you always say where
  the new material goes (chapter 6).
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
  probing it, making and launching its stages (chapter 7); the text says what
  each prints. Every block of Get started is one of these; its chapters show
  what each command prints.

## Words femkit uses

Every text femkit shows — on the command line, on the page, in the comments
of the files it gives you — uses these words, each for one thing alone.

**Things**

| word | means | chapter |
|---|---|---|
| femkit's home | the folder femkit keeps your settings, machine records and logs in: `~/.local/share/femkit`, or the folder `FEMKIT_HOME` names | 1 |
| settings | your choices for this machine, in femkit's `config.toml`; `config show` prints them | 1 |
| environment | the installed programs one step runs in — `gmsh`, `elmer`, `postprocess` — which conda lists as `femkit-<name>` | 1 |
| control environment | `femkit`, the environment femkit itself runs in | 1 |
| saved package list | the exact packages an environment was built from, kept so `env install` builds it again the same; `--clean` discards it | 1 |
| developer tools | the test tools an environment takes only on request, `--with-dev-tools` | 1 |
| engine | a solver, Elmer or NGSolve, chosen when you prep a study — `--engine elmer` — and never written in a file | 1, 5 |
| machine record | what `job probe` measured about a machine: its scheduler, queues and GPUs; `--target` names one | 1, 7 |
| plan | the numbered steps a command will take, shown before it changes anything; `--dry-run` shows the plan alone | 1 |
| next step | a command femkit prints under `next --`, ready to paste | 1 |
| the page | femkit's web page, served by `serve start` | 1 |
| projects root | the folder that holds all your projects and your global library | 1, 2 |
| global library | your materials, shared by every project, in the projects root's `materials/`; a name starting `GLOBAL/` is one of them | 2, 6 |
| template | a whole, working project femkit ships, which you copy to start | 2 |
| demo | a template placed in your projects root, under `demos/`, to open, check and run | 2 |
| trash | the projects root's `.trash/`, where `project remove` moves a project | 2 |
| project | a folder of small files that describe your calculations; its project file is `project.toml` | 2, 3 |
| part | one file of a project, or one folder of files: the project file, a material, a component, a physics, a mesh recipe, a study, an observables part | 3 |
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
| case | one calculation: your study's settings at one point of its sweep | 5 |
| observables part | your `observe.py`, and the file naming what it computes from each solved case | 3 |
| observable | a number or an array your function computes from each solved case | 3, 7 |
| result | a case's observables, as `result show` shows them | 7 |
| finding | something `project check` says about your files: an error (`x`), a warning (`!`) or a note (`-`) | 4 |
| stage | one step of one case — its geometry, mesh, solve, the engine's read of it, or your observables — with a folder of its own | 7 |
| an engine's stages | how an engine makes and solves a case: Elmer meshes with Gmsh, converts the mesh with ElmerGrid, solves, then reads its solution | 3, 7 |
| job | what runs a study's stages: its meshing, its solves, its observables — three jobs, each started with `job launch` | 7 |
| batch | the stages of one kind that a job runs one after another, each batch a folder under the study's `runs/<study>/launch/` | 7 |
| run | one go of a stage or a job, kept in a folder of its own with its logs | 7 |
| run script | `run.sh`, which `job prepare` writes in a folder for its machine, and a run executes | 7 |
| SHA-256 | a 64-character fingerprint of a file's bytes; it changes when any byte does | 3, 6 |
| serial | the number of one file of femkit's code, raised whenever the file changes; a stage's folder and each of its runs record the serial of each copy they hold | 7 |
| line | a case's stages in order, each with the serial of each of femkit's programs in it — what a finished stage ran, or what any other stage's folder holds now; `case show` prints it | 7 |

**What the commands do**

| word | means | chapter |
|---|---|---|
| check | read every file of a project and say what is wrong; changes nothing — `project check` | 4 |
| prep | turn a study into its cases, its stages' folders and its three jobs, for one engine — `study prep` | 5, 7 |
| prepare | write a folder's run script for its machine, and copy femkit's programs into it — `job prepare` | 7 |
| launch | start a job, or one stage, from its folder — `job launch` | 7 |
| probe | measure a machine and write its record — `job probe` | 1 |
| install, validate, clean | build an environment, prove it with its checks, remove it — `env install`, `env validate`, `env clean` | 1 |
| place | put femkit's demos in your projects root — `project demos` | 2 |
| remove, restore | move a project to the trash, and bring it back — `project remove`, `project restore` | 2 |
| archive | write a project as one zip — `project archive` | 2 |
| upload | send one file from the page into a project's folder | 2 |
| import | make a material from another source's file — `material import` | 6 |

## Where else to look

- Every key of every file, with its type and default:
  [parts](../reference/parts.md), [cases](../reference/cases.md),
  [settings](../reference/config.md).
- The science behind each physics and material:
  [electrostatics](../science/electrostatics.md),
  [material data](../science/material-data.md).
