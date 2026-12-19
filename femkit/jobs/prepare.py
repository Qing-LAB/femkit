"""Preparing a study's folders for a machine (jobs.md § 3): what `study prep` decides for each stage
folder and each job folder it writes, in its plan, before anything is written — the request, its
files and the machine's record given, never read from disk — so every refusal comes first, and each
folder and its prepared files are written together.

The machine is the folder's own copy of its record, `machine.toml`, taken at its first prep and never
changed: a later prep reads the copy. Every missing statement, and one that contradicts the record,
is refused; what the record says of the request — an environment not installed there, a request no
node holds — is shown as a warning, and the folder is prepared as asked (framework.md § 4). Nothing
here probes, and only `commit` and `folders.write` write: `stage` and `job` return what prep writes,
so a refusal writes nothing. What every job on a machine needs of its record, whatever it runs — its
activation stated, a manager kind femkit has — is `record_checked`, the step prep checks the machine
by before anything else. What writes this machine's record is said from one source, `record_steps`,
which `doctor` and the machine's refusals read — `config init` first while a key the person states
is unset, by config's one builder of that step (`settings.steps`, config.md § 3.2). The codes of the
machine's refusals are exported here, where they are raised, so a reader tells them apart by kind
and code (core.md § 9).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Iterable, Mapping

from femkit.config import settings
from femkit.core import persist, reading, text, view
from femkit.core.commandline import spelling
from femkit.core.errors import Refusal, Refused, Unstated, UsageError
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import DefinitionError, Measure, Number
from femkit.core.units import MEMORY_LETTERS
from femkit.core.sentence import Sentence, lines, numeral, say
from femkit.definitions import catalogue
from femkit.definitions.programs import beside, is_path, monitor, reached
from femkit.definitions.models import SchedulerKind
from femkit.envs import manager, start, state as env_state, toolchain
from femkit.envs.requests import ENV_LIST
from femkit.jobs import folder as run_folder, folders, layout, record, script
from femkit.jobs.folder import RunFolder
from femkit.jobs.folders import Prepared
from femkit.jobs.record import LOCAL, MachineRecord, NotMeasured
from femkit.jobs.request import JobRequest, Resources, wall_seconds
from femkit.jobs.requests import JOB_MACHINES, StagesRequest
from femkit.models.study import JOB, QUEUE, SCHEDULER
from femkit.projects.door import Opened
from femkit.workflow import chosen

#: How a refusal names the option that chooses the machine (jobs.md §§ 1, 3): every command's is the
#: one field `requests.machine` makes, spelt as the command line spells it.
MACHINE = spelling("machine", StagesRequest.model_fields["machine"]).flag
#: The codes of the machine's refusals (jobs.md §§ 1, 3, step 2): another machine's record there, or
#: two run folders of this machine's, and none named; no record of the machine — the one `--machine`
#: names, or this machine's; this machine's record stale; a run folder whose copy of its machine's
#: record is another machine's (jobs.md § 1).
MACHINE_UNCHOSEN, NO_RECORD, STALE, MACHINE_DIFFERS = "machine-unchosen", "no-record", "stale", "machine-differs"


@dataclass(frozen=True)
class ChosenMachine:
    """The machine a folder is prepared for: its record's name, the record, and the record file a
    first prepare copies — None when the folder holds its copy already."""

    name: str
    record: MachineRecord
    copy: Path | None
    here: bool                     # the record is this machine's

    @property
    def machine(self) -> view.OtherMachine | None:
        """The machine a step for this machine's choice is for, where it is not this one (web.md § 7.2): what
        `view.command` takes a step there by."""
        return None if self.here else view.OtherMachine(self.name)


@dataclass
class Writing:
    """One folder, prepared: what prep writes into it — its request; the record's copy on a first
    prep; for a stage, femkit's zip of the programs its request names and its run script; for a job,
    `job.sh` and, on a machine with a scheduler, `submit.sh`; then `prepared.json`, last."""

    folder: Path
    request: str                   # the request's text, `folders.request_text`'s
    copy: Path | None              # the record a first prep copies; None: the folder's copy stays
    programs: list[str] | None     # the programs its zip is made for (`zipped`); none for a job's folder
    script: str                    # its run script, or its job's script
    prepared: Prepared
    submit: str | None = None      # a job's `submit.sh`, on a machine with a scheduler


def probe(ctx: Context, name: str) -> view.Action:
    """The probe that writes the record ``name``, run on the machine it describes, as the record's
    table declares it for its state (jobs.md § 9.3) — observed without comparing its settings, which
    only a record of this machine has: every state's, a current one's measuring it again — on that
    machine, for any record not this machine's (`record.of_this_machine`): on a cluster, its own
    record `cluster-a` is probed there, where the step is typed."""
    m = record.machine(ctx)
    f = record.facts(record.path(name), None)
    step = m.allowed(m.observe(f))[record.PROBE].next(f)
    return view.at(step, None if record.of_this_machine(name) else view.OtherMachine(name))


def record_steps(ctx: Context, name: str) -> tuple[view.Action, ...]:
    """What writes this machine's record ``name`` (envs.md § 7.2; workflow.md § 7) — the one source
    `doctor`'s row and the machine step's refusals read: `config init` first, asking each key the person
    states that is unset, since the probe is refused until then (jobs.md § 9.2); then the steps the
    record machine's table gives its state — a current record's, measuring it again where its
    environments changed since (jobs.md § 9.3)."""
    config = settings.load(ctx).config
    state, _, f = record.status(ctx, record.path(name), config)
    return (*settings.steps(settings.unstated(config, settings.ACTIVATION)), *record.machine(ctx).next(state, f))


# ------------------------------------------------------------------ step 2: the machine

def choose(ctx: Context, asked: str | None, again: Callable[[str], view.Action],
           run_folders: Mapping[str, RunFolder] = {}) -> ChosenMachine:
    """The record a first prepare takes (jobs.md § 3, step 2) — the jobs domain's one choice of a
    machine, whose run folder a study's stages are written in (jobs.md § 1): the one `--machine`
    names; with none, the one whose run folder, among the study's ``run_folders`` — each machine's
    folders, by its name — keeps a copy of its machine's record naming this machine's identity
    (`mine`), whatever the record is named here, refused, `machine-unchosen`, where two do, each with
    its step; with none such, `local` when no record of another machine is there — another machine's
    being one whose identity of the host is not this machine's (`record.of_this_machine`), or one
    that does not load, whose machine cannot be told — refused, `machine-unchosen`, when one is: each
    step ``again``, the command typed again naming it; a machine with no record, or a record of this
    machine that is `stale`, refused. A run folder of this machine's, found so or named, is read by
    this machine's record of that identity (`_found_record`), never refused for want of a record file
    by the run folder's name, which this machine need not keep (§ 1: "whatever its own record is
    named")."""
    held = mine(ctx, run_folders)
    named = list(held) if asked is None else [asked] if asked in held else []
    if len(named) > 1:
        raise Unstated(say("the run folders of {machines} each name this machine: name the machine to read or "
                           "prepare", machines=named), tuple(again(n) for n in named), code=MACHINE_UNCHOSEN,
                       subject=MACHINE)
    if named:
        name, file = named[0], _found_record(ctx, named[0], *held[named[0]])
        asked = name
    elif asked is None:
        found = record.listing()
        others = sorted(n for n, *_ in found if not record.of_this_machine(n))
        if others:
            raise Unstated(say("you keep records of other machines ({others}): name the machine to prepare for",
                               others=others), tuple(again(n) for n, *_ in found), code=MACHINE_UNCHOSEN, subject=MACHINE)
        file = record.path(LOCAL)
        if not file.is_file():
            raise Unstated(say("there is no record of this machine at {file}", file=file),
                           record_steps(ctx, LOCAL), code=NO_RECORD, subject=LOCAL)
        name = LOCAL
    else:
        file, name = _named_record(ctx, asked), asked
    copies = dict(held.values())
    r = copies[file] if file in copies else record.read(file)
    here = record.of_this_machine(r)
    if here and file not in copies and (drift := record.stale(r, settings.load(ctx).config)):
        raise Refused(say("the record {name} is stale — {drift}", name=name, drift=lines(drift, "; ")),
                      record_steps(ctx, name), code=STALE, subject=name)
    return ChosenMachine(name=name, record=r, copy=file, here=here)


def mine(ctx: Context, run_folders: Mapping[str, RunFolder]) -> dict[str, tuple[Path, MachineRecord]]:
    """Each machine, by its name, whose run folder — each of ``run_folders``, opened — keeps a copy of
    its machine's record naming this machine's identity (jobs.md § 1; `record.of_this_machine`), in
    order, with that copy's file and its record: what a command not given `--machine` reads on the
    machine a run folder was prepared for. A run folder's copy is its first folder's that holds one
    (`RunFolder.copy`); one that does not load names no machine here, and is refused once its run
    folder is chosen (`same_machine`)."""
    name = layout.read_once(ctx).name("machine")
    found: dict[str, tuple[Path, MachineRecord]] = {}
    for machine, rf in sorted(run_folders.items()):
        held = rf.copy()
        if held is not None and isinstance(held[1], MachineRecord) and record.of_this_machine(held[1]):
            found[machine] = (held[0] / name, held[1])
    return found


def _found_record(ctx: Context, name: str, copy: Path, held: MachineRecord) -> Path:
    """The record a run folder of this machine's, found by its machine's identity, is read by (jobs.md
    § 1): the record of its name, where this machine keeps one; else this machine's own record,
    where it names the identity the run folder's copy names; else that copy itself — so a study
    prepared on a workstation for a cluster and copied there is that cluster's run folder, whatever
    its record is named there. The copy is never checked for drift: a prep that reads the copy asks
    nothing more of the record (§ 3, step 2). Each record, looked at for whether it is there, is added
    to what the read rests on (api.md § 2.4)."""
    reading.looked(record.path(name))
    if record.path(name).is_file():
        return record.path(name)
    own = record.path(LOCAL)
    reading.looked(own)
    try:
        if own.is_file() and record.read(own).identity == held.identity:
            return own
    except DefinitionError:
        pass
    return copy


def same_machine(t: ChosenMachine, rf: RunFolder) -> None:
    """Refused, `machine-differs`, naming both, where a folder of the machine's run folder ``rf`` —
    each of its stage and job folders — keeps a copy of its machine's record whose identity is not
    the one the record ``t`` names here: a project moved whole, with its runs, to another machine is
    never read there as that machine's (jobs.md § 1). A copy that does not load is refused with its
    reason (jobs.md § 3, step 2)."""
    for folder in [*rf.stages().values(), *rf.jobs().values()]:
        copy = rf.copy_of(folder)
        if isinstance(copy, DefinitionError):
            raise copy
        if copy is not None and copy.identity != t.record.identity:
            raise Refused(say("{folder} is prepared for the machine {copied}, and the record {name} names {named}: a "
                              "run folder is one machine's", folder=rf.folder, copied=record.shown(copy.identity),
                              name=t.name, named=record.shown(t.record.identity)),
                          (view.command(JOB_MACHINES),), code=MACHINE_DIFFERS, subject=str(rf.folder))


# ------------------------------------------------------------------ the machine a reader of run facts takes

#: The refusals of prep's machine step, each by its kind and its code — each code exported by the
#: code that raises it (workflow.md § 7; core.md § 9): another machine's record there and none named,
#: no record of this machine, this machine's record stale, a run folder whose copy of its machine's
#: record is another machine's (jobs.md §§ 1, 3). Each refuses prep, writing nothing; `study flow`
#: carries it as a warning and draws the stages all the same. A `--machine` naming no record, the
#: person's slip, `UsageError` · `no-record`, is none of them.
MACHINE_STEP: frozenset[tuple[type[Refusal], str]] = frozenset({
    (Unstated, MACHINE_UNCHOSEN), (Unstated, NO_RECORD), (Refused, STALE), (Refused, MACHINE_DIFFERS)})


def machine_step(exc: Refusal) -> bool:
    """Whether ``exc`` is a refusal of prep's machine step (`MACHINE_STEP`), by its kind and code."""
    return any(isinstance(exc, kind) and exc.code == code for kind, code in MACHINE_STEP)


def machine(req: Any, ctx: Context, opened: Opened, study_name: str, verb: view.Verb) -> ChosenMachine:
    """The machine the request names, chosen as prep chooses it (jobs.md §§ 1, 3, step 2) — with none
    named, the one whose run folder of the study names this machine's identity — each refusal's next
    step ``verb`` typed again with each machine, and its run folder held to it (`held_to`)."""
    t = choose(ctx, req.machine, lambda name: chosen.again(req, opened, verb, machine=name),
               run_folder.of_study(ctx, opened, study_name))
    held_to(ctx, opened, study_name, t)
    return t


def held_to(ctx: Context, opened: Opened, study_name: str, t: ChosenMachine) -> None:
    """Refused, `machine-differs`, naming both, where the study's run folder for the machine ``t``
    keeps a copy of another machine's record in any of its folders (jobs.md § 1)."""
    same_machine(t, run_folder.opened(ctx, opened, study_name, t.name))


def _named_record(ctx: Context, asked: str) -> Path:
    file = record.path(asked)
    if not file.is_file():
        raise UsageError(say("there is no record {asked} at {file}", asked=asked, file=file),
                         (view.command(JOB_MACHINES), probe(ctx, asked)), code=NO_RECORD, subject=MACHINE)
    return file


# ------------------------------------------------------------------ step 3: statements

def kind_of(ctx: Context, t: ChosenMachine) -> SchedulerKind:
    """The scheduler kind the machine's record names; refused, `no-such-kind`, where femkit does not
    know it."""
    kinds = catalogue.schedulers(ctx)
    if t.record.scheduler.kind not in kinds:
        raise UsageError(say("the record {name} names the scheduler {kind}, which femkit does not know; it knows "
                             "{kinds}", name=t.name, kind=t.record.scheduler.kind, kinds=sorted(kinds)),
                         code="no-such-kind",
                         subject=t.record.scheduler.kind)
    return kinds[t.record.scheduler.kind]


def sends(kind: SchedulerKind) -> bool:
    """Whether a launch outside a job can send a job to a machine of the scheduler kind ``kind``: one
    with no scheduler; submitting through one is not built yet (jobs.md §§ 5, 7; plan § 4, M4)."""
    return not kind.commands


def launches(ctx: Context, t: ChosenMachine) -> bool:
    """Whether a launch can send a job to the machine ``t`` (`sends`): what prep offers as a next
    step, never a launch the machine cannot make (workflow.md § 7)."""
    return sends(kind_of(ctx, t))


def _activation(ctx: Context, t: ChosenMachine) -> None:
    """Refused as an unset setting (`settings.unset_refusal`): a record whose activation is unset
    (jobs.md § 3, step 3)."""
    unset = settings.unstated(t.record.settings, settings.ACTIVATION)
    if unset:
        raise settings.unset_refusal(unset, say("the record {name} holds no {key}, which every run script needs to "
                                                "enter its environment", name=t.name, key=unset[0]), t.machine,
                                     (probe(ctx, t.name),))


def record_checked(ctx: Context, t: ChosenMachine) -> None:
    """What every job on the machine ``t`` needs of its record, whatever it runs (jobs.md § 3, steps 3, 6;
    workflow.md § 7, the machine step): its activation stated, and a manager kind femkit has —
    each refused as prep refuses it."""
    _activation(ctx, t)
    _manager(ctx, t.name, t.record)


def statements(ctx: Context, t: ChosenMachine, kind: SchedulerKind, req: JobRequest, where: str) -> list[Issue]:
    """Refused: a resource the machine needs stated nowhere, a queue the record does not list, a
    record whose activation is unset, or one process with more than one rank (jobs.md § 3, step 3).
    What is not read is said, at each key a machine without a scheduler does not read (jobs.md
    § 2). A stage's request states its own counts alone; its job's, the queue, the wall and the
    memory a scheduler reads (jobs.md § 1.2)."""
    r, res = t.record, req.resources
    _activation(ctx, t)
    if req.one_process and res.ranks != 1:
        raise Refused(say("{where} runs one process but asks for {ranks}: set {fix}", where=where,
                          ranks=say(text.count(res.ranks, "rank")), fix="ranks = 1"), code="one-process",
                      subject="resources.ranks")
    if not req.is_job:
        return []
    if not kind.commands:
        return [Issue(severity="info", code="not-read", subject=where, key=f"resources.{k}",
                      sentence=say("{name} has no scheduler: {key} is not read", name=t.name, key=k))
                for k in Resources.holding(SCHEDULER) if getattr(res, k) is not None]
    missing = [k for k in Resources.holding(JOB) if k not in Resources.holding(QUEUE) and getattr(res, k) is None]
    if missing:
        raise Unstated(say("{name} has a scheduler, and {where} states no {missing}: femkit sets no default",
                           name=t.name, where=where, missing=missing),
                       code="resource-unstated", subject=f"resources.{missing[0]}")
    if res.partition is None:
        raise Unstated(say("{name} has a scheduler, and {where} names no queue: {partition}, and {qos} where the "
                           "record lists one for it", name=t.name, where=where, partition="partition", qos="qos"),
                       code="queue-unstated", subject="resources.partition")
    if not isinstance(r.queues, list) or not r.queues:
        why = Sentence.plain(r.queues.unknown) if isinstance(r.queues, NotMeasured) else say("it lists none")
        raise Unstated(say("the record {name} names no queue this account may submit to: {why}", name=t.name, why=why),
                       (probe(ctx, t.name),),
                       code="queue-unstated", subject="resources.partition")
    if not any(q.partition == res.partition and q.qos == res.qos for q in r.queues):
        queues = [say("{queue} ({fit})", queue=_queue(q.partition, q.qos), fit=_queue_fit(ctx, q, res))
                  for q in r.queues]
        known = any(q.partition == res.partition for q in r.queues)
        raise Refused(say("{queue} is not one of {name}'s queues: {queues}", queue=_queue(res.partition, res.qos),
                          name=t.name, queues=queues),
                      code="queue-unknown", subject="resources.qos" if known else "resources.partition")
    return []


def _queue(partition: str | None, qos: str | None):
    """A queue as a sentence names it: its partition and its QOS, `p1/q1`, or `p1/(no QOS)`."""
    return f"{partition}/{qos}" if qos else say("{partition}/(no QOS)", partition=partition)


# ------------------------------------------------------------------ step 5: the fit

def mebibytes(ctx: Context, memory: str) -> int:
    """A request's memory in whole MiB, rounded up, as a record keeps memory: its number and its
    letter's unit — the binary multiple it means (`MEMORY_LETTERS`) — read and converted by the unit
    table, the one reader of a quantity (core.md § 11; framework.md § 1, rule 3)."""
    units = catalogue.units(ctx)
    held = units.measure(Measure[Number](value=int(memory[:-1]), unit=MEMORY_LETTERS[memory[-1]]))
    return math.ceil(units.convert(held, record.MEBIBYTE))


def _over_queue(ctx: Context, q: record.Queue, res: Resources) -> list[Sentence]:
    """Each limit of the queue the request is over, with its numbers; a limit not stated, or
    stated `unlimited` or unknown, is not counted (jobs.md § 3, step 5)."""
    over = []
    asked = wall_seconds(res.wall or "")
    limit = wall_seconds(q.max_time) if isinstance(q.max_time, str) else None
    if asked is not None and limit is not None and asked > limit:
        over.append(say("wall {wall} over its {limit}", wall=res.wall, limit=q.max_time))
    for what, wanted, cap in (("cores", res.cores, q.max_cpus),
                              (record.MEBIBYTE, mebibytes(ctx, res.memory) if res.memory else None, q.max_memory_mib),
                              ("GPUs", res.gpus, q.max_gpus)):
        if isinstance(cap, int) and wanted is not None and wanted > cap:
            over.append(say("{wanted} {what} over its {cap}", wanted=wanted, what=say(what), cap=cap))
    return over


def _queue_fit(ctx: Context, q: record.Queue, res: Resources) -> Sentence:
    over = _over_queue(ctx, q, res)
    return say("within its limits") if not over else lines(over, "; ")


def fit(ctx: Context, t: ChosenMachine, kind: SchedulerKind, res: Resources, where: str) -> list[Issue]:
    """How the request sits on the record, one node holding all of it: a misfit is a warning,
    never a refusal, and the request is never changed (jobs.md § 3, step 5)."""
    r, name = t.record, t.name
    cores, gpus = res.cores, res.gpus
    asked = say("{ranks} × {threads} = {cores}, {gpus}", ranks=res.ranks, threads=res.threads,
                cores=say(text.count(cores, "core")), gpus=say(text.count(gpus, "GPU")))
    if not kind.commands:
        h = r.host
        has_gpus = len(h.gpus) if isinstance(h.gpus, list) else None
        lacks = ([say("{cores}, and it has {has}", cores=say(text.count(cores, "core")), has=h.cores)]
                 if isinstance(h.cores, int) and cores > h.cores else []) + \
                ([say("{gpus}, and it has {has}", gpus=say(text.count(gpus, "GPU")), has=has_gpus)]
                 if has_gpus is not None and gpus > has_gpus else [])
        shown = say("{asked} on {name}, the host {host}: {cores}, {gpus}", asked=asked, name=name,
                    host=r.identity if isinstance(r.identity, str) else name,
                    cores=say(text.count(h.cores, "core") if isinstance(h.cores, int) else "cores unknown"),
                    gpus=say(text.count(has_gpus, "GPU") if has_gpus is not None else "GPUs unknown"))
        return [Issue(severity="warning" if lacks else "info", code="over-host" if lacks else "fit", subject=where,
                      sentence=say("{shown}; it asks for {lacks}", shown=shown, lacks=lacks) if lacks else shown)]
    partitions = r.partitions if isinstance(r.partitions, dict) else {}
    part = partitions.get(res.partition)
    queue = next(q for q in r.queues if q.partition == res.partition and q.qos == res.qos)
    issues = [Issue(severity="warning", code="over-queue", subject=where,
                    sentence=say("{queue}: {over}", queue=_queue(res.partition, res.qos), over=o))
              for o in _over_queue(ctx, queue, res)]
    if part is None:
        return issues + [Issue(severity="info", code="fit", subject=where,
                               sentence=say("{asked}: the record lists no nodes of {partition}", asked=asked,
                                            partition=res.partition))]
    memory = mebibytes(ctx, res.memory) if res.memory else None
    holding, total, lacks = 0, 0, []
    for g in part.node_groups:
        lack = ([say(text.count(g.cores, "core"))] if isinstance(g.cores, int) and g.cores < cores else []) + \
               ([say("{memory}", memory=f"{g.memory_mib} MiB")] if isinstance(g.memory_mib, int) and memory   # a quantity
                and g.memory_mib < memory
                else []) + \
               ([say(text.count(sum(g.gpus.values()), "GPU"))] if gpus and isinstance(g.gpus, dict)
                and sum(g.gpus.values()) < gpus else [])   # GPUs the record could not read are no limit (framework.md § 4)
        total += g.count
        holding += 0 if lack else g.count
        lacks += [say("{nodes} with only {lack}", nodes=say(text.count(g.count, "node")), lack=lack)] if lack else []
    share = say("{holding} of {total} of {partition} hold it", holding=numeral(holding),   # a count, of nodes
                total=say(text.count(total, "node")),
                partition=res.partition)
    if holding == 0 and total:
        return issues + [Issue(severity="warning", code="fits-no-node", subject=where,
                               sentence=say("{asked}: no node of {partition} holds it — {lacks}", asked=asked,
                                            partition=res.partition, lacks=lines(lacks, "; ")))]
    return issues + [Issue(severity="info", code="fit", subject=where,
                           sentence=say("{asked}: {share}", asked=asked, share=share))]


# ------------------------------------------------------------------ step 4: the environment

def twin(ctx: Context, environment: str, gpus: int) -> str:
    """The environment a request naming ``environment`` and asking ``gpus`` runs in: itself with
    none; with any, its engine's GPU environment, by the name the run layer's table gives it — the
    request's own, as folder writing names it for a solve asking GPUs (`ToolsTable.with_gpus`;
    jobs.md § 1.3; envs.md § 3.5) — refused where there is none."""
    env = environment if gpus <= 0 else catalogue.tools(ctx).with_gpus(environment)
    if env is None:
        raise UsageError(say("the request asks {gpus}, and {environment} has no CUDA environment",
                             gpus=say(text.count(gpus, "GPU")), environment=environment),
                         (view.command(ENV_LIST),), code="no-such-environment", subject=environment)
    return env


def environment(ctx: Context, t: ChosenMachine, req: JobRequest, where: str) -> tuple[str, list[Issue]]:
    """The environment the run enters, by its name — with GPUs its engine's GPU environment, as the
    run layer's table names it (`twin`; jobs.md § 1.3) — and what the record says of it (jobs.md
    § 3, step 4), never a reason to stop, read
    through the record's one reader of its environments (`record.listed`): not listed — not
    installed there — or listed in a state that does not allow its use, or not GPU-qualified where
    GPUs are asked, each a warning with the next steps the environment's own table gives that state
    — the last, its row that validates the GPU checks — on that machine (envs.md § 2.2)."""
    r, name = t.record, t.name
    env_state.definition(ctx, req.environment)     # refused when femkit has no such environment
    env = twin(ctx, req.environment, req.resources.gpus)
    held = record.listed(ctx, r, env)
    if not held.known:
        return env, []
    m, there = env_state.machine(ctx), t.machine
    issues: list[Issue] = []
    if held.snapshot is None:
        issues.append(Issue(severity="warning", code="not-installed", subject=where,
                            sentence=say("{env} is not installed on {name}, as the record measured it at {time}",
                                         env=env, name=name, time=r.measured.time),
                            next=env_state.steps(ctx, env, m.states.absent, there)))
    elif held.state is None or not env_state.allows_use(ctx, held.state):
        issues.append(Issue(severity="warning", code="not-ready", subject=where,
                            sentence=say("{env} is {state} on {name}, as the record measured it at {time}", env=env,
                                         state=held.said, name=name, time=r.measured.time),
                            next=env_state.steps(ctx, env, held.state, there) if held.state is not None else ()))
    elif req.resources.gpus and not held.qualified:
        issues.append(Issue(severity="warning", code="not-gpu-qualified", subject=where,
                            sentence=say("{env}'s GPU checks are {gpu} on {name}", env=env,
                                         gpu=held.snapshot.gpu or say("not run"), name=name),
                            next=env_state.step(ctx, env, held.state, env_state.VALIDATE_GPU, there)))
    try:   # where no manager is named here, there is no place to look: the record alone is shown (envs.md § 2.1)
        now = env_state.observe(ctx, env)[1] if t.here else None
    except Unstated:
        now = None
    if now is not None:
        if now is not held.state:
            issues.append(Issue(severity="info", code="record-environments", subject=where,
                                sentence=say("{env} is {now} here now; the record {name} has {held}", env=env,
                                             now=now.value, name=name, held=held.said),
                                next=(probe(ctx, name),)))
    return env, issues


# ------------------------------------------------------------------ step 6: render

def script_target(t: ChosenMachine, kind: SchedulerKind) -> script.ScriptMachine:
    """What a script needs of the machine ``t``'s record: its name, its scheduler kind, and its
    identity, the cluster a start under its scheduler records (jobs.md § 4.2)."""
    identity = t.record.identity if isinstance(t.record.identity, str) else t.name
    return script.ScriptMachine(name=t.name, kind=kind, identity=identity)


def _manager(ctx: Context, name: str, r: MachineRecord) -> manager.Manager:
    """The manager the record ``name`` names, of a kind femkit has a file for (`manager.recorded`);
    refused, `manager-unknown`, where femkit has none for it (jobs.md § 3)."""
    kind_name = r.manager.kind
    if isinstance(kind_name, NotMeasured) or kind_name not in catalogue.managers(ctx):
        why = Sentence.plain(kind_name.unknown) if isinstance(kind_name, NotMeasured) else \
            say("femkit does not know {kind}", kind=kind_name)
        raise Unstated(say("the record {name} names no manager femkit can enter an environment with: {why}", name=name,
                           why=why),
                       (probe(ctx, name),), code="manager-unknown", subject=name)
    return manager.recorded(ctx, kind_name, r.manager.path if isinstance(r.manager.path, str) else None)


def target_environment(ctx: Context, name: str, r: MachineRecord, env: str) -> script.Environment:
    """How a job on the machine ``name`` enters the environment ``env`` — an engine's or a tool's, or
    femkit's control one (`dirs.CONTROL`): its record's preamble, then its activation of the
    environment by its name with the manager there (envs.md § 3.1), by its manager's kind
    (envs.md § 3.8; jobs.md § 4, block 8), taken by `Manager.entry`; where it lies there is
    the manager's, asked by the activation."""
    entered = _manager(ctx, name, r).entry(ctx, env, r.settings.activation.preamble or (),
                                           r.settings.activation.command, where=say("in the record {name}, ",
                                                                                     name=name),
                                           then=(probe(ctx, name),),
                                           machine=None if record.of_this_machine(name) else view.OtherMachine(name))
    kinds = catalogue.schedulers(ctx)
    held = [kinds[r.scheduler.kind]] if r.scheduler.kind in kinds else []
    return script.Environment(name=env, managed=entered.managed, entry=entered, active=entered.active,
                              start=tuple(start.lines(catalogue.process(ctx), start.jobs(held),
                                                      start.functions(held))))


def runs_with(ctx: Context, named: Iterable[str]) -> list[str]:
    """Each file of femkit's a folder that runs the programs ``named`` holds and runs, by its path in
    `programs.toml`: each program and every module its chain reaches (`programs.reached`), each once,
    then those every such program has — never the monitor, which watches the run and makes nothing
    (jobs.md § 1.1; workflow.md §§ 2.1, 4); refused, `no-such-program`, for a program the registry
    does not hold."""
    registry, named = catalogue.programs(ctx), list(named)
    for path in named:
        if not (is_path(path) and path in registry):
            raise UsageError(say("femkit has no program {path} in its registry of programs", path=path),
                             code="no-such-program", subject=path)
    return list(dict.fromkeys([*reached(registry, named), *beside(registry)]))


def femkit_code(ctx: Context, named: Iterable[str]) -> list[str]:
    """Every file of femkit's code the zip of a folder that runs the programs ``named`` holds, by its
    path in `programs.toml`: those it runs (`runs_with`), then the monitor and the one reader of
    "finished" and the opener, which go with every run, with every module their chains reach (jobs.md
    §§ 1.1, 4.1, 4.3, 5.2; workflow.md § 2.1). Each lies at its own path, so two programs of one name never clash."""
    registry = catalogue.programs(ctx)
    return list(dict.fromkeys([*runs_with(ctx, named), *reached(registry, [watched(ctx), script.FINISHED,
                                                                            script.OPENER])]))


def chain(ctx: Context, entry: str) -> list[str]:
    """The folders of femkit's zip the program ``entry`` is started with on Python's path, in order:
    its own, then each one a module its chain reaches lies in, then those every such program has —
    `""` the zip's top — so each module imports by the name its file imports (jobs.md § 1.1)."""
    registry = catalogue.programs(ctx)
    held = [entry, *reached(registry, [entry])[1:], *beside(registry)]
    return list(dict.fromkeys(str(PurePosixPath(p).parent).removeprefix(".") for p in held))


#: The zip's own program, at its top: it starts the entry its first argument names (jobs.md § 1.1).
MAIN = "__main__.py"
#: Its text, `{chains}` each entry with the folders of the zip its chain is imported from (`chain`), and
#: `{limits}` each entry's time limit where its registry entry states one (jobs.md § 1.1): so a program
#: is handed its time limit with its run, never in a document of its stage's (workflow.md § 4).
MAIN_TEXT = '''"""femkit's programs, as a run holds them: one zip (jobs.md § 1.1), written by prep. Started as
`python <this zip> <entry> [arguments]`, it starts the program at <entry>, its path in femkit's registry
of programs, with each module its chain reaches importable by the name its file imports."""

import os
import runpy
import sys

#: Each entry, with the folders of this zip its chain is imported from, its own first; "" the top.
CHAINS = {chains}

#: Each entry that runs the person's Python, with the time limit of each call into it, in seconds, as
#: its entry in femkit's registry states it, its one home: handed to the program as `TIME_LIMIT`.
LIMITS = {limits}


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in CHAINS:
        print("usage: python <this zip> ENTRY [ARGUMENTS], ENTRY one of: " + ", ".join(CHAINS), file=sys.stderr)
        return 2
    entry, held = sys.argv[1], os.path.dirname(os.path.abspath(__file__))
    sys.path[:1] = [os.path.join(held, folder) if folder else held for folder in CHAINS[entry]]
    sys.argv = sys.argv[1:]
    runpy.run_module(os.path.basename(entry)[:-len(".py")], {"TIME_LIMIT": LIMITS.get(entry)}, run_name="__main__",
                     alter_sys=True)
    return 0


sys.exit(main())
'''


def zipped(ctx: Context, named: Iterable[str]) -> bytes:
    """femkit's zip of a folder that runs the programs ``named`` (jobs.md § 1.1): each file of
    `femkit_code` at its path in `programs.toml`, and a small standard-library `__main__.py` that
    starts the entry named, `{python} {zip} <entry> [arguments]` — written by the core's one zip
    writer, so the same files make the same bytes, and a prep writes a zip again only where a file
    of it changed (jobs.md § 3)."""
    held, registry = femkit_code(ctx, named), catalogue.programs(ctx)
    limits = {p: registry[p].timeout for p in held if getattr(registry[p], "timeout", None) is not None}
    main = MAIN_TEXT.replace("{chains}", persist.json_text({p: chain(ctx, p) for p in held}).rstrip("\n")) \
        .replace("{limits}", persist.json_text(limits).rstrip("\n"))
    return persist.zip_bytes({MAIN: main.encode("utf-8"),
                              **{p: persist.read_bytes(catalogue.program_source(p)) for p in held}})


def watched(ctx: Context) -> str:
    """The program that watches every run and makes nothing — the monitor, `every_run` — by its path
    in `programs.toml`: in every run's zip, run by no stage (workflow.md § 2.1)."""
    return monitor(catalogue.programs(ctx))


# ------------------------------------------------------------------ a stage's folder and a job's (jobs.md § 3)

def _copy(ctx: Context, t: ChosenMachine, folder: Path) -> tuple[Path | None, str]:
    """The record a first prep of ``folder`` copies, none where the folder holds its copy; and the
    SHA-256 of the copy the folder holds then (jobs.md § 3, steps 2, 7)."""
    held = folder / layout.read_once(ctx).name("machine")
    if held.is_file():
        return None, persist.sha256(held)
    source = t.copy or record.path(t.name)
    return source, persist.sha256(source)


def run_script(ctx: Context, t: ChosenMachine, kind: SchedulerKind, req: JobRequest, env: str) -> str:
    """A stage's run script, `run.sh` (jobs.md § 4): its request ``req`` rendered for the machine
    ``t``, whose scheduler is of the kind ``kind``, entering the environment ``env`` — the one
    rendering of it, by which prep prepares a stage (`stage`) and refreshes a finished one
    (`refresh`), so a stage folder's run script and femkit's programs it runs are of one femkit
    (§ 3)."""
    return script.render(script.StageScript(
        name=req.name, target=script_target(t, kind), files=layout.read_once(ctx), resources=req.resources,
        environment=target_environment(ctx, t.name, t.record, env), definition=env_state.definition(ctx, env),
        command=tuple(req.command), check=tuple(req.check) if req.check else None, outputs=tuple(req.outputs),
        shares=tuple(req.shares), before=tuple(req.before) if req.before else None,
        cut=tuple(req.cut) if req.cut else None, inputs=tuple(req.inputs), sets=tuple(req.sets or ()),
        monitor=watched(ctx), copies=tuple(folders.copies(ctx, list(req.inputs)))))


def stage(ctx: Context, t: ChosenMachine, kind: SchedulerKind, folder: Path, named: str, req: JobRequest,
          inputs: Mapping[str, bytes], job: Path) -> tuple[Writing, list[Issue]]:
    """A stage folder prepared for the machine ``t`` (jobs.md § 3): its statements refused, its fit and
    its environment shown, its run script rendered (`run_script`); and what `prepared.json` records —
    the SHA-256 of each file a run copies, each input among them as ``inputs`` holds it, and of
    `machine.toml`; the job that holds it, ``job``."""
    issues = statements(ctx, t, kind, req, named)
    env, more = environment(ctx, t, req, named)
    issues += more
    definition = env_state.definition(ctx, env)
    if req.resources.ranks > 1 and toolchain.launch(definition, req.resources.ranks) is None:
        raise Refused(say("{named} asks for {ranks}, and {env} runs on no MPI, so nothing starts them: set {fix}",
                          named=named, ranks=say(text.count(req.resources.ranks, "rank")), env=env, fix="ranks = 1"),
                      code="no-mpi", subject="resources.ranks")
    files = layout.read_once(ctx)
    text_ = run_script(ctx, t, kind, req, env)
    request = folders.request_text(ctx, req)
    copy, machine_sha = _copy(ctx, t, folder)
    held = {name: persist.digest(data) for name, data in inputs.items() if name in req.inputs}
    held |= {files.name("zip"): persist.digest(zipped(ctx, req.programs)), files.name("script"): persist.digest(text_),
             files.name("machine"): machine_sha}
    prepared = Prepared(machine=t.name, request=persist.digest(request), environment=env, resources=req.resources,
                        files=held, job=folders.from_here(folder, job))
    return Writing(folder=folder, request=request, copy=copy, programs=list(req.programs), script=text_,
                   prepared=prepared), issues


def job(ctx: Context, t: ChosenMachine, kind: SchedulerKind, folder: Path, named: str, req: JobRequest,
        stages: list[script.JobStage], next_lines: list[script.NextLine]) -> tuple[Writing, list[Issue]]:
    """A job folder prepared for the machine ``t`` (jobs.md §§ 3, 4.2, 4.4): its statements refused —
    the queue, the wall and the memory a scheduler reads — its fit shown; its `job.sh` rendered, which
    names every folder it prints from its own as it runs (§ 1), and, on a machine with a scheduler,
    its `submit.sh`; and what `prepared.json` records of them."""
    issues = statements(ctx, t, kind, req, named)
    issues += fit(ctx, t, kind, req.resources, named)
    files = layout.read_once(ctx)
    s = script.JobScript(name=req.name, target=script_target(t, kind), files=files,
                         resources=req.resources, stages=tuple(stages), next=tuple(next_lines))
    text_ = script.render(s)
    submit = script.submit(s) if kind.commands else None
    request = folders.request_text(ctx, req)
    copy, machine_sha = _copy(ctx, t, folder)
    held = {files.name("job_script"): persist.digest(text_), files.name("machine"): machine_sha,
            **({files.name("submit"): persist.digest(submit)} if submit is not None else {})}
    prepared = Prepared(machine=t.name, request=persist.digest(request), resources=req.resources, files=held)
    return Writing(folder=folder, request=request, copy=copy, programs=None, script=text_, prepared=prepared,
                   submit=submit), issues


def once(issues: list[Issue]) -> list[Issue]:
    """Each finding of a prep once (jobs.md § 3): the same finding of several folders — each stage's
    fit, alike within one table — said once, with how many folders it is of; every other as it is,
    in order."""
    by: dict[tuple, list[Issue]] = {}
    for i in issues:
        by.setdefault((i.severity, i.code, i.message), []).append(i)
    return [held[0] if len(held) == 1 else held[0].model_copy(update={
        "sentence": say("{said} — for each of {count}", said=held[0].sentence,
                        count=say(text.count(len(held), "folder")))})
            for held in by.values()]


@dataclass
class Refreshing:
    """A finished stage's programs refreshed to femkit's code now (jobs.md § 3): its folder, femkit's
    zip of the programs its own request names, its run script rendered from that request, and its
    `prepared.json` recording both — nothing else of the folder written."""

    folder: Path
    zip: bytes
    script: str
    prepared: Prepared


def refresh(ctx: Context, t: ChosenMachine, kind: SchedulerKind, rf: RunFolder, folder: Path) -> Refreshing | None:
    """A finished stage's programs as femkit's code makes them now (jobs.md § 3, § 5.5's `refresh`):
    the zip of the programs its own request names; its run script, rendered from that request for
    the machine ``t``, whose scheduler is of the kind ``kind``, and the environment its
    `prepared.json` names, by prep's one rendering of it (`run_script`) — the run script and the
    programs it runs refreshed together, so they always fit; and its `prepared.json` with both new
    SHA-256s — its request, its inputs, its machine's copy and its job as prep wrote them, each as its
    opened run folder ``rf`` read it. None where its request or its `prepared.json` does not read, or
    either file can no longer be made from its request — a program femkit holds no more, a refusal of
    its run script: it is left as it is, zip and run script together."""
    held = rf.prepared(folder)
    if not held.reads or held.value.environment is None:
        return None
    try:
        req = rf.request(folder)
        made = zipped(ctx, req.programs)
        text_ = run_script(ctx, t, kind, req, held.value.environment)
    except Refusal:
        return None
    files = layout.read_once(ctx)
    prepared = held.value.model_copy(update={"files": {**held.value.files, files.name("zip"): persist.digest(made),
                                                       files.name("script"): persist.digest(text_)}})
    return Refreshing(folder=folder, zip=made, script=text_, prepared=prepared)


def refreshed_files(ctx: Context, r: Refreshing) -> dict[str, bytes]:
    """What a refresh writes into its folder, by name: femkit's zip, the run script, then
    `prepared.json`, last."""
    files = layout.read_once(ctx)
    return {files.name("zip"): r.zip, files.name("script"): r.script.encode("utf-8"),
            files.name("prepared"): persist.json_text(r.prepared.model_dump(mode="json")).encode("utf-8")}


def refreshes(ctx: Context, r: Refreshing) -> bool:
    """Whether a refresh differs from what its folder holds: its zip, its run script or its
    `prepared.json`."""
    return any(not (r.folder / name).is_file() or persist.read_bytes(r.folder / name) != data
               for name, data in refreshed_files(ctx, r).items())


def commit_refresh(ctx: Context, r: Refreshing) -> None:
    """A refresh written into its folder: femkit's zip, the run script, then `prepared.json`, last —
    the commit (core.md § 4). Each earlier run keeps its own copies (jobs.md § 3)."""
    for name, data in refreshed_files(ctx, r).items():
        persist.write_stream(r.folder / name, [data])


# ------------------------------------------------------------------ writing what was prepared

def files_of(ctx: Context, w: Writing) -> dict[str, bytes]:
    """The files prep writes into a folder, by their names, with their bytes: the record's copy on a
    first prep, femkit's zip, the run script or the job's script and `submit.sh`, then
    `prepared.json` — written with a new folder, whole, by its one writer (`folders.write`), or into
    one there (`commit`)."""
    files = layout.read_once(ctx)
    out = {files.name("machine"): persist.read_bytes(w.copy)} if w.copy else {}
    if w.programs is not None:
        out[files.name("zip")] = zipped(ctx, w.programs)
        out[files.name("script")] = w.script.encode("utf-8")
    else:
        out[files.name("job_script")] = w.script.encode("utf-8")
        if w.submit is not None:
            out[files.name("submit")] = w.submit.encode("utf-8")
    out[files.name("prepared")] = persist.json_text(w.prepared.model_dump(mode="json")).encode("utf-8")
    return out


def changed(ctx: Context, w: Writing) -> bool:
    """Whether what prep writes into a folder there differs from what it holds (jobs.md § 5.5, the
    stage table's `prepare`): its request, or a prepared file, or one not there."""
    files = layout.read_once(ctx)
    held = {files.name("request"): w.request.encode("utf-8"), **files_of(ctx, w)}
    held.pop(files.name("machine"), None)      # the record's copy is the folder's own, never written again
    return any(persist.read_bytes(w.folder / name) != data if (w.folder / name).is_file() else True
               for name, data in held.items())


def commit(ctx: Context, w: Writing) -> None:
    """A prep written into its folder, there already (jobs.md § 3, step 7): the record's copy on a
    first prep, the request, femkit's zip, the scripts, then `prepared.json`, last — the commit
    (core.md § 4). A job's start and end records, its words and its log are kept."""
    files = layout.read_once(ctx)
    held = files_of(ctx, w)
    prepared = held.pop(files.name("prepared"))
    persist.atomic_write_text(w.folder / files.name("request"), w.request)
    for name, data in held.items():
        persist.write_stream(w.folder / name, [data])
    persist.write_stream(w.folder / files.name("prepared"), [prepared])
