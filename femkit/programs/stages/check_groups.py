"""The solve's groups check (geometry.md § 7.1, item 4; workflow.md § 2.1), run in the solve's run
before the engine starts (`before`, jobs.md § 2; § 4, block 12):

    python check_groups.py ON_GROUPS GROUPS BEFORE

ON_GROUPS is the `on_groups` document folder writing derived from the solve's writer input: each
group the input states something on, with its level; the properties the formulation reads; and, at
each set of the case's loop, each value that fixes an unknown on a group, and each property's value
on each group a material fills, each in SI with its unit. GROUPS is the built geometry's `groups`
document, from the run the solve's mesh was made from: each group's pieces, and each body piece's
faces. BEFORE is where its verdict goes, its run's `before.json` (`documents.before_judged`).

At each set it holds, in order — in a run of sets, each set's run holds its own, that set alone, so a
set it stops stops alone (jobs.md § 5.6) — it stops the run before the engine, naming the groups,
where:

- `two-values`: two groups give one piece two values of one thing. Each fixes an unknown, at
  different values, on a piece both cover — a group covers its pieces, and a body it holds its faces
  too, on its surface and inside it (`mesh_report.covered`); or each fills a body piece they share, by
  the one reading of it (`mesh_report.sharing`), with a material whose property the formulation reads,
  at different values, a piece some group holds apart. It names both groups, what they set, both
  values and the set. The same value on both stands;
- `unassigned`: a piece of a body group, where the formulation reads a property, takes a material
  from no group and is held by none. It names the body groups holding such pieces and the
  properties.

It exits 0 when it passed, otherwise 1, its last line the reason; a document not of its shape, or a
call of other arguments, fails it, `malformed`, exit 2. A program run in the stage's job with
`documents.py`, `mesh_report.py` and the message renderer, `sentence.py`, travelling with it (framework.md § 1):
the standard library and those alone.
"""

import sys

from femkit.core.sentence import number_text, say
from femkit.programs import documents, mesh_report

#: The codes it stops a run with (geometry.md § 7.1, item 4).
TWO_VALUES, UNASSIGNED = "two-values", "unassigned"
USAGE = "python check_groups.py ON_GROUPS GROUPS BEFORE"


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        return documents.stop(say("usage: {usage}", usage=USAGE), 2)
    on_file, groups_file, before = argv
    try:
        on = documents.read(on_file, documents.ON_GROUPS)
        built = documents.read(groups_file, documents.GROUPS)
    except documents.Malformed as exc:
        documents.before_judged(before, (documents.MALFORMED, exc.sentence))
        return 2
    for one in on["sets"]:
        reason = stopped(on, built, one)
        if reason is not None:
            return documents.before_judged(before, reason)
    print(say("no piece holds two values, and every body piece takes a material or is held"), flush=True)
    return documents.before_judged(before, None)


def stopped(on: dict, built: dict, one: dict):
    """Why the set ``one`` of the `on_groups` document ``on`` stops the run on the built geometry
    ``built``, a code and its sentence; None where it does not."""
    frame, known = built["dimension"], built["groups"]
    held = set()                     # the body pieces a group holds: no property is read or asked there
    for by_group in one["fixed"].values():
        for g in by_group:
            if g in known and on["groups"].get(g) == documents.BODY:
                held |= mesh_report.pieces(built, g)
    for what, by_group in sorted(one["fixed"].items()):
        covers = {g: mesh_report.covered(built, g) for g in by_group if g in known}
        named = sorted(covers)
        for i, first in enumerate(named):
            for second in named[i + 1:]:
                if by_group[first]["value"] != by_group[second]["value"] and covers[first] & covers[second]:
                    return two(first, second, what, by_group, one["name"])
    for what, by_group in sorted(one["filled"].items()):
        bodies = [g for g in by_group if g in known and on["groups"].get(g) == documents.BODY]
        for (first, second), shared in mesh_report.sharing(built, bodies).items():
            if by_group[first]["value"] != by_group[second]["value"] and \
                    {p for p in shared if p[0] == frame} - held:
                return two(first, second, what, by_group, one["name"])
    missing: dict[str, None] = {}
    bare: dict[str, None] = {}
    for prop in on["properties"]:
        filled = set().union(*(mesh_report.pieces(built, g) for g in one["filled"].get(prop, {}) if g in known))
        for g in sorted(known):
            if known[g]["dimension"] != frame:
                continue
            if {(frame, p["tag"]) for p in known[g]["pieces"]} - filled - held:
                bare[g] = missing[prop] = None
    if bare:
        return UNASSIGNED, say("{groups} {hold} a body piece that takes no material and is held by none, where the "
                               "formulation reads {properties}", groups=list(bare),
                               hold=say("holds" if len(bare) == 1 else "hold"), properties=list(missing))
    return None


def two(first: str, second: str, what: str, by_group: dict, set_name):
    """The stop `two-values`: ``first`` and ``second`` giving one piece two values of ``what``, each
    group's value from ``by_group``, at the set ``set_name`` — none for a case with no loop."""
    values = {g: shown(by_group[g]) for g in (first, second)}
    fields = dict(first=first, second=second, what=what, first_value=values[first], second_value=values[second])
    if set_name is None:
        return TWO_VALUES, say("{first} and {second} give one piece two values of {what}, {first_value} and "
                               "{second_value}: it cannot take both", **fields)
    return TWO_VALUES, say("{first} and {second} give one piece two values of {what}, {first_value} and "
                           "{second_value}, at the set {set}: it cannot take both", set=set_name, **fields)


def shown(valued: dict) -> str:
    """A value of the `on_groups` document as a person reads it, by the one writer of a number a
    person reads, with its unit."""
    value = valued["value"]
    if isinstance(value, dict):
        value = complex(*value["complex"])
    return number_text(value, valued["unit"])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
