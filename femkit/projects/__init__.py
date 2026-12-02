"""The one door to a project (projects.md § 6): only this package forms a path in a project,
opens a project's file or writes one; every other package asks it.

Its modules, each the one home of what it names:

- `project`      — a project: its root, its name, its folder, its lock subject, the project file
                   that makes a folder one (`PROJECT_FILE`), and the one place a path inside it is
                   formed (`Project.path`); a global library at the root, the same (`Library`)
- `names`        — the name rule: a part's name is its path inside its kind's folder (§ 3)
- `addresses`    — `<kind>:<name>[:<dotted path>]`, the one grammar naming a part and a value, a
                   folder part's file (`@<file>`), and what femkit makes — a stage, a launch
                   folder, a job (§ 5)
- `layout`       — the layout as data: each part kind's folder, shape, fixed files, schema, rank,
                   library and writer; each folder that holds no part, and what the door forms
                   inside one — a case's file, a stage's folder, a launch folder; the object
                   types; the files an editor keeps; the kind `project list` names (§ 4)
- `schemas`      — the part schemas, registered by the registry at start, never imported; the
                   `schema` key every part's file opens with (`PartFile`) (§ 6)
- `checking`     — the check frame every part kind's check is handed, registered by the registry
                   at start, and the run over a project's parts in the chain's order (§ 6)
- `location`     — the projects root, the projects under it, a project named by its path or by
                   the folder a command runs in (§ 1)
- `door`         — listing and opening a project, each part on its own, a folder part's other
                   files read once, and the global library's parts it names — or one file's text
                   in place of the file's, in memory; a name found, the project's own first, then
                   the library's; a finding at a part's file and key; a part's text; the
                   references between parts; femkit's own outputs read and written, a case's file
                   and the cases written; a stage's folder and a launch folder formed; a file the
                   person wrote saved exactly as typed, never over one changed since it was
                   opened; femkit's shipped parts, and a new library seeded with them; a new
                   folder part a person brings written whole, never over or into one (§§ 2, 3,
                   5–7; materials.md §§ 4, 7)
- `state`        — a part's state, observed by the rules `femkit/data/states/part.toml` declares
                   (§ 8); a project folder's, by `femkit/data/states/project_folder.toml` — `held`
                   while a job runs in it, a demo's past that, else `free` — what may be done to it,
                   what it refuses and what `project demos` does to it (§ 7)
- `placed`       — the one record of a copy femkit placed from its shipped data: a demo's and the
                   global library's seed (§ 7; materials.md § 4)
- `demos`        — femkit's demos in the projects root: a demo's state, by
                   `femkit/data/states/demo.toml`, what replacing one moves aside, placing and
                   replacing (§§ 1, 7)
- `requests`, `operations` — `project new`, which seeds a root's missing library, `project
                   list`, `project demos`, and managing a project: `rename`, `remove` to the trash
                   and `restore`, `archive`, `upload` (§§ 1, 7)

The framework names no part kind: every kind is the layout's (`femkit/data/project/layout.toml`).
"""
