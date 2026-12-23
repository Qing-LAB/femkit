# ADR 0034: the translation is a map — the keys, each engine's map, the engine's grammar, and `defs` for the person's scripts

**Role:** ADR

**Status:** accepted (2026-12-03), the person's: the map, its outcomes, its
naming rules, and `defs` with its two translated views, its reserved names,
and what a script reads read from its code (decision 12). The names offered
while editing (decision 13) answer the person's question of the same day,
for hints while editing a script. The rest was settled as technical details
after three reviews of a first draft. Built with plan § 4's checklist item
14e (2026-12-17). Not built yet, both with checklist item 18, T's slice 5:
`study match` and `case match`, which show each line's outcome before prep
(decision 3); and the proof beside each row's check (decision 6).
Decisions 1 and 2 are amended by
[ADR 0035](0035-an-engine-script-is-a-library-and-tables.md) (2026-12-03,
the person's): for an engine whose input is a program, the grammar spells
the case's tables, which femkit's main loop reads, and a line the engine
builds as an object is built by femkit's library from the section its row
names, never by a hook that writes code. In its consequences, an engine's
environment file keeps how the environment is installed alone, never
`engine`: which engine runs in an environment is the run layer's one
table's ([ADR 0037](0037-what-a-case-is-kept-apart-from-how-it-runs.md)
decision 2; [`translation.md`](../contracts/translation.md) § 3). It
amends:

- [ADR 0027](0027-the-translation.md) decision 4: the input writer becomes
  the engine's grammar, which decides nothing, and the map decides;
  decision 22: the parser's `write` is that grammar; decisions 24 and 25: a
  key with no row is femkit's defect, never "one the engine cannot take", a
  row is written before a run checks it, with a note, and the rows leave
  the engine's environment file for the engine's own folder, a row for
  each level of group;
- [ADR 0008](0008-one-model-declared-abilities.md) decisions 2 and 3: an
  engine's abilities are its map, and the match is the map applied to one
  case;
- [ADR 0033](0033-a-finding-is-a-fact.md) decision 2: "something asked for
  that femkit has no translation for" is no finding; it is an outcome at
  prep, or femkit's defect; and decision 3: the map's rows for each level,
  not the translation's code, decide what is written on a body or a
  boundary;
- [ADR 0013](0013-geometry-scripts.md) decision 1: femkit reads the
  geometry script without running it, to find what it reads of `defs`. It
  still never generates or rewrites it;
- [ADR 0021](0021-definitions.md) decision 4: `project.definitions` is the
  one module every script of the person's imports. In a stage, it reads the
  values document prep writes into the stage's folder, never a file of the
  project's data;
- [ADR 0025](0025-one-engine-per-study-observables-after.md) decisions 4
  and 5: an observable lists neither definitions nor groups under `takes`.
  femkit reads them from its code.

Decision 5, and its consequences' "a row for every key at every level its
routes keep", are narrowed on 2026-12-15, the person's: "those keywords
are not applicable to volume at all and therefore should be an error
rather than unsupported". A map holds rows only at the levels each
condition and source kind stands on, as its formulation declares, and only
at the choices that can be built. A kind on a group of another level, and
an element family that cannot build the space of the formulation's
unknown, are errors of `project check`, `wrong-level` and `wrong-element`,
never rows ([ADR 0033](0033-a-finding-is-a-fact.md), amended the same day;
[`translation.md`](../contracts/translation.md) § 8). Built with step 4b of
checklist item 14e: each map's load check holds it.

Decisions 4, 5 and 6 are amended on 2026-12-21, the person's ("acknowledge
that you know nothing better than the user, and expose this all as
options/parameters as standard interface for the user to figure out and
setup"; "those errors are fine by themselves but so what? user will detect
them and will do something about it"): a row writes its line or says why
the engine lacks it, `unsupported`, with no `exact`, `approximated` or
`left_out`, and no row names a run that checked it
([`translation.md`](../contracts/translation.md) §§ 5, 8).

**Authority:** the reasons only.
[`translation.md`](../contracts/translation.md) owns the rules.

## Context

The person put a `charge_density` source in a study and chose Elmer. femkit
refused `study prep`: "femkit has no translation of the source
charge_density for Elmer". It was first read as a gap in femkit's tables,
to be closed by adding the row.

The person, 2026-12-03: "our framework should allow keywords/quantities to
be defined as the user specifies - this is at the highest level
definition, the translation layer of femkit during prep should then have a
known mapping of engine-specific quantities that we would require to be
existing in what the user prepared - these quantities should appear on the
template of the definition for example, or as a drop down list that user
can choose and add, so i don't quite see why there is necessarily a gap.
you better think about your question about the "femkit's own gap" - is it
really a gap or is it that you missed the framework that we should have
the translation/prep layer to work on a mapping mechanism/definition toml
file?"

The framework did exist, in three pieces that no document joined:

- **Tables in Elmer's environment file**, `[inputs.conditions]`,
  `[inputs.properties]` and their siblings. They gave Elmer's keyword, sign
  and unit for each condition parameter and property. `[inputs.sources]`
  was empty, because a row was added only once a run had measured it, and
  a key with no row was "one the engine cannot take" (ADR 0027 decisions 24
  and 25). So a source femkit offers in every template could never reach
  Elmer.
- **Elmer's input writer.** It placed each value on a body or a boundary in
  its own code, wrote the solver's lines and defaults in code, and refused,
  in its own words, a material on a boundary, a condition on a body and
  anything on a group the conversion drops.
- **The match** of [`models.md`](../contracts/models.md) § 6: every line of
  a case `exact`, `approximated` or `unsupported`, proven or not, from
  abilities each engine would declare. It was designed and never built.

The person went on: "there should be no guessing of engine - engine is
always assigned before prep. and the last "nowhere to write it" would be of
the same category: when an engine does not take something or there is a
conflict to translate something, either generate the explicit
warning/notes of what is done, or an error if that is related to an actual
error/validation problem." Then: "why don't you clarify this
framework/mapping mechanism and where it fits in the workflow/how the whole
system is designed such that it is explicitly explained and in continued
work we would not come down to this problem again? this should be the
overal mechanism in fact for all prep process - data/config driven,
scriptable translation between layers and get high level problem
definition down to engine specific instructions." And: "make sure the
contract is very clear the dir structure/file name/convention how this
framework works, better have a strict naming/definition rule to help
expansion in to other situations".

On the person's own values: "user's customized parameters which can be
used in any user scripts and/or other post-processing procedures. these get
into the script space (by import) in the def namespace and accessible the
same way with all the other femkit-level definition. user script always
access values through these and they are provided for user's own purpose.
if there is no mapping to engines that just means engine's operation will
not dependent on it. the real question is how are they exposed. we should
have all femkit-level definition exposed the same way (constant or
script/function based), and engine-translated definition exposed under a
subname space?" Today the person's scripts read values three ways:
`definitions.py` as `defs.<name>`; a geometry script from a JSON file named
on its command line, in the frame's unit; and `observe.py` as `case.defs`
and `case.groups`, listed under `takes`.

The person asked, last: "is there a tool/list of parameter we can create
such that user would have the right hint when he edits the script?"

## Decision

1. **Four parts, one job each**: the keys the person writes, each engine's
   map, the engine's grammar, and each line's outcome. Only the map
   decides. *Why:* the question "what does this engine do with this line"
   had three homes, and the source was refused because they did not agree.
2. **Every layer of prep is declared data, applied by one generic
   program.** A row names a function of the parser, its `hook`, only where
   data cannot say it, and the row still gives the outcome. *Why:* the
   person's "data/config driven, scriptable translation between layers".
3. **The engine is chosen before prep, and `study match` shows each line's
   outcome before prep.** *Why:* "there should be no guessing of engine".
   The match is the map applied to a case, so it needs nothing beside the
   map.
4. **Four outcomes**: `exact`; `approximated`, with a note of what was
   done; `left_out`, with a note and a comment in the input; and
   `unsupported`, which holds back that solve, prep exiting 0. *Why:* the
   person's "explicit warning/notes of what is done, or an error". A line
   the engine has no place for, while the rest of the solve stands — a
   material on a face, for Elmer — is a note, not an error.
5. **The map is complete, and it is checked when it loads.** femkit's tests
   load every map, change each written key's value to see the input
   change, and fail a key that no engine reads. *Why:* a missing row turned
   femkit's gap into the person's refusal. Checked at load and in the
   tests, it is femkit's defect, found before the person ever runs prep.
   A text compare alone would pass by accident.
6. **A row is written before a run checks it, with a note.** *Why:* what is
   not measured keeps working, and says so. A check is still sought: the
   row's `checked` names it, and the tests hold it. Checked and proven stay
   two facts: a row's check is femkit's, a proof is the machine's.
7. **Levels, not places.** A group's level is how many dimensions it lies
   below its frame, read from its declared dimension. Maps, meshers and
   converters name levels by the same words. *Why:* a level is a fact
   (ADR 0033). The converters' `hands` numbers spelled the same list a
   second way.
8. **Strict names.** A folder or file is named by what the person types. A
   map key, `<table>.<name>[.<parameter>]`, starts with the table the person
   writes the line in, and names a row. A message names the person's line by
   its origin. Keys are declared where femkit declares them; the closed
   lists are the map's schema model's. *Why:* the person's "strict
   naming/definition rule". One name for one thing: a map key names a row,
   an origin names a place, and no list of keys sits beside the schemas.
9. **Rows carry what the writer's branches did**: a row's `when`, compound
   choices and `"*"`; defaults and fixed lines as data, with their section
   and keyword; what holds for every formulation in `engine.toml`; and the
   mesh recipe's rows on each mesher. *Why:* without them the grammar
   decides. Elmer's solver kind brings its own defaults, its element line
   spells two keys, and Gmsh's settings are the same whichever engine reads
   its mesh.
10. **A face condition's meaning holds on any face.** Electrostatics'
    `surface_charge` and `normal_flux` are the flux leaving the bodies that
    touch the face. On an outer face one body touches it. On a face between
    two bodies the two count, and the sum is the jump across the face. So
    they need no direction anywhere
    ([`../science/electrostatics.md`](../science/electrostatics.md) § 3).
    *Why:* the person's "make the clear definition and meaningful value".
    A key that means one thing on every group of its level has one row per
    level.
11. **One namespace for the person's scripts.** Every script imports
    `project.definitions as defs`. The person's definitions are
    `defs.<name>`. femkit's values are under their table. Two translated
    views are sub-namespaces: `defs.frame`, lengths in the frame's unit, and
    `defs.engine`, what the chosen engine was given. *Why:* the person's
    words. `defs.engine` is one name for every engine, so one `observe.py`
    serves every engine's solve.
12. **What a script reads is read from its code, and its stage is handed
    those values alone.** *Why:* the person drops listing what a script
    reads. A reader can miss a read: inside a helper module, or through
    `getattr`. Handing a stage only what was found makes such a read fail at
    once, by name. It can never reuse a geometry built for other values.
13. **The names are offered while the person edits, from one list**: in the
    page's editor, through a stub file for the person's own editor
    (`project stubs`), and on the command line (`project defs`). *Why:* the
    person's question. "Hint" stays the word of plan § 4, H. *Amended
    2026-12-22:* H's word is "validation", and "hint" stays the
    word of a help line on the page
    ([ADR 0038](0038-validation-is-information-you-ask-for.md)).

## Alternatives not chosen

- **Keep the tables, the writer's code and the match side by side**: three
  homes for one question. It is how the source came to be refused.
- **A missing row means the engine cannot take it** (ADR 0027 decisions 24
  and 25): it turns a gap in femkit's tables into a refusal the person
  meets, and it predicts the engine without a run.
- **A row only once a run has measured it**: the same refusal, for another
  reason.
- **The writer's code decides body or boundary**: a rule of the engine's
  input written in code, unseen in the data, and repeated in every engine's
  writer.
- **A file of femkit's keys beside the schemas** (a first draft's
  `terms/`): a second home of each key's declaration.
- **The mesh recipe's rows in each engine**: the same rows repeated for
  every engine that reads one mesher's mesh.
- **A check of the translation's own after prep** (a first draft's `study
  validate`): the outcomes are shown before prep by `study match`, and
  what a person may ask to be reported after prep is a validation's, plan
  § 4, H's ([ADR 0038](0038-validation-is-information-you-ask-for.md)).
- **`takes` kept, and the code checked against it**: what a script reads
  written twice. Handing a stage only what was found makes a missed read
  fail as loudly.
- **A sub-namespace per engine, `defs.elmer`**: a script written for one
  engine would fail for another.
- **The person adding keys of their own to femkit's**: not needed. Their
  definitions reach an engine through the keys that name them.

## Departures from the earlier tool

1. **An engine-neutral layer.** The earlier tool chooses the engine first
   and writes every setting in its words, from one catalogue. femkit's study
   names no engine ([ADR 0025](0025-one-engine-per-study-observables-after.md)),
   so the keys and a map per engine exist. This is the person's change of
   requirement, not a measured failure of the earlier way.
2. **A key one engine does not read.** The earlier tool fails a test for
   any field that does not change what the engine reads. femkit keeps that
   test for every row it writes, and for a key that no engine reads. It
   lets one engine leave a key out, with a note in the input, because one
   study is written once for every engine (the person, 2026-12-03:
   "explicit warning/notes of what is done").
3. **Layout that depends on answers.** The earlier tool builds such a
   section in code. femkit's rows carry `when` and compound choices, so the
   grammar decides nothing, and what data cannot say is a hook the row
   governs. No failure of the earlier way is measured. It follows the
   person's direction (2026-12-03): "data/config driven, scriptable
   translation between layers" for all of prep. Two engines share one key,
   and only data can be held to completeness by one test.
4. **The order of a section's lines.** The earlier tool's engine declares
   what its layout holds and in what order. femkit writes a section's lines
   in one order the match gives for every engine
   ([`translation.md`](../contracts/translation.md) § 7), and follows a
   declared order of keys only where an input holds one, as NGSolve's
   tables do. Elmer reads a keyword by its name, wherever it stands in its
   section, so no answer changes; no failure of the earlier way is
   measured.
5. **Kept as it is**: the earlier tool checks its rows when its catalogue
   loads; a row with no translation carries its reason; and a setting not
   written is a line "not written", with its reason, in the input itself.

## Consequences

- **Data.** `femkit/data/engines/<engine>/` holds `engine.toml` and
  `formulations/<formulation>.toml`. Elmer's `[plan]`, `[parser]` and
  `[inputs.*]` leave its environment file, which keeps `engine` and how it
  is installed. Its map has a row for every key at every level its routes
  keep, its sources among them. Converters' `hands` become `keeps`, in
  level names; each mesher declares `keeps` and its recipe rows, the
  `given` mesher's `left_out`. `stages.toml`'s engine filler reads
  `engine.toml`.
- **Code.**
  - The map's schema model and its loader, in `definitions/`, checked at
    load.
  - Elmer's `write` becomes its grammar.
  - The match is the map applied to a case (`models`), and `solvers` reads
    `engine.toml`'s formulations.
  - The static reader, `engines/person/functions.py`, reads whole files and
    the project's own modules, and finds chains of names.
  - `project.definitions` is one module, bound by one function. The values
    document is defined in `engines/stages/documents.py`.
  - `femkit project defs` (it reads) and `femkit project stubs` (it changes
    files), with their rows in `groups.toml`'s `project` group.
- **Contracts**, brought to it with the build:
  - [`framework.md`](../contracts/framework.md): § 1's exception for
    translation.md, § 2's row, rules 4 and 6, and § 5's rows, in this
    change; § 6's lists with the build;
  - [`models.md`](../contracts/models.md) §§ 3 (the module), 5.2 (`case`,
    `takes`, `not-taken`), 5.3 (a case holds of its component the values
    its script reads, as the static reader finds them, so a script reading
    one more definition makes the case and its stages anew), 6 (abilities
    become the map; `case match` and
    `study match`), 7, 9.1 (what the grammar is handed), 10.1 (fidelity with
    `left_out` and unchecked lines), 11.1, 12 and 13;
  - [`geometry.md`](../contracts/geometry.md) §§ 2–3 (the JSON of inputs and
    `[inputs.definitions]` give way to `defs`; the script is read without
    running it); [`mesh.md`](../contracts/mesh.md) § 3 (`keeps`; the
    recipe's rows on the meshers);
  - [`definitions.md`](../contracts/definitions.md) §§ 1, 2.2, 4; [`envs.md`](../contracts/envs.md) § 3.2
    (the tree, the loader's rules, the environment file's keys, the plan's
    home);
  - [`workflow.md`](../contracts/workflow.md) §§ 2.1 (the engine filler),
    2.4 (a translator reads no `defs.engine`), 4–5 (identity from the values
    read), 6–7 (`study match` as a held-back solve's next step) and 10 (the
    values read, handed alone);
  - [`projects.md`](../contracts/projects.md) §§ 2 (`.femkit/python/` in
    every project), 4 (the references of an observable's `takes`) and 5
    (origin and map key);
  - [`materials.md`](../contracts/materials.md) § 8,
    [`core.md`](../contracts/core.md) § 11, [`envs.md`](../contracts/envs.md),
    [`api.md`](../contracts/api.md), [`web.md`](../contracts/web.md) § 8.3
    (the editor offering `defs` names) and
    [`testing.md`](../contracts/testing.md) (the load check and the map's
    tests);
  - the electrostatics science document's § 3 (decision 10).
- **design.md** gets its settled-choice line, and plan § 4, T, its item "The
  map", in this change.
- **The person's files.** The templates' geometry scripts read `defs`. The
  components' `[inputs.definitions]` and the observables' `takes.definitions`
  and `takes.groups` go. The demos are refreshed. The manual's chapters 3,
  4, 5 and 7 change with the build.
- **Tests**: every map loads; a changed value changes the input; no key
  that no engine reads; each checked row's run; the static reader's new
  findings.
