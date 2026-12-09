"""The control environment's machine (envs.md § 2.4): its facts, read from its prefix — the one the
manager lists under its name, `femkit` (§ 3.1) — as the install script reads them, and their names for
`femkit/data/states/control.toml`, which `doctor` observes it by; and its `femkit` command (§ 8.3),
whose one source the install script fills, and the link that puts it on a shell's path.

The script runs before femkit can, so it holds the same rules in bash (`control_state`); a basic
test holds the two together.
"""

from __future__ import annotations

import os
import shlex
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from femkit.core import dirs, persist, states
from femkit.core.operations import Context
from femkit.core.schema import render
from femkit.definitions import catalogue
from femkit.envs import layout, start
from femkit.envs.manager import made, resolve

STAMP = "control.sha256"           # in the control prefix's records; written last by the install script
LINK_RECORD = "control.link"       # beside it: where the install script linked the `femkit` command (envs.md § 8)
LAUNCHER = Path("bin") / dirs.COMMAND  # in the control prefix: the `femkit` command the install script writes (§ 8.3)
LAUNCHER_SOURCE = "launcher.sh"    # in femkit/data/: that command's one source, which the install script fills


def shell_word(value: str) -> str:
    """``value`` as one single-quoted shell word, each `'` in it written `'\\''`: as the install
    script quotes what it fills the launcher's text with."""
    return "'" + value.replace("'", "'\\''") + "'"


def launcher_text(ctx: Context, checkout: Path, python: Path, manager: str) -> str:
    """The `femkit` command that runs femkit from ``checkout`` on ``python`` and hands it
    ``manager``, the package manager the install script found (envs.md §§ 8, 8.1):
    femkit/data/launcher.sh with `{checkout}`, `{python}` and `{manager}` each replaced by a shell
    word, and `{sheds}` by what femkit's own process sheds of the shell, from process.toml's
    `femkit_sheds` (envs.md § 5.5) — as the install script fills it."""
    source = catalogue.shipped(ctx.definitions / LAUNCHER_SOURCE)
    own = "\n".join(start.own_lines(catalogue.process(ctx)))
    return render(source, {"checkout": shell_word(str(checkout)), "python": shell_word(str(python)),
                           "manager": shell_word(manager), "sheds": own})


@dataclass(frozen=True)
class ControlFacts:
    """What is observed of the control environment (envs.md § 2.4), and its `femkit` command (§ 8.3)."""

    prefix: bool           # the manager lists the control environment, and its prefix is there
    environment: bool      # it holds conda-meta/
    python: bool           # its bin/python can be run
    stamp: str | None      # the stamp's text; None: no stamp
    digest: str | None     # the SHA-256 of channels.txt then control.txt, read beside a stamp
    launcher: bytes | None   # its `femkit` command's bytes (envs.md § 8); None: there is none
    written: bool          # that command is the one the install script writes from this checkout for this prefix
    linked: bool           # the link its record names is a link to its `femkit` command (§ 8.3)
    link: Path | None = None   # where the install script recorded it linked the command; None: no record


BINDING = states.Binding("control", {
    "prefix": lambda f: f.prefix,
    "environment": lambda f: f.environment,
    "python": lambda f: f.python,
    "stamp": lambda f: f.stamp is not None,
    "stamp_matches": lambda f: f.stamp is not None and f.stamp.strip() == f.digest,
    "command": lambda f: f.written,
    "linked": lambda f: f.linked,
}, values={"script": lambda f: shlex.quote(str(dirs.install_script()))}, reads=frozenset({"current"}))


def machine(ctx: Context) -> states.Machine:
    """The machine `femkit/data/states/control.toml` declares, bound to these facts (envs.md § 2.4)."""
    return catalogue.machine(ctx, BINDING)


def link(where: Path) -> Path | None:
    """Where the link that puts `femkit` on a shell's path lies, as the install script recorded it
    beside the command in the control prefix ``where`` — the one home of that place (envs.md § 8);
    None where it recorded none."""
    held = persist.read_text(layout.records(where) / LINK_RECORD)
    return Path(held.removesuffix("\n")) if held else None


def prefix(ctx: Context) -> Path | None:
    """The control environment's prefix, as the manager lists it under its name (envs.md § 3.1); None
    where it lists none. Refused while no manager is named."""
    return resolve(ctx).prefix(catalogue.managed(ctx, dirs.CONTROL))


def facts(ctx: Context) -> ControlFacts:
    """The control environment's facts, read from the prefix the manager lists as the install script
    reads them — its `femkit` command held to the one the script writes (`written`). No manager
    named, `prefix` refuses first."""
    where = prefix(ctx)
    if where is None:
        return ControlFacts(prefix=False, environment=False, python=False, stamp=None, digest=None, launcher=None,
                            written=False, linked=False)
    stamp = persist.read_text(layout.records(where) / STAMP)   # None: there is none
    held, launcher = link(where), persist.read_bytes(where / LAUNCHER)
    return ControlFacts(prefix=where.exists(), environment=made(where, catalogue.managers(ctx)),
                        python=os.access(layout.python(where), os.X_OK), stamp=stamp,
                        digest=catalogue.control_digest(ctx.definitions) if stamp is not None else None,
                        launcher=launcher, written=written(ctx, launcher, layout.python(where)),
                        linked=held is not None and held.is_symlink() and os.readlink(held) == str(where / LAUNCHER),
                        link=held)


def written(ctx: Context, launcher: bytes | None, python: Path) -> bool:
    """Whether ``launcher`` is the `femkit` command the install script writes from this checkout for
    the control environment's ``python`` (envs.md § 8), whatever manager it hands femkit: the one the
    script found, which only the script knows — femkit's Python never searches, and the shell may
    name another (§ 8.1). Its text is the one `launcher_text` fills, its `{manager}` any one shell
    word."""
    if launcher is None:
        return False
    mark = "\x00"   # no shell word holds it: it stands for the manager's
    before, after = (part.encode("utf-8", "surrogateescape") for part in
                     launcher_text(ctx, dirs.checkout(), python, mark).split(shell_word(mark), 1))
    held = launcher[len(before):len(launcher) - len(after)]
    return (len(launcher) > len(before) + len(after) and launcher.startswith(before) and launcher.endswith(after)
            and held.startswith(b"'") and held.endswith(b"'") and b"\n" not in held)


def observe(ctx: Context) -> tuple[ControlFacts, Enum]:
    """The control environment's facts, and its state by the machine's rules."""
    f = facts(ctx)
    return f, machine(ctx).observe(f)


def names_this_checkout(launcher: bytes) -> bool:
    """Whether a `femkit` command names this checkout, as the launcher's one `checkout=` line does
    (femkit/data/launcher.sh) — in whatever form the script wrote it then."""
    line = f"checkout={shell_word(str(dirs.checkout()))}\n".encode("utf-8", "surrogateescape")
    return line in launcher
