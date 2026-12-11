"""Shipped definitions and their loader (definitions.md § 2)."""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from tests import kit
from tests.kit import ctx as kit_ctx, planned, refused, run
from femkit.core import dirs
from femkit.core.dirs import CONTROL
from femkit.core import persist
from femkit.core.persist import write_toml
from femkit.core.schema import DefinitionError, load_toml, validate
from femkit.core.sentence import Piece
from femkit.definitions import catalogue
from femkit.core.view import RefusalAnswer
from femkit.definitions.catalogue import CUDA_SUFFIX, CatalogueError, load_environments
from femkit.definitions.models import EnvironmentDefinition

SHIPPED = dirs.definitions()   # femkit's shipped definitions, read where a test edits no copy of its own


def test_every_shipped_definition_loads():
    """Fails if any shipped file stops loading (definitions.md § 2.3: a test runs schema check)."""
    result = run("schema.check")
    assert result.ok(), result.text()


def test_each_file_a_run_holds_carries_the_version_of_its_own_file():
    """Fails if a file of femkit's code that a run holds — each entry of `programs.toml` keyed by its
    path, a module among them — differs from the SHA-256 its version states, or states another
    SHA-256 than the last commit's under the same serial: a changed file whose serial was not raised
    (jobs.md § 1.1: "A basic test computes each entry's SHA-256 and fails where it differs from the
    version's, naming the entry, its next serial, today's date and the SHA-256 to write"; ADR 0036
    decision 4)."""
    import datetime
    import subprocess
    today = datetime.date.today().isoformat()
    shown = subprocess.run(["git", "show", "HEAD:femkit/data/programs.toml"], cwd=SHIPPED.parent.parent,
                           capture_output=True, text=True, check=True).stdout
    committed = {p: e.get("version") for p, e in tomllib.loads(shown).items()}
    stale = []
    for path, entry in catalogue.load_programs(SHIPPED).items():
        if entry.version is None:
            continue
        was = committed.get(path) or {}
        now = persist.sha256(catalogue.program_source(path))
        if now != entry.version.sha256 or (was.get("sha256", now) != now and was["serial"] >= entry.version.serial):
            stale.append(f'["{path}"]: version = {{ serial = {max(entry.version.serial, was.get("serial", 0)) + 1}, '
                         f'date = {today}, sha256 = "{now}" }}')
    assert not stale, "raise each changed file's version in femkit/data/programs.toml:\n" + "\n".join(stale)


def test_two_files_of_one_name_are_refused_in_one_programs_folder_never_across_the_registry(definitions):
    """Fails if two files of one last name in two programs' folders — as both engines' `parser.py` —
    are refused across the registry, or two in one program's folder — the program and a module its
    chain reaches — load, or that refusal is not at the program's key (definitions.md § 2.2, in
    `programs.toml`: "a program's folder would hold two files under one name: the program, every
    module its chain reaches, those beside and the monitor. Two of one name in two programs' folders
    are no clash")."""
    programs = definitions / "programs.toml"
    assert {"elmer/parser.py", "ngsolve/parser.py"} <= set(catalogue.load_programs(definitions))
    kit.rewrite(programs, 'modules = ["form.py", "parsing.py"]\n', 'modules = ["form.py", "parsing.py", "ngsolve/parser.py"]\n')
    with pytest.raises(DefinitionError) as caught:
        catalogue.load_programs(definitions)
    assert [p.where for p in caught.value.problems] == ['"elmer/parser.py"']
    said = caught.value.problems[0].reason.values
    assert [said[k] for k in ("first", "second")] == [(Piece("ngsolve/parser.py", True),), (Piece("elmer/parser.py", True),)]


def test_an_engines_parser_and_main_loop_are_programs_and_each_formulation_its_module_among_the_loops(
        definitions):
    """Fails if an engine's definition loads whose parser, or main loop, is no entry of
    `programs.toml`, or whose main loop runs with no module of a formulation it declares — each
    refused at its own key (definitions.md § 2.2: "an engine's parser or main loop, `[parser] path`
    or `solve`, is no path entry of `programs.toml`; or a formulation its `engine.toml` lists has a
    module that is not among those its main loop's chain reaches"; workflow.md § 2.1: "loading
    refuses a parser or a main loop the registry does not hold, at its key")."""
    elmer = definitions / "environments" / "elmer.toml"
    kit.rewrite(elmer, 'path = "elmer/parser.py"', 'path = "elmer/absent.py"\nsolve = "elmer/loop.py"')
    with pytest.raises(CatalogueError) as caught:
        load_environments(definitions)
    assert [p.where for e in caught.value.errors for p in e.problems] == ["parser.path", "parser.solve"]
    kit.rewrite(elmer, 'path = "elmer/absent.py"\nsolve = "elmer/loop.py"',
                'path = "elmer/parser.py"\nsolve = "stages/check_report.py"')
    with pytest.raises(CatalogueError) as caught:
        load_environments(definitions)
    ((where, reason),) = [(p.where, p.reason) for e in caught.value.errors for p in e.problems]
    assert where == "inputs.writes.electrostatics"
    assert reason.values["module"] == (Piece("stages/formulations/electrostatics.py", True),)


def test_where_an_engine_declares_its_inputs_sections_each_row_names_one_of_them():
    """Fails if a row of an engine's tables names a section its definition's closed list does not
    declare, or names none where the list is declared, or a default names no keyword to spell its
    line under, and loads — the grammar places each line in its row's section (translation.md § 6.2,
    `section`: "the section of the engine's input the line goes in: one of its input's sections";
    § 6.3: "A default is a row with a value and a reason: `{ section, keyword, value, why }`"; § 6.4:
    `sections`, "the closed list of its input's sections"; § 8: "its `section` is one of its input's
    sections")."""
    data = tomllib.loads(_shipped("elmer"))
    assert validate(EnvironmentDefinition, data, "elmer.toml", {}).inputs.sections == {}
    data["inputs"]["sections"] = {"Material": "group", "Solver": "step"}
    data["inputs"]["properties"]["relative_permittivity"]["section"] = "Material"
    data["inputs"]["meanings"]["per unit depth"]["section"] = "Body Force"
    with pytest.raises(DefinitionError) as caught:
        validate(EnvironmentDefinition, data, "elmer.toml", {})
    problems = dict((p.where, p.reason) for p in caught.value.problems)
    assert 'inputs.meanings."per unit depth".section' in problems
    assert "inputs.properties.relative_permittivity" not in problems
    assert "inputs.defaults.output_level" in problems
    data = tomllib.loads(_shipped("ngsolve"))
    assert validate(EnvironmentDefinition, data, "ngsolve.toml", {}).inputs.defaults["direct_method"].keyword == "solver"
    del data["inputs"]["defaults"]["direct_method"]["keyword"]
    with pytest.raises(DefinitionError) as caught:
        validate(EnvironmentDefinition, data, "ngsolve.toml", {})
    assert [p.where for p in caught.value.problems] == ["inputs.defaults.direct_method"]


def test_two_manager_kinds_of_one_order_do_not_load(definitions):
    """Fails if two manager kinds load that share an `order`, so the install script's search and
    femkit's reading of the kinds' variables would take them in no declared order; or if the refusal
    does not name each kind's file at its `order` (envs.md § 3.8, `order`: "its place in the install
    script's search, lowest first … No two kinds share one: a repeat is refused when the kinds load,
    at each kind's `order`"; § 8.1: "Within each, the kinds go in their declared `order`")."""
    kit.rewrite(definitions / "managers" / "mamba.toml", "order = 1", "order = 2")
    assert _refused_in(definitions, catalogue.load_managers) == {"managers/conda.toml": ["order"],
                                                                "managers/mamba.toml": ["order"]}


def test_every_reader_of_shipped_data_reads_under_its_contexts_definitions_alone(definitions, manager, tmp_path):
    """Fails if any reader of femkit's shipped data — the catalogue's loaders and the state tables,
    the layout's, the page declaration's and the theme's, the jobs catalogue's, the templates' and
    the settings file's template, the shipped materials' — the library's seed and their check — the
    launcher's source and the reference's — opens a file of femkit's shipped folder while its
    operation's context names a folder of the test's own, the opens counted as the interpreter
    observes them: that reader would follow the shipped definitions whatever a test's copy declares
    (definitions.md § 2.2: "Every reader of shipped data reads under `ctx.definitions` alone"; api.md
    § 2.4; testing.md § 2.1) — `home.toml` among them, `schema check` reading the context's copy
    by its model; `dirs` reads the checkout's once a process, before any context is made, and the
    command line's declaration is read so too, `commandline.toml`, where no context is handed."""
    from femkit.core import commandline
    from femkit.core.dirs import CONTROL
    commandline.declared()                                      # the checkout's, once a process (§ 2.2)
    with kit.opens() as seen:
        assert run("schema.check").ok()                         # every type, the tables, layout, page, theme, jobs
        planned("schema.docs")                                  # the page's generated files, from the declaration
        project = kit.copy_template(tmp_path / "projects", "laplace_square")   # templates, materials, settings
        kit.rewrite(project / "components" / "square" / "component.toml", 'material = "vacuum"',
                    'material = "GLOBAL/vacuum"')
        run("project.check", project="laplace_square")         # a library material held to femkit's
        kit.made(CONTROL)
        run("doctor")                                           # the control environment's launcher
    read = sorted({str(p) for p in seen if p.is_relative_to(SHIPPED)})
    assert read == [] and any(p.is_relative_to(definitions) for p in seen)


def test_schema_check_holds_the_state_tables_to_femkits_bindings_one_to_one(definitions):
    """Fails if `schema check` passes a state table no code of femkit's is bound to — whose facts no
    code gathers — or leaves unsaid a binding whose table is gone, rather than loading every table
    bound to each binding femkit's start handed, one to one, each refused at its file (core.md § 7:
    "Tables and bindings match one to one. A table that is no binding's, or a binding of no table, is
    refused")."""
    states = definitions / "states"
    (states / "orphan.toml").write_text((states / "server.toml").read_text())
    found = [(i.code, i.subject, i.key) for i in run("schema.check").issues]
    assert found == [("definition-invalid", str(states / "orphan.toml"), None)], found
    (states / "orphan.toml").unlink()
    (states / "run.toml").unlink()
    found = [(i.code, i.subject, i.key) for i in run("schema.check").issues]
    assert ("definition-invalid", str(states / "run.toml"), None) in found, found


def test_the_reference_pages_match_the_models():
    """Fails if docs/reference/ differs from what the models render (definitions.md § 2.3)."""
    plan = planned("schema.docs")[1]
    assert plan.steps == (), "docs/reference/ is stale: run `femkit schema docs`"


def test_no_reference_page_holds_two_headings_of_one_anchor():
    """Fails if a reference page holds two headings of one link anchor — two models of one name on
    it — so a link to the second opens the first's table (PROJECT_CONTRACT.md § 1: "one name";
    docs/README.md D6: "a generated reference page links its own headings")."""
    from femkit import reference
    from femkit.core import markdown
    for name in reference.pages():
        page = reference.render_page(name, kit.ctx().definitions)
        anchors = [markdown.anchor(h.text) for h in markdown.headings(page)]
        assert not {a for a in anchors if anchors.count(a) > 1}, name


def test_no_reference_page_cites_a_document():
    """Fails if a reference page — read by the person, linked from the manual — cites a contract's
    section, from a model's docstring, a key's description, the `doc` a field states, or the page's
    own head (definitions.md § 2.3: "A page holds each model's docstring, without the citations a
    developer reads it by. It holds each field's meaning … never its `doc`"; core.md § 2: "No text a
    person reads cites it: not a help, a template's comment, a message, or the reference pages";
    docs/README.md § 3.1, M5)."""
    from femkit import reference
    root = kit.ctx().definitions
    cited = {name: [line for line in reference.render_page(name, root).splitlines() if "§" in line]
             for name in reference.pages()}
    assert {name: lines for name, lines in cited.items() if lines} == {}


def _load_problems(tmp_path, text: str, model=EnvironmentDefinition) -> dict[str, str]:
    """A definition's problems, as the catalogue loads it: an environment's; or, given its
    ``model``, another type's."""
    path = tmp_path / "definition.toml"
    path.write_text(text)
    context = catalogue.environment_context()
    try:
        load_toml(path, model, context if model is EnvironmentDefinition else None)
    except DefinitionError as exc:
        return dict(exc.problems)
    return {}


def test_an_environment_naming_an_engine_no_adapter_registers_does_not_load(definitions):
    """Fails if an environment's definition loads naming an engine no engine adapter registered — a
    study solved there would find no parser — rather than refused at its `engine` (definitions.md
    § 2.2: "a check's reader, or an engine, names no ID an engine adapter registered")."""
    kit.rewrite(definitions / "environments" / "ngsolve.toml", 'engine = "ngsolve"', 'engine = "nosuch"')
    assert "engine" in _refused_in(definitions, load_environments)["environments/ngsolve.toml"]


def _shipped(name: str) -> str:
    return (SHIPPED / "environments" / f"{name}.toml").read_text()


def test_field_problems_are_reported_together_by_key_path(tmp_path):
    """Fails if a typo or a framework-owned option loads, is reported without its key
    path, or one hides the other (definitions.md § 2.2; envs.md § 3.4; core.md § 2)."""
    src = _shipped("ngsolve")
    n = len(tomllib.loads(src)["builds"])
    text = (src.replace('default = true\n', 'default = true\ndefualt = "x"\n', 1)
            + '\n[[builds]]\nid = "x"\nsource = "netgen"\n[builds.options]\nCMAKE_BUILD_TYPE = "Debug"\n'
            + '\n[[builds]]\nid = "y"\nsource = "netgen"\n[builds.options]\nX = [1]\n')
    problems = _load_problems(tmp_path, text)
    assert {"defualt", f"builds[{n}].options", f"builds[{n + 1}].options.X"} <= set(problems)
    assert not [p for p in problems if p.startswith(f"builds[{n + 1}].options.X.")]  # one problem, at its key


def test_a_dangling_reference_is_refused_at_its_key_path(tmp_path):
    """Fails if a build may name a source or build nobody declared, or the problem loses
    its key path (definitions.md § 2.2)."""
    src = _shipped("ngsolve")
    n = len(tomllib.loads(src)["builds"])
    problems = _load_problems(tmp_path, src + '\n[[builds]]\nid = "x"\nsource = "nope"\nafter = ["nothing"]\n')
    assert {f"builds[{n}].source", f"builds[{n}].after[0]"} <= set(problems)


def test_a_repeated_id_is_refused_at_the_entry_that_repeats(tmp_path):
    """Fails if an ID declared again — here, a [cuda] source with the name of one every Elmer
    environment has — loads, or is reported without the entry that repeats it (definitions.md § 2.2)."""
    src = _shipped("elmer").replace('[[cuda.sources]]\nid = "amgx"', '[[cuda.sources]]\nid = "zoltan"')
    assert "cuda.sources[0].id" in _load_problems(tmp_path, src)


def test_a_check_may_name_only_its_own_engines_readers_and_the_runners(tmp_path):
    """Fails if an environment loads naming a reader its engine does not register — another
    engine's, or none at all — instead of being refused at the check's key path
    (envs.md § 6.4)."""
    src = _shipped("ngsolve")
    n = len(tomllib.loads(src)["checks"])
    problems = _load_problems(tmp_path, src + '\n[[checks]]\nid = "x"\ntimeout = 60\nkind = "ctest"\nbuild = "ngsolve"\n'
                                              'test = "t"\nread = "elmer-solver-log"\n')
    assert f"checks[{n}].read" in problems


def test_a_definition_with_a_cuda_part_is_two_environments_and_only_one_has_cuda():
    """Fails if the CPU environment still solves a CUDA package, builds AmgX, sets a CUDA
    option or runs a GPU check, or loses a CPU part such as the bundled Zoltan source no build
    names; or if the CUDA environment lacks its CUDA part — packages, nvcc, AmgX, its CUDA
    options switched on — or is a default (envs.md § 3.5)."""
    declared = load_toml(SHIPPED / "environments" / "elmer.toml", EnvironmentDefinition)
    envs = load_environments(kit.ctx().definitions)
    cpu, gpu = envs["elmer"], envs["elmer-cuda"]
    assert not set(declared.cuda.packages) & set(cpu.packages.conda)
    assert set(declared.cuda.packages) <= set(gpu.packages.conda) and not gpu.default
    cpu_elmer = next(b for b in cpu.builds if b.id == "elmer")
    assert "amgx" not in {b.id for b in cpu.builds} and "amgx" not in cpu_elmer.after
    assert cpu_elmer.options["WITH_AMGX"] is False and "AMGX_ROOT" not in cpu_elmer.options
    assert {b.id for b in gpu.builds} == {b.id for b in cpu.builds} | {"amgx"}
    elmer = next(b for b in gpu.builds if b.id == "elmer")
    assert elmer.options["WITH_AMGX"] is True and elmer.options["AMGX_ROOT"] == "{prefix}"
    assert "amgx" in elmer.after and "nvcc" in gpu.provides.executables
    assert [s.id for s in cpu.sources] == [s.id for s in declared.sources]  # zoltan kept; amgx is [cuda]'s
    assert {s.id for s in gpu.sources} == {s.id for s in declared.sources} | {"amgx"}
    assert not [c for c in cpu.checks if c.device] and "nvcc" not in cpu.provides.executables
    ngsolve = {name: next(b for b in envs[name].builds if b.id == "ngsolve") for name in ("ngsolve", "ngsolve-cuda")}
    assert ngsolve["ngsolve"].options["USE_CUDA"] is False and not ngsolve["ngsolve"].cuda_architectures
    assert ngsolve["ngsolve-cuda"].options["USE_CUDA"] is True and ngsolve["ngsolve-cuda"].cuda_architectures


def _without_cuda(src: str) -> str:
    """The shipped ngsolve file without its [cuda] part and everything that needs one."""
    src = src[:src.index("[cuda]")] + src[src.index("[[sources]]"):]
    src = src.replace("[builds.cuda_options]\nUSE_CUDA = true\n", "").replace("cuda_architectures = true\n", "")
    return "\n".join(line for line in src.splitlines() if "device = true" not in line) + "\n"


@pytest.mark.parametrize("addition", [
    '\n[[checks]]\nid = "g"\ntimeout = 60\nkind = "command"\nrun = ["python", "c.py"]\nread = "summary"\ndevice = true\n',
    '\n[[builds]]\nid = "x"\nsource = "netgen"\ncuda_architectures = true\n',
])
def test_a_cuda_part_needs_the_cuda_table(tmp_path, addition):
    """Fails if an environment with a GPU check or a build compiled for CUDA loads without the
    [cuda] part that says what the CUDA environment adds (envs.md § 3.5)."""
    src = _without_cuda(_shipped("ngsolve"))
    assert _load_problems(tmp_path, src) == {}  # what is left loads: only the addition can be the problem
    assert "cuda" in _load_problems(tmp_path, src + addition)


@pytest.mark.parametrize("name, text, at", [
    ("elmer", lambda s: s + "\n[cuda.builds.cuda_options]\nX = true\n", "cuda.builds[0].cuda_options"),
    ("ngsolve", lambda s: _without_cuda(s) + '\n[cuda]\ndescription = "x"\n', "cuda"),
    ("ngsolve", lambda s: s.replace("[builds.cuda_options]\nUSE_CUDA = true\n",
                                    "[builds.cuda_options]\nUSE_CUDA = true\nUSE_MPI = false\n"), "builds[1]"),
])
def test_a_declaration_that_would_be_ignored_guessed_or_prove_nothing_is_refused(tmp_path, name, text, at):
    """Fails if a definition loads with options on a [cuda] build, which would never reach CMake;
    a [cuda] part that adds nothing, whose environment would be the CPU one under another name; or
    one cache entry in both a build's options and its cuda_options, whose CUDA value would be a
    guess (envs.md § 3.5: loading refuses "a `[cuda]` part that adds nothing; `cuda_options` on a
    `[cuda]` build; one cache entry in both")."""
    assert _load_problems(tmp_path, _shipped(name)) == {}
    assert at in _load_problems(tmp_path, text(_shipped(name)))


_ELMER_CHECKS = len(tomllib.loads(_shipped("elmer"))["checks"])


@pytest.mark.parametrize("text, at", [
    (lambda s: s + '\n[[checks]]\nid = "x"\ntimeout = 60\nkind = "ctest"\nbuild = "amgx"\ntest = "t"\nread = "summary"\n',
     f"checks[{_ELMER_CHECKS}].build"),
    (lambda s: s + '\n[[checks]]\nid = "x"\ntimeout = 60\nkind = "pytest"\nsource = "amgx"\ntests = ["t"]\nread = "summary"\n',
     f"checks[{_ELMER_CHECKS}].source"),
    (lambda s: s.replace("\n[builds.options]\n", '\n[builds.options]\nX = "{build:amgx}"\n'), "builds[0].options.X"),
], ids=["a check names a [cuda] build", "a check names a [cuda] source", "a plain option names a [cuda] build"])
def test_what_the_cpu_environment_runs_may_not_name_what_only_cuda_declares(tmp_path, text, at):
    """Fails if a check without `device`, or a build's plain option, loads naming AmgX, which only
    elmer-cuda has: elmer would then fail deep in an install or a validate instead of the file
    being refused (envs.md § 3.5)."""
    assert _load_problems(tmp_path, _shipped("elmer")) == {}
    assert at in _load_problems(tmp_path, text(_shipped("elmer")))


@pytest.mark.parametrize("name", [CONTROL, "ngsolve" + CUDA_SUFFIX, "a b"])
def test_a_definition_may_not_take_another_environments_name(definitions, name):
    """Fails if a definition named `control` or `<name>-cuda` loads — installing it would remove
    femkit's own control environment, or take a definition's CUDA environment's place — or one
    whose name no lock subject can hold, which would fail as a defect at its install
    (envs.md § 3.5, core.md § 5)."""
    (definitions / "environments" / f"{name}.toml").write_text(_shipped("ngsolve"))
    with pytest.raises(CatalogueError) as refused:
        load_environments(kit.ctx().definitions)
    assert [Path(e.file).stem for e in refused.value.errors] == [name]
    answer = RefusalAnswer.of(refused.value)                  # several files, one kind: what a script reads
    assert (answer.refused, answer.code) == ("DefinitionError", "definition-invalid")


@pytest.mark.parametrize("line", ["", "# the channel femkit uses", "conda-forge  "])
def test_channels_hold_one_bare_name_a_line(definitions, line):
    """Fails if channels.txt loads holding a blank line, a comment or stray spaces: the install
    script passes each line to the manager as a channel exactly as it stands, so femkit and the
    script would solve with different channels (definitions.md § 3)."""
    from femkit.definitions.catalogue import load_control
    control = load_control(definitions)
    assert control.channels and control.python_minor
    channels = definitions / "channels.txt"            # the test's own copy, by the path it was given
    channels.write_text(channels.read_text() + line + "\n")
    with refused(DefinitionError, "definition-invalid", str(channels)):
        load_control(definitions)


def _without(text: str, table: str) -> str:
    """``text``, a recipe, without its table ``table`` and the tables beneath it, up to `[provides]`."""
    return text[:text.index(f"[{table}]")] + text[text.index("[provides]"):]


def test_an_environment_with_builds_declares_its_toolchain(tmp_path):
    """Fails if an environment with builds loads without its toolchain: its compilers and build
    tools would come from wherever the solver or the host chose (envs.md § 3.3)."""
    assert "toolchain" in _load_problems(tmp_path, _without(_shipped("ngsolve"), "toolchain"))


@pytest.mark.parametrize("text, at", [
    (lambda s: s.replace('"gfortran_linux-64=14.4"', '"gfortran_linux-64"'), "toolchain.packages"),
    (lambda s: s.replace('fortran = { compiler = "gfortran_linux-64", runtime = "libgfortran5" }\n', ""),
     "toolchain.fortran"),
    (lambda s: s.replace('compilers = { c = "CC", cxx = "CXX", fortran = "FC" }', 'compilers = { c = "CC", cxx = "CXX" }')
     .replace('wrappers = { c = "mpicc", cxx = "mpicxx", fortran = "mpifort" }', 'wrappers = { c = "mpicc", cxx = "mpicxx" }'),
     "toolchain.fortran"),
    (lambda s: s.replace('launch = ["mpirun", "-np", "{ranks}"]', 'launch = ["mpirun", "-np", "4"]'), "toolchain.mpi.launch"),
], ids=["the Fortran compiler unpinned", "a Fortran compiler with no Fortran limit",
        "a Fortran limit with no Fortran compiler", "a launch line without its ranks"])
def test_a_toolchain_that_would_prove_or_start_nothing_right_is_refused(tmp_path, text, at):
    """Fails if a toolchain loads with a Fortran compiler but no `fortran` table naming its package
    and runtime, or with that package's version open, whose libraries' limit would follow from
    nothing; with a `fortran` table but no Fortran compiler, a limit nothing would read; or with a
    launch line that does not pass the ranks, which would start every program of its environment
    on the wrong number of processes (envs.md § 3.3: "a Fortran compiler without `fortran`, or
    `fortran` without one"; `launch` passes `{ranks}`)."""
    assert _load_problems(tmp_path, _shipped("ngsolve")) == {}
    assert at in _load_problems(tmp_path, text(_shipped("ngsolve")))


_GMSH_CHECKS = len(tomllib.loads(_shipped("gmsh"))["checks"])


@pytest.mark.parametrize("name, text, at", [
    ("ngsolve", lambda s: _without(s, "toolchain.mpi"), "packages.mpi"),
    ("ngsolve", lambda s: s.replace('"curl", "zlib",', '"curl", "zlib", "hdf5",'), "packages.mpi[0]"),
    ("gmsh", lambda s: s + '\n[[checks]]\nid = "x"\ntimeout = 60\nkind = "command"\nrun = ["python", "c.py"]\nread = "summary"\nranks = 2\n',
     f"checks[{_GMSH_CHECKS}].ranks"),
], ids=["MPI libraries with no MPI", "an MPI library listed twice", "ranks with no launch line"])
def test_an_environment_runs_on_an_mpi_only_where_its_toolchain_has_one(tmp_path, name, text, at):
    """Fails if an environment loads listing libraries to take as an MPI's build while its
    toolchain has no MPI, or one of them in `conda` too, where it would be solved twice under two
    builds; or a command check on several ranks where nothing starts them (envs.md § 3.3)."""
    assert _load_problems(tmp_path, _shipped(name)) == {}
    assert at in _load_problems(tmp_path, text(_shipped(name)))


TOOL = {"description": "a tool", "version": "v1", "version_command": ["tool", "--version"],
        "packages": {"conda": ["tool=1"]}, "provides": {"executables": ["tool"]}}


@pytest.mark.parametrize("change, at", [
    ({"fixed_variables": {"OMP_NUM_THREADS": "1"}}, "fixed_variables"),
    ({"thread_variables": ["X"]}, "thread_variables"),
])
def test_a_tool_environment_runs_no_engine(change, at):
    """Fails if a tool environment carries variables for an engine's runs, which it has none of
    (envs.md § 3.6)."""
    from femkit.core.schema import validate
    data = {**TOOL, **change}
    with pytest.raises(DefinitionError) as caught:
        validate(EnvironmentDefinition, data, "tool.toml")
    assert any(path == at or at in kit.apart(reason) for path, reason in caught.value.problems), caught.value.problems


TOOL_CHECK = {"id": "c", "kind": "command", "run": ["python", "a/check.py", "{work}"], "read": "summary", "timeout": 60}


@pytest.mark.parametrize("change, at", [
    ({}, None),                                                       # a default with a command check: loads
    ({"read": "elmer-solver-log"}, "checks[0].read"),                 # an engine's reader: it has no engine
    ({"kind": "ctest", "build": "b", "test": "t", "run": None}, "checks[0].kind"),   # nothing built to test
])
def test_a_tool_environment_may_be_a_default_checked_by_commands_the_generic_readers_read(change, at):
    """Fails if a tool environment every project needs cannot be installed by default with a
    check of its own — the mesh step's `gmsh` — or loads with a check no generic reader reads, or
    of a kind that tests a build it does not have (envs.md § 3.6)."""
    from femkit.core.schema import validate
    data = {**TOOL, "default": True, "checks": [{**TOOL_CHECK, **change}]}
    if at is None:
        env = validate(EnvironmentDefinition, data, "tool.toml")
        assert env.default and env.tool and [c.id for c in env.checks] == ["c"]
        return
    with pytest.raises(DefinitionError) as caught:
        validate(EnvironmentDefinition, data, "tool.toml")
    assert at in [path for path, _ in caught.value.problems], caught.value.problems


def test_the_web_environment_takes_the_control_environments_packages_by_reference(manager):
    """Fails if the web environment's create does not hold femkit's own libraries exactly as
    control.txt lists them — its server would run femkit on other versions — beside the packages
    its own definition declares, or the control environment holds one of the web's own (envs.md
    § 3.6, ADR 0009)."""
    import re
    from femkit.definitions.catalogue import load_control
    plan = planned("env.install", names=["web"])[1]
    create = list(next(s for s in plan.steps if s.id.endswith("/create")).argv)
    control = load_control(kit.ctx().definitions).dependencies
    own = load_toml(kit.ctx().definitions / "environments" / "web.toml", EnvironmentDefinition).packages.conda
    assert own and set(control) <= set(create) and set(own) <= set(create)
    named = lambda listed: {re.split(r"[=<>!~ ]", d)[0] for d in listed}       # each package by its name
    assert not named(own) & named(control)


def test_a_tool_environment_without_control_packages_holds_only_its_own(manager, definitions):
    """Fails if the create planned for a tool environment that neither asks for femkit's libraries
    nor provides Python installs them, or a Python (envs.md § 3.6)."""
    data = definitions
    (data / "environments" / "tool.toml").write_text(
        'description = "a tool"\nversion = "v1"\nversion_command = ["tool", "--version"]\n'
        '[packages]\nconda = ["tool=1"]\n[provides]\nexecutables = ["tool"]\n')
    plan = planned("env.install", names=["tool"])[1]
    create = list(next(s for s in plan.steps if s.id.endswith("/create")).argv)
    assert create[-1] == "tool=1" and not any(a.startswith("python") for a in create)
    assert not set(catalogue.load_control(kit.ctx().definitions).dependencies) & set(create)


def test_a_tool_environment_that_provides_python_holds_the_python_every_environment_shares(manager, definitions):
    """Fails if a tool environment that provides Python — the mesh step's, which runs femkit's own
    programs — is solved to whatever Python the solver picks: measured 2026-11-25, `gmsh` unpinned
    took Python 3.15.2 beside 3.12.16 everywhere else (envs.md § 3.6)."""
    (definitions / "environments" / "pytool.toml").write_text(
        'description = "a tool with Python"\nversion = "v1"\nversion_command = ["tool", "--version"]\n'
        '[packages]\nconda = ["tool=1"]\n[provides]\nexecutables = ["python", "tool"]\n')
    plan = planned("env.install", names=["pytool"])[1]
    create = list(next(s for s in plan.steps if s.id.endswith("/create")).argv)
    assert f"python={catalogue.load_control(kit.ctx().definitions).python_minor}" in create


def test_conda_names_the_declared_channels_on_a_create_from_a_lock_and_a_removal_and_mamba_on_neither(
        manager, monkeypatch):
    """Fails if conda's create from a saved lock or its removal leaves out the declared channels —
    it would stop on the terms of the base configuration's `defaults`, channels femkit never uses —
    or mamba's names them, which mamba 2.9.0 refuses on a removal: each planned by `env install` and
    `env clean` under that kind's stand-in manager (envs.md § 5; the measured forms in each kind's
    file, `channels_named`)."""
    import os
    from femkit.core.schema import render
    from femkit.definitions.catalogue import load_control, load_managers
    from femkit.envs import layout
    from femkit.envs.state import facts
    channels, kinds = load_control(kit.ctx().definitions).channels, load_managers(kit.ctx().definitions)
    conda = Path(os.environ["FEMKIT_ENV_MANAGER"])
    mamba = conda.with_name("mamba")
    mamba.write_text(conda.read_text())
    mamba.chmod(0o755)
    planned_by: dict[str, list[tuple[str, ...]]] = {}
    for stand_in in (conda, mamba):                         # the environment absent: created from its saved lock
        monkeypatch.setenv("FEMKIT_ENV_MANAGER", str(stand_in))
        lock = layout.lock_file("gmsh", facts(kit.ctx(), "gmsh").install_fingerprint)
        lock.parent.mkdir(parents=True, exist_ok=True)
        lock.write_text("@EXPLICIT\n")                                     # as an earlier install saved it
        create = next(s for s in planned("env.install", names=["gmsh"])[1].steps if s.id.endswith("/create"))
        assert str(lock) in create.argv, create.argv
        planned_by[stand_in.name] = [create.argv]
        lock.unlink()
    kit.installed("gmsh")
    for stand_in in (conda, mamba):                         # the environment there: removed
        monkeypatch.setenv("FEMKIT_ENV_MANAGER", str(stand_in))
        (removal,) = planned("env.clean", name="gmsh")[1].steps
        planned_by[stand_in.name].append(removal.argv)
    for kind, named in (("conda", True), ("mamba", False)):
        each = [render(arg, {"channel": c}) for c in channels for arg in kinds[kind].channel]   # as its kind names one
        for argv in planned_by[kind]:
            assert (list(argv[-len(each):]) == each) is named, (kind, argv)
            assert ("--override-channels" in argv) is named, (kind, argv)


@pytest.mark.parametrize("key, value, at", [
    ("version", ["{exe}", "--version", "{file}"], "version"),                        # a value it is never given
    ("root", {"argv": ["{exe}", "info", "-p", "{prefix}"], "key": "root_prefix"}, "root.argv"),
    ("remove", ["{exe}", "remove", "--all", "-y"], "remove"),                         # no prefix to remove
    ("create_from_lock", ["{exe}", "create", "-y", "-p", "{prefix}"], "create_from_lock"),   # the lock left out
], ids=["the version names a file", "a query names a prefix", "a removal names no prefix",
        "a create from a lock names no lock"])
def test_a_manager_command_names_exactly_the_values_femkit_renders_it_with(tmp_path, key, value, at):
    """Fails if a manager kind loads with a command naming a placeholder femkit never renders it
    with — it would stop an install, not the load — or leaving out the prefix or the lock it acts
    on (envs.md § 3.8)."""
    from femkit.core.persist import write_toml
    from femkit.definitions.models import ManagerKind
    path = tmp_path / "conda.toml"
    write_toml(path, {**tomllib.loads((SHIPPED / "managers" / "conda.toml").read_text()), key: value})
    with pytest.raises(DefinitionError) as caught:
        load_toml(path, ManagerKind)
    assert at in dict(caught.value.problems), caught.value.problems


ELECTROSTATICS = "formulations/electrostatics.toml"


@pytest.mark.parametrize("old, new, at", [
    ('science = "docs/science/electrostatics.md"', 'science = "docs/science/none.md"', "science"),
    ('unit = "V/m"', 'unit = "V/mm2"', "derived.electric_field.unit"),
    ("[derived.potential]", "[derived.voltage]", "derived"),
    ('[conditions.potential]\ndescription = "the face is held at a potential (a Dirichlet condition)"\n'
     'section = "3-conditions-on-a-face"',
     '[conditions.potential]\ndescription = "the face is held at a potential (a Dirichlet condition)"\n'
     'section = "9-nowhere"', "conditions.potential.section"),
], ids=["a science document that is none", "a unit the grammar does not read", "its unknown not observable",
        "a section its science document lacks"])
def test_a_formulation_that_misstates_itself_does_not_load(definitions, old, new, at):
    """Fails if a formulation loads with a science document that does not exist, a unit the
    grammar does not read, its unknown not among what an observable may name, or a description
    pointing to a section its science document lacks — each refused at its key in its file
    (models.md § 4: a formulation's science document and its sections; core.md § 11, "One
    grammar"; definitions.md § 2.2: "A definition loads completely or fails, naming the file, the key
    path and the reason")."""
    kit.rewrite(definitions / ELECTROSTATICS, old, new)
    assert at in _refused_in(definitions, catalogue.load_formulations)[ELECTROSTATICS]


def test_schema_check_refuses_a_page_declaration_that_names_what_is_not_served(definitions):
    """Fails if a page declaration whose workspace shows an operation that does not exist
    passes `schema check` (definitions.md § 2.3, web.md § 8.1)."""
    page = definitions / "web" / "page.toml"
    page.write_text(page.read_text().replace('document = "project.graph"', 'document = "project.nothing"', 1))
    result = run("schema.check")
    assert [(i.code, i.subject) for i in result.issues] == [("definition-invalid", str(page))]
    said = result.issues[0].sentence.values
    assert [said[k] for k in ("file", "at")] == [(Piece(str(page), True),), (Piece("workspaces[0].document", True),)]


@pytest.mark.parametrize("file, old, new, at, said", [
    ("commandline.toml", 'plan = "plan: {steps}"', 'plan = "plan: {stepz}"', "words.plan", "{stepz}"),
    ("stages.toml", 'operation = "result.show"', 'operation = "result.shows"', "closing.operation",
     "result.shows"),
    ("stages.toml", 'project = "{project}"', 'projekt = "{project}"', "closing.request.projekt", "projekt"),
], ids=["a misspelled word", "an unregistered closing step", "a closing step's unknown field"])
def test_schema_check_refuses_a_sentence_or_closing_step_femkit_could_not_fill_or_run(definitions, file, old, new,
                                                                                      at, said):
    """Fails if a sentence femkit says of its own names a placeholder its code never fills, or the
    closing step names an operation not registered, or a field its request lacks, and `schema check`
    passes it, so the mistake shows only when the sentence is said or the step is shown (core.md
    § 2.1: "A name the field does not accept fails at load"; definitions.md § 2.3: "that the run
    layer's `[closing]` … is a registered operation whose request takes its values")."""
    path = definitions / file
    kit.rewrite(path, old, new)
    result = run("schema.check")
    assert [(i.code, i.subject) for i in result.issues] == [("definition-invalid", str(path))], result.issues
    held = result.issues[0].sentence.values
    assert [held[k] for k in ("file", "at")] == [(Piece(str(path), True),), (Piece(at, True),)]
    assert said in [p.text for p in held["reason"] if p.apart], held["reason"]


def test_a_formulation_names_its_properties_from_the_list(definitions):
    """Fails if a formulation loads naming a property the property list lacks (models.md § 4.3:
    "the material properties it reads, by their names in the property list"; materials.md § 1)."""
    path = definitions / ELECTROSTATICS
    shipped = tomllib.loads(path.read_text())
    write_toml(path, shipped | {"properties": shipped["properties"]
                                | {"conductivity": shipped["properties"]["relative_permittivity"]}})
    assert _refused_in(definitions, catalogue.load_formulations) == {ELECTROSTATICS: ["properties.conductivity"]}


def _shipped_toml(relative: str) -> dict:
    return tomllib.loads((SHIPPED / relative).read_text())


def _context() -> dict:
    """What the catalogue gives a stage kind, an artifact type, a mesher or a converter beside its
    file (core.md § 2): the environments femkit declares, the artifact types, femkit's stage programs, the
    documents a stage is handed, the engines' packages and the project layout's part kinds with the
    files each holds by a fixed name."""
    from femkit.definitions.catalogue import load_artifacts, stage_programs
    from femkit.engines import package_dir, registered
    from femkit.engines.stages import documents
    from femkit.definitions.catalogue import load_environments
    from femkit.projects import layout
    root = kit.ctx().definitions
    return {"environments": set(load_environments(root)), "artifacts": frozenset(load_artifacts(root)),
            "programs": stage_programs(root), "documents": frozenset(documents.SHAPES),
            "engine_packages": {engine: package_dir(engine) for engine in registered()},
            "parts": layout.read(root).fixed()}


GMSH = "meshers/gmsh.toml"
GMSH_ARGUMENTS = 'arguments = ["{recipe}", "{geometry}", "{mesh}", "{regions}"]'


def _declared(definitions: Path, relative: str, change) -> None:
    """The copy's ``relative`` file, as TOML reads it, changed by ``change`` — a table laid over it,
    or a function editing it in place — and written back, as a person editing it leaves it."""
    path = definitions / relative
    data = tomllib.loads(path.read_text())
    if callable(change):
        change(data)
    else:
        data |= change
    write_toml(path, data)


@pytest.mark.parametrize("file, changes, at", [
    (GMSH, [('program = "stages/gmsh_mesh.py"', 'program = "nowhere.py"')], "program"),
    (GMSH, [('reads = { geometry = "geometry/xao" }', 'reads = { geometry = "geometry/step" }')], "reads.geometry"),
    (GMSH, [('reads = { geometry = "geometry/xao" }', 'reads = { mesh = "geometry/xao" }'),
            (GMSH_ARGUMENTS, 'arguments = ["{recipe}", "{mesh}", "{regions}"]')], "reads.mesh"),
    (GMSH, [(GMSH_ARGUMENTS, GMSH_ARGUMENTS.replace('"]', '", "{out}"]'))], "arguments"),
    (GMSH, [(GMSH_ARGUMENTS, GMSH_ARGUMENTS.replace('"{mesh}"', '"{mesh?}"'))], "arguments"),
    (GMSH, [(GMSH_ARGUMENTS, GMSH_ARGUMENTS.replace('"{mesh}"', '"{writes:mesh}"'))], "arguments"),
    (GMSH, [('regions = "mesh/regions" }', 'regions = "mesh/regions", recipe = "mesh/regions" }')], "writes.recipe"),
    ("converters/elmergrid.toml", [('report = "mesh/report" }', 'report = "mesh/report", handed = "mesh/report" }')],
     "writes.handed"),
], ids=["a program femkit's stage programs do not hold", "an artifact type no declaration holds",
        "one name for a file it reads and one it writes", "a file it is not handed", "a file it always writes "
        "as one it may lack", "a file named by an argument", "a file named like a document",
        "a converter's file named like a document its stage is handed"])
def test_a_mesher_that_misstates_itself_does_not_load(definitions, file, changes, at):
    """Fails if a mesher or a converter loads naming a program femkit's stage programs do not hold,
    or an artifact type no `artifacts.toml` declares; calling a file it reads and one it writes by
    one name, or one like a document its stage is handed; or handing its program a file it neither
    reads nor writes, or names one as optional or by an argument — each refused at its key in its
    file (definitions.md § 2.2: "a stage, mesher or converter program … is not held by
    `programs.toml` by its path"; "any artifact type a file names, is one `artifacts.toml` does not
    declare"; "a placeholder is not one its field accepts"; workflow.md § 2.1: "one placeholder never
    names two files")."""
    for old, new in changes:
        kit.rewrite(definitions / file, old, new)
    assert at in _refused_in(definitions, catalogue.load_catalogue)[file]


def test_a_converter_hands_the_groups_of_the_dimensions_it_declares():
    """Fails if a converter hands its engine other groups than those whose dimension lies below the
    frame's by a step its `hands` lists — ElmerGrid's a 2-D geometry's bodies and faces, never its
    points; a 3-D one's bodies and faces, never its edges or points (geometry.md § 8: "A conversion
    is handed the promised groups of the dimensions it hands")."""
    from femkit.geometry.steps import handed
    elmergrid = catalogue.load_converters(kit.ctx().definitions)["elmergrid"]
    assert handed(elmergrid, 2, {"square": 2, "left": 1, "corner": 0}) == {"square": 2, "left": 1}
    assert handed(elmergrid, 3, {"box": 3, "lid": 2, "rim": 1, "tip": 0}) == {"box": 3, "lid": 2}


@pytest.mark.parametrize("kind, change, at", [
    ("geometry", {"environment": "nosuch"}, "geometry.environment"),             # no such environment
    ("geometry", {"outputs": {"output": "geometry/step", "groups": "geometry/groups", "brep": "geometry/brep"}},
     "geometry.outputs"),                                                         # no such artifact type
    ("geometry", {"documents": ["inputs", "drawing"]}, "geometry.documents"),    # no such document
    ("geometry", {"check": ["{python}", "nowhere.py", "{contract}"]}, "geometry.check"),   # no stage program
    ("geometry", {"check": ["check_geometry.py", "{contract}"]}, "geometry.check"),      # not on its own python
    ("geometry", {"program": ["{python}", "geometry.py", "{inputs}", "{output}", "{shape}"]}, "geometry.program"),
    ("geometry", {"program": ["{python}", "geometry.py", "{inputs}", "{output}", "{mesh}"]}, "geometry.program"),
    ("geometry", {"program": ["{python}", "geometry.py", "{inputs}", "{output?}", "{mesh?}"]}, "geometry.program"),
    ("geometry", {"program": None}, "geometry.program"),                         # no filler, and no program
    ("geometry", {"asked": {"brep": "geometry/brep", "outputs": "mesh/msh-2.2"}}, "geometry.asked.outputs"),
    ("mesh", {"filled_by": "nosuch"}, "mesh.filled_by"),                         # no such filler type
    ("mesh", {"filled_by": None}, "mesh.environment"),                           # a `filler` source, no filler
    ("geometry", {"environment": {"source": "form"}}, "geometry.environment"),   # a `form` source, no engine
    ("geometry", {"environment": "the engine"}, "geometry.environment"),         # neither one nor `engine`
])
def test_a_stage_kind_that_misstates_itself_does_not_load(definitions, kind, change, at):
    """Fails if a stage kind names an environment, an artifact type or a document that does not
    exist; a check that is not one of femkit's stage programs on the environment's own python; a
    file named like a document or a check's record, so one placeholder would name two; a
    placeholder naming none of its files, documents or records, a file it writes only when asked
    as one it is always handed, or one always written as one it may lack; or if a kind names a
    filler type `stages.toml` does not declare, leaves a slot neither stated nor sourced, or names
    a source its kind has not — a `filler` source with no filler, a `form` source on a kind no
    engine fills, each refused at its key in `stages.toml` (definitions.md § 2.2: "Unknown keys,
    wrong types and dangling references fail at load"; "a placeholder is not one its field
    accepts"; workflow.md § 2.1: "A role in `asked` is written with `?`"; "a role, a document, a
    record … never share a name")."""
    def changed(data: dict) -> None:
        data["kinds"][kind] = {k: v for k, v in (data["kinds"][kind] | change).items() if v is not None}
    _declared(definitions, "stages.toml", changed)
    assert f"kinds.{at}" in _refused_in(definitions, catalogue.load_catalogue)["stages.toml"]


def _less_returned(data: dict) -> None:
    data["placeholders"].remove("returned")


def _less_python(data: dict) -> None:
    data["placeholders"].remove("python")


def _a_document_named_checked(data: dict) -> None:
    data["kinds"]["solve"]["documents"]["checked"] = "verdict.json"


@pytest.mark.parametrize("change, at", [
    (_less_returned, "kinds.read.check"),                   # a record the read's check names, left off the list
    (_less_python, "placeholders"),                         # the environment's own python, left off the list
    (_a_document_named_checked, "kinds.solve.documents.checked"),   # a document named like a record of the list
], ids=["a record left off the list", "python left off the list", "a document named like one of the list"])
def test_what_a_stages_commands_may_name_is_one_closed_list_in_stages_toml(definitions, change, at):
    """Fails if what a stage's commands may name by a placeholder — beside its kind's documents, its
    roles and the programs its tool gives — is not `stages.toml`'s one closed list, `placeholders`:
    a check naming a record the list does not hold loads, the list loads without the environment's
    own python, or a document may take a name of the list, so one placeholder would name two files
    (workflow.md § 2.1: "What a stage's commands may name by a placeholder is one closed list,
    `stages.toml`'s `placeholders` … A name that two of these give is refused when `stages.toml`
    loads")."""
    _declared(definitions, "stages.toml", change)
    assert at in _refused_in(definitions, catalogue.load_catalogue)["stages.toml"]


def test_a_file_a_run_holds_named_like_a_module_an_environment_provides_does_not_load(definitions):
    """Fails if `programs.toml` loads while a file a run holds is named like a module an environment
    provides — each engine's `parser.py`, once an environment provides a module `parser` — which a
    program started beside it would import in that module's place; a check between files, refused at
    each such program's key (jobs.md § 1.1, the path rule: "A program's file is never named like a
    module its environment imports, such as `gmsh` or `netgen`"; definitions.md § 2.2: "Then every
    check between files runs once, over the types that loaded")."""
    kit.rewrite(definitions / "environments" / "gmsh.toml", 'modules = ["gmsh", "numpy"]',
                'modules = ["gmsh", "numpy", "parser"]')
    assert _refused_in(definitions, catalogue.load_programs) == {
        "programs.toml": ['"elmer/parser.py"', '"ngsolve/parser.py"']}


@pytest.mark.parametrize("brings, at", [("physics", "kinds.geometry.program"), ("script", "kinds.geometry.brings")])
def test_schema_check_holds_each_stage_kind_to_the_layout_as_its_one_reader_reads_it(definitions, brings, at):
    """Fails if `schema check` passes a stage kind that brings a part kind the project layout does
    not declare, or runs a file no part of the kind it brings holds — the layout read by its one
    reader, the projects domain's, above the catalogue (definitions.md §§ 2.2, 2.3)."""
    stages = definitions / "stages.toml"
    stages.write_text(stages.read_text().replace('brings = "component"', f'brings = "{brings}"', 1))
    found = kit.run("schema.check").issues
    assert any("stages.toml" in str(i.subject) and kit.apart(i.sentence, "at") == [at] for i in found), \
        [i.message for i in found]


def test_the_meshing_sequence_takes_no_name_a_kinds_batch_takes():
    """Fails if `stages.toml` names a study's meshing sequence as a kind names its batch: the two
    launch folders of one job would be one folder (workflow.md § 7)."""
    from femkit.definitions.stages import Stages
    data = _shipped_toml("stages.toml")
    data["sequence"] = data["kinds"]["mesh"]["batch"]
    with pytest.raises(DefinitionError) as caught:
        validate(Stages, data, "stages.toml", _context())
    assert "sequence" in [path for path, _ in caught.value.problems], caught.value.problems


def test_a_stage_kind_declared_before_a_kind_it_takes_from_does_not_load():
    """Fails if `stages.toml` may declare a kind before a kind whose output it reads: a study's
    meshing sequence runs its batches in the kinds' order, so one would run before the batch it
    takes from (workflow.md § 7: "each kind taking only from kinds before it, which the catalogue
    checks when it loads")."""
    from femkit.definitions.stages import Stages
    data = _shipped_toml("stages.toml")
    view = {**data["kinds"]["geometry"], "batch": "views", "inputs": {"shapes": {"type": "geometry/xao"}}}
    data["kinds"] = {"view": view, **data["kinds"]}
    with pytest.raises(DefinitionError) as caught:
        validate(Stages, data, "stages.toml", _context())
    assert [path for path, _ in caught.value.problems] == ["kinds.view.inputs"], caught.value.problems


def test_the_mesh_kind_declared_before_the_geometry_its_meshers_read_does_not_load(definitions):
    """Fails if `stages.toml` may declare the kind a mesher fills before the kind whose outputs its
    meshers read — the meshes' batch would run before the geometries' — or the catalogue says so
    elsewhere than at that kind in `stages.toml` (workflow.md § 7: "each kind taking only from kinds
    before it, which the catalogue checks when it loads")."""
    stages = definitions / "stages.toml"
    text = stages.read_text()
    geometry, mesh = text.index("# The component's script builds"), text.index("# A mesher meshes")
    stages.write_text(text[:geometry] + text[mesh:].rstrip("\n") + "\n\n" + text[geometry:mesh])
    assert _refused_in(definitions, catalogue.load_stages) == {"stages.toml": ["kinds.mesh"]}


@pytest.mark.parametrize("change, at", [
    ({"mesh": {"file": "mesh.msh", "format": "f", "says": "s"}}, "mesh"),            # a type with no form
    ({"mesh/msh-2.2": {"file": "../mesh.msh", "format": "f", "says": "s"}}, '"mesh/msh-2.2".file'),  # out of its run
    ({"mesh/msh-2.2": {"file": "mesh.msh", "format": "f", "says": "s", "opened": {"environment": "nosuch",
                                                                                 "command": ["c", "{file}"]}}},
     '"mesh/msh-2.2".opened.environment'),
    ({"mesh/msh-2.2": {"file": "mesh.msh", "format": "f", "says": "s", "opened": {"environment": "gmsh",
                                                                                 "command": ["gmsh", "{path}"]}}},
     '"mesh/msh-2.2".opened.command'),
])
def test_an_artifact_type_that_misstates_itself_does_not_load(definitions, change, at):
    """Fails if an artifact type is named otherwise than `<what>/<form>`, its file is not a path in
    its stage's run — steps of a file's name, none hidden, so none leaves the run — or it is opened
    in an environment that does not exist or by a command naming another placeholder than its file
    (workflow.md § 2.2: "`file` is its path in the run") — each refused at its key in
    `artifacts.toml`."""
    _declared(definitions, "artifacts.toml", change)
    assert at in _refused_in(definitions, catalogue.load_catalogue)["artifacts.toml"]


def _refused_in(definitions: Path, load) -> dict[str, list[str]]:
    """The catalogue's refusal of what ``load`` loads: each file, by its path from the definitions,
    with the key paths at fault."""
    with pytest.raises(DefinitionError) as caught:
        load(definitions)
    errors = caught.value.errors if isinstance(caught.value, CatalogueError) else [caught.value]
    return {Path(e.file).relative_to(definitions).as_posix(): [where for where, _ in e.problems] for e in errors}


def test_two_engine_definitions_declaring_one_engine_are_refused_each_in_its_file(definitions):
    """Fails if two environments' definitions, each in its own file, may both declare one engine — a
    study's `engine` would not name one environment, the catalogue resolving an engine to its
    definition's alone — or the refusal names but one of them, or not at its `engine`
    (definitions.md § 2.2; framework.md § 5)."""
    (definitions / "environments" / "again.toml").write_text(_shipped("ngsolve"))
    assert _refused_in(definitions, load_environments) == {"environments/again.toml": ["engine"],
                                                          "environments/ngsolve.toml": ["engine"]}


ELMER_GEOMETRY_ROUTE = 'blocks = [{ kind = "mesh", filler = "gmsh" }, { kind = "convert", filler = "elmergrid" }]'


@pytest.mark.parametrize("blocks, at, named", [
    ('blocks = [{ kind = "mesh", filler = "gmsh" }, { kind = "convert", filler = "nosuch" }]', 1, ("filler", "nosuch")),
    ('blocks = [{ kind = "mesh", filler = "gmsh" }, { kind = "convert", filler = "gmsh" }]', 1, ("filler", "gmsh")),
    ('blocks = [{ kind = "mesh", filler = "gmsh" }, { kind = "mesh", filler = "gmsh" }]', 1, ("kind", "mesh")),
    ('blocks = [{ kind = "convert", filler = "elmergrid" }, { kind = "mesh", filler = "gmsh" }]', 0,
     ("filler", "elmergrid")),
    ('blocks = [{ kind = "observe", filler = "gmsh" }]', 0, ("kind", "observe")),
], ids=["a filler no declaration holds", "a filler of another type than its kind's", "a kind twice",
        "a block before the one whose output it reads", "a kind its step leaves to no plan"])
def test_an_engines_plan_that_misstates_its_route_does_not_load(definitions, blocks, at, named):
    """Fails if an engine's plan may name, in a route for the mesh, a filler no declaration holds or
    one of another filler type than its kind's, a kind twice, a block whose inputs neither the
    geometry nor a block before it gives by type, or a kind no conceptual step leaves to the plan —
    or the catalogue refuses it elsewhere than at that block of the engine's definition
    (definitions.md § 2.2, an engine's route: "it names a tool that no declaration holds, or one that
    is no tool of its kind"; "it has a stage whose inputs neither the geometry nor a stage before it
    gives, by type"; "it names a phase that `stages.toml` leaves to no route"; § 4: a route "names no
    kind twice in one route"; today the environment's `[plan]`, until plan item 14e)."""
    kit.rewrite(definitions / "environments" / "elmer.toml", ELMER_GEOMETRY_ROUTE, blocks)
    with pytest.raises(CatalogueError) as caught:
        catalogue.load_environments(kit.ctx().definitions)
    found = {Path(e.file).relative_to(definitions).as_posix(): e.problems for e in caught.value.errors}
    assert list(found) == ["environments/elmer.toml"], found
    (where, reason), *_ = found["environments/elmer.toml"]
    name, value = named
    assert where == f"plan.mesh.geometry.blocks.{at}" and reason.values[name] == (Piece(value, True),), found


GIVEN_ARGUMENTS = 'arguments = ["{given}", "{groups}", "{mesh}", "{regions}"]'
GIVEN_WRITES = 'writes = { mesh = "mesh/msh-2.2", regions = "mesh/regions" }'


@pytest.mark.parametrize("changes, at", [
    ([(GIVEN_ARGUMENTS, GIVEN_ARGUMENTS.replace("regions", "map")),
      (GIVEN_WRITES, GIVEN_WRITES.replace("regions =", "map ="))], "check"),
    ([(GIVEN_ARGUMENTS, GIVEN_ARGUMENTS.replace('"]', '", "{contract}"]'))], "arguments"),
], ids=["a file its check reads, written by no name it knows", "a document its stage is not handed"])
def test_a_mesher_is_held_to_the_stage_kind_it_fills(definitions, changes, at):
    """Fails if a mesher's check may name a file the mesher neither reads nor writes — the region
    map it reads, renamed in the mesher's arguments and writes, its check still reading `regions` —
    or a mesher may hand its program a document its stage is not handed (workflow.md §§ 2.1, 2.3;
    definitions.md § 2.2: "a placeholder is not one its field accepts")."""
    for old, new in changes:
        kit.rewrite(definitions / "meshers" / "given.toml", old, new)
    assert _refused_in(definitions, catalogue.load_meshers) == {"meshers/given.toml": [at]}


@pytest.mark.parametrize("old, new, at", [
    ('exercises = ["potential", "insulating", "interface", "relative_permittivity"]',
     'exercises = ["potential", "tunneling", "interface", "relative_permittivity"]',
     "benchmarks.layered_capacitor.exercises[1]"),
    ('project = "layered_capacitor"', 'project = "nowhere"', "benchmarks.layered_capacitor.project"),
    ('potential_low = {value = 0.4, unit = "V"}', 'potential_low = {value = 0.4, unit = "VV"}',
     "benchmarks.layered_capacitor.reference.potential_low.unit"),
], ids=["a kind its formulation lacks", "a project that is no template", "a unit the grammar does not read"])
def test_a_benchmark_that_misstates_itself_does_not_load(definitions, old, new, at):
    """Fails if a benchmark exercises a kind its formulation lacks, names a project that is none of
    femkit's templates, or a reference value whose unit the unit grammar does not read — each
    refused at its key in its formulation's file (models.md § 4: a benchmark names its
    formulation's kinds and one of femkit's project templates; core.md § 11, "One grammar")."""
    kit.rewrite(definitions / ELECTROSTATICS, old, new)
    assert at in _refused_in(definitions, catalogue.load_formulations)[ELECTROSTATICS]


def test_an_environment_listing_a_pip_package_does_not_load():
    """Fails if an environment listing a pip package loads, though femkit installs nothing with
    pip: the package would be missing from the environment it builds (envs.md § 3.7)."""
    data = tomllib.loads(_shipped("ngsolve"))
    data["packages"]["pip"] = ["requests"]
    with pytest.raises(DefinitionError) as caught:
        validate(EnvironmentDefinition, data, "ngsolve.toml")
    assert "packages.pip" in [path for path, _ in caught.value.problems]


def test_a_mesher_is_checked_against_the_environments_as_loaded_and_a_broken_one_said_once(definitions):
    """Fails if a mesher may not name a CUDA environment — one no file is named after — or may name
    one that is none; or if a broken environment file is reported again under the meshers, as a
    mesher naming an environment that is none, rather than the check between them left out while
    the environments do not load (definitions.md § 2.2: "A check whose other file did not load is
    left out: that file's own failure is already said"; envs.md § 3.5)."""
    from femkit.definitions.catalogue import load_catalogue, load_meshers
    mesher = definitions / "meshers" / "gmsh.toml"
    shipped = mesher.read_text()
    mesher.write_text(shipped.replace('provided_by = "gmsh"', 'provided_by = "elmer-cuda"', 1))
    assert load_meshers(definitions)["gmsh"].provided_by == "elmer-cuda"
    mesher.write_text(shipped.replace('provided_by = "gmsh"', 'provided_by = "nowhere"', 1))
    assert _refused_in(definitions, load_meshers) == {"meshers/gmsh.toml": ["provided_by"]}
    (definitions / "environments" / "web.toml").write_text("this is [ no TOML\n")
    assert list(_refused_in(definitions, load_catalogue)) == ["environments/web.toml"]


# ------------------------------------------------------------------ what a part reads (definitions.md § 1)

@pytest.mark.parametrize("change, at", [
    ({"unit": "furlong"}, "relative_permittivity.unit"),
    ({"equivalents": ["conductivity"]}, "relative_permittivity.equivalents[0]"),
    ({"equivalents": ["relative_permittivity"]}, "relative_permittivity.equivalents[0]"),
    ({"names": {"nowhere": "eps"}}, "relative_permittivity.names.nowhere"),
], ids=["a unit the table does not read", "an equivalent not on the list", "itself as its equivalent",
        "a name in a source no importer declares"])
def test_a_property_that_misstates_itself_does_not_load(definitions, change, at):
    """Fails if the property list loads with a unit the unit table does not read, an equivalent
    form that is not on the list or is the property itself, or a name in a source that is no
    declared one — no importer's file in `importers/` (materials.md § 1: `names`, "Each key is a
    declared source"; "A key that names no source is refused when the list loads"; § 7)."""
    path = definitions / "properties.toml"
    data = tomllib.loads(path.read_text())
    data["relative_permittivity"] |= change
    write_toml(path, data)
    with refused(DefinitionError, "definition-invalid", str(path)) as caught:
        catalogue.load_properties(kit.ctx().definitions)
    assert at in [where for where, _ in caught.value.problems], caught.value.problems


def test_schema_check_refuses_a_state_table_naming_an_operation_not_registered(definitions):
    """Fails if `schema check` passes a machine's table one of whose actions names an operation that
    is not registered — the registry's operations never handed to the tables — rather than reported
    in its file at its key path (definitions.md § 2.3: `schema check` checks "each state table's
    operations, by their names and their requests' fields"; core.md § 7: "`schema check` checks that
    every action names a registered operation")."""
    path, at = definitions / "states" / "part.toml", "actions.unloadable.fix.operation"
    kit.rewrite(path, "unloadable = {}", 'unloadable = { fix = { describe = "d", operation = "part.fix" } }')
    result = run("schema.check")
    assert [(i.code, i.subject) for i in result.issues] == [("definition-invalid", str(path))]
    said = result.issues[0].sentence.values
    assert [said[k] for k in ("file", "at")] == [(Piece(str(path), True),), (Piece(at, True),)], said


@pytest.mark.parametrize("name, holds", [("half_made", {"notes.txt": ""}), ("Big", {"project.toml": "schema = 1\n"})],
                         ids=["a folder holding no project file", "a name the rule cannot name"])
def test_schema_check_refuses_a_template_that_is_no_project_named_bare(definitions, name, holds):
    """Fails if `schema check` passes a template folder that holds no project file, or whose name
    the name rule cannot name, so `project new --from` could not copy it (definitions.md § 2.3: "that
    each template is a project named by one step of the name rule"; projects.md § 7)."""
    folder = definitions / "templates" / name
    folder.mkdir()
    for rel, text in holds.items():
        (folder / rel).write_text(text)
    result = run("schema.check")
    assert [(i.code, i.subject) for i in result.issues] == [("definition-invalid", str(folder))]


def test_femkits_own_data_writes_each_quantity_in_the_one_form_read_exactly():
    """Fails if a quantity in femkit's own definitions — a dispersion list's constant, a
    formulation's constant or a benchmark's reference value — is written as a text, or reaches its
    model through a binary float, or a benchmark's tolerance, a plain number, is not one (core.md
    § 11: "One quantity form, everywhere a quantity is written: the person's parts, materials and
    studies, and femkit's own data"; "Exact": "A TOML number is read by the text the person
    wrote")."""
    from fractions import Fraction

    def held(measure) -> tuple:
        return measure.value, measure.unit

    c = kit_ctx()
    constants = catalogue.dispersion(c).constants
    assert held(constants["planck"].value) == (Fraction(662607015, 10 ** 42), "J s")
    assert held(constants["speed_of_light"].value) == (299792458, "m/s")
    f = catalogue.formulations(c)["electrostatics"]
    assert held(f.constants["vacuum_permittivity"].value) == (Fraction(88541878188, 10 ** 22), "F/m")
    bench = f.benchmarks["layered_capacitor"]
    assert bench.tolerance == Fraction(1, 10 ** 9) and not isinstance(bench.tolerance, float)
    assert held(bench.reference["potential_low"]) == (Fraction(2, 5), "V")


def test_a_clean_start_that_removes_what_no_pattern_passes_is_refused_when_it_loads(definitions):
    """Fails if process.toml loads with a `removes` entry no pattern of its `passes` takes — a variable
    no pattern passes is never kept, so the entry removes nothing and reads as a protection it is not
    (envs.md § 5; definitions.md § 2.2)."""
    from femkit.definitions.models import ProcessStart
    kit.rewrite(definitions / "process.toml", 'removes = [', 'removes = ["LD_PRELOAD", ')
    with pytest.raises(DefinitionError) as caught:
        load_toml(definitions / "process.toml", ProcessStart)
    assert any(Piece("LD_PRELOAD", True) in reason.values.get("idle", ()) for _, reason in caught.value.problems), \
        caught.value.problems


def test_a_filler_type_whose_declarations_lie_in_no_type_of_definition_does_not_load(definitions):
    """Fails if a filler type of `stages.toml` may say its declarations lie in a type of shipped
    definition the catalogue holds not — the stages it fills would find no declaration — or the
    meshers load from anywhere but where their filler type says they lie (definitions.md § 2.2:
    "Between files … loading fails when a reference names nothing"; § 1: today "`stages.toml`
    declares filler types", until plan item 14b)."""
    kit.rewrite(definitions / "stages.toml", 'declarations = "meshers"', 'declarations = "mesh_makers"')
    with pytest.raises(DefinitionError) as caught:
        catalogue.load_stages(kit.ctx().definitions)
    assert "fillers.mesher.declarations" in [path for path, _ in caught.value.problems], caught.value.problems


def test_a_part_a_stage_is_made_from_that_no_declaration_has_does_not_load(definitions):
    """Fails if a filler type of `stages.toml` may name, among the parts of its declaration a stage
    is made from, one its declarations have not — the stage's identity would fail at `study flow`
    instead of at load (definitions.md § 2.2: "Between files … loading fails when a reference names
    nothing"; § 1: today a filler type's `stage_parts`, until plan item 14b)."""
    kit.rewrite(definitions / "stages.toml", 'stage_parts = ["reads", "writes"]\n\n[fillers.converter]',
                'stage_parts = ["reads", "written"]\n\n[fillers.converter]')
    assert _refused_in(definitions, catalogue.load_stages) == {"stages.toml": ["fillers.mesher.stage_parts"]}


# ------------------------------------------------------------------ the two passes (definitions.md § 2.2)

def test_each_shipped_file_is_read_once_by_a_command_whatever_types_it_asks_for(definitions):
    """Fails if a command that asks for several types of definition — the environments, the stage
    kinds, the meshers, the formulations, the whole catalogue — opens one shipped file more than once:
    each loader loading again the types it reads, the unit table read for every type its quantities
    are read by (definitions.md § 2.2: "Each type of the catalogue's list loads in the list's order,
    each file once")."""
    c = kit_ctx()
    with kit.opens() as seen:
        catalogue.environments(c), catalogue.stages(c), catalogue.meshers(c), catalogue.converters(c)
        catalogue.formulations(c), catalogue.importers(c), catalogue.load(c)
    read = [p for p in seen if p.is_relative_to(definitions) and p.is_file()]
    twice = sorted({str(p.relative_to(definitions)) for p in read if read.count(p) > 1})
    assert read and twice == [], twice


def test_a_check_between_two_files_is_never_skipped_because_another_file_failed(definitions):
    """Fails if a check between two types' files is left out because a third file failed: an engine's
    plan naming a converter that is none, held to the meshing declarations, while `stages.toml` names
    a program `programs.toml` does not hold — the plan said only once the stage kinds are mended
    (definitions.md § 2.2: "Then every check between files runs once, over the types that loaded")."""
    kit.rewrite(definitions / "environments" / "elmer.toml", ELMER_GEOMETRY_ROUTE,
                ELMER_GEOMETRY_ROUTE.replace('filler = "elmergrid"', 'filler = "nosuch"'))
    kit.rewrite(definitions / "stages.toml", '"stages/check_geometry.py"', '"stages/nowhere.py"')
    refused = _refused_in(definitions, catalogue.load_catalogue)
    assert refused["stages.toml"] == ["kinds.geometry.check"]
    assert refused["environments/elmer.toml"] == ["plan.mesh.geometry.blocks.1"]


def test_a_parsers_read_runs_in_an_environment_that_exists(definitions):
    """Fails if an engine's definition loads naming, for its parser's read, an environment no
    definition makes — its read stage would be prepared to run where nothing is installed
    (definitions.md § 2.2: a place "that is no environment's name"; today the parser's `read`, until
    plan item 14b; workflow.md § 2.1)."""
    kit.rewrite(definitions / "environments" / "elmer.toml", 'read = "postprocess"', 'read = "nowhere"')
    assert _refused_in(definitions, catalogue.load_environments) == {"environments/elmer.toml": ["parser.read"]}


def test_an_engines_solve_is_a_kind_its_step_can_hold(definitions):
    """Fails if an engine's plan loads whose solve names a kind `stages.toml` declares but the solve
    cannot hold — the mesh, which a mesher fills — so its stages would form a second mesh where the
    solve belongs (definitions.md § 2.2: "it names a kind that no `stages.toml` declares, or one that
    the phase it realises cannot hold")."""
    elmer = definitions / "environments" / "elmer.toml"
    assert '[plan.solve]\nkind = "solve"' in elmer.read_text()
    kit.rewrite(elmer, '[plan.solve]\nkind = "solve"', '[plan.solve]\nkind = "mesh"')
    assert _refused_in(definitions, catalogue.load_environments) == {"environments/elmer.toml": ["plan.solve.kind"]}


def test_a_command_check_names_its_program_by_its_key_in_the_registry(definitions):
    """Fails if an environment's command check loads naming its program otherwise than by an entry
    of `programs.toml` keyed by its path — a module of femkit's started by `-m`, or a path the registry
    does not hold — so its fingerprint could not hold the program's chain (envs.md § 5.2: "No program
    femkit runs inside an environment is named anywhere else but by its key")."""
    gmsh = definitions / "environments" / "gmsh.toml"
    kit.rewrite(gmsh, 'run = ["python", "stages/environment_check.py", "{work}"]',
                'run = ["python", "stages/nowhere_check.py", "{work}"]')
    assert _refused_in(definitions, catalogue.load_environments) == {"environments/gmsh.toml": ["checks[0].run"]}
    kit.rewrite(gmsh, 'run = ["python", "stages/nowhere_check.py", "{work}"]',
                'run = ["python", "-m", "femkit.engines.stages.environment_check", "{work}"]')
    assert _refused_in(definitions, catalogue.load_environments) == {"environments/gmsh.toml": ["checks[0].run"]}


def test_a_step_stages_toml_leaves_to_the_plan_is_a_part_of_an_engines_plan(definitions):
    """Fails if `stages.toml` loads leaving a step to the engine's plan that the plan holds no part
    of — the plan's parts read by the step's name, one would be met first where a case's stages are
    formed — or the plan holds a part no step leaves to it (definitions.md § 4; workflow.md § 2.1)."""
    stages = definitions / "stages.toml"
    kit.rewrite(stages, "[steps.solve]\nplan = true\n", "[steps.solve]\nplan = true\n\n[steps.adapt]\nplan = true\n")
    assert _refused_in(definitions, catalogue.load_stages) == {"stages.toml": ["steps.adapt"]}
