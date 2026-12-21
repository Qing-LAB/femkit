# Conventions — how work is done

**Role:** process
**Status:** current
**Authority:** the order every change follows, the design discipline, the rules
for code and configuration, and working practice;
[`../../PROJECT_CONTRACT.md`](../../PROJECT_CONTRACT.md) says which document wins

## The short version

| rule | § |
|---|---|
| Work starts at the architecture, then the framework and API, then the contract, and reaches the code last | 1 |
| A case solved by a private helper, a second file shape or a name check, where the framework could carry it, is not finished | 1 |
| What varies between engines, managers and schedulers is data under a schema, read by generic code | 2 |
| The web page is built framework first, from one vocabulary and one declaration, with one element for each need, driven by data and state machines, and nothing handcrafted or written twice | 2.1 |
| Every fact has one home and one reader; the core is the only way to write a file, start a process or take a lock | 2, 3 |
| The repository holds no user, machine or environment data | 4 |
| Environment changes, cluster submissions and history are the person's decisions | 6 |
| Work on disjoint files is split among helpers, each in its own worktree; the main line integrates and reviews; nothing edits a checkout a running check reads | 6 |
| What the person types, writes or sees is in the manual, changed in the same change, its examples run by the tests | 1 |
| Every text the person reads is short, plain and on topic, in the manual's words ([`docs/README.md`](../README.md) § 3.2) | 7 |

## 1. The order of work

Work starts at the highest level it touches and goes down. It never starts with
the code.

```mermaid
flowchart LR
    A["1 architecture<br/>which layer and package own it"] --> F["2 framework and API<br/>what already does it;<br/>the one data structure"]
    F --> C["3 contract<br/>the rule, written and agreed"]
    C --> T["4 code and tests<br/>tests from the contract,<br/>then the implementation"]
```

1. **Architecture.** Which layer and which package own this
   ([`framework.md`](../contracts/framework.md) § 1, § 2)? If no package owns
   the concern, it is added to `framework.md` § 2 first. Work in a directory,
   and a brief for it, starts from that directory's row in § 1's map: what it
   owns, its layer, and the sections to read first.
2. **Framework and API.** What already does this: a module of the core
   ([`core.md`](../contracts/core.md)), a declared operation
   ([`api.md`](../contracts/api.md)), a declared kind, the standard library, a
   declared dependency, the package manager's own command, the upstream
   project's own default? What is the one data structure that holds each new
   fact? An operation is declared once in its domain and every surface serves
   it.
3. **Contract.** The owning contract changes first, or an ADR is written when a
   settled choice changes. A design change is proposed and agreed before it is
   written.
4. **Code and tests.** Tests are written from the contract, and each is seen to
   fail with the rule it guards broken ([`testing.md`](../contracts/testing.md)
   § 3). The operation is implemented in its domain; surfaces reach it only
   through the registry.

A change that solves its own case with a private helper, a second file shape,
a test of a name or an unwritten convention, where the framework could carry
it, is not finished: the framework is extended first, and the case becomes one
use of it.

A change that crosses a public or persisted boundary then continues:

5. Run `femkit schema docs --yes`: it writes the install script's data,
   which git keeps, and the format pages and the page's generated inputs,
   which it does not ([`framework.md`](../contracts/framework.md) § 5).
   Update the manual ([`docs/manual/`](../manual/)): every chapter whose
   commands, files, messages or output moved, its examples run again
   ([`docs/README.md`](../README.md) § 3.1) — `python tools/manual.py` runs
   each chapter and writes what femkit printed back into it, to be read as a
   diff.
6. Run the unit's tests and every test that touches what moved; the full suite
   when a surface moves.
7. Review with fresh eyes, widening each pass: the unit against its
   contract, then its callers and readers, then the whole domain for
   duplicated facts and leftovers. Every finding is fixed in the contract
   and the code. Each pass reads the manual's chapters the change reaches
   against the behaviour.
   - **A milestone** ends with an independent review. Each reviewer is
     given one aspect, and the documents and the code, never the author's
     conclusions: the documents' rules and consistency; the fit with the
     framework; scientific soundness; security, for anything that serves
     requests or runs a person's code; and the person's workflow.
   - **The systematic review** is held at the milestones the plan marks
     (the plan's § 3; not every milestone — the person, 2026-11-29: "with
     reasonable pace"). It has one reviewer for each part of the system:
     - the page;
     - the configuration framework;
     - the workflow and the flowchart's design;
     - the translation layer;
     - the engine environments;
     - the jobs and their scheduling;
     - the documentation;
     - the manual.

     Each reads its part and everything it touches whole, never a diff or
     a patch, for the quality of the design and of the code. It looks for a
     contract and its implementation that disagree, an obsolete design
     still standing, redundant or duplicated code, code written by hand
     that belongs in the framework behind one API, a layer imported against
     its order or a framework dependency out of place, and two API shapes
     where one belongs.
   - **A review of the whole system** joins the milestone's review at its
     end, and runs before work that builds on existing code: every domain
     against its contract and the framework, for what a review of one milestone
     cannot see — a rule kept in one domain and broken in another, a fact
     held twice, residue.
   - Each finding is verified against the repository before it is fixed,
     or scheduled at the start of the step that first works on its code.
     The person agrees before work that depends on the milestone starts.
   - Before a branch merges into `main`: the whole basic tier, the field
     tier where the change reaches it, and a consistency review of every
     merged document; the person agrees.
8. Remove what landed from the plan.

A change is incomplete if it adds any of these without registering its owner
in the governing contract: a persisted file or schema, a configuration lookup,
an engine capability or approximation, a state, a public command or field, a
top-level directory, a scientific observable or unit convention.

## 2. Design discipline

**Find the one way first.** Before writing a helper, a reader, a builder or a
style, find its concern in [`framework.md`](../contracts/framework.md) § 5,
and the piece's recipe in § 6. A concern that is not there gains its one
mechanism in its owner — the core where every domain needs it — and its row
in § 5, in the same change; a second way beside an existing one is not
finished work.

- **Declarations, not branches.** Engines, environments, sources, builds,
  checks, manager kinds and scheduler kinds are data under a schema
  ([`definitions.md`](../contracts/definitions.md)). Generic code never
  compares an engine, manager, scheduler, platform or environment name to a
  literal; it reads a declared field or a registered ID. Adding an engine adds
  data and one small adapter, and nothing in the command line, planner, runner
  or doctor.
- **One fact, one home, one reader**
  ([`PROJECT_CONTRACT.md`](../../PROJECT_CONTRACT.md) § 1). A schema model is
  the only place a field, its default or its validation rule is defined: a new
  input is a request-model field, a new setting a `UserConfig` field, a new
  definition key a definition-model field. Command-line help, web forms,
  format pages and tests pick it up without edits. A fact held in a
  second place is one of the three kinds of copy
  [`framework.md`](../contracts/framework.md) § 5 allows, with its reason
  and its check, or it is a defect.
- **One operation, one service function.** A command is a thin adapter over
  its operation: parse, call, render. Human output by default, `--json` for
  machines, `--dry-run` for the plan without side effects
  ([`api.md`](../contracts/api.md) § 3, § 4).
- **Reuse before inventing.** The standard library (`tomllib`, `dataclasses`,
  `subprocess`, `fcntl`), declared dependencies, the package manager's own
  commands and each upstream project's own defaults (its build system, its
  CMake generator, its options) come first. No hand-rolled argument grammar,
  parser or registry where a library or an existing module does the job. A
  wheel that must be invented is built once, as shared infrastructure in the
  core, not for one caller.
- **Prefer, in order:** delete; move to one obvious home; add a parameter; add
  an abstraction, as a last resort.
- **No compatibility shims.** Before 1.0, a rename changes code, schema,
  documents, examples and tests in one change, and nothing keeps the old name
  alive. Before a released version, femkit carries no code, contract text or
  manual section for an earlier format or folder layout: a file that does not
  match today's schema is invalid, with the finding every invalid file gets.
- **Parallel by default.** A build enables its parallel variant (MPI, and
  ParMmg beside Mmg); a serial-only build states why.
- **Scientific correctness before convenience.** Physical intent reaches the
  solver input with nothing absorbed silently. How an engine takes each
  element is said. What it cannot take is not written, and the person is
  told why ([`design.md`](../design.md)). Clarity beats cleverness.
- **What is not measured keeps working.** femkit prepares what the person
  wrote and never refuses on an engine's behalf what no measurement shows the
  engine cannot do: a setting, a shape or an element no run has proven yet is
  said to be not measured, where the person reads it, and is prepared all the
  same; a refusal is kept for what was measured to fail. A refusal added where
  femkit worked before is a defect (the person, 2026-12-01: "you are neither
  elmer nor any other engine"). Whether and how an engine takes a component
  is the translation's to say, for its own engine, and the workflow takes
  what it says as that card's output or error; no layer above it judges,
  decides or refuses it ahead of it (the person, 2026-12-02).

### 2.1 The web page

The page ([`web.md`](../contracts/web.md) §§ 6–12) answers to five rules, on
the server that writes its documents as in the page itself. Each step of the
page's work is checked against them, and each ends with an independent,
holistic review against them:

1. **Framework first.** A need is met in the layer that owns it, for every view
   at once, and work starts at that layer — never with a patch to the one view
   that showed it.
2. **One interface for each element.** A button, a field, a help, an action, a
   finding, a table, a plan, a progress: each is one component with one
   interface, used by every view.
3. **One data structure for the UI.** What the page shows is a document the
   server writes in one vocabulary, and the page's own structure is one
   declaration; the page keeps no second description of either.
4. **Data and state machines drive behaviour.** The page's context and every
   action's run are state machines; what the page offers comes from the
   documents.
5. **Nothing handcrafted, nothing twice.** No field, kind, operation name,
   address, template or magic value is written in code — the server's or the
   page's; no logic, style or type exists twice; a type the server defines is
   generated, never retyped. The interface's words are data: the page's, the
   command line's own, and those of a state machine declared as data, each
   read from its file and checked at load. A sentence a check raises — a
   refusal, a finding — is written in code beside that check, from what the
   check holds; the page shows it as given and keeps no copy of its own (the
   person, 2026-12-02: "code has direct logic, while pages are interface").

Extensibility, logic and cleanness decide between two ways that both work: a
new field, kind, operation or workspace changes data or one view, never the
framework.

## 3. Rules for code

These hold for every change; a review checks each.

- **Layers.** Imports point down: surfaces → registry → domains → programs
  and readers → core, and inside each layer by its one order
  ([`framework.md`](../contracts/framework.md) §§ 1, 1.1). No module imports
  one above it, not even inside a function; a lower module uses a higher
  one's answer only through a slot it declares itself, which its caller
  fills or, at femkit's start, the registry. A piece lives at
  the lowest layer that owns its concern and is named for what it does,
  never after one of its users. A module is imported by its own name, one
  way in a file, never renamed. Importing a module never probes, reads user
  configuration, starts a process or writes a file.
- **Surfaces translate.** No module outside `femkit/cli/` imports click; none
  outside `femkit/web/` imports flask; no domain module prints or reads a
  terminal.
- **Through the core.** Files are written with `core.persist`, processes start
  through `core.process` — `run`, or its one `Child` block — locks come from `core.locks`, declared files load
  with `core.schema`. No second way exists. A program a run carries, which
  cannot import `core.persist`, holds to the same rule with the modules that
  travel beside it ([`framework.md`](../contracts/framework.md) § 1): it starts a
  process through its copy of `process.run`, and writes its documents through
  `documents.write`, a run's messages through `reporting.py`, a mesh through
  the library whose format it is.
- **Refuse, do not guess.** A missing choice or a disallowed state is a
  `Refusal` with `next` commands, never a default chosen silently — none
  where the request is refused as a whole, as when two of its options
  contradict each other, which only the person settles ([`core.md`](../contracts/core.md)
  § 9). What a
  machine record says, or does not say, follows
  [`framework.md`](../contracts/framework.md) § 4.
- **Environments through their manager.** A command femkit runs inside an
  environment — an install step, a check — goes through the manager's own
  mechanism, confined to the declared variables
  ([`envs.md`](../contracts/envs.md) § 5); a job enters it as its run script
  does, through the machine's preamble and the environment's activation
  ([`jobs.md`](../contracts/jobs.md) § 4). Code
  never sets `PATH` or `LD_LIBRARY_PATH` by hand, and never derives a prefix
  from where a program lives. femkit itself runs on the control environment's
  own `python`, isolated, with no activation; its web server's child enters
  the `web` environment by the person's activation, then runs its `python`,
  since the manager's `run` would close the socket it is handed
  ([`envs.md`](../contracts/envs.md) § 5.5; [`web.md`](../contracts/web.md)
  § 4).

## 4. Configuration and data

- The repository holds no user, machine or environment data: no home paths,
  host names, user names, GPU models, credentials or probe output
  ([`config.md`](../contracts/config.md) § 1).
- Machine records, user configuration, locks, caches and logs live in
  femkit's one home, `FEMKIT_HOME`, every folder derived from it; the
  environments are the package manager's
  ([`config.md`](../contracts/config.md) § 2).
- A test and a check by hand give femkit a home of its own by `FEMKIT_HOME`,
  the manual's tool a home folder of its own with `FEMKIT_HOME` unset, and a
  test definitions of its own through its context:
  another folder for the same code, never a variable or a branch of femkit's
  for a test ([`testing.md`](../contracts/testing.md) § 2.1).
- Scopes never merge: a person's preference, a probed machine fact and a
  project's intent each have their own file, and a reader reports the one file
  it used. A probe writes facts, never preferences; nothing guesses the
  person's activation lines or a scheduler's facts.
- `projects/` and `work/` are the person's research data: never read as
  evidence or test input. A test builds its own fixture.

## 5. Tests

What earns a test is [`testing.md`](../contracts/testing.md) § 3; how the
suite runs, and each command that runs it, is § 4: only through the runner,
`python tools/testrun.py run basic` inside the control environment, the web
tier by `femkit web test`.

## 6. Working practice

- **Environment changes are agreed first.** Installing into or changing a
  managed environment, or editing a definition's packages or pins, is a
  deployment change: it is proposed and agreed before it is made.
- **A changed definition is solved whole before it is pushed.** After any
  change to a definition's packages or pins, every environment that includes
  it — each GPU environment too — is solved as a dry run with the manager kinds
  femkit drives; a pin proven on one environment can make another unsolvable
  (a CMake pin once made both GPU environments unsolvable through a profiler's
  `krb5` pin).
- **A note is a lead, not evidence.** An old note, a code comment or another
  project's record is checked by a measurement now before anything is argued
  from it; what is not measured is said to be not measured.
- **Tests keep the runner's discipline**
  ([`testing.md`](../contracts/testing.md) § 4, its one home; the person,
  2026-11-29: "make sure our test will always stay with this script rather
  than using handcrafted test code", "discipline the test process so we
  benefit from parallelism and good log practice"): every test session — a
  helper's check and a reviewer's reproduction among them — is the
  runner's, and what it cannot yet select is a change to the runner, agreed
  like any other, never a harness written beside it.
- **One cluster job per submission**, submitted deliberately, never a burst.
- **Facts are checked, not assumed.** A claim about an upstream project, a
  tool or a machine is checked against its source, its documentation or a
  measurement before code or a document relies on it.
- **Commits carry their author only**: no co-author lines and no tool
  signatures, in commit messages, code or documents.
- **Uncommitted work is never discarded to undo an experiment**: the file is
  copied aside first and copied back.
- **Published history is never rewritten.**
- **Parallel helpers.** Work on disjoint files is split among helpers, each
  on its own files in its own git worktree, briefed with its contract and its
  tests. The main line keeps what touches shared files or the one set of real
  environments, integrates each helper's result and reviews it against its
  contract. Long checks — the field tier, an environment's validation, a
  review — run in the background while other work goes on, and nothing edits
  a checkout a running check reads.

## 7. Checklist

Before a change lands:

- Did the work start at the architecture and the framework, not the code?
- Is this fact already owned elsewhere?
- Does every import point down its layer's order, none from inside a function
  upward, and is each new piece named for what it does, at the lowest layer
  that owns it? Is each module imported by its own name, one way in a file?
- Did it create a second spelling or a second reader?
- Is every default visible and stated by its owner?
- Does malformed or unsupported input fail before a costly solve?
- Is the run independently inspectable and reproducible?
- Are machine details absent from portable descriptions?
- Do the command line and the web call the same operation?
- Are earlier runs and raw solver output kept?
- Does each test check the contract rather than an incidental implementation,
  and did it fail with its rule broken?
- Does each document say what is true now, and the plan only what is not yet?
- Does the manual show what the person now types, writes and sees, in their
  words, and do its examples run?
- Is every text the person reads — a help, a line femkit prints, a refusal,
  a hint on the page, a template's comment — short, plain, on topic and true,
  in the glossary's words ([`docs/README.md`](../README.md) § 3.2)?
