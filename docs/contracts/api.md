# API — operations, the registry, and the surfaces over them

**Role:** contract
**Status:** current; what is not built yet is marked so
**Authority:** what an operation is and how it is declared
(`femkit/core/operations.py`), the operation registry (`femkit/registry.py`,
with `femkit/reference.py` beside it),
and the command line over it (`femkit/cli/`); the web surface over it is
[`web.md`](web.md)'s

## The short version

| rule | § |
|---|---|
| Everything femkit does for a person is an **operation**, declared once: name, request model, result model, its effect — whether it reads, changes or removes — its lock subject | 2 |
| A changing operation is **plan, then apply**; the plan is printable, is what `--dry-run` shows, and is what the person consents to | 3 |
| The command line and the web are **generic adapters**: every command and route is derived from the declarations; neither holds a decision or a per-operation branch | 4; [`web.md`](web.md) |
| Request fields become options and arguments; the field's description is the help | 4.1 |
| One result model gives the text a person reads, the JSON a program reads, and the exit code | 2.3, 4.3 |
| An operation reaches files, processes and configuration only through its **`Context`** | 2.4 |
| Adding a verb is one declared operation; no surface file changes | 6 |

## 1. Why one layer

Every way to drive femkit — a terminal, a script with `--json`, the web page,
a test — calls the same operation with the same request model and gets the same
result model. Behaviour cannot drift between surfaces because there is only one
copy of it. A test drives an operation directly; a surface test checks only
the generic adapter, once.

## 2. Declaring an operation

An operation lives in its domain package, in its operations module
(`femkit/envs/operations.py`, `femkit/config/operations.py`, …; § 6 says when a
domain has a second); `schema check|docs` live in `femkit/reference.py`,
because they read every domain ([`framework.md`](framework.md) § 1).

### 2.1 A read-only operation

```python
class ListRequest(Model):
    """No inputs."""

class EnvRow(Model):
    name: str = Field(description="environment name")
    state: str = Field(description="observed state (envs.md § 3.2)")

class ListResult(Result):
    rows: list[EnvRow]
    @property
    def report(self) -> Report:
        return Report(blocks=[Table.of(EnvRow, [r.model_dump() for r in self.rows], "name", "state")])

ENV_LIST = Verb("env.list", ListRequest, on_machine=True, effect="reads")       # beside the request: femkit/envs/requests.py

@operation(ENV_LIST, result=ListResult)
def env_list(req: ListRequest, ctx: Context) -> ListResult:
    """Every environment with its definition, state and GPU qualification."""
```

### 2.2 A changing operation

```python
@operation(ENV_INSTALL, result=InstallOutcome,     # a changing operation: its verb's effect is `changes`
           subject=lambda req: [f"env-{n}" for n in req.names])
class EnvInstall:
    """Install environments from their definitions (envs.md § 4)."""

    def plan(self, req: InstallRequest, ctx: Context) -> Plan: ...
    def apply(self, plan: Plan, ctx: Context, observer: Observer) -> InstallOutcome: ...
```

| declaration part | meaning |
|---|---|
| verb | a `Verb` (`core/view.py`): the name and the request model, declared once beside the request; the declaration and every next step that names the operation read it; a withdrawn operation's name is kept nowhere (conventions § 2); and whether the operation acts on the machine it runs on — this machine's environments, settings, records, jobs or servers — so a step of it for another machine carries that machine ([`web.md`](web.md) § 7.2); a test holds every operation to its declaration; and its `effect` — `reads`, `changes` or `removes` — the one statement of whether it changes anything, which each `Action` of it carries: the command line asks consent and the page confirms before applying one that is not `reads` ([`web.md`](web.md) § 7.2) |
| name | `group.verb` (`env.install`), or one word for a top-level verb (`doctor`). It is the command `femkit env install` and the route `/api/env/install` |
| request | a `Model`; its fields are every input the operation takes; a `bool` field defaults to `False`, or the declaration is refused (§ 4.1) |
| `result` | a `Result` subclass (§ 2.3) |
| its effect | read from its verb, never stated again — `reads`: one function `(req, ctx) -> result`, which writes nothing but what any reader of a run writes through the run door — a job's word, and an ended job's address removed ([`core.md`](core.md) § 5; [`jobs.md`](jobs.md) §§ 5.1, 5.4); `changes` or `removes`: a class with `plan` and `apply` (§ 3) |
| `subject` | for a changing operation: the lock subjects it holds while applying (core.md § 5), from the request; or `"plan"` when they depend on what the plan observes — the plan names them (`serve start`: a login node listens on a socket unless asked otherwise, [`web.md`](web.md) § 4) |
| `surfaces` | where it is offered: the command line and the page, by default; or the command line alone, for an operation that would stop or hold the server the page talks to — `serve start`, `foreground`, `restart`, `stop` — a next step naming one drawn on the page as its command line to copy; or the page alone, for an operation whose request is a text a person typed in the page — `project save` ([`projects.md`](projects.md) § 7), whose command-line form would be an option carrying a file's content (§ 4) — or an upload the person sends from the page, `project upload`, where on the command line the person copies a file into the project themselves. The registry decides each surface's set once (`registry.offered`): the command line's commands, the page's routes and the page declaration's check. A next step naming an operation of the page alone is written by the command line as where it is in the page, never as a command (not built yet, plan § 4, G) |
| docstring | the command's help and the route's description |

The name is unique: a second `Verb` of one name with another request is
refused where it is made, and the registry refuses a duplicate operation at
start (§ 6).

### 2.3 Results

```python
class Result(Model):
    issues: list[Issue] = []
    def ok(self) -> bool                  # default: no issue of severity "error"
    report: Report                        # a property: what a person reads, as data (web.md § 7.7); required —
                                          # a computed field of the result's schema, so its JSON carries it

class Outcome(Result):                    # the result of apply
    plan: Plan
    status: Literal["done", "failed", "planned"]    # `planned`: the outcome a plan foresees, nothing written
    log: str | None                       # the operation directory (core.md § 6); empty when each row names its own
    def ok(self) -> bool                  # status == "done" and no error issue
```

- `report` builds only from fields of the model; it decides nothing. The
  command line writes it as text, the page draws it; the report is part of the
  result's JSON.
- A result field carries a description like a request field; the JSON a
  program reads is `model_dump(mode="json")`, nothing else.
- An operation whose answer is a verdict (`doctor`: ready or not) overrides
  `ok()`; the exit code follows it (§ 4.3).
- **An upload in, a file out — one shape each, every surface serving it**
  (not built yet, plan § 4, F):
  - **An upload**: a request field declared `upload`
    (`json_schema_extra={"upload": true}`, [`core.md`](core.md) § 2) — the
    one name, apart from the `file` a `ref` names and from a file the person
    writes. At plan it holds the file's description alone — its name, its
    size and its SHA-256 — so the plan is made, and shown, before a byte is
    sent; at apply it holds the same, and the surface hands the apply the
    body as a stream beside the request, never in its JSON: the page streams
    the file as the apply's body ([`web.md`](web.md) § 1), and the apply
    writes it through `persist.write_stream`, taken in only where its size
    and SHA-256 are the plan's — `project upload`
    ([`projects.md`](projects.md) § 7).
  - **A file out**: an outcome that names a file femkit wrote in its own
    operation folder for the person to take away (`FileOutcome`: its path,
    its name, its exact size, and, served by the web adapter, a one-time
    download address) — `project archive`. The command line copies it to
    the request's `to`, required and never over a file already there; the
    page downloads it through the address ([`web.md`](web.md) §§ 1, 5) —
    each read through `persist`'s streaming read, never held whole. Its JSON
    form, `--json`'s and the apply route's last line alike, is the outcome
    as any: its path, name and size among its fields, and, from the web
    adapter, its address.

  No route of its own serves either: each is an operation, planned and
  applied as any.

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
                                                    # once; a fresh context holds nothing to release
    @classmethod
    def from_process(cls, definitions: Path | None = None) -> "Context"
                                                    # the one way a context is made: the
                                                    # environment, the clock, and the shipped
                                                    # definitions — or a test's own folder
```

- The surface makes one `Context` per invocation and passes it to the
  operation. femkit's home and its folders come from `core.dirs`, which reads
  `FEMKIT_HOME` from the process environment on every call (core.md § 3), so
  a test gives femkit a home of its own there, as every run apart from the
  person's does ([`testing.md`](testing.md) § 2.1).
- **The definitions are the context's.** `from_process` fills
  `definitions` with femkit's shipped folder, `dirs.definitions()`, for every
  surface — the command line, the page's server, a job's own femkit — and
  nothing else fills it: no variable, setting or option. Every operation
  reads its definitions under `ctx.definitions` alone, through the one loader
  ([`definitions.md`](definitions.md) § 2.2); a test makes its context by the
  same function with a folder of its own
  ([ADR 0028](../decisions/0028-one-root-demos-no-test-switches.md) decision
  3; [`testing.md`](testing.md) § 2.1). A
  context's `fresh()` keeps its folder. Not built yet (plan § 4, F). `ctx.env` is that environment read once, for what an
  operation reads or passes on itself: the manager variable, a check's
  environment.
- Domain data is loaded through `ctx.cached` by the domain's own loader —
  `definitions.catalogue.load(ctx)`, `config.settings.load(ctx)` — so a file
  is read once per invocation and a `DefinitionError` surfaces before any step.
- The context carries no domain types; the core stays free of domains.

## 3. Plan, then apply

```python
class Step(Model):
    id: str                                # stable within the plan, e.g. "build:netgen"
    describe: str                          # one line for a person
    argv: tuple[str, ...] | None = None    # the command it runs, when it runs one: apply runs this command,
                                           # a descriptor known only then shown as `<its name>`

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
                                           # `outcome(plan, ctx)` — status `planned`, never saying a thing
                                           # is done — the page's Preview (web.md § 7.7); an operation
                                           # whose outcome is not known before it runs declares none, and
                                           # its steps are its preview
    def text(self) -> str
    def digest(self) -> str                # SHA-256 of its canonical JSON, the report left out: what an
                                           # apply must match is the request, the basis and the steps
```

1. `plan(req, ctx)` observes state and reads definitions. It writes nothing
   but what any reader of a run writes through the run door (§ 2, `changes`),
   starts nothing but read-only probes, and runs nothing but two declared
   pure computations: a project's definitions, run in `model_prep` in its
   own process with a time limit, writing nothing but femkit's cache, where
   its result is kept by the SHA-256s it rests on so a second plan reads it
   there ([`models.md`](models.md) § 3;
   [ADR 0022](../decisions/0022-one-prep-step.md)); and each engine's input
   writer, called in femkit's own process — standard-library code of its
   engine's package, handed a case's facts and returning the form of its
   input, reading and writing no file — with femkit's renderer of that form
   and its check of the text against the list of lines it rendered, so the
   plan holds the solver's input it would write, byte for byte, and its
   preview shows it ([`models.md`](models.md) § 9.1;
   [ADR 0027](../decisions/0027-the-translation.md) decision 4). Neither is
   ever run by `observe`. The plan lists every step with its command
   line. A state that does not allow the action raises `Refused` here
   (core.md § 7, `require`). An operation whose plan rests on facts declares
   `observe(req, ctx)`, the one place they are read: the runner calls it
   before `plan` and keeps what it returns as `plan.basis`. What it reads under
   the runner's locks reads as it would under none: a process's own hold is no
   other's (core.md § 5).
   The plan names every subject it changes or uses — a build that uses an
   environment holds that environment shared.
2. The surface shows the plan and obtains consent (§ 4.2, [`web.md`](web.md) § 9.1).
3. The runner takes the subjects' locks — `subjects` alone, `shared` shared
   (core.md § 5) — observes again and refuses with `PlanStale`, offering the
   same request planned again, when the facts differ from `plan.basis`; no step
   has run. Then it calls `apply(plan, ctx, observer)`, which runs the steps,
   writing the event log (core.md § 6) and reporting each step to the observer.
   An apply that waits once its writes are done — a launch waited on — ends
   its hold first, by `ctx.release()`, after which it writes nothing but what
   a reader of a run writes ([`jobs.md`](jobs.md) § 5).
   An apply inside another's (`env bootstrap`'s installs) shares its recording:
   each step is recorded once. The first step
   that does not finish stops the run — unless the steps do not depend on one
   another (`env bootstrap`'s installs, envs.md § 6.2): then every step runs,
   and the run fails if any did.

```python
class Observer(Protocol):
    def operation_start(self, plan: Plan, where: Path) -> None   # where: the operation directory
    def step_start(self, step: Step, index: int, total: int) -> None
    def step_log(self, log: Path) -> None   # the running step writes its log here, as it runs
    def step_end(self, step: Step, outcome: str, log: Path | None) -> None
    def note(self, text: str) -> None
    def operation_end(self, plan: Plan, status: str) -> None
```

An empty plan asks no consent and is still applied: it changes nothing, writes
an event log of no steps, and returns the operation's outcome. A changing
command therefore always answers with its outcome type — `config init` with
nothing to add still reports every key it kept.

### 3.1 Questions

Some values only the person can give, and install time is when they are there:
the activation preamble, where environments go.
A plan names each such request field it lacks in `asks`:

```python
class Ask(Model):
    key: str                     # the request field the answer fills
    question: str                # one line
    context: tuple[str, ...]     # what the person should see beside it
```

The CLI asks them on a terminal, before consent, and plans again with the
answers; a list field takes a line per item, ended by an empty line. An empty
answer is no answer, and the plan stands as it was. An answer is checked as it is
given: one holding characters that are not text — an arrow or erase key the
terminal passed through — or one the request model refuses is said, with the
characters shown, and the question is asked again, so one keystroke never ends
the command. Nothing is asked under
`--yes` or `--dry-run`, or without a terminal. A program reads `asks` in the
`--dry-run --json` plan and sends the fields itself. No domain module reads a
terminal.

## 4. The command line — `femkit/cli/`

One click group per name prefix, one command per operation, built at start
from the registry. The CLI package holds the adapter and nothing
operation-specific. Each group is declared in the registry with its one
sentence and the manual's chapter that explains it; a command's help ends
with that chapter, `(manual: <chapter>)` ([`core.md`](core.md) § 2). A
command or argument the person leaves out, or a value not among its choices,
is said as the person types it — `--as`, `STUDY` — with what it takes or the
choices, and the next step, as every refusal is.

**A flag is one of femkit's own options, never a calculation's value** (the
person, 2026-11-25). A request field chooses how femkit acts — which machine
record, whether to wait, whether to only show, what to display, a setting of
femkit's own at install, whether an install takes an environment's developer
tools (`--with-dev-tools`, [`envs.md`](envs.md) § 4.1), which party solves,
which earlier run a launch reads (`job launch --from`, [`jobs.md`](jobs.md)
§ 2) — and is generic and justified where it is declared. What a
calculation is — its resources, a recipe's
description of its mesh, a definition — is stated in the person's files and scripts,
never set, overridden or tuned by an option, so no command writes into them
behind the person's own editing. One option chooses which party solves,
the person's own decision (2026-11-27): `--engine`, the engine that solves a
study, which no file names — a choice of party, switched at any time, never
a value of the calculation, which every engine solves the same
([`workflow.md`](workflow.md) § 7;
[ADR 0025](../decisions/0025-one-engine-per-study-observables-after.md)
decision 1) — one request field, `models.requests.engine`, taken by every
command that names who solves, as every command naming a machine record
takes `jobs.requests.target`, each command declaring with that field
whether it is required or two of it — no command reading its absence as no
engine chosen ([`models.md`](models.md) § 11.1;
[ADR 0027](../decisions/0027-the-translation.md) decision 14).

### 4.1 From request fields to options

| request field | command line |
|---|---|
| `json_schema_extra={"cli": "argument"}` | a positional argument; a `list[...]` field takes one or more |
| `json_schema_extra={"cli": "--from"}` | an option spelt so, where the field's name cannot be the word — `project new`'s `source` is `--from` |
| `bool`, default `False` | a flag `--name`; a `bool` field with another default cannot be written as a flag, and is refused when the operation is declared |
| any other field | an option `--name VALUE`; a `list[...]` field repeats |
| a field with no default | required |

- Underscores become dashes (`cuda_architectures` → `--cuda-architectures`).
- A value is validated by the request model alone: the adapter passes the
  words as they are typed, with no type or presence check of its own, so a
  missing argument and a word that is no number are the request's problems
  like any other — one refusal for both surfaces (`Operation.request_from`,
  built by `operations.refused`): each field as the person writes it
  (`commandline.written`: `STUDY`, `--as NAME`), its help or its choices, the
  request offered again with the fields given right kept — never pydantic's
  words; exit 2, and the refusal's JSON under `--json`.
- Help is the operation's docstring and each field's help
  ([`core.md`](core.md) § 2) — a field whose values are declared data names
  them as they are declared now (`json_schema_extra={"choices": "importers"}`:
  the importers, the environments, the templates), read when the help is
  shown, never at import; an argument's help, which a positional argument
  cannot carry, is listed under the command's help; and the last line is its
  group's manual chapter, `(manual: <chapter>)`.
- **One mapping, both ways.** This table is `core/commandline.py`: the command
  line parses a command by it, and an `Action` ([`web.md`](web.md) § 7.2) is
  written as the command a person types by it — so a refusal's or a finding's
  next step, wherever it is made, is the command this adapter would accept.

### 4.2 Options every command has

| option | on | meaning |
|---|---|---|
| `--json` | all | print exactly one JSON document on stdout: the result (for a changing operation, its outcome, even when there was nothing to do), or for `--dry-run` the plan, or for a refusal `{"refused": …, "code": …, "subject": …, "message": …, "next": […], "issues": […]}`, or for a defect `{"defect": …, "message": …, "log": …}` (core.md § 9) — the traceback goes to stderr |
| `--dry-run` | changing | print the plan and stop; never asks, writes nothing but what any reader of a run writes through the run door (§ 2), and starts nothing but the plan's read-only probes and runs nothing but its declared pure computations (§ 3) |
| `--yes`, `-y` | changing | consent given in advance |

Consent: with a non-empty plan and no `--yes`, the CLI first asks the plan's
questions (§ 3.1), then prints the plan and asks on a terminal; without a
terminal it refuses (`ConsentDeclined`). Progress goes
to stderr through a terminal observer, so stdout holds only the result.

### 4.3 Exit codes

| code | when |
|---|---|
| 0 | the result's `ok()` is true (including "nothing to do") |
| 1 | the operation ran and `ok()` is false, or an exception that is not a `Refusal` (a defect) — reported with its log path |
| 2 | a `Refusal`: bad usage, a declared file that does not load, a state that does not allow the action, a held lock, consent declined, a stale plan — reported with its `next` commands |

### 4.4 The text a person reads

Built from `core/text.py`, so every command reads alike:

- **The first line is tagged** `[group verb]` — `[config init] …` — and says
  the outcome in a few words; the details follow, indented.
- **Values are shown as typed**, never as Python or JSON: a path as a path, a
  command line as a command line (`mpirun -np {ranks}`), a list space-joined,
  `unset` and `none` in words.
- **Rows are aligned columns**; a note about a row follows it after `#`.
- **A finding** is one line marked `x` (error), `!` (warning) or `-` (info);
  indented under it, where the person opens it — `<file>: <key>` — then the
  one value that would be right, `right: <value>`, or the values that would,
  `one of: <a>, <b>`, each as the file writes it ([`core.md`](core.md) § 10),
  then the commands that resolve it.
- **What to do next** is `next -- <sentence>:` and the commands, one a line,
  indented, prose after `#`. A printed command is one a person can paste:
  `femkit …`, the launcher the install script links from `~/.local/bin` —
  or the folder its `--bin` named — on the path of any shell that has that
  folder on it, and of one where the
  control environment is activated ([`envs.md`](envs.md) § 7); femkit itself
  is never installed.
  Contracts write commands the same way, or leave out the leading `femkit`
  (`env install NAME`) where the context makes it plain.
- **A refusal** is `[group verb] refused: <reason>` and `next -- instead:`
  with the commands its state allows.
- **Progress** goes to stderr. An operation
  with steps first says, as `[group verb]`, how many and where its logs are
  (the log folder names what it acts on); each step is numbered
  (`[ 3/16] configure netgen`) and ends with its outcome and the time it took
  (one line only, for a step done at once); a step that did not finish shows
  its log's path and last lines. An operation run inside another's step
  (`env bootstrap`'s installs, `env install`'s validate) is indented under
  that step. On a terminal, a running step whose log the observer was told
  of shows one line under it, rewritten in place about once a second: the
  time it has run and its log's last line, cut to the terminal's width. The
  line is erased before anything else is printed and when the step ends, so
  it takes no room; output that is not a terminal never gets it. Paths under the
  home directory are written from `~` — in every message, finding, table and
  setting's value a person reads; `--json` keeps the full path. A count names
  its noun in English's plural (`1 study`, `2 studies`), by the one helper,
  `text.count`. With `--yes` the plan is printed first,
  its steps only; its findings come with the outcome — carried there by the
  runner, once, for every operation, never copied by each apply; `--dry-run
  --json` and the page's `/plan` answer one shape, `PlanAnswer`.

`--json` is for programs: the model as JSON, indented.

## 5. The web application

Its routes, `serve`, and the page are [`web.md`](web.md)'s.

## 6. The registry — `femkit/registry.py`

```python
DOMAINS = ("femkit.config.operations", "femkit.envs.operations", ...)
PARTS: tuple[str, ...] = ("femkit.models.project", "femkit.materials.material", ...)
                                             # the modules that own part schemas, each declaring REGISTERS
def operations() -> dict[str, Operation]     # imports DOMAINS and PARTS when called, never at import
def registrations() -> list[tuple[str, Registration]]   # what each module of PARTS registers, in their order
def part_schemas() -> dict[str, type[Model]] # each part schema PARTS declare, by the key a layout names it
                                             # by, each registered with the door
def part_checks() -> dict[str, tuple[Check, ...]]   # each check PARTS declare, by the key of the schema it
                                             # checks, each registered with the check frame
```

The one list of where operations live, and the one list of where part schemas
live. Adding a verb to an existing domain changes only that domain's
operations module; adding a domain, or a second module to a domain whose
operations serve another subject (`jobs.setup`: this machine's setup, beside
the machine records), adds one line here. A module owning part schemas, or a
part of one, declares what it registers in one shape,
`REGISTERS = Registration(...)` (`femkit/projects/checking.py`), which it
fills only with what it has, every other field left empty — the registry
reads each field, never guessing whether a module declares it:

| field | holds |
|---|---|
| `schemas` | each part schema it owns, by the key a layout names it by ([`projects.md`](projects.md) § 4), and its model |
| `checks` | the key of each schema it checks, and its check — possibly another module's schema, as the materials package checks a component's assignment ([`projects.md`](projects.md) § 6) |
| `keys` | the key of each schema beside which a declaration states keys, and what states them ([`web.md`](web.md) § 8.3) — a physics' formulation, a step's kind, a material's properties |
| `packages` | what gives the conda packages the projects under the projects root declare for their scripts ([`definitions.md`](definitions.md) § 4.7) — the project file's module's, one module's alone |

Adding such a module adds a line to `PARTS`.

`GROUPS` declares each command group, by its name, with its one sentence and
its manual chapter (`Group(sentence, manual)`); the group `""` holds femkit's
own commands (`doctor`) and the help of `femkit` itself.

`operations()` is femkit's start — the command line and the web server call it
before anything else — and, besides collecting the operations, it hands each
lower layer what lies above it, so no lower layer imports a package above it:

- it registers every part schema with the door
  (`femkit/projects/schemas.py`), so a lower layer reads a schema it never
  imports ([`projects.md`](projects.md) § 6), and every part's check and
  keys with the check frame (`femkit/projects/checking.py`), refusing, as a
  defect, a check of a schema no module of `PARTS` declares;
- it registers, for each declaration a request field may name its values
  from, what gives its names now (`schema.provide`), read only when a help or
  a refusal is built (`schema.choices`), each giver taking the context it is
  asked under, so its names are that context's definitions'
  ([`definitions.md`](definitions.md) § 2.2; not built yet, plan § 4, F): the `importers`, the
  `environments`, the `templates` and the `engines`, each by
  the catalogue's loader;
- it hands the envs domain what gives the packages the projects under the
  projects root declare — the `packages` of the one module of `PARTS` that
  registers it, two or none a defect — by `envs.state.provide`
  ([`definitions.md`](definitions.md) § 4.7);
- it hands the jobs domain each maker's next steps — each module of
  `DOMAINS` whose operation writes launch folders lists its makers in
  `MAKERS`, each a `jobs.makers.MakerSteps`, the operation a launch folder's
  `maker.json` names and its one function of next steps: `study prep`'s,
  the workflow's, and, with T, `formulation verify`'s, the results
  domain's — by `jobs.makers.provide`, keyed by that operation, so `job
  launch`, `job status` and a `done` launch folder end with them, a
  maker's refusal said, never taken for no steps, and the jobs domain
  imports no maker and no module writes a global of its own at import
  ([`jobs.md`](jobs.md) § 1.1); by the same hand-down, the step a machine's
  setup ends with, which the `projects` domain declares beside its makers —
  `project demos` — so `env bootstrap`, in `jobs`, ends with it importing
  nothing above it ([`envs.md`](envs.md) § 6.2; not built yet, plan § 4, F);
  and the registry's public registration of a part kind and of a maker is
  the call a test makes for one of its own, within its process
  ([`testing.md`](testing.md) § 2.1);
- it hands the server what it loads before it starts (`femkit/server/startup.py`)
  — the project layout, then the page's declaration against the operations it
  collected
  ([`web.md`](web.md) §§ 4, 8.1) — so `serve start` refuses one that does not
  load with no import above its domain;
- it refuses, as a defect, an operation declared twice, and a `Verb` declared
  over one of femkit's request models that names no registered operation or
  another operation's request: a renamed verb, or a next step written with the
  wrong request, fails at start, wherever the step is made. A test's own
  operations, over models of its own, are the test's.
