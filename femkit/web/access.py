"""Every request checked, every response marked (web.md § 5), before any handler runs.

Token mode only: sign-in, TLS and `--no-auth` are not built yet (plan § 4, M7's remainder). What the
door says of each request it refuses, and where the API's routes lie, are the page declaration's
(`door`, `addresses`; web.md § 8.1): no sentence or route is written here.
"""

from __future__ import annotations

import hmac
import re
from http import HTTPStatus
from typing import Any

from flask import Flask, Response, jsonify, request

from femkit.config import settings
from femkit.core import view
from femkit.core.errors import Refusal, Refused, UsageError
from femkit.core.operations import Context
from femkit.core.sentence import Sentence, say_from
from femkit.definitions import catalogue
from femkit.page import Page
from femkit.server.protocol import AUTHORIZATION, HEALTH_ROUTE, LOOPBACK, SCHEME, Listen

JSON_MB = 1   # megabytes, the core's one megabyte: a JSON request body larger is refused, 413 (web.md § 5)

HEADERS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
                               "font-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; "
                               "base-uri 'none'; object-src 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
}

OPEN = (HEALTH_ROUTE,)  # the one /api route that needs no token

# Each HTTP error flask raises before or in a route — routing, reading the body, sending a file —
# as the door's refusal: its code, and what the door says of it, by the declaration's `door` (web.md
# § 5). Any other is a defect.
HTTP_ERRORS = {HTTPStatus.BAD_REQUEST: ("body", "unread"), HTTPStatus.NOT_FOUND: ("route", "route"),
               HTTPStatus.METHOD_NOT_ALLOWED: ("method", "method"),
               HTTPStatus.REQUEST_ENTITY_TOO_LARGE: ("size", "size"),
               HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE: ("range", "range")}
#: Who may not ask (web.md § 5): a refusal of these is `Refused`, of any other a `UsageError`.
WHO = (HTTPStatus.UNAUTHORIZED, HTTPStatus.FORBIDDEN)


def said_by(template: str, **values: Any) -> Sentence:
    """One of the door's own sentences, the page declaration's `door` (web.md §§ 5, 8.1): each
    placeholder it holds filled by the value of its name, formed by its type (`say_from`)."""
    return say_from(template, values)


def http_error(declared: Page, status: int) -> tuple[str, Sentence]:
    """The code and the sentence of the door's refusal of the HTTP error ``status``, one of `HTTP_ERRORS`."""
    code, saying = HTTP_ERRORS[HTTPStatus(status)]
    return code, said_by(declared.door[saying], limit=JSON_MB)


def answer(exc: Refusal, status: int) -> Response:
    """A refusal as its HTTP answer: the vocabulary's one refusal answer (web.md § 7), with
    ``status``."""
    response = jsonify(view.RefusalAnswer.of(exc).model_dump(mode="json", by_alias=True))
    response.status_code = status
    return response


def refusal(status: int, code: str, subject: str | None, sentence: Sentence) -> Response:
    """A refusal at the door (web.md § 5): who may not ask (401, 403) is `Refused`, a request
    the door cannot take a `UsageError`; ``code`` says which, ``subject`` what it is about."""
    kind = Refused if status in WHO else UsageError
    return answer(kind(sentence, code=code, subject=subject), status)


def host_allowed(host: str, listen: Listen) -> bool:
    """The `Host` header names this server: on TCP its address and port, printed as
    127.0.0.1; on a Unix socket, whose local port the person picks when forwarding it,
    127.0.0.1, localhost or [::1] with any port."""
    if listen.socket:
        return re.fullmatch(r"(127\.0\.0\.1|localhost|\[::1\])(:\d{1,5})?", host) is not None
    return host == f"{LOOPBACK}:{listen.port}"


def install(app: Flask, token: str, listen: Listen, declared: Page,
            uploads: frozenset[str] | set[str] = frozenset()) -> None:
    """Every request checked before any handler runs (web.md § 5), each refusal said in the
    declaration's words; ``uploads``, the routes whose body is a file, an upload's apply: its declared
    type, any, and its own limit, `web.upload_max_mb`."""
    json_limit = catalogue.units(Context.from_process()).megabytes(JSON_MB)
    app.config["MAX_CONTENT_LENGTH"] = json_limit
    door, api = declared.door, declared.addresses.api
    download = declared.addresses.under("download")    # its one-time token is its credential (web.md §§ 1, 5)

    @app.before_request
    def check():
        host = request.headers.get("Host", "")
        if not host_allowed(host, listen):
            return refusal(HTTPStatus.FORBIDDEN, "host", "Host", said_by(door["host"]))
        if request.method not in ("GET", "HEAD"):
            if request.path in uploads:
                limit = settings.upload_limit(Context.from_process())   # read as the request comes
                if limit is not None and (request.content_length or 0) > limit.bytes:
                    return refusal(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "size", request.path,
                                   said_by(door["upload-size"], limit=limit.megabytes, setting=settings.UPLOAD_LIMIT))
                request.max_content_length = limit.bytes if limit is not None else json_limit
            elif request.mimetype != "application/json":
                return refusal(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "content-type", "Content-Type",
                               said_by(door["content-type"]))
            origin = request.headers.get("Origin")
            if origin is not None and origin != f"http://{host}":
                return refusal(HTTPStatus.FORBIDDEN, "origin", "Origin", said_by(door["origin"]))
        if request.path.startswith(api) and request.path not in OPEN and not request.path.startswith(download):
            given = request.headers.get(AUTHORIZATION, "")
            scheme, _, value = given.partition(" ")
            if scheme != SCHEME or not hmac.compare_digest(value.encode(), token.encode()):
                return refusal(HTTPStatus.UNAUTHORIZED, "token", AUTHORIZATION, said_by(door["token"]))
        return None

    @app.after_request
    def mark(response: Response) -> Response:
        for name, value in HEADERS.items():
            response.headers[name] = value
        if request.path.startswith(api):
            response.headers["Cache-Control"] = "no-store"
        return response
