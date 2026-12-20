"""The control environment's machine (envs.md § 2.4): its facts, read from its prefix — the one the
manager lists under its name, `femkit` (§ 3.1) — and their names for
`femkit/data/states/control.toml`, which `doctor` observes it by; its `femkit` command and the link
that puts it on a shell's path (§ 8.3) — the command's one source, which `launcher_text` fills, the
link's record, read and written here alone, and the part of `env bootstrap` that writes them
(`linking`, `write_link`); and the install script's data (`script_data`, § 8): all the script reads
of femkit's declarations, written as plain shell assignments.

The script runs before femkit can, so it judges the first three rules itself, by file tests; a
basic test holds its answers to the table's.
"""

from __future__ import annotations

import os
import shlex
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from pydantic import Field

from femkit.core import actions, commandline, dirs, locks, paths, persist, states, text
from femkit.core.errors import Refused, UsageError
from femkit.core.issues import Issue
from femkit.core.operations import Context
from femkit.core.schema import Model, render
from femkit.core.sentence import say
from femkit.definitions import catalogue
from femkit.definitions.groups import group_name
from femkit.envs import layout, requests, start
from femkit.envs.manager import VARIABLE, resolve

STAMP = "control.sha256"           # in the control prefix's records; written last by the install script
LINK_RECORD = "control.link"       # beside it: where `env bootstrap` linked the `femkit` command (envs.md § 8.3)
#: In the control prefix: the `femkit` command `env bootstrap` writes (§ 8.3).
LAUNCHER = layout.BIN / commandline.COMMAND
LAUNCHER_SOURCE = "launcher.sh"    # in femkit/data/: that command's one source, which `launcher_text` fills
#: Under the home folder: where `env bootstrap` links the `femkit` command where neither `--bin` nor
#: the link's record names a folder — one most shells put on their path once it exists (envs.md § 8.3).
LINK_FOLDER = Path(".local") / "bin"
#: How the `femkit` command and the install script's forward start femkit on the control Python:
#: isolated (envs.md § 5.5), its entry by its path in the checkout. The one home of both, filled
#: into launcher.sh and written into the script's data.
START_FLAGS = ("-I",)
ENTRY = Path("femkit") / "__main__.py"
COMMAND = f"{commandline.COMMAND} command"   # what bootstrap's plan and outcome call its part that writes and links it
SCRIPT_DATA = dirs.INSTALL_SCRIPT.with_name("install-env-data.sh")   # in the checkout: the install script's
                                                                     # data, which it sources by this name (§ 8)


#: The operation that lists the web servers running here, each holding the control environment
#: (web.md § 4): what the install script names when a running femkit holds the control lock (§ 8.2).
SERVERS = "serve.status"


def shell_word(value: str) -> str:
    """``value`` as one single-quoted shell word, each `'` in it written `'\\''`: always quoted, so the
    `femkit` command's text has one shape whatever its paths hold, which `doctor` holds a command to
    (`written`, envs.md § 8.3). Where nothing matches the text it writes, femkit quotes by
    `shlex.quote`, which leaves a plain word bare."""
    return "'" + value.replace("'", "'\\''") + "'"


def launcher_text(ctx: Context, checkout: Path, python: Path, manager: str) -> str:
    """The `femkit` command that runs femkit from ``checkout`` on ``python`` and hands it
    ``manager``, the package manager this run was handed (envs.md §§ 8.1, 8.3):
    femkit/data/launcher.sh with `{checkout}`, `{python}` and `{manager}` each replaced by a shell
    word, `{flags}` and `{entry}` by how femkit is started (`START_FLAGS`, `ENTRY`), `{variable}` by
    the variable that hands it (`manager.VARIABLE`), `{gone}` by the refusal of a checkout that is
    gone, in the command line's own words (`commandline.toml`), and `{sheds}` by what femkit's own process
    sheds of the shell, from process.toml's `femkit_sheds` (envs.md § 5.5) — the one filler:
    `env bootstrap` writes it, `doctor` reads it back by it."""
    source = catalogue.shipped(ctx.definitions / LAUNCHER_SOURCE)
    own = "\n".join(start.own_lines(catalogue.process(ctx)))
    words = catalogue.load(ctx).commandline.words
    gone = (render(words.refused, {"reason": "the femkit checkout $checkout is gone"}) + "\n"
            + render(words.next, {"sentence": f"{words.instead}, from its new place"})
            + f"\n    {dirs.install_command(dirs.INSTALL_SCRIPT)} bootstrap")
    return render(source, {"checkout": shell_word(str(checkout)), "python": shell_word(str(python)),
                           "manager": shell_word(manager), "flags": shlex.join(START_FLAGS),
                           "entry": shlex.quote(str(ENTRY)), "variable": VARIABLE, "gone": gone, "sheds": own})


def _array(name: str, words: list[str]) -> str:
    """The bash array ``name`` holding ``words``, each one shell word."""
    return f"{name}=({' '.join(shlex.quote(w) for w in words)})"


def _lines(name: str, lines: list[str]) -> list[str]:
    """The bash array ``name`` holding ``lines``, each a single-quoted word on a line of the file."""
    return [f"{name}=(", *(f"    {shell_word(line)}" for line in lines), ")"]


def script_data(ctx: Context) -> str:
    """The install script's data, `scripts/install-env-data.sh`: all the script reads of femkit's
    declarations, as plain bash assignments, so the script parses no TOML and no JSON — each item
    as envs.md § 8's one list names it. `femkit schema docs` writes it."""
    kinds = catalogue.managers(ctx)                    # in their `order`
    process = catalogue.process(ctx)
    schedulers = catalogue.schedulers(ctx).values()
    home = catalogue.home(ctx)
    words = catalogue.load(ctx).commandline.words
    group = group_name(requests.ENV_INSTALL.name)                  # by the one function (api.md § 6)
    changing = [commandline.verb_words(v.name)[-1] for v in actions.verbs()
                if v.effect != "reads" and group_name(v.name) == group]
    definitions = paths.definitions().relative_to(paths.checkout())
    records = layout.records(Path())
    out = ["# What scripts/install-env.sh reads of femkit's declarations (envs.md § 8), written by",
           "# `femkit schema docs` from them; a basic test fails when it is not what they give now.",
           "",
           "# The variable that hands femkit the manager found.",
           f"MANAGER_VARIABLE={shlex.quote(VARIABLE)}",
           "# The command group the script forwards to, and its verbs that change environments.",
           f"GROUP={shlex.quote(group)}",
           _array("CHANGING_VERBS", changing),
           "# The control environment: its name with the manager, the two lists it is made from, from the",
           "# checkout, and the paths in its prefix the script tests, writes or carries across a rebuild.",
           f"CONTROL_NAME={shlex.quote(catalogue.naming(ctx).control)}",
           _array("CONTROL_FILES", [str(f) for f in catalogue.control_files(definitions)]),
           f"CONTROL_PYTHON={shlex.quote(str(layout.PYTHON))}",
           f"CONTROL_STAMP={shlex.quote(str(records / STAMP))}",
           f"CONTROL_LINK_RECORD={shlex.quote(str(records / LINK_RECORD))}",
           f"CONTROL_COMMAND={shlex.quote(str(LAUNCHER))}",
           "# How femkit is started on the control Python, as the `femkit` command starts it: these flags,",
           "# then its entry, by its path in the checkout.",
           _array("START_FLAGS", list(START_FLAGS)),
           f"ENTRY={shlex.quote(str(ENTRY))}",
           "# femkit's home, for the control lock's place: <home>/<locks>/<lock>.",
           f"HOME_VARIABLE={shlex.quote(home.variable)}",
           f"HOME_DEFAULT={shlex.quote(home.default)}",
           f"HOME_LOCKS={shlex.quote(home.folders.locks)}",
           f"CONTROL_LOCK={shlex.quote(locks.lock_name(dirs.CONTROL))}",
           "# The line that lists the web servers running, each of which uses the control environment.",
           f"SERVERS={shlex.quote(actions.command(actions.verb(SERVERS)).command)}",
           "# The command line's own words for a refusal and the heading of its next steps: {reason} and",
           "# {sentence} are filled by the script; INSTEAD is the sentence of a refusal's next steps.",
           f"REFUSED={shlex.quote(words.refused)}",
           f"NEXT={shlex.quote(words.next)}",
           f"INSTEAD={shlex.quote(words.instead)}",
           "# Why a question is refused or ends: no terminal to ask on, nothing typed, a no.",
           f"NO_TERMINAL={shlex.quote(words.no_terminal)}",
           f"NO_ANSWER={shlex.quote(words.no_answer)}",
           f"DECLINED={shlex.quote(words.declined)}",
           "# The manager kinds, in their order; each kind's values at its index.",
           _array("KINDS", list(kinds)),
           _array("KIND_VARIABLE", [k.activate.executable for k in kinds.values()]),
           _array("KIND_ACTIVE", [k.activate.active for k in kinds.values()]),
           _array("KIND_ENVIRONMENT", [k.environment for k in kinds.values()])]
    for i, kind in enumerate(kinds.values()):
        out += [_array(f"KIND_{i}_LISTING", kind.listing), _array(f"KIND_{i}_CREATE", kind.create),
                _array(f"KIND_{i}_CHANNEL", kind.channel), _array(f"KIND_{i}_FROM_FILE", kind.from_file),
                _array(f"KIND_{i}_REMOVE", kind.remove), _array(f"KIND_{i}_CHANNELS_NAMED", kind.channels_named)]
    out += ["# The clean start every manager command begins from (envs.md § 5.1), a line each.",
            *_lines("CLEAN_START", start.lines(process, start.jobs(schedulers), start.functions(schedulers))),
            "# What femkit's own process sheds of the shell it is typed in (envs.md § 5.5), a line each.",
            *_lines("FEMKIT_SHEDS", start.own_lines(process))]
    return "\n".join(out) + "\n"


@dataclass(frozen=True)
class ControlFacts:
    """What is observed of the control environment (envs.md § 2.4), and its `femkit` command (§ 8.3)."""

    prefix: bool           # the manager lists the control environment, and its prefix is there
    environment: bool      # it holds the folder the named manager's kind marks an environment with
    python: bool           # its own python can be run
    stamp: str | None      # the stamp's text; None: no stamp
    digest: str | None     # the SHA-256 of channels.txt then control.txt, read beside a stamp
    launcher: bytes | None   # its `femkit` command's bytes (envs.md § 8); None: there is none
    written: bool          # that command is the one `env bootstrap` writes from this checkout for this prefix
    linked: bool           # the link its record names is a link to its `femkit` command (§ 8.3)
    link: Path | None = None   # where `env bootstrap` recorded it linked the command; None: no record


BINDING = states.Binding("control", {
    "prefix": lambda f: f.prefix,
    "environment": lambda f: f.environment,
    "python": lambda f: f.python,
    "stamp": lambda f: f.stamp is not None,
    "stamp_matches": lambda f: f.stamp is not None and f.stamp.strip() == f.digest,
    "command": lambda f: f.written,
    "linked": lambda f: f.linked,
}, values={"script": lambda f: dirs.install_command()}, reads=frozenset({"current"}))


def machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/control.toml` declares, bound to these facts (envs.md § 2.4)."""
    return catalogue.machine(ctx, BINDING)


def _record(where: Path) -> Path:
    """The link's record in the control prefix ``where``, beside the command (envs.md § 8.3)."""
    return layout.records(where) / LINK_RECORD


def link(where: Path) -> Path | None:
    """Where the link that puts `femkit` on a shell's path lies, as `env bootstrap` recorded it
    beside the command in the control prefix ``where`` — the one home of that place, its one line
    read here and written by `_recorded` (envs.md § 8.3); None where it recorded none."""
    held = persist.read_text(_record(where))
    return Path(held.removesuffix("\n")) if held else None


def _recorded(where: Path, at: Path) -> None:
    """The link's record in the control prefix ``where`` written: ``at``, one line (envs.md § 8.3)."""
    persist.atomic_write_text(_record(where), f"{at}\n")


def links_to(at: Path, launcher: Path) -> bool:
    """Whether ``at`` is a link to the `femkit` command ``launcher``: what makes a recorded link this
    command's, for `doctor` and for bootstrap alike (envs.md § 8.3)."""
    return at.is_symlink() and os.readlink(at) == str(launcher)


def prefix(ctx: Context) -> Path | None:
    """The control environment's prefix, as the manager lists it under its name (envs.md § 3.1); None
    where it lists none. Refused while no manager is named."""
    return resolve(ctx).prefix(catalogue.managed(ctx, dirs.CONTROL))


def facts(ctx: Context) -> ControlFacts:
    """The control environment's facts, read from the prefix the manager lists — the folder its kind
    marks an environment with, the named manager's alone, as the install script tests it (envs.md
    § 2.4, rule 2); its `femkit` command held to the one `env bootstrap` writes (`written`). No
    manager named, `prefix` refuses first."""
    where = prefix(ctx)
    if where is None:
        return ControlFacts(prefix=False, environment=False, python=False, stamp=None, digest=None, launcher=None,
                            written=False, linked=False)
    stamp = persist.read_text(layout.records(where) / STAMP)   # None: there is none
    held, launcher = link(where), persist.read_bytes(where / LAUNCHER)
    return ControlFacts(prefix=where.exists(), environment=(where / resolve(ctx).kind.environment).is_dir(),
                        python=os.access(layout.python(where), os.X_OK), stamp=stamp,
                        digest=catalogue.control_digest(ctx.definitions) if stamp is not None else None,
                        launcher=launcher, written=written(ctx, launcher, layout.python(where)),
                        linked=held is not None and links_to(held, where / LAUNCHER), link=held)


def written(ctx: Context, launcher: bytes | None, python: Path) -> bool:
    """Whether ``launcher`` is the `femkit` command `env bootstrap` writes from this checkout for the
    control environment's ``python`` (envs.md § 8.3), whatever manager it hands femkit: the one that
    run was handed — femkit's Python never searches, and the shell may name another (§ 8.1). Its
    text is the one `launcher_text` fills, its `{manager}` any one shell word."""
    if launcher is None:
        return False
    mark = "\x00"   # no shell word holds it: it stands for the manager's
    before, after = (part.encode("utf-8", "surrogateescape") for part in
                     launcher_text(ctx, paths.checkout(), python, mark).split(shell_word(mark), 1))
    held = launcher[len(before):len(launcher) - len(after)]
    return (len(launcher) > len(before) + len(after) and launcher.startswith(before) and launcher.endswith(after)
            and held.startswith(b"'") and held.endswith(b"'") and b"\n" not in held)


def observe(ctx: Context) -> tuple[ControlFacts, Enum]:
    """The control environment's facts, and its state by the machine's rules."""
    f = facts(ctx)
    return f, machine(ctx).observe(f)


# ------------------------------------------------------------------ bootstrap's part: the command and its link

class Linking(Model):
    """What bootstrap's `femkit` command part does (envs.md § 8.3): the command it writes in the control
    prefix, its link, the link's record beside the command, and an old link it removes."""

    prefix: str = Field(description="the control environment's prefix, where the command and the link's record lie")
    text: str = Field(description="what the command holds, from its one source")
    link: str = Field(description="the link to it, `<bin>/femkit`")
    old: str | None = Field(default=None, description="the link the record named before, elsewhere, still a link "
                                                     "to the command: removed")

    @property
    def launcher(self) -> Path:
        """The `femkit` command it writes, in the control prefix."""
        return Path(self.prefix) / LAUNCHER


def not_a_link(at: Path) -> UsageError:
    """The refusal of a file of the person's at the link, which bootstrap never replaces, with the line
    that moves it aside (envs.md § 8.3)."""
    return UsageError(say("{file} is a file of yours, not femkit's link; nothing is changed there", file=at),
                      (actions.shell(f"mv {shlex.quote(str(at))} {shlex.quote(str(at))}.yours",
                                     note="then run bootstrap again"),),
                      code="not-a-link", subject=str(at))


def on_path(ctx: Context, folder: Path) -> bool:
    """Whether ``folder`` is on the `PATH` of the shell femkit was typed in (envs.md § 8.3)."""
    return str(folder) in ctx.env.get("PATH", "").split(os.pathsep)


def reachable(ctx: Context) -> bool:
    """Whether `femkit` is on this shell's path: the link its record names is a link to the
    command, in a folder on `PATH` — where it is not, bootstrap ends with the lines that enter the
    control environment (envs.md § 7.3)."""
    f, _ = observe(ctx)
    return f.linked and f.link is not None and on_path(ctx, f.link.parent)


def linking(ctx: Context, folder: Path | None) -> tuple[Linking | None, list[Issue]]:
    """The `femkit` command this checkout writes for the control environment the manager lists,
    handing femkit the manager this run was handed; the link `<bin>/femkit` — `<bin>` ``folder``,
    `--bin`'s, else the folder of the link the record names, else `LINK_FOLDER` under the home
    folder; and the record (envs.md § 8.3); with the line that puts `<bin>` on the path where this
    shell's lacks it. None where nothing is to change: the command holds exactly what this run
    writes, and the record names this link, a link to it. Refused where it cannot be written: no
    control environment, with the step its state allows (`control-absent`); a file of the person's
    at the link (`not_a_link`)."""
    m = machine(ctx)
    f, state = observe(ctx)
    where = prefix(ctx)
    if not f.prefix or where is None:
        raise Refused(say("the {label} is {state}", label=say(m.label or ""), state=state.value), m.next(state, f),
                      code="control-absent", subject=COMMAND)
    folder = folder or (f.link.parent if f.link else Path.home() / LINK_FOLDER)
    at, launcher = folder / commandline.COMMAND, where / LAUNCHER
    issues = [] if on_path(ctx, folder) else [Issue(
        severity="info", code="not-on-path", subject=str(folder),
        sentence=say("{folder} is not on this shell's PATH: add this line to your {rc}, or enter the control "
                     "environment by the lines bootstrap ends with", folder=folder, rc="~/.bashrc"),
        next=(actions.shell(f'export PATH={shlex.quote(str(folder))}:"$PATH"'),))]
    held = launcher_text(ctx, paths.checkout(), layout.python(where), str(resolve(ctx).path))
    if f.launcher == held.encode("utf-8", "surrogateescape") and f.linked and f.link == at:
        return None, issues
    if at.exists() and not at.is_symlink():
        raise not_a_link(at)
    old = f.link if f.link and f.link != at and links_to(f.link, launcher) else None
    return Linking(prefix=str(where), text=held, link=str(at), old=str(old) if old else None), issues


def write_link(planned: Linking) -> str:
    """The `femkit` command written, linked and recorded as ``planned`` says (envs.md § 8.3): the
    command whole, a program; the link in place of a link only — a file of the person's that came
    meanwhile is refused (`not_a_link`); the record; an old link elsewhere removed only while it is
    still a link to the command. What it did, said."""
    launcher, at = planned.launcher, Path(planned.link)
    if at.exists() and not at.is_symlink():
        raise not_a_link(at)
    if persist.read_text(launcher) != planned.text:
        persist.atomic_write_text(launcher, planned.text, executable=True)
    persist.make_folder(at.parent)
    persist.link(at, str(launcher))
    _recorded(Path(planned.prefix), at)
    if planned.old and links_to(Path(planned.old), launcher):
        persist.remove(Path(planned.old))
    return f"{text.path(at)} links {text.path(launcher)}"
