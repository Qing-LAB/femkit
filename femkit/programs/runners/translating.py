"""femkit's runner of an output translator (workflow.md § 2.4): a translator's `translate.py` run on
the standard forms of one case it takes, in the environment its stage runs in (jobs.md § 1.3), as
the translate stage's program:

    python translating.py SCRIPT TRANSLATE ATTRIBUTES DEFS RETURNED ROLE=PATH ...

SCRIPT is the translator's script, `translate.py`, which the stage brings, named by the name the
project layout fixes for it (`{part_script}`, workflow.md § 2.1). TRANSLATE is the `translate`
document folder writing wrote: the name of the script's one function; the `form` of the row its
translator declares under `gives`, what the one check of a standard form holds its result to; the
file of that row, the one it writes; each set of the case's loop; and the file's provenance — the
study, the case's point and the engine — and the translator, held there once as data (workflow.md
§ 4). ATTRIBUTES is the attributes document folder writing derived beside it: the one store's
attributes of the file — its provenance, the case's point spelt in its file's form (models.md § 3).
DEFS is the run's copy of the stage's values document, `values.json`: at each set — one, unnamed,
where it has none — what the script reads under `defs` (translation.md § 9). Each ROLE=PATH is a file
the run shares, by its role: `forms.<form>`, each standard form the translator takes; of a case with
a loop, each set's below the set, `SET/ROLE=PATH`.

It builds `source` for each set — `source.forms["<form>"]`, each standard form's file, by its type,
as an observables function's `case.forms` is (models.md § 5.2) — puts each zip module of the project's
the stage carries on Python's path (models.md § 2), imports the script once and calls its function
with `source` at each set, `project.definitions` bound to that set's values by the one binding function,
each call within the time limit its entry in `programs.toml` states, which femkit's zip hands it — each
by the one way femkit's runners run the person's Python (`binding`: `bound`, `loaded`, `within`), as
the observe program does. What it returns is held to the form by the one check of a standard form
(`store.formed`). With none refused, the one store's writer writes each set's, the file's attributes
those its attributes document gives, in the set's folder of its run where the case has a loop
(`store.write_form`): every set's, or none, what one set's check or write raised refusing the run as
the read's does. It writes RETURNED, a `returned` document — each refusal naming the translator, by
its address, and saying why after the case, a sentence written whole (core.md § 12) — which the
generic check of declared outputs reads. It exits 0 when it ran through, whatever the function did; a
malformed call exits 2.

A program run in the stage's job with `documents.py`, `store.py`, the binding function and the
message renderer, `sentence.py`, travelling with it (framework.md § 1): the standard library, what
that environment provides, and those.
"""

import os
import sys
import traceback
import types

from femkit.core.sentence import Sentence, say
from femkit.programs import documents, store
from femkit.programs.runners import binding

#: The time limit of each call into the person's function, in seconds, as `programs.toml` states it
#: for this program, its one home: handed with the run by femkit's zip, which starts this program with
#: it as `TIME_LIMIT` (jobs.md § 1.1) — never by a document of its stage's, so an edit to it makes no
#: translate stage anew (workflow.md § 4).
LIMIT = globals().get("TIME_LIMIT")


def source_of(shared: dict[str, str]) -> types.SimpleNamespace:
    """The one object the function is handed at one set (workflow.md § 2.4): each standard form's
    file, by its type."""
    return types.SimpleNamespace(forms=binding.forms(shared))


def refusal(given: dict, set_name: str | None, why: Sentence) -> dict:
    """A refusal of the run, as the observe program's are: what failed, the translator, by its address;
    and why, after the case — its study and its point, and the set of its loop where it has one
    (workflow.md § 2.4)."""
    study, point = given["study"], given["point"]
    at = say(" at {set}", set=set_name) if set_name else say("")
    said = (say("for {study} at {point}{at}: {why}", study=study, point=point, at=at, why=why) if point else
            say("for {study}{at}: {why}", study=study, at=at, why=why))
    return {"what": given["translator"], "why": said.data()}


def main(argv: list[str]) -> int:
    if len(argv) < 5:
        return documents.stop(say("usage: {usage}", usage="python translating.py SCRIPT TRANSLATE ATTRIBUTES DEFS "
                                                         "RETURNED ROLE=PATH ..."), 2)
    script_file, translate_file, attributes_file, defs_file, returned, *words = argv
    try:
        doc = documents.read(translate_file, documents.TRANSLATE)
        stored = documents.read(attributes_file, documents.ATTRIBUTES)
        handed = documents.read(defs_file, documents.DEFS)
        shared = documents.pairs(words)
    except (documents.Malformed, ValueError) as exc:
        return documents.stop(documents.said(exc), 2)
    file = stored["file"]
    given = {"translator": doc["attributes"]["part"], "study": file["study"], "point": file["point"]}
    refused: list[dict] = []
    try:
        files = documents.by_set(shared, [one["name"] for one in handed["sets"]])
        binding.bound(handed["sets"], os.getcwd())
        script = binding.loaded(script_file, "translate")
    except Exception as exc:
        traceback.print_exc()
        refused.append(refusal(given, None, documents.ended(exc)))
    else:
        held = []
        for one in handed["sets"]:
            binding.bind(one["defs"])
            try:
                dataset = binding.within(LIMIT, getattr(script, doc["function"]), source_of(files[one["name"]]))
            except binding.TooLong as exc:
                refused.append(refusal(given, one["name"], exc.why))
                continue
            except Exception as exc:
                traceback.print_exc()
                refused.append(refusal(given, one["name"], documents.ended(exc)))
                continue
            try:
                wrong = store.formed(dataset, doc["form"])
            except Exception as exc:              # what the check cannot read, said as the read's is
                traceback.print_exc()
                wrong = documents.ended(exc)
            if wrong is not None:
                refused.append(refusal(given, one["name"], wrong))
            else:
                held.append((one["name"], dataset))
        written: list[str] = []
        for name, dataset in held if not refused else ():   # every set's, or none
            try:
                written.append(store.write_form(name, doc["file"], dataset, file))
            except Exception as exc:
                traceback.print_exc()
                refused.append(refusal(given, name, documents.ended(exc)))
                break
        for path in written if refused else ():
            os.remove(path)
    documents.write(returned, documents.RETURNED, documents.make(documents.RETURNED, refused=refused))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
