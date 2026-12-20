"""femkit's observe program (models.md §§ 5.2, 10.1): an observables part's `observe.py` run on one
case's finished solve, in `postprocess`, as the observe stage's program:

    python observing.py SCRIPT OBSERVE ATTRIBUTES DEFS VALUES RETURNED SHARED ROLE=PATH ...

SCRIPT is the part's script, `observe.py`, which the stage brings, named by the name the project
layout fixes for it, as the geometry's program is handed the component's (`{part_script}`, workflow.md
§ 2.1). OBSERVE is the `observe` document folder writing wrote: what the part declares — each
observable by its name, its function, its declared type and unit, and its `dims` — each set of the
case's loop; the loop's dimensions, each coordinate on it, in order, with its values in SI; the
folder of the solve it reads, as its request names it; and the file's provenance, the study and the
engine among it, held there once as data (workflow.md § 4). ATTRIBUTES is the attributes document
folder writing derived beside it: the one store's attributes of the file — its shape and its
provenance, the case's point spelt in its file's form — of each observable and of each coordinate,
each a table by the store's names (models.md § 3). DEFS is the run's copy of the stage's values document,
`values.json`: at each set — one, unnamed, where it has none — what the script reads under `defs`
(translation.md § 9). SHARED is the run's record of what it took, `shared.json`, by the name the run
layer's catalogue gives it, a run fact handed as every run record is. Each ROLE=PATH is a file the run
shares, by its role: `outputs.<role>`, the files the solve's form says it writes; `forms.<form>`, each
standard form the part takes; `report`, the engine's mesh report the solve read.

Of a solve that ran its case's loop, each file of a set is handed below it, `SET/ROLE=PATH`.

It adds what only the run knows: each group's `regions` under `defs.engine.groups`, from the report
— and writes DEFS whole again, the values document its scripts read, a record of the run's own. It
builds `case` for each set — `case.run`, the solve's run, from the run's `shared.json`, the set's
folder in it where the case has a loop; `case.study`; `case.forms["<form>"]`, each standard form's
file — puts each zip module of the project's the stage carries on Python's path (models.md § 2),
imports the part's script once and calls each observable's function with `case` at each set,
`project.definitions` bound to that set's values by the one binding function (`binding.bind`), each
call within the time limit its entry in `programs.toml` states, which femkit's zip hands it, held by
the one check of a typed value (`store.checked`); then each observable over the loop's dimensions,
then its own (models.md § 10.1), held to one set of coordinates along each dimension two of them lie
over (`store.one_set`; models.md § 5.2). With none refused it writes VALUES through the one store's
writer, each observable with its attributes and each of its coordinates with its own — the loop's
first, in order, then its own — the file's attributes those its attributes document gives and the
SHA-256 of the script it ran; it writes RETURNED, a `returned` document — each refusal, the observable and why,
a sentence written whole (core.md § 12) — which the generic check of declared outputs reads.
It exits 0 when it ran through, whatever its functions did; a malformed call exits 2.

A program run in the stage's job with `documents.py`, `store.py`, the binding function and the
message renderer, `sentence.py`, travelling with it (framework.md § 1): the standard library, what
`postprocess` provides, and those.
"""

import importlib.util
import os
import pathlib
import signal
import sys
import traceback
import types

from femkit.core.sentence import Sentence, number_text, say
from femkit.programs import documents, store
from femkit.programs.runners import binding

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
    """The one object each function is handed at the set ``one`` (models.md § 5.2): the solve's run,
    read from the run's record of what it took, ``took``; the study; each standard form's file."""
    record = documents.read(took, documents.SHARED)
    solve_run = next((s["run"] for s in record["shares"] if s["folder"].endswith("/" + doc["solve"])), None)
    if solve_run is not None and one["name"]:
        solve_run = os.path.join(solve_run, one["name"])
    return types.SimpleNamespace(
        run=pathlib.Path(solve_run).resolve() if solve_run is not None else None,
        study=doc["attributes"]["study"],
        forms={role.partition(".")[2]: pathlib.Path(path) for role, path in shared.items() if role.startswith("forms.")})


def regions(held: dict, shared: dict[str, str]) -> dict:
    """``held``, a set's values under `defs`, with each group's `regions` under `defs.engine.groups`
    from the engine's mesh report the run shares (translation.md § 9): what only the run knows."""
    groups = held.get(documents.ENGINE, {}).get("groups")
    if not groups or "report" not in shared:
        return held
    report = documents.read(shared["report"], documents.REPORT)["groups"]
    for name, group in groups.items():
        group["regions"] = list(report.get(name, {}).get("regions", []))
    return held


def over_loop(at_each: list, loop: list[dict], kind: str):
    """An observable's values at each set, in order, as one array over the loop's dimensions, then its
    own (models.md § 10.1): each loop dimension's coordinates, in order; what a function returned at
    one set, a number or an array over its own dimensions, at that set's place."""
    # inside: xarray only the environment a run enters provides; the basic tier runs this program on the
    # control environment's Python (testing.md § 4)
    import numpy
    import xarray
    shape = [len(d["coordinates"][0]["values"]) for d in loop]
    first = at_each[0]
    own = isinstance(first, xarray.DataArray)
    data = numpy.array([v.values if own else v for v in at_each], dtype=store.DTYPES[kind])
    data = data.reshape(shape + (list(first.shape) if own else []))
    coords = {c["name"]: (d["dimension"], c["values"]) for d in loop for c in d["coordinates"]}
    if own:
        coords |= {name: first.coords[name] for name in first.coords}
    return xarray.DataArray(data, dims=[d["dimension"] for d in loop] + (list(first.dims) if own else []),
                            coords=coords)


def coordinates_of(doc: dict, o: dict, attributes: dict) -> dict:
    """Each coordinate of the observable ``o``, in order — each of the loop's, its dimensions' and each
    dimension's coordinates' order, then each of its own `dims` — with the one store's attributes of
    it, as its attributes document holds them (models.md § 3): what the writer puts on each
    coordinate, and writes as its `coordinates` in that order."""
    names = [c["name"] for d in doc["loop"] for c in d["coordinates"]] + list(o.get("dims") or {})
    return {name: attributes["coordinates"][name] for name in names}


def _raised(exc: Exception) -> dict:
    """What a call into the person's script raised, as Python says it, set apart nowhere: a
    sentence's data."""
    return Sentence.plain("".join(traceback.format_exception_only(exc)).strip()).data()


def main(argv: list[str]) -> int:
    if len(argv) < 7:
        return documents.stop(say("usage: {usage}", usage="python observing.py SCRIPT OBSERVE ATTRIBUTES DEFS VALUES "
                                                         "RETURNED SHARED ROLE=PATH ..."), 2)
    script_file, observe_file, attributes_file, defs_file, values_file, returned, took, *words = argv
    try:
        doc = documents.read(observe_file, documents.OBSERVE)
        stored = documents.read(attributes_file, documents.ATTRIBUTES)
        handed = documents.read(defs_file, documents.DEFS)
        shared = documents.pairs(words)
    except (documents.Malformed, ValueError) as exc:
        return documents.stop(documents.said(exc), 2)
    refused: list[dict] = []
    held: dict = {}
    try:
        files = documents.by_set(shared, [one["name"] for one in handed["sets"]])
        for one in handed["sets"]:
            regions(one["defs"], files[one["name"]])
        documents.write(defs_file, documents.DEFS, handed)
        cases = [case_of(doc, took, files[one["name"]], one) for one in handed["sets"]]
        binding.bind(handed["sets"][0]["defs"] if handed["sets"] else {})
        binding.put_on_path(os.getcwd())
        spec = importlib.util.spec_from_file_location("observe", script_file)
        script = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(script)
    except Exception as exc:
        traceback.print_exc()
        refused.append({"what": script_file, "why": _raised(exc)})
    else:
        signal.signal(signal.SIGALRM, _alarm)
        for name, o in doc["observables"].items():
            for one, case in zip(handed["sets"], cases):
                what = f"{name} at {one['name']}" if one["name"] else name
                binding.bind(one["defs"])
                signal.alarm(int(LIMIT or 0))
                try:
                    value = getattr(script, o["function"])(case)
                    held.setdefault(name, []).append(store.checked(o["type"], value, o.get("line"),
                                                                    o.get("dims") or None))
                except TooLong:
                    refused.append({"what": what, "why": say("its function ran past its time limit, {limit}",
                                                             limit=number_text(LIMIT, "s")).data()})
                except store.Failed as exc:
                    refused.append({"what": what, "why": exc.reason.data()})
                except Exception as exc:
                    traceback.print_exc()
                    refused.append({"what": what, "why": _raised(exc)})
                finally:
                    signal.alarm(0)
    if not refused:
        arrays = {name: over_loop(held[name], doc["loop"], o["type"]) if doc["loop"] else held[name][0]
                  for name, o in doc["observables"].items()}
        refused += [{"what": name, "why": why.data()} for name, why in store.one_set(arrays)]
    if not refused:
        variables = {name: {"type": o["type"], "values": arrays[name], "dims": tuple(o.get("dims") or {}),
                            "attributes": stored["variables"][name], "coordinates": coordinates_of(doc, o, stored)}
                     for name, o in doc["observables"].items()}
        store.write(values_file, variables, {**stored["file"], "script_sha256": documents.sha256(script_file)})
        for name in held:
            print(f"{name} = {variables[name]['values']!r}", flush=True)
    documents.write(returned, documents.RETURNED, documents.make(documents.RETURNED, refused=refused))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
