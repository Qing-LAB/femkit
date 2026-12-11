"""femkit's observe program (models.md §§ 5.2, 10.1): an observables part's `observe.py` run on one
case's finished solve, in `postprocess`, as the observe stage's program:

    python observing.py OBSERVE VALUES RETURNED ROLE=PATH ...

OBSERVE is the `observe` document folder writing wrote: each observable of the part by its name —
its function, its declared type, its SI unit (`units`), its declared unit, its description and its
dimensions — what each function's `takes` names: each definition's value at the case's point, in
SI, by its declared type — a complex one written `[real, imaginary]`, handed back as a complex
number; the study and the engine; the folder of the solve it reads, as its request names it, and the
file of the run's records of what it shared; the part's script; and the file's provenance. Each
ROLE=PATH is a file the run shares, by its role: `outputs.<role>`, the files the solve's form says
it writes; `forms.<form>`, each standard form the part takes; `report`, the engine's mesh report
the solve read; `groups`, the `groups.json` of the geometry its mesh was made from.

It builds `case` — `case.run`, the solve's run, from the run's `shared.json`; `case.defs.<name>`;
`case.groups.<name>`, each group's `regions` from the report and its `dimension` from `groups.json`;
`case.study`, `case.engine`; `case.forms["<form>"]`, each standard form's file — imports the part's
script once and calls each observable's function with `case`, each call within the time limit its
entry in `programs.toml` states, held by the one check of a typed value (`values.checked`). With
none refused it writes VALUES through the one store's writer, its attributes the provenance the
document gives and the SHA-256 of the script it ran; it writes RETURNED, a `returned`
document — each refusal, the observable and why, a sentence written whole (core.md § 12) — which the
generic check of declared outputs reads.
It exits 0 when it ran through, whatever its functions did; a malformed call exits 2.

A program run in the stage's job with `documents.py`, `values.py` and the message renderer,
`sentence.py`, beside it (framework.md § 1): the standard library, what `postprocess` provides, and
those.
"""

import importlib.util
import os
import pathlib
import signal
import sys
import traceback
import types

import documents
import values
from sentence import Sentence, say

#: The time limit of each call into the person's functions, in seconds, as `programs.toml` states
#: it for this program: handed by folder writing in the document, the one home being that entry.
LIMIT = "timeout"


class TooLong(Exception):
    pass


def _alarm(signum, frame):
    raise TooLong()


def case_of(doc: dict, shared: dict[str, str]) -> types.SimpleNamespace:
    """The one object each function is handed (models.md § 5.2)."""
    record = documents.read(doc["shared"], documents.SHARED)
    solve_run = next((s["run"] for s in record["shares"] if s["folder"].endswith("/" + doc["solve"])), None)
    report = documents.read(shared["report"], "report")["groups"] if "report" in shared else {}
    built = documents.read(shared["groups"], "groups")["groups"] if "groups" in shared else {}
    groups = {name: types.SimpleNamespace(regions=list(report.get(name, {}).get("regions", [])),
                                          dimension=built.get(name, {}).get("dimension"))
              for name in sorted(set(report) | set(built))}
    return types.SimpleNamespace(
        run=pathlib.Path(solve_run).resolve() if solve_run is not None else None,
        defs=types.SimpleNamespace(**{name: complex(*v) if isinstance(v, list) else v for name, v in doc["defs"].items()}),
        groups=types.SimpleNamespace(**groups),
        study=doc["study"], engine=doc["engine"],
        forms={role.partition(".")[2]: pathlib.Path(path) for role, path in shared.items() if role.startswith("forms.")})


def _raised(exc: Exception) -> dict:
    """What a call into the person's script raised, as Python says it, set apart nowhere: a
    sentence's data."""
    return Sentence.plain("".join(traceback.format_exception_only(exc)).strip()).data()


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        return documents.stop(say("usage: {usage}", usage="python observing.py OBSERVE VALUES RETURNED ROLE=PATH ..."),
                              2)
    observe_file, values_file, returned, *words = argv
    try:
        doc = documents.read(observe_file, "observe")
        shared = documents.pairs(words)
    except (documents.Malformed, ValueError) as exc:
        return documents.stop(documents.said(exc), 2)
    refused: list[dict] = []
    held: dict = {}
    try:
        case = case_of(doc, shared)
        spec = importlib.util.spec_from_file_location("observe", doc["script"])
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
    except Exception as exc:
        traceback.print_exc()
        refused.append({"what": doc["script"], "why": _raised(exc)})
    else:
        signal.signal(signal.SIGALRM, _alarm)
        for name, o in doc["observables"].items():
            signal.alarm(int(doc[LIMIT]))
            try:
                value = getattr(script, o["function"])(case)
                held[name] = values.checked(o["type"], value, o.get("line"), o.get("dims") or None)
            except TooLong:
                refused.append({"what": name, "why": say("its function ran past its time limit, {limit}",
                                                         limit=f"{doc[LIMIT]} s").data()})   # a quantity
            except values.Failed as exc:
                refused.append({"what": name, "why": exc.reason.data()})
            except Exception as exc:
                traceback.print_exc()
                refused.append({"what": name, "why": _raised(exc)})
            finally:
                signal.alarm(0)
    if not refused:
        variables = {}
        for name, o in doc["observables"].items():
            value = held[name]
            dims = o.get("dims") or {}
            variables[name] = {"type": o["type"], "values": value, "dims": tuple(dims), "units": o["units"],
                               "declared_unit": o["declared_unit"],
                               "long_name": o["long_name"], "coordinates": dims}
        values.write(values_file, variables, {**doc["attributes"], "script_sha256": documents.sha256(doc["script"])})
        for name in held:
            print(f"{name} = {held[name]!r}", flush=True)
    documents.write(returned, "returned", documents.make("returned", refused=refused))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
