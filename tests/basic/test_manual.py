"""The user manual held to femkit (docs/README.md § 3.1, M4; testing.md § 3): every example a
chapter marks as run prints what the chapter shows, run as the person types it — through the
`femkit` command, in the folder the session is in, in the chapter's order, in one session with a
home folder and a projects root of its own; every command and option a code block of the manual names is one femkit
has; every command femkit has is in a code block of the manual; every link of the manual resolves.
How a chapter marks what runs, and the three things of femkit's output it shows otherwise than
printed, each because it differs between two runs — a moment femkit prints among them, compared as
a name — are tools/manual.py's docstring."""

from __future__ import annotations

import difflib
import os
import re

import pytest

from tests import kit
from tools import manual

CHAPTERS = manual.chapters()


def named(words: list[str]) -> tuple[tuple[str, ...] | None, str | None]:
    """The command ``words`` name — none for a group's or femkit's own `--help` — and what is
    wrong with them: a command femkit lacks, or an option its command does not take."""
    every = kit.commands()
    path: tuple[str, ...] = ()
    for word in words:
        if not any(c[:len(path) + 1] == (*path, word) for c in every):
            break
        path = (*path, word)
        if path in every:
            break
    rest = words[len(path):]
    if path not in every:
        if rest in ([], ["--help"]) and any(c[:len(path)] == path for c in every):
            return None, None
        return None, f"`{' '.join(words)}` names no command of femkit's"
    unknown = [w for w in rest if w.startswith("-") and w.split("=")[0] not in every[path]]
    return path, (f"`{' '.join(path)}` takes no {', '.join(unknown)}" if unknown else None)


def typed() -> list[tuple[str, int, str, list[str]]]:
    """Every femkit command a code block of the manual names: its file, its line, the line, and
    its words after `femkit`."""
    return [(path.name, n, line, words) for path in manual.documents()
            for n, line in manual.shell_lines(path) for words in manual.commands(line)]


@pytest.mark.parametrize("chapter", CHAPTERS, ids=[c.stem for c in CHAPTERS])
def test_every_example_prints_what_the_manual_shows(chapter):
    """Fails if an example a chapter marks as run — each typed line of a console block, run in the
    chapter's order in one session, the files the story writes or changes changed between them —
    prints other than the chapter shows under it, a moment it prints among them — one moment the
    chapter shows under two names, or two under one, as a trash entry's name its removal and the
    trash's list would give apart — or cannot run as the chapter writes it (docs/README.md § 3.1,
    M4: "Every example marked as run is run by the basic tests in a temporary projects root, in its
    chapter's order, and must print what the manual shows")."""
    ran = manual.run(chapter, dict(os.environ))
    assert ran, f"{chapter.name} runs no example"
    wrong = [e for e in ran if not manual.same(e)]
    assert not wrong, "\n\n".join(
        f"{e.file.name}:{e.line}: $ {e.typed}\n" + "\n".join(
            difflib.unified_diff(e.shown, e.written, "the manual shows", "femkit prints", lineterm=""))
        for e in wrong)


def test_every_command_and_option_the_manual_names_is_one_femkit_has():
    """Fails if a code block of the manual — a typed line of a console block, or a line of a bash
    block, the install script's verb read as the `env` command it forwards to — names a command
    femkit does not have, or an option its command does not take (docs/README.md § 3.1, M4:
    "every command and option the manual names exists")."""
    wrong = [f"{name}:{n}: {problem}" for name, n, line, words in typed() if (problem := named(words)[1])]
    assert not wrong, "\n".join(wrong)


def test_every_command_femkit_has_appears_in_the_manual():
    """Fails if a command femkit's command line has is named in no code block of the manual, so a
    new command without its place in the manual is seen (docs/README.md § 3.1, M4: "every command
    femkit has appears in it")."""
    shown = {path for _, _, _, words in typed() if (path := named(words)[0])}
    missing = sorted(" ".join(c) for c in set(kit.commands()) - shown)
    assert not missing, "in no code block of docs/manual/: " + ", ".join(missing)


def test_every_link_in_the_manual_resolves():
    """Fails if a link of the manual, outside its code, names a file of the repository that is not
    there, or a section by a `#` anchor, which a heading's change breaks unseen (docs/README.md
    § 3.1, M4: "every link resolves"; § 2, D6)."""
    wrong = []
    for path in manual.documents():
        for n, target in manual.links(path):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target):  # another site: not this repository's
                continue
            if "#" in target:
                wrong.append(f"{path.name}:{n}: {target} names a section by its anchor; name it in plain text (D6)")
            elif not (path.parent / target).exists():
                wrong.append(f"{path.name}:{n}: {target} is not there")
    assert not wrong, "\n".join(wrong)


def test_a_typed_femkit_line_runs_through_the_femkit_command_in_any_folder(tmp_path):
    """Fails if the manual's runner cannot run a typed `femkit …` line, or runs it other than
    through a `femkit` command — the one `env bootstrap` writes, filled by its one filler,
    `launcher_text` — that runs femkit from the checkout in whatever folder the session is in, even
    one holding a `femkit` folder of the person's own, as the person's does (docs/README.md § 3.1,
    M4; envs.md § 8.3)."""
    chapter = tmp_path / "1-story.md"
    chapter.write_text("```console\n$ femkit --help\n```\n\n"
                       "<!-- write ~/elsewhere/femkit/__main__.py -->\n```python\nprint('not femkit')\n```\n\n"
                       "```console\n$ cd ~/elsewhere\n$ femkit --help\n```\n", encoding="utf-8")
    ran = manual.run(chapter, dict(os.environ))
    assert ran[0].printed[:1] == ["Usage: femkit [OPTIONS] COMMAND [ARGS]..."], "\n".join(ran[0].printed)
    assert ran[-1].printed == ran[0].printed, "\n".join(ran[-1].printed)


def test_a_moment_is_one_name_and_a_line_types_back_the_one_femkit_printed(tmp_path):
    """Fails if the manual's runner runs a line that types back a moment the chapter shows with that
    moment as written, not the one femkit printed in this run — so no example could type back a log
    folder or a trash entry — or compares a moment femkit prints as any time, so a chapter could
    show two moments under one name and pass, or writes an example back with the run's moments in
    place of the chapter's (docs/README.md § 3.1, M4)."""
    one, two = "20000101T000000.000001Z", "20000101T000000.000002Z"
    first, second = "femkit config set paths.projects ~/p --yes", "femkit config set build.jobs 2 --yes"
    chapter = tmp_path / "1-story.md"
    chapter.write_text(f"```console\n$ {first}\n[config set] logs in ~/.local/share/femkit/state/operations/config/"
                       f"{one}\n$ ls ~/.local/share/femkit/state/operations/config/{one}\n$ {second}\n```\n",
                       encoding="utf-8")
    ran = manual.run(chapter, dict(os.environ))
    assert ran[1].printed and not any("No such file" in line for line in ran[1].printed), "\n".join(ran[1].printed)

    a, b = ran[0].printed, ran[2].printed
    as_shown = lambda lines, moment: [manual.STAMP.sub(moment, line) for line in lines]  # noqa: E731

    def judged(*examples: tuple[list[str], list[str]]) -> list[manual.Example]:
        moments, out = manual.Moments(), []
        for shown, printed in examples:
            out.append(manual.Example(chapter, 0, "", shown, 0, 0, printed))
            moments.ran(out[-1])
        return out

    agrees = judged((as_shown(a, one), a), (as_shown(b, two), b))
    assert all(manual.same(e) for e in agrees), "\n".join(agrees[1].shown_named + agrees[1].printed_named)
    assert agrees[1].written == as_shown(b, two)                    # written back with the chapter's moment
    disagrees = judged((as_shown(a, one), a), (as_shown(b, one), b))
    assert not manual.same(disagrees[1]), "\n".join(disagrees[1].shown_named + disagrees[1].printed_named)


def test_a_moment_keeps_its_form_and_a_typed_moment_the_column_it_came_from(tmp_path):
    """Fails if the manual's runner names a moment femkit prints as a time to read — `project list
    --trash`'s `removed` — as it names a moment in a name, so a chapter showing it in the other form
    passes and is written back in that form, or runs a line typing back a moment in a name with the
    moment femkit printed as a time to read at that number — a restore typing the `removed` column
    in place of the entry, refused (docs/README.md § 3.1, M4: "must print what the manual shows")."""
    entry, removed = "20261130T220200.353455Z", "2026-11-30T22:02:00+00:00"
    one, two = "20000101T000000.000001Z", "20000101T000000.000002Z"
    moments = manual.Moments()
    listed = manual.Example(tmp_path / "1-story.md", 0, "", [f"thin-{one}  thin  {two}"], 0, 0,
                            [f"thin-{entry}  thin  {removed}"])
    moments.ran(listed)
    assert not manual.same(listed), "\n".join(listed.shown_named + listed.printed_named)
    assert listed.written == [f"thin-{one}  thin  {removed}"]       # written back in the form femkit printed
    assert moments.typed(f"femkit project restore --trashed thin-{one}", "1-story.md:2") == \
        f"femkit project restore --trashed thin-{entry}"
    assert removed not in moments.typed(f"femkit project restore --trashed thin-{two}", "1-story.md:3")


def test_a_session_gives_femkit_the_home_folders_default_home_whatever_the_shell_set(tmp_path):
    """Fails if a chapter's session lets the shell it was started from choose femkit's home — a
    `FEMKIT_HOME` of a test's or the person's, so the examples would print another place than the
    person's femkit does (config.md § 2: the manual's tool gives each session a home folder of its
    own, `FEMKIT_HOME` unset; testing.md § 2.1)."""
    chapter = tmp_path / "1-story.md"
    chapter.write_text("```console\n$ femkit config path\n```\n", encoding="utf-8")
    shell = {**os.environ, "FEMKIT_HOME": str(tmp_path / "elsewhere")}
    (ran,) = manual.run(chapter, shell)
    assert ran.printed[:1] == ["[config path] femkit's home: ~/.local/share/femkit   # chosen by its default place"], \
        "\n".join(ran.printed)
    assert not (tmp_path / "elsewhere").exists()
