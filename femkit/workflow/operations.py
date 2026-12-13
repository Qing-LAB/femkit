"""`case list` (workflow.md § 7): each study's cases, the design layer alone, with no stage and no
state — its rules the models' (models.md § 11.1). It opens the project once, by its path from the
projects root or by the folder the command runs in (projects.md § 1). The commands that read a
study's stages on a machine — `study prep`, `study flow`, `case show` — and `project save`, whose
impact names a job still running, read both layers, so they are the run layer's,
`femkit/jobs/study.py` (framework.md § 7.1). An operation's docstring is its command's help, in the
person's words.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Any

from pydantic import Field

from femkit.core import reports, text, view
from femkit.core.sentence import Sentence, say
from femkit.core.issues import Issue
from femkit.core.operations import Context, Result, operation
from femkit.core.schema import Model
from femkit.models import axes, cases
from femkit.models.check import PREPS, StudyRow, checked, seen, studies
from femkit.models import study
from femkit.projects import state as part_state
from femkit.projects.addresses import Address
from femkit.projects.door import ProjectPart
from femkit.projects.requests import ProjectRequest
from femkit.workflow.requests import CASE_LIST


# ------------------------------------------------------------------ case list

class CaseMaterial(Model):
    """One property of one assigned group's material in a case, where its material is found now,
    and how its data differs from what the material holds now (materials.md §§ 4, 6)."""

    group: str = Field(description="the group it fills")
    material: str = Field(description="the material, by name")
    found: str | None = Field(default=None, description="where the material is now: its name, `GLOBAL/<name>` "
                                                        "for your global library's; none if it is gone",
                              title="found now")
    property: str = Field(description="the property")
    dataset: str = Field(description="the dataset the case used, by its name")
    source: str | None = Field(default=None, description="the dataset's source, as the case holds it")
    changed: list[cases.DataChange] = Field(default_factory=list, description="for a case no longer made, how its "
                                            "data differs from the material's now", title="changed since",
                                            json_schema_extra={"doc": "materials.md § 6"})


class CaseRow(Model):
    id: str = Field(description="the case's ID: the SHA-256 of its content", title="case",
                    json_schema_extra={"doc": "models.md § 5.3"})
    point: dict[str, str] = Field(default_factory=dict, description="its axis values, as the study writes them; for "
                                                                    "a case no longer made, in display units or SI")
    sets: int = Field(default=1, description="how many sets its loop holds: one where it has none",
                      json_schema_extra={"doc": "models.md § 5.3"})
    made: bool = Field(default=False, description="whether its study makes it now; one it no longer makes is kept",
                       title="made now")
    why: str | None = Field(default=None, description="why its file does not load")
    materials: list[CaseMaterial] = Field(default_factory=list, description="each assigned group's material, with "
                                          "each property's dataset and source, and where the material is now",
                                          json_schema_extra={"doc": "materials.md § 6"})


class StudyCases(StudyRow):
    written: list[CaseRow] = Field(default_factory=list, description="every case written for the study, by its ID")


class CaseList(Result):
    project: str = Field(description="the project, by its path under the projects root")
    studies: list[StudyCases] = Field(default_factory=list, description="each study, whether `study prep` can make "
                                                                        "its cases now and, if not, why, with the "
                                                                        "cases written for it")
    next: list[view.Action] = Field(default_factory=list, description=PREPS,
                                    json_schema_extra={"doc": "projects.md § 8"})
    heading: str = Field(default="", description="the heading its next steps stand under")

    @property
    def report(self) -> view.Report:
        blocks: list[Any] = [view.Text(text=reports.line(CASE_LIST, "written", project=self.project, cases=say(
            text.count(sum(len(s.written) for s in self.studies), "case"))))]
        for s in self.studies:
            state = reports.said(CASE_LIST, "makes", cases=say(text.count(s.cases, "case"))) if s.makes else \
                reports.said(CASE_LIST, "cannot", why=Sentence.plain(s.why or ""))
            blocks.append(view.Text(text=reports.line(CASE_LIST, "study", study=s.name, state=state,
                                                      cases=say(text.count(len(s.written), "case")))))
            if s.written:
                blocks.append(view.Table.of(
                    CaseRow, [{"id": cases.short(w.id), "made": "yes" if w.made else "no",
                               "point": w.why or cases.at_point(w.point), "sets": str(w.sets)}
                              for w in s.written], "id", "point", "sets", "made"))
            changed = [w for w in s.written if any(m.changed for m in w.materials)]
            if changed:
                blocks.append(view.Text(text=reports.line(CASE_LIST, "changed" if len(changed) == 1 else "changed_many",
                                                          cases=say(text.count(len(changed), "case")), study=s.name)))
            filled = [(cases.short(w.id), m) for w in s.written for m in w.materials]
            if filled:   # each assigned group's material beside its case, by the case's ID
                blocks.append(view.Table.over(
                    [view.column(CaseRow, "id"), *(view.column(CaseMaterial, k) for k in (
                        "group", "material", "found", "property", "dataset", "source", "changed"))],
                    [{"id": case, "group": m.group, "material": m.material, "found": m.found or "nowhere",
                      "property": m.property, "dataset": m.dataset, "source": m.source or "",
                      "changed": "; ".join(map(str, m.changed))}
                     for case, m in filled]))
        if self.next:
            blocks.append(view.Next(label=self.heading, actions=self.next))
        return view.Report(blocks=blocks)


@operation(CASE_LIST, result=CaseList)
def case_list(req: ProjectRequest, ctx: Context) -> CaseList:
    """List each study's cases. Each case shows its axis values, whether the study still makes it,
    and its materials and datasets. Its stages are `study flow`'s. Changes nothing."""
    opened, c, found = checked(req, ctx)
    on_disk = cases.written(opened)
    out: list[StudyCases] = []
    unread: list[Issue] = []
    said = studies(ctx, opened, c, found)
    listed = {row.name: (row, made) for row, made, *_ in said}
    unread += [w for _, _, w, _ in said if w is not None]
    kind = opened.layout.kind_of(study.KEY)
    for name in sorted({*listed, *on_disk}):
        row, made = listed.get(name, (StudyRow(name=name, makes=False, why="no such study"), []))
        making = {m.id: m for m in made}
        part = opened.parts.get(str(Address(kind, name)))
        held_now = cases.now(c, part, on_disk.get(name, {}), set(making))
        rows = []
        for case_id, held in _in_order(part, made, on_disk.get(name, {})):
            if isinstance(held, str):
                rows.append(CaseRow(id=case_id, why=held))
                continue
            point = ({k: cases.as_written(v) for k, v in making[case_id].point.items()} if case_id in making
                     else {k: cases.shown(v, c.units, part.data.display if part is not None and part.data else ())
                           for k, v in held.point.items()})
            rows.append(CaseRow(id=case_id, made=case_id in making, point=point, sets=len(held.loop) or 1, materials=[
                CaseMaterial(group=f.group, material=f.material, found=f.found, property=f.property, dataset=f.dataset,
                             source=f.source, changed=list(f.differs))
                for f in held_now[case_id][0]]))
        out.append(StudyCases(**row.model_dump(), written=rows))
    return CaseList(project=opened.project.name, studies=out, issues=unread, heading=part_state.heading(ctx),
                    next=part_state.steps(seen(ctx, opened, c, found, said),
                                          [str(Address(kind, row.name)) for row, *_ in said]))


def _in_order(part: ProjectPart | None, made: list[cases.MadeCase], written: dict[str, cases.Case | str]
              ) -> list[tuple[str, cases.Case | str]]:
    """A study's written cases in the order `case list` shows them (models.md § 5.3): those the
    study makes now, then those it no longer makes, each group by its point's place in the cases'
    order (`axes.place`) — what is crossed unit by unit, a group stepping together as one, each
    step where the study makes it (`made`, in the order its points are made), a value it no longer
    makes after those, by its value — then by ID; a case whose file does not load last."""
    units = axes.crossed(part) if part is not None and part.data is not None else [
        (k,) for k in sorted({k for held in written.values() if not isinstance(held, str) for k in held.point})]
    listed = axes.steps(units, [m.case.point for m in made])

    def value(held: cases.Exact | str) -> tuple:
        """A value the study no longer lists, by its value: a quantity's or a number's, else its text."""
        q = cases.quantity(held)
        try:
            return 0, q.value if q is not None else Fraction(held)
        except (TypeError, ValueError):
            return 1, str(held)

    now = {m.id for m in made}

    def place(item: tuple[str, cases.Case | str]) -> tuple:
        case_id, held = item
        if isinstance(held, str):
            return 2, (), case_id
        return 0 if case_id in now else 1, axes.place(units, listed, held.point, value), case_id

    return sorted(written.items(), key=place)
