"""Machine records: their file, the probe's refusals, and `job machines` (jobs.md § 9).

The probe's measurement starts outside programs, so it is tested where they answer: the
field tier (tests/field/test_job_probe.py); here only on a machine whose programs are
stand-ins that print nothing of a real one's — a manager that answers nothing, an
`nvidia-smi` that finds no GPU, no scheduler command on PATH. Records here are built from
femkit's own model, never from typed-in scheduler output (testing.md § 2.1).
"""

from __future__ import annotations

import tomllib
from pathlib import Path

import pytest

from tests.kit import (NO_GPU, a_record, ahead, apply, ctx, installed, made, planned, refused, run,
                       tripwire_names, workstation)  # noqa: F401 -- workstation: a fixture
from femkit.config import settings
from femkit.config.probe import GPU_QUERY
from femkit.core import dirs, eventlog
from femkit.core.errors import Unstated, UsageError
from femkit.core.operations import Context
from femkit.core.persist import write_toml
from femkit.core.sentence import Piece
from femkit.core.schema import DefinitionError, validate
from femkit.definitions.catalogue import CatalogueError, load_catalogue, load_schedulers
from femkit.definitions.models import SchedulerKind
from femkit.envs.records import CheckOutcome
from femkit.jobs import record
from femkit.jobs.record import NotMeasured


def test_a_record_survives_the_disk_with_its_three_answers():
    """Fails if writing and reading a record loses a value: TOML has no null, so `unlimited`,
    an unknown with its reason, an absent QOS and a wall in the scheduler's spelling must
    each come back as written (jobs.md § 9.1)."""
    r = a_record(queues=[{"partition": "p1", "max_time": "unlimited", "max_cpus": {"unknown": "no QOS"},
                          "max_memory_mib": {"unknown": "no QOS"}, "max_gpus": {"unknown": "no QOS"},
                          "max_submit_jobs_per_user": {"unknown": "no QOS"}}])
    back = record.read(record.write(record.path("cluster-a"), r))
    assert back == r
    assert back.queues[0].qos is None and back.queues[0].max_time == "unlimited"
    assert isinstance(back.host.gpus, NotMeasured) and back.partitions["p1"].max_cpus_per_node == "unlimited"


def test_a_record_of_another_schema_version_does_not_load_and_names_its_version():
    """Fails if a record written by another femkit loads, or its refusal does not say which
    version it is and what rewrites it (jobs.md § 9.1)."""
    file = record.path("old")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("schema = 0\n")
    with pytest.raises(DefinitionError) as caught:
        record.read(file)
    assert caught.value.problems[0][0] == "schema" and caught.value.problems[0][1].values["written"] == (Piece("0", True),)


def test_this_machines_record_lies_in_a_file_of_its_own_and_another_machines_in_machines(manager, workstation):
    """Fails if `job probe --write` writes this machine's record anywhere but `<config>/machine.toml`,
    or `--name NAME` anywhere but `<config>/machines/NAME.toml`; or if a file `machines/local.toml`
    is read as a record by `job machines`, `doctor` or a prepare choosing its target, or is skipped
    by `job machines` rather than listed as a record that does not load, saying why (jobs.md § 9; the
    person, 2026-12-03: "This machine's record in a file of its own")."""
    from femkit.jobs import prepare
    apply("config.init", no_preamble=True, command="source activate", cuda_architectures=["80"])
    own, others = dirs.config_dir() / "machine.toml", dirs.config_dir() / "machines"
    assert apply("job.probe", write=True).file == str(own) and own.is_file()
    assert apply("job.probe", write=True, name="cluster-a").file == str(others / "cluster-a.toml")
    assert {r.name: r.path for r in run("job.machines").rows} == {"local": str(own),
                                                                    "cluster-a": str(others / "cluster-a.toml")}
    (others / "cluster-a.toml").unlink()
    own.rename(others / "local.toml")
    (row,) = run("job.machines").rows
    assert (row.name, row.path, row.state) == ("local", str(others / "local.toml"), "unloadable")
    assert "never takes" in row.detail
    row = next(r for r in run("doctor").rows if r.subject == record.machine(Context.from_process()).label)
    assert row.state == "absent"
    with refused(Unstated, prepare.NO_RECORD, "local"):
        prepare.choose(Context.from_process(), None, lambda n: None)


@pytest.mark.parametrize("identity", ["this-host", {"unknown": "the host name printed nothing"}],
                         ids=["known", "unknown"])
def test_only_a_record_of_this_machine_is_compared_with_its_config(identity):
    """Fails if `local` is not marked stale when this machine's settings changed, or if
    another machine's record is compared with this machine's config.toml — two identities
    neither probe could read name no machine (jobs.md § 9.3)."""
    apply("config.init", no_preamble=True, cuda_architectures=["80"])
    ctx = Context.from_process()
    here = record.settings_now(settings.load(ctx, fresh=True).config)
    record.write(record.path("local"), a_record(identity=identity, settings=here.model_dump(exclude_none=True)))
    other = identity if isinstance(identity, dict) else "cluster-a"
    record.write(record.path("cluster-a"), a_record(identity=other))  # not this machine's settings: never compared
    assert {r.name: r.state for r in run("job.machines").rows} == {"cluster-a": "current", "local": "current"}
    apply("config.set", key="activation.preamble", value=["module load y"])
    assert {r.name: r.state for r in run("job.machines").rows} == {"cluster-a": "current", "local": "stale"}


@pytest.mark.parametrize("fields, refusal", [
    ({"write": True, "name": "local"}, (UsageError, "invalid-request", "job.probe")),  # local: this machine's own record
    ({"write": True}, (Unstated, "setting-unset", "activation.preamble")),  # the activation unset: its first key
    ({"set": ["scheduler.commands.sumbit=/opt/x"], "scheduler": "slurm"}, (UsageError, "no-such-role", "scheduler.commands.sumbit")),
], ids=["local", "activation unset", "unknown role"])
def test_the_probe_refuses_before_it_measures(fields, refusal):
    """Fails if `job probe` measures (and so starts outside programs — the tripwires catch
    it) before refusing what it can tell from the request, the kind and config.toml: `--name
    local`, `--write` while the activation is unset, a key of `--set` naming a role its kind does not
    have (jobs.md § 9.2: "`local` stays this machine's name. The request itself refuses it";
    "`--write` is refused while"; "An unknown key or a mistyped value is refused by name")."""
    with refused(*refusal):
        planned("job.probe", **fields)


@pytest.mark.parametrize("name, text, where", [
    ("pbs", '[commands]\nsubmit = "qsub"\n[job_variables]\nid = "PBS_JOBID"\n', ""),         # commands no reader reads
    ("slurm", None, "probe"),                                                               # a role its reader does not read
])
def test_a_scheduler_kind_its_reader_cannot_read_does_not_load(definitions, name, text, where):
    """Fails if a kind file loads with commands no module in femkit/schedulers/ reads, or with
    probe roles other than its reader's — its probe would record every queue as unknown
    (jobs.md § 7)."""
    path = definitions / "schedulers" / f"{name}.toml"
    if text is not None:
        path.write_text(text)
    else:
        data = tomllib.loads(path.read_text())
        write_toml(path, {**data, "probe": {**data["probe"], "nodes": "sinfo"}})
    with pytest.raises(CatalogueError) as refused:
        load_schedulers(definitions)
    assert [(e.file, [w for w, _ in e.problems]) for e in refused.value.errors] == [(str(path), [where])]


@pytest.mark.parametrize("data", [
    {"commands": {"query": "q"}, "job_variables": {"id": "J"}},
    {"commands": {"submit": "s"}},
], ids=["query only", "no job_variables"])
def test_a_scheduler_kind_names_only_femkits_roles_and_its_submit_and_job_id(data):
    """Fails if a kind file loads with commands but no submit command — so it could never be
    detected — or no job-ID variable (jobs.md § 7: "A kind with commands is detected when its
    `submit` is found"; `job_variables`, the job ID)."""
    with refused(DefinitionError, "definition-invalid", "kind.toml"):
        validate(SchedulerKind, data, "kind.toml")


def answering(executable, answer: dict, monkeypatch):
    """The manager femkit resolves when FEMKIT_ENV_MANAGER names ``executable``: a stand-in of that
    kind that prints ``answer`` to whatever it is asked (envs.md § 8.1)."""
    import json
    import shlex
    from femkit.envs import manager
    executable.parent.mkdir(parents=True, exist_ok=True)
    executable.write_text(f"#!/bin/sh\nprintf '%s' {shlex.quote(json.dumps(answer))}\n")
    executable.chmod(0o755)
    monkeypatch.setenv(manager.VARIABLE, str(executable))
    return manager.resolve(Context.from_process())


@pytest.mark.parametrize("answer", [{"root_prefix": "/r", "platform": "linux-64"},  # mamba 1.5.9
                                    {"base environment": "/r", "platform": "linux-64"}],  # mamba 2.9.0
                         ids=["mamba 1", "mamba 2"])
def test_the_mamba_kind_reads_its_root_from_either_versions_answer(answer, tmp_path, monkeypatch):
    """Fails if the mamba kind finds its root under one version's key only: 1.x answers
    `root_prefix`, 2.x `base environment` (envs.md § 3.8; both measured)."""
    m = answering(tmp_path / "bin" / "mamba", answer, monkeypatch)
    assert m.query(m.kind.root) == ("/r", None)


@pytest.mark.parametrize("command, expected", [
    ("source activate", ["source activate {p}"]),                      # the script: never the hook
    ("conda activate", ['eval "$({exe} shell.bash hook)"', "conda activate {p}"]),
], ids=["source activate", "conda activate"])
def test_the_entry_is_the_activation_the_person_stated(command, expected, tmp_path, monkeypatch):
    """Fails if the entry line follows what is on disk instead of the activation stated for this
    machine: a cluster's module may ship a hook file while its batch shells enter with
    `source activate` (config.md § 3.1; envs.md § 5.4); if the shell function's form loads its hook
    otherwise than from the manager it knows, by the manager's own way — never a file guessed from
    where the manager lies (envs.md §§ 3.8, 5.4); or if it enters the environment other than by its
    name with the manager (envs.md § 3.1)."""
    prefix = "femkit-gmsh"                                   # gmsh's name with the manager
    m = answering(tmp_path / "root" / "bin" / "conda", {"root_prefix": str(tmp_path / "root")}, monkeypatch)
    got = m.entry(ctx(), "gmsh", [], command).lines
    assert list(got) == [e.format(p=prefix, exe=m.path) for e in expected]


def test_a_changed_record_names_each_value_that_changed_as_a_person_reads_it():
    """Fails if a re-probe's changes print a queue, or any list of parts, as program text
    instead of naming the one value that changed (jobs.md § 9.2)."""
    old = a_record()
    queue = {**old.data()["queues"][0], "max_time": "2-00:00:00"}
    new = a_record(queues=[queue], host={**old.data()["host"], "gpus": {"unknown": "nvidia-smi printed nothing"}})
    assert [str(d) for d in record.differences(old, new)] == [
        "`host.gpus`: `unknown (nvidia-smi not found on PATH)` -> `unknown (nvidia-smi printed nothing)`",
        "`queues[0].max_time`: `1-00:00:00` -> `2-00:00:00`"]


def test_job_machines_names_the_probe_that_rewrites_a_record_that_does_not_load():
    """Fails if `job machines` skips a record that does not load instead of listing it and marking
    it — a skipped record looks exactly like one never copied — or lists it, or a stale record of
    this machine, without the one next step the record's state allows: `job probe --write`, with
    `--name` for a record named other than `local`, so it writes that record again and no other —
    observed by `femkit/data/states/record.toml`, not decided apart (jobs.md § 9.3: "listed and
    marked with the reason, never skipped"; "with `--name` for a record named other than
    `local`")."""
    record.write(record.path("cluster-a"), a_record())                    # one that loads, beside them
    for name in ("local", "cluster-b"):
        record.path(name).parent.mkdir(parents=True, exist_ok=True)
        record.path(name).write_text("schema = 1\nidentity = \n")
    result = run("job.machines")
    assert {r.name: r.state for r in result.rows} == {"cluster-a": "current", "local": "unloadable",
                                                      "cluster-b": "unloadable"}
    offered = {i.subject: [n.command for n in i.next] for i in result.issues if i.code == "unloadable"}
    assert offered == {"local": ["femkit job probe --write"], "cluster-b": ["femkit job probe --write --name cluster-b"]}
    apply("config.init", no_preamble=True, cuda_architectures=["80"])
    here = record.settings_now(settings.load(Context.from_process(), fresh=True).config)
    for name in ("local", "workstation"):                          # both this machine's, by its identity
        record.write(record.path(name), a_record(identity="this-host", settings=here.model_dump(exclude_none=True)))
    apply("config.set", key="activation.preamble", value=["module load y"])
    offered = {i.subject: [n.command for n in i.next] for i in run("job.machines").issues if i.code == "stale"}
    assert offered == {"local": ["femkit job probe --write"],
                       "workstation": ["femkit job probe --write --name workstation"]}


def test_job_machines_says_beside_an_environment_that_it_is_otherwise_here_now(manager, workstation):
    """Fails if a record `job probe --write` has just written reads, by the environment table, any
    environment in another state than `env list` gives it here — or, once one changes here, does not
    say so beside it, naming `job probe --write`, the record not stale (jobs.md §§ 9.1, 9.3)."""
    apply("config.init", no_preamble=True, command="source activate", cuda_architectures=["80"])
    envs = load_catalogue(ctx().definitions).environments

    def validated(name: str, failing: bool = False) -> None:
        cpu = [c.id for c in envs[name].checks if not c.device]
        installed(name, outcomes=[CheckOutcome(id=i, outcome="failed" if failing and i == cpu[0] else "passed")
                                  for i in cpu])

    validated("gmsh")
    validated("elmer", failing=True)
    installed("ngsolve")
    installed("postprocess", fingerprint="0" * 64)
    made("model_prep")
    states = {"gmsh": "ready", "elmer": "failing", "ngsolve": "unchecked", "postprocess": "outdated",
              "model_prep": "incomplete", "web": "absent"}          # envs.md § 2.1
    apply("job.probe", write=True)
    result = run("job.machines", name="local")
    assert {e.name: e.state for e in result.environments if e.name in states} == states and result.now == {}
    validated("elmer")                                               # validated here: now ready
    result = run("job.machines", name="local")
    assert result.rows[0].state == "current" and result.now == {"elmer": ("failing", "ready")}
    (said,) = [i for i in result.issues if i.code == "environments-changed"]
    assert [n.command for n in said.next] == ["femkit job probe --write"]


def test_job_machines_shows_every_part_of_a_record():
    """Fails if `job machines NAME` leaves out a part of the record it shows — a setting it
    copied, a queue's memory cap or `MaxSubmitJobsPerUser`, a partition's policy (jobs.md § 9.1:
    each part; § 9.2: the record's every part, "a queue's memory cap, `MaxSubmitJobsPerUser` and a
    partition's policy among them")."""
    copied = {"activation": {"preamble": [], "command": "source activate"}}
    record.write(record.path("cluster-a"), a_record(settings=copied))
    report = run("job.machines", name="cluster-a").report.model_dump(mode="json")
    rows = [row for b in report["blocks"] if b["kind"] == "table" for row in b["rows"]]
    shown = {row["key"]: row["value"] for row in rows if "key" in row}
    assert shown["activation.command"] == "source activate" and set(settings.ACTIVATION) <= set(shown)
    (queue,) = [row for row in rows if "qos" in row]
    assert queue["max_memory_mib"] == "unlimited" and queue["max_submit_jobs_per_user"] == "unlimited"
    (partition,) = [row for row in rows if "policy" in row]
    assert "MaxCPUsPerNode unlimited" in partition["policy"] and "DefMemPerCPU 2048 MiB" in partition["policy"]


def test_whether_the_manager_runs_inside_a_prefix_is_unknown_when_running_it_failed(manager_doing, workstation):
    """Fails if `run_enters` reads `false` when `<manager> run` failed — a failure says nothing of
    where it would run — instead of unknown with the reason (jobs.md § 9.1: "Every other fact is
    a value or `unknown` with its reason")."""
    manager_doing('  "run --no-capture-output") echo "the prefix is locked" >&2; exit 3 ;;')
    made(dirs.CONTROL)
    enters = apply("job.probe").record.manager.run_enters
    assert isinstance(enters, NotMeasured) and "exit `3`" in enters.unknown and "the prefix is locked" in enters.unknown


def test_a_probe_that_writes_nothing_names_the_log_it_wrote(manager, workstation):
    """Fails if `job probe` without `--write` — a plan of no steps, still applied — answers with no
    log, though it wrote its operation's event log (jobs.md § 9.2: "It writes nothing without
    `--write`. It names the log of its run either way"; api.md § 3: "It changes nothing, writes an
    event log of no steps, and returns the operation's outcome")."""
    outcome = apply("job.probe")
    assert outcome.log and (Path(outcome.log) / eventlog.FILE).is_file()


def test_a_declared_submit_command_detects_its_scheduler_kind(manager, tmp_path, monkeypatch, tripwire_dir):
    """Fails if `job probe --set scheduler.commands.submit=PATH` without `--scheduler` is refused,
    on a login node whose submit command is a site's own wrapper, not on PATH: a kind with
    commands is detected when its submit command is found or declared (jobs.md § 9.2)."""
    scheduler = {name for kind in load_schedulers(dirs.definitions()).values()
                 for name in (*kind.commands.values(), *kind.probe.values())}
    own = tmp_path / "login-node"
    own.mkdir()
    for name in tripwire_names() - scheduler - {GPU_QUERY[0]}:   # every other program still a tripwire
        (own / name).symlink_to(tripwire_dir / name)
    ahead(own, monkeypatch, {GPU_QUERY[0]: NO_GPU}, path="/usr/bin:/bin")
    wrapper = "/opt/site/bin/submit"
    r = apply("job.probe", set=[f"scheduler.commands.submit={wrapper}"]).record
    assert (r.scheduler.kind, r.scheduler.commands["submit"]) == ("slurm", wrapper)
