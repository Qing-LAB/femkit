# ADR 0035: an engine whose input is a program — femkit's main loop and library, one module for each physics, and the case as tables

**Role:** ADR

**Status:** accepted (2026-12-03), the person's: the script as a main loop
over a list of steps, each step solved by one call; one module for each
physics, finding its data in its step's tables; results fed back and
coupled in the main loop; femkit's library with one API, each function
taking a table; the case reaching it as tables; the person's own physics
using the same call; NGSolve taking over from the shared geometry; a block
never placed inside another; and each engine's code carrying a version
that only goes up, which [ADR 0036](0036-a-card-is-made-from-what-it-depends-on.md)
amends: a serial number for each program, not a stamp for an engine's
package. That serial, decision 12's, is withdrawn by the person on
2026-12-16: femkit's code is versioned by git alone
([ADR 0036](0036-a-card-is-made-from-what-it-depends-on.md), Status).
Amended on 2026-12-09, the person's: every module travels by its
own entry's word, the chain followed by `job prepare`, as framework and API
support, "not a patching" (decision 12). The rest was settled as technical details, after two step reviews
of the text. Built with plan § 4, checklist item 14g, but for decision 8,
a physics of the person's (plan § 4, M8), and decision 9, coupling (after
M9). It is amended by
[ADR 0037](0037-what-a-case-is-kept-apart-from-how-it-runs.md)
(2026-12-04, the person's):

- in decision 1 and its consequences' `solve/`, the main loop, the tables'
  layout, a run's status and its read are femkit's, one package shared by
  every engine whose input is a program, and such an engine brings its
  library and one module for each formulation (decision 5 there; built
  with plan § 4, checklist item 14e, step 3);
- in decision 10, a block runs where the run layer's one table of where
  each tool runs says, never where its declaration names (decision 2
  there; not built yet: plan § 4, checklist item 14b);
- in decision 12, `study prep` prepares, and femkit's programs that travel
  into a run are one zip, built from `programs.toml` and recorded by its
  serial; a run asks once whether it loads (decision 6 there; not built
  yet: plan § 4, checklist item 14b);
- in decision 6, NGSolve's closed list of sections is the tables' layout's,
  femkit's program package's, and no definition of NGSolve's declares it;
  each section with what it is written for, never a level, which is a
  group's (decision 5 there; [`translation.md`](../contracts/translation.md)
  § 6.4; built with plan § 4, checklist item 14e, step 4).

It amends:

- [ADR 0027](0027-the-translation.md) decision 1: a plan never merges a
  step into another block. Netgen meshes in a block of NGSolve's plan, run
  in the `ngsolve` environment; decision 22: for an engine whose input is a
  program, the parser's `write` returns the case's tables and names
  femkit's main loop. It writes no code;
- [ADR 0034](0034-the-translation-is-a-map.md) decisions 1 and 2: for such
  an engine, the grammar spells the case's tables, which femkit's own
  program reads. A line that NGSolve builds as an object is built by the
  library, from the section its row names, never by a hook that writes
  code;
- [ADR 0017](0017-netgen-curves-ngsolve-geometry.md): Netgen meshes in a
  block of its own, never inside the solve;
- [ADR 0032](0032-one-job-per-case.md) decision 3: an engine's own loop
  over a case's sets is run by femkit's main loop, which femkit ships,
  never by a script femkit writes.

**Authority:** the reasons only. [`models.md`](../contracts/models.md)
§§ 4.5 and 9.1, [`geometry.md`](../contracts/geometry.md) § 8,
[`translation.md`](../contracts/translation.md) and
[`definitions.md`](../contracts/definitions.md) § 4 own the rules.

## Context

Laplace ran end to end in Elmer again on 2026-12-03, every node within
5.3e-15 V of the exact field φ = x. The person asked to get the same study
running in NGSolve, "so that you can prove your high level design and the
translation layer/mechanism/framework works as intended". One engine
cannot show whether femkit's engine-neutral layer is neutral. NGSolve's
input is a Python program, where Elmer's is a file of keywords, so it is
the second engine that tests it.

A first sketch had NGSolve read Gmsh's mesh, and femkit write each case's
values into the script as Python literals. The person corrected both:

- "we don't need ngsolve to work with gmsh, it can start or take over from
  geometry, because our translation layer does not require gmsh to be
  always in the way";
- "this is a good time to see if for a certain category of problem (such
  as electrostatics), there is a standard template/framework/python script
  that the user only need minimum touch (or no touch at all if all
  standard)";
- "the physics card/layer -> engine can actually be a rather standard
  operation. gradually we can then see if coupling/multiphysics can be
  handled in a more generic way too";
- "how the script for ngsolve is written should be based on a set of
  standard api for example to correctly define boundary conditions through
  a data table rather than all instructions (like the example you showed)
  would need a script generator from scratch. this would make the script
  module to be as data-driven as possible and the card/ui only need to make
  sure the translation layer gets the correct data/file/table, there are
  certainly places that would need more customized parts, but we should
  make a good unified api support such that it makes user-writing script
  to be as similar/standarized as possible, and coupling of multiphysics to
  be more unified."

A first draft of this decision gave each physics a standard script of its
own. The person then set the script's overall shape: "a master/main loop
that calls solve(), which would have a table/registration of groups of
equations with the sequence how to solve each one, it will run down that
list with unified way to call these individual solvers, each of which will
have a table/framework to find correctly the data and parameter table, and
feed back their results which will be coupled at the main loop" — "not
necessarily a function actually called solve()". femkit's study already
holds that list: its steps, each one physics or several joined by
couplings, a step taking what another produced, and steps repeated until
they settle ([`models.md`](../contracts/models.md) § 4.5). Elmer's input
has the same shape by its manual: a numbered solver section for each
equation, run in order, the whole repeated until the coupled solution is
steady. femkit has written and measured one solver section only.

On where NGSolve meshes, the person: "the meshing step you suggested
should be precisely the engine-specific translation layer/node/card that
does this … it seems to me already included in the high-abstract
structure in the framework, just need that to be consolidated to
engine-specific module/script". And: "'inside the solve' only means the
env that you need to run that layer is the solver's env, it does not mean
logically it is a block embedded in another block".

Measured on 2026-12-03, with NGSolve and Netgen 6.2.2606 and OpenCASCADE
7.9.3, on the Laplace geometry femkit's geometry stage wrote
(`geometry.brep` and `groups.json`), in a scratch folder, the person's
environments only read:

- Each of the geometry's five pieces — the body, and the faces `left`,
  `right` and the two `sides` — matched exactly one of Netgen's shapes by
  its centre and its measure, within 1e-9. The pieces' centres and
  measures were Gmsh's, read from `geometry.xao`. Named so before Netgen's
  geometry is built from the shape, every name reaches the mesh: the body
  `domain`, and the faces `left`, `right` and `sides`. Names set on a
  geometry already built are lost.
- Netgen's meshes at the largest element sizes 0.1, 0.05 and 0.025 m had
  136, 507 and 1942 nodes. On each, electrostatics solved through the
  library gave every node's potential within 2.9e-15 V of φ = x.
- A mesh Netgen made in one process, saved as `mesh.vol`, loaded in
  another with every name, and gave φ = x there, within 2.3e-15 V.
- A library of nine functions, each taking a table, and fifteen lines
  stating only electrostatics' physics gave φ = x within 2.3e-15 V. Every
  value they used came from one table, each with its origin, and each was
  printed, read back as it was used. The main loop over steps was not
  measured: the prototype held one physics' terms and its solve in one
  script.

## Decision

1. **The main loop.** For an engine whose input is a program, femkit ships
   one main loop, the same program for every study. It reads the case's
   tables and runs down their list of steps, in the order femkit settled.
   It solves each step by the same call (2) and keeps every field a step
   produced by its name. A later step is handed the fields it takes from an
   earlier one. Where the study repeats its steps until they settle, the
   loop repeats them, until the change between two rounds is below the
   study's tolerance, in at most the rounds it allows. Then it exports the
   fields and reports what it used. *Why:* the person's "master/main
   loop", "registration of groups of equations with the sequence", and
   results "coupled at the main loop". A study's steps are already that
   registration (§ 4.5), so the person writes no new file.
2. **A step is solved by one call.** A step is a group of equations: one
   physics, or several joined by couplings. Its solve gathers the parts of
   each of its physics (3) and the terms each coupling adds. It assembles
   them into one system, and solves it as its kind says, with the solver
   its tables name. It returns the step's fields. A `stationary` step is
   built first. *Why:* the person's "unified way to call these individual
   solvers". One call serves one physics and several joined alike.
3. **One module for each physics, never generated.** Each physics has a
   module that answers one call. Given its step's tables, the mesh and the
   fields earlier steps produced, it returns its unknowns' spaces, its
   terms and its fixed values, built with the library's functions. The main
   loop finds it by the physics' formulation, which the tables name, and
   hands its parts to the step's solve. The library never calls a module. It states only that
   physics' weak form, and is the same text for every case. *Why:* the
   person's "each of which will have a table/framework to find correctly
   the data and parameter table", and "no touch at all if all standard".
   A program written for each case would be a new program to trust each
   time.
4. **femkit's library, one API, each function taking a table.** The
   modules and the main loop build everything through it. Each function
   takes a table of the case and builds one piece in the engine's own
   objects:
   - the unknown's space, held on every face whose condition fixes it;
   - a material property, as a coefficient over the bodies;
   - a constant;
   - the fixed values, set on their faces;
   - the flux terms on faces, and the source terms in bodies, each value
     as the tables hold it, its sign already applied;
   - the solve of an assembled system, with the solver its table names;
   - the export of each node's values, for the engine's read.

   Every value a function reads from the tables it reports as used, through
   the reporting module (7), which is a module of its own.

   *Why:* the person's "set of standard api … through a data table rather
   than … a script generator from scratch".
5. **The case reaches the main loop as tables, a file of the form.** The
   parser's `write` spells one file, `tables.toml`, of sections and
   entries like any engine's input. It lists the steps in the order to
   solve them. A section names a step, a physics, how its values are
   applied, and a group, and holds those values, each converted into its
   row's unit with its row's sign applied, once, at prep. Each value's
   origin is written as a comment directly above it, and the parameters
   block lies between its markers. So femkit's one renderer, its check of
   what it wrote, the preview and `bash run.sh --dry-run` take it as they
   take Elmer's input, and the library reads it with Python's own
   `tomllib`. The tables' layout, their sections' names and their schema
   number, is one standard-library module that the parser's `write` and the
   library both import. *Why:* the person's "the card/ui only need to make sure the
   translation layer gets the correct data/file/table". A file of the form
   needs no second renderer, no second check and no second way to show
   it. Every value stays beside its origin, as the earlier tool's input
   keeps each value beside its source.
6. **A row says where its line goes, in a section and under a key, for
   both engines.** NGSolve's sections are the ways femkit's library applies
   a value: `fixed`, `flux`, `source`, `coefficient`, and `natural` for a
   condition the weak form holds with no term, beside the sections of the
   case, the constants, a step, a physics and the numerics. They are the
   closed list its definition declares, each with the level it lies at,
   and the loader checks each row's section against it. The grammar places a section for
   its step, its physics and its group, as Elmer's numbers its sections.
   The four outcomes, the units, the signs and the completeness are the
   same for both ([`translation.md`](../contracts/translation.md)
   §§ 5–8). *Why:* "where the value goes" is the one question a row
   answers, in each engine's own terms, and one pair of fields answers it
   for every engine.
7. **What the engine used is read back and reported.** The library reads
   back each value it set from the engine's own objects, where they hold
   it, before the solve. It reports each through the reporting module, by
   its section and key in the tables, the key Elmer's echo of its keywords
   gives too. The reporting module writes the run's messages,
   `messages.jsonl`, a record of the run as its log is, one JSON record a
   line ([`models.md`](../contracts/models.md) § 9.1). The solve's check is
   handed the file, the parser's `status` reads it into the run-status
   record's `used`, and the check prints each value beside what was asked,
   joined by that one key, as for Elmer. *Why:* the table says what was
   asked. Only the engine's objects say what was used.
8. **A physics of the person's answers the same call.** Where a problem
   needs more than femkit's modules, the person writes a module of their
   own that answers the same call (3), with the same library. The main
   loop runs it as one of the step's physics. *Why:* the person's
   "user-writing script to be as similar/standarized as possible". It is
   designed so here. A study naming a module of the person's is a
   customization, not built yet (plan § 4, M8).
9. **Coupling is the main loop's and the step's, in § 4.5's two ways.**
   Physics solved in turn are steps in the list: the main loop hands each
   the fields it takes, and repeats the steps until they settle. Physics
   solved together are one step: its solve assembles their parts and the
   couplings' terms into one system. *Why:* the person's "coupling of
   multiphysics to be more unified". The shape is decided here. Couplings
   and repeated steps are built after M9, as § 4.5 says.
10. **A block is its own node, and runs in its tool's environment.** The
    engine's translation of the mesh card is a block of the engine's plan,
    before the solve. A block runs in the environment its filler provides.
    That may be the solve's environment, and it is still a block of its
    own. No plan merges one step into another block, and the plan's
    `merges` is withdrawn. *Why:* the person's two corrections above.
11. **NGSolve takes over from the shared geometry.** On its route from the
    geometry, Netgen meshes the geometry's BREP in a block of NGSolve's
    plan, `netgen`, run in `ngsolve`. Each group is carried onto Netgen's
    shapes by its pieces' centre and measure, before Netgen's geometry is
    built. No Gmsh mesh lies on that route. Netgen's meshing program is the
    `netgen` mesher's, `stages/netgen_mesh.py`, a fixed program that reads the
    recipe and the groups through the documents module, as Gmsh's meshing
    program does. *Why:* the person's "it can start or take over from
    geometry". The geometry is built once for every engine. Each engine
    meshes it in its own way.
12. **The solve's code is femkit's programs, by the one registry.** The
    main loop is an entry of `programs.toml`, which NGSolve's definition
    names for its solve. Its modules are the library, the tables' layout,
    each formulation's module and the reporting module. Each module's entry
    names the modules its own file imports, and `job prepare` follows the
    chain and copies each once, so the prepared folder runs on its own in
    `ngsolve`, with nothing of femkit's own process (the person,
    2026-12-04). Each is an entry with its own serial number, which the
    solve records beside what it is made from, never in it
    ([ADR 0036](0036-a-card-is-made-from-what-it-depends-on.md)). *Why:*
    the person: "what's wrong about the high level always have a version
    fingerprint?" and "a monoincreasing version fingerprint MD5+time or
    something"; then "each card … its own serial". The registry is the one
    way femkit's code reaches a run.

## Alternatives not chosen

- **A script generated for each case**, its lines spelled by the map's rows
  and a hook for each object the script builds: every case's script a new
  program, and a script of the person's unlike femkit's. It is what the
  person called "a script generator from scratch".
- **The case's values written into the script as literals**, the first
  sketch: the script's text then differs for every case, and its preview
  shows a program where the person wanted data.
- **One standard script for each physics**, this decision's first draft:
  each script would solve its own physics from start to end, so physics
  solved in turn or together would need a new script for each
  combination, and the order of steps and their repeats would be written
  in each.
- **NGSolve reading Gmsh's mesh on its route from the geometry**: it puts
  another engine's mesher in NGSolve's way, and tests nothing of NGSolve's
  own meshing.
- **Meshing merged into the solve's own process** (`merges`): it places one
  block inside another. A shared environment is no reason for it.
- **The tables as a JSON document**, this decision's first text: it needs
  its own renderer, its own check and its own dry-run print beside the
  ones every input has, and it puts the origins apart from the values.
- **The solve's files as a folder copied whole into the run, with one
  stamp for the engine's package**, this decision's second text: a second
  way beside the one registry, which neither copied nor fingerprinted
  `reporting.py`; and a stamp covering the environment's install checks,
  which no solve runs.
- **A word naming how a line is applied, beside its section and keyword**,
  the second text: one field meaning two things in two engines.
- **The run's messages as a document of the documents module**, the second
  text: a run's record that grows line by line is a log, not a document
  written once.
- **A hash of all of femkit as the solve's version**: every change of
  femkit would make every solve out of date.

## Departures from the earlier tool

1. **The earlier tool writes each engine's input in that engine's words,
   from one catalogue.** femkit's study names no engine
   ([ADR 0025](0025-one-engine-per-study-observables-after.md)), so its
   tables are engine-neutral, and each engine's library applies them. This
   is the person's change of requirement, not a measured failure of the
   earlier way.
2. **The run's messages are one JSON record a line**, where the earlier
   tool writes blocks between markers. A record a line is the shape of
   every record femkit appends to as something runs, its event logs
   ([`core.md`](../contracts/core.md) § 6), and its records take those
   logs' keys, `kind` and the moment, so femkit reads one shape. Not
   measured: no failure of the earlier tool's blocks was found. Kept from
   the earlier tool: a file of their own, a first record naming what the
   file holds, an error record with the message when an exception ends the
   run, an end record, each record flushed, and a cut last record dropped,
   as a block with no end is.
3. **Kept as it is:** each value the engine used is reported beside what
   was asked, from the engine's own objects; each value of the input
   written beside its origin; and femkit's code reaching a run through one
   registry, each module brought by its own entry's word, as each member of
   the earlier tool's one bundle names what travels with it.

## Consequences

- **Code.** NGSolve's package, `femkit/engines/ngsolve/`, gains its parser
  (`write`, `status`, `read`) and, in `solve/`, the main loop, `main.py`,
  the library, `femkit_ngsolve.py`, the tables' layout, `tables.py`, and
  the module for electrostatics, `formulations/electrostatics.py`, each an
  entry or a module of `programs.toml`. `femkit/engines/reporting.py` is
  built, the writer and the reader of the run's messages. `femkit/data/meshers/netgen.toml`
  declares Netgen, its program `stages/netgen_mesh.py`. NGSolve's plan, parser
  and rows join its environment file, as Elmer's are, until the map moves
  them (plan § 4, 14e). `groups.json` gives each piece its centre and
  measure. The plan's `merges` is withdrawn.
- **One step first.** What femkit hands an engine holds one physics and
  one step, as a study holds one step until several are built (§ 4.5; plan
  § 4, M9). So the tables hold one step with one physics, and the main loop
  runs once. The tables' sections already name the step and the physics.
  What femkit hands for several is designed with couplings.
- **What the person sees.** The preview of an NGSolve solve shows its
  tables, each value with its origin above it, and its command. `bash
  run.sh --dry-run` prints each value with its origin, as for Elmer. The
  solve's check prints each value NGSolve used beside what was asked.
  `case show` prints the serial of each femkit program a solve ran.
- **Elmer's input is unchanged.** Its input file is its own standard API,
  of the same shape. Whether its writer reads the same tables is settled
  with the map (plan § 4, 14e). Its parser gains the reporting module, for
  the messages it reads as none.
- **The evaluation.** Where femkit's engine-neutral layer fitted NGSolve,
  had to bend, or broke, is written into the map's step when NGSolve's
  Laplace lands (plan § 4, 14e).
