"""The scripts of a run folder (jobs.md §§ 4, 4.2, 4.4), each rendered here alone: a stage's run
script, `run.sh`; a job's script, `job.sh`; and, on a machine with a scheduler, the thin `submit.sh`
around it.

A stage's run script is the closed list `RUN` of thirteen blocks, in order — the person's earlier,
cluster-proven run script's. Each block is a function of what preparation resolved and returns its
lines; nothing else writes a line of the script. It takes no count as an argument: every count is
the request's, written in here. It runs in its stage folder, which it checks, and opens its own run:
it makes `run-N`, the next number no folder holds, and changes into it, its one change of folder;
writes its start record, `started.json`, the run's address; opens its log; starts clean, by the lines
the one owner of the clean start writes (`envs/start.py`, envs.md § 5), then runs the machine's
preamble and its activation of the environment by its name; then femkit's opener (§ 4.1), which
copies in its prepared files, checked, and links what it takes from earlier stages. It reads only
what the scheduler granted, in femkit's names (`FEMKIT_JOB_*`), its stage folder's prepared files,
and the files its stage takes, by the names its request gives them.

A job's script runs its stages' run scripts in order, each kept, left out or run by whether a run
finished — `finished.json` in a stage's newest run — and is the same with a scheduler and without:
`submit.sh` passes on what the scheduler granted under femkit's names, then runs it unchanged.

The records the scripts write — `started.json`, `ended.json`, a job's start record — are written as
the run door reads them (`femkit/jobs/runs.py`), each whole: beside its place, then renamed in.
"""

from __future__ import annotations

import json
import shlex
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping

from femkit.core.sentence import count, parsed
from femkit.config.probe import GPU_QUERY
from femkit.definitions.models import JOB_ROLES, EnvironmentDefinition, SchedulerKind
from femkit.definitions.stages import ZIP
from femkit.programs.engines import form
from femkit.programs import documents
from femkit.envs import layout, toolchain
from femkit.envs.manager import EntryLines
from femkit.jobs.layout import RunCatalogue
from femkit.jobs.request import PYTHON, Share, wall_seconds
from femkit.models.study import Resources

#: The signals that stop a run, each logged and answered by an exit of 128 + its number with no
#: ended.json; the two that are logged while the run goes on (jobs.md § 4, block 5).
STOP_SIGNALS = ("HUP", "INT", "QUIT", "ALRM", "TERM", "XCPU", "XFSZ", "VTALRM", "PROF")
GOING_ON = ("USR1", "USR2")
#: How often, in seconds, the exit trap looks whether the monitor opened its log, or closed.
MONITOR_POLL = 0.1
#: The schema of `ended.json`, the stage programs' document the script writes (jobs.md § 5.1).
ENDED_SCHEMA = documents.schema(documents.ENDED)
#: What the scheduler granted, as a job's script and its run scripts read it: femkit's name for each
#: job role, `FEMKIT_JOB_` and the role in capitals, which `submit.sh` exports from its kind's
#: `job_variables` (jobs.md § 4.4).
GRANTED = {role: f"FEMKIT_JOB_{role.upper()}" for role in JOB_ROLES}


def q(word: str | Path) -> str:
    """One word as the shell reads it back unchanged."""
    return shlex.quote(str(word))


class Expanded(str):
    """A value the script expands as it runs — `$python`, `${active:-none}` — written as it stands."""


def _literal(text: str) -> str:
    """``text`` inside a double-quoted shell word, read back unchanged."""
    return "".join("\\" + c if c in '\\"$`' else c for c in text)


def coded(files: RunCatalogue, reason: str, early: bool = False, **values: str | Path) -> str:
    """The reason ``reason`` as `ended.json` records it (jobs.md § 5.1): its code and its sentence —
    the catalogue's words for it, after *stopped before its end* where the script stops on its own
    before its end (``early``, block 5) — each value set apart, one double-quoted shell word holding
    its JSON, each `Expanded` value the script's own expansion. Refused as `said` refuses it."""
    template = files.stop(reason, values)
    return coded_text(f"{files.stop('before-end', ())}: {template}" if early else template, reason, **values)


def coded_text(template: str, code: str, **values: str | Path) -> str:
    """A code and the sentence ``template`` says with ``values``, as `ended.json` records a reason
    (`documents.CODED`; core.md § 12): one double-quoted shell word holding its JSON, each value set
    apart, each `Expanded` one the script's own expansion."""
    out = [_literal('{"code": ' + json.dumps(code) + ', "sentence": {"template": ' + json.dumps(template)
                    + ', "values": {')]
    for n, (name, value) in enumerate(sorted(values.items())):
        text_ = f'$(json_string "{value}")' if isinstance(value, Expanded) else _literal(json.dumps(str(value)))
        out.append(_literal((", " if n else "") + json.dumps(name) + ': [{"text": ') + text_
                   + _literal(', "apart": true}]'))
    return '"' + "".join(out) + _literal("}}}") + '"'


def stopping(files: RunCatalogue, reason: str, **values: str | Path) -> str:
    """The script's stop for ``reason`` before its end (jobs.md § 4, block 5): its reason as
    `ended.json` records it, then its words, which it says."""
    return f"stop {coded(files, reason, True, **values)} {said(files, reason, **values)}"


def said(files: RunCatalogue, reason: str, **values: str | Path) -> str:
    """What the script says when it stops for ``reason``, as the catalogue words it (jobs.md § 4), one
    double-quoted shell word: each value femkit gives written unchanged, each `Expanded` one the
    script's own expansion. Refused, as the catalogue refuses it (`RunCatalogue.stop`), where the
    catalogue says nothing for ``reason`` or its sentence names a value not given here."""
    text, out, at = files.stop(reason, values), [], 0
    for p in parsed(text):
        value = values[p.name]
        out += [_literal(text[at:p.span[0]]), value if isinstance(value, Expanded) else _literal(str(value))]
        at = p.span[1]
    return '"' + "".join(out) + _literal(text[at:]) + '"'


@dataclass(frozen=True)
class ScriptMachine:
    """What a script needs of its machine's record (jobs.md § 9.1), resolved by preparation; how it
    enters an environment there is each environment's entry (`Environment.entry`)."""

    name: str                    # the record's name
    kind: SchedulerKind          # its scheduler kind's declaration
    identity: str = ""           # the machine's identity: its cluster's name, where it has a scheduler


@dataclass(frozen=True)
class Environment:
    """An environment a script enters, and how: by its name with the manager on the machine, which
    keeps it where it keeps its environments (envs.md § 3.1)."""

    name: str
    managed: str                 # its name with the manager (`catalogue.managed`)
    entry: EntryLines            # the lines that enter it: the machine's preamble, its activation (`manager.entering`)
    active: str                  # the variable the manager's activation sets to the prefix it entered
    start: tuple[str, ...]       # the clean start, as shell (`envs/start.py`, envs.md § 5)


@dataclass(frozen=True)
class StageScript:
    """A stage folder's run script: one command in one environment (jobs.md § 2)."""

    name: str
    target: ScriptMachine
    files: RunCatalogue                  # what each file of the folder and its runs is named (jobs.md § 1.1)
    resources: Resources
    environment: Environment
    definition: EnvironmentDefinition    # its thread and fixed variables, and its launch line (envs.md §§ 3.3, 3.4)
    command: tuple[str, ...]
    check: tuple[str, ...] | None
    outputs: tuple[str, ...]
    shares: tuple[Share, ...]
    roles: Mapping[str, str]             # each program every run carries, by its role, at its path in femkit's zip:
                                         # the opener, the reader of "finished", the run of sets and the monitor,
                                         # each the entry of `programs.toml` stating it (jobs.md § 1.1)
    before: tuple[str, ...] | None = None
    cut: tuple[str, ...] | None = None    # the cut of the mesh it takes for its ranks, run where ranks > 1 (jobs.md § 4)
    inputs: tuple[str, ...] = ()          # its inputs, those femkit rendered read by their markers in a dry run
    sets: tuple[str, ...] = ()            # a case's loop: each set, in order, its own folder in the run (jobs.md § 5.6)
    loop: str | None = None               # how it runs, a run of sets or the engine's own loop; none without sets
    parser: str | None = None             # a solve's: its engine's parser, at its path in femkit's zip, whose reading
                                          # pass its monitor runs (jobs.md §§ 2, 4.3)
    copies: tuple[str, ...] = ()          # what the opener copies in from the stage folder, by name, as the catalogue
                                          # marks it `copied` (`folders.copies`; jobs.md §§ 1.1, 4.1)


@dataclass(frozen=True)
class JobStage:
    """One stage of a job, as its script runs it: its folder from the job's, how its log names it,
    the folder, from the job's, of each stage it takes from, and whether prep held it back, so it has
    no folder and is not run (jobs.md § 4.2)."""

    folder: str
    label: str
    takes: tuple[str, ...] = ()
    held_back: bool = False


#: Where a line a job's script ends with names a folder (jobs.md §§ 1, 4.2): the script names it from
#: its own folder as it runs, by its full path there, so a run folder copied anywhere prints lines
#: that work there.
MARK = "@FOLDER@"


@dataclass(frozen=True)
class NextLine:
    """A line a job's script ends with (jobs.md § 1.2), as a person types it: its text, `MARK` where
    it names a folder, and that folder by its path from the job's folder; none where it names none."""

    text: str
    folder: str | None = None


@dataclass(frozen=True)
class JobScript:
    """A job folder's script, `job.sh` (jobs.md § 4.2): its stages in order, the job's wall, and the
    lines it ends with — every folder it prints named from its own folder as it runs (§ 1)."""

    name: str
    target: ScriptMachine
    files: RunCatalogue
    resources: Resources
    stages: tuple[JobStage, ...]
    next: tuple[NextLine, ...] = ()       # the line it ends with, each step as a person types it


Script = StageScript | JobScript


# ------------------------------------------------------------------ words

def words(argv: tuple[str, ...] | list[str]) -> str:
    """A command as the script runs it: each word quoted, `{python}` the environment's own python,
    `{zip}` the run's copy of femkit's zip, and `{share:NAME}` the name of the file's link in the run
    (jobs.md §§ 1.1, 2, 4)."""
    out = []
    for word in argv:
        held, at, parts = parsed(word), 0, []
        for p in held:
            if word[at:p.span[0]]:
                parts.append(q(word[at:p.span[0]]))
            parts.append('"$python"' if p.name == PYTHON else '"$zip"' if p.name == ZIP else q(p.argument))
            at = p.span[1]
        if word[at:] or not held:
            parts.append(q(word[at:]))
        out.append("".join(parts))
    return " ".join(out)


def launched(argv: tuple[str, ...], s: StageScript) -> tuple[str, ...]:
    """The command through its environment's launch line when it runs more than one rank."""
    return argv if s.resources.ranks == 1 else (*launch_line(s), *argv)


def launch_line(s: StageScript) -> list[str]:
    """What starts the job's command on its ranks: its environment's launch line (envs.md
    § 3.3). Preparation refuses more than one rank in an environment on no MPI."""
    line = toolchain.launch(s.definition, s.resources.ranks)
    assert line, "preparation refuses more than one rank in an environment on no MPI"
    return line


# ------------------------------------------------------------------ what every script has

def log_of(s: Script) -> str:
    return s.files.name("log") if isinstance(s, StageScript) else s.files.name("job_log")


def own_name(s: Script) -> str:
    return s.files.name("script") if isinstance(s, StageScript) else s.files.name("job_script")


def helpers() -> list[str]:
    """How the script writes a moment and a record, as femkit's readers read them."""
    return ["json_text() { if [ -z \"$1\" ]; then printf 'null'; else json_string \"$1\"; fi; }",
            "json_string() {",
            "  local s=$1",
            "  s=${s//\\\\/\\\\\\\\}; s=${s//\\\"/\\\\\\\"}; s=${s//$'\\n'/\\\\n}; s=${s//$'\\t'/\\\\t}; "
            "s=${s//[[:cntrl:]]/}",
            "  printf '\"%s\"' \"$s\"",
            "}",
            "now() { date -u +%Y-%m-%dT%H:%M:%S+00:00; }",
            "record() { printf '%s\\n' \"$2\" > \"$1.part\"; mv -f -- \"$1.part\" \"$1\"; }"]


def arguments(s: Script) -> list[str]:
    """1 — strict mode; its arguments: `-h` its usage, `--dry-run`, `--from RUN` and `--cold`, each
    once, any other refused, exit 1; it runs in its own folder, which it is checked to be, and stops
    elsewhere. `--from` names a run's folder, held by its full path from here on; a dry run writes
    nothing (jobs.md §§ 4, 4.2)."""
    name, what = own_name(s), ("its stage" if isinstance(s, StageScript) else "the job's stages")
    cold = ("--cold runs every set of a run of sets anew" if isinstance(s, StageScript) else
            "--cold runs every stage and every set anew, finished ones included")
    usage = [f"usage: bash {name} [--from RUN] [--cold]  -- in its folder: runs {what}; --from RUN takes from the "
             f"run it names, in place of that stage's newest finished run; {cold}",
             f"       bash {name} --dry-run [--from RUN]  -- what it would run; it starts and writes nothing"]
    return ["set -euo pipefail",
            *helpers(),
            "usage() {",
            *(f"  printf '%s\\n' {q(line)}" for line in usage),
            "}",
            'dry=""',
            'cold=""',
            'from=""',
            'while [ "$#" -gt 0 ]; do',
            '  case "$1" in',
            "    -h | --help) usage; exit 0 ;;",
            '    --dry-run) [ -z "$dry" ] || { usage >&2; exit 1; }; dry=1 ;;',
            '    --cold) [ -z "$cold" ] || { usage >&2; exit 1; }; cold=1 ;;',
            '    --from) { [ "$#" -ge 2 ] && [ -z "$from" ]; } || { usage >&2; exit 1; }; from=$2; shift ;;',
            "    *) usage >&2; exit 1 ;;",
            "  esac",
            "  shift",
            "done",
            'here=$(cd -- "$(dirname -- "$0")" && pwd -P)',
            f'[ "$(pwd -P)" = "$here" ] || {{ echo "femkit:" '
            f'{said(s.files, "elsewhere", script=name, dir=Expanded("$here"), here=Expanded("$PWD"))} >&2; exit 1; }}',
            '[ -z "$from" ] || from=$(cd -- "$from" 2>/dev/null && pwd -P) || '
            f'{{ echo "femkit:" {said(s.files, "from-missing", run=Expanded("$from"))} >&2; exit 1; }}']


def numbered(files: RunCatalogue, role: str, variable: str) -> list[str]:
    """The next file of ``role`` no file holds — a run's folder, a job's start — its name in the shell
    variable ``variable``: one past the highest number there, made by one make that fails where it is
    there already, and the next number then (jobs.md § 4, block 2; § 4.2)."""
    before, digits, after = files._numbered(role)
    form_ = q(f"{before}%0{digits}d{after}")
    make = f'mkdir -- "${variable}" 2>/dev/null' if role == "run" else f'( set -C; : > "${variable}" ) 2>/dev/null'
    strip = f'k=${{held#{before}}}' + (f'; k=${{k%{after}}}' if after else "")
    return ["n=1",
            f"for held in {q(before)}[0-9]*{q(after) if after else ''}; do",
            '  [ -e "$held" ] || continue',
            f"  {strip}",
            '  case "$k" in *[!0-9]*) continue ;; esac',
            '  [ "$((10#$k))" -lt "$n" ] || n=$((10#$k + 1))',
            "done",
            f'{variable}=$(printf {form_} "$n")',
            f'until {make}; do n=$((n + 1)); {variable}=$(printf {form_} "$n"); done']


def process_lines() -> list[str]:
    """A process's address as a record holds it, by the kernel's own words: its start time in clock
    ticks since boot, field 22 of `/proc/<pid>/stat`, and the boot's ID (core.md § 8)."""
    return ['process_start() { local stat; read -r stat < "/proc/$1/stat"; stat=${stat##*) }; set -- $stat; '
            "printf '%s' \"${20}\"; }",
            "boot_id=$(cat /proc/sys/kernel/random/boot_id)"]


#: The shell text of a start record's address, the variable `started`: the time, the host, this
#: script's process ID, its start time and the boot (jobs.md §§ 4, 4.2, 5.1).
ADDRESS = ('started="\\"time\\": \\"$(now)\\", \\"host\\": $(json_text "$HOSTNAME"), \\"pid\\": $$, '
           '\\"start\\": $(process_start $$), \\"boot\\": $(json_text "$boot_id")"')
#: The shell text that adds to a start record the wall it was told, in seconds, where it was told
#: one: a run's, and a job's, which a host that cannot ask its process reads (jobs.md §§ 4, 4.2, 5.1).
WALL_HELD = f'[ -z "${{{documents.WALL}:-}}" ] || started+=", \\"wall\\": $(json_text "${{{documents.WALL}}}")"'
#: The number of the job's start a run runs in, which `job.sh` exports once its start record is
#: written, so each run names it in its own start record (jobs.md §§ 4, block 3; 4.2; 5.1).
JOB_START_NUMBER = "FEMKIT_JOB_START_NUMBER"


def wall_told(resources: Resources) -> list[str]:
    """The wall a request states, exported in seconds as `FEMKIT_WALL_S` — an outer one kept, as a
    launch restating it sets it — or nothing where it states none (jobs.md §§ 4, block 9; 4.2; 5)."""
    seconds = wall_seconds(resources.wall) if resources.wall else None
    return [f'export {documents.WALL}="${{{documents.WALL}:-{seconds}}}"'] if seconds is not None else []


def tee(s: Script) -> list[str]:
    """4 — its standard output and error teed into its log, so a scheduler's output file holds
    them too; SIGPIPE ignored: a stop that kills the tee must not kill the script. A dry run opens
    no log."""
    return ['tee_pid=""',
            'if [ -z "$dry" ]; then',
            "  trap '' PIPE",
            f"  exec > >(tee -a {q(log_of(s))}) 2>&1",
            "  tee_pid=$!",
            "fi"]


def clock() -> str:
    return f'export {documents.JOB_STARTED}="${{{documents.JOB_STARTED}:-$(date +%s)}}"'


# ------------------------------------------------------------------ a stage's run script

def make_run(s: StageScript) -> list[str]:
    """2 — make the run: `run-N`, the next number no folder holds, by one make that fails where the
    folder is there already, so two starts never share one run; then change into it, the script's one
    change of folder. A dry run makes none, and stays in its stage folder (jobs.md § 4, block 2)."""
    return ['stage="."',
            'if [ -z "$dry" ]; then',
            *(f"  {line}" for line in numbered(s.files, "run", "run")),
            '  cd -- "$run"',
            '  stage=".."',
            "fi",
            f'zip="$stage/"{q(s.files.name("zip"))}   # the stage folder\'s zip, until the opener copies it in']


def started(s: StageScript) -> list[str]:
    """3 — started.json, the run's first record and its address: the time, the host, this script's
    process, its start time and the boot; with a scheduler, the job ID and the cluster; the wall it
    is told, `FEMKIT_WALL_S`; with a job, the number of the job's start it runs in,
    `FEMKIT_JOB_START_NUMBER`; and each role the scheduler granted, in femkit's names. The job's start,
    `FEMKIT_JOB_STARTED`, the one its job set, or now where none was set. A dry run records nothing."""
    lines = [*process_lines(), ADDRESS,
             f'[ -z "${{{GRANTED["id"]}:-}}" ] || started+=", \\"cluster\\": $(json_text {q(s.target.identity)})"']
    lines += [f'[ -z "${{{GRANTED[r]}:-}}" ] || started+=", \\"{r}\\": $(json_text "${{{GRANTED[r]}}}")"'
              for r in JOB_ROLES]
    lines += [WALL_HELD,
              f'case "${{{JOB_START_NUMBER}:-}}" in ""|*[!0-9]*) ;; '
              f'*) started+=", \\"job_start\\": $((10#${JOB_START_NUMBER}))" ;; esac',
              f'[ -n "$dry" ] || record {q(s.files.name("started"))} "{{$started}}"', clock()]
    return lines


def traps(s: StageScript) -> list[str]:
    """5 — one EXIT trap, run however the script ends: a script that stopped on its own before
    ended.json writes it, `stopped before its end`, with its reason; then the monitor is stopped
    and given its 10 seconds. One handler for every stop signal: it logs the signal into the log
    directly and exits 128 + its number, writing no ended.json. USR1 and USR2 are logged."""
    log = q(log_of(s))
    early = s.files.stop("before-end", ())
    polls = round(documents.MONITOR_CLOSE / MONITOR_POLL)    # how often it looks for the monitor's close
    doing = coded_text(early + ": {doing} ended with exit {status}", "before-end",
                       doing=Expanded("$doing"), status=Expanded("$status"))
    return ['doing=""', 'reason=""', 'reason_said=""', 'stopped=""', 'stopped_said=""', 'stopped_by=""',
            'ended_written=""', 'monitor=""',
            'stop() { stopped=$1; stopped_said=$2; echo "femkit: $2"; exit 1; }',
            "on_exit() {",
            "  local status=$?",
            "  set +e",
            "  trap - EXIT",
            '  if [ -z "$stopped_by" ] && [ -z "$ended_written" ]; then',
            f'    local why={q(early)} coded="$stopped"',
            '    if [ -n "$stopped" ]; then why+=": $stopped_said"',
            f'    elif [ -n "$doing" ]; then why+=": $doing ended with exit $status"; coded={doing}',
            f'    else coded={coded_text(early, "before-end")}; fi',
            f'    record {q(s.files.name("ended"))} "{{\\"schema\\": {ENDED_SCHEMA}, \\"status\\": $status, '
            '\\"time\\": \\"$(now)\\", \\"reason\\": $coded}"',
            f'    printf \'%s femkit: %s\\n\' "$(now)" "$why" >> {log}',
            "  fi",
            '  if [ -n "$monitor" ]; then       # once it opened its log it answers SIGTERM with its closing lines',
            "    local n=0",
            f'    while [ ! -e {q(s.files.name("monitor_log"))} ] && kill -0 "$monitor" 2>/dev/null && '
            f'[ "$n" -lt {polls} ]; do sleep {MONITOR_POLL}; n=$((n + 1)); done',
            '    kill -TERM "$monitor" 2>/dev/null',
            f'    while kill -0 "$monitor" 2>/dev/null && [ "$n" -lt {polls} ]; do '
            f'sleep {MONITOR_POLL}; n=$((n + 1)); done',
            "  fi",
            "  exec >&- 2>&-",
            '  [ -z "$tee_pid" ] || wait "$tee_pid" 2>/dev/null',
            '  exit "$status"',
            "}",
            "on_signal() {",
            "  set +e",
            "  stopped_by=$1",
            f"  printf '%s femkit: stopped by SIG%s\\n' \"$(now)\" \"$1\" >> {log}",
            '  exit $((128 + $(kill -l "$1")))',
            "}",
            f"going_on() {{ printf '%s femkit: SIG%s received; the run goes on\\n' \"$(now)\" \"$1\" >> {log}; }}",
            'if [ -z "$dry" ]; then          # a dry run sets no trap: it records nothing, however it ends',
            "  trap on_exit EXIT",
            f"  for signal in {' '.join(STOP_SIGNALS)}; do trap \"on_signal $signal\" \"$signal\"; done",
            f"  for signal in {' '.join(GOING_ON)}; do trap \"going_on $signal\" \"$signal\"; done",
            "fi"]


def gpus(s: StageScript) -> list[str]:
    """6 — with GPUs asked: the model the driver reports, added to started.json, no count; and,
    with no device visible — the scheduler's grant, else CUDA_VISIBLE_DEVICES, else the driver's
    own list — a stop with that reason."""
    n = s.resources.gpus
    if not n:
        return ["# no GPU asked for"]
    visible = f"${{{GRANTED['gpus']}:-${{CUDA_VISIBLE_DEVICES:-}}}}"
    smi = q(GPU_QUERY[0])
    return ['doing="looking for the GPUs asked for"',
            f'visible="{visible}"',
            f'if [ -z "$visible" ] && command -v {smi} >/dev/null; then visible=$({smi} -L 2>/dev/null || true); fi',
            'model=""',
            f"if command -v {smi} >/dev/null; then "
            f"model=$({smi} --query-gpu=name --format=csv,noheader 2>/dev/null | head -n 1 || true); fi",
            f'if [ -n "$model" ] && [ -n "$dry" ]; then echo "the GPU the driver reports: $model"; '
            f'elif [ -n "$model" ]; then started+=", \\"gpu_model\\": $(json_text "$model")"; '
            f'record {q(s.files.name("started"))} "{{$started}}"; fi',
            f'[ -n "$visible" ] || {stopping(s.files, "no-gpu", gpus=count(n, "GPU"))}']


def entry_block(env: Environment, what: str, files: RunCatalogue) -> list[str]:
    """Enter ``env`` as block 7 enters any: a clean start, then its entry's lines — the machine's
    preamble verbatim, then the activation of the environment by its name, a failed one stopping the
    run — each absolute file the preamble sources checked readable first, and the manager whose own
    hook the shell function's form evaluates checked there; after the preamble, the activate
    script's form stops, saying so, where nothing put its script on PATH; unset variables allowed
    while they run, `-e` kept."""
    *before_, last = env.entry.activation
    manager, script = env.entry.manager, env.entry.script
    return [f'doing="entering {what}"',
            *env.start,
            *(f"[ -r {q(f)} ] || {stopping(files, 'unreadable-source', by=by, file=f)}"
              for f, by in env.entry.sources()),
            *([f"[ -x {q(manager)} ] || {stopping(files, 'no-manager', manager=manager)}"] if manager else []),
            "set +u", *env.entry.preamble,
            *([f"command -v {q(script)} >/dev/null || {stopping(files, 'no-script', line=last, script=script)}"]
              if script else []),
            *before_,
            f"{last} || {stopping(files, 'no-environment', managed=env.managed)}", "set -u"]


def verifying(env: Environment, what: str, files: RunCatalogue) -> list[str]:
    """Verify the environment entered, as block 8 does: the variable the manager's activation sets
    names an environment of its name, and its own python is there; that prefix is `$prefix` from
    here on."""
    return [f'doing="verifying {what}"',
            f'active="${{{env.active}:-}}"',
            f'[ -n "$active" ] && [ "${{active##*/}}" = {q(env.managed)} ] || '
            f'{stopping(files, "wrong-environment", active=Expanded("${active:-none}"), managed=env.managed)}',
            'prefix="$active"',
            f'python="$prefix/{layout.PYTHON}"',
            f'[ -x "$python" ] || {stopping(files, "no-python", python=Expanded("$python"))}']


def enter(s: StageScript) -> list[str]:
    """7 — a clean start, then enter the environment: the machine's preamble, then its activation of
    the environment by its name."""
    return entry_block(s.environment, f"the environment {s.environment.name}", s.files)


def opener_words(s: StageScript) -> str:
    """The opener's arguments, as block 8 runs it: the stage folder; the manifest of the prefix it
    entered, where the envs domain's layout puts it (envs.md § 4.3); each record it reads and writes,
    by the catalogue's names; and each file it copies in, the catalogue's one list of them (jobs.md
    §§ 1.1, 4.1)."""
    f = s.files
    named = [("--request", f.name("request")), ("--prepared", f.name("prepared")), ("--machine", f.name("machine")),
             ("--zip", f.name("zip")), ("--script", f.name("script")), ("--outputs", f.record(documents.OUTPUTS)),
             ("--shared", f.record(documents.SHARED)), ("--ended", f.name("ended")),
             ("--checked", f.record(documents.CHECKED))]
    named += [("--copy", name) for name in s.copies]
    return (f'--stage "$stage" --manifest "$prefix/"{q(layout.manifest_file(Path()))} '
            + " ".join(f"{flag} {q(value)}" for flag, value in named))


def verify(s: StageScript) -> list[str]:
    """8 — verify the environment entered, its own python — `{python}` from here on — and that the
    command's program, and with ranks > 1 its launch line's, resolves inside its prefix; then run the
    opener, from the stage folder's zip, the run's one check that femkit's programs load here, which
    copies in the prepared files and links what the stage takes — where it does not exit 0, the run
    stops with its reason; the zip is the run's copy from then on. The opener hands back the install
    of the environment entered, read from its prefix's manifest, which the script adds to
    started.json as `install`, never stopping on it. A dry run's opener says what it would copy and
    link, and the install it would record, and the script then says what it would run, records
    nothing, and exits 0 (`dry_run`)."""
    programs = [w for w in (s.command[0], *(launch_line(s)[:1] if s.resources.ranks > 1 else ()))
                if not parsed(w)]
    program, prefix = Expanded("$1"), Expanded("$prefix")
    return [*verifying(s.environment, f"the environment {s.environment.name}", s.files),
            "inside() {",
            "  local found",
            f'  found=$(command -v -- "$1") || {stopping(s.files, "not-found", program=program, prefix=prefix)}',
            '  case "$(cd -- "$(dirname -- "$found")" && pwd -P)/" in "$(cd -- "$prefix" && pwd -P)"/*) ;; '
            f'*) {stopping(s.files, "outside", program=program, found=Expanded("$found"), prefix=prefix)} ;; esac',
            "}",
            *(f"inside {q(p)}" for p in programs),
            'doing="the opener"',
            "set +e",
            f'opened=$("$python" "$zip" {q(s.roles["opener"])} {opener_words(s)} ${{from:+--from "$from"}}'
            f' ${{dry:+--dry-run}})',
            "status=$?",
            "set -e",
            'doing=""',
            'if [ "$status" -ne 0 ]; then',
            f'  [ -n "$opened" ] || opened={coded(s.files, "opener", status=Expanded("$status"))}',
            f'  stop "$opened" {said(s.files, "opener", status=Expanded("$status"))}',
            "fi",
            f'[ -n "$dry" ] || {{ started+=", \\"{documents.INSTALL}\\": $opened"; '
            f'record {q(s.files.name("started"))} "{{$started}}"; }}',
            '[ -z "$dry" ] || { dry_run; exit 0; }',
            f"zip={q(s.files.name('zip'))}   # the run's copy, from here on"]


def variables(s: StageScript) -> list[str]:
    """9 — the environment's thread variables set to the threads per rank, its fixed variables to
    their values; the job's wall, `FEMKIT_WALL_S`, as its job set it — an outer one kept over the
    request's, where the request states one (jobs.md § 4, block 9)."""
    d = s.definition
    set_to = {**{v: str(s.resources.threads) for v in d.thread_variables}, **d.fixed_variables}
    lines = [f"export {k}={q(v)}" for k, v in set_to.items()] + wall_told(s.resources)
    return lines or ["# the environment sets no variable, and the request states no wall"]


def monitor(s: StageScript) -> list[str]:
    """10 — the monitor, on `{python}` at nice 19 in the background, watching this script's own
    process, given the cores the run uses and the records a set's word is read from, the run's own
    `ended.json` and `checked.json` among them; for a solve, its parser, from the run's zip, its
    messages and its records, `progress.json` and `reading.json`, and, for a loop, how it runs and its
    sets, and, for a run of sets, its index, `sets.json`, which says the sets taken over (jobs.md § 4,
    block 10; § 4.3); its start and any error loading it into the log."""
    f = s.files
    flags = ['--watch-pid "$$"', f"--cores {s.resources.cores}",
             *([f"--gpus {s.resources.gpus}"] if s.resources.gpus else []),
             f"--log {q(f.name('log'))}", f"--writes {q(f.name('monitor_log'))}", f"--util {q(f.name('util'))}",
             word_records(s)]
    if s.parser is not None:
        flags += ['--zip "$zip"', f"--parser {q(s.parser)}", f"--messages {q(f.name('messages'))}",
                  f"--progress {q(f.record(documents.PROGRESS))}", f"--reading {q(f.record(documents.READING))}",
                  *([f"--loop {s.loop}", "--sets", *(q(n) for n in s.sets)] if s.loop is not None else []),
                  *([f"--index {q(f.record(documents.SETS))}"] if s.loop == documents.RUN_OF_SETS else [])]
    return ['doing="starting the monitor"',
            f'echo "femkit: monitor: starting {s.roles["monitor"]} from $zip on $python"',
            f'nice -n 19 "$python" "$zip" {q(s.roles["monitor"])} {" ".join(flags)} ${{{GRANTED["id"]}:+--in-job}} '
            f'>/dev/null 2>>{q(s.files.name("log"))} &',
            "monitor=$!"]


def command(s: StageScript) -> list[str]:
    """11 — where the request states a cut and it runs more than one rank, the cut first (`cut`);
    where the request states `before`, it next (`before`); then the command (`the_command`) — each
    after the last exited 0. For a run of sets, the cut once, then each set in turn (`each_set`)."""
    if s.loop == documents.RUN_OF_SETS:
        return each_set(s)
    return ['doing=""', 'reason=""', 'reason_said=""', "status=0", *cut(s), *before(s), *the_command(s)]


def cut(s: StageScript) -> list[str]:
    """The cut of the mesh a stage takes, for its ranks, where its request states one and it runs
    more than one rank, its output to the run's log (jobs.md § 4, block 11): where it does not exit
    0, its status and its reason, `cut-failed`, kept, and nothing after it run — for a run of sets,
    no set (§ 5.6: it is one run). It writes into the run's own mesh folder, a folder of links the
    opener made (§ 4.1). The one writer of it, for a run and a run of sets alike."""
    if not (s.cut and s.resources.ranks > 1):
        return []
    return [f'echo "femkit: the cut: "{q(shlex.join(s.cut))}',
            "set +e",
            words(s.cut),
            "status=$?",
            "set -e",
            f'if [ "$status" -ne 0 ]; then reason={coded(s.files, "cut-failed", status=Expanded("$status"))}; '
            f'reason_said={said(s.files, "cut-failed", status=Expanded("$status"))}; '
            'echo "femkit: $reason_said"; fi']


def before(s: StageScript, to: str = "") -> list[str]:
    """`before`, where the request states it, after what ran before it exited 0, on `{python}`, its
    output to the run's log — or, ``to``, the set's own: where it does not exit 0, its status and its
    reason kept, and the command not run, *stopped before the command* (jobs.md § 2). The one writer
    of it, for a run and each set of a run of sets."""
    if not s.before:
        return []
    return ['if [ "$status" -eq 0 ]; then',
            f'  echo "femkit: before the command: "{q(shlex.join(s.before))}',
            "  set +e",
            f"  {words(s.before)}{to}",
            "  status=$?",
            "  set -e",
            f'  if [ "$status" -ne 0 ]; then reason={coded(s.files, "before-command", status=Expanded("$status"))}; '
            f'reason_said={said(s.files, "before-command", status=Expanded("$status"))}; '
            'echo "femkit: $reason_said"; fi',
            "fi"]


def the_command(s: StageScript, to: str = "") -> list[str]:
    """The command, after what ran before it exited 0, as a child — through its environment's launch
    line when it runs more than one rank — its output to the run's log, or, ``to``, the set's own;
    its exit status kept. The one writer of it, for a run and each set of a run of sets."""
    argv = launched(s.command, s)
    return ['if [ "$status" -eq 0 ]; then',
            f'  echo "femkit: the command: "{q(shlex.join(argv))}',
            "  set +e",
            f"  {words(argv)}{to}",
            "  status=$?",
            "  set -e",
            '  echo "femkit: the command exited $status"',
            "fi"]


def each_set(s: StageScript) -> list[str]:
    """11, for a run of sets (jobs.md § 5.6): the cut once (`cut`), into the run's own mesh folder;
    where it exited 0, the take-over of the sets done in the newest run — every set anew with `--cold`
    — by the run itself; then each set not taken over, in turn, in its own folder below the run's:
    its start, each file the run takes and each input its words name linked in by its name, then
    `before`, the command — each output to the set's own log — and the check, each the one a run has,
    then its `ended.json`. A set that fails leaves the rest to run: sets take nothing from each other."""
    f = s.files
    to = f" >> {q(f.name('log'))} 2>&1"
    taken = [sh.in_run.split("/")[0] for sh in s.shares]
    named = [w for w in (*(s.before or ()), *(s.check or ()), *s.command) if w in s.inputs and "/" not in w]
    body = [*before(s, to), *the_command(s, to), *(the_check(s) if s.check else [])]
    return ['doing=""', 'reason=""', 'reason_said=""', "status=0", *cut(s),
            "one_set() {",
            '  local name=$1 status=0 reason="" reason_said="" held=0 verdict="" doing=""',
            '  cd -- "$name"',
            f'  record {q(f.name("started"))} "{{\\"time\\": \\"$(now)\\", \\"host\\": $(json_text "$HOSTNAME")}}"',
            *(f'  ln -sfn -- ../{q(n)} {q(n)}' for n in dict.fromkeys([*taken, *named])),
            '  zip="../$zip"',
            '  echo "femkit: the set $name, in its folder"',
            *(f"  {line}" for line in body),
            f"  {ended_record(f)}",
            '  echo "femkit: the set $name ended, exit $status"',
            "}",
            'if [ "$status" -eq 0 ]; then',
            '  doing="the take-over of the sets done"',
            f'  "$python" "$zip" {q(s.roles["sets"])} take --prefix {q(f._numbered("run")[0])} {set_records(s)} '
            f'${{cold:+--cold}} {" ".join(q(n) for n in s.sets)}',
            '  doing=""',
            f"  for name in {' '.join(q(n) for n in s.sets)}; do",
            f'    [ ! -e "$name/{f.name("ended")}" ] || continue      # taken over',
            '    ( one_set "$name" ) || echo "femkit: the set $name stopped before its end"',
            "  done",
            "fi"]


def check(s: StageScript) -> list[str]:
    """12 — when the request states a check, however the command exited: the check (`the_check`).
    For a run of sets, each set's check ran in its own folder: the run's own verdict and outputs are
    written from its sets (jobs.md § 5.6) — its exit the run's status, where the run's own blocks
    before its sets, the cut among them, exited 0."""
    if s.loop == documents.RUN_OF_SETS:
        return ['verdict=""',
                'doing="the run\'s records from its sets"',
                "set +e",
                f'"$python" "$zip" {q(s.roles["sets"])} close {set_records(s)} {" ".join(q(n) for n in s.sets)}',
                "held=$?",
                "set -e",
                'if [ "$status" -eq 0 ]; then status=$held; fi',
                'if [ "$status" -eq 0 ]; then verdict=passed; fi',
                'doing=""']
    if not s.check:
        return ['verdict=""', "# the request states no check"]
    return the_check(s)


def the_check(s: StageScript) -> list[str]:
    """The check, on `{python}`, told the command's exit status in `FEMKIT_COMMAND_STATUS`, its
    output to check.log — so a failed solve's check reads its log and says why. The check writes its
    verdict, checked.json, and when passed — never for a command that did not exit 0 — outputs.json,
    its outputs made read-only (jobs.md § 2): the script computes nothing and records nothing of it;
    its exit status says whether it held, for the script's own exit (block 13). The one writer of it,
    for a run and each set of a run of sets."""
    log = q(s.files.name("check_log"))
    return ['verdict=""',
            'doing="the check"',
            "set +e",
            f'FEMKIT_COMMAND_STATUS="$status" {words(s.check)} > {log} 2>&1',
            "held=$?",
            "set -e",
            'if [ "$held" -eq 0 ] && [ "$status" -eq 0 ]; then verdict=passed; fi',
            'echo "femkit: the check ${verdict:-did not hold}"',
            'doing=""']


def set_records(s: StageScript) -> str:
    """The records a run of sets' program reads and writes, each by the catalogue's name."""
    return " ".join(q(w) for w in ("--writes", s.files.record(documents.SETS))) + " " + word_records(s)


def word_records(s: StageScript) -> str:
    """The records a set's word is read from (jobs.md § 5.6), each by the catalogue's name, as the run of
    sets' program and the monitor take them; the monitor reads the run's own `ended.json` and
    `checked.json` by them too (jobs.md § 4.3)."""
    f = s.files
    return " ".join(q(w) for w in ("--started", f.name("started"), "--ended", f.name("ended"), "--checked",
                                   f.record(documents.CHECKED), "--outputs", f.record(documents.OUTPUTS), "--before",
                                   f.record(documents.BEFORE)))


def finishing(files: RunCatalogue, finished: str) -> list[str]:
    """The one reader of "finished", ``finished`` by its path in femkit's zip, as block 13 runs it in
    a run, after `{python}`: from the run's copy of femkit's zip, given the run's records it reads and
    the one it writes, each by the catalogue's name (jobs.md § 4, block 13; § 5.2)."""
    return [files.name("zip"), finished, "--request", files.name("request"), "--ended", files.name("ended"),
            "--checked", files.record(documents.CHECKED), "--outputs", files.record(documents.OUTPUTS),
            "--writes", files.record(documents.FINISHED)]


def ended_record(files: RunCatalogue) -> str:
    """`ended.json`, written whole: the exit status, the time, and the reason, a code and its sentence,
    where there is one (jobs.md § 5.1) — the one line of it a run, and each set of a run of sets,
    writes (§ 5.6)."""
    return (f'record {q(files.name("ended"))} "{{\\"schema\\": {ENDED_SCHEMA}, \\"status\\": $status, '
            '\\"time\\": \\"$(now)\\", \\"reason\\": ${reason:-null}}"')


def ended(s: StageScript) -> list[str]:
    """13 — ended.json, the command's exit status and its reason, a code and its sentence where it has
    one (jobs.md § 5.1); then, with the environment still entered, the one reader of "finished" on
    `{python}`, which writes `finished.json` where the run finished — what failed of it said in the
    log, never the script's exit. The script exits with the command's status, or with 1 when it was 0
    and the check did not pass."""
    lines = [ended_record(s.files),
             "ended_written=1",
             'echo "femkit: ended, exit $status"',
             "set +e",
             f'"$python" {" ".join(q(w) for w in finishing(s.files, s.roles["finished"]))}',
             "set -e"]
    if s.check:
        lines.append('[ "$status" -ne 0 ] || [ "$verdict" = passed ] || exit 1')
    return [*lines, 'exit "$status"']


#: How a dry run reads an input femkit rendered (models.md § 9.1): read twice, its comment marker
#: is the text before the parameters block's first fence; then each line that marker opens with
#: the word before an origin, with the line directly below it, and the parameters block whole.
PROVENANCE = ("NR == FNR { i = index($0, a); if (i) { m = substr($0, 1, i - 1); gsub(/^[ \\t]+|[ \\t]+$/, \"\", m) } "
              "next } "
              "m == \"\" { exit } "
              "p { print; if (index($0, b)) p = 0; next } "
              "index($0, a) { p = 1; print; next } "
              "{ t = $0; sub(/^[ \\t]+/, \"\", t) } "
              "index(t, m \" \" o \" \") == 1 { print; if ((getline line) > 0) print line }")


def provenance(s: StageScript) -> list[str]:
    """Each input of ``s`` femkit rendered — one holding the parameters block's first fence — each
    entry under its origin, and its parameters block (`PROVENANCE`)."""
    if not s.inputs:
        return []
    first, last = form.PARAMETERS
    return [f"for input in {' '.join(q(i) for i in s.inputs)}; do",
            f'  if [ -f "$input" ] && grep -qF {q(first)} "$input"; then',
            '    said "the input $input, each value under its origin, and its parameters:"',
            f"    awk -v a={q(first)} -v b={q(last)} -v o={q(form.ORIGIN)} {q(PROVENANCE)} \"$input\" \"$input\"",
            "  fi",
            "done"]


def dry_run(s: StageScript) -> list[str]:
    """What `--dry-run` says, as shell lines, run at the end of block 8, once the environment is
    entered and verified and the opener said what it would copy and link (jobs.md § 4, blocks 1 and
    8): what runs before the command, the command as it would start it, through its environment's
    launch line where it would, and the check, each on the environment's own python, `$python` —
    and, whole, each input of the folder the words of what runs before it name, each set's own for a
    run of sets: a solve's groups check its `on_groups.json`, what it holds to the built geometry; each count and its source; the wall it is
    told; the environment it entered and its python; each file it takes, and from which stage; each
    input femkit rendered, each entry under the origin femkit wrote directly above it, and its
    parameters block, read by their markers (`programs/engines/form.py`; models.md § 9.1)."""
    res, source = s.resources, f"from {s.files.name('request')}"
    counts = [f"ranks: {res.ranks}, {source}", f"threads per rank: {res.threads}, {source}",
              f"GPUs: {res.gpus}, {source}"]
    env = s.environment
    read_before = [i for w in s.before or () for i in (w, *(f"{documents.SET_INPUTS}/{n}/{w}" for n in s.sets))
                   if i in s.inputs]          # a run of sets: each set's own (jobs.md § 5.6)
    return ["said() { local IFS=' '; printf '%s\\n' \"$*\"; }",
            *([f"said {q('before the command:')} {words(s.before)}"] if s.before else []),
            *(f"said {q(f'it reads {w}:')}; cat -- {q(w)}" for w in read_before),
            f"said {q('the command:')} {words(launched(s.command, s))}",
            f"said {q('the check:')} {words(s.check)}" if s.check else f"said {q('the check: none')}",
            *(f"said {q(line)}" for line in counts),
            f'said "wall: ${{{documents.WALL}:-none told}}"',
            f'said {q(f"the environment: {env.name} ({env.managed}), entered at")} "$prefix," '
            '"its python" "$python"',
            *(f"said {q(f'its preamble: {line}')}" for line in env.entry.preamble),
            *(f"said {q(f'entered by: {line}')}" for line in env.entry.activation),
            *(f"said {q(f'it takes {sh.file}, from {sh.folder}' + (f', as {sh.in_run}' if sh.linked else ''))}"
              for sh in s.shares),
            *provenance(s)]


# ------------------------------------------------------------------ a job's script (jobs.md § 4.2)

def job_one_start(s: JobScript) -> list[str]:
    """One start (jobs.md § 4.2): a second start of the same scheduler job, a requeue — its
    `FEMKIT_JOB_ID` the newest start record's job ID — prints one line saying why to standard error,
    writes nothing, and exits 2; a start with no `FEMKIT_JOB_ID`, or another one, is a new start,
    which writes its start record: when, the host, its process, its start time and the boot; with a
    scheduler, the job ID and the cluster, the run folder's machine's identity; with `--cold`, that it
    was; and the wall it runs under, in seconds, where it has one — one set outside kept, as a launch
    restating it sets it, else its request's — exported first as `FEMKIT_WALL_S`, which every stage
    is told (jobs.md §§ 4.2, 5); its number then exported, `FEMKIT_JOB_START_NUMBER`, so each run names
    the start it runs in (§ 5.1). Then, at once, the exit trap that writes that start's end record,
    `end-NNN.json`, NNN its number, as the job ends however it ends — its own end, a line of its own
    failing under strict mode, a stop signal (`job_traps`): when, the status it exits with, and the
    stop signal that ended it, by its name, or null; then it closes the job's log and waits for it. A
    dry run passes it, writing nothing and setting no trap; a requeue and a start refused before its
    record write no end."""
    f, job_id = s.files, GRANTED["id"]
    before_, _, after = f._numbered("start")
    end_before, end_digits, end_after = f._numbered("end")
    return [*process_lines(),
            *wall_told(s.resources),
            'signalled=""                    # the stop signal that ends the job, by its name (job_traps)',
            "on_exit() {",
            "  local status=$?",
            "  set +e",
            "  trap - EXIT",
            '  record "$end" "{\\"time\\": \\"$(now)\\", \\"status\\": $status, \\"signal\\": $(json_text "$signalled")}"',
            "  exec >&- 2>&-",
            '  [ -z "${tee_pid:-}" ] || wait "$tee_pid" 2>/dev/null',
            '  exit "$status"',
            "}",
            "newest_start() {",
            '  local held best="" n=-1 k',
            f"  for held in {q(before_)}[0-9]*{q(after)}; do",
            '    [ -e "$held" ] || continue',
            f"    k=${{held#{before_}}}; k=${{k%{after}}}",
            '    case "$k" in *[!0-9]*) continue ;; esac',
            '    [ "$((10#$k))" -le "$n" ] || { n=$((10#$k)); best=$held; }',
            "  done",
            "  printf '%s' \"$best\"",
            "}",
            'if [ -z "$dry" ]; then',
            "  newest=$(newest_start)",
            f'  if [ -n "${{{job_id}:-}}" ] && [ -n "$newest" ] && '
            f'grep -qF "\\"id\\": $(json_text "${{{job_id}}}")" "$newest"; then',
            f'    echo "femkit:" {said(f, "requeued", job=Expanded("$" + job_id))} >&2',
            "    exit 2",
            "  fi",
            *(f"  {line}" for line in numbered(f, "start", "start")),
            f"  {ADDRESS}",
            f'  [ -z "${{{job_id}:-}}" ] || started+=", \\"id\\": $(json_text "${{{job_id}}}"), '
            f'\\"cluster\\": $(json_text {q(s.target.identity)})"',
            '  [ -z "$cold" ] || started+=\', \\"cold\\": true\'',
            f"  {WALL_HELD}",
            '  record "$start" "{$started}"',
            f'  export {JOB_START_NUMBER}="$n"',
            f'  end=$(printf {q(f"{end_before}%0{end_digits}d{end_after}")} "$n")   # its end bears its number',
            "  trap on_exit EXIT",
            "fi"]


def job_traps(s: JobScript) -> list[str]:
    """Its traps (jobs.md § 4.2, as a run script's block 5): one handler for every stop signal, which
    logs it, keeps its name for the end record, and exits 128 + its number once the stage that runs
    has stopped — the signal reaches that stage's whole process group, and no later stage starts; the
    exit trap set with its start (`job_one_start`) writes its end on the way out."""
    log = q(log_of(s))
    return ["on_signal() {",
            "  set +e",
            "  signalled=$1",
            f"  printf '%s femkit: stopped by SIG%s; no later stage starts\\n' \"$(now)\" \"$1\" >> {log}",
            '  exit $((128 + $(kill -l "$1")))',
            "}",
            'if [ -z "$dry" ]; then',
            f"  for signal in {' '.join(STOP_SIGNALS)}; do trap \"on_signal $signal\" \"$signal\"; done",
            "fi"]


def job_said(s: JobScript) -> list[str]:
    """Its process ID and the line that stops it, `femkit job cancel <its folder>`, its folder named
    where it runs (`at`), with the plain `kill -TERM -<pgid>` beside it for a machine with no femkit;
    `FEMKIT_JOB_STARTED` set once, for every stage (jobs.md §§ 1, 4.2)."""
    return ['at() { local p; p=$(cd -- "$here/$1" 2>/dev/null && pwd -P) || p=$here/$1; printf \'%q\' "$p"; }',
            'pgid=$(ps -o pgid= -p "$$" | tr -d " ")',
            'if [ -z "$dry" ]; then',
            '  echo "femkit: job ' + _literal(s.name) + ', process $$; to stop it: femkit job cancel $(at .) -- or, '
            'with no femkit: kill -TERM -$pgid"',
            "fi",
            clock()]


def job_stages(s: JobScript) -> list[str]:
    """Each stage in its order (jobs.md § 4.2): kept, where its newest run finished — what it made is
    taken, and it does not run again — but with `--cold`, which runs every stage; left out, where a
    stage it takes from has no finished newest run — but the stage of the run `--from` names — named
    with what it waits on; held back, where prep held it back and wrote no folder for it, named so and
    not run; run otherwise, its run script in its stage folder, making its next run.
    Whether a run finished is the answer the one reader of "finished" recorded at its end,
    `finished.json` in the stage's newest run: a run stopped before its end recorded none. Each is
    written on the job's log, with why. A dry run asks each run script's own dry run what it would run;
    a stage it would run counts as finished for the stages after it, and one that takes from such a
    stage would run after it, its run script's dry run not asked, since it can link nothing that stage
    has not made yet (§ 4.4)."""
    f = s.files
    run_before = f._numbered("run")[0]
    done, script = f.record(documents.FINISHED), f.name("script")
    lines = ["newest_run() {",
             '  local held best="" n=-1 k',
             f'  for held in "$1"/{q(run_before)}[0-9]*; do',
             '    [ -d "$held" ] || continue',
             f"    k=${{held##*/{run_before}}}",
             '    case "$k" in *[!0-9]*) continue ;; esac',
             '    [ "$((10#$k))" -le "$n" ] || { n=$((10#$k)); best=$held; }',
             "  done",
             "  printf '%s' \"$best\"",
             "}",
             f'finished() {{ local newest; newest=$(newest_run "$1"); [ -n "$newest" ] && [ -e "$newest/"{q(done)} ]; }}',
             'from_is() { [ -n "$from" ] && [ "$(dirname -- "$from")" = "$(cd -- "$1" && pwd -P)" ]; }',
             'would=" "                       # a dry run: each stage it would run, finished for those after it',
             'would_run() { case "$would" in *" $1 "*) return 0 ;; esac; return 1; }',
             "every=0",
             'failed=""',
             "stage() {",
             '  local folder=$1 label=$2 status=0 taken after=""',
             "  shift 2",
             '  if [ -z "$cold" ] && finished "$folder"; then echo "femkit: $label: kept: its newest run finished"; return; fi',
             '  for taken in "$@"; do',
             '    if [ -n "$dry" ] && would_run "$taken"; then after=$taken; continue; fi',
             '    if ! finished "$taken" && ! from_is "$taken"; then',
             '      echo "femkit: $label: left out: it takes from $taken, whose newest run did not finish"',
             "      every=1",
             "      return",
             "    fi",
             "  done",
             '  if [ -n "$dry" ]; then',
             '    would+="$folder "',
             '    if [ -n "$after" ]; then',
             '      echo "femkit: $label: would run, after $after, which this job runs first"',
             "      return",
             "    fi",
             '    echo "femkit: $label: would run, its run script says:"',
             f'    ( cd -- "$folder" && bash {q(script)} --dry-run ${{from:+--from "$from"}} ) || '
             'echo "femkit: $label: its dry run stopped"',
             "    return",
             "  fi",
             '  echo "femkit: $label: runs"',
             f'  ( cd -- "$folder" && exec bash {q(script)} ${{from:+--from "$from"}} ${{cold:+--cold}} ) || status=$?',
             '  if finished "$folder"; then echo "femkit: $label: finished"; return; fi',
             '  echo "femkit: $label: did not finish, exit $status"',
             "  every=1",
             f'  failed+="  $label: $(newest_run "$folder")/"{q(f.name("log"))}$\'\\n\'',
             "}",
             'held_back() { echo "femkit: $2: held back at prep: it has no folder, and is not run"; every=1; }']
    for st in s.stages:
        lines.append(" ".join(["held_back" if st.held_back else "stage", q(st.folder), q(st.label),
                               *(q(t) for t in st.takes)]))
    return lines


def job_end(s: JobScript) -> list[str]:
    """Its end (jobs.md § 4.2): where a stage failed, which stage, its run's log, and that launching
    the job again runs what has not finished; then the job's next line to type (§ 1.2) — each folder
    named from its own folder as it runs (`at`, § 1). It exits 0 only when every stage finished —
    kept, or run and finished — otherwise 1."""
    return ['if [ -n "$failed" ]; then',
            "  echo \"femkit: what did not finish, each with its run's log:\"",
            "  printf '%s' \"$failed\"",
            '  echo "femkit: launching the job again runs what has not finished: femkit job launch $(at .)"',
            "fi",
            *(['echo "femkit: next:"', *(f"echo {_said_at(line)}" for line in s.next)] if s.next else []),
            'exit "$every"']


def _said_at(line: NextLine) -> str:
    """A line the job ends with as one double-quoted shell word, indented: the folder it names, where
    it names one, by its full path where the script runs (`at`)."""
    if line.folder is None:
        return '"  ' + _literal(line.text) + '"'
    before, _, after = line.text.partition(MARK)
    return '"  ' + _literal(before) + f"$(at {q(line.folder)})" + _literal(after) + '"'


Block = tuple[int | None, str, Callable]   # its number in jobs.md § 4's table, or none; what it does; its lines

#: A stage folder's run script: its thirteen blocks, in order (jobs.md § 4).
RUN: tuple[Block, ...] = tuple((n, title, block) for n, (title, block) in enumerate((
    ("arguments, strict mode, in its stage folder", arguments),
    ("make the run", make_run),
    ("started.json, the run's address", started),
    ("the run's log", tee),
    ("traps", traps),
    ("the GPUs asked for", gpus),
    ("a clean start, and enter the environment", enter),
    ("verify the environment entered, and run the opener", verify),
    ("threads, fixed variables and the wall", variables),
    ("start the monitor", monitor),
    ("the command", command),
    ("the check", check),
    ("ended.json", ended),
), 1))
#: A job folder's script, `job.sh`: it opens as a run script does — strict mode, its log, its traps —
#: with its one start, then each stage in its order, then its end (jobs.md § 4.2).
JOB: tuple[Block, ...] = ((None, "arguments, strict mode, in its own folder", arguments),
                          (None, "one start", job_one_start),
                          (None, "the job's log", tee),
                          (None, "traps", job_traps),
                          (None, "its process, the line that stops it, and its clock", job_said),
                          (None, "each stage in its order", job_stages),
                          (None, "its end", job_end))


def render(s: Script) -> str:
    """The script of ``s``: its blocks in order, each under the line naming it. A run script's dry
    run (`dry_run`) is declared before its blocks, so block 8 can call it."""
    if isinstance(s, StageScript):
        lines = ["#!/bin/bash",
                 f"# The run script of {s.name}, made by femkit for {s.target.name} (jobs.md § 4). `bash "
                 f"{s.files.name('script')}` in",
                 "# its stage folder makes its next run and runs it, as job.sh does; `--dry-run` says what it would run.",
                 "dry_run() {", *(f"  {line}" for line in dry_run(s)), "}"]
        blocks = RUN
    else:
        lines = ["#!/bin/bash",
                 f"# The job {s.name}, made by femkit for {s.target.name} (jobs.md § 4.2). `bash "
                 f"{s.files.name('job_script')}` in its folder",
                 "# runs its stages in order, with or without femkit; `--dry-run` says what it would do."]
        blocks = JOB
    for n, title, block in blocks:
        lines += ["", f"# {n} · {title}" if n else f"# {title}", *block(s)]
    return "\n".join(lines) + "\n"


def submit(s: JobScript) -> str:
    """`submit.sh`, on a machine with a scheduler (jobs.md § 4.4): what the scheduler granted exported
    under femkit's name for each role, from its kind's `job_variables`, then `job.sh`, unchanged, run
    in the job's folder, where the scheduler starts it. Its header, the kind's `header`, is not
    declared yet (jobs.md § 7; plan § 4, M4)."""
    granted = s.target.kind.job_variables
    return "\n".join([
        "#!/bin/bash",
        f"# The job {s.name}, as its scheduler starts it on {s.target.name} (jobs.md § 4.4): what the scheduler",
        f"# granted under femkit's names, then {s.files.name('job_script')}, unchanged.",
        *(f'[ -z "${{{granted[r]}:-}}" ] || export {GRANTED[r]}="${{{granted[r]}}}"' for r in JOB_ROLES
          if r in granted),
        f'exec bash {q(s.files.name("job_script"))} "$@"']) + "\n"
