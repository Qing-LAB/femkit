"""Findings a person should act on (core.md § 10)."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import Field, computed_field, model_validator

from femkit.core.errors import Refusal
from femkit.core.schema import Model, matching
from femkit.core.sentence import Sentence
from femkit.core.actions import Action

CODE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")   # kebab-case: what tests and programs match on


class Issue(Model):
    """One finding: what it is about, what is wrong, where the person opens it, what would be
    right, and what a person may do next. What is wrong is its ``sentence``, its template and its
    values kept apart (core.md § 12); its ``message`` is that sentence written whole, computed from
    it and serialized with it, never given apart from it, nor read back."""

    severity: Literal["error", "warning", "info"] = Field(description="how much it matters")
    code: str = matching(CODE, description="which finding it is: what tests and programs match on, kebab-case")
    subject: str = Field(description="what it is about: an environment, a key, a file, an address")
    label: str | None = Field(default=None, description="what it is called, where that is not its address")
    sentence: Sentence = Field(description="what is wrong: its template and its values, kept apart",
                               json_schema_extra={"doc": "core.md § 12"})
    file: str | None = Field(default=None, description="the file it is about; a project's by its path from the "
                                                       "project's folder")
    key: str | None = Field(default=None, description="the key in that file, its dotted path: `conditions.left.kind`")
    line: int | None = Field(default=None, ge=1, description="the line of that file where its key stands, from 1")
    right: str | None = Field(default=None, description="the value that would be right, as the file writes it")
    choices: tuple[str, ...] = Field(default=(), description="the values that would be right, when more than one "
                                                             "would, each as the file writes it")
    next: tuple[Action, ...] = Field(default=(), description="the commands that would resolve it")

    @model_validator(mode="before")
    @classmethod
    def _computed_unread(cls, data: Any) -> Any:
        """Its message, computed from its sentence, is never read back: a finding written as JSON
        reads as itself."""
        return {k: v for k, v in data.items() if k not in cls.model_computed_fields} if isinstance(data, dict) else data

    @computed_field(description="what is wrong, in one sentence: its sentence written whole")
    @property
    def message(self) -> str:
        return str(self.sentence)

    @model_validator(mode="after")
    def _right_or_choices(self) -> "Issue":
        if self.right is not None and self.choices:
            raise ValueError("one value that would be right, or the choices among several — not both")
        return self

    @classmethod
    def of(cls, refusal: Refusal, severity: Literal["error", "warning", "info"],
           sentence: Sentence | None = None) -> "Issue":
        """``refusal`` as a finding (core.md § 10): its code, its subject, its next steps and its
        sentence, values and all, kept — the one way a refusal becomes an issue, never by hand — unless
        another sentence is given. A refusal names its subject (core.md § 9); one that names none is a
        defect here."""
        if refusal.subject is None:
            raise TypeError(f"the refusal {refusal.code!r} names no subject, so no finding can be made of it: every "
                            "refusal names its subject (core.md § 9)")
        return cls(severity=severity, code=refusal.code, subject=refusal.subject,
                   sentence=sentence if sentence is not None else refusal.sentence, next=refusal.next)
