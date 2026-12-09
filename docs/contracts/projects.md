# Projects contract — the projects root, a project's tree, and the one door

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** where projects live, and the tree of a project: every folder
and file, what it holds, who writes it, which door reads it, and whether it
moves with the project. This contract also decides the part kinds and what
each may cite, the addresses, the one door that every read and write of a
project passes through, and what femkit writes into a project. What
each part holds inside is decided by the contract that owns it:
[`models.md`](models.md) for physics, studies, observables parts and
analyses; [`geometry.md`](geometry.md) for the geometry script, its contract
and mesh recipes; [`materials.md`](materials.md) for materials and their
assignment. The reasons are in
[ADR 0011](../decisions/0011-project-structure.md).

## The short version

| rule | § |
|---|---|
| One **projects root**, set once in `config.toml`, holds the person's global material library, femkit's demos and the person's projects | 1 |
| Each of femkit's project templates is placed in the root as a **demo**, `demos/<template>`. A demo is an ordinary project, which the person opens, checks and runs, and it is listed as a demo. When femkit changes a demo's template, the demo is replaced only through `project demos`' plan. The plan shows what replacing removes, and waits for the person's yes | 1, 7 |
| A command names **a project as a whole**: by its path from the root, or by the folder it runs in | 1 |
| A **project** is parts in a fixed tree: the project file, components, physics, mesh recipes, studies, observables parts, analyses and materials. The tree also holds what runs write | 2 |
| A **component** is one geometry: its script and the contract that wraps it. Physics and mesh recipes name the groups a contract promises, and a study pairs them. An observables part reads studies | 3 |
| Parts refer to each other **by name**. A name is a path, and a folder only groups | 3 |
| The **layout is data**. It declares each part kind's folder, files, schema and writer, whether it moves with the project, and whether the root holds a library of it | 4 |
| One **address** grammar names every part and every value in it | 5 |
| **One door**: only `femkit/projects/` forms a path in a project, or reads or writes its files | 6 |
| Each part **loads on its own**. A broken file is a finding on that part, never a refusal of the project | 6 |
| femkit **changes no file the person wrote**, except through the page's plain text editor, exactly as they typed it. The person writes every part as text. femkit copies a template they ask for, each key with its help above it, and it writes its own outputs | 7 |

```mermaid
flowchart LR
    P["project.toml<br/>shared definitions"] --> C["components/&lt;c&gt;<br/>script + contract ·<br/>material assignment"]
    M["materials/<br/>the project's, then GLOBAL"] --> C
    C --> S["studies/&lt;s&gt;<br/>pairs a component with these;<br/>any engine solves it"]
    PH["physics/&lt;p&gt;"] --> S
    MR["mesh/&lt;m&gt;"] --> S
    S --> OB["observables/&lt;o&gt;/<br/>reads studies' solutions"]
    S --> A["analyses/&lt;a&gt;<br/>compare studies' observables"]
    OB --> A
    S -.->|"runs write"| G["runs · cases · results"]
```

## 1. The projects root

`paths.projects` in `config.toml` ([`config.md`](config.md) § 3) names the
projects root. It holds:

- `materials/`: the person's global material library. Its materials are
  named with the `GLOBAL/` prefix ([`materials.md`](materials.md) § 4). It
  is the folder of the one part kind that the layout declares with a library
  (§ 4), and it holds no project.
- `demos/`: femkit's demos. Each of femkit's project templates is placed
  there as an ordinary project, `demos/<template>`: `demos/laplace_square`,
  `demos/layered_capacitor`, and, with T, `demos/charged_square`.
  - The person opens, checks, preps and runs a demo as any project of
    theirs. `project list` and the page say that it is a demo (§ 7).
  - The demos are also the formulations' benchmark projects. With T,
    `formulation verify` preps a benchmark's study in its template's demo
    ([`models.md`](models.md) § 6.3).
  - The folder is femkit's. `project new` makes no project of the person's
    in it. Neither `project demos` nor `formulation verify` places or
    replaces a project of the person's.
- `.trash/`: the projects removed. `project remove` moves each one whole to
  `.trash/<name>-<moment>/`, where `<moment>` is when it was moved. femkit
  never deletes it, and `project restore` brings it back. It is never a
  project, and `project list` lists it only with `--trash` (§§ 4, 7).
- One folder for each project, perhaps inside the person's grouping folders.
  These are the person's alone: no folder of femkit's holds a benchmark's
  project, apart from the demos (above).

More rules:

- **The first project, or the demos, make the root.** `paths.projects` may
  name a folder that does not exist yet. `config init` asks for it
  ([`config.md`](config.md) § 3.2). `project new` and `project demos` each
  make the root, as a step of their plan. Every other command refuses a root
  that is no folder, and names both commands. `project list`'s refusal
  offers `project demos` first. `project new` and `project demos` each also
  make the root's library when it lacks one, and seed it with femkit's
  shipped materials ([`materials.md`](materials.md) § 4).
- **A command names a project as a whole**, never a loose file or folder
  inside it. It names the project by its path from the projects root
  (`--project bowtie`). With none named, the project is the folder the
  command runs in, when that folder is the project or lies inside it.
  `material import` alone never takes the folder it runs in: it is told
  `--library` or `--project` ([`materials.md`](materials.md) § 7). The
  page lists the projects under the root and creates new ones there.
- **A project is one folder.** Every path inside it is relative. So a
  project can be zipped, unpacked under another projects root, and still
  work. How its `GLOBAL/` materials are found there is
  [`materials.md`](materials.md) § 4. A run carries the data it needs
  ([`models.md`](models.md) § 5.3), so a run needs no library at all.

## 2. A project's tree

```text
<project>/
├── project.toml                    the project file
├── definitions.py                  the functions that compute definitions
├── materials/<material>/           the project's own materials
│   ├── material.toml               the material
│   └── <table>                     its tables, as material.toml declares them
├── components/<component>/         one geometry
│   ├── component.toml              the script's contract, the material assignment
│   ├── geometry.py                 the geometry script
│   └── <input file>                the files it reads, as component.toml declares them
├── physics/<physics>.toml          one physics, on named groups
├── mesh/<recipe>.toml              one mesh recipe, on named groups
├── studies/<study>.toml            pairs a component with a physics and a recipe; what varies; its jobs' resources
├── observables/<o>/                one observables part, reading studies' solutions
│   ├── observables.toml            the studies it reads, each observable
│   └── observe.py                  the functions that compute its observables
├── translators/<t>/                one output translator of the person's own (T)
│   ├── translator.toml             what it takes, what it gives
│   └── translate.py                its script
├── analyses/<analysis>.toml        comparisons and exports, from studies' results
├── data/                           netCDF files of data a field varying in space takes (T)
├── custom/                         customization files
├── cases/<study>/<case id>/case.json  one resolved case of a study
├── computed/<study>/definitions.nc  a study's computed definitions' values, kept
├── computed/<study>/held_back.json  femkit's record of each stage prep held back, and why (T)
├── runs/                           the stages, in calculation folders, and their jobs: the geometry, and for
│                                   each engine chosen its plan's mesh, convert and solve, then read,
│                                   translate and observe
├── results/<analysis>/             what an analysis produces
├── replaced/<moment>/              in a demo: what a replacement moved aside (§ 7)
└── .femkit/                        in a demo, femkit's record of the template it was placed from (§ 7)
```

| path | holds | written by | moves with the project |
|---|---|---|---|
| `project.toml` | Its description, and its definitions ([`models.md`](models.md) § 3). The names of its components and studies (§ 3). The packages its scripts need, each list under the name of the environment that runs those scripts ([`models.md`](models.md) § 2) | the person | yes |
| `definitions.py` | The functions that compute the project's computed definitions. It holds imports and functions only. It is optional: the layout's project kind lists it under `optional`. Its findings are the project's, with the file and the line ([`models.md`](models.md) § 3; [ADR 0021](../decisions/0021-definitions.md)) | the person; its header is written once by the template | yes |
| `materials/<m>/` | `material.toml` and its tables ([`materials.md`](materials.md) § 3) | the person; `material import`, for a new one | yes |
| `components/<c>/component.toml` | The script's contract ([`geometry.md`](geometry.md) § 3), and the material assignment ([`materials.md`](materials.md) § 5) | the person | yes |
| `components/<c>/geometry.py` | The geometry script ([`geometry.md`](geometry.md) § 2) | the person | yes |
| `components/<c>/<file>` | A file the script reads, by its path from the component's folder, as its contract declares it ([`geometry.md`](geometry.md) § 3) | the person | yes |
| `physics/<p>.toml` | One physics ([`models.md`](models.md) § 3) | the person | yes |
| `mesh/<r>.toml` | One mesh recipe ([`geometry.md`](geometry.md) § 6) | the person | yes |
| `studies/<s>.toml` | One study ([`models.md`](models.md) § 5) | the person | yes |
| `observables/<o>/observables.toml` | One observables part: the studies it reads, and each observable with its function, what it takes, its type and its unit ([`models.md`](models.md) § 5.2) | the person | yes |
| `observables/<o>/observe.py` | The part's script: a function for each observable ([`models.md`](models.md) § 5.2) | the person | yes |
| `translators/<t>/` | One output translator of the person's own. `translator.toml` says what it takes and the standard form it gives. `translate.py` is its script. It runs in `postprocess` with the project's `[postprocess] packages`, as `observe.py` does ([`workflow.md`](workflow.md) § 2.4). Not built (plan § 4, T) | the person | yes |
| `analyses/<a>.toml` | One analysis ([`models.md`](models.md) § 10.2) | the person | yes |
| `data/` | netCDF files the person brings. Each is an array over the coordinates. A field varying in space cites it by its path from this folder and its SHA-256 ([`models.md`](models.md) § 3). It is a folder that holds no part, declared in the layout with its writer, the person. Not built (plan § 4, T) | the person | yes |
| `custom/` | Customization files ([`models.md`](models.md) § 8) | the person | yes |
| `cases/<study>/<id>/case.json` | One resolved case of its study ([`models.md`](models.md) § 5.3) | `study prep` | yes |
| `computed/<study>/definitions.nc` | A study's computed definitions' values: an entry for each distinct set of constants, with the SHA-256s that keep them in sync. It is a folder that holds no part, declared in the layout with its `holds` ([`models.md`](models.md) § 3) | `study prep` | yes |
| `computed/<study>/held_back.json` | Each stage that `study prep` held back, by its ID, with the finding that holds it: its code, subject, message and steps. So `study flow` and `case list` read why without running an input writer ([`workflow.md`](workflow.md) § 6). Not built (plan § 4, T) | `study prep` | yes |
| `runs/<study>/` | Each stage's calculation folder, `<kind>/<id>/`. The kinds are `geometry/`, `mesh/`, `convert/`, `solve/`, `read/`, `observe/` and, with T, `translate/`. Every one but the geometry is an engine's, made once a study is prepped for that engine. Each folder holds its request, `stage.json`, its run script and its runs ([`workflow.md`](workflow.md) § 4; [`jobs.md`](jobs.md) § 1). `launch/` holds the launch folders of the batches and sequences that run them. Each holds its request, header, walk, launch record and log ([`jobs.md`](jobs.md) § 1.2; their names, [`workflow.md`](workflow.md) § 7) | The jobs domain's commands write in each folder the door forms ([`framework.md`](framework.md) § 1, rule 2). A run's script writes what is inside its `run-NNN/` ([`jobs.md`](jobs.md) §§ 1–5) | yes |
| `results/<a>/` | An analysis's products | the analysis | yes |
| `replaced/<moment>/` | In a demo alone: every file a replacement moved aside, as it stood. These are the person's changed and added files, cases, computed values, runs and results, in one folder for each replacement. They are never read as parts, and femkit never deletes them (§ 7). The layout declares the folder, `[folders.replaced]` | `project demos` | yes |
| `.femkit/` | In a demo, femkit's record of the template it was placed from, `demo.json` (§ 7). `formulation verify` and `formulation record` hold a benchmark's demo to it ([`models.md`](models.md) § 6.3). It holds no project data. With the map (plan § 4, T, "The map"), `<project>/.femkit/python/` is femkit's folder in every project, written by `project stubs` ([`translation.md`](translation.md) § 10) | femkit | never: local |

- **Only data, facts and design are the project's protected data.** Where
  the page draws a node is not. A position says nothing of what connects to
  what, so it is never stored. The diagram arranges itself, and the person
  moves blocks freely in the page ([`web.md`](web.md) § 2.2).
- **One writer each.** A file is written by its writer alone, through the
  door (§ 6). A file in a folder of the tree that no part kind declares is a
  finding, and it is never read. A run is the one writer that does not ask
  the door: the door makes its run folder, and what the run writes inside it
  is its own. When a sentence says who writes a file that a copy or an
  archive leaves out, its words for each writer are the layout's `writers`,
  which gives them for every writer.
- **`component.toml` has one schema**, the `geometry` package's. The part of
  it for its `[assign]` table is the `materials` package's
  ([`materials.md`](materials.md) § 5).
- **`project new NAME --from SOURCE`** copies a template or a project: every
  part and the person's own folder, and nothing that femkit or a run wrote
  (§ 7). A project is never made folder by folder.

## 3. Part kinds and what they cite

| part | its file | cites |
|---|---|---|
| project | `project.toml` | its components and studies, by name |
| component | `components/<c>/component.toml` and its script | the definitions its script reads; materials |
| physics | `physics/<p>.toml` | group names; definitions; materials: the medium beyond an open boundary, and a source's background |
| mesh recipe | `mesh/<r>.toml` | group names; definitions |
| study | `studies/<s>.toml` | one component, one or more physics for each step, a mesh recipe; definitions |
| observables part | `observables/<o>/observables.toml` and its script | the studies it reads; definitions; group names of their component |
| analysis | `analyses/<a>.toml` | studies and their results |
| material | `materials/<m>/material.toml` | nothing |

With the map (plan § 4, T, "The map"), a component's `[inputs.definitions]`
and an observable's `takes.definitions` and `takes.groups` go, with the
citations they make, because what a script reads is read from its code
([`translation.md`](translation.md) § 9).

With T, the person's own output translators join as a part kind,
`translator`: `translators/<t>/translator.toml`, beside its `translate.py`.

- It cites nothing but the artifact types it takes and gives.
- It ranks after the studies and before the observables parts that read
  what it gives, in the Results section.
- It names no environment, since a part names no environment. Its script
  runs in `postprocess`, with the project's `[postprocess] packages`, as
  `observe.py` does.
- `project check` refuses two chains of translators that reach one standard
  form from one artifact type, the project's own with femkit's. It refuses
  them at the later translator's `gives`
  ([`workflow.md`](workflow.md) § 2.4;
  [ADR 0027](../decisions/0027-the-translation.md) decision 15; plan § 4,
  T).

More rules:

- **Groups are the joint.** A component's contract promises named groups
  ([`geometry.md`](geometry.md) § 3). A physics and a mesh recipe name
  groups, never a component. So each serves every component that promises
  what it names: a sharp-tipped bowtie, a rounded one, a 2-D cross-section.
  An observables part takes groups of the component that the studies it
  reads pair. A study pairs them, and `project check` checks the pairing
  from the contracts as soon as the study is written. A group the physics
  needs that the component does not promise is a finding at the key that
  names the group, in the file that names it ([`models.md`](models.md)
  § 5.1).
- **Names, and grouping folders.** A part's name is its path inside its
  kind's folder. Each step matches `[a-z][a-z0-9_]*`, and the steps are
  joined by `/`. `studies/sweeps/gap_sweep.toml` is the study
  `sweeps/gap_sweep`, and `materials/metals/gold/` is the material
  `metals/gold`. A person may group the parts of any kind in folders, as
  deep as they like. A name is unique among the parts of one kind. Two parts
  may share their last step in different groups, since the whole path is
  the name.
- **`GLOBAL/`** opens a name that means the global library's, explicitly.
  Its rule is [`materials.md`](materials.md) § 4.
- **A folder only groups.** It carries no settings, and it means nothing to
  the physics: what a part states is in its own file, never in a folder
  above it. A folder is either a part or a group, never both. A part's
  folder holds the part's own file, `component.toml` or `material.toml`
  (§ 4). A file in a group folder that is no part is a finding, and it is
  never read.
- **A citation is read from the schema.** Each field that names a part or a
  group carries a `ref` annotation ([`core.md`](core.md) § 2). It is the one
  source of the references that the loader checks and the graph draws.
- **The project file names its components and studies**, by their names
  (`studies = ["convergence/mesh_ladder", "sweeps/gap_sweep"]`). Physics,
  mesh recipes, observables parts, analyses and materials are found in their
  folders, as the layout declares them. A component or study that the
  project file does not name is a finding: it is inert, and never loaded
  into a case. A name with no file is a finding with its fix.

## 4. The layout, declared as data

`femkit/data/project/layout.toml` declares every part kind, and every folder
that holds no part. For each, it declares:

- Its folder.
- Its rank in the chain's order. What a part is made from comes before it:
  definitions, materials and components; then physics and mesh recipes;
  then studies; then observables parts, each after the studies it reads
  ([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md));
  then analyses.
- Its **section**, where a person finds it. The sections run from what is
  shared to what is computed: Definitions (the project's definitions,
  materials), Component, Physics, Mesh, Study, Results (observables parts,
  analyses). The sections and their order are declared once, in the same
  file ([ADR 0019](../decisions/0019-section-order-block-states-axes-together.md)).
- Whether a part is one file (`<name>.toml`), or a folder that holds its own
  file (`component.toml`, `material.toml`, `observables.toml`).
- The other files that every part of its kind holds by a fixed name: a
  component's `geometry.py`, an observables part's `observe.py`. For a kind
  that holds the person's Python, that one file is its script. Its check,
  and the stage that brings it, read it through the layout's one reader
  (`Layout.script`), never by a name of their own.
- The schema it loads with.
- Its writer: `person`, `femkit` or `run`.
- Whether it moves with the project, is regenerated, or stays local.
- Whether the projects root holds a global library of its kind.
- For a kind the person writes, the manual's chapter that explains it. The
  head of each of its files names that chapter ([`core.md`](core.md) § 2;
  § 7).

The file also declares `writers`: the words a sentence uses for each writer,
given for every writer. A copy's or an archive's plan reads them (§ 2).

Whether a folder is a part or a group is read from that declaration, and
never guessed from its name.

**Two orders, each declared here alone, and each read through the layout.**
One function gives each, and no caller sorts on its own:

- **The chain's order**: by rank, then the kind's place in this file, then
  name. Loading, checking and the order of the findings follow it. So an
  observables part is checked after the studies it reads.
- **The reading order**: by section, then rank, then the kind's place in
  this file, then name. Everything a person reads lists parts in this
  order: the description diagram, `project check`'s and `project graph`'s
  tables, and the manual's chapters on writing them. So an observables part
  is shown under Results, after the studies.

```toml
[kinds.material]
folder = "materials"
shape = "folder"
file = "material.toml"
schema = "materials.material"      # the key the layout names the schema by: its package, then its name
rank = 1
section = "Definitions"         # where a person finds it: one of `sections`, in their order
library = true                  # the projects root holds a global library of materials, in materials/
manual = "6-materials.md"       # the manual's chapter each of its files names at its head

[kinds.component]
folder = "components"
shape = "folder"
file = "component.toml"
files = ["geometry.py"]         # every component holds its script by this name
schema = "geometry.component"
rank = 2
section = "Component"

[folders.cases]
writer = "femkit"
moves = "yes"
holds = { case = "{study}/{id}/case.json" }

[folders.runs]
writer = "run"
moves = "yes"
holds = { stage = "{study}/{kind}/{id}", launch = "{study}/launch/{name}" }

[folders.replaced]              # in a demo: what a replacement moved aside (§ 7)
writer = "femkit"
moves = "yes"
holds = { moment = "{moment}" }
```

- **A folder that holds no part** is femkit's or a run's: `cases/`,
  `runs/`, `results/`, `.femkit/`, and in a demo `replaced/`. Or it is the
  person's own: `custom/` and, with T, `data/`. Its files are never read as
  parts, and none of them is a stray finding. Each such folder declares its
  writer.
- **What the door forms inside such a folder** is declared there, in
  `holds`. Each form has its name, and its path from the folder. Each step
  it is formed from is a whole step in braces, named once. The forms are a
  case's file, a stage's folder and a launch folder (§ 6: `case_file`,
  `stage_folder`, `launch_folder`). A form declared twice, or a form that
  names a step twice, does not load.
- **An editor's own files** are named by the patterns that `editor_files`
  declares, the one list of them:
  - a backup, `name~`;
  - a swap file, `.name.swp`;
  - an autosave, `#name#`;
  - a lock, `.#name`.

  Wherever one lies, it is no part and no stray, and a copy leaves it out.
- **The kind that `project list` names beside each project** is the one
  that `listed` names: its studies ([`web.md`](web.md) § 8.6). The framework
  names no part kind. A package finds the kind that its own schema is by the
  schema's key (`Layout.kind_of`).
- **A part kind that reads another's parts** declares the relation,
  `reads`: the field of its schema that names the parts it reads, by their
  names. The observables kind declares `reads = "studies"`. So which parts
  read a study is one declaration. A stage kind's `per = "reader"` counts by
  it ([`workflow.md`](workflow.md) § 2.1), and no code names the observables
  kind for it.
- **A library.** A part kind declared with `library` has a global library at
  the projects root, in a folder of its kind's name (§ 1). The root's search
  for projects passes that folder by. Only a name of that kind may open with
  `GLOBAL/` (§ 5). Materials are the one such kind
  ([`materials.md`](materials.md) § 4).
- **The trash's folder.** The layout names the projects root's folder that a
  removed project is moved to, `trash = ".trash"`. It is the one home of
  that name. The name rule keeps it from ever being a project's name. The
  root's search for projects passes it by. Only `project remove` and
  `project restore` move into and out of it (§ 7).
- **The demos' folder.** The layout names the projects root's folder that
  holds femkit's demos, `demos = "demos"`. It is the one home of that name.
  The root's search for projects finds each demo in it as a project.
  `project new` refuses a name whose first step is it. Only `project demos`
  places anything there (§ 7).
- **The writer decides what a copy takes.** `project new` copies what the
  person writes, never what femkit or a run writes (§ 7).
- **Read two ways.** The layout is read by its own rules alone for what
  finding projects, `project new`'s names and copy, and `schema check` need.
  It is read bound to the part schemas that the registry registered for what
  opening a project needs (§ 6). Read that way, a schema that no package
  registered is refused at its kind's key. So the shipped layout loads, and
  is checked, before any part's package registers its schema.
- **Every folder is one step** at the project's top, and holds one kind of
  thing: one part kind's parts, or one such folder's files.
- **The project file is fixed**, `project.toml`. It is what makes a folder a
  project (§ 2). The layout declares its kind's schema and rank, never its
  name.

The object types inside a part extend the same table, under `[objects]`:
for example, a condition of a physics, a promised group of a component, and
an axis of a study. Each object type states:

- `part`: the part kind whose file holds it;
- `table`: the table it lives in, its keys joined by `.`;
- `named`: whether it is a table of entries, each by its name, or one
  object;
- `typed`: the key that holds its type.

It takes its place in both orders from its part's kind. An object type is
named by one step of the name rule, and never by a part kind's name. The
door, the graph, the checks and the page all read this one declaration.
Adding a part kind is an entry here, and its schema.

## 5. Addresses

One grammar names every part and every value in it, in graph nodes,
findings and match lines:

```text
<kind>:<name>[:<dotted path>]
```

The kinds are the layout's (§ 4): `project`, `component`, `physics`,
`mesh`, `observables`, `study`, `analysis`, `material`. The project file has
no name, so its values are `project:<dotted path>`. A definition, for
example, is `project:definitions.gap` ([`models.md`](models.md) § 3). A name
may hold `/` (§ 3), and a global material's name opens with `GLOBAL/`.
Examples:

- `component:bowtie:groups.gap`
- `physics:optics:conditions.outer`
- `mesh:fine:sizes.gap`
- `study:sweeps/gap_sweep:axes."project:definitions.gap"`
- `material:GLOBAL/metals/gold:properties.relative_permittivity`
- `project:definitions.gap`

Entries are keyed by name, never by position. `GLOBAL/` opens a name only
of a kind that the layout declares with a library, which is a material's
(§ 4). `component:GLOBAL/bowtie` is refused, code `bad-address`. In an
address, `material:<name>` is the project's own material, and
`material:GLOBAL/<name>` is the global library's. An address names its
target exactly. Falling back to the global library is a component's
assignment's alone ([`materials.md`](materials.md) § 4).

With the map (plan § 4, T, "The map"), a message names a line of the
person's by its origin, which is the address of the key they wrote it in,
and a row of an engine's map by its map key
([`translation.md`](translation.md) § 4).

The same grammar names a part's own file and what femkit makes. Each is
named by a form that no part kind can take: the layout refuses a part kind
named `stage`, `launch` or `job`.

| names | form | example |
|---|---|---|
| a file of a folder part, by its path from the part's folder | `<kind>:<name>@<file>` | `component:bowtie@geometry.py` |
| a stage ([`workflow.md`](workflow.md) § 4) | `stage:<study>/<stage kind>/<id>`. Its last two steps are its kind and its ID, 64 hexadecimal digits | `stage:sweeps/gap/mesh/91c0…` |
| a launch folder ([`jobs.md`](jobs.md) § 1.2) | `launch:<study>/<name>`. Its name is one step | `launch:potential_distribution/size-0.05m-elmer` |
| a job launched from this machine ([`jobs.md`](jobs.md) § 5.4) | `job:<id>`, one step | `job:workstation-41822` |

A file's form names only a folder part's other files, because its own file
is the part. So each file has one address. The made forms are refused where
a part is asked for.

A study's name has no step that is a stage kind or `launch`, so no study's
folder under `runs/` lies inside another's. A name that has such a step is a
finding of `project check` at the project file's `studies`, naming the step.
So `study prep` refuses it before any case is written. The stage kinds are
read from their declaration, so a kind added later makes such a name a
finding then.

## 6. The one door — `femkit/projects/`

- **Only this package** forms a path in a project, opens a project's file,
  or writes one. Every other package asks it
  ([`framework.md`](framework.md) § 1, rule 2). Files are read and written
  by `core/persist.py`. There is one exception. Inside a calculation folder
  under `runs/`, whose path the door forms, the jobs domain writes, and a
  run's script writes its run. A calculation folder is the jobs domain's
  wherever it lies ([`jobs.md`](jobs.md) §§ 1–5).
- **Finding projects**: the root, the projects under it, and `project new`.
- **Listing a project**: for each part kind, its tree, meaning its groups
  and the parts in each. It is read from the folders as the layout declares
  them. The page's lists are drawn from it, and so are the graph's grouping
  folders, each a tag on its parts' cards. The global library is listed the
  same way.
- **Opening a project** reads the project file and every part the layout
  finds, each through its schema, and **each on its own**. A part that does
  not load is a finding on that part: its file, its key path and its reason.
  Every other part is still read. A project file that does not load is a
  finding too. The components and studies are then listed from their
  folders, uncited, so each can still be opened and the project file fixed.
- **Schemas are registered, never imported.** The layout names each part
  kind's schema by a key. The package that owns the schema declares the key
  and its model. The registry registers it with the door when femkit starts
  ([`api.md`](api.md) § 6). So the door, a lower layer, imports no package
  above it. The layout loads with the registered keys in its validation
  context ([`core.md`](core.md) § 2), and a key that no package registered
  is refused.
- **A part loads as every declared file does**: through `schema.load_text`,
  with its numbers read exactly and the unit table in its validation context
  ([`core.md`](core.md) §§ 2, 11). Each part loads on its own, and no part is
  built on another.
- **A folder part's other files** are read through the door too, when it
  opens the project. They are of two sorts:
  - the files its kind's `files` fix, such as a component's `geometry.py`
    and an observables part's `observe.py`;
  - the files its own file declares, such as a component's `[inputs.files]`
    ([`geometry.md`](geometry.md) § 3) and a material's tables
    ([`materials.md`](materials.md) § 3).

  Each is read by its path from the part's folder. The door forms that
  path, and refuses one outside the folder. The opened project keeps each
  file's bytes and SHA-256. So the case's digest of a script and the page's
  view of it read the same bytes, once. A declared file that is missing is a
  finding on the key that declares it. A file in a part's folder that
  neither its kind nor its own file declares is a `stray` finding, and it is
  never read.
  - **A file is declared by its schema.** A field whose `ref` is `file`
    ([`core.md`](core.md) § 2), or on a table `{"key": "file"}`, names a file
    of the part's folder by its path from that folder. The path's steps are
    letters, digits, `.`, `_` and `-`, and none starts with `.` or `-`. A
    path out of the folder is a finding on its key, and it is never read.
  - **A part that does not load** declares nothing that can be known. The
    files its kind fixes are still read. Its folder's other files are
    neither read nor strays until it loads.
  - **Each finding names where the person opens it**
    ([`core.md`](core.md) § 10):
    - A part that does not load gives one finding for each problem, at its
      key. Each says plainly what would be right there, as its schema's
      loader says it ([`core.md`](core.md) § 2): "`szie` is no key here;
      did you mean `size`?".
    - A missing or unreadable declared file is a finding at the key that
      declares it. A missing fixed file is a finding that names that file.
    - A stray names itself, and the folder that the person's own files go
      in (`custom/`).

    The codes are the door's (`femkit/projects/door.py`).
- **The check frame** (`femkit/projects/checking.py`) sits with the door,
  below every package that owns a part kind, so each types its checks by it
  ([`framework.md`](framework.md) § 1). Each part kind's check is declared by
  the module that owns its schema, beside it, in its `REGISTERS`' `checks`:
  `{"<schema key>": check}`, where `check(checking, part) -> Iterable[Issue]`.
  It is registered at femkit's start ([`api.md`](api.md) § 6). A schema may
  have checks from several modules: the materials package checks a
  component's assignment.

  A check is handed a `Checking`. It holds:

  - the project as opened;
  - the definitions its rules read:
    - the unit table, the formulations, the property list, the variables
      and dispersion models, and the step kinds;
    - the engines that `study prep --engine` may name, which a study's
      `[solve.<engine>]` names;
    - the meshers and the converters, and each engine's plan, read by its
      one reader;
    - the stage kinds, and the modules provided by the environment that a
      stage kind bringing a part runs in;
    - every package that femkit's recipe declares or pins, for each
      environment;
  - the definitions resolved once ([`models.md`](models.md) § 3).

  A check makes each finding with
  `Checking.issue(part, *keys, code=…, message=…, right=…, choices=…)`, at
  its part's file and key. `right` and `choices` are given as plain values,
  and they are written as the file writes them.

  A check reads each value written as a quantity with `Checking.measure`.
  The value is in the one quantity form, `{value, unit}`, a plain number or
  a definition's name, and `Units.measure` reads it
  ([`core.md`](core.md) § 11). It is read with the project's definitions,
  or, for a material's value, naming none (§ 3). It is read in the
  dimension the check states. Where a value does not read, the finding is
  `bad-quantity`. Where it is not in that dimension, the finding is
  `wrong-dimension`. A value using a definition that does not resolve gets
  no finding here, because that definition's own finding says why.

  `run(opened, ctx)` gives every finding: the door's, the definitions' and
  each loaded part's checks'. The errors come first, then the warnings, then
  the notes, so the first finding is the next step
  ([`models.md`](models.md) § 11.2). Within each, the findings go part by
  part in the chain's order, by the layout's ranks, and those on a file that
  is no part's come last. A part that does not load is not checked.
- **A part's text** is the file as it holds it, comments kept. A value's
  text is its TOML. Asking for the text of a part that could not be read, or
  of a value in a part that is not TOML, is refused: a `UsageError`, code
  `unloadable`, whose subject is the address asked for
  ([`core.md`](core.md) § 9).
- **Every operation** (check, graph, prep, the page) receives the opened
  project. None reads a file again on its own.
- **One part's file read on its own**, without opening the project, is the
  door's `read_alone(project, layout, address)`. It gives the text of the
  part's own file where the layout puts it, or None where it is not there.
  It is for a reader that needs one table of that file alone, through that
  table's schema: each project file's `[postprocess]` and `[gmsh]`, for
  `env install` ([`models.md`](models.md) § 2;
  [`framework.md`](framework.md) § 5). So a project whose other parts or
  keys do not load still says what it declares there.
- **femkit's own outputs** are read and written through the door too.
  `read_output(opened, path)` gives a file's text or None.
  `write_output(opened, path, data)` writes the file whole, as JSON
  (`core.md` § 4). Each takes a path from the project's folder. Each
  refuses a path outside a folder that the layout declares femkit writes
  (§ 7), as a `UsageError` `not-femkits`. A stage's calculation folder and a
  launch folder are formed by the door alone, as the layout declares `runs/`
  (§ 4):
  - `stage_folder(opened, study, kind, id)`, `runs/<study>/<kind>/<id>/`;
  - `launch_folder(opened, study, name)`, `runs/<study>/launch/<name>/`.

  The jobs domain writes inside them ([`jobs.md`](jobs.md) § 1.1;
  [`workflow.md`](workflow.md) § 5).
- **A global library** is read through the door too. Opening a project
  lists each library's materials and its record of femkit's copies. It
  loads each library material that a loaded part names
  (`material:GLOBAL/<name>`, its file by its full path). `load_library`
  loads one that a case names and the project no longer does, for
  `case list` ([`materials.md`](materials.md) § 4).
- **A new part the person brings**, such as an imported material
  ([`materials.md`](materials.md) § 7), is written through the door too.
  `write_part(home, layout, kind, name, files)` writes the new folder part
  whole, built apart and moved into place, into the project or into a global
  library. `new_part` says where it goes. It refuses, as `Refused` with the
  name as its subject:
  - `exists`, where a file or folder is there already;
  - `inside-part`, where a folder along the name is a part of that kind.

  So a new part never goes over or into a part (§ 7).

## 7. What femkit writes

- **femkit writes a file the person wrote only as they typed it.** The
  person writes every part as text. femkit reads it, checks it, and says
  what is wrong and what would be right. It never changes it
  ([ADR 0015](../decisions/0015-the-persons-files.md)).
  - No command sets, renames or undoes a part. None writes into one except
    the page's save (below), which writes what the person typed.
  - A new file is written only when the person asks for it: a template, an
    imported material, the library's first copy of femkit's materials, or a
    file the person uploads into a folder they pick (below).
  - A project as a whole is moved only on the person's command, renamed or
    moved to the trash, and never edited inside (below).
  - The one exception is a demo, which is femkit's. `project demos`' plan
    places it. Only that plan replaces it, on the person's yes. The plan
    names each change of the person's and where it goes. It moves those
    changes, with the demo's runs, into the demo's `replaced/` (below).
- **The page's text editor** is for a project that the person's own tools
  may not reach, because it is run remotely
  ([ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md)).
  `project save`, an operation of the page alone ([`api.md`](api.md) § 2),
  writes the file an address names. That is a part's file, or a folder
  part's own file, such as `component:bowtie@geometry.py` (§ 5). It writes
  exactly the text its request carries, through the door
  (`door.save_text`), under the project's lock.
  - Its request states the file's SHA-256 from when the page opened it. A
    file whose SHA-256 differs now is refused, `Refused` · `file-changed`,
    naming it, and nothing is written.
  - Its plan is the change's impact, shown before it writes
    ([`workflow.md`](workflow.md) § 10). The impact says what the new text
    breaks, which promise it breaks, what it makes impossible, and which
    stages it makes anew. For that, the door opens the project with that one
    file's text in place of the file's, in memory
    (`open_project(…, texts={address: text})`).
  - It formats nothing, keeps no history and offers no undo. The person's
    own tools keep the history.
  - It is declared in `workflow`, the lowest layer that reads every
    comparison of the impact. Its verb stands beside its request in
    `projects`, so the door gives each file it reads the action that saves
    it.
  - A file of a `GLOBAL/` part is saved under the library's lock too.
- **A template the person asks for.** `project new NAME --from SOURCE`
  copies one of femkit's project templates, or one of the person's own
  projects. The copy is built apart and moved into place, never over a
  project already there ([`models.md`](models.md) § 11.1).
  - A template is named bare (`laplace_square`), and a project by its path
    from the root. A name that is both is refused, naming both. Without
    `--from`, the refusal offers `project new NAME --from` for each template,
    with the very name given.
  - The person's own starting points are their projects, with no folder of
    their own.
  - The source is opened through the door, bound to the part schemas, so
    what a part declares is known. A folder part that does not load is
    copied with its whole folder, since what it declares cannot be read.
  - Its plan rests on each copied file's digest. If one changes before the
    copy is applied, the copy is refused, `PlanStale`, and nothing is made.
  - **What it copies** is what the layout declares the person writes (§ 4):
    the project file, every part, and `custom/`. A folder part is copied
    with the files its kind fixes and its own file declares. It never
    copies `.femkit/`, `cases/`, `runs/`, `results/` or `replaced/`, which
    femkit or a run writes. It never copies a stray file, which nothing
    reads, nor an editor's own file (§ 4). So the copy is a new project with
    no cases and no runs, which `project check` reads as it read the
    source. Its plan and its outcome name each file it leaves out, and why,
    as an `info` finding `not-copied`. A stray, or a part of a kind femkit
    writes, is named by its path. A folder that femkit or a run writes is
    named once, with how many files it holds. An editor's own file is never
    looked at, and it is not named.
  - **Which names are refused**, each refusal naming `NAME`:
    - As a `UsageError`: a name that breaks the name rule (§ 3), so no step
      is a dot-folder; a name whose first step is a library's folder at the
      root (`materials/…`, § 4) or the demos' folder (`demos/…`, § 4), which
      are femkit's; and a name inside another project, where a step along it
      is a project.
    - As `Refused` ([`core.md`](core.md) § 9): a name where a file or folder
      already is, a project or a group alike.
- **Demos**: each of femkit's project templates, placed in the projects
  root. The person opens a demo, looks at it, checks it and runs it before
  they write anything. An engine is proven there on femkit's benchmarks
  ([ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md)
  decisions 4–5).
  - **Where, and what a demo is.** A demo is `<projects>/demos/<template>`,
    one for each template femkit ships (§ 1). Each is placed as
    `project new --from <template>` copies a template: the same copy of the
    same files. From then on it is an ordinary project. Its name is its path
    from the root, `demos/laplace_square`. It is opened through the door, checked,
    prepped and run as any project, and the person may change it. The
    templates themselves stay inside femkit's package and are never edited.
    The formulations' benchmark projects are the demos, with no folder of
    their own.
  - **Its record: the one record of a copy femkit placed from its shipped
    data.** Placing a demo writes femkit's record of it last,
    `.femkit/demo.json`. Every copy that femkit places from its shipped data
    has a record of this one shape, through one reader and writer. The
    global library's seed record, `materials/.femkit/shipped.json`, has the
    same shape ([`materials.md`](materials.md) § 4). One module owns it,
    `projects/placed.py`. The record holds:
    - what was copied, by its name;
    - the digest of femkit's files it came from: the canonical SHA-256 of
      each file the copy takes, by its path from the copy's folder, with that
      file's SHA-256 (`persist.canonical_sha256`);
    - each placed file's SHA-256, by the same path.

    It holds nothing else. What a replacement moved aside is observed in the
    demo's folder, and never listed in the record. The record's shape is 2.
    A record that states another shape does not read, as no record femkit
    wrote of another shape does ([`core.md`](core.md) § 4). A demo whose
    record does not read is `not_a_demo` (below). A library whose record does
    not read gets a warning of `project check`, and no change to femkit's
    shipped materials is offered for it ([`materials.md`](materials.md)
    § 4).
  - **Its state, declared as data.** A demo's state is observed, never
    stored, by `femkit/data/states/demo.toml` ([`core.md`](core.md) § 7). It
    is observed over the facts of its folder and its record: whether the
    record is there, the shipped template's digest against the record's, and
    each placed file's SHA-256 against the record's. For a folder `held` by
    a running job, the project folder's table above it decides first (below,
    managing projects). The first state that holds is its state:
    - `missing`: there is no folder.
    - `not_a_demo`: a folder with no record that reads, whatever it holds.
      It is never placed over or replaced.
    - `changed`: a file in a place that the layout declares as the person's
      is changed, added or gone since the demo was placed. femkit's own
      outputs never count. This holds whether femkit's template changed
      since or not.
    - `out_of_date`: femkit's template changed since the demo was placed,
      and none of the person's files did.
    - Otherwise `current`.

    Each state's next steps are its row's:
    - `project demos` for `missing` and `out_of_date`;
    - `project demos <template>` for `changed`, which only naming it
      replaces;
    - for `not_a_demo`, `project rename NEW --project demos/<template>` or
      `project remove`, either of which moves the person's folder out of the
      way;
    - none for `current`.

    `project list`, the page, `project demos`' plan and `formulation verify`
    all read these rows.
  - **`project demos [NAME…]`** is the one command that places or replaces
    a demo. It is declared in `projects` beside `project new`, as a changing
    operation ([`api.md`](api.md) § 2). Its plan names its lock subjects:
    each demo's project's, and the library's where it seeds one.
    - It takes demos by name, each a template's name (`laplace_square`). A
      name that is no template femkit ships is refused, `UsageError` ·
      `no-such-demo`, naming the templates.
    - With no name, it places every demo that is `missing`, and replaces
      every one that is `out_of_date`. It replaces a demo that is `changed`
      only when that demo is named. So placing one missing demo never makes
      the person accept, under one consent, replacing another demo they
      edited.
    - What it does to each demo is the project folder's table's task, for
      every state down its chain (`[tasks]`, `[does]`,
      [`core.md`](core.md) § 7). The facts `named` and `edited` guard the
      tasks:
      - `place` for a demo that is `missing`;
      - `replace` for one that is `out_of_date`, or `changed` and named;
      - `leave` for one that is `current`, or `changed` and not named;
      - none for one that is `held` or `not_a_demo`, which it leaves as it
        is (below).
    - Its plan says which task it does for each demo it acts on. For each
      demo it replaces, the plan says what replacing moves aside into the
      demo's `replaced/` (below).
    - The person's yes, `--yes` or the page's confirm, applies the whole
      plan. Without it, nothing changes: one consent for one plan
      ([`api.md`](api.md) §§ 3, 4.2).
    - Like `project new`, it makes the projects root and its global library
      where they are not there yet (§ 1). Its outcome's next step is
      `project check` of each demo it placed or replaced, as `project new`'s
      is.
  - **Replacing moves aside, never deletes.** A replacement removes nothing.
    - Every file of the demo that is not the shipped example's, as its
      record holds it, is moved as it stood into `replaced/<moment>/`. These
      are the person's changed and added files, and the demo's cases,
      computed values, runs and results. A folder of the person's that the
      move leaves empty goes too: its place under `replaced/<moment>/` holds
      it with its files.
    - The layout declares that folder inside the demo (§ 4,
      `[folders.replaced]`). femkit is its writer. It is project data that
      moves with the project, and it is never read as parts.
    - `<moment>` comes from `clock.moment_name`, taken when the demo's
      replacement runs. The plan names what goes aside into `replaced/`, but
      never the moment, which the outcome names ([`api.md`](api.md) § 3).
    - The addresses of the ended jobs under it are relocated (below,
      managing projects).
    - The earlier moments there are kept, and femkit never deletes one. The
      person removes a moment they no longer want, as they remove any folder
      of theirs.
    - Then the shipped example's files are placed afresh, and the record is
      written last.

    So raw solver output is retained ([`../design.md`](../design.md)), and
    the person's edits are never lost. A run that a proof cites is found
    where it was moved, observed in `replaced/` ([`models.md`](models.md)
    § 6.3). The plan rests on each demo's record, and on the digest of each
    file it would move. A demo changed after the plan is refused at apply,
    `PlanStale`, and nothing of it is moved.
  - **What it refuses**:
    - a projects root that is unset, as every project command refuses it
      (§ 1);
    - a root that is no folder, `Refused` · `no-root`;
    - a `demos` at the root that is a file or a project, `Refused` ·
      `demos-taken`, naming it, so no demo can be placed
      ([`core.md`](core.md) § 9).

    A demo in a state where it does nothing is left as it is, and every
    other demo is placed or replaced. The left demo's state's refusal (below,
    managing projects) is said in the plan as a finding:
    - for a demo that is `held` (the project folder's state), a warning
      `job-running`, naming each job. Its steps are the state's, its job's
      `job cancel` among them;
    - for one that is `not_a_demo`, an `info` finding `not-a-demo`, naming
      it. Its steps are the state's, `project rename` first.
  - **Who places them.** `project demos` alone.
    - `env bootstrap` lies below the `projects` domain and places none. Its
      outcome ends with `project demos` as its next step, handed down by the
      registry as a maker's next steps are ([`envs.md`](envs.md) § 7.3).
    - `formulation verify` places none. It refuses a benchmark's demo that
      is `missing`, `out_of_date`, `changed` or `not_a_demo`, and names
      `project demos <template>` for it, since a proof rests on femkit's
      problem as it ships ([`models.md`](models.md) § 6.3; with T).
    - `project new` places none.
  - **Listed as demos.** `project list` says beside each project whether it
    is a demo. For a demo, it gives its state. It lists a demo that is not
    placed yet too, as `missing`, by its place. It names the row's
    `project demos` step, its `place` or `replace` action, read by its name:
    `project demos` for a demo that is missing or out of date, and
    `project demos <template>` for one that is changed. The page's project
    cards say the same ([`web.md`](web.md) § 8.6).
  - **Copying an example stays the person's.**
    `project new NAME --from <template>` copies a template into a new
    project of theirs, never into a demo. `--from demos/<template>` copies a
    demo as any project of theirs: what the person wrote, and never its
    cases, runs or `replaced/`, as every copy does (above).
- **Managing projects**
  ([ADR 0031](../decisions/0031-managing-projects.md)). Each of these is an
  operation of `projects`, beside `project new`, through plan and apply. The
  page and the command line call the same one ([`api.md`](api.md) § 2). None
  edits a file inside a project. Each names its project as every project
  command does, `ProjectRequest.project`: by `--project`, or by the folder it
  runs in. Each takes a positional argument only for a new name.
  - **A project folder's state and its actions, in one declared table.**
    What may be done to a project folder is read from its state. The state
    is observed by `femkit/data/states/project_folder.toml`
    ([`core.md`](core.md) § 7) over the folder's facts:
    - `held`: a job launched from this machine still runs in it, or one
      launched on another host that shares this home, which cannot be asked
      from here: *on HOST: ask there*. The one containment test is the jobs
      domain's, `jobs.addresses.inside(folder)` ([`jobs.md`](jobs.md)
      § 5.4).
    - Past that, for a folder under `demos/`, a demo's states (`demo.toml`,
      above).
    - Otherwise `free`.

    Each state's row gives its actions and next steps. Its `[refuses]` row
    gives its words for what it does not allow. This table is the one source
    that a project's row in `project list`, its card on the page, and every
    refusal below read (`Machine.require`):
    - `free` offers copy, rename, archive, upload and remove.
    - `held` offers archive, which leaves the running run out, and its job's
      `job cancel`. It refuses rename, remove and upload, `Refused` ·
      `job-running`, naming each job.
    - A demo offers copy, archive and upload, and its own state's next step.
      It refuses rename and remove, `Refused` · `demo`.
    - A folder that is `not_a_demo`, the person's own in a demo's place,
      offers `project rename`, copy, archive, upload and `project remove`, as
      any project of theirs does.

    `project list`'s rows carry these actions. The server builds them from
    the table, as it builds a graph node's (`GraphNode.actions`,
    [`web.md`](web.md) § 7.6), and never from a list of the page's.
  - **Its jobs follow a move.** A move keeps a launch folder's next steps:
    a rename, a remove, a restore, or a demo's replacement. The launch
    folder's `maker.json` holds each action without its project. The maker
    finds the project from the launch folder's own place, through the door
    ([`workflow.md`](workflow.md) § 5; [`jobs.md`](jobs.md) § 1.1). The jobs
    domain's one function `jobs.addresses.moved(folder, to)` relocates the
    address of each ended job whose folder lies under the folder moved. For
    a folder moved to the trash, it forgets the address. This is a step of
    each move's plan, named there. A job launched on another host is never
    relocated or forgotten here.
  - **`project rename NEW`** moves the project's folder to the place that
    `NEW` names under the projects root. It does so in one rename on one
    file system, never over anything there
    (`persist.move(…, replace=False)`), under both names' locks. Nothing
    inside is rewritten. Every path inside a project is relative (§ 1), and a
    run's shares are relative links ([`jobs.md`](jobs.md) § 2). So the
    project works under its new name as before. Its plan names both folders, and the job
    addresses it relocates.
  - **`project remove`** moves the project's folder whole, by the same move,
    to the trash.
    - The trash is the projects root's folder that the layout declares for
      it, `trash = ".trash"` (§ 4). The entry is
      `.trash/<flat name>-<moment>/`.
    - The project's name is flattened by the one function that writes a
      project's name with each `/` as a `.` (`names.flat`, which a project's
      lock subject uses too).
    - `<moment>` comes from the one function that writes a moment for a name
      (`clock.moment_name`: to the microsecond, safe in any file system),
      taken when the move runs.
    - It deletes nothing: femkit never empties the trash.
    - Its plan names the project, how many files it holds, and that it goes
      to the trash, `.trash/`. The plan never names the entry, whose moment
      no plan holds ([`api.md`](api.md) § 3). Its outcome names the entry,
      which `project restore --trashed` takes.
    - A folder that is `not_a_demo` goes to the trash as any project of the
      person's.
  - **`project restore --trashed ENTRY [--as NEW]`** moves one entry of the
    trash back under the projects root, by the same move, through plan and
    apply. It goes back under the name it was removed from, or under the one
    `--as` gives. `project list --trash` lists the trash's entries, each
    with its name and when it was removed. `project list` alone never does.
    The page offers the same. An entry removed from `demos/` was a folder of
    the person's that stood in a demo's place. It comes back only under a
    name of theirs, `--as`, since `demos/` is femkit's (`in-demos`). So its
    restore asks for one.
  - **The copy**, `project new NAME --from <project>`, is one of a project's
    actions on the page, as on the command line (§ 7, below).
  - **`project archive [--with-runs]`** is a changing operation, so the
    person sees its size before a byte is read.
    - Its plan is read off names and sizes alone, and it writes nothing. It
      says what goes in, and the zip's exact length. What goes in is every
      file of the project except what femkit or a run writes (`.femkit/`,
      `cases/`, `computed/`, `runs/`, `results/` and a demo's `replaced/`).
      So a file the person put anywhere in it is never left out. With
      `--with-runs`, those folders go in too, except `.femkit/`, which is
      local (§ 2).
    - The plan also says what it leaves out, and how much. It counts the
      links that cannot travel, each a link whose target lies outside the
      project, and never drops one in silence. It gives the line that copies
      the same folder without a zip, `rsync -a` with the same exclusions,
      from this machine's account and address. For a large project, that is
      the better tool.
    - A run still going, `held`, is left out whole, and named in the plan
      and the outcome. It is never sent half.
    - On the person's yes, the plan's facts are read again, under the
      project's lock held shared. The outcome is a file to take away
      ([`api.md`](api.md) § 2.3). `persist.zip_stream` makes it as its files
      are read, so the projects domain opens no file itself. Each file is
      stored, not compressed, so the zip's length is the plan's before a byte
      is read. The zip is never written into femkit's home. The command line
      streams it into the file its own `--to` names, never over a file there,
      nor inside the project. The page downloads it through the one-time
      address its outcome carries ([`web.md`](web.md) § 5).
    - A file longer when it is read than when it was measured is sent cut at
      its measured size, so the zip's length stays exact. The operation's
      log names it (a `cut` record, [`core.md`](core.md) § 6). A file that
      is shorter ends the zip there: the download reads as failed, and
      nothing is left at `--to`.
  - **`project upload`**, the page's alone ([`api.md`](api.md) § 2,
    `surfaces`), writes one file that the person sends from the page into a
    folder of the project they pick.
    - The folder may be any folder that the layout declares as the
      person's: the project's own folder, a part kind's folder (so a remote
      project can gain a new part), a part's folder, `data/` or `custom/`
      (§§ 2, 4). The folder field's choices are the server's, from the
      project's state (`Fill` choices, [`web.md`](web.md) § 7.2).
    - The file's name is one step of a file's path, by § 6's rule: letters,
      digits, `.`, `_` and `-`, not starting with `.` or `-`. It is refused
      where it names a folder or a link.
    - Its plan says what it writes: the file, its size, its SHA-256 and the
      folder. It says whether it replaces a file there. It replaces one only
      when the person confirms that plan. A file that would replace one of a
      part's own files goes through `project save`'s plan, with the change's
      impact shown first ([`workflow.md`](workflow.md) § 10). That is the one
      way a file of the person's is written.
    - At plan, its request's file field holds the file's description: its
      name, size and SHA-256. At apply, it holds the same, with the body the
      surface streams ([`api.md`](api.md) § 2.3). The apply writes the file
      beside its place, by `persist.write_stream`. It takes the file in only
      when its size and SHA-256 are its plan's. It works under the project's
      lock, with the path checked inside the projects root and opened
      without following links. The file must be within `web.upload_max_mb`,
      a file's size limit ([`config.md`](config.md) § 3.1).
    - Nothing uploaded runs, except in a job the person reviewed
      ([`models.md`](models.md) § 8.4). Nothing uploaded is read until a part
      names it, as with any file the person writes.
  - **What each refuses**, each with its next step:

    | refusal | kind · code | next |
    |---|---|---|
    | a new name that breaks the name rule, `.trash/…` among them, since no name can hold a dot-folder; one that opens with a library's folder or `demos/`; or one that lies inside another project (rename, restore) | `UsageError` · `bad-name`, `in-library`, `in-demos`, `inside-project` | the same command with another name |
    | a new name where a file or folder already is (rename, restore) | `Refused` · `exists` | the same command with another name |
    | a move from one file system to another, which would not be one rename (rename, remove, restore) | `Refused` · `cross-device`, naming both folders | moving the folder by hand |
    | a project `held` (rename, remove, upload) | `Refused` · `job-running`, naming each job | what `held` allows: its archive, and its job's `job cancel`. For a job launched on another host, none: *on HOST: ask there* |
    | a demo (rename, remove) | `Refused` · `demo` | what its state allows: a copy, its archive, its upload, and its own state's next step |
    | a trash entry that is not there (restore) | `UsageError` · `no-such-trashed` | `project list --trash` |
    | `--to` inside the project archived (archive, the command line) | `Refused` · `to-inside` | the same command with `--to` outside it, `~/<name>.zip` |
    | a folder outside the project, or a folder that is not the person's (upload) | `UsageError` · `not-a-folder-of-yours`, its choices the person's folders | the upload into one of them |
    | a file's name that breaks the rule, or names a folder or a link (upload) | `UsageError` · `bad-file-name` | the upload under another name |
    | a file over `web.upload_max_mb`, or that limit unset (upload) | `Refused` · `too-large`; `Unstated` · `setting-unset` ([`config.md`](config.md) § 3.2) | `config set web.upload_max_mb` |
    | a file whose size or SHA-256 differs from its plan's (upload) | `Refused` · `upload-differs`, nothing written | the upload again |
    | a file that would replace one of a part's own files: the part's file, or a folder part's file that its kind fixes or its file declares (upload) | `Refused` · `part-file`, its subject that file's address | `project save` of it, its impact shown first |
- **One set of templates**
  ([ADR 0015](../decisions/0015-the-persons-files.md)).
  `femkit/data/templates/` holds the settings file's template
  ([`config.md`](config.md) § 3.2) and the project templates, one folder
  each. Each project template is a whole, working project written by hand.
  They are femkit's examples, its demos (above), its formulations'
  benchmarks, run in their demos ([`models.md`](models.md) § 2), and its
  tests' projects. Nothing else holds a project. A test holds each to pass
  `project check`. A test also holds the comment above each key to be that
  key's help as its schema states it. The templates are:
  - `laplace_square`;
  - `layered_capacitor`;
  - with T, `charged_square`: the Laplace square with a smooth charge
    through it, whose exact potential is known. It has three studies:
    `formula`, its charge as a field's formula; `array`, the same charge as
    data, a definition's array; and `file`, the same charge as a netCDF file
    of its `data/`. They are `electrostatics`' benchmarks of a field's
    formula and of data ([`models.md`](models.md) § 4.3).

  `schema check` holds each to be a project named by one step of the name
  rule.
  - **The tests start from them.** A test that needs a project copies a
    template with `project new`, then changes its copy. The protected
    layered capacitor's test computes its reference values from the
    template's own definitions and materials ([`models.md`](models.md)
    § 4.3).
  - **A key's help is the comment above it.** The comment lines directly
    above the key, with no blank line between, are read without their `# `
    and joined by single spaces. They must equal the key's help as the
    schema states it (`described`, [`core.md`](core.md) § 2). For a key that
    a formulation, the property list or the dispersion list declares, they
    must equal its help as that list states it: its sentence, then `, in`
    and its unit, or its units joined by ` or `
    (`the potential the face is held at, in V`)
    ([`web.md`](web.md) § 8.3). The comment never names the manual's
    chapter, which the file's head names (below). The same holds for a file
    femkit writes for the person to keep, such as an imported material
    ([`materials.md`](materials.md) § 7). The core's one writer of such a
    file writes it, `persist.commented_text`.
  - **Which keys carry it**: every key whose name the schema fixes, and
    every table header that ends in one. So each table the schema names is
    written as its own header, `[inputs]` before `[inputs.definitions]`. No
    key the schema names is written inside an inline table, except a
    quantity's `{value, unit}`, which is written on its key's line. A key
    whose name the person chooses (a group, a definition, a material, an
    observable, a step) has no help of its own. Its table's header carries
    the help, and a comment above such a key is a note, not compared.
  - **A key a template leaves unset** is shown commented out under its
    help, for example `# growth = 0.5`. It is compared the same way. A
    comment line that reads as a TOML key or table header is a key. The
    comment lines above it that do not read so are its help.
  - **A comment followed by a blank line** is the file's prose, and it is
    not compared.
  - **The manual's chapter, once, at its head.** The prose a file opens
    with, before its first blank line (`persist.head`), names once the
    chapter of the manual that explains the file. For a part's file, it is
    its kind's chapter (§ 4). For the settings file's template, it is the
    settings file's chapter. It is written as
    `(manual: 3 · Write each part)`. In a project's file, for example:
    `# This is the project file (manual: 3 · Write each part).` No key's
    comment repeats it ([`core.md`](core.md) § 2). The test of every
    template holds both. A file femkit writes for the person to keep opens
    the same way: an imported material, and the theme's templates that
    `config init` writes ([`config.md`](config.md) § 3.3).
- **Its own outputs**: cases, runs and results. Each is written by the
  operation that owns it, under the project's lock. The lock holds off the
  commands of its own home, and a second home never writes the person's
  projects root ([`core.md`](core.md) § 5). They are regenerated rather than
  edited.
- **A new file the person brings**, never over or into one that is there.
  `material import` writes a new material's folder from another source's
  file ([`materials.md`](materials.md) § 7). To add a source to a material
  they have, the person copies its lines. `project upload` writes a file the
  person sends from the page into a folder of the project they pick
  (above).
- **The global library's seed.** The first `project new` or `project demos`
  on a root without `materials/` copies femkit's shipped materials into it.
  It records what it copied in `materials/.femkit/shipped.json`, in the one
  record shape of a copy femkit placed from its shipped data, which a demo's
  record has too (above; [`materials.md`](materials.md) § 4).
- **The global library is not the project's.** Its lock and its
  confirmation are [`materials.md`](materials.md) § 4.

## 8. States of a part

A part's state is observed, never stored ([`core.md`](core.md) § 7). It is
observed by the rules that `femkit/data/states/part.toml` declares, in this
order, over the facts that `femkit/projects/state.py` gathers and names:

- `loads`: its file loads.
- `errors`: there is an error on it. A warning or a note never stops what an
  error would stop, so it changes no part's state. This fact is one
  predicate with what refuses prep ([`models.md`](models.md) § 5.3).
- `uses_errors`: it is a study, and a part it uses has an error on it. A
  file that does not load has one too: the door's `unloadable` finding. The
  parts a study uses are those of [`models.md`](models.md) § 5.3. Only the
  models domain reads a study, so it tells `femkit/projects/state.py` which
  studies these are, by one function, `cases.broken`. Prep's refusal reads
  the same function ([`core.md`](core.md) § 7).

The findings on a part are its own, by their subject. A file of the part,
`<kind>:<name>@<file>`, is among those subjects, so a finding in
`observe.py` is its part's.

| state | observed when | its block shows |
|---|---|---|
| `unloadable` | its file does not load | *needs attention* |
| `errors` | it loads and `project check` has an error on it | *needs attention* |
| `uses_errors` | it is a study whose own file loads with no error, and a part it uses does not load or has an error | *needs attention* |
| `complete` | otherwise | *up to date* |

A project's state is a count over its parts. It is never a machine of its
own. Each state's block word ([`web.md`](web.md) § 7.6) is declared beside
it, in the same file's `[shows]` ([`core.md`](core.md) § 7). A part the
person changed is not itself out of date: it is what they wrote. What is
made from it is out of date, and the workflow diagram shows it so
([`workflow.md`](workflow.md) § 6).

**A study that uses a broken part** is in `uses_errors`. It reads *needs
attention*, though it has no error of its own. Its card shows one line, why
`study prep` cannot make its cases, and the line names the part:
"`study:potential_distribution` uses `physics:electrostatics`, which has a
problem", or, where the part does not load, the door's own refusal,
"`physics:electrostatics` does not load". It offers no `study prep` until
that part is fixed. The error stays on the part that has it, on that part's
own card, and the study carries no copy of it. Once the part is fixed, the
study is in its own state again.

**A part's next steps** are its state table's (`part.toml`), and never
written by a result. A study that is `complete` offers `study prep` when
prep can make its cases. A study that uses a broken part offers none
(above). `project check`, `study list`, `case list` and the project's graph
fill their `next` from those rows, and the door's refusals carry theirs
(`project list`). While any part has an error, no part's next step is
offered: the first error is the project's next step
([`models.md`](models.md) § 11.2). `project new`, and `material import` into
a project, end with `project check` of that project, since that is what
writing a project's files leads to.
