"""The check frame (projects.md § 6; models.md §§ 3, 11.1): what each part kind's check is handed,
the project's definitions resolved once, a finding made at its part's file and key, and the run in
the chain's order — on a copy of a template, with checks of the test's own registered as a
package's are."""

from __future__ import annotations

import pytest

from tests import kit
from tests.kit import slab  # noqa: F401 -- a fixture
from femkit import registry
from femkit.core import actions
from femkit.core.sentence import Piece, say
from femkit.models import definitions
from femkit.projects import checking, door, schemas
from femkit.projects import state as part_state

def test_each_loaded_part_is_checked_and_the_findings_come_errors_first_each_in_the_chains_order(slab):
    """Fails if a registered check is not handed each loaded part of its kind with the frame, is
    handed a part that does not load, or if the findings — the door's, the checks', a note — do
    not come the errors first, then the warnings, then the notes, each part by part in the chain's
    order — by rank, then the kind's place, then name — those on no part last; or if a check's
    finding does not carry its part's file, its key and what would be right as the file writes it,
    or a part's state is moved by a warning or a note (models.md § 11.2: "`project check` gives errors
    first, then warnings, then notes, each group in the chain's order"; projects.md § 4: "The chain's
    order: by rank, then the kind's place in this file, then name"; § 8: a warning or a note "changes
    no part's state"; core.md § 10)."""
    (slab / "mesh/uniform.toml").write_text("size = \n")                        # unloadable
    (slab / "notes.txt").write_text("")                                         # a stray
    seen: list[str] = []

    def study(c: checking.Checking, part: door.ProjectPart):
        seen.append(str(part.address))
        yield c.issue(part, "steps", "potential", "kind", code="no-such-kind", sentence=say("m"), choices=["stationary"])

    def physics(c: checking.Checking, part: door.ProjectPart):
        seen.append(str(part.address))
        assert c.opened.part(part.address) is part and c.properties and c.formulations
        return [c.issue(part, "conditions", "left", "kind", code="wrong-kind", sentence=say("m"), right="potential")]

    def mesh(c, part):
        raise AssertionError("a part that does not load is never checked")

    def material(c: checking.Checking, part: door.ProjectPart):
        seen.append(str(part.address))
        return [c.issue(part, "properties", code="a-note", sentence=say("m"), severity="info"),
                *([c.issue(part, "display", code="a-warning", sentence=say("m"), severity="warning")]
                  if part.address.name == "dielectric_1" else [])]

    with kit.own_parts(checks={"models.study": study, "models.physics": physics, "geometry.recipe": mesh,
                               "materials.material": material}):
        opened = kit.opened(slab)
        found = checking.run(opened, kit.ctx(), definitions.defined(opened, kit.ctx(), compute=False))
    states = part_state.observe(kit.ctx(), opened, found, {}, ())
    mine = [i for i in found if i.message == "m" or i.code in ("unloadable", "stray")]   # the test's own, the door's
    assert [(i.code, i.subject, i.file, i.key, i.right, i.choices, i.severity) for i in mine] == [
        ("wrong-kind", "physics:electrostatics:conditions.left.kind", "physics/electrostatics.toml",
         "conditions.left.kind", '"potential"', (), "error"),
        ("unloadable", "mesh:uniform", "mesh/uniform.toml", None, None, (), "error"),
        ("no-such-kind", "study:potential_distribution:steps.potential.kind", "studies/potential_distribution.toml",
         "steps.potential.kind", None, ('"stationary"',), "error"),
        ("a-warning", "material:dielectric_1:display", "materials/dielectric_1/material.toml", "display", None, (),
         "warning"),
        ("stray", "notes.txt", "notes.txt", None, None, (), "warning"),
        ("a-note", "material:dielectric_1:properties", "materials/dielectric_1/material.toml", "properties",
         None, (), "info"),
        ("a-note", "material:dielectric_2:properties", "materials/dielectric_2/material.toml", "properties",
         None, (), "info")]
    assert [i.severity for i in found] == sorted((i.severity for i in found), key=checking.SEVERITIES.index)
    assert sorted(seen) == ["material:dielectric_1", "material:dielectric_2", "physics:electrostatics",
                            "study:potential_distribution"]
    assert [(states[a].state.value, states[a].word) for a in ("material:dielectric_1", "mesh:uniform",
                                                              "physics:electrostatics")] == [
        ("complete", "up to date"), ("unloadable", "needs attention"), ("errors", "needs attention")]


def test_every_finding_at_a_key_of_a_toml_part_names_the_line_its_key_stands_at(slab):
    """Fails if a finding at a key of a part's TOML file — a check's, or the door's for a key its
    schema does not allow — does not carry the line that key stands at, read from the file's own
    text as a Python file's line is, or carries one for a finding at no key; or if the finding on a
    part whose file is not TOML carries no line, though tomllib says where it stopped reading it
    (core.md § 10: `line`, "Every finding at a key has it, in a TOML file as in a Python file; the
    door reads it from the file's text"; § 2: "Why a text is not TOML is said in plain words at its
    line"; web.md § 7.4)."""
    physics = slab / "physics/electrostatics.toml"
    mesh = slab / "mesh/uniform.toml"
    mesh.write_text(mesh.read_text() + "\nszie = 1\n")
    (slab / "notes.txt").write_text("")                                          # a stray: at no key

    def check(c: checking.Checking, part: door.ProjectPart):
        return [c.issue(part, "conditions", "left", "kind", code="wrong-kind", sentence=say("m"))]

    with kit.own_parts(checks={"models.physics": check}):
        opened = kit.opened(slab)
        found = {i.code: i for i in checking.run(opened, kit.ctx(), definitions.defined(opened, kit.ctx(),
                                                                                       compute=False))}
    lines = physics.read_text().splitlines()
    left = next(n for n, line in enumerate(lines, 1) if line.strip() == "[conditions.left]")
    kind = next(n for n, line in enumerate(lines[left:], left + 1) if line.strip().startswith("kind"))
    assert found["wrong-kind"].line == kind
    assert found["unloadable"].line == len(mesh.read_text().splitlines()) and found["unloadable"].key == "szie"
    assert found["stray"].line is None
    lines = mesh.read_text().splitlines()
    lines.insert(3, 'note = "not closed')
    mesh.write_text("\n".join(lines) + "\n")
    (found,) = [i for i in kit.opened(slab).issues if i.code == "unloadable" and i.subject == "mesh:uniform"]
    assert (found.file, found.line) == ("mesh/uniform.toml", 4)


def test_a_refusal_becomes_a_finding_one_way_placed_where_the_person_opens_its_part(slab):
    """Fails if a refusal made a finding in a project loses its code, its subject, its next steps
    or its sentence — its values among it — where no other sentence is given, or keeps its own where
    one is; or — about a part or a value in it — is not placed where the person opens it: the part's
    file, the key and the line it stands at, read by the door; or one about no part is given a
    file; or one naming no subject becomes a finding at all (core.md § 10: `Issue.of`, "its code,
    subject, next and sentence kept, unless another sentence is given: the one way, never by hand";
    § 9: every refusal names its subject; projects.md § 6)."""
    from femkit.core.errors import Refused, Unstated
    from femkit.projects.requests import PROJECT_CHECK
    opened = kit.opened(slab)
    about = Unstated(say("no engine takes the mesh {mesh}", mesh="uniform"), (actions.command(PROJECT_CHECK, project="slab"),),
                     code="no-input", subject="study:potential_distribution:mesh")
    given = say("its stages wait")
    found = door.finding_of(opened, about, "warning", given)
    lines = (slab / "studies/potential_distribution.toml").read_text().splitlines()
    assert (found.severity, found.code, found.subject, found.sentence, found.next) == (
        "warning", "no-input", "study:potential_distribution:mesh", given, about.next)
    assert (found.file, found.key, found.line) == (
        "studies/potential_distribution.toml", "mesh", lines.index('mesh = "uniform"') + 1)
    kept = door.finding_of(opened, about, "warning")
    assert kept.sentence == about.sentence and kept.sentence.values == {"mesh": (Piece("uniform", True),)}
    elsewhere = door.finding_of(opened, Refused(say("the record is stale"), code="stale", subject="local"), "warning")
    assert (elsewhere.subject, elsewhere.file, elsewhere.key, elsewhere.line) == ("local", None, None, None)
    with pytest.raises(TypeError):
        door.finding_of(opened, Refused(say("about nothing"), code="stale"), "warning")


def a_note(c: checking.Checking, part: door.ProjectPart):
    """A check of the test's own: one note on each study."""
    yield c.issue(part, "component", code="a-note", sentence=say("m"), severity="info")


@pytest.mark.parametrize("changes, counted", [
    ([], {"info": 1}),
    ([("notes.txt", "")], {"warning": 1, "info": 1}),
    ([("notes.txt", ""), ("mesh/uniform.toml", "size = \n")], {"error": 1, "warning": 1, "info": 1}),
], ids=["notes alone", "a warning", "an error and a warning"])
def test_project_check_offers_the_first_error_as_its_next_step_and_else_the_parts_steps(slab, changes, counted):
    """Fails if `project check` offers, as its next steps, a warning's or a note's — a warning or a
    note is never the next step — or the parts' next steps beside an error standing, rather than the
    first error's; or the first error's while no error stands; or counts its findings otherwise than
    as errors, warnings and notes (models.md § 11.2: "The first is the project's next step. While an
    error stands, the parts' next steps are not offered beside it"; projects.md § 8; web.md § 8.4:
    "first error in the chain's order, else the parts' next steps")."""
    from collections import Counter
    for file, text in changes:
        (slab / file).write_text(text)
    with kit.own_parts(checks={"models.study": a_note}):
        result = kit.run("project.check", project="slab")
    assert Counter(i.severity for i in result.issues) == counted
    first = next((i for i in result.issues if i.severity == "error"), None)
    prepped = "study.prep" in {a.call.operation for a in result.next if a.call}
    assert (result.next, prepped) == ((list(first.next), False) if first is not None else (result.next, True))


def test_the_next_steps_follow_the_findings_in_the_text_a_person_reads(slab):
    """Fails if `project check`, while only notes stand, does not offer the parts' next steps — a
    study's prep — or offers them otherwise than in its report's next block, after every other: the
    one renderer writes the findings after a report's other blocks and before its next blocks
    (`text.report`), so they follow the findings (models.md § 11.2: "With none, the parts' next steps
    follow the findings"; web.md § 7.7; api.md § 4.4)."""
    from femkit.core import view
    with kit.own_parts(checks={"models.study": a_note}):
        result = kit.run("project.check", project="slab")
    assert result.issues and {i.severity for i in result.issues} == {"info"}
    *before, last = result.report.blocks
    assert isinstance(last, view.Next) and last.actions == result.next and "study.prep" in {
        a.call.operation for a in result.next if a.call}
    assert not any(isinstance(b, view.Next) for b in before)


def test_a_part_modules_name_registered_again_replaces_what_it_registered_and_no_other_names():
    """Fails if registering a name again does not replace what that name registered — a module of
    parts' schemas and checks, with the door and the check frame — or touches what another name
    registered: a test's own, taken back by its name registered with nothing, would stay for every test
    its process runs after it, or take femkit's own with it (api.md § 6: "the same name registered
    again replaces what it registered"; testing.md § 2.1)."""
    registry.operations()
    femkits = checking.registered()

    def check(c, part):
        return iter(())

    try:
        registry.register_parts("tests.again", checking.Registration(schemas={"tests.again": kit.StandIn},
                                                                     checks={"models.physics": check}))
        assert checking.registered()["models.physics"] == (*femkits["models.physics"], check)
    finally:
        registry.register_parts("tests.again", checking.Registration())
    assert checking.registered() == femkits and "tests.again" not in schemas.registered()