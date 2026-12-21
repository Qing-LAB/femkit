"""The verbs of a project's parts above the door that read no stage (models.md § 11.1): `project
check`, `project graph` and `study list`; and `project defs` and `project stubs`, the one list of the
names a script reads under `defs` (translation.md § 10). Each opens the project once, by its path from the projects
root or by the folder the command runs in (projects.md § 1), and runs every check once; none
writes. `case list`, `study flow` and `study prep` read or make stages, so the workflow declares
them (workflow.md § 7); what they share of these lies in the library module `check`, never here: an
operations module serves the surfaces alone (api.md § 2). `project check` and `project graph` run
one check, `check.check`: the project checked with its definitions computed, each study's cases and
each part's state, once per invocation — a built geometry's groups a part check like any other,
registered through the registry's part modules. While an error stands, no part's next step is
offered by any of the four that offer them — `project check`, `project graph`, `study list`, `case
list` — the first error being the project's next step: one filter, the parts' states' own
(`state.observe`; projects.md § 8). The rules each applies: `project graph`, models.md § 11.2;
the studies and their cases, models.md § 5.3. An operation's docstring is its command's help, in the
person's words."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field

from femkit.core import actions, commandline, persist, reports, text, view
from femkit.core.issues import Issue
from femkit.core.operations import Context, Outcome, Plan, Result, Step, operation, run_steps
from femkit.core.schema import Model
from femkit.core.sentence import Sentence, count, say
from femkit.definitions import catalogue, programs
from femkit.models import cases, defs, definitions, graph, scripts, study
from femkit.models.check import PREPS, SOLVERS, Checked, StudyRow, check, checked, named_study, seen, studies
from femkit.models.requests import PROJECT_DEFS, PROJECT_GRAPH, PROJECT_STUBS, STUDY_LIST, DefsRequest, GraphRequest
from femkit.projects.requests import PROJECT_CHECK
from femkit.projects.requests import ProjectRequest
from femkit.projects import checking, door
from femkit.projects import state
from femkit.projects.addresses import Address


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
    next: list[actions.Action] = Field(default_factory=list, description=PREPS,
                                       json_schema_extra={"doc": "models.md § 11.2"})
    heading: str = Field(default="", description="the heading its next steps stand under")

    @property
    def report(self) -> view.Report:
        """Its first line says what the findings are — errors, warnings, notes, as many as stand,
        the first the next step only while an error stands, a warning or a note never (models.md
        § 11.2; projects.md § 8) — and claims no more."""
        counts = {s: sum(i.severity == s for i in self.issues) for s in checking.SEVERITIES}
        words = commandline.declared().severities          # each severity's one word, the page's too
        said = Sentence.plain(", ".join(count(n, getattr(words, s)) for s, n in counts.items() if n))
        key = "erred" if state.erred(self.issues) else "warned" if counts["warning"] else \
            "checks_noted" if said.template else "checks"
        head = reports.line(PROJECT_CHECK, key, project=self.project, **({"said": said} if key != "checks" else {}))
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
    solvers = {str(Address(kind, row.name)): row.engines for row, *_ in whole.listed}
    rows = [PartRow(part=a, file=p.file, section=layout.kind(p.address.kind).section, state=observed[a].state.value,
                    shows=observed[a].word, engines=solvers.get(a))
            for a, p in sorted(opened.parts.items(), key=lambda i: layout.reading(i[1].address.kind,
                                                                                   i[1].address.name))]
    return CheckResult(project=opened.project.name, parts=rows, issues=whole.found,
                       next=state.steps(observed, [r.part for r in rows]), heading=state.heading(ctx))


# ------------------------------------------------------------------ project graph

def facts(whole: Checked, ctx: Context) -> dict[str, list[view.Fact]]:
    """The project's description, as its file writes it (web.md § 2.2, its banner); each study's
    facts, by its address: the cases `study prep` makes now, or why it cannot, in the one line its
    card says, a part it uses named by its kind and its name (`cases.on_its_card`) — nothing of the
    cases written nor of an engine, the flowchart's being the structure alone (web.md § 7.6; models.md
    §§ 5.3, 11.2; projects.md § 8); and each definition's value where one is at
    hand — a constant's as written, a computed one's as `project check` computed it — in the unit
    it declares, by the definitions' own formatter (models.md §§ 3, 11.2) — each labelled as
    `stages.toml`'s `[shown]` words it, the one home of what a card says (workflow.md § 2.1)."""
    shown = catalogue.stages(ctx).shown
    own = whole.opened.parts.get(graph.heads(whole.opened))
    described = ({str(own.address): [view.Fact(label=shown.description, value=own.data.description)]}
                 if own is not None and own.data is not None else {})
    kind = whole.opened.layout.kind_of(study.KEY)
    parts = whole.opened.parts
    out = {str(Address(kind, row.name)): [view.Fact(
        label=shown.makes, value=str(row.cases) if refused is None
        else str(cases.on_its_card(whole.c, parts[str(Address(kind, row.name))], refused)))]
        for row, _, _, refused in whole.listed} | described
    o = whole.opened.layout.objects.get(checking.DEFINITION)
    if o is None:
        return out
    d = definitions.declared(whole.opened, ctx)
    values = {**d.constants(), **d.complexes, **{n: q.value for n, q in whole.c.definitions.items()}}  # exact, as held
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

    @property
    def report(self) -> view.Report:
        """Its graph, as a count, and the graph itself, whole — the command line heading its tables with
        the facts of the node heading it, as the page's banner says them (web.md § 7.5); or, asked for
        as Mermaid, the one graph rendered as Mermaid text to copy as it is (web.md §§ 7.5, 7.7)."""
        if self.mermaid:
            return view.Report(blocks=[view.Code(text=text.mermaid(self.graph))])
        return view.Report(blocks=[view.Text(text=reports.line(
            PROJECT_GRAPH, "counted", project=self.project, nodes=say(count(len(self.graph.nodes), "node")),
            wires=say(count(len(self.graph.wires), "wire")))), self.graph])


@operation(PROJECT_GRAPH, result=GraphResult)
def project_graph(req: GraphRequest, ctx: Context) -> GraphResult:
    """Show the project as a graph of its files and their wires. A wire goes where one file names
    another or uses a definition; with --study, from the component to each group the study's
    files name. Changes nothing."""
    whole = check(req, ctx)
    paired = named_study(whole.opened, req.study) if req.study is not None else None
    built, loose = graph.build(whole.c, whole.found, whole.observed, facts(whole, ctx), paired)
    return GraphResult(project=whole.opened.project.name, study=req.study, graph=built, issues=loose,
                       mermaid=req.mermaid)


# ------------------------------------------------------------------ the names under `defs`

#: The code of the note that a study adds names (translation.md § 10).
STUDY_UNCHOSEN = "study-unchosen"


class NameRow(Model):
    name: str = Field(description="the name, as a script reads it after `defs.`")
    holds: str = Field(description="what it holds: a number of its type, a word, a list or a table")
    unit: str = Field(description="its unit: in SI, or in each component's frame, or each engine's")
    read_by: str = Field(description="the scripts that can read it", title="read by")
    sentence: str = Field(description="what it is", title="what it is")


class DefsResult(Result):
    project: str = Field(description="the project, by its path under the projects root")
    study: str | None = Field(default=None, description="the study whose names are added; none: the names that need "
                                                        "no study")
    names: list[defs.Name] = Field(default_factory=list, description="each name under `defs`",
                                   json_schema_extra={"doc": "translation.md § 10"})

    @property
    def report(self) -> view.Report:
        counted = say(count(len(self.names), "name"))
        head = reports.line(PROJECT_DEFS, "listed", project=self.project, names=counted) if self.study is None else \
            reports.line(PROJECT_DEFS, "listed_for", project=self.project, study=self.study, names=counted)
        return view.Report(blocks=[view.Text(text=head), view.Table.of(NameRow, [
            {"name": n.name, "holds": n.type, "read_by": ", ".join(n.scripts), "sentence": n.sentence,
             "unit": defs.unit_said(n) or ""} for n in self.names],
            "name", "holds", "unit", "read_by", "sentence")])


@operation(PROJECT_DEFS, result=DefsResult)
def project_defs(req: DefsRequest, ctx: Context) -> DefsResult:
    """List every name your scripts read under `defs`: what it holds, its unit, the scripts that can
    read it and what it is. Without --study, your definitions and each length in each component's
    frame; with it, that study's physics, materials, groups, mesh, numerics and engine too. Changes
    nothing."""
    opened, c, _ = checked(req, ctx)
    paired = named_study(opened, req.study) if req.study is not None else None
    issues = [] if paired is not None else [Issue(
        severity="info", code=STUDY_UNCHOSEN, subject=opened.project.name,
        sentence=say("a study adds the names of its physics, its materials, its groups, its mesh, its numerics and "
                     "its engine: name one with {option}",
                     option=commandline.spelling("study", DefsRequest.model_fields["study"]).flag),
        next=(actions.command(PROJECT_DEFS, project=opened.project.name,
                              fills=[actions.Fill(field="study", label="the study whose names to add")]),))]
    return DefsResult(project=opened.project.name, study=req.study, names=defs.listed(c, paired), issues=issues)


def stubs(req: ProjectRequest, ctx: Context) -> tuple[str, str, Path, dict[str, str]]:
    """What `project stubs` writes (translation.md §§ 9, 10): the project, by its name and its lock's
    subject; the folder a script run by hand puts on Python's path; and each file by its path from it
    — under `project/`, the package and the module every script imports, femkit's own, and the stub of
    the names of every study of the project together, each once; under `femkit/`, each module of
    femkit's the layout lets a script import, with every module its chain reaches and those beside
    every program, each package's `__init__.py` on their way, as a run's zip holds them
    (`programs.holds`, `catalogue.program_files`)."""
    opened, c, _ = checked(req, ctx)
    kind = opened.layout.kind_of(study.KEY)
    names: dict[str, defs.Name] = {}
    for paired in [None, *sorted((p for p in opened.parts.values() if p.address.kind == kind),
                                 key=lambda p: p.address.name)]:
        for n in defs.listed(c, paired):
            names.setdefault(n.name, n)
    files = {f"{scripts.MODULE_PACKAGE}/{Path(p).name}":
             persist.read_bytes(catalogue.program_source(p)).decode("utf-8") for p in defs.STUB_PROGRAMS}
    files[f"{scripts.MODULE_PACKAGE}/{Path(defs.STUB_PROGRAMS[-1]).stem}.pyi"] = defs.stub(names.values())
    importable = [programs.path_of(m) for m in dict.fromkeys(m for r in opened.layout.defs.scripts.values()
                                                              for m in r.femkit)]
    if importable:
        files |= {f"{programs.PACKAGE}/{p}": data.decode("utf-8") for p, data in
                  catalogue.program_files(programs.holds(catalogue.programs(ctx), importable)).items()}
    return opened.project.name, opened.project.subject, opened.project.path(door.stubs_folder(opened.layout)), files


class StubsOutcome(Outcome):
    project: str = Field(description="the project, by its path under the projects root")
    folder: str = Field(description="the folder written, which a script run by hand puts on Python's path")
    written: list[str] = Field(default_factory=list, description="each file written, by its path from the folder")

    @property
    def report(self) -> view.Report:
        """What it wrote, where, and the folder to put on Python's path; or that it wrote nothing."""
        if self.status != "done":
            return view.Report(blocks=[view.Text(text=reports.line(PROJECT_STUBS, "not_written", project=self.project))])
        return view.Report(blocks=[view.Text(text=reports.line(
            PROJECT_STUBS, "written", project=self.project, files=self.written, folder=Path(self.folder)))])


@operation(PROJECT_STUBS, result=StubsOutcome, subject="plan")
class ProjectStubs:
    """Write the module your scripts import, project.definitions, and its stub of every name under
    `defs` into the project's `.femkit/python/project/`, and femkit's modules a script may import,
    its store and its comparison, into `.femkit/python/femkit/`: with `.femkit/python` on Python's
    path, a script runs by hand in a stage's folder, and your own editor completes `defs.` names.
    Written again each time; never part of your project's data."""

    def observe(self, req: ProjectRequest, ctx: Context) -> dict:
        """The SHA-256 of each file it would write."""
        _, _, folder, files = stubs(req, ctx)
        return {"folder": str(folder), "files": {n: persist.digest(t) for n, t in files.items()}}

    def plan(self, req: ProjectRequest, ctx: Context) -> Plan:
        """One step: the folder written again whole, each file named, under the project's lock."""
        name, subject, folder, files = stubs(req, ctx)
        return Plan(subjects=(subject,), steps=(Step(
            id="write", describe=f"write {', '.join(files)} into {text.path(folder)}"),),
            holds={"project": name, "folder": str(folder), "files": files})

    def apply(self, plan: Plan, ctx: Context, observer) -> StubsOutcome:
        held = plan.holds
        folder = Path(held["folder"])

        def do(step: Step, where: Path):
            fresh = folder.with_name(f".{folder.name}.new")
            persist.remove(fresh)
            persist.write_folder(fresh, {n: t.encode("utf-8") for n, t in held["files"].items()})
            persist.replace_folder(fresh, folder)
            return "done", None

        status, log = run_steps(plan, ctx, observer, do)
        return StubsOutcome(plan=plan, status=status, log=str(log), project=held["project"], folder=str(folder),
                            written=list(held["files"]) if status == "done" else [])


# ------------------------------------------------------------------ studies

class StudyList(Result):
    project: str = Field(description="the project, by its path under the projects root")
    studies: list[StudyRow] = Field(default_factory=list, description="each study, whether `study prep` can make its "
                                                                      "cases now and, if not, why")
    next: list[actions.Action] = Field(default_factory=list, description=PREPS,
                                       json_schema_extra={"doc": "projects.md § 8"})
    heading: str = Field(default="", description="the heading its next steps stand under")

    @property
    def report(self) -> view.Report:
        return view.Report(blocks=[
            view.Text(text=reports.line(STUDY_LIST, "studies", project=self.project,
                                        studies=say(count(len(self.studies), "study")))),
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
    return StudyList(project=opened.project.name, studies=[row for row, *_ in listed],
                     next=state.steps(seen(ctx, opened, c, found, listed),
                                           [str(Address(kind, row.name)) for row, *_ in listed]),
                     heading=state.heading(ctx), issues=[w for _, _, w, _ in listed if w is not None])
