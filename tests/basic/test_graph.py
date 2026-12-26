"""The project as a graph (models.md § 11.2): a node per part and per object inside one, typed
wires read from the schemas' `ref` annotations and the definitions a quantity uses, each finding on
the node it names, each part's node with a field for every key its file may hold (web.md § 8.3) —
read-only. On a copy of a template."""

from __future__ import annotations

import hashlib
from typing import get_args

import pytest

from tests import kit
from tests.kit import laplace, slab, this_machine, translated  # noqa: F401 -- fixtures
from femkit.core import persist, schema, text, view
from femkit.models import definitions
from femkit.projects import layout


def test_the_graph_holds_each_part_and_object_and_every_reference_between_them(translated):
    """Fails if a part or an object the layout declares has no node — of its family, `part` or
    `object`, with its kind within it, the files it opens as — an object its part's, by
    `part` — and, for a part, its state —
    or a reference a schema's `ref` annotation or a quantity's definition makes is no wire, typed as
    the annotation types it, from what is named to the port of what names it — a definition a part's
    script reads under `defs`, as the static reader finds it, among them, to that part, its port and
    its key the chain read, a group a translator's script reads from the component of each study it
    serves among them — or a form a translator of the project's gives is no wire from that translator
    to each key taking it, typed by the form, a file flowing, so no reference's address or key
    (models.md § 11.2: "a wire runs from each definition and each group a script reads to the part
    whose script reads it"; "the wire of a form a translator of the project's gives runs from that
    translator to the node holding the key that takes it"; `Wire.address`: "none for a file flowing";
    "Ports are typed by the schema"; "The loader reads the same annotation, so the graph and the
    check cannot disagree"; web.md § 7.6: a wire "in one direction everywhere: from what gives or is
    named to what takes or names it" — a study into the observables part reading it; "A port is named
    by its group", a condition's on the condition the key that names it makes; web.md § 2.2)."""
    laplace = translated
    kit.rewrite(laplace / "translators" / "line" / "translate.py", "    side = defs.side\n",
                "    side = defs.side\n    left = defs.groups.left.name\n")
    before = {p: p.read_bytes() for p in laplace.rglob("*") if p.is_file()}
    result = kit.run("project.graph", project="laplace_square")
    nodes = {n.address: n for n in result.graph.nodes}
    assert {a: (n.family, n.kind, n.state) for a, n in nodes.items() if n.part is None} == {
        a: ("part", a.split(":")[0], "complete")
        for a in ("project", "material:vacuum", "component:square", "physics:electrostatics", "mesh:uniform",
                  "observables:midpoint_potential", "study:potential_distribution", "translator:line",
                  "translator:field", "translator:spare", "observables:line_field")}
    assert [f.address for f in nodes["translator:line"].files] == ["translator:line", "translator:line@translate.py"]
    forms = {(w.source, w.target, w.target_port, w.type, w.address, w.key) for w in result.graph.wires
             if w.type.startswith("form/")}
    assert forms == {("translator:line", "translator:field", "takes", "form/along_line", None, None),
                     ("translator:field", "observables:line_field:observables.field_centre", "takes.forms",
                      "form/field_along_line", None, None)}
    assert ("component:square", "left", "translator:line", "left", "groups.left.name") in {
        (w.source, w.source_port, w.target, w.target_port, w.key) for w in result.graph.wires}
    assert ("project:definitions.side", "translator:line", "side", "definition", "side") in {
        (w.source, w.target, w.target_port, w.type, w.key) for w in result.graph.wires}
    left = nodes["physics:electrostatics:conditions.left"]
    assert (left.family, left.kind, left.type, left.part) == ("object", "condition", "potential",
                                                             "physics:electrostatics")
    assert left.files == [] and left.part in nodes              # an object opens as its part's file, by `part`
    assert [f.address for f in nodes["component:square"].files] == ["component:square",
                                                                    "component:square@geometry.py"]
    assert {"project:definitions.side", 'study:potential_distribution:axes."mesh:uniform:size"',
            "study:potential_distribution:steps.potential", "component:square:groups.left"} <= set(nodes)
    wires = {(w.source, w.source_port, w.target, w.target_port, w.type, w.address) for w in result.graph.wires}
    assert wires >= {("component:square", None, "study:potential_distribution", "component", "component",
                      "study:potential_distribution:component"),
                     ("study:potential_distribution", None, "project", "studies", "study", "project:studies"),
                     ("physics:electrostatics", None, "study:potential_distribution:steps.potential", "physics", "physics",
                      "study:potential_distribution:steps.potential.physics"),
                     ("study:potential_distribution", None, "observables:midpoint_potential", "studies", "study",
                      "observables:midpoint_potential:studies"),
                     ("project:definitions.bias", None, "physics:electrostatics:conditions.right", None, "definition",
                      "physics:electrostatics:conditions.right.value")}
    assert len([w for w in result.graph.wires if w.source == "project:definitions.bias" and w.target_port is None]) == 1
    assert {(w.source, w.target, w.target_port, w.type, w.key) for w in result.graph.wires} >= {
        ("project:definitions.side", "component:square", "frame.side", "definition", "frame.side"),
        ("project:definitions.side", "observables:midpoint_potential", "side", "definition", "side")}
    conditions = {a: [(p.name, p.side, p.accepts, p.names) for p in nodes[a].ports]
                  for a in nodes if a.startswith("physics:electrostatics:conditions.")}
    assert conditions == {f"physics:electrostatics:conditions.{g}": [(g, "in", ["group"], [g])]
                          for g in ("left", "right", "sides")}
    assert {p: p.read_bytes() for p in laplace.rglob("*") if p.is_file()} == before


def test_each_finding_sits_on_the_node_it_names_and_one_on_no_part_stays_apart(laplace):
    """Fails if a finding is not among the issues of the most specific node its subject names — a
    condition's, not its physics' — or one on a file that is no part's is on a node (models.md
    § 11.2: "Each node carries the findings that name it"; web.md § 7.6: `issues`, one name)."""
    kit.rewrite(laplace / "physics" / "electrostatics.toml", 'kind = "insulating"', 'kind = "grounded"')
    (laplace / "notes.txt").write_text("")
    result = kit.run("project.graph", project="laplace_square")
    held = {n.address: [i.code for i in n.issues] for n in result.graph.nodes if n.issues}
    assert held["physics:electrostatics:conditions.sides"] == ["no-such-kind"]
    assert "physics:electrostatics" not in held
    assert [(i.code, i.subject) for i in result.issues] == [("stray", "notes.txt")]


def test_mermaid_prints_only_the_diagram_on_the_command_line(laplace):
    """Fails if `project graph --mermaid` on the command line prints anything but the Mermaid text —
    a tag such as `[project graph]` on its first line keeps it from being pasted as it is — or that
    text does not draw the one graph: a box for each part holding its objects, and each wire as one
    plain arrow, none dotted (models.md § 11.1, `project graph [--study S] [--mermaid]`; web.md § 7.6:
    a `Code` block is printed untouched, every wire one way)."""
    from click.testing import CliRunner
    from femkit.cli import build
    out = CliRunner().invoke(build(), ["project", "graph", "--project", "laplace_square", "--mermaid"])
    lines = out.output.splitlines()
    assert out.exit_code == 0 and lines[0] == "flowchart LR"
    graph = kit.run("project.graph", project="laplace_square").graph
    holding = {n.part for n in graph.nodes if n.part is not None}
    assert len(holding) == 6 and sum(line.strip().startswith("subgraph") for line in lines) == len(holding)
    assert sum("-->" in line for line in lines) == len(graph.wires) and not any("-.->" in line for line in lines)


# ------------------------------------------------------------------ the reading order and the block words

READING = ["project", "material:dielectric_1", "material:dielectric_2", "component:slab", "physics:electrostatics",
           "mesh:uniform", "study:potential_distribution", "observables:layer_energies",
           "observables:layer_potentials"]


def test_the_parts_are_listed_by_section_in_the_sections_order_wherever_a_person_reads_them(slab):
    """Fails if the layered capacitor template's description graph, `project check`'s parts table or
    `project graph`'s text and Mermaid text lists its parts in another order than the reading
    order — by section, Definitions, Component, Physics, Mesh, Study, Results, then rank, then the
    kind's place, then name — the observables parts under Results, after the studies they read; or a
    part's or an object's node lacks its section, an object its part's (projects.md § 4; models.md
    § 11.2)."""
    graph = kit.run("project.graph", project="slab").graph
    assert [n.address for n in graph.nodes if n.part is None] == READING
    sections = {n.address: n.section for n in graph.nodes}
    assert [sections[a] for a in READING] == ["Definitions", "Definitions", "Definitions", "Component", "Physics",
                                              "Mesh", "Study", "Results", "Results"]
    assert all(n.section == sections[n.part] for n in graph.nodes if n.part is not None)
    checked = kit.run("project.check", project="slab")
    assert [p.part for p in checked.parts] == READING
    table = next(b for b in checked.report.blocks if isinstance(b, view.Table))
    assert [r["part"] for r in table.rows] == READING
    drawn = next(b for b in kit.run("project.graph", project="slab").report.blocks if isinstance(b, view.Graph))
    rows = text.drawn(drawn)[0].rows
    assert [r["address"] for r in rows if r["address"] in READING] == READING
    mermaid = kit.run("project.graph", project="slab", mermaid=True).text()
    boxes = [line.split('"')[1] for line in mermaid.splitlines() if line.strip().startswith("subgraph")]
    assert boxes == [a for a in READING if any(n.part == a for n in graph.nodes)]


def test_every_part_carries_one_word_and_one_with_an_error_needs_attention(slab):
    """Fails if a part's node carries no word of the vocabulary's closed list, or its word is not
    its state's as `part.toml` declares it — a part with an error *needs attention*, one checked
    whole *up to date* — or an object carries one (projects.md § 8; web.md § 7.6)."""
    with open(slab / "observables" / "layer_energies" / "observe.py", "a", encoding="utf-8") as f:
        f.write("\n\ndef higher():\n    return defs.groups.higher.name\n")
    nodes = {n.address: n for n in kit.run("project.graph", project="slab").graph.nodes}
    words = set(get_args(view.Shows))
    assert all(nodes[a].shows in words for a in READING)
    assert (nodes["observables:layer_energies"].state, nodes["observables:layer_energies"].shows) == (
        "errors", "needs attention")
    assert (nodes["mesh:uniform"].state, nodes["mesh:uniform"].shows) == ("complete", "up to date")
    assert all(n.shows is None for n in nodes.values() if n.part is not None)


def test_each_axis_is_wired_to_what_it_varies_and_a_group_to_each_axis_it_steps(laplace):
    """Fails if a study's axis has no wire from the node of what it varies — the recipe whose value
    it is, the definition — or a group of axes that step together none from each axis it names
    (models.md § 11.2: "its axes, each wired to what it varies ... and its groups that step
    together"; web.md § 7.6: from what is named to what names it)."""
    kit.rewrite(laplace / "studies" / "potential_distribution.toml", '# [together]\n',
                '[axes."project:definitions.bias"]\nvalues = [1, 2, 3]\nunit = "V"\n\n'
                '[together.paired]\naxes = ["mesh:uniform:size", "project:definitions.bias"]\n')
    wires = {(w.source, w.target, w.type) for w in kit.run("project.graph", project="laplace_square").graph.wires}
    size = 'study:potential_distribution:axes."mesh:uniform:size"'
    bias = 'study:potential_distribution:axes."project:definitions.bias"'
    assert {("mesh:uniform", size, "mesh"), ("project:definitions.bias", bias, "definition"),
            (size, "study:potential_distribution:together.paired", "axis"),
            (bias, "study:potential_distribution:together.paired", "axis")} <= wires


# ------------------------------------------------------------------ the graph's shape (web.md § 7.6)

def test_each_file_a_node_opens_as_carries_its_text_and_digest_as_the_project_was_read(laplace):
    """Fails if a node's files are not each a `NodeFile` — its address, its text as the file holds it,
    comments kept, and its SHA-256 — read once from the opened project: a component's contract and
    its script, a part's own file; or an object repeats its part's text rather than naming its part;
    or a file lacks the action that saves it — `project save` of its address and of the SHA-256 the
    project was read with, its new text the one value to fill — so the page would name an operation
    or a field of its own to save a file (web.md § 7.6: "`files` is each file it opens as, a `File
    {address, path, text, sha256, save}`" … "An object has no file of its own: the page shows its
    part's, the node `part` names, so a file's text is sent once"; "Each file the graph gives a node
    carries the action that saves it, `NodeFile.save`"; projects.md § 6)."""
    nodes = {n.address: n for n in kit.run("project.graph", project="laplace_square").graph.nodes}
    folder = laplace / "components" / "square"
    held = {f.address: (f.text, f.sha256) for f in nodes["component:square"].files}
    for address, path in (("component:square", folder / "component.toml"),
                          ("component:square@geometry.py", folder / "geometry.py")):
        assert held[address] == (path.read_text(), hashlib.sha256(path.read_bytes()).hexdigest())
    for f in nodes["component:square"].files:
        assert f.save is not None and f.save.call.operation == "project.save"
        assert f.save.call.request == {"project": "laplace_square", "address": f.address, "sha256": f.sha256}
        assert [x.field for x in f.save.fills] == ["text"]
    (own,) = nodes["mesh:uniform"].files
    assert (own.address, own.text) == ("mesh:uniform", (laplace / "mesh" / "uniform.toml").read_text())
    left = nodes["physics:electrostatics:conditions.left"]
    assert left.files == [] and nodes[left.part].files[0].address == "physics:electrostatics"


def test_each_finding_at_a_file_is_at_one_its_node_or_its_part_opens_as_by_its_path(slab):
    """Fails if a finding a node carries names a file — by its path, as the person opens it — that
    no file its node opens as, or its part's for an object, names by the same path, so the page could
    not mark the finding at its line of that file's text (web.md § 2.2: "Below are the part's
    findings"; core.md § 10)."""
    kit.rewrite(slab / "components" / "slab" / "component.toml", 'material = "dielectric_2"',
                'material = "dielectric_3"')
    kit.rewrite(slab / "physics" / "electrostatics.toml", 'kind = "insulating"', 'kind = "insulting"')
    nodes = {n.address: n for n in kit.run("project.graph", project="slab").graph.nodes}
    at = [(n, i) for n in nodes.values() for i in n.issues if i.file is not None]
    assert {i.file for _, i in at} >= {"components/slab/component.toml", "physics/electrostatics.toml"}
    for node, issue in at:
        opens = nodes[node.part].files if node.part is not None else node.files
        (file,) = [f for f in opens if f.path == issue.file]
        assert issue.line is not None and file.text is not None and issue.line <= len(file.text.splitlines())


def test_a_studys_node_says_the_cases_it_makes_now_and_nothing_of_its_prep_or_an_engine(laplace, this_machine):
    """Fails if a study's node does not carry, as a fact its operation builds, how many cases `study
    prep` makes now — or a part of another kind carries it — or a node says anything of the
    translation: how many cases a prep wrote, or an engine, the engines that can solve a study among
    them — `case list`, `project check`, `study list` and the workflow view say those (web.md § 7.6:
    "the cases a study's `study prep` makes now, or why it cannot. They are never how many are
    written, which is prep's"; models.md § 11.2: "The graph carries no mark of the translation. No
    engine is on a study, nor anything of its cases prepared or done"; the flowchart is the
    structure, never the execution)."""

    def facts() -> dict[str, list[tuple[str, str]]]:
        return {n.address: [(f.label, f.value) for f in n.facts]
                for n in kit.run("project.graph", project="laplace_square").graph.nodes if n.family == "part" and n.facts}

    before = facts()
    assert list(before) == ["project", "study:potential_distribution"]
    assert [v for _, v in before["study:potential_distribution"]] == ["3"]
    kit.apply("study.prep", engine="elmer", project="laplace_square", study="potential_distribution")
    assert facts() == before                                                     # nothing of the prep shows


def test_the_graph_names_the_node_that_heads_it_and_its_report_keeps_that_nodes_description(slab):
    """Fails if `project graph`'s report hands on a graph that does not name the node heading it — the
    project's own part, called by the project's name — or whose head does not say, as its fact, the
    description the project file writes: the page's banner shows that node's facts (web.md § 7.6: "`heads`
    is the node that heads it … The page's banner and its master list open with it"; § 2.2, the banner:
    "its facts: its description, as its file writes it")."""
    project = slab / "project.toml"
    project.write_text(project.read_text().replace(
        "description = ", 'description = "two materials between two held sides"\n# was: description = ', 1))
    graph = next(b for b in kit.run("project.graph", project="slab").report.blocks if isinstance(b, view.Graph))
    head = next(n for n in graph.nodes if n.address == graph.heads)
    assert (head.label, [(f.label, f.value) for f in head.facts]) == (
        "slab", [("description", "two materials between two held sides")])


#: A sweep of the layered capacitor's mesh size, and a charge in its low layer: an axis and a source, as a
#: person writes them.
SIZE_AXIS = ('display = ["m", "V", "J/m"]\n',
             'display = ["m", "V", "J/m"]\n\n[axes."mesh:uniform:size"]\nvalues = [0.25, 0.125]\nunit = "m"\n')
CHARGE = ('[conditions]\n',
          '[sources.charge]\nkind = "charge_density"\non = "low"\nvalue = {value = 2, unit = "C/m^3"}\n\n[conditions]\n')


def test_an_objects_node_says_its_value_as_its_file_writes_it(slab):
    """Fails if an object's node does not say, as its facts, its value as its file writes it — a
    definition's in the unit it declares, an axis's values, the material an assignment names, a
    condition's or a source's kind and value, each formed by the message renderer, a list's items by
    its one joiner — or another object says one (web.md § 7.6: "In `project graph`, the facts are what
    the project's files give: … a definition's value, in the unit it declares … an object's value, as
    its file writes it: an axis's values, the material an assignment names, a condition's or a
    source's kind and value"; core.md § 12: "One joiner")."""
    kit.rewrite(slab / "studies" / "potential_distribution.toml", *SIZE_AXIS)
    kit.rewrite(slab / "physics" / "electrostatics.toml", *CHARGE)
    said = {n.address: [f.value for f in n.facts]
            for n in kit.run("project.graph", project="slab").graph.nodes if n.family == "object" and n.facts}
    conditions = "physics:electrostatics:conditions"
    assert said == {"project:definitions.length": ["1 m"], "project:definitions.height": ["1 m"],
                    "project:definitions.interface": ["0.5 m"], "project:definitions.bias": ["1 V"],
                    'study:potential_distribution:axes."mesh:uniform:size"': ["`0.25` and `0.125`", "`m`"],
                    "component:slab:assign.low": ["`dielectric_1`"], "component:slab:assign.high": ["`dielectric_2`"],
                    f"{conditions}.left": ["`potential`", "`0 V`"], f"{conditions}.right": ["`potential`", "`bias`"],
                    f"{conditions}.sides": ["`insulating`"], f"{conditions}.middle": ["`interface`"],
                    "physics:electrostatics:sources.charge": ["`charge_density`", "`2 C/m^3`"]}


def test_a_parts_note_and_a_definitions_note_reach_their_nodes_as_written_and_change_no_value(slab):
    """Fails if a `note` written in a part's own file, or in a definition's table, is refused, or does
    not reach its node as written; or a node carries a note where none is written; or a part's node
    does not offer `note` among its keys, with the one help every part's shares; or a definition's
    note changes the digest its values are kept by (web.md § 2.2, the person's note: "A part's file,
    or a definition's table, may hold `note = "…"`. It is written like any key, and never by femkit.
    It is the person's words, and no value rests on it"; § 7.6, `note`)."""
    physics, project = slab / "physics" / "electrostatics.toml", slab / "project.toml"
    before = project.read_text()
    defined = definitions.digest(definitions.declared(kit.opened(slab), kit.ctx()))
    physics.write_text(physics.read_text().replace("schema = 1\n", 'schema = 1\nnote = "held at 0 V and the bias"\n',
                                                   1))
    project.write_text(before.replace('unit = "V"\n', 'unit = "V"\nnote = "the right side\'s potential"\n'))
    written = {p: p.read_bytes() for p in slab.rglob("*") if p.is_file()}
    assert [i.code for i in kit.run("project.check", project="slab").issues if i.severity != "info"] == []
    graph = kit.run("project.graph", project="slab").graph
    assert {n.address: n.note for n in graph.nodes if n.note is not None} == {
        "physics:electrostatics": "held at 0 V and the bias", "project:definitions.bias": "the right side's potential"}
    helps = {n.address: [k.help.sentence for k in n.keys if k.key == "note"] for n in graph.nodes if n.family == "part"}
    assert len({tuple(h) for h in helps.values()}) == 1 and all(len(h) == 1 for h in helps.values())
    assert definitions.digest(definitions.declared(kit.opened(slab), kit.ctx())) == defined
    assert {p: p.read_bytes() for p in slab.rglob("*") if p.is_file()} == written      # femkit wrote nothing


def test_a_components_groups_are_its_out_ports_and_a_name_of_a_group_an_in_port_unwired_without_a_study(slab):
    """Fails if a component's node lacks an `out` port for each group its contract promises — typed
    `group`, whatever its dimension — or a field naming a group is not an `in` port; or, with no
    study in view, a wire reaches a group's port a physics or a recipe names, which only a study's
    pairing joins (web.md § 7.6: "A component's groups are its `out` ports. Every field naming a
    group of the component a study pairs is an `in` port"; "Without a study, it is drawn
    unwired")."""
    graph = kit.run("project.graph", project="slab").graph
    nodes = {n.address: n for n in graph.nodes}
    out = {p.name: (p.side, p.accepts) for p in nodes["component:slab"].ports if p.side == "out"}
    assert out == {g: ("out", ["group"]) for g in ("low", "high", "middle", "left", "right", "sides")}
    assert not [w for w in graph.wires if w.source == "component:slab" and w.source_port is not None
                and not w.target.startswith("observables:")]


def test_each_group_a_script_reads_is_wired_from_the_component_of_the_studies_it_reads(slab):
    """Fails if, with no study in view, each group an observables part's script reads under `defs` is
    not wired, once, from the group's port on the component of the studies its part reads to a port of
    the part of its own, named by the group, its key a chain that reads it: the part names its studies,
    so its pairing is its own (models.md § 11.2: "a wire runs from each definition and each group a
    script reads to the part whose script reads it, a group from the component of each study an
    observables part reads, or a translator serves, one wire for each group a script reads"; "its `key`
    is a chain that reads it"; web.md § 7.6; the person's page, 2026-11-27: the layered capacitor's
    `energy_low` and `energy_high`)."""
    graph = kit.run("project.graph", project="slab").graph
    wired = [(w.source_port, w.target, w.target_port, w.key) for w in graph.wires
             if w.source == "component:slab" and w.target.startswith("observables:")]
    energies, potentials = "observables:layer_energies", "observables:layer_potentials"
    read = {energies: {g: {f"groups.{g}.name", f"groups.{g}.material"} for g in ("low", "high")},
            potentials: {g: {f"groups.{g}.name"} for g in ("low", "middle", "high")}}
    assert sorted((port, part, at) for port, part, at, _ in wired) == sorted(
        (g, part, g) for part, groups in read.items() for g in groups)   # one wire for each group read
    assert all(key in read[part][port] for port, part, _, key in wired)   # its key a chain naming it


def test_with_a_study_each_group_its_pairing_names_is_wired(slab):
    """Fails if, with a study in view, a group its paired physics or recipe names, or an observables
    part reading it takes, is not wired from the component's port of that group to the port that
    names it — each on the object the key naming it makes, named by its group, a script's on its
    part — at the value that names it, a script's at its file (web.md § 7.6: "A port is named by its
    group"; "A group a physics or a recipe names is
    wired through the study's pairing (`project graph --study S`, the page's study context)";
    models.md §§ 5.1, 11.2)."""
    kit.rewrite(slab / "mesh" / "uniform.toml", "# growth = 0.5\n",
                'growth = 0.5\n\n[sizes]\nmiddle = {value = 0.05, unit = "m"}\n')
    graph = kit.run("project.graph", project="slab", study="potential_distribution").graph
    wired = {(w.source_port, w.target, w.target_port, w.address) for w in graph.wires
             if w.source == "component:slab" and w.source_port is not None}
    conditions = "physics:electrostatics:conditions"
    energies, potentials = "observables:layer_energies", "observables:layer_potentials"
    assert wired == {
        *((g, f"{conditions}.{g}", g, f"{conditions}.{g}") for g in ("left", "right", "sides", "middle")),
        ("middle", "mesh:uniform:sizes.middle", "middle", "mesh:uniform:sizes.middle"),
        *((g, energies, g, f"{energies}@observe.py") for g in ("low", "high")),
        *((g, potentials, g, f"{potentials}@observe.py") for g in ("low", "middle", "high"))}


# ------------------------------------------------------------------ a node's keys (web.md §§ 7.3, 8.3)

def keys(project: str, address: str) -> dict[str, view.Field]:
    """The keys the node ``address`` of ``project``'s graph carries, by the key path each names."""
    (node,) = [n for n in kit.run("project.graph", project=project).graph.nodes if n.address == address]
    return {k.key: k for k in node.keys}


def test_each_part_node_carries_a_field_for_every_key_its_part_may_hold_from_the_loaders_schema(laplace):
    """Fails if a part's node lacks a `Field` for a key its part may hold — each key its schema
    fixes, each key of an entry its text writes in a table whose keys the person chooses, a written
    one or one shown commented out, and each key its formulation declares: a condition's kind and
    the parameters that kind lists — or carries one for a key whose name the person chooses; or a
    field's fragment is not the loader's own, joined with what the formulation declares — its
    families and kinds as `enum`, a parameter's unit, its dimension and the unit table's symbols for
    it, as for a quantity the schema itself declares, a recipe's `size` — or it misses whether it is required, its value as the file writes it, or where it is
    explained (web.md § 8.3: "a `Field` for every key it may hold. One builder of fragments builds
    them from the schema, and, for what a formulation or the property list declares, from those.
    They are the very fragments the loader's schema states"; § 7.3)."""
    held = keys("laplace_square", "physics:electrostatics")
    assert set(held) == {"schema", "note", "formulation", "meaning", "conditions", "sources",
                         "conditions.left.kind", "conditions.left.value", "conditions.right.kind",
                         "conditions.right.value", "conditions.sides.kind",
                         "sources.charge.kind", "sources.charge.on", "sources.charge.value"}
    formulation = held["formulation"]
    assert (formulation.json_schema["type"], formulation.json_schema["enum"]) == ("string", ["electrostatics"])
    assert formulation.required and formulation.value == '"electrostatics"'
    assert (formulation.help.manual.document, formulation.help.manual.at) == (
        "docs/manual/3-write-each-part.md", "the-physics--physicsnametoml")
    value = held["conditions.left.value"]
    assert value.required and value.value == '{value = 0, unit = "V"}' and value.help.manual is None
    from femkit.definitions import catalogue
    held_at = catalogue.formulations(kit.ctx())["electrostatics"].conditions["potential"].parameters["value"]
    assert value.help.sentence == schema.help_text(held_at.description, unit=held_at.unit)     # as the formulation
    assert value.json_schema["unit"] == "V" and {"V", "mV", "kV"} <= set(value.json_schema["units"])
    assert value.json_schema["dimension"] == {"current": -1, "length": 2, "mass": 1, "time": -3}
    assert held["conditions.right.value"].value == '"bias"' and held["sources.charge.value"].value is None
    assert held["conditions.sides.kind"].json_schema["enum"] == ["potential", "insulating", "surface_charge",
                                                                 "normal_flux", "interface"]
    assert held["sources.charge.kind"].json_schema["enum"] == ["charge_density"]
    assert "anyOf" in held["sources.charge.value"].json_schema           # the quantity form the loader reads
    assert held["sources.charge.on"].json_schema["ref"] == "group" and held["sources.charge.on"].required
    assert not held["sources"].required and held["sources"].value is None
    recipe = keys("laplace_square", "mesh:uniform")                     # a quantity the schema itself declares
    size = recipe["size"]
    assert size.json_schema["dimension"] == {"length": 1} and {"m", "mm", "nm", "um"} <= set(size.json_schema["units"])
    assert size.json_schema["quantity"] == "length" and size.required
    assert recipe["order"].json_schema["enum"] == [1, 2]


@pytest.mark.parametrize("template", ["laplace_square", "layered_capacitor"])
def test_the_help_beside_each_key_is_the_help_its_templates_comment_shows(tmp_path, template):
    """Fails if, for any key of any part of a template that carries its help as the comment above
    it, the node's field for that key says another sentence than the comment: two builders of a
    key's help, or a key whose help the field lacks (web.md § 8.3: "One builder of fragments builds
    them"; projects.md § 7: "A key's help is the comment above it"; "No key's comment repeats" the
    manual's chapter; core.md § 2: `help_text` "the one builder of a help"); or if a field links the manual
    anywhere but a section of it (web.md § 7.1: "`?` opens the chapter in the document viewer, at
    that section")."""
    kit.copy_template(tmp_path / "projects", template)
    graph = kit.run("project.graph", project=template).graph
    kinds = layout.read(kit.ctx().definitions).kinds
    compared, linked = 0, 0
    for node in (n for n in graph.nodes if n.family == "part"):
        text = node.files[0].text
        held = {k.key: k for k in node.keys}
        chapter = schema.pointer(kinds[node.kind].manual)
        assert chapter in persist.head(text), node.address
        for entry in persist.key_comments(text):
            field = held.get(schema.key_path(entry.path))
            if field is None or not entry.comment:
                continue
            assert field.help.sentence == entry.comment, (node.address, entry.path)
            compared += 1
            if field.help.manual is not None:
                assert field.help.manual.at and field.help.manual.section, (node.address, entry.path)
                linked += 1
    assert compared > 40 and linked > 10


def test_a_key_the_property_list_or_the_step_kinds_declare_is_a_key_like_any_other(laplace):
    """Fails if a material's node lacks a field for each property of the property list — its
    sentence and unit the list's — or a written dataset's keys, or a study's step lacks its kind
    among the step kinds its formulations support (web.md § 7.3: "a condition's parameters and a
    material's properties are keys like any other"; § 8.3)."""
    held = keys("laplace_square", "material:vacuum")
    assert {"properties.relative_permittivity", "properties.refractive_index"} <= set(held)
    permittivity = held["properties.relative_permittivity"]
    from femkit.definitions import catalogue
    listed = catalogue.properties(kit.ctx())["relative_permittivity"]
    assert permittivity.help.sentence == schema.help_text(listed.description, unit=listed.unit)   # as the list
    assert permittivity.json_schema["unit"] == "1" and not permittivity.required and permittivity.value is None
    assert held["properties.relative_permittivity.definition.value"].required
    step = keys("laplace_square", "study:potential_distribution")["steps.potential.kind"]
    assert step.json_schema["enum"] == ["stationary"] and step.required and step.value == '"stationary"'


def test_a_part_that_does_not_load_still_carries_the_keys_its_text_names(laplace):
    """Fails if a part whose file does not load carries no keys, so the person fixing it in the
    page's editor is offered no help: what its schema fixes, and the keys of the entries its text
    writes, are known from the text alone (web.md § 8.3; projects.md § 6: "A part that does not load
    is a finding on that part")."""
    kit.rewrite(laplace / "physics" / "electrostatics.toml", 'formulation = "electrostatics"', "formulation = 3")
    nodes = {n.address: n for n in kit.run("project.graph", project="laplace_square").graph.nodes}
    node = nodes["physics:electrostatics"]
    held = {k.key: k for k in node.keys}
    assert node.state == "unloadable"
    assert {"formulation", "conditions.left.kind", "conditions.sides.kind"} <= set(held)
    assert "conditions.left.value" not in held                  # its kind's parameters: no formulation is named
    assert held["formulation"].json_schema["enum"] == ["electrostatics"]


def test_each_reference_wire_says_the_key_that_names_it_within_its_file_as_a_finding_does(laplace):
    """Fails if a wire for a reference does not carry the key that names it within the naming part's
    file, written as a finding writes its key — so the page would say a wire by its whole address, or
    cut the address's grammar itself (web.md § 7.6, `Wire.key`; core.md § 10, `Issue.key`)."""
    graph = kit.run("project.graph", project="laplace_square", study="potential_distribution").graph
    held = {(w.source, w.address): w.key for w in graph.wires if w.address}
    assert held[("project:definitions.bias", "physics:electrostatics:conditions.right.value")] == \
        "conditions.right.value"
    assert held[("mesh:uniform", 'study:potential_distribution:axes."mesh:uniform:size"')] == 'axes."mesh:uniform:size"'
    assert all(key for key in held.values())
