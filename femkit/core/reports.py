"""femkit's own report lines (web.md § 7.7): the words of each line a result's report says of its
own, and of each heading its next steps stand under, read from `femkit/data/reports.toml` — keyed by
operation, beside the command line's `commandline.toml` — by its model, `Reports`, from the checkout
once, when first asked (`declared`): a result's report is built from its fields with no context
handed. Each line is a template of the core's grammar (core.md § 2.1), its values filled by the
message renderer, each formed by its type (core.md § 12). No line is written by hand in code.
"""

from __future__ import annotations

import functools
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import AfterValidator, Field, ValidationInfo, model_validator

from femkit.core import dirs
from femkit.core.schema import Model, field_extras, load_toml, refuse
from femkit.core.sentence import parsed, say

#: femkit's own report lines, in `femkit/data/`.
FILE = "reports.toml"


def _template(text: str) -> str:
    """A report's line as its table writes it: a template whose every placeholder is a name alone, the
    value the message renderer fills (core.md §§ 2.1, 12)."""
    for p in parsed(text):
        if p.optional or p.argument is not None:
            raise ValueError(say("{written}: a report line's placeholder is a name alone, {name}",
                                 written=text[p.span[0]:p.span[1]], name="{%s}" % p.name))
    return text


#: One line of a report's, or a heading of its next steps: a template of the core's grammar.
Line = Annotated[str, AfterValidator(_template)]


class Reports(Model):
    """`femkit/data/reports.toml`: femkit's own report lines, keyed by operation (web.md § 7.7). Its
    validation context may hold `operations`, each registered operation by its name, as `schema
    check` gives them: given, each table names one; and `results`, each operation's result model by
    its name: given, each field of a model its result holds that declares `column` — a column for
    each name it holds — names a line of that operation's (web.md § 7.5)."""

    schema_: Literal[1] = Field(alias="schema", description="this file's shape; raised when it changes")
    lines: dict[str, dict[str, Line]] = Field(description="each operation's own lines, by the operation's name, "
                                                          "`project.graph`: each line by its key, a template whose "
                                                          "values the message renderer fills",
                                              json_schema_extra={"doc": "web.md § 7.7"})

    @model_validator(mode="after")
    def _operations(self, info: ValidationInfo) -> "Reports":
        operations = (info.context or {}).get("operations")
        if operations is not None:
            refuse("Reports", [(("lines", name), say("{name} is no operation's name", name=name))
                               for name in self.lines if name not in operations])
        results = (info.context or {}).get("results") or {}
        refuse("Reports", [(("lines", name), say("{model}'s field {field} takes its columns' help from the line {line} "
                                                 "of {name}, which it does not hold", model=model.__name__, field=field,
                                                 line=line, name=name))
                           for name, result in results.items() for model, field, line in columns(result)
                           if line not in self.lines.get(name, {})])
        return self


#: What a field declares where it holds many names, each a column of its own: the key of its columns'
#: help among its operation's lines (web.md § 7.5).
COLUMN = "column"


def columns(model: type) -> list[tuple[type, str, str]]:
    """Each field of ``model``, and of each model its fields hold, that declares `column`: the model,
    the field's name and the line's key (web.md § 7.5)."""
    from pydantic import BaseModel
    out, seen, walking = [], set(), [model]
    while walking:
        held = walking.pop()
        if held in seen:
            continue
        seen.add(held)
        for name, f in held.model_fields.items():
            line = field_extras(f).get(COLUMN)
            if line is not None:
                out.append((held, name, line))
            walking += [t for t in _types(f.annotation) if isinstance(t, type) and issubclass(t, BaseModel)]
    return out


def _types(annotation: Any) -> list[Any]:
    """Every type an annotation names, through its arguments: `list[Row]`, `dict[str, Row]`, `Row | None`."""
    from typing import get_args
    return [annotation, *(t for a in get_args(annotation) for t in _types(a))]


def load(root: Path, context: dict[str, Any] | None = None) -> Reports:
    """The report lines in the folder of definitions ``root``, by their model, through the one TOML
    reader (core.md § 2): what `declared` reads, and the catalogue for `schema check`."""
    return load_toml(root / FILE, Reports, context)


@functools.cache
def declared() -> Reports:
    """The report lines, read from the checkout's definitions once, when first asked: what every
    report's own line is read from."""
    return load(dirs.definitions())


def said(operation: Any, key: str, /, **values: Any) -> Any:
    """The line ``key`` of ``operation`` — a verb, or its name — as a sentence, each of ``values``
    formed by its type by the message renderer (core.md § 12)."""
    name = getattr(operation, "name", operation)
    return say(declared().lines[name][key], **values)


def line(operation: Any, key: str, /, **values: Any) -> str:
    """The line ``key`` of ``operation``, written whole, each set-apart value between backticks: what a
    report's `Text` holds, and what a heading of its next steps says (web.md § 7.7)."""
    return str(said(operation, key, **values))
