"""Where an environment's files live, within the prefix the manager lists for it and in femkit's
own folders (envs.md §§ 3.1, 4.3; config.md § 4): never where the prefix itself lies, which is the
manager's (`manager.Manager.prefix`)."""

from __future__ import annotations

from pathlib import Path

from femkit.core import dirs
from femkit.core.operations import operations_root

#: An environment's programs, by their folder's path from the prefix: the prefix's `bin`, where a
#: package puts its executables and where `env bootstrap` writes the `femkit` command (envs.md
#: § 8.3). The one home of that place.
BIN = Path("bin")
#: An environment's own python, by its path from the prefix: what runs femkit's own Python there —
#: the web server's child, the control environment's femkit — and what a run script verifies it
#: entered (web.md § 4; envs.md § 5.5; jobs.md § 4, block 9).
PYTHON = BIN / "python"


def python(prefix_dir: Path) -> Path:
    """The environment's own python in the prefix ``prefix_dir`` (`PYTHON`)."""
    return prefix_dir / PYTHON


def unmade(managed: str) -> Path:
    """What a plan made before the environment the manager knows as ``managed`` exists writes for its
    prefix, `<prefix of femkit-NAME>`: each step that needs it runs with the one the manager then
    lists (envs.md § 4.1)."""
    return Path(f"<prefix of {managed}>")


def records(prefix_dir: Path) -> Path:
    return prefix_dir / ".femkit"


def manifest_file(prefix_dir: Path) -> Path:
    return records(prefix_dir) / "manifest.json"


def checks_file(prefix_dir: Path) -> Path:
    return records(prefix_dir) / "checks.json"


def source_tree(prefix_dir: Path) -> Path:
    return records(prefix_dir) / "src"


def build_tree(prefix_dir: Path) -> Path:
    return records(prefix_dir) / "build"


def source_dir(prefix_dir: Path, env, source_id: str) -> Path:
    """Where a declared source is unpacked: its `into`, under the source tree."""
    return source_tree(prefix_dir) / next(s.into for s in env.sources if s.id == source_id)


def build_dir(prefix_dir: Path, build_id: str) -> Path:
    return build_tree(prefix_dir) / build_id


def toolchain_dir(prefix_dir: Path) -> Path:
    """Where the toolchain step writes its trivial programs: outside the build tree, so no
    build's folder is its."""
    return records(prefix_dir) / "toolchain"


def site_packages(prefix_dir: Path) -> list[Path]:
    """Where the environment's Python keeps the packages installed into it, `lib/python*/site-packages`:
    where a pip package's `*.dist-info` lies (envs.md § 3.7)."""
    return sorted(p for p in prefix_dir.glob("lib/python*/site-packages") if p.is_dir())


def hook_file(prefix_dir: Path, folder: str, step: int) -> Path:
    """The activation hook femkit writes for an environment's opt-in step, numbered from 1 in its
    definition's order, in the folder the manager kind runs hooks from (envs.md §§ 3.7, 3.8)."""
    return prefix_dir / folder / f"femkit-step-{step}.sh"


def lock_file(name: str, install_fingerprint: str) -> Path:
    """The saved package list, beside the subjects' lock files (envs.md § 4.3)."""
    return dirs.locks_dir() / name / f"{install_fingerprint}.txt"


def archive_cache(sha256: str) -> Path:
    return dirs.cache_dir() / "sources" / f"{sha256}.tar.gz"


def subject(name: str) -> str:
    """The lock subject and operation-log folder of an environment."""
    return f"env-{name}"


def operations_dir(name: str) -> Path:
    return operations_root(subject(name))
