"""The one API every engine's parser implements (models.md § 9.1; ADR 0027 decision 22): declared
once, here — what each of its three functions takes and gives, and the command line by which a
stage's job runs the two that run there.

    write(handed: form.Handed) -> form.Form          in femkit's own process, at prep
    status(run: Run) -> dict                         the run-status record, in the solve's run
    read(source: Source) -> xarray.Dataset           the standard form, in the read stage's run

A parser is `femkit/engines/<engine>/parser.py`, standard library only at import — what its read
needs of its environment imported inside it — and declares `FIXTURES`, what the one generic test of
every parser runs it on (`Fixture`). For an engine whose input is a program, its status and its read
are femkit's one program package's, which it names as its own (translation.md § 12.5).

**What every parser shares** lies here, beside the API: the one ending of every status, `ended`,
which turns what a status found into the record's outcome and reason; and the one builder of the
standard form `form/nodes` from a read's nodes, field and groups, `nodes`, by the form's declaration
in `artifacts.toml`, which the read's document holds (models.md § 9.1).

**Its command line**, in a stage's job, where it lies beside this module, `form.py`, the reporting
module, the stage programs' `documents.py`, `values.py` and the message renderer, `sentence.py`, and
ends
`sys.exit(parsing.main(sys.modules[__name__], sys.argv[1:]))`:

    python parser.py status PARAMETERS LOG MESSAGES STATUS CHECKED OUTPUTS [OUTPUT ...]

the solve's check: it reads the run's log, its messages — every complete record, by the reporting
module, none where the run wrote none — and the command's exit status, `FEMKIT_COMMAND_STATUS`
(jobs.md § 4, block 13), has the parser's `status` fill the run-status record, writes it as STATUS,
prints the effective parameters — each row of PARAMETERS, its default, what was asked and what the
engine used — into the check's log, and writes the verdict: passed for a run that finished, with
the warning `not-converged` for one that finished without converging, each OUTPUT recorded; failed,
with the record's reason, otherwise.

    python parser.py read READ ATTRIBUTES NODES RETURNED ROLE=PATH ...

the read stage's program: it hands the parser's `read` each shared file by its role, the record of
the solve it reads and each handed group's regions from the engine's mesh report; holds what it
returns to the standard form READ declares (`values.formed`) and writes it as NODES through the one
store, the file's attributes those its derived attributes document, ATTRIBUTES, gives (workflow.md
§ 4), or its refusal into RETURNED, which the generic check of declared outputs reads. Of a solve
that ran its case's loop, each file is handed below its set, `SET/ROLE=PATH`: the read gives one
standard form for each set, `SET/NODES` (models.md § 9.1; jobs.md § 5.6).

It exits 0 when it ran through, whatever it found; 2 for a malformed call.
"""

from __future__ import annotations

import os
import pathlib
import traceback
from dataclasses import dataclass, field
from typing import Any, Callable

if __package__:                              # femkit's own process: the modules as femkit holds them
    from femkit.core.sentence import Sentence, say
    from femkit.engines import reporting
    from femkit.engines.stages import documents
else:                                        # in a stage's job, the modules beside it
    import documents
    import reporting
    from sentence import Sentence, say

#: The role under which a read is handed the solve's outputs and the engine's mesh report
#: (stages.toml, the read kind's inputs); the run-status record among those outputs by the role its
#: read document names (`status`).
OUTPUTS, REPORT = "outputs", "report"


def role_of(type_: str) -> str:
    """The role an output a solve writes takes, by its artifact type — each its form says it writes,
    and the run-status record its check writes (`stages.toml`'s `status`): its form's part, each
    `-` or `.` an `_` — `solve/elmer-vtu`, `elmer_vtu` (workflow.md § 2.1)."""
    return type_.split("/", 1)[1].replace("-", "_").replace(".", "_")


def shared(type_: str) -> str:
    """The role a read or an observe stage is handed a file of its solve's outputs under."""
    return f"{OUTPUTS}.{role_of(type_)}"


#: What joins a value's section to its keyword in the key it is reported as used under, as Elmer's
#: echo of its keywords writes it (models.md § 9.1).
JOIN = " :: "


def used(section: str, keyword: str) -> str:
    """The key a value is reported as used under in the run-status record's `used`, which joins what
    was asked to what the engine used (models.md § 9.1): its section and its keyword, as the input
    femkit wrote names them, joined `section :: keyword` and lower-cased, as Elmer's echo writes it —
    the one joiner, every parser's and the solve's check's."""
    return f"{section}{JOIN}{keyword}".lower()


def section_and_keyword(key: str) -> tuple[str, str]:
    """The section and the keyword a key of `used` joins, lower-cased as it holds them."""
    section, _, keyword = key.partition(JOIN)
    return section, keyword


def asked(row: dict) -> str:
    """One parameter as asked, the line of the earlier tool's effective parameters (models.md § 9.1):
    its section and keyword — a line left out, which has none, by its handle — its default, what the
    case asks, and, for a line left out, that it is not written — the one form of it, which the rendered
    input's parameters block and the solve's check, which adds what the engine used, both write."""
    said = f"{row['section']}: {row['keyword'] or row['handle']} — default {row['default'] or 'none'}, " \
           f"asked {row['asked'] if row['asked'] is not None else 'nothing'}"
    return said if row["written"] else f"{said}, not written"


#: The outcomes of a run, as the run-status record names them (models.md § 9.1).
FINISHED, FAILED, NOT_CONVERGED = "finished", "failed", "not-converged"
#: The code of a solve's check's reason where its run failed (jobs.md § 5.1): why, the run-status
#: record's reason.
SOLVE_FAILED = "solve-failed"


@dataclass(frozen=True)
class Run:
    """What a parser's status reads: the run's log as text, the command's exit status, and the run's
    messages — each complete record the reporting module reads, in order; none where the run wrote
    none, as Elmer's runs write none (models.md § 9.1)."""

    log: str
    exit: int | None
    messages: list[dict] = field(default_factory=list)


@dataclass(frozen=True)
class Source:
    """What a parser's read reads: each shared file by its role, a `pathlib.Path`; the run-status
    record of the solve it reads; each handed group's regions in the engine's mesh, by its name;
    and the read's document — the formulation's field name and unit, the frame's dimension."""

    files: dict[str, Any]
    status: dict
    groups: dict[str, list]
    read: dict


@dataclass(frozen=True)
class Fixture:
    """One case the generic test of every parser runs a parser on (models.md § 9.1): which of its
    functions, the files it reads beside the parser — by their names in its package's `fixtures/` —
    and what it must give, each a key of what it returns with the value it must hold.

    A `status` fixture's given: `log`, the engine's log, and `messages`, the run's messages, each
    where the run wrote them, and `exit`, its command's exit status. A `read` fixture's given:
    `files`, each result file by the role its read is handed it under; `log`, `messages` and
    `exit`, the run that wrote them, whose run-status record its status gives; the
    `formulation` and the frame's `dimension`; and `groups`, each group's regions in the engine's
    mesh. What it must give, of the standard form: `nodes`, how many; `groups`, their names; and
    `<group>.<coordinate>.min` or `.max`, that coordinate's least or greatest over the group's
    nodes."""

    function: str
    given: dict[str, Any]
    expects: dict[str, Any]


def record(outcome: str, exit: int | None, reason: Sentence | None = None, steps=(), iterations=(), converged=None,
           used=None, norm=None) -> dict:
    """A run-status record, the one shape every parser's status returns, checked: its reason a
    sentence's data, which femkit reads back whole (core.md § 12)."""
    return documents.make(documents.STATUS, outcome=outcome, exit=exit,
                          reason=reason.data() if reason is not None else None, steps=list(steps),
                          iterations=list(iterations), converged=dict(converged or {}), used=dict(used or {}),
                          norm=dict(norm or {}))


def ended(run: Run, error: Sentence | None, stopped: Sentence | None, exited: Sentence, steps=(), iterations=(),
          converged=None, used=None, norm=None) -> dict:
    """The run-status record of ``run`` from what a parser's status found in it (models.md § 9.1):
    the one ending of every status, each reason in the parser's own words. The run failed where the
    engine reported an error, ``error``, its first; else where the run did not reach its end,
    ``stopped`` saying why — None where it did; else where its command exited otherwise than 0,
    ``exited`` saying so. Otherwise it finished, or finished without converging where a solve said
    it did not converge (`converged`, false)."""
    why = error if error is not None else stopped if stopped is not None else \
        exited if run.exit not in (0, None) else None
    if why is not None:
        return record(FAILED, run.exit, why, steps, iterations, converged, used, norm)
    outcome = NOT_CONVERGED if any(c is False for c in (converged or {}).values()) else FINISHED
    return record(outcome, run.exit, None, steps, iterations, converged, used, norm)


def axes(read: dict) -> list[str]:
    """The frame's axes, as the standard form names its coordinates: those it declares, in their
    order, then those a 2-D solve leaves out, as many as the frame's dimension the read's document
    ``read`` gives — `x`, `y` and, in 3-D, `z` (`artifacts.toml`, `form/nodes`)."""
    form = read["form"]
    return [*form["coordinates"], *form.get("optional", {})][:read["dimension"]]


def nodes(read: dict, points, field, groups: list[str], member):
    """The standard form `form/nodes` (models.md § 9.1; workflow.md § 2.4), as every parser's read
    gives it, each name by the form's declaration the read's document ``read`` holds: each node's
    coordinates, ``points``, a column for each of the frame's axes (`axes`), in its unit; the
    formulation's field at each node, ``field``, by the name and in the unit the document gives;
    the names of the groups, ``groups``, and whether each node lies in each, ``member``, a row for
    each node and a column for each group. NumPy and xarray, which the environment a read runs in
    provides, are imported here."""
    import numpy
    import xarray
    values = _store()

    form = read["form"]
    over, named, inside = form["over"], form["groups"], form["membership"]
    unit = {**form["coordinates"], **form.get("optional", {})}
    points = numpy.asarray(points)
    data = {read["field"]: xarray.DataArray(numpy.asarray(field).reshape(-1), dims=(over,),
                                            attrs={values.UNITS: read["unit"]}),
            inside: xarray.DataArray(numpy.asarray(member, dtype="i1"), dims=(over, named), attrs={values.UNITS: "1"})}
    coords = {axis: (over, points[:, i], {values.UNITS: unit[axis]}) for i, axis in enumerate(axes(read))}
    coords[named] = (named, numpy.array(groups, dtype=object))
    return xarray.Dataset(data, coords=coords)


def _store():
    """The one store's writer, with its vocabulary (models.md § 3): from femkit's package in femkit's
    own process, beside this module in a run."""
    if __package__:
        from femkit.engines.person import values
    else:
        import values
    return values


def _status(parser, argv: list[str]) -> int:
    if len(argv) < 6:
        return documents.stop(say("usage: {usage}", usage="python parser.py status PARAMETERS LOG MESSAGES STATUS "
                                                         "CHECKED OUTPUTS [OUTPUT ...]"), 2)
    parameters_file, log_file, messages_file, status_file, checked, outputs, *files = argv
    try:
        rows = documents.read(parameters_file, documents.PARAMETERS)["rows"]
        messages = reporting.records(messages_file)
    except (documents.Malformed, ValueError) as exc:
        return documents.stop(documents.said(exc), 2)
    try:
        with open(log_file, encoding="utf-8", errors="replace") as f:
            log = f.read()
    except OSError:
        log = ""
    exit = documents.command_status() if os.environ.get(documents.COMMAND_STATUS) else None   # none: run by hand
    found = parser.status(Run(log=log, exit=exit, messages=messages))
    missing = [f for f in files if not os.path.exists(f)] if found["outcome"] != FAILED else []
    unwritten = say("it wrote no {files}", files=missing) if missing else None
    if unwritten is not None:
        found = dict(found, outcome=FAILED, reason=unwritten.data())
    documents.write(status_file, documents.STATUS, found)
    print("the parameters, each with its default, what the case asked and what the engine used:")
    for row in rows:
        if not row["written"]:
            print(f"  {asked(row)}")
            continue
        value = found["used"].get(used(row["section"], row["keyword"]), "not reported")
        print(f"  {asked(row)}, used {value}")
    said = Sentence.of(found["reason"]) if found["reason"] else None      # the record's reason, back whole
    print(f"outcome: {found['outcome']}" + (f" ({said})" if said else ""))
    reason = (SOLVE_FAILED, said or say("it failed")) if found["outcome"] == FAILED else None
    warnings = [(NOT_CONVERGED, say("the solver did not converge: {solvers}",
                                    solvers=[s for s, c in found["converged"].items() if c is False]))] \
        if found["outcome"] == NOT_CONVERGED else []
    documents.judged(checked, outputs, reason, [*files, status_file] if reason is None else [], warnings)
    return 0


def _read(parser, argv: list[str]) -> int:
    if len(argv) < 4:
        return documents.stop(say("usage: {usage}", usage="python parser.py read READ ATTRIBUTES NODES RETURNED "
                                                         "ROLE=PATH ..."), 2)
    read_file, attributes_file, nodes, returned, *words = argv
    try:
        doc = documents.read(read_file, documents.READ)
        stored = documents.read(attributes_file, documents.ATTRIBUTES)
        given = documents.pairs(words)
    except (documents.Malformed, ValueError) as exc:
        return documents.stop(documents.said(exc), 2)
    values = _store()
    refused: list[dict] = []
    status = "/" + doc["status"]          # each set of the loop hands its own run-status record, below it
    names = [role[:-len(status)] for role in given if role.endswith(status)] or [None]
    for name, held in documents.by_set(given, names).items():
        files = {role: pathlib.Path(path) for role, path in held.items()}
        what = f"the read of {name}" if name else "the read"
        try:
            status = documents.read(str(files[doc["status"]]), documents.STATUS)
            report = documents.read(str(files[REPORT]), documents.REPORT)
            groups = {g: held["regions"] for g, held in report["groups"].items()}
            dataset = parser.read(Source(files=files, status=status, groups=groups, read=doc))
            wrong = values.formed(dataset, doc["form"])
            if wrong:
                refused.append({"what": f"{what}: the standard form", "why": wrong.data()})
            else:
                written = os.path.join(name, nodes) if name else nodes
                os.makedirs(os.path.dirname(written) or ".", exist_ok=True)
                values.write_dataset(written, dataset, stored["file"])
        except Exception as exc:                  # the parser's own failure, said with where it came from
            refused.append({"what": what, "why": documents.ended(exc).data()})
            traceback.print_exc()
    documents.write(returned, documents.RETURNED, documents.make(documents.RETURNED, refused=refused))
    return 0


#: The functions a stage's job runs, by the word that names each on the command line.
COMMANDS: dict[str, Callable] = {"status": _status, "read": _read}


def main(parser, argv: list[str]) -> int:
    """A parser run as a program in a stage's job: the function its first word names."""
    if not argv or argv[0] not in COMMANDS:
        return documents.stop(say("usage: {usage}", usage=f"python parser.py {{{'|'.join(COMMANDS)}}} …"), 2)
    return COMMANDS[argv[0]](parser, argv[1:])
