"""The project as a graph (models.md § 11.2): derived from the parts as opened, the layout and the
schemas, never stored — the vocabulary's one graph document (web.md § 7.6), its nodes, wires and
boxes the vocabulary's.

One node per part, of the family `part`, in the reading order — by its kind's section, then rank,
then the kind's place in the layout, then name (the layout's `reading`) — and one per object inside
a loaded part, of the family `object`, as the layout's object types declare them, right after its
part, in its part's place; each called by what a person calls it — a part by its name, an object by
its key, an axis by its short name, as a case's label writes it (web.md § 7.6) — with its kind within
its family, its section, the person's note on it where its file writes one — a part's, a
definition's (web.md § 2.2) — the files it opens as — each with its text and SHA-256 as the project
read it (`door.file`); an object none, the page showing its part's, which `part` names — a part's
keys, every key its file may hold with its help and fragment, by the check frame's one builder
(`checking.keys`; web.md § 8.3), and a script's file its own, the names under `defs` it can read
for the study in view, from the one list (`defs.keys_of`) — its state and its block's word, its facts — those its operation
builds, and an object's value as its file writes it, each key its object type says (`says`) — and
the issues that name it. Its ports: its fields that name another part, `in`, typed by their `ref`
annotations — the ones the checks read — each named by its key's last name; each group a field
names, `in`, a port of its own on the object the key naming it makes, named by the group; and, on a
component, each group its contract promises, `out`, typed `group`. No port names the node at a
wire's other end: the wire says it (web.md § 7.6). The graph names the node heading it, the
project's own part (`heads`).

Every wire runs one way, from what is named to what names it (web.md § 7.6): each name a field cites, to
the port of that field; each definition a quantity names; each definition a part's script reads under
`defs`, as femkit's static reader finds it (`scripts.chains`), to that part, its port and its key the
chain read (models.md § 11.2); each axis of a study from what it varies — the node its address lies in —
and each axis to each group of axes that step together naming it. A group is no node: a part that names
the studies it reads — an observables part — has each group it or its script names wired from the
component of each study it reads, and a translator each group its script names from the component of
each study it serves; with a study in view, each group a part the study pairs names is wired
from the component's port of that group to the port naming it, at the value that names it; with none,
the groups a physics or a recipe names stay unwired. Each form a part takes that a translator of the
project's gives is wired from that translator to the node holding the key that names it, typed by the
form, as a file flows, naming no address and no key; its words the translator's row's, in the graph's
`forms` (web.md § 7.6). The person's
grouping folders are boxes around their parts. A global library's material the project names is a node
too, its address `material:GLOBAL/<name>` and its box `GLOBAL`: the library's, said so; an assignment's
wire comes from the material its name finds (materials.md § 4). A surface draws it all from this
document and changes nothing; the command line writes it as its tables, or as Mermaid text, by the one
renderer (`core/text.py`).
"""

from __future__ import annotations

from typing import Mapping

from femkit.core import schema
from femkit.core.errors import UsageError
from femkit.core.issues import Issue
from femkit.core.sentence import say
from femkit.core.states import Seen
from femkit.core.view import FOLDER, IN, OBJECT, OUT, PART, Box, Fact, NodeFile, Graph, GraphNode, GraphPort, Wire
from femkit.materials.assign import GROUP
from femkit.geometry import component
from femkit.models import axes, defs, scripts, study, translators
from femkit.models.requests import DEFS_SECTION
from femkit.models.parts import contract, quantities
from femkit.projects import checking, names
from femkit.projects.addresses import Address
from femkit.projects.door import Opened, ProjectPart, file, named, references
from femkit.projects.layout import held
from femkit.projects.schemas import note_of


def _objects(opened: Opened, part: ProjectPart) -> list[tuple[Address, str, str | None, str, str | None, list[Fact]]]:
    """Each object inside a loaded part: its address, its object type, its type within that, what a
    person calls it — its key; of a type the layout declares `short`, an axis, its short name, as a
    case's label writes it (`axes.short_names`; web.md § 7.6) — the person's note on it where its
    schema takes one — a definition's (web.md § 2.2) — and its value as its file writes it, each key its
    object type says (`says`), under that key."""
    out = []
    for kind, o in opened.layout.objects.items():
        if o.part != part.address.kind or part.data is None:
            continue
        entries = o.entries(part.data)
        called = axes.short_names(list(entries)) if o.short else {k: k for k in entries}
        for key, value in entries.items():
            typed = held(value, o.typed) if o.typed else None
            path = (*o.keys, key) if o.named else o.keys
            said = [Fact(label=k, value=_written(v)) for k in o.says if (v := held(value, k)) is not None]
            out.append((Address(part.address.kind, part.address.name, path), kind,
                        typed if isinstance(typed, str) else None, called[key], note_of(value), said))
    return out


def _written(value: object) -> str:
    """An object's value, for a person to read (web.md § 7.6), formed by the message renderer (core.md
    § 12): each value by the one writer of its form — a name as it is, a number by the one writer of
    a number, a quantity its number and its unit as an axis value is said (`axes.value_said`), `0 V` —
    and a list's items joined by its one joiner, `0.25 and 0.125`."""
    def formed(held: object) -> object:
        if isinstance(held, schema.Measure):
            return axes.value_said(held)
        return [formed(v) for v in held] if isinstance(held, (list, tuple)) else held
    return str(say("{value}", value=formed(value)))


def _files(opened: Opened, address: Address) -> list[NodeFile]:
    """The files a part opens as (web.md § 7.6), as the project read them: its own file, and each
    its kind fixes — a component's contract and its script."""
    return [file(opened, address), *(file(opened, Address(address.kind, address.name, file=f))
                                          for f in opened.layout.kinds[address.kind].files)]


def _scripts(c: checking.Checking, address: Address, files: list[NodeFile], listed: list) -> list[NodeFile]:
    """``files``, each script among them carrying as its own keys the names under `defs` it can read,
    from the one list, ``listed`` (`defs.keys_of`): a component's geometry script its own frame (web.md
    §§ 7.6, 8.3; translation.md § 10)."""
    layout = c.opened.layout
    own = address.name if address.kind == layout.kind_of(component.KEY) else None
    held = {str(Address(address.kind, address.name, file=f)): f for f in layout.kinds[address.kind].files
            if f in layout.defs.scripts}
    return [f.model_copy(update={"keys": defs.keys_of(listed, held[f.address], c.units, own, DEFS_SECTION)})
            if f.address in held else f for f in files]


def _groups(c: checking.Checking, part: ProjectPart) -> list[GraphPort]:
    """A component's `out` ports: each group its contract promises, typed `group`, named by it; none
    for a part that promises none. A port a wire leaves holds no name: its wires say where it flows."""
    k = contract(c.opened, part)
    return [GraphPort(name=g, label=g, side=OUT, accepts=[GROUP]) for g in (k.groups if k is not None else ())]


def _named(opened: Opened, kind: str, name: str) -> str:
    """The node a name of ``kind`` refers to: a part of that kind, as the door finds it — a
    material the project's own first, then the global library's, `<kind>:GLOBAL/<name>`
    (materials.md § 4); or an object of the project file's — a definition — the one part whose
    objects a name reaches without knowing a pairing."""
    layout = opened.layout
    o = layout.objects.get(kind)
    if o is not None and o.part == layout.project_kind and o.named:
        return str(Address(o.part, None, (*o.keys, name)))
    found = named(opened, kind, name)
    return str(found.address if found is not None else Address(kind, name))


def _key(part: str, written: str) -> str:
    """The key a value at ``written`` stands at within the part ``part``'s file: its address with the
    part's own taken away — what a finding names as its key (`Issue.key`)."""
    return written[len(part):].lstrip(":")


def _varied(opened: Opened, part: ProjectPart, addresses: list[str]) -> list[tuple[str, str, str]]:
    """A study's wires of what its axes vary (models.md § 11.2): from the node an axis's address
    lies in to the axis; and from each axis a group of axes that step together names to the group
    — (source, target, the value that names it). An axis keyed by no address reaches nothing: its
    finding says so."""
    if part.data is None or opened.layout.kinds[part.address.kind].schema_ != study.KEY:
        return []
    out = []
    kind, name = part.address.kind, part.address.name
    axes_at, together_at = (opened.layout.objects[t].keys for t in (axes.AXIS, axes.TOGETHER))
    for key in part.data.axes:
        axis = str(Address(kind, name, (*axes_at, key)))
        try:
            varied = opened.layout.address(key)
        except UsageError:
            continue
        source = _owner(addresses, str(varied))
        if source is not None:
            out.append((source, axis, axis))
    for group, held_axes in part.data.together.items():
        target = str(Address(kind, name, (*together_at, group)))
        out += [(str(Address(kind, name, (*axes_at, key))), target,
                 str(Address(kind, name, (*together_at, group, "axes")))) for key in held_axes.axes]
    return out


def _owner(addresses: list[str], written: str) -> str | None:
    """The most specific node a value at ``written`` lies in — a file of a part, `<part>@<file>`, its
    part's."""
    inside = [a for a in addresses if written == a or written.startswith((a + ":", a + ".", a + "@"))]
    return max(inside, key=len) if inside else None


def _boxes(opened: Opened, parts: list[ProjectPart]) -> list[Box]:
    """A box for each of the person's grouping folders, around the parts in it and the folders in
    it (models.md § 11.2), each by its folder's path from its kind's: `studies/sweeps`."""
    boxes: dict[str, Box] = {}
    for part in parts:
        name = part.address.name
        member, group = str(part.address), names.group(name) if name else None
        while group is not None:
            where = f"{opened.layout.kinds[part.address.kind].folder}/{group}"
            box = boxes.setdefault(where, Box(address=where, label=group, kind=FOLDER))
            if member not in box.members:
                box.members.append(member)
            member, group = where, names.group(group)
    return list(boxes.values())


#: A field naming a group, by the part holding it and its key — or a chain its script reads: the node
#: and the port it lies on — the group's own — its `ref` type, the group's name, the address of the
#: value that names it, and its key within its file — the chain read, for a script's.
Naming = tuple[str, str, str, str, str, str]

def _wired(c: checking.Checking, study_part: ProjectPart, naming: dict[tuple[str, tuple[str, ...]], Naming],
           ports: dict[str, dict[tuple[str, str], GraphPort]], parts: set[str]) -> dict[tuple[str, str, str], Wire]:
    """Each group one of ``parts`` names, wired from the port of that group on the component
    ``study_part`` solves to the port naming it (web.md § 7.6; models.md § 11.2); nothing for a study
    whose component cannot be read."""
    holder = study.cites(c.opened, "component", study_part.data.component) if study_part.data is not None else None
    k = contract(c.opened, holder) if holder is not None else None
    if k is None:
        return {}
    component_address = str(holder.address)
    wires = {}
    for (part, _), (node, port, ref, group, at, key) in naming.items():
        if part in parts - {component_address} and group in k.groups and (component_address, node, port, at) not in wires:
            wires[(component_address, node, port, at)] = Wire(source=component_address, source_port=group, target=node,
                                                      target_port=port, type=ref, address=at, key=key)
    return wires


def _paired(c: checking.Checking, study_part: ProjectPart | None, naming: dict[tuple[str, tuple[str, ...]], Naming],
            ports: dict[str, dict[tuple[str, str], GraphPort]]) -> list[Wire]:
    """Each group a part names wired from the component that promises it (web.md § 7.6; models.md
    § 11.2): a part naming the studies it reads — an observables part — through each study it reads,
    and a translator through each study it serves (`translators.served`), its pairing its own, whatever
    study is in view; and, with ``study_part`` in view, each group a part it pairs names — its physics,
    its recipe."""
    kind = c.opened.layout.kind_of(study.KEY)
    reads: dict[str, set[str]] = {}
    for at, cited in references(c.opened):
        if cited.kind == kind and at.kind != kind:
            reads.setdefault(str(cited), set()).add(str(at.part))
    for t in translators.translators(c.opened):
        for s in translators.served(c.opened, t):
            reads.setdefault(str(s.address), set()).add(str(t.address))
    wires: dict[tuple[str, str, str], Wire] = {}
    for address, readers in reads.items():
        read = c.opened.parts.get(address)
        if read is not None:
            wires |= _wired(c, read, naming, ports, readers)
    if study_part is not None and study_part.data is not None:
        used = {str(p.address) for _, p in study.used(c.opened, study_part)}
        wires |= {k: w for k, w in _wired(c, study_part, naming, ports, used).items() if k not in wires}
    return list(wires.values())


def build(c: checking.Checking, issues: list[Issue], states: dict[str, Seen], facts: Mapping[str, list[Fact]],
          study_part: ProjectPart | None = None) -> tuple[Graph, list[Issue]]:
    """The graph, each node with its issues and the facts ``facts`` holds for it after its own value,
    each group wired through ``study_part``'s pairing where one is in view, headed by the project's own part;
    and the findings no node holds."""
    opened = c.opened
    layout = opened.layout
    parts = sorted(opened.parts.values(), key=lambda p: layout.reading(p.address.kind, p.address.name))
    nodes: list[GraphNode] = []
    ports: dict[str, dict[tuple[str, str], GraphPort]] = {}
    listed = defs.listed(c, study_part)
    for part in parts:
        a, name = part.address, part.address.name
        files, k = _scripts(c, a, _files(opened, a), listed), layout.kind(a.kind)
        seen = states.get(str(a))
        nodes.append(GraphNode(address=str(a), family=PART, kind=a.kind, label=names.last(name or opened.project.name),
                               note=note_of(part.data), section=k.section,
                               state=seen.state.value if seen else None, shows=seen.word if seen else None,
                               files=files, keys=checking.keys(c, part), facts=list(facts.get(str(a), [])),
                               actions=list(seen.next) if seen else []))
        ports[str(a)] = {(p.name, p.side): p for p in (_groups(c, part) if part.data is not None else [])}
        nodes += [GraphNode(address=str(o), family=OBJECT, kind=kind, type=typed, label=called, note=note,
                            part=str(a), section=k.section, facts=[*said, *facts.get(str(o), [])])
                  for o, kind, typed, called, note, said in _objects(opened, part)]
    addresses = [n.address for n in nodes]
    by_address = {n.address: n for n in nodes}
    wires: dict[tuple[str, str, str], Wire] = {}
    naming: dict[tuple[str, tuple[str, ...]], Naming] = {}
    project = layout.objects.get(checking.DEFINITION)
    for part in parts:
        if part.data is None:
            continue
        for location, ref, name, how in schema.references(part.data):
            keys = tuple(str(p) for p in location if not isinstance(p, int))
            field = keys[:-1] if how == "key" else keys
            written = str(Address(part.address.kind, part.address.name, field))
            at = str(Address(part.address.kind, part.address.name, keys))      # the value that names it
            if ref == GROUP:            # a group a component promises: no node of its own stands for it, but a
                node = _owner(addresses, at if how == "key" else written) or str(part.address)   # port of its own
                port = ports.setdefault(node, {}).setdefault((name, IN), GraphPort(
                    name=name, label=name, side=IN, accepts=[ref], names=[name]))
                naming[(str(part.address), keys)] = (node, port.name, ref, name, at, _key(str(part.address), at))
                continue
            node = _owner(addresses, written) or str(part.address)
            port_name = written[len(node):].lstrip(":.") or field[-1]
            port = ports.setdefault(node, {}).setdefault((port_name, IN), GraphPort(
                name=port_name, label=port_name.split(".")[-1], side=IN, accepts=[ref]))
            port.names.append(name)
            source = _named(opened, ref, name)
            if source in by_address:
                wires.setdefault((source, node, at), Wire(source=source, target=node, target_port=port_name, type=ref,
                                                          address=at, key=_key(str(part.address), at)))
        for source, target, written in _varied(opened, part, addresses):   # typed by what is named
            if source in by_address:
                wires.setdefault((source, target, written), Wire(source=source, target=target,
                                                                 type=by_address[source].kind, address=written,
                                                                 key=_key(str(part.address), written)))
        for at_keys, kind, value in quantities(part.data) if project is not None else ():
            path = tuple(str(k) for k in at_keys if not isinstance(k, int))
            if not schema.QUANTITIES[kind].cites:
                continue                                     # a unit, or a value that names no definition
            written = str(Address(part.address.kind, part.address.name, path))
            target = _owner(addresses, written) or str(part.address)
            for name in schema.names_in(value):                     # the field's whole value
                source = str(Address(project.part, None, (*project.keys, name)))
                if source in by_address and source != target:
                    wires.setdefault((source, target, written), Wire(source=source, target=target, type=checking.DEFINITION,
                                                                     address=written,
                                                                     key=_key(str(part.address), written)))
    _read(c, parts, naming, ports, wires, by_address)
    _formed(c, parts, addresses, ports, wires, by_address)
    paired = _paired(c, study_part, naming, ports)
    held_issues: dict[str, list[Issue]] = {}
    loose: list[Issue] = []
    for issue in issues:
        owner = _owner(addresses, issue.subject)
        (held_issues.setdefault(owner, []) if owner else loose).append(issue)
    nodes = [n.model_copy(update={"issues": held_issues.get(n.address, []),
                                  "ports": list(ports.get(n.address, {}).values())}) for n in nodes]
    return Graph(nodes=nodes, wires=[*wires.values(), *paired], boxes=_boxes(opened, parts),
                 heads=heads(opened), forms=translators.said(opened, c.declared_forms, (w.type for w in wires.values()))), loose


def _formed(c: checking.Checking, parts: list[ProjectPart], addresses: list[str],
            ports: dict[str, dict[tuple[str, str], GraphPort]], wires: dict, by_address: Mapping[str, object]) -> None:
    """Each form a translator of the project's gives, wired from that translator to the port of each
    key taking it — another translator's `takes`, an observable's `takes.forms` — on the node holding
    that key, typed by the form's type (models.md § 11.2; web.md § 7.6). A form flows as a file, so its
    wire names no reference, neither an address nor a key (`Wire.address`). A form femkit declares,
    `form/nodes`, is no part's, so no wire reaches it."""
    given = translators.givers(c.opened, c.declared_forms)
    for part in parts:
        taken = getattr(part.data, "taken", None)
        for keys, forms in taken() if taken is not None else ():
            written = str(Address(part.address.kind, part.address.name, keys))
            node = _owner(addresses, written) or str(part.address)
            port_name = written[len(node):].lstrip(":.") or keys[-1]
            for form in forms:
                source = str(given[form].address) if form in given else None
                if source not in by_address or source == node:
                    continue
                port = ports.setdefault(node, {}).setdefault((port_name, IN), GraphPort(
                    name=port_name, label=port_name.split(".")[-1], side=IN, accepts=[]))
                port.accepts.append(form)
                port.names.append(form)
                wires.setdefault((source, node, f"{written}|{form}"), Wire(source=source, target=node,
                                                                          target_port=port_name, type=form))


def _read(c: checking.Checking, parts: list[ProjectPart], naming: dict, ports: dict[str, dict[tuple[str, str], GraphPort]],
          wires: dict, by_address: Mapping[str, object]) -> None:
    """What each part's script reads under `defs`, as femkit's static reader finds it (models.md § 11.2;
    translation.md § 9), wired to that part, never from a list the person writes: each definition it
    reads (`scripts.definitions_of`: `defs.<name>`, `defs.frame.<name>`, every length for `defs.frame`
    whole), from the definition's node; each group it reads, a port of its own named by the group, which
    the pairing wires from the component of each study the part reads (`_paired`). Each port its
    part's, typed as the name read; each key the chain read. The project's own script reads the
    definitions alone, among which no wire runs."""
    opened = c.opened
    project = opened.layout.objects.get(checking.DEFINITION)
    tables = opened.layout.defs.tables
    lengths = [n for n, d in c.dimensions.items() if d == schema.LENGTH]
    for part in parts:
        if part.data is None or part.address.kind == opened.layout.project_kind:
            continue
        file = opened.layout.script(part.address.kind)
        if file is None:
            continue
        node, at = str(part.address), str(Address(part.address.kind, part.address.name, file=file))
        for chain in scripts.chains(opened, part):
            group = scripts.group_of(chain)
            if group is not None:
                port = ports.setdefault(node, {}).setdefault((group, IN), GraphPort(
                    name=group, label=group, side=IN, accepts=[GROUP], names=[group]))
                naming.setdefault((node, (scripts.ALIAS, group)), (node, port.name, GROUP, group, at, chain))
                continue
            read = scripts.definitions_of(chain, tables, lengths) if project is not None else []
            for name in read:
                source = str(Address(project.part, None, (*project.keys, name)))
                if source in by_address:
                    label = name if read == [name] else chain
                    ports.setdefault(node, {}).setdefault((chain, IN), GraphPort(name=chain, label=label, side=IN,
                                                                                   accepts=[checking.DEFINITION]))
                    wires.setdefault((source, node, chain), Wire(source=source, target=node, target_port=chain,
                                                                 type=checking.DEFINITION, address=at, key=chain))


def heads(opened: Opened) -> str:
    """The address of the node that heads the project's graph: the project's own part, of the layout's
    project kind (projects.md § 4), listed and never drawn, its facts heading what is drawn (web.md
    §§ 2.2, 7.5, 7.6)."""
    return str(Address(opened.layout.project_kind, None))

