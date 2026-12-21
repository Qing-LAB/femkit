"""Environment operations (envs.md § 7)."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal

from pydantic import Field

from femkit.config.probe import place
from femkit.core import actions, reports, text, view
from femkit.core.errors import UsageError
from femkit.core.eventlog import EventLog, StepState, fold
from femkit.core.issues import Issue
from femkit.core.operations import CLI_ALONE, Context, Outcome, Plan, Result, Step, operation, run_steps
from femkit.core.schema import Model
from femkit.core.sentence import Sentence, say
from femkit.definitions import catalogue
from femkit.envs import checks, install, layout, manager
from femkit.envs.records import CheckOutcome
from femkit.envs.state import (INSTALL, QUALIFIED, REMOVE, VALIDATE_GPU, EnvFacts, Gpu, added, added_pip, alone,
                               default_environments, definition, delivering, facts, gpu, install_fingerprint, lacking,
                               machine, observe, operations_of, opt_in_present, opt_in_said, orphaned, projects,
                               require, sentences, step, taking, to_deliver, tools_steps)
from femkit.envs.requests import EnvListRequest, CleanRequest, LogRequest, InstallRequest, ValidateRequest
from femkit.envs.requests import ENV_CLEAN, ENV_INSTALL, ENV_LIST, ENV_LOG, ENV_VALIDATE


# ------------------------------------------------------------------ env list

class EnvRow(Model):
    name: str = Field(description="the environment")
    state: str = Field(description="its state", json_schema_extra={"doc": "envs.md § 2.1"})
    gpu: Gpu | None = Field(description="whether its GPU checks passed; none unless it is ready or failing",
                            json_schema_extra={"doc": "envs.md § 6.5"})
    description: str = Field(description="what it holds")
    default: bool = Field(description="whether `env bootstrap` and `env install --all` install it")
    managed: str = Field(description="its name in the package manager's list", title="manager's name",
                         json_schema_extra={"doc": "envs.md § 3.1"})
    prefix: str | None = Field(default=None, description="the folder it is installed in; none when it is not")
    deliver: list[str] = Field(default_factory=list, description="packages your projects add that it lacks; "
                               "`env install` adds them", json_schema_extra={"doc": "envs.md § 4.1"})
    opt_in: dict[str, bool] = Field(default_factory=dict, description="each of its developer tools, and whether it is "
                                    "installed; never needed for ready", json_schema_extra={"doc": "envs.md § 2.1"})


class ListResult(Result):
    rows: list[EnvRow] = Field(description="every environment")

    @property
    def report(self) -> view.Report:
        return view.Report(blocks=[view.Text(text=reports.line(ENV_LIST, "environments")), view.Table.of(
            EnvRow, [{"name": r.name, "managed": r.managed, "state": r.state, "gpu": f"gpu {r.gpu}" if r.gpu else "",
                      "description": r.description} for r in self.rows],
            "name", "managed", "state", "gpu", "description")])


@operation(ENV_LIST, result=ListResult)
def env_list(req: EnvListRequest, ctx: Context) -> ListResult:
    """List every environment, its state and what it holds. Shows whether each GPU build's checks passed, and what
    your projects add that an environment lacks."""
    defs = catalogue.environments(ctx)
    rows, issues = [], []
    for name in sorted(defs):
        f, state = observe(ctx, name)
        deliver = delivering(ctx, f, state)
        rows.append(EnvRow(name=name, state=state.value, gpu=gpu(ctx, f, state),
                           description=defs[name].description, default=defs[name].default,
                           managed=catalogue.managed(ctx, name), prefix=str(f.prefix) if f.prefix else None,
                           deliver=deliver, opt_in={o.name: o.present for o in f.opt_in_present}))
        issues += [i for i in (to_deliver(ctx, f, state, deliver), orphaned(ctx, f, state), opt_in_absent(ctx, f))
                   if i is not None]
    return ListResult(rows=rows, issues=issues)


def opt_in_absent(ctx: Context, f: EnvFacts) -> Issue | None:
    """That an installed environment's prefix lacks opt-in items of its definition — a package, or a
    step's result — in the one sentence that says it (`EnvFacts.opt_in_lacking`), with the step their
    table's row gives (`tools_steps`; envs.md § 7): said, never a defect — none where it holds them
    all, or where it is not installed, which its state says."""
    lacking = f.opt_in_lacking
    return None if lacking is None else Issue(severity="info", code="opt-in-absent", subject=f.name, sentence=lacking,
                                              next=tools_steps(ctx, f.name, True))


# ------------------------------------------------------------------ env clean

class CleanOutcome(Outcome):
    name: str = Field(default="", description="the environment")

    @property
    def report(self) -> view.Report:
        said = "absent" if not self.plan.steps else "removed" if self.status == "done" else "failed"
        return view.Report(blocks=[view.Text(text=reports.line(ENV_CLEAN, said, name=self.name))])


@operation(ENV_CLEAN, result=CleanOutcome, subject=lambda req: [layout.subject(req.name)])
class EnvClean:
    """Remove an environment. Its saved package list is kept, so `env install` builds it again as it was."""

    def plan(self, req: CleanRequest, ctx: Context) -> Plan:
        """Its `remove` task, where its table gives the state one (envs.md § 2.2): the install's own
        `remove` step, the task alone, so its sentence the task's (§ 4.2; core.md § 7)."""
        f, state = observe(ctx, req.name)
        require(ctx, f, state, "clean")
        m = machine(ctx)
        if REMOVE not in m.does(state, f):
            return Plan()
        alone(req.name)
        removal = install.remove_step(install.target(ctx, req.name), str(m.said(REMOVE, f)))
        return Plan(steps=(removal,))

    def observe(self, req: CleanRequest, ctx: Context) -> dict:
        f, state = observe(ctx, req.name)
        return {"state": state.value, "prefix": str(f.prefix) if f.prefix else None}

    def apply(self, plan: Plan, ctx: Context, observer) -> CleanOutcome:
        """Its step through the install's one door, `run_step`: a removal ended by SIGKILL is
        `killed` (envs.md §§ 2.3, 7)."""
        req = CleanRequest.model_validate(plan.request)

        def do(step: Step, where: Path):
            return install.run_step(install.target(ctx, req.name), step, where, observer.note, observer.step_log)

        status, where = run_steps(plan, ctx, observer, do)
        return CleanOutcome(plan=plan, status=status, log=str(where), name=req.name)


# ------------------------------------------------------------------ env log

class LogResult(Result):
    operation: str | None = Field(default=None, description="the folder of the last command's log; none if none ran")
    outcome: Literal["done", "failed"] | None = Field(default=None, description="how it ended; none when it did not")
    steps: list[StepState] = Field(default_factory=list, description="its steps, in order")

    @property
    def report(self) -> view.Report:
        if self.operation is None:
            return view.Report(blocks=[view.Text(text=reports.line(ENV_LOG, "none"))])
        return view.Report(blocks=[
            view.Text(text=reports.line(ENV_LOG, "last", operation=Path(self.operation),
                                        outcome=Sentence.plain(self.outcome) if self.outcome
                                        else reports.said(ENV_LOG, "not_ended"))),
            view.Table.of(StepState, [{"outcome": s.outcome, "id": s.id, "log": text.path(s.log) if s.log else ""}
                                      for s in self.steps], "outcome", "id", "log")])


@operation(ENV_LOG, result=LogResult)
def env_log(req: LogRequest, ctx: Context) -> LogResult:
    """Show the last command run on an environment. Lists its steps, how each ended, and their logs."""
    definition(ctx, req.name)  # an unknown name is refused, naming the environments
    runs = operations_of(req.name)
    if not runs:
        return LogResult()
    state = fold(EventLog(runs[-1]).events())
    return LogResult(operation=str(runs[-1].parent), outcome=state.outcome,
                     steps=list(state.steps))


# ------------------------------------------------------------------ env install

def last_install(name: str) -> tuple[str | None, frozenset[str]]:
    """What a resume continues (envs.md § 2.3): the newest install's fingerprint, and every step
    that finished in the unbroken run of unfinished installs with that fingerprint — each resume
    continues the one before it. A validate between them is no install and breaks no run; an
    install that ended done ends the run, and leaves nothing to resume."""
    fingerprint, finished = None, set()
    for run in reversed(operations_of(name)):
        state = fold(EventLog(run).events())
        if state.operation != ENV_INSTALL.name:
            continue
        this = state.basis.get("install_fingerprint")
        if state.outcome == "done" or (fingerprint is not None and this != fingerprint):
            break
        fingerprint = this
        finished |= set(state.finished_steps)
    return fingerprint, frozenset(finished)


def _requested(req: InstallRequest, ctx: Context) -> list[str]:
    """The environments the request names — every default one, for `all` — each once, in order;
    the request's door refuses both and neither (`operations.paired`, api.md § 4.1)."""
    return default_environments(ctx) if req.all else list(dict.fromkeys(req.names))


class EnvResult(Model):
    name: str = Field(description="the environment")
    status: Literal["done", "failed", "nothing to do", "not reached", "planned"] = Field(
        description="how its install ended; `not reached` when an earlier one failed; `planned` before it runs")
    state: str | None = Field(default=None, description="its state afterwards — before, while planned; none when not "
                                                        "reached", json_schema_extra={"doc": "envs.md § 2.1"})
    does: list[str] = Field(default_factory=list, description="what the install does to it, by its table's tasks",
                            json_schema_extra={"doc": "envs.md § 2.2"})
    describe: list[str] = Field(default_factory=list, description="each of those in words", title="what it does")
    log: str | None = Field(default=None, description="the folder of its install's log")
    validation: str | None = Field(default=None, description="the folder of its checks' log, when they ran")


class InstallOutcome(Outcome):
    environments: list[EnvResult] = Field(default_factory=list, description="each environment, in order")
    next: list[actions.Action] = Field(default_factory=list, description="for each environment whose install failed, "
                                                                         "the command that shows its log")

    @property
    def report(self) -> view.Report:
        """Each environment's row headed by what the install does to it, in its tasks' sentences
        (envs.md § 2.2)."""
        said = "planned" if self.status == "planned" else "installed" if self.ok() else \
            "failed" if self.status == "failed" else "not_ready"
        blocks = [view.Text(text=reports.line(ENV_INSTALL, said)), view.Table.of(
            EnvResult, [{"name": e.name, "describe": "; ".join(e.describe), "status": e.status, "state": e.state or "",
                         "log": text.path(e.validation or e.log) if e.validation or e.log else ""}
                        for e in self.environments], "name", "describe", "status", "state", "log")]
        return view.Report(blocks=blocks + ([view.Next(label=reports.line(ENV_INSTALL, "read"), actions=self.next)]
                                            if self.next else []))


def _failed_checks(name: str, outcomes: list[CheckOutcome], ids: frozenset[str]) -> list[Issue]:
    """One finding for each of the checks ``ids`` that failed: its reason, and its log as the
    file the person opens (core.md § 10)."""
    return [Issue(severity="error", code="check-failed", subject=name,
                  sentence=say("check {check} failed: {why}", check=o.id, why=Sentence.plain(o.reason or "")), file=o.log)
            for o in outcomes if o.outcome == "failed" and o.id in ids]


def _killed(ctx: Context, name: str, steps: list[str]) -> Issue:
    """A step ended by SIGKILL, with what to do about where it ran, in the words its place's row of
    `where.toml` gives (envs.md § 7.3): the install again, as the environment table's row gives it
    for the state the killed step left it in — one source of a next step (framework.md § 3) —
    inside an allocation first, at a place whose row names one, where the scheduler kind declares
    its `interactive` command."""
    here = place(catalogue.schedulers(ctx), ctx.env)
    words = catalogue.where(ctx)[here.where]
    again = step(ctx, name, observe(ctx, name)[1], INSTALL)
    advice, next_ = words.killed, again
    if words.allocation is not None and here.kind is not None and here.kind.interactive:
        advice = words.allocation.killed
        next_ = (actions.shell(here.kind.interactive, note=words.allocation.opens),
                 *(a.model_copy(update={"note": words.allocation.inside}) for a in again))
    return Issue(severity="error", code="killed", subject=name,
                 sentence=say("{name}: {steps} killed (SIGKILL), most often by a memory limit; {advice}", name=name,
                              steps=steps, advice=say(advice)),
                 next=next_)


def _not_ready(ctx: Context, f, state, outcomes: list[CheckOutcome]) -> list[Issue]:
    """Why an environment a command finished is not ready: that it is not, with what its state
    allows, and one finding for each CPU check that failed."""
    return [Issue(severity="error", code="not-ready", subject=f.name,
                  sentence=say("{name} is {state}", name=f.name, state=state.value),
                  next=machine(ctx).next(state, f)),
            *_failed_checks(f.name, outcomes, f.declared_checks - f.device_checks)]


def _install_basis(ctx: Context, name: str) -> dict:
    """What an install of ``name`` rests on: its state, its install fingerprint, its place, the
    saved lock it would create from — none while no manager is named to fingerprint it — the
    earlier install it would resume, the packages the projects declare for it and those of them its
    prefix lacks, and the opt-in items it holds."""
    f, state = observe(ctx, name)
    fingerprint = install_fingerprint(ctx, name, manager.named_kind(ctx))
    resumed, finished = last_install(name)
    return {"state": state.value, "install_fingerprint": f.install_fingerprint,
            "prefix": str(f.prefix) if f.prefix else None,
            "saved_lock": fingerprint is not None and layout.lock_file(name, fingerprint).exists(),
            "resume": {"install_fingerprint": resumed, "finished": sorted(finished)},
            "projects": added(ctx, name), "projects_pip": added_pip(ctx, name), "lacking": lacking(ctx, f),
            "opt_in": {o.name: o.present for o in f.opt_in_present}}


@dataclass(frozen=True)
class Planned:
    """What `install` does to one environment (envs.md §§ 2.2, 4.2): its tasks, by their names in its
    table, each where its guard holds — the head of its part of the plan — their steps, and the
    findings its plan carries."""

    does: tuple[str, ...] = ()
    steps: tuple[Step, ...] = ()
    issues: tuple[Issue, ...] = ()


def _env_steps(ctx: Context, name: str, clean: bool, dev_tools: bool = False) -> Planned:
    """What `install` (or `install --clean`) does in the environment's state, where its table allows
    it there (envs.md § 2.2): the tasks the table's `[does]` gives the state, each where its guard
    holds over the facts the install observes — asked `--clean`, its last install resumable for this
    fingerprint (§ 2.3), a package the projects declare that it lacks, asked ``dev_tools`` with an
    opt-in item missing from the prefix the install leaves (core.md § 7) — each task's steps built by
    its one function (`install.TASKS`, § 4.2). With them, the findings its plan carries: a build
    without the flag naming the opt-in items it leaves out and the flag that puts them back."""
    f, state = observe(ctx, name)
    require(ctx, f, state, "install --clean" if clean else "install")
    fingerprint, finished = last_install(name)
    now = install_fingerprint(ctx, name, manager.named_kind(ctx))     # what the manager named now would build
    f = replace(f, clean=clean, resumable=fingerprint is not None and fingerprint == now,
                lacking=f.manifest is not None and bool(lacking(ctx, f)))
    env, m = definition(ctx, name), machine(ctx)
    f = replace(f, anew=m.makes_anew(state, f), with_dev_tools=dev_tools)
    does = tuple(t for t in m.does(state, f) if t in install.TASKS)
    if not does:
        return Planned()
    alone(name)
    left_out = (left_out_of(ctx, name),) if f.anew and env.opted_in and not dev_tools else ()
    steps = install.planned(install.Planning(ctx, name, f, does, finished))
    return Planned(does, tuple(steps), left_out)


def left_out_of(ctx: Context, name: str) -> Issue:
    """That a build of ``name`` without `--with-dev-tools` leaves out its opt-in test tooling, each item
    named with its reason, and the step their table's row gives the tools such a build leaves, which
    lack every one (`tools_steps`; envs.md § 3.7)."""
    items = opt_in_present(None, definition(ctx, name), frozenset(), frozenset())   # each item, as a prefix's are said
    return Issue(severity="info", code="opt-in-left-out", subject=name,
                 sentence=say("{name} is built without its developer tools: {items}", name=name,
                              items=opt_in_said(items)),
                 next=tools_steps(ctx, name, True))


def no_opt_in(ctx: Context, names: list[str]) -> UsageError | None:
    """What `--with-dev-tools` says of the environments ``names`` whose definitions declare no opt-in
    record, naming those that declare some, each with the step their tools' table gives them as they
    stand (`tools_steps`; envs.md § 3.7): a
    refusal for one named, a note of `--all`'s plan; none where each declares some."""
    envs = catalogue.environments(ctx)
    plain = [n for n in names if n in envs and not envs[n].opted_in]
    if not plain:
        return None
    some = sorted(n for n, e in envs.items() if e.opted_in)
    return UsageError(say("no developer tools for {plain}; environments with some: {some}", plain=plain, some=some),
                      tuple(a for n in some for a in tools_steps(ctx, n, bool(facts(ctx, n).opt_in_absent))),
                      code="no-opt-in", subject=plain[0])


def row(ctx: Context, name: str, plan: Plan, status: str, state: str | None) -> EnvResult:
    """An environment's row of the outcome, headed by what its plan does to it, in its tasks' sentences
    (`sentences`)."""
    does = plan.holds.get("does", {}).get(name, [])
    return EnvResult(name=name, status=status, state=state, does=does, describe=sentences(ctx, name, does))


@operation(ENV_INSTALL, result=InstallOutcome, subject="plan",
           surfaces=CLI_ALONE)   # it reads the shell it is typed in (api.md § 2, `surfaces`)
class EnvInstall:
    """Install environments, by name or with --all. An interrupted install resumes where it stopped; one already
    ready is left alone unless --clean."""

    def plan(self, req: InstallRequest, ctx: Context) -> Plan:
        names = _requested(req, ctx)
        none = no_opt_in(ctx, names) if req.with_dev_tools else None
        if none is not None and not req.all:       # with `all`, each that declares some takes them (§ 3.7)
            raise none
        planned = {name: _env_steps(ctx, name, req.clean, req.with_dev_tools and definition(ctx, name).opted_in)
                   for name in names}
        under = {name: f"{name}: {'; '.join(sentences(ctx, name, planned[name].does))}" for name in names
                 if planned[name].steps}   # each environment's steps beneath what is done to it (envs.md § 2.2)
        steps = [s.model_copy(update={"id": f"{name}/{s.id}", "under": under[name]})
                 for name in names for s in planned[name].steps]
        validated = {s.id.split("/", 1)[0] for s in steps if s.id.endswith(f"/{install.VALIDATE}")}
        held = {name: [s.model_dump(mode="json") for s in checks.steps(
            checks.runner(ctx, name, definition(ctx, name)), checks.selected(definition(ctx, name), gpu=False))]
            for name in sorted(validated)}
        found = list(projects(ctx).notes) if any(taking(ctx, n) for n in names) else []
        unread = [i for k, i in enumerate(found) if i not in found[:k]]   # a file that does not load: said once
        left_out = [i for name in names for i in planned[name].issues]
        said = [Issue.of(none, "info")] if none is not None else []   # `--all`: what the flag takes nothing for
        return Plan(subjects=tuple(layout.subject(n) for n in names),
                    holds={"checks": held, "does": {n: list(planned[n].does) for n in names}},
                    steps=tuple(steps), issues=[*unread, *said, *left_out])   # what each validate runs, shown with the plan

    def outcome(self, plan: Plan, ctx: Context) -> InstallOutcome:
        """The outcome its plan foresees, `planned` (api.md § 3): each environment's row headed by what
        the install does to it, in its tasks' sentences, its state as it is (envs.md § 2.2)."""
        return InstallOutcome(plan=plan, status="planned", environments=[
            row(ctx, name, plan, "planned" if plan.holds["does"][name] else "nothing to do", basis["state"])
            for name, basis in plan.basis.items()])

    def observe(self, req: InstallRequest, ctx: Context) -> dict:
        """Each requested environment's install basis: every one re-observed before any is touched."""
        return {name: _install_basis(ctx, name) for name in _requested(req, ctx)}

    def apply(self, plan: Plan, ctx: Context, observer) -> InstallOutcome:
        results: list[EnvResult] = []
        status, issues = "done", []
        for name, basis in plan.basis.items():
            if status == "failed":
                results.append(row(ctx, name, plan, "not reached", None))
                continue
            mine = tuple(s.model_copy(update={"id": s.id.split("/", 1)[1]}) for s in plan.steps if s.id.startswith(f"{name}/"))
            env_status, where, killed, outcomes, validated = "done", None, [], [], None
            if mine:
                t = install.target(ctx, name)
                sub = plan.model_copy(update={"subjects": (layout.subject(name),), "steps": mine,
                                              "basis": {"install_fingerprint": t.install_fingerprint}})

                def do(step, where):
                    nonlocal outcomes, validated, t
                    if step.id == install.VALIDATE:  # envs.md § 4.1: its own operation, shown under this step
                        ran, validated, outcomes = validation(
                            ctx, name, False, tuple(Step.model_validate(s) for s in plan.holds["checks"][name]),
                            observer)
                        return ran, validated  # done once every check ran, whatever its verdict
                    outcome, log = install.run_step(t, step, where, observer.note, observer.step_log)
                    if step.id in install.MAKES:    # where the environment is now, asked of the manager (envs.md § 4.1)
                        t = install.target(ctx, name)
                    if outcome == install.KILLED:
                        killed.append(step.id)
                    return outcome, log

                env_status, where = run_steps(sub, ctx, observer, do)
                if killed:
                    issues.append(_killed(ctx, name, killed))
            after, state = observe(ctx, name)
            results.append(row(ctx, name, plan, env_status if mine else "nothing to do", state.value).model_copy(
                update={"log": str(where) if where else None, "validation": str(validated) if validated else None}))
            if env_status == "done" and state is not machine(ctx).states.ready:
                issues += _not_ready(ctx, after, state, outcomes)
            status = "failed" if env_status == "failed" else status
        return InstallOutcome(plan=plan, status=status, environments=results, issues=issues,
                              next=[a for e in results if e.status == "failed" for a in failed_steps(e)])


def failed_steps(e: "EnvResult") -> tuple[actions.Action, ...]:
    """What an install that failed offers for its environment, whatever state it left it in: the
    command that reads what it did, step by step — a situation no state of its table is (api.md § 2.3)."""
    return (actions.command(ENV_LOG, name=e.name),)


# ------------------------------------------------------------------ env validate

def validation(ctx: Context, name: str, gpu: bool, plan_steps: tuple[Step, ...], observer
               ) -> tuple[str, Path, list[CheckOutcome]]:
    """The planned checks of the environment ``name`` run as their own operation
    (`checks.run_validation`; envs.md § 6.5), against its check fingerprint and the results its
    prefix holds as it starts."""
    f = facts(ctx, name)
    return checks.run_validation(ctx, checks.runner(ctx, name, definition(ctx, name)), f.check_fingerprint,
                                 f.checks, gpu, plan_steps, observer)


class ValidateOutcome(Outcome):
    name: str = Field(default="", description="the environment")
    state: str | None = Field(default=None, description="its state afterwards", json_schema_extra={"doc": "envs.md § 2.1"})
    gpu: Gpu | None = Field(default=None, description="whether its GPU checks passed, afterwards",
                            json_schema_extra={"doc": "envs.md § 6.5"})
    outcomes: list[CheckOutcome] = Field(default_factory=list, description="each check's result")

    @property
    def report(self) -> view.Report:
        state = Sentence.plain(self.state) if self.state else reports.said(ENV_VALIDATE, "not_validated")
        head = reports.line(ENV_VALIDATE, "state_gpu", name=self.name, state=state, gpu=Sentence.plain(self.gpu)) \
            if self.gpu else reports.line(ENV_VALIDATE, "state", name=self.name, state=state)
        return view.Report(blocks=[view.Text(text=head), view.Table.of(
            CheckOutcome, [{"outcome": o.outcome, "id": o.id, "reason": o.reason,
                            "log": text.path(o.log) if o.log and o.outcome == "failed" else ""}
                           for o in self.outcomes], "outcome", "id", "reason", "log")])


@operation(ENV_VALIDATE, result=ValidateOutcome, subject=lambda req: [layout.subject(req.name)],
           surfaces=CLI_ALONE)   # it reads the shell it is typed in (api.md § 2, `surfaces`)
class EnvValidate:
    """Run an environment's checks. Records whether it is ready on this machine."""

    @staticmethod
    def _basis(f, state, ctx: Context) -> dict:
        return {"state": state.value, "install_fingerprint": f.install_fingerprint,
                "check_fingerprint": f.check_fingerprint, "prefix": str(f.prefix) if f.prefix else None}

    def plan(self, req: ValidateRequest, ctx: Context) -> Plan:
        f, state = observe(ctx, req.name)
        env = definition(ctx, req.name)
        chosen = checks.selected(env, req.gpu)
        if req.gpu and not any(c.device for c in chosen):  # envs.md § 6.5: nothing to run, whatever its state
            family = catalogue.families(ctx).get(req.name)    # a plain environment's family (envs.md § 3.5)
            gpu = family.gpu if family is not None else None
            # each step as its environment's state allows it, else that state's install (envs.md § 2.2)
            if gpu is not None:
                gpu_state = observe(ctx, gpu)[1]
                raise UsageError(say("{name} is built without CUDA; its GPU environment is {gpu}", name=req.name,
                                     gpu=gpu),
                                 step(ctx, gpu, gpu_state, VALIDATE_GPU) or step(ctx, gpu, gpu_state, INSTALL),
                                 code="no-gpu-check", subject=req.name)
            raise UsageError(say("{name} has no GPU check", name=req.name),
                             step(ctx, req.name, state, "validate") or step(ctx, req.name, state, INSTALL),
                             code="no-gpu-check", subject=req.name)
        require(ctx, f, state, VALIDATE_GPU if req.gpu else "validate")  # envs.md § 2.2
        alone(req.name)
        return Plan(steps=tuple(checks.steps(checks.runner(ctx, req.name, env), chosen)))

    def observe(self, req: ValidateRequest, ctx: Context) -> dict:
        f, state = observe(ctx, req.name)
        return self._basis(f, state, ctx)

    def apply(self, plan: Plan, ctx: Context, observer) -> ValidateOutcome:
        req = ValidateRequest.model_validate(plan.request)
        status, where, outcomes = validation(ctx, req.name, req.gpu, plan.steps, observer)
        f, state = observe(ctx, req.name)
        issues = []
        if state is not machine(ctx).states.ready:  # with --gpu too: a CPU partner it ran again may fail
            issues += _not_ready(ctx, f, state, outcomes)
        if req.gpu and f.gpu != QUALIFIED:
            issues.append(Issue(severity="error", code="gpu-not-qualified", subject=req.name,
                                sentence=say("its GPU checks did not pass: {gpu}", gpu=f.gpu)))
            issues += _failed_checks(req.name, outcomes, f.device_checks)
        return ValidateOutcome(plan=plan, status=status, log=str(where), name=req.name, state=state.value,
                               gpu=gpu(ctx, f, state), outcomes=outcomes, issues=issues)
