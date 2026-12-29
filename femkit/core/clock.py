"""How femkit writes a moment: UTC, ISO 8601, to the second — in every record, event log and server
log line — and reads one back from a record (`from_stamp`); and the one moment for a name,
`moment_name`: UTC to the microsecond, safe in any file system — an operation's folder, a trash
entry, a demo's `replaced/<moment>/` — each taken when its step runs, never held by a plan.
Standard library only: the web server's supervisor
and a program inside an environment write moments
by it too."""

from __future__ import annotations

import re
from datetime import datetime, timezone

#: The one moment for a name: UTC to the microsecond, no `:` in it.
NAME_FORMAT = "%Y%m%dT%H%M%S.%fZ"
#: What a moment for a name reads as, whole.
NAME = re.compile(r"\d{8}T\d{6}\.\d{6}Z")


def now() -> datetime:
    """This moment, in UTC."""
    return datetime.now(timezone.utc)


def stamp(moment: datetime | None = None) -> str:
    """``moment`` — now, when none is given — as femkit writes it: `2026-11-24T09:30:00+00:00`."""
    return (moment or now()).astimezone(timezone.utc).isoformat(timespec="seconds")


def from_stamp(text: str) -> datetime | None:
    """The moment a record's stamp holds, `stamp`'s, or the same written by a script's `date -u`;
    None for a text that is no moment with its offset."""
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else None


def moment_name(moment: datetime | None = None) -> str:
    """``moment`` — now, when none is given — as a name holds it: `20261124T093000.123456Z`, UTC to
    the microsecond, safe in any file system."""
    return (moment or now()).astimezone(timezone.utc).strftime(NAME_FORMAT)


def from_name(text: str) -> datetime | None:
    """The moment a name holds, `moment_name`'s; None for a text that is no such moment."""
    if not NAME.fullmatch(text):
        return None
    return datetime.strptime(text, NAME_FORMAT).replace(tzinfo=timezone.utc)
