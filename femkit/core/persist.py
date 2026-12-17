"""Atomic writes and reads (core.md § 4). Every file femkit writes goes through here."""

from __future__ import annotations

import errno
import io
import json
import hashlib
import os
import re
import shutil
import stat
import struct
import tarfile
import tempfile
import threading
import time
import tomllib
import zipfile
import zlib
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from pathlib import Path, PurePosixPath
from typing import IO, Any, Callable, Iterable, Iterator, Mapping

import tomlkit

from femkit.core.errors import PlanStale, Refused, UsageError
from femkit.core.paths import nearest_existing
from femkit.core.sentence import BARE, Sentence, number_text, say, toml_line

PRIVATE_FILE = 0o600
PRIVATE_DIR = 0o700


#: Bytes read, copied or digested at a time: a file may be larger than memory.
BLOCK = 1 << 20


def _umask() -> int:
    """This process's umask, read without changing it: setting it to read it would, for that
    moment, give another thread's new file or folder every permission."""
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("Umask:"):
            return int(line.split()[1], 8)
    raise RuntimeError("/proc/self/status names no umask")


def _atomic(path: Path, fill: Callable[[IO], object], *, binary: bool = False, private: bool = False,
            accept: Callable[[Path], bool] | None = None, replace: bool = True, executable: bool = False) -> bool:
    """``fill`` writes a file beside ``path``, which takes its place only when ``accept`` takes it:
    a reader sees the old file or the new one, never a part. False, nothing changed, when refused.
    ``replace``: over what is there; without it, never over anything there — a `FileExistsError`,
    before a byte is written and again before it takes the place. ``executable``: a program, from the
    moment it takes the place."""
    path = Path(path)
    if not replace and (path.exists() or path.is_symlink()):
        raise FileExistsError(f"{path} is there already")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)  # 0600 as made
    try:
        if not private:
            os.chmod(tmp, (0o777 if executable else 0o666) & ~_umask())
        with os.fdopen(fd, "wb") if binary else os.fdopen(fd, "w", encoding="utf-8") as fh:
            fill(fh)
            fh.flush()
            os.fsync(fh.fileno())
        if accept is not None and not accept(Path(tmp)):
            Path(tmp).unlink(missing_ok=True)
            return False
        if not replace and (path.exists() or path.is_symlink()):
            raise FileExistsError(f"{path} is there already")
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return True


def atomic_write_text(path: Path, text: str, *, private: bool = False, executable: bool = False) -> Path:
    """Write ``text`` so a reader sees the old file or the new one, never a part;
    ``private``: readable by this account alone, from its first byte; ``executable``: a program."""
    _atomic(path, lambda fh: fh.write(text), private=private, executable=executable)
    return Path(path)


def write_stream(path: Path, source: IO[bytes] | Iterable[bytes], accept: Callable[[Path], bool] | None = None, *,
                 replace: bool = True) -> bool:
    """``source`` — a file object, or blocks of bytes — read to its end into ``path``, whole or not
    at all: it takes ``path``'s place only when ``accept`` takes the written file — an upload whose
    digest matches; False otherwise. ``replace``: over a file there; without it, never over
    anything there, a `FileExistsError` (core.md § 4)."""

    def fill(fh: IO) -> None:
        if hasattr(source, "read"):
            shutil.copyfileobj(source, fh, length=BLOCK)
            return
        for block in source:
            fh.write(block)

    return _atomic(path, fill, binary=True, accept=accept, replace=replace)


def copy_file(source: Path, path: Path) -> Path:
    """A copy of ``source`` at ``path``, written as `write_stream` writes."""
    with open(source, "rb") as fh:
        write_stream(path, fh)
    return Path(path)


def append_text(path: Path, text: str) -> None:
    """``text`` added at the end of ``path`` — a log's lines, an event log's record — its folders
    made; what was there stays. The one appender: flushed and fsynced before it returns, so what
    it added outlives the process (core.md §§ 4, 6)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(text)
        fh.flush()
        os.fsync(fh.fileno())


def touch(path: Path) -> Path:
    """``path`` made empty if it is not there, its modification time now either way."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()
    return path


def remove(path: Path) -> None:
    """``path`` gone — a file, or a folder with everything in it; nothing there is no error."""
    path = Path(path)
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)


def remove_emptied(top: Path, files: Iterable[str]) -> None:
    """Each folder under ``top`` that held one of ``files`` — paths from ``top`` — and holds nothing
    now, deepest first: what moving those files away left behind. Never ``top`` itself."""
    for rel in sorted({p for f in files for p in PurePosixPath(f).parents if p.parts},
                      key=lambda p: len(p.parts), reverse=True):
        folder = Path(top).joinpath(*rel.parts)
        if folder.is_dir() and not folder.is_symlink() and not any(folder.iterdir()):
            folder.rmdir()


def make_folder(path: Path) -> Path:
    """``path`` as a folder, made with its parents when it is not there; what it holds stays."""
    Path(path).mkdir(parents=True, exist_ok=True)
    return Path(path)


def empty_folder(path: Path) -> Path:
    """``path`` as an empty folder, whatever was there before."""
    remove(path)
    Path(path).mkdir(parents=True)
    return Path(path)


def _new_folder(path: Path, fill: Callable[[Path], object]) -> Path:
    """A folder at ``path``, which is not there yet, filled by ``fill`` beside it and renamed in,
    whole: an interrupted fill leaves nothing at ``path``. A `FileExistsError` when something is
    there already."""
    path = Path(path)
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"{path} is there already")
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f".{path.name}.", dir=path.parent) as scratch:
        fresh = Path(scratch) / path.name
        fill(fresh)
        os.rename(fresh, path)
    return path


def _inside(folder: Path, rel: str) -> Path:
    """``rel``, a POSIX path from ``folder``, as a path inside it; a ValueError for one leaving it."""
    steps = PurePosixPath(rel).parts
    if PurePosixPath(rel).is_absolute() or ".." in steps or not steps:
        raise ValueError(f"{rel!r} is no path inside {folder}")
    return Path(folder).joinpath(*steps)


def copy_tree(source: Path, path: Path, only: Iterable[str] | None = None, *,
              beside: Mapping[str, bytes] | None = None, into: bool = False) -> Path:
    """A copy of the folder ``source`` at ``path``, which is not there yet: copied beside it and
    renamed in, whole — an interrupted copy leaves nothing at ``path`` (core.md § 4). ``only``:
    just these files, each by its POSIX path from ``source``, in the folders that hold them;
    ``beside``: files written with them, each by its POSIX path with its bytes — a demo's record.
    ``into``: the files ``only`` names copied into ``path``, a folder there already, each written
    over what is there, whole, as `copy_file` writes it. The one copy of a template's files:
    `project new`'s, a demo placed and replaced (projects.md § 7)."""
    if into:
        for rel in only or ():
            copy_file(_inside(source, rel), _inside(path, rel))
        for rel, data in (beside or {}).items():
            _atomic(_inside(path, rel), lambda fh, data=data: fh.write(data), binary=True)
        return Path(path)

    def fill(fresh: Path) -> None:
        if only is None:
            shutil.copytree(source, fresh)
        else:
            fresh.mkdir()
            for rel in only:
                _inside(source, rel)
                _inside(fresh, rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(_inside(source, rel), _inside(fresh, rel))
        for rel, data in (beside or {}).items():
            _inside(fresh, rel).parent.mkdir(parents=True, exist_ok=True)
            _inside(fresh, rel).write_bytes(data)

    return _new_folder(path, fill)


def write_folder(path: Path, files: Mapping[str, bytes]) -> Path:
    """A new folder at ``path``, which is not there yet, holding ``files`` — each by its POSIX path
    from it, with its bytes: written beside it and renamed in, whole, as `copy_tree` copies — an
    interrupted write leaves nothing at ``path`` (core.md § 4)."""

    def fill(fresh: Path) -> None:
        fresh.mkdir()
        for rel, data in files.items():
            _inside(fresh, rel).parent.mkdir(parents=True, exist_ok=True)
            _inside(fresh, rel).write_bytes(data)

    return _new_folder(path, fill)


def move(source: Path, path: Path, *, replace: bool = True) -> Path:
    """The file or folder ``source`` renamed to ``path``: one rename on one file system, so a reader
    finds it whole at one place or the other, and its bytes are never read or written again — never
    a copy, which would be a second, non-atomic way to write (core.md § 4). ``replace``: over what
    is there, a file; without it, never over anything there — a project renamed, moved to the
    trash or restored (projects.md § 7), each under its names' locks — a `FileExistsError` where
    something is. Across file systems a rename is impossible: refused, `Refused` · `cross-device`,
    naming both, which a plan finds first (`one_rename`)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not replace and (path.exists() or path.is_symlink()):
        raise FileExistsError(f"{path} is there already")
    try:
        (os.replace if replace else os.rename)(source, path)
    except OSError as exc:
        if exc.errno == errno.EXDEV:
            raise _cross_device(Path(source), path) from None
        raise
    return path


def _cross_device(source: Path, path: Path) -> Refused:
    return Refused(say("{source} and {path} are on different file systems; femkit moves only within one",
                       source=source, path=path), code="cross-device", subject=f"{source} -> {path}")


def one_rename(source: Path, path: Path) -> None:
    """Whether moving ``source`` to ``path`` is one rename — both on one file system, as the
    nearest folder that holds ``path`` is — refused, `Refused` · `cross-device`, naming both,
    where it is not: what a plan of a move finds before it is applied (projects.md § 7)."""
    there = nearest_existing(Path(path).parent)
    if there is not None and os.lstat(source).st_dev != os.stat(there).st_dev:
        raise _cross_device(Path(source), Path(path))


def read_stream(path: Path, block: int = BLOCK) -> Iterator[bytes]:
    """A file's bytes in blocks, never whole — a download may be larger than memory — opened
    without following a link: a link at ``path`` is an `OSError` (core.md § 4)."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as fh:
        while chunk := fh.read(block):
            yield chunk


@dataclass(frozen=True)
class ZipEntry:
    """One entry of a zip `zip_stream` makes: its POSIX path in the zip; and its source, a file by
    its path, with its size as measured — or a link's target, stored as a link."""

    name: str
    source: Path | None = None
    size: int = 0
    link: str | None = None

    @property
    def length(self) -> int:
        """The bytes it stores: its file's, as measured, or its link's target's."""
        return len(self.link.encode("utf-8")) if self.link is not None else self.size


# A zip as `zip_stream` makes it (core.md § 4): every entry stored and ZIP64 whatever its size — a local
# header with its ZIP64 extra, the bytes as read, a ZIP64 data descriptor with the CRC computed on the
# way, then the central directory, each record with its ZIP64 extra, and the ZIP64 end records — so
# every byte that is not a file's own is fixed by the names and the sizes (APPNOTE 4.3, 4.5.3).
_ZIP_VERSION = 45                                   # ZIP64 (APPNOTE 4.4.3)
_ZIP_MADE_BY = (3 << 8) | _ZIP_VERSION              # on Unix: an entry's mode, a link's among them, is read
_ZIP_FLAGS = 0x0808                                 # names in UTF-8; a data descriptor after each entry
_ZIP_LOCAL, _ZIP_DESCRIPTOR, _ZIP_CENTRAL = 30 + 20, 24, 46 + 28
_ZIP_END = 56 + 20 + 22                             # the ZIP64 end record, its locator, the end record
_ZIP_FILE, _ZIP_LINK = (stat.S_IFREG | 0o644) << 16, (stat.S_IFLNK | 0o777) << 16


def zip_size(entries: Iterable[ZipEntry]) -> int:
    """The exact length of the zip `zip_stream` makes of ``entries``, from their names and sizes
    alone — known before a byte is read (core.md § 4): what a plan shows, and a download's
    `Content-Length`."""
    return _ZIP_END + sum(_ZIP_LOCAL + _ZIP_DESCRIPTOR + _ZIP_CENTRAL + 2 * len(e.name.encode("utf-8")) + e.length
                          for e in entries)


def zip_stream(entries: Iterable[ZipEntry], cut: Callable[[Path, int], None] | None = None) -> Iterator[bytes]:
    """The zip of ``entries``, made as their files are read and written nowhere (core.md § 4): each
    entry stored, not compressed, so its length is `zip_size` exactly; a file read in blocks without
    following a link, and a link stored as one. A file shorter when it is read than when it was
    measured ends it there, short of its length — `PlanStale` · `changed-since`, naming it: a
    download reads as failed and a file written from it is not written, never a short zip taken for
    whole. A file longer is sent cut at its measured size, so the length stays exact, and handed to
    ``cut`` with that size."""
    central: list[bytes] = []
    offset = 0
    for entry in entries:
        name = entry.name.encode("utf-8")
        when = _dos_time(entry)
        size = entry.length
        yield (struct.pack("<IHHHHHIIIHH", 0x04034B50, _ZIP_VERSION, _ZIP_FLAGS, 0, *when, 0, 0xFFFFFFFF,
                           0xFFFFFFFF, len(name), 20)
               + name + struct.pack("<HHQQ", 0x0001, 16, size, size))
        crc = 0
        if entry.link is not None:
            data = entry.link.encode("utf-8")
            crc = zlib.crc32(data)
            yield data
        else:
            sent, more = 0, False
            blocks = read_stream(entry.source)
            try:
                while sent < entry.size and (block := next(blocks, b"")):
                    kept = block[:entry.size - sent]
                    more = len(kept) < len(block)
                    crc = zlib.crc32(kept, crc)
                    sent += len(kept)
                    yield kept
                if sent != entry.size:
                    raise _changed(entry)
                more = more or bool(next(blocks, b""))           # more there than measured: sent cut
            finally:
                blocks.close()
            if more and cut is not None:
                cut(entry.source, entry.size)
        yield struct.pack("<IIQQ", 0x08074B50, crc, size, size)
        central.append(struct.pack("<IHHHHHHIIIHHHHHII", 0x02014B50, _ZIP_MADE_BY, _ZIP_VERSION, _ZIP_FLAGS, 0,
                                   *when, crc, 0xFFFFFFFF, 0xFFFFFFFF, len(name), 28, 0, 0, 0,
                                   _ZIP_LINK if entry.link is not None else _ZIP_FILE, 0xFFFFFFFF)
                       + name + struct.pack("<HHQQQ", 0x0001, 24, size, size, offset))
        offset += _ZIP_LOCAL + len(name) + size + _ZIP_DESCRIPTOR
    directory = b"".join(central)
    yield directory
    n = len(central)
    yield struct.pack("<IQHHIIQQQQ", 0x06064B50, 44, _ZIP_MADE_BY, _ZIP_VERSION, 0, 0, n, n, len(directory), offset)
    yield struct.pack("<IIQI", 0x07064B50, 0, offset + len(directory), 1)
    yield struct.pack("<IHHHHIIH", 0x06054B50, 0xFFFF, 0xFFFF, 0xFFFF, 0xFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0)


def zip_members(data: bytes) -> dict[str, bytes] | None:
    """Each file a zip holds, by its POSIX path in it, with its bytes, in the zip's order (core.md
    § 4): the one reader of a zip, beside its one writer; None for bytes that are no zip."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return {name: z.read(name) for name in z.namelist() if not name.endswith("/")}
    except (zipfile.BadZipFile, OSError):
        return None


def zip_bytes(files: Mapping[str, bytes]) -> bytes:
    """The zip of ``files``, each by its POSIX path in it with its bytes, in their order (core.md
    § 4): each stored, readable by all, and dated alike, the first moment a zip can hold — so the same
    files make the same bytes, wherever and whenever it is made. femkit's zip of programs is made so
    (jobs.md § 1.1)."""
    held = io.BytesIO()
    with zipfile.ZipFile(held, "w", zipfile.ZIP_STORED) as z:
        for name, data in files.items():
            entry = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.external_attr = _ZIP_FILE
            z.writestr(entry, data)
    return held.getvalue()


def _changed(entry: ZipEntry) -> PlanStale:
    """A file of a zip that is shorter when it is read than when it was measured."""
    from femkit.core.text import count   # here, not at the top: the text a person reads lies above this module
    return PlanStale(say("{source} got shorter since the zip was planned ({size} then); the zip stops here",
                         source=Path(entry.source), size=say(count(entry.size, "byte"))), code="changed-since",
                     subject=str(entry.source))


def _dos_time(entry: ZipEntry) -> tuple[int, int]:
    """An entry's modification time as a zip holds it — its time, its date — from its file, a link's
    own, and no earlier than 1980, the first a zip can hold."""
    when = time.localtime(os.lstat(entry.source).st_mtime) if entry.source is not None else time.localtime()
    y, mo, d, h, mi, s = max((1980, 1, 1, 0, 0, 0), tuple(when[:6]))
    return (h << 11) | (mi << 5) | (s // 2), ((y - 1980) << 9) | (mo << 5) | d


def replace_folder(fresh: Path, path: Path) -> None:
    """``fresh`` takes ``path``'s place whole: the old folder moved aside, the fresh one renamed in,
    the old one removed — a reader finds the old folder or the new, never a part of either, and the
    place is empty only between two renames."""
    path = Path(path)
    aside = path.with_name(f".{path.name}.old")
    remove(aside)
    if path.exists():
        os.rename(path, aside)
    os.rename(fresh, path)
    remove(aside)


def unpack_single(archive: Path, path: Path) -> bool:
    """A gzipped tar's one top folder becomes ``path``, which is not there yet: unpacked beside it
    and renamed in, whole. False, nothing made, when the archive holds anything but one folder."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as scratch, tarfile.open(archive, "r:gz") as bundle:
        bundle.extractall(scratch, filter="data")
        roots = list(Path(scratch).iterdir())
        if len(roots) != 1 or not roots[0].is_dir():
            return False
        roots[0].rename(path)
    return True


def json_text(data: Any, *, ordered: bool = False) -> str:
    """The text `write_json` writes: sorted keys, two-space indent, a final newline — for a file
    written among others, as one folder written whole (`write_folder`); ``ordered``, each table's
    keys in the order ``data`` holds them, as a generated file the page reads keeps its
    declaration's order. femkit's one writer of a JSON text."""
    return json.dumps(data, indent=2, sort_keys=not ordered) + "\n"


def write_json(path: Path, data: Any, *, private: bool = False) -> Path:
    return atomic_write_text(path, json_text(data), private=private)


def canonical_sha256(data: Any) -> str:
    """The SHA-256 of ``data``'s canonical JSON — keys sorted, no whitespace, UTF-8 — so two
    spellings of one value give one digest: the one digest of a value, as `sha256` is of a file
    (a case's ID, a fingerprint, a plan's digest, a part's files; models.md § 5.3)."""
    return digest(json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False))


def digest(held: bytes | str) -> str:
    """The SHA-256 of bytes held in memory, or of a text's UTF-8: the one digest of what is not a
    file yet, or no longer — a text about to be written, a file's bytes read once, a path named as a
    lock's subject — as `sha256` is of a file and `canonical_sha256` of a value."""
    return hashlib.sha256(held.encode("utf-8") if isinstance(held, str) else held).hexdigest()


def toml_text(data: dict) -> str:
    """The text `write_toml` writes, for a file written among others, as one folder written whole
    (`write_folder`)."""
    return tomlkit.dumps(data)


def write_toml(path: Path, data: dict) -> Path:
    return atomic_write_text(path, toml_text(data))


def link(path: Path, target: str) -> Path:
    """A symbolic link at ``path`` to ``target`` — a path relative to the link's folder, or an
    absolute one — made beside it and renamed into place whole: how `env bootstrap` makes the
    `femkit` link (envs.md § 8.3)."""
    path = Path(path)
    part = path.with_name(f".{path.name}.link")
    if part.is_symlink() or part.exists():
        part.unlink()
    os.symlink(target, part)
    os.replace(part, path)
    return path


def read_json(path: Path) -> Any:
    """A JSON file's value, its text read by `json_value`."""
    with open(path, encoding="utf-8") as fh:
        return json_value(fh.read())


def json_value(text: str) -> Any:
    """A JSON text read already — one of femkit's outputs a project's door reads (projects.md § 6),
    a server's answer, a program's arguments, a request an address carries — as plain Python;
    a ValueError saying why for one that is not JSON. femkit's one reader of a JSON text, a file's
    by `read_json`."""
    return json.loads(text)


@dataclass(frozen=True)
class Read:
    """A file femkit writes, as found (`read_record`): there or not, what it holds when it reads,
    and why it does not, a sentence's part (core.md § 12)."""

    there: bool
    value: Any = None
    problem: Sentence | None = None

    @property
    def reads(self) -> bool:
        return self.there and self.problem is None


#: A file of the one store — a study's kept definitions, a case's observables, what an output
#: translator gives — is netCDF, and named so (core.md § 4; models.md § 3).
NETCDF = ".nc"
#: Held around every call into the netCDF-C library in this process, so no two threads — the web
#: server's — are inside it at once (core.md § 4).
NETCDF_LOCK = threading.Lock()


def read_record(file: Path, model: type) -> Read:
    """A file femkit writes, by its model — the one reader of every such file (core.md § 4): absent,
    read, or there and not reading, with why — one that is no UTF-8 text, no JSON, or whose shape is
    not the model's: a file stating another `schema` among them. A file of the one store (`NETCDF`) is read
    through netCDF4, under `NETCDF_LOCK`, as its model describes it: `{"attributes": {...},
    "variables": {name: {"dimensions": [...], "attributes": {...}, "values": [...]}}}`, each value
    a plain number of its stored type; its `schema` is among its attributes, held to its model as
    a record's is."""
    from femkit.core.schema import DefinitionError, validate   # the schema reads its files through this module
    if Path(file).suffix == NETCDF:
        return _read_netcdf(Path(file), model, validate, DefinitionError)
    try:
        held = read_text(file)
    except UnicodeDecodeError as exc:
        return Read(True, None, say("is not UTF-8 text: byte {at} is not", at=exc.start + 1))
    if held is None:
        return Read(False)
    try:
        return Read(True, validate(model, json_value(held), file))
    except DefinitionError as exc:
        return Read(True, None, exc.summary())
    except ValueError as exc:
        return Read(True, None, say("is not JSON: {why}", why=Sentence.plain(str(exc))))


def _read_netcdf(file: Path, model: type, validate: Callable, error: type[Exception]) -> Read:
    """A file of the one store, read through netCDF4 under `NETCDF_LOCK` (`read_record`)."""
    data = read_bytes(file)
    if data is None:
        return Read(False)
    import netCDF4                                       # the control environment's, without xarray
    import numpy
    try:
        with NETCDF_LOCK, netCDF4.Dataset(file.name, memory=data, auto_complex=True) as ds:
            held = {"attributes": {k: _plain(ds.getncattr(k)) for k in ds.ncattrs()},
                    "variables": {name: {"dimensions": list(v.dimensions),
                                         "attributes": {k: _plain(v.getncattr(k)) for k in v.ncattrs()},
                                         "values": numpy.ma.getdata(v[:]).tolist()}
                                  for name, v in ds.variables.items()}}
    except OSError as exc:
        return Read(True, None, say("is not netCDF: {why}", why=Sentence.plain(str(exc))))
    try:
        return Read(True, validate(model, held, file))
    except error as exc:
        return Read(True, None, exc.summary())


def _plain(value: Any) -> Any:
    """An attribute as netCDF4 gives it, as plain Python: a numpy number its value."""
    return value.item() if hasattr(value, "item") and getattr(value, "shape", None) == () else value


def _own_group(gid: int) -> bool:
    """The account's private group: its primary group, named after it, with no other member."""
    import grp
    import pwd
    try:
        group, me = grp.getgrgid(gid), pwd.getpwuid(os.getuid())
    except KeyError:
        return False
    return gid == os.getgid() and group.gr_name == me.pw_name and set(group.gr_mem) <= {me.pw_name}


def _replaceable_by_others(info: os.stat_result) -> bool:
    """Another account could rename or replace what this folder holds."""
    if info.st_uid not in (os.getuid(), 0):
        return True  # its owner is another account
    if info.st_mode & stat.S_ISVTX:
        return False  # sticky (/tmp): only an entry's owner may rename or remove it
    return bool(info.st_mode & stat.S_IWOTH) or bool(info.st_mode & stat.S_IWGRP and not _own_group(info.st_gid))


def private_dir(path: Path, *, make: bool = True) -> Path:
    """``path``, made if absent — each folder made here 0700 — and entered by this account
    alone. Refused, naming the folder, when it is another account's, or a folder above it
    lets another account replace what is inside: owned by another account, or writable by
    others and not sticky (a group's write counts unless the group is this account's own).
    ``make=False``: only the refusals, nothing made or changed — what a plan checks."""
    path = Path(path)
    chain, there = [path, *path.parents], nearest_existing(path)
    missing = chain[:chain.index(there)] if there is not None else chain   # the folders not made yet
    if not make:
        if missing and there is not None:
            for above in [there.resolve(), *there.resolve().parents]:
                if _replaceable_by_others(above.stat()):
                    raise UsageError(say("{above} lets other accounts replace what is inside it, so {path} below "
                                         "it cannot be kept private", above=above, path=path), code="not-private",
                                     subject=str(path))
            return path
    for folder in reversed(missing):
        folder.mkdir(mode=PRIVATE_DIR)
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or info.st_uid != os.getuid():
        raise UsageError(say("{path} is not a folder this account owns", path=path), code="not-private",
                         subject=str(path))
    if info.st_mode & 0o077 and make:
        os.chmod(path, PRIVATE_DIR)
    for above in path.resolve().parents:
        if _replaceable_by_others(above.stat()):
            raise UsageError(say("{above} lets other accounts replace what is inside it, so {path} below it "
                                 "cannot be kept private", above=above, path=path), code="not-private",
                             subject=str(path))
    return path


def open_private(path: Path, mode: str) -> IO:
    """``path`` opened readable by this account alone from its first byte, never through a
    link. ``mode``: ``"a"``/``"ab"`` appends, ``"w"``/``"wb"`` truncates, ``"x"``/``"xb"``
    creates and refuses a file already there."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC
    flags |= os.O_APPEND if "a" in mode else os.O_EXCL if "x" in mode else os.O_TRUNC
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, flags, PRIVATE_FILE)
    if os.fstat(fd).st_mode & 0o077:
        os.fchmod(fd, PRIVATE_FILE)
    binary = "b" in mode
    return os.fdopen(fd, "ab" if binary and "a" in mode else "wb" if binary else "a" if "a" in mode else "w",
                     **({} if binary else {"encoding": "utf-8"}))


# ------------------------------------------------------------ TOML as a document
#
# `config.toml` keeps its comments, its order and its layout through every edit `config set`
# makes: read as a document, changed key by key, written whole and atomically. A project's
# files are only read so: a part's text as its file holds it (projects.md § 6). A template's
# keys are read with the comments above them, their help (projects.md § 7).

Key = tuple[str, ...]
#: A TOML text read as a document: its comments, its order and its layout kept.
TOMLDocument = tomlkit.TOMLDocument


def exact_number(text: str) -> Decimal | float:
    """A TOML float, from the text the person wrote — `0.1`, `-3.0`, `1e-9`, `1_000.5` — as the
    exact rational it states, a decimal held exactly: `0.1` is 1/10, never a binary float's value
    (core.md § 11, "Exact"). TOML's `inf` and `nan` state no rational, and stay the binary floats
    they name, which no number of a quantity is. The one reading of a TOML number's text: every
    declared file's floats reach their model through it (`schema.load_text`)."""
    held = Decimal(text)
    return held if held.is_finite() else float(text)


def read_document(path: Path, empty: str = "") -> TOMLDocument:
    """``path`` as an editable document, its comments kept; ``empty`` when it does not exist."""
    path = Path(path)
    return toml_document(path.read_text(encoding="utf-8") if path.exists() else empty)


def toml_document(text: str) -> TOMLDocument:
    """A TOML text as `read_document` reads a file, its comments and order kept — the door's text a
    person typed, read here alone (core.md § 4); a ValueError, with why, for a text that is not
    TOML."""
    try:
        return tomlkit.parse(text)
    except tomlkit.exceptions.ParseError as exc:
        raise ValueError(str(exc)) from None


def write_document(path: Path, doc: TOMLDocument) -> Path:
    return atomic_write_text(path, tomlkit.dumps(doc))


def plain_value(text: str) -> Any:
    """A TOML inline value as a person types it — `"1 nm"`, `2`, `[0, 0]`, `{ kind = "x" }` —
    as plain Python: a number, text, a list, a dict; or ValueError."""
    try:
        doc = tomlkit.parse(f"value = {text}")
    except tomlkit.exceptions.TOMLKitError as exc:
        raise ValueError(say("{text} is not a TOML value: {why}", text=text, why=Sentence.plain(str(exc)))) from None
    if list(doc) != ["value"]:
        raise ValueError(say("{text} is not one TOML value", text=text))
    return doc.unwrap()["value"]


def _parent(doc: Any, key: Key, create: bool) -> Any:
    node = doc
    for part in key[:-1]:
        if part not in node:
            if not create:
                raise KeyError(".".join(key))
            node[part] = tomlkit.table() if isinstance(node, (tomlkit.TOMLDocument, tomlkit.items.Table)) \
                else tomlkit.inline_table()
        node = node[part]
        if not isinstance(node, (dict, tomlkit.items.Table, tomlkit.items.InlineTable)):
            raise KeyError(f"{'.'.join(key)}: {part} is a value, not a table")
    return node


def document_set(doc: Any, key: Key, value: Any) -> None:
    """``key`` set to ``value``, every table on the way made when absent. A table set over a
    table already there is changed in place, key by key — a key the value leaves out removed —
    so its form, its order and its comments stay; a key not there yet goes directly under the
    line that shows it commented out, so it stands under its help (config.md § 3.2)."""
    parent = _parent(doc, key, create=True)
    held = parent.get(key[-1]) if hasattr(parent, "get") else None
    if isinstance(value, dict) and isinstance(held, (tomlkit.items.Table, tomlkit.items.InlineTable)):
        _merge(held, value)
    elif held is None and (at := _shown_at(parent, key[-1])) is not None:
        _body(parent)._insert_at(at + 1, key[-1], value)   # tomlkit's own insertion: its index kept whole
    else:
        parent[key[-1]] = value


def _body(table: Any) -> Any:
    return table if isinstance(table, tomlkit.TOMLDocument) else table.value


def _shown_at(table: Any, name: str) -> int | None:
    """Where in ``table`` the last comment line showing the key ``name`` stands, when a line
    follows it; None otherwise, where an appended key lands as well."""
    if not isinstance(table, (tomlkit.TOMLDocument, tomlkit.items.Table)):
        return None
    body = _body(table).body
    shows = [i for i, (k, item) in enumerate(body) if k is None and isinstance(item, tomlkit.items.Comment)
             and [(c.path, c.header) for c in key_comments(item.as_string())] == [((name,), False)]]
    return shows[-1] if shows and shows[-1] < len(body) - 1 else None


def _merge(table: Any, value: dict) -> None:
    for gone in [k for k in table if k not in value]:
        del table[gone]
    for k, v in value.items():
        if isinstance(v, dict) and isinstance(table.get(k), (tomlkit.items.Table, tomlkit.items.InlineTable)):
            _merge(table[k], v)
        elif k not in table or table[k] != v:
            table[k] = v


@dataclass(frozen=True)
class KeyComment:
    """A key or table header a TOML text writes, or shows commented out, and the comment lines
    directly above it (projects.md § 7)."""

    path: Key        # its keys from the text's root, as TOML reads them: `("numerics", "solver", "kind")`
    line: int        # its line, from 1
    header: bool     # a table header, `[numerics.solver]`, rather than a key
    shown: bool      # commented out: a key the text leaves unset, shown under its help
    value: Any       # what it sets or shows, as TOML reads it; None for a header
    comment: str     # the comment lines directly above it that are no key, read without their `#`
                     # and joined by single spaces; "" when there are none


_PART = rf'{BARE.pattern}|"(?:[^"\\\n]|\\.)*"|\'[^\'\n]*\''
_WRITES = re.compile(rf'\s*(\[\[?)?\s*((?:{_PART})(?:\s*\.\s*(?:{_PART}))*)\s*(?:\]\]?|=)')


def key_comments(text: str) -> list[KeyComment]:
    """Every key and table header ``text`` writes or shows commented out, in order, each with
    the comment above it — the one reader of a template's help (projects.md § 7). The comment
    lines directly above a key, with no blank line between, are its help; a comment line that
    reads as a TOML key or table header is itself a key, shown — on one line — under its help;
    a comment followed by a blank line is the text's prose. A shown header heads the shown keys
    after it, until a key is set; a key's path is the table it stands in and its own keys."""
    lines = text.splitlines()
    found: list[KeyComment] = []
    table: Key = ()
    shown_table: Key = ()
    above: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        start, i = i, i + 1
        if not line:
            above = []
            continue
        shown = line.startswith("#")
        if shown:
            written = _written(line[1:].strip())
        else:                                   # a statement: the fewest lines that read as TOML
            end = next((j for j in range(i, len(lines) + 1) if _written("\n".join(lines[start:j]))), i)
            written, i = _written("\n".join(lines[start:end])), end
        if written is None:
            above = above + [line[1:].strip()] if shown else []
            continue
        keys, header, value = written
        path = keys if header else (shown_table if shown else table) + keys
        if header:
            shown_table = path
            table = table if shown else path
        elif not shown:
            shown_table = table
        found.append(KeyComment(path=path, line=start + 1, header=header, shown=shown, value=value,
                                comment=" ".join(a for a in above if a)))
        above = []
    return found


def head(text: str) -> str:
    """The prose ``text`` opens with, read as `key_comments` reads a key's comment: its comment
    lines before its first blank line, each without its `#`, joined by single spaces — a
    template's head, which names its chapter of the manual (projects.md § 7). Nothing where those
    lines stand directly above a key, set or shown commented out, whose help they are, or where the
    text opens with none."""
    said: list[str] = []
    for line in (held.strip() for held in text.splitlines()):
        if not line:
            break
        if not line.startswith("#") or _written(line[1:].strip()) is not None:
            return ""                    # a key, set or shown: the lines above it are its help
        said.append(line[1:].strip())
    return " ".join(s for s in said if s)


_STEP = re.compile(rf'\s*(?:\.\s*)?(?:({_PART})|\[(\d+)\])')


def _steps(key: str) -> tuple[str | int, ...] | None:
    """A key path as a file writes it (core.md § 2: `builds[1].options`, `axes."mesh:fine:size"`) as
    its steps: each key as TOML reads it, each list's item by its index; None where it is none."""
    steps: list[str | int] = []
    at = 0
    while at < len(key):
        found = _STEP.match(key, at)
        if found is None:
            return None
        name, index = found.groups()
        steps.append(int(index) if index is not None else next(iter(tomllib.loads(f"{name} = 0"))))
        at = found.end()
    return tuple(steps)


def key_line(text: str, key: str) -> int | None:
    """The line, from 1, a TOML text writes the key ``key`` at — a key path as a file writes it — or,
    where it writes no line of its own for it (a key of an inline table, a key its table leaves out),
    the line of the nearest key or table along its path that it writes: where a finding at that key
    is opened (core.md § 10). None where it writes none of them."""
    steps = _steps(key) if key else None
    if not steps:
        return None
    lines = text.splitlines()
    best, depth = None, 0
    raw: Key = ()
    table: tuple[str | int, ...] = ()
    lists: dict[Key, int] = {}
    for found in key_comments(text):
        if found.shown:
            continue
        if found.header:
            raw = found.path
            if lines[found.line - 1].lstrip().startswith("[["):     # a list of tables: its next item
                lists[raw] = lists.get(raw, -1) + 1
                table = (*raw, lists[raw])
            else:                                                    # a table inside a list's newest item
                inner = max((k for k in lists if raw[:len(k)] == k), key=len, default=None)
                table = (*inner, lists[inner], *raw[len(inner):]) if inner is not None else raw
            path = table
        else:
            path = (*table, *found.path[len(raw):])
        if len(path) > depth and steps[:len(path)] == path:
            best, depth = found.line, len(path)
    return best


def _written(statement: str) -> tuple[Key, bool, Any] | None:
    """The keys ``statement`` writes, whether it is a table header, and its value; None when
    it is no TOML key or header."""
    try:
        data = tomllib.loads(statement)
    except tomllib.TOMLDecodeError:
        return None
    match = _WRITES.match(statement)
    if not data or not match:
        return None
    keys: Any = tomllib.loads(f"{match.group(2)} = 0")     # its keys as TOML reads them, quotes undone
    path: list[str] = []
    while isinstance(keys, dict):
        (key, keys), = keys.items()
        path.append(key)
    value: Any = None if match.group(1) else data
    for key in path if not match.group(1) else ():
        value = value[key]
    return tuple(path), bool(match.group(1)), value


def _inline(value: Any) -> Any:
    """A plain value as an inline TOML item: a table inline, a list's tables inline in it."""
    if isinstance(value, dict):
        table = tomlkit.inline_table()
        table.update({k: _inline(v) for k, v in value.items()})
        return table
    if isinstance(value, list):
        array = tomlkit.array()
        array.extend(_inline(v) for v in value)
        return array
    if isinstance(value, (Fraction, Decimal)):     # an exact number, as the TOML number it is
        text = str(value) if isinstance(value, Decimal) and value.is_finite() else number_text(Fraction(value))
        if text is None:
            raise ValueError(f"{value} has no decimal, and a TOML number is written as one")
        if not any(mark in text for mark in ".eE"):            # a decimal as written: `1.9370`, `1E-9`
            return tomlkit.items.Integer(int(text), tomlkit.items.Trivia(), text)
        return tomlkit.items.Float(float(text), tomlkit.items.Trivia(), text)
    return tomlkit.item(value)


@dataclass(frozen=True)
class CommentedKey:
    """A key a person's file leaves unset, shown commented out under its help with ``value`` as
    what it would take — an empty table: its header alone (projects.md § 7)."""

    value: Any


@dataclass(frozen=True)
class Inline:
    """A table written on its key's line, `{value = 0.5, unit = "um"}` — a quantity, as a person
    writes one (core.md § 11) — never under a header of its own."""

    value: Mapping[str, Any]


def commented_text(data: Mapping[str, Any], comment: Callable[[Key], str | None], prose: str = "") -> str:
    """``data``, plain values, as the TOML text of a file a person reads and edits as their own
    (projects.md § 7) — what `key_comments` reads back: ``prose``'s lines first, each a comment,
    and a blank line; then each key under ``comment(path)``, its path from the root as
    `key_comments` gives it — a list's index left out — as one comment line, none where it
    gives None; a table under its own header, a list of tables each table under its own, an
    `Inline` one on its key's line; a `CommentedKey` value commented out. A blank line stands before
    each key at the top and each header; the keys of one table follow each other."""
    doc = tomlkit.document()
    for line in prose.splitlines():
        doc.add(tomlkit.comment(line))
    _commented(doc, (), data, comment)
    _unindented(doc)
    return tomlkit.dumps(doc)


def _commented(table: Any, at: Key, data: Mapping[str, Any], comment: Callable[[Key], str | None]) -> None:
    """``data``'s keys added to ``table``, the document or a table at ``at``, as `commented_text`
    writes them."""
    for key, value in data.items():
        path, held = (*at, key), value.value if isinstance(value, CommentedKey) else value
        tables = isinstance(held, list) and bool(held) and all(isinstance(v, dict) for v in held)
        header, said = isinstance(held, dict) or tables, comment(path)
        if header and at or not at and len(table.body):
            table.add(tomlkit.nl())
        if said is not None:
            table.add(tomlkit.comment(said))
        if isinstance(value, CommentedKey):
            shown = f"[{'.'.join(tomlkit.key(k).as_string() for k in path)}]" if held == {} else \
                f"{tomlkit.key(key).as_string()} = {toml_line(held)}"
            table.add(tomlkit.comment(shown))
        elif isinstance(value, Inline):
            table.add(key, _inline(dict(value.value)))
        elif isinstance(held, dict):
            own = tomlkit.table(is_super_table=False)
            _commented(own, path, held, comment)
            table.add(key, own)
        elif tables:
            each = tomlkit.aot()
            for i, entry in enumerate(held):
                own = tomlkit.table(is_super_table=False)
                _commented(own, path, entry, comment)
                if i < len(held) - 1:                # the next table's help stands at this one's end
                    own.add(tomlkit.nl())
                    if said is not None:
                        own.add(tomlkit.comment(said))
                each.append(own)
            table.add(key, each)
        else:
            table.add(key, _inline(value))


def _unindented(item: Any) -> None:
    """Every header in ``item`` written where its line stands, with no blank line tomlkit puts
    before it: `commented_text` writes its own, so a header stays directly under its help."""
    if isinstance(item, tomlkit.items.AoT):
        for table in item.body:
            _unindented(table)
        return
    if isinstance(item, tomlkit.items.Table):
        item.trivia.indent = ""
    for _, child in _body(item).body if isinstance(item, (tomlkit.TOMLDocument, tomlkit.items.Table)) else ():
        _unindented(child)


#: What opening a path to read raises where no file is there: nothing, a folder, or a path through a file.
_NO_FILE = (FileNotFoundError, IsADirectoryError, NotADirectoryError)


def read_text(path: Path) -> str | None:
    """A file's text as its bytes hold it — line endings kept, UTF-8 — or None when no file is there."""
    held = read_bytes(path)
    return held.decode("utf-8") if held is not None else None


def read_bytes(path: Path) -> bytes | None:
    """A file's bytes, or None when no file is there: looked at by opening it, never by asking whether
    it is there, so a read resting on its absence notes it (api.md § 2.4)."""
    try:
        with open(path, "rb") as fh:
            return fh.read()
    except _NO_FILE:
        return None


def sha256(path: Path) -> str | None:
    """A file's sha256 over its bytes, read a block at a time, or None when no file is there — looked
    at by opening it (`read_bytes`): the one digest of a file (core.md § 4)."""
    try:
        fh = open(path, "rb")
    except _NO_FILE:
        return None
    digest = hashlib.sha256()
    with fh:
        while block := fh.read(BLOCK):
            digest.update(block)
    return digest.hexdigest()
