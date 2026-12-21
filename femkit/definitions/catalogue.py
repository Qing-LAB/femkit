"""Load every shipped definition (definitions.md § 2.2), in two passes.

Loading reads only definition files: it probes nothing and starts nothing. Every type of the
catalogue's one list, `Catalogue`, loads under the folder of definitions it is handed — an
operation's, `ctx.definitions` (api.md § 2.4): femkit's shipped folder, or a test's own copy — once
per invocation, through the context's cache (`LoadedDefinitions`):

1. each type, in the list's order, each file once, by its reader, handed each type it reads its own
   values by as that type loaded — the unit table a quantity is read by, the control environment's
   packages an environment takes;
2. then every check between two types' files, `BETWEEN`, once, over the types that loaded: a check
   whose other type did not load is left out, since that type's own failure is said already, and no
   check is skipped because some other file failed.

A type answers what it loaded, or every problem its files have, from either pass. `typed` answers
so under a folder no context holds; `load_stages`, `load_states` and `load_groups` also read their
type again against what only the registry holds, for `schema check` (definitions.md § 2.3).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, fields
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Iterator, Mapping

from femkit.core import actions, persist
from femkit.core.dirs import CONTROL
from femkit.core.paths import checkout
from femkit.core.locks import SUBJECT
from femkit.core.operations import Context
from femkit.core import commandline, homerule, reports, states
from femkit.core.schema import DefinitionError, load_toml, problem_path, render, validate
from femkit.core.sentence import Sentence, one_of, say, spoken
from femkit.core.units import UnitTable, Units
from femkit.definitions.dispersion import Dispersion
from femkit.definitions.formulations import FormulationDefinition, StepKind, StepKindList
from femkit.definitions.groups import CommandGroup, Groups
from femkit.definitions.importers import MAPS, Importer, TableRecord, property_of
from femkit.definitions.engines import (Engine, EngineFile, FormulationMap, KeyList, KeyTable, Problems, Route, assembled,
                                        complete, keeps, programmed, routed, used)
from femkit.definitions.meshers import ConverterDefinition, MesherDefinition
from femkit.definitions.programs import Program, ProgramList, is_path, paths
from femkit.definitions.properties import Property, PropertyList
from femkit.definitions.stages import ENGINE, PART_SCRIPT, Artifact, ArtifactList, Stages, opened
from femkit.definitions.tools import Place, ToolsTable
from femkit.programs import documents
from femkit.schedulers import readers
from femkit.definitions.models import (ControlDefinition, EnvironmentDefinition, ManagerKind, Naming, ProcessStart,
                                       SchedulerKind, WhereTable, WhereWords, package_name)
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
            (actions.command(SCHEMA_CHECK),),
        )


def shipped(file: Path, read: Callable[[Path], Any] = persist.read_text) -> Any:
    """A shipped file's text — or, read with `persist.read_bytes`, its bytes; one that is not
    there, or does not read, is refused, naming it."""
    try:
        held = read(file)
    except OSError as exc:
        raise DefinitionError(file, [("", say("does not read: {why}", why=Sentence.plain(exc.strerror or str(exc))))]) \
            from None
    if held is None:
        raise DefinitionError(file, [("", say("is not there"))])
    return held


# ------------------------------------------------------------------ the two passes

@dataclass(frozen=True)
class LoadedDefinitions:
    """What the two passes leave of one folder of definitions (definitions.md § 2.2): each type that
    loaded, by its name in the catalogue — what its reader read, whatever a check between files later
    found — and the problems of each type that has any, of its own or a check's."""

    root: Path
    types: dict[str, Any]
    problems: dict[str, list[DefinitionError]]

    def type(self, kind: str) -> Any:
        """One type, by its name in the catalogue: what it loaded, or every problem its files have,
        refused — a type held one to a file, or two files' problems, together (`CatalogueError`)."""
        if kind not in _KINDS:
            raise KeyError(f"{kind!r} is no type of shipped definition")
        errors = self.problems.get(kind)
        if errors:
            merged = _by_file(errors)
            raise merged[0] if len(merged) == 1 and "/<" not in _files(kind) else CatalogueError(merged, self.root)
        return self.types[kind]

    def whole(self) -> "Catalogue":
        """Every type, or every problem with every file together."""
        errors = [e for kind in _KINDS for e in _by_file(self.problems.get(kind, []))]
        if errors:
            raise CatalogueError(errors, self.root)
        return Catalogue(**self.types)


def _by_file(errors: list[DefinitionError]) -> list[DefinitionError]:
    """``errors``, one for each file: a file both passes found problems in, said once with all of them."""
    held: dict[str, list[DefinitionError]] = {}
    for e in errors:
        held.setdefault(e.file, []).append(e)
    return [found[0] if len(found) == 1 else DefinitionError(file, [p for e in found for p in e.problems])
            for file, found in held.items()]


def loaded(root: Path) -> LoadedDefinitions:
    """Every type of definition under ``root``, by the two passes (definitions.md § 2.2): each type
    in the list's order, each handed what it reads its values by; then every check between two
    types' files over the types that loaded."""
    types: dict[str, Any] = {}
    problems: dict[str, list[DefinitionError]] = {}
    for kind in fields(Catalogue):
        try:
            types[kind.name] = kind.metadata["load"](root, types)
        except CatalogueError as exc:
            problems[kind.name] = list(exc.errors)
        except DefinitionError as exc:
            problems[kind.name] = [exc]
    for check in BETWEEN:
        if check.of in types and all(other in types for other in check.reads):
            found = check.check(root, types)
            if found:
                problems.setdefault(check.of, []).extend(found)
    return LoadedDefinitions(root, types, problems)


def state(ctx: Context) -> LoadedDefinitions:
    """The two passes under the context's definitions, once per invocation (api.md § 2.4)."""
    return ctx.cached("definitions", lambda: loaded(ctx.definitions))


def _cached(ctx: Context, kind: str) -> Any:
    """One type of shipped definition, by its field of `Catalogue`, as the two passes under the
    context's definitions left it (definitions.md § 2.2)."""
    return state(ctx).type(kind)


def load(ctx: Context) -> Catalogue:
    """The shipped catalogue, every type loaded once per invocation (api.md § 2.4), or every problem
    with every file."""
    return ctx.cached("catalogue", lambda: state(ctx).whole())


def typed(root: Path, kind: str) -> Any:
    """One type of definition under ``root``, by its name in the catalogue, as the two passes leave
    it: what it loaded, or every problem its files have."""
    return loaded(root).type(kind)


def declared(ctx: Context, kind: str) -> Any:
    """One type of shipped definition by its name in the catalogue, loaded once per invocation —
    what a filler type's `declarations` names (workflow.md § 2.1)."""
    return _cached(ctx, kind)


def _files(kind: str) -> str:
    """Where one type of shipped definition's files are, by its name in the catalogue, as its one
    list declares it (`Catalogue`, its `files`; definitions.md § 2.1)."""
    return next(f.metadata["files"] for f in fields(Catalogue) if f.name == kind)


#: A part of a type's files a definition's name fills: `<name>` in `environments/<name>.toml`.
_NAMED = re.compile(r"<[^>]+>")


def located(root: Path, kind: str, name: str | None = None) -> Path:
    """Where one type of shipped definition lies under ``root``, by its name in the catalogue, as
    the catalogue's one list says (`Catalogue`, its `files`): its file, or its folder for a type
    held one to a file — or, given ``name``, that definition's file in its folder, each `<…>` of
    its form filled by the next part of the name, `/` between them — `engines/<engine>/formulations/
    <formulation>.toml` named `elmer/electrostatics` (definitions.md § 2.1). Every loader finds its
    files here, holding no path of its own."""
    files = _files(kind)
    if name is None:
        return root / (files.split("/<", 1)[0] if "/<" in files else files)
    folder, _, pattern = files.partition("/<")
    parts = iter(name.split("/"))
    return root / folder / _NAMED.sub(lambda _: next(parts), "<" + pattern)


def each(root: Path, kind: str) -> dict[str, Path]:
    """Each file of one type of shipped definition held one to a file in its folder under ``root``,
    by its name in the catalogue — `environments/<name>.toml` — by the definition's name, the parts
    its form's `<…>` match joined by `/`, in order of its name."""
    folder, form = located(root, kind), "<" + _files(kind).partition("/<")[2]
    match = re.compile("([^/]+)".join(re.escape(literal) for literal in _NAMED.split(form)))
    found = {"/".join(m.groups()): p for p in folder.glob(_NAMED.sub("*", form))
             if (m := match.fullmatch(p.relative_to(folder).as_posix()))}
    return dict(sorted(found.items()))


def _load_dir(root: Path, kind: str, model, context: dict | None = None) -> dict:
    """Every definition of one type held one to a file in its folder, by its name in the catalogue,
    each by its name (`each`) — or every problem of each that does not load."""
    out, errors = {}, []
    for name, path in each(root, kind).items():
        try:
            out[name] = load_toml(path, model, context)
        except DefinitionError as exc:
            errors.append(exc)
    if errors:
        raise CatalogueError(errors, root)
    return out


@dataclass(frozen=True)
class Family:
    """A family of environments (envs.md § 3.5): the environments one definition makes, by their
    names — its plain environment, named as its file, and its GPU environment, which its `[cuda]`
    part names, none where it has none."""

    plain: str
    gpu: str | None = None

    @property
    def members(self) -> tuple[str, ...]:
        """Each of its environments, the plain one first."""
        return (self.plain,) if self.gpu is None else (self.plain, self.gpu)


@dataclass(frozen=True)
class Environments(Mapping[str, EnvironmentDefinition]):
    """What the type `environments` loads (envs.md §§ 3.1, 3.5): every environment the definitions
    make, by its name, and each family, by its name, its definition's file's — the one answer of which
    environments a family holds, and which family an environment is of."""

    made: dict[str, EnvironmentDefinition]
    families: dict[str, Family]

    def __getitem__(self, name: str) -> EnvironmentDefinition:
        return self.made[name]

    def __iter__(self) -> Iterator[str]:
        return iter(self.made)

    def __len__(self) -> int:
        return len(self.made)

    def family_of(self, name: str) -> str | None:
        """The family the environment ``name`` is of; none for one no definition makes, the control
        environment."""
        return next((f for f, family in self.families.items() if name in family.members), None)


def _units(loaded_: Mapping[str, Any]) -> dict[str, Units]:
    """What a type that reads its quantities by the unit table is handed, ``{"units": …}``, as the
    table loaded; nothing where it did not load, its own failure said already."""
    return {"units": Units(loaded_["units"])} if "units" in loaded_ else {}


# ------------------------------------------------------------------ pass 1: each type's reader

def control_files(root: Path) -> tuple[Path, Path]:
    """The control environment's two files under ``root``, as the catalogue's one list names them
    (`Catalogue.control`): the channel order every environment is solved with, and the control
    environment's packages (definitions.md § 3)."""
    channels, packages = (root / name for name in _files("control").split(", "))
    return channels, packages


def control_digest(root: Path) -> str:
    """What the install script's stamp holds: the SHA-256 of both files, channels first (envs.md § 2.4)."""
    return persist.digest(b"".join(shipped(file, persist.read_bytes) for file in control_files(root)))


def _control(root: Path, loaded_: Mapping[str, Any]) -> ControlDefinition:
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
        found: dict[Path, list[tuple[str, Sentence]]] = {}
        for where, why in exc.problems:
            found.setdefault(files.get(where.split(".")[0].split("[")[0], packages_file.parent), []).append((where, why))
        errors = [DefinitionError(file, problems) for file, problems in found.items()]
        raise (errors[0] if len(errors) == 1 else CatalogueError(errors, root)) from None


def _tools(root: Path, loaded_: Mapping[str, Any]) -> ToolsTable:
    """The run layer's one table of where each tool runs (jobs.md § 1.3); what it names of other files
    is a check between files (`_tools_named`)."""
    return load_toml(located(root, "tools"), ToolsTable)


def _environments(root: Path, loaded_: Mapping[str, Any]) -> Environments:
    """Every environment the definitions make, and the families they make (envs.md §§ 3.1, 3.5): each
    definition a family, named as its file, its plain environment built without CUDA under that name
    and, from its [cuda] part, its GPU environment under the name that part gives; one that takes the
    control environment's packages handed them as they loaded (envs.md § 3.6); one that includes a
    tool's package list solving it with its own, as that tool's file writes it (envs.md § 3.2). Every
    environment has a name of its own: a definition named so no environment may be (`_misnamed`), or
    by the name another definition's [cuda] part gives, does not load; nor does a [cuda] part giving
    such a name, its own definition's, or one another [cuda] part gives; nor a definition that names
    a list no definition is, or writes again a package of a list it includes (definitions.md § 2.2)."""
    found = _load_dir(root, "environments", EnvironmentDefinition)
    gpus = {name: d.cuda.name for name, d in found.items() if d.cuda is not None}
    taken: dict[str, list[tuple[tuple, Sentence]]] = {}
    for name, d in found.items():
        held: list[tuple[tuple, Sentence]] = []
        why = _misnamed(name)
        if why is not None:
            held.append(((), why))
        maker = next((other for other, gpu in gpus.items() if gpu == name and other != name), None)
        if maker is not None:
            held.append(((), say("{name} is the name {file}'s {cuda} part gives its GPU environment", name=name,
                                 file=f"environments/{maker}.toml", cuda="[cuda]")))
        if d.cuda is not None:
            gpu = d.cuda.name
            why = _misnamed(gpu) or (say("{name} is this definition's own environment's name", name=gpu)
                                     if gpu == name else None)
            if why is not None:
                held.append((("cuda", "name"), why))
            sharer = next((other for other, given in gpus.items() if given == gpu and other != name), None)
            if sharer is not None:
                held.append((("cuda", "name"), say("{name} is also the name {file}'s {cuda} part gives", name=gpu,
                                                   file=f"environments/{sharer}.toml", cuda="[cuda]")))
        if d.control_packages and "control" not in loaded_:
            held.append(((), say("it takes the control environment's packages, which do not load ({file})",
                                 file="control.txt")))
        if held:
            taken[name] = held
    if taken:
        raise CatalogueError([e for name, held in taken.items()
                              for e in _at(located(root, "environments", name), EnvironmentDefinition, held)], root)
    errors = [e for name, d in found.items() for e in _at(located(root, "environments", name), EnvironmentDefinition,
                                                         _includes(d, found))]
    if errors:
        raise CatalogueError(errors, root)
    out = {}
    control_ = loaded_["control"].dependencies if any(d.control_packages for d in found.values()) else []
    for name, definition in found.items():
        included = [c for listed in definition.packages.includes for c in found[listed].packages.solved]
        out[name] = definition.built(cuda=False, included=included)
        if definition.control_packages:  # femkit's own libraries, by reference (envs.md § 3.6)
            built = out[name]
            out[name] = built.model_copy(update={"packages": built.packages.model_copy(
                update={"conda": [*control_, *built.packages.conda]})})
        if name in gpus:
            out[gpus[name]] = definition.built(cuda=True, included=included)
    return Environments(dict(sorted(out.items())), {name: Family(name, gpus.get(name)) for name in found})


def _misnamed(name: str) -> Sentence | None:
    """Why ``name`` may name no environment (envs.md § 3.1): it is the control environment's, or no
    lock subject can hold it, since it also names the environment's lock and folders; none where it
    may."""
    if name == CONTROL:
        return say("{name} names the control environment ({file})", name=CONTROL, file="control.txt")
    if not SUBJECT.fullmatch(name):
        return say("{name} is no environment name: a letter or digit, then letters, digits, {marks} — it names "
                   "the environment's lock and folders", name=name, marks=one_of([".", "_", "-"]))
    return None


def _includes(definition: EnvironmentDefinition, found: Mapping[str, EnvironmentDefinition]
              ) -> list[tuple[tuple, Sentence]]:
    """What is wrong with the package lists ``definition`` includes, against every definition
    ``found``, each at its key (envs.md § 3.2): a list no definition is, or a package it writes again,
    which that list pins once (definitions.md § 2.2)."""
    problems = [(("packages", "includes", i), say("{name} is no environment's definition", name=name))
                for i, name in enumerate(definition.packages.includes) if name not in found]
    listed = {package_name(c): name for name in definition.packages.includes if name in found
              for c in found[name].packages.solved}
    return problems + [(("packages", "conda", i), say("{package} is in the list of {name}, which it includes: a pin "
                                                      "is written once, there", package=c, name=listed[package_name(c)]))
                       for i, c in enumerate(definition.packages.conda)
                       if isinstance(c, str) and package_name(c) in listed]


def _managers(root: Path, loaded_: Mapping[str, Any]) -> dict[str, ManagerKind]:
    """Every manager kind, in its declared `order`, which no two kinds share: the order of the
    install script's search and of femkit's reading of the kinds' variables (envs.md § 8.1)."""
    kinds = _load_dir(root, "managers", ManagerKind)
    shared: dict[int, list[str]] = {}
    for name, kind in kinds.items():
        shared.setdefault(kind.order, []).append(name)
    errors = [DefinitionError(located(root, "managers", name),
                              [("order", say("{order} is also the order of {others}", order=order,
                                             others=[o for o in names if o != name]))])
              for order, names in shared.items() if len(names) > 1 for name in names]
    if errors:
        raise CatalogueError(errors, root)
    return dict(sorted(kinds.items(), key=lambda item: item[1].order))


def _process(root: Path, loaded_: Mapping[str, Any]) -> ProcessStart:
    """How every process femkit starts for an environment begins (envs.md § 5)."""
    return load_toml(located(root, "process"), ProcessStart)


def _naming(root: Path, loaded_: Mapping[str, Any]) -> Naming:
    """Every environment's name with the package manager (envs.md § 3.1)."""
    return load_toml(located(root, "naming"), Naming)


def _home(root: Path, loaded_: Mapping[str, Any]) -> homerule.HomeRule:
    """femkit's home rule, by the core's one load of it (config.md § 2)."""
    return homerule.load(root)


def _of_the_checkout(module: str) -> bool:
    """Whether ``module`` is one of femkit's checkout: a package's folder, or a file of one."""
    where = checkout().joinpath(*module.split("."))
    return (where / "__init__.py").is_file() or where.with_suffix(".py").is_file()


def _programs(root: Path, loaded_: Mapping[str, Any]) -> dict[str, Program]:
    """Every femkit program that runs inside an environment (envs.md § 5; jobs.md § 1.1): each
    module of the checkout; each program a stage's job or a check runs, and each module its chain
    reaches, a file of the femkit package, under `femkit/programs/` but the core's modules that
    travel."""
    return dict(load_toml(located(root, "programs"), ProgramList,
                          {"modules": _of_the_checkout, "files": lambda path: program_source(path).is_file()}).root)


def _schedulers(root: Path, loaded_: Mapping[str, Any]) -> dict[str, SchedulerKind]:
    """Every scheduler kind, each with commands or probe roles checked against its reader in
    `femkit/schedulers/` (jobs.md § 7): a kind without one, or naming roles it does not read, is refused."""
    kinds, errors = _load_dir(root, "schedulers", SchedulerKind), []
    for name, kind in kinds.items():
        module, file = readers(name), located(root, "schedulers", name)
        if module is None and (kind.commands or kind.probe):
            errors.append(DefinitionError(file, [("", say("no reader in {folder} reads the {name} kind's commands",
                                                          folder="femkit/schedulers/", name=name))]))
        elif module is not None and set(kind.probe) != set(module.PROBES):
            errors.append(DefinitionError(file, [("probe", say("its reader reads the roles {roles}",
                                                               roles=list(module.PROBES)))]))
    if errors:
        raise CatalogueError(errors, root)
    return kinds


def _where(root: Path, loaded_: Mapping[str, Any]) -> dict[str, WhereWords]:
    """What each place a process runs says, by its name (envs.md § 7.3)."""
    return dict(load_toml(located(root, "where"), WhereTable).root)


def _unit_table(root: Path, loaded_: Mapping[str, Any]) -> UnitTable:
    return load_toml(located(root, "units"), UnitTable)


def _formulations(root: Path, loaded_: Mapping[str, Any]) -> dict[str, FormulationDefinition]:
    """Every formulation, its units read by the unit table (models.md § 4)."""
    return _load_dir(root, "formulations", FormulationDefinition, _units(loaded_))


def _artifacts(root: Path, loaded_: Mapping[str, Any]) -> dict[str, Artifact]:
    """The artifact types (workflow.md § 2.2)."""
    return dict(load_toml(located(root, "artifacts"), ArtifactList).root)


def _stages(root: Path, loaded_: Mapping[str, Any]) -> Stages:
    """The stage kinds and the phases they realise (workflow.md § 2.1), each by its own rules, and
    against what femkit's code declares: each document a kind names one a stage is handed, each type
    of a kind's tools a type of this list, each phase left to the route a part of an engine's route
    (`engines.Route`)."""
    return load_toml(located(root, "stages"), Stages,
                     {"documents": frozenset(documents.STAGE_DOCUMENTS),
                      "routes": frozenset(Route.model_fields),
                      "types": {f.name: f.metadata["model"] for f in fields(Catalogue)}})


def _meshers(root: Path, loaded_: Mapping[str, Any]) -> dict[str, MesherDefinition]:
    """Every mesher (workflow.md § 2.3)."""
    return _load_dir(root, "meshers", MesherDefinition)


def _converters(root: Path, loaded_: Mapping[str, Any]) -> dict[str, ConverterDefinition]:
    """Every converter (geometry.md § 8)."""
    return _load_dir(root, "converters", ConverterDefinition)


def _properties(root: Path, loaded_: Mapping[str, Any]) -> dict[str, Property]:
    """The property list, each unit read by the unit table (materials.md § 1)."""
    return dict(load_toml(located(root, "properties"), PropertyList, _units(loaded_)).root)


def _dispersion(root: Path, loaded_: Mapping[str, Any]) -> Dispersion:
    """The variables and the dispersion models, each unit read by the unit table (materials.md § 2)."""
    return load_toml(located(root, "dispersion"), Dispersion, _units(loaded_))


def _step_kinds(root: Path, loaded_: Mapping[str, Any]) -> dict[str, StepKind]:
    """The step kinds (models.md § 4.2)."""
    return dict(load_toml(located(root, "step_kinds"), StepKindList).root)


def _importers(root: Path, loaded_: Mapping[str, Any]) -> dict[str, Importer]:
    """Every importer, by its source's ID — its file's stem — its units read by the unit table
    (materials.md § 7)."""
    return _load_dir(root, "importers", Importer, _units(loaded_))


def _keys(root: Path, loaded_: Mapping[str, Any]) -> dict[str, KeyTable]:
    """femkit's keys: each table of map keys, where its keys are declared (translation.md § 4)."""
    return dict(load_toml(located(root, "keys"), KeyList).root)


def _maps(root: Path, loaded_: Mapping[str, Any]) -> dict[str, FormulationMap]:
    """Each engine's map of each formulation it solves, by `<engine>/<formulation>` (translation.md
    § 6.1)."""
    return _load_dir(root, "maps", FormulationMap)


def _engines(root: Path, loaded_: Mapping[str, Any]) -> dict[str, Engine]:
    """Every engine, by its folder's name, each assembled from its `engine.toml` and its maps as they
    loaded, and what lies in its own files checked (`engines.assembled`; translation.md §§ 3, 8) — or
    every problem of every file of each that does not; one whose maps did not load refused too, their
    own failure said already."""
    if "maps" not in loaded_:
        raise DefinitionError(located(root, "engines"), [("", say("its maps do not load"))])
    found = _load_dir(root, "engines", EngineFile)
    out, errors = {}, []
    for name, declared_ in found.items():
        maps = {key.partition("/")[2]: m for key, m in loaded_["maps"].items() if key.partition("/")[0] == name}
        out[name], problems = assembled(name, declared_, maps)
        errors += _engine_errors(root, name, problems)
    errors += [DefinitionError(located(root, "maps", key), [("", say("no engine's folder holds it: {file} is missing",
                                                                     file=located(root, "engines", key.partition("/")[0])
                                                                     .relative_to(root)))])
               for key in loaded_["maps"] if key.partition("/")[0] not in found]
    if errors:
        raise CatalogueError(errors, root)
    return out


def state_file(root: Path, machine: str) -> Path:
    """`states/<machine>.toml`: one machine's table (core.md § 7)."""
    return located(root, "states", machine)


def _states(root: Path, loaded_: Mapping[str, Any], context: dict | None = None) -> dict[str, states.StateTable]:
    """Every machine's table, each closed and total by its own rules; ``context`` adds what is
    known beside it — the registered operations, for `schema check` (core.md § 7)."""
    return _load_dir(root, "states", states.StateTable, context)


def templates_dir(root: Path) -> Path:
    """`templates/`: the settings file's template, and one folder per project template (projects.md § 7)."""
    return located(root, "templates")


def _templates(root: Path, loaded_: Mapping[str, Any]) -> dict[str, Path]:
    """Each project template by its bare name — a folder of `templates/` — and its folder. Each is
    a project, read through the parts' own schemas; what makes one a project, and its name, are
    the projects domain's to check (projects.md § 7)."""
    return {p.name: p for p in sorted(templates_dir(root).iterdir()) if p.is_dir()}


def _groups(root: Path, loaded_: Mapping[str, Any], context: dict | None = None) -> Groups:
    """The command groups (api.md § 6); ``context`` adds the registered operations' names, for
    `schema check`, which holds the groups to them one to one."""
    return load_toml(located(root, "groups"), Groups, context)


def _commandline(root: Path, loaded_: Mapping[str, Any]) -> commandline.CommandLine:
    """The command line's own declaration, by the core's one load of it (api.md § 4)."""
    return commandline.load(root)


def _reports(root: Path, loaded_: Mapping[str, Any]) -> reports.Reports:
    """femkit's own report lines, by the core's one load of them (web.md § 7.7)."""
    return reports.load(root)


# ------------------------------------------------------------------ pass 2: the checks between files

@dataclass(frozen=True)
class Between:
    """One check between two types' files (definitions.md § 2.2): the type whose files its problems
    are at, the other types it reads, and the check, given the folder and every type that loaded.
    It runs only where each of them loaded."""

    of: str
    reads: tuple[str, ...]
    check: Callable[[Path, Mapping[str, Any]], list[DefinitionError]]


def _at(file: Path, model: type, problems: list[tuple[tuple, Sentence]]) -> list[DefinitionError]:
    """``problems`` of one file of ``model``, each at its key path as the file writes it."""
    return [DefinitionError(file, [(problem_path(model, at), why) for at, why in problems])] if problems else []


def _definitions(loaded_: Mapping[str, Any]) -> dict[str, EnvironmentDefinition]:
    """Each environment definition by its family's name, its file's stem, as its file declares every
    part of it: its GPU environment, where it has one, which keeps every check in its file's order,
    else its plain one (envs.md § 3.5)."""
    envs = loaded_["environments"]
    return {name: envs[family.gpu or family.plain] for name, family in envs.families.items()}


def _artifacts_opened(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """Each artifact type opened with a tool a declaration holds: a mesher (workflow.md § 2.2)."""
    return _at(located(root, "artifacts"), ArtifactList, opened(loaded_["artifacts"], loaded_["meshers"]))


def stage_programs(root: Path) -> frozenset[str]:
    """femkit's programs a stage's job runs, by their paths (jobs.md § 1.1): the keys of
    `programs.toml` that are paths; none while it does not load — its own loading says why."""
    return frozenset(paths(loaded(root).types.get("programs") or {}))


def _named(loaded_: Mapping[str, Any]) -> dict[str, Any]:
    """What a stage kind, a mesher and a converter are held to beside their files: the artifact types
    and femkit's programs a stage runs, as they loaded."""
    return {"artifacts": frozenset(loaded_["artifacts"]), "programs": frozenset(paths(loaded_["programs"]))}


def _stages_named(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """Each artifact type and program the stage kinds name, one that exists (definitions.md § 2.2)."""
    return _at(located(root, "stages"), Stages, loaded_["stages"].references(_named(loaded_)))


def _filling(held: Stages, declarations: str) -> list:
    """The kinds whose tool an engine's route names among the declarations of the catalogue's type
    ``declarations`` (`stages.toml`'s `tool`, workflow.md § 2.1)."""
    return [k for k in held.kinds.values() if k.tool == declarations]


def _route_tools_held(declarations: str, model: type) -> Callable[[Path, Mapping[str, Any]], list[DefinitionError]]:
    """The check of each tool a route names for a stage of the mesh phase, of the catalogue's type
    ``declarations``: it names femkit's programs and artifact types that exist, and hands its program
    only the documents the kind whose tool it is is handed — and its check those and the files that
    kind takes by its own roles, beside its tool's — and its check no script of a part, which its
    stage never brings (definitions.md § 2.2)."""
    def check(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
        filling = _filling(loaded_["stages"], declarations)
        handed = frozenset(d for k in filling for d in k.documents)
        taken = frozenset(r for k in filling for r, i in k.stated_inputs().items() if i.source != "tool")
        # a tool's stage brings no part, so no line of a tool's names the script of one (`{part_script}`)
        context = {**_named(loaded_), "documents": handed, "taken": taken,
                   "placeholders": frozenset(loaded_["stages"].placeholders) - {PART_SCRIPT}}
        return [e for name, tool in loaded_[declarations].items()
                for e in _at(located(root, declarations, name), model, tool.references(context))]
    return check


def _meshers_after(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """The kind the meshers fill declared after every kind whose outputs they read, since a case's
    stages run in the kinds' order, each after those it takes from (jobs.md § 4.2): said at that kind
    in `stages.toml`."""
    held, found = loaded_["stages"], loaded_["meshers"]
    filled = [id(k) for k in _filling(held, "meshers")]
    given: set[str] = set()
    for name, kind in held.kinds.items():
        reads = {t for m in found.values() for t in m.reads.values()} if id(kind) in filled else set()
        if reads - given:
            return [DefinitionError(located(root, "stages"), [(
                f"kinds.{name}", say("its meshers read {types}, which no kind declared before it gives: a case's "
                                     "stages run in the kinds' order", types=sorted(reads - given)))])]
        given |= {*kind.stated_outputs().values(), *kind.asked.values()}
        given |= {t for m in found.values() for t in m.writes.values()} if id(kind) in filled else set()
    return []


def _environments_run(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """Each environment definition held to the engine the run layer's table runs in its family
    (definitions.md § 2.2; envs.md §§ 3.5, 3.6, 6.4): its command checks' programs to `programs.toml`;
    each check's reader one of the generic readers or of those that engine's adapter registers
    (`Engine.readers`); and, where no engine runs in it, what a tool environment holds, a GPU
    environment its family makes among it; where one does, no control environment's packages."""
    context, tools, engines_ = {"programs": loaded_["programs"]}, loaded_["tools"], loaded_["engines"]
    families_ = loaded_["environments"].families
    out = []
    for name, d in _definitions(loaded_).items():
        engine = tools.engine_of(name)
        run = d.run_problems(engine, engines_[engine].readers if engine is not None else (),
                             gpu=families_[name].gpu is not None) if engine is None or engine in engines_ else []
        out += _at(located(root, "environments", name), EnvironmentDefinition, d.references(context) + run)
    return out


def _engine_errors(root: Path, name: str, found: Problems) -> list[DefinitionError]:
    """The problems of the engine ``name``'s files, each at its file: its `engine.toml`'s, by None,
    and its map's of a formulation, by the formulation's name."""
    return [DefinitionError(located(root, "engines", name) if f is None else located(root, "maps", f"{name}/{f}"),
                            problems) for f, problems in found.items() if problems]


def _engines_used(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """Each engine one the run layer's table gives a family of environments: a map no environment
    uses is refused when it loads (translation.md § 8)."""
    return [e for name in loaded_["engines"] for e in _engine_errors(root, name, used(name, loaded_["tools"]))]


def _engines_programmed(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """Each engine's parser and solve entry programs of `programs.toml`, each formulation's module in
    its solve entry's chain, and each hook a function of its parser (definitions.md § 2.2; translation.md
    § 8)."""
    return [e for name, engine in loaded_["engines"].items()
            for e in _engine_errors(root, name, programmed(engine, loaded_["programs"]))]


def _engines_routed(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """What is wrong with each engine's route (definitions.md §§ 2.2, 4), at its keys in its
    `engine.toml` (`engines.routed`)."""
    return [e for name, engine in loaded_["engines"].items()
            for e in _engine_errors(root, name, routed(engine, loaded_["stages"], _tools_of(loaded_)))]


def _engines_complete(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """Each engine's rows held to femkit's keys, at every level its routes keep and every choice
    (translation.md § 8; `engines.complete`)."""
    units = Units(loaded_["units"])
    return [e for name, engine in loaded_["engines"].items()
            for e in _engine_errors(root, name, complete(
                engine, loaded_["keys"], loaded_["formulations"], loaded_["properties"], units, loaded_["artifacts"],
                keeps(engine, loaded_["stages"], _tools_of(loaded_))))]


def _tools_of(loaded_: Mapping[str, Any]) -> Callable[[str], Mapping[str, Any]]:
    """The declarations of a kind's tools, by the type its kind names, as they loaded: none for a type
    that did not load, or no type."""
    return lambda declarations: loaded_.get(declarations) or {} if declarations else {}


def _formulations_named(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """Each formulation's step kinds, properties and benchmarks' projects, ones that exist (models.md
    § 4; materials.md § 1)."""
    context = {"kinds": frozenset(loaded_["step_kinds"]), "properties": frozenset(loaded_["properties"]),
               "templates": loaded_["templates"]}
    return [e for name, f in loaded_["formulations"].items()
            for e in _at(located(root, "formulations", name), FormulationDefinition, f.references(context))]


def _step_kinds_named(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """Each variable a step kind supplies, one of the dispersion file's (materials.md § 6)."""
    context = {"variables": frozenset(loaded_["dispersion"].variables)}
    return _at(located(root, "step_kinds"), StepKindList,
               [((name, *at), why) for name, k in loaded_["step_kinds"].items() for at, why in k.references(context)])


def _properties_named(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """Each variable a property depends on, one of the dispersion file's; each source it names a
    name in, a declared importer's (materials.md §§ 1, 2, 7)."""
    context = {"variables": frozenset(loaded_["dispersion"].variables), "sources": frozenset(loaded_["importers"])}
    return _at(located(root, "properties"), PropertyList,
               [((name, *at), why) for name, p in loaded_["properties"].items() for at, why in p.references(context)])


def _dispersion_named(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """Each dispersion model's property, one of the property list's (materials.md § 2)."""
    return _at(located(root, "dispersion"), Dispersion,
               loaded_["dispersion"].references({"properties": frozenset(loaded_["properties"])}))


def _importers_named(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """Each importer's variables and models the dispersion file's, each unit of its variable's
    dimension, and each table's property the one the property list's `names` gives the source's name
    for it — exactly one, which depends on the variable the source writes its data in (materials.md
    § 7)."""
    listed, errors = loaded_["properties"], []
    context = {**_units(loaded_), "dispersion": loaded_["dispersion"]}
    for source, importer in loaded_["importers"].items():
        problems = importer.references(context)
        for kind, record in importer.records.items():
            if not isinstance(record, TableRecord):
                continue
            named = property_of(listed, source, record.property)
            if len(named) != 1:
                tag = next(t for t, form in MAPS.items() if isinstance(record, form))
                problems.append((("records", kind, tag, "property"),
                                 say("the property list's names give {source}'s {property} to {named}: one, exactly",
                                     source=source, property=record.property, named=named) if named else
                                 say("the property list's names give {source}'s {property} to no property: one, "
                                     "exactly", source=source, property=record.property)))
            elif importer.variable.name not in listed[named[0]].depends_on:
                problems.append((("variable", "name"), say("the {property} depends on no {variable}",
                                                           property=spoken(named[0]),
                                                           variable=spoken(importer.variable.name))))
        errors += _at(located(root, "importers", source), Importer, problems)
    return errors


def _tools_named(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """What the run layer's table names of other files, each at its key (definitions.md § 2.2; jobs.md
    § 1.3): every stage kind has its row, and names no kind `stages.toml` lacks; a kind whose tool the
    route names takes its place from its tool's row, and every other kind states it; no row of a
    mesher or a converter names one no declaration holds, and every mesher and converter an engine's
    route names has its row; each place is a family's name — a definition's, never a GPU
    environment's (envs.md § 3.5) — or `engine`, never `engine` for a tool every engine shares — a
    kind no engine keys, the geometry — nor for one of femkit's own programs, which belong to no
    engine; each engine given a family's name; each program a name of `programs.toml`."""
    tools, held, families = loaded_["tools"], loaded_["stages"], loaded_["environments"].families
    names = set(families) | {ENGINE}
    problems: list[tuple[tuple, Sentence]] = []

    def place_of(at: tuple, place: str, shared: bool = False) -> None:
        if place not in names:
            problems.append((at, say("{place} is neither a family's name nor {engine} (the families are: {families})",
                                     place=place, engine=ENGINE, families=sorted(families))))
        elif shared and place == ENGINE:
            problems.append((at, say("{engine} means nothing here: this tool belongs to no engine", engine=ENGINE)))

    problems += [(("kinds", k), say("{kind} is no kind `stages.toml` declares", kind=k)) for k in tools.kinds
                 if k not in held.kinds]
    problems += [(("kinds",), say("{kind} has no row: where its tool runs, and its resources, are this table's",
                                  kind=k)) for k in held.kinds if k not in tools.kinds]
    for k, row in tools.kinds.items():
        kind = held.kinds.get(k)
        if kind is None:
            continue
        by_route = kind.tool not in (None, ENGINE)
        if by_route and row.runs is not None:
            problems.append((("kinds", k, "runs"), say("its tool is one an engine's route names, which runs where its "
                                                       "own row among the {tools} says", tools=kind.tool)))
        elif not by_route and row.runs is None:
            problems.append((("kinds", k, "runs"), say("where its tool runs is stated nowhere")))
        elif row.runs is not None:
            place_of(("kinds", k, "runs"), row.runs, shared="engine" not in kind.per)
    for declarations in sorted({k.tool for k in held.kinds.values() if k.tool not in (None, ENGINE)}):
        if declarations not in loaded_:
            continue
        rows = tools.routed(declarations)
        problems += [((declarations, name), say("{name} is none of the {tools}", name=name, tools=declarations))
                     for name in rows if name not in loaded_[declarations]]
        for name, place in rows.items():
            place_of((declarations, name), place)
    problems += [(("engines", engine), say("{family} is no family's name: an engine runs in a family, by its "
                                           "definition's name (the families are: {families})", family=family,
                                           families=sorted(families)))
                 for engine, family in tools.engines.items() if family not in families]
    for name, place in tools.programs.items():
        if "programs" in loaded_ and (name not in loaded_["programs"] or is_path(name)):
            problems.append((("programs", name), say("{name} is no program of `programs.toml` an operation starts",
                                                     name=name)))
        place_of(("programs", name), place, shared=True)
    return _at(located(root, "tools"), ToolsTable, problems)


def _tools_routed(root: Path, loaded_: Mapping[str, Any]) -> list[DefinitionError]:
    """Each engine the run layer's table names one with a folder of its own, and each tool an
    engine's route names a tool of the table's: where it runs is the table's (definitions.md § 2.2;
    jobs.md § 1.3)."""
    tools, held, engines_ = loaded_["tools"], loaded_["stages"], loaded_["engines"]
    problems: list[tuple[tuple, Sentence]] = [
        (("engines", engine), say("{engine} has no folder of its own, {folder}: no declaration holds it",
                                  engine=engine, folder=f"engines/{engine}/"))
        for engine in tools.engines if engine not in engines_]
    route_tools = {(held.kinds[s.kind].tool, s.tool) for e in engines_.values()
              for r in type(e.route.mesh).model_fields if (taken := getattr(e.route.mesh, r)) is not None
              for s in taken.stages if s.kind in held.kinds and held.kinds[s.kind].tool not in (None, ENGINE)}
    problems += [((declarations,), say("{name}, which an engine's route names, has no row: where it runs is this "
                                       "table's", name=name))
                 for declarations, name in sorted(route_tools) if name not in tools.routed(declarations)]
    return _at(located(root, "tools"), ToolsTable, problems)


#: Every check between two types' files, each run once after every type loaded (definitions.md § 2.2).
BETWEEN = (
    Between("artifacts", ("meshers",), _artifacts_opened),
    Between("stages", ("artifacts", "programs"), _stages_named),
    Between("stages", ("meshers",), _meshers_after),
    Between("meshers", ("artifacts", "programs", "stages"), _route_tools_held("meshers", MesherDefinition)),
    Between("converters", ("artifacts", "programs", "stages"), _route_tools_held("converters", ConverterDefinition)),
    Between("tools", ("environments", "stages", "meshers", "converters"), _tools_named),
    Between("tools", ("engines", "stages"), _tools_routed),
    Between("environments", ("programs", "tools", "engines"), _environments_run),
    Between("engines", ("tools",), _engines_used),
    Between("engines", ("programs",), _engines_programmed),
    Between("engines", ("stages", "meshers", "converters"), _engines_routed),
    Between("engines", ("keys", "formulations", "properties", "units", "artifacts", "stages", "meshers", "converters"),
            _engines_complete),
    Between("formulations", ("step_kinds", "properties", "templates"), _formulations_named),
    Between("step_kinds", ("dispersion",), _step_kinds_named),
    Between("properties", ("dispersion", "importers"), _properties_named),
    Between("dispersion", ("properties",), _dispersion_named),
    Between("importers", ("dispersion", "properties"), _importers_named),
)


# ------------------------------------------------------------------ each type, once per invocation

def process(ctx: Context) -> ProcessStart:
    """The clean start, loaded once per invocation."""
    return _cached(ctx, "process")


def naming(ctx: Context) -> Naming:
    """The naming rule, loaded once per invocation."""
    return _cached(ctx, "naming")


def managed_by(rule: Naming, name: str) -> str:
    """The name the package manager knows the environment ``name`` by, under ``rule``: the control
    environment's, `femkit`, or every other's, `femkit-<name>` (envs.md § 3.1)."""
    return rule.control if name == CONTROL else render(rule.other, {"name": name})


def managed(ctx: Context, name: str) -> str:
    """The name the package manager knows the environment ``name`` by (envs.md § 3.1) — the one rule,
    `naming.toml`'s, which every command that creates, asks for or enters an environment reads."""
    return managed_by(naming(ctx), name)


def environments(ctx: Context) -> Environments:
    """Every environment, loaded once per invocation; a definition of another type that does not
    load — a formulation — leaves them as they loaded (envs.md § 2.1)."""
    return _cached(ctx, "environments")


def families(ctx: Context) -> dict[str, Family]:
    """Each family of environments by its name, its definition's file's, with its plain environment
    and its GPU environment, loaded once per invocation (envs.md § 3.5): the one answer every reader
    of a family takes — the run layer's choice of a stage's environment, `env validate --gpu`, an
    engine's readers of its checks and its install (framework.md § 5)."""
    return environments(ctx).families


def family_of(ctx: Context, name: str) -> str | None:
    """The family the environment ``name`` is of (envs.md § 3.5); none for one no definition makes,
    the control environment."""
    return environments(ctx).family_of(name)


def engine_in(ctx: Context, name: str) -> str | None:
    """The engine that runs in the environment ``name``: the one the run layer's table gives the
    family ``name`` is of (jobs.md § 1.3; envs.md § 3.5); none for an environment no engine runs in, a
    tool's (envs.md § 3.6)."""
    family = family_of(ctx, name)
    return tools(ctx).engine_of(family) if family is not None else None


def engines(ctx: Context) -> dict[str, Engine]:
    """Every engine, each checked by its one loader, by its name: the engines `study prep --engine`
    may name, loaded once per invocation (translation.md §§ 3, 8)."""
    return _cached(ctx, "engines")


def engine(ctx: Context, name: str) -> Engine:
    """The engine ``name``, checked by its one loader (translation.md § 3): its route, its parser and
    its maps — where the design layer finds an engine's declaration, by the engine's name
    (framework.md § 7.1). A name no engine's folder holds is a KeyError: each command refuses it first,
    by the engines' names (`engines`)."""
    return engines(ctx)[name]


def tools(ctx: Context) -> ToolsTable:
    """The run layer's one table of where each tool runs, loaded once per invocation (jobs.md § 1.3)."""
    return _cached(ctx, "tools")


def scripts_run(ctx: Context) -> dict[str, tuple[Place, tuple[str, ...]]]:
    """Where the run layer's table runs a script of the person's, for each part kind a stage kind
    brings: the place its row names, a family or `engine`, and every environment that place means —
    each environment of the family, its GPU environment too, since a job asking GPUs runs the
    family's stages there; for `engine`, of each engine's family, since a study names no engine
    (jobs.md § 1.3; models.md §§ 2, 5.2). The one walk of where a script runs."""
    held, table, of = stages(ctx), tools(ctx), families(ctx)
    out: dict[str, tuple[Place, tuple[str, ...]]] = {}
    for k, kind in held.kinds.items():
        place = table.kinds[k].runs if kind.brings is not None and k in table.kinds else None
        if place is not None:
            named = table.engines.values() if place == ENGINE else [place]
            out[kind.brings] = (place, tuple(e for f in named for e in of[f].members))
    return out


def scripts_run_in(ctx: Context) -> frozenset[str]:
    """Each environment the run layer's table runs a script of the person's in (`scripts_run`): the
    environments that take the packages the projects list (models.md § 2; jobs.md § 1.3)."""
    return frozenset(e for _, environments_ in scripts_run(ctx).values() for e in environments_)


def program_environment(ctx: Context, name: str) -> str:
    """The environment femkit's own program ``name`` runs in: the family the run layer's table's
    `[programs]` names for it, by its name, which is its plain environment's (jobs.md § 1.3; envs.md
    § 3.5)."""
    return tools(ctx).programs[name]


def control(ctx: Context) -> ControlDefinition:
    """The channel order and the control environment's packages, loaded once per invocation."""
    return _cached(ctx, "control")


def managers(ctx: Context) -> dict[str, ManagerKind]:
    """The manager kinds, loaded once per invocation."""
    return _cached(ctx, "managers")


def home(ctx: Context) -> homerule.HomeRule:
    """femkit's home rule under the context's definitions, loaded once per invocation: what the install
    script's data carries of it (envs.md § 8)."""
    return _cached(ctx, "home")


def schedulers(ctx: Context) -> dict[str, SchedulerKind]:
    """The scheduler kinds, loaded once per invocation."""
    return _cached(ctx, "schedulers")


def where(ctx: Context) -> dict[str, WhereWords]:
    """What each place a process runs says, loaded once per invocation: what to do after a killed
    install step there, and bootstrap's warning (envs.md § 7.3)."""
    return _cached(ctx, "where")


def programs(ctx: Context) -> dict[str, Program]:
    """The programs that run inside an environment, loaded once per invocation."""
    return _cached(ctx, "programs")


def program_source(path: str) -> Path:
    """Where a program a stage's job or a check runs lies, by its path from the femkit package
    (workflow.md § 2.1)."""
    return Path(documents.__file__).resolve().parent.parent / path


def program_files(held: list[str]) -> dict[str, bytes]:
    """The files of femkit's that hold the programs and modules ``held``, each by its path from the
    femkit package, with its bytes as femkit's checkout holds it: the `__init__.py` of each package on
    their way, taken from the paths alone, in order, then each of ``held``, in its order (jobs.md
    § 1.1) — what a run's zip holds of femkit's, and what `project stubs` writes of the modules a
    script may import (translation.md § 9)."""
    packages = dict.fromkeys(str(PurePosixPath(package, "__init__.py")).removeprefix("./")
                             for p in held for package in PurePosixPath(p).parents)
    return {p: persist.read_bytes(program_source(p)) for p in [*sorted(packages), *held]}


def artifacts(ctx: Context) -> dict[str, Artifact]:
    """The artifact types, loaded once per invocation."""
    return _cached(ctx, "artifacts")


def stages(ctx: Context) -> Stages:
    """The stage declarations, loaded once per invocation."""
    return _cached(ctx, "stages")


def meshers(ctx: Context) -> dict[str, MesherDefinition]:
    """The meshers, loaded once per invocation."""
    return _cached(ctx, "meshers")


def converters(ctx: Context) -> dict[str, ConverterDefinition]:
    """The converters, loaded once per invocation."""
    return _cached(ctx, "converters")


def formulations(ctx: Context) -> dict[str, FormulationDefinition]:
    """The formulations, loaded once per invocation."""
    return _cached(ctx, "formulations")


def units(ctx: Context) -> Units:
    """The unit table, read once per invocation (core.md § 11)."""
    return ctx.cached("units", lambda: Units(_cached(ctx, "units")))


def properties(ctx: Context) -> dict[str, Property]:
    """The property list, loaded once per invocation."""
    return _cached(ctx, "properties")


def keys(ctx: Context) -> dict[str, KeyTable]:
    """femkit's keys, each table of map keys by its name, loaded once per invocation (translation.md
    § 4)."""
    return _cached(ctx, "keys")


def dispersion(ctx: Context) -> Dispersion:
    """The variables and the dispersion models, loaded once per invocation."""
    return _cached(ctx, "dispersion")


def importers(ctx: Context) -> dict[str, Importer]:
    """The importers, loaded once per invocation."""
    return _cached(ctx, "importers")


def step_kinds(ctx: Context) -> dict[str, StepKind]:
    """The step kinds, loaded once per invocation."""
    return _cached(ctx, "step_kinds")


def machine(ctx: Context, binding: states.Binding) -> states.Machine:
    """The machine ``binding`` names, read from its table under the context's definitions and bound
    to the predicates and values its domain gives, once per invocation (core.md § 7)."""
    return ctx.cached(f"states/{binding.machine}",
                      lambda: states.load(state_file(ctx.definitions, binding.machine), binding))


def templates(ctx: Context) -> dict[str, Path]:
    """The project templates, listed once per invocation."""
    return _cached(ctx, "templates")


def groups(ctx: Context) -> dict[str, CommandGroup]:
    """The command groups by their names, in the order of work, loaded once per invocation: what the
    command line's help and the page read (api.md § 6)."""
    return _cached(ctx, "groups").groups


# ------------------------------------------------------------------ each type under a folder of its own

def load_stages(root: Path, parts: Mapping[str, str | None] | None = None,
                operations: Mapping[str, type] | None = None) -> Stages:
    """The stage kinds as the two passes leave them; and, given ``parts`` — the project layout's part
    kinds, each with its script, none for one holding none, as the layout's one reader reads it — and
    ``operations`` — each registered operation's request model by its name — each part a kind brings
    one the layout declares, `{part_script}` named only where that part holds a script, and the
    closing step's operation one of them, whose request has each field it fills. The layout's model
    and reader are the projects domain's, and the operations the registry's, above this one, so
    `schema check` gives them, last (definitions.md § 2.3)."""
    state = loaded(root)
    held = state.type("stages")
    if parts is None and operations is None:
        return held
    errors = _at(located(root, "stages"), Stages, held.references(
        {"parts": parts, "operations": operations, "programs": frozenset(paths(state.type("programs")))}))
    if errors:
        raise errors[0]
    return held


def load_states(root: Path, context: dict | None = None) -> dict[str, states.StateTable]:
    """Every machine's table; given ``context`` — the registered operations, as `schema check` gives
    them, last — read again against it (core.md § 7)."""
    return typed(root, "states") if context is None else _states(root, {}, context)


def load_groups(root: Path, context: dict | None = None) -> Groups:
    """The command groups; given ``context`` — the registered operations' names, as `schema check`
    gives them, last — read again against them, one to one (api.md § 6)."""
    return typed(root, "groups") if context is None else _groups(root, {}, context)


# ------------------------------------------------------------------ the one list

def _type(files: str, model: type | None, load: Callable[[Path, Mapping[str, Any]], Any]) -> Any:
    return field(metadata={"files": files, "model": model, "load": load})


@dataclass(frozen=True)
class Catalogue:
    """Every shipped definition, one field per type, each with where its files are under the
    folder of definitions, its model and its reader, handed that folder and every type loaded
    before it: the one list the catalogue, `schema check`, `schema docs` and the format pages read,
    in the order the types load — each after every type it reads its values by (definitions.md
    §§ 2.1–2.2). A template has no model of its own: it is a project, read through the part
    schemas (projects.md § 7)."""

    control: ControlDefinition = _type("channels.txt, control.txt", ControlDefinition, _control)
    tools: ToolsTable = _type("jobs/tools.toml", ToolsTable, _tools)
    environments: Environments = _type("environments/<name>.toml", EnvironmentDefinition, _environments)
    managers: dict[str, ManagerKind] = _type("managers/<kind>.toml", ManagerKind, _managers)
    process: ProcessStart = _type("process.toml", ProcessStart, _process)
    naming: Naming = _type("naming.toml", Naming, _naming)
    home: homerule.HomeRule = _type(homerule.FILE, homerule.HomeRule, _home)   # the core's name for it: its loader lies below
    programs: dict[str, Program] = _type("programs.toml", Program, _programs)
    schedulers: dict[str, SchedulerKind] = _type("schedulers/<kind>.toml", SchedulerKind, _schedulers)
    where: dict[str, WhereWords] = _type("where.toml", WhereWords, _where)
    units: UnitTable = _type("units.toml", UnitTable, _unit_table)
    formulations: dict[str, FormulationDefinition] = _type("formulations/<family>.toml", FormulationDefinition,
                                                           _formulations)
    artifacts: dict[str, Artifact] = _type("artifacts.toml", Artifact, _artifacts)
    stages: Stages = _type("stages.toml", Stages, _stages)
    meshers: dict[str, MesherDefinition] = _type("meshers/<id>.toml", MesherDefinition, _meshers)
    converters: dict[str, ConverterDefinition] = _type("converters/<id>.toml", ConverterDefinition, _converters)
    properties: dict[str, Property] = _type("properties.toml", Property, _properties)
    dispersion: Dispersion = _type("dispersion.toml", Dispersion, _dispersion)
    step_kinds: dict[str, StepKind] = _type("step_kinds.toml", StepKind, _step_kinds)
    importers: dict[str, Importer] = _type("importers/<source>.toml", Importer, _importers)
    keys: dict[str, KeyTable] = _type("keys.toml", KeyTable, _keys)
    maps: dict[str, FormulationMap] = _type("engines/<engine>/formulations/<formulation>.toml", FormulationMap, _maps)
    engines: dict[str, Engine] = _type("engines/<engine>/engine.toml", EngineFile, _engines)
    states: dict[str, states.StateTable] = _type("states/<machine>.toml", states.StateTable, _states)
    templates: dict[str, Path] = _type("templates/<name>/", None, _templates)
    groups: Groups = _type("groups.toml", Groups, _groups)
    commandline: commandline.CommandLine = _type("commandline.toml", commandline.CommandLine, _commandline)
    reports: reports.Reports = _type("reports.toml", reports.Reports, _reports)


#: The catalogue's types, by their names, in the list's order.
_KINDS = tuple(f.name for f in fields(Catalogue))
