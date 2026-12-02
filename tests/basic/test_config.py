"""User configuration operations (config.md § 3)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests import kit
from tests.kit import apply, planned, refused, run
from femkit.config import probe, settings
from femkit.core import dirs
from femkit.core.operations import Context
from femkit.core.errors import UsageError
from femkit.core.persist import key_comments
from femkit.core.schema import DefinitionError
from femkit.definitions.catalogue import load_schedulers

# Every measured key given, so no measurement runs (basic tier).
GIVEN = {"cuda_architectures": ["80"], "mpi": ["mpirun", "-np", "{ranks}"]}


def init(**fields):
    return apply("config.init", **{**GIVEN, **fields})


def test_init_writes_each_key_directly_under_the_line_showing_it():
    """Fails if config init writes a key away from its help: appended at its table's end, where
    the next table's help stands (config.md § 3.2)."""
    init(projects="/data/projects", jobs=4, preamble=["module load x"], command="source activate")
    entries = key_comments(settings.config_file().read_text())
    shown = {e.path: e.line for e in entries if e.shown}
    written = {e.path: e.line for e in entries if not e.shown and not e.header}
    assert len(written) == 6 and all(line == shown[path] + 1 for path, line in written.items())


def test_init_adds_only_missing_keys_and_never_replaces_a_value():
    """Fails if re-running init replaces what a person set (config.md § 3.2)."""
    init(jobs=4)
    apply("config.set", key="build.jobs", value=["12"])
    outcome = init(jobs=2, preamble=["module load x"])
    rows = {r.key: r for r in outcome.rows}
    assert rows["build.jobs"].status == "kept" and rows["build.jobs"].value == 12
    assert rows["activation.preamble"].status == "added"
    assert settings.load(Context.from_process()).config.build.jobs == 12


@pytest.mark.parametrize("request_, refusal", [
    ({"key": "launch.mpi", "value": ["mpirun", "-np", "4"]}, ("invalid-value", "launch.mpi")),  # no {ranks}
    ({"key": "launch.mpirun", "value": ["mpirun"]}, ("invalid-request", "config.set")),         # no such key
], ids=["a launcher without {ranks}", "a key config.toml has not"])
def test_an_invalid_value_or_key_is_refused_before_anything_is_written(request_, refusal):
    """Fails if config set writes a value the model rejects, or takes a key the file has not —
    the key a closed set in its request's schema, as a form built from it shows (config.md § 3.1)."""
    with refused(UsageError, *refusal):
        planned("config.set", **request_)
    assert not settings.config_file().exists()


def test_a_value_is_given_as_words_typed_by_its_key_as_config_init_types_its_option():
    """Fails if config set takes its value otherwise than `config init` takes the key's option — a
    number's word written as text, a path's `~` not read, a list's words not each its item, a word in
    TOML's quotes read as TOML text — or writes a word its key does not take rather than refusing it
    about the key (config.md § 3.2: "It takes the value as `config init` takes its options: plain
    words, typed by the key's field")."""
    apply("config.set", key="build.jobs", value=["8"])
    apply("config.set", key="paths.projects", value=["~/projects"])
    apply("config.set", key="build.cuda_architectures", value=["80", "90"])
    held = settings.load(Context.from_process(), fresh=True).config
    assert (held.build.jobs, held.build.cuda_architectures) == (8, ["80", "90"])
    assert held.paths.projects == Path.home() / "projects"
    assert "jobs = 8\n" in settings.config_file().read_text()
    with refused(UsageError, "invalid-value", "build.jobs"):
        planned("config.set", key="build.jobs", value=["eight"])
    with refused(UsageError, "invalid-value", "paths.projects"):
        planned("config.set", key="paths.projects", value=['"/data/projects"'])


@pytest.mark.parametrize("request_, steps", [
    ({"key": "activation.command", "value": ["conda activat"]},
     [({"key": "activation.command", "value": [v]}, [])
      for v in ("conda activate", "mamba activate", "source activate")]),
    ({"key": "build.jobs", "value": ["eight"]}, [({"key": "build.jobs"}, ["value"])]),
], ids=["a word one letter short of a choice", "a word that is no number"])
def test_a_word_its_key_does_not_take_is_refused_the_right_value_or_each_form_its_next_step(request_, steps):
    """Fails if config set refuses a word its key's field does not take with no next step, or
    without each value that would do, closest first, where the refusal names them — a mistyped word
    on the command line being the common case (config.md § 3.2: "its next steps the command with
    each value that would do where the refusal names them, closest first … else each form of the
    command for the key"; core.md § 9: its next steps "say what to do")."""
    with refused(UsageError, "invalid-value", request_["key"]) as caught:
        planned("config.set", **request_)
    assert [(a.call.request, [f.field for f in a.fills]) for a in caught.value.next] == steps
    assert not settings.config_file().exists()


SET = {"key": "activation.preamble"}            # the step that sets the list: its value to fill
EMPTY = {"key": "activation.preamble", "no_preamble": True}   # the step that states it empty


@pytest.mark.parametrize("request_, steps", [
    ({"key": "build.jobs", "value": ["8", "16"]}, [{"key": "build.jobs"}]),
    ({"key": "paths.projects"}, [{"key": "paths.projects"}]),
    ({"key": "activation.preamble"}, [SET, EMPTY]),
    ({"key": "activation.preamble", "value": ["module load x"], "no_preamble": True}, [SET, EMPTY]),
    ({"key": "build.jobs", "no_preamble": True}, [{"key": "build.jobs"}]),
], ids=["two words for one value", "no words", "no words for a list", "words and the flag stating it empty",
        "the flag of another key"])
def test_a_value_in_a_form_its_key_does_not_take_is_refused_each_form_its_next_step(request_, steps):
    """Fails if config set writes, or guesses, a value given in a form its key does not take — two
    words for a key of one value, none at all, a list emptied by no words, the flag stating a list
    empty beside words or for another key — or refuses it otherwise than about the key, with each form
    of the command for the key as its next steps: its value to fill and, for a list whose field
    declares a flag stating it empty, that flag (config.md § 3.2: "Giving no words never empties a
    list … refused about the key (`invalid-value`), each form of the command for that key its next
    steps")."""
    with refused(UsageError, "invalid-value", request_["key"]) as caught:
        planned("config.set", **request_)
    assert [(a.call.request, [f.field for f in a.fills]) for a in caught.value.next] == [
        (step, [] if step.get("no_preamble") else ["value"]) for step in steps]
    assert not settings.config_file().exists()


def test_the_flag_stating_a_list_empty_sets_it_empty_its_plan_showing_it_first():
    """Fails if `config set KEY --no-preamble` does not set the list empty, or its plan does not show
    it empty before anything is written (config.md § 3.2: "a key whose field declares the flag that
    states it empty takes that flag, as `config init` does … its plan showing the list empty before
    consent")."""
    op, plan, c = planned("config.set", key="activation.preamble", no_preamble=True)
    assert [s.describe for s in plan.steps] == ["set activation.preamble: unset -> none"]
    assert not settings.config_file().exists()
    op.apply(plan, c)
    assert settings.load(Context.from_process(), fresh=True).config.activation.preamble == []


def test_config_writes_its_file_and_a_path_it_holds_from_home(tmp_path, monkeypatch):
    """Fails if `config set`, `config show` or `config path` writes, in the text a person reads, a
    path under the home folder otherwise than from `~` — the file it wrote or read, a path a key
    holds, a directory — or gives a program anything but the full path in its JSON (api.md § 4.4:
    "Paths under the home directory are written from `~`"; config.md §§ 2, 3.2)."""
    monkeypatch.setenv("HOME", str(tmp_path))
    file = settings.config_file()
    assert file.is_relative_to(tmp_path)
    said = apply("config.set", key="paths.projects", value=[str(tmp_path / "projects")]).text()
    assert said.endswith(f"in ~/{file.relative_to(tmp_path)}") and str(tmp_path) not in said
    shown = run("config.show")
    held = shown.model_dump(mode="json")
    assert held["file"] == str(file)
    assert {r["key"]: r["value"] for r in held["rows"]}["paths.projects"] == str(tmp_path / "projects")
    text = shown.text()
    assert f"read ~/{file.relative_to(tmp_path)}" in text and "~/projects" in text and str(tmp_path) not in text
    listed = run("config.path")
    assert {d.name: d.path for d in listed.folders}["config"] == str(dirs.config_dir())
    assert f"~/{dirs.config_dir().relative_to(tmp_path)}" in listed.text() and str(tmp_path) not in listed.text()


def test_what_a_keys_absence_blocks_names_only_commands_femkit_has():
    """Fails if what a key's absence means, as `config show` prints it, names a command femkit
    does not have — `job prepare`, not built yet — or an option that command does not take
    (config.md § 3.1: "its absence has the one consequence its field states"; api.md § 4.4)."""
    have = kit.commands()
    named = [span.split() for k in settings.keys() for span in re.findall(r"`([^`]+)`", k.unset)]
    assert named
    for words in named:
        command = next((tuple(words[:n]) for n in range(len(words), 0, -1) if tuple(words[:n]) in have), None)
        assert command is not None, words
        assert {w for w in words[len(command):] if w.startswith("-")} <= have[command], words


def test_show_says_where_each_value_came_from_or_what_its_absence_means():
    """Fails if show hides whether a key was set, or loses the unset rule (config.md § 3.2)."""
    init()
    rows = {r.key: r for r in run("config.show").rows}
    assert rows["build.cuda_architectures"].source == "config.toml"
    assert rows["activation.preamble"].source == "unset"
    assert rows["activation.preamble"].unset == settings.key("activation.preamble").unset


def test_show_carries_its_report_a_table_naming_each_key():
    """Fails if `config show`'s JSON lacks the report the page draws, or its table leaves out a
    key or the value the file holds (web.md § 7.6, api.md § 2.3)."""
    init()
    report = run("config.show").model_dump(mode="json")["report"]
    (table,) = [b for b in report["blocks"] if b["kind"] == "table"]
    rows = {row["key"]: row for row in table["rows"]}
    assert list(rows) == [k.dotted for k in settings.keys()]
    assert rows["build.cuda_architectures"]["value"] == "80"


def test_init_with_nothing_to_add_still_reports_kept_ignored_and_blocking_keys():
    """Fails if a run of init that adds nothing hides what it kept, a value it ignored, or
    that an unset preamble or activation command blocks jobs (config.md § 3.2)."""
    init(jobs=4)
    plan = planned("config.init", **GIVEN, jobs=2)[1]
    assert plan.steps == ()
    codes = {(i.code, i.subject) for i in plan.issues}
    assert ("key-kept", "build.jobs") in codes
    assert ("value-ignored", "build.jobs") in codes
    assert {("stated-unset", "activation.preamble"), ("stated-unset", "activation.command")} <= codes


def test_a_step_stating_what_the_person_alone_knows_asks_for_it_one_step_a_form():
    """Fails if a step that states a key only the person knows — how this machine enters an
    environment — writes the key's example as if it were their value (`--preamble 'module load
    mamba'`), or lists the alternatives of one key each as a step of its own (`--activation
    'source activate'`, `--activation 'conda activate'`, …), rather than one step for each form of
    the command, each asking for its value (workflow.md § 7: "never an example written as if it
    were theirs"; config.md § 3.2: "naming the options, one step for each form of the command")."""
    plan = planned("config.init", **GIVEN)[1]
    steps = {i.subject: i.next for i in plan.issues if i.code == "stated-unset"}
    preamble, command = steps["activation.preamble"], steps["activation.command"]
    assert [(s.call.request, [f.field for f in s.fills]) for s in preamble] == [({}, ["preamble"]),
                                                                                 ({"no_preamble": True}, [])]
    (asking,) = command
    assert (asking.call.request, [f.field for f in asking.fills]) == ({}, ["command"])
    for key, step in (("activation.preamble", preamble[0]), ("activation.command", asking)):
        example = settings.key(key).example
        assert all(str(v) not in step.command for v in (example if isinstance(example, list) else [example]))


def test_a_settings_next_step_links_the_place_in_the_manual_its_key_states():
    """Fails if the value a next step asks for a setting — `config init`'s option, `config set`'s
    value — carries a help without the place in the manual its key states, `manual`, or with another
    (web.md § 7.1: "a help of a field or a key links the manual only where its field states its own
    place there"; core.md § 2: "a settings key's request field carries its key's")."""
    from femkit.core import view
    seen = 0
    for dotted in ("activation.preamble", "paths.projects"):
        place = view.Chapter.of(settings.key(dotted).extras["manual"])
        for step in (*settings.options([dotted]), *settings.setting([dotted])):
            for fill in step.fills:
                assert fill.help.manual == place, (dotted, step.call.request)
                seen += 1
    assert seen == 4


@pytest.mark.parametrize("text", [
    "[build\n",                              # not TOML
    "[build]\njobs = 0\n",                   # a value the model rejects
    '[build]\njobs = "8"\n',                 # text where a number belongs
    '[paths]\nenvironments = "envs"\n',      # a place taken from the working directory
])
def test_a_broken_config_file_is_refused_naming_the_file(text):
    """Fails if a config.toml that does not load is used, coerced, or blamed on the
    request instead of refused naming the file (config.md § 2, § 3.1; core.md § 2)."""
    settings.config_file().parent.mkdir(parents=True, exist_ok=True)
    settings.config_file().write_text(text)
    with pytest.raises(DefinitionError) as caught:
        planned("config.set", key="launch.mpi", value=["mpirun", "-np", "{ranks}"])
    assert caught.value.file == str(settings.config_file())



def test_a_login_node_with_only_the_submit_command_is_detected_as_its_scheduler(tmp_path, monkeypatch,
                                                                                 tripwire_script):
    """Fails if a scheduler kind is detected only when every command it names is found
    (jobs.md § 9.2): a login node without `sacctmgr` would read as `local`. The stub
    logs to the tripwire log, so running it fails the test."""
    bin_dir = tmp_path / "login-node-bin"
    bin_dir.mkdir()
    submit = bin_dir / "sbatch"
    submit.write_text(tripwire_script)  # located, never run
    submit.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))
    kind, _why = probe.detect_scheduler(load_schedulers(kit.ctx().definitions))
    assert kind == "slurm"


def test_config_path_names_the_home_what_chose_it_each_folder_and_the_projects_root(tmp_path, monkeypatch):
    """Fails if `config path` names another home than femkit uses, or another reason for it than the
    one that chose it — `FEMKIT_HOME`, or the default under the home folder — leaves out a folder of
    the home, the runtime one among them, puts one outside it, or leaves out the projects root as
    config.toml states it (config.md § 2)."""
    given = run("config.path")
    assert (given.home, given.chosen, given.projects) == (str(dirs.home()), "FEMKIT_HOME", None)
    assert {f.name: f.path for f in given.folders} == {n: str(dirs.home() / p) for n, p in dirs.rule().folders.model_dump().items()}
    assert str(dirs.runtime_dir().parent) in {f.path for f in given.folders}
    monkeypatch.delenv("FEMKIT_HOME")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    apply("config.set", key="paths.projects", value=[str(tmp_path / "projects")])
    default = run("config.path")
    assert (default.home, default.chosen) == (str(tmp_path / "home" / ".local/share/femkit"), "default")
    assert default.projects == str(tmp_path / "projects")
    assert "config.toml" in {f.name: f for f in default.folders}["config"].entries


def test_a_settings_step_is_chosen_from_its_fields_declaration():
    """Fails if the step that states a key another command needs is chosen otherwise than by the
    key's field: `config init`, once, for the keys it asks for (`ask`) — `paths.projects` and the
    activation among them — and `config set`, its value to fill, for one it proposes but cannot here
    (`propose`), `launch.mpi` (config.md § 3.2: "a setting's next step is built in one place … its
    step is `config init` … a key `config init` proposes but cannot here … is `config set`")."""
    def said(keys):
        return [(a.call.operation, a.call.request, [f.field for f in a.fills]) for a in settings.steps(keys)]
    assert said(["paths.projects"]) == [("config.init", {}, [])]
    assert said(["activation.preamble", "activation.command"]) == [("config.init", {}, [])]
    assert said(["launch.mpi"]) == [("config.set", {"key": "launch.mpi"}, ["value"])]
    assert said(["activation.command", "build.cuda_architectures"]) == [
        ("config.init", {}, []), ("config.set", {"key": "build.cuda_architectures"}, ["value"])]


def test_a_settings_example_runs_as_typed_a_word_for_each_of_its_words():
    """Fails if the example `config set`'s value to fill carries, said beside its command, is not the
    words that set the key, typed as shown — a path in TOML's quotes, `'"/path/to/projects"'`, which
    the command takes with its quotes and refuses; a list as one word, `'80 90'`, a single item
    (config.md §§ 3.1–3.2; a next step runs as it is written, docs/README.md § 3.2, T7)."""
    import shlex
    for key, words in [("paths.projects", ["/path/to/projects"]), ("build.cuda_architectures", ["80", "90"]),
                       ("launch.mpi", ["mpirun", "-np", "{ranks}"])]:
        (step,) = settings.setting([key])
        said = shlex.split(str(step).rsplit("VALUE e.g. ", 1)[1])
        assert said == words, str(step)
        planned("config.set", key=key, value=said)


def test_a_settings_value_to_fill_takes_the_words_its_key_takes():
    """Fails if `config set`'s value to fill does not say what the key takes as words — exactly one for
    a key of one value, one or more for a list, each one of the key's choices where it has them — so
    the page would ask a list key for one text, one value for several, or a choice as any text
    (web.md § 7.2: "the words a key takes in `config set`, one, or one for each item of a list";
    config.md § 3.2)."""
    def fragment(key):
        (fill,) = settings.setting([key])[0].fills
        return fill.json_schema
    words = {"type": "array", "items": {"type": "string"}, "minItems": 1}
    assert fragment("launch.mpi") == words
    assert fragment("build.jobs") == {**words, "maxItems": 1}
    assert fragment("activation.command") == {**words, "maxItems": 1, "items": {
        "type": "string", "enum": ["source activate", "conda activate", "mamba activate"]}}
