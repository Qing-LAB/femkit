"""A help: what a person reads beside something they may not understand, and the chapter of the user
manual that explains it (web.md § 7.1; core.md § 2).

A next step's help, a field's and a column's on the page, a setting's and a key's are each a `Help`;
its place in the manual a `Chapter`, read from a field's own `manual` by `explained` alone. It lies
below `actions` and `view`, which both build on it (core.md § 1).
"""

from __future__ import annotations

from pydantic import Field
from pydantic.fields import FieldInfo

from femkit.core.schema import MANUAL_DIR, Model, chapter, field_extras, section


class Chapter(Model):
    """A chapter of the user manual, as a help names it, and the section in it where the help names
    one (core.md § 2; docs/README.md § 3.1, M5)."""

    document: str = Field(description="its file, by its path from the repository's root, "
                                      "`docs/manual/4-check-it.md`: what the document viewer opens")
    title: str = Field(description="its title, its first heading, `4 · Check it`")
    at: str | None = Field(default=None, description="the anchor of the section the viewer opens at; none for "
                                                     "the chapter's top")
    section: str | None = Field(default=None, description="that section's heading, as written: its code spans "
                                                          "said as code")

    @classmethod
    def of(cls, manual: str) -> "Chapter":
        """The chapter ``manual``, by its file's name in `docs/manual/`, and, after `#`, the anchor of
        a section in it — `6-materials.md#a-table`; a name no chapter could have is a ValueError
        (`schema.chapter`)."""
        file, _, at = manual.partition("#")
        return cls(document=str(MANUAL_DIR / file), title=chapter(file), at=at or None,
                   section=section(file, at) if at else None)


class Help(Model):
    """What a person reads beside something they may not understand (web.md § 7.1): its sentence,
    and the chapter of the user manual that explains it — never a contract (core.md § 2)."""

    sentence: str = Field(description="one plain sentence")
    manual: Chapter | None = Field(default=None, description="the chapter of the user manual that explains it, "
                                                             "and its section; none where it names none")

    @classmethod
    def of(cls, sentence: str | None, manual: str | None = None) -> "Help | None":
        """A sentence, and ``manual``, where the user manual explains it, by its chapter's file's name
        in `docs/manual/` and, after `#`, a section's anchor (`Chapter.of`) — a field's own place
        there (`explained`), a setting's among them: the one builder of a help a person reads, which
        never cites a contract or the plan (core.md § 2; web.md § 7.1). A name no chapter could have
        is a ValueError."""
        if not sentence:
            return None
        return cls(sentence=sentence, manual=Chapter.of(manual) if manual is not None else None)


def explained(field: FieldInfo) -> str | None:
    """Where the page's help of ``field`` links the manual: the field's own place there, its
    `manual` — a chapter and the section that explains it beyond its sentence, chosen field by
    field — else none (core.md § 2; web.md § 7.1)."""
    return field_extras(field).get("manual")
