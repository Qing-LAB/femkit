# ADR 0038: validation is information you ask for

**Role:** ADR

**Status:** accepted (2026-12-22), the person's: their decisions of that
day, written as they gave them, and "yes, accept it". Not built yet (plan § 4, H). It amends
[ADR 0033](0033-a-finding-is-a-fact.md): a withdrawn check comes back as a
validation the person adds to a study, never as a hint femkit gives
unasked; and femkit's own measuring of a mesh comes back there alone, as
information. It amends [ADR 0034](0034-the-translation-is-a-map.md)
decision 13's last line: plan § 4, H's word is "validation", and "hint"
stays the word of a help line on the page.

**Authority:** the reasons only.
[`validation.md`](../contracts/validation.md) owns the rules, with
[`workflow.md`](../contracts/workflow.md), [`jobs.md`](../contracts/jobs.md),
[`models.md`](../contracts/models.md) and [`web.md`](../contracts/web.md)
for what they own of it.

## Context

The mesh and translation layers were cleaned out on 2026-12-22 (the
person, 2026-12-21: "why not just imply ackowledge that you know nothing
better than the user, and expose this all as options/parameters as
standard interface for the user to figure out and setup?"). What was taken
out had judged on the person's behalf: a label on how well a tool takes
each setting, the measured sizes behind it, reading Netgen's log for its
words of giving up and failing the mesh stage, and refusing a geometry
order a route was said not to make. Each sat inside a layer that should
only pass the person's settings through, and each could stop a run.

The knowledge itself was real. Two sized groups meeting on one face get
one size. A mesher's elements differ from the size asked. Netgen can give
up and still exit normally.

ADR 0033 had already said that a withdrawn check may come back only as a
hint, from a module of its own after prep, and plan item H held that
module.

## Decision

The person, 2026-12-22:

- "what your previous work reveals that mistake could happen etc should
  instead go into a "thorough validation" module that user could CHOOSE
  to use if he decides, that will check overlap/conflicts of values at the
  mesh level, and compare the outcome of the meshing process (before
  reaching the engine) vs the expected resolution (but do not overstretch
  it). the validation is only done within its capacity and claims are
  limited to its capacity. user is the ultimate inspector and reviewer of
  the design."
- "the validation should be a different framework/api/UI that can be
  inserted into the workflow which does not stop the run but only give
  user valid information as notifications."
- "card in the study file … the validation UI/card should be something
  optional that can be turned on/off/bypassed"; "off = bypass"; "or the
  user does not add that UI/card in the workflow at all".
- "we are not overtaking the solution, but providing the correct facility
  to unify and expose necessary setup/parameters".
- "validation is there to help user to understand potential issues, but
  we treat user as experienced scientist, and the results are only for
  information".

1. **A card the person adds.** A study's `[validation]` table is the
   validation card: on; off, which is the workflow bypassing it; or not
   added at all. It names validations by what they look at, never an
   engine or a tool, as the mesh card names no mesher.
2. **Placed where it looks, in that stage's job.** Prep makes a
   validation's stage for each stage of the kind it looks at, along the
   route it looks along, on the chosen engine's route. It is a stage like any other, of the kind `validate`.
   It takes from the stage it looks at, so it lies in its case's job with
   that stage and runs once that stage has finished.
3. **Nothing depends on it.** No stage takes from a validation's stage. So
   the card is in no case's identity and no stage's record, and a
   validation's failure leaves nothing out. Since its notices are
   information alone, its kind counts for no job's end, which the run
   layer's table declares.
4. **A notice is information.** It says what was looked at, what was
   measured, what the person asked there and where they wrote it, and what
   was read; what the validation cannot tell is said beside it. It has no
   grade, and says nothing of what to do: the person is the experienced
   scientist who judges. It is never a finding, a refusal or a state.
5. **Declared as data, by femkit's existing ways.** Each validation is one
   declaration: the kind it looks at, the values it compares, femkit's
   words for it, and its tools, one for each artifact type it reads that
   differs between routes, each placed by the run layer's table. The stage
   kind, the notices' artifact type and their card are one for every
   validation.
6. **The first validation is `mesh-sizes`**: what the mesh made beside the
   sizes asked, and where two sizes meet. It reports what the clean-up
   took out, now as information the person asks for. A tool's words of
   giving up stay in its run's log for now: a run's log is no file a stage
   can take, and making it one would change the mesh layer (the person's
   "do not overstretch it"; plan § 4, H).

## Alternatives not chosen

- **A command or button the person runs after a step**, with nothing in
  their files. The person chose the card in the study file.
- **A switch at launch to skip the card for one run.** Off is the bypass.
- **A warning level on a notice.** A grade is a verdict, and the person is
  the one who judges.
- **An unknown name in the card refusing prep**, as an error of the study
  would. A name that makes nothing has nothing to stop, so it is a warning.
- **The checks inside the mesh and translation layers**, as before the
  clean-up. They stopped runs and judged.

## Departures from the earlier tool

The earlier tool runs one gate whose findings carry three levels. Only an
error stops its input being written, and its real use narrowed errors to
what cannot be computed or written. Here that gate is two. What cannot be
written is a finding of `project check` and prep
([ADR 0033](0033-a-finding-is-a-fact.md)). The rest is a validation's
notice, with no level, made only where the person's card asks for it.

The earlier tool always runs every check, and shows its findings before
its input is written. Here a validation runs in the job, after the stage it
reads, since it reads what that stage made; on a cluster, its notices come
after the job's wait in the queue.

The earlier tool draws a finding beside the field it is about, says what
happens and what to do, and keeps its notification stack for what an
action says after it ran. Here a notice names the key it compares by its
address, says nothing of what to do, and is drawn on its stage's card. The
page's one stack says, once for each validation's stage, that it
finished: the person's own choice ("only give user valid information as
notifications"), on a stack that differs from the earlier tool's too, with
its own tones and the newest entries kept.

## Consequences

- ADR 0033's hint module is this validation framework. The later
  validations are plan § 4, H's.
- The mesh and translation layers stay pass-through: no check goes back
  into them, into prep's refusals, or into a job's end.
- A study with no card, or a card that is off, prepares and runs with the
  same stages and the same IDs. Prep says in one line that a card is off.
- Turning a card off after its validations ran lists their stage folders
  among those no current case uses, as every such folder is listed.
