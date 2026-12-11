"""The documents a stage's programs are handed and leave (geometry.md §§ 2–8; workflow.md § 2;
jobs.md §§ 2, 5.1; models.md § 9.1): each defined once, here, with its `schema` number — built and
checked by this module, written and read through it by every program that runs inside an
environment.

Standard library only: it lies beside each femkit program that runs in a job, which imports it as
`documents` (framework.md § 1) — `job prepare` copies it into the calculation folder with the
programs a request names (jobs.md § 1.1); femkit's control process imports it as
`femkit.engines.stages.documents`, builds a document with `make` and writes it with its own writer
(`core.persist`), and checks one it reads with `check`. This folder has no `__init__.py`, so the
discovery of engine adapters (`femkit/engines/__init__.py`), which takes every package here for
one, passes it by; Python imports it all the same, as a namespace package.

The documents, each `{"schema": <its number>, …}` — 1, but where `SCHEMAS` names another — and
the fields below:

- `inputs` — `inputs.json`, what the person's script is handed (geometry.md § 2), schema 2:
  `definitions`, each declared definition's value as a number, a length in the frame's unit, an
  angle in degrees;
- `contract` — `contract.json`, what the geometry stage's check is handed (geometry.md § 3): the
  frame's `dimension`, the `groups` it promises, each with its dimension, and `mesh`, the geometry
  order of the mesh the script writes too where the contract declares one (null where it does
  not); the check writes the geometry's shapes as BREP always (geometry.md § 8), schema 3;
- `groups` — `groups.json`, what the geometry stage's check observed (geometry.md § 7), schema 4:
  the frame's `dimension`; each promised group's `dimension` and its `pieces` — the geometry's
  entities in it, each by its dimension and tag, with its `centre`, three coordinates in the
  frame's unit, and its `measure`, its length, area or volume, 0 for a point, as Gmsh reads them
  from the geometry, for the carry of the groups onto Netgen's shapes (geometry.md § 8);
  `unpromised`, each group the script made that the contract does not promise, alike with its name;
- `recipe` — `recipe.json`, what the mesh stage is handed (geometry.md §§ 5, 6), schema 2: the
  frame's `dimension` and promised `groups`, and the recipe resolved in the frame's unit —
  `size`, `order`, `growth` (null where unset) and `sizes`;
- `regions` — `regions.json`, a mesher's region map (geometry.md § 5), schema 2: each group's
  `dimension` and its number of `elements`;
- `handed` — `handed.json`, what a conversion is handed (geometry.md § 8): the frame's
  `dimension` and the `groups` it hands the engine, each with its dimension;
- `ranks` — `ranks.json`, the solve's rank count a conversion cuts the engine's mesh for;
- `report` — `report.json`, the engine's mesh report (geometry.md § 8), schema 3: each handed
  group's `regions` as the engine names them — Elmer's whole numbers, NGSolve's region names —
  and its number of `elements` there;
- `names` — `names.json`, each group name a solve's input uses, which the names check reads
  (models.md § 9.1);
- `parameters` — `parameters.json`, each parameter of a solve's form as asked: its `handle`, the
  `section` and `keyword` the engine names it by, its `default` and what is `asked`;
- `status` — a solve's `status.json`, the run-status record its engine's parser's status writes
  (models.md § 9.1): `outcome`, `exit`, `reason`, `steps`, `iterations`, `converged`, `used`,
  `norm`;
- `read` — `read.json`, what a parser's read is handed: the formulation's `field` and its
  `unit`, the frame's `dimension`, the standard `form` it gives and the file's `attributes`;
- `observe` — `observe.json`, what femkit's observe program is handed (models.md § 10.1), schema 2:
  among it `defs`, each definition its observables take at the case's point by its declared type —
  a whole number, a real number, a complex one as `[real, imaginary]`;
- `returned` — a run's `returned.json`, what a read's, a translator's or an observe program's
  functions returned: each `refused`, what and why;
- `shared` — a run's `shared.json`, written by `job launch` as it fills the run (jobs.md § 2):
  each share's `folder`, the `run` it was read in by its path from this run, its `file` and its
  `sha256`, whether `--from` named it (`named`), the run whose record it was read `through`, and
  its link's name where it is `placed`;
- `checked` — a run's `checked.json`, a stage's check's verdict (jobs.md §§ 2, 5.1), schema 2:
  `passed`, its `reason`, null when passed, and the `warnings` a passed run carries, each its
  `code` and `message`;
- `outputs` — a run's `outputs.json`, written by a stage's check when it passed (jobs.md § 2):
  `files`, each output the stage wrote, by its path from the run — a folder's file by file — with
  its SHA-256.

A program checks only a document's shape — its keys and the kind of each value; what a value
may be is checked where the person wrote it (`project check`), before anything runs. A document of
another schema than its kind's is refused before its shape is read, naming the schema it states
and the one read (models.md § 2).

Beside the documents lies the one rule of where an engine's input puts a group, read from the
group's dimension and the frame's (`placed`, geometry.md § 7), and how far below the frame's it
lies (`codimension`), for every writer, conversion and mesher, in a job or in femkit's process.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys

#: The schema each kind's documents are written and read under, where it is not 1 (models.md § 2).
SCHEMAS: dict[str, int] = {"inputs": 2, "contract": 3, "groups": 4, "recipe": 2, "regions": 2, "report": 3,
                           "checked": 2, "observe": 2}


def schema(kind: str) -> int:
    """The schema ``kind``'s documents are written and read under."""
    return SCHEMAS.get(kind, 1)


class Malformed(ValueError):
    """A document that is not of its kind's shape, with what is wrong."""


# A shape: `int`, `float` (any finite number), `str`, `bool`; `None` (null); a tuple, one of its
# shapes; a list of one shape, a list of it; `Each(shape)`, an object keyed by names, each value of
# the shape; a dict, an object with exactly those keys.
class Each:
    def __init__(self, shape):
        self.shape = shape


NUMBER = float
#: The records a stage's run holds (jobs.md §§ 2, 5.1), each a document of this module's: its
#: check's verdict and, when passed, each output's SHA-256, each written by `judged`; what its
#: program's functions returned; and what it shared, written by `job launch` — named here once,
#: for the programs beside it and for femkit, which reads its run's catalogue and its run's records
#: by them.
CHECKED, OUTPUTS, RETURNED, SHARED = "checked", "outputs", "returned", "shared"
RECORDS = (CHECKED, OUTPUTS, RETURNED, SHARED)
#: The variable a check is told the command's exit status in (jobs.md § 4, block 13).
COMMAND_STATUS = "FEMKIT_COMMAND_STATUS"
PIECE = {"dimension": int, "tag": int, "centre": [NUMBER], "measure": NUMBER}
GROUPS = Each(int)   # each group by name, with its dimension

SHAPES = {
    "inputs": {"definitions": Each(NUMBER)},
    "contract": {"dimension": int, "groups": GROUPS, "mesh": (int, None)},
    "groups": {"dimension": int, "groups": Each({"dimension": int, "pieces": [PIECE]}),
               "unpromised": [{"name": str, "dimension": int, "pieces": [PIECE]}]},
    "recipe": {"dimension": int, "groups": GROUPS, "size": NUMBER, "order": int, "growth": (NUMBER, None),
               "sizes": Each(NUMBER)},
    "regions": {"groups": Each({"dimension": int, "elements": int})},
    "handed": {"dimension": int, "groups": GROUPS},
    "ranks": {"ranks": int},
    "report": {"groups": Each({"regions": [(int, str)], "elements": int})},
    "names": {"names": [str]},
    "parameters": {"rows": [{"handle": str, "section": str, "keyword": str, "default": (str, None), "asked": str}]},
    "status": {"outcome": str, "exit": (int, None), "reason": (str, None),
               "steps": [{"name": str, "time": (NUMBER, None)}],
               "iterations": [{"solve": str, "n": int, "residual": NUMBER}],
               "converged": Each((bool, None)), "used": Each(str), "norm": Each(NUMBER)},
    "read": {"field": str, "unit": str, "dimension": int, "form": Each((str, Each(str))), "status": str,
             "attributes": Each(str)},
    "observe": {"observables": Each({"function": str, "type": str, "units": str, "declared_unit": str,
                                     "long_name": str, "dims": Each(str), "line": (int, None)}),
                "defs": Each((NUMBER, [NUMBER])), "study": str, "engine": str, "solve": str, "shared": str,
                "script": str, "timeout": int, "attributes": Each((int, str))},
    RETURNED: {"refused": [{"what": str, "why": str}]},
    SHARED: {"shares": [{"folder": str, "file": str, "run": str, "sha256": str, "named": bool,
                         "through": (str, None), "placed": (str, None)}]},
    CHECKED: {"passed": bool, "reason": (str, None), "warnings": [{"code": str, "message": str}]},
    OUTPUTS: {"files": Each(str)},
}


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
        raise Malformed(f"the {kind} document is schema {stated}; this program reads schema {current}")
    wrong = _wrong(document, {"schema": int, **SHAPES[kind]}, kind)
    if wrong is not None:
        raise Malformed(f"not a {kind} document of schema {current}: {wrong}")
    return document


def read(path: str, kind: str) -> dict:
    """The document of ``kind`` at ``path``; Malformed when it is missing, is no JSON, or is not
    of the shape."""
    try:
        with open(path, encoding="utf-8") as f:
            document = json.load(f)
    except (OSError, ValueError) as exc:
        raise Malformed(f"{os.path.basename(path)} does not read: {exc}") from None
    return check(kind, document)


def write(path: str, kind: str, document: dict) -> None:
    """The one writer of a program's documents: checked, then written whole or not at all
    (`write_bytes`), with sorted keys, two-space indent and a final newline, as femkit writes JSON
    everywhere."""
    check(kind, document)
    write_bytes(path, (json.dumps(document, indent=2, sort_keys=True) + "\n").encode("utf-8"))


def write_bytes(path: str, data: bytes) -> None:
    """The one writer of every file a program run inside an environment makes — a document, a
    program's source, a copy of a program beside it (framework.md § 1, rule 1): written whole or not
    at all, to a name beside it, renamed into place."""
    part = f"{path}.part"
    with open(part, "wb") as f:
        f.write(data)
    os.replace(part, path)


def judged(checked: str, outputs: str, reason: str | None, files: list[str], warnings=()) -> None:
    """A stage's check's two records (jobs.md §§ 2, 5.1): when ``reason`` is None, each of
    ``files`` — the stage's outputs, by their paths as given, a folder by each file in it — with its
    SHA-256, into ``outputs``, each made read-only; then the verdict into ``checked``, passed with
    its ``warnings``, or failed with ``reason`` — a check never passing a run whose command did not
    exit 0 (`command_status`). The verdict is written last, so a passed one is never read without
    what it recorded."""
    if reason is None and command_status():
        reason = f"the command exited {command_status()}"
    if reason is None:
        every = [f for given in files for f in files_of(given)]
        write(outputs, OUTPUTS, make(OUTPUTS, files={f: sha256(f) for f in every}))
        for f in every:   # what a workflow shares is never changed where it was made (jobs.md § 2)
            os.chmod(f, os.stat(f).st_mode & ~0o222)
    write(checked, CHECKED, make(CHECKED, passed=reason is None, reason=reason,
                                 warnings=list(warnings) if reason is None else []))


def stop(reason: str, status: int = 1) -> int:
    """A program's stop: ``reason`` as the last line of its output — what its run's log ends with
    (jobs.md § 2) — after all it printed before, and the status it exits with, 1 unless given."""
    sys.stdout.flush()
    print(reason, file=sys.stderr, flush=True)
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
    block 13); 0 where it tells none — a check run by hand."""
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


def placed(dimension: int, frame: int) -> str:
    """Where an engine's input puts a group of ``dimension`` in a geometry of ``frame``'s dimension:
    a body, of the frame's own dimension, else a boundary (geometry.md § 7)."""
    return "body" if dimension == frame else "boundary"


def codimension(dimension: int, frame: int) -> int:
    """How far a group of ``dimension`` lies below ``frame``'s dimension: 0 a body, 1 a face — what
    a converter's `hands` counts by (geometry.md § 8)."""
    return frame - dimension


def _wrong(value, shape, at: str) -> str | None:
    """Where ``value`` first departs from ``shape``, in words; None when it does not."""
    if isinstance(shape, tuple):
        if any(_wrong(value, s, at) is None for s in shape):
            return None
        return f"{at} is {_kind(value)}, not {' or '.join(_kind_of(s) for s in shape)}"
    if shape is None:
        return None if value is None else f"{at} is {_kind(value)}, not null"
    if shape is NUMBER:
        ok = isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
        return None if ok else f"{at} is {_kind(value)}, not a finite number"
    if shape in (int, str, bool):
        ok = isinstance(value, shape) and (shape is bool or not isinstance(value, bool))
        return None if ok else f"{at} is {_kind(value)}, not {_kind_of(shape)}"
    if isinstance(shape, list):
        if not isinstance(value, list):
            return f"{at} is {_kind(value)}, not a list"
        return next((w for i, v in enumerate(value) if (w := _wrong(v, shape[0], f"{at}[{i}]"))), None)
    if not isinstance(value, dict):
        return f"{at} is {_kind(value)}, not an object"
    if isinstance(shape, Each):
        return next((w for k, v in value.items() if (w := _wrong(v, shape.shape, f"{at}.{k}"))), None)
    missing, extra = sorted(shape.keys() - value.keys()), sorted(value.keys() - shape.keys())
    if missing or extra:
        return f"{at} lacks {', '.join(missing)}" if missing else f"{at} holds {', '.join(extra)}, no key of it"
    return next((w for k, s in shape.items() if (w := _wrong(value[k], s, f"{at}.{k}"))), None)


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
            raise ValueError(f"{word!r} is no ROLE=PATH")
        out[role] = path
    return out
