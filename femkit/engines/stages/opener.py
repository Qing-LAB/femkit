"""The opener (jobs.md § 4.1): femkit's program that opens a run's inputs, run by the run script in
its run's folder, on the environment's own python, once the environment is entered (§ 4, block 9).

    python <stage>/femkit.zip stages/opener.py --stage DIR --request REQUEST --prepared PREPARED
        --machine MACHINE --zip ZIP --script SCRIPT --outputs OUTPUTS --shared SHARED
        --ended ENDED --checked CHECKED --manifest MANIFEST --copy FILE ... [--from RUN] [--dry-run]

For its run it:

1. copies in, from the stage folder DIR, each file `--copy` names, in order — the run layer's
   catalogue's one list of what a run copies, handed by the run script: the request, the inputs — a
   set's, from `sets/<name>/`, into `<name>/` — femkit's zip, the run script and `prepared.json`, last
   — and checks each of them but `prepared.json`, and the folder's copy of its machine's record,
   against the SHA-256 `prepared.json` holds: a file changed since prep refuses the run,
   `prepared-changed`, naming it;
2. finds each file the stage takes: in the newest finished run of the stage that made it, by the one
   reader of "finished" (§ 5.2); in the run `--from` names, where that run is one of the stage the
   file is taken from — one not finished is a warning naming it, and is read as named; or, for a
   file taken from the run another run took from, in the run that run's `shared.json` names;
3. checks its SHA-256 against that run's `outputs.json`: a file changed since that run finished
   refuses the run, `shares-changed`, naming the stage and the file;
4. links it into the run, relative, under the name prep wrote into the request — a folder a stage
   takes, such as Elmer's mesh folder, a folder of the run's own holding a link to each of its files,
   so what the run writes beside them lies in this run alone;
5. records what it took, in the run's `shared.json`;
6. reads the install of the environment the run entered from the prefix's manifest, MANIFEST — its
   install fingerprint, its lock's SHA-256 and the version its environment's command stated, those
   three keys by name and nothing else of it — and hands it back, an install document, one JSON line
   on its standard output, which the run script adds to `started.json`: where the manifest is not
   there, does not read, or lacks one of the three, none of them, with why. It never refuses on it:
   the run goes on.

Where a file it takes has no finished run, it links nothing more, and exits naming the stage and the
file. With `--dry-run` it says what it would copy and link, and the install it would hand back, and
writes nothing. Each refusal is said on its standard error, and its code and its sentence are printed
on its standard output, one JSON line, which the run script records in `ended.json`. It exits 0 when
the run is open, 1 otherwise.

A program run in a job (framework.md § 1): the standard library, `documents`, the message renderer
beside it and the one reader of "finished" only; every name it reads or writes is given by the run
script, which the catalogue of a run's files names them for (jobs.md § 1.1).
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tomllib

try:                                     # femkit's own process
    from femkit.core.sentence import Sentence, say
    from femkit.engines.stages import documents
    from femkit.engines.stages import finished as reader
except ImportError:                      # in a run: beside it, in femkit's zip
    import documents
    import finished as reader
    from sentence import Sentence, say

#: Where a stage folder holds each set's input, `sets/<name>/`, and a run `<name>/` (jobs.md § 5.6).
SETS = "sets"
#: The codes of the opener's refusals (jobs.md § 4.1): a prepared file changed since prep; a file it
#: takes changed since the run that made it finished; a file it takes with no finished run.
PREPARED_CHANGED, SHARES_CHANGED, SHARES_UNFINISHED = "prepared-changed", "shares-changed", "shares-unfinished"


class Refusal(Exception):
    """A refusal of the run at its start: its code and its sentence."""

    def __init__(self, code: str, sentence: Sentence) -> None:
        super().__init__(str(sentence))
        self.code, self.sentence = code, sentence


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def in_run(name: str) -> str:
    """Where a run holds a file of its stage folder, by its name there: a set's input, from
    `sets/<set>/`, in `<set>/`; any other where it is."""
    return name[len(SETS) + 1:] if name.startswith(SETS + "/") else name


def runs_of(folder: str, run_name: str) -> list[str]:
    """Every run of the stage folder ``folder``, oldest first, each named as ``run_name`` names the
    first, `run-001`: its number's digits after the same text."""
    found = re.fullmatch(r"(.*?)(\d+)", run_name)
    before = found.group(1) if found else run_name
    held = []
    for entry in os.listdir(folder) if os.path.isdir(folder) else []:
        number = re.fullmatch(re.escape(before) + r"(\d+)", entry)
        if number and os.path.isdir(os.path.join(folder, entry)):
            held.append((int(number.group(1)), os.path.join(folder, entry)))
    return [path for _, path in sorted(held)]


class Opener:
    """One run's opening: where its stage folder is, the names of its records, and what it is told."""

    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.run = os.getcwd()
        self.stage = os.path.abspath(args.stage)
        self.dry = args.dry_run
        self.frm = os.path.realpath(args.frm) if args.frm else None
        with open(os.path.join(self.stage, args.request), "rb") as f:
            self.request = tomllib.load(f)
        self.prepared = documents_json(os.path.join(self.stage, args.prepared))

    def say(self, text: str) -> None:
        print(f"femkit: opener: {text}", file=sys.stderr, flush=True)

    # ------------------------------------------------------------------ 1: the prepared files

    def copy_in(self) -> None:
        """Each prepared file copied in and checked against `prepared.json`; the machine's record
        checked where it lies."""
        a = self.args
        held = self.prepared.get("files", {})
        for name in [n for n in a.copy if n != a.prepared]:     # `prepared.json` last, unchecked: it holds the sums
            source, target = os.path.join(self.stage, name), os.path.join(self.run, in_run(name))
            expected = self.prepared.get("request") if name == a.request else held.get(name)
            if self.dry:
                self.say(f"would copy {name}")
                checked = source
            else:
                os.makedirs(os.path.dirname(target), exist_ok=True)
                (shutil.copytree if os.path.isdir(source) else shutil.copy2)(source, target)
                checked = target
            for file in documents.files_of(checked) if os.path.isdir(checked) else [checked]:
                rel = name if file == checked else os.path.join(name, os.path.relpath(file, checked))
                want = expected if file == checked else held.get(rel)
                if want is not None and sha256(file) != want:
                    raise Refusal(PREPARED_CHANGED, say("{file} changed since it was prepared: prep again", file=rel))
        machine = os.path.join(self.stage, a.machine)
        if a.machine in held and (not os.path.isfile(machine) or sha256(machine) != held[a.machine]):
            raise Refusal(PREPARED_CHANGED, say("{file} changed since it was prepared: prep again", file=a.machine))
        if not self.dry and a.prepared in a.copy:
            shutil.copy2(os.path.join(self.stage, a.prepared), os.path.join(self.run, a.prepared))

    # ------------------------------------------------------------------ 2-4: what it takes

    def newest_finished(self, folder: str, file: str) -> str:
        """The newest run of ``folder``, which must have finished, by the one reader of "finished"."""
        a = self.args
        held = runs_of(folder, os.path.basename(self.run))
        if not held or not reader.finished(held[-1], request=a.request, ended=a.ended, checked=a.checked,
                                           outputs=a.outputs):
            raise Refusal(SHARES_UNFINISHED, say("it takes {file} from {stage}, which has no finished newest run",
                                                 file=file, stage=os.path.relpath(folder, self.stage)))
        return held[-1]

    def found(self, share: dict) -> tuple[str, str | None, bool]:
        """The run a share is taken from, the run whose record led to it, and whether `--from` named
        it (jobs.md § 2)."""
        chain = share.get("takes_from") or []
        first = os.path.realpath(os.path.join(self.stage, documents.first_taken(share["folder"], chain)))
        named = self.frm is not None and os.path.dirname(self.frm) == first
        if named:
            a = self.args
            if not reader.finished(self.frm, request=a.request, ended=a.ended, checked=a.checked, outputs=a.outputs):
                self.say(f"warning from-unfinished: {self.frm} has not finished: it is read as named")
            run = self.frm
        else:
            run = self.newest_finished(first, share["file"])
        led = None
        for step in [*chain[1:], share["folder"]] if chain else []:
            target = os.path.realpath(os.path.join(self.stage, step))
            record = documents_json(os.path.join(run, self.args.shared))
            entry = next((s for s in record.get("shares", []) if os.path.realpath(os.path.join(
                os.path.dirname(run), s["folder"])) == target), None)
            if entry is None:
                raise Refusal(SHARES_CHANGED, say("{run}'s record of what it took names no run of {step}",
                                                  run=os.path.relpath(run, self.stage), step=step))
            led = run
            run = os.path.realpath(os.path.join(run, entry["run"]))
        return run, led, named

    def take(self, share: dict) -> dict:
        """One share found, checked and linked; its entry in `shared.json`."""
        run, led, named = self.found(share)
        file = share["file"]
        try:
            recorded = documents.read(os.path.join(run, self.args.outputs), documents.OUTPUTS)["files"]
        except documents.Malformed:
            recorded = None if named else {}
        under_path = os.path.join(run, file)
        if recorded is None:        # a run `--from` named, not finished: each file as it is now
            recorded = {os.path.relpath(f, run): sha256(f) for f in documents.files_of(under_path)}
        under = sorted(f for f in recorded if f == file or f.startswith(file + "/"))
        stage = os.path.relpath(os.path.dirname(run), self.stage)
        if not under:
            raise Refusal(SHARES_CHANGED, say("{file} in {stage}'s {run} is not what that run made: it records no "
                                              "SHA-256 of it", file=file, stage=stage, run=os.path.basename(run)))
        for f in under:
            path = os.path.join(run, f)
            if not os.path.isfile(path) or sha256(path) != recorded[f]:
                raise Refusal(SHARES_CHANGED, say("{file} in {stage}'s {run} changed since that run finished",
                                                  file=f, stage=stage, run=os.path.basename(run)))
        stands = documents.in_run(file, share.get("linked"))    # the name it stands under in the run (jobs.md § 2)
        links = {stands + f[len(file):]: f for f in under}
        for name, f in links.items():
            link = os.path.join(self.run, name)
            if self.dry:
                self.say(f"would link {name} to {os.path.relpath(os.path.join(run, f), self.run)}")
                continue
            os.makedirs(os.path.dirname(link), exist_ok=True)
            os.symlink(os.path.relpath(os.path.join(run, f), os.path.dirname(link)), link)
        digest = recorded[file] if file in recorded else hashlib.sha256(json.dumps(
            {f: recorded[f] for f in under}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        return {"folder": share["folder"], "file": file, "run": os.path.relpath(run, self.run), "sha256": digest,
                "named": named, "through": os.path.relpath(led, self.stage) if led else None,
                "placed": stands}

    # ------------------------------------------------------------------ 6: the install it entered

    def install(self) -> dict:
        """The install of the environment the run entered, as its prefix's manifest holds it (envs.md
        § 4.3): each key of it the install document names (`documents.INSTALL_KEYS`), a text each, and
        nothing else of it; where the manifest is not there, does not read, or holds one of them as
        no text, none of them, with why. Never a refusal (jobs.md § 4.1)."""
        path = self.args.manifest
        held, why = json_object(path)
        if held is not None:
            lacking = [k for k in documents.INSTALL_KEYS if not isinstance(held.get(k), str)]
            if not lacking:
                return documents.make(documents.INSTALL, **{k: held[k] for k in documents.INSTALL_KEYS},
                                      **{documents.WHY: None})
            why = say("{file} holds no {keys}", file=path, keys=lacking)
        return documents.make(documents.INSTALL, **dict.fromkeys(documents.INSTALL_KEYS), **{documents.WHY: why.data()})

    def open(self) -> int:
        self.copy_in()
        shares = [self.take(s) for s in self.request.get("shares", [])]
        if shares and not self.dry:
            documents.write(os.path.join(self.run, self.args.shared), documents.SHARED,
                            documents.make(documents.SHARED, shares=shares))
        install = self.install()
        self.say(str(say("would record the install it entered: {install}" if self.dry else
                         "the install it entered: {install}", install=documents.install_said(install))))
        self.say("the run is open" if not self.dry else "a dry run: nothing written")
        print(json.dumps(install), flush=True)
        return 0


def json_object(path: str) -> tuple[dict | None, Sentence | None]:
    """The JSON object a file holds, as plain values, and no why; or none, and why: the file is not
    there, does not read, or holds no object — the opener's one read of a JSON file."""
    try:
        with open(path, encoding="utf-8") as f:
            held = json.load(f)
    except FileNotFoundError:
        return None, say("{file} is not there", file=path)
    except (OSError, ValueError) as exc:
        return None, say("{file} does not read: {why}", file=path, why=Sentence.plain(str(exc)))
    if not isinstance(held, dict):
        return None, say("{file} holds no JSON object", file=path)
    return held, None


def documents_json(path: str) -> dict:
    """A JSON file femkit wrote, as plain values; empty where it is not there or does not read."""
    held, _ = json_object(path)
    return held if held is not None else {}


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(prog="opener.py", description="open a run's inputs (jobs.md § 4.1)")
    for name in ("--stage", "--request", "--prepared", "--machine", "--zip", "--script", "--outputs", "--shared",
                 "--ended", "--checked", "--manifest"):
        p.add_argument(name, required=True)
    p.add_argument("--copy", action="append", required=True)
    p.add_argument("--from", dest="frm")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args(argv)
    try:
        return Opener(args).open()
    except Refusal as exc:
        print(f"femkit: {exc.sentence}", file=sys.stderr, flush=True)
        print(json.dumps({"code": exc.code, "sentence": exc.sentence.data()}), flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
