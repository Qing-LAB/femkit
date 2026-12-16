"""femkit's templates (projects.md § 7; ADR 0015): each project template a whole, working project
that `project check` passes, as a copy `project new` makes of it does; and every chapter a help
names one the manual has (core.md § 2)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests import kit
from femkit.config import settings
from femkit.core.schema import DefinitionError, load_text, pointer
from femkit.definitions import catalogue
from femkit.projects import layout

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
