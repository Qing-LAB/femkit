"""A change's impact (workflow.md § 10), the design layer's part of it: what saving one file's new
text would do to the person's files, their cases and their stages, shown before it writes. The door
builds the project as it would be from the project as it is, opened once in the invocation — that one
file's text in place of the file's, in memory, no file read again (`door.with_texts`; `sides`) — and
these comparisons run, each its owner's, each reading only what its owner declares:

- **the file** — the door, through the part's schema: whether the new text loads, and where not
  each problem at its key, as opening it says (projects.md § 6);
- **the project's findings** — the one check `project check` runs (models.md § 11.2), on both: each
  finding new, told by its code, file and key, as it is — its severity, its next steps — a broken
  promise among them, a group the contract no longer promises that a part names; each resolved,
  `resolved`; and, where what a study's kept computed values rest on changes — the `[definitions]`
  table, `definitions.py` — the computed definitions the next `study prep` computes again,
  `computed-again` (models.md § 3) (`findings`);
- **each study's cases** — the rule `study prep` makes them by (models.md § 5.3): those no longer
  made, `cases-no-longer-made`, and the new, `cases-new`; cases `study prep` can no longer make,
  `cases-not-made`; cases waiting on computed values not kept for them, `cases-wait`
  (`study_cases`);
- **each study's workflow** — the graph on both (§ 3), for one engine, with no machine: each stage
  made anew, with the stage it replaces, where one, paired by its kind, its engine and a case point
  they share, never by where it runs; each no longer the study's that none replaces; and the
  study's error that makes them impossible, its mesh's input written by no stage (§ 2.2); or, where
  the stages cannot form on either side, why, by the one reason deriving gives (`compared`).

It runs no tool — no script, mesher or solver, and no function of `definitions.py`: both sides check
the project as `project check` does without computing them. It reads no run. What a run folder
holds — which engines a study has stages of, whether a stage's newest run finished, a finished
geometry's `groups.json`, a job still going — is the run layer's: `project save`, a command that
reads both layers, lies in the run layer (`jobs/study.py`), calls these comparisons and says each
line with the run facts it reads (framework.md § 7.1).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from femkit.core import actions, states
from femkit.core.errors import Refusal
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.sentence import Sentence, count, say
from femkit.models import cases, definitions, study
from femkit.models.check import kept, seen
from femkit.projects import checking, door, state
from femkit.projects.addresses import Address
from femkit.projects.door import Opened, ProjectPart, file, finding, line_of, with_texts
from femkit.workflow import graph
from femkit.workflow.requests import CASE_LIST

#: Each line's code, by the comparison that says it (workflow.md § 10); a new finding keeps its own.
RESOLVED, COMPUTED_AGAIN = "resolved", "computed-again"
CASES_NOT_MADE, CASES_GONE, CASES_NEW, CASES_WAIT = "cases-not-made", "cases-no-longer-made", "cases-new", "cases-wait"


@dataclass
class Side:
    """The project as it is, or as it would be with the new text: opened, its check frame — its
    computed definitions not computed (§ 10, "Quick") — every finding of the one check, and each
    study's cases, made once."""

    opened: Opened
    c: checking.Checking
    found: list[Issue]
    made: dict[str, tuple[list[cases.MadeCase], int] | Refusal] = field(default_factory=dict)
    parts: dict[str, states.Seen] | None = None

    @classmethod
    def of(cls, ctx: Context, opened: Opened) -> "Side":
        c = checking.Checking.of(opened, ctx, definitions.defined(opened, ctx, compute=False))
        return cls(opened, c, checking.findings(c))

    def studies(self) -> dict[str, ProjectPart]:
        """Each study, by its name."""
        kind = self.opened.layout.kind_of(study.KEY)
        return {p.address.name: p for p in self.opened.parts.values() if p.address.kind == kind}

    def cases(self, ctx: Context, study_part: ProjectPart) -> tuple[list[cases.MadeCase], int] | Refusal:
        """The cases ``study_part`` makes, and how many of its points wait for computed values `study prep`
        has not kept for them — or why it makes none (models.md § 5.3)."""
        name = study_part.address.name
        if name not in self.made:
            try:
                made, waits = cases.makes(ctx, self.c, study_part, self.found, kept(ctx, self.opened, name))
                self.made[name] = (made, len(waits))
            except Refusal as exc:
                self.made[name] = exc
        return self.made[name]

    def prep(self, ctx: Context, study_part: ProjectPart) -> tuple[actions.Action, ...]:
        """The study's next steps on this side, its own row of its state's table (projects.md § 8):
        its prep, asking the engine of those that can solve it, whatever error stands elsewhere in
        the project — the next step of a line that waits for prep (workflow.md §§ 7, 10)."""
        if self.parts is None:
            self.parts = seen(ctx, self.opened, self.c, self.found, filtered=False)
        study_seen = self.parts.get(str(study_part.address))
        return study_seen.next if study_seen is not None else ()

    def check(self, ctx: Context) -> list[actions.Action]:
        """The project's check, as its folder's state allows it (projects.md § 8): the next step of a
        line the project's own check settles."""
        project = self.opened.project
        return state.checking(ctx, project.root, self.opened.layout, project, self.opened)


def sides(ctx: Context, opened: Opened, address: Address, typed: str) -> tuple[Side, Side]:
    """The project as it is, ``opened`` as the invocation opened it, and as it would be with ``typed``
    as the file ``address`` names, built in memory from that side's own bytes, no file read again
    (workflow.md § 10; `door.with_texts`)."""
    return Side.of(ctx, opened), Side.of(ctx, with_texts(opened, ctx, {address: typed}))


def paired(before: Side, after: Side) -> list[tuple[ProjectPart, ProjectPart]]:
    """Each study on both sides, by its name, in order: one file changed, so both sides hold the
    same parts."""
    held = before.studies()
    return [(held[name], part) for name, part in sorted(after.studies().items())]


# ------------------------------------------------------------------ the file, and the findings

def findings(ctx: Context, before: Side, after: Side, address: Address) -> list[Issue]:
    """The lines of the file and of the project's findings, in the table's order (workflow.md § 10):
    whether the new text loads; each finding of the one check new with it, and each resolved; and
    the computed definitions the next `study prep` computes again."""
    said = _file(after, address)
    return [*said, *_new_and_resolved(before, after, said), *_computed_again(ctx, before, after)]


def _file(after: Side, address: Address) -> list[Issue]:
    """Whether the new text loads (projects.md § 6): where not, each problem the door finds at the
    saved file, at its key, as opening it says."""
    part = after.opened.part(address)
    saved = file(after.opened, address).path
    return [i for i in after.opened.issues if i.file == saved and after.opened.owner(i.subject) is part]


def _told(issue: Issue) -> tuple:
    """A finding as a change's impact tells it: by its code, file and key (workflow.md § 10) — by its
    subject where it is at no key."""
    return issue.code, issue.file, issue.key if issue.key is not None else issue.subject


def _new_and_resolved(before: Side, after: Side, said: list[Issue]) -> list[Issue]:
    """Each finding of the one check new with the text, as it is — its severity, its next steps —
    but those the file's comparison says; and each resolved, `resolved`, a note at its file and key,
    at the line that key stands at in the new text."""
    was, now, told = {_told(i) for i in before.found}, {_told(i) for i in after.found}, {_told(i) for i in said}
    new = [i for i in after.found if _told(i) not in was and _told(i) not in told]
    gone = [i.model_copy(update={"severity": "info", "code": RESOLVED, "sentence": say("resolved: {was}", was=i.sentence),
                                 "right": None, "choices": (), "next": (),
                                 "line": line_of(after.opened, i.file, i.key) if i.file else None})
            for i in before.found if _told(i) not in now]
    return new + gone


def _computed_again(ctx: Context, before: Side, after: Side) -> list[Issue]:
    """The computed definitions the next `study prep` computes again (models.md § 3), where what a
    study's kept values rest on — `definitions.py`, the `[definitions]` table — changes: one note,
    at the first of them."""
    was, now = definitions.declared(before.opened, ctx), definitions.declared(after.opened, ctx)
    if not now.order or definitions.attributes(ctx, was, None) == definitions.attributes(ctx, now, None):
        return []
    kind, keys = after.opened.layout.project_kind, after.opened.layout.objects[checking.DEFINITION].keys
    return [finding(after.opened, Address(kind, None, (*keys, now.order[0])), code=COMPUTED_AGAIN, severity="info",
                         sentence=say("this changes what {names} are computed from: the next `study prep` of each "
                                      "study computes them again", names=list(now.order)),
                         next=tuple(after.check(ctx)))]


# ------------------------------------------------------------------ each study's cases

def study_cases(ctx: Context, before: Side, after: Side, was: ProjectPart, now: ProjectPart) -> list[Issue]:
    """A study's cases on both sides (models.md § 5.3): those no longer made and the new ones — made
    after and not before, and not written yet (`door.cases`), so `study prep` writes them, a case
    it wrote before being kept; or that `study prep` can no longer make them, and why; and those that
    wait for computed values `study prep` has not kept for them, whose cases are known once it
    computes them."""
    name, project = now.address.name, after.opened.project.name
    held, made = before.cases(ctx, was), after.cases(ctx, now)

    def line(code: str, severity: str, sentence: Sentence, *next_: actions.Action) -> Issue:
        return finding(after.opened, now.address, code=code, severity=severity, sentence=sentence, next=next_)

    if isinstance(made, Refusal):
        return [] if isinstance(held, Refusal) else [line(
            CASES_NOT_MADE, "warning", say("`study prep` can no longer make the cases of {study}: {why}", study=name,
                                           why=made.sentence), *made.next)]
    old = {m.id for m in held[0]} if not isinstance(held, Refusal) else set()
    out = []
    if made[1]:
        out.append(line(CASES_WAIT, "info", say("the cases of {study} at {points} wait for `study prep` to compute "
                                                "their definitions", study=name, points=say(count(made[1], "point"))),
                        *after.prep(ctx, now)))
    gone = sorted(old - {m.id for m in made[0]}) if not made[1] else []
    written = door.cases(before.opened).get(name, {})
    new = [m.id for m in made[0] if m.id not in old and m.id not in written]
    if gone:
        out.append(line(CASES_GONE, "info", say("{count} of {study} no longer made, kept as written: {cases}",
                                                count=say(count(len(gone), "case")), study=name,
                                                cases=[cases.short(i) for i in gone]),
                        actions.command(CASE_LIST, project=project)))
    if new:
        out.append(line(CASES_NEW, "info", say("{count} of {study}, which `study prep` writes: {cases}",
                                               count=say(count(len(new), "new case")), study=name,
                                               cases=[cases.short(i) for i in new]), *after.prep(ctx, now)))
    return out


# ------------------------------------------------------------------ each study's workflow

@dataclass(frozen=True)
class Compared:
    """A study's stages in one engine on both sides of a change, paired by their records, with no
    machine (workflow.md §§ 3, 4, 10): each stage made anew, with the stage it replaces — of its own
    kind and engine, serving a point of its own — or none; each stage no longer the study's that none
    replaces; every stage no longer the study's, replaced or not, which a job still going may run;
    and, where the study's mesh has no input (§ 2.2), the study's error that makes those stages
    impossible — none where they are no longer needed."""

    anew: list[tuple[graph.Made, graph.Made | None]]
    gone: list[graph.Made]
    dropped: list[graph.Made]
    impossible: Issue | None


def _derived(ctx: Context, side: Side, study_part: ProjectPart, engine: str) -> graph.Derived | Refusal:
    """A study's workflow graph on one side for the engine ``engine``, with no machine (workflow.md
    § 3); or why its stages cannot form, the one reason deriving gives — its cases' refusal, or the
    stages'. A defect is never one of these: it is raised, never a line left unsaid."""
    made = side.cases(ctx, study_part)
    if isinstance(made, Refusal):
        return made
    try:
        return graph.derive(ctx, side.opened, side.c, study_part, made[0], engine)
    except Refusal as exc:
        return exc


def _points(side: Side, ctx: Context, study_part: ProjectPart, derived: graph.Derived) -> dict[str, set[str]]:
    """Each stage of ``derived``, by its address, with the points of the cases it serves."""
    made = side.cases(ctx, study_part)
    point = {m.id: cases.at_point(m.point) for m in made[0]} if not isinstance(made, Refusal) else {}
    out: dict[str, set[str]] = {}
    for case_id, members in derived.cases:
        for member in members:
            out.setdefault(member, set()).add(point.get(case_id, case_id))
    return out


def compared(ctx: Context, before: Side, after: Side, was: ProjectPart, now: ProjectPart, engine: str
             ) -> Compared | Refusal:
    """A study's workflow on both sides for the engine ``engine``, with no machine (workflow.md §§ 3,
    10): its stages paired by their records (`Compared`); or, where its stages cannot form on either
    side, that one reason, and no stage compared."""
    old, new = _derived(ctx, before, was, engine), _derived(ctx, after, now, engine)
    unformed = next((d for d in (new, old) if isinstance(d, Refusal)), None)
    if unformed is not None:
        return unformed
    old_points, new_points = _points(before, ctx, was, old), _points(after, ctx, now, new)

    def replaced_by(s: graph.Made) -> list[graph.Made]:
        return [o for a, o in old.stages.items() if a not in new.stages
                and (o.kind, o.engine) == (s.kind, s.engine)
                and old_points.get(a, set()) & new_points.get(s.address, set())]

    anew = []
    for address, s in new.stages.items():
        if address not in old.stages:
            gone = replaced_by(s)
            anew.append((s, gone[0] if gone else None))
    replacing = {o.address for s in new.stages.values() if s.address not in old.stages for o in replaced_by(s)}
    dropped = [o for a, o in old.stages.items() if a not in new.stages]
    impossible = next((i for i in state.on(after.opened, now, after.found) if i.code == graph.NO_INPUT),
                      None)          # the study's error: its mesh has no input (§ 2.2)
    return Compared(anew=anew, gone=[o for o in dropped if o.address not in replacing], dropped=dropped,
                    impossible=impossible)
