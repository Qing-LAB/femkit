"""A run of sets (jobs.md § 5.6), the earlier tool's run of points: the one rule of a set's word, the
take-over of the sets done in the newest run, and the run's own records from its sets.

    python <zip> stages/sets.py take --prefix PREFIX --writes SETS [--cold] RECORDS NAME ...
    python <zip> stages/sets.py close --writes SETS RECORDS NAME ...

RECORDS are the records of a set its word is read from, each by the run's catalogue's name:
`--started`, `--ended`, `--checked`, `--outputs` and `--before`.

Each NAME is a set of the run, in order, a folder of its own below the run's: `<run>/<name>/`, holding
its input, and its records as any run does.

**take**, run in the run's folder as the run starts, before any set runs: the run itself takes over,
since `bash job.sh` runs with no femkit. Each set that is done in the newest run before this one —
its folder beside, named PREFIX and its number — is copied into this run whole, in place of what the
run holds of it; `--cold` takes over none. It writes SETS, the run's index: each set's name and, for
one taken over, the run that computed it — the one `sets.json` names for it there, where it was
taken over there too, never a run it was only copied through.

**close**, run in the run's folder once every set ran: each set's word (`word`), then the run's own
verdict, CHECKED — passed once every set is done; else failed, `set-short`, naming the first set
short of done, its word and why, and, where more than one is, how many of all — and, when passed, OUTPUTS, each
set's outputs by their paths from the run. It writes SETS again, whole, and exits 0 when every set is
done, else 1: the run's exit.

A set's word, the first that holds (`set.toml`'s rows, coded here, as the one reader of "finished"
codes rule 1, and held to them by a basic test over the same records): **done**, it ran and its
check passed, its outputs recorded; **failed**, its command did not exit 0, or it stopped before its
end — its `ended.json` there and not reading among them; **not done**, it ran to its end and its check did not
pass; **running**, it started and has not ended; **not run**, it never started. A set short of done
is failed, not done or not run.

A program run in a job (framework.md § 1): the standard library, and `documents` and the message
renderer beside it, only. femkit's control process imports it as `femkit.engines.stages.sets`, and
asks it, and nothing else, a set's word.
"""

import argparse
import os
import re
import shutil
import sys

try:                                     # femkit's own process
    from femkit.core.sentence import Sentence, say
    from femkit.engines.stages import documents
except ImportError:                      # in a run: beside it, in femkit's zip
    import documents
    from sentence import Sentence, say

#: A set's words, in the order of its rows (jobs.md § 5.6).
DONE, FAILED, NOT_DONE, RUNNING, NOT_RUN = "done", "failed", "not done", "running", "not run"
#: The words a set short of done takes.
SHORT = (FAILED, NOT_DONE, NOT_RUN)
#: The code of a run of sets' verdict where a set is short of done (jobs.md §§ 5.1, 5.6).
SET_SHORT = "set-short"
#: The records of a set its word is read from, each by its role in the run's catalogue (`word`).
WORD_RECORDS = ("started", "ended", "checked", "outputs", "before")


def _read(path: str, kind: str):
    try:
        return documents.read(path, kind)
    except (OSError, ValueError):
        return None


def word(folder: str, *, started: str, ended: str, checked: str, outputs: str,
         before: str) -> tuple[str, Sentence | None]:
    """A set's word, by the first of its rows that holds, from its records in ``folder``, each by its
    name; and why, for a set short of done or running — for one stopped before its command by what ran
    before it, that program's own reason, its `before.json` (jobs.md §§ 2, 5.1)."""
    end = _read(os.path.join(folder, ended), documents.ENDED)
    if end is None and os.path.exists(os.path.join(folder, ended)):
        return FAILED, say("its {ended} does not read: it stopped before its end", ended=ended)
    if end is None:
        if os.path.exists(os.path.join(folder, started)):
            return RUNNING, say("it started and has not ended")
        return NOT_RUN, say("the run ended before it reached this set")
    if end["status"] != 0:
        stopped = _read(os.path.join(folder, before), documents.BEFORE)
        held = stopped["reason"] if stopped is not None and not stopped["passed"] else end.get("reason")
        return FAILED, Sentence.of(held["sentence"]) if held else say("exit {status}", status=end["status"])
    verdict = _read(os.path.join(folder, checked), documents.CHECKED)
    made = _read(os.path.join(folder, outputs), documents.OUTPUTS)
    if verdict is not None and verdict["passed"] and made is not None:
        return DONE, None
    why = Sentence.of(verdict["reason"]["sentence"]) if verdict is not None and verdict["reason"] else \
        say("its check did not pass")
    return NOT_DONE, why


def _number(name: str, prefix: str) -> int | None:
    found = re.fullmatch(re.escape(prefix) + r"(\d+)", name)
    return int(found.group(1)) if found else None


def taken(run: str, names: list[str], *, prefix: str, cold: bool, records: dict[str, str]) -> dict[str, str | None]:
    """Each set of ``names`` the run in the folder ``run`` takes over from the newest run before it,
    copied whole — none with ``cold`` — with the run that computed it; None for each it runs."""
    stage, mine = os.path.split(os.path.abspath(run))
    number = _number(mine, prefix)
    earlier = [(n, e) for e in os.listdir(stage) if (n := _number(e, prefix)) is not None and number is not None
               and n < number and os.path.isdir(os.path.join(stage, e))]
    out: dict[str, str | None] = {name: None for name in names}
    if cold or not earlier:
        return out
    newest = os.path.join(stage, max(earlier)[1])
    index = _read(os.path.join(newest, records["sets"]), documents.SETS)
    before = {s["name"]: s["taken_from"] for s in index["sets"]} if index is not None else {}
    for name in names:
        source = os.path.join(newest, name)
        if word(source, **{k: records[k] for k in WORD_RECORDS})[0] != DONE:
            continue
        target = os.path.join(run, name)
        if os.path.lexists(target):
            shutil.rmtree(target)
        shutil.copytree(source, target, symlinks=True)
        out[name] = before.get(name) or os.path.basename(newest)
    return out


def index(path: str, held: dict[str, str | None]) -> None:
    """The run's index, written whole: each set's name in order, and the run each taken over was
    computed in."""
    documents.write(path, documents.SETS, documents.make(documents.SETS, sets=[
        {"name": name, "taken_from": from_} for name, from_ in held.items()]))


def closed(run: str, names: list[str], records: dict[str, str]) -> tuple[Sentence | None, dict[str, str]]:
    """The run's verdict from its sets: None once every set is done, else why, naming the first set
    short of done; and, once every set is done, each set's output by its path from the run, with its
    SHA-256."""
    words = [(name, *word(os.path.join(run, name), **{k: records[k] for k in WORD_RECORDS})) for name in names]
    short = [(name, w, why) for name, w, why in words if w != DONE]
    if short:
        name, w, why = short[0]
        if len(short) > 1:
            return say("{set}: {word} -- {why}; {short} sets short of done", set=name, word=w,
                       why=why or say("it did not end"), short=say("{k} of {n}", k=len(short), n=len(names))), {}
        return say("{set}: {word} -- {why}", set=name, word=w, why=why or say("it did not end")), {}
    files = {}
    for name in names:
        made = documents.read(os.path.join(run, name, records["outputs"]), documents.OUTPUTS)
        files |= {f"{name}/{f}": sha for f, sha in made["files"].items()}
    return None, files


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="sets.py", description="a run of sets: its take-over and its records")
    p.add_argument("what", choices=("take", "close"))
    p.add_argument("names", nargs="+")
    p.add_argument("--writes", required=True)
    p.add_argument("--prefix")
    p.add_argument("--cold", action="store_true")
    for name in WORD_RECORDS:
        p.add_argument(f"--{name}", required=True)
    args = p.parse_args(argv)
    run = os.getcwd()
    records = {"sets": args.writes, **{k: getattr(args, k) for k in WORD_RECORDS}}
    if args.what == "take":
        held = taken(run, args.names, prefix=args.prefix, cold=args.cold, records=records)
        for name, from_ in held.items():
            if from_ is not None:
                print(f"femkit: {name} is done in {from_}: taken over", flush=True)
        index(args.writes, held)
        return 0
    held_index = _read(args.writes, documents.SETS)
    held = {s["name"]: s["taken_from"] for s in held_index["sets"]} if held_index is not None else {}
    reason, files = closed(run, args.names, records)
    index(args.writes, {name: held.get(name) for name in args.names})
    if reason is None:
        documents.write(args.outputs, documents.OUTPUTS, documents.make(documents.OUTPUTS, files=files))
    documents.write(args.checked, documents.CHECKED, documents.make(
        documents.CHECKED, passed=reason is None, reason=documents.coded(SET_SHORT, reason) if reason is not None else None,
        warnings=[]))
    print(f"femkit: {'every set is done' if reason is None else reason}", flush=True)
    return 0 if reason is None else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
