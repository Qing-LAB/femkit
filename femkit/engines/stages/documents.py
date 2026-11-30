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

The documents, each `{"schema": <its number>, …}` — 1, but where `CHANGES` raises it — and the
fields below:

- `inputs` — `inputs.json`, what the person's script is handed (geometry.md § 2), schema 2:
  `definitions`, each declared definition's value as a number, a length in the frame's unit, an
  angle in degrees;
- `contract` — `contract.json`, what the geometry stage's check is handed (geometry.md § 3): the
  frame's `dimension`, its axis of revolution `axis` (`x`, `y`, or null), the `groups` it
  promises, each with its dimension, and `mesh`, the geometry order of the mesh the script writes
  too where the contract declares one (null where it does not); the check writes the geometry's
  shapes as BREP always (geometry.md § 8), schema 2;
- `places` — `places.json`, the vocabulary of places the geometry's check is handed for the one
  place rule (`places.py`, geometry.md § 7): each place's `dimension` in each geometry, keyed by
  the geometry's, and, for a face, the `bodies` it touches and its `side`;
- `groups` — `groups.json`, what the geometry stage's check observed (geometry.md § 7), schema 2:
  each promised group's `place`, by the one place rule (null where its pieces are not of one
  place), and its `pieces` — the geometry's entities in it, each by its dimension and tag with
  its measure (a length, area or volume in the frame's unit; null for a point); `unpromised`, each
  group the script made that the contract does not promise, alike with its name; `bodies`, every
  entity of the frame's dimension; `faces`, every entity of one dimension less, with the bodies
  it bounds and the bodies it lies inside (`embedded_in`);
- `recipe` — `recipe.json`, what the mesh stage is handed (geometry.md §§ 5, 6): the frame's
  `dimension` and promised `groups`, and the recipe resolved in the frame's unit — `size`,
  `order`, `tolerance`, `growth` and `quality` (null where unset), `sizes`;
- `regions` — `regions.json`, a mesher's region map (geometry.md § 5): the mesh's `dimension`
  and `order`, and each group's `dimension`, `elements`, `measure` in the mesh, `geometry` (its
  measure in the geometry), `difference` (relative) and `quality` (its worst element's, for a
  group of the mesh's dimension), each measure null for a point;
- `handed` — `handed.json`, what a conversion is handed (geometry.md § 8): the frame's
  `dimension` and the `groups` it hands the engine, each with its dimension;
- `ranks` — `ranks.json`, the solve's rank count a conversion cuts the engine's mesh for;
- `report` — `report.json`, the engine's mesh report (geometry.md § 8), schema 2: the mesh's
  `dimension`, and each handed group's `dimension`, its `regions` as the engine names them —
  Elmer's whole numbers, NGSolve's region names — its `elements` and its `measure` there (null
  for a point);
- `names` — `names.json`, each group name a solve's input uses, which the names check reads
  (models.md § 9.1);
- `parameters` — `parameters.json`, each parameter of a solve's form as asked: its `handle`, the
  `section` and `keyword` the engine names it by, its `default` and what is `asked`;
- `status` — a solve's `status.json`, the run-status record its engine's parser's status writes
  (models.md § 9.1): `outcome`, `exit`, `reason`, `steps`, `iterations`, `converged`, `used`,
  `norm`;
- `read` — `read.json`, what a parser's read is handed: the formulation's `field` and its
  `unit`, the frame's `dimension`, the standard `form` it gives and the file's `attributes`;
- `observe` — `observe.json`, what femkit's observe program is handed (models.md § 10.1);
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
another schema than its kind's is refused before its shape is read, saying what it is: the schema
it states, the one read, and what changed between them (models.md § 2).
"""

from __future__ import annotations

import hashlib
import json
import math
import os

#: What changed in a kind's shape, by the schema that changed it: a kind's documents are written
#: under its last, 1 where none is listed, and a document of another is told what changed between
#: them (models.md § 2).
CHANGES: dict[str, dict[int, str]] = {
    "inputs": {2: "`definitions` in place of `parameters`, each definition the contract declares by its name"},
    "contract": {2: "no `brep`: the geometry's shapes are written as BREP always"},
    "groups": {2: "each group's `place`, by the one place rule"},
    "report": {2: "`regions`, the engine's names for the group, in place of one `region`"},
    "checked": {2: "`warnings`, each a passed run's warning with its code and message"},
}


def schema(kind: str) -> int:
    """The schema ``kind``'s documents are written and read under."""
    return max(CHANGES.get(kind, {}), default=1)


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
PIECE = {"dimension": int, "tag": int, "measure": (NUMBER, None)}
GROUPS = Each(int)   # each group by name, with its dimension

SHAPES = {
    "inputs": {"definitions": Each(NUMBER)},
    "contract": {"dimension": int, "axis": (str, None), "groups": GROUPS, "mesh": (int, None)},
    "places": {"places": Each({"dimension": Each(int), "bodies": (int, None), "side": (str, None)})},
    "groups": {"dimension": int, "groups": Each({"dimension": int, "place": (str, None), "pieces": [PIECE]}),
               "unpromised": [{"name": str, "dimension": int, "pieces": [PIECE]}],
               "bodies": [int], "faces": [{"tag": int, "bodies": [int], "embedded_in": [int]}]},
    "recipe": {"dimension": int, "groups": GROUPS, "size": NUMBER, "order": int, "tolerance": NUMBER,
               "growth": (NUMBER, None), "quality": (NUMBER, None), "sizes": Each(NUMBER)},
    "regions": {"dimension": int, "order": int,
                "groups": Each({"dimension": int, "elements": int, "measure": (NUMBER, None),
                                "geometry": (NUMBER, None), "difference": (NUMBER, None),
                                "quality": (NUMBER, None)})},
    "handed": {"dimension": int, "groups": GROUPS},
    "ranks": {"ranks": int},
    "report": {"dimension": int, "groups": Each({"dimension": int, "regions": [(int, str)], "elements": int,
                                                 "measure": (NUMBER, None)})},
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
                "defs": Each((NUMBER, None)), "study": str, "engine": str, "solve": str, "shared": str,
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
    otherwise: one of another schema saying what it is — the schema it states, the one read and
    what changed between them — any other naming the first place that is not of the shape."""
    current = schema(kind)
    stated = document.get("schema") if isinstance(document, dict) else None
    if isinstance(stated, int) and not isinstance(stated, bool) and stated != current:
        changed = [f"since schema {n}, {what}" for n, what in sorted(CHANGES.get(kind, {}).items())
                   if min(stated, current) < n <= max(stated, current)]
        raise Malformed(f"the {kind} document is of schema {stated}, and this program reads schema {current}"
                        + (f": {'; '.join(changed)}" if changed else ""))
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
    """The one writer of a program's documents: checked, then written whole or not at all — to a
    name beside it, renamed into place — with sorted keys, two-space indent and a final newline,
    as femkit writes JSON everywhere."""
    check(kind, document)
    part = f"{path}.part"
    with open(part, "w", encoding="utf-8") as f:
        json.dump(document, f, indent=2, sort_keys=True)
        f.write("\n")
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


def sha256(path: str) -> str:
    """A file's SHA-256, read in blocks: a mesh may be large."""
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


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
