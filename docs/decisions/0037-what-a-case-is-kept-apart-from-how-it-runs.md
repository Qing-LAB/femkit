# ADR 0037: what a case is, kept apart from how it runs

**Role:** ADR

**Status:** accepted (2026-12-04), the person's: "abstract layer should be
absolutely separated from how it runs", and "yes to 4, one env per engine,
whole sequence standalone". Decision 3 is that answer as it was corrected
the same evening: each stage keeps its own environment, and no stage is
merged into another. The same day the person answered the holistic review,
"yes to all four", asked for the comparison with the earlier tool, and
restated their rule "when a machine is set for a job, it is set, no
changing". The decisions below are written as those answers left them.
The zip's serial in decision 6 is withdrawn by the person on 2026-12-16:
femkit's code is versioned by git alone
([ADR 0036](0036-a-card-is-made-from-what-it-depends-on.md), Status).
Decisions 2 and 6 are amended by the person on 2026-12-20: the table names
a family of environments, and a job uses one environment of each family,
never a GPU environment for its solve alone (each decision says how).

Built, as [`jobs.md`](../contracts/jobs.md) states them: decisions 1 to 4
and 6 to 10, but what `jobs.md` marks not built yet, each with its plan
item, such as the queue a job's stages share and a submission through a
scheduler (plan § 4, M4). Decision 5 is built, as
[`translation.md`](../contracts/translation.md) § 12 states it (plan § 4,
checklist item 14e, step 3). Not built yet:

- of decisions 1 and 9, the page's drawings and its words leaving
  `stages.toml` (plan § 4, checklist item 21);
- decision 11, plan § 4, M8.

It amends:

- [ADR 0016](0016-every-step-runs-from-a-run-folder.md) decisions 1, 3, 4,
  11 and 12, and its refused "dependent steps in one shell walk", by
  decisions 1, 2, 3, 4, 7 and 9;
- [ADR 0022](0022-one-prep-step.md) decision 1's `--target`, and its
  consequence that `job prepare` gains a prepare planned in memory, by
  decision 10;
- [ADR 0025](0025-one-engine-per-study-observables-after.md) decisions 1,
  5, 6 and 7, by decisions 1, 2, 3 and 6;
- [ADR 0027](0027-the-translation.md) decision 13's `--target`, by
  decision 10;
- [ADR 0032](0032-one-job-per-case.md) decisions 5, 7 and 8 and its first
  two departures, by decisions 1, 4, 6 and 9;
- [ADR 0035](0035-an-engine-script-is-a-library-and-tables.md) decisions
  1, 10 and 12 and its consequences' `solve/`, by decisions 2, 5 and 6;
- [ADR 0036](0036-a-card-is-made-from-what-it-depends-on.md) decision 1,
  by decisions 1, 7 and 8.

**Authority:** the reasons only. These documents own the rules:
[`framework.md`](../contracts/framework.md) § 7, the two layers and the
chain; [`../design.md`](../design.md), the names;
[`workflow.md`](../contracts/workflow.md), the design layer;
[`jobs.md`](../contracts/jobs.md), the run layer;
[`definitions.md`](../contracts/definitions.md) § 4, the route, as an
engine declares it; [`translation.md`](../contracts/translation.md), the
map, the parser and the program package.

## Context

On 2026-12-04 the person read, on one page, how a card of theirs becomes
the code an engine runs. Their idea of femkit, in their words:

> the framework … should be engine-neutral, and better be supported by
> tables and config designs, plus some necessary scripts or open
> api/interface for necessary customization, such that elmer, ngsolve etc
> are supported through changing these files with minimum required scripts
> to join them together to convert the card/UI design into a modularized
> well coupled sequence of script that can independently run outside
> femkit inside the engine's explicit env

femkit already kept the two layers of
[ADR 0027](0027-the-translation.md): the person's files and the flowchart
are engine-neutral, and a study's stages are made only for the engine
chosen. Read against the person's idea, how a stage runs still reached
what a stage is:

- A stage's record held its environment and its machine
  ([ADR 0036](0036-a-card-is-made-from-what-it-depends-on.md) decision 1).
- A run started only through `job launch`
  ([ADR 0016](0016-every-step-runs-from-a-run-folder.md) decision 1, the
  earlier tool's launch-door gate), and a job's walk ran femkit to launch
  each part. So a job's folder could not run where femkit is not installed.
- The main loop, the tables' layout and the read of an engine whose input
  is a program lay in that engine's own `solve/`
  ([ADR 0035](0035-an-engine-script-is-a-library-and-tables.md)). So a
  second such engine would copy them.

The person answered: "abstract layer should be absolutely separated from
how it runs", and "yes to 4, one env per engine, whole sequence
standalone". The page first read "one env per engine" as every stage of a
case after its geometry running in the engine's environment. That reading
was corrected the same evening. Each stage keeps its own environment. The
engine's environment may also hold the other tools of its cases, so the
whole case can run in it. No stage is merged into another, as
[ADR 0035](0035-an-engine-script-is-a-library-and-tables.md) decision 10
already says.

Eight reviewers then read the whole design. How a case runs still leaked
into what a case is in about twenty places. Where a stage runs was said
nine ways, and the code chose between them in three branches. Running on
its own was half designed. The same thing often had three names. The
person answered the review's four questions, "yes to all four", and asked
that the design be set against the earlier tool's: "see if you have
advantage or you could improve with some inspiration from that side … we
have drifted with good reasons". Three readers did so, and each quote of
the earlier tool used here was checked. The person also restated their
rule: "when a machine is set for a job, it is set, no changing".

## Decision

1. **Two layers.** The design layer is what a case is: the person's files,
   the flowchart, the cases, and each case's stages for the engine chosen,
   its route. Each stage has its record: what it is made from, its inputs
   by SHA-256, the person's files it brings, and for a solve the case's
   values. The design layer names no environment, machine, job, script,
   process count, GPU or path of femkit's code. The run layer is how a case
   runs: the one table of where each tool runs, the machine, the jobs, their
   scripts, the runs, their records and their states. It reads the design
   layer and changes nothing in it. A study's stages are made for an engine
   alone; the machine enters when the jobs are written. A run writes the
   environment it entered into its own records, and no stage's documents
   carry it. Where a stage runs never changes the stage, its record, its
   folder or what it takes from. On the page, the workflow is drawn with no
   machine; Runs lays the run's facts over the same drawing, one case's job
   at a time. *Why:* the person's "abstract layer should be absolutely
   separated from how it runs".
2. **Where a tool runs is one table.** One table of the run layer says where
   every tool runs: a family of environments, by its name, or `engine`, a
   reserved name for the family of the engine the study is prepared for.
   A family is the environments one definition makes: its plain
   environment, and its GPU environment, which its `[cuda]` part names.
   The table names each engine's family, never its GPU environment.
   Nothing else says where a tool runs. The geometry runs in `gmsh`: it is
   shared by every engine and belongs to none, so `engine` means nothing
   for it, and no engine runs it
   ([ADR 0016](0016-every-step-runs-from-a-run-folder.md) refused that: "a
   mesh depends on no engine"). Moving a stage is changing one name in that
   table. A version pin is written once: a recipe names another tool's
   list instead of copying it. *Why:* where a stage runs was said nine
   ways, and one fact has one home. *Amended 2026-12-20, the person's
   words:* "i don't want a patch - maybe this should be a framework to
   specify a category of env such that the actual env under the same
   category would be chosen based on additional parameter such as gpu?";
   "we should expose this framework for the whole workflow and translation
   such that the expansion of env/engine in the future follows this clean
   structure without patching for any special cases". So a new environment
   or engine is a declaration: its definition, and its line in the table.
3. **Contained, never merged.** Each stage keeps its own environment. An
   engine's environment may also hold the other tools of its cases, so the
   table may name `engine` for any of them, and a case then runs in one
   environment. No stage is merged into another. A project lists the
   packages its scripts need once, in its project file's `[packages]`,
   which names no environment; the environments that take the list are
   [`models.md`](../contracts/models.md) § 2's. They say how an
   environment is installed, and no stage is made from them, so moving a
   stage changes no file of the person's. A script's extra modules come
   as conda or pip packages in its environment, or as a zip module under
   the scripts folder. *Why:* the person's "one env per engine", as it was
   corrected the same evening, and their "zip module" rule. *Amended
   2026-12-16, the person's answers:* the zip modules lie in one folder at
   the project's root, `modules/`, and every script may import them;
   `geometry.py` and `observe.py` may import any module of Python's
   standard library. *Amended 2026-12-21, the person's "yes, write 14x
   that way":* `definitions.py` and `observe.py` may import two of
   femkit's own modules, its store and its comparison, which femkit's zip
   carries ([`translation.md`](../contracts/translation.md) § 9).
4. **The whole sequence runs on its own.** A study has two kinds of job:
   its geometry job, and one job for each case. A job is a job folder and
   its script, `job.sh`, which runs its stages' run scripts, `run.sh`, in
   order. By hand, the person types `bash job.sh` in each job's folder, the
   geometry job first, and no femkit need be installed. `femkit job launch`
   starts the same script, or submits it, and keeps its address. Each
   `run.sh` makes its run, `run-N`, the next free number, writes its start
   record and opens its log, and then enters its environment. Then it runs
   femkit's **opener**, a standard-library program, on that environment's
   Python. The opener links each file the stage takes from an earlier
   stage, from that stage's newest finished run, checks it by SHA-256, and
   records what it read. Then the tool runs. A run writes its own records,
   and femkit reads them afterwards. "Finished" has one home, `run.toml`,
   read by one standard-library reader that femkit and the opener share. A
   stage's state is its newest run's; a job's state comes from its stages.
   The launch-door gate goes. *Why:* the person's "whole sequence
   standalone", and their "sequence of script that can independently run
   outside femkit inside the engine's explicit env".
5. **One program package.** For an engine whose input is a program, the
   main loop, the tables' layout, a run's status and its read are femkit's.
   They are one package, shared by every such engine. Such an engine brings
   its library and one module for each formulation. *Why:* the person's
   "minimum required scripts to join them together". What every such
   engine runs the same way is written once.
6. **Decided at prep, and run as written.** The first eight points are
   taken from the earlier tool, each for the reason beside it; the last
   five are details decided with them.
   - Prep writes each job's request and its scheduler header from the
     study's tables. Launch sends what prep wrote, and may restate only the
     wall. *Why:* the person's "all the decision is already done at the
     prep"; a queued job never changes when the study is edited.
   - A job is one start. `job.sh` writes a start record in its job's
     folder: host, process and boot, and on a cluster the job ID and the
     cluster's name. A second start of the same scheduler job, a requeue,
     writes one line saying why, and ends. A new `bash job.sh` the person
     types is a new start. Prep reads the same record, so it never rewrites
     a job that is running, whether started by hand or not. *Why:* the
     person's "automatic retry is a residue of flat dir design … retry need
     re-run. period."
   - A run and its log open before its environment is entered, so a failed
     activation is recorded in the run. *Why:* a failure is always written
     where the person can read it.
   - The start record is the run's address. It holds the host, the process,
     the process's start and the boot, and on a cluster the job ID, the
     cluster, the scheduler's error file and the wall. Where nothing else
     ends a run, femkit asks that process once and writes the answer once,
     so a run started by hand never reads "running" forever. A run killed
     outright still ends by its wall. *Why:* in the earlier tool's cluster
     job 65999920, only the scheduler's error line caught a stop at the
     wall; and two clusters may share one home.
   - The programs of femkit's that travel into a run, the opener, the
     reader of "finished", the monitor and the stage programs, are one zip
     file, built by one builder from one table and recorded by its serial.
     A run asks once whether it loads. *Why:* the earlier tool's monitor
     died on a missing import; the person's "zip module" rule.
   - One `job.sh`, with a scheduler or without: a thin `submit.sh` passes on
     what the scheduler granted, in femkit's names, and then runs `job.sh`,
     unchanged. *Why:* one script runs either way.
   - The next step is written in. Prep prints both ways to run, `femkit job
     launch …` and `bash job.sh`, composed in one place. `job.sh` ends with
     the next line to type, says what a failure means, and prints its
     process ID and the line that stops it. *Why:* a run started by hand has
     no femkit to ask.
   - A job uses one environment of each family (decision 2). Where a stage
     of the job in a family asks for GPUs, every stage of the job in that
     family runs in its GPU environment, the engine's own meshing and its
     conversion with its solve; otherwise in its plain one. A GPU environment not installed
     is said at prep, with its install command. Its pins and its name stay
     in the engine environment's own file, beside the others. *Why,
     amended 2026-12-20, the person's words:* "ngsolve and ngsolve with gpu
     are two env for the same engine - only one of them will be used
     throughout a case/run because they only differ in whether the
     user/run requires gpu support"; "we should not have a run that require
     both to run and the conflict is false given that the env should only
     be required to cover the max request (gpu or not) from the
     workflow/run". One file keeps both builds in line. This departs from
     the earlier tool (departure 6).
   - A job is what is launched. A stage runs again when its job is launched
     again: its finished stages are kept, and the rest runs. No stage has a
     scheduler header of its own.
   - `--from`, a run other than the newest finished, works by hand too:
     `job.sh` passes it on to the opener.
   - `bash job.sh --dry-run` shows what would be linked and run, and writes
     nothing.
   - The study's run folder is what is copied to another machine. A stage's
     or a job's folder moved alone does not run, since its links point into
     the run folder.
   - The stages a killed job never reached read "not run", never "failed".
7. **A machine, once set, never changes.** A second machine is a second run
   folder: its path names the machine, `runs/<study>/<machine>/…`. A study
   prepared for a cluster and for this workstation has two run folders,
   each set once. The design layer is untouched. *Why:* the person's rule,
   "when a machine is set for a job, it is set, no changing".
8. **How fast a stage runs never enters its record.** Process counts,
   threads and GPUs never enter what a stage is made from. Elmer's mesh is
   cut for N processes in the solve's own run: `ElmerGrid` partitions the
   converted mesh just before `ElmerSolver`, for the process count prep
   fixed. The conversion is the same whatever the count. How well this
   works is not measured. *Why:* the earlier tool's "how fast it ran says
   nothing about whether it may be continued".
9. **Fewer parts.** What one job for each case leaves unused goes:
   - the machinery that fitted a tool into a stage kind, `rule`, `slots`,
     `own`, `kinds`, `stage_parts` and the `engine` flag, gives way to one
     declaration of a tool: what it reads, what it writes, its program and
     its check;
   - the fifteen folder states, with `held`, `regrouped`, `in_launch` and
     the makers, give way to a stage's state from its newest run and a
     job's from its stages;
   - the batch, sequence and submission folders, with `--in-sequence` and
     `--in-job`, give way to one job folder and its `job.sh`;
   - `within`, `restate` and `[jobs]` give way to prep writing each job's
     request and header (decision 6);
   - a prepared folder's two records, `stage.json`'s `prepared` and
     `prepared.json`, become one;
   - the page's words leave `stages.toml` for the page's own file.

   The study's resource tables, `[meshing]`, `[solve]` and `[observe]`,
   stay: they say what each part asks for, and they are the person's.
   *Why:* nothing uses what goes. Two things are lost: remapping a tool's
   slots to other fields, which nothing does; and warnings about a stage
   prepared apart from its job, which one job for each case makes
   impossible.
10. **One name for each thing.** A job's script is `job.sh`; a stage's stays
    `run.sh`. `--target` becomes `--machine`. `job prepare` goes: `study
    prep` is the one command that prepares. A piece of a case's sequence is
    a **stage**, and "step" means only a study's physics step, as its file
    writes `[steps.<name>]`. Each name is the glossary's, in
    [`../design.md`](../design.md), with what it replaces. *Why:* the
    person's "yes to all four".
11. **Customizations start from the lightest:** the person's
    `[solve.<engine>]` lines, written as they wrote them, and the map's
    hooks. *Why:* the earlier tool shipped one interface, free text, and
    needed no more.

## Alternatives not chosen

- **Every stage of a case after its geometry in the engine's
  environment**, the page's first reading of "one env per engine". A stage
  would then belong to the engine's environment. It was corrected the same
  evening (decision 3).
- **The environment and the machine kept in a stage's record**, as ADR 0036
  decision 1 had it. The same stage made for another environment or
  another machine would be another stage, though nothing it is made from
  changed.
- **A stage folder prepared again for another machine.** The machine would
  change under a folder that already ran, against the person's rule
  (decision 7).
- **The launch-door gate kept.** A job's folder could then not run where
  femkit is not installed (below, departure 1).
- **Elmer's mesh partitioned by its conversion, for the solve's count.**
  The count would enter the conversion's record, so a changed count would
  make the conversion and its solves anew (decision 8).
- **Each engine its own main loop, tables' layout, status and read**, as
  ADR 0035's `solve/` has it. A second engine whose input is a program
  would copy them.
- **Environments chosen by category in the person's settings, or by a
  flag at prep.** A setting or a flag would then say where a study's stages
  run, which is the run layer's table's to say; a flag sets only femkit's
  own generic behaviour. A family (decision 2) is no such category: it is
  femkit's shipped data, and what the job asks chooses within it.
- **GPUs used per stage**, as decision 6 first had it: only a solve asking
  for GPUs entered the GPU environment. A GPU case's job then entered both
  of its engine's environments, the engine's own meshing and its
  conversion in the plain one and its solve in the other, so a GPU node needed both installed,
  though the GPU environment holds every tool the plain one holds.
- **Each engine's GPU environment named in the run layer's table**, as
  decision 2 first had it. The run layer's table would name environments
  the definitions make, and only an engine's line could have a GPU
  environment, so a mesher or converter in the same family needed a lookup
  of its own.
- **The earlier stages' files copied into each run, instead of linked.** A
  copy would make a second mesh for every solve. The earlier tool's reasons
  for copies are answered by linking at the run's start and by copying the
  run folder whole.
- **A `.pyz` file of femkit's programs**: one zip, yes; its format and its
  names, not taken.

## Departures from the earlier tool

1. **The launch-door gate goes.** The earlier tool starts a run only
   through its launch, because "a script started by hand has no context".
   A femkit job's folder holds everything its runs need, decided at prep,
   and each run's start record is its address, which femkit asks once
   (decisions 4 and 6).
2. **A run is opened on the machine that runs it**, by its run script, at
   its start; the opener links what it takes. The earlier tool fills a run
   on the host, at its launch, and planned later groups on the node when
   their turn came. Opened where it runs, a job runs where femkit is not
   installed (decision 4).
3. **File paths are written when a run starts.** The earlier tool writes
   the paths a run reads at its launch. femkit's opener links what a stage
   takes from earlier stages when its run starts, from their newest
   finished runs, so a stage reads what an earlier stage of its own job
   made just before it (decision 4).
4. **The run script makes its run.** The earlier tool's prep opens a
   stage's run, `run-0`, with the request, the inputs and the programs in
   it. femkit's run script makes `run-N`, the next free number, and changes
   into it. No Python runs before the environment is entered, and the
   run's log opens first, so a failed activation is written in the run
   (decisions 4 and 6).
5. **A second machine is a second run folder.** The earlier tool sets a
   calculation to the machine its copy names, refuses any other target,
   and prepares one for another machine by a restore and a new prep. femkit
   keeps the design layer apart from where it runs: a study prepared for a
   second machine gets a run folder of its own beside the first, its stages
   the same, and neither is ever retargeted. *Why:* the person's rule, "when
   a machine is set for a job, it is set, no changing", which holds without
   a restore when the design layer names no machine (decisions 1 and 7).
6. **A job uses one environment of each family.** The earlier tool chooses
   an environment for each stage by that stage's own GPU request: a group
   of its stages must share one request, and a sequence lets each stage
   enter its own, so one of its jobs may enter both. femkit chooses once
   for the stages of a job in one family, by the largest need among them
   (decision 6; the person, 2026-12-20).

## Consequences

- [`framework.md`](../contracts/framework.md) § 7 tells the two layers
  and the chain once, each step with its layer and its owner.
  [`../design.md`](../design.md) holds the names, one glossary.
  [`workflow.md`](../contracts/workflow.md) holds the design layer alone,
  and [`jobs.md`](../contracts/jobs.md) the run layer whole.
- **Decisions 1 and 7**, built with R2: every stage's record changed, so
  every stage is made anew once, as when ADR 0036 landed, and the run
  folder's path names the machine.
- **Decisions 2 to 4, 6 and 8 to 10**, with checklist item 14b: the run
  layer as [`jobs.md`](../contracts/jobs.md) states it, and its names.
- **Decision 5**, with checklist item 14e: the program package
  ([`translation.md`](../contracts/translation.md) § 12).
- **Decision 11**, with M8: its start weighs whether the two interfaces,
  the map's hooks and the person's scripts reading `defs`, are enough.
- [`../design.md`](../design.md)'s register states each decision in the
  line of its topic.
