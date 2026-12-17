"""femkit's program for a project's `definitions.py` (models.md § 3; ADR 0021), run in
`model_prep`: a project's computed definitions, each computed by its function in the project's
`definitions.py`, at each set of the constants femkit hands it, and their values kept in one file
of the one store.

    python -P -m femkit.engines.person.definitions DOCUMENT VALUES

DOCUMENT is the JSON document femkit writes for one run, in the shape `document` gives it — the
one home of that shape, which femkit's control side builds it by: its `schema`; `file`, the
person's `definitions.py`, as femkit read it, copied beside the document; `definitions`, each
definition by its name — its `type` (`int`, `float` or `complex`), `units`, its SI unit as text,
`declared_unit`, its unit as the project file declares it, `long_name`, what it is — the comment
above its table, else its name — and, for a computed one, `function`, the function that computes
it, its `line` in the file, and `needs`, the computed definitions it reads, through any function it
calls; `order`, the computed ones in the order their reads give; `sets`, each set of the constants,
every constant by its name with its value in SI — a number of its type, a complex one `[real,
imaginary]`; `axes`, each axis whose `function` returns its values, by its key — its function, its
`line`, `needs`, the computed definitions it reads, and `units`, the SI unit of what it varies —
and `written`, the constants as written, which those functions are called at, before any point is
formed (models.md §§ 3, 5.1); and `attributes`, the file's provenance — the study, the SHA-256 of `definitions.py`,
the script that computes them, of the project file's `[definitions]` table, and the environment
with its install fingerprint — which VALUES carries as its own attributes, beside its `schema`.

For each set it binds `project.definitions` by the one binding function (`binding.bind`,
translation.md § 9) to every constant of the set, then each computed definition as its function
returns it, in their order — each zip module of the project's own the file imports, copied beside
the document under `modules/`, on Python's path (models.md § 2) — imports the person's file once, and
calls each function. Each axis's function is called once, at the constants as written,
with every computed definition it reads there; what it returns is held as a list of finite numbers,
never empty. Each result is held to its definition's type by the one check of a
typed value (`values.checked`), as the project file's check holds a value written. Every value
written is in SI, as the function returned it; femkit converts it into its declared unit.

It prints, as it goes, one JSON line before each call — `{"computing": <name>, "point": <n>}` — so
a run stopped past its time limit names the call it was in; and, at its end, one JSON line holding
every failure, `{"failures": [...]}`, each with the definition, the point, the line of the person's
file it failed at and why — a sentence written whole, its template and its values (`Sentence.data`,
core.md § 12), which femkit reads back whole; a definition reading one that failed at a point is not
called there.
Those keys are named here alone (`COMPUTING`, `POINT`, `FAILURES`), which femkit reads them by.
With no failure it writes VALUES whole, through the one store's writer (`values.write`), and exits
0; otherwise it writes nothing and exits 1.

VALUES (models.md § 3, "The kept values"): along one dimension, `set`, one entry per set; one
variable per constant and per computed definition, of its declared type — a complex one by
netCDF4's complex convention — each with its metadata; one variable per computed axis, by its key,
along a dimension of its own, its values in SI; the file's `schema`, `SHAPE`, the
document's attributes, as its own, and `date_created`, when it computed them, as femkit writes a
moment (`clock.stamp`): provenance alone, never compared.

It runs inside `model_prep`, through the environment's own `run`, from the clean start, femkit's checkout on its
import path: it imports the standard library, its own package's modules, numpy and xarray, which
the environment provides, and femkit's clock, `core/clock.py`, and its message renderer,
`core/sentence.py`, standard library only by design, so its moment is written as femkit writes
every moment, and a value in its sentences as femkit says one — nothing else of femkit's.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
import traceback
import types

from femkit.core import clock
from femkit.core.sentence import Sentence, returned, say
from femkit.engines.person import binding
from femkit.engines.person import values as typed
from femkit.engines.person.values import Failed

DOCUMENT = 3                   # the shape of the document femkit hands it
SHAPE = 6                      # the shape of the file of values, its `schema` (models.md § 2)
DIMENSION = "set"
#: The attribute saying when the values were computed, by the name the ACDD conventions give it:
#: provenance alone, never compared (models.md § 3).
CREATED = "date_created"
#: The keys of what it says, one JSON object a line: before each call, the definition it computes and
#: the point; at its end, every failure.
COMPUTING, POINT, FAILURES = "computing", "point", "failures"


def document(file: str, definitions: dict, order: list[str], sets: list[dict], attributes: dict, *,
             axes: dict, written: dict) -> dict:
    """The document femkit hands this program for one run, in its one shape (above): the person's
    file's name beside it, each definition, the computed ones' order, each set of the constants,
    each axis whose function it calls, the constants as written it calls them at, and the provenance
    of the values."""
    return {"schema": DOCUMENT, "file": file, "definitions": definitions, "order": order, "sets": sets,
            "axes": axes, "written": written, "attributes": attributes}


def read(path: str) -> dict:
    """The document femkit wrote: a JSON object of its shape."""
    with open(path, encoding="utf-8") as f:
        document = json.load(f)
    if not isinstance(document, dict) or document.get("schema") != DOCUMENT:
        raise ValueError(say("{file} is not a document of schema {schema}", file=os.path.basename(path),
                             schema=DOCUMENT))
    return document


def number(kind: str, held):
    """A constant as the document holds it, as a plain number of its type."""
    if kind == "complex":
        return complex(held[0], held[1])
    return int(held) if kind == "int" else float(held)


def where(exc: BaseException, file: str, line: int | None) -> int | None:
    """The line of the person's file an exception was raised at — its innermost frame there — or
    the function's own line, where no frame is the file's."""
    frames = [f for f in traceback.extract_tb(exc.__traceback__) if os.path.abspath(f.filename) == file]
    return frames[-1].lineno if frames else line


def imported(file: str, held: dict) -> types.ModuleType:
    """The person's file, imported once, `project.definitions` bound to ``held``."""
    binding.bind(held)
    spec = importlib.util.spec_from_file_location("definitions", file)
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception as exc:
        raise Failed(where(exc, file, None), say("importing it raised {error}: {why}", error=type(exc).__name__,
                                                 why=Sentence.plain(str(exc)))) from None
    return module


def tell(line: dict) -> None:
    """One JSON line of what it says as it goes, printed at once."""
    print(json.dumps(line), flush=True)


def called(function) -> tuple[object, int | None]:
    """What ``function`` returns, called with no arguments, and the line it returned at — its own
    `return`, as Python's profiler sees the call end."""
    returned: dict[str, int] = {}

    def profile(frame, event, arg):
        if event == "return" and frame.f_code is function.__code__:
            returned["line"] = frame.f_lineno

    sys.setprofile(profile)
    try:
        value = function()
    finally:
        sys.setprofile(None)
    return value, returned.get("line")


def compute(document: dict, file: str) -> tuple[list[dict], list[dict], dict[str, list]]:
    """Each set's values — every constant and every computed definition — every failure, and each
    computed axis's values, by its key."""
    declared, order = document["definitions"], document["order"]
    current: dict = {}
    try:
        module = imported(file, current)
    except Failed as exc:
        return [], [{"definition": None, "point": None, "line": exc.line, "reason": exc.reason.data()}], {}
    values, failures, failed_once = [], [], set()

    def at(point, constants: dict) -> tuple[dict, set[str]]:
        """Every constant of ``constants`` and each computed definition as its function returns it
        there, ``defs`` holding them; and the names that failed there."""
        held = {name: number(declared[name]["type"], value) for name, value in constants.items()}
        current.clear()
        current.update(held)
        failed: set[str] = set()
        for name in order:
            spec = declared[name]
            if failed & set(spec["needs"]):
                failed.add(name)
                continue
            tell({COMPUTING: name, POINT: point})
            try:
                value, line = called(getattr(module, spec["function"]))
                held[name] = typed.checked(spec["type"], value, line or spec["line"])
            except Exception as exc:
                failed.add(name)
                if name not in failed_once:
                    failures.append({"definition": name, "point": point, **failed_at(exc, file, spec["line"])})
                failed_once.add(name)
                continue
            current[name] = held[name]
        return held, failed

    axes: dict[str, list] = {}
    if document["axes"]:
        _, failed = at(None, document["written"])
        for key, spec in document["axes"].items():
            if failed & set(spec["needs"]):
                continue                          # a definition it reads failed: that one's failure says why
            tell({COMPUTING: key, POINT: None})
            try:
                value, line = called(getattr(module, spec["function"]))
                axes[key] = listed(value, line or spec["line"])
            except Exception as exc:
                failures.append({"definition": None, "axis": key, "point": None,
                                 **failed_at(exc, file, spec["line"])})
    for point, constants in enumerate(document["sets"]):
        held, _ = at(point, constants)
        values.append(held)
    return values, failures, axes


def failed_at(exc: BaseException, file: str, line: int | None) -> dict:
    """Where and why a call into the person's file failed: the line, and the reason, a sentence's
    data — a value its check refused said as the check says it, any other exception as raised."""
    if isinstance(exc, Failed):
        return {"line": exc.line, "reason": exc.reason.data()}
    return {"line": where(exc, file, line), "reason": say("raised {error}: {why}", error=type(exc).__name__,
                                                          why=Sentence.plain(str(exc))).data()}


def listed(value, line: int | None) -> list[float]:
    """An axis's values as its function returned them (models.md § 5.1): a list of finite numbers,
    never empty, each held as a computed definition's result is, as a `float`; else `Failed`."""
    if not isinstance(value, (list, tuple)) or not value:
        raise Failed(line, say("returned {value}, which is no list of numbers holding one at least",
                               value=returned(value)))
    return [typed.checked("float", v, line) for v in value]


def write(path: str, document: dict, values: list[dict], axes: dict[str, list]) -> None:
    """The kept values, written whole by the one store's writer: along `set`, each definition a
    variable of its type with its metadata; each computed axis along a dimension of its own, by its
    key, in SI; the document's attributes the file's, beside its `schema` and `date_created`, this
    moment — when they were computed."""
    variables = {name: {"type": spec["type"], "dims": (DIMENSION,), "values": [v[name] for v in values],
                        "units": spec["units"], "declared_unit": spec["declared_unit"],
                        "long_name": spec["long_name"]}
                 for name, spec in document["definitions"].items()}
    variables |= {key: {"type": "float", "dims": (key,), "values": axes[key], "units": spec["units"],
                        "declared_unit": spec["units"], "long_name": key}
                  for key, spec in document["axes"].items()}
    typed.write(path, variables, {typed.SCHEMA: SHAPE, **document["attributes"], CREATED: clock.stamp()})


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python -P -m femkit.engines.person.definitions DOCUMENT VALUES", file=sys.stderr)
        return 2
    sys.dont_write_bytecode = True           # the person's file is only read: nothing is cached beside it
    document = read(argv[0])
    binding.put_on_path(os.path.dirname(os.path.abspath(argv[0])))
    file = os.path.abspath(os.path.join(os.path.dirname(argv[0]), document["file"]))
    values, failures, axes = compute(document, file)
    tell({FAILURES: failures})
    if failures:
        return 1
    write(argv[1], document, values, axes)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
