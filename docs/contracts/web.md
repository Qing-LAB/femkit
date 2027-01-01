# Web contract — the server's routes, `serve`, and the page

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** the web surface. Its routes and access (`femkit/web/`).
Serving it (`serve`, the `server` domain). The page (`frontend/`): what the
server gives it, the one vocabulary that is written in, what the server
declares about the page, and the page's layers, state machines, elements,
styles and help

## The short version

| rule | § |
|---|---|
| Every route is derived from the operation registry. A request body is the request model and nothing else | 1 |
| A read's answer carries a tag of what it rested on. The page checks an answer it holds by that tag, when the page is shown again and while the answer is live, and the server opens no file while all of it stands. Refresh reads everything again | 1, 9.1 |
| The page is built from the registry, the schemas and the server's documents, never from a list of its own. It writes only through plan and apply | 2 |
| `web build` builds the page in the `web` environment, after `schema docs`, and `web test` runs its tests there. The built page is never kept in git: the commands that serve or test it bring it up to date first | 3, 4 |
| `serve` is a state machine observed from its lock and its pidfile. A supervisor runs the application | 4 |
| Every request carries the token. The page holds nothing the server did not give it | 5 |
| The page shows the project's parts as a flowchart. Each part's detail is its text: TOML, or a geometry script. The text is shown in a plain text editor, beside the help of every key it may hold, with its findings and the templates to copy. The page writes a file the person wrote only as they typed it there ([ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md)). The same graph element draws Runs: the stages one engine's route makes of a case, drawn without a machine, with the run facts of the machine chosen laid over them. Two drawings, never three | 2.2, 2.4, 8.3 |
| A view is a thin consumer of documents and elements. A missing capability is work on the document or the element | 6 |
| Everything the page shows is written in one vocabulary: help, action, field, finding, table, graph, report | 7 |
| The server declares the page's structure, the part kinds and object types, what may be added, and the next step. It hands the page the grammar the page speaks to it, routes and keys alike, and the page forms none of it | 8 |
| An operation of the command line alone is drawn on the page as its command line, to copy | 4, 7.2 |
| The page is a kernel, elements, views and a shell. It has one action machine, and one page state that the address mirrors | 9 |
| Styles lie in five layers, and every value is a token | 10 |
| The page's theme is the person's to choose: their `theme.toml`, in the shipped theme's own format, laid over it. The one theme model checks it. It is served and applied when the page loads, with no rebuild. A colour-blind preset is among the templates to copy | 10.3 |
| Every element carries its help, and every action a key path | 11 |
| Adding an engine changes no page file and needs no rebuild: what the page draws of an engine is served with the engine's own declarations | 8.1 |


The web surface has two parts. One is a flask application built from the
same registry as the command line ([`api.md`](api.md) § 6). The other is a
page that runs in the browser. Both live in the `web` environment
([`envs.md`](envs.md) § 3.1). The server runs on that environment's Python,
and the page is built with its Node.js. The control environment holds
neither.

Built:

- the routes and `serve`, in token mode;
- the page: its framework (§ 6), the Project workspace, Runs, the
  Operations forms and the documents. What is left of the page is marked
  where it stands (plan § 4, G).

TLS, sign-in and `--no-auth` are not built yet (plan § 4, M7's
remainder), and these rules hold when they are. A basic test checks that every registered
operation can be expressed this way: its request and result models produce a
JSON schema. [ADR 0009](../decisions/0009-web-front-end.md) gives the
reasons for the page's form.

## 1. Routes

| route | does |
|---|---|
| `GET /api/operations` | It lists every operation the page offers, with what the page needs to call it. |
| `GET /api/page` | It gives the page declaration, with its digest and the line that restarts this server. |
| `POST /api/<name>` | It runs a read-only operation, and answers its result with the tag of what the read rested on. |
| `POST /api/<name>/plan` | It plans a changing operation: request JSON in, plan JSON out. |
| `POST /api/<name>/apply` | It plans a changing operation again, and applies it where nothing its plan rests on changed. |
| `GET /api/download/<one-time token>` | It sends the file an outcome is, made as it is sent. |
| `GET /api/events/<subject>/<time>` | It streams an operation's event log, folded, each time it changes. |
| `GET /api/tail/<subject>/<time>/<step>` | It gives the last lines of one step's log. |
| `GET /api/health?nonce=<n>` | It says that the server is up, with a proof that it is this server. |
| `GET /auth/start/<provider>`, `GET /auth/callback/<provider>`, `POST /auth/sign-out` | They sign a person in and out, where sign-in is configured (§ 5). |
| `GET /api/docs` | It lists every document the viewer shows. |
| `GET /api/docs/<path>` | It gives one document, or an image under `docs/` (§ 2.3). |
| `GET /`, `GET /docs` and `/static/…` | They serve the built front end, `/docs` opening it as the document viewer. |

The sign-in routes are not built yet (plan § 4, M7's remainder).

#### The statuses

HTTP status follows [`api.md`](api.md) § 4.3, and a read's check adds one:

- 200 for a result, exit 0 or 1 (the body says `ok`);
- 304 for a read whose tag still stands, with no body;
- 409 for a refusal;
- 500 for a defect, with the log path.

#### The operations — `GET /api/operations`

`GET /api/operations` lists every operation the page offers
([`api.md`](api.md) § 2, `surfaces`). For each, it gives:

- its name, its routes, its description, its `effect`, its group and its
  command words (`core/commandline.py`);
- its `fills`, built by `Fill.of`, the one builder (§ 7.2);
- its request and result JSON schemas;
- its `choices`: for each request field whose values are declared data,
  the names declared now (`schema.choices`).

#### The declaration — `GET /api/page`

`GET /api/page` gives the page declaration (§ 8.1), loaded against the
operations the server serves.

- Its `ETag` is the digest of the declaration and the page's schemas, as
  this server's own code gives them.
- Its `Femkit-Restart` is the line that restarts this server (§ 9.1).

#### A read — `POST /api/<name>`

A read-only operation takes request JSON and answers result JSON. Its
answer carries an `ETag`, the tag of what the read rested on
([`api.md`](api.md) § 2.4).

To ask whether an answer it holds still stands, the page sends the same
request with that tag in `If-None-Match`.

- The server looks again at the times, sizes and inodes the tag stands
  for, and at the clock, and opens no file ([`api.md`](api.md) § 2.4).
- Where all of it stands, it answers `304 Not Modified`, with no body.
- Otherwise it reads anew, and answers the new result with its new tag.
- A tag it does not hold for this operation and this request is answered
  by a full read too.

#### A read's tag

A read-only route's answer carries a tag, a result's and a refusal's
alike. Two answers carry none: a defect, and the answer of a read that
rests on what no event shows, such as a read that started a process
([`api.md`](api.md) § 2.4).

- **It is weak**, `W/"<digest>"`: it promises the same files, not the same
  bytes. Its digest is `persist.canonical_sha256` of the operation, its
  request and what the read rested on. So two reads of an unchanged world
  give one tag.
- **It travels in the headers alone**, never in the body. The answer's
  `ETag` gives it, and the request's `If-None-Match` sends it back.
- **The server keeps what each tag stands for** in its memory, shared by
  its threads: each file and folder with its time, its size and its inode,
  as the read noted them, and each moment.
  - It keeps no answer and nothing read.
  - It is never read in place of a file: it only says whether to read
    again.
  - The store is bounded, and the oldest tag goes first.
  - A tag no longer held, or one from before a restart, costs one full
    read, never a wrong answer.
- **A check is answered `304`.** HTTP defines `304` for a GET or a HEAD.
  femkit's reads are POST only because their request is a JSON body, and
  they change nothing. HTTP's answer for any other method,
  `412 Precondition Failed`, would show as a failure in the browser's
  console at every check.

#### The apply — `POST /api/<name>/apply`

The apply takes `{"request": …, "digest": …}`.

- It plans again, and refuses with `PlanStale` unless the new plan's
  digest equals the one the person saw. The digest stays the same while
  nothing the plan rests on changed, since a plan holds no moment
  ([`api.md`](api.md) § 3).
- Then it applies. The apply runs to its end whether or not the page
  still reads.
- An apply that ends before any run starts is answered once: a refusal as
  any refusal, a defect as any defect, and an outcome as one JSON answer.
- Otherwise the answer is JSON lines:
  - As each run starts, a line
    `{"operation": "<subject>/<time>", "steps": […]}` gives its operation
    directory, the address `GET /api/events/…` and `GET /api/tail/…` take.
    It also gives the steps that run runs, as its own plan states them, by
    the IDs its event log names, each with the heading it stands under
    ([`api.md`](api.md) § 3).
  - An operation whose apply runs each subject apart runs once per
    subject, so a line stands for each ([`core.md`](core.md) § 6).
  - The last line says how the apply ended: its outcome, a refusal or a
    defect.

Two shapes of file are each the operation's own ([`api.md`](api.md)
§ 2.3):

- **An upload.** For an operation whose request declares an `upload`, the
  apply's body is the file itself, streamed, with its request and digest
  in the query. The apply is handed the stream beside its request. The
  body is read whole in the request's own thread, before the answer
  begins, and the answer is as above. `project upload` is one.
- **A file out.** For an operation whose outcome is a file, the outcome
  carries a one-time download address beside the file's name and size.
  `project archive` is one.

#### The download — `GET /api/download/<one-time token>`

The download sends the file a `FileOutcome` is. The file is made as it is
sent, by its operation's `stream(outcome)`, and written nowhere on the
server ([`api.md`](api.md) § 2.3).

- It is sent under its name, with its exact length as `Content-Length`.
- **A short response reads as failed.** A cut connection ends it short of
  its length. So does a file that is shorter when it is read than when it
  was measured. So a short zip is never taken for whole.
- A file that is longer when it is read is sent cut at its measured size,
  and the operation's log names it ([`api.md`](api.md) § 2.3).
- **Its token is its credential.** The token is made for that outcome
  alone, and is good once and for a short while. So the session's token
  never stands in an address a browser may keep or log.
- A browser's download sends no header, so this route takes no session
  token (§ 5). Beside the health route, it is the one `/api` route that
  takes none.

#### The event stream — `GET /api/events/<subject>/<time>`

The event stream carries the event log of the operation in
`<state>/operations/<subject>/<time>/`: the log's fold, `LogState`, each
time it changes ([`core.md`](core.md) § 6). This is how a long apply's
progress reaches the page.

- The stream ends when the operation ends or is found interrupted.
- The address's first part is its subject's name, or the operation's
  name where it has no subject or several, as its operation directory is
  named ([`core.md`](core.md) § 6).
- The address must keep its grammar ([`core.md`](core.md) §§ 5–6), and lie
  inside `<state>/operations/`.

#### The tail — `GET /api/tail/<subject>/<time>/<step>`

The tail gives the last lines of that step's log, for the running step's
live line. The step is one the operation's event log names, and its log
lies inside the operation directory. The address is checked as the event
stream's is.

#### The health route — `GET /api/health?nonce=<n>`

The health route answers that the server is up, with an HMAC of the
client's nonce, keyed with the server's token. The HMAC proves the answer
comes from this server, without the client sending the token. It is the
one `/api` route that needs no token at all (§ 5).

#### The documents — `GET /api/docs` and `GET /api/docs/<path>`

- `GET /api/docs` lists every document the viewer shows: the repository's
  own Markdown files (§ 2.3).
- `GET /api/docs/<path>` gives one of them, with its text and its
  headings, each heading with its link anchor. Or it gives an image a
  document shows, as data. Any other path is 404.

#### A request body

A request body is the request model and nothing else. No field takes
executable text, a shell fragment, an environment variable, or a path
outside the folders the operation names.

The one exception is `project save`'s text: a file of the person's,
written exactly as typed and never run by the save. A component's geometry
script is such a file. It runs only in its geometry stage's run, its
contract checked before and after ([`geometry.md`](geometry.md) §§ 2–4;
[ADR 0013](../decisions/0013-geometry-scripts.md)).

## 2. The front end

- **Built from the registry and the schemas, never from a list of its
  own.**
  - Forms are rendered from the JSON schemas.
  - Every diagram is drawn from the `Graph` document its operation
    returns, `project graph` or `study flow` (§ 2.4). The port types and
    the statuses come from that document.
  - So adding a field, an operation or a node kind changes no front-end
    code.
- **Writes only through plan and apply, and a file the person wrote only
  as they typed it.**
  - The person writes a project's files as text, in their own editor or in
    the page's text editor. The editor's save, `project save`, is an
    operation like any other. Its plan is the change's impact
    ([ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md)
    decision 6; [`workflow.md`](workflow.md) § 10).
  - Everything else the page does, such as prepping a study, is an
    operation too. It is shown as its plan first, and applied with its
    plan's digest (§ 9.1).
  - Where a node is drawn is no project data at all (§ 2.2). The page
    holds no state the files do not.
  - An upload is a write the person asks for. It puts one file into a
    folder of the project that the person picks. Its plan is shown first,
    and a file already there is replaced only on the person's confirmation
    (§ 5; [`projects.md`](projects.md) § 7).
- **Code is a file.** The page never runs code typed into a form. The
  person's code lies in three kinds of file:
  - A geometry script is a file of its component. The page shows its text
    as it shows any part's, and never runs it
    ([ADR 0013](../decisions/0013-geometry-scripts.md)).
  - A customization is a file of the person's under `custom/`. Each of its
    files' SHA-256 is recorded in its solve's record, and the page shows
    that hash ([`models.md`](models.md) § 8.2). Customizations are not
    built yet (plan § 4, M8).
  - The project's `definitions.py` runs where the command line runs it
    ([`models.md`](models.md) § 3). A save never runs it
    ([ADR 0022](../decisions/0022-one-prep-step.md) decision 6).
- **Fields are viewed in ParaView**
  ([ADR 0002](../decisions/0002-paraview-visualization-boundary.md)). The
  page shows numbers, tables, and where the field files are.

### 2.1 Views

| view | shows | acts through |
|---|---|---|
| operation | Any operation as a form, its plan and its outcome (§ 9.2). | the routes of § 1 |
| project graph | The flowchart: the project's parts and their references, with the findings on each node (§§ 2.2, 2.4). | `project graph`, `project check` |
| node | The selected part's text in the text editor, beside the help of every key it may hold and its findings (§ 2.2, *The inspector*). | `project save`, with the file's digest when opened |
| review | `study prep`'s preview: every value, case, stage and job's fit ([`models.md`](models.md) § 9.6). | apply with the digest |
| progress | An operation's steps as they run, and the last lines of the running step's log (§ 9.2). | `GET /api/events/…`, `GET /api/tail/…` |
| workflow | Runs: one job of the study's workflow for the engine chosen, with the chosen machine's run facts laid over it (§§ 2.2, 2.4). | `study flow`, `study prep`, `job launch`, `job list`, `job cancel` |
| stage | The selected stage's kind, its contract and its run part (§ 7.6). | `study flow`, `job status` |
| results | The result tables, and where each field file is, for ParaView. | the result operations |
| documents | The repository's documents, in a tab of their own (§ 2.3). | `GET /api/docs…` |

#### The review

For a solve stage, the review also shows its input line by line, each
line's origin above it. Each line's outcome and the solve's command are not
built yet (plan § 4, T, slice 5), nor each customization with its hash
(plan § 4, M8).

#### The stage view

The stage view shows:

- the stage's inputs, its outputs and their types, its program and its
  check;
- in its run part, the line that opens its stage folder (§ 7.6), its files
  with the lines that open them, its run's log and the monitor's readings;
- for a solve held back by a line `unsupported`
  ([`translation.md`](translation.md) § 5), that line, among its facts
  (§ 7.6).

Its program, its check, its log and the monitor's readings are not built
yet: a stage's node carries none of them (plan § 4, item 21). The
customization that covers a held-back line, offered as its next step, is
not built yet (plan § 4, T).

#### The results view

The results view is not built yet (plan § 4, item 21). A result operation
is run from its form under Operations.

### 2.2 Layout

The page has three workspaces, **Project**, **Runs** and **Operations**,
under one top bar. The documents open in a tab of their own (§ 2.3). The
diagram shows where each region stands, with the Project workspace in
view. The Project workspace holds the canvas and the inspector, and the
palette (below).

```mermaid
flowchart TB
    subgraph TOP["the top bar"]
        direction LR
        T1["femkit"] ~~~ T2["Projects › square › Parts"] ~~~ T3["[Project] [Runs] [Operations]"] ~~~ T4["◐"] ~~~ T5["Documents ↗"]
    end
    subgraph HEAD["the header row"]
        direction LR
        H1["Project"] ~~~ H2["project ▾"] ~~~ H3["study ▾"] ~~~ H4["(the next step)"] ~~~ H5["(Refresh)"]
    end
    subgraph BODY["under the header row"]
        direction LR
        subgraph CANVAS["canvas — the overview, or the detail inside a part"]
            direction TB
            TLB["(toolbar)"] ~~~ BN["square — its note, its description, its cards per section"]
            subgraph FLOW["the cards, wired by their references"]
                direction LR
                D["definitions"] --> C["component<br/>(script + contract,<br/>materials assigned)"]
                C --> PH["physics"] --> S["study"]
                C --> MR["mesh"] --> S
                S --> O["observables"]
            end
            BN ~~~ FLOW
            FLOW ~~~ NT["cards: their state, findings ● and, with a study, each group wired through its pairing; no frame round any card"]
        end
        subgraph SIDE["the side column"]
            direction TB
            TABS["Details · Master list · Findings · Cases · Progress"] ~~~ INS["the selected part's text, or its script<br/>beside the help of each key it may<br/>hold; its findings"]
        end
        CANVAS ~~~ SIDE
    end
    TOP ~~~ HEAD ~~~ BODY
```

#### The top bar

The top bar opens with a breadcrumb, `Projects > <project> > <workspace>`
([ADR 0031](../decisions/0031-managing-projects.md) decision 1). Its words
are the declaration's (§ 8.1). Every step moves the page through its one
state (`kernel/state.ts`, § 9.1).

- Its first step returns to the projects list from anywhere. That list is
  the workspace the declaration names, with its project's choice cleared.
  The mark beside the breadcrumb does what the first step does.
- Its second step, the project, is shown only in a project's workspaces.
  It leads to the project, in the workspace the first step leads to.
- Its third step is the word the declaration gives for the workspace in
  view, such as `Parts` for the Project workspace. Where the declaration
  gives none, it is that workspace's title.

#### The header row

Under the top bar, each workspace has one header row, so the canvas fills
the height under it. The row holds, in this order:

- the workspace's title;
- the choosers of the contexts its document's request takes (§ 8.1):
  - in Project, the project and, where one is wanted, the study;
  - in Runs, the project and the study, then the engine, the machine and
    the job (*Runs*, below);
- its next step, after the choosers it acts on;
- at its end, Refresh (`controls.refresh`): its document and its panels
  read again whole from the person's files, past the check of § 9.1.

#### The palette

The palette lists femkit's project templates and their parts (§ 8.3). Each
is shown to copy into a file of the person's. Each entry's tooltip is its
sentence, linked to the manual's chapter that explains it, in the document
viewer. The palette is not built yet (plan § 4, item 21).

#### The canvas

The Project workspace's canvas is the flowchart: the person's parts.

- It shows the overview: one node per part, in the chain's order, its
  wires the references between parts ([`models.md`](models.md) § 11.2).
- Each of the person's grouping folders is a tag on the cards of the parts
  inside it, never a frame ([`projects.md`](projects.md) § 3; § 7.6).
- Opened on a part, it shows the detail inside it, such as a component's
  promised groups and the materials assigned to them
  ([`models.md`](models.md) § 11.2).
- A study chosen wires each group through its pairing
  ([`models.md`](models.md) § 11.2).
- **It shows nothing of an engine.** It never shows an engine, a machine,
  a stage or a map's row, and no tag names an engine or a tool. A mesh
  recipe's card shows the mesh its description asks for, and no mesher. A
  study's card shows no engine. The stages are what one engine's route
  makes of a case, drawn in Runs for the engine chosen
  ([`framework.md`](framework.md) § 7;
  [ADR 0027](../decisions/0027-the-translation.md)).

#### The master list

**The project is the master list, never a card**
([ADR 0023](../decisions/0023-react-flow-draws-elk-places.md) decision 4).
The node the graph names as its head (`heads`, § 7.6), the project's own
part, is listed and never drawn. No wire is drawn to or from it, though it
lists the components and studies.

The list is the side column's **Master list** tab, made from the canvas's
own graph.

- The project stands at its head. Under it stands every part by its
  section, in the layout's order. Each definition and each material stands
  under Definitions.
- Each entry is in its category's shape and colour, with its kind's icon
  (§ 8.1), its state's word and its findings counted.
- A press on an entry selects its node, and brings its card, the first of
  its copies, into view.
- `Parts` is the breadcrumb's word for the Project workspace alone
  (§ 8.1).

#### Cards

The canvas is a node editor
([ADR 0023](../decisions/0023-react-flow-draws-elk-places.md) decision 4).
Each node is a card. The page draws a card as its node says it, and adds
nothing (§ 7.6).

- **Its title bar** is tinted by its group's colour, with its kind's icon
  and its name. A part's group is its section. A stage's group is the
  section it is made from.
- **Its kind line** holds its kind and its state's word, with a tag for
  each of the person's grouping folders that holds it. The card widens to
  hold that line up to its widest (`size.card-wide`), and wraps it only
  past that.
- **Its facts** stand under that line (§ 7.6). Then come its ports.
- **Its look.** No box, band or frame stands around any node. A category,
  a part's section, is its card's shape and colour, declared per section.
  The shape is a word of a closed list. A stage wears the shape and colour
  of the section it is made from. A kind is its card's icon (§ 8.1). A
  legend shows them.
- A card may be folded.

#### A part's card

- A part's card shows each of its ports, always, one connector for each,
  but for a port nothing can ever reach (below). A port no wire reaches
  keeps its connector.
- A component's named groups are its ports, each of its own type
  ([`models.md`](models.md) § 11.2).
- It has a row for each of its own ports, and a row for each object that
  has one, with that object's facts, such as the material on a group or
  the condition on it. A row's words are its port's (§ 7.6).
- A row's label and its sentence start at the row's top. A sentence that
  wraps runs down inside its own row.
- A port whose names are no node of the graph has no connector, since
  nothing ever reaches it: its types are no kind of node, and nothing a
  wire carries. Each name such a port holds is a tag on the card's kind
  line.
- An object with no port is read in the inspector. A finding on an object
  is counted on its port's row. Where the object has no port, the finding
  is counted on the card's badge.

#### A stage's card

- A stage's card has no port rows. It has one connector on each side at
  most: one where every file it takes comes in, and one where every file
  it gives goes out.
- A side no wire reaches has none: a geometry takes no file, and no stage
  of the job reads what its observe gives.
- Each connector stands at the middle of its edge.
- The card holds its words alone: its title, its kind and state line, and
  its facts. A stage's port has no words (§ 7.6), and a row with nothing in
  it would leave the card blank.
- **One curve joins two stages**, however many files flow from one to the
  other: the Elmer mesh and the mesh report run from convert to solve as
  one curve. A click on it says each file it carries (*Wires*, below).
- A file no stage reads, such as a geometry's BREP file, is listed in its
  stage's inspector, with the line that opens it (§ 2.1).

#### A small card of its own

An object kind the declaration names (`canvas.cards`, the definitions) is
**a small card of its own**
([ADR 0023](../decisions/0023-react-flow-draws-elk-places.md) decision 4).

- It is smaller (`size.card-small`), in its section's shape and colour,
  with its kind's icon.
- It shows its name, and its value with its unit where the graph gives one
  (its facts).
- It has one output port, and a wire runs from it to each port that uses
  it.
- It is dragged and copied as any card, so a copy can stand beside each
  user.

#### Connectors

- A connector is a round dot for an output, and a triangle pointing into
  its card for an input, one size for both. Every connector stands inside
  its card's border.
- It sits on the edge that faces the cards its wires come from or go to:
  the side most of their other ends stand on, read again as cards move.
  Where none is on either side, an input is on the left and an output on
  the right ([ADR 0023](../decisions/0023-react-flow-draws-elk-places.md)
  decision 4).

#### Wires

- Every wire is a smooth curve plugged from connector to connector
  ([ADR 0023](../decisions/0023-react-flow-draws-elk-places.md) decision
  4). It ends at its input's triangle. The wires that join the same two
  connectors are drawn as one curve.
- A curve is coloured by what it carries, its `type`, with one colour
  token for each type, and its connectors take the same colour.
- A curve that carries more than one type, as one between two stages may,
  is drawn in the plain wire colour. So is a connector where curves of
  several colours meet. Where such a curve is drawn, the legend shows that
  colour, in the declaration's words (`says.several`).
- A wire runs as the data says: from what gives or is named to what takes
  or names it (§ 7.6). So an observables part, which names the studies it
  reads, has a wire from each of them, and stands after them
  ([ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)).
- **A click on a wire** lights every wire under the click and their ends,
  and dims the rest. It says each file or reference they carry, by the
  first `sentences.wire` template it fills (§ 8.1). A second click lets
  them go.

#### Selecting, and the pointer

- Selecting a card, or reaching it by Tab, lights it, its wires and their
  other ends, and dims the rest.
- The pointer passing over a card or a wire lights nothing.

#### Copies

**A card may stand in several places**
([ADR 0023](../decisions/0023-react-flow-draws-elk-places.md) decision 4).
The person puts a copy of any card where it serves, so links stay short
and untangled. The wires are shared out among the copies by one rule:

- Every wire attaches to exactly one card at each end.
- A card carries more than one of its node's wires only when its node has
  fewer cards than wires. Then every card carries at least one wire before
  any card takes a second. With enough cards, each card carries one wire.
- Among the assignments that hold to that, the one whose wires are
  shortest in all is chosen. A wire's length counts the gap between its
  two cards' facing edges, which is none where they overlap, and the rise
  between its own two ports. The choice is made again as cards move.
- The choice is one minimum-cost assignment of each node's wires together.
  Where both ends of wires stand as several cards, each node's wires are
  assigned in turn, with the others held, until a round shortens them no
  further (`attach`).

What the copies share:

- Each copy is numbered by the first number that none of its node's copies
  holds. So a canvas drawn again with its copies kept never gives one
  number twice.
- Selecting any copy lights every copy, since they are one node.
- The editor edits the node's one file through any of them.
- Copies, like positions, are the page's alone, and are never stored.

#### The person's note

A part's file, or a definition's table, may hold `note = "…"`.

- It is written like any key, and never by femkit. It is the person's
  words, and no value rests on it. It is kept out of everything a case or
  a kept value is made from.
- Its card shows it on one line under its name, after the declaration's
  pencil (`controls.note`).
- It is cut short where it outruns the card, and shown whole on hover and
  in the inspector.

#### The project's banner

The node the graph names as its head (`heads`, § 7.6) is no card and no
wire's end, but it heads the canvas. Its banner is a quiet panel, fixed at
the canvas's top-left, over the canvas, and still while the canvas pans
and zooms. It shows:

- its kind's icon and the project's own name;
- its note;
- its facts: its description, as its file writes it;
- how many cards each section holds, each by its section's swatch.

The first draw, a fit and **reset layout** stand the whole graph below the
banner, so it covers no card. The person folds it to its name
(`controls.banner-fold`, `controls.banner-open`). The fold is kept while
the page is open.

#### Where nodes stand

Where nodes stand is the page's alone. It is never the project's, and
never stored: a position says nothing of what connects to what. React Flow
draws the cards and wires, and places none itself
([ADR 0023](../decisions/0023-react-flow-draws-elk-places.md)).

- ELK proposes where the cards first stand, by the wires that run forward
  in the reading order ([`projects.md`](projects.md) § 4). It proposes
  positions only: no routes and no compound nodes.
- The first draw, a fit and **reset layout** show the whole graph, but
  never at a zoom below the readable minimum (`size.readable` over the
  smallest type, tokens). Past that minimum, the graph opens at that zoom
  on its content's top-left, and the person pans.
- The person drags any card anywhere, and the curves follow. A port's
  connector stays on the side facing the cards its wires come from.
- A refresh of the same graph keeps where the person put each card. ELK
  places only the cards the refresh adds.
- Each drawing keeps its own arrangement while the page is open: the
  flowchart of each project and study, and, in Runs, each job's. A job
  chosen that was not drawn before is a first draw, so every card of it
  stands in view. Coming back to a drawing finds its cards, its copies and
  its view where the person left them.
- **Reset layout** returns to ELK's proposal.

The canvas's own controls stand in a toolbar above it, over no node. The
toolbar opens pan, zoom, a minimap and the legend. The legend shows each
section's shape, colour and icon, each stage kind's in its section's look,
and each wire's colour, each in the declaration's words.

#### The inspector

The inspector shows the selected node whole.

- Its head names the node as its card does, with its state's word and its
  state's name beside it ([`api.md`](api.md) § 4.4), and never its address
  (§ 7.6).
- For a part, it is the part's text, as its file holds it, with its
  comments. A component's geometry script is included. Beside the text
  stand:
  - the help of every key the part may hold ([`core.md`](core.md) § 2):
    - its sentence;
    - its unit or choices;
    - whether it is required;
    - where it names one, the manual's section that explains it beyond its
      sentence;
  - each port, with the names it may hold.
- A component's contract is shown beside its script, and the groups it
  promises are its ports.
- Below stand the part's findings, each saying what is wrong and what
  would be right.

**The text is a plain text editor**, for a project the person's own tools
may not reach
([ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md)
decision 6; [ADR 0024](../decisions/0024-codemirror-text-editor.md)).

- Saving writes exactly the text typed. A save is refused when the file
  changed since it was opened.
- There is no form per key, and no structured editing.
- The editor has its own undo while typing, and there is no undo of a
  saved file ([`projects.md`](projects.md) § 7).
- Each file the graph gives a node carries the action that saves it,
  `NodeFile.save`. The door builds it: `project save` of the file's
  address and the SHA-256 it was read with, its text the one value to
  fill. Each part node carries its keys (§ 8.3). So the page names no
  operation or field to edit.
- The save opens docked beside the workspaces. Its plan, the impact, is
  shown first (§ 2.4).

#### The keyboard

Every canvas action is also a keyboard action: moving through the nodes,
and opening a part, a finding or a template. What goes past Tab and Enter
is not built yet (plan § 4, item 21).

#### The side column

The side column stands beside the canvas. It holds the inspector and the
panels as tabs, each named by words that name nothing else on the page:

- **Details**: the inspector. It appears, and takes focus, when a node is
  selected.
- **Master list**: the project's master list (above).
- **Findings**: the findings of `project check`, alone, each leading to
  its node. The project's own findings are among them.
- **Cases**: each case with its axis values, the case columns of
  `case list`, and `study prep`. A case's stages and their states are
  Runs', where the case is chosen, never this tab's
  ([`workflow.md`](workflow.md) § 7).
- **Progress**: the running operation's (§ 2.1).

#### Runs

**Runs** is the study's workflow graph ([`workflow.md`](workflow.md) § 3),
in the engine chosen in its header, beside the study
([ADR 0032](../decisions/0032-one-job-per-case.md) decision 8). It is drawn
by the same graph element as the canvas. Its header row chooses the
project and the study, then:

- **The engine** is the context `engine` (§ 8.1). Its choices are the
  engines that can solve the study chosen, as the study's own row of
  `study list` lists them (`engines`, by the one rule `solvers`,
  [`models.md`](models.md) § 5.1). Where only one can, it is taken without
  asking (§ 8.1), and it is chosen again when the study changes. Where
  none can, its chooser says why, in the declaration's words (`empty`,
  § 8.1). Until one is chosen, no stage is drawn.
- **The machine** is the one whose run folder's facts Runs lays over the
  drawing (§ 2.4). A study's run folder is set for one machine once, and
  never for another: a second machine is a second run folder
  ([`jobs.md`](jobs.md) § 1). So choosing another machine lays that
  machine's facts over the same drawing, and changes no stage
  ([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
  decision 1).
- **The job** is chosen last, and is Runs' one case choice
  ([ADR 0032](../decisions/0032-one-job-per-case.md) decision 8). It is the
  context `job` (§ 8.1). Its choices are the study's geometry job and each
  case's job in the engine chosen, the job boxes of `study flow`'s graph
  (§ 7.6). A case has one job, which every prep writes again whole
  ([`jobs.md`](jobs.md) § 1.2). Each choice is named as its box is, a
  case's job by its axis values, `size-0.05m`. Each says its state's word,
  read from its stages' ([`api.md`](api.md) § 4.4; [`jobs.md`](jobs.md)
  § 5.5). The first is chosen without asking (§ 8.1), so Runs never draws
  several cases at once.

When the engine or the machine changes, the job of the same case stays
chosen, where the new choice has one. That is not built yet: the job's
choice is cleared, and the first job is chosen (plan § 4, item 21).

**The engine and the job stand in the header alone**: no card says either.

**Its next step**, while the stages are to make, is `study prep`, and its
press is worded **Prepare**
([ADR 0022](../decisions/0022-one-prep-step.md) decision 5). Prepare names
`study prep` alone, the one verb that prepares ([`api.md`](api.md) § 2).
Once the chosen job's stages offer it, it is that job's launch.

The diagram shows Runs' header row, the chosen job's stages, and its job
chooser opened:

```mermaid
flowchart TB
    subgraph HEAD["Runs' header row"]
        direction LR
        R["Runs"] ~~~ ST["study [potential_distribution ▾]"] ~~~ EN["engine [elmer ▾]"] ~~~ MA["machine [this machine ▾]"] ~~~ JO["job [size-0.05m ▾]"] ~~~ LA["(Launch)"]
    end
    G("geometry · shared by 3 cases<br/>(the geometry job's, drawn once)")
    subgraph CHAIN["the job size-0.05m"]
        direction LR
        ME["mesh<br/>size = 0.05 m"] --> CO["convert"] --> SO["solve<br/>loop: &lt;its axes&gt; · &lt;n&gt; sets,<br/>where the study has one"] --> RE["read"] --> OB["observe"]
    end
    G -->|"feeds its mesh"| CHAIN
    subgraph PICK["job [▾]"]
        direction TB
        P1["geometry · up to date"] ~~~ P2["size-0.1m · running"] ~~~ P3["size-0.05m · waiting"] ~~~ P4["size-0.025m · waiting"]
    end
    HEAD ~~~ CHAIN
    HEAD -.->|"the job chooser, opened"| PICK
```

#### What Runs draws

- It draws the chosen job's stages alone, as the chosen engine's route
  composes them ([`framework.md`](framework.md) § 7.1;
  [`workflow.md`](workflow.md) § 2.4), and their typed wires, each card
  coloured by its word (§ 7.6).
- Each card holds its design facts, and a run part apart from them that
  only the run layer fills (§ 7.6).
- The stages drawn, and every action they offer, follow the engine chosen.
  Those actions are `study flow --engine`, its `study prep` and each job's
  `job launch`. The page takes the engine for every request field that
  takes it, as it takes the study (`context`, § 8.1).
- Choosing another engine draws that engine's own stages
  ([ADR 0020](../decisions/0020-each-engine-its-own-stages.md)).
- A stage of another job that the chosen job reads, the study's geometry,
  is drawn once, at the input it feeds. Pressing it chooses that job.
- Each of the case's axis values is shown on the card it is fed to. The
  solve's card shows the loop's axes, how many sets it runs and, once it
  ran, its count ([`workflow.md`](workflow.md) § 3; [`jobs.md`](jobs.md)
  § 5.6).
- Runs never draws two jobs in one drawing. It never repeats a case's
  chain, never draws a card for each set of a loop, and never shows the
  ranks or threads a stage runs on.
- Each job's launch is offered by its stages' states, once the job before
  it finished ([`jobs.md`](jobs.md) § 5.5).
- Selecting a stage shows the stage view (§ 2.1) and its state's next
  steps: `study prep`, `job launch`, `job cancel`. Opening it opens the
  parts it is made from (§ 2.4).

#### A solve's map, line by line

A solve's card shows the map, line by line:

- its input as written;
- each line's origin: the key of the person's file its value comes from;
- whether the engine's map writes each line, or why the engine lacks it
  ([`translation.md`](translation.md) § 5).

So the card shows, in view, the code it becomes. It is not built yet
(plan § 4, item 21).

A solve's record holds its outcomes. `case show` says them, and the
solve's card says each line its engine lacks, among its facts
([`translation.md`](translation.md) § 5; § 7.6).

#### Operations

**Operations** is every operation the page offers, as a form (§ 2.1), for
what no workspace shows. An operation of the command line alone has no
form there: an action that names one is drawn as its line to copy (§ 7.2).

#### A narrow screen

On a narrow screen, the palette and the side column become drawers over
the canvas. The side column becomes two: the inspector's and the panels'.
The palette's drawer is not built yet, as the palette is not (plan § 4,
item 21).

#### A person's way through it

From a new project, the parts come first, in Project, engine-neutral. Then
come the stages one engine makes of them, in Runs, for the engine chosen
(§ 2.4; [`framework.md`](framework.md) § 7). Then come the review of prep's
plan before a job is launched, the result tables and analyses, and where
each field file is for ParaView.

```mermaid
flowchart LR
    subgraph P["Project: your parts"]
        E["new project"] --> C["a component: its script,<br/>its contract's groups,<br/>its materials"]
        C --> H["a physics: conditions<br/>and sources on groups"]
        H --> M["a mesh recipe, a study,<br/>an observables part"]
        M --> F{"findings?"}
        F -->|"each fix written in the person's editor"| C
    end
    subgraph R["Runs: the stages, for the engine chosen"]
        X["an engine chosen to solve:<br/>study prep → cases, stages, jobs"]
        X -->|"a customization, for a line<br/>the engine cannot take<br/>(not built yet)"| X
        X --> J["review, launch each job;<br/>progress"]
        J --> O["each case's observables"]
    end
    F -->|"none"| X
    O --> A["results and analyses;<br/>fields in ParaView"]
```

### 2.3 The document viewer

#### What the viewer shows

- The document viewer opens in its own tab at `/docs`. Its token is handed
  over in the address's fragment, as the page's own is (§ 5).
- It shows every Markdown file under `docs/`, and the root documents that
  `PROJECT_CONTRACT.md` § 2 names. It takes those by name, so a local file
  beside them is never shown.
- It shows them as a tree of folders that expand.
- It renders each document as GitHub does: tables, code, math (KaTeX) and
  Mermaid diagrams. A diagram that cannot be drawn says so in the
  declaration's words (`says.no-drawing`), with the drawing library's own
  message after them.
- A section of a document has an address of its own, so a tooltip or a
  finding can link to it.

#### Links

Links work as in the repository:

- a link to another of these documents opens it in the viewer, at its
  section, and the browser's back and forward move through them;
- a link to any other file of the repository shows its path, and is not
  followed;
- a link outside opens in a new tab.

#### The viewer cannot be made to reach beyond its documents

- The server serves a path only when it is on the list made by walking
  `docs/` without following a symbolic link, with the root documents taken
  by name: the Markdown files `GET /api/docs` gives, and every image under
  `docs/`. So no spelling of a
  path reaches another file, and a document's text is never sent as
  anything but text.
- The page renders a document's raw HTML as text. It follows no
  `javascript:` link. It loads an image only from that list.
- It applies a diagram's or a formula's styles through the page's object
  model. So the content-security policy (§ 5) holds without an exception.

#### Each heading's anchor is the server's

The server makes each heading's anchor by GitHub's rule. The same function
checks a formulation's sections ([`models.md`](models.md) § 4). So these
always agree:

- a link written in one document;
- a section a formulation names;
- the viewer's address of that section.

### 2.4 The two drawings, and how they relate

The chain from the person's files to the run folders, and its two layers,
are [`framework.md`](framework.md) § 7's. The page draws two views of it,
each one `Graph` (§ 7.6) drawn by the one graph element, and never a third
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 1):

- The **flowchart** draws the person's parts, in Project. It is
  engine-neutral: it draws no stage, engine, tool, machine or map's row
  (§ 2.2, *The canvas*).
- The **workflow** draws the stages the chosen engine's route makes of a
  case, in Runs. Those stages are made only once an engine is chosen.

Both are the design layer, and both are drawn without a machine. Runs lays
the run layer's facts of the machine chosen over the workflow: each stage's
state, its stage folder and its runs, in each card's run part (§ 7.6).

| drawing | where | nodes | ports and wires | boxes, each a tag | derived by |
|---|---|---|---|---|---|
| **flowchart** | Project | Each part and object, laid out by section, in the sections' order (§ 7.6). | Each field that names another part or a group is a port typed by its `ref`, and each reference a wire. | Each of the person's grouping folders is a tag on its parts. | `project graph` ([`models.md`](models.md) § 11.2) |
| **workflow** | Runs | Each stage of the job chosen, and, once, each stage of another job it reads. | Each artifact a stage takes or gives is typed, and each one flowing is a wire. | None: the job is the drawing, chosen in the header. | `study flow` ([`workflow.md`](workflow.md) §§ 3, 5), its run part from the jobs domain's facts |

The workflow's job is one case's, or the study's geometries. The
workflow's boxes are its jobs, and one is drawn at a time
([`jobs.md`](jobs.md) § 1.2;
[ADR 0032](../decisions/0032-one-job-per-case.md) decision 8; § 2.2).

```mermaid
flowchart LR
    subgraph P["Project"]
        PD["flowchart"] --> PI["inspector: text editor,<br/>help, findings"]
        PI -->|"save"| IM["impact of the change<br/>(workflow.md § 10)"]
    end
    subgraph R["Runs"]
        RW["workflow, the machine's<br/>run facts laid over"] --> SV["stage view: contract,<br/>folder, files, log, monitor"]
    end
    PD <-->|"a stage's record"| RW
    SV -->|"open the parts it is made from"| PI
    IM -->|"stages made anew<br/>or no longer needed"| RW
```

#### One relation: a stage's record

The two drawings' one relation is declared: a stage's `record` (§ 7.6). It
is never inferred from a name or a position.

#### Selecting

Selecting a part marks the stages made from it in the workflow:

- a component marks its geometry stages;
- a recipe marks the engine's meshing and conversion stages in view;
- a study marks all of its own.

Selecting a stage marks its parts in the flowchart, and the other stages of
its job. A part selected chooses, in Runs, the first job holding a stage
made from it. Both markings of a selected stage, and that choice, are not
built yet (plan § 4, item 21).

#### Opening a stage

Opening a stage opens the parts it is made from in the inspector, as text.
A stage has no text of its own.

#### Prepare

**Prepare** runs `study prep` for the study in view.

- Its machine is the one Runs' machine chooser holds. Where none is
  chosen, as from the Project workspace, it is prep's default machine
  ([`jobs.md`](jobs.md) § 3, step 2).
- Its plan is shown first, as every changing action's is, and written on
  the person's yes.
- In Runs, it runs for the engine Runs' engine chooser holds, which every
  stage's action carries too.
- From the Project workspace's study, the engine that solves is asked
  first, as the action's one fill. Its choices are the engines that can
  solve the study (`solvers`, [`models.md`](models.md) § 5.1), and one of
  them is required, as `study prep`'s `--engine` is. Where only one can,
  it is taken without asking (§ 8.1).
- The workflow then shows what prep made ([`workflow.md`](workflow.md)
  § 7).

#### Saving a part

Saving a part shows its impact before it writes (§ 8.5;
[`workflow.md`](workflow.md) § 10). The impact is marked on both drawings,
by its findings' subjects.

## 3. Source and build

- **Source** is a React application, in a top-level `frontend/` folder
  (`PROJECT_CONTRACT.md` § 2). Its graph view uses React Flow
  ([ADR 0009](../decisions/0009-web-front-end.md)). `package.json` declares,
  under `femkit.sources`, the files the bundle is built from, its lock file
  included. Among them are **the page's generated inputs**, which `schema
  docs` writes from femkit's definitions: `frontend/src/generated/` (§§ 8.1,
  8.7, 10.1) and the mark, `frontend/public/mark.svg` (§ 10.2). They are
  never edited by hand, and never kept in git.
- **Built by `web build`**, an operation like any other, with the Node.js of
  the `web` environment ([`envs.md`](envs.md) § 3.7;
  `env install web`). It never uses the control environment, and never a
  Node.js of the person's own. It takes these steps:
  - Where `schema docs`' plan has steps, it first writes the generated
    inputs, in a step of its own that holds that plan
    ([`api.md`](api.md) § 3). So they are what femkit's definitions give
    now ([`definitions.md`](definitions.md) § 2.3).
  - It copies the declared sources into `<cache>/frontend/work/`.
  - It runs `npm ci --ignore-scripts` there, from the committed lock file.
  - Then it runs `npm run build`.

  Each npm step runs inside the environment through the manager
  ([`envs.md`](envs.md) § 5), with npm's cache and configuration under
  `<cache>/frontend/`. Nothing is read from or written to the person's
  `~/.npm` or `~/.npmrc`, and no `node_modules` lands in the checkout.
  `web build --relock` first solves `package-lock.json` again from
  `package.json` and writes it into `frontend/`.
  `web build` holds the subject `schema-docs` alone while it runs, as
  `schema docs` does ([`core.md`](core.md) § 5). It writes the generated
  inputs and builds from them, so no other build or `schema docs` writes
  them meanwhile.
- **Tested by `web test`**, which runs the page's tests, the web tier, in
  the same environment, by femkit's test runner
  ([`testing.md`](testing.md) § 4.1). Its plan brings the page up to date
  first (below), in femkit's own process. So the tier's tests start
  servers on the page as its sources give it now, with its generated
  inputs as the control environment's `schema docs` writes them, and
  inside the tier Node.js is a tripwire.
- **The built page** lies in `femkit/web/static/`. It is generated, never
  edited by hand, and never kept in git
  ([ADR 0009](../decisions/0009-web-front-end.md) decision 3). `web build`
  writes two more files there:
  - `static/build.json`, written last. It holds the digest of the declared
    sources the page was built from: the core's one digest of a value,
    `canonical_sha256` of each file's digest by its path
    ([`core.md`](core.md) § 4). It also holds the Node.js and npm versions
    that built it.
  - `static/THIRD-PARTY-LICENSES.txt`: each package the lock file installs
    for the page, with its license text.
- **Brought up to date where it is served and tested.** The page is
  *missing* where `static/build.json` is not there or does not read. It is
  *older than its sources* where the digest `build.json` holds differs
  from the digest of the declared sources now, the generated inputs taken
  as `schema docs` gives them now. `serve start`, `serve foreground`,
  `serve restart` and `web test` each bring it up to date first, in one
  step of their plan that holds the plan it runs ([`api.md`](api.md) § 3):
  - where the page is missing or older, `web build`'s plan, so it is
    built;
  - otherwise, where a file `schema docs` writes still differs from what
    femkit's definitions give now, `schema docs`' plan. An update that
    changed a model's help, and nothing of the page, is such a case: the
    format pages are written, and nothing is built;
  - otherwise, no such step.

  Their plan computes this without Node.js. A step that fails stops the
  plan: `start` starts no server, `restart` leaves the running one alone,
  and `web test` runs no test. This is the one place that says which
  commands bring the page up to date. Other documents link here.
- **What the page needs.** Installing femkit never needs Node.js. The
  `web` environment holds it, and serving the page needs that environment
  anyway. A build takes the page's packages from npm's registry, as the
  lock file names them. The page loads nothing from the network: scripts, styles and fonts
  are all in the bundle.

## 4. Serving — `serve`

`serve` is a group of verbs, declared as operations of the `server` domain
([`framework.md`](framework.md) § 1). A verb is always named, never implied:

| verb | does |
|---|---|
| `serve start` | It plans the step that brings the page up to date (§ 3), then the address, the files and the child's command. Applying it takes the server's lock and runs that step first. If that step fails, nothing starts. It then opens the listening socket, writes the access token (§ 5), and starts the supervisor detached. The supervisor inherits the lock and holds it for as long as it runs. `start` returns once the child answers with that token. It prints the address to open, with the token |
| `serve status` | It shows every server this account runs under this home. A server belongs to its home, and its pidfile lies in that home's `<runtime>` ([`config.md`](config.md) § 2). Each server has two answers, kept apart: is the process up (the pidfile's checks), and does it answer with this server's token (§ 5). It shows the address with its token only for one named server (`--port`, `--socket`) |
| `serve restart` | It first reads the configuration and the page's declaration (§ 8.1), as a fresh child would. If either does not load, it refuses with its reason and leaves the running server alone. It refuses while the child holds an operation's lock, such as a `study prep` started from the page, unless `--force` is given; the refusal names each operation. It brings the page up to date first (§ 3). If that step fails, the running server is left alone. Then it signals the supervisor (`SIGHUP`), which replaces its child with the same token |
| `serve stop` | It refuses while the child holds an operation's lock, unless `--force` is given; the refusal names each operation. Otherwise it stops the supervisor (`SIGTERM`). The supervisor sends its child `SIGTERM`, ends its event streams, waits, then sends `SIGKILL`. It removes the pidfile, the socket and the token. Forced or not, `stop` returns once the supervisor has ended and its lock is free. It sees each of the two, since the kernel frees the lock a moment before the process has ended. Where the supervisor has not ended in time, `stop` kills it and its child |
| `serve foreground` | It is `start` without detaching. It brings the page up to date first, as `start` does. It takes the same lock, checks and files, so `status`, `restart` and `stop` from another terminal act on it. The child's output goes to the terminal as well as the log. Ctrl-C stops them, and is a normal stop, exit 0 |

`start`, `foreground`, `restart` and `stop` are the command line's alone
([`api.md`](api.md) § 2, `surfaces`): run from the page, each would stop or
hold the server the page talks to. The commands that read the person's
shell are the command line's alone too: the server's child starts clean
(below), and sees none of that shell. An action that names any of these is
drawn on the page as its line, to copy (§ 7.2), as a page newer than its
server shows `serve restart` (§ 9.1).

The supervisor runs, as a child process, the `server` program that
`programs.toml` declares. That program is femkit's module `femkit.web`,
handed to it as `--module`. The supervisor is started as femkit starts its
own programs (`dirs.femkit_argv`, `dirs.femkit_env`; [`envs.md`](envs.md)
§ 5.5), on the control environment's Python. The child must keep the
listening socket the supervisor hands it, which the manager's `run` would
close. So it enters the `web` environment as a run script does, by the lines
`manager.entering` writes from the person's activation, `activation.preamble`
and `activation.command`, then `exec`s that environment's Python as
`dirs.femkit_argv` forms it, with the checkout as its working folder
([`envs.md`](envs.md) §§ 5.4, 5.5). `serve` plans the entry lines and the
child's module, and hands them to the supervisor. The supervisor adds the
two words only it knows, the descriptor it hands on and its own process ID,
and runs `bash` with the lines, stopping at the first that fails, then
`exec` of that command. A restart's child enters by the lines the server
was started with, so a changed activation takes effect at the next
`serve start`. While an
activation key is unset, `serve` is refused as every step needing a setting
is (`setting-unset`, [`config.md`](config.md) § 3.2); a form the manager
cannot enter by, as [`envs.md`](envs.md) § 3.8 says.

Both go through the one door that every process femkit starts for an
environment goes through ([`envs.md`](envs.md) § 5):

- `start` begins the supervisor from the clean start, with femkit's checkout
  as its one addition.
- Each child the supervisor starts begins from that same start.
  `foreground`'s child begins from the clean start of its own invocation.
- So nothing of the shell `serve` was typed in reaches the server but what
  the start passes.
- `start` and `foreground` refuse while that environment's state does not
  allow its use, with that state's own next steps ([`envs.md`](envs.md)
  § 2.2).

The supervisor itself runs in the control environment. The `server` domain
never imports the web package, as no domain imports a surface. The
supervisor imports only the standard library and the core's file and
process building blocks. It never imports flask, the web package or another
domain. So a change that breaks the application never breaks the
supervisor: the supervisor says what its child printed, and ends cleanly
(below).

`start` refuses each of these before it detaches, with the listening socket
already open, since after that nothing reaches the terminal:

- a server already running;
- a held address;
- an unsafe runtime folder;
- a configuration, the project layout or a page declaration (§ 8.1) that
  does not load.

The declaration names every domain's operations. So the registry hands the
server its loading at femkit's start ([`api.md`](api.md) § 6), and the
`server` domain imports nothing above it.

The supervisor and its child are each the core's one block that owns a
child ([`core.md`](core.md) § 8). The child is spawned from the
supervisor's main thread. It ends when its supervisor ends
(`PR_SET_PDEATHSIG`, checked again with `getppid` after it is set). Both are
identified as a run's process is: by process ID and start time. **`start`
opens the listening socket once, and the supervisor hands it to each
child.** So the address is never free between a child's end and the next
child's start, and no other program can take it in that gap.

**Listening.** On a machine femkit observes as a cluster login node
([`jobs.md`](jobs.md) § 9.1), the server listens on a Unix socket. Each
place declares this in `femkit/data/where.toml`, as `socket`. The socket is
`<runtime>/serve-<name>.sock`. Only its owner can open it: no other account
on the node can connect to it or take its place. The person forwards it
with SSH from their own machine, with the forwarding line `start` prints
(§ 5), and opens the printed address there. Elsewhere the server listens on
TCP, at `127.0.0.1` and `--port`. `--socket` and `--tcp` choose either one
explicitly. A stated port is never dropped:

- A `--port` alone, where the server would listen on a socket, is refused.
  The refusal offers the command typed, `start` or `foreground`, again with
  the same port and `--tcp`.
- `--socket` and `--port` given together, to any verb, are two options that
  clash. The refusal names both options and offers no next step
  ([`api.md`](api.md) § 4.1).

A `stop` or a `restart` that names neither `--port` nor `--socket` acts on
the server a `start` naming neither makes on that machine: the socket on a
cluster's login node, and port 8000 elsewhere.

Each of these options that the manual explains links, in its help, to the
manual's section that explains it (§ 7.1). So `--port` and `--socket` of
`start`, `stop` and `restart` link there, as `status`'s do.

`status` looks and writes nothing, not even a line in the server's log.

**Files**, each in a directory of the person's own account:

| file | holds | made |
|---|---|---|
| `<runtime>/serve-<name>.pid` | the supervisor's and the child's process IDs and start times, the host and its boot ID, and where it listens | by `start`; rewritten by the supervisor at each respawn; `0600` |
| `<runtime>/serve-<name>.token` | the access token (§ 5) | by `start`, before the child runs. It is created exclusively, never following a link, `0600` |
| `<runtime>/serve-<name>.sock` | The Unix socket, when the server listens on one. Its path is at most 108 bytes, or `start` refuses, naming it. It is never an abstract socket, which has no permissions | by the supervisor, `0600` |
| `<state>/logs/serve-<name>.log` | Every event the supervisor and the server report, one line each: `[serve-<source>] <moment> <message>` (`protocol.event_line`, its moment as `core/clock.py` writes one). The events are child start, respawn, give-up and stop. Each request is logged too, except an answered `GET /api/health`, which `start` and `status` ask. A request's line holds its method, its path without its query (control characters escaped), its status, its time and, with sign-in, the account. It never holds a header, a token or a body. The log is written one way: every line, a defect's traceback included, is formed by `protocol.event_line`, so no line of it stands without its prefix | by the supervisor alone, `0600` |
| `<state>/logs/serve-<name>.supervisor.log` | What the detached supervisor itself prints before or outside the server's log, such as a traceback or an import that failed. `start` shows its last lines when the child never answers. So it is begun empty at each start, and those lines are that start's own | by the supervisor's own output, `0600` |
| `<state>/logs/serve-<name>.stacks.log` | Every thread's stack, appended each time the child receives `SIGUSR1` | by the child, `0600` |

`<name>` is the port, or `sock` for the socket. `<runtime>` is the runtime
folder of femkit's home, `<home>/run/<host>/` ([`config.md`](config.md)
§ 2). It is keyed by the host on every machine. It is never a session's
`$XDG_RUNTIME_DIR`, which is deleted at the session's last logout, on a
workstation as on a login node, while a detached server lives on. `start`
refuses a socket path longer than a Unix socket's, naming it. The refusal
gives the step that shortens it: femkit's home at a shorter absolute path,
`FEMKIT_HOME`, since every folder of femkit's derives from it
(`dirs.home_step`). The runtime folder is made `0700`. It is refused, naming
the folder, if anyone else can enter it, or if any folder above it is
writable by others.

- **The log is capped and rotated** by the supervisor, the log's one writer.
  Over its size limit, the log is closed and compressed to
  `serve-<name>.log.1.gz`. Each older archive is renamed one place up,
  through the core ([`core.md`](core.md) § 4), and never read and written
  again. Only the newest few are kept (`--log-max-mb`, `--log-keep`). A
  size in MB means one thing everywhere, the core's unit table's
  ([`config.md`](config.md) § 3.1): `--log-max-mb` here as
  `web.upload_max_mb` (§ 5).
- **Every verb checks before it acts.** It checks that the processes the
  pidfile names are alive, are this account's and are femkit servers, with
  the recorded start times. A pidfile written on another host names that host, and is never
  treated as stale.
- **The supervisor respawns a child that dies by a signal.** It gives up
  after two such deaths within 30 s. It then says so in the log, and
  removes the pidfile, the socket and the token. A child that exits by
  itself is not respawned: an application that does not import, for
  example, or a configuration it cannot load. The supervisor then ends too, says so in
  the log, and removes the same files. So `status` shows the server
  stopped, and `serve start` brings it back, with a new token.
- **It never kills a running child on its own.** A server that is up but
  not answering is a question, not a verdict. Its stacks are dumped and
  read (`kill -USR1`), and a person decides on `serve restart`.
- **The web server** handles requests on a bounded pool of threads. It has
  a time limit for reading a request's headers, and a cap on open event
  streams. It does the TLS handshake in the connection's thread, never in
  the loop that accepts connections. So a slow or silent client can neither
  stall it nor exhaust it. No debugger or code-reloading mode is ever
  served.

The server is a state machine ([`framework.md`](framework.md) § 3),
declared as data in `femkit/data/states/server.toml`
([`core.md`](core.md) § 7). It is observed from its lock, its pidfile and
the processes the pidfile names: the facts `server/state.py` gathers.

**The lock is the supervisor's liveness.** The lock is the subject
`server-<host>-<name>` ([`core.md`](core.md) § 5). `start` and `foreground`
take it through the operation runner, and the supervisor holds it from then
on. The kernel releases it however the supervisor ends. So a supervisor
that is gone is observed, never guessed from a process ID that may have
been reused.

`start` and `foreground` also take two environments' subjects, **shared**:
the `web` environment's, `env-web`, and the control environment's,
`control`. The supervisor holds both with the server's own. While any
server of this home runs, these are refused:

- `env install web`, `env clean web` and `env validate web` under this home,
  which need the first subject alone, naming each server and its `serve
  stop`;
- the install script's rebuild of the control environment, which needs the
  second alone. It runs before Python, so it names the lock's file and
  `femkit serve status`, which lists the servers ([`envs.md`](envs.md)
  § 8.2).

No server starts while anything of this home holds either subject alone.
Each promise holds within one home. A server started under another home
holds that home's locks, and a second home never installs, cleans or
rebuilds the person's environments ([`core.md`](core.md) § 5). `stop`
takes no lock of its own, and `restart` none but what its first step
holds: each verifies the holder and signals it. A `start` or a `restart`
whose first step brings the page up to date holds what that step's
operation holds (§ 3), for that step's run alone. The supervisor is never
handed `schema-docs`.
Which operation locks the child holds is read from the kernel's lock table,
never from a lock file's text. The rules, in order:

| # | observed when | state | `start` | `stop` | `restart` |
|---|---|---|---|---|---|
| 1 | the pidfile was written on another host | `elsewhere` | refused: names the host | refused: names the host | refused: names the host |
| 2 | the lock is free, and no pidfile | `stopped` | starts | nothing to do | refused: offers `start` |
| 3 | the lock is free, and a pidfile is left: its supervisor ended without removing it, because it was killed or the machine restarted | `stale` | ends a child it names that still runs, removes the files, starts | the same, without starting | refused: offers `start` |
| 4 | the lock is held, and the pidfile names its supervisor, alive with its recorded start time | `running` | refused: already running | stops | restarts |
| 5 | otherwise: the lock is held, and no pidfile names its holder yet | `starting` | refused: names the holder | refused: names the holder | refused: names the holder |

Whether a `running` server answers is a fact `status` shows, not a state.
Answering can change between two looks.

Each step of a plan of `start`, `foreground`, `stop` and `restart` is one of
the table's own tasks:

- build the page, where it is missing or older than its sources: a step
  that holds `web build`'s plan (§ 3);
- write the generated files that differ from femkit's definitions, where
  the page is current: a step that holds `schema docs`' plan (§ 3);
- listen;
- write the token;
- start in the background and wait until it answers, or run in this
  terminal;
- stop and wait until it has ended;
- restart and wait until it answers again;
- remove the stale files.

Each task's sentence is the table's. Where it listens, the token's file and
the supervisor's process are filled in from the server's facts
([`core.md`](core.md) § 7). No task is written in code. `web test`'s first
step takes the first two tasks' sentences too. It builds for no server, so
neither sentence names a value of one. `elsewhere`'s and
`starting`'s refusals are the table's own words (`[refuses]`). `starting`'s
refusal is a `Busy` that offers `status`, the one thing it allows.

## 5. Access

Configuring nothing reaches the safe state: a mistake leaves a capability
missing, never open to everyone. Every rule here holds in every mode, unless
it says otherwise.

**The access token.** Every server has one. The page and programs must send
it, unless sign-in or `--no-auth` says otherwise below. Every account on a
machine can reach that machine's loopback address, so loopback alone keeps
nobody out.

- `serve start` makes 32 random bytes from the operating system's secure
  source, URL-safe, and writes them to `serve-<name>.token` (§ 4). The child
  reads the token from that file. The token never travels on a command line
  or in an environment variable, which other accounts can read.
- The printed address carries the token in its fragment,
  `http://127.0.0.1:8000/#token=<token>`. A browser never sends a fragment
  to a server. So the token is in no request line, server log, proxy log or
  `Referer` header. The page reads the token and keeps it in the tab's
  session storage. That storage belongs to this origin, port included, and
  only this tab keeps it; it comes back only if the browser restores the
  tab. The page replaces the address, so the token leaves the address bar
  and the history entry. It sends `Authorization: Bearer <token>` with every
  request it makes. A `#token=` that arrives later, in a change of the
  fragment, is taken in the same way. Any request the server refuses for its
  token (401) returns the page to its token gate, whatever route it came
  from. It never leaves an empty page. A program does the same.
- For a socket, `start` prints the forwarding line to run on the person's
  own machine:
  `ssh -o ExitOnForwardFailure=yes -L 127.0.0.1:8000:<socket> <host>`. So a
  local port already taken by another program stops the forwarding, instead
  of handing the token to that program.
- **No cookie is set in token mode.** Every port of a host shares its
  cookies, and any page in the browser can make a request that carries
  them. A token sent only as a header cannot be ridden by another page, and
  cannot leak to another server on the same host.
- Every route requires the token, except these:
  - the page itself and its bundle, which hold nothing secret;
  - the sign-in routes (below);
  - a download's one-time address (§ 1), whose own token is made for one
    outcome and is good once and for a short while;
  - `GET /api/health`, which answers a client's nonce with an HMAC keyed by
    the token. `status` and `start` check the answer. So they tell their own
    server from another program on the address, without ever sending the
    token.

  On a Unix socket, the server also checks that the connecting process's
  account (`SO_PEERCRED`) is its owner's. A request without the token gets
  401 in JSON, and the page then asks for the token. A refusal at the door
  is the one refusal answer: `Refused` for who may not ask (401, 403), and a
  `UsageError` for a request the door cannot take. Each has its code and
  subject:
  - `token` (`Authorization`), `host` (`Host`), `origin` (`Origin`),
    `content-type` (`Content-Type`) and `nonce` (`nonce`);
  - `size`, `route`, `method`, `body` and `range` (a `Range` past the file's
    end), each about the request's path;
  - too many event streams open is `Busy`, code `streams`, about the
    stream's path.

  An HTTP error the door has no code for is a defect. What each refusal says
  is the page declaration's (`door`, § 8.1), never written in the door's
  code.
- The event stream is read with `fetch`, which sends the header. A
  browser's `EventSource` cannot send it.
- Tokens are compared in constant time. A restart keeps the token.
  `serve start` makes a new one. `serve stop` and a supervisor that gives up
  delete it. `status` prints it only for one named server. With sign-in
  configured, the token still serves the owner's own programs, as `Bearer`,
  and the page uses sign-in.

**Every request is checked**, in every mode:

- **Host.** The `Host` header must name the server:
  - On TCP, it must name the address the server listens on, with its port,
    or `web.public_name` when the server serves a public name. The address
    is printed as `127.0.0.1`, never `localhost`, which another account can
    answer on `[::1]`.
  - On a Unix socket, the person picks the local port when forwarding it.
    So the header may be `127.0.0.1`, `localhost` or `[::1]`, with any port.

  Anything else is refused before any handler runs. So a web page cannot
  reach the server by pointing a name of its own at `127.0.0.1`.
- **Writes** are every method but `GET` and `HEAD`. A write must carry
  `Content-Type: application/json`; an upload's apply carries its file's
  declared type. When the browser sends an `Origin`, it must equal the
  origin the `Host` names. Its scheme must be that of the TLS listener or,
  behind a trusted proxy, its `X-Forwarded-Proto`. `Origin: null` is
  refused. No CORS headers are sent and no `OPTIONS` route exists, so no
  other origin is ever allowed.
- **Size.** A request body is capped: JSON at 1 MiB, and uploads at their
  own limit (below). A larger one gets 413, naming the limit.
- **Failed attempts**, such as a 401 or a refused `Host`, are answered at
  once and logged. They are never delayed or locked out, for three reasons.
  A 256-bit token cannot be guessed. A delay would hold one of the bounded
  threads. Every local client arrives from the same address, so a lockout
  would let any page or account lock the owner out. The cap on event
  streams stays below the thread pool's size, which the server checks when
  it starts.
- **Errors** answer with the reason and nothing else. No path outside the
  project, no stack trace and no version string reaches a response. The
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

The bundle contains no inline script or style element. The built page,
loaded headlessly under this policy, would not run with one (plan § 4, M7's
remainder). This policy allows the styles a script sets through the page's
object model. The browser validates nothing a schema could forbid: the plan
route checks a value. So the policy needs no `unsafe-eval`.

**HTTPS.** A server on the loopback address or on a Unix socket is reached
from this machine, or through an SSH tunnel that carries it encrypted. It
serves plain HTTP. Any other address (`--host`), and any server with a
`web.public_name`, requires TLS, and the refusal says so. TLS comes one of
two ways:

- directly, from PEM files: `--cert` and `--key`, or `web.tls` in
  `config.toml`, where the command line wins. The key file must be this
  account's and readable by no one else, or the server refuses to start.
  TLS 1.2 is the minimum, with the standard library's default server
  context and its ciphers;
- or from a reverse proxy that terminates TLS in front of a loopback server.
  `web.trust_proxy` trusts exactly one hop of its forwarded headers.
  `web.trust_proxy` and `--no-auth` together are refused.

**Sign-in** opens the page to a group, and requires HTTPS. With no
`[web.auth]` section in `config.toml`, nobody signs in.

- A `[web.auth]` section names one or more identity providers (OpenID
  Connect) and an **allow-list**. Each entry of the list names one
  provider's issuer and one account at it: its subject identifier, or an
  address that provider asserts as verified. A section without a non-empty
  allow-list is refused. A provider alone would admit anyone with an
  account there. An address alone would be trusted from any provider that
  will assert it. Everyone on the list acts with the server owner's account
  on this machine: reading the projects, preparing and running work, and
  uploading files whose code runs in a reviewed job. So the list names only
  people the owner trusts that far.
- The flow is the authorization code flow with PKCE. Each provider has its
  own redirect address, and the provider is bound to the `state`. The
  `state`, the `nonce` and the PKCE verifier live in a cookie of their own,
  for the round trip only. That cookie is `__Host-` prefixed, `Secure` and
  `HttpOnly`. It is `SameSite=Lax`, so it survives the provider's redirect
  back. It lasts a few minutes and is used once. The ID token's signature is
  checked against the provider's published keys, found through its
  discovery document, with the algorithms the configuration pins. Its
  issuer, audience, expiry, `nonce` and identity are checked against the
  round trip and the allow-list. femkit never holds a password.
- **Sessions are kept on the server.** The session cookie holds only a
  random session ID. It is `__Host-` prefixed, `Secure`, `HttpOnly`,
  `SameSite=Strict` and `Path=/`. The record in `<runtime>` holds the
  account, the idle timeout and the absolute lifetime. Signing out deletes
  the record. The allow-list is checked again on every request. It is read
  again whenever `config.toml` changes, and admits nobody while it does not
  load. So removing someone from it ends their session at once.
- Each apply records who made it in its event log ([`core.md`](core.md)
  § 6): the signed-in account, or `owner (token)`. Each request records the
  same in the server's log.
- The sign-in routes (§ 1) need no token. They are how a session begins.
- The provider's client secret and the session-signing key are files in
  `<config>/secrets/`, under fixed names. The folder must be `0700` and each
  file `0600`, or the server refuses to start, naming the file. The session
  key is created on the first run.

**`--no-auth`** stops requiring the token on the routes. The token is still
written, so `start` and `status` still prove their server through the
health route. `--no-auth` is accepted only on TCP's loopback address. It is
never accepted on a Unix socket, which a forwarding opens to every account
on the machine it is forwarded to. It is never accepted with
`web.trust_proxy`. When the server starts with it, the server says that
every account on this machine can then reach it.

**Uploads and downloads** are operations, `project upload` and
`project archive`. Their rules are [`projects.md`](projects.md) § 7's alone
([ADR 0031](../decisions/0031-managing-projects.md)). The web adapter adds
these:

- an upload's body, streamed to the apply (§ 1);
- its request's project and folder, checked as paths inside the projects
  root, each opened without following links;
- the body, capped by `web.upload_max_mb`, with 413 past it;
- a download's one-time address (§ 1).

The page asks for an upload's folder from the choices the server gives
(`Fill` choices, § 7.2). It shows the plan, and sends the body on the
person's press. The page shows code as text inside JSON, never as a
document of its own. This is built in token mode. Sign-in and TLS stay M7's
remainder (plan § 4).

## 6. The page's framework

Built:

- the vocabulary (§ 7), the page declaration (§ 8.1) and the theme
  (§ 10.1);
- the kernel, the views and the shell;
- a node's keys and their fragments (§ 8.3);
- the elements of § 9.2, the text editor, `TextEditor`, among them, but
  the three that § 9.2 names as not built.

The page is held to the web discipline of
[`../process/conventions.md`](../process/conventions.md) § 2.1. It is also
held to one doctrine: **a view is a thin consumer of documents and elements;
a missing capability is work on the document or the element, never a
workaround in the view.**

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

The server owns every fact: the fields, kinds, operations and sentences,
what may be added and what may be done next, and the page's own structure
(§ 8.1). The page owns presentation: layout, elements and interaction.

## 7. The vocabulary — one data structure

The vocabulary is Pydantic models in `femkit/core/view.py`; a next step's,
an `Action`, in `femkit/core/actions.py`; and a help, `Help`, in
`femkit/core/help.py`: both below it ([`core.md`](core.md) § 1). Every document
the page renders is built from them, and so is every answer of a route
(§ 1) but two. Each is built in one place, so a refusal's JSON, for one,
exists once. The two exceptions:

- `GET /api/page` answers with the declaration's own model, `Page` in
  `femkit/page.py` (§ 8.1);
- the event stream answers with the event log's lines as they are written
  ([`core.md`](core.md) § 6).

Two more answers are built beside what they carry, in `core/operations.py`,
which the vocabulary sits below. One is the plan answer: a plan, its digest
and its text. The other is a run's start line: its operation directory and
the steps it runs (§ 1).

### 7.1 Help

`Help {sentence, manual}` holds a sentence a person reads, and `manual`, the
chapter of the user manual that explains it, where it has one. `manual` is
never a contract or the plan ([`../README.md`](../README.md) § 3.1 M5). It
is a `Chapter {document, title, at, section}`:

- its file in `docs/manual/`;
- its title, such as `4 · Check it`;
- where the help names one, the section's anchor and heading.

`Help.of(sentence, manual)` builds it, where `manual` is a chapter's file or
`<file>#<anchor>`. The page says the chapter, and the section where there
is one, in the declaration's sentences (`sentences.manual`, § 8.1). `?`
opens the chapter in the document viewer, at that section. A schema's
description is a sentence and nothing else.

The page shows one help at a time, so its link repeats nothing. A help of a
field or a key links the manual only where its field states its own place
there, `manual`: the chapter and the section that explain it beyond its
sentence, chosen field by field ([`core.md`](core.md) § 2). Its sentence
never names that place. A field with no such place says its sentence alone.
The command line and a template's comments name the chapter once, for the
whole command or file ([`core.md`](core.md) § 2). A table's column knows no
command, so it says its sentence alone (§ 7.5).

### 7.2 Action

`Action {label, call, shell, command, effect, fills, help, note, on}` is
something a person may do.

- `call` is an operation with its request. Or `shell` is a line for what is
  no operation: a shell's activation line, a scheduler's interactive
  command, or `bash job.sh` in a job's folder, the second way to run a job
  that prep offers ([`jobs.md`](jobs.md) § 1.2).
- `command` is the line the command line writes for the action.
  `core/commandline.py` builds it once, and it is serialized with the
  action. The page shows each step's line from it, and an `on` step only as
  that line. The page never re-implements the mapping.
- `effect` is `reads`, `changes` or `removes`, from its operation's verb
  ([`api.md`](api.md) § 2), serialized with the action. The page tones its
  button by it, `removes` as destructive. The page asks before applying an
  action that is not `reads`, as the command line asks consent. The page
  decides neither.
- `fills` is each request field the action still needs, whole: a `Fill`
  {field, label, help, json_schema, example, required}. The person types or chooses
  it, and it is sent as the request takes it. Where what the field may take
  is narrower for the action's subject than its declaration, its
  `json_schema` says so, and the page offers that alone. Two examples:
  - the engines that can solve a study, a closed list of those names
    (`Fill.of(…, choices=…)`);
  - the words a key takes in `config set`: one, or one for each item of a
    list ([`config.md`](config.md) § 3.2).

  Its `example` is a value the field takes: a word, or a list of words where
  the field takes several.
- `on` is the machine the action runs on, by its record's name, where that
  is not the machine the page or the command line runs on. A surface writes
  such an action as a line for that machine. Its paths, the request's fields
  declared `path`, are written from the project's folder. A surface never
  runs it here, and the page draws no button for it. After the command, the
  command line writes:
  - the action's note;
  - where it is typed: "on the machine X describes", "in the project's
    folder there";
  - the example of each value still to fill, said as an example. It is
    written as words of a shell line, one for each of its words, so it runs
    as typed (`NAME e.g. gold_2`, `VALUE e.g. conda activate`).

  A value to fill is written as what it asks for, never as its example.

**Every next step is an `Action`**: a refusal's and an issue's `next`, a
state machine's action ([`core.md`](core.md) § 7), and a result field that
holds a command. The command line writes its `command`. The page draws a
button where the action may run here, and the line where it may not. An
action whose operation the page does not offer, one of the command line
alone ([`api.md`](api.md) § 2, `surfaces`), may not run here either: the
page draws its line, to copy, by the one `CopyLine` (§ 9.2). A
request model lives apart from its operation's code
(`<domain>/requests.py`). So a check builds an action without importing the
operation that runs it.

### 7.3 Field

`Field {label, key, required, value, json_schema, help, set}` is one value as a
person sees it. It is a request's field in an operation's form, or a key an
object may hold, in the help beside its text. The page shows a part's
detail as text (§ 8.3), and the person writes it.

- `value` is the TOML text the file holds, so a decimal stays the text it
  was typed as.
- `required` says whether what holds it must state it.
- `json_schema` is a self-contained JSON schema fragment of what it may
  hold. A quantity's fragment carries its dimension and the unit table's
  symbols for it ([`core.md`](core.md) § 11). A closed list's fragment
  carries `enum`, so a choice is no separate part.
- One builder makes the fragments of a project's parts. It joins each schema
  with what its formulation family and the property list declare. So a
  condition's parameters and a material's properties are keys like any
  other.
- `set` is the action that writes it, where one value is written alone, as
  a setting of `config set` is. A key's help has none.

A field that names another object is a port of its node
([`models.md`](models.md) § 11.2), never a field as well.

### 7.4 Issue

`Issue {severity, code, subject, label, sentence, message, file, line,
key, right, choices, next}` is one finding, with one name everywhere
([`core.md`](core.md) § 10):

- `subject` is the address.
- `label` is what a person calls it.
- `sentence` is what it says: its template, and its values kept apart as
  data ([`core.md`](core.md) § 12). The page draws the finding's sentence
  from it.
- `message` is the same sentence whole, as the command line prints it.
- `file`, `line` and `key` are where the person opens it in their editor.
  Every finding at a key has a `line`. The door reads it from the file's own
  text, a TOML key's line as a Python file's.
- `right` is the one value that would be right.
- `choices` are the values that would be right.
- `next` is its actions: operations that exist, never an edit of the
  person's file.

**A fix never chooses among alternatives.** Where more than one value would
do, it shows the choices and leaves the value to the person.

### 7.5 Table

`Table {columns, rows}` is built from its row model (`Table.of`;
`Table.over` for columns of several models). Each column's label is the
field's short name: the `title` its declaration gives, else its key, with
spaces for underscores. A column's label is never a heading written by hand
in a `report`. A column's help is the field's description, shown on hover.
It names no chapter: the chapter that explains a table is its command's,
which the command's help names (§ 7.1). A cell holds text its report
wrote, or an `Action`: a row's own next step. In the text, each number is
written by the one writer of a number, and each list joined by the message
renderer's one joiner ([`core.md`](core.md) § 12). No renderer writes a
cell its own way: the command line prints the text as it is, and the page
draws it, joining no list and writing no number itself (§ 9.2).

**A column whose name is data.** Some tables a report holds have a column
for each name that one field of a row holds many of. `result show` has two
([`models.md`](models.md) § 11.1): its table of every case, a column for
each observable, and an array's table, a column for each of its
coordinates.

Such a column is made by the one function that makes every column,
`view.column(model, key, name=…, operation=…, **values)`. The report hands
it the name, its own operation, and the values that fill the column's
help: the name, and the unit the column's cells are in, where they have
one.
- Its label is the name, as the data names it.
- Its key is the field's key and the name, `<key>:<name>`, kept apart from
  every field's key. A row's cell under it is keyed the same way.
- Its help is a line of the operation's own words in `reports.toml`
  (§ 7.7): the line the field `key` declares as its columns' help, by the
  line's key (`json_schema_extra={"column": "<line>"}`), filled with those
  values by the message renderer. It is never a sentence written in code,
  and never the field's description.

`schema check` holds each field of a result's model that declares
`column` to a line of its operation's in `reports.toml`, so a column named
by data never lacks its help ([`api.md`](api.md) § 2.4).

On the command line, a graph is written as its tables: its nodes, with
each fact a node shows under the fact's own label; its wires; and each
output holding a file, with the line that opens it. These tables are the
command line's drawing of a graph, never a block a report holds, and no
surface shows their columns' help. The tables are headed by the facts of
the node the graph names as its head (`heads`, § 7.6), as the banner heads
the canvas (§ 2.2). The project's description is one of those facts. Each
of the head's facts stands on a line of its own, never as a column of the
nodes' table.

### 7.6 Graph

`Graph {nodes, wires, boxes, heads, forms}` is every diagram the page
draws, in one shape
([ADR 0018](../decisions/0018-one-graph-from-description-to-execution.md)).
It is a block of a report (§ 7.7). The operation that derives it builds it,
and the one graph element draws it. `heads` is the node that heads it,
where one does. In `project graph` it is the project's own part, of the
layout's project kind ([`projects.md`](projects.md) § 4). The workflow has
none. That node is listed and never drawn: no card, and no wire's end. The
page's banner and its master list open with it (§ 2.2), and the command
line heads its tables with its facts (§ 7.5). `forms` holds the words of
each form a translator of the project's gives that a wire of the graph
carries, by its type: its row's `says`, from that translator's
declaration. Such a form is no file type of femkit's declaration, which
knows no project, so the graph that draws its wire brings its words, and
the page colours the wire by its category, `form`'s (§ 8.1):

- `GraphNode {address, family, kind, type, part, label, note, section,
  state, shows, ports, issues, files, keys, facts, run, opens, record,
  engine, actions}` is one field list for every node:
  - `address` is in the one grammar ([`projects.md`](projects.md) § 5).
  - `family` is `part`, `object` or `stage`, and `kind` is the kind within
    it, as its declaration names it. So the mesh recipe (`part`, `mesh`) and
    the mesh stage (`stage`, `mesh`) are told apart, each with its own icon.
  - `type` is its type within its kind, where its declaration has one: a
    condition's, a source's.
  - `part`, for an object, is the address of the part holding it.
  - `label` is what a person calls the node, and its card's name, in their
    own names. A part is called by its name. An object is called by its
    key, which for an entry keyed by a group is the group (`left`), and
    for an axis is its short name, as a case's label writes it (`size`). A
    stage is called by its kind. Where its job holds several of its kind,
    the stage adds what tells it apart, from its record: the part it
    brings, the translator it runs, the validation it runs (not built
    yet, plan § 4, H), or, for a geometry, the axis values that reach it,
    as a case's label writes them (`observe midpoint_potential`,
    `geometry width-0.2m`).
  - `note` is the person's note, as its file writes it: a part's in its own
    file, a definition's in its table. There is none where none is written,
    and none for a stage (§ 2.2).
  - `section` is its kind's, as the layout declares it; an object's is its
    part's ([`projects.md`](projects.md) § 4). A stage's `section` is the
    section it is made from, given with the node, so the page holds no table
    of stage kinds (§ 8.1).
  - `state` is its state's name, as its table names it, and `shows` is its
    card's word (below), for a part or a stage. An object has neither. A
    card says the word. The name stands in the inspector alone
    ([`api.md`](api.md) § 4.4).
  - `files` is each file it opens as, a
    `NodeFile {address, path, text, sha256, save, keys}`. A `NodeFile` holds its text, as
    the file holds it, and its SHA-256. A script's also holds its `keys`,
    the names under `defs` it can read (§ 8.3). The door reads them once, and a save
    sends them back ([`projects.md`](projects.md) § 7). A part opens as its
    file; a component also as its contract and its script. An object has no
    file of its own: the page shows its part's, the node `part` names, so a
    file's text is sent once.
  - `facts` is what a person reads of the node on its card, in their own
    names and values. Each is a `Fact {label, value, shows}` that its
    operation builds, drawn generically. In `project graph`, the facts are
    what the project's files give:
    - the project's description, as its file writes it;
    - the cases a study's `study prep` makes now, or why it cannot. They are
      never how many are written, which is prep's
      ([`models.md`](models.md) § 11.2);
    - a definition's value, written or computed, where one is at hand, in
      the unit it declares ([`models.md`](models.md) § 3, "Shown to a
      person");
    - an object's value: an axis's values, the material an assignment
      names, a condition's or a source's kind and value, each name as its
      file writes it and each number by the one writer of a number
      ([`api.md`](api.md) § 2.3);
    - the validation card's: *on* or *off*, under the label `enabled`, the
      key it reads, as prep reads it: *on* where `enabled` is `true` or not
      written. It is a fact `project graph` builds, in `stages.toml`'s
      `[shown]` words, as it builds the cases a study's prep makes (above).
      Its `validations`, where written, is its object type's `says`, shown
      as every object's value is. That card is the study's object
      `validation`, drawn on the flowchart as a card of its own
      (`canvas.cards`, § 8.1; [`validation.md`](validation.md) § 6; not
      built yet, plan § 4, H).

    A stage's `facts` are its design facts: what it is made from, the same
    on every machine ([`workflow.md`](workflow.md) §§ 2.1, 3). They are:
    - each axis value, on the first stage it changes;
    - the loop, on its solve;
    - on a geometry, how many cases share it;
    - on a solve, each line its engine lacks, read from its record, in
      the words `case show` says them by
      ([`translation.md`](translation.md) § 5).

  - `run`, for a stage, is its run part: what only the run layer fills, for
    the machine chosen. It holds its environment, whether its newest run
    converged, which run it took of each stage it takes from, and its sets'
    count, their one home ([`jobs.md`](jobs.md)); and, for a validation's
    stage, every notice of its newest run, each drawn whole and none
    dropped, beside its validation's `limits`
    ([`validation.md`](validation.md) § 6; not built yet, plan § 4, H). It is never mixed with
    `facts`, and the inspector shows it. It is empty without a machine.
  - `opens`, for a stage on a machine, is the line that opens its stage
    folder: a `shell` action that enters the folder, `cd <folder>`, written
    for the machine as every line for another machine is (`Action.on`,
    § 7.2). The folder's path is never a fact's text.

    Each fact stands under its label. A label, the loop's words, what a
    geometry says of the cases that share it and the validation card's
    *on* and *off* are femkit's own words of a card. Their one home is
    `stages.toml`'s `[shown]` ([`workflow.md`](workflow.md) § 2.1). The
    domain that builds the card reads them there, and both surfaces print
    them as given.
  - `record`, for a stage, is the parts and the stages its record names,
    what it is made from. Each is given by its address, which the page
    follows (§ 2.4), and by what a person calls it: a part by its kind and
    its name, a stage as the closing rule below names it.
  - `engine`, for a stage of a kind keyed by the engine, is the engine whose
    stage it is ([`workflow.md`](workflow.md) § 2.1). Such stages are each
    stage the engine's route composes, what follows the solve, and a
    validation's stage (not built yet, plan § 4, H). `engine`
    is never read from the stage's label. A geometry stage has none, since
    it serves every engine. No part has one: the flowchart is
    engine-neutral ([`workflow.md`](workflow.md) § 1). It is data: no card
    shows it, since the engine stands in the Runs header alone (§ 2.2).
    The command line's table writes what a node's ports name that is no
    node, and each fact, and on a machine each of its run part's, as a
    column under its label. It has no inspector, so a stage's folder
    stands there as its path.
  - `actions` is its state's next steps.
- `GraphPort {name, label, side, accepts, names, file, actions}` is a field
  or an artifact the node takes or gives. Its declaration types it: a `ref`
  annotation ([`core.md`](core.md) § 2), or an artifact type
  ([`workflow.md`](workflow.md) § 2.2). `name` is its key: data, by which a
  wire names it (`source_port`, `target_port`). `label` is what a person
  reads of it (the person, 2026-12-12):
  - **A port is named by its group**, where it is on one: `left`. A port
    that names no group is named by its key as the person writes it, its
    last name and never its path: `mesh`, `studies`. A stage's port has no
    words, no row and no connector of its own: every file its stage takes
    meets at one connector of its card, and every file it gives at another
    (§ 2.2). A click on the wire says what flows, the file's type in the
    words its type's row gives it (§ 8.1). Where the wire carries one
    type, its colour and the legend say it too.
  - **It repeats no wire.** Its words never name the node at a wire's
    other end. The wire shows that, and a click on the wire says it
    (§ 8.1).

  `names` is what a field holds, as its own file writes it: the group, the
  material, the definition. A port a wire leaves holds none: its wires say
  where it flows. `side` is `in`, for what it reads or takes, or `out`, for
  what it gives, such as a component's groups or a stage's outputs. For a
  stage's output, `file` is its path in its newest run, which must be
  finished, and `actions` is the lines that open it.
- `Wire {source, source_port, target, target_port, type, address, key}` is
  one reference, or one artifact flowing, of the type both ends declare. It
  runs in one direction everywhere: from what gives or is named to what
  takes or names it. For example, it runs from a component's group to the
  condition on it, or from a stage's output to the stage that takes it.
  `address`, for a reference, is the address of the value that names it.
  `key` is that value's key within the naming part's file, as a finding
  names it. An artifact flowing, a stage's output or a form a translator
  gives, has neither. A component's groups are its `out` ports. Every
  field naming a group of the component a study pairs is an `in` port,
  typed `group`, as the component's are: a condition, a source, a recipe's
  size, a group a script reads. A definition or a group a script reads is wired to the part
  whose script reads it, from what femkit's static reader finds in the
  script ([`models.md`](models.md) § 11.2). A group an observables part's
  script reads is wired from the component of each study its part reads.
  The part names its studies. A group a translator's script reads is wired
  from the component of each study it serves. Each pairing is its part's
  own, whatever study is in view. A group a physics or a recipe names is
  wired through the study's pairing (`project graph --study S`, the page's
  study context). Without a study, it is drawn unwired.
- `Box {address, label, kind, members, state, shows, actions}` is a grouping folder, a
  case's stages or the study's geometries
  ([`workflow.md`](workflow.md) §§ 3, 5). It is called "box" because
  "group" names a geometry's named group. Boxes of one kind never overlap.
  The study's geometries lie in a box of kind `shared`, its address the
  case boxes' joined by `+`. The page draws a
  grouping folder's box as a tag on each card it holds, never as a frame
  around them (§ 2.2). A case's box and the study's geometry box are the
  study's jobs ([`jobs.md`](jobs.md) § 1.2), and no card shows them: the
  job stands in the Runs header alone (§ 2.2). A case's box is named by
  its axis values, `size-0.05m` (`axes.label`), and the geometry box
  `geometry`, the same with a machine or without. A study with no axis
  that makes cases has one case, whose box is named as its job is,
  `elmer` ([`jobs.md`](jobs.md) § 1.2). Each carries its job's
  state's word and its next steps, as the job's table gives them, its
  ended line among them once its job reads `finished` or `ended`
  ([`jobs.md`](jobs.md) § 5.5): Prepare before prep, then its launch (§ 2.2). Each is what the
  Runs job chooser chooses, and its members alone are drawn (§ 2.2).
- **One plain word per card.** The words are a closed list, declared once
  in the vocabulary, `Shows`
  ([ADR 0019](../decisions/0019-section-order-block-states-axes-together.md)):
  - *up to date*: nothing to do;
  - *needs update*: it is to be made, or made again;
  - *needs attention*: the person must fix something first;
  - *waiting*: it waits on something else, a stage it takes from or its
    job;
  - *running*;
  - *failed*.

  Each state table of a thing drawn as a card declares its states' words
  ([`core.md`](core.md) § 7):
  - a part's ([`projects.md`](projects.md) § 8), a study that uses a broken
    part among them;
  - a stage's, its newest run's, and a job's, read from its stages'
    ([`jobs.md`](jobs.md)).

  The page colours a card by its word alone, the same in both drawings.
  Each word's colour is the page declaration's (§ 8.1). A card says its
  word. The state's name stands in the inspector alone
  ([`api.md`](api.md) § 4.4). The words' colour tokens in the page's
  styles are not built yet (plan § 4, G).
- **One relation between the views**: a stage's `record`. The page
  selects across the views by it alone. A stage's parts are read from it,
  and a part's stages are the stages that name it. A stage's job is the box
  it lies in.
- **The server says what a card says. The page draws it and adds
  nothing.** A card's words are its node's: its `label`, its kind, its
  state's word, its `facts` and its ports' `label` and `names`. Each is in
  the person's own names and values, and femkit's own words come from
  `[shown]` (above). **No identifier stands in a text a person reads**:
  - a case's box is named by its axis values (`Box`, above);
  - a stage is called by its `label` on its card, and, in any other text,
    by its job and its `label`: `mesh` of `size-0.05m`. A geometry, which
    the cases share, is called by its `label` alone;
  - a stage's folder is given as the line that opens it (`opens`).

  An address or a digest travels only as data, for an action: a wire's
  ends, a press that selects or opens, a save. The page writes no word of
  a card itself. The declaration gives only the joiners between the node's
  words (§ 8.1).

The flowchart (`femkit/models/graph.py`) and the workflow
(`femkit/workflow/graph.py`) are built with these models, and the page
draws each as § 2.2 says.

### 7.7 Report

`Report {blocks}` is what a result shows a person, as data. Each block is
one of these:

- a `Text`: one line a person reads. Its words are femkit's own, read from
  a table of words `reports.toml`, keyed by operation, and its values are filled by the
  message renderer ([`core.md`](core.md) § 12). No line is written by
  hand in code, nor are a cell's words or a column's help (§ 7.5);
- a `Code`: text a person copies as it is;
- a `Table` (§ 7.5);
- a `Graph` (§ 7.6);
- a `Next`: a heading and its actions.

A result's issues follow its blocks. `report` is a field of every result's
schema, computed from its fields, so the page's type is generated, never
written. A result builds its report from its own fields and decides
nothing ([`api.md`](api.md) § 2.3). A number its result holds, its report
writes by the one writer of a number ([`core.md`](core.md) § 12,
`number_text`). A plan carries the outcome it foresees,
with status `planned`, where its operation declares one. It never says a
thing is done. Its steps stand beside it, each heading said once above the
steps under it ([`api.md`](api.md) § 3). An operation whose outcome is not
known before it runs shows its steps alone. Prep's Preview is the whole of
what prep would write, as the earlier tool's Preview is "the one prep
entry, stopped before the save". The command line writes a report as text,
and a graph as its tables. The page draws it. There is one renderer for
each, so a new operation's result shows on both with no code of its own on
either.

## 8. What the server declares

### 8.1 The page declaration

The page declaration is `femkit/data/web/page.toml`, under schema. It is
served at `GET /api/page`, with what is derived when it loads beside it:
the groups of operations, and the family each address names. What is
derived is never written in the file (`page.Page`: the file's model
`PageFile`, then `groups` and `addressed`). The declaration holds these:

- **The app**: its name, its tagline (one sentence) and its mark.
- **The workspaces**, in order. Each has its key, title, icon, tagline and
  help, the operation whose document it shows, and the context it needs.
  Each has its **panels**, shown beside the document; the Project
  workspace's are its master list, findings, cases and progress (§ 2.2).
  A panel holds a
  read-only operation's document and its context, or none, the page's own:
  the running operation's progress, from the events and tail routes
  (§ 2.1). A panel says what of its document it shows (`shows`):
  - its report;
  - or its issues alone. The Findings panel shows `project check`'s
    findings without its parts table, which the graph already shows. Either
    is refused for a panel with no document;
  - or, for a panel with no document, the parts its workspace's own graph
    lists (`parts`, the master list, § 2.2).

  Runs shows `study flow` for the study and the engine in view, with the
  run facts of the machine in view laid over it (§ 2.4).
- **The groups of operations.** They come from the one table of command
  groups, `femkit/data/groups.toml` ([`api.md`](api.md) § 6), which the
  command line reads too. They are never written in page.toml. The table
  gives each group's title, icon and accent token, in the person's order
  of work, the table's own order. The page separates the groups visually (§ 10.2), and never writes a list
  of operations in its code. Each group's icon is among the icons the page
  imports from the icon set (§ 8.7). `page.load` holds each group's accent
  to a colour of the theme held to a contrast. An accent that fails is
  refused at the table's file.
- **The context**. The contexts are these:
  - project;
  - study;
  - `engine`, the engine a study's stages are for. It is the Runs
    workspace's, since `study flow` names its engine, and it is required
    (`models.requests.engine`, [`models.md`](models.md) § 11.1). Its
    choices are the engines that can solve the study chosen, by the one
    rule `solvers`.
  - `machine`, the machine whose run folder's facts Runs lays over the
    stages (§ 2.2). Its choices are `job machines`'.
  - `job`, the job a Runs drawing shows. Its choices are the job boxes of
    `study flow`'s graph for the study, engine and machine chosen (`Box`,
    § 7.6). The page draws the chosen one's members from the graph it
    holds. `job` is never a request field. Where nothing is chosen, the
    page chooses the first without asking (`first`, a context's flag,
    declared in page.toml). The chooser is § 2.2's.

  **A choice with one option is taken without asking**, wherever the page
  asks one: a context's chooser, and an action's fill whose choices narrow
  to one.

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
    engine's says that no engine has a route to the mesh the study asks
    for, by the one rule `solvers`.
  - what it depends on. A change of it clears the choice.
  - where the request field has a default, the word its empty choice shows
    (`unset`: `machine`, "this machine").
  - where a row may open nothing, the row key holding whether it does
    (`opens`: the project's `there`, false for a demo not placed yet). It
    is checked at load to hold a yes or no. Such a row is offered by no
    chooser.
  - where each choice says words beside its name from its row, the tag
    that says them (`tag`), as a landing's card says its row's (below): the
    row key holding the word, and the template that says it, `{value}`.
    The job's says its state's word alone, `{value}`
    ([`api.md`](api.md) § 4.4). The key, and every other key its template
    names, is checked at load to hold a word. A row holding no word there
    shows its name alone.

  A request field that takes a context carries the `context` annotation
  ([`core.md`](core.md) § 2). So a form opened in the Operations view
  starts from the context, and a document's actions, made for the context,
  carry it already. A field of a command that never takes the project you
  are in, `material import`'s `--project`, carries no `context`, so its
  form starts with it empty ([`materials.md`](materials.md) § 7). A
  workspace's `context` is what must be chosen before its document is
  drawn. The other contexts its request takes are
  choosers, and optional. A context with one choice is chosen without
  asking.
- **A workspace's landing** (`landing`): what it offers as cards before its
  context is chosen. Each is checked at load:
  - A card for each row of the operation that lists a context's choices
    (`cards`, `project`). Each card shows its `detail` (its studies), and
    the word its row holds under the tag's key, said by the tag's template
    (`tag`: a demo and its state, `demo · {value}`). A click opens it where
    its row opens (`opens`, above).
  - A card for each declared value of the field that starts a new one
    (`starts`, `project new`'s `source`).

  A card's actions are no list of the declaration's. They are its row's
  own, built by the server (§ 8.6), under the row key the landing names
  (`actions`). That key is checked at load to hold actions.
- **The breadcrumb** (`breadcrumb`). Each of these is checked at load:
  - its first step's word, `Projects`, what that step does, and the
    separator, each a word of the declaration;
  - the context whose choice its second step shows: the project;
  - the workspace its first two steps lead to: the one whose landing lists
    that context's choices, the projects list;
  - the word its last step says for a workspace, where that is not the
    workspace's title (`titles`: the Project workspace's `Parts`, the
    person's mockup; ADR 0031).
- **The kinds' icons**: one for each part kind, object type and stage kind,
  keyed by the node's `family` and `kind` (§ 7.6). An icon tells a kind; a
  color never does. This is the one home of a node's icon, which its card,
  its inspector and its entry in the parts' list each show.
- **Each family's drawing facts** (`families`): how a node of each family
  (§ 7.6) is drawn. It is a card, or a small card of its own. The node a
  graph names as its head is listed and never drawn (`heads`, § 7.6). Its
  look is its section's, as its node gives it (§ 7.6). The legend groups
  it by its section, or by its kind (`legend`). Its card's own ports are
  rows, each with its words, or, with no rows, one connector for each side,
  `in` and `out`, where every wire of that side meets (`ports`, § 2.2): a
  stage's meet so. A node the graph gives
  inside a part (`part`) is a row of that part's card, or, of a kind
  `canvas.cards` names, a small card of its own. The page reads these
  facts and branches on no family's name.
- **The cards' words' colours**: a design token for each word of the
  vocabulary's closed list (§ 7.6). A word without one is refused. The
  tokens themselves are `theme.toml`'s (§ 10.1).
- **The schemes**, light and dark. The system's scheme comes first and is
  the default. Then comes each scheme `theme.toml` declares (`schemes`),
  each with its name and icon (§ 10.2). The attribute that carries the
  choice is generated, never written in code. "theme" names the
  design-value file alone.
- **The person's theme** (`theme`). It names the read-only operation the
  page asks, once it holds its token, for what the person's theme changes:
  `config theme` (§ 10.3). It names the field of its result holding the
  text the page applies (`sheet`), so the page names no field. Each is
  checked against the operations at load.
- **A file an outcome names** (`download`). It names the field of an
  outcome holding the one-time address the file is taken from, and the
  field holding the name it is saved under ([`api.md`](api.md) § 2.3;
  § 1). So the page names neither. Each is checked at load to be a field of
  the file outcome's model that holds a text.
- **A page newer than its server** (`restart`). It names the operation whose
  line the page shows, to copy, where the server answers another digest
  than the bundle carries (§ 9.1). That operation is `serve restart`, a
  verb femkit declares, checked at load. Each server answers it as the line
  that restarts itself, naming its own port or socket. `says.server-older`
  and the words of the line's copy control (`controls.copy`) are written
  into the bundle, since an older server's declaration may not hold them.
- **The families each workspace draws** (`families`). So following a
  stage's `record` opens the workspace that draws the address's family.
  The family is read off the address by the first word of its form, as the
  declaration is served with it (`addressed`). That is derived when the
  declaration loads, from the layout's part kinds and the address grammar's
  made forms ([`projects.md`](projects.md) § 5), and never written.
- **The outcomes**: each step outcome's word and colour token. A word
  without a colour, or without a contrast, is refused.
- **The effects' words** (`effects`): what an action's mark says beside it,
  by its effect: it only reads, it changes something, or it removes
  something ([`api.md`](api.md) § 2). An effect without its words is
  refused.
- **The categories of the canvas** (`sections`). Each section of
  the layout has its colour, its shape and its own icon. The shape is a
  word of a closed list (`tab`, `square`, `round`, `notch`, `double`,
  `rounded`). The legend and the banner's count of its cards show the
  icon. None is missing, none is for what does not exist, and each colour
  is held to its contrast. A stage's card wears the colour and shape of the
  section it is made from, which its node gives (§ 7.6). The solve's
  section is the study's (the person, 2026-11-29: "the stage cards' shape
  follows its section as its colour does"). So a theme's colour of a
  section reaches the stages made from it, and a stage's icon is its
  kind's (above). **What a wire carries** (`wires`): each part kind and
  object type a wire may carry has its colour token and its words, keyed by
  its kind. **A file type**, an artifact a stage takes or gives, has its
  short name declared in its row, beside its file: in `artifacts.toml`,
  or, for the form one of femkit's translators gives, under that
  translator's `gives` ([`workflow.md`](workflow.md) § 2.2; the latter
  not built yet: plan § 4, T, *Open*). Its colour is its
  category's, the name before its `/`: each category of files has its
  colour, one of the theme's named colours, in page.toml (`files`). The
  page's tokens bind each category's colour once, to every type that
  begins with its name and `/` (§ 10.1), and each file type's words are
  served at run time with the declaration.
  So **adding an engine changes no page file and needs no rebuild**: its
  file types bring their own words and take their category's colour, and
  each stage's node gives its own section. A form a translator of the
  project's gives is no file type of femkit's, and the declaration is
  femkit's own and knows no project: its words, its row's `says`, come
  with the graph that draws its wire, `project graph` or `study flow`, in
  its `forms` (§ 7.6), from that translator's declaration, their one home,
  and it takes its category's colour, `form`'s, as every file type does
  ([`workflow.md`](workflow.md) § 2.2). A wire takes the colour of the
  part kind its type is, or of its file type, and never of a part kind its
  type only begins with. **The tags**
  (`tags`) are the colours a grouping folder's tag takes in turn; a job's
  box is no tag (§ 2.2). **The canvas's reading of the layout** (`canvas`)
  is the object kinds drawn as cards of their own (`cards`, the
  definition), each refused where the layout declares no such kind. The
  node listed and never drawn is each graph's own to say (`heads`, § 7.6).
- **The gate and the addresses.** These are the token gate's words, icon
  and mark, the page's own addresses (the bundle, the documents), and its
  API's routes (§ 1). Each route is its path under the API's path
  (`addresses.api`). A part a request fills is written `{name}`, or
  `{name:path}` where it may hold a `/`. This is the one home of the
  routes' grammar, which the page, the web adapter and its door each read.
  The health route alone is the server's own protocol's
  (`server/protocol.py`), since `serve start` and `status` ask it; it is
  checked at load to lie under the API's path. `schema docs` writes all of
  these into `frontend/src/generated/bundle.json`, so the bundle carries
  them before any token.

  **The page receives the server's grammar as data, and forms none of it.**
  The grammar is each operation's routes, given with it by
  `GET /api/operations` (§ 1); the token's key in the address's fragment,
  and the form of its header, `Authorization: Bearer <token>` (§ 5); the
  apply's field names, `request` and `digest`; the stream's media type and
  the keys of its lines (§ 1); the headers a read's tag travels in, `ETag`
  and `If-None-Match`, and the status that says it still stands, `304`
  (§ 1); and the separator that ends an address's
  form ([`projects.md`](projects.md) § 5). Each has its one home in the
  server, and the bundle carries what the page needs before its token.
- **The door's words** (`door`). They are what the web adapter and its door
  (§ 5) answer each request they refuse, by what it refuses. Each
  sentence's placeholders are checked at load. They also hold what the
  page's address says while the page is not built. No sentence of theirs is
  written in their code.
- **The documents' first** (`documents.first`): the document the viewer
  opens on.
- **The action machine** (`action`): its states, what each shows and
  offers, and each event's move (§ 9.1).
- **The notifications** (`notices`, a key renamed `notifications` with
  plan § 4, H): how many the stack shows at once, the newest (§ 9.2).
- **The lists of sentences** (`sentences`). They say a wire clicked and a
  help's place in the manual (§ 7.1). Each is a list of templates over the
  fields of `Wire` or `Chapter`. A port says no sentence of the page's: its
  words are its node's (§ 7.6). The
  first template whose every placeholder the thing said fills is used. A
  list is refused at load where a placeholder is no text field of its
  model, or where the last template of the list cannot be filled by every
  thing it says.
- **The severities**: each finding's severity, its icon and colour token.
  Its word is the one the command line says it by too, `commandline.toml`'s
  `[severities]`, which the declaration is served with: one word on both
  surfaces.
- **The controls and the page's sentences** (`controls`, `says`): every word
  the page says of its own, such as a button, a label, an empty list, a
  note's pencil and the banner's fold. Three of them are templates the
  page fills with a value, `line`, `copies` and `labelled`, each
  placeholder in the core's grammar ([`core.md`](core.md) § 2.1), checked
  when the declaration loads. A node's fact's label is no word of the
  page's: its node gives it (§ 7.6). So no sentence is written in the
  page's code (§ 11).
- **A workspace's first step** (`first`): what the hero offers before there
  is anything to show (§ 10.2).
- **The shortcuts**: each key, and the page's command it runs, such as
  `cancel`, which closes what is open: a menu, the legend. The kernel binds
  them (`kernel/keys.ts`) to whatever element is open. No key is named in
  an element's code: a tab strip's arrow keys, and Enter and Space on a
  card, are declared shortcuts too.
- **The empty states**: what a workspace says before there is anything to
  show.

Adding a workspace is an entry here and one view (§ 9.3). Loading the
declaration refuses:

- a part kind or object type of the layout without its icon;
- an icon of a kind the layout lacks;
- a workspace whose operation does not exist.

### 8.2 Parts and object types, one layout

Each part kind is declared once, in the project layout
([`projects.md`](projects.md) § 4): its folder, its file and its schema. So
is each object type inside a part: its table, whether it is named, and its
place in the chain's order. The door, the graph, the checks and the page
all read the layout. A kind is told by its icon (§ 8.1) and placed by its
section. A card is coloured by its word alone (§ 7.6), so no style names a
kind or a state.

### 8.3 Text, its help, and templates

Each node carries its **text**: its part's file as it holds it, comments
kept; an object, its part's (§ 7.6). It also carries its **keys**: a `Field` for every
key it may hold. One builder of fragments builds them from the schema, and,
for what a formulation, the property list, a mesher or an engine declares,
from those: a table of a mesher's or an engine's own options, `[gmsh]` or
`[elmer]`, carries the help line its declaration states. They are
the very fragments the loader's schema states (`schema.fragment`;
`view.Field.keys`, from `checking.keys`, each part module's `REGISTERS`'
`keys`). A key's `key` is its dotted path, as a finding names it. Each
entry the text writes, or shows commented out, is named by its own path. A
key's fragment carries `enum`, `unit`, `dimension` (base unit to power) and
`units` (the symbols the unit table reads for it). The editor's help on
hover and its suggestions are these and nothing else
([ADR 0024](../decisions/0024-codemirror-text-editor.md)). In a Python
script the editor offers the names under `defs`, from their one list
([`translation.md`](translation.md) § 10), as soon as `defs.` and each
dot after it is typed, and shows a name's sentence on hover. A script's
file carries them as its own keys, `NodeFile.keys`, built from that list
by the builder `project defs` prints from: the names that script can
read, a component's frame its own, the rest for the page's study
context. Its node's keys stay its part file's. So the editor's
suggestions are still a file's keys and nothing else. A file's
language, TOML or Python, is the declaration's, by its name's pattern
(`editor`).

The **templates** are femkit's project templates
([`projects.md`](projects.md) § 7): whole, working projects, each key with
its help as a comment. The page shows each template's parts to copy into a
file of the person's. `project new` copies one whole
([`projects.md`](projects.md) § 7). No value is asked for field by field
([ADR 0015](../decisions/0015-the-persons-files.md)).

Built:

- the templates;
- a node's text and its keys, with their fragments (`project graph`);
- each key's help on hover in the text editor, and its allowed values
  suggested as the person types;
- the help of a key a declaration states (`declared`, [`core.md`](core.md)
  § 2).

Not built: the palette of each template's parts to copy (plan § 4, G).

### 8.4 The way through

The project's next step stays in view, with its actions. It is the
project's first error in the chain's order, else the parts' next steps
([`projects.md`](projects.md) § 8).

### 8.5 What the page writes

The page writes a file the person wrote only through the text editor's
save, exactly as typed ([`projects.md`](projects.md) § 7). The save's plan
is the change's impact, shown before it writes
([`workflow.md`](workflow.md) § 10): what it breaks, which promise it
breaks, and which stages are made anew.
Otherwise the page writes only what an operation produces, such as cases,
runs and results, each shown as its plan first.

### 8.6 Projects

`project list` lists the projects under the projects root,
`paths.projects` ([`config.md`](config.md) § 3,
[`projects.md`](projects.md) § 1). `project new` creates one there, whole.
`study list` lists a project's studies. They are the context's choices
(§ 8.1).

femkit's demos are among them, a demo not placed yet too. The landing's
project cards, `project list`'s rows, show which are demos. They show a
demo out of date, where femkit's template changed, and a demo changed by
the person. Each such card has its state's next step as its action,
`project demos` or `project demos <template>`, with its plan shown first
([`projects.md`](projects.md) § 7). The row's `demo` holds its state in its
table's words, a word on its card by the landing's `tag` (§ 8.1). A demo
not placed yet has no folder to open, and its row's `there` is false. So
its card offers its actions alone, and no chooser offers it (`opens`,
§ 8.1).

Each card carries its row's own actions. The server builds them from the
project folder's table (`project_folder.toml`,
[`projects.md`](projects.md) § 7), as it builds a graph node's
(`GraphNode.actions`, § 7.6). They are copy, rename, move to the trash,
download as a zip, upload, a demo's next step, and the project's check. The page draws them with
the one `Actions` element (§ 9.2), and branches on no kind of project. Each
is shown as its plan first and applied on the person's press, as every
changing action is (§ 9.1). `project list --trash` lists the trash's
entries, each with its restore. A project's archive comes as the browser's
download once its apply ends. This is built; its browser test is not yet
(plan § 4, G). How a demo's card looks beyond its word, the person's
mockup, is not built yet either (plan § 4, G).

### 8.7 Schemas for the page

`schema docs` also writes JSON schemas into `frontend/src/generated/`: the
vocabulary's, the declaration's and the routes' answers', in their
serialization form. They are among the page's generated inputs, never kept
in git and written again before every build (§ 3;
[`definitions.md`](definitions.md) § 2.3). `web build` turns them into
TypeScript with `json-schema-to-typescript`. The icons the declaration
names become one generated module. No type of server data is written by
hand in the page.

## 9. The page's layers

Imports point down. Each layer is a folder of `frontend/src/`. The review
holds this ([`testing.md`](testing.md) § 3).

### 9.1 Kernel

- **The client** (`kernel/client.ts`) is the only code that talks to the
  server. It reaches each route by the grammar it receives (§ 8.1, "The
  gate and the addresses"): the bundle's addresses, and each operation's
  routes as `GET /api/operations` gives them. It is the one reader of the
  server's answers. Each answer comes back as ok, unchanged (to a read sent
  with its tag, § 1), refused (with its next steps), defect (with its log),
  token missing, unreachable or unreadable.
  Each is said one way, and never painted as data. One renderer draws the
  server's sentences (`Sentence`, § 9.2).
  - A refusal's and a finding's sentence comes as its template and its
    values ([`core.md`](core.md) § 12). The page draws each value from that
    data, each piece set apart drawn as code. It never finds a value by splitting a
    sentence on backticks.
  - A backtick in femkit's own words marks a word of femkit's as code: in a
    template, a help's sentence or a word of the declaration. The page
    draws it so.
- **A document is read once, and shared** (`kernel/document.ts`). A
  workspace's document, its panels' and its choosers' choices are each the
  answer of a read-only operation, its request taken from the context. Each
  is read once and held in the one store (below), by its operation and its
  request, with the tag its answer carries (§ 1). Every part that shows it
  takes the one held: the canvas, the list beside it, the inspector, a
  panel, and a chooser that reads the same operation. Where several ask at
  once, they take its one answer. A part drawn again, or a workspace opened
  again, takes what is held, while nothing below has made it old or asked
  for its check.

  A document is read again whole only:
  - when the context changes its request, which makes it another document;
  - after an action ended (§ 8.5): every document shown at once, and each
    other one held when it is next shown;
  - at a press of the workspace's Refresh (`controls.refresh`, § 2.2): its
    document and its panels'. Refresh sends no tag. It is the way past a
    time that misleads: an edit saved on another node of a cluster can show
    its new time late on the node that serves the page.

  At two other moments, a document held is checked rather than read
  whole. The page sends its request with its tag (§ 1). An answer
  `unchanged` keeps what is held, and nothing is drawn again. A new answer
  takes its place. The two moments are:
  - when the page is shown again: the browser's `visibilitychange` to
    `visible`, or the window's `focus`, since an editor in a window beside
    the browser hides no tab. Every document shown is checked at once, and
    each other one held when it is next shown;
  - while its answer says it is live (`live`, [`api.md`](api.md) § 2.3), at
    the interval of the motion token `timing.follow`, in place of a full
    read. It stops when an answer says it is not.

  A document held with no tag is read whole where it would be checked, and
  so is one both made old and asked for its check. No view asks the client
  for a document itself.
- **Never a blank window.** When femkit is rebuilt under an open page, a
  piece of the old page is gone from the server. Asking for it fails, and
  the page reads itself again, once for each build of it (`main.tsx`,
  `vite:preloadError`). A view that still cannot be drawn says so
  (`says.cannot-draw`), with its error and the control to read the page
  again (`controls.redraw`). It says so in the shell's one holder around
  each workspace (`shell/Recover.tsx`).
- **A page newer than its server says so.** The page may be rebuilt while a
  server started before still serves the older declaration and schemas.
  The bundle carries the digest of the declaration and schemas it was built
  from (`bundle.json`, § 8.1). The server answers its own digest with the
  declaration (`GET /api/page`). Where the two differ, the page draws
  nothing it cannot trust. It says, in the declaration's words
  (`says.server-older`), that the server is older than the page. Its next
  step is a line to copy: `serve restart` naming the server that served the
  page, by its port or its socket, so it never restarts another. The page
  never fails to draw for a reason it does not say.
  - The server's digest is the answer's `ETag`. The server computes it when
    it starts, from the declaration it loaded and the schemas its own code
    writes (`page.digest`, the function `schema docs` writes the bundle's
    digest with). Each file type's words, which the page reads from the
    server as it runs (§ 8.1), are left out of it, so a file type an engine
    adds makes no page newer than its server.
  - The line is the answer's `Femkit-Restart`, the server's own. The server
    writes it when it starts, by the command line's own mapping
    (`actions.command`, `page.restart`), from the declared `restart` and the
    address it listens on. It is a header, since the page reads nothing of
    an older server's declaration.
  - The sentence and the header's name are the bundle's own, generated from
    the declaration with the digest (`bundle.json`'s `older`). Where a
    server answers no line, the sentence stands alone.
- **The action machine** is one machine for every action, in every view.
  It is declared as a table in the declaration (`action`: each state with
  what it shows and offers, and each event's move). `kernel/action.ts` runs
  it generically. It is checked at load: every state must be reachable from
  the start, and every run must be able to end:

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

  Which states may also end `refused`, `defect` or `lost` (the connection
  gone, or the stream ended without an outcome) is the machine's, as
  `page.toml`'s `[action]` declares it.
  Every change is planned, shown as its plan first, and applied with one
  press, with its plan's digest.
- **The page state** (`kernel/state.ts`) is one store: the context, the
  workspace, the selection and the open drawer. The address mirrors the
  context, the workspace and the selection. A change of context or
  workspace is a history entry. A selection replaces the current entry.
  Nothing is applied from an address, and an action is never in one.
- **One store** (`kernel/store.ts`) holds what the page holds while it is
  open: the page state, the documents read, each by its request (above),
  the dialogs open, the runs, the notifications, the text typed and not saved, a
  plan's marks, and the scheme. Each is a store of the one kernel
  primitive. A view reads it through its hook and changes it through its
  own functions, never through a mechanism of its own.
- **The keys** (`kernel/keys.ts`) bind each declared shortcut (§ 8.1) to the
  page's command it runs, for whatever element is open. An element says
  what it does on a command, never which key it answers.

### 9.2 Elements — the design system

There is one component for each element. Each has its stylesheet, with its
classes prefixed with its name. Every view uses these and nothing else.
**Two tiers, one API each**:

- An element that renders server data takes one model of the vocabulary
  (§ 7) and the page's context. It never has a props shape of its own. Its
  words and behaviour come from the model and the declaration (§ 8.1),
  never from a literal.
- A **primitive** takes a small closed set of options and no server data.

The page derives nothing the server holds:

- an operation's routes, group, command words and fills come in
  `/api/operations`;
- a result is typed as what the page reads of every result (`Shown`:
  report, issues, whether it is live, status);
- a run's progress comes as the event log's fold;
- the operation that draws a graph builds every word of its cards: each
  node's name, facts, state's word and ports' words (§ 7.6);
- a field's label comes with its `Fill` or its `Field`, its declared title
  where it has one (§§ 7.2, 7.5);
- a table's cell comes written, as text or an `Action` (§ 7.5): the page
  joins no list and writes no number itself.

The elements `Keys`, `Confirm` and `Busy` are not built yet: plan § 4, G.

| element | renders | is |
|---|---|---|
| `Report`, `Text`, `Code`, `Table`, `Next` | a report and its blocks | A result as data. A table's columns' help stands on their heads |
| `ActionButton`, `Actions` | an `Action` | Any action. Its fills are asked first, then the action machine runs: one `Flow`, in a dialog or inline in the Operations view. Its outcome is kept until the person closes it. In a list, actions of one label are one press, with their count. That press opens a menu of each one's `command` and machine. An operation the page does not offer is drawn as its command line, to copy |
| `Issue`, `Issues` | an `Issue` | A finding with its next steps, at its file's line. In a list, findings of one severity, code and message are one entry, with their count, and their subjects on demand |
| `Graph` | a `Graph` | The node editor, for both drawings (§§ 2.2–2.4). A card is made from a graph node. It has a title bar in its group's colour, its kind's icon and its name. Its words are its node's, drawn as given (§§ 2.2, 7.6). A part's ports are always shown, one connector each, and its ports and objects are rows. A stage's card has no rows, and one connector each side at most, where every wire of that side meets: one wire joins two stages. Each connector stands on the edge facing its wires' other ends. An object kind `canvas.cards` names is a small card of its own. The graph's head is never drawn, but listed (the master list). A grouping folder's `Box` is a tag on the cards it holds, never a frame; a job's is none (§ 2.2). A node's note is one line under its name, after the declaration's pencil, cut short and whole on hover. The head's banner is fixed at the canvas's top-left while the canvas pans and zooms. The banner shows the part's name, note and facts, and each section's count. A fit stands the whole below the banner. The banner can be folded to the part's name. Each wire is on one card at each end. A card carries more than one of its node's wires only when its node has fewer cards than wires, and every card carries one before any takes a second. The shortest such assignment in all is chosen, and chosen again as cards move. Wires are smooth curves from connector to connector, those joining the same two drawn as one, coloured by their `type`, or in the plain wire colour where one carries several types, each ending at its input's triangle. Every marker is inside its card's border: an output is a round dot, and an input is a triangle pointing in. A legend shows the colours, each in the declaration's words. Every card is dragged freely, and the curves follow. The editor pans and zooms, and has a minimap. Clicking a wire lights every wire under the click and their ends, dims the rest, and says each file or reference they carry by the first `sentences.wire` template it fills. A second click lets them go. Selecting a card, or Tab to it, lights its wires and neighbours. The pointer passing over a card or a wire lights nothing (the person, 2026-11-27). |
| `Inspector`, `Fact` | a `GraphNode`, a `Fact` | The selected node whole: its name, its state's word with its state's name beside it, and never its address; its note, whole; its text and its facts; a stage's run part and the line that opens its folder; its findings and its actions; what it is made from, each by what a person calls it (§§ 2.2, 7.6) |
| `Parts` | a `Graph` | The master list beside the canvas. The graph's head stands at its head (`heads`), then every drawn card's node by its section. Each is in its category's look, with its state's word and its findings counted. A press selects it and brings its first card into view |
| `TextEditor` | a `NodeFile` and its keys: its node's, or a script's own (§ 8.3) | A file's text, on CodeMirror 6 ([ADR 0024](../decisions/0024-codemirror-text-editor.md)). It is read-only where shown, and plain text where edited. It shows each finding at its line and key, and each key's help on hover. It suggests a key's allowed values, and the keys the part may hold, as the person types. The file is always exactly what was typed. Its save shows its plan, the change's impact, before it writes ([`workflow.md`](workflow.md) § 10) |
| `Field` | a `Fill` | One request field, from its schema fragment: text, number, choice, boolean, list or record |
| `Steps` | a list of steps | Steps under their headings. Each heading stands once, above the steps after it that share it. The steps are numbered on across headings ([`api.md`](api.md) § 3). This is the one way a list of steps is shown |
| `Plan`, `Progress` | a `PlanAnswer`, the event log's fold (`LogState`) | A plan's steps, by `Steps`, each with its command, then its Preview and its findings. A run's steps as they go, by `Steps`, each said as its start line states it (§ 1), with the running step said |
| `Sentence` | a sentence the server wrote: a `Sentence`, its template and its values, or a text of femkit's own | Its words as they are, a word of femkit's own between backticks drawn as code; each value from its pieces, a piece set apart drawn as code. It is the one renderer of the server's sentences (§ 9.1) |
| `Key` | one `Field` of a node's keys | One key a file may hold: its path, its sentence, whether it must be stated, its choices and units, and its place in the manual. The text editor shows it on hover and beside a suggestion |
| `Help`, `ManualPlace`, `Context`, `Chooser`, `Notifications`, `Document` | a field's help, a `Chapter`, a `ContextPart`, a run's end, a document | `Help` and `ManualPlace`: a sentence on hover and on focus of its `?`. The `?` opens its place in the manual, where it names one: the chapter, at its section, in the document viewer. That place is said in the declaration's `sentences.manual`, in a help and beside a key in the text editor alike. `Context` and `Chooser`: the context's choosers; one with no choice to offer says its `empty`. `Notifications`: the one stack of what applied and what failed. Once built (plan § 4, H), it also says that a validation's stage finished while the page was open: where a document read again or checked anew (§ 9.1) holds a validation's stage whose state is `finished` and was not in the document the page held before, it adds one entry, of the tone `info`, keyed by the stage's address, so one stage is one row. The entry names the validation and its stage, has no grade, and opens the stage's card. It stays until it is dismissed, or until newer entries push it out of the stack; the notices stay on the card ([`validation.md`](validation.md) § 6). `Document`: a document of the viewer |
| `Keys` | a node's keys | The help of every key an object may hold, beside its text |
| `Button`, `Press`, `Entry`, `Tile`, `Input`, `Search`, `Switch`, `Trail`, `CopyLine`, `Icon`, `Tabs`, `Dialog`, `Drawer`, `Card`, `Badge`, `Empty`, `Banner` | — (primitives) | `Button`: a press, primary, quiet or danger. `Press`: a press with no frame of its own, such as a link, a step, a place in a file, or the way to the documents. `Entry`: one entry of a list; the one chosen is marked, with a tone's mark beside it. `Tile`: a card to press, with its actions at its foot. `Input`: the one text, number, choice or file input. `Search`: the one search field. `Switch`: one of a few choices, each an icon. `Trail`: a trail of steps, the last where the page stands. `CopyLine`: a line to copy, with its Copy control. `Icon`: an icon the declaration names. `Tabs`: one tab strip, with one tab stop and the arrow keys. `Dialog`: the one dialog, never the browser's. `Drawer`: a side panel on a narrow screen. `Card`: a surface. `Badge`: a word toned by its ancestor's binding. `Empty`: what to do first. `Banner`: the mark, name and tagline |
| `Confirm`, `Busy` | — | `Confirm`: the one confirmation. `Busy`: one cover for a long action |

### 9.3 Views

There is one `Workspace` view for every workspace that shows a document;
Project and Runs are its declarations. Operations and Documents are views
too. A view holds no form, table, plan, error or request code, and no style
but its arrangement. Adding a workspace is its entry in the declaration
alone.

### 9.4 Shell

The shell is these:

- the banner;
- the breadcrumb (§ 2.2);
- the workspaces, from the declaration;
- the scheme switch;
- the token gate, with its words, icon and mark from the generated bundle,
  before any token (§ 8.1);
- the flows' dialogs;
- the notifications;
- the drawers on a narrow screen.

The context's choosers are elements (`Context`), imported downward.

## 10. Styles and look

### 10.1 Five layers

| layer | owns |
|---|---|
| `femkit/data/web/theme.toml` | Every design value, declared once under schema. The schema is `Theme`, in `femkit/definitions/theme.py`, below every domain that reads it, with its one writer of the tokens as custom properties. `page.py` keeps only the bindings page.toml declares. `schema check` loads it. Under `color` it holds a palette scale; `[color.named]`, each named colour with its light and its dark; the opacities; and the pairs held to a contrast. Each named colour has its help, one sentence saying what it colours, in the comment directly above it, and a colour without one is refused. A contrast pair is a text on its surface, at 4.5:1, or a graphic, at 3:1; a pair below its minimum is refused at load. `space` is on the 4px grid, and a value off it is refused. It also holds `size` and `type`. `motion` holds the durations, the easings, and which timings reduced motion leaves. `layer` holds each layer's z-order and its shadow. `layout` holds the content's minimums. It holds the group, card-word and severity tokens the declaration names, and a name it lacks is refused. It is the one place a value changes |
| `frontend/src/generated/tokens.css` | Generated from `theme.toml` and the declaration by `schema docs`, with the page's other generated inputs (§ 3). Each value is a custom property, `--color-*`, `--space-*`, …, in both schemes. It holds each word of the declaration bound to its colour token (`page.bindings`): an element carrying the word in its `data-<attribute>` reads the token as `--<attribute>`. The seven attributes are a card's word (`shows`), a group of operations (`group`), a finding's severity (`severity`), a step's outcome (`outcome`), a section (`section`), what a wire carries (`wire`; a file type's by its category, once, for every type that begins with the category's name and `/`, § 8.1) and a box's tag (`tag`). So no page code names a colour. It holds nothing else. It is never written by hand, and never kept in git: `schema docs` writes it again before every build (§ 3). The person's theme is laid over it when the page loads, by the same writer (§ 10.3) |
| `styles/shell.css` | the page: body, the banner's place, the workspace bar, `main` |
| `elements/<element>.css` | one element each, its classes prefixed with its name |
| a view's sheet | arrangement only |
| anywhere else | nothing: no inline style, no raw colour outside `tokens.css` |

**No magic number**, in a stylesheet or in the page's code. Every length,
colour, duration, z-order and breakpoint is a token of `tokens.css`, read by
its name. A component's sheet holds tokens and arrangement only. The page's
code holds no literal size, colour or timing. The page's code is modules by
layer (§ 9): the kernel's data, state and client; the elements' one API;
and the views' composition. Each function does one thing, is used by every
caller that needs it, and is never copied.

- Spacing is a 4px grid.
- There is one font family.
- Focus is one style, the page's (`styles/shell.css`): a ring of one token's
  width and colour around whatever has the keyboard's focus, or around the
  frame of the one input inside it. An element never has a focus style of
  its own.
- Motion is short and honours reduced motion.
- A layout reflows by its content, with grids with a `min()` floor and
  container queries. A screen-width breakpoint is derived from the
  content's declared minimums, never chosen. The page's code computes it
  from the `layout` tokens (`kernel/tokens.ts`, `measure`), since a custom
  property cannot stand in a media query's condition.

ELK runs in a worker file the bundle ships, same-origin under the page's
`script-src 'self'`. The review holds the layers.

### 10.2 Look

- **Two schemes, light and dark, switched by the person.** A control in the
  top bar offers three choices: light, dark, and the system's. The system's
  is the first default. The browser alone remembers the choice, never the
  server. Both schemes are one set of tokens (§ 10.1), each value given for
  both, so no element knows a scheme. Every pair of a text and its surface,
  and every card's word's colour on its card, meets WCAG AA contrast in
  both.
- **A designed palette.** It has a neutral scale for surfaces and text, and
  one primary accent. Each group of operations in `groups.toml` has its own
  accent (§ 8.1). The cards' words have their colours. Each is a token,
  harmonious in both schemes. So the groups read as separate bands wherever
  they are listed, each with its title and icon.
- **The icon** is femkit's one logo, `docs/assets/femkit.svg`, the README's
  and the repository's. `schema docs` copies it into the page as its mark
  (`frontend/public/mark.svg`) before every build, so the two never differ
  (§ 3). It is the banner's mark, the page's icon and the
  documents'. It is legible at the browser tab's size and in both schemes.
- **A hero banner** stands at the top of the Project workspace before a
  project is chosen, and at the top of the landing page. It shows the mark,
  the name, the tagline from the declaration and the first step to take,
  over a gradient of the accent with a quiet depth effect. When a project is
  open, the banner folds into the top bar.
- **Visual effects**: soft elevation for surfaces, a hover and a focus
  state for everything that acts, and short transitions between states.
  Each is a token, and every motion honours reduced motion.
- Icons come from the Lucide set, named by the declaration. A card's colour
  is the token of its word, as the declaration gives it (§§ 7.6, 8.1).

### 10.3 The person's theme

The page's look is the person's to choose: its colours, its sizes, its
type, everything the theme holds. It needs no rebuild of the page
([ADR 0029](../decisions/0029-the-persons-theme.md)).

- **One format, one model, the person's file over femkit's.** The person's
  `<config>/theme.toml` ([`config.md`](config.md) § 3.3) is written in
  exactly the format of femkit's shipped `femkit/data/web/theme.toml`
  (§ 10.1): its palette, its colour bindings, its space, sizes, type,
  motion, layers and layout. It is read by the one theme model, `Theme`, in
  `femkit/definitions/`. There is no second schema. It is user
  configuration, the `config` domain's to read ([`config.md`](config.md)
  § 1), through the model and the tokens' writer in `definitions/`. It is
  the one declared overlay of a shipped file by a person's
  ([ADR 0029](../decisions/0029-the-persons-theme.md)). It overrides only
  what it sets. The theme the page draws is the shipped one with the
  person's file laid over it, table by table and key by key.
  `[color.named] section-mesh = { light = "#0072b2" }` changes one colour
  in one scheme, and every key it does not set keeps femkit's value. A key
  the shipped theme does not hold is an unknown name.
- **Checked, each entry on its own.** The core's one TOML reader reads the
  file ([`core.md`](core.md) § 2), and the theme model checks the merged
  theme. Each finding carries its line:
  - A name the shipped theme does not hold is a finding at its key:
    "`section-msh` is no colour here; did you mean `section-mesh`?"
  - A value the model refuses, such as no colour, a value off the space
    grid, or no opacity, is a finding at its key.

  An entry with a finding is left out, and femkit's value is kept there.
  Every other entry is still taken. A file that is not TOML lays nothing,
  with a finding `not-toml`. A file that is not UTF-8 text lays nothing
  either, with a finding `not-text`. A contrast pair (§ 10.1) that the
  person's values put below its minimum is a warning, naming both members
  of the pair and the ratio. The theme is then used as written: that is the
  person's choice.
- **One operation, both surfaces.** `config theme` is a read-only operation
  of the `config` domain ([`api.md`](api.md) § 2). It reads the file when
  asked. It answers with what the person's file changes, each value it
  sets that checks, and with the findings:
  - The values come as the custom properties' text, `--color-*`,
    `--space-*`, `--size-*` and the rest, under the selectors `tokens.css`
    gives each scheme. The one writer of the tokens writes this text: the
    one `schema docs` writes `tokens.css` with.
  - Its report is a table of the values and the findings, which the command
    line prints.

  The page asks it once it holds its token, as it asks any read-only
  operation (§ 1). It asks the operation page.toml names for it (`theme`,
  § 8.1), never one named in the page's code. It applies the text as a
  sheet of its own after `tokens.css` (`kernel/styles.ts`, `adopt`, which
  the page's policy allows, § 5). It shows the findings as a notification. Until
  then, the page is drawn in femkit's theme. A change to the file shows at
  the page's next load, with no rebuild and no restart. A size the person
  changes can crowd the page. The layout's breakpoints are read from the
  tokens as they then stand (§ 10.1, `measure`).
- **Two templates to copy.** `config init` writes femkit's whole theme,
  commented out, and the shipped colour-blind preset,
  `femkit/data/web/colorblind.toml`, beside the person's `theme.toml`
  ([`config.md`](config.md) § 3.3). femkit never reads either. The person copies one to `theme.toml` to
  start from it, or deletes `theme.toml` to go back to femkit's own.
- **The colour-blind preset: its held sets read from the declaration.**
  Every colour that carries meaning by its colour alone is held apart from
  the others of its set, for a person with protanopia or deuteranopia, in
  each scheme, as [`testing.md`](testing.md) § 3 measures it. The sets are
  read from the page declaration's own declarations, never listed again:
  - each section's colour (`sections`), which the stages made from each
    section wear;
  - each wire's colour (`wires`, and each category of files', `files`);
  - each card's word's colour (`[shows]`, the states, § 8.1).

  A grouping folder's tags would join the sets while their colour alone
  told them apart. Each tag names its folder in words (§ 2.2), so they do
  not.
  The preset holds every contrast pair of the declaration. It is a file of
  the theme's own format, read by the one theme model and loaded by
  `schema check` ([`definitions.md`](definitions.md) § 2.3).

## 11. Help and use

- Every element shows its `Help`. Every workspace shows its tagline. Every
  empty state shows what to do first. The project's next step stays in
  view, with its action.
- The words are the server's: the schemas', the formulations' and the
  declaration's. They are written by [`../README.md`](../README.md) § 3.2.
  The page names only its own controls, from the declaration.
- Every action has a key path. The shortcuts are the declaration's.
- A refusal names the field or the line it is about, and the form shows it
  there.
- A project is chosen from those under the projects root, or created there.
  The breadcrumb's first step returns to them from anywhere (§ 2.2).

## 12. Tests

- The vocabulary round-trips. Every action a document offers plans against
  its operation. Every template passes `project check`, and its comments
  are its schemas' help.
- The plans of `serve start`, `serve foreground`, `serve restart` and `web
  test` build the page where it is missing or older than its sources. They
  write the generated files where only those differ, and do neither where
  all is current (§ 3).
- The page works on any project the server describes. Served a project
  whose fields and kinds are renamed, it still shows them. This is the
  API's test of a page that names no field of its own.
- Review holds the page's discipline, never a test reading the page's code
  ([`testing.md`](testing.md) § 3, the person's decision). The discipline
  is:
  - no field, kind, operation, address or sentence named in its code;
  - no `fetch` outside the client;
  - no style outside `elements/` and the views' arrangement;
  - no raw colour or number outside `tokens.css`;
  - no hand-written type of server data.

  What tests hold is data ([`testing.md`](testing.md) § 3):
  - the `tokens.css` `schema docs` writes, against `theme.toml` and the
    declaration;
  - each contrast pair, computed from `theme.toml`;
  - the theme and the declaration, refused at load where a value or a name
    is missing;
  - the colour-blind preset: its sets of colours held apart under
    protanopia and deuteranopia, and its contrast pairs met;
  - every key of each theme `.default` file `config init` writes, as a key
    of the theme under its help.
- At each step of the page's work (plan § 4, G), every element is exercised
  in a browser. The Laplace project is shown in the page: every part, its
  help, its findings and its templates. The step is reviewed independently
  against [`../process/conventions.md`](../process/conventions.md) § 2.1.
