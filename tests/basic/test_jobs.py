"""The run layer on a machine without a scheduler (jobs.md §§ 1–6, 8): the catalogue of a folder's
files; a study's jobs as `study prep` writes them — the geometry job and one for each case, named and
resourced by § 1.2's one rule; `job.sh` and each stage's `run.sh` run end to end beside the monitor,
each run opened by its own script and its inputs opened by the opener; runs and jobs observed through
the run door and their tables; launched in the background or waited on, listed and cancelled.

Every fixture comes from `study prep` of a copy of the Laplace template on a machine of stand-ins:
the environments a run enters are stand-in ones where the stand-in manager keeps its environments,
in the test's own folder, entered by their names by a stand-in activation hook — a `conda` shell
function — never the person's manager; no control environment stands in, and a `femkit` on PATH is a
tripwire, so a job that called femkit fails the test. The geometry stage is the vehicle: the
person's `geometry.py` is the test's command. A run's records a test writes itself are written
through femkit's own models: femkit's own format.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from tests import kit
from tests.kit import a_record, apply, ctx, files, laplace, refused, run, sleeper, wait_until  # noqa: F401 -- fixtures
from femkit.config import settings
from femkit.core import clock, dirs, persist, process, reading, schema
from femkit.core.errors import Refused, UsageError
from femkit.core.schema import DefinitionError
from femkit.definitions import catalogue
from femkit.definitions.stages import document
from femkit.programs import documents, store
from femkit.envs import layout as envs_layout
from femkit.envs.records import Manifest
from femkit.jobs import addresses, folders, layout, prepare, record, runs

SOLVER = '#!/bin/sh\n. "./$1"\n'   # the stand-in solver: runs its input file, in the run directory
STUDY, ENGINE = "potential_distribution", "elmer"
ENVIRONMENTS = ("gmsh", "elmer", "toolbox")


@pytest.fixture
def here(tmp_path, tripwire_dir) -> Path:
    """This machine as config.toml and its record state it (`kit.stand_in_machine`): stand-in
    `gmsh`, `elmer` and `toolbox` environments, `elmer`'s `ElmerSolver` running its input file.
    Returns the manager's root."""
    root = kit.stand_in_machine(tmp_path, tripwire_dir, {env: {"ElmerSolver": SOLVER} if env == "elmer" else {}
                                                         for env in ENVIRONMENTS})
    machine("local", root)
    return root


def machine(name: str, root: Path, identity: str | None = None, **changes) -> Path:
    """A record of a machine without a scheduler, named ``name``, holding this machine's settings."""
    config = settings.load(ctx(), fresh=True).config
    changes.setdefault("settings", record.settings_now(config).model_dump(exclude_none=True))
    changes.setdefault("manager", {"kind": "conda", "path": os.environ["FEMKIT_ENV_MANAGER"], "version": "26.7",
                                   "root": str(root), "platform": "linux-64", "run_enters": True})
    changes.setdefault("scheduler", {"kind": "local"})
    changes.setdefault("partitions", {})
    changes.setdefault("queues", [])
    r = a_record(identity=identity or dirs.host(),
                 environments={e: kit.listed_as("ready", install_fingerprint="abc") for e in ENVIRONMENTS}, **changes)
    return record.write(record.path(name), r)


def prepped(engine: str = ENGINE, study: str = STUDY, **more):
    """`study prep` of the Laplace copy, every script it wrote read by `bash -n`: each rendered script
    is shell."""
    out = apply("study.prep", project="laplace_square", study=study, engine=engine, **more)
    assert out.status == "done", out.report
    for j in out.jobs:
        for name in (files().name("job_script"),):
            checked = subprocess.run(["bash", "-n", str(Path(j.job) / name)], capture_output=True, text=True)
            assert checked.returncode == 0, checked.stderr
    for s in out.stages:
        script = Path(s.folder) / files().name("script")
        if script.is_file():
            checked = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
            assert checked.returncode == 0, checked.stderr
    return out


def jobs_of(out) -> dict[str, Path]:
    """Each job `study prep` wrote, by its name, its folder."""
    return {Path(j.job).name: Path(j.job) for j in out.jobs}


def stage_folders(job: Path) -> list[Path]:
    """A job's stages' folders, in its order."""
    return [(job / s).resolve() for s in runs.request_of(ctx(), job).stages]


def geometry_does(project: Path, script: str) -> None:
    """The person's `geometry.py`, the test's command: what the geometry stage runs."""
    (project / "components" / "square" / "geometry.py").write_text(script)


def bash_job(job: Path, *args: str, env: dict | None = None, timeout: float = 120) -> subprocess.CompletedProcess:
    """`bash job.sh` typed in a job's folder, in a session of its own as a terminal starts one, with
    no femkit: what a person types where femkit is not installed (jobs.md § 4.4)."""
    return subprocess.run(["bash", files().name("job_script"), *args], cwd=job, capture_output=True, text=True,
                          timeout=timeout, env=env, start_new_session=True)


def newest(folder: Path) -> Path:
    found = runs.runs(ctx(), folder)
    assert found, f"{folder} has no run"
    return found[-1]


def seen(run_: Path) -> runs.RunSeen:
    return runs.observe(ctx(), run_)


def state_of(stage: Path):
    return run("job.status", dir=str(stage)).state


@pytest.fixture(autouse=True)
def nothing_left_running(tmp_path):
    """Every job a test started, stopped when it ends: none outlives its test."""
    yield
    for hold_ in tmp_path.rglob("hold"):
        hold_.unlink()
    for start in tmp_path.rglob("start-*.json"):
        found = schema.read_record(start, runs.RunStarted).value
        job = found.address() if found is not None else None
        if job is not None and job.pid != os.getpid() and job.identity().alive():
            process.end(job.identity(), grace=1, group=True)


# ------------------------------------------------------------------ the catalogue (jobs.md § 1.1)

def test_the_catalogue_is_read_once_per_invocation_and_anew_by_the_next(definitions):
    """Fails if the catalogue of a folder's files is not read through the invocation's context:
    within one invocation, a change to it after it was read is not seen; the next invocation reads
    it anew, never answered from an earlier one's read (jobs.md § 1.1: "The catalogue is the file
    `jobs/layout.py` reads through the per-invocation cache"; api.md § 2.4)."""
    first = ctx()
    assert layout.read_once(first).name("request") == "job.toml"
    kit.rewrite(definitions / "jobs" / "files.toml", 'name = "job.toml"', 'name = "request.toml"')
    assert layout.read_once(first).name("request") == "job.toml"
    assert layout.read_once(ctx()).name("request") == "request.toml"


# ------------------------------------------------------------------ the request (jobs.md § 2)

RESOURCES = {"ranks": 1, "threads": 3, "gpus": 0}


@pytest.mark.parametrize("change, key", [
    ({"command": ["ElmerSolver", "{share:geometry.xao}"]}, "command[1]"),   # a share the request does not list
    ({"command": ["ElmerSolver", "{mesh?}"]}, "command[1]"),                # an optional placeholder: none is given
    ({"check": ["{python:3}", "check.py"]}, "check[0]"),                    # {python} takes no argument
    ({"inputs": ["case.sif", "ended.json"]}, "inputs[1]"),                  # a record's name
    ({"stages": ["../a"]}, "command"),                                      # a command and stages both
    ({"shares": [{"folder": "../g", "file": "case.sif"}]}, "shares[0]"),     # a file taken under an input's name
])
def test_a_request_is_refused_at_its_key_where_it_breaks_its_rule(tmp_path, change, key):
    """Fails if a request loads that names a file it does not take, holds a placeholder no run
    gives, takes a name of femkit's own, is both a stage's and a job's, or takes a file under a name
    the run would hold twice (jobs.md § 2: "A name the run would hold twice is refused at prep";
    core.md § 2.1)."""
    folder = tmp_path / "calc"
    folder.mkdir()
    persist.write_toml(folder / files().name("request"), {
        "name": "x", "environment": "elmer", "command": ["ElmerSolver", "case.sif"], "inputs": ["case.sif"],
        "resources": RESOURCES, **change})
    with pytest.raises(DefinitionError) as caught:
        runs.request_of(ctx(), folder)
    assert any(p.path.startswith(key.split("[")[0]) for p in caught.value.problems), caught.value.problems


# ------------------------------------------------------------------ a study's jobs (jobs.md § 1.2)

def no_axis(project: Path) -> None:
    """The study with no axis that makes cases: its `[axes]` table emptied."""
    path = project / "studies" / f"{STUDY}.toml"
    text = path.read_text()
    start = text.index('[axes."mesh:uniform:size"]')
    end = text.index("# groups of axes that step together")
    path.write_text(text[:start] + text[end:])


@pytest.mark.parametrize("study, expected", [
    ("template", ["geometry", "size-0.1m-elmer", "size-0.05m-elmer", "size-0.025m-elmer"]),
    ("no axis", ["geometry", "elmer"]),
])
def test_each_job_prep_writes_and_each_stage_in_it_state_the_resources_the_study_states_for_that_job(
        laplace, here, study, expected):
    """Fails if prep writes other jobs than the geometry job and one for each case, named by the case's
    label and the engine — the engine alone where no axis makes cases — each listing its stages in the
    order they run; or a job asks other resources than its stages ask together: the largest counts
    any of them asks, and the sum of their walls, each its table's once for each set it runs, a read
    adding none; or a stage of a kind that runs one process states other than one rank, its table's
    cores as its threads and no GPU (jobs.md § 1.2: "What a job asks is what its stages ask together";
    "a read adds no wall of its own"; "A stage of a kind that runs one process states one rank")."""
    if study == "no axis":
        no_axis(laplace)
    out = prepped()
    jobs = jobs_of(out)
    assert list(jobs) == expected
    geometry = runs.request_of(ctx(), jobs["geometry"])
    assert [Path(s).parent.name for s in geometry.stages] == ["geometry"]
    assert (geometry.resources.wall, geometry.resources.memory) == ("00:05:00", "1G")
    for name in expected[1:]:
        req = runs.request_of(ctx(), jobs[name])
        assert [Path(s).parent.name for s in req.stages] == ["mesh", "convert", "solve", "read", "observe"]
        # mesh 5 min + convert 5 min + solve 10 min (one set) + read none + observe 5 min
        assert (req.resources.wall, req.resources.memory) == ("00:25:00", "2G")
        assert (req.resources.ranks, req.resources.threads, req.resources.gpus) == (1, 1, 0)
        mesh = runs.request_of(ctx(), stage_folders(jobs[name])[0])
        assert (mesh.one_process, mesh.resources.ranks, mesh.resources.gpus, mesh.resources.wall) == (True, 1, 0, None)
        assert [r.job for r in [folders_prepared(s) for s in stage_folders(jobs[name])]] == \
            [os.path.relpath(jobs[name], s) for s in stage_folders(jobs[name])]


def folders_prepared(folder: Path):
    return folders.prepared(ctx(), folder).value


#: Each engine's wall for the loop over two sets: Elmer's a run of sets, NGSolve's its own loop.
LOOP_WALL = {
    "elmer": "00:40:00",  # mesh 5 + convert 5 + solve 10 × 2 sets + read none + observe 5 × 2 sets
    "ngsolve": "00:35:00",  # mesh 5 + solve 10 × 2 sets + read none + observe 5 × 2 sets
}


@pytest.mark.parametrize("engine", list(LOOP_WALL))
def test_a_study_whose_only_axis_is_a_loop_has_the_jobs_geometry_and_its_engines(engine, laplace, here):
    """Fails if a study whose one axis goes into each case's loop has other jobs than `geometry` and
    one named by the engine alone, its solve's wall counted once for each set it runs, whichever way its
    engine's route runs the loop (jobs.md § 1.2: "A stage counts its wall once for each set it runs";
    workflow.md § 7, step 6; definitions.md § 4)."""
    path = laplace / "studies" / f"{STUDY}.toml"
    kit.rewrite(path, '[axes."mesh:uniform:size"]', '[axes."project:definitions.bias"]')
    kit.rewrite(path, 'values = [0.1, 0.05, 0.025]\n# the unit of its values, where what it varies has one\nunit = "m"',
                'values = [1, 2]\n# the unit of its values, where what it varies has one\nunit = "V"')
    jobs = jobs_of(prepped(engine=engine))
    assert list(jobs) == ["geometry", engine]
    assert runs.request_of(ctx(), jobs[engine]).resources.wall == LOOP_WALL[engine]


def test_the_geometry_jobs_end_offers_every_prepped_engines_case_jobs(laplace, here):
    """Fails if the geometry job, once its stage finished, offers other than the launch of every case
    job in its run folder, whatever engine it was prepared for — Elmer's and NGSolve's alike, both
    ways (jobs.md § 1.2: "The geometry job ends with the launch of each case's job in the run folder,
    whatever engine it was prepared for")."""
    elmer = jobs_of(prepped())
    ngsolve = jobs_of(prepped(engine="ngsolve"))
    assert elmer["geometry"] == ngsolve["geometry"]
    kit.finished_run(stage_folders(elmer["geometry"])[0])
    status = run("job.status", dir=str(elmer["geometry"]))
    assert status.state == "finished"
    launches = {a.call.request["job"] for a in status.next if a.call is not None and a.call.operation == "job.launch"}
    cases = {str(f) for jobs in (elmer, ngsolve) for n, f in jobs.items() if n != "geometry"}
    assert launches == cases and len(cases) == 6
    by_hand = {a.shell for a in status.next if a.shell is not None}
    assert by_hand == {f"cd {f} && bash {files().name('job_script')}" for f in cases}


def test_the_geometry_jobs_end_offers_no_job_of_a_case_the_study_no_longer_makes(laplace, here):
    """Fails if the geometry job, once a case is removed from the study, ends with the launch of that
    case's jobs — every engine's, which the same prep lists as unused — rather than of each job of the
    study's current cases that takes from it, every prepped engine's (jobs.md § 1.2: the geometry job
    ends with "the launch of each job of the study's current cases in the run folder that holds a
    stage taking from one of its stages … It never offers a job of a case the study no longer
    makes")."""
    elmer = jobs_of(prepped())
    ngsolve = jobs_of(prepped(engine="ngsolve"))
    kit.rewrite(laplace / "studies" / f"{STUDY}.toml", "values = [0.1, 0.05, 0.025]", "values = [0.1, 0.05]")
    out = prepped()
    assert {Path(f).name for f in out.unused_jobs} == {"size-0.025m-elmer"}
    kit.finished_run(stage_folders(elmer["geometry"])[0])
    status = run("job.status", dir=str(elmer["geometry"]))
    launches = {a.call.request["job"] for a in status.next if a.call is not None and a.call.operation == "job.launch"}
    assert launches == {str(f) for jobs in (elmer, ngsolve) for n, f in jobs.items()
                        if n not in ("geometry", "size-0.025m-elmer", "size-0.025m-ngsolve")}


# ------------------------------------------------------------------ job.sh (jobs.md §§ 4.2, 4.4)

def test_job_sh_keeps_what_finished_runs_the_rest_and_leaves_out_what_takes_from_a_stage_not_finished(
        laplace, here, tripwire_dir):
    """Fails if `job.sh` runs a stage whose newest run finished rather than keeping it, starts one that
    takes from a stage whose newest run did not finish rather than leaving it out — its unreached
    stages reading `not_run` — or exits otherwise than 1 where a stage did not finish and 0 where every
    stage did; or a launch of the job again does not open each stage's next run (jobs.md § 4.2:
    "kept", "left out", "runs"; "It exits 0 only when every stage finished")."""
    jobs = jobs_of(prepped())
    case = jobs["size-0.1m-elmer"]
    mesh, convert, solve, read, observe = stage_folders(case)
    kit.finished_run(stage_folders(jobs["geometry"])[0])
    kit.finished_run(mesh)
    done = bash_job(case)
    assert done.returncode == 1, done.stdout + done.stderr
    assert len(runs.runs(ctx(), mesh)) == 1 and len(runs.runs(ctx(), convert)) == 1
    assert seen(newest(convert)).state.value == "failed"
    assert [state_of(s) for s in (solve, read, observe)] == ["not_run"] * 3
    assert not (tripwire_dir / kit.REACHED).exists() or "femkit" not in (tripwire_dir / kit.REACHED).read_text()
    assert bash_job(case).returncode == 1                       # launched again: what did not finish runs again
    assert len(runs.runs(ctx(), mesh)) == 1
    assert [r.name for r in runs.runs(ctx(), convert)] == [files().run_name(1), files().run_name(2)]
    for stage in (convert, solve, read, observe):
        kit.finished_run(stage)
    assert bash_job(case).returncode == 0


def test_an_observable_added_after_a_cases_job_ran_is_written_into_its_job_and_runs_alone(laplace, here):
    """Fails if, an observables part added once a case's job finished, prep does not write that job
    again holding the part's new observe stage, or the job run again opens a run of any stage but that
    one — every stage that finished kept (models.md § 10.1: "An observe stage that a later prep adds,
    for an observable added, runs when its job is launched again: the job's finished stages are kept,
    and the rest runs"; jobs.md § 1.2; § 4.2: "kept")."""
    jobs = jobs_of(prepped())
    case = jobs["size-0.1m-elmer"]
    before = stage_folders(case)
    for stage in [*stage_folders(jobs["geometry"]), *before]:
        kit.finished_run(stage)
    added = laplace / "observables" / "centre_again"
    shutil.copytree(laplace / "observables" / "midpoint_potential", added)
    for table in ("[observables.potential_centre]", "[observables.potential_centre.takes]"):
        kit.rewrite(added / "observables.toml", table, table.replace("potential_centre", "centre_again"))
    out = prepped()
    assert [j.written for j in out.jobs if Path(j.job) == case] == ["writes it"]
    after = stage_folders(case)
    (new,) = set(after) - set(before)
    assert set(before) < set(after)
    bash_job(case)
    assert [len(runs.runs(ctx(), s)) for s in before] == [1] * len(before)
    assert len(runs.runs(ctx(), new)) == 1


def test_a_sweeps_geometry_job_runs_every_stage_and_one_that_fails_leaves_the_rest_to_run(laplace, here):
    """Fails if a geometry job holding a sweep's geometries stops at the first that fails rather than
    running each, every geometry's run then failed by its script (jobs.md § 4.2: "A stage that fails
    does not stop the job")."""
    sweep(laplace)
    jobs = jobs_of(prepped())
    geometries = stage_folders(jobs["geometry"])
    assert len(geometries) == 3
    geometry_does(laplace, "import sys\nsys.exit(3)\n")
    assert bash_job(jobs["geometry"]).returncode == 1
    assert [seen(newest(g)).state.value for g in geometries] == ["failed"] * 3


def sweep(project: Path) -> None:
    """The study swept over the square's side, which its script reads: a geometry for each value."""
    path = project / "studies" / f"{STUDY}.toml"
    kit.rewrite(path, '[axes."mesh:uniform:size"]', '[axes."project:definitions.side"]')
    kit.rewrite(path, 'values = [0.1, 0.05, 0.025]', 'values = [1, 2, 3]')


def test_a_case_job_copied_with_its_run_folder_runs_by_bash_job_sh_without_femkit_and_femkit_reads_its_runs(
        laplace, here, tmp_path, tripwire_dir):
    """Fails if a case's job, copied with its study's run folder to another place, does not run there
    by `bash job.sh` with no femkit called — each run opened by its stage's own script, its inputs
    opened by the opener, what it takes linked relative into the run — or femkit does not read its
    runs afterwards, as their records say (jobs.md § 4.4: "`bash job.sh`, typed in a job's folder,
    runs the job"; "Both ways run the same code and leave the same records, and femkit reads them
    afterwards"; § 1: "The study's run folder is what you copy")."""
    jobs = jobs_of(prepped())
    kit.finished_run(stage_folders(jobs["geometry"])[0])
    run_folder = jobs["geometry"].parent.parent
    copied = tmp_path / "elsewhere" / run_folder.name
    shutil.copytree(run_folder, copied, symlinks=True)
    case = copied / "jobs" / "size-0.1m-elmer"
    done = bash_job(case)
    assert done.returncode == 1                                   # the stand-in gmsh holds no Gmsh
    mesh = stage_folders(case)[0]
    made = newest(mesh)
    shared = schema.read_record(made / files().record("shared"), document("shared")).value
    (taken,) = shared.shares
    link = made / taken.file
    assert link.is_symlink() and not os.path.isabs(os.readlink(link))
    assert link.resolve().is_relative_to(copied)
    for name in (files().name("request"), files().name("prepared"), files().name("script"), files().name("zip")):
        assert (made / name).is_file()
    assert seen(made).state.value == "failed" and (made / files().name("started")).is_file()
    assert "femkit" not in ((tripwire_dir / kit.REACHED).read_text() if (tripwire_dir / kit.REACHED).exists() else "")


def test_job_status_of_a_run_folder_copied_with_no_project_reads_as_it_does_in_place(laplace, here, tmp_path):
    """Fails if `job status` of a case's job, its study's run folder copied with no project around
    it, says another state, other states of its stages or other next steps than in place: the opened
    run folder needs the project (jobs.md § 1: "From a folder alone, it is opened as `job status` …
    name one, and as a run folder copied with no project is read … Opened either way, it is the same
    object")."""
    jobs = jobs_of(prepped())
    kit.finished_run(stage_folders(jobs["geometry"])[0])
    run_folder = jobs["geometry"].parent.parent
    copied = tmp_path / "elsewhere" / run_folder.name
    shutil.copytree(run_folder, copied, symlinks=True)

    def read(folder: Path) -> tuple:
        shown = run("job.status", dir=str(folder))
        return (shown.state, [s.state for s in shown.stages],
                [a.call.operation if a.call is not None else a.shell for a in shown.next])

    held = read(jobs["size-0.1m-elmer"])
    assert held[1] and read(copied / "jobs" / "size-0.1m-elmer") == held


def test_job_sh_is_the_same_with_a_scheduler_and_without(laplace, here):
    """Fails if, for one run folder and one record, `job.sh` differs byte for byte whether the record
    names a scheduler or none, or a scheduler's does not add `submit.sh`, the one addition (jobs.md
    § 4.4: "For one folder and one record, `job.sh` is the same with a scheduler and without, and
    `submit.sh` is the one addition: a test holds it byte for byte")."""
    without = jobs_of(prepped())
    plain = {name: (j / files().name("job_script")).read_bytes() for name, j in without.items()}
    assert not any((j / files().name("submit")).exists() for j in without.values())
    machine("cluster-a", here, identity=dirs.host(), scheduler={
        "kind": "slurm", "commands": {"submit": "/usr/bin/sbatch"}}, partitions={"p1": {
            "max_time": "1-00:00:00", "max_cpus_per_node": "unlimited", "def_mem_per_cpu_mib": 2048,
            "allow_qos": "all", "deny_qos": [], "node_groups": [{"count": 1, "cores": 8, "memory_mib": 16000,
                                                                "gpus": {}, "architecture": "x86_64"}]}},
        queues=[{"partition": "p1", "qos": None, "max_time": "1-00:00:00", "max_cpus": 8, "max_memory_mib": 16000,
                 "max_gpus": "unlimited", "max_submit_jobs_per_user": "unlimited"}])
    for table in ("meshing", "solve", "observe"):
        kit.rewrite(laplace / "studies" / f"{STUDY}.toml", f'[{table}.resources]\n',
                    f'[{table}.resources]\npartition = "p1"\n')
    assert record.of_this_machine("cluster-a")           # one machine: the same record, with a scheduler
    with_ = jobs_of(prepped(machine="cluster-a"))
    for name, j in with_.items():
        assert (j / files().name("job_script")).read_bytes().replace(b"cluster-a", b"local") == plain[name]
        assert (j / files().name("submit")).is_file()


def test_a_second_start_of_the_same_scheduler_job_writes_its_line_and_ends(laplace, here):
    """Fails if `job.sh` started again under the scheduler job ID its newest start record names — a
    requeue — writes anything, or does not exit 2; or a start with another job ID, or none, is not a
    new start (jobs.md § 4.2: "A second start of the same scheduler job, a requeue ... writes nothing,
    and exits 2")."""
    jobs = jobs_of(prepped())
    geometry = jobs["geometry"]
    env = {**os.environ, "FEMKIT_JOB_ID": "4242"}
    geometry_does(laplace, "import sys\nsys.exit(3)\n")
    first = bash_job(geometry, env=env)
    assert first.returncode == 1
    held = sorted(p.name for p in geometry.iterdir())
    again = bash_job(geometry, env=env)
    assert again.returncode == 2, again.stderr
    assert sorted(p.name for p in geometry.iterdir()) == held
    assert bash_job(geometry, env={**os.environ, "FEMKIT_JOB_ID": "4243"}).returncode == 1
    assert bash_job(geometry).returncode == 1
    starts = [p for p in geometry.iterdir() if files().number("start", p.name) is not None]
    assert len(starts) == 3


def test_help_and_a_dry_run_write_nothing_and_any_other_argument_is_refused(laplace, here):
    """Fails if `job.sh` writes anything for `-h` or `--dry-run` — no start record, no log, no run —
    or ends otherwise than 0 for either, or takes any other argument; or if a stage's `run.sh` runs
    outside its own folder (jobs.md § 4, block 1: "The one dry-run grammar"; block 8: "A dry run
    prints the install it would record, and records nothing"; § 4.4: "`bash job.sh --dry-run` ...
    writes nothing")."""
    jobs = jobs_of(prepped())
    geometry = jobs["geometry"]
    stage = stage_folders(geometry)[0]
    kit.installed("gmsh")
    before = {p: kit.tree(p) for p in (geometry, stage)}
    for asked in ("-h", "--dry-run"):
        said = bash_job(geometry, asked)
        assert said.returncode == 0, said.stdout + said.stderr
    assert {p: kit.tree(p) for p in (geometry, stage)} == before
    assert bash_job(geometry, "--now").returncode == 1
    elsewhere = subprocess.run(["bash", str(stage / files().name("script"))], cwd=geometry, capture_output=True,
                               text=True)
    assert elsewhere.returncode == 1 and {p: kit.tree(p) for p in (geometry, stage)} == before


def test_prep_refreshes_a_finished_stages_programs_and_only_a_cold_launch_runs_it_again(laplace, here, definitions):
    """Fails if prep, once femkit's code a stage runs changed, makes a finished stage anew —
    another stage ID — or leaves its folder's `prepared.json` at the old zip, or touches the copy its
    earlier run holds; or `case show` does not offer the cold launch of its job; or a plain launch, or
    `bash job.sh`, runs it again rather than keeping it; or `job launch --cold` does not run it again (jobs.md
    § 3: prep "refreshes a finished stage's programs … without making the stage anew"; § 5: "`job
    launch --cold` … runs every stage and every set of the job anew … finished ones included"; § 5.5,
    `refreshed`). The code changes as a newer femkit changes it: the chain of modules the stage's
    program travels with, its entry in the test's own `programs.toml`, reaches one module more, so the
    zip prep writes differs."""
    geometry_does(laplace, "import sys\nsys.exit(3)\n")
    jobs = jobs_of(prepped())
    geometry = jobs["geometry"]
    (stage,) = stage_folders(geometry)
    ran = kit.finished_run(stage)
    held, zip_ = kit.prepared_of(ran), files().name("zip")
    kit.toml_changed(definitions / "programs.toml", lambda programs: programs["programs/stages/check_geometry.py"]
                     ["modules"].append("programs/stages/carry.py"))
    assert stage_folders(jobs_of(prepped())["geometry"]) == [stage]      # the same stage ID, its one folder
    assert kit.prepared_of(stage)["files"][zip_] == persist.sha256(stage / zip_) != held["files"][zip_]
    assert kit.prepared_of(ran) == held                                  # its earlier run keeps its own copy
    assert state_of(stage) == "refreshed"
    case = run("case.list", project="laplace_square").studies[0].written[0].id
    shown = run("case.show", project="laplace_square", case=case)
    assert ("job.launch", {"job": str(geometry), "cold": True}) in [
        (a.call.operation, a.call.request) for a in shown.next if a.call is not None]
    with kit.refused(Refused, "not-allowed", str(geometry)):
        apply("job.launch", job=str(geometry), foreground=True)
    kept = bash_job(geometry)
    assert kept.returncode == 0, kept.stdout + kept.stderr
    assert runs.runs(ctx(), stage) == [ran]
    apply("job.launch", job=str(geometry), foreground=True, cold=True)
    assert [r.name for r in runs.runs(ctx(), stage)] == [files().run_name(1), files().run_name(2)]
    assert kit.prepared_of(newest(stage))["files"][zip_] == kit.prepared_of(stage)["files"][zip_]


@pytest.mark.parametrize("gone", ["a program femkit holds no more", "an environment femkit defines no more"])
def test_prep_leaves_a_finished_stage_whose_run_script_can_no_longer_be_written_from_its_request(laplace, here, gone):
    """Fails if prep, meeting a finished stage whose run script can no longer be written from its
    request — its request naming a program femkit holds no more, or an environment it defines no more,
    as an older femkit's observe stage names `postprocess` — refuses, fails or writes into it, rather
    than leaving it as it is, zip and run script together (jobs.md § 3: "A stage whose request names a
    program or a module femkit holds no more, or whose run script can no longer be written from its
    request, is left as it is, zip and run script together"). The older femkit's request names the
    geometry's runner by the key it had, `person/drawing.py`, in its programs and its command; or a
    case's observe stage, behind its finished stages, enters the environment by the name it had. Its
    `prepared.json` holds that request, and that environment."""
    jobs = jobs_of(prepped())
    if gone == "a program femkit holds no more":
        job = "geometry"
        (stage,) = stage_folders(jobs[job])
        now, moved = runs.request_of(ctx(), stage), "programs/runners/drawing.py"
        older = now.model_copy(update={key: ["person/drawing.py" if w == moved else w for w in getattr(now, key)]
                                       for key in ("programs", "command")})
        assert moved not in older.programs + older.command and moved in now.programs and moved in now.command
    else:
        job = "size-0.1m-elmer"
        kit.finished_run(stage_folders(jobs["geometry"])[0])
        *before, stage = stage_folders(jobs[job])
        for folder in before:
            kit.finished_run(folder)
        now = runs.request_of(ctx(), stage)
        older = now.model_copy(update={"environment": "postprocess"})
        assert "programs/runners/observing.py" in now.programs and older.environment not in catalogue.environments(ctx())
    ahead = stage_folders(jobs[job])
    text = folders.request_text(ctx(), older)
    (stage / files().name("request")).write_text(text)
    held = kit.prepared_of(stage)
    held["request"], held["environment"] = persist.digest(text), older.environment
    persist.write_json(stage / files().name("prepared"), held)
    kit.finished_run(stage)
    kept = {n: (stage / n).read_bytes() for n in (files().name(one) for one in ("zip", "script", "prepared"))}
    assert stage_folders(jobs_of(prepped())[job]) == ahead      # prep done, the same stages, each its one folder
    assert {n: (stage / n).read_bytes() for n in kept} == kept
    assert state_of(stage) == "finished"


def test_a_refresh_writes_the_run_script_prep_renders_now_so_a_cold_launch_opens_its_run(laplace, here):
    """Fails if prep, refreshing a finished stage whose run script an older femkit wrote, leaves that
    script, so the run script and the programs it runs no longer fit and its run, launched `--cold`,
    stops at its opener; or writes another script than the one prep renders now; or leaves its
    `prepared.json` at the older script's SHA-256 (jobs.md § 3: "The run script and the programs it
    runs are one piece of femkit's code in two files, so they are refreshed together and always
    fit"; § 5.5, `refresh`). The older femkit's script is one written before a run recorded the
    install it entered: its opener's words without the manifest."""
    geometry_does(laplace, "import sys\nsys.exit(3)\n")
    geometry = jobs_of(prepped())["geometry"]
    (stage,) = stage_folders(geometry)
    script_, named = stage / files().name("script"), files().name("script")
    older = re.sub(r' --manifest "\$prefix/"\S+', "", script_.read_text())
    assert older != script_.read_text()
    script_.write_text(older)
    held = kit.prepared_of(stage)
    held["files"][named] = persist.sha256(script_)
    persist.write_json(stage / files().name("prepared"), held)
    ran = kit.finished_run(stage)
    assert stage_folders(jobs_of(prepped())["geometry"]) == [stage]      # the same stage ID, its one folder
    t = prepare.choose(ctx(), None, lambda n: None)
    assert script_.read_text() == prepare.run_script(ctx(), t, prepare.kind_of(ctx(), t), runs.request_of(ctx(), stage),
                                                     kit.prepared_of(stage)["environment"])
    assert kit.prepared_of(stage)["files"][named] == persist.sha256(script_) != held["files"][named]
    assert kit.prepared_of(ran) == held                                  # its earlier run keeps its own copy
    kit.installed("gmsh")
    apply("job.launch", job=str(geometry), foreground=True, cold=True)
    again = newest(stage)
    assert again.name == files().run_name(2)
    ended = schema.read_record(again / files().name("ended"), runs.RunEnded).value
    assert (ended.status, ended.reason) == (3, None)


@pytest.mark.parametrize("cold", [False, True], ids=["launched", "launched --cold"])
def test_a_finished_stage_of_a_job_going_is_held_only_where_the_job_runs_it_again(laplace, here, cold):
    """Fails if, while a stage's job goes again, its finished stage reads `in_job` — offering the job's
    cancel — rather than its newest run's `finished`, where the job keeps it; or reads otherwise than
    `in_job` where the job was launched `--cold`, which runs it again; a stage that has not finished
    reading `in_job` either way (jobs.md § 5.5, row 3: "a job still going holds it, its newest run did
    not finish — or the job was launched `--cold`, which runs it again (§ 4.2) — and it has not started
    its run"; § 4.2: "kept")."""
    jobs = jobs_of(prepped())
    case = jobs["size-0.1m-elmer"]
    mesh, convert, *_ = stage_folders(case)
    kit.finished_run(stage_folders(jobs["geometry"])[0])
    kit.finished_run(mesh)
    kit.job_going(case, cold=cold)
    assert [state_of(mesh), state_of(convert)] == ["in_job" if cold else "finished", "in_job"]


def test_job_sh_names_its_folders_where_it_runs_so_a_copied_run_folder_prints_lines_that_work_there(
        laplace, here, tmp_path):
    """Fails if `job.sh`, run in a copy of its run folder, prints the lines it ends with — each read as
    femkit's command line reads it typed — naming the folders where prep wrote them, rather than where
    it runs (jobs.md § 1: a
    step for this machine names a folder by its full path there; § 4.2: `job.sh` names each from its
    own folder as it runs; framework.md § 7.1: "here or copied anywhere")."""
    jobs = jobs_of(prepped())
    run_folder = jobs["geometry"].parent.parent
    copied = tmp_path / "elsewhere" / run_folder.name
    shutil.copytree(run_folder, copied, symlinks=True)
    geometry = (copied / "jobs" / "geometry").resolve()
    kit.finished_run(stage_folders(geometry)[0])
    done = bash_job(geometry)
    assert done.returncode == 0, done.stdout + done.stderr
    typed = [said for line in done.stdout.splitlines() if (said := kit.as_typed(line))]
    assert all(("job.launch", {"job": str(geometry.parent / name)}) in typed for name in jobs if name != "geometry")
    assert not [v for _, given in typed for v in given.values()
                if isinstance(v, str) and Path(v).is_relative_to(run_folder)]


def test_on_the_machine_a_run_folder_was_prepared_for_its_steps_name_its_folders_by_their_full_paths(laplace, here):
    """Fails if, on the cluster a run folder was prepared for on a workstation — found there by its
    machine's identity, with no record of that name — `job status` of its geometry job names the case
    jobs it ends with by their paths from the project's folder, or for another machine, rather than
    by their full paths there (jobs.md § 1: "a step for the machine the command runs on names a folder
    by its full path there")."""
    machine("cluster-a", here, identity="elsewhere")
    jobs = jobs_of(prepped(machine="cluster-a"))
    arrived(laplace, "cluster-a")
    kit.finished_run(stage_folders(jobs["geometry"])[0])
    steps = run("job.status", dir=str(jobs["geometry"])).next
    launches = {a.call.request["job"] for a in steps if a.call is not None and a.call.operation == "job.launch"}
    assert launches == {str(j) for n, j in jobs.items() if n != "geometry"}
    assert all(a.on is None for a in steps)


def arrived(project: Path, name: str) -> None:
    """The study's run folder for the machine ``name``, prepared on a workstation, as it is on that
    machine once copied there: each folder's copy of its machine's record names this machine, and no
    record of that name is kept here (jobs.md § 1)."""
    for copy in (project / "runs").rglob(files().name("machine")):
        kit.rewrite(copy, 'identity = "elsewhere"', f'identity = "{dirs.host()}"')
    record.path(name).unlink()


def test_on_the_machine_a_run_folder_was_prepared_for_prep_reads_its_copy_whatever_its_record_is_named(
        laplace, here):
    """Fails if, on the machine a run folder was prepared for, found by its machine's identity, prep
    with no `--machine` is refused `no-record` because no record of the run folder's name is kept
    there, rather than reading the run folder's own copy of its record (jobs.md § 1: "whatever its
    own record is named")."""
    machine("cluster-a", here, identity="elsewhere")
    prepped(machine="cluster-a")
    arrived(laplace, "cluster-a")
    assert prepped().machine == "cluster-a"


# ------------------------------------------------------------------ the opener (jobs.md § 4.1)

def test_shares_are_read_where_they_were_made_checked_and_their_path_written_in(laplace, here):
    """Fails if a run copies a file another stage made instead of linking it, from that stage's newest
    finished run, which the run's `shared.json` names; or it takes from a run that did not finish, or
    one changed since its run recorded it — each said at the run's start, its code in `ended.json`
    (jobs.md § 4.1: `shares-changed`; "Where a file it takes has no finished run ... exits naming the
    stage and the file")."""
    jobs = jobs_of(prepped())
    geometry, mesh = stage_folders(jobs["geometry"])[0], stage_folders(jobs["size-0.1m-elmer"])[0]
    with kit.inside_folder(mesh):
        subprocess.run(["bash", files().name("script")], capture_output=True, text=True)
    first = newest(mesh)
    assert schema.read_record(first / files().name("ended"), runs.RunEnded).value.reason.code == "shares-unfinished"
    made = kit.finished_run(geometry)
    with kit.inside_folder(mesh):
        subprocess.run(["bash", files().name("script")], capture_output=True, text=True)
    second = newest(mesh)
    shared = schema.read_record(second / files().record("shared"), document("shared")).value
    assert [s.run for s in shared.shares] == [os.path.relpath(made, second)]
    out = made / shared.shares[0].file
    out.chmod(0o644)
    out.write_text("changed\n")
    with kit.inside_folder(mesh):
        subprocess.run(["bash", files().name("script")], capture_output=True, text=True)
    third = newest(mesh)
    assert schema.read_record(third / files().name("ended"), runs.RunEnded).value.reason.code == "shares-changed"


def test_a_file_taken_under_a_name_its_stage_gives_stands_in_its_run_under_its_role(laplace, here):
    """Fails if `study prep` in Elmer refuses, or fails on, a study whose component writes its own
    mesh — the pass-through takes the script's `mesh.msh` and gives its own `mesh.msh` — or the mesh it
    takes stands in its run under any name but `given/mesh.msh`, the name its program is handed,
    leaving `mesh.msh` to the file it writes; or its `shared.json` does not record that name (jobs.md
    § 2: "That is its own name, but where the run holds another file of that name … then its role in
    its stage stands before it, as a folder"; "the run's `shared.json` records it";
    mesh.md § 3; prep had failed, `mesh.msh` "is named by `outputs` too")."""
    kit.rewrite(laplace / "components" / "square" / "component.toml", "[groups]",
                "[outputs]\nmesh = { order = 1 }\n\n[groups]")
    jobs = jobs_of(prepped())
    geometry, mesh = stage_folders(jobs["geometry"])[0], stage_folders(jobs["size-0.1m-elmer"])[0]
    req = runs.request_of(ctx(), mesh)
    assert ([s.in_run for s in req.shares], "mesh.msh" in req.outputs,
            any("{share:given/mesh.msh}" in w for w in req.command)) == (["given/mesh.msh"], True, True)
    made = kit.finished_run(geometry)
    with kit.inside_folder(mesh):
        subprocess.run(["bash", files().name("script")], capture_output=True, text=True)
    link = newest(mesh) / "given" / "mesh.msh"
    assert link.is_symlink() and link.resolve() == (made / "mesh.msh").resolve()
    assert not (newest(mesh) / "mesh.msh").is_symlink()
    shared = schema.read_record(newest(mesh) / files().record("shared"), document("shared")).value
    assert [(s.file, s.placed) for s in shared.shares] == [("mesh.msh", "given/mesh.msh")]


def test_ngsolves_solve_of_a_components_own_mesh_links_the_very_mesh_its_conversion_read(laplace, tmp_path,
                                                                                         tripwire_dir):
    """Fails if NGSolve's solve of a component's own mesh links the mesh from the pass-through's newest
    run, or any run but the one the conversion's run read, so its report and its mesh describe two
    meshes; or if the solve's record of what it took does not name the conversion's run it came
    through, whose own record names the pass-through's run (jobs.md § 2; mesh.md § 3). The
    pass-through runs again after the conversion: its newest run is another than the one the
    conversion read (jobs.md § 2: "So … NGSolve's solve of a component's own mesh reads the very mesh
    its conversion read"; workflow.md § 2.3: "A stage that takes it takes it from the run the
    conversion's run took it from")."""
    root = kit.stand_in_machine(tmp_path, tripwire_dir, {env: {} for env in ("gmsh", "ngsolve", "toolbox")})
    machine("local", root)
    kit.rewrite(laplace / "components" / "square" / "component.toml", "[groups]",
                "[outputs]\nmesh = { order = 1 }\n\n[groups]")
    jobs = jobs_of(prepped(engine="ngsolve"))
    geometry = stage_folders(jobs["geometry"])[0]
    passed, converted, solve = stage_folders(jobs["size-0.1m-ngsolve"])[:3]
    kit.finished_run(geometry)
    read = kit.finished_run(passed)
    conversion = kit.finished_run(converted)
    kit.finished_run(passed)
    with kit.inside_folder(solve):
        subprocess.run(["bash", files().name("script")], capture_output=True, text=True)
    shared = schema.read_record(newest(solve) / files().record("shared"), document("shared")).value
    took = schema.read_record(conversion / files().record("shared"), document("shared")).value
    (mesh,) = [s for s in shared.shares if s.file == "mesh.msh"]
    (given,) = [s for s in took.shares if s.file == "mesh.msh"]
    assert ((newest(solve) / mesh.run).resolve(), mesh.sha256) == (read.resolve(), given.sha256)
    assert ((solve / mesh.through).resolve(), (conversion / given.run).resolve()) == (conversion.resolve(),
                                                                                      read.resolve())


def observed(file: Path, *, engine: str = ENGINE, amplitude: complex = complex(1.5, -0.25), count: int = 4,
             profile: tuple = ((1.0, 2.0), (3.0, 4.0)), x: tuple[float, float] = (0.0, 1.5e-08),
             reals: dict[str, float] | None = None) -> None:
    """A case's observables laid out as femkit's writer of the one store lays them (models.md §§ 3,
    10.1; `programs/store.py`, `write`), by the store's names, in their place, under the
    store's shape, its engine ``engine``: a complex value, `amplitude`, ``amplitude`` V — 1.5 - 0.25i
    V by default — a count, `count`, ``count``, 4 by default, each real value of ``reals``, in V, by its
    name — none by default — and an array, `profile`, over `samples` and `x` — `samples` a group of two
    axes stepping together, as the writer keeps one: no coordinate of its own, its axes `dataset`,
    names, and `level`, 0.001 and 0.002 V declared in `mV`, each a coordinate along it that `profile`
    names among its `coordinates`, in that order; `x` its own, ``x`` in m declared in `nm`, 0 and
    1.5e-08 m by default — ``profile`` in V at (`a`, 1 mV) and (`b`, 2 mV), 1, 2, 3 and 4 V by default;
    every variable, each coordinate among them, with its `units`, the SI unit its values are in, and
    its `declared_unit`. The writer runs through xarray, which the control environment does not hold
    (tests/engine/test_person.py)."""
    import netCDF4
    import numpy
    from femkit.models.observables import OBSERVED
    file.unlink(missing_ok=True)
    with netCDF4.Dataset(str(file), "w", auto_complex=True) as ds:
        for key, value in {store.SCHEMA: OBSERVED, "study": STUDY, "point": "mesh:uniform:size = 0.1 m",
                           "engine": engine, "part": "observables:midpoint_potential", "script_sha256": "a" * 64}.items():
            ds.setncattr(key, value)
        ds.createDimension("samples", 2)
        ds.createDimension("x", 2)
        for name, dim, kind, values, units, declared in (("dataset", "samples", str, ["a", "b"], "1", "1"),
                                                         ("level", "samples", "f8", [0.001, 0.002], "V", "mV"),
                                                         ("x", "x", "f8", list(x), "m", "nm")):
            coordinate = ds.createVariable(name, kind, (dim,))
            coordinate[:] = numpy.array(values, dtype=object if kind is str else kind)
            coordinate.setncatts({store.UNITS: units, store.DECLARED_UNIT: declared})
        held = ds.createVariable("amplitude", "c16", ())
        held.assignValue(complex(amplitude))
        number = ds.createVariable("count", "i8", ())
        number.assignValue(count)
        number.setncatts({store.UNITS: "1", store.DECLARED_UNIT: "1", store.LONG_NAME: "count", store.DECLARED_TYPE: "int"})
        along = ds.createVariable("profile", "f8", ("samples", "x"))
        along[:] = [list(row) for row in profile]
        along.setncattr(store.COORDINATES, "dataset level")
        real = []
        for name, value in (reals or {}).items():
            real.append(ds.createVariable(name, "f8", ()))
            real[-1].assignValue(value)
        for v, kind in ((held, "complex"), (along, "float"), *((r, "float") for r in real)):
            v.setncatts({store.UNITS: "V", store.DECLARED_UNIT: "V", store.LONG_NAME: v.name, store.DECLARED_TYPE: kind})


def test_result_show_shows_a_complex_value_in_its_parts_and_one_cases_array_whole(laplace, here):
    """Fails if `result show`'s outcome holds a value, a coordinate or a unit otherwise than as a
    number or a name: a complex value otherwise than its real and imaginary parts, `[real,
    imaginary]`, in the unit it shows in; an array otherwise than the dimensions it lies over, its row
    holding no value; the case's point otherwise than each axis's value with its axis's unit; or, for
    one case, an array otherwise than whole, each point's coordinate in the unit it was declared in —
    15 nm, exactly, where the store holds 1.5e-08 m, read by the one rule of a number the store holds
    and never as the double's binary expansion — a group stepping together's axes each a column, in
    the order the file lists them, a coordinate of names as itself (models.md § 11.1: "Its outcome is
    data: every value, every coordinate and every unit it holds is a number or a name"; "A complex
    value is its real and imaginary parts, `[real, imaginary]`"; "for a group of axes stepping
    together, each of its axes, in the order `[together]` lists them"; "With `dims = { x = "nm" }`, a
    coordinate the store holds as `5e-09 m` is the number 5 in `nm`"; core.md § 12, `stored`); or if
    a count, an `int`, is held otherwise than as the whole number it is (models.md § 3: "One typed
    value ... a `type`, the type of its numbers")."""
    jobs = jobs_of(prepped())
    kit.finished_run(stage_folders(jobs["geometry"])[0])
    observe = stage_folders(jobs["size-0.1m-elmer"])[-1]
    made = kit.finished_run(observe)
    (file,) = [o for o in runs.request_of(ctx(), observe).outputs if o.endswith(store.SUFFIX)]
    observed(made / file)
    every = run("result.show", project="laplace_square", study=STUDY, engine=ENGINE)
    assert {r.observable for r in every.rows if r.observable} == {"amplitude", "count", "profile"}
    (row,) = [r for r in every.rows if r.observable == "amplitude"]
    (profile,) = [r for r in every.rows if r.observable == "profile"]
    (count,) = [r for r in every.rows if r.observable == "count"]
    assert (row.value, row.unit) == ([1.5, -0.25], "V")
    assert (type(count.value), count.value, count.unit) == (int, 4, "1")      # a count stays a whole number
    assert (profile.dimensions, profile.value) == (["samples", "x"], None)
    (size,) = row.point.values()
    assert (size.value, size.unit) == (0.1, "m")
    one = run("result.show", project="laplace_square", study=STUDY, engine=ENGINE, case=row.case[:12])
    assert {r.observable for r in one.rows if r.observable} == {"amplitude", "count", "profile"}
    (array,) = one.arrays
    assert (array.units, array.unit) == ({"dataset": "1", "level": "mV", "x": "nm"}, "V")
    assert [p.coordinates["dataset"] for p in array.points] == ["a", "a", "b", "b"]
    assert [p.coordinates["level"] for p in array.points] == [1, 1, 2, 2]
    assert [p.coordinates["x"] for p in array.points] == [0, 15, 0, 15]
    assert [p.value for p in array.points] == [1, 2, 3, 4]


# ------------------------------------------------------------------ result compare (models.md § 11.1)

def finished_case(job: Path, report: dict[str, tuple[list, int]] | str | None = None, **values) -> Path:
    """Each stage of the case's job ``job`` finished in its order, as its runs leave them
    (`kit.finished_run`): the run of its route's last mesh stage, the one that gives the engine's mesh
    report, holding that report — ``report``, each group with its regions and its elements, none by
    default, or a text laid as it is — laid before the solve's run records it; the observe stage's run
    its observables (`observed`, given ``values``). Returns the observe stage's run."""
    named = catalogue.artifacts(ctx())["mesh/report"].file
    laid = report if isinstance(report, str) else json.dumps(documents.make(
        documents.REPORT, groups={g: {"regions": regions, "elements": elements}
                                  for g, (regions, elements) in (report or {}).items()}))
    for folder in stage_folders(job):
        outputs = runs.request_of(ctx(), folder).outputs
        made = kit.finished_run(folder, given={named: laid} if named in outputs else None)
    (file,) = [o for o in runs.request_of(ctx(), folder).outputs if o.endswith(store.SUFFIX)]
    observed(made / file, **values)
    return made


def observe_states(engine: str) -> dict[str, str]:
    """Each case's observe stage's state in ``engine``, as `study flow --engine` gives it, by the address
    of its case's box (web.md § 7.6)."""
    flowed = run("study.flow", project="laplace_square", study=STUDY, engine=engine)
    nodes = {n.address: n for n in flowed.graph.nodes}
    return {b.address: next(nodes[a].state for a in b.members if a in nodes and nodes[a].kind == "observe")
            for b in flowed.graph.boxes if b.kind == "case"}


@pytest.mark.parametrize("ngsolve", ["prepped", "never prepped"])
def test_result_compare_pairs_each_case_with_itself_by_its_id_and_names_one_an_engine_lacks(laplace, here, ngsolve):
    """Fails if `result compare` pairs two engines' solves otherwise than each case with itself by its
    ID — a case one engine has not solved, or never prepped, compared, dropped or refused rather than
    named with its observe stage's state (models.md § 10.1)."""
    elmer = jobs_of(prepped())
    kit.finished_run(stage_folders(elmer["geometry"])[0])
    for size, amplitude in (("0.1", 1), ("0.05", 2), ("0.025", 3)):
        finished_case(elmer[f"size-{size}m-elmer"], amplitude=amplitude)
    ids = [c.id for c in run("case.list", project="laplace_square").studies[0].written]
    if ngsolve == "prepped":
        theirs = jobs_of(prepped(engine="ngsolve"))
        for size, amplitude in (("0.1", 10), ("0.025", 30)):
            finished_case(theirs[f"size-{size}m-ngsolve"], amplitude=amplitude, engine="ngsolve")
    compared = run("result.compare", project="laplace_square", study=STUDY, engine=["elmer", "ngsolve"])
    if ngsolve == "prepped":
        rows = [v for v in compared.values if v.observable == "amplitude"]
        assert [(v.case, v.a, v.b) for v in rows] == [(ids[0], [1.0, 0.0], [10.0, 0.0]),
                                                     (ids[2], [3.0, 0.0], [30.0, 0.0])]
        observe = stage_folders(theirs["size-0.05m-ngsolve"])[-1]
        assert [(n.case, n.engine, n.state) for n in compared.named] == [(ids[1], "ngsolve", state_of(observe))]
    else:
        states = observe_states("ngsolve")
        assert not compared.values
        assert [(n.case, n.engine) for n in compared.named] == [(i, "ngsolve") for i in ids]
        assert all(n.state == next(s for box, s in states.items() if n.case in box) for n in compared.named)


def test_result_compare_holds_each_value_in_both_engines_their_difference_and_its_relative_size(laplace, here):
    """Fails if a compared value is held otherwise than as A's and B's numbers in the unit models.md § 3
    shows it in, A − B with A the first `--engine`, and |A − B| / max(|A|, |B|), a complex value's by
    its modulus, a count whole (models.md § 11.1) — or, where A and B are both 0, its relative size
    otherwise than 0 (models.md § 11.1: "Where A and B are both 0, the relative size is 0"); or if A − B
    is taken from two values rounded first, rather than from the two stored numbers exactly and
    converted once (models.md § 11.1)."""
    kit.rewrite(laplace / "studies" / f"{STUDY}.toml", 'display = ["m", "V", "V/m"]', 'display = ["m", "mV", "V/m"]')
    elmer = jobs_of(prepped())
    kit.finished_run(stage_folders(elmer["geometry"])[0])
    finished_case(elmer["size-0.1m-elmer"], amplitude=3, count=3,
                  reals={"centre": 0.25, "nothing": 0.0, "tenths": 0.0001})
    finished_case(jobs_of(prepped(engine="ngsolve"))["size-0.1m-ngsolve"], engine="ngsolve", amplitude=complex(3, 4),
                  count=4, reals={"centre": 0.5, "nothing": 0.0, "tenths": 0.0003})
    compared = run("result.compare", project="laplace_square", study=STUDY, engine=["ngsolve", "elmer"])
    held = {v.observable: (v.a, v.b, v.difference, v.relative, v.unit) for v in compared.values}
    assert held["centre"] == (500, 250, 250, 0.5, "mV")
    assert held["amplitude"] == ([3000, 4000], [3000, 0], [0, 4000], 0.8, "mV")
    assert held["count"] == (4, 3, 1, 0.25, "1") and all(type(n) is int for n in held["count"][:3])
    assert held["nothing"] == (0, 0, 0, 0, "mV")
    assert held["tenths"][:3] == (0.3, 0.1, 0.2) and held["tenths"][4] == "mV"


@pytest.mark.parametrize("x", ["same", "different"])
def test_result_compare_holds_an_array_point_by_point_where_both_engines_hold_its_coordinates(laplace, here, x):
    """Fails if an array is compared otherwise than value by value where both engines hold the same
    coordinates, or is compared at all where its coordinates differ, rather than named; or if, for
    every case, it holds a point beside its largest difference and the point it lies at, or its case
    has no next step comparing it alone, naming both engines and the machine; or if, for one case, it
    is held otherwise than whole — every point, its coordinates as `result show` holds them, then A, B
    and A − B (models.md § 11.1: "For one case, every compared array is kept whole"; "For every case,
    each array is one row holding its largest difference and its point, and no other point; each case
    holding an array compared has a next step that compares that case alone, naming both engines and
    the machine"); or if A − B is taken from two values rounded first, rather than from the two stored
    numbers exactly and converted once (models.md § 11.1)."""
    elmer = jobs_of(prepped())
    kit.finished_run(stage_folders(elmer["geometry"])[0])
    finished_case(elmer["size-0.1m-elmer"], profile=((0.3, 2.0), (3.0, 4.0)))
    finished_case(jobs_of(prepped(engine="ngsolve"))["size-0.1m-ngsolve"], engine="ngsolve",
                  profile=((0.1, 3.5), (3.0, 3.0)), x=(0.0, 1.5e-08) if x == "same" else (0.0, 2e-08))
    compared = run("result.compare", project="laplace_square", study=STUDY, engine=["elmer", "ngsolve"])
    (profile,) = [v for v in compared.values if v.observable == "profile"]
    if x == "same":
        (shown,) = run("result.show", project="laplace_square", study=STUDY, engine="elmer",
                       case=profile.case).arrays
        assert (profile.points, profile.largest.difference, profile.largest.coordinates) == (
            [], -1.5, shown.points[1].coordinates)
        assert [(a.call.operation, a.call.request["engine"], a.call.request["machine"])
                for a in compared.next if a.call.request.get("case") == profile.case] == [
            ("result.compare", ["elmer", "ngsolve"], "local")]
        (whole,) = [v for v in run("result.compare", project="laplace_square", study=STUDY,
                                   engine=["elmer", "ngsolve"], case=profile.case).values if v.observable == "profile"]
        assert [p.coordinates for p in whole.points] == [p.coordinates for p in shown.points]
        assert [(p.a, p.b, p.difference) for p in whole.points] == [(0.3, 0.1, 0.2), (2, 3.5, -1.5), (3, 3, 0),
                                                                    (4, 3, 1)]
        assert (whole.largest.difference, whole.largest.coordinates) == (-1.5, shown.points[1].coordinates)
    else:
        assert (profile.differs, profile.points, profile.largest) == (True, [], None)
        assert all(v.difference is not None for v in compared.values if v.observable in ("amplitude", "count"))


@pytest.mark.parametrize("theirs", ["reads", "does not read"])
def test_result_compare_shows_each_sides_mesh_for_each_group_the_parts_script_reads(laplace, here, theirs):
    """Fails if a side's mesh is shown otherwise than, for each group the part's script reads, its
    elements as its own engine's mesh report holds them; or, where that report does not read, otherwise
    than no mesh and the finding `unreadable` on that side's row alone — an empty mesh said as nothing
    (models.md § 11.1: "that side's mesh is none and its row holds the finding that says why,
    `unreadable` (§ 13), never an empty mesh"; § 10.1: "A reader never substitutes zero or an empty
    array for missing output")."""
    kit.rewrite(laplace / "observables" / "midpoint_potential" / "observe.py", "    centre = defs.side / 2",
                "    centre = defs.side / 2 + 0 * len(defs.engine.groups.right.regions)")
    elmer = jobs_of(prepped())
    kit.finished_run(stage_folders(elmer["geometry"])[0])
    finished_case(elmer["size-0.1m-elmer"], report={"right": ([2], 10), "left": ([1], 10)})
    finished_case(jobs_of(prepped(engine="ngsolve"))["size-0.1m-ngsolve"], engine="ngsolve",
                  report={"right": (["right"], 12), "left": (["left"], 12)} if theirs == "reads" else '{"groups": ')
    compared = run("result.compare", project="laplace_square", study=STUDY, engine=["elmer", "ngsolve"])
    assert [(s.engine, s.mesh, s.finding and s.finding.code) for s in compared.solves] == [
        ("elmer", {"right": 10}, None),
        ("ngsolve", *(({"right": 12}, None) if theirs == "reads" else ({}, "unreadable")))]


@pytest.mark.parametrize("prefix", ["installed", "no manifest", "no lock", "not JSON"])
def test_a_run_records_the_install_it_entered_as_the_envs_model_reads_it_and_never_stops_on_it(laplace, here, prefix):
    """Fails if a run's `started.json` holds another install of its environment than the envs
    domain's model reads from that environment's manifest — its install fingerprint, lock SHA-256 and
    version where it reads one, none with why where there is none or it does not read — or the run stops
    on it rather than running its command (jobs.md § 4, block 8; § 4.1; framework.md § 5). The prefix
    of `gmsh`, the geometry's environment: as an install leaves it; the stand-in one, with no manifest;
    a manifest lacking its lock's SHA-256; a manifest that is no JSON."""
    geometry_does(laplace, "import sys\nsys.exit(3)\n")
    jobs = jobs_of(prepped())
    manifest = envs_layout.manifest_file(kit.made("gmsh"))
    if prefix == "installed":
        kit.installed("gmsh", fingerprint="a" * 64)
    elif prefix == "no lock":
        held = Manifest(install_fingerprint="a" * 64, lock_sha256="0" * 64, manager_kind="conda", manager_version="0",
                        version="0", time="t").model_dump()
        del held["lock_sha256"]
        persist.write_json(manifest, held)
    elif prefix == "not JSON":
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text('{"install_fingerprint": ')
    bash_job(jobs["geometry"])
    ran = newest(stage_folders(jobs["geometry"])[0])
    ended = schema.read_record(ran / files().name("ended"), runs.RunEnded).value
    assert (ended.status, ended.reason) == (3, None)
    install = schema.read_record(ran / files().name("started"), runs.RunStarted).value.install
    expected = schema.read_record(manifest, Manifest).value
    held = (install.install_fingerprint, install.lock_sha256, install.version)
    if expected is not None:
        assert held == (expected.install_fingerprint, expected.lock_sha256, expected.version)
    else:
        assert held == (None, None, None) and install.why is not None


def test_case_show_gives_a_stages_install_from_its_newest_runs_own_record(laplace, here):
    """Fails if `case show` gives a stage's install otherwise than its newest run's start record holds
    it — the environment's install made since, or an older run's (workflow.md § 7, `case show`;
    jobs.md § 5.1)."""
    geometry_does(laplace, "import sys\nsys.exit(3)\n")
    jobs = jobs_of(prepped())
    stage = stage_folders(jobs["geometry"])[0]
    for fingerprint in ("a", "b"):
        kit.installed("gmsh", fingerprint=fingerprint * 64)
        bash_job(jobs["geometry"])
    kit.installed("gmsh", fingerprint="c" * 64)
    second = newest(stage)
    assert second.name == files().run_name(2)
    case = run("case.list", project="laplace_square").studies[0].written[0].id
    shown = run("case.show", project="laplace_square", case=case)
    (geometry,) = [s for s in shown.stages if s.stage.split()[0] == "geometry"]
    held = schema.read_record(second / files().name("started"), runs.RunStarted).value.install
    assert geometry.install == held and geometry.install.install_fingerprint == "b" * 64


def test_a_prepared_file_changed_since_prep_refuses_the_run(laplace, here):
    """Fails if a run starts whose stage folder's input changed since prep, rather than stopping
    before its command, `prepared-changed`, naming the file (jobs.md § 4.1: "A file changed since prep
    refuses the run, `prepared-changed`, naming the file: prep again")."""
    jobs = jobs_of(prepped())
    geometry = stage_folders(jobs["geometry"])[0]
    (geometry / "geometry.py").chmod(0o644)
    (geometry / "geometry.py").write_text("# changed\n")
    with kit.inside_folder(geometry):
        subprocess.run(["bash", files().name("script")], capture_output=True, text=True)
    reason = schema.read_record(newest(geometry) / files().name("ended"), runs.RunEnded).value.reason
    from femkit.core.sentence import Piece
    assert (reason.code, runs.held_sentence(reason.sentence).values["file"]) == \
        ("prepared-changed", (Piece("geometry.py", True),))


def test_from_a_run_not_finished_is_read_as_named_with_a_warning(laplace, here):
    """Fails if `--from` naming a run of a stage the job takes from, not finished — an older one than
    its newest, which finished — is not taken as named with a warning, its `shared.json` saying
    `--from` named it (jobs.md § 2: "Any run of it may be named, finished or not. One not finished is a
    warning, naming its state")."""
    jobs = jobs_of(prepped())
    geometry = stage_folders(jobs["geometry"])[0]
    made = kit.failed_run(geometry)                         # run-001, it failed
    kit.finished_run(geometry)                              # run-002, the newest, finished
    case = jobs["size-0.1m-elmer"]
    launched_ = apply("job.launch", job=str(case), run=str(made), foreground=True)
    assert [i.code for i in launched_.plan.issues] == ["from-unfinished"]
    mesh = stage_folders(case)[0]
    shared = schema.read_record(newest(mesh) / files().record("shared"), document("shared")).value
    assert [s.named for s in shared.shares] == [True]


# ------------------------------------------------------------------ launch (jobs.md § 5)

@pytest.mark.parametrize("case, refusal", [
    ("no-request", (UsageError, "no-request")),
    ("in-job", (Refused, "in-job")),
    ("not-allowed", (Refused, "not-allowed")),
    ("waiting", (Refused, "waiting")),
    ("held-back", (Refused, "held-back")),
    ("not-this-machine", (Refused, "not-this-machine")),
    ("wall", (UsageError, None)),
    ("from-not-taken", (UsageError, "from-not-taken")),
])
def test_launch_refuses_what_its_table_names_and_opens_no_run(laplace, here, case, refusal):
    """Fails if a launch opens a run where § 5's table refuses it, each in its own words: no job
    folder there — a stage's folder among them; a job going; one every stage of which finished; one
    whose first open stage waits on another job's; one whose every stage not finished is held back or
    blocked — prepped in NGSolve, its solve held back, every stage before it finished; another
    machine's; a wall in a scheduler's two-part spelling; `--from` naming no run of a stage the job
    takes from (jobs.md § 5's table; § 5.5: "otherwise: every stage that keeps row 4 from holding is
    held back or blocked", "refused in its words: `held-back`")."""
    if case == "held-back":
        kit.iterative(laplace)
    engine = "ngsolve" if case == "held-back" else ENGINE
    jobs = jobs_of(prepped(engine=engine))
    geometry, case_job = jobs["geometry"], jobs[f"size-0.1m-{engine}"]
    target, more = geometry, {}
    if case == "no-request":
        target = stage_folders(geometry)[0]
    elif case == "in-job":
        kit.job_going(geometry)
    elif case == "not-allowed":
        kit.finished_run(stage_folders(geometry)[0])
    elif case == "waiting":
        target = case_job
    elif case == "held-back":                            # every stage before its held-back solve finished
        ordered = stage_folders(case_job)
        for folder in (*stage_folders(geometry), *ordered[:[f.parent.name for f in ordered].index("solve")]):
            kit.finished_run(folder)
        target = case_job
    elif case == "not-this-machine":
        kit.rewrite(geometry / files().name("machine"), f'identity = "{dirs.host()}"',
                    'identity = "workstation-b"')
    elif case == "wall":
        more = {"wall": "04:30"}
    elif case == "from-not-taken":                       # the geometry job takes from no stage
        more = {"run": str(kit.finished_run(stage_folders(jobs["size-0.05m-elmer"])[0]))}
    held = {f: len(runs.runs(ctx(), f)) for f in stage_folders(geometry) + stage_folders(case_job)}
    if refusal[1] is None:
        with pytest.raises(refusal[0]):
            apply("job.launch", job=str(target), **more)
    else:
        with refused(*refusal):
            apply("job.launch", job=str(target), **more)
    assert {f: len(runs.runs(ctx(), f)) for f in held} == held


def test_a_stage_not_run_offers_what_its_job_offers_never_a_launch_its_job_refuses(laplace, here):
    """Fails if a stage prepared and not run, in a case's job whose mesh waits on the geometry,
    offers its own job's launch — which that job refuses, `waiting` — rather than what the job's own
    state allows, the geometry job's launch; or, once the geometry finished, anything but its job's
    launch (jobs.md § 5.5, row 6: "its job's: what the job's own state allows (`job.toml`), so a
    stage never offers a launch its job refuses")."""
    jobs = jobs_of(prepped())
    case = jobs["size-0.1m-elmer"]

    def offered(folder: Path) -> list[tuple[str, dict]]:
        return [(a.call.operation, a.call.request) for a in run("job.status", dir=str(folder)).next if a.call]

    not_run = [s for s in stage_folders(case) if state_of(s) == "not_run"]
    assert {s.parent.name for s in not_run} >= {"read", "observe"}   # its mesh, conversion and solve wait
    with refused(Refused, "waiting"):
        apply("job.launch", job=str(case))
    assert [(op, Path(r["job"]).name) for op, r in offered(case)] == [("job.launch", "geometry")]
    assert all(offered(s) == offered(case) for s in not_run)
    kit.finished_run(stage_folders(jobs["geometry"])[0])
    assert [(op, Path(r["job"]).name) for op, r in offered(case)] == [("job.launch", case.name)]
    assert all(offered(s) == offered(case) for s in not_run)


def test_a_wall_restated_at_launch_is_its_runs_wall_alone(laplace, here):
    """Fails if `--wall` reaches the runs otherwise than as `FEMKIT_WALL_S` in `job.sh`'s environment,
    each run telling it in its start record, or changes the job's request; or the job's own start record
    holds other than the wall it runs under — the one the launch restated, else its request's (jobs.md
    § 5: "It reaches the runs as `FEMKIT_WALL_S`, set by the launch in `job.sh`'s environment"; § 4.2:
    its start record holds "the wall it runs under, in seconds")."""
    jobs = jobs_of(prepped())
    geometry = jobs["geometry"]
    written = (geometry / files().name("request")).read_bytes()
    out = apply("job.launch", job=str(geometry), wall="01:00:00", foreground=True)
    assert out.status == "done"
    started = schema.read_record(newest(stage_folders(geometry)[0]) / files().name("started"), runs.RunStarted).value
    assert started.wall == "3600"
    assert (geometry / files().name("request")).read_bytes() == written
    assert bash_job(geometry).returncode == 1
    told = schema.read_record(newest(stage_folders(geometry)[0]) / files().name("started"), runs.RunStarted).value
    assert told.wall == "300"
    starts = [schema.read_record(geometry / files().numbered("start", n), runs.RunStarted).value for n in (1, 2)]
    assert [s.wall for s in starts] == ["3600", "300"]


def test_a_launch_waited_on_exits_by_how_its_stages_ended_and_removes_its_address(laplace, here):
    """Fails if a launch waited on reports other than each stage as its job ended, is ok where a stage
    did not finish, or leaves its address behind (jobs.md § 5: "It exits 1 when any did not")."""
    jobs = jobs_of(prepped())
    out = apply("job.launch", job=str(jobs["geometry"]), foreground=True)
    assert out.status == "done" and out.closed and not out.finished and not out.ok()
    assert [s.state for s in out.stages] == ["failed"]
    assert addresses.listing() == []


def test_a_background_launch_leaves_an_address_job_list_shows_once_it_ended(laplace, here):
    """Fails if a launch in the background leaves no address, `job list` does not show the job with
    its stages' states, offering its cancel while it goes, or keeps an ended job's address once shown
    (jobs.md § 5.4)."""
    jobs = jobs_of(prepped())
    geometry = jobs["geometry"]
    (stage_folders(geometry)[0] / "hold").touch()
    out = apply("job.launch", job=str(geometry))
    assert out.how == "background" and any(a.call.operation == "job.cancel" for a in out.next if a.call)
    listed = run("job.list").jobs
    assert [Path(j.folder) for j in listed] == [geometry] and listed[0].going == "running"
    assert any(a.call is not None and a.call.operation == "job.cancel" for a in listed[0].next)
    assert wait_until(lambda: (stage_folders(geometry)[0] / "held.pid").exists(), 60)   # its first stage runs
    (stage_folders(geometry)[0] / "hold").unlink()
    assert wait_until(lambda: run("job.status", dir=str(geometry)).state != "running", 60)
    ended = run("job.list").jobs
    assert ended[0].going.startswith("ended") and run("job.list").jobs == []


def test_job_cancel_stops_a_job_once_and_its_run_reads_failed_cancelled(laplace, here):
    """Fails if, while a sweep's geometry job started by `bash job.sh` goes, held at its first stage,
    the job reads otherwise than `running` and its other stages `in_job`; or `job cancel` of its folder
    does not stop it — `job.sh` exiting 143 — writing `cancel.json` into the run going, which then reads
    `failed`, *cancelled*, and the stages it never reached `not_run` (jobs.md §§ 4.2, 5.4, 5.5)."""
    sweep(laplace)
    jobs = jobs_of(prepped())
    geometry = jobs["geometry"]
    first, *rest = stage_folders(geometry)
    (first / "hold").touch()
    job = subprocess.Popen(["bash", files().name("job_script")], cwd=geometry, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        assert wait_until(lambda: (first / "held.pid").exists(), 60)
        status = run("job.status", dir=str(geometry))
        assert status.state == "running"
        assert [s.state for s in status.stages] == ["running", "in_job", "in_job"]
        cancelled = apply("job.cancel", job=str(geometry))
        assert cancelled.stopped
        assert job.wait(timeout=60) == 143
    finally:
        if job.poll() is None:
            job.kill()
    made = newest(first)
    assert (made / files().name("cancel")).is_file()
    assert wait_until(lambda: seen(made).state.value == "failed")
    assert seen(made).facts["cancel"].there                      # cancelled, as its records say
    assert [state_of(s) for s in rest] == ["not_run", "not_run"]


def test_a_killed_run_reads_failed_its_word_written_once_and_read_the_same_from_a_copy(laplace, here, tmp_path):
    """Fails if a run killed with no handler to answer reads anything but `failed`, the job's word is
    not written into it once — asked of the address its start record holds, by whichever reader asks
    first — or a copy of its folder read elsewhere reads otherwise or writes it again (jobs.md §§ 4,
    5.1, 5.2)."""
    jobs = jobs_of(prepped())
    geometry = jobs["geometry"]
    stage = stage_folders(geometry)[0]
    (stage / "hold").touch()
    job = subprocess.Popen(["bash", files().name("job_script")], cwd=geometry, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, start_new_session=True)
    assert wait_until(lambda: (stage / "held.pid").exists(), 60)
    made = newest(stage)
    started = schema.read_record(made / files().name("started"), runs.RunStarted).value
    os.killpg(job.pid, signal.SIGKILL)
    job.wait()
    assert wait_until(lambda: not started.address().identity().alive())
    first = seen(made)
    assert first.state.value == "failed"
    gone = made / files().name("gone")
    when = gone.stat().st_mtime_ns
    assert seen(made).state.value == "failed" and gone.stat().st_mtime_ns == when
    copy = tmp_path / "copied" / stage.name
    shutil.copytree(stage, copy, symlinks=True)
    assert seen(copy / made.name).state.value == "failed"
    assert (copy / made.name / files().name("gone")).read_bytes() == gone.read_bytes()


def elsewhere(start: Path) -> None:
    """A job's start record as one written on another host that shares this home, `node-a`, would
    be: its host that one."""
    kit.rewrite(start, f'"host": "{dirs.host()}"', '"host": "node-a"')


@pytest.mark.parametrize("ended", ["on its own", "by a signal", "killed outright", "started again after it ended"])
def test_a_job_whose_newest_start_ended_reads_so_from_another_host_and_holds_nothing(laplace, here, ended):
    """Fails if a job whose newest start has its end record (written by `job.sh` on its own end or a
    stop signal), or its word (written by a read on its own host for a start killed outright), reads
    `running` or holds its project read from another host; or a later start, with no end of its own,
    reads ended by an earlier start's (jobs.md § 5.1, rule 1; § 4.2)."""
    geometry = jobs_of(prepped())["geometry"]
    start = geometry / files().numbered("start", 1)
    if ended in ("on its own", "started again after it ended"):
        assert bash_job(geometry).returncode == 1                  # the stand-in gmsh fails it
    else:
        stage = stage_folders(geometry)[0]
        (stage / "hold").touch()
        job = subprocess.Popen(["bash", files().name("job_script")], cwd=geometry, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            assert wait_until(lambda: (stage / "held.pid").exists(), 60)
            if ended == "by a signal":                             # `job cancel` on its host, or a scheduler at its wall
                os.killpg(job.pid, signal.SIGTERM)
                assert job.wait(timeout=60) == 143
            else:
                started = schema.read_record(start, runs.RunStarted).value
                os.killpg(job.pid, signal.SIGKILL)
                job.wait()
                assert wait_until(lambda: not started.address().identity().alive())
                run("job.status", dir=str(geometry))               # read on its own host: its word written
        finally:
            if job.poll() is None:
                job.kill()
    if ended == "started again after it ended":
        kit.job_going(geometry, host="node-a")
    else:
        elsewhere(start)
    assert (run("job.status", dir=str(geometry)).state,
            next(p.state for p in run("project.list").projects if p.name == "laplace_square")) == \
        (("running", "in_job") if ended == "started again after it ended" else ("failed", "free"))


def test_job_list_shows_a_job_launched_on_another_host_once_its_start_has_its_end_and_removes_its_address(
        laplace, here):
    """Fails if `job list` keeps, as one to ask on its host, the address of a job launched on another
    host whose start has its end record, rather than showing it once and removing it (jobs.md
    § 5.4)."""
    geometry = jobs_of(prepped())["geometry"]
    bash_job(geometry)
    start = geometry / files().numbered("start", 1)
    elsewhere(start)
    named = schema.read_record(start, runs.RunStarted).value.address()
    addresses.write(addresses.JobAddress(id=named.id, how="background", host=named.host, job=named,
                                         folder=str(geometry), time="2026-01-01T00:00:00+00:00"))
    assert ([j.folder for j in run("job.list").jobs], run("job.list").jobs) == ([str(geometry)], [])


def test_job_status_of_a_job_started_on_another_host_names_that_host(laplace, here):
    """Fails if `job status` of a job started on another host that shares this home, its start with no
    end record, says the job may run there without naming that host, as the manual words it, *on
    HOST: ask there* (jobs.md § 5.1, rule 4: "said *on HOST: ask there*"; manual chapter 7)."""
    geometry = jobs_of(prepped())["geometry"]
    kit.job_going(geometry, host="node-a")
    status = run("job.status", dir=str(geometry))
    assert status.state == "running" and "node-a" in status.describe


@pytest.mark.parametrize("wall", ["passed", "not passed", "none"])
def test_a_job_started_on_another_host_holds_its_project_until_its_wall_has_passed(laplace, here, wall):
    """Fails if a job started on another host, its newest start with no end record and no cut-off
    record, reads other than `running`, holding its project, while its start plus its wall has not
    passed, or while it has no wall; or reads `running`, or holds its project, once that moment has
    passed; or a record is written of it from here; or a read saying it may go does not rest on the
    moment its wall passes, so an answer the page holds would never be read again (jobs.md § 5.1, rule
    4: "may go until its start plus the wall its start record holds has passed"; "Nothing is written
    of it"; "A start with no wall may go"; api.md § 2.4; the person, 2026-12-14: "go with (a)")."""
    geometry = jobs_of(prepped())["geometry"]
    hour = timedelta(hours=1)
    start = kit.job_going(geometry, host="node-a", wall=None if wall == "none" else 3600,
                          ago=hour / 2 if wall == "not passed" else 2 * hour)
    before = sorted(os.listdir(geometry))
    with reading.recorded() as rests:
        status = run("job.status", dir=str(geometry))
    held = next(p.state for p in run("project.list").projects if p.name == "laplace_square")
    if wall == "passed":
        assert (status.state != "running", held) == (True, "free")
    else:
        assert (status.state, held) == ("running", "in_job")
    assert sorted(os.listdir(geometry)) == before
    began = datetime.fromisoformat(schema.read_record(start, runs.RunStarted).value.time)
    assert (began + hour in rests.moments) == (wall == "not passed")


@pytest.mark.parametrize("ended", ["cut off", "past its wall", "not yet"])
def test_a_run_read_from_another_host_is_over_once_the_start_of_its_job_has_ended(laplace, here, ended):
    """Fails if a run killed outright with its job, read from another host — no `ended.json`, no word of
    its own, no monitor's closing record — does not name the start of its job it ran in; reads other
    than `failed`, by that start ended as it ended — its cut-off record, or its wall passed — once it
    has, or its job then reads other than `failed`; or reads other than `running`, its job too,
    while that start may still go; or reads as going once it reads over, so a view holding it would
    keep reading it again; or a record is written into it from here (jobs.md § 5.2, rule 3: "or,
    for a run started on another host, the start of its job it ran in has ended"; § 5.1, the job's
    word; § 4.2: `FEMKIT_JOB_START_NUMBER`)."""
    geometry = jobs_of(prepped())["geometry"]
    stage = stage_folders(geometry)[0]
    start = geometry / files().numbered("start", 1)
    (stage / "hold").touch()
    job = subprocess.Popen(["bash", files().name("job_script")], cwd=geometry, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        assert wait_until(lambda: (stage / "held.pid").exists(), 60)
        made = newest(stage)
        started = schema.read_record(start, runs.RunStarted).value
        os.killpg(job.pid, signal.SIGKILL)
        job.wait()
        assert wait_until(lambda: not started.address().identity().alive())
    finally:
        if job.poll() is None:
            job.kill()
    told = made / files().name("started")
    assert schema.read_record(told, runs.RunStarted).value.job_start == 1
    if ended == "cut off":
        runs.job_going(ctx(), geometry)        # its own host asks the job alone: its cut-off record, the run unasked
    elsewhere(start)
    elsewhere(told)
    if ended == "past its wall":
        held = schema.read_record(start, runs.RunStarted).value
        persist.write_json(start, held.model_copy(update={
            "time": clock.stamp(datetime.now(timezone.utc) - timedelta(hours=2)), "wall": "3600",
        }).model_dump(mode="json", exclude_none=True, exclude_defaults=True))
    before = sorted(os.listdir(made))
    read = seen(made)
    status = run("job.status", dir=str(geometry))
    over = {"cut off": runs.StartEnd.RECORD, "past its wall": runs.StartEnd.WALL}
    if ended == "not yet":
        assert (read.state.value, status.state, read.facts.going, read.facts.job_ended) == \
            ("running", "running", True, None)
    else:
        assert (read.state.value, status.state, read.facts.job_ended, read.facts.going) == \
            ("failed", "failed", over[ended], False)
    assert sorted(os.listdir(made)) == before


def test_job_cancel_of_a_job_ended_with_its_stage_left_out_waiting_is_refused_not_allowed(laplace, here):
    """Fails if `job cancel` of a job that has ended, its first stage left out waiting on the geometry
    job's, is refused in the words and the code a launch of it is refused by, `waiting`, rather than
    `not-allowed` in its state's words (jobs.md § 5.4: "a job whose state does not offer `job cancel`
    … `Refused` · `not-allowed`, in its state's words"; core.md § 7)."""
    case = jobs_of(prepped())["size-0.1m-elmer"]
    assert bash_job(case).returncode == 1                       # each stage left out: the geometry has not run
    assert (case / files().numbered("end", 1)).is_file() and run("job.status", dir=str(case)).state == "waiting"
    with refused(Refused, "not-allowed"):
        apply("job.cancel", job=str(case))


def test_a_job_launched_whose_start_record_is_not_written_yet_goes_by_its_address(laplace, here, sleeper):
    """Fails if a job `job launch` started, its address written and its start record not yet — the
    moment after its launch — reads as no job going: `job status` other than `running`, its stage other
    than `in_job`, or prep writing it again rather than leaving it (jobs.md § 5.1, rule 2: "A job `job
    launch` started, before its start record is written, is going by the address the launch wrote";
    §§ 1.2, 5.5)."""
    geometry = jobs_of(prepped())["geometry"]
    named = runs.RunJob.of(dirs.host(), sleeper.identity)
    addresses.write(addresses.JobAddress(id=named.id, how="background", host=named.host, job=named,
                                         folder=str(geometry), time="2026-01-01T00:00:00+00:00"))
    status = run("job.status", dir=str(geometry))
    assert (status.state, [s.state for s in status.stages]) == ("running", ["in_job"])
    assert [j.written for j in prepped().jobs if Path(j.job) == geometry] == ["a job going: left as it is"]


def test_an_outcomes_next_steps_are_what_its_operation_filled_from_its_subject(laplace, here):
    """Fails if a launch's or a cancel's next steps are not those `job status` of the job gives — its
    state table's — besides the launch's own following steps (api.md § 2.3: "Next steps come from the
    subject's table"; jobs.md §§ 5, 5.4)."""
    jobs = jobs_of(prepped())
    geometry = jobs["geometry"]
    out = apply("job.launch", job=str(geometry), foreground=True)
    status = run("job.status", dir=str(geometry))
    assert [a.command for a in status.next] == [a.command for a in out.next if a.command in
                                                {s.command for s in status.next}]
    assert {a.command for a in status.next} <= {a.command for a in out.next}


# ------------------------------------------------------------------ states (jobs.md §§ 5.2, 5.5, 5.6)

@pytest.mark.parametrize("case, expected", [
    ("ended 0", "finished"),                             # rule 1
    ("ended 0, check, passed", "failed"),                # rule 2: a check passed, and no outputs.json
    ("ended 0, check, passed, outputs", "finished"),     # rule 1: outputs.json records exactly the request's
    ("ended 0, check, passed, outputs, another file", "failed"),   # rule 2: another file recorded
    ("ended 0, check, passed, outputs, one of two", "failed"),     # rule 2: one of two outputs recorded
    ("ended 0, check, passed, a folder of one", "finished"),       # rule 1: a folder, by a file under it
    ("ended 0, check, passed, a folder of none", "failed"),        # rule 2: a folder, by no file under it
    ("ended 2", "failed"),                               # rule 2
    ("ended 0, check", "failed"),                        # rule 2: the check stopped before its verdict
    ("ended 0, check, not passed", "failed"),            # rule 2
    ("gone, started", "failed"),                         # rule 3
    ("closed, started, alive", "failed"),                # rule 4
    ("wall passed, started, alive", "failed"),           # rule 5
    ("started, alive", "running"),                       # rule 6
    ("started, dead", "failed"),                         # rule 3: its word asked, written once
    ("started, elsewhere", "running"),                   # rule 6: another host's is not asked
    ("", "running"),                                     # rule 6: otherwise
    ("ended 0, gone, closed", "finished"),               # rule 1 before rules 3 and 4
])
def test_each_observation_rule_gives_its_state_in_order(case, expected, tmp_path, sleeper):
    """Fails if a run's state is not the first of the rules that holds — each rule seen, from its
    records alone and the job's word, asked only of a run started on this host, of the address its
    start record holds; a check that held, `outputs.json` recording exactly the outputs its request
    lists — a folder by the files under it, one at least — finishing the run, and nothing else; or if
    the one reader of "finished", run from femkit's zip as the run script's last block runs it,
    answers otherwise than that rule: `finished.json` in the run exactly where its state is
    `finished` (jobs.md § 5.2; "A basic test holds the reader's answers to `run.toml`'s rule 1 over the
    same fixtures"; § 4, block 13)."""
    from femkit.jobs import script
    made = tmp_path / "calc" / files().run_name(1)
    made.mkdir(parents=True)
    words = case.split(", ") if case else []
    now = "2026-01-01T00:00:00+00:00"
    listed = (["out.txt", "other.txt"] if "one of two" in words else ["out.txt"] if "outputs" in words else
              ["mesh"] if any(w.startswith("a folder") for w in words) else [])
    persist.write_toml(made / files().name("request"), {
        "name": "x", "environment": "elmer", "command": ["ElmerSolver"], "resources": RESOURCES,
        **({"check": ["{python}", "check.py"]} if "check" in words else {}),
        **({"outputs": listed} if listed else {})})
    if "started" in words:
        held = sleeper.identity if "alive" in words or "elsewhere" in words else process.Identity(1, 1, "gone")
        runs.write(made / files().name("started"), runs.RunStarted(
            time=now, host="another-host" if "elsewhere" in words else dirs.host(), pid=held.pid,
            start=held.start, boot=held.boot, wall="1" if "wall passed" in words else None))
        os.utime(made / files().name("started"), (0, 0))
    for word in words:
        if word.startswith("ended"):
            runs.write(made / files().name("ended"), runs.RunEnded.model_validate(
                {"schema": documents.schema(documents.ENDED), "status": int(word.split()[1]), "time": now,
                 "reason": None}))
    if "passed" in words or "not passed" in words:
        runs.write(made / files().name("checked"), document("checked").model_validate(
            {"schema": documents.schema("checked"), "passed": "not passed" not in words, "reason": None, "warnings": []}))
    recorded = {}
    if "outputs" in words:
        for name in ("out.txt", *(["extra.txt"] if "another file" in words else [])):
            (made / name).write_text("made\n")
            recorded[name] = persist.sha256(made / name)
    if "a folder of one" in words:
        (made / "mesh").mkdir()
        (made / "mesh" / "mesh.header").write_text("made\n")
        recorded["mesh/mesh.header"] = persist.sha256(made / "mesh" / "mesh.header")
    if recorded or "a folder of none" in words:
        runs.write(made / files().name("outputs"), document("outputs").model_validate(
            {"schema": documents.schema("outputs"), "files": recorded}))
    if "gone" in words:
        runs.write(made / files().name("gone"), runs.Gone(time=now, where="h", found="its process ended"))
    if "closed" in words:
        (made / files().name("monitor_log")).write_text("[t] [MONITOR] job ended (stopped by SIGTERM)\n")
        os.utime(made / files().name("monitor_log"), (0, 0))
    assert seen(made).state.value == expected
    if "dead" in words:
        assert (made / files().name("gone")).is_file()
    kit.staged(kit.role("finished"), made)                  # the run's copy of femkit's zip
    answered = subprocess.run([sys.executable, *script.finishing(files(), kit.role("finished"))], cwd=made,
                              capture_output=True, text=True)
    assert answered.returncode == 0, answered.stderr
    assert (made / files().record(documents.FINISHED)).is_file() == (expected == "finished")


@pytest.mark.parametrize("case, expected", [
    ("ended 0, passed, outputs", "done"),
    ("ended 0, passed", "not_done"),
    ("ended 0", "not_done"),
    ("ended 1", "failed"),
    ("ended unreadable", "failed"),
    ("started", "running"),
    ("", "not_run"),
])
def test_a_sets_word_is_set_toml_s_and_the_run_of_sets_program_says_the_same(tmp_path, case, expected):
    """Fails if a set's state, by `set.toml`'s rows over its records in a run that goes, differs from
    the word the run of sets' own program gives it, which codes those rows again for a run on its own —
    an `ended.json` that does not read among them, which stopped before its end (jobs.md § 5.6: "A
    set's state is one table, `set.toml`"; framework.md § 5)."""
    from femkit.programs.stages import sets
    folder = tmp_path / "bias-1V"
    folder.mkdir()
    words = case.split(", ") if case else []
    now = "2026-01-01T00:00:00+00:00"
    if words:
        runs.write(folder / files().name("started"), runs.RunStarted(time=now, host="h"))
    for word in words:
        if word == "ended unreadable":
            (folder / files().name("ended")).write_text("{")
        elif word.startswith("ended"):
            runs.write(folder / files().name("ended"), runs.RunEnded.model_validate(
                {"schema": documents.schema(documents.ENDED), "status": int(word.split()[1]), "time": now,
                 "reason": None}))
    if "passed" in words:
        runs.write(folder / files().name("checked"), document("checked").model_validate(
            {"schema": documents.schema("checked"), "passed": True, "reason": None, "warnings": []}))
    if "outputs" in words:
        runs.write(folder / files().name("outputs"), document("outputs").model_validate(
            {"schema": documents.schema("outputs"), "files": {}}))
    state = runs.set_word(ctx(), folder, over=False)   # its run goes, as the program's run does
    assert state.value == expected
    word, _ = sets.word(str(folder), started=files().name("started"), ended=files().name("ended"),
                        checked=files().record("checked"), outputs=files().record("outputs"),
                        before=files().record("before"))
    assert word == state.value.replace("_", " ")


# ------------------------------------------------------------------ the monitor (jobs.md § 4.3)

def test_the_monitor_says_what_the_log_gained_and_closes_when_the_watched_process_is_gone(tmp_path):
    """Fails if the monitor, run as a run script runs it, writes no `[STATUS]` when the run's log
    grew, or does not close with its closing record once the process it watches is gone
    (jobs.md § 4.3)."""
    watched = subprocess.Popen(["sleep", "1.5"])
    (tmp_path / "run.log").write_text("")
    monitor = kit.staged(kit.role("monitor"), tmp_path)                # from femkit's zip, as a run starts it
    child = subprocess.Popen([sys.executable, *monitor, "--watch-pid", str(watched.pid), "--cores", "1",
                              "--interval", "0.2", "--log", "run.log", "--writes", "monitor.log", "--util", "util.csv",
                              "--ended", "ended.json", "--checked", "checked.json"], cwd=tmp_path,
                             stderr=subprocess.PIPE, text=True)
    time.sleep(0.5)
    with open(tmp_path / "run.log", "a") as fh:
        fh.write("SCF iteration 3\n")
    watched.wait()
    assert child.wait(timeout=10) == 0, child.stderr.read()
    tags = re.findall(r"\] \[([A-Z-]+)\] (\S+)", (tmp_path / "monitor.log").read_text())
    closing = tags.index(("MONITOR", "job"))                    # its closing record, `[MONITOR] job ended`
    assert tags[:2] == [("MACHINE", tags[0][1]), ("MONITOR", "start")]
    assert "STATUS" in [tag for tag, _ in tags[2:closing]], tags  # the log grew while it watched


def test_a_stop_before_the_monitor_s_start_is_written_is_held_back_until_it_is(tmp_path):
    """Fails if a stop that reaches the monitor while it writes its start — as its log is opened,
    which is when the run script's exit trap sends it — leaves a log without `[MACHINE]` and
    `[MONITOR] start` before its closing lines (jobs.md § 4.3: a stop before them "is held back until it
    does"). The log is a named pipe here, so the monitor waits as it opens it until the test reads it;
    the stop is sent from outside, as the trap sends it, once the kernel shows the monitor holding its
    stops back: nothing depends on timing, and nothing of the monitor is replaced."""
    program = kit.staged(kit.role("monitor"), tmp_path)                # from femkit's zip, as a run starts it
    (tmp_path / "run.log").write_text("")
    os.mkfifo(tmp_path / "monitor.log")
    watched = subprocess.Popen(["sleep", "30"])
    monitor = subprocess.Popen([sys.executable, *program, "--watch-pid", str(watched.pid), "--cores", "1",
                                "--interval", "5", "--log", "run.log", "--writes", "monitor.log", "--util", "util.csv",
                                "--ended", "ended.json", "--checked", "checked.json"], cwd=tmp_path,
                               stderr=subprocess.PIPE, text=True)

    def holding_back() -> bool:
        """Whether the monitor's thread blocks SIGTERM now, as /proc says (`SigBlk`)."""
        try:
            status = Path(f"/proc/{monitor.pid}/status").read_text()
        except OSError:
            return False
        blocked = next(int(line.split()[1], 16) for line in status.splitlines() if line.startswith("SigBlk:"))
        return bool(blocked & 1 << (signal.SIGTERM - 1))

    try:
        assert wait_until(holding_back, 15), "the monitor never held its stops back"
        monitor.send_signal(signal.SIGTERM)
        with open(tmp_path / "monitor.log", encoding="utf-8") as pipe:
            held = pipe.read()
        assert monitor.wait(timeout=30) == 0, monitor.stderr.read()
    finally:
        for process_ in (monitor, watched):
            if process_.poll() is None:
                process_.kill()
                process_.wait()
    tags = re.findall(r"\] \[([A-Z-]+)\] (\S+)", held)
    assert tags[:3] == [("MACHINE", tags[0][1]), ("MONITOR", "start"), ("MONITOR", "job")], held


# ------------------------------------------------------------------ the monitor of a solve (jobs.md § 4.3)

def _solve_monitor(run: Path, engine: str, watched: int, *more: str, env: dict | None = None) -> subprocess.Popen:
    """The monitor of a solve of ``engine`` in ``run``, from femkit's zip with the engine's parser
    beside it, given the flags the run script's block 10 gives it — ``more`` after them — watching the
    process ``watched`` (jobs.md § 4, block 10)."""
    parser, f = kit.shipped("engines")[engine].parser.path, files()
    monitor = kit.staged(kit.role("monitor"), run, parser)
    flags = ["--watch-pid", str(watched), "--cores", "1", "--interval", "0.2", "--log", f.name("log"),
             "--writes", f.name("monitor_log"), "--util", f.name("util"), "--started", f.name("started"),
             "--ended", f.name("ended"), "--checked", f.record(documents.CHECKED), "--outputs",
             f.record(documents.OUTPUTS), "--before", f.record(documents.BEFORE), "--zip", monitor[0],
             "--parser", parser, "--messages", f.name("messages"), "--progress", f.record(documents.PROGRESS),
             "--reading", f.record(documents.READING)]
    return subprocess.Popen([sys.executable, *monitor, *flags, *more], cwd=run, stderr=subprocess.PIPE, text=True,
                            env={**os.environ, **(env or {})})


def _grow(file: Path, text: str) -> None:
    """``file`` grown to ``text`` by what it lacks, appended, as a run's writes grow its log and its
    messages: what it holds already is a start of ``text``."""
    held = file.read_text() if file.exists() else ""
    assert text.startswith(held), (file, len(held))
    with file.open("a") as out:
        out.write(text[len(held):])


def _progress(run: Path) -> dict | None:
    """The monitor's record in ``run``, `progress.json`, as it reads; none until it does."""
    try:
        return documents.read(str(run / files().record(documents.PROGRESS)), documents.PROGRESS)
    except documents.Malformed:
        return None


def _closed(monitor: subprocess.Popen, watched) -> None:
    """The watched process ended and the monitor seen to close by itself, as a run's end closes it."""
    watched.end()
    try:
        assert monitor.wait(timeout=30) == 0, monitor.stderr.read()
    finally:
        if monitor.poll() is None:
            monitor.kill()
            monitor.wait()


#: Each engine's measured run its parser declares a fixture of — Elmer's log, NGSolve's messages, one
#: that ends on an error — and the start of the line Elmer names its first linear solve on, after
#: that solve's iterations.
ELMER_LOG = kit.parser_fixtures("elmer") / "finished.log"
NGSOLVE_MESSAGES = kit.parser_fixtures("ngsolve") / "finished.jsonl"
NGSOLVE_FAILED = kit.parser_fixtures("ngsolve") / "failed.jsonl"
NAMED = "ComputeChange:"
#: Where each measured run is, by the solver phases it states (jobs.md § 4.3): Elmer's log, cut
#: before its first `ComputeChange:` line (72), after its solver's assembly (52), and whole, after its
#: solve (73) — its total time (139) no solver phase; NGSolve's messages after their second step's record,
#: and whole; and the run that ends on an error, after its first step's record, and whole, the step
#: the error ended not done.
ELMER_CUT = {"phase": None, "phases_done": 1, "last_done": "StatElecSolver: assembly"}
ELMER_WHOLE = {"phase": None, "phases_done": 2, "last_done": "StatElecSolver: solve"}
NGSOLVE_PART = {"phase": "potential: parts", "phases_done": 1, "last_done": "mesh"}
NGSOLVE_WHOLE = {"phase": None, "phases_done": 5, "last_done": "export"}
FAILED_PART = {"phase": "mesh", "phases_done": 0, "last_done": None}
FAILED_WHOLE = {"phase": "potential: parts", "phases_done": 1, "last_done": "mesh"}
#: How long a test holds a phase or a set, in seconds, and the wall it states, counted from its start:
#: a wall near enough that the phase held leaves less time than it took (jobs.md § 4.3).
HELD, NEAR = 6, 11


def _cut(text: str, before: str) -> str:
    """``text`` up to the start of its first line holding ``before``."""
    return text[:text.rindex("\n", 0, text.index(before)) + 1]


def _torn(text: str, before: str) -> str:
    """``text`` cut inside its first line holding ``before``, halfway through the solve that line
    names, as a write in blocks leaves a log the engine is still writing."""
    line = text[len(_cut(text, before)):].splitlines(keepends=True)[0]
    name = line.split("::")[-1].strip()
    return _cut(text, before) + line[:line.rindex(name) + len(name) // 2]


def _through_step(file: Path, n: int) -> str:
    """The messages ``file`` holds, cut after their ``n``-th step's record, as a run within that step
    leaves them."""
    held = file.read_text().splitlines(keepends=True)
    steps = [i for i, line in enumerate(held) if json.loads(line)["kind"] == "step"]
    return "".join(held[:steps[n - 1] + 1])


def _stamped(text: str, first: datetime, rest: datetime | None = None) -> str:
    """The messages ``text`` holds, their first record at ``first`` and every later one at ``rest`` —
    at ``first`` too where none is given —, each written as the program writes its records."""
    held = [json.loads(line) for line in text.splitlines()]
    return "".join(json.dumps({**r, "time": clock.stamp(rest if at and rest is not None else first)}, sort_keys=True)
                   + "\n" for at, r in enumerate(held))


def _set_started(folder: Path, when: datetime | None = None) -> None:
    """A set of a run of sets started, at ``when`` — now where none is given —, its record written
    through femkit's own model, at that moment as its time and its file's."""
    folder.mkdir(exist_ok=True)
    _recorded(folder / files().name("started"), runs.RunStarted(time=clock.stamp(when), host="h"), when)


def _set_ended(folder: Path, status: int, when: datetime | None = None) -> None:
    """A set of a run of sets ended with ``status``, at ``when`` — now where none is given —, its
    records written through femkit's own models: done where it is 0, its check passed and its outputs
    recorded (jobs.md § 5.6). A set taken over keeps its earlier run's moment, in its record and in its
    file's time alike, as its copy leaves them."""
    f = files()
    _recorded(folder / f.name("ended"), runs.RunEnded.model_validate(
        {"schema": documents.schema(documents.ENDED), "status": status, "time": clock.stamp(when), "reason": None}),
        when)
    if status == 0:
        runs.write(folder / f.record(documents.CHECKED), document(documents.CHECKED).model_validate(
            {"schema": documents.schema(documents.CHECKED), "passed": True, "reason": None, "warnings": []}))
        runs.write(folder / f.record(documents.OUTPUTS), document(documents.OUTPUTS).model_validate(
            {"schema": documents.schema(documents.OUTPUTS), "files": {}}))


def _recorded(file: Path, model, when: datetime | None) -> None:
    """``model`` written to ``file``, its file's time ``when`` where one is given."""
    runs.write(file, model)
    if when is not None:
        os.utime(file, (when.timestamp(), when.timestamp()))


def _indexed(run: Path, names: list[str], taken: dict[str, str] | None = None) -> list[str]:
    """A run of sets' index, `sets.json`, as its take-over writes it, each set ``taken`` naming the run
    that computed it (jobs.md § 5.6); and the flags the run script's block 10 hands the monitor for
    such a run: how its loop runs, its sets and its index."""
    record = files().record(documents.SETS)
    documents.write(str(run / record), documents.SETS, documents.make(documents.SETS, sets=[
        {"name": n, "taken_from": (taken or {}).get(n)} for n in names]))
    return ["--loop", documents.RUN_OF_SETS, "--sets", *names, "--index", record]


@pytest.mark.parametrize("engine", ["elmer", "ngsolve", "ngsolve, its step ended by an error", "ngsolve's loop",
                                    "elmer's run of sets"])
def test_the_monitor_records_where_a_solve_is_in_its_engines_terms_as_its_run_grows(engine, tmp_path, sleeper):
    """Fails if the monitor, handed a solve's parser as the run script hands it, does not record in
    `progress.json`, as the run's log or messages grow, where the solve is in its engine's terms — the
    solver phases, never Elmer's total time, one an error ended not done; the last iteration before
    Elmer names its solve; a line Elmer has not ended read only once it has; and for a loop the set
    underway or, once none is, the last set that ended (jobs.md § 4.3: "Elmer's assembly and solve of
    each solver, never its run's total time; the steps of femkit's main loop. A solver phase is done
    once the engine says what it took; one an error ended is not"; "between two sets, and after the last,
    it is the last set that ended, by when its `ended.json` was written, so a run's record says where
    it got to: a set taken over keeps its earlier run's time, and a set this run ended is read after
    it"; "the first that has not ended, else the last that ended"; models.md § 9.1: "A log is read
    through its last newline")."""
    run, f = tmp_path / "run", files()
    run.mkdir()
    parser = "ngsolve" if engine.startswith("ngsolve") else "elmer"
    sets = ["bias-1V", "bias-2V", "bias-3V"] if "loop" in engine or "sets" in engine else []
    for name in sets:
        (run / name).mkdir()
    whole, log, part = NGSOLVE_MESSAGES.read_text(), ELMER_LOG.read_text(), _through_step(NGSOLVE_MESSAGES, 2)
    loop: list[str] = []
    # Each moment: each file the run holds then, by its name, with its text; each set ended then, with
    # its exit; the set the monitor reads at it; and where that set, or the run, is then.
    if engine == "elmer":
        moments = [([(f.name("log"), _torn(log, NAMED))], [], None, ELMER_CUT),
                   ([(f.name("log"), log)], [], None, ELMER_WHOLE)]
    elif engine == "ngsolve":
        moments = [([(f.name("messages"), part)], [], None, NGSOLVE_PART),
                   ([(f.name("messages"), whole)], [], None, NGSOLVE_WHOLE)]
    elif engine.startswith("ngsolve, "):
        moments = [([(f.name("messages"), _through_step(NGSOLVE_FAILED, 1))], [], None, FAILED_PART),
                   ([(f.name("messages"), NGSOLVE_FAILED.read_text())], [], None, FAILED_WHOLE)]
    elif engine == "ngsolve's loop":
        messages = [f"{n}/{f.name('messages')}" for n in sets]
        loop = ["--loop", documents.OWN_LOOP, "--sets", *sets]
        moments = [([(messages[0], whole), (messages[1], part)], [], sets[1], NGSOLVE_PART),
                   ([(messages[1], whole), (messages[2], part)], [], sets[2], NGSOLVE_PART),
                   ([(messages[2], whole)], [], sets[2], NGSOLVE_WHOLE)]
    else:
        logs = [f"{n}/{f.name('log')}" for n in sets]
        # the last set done in an earlier run and taken over: copied whole, its end keeping that run's moment
        (run / logs[2]).write_text(log)
        _set_ended(run / sets[2], 0, datetime.now(timezone.utc) - timedelta(hours=1))
        loop = _indexed(run, sets, {sets[2]: "run-001"})
        moments = [([(logs[0], log), (logs[1], _cut(log, NAMED))], [(sets[0], 0), (sets[1], 1)], sets[1], ELMER_CUT)]

    def hold(moment) -> None:
        for name, text in moment[0]:
            _grow(run / name, text)
        for name, status in moment[1]:
            _set_ended(run / name, status)

    hold(moments[0])
    monitor = _solve_monitor(run, parser, sleeper.identity.pid, *loop)
    try:
        for at, moment in enumerate(moments):
            hold(moment)
            want = moment[3] | {"set": moment[2]}
            assert wait_until(lambda: (p := _progress(run)) is not None and {k: p[k] for k in want} == want), \
                (_progress(run), want)
            if engine == "elmer" and at == 0:     # its iterations, before Elmer has named their solve whole
                assert _progress(run)["iteration"] == {"solve": None, "n": 18, "residual": float("0.2213E-12")}
    finally:
        _closed(monitor, sleeper)


@pytest.mark.parametrize("case", ["a pass that did not run", "a run shorter than its interval"])
def test_the_monitor_reads_again_after_a_pass_that_did_not_run_and_once_more_as_it_closes(case, tmp_path, sleeper):
    """Fails if the monitor of a solve stops reading where it is once its parser's pass did not run at a
    wake — as a pass that ran out of its time on a loaded machine does — rather than reading again at
    the next wake its files changed, or if a run that ends before the monitor's first wake leaves no
    record of where it got to (jobs.md § 4.3: "It reads again at the next wake its files changed"; "so
    a run shorter than its interval leaves its record too")."""
    run, f = tmp_path / "run", files()
    run.mkdir()
    log, want = ELMER_LOG.read_text(), ELMER_WHOLE
    tag = re.compile(r"\] \[([A-Z-]+)\] ")
    tags = lambda: tag.findall((run / f.name("monitor_log")).read_text()) if (run / f.name("monitor_log")).exists() \
        else []
    if case == "a pass that did not run":
        (run / f.name("log")).write_text(_cut(log, NAMED))
        later = "later.zip"                        # the zip its pass runs from, not there at its first wake
        monitor = _solve_monitor(run, "elmer", sleeper.identity.pid, "--zip", later)
        try:
            assert wait_until(lambda: "STATUS" in tags()), tags()
            shutil.copy(run / f.name("zip"), run / later)
            _grow(run / f.name("log"), log)
            assert wait_until(lambda: (p := _progress(run)) is not None and {k: p[k] for k in want} == want), \
                _progress(run)
        finally:
            _closed(monitor, sleeper)
    else:
        (run / f.name("log")).write_text(log)
        monitor = _solve_monitor(run, "elmer", sleeper.identity.pid, "--interval", "60")
        try:
            assert wait_until(lambda: "MONITOR" in tags()), tags()
            monitor.send_signal(signal.SIGTERM)               # as the run script's exit trap stops it
            assert monitor.wait(timeout=30) == 0, monitor.stderr.read()
        finally:
            if monitor.poll() is None:
                monitor.kill()
                monitor.wait()
        held = _progress(run)
        assert held is not None and {k: held[k] for k in want} == want, held


#: A run of sets each shorter than the monitor's wake, its wake, in seconds, and the wall it states,
#: well past the run's end at the pace the sets' own records give (jobs.md § 4.3).
SHORT, WAKE, PAST = 0.2, "3", 20
#: A set of a loop the engine runs, how long it took by its messages' times, and the time left once it
#: ended, in seconds: less than the sets left need at its pace (jobs.md § 4.3).
TOOK, LEFT = 100, 60


@pytest.mark.parametrize("case,in_job,wall,warned", [
    ("in a job, the wall falling", True, NEAR, True),
    ("in a job, a day left", True, 86400, False),
    ("here, the wall falling", False, NEAR, False),
    ("in a job, a loop whose sets state no phases", True, NEAR, True),
    ("in a job, a run of sets shorter than a wake, one taken over", True, PAST, False),
    ("in a job, NGSolve's own loop, its first set ended before the monitor started", True, TOOK + LEFT, True)])
def test_the_monitor_warns_once_and_inside_a_job_alone_where_the_wall_is_near(case, in_job, wall, warned, tmp_path,
                                                                             sleeper):
    """Fails if the monitor warns that the wall is near otherwise than once, while time is left, and
    inside a scheduler's job alone — where the time left falls below the longest solver phase or, for
    a loop, below the sets left at their pace, each set timed by its own records over the sets this
    run computed, a loop the engine runs' sets by their messages' times — or counts the wall outside
    such a job, its moment recorded or a `[WALL]` line written (jobs.md § 4.3: "It times each set by
    the set's own records, as the earlier tool times its points, over the sets this run computed,
    never one taken over"; "a set of a loop the engine runs from its messages' first record to the
    one that ended it, by the times they hold"; "the monitor shows progress alone, with no time left,
    no `[WALL]` line and no warning")."""
    run, f = tmp_path / "run", files()
    run.mkdir()
    started = math.ceil(time.time()) - (TOOK if "own loop" in case else 0)
    env = {documents.JOB_STARTED: str(started), documents.WALL: str(wall)}
    log = ELMER_LOG.read_text().splitlines(keepends=True)
    more: list[str] = []
    engine = "elmer"
    if "no phases" in case:                    # the sets' logs empty: no phase is ever reported
        sets = ["bias-1V", "bias-2V"]
        more = _indexed(run, sets)
        _set_started(run / sets[0])
        moments = [lambda: (time.sleep(HELD), _set_ended(run / sets[0], 0), _set_started(run / sets[1]))]
        reached = [lambda p: p["set"] == sets[0], lambda p: p["set"] == sets[1]]
    elif "wake" in case:                       # the first taken over, an hour long; each of the rest run here
        sets = [f"bias-{n}mV" for n in range(40)]
        earlier = datetime.now(timezone.utc) - timedelta(hours=2)
        _set_started(run / sets[0], earlier)
        _set_ended(run / sets[0], 0, earlier + timedelta(hours=1))
        more = [*_indexed(run, sets, {sets[0]: "run-001"}), "--interval", WAKE]

        def each_set() -> None:
            for name in sets[1:]:
                _set_started(run / name)
                time.sleep(SHORT)
                _set_ended(run / name, 0)
        moments = [each_set]
        reached = [lambda p: p["set"] == sets[0], lambda p: p["set"] == sets[-1]]
    elif "own loop" in case:                   # the job began with the first set, TOOK long by its messages and
                                               # ended before the monitor started; the second set underway
        engine, sets = "ngsolve", ["bias-1V", "bias-2V", "bias-3V"]
        began = datetime.fromtimestamp(started, timezone.utc)
        for name in sets:
            (run / name).mkdir()
        (run / sets[0] / f.name("messages")).write_text(
            _stamped(NGSOLVE_MESSAGES.read_text(), began, began + timedelta(seconds=TOOK)))
        (run / sets[1] / f.name("messages")).write_text(
            _stamped(_through_step(NGSOLVE_MESSAGES, 2), began + timedelta(seconds=TOOK)))
        more = ["--loop", documents.OWN_LOOP, "--sets", *sets]
        moments = []
        reached = [lambda p: p["set"] == sets[1]]
    else:                                      # Elmer's log, grown twice: one phase, then both
        (run / f.name("log")).write_text("".join(log[:40]))
        moments = [lambda: (time.sleep(HELD), _grow(run / f.name("log"), "".join(log[:71]))),
                   lambda: _grow(run / f.name("log"), "".join(log[:80]))]
        reached = [lambda p, n=n: p["phases_done"] == n for n in range(3)]
    monitor = _solve_monitor(run, engine, sleeper.identity.pid, *(["--in-job"] if in_job else []), *more, env=env)
    try:
        for at, reach in enumerate(reached):
            if at:
                moments[at - 1]()
            assert wait_until(lambda: (p := _progress(run)) is not None and reach(p)), _progress(run)
        if warned:
            assert wait_until(lambda: _progress(run)["warning"] is not None), _progress(run)
        held = _progress(run)
    finally:
        _closed(monitor, sleeper)
    falls = clock.stamp(datetime.fromtimestamp(started + wall, timezone.utc)) if in_job else None
    tags = re.findall(r"\] \[([A-Z-]+)\] ", (run / f.name("monitor_log")).read_text())
    before = warned and clock.from_stamp(held["time"]) < clock.from_stamp(held["wall"])
    assert (held["warning"] is not None, tags.count("WALL"), held["wall"], before) == \
        (warned, int(warned), falls, warned)
