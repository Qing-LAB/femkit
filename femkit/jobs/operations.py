"""Job operations (jobs.md § 8): the machine record's — `job probe`, `job machines` — and a job's —
`job launch`, `job status`, `job list`, `job cancel`. A job is what is launched (§ 5.3); `study prep`
is the one command that prepares (§ 3). Every next step these give is one their subject's table
allows (api.md § 2.3): a job's, from `job.toml`, the line it ends with among them, the one prep wrote
into its request (§ 1.2), by the one function `study flow`'s boxes give them by too
(`writing.job_steps`); a stage's, from `stage.toml`; a run's, from `run.toml`."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field

from femkit.config import settings
from femkit.core import actions, commandline, dirs, persist, reports, text, view
from femkit.core.errors import Refusal, Unstated, UsageError
from femkit.core.issues import Issue
from femkit.core.operations import CLI_ALONE, Context, Outcome, Plan, Result, Step, operation, run_steps
from femkit.core.schema import DefinitionError, Model, pointer
from femkit.core.sentence import Sentence, count, say
from femkit.jobs import addresses, folder, folders, launch, layout, probe, runs, stages, writing
from femkit.jobs.record import (MachineRecord, NodeGroup, NotMeasured, Partition, Queue, copied, differences,
                                environments_now, facts, listed, listing, machine, made, of_this_machine, path, planned,
                                read, shown, status, unknowns, write)
from femkit.jobs.requests import (CancelRequest, LaunchRequest, JobListRequest, MachinesRequest, ProbeRequest,
                                  JobStatusRequest)
from femkit.jobs.requests import JOB_CANCEL, JOB_LAUNCH, JOB_LIST, JOB_MACHINES, JOB_PROBE, JOB_STATUS, LOCAL
from femkit.projects import door, location


class PartitionRow(Model):
    """One partition of a record, as a person reads it (jobs.md § 9.1)."""

    partition: str = Field(description="the partition")
    policy: str = Field(description="its limits: MaxTime, MaxCPUsPerNode, its default memory, the QOS it allows and "
                                    "denies")
    nodes: str = Field(description="its nodes, grouped: how many alike, their cores, memory, GPUs and architecture")


class FoundRow(Model):
    """One command the probe looked for (jobs.md § 9.1)."""

    role: str = Field(description="what the command is for")
    where: str = Field(description="where it was found")


class EnvironmentRow(Model):
    """One environment a record lists (jobs.md § 9.1), beside its state here now where it differs."""

    name: str = Field(description="the environment")
    state: str = Field(description="its state when the probe ran, observed from the facts the record holds",
                       json_schema_extra={"doc": "envs.md § 2.1"})
    gpu: str = Field(description="whether its GPU checks passed, when ready or failing",
                     json_schema_extra={"doc": "envs.md § 6.5"})
    now: str = Field(description="its state here now, where it differs from the record's")


class SettingRow(Model):
    """One setting a record copies from this machine's config.toml (jobs.md § 9)."""

    key: str = Field(description="the setting, by its dotted key")
    value: str = Field(description="its value, as the record holds it")


class SourceRow(Model):
    """One part of a record, and what measured it (jobs.md § 9.1)."""

    part: str = Field(description="the fact, by its dotted key", title="fact")
    by: str = Field(description="what measured it")


def environment_rows(ctx: Context, r: MachineRecord,
                     now: dict[str, tuple[str | None, str]] | None = None) -> list[EnvironmentRow]:
    """Each environment a record lists, its state observed from the facts it holds by the
    environment table (`record.listed`; jobs.md § 9.1) — and, for a record of this machine, each
    whose state here differs from the record's (``now``), beside it."""
    if not isinstance(r.environments, dict):
        return []
    now = now or {}
    return [EnvironmentRow(name=n, state=listed(ctx, r, n).said, gpu=e.gpu if e and e.gpu else "",
                           now=f"{now[n][1]} here now" if n in now else "")
            for n, e in sorted({**dict.fromkeys(now), **r.environments}.items())]


def _record(r: MachineRecord, environments: list[EnvironmentRow]) -> list[view.Text | view.Table]:
    """A record as a person reads it (api.md § 4.4), every part jobs.md § 9.1 names, its
    environments as `environment_rows` reads them. Each table's columns are its row model's
    fields."""
    def mib(value) -> str:
        return f"{value} MiB" if isinstance(value, int) else shown(value)

    def gpus(g: NodeGroup) -> str:
        if isinstance(g.gpus, dict):
            return "".join(f", {n} {t}" for t, n in g.gpus.items())
        return f", GPUs {shown(g.gpus)}"

    def nodes(p: Partition) -> str:
        return "; ".join(f"{g.count}× {shown(g.cores)} cores, {mib(g.memory_mib)}{gpus(g)}, {shown(g.architecture)}"
                         for g in p.node_groups) or "no nodes listed"

    def policy(p: Partition) -> str:
        memory = [f"{name} {mib(v)}" for name, v in (("DefMemPerCPU", p.def_mem_per_cpu_mib),
                                                      ("DefMemPerNode", p.def_mem_per_node_mib)) if v is not None]
        return "; ".join([f"MaxTime {shown(p.max_time)}", f"MaxCPUsPerNode {shown(p.max_cpus_per_node)}", *memory,
                          f"AllowQos {shown(p.allow_qos)}", f"DenyQos {shown(p.deny_qos) if p.deny_qos else 'none'}"])

    m = r.manager

    def said(key: str, **values) -> view.Text:
        """A line of the record's, each value as the record shows it (`shown`), in `job probe`'s words."""
        return view.Text(text=reports.line(JOB_PROBE, key, **{k: Sentence.plain(shown(v) if not isinstance(v, str) else v)
                                                              for k, v in values.items()}))

    blocks = [said("machine", identity=r.identity, time=r.measured.time, where=r.measured.where),
              said("host", os=r.host.os, architecture=r.host.architecture, cores=r.host.cores,
                   memory=mib(r.host.memory_mib)),
              *([said("gpu", model=g.model, capability=g.compute_capability, memory=g.memory_mib)
                 for g in r.host.gpus] if isinstance(r.host.gpus, list) else [said("gpus", gpus=r.host.gpus)]),
              said("manager", kind=m.kind, version=m.version, path=m.path, platform=m.platform,
                   run_enters=m.run_enters),
              said("scheduler", kind=r.scheduler.kind),
              view.Table.of(FoundRow, [{"role": role, "where": shown(where)}
                                       for role, where in {**r.scheduler.commands, **r.scheduler.probe}.items()],
                            "role", "where")]
    if not isinstance(r.partitions, dict):
        blocks.append(said("partitions_said", partitions=r.partitions))
    elif r.partitions:
        blocks += [said("partitions"), view.Table.of(
            PartitionRow, [{"partition": name, "policy": policy(p), "nodes": nodes(p)}
                           for name, p in r.partitions.items()], "partition", "policy", "nodes")]
    if not isinstance(r.queues, list):
        blocks.append(said("queues_said", queues=r.queues))
    elif r.queues:
        blocks += [said("queues"), view.Table.of(
            Queue, [{"partition": q.partition, "qos": q.qos or "(no QOS)", "max_time": shown(q.max_time),
                            "max_cpus": shown(q.max_cpus), "max_memory_mib": mib(q.max_memory_mib),
                            "max_gpus": shown(q.max_gpus),
                            "max_submit_jobs_per_user": shown(q.max_submit_jobs_per_user)} for q in r.queues],
            "partition", "qos", "max_time", "max_cpus", "max_memory_mib", "max_gpus", "max_submit_jobs_per_user")]
    if not isinstance(r.environments, dict):
        blocks.append(said("environments_said", environments=r.environments))
    elif environments:
        blocks += [said("environments"), view.Table.of(
            EnvironmentRow, [e.model_dump() for e in environments], "name", "state", "gpu", "now")]
    else:
        blocks.append(said("no_environments"))
    blocks += [said("settings"), view.Table.of(SettingRow, [
        {"key": d, "value": settings.key(d).shown(copied(r.settings, d))} for d in settings.ACTIVATION],
        "key", "value")]
    return [b for b in blocks if not isinstance(b, view.Table) or b.rows]   # no command found: no table


# ------------------------------------------------------------------ job probe

class ProbeOutcome(Outcome):
    record: MachineRecord = Field(description="the record, as measured")
    environments: list[EnvironmentRow] = Field(default_factory=list, description="each environment it lists, with "
                                               "its state, observed from the facts it holds")
    file: str | None = Field(default=None, description="the file written; none when not written")
    write: actions.Action | None = Field(default=None, description="the command that saves the record shown")

    @property
    def report(self) -> view.Report:
        head = (reports.line(JOB_PROBE, "wrote", file=Path(self.file)) if self.file
                else reports.line(JOB_PROBE, "measured")) if self.status == "done" \
            else reports.line(JOB_PROBE, "not_written")
        blocks = [view.Text(text=head), *_record(self.record, self.environments)]
        if not self.file and self.status == "done" and self.write:
            blocks.append(view.Next(label=reports.line(JOB_PROBE, "to_save"), actions=[self.write]))
        return view.Report(blocks=blocks)


def _name(req: ProbeRequest) -> str:
    return req.name or LOCAL    # `local` itself is refused by the request's schema


@operation(JOB_PROBE, result=ProbeOutcome, subject=lambda req: [f"machine-{req.name or LOCAL}"],
           surfaces=CLI_ALONE)   # it reads the shell it is typed in (api.md § 2, `surfaces`)
class JobProbe:
    """Measure this machine and show its record. Measures its scheduler, queues, nodes and environments; --write saves
    the record."""

    def plan(self, req: ProbeRequest, ctx: Context) -> Plan:
        name = _name(req)
        file = path(name)
        declared = probe.declarations(req.set)
        if req.write and (unset := settings.unstated(settings.load(ctx).config, settings.ACTIVATION)):
            raise settings.unset_refusal(unset, say("{key} is unset: every job prepared for this record needs it "
                                                    "{manual}", key=unset[0], manual=say(pointer(settings.MANUAL))))
        new = probe.measure(ctx, req.scheduler, declared)
        if req.write and isinstance(new.scheduler.commands.get("submit"), NotMeasured):
            raise Unstated(say("the {kind} submit command was not found", kind=new.scheduler.kind),
                          (actions.command(JOB_PROBE, write=True, scheduler=new.scheduler.kind,
                                           fills=[actions.Fill(field="set", label="scheduler.commands.submit",
                                                               example="scheduler.commands.submit=PATH")]),),
                          code="command-not-found", subject="scheduler.commands.submit")
        issues = [Issue(severity="info", code="note", subject=name, sentence=Sentence.plain(n)) for n in new.notes]
        issues += [Issue(severity="info", code="not-measured", subject=where,
                         sentence=say("{key}: {why}", key=where, why=Sentence.plain(why)))
                   for where, why in unknowns(new)]
        steps: tuple[Step, ...] = ()
        if req.write:
            describe = f"write {text.path(file)}"
            if file.exists():
                try:
                    changed = differences(read(file), new)
                    describe += f" — {count(len(changed), 'difference')} from the record there"
                    issues += [Issue(severity="info", code="changed", subject=name, sentence=c) for c in changed]
                except DefinitionError as exc:  # a file there that does not load is said, and replaced only on consent
                    describe += " — replacing a file that does not load"
                    issues.append(Issue(severity="warning", code="unreadable", subject=str(file), sentence=exc.sentence))
            else:
                describe += " — a new record"
            steps = (Step(id="write", describe=describe),)
        return Plan(holds={"record": planned(new), "file": str(file)}, steps=steps, issues=issues)

    def observe(self, req: ProbeRequest, ctx: Context) -> dict:
        """The record file as it is now: what a write replaces."""
        return {"existing_sha256": persist.sha256(path(_name(req)))}

    def apply(self, plan: Plan, ctx: Context, observer) -> ProbeOutcome:
        req = ProbeRequest.model_validate(plan.request)
        file = Path(plan.holds["file"])
        new = made(plan.holds["record"], ctx.now())      # measured when it is made, never when planned

        def do(step: Step, where):
            write(file, new)
            return "done", None

        status, log = run_steps(plan, ctx, observer, do)   # its event log is written, steps or none (api.md § 3)
        return ProbeOutcome(plan=plan, status=status, log=str(log), record=new,
                            environments=environment_rows(ctx, new),
                            file=str(file) if plan.steps and status == "done" else None,
                            write=_write(req))


def _write(req: ProbeRequest) -> actions.Action:
    """The probe that writes what ``req`` showed: the same request, writing."""
    return actions.command(JOB_PROBE, **{**req.model_dump(exclude_defaults=True), "write": True})


# ------------------------------------------------------------------ job machines

class MachineRow(Model):
    name: str = Field(description="the record's name; `local` is this machine")
    path: str = Field(description="its file")
    state: str = Field(description="its state; another machine's that loads, never compared, is current",
                       json_schema_extra={"doc": "jobs.md § 9.3"})
    detail: str = Field(default="", description="when and where it was measured, or why it does not load")
    summary: str = Field(default="", description="scheduler, node groups and queues")


class MachinesResult(Result):
    rows: list[MachineRow] = Field(default_factory=list, description="every record listed")
    record: MachineRecord | None = Field(default=None, description="the record asked for")
    environments: list[EnvironmentRow] = Field(default_factory=list, description="for the record asked for: each "
                                               "environment it lists, with its state, observed from the facts it "
                                               "holds, and its state here now where it differs")
    now: dict[str, tuple[str | None, str]] = Field(
        default_factory=dict, description="for this machine's record: each environment whose state now differs, "
                                          "with its state in the record and now")
    directory: str = Field(default="", description="where the machine records are: this machine's, and "
                                                   "`machines/` with other machines'")

    @property
    def report(self) -> view.Report:
        if self.record is not None:
            r, row = self.record, self.rows[0]
            return view.Report(blocks=[view.Text(text=reports.line(JOB_MACHINES, "record", name=row.name,
                                                                   state=row.state, path=Path(row.path))),
                                       *_record(r, self.environments),
                                       view.Text(text=reports.line(JOB_MACHINES, "sources")),
                                       view.Table.of(SourceRow, [{"part": k, "by": v} for k, v in r.sources.items()],
                                                     "part", "by")])
        if not self.rows:
            return view.Report(blocks=[view.Text(text=reports.line(JOB_MACHINES, "none",
                                                                   directory=Path(self.directory)))])
        return view.Report(blocks=[view.Text(text=reports.line(JOB_MACHINES, "counted",
                                                               records=say(count(len(self.rows), "machine record")))),
                                   view.Table.of(
            MachineRow, [{"name": r.name, "state": r.state, "summary": r.summary, "detail": r.detail}
                         for r in self.rows], "name", "state", "summary", "detail")])


@operation(JOB_MACHINES, result=MachinesResult)
def job_machines(req: MachinesRequest, ctx: Context) -> MachinesResult:
    """List the machine records, or show one. One record is shown with what measured each fact; a record that does
    not load is marked."""
    config = settings.load(ctx).config
    found = listing()
    if req.name is not None:
        found = [f for f in found if f[0] == req.name]
        if not found:
            raise UsageError(say("no machine record {name} at {file}", name=req.name, file=path(req.name)),
                             (actions.command(JOB_MACHINES),), code="no-such-record", subject=req.name)
    m = machine(ctx)
    rows, issues, now = [], [], {}
    for name, file, r, problem in found:
        summary = detail = ""
        if r is not None:
            groups = sum(len(p.node_groups) for p in r.partitions.values()) if isinstance(r.partitions, dict) else 0
            queues = len(r.queues) if isinstance(r.queues, list) else 0
            summary = f"{r.scheduler.kind}, {count(groups, 'node group')}, {count(queues, 'queue')}"
            detail = f"measured {r.measured.time} on a {r.measured.where}"
        if r is not None and not of_this_machine(r):
            # Another machine's record cannot be compared from here: its settings never drift (§ 9.3).
            rows.append(MachineRow(name=name, path=str(file), state=m.observe(facts(file, None)).value,
                                   detail=detail, summary=summary))
            continue
        state, why, f = status(ctx, file, config)   # this machine's, or one whose machine cannot be read
        rows.append(MachineRow(name=name, path=str(file), state=state.value, detail=problem or detail,
                               summary=summary))
        if state is not m.states.current:
            issues.append(Issue(severity="error" if r is None and name == req.name else "warning",
                                code=state.value, subject=name, sentence=Sentence.plain(why), next=m.next(state, f)))
        if r is not None and name == req.name and (now := environments_now(ctx, r)):
            changed = [say("{env} {was} -> {here}", env=env, was=was or say("none"), here=here)
                       for env, (was, here) in now.items()]
            issues.append(Issue(severity="info", code="environments-changed", subject=name,
                                sentence=say("the environments here differ from the record: {changed}", changed=changed),
                                next=m.next(state, f)))     # its probe, as the record's table gives its state
    one = found[0][2] if req.name is not None else None
    return MachinesResult(rows=rows, record=one, now=now, directory=str(dirs.config_dir()), issues=issues,
                          environments=environment_rows(ctx, one, now) if one is not None else [])


# ------------------------------------------------------------------ a folder's lock

def _subjects(paths) -> tuple[str, ...]:
    """The lock subjects of the folders an operation writes in, each once: each folder's own,
    wherever it lies (jobs.md § 5; core.md § 5)."""
    return tuple(sorted({runs.subject(Path(p)) for p in paths}))


def _basis(ctx: Context, paths) -> dict:
    """What a plan over these folders rests on: each one's request, preparation, newest start record
    and runs."""
    out, files = {}, layout.read_once(ctx)
    for p in map(Path, paths):
        newest = runs.newest_start(ctx, p)
        out[str(p)] = {"request": persist.sha256(p / files.name("request")),
                       "prepared": persist.sha256(p / files.name("prepared")),
                       "start": persist.sha256(newest) if newest is not None else None,
                       "runs": [r.name for r in runs.runs(ctx, p)]}
    return out


def made_for(ctx: Context, prepared_folder: Path) -> actions.OtherMachine | None:
    """The machine a stage's or a job's folder was prepared for, as a step for it is made (jobs.md § 1;
    workflow.md § 7): none where its copy of the record names this machine, or does not read, or
    where the folder is no stage's or job's; otherwise that machine, by its run folder's name as the
    door reads it from the folder (`door.stage_at`, `door.job_at`), with the project's folder a line
    there is typed in, where the folder lies in a project here (`actions.at`)."""
    copy = folder.of(ctx, prepared_folder).copy_of(prepared_folder)
    if not isinstance(copy, MachineRecord) or of_this_machine(copy):
        return None
    at = door.stage_at(ctx, prepared_folder) or door.job_at(ctx, prepared_folder)     # its machine, by the door's pattern
    if at is None:
        return None
    try:
        project = location.locate(ctx, None, prepared_folder).folder
    except Refusal:                                    # no projects root here, or the folder lies in none
        project = None
    return actions.OtherMachine(at[0], project)


# ------------------------------------------------------------------ job launch

class StageRow(Model):
    folder: str = Field(description="one of the job's stages, by its folder's path")
    shows: str = Field(default="", description="its state's word, as its card shows it",
                       json_schema_extra={"doc": "web.md § 7.6"})
    state: str = Field(description="its state", json_schema_extra={"doc": "jobs.md § 5.5"})
    run: str = Field(default="", description="its newest run")
    words: str = Field(default="", description="what its newest run's records say")


def stage_rows(f: stages.JobFacts) -> list[StageRow]:
    """Each stage of a job, in its order, with its state, its newest run and what that run's records
    say (jobs.md § 5.5)."""
    return [StageRow(folder=str(s.facts.folder), shows=s.word or "", state=s.state.value,
                     run=s.facts.newest.run.name if s.facts.newest else "",
                     words=s.facts.newest.words if s.facts.newest else "") for s in f.stages]


class LaunchOutcome(Outcome):
    job: str = Field(default="", description="the job's folder, as named")
    how: addresses.How = Field(default=addresses.How.background, description="how the job went")
    id: str = Field(default="", description="the job, as `job list` names it: `<host>-<pid>`")
    stages: list[StageRow] = Field(default_factory=list, description="waited on: each stage, as the job ended")
    closed: bool = Field(default=True, description="waited on: whether the job had ended when the launch read it")
    finished: bool = Field(default=True, description="waited on: whether every stage finished",
                           json_schema_extra={"doc": "jobs.md § 5"})
    next: list[actions.Action] = Field(default_factory=list, description="what follows: `job status` of the job; for a "
                                       "job in the background, the line that stops it; for one waited on that ended, "
                                       "the line it ends with", json_schema_extra={"doc": "jobs.md § 5"})

    def ok(self) -> bool:
        if self.how is not addresses.How.waited_on:
            return super().ok()
        return super().ok() and self.closed and self.finished

    @property
    def report(self) -> view.Report:
        if self.status != "done":
            return view.Report(blocks=[view.Text(text=reports.line(JOB_LAUNCH, "failed", job=Path(self.job)))])
        said = "background" if self.how is addresses.How.background else "ran" if self.closed else "waiting"
        blocks: list = [view.Text(text=reports.line(JOB_LAUNCH, said, id=self.id, job=Path(self.job)))]
        if self.stages:
            blocks.append(view.Table.of(StageRow, [{**r.model_dump(), "folder": text.path(r.folder)} for r in self.stages],
                                        "folder", "shows", "state", "run", "words"))
        if self.next:
            blocks.append(view.Next(label=reports.line(JOB_LAUNCH, "to_follow"), actions=self.next))
        return view.Report(blocks=blocks)


@operation(JOB_LAUNCH, result=LaunchOutcome, subject="plan")
class JobLaunch:
    """Start a job on this machine: its stages in order, each kept, run or left out. It runs in the
    background; --foreground waits for it here. `bash job.sh` in its folder does the same without
    femkit."""

    def plan(self, req: LaunchRequest, ctx: Context) -> Plan:
        l = launch.launching(ctx, req)
        how = addresses.How.waited_on if req.foreground else addresses.How.background
        script = l.folder / layout.read_once(ctx).name("job_script")
        held = folder.of(ctx, l.folder).job(l.folder).facts
        return Plan(subjects=_subjects([l.folder, *(s.facts.folder for s in held.stages)]),
                    steps=(Step(id="start", describe=f"start {text.path(script)}: {how}",
                                argv=tuple(launch.argv(ctx, l))),),
                    holds={"folder": str(l.folder), "wall": l.wall,
                           "from": str(l.frm) if l.frm else None, "cold": l.cold},
                    issues=list(l.warnings))

    def observe(self, req: LaunchRequest, ctx: Context) -> dict:
        """The job's folder and its stages' folders, as they are now."""
        job_folder = Path(req.job).resolve()
        held = folder.of(ctx, job_folder).job(job_folder).facts
        return {"folders": _basis(ctx, [job_folder, *(s.facts.folder for s in held.stages)])}

    def apply(self, plan: Plan, ctx: Context, observer) -> LaunchOutcome:
        req = LaunchRequest.model_validate(plan.request)
        h = plan.holds
        l = launch.Launching(folder=Path(h["folder"]), named=req.job,
                             request=folder.of(ctx, Path(h["folder"])).request(Path(h["folder"])), wall=h["wall"],
                             frm=Path(h["from"]) if h["from"] else None, cold=h["cold"])
        how = addresses.How.waited_on if req.foreground else addresses.How.background
        got: dict = {"id": "", "stages": [], "closed": True, "finished": True}
        ended: list = []

        def do(step: Step, where: Path):
            s = launch.start(ctx, l, req.foreground)
            got.update(id=s.address)
            ctx.release()            # every write done: the hold ends before it waits (api.md § 3)
            if req.foreground:
                now, seen, closed, finished = launch.waited(ctx, s, l.folder)
                got.update(closed=closed, finished=finished, stages=stage_rows(seen.facts))
                ended.append((now, seen))
            return "done", None

        status, where = run_steps(plan, ctx, observer, do)
        steps = [actions.command(JOB_STATUS, dir=str(l.folder))] if status == "done" else []
        if status == "done" and how is addresses.How.background:
            m = stages.job_machine(ctx)                   # it goes: what the job table's `running` row allows
            steps = list(m.next(m.states.running, folder.of(ctx, l.folder).job(l.folder).facts))
        elif status == "done" and ended and got["closed"]:
            now, seen = ended[0]
            steps = [*writing.job_steps(now, l.folder, seen, made_for(now, l.folder)), *steps]
        elif status == "done":
            steps.append(actions.command(JOB_LIST))
        return LaunchOutcome(plan=plan, status=status, log=str(where), job=req.job, how=how,
                             next=list({a.command: a for a in steps}.values()), **got)


# ------------------------------------------------------------------ job status

class RunRow(Model):
    run: str = Field(description="the run, by its path")
    shows: str = Field(default="", description="its state's word, as its card shows it",
                       json_schema_extra={"doc": "web.md § 7.6"})
    state: str = Field(description="its state", json_schema_extra={"doc": "jobs.md § 5.2"})
    words: str = Field(default="", description="what its records say of it")
    sets: dict[str, int] = Field(default_factory=dict, description="for a run of a case's loop, how many sets it "
                                 "holds, and how many have each word", json_schema_extra={"doc": "jobs.md § 5.6"})
    progress: runs.RunProgress | None = Field(default=None, description="for a solve, where it is or got to, its "
                                              "monitor's record", json_schema_extra={"doc": "jobs.md § 4.3"})


class FileRun(RunRow):
    files: list[str] = Field(default_factory=list, description="the files it left")


class JobStatusResult(Result):
    folder: str = Field(description="the folder, as named")
    shows: str = Field(default="", description="its state's word, as its card shows it",
                       json_schema_extra={"doc": "web.md § 7.6"})
    state: str = Field(description="its state", json_schema_extra={"doc": "jobs.md § 5.5"})
    describe: str = Field(default="", description="its state in words")
    runs: list[FileRun] = Field(default_factory=list, description="for a stage's folder, each run, oldest first, and "
                                                                  "the files it left")
    stages: list[StageRow] = Field(default_factory=list, description="for a job's folder, its stages")
    next: list[actions.Action] = Field(default_factory=list, description="what its state allows")

    @property
    def report(self) -> view.Report:
        blocks: list = [view.Text(text=str(say(commandline.declared().words.status, folder=Path(self.folder),
                                               shows=self.shows, state=self.state,
                                               describe=Sentence.plain(self.describe))))]
        if self.stages:
            blocks.append(view.Table.of(StageRow, [{**m.model_dump(), "folder": text.path(m.folder)}
                                                   for m in self.stages], "folder", "shows", "state", "run", "words"))
        if self.runs:
            blocks.append(view.Table.of(FileRun, [{"run": r.run, "shows": r.shows, "state": r.state, "words": r.words,
                                                   "files": " ".join(r.files)} for r in self.runs],
                                        "run", "shows", "state", "words", "files"))
        if self.next:
            blocks.append(view.Next(label=reports.line(JOB_STATUS, "allows"), actions=self.next))
        return view.Report(blocks=blocks)


def _said(m, state, words: str = "") -> str:
    """A state in words: its table's sentence, and what its newest run's records say."""
    said = next((r.describe for r in m.rules if r.state is state), None)
    if said is None and m.past is not None:
        return _said(m.past, state, words)
    return f"{said}: {words}" if words else said or ""


@operation(JOB_STATUS, result=JobStatusResult)
def job_status(req: JobStatusRequest, ctx: Context) -> JobStatusResult:
    """Show a job's state and its stages', or a stage's and its runs. Each run with its state and the
    files it left."""
    named_folder, held, rf = launch.requested(ctx, req.dir, job=False)
    if held.is_job:
        m = stages.job_machine(ctx)
        seen = rf.job(named_folder)
        f = seen.facts
        first = f.first.facts.newest.words if f.first is not None and f.first.facts.newest else ""
        there = reports.line(JOB_STATUS, "elsewhere", host=f.going.job.host) if f.going.going is None else ""
        words = "; ".join(filter(None, [first if not m.own(seen.state) else "", there,   # where to ask (§ 5.1, rule 4)
                                        f.going.asked]))                                 # its cut-off record unwritten
        return JobStatusResult(folder=req.dir, shows=seen.word or "", state=seen.state.value,
                               describe=_said(m, seen.state, words),
                               stages=stage_rows(f), next=writing.job_steps(ctx, named_folder, seen, made_for(ctx, named_folder)))
    m = stages.machine(ctx)
    seen = rf.stage(named_folder)
    rows = [FileRun(run=r.name, shows=(x := rf.run(r)).shows, state=x.state.value, words=x.words, sets=x.sets,
                    progress=x.progress, files=folders.own_files(ctx, r, x.facts.request))
            for r in rf.runs(named_folder)]
    words = seen.facts.newest.words if seen.facts.newest is not None and not m.own(seen.state) else ""
    machine = made_for(ctx, named_folder)
    return JobStatusResult(folder=req.dir, shows=seen.word or "", state=seen.state.value,
                           describe=_said(m, seen.state, words), runs=rows,
                           next=[actions.at(a, machine) for a in seen.next])


# ------------------------------------------------------------------ job list

class JobRow(Model):
    id: str = Field(description="the job, as its address names it: `<host>-<pid>`")
    how: str = Field(description="how and when it went")
    folder: str = Field(description="the job's folder")
    going: str = Field(description="whether it is still running, has ended, or runs on another host")
    shows: str = Field(default="", description="the job's state's word", json_schema_extra={"doc": "web.md § 7.6"})
    state: str = Field(default="", description="the job's state", json_schema_extra={"doc": "jobs.md § 5.5"})
    stages: list[StageRow] = Field(default_factory=list, description="each of its stages, with its state")
    next: list[actions.Action] = Field(default_factory=list, description="its next steps: `job status`; while it runs, "
                                       "`job cancel`; when it has ended, the line it ends with",
                                       json_schema_extra={"doc": "jobs.md § 5.4"})


class JobListResult(Result):
    jobs: list[JobRow] = Field(default_factory=list, description="every job launched from this machine")
    unreadable: list[str] = Field(default_factory=list, description="each job's file that does not read, by its path")

    @property
    def report(self) -> view.Report:
        if not self.jobs and not self.unreadable:
            return view.Report(blocks=[view.Text(text=reports.line(JOB_LIST, "none"))])
        blocks: list = [view.Text(text=reports.line(JOB_LIST, "counted", jobs=say(count(len(self.jobs), "job"))))]
        for j in self.jobs:
            job = dict(id=j.id, how=Sentence.plain(j.how), folder=Path(j.folder), going=Sentence.plain(j.going))
            blocks.append(view.Text(text=reports.line(JOB_LIST, "job_state", shows=Sentence.plain(j.shows),
                                                      state=j.state, **job) if j.state
                                    else reports.line(JOB_LIST, "job", **job)))
            if j.stages:
                blocks.append(view.Table.of(StageRow, [{**s.model_dump(), "folder": text.path(s.folder)}
                                                       for s in j.stages], "folder", "shows", "state", "run", "words"))
            if j.next:
                blocks.append(view.Next(label=reports.line(JOB_LIST, "for", id=j.id), actions=j.next))
        blocks += [view.Text(text=reports.line(JOB_LIST, "unreadable", file=Path(p))) for p in self.unreadable]
        return view.Report(blocks=blocks)


@operation(JOB_LIST, result=JobListResult)
def job_list(req: JobListRequest, ctx: Context) -> JobListResult:
    """List the jobs launched from this machine, their states and their stages'. A job that has ended
    is shown once, with its next steps, then dropped from the list."""
    jobs, unreadable = [], []
    m = stages.job_machine(ctx)
    for file, held in addresses.listing():
        if not held.reads:
            unreadable.append(str(file))
            continue
        a: addresses.JobAddress = held.value
        going = addresses.going(ctx, a)         # the one test of a job going, handed its address (§§ 5.1, 5.4)
        if going is None:
            jobs.append(JobRow(id=a.id, how=f"{a.how}, {a.time}", folder=a.folder,
                               going=f"on {a.host}: run job list there"))
            continue
        job_folder = Path(a.folder)
        seen = folder.of(ctx, job_folder).job(job_folder) if job_folder.is_dir() else None
        f, state = (seen.facts, seen.state) if seen is not None else (None, None)
        steps = []                              # its job table's steps: a job going, its `running` row's (§ 5.5)
        if seen is not None:
            shown = m.states.running if going else state
            only = (stages.STATUS,) if going and a.how is addresses.How.waited_on else ()     # stopped at its terminal
            machine = made_for(ctx, job_folder)
            steps = [actions.at(s, machine) for s in m.next(shown, f, *only)] if going \
                else writing.job_steps(ctx, job_folder, seen, machine)
        steps.append(actions.command(JOB_STATUS, dir=a.folder))      # each job comes with its status line
        jobs.append(JobRow(id=a.id, how=f"{a.how}, {a.time}", folder=a.folder,
                           going="running" if going else "ended -- shown once, now dropped from the list",
                           shows=m.word(state) or "" if state is not None else "",
                           state=state.value if state is not None else "",
                           stages=stage_rows(f) if f is not None else [],
                           next=list({s.command: s for s in steps}.values())))
        if not going:
            addresses.remove(a.id)
    return JobListResult(jobs=jobs, unreadable=unreadable)


# ------------------------------------------------------------------ job cancel

class CancelOutcome(Outcome):
    job: str = Field(default="", description="the job's folder")
    stopped: bool = Field(default=False, description="whether it was running when it was stopped")
    runs: list[str] = Field(default_factory=list, description="each run of its stages that had not ended")
    next: list[actions.Action] = Field(default_factory=list, description="what its state allows once stopped",
                                       json_schema_extra={"doc": "jobs.md § 5.4"})

    @property
    def report(self) -> view.Report:
        said = reports.line(JOB_CANCEL, "cancelled" if self.stopped else "ended", job=Path(self.job))
        return view.Report(blocks=[view.Text(text=said), *([view.Next(label=reports.line(JOB_CANCEL, "to_see"),
                                                                     actions=self.next)] if self.next else [])])


@operation(JOB_CANCEL, result=CancelOutcome, subject=lambda req: [])
class JobCancel:
    """Stop a job, by its folder: the job its newest start record names, launched by femkit or started
    by `bash job.sh`. Its processes are sent SIGTERM; each stage's run script then ends its run."""

    def plan(self, req: CancelRequest, ctx: Context) -> Plan:
        c = launch.cancelling(ctx, req)
        return Plan(holds={"runs": [str(r) for r in c.runs]}, steps=(Step(
            id="cancel", describe=f"send SIGTERM to the job in {text.path(c.folder)} (process {c.job.pid}); write "
                                  f"{layout.read_once(ctx).name('cancel')} into its "
                                  f"{count(len(c.runs), 'run')} going"),))

    def observe(self, req: CancelRequest, ctx: Context) -> dict:
        """The job's newest start record, and whether it goes, as they are now."""
        job_folder = Path(req.job).resolve()
        g = folder.going(ctx, job_folder)
        return {"start": persist.sha256(g.file) if g.file is not None else None, "going": g.going}

    def apply(self, plan: Plan, ctx: Context, observer) -> CancelOutcome:
        req = CancelRequest.model_validate(plan.request)
        stopped: list[bool] = []

        def do(step: Step, where: Path):
            stopped.append(launch.cancel(ctx, launch.cancelling(ctx, req)))
            return "done", None

        status, where = run_steps(plan, ctx, observer, do)
        now = ctx.fresh()
        job_folder = Path(req.job).resolve()
        seen = folder.of(now, job_folder).job(job_folder)
        return CancelOutcome(plan=plan, status=status, log=str(where), job=req.job, stopped=bool(stopped and stopped[0]),
                             runs=plan.holds["runs"], next=writing.job_steps(now, job_folder, seen, made_for(now, job_folder)))
