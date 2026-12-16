# ADR 0036: a card is made from what it depends on, and nothing else

**Role:** ADR

**Status:** accepted (2026-12-03), the person's: each card made from its
essential dependencies and contents alone; no fingerprint coupling unrelated
parts; each part's fingerprint kept apart, by name; femkit's code kept out
of a card, each program with its own serial number beside it; one way to
compute a fingerprint. Built with checklist item 14h (2026-12-04), but
for an observe card's document, which still holds its runner's time limit
from `programs.toml` (plan § 4, checklist item 14b). Its
step review set decision 3 and its consequence for older folders by
conventions § 2, which keeps no code for an earlier format: the record's
shape number is part of a card's ID, and a folder of an older shape is
warned of as any record that does not read. The person, 2026-12-04, set
where decision 4's serials lie: with the copies, in the folder's
`prepared.json`, written at every prepare, and in each run's copy of it;
asked to "think logically when and where the fingerprint is
updated/checked at different steps in the workflow"; and kept a femkit
update to that record and `case show`'s mark, the person preparing again
when they choose. Decision 1's "where it runs, the environment by its name
and the machine" is amended by
[ADR 0037](0037-what-a-case-is-kept-apart-from-how-it-runs.md)
(2026-12-04, the person's, decisions 1, 7 and 8): the environment and the
machine leave a stage's record, and so do process counts, threads and GPUs.
The machine is named by the run folder's path instead,
`runs/<study>/<machine>/`, and a machine, once set, never changes. So a
second machine is still a second run folder, and its alternative "leaving
the machine out too, so that a card finished on one machine serves
another" stays refused. Decision 4 is withdrawn by the person, 2026-12-16:
"data and code are supposed to be separate and there is no one … reason
you … pin source code byte for byte"; "data is protected/validated by
fingerprint because the data is facts, config file format is versioned
such that when we have compatibility/extension/upgrade we know how to
document and translate/convert, script/source code are versioned such that
development can keep track". femkit's code is versioned by git alone.
No entry of `programs.toml` carries a version, a card's folder records
none, `case show` prints no case's line and no mark, and an environment's
check fingerprint holds no file of femkit's
([`envs.md`](../contracts/envs.md) § 6.1); what decisions 2 and 5, the
departures and the consequences say of serials, and the serial this ADR
gave each program in amending ADR 0035 decision 12, go with it. A finished
stage whose folder prep refreshed to newer code still reads `refreshed`,
from its zip's SHA-256 in `prepared.json`
([`jobs.md`](../contracts/jobs.md) § 5.5). It amends:

- [ADR 0021](0021-definitions.md) decision 6, by the person's
  "kept values recompute only when definitions change" (2026-12-04): a
  study's kept values rest on its definitions alone; `model_prep`'s
  install fingerprint is their provenance, never compared;
- [ADR 0016](0016-every-step-runs-from-a-run-folder.md) decision 3: what a
  step is made from holds no install fingerprint, so a rebuilt environment
  makes it anew no longer. By
  [ADR 0037](0037-what-a-case-is-kept-apart-from-how-it-runs.md) decision
  7, the machine names the run folder instead;
- [ADR 0025](0025-one-engine-per-study-observables-after.md), its stored
  outputs: an observe stage's identity holds neither its environment's
  install fingerprint nor a project's packages;
- [ADR 0027](0027-the-translation.md) decision 10: `stage.json` holds no
  install fingerprint, and a request no `prepared_for`;
- [ADR 0035](0035-an-engine-script-is-a-library-and-tables.md) decision 12:
  each program carries its own serial number, in place of one stamp for an
  engine's whole package, and a solve is not made from its programs.

**Authority:** the reasons only. [`workflow.md`](../contracts/workflow.md)
§§ 2.1 and 4 own the rules.

## Context

A card is a stage of the workflow: a geometry, a meshing block, a
conversion, a solve, a read or an observe stage. Its folder is named by a
SHA-256 of what it is made from ([`workflow.md`](../contracts/workflow.md)
§ 4), so a card is reused while those parts stay the same, and made anew
when one changes.

Read in the code on 2026-12-03, that hash also covered parts that are not
the card's own:

- how its environment is installed: its install fingerprint, and the
  packages its project adds to that environment;
- its engine's whole plan, every route of it;
- its filler's whole declaration file. For an engine that file is its
  environment's, which also says how the environment is installed.

So a package version changed in `elmer.toml` made every Elmer solve and
read anew. A rebuilt environment made every card in it anew. A change to
one route of a plan made the cards of its other route anew. Nothing said
why. [ADR 0035](0035-an-engine-script-is-a-library-and-tables.md)'s first
text added a stamp over an engine's whole package, the environment's
install checks among its files.

The person, 2026-12-03:

- "why don't each card get its own serial/fingerprint number? the whole
  would be the string that contains all?";
- "we should have the fingerprint generator for card/components defined as
  a unified api and framework to support the whole system, rather than
  handcrafted code everywhere";
- on a proposal that made a card's fingerprint from its parts, its
  environment among them: "why would the … finger print of a single
  card/module involve any … env setup … the reason to separate fingerprints
  is such that no … coupling between unrelated … components";
- "decouple unrelated components, keep fingerprint only about essential
  dependency/contents, stop … keep increasing complexity";
- on a design that held each file of femkit's code a card runs, so that a
  fix to a file every program shares remade every card of every project:
  "why are you still mixing all these components together".

The earlier tool builds a run's identity from its inputs alone, never from
anything a run produced, and leaves out everything a stage only tunes. It
records which build of itself wrote a deck, and leaves that out of whether
two decks are the same: which build wrote a deck is not what it computes.

## Decision

1. **A card is made from what it depends on.** Its kind; the cards it takes
   from; what femkit hands it: its documents and, for a solve, what its
   engine's writer is handed; the files of the person's it brings; its
   filler, by its name and the part of the filler's declaration the card
   reads; its engine; and where it runs,
   the environment by its name and the machine. A calculation is prepared
   for one machine and one environment, and a second is a second
   calculation, the earlier tool's rule ([`jobs.md`](../contracts/jobs.md)
   § 3). Neither changes under a card. *Why:* the person's "keep
   fingerprint only about essential dependency/contents".
2. **Never what is not its own.** A card is not made from:
   - femkit's code: the programs and modules it runs, or the writer that
     wrote its input. Each has its own serial number, recorded beside the
     card (decision 4);
   - how its environment is installed: its install fingerprint, the
     packages a project adds to it;
   - a whole plan;
   - a part of a declaration it does not read, nor one part twice. An
     engine's definition reaches a solve only as what its writer is
     handed: its rows, units, syntax and sections. So the engine filler is
     held by its name alone, and a read by none of it.

   Each keeps its own fingerprint where its own owner uses it. An
   environment's is the envs domain's. A run enters its environment by its
   name, as the earlier tool's run does, and records the build it entered
   as a fact of the run, never a reason to stop
   ([`jobs.md`](../contracts/jobs.md) § 4, block 9; not built yet, plan
   § 4, T). So a change to femkit's code, a rebuilt environment, a package
   a project adds, or a change on another route makes no card anew; a
   change to what a card reads of a declaration does. *Why:* the
   person's "no coupling between unrelated components" and "why are you
   still mixing all these components together".
3. **Each part by its name, never folded into another.** `stage.json`'s
   `made_from` lists each part's fingerprint by its name. The card's ID is
   the SHA-256 of that list with the record's shape number, and serves
   only to name its folder. Whether a
   card is made anew, and why, is read from the list: where femkit pairs an
   old card with its new one, it names each entry that differs. *Why:* the
   person's "the whole would be the string that contains all". A list says
   which part changed, where one number cannot.
4. **Each file of femkit's code has its own serial number, beside the
   card.** Every file femkit copies into a run, a program or a module, is
   an entry of `programs.toml`, and carries its version: a serial number
   that only goes up, the date it was raised, and the SHA-256 of its own
   file, and of nothing else. A basic test fails when a file no longer
   matches, naming the entry and its next serial. A card's folder records
   the serial and the date of each copy it holds in `prepared.json`,
   written with the copies at every prepare, outside `made_from`, and each
   run keeps its own copy of that record. `case show` prints the case's
   line: each card in its chain, each of femkit's programs in it by its
   role there with its serial, and marks each whose serial has gone up
   since — a finished card by what its run ran. That mark is all a femkit
   update does: a prepared folder runs what it was prepared with, and the
   person prepares it again to run the newer code. *Why:* the person
   chose a serial for each program, a card's version the string of its
   programs' serials, and "a monoincreasing version fingerprint MD5+time";
   then, 2026-12-04, "a simple version number check", and "why can't the
   user reprepare it". The earlier tool records its build beside a deck,
   out of whether two decks are the same. *Withdrawn on 2026-12-16
   (Status): femkit's code is versioned by git alone.*
5. **One way to compute a fingerprint.** In femkit's own process, every
   fingerprint is one of the core's three: of a file, `persist.sha256`; of
   bytes, `persist.digest`; of a value as canonical JSON,
   `persist.canonical_sha256`. A card's is formed by the one rule for every
   kind, in `workflow/identity.py`. A program inside a job, which cannot
   import the core, computes a file's with the documents module's one copy,
   of the same contract. The jobs domain names the files a folder holds of
   femkit's code by one function, `prepare.femkit_code`, and takes each one's
   SHA-256 from its source, `catalogue.program_source`, by
   `persist.sha256`, for a program's version and for `prepared.json`. No
   other place assembles a card's fingerprint. *Why:* the person's
   "unified api … rather than handcrafted code everywhere".

## Alternatives not chosen

- **One stamp for an engine's whole package**, ADR 0035's first text: it
  couples every program of the engine, the environment's install checks
  among them.
- **A card's fingerprint computed from its parts' fingerprints, its
  environment among them**, proposed and withdrawn on 2026-12-03: it couples
  the card to its environment.
- **A card made from each file of femkit's code it runs**, each by its own
  fingerprint, this ADR's first text: the files every program shares, the
  document reader and the process runner, lie in every card, so one fix
  there remakes every card of every project, and a fix to one engine's
  module remakes another engine's solves. The step review of 2026-12-03
  found it, and the person rejected it.
- **Keeping the install fingerprint in what a card is made from**, so that
  a rebuild makes every card anew: it remakes cards whose own parts did not
  change, and says nothing of why. An environment is held to what it must
  do by its own checks ([`envs.md`](../contracts/envs.md)).
- **Leaving the machine out too**, so that a card finished on one machine
  serves another: a calculation folder is prepared for one machine, and a
  second target is a second calculation, the earlier tool's rule. The
  machine's identity never changes under a card, so it couples nothing.
- **A new fingerprint module beside the core's three functions**: a second
  way to do what they do.

## Departures from the earlier tool

1. **A serial for each file of femkit's code**, where the earlier tool
   records one version of itself, with its commit, beside a deck. The
   person chose a serial for each program on 2026-12-03, so that a card's
   version reads as the string of its programs' serials. Like the earlier
   tool's, it is recorded beside, and never decides whether a card is the
   same.
2. **The version is said by `case show` alone**, where the earlier tool's
   status says which build prepared a stage when another did. The person,
   2026-12-04, kept a femkit update to "a simple version number check":
   the record, and `case show`'s mark.

## Consequences

- **Code** (checklist item 14h): what a card is made from loses femkit's
  code (the programs and modules, and the writer digest), the install
  fingerprint, the project's packages and the plan. The filler is held by
  the part of its declaration that its filler type names (`stages.toml`).
  The refusal `no-fingerprint`, where an ID is formed, is withdrawn. Every
  file femkit copies into a run is an entry of `programs.toml` with its
  version. `prepared.json` records the serials with the copies, each run
  keeps a copy of it, and `stage.json`'s shape number goes up.
  `case show` prints the line. A save's impact names the entries that
  differ. `jobs/record.py`'s copy of `persist.sha256` goes.
- **Once, when 14h lands**, every card's list changes, so every card is made
  anew. Its finished runs stay in its old folder, which femkit no longer
  reads: `case list` warns of each, as of any record that does not read.
  The Laplace demo's cards run again in seconds.
- **After it**, a change to femkit's code, a rebuilt environment, a
  package a project adds and an edit to another route make no card anew. A card whose
  program's serial has gone up is marked so by `case show`.
- **NGSolve** (checklist item 14g) builds on it: its programs carry their
  serials, and no engine package has a stamp.
