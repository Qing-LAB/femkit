"""`schema check` and `schema docs` (definitions.md § 2.2–2.3).

They read every domain's models, so they live beside the registry, above the
domains (framework.md § 1). The registry imports this module for its operations,
and hands it at femkit's start what they read of the registry (`provide`): this
module imports nothing of the registry. The registry hands `schema docs` in turn,
by the one slot beside its verb, to the operations that run its plan within their
own — `env bootstrap` and the page's — which import nothing of this module (api.md
§§ 2, 6).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, fields
from typing import Callable, NamedTuple

import enum
import html
import re
from decimal import Decimal
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field
from pydantic.fields import FieldInfo
from pydantic_core import PydanticUndefined

from femkit.config.settings import UserConfig
from femkit.core import actions, eventlog, homerule, markdown, operations, paths, persist, reports, states, text, view
from femkit.definitions.requests import CheckRequest, DocsRequest
from femkit.core.issues import Issue
from femkit.core.operations import Context, Operation, Outcome, Plan, Result, Step, operation, run_steps
from femkit.core.persist import atomic_write_text, json_text, read_text
from femkit.core.schema import (QUANTITIES, DefinitionError, Model, allowed, alternatives, classes, described,
                                field_extras, items_of, keys_of, optional, values_of)
from femkit.core.sentence import Sentence, count, say, toml_line
from femkit.core.units import Units
from femkit.definitions import catalogue
from femkit.definitions import engines as engine_files
from femkit.definitions import theme as themes
from femkit.envs import control
from femkit.jobs import addresses, folders, layout, runs
from femkit.jobs.record import MachineRecord
from femkit.jobs.request import JobRequest
from femkit.models.cases import Case
from femkit.projects import layout as layouts
from femkit.projects import location
from femkit.server import build
from femkit.projects.project import PROJECT_FILE
from femkit import page
from femkit.definitions.requests import DOCS_SUBJECT, SCHEMA_CHECK, SCHEMA_DOCS


@dataclass(frozen=True)
class Registered:
    """What the registry hands `schema check` and `schema docs` at femkit's start (api.md § 6): every
    registered operation, by its name, and those the page offers; every part schema the registry's
    part modules declare, by its key; and the module that binds each state machine, by the
    machine's name."""

    operations: dict[str, Operation]
    page: dict[str, Operation]
    parts: dict[str, type[Model]]
    bound: dict[str, str]


#: What the registry handed, at femkit's start.
_REGISTERED: list[Registered] = []


def provide(registered: Registered) -> None:
    """Hand `schema check` and `schema docs` what they read of the registry (api.md § 6): the
    registry's binding, made at femkit's start."""
    _REGISTERED[:] = [registered]


def _registered() -> Registered:
    """What the registry handed, at femkit's start; asked before it, a defect."""
    if not _REGISTERED:
        raise RuntimeError("the registry's answers are asked before femkit's start handed them (registry.operations, "
                           "api.md § 6)")
    return _REGISTERED[0]


class FormatPage(NamedTuple):
    """One format page: its title, the files it describes, what it renders from their
    declarations under a folder of definitions (`declared`), and the models whose fields it lists."""

    title: str
    describes: str
    models: list[type[Model]]
    declared: Callable[[Path], list[str]] = lambda root: []


def pages() -> dict[str, FormatPage]:
    """page name -> its page. A project's parts are the part schemas the registry registers (api.md
    § 6), a page once there is one. Each declared structure is rendered from its declaration, by
    this module alone (framework.md § 5): the catalogue's types, the home, the files of a stage's,
    a job's and a run's folders, the project's layout, and each state table."""
    parts = list(_registered().parts.values())
    return {
        "definitions": FormatPage("Shipped definitions", "`femkit/data/`",
                            [kind.metadata["model"] for kind in fields(catalogue.Catalogue) if kind.metadata["model"]]
                            + [layouts.Layout, page.PageFile, themes.Theme], render_types),
        "config": FormatPage("User configuration", "`<config>/config.toml`", [UserConfig]),
        "home": FormatPage("femkit's home", "`femkit/data/home.toml`, every folder femkit uses in its home", [],
                     render_home),
        "machines": FormatPage("Machine records", "`<config>/machine.toml`, this machine's, and "
                         "`<config>/machines/<name>.toml`, another machine's", [MachineRecord]),
        "jobs": FormatPage("Job requests and runs", "`femkit/data/jobs/files.toml`, every file of a stage folder, a "
                     "job folder and a run; `job.toml`, `prepared.json`, each run's records, a job's start and "
                     "end records, and a job's address",
                     [layout.RunCatalogue, JobRequest, folders.Prepared, *runs.RECORDS.values(), *runs.CHECKS.values(),
                      runs.JobEnded, addresses.JobAddress], render_files),
        "cases": FormatPage("Cases", "`<project>/cases/<study>/<id>/case.json`", [Case]),
        "parts": FormatPage("A project's parts", "each part of a project, as the layout, "
                      "`femkit/data/project/layout.toml`, places it", parts, render_layout),
        "states": FormatPage("State machines", "`femkit/data/states/`, each subject's states and what each allows",
                       [states.StateTable], render_machines),
    }


def formats_dir() -> Path:
    """The format pages' folder, `docs/formats/` in the checkout: the one place it is named, which
    `schema docs` writes on each machine and git never keeps (definitions.md § 2.3)."""
    return paths.checkout() / "docs" / "formats"


# ----------------------------------------------------------------- schema check

class LoadedType(Model):
    type: str = Field(description="a type of shipped definition")
    files: str = Field(description="where its files are, under femkit/data/")
    names: list[str] = Field(default_factory=list, description="each of its definitions, by name; none for one file")


class SchemaCheckResult(Result):
    loaded: list[LoadedType] = Field(default_factory=list, description="each type of shipped definition that loaded")

    @property
    def report(self) -> view.Report:
        if not self.ok():
            return view.Report(blocks=[view.Text(text=reports.line(SCHEMA_CHECK, "unloaded"))])
        return view.Report(blocks=[
            view.Text(text=reports.line(SCHEMA_CHECK, "loaded")),
            view.Table.of(LoadedType, [{"type": row.type, "names": text.show(row.names) if row.names else row.files}
                                   for row in self.loaded], "type", "names")])


@operation(SCHEMA_CHECK, result=SchemaCheckResult)
def schema_check(req: CheckRequest, ctx: Context) -> SchemaCheckResult:
    """Check every definition femkit ships. Each problem is shown with its file and key."""
    root = ctx.definitions
    try:
        cat = catalogue.load(ctx)
    except catalogue.CatalogueError as exc:
        return SchemaCheckResult(issues=[i for err in exc.errors for i in _issues(err)])
    ops = _registered().operations
    issues = _benchmark_issues(cat, ctx) + _template_issues(cat) + _resource_issues(cat, root) + _schema_key_issues(cat, root)
    beside = [(lambda: catalogue.load_states(root, {"operations": {n: op.request for n, op in ops.items()}})),
              lambda: catalogue.load_groups(root, {"operations": frozenset(ops)}),
              lambda: reports.load(root, {"operations": frozenset(ops), "results": {n: op.result for n, op in ops.items()}}),
              lambda: layouts.read(root),
              lambda: catalogue.load_stages(root, layouts.read(root).scripts(), {n: op.request for n, op in ops.items()}),
              lambda: themes.load(root), lambda: themes.load_preset(root),
              lambda: page.load(_registered().page, root),
              lambda: layout.read(root, {n: op.request for n, op in ops.items()})]
    for load in beside:   # what the catalogue's own rules cannot see: the operations, the layout, each stage kind's
        try:              # part kind against it, the page, its theme and the colour-blind preset
            load()
        except catalogue.CatalogueError as exc:
            issues += [i for err in exc.errors for i in _issues(err)]
        except DefinitionError as exc:
            issues += _issues(exc)
    issues += _machine_issues(root)
    if issues:   # a file met twice — a table by its rules and bound, the layout by itself and by the page — said once
        return SchemaCheckResult(issues=list({(i.subject, i.message): i for i in issues}.values()))
    loaded = [LoadedType(type=kind.name, files=kind.metadata["files"],
                     names=list(part) if isinstance(part := getattr(cat, kind.name), dict) else [])
              for kind in fields(catalogue.Catalogue)]
    return SchemaCheckResult(loaded=loaded + [LoadedType(type=name, files=str(file(root).relative_to(root)))
                                              for name, file in (("layout", layouts.file), ("page", page.path),
                                                                 ("theme", themes.path),
                                                                 ("colour-blind preset", themes.preset_path),
                                                                 ("jobs' files", layout.file))])


def _issues(err: DefinitionError) -> list[Issue]:
    """A file that does not load, as findings: one per problem, its own sentence with its file and key
    path (core.md § 12)."""
    return [Issue(severity="error", code="definition-invalid", subject=err.file,
                  sentence=say("{file}: {at}: {reason}", file=Path(err.file), at=p.at, reason=p.reason))
            for p in err.problems]


def _definition_invalid(file: str | Path, said: Sentence) -> Issue:
    """A finding of `schema check` at a file of the definitions or of femkit's code: its file, then
    what is wrong there."""
    return Issue(severity="error", code="definition-invalid", subject=str(file),
                 sentence=say("{file}: {said}", file=Path(file), said=said))


def _machine_issues(root: Path) -> list[Issue]:
    """Each machine's table bound to what its domain's code gives it — the facts its conditions
    name, the values its requests take, the states the code reads (core.md § 7) — so a table
    lacking a state the code reads is refused here, before the code meets it: every binding femkit's
    start handed down, tables and bindings one to one — a table no binding is of, or a binding whose
    machine has no table, refused."""
    out: list[Issue] = []
    bound = {b.machine: b for b in states.bindings()}
    tables = catalogue.each(root, "states")
    out += [_definition_invalid(path, say("no code of femkit's is bound to the machine {name}: its facts are gathered "
                                          "by none", name=name))
            for name, path in tables.items() if name not in bound]
    out += [_definition_invalid(catalogue.state_file(root, name), say("femkit's code binds the machine {name}, whose "
                                                                      "table is not there", name=name))
            for name in bound if name not in tables]
    for name, binding in bound.items():
        if name in tables:
            try:
                states.load(tables[name], binding)
            except DefinitionError as exc:
                out += _issues(exc)
    return out


def _resource_issues(cat, root: Path) -> list[Issue]:
    """Each stage kind's resource table in the run layer's table, `jobs/tools.toml`, a table of the
    study's schema that holds a job's resources (definitions.md § 2.3; jobs.md § 1.3). Here, above
    both layers, as the definitions may not import `models`."""
    from femkit.models.study import Study
    from femkit.models.study import Resources
    out: list[Issue] = []
    for kind, row in cat.tools.kinds.items():
        held: Any = Study
        for step in row.resources.split("."):
            field = held.model_fields.get(step) if isinstance(held, type) and issubclass(held, BaseModel) else None
            held = next((c for c in classes(field.annotation) if isinstance(c, type)), None) if field else None
        if held is not Resources:
            out += _issues(DefinitionError(catalogue.located(root, "tools"), [(
                f"kinds.{kind}.resources", say("{table} is no table of a study's that holds a job's resources",
                                               table=row.resources))]))
    return out


def _schema_key_issues(cat, root: Path) -> list[Issue]:
    """The rows of each key a part's schema declares held to that schema, as `keys.toml` names it
    (definitions.md § 2.3; translation.md §§ 6.5, 8): each mesher's `[recipe]` rows to the mesh
    recipe's settings — none of a setting the schema does not hold, none of its settings left without
    a row — and each engine's map's rows of such a table, the study's numerics, to the keys and
    choices the schema declares, every key and choice with its row, but an element family that cannot
    build the space of the map's formulation's unknown, which has none (`engines.building`); a table
    naming a part's schema the
    registry holds none of, refused at its key. Here, above both layers, as the definitions may not
    import the schemas, which the registry hands."""
    from femkit.projects.schemas import PartFile
    parts, out, units = _registered().parts, [], Units(cat.units)
    for table, t in cat.keys.items():
        if t.declared != "schema":
            continue
        if t.part not in parts:
            out += _issues(DefinitionError(catalogue.located(root, "keys"), [(f"{table}.part", say(
                "{part} is no part's schema (they are: {parts})", part=t.part, parts=sorted(parts)))]))
            continue
        if t.rows == "mesher":                  # a mesher's rows, by each setting's name alone
            settings = {n for n in parts[t.part].model_fields if n not in PartFile.model_fields}
            for name, mesher in cat.meshers.items():
                problems = [(f"recipe.{key}", say("{key} is no setting of a mesh recipe (they are: {settings})", key=key,
                                                  settings=sorted(settings))) for key in mesher.recipe if key not in settings]
                problems += [("recipe", say("{key} has no row: what the mesher does with it", key=key))
                             for key in sorted(settings - set(mesher.recipe))]
                out += _issues(DefinitionError(catalogue.located(root, "meshers", name), problems)) if problems else []
            continue
        keys = engine_files.schema_keys(table, parts[t.part], t.field, t.joined, PartFile.model_fields)
        for name, m in cat.maps.items():
            f = cat.formulations.get(name.partition("/")[2])
            held = engine_files.building(keys, table, t, f.unknown.space) if f is not None else keys
            problems = engine_files.held_to(held, [(place, r) for place, r in m.rows() if place[0] == table], [], units)
            out += _issues(DefinitionError(catalogue.located(root, "maps", name), problems)) if problems else []
    return out


def _template_issues(cat) -> list[Issue]:
    """Each template is a project named bare — one step of the name rule — holding its project
    file (projects.md § 7). Here, above both layers, as the definitions may not import `projects`;
    each template's own check is `project check`'s."""
    return [_definition_invalid(folder, say("a template is a project named by one step of the name rule, holding "
                                            "{file}", file=PROJECT_FILE))
            for name, folder in cat.templates.items()
            if "/" in name or location.project_at(folder.parent, name) is None]


def _benchmark_issues(cat, ctx: Context) -> list[Issue]:
    """Each benchmark's project template passes `project check` where it can check without
    building its geometry, each of its studies — one per engine — solves the benchmark's
    formulation, and its reference names an observable of an observables part reading them, in that
    observable's dimension (models.md § 4.3). Here, above both layers, as the definitions may not
    import `models`."""
    from femkit.models import definitions
    from femkit.models.observables import KEY as OBSERVABLES_SCHEMA
    from femkit.models.physics import Physics
    from femkit.models.study import KEY as STUDY_SCHEMA, cites
    from femkit.projects import checking, door
    from femkit.projects.project import Project
    out: list[Issue] = []
    try:
        layouts.read(ctx.definitions)
    except DefinitionError:
        return out                    # no project opens until the layout loads; its own loading says why
    for fid, f in cat.formulations.items():
        for name, b in f.benchmarks.items():
            subject = f"formulations/{fid}.toml: benchmarks.{name}"

            def problem(said: Sentence) -> None:
                out.append(Issue(severity="error", code="benchmark-invalid", subject=subject,
                                 sentence=say("{subject}: {said}", subject=subject, said=said)))
            try:
                opened = door.open_project(Project(cat.templates[b.project].parent, b.project), ctx)
            except DefinitionError as exc:
                problem(exc.summary())
                continue
            c = checking.Checking.of(opened, ctx, definitions.defined(opened, ctx, compute=False))
            for finding in checking.findings(c):
                if finding.severity == "error":
                    problem(say("{file}: {key}: {said}", file=finding.file, key=finding.key or say("<file>"),
                                said=finding.sentence))
            study_kind, part_kind = opened.layout.kind_of(STUDY_SCHEMA), opened.layout.kind_of(OBSERVABLES_SCHEMA)
            studies = [p for p in opened.parts.values() if p.address.kind == study_kind and p.data is not None]
            if not studies:
                problem(say("its project {project} holds no study that loads", project=b.project))
                continue
            for study in studies:
                for step in study.data.steps.values():
                    physics = cites(c.opened, "physics", step.physics, type(step))
                    if physics is not None and isinstance(physics.data, Physics) and physics.data.formulation != fid:
                        problem(say("its study {study}'s step solves {solves}, not {formulation}",
                                    study=study.address.name, solves=physics.data.formulation, formulation=fid))
            read = {s.address.name for s in studies}
            units = {o: spec.unit for p in opened.parts.values() if p.address.kind == part_kind and p.data is not None
                     and read & set(p.data.studies) for o, spec in p.data.observables.items()}
            for observable, value in b.reference.items():
                if observable not in units:
                    problem(say("{key}: no observables part reading its studies gives such an observable",
                                key=f"reference.{observable}"))
                elif c.units.measure(value).dimension != c.units.unit(units[observable]).dimension:
                    problem(say("{key}: {unit} is not in the dimension of {its}", key=f"reference.{observable}",
                                unit=value.unit, its=units[observable]))
    return out


# ------------------------------------------------------------------ rendering

def _code(value: Any) -> str:
    """A value as the format pages write it, as Markdown code — documents, not sentences
    (core.md § 12): a name or a key as it is; any other value as its file writes it (`toml_line`)."""
    return f"`{value if isinstance(value, str) else toml_line(value)}`"


def _type_name(annotation: Any) -> str:
    name = " or ".join(_one_type(a) for a in alternatives(annotation))
    return f"{name}, optional" if optional(annotation) else name


def _one_type(annotation: Any) -> str:
    if values := allowed(annotation):                            # a Literal's values, text or not
        return " \\| ".join(_code(a) for a in values)
    if (item := items_of(annotation)) is not None:
        return f"list of {_type_name(item)}"
    if (value := values_of(annotation)) is not None:
        return f"table of {_type_name(keys_of(annotation))} → {_type_name(value)}"
    if isinstance(annotation, type) and issubclass(annotation, enum.Enum):
        return " \\| ".join(_code(m.value) for m in annotation)
    if isinstance(annotation, type) and issubclass(annotation, Model):
        return f"[{annotation.__name__}](#{annotation.__name__.lower()})"
    return {str: "text", int: "integer", float: "number", Decimal: "number", bool: "boolean", Path: "path"}.get(
        annotation, getattr(annotation, "__name__", str(annotation)))


def _default(field: FieldInfo) -> str:
    if field.is_required():
        return "required"
    if field.default_factory is not None:
        value = field.default_factory()
    else:
        value = field.default
    if value is None or value is PydanticUndefined:
        return "—"
    if isinstance(value, Model):
        return "see table"
    return _code(toml_line(value)) if value not in ([], {}) else "empty"   # as the file writes it


def _nested(annotation: Any) -> list[type[Model]]:
    """The models a field holds: as itself, as a list's items or a table's values."""
    if annotation is None:
        return []
    return [*classes(annotation), *_nested(items_of(annotation)), *_nested(values_of(annotation))]


def _cell(text: str) -> str:
    return html.escape(text, quote=False).replace("|", "\\|")


#: A citation in a docstring: a parenthesised list of the documents and sections it rests on, the
#: developer's (core.md § 2: "`doc` is the developer's"; docs/README.md § 3.1, M5).
CITATION = re.compile(r"\s*\((?:[^()]|\([^()]*\))*?(?:\.md\b|§)(?:[^()]|\([^()]*\))*\)")


def uncited(doc: str | None) -> str:
    """A model's docstring as a person reads it on a format page: its words on one line, without
    the citations a developer reads it by."""
    return CITATION.sub("", " ".join((doc or "").split()))


def render_model(model: type[Model], seen: set) -> list[str]:
    if model in seen:
        return []
    seen.add(model)
    doc = uncited(model.__doc__)
    lines = [f"## {model.__name__}", ""] + ([doc, ""] if doc else [])
    lines += ["| key | type | default | meaning |", "|---|---|---|---|"]
    nested: list[type[Model]] = []
    for name, field in model.model_fields.items():
        extra = field_extras(field)
        meaning = _cell(described(field))   # never its `doc`, the developer's: the person reads these pages
        if "unset" in extra:
            meaning += f". When unset: {_cell(extra['unset'])}"
        if "ref" in extra:
            target = extra["ref"]
            names = target if isinstance(target, str) else ", ".join(f"its {k}s: {v}" for k, v in target.items())
            meaning += f". Refers by name to {_cell(names)}"
        if "quantity" in extra:
            meaning += f". {QUANTITIES[extra['quantity']].sentence.capitalize()}"
        if "placeholders" in extra:
            meaning += ". Placeholders: " + ", ".join("`{%s}`" % p for p in extra["placeholders"])
        lines.append(f"| {_code(field.alias or name)} | {_type_name(field.annotation)} | {_default(field)} | {meaning} |")  # the key as written
        nested += _nested(field.annotation)
    lines.append("")
    for sub in nested:
        lines += render_model(sub, seen)
    return lines


#: A format page's first line, above its title (definitions.md § 2.3).
NOTICE = "*Generated by `femkit schema docs` from femkit's definitions; never edited by hand.*"


def render_page(name: str, root: Path) -> str:
    """The format page ``name``: its first line saying `schema docs` generated it, then what it
    renders from the declarations under ``root``, the context's folder of definitions, then each
    model's fields."""
    title, describes, models, declared = pages()[name]
    rendered = declared(root)
    authority = "the declarations and the schema models are" if rendered else "the schema models are"
    lines = [
        NOTICE, "",
        f"# {title}", "",
        "**Role:** format page",
        "**Status:** generated by `femkit schema docs` — do not edit",
        f"**Authority:** none of its own; {authority} the authority for {describes}",
        "",
        *rendered,
    ]
    seen: set = set()
    for model in models:
        lines += render_model(model, seen)
    return "\n".join(lines).rstrip() + "\n"


# ------------------------------------------------------------------ declared structures

def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    """A Markdown table of ``rows`` under ``header``, each cell escaped as a cell is."""
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header),
            *("| " + " | ".join(_cell(c) for c in row) + " |" for row in rows), ""]


def _shown(value: Any) -> str:
    """A declared value in a cell: a text as written, without the citations a developer reads it by;
    a yes or no; a list's items, each so; anything else as its file writes it."""
    if value is None:
        return "—"
    if isinstance(value, str):
        return uncited(value) or "—"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, (list, tuple)):
        return ", ".join(_shown(v) for v in value) or "—"
    if isinstance(value, dict):
        return "; ".join(f"{k}: {_shown(v)}" for k, v in value.items()) or "—"
    return _code(toml_line(value))


def _entries(entries: dict[str, Model], key: str) -> list[str]:
    """A table of declared entries of one model, each by its name in the column ``key``, a column
    for each of the model's keys, as its file writes them; none where there is no entry."""
    if not entries:
        return []
    model = type(next(iter(entries.values())))
    names = list(model.model_fields)
    return _table([key, *(model.model_fields[n].alias or n for n in names)],
                  [[_code(name), *(_shown(getattr(entry, n)) for n in names)] for name, entry in entries.items()])


def render_types(root: Path) -> list[str]:
    """The catalogue's one list of the types of shipped definition, in the order they load, each
    with where its files are and its model (definitions.md § 2.1)."""
    rows = [[_code(kind.name), kind.metadata['files'],
             f"[{model.__name__}](#{model.__name__.lower()})" if (model := kind.metadata["model"]) else
             "a project's parts"] for kind in fields(catalogue.Catalogue)]
    return ["## The types, in the order they load", "",
            "Each type of shipped definition, in the order the catalogue loads them, each after every type it "
            "reads: where its files lie under `femkit/data/`, and the model each file is read by — a template "
            "is a project, read by the models of a project's parts.", "",
            *_table(["type", "its files", "its model"], rows)]


def render_home(root: Path) -> list[str]:
    """femkit's home as `home.toml` declares it (config.md § 2): the variable that names it, its
    default, each of its folders, and each folder femkit uses inside them, with what each holds."""
    rule = homerule.load(root)
    tops = homerule.HomeFolders.model_fields
    inside = homerule.InsideFolders.model_fields
    places = rule.inside.model_dump()
    rows = [[_code(name), f"<home>/{place}/", tops[name].description]
             for name, place in rule.folders.model_dump().items()]
    rows += [[_code(name), f"<home>/{getattr(rule.folders, held['folder'])}/{held['place']}/",
              inside[name].description] for name, held in places.items()]
    listed = ", ".join(_code(f) for f in rule.every_file)
    return ["## Its folders", "",
            f"The home is the folder `{rule.variable}` names, else `~/{rule.default}`. Every folder femkit uses "
            f"in it lies at its place below; code takes each by its name. `config path` lists every file of "
            f"{listed}, and the top level of each other folder.", "",
            *_table(["folder", "its place", "what it holds"], rows)]


def render_files(root: Path) -> list[str]:
    """Every file of a stage's folder, a job's folder and a run, as the jobs domain's catalogue,
    `jobs/files.toml`, declares it (jobs.md § 1.1): where it lies, who writes and reads it, whether
    a run takes a copy of it; and what the run script says when it stops."""
    declared = layout.read(root)
    return ["## Every file", "",
            "Each file of a stage folder, a job folder and a run, by its role: its name, where it lies, "
            "who writes and reads it, whether a run writes it while it runs, whether a run takes a copy of it "
            "from its folder as it opens, and what it holds.", "",
            *_entries(declared.files, "role"),
            "## What the run script and job.sh say when they stop", "",
            *_table(["reason", "it says"], [[_code(r), said] for r, said in declared.stops.items()])]


def render_layout(root: Path) -> list[str]:
    """The project's layout as `project/layout.toml` declares it (projects.md § 4): its sections, each
    part kind, each folder that holds no part with what is formed in it, and each object type."""
    declared = layouts.read(root)
    return ["## The project's layout", "",
            "Where each part of a project lies, as femkit's layout declares it. The sections, in their order: "
            + ", ".join(declared.sections) + f". A removed project goes to the projects root's "
            f"`{declared.trash}/`, and femkit's demos lie in its `{declared.demos}/`.", "",
            "### Part kinds", "", *_entries(declared.kinds, "kind"),
            "### Folders that hold no part", "", *_entries(declared.folders, "folder"),
            "### Objects inside a part", "", *_entries(declared.objects, "object")]


def render_machines(root: Path) -> list[str]:
    """Each state machine femkit observes from facts, one table of `femkit/data/states/` (core.md
    § 7): the one list of them, each with the module that gathers its facts; then each machine
    whole — its states with the rule that gives each, in order, what each allows and does, its
    tasks, and its refusals."""
    bound = _registered().bound
    tables = catalogue.load_states(root)
    out = ["## Every machine", "",
           "Each table of `femkit/data/states/`: the machine, what a report calls its subject beside subjects of "
           "other kinds, and the module whose code gathers the facts its rules read. Each machine follows whole "
           "below.", "",
           *_table(["machine", "its label", "its facts gathered by"],
                   [[f"[{name}](#{markdown.anchor(name)})", t.label or "—", _code(bound.get(name, '—'))]
                    for name, t in tables.items()])]
    for name, t in tables.items():
        rules: dict[str, list[str]] = {}
        for rule in t.rules:                  # in order: the first that holds gives the state
            rules.setdefault(rule.state, []).append(_code(rule.when))
        out += [f"## {name}", "", f"`femkit/data/states/{name}.toml`"
                + (f"; past its own states, a subject is in `{t.past}`'s" if t.past else "") + ".", ""]
        out += _table(["state", "observed when", "it means", "it allows", "femkit does", "its word"],
                      [[_code(state), " or ".join(rules.get(state, [])) or "—", uncited(said),
                        ", ".join(_code(a) for a in t.actions.get(state, {})) or "—",
                        ", ".join(_code(d) for d in (t.does or {}).get(state, [])) or "—",
                        (t.shows or {}).get(state) or "—"] for state, said in t.states.items()])
        if t.tasks:
            out += ["Its tasks:", "", *_entries(t.tasks, "task")]
        if t.refuses:
            out += ["Its refusals:", "", *_entries(t.refuses, "state")]
    return out


# ------------------------------------------------------------------ schema docs

class DocsOutcome(Outcome):
    written: list[str] = Field(default_factory=list, description="files written")
    removed: list[str] = Field(default_factory=list, description="files removed from docs/formats/ and "
                                                                 "frontend/src/generated/, which it no longer writes",
                               json_schema_extra={"doc": "definitions.md § 2.3"})

    @property
    def report(self) -> view.Report:
        if not self.written and not self.removed:
            return view.Report(blocks=[view.Text(text=reports.line(SCHEMA_DOCS, "current"))])
        blocks: list = []
        for line, column, files in (("wrote", "written", self.written), ("removed", "removed", self.removed)):
            if files:
                blocks += [view.Text(text=reports.line(SCHEMA_DOCS, line, files=say(count(len(files), "file")))),
                           view.Table.of(DocsOutcome, [{column: p} for p in files], column)]
        return view.Report(blocks=blocks)


def generated_dir() -> Path:
    """The page's generated inputs' folder, `frontend/src/generated/` (web.md § 3): one of the two
    folders `schema docs` owns whole (`owned`), which git never keeps (definitions.md § 2.3)."""
    return build.source_dir() / "src" / "generated"


def owned() -> tuple[Path, ...]:
    """The two folders `schema docs` owns whole, the format pages' and the page's generated inputs': a
    file there that it no longer writes is removed, as a step of its plan (definitions.md § 2.3)."""
    return formats_dir(), generated_dir()


def schemas_file() -> Path:
    """The page's schemas, from which `web build` writes its types (web.md § 8.7)."""
    return generated_dir() / "schemas.json"


def page_schemas() -> str:
    """Every model the page reads — the vocabulary of core/view.py and core/actions.py, the models of
    core/operations.py and core/eventlog.py, every registered operation's result, the page
    declaration — as one JSON schema, in the form the server writes them."""
    from pydantic.json_schema import models_json_schema
    vocabulary = [m for module in (view, actions, operations, eventlog) for m in vars(module).values()
                  if isinstance(m, type) and issubclass(m, Model) and m.__module__ == module.__name__]
    results = {op.result for op in _registered().operations.values()}
    models = sorted({*vocabulary, *results, page.Page}, key=lambda m: (m.__module__, m.__qualname__))
    names = [m.__name__ for m in models]
    if len(set(names)) != len(names):     # the page names a type by its model's name: one each
        raise ValueError(f"two models the page reads share a name: {sorted({n for n in names if names.count(n) > 1})}")
    _, schema = models_json_schema([(m, "serialization") for m in models], title="femkit")

    def untitled(node):
        """Only a definition keeps its title: a titled property would become a type of its own.
        The keys of `properties` and `$defs` are names, never the keyword: a field named `title`
        stays."""
        if isinstance(node, list):
            return [untitled(v) for v in node]
        if not isinstance(node, dict):
            return node
        return {k: {name: untitled(s) for name, s in v.items()} if k in ("properties", "$defs") else untitled(v)
                for k, v in node.items() if k != "title"}

    defs = {name: {**untitled(d), "title": d.get("title", name)} for name, d in schema["$defs"].items()}
    return json_text({"title": "femkit", "$defs": defs})


def icons_file() -> Path:
    """The icons the page declaration names, as one module the page imports (web.md § 8.7)."""
    return generated_dir() / "icons.ts"


def page_icons(root: Path) -> str:
    """Every icon the page declaration under ``root`` names (`page.icons`) imported from the icon set
    by its component's name, and keyed by the name the declaration uses."""
    names = page.icons(page.load(_registered().page, root))
    component = {n: "".join(part.capitalize() for part in n.split("-")) + "Icon" for n in names}  # never a global's name
    lines = ["// generated by `femkit schema docs` from femkit/data/web/page.toml -- do not edit",
             "import { " + ", ".join(sorted(set(component.values()))) + " } from \"lucide-react\";", "",
             "export const icons = {"] + [f"  {json.dumps(n)}: {component[n]}," for n in names] + ["} as const;", ""]
    return "\n".join(lines)


def tokens_file() -> Path:
    """The page's design tokens, as one stylesheet the page imports first (web.md § 10.1)."""
    return generated_dir() / "tokens.css"


def page_tokens(root: Path) -> str:
    """Every value of the theme under ``root`` as a custom property, and the declaration's words
    bound to their tokens (`page.tokens`)."""
    return page.tokens(themes.load(root), page.load(_registered().page, root))


def bundle_file() -> Path:
    """What the bundle carries before any token — the gate, the mark, the addresses, the attribute
    naming the scheme chosen, the digest it is built from and what it says where its server answers
    another — as one file the page and its build read (web.md §§ 5, 8.1, 9.1)."""
    return generated_dir() / "bundle.json"


def page_bundle(root: Path) -> str:
    """The declaration's part under ``root`` the bundle carries before any token, and the digest of the
    declaration and the page's schemas (`page.bundle`), as JSON."""
    declared = page.load(_registered().page, root)
    return json_text(page.bundle(declared, page_schemas()), ordered=True)


def mark_file() -> Path:
    """The page's mark, the file the page ships and its icon (web.md § 10.2)."""
    return build.source_dir() / "public" / "mark.svg"


def logo_file() -> Path:
    """femkit's one logo: the README's and the repository's, the source of the page's mark."""
    return paths.checkout() / "docs" / "assets" / "femkit.svg"


def generated(ctx: Context) -> dict[Path, str]:
    """Every file `schema docs` writes, by its path, with the text the definitions under ``ctx`` give
    it now (definitions.md § 2.3): each format page; the page's generated inputs — its schemas, its
    icons, its tokens, its bundle, and its mark, femkit's one logo — from its declaration and theme;
    and the install script's data (envs.md § 8)."""
    root = ctx.definitions
    wanted = {formats_dir() / f"{name}.md": render_page(name, root) for name in pages()}
    wanted[schemas_file()] = page_schemas()
    wanted[icons_file()] = page_icons(root)
    wanted[tokens_file()] = page_tokens(root)
    wanted[bundle_file()] = page_bundle(root)
    wanted[mark_file()] = read_text(logo_file())
    wanted[paths.checkout() / control.SCRIPT_DATA] = control.script_data(ctx)
    return wanted


def _stale(ctx: Context) -> dict[str, str | None]:
    """file, from the checkout -> what `schema docs` makes of it now: its text, for each file it
    writes (`generated`) that differs from what is there, a file not there among them; none, for each
    file of a folder it owns whole that it no longer writes, which it removes (`owned`) — in the
    order of their paths. Rendered once in an invocation (api.md § 2.4): its plan and the basis it
    rests on read one answer, and its apply observes again with a fresh context (§ 3)."""
    def stale() -> dict[str, str | None]:
        wanted = generated(ctx)
        out: dict[str, str | None] = {str(path.relative_to(paths.checkout())): body
                                      for path, body in wanted.items() if read_text(path) != body}
        for folder in owned():
            left = sorted(folder.rglob("*")) if folder.is_dir() else []
            out |= {str(path.relative_to(paths.checkout())): None for path in left
                    if (path.is_file() or path.is_symlink()) and path not in wanted}
        return dict(sorted(out.items()))
    return ctx.cached("schema docs", stale)


def _digests(stale: dict[str, str | None]) -> dict[str, str | None]:
    """Each file the plan changes, by its path from the checkout, with the SHA-256 of what it writes
    there, or none where it removes it."""
    return {name: persist.digest(body) if body is not None else None for name, body in stale.items()}


@operation(SCHEMA_DOCS, result=DocsOutcome, subject=lambda req: [DOCS_SUBJECT])
class SchemaDocs:
    """Write the format pages, the web page's generated inputs and the install script's data from femkit's
    definitions, only where they differ. A file it no longer writes in docs/formats/ or
    frontend/src/generated/ is removed."""

    def plan(self, req: DocsRequest, ctx: Context) -> Plan:
        """A step for each file that differs from what the definitions give now, and for each file of
        the folders it owns whole that it no longer writes, by its path from the checkout; and what
        each step leaves there, held — the SHA-256 of what it writes, or none where it removes the
        file — so a plan that runs this one within its own knows what its files will be before they
        are written (`web build`, web.md § 3)."""
        stale = _stale(ctx)
        steps = tuple(Step(id=name, describe=f"write {text.path(paths.checkout() / name)}" if body is not None
                           else f"remove {text.path(paths.checkout() / name)}: no longer written")
                      for name, body in stale.items())
        return Plan(steps=steps, holds={"sha256": _digests(stale)})

    def observe(self, req: DocsRequest, ctx: Context) -> dict:
        """The files that differ from what the definitions give now, and those of the folders it owns
        whole that it no longer writes, each with what the plan leaves there: what it changes."""
        return {"stale": _digests(_stale(ctx))}

    def apply(self, plan: Plan, ctx: Context, observer) -> DocsOutcome:
        files = _stale(ctx)
        written: list[str] = []
        removed: list[str] = []

        def do(step: Step, where):
            path = paths.checkout() / step.id
            if files[step.id] is None:
                persist.remove(path)
                removed.append(str(path))
            else:
                written.append(str(atomic_write_text(path, files[step.id])))
            return "done", None

        status, log = run_steps(plan, ctx, observer, do)
        return DocsOutcome(plan=plan, status=status, log=str(log), written=written, removed=removed)
