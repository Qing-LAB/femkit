"""Calculation folders and launch folders (jobs.md §§ 1, 3, 5.5): the one writer of one, what
`job prepare` leaves in it, a launch folder's records, and a folder's state by the rules
`femkit/data/states/calculation.toml` declares.

femkit writes a folder through `write` alone — the request, its inputs and a stage's record —
a launch folder's `maker.json` from the action its maker names — before its first prepare, and,
where a maker planned the folder's prepare in memory, the files that prepare writes, with them,
whole (jobs.md § 3); its maker writes its request again, its resources alone, through `restate`;
nothing else writes into it but `job prepare`, `job launch`, a run's script and a run's records
(jobs.md § 1.1). A request's text is `request_text`'s, whoever writes it, so a prepare planned in
memory records the SHA-256 of the very text written. A stage's record in its folder is found and
read through `record_file` and `read_record` — the jobs domain alone forms a path inside a
calculation folder (framework.md § 1, rule 2).
"""

from __future__ import annotations

import datetime
import os
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Iterator, Literal, Mapping

from pydantic import Field

from femkit.core import persist, states, view
from femkit.core.errors import Refusal, UsageError
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import DefinitionError, Model, validate
from femkit.core.sentence import Sentence, say
from femkit.definitions import catalogue
from femkit.jobs import addresses, layout, makers, record, runs
from femkit.jobs.request import JobRequest, Resources, context
from femkit.jobs.runs import RunJob


# ------------------------------------------------------------------ what a folder holds

#: A copy's roles: the fields of a request whose words may name a program of femkit's, in the order
#: the case's line says them (jobs.md § 3, step 7; workflow.md § 7) — the command first, whose
#: serial the line says bare.
COMMAND = "command"
PROGRAM_ROLES = (COMMAND, "before", "check")


class Copied(Model):
    """One file of femkit's code a prepare copied into the folder, as `programs.toml` carried it then
    (jobs.md § 3, step 7): its path there, its serial and date, and, for a program the request's
    command, `before` or check names, that role."""

    path: str = Field(description="its path in `programs.toml`")
    serial: int = Field(ge=1, description="its serial number, which only goes up")
    date: datetime.date = Field(description="the date its serial was raised")
    role: Literal[PROGRAM_ROLES] | None = Field(default=None, description="for a program the request's command, `before` or "
                                        "check names, which: `command`, `before` or `check`; none for a module or "
                                        "the monitor")


class Prepared(Model):
    """`prepared.json`, written last by `job prepare` (jobs.md § 3, step 7): the one record of what a
    folder holds of femkit's, and, in a run's copy, of what the run ran."""

    target: str = Field(description="the machine record it was prepared for, by name")
    request: str = Field(description="the SHA-256 of job.toml as prepared: a launch refuses one changed since")
    environment: str | None = Field(default=None, description="the environment its run enters; none for a job's "
                                                              "folder")
    resources: Resources = Field(description="the resources resolved")
    files: dict[str, str] = Field(description="each script, program, module and the monitor it wrote, and "
                                              "machine.toml, with its SHA-256: a launch refuses any changed since")
    copied: dict[str, Copied] = Field(description="each file of femkit's code it copied, by its name in the folder, "
                                                  "with its path, serial and date in `programs.toml` and its role: "
                                                  "what a launch copies into each run")
    launch: str | None = Field(default=None, description="for a job's stage, the job's folder it is prepared with, by "
                                                         "its path from here")


class MakerAction(Model):
    """`maker.json`, a launch folder's maker's file: the action that writes it again, which `job
    status` offers for one whose members changed since it was prepared, knowing nothing of what
    wrote it (jobs.md § 1.2)."""

    action: view.Action = Field(description="the command that writes the job's folder again")


class Listed(Model):
    """A launch record's member or part: its folder, and the runs launched of it."""

    folder: str = Field(description="the stage's folder, by its path from the job's folder")
    runs: list[str] = Field(default_factory=list, description="each run launched of it, by its path from the job's "
                                                              "folder; none until the job reaches it")


class LaunchRecord(Model):
    """`launch.json`, a launch folder's launch record, written by `job launch` (jobs.md § 5.1): when
    it went, the job, its members or parts in order, and each one's runs once launched."""

    time: str = Field(description="when it went")
    identity: str = Field(description="the machine it was launched from")
    job: RunJob = Field(description="the job's process")
    listed: list[Listed] = Field(description="its stages, in order")


def request_text(ctx: Context, request: JobRequest) -> str:
    """The text of ``request`` as its folder holds it, `job.toml`: checked by the request's schema,
    its names held to the catalogue's (jobs.md § 2) — the one text, whoever writes it, so a prepare
    planned in memory records its SHA-256 before it is written (jobs.md § 3)."""
    named = layout.read_once(ctx)
    req = validate(JobRequest, request.model_dump(mode="json", exclude_defaults=True), named.name("request"),
                   context(layout.reserved(ctx)))
    return persist.toml_text(req.model_dump(mode="json", exclude_defaults=True))


def write(ctx: Context, folder: Path, request: JobRequest, files: Mapping[str, bytes],
          prepared: Mapping[str, bytes] | None = None, maker: view.Action | None = None) -> Path:
    """The one writer of a calculation or launch folder (jobs.md § 1.1): a new folder at ``folder``,
    written whole — its request, its inputs and a stage's record, each by its path from the folder
    with its bytes; given ``maker``, the action that writes it again, as its `maker.json`, which the
    catalogue names — and, given ``prepared``, the files its prepare planned in memory writes, by
    their names, with them (jobs.md § 3: "the folder and its prepared files are then written
    together"). An input the request lists that ``files`` does not hold, or a file of ``files``
    taking a name a folder or a run holds of femkit's own, is a defect of the maker; so is a folder
    there already. A stage's record, named as the workflow declares it — `stage.json` — is written
    as any other."""
    named = layout.read_once(ctx)
    text = request_text(ctx, request)
    held = {Path(p).parts[0] for p in files}
    missing = [i for i in request.inputs if i not in files and Path(i).parts[0] not in held]
    if missing:
        raise ValueError(f"{folder}: the request lists {', '.join(missing)}, which no file given is")
    taken = sorted(p for p in files if Path(p).parts[0] in layout.reserved(ctx))
    if taken:
        raise ValueError(f"{folder}: {', '.join(taken)} take a name of femkit's own")
    again = {named.name("maker_action"): persist.json_text(
        MakerAction(action=maker).model_dump(mode="json")).encode("utf-8")} if maker is not None else {}
    return persist.write_folder(folder, {named.name("request"): text.encode("utf-8"), **files, **again,
                                         **(prepared or {})})


def restated(ctx: Context, folder: Path, resources: Resources) -> JobRequest:
    """The request of the existing folder ``folder`` stated again, its resources alone ``resources``,
    as `restate` writes it (jobs.md § 1.1) — what a maker plans a prepare in memory with."""
    named = layout.read_once(ctx)
    held = runs.request_of(ctx, folder).model_dump(mode="json", exclude_defaults=True)
    return validate(JobRequest, {**held, "resources": resources.model_dump(mode="json", exclude_defaults=True)},
                    named.name("request"), context(layout.reserved(ctx)))


def restated_job(ctx: Context, launch: Path, job: Resources, member: Resources) -> dict[Path, JobRequest]:
    """A job not launched yet, stated again whole (jobs.md §§ 1.1, 1.2): where a launch folder of
    ``launch``'s tree states other resources than ``job`` — each launch folder's request stated
    again with ``job``, and each member's or part's that runs a command, a calculation folder, with
    ``member``, what runs inside the job — each one that states other resources than its own, by its
    folder, as `restate` writes it; none where every launch folder of the tree states ``job``."""
    held = {f: runs.request_of(ctx, f) for f in tree(ctx, launch)}
    if all(r.resources == job for r in held.values() if r.walk):
        return {}
    return {f: restated(ctx, f, job if r.walk else member) for f, r in held.items()
            if r.resources != (job if r.walk else member)}


def restate(ctx: Context, folder: Path, resources: Resources) -> Path:
    """The maker writes the request of the existing folder ``folder`` again, its resources alone
    ``resources`` (jobs.md § 1.1): how a folder runs may change, never what it runs, so it then
    reads `stale`, and is prepared again (§ 3). Refused in a state that allows no prepare, which a
    request stated again needs — a job holds the folder, or a run of it goes — in the state's own
    words, as a prepare there is, with what the state allows (§ 5.5; core.md § 7)."""
    m = machine(ctx)
    f, state = observe(ctx, folder)
    m.require(state, PREPARE, f, str(folder))
    named = layout.read_once(ctx)
    return persist.atomic_write_text(folder / named.name("request"),
                                     request_text(ctx, restated(ctx, folder, resources)))


def prepared(ctx: Context, folder: Path) -> persist.Read:
    """``folder``'s `prepared.json`, or a run's copy of it (jobs.md § 3, step 7): there or not, and,
    where it does not read, why."""
    return persist.read_record(folder / layout.read_once(ctx).name("prepared"), Prepared)


def made_with(ctx: Context, f: "FolderFacts") -> Prepared | None:
    """What a folder's outputs were made with, or will be (jobs.md § 3; workflow.md § 7): the copy of
    `prepared.json` its newest run holds where that run finished — a folder prepared again since
    changes nothing of what its outputs were made with — its own otherwise, what its next run
    takes; none where that does not read."""
    finished = f.newest is not None and f.newest.state is runs.machine(ctx).states.finished
    held = prepared(ctx, f.newest.run) if finished else f.prepared
    return held.value if held.reads else None


def copies(ctx: Context, inputs: list[str], held: Prepared | None) -> list[str]:
    """What `job launch` copies from a calculation folder into each run, by their names there: each
    file the catalogue marks `copied` (jobs.md § 1.1) — its stand-in for the request's inputs being
    ``inputs``, and its stand-in for femkit's programs each file of femkit's code `prepared.json`,
    ``held``, records."""
    names = layout.read_once(ctx)
    named = {"inputs": inputs, "programs": list(held.copied) if held is not None else []}
    return [name for role in names.copied() for name in named.get(role, [names.name(role)])]


def own_files(ctx: Context, run: Path) -> list[str]:
    """The files a run left (jobs.md § 5.1): everything in it but what its launch copied in
    (`copies`), as its own copies of the request and of `prepared.json` say."""
    try:
        inputs = runs.request_of(ctx, run).inputs
    except DefinitionError:
        inputs = []
    held = prepared(ctx, run)
    copied = set(copies(ctx, inputs, held.value if held.reads else None))
    if not run.is_dir():
        return []
    return sorted(p.relative_to(run).as_posix() for p in run.rglob("*")
                  if p.is_file() and p.relative_to(run).parts[0] not in copied)


def record_file(folder: Path, name: str) -> Path:
    """Where a stage's record, the file ``name`` beside the request, lies in ``folder`` — `stage.json`,
    as the workflow declares it (jobs.md § 1.1)."""
    return folder / name


def read_record(folder: Path, name: str, model: type[Model]) -> persist.Read:
    """A stage's record, the file ``name`` of ``folder``, read by ``model``: there or not, and why it
    does not read (jobs.md § 1.1)."""
    return persist.read_record(record_file(folder, name), model)


def launch_record(ctx: Context, folder: Path) -> persist.Read:
    return persist.read_record(folder / layout.read_once(ctx).name("launch_record"), LaunchRecord)


def placed(ctx: Context, folder: Path, action: view.Action) -> view.Action:
    """The action a launch folder's `maker.json` holds, without its project, with the values the
    folder's own place gives it — its project, where the folder lies in one, as femkit's start
    handed the jobs domain what says it (`makers.place`; jobs.md § 1.1), the jobs domain naming no
    project — each its request takes and does not hold already: a project renamed, removed and
    restored, or a demo replaced, keeps its jobs' next steps."""
    where = makers.place()
    if action.call is None or where is None:
        return action
    verb = view.verb(action.call.operation)
    given = {k: v for k, v in where.values(ctx, Path(folder)).items()
             if verb is not None and k in verb.request.model_fields and k not in action.call.request}
    if not given:
        return action
    return view.command(verb, note=action.note, fills=action.fills, **{**action.call.request, **given})


@dataclass(frozen=True)
class Again:
    """What writes a launch folder again, as its `maker.json` names it (jobs.md § 1.2): the action
    offered — none where it names none or does not read — and, where it names an operation femkit
    does not have, that operation, `unknown`: never offered, and no other in its place."""

    action: view.Action | None
    unknown: str | None = None


def maker(ctx: Context, folder: Path) -> Again:
    """What writes a launch folder again, as its `maker.json` names it (`Again`): the action, with
    what the folder's own place gives it — its project (`placed`) — none where it names none or it
    does not read; one naming an operation femkit does not have never offered, but named as
    `unknown`."""
    held = persist.read_record(folder / layout.read_once(ctx).name("maker_action"), MakerAction)
    if not held.reads:
        return Again(None)
    action = held.value.action
    if action.call is not None and view.verb(action.call.operation) is None:
        return Again(None, unknown=action.call.operation)
    return Again(placed(ctx, folder, action))


def after(ctx: Context, folder: Path) -> tuple[list[view.Action], list[Issue]]:
    """A launch folder's next steps at its job's end (jobs.md § 1.1): those its maker gives now —
    the maker of the operation its `maker.json` names, as femkit's start handed it (`makers`) —
    and, where the maker refuses, that refusal as a warning, its code, subject and steps kept; none
    where `maker.json` names no operation with a maker, or does not read — `job status` says so
    (`maker-unknown`)."""
    action = maker(ctx, folder).action
    m = makers.steps_of(action.call.operation) if action is not None and action.call is not None else None
    if m is None:
        return [], []
    try:
        return m.steps(ctx, action), []
    except Refusal as exc:
        return [], [Issue.of(exc, "warning", say("the next steps after the job of {folder} are unknown for now: {why}",
                                                  folder=folder, why=exc.sentence))]


def at(folder: Path, relative: str) -> Path:
    """Another folder, by its path from ``folder``, as a request names it."""
    return Path(os.path.normpath(Path(folder) / relative))


def from_here(folder: Path, other: Path) -> str:
    """``other``'s path from ``folder``, as a record or a request writes it."""
    return os.path.relpath(other, folder)


def differs(ctx: Context, folder: Path, p: Prepared) -> str | None:
    """The first file `prepared.json` records whose SHA-256 is not what it recorded — its request
    first — by its name; None when none differs (jobs.md § 3, step 7)."""
    recorded = {layout.read_once(ctx).name("request"): p.request, **p.files}
    return next((name for name, sha in recorded.items() if persist.sha256(folder / name) != sha), None)


# ------------------------------------------------------------------ a folder's state (jobs.md § 5.5)

#: The action of a state that allows the folder prepared: where a request may be stated again too.
PREPARE = "prepare"
#: The action of a state that allows the folder launched (jobs.md § 5).
LAUNCH = "launch"


@dataclass
class FolderFacts:
    """What is observed of one calculation or launch folder."""

    folder: Path
    prepared: persist.Read                          # prepared.json
    differs: str | None                     # the first file it records that differs
    holding: addresses.Holding | None       # a job still going that holds it
    launched: bool                          # a launch folder's launch.json is there
    apart: Path | None                      # a member or part it names — or one of theirs — prepared apart
    launch: Path | None                     # the launch folder that holds it, not launched yet
    newest: runs.RunSeen | None                # its newest run, observed
    all_finished: bool = False              # a launch folder: each member or part it names finished
    waits_on: Path | None = None            # a launch folder not launched yet none of whose members has its
                                            # inputs finished: the folder the first such input is made in
    left_waiting: Path | None = None        # a launch folder launched one of whose folders not finished waits on
                                            # an input not finished: the folder the first such input is made in

    def newest_is(self, state: str) -> bool:
        return self.newest is not None and self.newest.state.value == state


BINDING = states.Binding("calculation", {
    "prepared": lambda f: f.prepared.reads,
    "stale": lambda f: f.differs is not None,
    "held": lambda f: f.holding is not None,
    "launched": lambda f: f.launched,
    "regrouped": lambda f: f.apart is not None,
    "in_launch": lambda f: f.launch is not None,
    "no_run": lambda f: f.newest is None,
    "all_finished": lambda f: f.all_finished,
    "none_ready": lambda f: f.waits_on is not None,
    **{f"newest_{s}": (lambda s: lambda f: f.newest_is(s))(s)
       for s in ("pending", "queued", "running", "finished", "failed", "unreadable")},
}, values={"dir": lambda f: str(f.folder),                                  # by its full path (jobs.md § 1)
           "job": lambda f: f.holding.address.id if f.holding else None,    # what `job cancel` names
           "launch": lambda f: str(f.launch) if f.launch else None,         # the launch folder that holds it
           # what its refusals say (`[refuses]`): the file changed since it was prepared, by its name and
           # its full path; the job that holds it, and why; its newest run, its name, its words and
           # its launch record
           "changed": lambda f: f.differs,
           "changed_file": lambda f: str(f.folder / f.differs) if f.differs else None,
           "holding": lambda f: f.holding.why if f.holding else None,
           "run": lambda f: str(f.newest.run) if f.newest else None,
           "run_name": lambda f: f.newest.run.name if f.newest else None,
           "run_words": lambda f: Sentence.plain(f.newest.words) if f.newest else None,   # its records' words
           "run_record": lambda f: str(f.newest.run / f.newest.facts.files.name("launched")) if f.newest else None},
   reads=frozenset({"unprepared", "stale", "held", "done", "launched", "regrouped", "unready", "in_launch",
                    "prepared", "pending", "queued", "running", "finished", "failed", "unreadable"}),
   acts=frozenset({PREPARE, LAUNCH}), drawn=True)     # what `job prepare`, `restate` and `job launch` ask


def machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/calculation.toml` declares, bound to these facts (jobs.md § 5.5)."""
    return catalogue.machine(ctx, BINDING)


def request(ctx: Context, folder: Path, named: str, given: Mapping[Path, JobRequest] = {}) -> JobRequest:
    """The folder's request: the one given in memory, by the folder's full path, else its `job.toml`
    (jobs.md § 3, step 1); refused, `no-request`, for a folder that holds none, and as its file is
    where it does not load."""
    if folder in given:
        return given[folder]
    name = layout.read_once(ctx).name("request")
    if not (folder / name).is_file():
        raise UsageError(say("{folder} holds no {name}: it is not a stage's or a job's folder", folder=named, name=name),
                         code="no-request", subject=named)
    return runs.request_of(ctx, folder)


def listed(ctx: Context, folder: Path) -> list[Path]:
    """Each member or part a launch folder's request names, by its full path; none for a calculation
    folder, or one whose request does not read."""
    try:
        return [at(folder, name) for name in runs.request_of(ctx, folder).listed]
    except DefinitionError:
        return []


@dataclass(frozen=True)
class Visit:
    """One folder of a launch folder's tree (`walk`): its full path; the launch folder that names it,
    and the name that one's request lists it by — none for the first; how deep it lies, the first
    at 0; and its request — the one given in memory, else its `job.toml` — none where it has none that
    reads, whose reader says why (`request`)."""

    folder: Path
    above: Path | None
    listed: str | None
    depth: int
    request: JobRequest | None


def walk(ctx: Context, folder: Path, given: Mapping[Path, JobRequest] = {}) -> Iterator[Visit]:
    """A launch folder's tree (jobs.md § 1.2), the one walk of it, its requests given in memory, by
    their folders' full paths, or read from disk: the folder first, then each member or part it
    names and each of theirs, down every level, in order. A calculation folder, or one whose request
    does not read, is a tree of itself alone."""
    def read(here: Path) -> JobRequest | None:
        try:
            return request(ctx, here, str(here), given)
        except (UsageError, DefinitionError):
            return None

    def below(here: Path, held: JobRequest | None, depth: int) -> Iterator[Visit]:
        for name in held.listed if held is not None else ():
            member = at(here, name)
            mine = read(member)
            yield Visit(member, here, name, depth, mine)
            yield from below(member, mine, depth + 1)

    top = at(folder, ".")
    held = read(top)
    yield Visit(top, None, None, 0, held)
    yield from below(top, held, 1)


def tree(ctx: Context, folder: Path) -> list[Path]:
    """Every folder of ``folder``'s tree (`walk`), the folder first."""
    return [v.folder for v in walk(ctx, folder)]


def apart(ctx: Context, folder: Path) -> Path | None:
    """The first member or part the launch folder ``folder`` names — or one of theirs, down its
    parts (`walk`) — that is not prepared with the launch folder naming it: prepared apart since,
    taken out, or not there (jobs.md § 5.5, `regrouped`); None for a launch folder whole — every
    member and part it names, and each of theirs, still prepared with it — or a calculation
    folder."""
    for v in walk(ctx, folder):
        p = prepared(ctx, v.folder) if v.above is not None else None
        if p is not None and not (p.reads and p.value.launch and at(v.folder, p.value.launch) == v.above):
            return v.folder
    return None


def holder(ctx: Context, folder: Path, p: persist.Read) -> Path | None:
    """The launch folder that holds ``folder`` while it is not launched (jobs.md §§ 1.2, 5.5): the one
    its prepared.json ``p`` names — or, for a part of a sequence, the sequence that one is prepared
    with — by its full path; None for a folder prepared apart, once that launch folder went, or
    where any launch folder of that chain is not there, does not name the folder below it, or is not
    whole — a prep cut short before it wrote it, the sequence missing while its batch is there, a
    member taken out since — so the folder is in no job, and placed again."""
    record_name = layout.read_once(ctx).name("launch_record")
    below = at(folder, ".")
    held = at(below, p.value.launch) if p.reads and p.value.launch else None
    while held is not None:
        if not held.is_dir() or (held / record_name).exists() or below not in listed(ctx, held) \
                or apart(ctx, held) is not None:
            return None
        above = prepared(ctx, held)
        if not (above.reads and above.value.launch):
            return held
        below, held = held, at(held, above.value.launch)
    return None


def top(ctx: Context, folder: Path) -> Path:
    """The launch folder of the job ``folder`` goes in — the one its prepared.json names, and on up
    each launch folder that one is prepared with — or ``folder`` itself, prepared apart."""
    here, seen = at(folder, "."), set()
    while here not in seen:
        seen.add(here)
        p = prepared(ctx, here)
        if not (p.reads and p.value.launch):
            break
        here = at(here, p.value.launch)
    return here


def all_finished(ctx: Context, folder: Path) -> bool:
    """Whether each member or part the launch folder ``folder`` names finished (jobs.md § 5.5,
    `done`): a calculation folder its newest run, a launch folder every one of its own."""
    m, found = machine(ctx), listed(ctx, folder)
    return bool(found) and all(observe(ctx, member)[1] in (m.states.finished, m.states.done) for member in found)


def unfinished_input(ctx: Context, folder: Path, job: set[Path]) -> Path | None:
    """The folder the first input of the calculation folder ``folder`` is made in that it shares
    from outside its job — ``job``, every folder of it — whose newest run has not finished (jobs.md
    § 5.5, readiness), a share taking from others' runs by the first folder whose run leads to it; none
    where every such input finished."""
    try:
        req = runs.request_of(ctx, folder)
    except DefinitionError:
        return None
    finished = runs.machine(ctx).states.finished
    for share in req.shares:
        made = at(folder, (share.takes_from or [share.folder])[0])
        if made in job:
            continue
        newest = runs.newest(ctx, made)
        if newest is None or newest.state is not finished:
            return made
    return None


def waits_on(ctx: Context, folder: Path) -> Path | None:
    """For a launch folder none of whose members — of a sequence, none of its first part's — has
    every input it shares from outside its job finished, the folder the first such input is made in
    (jobs.md § 5.5, `unready`); none where one member has, or for a calculation folder."""
    try:
        req = runs.request_of(ctx, folder)
    except DefinitionError:
        return None
    if req.walk is None:
        return None
    members = [at(folder, name) for name in req.listed]
    if req.sequence is not None:
        members = (listed(ctx, members[0]) or members[:1]) if members else []
    job = set(tree(ctx, top(ctx, folder)))
    waited = [unfinished_input(ctx, member, job) for member in members]
    return waited[0] if waited and all(w is not None for w in waited) else None


def left_waiting(ctx: Context, folder: Path) -> Path | None:
    """For a launch folder launched, the folder the first input is made in that one of its
    calculation folders — at any level — whose newest run has not finished shares from outside its
    job, that input's newest run not finished either: launched again, the launch folder leaves that
    one out (jobs.md §§ 1.2, 5.5, `launched`); none where none waits so."""
    finished = runs.machine(ctx).states.finished
    job = set(tree(ctx, top(ctx, folder)))
    for v in walk(ctx, folder):
        if v.request is None or v.request.walk is not None:
            continue
        newest = runs.newest(ctx, v.folder)
        made = unfinished_input(ctx, v.folder, job) if newest is None or newest.state is not finished else None
        if made is not None:
            return made
    return None


def going(ctx: Context, folder: Path) -> bool:
    """Whether a job still going holds or runs ``folder`` or a folder of its tree (`walk`): one of
    them held, or its newest run queued or running (jobs.md § 5.5) — what a launch folder's job
    being over is told by."""
    m = machine(ctx)
    return any(observe(ctx, v.folder)[1] in (m.states.held, m.states.queued, m.states.running)
               for v in walk(ctx, folder))


def facts(ctx: Context, folder: Path) -> FolderFacts:
    p = prepared(ctx, folder)
    launched = (folder / layout.read_once(ctx).name("launch_record")).exists()
    waited = waits_on(ctx, folder) if p.reads and not launched else None
    done = launched and all_finished(ctx, folder)
    return FolderFacts(folder=folder, prepared=p, differs=differs(ctx, folder, p.value) if p.reads else None,
                       holding=addresses.holding(ctx, folder, record.host_identity()), launched=launched,
                       apart=apart(ctx, folder) if p.reads else None,
                       launch=holder(ctx, folder, p), newest=runs.newest(ctx, folder), all_finished=done,
                       waits_on=waited, left_waiting=left_waiting(ctx, folder) if launched and not done else None)


def observe(ctx: Context, folder: Path) -> tuple[FolderFacts, Enum]:
    """A folder's facts and its state, by the machine's rules."""
    f = facts(ctx, folder)
    return f, machine(ctx).observe(f)


def next_steps(ctx: Context, state: Enum, f: FolderFacts) -> tuple[view.Action, ...]:
    """What a folder's state allows (jobs.md § 5.5): its table's next steps — and, where a row of the
    state says its operation is its subject's (`subject`, core.md § 7), a launch folder whose members
    changed, beside them the action its `maker.json` names, which writes it again, offered without
    knowing what wrote it (§ 1.2); for a launch folder launched one of whose folders it would leave
    out launched again, waiting on an input not finished, that input's folder's next steps in place
    of its own (row 5) — a state's next steps its own or another subject's, never both (core.md
    § 7)."""
    m = machine(ctx)
    if state is m.states.launched and f.left_waiting is not None:
        wf, ws = observe(ctx, f.left_waiting)
        return next_steps(ctx, ws, wf)
    allowed = m.allowed(state).values()
    again = maker(ctx, f.folder).action if any(a.subject for a in allowed) else None
    return tuple({s.command: s for s in [*m.next(state, f), again] if s is not None}.values())


def launch_step(ctx: Context, state: Enum, f: FolderFacts) -> view.Action | None:
    """The launch a folder's state allows, as its table gives it (jobs.md § 5.5): the one step a
    maker offers for a job it holds the stages of, ready (workflow.md § 7); none where its state
    allows no launch."""
    action = machine(ctx).allowed(state).get(LAUNCH)
    return action.next(f) if action is not None else None


def unreadable(ctx: Context, f: FolderFacts) -> Path | None:
    """The record a folder's state reads `unreadable` by (jobs.md § 5.5): its newest run's launch
    record; none for a folder with no run."""
    return f.newest.run / layout.read_once(ctx).name("launched") if f.newest is not None else None
