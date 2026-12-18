"""The JUnit report pytest writes for an upstream suite's named tests (envs.md § 6.4), read
by the check runner as a generic reader, on what the runner read. Standard library only, as
everything under `engines/`, and the message renderer, by which it says what does not hold (core.md
§ 12)."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

try:                                     # femkit's own process, or a check run with its checkout
    from femkit.core.sentence import Sentence, numeral, say
except ImportError:                      # beside it
    from sentence import Sentence, numeral, say

if TYPE_CHECKING:
    from femkit.engines import Output

FILE = "junit.xml"   # in the check's own folder


def relative_nodes(tests: list[str]) -> tuple[PurePosixPath, list[str]]:
    """The deepest folder holding every named test, and the node IDs relative to it — the
    root pytest runs from, as the upstream suite's own runner does."""
    files = [PurePosixPath(node.split("::", 1)[0]) for node in tests]
    common: list[str] = []
    for column in zip(*(f.parent.parts for f in files)):
        if len(set(column)) != 1:
            break
        common.append(column[0])
    root = PurePosixPath(*common)
    return root, [str(f.relative_to(root)) + "::" + node.split("::", 1)[1] for f, node in zip(files, tests)]


def _case(node: str) -> str:
    """How pytest's report names a node `dir/file.py::Class::test`: its module and classes
    dotted, then `::` and the test — `dir.file.Class::test`."""
    file, *parts = node.split("::")
    return ".".join([file.removesuffix(".py").replace("/", "."), *parts[:-1]]) + "::" + parts[-1]


def read(output: Output) -> dict:
    """Exactly the named tests ran, once each, and passed — none skipped, missing or extra;
    ValueError, with the reason, otherwise."""
    nodes = list(output.tests)
    held = output.written(FILE).get(FILE)
    if held is None:
        raise ValueError(say("pytest wrote no {file}", file=FILE))
    try:
        root = ET.fromstring(held)
    except ET.ParseError as exc:
        raise ValueError(say("{file} does not parse: {why}", file=FILE, why=Sentence.plain(str(exc)))) from None
    observed: Counter = Counter()
    for suite in (list(root) if root.tag == "testsuites" else [root]):
        for case in suite.iter("testcase"):
            bad = next((tag for tag in ("failure", "error", "skipped") if case.find(tag) is not None), None)
            if bad:
                raise ValueError(say("{test}: {verdict}", test=f"{case.get('classname')}::{case.get('name')}",
                                     verdict=say(bad)))
            observed[f"{case.get('classname')}::{case.get('name')}"] += 1
    expected = Counter(_case(n) for n in relative_nodes(nodes)[1])
    if observed != expected:
        def tally(tests: Counter) -> list:
            return [say("{test} ({count}×)", test=name, count=numeral(n)) if n > 1 else name
                    for name, n in sorted(tests.items())]
        raise ValueError(say("the report holds {observed}, not the named tests {expected}", observed=tally(observed),
                             expected=tally(expected)))
    return {"tests": len(nodes), "passed": sum(observed.values())}
