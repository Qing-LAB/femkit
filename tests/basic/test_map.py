"""The map of the packages (framework.md § 1) held to the tree and to the contracts: every
directory git keeps under the mapped roots has a row, or lies under a row marked "and below";
every row names a directory or file that is there; every section a row cites is a heading of the
document it names. It reads the tree and the documents alone, the exception testing.md § 3 names
for it."""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CONTRACTS = REPO / "docs" / "contracts"
FRAMEWORK = CONTRACTS / "framework.md"
ROOTS = ("femkit/", "frontend/src/", "scripts/", "tools/", "tests/")
BELOW = ", and below"
CELL = re.compile(r"^`(?P<path>[^`]+)`(?P<below>, and below)?$")
CITED = re.compile(r"(?:\[`[^`]+`\]\((?P<doc>[^)]+)\) )?(?P<sign>§§?) (?P<numbers>[0-9][0-9.,– ]*)")


def kept() -> set[str]:
    """Every file git would keep under the mapped roots: tracked, and untracked but not ignored."""
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
    listed = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", *ROOTS],
                            cwd=REPO, env=env, capture_output=True, timeout=60, check=True).stdout
    return {os.fsdecode(n) for n in listed.split(b"\0") if n and (REPO / os.fsdecode(n)).exists()}


def rows() -> list[tuple[str, bool, str]]:
    """The map's rows: the path, whether it stands for what lies below it too, and its read-first cell."""
    text = FRAMEWORK.read_text(encoding="utf-8")
    section = text.split("\n## 1. ", 1)[1].split("\n## 2. ", 1)[0]
    lines = section.split("\n")
    head = next(i for i, line in enumerate(lines) if line.startswith("| directory or file |"))
    out = []
    for line in lines[head + 2:]:
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip("|").split(" | ")]
        match = CELL.match(cells[0])
        assert match, f"a row's first cell names no path: {cells[0]}"
        out.append((match["path"], bool(match["below"]), cells[3]))
    return out


def headings(doc: Path) -> set[str]:
    """The numbers of a document's numbered headings: `## 4.` gives 4, `### 9.1` gives 9.1."""
    found = set()
    for line in doc.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^#{2,4} ([0-9]+(?:\.[0-9]+)*)\.? ", line)
        if match:
            found.add(match[1])
    return found


def test_every_directory_git_keeps_has_a_row_of_the_map_and_every_row_names_what_is_there():
    """Fails if a directory added under femkit/, frontend/src/, scripts/, tools/ or tests/ has no
    row in framework.md § 1's map, nor lies under a row marked "and below": a brief for work there
    would start from nothing (framework.md § 1; conventions.md § 1). Fails too if a row names a
    directory or file that is no longer there."""
    files = kept()
    directories = {str(Path(f).parent) + "/" for f in files}
    directories |= {str(p) + "/" for f in files for p in Path(f).parents if str(p) != "."}
    mapped = rows()
    own = {path for path, _, _ in mapped}
    below = [path for path, is_below, _ in mapped if is_below]
    missing = sorted(d for d in directories
                     if d.startswith(ROOTS) and d not in own and not any(d.startswith(b) for b in below))
    gone = sorted(path for path in own if path not in directories and path not in files)
    assert not missing, "directories with no row in framework.md § 1:\n" + "\n".join(missing)
    assert not gone, "rows of framework.md § 1 naming nothing that is there:\n" + "\n".join(gone)


def test_every_section_the_map_cites_is_a_heading_of_the_document_it_names():
    """Fails if a row of framework.md § 1's map cites no section, or one its document does not
    hold, as a renumbered section leaves it: the row would send a reader to the wrong rules
    (framework.md § 1)."""
    wrong = []
    for path, _, cell in rows():
        if not CITED.search(cell):
            wrong.append(f"{path}: cites no section")
        for match in CITED.finditer(cell):
            doc = (CONTRACTS / match["doc"]).resolve() if match["doc"] else FRAMEWORK
            numbers = re.split(r"[,–]", match["numbers"])
            held = headings(doc)
            for number in (n.strip().rstrip(".") for n in numbers):
                if number and number not in held:
                    wrong.append(f"{path}: § {number} of {doc.name}")
    assert not wrong, "sections the map cites that are not there:\n" + "\n".join(wrong)
