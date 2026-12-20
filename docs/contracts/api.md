# API — operations, the registry, and the surfaces over them

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** what an operation is and how it is declared
(`femkit/core/operations.py`); what a read rests on, and its check
(`femkit/core/reading.py`); the operation registry (`femkit/registry.py`,
with `femkit/reference.py` beside it); the list of femkit's surfaces; and the
command line over the registry (`femkit/cli/`). The web surface over it is
[`web.md`](web.md)'s.

## The short version

| rule | § |
|---|---|
| Everything femkit does for a person is an **operation**, declared once: its name, its request model and result model, its effect (whether it reads, changes or removes), and its lock subject | 2 |
| An operation that changes something is **plan, then apply**. The plan is printable, it is what `--dry-run` shows, and it is what the person consents to. It holds no moment, so two plans of an unchanged world are one | 3 |
| The command line and the web are **generic adapters**. Every command and route is derived from the declarations. Neither holds a decision, or a branch for one operation | 4; [`web.md`](web.md) |
| Three more ways in stand outside the registry, each for its reason: the install script, which hands every verb to `femkit env` before femkit's environment exists; `bash job.sh` in a job folder, which runs that job with no femkit installed; and `bash run.sh` in a stage folder, which runs that one stage | 1.1 |
| Request fields become options and arguments, and the field's description is the help | 4.1 |
| One result model gives the text a person reads, the JSON a program reads, and the exit code | 2.3, 4.3 |
| An operation's next steps are the actions its subject's state allows, through one function. None is written by hand | 2.3 |
| An operation reaches files, processes and configuration only through its **`Context`** | 2.4 |
| A read on the page records **what it rests on** as it runs, observed by the interpreter's audit events, so an answer the page holds is checked later by times and sizes alone. **Every command reads anew** | 2.4 |
| Adding a verb is one declared operation, and no surface file changes | 6 |

## 1. Why one layer

Every way to drive femkit calls the same operation, with the same request
model, and gets the same result model: a terminal, a script with `--json`,
the web page, a test. Behaviour cannot drift between surfaces, because there
is only one copy of it. A test drives an operation directly. A surface test
checks only the generic adapter, once.

### 1.1 The surfaces

Each way into femkit is named here once, with what it serves and why it
exists:

| surface | serves | why it exists |
|---|---|---|
| the command line, `femkit/cli/` (§ 4) | every operation | a terminal, and a script that reads `--json` |
| the page ([`web.md`](web.md)) | every operation but those marked for the command line alone (§ 2.2, `surfaces`) | a project drawn, as its flowchart and its runs, and a project the person's own tools may not reach |
| the page alone | `project save`, `project upload` (§ 2.2, `surfaces`) | the request is a text the person typed in the page, or a file the person sent from it |
| the install script, `scripts/install-env.sh` ([`envs.md`](envs.md) § 8) | every verb of `femkit env`, handed on unchanged | femkit's own environment must exist before femkit's Python can run. The script finds the package manager, makes that environment, and then hands over |
| `bash job.sh`, in a job folder `study prep` wrote ([`jobs.md`](jobs.md)) | that job: its stages' run scripts, in order. By hand, the study's geometry job runs first, then each case's job. `job launch` starts the same script. With `--dry-run`, it shows what each stage would link and run, and writes nothing | a study runs where femkit is not installed. Everything a job runs is written in the study's run folder at prep, and its runs write their own records, which femkit reads afterwards |
| `bash run.sh`, in a stage folder ([`jobs.md`](jobs.md)) | that stage's run, as `job.sh` runs it. With `--dry-run`, it prints how the run enters its environment and what it would run, and runs nothing | a stage is read, tried and run on its own: its run script is the one place that says how its run enters its environment and what it runs |

The registry builds the first three (§ 6). The install script, `job.sh` and
`run.sh` are no adapters over it: none builds an operation
([ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 4).

## 2. Declaring an operation

An operation lives in its domain package, in its operations module:
`femkit/envs/operations.py`, `femkit/config/operations.py`, and so on (§ 6
says when a domain has a second one). `schema check|docs` live in
`femkit/reference.py`, because they read every domain
([`framework.md`](framework.md) § 1).

- **An operations module serves the surfaces, and no other domain imports
  it.** What another domain needs from a domain, such as a check, a record
  or a reader, lies in that domain's library modules, which its own
  operations module uses too: the one check of a project lies in
  `models/check.py`; what a command on one study's stages chooses, its
  engine in `workflow/chosen.py` and its machine in the run layer's
  `jobs/prepare.py`. One operation composes
  others by running their plans within its own, each in a step of its own
  that holds the plan it runs (§ 3):
  - `env bootstrap` runs `config init`'s, `env install`'s and `schema
    docs`' plans;
  - `web build` runs `schema docs`' plan;
  - `serve start`, `serve foreground`, `serve restart` and `web test` run
    `web build`'s or `schema docs`' plan, in their own domain
    ([`web.md`](web.md) § 3).

  So `jobs/setup.py` imports the operations of `config init` and `env
  install`, and no other module imports another domain's operations.
  `schema docs` lies in `reference.py`, above every domain, so the registry
  hands it to the modules that run it (§ 6).
- **A type has one name across femkit.** No two of femkit's classes share a
  name, so a request, a result or a record is never taken for another by
  its name.
- **One verb for one act.** `study prep` is the one verb that prepares: it
  writes a study's stages and jobs, and prepares each of them to run
  ([`jobs.md`](jobs.md)). No verb prepares a stage or a job apart from its
  study.

### 2.1 A read-only operation

```python
class EnvListRequest(Model):
    """No inputs."""

class EnvRow(Model):
    name: str = Field(description="environment name")
    state: str = Field(description="observed state (envs.md § 2.1)")

class ListResult(Result):
    rows: list[EnvRow]
    @property
    def report(self) -> Report:
        return Report(blocks=[Table.of(EnvRow, [r.model_dump() for r in self.rows], "name", "state")])

ENV_LIST = Verb("env.list", EnvListRequest, on_machine=True, effect="reads",    # beside the request: femkit/envs/requests.py
                manual="1-install.md")

@operation(ENV_LIST, result=ListResult)
def env_list(req: EnvListRequest, ctx: Context) -> ListResult:
    """Every environment with its definition, state and GPU qualification."""
```

### 2.2 A changing operation

```python
@operation(ENV_INSTALL, result=InstallOutcome,     # a changing operation: its verb's effect is `changes`
           subject="plan")                          # its plan names the environments, `--all`'s too
class EnvInstall:
    """Install environments from their definitions (envs.md § 4)."""

    def plan(self, req: InstallRequest, ctx: Context) -> Plan: ...
    def apply(self, plan: Plan, ctx: Context, observer: Observer) -> InstallOutcome: ...
```

| declaration part | meaning |
|---|---|
| verb | a `Verb` (`core/actions.py`): the name and the request model, declared once beside the request. The declaration, and every next step that names the operation, read it. A withdrawn operation's name is kept nowhere (conventions § 2). A test holds every operation to its declaration. Every verb also states three things, none with a default. The first is whether the operation acts on the machine it runs on: this machine's environments, settings, records, jobs or servers. So a step of it for another machine carries that machine ([`web.md`](web.md) § 7.2). The second is its `effect`: `reads`, `changes` or `removes`. It is the one statement of whether the operation changes anything, and each `Action` of it carries it. Before applying one that is not `reads`, the command line asks consent and the page confirms ([`web.md`](web.md) § 7.2). The third is its `manual`: the chapter of the user manual that explains the command, by its file's name in `docs/manual/`. It is never its group's chapter where another chapter explains the command. The command's help ends with it, once. An option's or an argument's help never names it, and neither does the page's help of a field. That help links the field's own section of the manual, its `manual`. Every option the manual explains states one ([`core.md`](core.md) § 2; [`web.md`](web.md) § 7.1). A test holds each command of the command line to a chapter that shows it. A test's own verb names no chapter (`manual=None`). femkit's start refuses a verb of femkit's that names none (§ 6) |
| name | `group.verb` (`env.install`), or one word for a top-level verb (`doctor`). It is the command `femkit env install` and the route `/api/env/install` |
| request | a `Model`. Its fields are every input the operation takes. A `bool` field defaults to `False`, or the declaration is refused (§ 4.1) |
| `result` | a `Result` subclass (§ 2.3) |
| its effect | read from its verb, and never stated again. `reads`: one function, `(req, ctx) -> result`. It writes nothing but what any reader of a run writes through the run door: a job's word, and an ended job's address removed ([`core.md`](core.md) § 5; [`jobs.md`](jobs.md) §§ 5.1, 5.4). `changes` or `removes`: a class with `plan` and `apply` (§ 3) |
| `subject` | for a changing operation: the lock subjects it holds while applying (core.md § 5), from the request. Or `"plan"`, when they depend on what the plan observes, and the plan names them. `serve start` is one: on a login node, the server listens on a socket unless asked otherwise ([`web.md`](web.md) § 4) |
| `surfaces` | where it is offered (§ 1.1). By default, that is the command line and the page. The command line alone offers two kinds of operation. The first would stop or hold the server the page talks to: `serve start`, `foreground`, `restart`, `stop`. The second reads the person's shell: its path, its modules, its package manager. These are `env bootstrap`, `env install`, `env validate`, `config init` and `job probe`. The page's server is a child started clean ([`web.md`](web.md) § 4), which sees none of that shell, so the same operation run from the page would measure another machine than the person's. The mark is the operation's, so `job probe` without `--write` is the command line's too: it measures the same shell. A next step that names any of these is drawn on the page as its command line, to copy. The page alone offers an operation whose request is a text a person typed in the page, `project save` ([`projects.md`](projects.md) § 7). Its command-line form would be an option carrying a file's content (§ 4). The page alone also offers an upload the person sends from the page, `project upload`; on the command line, the person copies a file into the project themselves. The registry decides each surface's set once (`registry.offered`): the command line's commands, the page's routes, and the page declaration's check. The command line writes a next step that names an operation of the page alone as where it is on the page, never as a command (not built yet, plan § 4, G) |
| docstring | the command's help and the route's description |

The name is unique. A second `Verb` of one name with another request is
refused where it is made. The registry refuses a duplicate operation at
start (§ 6).

### 2.3 Results

```python
class Result(Model):
    issues: list[Issue] = []
    live: bool = False                    # what it shows may change with no action of the page's (below)
    def ok(self) -> bool                  # default: no issue of severity "error"
    report: Report                        # a property: what a person reads, as data (web.md § 7.7). Required:
                                          # a computed field of the result's schema, so its JSON carries it

class Outcome(Result):                    # the result of apply
    plan: Plan
    status: Literal["done", "failed", "planned"]    # `planned`: the outcome a plan foresees, nothing written
    log: str | None                       # the operation directory (core.md § 6); empty when each row names its own
    def ok(self) -> bool                  # status == "done" and no error issue
```

- `report` is built only from fields of the model, and decides nothing. The
  command line writes it as text, and the page draws it. The report is part
  of the result's JSON.
- **A result's fields hold data; its report makes the text.** A number is
  held as a number, with the unit it is in, and a name as a name. The
  report writes each, a number by the one writer of a number and a
  sentence by the message renderer ([`core.md`](core.md) § 12). Two kinds
  of field are text by their models: a graph's card facts, what the
  operation that draws a card says of it ([`web.md`](web.md) § 7.6), and a
  step's description (§ 3). Each number in them is written by the same one
  writer. Not built yet (plan § 4, 14m): these fields still hold text,
  `study prep`'s computed values (`PrepValue.at` and `.values`), the point
  of `case list`'s rows (`CaseRow.point`) and of `case show`
  (`CaseShow.point`), and a run's outcome in `case show`
  (`ShownRun.outcome`).
- A result field carries a description, as a request field does. The JSON a
  program reads is `model_dump(mode="json")`, and nothing else.
- An operation whose answer is a verdict (`doctor`: ready or not) overrides
  `ok()`. The exit code follows it (§ 4.3).
- **A result says whether it is live.** `live` is true where what the
  result shows may change with no action of the page's, so the page checks
  it again at an interval while it is ([`web.md`](web.md) § 9.1). Only
  `study flow` sets it, from its run facts, never by a state's name: while
  a job of its drawing goes, asked here by the one test of a job going, or
  a run of one of its stages has started, not ended and not passed its
  wall, by the run's own records, as a stage run by hand with `bash run.sh`
  does ([`jobs.md`](jobs.md) §§ 5.1, 5.2). A job started on another host
  whose start has no end record and no cut-off record cannot be asked from
  here; its runs' records say whether it is live. Every other result is
  never live. The command line prints nothing of it.
- **Next steps come from the subject's table.** Every next step an
  operation gives, in its outcome, its refusal or a finding, is an action
  its subject's state allows. One function builds it, the state machines'
  `Machine.next` ([`core.md`](core.md) § 7). An outcome that ends with
  one step of its subject's names that step's row: `project new`, `material
  import` into a project and `project demos` end with the project folder's
  `check`. The line a job ends with is prep's, composed by one function and
  written into the job's folder ([`jobs.md`](jobs.md) § 1.2), and no domain
  hands one down (§ 6). No operation writes by hand a step its subject's
  table holds. A step whose situation is no state of any table is built
  by `actions.command` where that situation is found: an install that failed
  offers its log, a name that is none of its kind's offers their listing,
  a request is offered again, a setting a command lacks is offered by
  `config/settings.py`. The job commands' next steps are their stages' and
  jobs' tables', and so is a save's impact's `job cancel`, for a job still
  running a stage it replaces ([`jobs.md`](jobs.md) § 5.5).
- **An upload in, a file out: one shape each, served by every surface.**
  - **An upload** is a request field declared `upload`
    (`json_schema_extra={"upload": true}`, [`core.md`](core.md) § 2). That
    is its one name, apart from the `file` a `ref` names and from a file the
    person writes. At plan, it holds the file's description alone: its
    name, its size and its SHA-256. So the plan is made, and shown, before a
    byte is sent. At apply, it holds the same, and the surface hands the
    apply the body as a stream beside the request, never in its JSON. The
    page streams the file as the apply's body ([`web.md`](web.md) § 1). The
    apply writes it through `persist.write_stream`, and takes it in only
    where its size and SHA-256 are the plan's: `project upload` does so
    ([`projects.md`](projects.md) § 7). The surface hands the stream to
    `Operation.apply(…, upload=)`, which hands it to the operation's apply
    beside the plan. An operation whose request declares no upload takes
    none. One that declares one never runs with none.
  - **A file out** is an outcome that is a file for the person to take away
    (`FileOutcome`: its name, its exact size, and, served by the web
    adapter, a one-time download address). It is made as it is read, and
    never written into femkit's home. `project archive` is one. Its
    operation declares, beside its apply, `stream(outcome, cut)`: the file's
    bytes in blocks, as its sources are read, never held whole. A source
    shorter than its plan measured ends them. A longer one is sent cut at
    its measured size, and handed to `cut` (`persist.zip_stream`,
    [`core.md`](core.md) § 4). The operation also declares `sources(plan)`,
    the folders the file is made from. `Operation.stream` hands the bytes to
    the surface, and writes each file cut into the operation's log, as a
    `cut` record ([`core.md`](core.md) § 6). Where the bytes go is the
    surface's choice alone, never a field of the request. The command line
    writes them into the file its own option `--to` names (§ 4.2). The page
    downloads them through the address ([`web.md`](web.md) §§ 1, 5). Its
    JSON form, for `--json` and as the apply route's last line alike, is the
    outcome as any: its name and size among its fields, and, from the web
    adapter, its address.

  No route of its own serves either. Each is an operation, planned and
  applied as any other.

### 2.4 Context

```python
@dataclass
class Context:
    env: Mapping[str, str]                          # the process environment, read once
    definitions: Path                               # the folder of femkit's definitions every operation
                                                    # reads (definitions.md § 2.2): the shipped one,
                                                    # `femkit/data/`, as from_process fills it
    now: Callable[[], datetime]
    def cached(self, key: str, factory: Callable[[], T]) -> T    # loaded once per context
    def fresh(self) -> "Context"                    # the same variables and clock, nothing read yet: what
                                                    # apply observes again with, never a read cached since the plan
    def release(self) -> None                       # in an apply: the runner's hold on its subjects ends (§ 3);
                                                    # once. A fresh context holds nothing to release
    @classmethod
    def from_process(cls, definitions: Path | None = None) -> "Context"
                                                    # the one way a context is made: the
                                                    # environment, the clock, and the shipped
                                                    # definitions, or a test's own folder
```

- The surface makes one `Context` per invocation, and passes it to the
  operation. femkit's home and its folders come from `core.dirs`, which reads
  `FEMKIT_HOME` from the process environment on every call (core.md § 3). So
  a test gives femkit a home of its own there, as every run apart from the
  person's does ([`testing.md`](testing.md) § 2.1).
- **The definitions are the context's.** `from_process` fills `definitions`
  with femkit's shipped folder, `paths.definitions()`, for every surface: the
  command line, the page's server, and a job's own femkit. Nothing else
  fills it: no variable, setting or option. Every operation reads its
  definitions under `ctx.definitions` alone, through the one loader
  ([`definitions.md`](definitions.md) § 2.2). A test makes its context by
  the same function, with a folder of its own
  ([ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md) decision
  3; [`testing.md`](testing.md) § 2.1). A context's `fresh()` keeps its
  folder. Two tables of femkit's own words are read from femkit's own
  folder once, with no context, by one loader each: the command line's,
  `commandline.toml` (§ 4), and each result's own report lines,
  `reports.toml` ([`web.md`](web.md) § 7.7), since a report is built from
  its result's fields alone (§ 2.3). `schema check` loads both. `ctx.env` is that environment, read once, for what an operation
  reads or passes on itself: the manager variable, a check's environment.
- Domain data is loaded through `ctx.cached`, by the domain's own loader:
  `definitions.catalogue.load(ctx)`, `config.settings.load(ctx)`. So a file
  is read once per invocation, and a `DefinitionError` surfaces before any
  step.
- **The two views.** A **view** answers, for a subject's address, its
  state, the state's word and its next steps, in one shape
  ([`core.md`](core.md) § 7). There are two. The design layer's is the
  opened project, for each part ([`projects.md`](projects.md) §§ 6, 8).
  The run layer's is the opened run folder, for each stage and job
  ([`jobs.md`](jobs.md) § 1). Each reads a file once and observes a
  subject once in an invocation, holds what it read for that invocation,
  and goes with it.
  - An opened run folder is held in the context, through `ctx.cached`: one
    for each run folder the invocation reads.
  - The opened project is handed whole from operation to operation, and
    never held in the context ([`projects.md`](projects.md) § 6).
  - `fresh()` starts with neither. An apply observes again with it (§ 3),
    and so does what reads after its own writes or a wait: prep's next
    steps, a cancel's outcome, and a launch waited on once its job ended.
- **Every command reads anew.** The command line keeps nothing from one
  command to the next: no answer, and no record of what a read rested on
  (below). So a command typed again reads everything again. Only the page
  holds answers, and checks them ([`web.md`](web.md) § 9.1).
- The context carries no domain types, so the core stays free of domains.

**What a read rests on** (`core/reading.py`). The web adapter answers each
read-only operation inside `reading.recorded()` ([`web.md`](web.md) § 1),
which gives what the read rested on, a `RestsOn`. While the read runs, the
recording notes each file the read opens and each folder it lists. It
observes them; nothing lists them by hand. It takes the interpreter's own
audit events, the ones a test counts reads by
([`testing.md`](testing.md) § 2.1): `open`, where it opens to read, and
`os.scandir` and `os.listdir`. It takes this request's events alone: a read
answered at the same time in another thread records its own. At each
event, before the read goes on, it notes:

- a file opened: its time and its size, or that it is not there;
- a folder listed: its time, which changes when an entry is added, removed
  or renamed;
- the folder that holds each file opened: its time. Python reports no look
  at whether a file is there (`stat`). So a file that comes beside one
  opened, as a run's `ended.json` does, is seen by its folder.

Everything outside code is noted: the person's files, the run folders,
femkit's home with its settings and machine records, femkit's shipped
definitions, which each invocation reads through its context, and a
process's own file under `/proc`, which is gone once the process ends. Code
is left out: a module Python imports is loaded once and held, so its file
changes no later answer.

Every path noted as not there carries the time of its nearest folder that
is there, so a path made later, at any depth, is seen as a change.

Four things raise no audit event. Each is closed where it is made, never by
a list of the places that meet it:

- **A path looked at without opening it**, for its time or for whether it
  is there. The core's readers look by opening: `persist`'s readers open a
  file and take its absence as their answer, so the `open` event notes it
  as not there. The door finds a fixed step of a form by listing its
  folder, never by asking whether the step is there
  ([`projects.md`](projects.md) § 4). Any other reader that decides by a
  path's time, or by whether it is there, adds it by `reading.looked`: the
  reader of one run adds each of a run's own files it looks at for the
  run's newest write ([`jobs.md`](jobs.md) § 5.2, rule 5).
- **A process the server started.** Its file under `/proc` keeps its time
  and size while the process lies ended and not yet reaped. So the server
  reaps each process it started once it ends, before every check
  (`process.reap`), and an ended process's file is gone, a change.
- **A lock asked whether it is held.** The kernel answers it, and no time
  shows it. The one asking of a lock (`locks.is_held`) marks the read as
  resting on what no event shows, so it gives no tag (below).
- **The clock.** A reader that compares the time now with a moment adds
  that moment, by `reading.until`. The reader of one run adds the moment a
  going run's wall passes, and the one test of a job going the moment the
  wall of a job started on another host passes ([`jobs.md`](jobs.md)
  § 5.1, rule 4), as the reader of one run does for the start of its job
  a run read from another host ran in ([`jobs.md`](jobs.md) § 5.2, rule
  3). A running run's words say the moment it last
  wrote, never how long ago, so an answer the page holds stays true until
  the run writes again ([`jobs.md`](jobs.md) § 5.2).

A read that starts a process rests on what that process reads, which no
event here shows. The definitions' program, run before femkit's cache holds
its values, is one ([`models.md`](models.md) § 3). Such a read gives the
page no tag to check it by ([`web.md`](web.md) § 1), so the page reads it
whole each time.

**A check opens nothing.** `RestsOn.still()` says whether what a read
rested on still stands. It looks at each file's and each folder's time and
size again, and compares the time now with the earliest moment added. It
opens no file and lists no folder. A file or folder gone, or come where
none was, is a change, and so is a file replaced whole by a rename: each
is noted by its inode too. It judges by times and sizes, never by content.

A file system stamps a write with its clock's tick, so a write of the same
size in the tick a read noted keeps its time. As git does with an entry as
new as its index, a file or folder whose time lies within one tick of the
moment it was noted is noted as unsure: a check of it never stands, and the
next full read notes it anew. The tick is the kernel's own coarse clock's,
asked of the kernel (`time.clock_getres`), never a number of femkit's. A
time that misleads beyond that, as on a file system shared between
machines, is passed by a full read: the page's Refresh is one.

```python
@contextmanager
def recorded() -> Iterator[RestsOn]    # what the block reads, for this request alone (above)
class RestsOn:
    def still(self) -> bool             # every file and folder as it was, and the clock short of each moment
    def tag(self, operation: str, request: dict) -> str | None
                                        # the answer's tag (web.md § 1); none where the read started a process
def looked(path: Path) -> None          # a file a reader decided by its time or size alone
def until(moment: datetime) -> None     # a moment past which an answer changes by the clock alone
def unseen() -> None                    # the read rests on what no event shows, a lock's state: no tag
```

## 3. Plan, then apply

```python
class Step(Model):
    id: str                                # stable within the plan, e.g. "build:netgen"
    describe: str                          # one line for a person
    argv: tuple[str, ...] | None = None    # the command it runs, when it runs one: apply runs this command,
                                           # and a descriptor known only then is shown as `<its name>`
    under: str | None = None               # the heading it stands under: what is done to its subject, said
                                           # once above the steps that share it. None: it stands alone

class Plan(Model):
    operation: str
    request: dict                          # the request, as JSON
    subjects: tuple[str, ...]              # the lock subjects apply holds alone: what it changes
    shared: tuple[str, ...] = ()           # those it holds shared: what it uses and does not change
    basis: dict                            # the facts the plan rests on, observed before it was made
    holds: dict = {}                       # what it decided that apply uses as decided: values measured,
                                           # a record, other operations' plans
    steps: tuple[Step, ...]                # empty: nothing to do
    issues: list[Issue] = []
    asks: tuple[Ask, ...] = ()             # request fields to ask for on a terminal (§ 3.1)
    report: Report                         # the outcome its plan foresees, where the operation declares
                                           # `outcome(plan, ctx)`: status `planned`, never saying a thing
                                           # is done. It is the page's Preview (web.md § 7.7). An operation
                                           # whose outcome is not known before it runs declares none, and
                                           # its steps are its preview
    def text(self) -> str
    def digest(self) -> str                # SHA-256 of its canonical JSON, the report left out: what an
                                           # apply must match is the request, the basis and the steps
```

**A step stands under what is done to its subject.** Several steps may be
one part of what an operation does to one subject, such as each
environment's steps in `env install`, headed by the environment's name and
its tasks' sentences ([`envs.md`](envs.md) § 2.2). Each such step names that
heading in its `under`, and its `describe` says its own part alone. A
heading is said once, above the steps after it that share it, wherever steps
are shown: the plan as text and on the page, and the steps of a run as they
go, on the command line and on the page (§ 4.4; [`web.md`](web.md) §§ 1,
9.2). The steps are numbered in one sequence across headings, so a step's
line never loses whose it is.

1. `plan(req, ctx)` observes state and reads definitions. It writes nothing
   but what any reader of a run writes through the run door (§ 2,
   `changes`). It starts nothing but read-only probes. It runs nothing but
   two declared pure computations:
   - a project's definitions, run in `model_prep` in their own process with
     a time limit. They write nothing but femkit's cache, where their result
     is kept by the SHA-256s it rests on, so a second plan reads it there
     ([`models.md`](models.md) § 3;
     [ADR 0022](../decisions/0022-one-prep-step.md));
   - each engine's input writer, called in femkit's own process. It is
     standard-library code of its engine's package. It is handed a case's
     facts, returns the form of its input, and reads and writes no file.
     femkit's renderer turns that form into text, and femkit checks the
     text against the list of lines it rendered. So the plan holds the
     solver's input it would write, byte for byte, and its preview shows it
     ([`models.md`](models.md) § 9.1;
     [ADR 0027](../decisions/0027-the-translation.md) decision 4). With the
     map (plan § 4, T, "The map"), the input writer is the engine's
     grammar: it is handed each value with its row of the engine's map, and
     it decides nothing ([`translation.md`](translation.md) § 7).

   `observe` never runs either of them. Its basis holds the person's files
   they read, each by its SHA-256, and the records the plan rests on, read
   without running them, never femkit's own code
   ([ADR 0036](../decisions/0036-a-card-is-made-from-what-it-depends-on.md)).
   So a change to any of them between the plan and its apply makes the
   apply stale, and the plan alone computes. Prep's basis is
   [`workflow.md`](workflow.md) § 7's. The plan lists every step with its
   command line.

   **A plan holds nothing that differs between two plans of an unchanged
   world**: no moment, no random value, nothing of the process that made
   it. So one request over the same facts plans to one digest. The page's
   apply plans again, and matches that digest against the plan the person
   saw ([`web.md`](web.md) § 1). A name or a record made from a moment is
   made when its step runs, at apply, and the outcome names it: a trash
   entry, a demo's `replaced/<moment>/`, the time a machine's record states.
   The plan says where it goes without the moment: to the trash, `.trash/`,
   or aside into the demo's `replaced/` ([`projects.md`](projects.md) § 7;
   [`jobs.md`](jobs.md) § 9.1).

   A state that does not allow the action raises `Refused` here (core.md
   § 7, `require`). An operation whose plan rests on facts declares
   `observe(req, ctx)`, the one place they are read. The runner calls it
   before `plan`, and keeps what it returns as `plan.basis`. What it reads
   under the runner's locks reads as it would under none: a process's own
   hold is no other's (core.md § 5). The plan names every subject it changes
   or uses: a build that uses an environment holds that environment shared.
2. The surface shows the plan and obtains consent (§ 4.2,
   [`web.md`](web.md) § 9.1).
3. The runner takes the subjects' locks: `subjects` alone, `shared` shared
   (core.md § 5). It observes again, and compares the facts with
   `plan.basis` key by key. Where any differs, or is there on one side
   alone, it refuses with `PlanStale` · `basis-changed`, offering the same
   request planned again; no step has run. The refusal names each fact
   that changed by its key, as data, its subject the first. An operation's
   `observe` keys each fact by the file or folder it is about, where it has
   one, so the refusal names that file or folder: prep's names each file,
   record and folder ([`workflow.md`](workflow.md) § 7; the person,
   2026-12-17). Otherwise it calls `apply(plan, ctx,
   observer)`, which runs the steps, writes the event log (core.md § 6), and
   reports each step to the observer.
   - An apply that waits once its writes are done, such as a launch waited
     on, ends its hold first, by `ctx.release()`. After that it writes
     nothing but what a reader of a run writes ([`jobs.md`](jobs.md) § 5).
   - An operation run within another's (§ 2) runs in one step of the
     outer plan, a step that holds the inner plan. Its apply shares the
     outer's recording, so each step is recorded once, and its steps are
     shown under that step (§ 4.4). Examples are `env bootstrap`'s
     installs, and the page brought up to date by `serve start`.
   - The first step that does not finish stops the run. The exception is
     steps that do not depend on one another (`env bootstrap`'s installs,
     envs.md § 7.3): then every step runs, and the run fails if any step
     did not finish.

```python
class Observer(Protocol):
    def operation_start(self, plan: Plan, where: Path) -> None   # where: the operation directory
    def step_start(self, step: Step, index: int, total: int) -> None
    def step_log(self, log: Path) -> None   # the running step writes its log here, as it runs
    def step_end(self, step: Step, outcome: str, log: Path | None) -> None
    def note(self, text: str) -> None
    def operation_end(self, plan: Plan, status: str) -> None
```

An empty plan asks no consent, and is still applied. It changes nothing,
writes an event log of no steps, and returns the operation's outcome. So a
changing command always answers with its outcome type: `config init` with
nothing to add still reports every key it kept.

### 3.1 Questions

Some values only the person can give, and install time is when the person
is there to give them: the activation's preamble and command, and the
projects root.
A plan names, in `asks`, each such request field it lacks:

```python
class Ask(Model):
    key: str                     # the request field the answer fills
    question: str                # one line
    context: tuple[str, ...]     # what the person should see beside it
    empty: Empty | None          # for a list a flag states empty: that flag's field, and what an empty list says
```

- The CLI asks them on a terminal, before consent, and plans again with the
  answers. A list field takes a line per item, ended by an empty line.
- For a list a flag states empty, the answer `none` gives that flag, and
  not the list. The question says so in plain words, from
  `commandline.toml`'s words and what an empty list says: for the preamble,
  "type none if this machine needs none".
- An empty answer is no answer, and the plan stands as it was.
- An answer is checked as it is given. An answer may hold characters that
  are not text, such as an arrow or erase key the terminal passed through,
  or the request model may refuse it. Then femkit says so, with the
  characters shown, and asks the question again. So one keystroke never
  ends the command.
- Nothing is asked under `--yes` or `--dry-run`, or without a terminal. A
  program reads `asks` in the `--dry-run --json` plan, and sends the fields
  itself.
- No domain module reads a terminal.

## 4. The command line — `femkit/cli/`

The command line has one click group per name prefix, and one command per
operation, built at start from the registry. The CLI package holds the
adapter, and nothing specific to one operation.

- Each group is a row of the one table of command groups (§ 6), with its
  one sentence and the manual's chapter that explains the group. The
  group's own help ends with that chapter.
- A command's help ends with the chapter its verb names (§ 2),
  `(manual: <chapter>)`, once. No option or argument repeats it
  ([`core.md`](core.md) § 2). On the page, every option the manual explains
  links its own section of the manual (§ 4.1).
- The command line's own words are data too: its own options, the question
  that asks consent, and the headings and lines it writes of its own. They
  are one declaration of this surface, `femkit/data/commandline.toml`, read
  by one model, `core/commandline.py`'s `CommandLine`
  (`commandline.declared()`). `schema check` checks it. The review holds
  every help to the lengths of [`../README.md`](../README.md) § 3.2 T2, as
  it holds the code's discipline ([`testing.md`](testing.md) § 3).
  No sentence of the command line's is written in code.
- A command or argument the person leaves out, or a value not among its
  choices, is said as the person types it, such as `--as` or `STUDY`. The
  refusal says what it takes, or the choices, and the next step, as every
  refusal gives one wherever there is one to give ([`core.md`](core.md)
  § 9).

**A flag is one of femkit's own options, never a calculation's value** (the
person, 2026-11-25). A request field chooses how femkit acts, and it is
generic and justified where it is declared. It may choose:

- which machine, `--machine`: a second machine is a second run folder
  ([`jobs.md`](jobs.md) § 1);
- whether to wait, and whether to only show;
- what to display;
- a setting of femkit's own at install;
- whether an install takes an environment's developer tools
  (`--with-dev-tools`, [`envs.md`](envs.md) § 3.7);
- which party solves;
- which earlier run a launch reads (`job launch --from`,
  [`jobs.md`](jobs.md) § 2).

What a calculation is, such as its resources, a recipe's description of its
mesh, or a definition, is stated in the person's files and scripts. An
option never sets, overrides or tunes it. So no command writes into the
person's files behind their own editing. One value alone is restated by an
option: the job's wall, `job launch --wall`, for that launch alone.
Everything else a job asks is decided at prep, from the study's tables, and
a launch sends what prep wrote ([`jobs.md`](jobs.md) § 5;
[ADR 0037](../decisions/0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 6).

One option chooses which party solves, the person's own decision
(2026-11-27): `--engine`, the engine that solves a study, which no file
names. It is a choice of party, switched at any time. It is never a value of
the calculation, which every engine solves the same
([`workflow.md`](workflow.md) § 7;
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 1). It is one request field, `models.requests.engine`. Every
command that names who solves takes it, as every command that reads or
writes a study's run facts takes one field for the machine,
`jobs.requests.machine`, `--machine`. [`framework.md`](framework.md) § 7.2
lists those commands. `case list`, which shows cases alone, takes none.
Every next step femkit composes for a run folder carries its `--machine`,
as it carries `--project` ([`jobs.md`](jobs.md) §§ 1, 1.2). Each command
declares with the engine's field whether it is required, or whether it
takes two of it. No command reads its
absence as no engine chosen. A missing one is refused one way,
`engine-unchosen`, offering each way of completing the field from the
engines that can solve the study, as the field declares it once
([`models.md`](models.md) § 11.1;
[ADR 0027](../decisions/0027-the-translation.md) decision 14).

### 4.1 From request fields to options

| request field | command line |
|---|---|
| `json_schema_extra={"cli": "argument"}` | a positional argument. A `list[...]` field takes one or more |
| `json_schema_extra={"cli": "words"}` | a positional argument whose words are taken as typed, a word that begins with `-` among them: `config set`'s value, such as a preamble line `module load mamba` ([`config.md`](config.md) § 3.2). A word that looks like an option its command does not know goes into that argument. The command's own options are still read as options |
| `json_schema_extra={"cli": "--from"}` | an option spelt so, where the field's name cannot be the word: `project new`'s `source` is `--from` |
| `bool`, default `False` | a flag, `--name`. A `bool` field with another default cannot be written as a flag, and is refused when the operation is declared |
| any other field | an option, `--name VALUE`. A `list[...]` field repeats it |
| a field with no default | required |

Every option is one the person may type, and every help and form shows it.

- Underscores become dashes (`cuda_architectures` → `--cuda-architectures`).
- **A study is the first argument.** Every command that needs a study names
  it first, as the argument `STUDY`: `study prep STUDY`,
  `study flow STUDY`, `result show STUDY`, `result compare STUDY`. A command
  for which a study is optional takes it as an option, `--study`:
  `project graph`, `case show`, `case match`.
- **The request model alone validates a value.** The adapter passes the
  words as they are typed, with no type or presence check of its own. So a
  missing argument and a word that is no number are the request's problems
  like any other. Both surfaces get one refusal for them
  (`Operation.request_from`, built by `operations.refused`): a
  `UsageError`, its subject the operation. Its code is `field-missing`
  where every field it names is missing, and `invalid-request` otherwise.
  It names each field as the person writes it (`commandline.spelt`:
  `STUDY`, `--as NAME`), with its help or its choices, never in pydantic's
  words. Its next step is the request offered again, with the fields given
  right kept. It exits 2, and under `--json` it prints the refusal's JSON.
  A refusal of the declared pairs below has the same kind and subject, and
  a code of its own: `options-contradict` for two that clash, and
  `option-unchosen` for none given of a pair.
- **A problem of the whole request names no field to give again.** So its
  refusal says why, and offers no next step ([`core.md`](core.md) § 9).
  Two such problems exist:
  - **Two options that clash.** Where the clash is declared on the
    request — on its field (`contradicts`, [`core.md`](core.md) § 2), in
    its domain's `requests.py` — it is refused the same way in every
    command: by one check, `operations.paired`, at the request's one door,
    `Operation.request_from`, once every field reads. The refusal names both
    options as the person gave them, and gives no next step.
    `commandline.contradicting` is the one home of that sentence. For
    example, `serve stop --socket --port 8001` is refused this way.
  - A value that the request as a whole refuses.
- **None given of two options a request takes exactly one of** is refused
  the same way in every command, by the same check. The refusal names
  both as the person types them, with a value where one takes it
  (`--project PROJECT`), in the sentence of `commandline.neither`, and
  offers the command again with each, the option's help after `#`. Each
  such pair is declared on its field (`either`, [`core.md`](core.md) § 2),
  which also makes the two clash. For example, `env install` with neither
  `NAMES...` nor `--all` is refused this way. A rule that rests on a
  value is the command's own: `config set` with neither words nor the
  flag that states its key empty is refused about the key, since which
  flag a key takes rests on the key ([`config.md`](config.md) § 3.2).
- **Help** is the operation's docstring and each field's help
  ([`core.md`](core.md) § 2).
  - A field whose values are declared data names them as they are declared
    now (`json_schema_extra={"choices": "importers"}`: the importers, the
    environments, the templates). They are read when the help is shown,
    never at import.
  - A positional argument cannot carry a help. So an argument's help is
    listed under the command's help, under the declaration's heading.
  - The last line is the chapter its verb names, `(manual: <chapter>)`. It
    is the one place the help names the manual. An option's help is its
    sentence alone. On the page, every option the manual explains links its
    own section of the manual, by its field's `manual`
    ([`core.md`](core.md) § 2).
  - An option's metavar is what a refusal writes it with
    (`commandline.spelt`). It is its closed list's choices, each as the
    shell takes it (`--activation 'source activate'|…`), or else its
    field's name in capitals (`--from SOURCE`), never click's type. `...`
    follows an option given once for each value: `--mpi MPI...`.
- **One mapping, both ways.** This table is `core/commandline.py`. The
  command line parses a command by it, and an `Action`
  ([`web.md`](web.md) § 7.2) is written as the command a person types by it.
  So a refusal's or a finding's next step, wherever it is made, is the
  command this adapter would accept.

### 4.2 Options every command has

These options are declared in `femkit/data/commandline.toml`'s `[options]`.
That is the one declaration every command's options are built from, and a
refusal names them by it. Each option is declared with:

- the name its callback is handed it by;
- its spellings and its help;
- whether only a changing command has it, or only one whose outcome is a
  file;
- what a value it takes is written as;
- whether it lets a changing command go on without a terminal to ask on.

| option | on | meaning |
|---|---|---|
| `--json` | all | print exactly one JSON document on stdout. It is the result (for a changing operation, its outcome, even when there was nothing to do). For `--dry-run`, it is the plan. For a refusal, it is `{"refused": …, "code": …, "subject": …, "message": …, "sentence": {…}, "next": […], "issues": […]}`, its `sentence` the template and the values as [`core.md`](core.md) § 12 holds them. For a defect, it is `{"defect": …, "message": …, "log": …}` (core.md § 9), and the traceback goes to stderr |
| `--dry-run` | changing | print the plan and stop. It never asks. It writes nothing but what any reader of a run writes through the run door (§ 2). It starts nothing but the plan's read-only probes, and runs nothing but its declared pure computations (§ 3) |
| `--yes`, `-y` | changing | consent given in advance |
| `--to FILE` | one whose outcome is a file (§ 2.3) | the file the outcome is written into, by its path from the folder the command runs in, with `~` expanded. It is required, except with `--dry-run`: without it, the command is refused, `UsageError` · `to-missing`. It never writes over a file there: that is refused, `Refused` · `to-exists`. The one function that owns the destination refuses both, before the plan is shown. It is never inside a folder the file is made from (`Operation.sources`): that is refused once the plan is made, before it is shown, `Refused` · `to-inside`, naming a place outside. The file is written whole or not at all, and a file that appears there meanwhile is never written over (`persist.write_stream(…, replace=False)`) |

**Consent.** With a non-empty plan and no `--yes`, the CLI first asks the
plan's questions (§ 3.1). Then it prints the plan and asks on a terminal.
Without a terminal it refuses (`ConsentDeclined`). Progress goes to stderr,
through a terminal observer, so stdout holds only the result.

### 4.3 Exit codes

| code | when |
|---|---|
| 0 | the result's `ok()` is true (including "nothing to do") |
| 1 | the operation ran and `ok()` is false, or an exception that is not a `Refusal` (a defect), reported with its log path |
| 2 | a `Refusal`: bad usage, a declared file that does not load, a state that does not allow the action, a held lock, consent declined, a stale plan. It is reported with its `next` commands |

### 4.4 The text a person reads

It is built from `core/text.py`, so every command reads alike. Its words are
written by [`../README.md`](../README.md) § 3.2.

- **The first line is tagged** `[group verb]`, as in `[config init] …`, and
  says the outcome in a few words. The details follow, indented.
- **Values are shown as typed**, never as Python or JSON: a path as a path,
  a command line as a command line (`module load mamba`), a list joined by
  spaces, and `unset` and `none` in words (`text.show`).
- **A state is said by its word** (the person, 2026-12-12). On the page, a
  card, a chooser and the master list say the word a person reads
  (`needs update`) ([`web.md`](web.md) § 7.6). The state's own name
  (`not_run`) stands in the inspector alone, beside the word: the side
  column's tab that shows one node whole ([`web.md`](web.md) § 2.2).
  The command line has no inspector. It writes a state as its word,
  then its name: `needs update (not_run)`. A subject that
  is not drawn as a card has no word, and its state's name stands alone
  ([`core.md`](core.md) § 7).
- **A sentence with values** — a refusal's, a finding's, a file's
  problem's — is a template with named values, and the message renderer
  forms each value by its type, in every layer that writes one
  ([`core.md`](core.md) § 12).
- **Rows are aligned columns.** A note about a row follows it, after `#`.
  Each cell is printed as its report wrote it ([`web.md`](web.md) § 7.5),
  never as `str()` of a value.
- **A finding** is one line, marked `x` (error), `!` (warning) or `-`
  (info). Each mark is the command line's declaration's (`commandline.toml`,
  `[marks]`). Indented under it come:
  - where the person opens it: `<file>, line <n>: <key>`;
  - the one value that would be right, `right: <value>`, or the values that
    would, `one of: <a> or <b>`, each as the file writes it
    ([`core.md`](core.md) § 10), a long list in one short line
    ([`core.md`](core.md) § 12);
  - the commands that resolve it.
- **What to do next** is `next -- <sentence>:` and the commands, one to a
  line, indented, with prose after `#`.
  - A printed command is one a person can paste: `femkit …`. `femkit` is
    the launcher `env bootstrap` links from `~/.local/bin`, or from the
    folder its `--bin` named. It is on the path of any shell that has that
    folder on it, and of one where the control environment is activated
    ([`envs.md`](envs.md) § 8). femkit itself is never installed.
  - Contracts write commands the same way, or leave out the leading
    `femkit` (`env install NAME`) where the context makes it plain.
- **A refusal** is `[group verb] refused: <reason>`, and `next -- instead:`
  with the commands its state allows. A refusal that rests on findings
  prints them first, each as a finding above, and its tagged line after
  them ([`core.md`](core.md) § 9). So the tagged line is the first line of
  the refusal's own words.
- **The command line's own words** are `commandline.toml`'s (§ 4):
  `next --`, `right:`, `one of:`, `plan:`, the question that asks consent, a
  command's `Arguments:`, and what the progress says. Each has its
  placeholders in the core's grammar ([`core.md`](core.md) § 2.1).
- **Progress** goes to stderr.
  - An operation with steps first says, as `[group verb]`, how many there
    are and where their logs are. The log folder names what it acts on: its
    one subject, or, acting on none or on several, the operation
    ([`core.md`](core.md) § 6).
  - Each step is numbered (`[ 3/16] configure netgen`), and ends with its
    outcome and the time it took (one line only, for a step done at once).
    The heading it stands under (§ 3) is said once, above the first of the
    steps after it that share it. A step that did not finish shows its
    log's path and last lines.
  - An operation run inside another's step (`env bootstrap`'s installs,
    `env install`'s validate, `web build` run by `serve start`) is
    indented under that step.
  - On a terminal, a running step whose log the observer was told of shows
    one line under it, rewritten in place about once a second: the time it
    has run, and its log's last line, cut to the terminal's width. The line
    is erased before anything else is printed, and when the step ends, so
    it takes no room. Output that is not a terminal never gets it.
  - Paths under the home directory are written from `~`, in every message,
    finding, table and setting's value a person reads. `--json` keeps the
    full path. So does a command offered as a next step, since the shell
    never expands a quoted `~`.
  - A count names its noun in English's plural (`1 study`, `2 studies`), by
    the one helper, `sentence.count`.
  - With `--yes`, the plan is printed first, its steps only. Its findings
    come with the outcome. The runner carries them there, once, for every
    operation; no apply copies them. `--dry-run --json` and the page's
    `/plan` answer in one shape, `PlanAnswer`.

`--json` is for programs: the model as JSON, indented.

## 5. The web application

Its routes, `serve`, and the page are [`web.md`](web.md)'s.

## 6. The registry — `femkit/registry.py`

```python
DOMAINS = ("femkit.config.operations", "femkit.envs.operations", ...)
PARTS: tuple[str, ...] = ("femkit.models.project", "femkit.materials.material", ...)
                                             # the modules that own part schemas, each declaring REGISTERS
MACHINES: tuple[str, ...] = ("femkit.envs.control", "femkit.envs.state", ...)
                                             # the modules that bind a state machine of femkit's, each
                                             # declaring its states.Binding among its names
def operations() -> dict[str, Operation]     # imports DOMAINS and PARTS when called, never at import
def registrations() -> list[tuple[str, Registration]]   # what each module of PARTS registers, in their order
def part_checks() -> dict[str, tuple[Check, ...]]   # each check PARTS declare, by the key of the schema it
                                             # checks, each registered with the check frame
def register_parts(name, registers: Registration) -> None   # what the module `name` registers, with the door
                                             # and the check frame, beside every other name's, replacing what
                                             # `name` registered before. part_checks does this for each
                                             # module of PARTS, and a test for a part kind of its own
def register_verbs(name, verbs: Iterable[Verb]) -> None   # the verbs the module `name` declares, handed to the
                                             # vocabulary beside every other name's, replacing what `name`
                                             # handed before. femkit's start does this for each module of
                                             # DOMAINS, with its operations' verbs, and a test for verbs of its own
```

The registry holds three lists, each the one list of its kind: where
operations live, where part schemas live, and what binds a state machine.
It is also the one place that hands the design layer the run layer's
answers (below).

- Adding a verb to an existing domain changes only that domain's operations
  module.
- Adding a domain adds one line here. So does adding a second module to a
  domain whose operations serve another subject (`jobs.setup`: this
  machine's setup, beside the machine records).
- A module that owns part schemas, or a part of one, declares what it
  registers in one shape, `REGISTERS = Registration(...)`
  (`femkit/projects/checking.py`). It fills it only with what it has, and
  leaves every other field empty. The registry reads each field, and never
  guesses whether a module declares it:

| field | holds |
|---|---|
| `schemas` | each part schema it owns, by the key a layout names it by ([`projects.md`](projects.md) § 4), and its model |
| `checks` | the key of each schema it checks, and its check. The schema may be another module's, as the materials package checks a component's assignment ([`projects.md`](projects.md) § 6) |
| `keys` | the key of each schema beside which a declaration states keys, and what states them ([`web.md`](web.md) § 8.3): a physics' formulation, a step's kind, a material's properties |
| `packages` | what gives the conda packages that the projects under the projects root declare for their scripts ([`envs.md`](envs.md) § 3.6). It is the project file's module's, and one module's alone |

Adding such a module adds a line to `PARTS`.

The command groups are one table of data, `femkit/data/groups.toml`. It is a
type of shipped definition that the catalogue loads
(`catalogue.groups(ctx)`; [`definitions.md`](definitions.md) § 2.1). It
holds each group by its name, in the order of work. A group's name is the
first word of its commands, and `""` holds femkit's own commands (`doctor`)
and the help of `femkit` itself. Each group has its title, its one sentence
as `femkit --help` lists it, the chapter of the manual that explains it, and
the icon and accent token the page bands it apart by. The command line reads
its sentence and its chapter. The page reads its title, icon and accent, in
its order ([`web.md`](web.md) § 8.1). An operation's group is its name's
prefix, by one function beside the table's model,
`definitions.groups.group_name`, which every reader of a group uses.
`schema check` holds the table to the operations one to one: a group
no operation has, or an operation of no group, is refused at its key.

`operations()` is femkit's start. The command line and the web server call
it before anything else. Besides collecting the operations, it hands each
lower layer what lies above it, so no lower layer imports a package above
it:

- **The parts.** It registers every part schema with the door
  (`femkit/projects/schemas.py`), so a lower layer reads a schema it never
  imports ([`projects.md`](projects.md) § 6). It registers every part's
  check and keys with the check frame (`femkit/projects/checking.py`). Each
  is handed the whole by its `provide`, which refuses, as a defect, one key
  with two models, and a check of a schema no name registered.
- **The choices.** For each declaration a request field may name its values
  from, it registers what gives its names now (`schema.provide`). The names
  are read only when a help or a refusal is built (`schema.choices`). Each
  giver takes the context it is asked under, so its names are that
  context's definitions' ([`definitions.md`](definitions.md) § 2.2). The
  givers are the `importers`, the `environments`, the `templates` and the
  `engines`, each by the catalogue's loader.
- **The packages.** It hands the envs domain what gives the packages the
  projects under the projects root declare, by `envs.state.provide`
  ([`envs.md`](envs.md) § 3.6). That is the `packages` of the
  one module of `PARTS` that registers it; two such modules, or none, is a
  defect.
- **The run layer's answers.** The design layer imports nothing of the
  run layer ([`framework.md`](framework.md) § 7.1). Where a design package
  must say a run fact, the registry hands it the run layer's answer, in one
  call, `_bind_run_layer`, made at femkit's start:
  - the projects domain is handed, by `projects.state.provide`, whether a
    job runs in a folder, the addresses of the jobs launched from this
    machine under it, and those addresses a move carries
    (`jobs.folder.for_projects`; [`projects.md`](projects.md) § 7);
  - the check frame is handed, by `projects.checking.provide_scripts`,
    where the run layer's table runs a script of the person's: for each
    part kind a stage kind brings, where its script runs and the modules it
    may import there; the environments that take a project's packages; and
    where a project's `definitions.py` runs (`jobs.writing.for_checks`;
    [`models.md`](models.md) §§ 2, 3, 5.2; [`jobs.md`](jobs.md) § 1.3).

  These two are all it hands. A run's record of what it took is named in an
  observe stage's command by a placeholder, `{shared}`, which folder writing
  fills ([`workflow.md`](workflow.md) § 2.1), and is handed to no package.

  No job's next step is handed down: prep writes each job's next line into
  its folder ([`jobs.md`](jobs.md) § 1.2). The step a machine's setup ends
  with, `project demos`, is named in `jobs/setup.py`, which imports the
  projects domain's requests, below it ([`envs.md`](envs.md) § 7.3).
- **A registration is by name, and the same name registered again replaces
  what it registered.** `register_parts` is the call femkit's start makes
  for each module of `PARTS`, by the module's name. A test makes the same
  call for a part kind or a check of its own, under a name of its own,
  within its process ([`testing.md`](testing.md) § 2.1). No lower layer
  keeps a registration of its own. The door and the check frame are each
  handed the whole, every name's together. Nothing takes one back but the same call
  with nothing in it.
- **`schema check` and `schema docs`.** They (`femkit/reference.py`)
  read every operation, those the page offers, every part schema and the
  module that binds each state machine. The registry imports that module
  for its operations, and hands it these, by `reference.provide`, in one
  call, `_bind_reference`, made at femkit's start. So the module imports
  nothing of the registry ([`framework.md`](framework.md) § 1). In the
  same call, the registry hands the operation `schema docs` to the
  operations that run its plan within their own (§ 2). It does so by one
  slot beside its verb, in `definitions/requests.py`, which `env
  bootstrap` (`jobs/setup.py`) and the page's operations
  (`server/build.py`) read. So none of them imports `reference.py`, which
  lies above them.
- **The server.** It hands the server what it loads before it starts
  (`femkit/server/startup.py`): the project layout, then the page's
  declaration, against the operations it collected ([`web.md`](web.md)
  §§ 4, 8.1). So `serve start` refuses one that does not load, with no
  import above its domain.
- **What it refuses.** It refuses, as a defect, an operation declared
  twice. It also refuses a `Verb` declared over one of femkit's request
  models that names no registered operation, names another operation's
  request, or names no chapter of the manual. So a renamed verb, or a next
  step written with the wrong request, fails at start, wherever the step is
  made. A test's own operations, over models of its own, are the test's.
- **The verbs and the bindings.** It hands the vocabulary every registered
  operation's verb, by `register_verbs` for each module of `DOMAINS`,
  through the one `actions.provide`. That is the one set a verb is looked up
  in by its name (`actions.verb`): for an action's line and effect, an
  action read back from a file as one just made, a state table's action as
  its next step is built, and a step a module makes of an operation
  declared in a module that imports it, as `config/settings.py` makes
  `config init`'s and `config set`'s, whose requests `config/requests.py`
  builds from its keys ([`framework.md`](framework.md) § 1.1, rule 2). It hands the state machines
  every binding the modules of `MACHINES` declare (`states.provide`). That
  is the one set `schema check` loads every table bound to, one to one
  ([`core.md`](core.md) § 7). A test's own bindings are declared beside its
  own tables, never among femkit's. A lookup of either before femkit's start
  is a defect, never an answer from whatever happens to be imported. A test
  hands verbs of its own by `register_verbs`, under a name of its own.
