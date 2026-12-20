"""The one list of where operations live and of where part schemas and their checks live; what the
server loads before it starts, handed to it; the run layer's answers the design layer is handed (the
one place that binds modules across the two layers, framework.md § 7.1); what `schema check` and
`schema docs` read of the registry, handed to `reference.py`, which imports nothing of this module,
and `schema docs` handed in turn, by its one slot, to the operations that run its plan within their
own; and the verbs and the state machines' bindings, handed down at femkit's start (api.md § 6)."""

from __future__ import annotations

import importlib
from typing import Callable, Iterable

from femkit import page
from femkit.core import actions, schema, states
from femkit.core.operations import Context, Operation
from femkit.core.schema import Model
from femkit.definitions import catalogue
from femkit.definitions.requests import SCHEMA_CHECK, SCHEMA_DOCS, provide_docs
from femkit.envs import state as env_state
from femkit.projects import checking, schemas
from femkit.projects import state as project_state
from femkit.server import startup


def _choices() -> dict[str, Callable[[Context], Iterable[str]]]:
    """Each declaration a request field may name its values by (`choices`, core.md § 2), and what
    gives the names it holds: the catalogue's loader, called when a help or a refusal is built,
    with the context it is asked under, so its names are that context's definitions'
    (definitions.md § 2.2) — the importers, the environments, the templates, the engines."""
    from femkit.definitions import catalogue
    return {"importers": catalogue.importers, "environments": catalogue.environments,
            "templates": catalogue.templates, "engines": catalogue.engines}


DOMAINS = (
    "femkit.config.operations",
    "femkit.envs.operations",
    "femkit.jobs.operations",
    "femkit.jobs.setup",
    "femkit.projects.operations",
    "femkit.materials.operations",
    "femkit.reference",
    "femkit.models.operations",
    "femkit.workflow.operations",
    "femkit.jobs.study",
    "femkit.results.operations",
    "femkit.server.operations",
    "femkit.server.build",
    "femkit.server.webtest",
)

#: The modules that own part schemas or a part of one (projects.md § 6), each declaring what it
#: registers in one shape, `REGISTERS` (`checking.Registration`), filled only with what it has: its
#: part schemas by the key a layout names each by, the check of each schema it checks (projects/checking.py), what
#: states the keys a declaration gives beside a schema (web.md § 8.3) — a physics' formulation and its
#: kinds, a step's kind, a material's properties — and, for the project file, what gives the packages
#: the projects declare (envs.md § 3.6). A component's assignment is the materials package's,
#: checked after the component's own; a global library's material is offered what changed in
#: femkit's shipped one, after the material's own check.
PARTS: tuple[str, ...] = (
    "femkit.models.project",
    "femkit.materials.material",
    "femkit.materials.library",
    "femkit.geometry.component",
    "femkit.materials.assign",
    "femkit.models.physics",
    "femkit.geometry.recipe",
    "femkit.models.observables",
    "femkit.models.study",
    "femkit.models.defs",
)


def registrations() -> list[tuple[str, checking.Registration]]:
    """What each module of ``PARTS`` registers, by its name, in their order; imports them only when
    called."""
    return [(name, importlib.import_module(name).REGISTERS) for name in PARTS]


#: What each name registered with the door and the check frame in this process (`register_parts`),
#: by its name: each module of ``PARTS``, at each start, and a test's own.
_REGISTERED: dict[str, checking.Registration] = {}


def _hand_parts(registered: dict[str, checking.Registration]) -> None:
    """Every name's registration handed to the door and the check frame together (projects.md § 6):
    each part schema by its key, then each check and what states the keys a declaration gives beside
    a schema (web.md § 8.3), in the order the names were first registered — then held as what was
    registered. One key with two models, or a check, or keys, of a schema no name registered, is
    refused, as a defect, and nothing is handed."""
    models: dict[str, type[Model]] = {}
    for name, registers in registered.items():
        for key, model in registers.schemas.items():
            held = models.setdefault(key, model)
            if held is not model:
                raise RuntimeError(f"the part schema {key!r} is registered twice: {held.__name__} and "
                                   f"{model.__name__}")
    checks: dict[str, tuple[checking.Check, ...]] = {}
    keys: dict[str, tuple[checking.Stated, ...]] = {}
    for name, registers in registered.items():
        for key, check in registers.checks.items():
            if key not in models:
                raise RuntimeError(f"{name} checks the part schema {key!r}, which no module registered")
            checks[key] = (*checks.get(key, ()), check)
        for key, stated in registers.keys.items():
            if key not in models:
                raise RuntimeError(f"{name} states keys beside the part schema {key!r}, which no module registered")
            keys[key] = (*keys.get(key, ()), stated)
    schemas.provide(models)
    checking.provide(checks, keys)
    _REGISTERED.clear()
    _REGISTERED.update(registered)


def register_parts(name: str, registers: checking.Registration) -> None:
    """What the module ``name`` registers — its `REGISTERS` — registered with the door and the
    check frame beside every other name's, replacing what ``name`` registered before (api.md § 6):
    the one call femkit's start makes for each module of ``PARTS``, by its name (`part_checks`), and
    the call a test makes for a part kind or a check of its own, under a name of its own, within its
    process — and, at its end, with nothing, by the same call, so what it added reaches no other test
    (testing.md § 2.1)."""
    _hand_parts({**_REGISTERED, name: registers})


def part_checks() -> dict[str, tuple[checking.Check, ...]]:
    """Every check the modules of ``PARTS`` declare, by the key of the schema it checks, each
    registered with the check frame (projects/checking.py), in the order of ``PARTS``, and every
    part schema with the door, and what states the keys a declaration gives beside a schema (web.md
    § 8.3) — every module's registration handed at once, as a module may check another's schema."""
    declared: dict[str, tuple[checking.Check, ...]] = {}
    registered = dict(_REGISTERED)
    for name, registers in registrations():
        registered[name] = registers
        for key, check in registers.checks.items():
            declared[key] = (*declared.get(key, ()), check)
    _hand_parts(registered)
    return declared


#: The modules that bind a state machine of femkit's (core.md § 7), each declaring its bindings as
#: `states.Binding`s among its names: what femkit's start hands the state machines down, every one, so
#: `schema check` holds every table to its binding one to one.
MACHINES: tuple[str, ...] = (
    "femkit.envs.control",
    "femkit.envs.state",
    "femkit.jobs.record",
    "femkit.jobs.runs",
    "femkit.jobs.stages",
    "femkit.projects.demos",
    "femkit.projects.state",
    "femkit.server.state",
)


def machines() -> list[states.Binding]:
    """Every binding the modules of ``MACHINES`` declare, in their order, each once; imports them only
    when called."""
    found = {id(b): b for name in MACHINES for b in vars(importlib.import_module(name)).values()
             if isinstance(b, states.Binding)}
    return list(found.values())


#: The verbs each name handed the vocabulary in this process (`register_verbs`): each module of
#: ``DOMAINS``, at each start, its operations' verbs, and a test's own.
_VERBS: dict[str, tuple[actions.Verb, ...]] = {}


def register_verbs(name: str, verbs: Iterable[actions.Verb]) -> None:
    """The verbs the module ``name`` declares, handed to the vocabulary beside every other name's,
    replacing what ``name`` handed before (`actions.provide`; api.md § 6): the one call femkit's start
    makes for each module of ``DOMAINS``, its operations' verbs, and the call a test makes for verbs of
    its own, under a name of its own — and, at its end, with nothing, by the same call (testing.md
    § 2.1). Two verbs of one name handed by two names are a defect, and nothing is handed."""
    handed = {**_VERBS, name: tuple(verbs)}
    seen: dict[str, actions.Verb] = {}
    for held in handed.values():
        for v in held:
            if seen.setdefault(v.name, v) is not v:
                raise RuntimeError(f"the verb {v.name!r} is handed twice")
    actions.provide(seen.values())
    _VERBS.clear()
    _VERBS.update(handed)


def _packages() -> Callable:
    """What gives the packages the projects under the projects root declare (envs.md § 3.6):
    what the one module of ``PARTS`` that registers it declares — none or two, a defect."""
    given = [(name, r.packages) for name, r in registrations() if r.packages is not None]
    if len(given) != 1:
        raise RuntimeError(f"{len(given)} modules of PARTS give the packages the projects declare, not one: "
                           f"{', '.join(name for name, _ in given) or 'none'}")
    return given[0][1]


def operations() -> dict[str, Operation]:
    """Every declared operation by name; imports the domains' modules only when called. femkit's
    start (api.md § 6): every part schema is registered with the door, and every part's check with
    the check frame, first, and what gives the names of each declaration a request field may name
    in `choices`; a verb of femkit's that names no registered operation, or another's request, is
    refused; and the server is handed what it loads before it starts — the page's declaration,
    against these operations (web.md §§ 4, 8.1); and the envs domain is handed what gives the packages
    the projects under the projects root declare, as the module of PARTS that registers it declares
    it (envs.md § 3.6); and the design layer is handed the run layer's answers it says — whether a job
    runs in a folder, and where a script of the person's runs (`_bind_run_layer`; framework.md § 7.1);
    and `schema check` and `schema docs` are handed what they read of the registry, and `schema docs`
    itself, by its one slot, to the operations that run its plan within their own (`_bind_reference`);
    and the vocabulary is handed every registered operation's verb (`register_verbs`), and the state machines
    every binding the modules of ``MACHINES`` declare (`states.provide`), so neither is ever looked
    up in what happens to be imported (core.md § 7) — a verb of femkit's naming no chapter of the
    manual refused."""
    part_checks()
    env_state.provide(_packages())
    for declaration, names in _choices().items():
        schema.provide(declaration, names)
    found: dict[str, Operation] = {}
    declared: dict[str, list[actions.Verb]] = {}
    for module_name in DOMAINS:
        module = importlib.import_module(module_name)
        for value in vars(module).values():
            if isinstance(value, Operation):
                if value.name in found and found[value.name] is not value:
                    raise RuntimeError(f"operation {value.name!r} is declared twice")
                found[value.name] = value
                declared.setdefault(module_name, []).append(value.verb)
    _bind_run_layer()
    ours = [v for v in actions.declared() if v.request.__module__.startswith("femkit.")]   # a test's own are its own
    unexplained = sorted(v.name for v in ours if v.manual is None)
    if unexplained:
        raise RuntimeError(f"verbs naming no chapter of the manual: {', '.join(unexplained)}")
    stray = sorted(f"{v.name} ({v.request.__name__})" for v in ours
                   if v.name not in found or found[v.name].verb != v)
    if stray:
        raise RuntimeError(f"verbs naming no registered operation, or with another's request: {', '.join(stray)}")
    for module_name, verbs in declared.items():
        register_verbs(module_name, verbs)
    states.provide(machines())
    found = dict(sorted(found.items()))
    _bind_reference(found)
    startup.register(startup.Load(what="the page's definition, page.toml", code="page-does-not-load",
                                  load=lambda ctx: page.load(offered(found, "page"), ctx.definitions,
                                                            catalogue.state(ctx)),
                                  next=(actions.command(SCHEMA_CHECK),)))
    return found


def offered(ops: dict[str, Operation], surface: str) -> dict[str, Operation]:
    """The operations a surface offers, by their declared `surfaces` (api.md § 2): the one place
    each surface's set is decided — the command line's commands, the page's routes and the page
    declaration's check."""
    return {name: op for name, op in ops.items() if surface in op.surfaces}


def _bind_run_layer() -> None:
    """The run layer's answers, handed to the design layer, which imports nothing of it (framework.md
    § 7.1): the projects domain's — whether a job runs in a folder, and the jobs' addresses a move
    carries (`jobs.folder.for_projects`); and the check frame's — where a script of the person's runs
    and what it may import there, the environments that take a project's packages, and where a
    project's `definitions.py` runs (`jobs.writing.for_checks`)."""
    from femkit.jobs import folder, writing
    project_state.provide(folder.for_projects())
    checking.provide_scripts(writing.for_checks())


def _bind_reference(found: dict[str, Operation]) -> None:
    """What `schema check` and `schema docs` read of the registry, handed to `reference.py`, which
    this module imports for those operations and which imports nothing of it (framework.md § 1):
    every operation, ``found``, and those the page offers; every part schema the modules of
    ``PARTS`` declare, by its key; and the module of ``MACHINES`` that binds each state machine, by
    the machine's name. In the same call, `schema docs` itself, by the one slot beside its verb
    (`definitions/requests.py`), which the operations that run its plan within their own read —
    `env bootstrap` and the page's — since they lie below `reference.py` and import nothing of it
    (api.md §§ 2, 6)."""
    from femkit import reference
    reference.provide(reference.Registered(
        operations=found, page=offered(found, "page"),
        parts={key: model for _, registers in registrations() for key, model in registers.schemas.items()},
        bound={b.machine: name for name in MACHINES for b in vars(importlib.import_module(name)).values()
               if isinstance(b, states.Binding)}))
    provide_docs(found[SCHEMA_DOCS.name])
