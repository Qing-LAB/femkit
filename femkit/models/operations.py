"""The verbs of a project's parts above the door that read no stage (models.md § 11.1): `project
check`, `project graph` and `study list`. Each opens the project once, by its path from the projects
root or by the folder the command runs in (projects.md § 1), and runs every check once; none
writes. `case list`, `study flow` and `study prep` read or make stages, so the workflow declares
them (workflow.md § 7); what they share of these lies in the library module `check`, never here: an
operations module serves the surfaces alone (api.md § 2). `project check` and `project graph` run
one check, `check.check`: the project checked with its definitions computed, each study's cases and
each part's state, once per invocation — a built geometry's groups a part check like any other,
registered through the registry's part modules. While an error stands, no part's next step is
offered by any of the four that offer them — `project check`, `project graph`, `study list`, `case
list` — the first error being the project's next step: one filter, the parts' states' own
(`part_state.observe`; projects.md § 8). The rules each applies: `project graph`, models.md § 11.2;
the studies and their cases, models.md § 5.3. An operation's docstring is its command's help, in the
person's words."""

from __future__ import annotations

from pydantic import Field

from femkit.core import commandline, text, view
from femkit.core.operations import Context, Result, operation
from femkit.core.schema import Model
from femkit.definitions import catalogue
from femkit.models import definitions, graph, project, study
from femkit.models.check import PREPS, SOLVERS, Checked, StudyRow, check, checked, named_study, seen, studies
from femkit.models.requests import PROJECT_GRAPH, STUDY_LIST, GraphRequest
from femkit.projects.requests import PROJECT_CHECK
from femkit.projects.requests import ProjectRequest
from femkit.projects import checking
from femkit.projects import state as part_state
from femkit.projects.addresses import Address
from femkit.projects.door import Opened


# ------------------------------------------------------------------ project check

class PartRow(Model):
    part: str = Field(description="the part, as `kind:name`")
    file: str = Field(description="its file: its path in the project, or its full path in your global library")
    section: str = Field(description="its section: Definitions, Component, Physics, Mesh, Study or Results",
                         json_schema_extra={"doc": "projects.md § 4"})
    shows: view.Shows = Field(description="the word its card shows", json_schema_extra={"doc": "web.md § 7.6"})
    state: str = Field(description="its state", json_schema_extra={"doc": "projects.md § 8"})
    engines: list[str] | None = Field(default=None, description=f"for a study, {SOLVERS}",
                                      title="engines that can solve it",
                                      json_schema_extra={"doc": "models.md § 5.1"})


class CheckResult(Result):
    project: str = Field(description="the project checked, by its path under the projects root")
    parts: list[PartRow] = Field(default_factory=list, description="each part with its state, by section",
                                 json_schema_extra={"doc": "projects.md § 4"})
    next: list[view.Action] = Field(default_factory=list, description=PREPS,
                                    json_schema_extra={"doc": "models.md § 11.2"})
    heading: str = Field(default="", description="the heading its next steps stand under")

    @property
    def report(self) -> view.Report:
        """Its first line says what the findings are — errors, warnings, notes, as many as stand,
        the first the next step only while an error stands, a warning or a note never (models.md
        § 11.2; projects.md § 8) — and claims no more."""
        counts = {s: sum(i.severity == s for i in self.issues) for s in checking.SEVERITIES}
        words = commandline.declared().severities          # each severity's one word, the page's too
        said = ", ".join(text.count(n, getattr(words, s)) for s, n in counts.items() if n)
        if part_state.erred(self.issues):
            head = f"{self.project}: {said}; the first is the next step"
        elif counts["warning"]:
            head = f"{self.project}: no errors; {said}"
        else:
            head = f"{self.project}: every part loads and checks" + (f"; {said}" if said else "")
        return view.Report(blocks=[view.Text(text=head), view.Table.of(
            PartRow, [{"section": p.section, "part": p.part, "file": text.path(p.file), "state": p.state,
                       "shows": p.shows, "engines": ", ".join(p.engines) if p.engines is not None else ""}
                      for p in self.parts], "section", "part", "file", "shows", "state", "engines"),
            *([view.Next(label=self.heading, actions=self.next)] if self.next else [])])


@operation(PROJECT_CHECK, result=CheckResult)
def project_check(req: ProjectRequest, ctx: Context) -> CheckResult:
    """Check every file of the project and say what is wrong. Each finding names its file, its key
    and what would be right; what needs the built geometry is checked later. Each study shows the
    engines that can solve it. Changes nothing."""
    whole = check(req, ctx)
    opened, observed, layout = whole.opened, whole.observed, whole.opened.layout
    kind = layout.kind_of(study.KEY)
    solvers = {str(Address(kind, row.name)): row.engines for row, _, _ in whole.listed}
    rows = [PartRow(part=a, file=p.file, section=layout.kind(p.address.kind).section, state=observed[a].state,
                    shows=observed[a].shows, engines=solvers.get(a))
            for a, p in sorted(opened.parts.items(), key=lambda i: layout.reading(i[1].address.kind,
                                                                                   i[1].address.name))]
    return CheckResult(project=opened.project.name, parts=rows, issues=whole.found,
                       next=part_state.steps(observed, [r.part for r in rows]), heading=part_state.heading(ctx))


# ------------------------------------------------------------------ project graph

def _own(opened: Opened) -> str:
    """The address of the project's own part: the node whose facts — its description — head the
    graph, as the page's banner heads its canvas (web.md §§ 2.2, 7.5)."""
    return str(Address(opened.layout.kind_of(project.KEY), None))


def facts(whole: Checked, ctx: Context) -> dict[str, list[view.Fact]]:
    """The project's description, as its file writes it (web.md § 2.2, its banner); each study's
    facts, by its address: the cases `study prep` makes now, or why it cannot — nothing of the cases
    written nor of an engine, the flowchart's being the structure alone (web.md § 7.6; models.md
    §§ 5.3, 11.2); and each definition's value where one is at
    hand — a constant's as written, a computed one's as `project check` computed it — in the unit
    it declares, by the definitions' own formatter (models.md §§ 3, 11.2) — each labelled as
    `stages.toml`'s `[shown]` words it, the one home of what a card says (workflow.md § 2.1)."""
    shown = catalogue.stages(ctx).shown
    own = whole.opened.parts.get(_own(whole.opened))
    described = ({str(own.address): [view.Fact(label=shown.description, value=own.data.description)]}
                 if own is not None and own.data is not None else {})
    kind = whole.opened.layout.kind_of(study.KEY)
    out = {str(Address(kind, row.name)): [view.Fact(label=shown.makes,
                                                    value=str(row.cases) if row.makes else row.why or "")]
           for row, _, _ in whole.listed} | described
    o = whole.opened.layout.objects.get(checking.DEFINITION)
    if o is None:
        return out
    d = definitions.declared(whole.opened, ctx)
    values = {**d.constants(), **{n: float(q.value) for n, q in whole.c.definitions.items()}}
    return out | {str(Address(o.part, None, (*o.keys, n))): [
        view.Fact(label=shown.value, value=definitions.shown(whole.c.units, d, n, v))]
        for n, v in values.items() if n in d.table}


class GraphResult(Result):
    project: str = Field(description="the project, by its path under the projects root")
    study: str | None = Field(default=None, description="the study whose groups are wired; none: no group is "
                                                        "wired")
    graph: view.Graph = Field(default_factory=view.Graph, description="each part and the objects inside it, the wires "
                              "between them, and the folders that group them",
                              json_schema_extra={"doc": "web.md § 7.6"})
    mermaid: bool = Field(default=False, description="whether the graph is printed as Mermaid text")
    heads: str | None = Field(default=None, description="the node whose facts head the graph: the project's")

    @property
    def report(self) -> view.Report:
        """Its graph, as a count, the facts of the node that heads it — the project's description,
        each on its own line, as the page's banner says them, never a column of the nodes' table —
        and the graph itself; or, asked for as Mermaid, the one graph rendered as Mermaid text to
        copy as it is (web.md §§ 7.5, 7.7)."""
        if self.mermaid:
            return view.Report(blocks=[view.Code(text=text.mermaid(self.graph))])
        nodes, wires = self.graph.nodes, self.graph.wires
        head = next((n for n in nodes if n.address == self.heads), None)
        said = [view.Text(text=f"{f.label}: {f.value}") for f in head.facts] if head is not None else []
        shown = self.graph if head is None else self.graph.model_copy(update={"nodes": [
            n.model_copy(update={"facts": []}) if n is head else n for n in nodes]})
        return view.Report(blocks=[
            view.Text(text=f"{self.project}: {text.count(len(nodes), 'node')}, {text.count(len(wires), 'wire')}"),
            *said, shown])


@operation(PROJECT_GRAPH, result=GraphResult)
def project_graph(req: GraphRequest, ctx: Context) -> GraphResult:
    """Show the project as a graph of its files and their wires. A wire goes where one file names
    another or uses a definition; with --study, from the component to each group the study's
    files name. Changes nothing."""
    whole = check(req, ctx)
    paired = named_study(whole.opened, req.study) if req.study is not None else None
    built, loose = graph.build(whole.c, whole.found, whole.observed, facts(whole, ctx), paired)
    return GraphResult(project=whole.opened.project.name, study=req.study, graph=built, issues=loose,
                       mermaid=req.mermaid, heads=_own(whole.opened))


# ------------------------------------------------------------------ studies

class StudyList(Result):
    project: str = Field(description="the project, by its path under the projects root")
    studies: list[StudyRow] = Field(default_factory=list, description="each study, whether `study prep` can make its "
                                                                      "cases now and, if not, why")
    next: list[view.Action] = Field(default_factory=list, description=PREPS,
                                    json_schema_extra={"doc": "projects.md § 8"})
    heading: str = Field(default="", description="the heading its next steps stand under")

    @property
    def report(self) -> view.Report:
        return view.Report(blocks=[
            view.Text(text=f"{self.project}: {text.count(len(self.studies), 'study')}"),
            view.Table.of(StudyRow, [{"name": s.name, "makes": "yes" if s.makes else "no", "cases": s.cases,
                                      "engines": ", ".join(s.engines) if s.engines is not None else "",
                                      "why": s.why or ""} for s in self.studies],
                          "name", "makes", "cases", "engines", "why"),
            *([view.Next(label=self.heading, actions=self.next)] if self.next else [])])


@operation(STUDY_LIST, result=StudyList)
def study_list(req: ProjectRequest, ctx: Context) -> StudyList:
    """List the project's studies. Each says whether `study prep` can make its cases now, why not,
    and the engines that can solve it. Changes nothing."""
    opened, c, found = checked(req, ctx)
    listed = studies(ctx, opened, c, found)
    kind = opened.layout.kind_of(study.KEY)
    return StudyList(project=opened.project.name, studies=[row for row, _, _ in listed],
                     next=part_state.steps(seen(ctx, opened, c, found, listed),
                                           [str(Address(kind, row.name)) for row, _, _ in listed]),
                     heading=part_state.heading(ctx), issues=[w for _, _, w in listed if w is not None])
