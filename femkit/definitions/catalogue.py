"""Load every shipped definition (definitions.md § 2.2).

Loading reads only definition files: it probes nothing and starts nothing. Every loader reads
under the folder of definitions it is handed — an operation's, `ctx.definitions` (api.md § 2.4):
femkit's shipped folder, or a test's own copy — and every loader it calls, under the same folder.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any, Callable, Mapping

from femkit.core import persist, view
from femkit.core.dirs import CONTROL, HOME_RULE, checkout
from femkit.core.homerule import HomeRule
from femkit.core.locks import SUBJECT
from femkit.core.operations import Context
from femkit.core import commandline, homerule, states
from femkit.core.commandline import CommandLine
from femkit.core.schema import DefinitionError, key_path, load_toml, render, validate
from femkit.core.states import StateTable
from femkit.core.units import UnitTable, Units
from femkit.engines import registered
from femkit.definitions.dispersion import Dispersion
from femkit.definitions.formulations import FormulationDefinition, StepKind, StepKindList
from femkit.definitions.groups import Group, Groups
from femkit.definitions.importers import Importer, TableRecord, property_of
from femkit.definitions.meshers import ConverterDefinition, MesherDefinition, plan as plan_of
from femkit.definitions.places import PlaceKind, PlaceList
from femkit.definitions.programs import OUTSIDE, Program, ProgramList, is_path
from femkit.definitions.properties import Property, PropertyList
from femkit.definitions.stages import Artifact, ArtifactList, Stages
from femkit.engines.stages import documents
from femkit.schedulers import readers as scheduler_readers
from femkit.definitions.models import (ControlDefinition, EnvironmentDefinition, ManagerKind, Naming, ProcessStart,
                                       SchedulerKind, WhereTable, WhereWords)
from femkit.definitions.requests import SCHEMA_CHECK


class CatalogueError(DefinitionError):
    """Several shipped files that do not load: every file's problems, each named from ``root``,
    the folder of definitions they were read under (core.md § 9)."""

    def __init__(self, errors: list[DefinitionError], root: Path):
        self.errors = errors
        super().__init__(
            root,
            [(f"{Path(e.file).relative_to(root) if Path(e.file).is_relative_to(root) else e.file}"
              f":{p.where}", p.reason) for e in errors for p in e.problems],
            (view.command(SCHEMA_CHECK),),
        )


def shipped(file: Path, read: Callable[[Path], Any] = persist.read_text) -> Any:
    """A shipped file's text — or, read with `persist.read_bytes`, its bytes; one that is not
    there, or does not read, is refused, naming it."""
    try:
        held = read(file)
    except OSError as exc:
        raise DefinitionError(file, [("", f"does not read: {exc.strerror}")]) from None
    if held is None:
        raise DefinitionError(file, [("", "is not there")])
    return held


def control_files(root: Path) -> tuple[Path, Path]:
    """The control environment's two files under ``root``, as the catalogue's one list names them
    (`Catalogue.control`): the channel order every environment is solved with, and the control
    environment's packages (definitions.md § 3)."""
    channels, packages = (root / name for name in _files("control").split(", "))
    return channels, packages


def control_digest(root: Path) -> str:
    """What the install script's stamp holds: the SHA-256 of both files, channels first (envs.md § 7.2)."""
    return persist.digest(b"".join(shipped(file, persist.read_bytes) for file in control_files(root)))


def load_control(root: Path) -> ControlDefinition:
    """channels.txt is taken line by line as it stands, as the install script reads it; in
    control.txt, blank lines and `#` comments are skipped, as conda skips them."""
    channels_file, packages_file = control_files(root)
    channels = shipped(channels_file).splitlines()
    packages = [line.strip() for line in shipped(packages_file).splitlines()
                if line.strip() and not line.lstrip().startswith("#")]
    try:
        return validate(ControlDefinition, {"channels": channels, "dependencies": packages}, packages_file.parent)
    except DefinitionError as exc:                         # each problem named by the file it is in
        files = {"channels": channels_file, "dependencies": packages_file}
        found: dict[Path, list[tuple[str, str]]] = {}
        for where, why in exc.problems:
            found.setdefault(files.get(where.split(".")[0].split("[")[0], packages_file.parent), []).append((where, why))
        errors = [DefinitionError(file, problems) for file, problems in found.items()]
        raise (errors[0] if len(errors) == 1 else CatalogueError(errors, root)) from None


def load_managers(root: Path) -> dict[str, ManagerKind]:
    return _load_dir(root, "managers", ManagerKind)


def load_process(root: Path) -> ProcessStart:
    """How every process femkit starts for an environment begins (envs.md § 4.4)."""
    return load_toml(located(root, "process"), ProcessStart)


def process(ctx: Context) -> ProcessStart:
    """The clean start, loaded once per invocation."""
    return _cached(ctx, "process")


def load_naming(root: Path) -> Naming:
    """Every environment's name with the package manager (envs.md § 1)."""
    return load_toml(located(root, "naming"), Naming)


def naming(ctx: Context) -> Naming:
    """The naming rule, loaded once per invocation."""
    return _cached(ctx, "naming")


def managed_by(rule: Naming, name: str) -> str:
    """The name the package manager knows the environment ``name`` by, under ``rule``: the control
    environment's, `femkit`, or every other's, `femkit-<name>` (envs.md § 1)."""
    return rule.control if name == CONTROL else render(rule.other, {"name": name})


def managed(ctx: Context, name: str) -> str:
    """The name the package manager knows the environment ``name`` by (envs.md § 1) — the one rule,
    `naming.toml`'s, which every command that creates, asks for or enters an environment reads."""
    return managed_by(naming(ctx), name)


def load_schedulers(root: Path) -> dict[str, SchedulerKind]:
    """Every scheduler kind, each with commands or probe roles checked against its reader in
    `femkit/schedulers/` (jobs.md § 7): a kind without one, or naming roles it does not read, is refused."""
    kinds, errors = _load_dir(root, "schedulers", SchedulerKind), []
    for name, kind in kinds.items():
        module, file = scheduler_readers(name), located(root, "schedulers", name)
        if module is None and (kind.commands or kind.probe):
            errors.append(DefinitionError(file, [("", f"no reader in femkit/schedulers/ reads the {name} kind's "
                                                      "commands")]))
        elif module is not None and set(kind.probe) != set(module.PROBES):
            errors.append(DefinitionError(file, [("probe", f"its reader reads the roles {', '.join(module.PROBES)}")]))
    if errors:
        raise CatalogueError(errors, root)
    return kinds


def load_units(root: Path) -> UnitTable:
    return load_toml(located(root, "units"), UnitTable)


def load_formulations(root: Path) -> dict[str, FormulationDefinition]:
    """Every formulation, its units read by the unit table, its places by the vocabulary of places,
    its step kinds by their list, its properties by the property list and its benchmarks'
    projects among the project templates (models.md § 4; materials.md § 1)."""
    return _load_dir(root, "formulations", FormulationDefinition,
                     {"units": Units(load_units(root)), "places": frozenset(load_places(root)),
                      "templates": load_templates(root),
                      **_names("kinds", lambda: load_step_kinds(root)),
                      **_names("properties", lambda: load_properties(root))})


def _names(key: str, load: Callable[[], Any]) -> dict[str, frozenset[str]]:
    """``{key: the names ``load`` declares}``, what another file's validation context checks its
    references by; nothing while that file does not load — its own loading says why, once."""
    return {k: frozenset(loaded) for k, loaded in _loaded(key, load).items()}


def _loaded(key: str, load: Callable[[], Any]) -> dict[str, Any]:
    """``{key: what ``load`` loads}``, what another file's validation context checks it by; nothing
    while that file does not load — its own loading says why, once."""
    try:
        return {key: load()}
    except DefinitionError:
        return {}


CUDA_SUFFIX = "-cuda"  # a definition's CUDA environment is named after it with this (definitions.md § 4.5)


def environment_context() -> dict:
    """What an environment definition's validators are given beside its file (core.md § 2): the
    registered engines, each with the reader IDs it registers."""
    return {"engines": registered()}


def load_environments(root: Path) -> dict[str, EnvironmentDefinition]:
    """Every environment: one per definition, built without CUDA, and a second, `<name>-cuda`,
    for a definition with a [cuda] part (definitions.md § 4.5)."""
    found = _load_dir(root, "environments", EnvironmentDefinition, environment_context())
    taken = {name: f"{CONTROL!r} names the control environment (control.txt)" for name in found if name == CONTROL}
    taken |= {name: f"{name!r} is no environment name: a letter or digit, then letters, digits, '.', '_' or '-' — "
                    "it names the environment's lock and folders" for name in found if not SUBJECT.fullmatch(name)}
    taken |= {name: f"a name ending in {CUDA_SUFFIX!r} is a definition's CUDA environment"
              for name in found if name.endswith(CUDA_SUFFIX)}
    engines: dict[str, list[str]] = {}
    for name, definition in found.items():                 # one refused for its name declares nothing
        if definition.engine is not None and name not in taken:
            engines.setdefault(definition.engine, []).append(name)
    clash = {name: ("engine", f"{' and '.join(names)} both declare the engine {engine}: an engine names one "
                              "environment") for engine, names in engines.items() if len(names) > 1 for name in names}
    projects = [name for name, d in found.items() if d.projects and name not in taken]
    clash |= {name: ("projects", f"{' and '.join(projects)} both take the packages projects declare: a project's "
                                 "scripts run in one environment") for name in projects if len(projects) > 1}
    if taken or clash:
        raise CatalogueError([DefinitionError(located(root, "environments", name), [("", why)])
                              for name, why in taken.items()]
                             + [DefinitionError(located(root, "environments", name), [held])
                                for name, held in clash.items() if name not in taken], root)
    out = {}
    control = load_control(root).dependencies if any(d.control_packages for d in found.values()) else []
    for name, definition in found.items():
        out[name] = definition.built(cuda=False)
        if definition.control_packages:  # femkit's own libraries, by reference (definitions.md § 4.7)
            built = out[name]
            out[name] = built.model_copy(update={"packages": built.packages.model_copy(
                update={"conda": [*control, *built.packages.conda]})})
        if definition.cuda is not None:
            out[name + CUDA_SUFFIX] = definition.built(cuda=True)
    return dict(sorted(out.items()))


def environments(ctx: Context) -> dict[str, EnvironmentDefinition]:
    """Every environment, loaded once per invocation: what observing one needs, and nothing
    else's loading — a formulation that does not load leaves the environments' commands
    working."""
    return _cached(ctx, "environments")


def _engines(envs: dict[str, EnvironmentDefinition]) -> dict[str, str]:
    """Each engine ``envs`` declare, by its name, with the environment whose definition declares it."""
    return dict(sorted((env.engine, name) for name, env in envs.items()
                       if env.engine is not None and not name.endswith(CUDA_SUFFIX)))


def load_engines(root: Path) -> dict[str, str]:
    """Each engine `study prep --engine` may name, with the environment it resolves to (`engines`),
    read from the environments' files under ``root``."""
    return _engines(load_environments(root))


def engines(ctx: Context) -> dict[str, str]:
    """Each engine `study prep --engine` may name, with the environment it resolves to: the engine
    environment whose definition declares it — one alone, two declaring one refused when they load
    (definitions.md § 2.2; framework.md § 5)."""
    return _engines(environments(ctx))


def with_gpus(ctx: Context, name: str, gpus: int) -> str | None:
    """The environment ``name`` runs as where ``gpus`` are asked (definitions.md § 4.5): itself
    with none; with any, its CUDA environment, `<name>-cuda` — None where its definition has no
    CUDA part. The one home of the twin by GPUs: a job's (jobs.md § 3, step 4), the one a GPU
    validate names (envs.md § 5)."""
    if gpus <= 0:
        return name
    twin = name + CUDA_SUFFIX
    return twin if twin in environments(ctx) else None


def control(ctx: Context) -> ControlDefinition:
    """The channel order and the control environment's packages, loaded once per invocation."""
    return _cached(ctx, "control")


def managers(ctx: Context) -> dict[str, ManagerKind]:
    """The manager kinds, loaded once per invocation."""
    return _cached(ctx, "managers")


def load(ctx: Context) -> Catalogue:
    """The shipped catalogue, every type loaded once per invocation (api.md § 2.4) — each by the
    one cached loader its own reader shares — or every problem with every file."""
    return ctx.cached("catalogue", lambda: _whole(lambda kind: _cached(ctx, kind), ctx.definitions))


def _cached(ctx: Context, kind: str) -> Any:
    """One type of shipped definition, by its field of `Catalogue`, loaded once per invocation
    under the context's definitions (definitions.md § 2.2)."""
    return ctx.cached(f"definitions/{kind}", lambda: _loader(kind)(ctx.definitions))


def declared(ctx: Context, kind: str) -> Any:
    """One type of shipped definition by its name in the catalogue, loaded once per invocation —
    what a filler type's `declarations` names (workflow.md § 2.1)."""
    if kind not in {f.name for f in fields(Catalogue)}:
        raise KeyError(f"{kind!r} is no type of shipped definition")
    return _cached(ctx, kind)


def _files(kind: str) -> str:
    """Where one type of shipped definition's files are, by its name in the catalogue, as its one
    list declares it (`Catalogue`, its `files`; definitions.md § 2.1)."""
    return next(f.metadata["files"] for f in fields(Catalogue) if f.name == kind)


def located(root: Path, kind: str, name: str | None = None) -> Path:
    """Where one type of shipped definition lies under ``root``, by its name in the catalogue, as
    the catalogue's one list says (`Catalogue`, its `files`): its file, or its folder for a type
    held one to a file — or, given ``name``, that definition's file in its folder (definitions.md
    § 2.1). Every loader finds its files here, holding no path of its own."""
    files = _files(kind)
    if name is None:
        return root / (files.split("/<", 1)[0] if "/<" in files else files)
    folder, _, pattern = files.partition("/<")
    return root / folder / (name + pattern.partition(">")[2])


def _loader(kind: str) -> Callable[[Path], Any]:
    """The loader of one type of shipped definition, by its field of `Catalogue`."""
    return next(f.metadata["load"] for f in fields(Catalogue) if f.name == kind)


def schedulers(ctx: Context) -> dict[str, SchedulerKind]:
    """The scheduler kinds, loaded once per invocation; they need no engine registry."""
    return _cached(ctx, "schedulers")


def load_where(root: Path) -> dict[str, WhereWords]:
    """What each place a process runs says, by its name (envs.md § 6.2)."""
    return dict(load_toml(located(root, "where"), WhereTable).root)


def where(ctx: Context) -> dict[str, WhereWords]:
    """What each place a process runs says, loaded once per invocation: what to do after a killed
    install step there, and bootstrap's warning (envs.md § 6.2)."""
    return _cached(ctx, "where")


def _environment_names(root: Path) -> set[str]:
    """Every environment's name, what a definition naming one is checked by: each file's, and its
    CUDA twin's, while the environments do not load — their own loading says why, once."""
    try:
        return set(load_environments(root))
    except CatalogueError:
        return {n for p in each(root, "environments") for n in (p.stem, p.stem + CUDA_SUFFIX)}


def _of_the_checkout(module: str) -> bool:
    """Whether ``module`` is one of femkit's checkout: a package's folder, or a file of one."""
    where = checkout().joinpath(*module.split("."))
    return (where / "__init__.py").is_file() or where.with_suffix(".py").is_file()


def load_programs(root: Path) -> dict[str, Program]:
    """Every femkit program that runs inside an environment (envs.md § 4.4; workflow.md § 2.1):
    each in an environment that exists, its module one of the checkout; each a stage's job runs,
    and each module it runs with, a file of `femkit/engines/` but the one path outside it the rule
    admits."""
    return dict(load_toml(located(root, "programs"), ProgramList,
                          {"environments": _environment_names(root), "modules": _of_the_checkout,
                           "engines": lambda path: program_source(path).is_file()}).root)


def programs(ctx: Context) -> dict[str, Program]:
    """The programs that run inside an environment, loaded once per invocation."""
    return _cached(ctx, "programs")


def program_source(path: str) -> Path:
    """Where a program a stage's job runs lies, by its path (workflow.md § 2.1): under
    `femkit/engines/`, but the one path the rule admits, from the femkit package."""
    package = Path(documents.__file__).resolve().parent.parent.parent
    return package / path if path == OUTSIDE else package / "engines" / path


def stage_programs(root: Path) -> frozenset[str]:
    """femkit's programs a stage's job runs, by their paths (workflow.md § 2.1): the keys of
    `programs.toml` that are paths; none while it does not load — its own loading says why."""
    held = _loaded("programs", lambda: load_programs(root)).get("programs")
    return frozenset(n for n in (held or {}) if is_path(n))


def load_artifacts(root: Path) -> dict[str, Artifact]:
    """The artifact types (workflow.md § 2.2), each opened in an environment that exists."""
    return dict(load_toml(located(root, "artifacts"), ArtifactList, {"environments": _environment_names(root)}).root)


def artifacts(ctx: Context) -> dict[str, Artifact]:
    """The artifact types, loaded once per invocation."""
    return _cached(ctx, "artifacts")


def load_stages(root: Path, parts: dict[str, list[str]] | None = None,
                operations: Mapping[str, type] | None = None) -> Stages:
    """The stage kinds, the conceptual steps, the filler types, the jobs and the closing step
    (workflow.md §§ 2.1, 5): each environment, artifact type, document and program the kinds name
    one that exists; and, given ``parts`` — the project layout's part kinds, each with the files
    every part of it holds by a fixed name, as the layout's one reader reads it — each part a kind
    brings one the layout declares; given ``operations`` — each registered operation's request
    model by its name — the closing step's operation one of them, whose request has each field it
    fills. The layout's model and reader are the projects domain's, and the operations the
    registry's, above this one, so `schema check` gives them (definitions.md §§ 2.2, 2.3)."""
    return load_toml(located(root, "stages"), Stages,
                     {"environments": _environment_names(root), **_names("artifacts", lambda: load_artifacts(root)),
                      "programs": stage_programs(root), "documents": frozenset(documents.SHAPES),
                      "types": frozenset(f.name for f in fields(Catalogue)),
                      **({"parts": parts} if parts is not None else {}),
                      **({"operations": operations} if operations is not None else {})})


def stages(ctx: Context) -> Stages:
    """The stage declarations, loaded once per invocation."""
    return _cached(ctx, "stages")


def _filling(held, declarations: str) -> list:
    """The kinds a filler type whose declarations are the catalogue's type ``declarations`` fills
    (`stages.toml`'s `[fillers]`, workflow.md § 2.1)."""
    types = {name for name, f in held.fillers.items() if f.declarations == declarations}
    return [k for k in held.kinds.values() if k.filled_by in types]


def _blocks(root: Path, declarations: str, model) -> dict:
    """Every declaration of a filler of a meshing block, of the catalogue's type ``declarations``:
    each names the environment that provides it, femkit's programs and artifact types that exist,
    and hands its program only the documents the kind it fills is handed (definitions.md § 2.2)."""
    held = _loaded("stages", lambda: load_stages(root)).get("stages")
    kinds = _filling(held, declarations) if held is not None else None
    return _load_dir(root, declarations, model, {
        "environments": _environment_names(root), **_names("artifacts", lambda: load_artifacts(root)),
        "programs": stage_programs(root),
        **({"documents": frozenset(d for k in kinds for d in k.documents)} if kinds is not None else {})})


def load_meshers(root: Path) -> dict[str, MesherDefinition]:
    """Every mesher (workflow.md § 2.3); and the kind they fill declared after every kind whose
    outputs they read, since a job runs its batches in the kinds' order (workflow.md § 7)."""
    found = _blocks(root, "meshers", MesherDefinition)
    held = _loaded("stages", lambda: load_stages(root)).get("stages")
    if held is not None:
        filled = [id(k) for k in _filling(held, "meshers")]
        given: set[str] = set()
        for name, kind in held.kinds.items():
            reads = {t for m in found.values() for t in m.reads.values()} if id(kind) in filled else set()
            if reads - given:
                raise CatalogueError([DefinitionError(located(root, "stages"), [(
                    f"kinds.{name}", f"its meshers read {', '.join(sorted(reads - given))}, which no kind declared "
                                     "before it gives: a job runs its batches in the kinds' order")])], root)
            given |= {*kind.stated_outputs().values(), *kind.asked.values()}
            given |= {t for m in found.values() for t in m.writes.values()} if id(kind) in filled else set()
    return found


def meshers(ctx: Context) -> dict[str, MesherDefinition]:
    """The meshers, loaded once per invocation."""
    return _cached(ctx, "meshers")


def load_converters(root: Path) -> dict[str, ConverterDefinition]:
    """Every converter (geometry.md § 8), each keeping places of the vocabulary; and every engine's
    plan held to them (definitions.md § 2.2): each block a kind the plan composes, filled by a
    declaration of its kind's filler type, whose inputs the geometry or a block before it gives by
    type, no kind twice in one route, and the solve's kind one `stages.toml` declares."""
    found = _blocks(root, "converters", ConverterDefinition)
    places = _names("places", lambda: load_places(root)).get("places")
    errors = [DefinitionError(located(root, "converters", n), [("names", f"{p!r} is no place")])
              for n, c in found.items() for p in c.names if places is not None and p not in places]
    errors += _plans(root, found)
    if errors:
        raise CatalogueError(errors, root)
    return found


def _plans(root: Path, converters: dict[str, ConverterDefinition]) -> list[DefinitionError]:
    """What is wrong with each engine's plan (definitions.md § 2.2)."""
    held = _loaded("stages", lambda: load_stages(root)).get("stages")
    environments = _loaded("environments", lambda: load_environments(root)).get("environments")
    if held is None or environments is None:
        return []
    own = {"converters": converters}             # what this loader loads, handed to it
    fillers = {name: own[f.declarations] if f.declarations in own else
               _loaded(f.declarations, lambda d=f.declarations: _loader(d)(root)).get(f.declarations)
               for name, f in held.fillers.items() if f.rule == "plan"}
    if any(d is None for d in fillers.values()):
        return []
    before: list[str] = []                       # the kinds every engine's stages begin with, before its plan's
    for step in held.steps.values():
        if step.plan:
            break
        before += step.kinds or []
    geometry = {t for k in before for t in {*held.kinds[k].stated_outputs().values(), *held.kinds[k].asked.values()}}
    errors = []
    for name, d in environments.items():
        p = plan_of(d)
        if p is None or name.endswith(CUDA_SUFFIX):
            continue
        problems = []
        if p.solve.kind not in held.kinds:
            problems.append(("plan.solve.kind", f"{p.solve.kind!r} is no kind `stages.toml` declares"))
        for route_name in ("geometry", "given"):
            route = getattr(p.mesh, route_name)
            given = set(geometry)
            seen = set()
            for i, b in enumerate(route.blocks):
                at = f"plan.mesh.{route_name}.blocks.{i}"
                kind = held.kinds.get(b.kind)
                if kind is None or b.kind not in held.planned():
                    problems.append((at, f"{b.kind!r} is no kind the engine's plan composes"))
                    continue
                if b.kind in seen:
                    problems.append((at, f"the kind {b.kind} twice in one route"))
                seen.add(b.kind)
                decl = fillers.get(kind.filled_by, {}).get(b.filler)
                if decl is None:
                    problems.append((at, f"{b.filler!r} is no {kind.filled_by}"))
                    continue
                lacking = sorted(set(decl.reads.values()) - given)
                if lacking:
                    problems.append((at, f"{b.filler} reads {', '.join(lacking)}, which neither the geometry nor a "
                                         "block before it gives"))
                given |= set(decl.writes.values()) | set(getattr(decl, "gives", {}).values())
        if problems:
            errors.append(DefinitionError(located(root, "environments", name), problems))
    return errors


def converters(ctx: Context) -> dict[str, ConverterDefinition]:
    """The converters, loaded once per invocation."""
    return _cached(ctx, "converters")


def formulations(ctx: Context) -> dict[str, FormulationDefinition]:
    """The formulations, loaded once per invocation; they need no engine registry."""
    return _cached(ctx, "formulations")


def units(ctx: Context) -> Units:
    """The unit table, read once per invocation (core.md § 11); it needs no engine registry."""
    return ctx.cached("units", lambda: Units(load_units(ctx.definitions)))


def load_places(root: Path) -> dict[str, PlaceKind]:
    """The kinds of place a group may be (geometry.md § 7)."""
    return dict(load_toml(located(root, "places"), PlaceList).root)


def places(ctx: Context) -> dict[str, PlaceKind]:
    """The kinds of place, loaded once per invocation."""
    return _cached(ctx, "places")


def load_properties(root: Path) -> dict[str, Property]:
    """The property list, each unit read by the unit table, each variable it depends on one of
    dispersion.toml's, and each source its `names` gives a name in one declared — an importer's,
    the stem of its file, listed and not loaded, since an importer's loading reads this list
    (materials.md §§ 1, 2, 7)."""
    return dict(load_toml(located(root, "properties"), PropertyList,
                          {"units": Units(load_units(root)),
                           **_names("variables", lambda: load_dispersion(root).variables),
                           "sources": frozenset(p.stem for p in each(root, "importers"))}).root)


def properties(ctx: Context) -> dict[str, Property]:
    """The property list, loaded once per invocation."""
    return _cached(ctx, "properties")


def load_dispersion(root: Path) -> Dispersion:
    """The variables and the dispersion models, each unit read by the unit table and each model's
    property one of the property list's — the list read by its own rules alone, since its own
    variables are checked against this file (materials.md § 2)."""
    units = Units(load_units(root))
    listed = _names("properties", lambda: load_toml(located(root, "properties"), PropertyList,
                                                    {"units": units}).root)
    return load_toml(located(root, "dispersion"), Dispersion, {"units": units, **listed})


def dispersion(ctx: Context) -> Dispersion:
    """The variables and the dispersion models, loaded once per invocation."""
    return _cached(ctx, "dispersion")


def load_importers(root: Path) -> dict[str, Importer]:
    """Every importer, by its source's ID — its file's stem (materials.md § 7): its units read by
    the unit table, its variables and models dispersion.toml's, and each table's property the one
    the property list's `names` gives the source's name for it — exactly one, which depends on the
    variable the source writes its data in."""
    units = Units(load_units(root))
    context = {"units": units, **_loaded("dispersion", lambda: load_dispersion(root))}
    found = _load_dir(root, "importers", Importer, context)
    listed = _loaded("properties", lambda: load_properties(root)).get("properties")
    errors = []
    for source, importer in found.items() if listed is not None else ():
        problems = []
        for kind, record in importer.records.items():
            if not isinstance(record, TableRecord):
                continue
            named = property_of(listed, source, record.property)
            if len(named) != 1:
                problems.append((key_path(("records", kind, "property")),
                                 f"the property list's names give {source}'s {record.property!r} "
                                 f"{'to ' + ', '.join(named) if named else 'to no property'}: one, exactly"))
            elif importer.variable.name not in listed[named[0]].depends_on:
                problems.append(("variable.name", f"the {named[0]} depends on no {importer.variable.name}"))
        if problems:
            errors.append(DefinitionError(located(root, "importers", source), problems))
    if errors:
        raise CatalogueError(errors, root)
    return found


def importers(ctx: Context) -> dict[str, Importer]:
    """The importers, loaded once per invocation."""
    return _cached(ctx, "importers")


def load_step_kinds(root: Path) -> dict[str, StepKind]:
    """The step kinds, each variable it supplies one of dispersion.toml's (models.md § 4.2)."""
    return dict(load_toml(located(root, "step_kinds"), StepKindList,
                          _names("variables", lambda: load_dispersion(root).variables)).root)


def step_kinds(ctx: Context) -> dict[str, StepKind]:
    """The step kinds, loaded once per invocation."""
    return _cached(ctx, "step_kinds")


def state_file(root: Path, machine: str) -> Path:
    """`states/<machine>.toml`: one machine's table (core.md § 7)."""
    return located(root, "states", machine)


def load_states(root: Path, context: dict | None = None) -> dict[str, StateTable]:
    """Every machine's table, each closed and total by its own rules; ``context`` adds what is
    known beside it — the registered operations, for `schema check` (core.md § 7)."""
    return _load_dir(root, "states", StateTable, context)


def machine(ctx: Context, binding: states.Binding) -> states.Machine:
    """The machine ``binding`` names, read from its table under the context's definitions and bound
    to the predicates and values its domain gives, once per invocation (core.md § 7)."""
    return ctx.cached(f"states/{binding.machine}",
                      lambda: states.load(state_file(ctx.definitions, binding.machine), binding))


def templates_dir(root: Path) -> Path:
    """`templates/`: the settings file's template, and one folder per project template (projects.md § 7)."""
    return located(root, "templates")


def load_templates(root: Path) -> dict[str, Path]:
    """Each project template by its bare name — a folder of `templates/` — and its folder. Each is
    a project, read through the parts' own schemas; what makes one a project, and its name, are
    the projects domain's to check (projects.md § 7)."""
    return {p.name: p for p in sorted(templates_dir(root).iterdir()) if p.is_dir()}


def templates(ctx: Context) -> dict[str, Path]:
    """The project templates, listed once per invocation."""
    return _cached(ctx, "templates")


def load_groups(root: Path, context: dict | None = None) -> Groups:
    """The command groups (api.md § 6); ``context`` adds the registered operations' names, for
    `schema check`, which holds the groups to them one to one."""
    return load_toml(located(root, "groups"), Groups, context)


def groups(ctx: Context) -> dict[str, Group]:
    """The command groups by their names, in the order of work, loaded once per invocation: what the
    command line's help and the page read (api.md § 6)."""
    return _cached(ctx, "groups").groups


def _type(files: str, model: type | None, load: Callable[[Path], Any]) -> Any:
    return field(metadata={"files": files, "model": model, "load": load})


@dataclass(frozen=True)
class Catalogue:
    """Every shipped definition, one field per type, each with where its files are under the
    folder of definitions, its model and its loader, handed that folder: the one list the
    catalogue, `schema check`, `schema docs` and the reference read (definitions.md § 1). A
    template has no model of its own: it is a project, read through the part schemas (projects.md
    § 7)."""

    control: ControlDefinition = _type("channels.txt, control.txt", ControlDefinition, load_control)
    environments: dict[str, EnvironmentDefinition] = _type("environments/<name>.toml", EnvironmentDefinition,
                                                           load_environments)
    managers: dict[str, ManagerKind] = _type("managers/<kind>.toml", ManagerKind, load_managers)
    process: ProcessStart = _type("process.toml", ProcessStart, load_process)
    naming: Naming = _type("naming.toml", Naming, load_naming)
    home: HomeRule = _type(HOME_RULE, HomeRule, homerule.load)   # the core's name for it: its loader lies below
    programs: dict[str, Program] = _type("programs.toml", Program, load_programs)
    schedulers: dict[str, SchedulerKind] = _type("schedulers/<kind>.toml", SchedulerKind, load_schedulers)
    where: dict[str, WhereWords] = _type("where.toml", WhereWords, load_where)
    units: UnitTable = _type("units.toml", UnitTable, load_units)
    formulations: dict[str, FormulationDefinition] = _type("formulations/<family>.toml", FormulationDefinition,
                                                           load_formulations)
    artifacts: dict[str, Artifact] = _type("artifacts.toml", Artifact, load_artifacts)
    stages: Stages = _type("stages.toml", Stages, load_stages)
    meshers: dict[str, MesherDefinition] = _type("meshers/<id>.toml", MesherDefinition, load_meshers)
    converters: dict[str, ConverterDefinition] = _type("converters/<id>.toml", ConverterDefinition, load_converters)
    places: dict[str, PlaceKind] = _type("geometry/kinds.toml", PlaceKind, load_places)
    properties: dict[str, Property] = _type("properties.toml", Property, load_properties)
    dispersion: Dispersion = _type("dispersion.toml", Dispersion, load_dispersion)
    step_kinds: dict[str, StepKind] = _type("step_kinds.toml", StepKind, load_step_kinds)
    importers: dict[str, Importer] = _type("importers/<source>.toml", Importer, load_importers)
    states: dict[str, StateTable] = _type("states/<machine>.toml", StateTable, load_states)
    templates: dict[str, Path] = _type("templates/<name>/", None, load_templates)
    groups: Groups = _type("groups.toml", Groups, load_groups)
    commandline: CommandLine = _type("commandline.toml", CommandLine, commandline.load)


def load_catalogue(root: Path) -> Catalogue:
    """Every definition under ``root``, or every problem with every file."""
    return _whole(lambda kind: _loader(kind)(root), root)


def _whole(load_kind: Callable[[str], Any], root: Path) -> Catalogue:
    """Every type of definition, each by ``load_kind`` given its field's name — or every problem
    with every file, together, named from ``root``."""
    errors: list[DefinitionError] = []
    parts: dict = {}
    for kind in fields(Catalogue):
        try:
            parts[kind.name] = load_kind(kind.name)
        except CatalogueError as exc:
            errors.extend(exc.errors)
        except DefinitionError as exc:
            errors.append(exc)
    if errors:
        raise CatalogueError(errors, root)
    return Catalogue(**parts)


def each(root: Path, kind: str) -> list[Path]:
    """Each file of one type of shipped definition held one to a file in its folder under ``root``,
    by its name in the catalogue — `environments/<name>.toml` — in order of its name."""
    return sorted(located(root, kind).glob(located(root, kind, "*").name))


def _load_dir(root: Path, kind: str, model, context: dict | None = None) -> dict:
    """Every definition of one type held one to a file in its folder, by its name in the catalogue,
    each by its file's stem — or every problem of each that does not load."""
    out, errors = {}, []
    for path in each(root, kind):
        try:
            out[path.stem] = load_toml(path, model, context)
        except DefinitionError as exc:
            errors.append(exc)
    if errors:
        raise CatalogueError(errors, root)
    return out
