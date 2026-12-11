"""femkit's templates (projects.md § 7; ADR 0015): each project template a whole, working project
that `project check` passes, as a copy `project new` makes of it does; every template file — each
part of each project template, and the settings file's — naming in its first comment the chapter
of the manual its kind declares, once, and carrying above each key its help as its schema, or the
declaration beside it, states it; and every chapter a help names one the manual has (core.md
§ 2)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests import kit
from femkit.config import settings
from femkit.config.settings import UserConfig
from femkit.core.schema import Declared, DefinitionError, declared_by, help_findings, load_text, pointer
from femkit.definitions import catalogue
from femkit.materials import material
from femkit.projects import checking, door, layout, schemas

REPO = Path(__file__).resolve().parents[2]

TEMPLATES = ("laplace_square", "layered_capacitor")


@pytest.mark.parametrize("template", TEMPLATES)
def test_each_template_and_its_copy_pass_project_check(tmp_path, template):
    """Fails if a template, or the copy `project new` makes of it, has a finding of `project
    check` — an error, a warning or a note, none about a geometry not yet built among them — or a
    part other than complete, or the two are checked otherwise (projects.md § 7: "A test holds
    each to pass `project check`"; ADR 0033: "Every demo's study reads `complete`")."""
    templates = catalogue.templates(kit.ctx())[template].parent
    kit.set_root(templates)                                                     # the templates, as they ship
    shipped = kit.run("project.check", project=template)
    kit.copy_template(tmp_path / "projects", template)
    copied = kit.run("project.check", project=template)
    assert shipped.ok() and copied.ok() and copied.issues == shipped.issues and copied.parts == shipped.parts
    assert shipped.issues == [] and {p.state for p in shipped.parts} == {"complete"}


def declared(opened: door.Opened, part: door.ProjectPart) -> Declared:
    """The help of each key of ``part``'s text a declaration beside its schema states — a
    physics' formulation, kinds and parameters; a study's step kinds; a material's properties and
    its models' parameters — as the declarations registered for its schema state them (core.md § 2;
    web.md § 8.3)."""
    return declared_by(checking.stated(checking.Checking.of(opened, kit.ctx(), checking.Defined()), part))


def helps_of(text: str) -> Declared:
    """The help of each key of a material's text the property list and the dispersion list state
    (`material.keys`): a material femkit ships, which no project holds."""
    ctx = kit.ctx()
    return declared_by(material.keys(catalogue.properties(ctx), catalogue.dispersion(ctx), text))


def test_the_comment_above_each_key_of_every_template_is_its_help():
    """Fails if, in any template file — every part of every project template, of every part kind,
    the settings file's template, and every material femkit ships — the first comment does not
    name the chapter of the manual its kind declares; the comment above a key is not that key's
    help as its schema states it — the chapter repeated after it among what differs — or, for a
    key a formulation, the property list or the dispersion list declares, as it states it; or a
    key its schema names is neither set nor shown commented out; or a part kind escapes the
    comparison (projects.md § 7: "A test also holds the comment above each key to be that key's
    help as its schema states it"; "The manual's chapter, once, at its head"; materials.md § 4:
    femkit's shipped materials, "Each is written as a template is, with the comment above each key
    as its help"; core.md § 2; config.md § 3.2)."""
    findings = {"config.toml": [str(f) for f in help_findings(settings.template_text(kit.ctx().definitions), UserConfig,
                                                              manual=settings.MANUAL)]}
    compared: set[str] = set()
    for name, folder in catalogue.templates(kit.ctx()).items():
        opened = kit.opened(folder)
        for part in opened.parts.values():
            kind = opened.layout.kinds[part.address.kind]
            model, text = schemas.registered()[kind.schema_], opened.texts[part.file]
            helps = declared(opened, part)
            findings[f"{name}/{part.file}"] = [str(f) for f in help_findings(text, model, helps, kind.manual)]
            compared.add(kind.schema_)
    materials = opened.layout.kinds[opened.layout.kind_of(material.KEY)]
    shipped = door.shipped(kit.ctx().definitions, opened.layout, opened.layout.kind_of(material.KEY))
    for name, held in shipped.items():
        text = held.file.read_text(encoding="utf-8")
        findings[str(held.file)] = [str(f) for f in help_findings(text, material.Material, helps_of(text),
                                                                   materials.manual)]
    assert shipped and {file: found for file, found in findings.items() if found} == {}
    assert compared == {k.schema_ for k in opened.layout.kinds.values()}
    vacuum = catalogue.templates(kit.ctx())["laplace_square"] / "materials/vacuum/material.toml"
    text = vacuum.read_text().replace("# the material's relative permittivity, in 1\n", "# its permittivity\n")
    assert [(f.key, f.problem) for f in help_findings(text, material.Material, helps_of(text), materials.manual)] \
        == [("properties.relative_permittivity",
             "its comment reads 'its permittivity'; its help is \"the material's relative permittivity, in 1\"")]


def test_every_script_of_every_template_opens_naming_its_chapter_once():
    """Fails if a script a template's part holds — a component's `geometry.py`, an observables
    part's `observe.py`, the project's `definitions.py` — does not name the chapter of the manual its
    kind declares in the prose it opens with, before its first blank line; or if a text's head is
    read from comment lines standing directly above a key, set or shown commented out, whose help
    they are (projects.md § 7: "The manual's chapter, once, at its head. The prose a file opens
    with, before its first blank line (`persist.head`), names once the chapter of the manual that
    explains the file"; core.md § 4)."""
    from femkit.core import persist
    scripts, missing = 0, []
    for name, folder in catalogue.templates(kit.ctx()).items():
        opened = kit.opened(folder)
        for held in (h for h in opened.held.values() if h.file.endswith(".py")):
            scripts += 1
            chapter = pointer(opened.layout.kinds[held.part.kind].manual)
            if chapter not in held.data.decode("utf-8").split("\n\n", 1)[0]:
                missing.append(f"{name}/{held.file}")
    assert scripts >= 6 and missing == []
    assert persist.head("# the file (manual: x)\n\n# its help\nkey = 1\n") == "the file (manual: x)"
    assert persist.head("# its help\n# shown = 1\n\nkey = 2\n") == ""
    assert persist.head("# its help\nkey = 2\n") == ""


def test_every_chapter_a_help_names_is_one_the_manual_has():
    """Fails if a chapter of the manual a help or a template names — each part kind's the person
    writes, the settings file's, each command group's, each command's — is not declared, names no file of
    `docs/manual/`, or is shown by any title but that file's first heading; or a layout naming as a
    chapter what no chapter could be — a path, a file that is no Markdown — loads (core.md § 2: "A
    test holds every such chapter to one the manual has"; projects.md § 4; api.md §§ 2, 6)."""
    from femkit import registry
    from femkit.definitions import catalogue
    shipped = layout.read(kit.ctx().definitions)
    declared = {f"kinds.{k}": v.manual for k, v in shipped.kinds.items() if v.writer == "person"}
    declared |= {"settings": settings.MANUAL} | {f"group {g!r}": v.manual
                                                 for g, v in catalogue.groups(kit.ctx()).items()}
    declared |= {f"command {name}": op.verb.manual for name, op in registry.operations().items()}
    manual = REPO / "docs" / "manual"
    titles = {file: (manual / file).read_text(encoding="utf-8").splitlines()[0].removeprefix("# ")
              for file in set(declared.values()) if file is not None and (manual / file).is_file()}
    assert {at: titles.get(file) for at, file in declared.items() if titles.get(file) is None} == {}
    assert {file: pointer(file) for file in titles} == {file: f"(manual: {title})" for file, title in titles.items()}
    for wrong in ("../contracts/core.md", "README", "sub/6-materials.md"):
        file = layout.file(kit.ctx().definitions)
        text = file.read_text(encoding="utf-8").replace('manual = "6-materials.md"', f'manual = "{wrong}"')
        with pytest.raises(DefinitionError) as refused:
            load_text(text, layout.Layout, file)
        assert [p.path for p in refused.value.problems] == ["kinds.material.manual"]
