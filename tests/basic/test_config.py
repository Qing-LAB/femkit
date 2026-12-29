"""User configuration operations."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests import kit
from tests.kit import apply, planned, refused, run
from femkit import registry
from femkit.config import probe, settings
from femkit.core import dirs
from femkit.core.help import Chapter
from femkit.core.operations import Context
from femkit.core.errors import UsageError
from femkit.core.persist import key_comments
from femkit.core.schema import DefinitionError
from femkit.definitions import catalogue

# Every measured key given, so no measurement runs (basic tier).
GIVEN = {"cuda_architectures": ["80"]}


def init(**fields):
    return apply("config.init", **{**GIVEN, **fields})


def test_init_writes_each_key_directly_under_the_line_showing_it():
    """Fails if config init writes a key away from its help: appended at its table's end, where
    the next table's help stands."""
    init(projects="/data/projects", jobs=4, preamble=["module load x"], command="source activate")
    entries = key_comments(settings.config_file().read_text())
    shown = {e.path: e.line for e in entries if e.shown}
    written = {e.path: e.line for e in entries if not e.shown and not e.header}
    assert len(written) == 5 and all(line == shown[path] + 1 for path, line in written.items())


def test_init_adds_only_missing_keys_and_never_replaces_a_value():
    """Fails if re-running init replaces what a person set, or reports a key it kept or added
    otherwise."""
    init(jobs=4)
    apply("config.set", key="build.jobs", value=["12"])
    outcome = init(jobs=2, preamble=["module load x"])
    rows = {r.key: r for r in outcome.rows}
    assert rows["build.jobs"].status == "kept" and rows["build.jobs"].value == 12
    assert rows["activation.preamble"].status == "added"
    assert settings.load(Context.from_process()).config.build.jobs == 12


def test_a_value_is_given_as_words_typed_by_its_key_as_config_init_types_its_option():
    """Fails if config set takes its value otherwise than `config init` takes the key's option — a
    number's word written as text, a path's `~` not read, a list's words not each its item, a word in
    TOML's quotes read as TOML text — or writes a word its key does not take rather than refusing it
    about the key."""
    apply("config.set", key="build.jobs", value=["8"])
    apply("config.set", key="paths.projects", value=["~/projects"])
    apply("config.set", key="build.cuda_architectures", value=["80", "90"])
    held = settings.load(Context.from_process(), fresh=True).config
    assert (held.build.jobs, held.build.cuda_architectures) == (8, ["80", "90"])
    assert held.paths.projects == Path.home() / "projects"
    import tomllib
    assert tomllib.loads(settings.config_file().read_text())["build"]["jobs"] == 8      # a number, not its word
    with refused(UsageError, "invalid-value", "build.jobs"):
        planned("config.set", key="build.jobs", value=["eight"])
    with refused(UsageError, "invalid-value", "paths.projects"):
        planned("config.set", key="paths.projects", value=['"/data/projects"'])


SET = {"key": "activation.preamble"}            # the step that sets the list: its value to fill
EMPTY = {"key": "activation.preamble", "no_preamble": True}   # the step that states it empty


@pytest.mark.parametrize("request_, steps", [
    ({"key": "build.jobs", "value": ["8", "16"]}, [{"key": "build.jobs"}]),
    ({"key": "paths.projects"}, [{"key": "paths.projects"}]),
    ({"key": "activation.preamble"}, [SET, EMPTY]),
    ({"key": "build.jobs", "no_preamble": True}, [{"key": "build.jobs"}]),
    ({"key": "build.jobs", "value": ["eight"]}, [{"key": "build.jobs"}]),
], ids=["two words for one value", "no words", "no words for a list", "the flag of another key",
        "a word that is no number"])
def test_a_value_in_a_form_its_key_does_not_take_is_refused_each_form_its_next_step(request_, steps):
    """Fails if config set writes, or guesses, a value given in a form its key does not take — two
    words for a key of one value, none at all, a list emptied by no words, the flag stating a list
    empty for another key, a word its key's field does not take — or refuses it otherwise than about
    the key, with each form of the command for the key as its next steps: its value to fill and, for
    a list whose field declares a flag stating it empty, that flag. Words beside that flag are two
    options that contradict each other, which the request refuses (test_api.py)."""
    with refused(UsageError, "invalid-value", request_["key"]) as caught:
        planned("config.set", **request_)
    assert [(a.call.request, [f.field for f in a.fills]) for a in caught.value.next] == [
        (step, [] if step.get("no_preamble") else ["value"]) for step in steps]
    assert not settings.config_file().exists()


def test_the_flag_stating_a_list_empty_sets_it_empty_its_plan_showing_it_first():
    """Fails if `config set KEY --no-preamble` does not set the list empty, or writes anything before
    it is applied."""
    op, plan, c = planned("config.set", key="activation.preamble", no_preamble=True)
    assert not settings.config_file().exists()
    op.apply(plan, c)
    assert settings.load(Context.from_process(), fresh=True).config.activation.preamble == []


def test_config_gives_a_program_the_full_path_and_a_person_a_path_from_home(tmp_path, monkeypatch):
    """Fails if `config show` or `config path` gives a program anything but the full path in its JSON
    — the file it read, a path a key holds, a directory — or if the one writer of a path a person
    reads, `text.path`, writes one under the home folder otherwise than from `~`, so it no longer
    reads back as that path."""
    from femkit.core import text
    monkeypatch.setenv("HOME", str(tmp_path))
    file = settings.config_file()
    assert file.is_relative_to(tmp_path)
    apply("config.set", key="paths.projects", value=[str(tmp_path / "projects")])
    held = run("config.show").model_dump(mode="json")
    assert held["file"] == str(file)
    assert {r["key"]: r["value"] for r in held["rows"]}["paths.projects"] == str(tmp_path / "projects")
    listed = run("config.path")
    assert {d.name: d.path for d in listed.folders}["config"] == str(dirs.config_dir())
    shown = Path(text.path(file))
    assert not shown.is_absolute() and shown.expanduser() == file


def test_show_says_where_each_value_came_from_or_what_its_absence_means():
    """Fails if show hides whether a key was set, loses the unset rule, or leaves out of the report
    it carries — the table the page draws — a key or the value the file holds."""
    init()
    shown = run("config.show")
    rows = {r.key: r for r in shown.rows}
    assert rows["build.cuda_architectures"].source == "config.toml"
    assert rows["activation.preamble"].source == "unset"
    assert rows["activation.preamble"].unset == settings.key("activation.preamble").unset
    (table,) = [b for b in shown.model_dump(mode="json")["report"]["blocks"] if b["kind"] == "table"]
    held = {row["key"]: row for row in table["rows"]}
    assert list(held) == [k.dotted for k in settings.keys()] and held["build.cuda_architectures"]["value"] == "80"


def test_a_step_stating_what_the_person_alone_knows_asks_for_it_one_step_a_form():
    """Fails if a step that states a key only the person knows — how this machine enters an
    environment — writes the key's example as if it were their value (`--preamble 'module load
    mamba'`), or lists the alternatives of one key each as a step of its own (`--activation
    'source activate'`, `--activation 'conda activate'`, …), rather than one step for each form of
    the command, each asking for its value."""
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
    value — carries a help without the place in the manual its key states, `manual`, or
    with another."""
    registry.operations()                # femkit's start: the verbs a settings step is built from, handed
    seen = 0
    for dotted in ("activation.preamble", "paths.projects"):
        place = Chapter.of(settings.key(dotted).extras["manual"])
        for step in (*settings.options([dotted]), *settings.setting([dotted])):
            for fill in step.fills:
                assert fill.help.manual == place, (dotted, step.call.request)
                seen += 1
    assert seen == 4


@pytest.mark.parametrize("text", [
    "[build\n",                              # not TOML
    "[build]\njobs = 0\n",                   # a value the model rejects
    '[build]\njobs = "8"\n',                 # text where a number belongs
    '[paths]\nenvironments = "envs"\n',      # a key config.toml has not
])
def test_a_broken_config_file_is_refused_naming_the_file(text):
    """Fails if a config.toml that does not load is used, coerced, or blamed on the
    request instead of refused naming the file."""
    settings.config_file().parent.mkdir(parents=True, exist_ok=True)
    settings.config_file().write_text(text)
    with pytest.raises(DefinitionError) as caught:
        planned("config.set", key="build.jobs", value=["8"])
    assert caught.value.file == str(settings.config_file())



def test_a_login_node_with_only_the_submit_command_is_detected_as_its_scheduler(tmp_path, monkeypatch,
                                                                                 tripwire_script):
    """Fails if a scheduler kind is detected only when every command it names is
    found: a login node without `sacctmgr` would read as `local`. The stub logs to the
    tripwire log, so running it fails the test."""
    bin_dir = tmp_path / "login-node-bin"
    bin_dir.mkdir()
    submit = bin_dir / "sbatch"
    submit.write_text(tripwire_script)  # located, never run
    submit.chmod(0o755)
    monkeypatch.setenv("PATH", str(bin_dir))
    kind, _why = probe.detect_scheduler(catalogue.schedulers(kit.ctx()))
    assert kind == "slurm"


def test_config_path_names_the_home_what_chose_it_each_folder_and_the_projects_root(tmp_path, monkeypatch):
    """Fails if `config path` names another home than femkit uses, or another reason for it than the
    one that chose it — `FEMKIT_HOME`, or the default under the home folder — leaves out a folder of
    the home, the runtime one among them, puts one outside it, or leaves out the projects root as
    config.toml states it."""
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
    (`propose`), `build.cuda_architectures`."""
    registry.operations()                # femkit's start: the verbs a settings step is built from, handed
    def said(keys):
        return [(a.call.operation, a.call.request, [f.field for f in a.fills]) for a in settings.steps(keys)]
    assert said(["paths.projects"]) == [("config.init", {}, [])]
    assert said(["activation.preamble", "activation.command"]) == [("config.init", {}, [])]
    assert said(["build.cuda_architectures"]) == [("config.set", {"key": "build.cuda_architectures"}, ["value"])]
    assert said(["activation.command", "build.cuda_architectures"]) == [
        ("config.init", {}, []), ("config.set", {"key": "build.cuda_architectures"}, ["value"])]


def test_a_settings_example_is_the_words_that_set_its_key():
    """Fails if the example `config set`'s value to fill carries is not the words that set the key as
    `config set` takes them — a path in TOML's quotes, `'"/path/to/projects"'`, which the command
    takes with its quotes and refuses; a list as one word, `'80 90'`, a single item."""
    registry.operations()                # femkit's start: the verbs a settings step is built from, handed
    for key, words in [("paths.projects", ["/path/to/projects"]), ("build.cuda_architectures", ["80", "90"])]:
        (step,) = settings.setting([key])
        (fill,) = step.fills
        said = fill.example if isinstance(fill.example, list) else [fill.example]
        assert said == words, fill.example
        planned("config.set", key=key, value=said)


def test_a_settings_value_to_fill_takes_the_words_its_key_takes():
    """Fails if `config set`'s value to fill does not say what the key takes as words — exactly one for
    a key of one value, one or more for a list, each one of the key's choices where it has them — so
    the page would ask a list key for one text, one value for several, or a choice as
    any text."""
    registry.operations()                # femkit's start: the verbs a settings step is built from, handed
    def fragment(key):
        (fill,) = settings.setting([key])[0].fills
        return fill.json_schema
    words = {"type": "array", "items": {"type": "string"}, "minItems": 1}
    assert fragment("build.cuda_architectures") == words
    assert fragment("build.jobs") == {**words, "maxItems": 1}
    assert fragment("activation.command") == {**words, "maxItems": 1}
