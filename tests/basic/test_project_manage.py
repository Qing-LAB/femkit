"""femkit's demos in the projects root, and managing a project — rename, remove to the trash and
restore, archive, upload — each allowed by the project folder's table (projects.md §§ 1, 4, 7;
models.md § 11.1; jobs.md §§ 1.1, 5.4; api.md § 2.3; ADRs 0028, 0031) — on the shipped layout and
templates."""

from __future__ import annotations

import io
import json
import os
import zipfile
from pathlib import Path

import pytest
from click.testing import CliRunner

from tests import kit
from femkit import registry
from femkit.cli import build
from femkit.core import clock, dirs, eventlog, persist, process
from femkit.core.errors import PlanStale, Refused, Unstated, UsageError
from femkit.core.operations import operations_root
from femkit.jobs import addresses, folders, runs

TEMPLATES = ("laplace_square", "layered_capacitor")


@pytest.fixture
def root(tmp_path) -> Path:
    """A projects root stated, not made yet."""
    folder = tmp_path / "projects"
    kit.set_root(folder)
    return folder


def demo(root: Path, name: str = "laplace_square") -> Path:
    return root / "demos" / name


def states() -> dict[str, tuple[str | None, str]]:
    """Each project `project list` lists — each demo not placed yet among them — with its demo's
    state and its folder's."""
    return {p.name: (p.demo, p.state) for p in kit.run("project.list").projects}


def called(actions) -> list[tuple[str, dict, list[str]]]:
    """Each action's operation, its request and each field it still asks for: what it runs."""
    return [(a.call.operation, a.call.request, [f.field for f in a.fills]) for a in actions]


def job_folder(folder: Path) -> Path:
    """A job's folder in the project ``folder``: its `job.sh`, as prep writes one (jobs.md § 1.2)."""
    job = folder / "runs" / "s" / "local" / "jobs" / "x"
    job.mkdir(parents=True, exist_ok=True)
    (job / kit.files().name("job_script")).write_text("#!/bin/bash\n")
    return job


def running_in(folder: Path) -> Path:
    """A job still running in ``folder``, started by hand: no address names it, and its start record
    names this test's own process (`kit.job_going`; jobs.md §§ 4.4, 5.4) — the containment test sees it
    all the same. Its job's folder."""
    job = job_folder(folder)
    kit.job_going(job)
    return job


def ended_in(folder: Path) -> addresses.JobAddress:
    """An ended job's address under ``folder``: a process that no longer runs."""
    own = process.identify(os.getpid())
    gone = process.Identity(own.pid, own.start + 1, own.boot)
    a = addresses.JobAddress(id=f"{dirs.host()}-1", how="background", host=dirs.host(),
                             job=runs.RunJob.of(dirs.host(), gone),
                             folder=str(folder / "runs" / "s" / "local" / "jobs" / "x"), time="2026-01-01T00:00:00+00:00")
    addresses.write(a)
    return a


# ------------------------------------------------------------------ the demos

def test_project_demos_places_each_template_as_project_new_copies_it_with_its_record_last(root):
    """Fails if `project demos` on a root not made yet does not make the root and its library, and
    place each template at `demos/<template>` as the very copy `project new --from <template>`
    makes, with femkit's record — the template's digest and each placed file's SHA-256, the one
    record shape — or if `project list` does not list each, a demo not placed yet first as
    `missing`, then `current` (projects.md §§ 1, 7: "Demos"; "Its record")."""
    kit.apply("project.new", name="mine", source="laplace_square")
    assert {n: d for n, (d, _) in states().items()} == {"demos/laplace_square": "missing",
                                                        "demos/layered_capacitor": "missing", "mine": None}
    outcome = kit.apply("project.demos")
    assert outcome.ok() and [r.does for r in outcome.demos] == ["placed", "placed"]
    for t in TEMPLATES:
        copy = kit.apply("project.new", name=f"copy_{t}", source=t)
        placed = kit.tree(demo(root, t))
        record = json.loads(placed.pop(".femkit/demo.json"))
        assert placed == kit.tree(root / f"copy_{t}")
        assert record["schema"] == 2 and set(record["copied"]) == {t}
        assert record["copied"][t]["files"] == {f: persist.sha256(demo(root, t) / f) for f in copy.copied}
        assert not [i for i in kit.run("project.check", project=f"demos/{t}").issues if i.severity == "error"]
    assert {n: d for n, (d, _) in states().items() if n.startswith("demos/")} == {f"demos/{t}": "current"
                                                                                  for t in TEMPLATES}


def test_a_demo_changed_is_replaced_only_when_named_and_what_it_moves_aside_is_kept(root):
    """Fails if a demo whose files the person changed or added reads other than `changed`, is
    replaced by `project demos` with no name, or, named, is replaced otherwise than by moving every
    file not the shipped example's — the changed file, the added one, its runs and cases, whole —
    as it stood into `replaced/<moment>/`, then placing the example afresh and its record last; or
    if a folder of the person's the move emptied stays behind; or if an ended job's address under
    its runs is not relocated with them (projects.md § 7: "Replacing moves aside, never deletes";
    jobs.md § 5.4)."""
    kit.apply("project.demos")
    folder = demo(root)
    shipped = kit.tree(folder)
    kit.rewrite(folder / "project.toml", 'description', '# mine\ndescription')
    (folder / "custom" / "old").mkdir(parents=True)
    (folder / "custom" / "old" / "notes.txt").write_text("mine\n")
    (folder / "runs" / "s" / "solve" / "a" / "run-0").mkdir(parents=True)
    (folder / "runs" / "s" / "solve" / "a" / "run-0" / "out.txt").write_text("raw\n")
    (folder / "cases" / "s").mkdir(parents=True)
    (folder / "cases" / "s" / "case.json").write_text("{}")
    job = ended_in(folder)
    assert states()["demos/laplace_square"][0] == "changed"
    assert [s.id for s in kit.planned("project.demos")[1].steps] == []
    assert called(kit.run("project.list").next) == [("project.demos", {"names": ["laplace_square"]}, [])]
    op, plan, c = kit.planned("project.demos", names=["laplace_square"])
    assert [s.id for s in plan.steps] == ["replace:laplace_square"]
    assert sorted(plan.holds["rows"][0]["moved"]) == ["cases/", "custom/old/notes.txt", "project.toml", "runs/"]
    outcome = op.apply(plan, c)
    aside = Path(outcome.demos[0].aside)
    assert outcome.ok() and aside.parent == folder / "replaced" and clock.NAME.fullmatch(aside.name)
    assert kit.tree(aside) == {"cases/s/case.json": b"{}", "custom/old/notes.txt": b"mine\n",
                               "project.toml": shipped["project.toml"].replace(b"description", b"# mine\ndescription"),
                               "runs/s/solve/a/run-0/out.txt": b"raw\n"}
    assert {f: b for f, b in kit.tree(folder).items() if not f.startswith("replaced/")} == shipped
    assert not (folder / "custom").exists()
    assert states()["demos/laplace_square"][0] == "current"
    moved = addresses.find(job.id).value
    assert moved.folder == str(aside / "runs" / "s" / "local" / "jobs" / "x")


def test_a_demo_out_of_date_is_replaced_by_project_demos_and_one_the_person_changed_too_only_when_named(
        definitions, root):
    """Fails if a demo whose template femkit changed since it was placed does not read `out_of_date`
    and is not replaced by `project demos` with no name; or if one whose files the person changed,
    added or removed too does not read `changed` — whether femkit's template changed or not — its
    row's `project demos <template>` the step `project list` names, which replaces it, while `project
    demos` with no name leaves it (projects.md § 7: `changed`, a file "is changed, added or gone
    since the demo was placed … This holds whether femkit's template changed since or not"; "It
    replaces a demo that is `changed` only when that demo is named")."""
    kit.apply("project.demos")
    kit.rewrite(definitions / "templates" / "laplace_square" / "project.toml", 'description', '# newer\ndescription')
    assert states()["demos/laplace_square"][0] == "out of date"
    assert called(kit.run("project.list").next) == [("project.demos", {}, [])]
    plan = kit.planned("project.demos")[1]
    assert [s.id for s in plan.steps] == ["replace:laplace_square"]
    kit.rewrite(demo(root) / "mesh" / "uniform.toml", "[sizes", "# mine\n[sizes")
    assert states()["demos/laplace_square"][0] == "changed"
    assert called(kit.run("project.list").next) == [("project.demos", {"names": ["laplace_square"]}, [])]
    plan = kit.planned("project.demos")[1]
    assert [s.id for s in plan.steps] == [] and [r["does"] for r in plan.holds["rows"]] == ["left as it is"] * 2
    assert kit.apply("project.demos", names=["laplace_square"]).ok()
    assert b"# newer" in (demo(root) / "project.toml").read_bytes() and states()["demos/laplace_square"][0] == "current"
    (demo(root) / "mesh" / "uniform.toml").unlink()                       # a file of yours gone counts too
    assert states()["demos/laplace_square"][0] == "changed"


@pytest.mark.parametrize("name, request_", [("project.remove", {"project": "first"}),
                                            ("project.demos", {"names": ["laplace_square"]})],
                         ids=["to the trash", "a demo replaced"])
def test_a_move_named_by_its_moment_plans_alike_later_and_its_outcome_names_the_moment(root, name, request_):
    """Fails if the plan of `project remove`, or of `project demos` replacing a demo, holds the
    moment its trash entry or its `replaced/<moment>/` is named by — so the same request planned
    again later, over the same projects, is another plan, and the page, which plans again to apply,
    refuses every one as changed since it was shown — or if the plan holds the moment at all, or its
    outcome does not name the moment's folder, made when the move ran (api.md § 3: "A plan holds
    nothing that differs between two plans of an unchanged world"; projects.md § 7: "The plan names
    what goes aside into `replaced/`, but never the moment, which the outcome names")."""
    kit.apply("project.new", name="first", source="laplace_square")
    kit.apply("project.demos")
    kit.rewrite(demo(root) / "project.toml", 'description', '# mine\ndescription')
    op, plan, c = kit.planned(name, **request_)
    assert kit.planned_later(name, **request_).digest() == plan.digest()
    assert not clock.NAME.search(json.dumps(plan.model_dump(mode="json")))
    outcome = op.apply(plan, c)
    made = Path(outcome.path if name == "project.remove" else outcome.demos[0].aside)
    goes = root / ".trash" if name == "project.remove" else demo(root) / "replaced"
    assert outcome.ok() and made.is_dir() and made.parent == goes and clock.NAME.search(made.name)


def test_a_demo_changed_after_its_plan_is_refused_and_nothing_moved(root):
    """Fails if a replacement goes ahead when a file it would move changed after the plan was shown
    (projects.md § 7: "A demo changed after the plan is refused at apply, `PlanStale`, and nothing of
    it is moved")."""
    kit.apply("project.demos")
    kit.rewrite(demo(root) / "project.toml", 'description', '# mine\ndescription')
    op, plan, c = kit.planned("project.demos", names=["laplace_square"])
    kit.rewrite(demo(root) / "project.toml", '# mine', '# mine, again')
    with kit.refused(PlanStale, "basis-changed"):
        op.apply(plan, c)
    assert not (demo(root) / "replaced").exists()


def test_what_project_demos_leaves_or_refuses(root):
    """Fails if `project demos` places over or replaces a folder holding no record of femkit's — an
    `info` `not-a-demo`, its next steps its state's, its rename first — or a demo a running job
    holds — a warning `job-running`, its job's `job cancel` among its next steps — or takes a name
    no template has, or a `demos` that is a file (projects.md § 7: "What it refuses"; "The left
    demo's state's refusal (below, managing projects) is said in the plan as a finding")."""
    kit.apply("project.new", name="first", source="laplace_square")
    (root / "demos" / "laplace_square").mkdir(parents=True)
    (root / "demos" / "laplace_square" / "mine.txt").write_text("mine\n")
    plan = kit.planned("project.demos")[1]
    assert [s.id for s in plan.steps] == ["place:layered_capacitor"]
    assert [(i.code, i.severity, i.subject) for i in plan.issues] == [("not-a-demo", "info", "demos/laplace_square")]
    assert [a.call.operation for a in plan.issues[0].next] == ["project.rename", "project.new", "project.archive",
                                                                "project.upload", "project.remove",
                                                                "project.check"]   # its state's
    assert called(plan.issues[0].next[:1]) == [("project.rename", {"project": "demos/laplace_square"}, ["new"])]
    kit.apply("project.demos")
    job = running_in(demo(root, "layered_capacitor"))
    kit.rewrite(demo(root, "layered_capacitor") / "project.toml", 'description', '# mine\ndescription')
    plan = kit.planned("project.demos", names=["layered_capacitor"])[1]
    assert [s.id for s in plan.steps] == [] and [(i.code, i.severity) for i in plan.issues] == [
        ("job-running", "warning")]
    assert ("job.cancel", {"job": str(job)}, []) in called(plan.issues[0].next)
    with kit.refused(UsageError, "no-such-demo", "bowtie"):
        kit.planned("project.demos", names=["bowtie"])
    other = root.parent / "other"
    other.mkdir()
    (other / "demos").write_text("")
    kit.set_root(other)
    with kit.refused(Refused, "demos-taken"):
        kit.planned("project.demos")


# ------------------------------------------------------------------ a project folder's actions

def test_each_rows_actions_are_its_folders_state_rows(root):
    """Fails if `project list`'s rows carry other actions than the project folder's table gives its
    state — a free project copy, rename, archive, upload, remove and its check; one a job runs in its
    archive, that job's cancel and its check; a demo copy, archive, upload and its check, never rename
    or remove (projects.md § 7:
    "A project folder's state and its actions, in one declared table")."""
    kit.apply("project.demos")
    kit.apply("project.new", name="free", source="laplace_square")
    kit.apply("project.new", name="busy", source="laplace_square")
    job = running_in(root / "busy")
    rows = {p.name: p for p in kit.run("project.list").projects}
    ops = {n: [a.call.operation for a in r.actions] for n, r in rows.items()}
    assert ops["free"] == ["project.new", "project.rename", "project.archive", "project.upload", "project.remove",
                           "project.check"]
    assert ops["busy"] == ["project.archive", "job.cancel", "project.check"] and rows["busy"].state == "in_job"
    assert called(rows["busy"].actions[1:2]) == [("job.cancel", {"job": str(job)}, [])]
    assert ops["demos/laplace_square"] == ["project.new", "project.archive", "project.upload", "project.check"]
    upload = next(a for a in rows["free"].actions if a.call.operation == "project.upload")
    folders = upload.fills[0].json_schema["enum"]
    assert {".", "components", "components/square", "custom", "studies"} <= set(folders) and "runs" not in folders


# ------------------------------------------------------------------ rename, remove, restore

def test_a_rename_moves_the_folder_whole_and_its_ended_jobs_addresses_with_it(root):
    """Fails if `project rename` changes a file inside the project, leaves it at its old name, or
    leaves an ended job's address naming the old folder (projects.md § 7: "`project rename NEW`";
    jobs.md § 5.4: `moved`)."""
    kit.apply("project.new", name="first", source="layered_capacitor")
    before = kit.tree(root / "first")
    job = ended_in(root / "first")
    plan = kit.planned("project.rename", project="first", new="groups/second")[1]
    assert [s.id for s in plan.steps] == ["move", "jobs"]
    outcome = kit.apply("project.rename", project="first", new="groups/second")
    assert outcome.ok() and not (root / "first").exists() and kit.tree(root / "groups" / "second") == before
    assert addresses.find(job.id).value.folder == str(root / "groups" / "second" / "runs" / "s" / "local" / "jobs" / "x")


def test_a_project_a_job_runs_in_or_a_demo_is_never_moved_or_uploaded_into(root):
    """Fails if rename, remove or upload is planned while a job launched from this machine runs in
    the project — `job-running`, its next steps what `held` allows, its job's `job cancel` among
    them — or rename or remove for a demo — `demo`, its next steps what its state allows, a copy
    first (projects.md § 7: each state's refusal in its table's words, its next steps the state's;
    core.md § 7)."""
    kit.apply("project.new", name="busy", source="laplace_square")
    job = running_in(root / "busy")
    for name, more in [("project.rename", {"new": "x"}), ("project.remove", {}),
                       ("project.upload", {"folder": "custom", "file": {"name": "a", "size": 0, "sha256": "0" * 64}})]:
        with kit.refused(Refused, "job-running", "busy") as caught:
            kit.planned(name, project="busy", **more)
        assert [a.call.operation for a in caught.value.next] == ["project.archive", "job.cancel", "project.check"]
        assert called(caught.value.next[1:2]) == [("job.cancel", {"job": str(job)}, [])]
    kit.apply("project.demos")
    for name, more in [("project.rename", {"new": "x"}), ("project.remove", {})]:
        with kit.refused(Refused, "demo", "demos/laplace_square") as caught:
            kit.planned(name, project="demos/laplace_square", **more)
        assert [a.call.operation for a in caught.value.next] == ["project.new", "project.archive", "project.upload",
                                                                  "project.check"]


def test_a_folder_of_yours_in_a_demos_place_goes_to_the_trash_as_any_project(root):
    """Fails if `project remove` refuses a folder in a demo's place that holds no record of femkit's
    — the person's own — or does not move it whole to the trash; or if its entry is offered back
    under the name it was removed from, which lies in femkit's `demos/`, rather than asking for a
    name of the person's, `--as` (projects.md § 7: a folder `not_a_demo` "offers … `project
    remove`, as any project of theirs"; "An entry removed from `demos/` … comes back only under a
    name of theirs")."""
    kit.apply("project.demos")
    (demo(root) / ".femkit" / "demo.json").unlink()            # no record of femkit's: the person's folder
    row = {p.name: p for p in kit.run("project.list").projects}["demos/laplace_square"]
    assert (row.demo, row.state) == ("not a demo", "not_a_demo")
    assert "project.remove" in [a.call.operation for a in row.actions]
    before = kit.tree(demo(root))
    outcome = kit.apply("project.remove", project="demos/laplace_square")
    assert outcome.ok() and not demo(root).exists() and kit.tree(root / ".trash" / outcome.to) == before
    back = ("project.restore", {"trashed": outcome.to}, ["name"])
    assert [a for a in called(outcome.next) if a[0] == "project.restore"] == [back]
    assert called(t.restore for t in kit.run("project.list", trash=True).trash) == [back]
    with kit.refused(UsageError, "in-demos"):
        kit.planned("project.restore", trashed=outcome.to)
    assert kit.apply("project.restore", trashed=outcome.to, name="mine").ok() and kit.tree(root / "mine") == before


def test_a_job_launched_on_another_host_holds_the_project_and_its_address_never_moves(root):
    """Fails if a job launched on another host that shares this home, whose start has no end record —
    which cannot be asked from here whether it still runs, and is never asked here, though the process
    its start names has ended here, so it gets no word — lets the project be renamed, or has its
    address relocated or forgotten by a move here (jobs.md § 5.1, rules 3–4; § 5.4; projects.md § 7:
    `held`)."""
    kit.apply("project.new", name="first", source="laplace_square")
    own = process.identify(os.getpid())
    ended = process.Identity(own.pid, own.start + 1, own.boot)          # a process that has ended here
    job = job_folder(root / "first")
    persist.write_json(job / kit.files().numbered("start", 1), runs.RunStarted(
        time="2026-01-01T00:00:00+00:00", host=f"{dirs.host()}-not", pid=ended.pid, start=ended.start,
        boot=ended.boot).model_dump(mode="json", exclude_none=True))
    there = addresses.JobAddress(id="elsewhere-41822", how="background", host=f"{dirs.host()}-not",
                                 job=runs.RunJob.of(f"{dirs.host()}-not", ended), folder=str(job),
                                 time="2026-01-01T00:00:00+00:00")
    addresses.write(there)
    assert states()["first"] == (None, "in_job")
    with kit.refused(Refused, "job-running", "first") as caught:
        kit.planned("project.rename", project="first", new="second")
    assert "job.cancel" not in {n.call.operation for n in caught.value.next if n.call}   # none here can stop it
    assert kit.apart(caught.value.sentence, "jobs") == [str(job), f"{dirs.host()}-not"]   # each its own value
    assert addresses.moved(kit.ctx(), root / "first", root / "second") == [] and \
        addresses.find(there.id).value == there
    assert addresses.moved(kit.ctx(), root / "first", root / ".trash" / "first", True) == [] and \
        addresses.find(there.id).value == there


def test_a_project_moved_to_the_trash_forgets_another_hosts_ended_job_and_its_outcome_names_it(root):
    """Fails if `project remove` keeps the address of an ended job launched on another host that shares
    this home — its start record naming that host, its end record written — or its outcome names as
    forgotten a job whose address it kept (jobs.md § 5.4: "For a folder moved to the trash, it forgets
    the address instead"; "Once its start has its end record … the job has ended, and reads so here as
    there"; docs/README.md § 3.2, T7)."""
    kit.apply("project.new", name="first", source="laplace_square")
    job = job_folder(root / "first")
    there = runs.RunJob(host="node-a", pid=41822, start=1, boot="node-a-boot")
    runs.write(job / kit.files().numbered("start", 1), runs.RunStarted(
        time="2026-01-01T00:00:00+00:00", host=there.host, pid=there.pid, start=there.start, boot=there.boot))
    runs.write(job / kit.files().numbered("end", 1), runs.JobEnded(time="2026-01-01T01:00:00+00:00", status=0))
    addresses.write(addresses.JobAddress(id=there.id, how="background", host=there.host, job=there, folder=str(job),
                                         time="2026-01-01T00:00:00+00:00"))
    outcome = kit.apply("project.remove", project="first")
    assert outcome.ok() and addresses.listing() == []           # gone from what `job list` reads
    assert outcome.jobs == [there.id]


def test_a_job_going_in_a_demos_old_copy_of_its_runs_holds_the_demo(root):
    """Fails if a job still going in an old copy of a demo's run folders — moved aside into
    `replaced/` by the demo's replacement, and started there by hand — leaves the demo's folder
    free, or its `job cancel` names another folder than the job's there (projects.md § 4: "So a job
    going in an old copy of a run folder is found as one in `runs/` is, and its project's folder is
    `in_job`"; jobs.md § 5.4: "in the folder's `runs/` and in each old copy under `replaced/`")."""
    kit.apply("project.demos", names=["laplace_square"])
    job = job_folder(demo(root)).relative_to(demo(root))
    kit.rewrite(demo(root) / "project.toml", 'description', '# mine\ndescription')
    (row,) = kit.apply("project.demos", names=["laplace_square"]).demos
    moved = Path(row.aside) / job
    kit.job_going(moved)
    (listed,) = [p for p in kit.run("project.list").projects if p.name == "demos/laplace_square"]
    assert listed.state == "in_job"
    assert ("job.cancel", {"job": str(moved)}, []) in called(listed.actions)


def test_remove_then_restore_round_trips_through_the_trash(root):
    """Fails if `project remove` deletes anything, puts the project anywhere but
    `.trash/<flat name>-<moment>/`, keeps an ended job's address, lists the entry other than under
    `--trash`; or `project restore` does not bring it back whole, under its name or `--as`'s, or
    takes an entry the trash does not hold (projects.md § 7; jobs.md § 5.4: forgotten for the trash)."""
    kit.apply("project.new", name="group/first", source="laplace_square")
    before = kit.tree(root / "group" / "first")
    job = ended_in(root / "group" / "first")
    outcome = kit.apply("project.remove", project="group/first")
    entry = root / ".trash" / outcome.to
    assert outcome.ok() and not (root / "group" / "first").exists() and kit.tree(entry) == before
    assert outcome.to.startswith("group.first-") and clock.NAME.fullmatch(outcome.to.split("-", 1)[1])
    assert not addresses.find(job.id).there
    assert "group/first" not in states()
    listed = kit.run("project.list", trash=True)
    trashed = listed.trash
    assert [(t.entry, t.name) for t in trashed] == [(outcome.to, "group/first")]
    assert trashed[0].removed == clock.stamp(clock.from_name(outcome.to.split("-", 1)[1]))
    assert called([trashed[0].restore]) == [("project.restore", {"trashed": outcome.to}, [])]
    assert kit.apply("project.restore", trashed=outcome.to).ok() and kit.tree(root / "group" / "first") == before
    second = kit.apply("project.remove", project="group/first").to
    assert kit.apply("project.restore", trashed=second, name="back").ok() and kit.tree(root / "back") == before
    with kit.refused(UsageError, "no-such-trashed", second):
        kit.planned("project.restore", trashed=second)


# ------------------------------------------------------------------ archive

def zipped(op, outcome) -> zipfile.ZipFile:
    """The zip an archive's outcome is, made as it is read, as a surface takes it (api.md § 2.3)."""
    data = b"".join(op.stream(outcome))
    assert len(data) == outcome.size
    return zipfile.ZipFile(io.BytesIO(data))


def test_an_archive_is_stored_its_size_exact_and_it_holds_what_the_person_put_in_the_project(root, tmp_path):
    """Fails if `project archive` leaves out a file the person put anywhere in the project, takes
    femkit's or a run's folders without `--with-runs` or `.femkit/` with it, compresses a file,
    makes a zip whose length is not its plan's, keeps a link whose target lies outside the project
    unnamed, stores one inside the project other than as a link, or writes the zip into femkit's
    home (projects.md § 7: "`project archive`"; core.md § 4: `zip_stream`)."""
    kit.apply("project.new", name="first", source="laplace_square")
    folder = root / "first"
    (folder / "notes.txt").write_text("a stray, mine\n")
    for rel in ("runs/s/x.txt", "cases/s/case.json", ".femkit/view.json"):
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_text("x")
    (folder / "custom").mkdir()
    os.symlink("/etc/hostname", folder / "custom" / "outside")
    os.symlink("../project.toml", folder / "custom" / "inside")
    op, plan, c = kit.planned("project.archive", project="first")
    outcome = op.apply(plan, c)
    assert outcome.ok() and outcome.size == plan.holds["size"]
    assert not [p for p in dirs.home().rglob("*") if p.suffix == ".zip"]       # nothing written into femkit's home
    zipped_ = zipped(op, outcome)
    names = zipped_.namelist()
    assert "first/notes.txt" in names and "first/custom/inside" in names and not [n for n in names if "/runs/" in n
                                                                                   or "/cases/" in n or ".femkit" in n]
    assert {i.compress_type for i in zipped_.infolist()} == {zipfile.ZIP_STORED} and zipped_.testzip() is None
    assert zipped_.read("first/custom/inside") == b"../project.toml"
    assert zipped_.read("first/notes.txt") == b"a stray, mine\n"
    assert [r.left for r in outcome.left] == [".femkit/", "cases/", "runs/", "custom/outside"]
    assert "--exclude=/runs/" in outcome.rsync.shell
    op, plan, c = kit.planned("project.archive", project="first", with_runs=True)
    names = zipped(op, op.apply(plan, c)).namelist()
    assert "first/runs/s/x.txt" in names and "first/cases/s/case.json" in names and ".femkit" not in str(names)


def test_an_archive_leaves_a_running_run_out_whole(root):
    """Fails if `project archive --with-runs` takes a run still going, or does not name it among what
    it leaves out (projects.md § 7: "A run still going is left out whole, and named in the plan and
    the outcome")."""
    kit.apply("project.new", name="busy", source="laplace_square")
    job = running_in(root / "busy")
    run = root / "busy" / "runs" / "s" / "local" / "solve" / "a" / kit.files().run_name(1)
    run.mkdir(parents=True)
    (run / kit.files().name("started")).write_text("{}\n")
    (run / "log").write_text("going\n")
    persist.write_toml(job / kit.files().name("request"), {
        "name": "x", "stages": ["../../solve/a"], "resources": {"ranks": 1, "threads": 1, "gpus": 0}})
    op, plan, c = kit.planned("project.archive", project="busy", with_runs=True)
    outcome = op.apply(plan, c)
    assert not [n for n in zipped(op, outcome).namelist() if run.name in n]
    assert f"runs/s/local/solve/a/{run.name}/" in [r.left for r in outcome.left]


def test_a_file_grown_since_the_archive_was_planned_goes_in_cut_and_the_log_names_it(root):
    """Fails if a file longer when it is read than when the plan measured it ends the zip, or goes in
    other than cut at its measured size — the zip's length then not its plan's — or if the
    operation's log does not name it with that size (projects.md § 7: "sent cut at its measured
    size"; core.md §§ 4, 6: `zip_stream`, the `cut` record; api.md § 2.3)."""
    kit.apply("project.new", name="first", source="laplace_square")
    notes = root / "first" / "custom" / "notes.txt"
    notes.parent.mkdir()
    notes.write_text("as it was\n")
    op, plan, c = kit.planned("project.archive", project="first")
    outcome = op.apply(plan, c)
    with notes.open("a") as grows:                             # a file growing at its end, as a log does
        grows.write("and more\n")
    archive = zipped(op, outcome)                              # whole, its length the plan's
    assert archive.testzip() is None and archive.read("first/custom/notes.txt") == b"as it was\n"
    cuts = [e for e in eventlog.EventLog.of(Path(outcome.log)).events() if e["kind"] == "cut"]
    assert [(e["file"], e["measured"]) for e in cuts] == [(str(notes), len(b"as it was\n"))]


def test_the_command_line_streams_the_archive_into_its_own_to_never_over_a_file(root, tmp_path):
    """Fails if the command line archives without `--to`, writes the zip anywhere but `--to`, over
    a file there or inside the project it archives — refused, `to-inside`, naming a place outside
    it — needs `--to` for `--dry-run`, leaves a part of a zip at `--to` when a file changed since the
    plan, or if the request itself takes a destination: `to` is the command line's alone (api.md
    §§ 2.3, 4.2; projects.md § 7)."""
    kit.apply("project.new", name="first", source="laplace_square")
    cli = build(registry.operations())
    missing = CliRunner().invoke(cli, ["project", "archive", "--project", "first", "--yes", "--json"])
    assert missing.exit_code == 2 and json.loads(missing.stdout)["code"] == "to-missing"
    assert not operations_root("project.archive").exists()             # refused before anything is planned
    assert CliRunner().invoke(cli, ["project", "archive", "--project", "first", "--dry-run"]).exit_code == 0
    to = tmp_path / "first.zip"
    done = CliRunner().invoke(cli, ["project", "archive", "--project", "first", "--to", str(to), "--yes", "--json"])
    assert done.exit_code == 0, done.output
    outcome = json.loads(done.stdout)
    assert to.stat().st_size == outcome["size"] and zipfile.ZipFile(to).testzip() is None
    assert "first/project.toml" in zipfile.ZipFile(to).namelist()
    again = CliRunner().invoke(cli, ["project", "archive", "--project", "first", "--to", str(to), "--yes", "--json"])
    assert again.exit_code == 2 and json.loads(again.stdout)["code"] == "to-exists"
    inside = root / "first" / "custom" / "first.zip"
    within = CliRunner().invoke(cli, ["project", "archive", "--project", "first", "--to", str(inside), "--yes",
                                      "--json"])
    refusal = json.loads(within.stdout)
    assert within.exit_code == 2 and refusal["code"] == "to-inside" and not inside.exists()
    outside = Path(refusal["next"][0]["shell"].rsplit(" --to ", 1)[1]).expanduser()
    assert outside.name == "first.zip" and not outside.resolve().is_relative_to((root / "first").resolve())
    with kit.refused(UsageError, "invalid-request", "project.archive"):
        kit.planned("project.archive", project="first", to=str(tmp_path / "other.zip"))


# ------------------------------------------------------------------ upload

def described(data: bytes, name: str = "notes.txt") -> dict:
    return {"name": name, "size": len(data), "sha256": persist.digest(data)}


def uploaded(project: str, folder: str, data: bytes, name: str = "notes.txt", sent: bytes | None = None):
    op, plan, c = kit.planned("project.upload", project=project, folder=folder, file=described(data, name))
    return plan, op.apply(plan, c, upload=io.BytesIO(data if sent is None else sent))


def test_an_upload_is_planned_from_its_description_and_written_only_as_described(root):
    """Fails if `project upload` does not plan from the file's description alone, write the body
    streamed at apply into the folder picked, write one whose size or SHA-256 differs from its
    plan's, or replace a file there without saying so in its plan (projects.md § 7: "`project
    upload`"; api.md § 2.3: "An upload")."""
    kit.apply("config.set", key="web.upload_max_mb", value=["1"])
    kit.apply("project.new", name="first", source="laplace_square")
    plan, outcome = uploaded("first", "custom", b"mine\n")
    assert outcome.ok() and (root / "first" / "custom" / "notes.txt").read_bytes() == b"mine\n"
    assert (plan.holds["replaces"], outcome.replaces) == (False, False)
    plan = kit.planned("project.upload", project="first", folder="custom", file=described(b"again\n"))[1]
    assert plan.holds["replaces"] is True
    with kit.refused(Refused, "upload-differs", "custom/notes.txt"):
        uploaded("first", "custom", b"other\n", sent=b"other, but longer\n")
    assert (root / "first" / "custom" / "notes.txt").read_bytes() == b"mine\n"
    assert uploaded("first", "components/square", b"1,2\n", name="table.csv")[1].ok()
    assert uploaded("first", "custom", b"mine\n", name="_draft.txt")[1].ok()     # the rule of a file's path, § 6


def test_an_upload_into_no_folder_of_yours_or_by_a_bad_name_or_too_large_is_refused(root):
    """Fails if `project upload` takes a folder outside the project or not the person's, a name
    breaking a file's name rule, a file over `web.upload_max_mb` — its MB the core's one megabyte, the
    unit table's MiB — or with that limit unset (projects.md § 7: "What each refuses"; core.md § 11:
    "A megabyte has one meaning in femkit")."""
    kit.apply("project.new", name="first", source="laplace_square")
    with kit.refused(Unstated, "setting-unset", "web.upload_max_mb"):
        kit.planned("project.upload", project="first", folder="custom", file=described(b"x"))
    kit.apply("config.set", key="web.upload_max_mb", value=["1"])
    for folder in ("runs", "../other", ".femkit"):
        with kit.refused(UsageError, "not-a-folder-of-yours", folder):
            kit.planned("project.upload", project="first", folder=folder, file=described(b"x"))
    for name in (".hidden", "-x", "a/b", "components"):
        with kit.refused(UsageError, "bad-file-name", name):
            kit.planned("project.upload", project="first", folder=".", file=described(b"x", name))
    megabyte = 1024 * 1024        # the core's one megabyte, the unit table's MiB (core.md § 11)
    kit.planned("project.upload", project="first", folder="custom",
                file={"name": "big", "size": megabyte, "sha256": "0" * 64})
    with kit.refused(Refused, "too-large", "web.upload_max_mb"):
        kit.planned("project.upload", project="first", folder="custom",
                    file={"name": "big", "size": megabyte + 1, "sha256": "0" * 64})


def test_an_upload_over_a_parts_own_file_goes_through_project_save(root):
    """Fails if `project upload` replaces one of a part's own files itself, rather than refusing with
    `project save` of it — its impact shown first — as the next step (projects.md § 7: "a file that
    would replace one of a part's own files", `Refused` · `part-file`, next "`project save` of it,
    its impact shown first")."""
    kit.apply("config.set", key="web.upload_max_mb", value=["1"])
    kit.apply("project.new", name="first", source="laplace_square")
    for folder, name, address in [("studies", "potential_distribution.toml", "study:potential_distribution"),
                                  ("components/square", "geometry.py", "component:square@geometry.py")]:
        with kit.refused(Refused, "part-file", address) as caught:
            kit.planned("project.upload", project="first", folder=folder, file=described(b"x", name))
        assert [a.call.operation for a in caught.value.next] == ["project.save"]
