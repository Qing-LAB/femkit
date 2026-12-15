"""femkit's observe program (models.md §§ 5.2, 10.1): an observables part's `observe.py` run on one
case's finished solve, in `postprocess`, as the observe stage's program:

    python observing.py OBSERVE VALUES RETURNED SHARED ROLE=PATH ...

OBSERVE is the `observe` document folder writing wrote: each observable of the part by its name —
its function, its declared type, its SI unit (`units`), its declared unit, its description and its
dimensions — each set of the case's loop — one, unnamed, where it has none — with what each
function's `takes` names: each definition's value at that set, in SI, by its declared type — a
complex one written `[real, imaginary]`, handed back as a complex number; the loop's dimensions,
each coordinate on it with its values in SI; the folder of the solve it reads, as its request
names it; the part's script; and the file's provenance, the study and the engine among it, held
there once (workflow.md § 4). SHARED is the run's record of what it took, `shared.json`, by the
name the run layer's catalogue gives it, a run fact handed as every run record is. Each
ROLE=PATH is a file the run shares, by its role: `outputs.<role>`, the files the solve's form says
it writes; `forms.<form>`, each standard form the part takes; `report`, the engine's mesh report
the solve read; `groups`, the `groups.json` of the geometry its mesh was made from.

Of a solve that ran its case's loop, each file of a set is handed below it, `SET/ROLE=PATH`.

It builds `case` for each set — `case.run`, the solve's run, from the run's `shared.json`, the set's
folder in it where the case has a loop; `case.defs.<name>`;
`case.groups.<name>`, each group's `regions` from the report and its `dimension` from `groups.json`;
`case.study`, `case.engine`; `case.forms["<form>"]`, each standard form's file — imports the part's
script once and calls each observable's function with `case` at each set, each call within the time
limit its entry in `programs.toml` states, which femkit's zip hands it, held by the one check of a
typed value (`values.checked`). With none refused it writes VALUES through the one store's writer,
each observable over the loop's dimensions, then its own (models.md § 10.1), its attributes the provenance the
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
#: it for this program, its one home: handed with the run by femkit's zip, which starts this program
#: with it as `TIME_LIMIT` (jobs.md § 1.1) — never by a document of its stage's, so an edit to it
#: makes no observe stage anew (workflow.md § 4).
LIMIT = globals().get("TIME_LIMIT")


class TooLong(Exception):
    pass


def _alarm(signum, frame):
    raise TooLong()


def case_of(doc: dict, took: str, shared: dict[str, str], one: dict) -> types.SimpleNamespace:
    """The one object each function is handed at the set ``one`` (models.md § 5.2), the solve's run
    read from the run's record of what it took, ``took``."""
    record = documents.read(took, documents.SHARED)
    solve_run = next((s["run"] for s in record["shares"] if s["folder"].endswith("/" + doc["solve"])), None)
    if solve_run is not None and one["name"]:
        solve_run = os.path.join(solve_run, one["name"])
    report = documents.read(shared["report"], documents.REPORT)["groups"] if "report" in shared else {}
    built = documents.read(shared["groups"], documents.GROUPS)["groups"] if "groups" in shared else {}
    groups = {name: types.SimpleNamespace(regions=list(report.get(name, {}).get("regions", [])),
                                          dimension=built.get(name, {}).get("dimension"))
              for name in sorted(set(report) | set(built))}
    return types.SimpleNamespace(
        run=pathlib.Path(solve_run).resolve() if solve_run is not None else None,
        defs=types.SimpleNamespace(**{name: complex(*v) if isinstance(v, list) else v for name, v in one["defs"].items()}),
        groups=types.SimpleNamespace(**groups),
        study=doc["attributes"]["study"], engine=doc["attributes"]["engine"],     # held once (workflow.md § 4)
        forms={role.partition(".")[2]: pathlib.Path(path) for role, path in shared.items() if role.startswith("forms.")})


def over_loop(at_each: list, loop: list[dict], kind: str):
    """An observable's values at each set, in order, as one array over the loop's dimensions, then its
    own (models.md § 10.1): each loop dimension's coordinates, each with its unit; what a function
    returned at one set, a number or an array over its own dimensions, at that set's place."""
    import numpy
    import xarray
    shape = [len(next(iter(d["coordinates"].values()))["values"]) for d in loop]
    first = at_each[0]
    own = isinstance(first, xarray.DataArray)
    data = numpy.array([v.values if own else v for v in at_each], dtype=values.DTYPES[kind])
    data = data.reshape(shape + (list(first.shape) if own else []))
    coords = {name: (d["dimension"], c["values"], {"units": c["units"]}) for d in loop
              for name, c in d["coordinates"].items()}
    if own:
        coords |= {name: first.coords[name] for name in first.coords}
    return xarray.DataArray(data, dims=[d["dimension"] for d in loop] + (list(first.dims) if own else []),
                            coords=coords)


def _raised(exc: Exception) -> dict:
    """What a call into the person's script raised, as Python says it, set apart nowhere: a
    sentence's data."""
    return Sentence.plain("".join(traceback.format_exception_only(exc)).strip()).data()


def main(argv: list[str]) -> int:
    if len(argv) < 4:
        return documents.stop(say("usage: {usage}", usage="python observing.py OBSERVE VALUES RETURNED SHARED "
                                                         "ROLE=PATH ..."), 2)
    observe_file, values_file, returned, took, *words = argv
    try:
        doc = documents.read(observe_file, documents.OBSERVE)
        shared = documents.pairs(words)
    except (documents.Malformed, ValueError) as exc:
        return documents.stop(documents.said(exc), 2)
    refused: list[dict] = []
    held: dict = {}
    try:
        files = documents.by_set(shared, [one["name"] for one in doc["sets"]])
        cases = [case_of(doc, took, files[one["name"]], one) for one in doc["sets"]]
        spec = importlib.util.spec_from_file_location("observe", doc["script"])
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
    except Exception as exc:
        traceback.print_exc()
        refused.append({"what": doc["script"], "why": _raised(exc)})
    else:
        signal.signal(signal.SIGALRM, _alarm)
        for name, o in doc["observables"].items():
            for one, case in zip(doc["sets"], cases):
                what = f"{name} at {one['name']}" if one["name"] else name
                signal.alarm(int(LIMIT or 0))
                try:
                    value = getattr(script, o["function"])(case)
                    held.setdefault(name, []).append(values.checked(o["type"], value, o.get("line"),
                                                                    o.get("dims") or None))
                except TooLong:
                    refused.append({"what": what, "why": say("its function ran past its time limit, {limit}",
                                                             limit=f"{LIMIT} s").data()})   # a quantity
                except values.Failed as exc:
                    refused.append({"what": what, "why": exc.reason.data()})
                except Exception as exc:
                    traceback.print_exc()
                    refused.append({"what": what, "why": _raised(exc)})
                finally:
                    signal.alarm(0)
    if not refused:
        variables = {}
        for name, o in doc["observables"].items():
            dims = o.get("dims") or {}
            value = over_loop(held[name], doc["loop"], o["type"]) if doc["loop"] else held[name][0]
            variables[name] = {"type": o["type"], "values": value, "dims": tuple(dims), "units": o["units"],
                               "declared_unit": o["declared_unit"],
                               "long_name": o["long_name"], "coordinates": dims}
        values.write(values_file, variables, {**doc["attributes"], "script_sha256": documents.sha256(doc["script"])})
        for name in held:
            print(f"{name} = {variables[name]['values']!r}", flush=True)
    documents.write(returned, documents.RETURNED, documents.make(documents.RETURNED, refused=refused))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
