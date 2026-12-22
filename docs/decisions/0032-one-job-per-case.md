# ADR 0032: one job per case, and a sweep that keeps the mesh is a loop inside its solve

**Role:** ADR

**Status:** accepted (2026-12-02), the person's. It is not built yet: plan
§ 4, checklist item 14b. Decision 3 is amended by
[ADR 0035](0035-an-engine-script-is-a-library-and-tables.md) (2026-12-03,
the person's): an engine's own loop over a case's sets is run by
femkit's main loop for the engine, which femkit ships, never by a script femkit writes.
It is amended by [ADR 0037](0037-what-a-case-is-kept-apart-from-how-it-runs.md)
(2026-12-04, the person's; not built yet: plan § 4, checklist items 14b
and 21):

- in decision 5, a job is a job folder and its script, `job.sh`, which runs
  its stages' `run.sh` in order, each stage in its own folder. There are no
  makers. Prep reads the job's start record and never rewrites a job that
  is running, started by hand or not; a launch sends what prep wrote
  (decisions 4, 6 and 9 there);
- in decision 7, there is no submission folder: a submit sends one job, a
  thin `submit.sh` around its `job.sh` (decisions 6 and 9 there);
- in decision 8, the workflow is drawn with no machine, and Runs lays the
  run's facts over the same drawing, one case's job at a time (decision 1
  there);
- in its first departure, a stage runs again when its job is launched
  again, its finished stages kept, never alone (decision 6 there);
- in its second departure, a job's folder holds its start record and no
  stage's run, and prep writes it again whole only while it is not running
  (decision 6 there).

It amends three earlier decisions:

- [ADR 0027](0027-the-translation.md) decisions 2, 5 and 6. A study's
  stages no longer ride in three jobs by kind, one for its meshing, one for
  its solves and one for its observing.
- [ADR 0022](0022-one-prep-step.md) decision 10. Its meshing table now
  states what the geometries and the meshing blocks ask, in whichever job
  they ride.
- [ADR 0025](0025-one-engine-per-study-observables-after.md) decision 6.
  A spectrum was an analysis over a sweep's cases. It is now an observable
  over its case's loop.

**Authority:** the reasons and the alternatives only. These documents own
the rules: [`models.md`](../contracts/models.md) §§ 3, 5.1–5.3, 9.1 and 10;
[`workflow.md`](../contracts/workflow.md) §§ 1–7 and 9;
[`jobs.md`](../contracts/jobs.md) §§ 1.2, 4.2 and 5.6;
[`definitions.md`](../contracts/definitions.md) § 4;
[`web.md`](../contracts/web.md) §§ 2.2, 2.4, 7.6 and 8.1;
[`framework.md`](../contracts/framework.md) § 5;
[`geometry.md`](../contracts/geometry.md);
[`mesh.md`](../contracts/mesh.md);
[`projects.md`](../contracts/projects.md); and
[`../design.md`](../design.md).

## Context

ADR 0027 put a study's stages into three jobs by kind. The first job held
every case's geometry, mesh and conversion. The second held the solves, and
the third held the observing. The Runs view drew every case's chain in one
picture. The Laplace demo's study has one axis, the mesh size, at 0.1, 0.05
and 0.025 m, so the page showed three chains side by side. Every value of an
axis made a case with its own chain, whatever the axis varied.

The person, 2026-12-02, on the three chains: "why is this not something
that will be a run by itself? why … jam obviously different parameters
into a single diagram for one … run?"; then "there is no logical reason
why these should be jammed together. one run diagram presents one job.
several jobs can be combined for one submission but that's pretty much
their only relation. the run should be something with a selection dropping
menu that switches between them, rather than putting all things in one …
place". On what the cases share: "a job can take the calculation result
from one common place i believe. typically geometry building is trivial and
not part of the large batch of jobs". On what tells two jobs apart: "those
paramters that differentiate the jobs, better be constrained to the
input/output declaration of the cards so it is not random parameters but
something that the framework knows exactly how to feed into the different
steps".

On a sweep that leaves the mesh alone, with the wavelength as their
example: "why … can't wavelength sweep be a single study by itself as the
wavelength can be a user script that returns the number and the study just
run around a loop until the wavelength parameter is sweeped by the
user-customized script? this is all done with one mesh as appropriate so
the only sweep/loop is within the solver/study"; "the script will generate
the list during the prep stage, and the framework would need to generated
the necessary combination/parameter sets to feed into the sweep/loop that
actually runs. i don't think there is a general way to integrate changing
parameters with engines where we have no control. for NGSolve maybe we have
more flexibility but with elmer for example we don't. so i believe this
question is probably engine-specific. we have have a rigid mechanism (as
what i said earlier), but also could allow customzied script if the engine
is actually a fully customized script by itself".

## Decision

1. **An axis makes cases, or it is a loop.** What an axis may vary stays
   the closed list of `models.md` § 5.1. The geometry is handed the
   component's inputs, and the mesh is handed the recipe. An axis whose
   values change either of these makes cases, one for each value. Every
   other axis is its case's **loop**. The split does not depend on the
   engine: every engine solves the same cases and the same loop. A stage's
   identity holds what its kind is handed, and never the case's ID. So
   cases that differ only in their loop share one geometry and one mesh.
2. **A sweep that leaves the geometry and the mesh alone is a loop inside
   one solve, on one mesh.** At prep, femkit forms the loop's **sets**.
   - A set is one combination of the loop's axes' values. Axes in a
     `together` group step together instead. This is the same rule that
     forms the cases.
   - Each set is named by its values, as a case is, for example
     `wavelength-650nm`.
   - femkit hands every set to the case's one solve stage, which runs each
     set on the case's one mesh.
   - An axis's values are written in the study, or computed by the
     person's script. The axis's `function` names a function in the
     project's `definitions.py` that returns the values. Prep runs it, as
     it runs a computed definition.
3. **How the loop runs belongs to the engine.** Each engine's plan declares
   it beside its solve, as `[plan.solve] loop`. There are two ways:
   - `femkit` is the rigid way that every engine can take. Prep writes the
     engine's input for each set. The solve's one run then runs the engine
     once for each set, one after another. Each set's files are in a folder
     of their own.
   - `engine` means the engine's own solve loops, handed every set at once.
     An engine declares it only after it has been measured to do this.

   Elmer's way is `femkit`.
4. **The observables gain the loop's dimensions.** Each observable's
   function is called once for each set, with its case's values at that
   set. femkit keeps the observable as one array over the loop's
   dimensions. Each loop axis is one dimension, named by the axis, with its
   values as the coordinate. A group of axes that step together is one
   dimension, and each of its axes is a coordinate on it. A spectrum is
   such an observable.
5. **A job is one case in one engine.**
   - It holds every stage of that case after its geometry: its meshing
     blocks, its solve with the loop, its read, and its translate and
     observe stages.
   - It runs them in their order, each in its own environment and its own
     calculation folder. A stage runs after the stage it takes from.
   - Its launch folder is named by the case's label and the engine, for
     example `size-0.05m-elmer`. When the study has no axis that makes
     cases, the folder is named by the engine alone, for example `elmer`.
   - Every prep writes the job again whole, from the study as it stands.
     It keeps the job's launch records and logs. The prep that last wrote
     a job is its maker.
   - Prep leaves a job that is queued or running as it is, and names it.
   - A launch runs what has not finished. A stage that finished is kept, as
     femkit's launch keeps it ([`jobs.md`](../contracts/jobs.md) § 1.2).
6. **The geometries are made once, by the study's own job.** That job is
   named `geometry`, and no engine keys it. Every engine's prep writes it
   in the same way, so a prep for a second engine finds it made. A case's
   job reads its geometry where it was made, from that stage's newest run,
   which must be finished. The case's job records which run it read, as
   every run records what it read from another stage (ADR 0027 decision 9).
7. **Several jobs may be sent as one submission. That is their only
   relation.** Inside the submission, the jobs run one after another, each
   as it would run alone. This is the earlier tool's sequence of groups.
   The submission's header is written before the launch. It asks the
   largest of the jobs' counts and memory, and the sum of their walls, in
   their one queue. It is designed and built with the jobs layer (plan § 4,
   J). Until then, each launch sends one job.
8. **Runs draws the chosen job.**
   - The Runs header gains a job chooser beside the study, the engine and
     the machine. It offers the study's geometry job and each case's job by
     the case's label, each with the word for its state.
   - The diagram draws the chosen job's stages alone.
   - The loop shows on the solve's card, as its axes and the number of sets
     it runs.
   - A stage of another job that this job reads is drawn once, at the
     input it feeds. Pressing it chooses that job.
   - Two jobs are never drawn in one picture.
9. **Resources.**
   - The study's three tables stay. `[meshing]` is for the geometry and the
     meshing blocks. `[solve]` is for the solve and its read. `[observe]`
     is for the translate and observe stages. Each stage kind names its
     table once.
   - A table's wall is what one stage of its kinds needs for one set. A
     read's wall is counted in its solve's wall. A stage that runs its
     case's loop asks the wall once for each set.
   - A job asks the largest of its stages' counts and memory, and the sum
     of their walls, because its stages run one after another. This is the
     earlier tool's rule for a sequence. [`jobs.md`](../contracts/jobs.md)
     § 1.2 is its one home.
   - If the tables that one job reads name two different queues, they
     cannot make one header. On a machine with a scheduler, `study prep`
     refuses that job where it writes the header (`queue-differs`). The
     earlier tool refuses a sequence of two queues in the same way.

## Departures from the earlier tool

- **A case's stages run on without the person looking between them.** The
  earlier tool chains no stages by itself. There, the person names a
  sequence at prep (`--one-job`), so their judgement is made in advance.
  Here, prep makes each case's job such a sequence. The person made that
  judgement once, for every case, on 2026-12-02: "one run diagram presents
  one job". A stage can still be launched alone again after it ran.
- **A launched job is written again whole.** The earlier tool refuses to
  prepare a launched group again when its calculation changed. femkit's
  launch folder holds no run. Each stage's runs stay in the stage's own
  calculation folder, keyed by what the stage is made from. So rewriting
  the launch folder loses nothing, and launching it again runs only what
  has not finished.
- **A sequence's walk goes past a part whose runs failed**, as
  [`jobs.md`](../contracts/jobs.md) § 1.2 says. The person, 2026-11-25,
  said that a stage depends on its own inputs alone.

The loop is copied from the earlier tool's **run of points**
([`jobs.md`](../contracts/jobs.md) § 5.6):

- The solve runs once. Each set is one engine run, in a folder of its own
  below that run, named by the set's values.
- The run's state is read by the one rule for every run, in `run.toml`.
  The run's walk writes the run's own `ended.json` and `checked.json` from
  its sets.
- The run is shown with its count of sets done, failed, not done and not
  run.
- Launching it again takes over the sets that the newest run finished, and
  runs the rest. With `--cold`, it runs every set.

## Alternatives not chosen

- **Each value of every axis a case of its own**, as ADR 0027 had it. Then
  each case of a wavelength sweep would make nothing again but the solve,
  and each would still be a job of its own. The person's answer is quoted
  above: "the only sweep/loop is within the solver/study".
- **One way to run a loop for every engine.** The person: "i don't think
  there is a general way to integrate changing parameters with engines
  where we have no control". Each engine's plan says how it runs its loop.
- **One chain drawn once, with each block counting its cases** ("mesh: 3
  sizes, 2 finished"). This still jams different parameters into one
  diagram.
- **Each case's job building its own geometry**, so that nothing is shared.
  Making the geometry again for every case only repeats work. Also, a
  geometry built inside one engine's case job would leave a second engine
  reading another engine's job
  ([ADR 0020](0020-each-engine-its-own-stages.md)).
- **Keeping the three jobs by kind and changing only the page.** The page
  would draw one case's chain while the case still ran inside three jobs,
  each holding every case. The drawing and the execution would disagree.

## Consequences

- A case is its point and its loop. `case.json` holds both, and the case's
  ID covers both. A changed loop makes a new case. Its geometry and its
  mesh are found made, because their identities hold no loop value.
- A solve's identity holds its loop's sets. Adding, changing or removing a
  set makes the solve anew.
- The person launches the geometry job first, then the cases' jobs. A
  case's job is offered, by its stages' states, once its geometry has
  finished.
- `[solve.resources] wall` is what one set of the loop needs. A study with
  no loop reads as before.
