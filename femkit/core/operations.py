"""Operations: the one shape of everything femkit does for a person (api.md § 2–3).

A domain declares an operation with ``@operation``; the registry collects the
declarations and the surfaces serve them. Nothing here knows a domain.
"""

from __future__ import annotations

import inspect
import os
from contextlib import ExitStack
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import IO, Any, Callable, Iterable, Iterator, Literal, Mapping, Protocol, TypeVar

from pydantic import Field, ValidationError, computed_field, field_validator

from femkit.core import actions, clock, commandline, dirs, paths, persist, text, view
from femkit.core.actions import Verb
from femkit.core.errors import PlanStale, UsageError
from femkit.core.eventlog import OUTCOMES, EventLog
from femkit.core.issues import Issue
from femkit.core.locks import SUBJECT, subject_lock
from femkit.core.process import identify
from femkit.core.schema import (SHA256, WANTED, Model, closed, contradictions, described, either, field_extras, given,
                                matching, problems, reason_of)
from femkit.core.sentence import Sentence, count, lines, one_of, say

T = TypeVar("T")


# --------------------------------------------------------------------- context

@dataclass
class Context:
    """One per invocation (api.md § 2.4): the process environment, read once; the folder of
    femkit's definitions every operation reads (definitions.md § 2.2); the clock."""

    env: Mapping[str, str]
    definitions: Path
    now: Callable[[], datetime] = clock.now
    _cache: dict[str, Any] = field(default_factory=dict, repr=False)
    _release: Callable[[], None] | None = field(default=None, repr=False)

    def release(self) -> None:
        """End the runner's hold on the operation's subjects, once its writes are done, before
        it waits — a launch waited on (api.md § 3; core.md § 5). Once is enough; outside an
        apply, nothing is held."""
        if self._release is not None:
            release, self._release = self._release, None
            release()

    def cached(self, key: str, factory: Callable[[], T]) -> T:
        if key not in self._cache:
            self._cache[key] = factory()
        return self._cache[key]

    @classmethod
    def from_process(cls, definitions: Path | None = None) -> "Context":
        """The one way a context is made (api.md § 2.4): the process environment, the clock, and
        femkit's shipped definitions, `paths.definitions()`, for every surface — or, given
        ``definitions``, that folder, a test's own copy (testing.md § 2.1). No variable, setting or
        option fills it otherwise."""
        return cls(env=dict(os.environ), definitions=definitions if definitions is not None else paths.definitions())

    def fresh(self) -> "Context":
        """The same invocation's variables, definitions and clock, with nothing read yet: the world as
        it is now."""
        return Context(env=self.env, definitions=self.definitions, now=self.now)


# --------------------------------------------------------------------- results

class Result(Model):
    """Every operation's result (api.md § 2.3). Its report is a field of its schema, computed from its
    fields: each result declares it as a property, which this one field serializes, so the JSON a
    program or the page reads carries it and the page's type of it is generated (web.md § 7.7). Whether
    it is live is said by the one result that may be, `study flow`'s, and the command line prints
    nothing of it."""

    issues: list[Issue] = Field(default_factory=list, description="findings to act on")
    live: bool = Field(default=False, description="whether what it shows may change with no action of the page's: "
                                                  "the page reads it again at an interval while it is so",
                       json_schema_extra={"doc": "web.md § 9.1"})

    def ok(self) -> bool:
        return not any(i.severity == "error" for i in self.issues)

    @computed_field(description="what the command shows: its lines and tables, then its findings",
                    json_schema_extra={"doc": "web.md § 7.7"})
    @property
    def report(self) -> view.Report:
        """What a person reads, as data, built from the result's fields alone (api.md § 2.3)."""
        raise NotImplementedError(f"{type(self).__name__} builds no report")

    def text(self) -> str:
        """The report as the command line writes it: the one text of every result."""
        return text.report(self.report, self.issues)


class Step(Model):
    id: str = Field(description="stable within the plan; what the event log records")
    describe: str = Field(description="what it does, in one line")
    argv: tuple[str, ...] | None = Field(default=None, description="the command it will run, when it runs one")
    under: str | None = Field(default=None, description="the heading it stands under, said once above the steps "
                              "that share it; none where it stands alone", json_schema_extra={"doc": "api.md § 3"})

    def opens(self, before: str | None) -> bool:
        """Whether its heading is said above it, after a step that stood under ``before``: it stands
        under one, and another than that step's — each heading said once, above the steps after it
        that share it (api.md § 3). The one rule of every renderer of steps on this side; the page's
        is `kernel/steps.ts`, `beneath`."""
        return self.under is not None and self.under != before


class Empty(Model):
    """The flag that states an asked list empty, which the answer `none` gives (api.md § 3.1)."""

    field: str = Field(description="the request field of the flag")
    says: str = Field(description="what an empty list says, as the question says it")


class Ask(Model):
    """A question a surface asks the person on a terminal before consent (api.md § 3.1)."""

    key: str = Field(description="the request field the answer fills")
    question: str = Field(description="the question, one line")
    context: tuple[str, ...] = Field(default=(), description="what is shown beside it")
    empty: Empty | None = Field(default=None, description="for a list a flag states empty: that flag, which the "
                                                          "answer `none` gives; none for any other")


class Plan(Model):
    operation: str = Field(default="", description="the operation's name; `Operation.plan` writes it")
    request: dict = Field(default_factory=dict, description="the request, as JSON; `Operation.plan` writes it")
    subjects: tuple[str, ...] = Field(default=(), description="what it changes, locked while it runs")
    shared: tuple[str, ...] = Field(default=(), description="what it uses without changing, locked shared while it runs",
                                    json_schema_extra={"doc": "core.md § 5"})
    basis: dict = Field(default_factory=dict, description="the facts the plan rests on, observed before it was made; "
                                                          "apply refuses when they differ then",
                        json_schema_extra={"doc": "api.md § 3"})
    holds: dict = Field(default_factory=dict, description="what the plan decided that apply uses as decided: values "
                                                          "measured, a record, other operations' plans")
    steps: tuple[Step, ...] = Field(default=(), description="every step, in order; empty: nothing to do")
    issues: list[Issue] = Field(default_factory=list, description="findings to know before you agree")
    asks: tuple[Ask, ...] = Field(default=(), description="questions asked on a terminal; unanswered, the plan stands "
                                                          "as it is")
    report: view.Report = Field(default_factory=view.Report, description="what the outcome would show, before "
                                "anything is written: the page's Preview",
                                json_schema_extra={"doc": "api.md § 3"})

    def text(self, brief: bool = False) -> str:
        """The plan as a person reads it: its steps, with their command lines — each heading said once
        above the steps after it that share it, those steps beneath it, numbered on across headings
        (api.md § 3) — then the report its outcome would show and its findings; ``brief``: the steps
        alone (what `--yes` prints before applying, api.md § 4.2)."""
        n = len(self.steps)
        words = commandline.declared().words
        out = [str(say(words.plan, steps=say(count(n, "step")))) if n else words.nothing]
        under = None
        for i, step in enumerate(self.steps, 1):
            if step.opens(under):
                out.append(f"  {step.under}")
            under = step.under
            indent = "  " if under is None else "    "
            out.append(f"{indent}{i}. {step.describe}")
            if step.argv and not brief:
                out.append(f"{indent}     $ {text.show(list(step.argv))}")
        shown = "" if brief else text.report(self.report, self.issues)
        return "\n".join(out + ([shown] if shown else []))

    def digest(self) -> str:
        """The SHA-256 of its canonical JSON, the report left out: drawn from what the plan rests
        on, it adds nothing an apply must match — its steps and its request are (api.md § 3)."""
        return persist.canonical_sha256(self.model_dump(mode="json", exclude={"report"}))


class PlanAnswer(Model):
    """A changing operation's plan, and the digest its apply must carry: the one answer of a plan,
    as `--dry-run --json` prints it and the page's `/plan` answers it (api.md § 4.4)."""

    plan: Plan
    digest: str
    text: str = Field(description="the plan, as text")

    @classmethod
    def of(cls, plan: Plan) -> "PlanAnswer":
        return cls(plan=plan, digest=plan.digest(), text=plan.text())


class Applying(Model):
    """What an apply is sent (web.md § 1): the request, and the digest of the plan the person saw — the
    one home of the apply's field names, which the web adapter reads a body by and the bundle carries to
    the page (web.md § 8.1). An upload's apply sends each in its query, by the same names."""

    request: dict[str, Any] = Field(description="the request, as its plan was made from it; in a query, as its JSON")
    digest: str | None = Field(default=None, description="the digest of the plan the person saw; another, or "
                                                         "none, and the apply is refused, `plan-differs`")

    @field_validator("request", mode="before")
    @classmethod
    def _queried(cls, value: Any) -> Any:
        """A request sent in a query, as its JSON text: read as JSON (core.md § 4); anything else as it
        is."""
        return persist.json_value(value) if isinstance(value, str) else value


class Started(Model):
    """A line of an apply's answer: a run started, at this operation directory, with the steps it runs
    as its own plan states them — what its event log names them by, which an operation running each
    subject apart names otherwise than its whole plan does (web.md § 1)."""

    operation: str = Field(description="`<what>/<time>`: what the events and tail routes take")
    steps: tuple[Step, ...] = Field(default=(), description="the steps it runs, each by the ID its events name")

    @classmethod
    def of(cls, plan: Plan, where: Path) -> "Started":
        """The run of ``plan`` started in the operation directory ``where`` — what an observer is told
        as it starts (`Observer.operation_start`)."""
        return cls(operation=str(OperationAddress.of(where)), steps=plan.steps)


class Outcome(Result):
    """The result of ``apply`` — or, `planned`, the outcome a plan foresees, before anything is
    written, whose report says what is to be done and never that it was (api.md § 3, `report`)."""

    plan: Plan = Field(description="the plan that was applied")
    status: Literal["done", "failed", "planned"] = Field(
        description="whether every step finished; `planned` before anything runs",
        json_schema_extra={"doc": "api.md § 2.3"})
    log: str | None = Field(default=None, description="the folder of this command's log")

    def ok(self) -> bool:
        return self.status == "done" and super().ok()


class Upload(Model):
    """A file a request receives as a streamed body (api.md § 2.3): its request field is declared
    `upload` (`json_schema_extra={"upload": True}`, core.md § 2). At plan it holds the file's
    description alone, so the plan is made, and shown, before a byte is sent; at apply the same,
    the surface handing the apply the body as a stream beside the request, never in its JSON."""

    name: str = Field(description="the file's name, as it is written")
    size: int = Field(ge=0, description="its exact size, in bytes")
    sha256: str = matching(SHA256, description="the SHA-256 of its bytes")


#: The annotation a request field declaring an upload carries (core.md § 2).
UPLOAD = "upload"


def upload_field(request: type[Model]) -> str | None:
    """The field of ``request`` declared `upload`, by its name; none where it declares none — at
    most one (api.md § 2.3)."""
    found = [n for n, f in request.model_fields.items() if field_extras(f).get(UPLOAD)]
    if len(found) > 1:
        raise TypeError(f"{request.__name__} declares {len(found)} uploads; a request receives one stream at most")
    return found[0] if found else None


class FileOutcome(Outcome):
    """An outcome that is a file for the person to take away, made as it is read and never written
    into femkit's home (api.md § 2.3): its name, its exact size — and, served by the web adapter, a
    one-time download address. Its bytes are its operation's `stream(outcome)` (`Operation.stream`);
    where they go is the surface's alone: the command line writes them into the file its own `--to`
    names, the page downloads them through the address."""

    name: str | None = Field(default=None, description="its name, as a download names it")
    size: int | None = Field(default=None, description="its exact size, in bytes")
    address: str | None = Field(default=None, description="its one-time download address on the page; none on the "
                                "command line", json_schema_extra={"doc": "web.md § 1"})


class Observer(Protocol):
    """What a surface is told while steps run (api.md § 3): where the logs are, each step
    with its place in the run, and how each ended."""

    def operation_start(self, plan: Plan, where: Path) -> None: ...
    def step_start(self, step: Step, index: int, total: int) -> None: ...
    def step_log(self, log: Path) -> None: ...
    def step_end(self, step: Step, outcome: str, log: Path | None) -> None: ...
    def note(self, text: str) -> None: ...
    def operation_end(self, plan: Plan, status: str) -> None: ...


class SilentObserver:
    def operation_start(self, plan: Plan, where: Path) -> None:
        pass

    def step_start(self, step: Step, index: int, total: int) -> None:
        pass

    def step_log(self, log: Path) -> None:
        pass

    def step_end(self, step: Step, outcome: str, log: Path | None) -> None:
        pass

    def note(self, text: str) -> None:
        pass

    def operation_end(self, plan: Plan, status: str) -> None:
        pass


class _Recording:
    """The surface's observer, with each step's log also recorded in its run's event log as
    the step reports it (`step-log`), so another surface can find a running step's log.
    Wraps every apply's observer (`Operation.apply`), so a step that reports to the apply's
    observer is recorded as one that reports to `run_steps`'s."""

    def __init__(self, observer: Observer, now: Callable[[], datetime]) -> None:
        self._observer, self._now = observer, now
        self._runs: list[list] = []      # each run in progress, innermost last: [its event log, its step]

    def __getattr__(self, name: str):
        return getattr(self._observer, name)

    def operation_start(self, plan: Plan, where: Path) -> None:
        self._runs.append([EventLog.of(where, self._now), None])
        self._observer.operation_start(plan, where)

    def step_start(self, step: Step, index: int, total: int) -> None:
        if self._runs:
            self._runs[-1][1] = step.id
        self._observer.step_start(step, index, total)

    def step_log(self, log: Path) -> None:
        if self._runs and self._runs[-1][1] is not None:
            self._runs[-1][0].append("step-log", step=self._runs[-1][1], log=str(log))
        self._observer.step_log(log)

    def operation_end(self, plan: Plan, status: str) -> None:
        if self._runs:
            self._runs.pop()
        self._observer.operation_end(plan, status)


def operations_root(subject: str | None = None) -> Path:
    """`<state>/operations/<subject>/`: every operation on a subject; with none, every subject's
    (core.md § 6)."""
    if subject is not None and not SUBJECT.fullmatch(subject):
        raise ValueError(f"{subject!r} is no subject (core.md § 5)")
    return dirs.folder("operations") / (subject or "")


#: An operation folder's name: the moment its run started, the one moment for a name (core.md § 6).
TIME = clock.NAME


@dataclass(frozen=True)
class OperationAddress:
    """`<subject>/<time>`: one operation's folder under `<state>/operations/` (core.md § 6) — how a
    surface names a run, and the event routes take it."""

    subject: str
    time: str

    def __str__(self) -> str:
        return f"{self.subject}/{self.time}"

    def folder(self) -> Path:
        return operations_root(self.subject) / self.time

    @classmethod
    def at(cls, subject: str, moment: datetime) -> "OperationAddress":
        return cls(subject, clock.moment_name(moment))

    @classmethod
    def of(cls, folder: Path) -> "OperationAddress":
        return cls(Path(folder).parent.name, Path(folder).name)

    @classmethod
    def parse(cls, subject: str, time: str) -> "OperationAddress | None":
        """The address these name; None when either breaks its grammar (core.md §§ 5–6)."""
        return cls(subject, time) if SUBJECT.fullmatch(subject) and TIME.fullmatch(time) else None


def operation_dir(plan: Plan, now: datetime) -> Path:
    """`<state>/operations/<subject>/<time>/` for an operation on one subject, or
    `<state>/operations/<operation>/<time>/` for one on none or on several — never one of its subjects
    named as if it were the only one; its start record names each (core.md § 6)."""
    return OperationAddress.at(plan.subjects[0] if len(plan.subjects) == 1 else plan.operation, now).folder()


def run_steps(
    plan: Plan,
    ctx: Context,
    observer: Observer,
    do: Callable[[Step, Path], tuple[str, Path | None]],
    *,
    keep_going: bool = False,
) -> tuple[Literal["done", "failed"], Path]:
    """Run the plan's steps in order, writing the event log (api.md § 3).

    ``do(step, where)`` performs one step — ``where`` is the operation
    directory, the home of its logs — and returns its outcome, one of
    ``eventlog.OUTCOMES``, and its log. The first step that is not done stops the run, unless
    ``keep_going``: for steps that do not depend on each other, every step runs
    and the run fails if any did. An exception is recorded as the step's
    failure and re-raised carrying the operation directory as ``femkit_log``.
    """
    where = operation_dir(plan, ctx.now())
    log = EventLog.of(where, ctx.now)
    log.append("operation-start", operation=plan.operation, request=plan.request, subjects=list(plan.subjects),
               basis=plan.basis, process=identify(os.getpid()).as_json())
    failed = False
    observer.operation_start(plan, where)
    for index, step in enumerate(plan.steps, 1):
        observer.step_start(step, index, len(plan.steps))
        log.append("step-start", step=step.id)
        try:
            outcome, step_log = do(step, where)
            if outcome not in OUTCOMES:
                raise ValueError(f"step {step.id}: {outcome!r} is no step outcome; they are {', '.join(OUTCOMES)}")
        except BaseException as exc:
            log.append("step-end", step=step.id, outcome="failed", log=None)
            log.append("operation-end", outcome="failed")
            observer.step_end(step, "failed", None)
            observer.operation_end(plan, "failed")
            exc.femkit_log = str(where)
            raise
        log.append("step-end", step=step.id, outcome=outcome, log=str(step_log) if step_log else None)
        observer.step_end(step, outcome, step_log)
        if outcome != "done":
            failed = True
            if not keep_going:
                break
    status = "failed" if failed else "done"
    log.append("operation-end", outcome=status)
    observer.operation_end(plan, status)
    return status, where


# ----------------------------------------------------------------- declaration

SURFACES = ("cli", "page")   # where an operation is offered, both by default (api.md § 2)
PAGE_ALONE = ("page",)       # the page alone: a request that is a text a person typed there
CLI_ALONE = ("cli",)         # the command line alone: what run from the page would stop or hold the server it
                             # talks to, or would read the shell it is typed in, which the page's server never sees

@dataclass(frozen=True)
class Operation:
    """A declared operation. Surfaces call ``run`` / ``plan`` / ``apply``. A changing operation
    whose plan rests on facts declares ``observe(req, ctx)``: core observes them before the
    plan is made, and again under the subjects' locks before any step runs (api.md § 3)."""

    verb: Verb
    result: type[Result]
    doc: str
    impl: Any  # a function (read-only) or an instance with plan/apply (changing)
    subject: Callable[[Any], list[str]] | Literal["plan"] | None = None  # "plan": the plan names them
    surfaces: tuple[str, ...] = SURFACES  # where it is offered (api.md § 2)

    @property
    def name(self) -> str:
        return self.verb.name

    @property
    def changes(self) -> bool:
        """Whether it is planned, shown and applied once the person agrees: its verb's effect is
        not `reads` — the one home of it (api.md § 2)."""
        return self.verb.effect != "reads"

    @property
    def request(self) -> type[Model]:
        return self.verb.request

    def request_from(self, data: dict, ctx: Context) -> Model:
        """The request from its values — the command line's words, the page's JSON — validated by
        the request model alone (api.md § 4.1); one that does not validate is refused as `refused`
        says it, and one that does as `paired` says its declared pairs: the one refusal of a bad
        request, on every surface, a field's choices named as ``ctx``'s definitions hold them
        (definitions.md § 2.2)."""
        try:
            req = self.request.model_validate(data)
        except ValidationError as exc:
            raise refused(self.verb, data, exc.errors(), ctx) from None
        paired(self.verb, req, data, ctx)
        return req

    def run(self, req: Model, ctx: Context) -> Result:
        assert not self.changes, f"{self.name} changes things: plan, then apply"
        return self.impl(req, ctx)

    @property
    def files(self) -> bool:
        """Whether its outcome is a file to take away (`FileOutcome`, api.md § 2.3)."""
        return isinstance(self.result, type) and issubclass(self.result, FileOutcome)

    def stream(self, outcome: FileOutcome) -> Iterator[bytes]:
        """The bytes of the file ``outcome`` is, made as they are read — its implementation's
        `stream(outcome, cut)` — for the surface to send where it alone says (api.md § 2.3): each
        source that grew since its plan, sent cut at its measured size, written into the
        operation's log as a `cut` record (core.md § 6)."""
        assert self.files, f"{self.name}'s outcome is no file"
        log = EventLog.of(Path(outcome.log)) if outcome.log else None

        def cut(source: Path, measured: int) -> None:
            if log is not None:
                log.append("cut", file=str(source), measured=measured)

        return self.impl.stream(outcome, cut)

    def sources(self, plan: Plan) -> tuple[Path, ...]:
        """The folders the file ``plan``'s outcome is made from — its implementation's
        `sources(plan)` — which the command line never writes it into (api.md §§ 2.3, 4.2)."""
        assert self.files, f"{self.name}'s outcome is no file"
        return tuple(Path(s) for s in self.impl.sources(plan))

    def plan(self, req: Model, ctx: Context) -> Plan:
        """The implementation's plan, with what the declaration knows written in: the
        operation's name, the request, the subjects it locks — and, for an operation whose plan
        foresees its outcome, `outcome(plan, ctx)`, the report that outcome would show (api.md § 3):
        built here, once, by the outcome's own report, from the outcome its apply answers with too."""
        assert self.changes, f"{self.name} is read-only: run it"
        observed = self.impl.observe(req, ctx) if hasattr(self.impl, "observe") else None
        plan = self.impl.plan(req, ctx)
        known = {"operation": self.name, "request": req.model_dump(mode="json")}
        if observed is not None:
            known["basis"] = observed
        if self.subject != "plan":
            known["subjects"] = tuple(self.subject(req)) if self.subject else ()
        plan = plan.model_copy(update=known)
        if hasattr(self.impl, "outcome"):
            plan = plan.model_copy(update={"report": self.impl.outcome(plan, ctx).report})
        return plan

    def apply(self, plan: Plan, ctx: Context, observer: Observer | None = None, *,
              upload: IO[bytes] | None = None) -> Outcome:
        """Hold every subject's lock — alone, or shared — refuse a plan whose facts changed since,
        then apply (core.md § 5, api.md § 3); the plan's findings carried into the outcome, here,
        once, for every operation — the apply's own after them, none twice — never copied by an
        apply (api.md § 4.4). For an operation whose request declares an upload, ``upload`` is the
        body the surface streams, handed to its apply beside the request (api.md § 2.3); for any
        other, none."""
        assert self.changes, f"{self.name} is read-only: run it"
        takes = upload_field(self.request) is not None
        if takes != (upload is not None):
            raise TypeError(f"{self.name}: " + ("its request declares an upload, and no stream was handed to it"
                                                if takes else "its request declares no upload, and a stream was "
                                                              "handed to it"))
        with ExitStack() as stack:
            for subject in plan.subjects:
                stack.enter_context(subject_lock(subject))
            for subject in plan.shared:
                stack.enter_context(subject_lock(subject, shared=True))
            if hasattr(self.impl, "observe"):
                req = self.request.model_validate(plan.request)
                differ = changed(plan.basis, self.impl.observe(req, ctx.fresh()))   # no read cached since the plan
                if differ:
                    raise PlanStale(say("{changed} changed since the plan was made; run the command again",
                                        changed=differ),
                                    (actions.command(self.verb, **req.model_dump(mode="json", exclude_defaults=True)),),
                                    code="basis-changed", subject=differ[0])
            recording = observer if isinstance(observer, _Recording) else _Recording(observer or SilentObserver(), ctx.now)
            outer, ctx._release = ctx._release, stack.close   # the apply may end the hold before it waits
            try:                                                 # (api.md § 3)
                outcome = (self.impl.apply(plan, ctx, recording, upload) if takes   # an apply inside another's
                           else self.impl.apply(plan, ctx, recording))             # records its steps once
            finally:
                ctx._release = outer
        return outcome.model_copy(update={"issues": [*plan.issues, *(i for i in outcome.issues if i not in plan.issues)]})


def changed(basis: Mapping[str, Any], now: Mapping[str, Any]) -> list[str]:
    """Each fact of a plan's basis that differs now, by its key, in the basis's order and then the new
    ones': one whose value differs, or that is there on one side alone (api.md § 3) — an operation's
    `observe` keying each by the file or folder it is about, where it has one."""
    gone = object()
    return [key for key in dict.fromkeys([*basis, *now]) if basis.get(key, gone) != now.get(key, gone)]


def refused(verb: Verb, data: dict, errors: list[dict], ctx: Context) -> UsageError:
    """A request ``verb``'s model refuses, as every surface says it (api.md § 4.1; core.md §§ 2, 9):
    each field as the person writes it (`commandline.spelt`) — missing, with its help, the names a
    declaration holds as ``ctx``'s definitions hold them; outside its
    closed list, with its choices; of the wrong kind, with what it should be and its help — and a key
    the request does not take, or a problem of the whole request, in the plain words a file's problem
    is said in (`schema.problems`), never pydantic's; and, as the next step, the request again with
    what was given right, each field to give again still to fill, and, for a closed list, one request
    for each of its choices — none for a problem of the whole request, which names no field to give
    again: its refusal says why alone (api.md § 4.1). Each problem its own sentence, one to a line
    (core.md § 12). A `UsageError`, its subject the operation: `field-missing` where every field it
    names is missing, `invalid-request` otherwise."""
    request = verb.request
    fields = request.model_fields
    by_key = {field.alias or name: name for name, field in fields.items()}

    def choices(name: str) -> list[str]:
        return closed(commandline.spelling(name, fields[name]).element)

    said: list[Sentence] = []
    wrong, missing = [], []
    for error in errors:
        name = by_key.get(error["loc"][0]) if error["loc"] else None
        if name is None:
            said += [p.reason for p in problems(request, data, [error])]
            continue
        field, typed, given = fields[name], commandline.spelt(name, fields[name]), text.show(error.get("input"))
        wrong.append(name)
        helped = Sentence.plain(described(field, ctx=ctx))      # femkit's own words, its choices set apart in them
        if error["type"] == "missing":
            missing.append(name)
            said.append(say("{field} is missing: {help}", field=typed, help=helped))
        elif choices(name):
            said.append(say("{field} is {given}, and it takes {choices}", field=typed.split()[0], given=given,
                            choices=one_of(choices(name))))
        elif error["type"] in WANTED:
            said.append(say("{field} is {given}, and it should be {wanted}: {help}", field=typed, given=given,
                            wanted=Sentence.plain(WANTED[error["type"]]), help=helped))
        else:
            said.append(say("{field} is {given}: {why}", field=typed, given=given, why=reason_of(error)))
    wrong = list(dict.fromkeys(wrong))
    right = _right(verb, data, wrong)
    choosing = next((n for n in wrong if choices(n)), None)
    fills = [actions.Fill(field=n, label=described(fields[n], ctx=ctx)) for n in wrong if n != choosing]
    again = [] if any(not error["loc"] for error in errors) else [
        actions.command(verb, fills=fills, **right, **({choosing: c} if choosing else {}))
        for c in (choices(choosing) if choosing else [None])]
    code = "field-missing" if len(missing) == len(errors) else "invalid-request"
    return UsageError(lines(said, "\n  "), tuple(again), code=code, subject=verb.name)


def paired(verb: Verb, req: Model, data: dict, ctx: Context) -> None:
    """The one check of what a request's fields declare of each other (core.md § 2), at its one
    door, `Operation.request_from`, once every field reads — so no request writes it, and its model
    stays below the command line's words: two fields given together where one `contradicts` the
    other, refused naming both (`commandline.contradicting`), with no next step, as the person keeps
    one; none given of fields of which it takes exactly one (`either`), refused naming each
    (`commandline.neither`), and the request offered again with each — a flag set, any other field
    to fill — the field's help, with its choices, its note (api.md § 4.1). A `UsageError`, its
    subject the operation: `options-contradict` for two that clash, `option-unchosen` for none given
    of a pair."""
    request = verb.request
    for name, other in contradictions(request):
        if given(req, name) and given(req, other):
            raise UsageError(commandline.contradicting(request, name, other), (), code="options-contradict",
                             subject=verb.name)
    for fields in either(request):
        if not any(given(req, name) for name in fields):
            right = _right(verb, data, ())

            def each(name: str) -> actions.Action:
                field = request.model_fields[name]
                flag, help_ = commandline.spelling(name, field).kind == "flag", described(field, ctx=ctx)
                return actions.command(verb, note=help_, **right, **({name: True} if flag else {}),
                                       fills=[] if flag else [actions.Fill(field=name, label=help_)])

            raise UsageError(commandline.neither(request, fields), tuple(each(name) for name in fields),
                             code="option-unchosen", subject=verb.name)


def _right(verb: Verb, data: dict, wrong: Iterable[str]) -> dict:
    """What a refused request gave right, to give again in its next steps: each field given, by its
    name, none of ``wrong`` — given as `schema.given` says, a value other than its default, a
    default made by its factory too."""
    fields = verb.request.model_fields
    by_key = {field.alias or name: name for name, field in fields.items()}
    return {by_key[k]: v for k, v in data.items() if k in by_key and by_key[k] not in wrong
            and v != fields[by_key[k]].get_default(call_default_factory=True)}


def operation(
    verb: Verb,
    *,
    result: type[Result],
    subject: Callable[[Any], list[str]] | Literal["plan"] | None = None,
    surfaces: tuple[str, ...] = SURFACES,
) -> Callable[[Any], Operation]:
    """Declare an operation (api.md § 2): decorate a function, or a class with plan/apply. Its
    name and request model are its `Verb`'s, declared beside the request; whether it changes
    anything is its verb's effect — one that only reads is one function, any other a class planned
    and applied."""
    name, request = verb.name, verb.request
    changes = verb.effect != "reads"

    def declare(target: Any) -> Operation:
        doc = " ".join((target.__doc__ or "").split())
        if not doc:
            raise TypeError(f"{name}: an operation's docstring is its help; write one")
        if not isinstance(inspect.getattr_static(result, "report"), property):
            raise TypeError(f"{name}: {result.__name__}'s report is no property: a result's report is a field of its "
                            "schema, computed from its fields (web.md § 7.7)")
        if result.report is Result.report:
            raise TypeError(f"{name}: {result.__name__} builds no report; a result is read on a terminal too")
        if result.text is not Result.text:
            raise TypeError(f"{name}: {result.__name__} writes a text of its own; a result's text is its report's")
        flags = [n for n, f in request.model_fields.items()
                 if commandline.spelling(n, f).kind == "flag" and (f.is_required() or f.default is not False)]
        if flags:   # a flag only says yes: a field it cannot set back is one the command line cannot write
            raise TypeError(f"{name}: a bool field is a flag and defaults to False (api.md § 4.1): {', '.join(flags)}")
        if changes:
            if not isinstance(target, type) or not all(hasattr(target, m) for m in ("plan", "apply")):
                raise TypeError(f"{name}: its verb {verb.effect}, so it is a class with plan and apply")
            if issubclass(result, FileOutcome) and not hasattr(target, "stream"):
                raise TypeError(f"{name}: its outcome is a file, so it declares stream(outcome), its bytes "
                                "(api.md § 2.3)")
            impl = target()
            impl.verb = verb                # its request model, for reading a plan's request back
        else:
            if isinstance(target, type):
                raise TypeError(f"{name}: its verb only reads, so it is one function, run at once")
            if subject is not None:
                raise TypeError(f"{name}: a read-only operation takes no lock")
            impl = target
        if tuple(surfaces) not in (SURFACES, PAGE_ALONE, CLI_ALONE):   # the three forms api.md § 2 names
            raise TypeError(f"{name}: an operation is offered on both surfaces, on the page alone or on the command "
                            f"line alone; not {surfaces!r}")
        return Operation(verb, result, doc, impl, subject, tuple(surfaces))

    return declare
