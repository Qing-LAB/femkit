# Validation — information beside your workflow, when you ask for it

**Role:** contract
**Status:** current; what is not built yet is marked so. Nothing of it is
built yet (plan § 4, H)
**Authority:** this contract decides:

- the validation card, `[validation]` in a study: on; off, which is the
  workflow bypassing it; or not added at all;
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
place where every necessary setting is set and seen (the person,
2026-12-22: "we are not overtaking the solution, but providing the correct
facility to unify and expose necessary setup/parameters"). Validation is
part of that facility: you may ask femkit to report what the tools made
from your settings, so you can see potential issues. You are an
experienced scientist, and the one who inspects and judges the design. A
notice is information and nothing else (the person, 2026-12-22: "we treat
user as experienced scientist, and the results are only for information";
"user is the ultimate inspector and reviewer of the design").

**The card** is one table of your study.

| your study | what happens |
|---|---|
| `[validation]` with `on = true` | each validation chosen runs beside the stages it looks at, and its notices are shown |
| `[validation]` with `on = false` | bypassed: the workflow runs straight past the card, and nothing of it runs. The card says *off*, and your choice is kept (the person, 2026-12-22: "off = bypass") |
| no `[validation]` table | you did not add the card: there is none in the workflow, and nothing of it is made, run or drawn |

```toml
# studies/bowtie.toml
[validation]
on = true
validations = ["mesh-sizes"]
```

**It never stops anything.** No stage waits for what a validation finds,
takes anything from it, or is held back by it. Your geometry, mesh, solve,
read and observe run as they would without the card, with the same IDs,
and your job ends as it would without it (the person, 2026-12-22:
"inserted into the workflow which does not stop the run but only give user
valid information as notifications").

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
| `on` | whether the validations run: `true`; or `false`, the bypass | `true` |
| `validations` | the validations to run, by name (§ 2) | every validation femkit declares |

A name in `validations` that names no validation is a warning at its key,
`no-such-validation`, naming those there are ([`models.md`](models.md)
§ 13). It is a fact of your file
([ADR 0033](../decisions/0033-a-finding-is-a-fact.md) decision 2). It holds
nothing back: the name makes no stage, and prep goes on. It is said
whether the card is on or off. A value of the wrong form, such as
`on = "yes"`, is an error at its key, as it is anywhere in your study file
([`core.md`](core.md) § 2).

The card holds no limit, tolerance or threshold. A validation reports what
it measured beside what you asked, and never says whether that is good
enough. A validation takes no setting of its own. One that would need one
adds it here, under its name, when it is built.

You turn the card on or off by its one key, in your study's file, in your
editor or the page's text editor ([`web.md`](web.md) § 2.2). femkit never
edits it for you.

When you prepare the study for an engine, `study prep` makes one stage for
each validation chosen and each stage it looks at on that engine's route
(§ 3). A chosen validation that looks at no stage there makes none, and
prep says so ([`workflow.md`](workflow.md) § 7). The card decides which
validation stages prep makes, and nothing else: it is in no stage's record
and in no case's identity.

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
`[validations.<name>]`: the family whose library reads that tool's files
([`jobs.md`](jobs.md) § 1.3).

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
  wrote it, found back along what that stage's run took. So it runs only once
  the stage it looks at has finished, and it reads the files that stage's
  run made and those of the runs it took from.
- **Its record.** By the one rule: its kind, the stages it takes from, its
  tool with the formats that tool reads and writes, its engine, and its
  one document, `validated`: each value it compares, with its unit and
  where you wrote it. Never femkit's words or programs. So it is made anew
  when a stage it takes from is, or when what it compares or its tool's
  formats change.
- **Its job.** It lies in its case's job, with the stage it looks at. It
  runs after the mesh and its conversion, and before the solve. So its
  notices are there while the solve runs, and you may stop the job
  yourself (`job cancel`, [`jobs.md`](jobs.md) § 5.4). The solve waits
  only for the time the validation takes to run, never for what it
  finds.

## 4. Nothing depends on it

No stage takes anything from a validation's stage. So:

- it is in no other stage's record. Turning the card on or off, or
  changing its validations, makes no case and no other stage anew;
- a validation's stage that fails, or does not run, leaves no other stage
  out and holds nothing back;
- it counts for no job's end, since its notices are information alone
  (the run layer's table, [`jobs.md`](jobs.md) § 1.3, `job_end`): where
  it fails, its job still ends with its closing step, and the job's next
  launch runs that validation alone; where it has not run yet, as when you
  turn the card on after the job finished, the job offers that launch
  ([`jobs.md`](jobs.md) § 5.5);
- its time is counted: a validation's stage adds its table's wall to its
  job's, so it never shortens the time the solve has
  ([`jobs.md`](jobs.md) § 1.2).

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
- **The page.** The workflow graph draws a validation's stage as a card
  beside the stage it looks at, as every stage is drawn, with its kind's
  icon ([`web.md`](web.md) § 7.6). Its card holds every notice of its
  newest run, each drawn whole and none dropped, beside the validation's
  `limits`. When the page, reading a study's runs again, finds a
  validation's stage newly finished, its one stack of notifications says
  so, once for that stage, and its entry opens its card ([`web.md`](web.md) § 9.2). The flowchart draws the card
  as a small card of its own beside its study, saying on or off, and its
  validations ([`web.md`](web.md) § 7.6).
- **`study prep`** lists the validations' stages with every stage it
  makes. It says in one line where the card is off, and where a chosen
  validation looks at no stage of the engine's route
  ([`workflow.md`](workflow.md) § 7).

A notice is never among `project check`'s findings, and it never changes
what a command exits with.

## 7. The first validation — `mesh-sizes`

It reports what the mesh layer's clean-up took out, now as a report you
ask for ([ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)).

- **It looks at** the mesh stage, along the route to a mesh from the
  geometry. **It compares** the card's `size` and `sizes`.
- **It reads** the mesh as its mesher wrote it; its region map,
  `mesh/regions`; and the built geometry's groups, `geometry/groups`, each
  group's pieces. It has two tools: one reads Gmsh's `mesh/msh-2.2`, in
  `gmsh`; the other reads Netgen's `mesh/netgen-vol`, in `ngsolve`.
- **It says:**
  - for each group with a size: the shortest and the longest edge of its
    elements, and the length half of them stay below, beside the size
    asked there. A body's volume elements are measured, a face's surface
    elements, an edge's segments, and at a point group the edges that
    meet there;
  - for the whole mesh: the same three lengths, beside the card's `size`;
  - for each piece two sized groups share with different sizes: the
    groups and their sizes, and that by the card's rule the smaller is
    asked there ([`mesh.md`](mesh.md) § 1);
  - for each group asking a size larger than the card's `size`: that
    `size` is the largest element anywhere, so the group's own size does
    not apply.
- **It cannot tell** the elements' shape, the mesh NGSolve bends from
  Netgen's at order 2 and above, the mesh ElmerGrid converts to, or what a
  solve on it gives. It measures straight edges between corner nodes,
  before any conversion and before the engine reads the mesh.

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
| the card on the flowchart | the layout's object type `validation` ([`projects.md`](projects.md) § 4), drawn as a card of its own (`canvas.cards`, [`web.md`](web.md) § 8.1) |
| each validation's declaration | `femkit/data/validations/<name>.toml` |
| the `validate` kind | `femkit/data/stages.toml` ([`workflow.md`](workflow.md) § 2.1) |
| where each tool runs; the kind's resources, its wall, and that it counts for no job's end | `femkit/data/jobs/tools.toml` ([`jobs.md`](jobs.md) § 1.3) |
| the tools' programs | `femkit/programs/validations/`, each an entry of `programs.toml` |
| the shape of `validated` and of the notices, and their one reader | `femkit/programs/documents.py` |
| the notices' artifact type | `femkit/data/artifacts.toml`: `validation/notices`, `notices.json` |
| the kind's icon, the category's colour and the stack's tone | `femkit/data/web/page.toml` ([`web.md`](web.md) §§ 8.1, 9.2) |

The new folders get their rows in [`framework.md`](framework.md) § 1's map
when they are built, since the map names only what is there.
