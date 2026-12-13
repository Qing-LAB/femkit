"""femkit's home, `FEMKIT_HOME`, and every folder derived from it (config.md § 2; core.md § 3).

The home's rule is data, `femkit/data/home.toml`, loaded by its model (`core/homerule.py`) through
the one TOML reader, from the checkout when first asked, never at import; `FEMKIT_HOME` is read from
the environment on every call. The web server's supervisor imports this module (web.md § 4), so it
imports only the standard library and the core's errors at its top.
"""

from __future__ import annotations

import functools
import os
import socket
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING

from femkit.core.errors import UsageError

if TYPE_CHECKING:
    from femkit.core.homerule import HomeRule

HOME_RULE = "home.toml"   # in femkit/data/: the home's rule, which this module reads (the install script, its data)


@functools.cache
def rule() -> HomeRule:
    """The home's rule as `femkit/data/home.toml` declares it (config.md § 2): the variable, its
    default under the home folder and each folder's place — loaded by its model through the one TOML
    reader, from this checkout once, when first asked."""
    from femkit.core import homerule  # here, not at the top: the supervisor imports this module (web.md § 4)
    return homerule.load(definitions())


def folder_from(variable: str, value: str, what: str) -> Path:
    """A folder a variable names: `~` expanded; a relative one refused, never taken from where
    the command runs (config.md § 2). scripts/install-env.sh applies the same rule."""
    path = Path(value).expanduser()
    if not path.is_absolute():
        from femkit.core import view  # here, not at the top: the supervisor imports this module (web.md § 4)
        from femkit.core.sentence import say
        raise UsageError(say("{what} must be an absolute path, not {path}", what=say(what), path=path), (view.shell(
            f"export {variable}={{path}}", fills=[view.Fill(field="path", label=f"{what}, an absolute path",
                                                            example="/absolute/path")]),),
            code="not-absolute", subject=variable)
    return path


def home_step(label: str):
    """The line that gives femkit a home at another place — `export FEMKIT_HOME=PATH` — the folder
    still to fill, ``label`` saying what it is: the one way a step names the home's variable, so a
    socket path too long is met by a shorter home (web.md § 4)."""
    from femkit.core import view  # here, not at the top: the supervisor imports this module (web.md § 4)
    return view.shell(f"export {rule().variable}={{path}}",
                      fills=[view.Fill(field="path", label=label, example="/absolute/path")])


def home_source() -> tuple[Path, str]:
    """The home, and what chose it: its variable, or `default` — refused while the variable names a
    relative path (config.md § 2)."""
    variable = rule().variable
    if os.environ.get(variable):   # an empty value is unset
        return folder_from(variable, os.environ[variable], "femkit's home"), variable
    return Path.home() / rule().default, "default"


def home() -> Path:
    """femkit's home, `home_source`'s: the one root every folder of femkit's derives from
    (config.md § 2)."""
    return home_source()[0]


def folders() -> dict[str, Path]:
    """Each folder of the home by its name, at its place `home.toml` declares: config, locks, cache,
    state, run — read by every function below and by `config path`."""
    root = home()
    return {name: root / place for name, place in rule().folders.model_dump().items()}


def folder(name: str) -> Path:
    """The folder of femkit's named ``name`` in the home, at its place `home.toml` declares: one of
    the home's own folders (`folders`), or one inside them (`inside`). The one way code reaches a
    folder of the home by its name, never by a place of its own (config.md § 2); a name the rule does
    not declare is a defect where it is asked (`KeyError`)."""
    held = folders()
    if name in held:
        return held[name]
    inside = rule().inside.model_dump()[name]
    return held[inside["folder"]] / inside["place"]


def config_dir() -> Path:
    """`<home>/config`: what a person set and what a probe measured."""
    return folders()["config"]


def locks_dir() -> Path:
    """`<home>/locks`: subject locks and package locks (core.md § 5; envs.md § 4.3)."""
    return folders()["locks"]


def cache_dir() -> Path:
    """`<home>/cache`: what femkit can make or fetch again."""
    return folders()["cache"]


def state_dir() -> Path:
    """`<home>/state`: operation logs, the server's logs, the addresses of launched jobs."""
    return folders()["state"]


def host() -> str:
    """This machine's name, the one host name femkit reads (core.md § 3): what the runtime directory
    is keyed by; a machine's identity when it has no scheduler, which the probe records there (jobs.md
    § 9.1); and the host a job launched here is asked about by (jobs.md § 5.1). Never what tells
    whether a record is this machine's (`record.of_this_machine`): a cluster's identity is its
    scheduler's cluster name, no host's."""
    return socket.gethostname()


def runtime_dir() -> Path:
    """`<home>/run/<host>/` (config.md § 2): a running server's pidfile, token and socket.
    Host-keyed, because a home on a shared file system is seen by every login node."""
    return folders()["run"] / host()


CONTROL = "control"  # the control environment's name (envs.md § 3.1)
COMMAND = "femkit"   # the command a person types, as `env bootstrap` writes it and links it (envs.md § 8.3):
                     # every printed command starts with it (api.md § 4.4)


def checkout() -> Path:
    """The checkout femkit runs from; it is never installed (envs.md § 8)."""
    return Path(__file__).resolve().parents[2]


def definitions() -> Path:
    """The checkout's shipped definitions, `femkit/data/`: what `Context.from_process` fills a
    context with for every surface (api.md § 2.4; definitions.md § 2.2) — never a folder a
    variable, setting or option names."""
    return checkout() / "femkit" / "data"


INSTALL_SCRIPT = Path("scripts") / "install-env.sh"   # in the checkout: the install script (envs.md § 8)


def install_script() -> Path:
    """The install script, by its absolute path in the checkout femkit runs from: what every step
    that names it prints, so the line pastes from any folder (envs.md § 8)."""
    return checkout() / INSTALL_SCRIPT


def install_command(at: Path | None = None) -> str:
    """`bash` and the install script, by ``at`` — by default its absolute path in this checkout —
    one shell word: the one way a step writes the line that runs it, its verb after (envs.md § 8)."""
    import shlex   # here, not at the top: the supervisor imports this module (web.md § 4)
    return f"bash {shlex.quote(str(at or install_script()))}"


def femkit_argv(python: str | Path, module: str, *arguments: str) -> list[str]:
    """How femkit starts one of its own Python programs, on any environment's Python — the web
    server's supervisor and its child, a check program inside a prefix (envs.md § 5.5): the module
    run with `-P`, so no folder it runs in is on its import path, with ``femkit_env``."""
    return [str(python), "-P", "-m", module, *arguments]


def femkit_env(start: Mapping[str, str]) -> dict[str, str]:
    """The environment of femkit's own Python program (envs.md § 5.5): ``start``, the clean start
    every process femkit starts for an environment begins from (envs/start.py, process.toml) — no
    Python setting of the person's in it, no user site-packages — with femkit's checkout alone as its
    import path, the door's one addition, so no module of the person's stands in for one femkit
    imports. A run is no program of femkit's: it starts clean and enters its environment by its run
    script (jobs.md § 4, block 8)."""
    return {**start, "PYTHONPATH": str(checkout())}
