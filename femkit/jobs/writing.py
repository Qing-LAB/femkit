"""Folder writing (jobs.md § 1.1): a stage of the design layer becomes its stage folder by its kind's
slots, each filled from its source, and the context its kind lists — nothing else reaches it — its
request and its files, which `study prep` writes through the jobs domain's one writer of a folder
(`folders.write`) at the path the door forms (`door.stage_folder`, projects.md § 6); and a study's
stages become its jobs, which are the boxes of its graph (jobs.md § 1.2; `graph.boxed`): the
geometry job, the study's shared box of geometries, and one job for each case's box, in the engine,
each holding its stages in order, each named by § 1.2's one rule and resourced by its one rule
(`jobs_of`); and a job's next steps, as its state allows them, the line prep wrote for it to end with
among them once every stage finished (`job_steps`) — the one way the job commands and `study flow`'s
boxes give them (§ 5.5).

A stage's request: the command — a solve's its form's — and `before` and the check rendered from the
kind's filled slots with the core's one grammar (`render_arguments`, core.md § 2.1), each
placeholder one of `stages.toml`'s closed list (`placeholders`, workflow.md § 2.1) — `{python}` and
`{zip}` left the run's own (jobs.md § 2), each record of the run by its name in the catalogue of a
run's files, `{part_script}` the script of the part it brings by the name the project layout fixes
for it (`Layout.script`) — or one of the kind's documents or roles, or a program its tool gives;
each femkit program by its path in femkit's one table of its programs, which femkit's zip holds it
at (jobs.md § 1.1); apart from them, each module of femkit's the script of the part it brings
imports, by its path too, `imports`, a run fact read here from that script (`scripts.imports`;
translation.md § 9; framework.md § 7.1); the environment its job uses of the family its tool runs
in, as placed (`environment`, jobs.md § 1.3); `one_process` as the table says; the documents it is
handed, the files of the part it brings and, for a solve, every file of its input as femkit rendered
it, as its inputs; the outputs it gives, a check handed each it does not name after its arguments; a
share for each input, taken from the stage before it, `placed` and what it `takes_from` as its kind
declares, each linked into the run by its name; for a solve whose engine's route names a cut, the
cut, its `{ranks}` the process count prep fixed (jobs.md § 4, block 11) — a program of a kind
declared `by_role` handed each as `ROLE={share:NAME}`; and the stage's own counts, from the study's
table its kind asks, one process where the table says so (`counts`, jobs.md § 1.2). Beside the
request, the documents and `stage.json`, its record (workflow.md § 4).

Each document a stage is handed is the one its record holds, built by identity's builders
(`identity.built`) from the listed context alone; a solve's `parameters`, derived from its writer
input through its engine's write, is written beside them and is no part of its record; so is a
stage's values document, what its script reads under `defs`, derived from its record and those of the
stages it takes from — a geometry's from its `inputs`, a translate stage's from its sets, an observe
stage's from its sets and what its solve's engine was given (`values_of`; workflow.md § 4; translation.md
§ 9).
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping

from femkit.core import actions, persist, states
from femkit.core.errors import Unstated, UsageError
from femkit.core.operations import Context
from femkit.core.schema import render, render_arguments
from femkit.core.sentence import count, parsed, say
from femkit.core.schema import path_fields
from femkit.definitions import catalogue
from femkit.definitions.stages import ENGINE, PARSER, PART_SCRIPT, RANKS, ZIP, Artifact
from femkit.programs.engines.form import ROW, Form, rows
from femkit.programs import documents
from femkit.programs.stages import finished
from femkit.envs.requests import ENV_LIST
from femkit.jobs import folders, layout, prepare, stages
from femkit.jobs.request import PYTHON, SHARE, JobRequest, NextStep, wall_seconds
from femkit.jobs.script import MARK, NextLine
from femkit.models import axes, cases, defs, definitions, inputs, physics, scripts
from femkit.models.inputs import Rendered, base
from femkit.models.study import Resources
from femkit.projects import checking, state
from femkit.projects.door import Opened, ProjectPart, job_folder
from femkit.projects.layout import read_once
from femkit.workflow import identity
from femkit.workflow.graph import GEOMETRY, Derived, Made, boxed

# ------------------------------------------------------------------ a stage's own counts and environment

def table(ctx: Context, opened: Opened, study: ProjectPart, kind: str) -> Resources:
    """The study's resource table a stage of ``kind`` asks, as the run layer's table names it for
    the kind (jobs.md §§ 1.2, 1.3), read by the field the study's schema declares — the one reader of
    them; refused, `Unstated` · `resource-unstated`, where the study states none."""
    name = catalogue.tools(ctx).kinds[kind].resources
    held: Any = study.data
    for step in name.split("."):
        held = getattr(held, step, None) if held is not None else None
    if held is None:
        raise Unstated(say("the study {study} has no {table}: add it, with the resources its {kind} stages ask",
                           study=study.address.name, table=f"[{name}]", kind=kind),
                       tuple(state.checking(ctx, opened.project.root, opened.layout, opened.project, opened)),
                       code="resource-unstated", subject=name)
    return held


def gpus(ctx: Context, kind: str, table_of: Callable[[str], Resources]) -> int:
    """The GPUs a stage of ``kind`` asks inside its job (jobs.md § 1.2): none for a kind that runs one
    process, whatever its table states; any other, its table's, the study's resource table
    ``table_of`` gives its kind (`table`), read for such a kind alone."""
    return 0 if catalogue.tools(ctx).kinds[kind].one_process else table_of(kind).gpus


def counts(ctx: Context, kind: str, asked: Resources) -> Resources:
    """What a stage of ``kind`` states inside its job, from the study's table it asks, ``asked``
    (jobs.md § 1.2): a kind that runs one process, one rank, the table's cores — its ranks × threads
    — as its threads; any other, the table's counts; its GPUs, as `gpus` says. Its job's request
    states the queue, the wall and the memory."""
    held = gpus(ctx, kind, lambda _: asked)
    if catalogue.tools(ctx).kinds[kind].one_process:
        return Resources(ranks=1, threads=asked.cores, gpus=held)
    return Resources(ranks=asked.ranks, threads=asked.threads, gpus=held)


def family(ctx: Context, s: Made, engine: str) -> str:
    """The family of environments the stage ``s``'s tool runs in, in a study prepared for ``engine``:
    where the run layer's one table says its tool runs — its kind's row, or its tool's row among the
    type its kind names; `engine` the family of ``engine`` (jobs.md § 1.3) — the table's one reader of
    where a stage runs."""
    tools = catalogue.tools(ctx)
    routed = s.declared.tool not in (None, ENGINE)
    return tools.family(tools.place(s.kind, s.declared.tool if routed else None, s.tool if routed else None), engine)


def environment(ctx: Context, s: Made, engine: str, job: Iterable[Made], table_of: Callable[[str], Resources]) -> str:
    """The environment the stage ``s`` runs in, in a study prepared for ``engine``, its job holding the
    stages ``job``, each asking the study's resource table ``table_of`` gives its kind (`table`): of the
    family its tool runs in (`family`), the GPU environment where a stage of the job in that family
    asks GPUs (`gpus`), else the plain one; refused, `no-such-environment`, naming the family, where
    one asks GPUs and the family has none (jobs.md §§ 1.3, 3; envs.md § 3.5). The one choice of where
    a stage runs, alike for every stage of its job in one family: its request names it, and every
    reader takes its answer, never choosing again. The design layer's stage holds none of it
    (framework.md § 7.1)."""
    mine = family(ctx, s, engine)
    held = catalogue.families(ctx)[mine]
    asking = [m for m in job if family(ctx, m, engine) == mine and gpus(ctx, m.kind, table_of) > 0]
    if not asking:
        return held.plain
    if held.gpu is None:
        raise UsageError(say("its job's {kind} stage asks {gpus}, and {family} has no GPU environment",
                             kind=asking[0].kind, gpus=say(count(gpus(ctx, asking[0].kind, table_of), "GPU")),
                             family=mine),
                         (actions.command(ENV_LIST),), code="no-such-environment", subject=mine)
    return held.gpu


def _running(ctx: Context) -> dict[str, checking.Running]:
    """For each part kind a stage kind brings, where the run layer's table runs its script
    (`catalogue.scripts_run`), with the modules it may import there: what every environment that place
    means provides (jobs.md § 1.3; models.md § 5.2), never an environment's own name or flags."""
    environments = catalogue.environments(ctx)
    return {brings: checking.Running(place, frozenset.intersection(
                *(frozenset(environments[e].provides.modules) for e in named)))
            for brings, (place, named) in catalogue.scripts_run(ctx).items()}


def for_checks() -> checking.ScriptsAnswer:
    """The run layer's answers the check frame is handed at femkit's start through the registry
    (framework.md § 7.1; api.md § 6), each read from the run layer's one table (jobs.md § 1.3): for
    each part kind a stage kind brings, where its script runs and the modules it may import there;
    each environment that takes the packages a project lists; and the environment a project's
    `definitions.py` runs in, where the table runs prep's definitions program."""
    return checking.ScriptsAnswer(
        running=_running, taking=catalogue.scripts_run_in,
        definitions=lambda ctx: catalogue.program_environment(ctx, definitions.DEFINITIONS))


@dataclass(frozen=True)
class Placed:
    """A stage placed on one machine (framework.md § 7.1): the design layer's stage, read and never
    changed; the environment its job uses of its tool's family, folder writing's one choice
    (`environment`); and its folder in the machine's run folder, `runs/<study>/<machine>/<kind>/<id>/`
    (jobs.md § 1). The run layer's own object: the stage holds neither."""

    stage: Made
    environment: str
    folder: Path


@dataclass(frozen=True)
class SolveInput:
    """A solve's input at one set of its case's loop, as prep rendered it from its engine's parser's
    form (models.md § 9.1)."""

    form: Form
    rendered: dict[str, Rendered]


def folder_of(ctx: Context, placed: Placed, on: Mapping[str, Placed], table: Resources, engine: str,
              artifacts: Mapping[str, Artifact], given: list[SolveInput] | None = None,
              solves: Mapping[str, list[SolveInput]] | None = None,
              opened: Opened | None = None) -> tuple[JobRequest, dict[str, bytes]]:
    """The stage folder of the stage ``placed`` places, its kind asking the study's resource table
    ``table``, in a study prepared for ``engine`` (jobs.md § 1.1), each stage it takes from placed as
    ``on`` places it, each file named by its type's row among ``artifacts``, the study's as it was
    derived (`graph.Derived`): its request, and every file beside it, by its name there. A solve of a case
    with a loop holds one input for each set, with its own parameters and what its groups check holds
    to the geometry, that set's alone, in `sets/<name>/`, and names its sets — or, where its engine
    runs the loop itself, its one input and what its groups check holds, every set's, once, each set's
    own parameters in `sets/<name>/`, its check handed each set's outputs below the set's folder, and
    says so, `loop`; a stage reading it takes each set's files, each by its role below its set, and
    gives each set's outputs in the set's folder of its run (jobs.md § 5.6; models.md § 9.1). Each document derived from its record is built by its kind's builder (`DERIVED`):
    its values document (`values_of`), an observe stage's with what its solve's engine was given, its
    input among ``solves`` — none for one held back — as its script in the project ``opened`` reads it;
    what a solve's groups check holds to the built geometry (`on_groups_of`); and a read's, a translate
    stage's or an observe stage's attributes document (`identity.attributes_of`)."""
    s = placed.stage
    kind = s.declared
    programs, files_ = catalogue.programs(ctx), layout.read_once(ctx)
    docs = dict(kind.documents)
    built = {d: persist.json_text(s.documents[d]).encode("utf-8") for d in docs if d in s.documents}
    derived = {d: held for d in docs if d in DERIVED
               and (held := DERIVED[d](Deriving(ctx, s, engine, solves or {}, opened))) is not None}
    # Each document a solve holds one of for each set of its case's loop, in the set's folder, so each
    # set stands alone (jobs.md § 5.6): what it asked, and what its groups check holds to the geometry —
    # the latter once, every set's, where its engine runs the loop in one run.
    own = s.own_loop
    each: dict[str, list[dict]] = {}
    if given is not None and documents.PARAMETERS in docs:
        each[documents.PARAMETERS] = [documents.make(documents.PARAMETERS, rows=held) for held in (
            [inputs.rows_at(given[0].form, n) for n in s.sets] if own else [rows(g.form) for g in given])]
    if documents.ON_GROUPS in derived and not own:
        whole = derived.pop(documents.ON_GROUPS)
        each[documents.ON_GROUPS] = [{**whole, "sets": [one]} for one in whole["sets"]]
    built |= {d: persist.json_text(held).encode("utf-8") for d, held in derived.items()}
    by_set: dict[str, bytes] = {}
    for d, held in each.items():
        if s.sets:
            by_set |= {f"{documents.SET_INPUTS}/{n}/{docs[d]}": persist.json_text(h).encode() for n, h in zip(s.sets, held)}
        else:
            built[d] = persist.json_text(held[0]).encode()
    held = counts(ctx, s.kind, table)
    script = read_once(ctx).script(kind.brings) if kind.brings is not None else None
    fixed = {p: "{" + p + "}" if p in (PYTHON, ZIP) else str(held.ranks) if p == RANKS else script
             if p == PART_SCRIPT else files_.name(p) for p in catalogue.stages(ctx).placeholders}
    values: dict[str, str | None] = {**fixed, **docs, **s.programs}
    values |= {role: artifacts[ty].file for role, ty in s.gives.items()}
    values |= {role: None for role, asked in s.asked.items() if not asked}
    # Every other name the run holds — what it gives, its documents and what its part brings — and each
    # name two of its takes share.
    occupied = {*(artifacts[ty].file for ty in s.gives.values()), *docs.values(), *s.brings}
    twice = [artifacts[i.type].file for i in s.takes.values()]
    occupied |= {f for f in twice if twice.count(f) > 1}

    def linked(role: str, file: str, placed: bool = False) -> str:
        """The name a file taken for ``role`` stands under in the run (jobs.md § 2): the name its program
        reads it by where it is placed; else its own, but where the run holds another file of that
        name, as the pass-through gives the `mesh.msh` it takes — then its role before it, as a
        folder."""
        return f"{role}/{file}" if file in occupied and not placed else file

    for role, i in s.takes.items():
        if i.placed and artifacts[i.type].file in occupied:
            raise UsageError(say("{file}, which {role} is read by, is a name its run holds already",
                                 file=artifacts[i.type].file, role=role), code="placed-twice", subject=role)
    share_of = {role: "{" + f"{SHARE}:{linked(role, artifacts[i.type].file, i.placed)}" + "}"
                for role, i in s.takes.items()}
    values |= share_of
    reading = s.sets if s.sets and given is None else None     # a stage that reads each set's files

    def taken(role: str, i) -> list[tuple[str, str]]:
        """Each file the stage takes for an input, with its role: below each set's folder, where its
        source runs a case's loop."""
        file = artifacts[i.type].file
        return [(f"{n}/{role}", f"{n}/{file}") for n in i.source.sets] if i.source.sets else [(role, file)]

    def rendered(template: list[str] | None) -> list[str] | None:
        """``template`` rendered, each femkit program it names by its path in femkit's zip."""
        return None if template is None else render_arguments(template, values)

    ran: list[str] = []                   # each program its tool gives that the form's command names
    if given is not None:
        command = rendered(list(given[0].form.command))
        ran = [s.programs[n] for a in given[0].form.command for n in _names_in(a) if n in s.programs]
    else:
        command = rendered(s.program)
        if kind.by_role:
            command += [f"{role}={{{SHARE}:{linked(role, file, i.placed)}}}" for r, i in s.takes.items()
                        for role, file in taken(r, i)]
    check = rendered(s.check)
    named_roles = {p for a in s.check for p in _names_in(a)}     # a check is handed each output it does not name,
    #                                                              or, in a loop the engine runs, every set's

    def given_files(ty: str) -> list[str]:
        """An output's files: a standard form one for each set it reads, in the set's folder — the read
        gives one for each set (models.md § 9.1) — any other once, over the loop."""
        file = artifacts[ty].file
        return [f"{n}/{file}" for n in reading] if reading and artifacts[ty].form is not None else [file]

    listed = [artifacts[ty].file for ty in s.gives.values()]
    outputs = [f for ty in s.gives.values() for f in given_files(ty)]
    check += finished.of_sets(listed, s.sets) if own else \
        [f for role, ty in s.gives.items() if role not in named_roles for f in given_files(ty)]
    files = {name: built[d] for d, name in docs.items() if d in built}
    files |= s.brings | by_set
    if given is not None:
        files |= {(f"{documents.SET_INPUTS}/{n}/{name}" if n is not None else name): r.text.encode("utf-8")
                  for n, g in zip(s.each_input, given) for name, r in g.rendered.items()}
    request = JobRequest(
        name=f"{s.kind}-{cases.short(s.id)}", environment=placed.environment, command=command,
        inputs=sorted(files), resources=held,
        programs=sorted(identity.programs_in([s.program, s.check, s.before, ran], programs)),
        imports=scripts.imports(opened, s.part) if opened is not None and s.part is not None
        and kind.brings is not None else [],
        one_process=catalogue.tools(ctx).kinds[s.kind].one_process,
        outputs=outputs if reading else listed,
        before=rendered(s.before), check=check, cut=rendered(s.cut), sets=s.sets if given is not None else None,
        loop=documents.OWN_LOOP if own else None, parser=s.programs.get(PARSER) if given is not None else None,
        shares=[{"folder": folders.from_here(placed.folder, on[i.source.address].folder), "file": file,
                 **({"linked": linked(role, file, i.placed)} if linked(role, file, i.placed) != file else {}),
                 "placed": i.placed,
                 "takes_from": [folders.from_here(placed.folder, on[x.address].folder) for x in i.takes_from]}
                for r, i in s.takes.items() for role, file in taken(r, i)])
    return request, {**files, **identity.kept(ctx, s.record)}


@dataclass(frozen=True)
class Deriving:
    """What a document derived from a stage's record is built from when prep writes its folder
    (workflow.md § 4): the context, the stage, the engine, each solve's input by its address, and the
    project as opened."""

    ctx: Context
    stage: Made
    engine: str
    solves: Mapping[str, list[SolveInput]]
    opened: Opened | None


#: Each document derived from a stage's record as prep writes its folder, by its name (workflow.md
#: § 4), beside the builders of the documents its record holds (`identity.BUILDERS`): what builds it —
#: none where the stage has none, as a solve whose write was handed nothing.
DERIVED: dict[str, Callable[[Deriving], dict | None]] = {
    documents.ON_GROUPS: lambda d: on_groups_of(d.ctx, d.stage) if d.stage.writer_input is not None else None,
    documents.DEFS: lambda d: values_of(d.ctx, d.stage, d.engine, d.solves, d.opened),
    documents.ATTRIBUTES: lambda d: identity.attributes_of(d.stage, d.opened, catalogue.units(d.ctx)),
}


def on_groups_of(ctx: Context, s: Made) -> dict:
    """What a solve's groups check holds to the built geometry, its `on_groups` document (geometry.md
    § 5.1, item 4; workflow.md § 4), derived from its writer input, at each set of its case's loop, as
    its `parameters` is: each group its input states something on, with its level; the properties
    each formulation reads; and at each set, each value fixing an unknown on a group — a condition whose
    kind fixes it, by the one reading of it (`physics.fixes`) — by the unknown's name, and each value of
    a property a material gives a group, a held body's placeholder apart. Each value in SI, its sign
    femkit's, with its unit (`_valued`)."""
    formulations, units = catalogue.formulations(ctx), catalogue.units(ctx)
    groups: dict[str, str] = {}
    properties: dict[str, None] = {}
    sets = []
    for name, h in zip(s.sets or [None], s.writer_input):
        of = {(st.name, p.name): p for st in h.steps for p in st.physics}
        for p in of.values():
            properties.update(dict.fromkeys(sorted(formulations[p.formulation].properties)))
        groups |= {g.name: g.level for g in h.groups}
        fixed: dict[str, dict] = {}
        filled: dict[str, dict] = {}
        for line in h.lines:
            p = of.get((line.step, line.physics))
            if line.group is None or p is None or line.made != ROW or len(line.values) != 1:
                continue
            table, entry = line.key.split(".")[:2]
            valued = _valued(line, units)
            if valued is None:
                continue
            if table == "conditions" and physics.fixes(entry, formulations[p.formulation]):
                fixed.setdefault(p.unknown, {})[line.group] = valued
            elif table == "properties":
                filled.setdefault(entry, {})[line.group] = valued
        sets.append({"name": name, "fixed": fixed, "filled": filled})
    return documents.make(documents.ON_GROUPS, dimension=s.writer_input[0].dimension, groups=groups,
                          properties=list(properties), sets=sets)


def _valued(line: Any, units: Any) -> dict | None:
    """A line's one value in SI, its sign femkit's — the row's taken off — with its unit, the coherent
    spelling of the row's (`Units.coherent`), as the `on_groups` document holds it: a complex one by
    its parts; none for a value that is no number."""
    v = line.values[0]
    if isinstance(v.value, bool) or not isinstance(v.value, (int, float, complex)):
        return None
    unit = units.unit(v.unit)
    si = units.coherent(v.unit, unit.dimension)
    held = units.between(v.value * (line.row.sign or 1), v.unit, si)
    value = {"complex": [held.real, held.imag]} if isinstance(held, complex) else held
    return {"value": value, "unit": si}


def values_of(ctx: Context, s: Made, engine: str, solves: Mapping[str, list[SolveInput]],
              opened: Opened | None) -> dict:
    """A stage's values document (translation.md § 9; workflow.md § 4): what its script reads under
    `defs`, at each set of its case's loop, derived from its record — a geometry's from its `inputs`;
    a translate stage's from its sets, a translator reading nothing its engine was given (workflow.md
    § 2.4); an observe stage's from its sets, each with what its solve's engine was given at that set, as its
    script reads it, from the solve's writer input and the input its engine's write made of it — the
    one input, at every set, of a loop the engine runs — each group's `regions` its run's to add
    (`defs.engine`) — none where its solve is held back, which no input was written for."""
    if documents.INPUTS in s.documents:
        return drawn(s.documents[documents.INPUTS])
    if documents.TRANSLATE in s.documents:
        return documents.make(documents.DEFS, sets=s.documents[documents.TRANSLATE]["sets"])
    held = s.documents[documents.OBSERVE]
    solve = identity.solve_of(s)
    given = solves.get(solve.address)
    read = [c for c in (scripts.chains(opened, s.part) if opened is not None else ())
            if c.split(".")[0] == documents.ENGINE]
    case = s.made_case.case
    units = base(catalogue.engines(ctx)[engine], catalogue.units(ctx), case.component.frame.unit)
    sets = []
    for i, one in enumerate(held["sets"]):
        values = dict(one["defs"])
        if given is not None and read:
            made = given[0 if solve.own_loop else i].form
            engine_values = defs.chosen({documents.ENGINE: defs.engine(
                engine, units, solve.writer_input[i], made, case, opened.layout.defs)}, read)
            identity.handed_whole(engine_values, s, opened.layout, tuple(state.checking(
                ctx, opened.project.root, opened.layout, opened.project, opened)))
            values |= engine_values
        sets.append({"name": one["name"], "defs": values})
    return documents.make(documents.DEFS, sets=sets)


def drawn(inputs: dict) -> dict:
    """A geometry stage's values document, derived from its `inputs` (workflow.md § 4): its one set,
    the values its script reads (translation.md § 9; geometry.md § 2)."""
    return documents.make(documents.DEFS, sets=[{"name": None, "defs": inputs["defs"]}])


def _names_in(argument: str) -> set[str]:
    return {p.name for p in parsed(argument)}


# ------------------------------------------------------------------ a study's stages into its jobs (jobs.md § 1.2)

@dataclass
class PlannedJob:
    """One of the study's jobs, as prep plans it: its name and folder, and its stages placed on the
    machine, in the order they run — each after the stages in its job that it takes from."""

    name: str
    folder: Path
    stages: list[Placed] = field(default_factory=list)
    engine: str | None = None             # the engine of a case's job; none for the geometry job


def job_name(c: checking.Checking, study: ProjectPart, made: cases.MadeCase, engine: str) -> str:
    """A case's job's name (jobs.md § 1.2; workflow.md § 7, step 6): the case's label and the engine,
    `size-0.05m-elmer`; the engine alone where no axis makes cases."""
    label = axes.label(c, study, made.point)
    return f"{label}-{engine}" if label else engine


def jobs_of(ctx: Context, opened: Opened, c: checking.Checking, derived: Derived, on: Mapping[str, Placed],
            machine: str) -> list[PlannedJob]:
    """The study's jobs in ``machine``'s run folder, which are the boxes of its graph (jobs.md § 1.2),
    each stage placed as ``on`` places it and lying where the one rule puts it (`graph.boxed`): the
    shared box, the study's geometries, is the geometry job, `geometry`; each case's box is that
    case's job, named by its label and the engine. Each holds its stages in the order the case needs
    them, a stage after each stage it takes from; a box holding none is no job."""
    study, engine = derived.study.address.name, derived.engine
    by_id = {m.id: m for m in derived.made}
    out: dict[str, PlannedJob] = {}
    for case_id, members in boxed(derived):
        if not members:
            continue
        name = GEOMETRY if case_id is None else job_name(c, derived.study, by_id[case_id], engine)
        if name not in out:
            out[name] = PlannedJob(name=name, folder=job_folder(opened, study, machine, name),
                                   engine=None if case_id is None else engine)
        out[name].stages += [on[a] for a in members]
    return list(out.values())


def holds(ctx: Context, opened: Opened, study: ProjectPart, job: PlannedJob) -> Resources:
    """What a job asks: what its stages ask together, the earlier tool's rule for a sequence (jobs.md
    § 1.2) — each stage asking the study's table the run layer's table names for its kind: one queue,
    the first table's; the largest ranks, threads, GPUs and memory any of its stages asks; and the
    sum of its stages' walls, each stage counting its table's wall once for each set it runs, a kind
    that adds none, a read, adding none."""
    tools = catalogue.tools(ctx)
    asked = [(p.stage, table(ctx, opened, study, p.stage.kind)) for p in job.stages]
    own = [counts(ctx, s.kind, t) for s, t in asked]
    seconds = 0
    walls = False
    for s, t in asked:
        if not tools.kinds[s.kind].wall or t.wall is None:
            continue
        walls = True
        seconds += wall_seconds(t.wall) * max(1, len(s.sets or ()))
    memories = [t.memory for _, t in asked if t.memory is not None]
    first = asked[0][1] if asked else None
    return Resources(ranks=max(r.ranks for r in own), threads=max(r.threads for r in own),
                     gpus=max(r.gpus for r in own), wall=_wall(seconds) if walls else None,
                     memory=max(memories, key=lambda m: prepare.mebibytes(ctx, m)) if memories else None,
                     partition=first.partition if first is not None else None,
                     qos=first.qos if first is not None else None)


def _wall(seconds: int) -> str:
    """A wall in seconds, spelt as a request spells one, `[D-]HH:MM:SS` (jobs.md § 2)."""
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes, secs = divmod(rest, 60)
    return (f"{days}-" if days else "") + f"{hours:02d}:{minutes:02d}:{secs:02d}"


def job_request(ctx: Context, job: PlannedJob, resources: Resources, next_: list[NextStep]) -> JobRequest:
    """A job's request (jobs.md § 2): its name, its stages by their paths from its folder, in order,
    the job's resources, and the line it ends with."""
    return JobRequest(name=job.name, stages=[folders.from_here(job.folder, s.folder) for s in job.stages],
                      resources=resources, next=next_)


def next_of(ctx: Context, opened: Opened, study: str, machine: str, job: PlannedJob,
            case_jobs: list[Path]) -> list[NextStep]:
    """The line a job ends with, composed by this one function (jobs.md § 1.2): the geometry job ends
    with the launch of each case job of its run folder that takes from it, ``case_jobs``, whatever
    engine it was prepared for, each folder by its path from the job's own — as its request names its
    stages — which each reader names by the one rule of a step's paths as it reads (`placed_step`,
    § 1); a case's job, with the study's closing step, `result show STUDY --engine E --machine M`, as
    the run layer's catalogue declares it (`[closing]`)."""
    if job.engine is None:
        return [NextStep(operation=JOB_LAUNCH, request={"job": folders.from_here(job.folder, f)}) for f in case_jobs]
    closing = layout.read_once(ctx).closing
    values = {"project": opened.project.name, "study": study, "engine": job.engine, "machine": machine}
    return [NextStep(operation=closing.operation, request={k: render(v, values) for k, v in closing.request.items()})]


#: The operation that launches a job, by its registered name (jobs.md § 5).
JOB_LAUNCH = "job.launch"


def placed_step(step: NextStep, folder: Path, machine: actions.OtherMachine | None) -> NextStep:
    """A step a job ends with, as its request holds it — each folder it names by its path from the
    job's folder ``folder`` — named by the one rule of a step's paths (jobs.md § 1): each field its
    operation's request declares a path by its full path; for another machine, ``machine``, from the
    project's folder there, by the core's one way (`actions.at`), so both its ways name it alike."""
    verb = actions.verb(step.operation)
    named = path_fields(verb.request)
    full = {k: str(folders.at(folder, v)) if k in named and isinstance(v, str) else v for k, v in step.request.items()}
    return NextStep(operation=step.operation, request=actions.at(actions.command(verb, **full), machine).call.request)


def lines(ctx: Context, steps: list[NextStep]) -> list[NextLine]:
    """The lines a job's script ends with (jobs.md §§ 1.2, 4.2): both ways of each step (`ways`), on
    the machine the script runs on, each folder it names marked, `MARK`, with its path from the job's
    folder, so the script names it from its own folder as it runs."""
    out = []
    for step in steps:
        named = [k for k in path_fields(actions.verb(step.operation).request) if isinstance(step.request.get(k), str)]
        marked = step.model_copy(update={"request": {**step.request, **{k: MARK for k in named}}})
        out += [NextLine(text=a.command, folder=step.request[named[0]] if named else None)
                for a in ways(ctx, marked, True)]
    return out


def ways(ctx: Context, step: NextStep, here: bool) -> list[actions.Action]:
    """A step a job ends with, both ways where it is a job's launch (jobs.md § 1.2): `femkit job launch`
    of the job's folder, by its full path, and `bash job.sh` typed in that folder, with no femkit —
    each saying where and how it runs, in the run layer's words (`[next]`), ``here`` whether its
    machine is this one; any other step as it is. The one function that composes them: prep's
    outcome, a job's script's end, and `job status` of a job that finished read it."""
    words, files = layout.read_once(ctx).next, layout.read_once(ctx)
    action = actions.command(actions.verb(step.operation), **step.request)
    if step.operation != JOB_LAUNCH:
        return [action]
    how = "; ".join([words.here, words.background] if here else [words.background])
    by_hand = actions.shell(f"cd {shlex.quote(step.request['job'])} && bash {files.name('job_script')}")
    return [action.model_copy(update={"note": how}), by_hand.model_copy(update={"note": words.by_hand})]


# ------------------------------------------------------------------ a job's next steps (jobs.md § 5.5)

def ended_with(ctx: Context, folder: Path, f: stages.JobFacts, machine: actions.OtherMachine | None
               ) -> list[actions.Action]:
    """The line a job ends with, as prep wrote it into its request (jobs.md § 1.2): each step, both
    ways where it is a job's launch (`ways`), each folder it names — by its path from the job's folder
    ``folder`` — named by the one rule of a step's paths (`placed_step`, § 1) as ``machine`` takes it,
    the machine the job was prepared for where it is another; none for a job prep has not written."""
    if f.request is None:
        return []
    return [actions.at(a, machine) for step in f.request.next
            for a in ways(ctx, placed_step(step, folder, machine), machine is None)]


def job_steps(ctx: Context, folder: Path, seen: states.Seen, machine: actions.OtherMachine | None
              ) -> list[actions.Action]:
    """What a job's state allows, each its next step (jobs.md § 5.5), as ``machine`` takes it
    (`actions.at`), the machine the job was prepared for where it is another: its table's, and, for a job
    every stage of which finished, the line it ends with, its subject's own (`ended_with`). The one
    function the job commands and `study flow`'s boxes give a job's next steps by (web.md § 7.6,
    `Box`)."""
    m = stages.job_machine(ctx)
    steps = [actions.at(a, machine) for a in seen.next]
    if seen.state is m.states.finished:
        steps += ended_with(ctx, folder, seen.facts, machine)
    return steps
