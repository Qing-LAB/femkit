# Web contract — the server's routes, `serve`, and the page

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the web surface: its routes and access (`femkit/web/`), serving
it (`serve`, the `server` domain), and the page (`frontend/`) — what the server
gives it, the one vocabulary that is written in, what the server declares about
the page, and the page's layers, state machines, elements, styles and help

## The short version

| rule | § |
|---|---|
| Every route is derived from the operation registry; a request body is the request model and nothing else | 1 |
| The page is built from the registry, the schemas and the server's documents, never from a list of its own, and writes only through plan and apply | 2 |
| The page is built by `web build` in the `web` environment and shipped, with its hashes | 3 |
| `serve` is a state machine observed from its lock and pidfile; a supervisor runs the application | 4 |
| Every request carries the token; the page holds nothing the server did not give it | 5 |
| The page shows the project's structure; each part's detail is its text — TOML, or a geometry script — shown in a plain text editor beside the help of every key it may hold, with its findings and the templates to copy; it writes a file the person wrote only as they typed it there ([ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md)). A study's workflow — its stages, their states and the jobs that run them — is drawn by the same graph element | 2.2, 8.3 |
| A view is a thin consumer of documents and elements; a missing capability is work on the document or the element | 6 |
| Everything the page shows is written in one vocabulary: help, action, field, finding, table, graph, report | 7 |
| The server declares the page's structure, the part kinds and object types, what may be added, the next step | 8 |
| The page is a kernel, elements, views and a shell; one action machine; one page state the address mirrors | 9 |
| Styles in five layers, every value a token | 10 |
| The page's theme is the person's to choose: their `theme.toml`, in the shipped theme's own format, laid over it, checked by the one theme model, served and applied when the page loads, no rebuild; a colour-blind preset among the templates to copy | 10.3 |
| Every element carries its help; every action a key path | 11 |


Two parts: a flask application built from the same registry as the command
line ([`api.md`](api.md) § 6), and a page that runs in the browser. Both live
in the `web` environment ([`envs.md`](envs.md) § 1): the server runs on its
Python, and the page is built with its Node.js; the control environment holds
neither. The routes and `serve` are built in token mode, and the page: its
framework (§ 6), the Project workspace, Runs, the Operations forms and the
documents; what is left of it is marked where it stands (plan § 4, G); TLS,
sign-in and `--no-auth` are not built yet (M7's remainder), and these rules
hold when they are. A basic test checks that every registered operation
can be expressed this way (its request and result models produce a JSON
schema). The reasons for the page's form are
[ADR 0009](../decisions/0009-web-front-end.md).

## 1. Routes

| route | does |
|---|---|
| `GET /api/operations` | every operation the page offers ([`api.md`](api.md) § 2, `surfaces`): name, description, its `effect`, its group and its command words (`core/commandline.py`), its `fills` (`Fill.of`, the one builder), request and result JSON schemas, and `choices` — for each request field whose values are declared data, the names declared now (`schema.choices`) |
| `GET /api/page` | the page declaration (§ 8.1), loaded against the operations the server serves; its `ETag` the digest of the declaration and the page's schemas as this server's own code gives them, and its `Femkit-Restart` the line that restarts this server (§ 9.1) |
| `POST /api/<name>` | a read-only operation: request JSON in, result JSON out |
| `POST /api/<name>/plan` | a changing operation: request JSON in, plan JSON out |
| `POST /api/<name>/apply` | `{"request": …, "digest": …}`: re-plans, refuses with `PlanStale` unless the new plan's digest equals the one the person saw — the same while nothing it rests on changed, since a plan holds no moment ([`api.md`](api.md) § 3) — then applies. A refusal before the run starts is answered as any other; otherwise the answer is JSON lines: `{"operation": "<subject>/<time>", "steps": […]}` as each run starts — its operation directory, the address `GET /api/events/…` and `GET /api/tail/…` take, and the steps that run runs as its own plan states them, by the IDs its event log names, each with the heading it stands under ([`api.md`](api.md) § 3); an operation over several subjects runs once per subject (core.md § 6) — and last the outcome, or the defect. The apply runs to its end whether or not the page still reads. Two shapes of file, each the operation's own ([`api.md`](api.md) § 2.3): for an operation whose request declares an `upload`, the apply's body is the file itself, streamed, its request and digest in the query, handed to the apply as the stream beside its request — `project upload`; for one whose outcome is a file, the outcome, as its last line, carries a one-time download address beside the file's name and size — `project archive`. An upload's apply is read whole in the request's own thread, before its answer begins, and answered with the same lines |
| `GET /api/download/<one-time token>` | the file a `FileOutcome` is, made as it is sent — its operation's `stream(outcome)` ([`api.md`](api.md) § 2.3), a zip by `persist.zip_stream` as it reads the files — and written nowhere on the server, its exact length as `Content-Length`, under its name: the token, made for that outcome alone, is good once and for a short while, so the session's token never stands in an address a browser may keep or log; a cut connection, or a file shorter when it is read than when it was measured, ends the response short of its length, so the download reads as failed, never a short zip taken for whole; a file longer is sent cut at its measured size, named in the operation's log; the one `/api` route besides the health route that takes no session token, its own token its credential, since a browser's download sends no header (§ 5) |
| `GET /api/events/<subject>/<time>` | the event log of the operation in `<state>/operations/<subject>/<time>/` — its first part its subject's name, or the operation's where it has none or several (core.md § 6) — as a stream of its fold (`LogState`, [`core.md`](core.md) § 6) each time it changes, ending when the operation ends or is found interrupted: how a long apply's progress reaches the page; the address must keep its grammar (core.md §§ 5–6) and lie inside `<state>/operations/` |
| `GET /api/health?nonce=<n>` | that the server is up, and an HMAC of the client's nonce keyed with the server's token, which proves the answer comes from this server without the client sending the token; the one `/api` route that needs no token (§ 5) |
| `GET /auth/start/<provider>`, `GET /auth/callback/<provider>`, `POST /auth/sign-out` | sign-in, with sign-in configured (§ 5) |
| `GET /api/tail/<subject>/<time>/<step>` | the last lines of that step's log, for the running step's live line: a step the operation's event log names, its log inside the operation directory; the address checked as the event stream's (core.md § 6) |
| `GET /api/docs` | every document the viewer shows: the repository's own Markdown files (below) |
| `GET /api/docs/<path>` | one of them — its text and its headings, each with its link anchor — or an image a document shows, as data; any other path is 404 |
| `GET /`, `GET /docs` and `/static/…` | the built front end; `/docs` opens it as the document viewer |

HTTP status follows [`api.md`](api.md) § 4.3: 200 for a result, exit 0 or 1 (the body says `ok`);
409 for a refusal; 500 for a defect, with the log path. A request body is the
request model and nothing else: no field takes executable text, a shell
fragment, an environment variable or a path outside the folders the operation
names — but `project save`'s text, a file of the person's written exactly as
typed and never run by the save (a geometry script among them, run only as
below). A component's geometry script is the person's own file in the
project, written in their own editor, and is run only as the first step of a
pipeline, in a run folder, its contract checked before and after
([`geometry.md`](geometry.md) §§ 3–4;
[ADR 0013](../decisions/0013-geometry-scripts.md)).

## 2. The front end

- **Built from the registry and the schemas, never from a list of its own.**
  Forms are rendered from the JSON schemas; every diagram from the `Graph`
  document its operation returns — `project graph`, `study flow` (§ 2.4); the
  port types and the statuses come from that document. Adding a
  field, an operation or a node kind changes no front-end code.
- **Writes only through plan and apply, and a file the person wrote only as
  they typed it.** The person writes a project's files as text, in their own
  editor or the page's text editor, whose save, `project save`, is an
  operation like any other, its plan the change's impact
  ([ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md);
  [`workflow.md`](workflow.md) § 10); what else the page does —
  prepping a study — is an operation, shown as its plan
  first and applied with its plan's digest (§ 9.1). Where a node is drawn is
  no project data at all (§ 2.2). The
  page holds no state the files do not. An upload is a write the person asks
  for: one file into a folder of the project they pick, its plan shown first,
  a file there replaced only on their confirmation (§ 5;
  [`projects.md`](projects.md) § 7).
- **Code is a file.** A customization is a file of the person's under
  `custom/`, recorded by its hash in each preparation's manifest
  ([`models.md`](models.md) § 8.2); the page shows it and never runs code
  typed into a form. A geometry script is a file of its component: the page
  shows its text as any part's and never runs it
  ([ADR 0013](../decisions/0013-geometry-scripts.md)). One exception, named:
  the project's `definitions.py` runs where the command line runs it — in
  `project check` and `project graph` (their one check, which computes the
  definitions), and in `study prep`'s definitions step, its Preview included —
  each time in its own process, in `model_prep`, with its time limit, cached
  by what it rests on, so an unchanged file is not run again; never by a save
  ([ADR 0022](../decisions/0022-one-prep-step.md); [`models.md`](models.md)
  § 3).
- **Fields are viewed in ParaView**
  ([ADR 0002](../decisions/0002-paraview-visualization-boundary.md)); the page
  shows numbers, tables and where the field files are.

### 2.1 Views

| view | shows | acts through |
|---|---|---|
| operation | any operation as a form, its plan, its outcome | the routes of § 1 |
| project graph | the flowchart: the project's parts and their references — the calculation's structure, engine-neutral — the overview, and the detail inside a part ([`models.md`](models.md) § 11.2); findings on each node; never an engine, a stage or a match line ([`workflow.md`](workflow.md) § 1) | `project graph`, `project check` |
| node | the selected part's text as its file holds it — a component's geometry script included — in a plain text editor, beside the help of every key it may hold, and its findings ([ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md)) | `project save`, with the file's digest when opened |
| review | `study prep`'s preview — every value, case, stage and job's fit, and, for a solve stage, the match report, each customization with its hash, the input writer's command ([`models.md`](models.md) § 9.6) | apply with the digest |
| progress | an operation's steps as they run, and the running step's log's last lines | `GET /api/events/…`, `GET /api/tail/…` |
| workflow | One job of a study's workflow graph for the engine chosen. The job is chosen in the header. It is a case's stages, or the study's geometries, as that engine's plan composes them. It shows their typed wires, each stage's state, each solve's worst match line in the engine (T), each axis value on the card it is fed to, and the loop on its solve's card. A stage of another job that it reads is drawn once, at the input it feeds. Two jobs are never in one drawing ([`workflow.md`](workflow.md) §§ 3, 9; § 7.6). One job per drawing is not built yet (plan § 4, checklist item 14b). | `study flow`, `study prep`, `job launch`, `job list`, `job cancel` |
| stage | the selected stage's kind, its contract — inputs, outputs and their types, its program and check — its folder, its files with the lines that open them, its run's log and the monitor's readings; for a solve held back by an open match line, the line and the customizations that resolve it (T); opening it opens the parts it is made from as text | `study flow`, `job status` |
| results | the result tables; where each field file is, for ParaView | the result operations |
| documents | the repository's documents, in a tab of their own (§ 2.3) | `GET /api/docs…` |

### 2.2 Layout

The page has three workspaces — **Project**, **Runs** and **Operations** —
under one top bar, and the documents in a tab of their own (§ 2.3):

```text
┌─────────────────────────────────────────────────────────────────────────────────────┐
│ femkit  Projects › square › Parts   [Project] [Runs] [Operations]   ◐  Documents ↗  │
├─────────────────────────────────────────────────────────────────────────────────────┤
│ Project   project ▾  study ▾   (the next step)                        (its summary) │
├───────────────────────────────────────────────────────────────┬─────────────────────┤
│ canvas — the overview, or the detail inside a part  (toolbar) │ Details · Parts ·   │
│ square — its note, its description, its cards per section     │ Findings · Cases ·  │
│                                                               │ Progress            │
│ definitions ─▶ component ─┬─▶ physics ─┐                      │ the selected part's │
│   (script + contract,     └─▶ mesh ────┴─▶ study ─┐           │ text, or its script │
│    materials assigned)               observables ◀┘           │ beside the help of  │
│                                                               │ each key it may     │
│  cards: their state, findings ● and, with a study, each group │ hold; its findings  │
│  wired through its pairing; no frame round any card           │                     │
└───────────────────────────────────────────────────────────────┴─────────────────────┘
```

- **The top bar** opens with a breadcrumb — `Projects > <project> >
  <workspace>`, the person's design
  ([ADR 0031](../decisions/0031-managing-projects.md)) — its project shown
  only in a project's workspaces, its third step the word the declaration
  gives it for the workspace in view — the mockup's `Parts` for the Project
  workspace — else that workspace's title; its first step returns to the
  projects list from anywhere — the workspace the declaration names, its
  project's choice cleared — its second to the project in that workspace;
  its words are the declaration's (§ 8.1), and every step moves the page
  through its one state (`kernel/state.ts`, § 9.1), the mark beside it as
  the first step does. Under it, each workspace's header row chooses the
  project, the study, the machine its stages are for and, in Runs alone, the
  engine that solves it. A study chosen wires each group through its pairing
  ([`models.md`](models.md) § 11.2); the Project workspace's canvas is the
  flowchart — the calculation's structure — and never shows an engine, a
  stage or a match line, which are the translation's, drawn in Runs for the
  engine chosen ([`workflow.md`](workflow.md) § 1;
  [ADR 0027](../decisions/0027-the-translation.md)).
- **Project** is the palette, the canvas and the inspector:
  - **the palette** lists femkit's project templates and their parts
    (§ 8.3), each shown to copy into a file of the person's. Each entry's
    tooltip is its sentence, linked to the manual's chapter that explains it
    in the document viewer;
  - **the canvas** shows the overview — one node per part, in the chain's
    order, wires the references between parts; each of the person's grouping
    folders a tag on the cards of the parts inside it, never a frame
    ([`projects.md`](projects.md) § 3; § 7.6) — and, opened on a part, its
    detail: the groups a component's contract promises and the materials
    assigned to them; a physics' groups and the conditions and sources on them;
    a study's pairing and its axes ([`models.md`](models.md) § 11.2). A component's named
    groups are its ports, each of its own type. **The project is the master
    list, not a node**: its part is listed, never drawn — a list in the side
    column, by section, each entry in its category's shape and colour with
    its kind's icon (§ 8.1), its state and its findings, a definition and a material under
    Definitions; an entry clicked selects its node and brings its card into
    view — and **each definition is a small card of its own**, its value
    and its one output slot, placed beside what uses it (the person,
    2026-11-26: the project "is the master list", and "each used
    constant/definition is a small card that can be more flexibly used in the
    graph next to the card that use them"); which kind is listed and which
    object is a card are the declaration's. **The canvas is a node
    editor.** Each node is a card. A card has a title bar tinted by its
    group's colour, its kind's icon and its name. A part's group is its
    section. A stage's group is the section it is made from. A geometry
    drawn in a case's job has a tag "shared by N cases", where it is. Then
    the card's kind, state badge, engine and tags stand on one line. Only a
    stage shows an engine, and only in Runs. The card widens to hold that
    line up to its widest (`size.card-wide`), and wraps it only past that.
    The card holds its slots and nothing else, and they are always shown:
    its own ports, and a row for each object that has a slot. Each slot is
    a connector with its name and what it connects to. An output is a
    round dot, and an input is a triangle pointing into its card, one size
    for both. A slot sits on the edge that faces the cards its wires come
    from or go to. That is the side most of their other ends stand on, read
    again as cards move. Where none is on either side, an input is on the
    left and an output on the right. A row's label and its sentence start at its top, a sentence that
    wraps running down inside its own row; a port whose names are no node of
    the graph — its types no kind of node and nothing a wire carries — is no
    slot, nothing ever reaching it: each name it holds a tag on the card's
    kind line, as a stage's engine is; on the flowchart no tag names an
    engine or a tool — a mesh recipe's card shows the mesh its description
    asks for, and no mesher, a study's card no engine; an object
    with no slot is read in the inspector, a finding on an object counted on its slot's row or, where it
    has none, on the card's badge. **The project's master list is no card**:
    the part kind the declaration names (`canvas.listed`, the layout's
    project kind) is listed in the side column and never drawn, nor any wire
    to or from it — its listing of the components and studies — and **an
    object kind the declaration names (`canvas.cards`, the definitions) is a
    card of its own**, smaller (`size.card-small`), in its section's shape
    and colour with its kind's icon: its name, its value with its unit where the graph gives
    one (its facts), and one output slot, a wire running from it to each slot
    that uses it — dragged and copied as any card, so a copy stands beside
    each user. An observables part names the studies it reads, so each such
    wire runs from the study into the part by the data itself, and the part
    stands after them
    ([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)).
    Every wire is a smooth curve plugged from slot to slot. It is coloured
    by what it carries, its `type`, with one colour token for each type,
    and the slots' dots take the same colour. No box, band or frame stands
    around any node. A category, a part's section, is its card's shape and
    colour, declared per section. The shape is a word of a closed list. A
    stage wears the shape and colour of the section it is made from. A kind
    is its card's icon (§ 8.1). A legend shows them. A card may be folded.
    **A card may stand in several places**: the
    person puts a copy of any card where it serves, so links stay short and
    untangled, and the wires are shared out among the copies by one rule (the
    person, 2026-11-29: "multiple connection is only needed when we have a
    short of one side"): every wire attaches to exactly one card at each end;
    a card carries more than one of its node's wires only when its node has
    fewer cards than wires — then every card carries at least one before any
    card takes a second — and with enough cards, one wire per card; among the
    assignments that hold to that, the one whose wires are shortest in all,
    each wire's length the gap between its two cards' facing edges, none where
    they overlap, and the rise between its own two slots, chosen again as
    cards move — one minimum-cost assignment of each node's wires together,
    and where both ends of wires stand as several cards, each node's in turn,
    the others held, until a round shortens them no further (`attach`); each
    copy is numbered by the first number none of its
    node's copies holds, so a canvas drawn again with its copies kept never
    gives one number twice; selecting any copy lights every copy, one node,
    and the editor edits its one file through any of them — copies, like
    positions, are the page's alone and never stored. **The person's note**:
    a part's file, or a definition's table, may hold `note = "…"`, written
    like any key and never by femkit — the person's words, which no value
    rests on, kept out of everything a case or a kept value is made from; its
    card shows it on one line under its name, after the declaration's pencil
    (`controls.note`), cut short where it outruns the card, whole on hover
    and in the inspector. **The project's banner**: the part the declaration
    lists (`canvas.listed`), no card and no wire's end, heads the canvas too,
    as a quiet panel fixed at the canvas's top-left, over the canvas and
    still while it pans and zooms —
    its kind's icon and the project's own name, its note, its facts — its
    description, as its file writes it — and how many cards each section
    holds, each by its section's swatch; the first draw, a fit and **reset
    layout** stand the whole below it, so it covers no card, and the person
    folds it to its name (`controls.banner-fold`, `controls.banner-open`),
    the fold kept while the page is open. **Where nodes
    stand is the page's alone**, never the project's, and never stored — a
    position says nothing of what connects to what: ELK proposes where the
    cards first stand, by the wires that run forward in the reading order
    ([`projects.md`](projects.md) § 4) — positions only, no routes, no
    compound nodes — the first draw and **reset layout** fitting every card in
    view, down to the readable minimum; the person drags any card anywhere,
    a slot's dot on the side facing the cards its wires come from, the curves
    following,
    a refresh of the same graph keeping where they put it and ELK placing only
    the cards it adds, and **reset layout** returning to ELK's proposal; pan,
    zoom, a minimap, and the legend — each section's shape, colour and icon,
    each stage kind's in its section's look, each wire's colour — opened from the canvas's toolbar. React Flow draws the cards and wires and places none
    itself ([ADR 0023](../decisions/0023-react-flow-draws-elk-places.md));
  - **the inspector** is the selected part's text, as its file holds it with
    its comments — a component's geometry script included; beside it the help
    of every key the part may hold — its sentence, its unit or choices, whether
    it is required, and the manual's section that explains it beyond its sentence, where it
    names one ([`core.md`](core.md) § 2) — and each port with the names it may
    hold. A component's contract is shown beside its script, and the groups it
    promises are its ports.
    Below are the part's findings, each saying what is wrong and what would be
    right. The text is a plain text editor, for a project the person's
    own tools may not reach: saving writes exactly the text typed, refused when
    the file changed since it was opened — no form per key, no structured
    editing; the editor's own undo while typing, and no undo of a saved file
    ([`projects.md`](projects.md) § 7;
    [ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md);
    [ADR 0024](../decisions/0024-codemirror-text-editor.md)). Each file the
    graph gives a node carries the action that saves it (`File.save`, built by
    the door: `project save` of its address and the SHA-256 it was read with,
    its text the one value to fill), and each part node its keys (§ 8.3), so
    the page names no operation or field to edit; the save opens docked beside
    the workspaces, its plan — the impact — shown first and marked on the
    diagram by its findings' subjects.
- **Every canvas action is also a keyboard action**: moving through the
  nodes, opening a part, a finding or a template.
- **The side column**, beside the canvas, holds the inspector and the panels
  as tabs — the inspector appearing and taking focus when a node is selected;
  first, the parts: the project's master list, from the canvas's own graph,
  the project at its head and under it every part by its section in the
  layout's order — under Definitions each definition and each material — each
  entry in its category's shape and colour with its kind's icon, with its
  state and its findings counted, a press selecting it and bringing its card, the first of
  its copies, into view; the findings of `project check`, alone, each leading
  to its node — the project's own among them; the cases,
  with their axis values and their match and preparation
  state (`case list`), and `study prep`; and the progress of the running
  operation (§ 2.1) — so the canvas fills the height under one header row
  holding, in this order, the workspace's title, the context's choosers, its
  next step — after the choosers it acts on, as the person's mockup of Runs
  shows it (2026-11-29) — and its document's summary; the canvas's own
  controls in a toolbar above it, over no node. The fit shows the whole
  graph, never at a zoom below the readable minimum (`size.readable` over
  the smallest type, tokens): past it, the graph opens at that zoom on its content's top-left and the person pans.
  On a narrow screen the column becomes drawers.
- **Runs** is the study's workflow graph ([`workflow.md`](workflow.md) § 9)
  in the engine chosen in its header, beside the study (the person,
  2026-11-29). The engine is the context `engine` (§ 8.1). Its choices are
  the engines that can solve the study chosen, as the study's own row of
  `study list` lists them (`engines`, by the one rule `solvers`,
  [`models.md`](models.md) § 5.1). One is chosen without asking where only
  one can, and it is chosen again when the study changes. Where none can,
  its chooser says why, in the declaration's words (`empty`, § 8.1). Until
  one is chosen, no stage is drawn. Runs is also drawn for the machine
  chosen beside them. The **job** it draws is chosen last (the person,
  2026-12-02: "one run diagram presents one job … the run should be
  something with a selection dropping menu that switches between them";
  [ADR 0032](../decisions/0032-one-job-per-case.md) decision 8). The job
  is the context `job` (§ 8.1). Its choices are the study's geometry job
  and each case's job, each by its label, and each with its state's word.
  The label is the one its launch folder's name begins with
  ([`workflow.md`](workflow.md) § 7, step 5). A case's later job is an
  entry of its own, with its number. Runs' next step stands after the
  choosers it acts on. While the stages are to make, it is `study prep`,
  its press worded **Prepare**, as the person's mockup words it (the stage
  table's `to_prep` row, [`workflow.md`](workflow.md) § 6). Once the
  chosen job's stages offer it, it is that job's launch:

  ```text
  Runs   study [potential_distribution ▾]   engine [elmer ▾]   machine [this machine ▾]   job [size-0.05m ▾]   (Launch)

  (geometry · shared by 3 cases)──▶[mesh]──▶[convert]──▶[solve]──▶[read]──▶[observe]
                                   size = 0.05 m        loop: <its axes> · <n> sets, where the study has one

  job [▾]  geometry       up to date
           size-0.1m      running
           size-0.05m     waiting
           size-0.025m    waiting
  ```

  The stages drawn, and every action they offer, follow the engine chosen.
  Those actions are `study flow --engine`, its `study prep` and each job's
  `job launch`. The page takes the engine for every request field that
  takes it, as it takes the study (`context`, § 8.1). Choosing another
  engine draws that engine's own stages
  ([ADR 0020](../decisions/0020-each-engine-its-own-stages.md)), and keeps
  the job of the same case where that engine has one. Runs is drawn by the
  same graph element as the canvas. It draws the chosen job's stages alone
  and their typed wires, each colored by its block word (§ 7.6). A stage
  of another job that the chosen job reads, the study's geometry, is drawn
  once, at the input it feeds. Pressing it chooses that job. Each of the
  case's axis values is shown on the card it is fed to. The solve's card
  shows the loop's axes, how many sets it runs and, once it ran, its count
  ([`workflow.md`](workflow.md) § 3; [`jobs.md`](jobs.md) § 5.6). Runs
  never draws two jobs in one drawing. It never repeats a case's chain,
  never draws a card for each set of a loop, and never shows the ranks or
  threads a stage runs on.
  Selecting a stage shows its contract, its folder, its files and the lines
  that open them, its log and the monitor's readings, and its state's next
  steps: `study prep`, `job launch`, `job cancel`. Opening it opens the
  parts it is made from in the text editor. Then come the review of prep's
  plan before a job is launched, the result tables and analyses, and where
  each field file is for ParaView. The job chooser is not built yet
  (plan § 4, checklist item 14b).
- **Operations** is every operation as a form (§ 2.1), for what no workspace
  shows.
- **On a narrow screen** the palette and the inspector become drawers over the
  canvas.

A person's way through it, from a new project — the structure first, in
Project, engine-neutral; then its translation, in Runs, for the engine
chosen (§ 2.4; [`workflow.md`](workflow.md) § 1):

```mermaid
flowchart LR
    subgraph P["Project: the structure"]
        E["new project"] --> C["a component: its script,<br/>its contract's groups,<br/>its materials"]
        C --> H["a physics: conditions<br/>and sources on groups"]
        H --> M["a mesh recipe, a study,<br/>an observables part"]
        M --> F{"findings?"}
        F -->|"each fix written in the person's editor"| C
    end
    subgraph R["Runs: its translation, for the engine chosen"]
        X["an engine chosen to solve:<br/>study prep → cases, stages, jobs"]
        X -->|"a customization, for a line<br/>the engine cannot take (T)"| X
        X --> J["review, launch each job;<br/>progress"]
        J --> O["each case's observables"]
    end
    F -->|"none"| X
    O --> A["results and analyses;<br/>fields in ParaView"]
```

The Project workspace, Runs with its Prepare, Operations, progress and the
documents are built. For the engine chosen, Runs draws the stages its plan
composes: Elmer's geometry, meshing, conversion, solve, read and observe
stages. It draws none before an engine is chosen, and it draws every
case's stages at once. Each job's launch is offered by its stages' states,
once the job before it finished. The job chooser and one job per drawing
are not built yet (plan § 4, checklist item 14b). The match overlay waits
on abilities and the match report (T), and goes to the workflow view. The
translate stages and NGSolve's plan are not built yet (T).

### 2.3 The document viewer

- **The document viewer** opens in its own tab at `/docs`, its token handed
  over in the address's fragment as the page's own is (§ 5). It shows every
  Markdown file under `docs/`, and the root documents
  `PROJECT_CONTRACT.md` § 2 names — by name, so a local file beside them is
  never shown — as a tree of folders that expand, and renders each as GitHub does: tables, code,
  math (KaTeX), Mermaid diagrams — one that cannot be drawn saying so in the
  declaration's words (`says.no-drawing`), the drawing library's own message
  after them. Links work as in the repository: a link to
  another of these documents opens it in the viewer, at its section, and the
  browser's back and forward move through them; a link to any other file of the
  repository shows its path, not followed; a link outside opens in a new tab.
  A section of a document has an address of its own, so a tooltip or a finding
  can link to it.
- **It cannot be made to reach beyond its documents.** The server serves a
  path only when it is on the list `GET /api/docs` gives — made by walking
  those folders without following a symbolic link — so no spelling of a path
  reaches another file, and a document's text is never sent as anything but
  text. The page renders a document's raw HTML as text, follows no
  `javascript:` link, loads an image only from that list, and applies a
  diagram's or a formula's styles through the page's object model, so the
  content-security policy (§ 5) holds without an exception.
- **Each heading's anchor is the server's**, by GitHub's rule — the same
  function that checks a formulation's sections ([`models.md`](models.md) § 4)
  — so a link written in one document, a section a formulation names, and the
  viewer's address of that section always agree.

### 2.4 The diagrams, and how they relate

Three diagrams, one `Graph` each (§ 7.6), drawn by the one graph element;
their one relation is declared, a stage's `made_from`, never inferred from a
name or a position. The description's boxes are tags on the cards they
hold, never frames (§ 7.6). The workflow's boxes are its jobs, and one is
drawn at a time ([`workflow.md`](workflow.md) §§ 3, 9;
[ADR 0032](../decisions/0032-one-job-per-case.md) decision 8). The
description and the workflow are built. Until the job chooser is built,
the workflow draws every case's stages at once (plan § 4, checklist item
14b):

| diagram | where | nodes | ports and wires | boxes, each a tag | derived by |
|---|---|---|---|---|---|
| **description** | Project | each part and object, laid out by section, in the sections' order (§ 7.6) | the fields that name another part or a group, typed by `ref`; each reference | each of the person's grouping folders, a tag on its parts | `project graph` ([`models.md`](models.md) § 11.2) |
| **workflow** | Runs | each stage of the job chosen (one case's, or the study's geometries), and, once, each stage of another job it reads | each artifact a stage takes or gives, typed; each flowing | None. The job is the drawing, chosen in the header. | `study flow` ([`workflow.md`](workflow.md) §§ 3, 5) |
| **execution** | Runs, over the workflow | the same stages, with their folders and runs' states | — | None. The job's state, from its runs' `launched.json` and its launch record, stands beside its name in the chooser. | `study flow` with the jobs domain's facts |

```mermaid
flowchart LR
    subgraph P["Project"]
        PD["description diagram"] --> PI["inspector: text editor,<br/>help, findings"]
        PI -->|"save"| IM["impact of the change<br/>(workflow.md § 10)"]
    end
    subgraph R["Runs"]
        RW["workflow diagram<br/>+ execution tags"] --> SV["stage view: contract,<br/>folder, files, log, monitor"]
    end
    PD <-->|"a stage's made_from"| RW
    SV -->|"open the parts it is made from"| PI
    IM -->|"stages made anew,<br/>impossible, orphaned"| RW
```

- **The flowchart is the structure, the workflow its translation**
  ([`workflow.md`](workflow.md) § 1): the description diagram draws the
  person's parts — the conceptual steps, engine-neutral — and no stage,
  engine, tool or match line; the workflow and execution diagrams draw the
  stages the chosen engine's plan composes, made only once an engine is
  chosen.
- **Selecting relates the views**: selecting a part marks the stages made
  from it in the workflow — a component, its geometry stages; a recipe, the
  engine's meshing and conversion stages in view; a study, all of its own —
  and selecting a stage marks its parts in the description and the stages
  its job's tag names.
- **Opening a stage** opens the parts it is made from in the inspector, as
  text; a stage has no text of its own.
- **Prepare** runs `study prep` for the study and machine in view — its
  plan shown first, as every changing action's is, and written on the
  person's yes — in Runs for the engine its selector holds, which every stage's action carries too; from the Project
  workspace's study, the engine that solves is asked first, the action's
  one fill, its choices the engines that can solve the study (`solvers`,
  [`models.md`](models.md) § 5.1), one of which is required, as `study
  prep`'s `--engine` is; the
  workflow diagram then shows what it made
  ([`workflow.md`](workflow.md) § 7).
- **Saving a part** shows its impact (§ 8.5) before it writes, marked on both
  diagrams.

## 3. Source and build

- **Source** is a React application, in a top-level `frontend/` folder
  (`PROJECT_CONTRACT.md` § 2); its graph view uses React Flow
  ([ADR 0009](../decisions/0009-web-front-end.md)). `package.json` declares,
  under `femkit.sources`, the files the bundle is built from, its lock file
  included.
- **Built by `web build`**, an operation like any other, with the Node.js of
  the `web` environment ([`definitions.md`](definitions.md) § 4.7;
  `env install web`) — never the control environment, and never a Node.js of
  the person's own. It copies the declared sources into
  `<cache>/frontend/work/`, runs `npm ci --ignore-scripts` there from the
  committed lock file, then `npm run build`, each inside the environment
  through the manager ([`envs.md`](envs.md) § 4.4), with npm's cache and
  configuration under `<cache>/frontend/`: nothing is read from or written to
  the person's `~/.npm` or `~/.npmrc`, and no `node_modules` lands in the
  checkout. `web build --relock` first solves `package-lock.json` again from
  `package.json` and writes it into `frontend/`.
- **The built bundle is shipped** in `femkit/web/static/`: generated, never
  edited by hand. `web build` writes `static/build.json`: the SHA-256 over the
  declared source files — the core's one digest of a value, `canonical_sha256`
  of each file's digest by its path ([`core.md`](core.md) § 4) — the Node.js and npm versions, and the SHA-256 of every
  bundle file; and `static/THIRD-PARTY-LICENSES.txt`, each package the lock
  file installs for the page, with its license text. A basic test recomputes
  both hashes without Node.js, so a source changed without rebuilding and a
  bundle edited by hand both fail.
  Installing femkit never needs Node.js, and the page loads nothing from the
  network: scripts, styles and fonts are all in the bundle.

## 4. Serving — `serve`

`serve` is a group of verbs, declared as operations of the `server` domain
([`framework.md`](framework.md) § 1); a verb is always named, never implied:

| verb | does |
|---|---|
| `serve start` | plans the address, the files and the child's command; applying takes the server's lock, opens the listening socket, writes the access token (§ 5) and starts the supervisor detached, which inherits the lock and holds it for as long as it runs; returns once the child answers with that token, printing the address to open, with the token |
| `serve status` | every server this account runs under this home — a server is its home's, its pidfile in that home's `<runtime>` ([`config.md`](config.md) § 2) — each with two answers kept apart: is the process up (the pidfile's checks), and does it answer with this server's token (§ 5); the address with its token only for one named server (`--port`, `--socket`) |
| `serve restart` | reads the configuration and the page's declaration (§ 8.1) first, as a fresh child would, and refuses with its reason if either does not load — leaving the running server alone; refuses while the child holds an operation's lock (an install started from the page) unless `--force`, naming each; otherwise signals the supervisor (`SIGHUP`), which replaces its child with the same token |
| `serve stop` | refuses while the child holds an operation's lock unless `--force`, naming each; otherwise stops the supervisor (`SIGTERM`), which sends its child `SIGTERM`, ends its event streams, waits, then sends `SIGKILL`, and removes the pidfile, the socket and the token; forced or not, returns once the supervisor has ended and its lock is free — each seen, since the kernel frees the lock a moment before the process has ended — killing it and its child where it has not ended in time |
| `serve foreground` | `start` without detaching: the same lock, checks and files, so `status`, `restart` and `stop` from another terminal act on it; the child's output goes to the terminal as well as the log; Ctrl-C stops them, and is a normal stop, exit 0 |

The supervisor runs the `server` program `programs.toml` declares — femkit's
module `femkit.web`, handed to it as `--module` — as a child process, with the `web`
environment's Python, as femkit starts its own programs (`dirs.femkit_argv`,
`dirs.femkit_env`; [`envs.md`](envs.md) § 7), the checkout as its working
folder; the supervisor is started the same way, on the control
environment's Python. Both go through the one door every process femkit starts
for an environment goes through ([`envs.md`](envs.md) § 4.4): `start` begins
the supervisor from the clean start, femkit's checkout its one addition, and
each child it starts begins from that same start — `foreground`'s from the
clean start of its own invocation — so nothing of the shell `serve` was typed
in reaches the server but what the start passes; `start` and
`foreground` refuse while that environment's state does not allow its use,
with that state's own next steps ([`envs.md`](envs.md) § 3.3). The supervisor itself runs in the control environment, and
the `server` domain never imports the web package, as no domain imports a
surface. The
supervisor imports only the standard library and the core's file and process
building blocks — never flask, the web package or another domain — so a change
that breaks the application never breaks the supervisor: it says what its child
printed, and ends cleanly (below). Everything `start` refuses — a server already
running, a held address, an unsafe runtime folder, a configuration, the
project layout or a page declaration (§ 8.1) that does not load — it refuses before it detaches, with the listening socket already
open: after that nothing reaches the terminal. The declaration names every
domain's operations, so the registry hands the server its loading at
femkit's start ([`api.md`](api.md) § 6), and the `server` domain imports
nothing above it. The
supervisor and its child are each the core's one block that owns a child
([`core.md`](core.md) § 8): the child is spawned
from the supervisor's main thread, ends when its supervisor ends
(`PR_SET_PDEATHSIG`, checked again with `getppid` after it is set), and both are
identified as a run's process is — process ID and start time. **`start` opens
the listening socket once, and the supervisor hands it to each child**, so the address is
never free between a child's end and the next one's start, and no other
program can take it in that gap.

**Listening.** On a machine femkit observes as a cluster login node
([`jobs.md`](jobs.md) § 9.1) the server listens on a Unix socket,
`<runtime>/serve-<name>.sock`, which only its owner can open: no other account
on the node can connect to it or take its place. The person forwards it with
SSH from their own machine, with the forwarding line `start` prints (§ 5),
and opens the printed address there. Elsewhere it listens on TCP, `127.0.0.1` and
`--port`; `--socket` and `--tcp` choose either explicitly. A `--port` where the
server would listen on a socket is refused, offering it with `--tcp`, and
`stop`, `restart` or `status` given both `--socket` and `--port` is refused: a
stated port is never dropped. `status` looks and writes nothing — not even a
line in the server's log.

**Files**, each in a directory of the person's own account:

| file | holds | made |
|---|---|---|
| `<runtime>/serve-<name>.pid` | the supervisor's and the child's process IDs and start times, the host and its boot ID, and where it listens | by `start`, rewritten by the supervisor at each respawn, `0600` |
| `<runtime>/serve-<name>.token` | the access token (§ 5) | by `start`, before the child runs: created exclusively, never following a link, `0600` |
| `<runtime>/serve-<name>.sock` | the Unix socket, when it listens on one; its path at most 108 bytes, or `start` refuses, naming it; never an abstract socket, which has no permissions | by the supervisor, `0600` |
| `<state>/logs/serve-<name>.log` | every event the supervisor and the server report, one line each, `[serve-<source>] <moment> <message>` (`protocol.event_line`, its moment as `core/clock.py` writes one): child start, respawn, give-up, stop; each request's — but an answered `GET /api/health`, which `start` and `status` ask — method, path without its query (control characters escaped), status, time and, with sign-in, the account — never a header, a token or a body | by the supervisor alone, `0600` |
| `<state>/logs/serve-<name>.supervisor.log` | what the detached supervisor itself prints before or outside the server's log — a traceback, an import that failed; `start` shows its last lines when the child never answers, so it is begun empty at each start and those lines are that start's own | by the supervisor's own output, `0600` |
| `<state>/logs/serve-<name>.stacks.log` | every thread's stack, appended each time the child receives `SIGUSR1` | by the child, `0600` |

`<name>` is the port, or `sock` for the socket. `<runtime>` is the runtime
folder of femkit's home, `<home>/run/<host>/` ([`config.md`](config.md) § 2),
host-keyed on every machine — never a session's `$XDG_RUNTIME_DIR`, which is
deleted at its last logout, on a workstation as on a login node, while a
detached server lives on. A socket path longer than a Unix socket's is
refused by `start`, naming it, with the step that shortens it: femkit's home
at a shorter absolute path, `FEMKIT_HOME`, since every folder of femkit's
derives from it (`dirs.home_step`). It is made
`0700`, and refused — naming the folder — if anyone else can enter it or any
folder above it is writable by others.

- **The log is capped and rotated** by the supervisor, the log's one writer:
  over its size limit it is closed and compressed to
  `serve-<name>.log.1.gz`, older archives each renamed one place up through
  the core ([`core.md`](core.md) § 4) — never read and written again — and only
  the newest few are kept (`--log-max-mb`, `--log-keep`).
- **Every verb checks before it acts**: the processes the pidfile names are
  alive, this account's, femkit servers, with the recorded start times; a
  pidfile written on another host names that host and is never treated as
  stale.
- **The supervisor respawns a child that dies by a signal**, and gives up after
  two such deaths within 30 s, saying so in the log and removing the pidfile, the
  socket and the token. A child that exits by itself — an application that
  does not import, a configuration it cannot load — is not respawned: the
  supervisor ends too, saying so in the log and removing the same files, so
  `status` shows the server stopped and `serve start` brings it back, with a
  new token.
- **It never kills a running child on its own.** A server that is up but not
  answering is a question, not a verdict: its stacks are dumped and read
  (`kill -USR1`), and a person decides on `serve restart`.
- **The web server** handles requests on a bounded pool of threads, with a
  time limit for reading a request's headers and a cap on open event streams,
  and does the TLS handshake in the connection's thread, never in the loop that
  accepts connections, so a slow or silent client can neither stall nor
  exhaust it. No debugger or code-reloading mode is ever served.

The server is a state machine ([`framework.md`](framework.md) § 3), declared as
data in `femkit/data/states/server.toml` ([`core.md`](core.md) § 7) and observed
from its lock, its pidfile and the processes the pidfile names, the facts
`server/state.py` gathers. **The lock is
the supervisor's liveness**: the subject `server-<host>-<name>`
([`core.md`](core.md) § 5), taken by `start` and `foreground` through the
operation runner, and held by the supervisor from then on — the kernel releases
it however the supervisor ends, so a supervisor that is gone is observed, never
guessed from a process ID that may have been reused. `start` and `foreground`
also take the `web` environment's subject, `env-web`, and the control
environment's, `control`, **shared**, and the supervisor holds both with the
server's own: while any server of this home runs, `env install web`, `env
clean web` and `env validate web` under this home, which need the first
alone, and the install script's rebuild of the control environment, which
needs the second alone ([`envs.md`](envs.md) § 7.3), are refused, naming
each server and its `serve stop`; and no server starts while anything of this
home holds either alone. Each promise holds within one home: a server started
under another home holds that home's locks, and a second home never installs,
cleans or rebuilds the person's environments ([`core.md`](core.md) § 5). `restart` and `stop`
take no lock of their own: they verify the holder and signal it. Which operation
locks the child holds is read from the kernel's lock table, never from a lock
file's text. The rules, in order:

| # | observed when | state | `start` | `stop` | `restart` |
|---|---|---|---|---|---|
| 1 | the pidfile was written on another host | `elsewhere` | refused: names the host | refused: names the host | refused: names the host |
| 2 | the lock is free, and no pidfile | `stopped` | starts | nothing to do | refused: offers `start` |
| 3 | the lock is free, and a pidfile is left — its supervisor ended without removing it: killed, or the machine restarted | `stale` | ends a child it names that still runs, removes the files, starts | the same, without starting | refused: offers `start` |
| 4 | the lock is held, and the pidfile names its supervisor, alive with its recorded start time | `running` | refused: already running | stops | restarts |
| 5 | otherwise: the lock is held, and no pidfile names its holder yet | `starting` | refused: names the holder | refused: names the holder | refused: names the holder |

Whether a `running` server answers is a fact `status` shows, not a state:
answering can change between two looks.

Each step of a plan of `start`, `foreground`, `stop` and `restart` is one of
the table's own tasks — listen, write the token, start in the background and
wait until it answers, or run in this terminal; stop and wait until it has
ended; restart and wait until it answers again; and the stale files removed —
its sentence the table's, where it listens, the token's file and the
supervisor's process filled from the server's facts ([`core.md`](core.md)
§ 7): no step is written in code. `elsewhere`'s and `starting`'s refusals are
the table's own words (`[refuses]`), `starting`'s a `Busy` offering `status`,
the one thing it allows.

## 5. Access

The state reached by configuring nothing is the safe one: a mistake leaves a
capability missing, never open to everyone. Every rule here holds in every
mode, unless it says otherwise.

**The access token** — every server has one; the page and programs must send it
unless sign-in or `--no-auth` says otherwise below. A machine's loopback address
is reached by every account on that machine, so loopback alone keeps nobody
out.

- `serve start` makes 32 random bytes from the operating system's secure
  source, URL-safe, and writes them to `serve-<name>.token` (§ 4). The child
  reads the token from that file; it never travels on a command line or in an
  environment variable, which other accounts can read.
- The printed address carries the token in its fragment,
  `http://127.0.0.1:8000/#token=<token>`. A browser never sends a fragment to a
  server, so the token is in no request line, server log, proxy log or
  `Referer` header. The page reads it, keeps it in the tab's session storage —
  which belongs to this origin, port included, and is kept only by this tab,
  coming back only if the browser restores the tab — replaces the address so
  the token leaves the address bar and the history entry, and sends
  `Authorization: Bearer <token>` with every request it makes; a `#token=`
  arriving later, in a change of the fragment, is taken in the same way. Any
  request the server refuses for its token (401) returns the page to its token
  gate, whatever route it came from — never an empty page. A program does the
  same.
- For a socket, `start` prints the forwarding line to run on the person's own
  machine, `ssh -o ExitOnForwardFailure=yes -L 127.0.0.1:8000:<socket> <host>`,
  so a local port already taken by another program stops the forwarding instead
  of handing the token to that program.
- **No cookie is set in token mode.** Cookies are shared by every port of a
  host, and any page in the browser can make a request that carries them; a
  token sent only as a header cannot be ridden by another page or leak to
  another server on the same host.
- Every route requires the token except the page itself and its bundle, which
  hold nothing secret, the sign-in routes (below), a download's one-time
  address (§ 1), whose own token, made for one outcome, is good once and for
  a short while, and `GET /api/health`, which answers a client's nonce
  with an HMAC keyed by the token: `status` and `start` check the answer, so
  they tell their own server from another program on the address without ever
  sending the token. On a Unix socket the server also checks the connecting
  process's account (`SO_PEERCRED`) is its owner's. A request without the
  token gets 401 in JSON; the page then asks for it. A refusal at the door is
  the one refusal answer: `Refused` for who may not ask (401, 403), a
  `UsageError` for a request the door cannot take, each with its code and
  subject — `token` (`Authorization`), `host` (`Host`), `origin` (`Origin`),
  `content-type` (`Content-Type`), `nonce` (`nonce`); `size`, `route`,
  `method`, `body` and `range` (a `Range` past the file's end), each about the
  request's path; too many event streams open is `Busy`, code `streams`,
  about the stream's path. An HTTP error the door has no code for is a
  defect. What each refusal says is the page declaration's (`door`, § 8.1),
  never written in the door's code.
- The event stream is read with `fetch`, which sends the header; a browser's
  `EventSource` cannot.
- Tokens are compared in constant time. A restart keeps the token; `serve
  start` makes a new one; `serve stop` and a supervisor that gives up delete
  it. `status` prints it only for one named server. With sign-in configured,
  the token still serves the owner's own programs, as `Bearer`, and the page
  uses sign-in.

**Every request is checked**, in every mode:

- **Host.** The `Host` header must name the server: on TCP, the address it
  listens on — printed as `127.0.0.1`, never `localhost`, which another account
  can answer on `[::1]` — with its port, or `web.public_name` when it serves a
  public name; on a
  Unix socket, whose local port the person picks when forwarding it,
  `127.0.0.1`, `localhost` or `[::1]` with any port. Anything else is refused
  before any handler runs: a web page cannot reach the server by pointing a
  name of its own at `127.0.0.1`.
- **Writes** — every method but `GET` and `HEAD` — must carry
  `Content-Type: application/json` (an upload's apply, its file's declared type), and, when
  the browser sends an `Origin`, one equal to the origin the `Host` names, its
  scheme that of the TLS listener or, behind a trusted proxy, its
  `X-Forwarded-Proto`; `Origin: null` is refused. No CORS headers are sent and no `OPTIONS` route
  exists, so no other origin is ever allowed.
- **Size.** A request body is capped (JSON at 1 MiB; uploads at their own
  limit, below); a larger one gets 413 naming the limit.
- **Failed attempts** — a 401, a refused `Host` — are answered at once and
  logged, never delayed or locked out: a 256-bit token cannot be guessed, a
  delay would hold one of the bounded threads, and every local client arrives
  from the same address, so a lockout would let any page or account lock the
  owner out. The cap on event streams stays below the thread pool's size,
  checked when the server starts.
- **Errors** answer with the reason and nothing else: no path outside the
  project, stack trace or version string reaches a response. The
  full detail is in the server's log.

**Every response** carries:

```text
Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self';
  img-src 'self' data:; font-src 'self'; connect-src 'self'; form-action 'self';
  frame-ancestors 'none'; base-uri 'none'; object-src 'none'
X-Content-Type-Options: nosniff
Referrer-Policy: no-referrer
Cross-Origin-Opener-Policy: same-origin
Cross-Origin-Resource-Policy: same-origin
Cache-Control: no-store            (every /api response)
Strict-Transport-Security: max-age=31536000   (over HTTPS only)
```

The bundle contains no inline script or style element: the built page loaded
headlessly under this policy would not run with one (plan § 4, M7's remainder);
styles a script sets through the page's object model are allowed by
this policy. The browser validates nothing a schema could forbid: a value is
checked by the plan route, so the policy needs no `unsafe-eval`.

**HTTPS.** A server on the loopback address or a Unix socket, reached from
this machine or through an SSH tunnel, is carried encrypted by SSH and serves
plain HTTP. Any other address (`--host`), and any server with a
`web.public_name`, requires TLS, and the refusal says so:

- directly from PEM files (`--cert` and `--key`, or `web.tls` in
  `config.toml`; the command line wins): the key file must be this account's
  and readable by no one else, or the server refuses to start; TLS 1.2 is the
  minimum, with the standard library's default server context and its
  ciphers;
- or from a reverse proxy that terminates TLS in front of a loopback server,
  with `web.trust_proxy` trusting exactly one hop of its forwarded headers.
  `web.trust_proxy` and `--no-auth` together are refused.

**Sign-in** opens the page to a group, and requires HTTPS. With no
`[web.auth]` section in `config.toml` nobody signs in.

- A `[web.auth]` section names one or more identity providers (OpenID Connect)
  and an **allow-list** in which each entry names one provider's issuer and one
  account at it — its subject identifier, or an address that provider asserts
  as verified; a section without a non-empty allow-list is refused, since a
  provider alone admits anyone with an account there, and an address alone is
  trusted from any provider that will assert it. Everyone on the list acts
  with the server owner's account on this machine — reading the projects,
  preparing and running work, uploading files whose code runs in a reviewed
  job — so the list names only people the owner trusts that far.
- The flow is the authorization code flow with PKCE. Each provider has its own
  redirect address, and the provider is bound to the `state`; the `state`, the
  `nonce` and the PKCE verifier live, for the round trip only, in a cookie of
  their own — `__Host-` prefixed, `Secure`, `HttpOnly`, `SameSite=Lax` so it
  survives the provider's redirect back, a few minutes long, used once. The ID
  token's signature is checked against the provider's published keys (found
  through its discovery document) with the algorithms the configuration pins,
  and its issuer, audience, expiry, `nonce` and identity are checked against
  the round trip and the allow-list; femkit never holds a password.
- **Sessions are kept on the server.** The session cookie holds only a random
  session ID — `__Host-` prefixed, `Secure`, `HttpOnly`, `SameSite=Strict`,
  `Path=/`; the record in `<runtime>` holds the account, the idle timeout and
  the absolute lifetime. Signing out deletes the record, and the allow-list is
  checked again on every request — read again whenever `config.toml` changes,
  and admitting nobody while it does not load — so removing someone from it
  ends their session at once.
- Each apply records who made it in its event log ([`core.md`](core.md) § 6) —
  the signed-in account, or `owner (token)` — as each request does in the
  server's log.
- The sign-in routes (§ 1) need no token; they are how a session begins.
- The provider's client secret and the session-signing key are files in
  `<config>/secrets/`, under fixed names; the folder must be `0700` and each
  file `0600`, or the server refuses to start, naming the file. The session key
  is created on the first run.

**`--no-auth`** stops requiring the token on the routes; the token is still
written, so `start` and `status` still prove their server through the health
route. It is accepted only on TCP's loopback address — never on a Unix socket, which a forwarding opens to every account on
the machine it is forwarded to, and never with `web.trust_proxy` — and the
server says when it starts that every account on this machine can then reach
it.

**Uploads and downloads** are operations, `project upload` and `project
archive`, whose rules are [`projects.md`](projects.md) § 7's alone
([ADR 0031](../decisions/0031-managing-projects.md)). What the web adapter
adds: an upload's body streamed to the apply (§ 1), its request's project
and folder checked as paths inside the projects root, each opened without
following links, the body capped by `web.upload_max_mb`, 413 past it; and a
download's one-time address (§ 1). The page asks an upload's folder from the
choices the server gives (`Fill` choices, § 7.2), shows its plan, and sends
the body on the person's press. The page shows code as text inside JSON,
never as a document of its own. Built in token mode; sign-in and TLS stay
M7's remainder (plan § 4).

## 6. The page's framework

Built: the vocabulary (§ 7), the page declaration (§ 8.1) and the theme
(§ 10.1), the kernel, the views and the shell, a node's keys and their
fragments (§ 8.3), and the elements of § 9.2, the text editor,
`TextEditor`, among them. Not built: the elements `Keys`, `Confirm` and
`Busy` (plan § 4, G). The page is held to the
web discipline of [`../process/conventions.md`](../process/conventions.md)
§ 2.1, and to one
doctrine: **a view is a thin consumer of documents and elements; a missing
capability is work on the document or the element, never a workaround in the
view.**

```mermaid
flowchart LR
    subgraph server
      D["domains<br/>documents in the vocabulary (§ 7)"]
      R["registry layer<br/>the page declaration (§ 8.1)<br/>schemas for the page (§ 8.7)"]
    end
    subgraph page["frontend/src"]
      K["kernel<br/>client · action machine · page state"]
      E["elements<br/>the design system"]
      V["views"]
      S["shell"]
    end
    D --> K
    R --> K
    K --> E --> V --> S
```

The server owns every fact: the fields, kinds, operations and sentences, what
may be added and what may be done next, and the page's own structure (§ 8.1).
The page owns presentation: layout, elements and interaction.

## 7. The vocabulary — one data structure

Pydantic models in `femkit/core/view.py`. Every document the page renders, and
every answer of a route (§ 1) but two, is built from them; each is built in one
place, so a refusal's JSON, for one, exists once. The two: `GET /api/page`
answers with the declaration's own model, `Page` in `femkit/page.py` (§ 8.1),
and the event stream with the event log's lines as they are written
([`core.md`](core.md) § 6). The plan answer — a plan, its digest
and its text — and a run's start line — its operation directory and the steps
it runs (§ 1) — are built beside the plan and the steps they carry, in
`core/operations.py`, which the vocabulary sits below.

### 7.1 Help

`Help {sentence, manual}` — a sentence a person reads, and `manual`, the
chapter of the user manual that explains it, where it has one — `Chapter
{document, title, at, section}`, its file in `docs/manual/`, its title, `4 ·
Check it`, and, where the help names one, the section's anchor and heading
(`Help.of(sentence, manual)`, `manual` a chapter's file or
`<file>#<anchor>`) — never a contract or the plan
([`core.md`](core.md) § 2; [`../README.md`](../README.md) § 3.1 M5): the
page says the chapter, and the section where there is one, in the
declaration's sentences (`sentences.manual`, § 8.1), and `?` opens the
chapter in the document viewer, at that section. A
schema's description is a sentence and nothing else; a field's `doc`
annotation beside it, a contract's section, is the developer's, never shown.
The page shows one help at a time, so its link repeats nothing: a help of
a field or a key links the manual only where its field states its own place
there, `manual` — the chapter and the section that explain it beyond its
sentence, chosen field by field ([`core.md`](core.md) § 2); its sentence
never names it. A field with no such place says its sentence alone. The
command line and a template's comments name the chapter once, for the
whole command or file ([`core.md`](core.md) § 2). A table's column, which
knows no command, says its sentence alone (§ 7.5).

### 7.2 Action

`Action {label, call, shell, command, effect, fills, help, note, on}`
— something a person may do.

- `call` is an operation with its request, or `shell` a line for what is no
  operation: a shell's activation line, a scheduler's interactive command.
- `command` — the line the command line writes for it, built once by
  `core/commandline.py` and serialized with it: the page shows each step's
  line from it, and an `on` step only as that line, never re-implementing the
  mapping.
- `effect` — `reads`, `changes` or `removes` — from its operation's verb
  ([`api.md`](api.md) § 2), serialized with it: the page tones its button by
  it, `removes` as destructive, and asks before applying one that is not
  `reads`, as the command line asks consent; it decides neither.
- `fills` — each request field the action still needs, whole: a `Fill`
  {field, label, help, json_schema, example}, to type or choose it, and sent
  as the request takes it. Where what the field may take is narrower for the
  action's subject than its declaration, its `json_schema` says so, and the
  page offers that alone: the engines that can solve a study, a closed list
  of those names (`Fill.of(…, choices=…)`); the words a key takes in `config
  set`, one, or one for each item of a list ([`config.md`](config.md)
  § 3.2). Its `example` is a value the field takes — a word, or a list of
  words where the field takes several.
- `on` — the machine it runs on, by its record's name, where that is not the
  one the page or command line runs on: a surface writes it as a line for that
  machine, its paths — the request's fields declared `path` — from the
  project's folder, and never runs it here: the page draws no button for it.
  The command line writes, after the command, its note, then where it is
  typed — "on the machine X describes", "in the project's folder there" —
  then each value still to fill's example, said as one and written as words
  of a shell line, one for each of its words, so it runs as typed (`NAME
  e.g. gold_2`, `VALUE e.g. mpirun -np {ranks}`); a value to fill is written
  as what it asks for, never as its example.

**Every next step is an `Action`**: a refusal's and an issue's `next`, a state
machine's action ([`core.md`](core.md) § 7), a result field that holds a
command. The command line writes its `command`; the page draws a button where
it may run here, and the line where it may not. A request model lives apart
from its operation's code (`<domain>/requests.py`), so a check builds an action
without importing the operation that runs it.

### 7.3 Field

`Field {label, required, value, json_schema, help, set}` — one value as a person sees
it: a request's field in an operation's form, or a key an object may hold, in
the help beside its text. The page shows a part's detail as text (§ 8.3); the
person writes it.

- `value` is the TOML text the file holds, so a decimal stays the text it was
  typed as.
- `required`: whether what holds it must state it.
- `json_schema` is a self-contained JSON schema fragment of what it may hold: a
  quantity's carries its dimension and the unit table's symbols for it
  ([`core.md`](core.md) § 11); a closed list carries `enum`, so a choice is no
  separate part.
- One builder makes the fragments of a project's parts, joining each schema
  with what its formulation family and the property list declare, so a
  condition's parameters and a material's properties are keys like any other.
- `set` is the action that writes it, where one value is written alone — a
  setting of `config set`; none in a key's help.

A field that names another object is a port of its node
([`models.md`](models.md) § 11.2), never a field as well.

### 7.4 Issue

`Issue {severity, code, subject, label, message, file, line, key, right,
choices, next}` — one finding, one name everywhere ([`core.md`](core.md)
§ 10): `subject` the address, `label` what a person calls it, `message` a
whole sentence, `file`, `line` and `key` where the person opens it in their
editor — `line` for every finding at a key, the door reading it from the
file's own text, a TOML key's line as a Python file's — `right` the one value
that would be right, `choices` the values that would, `next` its actions —
operations that exist, never an edit of the person's file. **A fix never
chooses among alternatives**: where more than one value would do, it shows the
choices and leaves the value to the person.

### 7.5 Table

`Table {columns, rows}` built from its row model (`Table.of`; `Table.over` for
columns of several models): each column's label the field's short name — the
`title` its declaration gives, else its key, spaces for underscores — and its
help the field's description, shown on hover, naming no chapter: the chapter
that explains a table is its command's, which the command's help names
(§ 7.1); never a heading written
by hand in a `report`. A cell holds a value, or an `Action` — a row's own
next step. On the command line a graph is written as its tables: its nodes, its
wires, and each output holding a file with the line that opens it — headed, as
the banner heads the canvas (§ 2.2), by the project's own facts, its
description, each on a line of its own and never a column of the nodes'
table.

### 7.6 Graph

`Graph {nodes, wires, boxes}` — every diagram the page draws, one shape
([ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md)), a
block of a report (§ 7.7), built by the operation that derives it and drawn by
the one graph element:

- `GraphNode {address, family, kind, type, part, label, note, rank, section,
  state, shows, ports, issues, files, keys, facts, made_from, engine,
  actions}` — one field list for every node: `address` in the one grammar
  ([`projects.md`](projects.md) § 5); `family` — `part`, `object` or
  `stage` — and `kind` within it, as its declaration names it, so the mesh
  recipe (`part`, `mesh`) and the mesh stage (`stage`, `mesh`) are told apart,
  each its own icon; `type` its type within its kind where its declaration has
  one — a condition's, a source's; `part`, for an object, the address of the
  part holding it; `note`, the person's note as its file writes it — a part's
  in its own file, a definition's in its table — none where none is written,
  nor for a stage (§ 2.2); `rank` and `section` its kind's, as the layout declares
  them — an object's its part's ([`projects.md`](projects.md) § 4) — none for
  a stage; `state` in its machine's words, and `shows` its block word (below),
  for a part or a stage — none for an object; `files` each file it opens as,
  a `File {address, path, text, sha256, save}` — its text as the file holds it and its
  SHA-256, read once by the door, which a save sends back
  ([`projects.md`](projects.md) § 7): a part's, a component's contract and its
  script — an object none of its own: the page shows its part's, the node
  `part` names, so a file's text is sent once; `facts` what a person reads of
  it, each a `Fact {label, value, shows}` its operation builds, drawn
  generically — in `project graph`, what the project's files give: the
  project's description, as its file writes it; the cases a study's
  `study prep` makes now — or why it cannot — never how many are written,
  which is the translation's ([`models.md`](models.md) § 11.2); and a
  definition's value in the unit it declares — a computed one's as its function returned
  it — where one is at hand; what is built for a
  machine — a geometry, a mesh — is a stage's, shown by `study flow`, which
  knows the machine: a stage's environment and its calculation folder, their
  one home; each fact under the label `stages.toml`'s `shown` gives it, a
  part's as a stage's ([`workflow.md`](workflow.md) §§ 2.1, 3); `made_from`, for a stage, the addresses of the parts and the
  stages it is made from; `engine`, for a stage of a kind keyed by the
  engine — each block its plan composes, and what follows the solve — the
  engine whose stage it is ([`workflow.md`](workflow.md) § 2.1) — never read
  from its label; none for a geometry stage, which serves every engine, and
  none for any part: the description is engine-neutral
  ([`workflow.md`](workflow.md) § 1); the page shows the engine's tag only
  where it is given, and the command line's table writes what a node's
  ports name that is no node, and each fact a column under its label;
  `actions` its state's next steps.
- `GraphPort {name, side, accepts, many, names, file, actions}` —
  a field or an artifact the node takes or gives, typed by its declaration —
  a `ref` annotation ([`core.md`](core.md) § 2) or an artifact type
  ([`workflow.md`](workflow.md) § 2.2): `side` `in`, what it reads or takes,
  or `out`, what it gives — a component's groups, a stage's outputs; for a
  stage's output, `file`, its path in its newest run, which must be finished, and `actions`,
  the lines that open it.
- `Wire {source, source_port, target, target_port, type, address, key}` is
  one reference, or one artifact flowing, of the type both ends declare. It
  runs in one direction everywhere: from what gives or is named to what
  takes or names it. For example, it runs from a component's group to the
  condition on it, or from a stage's output to the stage that takes it.
  `address`, for a reference, is the address of the value that names it.
  `key` is that value's key within the naming part's file, as a finding
  names it. A component's groups are its `out` ports. Every field naming a
  group of the component a study pairs is an `in` port, typed `group`, as
  the component's are: a condition, a source, a recipe's size, a group an
  observable takes. A group an observable takes is wired from the
  component of each study its part reads. The part names its studies. Its
  pairing is its own, whatever study is in view. A group a
  physics or a recipe names is wired through the study's pairing
  (`project graph --study S`, the page's study context). Without a study,
  it is drawn unwired.
- `Box {address, label, kind, members, serves}` is a grouping folder, a
  case's stages or the study's geometries
  ([`workflow.md`](workflow.md) §§ 3, 5). It is called "box" because
  "group" names a geometry's named group. Boxes of one kind never overlap.
  The study's geometries lie in a box of kind `shared`. Its `serves` is
  the case boxes, and its address is theirs joined by `+`. The page draws a
  grouping folder's box as a tag on each card it holds, never as a frame
  around them (§ 2.2). A case's box and the study's geometry box are the
  study's jobs ([`workflow.md`](workflow.md) § 5). Each carries its job's
  state's word and its launch, none before prep. Each is what the Runs job
  chooser chooses, and its members alone are drawn (§ 2.2). This is not
  built yet (plan § 4, checklist item 14b).
- **One plain word per block**, a closed list declared once in the
  vocabulary, `Shows`
  ([ADR 0019](../decisions/0019-section-order-block-states-axes-together.md)):
  *up to date* — nothing to do; *needs update* — it is to be made, or made
  again; *needs attention* — the person must fix something first; *waiting* —
  it waits on something else: a stage it takes from, or its job; *running*;
  *failed*. Each state table of a thing drawn as a block declares its states'
  words ([`core.md`](core.md) § 7): a part's ([`projects.md`](projects.md)
  § 8), a stage's ([`workflow.md`](workflow.md) § 6), and a calculation
  folder's and its run's, which a stage past its own states is
  ([`jobs.md`](jobs.md) § 5.5). The page colors a block by its word alone, the
  same in every diagram — each word's color the page declaration's (§ 8.1) —
  and shows its own state beside it; the page's drawing of them is G's.
- **One relation between the views**: a stage's `made_from`. The page selects
  across the views by it alone — a stage's parts from it, a part's stages by
  the stages that name it; a stage's job is the box it lies in.

The description graph (`femkit/models/graph.py`) and the workflow graph
(`femkit/workflow/graph.py`) are built with these models; the page's drawing
of each, its icons, its block colors and its layout, is G's.

### 7.7 Report

`Report {blocks}` — what a result shows a person, as data: each block a
`Text` (one line a person reads), a `Code` (text a person copies as it is),
a `Table` (§ 7.5), a `Graph` (§ 7.6), or a `Next` (a heading and its
actions); a result's issues follow its blocks. `report` is a field of every
result's schema, computed from its fields, so the page's type is generated,
never written. A result builds its report from its own fields and decides
nothing ([`api.md`](api.md) § 2.3); a plan carries the outcome it foresees,
status `planned`, where its operation declares one — never saying a thing is
done — its steps beside it, each heading said once above the steps under it
([`api.md`](api.md) § 3), and an operation whose outcome is not known
before it runs shows its steps alone; prep's Preview the whole of what prep
would write, as the earlier tool's Preview is "the one prep entry, stopped
before the save". The command line writes a report as text — a graph as its
tables — the page draws it: one renderer each, so a new operation's result
shows on both with no code of its own on either.

## 8. What the server declares

### 8.1 The page declaration

`femkit/data/web/page.toml`, under schema, served at `GET /api/page` with
what is derived when it loads beside it, never written in the file: the
groups of operations and the family each address names (`page.Page` — the
file's model `PageFile`, then `groups` and `addressed`):

- **the app**: its name, its tagline — one sentence — and its mark;
- **the workspaces**, in order: key, title, icon, tagline, help, the operation
  whose document it shows and the context it needs, and its **panels** — each
  a read-only operation's document and its context, or none, the page's own
  (the running operation's progress, from the events and tail routes, § 2.1),
  and what of its document it shows (`shows`): its report, or its issues
  alone (the Findings panel, `project check`'s findings without its parts
  table, which the graph already shows), refused for a panel with no
  document; or, for a panel with none, the parts its workspace's own graph
  lists (`parts`, the master list, § 2.2) — shown beside the document (the
  Project workspace's parts, issues, cases and progress) — Runs showing `study flow`
  for the study and the machine in view;
- **the groups of operations**: the one table of command groups,
  `femkit/data/groups.toml` ([`api.md`](api.md) § 6), which the command line
  reads too — each group's title, icon and accent token, in the order the
  table lists them, the person's order of work: project, materials, study,
  cases, jobs, environments, settings, the server, the page, definitions,
  femkit's own — never written in page.toml; the page separating them
  visually (§ 10.2), never a list of operations written in page code; each
  group's icon among the icons the page imports from the icon set (§ 8.7),
  and `page.load` holding its accent to a colour of the theme held to a
  contrast, refused at the table's file;
- **the context**. The contexts are these:
  - project;
  - study;
  - `engine`, the engine a study's stages are for. It is the Runs
    workspace's, since `study flow` names its engine, and it is required
    (`models.requests.engine`, [`models.md`](models.md) § 11.1). Its
    choices are the engines that can solve the study chosen, by the one
    rule `solvers`.
  - `target`, the machine a study's stages are for. Its choices are
    `job machines`'.
  - `job`, the job a Runs drawing shows. Its choices are the job boxes of
    `study flow`'s graph for the study, engine and machine chosen (`Box`,
    § 7.6). The page draws the chosen one's members from the graph it
    holds. `job` is never a request field. Where nothing is chosen, the
    page chooses the first without asking (`first`, a context's flag,
    declared in page.toml). This is not built yet (plan § 4, checklist
    item 14b).

  Each context is declared with these:
  - the operation that lists its choices (`choices`, the field of its
    result holding them, `rows`). Or, for a context whose choices follow
    another's choice, the context it is `within`. Its choices are then the
    list the row chosen there holds under `rows`. For example, `engine` is
    within `study`, and its choices are the `engines` of the study's own
    row of `study list`. The context it is within is a context it depends
    on, whose own operation lists its choices. Each is checked at load.
  - for such a context, what its chooser says where the row chosen there
    holds none, and why (`empty`). This is required of such a context. The
    engine's says that no engine's plan makes the mesh the study's recipe
    asks for at its cases' geometry orders, by the one rule `solvers`.
  - what it depends on. A change of it clears the choice.
  - where the request field has a default, the word its empty choice shows
    (`unset`: `target`, "this machine").
  - where a row may open nothing, the row key holding whether it does
    (`opens`: the project's `there`, false for a demo not placed yet). It
    is checked at load to hold a yes or no. Such a row is offered by no
    chooser.

  A request field that takes a context carries the `context` annotation
  ([`core.md`](core.md) § 2). So a form opened in the Operations view
  starts from the context, and a document's actions, made for the context,
  carry it already. A workspace's `context` is what must be chosen before its document
  is drawn; the other contexts its request takes are choosers, optional; a
  context with one choice is chosen without asking;
- **a workspace's landing** (`landing`): before its context is chosen, what
  it offers as cards — the rows of the operation that lists a context's
  choices (`cards`, `project`), each its `detail` (its studies) and the word
  its row holds under the tag's key, said by the tag's template (`tag`: a
  demo and its state, `demo · {value}`), opening it on a click where its row
  opens (`opens`, above) — and a card for each declared value of the field
  that starts a new one (`starts`, `project new`'s `source`), each checked at
  load; a card's actions are no list of the declaration's but its row's own,
  built by the server (§ 8.6), under the row key the landing names
  (`actions`), checked at load to hold actions;
- **the breadcrumb** (`breadcrumb`): its first step's word, `Projects`, and
  what it does, the separator, each a word of the declaration, the
  context whose choice its second step shows — the project — the
  workspace its first two steps lead to, the one whose landing lists that
  context's choices — the projects list — and the word its last step says
  for a workspace where not that workspace's title (`titles`: the Project
  workspace's `Parts`, the person's mockup; ADR 0031), each checked at
  load;
- **the kinds' icons**, one for each part kind, object type and stage kind,
  keyed by the node's `family` and `kind` (§ 7.6) — an icon tells a kind,
  never a color: the one home of a node's icon, which its card, its
  inspector and its entry in the parts' list each show;
- **the block words' colors**, a design token for each word of the
  vocabulary's closed list (§ 7.6), a word without one refused — the tokens
  themselves `theme.toml`'s (§ 10.1);
- **the schemes** — light and dark: the system's, first and the default,
  and each scheme `theme.toml` declares (`schemes`), each its name and icon
  (§ 10.2); the attribute that carries the choice generated, never written
  in code — "theme" names the design-value file alone;
- **the person's theme** (`theme`): the read-only operation the page asks
  once it holds its token for what the person's theme changes, `config
  theme` (§ 10.3), and the field of its result holding the text it applies
  (`sheet`), so the page names no field — each checked against the
  operations at load;
- **a file an outcome names** (`download`): the field of an outcome holding
  the one-time address the file is taken from, and the one holding the name
  it is saved under ([`api.md`](api.md) § 2.3; § 1), so the page names
  neither — each checked at load to be a field of the file outcome's model
  holding a text;
- **a page newer than its server** (`restart`): the operation whose line the
  page shows, to copy, where the server answers another digest than the
  bundle carries (§ 9.1) — `serve restart`, a verb femkit declares, checked
  at load — each server answering it as the line that restarts itself,
  naming its own port or socket; `says.server-older` and the words of the
  line's copy control (`controls.copy`) written into the bundle, since an
  older server's declaration may not hold them;
- **the families each workspace draws** (`families`), so following a stage's
  `made_from` opens the workspace that draws the address's family — the
  family read off the address by the first word of its form, as the
  declaration is served with it (`addressed`): derived when it loads from
  the layout's part kinds and the address grammar's made forms
  ([`projects.md`](projects.md) § 5), never written;
- **the outcomes**: each step outcome's word and colour token, a word without
  a colour or a contrast refused;
- **the categories of the canvas** (`sections`, `stages`). Each section of
  the layout has its colour, its shape and its own icon. The shape is a
  word of a closed list (`tab`, `square`, `round`, `notch`, `double`,
  `rounded`). The legend and the banner's count of its cards show the
  icon. None is missing, none is for what does not exist, and each colour
  is held to its contrast. Each stage kind has the section it is made
  from, declared once, and its cards wear that section's colour and shape.
  The solve's section is the study's (the person, 2026-11-29: "the stage
  cards' shape follows its section as its colour does"). So a theme's
  colour of a section reaches the stages made from it, and a stage's icon
  is its kind's (above). **What a wire carries** (`wires`): each part kind
  and artifact type a wire may carry has its colour token. A wire takes
  the colour of the key its type is, and never of a key its type only
  begins with. **The tags** (`tags`) are the colours a box's tag takes in
  turn. **The canvas's reading of the layout** (`canvas`) is the part kind
  that is the master list, listed and not drawn (`listed`, the project
  kind), and the object kinds drawn as cards of their own (`cards`, the
  definition). Each is refused where the layout declares no such kind;
- **the gate and the addresses**: the token gate's words, icon and mark, and
  the page's own addresses (the bundle, the documents) and its API's
  routes (§ 1), each its path under the API's (`addresses.api`), a part a
  request fills written `{name}` — `{name:path}` where it may hold a `/` —
  the one home of the routes' grammar, which the page, the web adapter and
  its door each read; the health route alone the server's own protocol's
  (`server/protocol.py`), since `serve start` and `status` ask it, checked at
  load to lie under the API's path — written by `schema docs` into
  `frontend/src/generated/bundle.json`, so the bundle carries them before any
  token;
- **the door's words** (`door`): what the web adapter and its door (§ 5)
  answer each request they refuse, by what it refuses, each sentence's
  placeholders checked at load, and what the page's address says while the
  page is not built — no sentence of theirs written in their code;
- **the documents' first** (`documents.first`): the document the viewer
  opens on;
- **the action machine** (`action`): its states, what each shows and offers,
  and each event's move (§ 9.1);
- **the notices**: how many stay in the stack; and the templates the page
  writes its own words with (`line`, `copies`, `labelled`);
- **the lists of sentences** (`sentences`): how a wire clicked, a port of an
  opened block and a help's place in the manual (§ 7.1) are said — each a
  list of templates over the fields of `Wire`, `GraphPort` or `Chapter`, the
  first whose every placeholder the one said fills; refused at load where a
  placeholder is no text field of its model, or the last template of a list
  cannot be filled by every one it says; the legend's words and the
  reset-layout control;
- **the severities**: each finding's severity, its word, icon and colour
  token;
- **the controls and the page's sentences** (`controls`, `says`): every word
  the page says of its own — a button, a label, an empty list, a note's
  pencil, the banner's fold — so no sentence is written in its code (§ 11);
- **a workspace's first step** (`first`): what the hero offers before there
  is anything to show (§ 10.2);
- **the shortcuts**: each key and the page's command it runs — `cancel`,
  closing what is open: a menu, the legend — bound by the kernel
  (`kernel/keys.ts`) to whatever element is open, never a key named in an
  element's code;
- **the empty states**: what a workspace says before there is anything to
  show.

Adding a workspace is an entry here and one view (§ 9.3). Loading the
declaration refuses a part kind or object type of the layout without its icon,
an icon of a kind the layout lacks, and a workspace whose operation does not
exist.

### 8.2 Parts and object types, one layout

Each part kind — its folder, its file, its schema — and each object type inside
a part — its table, whether it is named, its place in the chain's order — is
declared once, in the project layout ([`projects.md`](projects.md) § 4); the
door, the graph, the checks and the page all read it. A kind is told by its
icon (§ 8.1) and placed by its section; a block is colored by its word alone
(§ 7.6), so no style names a kind or a state.

### 8.3 Text, its help, and templates

Each node carries its **text** — its part's file as it holds it, comments
kept, or the value's TOML — and its **keys**: a `Field` for every key it may
hold, built from the schema and, for what a formulation or the property list
declares, from those, by one builder of fragments — the very fragments the
loader's schema states (`schema.fragment`; `view.Field.keys`, from
`checking.keys`, each part module's `REGISTERS`' `keys`). A key's `key` is its dotted
path as a finding names it — each entry the text writes, or shows commented
out, by its own path — and its fragment carries `enum`, `unit`, `dimension`
(base unit to power) and `units` (the symbols the unit table reads for it).
The editor's help on hover and its suggestions are these and nothing else
([ADR 0024](../decisions/0024-codemirror-text-editor.md)); a file's language
— TOML, Python — is the declaration's, by its name's pattern (`editor`).

The **templates** are femkit's project templates
([`projects.md`](projects.md) § 7): whole, working projects, each key with its
help as a comment. The page shows each template's parts to copy into a file of
the person's, and `project new` copies one whole
([`models.md`](models.md) § 11.1); no value is asked for field by field
([ADR 0015](../decisions/0015-the-persons-files.md)). Built: the templates,
a node's text and its keys with their fragments (`project graph`), each
key's help on hover in the text editor and its allowed values suggested as
the person types; the help of a key a declaration states (`declared`,
[`core.md`](core.md) § 2). Not built: the palette of each template's parts
to copy (plan § 4, G).

### 8.4 The way through

The project's next step — its first error in the chain's order, else the
parts' next steps ([`projects.md`](projects.md) § 8) — stays in view with its
actions.

### 8.5 What the page writes

A file the person wrote only through the text editor's save, exactly as
typed ([`projects.md`](projects.md) § 7), its plan the change's impact — what
it breaks, which promise it breaks, what it makes impossible, which stages
are made anew — shown before it writes ([`workflow.md`](workflow.md) § 10);
otherwise only what an operation produces — cases, runs, results — each shown
as its plan first.

### 8.6 Projects

`project list` lists the projects under the projects root, `paths.projects`
([`config.md`](config.md) § 3, [`projects.md`](projects.md) § 1), and `project new` creates one there, whole; `study
list` lists a project's studies. They are the context's choices (§ 8.1).
femkit's demos are among them, a demo not placed yet too, and the landing's
project cards — `project list`'s rows — show which are demos, and a demo out
of date — femkit's template changed — or changed by the person, each with its
state's next step as its action, `project demos` or `project demos
<template>`, its plan shown first
([`projects.md`](projects.md) § 7): the row's `demo`, its state in its
table's words, a word on its card by the landing's `tag` (§ 8.1); a demo
not placed yet has no folder to open, its row's `there` false, so its card
offers its actions alone and no chooser offers it (`opens`, § 8.1). Each card carries its row's own
actions, which the server builds from the project folder's table
(`project_folder.toml`, [`projects.md`](projects.md) § 7) as it builds a graph
node's (`GraphNode.actions`, § 7.6) — copy, rename, move to the trash,
download as a zip, upload, or a demo's next step — and the page draws them
with the one `Actions` element (§ 9.2), branching on no kind of project;
each is shown as its plan first and applied on the person's press, as
every changing action is (§ 9.1). The trash's entries are listed by
`project list --trash`, each with its restore. A project's archive comes as
the browser's download once its apply ends. Built, its browser test not yet
(plan § 4, G); how a demo's card looks beyond its word, the person's mockup,
not yet either (plan § 4, G).

### 8.7 Schemas for the page

`schema docs` also writes the vocabulary's, the declaration's and the routes'
answers' JSON schemas, in their serialization form, into
`frontend/src/generated/` — committed, and checked as the reference pages are
([`definitions.md`](definitions.md) § 2.3). `web build` turns them into
TypeScript with `json-schema-to-typescript`; the icons the declaration names
become one generated module. No type of server data is written by hand in the
page.

## 9. The page's layers

Imports point down; each layer is a folder of `frontend/src/`; the review
holds it ([`testing.md`](testing.md) § 3).

### 9.1 Kernel

- **The client** (`kernel/client.ts`) — the only code that talks to the server,
  each route by the grammar the bundle carries (`addresses`, § 8.1),
  and the one reader of its answers: each comes back as ok, refused (with its
  next steps), defect (with its log), token missing, unreachable or unreadable
  — each said one way, never painted as data. One renderer draws the server's
  sentences: a command in backticks as code.
- **Never a blank window** — femkit rebuilt under an open page leaves a piece
  of the old page gone from the server: asking for it fails, and the page reads
  itself again, once for each build of it (`main.tsx`, `vite:preloadError`). A
  view that still cannot be drawn says so (`says.cannot-draw`), with its error
  and the control to read the page again (`controls.redraw`), in the shell's
  one holder around each workspace (`shell/Recover.tsx`).
- **A page newer than its server says so.** The page is rebuilt while a
  server started before still serves the older declaration and schemas: the
  bundle carries the digest of the declaration and schemas it was built
  from (`bundle.json`, § 8.1), and the server answers its own with the
  declaration (`GET /api/page`); where the two differ, the page draws
  nothing it cannot trust and says, in the declaration's words
  (`says.server-older`), that the server is older than the page, with its
  next step as a line to copy: `serve restart` naming the server that served
  the page — its port, or its socket — so it never restarts another; never
  failing to draw for a reason it does not say. The server's digest is the
  answer's `ETag`, computed when it starts from the declaration it loaded
  and the schemas its own code writes (`page.digest`, the function `schema
  docs` writes the bundle's with); the line is the answer's
  `Femkit-Restart`, the server's own, written when it starts by the command
  line's own mapping (`view.command`, `page.restart`) from the declared
  `restart` and the address it listens on — a header, since the page reads
  nothing of an older server's declaration; the sentence and the header's
  name are the bundle's own, generated from the declaration with the digest
  (`bundle.json`'s `older`), and where a server answers no line, the
  sentence stands alone.
- **The action machine** — one machine for every action, in every view,
  declared as a table in the declaration (`action`: each state with what it
  shows and offers, each event's move), run generically by `kernel/action.ts`
  and checked at load — every state reachable from the start, every run able
  to end:

  ```mermaid
  stateDiagram-v2
      [*] --> idle
      idle --> filling: values to fill
      idle --> running: reads
      idle --> planning: changes or removes
      filling --> running: reads
      filling --> planning: changes or removes
      filling --> idle: discard
      planning --> planned: the plan shown, its steps and its Preview
      planning --> filling: the plan asks for values
      planning --> applying: nothing to consent to
      planned --> applying: apply, with the digest
      planned --> idle: discard
      applying --> applying: started
      running --> done
      running --> failed
      applying --> done
      applying --> failed
  ```

  Every state but `idle` and `planned` may also end `refused`, `defect` or
  `lost` (the connection gone, or the stream ended without an outcome). Every
  change is planned, shown as its plan first, and applied with one press, with
  its plan's digest.
- **The page state** (`kernel/state.ts`) — one store: the context, the
  workspace, the selection, the open drawer. The address mirrors the context,
  the workspace and the selection: a change of context or workspace is a
  history entry, a selection replaces the current one. Nothing is applied from
  an address, and an action is never in one.
- **One store** (`kernel/store.ts`) — what the page holds while it is open —
  the page state, the documents read again after a change, the dialogs open,
  the runs, the notices, the text typed and not saved, a plan's marks, the
  scheme — each a store of the one kernel primitive, read by a view through
  its hook and changed through its own functions, never a mechanism of its
  own.
- **The keys** (`kernel/keys.ts`) — each declared shortcut (§ 8.1) bound to
  the page's command it runs, for whatever element is open: an element says
  what it does on a command, never which key it answers.

### 9.2 Elements — the design system

One component for each, each with its stylesheet, its classes prefixed with
its name; every view uses these and nothing else. **Two tiers, one API
each**: an element that renders server data takes one model of the
vocabulary (§ 7) and the page's context — never a props shape of its own, its
words and behaviour from the model and the declaration (§ 8.1), never a
literal; a **primitive** takes a small closed set of options and no server
data. The page derives nothing the server holds — an operation's group,
command words and fills come in `/api/operations`, a result typed as what the
page reads of every result (`Shown`: report, issues, status), a run's progress
as the event log's fold, a stage's facts built by `study flow`. `Keys`,
`Confirm` and `Busy` are not built yet (plan § 4, G).

| element | renders | is |
|---|---|---|
| `Report`, `Text`, `Code`, `Table`, `Next` | a report and its blocks | a result as data; a table's columns' help on their heads |
| `ActionButton`, `Actions` | an `Action` | any action: its fills asked, then the action machine — one `Flow`, in a dialog or inline in the Operations view, its outcome kept until the person closes it; in a list, actions of one label one press with their count, opening a menu of each one's `command` and machine; an operation the page does not offer drawn as its command line to copy |
| `Issue`, `Issues` | an `Issue` | a finding with its next steps, at its file's line; in a list, findings of one severity, code and message one, with their count and their subjects on demand |
| `Graph` | a `Graph` | The node editor, for every diagram of § 2.2–2.4. A card is made from a graph node. It has a title bar in its group's colour, its kind's icon and its name. Then its kind, state badge, engine and tags stand on one line. Its named slots are always shown, each dot on the edge facing its wires' other ends. Its objects are rows. An object kind `canvas.cards` names is a small card of its own. The kind `canvas.listed` names is never drawn, but listed (`Parts`). Every `Box` is a tag on the cards it holds, never a frame. A node's note is one line under its name, after the declaration's pencil, cut short and whole on hover. The listed part's banner is fixed at the canvas's top-left while the canvas pans and zooms. The banner shows the part's name, note and facts, and each section's count. A fit stands the whole below the banner. The banner can be folded to the part's name. Each wire is on one card at each end. A card carries more than one of its node's wires only when its node has fewer cards than wires, and every card carries one before any takes a second. The shortest such assignment in all is chosen, and chosen again as cards move. Wires are smooth curves from slot to slot, coloured by their `type`, each ending at its input's triangle. Every marker is inside its card's border: an output is a round dot, and an input is a triangle pointing in. A legend shows the colours, each in the declaration's words. Every card is dragged freely, and the curves follow. The editor pans and zooms, and has a minimap. Clicking a wire lights every wire under the click and their ends, dims the rest, and says each by the first `sentences.wire` template it fills. A second click lets them go. Selecting a card, or Tab to it, lights its wires and neighbours. The pointer passing over a card or a wire lights nothing (the person, 2026-11-27). |
| `Inspector`, `Fact` | a `GraphNode`, a `Fact` | the selected node: its note, whole; its text, its facts, its findings, its actions |
| `Parts` | a `Graph` | the master list beside the canvas: the listed part at its head, then every drawn card's node by its section, each in its category's look with its state and its findings counted; a press selects it and brings its first card into view |
| `TextEditor` | a `File` and its node's keys | a file's text, read-only where shown and plain text where edited, on CodeMirror 6 ([ADR 0024](../decisions/0024-codemirror-text-editor.md)): each finding at its line and key, each key's help on hover, its allowed values and the keys the part may hold suggested as the person types — the file always exactly what was typed; its save shows its plan — the change's impact — before it writes ([`workflow.md`](workflow.md) § 10) |
| `Field` | a `Fill` | one request field from its schema fragment: text, number, choice, boolean, list, record |
| `Steps` | a list of steps | steps under their headings, each heading once above the steps after it that share it, the steps numbered on across headings ([`api.md`](api.md) § 3); the one way a list of steps is shown |
| `Plan`, `Progress` | a `PlanAnswer`, the event log's fold (`LogState`) | a plan's steps by `Steps`, each with its command, then its Preview and its findings; a run's steps as they go by `Steps`, each said as its start line states it (§ 1), the running step said |
| `Help`, `ManualPlace`, `Context`, `Chooser`, `Notifications`, `Document` | a field's help, a `Chapter`, a `ContextPart`, a run's end, a document | a sentence on hover and on focus of its `?`, which opens its place in the manual, where it names one — the chapter, at its section — in the document viewer; that place said in the declaration's `sentences.manual`, in a help and beside a key in the text editor alike; the context's choosers, one with no choice to offer saying its `empty`; the one stack of what applied and what failed; a document of the viewer |
| `Keys` | a node's keys | the help of every key an object may hold; not built yet |
| `Button`, `Press`, `Entry`, `Tile`, `Input`, `Search`, `Switch`, `Trail`, `CopyLine`, `Icon`, `Tabs`, `Dialog`, `Drawer`, `Card`, `Badge`, `Empty`, `Banner` | — (primitives) | a press — primary, quiet or danger; a press with no frame of its own — a link, a step, a place in a file, the way to the documents; one entry of a list, the one chosen marked, a tone's mark beside it; a card to press, its actions at its foot; the one text, number, choice or file input; the one search field; one of a few choices, each an icon; a trail of steps, the last where the page stands; a line to copy, with its Copy control; an icon the declaration names; one tab strip, one tab stop, the arrow keys; the one dialog, never the browser's; a side panel on a narrow screen; a surface; a word toned by its ancestor's binding; what to do first; the mark, name and tagline |
| `Confirm`, `Busy` | — | the one confirmation; one cover for a long action; not built yet |

### 9.3 Views

One `Workspace` view for every workspace that shows a document — Project and
Runs are its declarations — and Operations and Documents. A view holds no
form, table, plan, error or request code, and no style but its arrangement;
adding a workspace is its entry in the declaration alone.

### 9.4 Shell

The banner, the breadcrumb (§ 2.2), the workspaces from the declaration, the scheme switch, the token
gate — its words, icon and mark from the generated bundle, before any token
(§ 8.1) — the flows' dialogs, the notifications, and the drawers on a narrow
screen. The context's choosers are elements (`Context`), imported downward.

## 10. Styles and look

### 10.1 Five layers

| layer | owns |
|---|---|
| `femkit/data/web/theme.toml` | every design value, declared once under schema (`Theme`, in `femkit/definitions/theme.py` below every domain that reads it, with its one writer of the tokens as custom properties; `page.py` keeps only the bindings page.toml declares; `schema check` loads it): under `color` a palette scale, `[color.named]` — each named colour, its light and its dark, each with its help, one sentence saying what it colours, the comment directly above it, a colour without one refused — the opacities, and the pairs held to a contrast — a text on its surface 4.5:1, a graphic 3:1 — refused at load below it; `space` on the 4px grid, refused off it; `size`; `type`; `motion` — durations, easings, and which timings reduced motion leaves; `layer` — each layer's z-order and its shadow; `layout` — the content's minimums; with the group, block-word and severity tokens the declaration names, a name it lacks refused; the one place a value changes |
| `frontend/src/generated/tokens.css` | generated from `theme.toml` and the declaration by `schema docs`, with the page's other generated files (§ 3) — each value a custom property, `--color-*`, `--space-*`, …, both schemes, and the bindings of `data-shows`, `data-group` and `data-severity` to `--shows`, `--group` and `--severity`, so no page code names a colour — never written by hand: the reference test refuses one that differs from what they give; nothing else. The person's theme is laid over it when the page loads, by the same writer (§ 10.3) |
| `styles/shell.css` | the page: body, the banner's place, the workspace bar, `main` |
| `elements/<element>.css` | one element each, its classes prefixed with its name |
| a view's sheet | arrangement only |
| anywhere else | nothing: no inline style, no raw colour outside `tokens.css` |

**No magic number**, in a stylesheet or the page's code: every length, colour,
duration, z-order and breakpoint is a token of `tokens.css`, read by its
name; a component's sheet holds tokens and arrangement only, and the page's
code no literal size, colour or timing. The page's code is modules by layer
(§ 9) — the kernel's data, state and client; the elements' one API; the
views' composition — each function doing one thing, used by every caller
that needs it, never copied. Spacing is a 4px grid; one font family; focus is
one style, the page's (`styles/shell.css`) — a ring of one token's width and
colour around whatever has the keyboard's focus, or around the frame of the
one input inside it — never a focus style of an element's own; motion is short and honours reduced motion. A layout reflows by its content — grids with a
`min()` floor, container queries — and a screen-width breakpoint is derived
from the content's declared minimums, never chosen — computed by the page's
code from the `layout` tokens (`kernel/tokens.ts`, `measure`), since a custom
property cannot stand in a media query's condition. ELK runs in a worker file
the bundle ships, same-origin under the page's `script-src 'self'`. The
review holds the layers.

### 10.2 Look

- **Two schemes, light and dark, switched by the person** — a control in the
  top bar with three choices: light, dark, and the system's — the system's
  the first default; the choice remembered in the browser alone, never on the
  server. Both schemes are one set of tokens (§ 10.1), each value given for
  both, so no element knows a scheme; every pair of a text and its surface, and
  every block word's color on its block, meets WCAG AA contrast in both.
- **A designed palette**: a neutral scale for surfaces and text, one primary
  accent, each group of operations its own accent (§ 8.1) — the project's
  parts, a study's prep and flow, materials, environments, jobs, the server —
  and the block words' colors, each a token, harmonious in both schemes, so
  the groups read as separate bands wherever they are listed, each with its
  title and icon.
- **The icon**: femkit's one logo, `docs/assets/femkit.svg` — the README's
  and the repository's — copied into the page as its mark
  (`frontend/public/mark.svg`) by `schema docs` and checked against it, so the
  two never differ: the banner's mark, the page's icon and the documents';
  legible at the browser tab's size and in both schemes.
- **A hero banner** at the top of the Project workspace before a project is
  chosen, and of the landing page: the mark, the name, the tagline from the
  declaration and the first step to take, over a gradient of the accent with a
  quiet depth effect; when a project is open, the banner folds into the top
  bar.
- **Visual effects** — soft elevation for surfaces, a hover and a focus state
  for everything that acts, short transitions between states — each a token,
  every motion honouring reduced motion.
- Icons from the Lucide set, named by the declaration; a block's color the
  token of its word, as the declaration gives it (§§ 7.6, 8.1).

### 10.3 The person's theme

The page's look is the person's to choose — its colours, its sizes, its type,
everything the theme holds — with no rebuild of the page
([ADR 0029](../decisions/0029-the-persons-theme.md)).

- **One format, one model, the person's file over femkit's.** The person's
  `<config>/theme.toml` ([`config.md`](config.md) § 3.3) is written in
  exactly the format of femkit's shipped `femkit/data/web/theme.toml`
  (§ 10.1) — its palette, its colour bindings, its space, sizes, type,
  motion, layers and layout — and read by the one theme model, `Theme`, in
  `femkit/definitions/`; there is no second schema. It is user
  configuration, the `config` domain's to read ([`config.md`](config.md)
  § 1), through the model and the tokens' writer in `definitions/` — the one
  declared overlay of a shipped file by a person's
  ([ADR 0029](../decisions/0029-the-persons-theme.md)). It overrides only what
  it sets: the theme the page draws is the shipped one with the person's
  file laid over it, table by table and key by key — `[color.named]
  section-mesh = { light = "#0072b2" }` changes one colour in one scheme, and
  every key it does not set keeps femkit's. A key the shipped theme does not
  hold is an unknown name.
- **Checked, each entry on its own.** The file is read by the core's one
  TOML reader ([`core.md`](core.md) § 2) and the merged theme checked by the
  theme model: a name the shipped theme does not hold is a finding at its
  key — "`section-msh` is no colour here; did you mean `section-mesh`?"; a
  value the model refuses — no colour, off the space grid, no opacity — a
  finding at its key; each with its line. An entry with a finding is left
  out, femkit's value kept there, every other entry still taken; a file that
  is not TOML lays nothing, a finding `not-toml`, and one that is not UTF-8
  text nothing either, a finding `not-text`. A contrast pair (§ 10.1) the
  person's values put below its minimum is a warning naming both and the
  ratio, and the theme is used as written — the person's choice.
- **One operation, both surfaces.** `config theme`, a read-only operation
  of the `config` domain ([`api.md`](api.md) § 2), reads the file when asked
  and answers what the person's file changes — each value it sets that
  checks — the custom properties' text, `--color-*`, `--space-*`, `--size-*`
  and the rest, under the selectors `tokens.css` gives each scheme, written by
  the one writer of the tokens, the one `schema docs` writes `tokens.css`
  with, and the findings: its report a table of the values and the findings,
  which the command line prints. The page asks it once it holds its token —
  the operation page.toml names for it (`theme`, § 8.1), never one named in
  the page's code — as it asks any read-only operation (§ 1), applies the text as a sheet of
  its own after `tokens.css` (`kernel/styles.ts`, `adopt`, which the page's
  policy allows, § 5), and shows the findings as a notice; until then it is
  drawn in femkit's theme. A change to the file shows at the page's next
  load: no rebuild, no restart. A size the person changes can crowd the
  page; the layout's breakpoints are read from the tokens as they then stand
  (§ 10.1, `measure`).
- **Two templates to copy.** `config init` writes, where absent or
  differing ([`config.md`](config.md) § 3.2), `theme.toml.default` — femkit's
  whole theme, every entry commented out under its help, as a template shows
  a key it leaves unset ([`projects.md`](projects.md) § 7) — and
  `theme-colorblind.toml.default`, the shipped preset
  `femkit/data/web/colorblind.toml`, which sets only the colours it changes,
  each under its help; femkit never reads either. The person copies one to
  `theme.toml` to start from it, or deletes `theme.toml` to go back to
  femkit's own.
- **The colour-blind preset — its held sets read from the declaration.**
  Every colour that carries meaning by its colour alone is held apart from
  the others of its set, for a person with protanopia or deuteranopia, in
  each scheme, as [`testing.md`](testing.md) § 3 measures it: the sets are
  read from the page declaration's own declarations, never listed again —
  each section's colour (`sections`) — which the stages made from each
  wear (`stages`) — each wire's (`wires`) and each block word's (`[shows]`,
  the states, § 8.1) —
  and a case's tags join while their colour alone tells them apart; today
  each names its case in words (§ 2.2), so they do not. The preset holds
  every contrast pair of the declaration; it is a file of the theme's own
  format, read by the one theme model and loaded by `schema check`
  ([`definitions.md`](definitions.md) § 2.3).

## 11. Help and use

- Every element shows its `Help`; every workspace its tagline; every empty
  state what to do first; the project's next step stays in view with its action.
- The words are the server's — the schemas', the formulations', the
  declaration's — written by [`../README.md`](../README.md) § 3.2. The page
  names only its own controls, from the declaration.
- Every action has a key path; the shortcuts are the declaration's.
- A refusal names the field or the line it is about, and the form shows it there.
- A project is chosen from those under the projects root, or created there;
  the breadcrumb's first step returns to them from anywhere (§ 2.2).

## 12. Tests

- The vocabulary round-trips; every action a document offers plans against its
  operation; every template passes `project check`, and its comments are its schemas' help; the
  generated schemas are fresh.
- The page works on any project the server describes: served a project whose
  fields and kinds are renamed, it still shows them — the API's test
  of a page that names no field of its own.
- The page's discipline — no field, kind, operation, address or sentence named
  in its code, no `fetch` outside the client, no style outside `elements/` and
  the views' arrangement, no raw colour or number outside `tokens.css`, no
  hand-written type of server data — is held by review, never by a test
  reading the page's code ([`testing.md`](testing.md) § 3, the person's
  decision); what tests hold is data: the generated `tokens.css` against
  `theme.toml` and the declaration, each contrast pair computed from
  `theme.toml`, the theme and the declaration refused at load where a value or
  a name is missing; the colour-blind preset's sets of colours held apart
  under protanopia and deuteranopia and its contrast pairs met, and every key
  of each theme `.default` file `config init` writes a key of the theme
  under its help ([`testing.md`](testing.md) § 3).
- At each step of the page's work (plan § 4, G), every element is exercised
  in a browser, the Laplace project is shown in the page — every part, its
  help, its findings, its templates — and the step is reviewed independently
  against [`../process/conventions.md`](../process/conventions.md) § 2.1.
