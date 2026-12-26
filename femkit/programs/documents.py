"""The documents a stage's programs are handed and leave (geometry.md §§ 2–5; mesh.md §§ 1–3;
workflow.md § 2; jobs.md §§ 2, 5.1; models.md § 9.1): each defined once, here, with its `schema` number — built and
checked by this module, written and read through it by every program that runs inside an
environment.

Standard library only, the message renderer (`sentence`, core.md § 12) and how femkit writes a
moment (`clock`, core.md § 1): it travels with each femkit program that runs in a job, in femkit's
zip, and every program and femkit's control process import it by one name,
`femkit.programs.documents` (framework.md §§ 1, 1.1; jobs.md § 1.1); femkit's control process builds
a document with `make` and writes it with its own writer (`core.persist`), and checks one it reads
with `check`. Beside the documents lie the monitor's closing record, how long the run script waits
for it, and the names a job's start and wall are exported under (`CLOSED`, `MONITOR_CLOSE`,
`JOB_STARTED`, `WALL`; jobs.md § 4.3); the two ways a loop runs (`LOOPS`: `RUN_OF_SETS`, `OWN_LOOP`;
definitions.md § 4); what a check is handed beside its documents: the command's exit status
(`COMMAND_STATUS`; jobs.md § 4, block 12); a set's words, the code of a run short of done and its
sentence, which a run of sets' close and the status of a loop the engine runs say in a run's verdict
(`SET_SHORT`, `short_of_done`; jobs.md § 5.6); and the words every reader says a run's progress in:
where a solve is (`where_said`, `progress_said`) and a loop's count (`counted_said`; jobs.md §§ 4.3,
5.6).

The documents, each `{"schema": <its number>, …}` — 1, but where `SCHEMAS` names another — and
the fields below:

- `inputs` — `inputs.json`, the values a component's geometry script reads, as its stage's record
  holds them (geometry.md § 2; workflow.md § 4), schema 3: `defs`, each by its name under `defs` — a
  length under `frame`, in the frame's unit; an angle in degrees; a number as itself;
- `defs` — `values.json`, the values document: what a script of the person's reads through `defs`
  (translation.md § 9), derived from its stage's record when prep writes the folder and never a part
  of it (workflow.md § 4): `sets`, each set of the case's loop — one, unnamed, where it has none — with
  its `name` and its `defs`, each name a script reads under `defs`, a table of names an object, a
  complex number `{"complex": [real, imaginary]}`;
- `contract` — `contract.json`, what the geometry stage's check is handed (geometry.md § 3): the
  frame's `dimension`, the `groups` it promises, each with its dimension, and `mesh`, the geometry
  order of the mesh the script writes too where the contract declares one (null where it does
  not); the check writes the geometry's shapes as BREP always (mesh.md § 3), schema 3;
- `groups` — `groups.json`, what the geometry stage's check observed (geometry.md § 5), schema 5:
  the frame's `dimension`; each promised group's `dimension` and its `pieces` — the geometry's
  entities in it, each by its dimension and tag, with its `centre`, three coordinates in the
  frame's unit, and its `measure`, its length, area or volume, 0 for a point, as Gmsh reads them
  from the geometry, for the carry of the groups onto Netgen's shapes (mesh.md § 3), and, for a
  piece of the frame's dimension, a body, its `faces`, each by its tag: those on its surface and
  those embedded in it (geometry.md § 5.1); `unpromised`, each group the script made that the
  contract does not promise, alike with its name;
- `recipe` — `recipe.json`, what the mesh stage is handed (mesh.md §§ 1, 2), schema 3: the
  frame's `dimension` and promised `groups`, the recipe resolved in the frame's unit — `size`,
  `order`, `growth` (null where unset) and `sizes` — and `options`, the stage's own mesher's table
  of the recipe, as written;
- `regions` — `regions.json`, a mesher's region map (mesh.md § 2), schema 2: each group's
  `dimension` and its number of `elements`;
- `handed` — `handed.json`, what a conversion is handed (geometry.md § 5.1; mesh.md § 3), schema 2: the
  frame's `dimension`, the `groups` it hands the engine, each with its dimension, the levels at which
  its converter keeps a piece two of them share in each, `keeps_shared`, and the converter, `tool`;
- `report` — `report.json`, the engine's mesh report (mesh.md § 3), schema 3: each handed
  group's `regions` as the engine names them — Elmer's whole numbers, NGSolve's region names —
  and its number of `elements` there;
- `on_groups` — `on_groups.json`, what the solve's groups check holds to the built geometry
  (geometry.md § 5.1, item 4), derived from the solve's writer input when prep writes the folder and
  never a part of its record (workflow.md § 4): the frame's `dimension`; each group the input states
  something on, with its level (`groups`); the `properties` the formulation reads; and `sets`, each
  set of the case's loop — one, unnamed, where it has none; in a run of sets, each set's folder holds
  its own, that set alone (jobs.md § 5.6) — with its `name`, each value that fixes
  an unknown, by the unknown's name, on each group, `fixed`, and each property's value on each group a
  material fills, `filled`, each value in SI with its unit (`VALUED`);
- `parameters` — `parameters.json`, schema 3, each parameter of a solve's form as asked: its
  `handle`, the `section` and `keyword` the engine names it by, its `default` and what is `asked`;
- `status` — a solve's `status.json`, the run-status record its engine's parser's status writes
  (models.md § 9.1), schema 2: `outcome`, `exit`, `reason` — a sentence's data, null where it did
  not fail — `steps`, `iterations`, `converged`, `used`, `norm`;
- `read` — `read.json`, what a parser's read is handed, schema 2: the formulation's `field` and its
  `unit`, the frame's `dimension`, the standard `form` it gives, and its provenance, `attributes` —
  the study, the case's point as data (`POINT`), never its ID, and the engine;
- `observe` — `observe.json`, what femkit's observe program is handed (models.md § 10.1), schema 8:
  what its part declares (workflow.md § 4) — each observable's `function`, its declared `type` and
  `unit`, and each of its `dims` with the unit it is declared in; `sets`, each set of the case's
  loop — one, unnamed, for a case with none — with `defs`, each value its script reads there but
  those its engine was given, in the values document's form, which the stage's record holds; and
  `loop`, each dimension of the loop in order, each coordinate on it in order — a group stepping
  together's axes in the order `[together]` lists them — with its values in SI and the unit its axis
  is written in (models.md §§ 3, 10.1); its provenance, `attributes` — the study, the case's point
  as data (`POINT`) and the engine, held once (workflow.md § 4) — and its part; never the one store's
  spelling of them, a shape, a unit's SI spelling, a description, an attribute's name, which are
  femkit's code; never its program's time limit, which its zip hands it, nor the name of its run's
  record of what it took, a run fact its program is handed as `{shared}` (workflow.md § 4;
  framework.md § 7.1);
- `attributes` — `attributes.json`, derived from a read's or an observe stage's documents, its case's
  point and an observe stage's part's file when prep writes the folder, no part of its record
  (workflow.md § 4): the attributes the one store writes on the file, `file` — its shape and its
  provenance, the case's point spelt in its file's form — on each observable, `variables`, and on each
  coordinate, `coordinates`, each a table by the store's names (models.md § 3, "One vocabulary");
- `returned` — a run's `returned.json`, what a read's, a translator's or an observe program's
  functions returned, schema 2: each `refused`, what, and why as a sentence — its template and its
  values (`SENTENCE`) — so femkit reads it back whole;
- `shared` — a run's `shared.json`, written by the opener as the run opens (jobs.md § 4.1):
  each share's `folder`, the `run` it was read in by its path from this run, its `file` and its
  `sha256`, whether `--from` named it (`named`), the run whose record it was read `through`, and
  the name it was `placed` under in the run, its link's name (`in_run`);
- `checked` — a run's `checked.json`, a stage's check's verdict (jobs.md §§ 2, 5.1), schema 4:
  `passed`, its `reason`, a code and its sentence (`CODED`), null when passed, and the `warnings` a
  passed run carries, each its `code` and its `sentence`;
- `before` — a run's `before.json`, the verdict of the program its request runs before its command
  (jobs.md §§ 2, 5.1): `passed`, and its `reason`, null when passed, else a code and its sentence;
- `outputs` — a run's `outputs.json`, written by a stage's check when it passed (jobs.md § 2):
  `files`, each output the stage wrote, by its path from the run — a folder's file by file — with
  its SHA-256;
- `ended` — a run's `ended.json`, written by its run script (jobs.md §§ 4, 5.1), schema 2: the
  command's exit `status`, or the script's own; the `time`; and its `reason`, null where there is
  none, else a code and its sentence, as a verdict's warning is (`CODED`);
- `finished` — a run's `finished.json`, written at its end by the one reader of "finished" where
  the run finished (jobs.md § 5.2): the `time`;
- `install` — the install of its environment a run entered, which the opener reads from the
  prefix's manifest and hands back, and the run script adds to `started.json` as `install` (jobs.md
  §§ 4, block 8; 4.1; 5.1): the manifest's `install_fingerprint`, `lock_sha256` and `version`, each
  by the manifest's own name (envs.md § 4.3), and `why`, null; or, where none was read, each null
  and `why` none was, a sentence (`SENTENCE`);
- `sets` — a run of sets' `sets.json`, its index (jobs.md § 5.6): each set's `name`, in order, and,
  for one taken over, the run it was computed in, `taken_from`;
- `progress` — a solve's `progress.json`, where it is, written whole by its monitor each time that
  moves (jobs.md § 4.3): when it was read, `time`; the solver phase underway, `phase`, or the one
  an error ended, how many are done, `phases_done`, and the last one done, `last_done` (`WHERE`); the
  last `iteration`, its `solve` — null where the engine has not named it yet —, its `n` and its
  `residual`; for a loop, the `set` it read — the set underway, else the last that ended; where a
  wall is enforced, the moment it falls, `wall`; and the `warning` once given, a sentence;
- `reading` — a solve's `reading.json`, the monitor's record of its reading, which the parser's
  reading pass reads on from and writes whole at each wake (`parsing.py`'s `progress` command;
  jobs.md § 4.3): each `folder` read, how far its `log` and its `messages` were read, in bytes;
  where it is, as `progress` holds it (`WHERE`); whether it reached its end, `done`; its first
  `error`, a sentence; whether it `ended` and whether it `ended_well` — reached its end without an
  error —; when it began, `began_at`, and when it ended, `ended_at`, where the engine's records
  hold the time; and what the parser carries to its next pass, `carry`, in its own words.

A program checks only a document's shape — its keys and the kind of each value; what a value
may be is checked where the person wrote it (`project check`), before anything runs. A document of
another schema than its kind's is refused before its shape is read, naming the schema it states
and the one read (models.md § 2). A sentence a program says — a stop, a verdict's reason, a refused
value's why — is made by the message renderer and written as its `data`: its template and each
value by its name, which femkit reads back whole (`Sentence.of`, core.md § 12).

Beside the documents lie a group's levels, the one closed list of how many dimensions a group lies
below its component's frame — `body`, `boundary`, `two_below`, `three_below` (`LEVELS`,
translation.md § 4) — and their one reader, a group's level from its dimension and the frame's
(`placed`, geometry.md § 5), by how far below the frame's it lies (`codimension`), and its inverse,
the dimension of a level in a frame (`dimension_of`): for every writer, conversion and mesher, in a
job or in femkit's process, and for the map's schema model, the formulations' `levels`, the meshers'
and the converters' `keeps`, which read the words here. Beside them, the one way a message calls a
group (`called`, translation.md § 4): by its level, a body or a face; below that by its own
dimension, an edge or a point — and the one way it calls a group's elements (`elements_called`).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import traceback

from femkit.core import clock
from femkit.core.sentence import Sentence, count, lines, numeral, say, spoken

#: The monitor's closing record, which the run's state reads (jobs.md §§ 4.3, 5.2).
CLOSED = "[MONITOR] job ended"
#: The job's start in epoch seconds, and its wall in seconds counted from it, as the run script and
#: its walk export them (jobs.md § 4, blocks 3 and 9), and the monitor reads them.
JOB_STARTED = "FEMKIT_JOB_STARTED"
WALL = "FEMKIT_WALL_S"
#: How long the run script's exit trap waits for the monitor's closing lines, in seconds (jobs.md § 4,
#: block 5); the monitor's reading as it closes takes half of it at most, so they come within it.
MONITOR_CLOSE = 10
#: The two ways a case's loop runs (definitions.md § 4), as an engine's route, a solve's request and
#: the run script name them: `femkit`, a run of sets, each set its own engine run; `engine`, the
#: engine's own, every set in one engine run.
RUN_OF_SETS, OWN_LOOP = "femkit", "engine"
LOOPS = (RUN_OF_SETS, OWN_LOOP)


def schema(kind: str) -> int:
    """The schema ``kind``'s documents are written and read under."""
    return SCHEMAS.get(kind, 1)


class Malformed(ValueError):
    """A document that is not of its kind's shape, with what is wrong: its sentence (core.md § 12)."""

    def __init__(self, sentence: Sentence):
        super().__init__(sentence)
        self.sentence = sentence


# A shape: `int`, `float` (any finite number), `str`, `bool`; `None` (null); a tuple, one of its
# shapes; a list of one shape, a list of it; `Each(shape)`, an object keyed by names, each value of
# the shape; a dict, an object with exactly those keys.
class Each:
    def __init__(self, shape):
        self.shape = shape


NUMBER = float
#: Each document's name, its one home, beside its shape (`SHAPES`): every program and femkit's own
#: process name a document by these. What a stage is handed: the geometry's inputs and its contract,
#: a meshing's recipe — with its own tool's options, as the recipe writes them, by the tool's own
#: names (mesh.md § 1) — the groups a conversion hands its engine, a solve's group names and its
#: parameters, a read's, a translate stage's and an observe stage's own (workflow.md § 4). What a
#: stage's programs leave: the groups a built geometry holds, a mesher's region map, an engine's mesh
#: report, a solve's run-status record.
INPUTS, CONTRACT, RECIPE, HANDED, PARAMETERS, READ, TRANSLATE, OBSERVE = (
    "inputs", "contract", "recipe", "handed", "parameters", "read", "translate", "observe")
#: What the solve's groups check holds to the built geometry: derived from the solve's writer input as
#: prep writes the folder, no part of its record (geometry.md § 5.1, item 4; workflow.md § 4).
ON_GROUPS = "on_groups"
#: An observe stage's attributes document: the one store's attributes of what it writes, derived as
#: prep writes the folder from its `observe` document and its part's file, no part of its record
#: (workflow.md § 4).
ATTRIBUTES = "attributes"
#: The values document, what a script of the person's reads through `defs` (translation.md § 9):
#: derived from its stage's record as prep writes the folder, no part of it (workflow.md § 4).
DEFS = "defs"
#: Two of femkit's tables under `defs`, by the names the layout's `[defs]` gives them
#: (translation.md § 9): a geometry's lengths in its frame's unit, and what the engine was given —
#: named here once for the programs in a job, which read the values document by them, and for
#: femkit's own process.
FRAME, ENGINE = "frame", "engine"
#: Where a stage's folder holds each zip module of the project's its script imports, by its name,
#: `modules/<name>.zip`, which femkit's program for the script puts on Python's path (models.md § 2).
MODULES = "modules"
GROUPS, REGIONS, REPORT, STATUS = "groups", "regions", "report", "status"
#: The records a stage's run holds (jobs.md §§ 2, 5.1), each a document of this module's: its
#: check's verdict and, when passed, each output's SHA-256, each written by `judged`; what its
#: program's functions returned; what it shared, written by the opener; how it ended, written by its
#: run script; where it finished, the one reader of "finished"'s answer; and the verdict of what its
#: request runs before its command, written by that program (`before_judged`) — named here once, for
#: the programs beside it and for femkit, which reads its run's catalogue and its run's records by
#: them.
CHECKED, OUTPUTS, RETURNED, SHARED, ENDED, FINISHED, BEFORE = (
    "checked", "outputs", "returned", "shared", "ended", "finished", "before")
#: A run of sets' index, written by its run as it starts and at its end (jobs.md § 5.6).
SETS = "sets"
#: Where a run of sets' stage folder holds each set's input, `sets/<name>/`; its run holds it in
#: `<name>/` (jobs.md § 5.6).
SET_INPUTS = "sets"
#: The install of its environment a run entered, which the opener hands the run script for
#: `started.json` (jobs.md §§ 4, block 8; 4.1): a run's record with no file of its own.
INSTALL = "install"
#: Where a solve is, written by its monitor; and the monitor's record of its reading, which the
#: parser's reading pass reads on from (jobs.md § 4.3; models.md § 9.1).
PROGRESS, READING = "progress", "reading"
#: The records a run holds each in a file of its own, which the run's catalogue names
#: (`femkit/data/jobs/files.toml`).
FILED = (CHECKED, OUTPUTS, RETURNED, SHARED, ENDED, FINISHED, SETS, BEFORE, PROGRESS, READING)
#: Every record a run holds, the run's own and never its stage's (models.md § 9.4): those in files
#: of their own, and the install it entered, which its start record holds.
RECORDS = (*FILED, INSTALL)
#: The schema each kind's documents are written and read under, where it is not 1 (models.md § 2).
SCHEMAS: dict[str, int] = {INPUTS: 3, CONTRACT: 3, GROUPS: 5, RECIPE: 3, REGIONS: 2, REPORT: 3, HANDED: 2,
                           PARAMETERS: 3, CHECKED: 4, OBSERVE: 9, READ: 2, RETURNED: 2, STATUS: 2, ENDED: 2}
#: The variable a check is told the command's exit status in (jobs.md § 4, block 12).
COMMAND_STATUS = "FEMKIT_COMMAND_STATUS"
PIECE = {"dimension": int, "tag": int, "centre": [NUMBER], "measure": NUMBER}
#: A piece of the frame's dimension, a body, with its faces, each by its tag: those on its surface and
#: those embedded in it (geometry.md §§ 5, 5.1).
BODY_PIECE = {**PIECE, "faces": [int]}
#: A sentence as a document holds it (`Sentence.data`, core.md § 12): its template, and each value by
#: its name as its pieces, each a text set apart or not.
SENTENCE = {"template": str, "values": Each([{"text": str, "apart": bool}])}
#: A code and its sentence, as a verdict's warning holds it, and a run's reason for how it ended
#: (jobs.md § 5.1).
CODED = {"code": str, "sentence": SENTENCE}
DIMENSIONS = Each(int)   # each group by name, with its dimension
#: A value the solve's groups check compares, in SI, with its unit: a real number, or a complex one
#: `{"complex": [real, imaginary]}` (geometry.md § 5.1, item 4).
VALUED = {"value": (NUMBER, {"complex": [NUMBER]}), "unit": str}
#: Any JSON value of finite numbers: a value a script reads under `defs`, whatever its table holds.
ANY = object()
#: What a script reads under `defs` at one set, by name (translation.md § 9).
NAMED = Each(ANY)
#: A table of the one store's attributes, each by the store's name (models.md § 3).
STORED = Each(str)
#: A case's point as a stage's record holds it, data (models.md § 3): each axis that makes cases, by its
#: address, with its value as the case holds it — a quantity exact in its dimension's canonical units,
#: or a dataset's name or a plain number's exact text as itself (models.md § 5.3).
POINT = Each(({"value": str, "dimension": Each(int)}, str))
#: What a read's, a translate stage's or an observe stage's file says it applies to, as its record
#: holds it (workflow.md § 4).
PROVENANCE = {"study": str, "point": POINT, "engine": str}
#: The same, of a stage that brings a part, a translator or an observables part, with that part, by its
#: address (workflow.md § 4).
BROUGHT = {**PROVENANCE, "part": str}
#: A standard form's declaration, its row's `form`, as a stage's record holds it (workflow.md § 2.2):
#: each field a name, a table of names with their units, or none — the groups of a form whose values
#: lie in none.
FORM = Each((str, Each(str), None))
#: What a script of the person's reads under `defs` at each set of its case's loop — one, unnamed,
#: where it has none (translation.md § 9).
VALUE_SETS = [{"name": (str, None), "defs": NAMED}]

#: An iteration, as the reading pass gives the last one: its solve, none where the engine has not
#: named it yet — the run-status record's each name theirs (models.md § 9.1).
ITERATION = {"solve": (str, None), "n": int, "residual": NUMBER}
#: Where a solve is, as its monitor's records hold it (jobs.md § 4.3): the solver phase underway, or
#: the one an error ended; how many are done, and the last of them; the last iteration.
WHERE = {"phase": (str, None), "phases_done": int, "last_done": (str, None), "iteration": (ITERATION, None)}
#: Each document's shape, by its name.
SHAPES = {
    INPUTS: {"defs": NAMED},
    DEFS: {"sets": VALUE_SETS},
    CONTRACT: {"dimension": int, "groups": DIMENSIONS, "mesh": (int, None)},
    GROUPS: {"dimension": int, "groups": Each({"dimension": int, "pieces": [(PIECE, BODY_PIECE)]}),
             "unpromised": [{"name": str, "dimension": int, "pieces": [(PIECE, BODY_PIECE)]}]},
    RECIPE: {"dimension": int, "groups": DIMENSIONS, "size": NUMBER, "order": int, "growth": (NUMBER, None),
             "sizes": Each(NUMBER), "options": Each(ANY)},
    REGIONS: {"groups": Each({"dimension": int, "elements": int})},
    HANDED: {"dimension": int, "groups": DIMENSIONS, "keeps_shared": [str], "tool": str},
    REPORT: {"groups": Each({"regions": [(int, str)], "elements": int})},
    ON_GROUPS: {"dimension": int, "groups": Each(str), "properties": [str],
                "sets": [{"name": (str, None), "fixed": Each(Each(VALUED)), "filled": Each(Each(VALUED))}]},
    PARAMETERS: {"rows": [{"handle": str, "section": str, "keyword": str, "default": (str, None),
                           "asked": (str, None)}]},
    STATUS: {"outcome": str, "exit": (int, None), "reason": (SENTENCE, None),
             "steps": [{"name": str, "time": (NUMBER, None)}],
             "iterations": [{**ITERATION, "solve": str}],
             "converged": Each((bool, None)), "used": Each(str), "norm": Each(NUMBER)},
    READ: {"field": str, "unit": str, "dimension": int, "form": FORM, "status": str, "attributes": PROVENANCE},
    TRANSLATE: {"function": str, "form": FORM, "file": str, "sets": VALUE_SETS, "attributes": BROUGHT},
    OBSERVE: {"observables": Each({"function": str, "type": str, "unit": str, "dims": Each(str), "line": (int, None)}),
              "sets": VALUE_SETS,
              "loop": [{"dimension": str, "coordinates": [{"name": str, "values": [(NUMBER, str)], "unit": str}]}],
              "solve": str,
              "attributes": BROUGHT},
    ATTRIBUTES: {"file": Each((str, int)), "variables": Each(STORED), "coordinates": Each(STORED)},
    RETURNED: {"refused": [{"what": str, "why": SENTENCE}]},
    SHARED: {"shares": [{"folder": str, "file": str, "run": str, "sha256": str, "named": bool,
                         "through": (str, None), "placed": (str, None)}]},
    CHECKED: {"passed": bool, "reason": (CODED, None), "warnings": [CODED]},
    BEFORE: {"passed": bool, "reason": (CODED, None)},
    OUTPUTS: {"files": Each(str)},
    ENDED: {"status": int, "time": str, "reason": (CODED, None)},
    FINISHED: {"time": str},
    SETS: {"sets": [{"name": str, "taken_from": (str, None)}]},
    PROGRESS: {"time": str, **WHERE, "set": (str, None), "wall": (str, None), "warning": (SENTENCE, None)},
    READING: {"folders": [{"folder": str, "log": int, "messages": int, **WHERE, "done": bool,
                           "error": (SENTENCE, None), "ended": bool, "ended_well": bool, "began_at": (str, None),
                           "ended_at": (str, None), "carry": Each(ANY)}]},
    INSTALL: {"install_fingerprint": (str, None), "lock_sha256": (str, None), "version": (str, None),
              "why": (SENTENCE, None)},
}
#: The kinds of document a stage may be handed, and its record holds: every kind but a run's records,
#: which are the run's own, never the stage's (models.md § 9.4) — read by the stage record's model
#: (`identity.Documents`) and by the check of the stage kinds' documents (`catalogue`).
STAGE_DOCUMENTS = tuple(k for k in SHAPES if k not in RECORDS)
#: The key of the install document that says why none was read; each other key is the manifest's own
#: name for what it holds, read by that name (`INSTALL`; envs.md § 4.3).
WHY = "why"
#: The keys of an environment's manifest the install a run entered is: each of the install
#: document's but `WHY`, the opener reading these alone. The envs domain's model of the manifest
#: names them (`envs/records.py`, `Manifest`); a run cannot import it, and a basic test holds the
#: opener's reading to that model over the same file (framework.md § 5).
INSTALL_KEYS = tuple(k for k in SHAPES[INSTALL] if k != WHY)


def make(kind: str, **fields) -> dict:
    """A document of ``kind`` holding ``fields``, under its kind's schema, checked; Malformed,
    naming what is wrong."""
    return check(kind, {"schema": schema(kind), **fields})


def check(kind: str, document) -> dict:
    """``document`` itself when it is of ``kind``'s shape under its kind's schema; Malformed
    otherwise: one of another schema naming the schema it states and the one read, any other naming
    the first place that is not of the shape."""
    current = schema(kind)
    stated = document.get("schema") if isinstance(document, dict) else None
    if isinstance(stated, int) and not isinstance(stated, bool) and stated != current:
        raise Malformed(say("the {kind} document is schema {stated}; this program reads schema {current}", kind=kind,
                            stated=stated, current=current))
    wrong = _wrong(document, {"schema": int, **SHAPES[kind]}, kind)
    if wrong is not None:
        raise Malformed(say("not a {kind} document of schema {current}: {wrong}", kind=kind, current=current,
                            wrong=wrong))
    return document


def read(path: str, kind: str) -> dict:
    """The document of ``kind`` at ``path``; Malformed when it is missing, is no JSON, or is not
    of the shape."""
    try:
        with open(path, encoding="utf-8") as f:
            document = json.load(f)
    except (OSError, ValueError) as exc:
        raise Malformed(say("{file} does not read: {why}", file=os.path.basename(path),
                            why=Sentence.plain(str(exc)))) from None
    return check(kind, document)


def write(path: str, kind: str, document: dict) -> None:
    """The one writer of a program's documents: checked, then written whole or not at all
    (`write_bytes`), with sorted keys, two-space indent and a final newline, as femkit writes JSON
    everywhere."""
    check(kind, document)
    write_bytes(path, (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8"))


def write_bytes(path: str, data: bytes) -> None:
    """The one writer of every file a program run inside an environment makes — a document, a
    program's source (framework.md § 1): written whole or not at all, to a name beside it, renamed
    into place."""
    part = f"{path}.part"
    with open(part, "wb") as f:
        f.write(data)
    os.replace(part, path)


#: The codes a check refuses with, each a reason's kind, which a reader tells apart by its code and
#: never by its words (jobs.md § 5.1): its command did not exit 0; a document or a call not of its
#: shape; a file it holds to not written; a file that does not open; a group a mesh, a report or a
#: geometry does not hold by the one rule of a mesh's groups (`mesh_report.held`); a geometry holding pieces
#: above its frame's dimension; a value its program refused. Each program's own codes beside it.
COMMAND_EXITED, MALFORMED, NOT_WRITTEN, UNREADABLE, NOT_HELD, ABOVE_FRAME, REFUSED = (
    "command-exited", "malformed", "not-written", "unreadable", "not-held", "above-frame", "refused")


#: A set's words, in the order of `set.toml`'s rows (jobs.md § 5.6), in which a run of sets' close
#: and the status of a loop the engine runs say each set; and the code of a run's verdict where a set
#: is short of done — failed, not done or not run.
SET_DONE, SET_FAILED, SET_NOT_DONE, SET_RUNNING, SET_NOT_RUN = "done", "failed", "not done", "running", "not run"
SET_SHORT = "set-short"


def not_reached() -> Sentence:
    """Why a set that never started is not run, once its run ended (jobs.md § 5.6, row 5)."""
    return say("the run ended before it reached this set")


def short_of_done(words: "list[tuple[str, str, Sentence | None]]") -> Sentence | None:
    """Why a run is short of done, from each set's name, word and why, in order (jobs.md § 5.6): the
    first set short of done, its word and why, and, where more than one is, how many of all; None once
    every set is done. The one sentence, for a run of sets and a loop the engine runs."""
    short = [(name, w, why) for name, w, why in words if w != SET_DONE]
    if not short:
        return None
    name, w, why = short[0]
    if len(short) > 1:
        return say("{set}: {word} -- {why}; {short} sets short of done", set=name, word=w,
                   why=why or say("it did not end"), short=say("{k} of {n}", k=len(short), n=len(words)))
    return say("{set}: {word} -- {why}", set=name, word=w, why=why or say("it did not end"))


def coded(code: str, sentence: Sentence) -> dict:
    """A code and its sentence as a document holds them (`CODED`): a check's reason, a warning, how a
    run ended."""
    return {"code": code, "sentence": sentence.data()}


def judged(checked: str, outputs: str, reason: "tuple[str, Sentence] | None", files: list[str],
           warnings: tuple[tuple[str, Sentence], ...] = ()) -> None:
    """A stage's check's two records (jobs.md §§ 2, 5.1): when ``reason`` is None, each of
    ``files`` — the stage's outputs, by their paths as given, a folder by each file in it — with its
    SHA-256, into ``outputs``, each made read-only; then the verdict into ``checked``, passed with
    its ``warnings``, each its code and its sentence, or failed with ``reason``, its code and its
    sentence — each sentence written whole, its template and its values (core.md § 12) — a check
    never passing a run whose command did not exit 0 (`command_status`), `command-exited`. The
    verdict is written last, so a passed one is never read without what it recorded."""
    if reason is None and command_status():
        reason = (COMMAND_EXITED, say("the command exited {status}", status=command_status()))
    if reason is None:
        every = [f for given in files for f in files_of(given)]
        write(outputs, OUTPUTS, make(OUTPUTS, files={f: sha256(f) for f in every}))
        for f in every:   # what a workflow shares is never changed where it was made (jobs.md § 2)
            os.chmod(f, os.stat(f).st_mode & ~0o222)
    write(checked, CHECKED, make(CHECKED, passed=reason is None, reason=coded(*reason) if reason is not None else None,
                                 warnings=[coded(code, said) for code, said in warnings] if reason is None else []))


def before_judged(path: str, reason: "tuple[str, Sentence] | None") -> int:
    """The verdict of a program a request runs before its command, written whole into ``path``, its
    `before.json` (jobs.md §§ 2, 5.1): passed, or failed with ``reason``, its code and its sentence;
    and the status it exits with, 0 when it passed, else 1, the reason its last line (`stop`)."""
    write(path, BEFORE, make(BEFORE, passed=reason is None, reason=coded(*reason) if reason is not None else None))
    return 0 if reason is None else stop(reason[1])


def _carried(exc: BaseException) -> Sentence | None:
    """The sentence an exception carries: a malformed document's, or that of an exception raised with
    one; none for any other."""
    held = getattr(exc, "sentence", None) or (exc.args[0] if exc.args and isinstance(exc.args[0], Sentence) else None)
    return held if isinstance(held, Sentence) else None


def said(exc: Exception) -> Sentence:
    """What an exception a program meets says, as a sentence: the one it carries, whole (`_carried`);
    any other in its own words, set apart nowhere."""
    return _carried(exc) or Sentence.plain(str(exc))


def ended(exc: BaseException) -> Sentence:
    """What ended a program's work, as its run's records keep it: the sentence its exception
    carries, whole (`_carried`); else the exception's own line, its type before its words, set apart
    nowhere."""
    return _carried(exc) or Sentence.plain("".join(traceback.format_exception_only(exc)).strip())


def reason_of(problems: "list[tuple[str, Sentence]]") -> "tuple[str, Sentence] | None":
    """The one reason a check's problems give, each its code and its sentence (core.md § 12: several
    problems, several sentences): none for none; else the first problem's code, and each its own
    sentence, `; ` between them — one alone itself (`lines`)."""
    return (problems[0][0], lines([s for _, s in problems], "; ")) if problems else None


def install_said(install: dict) -> Sentence:
    """An install document in words (`INSTALL`), the one way the opener's line and `case show` say it
    (jobs.md §§ 4.1, 5.1; workflow.md § 7): its version, its install fingerprint and its lock's
    SHA-256, each as it is given — the opener's whole, `case show`'s shortened as it shortens every
    SHA-256 — or, where none was read, why."""
    if install[WHY] is not None:
        return say("none read: {why}", why=Sentence.of(install[WHY]))
    return say("version {version}, install fingerprint {fingerprint}, lock {lock}", version=install["version"],
               fingerprint=install["install_fingerprint"], lock=install["lock_sha256"])


def where_said(progress: dict, running: bool = True) -> Sentence:
    """Where a solve is, from its monitor's record ``progress`` (`PROGRESS`), in words — the one way
    the monitor's line, a running run's words and `case show` say it (jobs.md §§ 4.3, 5.2; workflow.md
    § 7): the solver phase underway, or, of a run that is no longer ``running``, the one it did not
    finish, and how many are done, or how many are done and the last; its last iteration and the
    solve it belongs to, where the engine named it; for a loop, the set read."""
    done = say(count(progress["phases_done"], "solver phase"))
    if progress["phase"] is not None:
        said = [say("solver phase {phase} underway, {done} done" if running else
                    "solver phase {phase} not finished, {done} done", phase=progress["phase"], done=done)]
    elif progress["last_done"] is not None:
        said = [say("{done} done, the last {last}", done=done, last=progress["last_done"])]
    else:
        said = [say("no solver phase reported yet")]
    if (it := progress["iteration"]) is not None:
        n = numeral(it["n"])
        said.append(say("last iteration {n} of {solve}, residual {residual}", n=n, solve=it["solve"],
                        residual=it["residual"]) if it["solve"] is not None else
                    say("last iteration {n}, residual {residual}", n=n, residual=it["residual"]))
    if progress["set"] is not None:
        said.append(say("at the set {set}", set=progress["set"]))
    return lines(said, "; ")


def progress_said(progress: dict, running: bool = True) -> Sentence:
    """A monitor's record whole in words (`where_said`), as a run's readers show it, of a run
    ``running`` or no longer: where the solve is, then, where a wall is enforced, the moment it falls,
    and the warning once given (jobs.md § 4.3)."""
    said = [where_said(progress, running)]
    if progress["wall"] is not None:
        said.append(say("its time limit falls at {moment}", moment=clock.from_stamp(progress["wall"])))
    if progress["warning"] is not None:
        said.append(Sentence.of(progress["warning"]))
    return lines(said, "; ")


#: The key of a loop's count that says how many sets it has (`counted_said`).
IN_ALL = "sets"


def counted_said(counted: "dict[str, int]") -> Sentence:
    """A loop's count in words, as every reader shows it (jobs.md §§ 4.3, 5.6), from how many sets,
    `IN_ALL`, and how many have each word, the first word the one counted of all: *7 of 12 sets done,
    3 taken over, 1 failed, 2 not run*; the monitor's own, *1 of 3 sets done*."""
    first = next(w for w in counted if w != IN_ALL)
    said = [say("{n} of {sets} sets {word}", n=numeral(counted[first]), sets=numeral(counted[IN_ALL]),
                word=spoken(first))]
    said += [say("{n} {word}", n=numeral(n), word=spoken(w)) for w, n in counted.items() if w not in (IN_ALL, first)]
    return lines(said, ", ")


def stop(reason: Sentence, status: int = 1) -> int:
    """A program's stop: ``reason``, a sentence, written whole as the last line of its output — what
    its run's log ends with (jobs.md § 2) — after all it printed before, and the status it exits
    with, 1 unless given."""
    sys.stdout.flush()
    print(str(reason), file=sys.stderr, flush=True)
    return status


def files_of(path: str) -> list[str]:
    """A file, or a folder's every file by its path under it, in order; none where it is not there."""
    if os.path.isfile(path):
        return [path]
    if not os.path.isdir(path):
        return []
    return sorted(os.path.join(root, name) for root, _, names in os.walk(path) for name in names)


def command_status() -> int:
    """The exit status of the command a check runs after, as the run script tells it (jobs.md § 4,
    block 12); 0 where it tells none — a check run by hand."""
    held = os.environ.get(COMMAND_STATUS, "")
    return int(held) if held.lstrip("-").isdigit() else 0


def sha256(path: str) -> str | None:
    """A file's SHA-256, read in blocks — a mesh may be large — or None where no file is there: the
    core's one digest of a file (`persist.sha256`, core.md § 4), copied for a program inside a job,
    which cannot import the core."""
    if not os.path.isfile(path):
        return None
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


#: A group's level: how many dimensions it lies below its component's frame (translation.md § 4) —
#: in 3-D a volume, a surface, a curve, a point; in 2-D a surface, a curve, a point. The one closed
#: list, by codimension, read by every reader of a level: here, the map's schema model, and the
#: meshers' and the converters' `keeps`.
BODY, BOUNDARY, TWO_BELOW, THREE_BELOW = "body", "boundary", "two_below", "three_below"
LEVELS = (BODY, BOUNDARY, TWO_BELOW, THREE_BELOW)


def placed(dimension: int, frame: int) -> str | None:
    """The level of a group of ``dimension`` in a geometry of ``frame``'s dimension, by how far below
    it lies (geometry.md § 5; translation.md § 4): a body, of the frame's own dimension; a boundary,
    one below; then two and three below — what an engine's input puts the group by. None for a
    dimension the frame holds no group of, below 0 or above the frame's, which the component's own
    check names (`impossible-dimension`, geometry.md § 3)."""
    below = codimension(dimension, frame)
    return LEVELS[below] if dimension >= 0 and 0 <= below < len(LEVELS) else None


def codimension(dimension: int, frame: int) -> int:
    """How far a group of ``dimension`` lies below ``frame``'s dimension: 0 a body, 1 a face, the
    index of its level (`LEVELS`)."""
    return frame - dimension


def dimension_of(level: str, frame: int) -> int | None:
    """The dimension of a group of ``level`` in a geometry of ``frame``'s dimension, the inverse of
    `codimension`; None for a level the frame has no group of, three below a 2-D frame."""
    dimension = frame - LEVELS.index(level)
    return dimension if dimension >= 0 else None


#: How a message calls a group (translation.md § 4): by its level, a body or a face; below that by
#: its own dimension, an edge or a point.
BY_LEVEL = {BODY: "a body", BOUNDARY: "a face"}
BY_DIMENSION = {1: "an edge", 0: "a point"}


def called(dimension: int, frame: int) -> str | None:
    """A group of ``dimension`` in a geometry of ``frame``'s dimension as a message calls it
    (translation.md § 4): `a body`, `a face`, `an edge` or `a point`; None for a dimension the frame
    holds no group of (`placed`)."""
    level = placed(dimension, frame)
    return None if level is None else BY_LEVEL.get(level) or BY_DIMENSION[dimension]


#: How a message calls a group's elements (mesh.md § 3): a face's, its boundary pieces; any other
#: group's by the plain word, its elements.
ELEMENTS_BY_LEVEL = {BOUNDARY: "boundary pieces"}
ELEMENTS = "elements"


def elements_called(dimension: int, frame: int) -> str:
    """The elements of a group of ``dimension`` in a geometry of ``frame``'s dimension as a message
    calls them: `boundary pieces` of a face, `elements` of any other group."""
    return ELEMENTS_BY_LEVEL.get(placed(dimension, frame), ELEMENTS)


def _wrong(value, shape, at: str) -> Sentence | None:
    """Where ``value`` first departs from ``shape``, a sentence naming the place by its key path,
    `key`; None when it does not."""
    if shape is ANY:
        return _finite(value, at)
    if isinstance(shape, tuple):
        if any(_wrong(value, s, at) is None for s in shape):
            return None
        return _not(at, value, " or ".join(_kind_of(s) for s in shape))
    if shape is None:
        return None if value is None else _not(at, value, "null")
    if shape is NUMBER:
        ok = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
        return None if ok else _not(at, value, "a finite number")
    if shape in (int, str, bool):
        ok = isinstance(value, shape) and (shape is bool or not isinstance(value, bool))
        return None if ok else _not(at, value, _kind_of(shape))
    if isinstance(shape, list):
        if not isinstance(value, list):
            return _not(at, value, "a list")
        return next((w for i, v in enumerate(value) if (w := _wrong(v, shape[0], f"{at}[{i}]"))), None)
    if not isinstance(value, dict):
        return _not(at, value, "an object")
    if isinstance(shape, Each):
        return next((w for k, v in value.items() if (w := _wrong(v, shape.shape, f"{at}.{k}"))), None)
    missing, extra = sorted(shape.keys() - value.keys()), sorted(value.keys() - shape.keys())
    if missing or extra:
        return say("{key} lacks {keys}", key=at, keys=missing) if missing else \
            say("{key} holds {keys}, no key of it", key=at, keys=extra)
    return next((w for k, s in shape.items() if (w := _wrong(value[k], s, f"{at}.{k}"))), None)


def _finite(value, at: str) -> Sentence | None:
    """Where a JSON value first holds a number that is not finite, a sentence naming the place; None
    when every number in it is."""
    if isinstance(value, float) and not math.isfinite(value):
        return _not(at, value, "a finite number")
    if isinstance(value, list):
        return next((w for i, v in enumerate(value) if (w := _finite(v, f"{at}[{i}]"))), None)
    if isinstance(value, dict):
        return next((w for k, v in value.items() if (w := _finite(v, f"{at}.{k}"))), None)
    return None


def _not(at: str, value, wanted: str) -> Sentence:
    """The place ``at``, `key`, holding a value of another kind than ``wanted``, each kind in words."""
    return say("{key} is {kind}, not {wanted}", key=at, kind=say(_kind(value)), wanted=say(wanted))


def _kind(value) -> str:
    return {bool: "true or false", int: "a whole number", float: "a number", str: "a text", list: "a list",
            dict: "an object", type(None): "null"}.get(type(value), type(value).__name__)


def _kind_of(shape) -> str:
    if shape is None:
        return "null"
    if shape is NUMBER:
        return "a finite number"
    return {int: "a whole number", str: "a text", bool: "true or false"}.get(shape, "of its shape")


def pairs(words: list[str]) -> dict[str, str]:
    """`ROLE=PATH` words, each file a program in a stage's job is handed by its role — a parser's
    read's, the observe program's (workflow.md § 2.1); a ValueError for a word that is none."""
    out = {}
    for word in words:
        role, sep, path = word.partition("=")
        if not sep:
            raise ValueError(say("{word} is no {form}", word=word, form="ROLE=PATH"))
        out[role] = path
    return out


def loop_sets(handed, status: str) -> list[str]:
    """The sets of a loop whose files ``handed`` names, each by its name or role, in order: each by
    the folder its run-status record, ``status``, lies in, `<set>/<status>` (jobs.md § 5.6); none where
    the record is handed at the run's own level. With `by_set`, the one rule, which a parser's status
    and its read share."""
    return [h[:-len(status) - 1] for h in handed if h.endswith(f"/{status}")]


def by_set(shared: dict, names: list) -> dict:
    """Each file a run shares by its role, for each set of its case's loop, ``names`` — one, None,
    where it has none: a file handed below a set's folder, `<set>/<role>`, that set's alone; every
    other at every set (jobs.md § 5.6). A role's own name may hold a `/`, as a standard form's does,
    `forms.form/nodes`: only a set's name before it makes it one set's. The one rule, which the
    observe program and a parser's status and read share."""
    below = [n for n in names if n is not None]
    common = {role: path for role, path in shared.items() if not any(role.startswith(f"{n}/") for n in below)}
    return {name: {**common, **{role[len(name) + 1:]: path for role, path in shared.items()
                                if name is not None and role.startswith(f"{name}/")}} for name in names}


def in_run(file, linked):
    """The name a taken file stands under in its run (jobs.md § 2): ``linked``, the name prep gave it
    where its run holds another file of its own name — its role in its stage, then its own name — else
    its own ``file``. The one rule, which the opener, the request and the run script share."""
    return linked or file


def copied_in_run(name):
    """Where a run holds a file of its stage folder the opener copies in, by its name there: a set's
    input, from `sets/<set>/`, in `<set>/`; any other where it is. The one rule, which the opener and
    the run folder's reading of a run's own files (`jobs/folders.py`) share."""
    return name.removeprefix(f"{SET_INPUTS}/")


def first_taken(source, takes_from):
    """What a share is first taken from (jobs.md § 2): the first of ``takes_from`` — the stage whose
    run leads to the run it takes — where it names one, else its own ``source``. The one rule, which
    the opener, the request and the graph share, each over its own names of a stage."""
    return takes_from[0] if takes_from else source
