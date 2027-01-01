# Validation — information beside your workflow, when you ask for it

**Role:** contract
**Status:** current; what is not built yet is marked so. Nothing of it is
built yet (plan § 4, H)
**Authority:** validation: what the tools made from your settings,
reported when your study asks for it, for you to judge. You are the one
who inspects the design, and femkit never judges it for you
([ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)).
This contract decides:

- the validation card, `[validation]` in a study, its keys, and its three
  cases (§ 1);
- what a validation is: what it looks at, what it compares, its tools, and
  what it may claim;
- that nothing takes from a validation's stage;
- what a notice holds, and where notices are shown;
- the first validation, `mesh-sizes`.

Other documents decide these:

- the study file and its other tables: [`models.md`](models.md) § 5.1;
- the stage kinds, `validate` among them: how a stage's tool is found,
  what it takes, how many stages a kind makes and where they lie:
  [`workflow.md`](workflow.md) § 2.1;
- the artifact types, `validation/notices` among them:
  [`workflow.md`](workflow.md) § 2.2;
- a study's graph: [`workflow.md`](workflow.md) § 3;
- a stage's record and its ID: [`workflow.md`](workflow.md) § 4;
- a stage held back, and one blocked: [`workflow.md`](workflow.md) § 6;
- what `study prep` and `case show` print: [`workflow.md`](workflow.md)
  § 7;
- a study's jobs, the run layer's table with its `job_end`, a job's end,
  and a stage's and a job's state: [`jobs.md`](jobs.md) §§ 1.2, 1.3, 4.2,
  5.5;
- a tool's one declaration, and how femkit's declarations load:
  [`definitions.md`](definitions.md) §§ 1, 2.2;
- the shape of every document a stage is handed or writes, `validated` and
  the notices among them: `femkit/programs/documents.py`
  ([`framework.md`](framework.md) § 5);
- the mesh card, and its rule where two sizes meet:
  [`mesh.md`](mesh.md) § 1;
- the mesh's check and the mesh's report: [`mesh.md`](mesh.md) §§ 2, 3.1;
- a group's dimension, and the groups of a built geometry:
  [`geometry.md`](geometry.md) §§ 3, 5;
- a unit shown to a person: [`models.md`](models.md) § 3.6;
- the warning `no-such-validation`: [`models.md`](models.md) § 13.2;
- a sentence's template and values: [`core.md`](core.md) § 12;
- what a finding is: [ADR 0033](../decisions/0033-a-finding-is-a-fact.md);
- the page's cards, its icons and colours, and its one stack of
  notifications: [`web.md`](web.md) §§ 7.6, 8.1, 9.2;
- the layout's object types: [`projects.md`](projects.md) § 4;
- what adding a validation takes, and where validation stands in femkit's
  chain: [`framework.md`](framework.md) §§ 6, 7.

## The short version

| rule | § |
|---|---|
| **The validation card** is one table of your study, `[validation]`, which you add or leave out. | 1 |
| **You turn the card on or off** by its one key, `enabled`, in your study's file, and femkit never edits it for you. | 1 |
| **Off is the workflow bypassing the card**: nothing of it runs, and the flowchart shows it *off*. | 1 |
| **A card you do not add** puts nothing in the workflow: nothing of it is made, run or drawn. | 1 |
| The card names validations by what they look at, never an engine or a tool. | 1 |
| A card that leaves `validations` unwritten runs every validation femkit declares. | 1 |
| The card holds no limit, tolerance or threshold. | 1 |
| **The card decides which validation stages prep makes, and nothing else**: it is in no stage's record and in no case's identity. | 1 |
| **A validation is declared as data**, one file in `femkit/data/validations/`, and code reads that file, never the validation's name. | 2 |
| A validation declares what it looks at, what it compares, femkit's words for it, and its **tools**, one for each artifact type it reads that differs between routes. | 2 |
| Each of its tools runs where the run layer's table places it: in the family whose library reads the tool's files. | 2 |
| A validation that compares the mesh card's values looks along the route from the geometry alone, since nothing honours the card on the route from your script's own mesh. | 2 |
| **A validation's stage**, of the kind `validate`, is made for each stage it looks at along the route it looks along, where one of its tools finds a file for each of its roles, and runs once that stage has finished. | 3 |
| It lies in its case's job, right after the last stage of the phase that holds the stage it looks at. | 3 |
| `mesh-sizes`' stage runs before the solve, which waits only for the time it takes to run, never for what it finds. | 3 |
| **Nothing depends on it**: no stage takes from it, so turning the card on or off, or changing its validations, makes no case and no other stage anew. | 4 |
| A validation's stage that fails, or does not run, leaves no other stage out and holds nothing back. | 4 |
| It counts for no job's end, since its notices are information alone. | 4 |
| Where the stage it looks at is held back or blocked, it reads `blocked`, and it is never held back itself. | 4 |
| **A notice is information**: what was looked at, what was measured beside what you asked and where you wrote it, and what was read. | 5 |
| A notice has no grade and says nothing of what to do, and it is never a finding, a refusal or a state. | 5 |
| What a validation cannot tell is said beside its notices. | 5 |
| A validation writes at least one notice each time it runs. | 5 |
| **Notices are shown** in `case show` and on the validation stage's card on the page, and the page's one stack says once that such a stage finished. | 6 |
| A notice is never among `project check`'s findings, and never changes what a command exits with. | 6 |
| **`mesh-sizes`**, the first validation, reports the lengths of the mesh's element edges beside the sizes you asked, and where two sizes meet. | 7 |
| `mesh-sizes` measures the mesh as its mesher wrote it, by its straight edges, so it cannot tell the elements' shape, the mesh an engine's route converts it to or NGSolve bends from it, or what a solve on it gives. | 7 |
| **Validation never** stops, grades, repairs or claims what it did not measure, and never runs unless your study's card asks for it. | 8 |

## 1. The card — `[validation]` in a study

The card is one table of the study file
([ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)
decision 1). It names validations by what they look at, never an engine or
a tool, as the mesh card names no mesher.

| your study | what happens |
|---|---|
| `[validation]` with `enabled = true`, or `enabled` not written | The card is on: each validation it chooses runs beside the stages it looks at. |
| `[validation]` with `enabled = false` | The card is off: the workflow bypasses it, and nothing of it runs. |
| no `[validation]` table | There is no card: nothing of it is made, run or drawn. |

Where the card is on, each validation's notices are shown (§ 6). Where it
is off, the card stays on the flowchart, saying *off*
([`web.md`](web.md) § 7.6), and your `[validation]` stays as you wrote
it.

```toml
# studies/bowtie.toml
[validation]
enabled = true
validations = ["mesh-sizes"]
```

| key | holds | default |
|---|---|---|
| `enabled` | Whether the card is on, `true` or `false`. | `true` |
| `validations` | The validations to run, by name (§ 2). | every validation femkit declares |

Where your card leaves `validations` unwritten, it runs every validation
femkit declares. So when femkit ships a new validation, your study gains
its stage at its next prep, and each of its finished jobs offers a launch
that runs that validation alone, every finished stage kept
([`jobs.md`](jobs.md) § 5.5). A card that lists its validations gains
none.

A name in `validations` that names no validation is the warning
`no-such-validation` ([`models.md`](models.md) § 13.2), a fact of your
file ([ADR 0033](../decisions/0033-a-finding-is-a-fact.md) decision 2).
It makes no stage and holds nothing back, so prep goes on. It is said
whether the card is on or off. A value of the wrong form, such as
`enabled = "yes"`, is an error at its key, as it is anywhere in your study
file ([`core.md`](core.md) § 2).

The card holds no limit, tolerance or threshold, since a validation never
says whether what it measured is good enough (§ 5). A validation's own
setting, where it needs one, is a key of this card, under the validation's
name. `mesh-sizes` needs none.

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
with femkit's other declarations ([`definitions.md`](definitions.md) § 2.2;
[ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)
decision 5). The list is closed: it grows by a new file, never by a branch
in code. Code reads each declaration, never a validation's name
([`framework.md`](framework.md) § 1, rule 7).

A validation declares:

- **`label`, `about` and `limits`**, femkit's words for it:
  - `label`, what a person calls it;
  - `about`, one plain sentence of what it looks at;
  - `limits`, one sentence of what it cannot tell.

  They are read from this file wherever its notices are shown. They are in
  no stage's record ([`workflow.md`](workflow.md) § 4), so femkit
  rewording them makes no stage anew.
- **`looks_at`**, the stage kind it looks at, by its name in
  `stages.toml`.
  - Where an engine's route composes that kind, it also names the route it
    looks along: `geometry`, the route to a mesh from the geometry
    ([`definitions.md`](definitions.md) § 4).
  - A validation that compares the mesh card's values looks along that
    route alone. On the route from a mesh your script writes, nothing
    honours the card ([`workflow.md`](workflow.md) § 2.3). So a comparison
    with it there would claim what nobody asked.
- **`compares`**, the values of the stage it looks at that it compares
  with what that stage made. Each is named by its name in that stage's
  documents, such as the mesh card's `size` and `sizes`.
- **Its tools**, `[tools.<name>]`: one for each artifact type it reads
  that differs between routes, such as Gmsh's mesh and Netgen's. A tool is
  named by its validation's name and its own. Each is declared as every
  tool is ([`definitions.md`](definitions.md) § 1):
  - `reads`, each a role and an artifact type
    ([`workflow.md`](workflow.md) § 2.2);
  - `writes`, its notices, `validation/notices`;
  - `program`, with its `arguments`: an entry of femkit's table of its
    programs, by its path under `femkit/programs/validations/`
    ([`jobs.md`](jobs.md) § 1.1);
  - `check`, the generic check of declared outputs.
- **Its own data**, where it needs any, in its own file and nowhere else.
  Each value states where it was read from.

Loading holds a validation to every tool's checks, and to the checks
[`definitions.md`](definitions.md) § 2.2 gives a validation.

A validation plugs in as every piece of femkit does: its declaration, and
a row for each of its tools in the run layer's one table
([`framework.md`](framework.md) § 6). Each row, under
`[validations.<name>]`, is where that tool runs: the family whose library
reads the tool's files. Its stage runs in the environment of that family
its job uses, as every stage does: in a case's job whose solve asks for
GPUs, the tool reading Netgen's mesh runs in `ngsolve-cuda`
([`jobs.md`](jobs.md) § 1.3).

## 3. Its stage — beside the stage it looks at

A validation's stage is a stage of the kind `validate`, and every rule of
a stage holds for it
([ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)
decision 2). Where the graph draws it is [`workflow.md`](workflow.md)
§ 3's. Which job holds it, where it runs and what it asks are
[`jobs.md`](jobs.md) §§ 1.2 and 1.3's. For a validation's stage, the
rules of a stage come to these:

- **How many.** There is one for each validation the card chooses and each
  stage of the kind it looks at, along the route it looks along, where one
  of the validation's tools finds a file for each of the tool's roles
  there. That tool is the stage's ([`workflow.md`](workflow.md) § 2.1).
- **What it takes.** It takes each file its tool reads from the stage it
  looks at, or from a run that stage's run took from, so it runs once that
  stage has finished ([`workflow.md`](workflow.md) § 2.1, *Where each
  input comes from*).
- **Its record** follows the one rule of every stage's record
  ([`workflow.md`](workflow.md) § 4). Its one document, `validated`, holds
  each value it compares, with its unit and where you wrote it.
- **Its job.** It lies in its case's job, with the stage it looks at,
  right after the last stage of the phase that holds that stage
  ([`workflow.md`](workflow.md) § 2.1, with a diagram of such a job).

  `mesh-sizes`' stage runs after the mesh and its conversion, and before
  the solve. So its notices are there while the solve runs, and you may
  stop the job yourself (`job cancel`, [`jobs.md`](jobs.md) § 5.4). The
  solve waits only for the time the validation takes to run, never for
  what it finds.

## 4. Nothing depends on it

No stage takes anything from a validation's stage
([ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)
decision 3). So:

- **It is in no other stage's record.** Turning the card on or off, or
  changing its validations, makes no case and no other stage anew. Your
  other stages keep their IDs.
- **It leaves nothing out.** A validation's stage that fails, or does not
  run, leaves no other stage out and holds nothing back.
- **It counts for no job's end**, since its notices are information alone.
  The run layer's table says so of its kind, `job_end`
  ([`jobs.md`](jobs.md) § 1.3). Where every other stage of your job
  finished and the validation failed, the job still ends with its closing
  step, and a launch of it runs that validation alone. Where the
  validation has not run, as when you turn the card on after the job
  finished and prepare the study again, the job offers a launch, which
  runs it alone and keeps every finished stage
  ([`jobs.md`](jobs.md) § 5.5).
- **Its time is counted.** Its wall is added to its job's, so it never
  shortens the time the solve has ([`jobs.md`](jobs.md) § 1.3).

It does take from the stage it looks at. So where that stage is held back
or blocked, a validation's stage reads `blocked`, as every stage that
takes from such a stage does, and does not run in that engine
([`workflow.md`](workflow.md) § 6). It is never held back itself: held
back is the engine's alone.

When you turn the card off after its stages ran, their folders are listed
among the stage folders no current case uses, and stay, as those do
([`workflow.md`](workflow.md) § 4).

## 5. A notice

A notice is information
([ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)
decision 4). It is never a finding, a refusal or a state. It has no grade,
no "error", "warning" or "pass", and it says nothing of what to do. It
states what was measured beside what you asked, and stops. What to make of
it is yours.

| field | holds |
|---|---|
| `validation` | The validation's name. |
| `subject` | What it is about, in your names. |
| `measured` | What was measured, each value with its unit. |
| `asked` | What you asked for there, where there is one. |
| `basis` | What was read. |
| `sentence` | What it says. |

- `subject` names a group, a piece two groups share, or the whole mesh.
- `asked` holds the value with its unit, and where you wrote it, by its
  address, such as `mesh:fine:sizes.gap`.
- `basis` names each file by its role, and the run it lies in.
- `sentence` keeps its template and its values apart
  ([`core.md`](core.md) § 12).

What its validation cannot tell, its `limits` (§ 2), is said beside its
notices.

The notices have one shape, in `femkit/programs/documents.py`, the home of
every stage document's shape, and one reader reads them for every view
([`framework.md`](framework.md) § 5). A validation writes at least one
notice each time it runs, so you know it ran and what it looked at.

A notice of `mesh-sizes` (§ 7) on Netgen's mesh, with its `limits` beside
it, reads so:

> **mesh sizes** · group `gap`: element edges from 0.41 to 0.93 nm, half
> of them below 0.55 nm; asked 0.5 nm at `mesh:fine:sizes.gap`. Read from
> Netgen's mesh as Netgen wrote it.
> *It cannot tell:* the elements' shape, the mesh NGSolve bends from
> Netgen's at order 2 and above, the mesh ElmerGrid converts to, or what a
> solve on it gives.

## 6. Where you see them

You see a validation's stage and its notices in these places:

- **`case show`** lists it as it lists every stage, with every notice of
  its newest run, or its state where it has none
  ([`workflow.md`](workflow.md) § 7).
- **`study prep`** lists the validations' stages with every stage it
  makes. It says in one line where the card is off, and where a chosen
  validation looks at no stage of the engine's route
  ([`workflow.md`](workflow.md) § 7).
- **The page's workflow graph** draws it as every stage is drawn, after
  the stage it looks at, wired from each stage it takes from and to none
  ([`workflow.md`](workflow.md) § 3). Its card holds every notice of its
  newest run, each drawn whole and none dropped, beside its validation's
  `limits` ([`web.md`](web.md) § 7.6).
- **The page's one stack of notifications** says once, for each
  validation's stage it finds newly finished, that it finished, and its
  entry opens the stage's card ([`web.md`](web.md) § 9.2).

The flowchart draws your validation card as a small card of its own beside
its study, saying *on* or *off*, and its `validations` where you wrote
them ([`web.md`](web.md) § 7.6).

A notice is never among `project check`'s findings, and it never changes
what a command exits with.

## 7. The first validation — `mesh-sizes`

`mesh-sizes` reports what the mesh made beside the sizes you asked, and
where two sizes meet
([ADR 0038](../decisions/0038-validation-is-information-you-ask-for.md)
decision 6).

- **It looks at** the mesh stage, along the route to a mesh from the
  geometry. **It compares** the card's `size` and `sizes`.
- **It reads** the mesh as its mesher wrote it, and the built geometry's
  groups, `geometry/groups`: each group's dimension and its pieces
  ([`geometry.md`](geometry.md) § 5). It has two tools:
  - one reads Gmsh's `mesh/msh-2.2` and `geometry/groups`, in `gmsh`;
  - the other reads Netgen's `mesh/netgen-vol`, its report, `mesh/report`,
    the one home of each group's regions in it ([`mesh.md`](mesh.md)
    § 3.1), and `geometry/groups`, in `ngsolve`.

  Neither reads the region map, `mesh/regions`: a group's dimension is the
  geometry's, and its elements are the mesh's.
- **What it measures** is the same in both tools:
  - **An element's edges** are the sides of its shape, each the straight
    line between two of its corner nodes. A node that a second-order
    element adds is no corner. An element has these edges:
    - a segment, one;
    - a triangle, three;
    - a quadrilateral, four;
    - a tetrahedron, six;
    - a pyramid, eight;
    - a prism, nine;
    - a hexahedron, twelve.

    An edge is counted once, by the two nodes it joins, however many of
    the measured elements share it.
  - **A group's elements** are those of its dimension
    ([`geometry.md`](geometry.md) § 3) that the mesh holds for it: under
    its name in Gmsh's mesh, and in each of its regions in Netgen's, where
    a piece two groups share is a region of its own ([`mesh.md`](mesh.md)
    §§ 2, 3.4). By its dimension, a group is measured by these:
    - at 3, its volume elements;
    - at 2, its surface elements;
    - at 1, its segments;
    - at 0, a point group, the edges that meet at its nodes.

    So in a 2-D frame a body's triangles are measured, and a face's
    segments. In 3-D, a body's tetrahedra are measured, a face's triangles
    and an edge's segments.
  - **The whole mesh** is every element its file holds.
  - **Of a set of edges it says three lengths:**
    - the shortest;
    - the longest;
    - the length half of them stay below, their median: the middle one,
      or, of an even count, the mean of the two in the middle.
  - **Each length is in the frame's unit.** That is the unit the mesh is
    in, since nothing rescales it ([`mesh.md`](mesh.md) § 3), and the unit
    its mesh stage is handed the card's sizes in (`recipe`,
    `femkit/programs/documents.py`). How they show is
    [`models.md`](models.md) § 3.6's ("Shown to a person").
- **It says:**
  - for each group with a size: its edges' three lengths, beside the size
    asked there;
  - for the whole mesh: the same three lengths, beside the card's `size`;
  - for each piece two sized groups share with different sizes: the groups
    and their sizes, and that by the card's rule the smaller is asked
    there ([`mesh.md`](mesh.md) § 1);
  - for each group asking a size larger than the card's `size`: that
    `size` is the largest element anywhere, so the group's own size does
    not apply.
- **It cannot tell:**
  - the elements' shape;
  - the mesh NGSolve bends from Netgen's at order 2 and above;
  - the mesh ElmerGrid converts to;
  - what a solve on it gives.

  It measures the mesh as its mesher wrote it, by its straight edges,
  before any conversion and before the engine reads it.

## 8. What validation never does

- It never stops, holds back, refuses or fails anything but its own stage
  (§§ 1, 4, 6).
- It never grades, never says what to do, and holds no limit (§§ 1, 5).
- It never repairs or changes a file, a mesh or a setting.
- It never claims what it did not measure: not a solve's accuracy, not
  what an engine does with the mesh, and not a comparison with a card
  that nothing honoured (§§ 2, 7).
- It never runs unless your study's card asks for it (§ 1).

## 9. Where each piece lives

| piece | where |
|---|---|
| the card's schema | The study's model, `[validation]` ([`models.md`](models.md) § 5.1). |
| the card on the flowchart | The layout's object type `validation` ([`projects.md`](projects.md) § 4). |
| the card drawn as a card of its own | `page.toml`'s `canvas.cards` ([`web.md`](web.md) § 8.1). |
| the card's words *on* and *off* | `stages.toml`'s `[shown]` ([`web.md`](web.md) § 7.6). |
| each validation's declaration | `femkit/data/validations/<name>.toml`. |
| the `validate` kind | `femkit/data/stages.toml` ([`workflow.md`](workflow.md) § 2.1). |
| where each tool runs, the kind's resources and wall, and that it counts for no job's end | `femkit/data/jobs/tools.toml` ([`jobs.md`](jobs.md) § 1.3). |
| the tools' programs | `femkit/programs/validations/`, each an entry of `programs.toml`. |
| the shape of `validated` and of the notices, and their one reader | `femkit/programs/documents.py`. |
| the notices' artifact type | `femkit/data/artifacts.toml`: `validation/notices`, `notices.json` ([`workflow.md`](workflow.md) § 2.2). |
| the kind's icon, and the colour of the files' category `validation` | `femkit/data/web/page.toml` ([`web.md`](web.md) § 8.1). |
| the entry for a validation's stage, of the tone `info` | The page's one stack, `Notifications` ([`web.md`](web.md) § 9.2). |
