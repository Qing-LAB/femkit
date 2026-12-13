"""The one reader of "finished" (jobs.md § 5.2): whether a run finished, rule 1 of
`femkit/data/states/run.toml` coded here itself — `ended.json` with status 0, and either no check in
the run, or `checked.json` passed with `outputs.json` recording exactly the outputs the run's own
request lists — for a run of sets, each set's (jobs.md § 5.6) — a folder it lists by the files under
it, one at least — and, at the run's end, its
answer recorded in the run as `finished.json`, with the time, where the run finished.

    python <zip> stages/finished.py --request REQUEST --ended ENDED --checked CHECKED
                                    --outputs OUTPUTS --writes FINISHED

A program run in a job (framework.md § 1): the standard library, and `documents` and `clock` beside
it, only — it runs on its own in any environment, at each run's end, as the run script's last act
but its exit (jobs.md § 4, block 14). Every name it reads or writes is given by the run script,
which the catalogue of a run's files names them for (jobs.md § 1.1). femkit's control process
imports it as `femkit.engines.stages.finished`, and asks it, and nothing else, whether a run
finished; a basic test holds its answers to `run.toml`'s rule 1 over the same records. It writes
nothing where the run did not finish: `finished.json` is a snapshot of facts that never change once
a run ended, so it never goes stale.
"""

import argparse
import os
import sys
import tomllib

try:                                     # femkit's own process
    from femkit.core import clock
    from femkit.engines.stages import documents
except ImportError:                      # in a run: beside it, in femkit's zip
    import clock
    import documents


def holds(asked: dict, end: dict | None, verdict: dict | None, made: dict | None) -> bool:
    """Whether a run finished, by rule 1 (jobs.md § 5.2), over its records as already read: its own
    request ``asked``, `ended.json`'s ``end``, `checked.json`'s ``verdict`` and `outputs.json`'s
    ``made`` — each None where it is not there or does not read, which finishes nothing. The one
    coding of the rule: what femkit asks of the records its run door read once, and what `finished`
    asks of a run's files."""
    if end is None or end.get("status") != 0:
        return False
    if not asked.get("check"):
        return True
    if verdict is None or made is None:
        return False
    listed = asked.get("outputs", [])
    return verdict.get("passed") is True and isinstance(listed, list) and \
        exactly(of_sets(listed, asked.get("sets")), made.get("files", []))


def finished(run: str, *, request: str, ended: str, checked: str, outputs: str) -> bool:
    """Whether the run in the folder ``run`` finished, by rule 1 (`holds`), from its files, each by its
    name in it: its own request ``request``, `ended.json`, `checked.json` and `outputs.json` — what
    the opener and a run's end ask, since a run carries this reader. A record that is not there, or
    does not read, finishes nothing."""
    try:
        with open(os.path.join(run, request), "rb") as f:
            asked = tomllib.load(f)
        end = documents.read(os.path.join(run, ended), documents.ENDED)
    except (OSError, ValueError):        # a TOML or a document that does not read is a ValueError
        return False
    if end["status"] != 0 or not asked.get("check"):
        return holds(asked, end, None, None)
    try:
        verdict = documents.read(os.path.join(run, checked), documents.CHECKED)
        made = documents.read(os.path.join(run, outputs), documents.OUTPUTS)
    except ValueError:
        return False
    return holds(asked, end, verdict, made)


def of_sets(outputs: list, sets) -> list:
    """The outputs a run holds: those its request lists — for a run of sets, each set's, below the
    set's folder (jobs.md § 5.6)."""
    return [f"{s}/{o}" for s in sets for o in outputs] if sets else list(outputs)


def exactly(listed: list, recorded) -> bool:
    """Whether ``recorded`` — `outputs.json`'s files, each by its path from the run — records
    exactly the outputs ``listed`` (jobs.md § 5.2, rule 1): each output a file by its own path, or a
    folder by the files under it, one at least, and no file recorded that is no output's."""
    def under(output: str, file: str) -> bool:
        return file == output or file.startswith(output + "/")

    return all(any(under(o, f) for f in recorded) for o in listed) and \
        all(any(under(o, f) for o in listed) for f in recorded)


def main(argv: list[str]) -> int:
    """Read the run in the current folder, and where it finished write its answer, with the time."""
    p = argparse.ArgumentParser(prog="finished.py", description="whether the run in this folder finished")
    for name in ("--request", "--ended", "--checked", "--outputs", "--writes"):
        p.add_argument(name, required=True)
    args = p.parse_args(argv)
    if finished(os.getcwd(), request=args.request, ended=args.ended, checked=args.checked, outputs=args.outputs):
        documents.write(args.writes, documents.FINISHED, documents.make(documents.FINISHED, time=clock.stamp()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
