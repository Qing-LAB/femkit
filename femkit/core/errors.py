"""Refusals: refused before acting, exit 2 (core.md § 9).

Any exception that is not a ``Refusal`` is a defect or an unavailable system.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Iterable

from femkit.core.sentence import Sentence

if TYPE_CHECKING:  # core/view.py and core/issues.py sit above this module: their types are named, never imported
    from femkit.core.issues import Issue
    from femkit.core.view import Action


class Refusal(Exception):
    """Refused before acting. What it says is its ``sentence``, its template and its values kept
    apart (core.md § 12): a surface prints it whole, `str()`, and `--json` and the page receive the
    template and each value by its name. Like a finding (core/issues.py), it carries a ``code`` that
    tells it apart from other refusals of its kind — a surface, a script or a test reads the code and
    a value by its name, never the wording — and the ``subject`` it is about; ``next`` holds what a
    person may do instead, each an `Action` (core/view.py) the surface renders: a command, or a
    button; ``issues`` the findings it rests on (core/issues.py), every one, which each surface
    shows before its sentence (core.md § 9). Without a code of its own, a refusal's code is its
    kind's."""

    def __init__(self, sentence: Sentence, next: Iterable[Action] = (), *, code: str | None = None,
                 subject: str | None = None, issues: Iterable[Issue] = ()):
        if not isinstance(sentence, Sentence):   # held at the door: a sentence is made by the renderer, never bare text
            raise TypeError(f"a refusal says a Sentence (core.md § 12), not {type(sentence).__name__}: {sentence!r}")
        super().__init__(str(sentence))
        self.sentence = sentence
        self.code = code or re.sub(r"(?<!^)(?=[A-Z])", "-", self.kind).lower()  # PlanStale: plan-stale
        self.subject = subject
        self.next = tuple(next)
        self.issues = tuple(issues)
        if self.next:  # held at the door: a next step is never bare text; a refusal with none needs no vocabulary
            from femkit.core.view import Action
            if not all(isinstance(n, Action) for n in self.next):
                raise TypeError(f"a refusal's next steps are Actions, not {[type(n).__name__ for n in self.next]}")


    @property
    def kind(self) -> str:
        """Its kind (core.md § 9): the type just below `Refusal` — a narrower class a domain keeps
        for itself is still answered as its kind."""
        mro = type(self).__mro__
        return mro[max(mro.index(Refusal) - 1, 0)].__name__   # a bare Refusal, which none raises, is "Refusal"


class Refused(Refusal):
    """A state does not allow the action (core.md § 7) — making what exists already among them."""


class Unstated(Refusal):
    """Something the work needs is not stated outside the request, and femkit never guesses it
    (framework.md § 4; core.md § 9): a setting, the package manager, a scheduler's kind or command, a
    resource the study does not state, a machine's record."""


class Busy(Refusal):
    """The subject's lock is held (core.md § 5)."""


class ConsentDeclined(Refusal):
    """The person said no, or there is no terminal and no --yes."""


class PlanStale(Refusal):
    """The state changed between plan and apply (api.md § 3)."""


class UsageError(Refusal):
    """The request's own problem (core.md § 9): a field it needs and does not give — a missing
    choice of a request — or one that does not validate, naming what does not exist among them."""
