# Validation — information beside your workflow, when you ask for it

**Role:** contract
**Status:** current; what is not built yet is marked so. Nothing of it is
built yet (plan § 4, H)
**Authority:** this contract decides:

- the validation card, `[validation]` in a study: on or off by its key
  `enabled`, off being the workflow bypassing it; or not added at all;
- what a validation is: what it looks at, what it compares, its tools, and
  what it may claim;
- what a notice holds;
- the first validation, `mesh-sizes`.

Other documents decide these, and this contract uses them as they stand:

- the study file and its other tables: [`models.md`](models.md) § 5.1;
- the stage kinds, `validate` among them: how a stage's tool is found,
  what it takes, how many stages a kind makes, the graph, and a stage's
  record and ID: [`workflow.md`](workflow.md) §§ 2.1, 3, 4;
- what `study prep` and `case show` print: [`workflow.md`](workflow.md)
  § 7;
- the jobs, where each tool runs, a job's end and a stage's state:
  [`jobs.md`](jobs.md) §§ 1, 4.2, 5.5;
- the shape of every document a stage is handed or writes, `validated` and
  the notices among them: `femkit/programs/documents.py`
  ([`framework.md`](framework.md) § 5);
- the mesh card and the mesh's own check: [`mesh.md`](mesh.md);
- what a finding is: [ADR 0033](../decisions/0033-a-finding-is-a-fact.md);
- the page's cards and its one stack of notifications:
  [`web.md`](web.md) §§ 7.6, 9.2;
- where this piece sits in femkit's layers and its chain:
  [`framework.md`](framework.md) §§ 6, 7.

## Validation on one page

**What it is for.** femkit is a design tool. You build one engine-neutral
description of a calculation, and femkit translates it to the engine you
choose and runs it. It does not take over the solution. It gives you one
place where every necessary setting is set and seen. Validation is part of
that place: you may ask femkit to report what the tools made from your
settings, so you can see potential issues. You are the one who inspects
and judges the design, and a notice is information and nothing else
([ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)).

**The card** is one table of your study.

| your study | what happens |
|---|---|
| `[validation]` with `enabled = true`, or `enabled` not written | each validation chosen runs beside the stages it looks at, and its notices are shown |
| `[validation]` with `enabled = false` | bypassed: the workflow runs straight past the card, and nothing of it runs. The card stays on the flowchart, saying *off* ([`web.md`](web.md) § 7.6), and your choice is kept |
| no `[validation]` table | you did not add the card: there is none in the workflow, and nothing of it is made, run or drawn |

```toml
# studies/bowtie.toml
[validation]
enabled = true
validations = ["mesh-sizes"]
```

**It never stops anything.** No stage waits for what a validation finds,
takes anything from it, or is held back by it. Your geometry, mesh, solve,
read, translate and observe stages run as they would without the card,
with the same IDs, and your job ends as it would without it.

**Out: notices.** Each says what was looked at, what was measured, what
you asked for there and where you wrote it, and what was read. What the
validation cannot tell is said beside its notices. A notice has no grade
and says nothing of what to do: what to make of it is yours.

> **mesh sizes** · group `gap`: element edges from 0.41 to 0.93 nm, half
> of them below 0.55 nm; asked 0.5 nm at `mesh:fine:sizes.gap`. Read from
> Netgen's mesh as Netgen wrote it.
> *It cannot tell:* the elements' shape, the mesh NGSolve bends from it,
> or what a solve on it gives.

**A validation plugs in** as every piece of femkit does
([`framework.md`](framework.md) § 6): one declaration in
`femkit/data/validations/`, and a row for each of its tools in the run
layer's table. No code reads its name.

## 1. The card — `[validation]` in a study

The card is one table of the study file. It names validations by what they
look at, never an engine or a tool, as the mesh card names no mesher.

| key | holds | default |
|---|---|---|
| `enabled` | whether the validations run: `true`; or `false`, the bypass | `true` |
| `validations` | the validations to run, by name (§ 2) | every validation femkit declares |

Where your card leaves `validations` unwritten, it runs every validation
femkit declares. So when femkit ships a new validation, your study gains
its stage at its next prep, and each of its finished jobs offers a launch
that runs that validation alone, every finished stage kept
([`jobs.md`](jobs.md) § 5.5). A card that lists its validations gains
none.

A name in `validations` that names no validation is a warning at its key,
`no-such-validation`, naming those there are ([`models.md`](models.md)
§ 13). It is a fact of your file
([ADR 0033](../decisions/0033-a-finding-is-a-fact.md) decision 2). It holds
nothing back: the name makes no stage, and prep goes on. It is said
whether the card is on or off. A value of the wrong form, such as
`enabled = "yes"`, is an error at its key, as it is anywhere in your study
file ([`core.md`](core.md) § 2).

The card holds no limit, tolerance or threshold. A validation reports what
it measured beside what you asked, and never says whether that is good
enough. A validation takes no setting of its own. One that would need one
adds it here, under its name, when it is built.

You turn the card on or off by its one key, `enabled`, in your study's
file, in your editor or the page's text editor ([`web.md`](web.md) § 2.2).
femkit never edits it for you.

When you prepare the study for an engine, `study prep` reads the card as
below. Which stages a validation looks at is § 3's, and what prep says,
[`workflow.md`](workflow.md) § 7's.

```mermaid
flowchart TD
    T{"does the study have a [validation] table?"} -- no --> NONE["no card: nothing of it<br/>is made, run or drawn"]
    T -- yes --> ON{"enabled?"}
    ON -->|"false"| OFF["bypassed: no validation stage;<br/>study prep says in one line that the card is off"]
    ON -->|"true, or not written"| EACH["each validation the card chooses"]
    EACH --> L{"does it look at a stage<br/>of the engine's route? (§ 3)"}
    L -- no --> SAID["no stage of it;<br/>study prep says so in one line"]
    L -- yes --> MADE["one validation stage<br/>for each stage it looks at"]
```

The card decides which validation stages prep makes, and nothing else: it
is in no stage's record and in no case's identity.

## 2. A validation — declared as data

Each validation is one file, `femkit/data/validations/<name>.toml`, loaded
with femkit's other declarations
([`definitions.md`](definitions.md) § 2.2). Code reads the declaration, and
never a validation's name. The list is closed. It grows by a new file,
never by a branch in code ([`framework.md`](framework.md) § 1, rule 7).

A validation declares:

- `label`, `about` and `limits`, femkit's words for it: what a person calls
  it, one plain sentence of what it looks at, and one of what it cannot
  tell. They are read from this file wherever its notices are shown, and
  are in no record, so femkit rewording them makes no stage anew;
- `looks_at`: the stage kind it looks at, by its name in `stages.toml`.
  Where an engine's route composes that kind, it also names the route it
  looks along: `geometry`, the route to a mesh from the geometry
  ([`definitions.md`](definitions.md) § 4). A validation that compares the
  mesh card's values looks along that route alone. On the route from a
  mesh your script writes, nothing honours the card
  ([`workflow.md`](workflow.md) § 2.3), so a comparison with it there
  would claim what nobody asked;
- `compares`: the values of the stage it looks at that it compares with
  what that stage made, by their names in that stage's documents: the mesh
  card's `size` and `sizes`;
- its **tools**, `[tools.<name>]`: one for each artifact type it reads
  that differs between routes, such as Gmsh's mesh and Netgen's. Each is
  declared as every tool is ([`definitions.md`](definitions.md) § 1): what
  it `reads`, each a role and an artifact type
  ([`workflow.md`](workflow.md) § 2.2); what it `writes`, its notices,
  `validation/notices`; its `program` with its `arguments`, an entry of
  femkit's table of its programs by its path under
  `femkit/programs/validations/` ([`jobs.md`](jobs.md) § 1.1); and its
  `check`, the generic check of declared outputs. A tool is named by its
  validation's name and its own;
- its own data, where it needs any, in its own file and nowhere else, each
  value with where it was read from.

Where each of its tools runs is a row of the run layer's one table, under
`[validations.<name>]`: the family whose library reads that tool's files.
Its stage runs in the environment of that family its job uses, as every
stage does: in a case's job whose solve asks for GPUs, the tool reading
Netgen's mesh runs in `ngsolve-cuda` ([`jobs.md`](jobs.md) § 1.3).

## 3. Its stage — beside the stage it looks at

A validation's stage is a stage of the kind `validate`, and every rule of
a stage holds for it. [`workflow.md`](workflow.md) § 2.1 says how its tool
is found, what it takes and how many stages the kind makes; § 3 says where
the graph draws it, and § 4 what its record holds.
[`jobs.md`](jobs.md) §§ 1.2 and 1.3 say which job holds it, where it runs
and what it asks. In short:

- **Where.** There is one for each validation the card chooses and each
  stage of the kind it looks at, along the route it looks along, where one
  of its tools finds a file for each of its roles there. Its tool is that
  one.
- **What it takes.** Each file its tool reads comes from the stage it
  looks at, or, for a type that stage does not write, from the run that
  wrote it, found back along what that stage's run took. So it runs only
  once the stage it looks at has finished, and it reads the files that
  stage's run made and those of the runs it took from.
- **Its record.** By the one rule: its kind, the stages it takes from, its
  tool with the formats that tool reads and writes, its engine, and its
  one document, `validated`: each value it compares, with its unit and
  where you wrote it. Never femkit's words or programs. So it is made anew
  when a stage it takes from is, or when what it compares or its tool's
  formats change.
- **Its job.** It lies in its case's job, with the stage it looks at,
  right after the last stage of the phase that holds that stage
  ([`workflow.md`](workflow.md) § 2.1 draws it). `mesh-sizes`' stage runs
  after the mesh and its conversion, and before the solve. So its notices
  are there while the solve runs, and you may stop the job yourself
  (`job cancel`, [`jobs.md`](jobs.md) § 5.4). The solve waits only for the
  time the validation takes to run, never for what it finds.

## 4. Nothing depends on it

No stage takes anything from a validation's stage. So:

- it is in no other stage's record. Turning the card on or off, or
  changing its validations, makes no case and no other stage anew;
- a validation's stage that fails, or does not run, leaves no other stage
  out and holds nothing back;
- it counts for no job's end, since its notices are information alone
  (the run layer's table, [`jobs.md`](jobs.md) § 1.3, `job_end`). Where
  every other stage of its job finished and it failed, the job still ends
  with its closing step, and its next launch runs that validation alone;
  where it has not run yet, as when you turn the card on after the job
  finished and prepare the study again, the job offers that launch
  ([`jobs.md`](jobs.md) § 5.5);
- its time is counted: a validation's stage adds its table's wall to its
  job's, so it never shortens the time the solve has
  ([`jobs.md`](jobs.md) § 1.2).

It does take from the stage it looks at. So where that stage is held back,
or blocked, a validation's stage reads `blocked`, as every stage that
takes from such a stage does, and does not run in that engine
([`workflow.md`](workflow.md) § 6; [`jobs.md`](jobs.md) § 5.5). It is
never held back itself: held back is the engine's alone.

When you turn the card off after its stages ran, their folders are listed
with every stage folder no current case uses, and stay, as those do
([`workflow.md`](workflow.md) § 4).

## 5. A notice

A notice is information. It is never a finding, a refusal or a state. It
has no grade, no "error", "warning" or "pass", and it says nothing of what
to do. It states what was measured beside what you asked, and stops. What
to make of it is yours.

| field | holds |
|---|---|
| `validation` | the validation's name |
| `about` | what it is about, in your names: a group, a piece two groups share, the whole mesh |
| `measured` | what was measured, each value with its unit |
| `asked` | what you asked for there, with its unit and where you wrote it (`mesh:fine:sizes.gap`), where there is one |
| `basis` | what was read: each file, by its role, and the run it lies in |
| `sentence` | what it says, its template and its values kept apart ([`core.md`](core.md) § 12) |

The notices have one shape, in `femkit/programs/documents.py`, the home of
every stage document's shape, and one reader reads them for every view
([`framework.md`](framework.md) § 5). A validation writes at least one
notice each time it runs, so you know it ran and what it looked at.

## 6. Where you see them

- **`case show`** lists a validation's stage as it lists every stage, with
  every notice of its newest run, or its state where it has none
  ([`workflow.md`](workflow.md) § 7).
- **The page.** The workflow graph draws a validation's stage as every
  stage is drawn, with its kind's icon: after the stage it looks at, a
  wire from each stage it takes from, and none leaving it
  ([`workflow.md`](workflow.md) § 3; [`web.md`](web.md) § 7.6). Its card
  holds every notice of its newest run, each drawn whole and none
  dropped, beside the validation's `limits`. When the page, reading a
  study's runs again, finds a validation's stage newly finished, its one
  stack of notifications says so, once for that stage, and its entry
  opens its card ([`web.md`](web.md) § 9.2). The flowchart draws the card
  as a small card of its own beside its study, saying *on* or *off*, and
  its `validations` where you wrote them ([`web.md`](web.md) § 7.6).
- **`study prep`** lists the validations' stages with every stage it
  makes. It says in one line where the card is off, and where a chosen
  validation looks at no stage of the engine's route
  ([`workflow.md`](workflow.md) § 7).

A notice is never among `project check`'s findings, and it never changes
what a command exits with.

## 7. The first validation — `mesh-sizes`

It reports what the mesh made beside the sizes you asked, and where two
sizes meet
([ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)
decision 6).

- **It looks at** the mesh stage, along the route to a mesh from the
  geometry. **It compares** the card's `size` and `sizes`.
- **It reads** the mesh as its mesher wrote it, and the built geometry's
  groups, `geometry/groups`: each group's dimension and its pieces. It has
  two tools. One reads Gmsh's `mesh/msh-2.2` and `geometry/groups`, in
  `gmsh`. The other reads Netgen's `mesh/netgen-vol`, its report,
  `mesh/report`, the one home of each group's regions in it
  ([`workflow.md`](workflow.md) § 2.2), and `geometry/groups`, in
  `ngsolve`. Neither reads the region map, `mesh/regions`: a group's
  dimension is the geometry's, and its elements are the mesh's.
- **What it measures**, the same in both tools:
  - an element's **edges** are the sides of its shape, each the straight
    line between two of its corner nodes: a segment has one, a triangle
    three, a quadrilateral four, a tetrahedron six, a pyramid eight, a
    prism nine and a hexahedron twelve. A node that a second-order element
    adds is no corner. An edge is counted once, by the two nodes it joins,
    however many of the measured elements share it;
  - a group's elements are those of its dimension
    ([`geometry.md`](geometry.md) § 3) that the mesh holds for it: under
    its name in Gmsh's mesh, and in each of its regions in Netgen's, where
    a piece two groups share is a region of its own ([`mesh.md`](mesh.md)
    §§ 2, 3). They are volume elements at dimension 3, surface elements
    at 2 and segments at 1. A point group, at 0, is measured by the edges
    that meet at its nodes. So in a 2-D frame a body's triangles are
    measured, and a face's segments; in 3-D, a body's tetrahedra, a face's
    triangles and an edge's segments;
  - the whole mesh is every element its file holds;
  - of a set of edges it says three lengths: the shortest, the longest,
    and the length half of them stay below, their median: the middle one,
    or, of an even count, the mean of the two in the middle;
  - each length is in the frame's unit: the unit the mesh is in, since
    nothing rescales it ([`mesh.md`](mesh.md)), and the unit its mesh
    stage is handed the card's sizes in (`recipe`,
    `femkit/programs/documents.py`). How they show is
    [`models.md`](models.md) § 3's ("Shown to a person").
- **It says:**
  - for each group with a size: its edges' three lengths, beside the size
    asked there;
  - for the whole mesh: the same three lengths, beside the card's `size`;
  - for each piece two sized groups share with different sizes: the
    groups and their sizes, and that by the card's rule the smaller is
    asked there ([`mesh.md`](mesh.md) § 1);
  - for each group asking a size larger than the card's `size`: that
    `size` is the largest element anywhere, so the group's own size does
    not apply.
- **It cannot tell** the elements' shape, the mesh NGSolve bends from
  Netgen's at order 2 and above, the mesh ElmerGrid converts to, or what a
  solve on it gives: it measures the mesh as its mesher wrote it, by its
  straight edges, before any conversion and before the engine reads it.

## 8. What validation never does

- It never stops, holds back, refuses or fails anything but its own stage.
- It never grades, never says what to do, and holds no limit.
- It never repairs or changes a file, a mesh or a setting.
- It never claims what it did not measure: not a solve's accuracy, not
  what an engine does with the mesh, and not a comparison with a card
  that nothing honoured.
- It never runs unless your study's card asks for it.

The validations still to come are plan § 4, H's.

## 9. Where each piece lives

| piece | where |
|---|---|
| the card's schema | the study's model, `[validation]` ([`models.md`](models.md) § 5.1) |
| the card on the flowchart | the layout's object type `validation` ([`projects.md`](projects.md) § 4), drawn as a card of its own (`canvas.cards`, [`web.md`](web.md) § 8.1); its words *on* and *off*, `stages.toml`'s `[shown]` ([`web.md`](web.md) § 7.6) |
| each validation's declaration | `femkit/data/validations/<name>.toml` |
| the `validate` kind | `femkit/data/stages.toml` ([`workflow.md`](workflow.md) § 2.1) |
| where each tool runs; the kind's resources, its wall, and that it counts for no job's end | `femkit/data/jobs/tools.toml` ([`jobs.md`](jobs.md) § 1.3) |
| the tools' programs | `femkit/programs/validations/`, each an entry of `programs.toml` |
| the shape of `validated` and of the notices, and their one reader | `femkit/programs/documents.py` |
| the notices' artifact type | `femkit/data/artifacts.toml`: `validation/notices`, `notices.json` ([`workflow.md`](workflow.md) § 2.2) |
| the kind's icon, and the colour of the files' category `validation` | `femkit/data/web/page.toml` ([`web.md`](web.md) § 8.1) |
| the entry for a validation's stage, of the tone `info` | the page's one stack, `Notifications` ([`web.md`](web.md) § 9.2) |

The new folders get their rows in [`framework.md`](framework.md) § 1's map
when they are built, since the map names only what is there.
