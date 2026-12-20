"""The flask application: the routes of web.md § 1, built from the registry.

Nothing here knows an operation: each is served from its declaration, as the
command line serves it (api.md § 4). Each route's path, and every sentence it
answers a refusal with, is the page declaration's (`addresses`, `door`; web.md
§ 8.1). A read's answer carries the tag of what it rested on, and a read sent
with a tag that still stands is answered `304`, no file opened (web.md § 1).
"""

from __future__ import annotations

import base64
import mimetypes
import queue
import secrets
import threading
import time
import traceback
from collections import OrderedDict
from http import HTTPStatus
from pathlib import Path
from typing import Iterator

from pydantic import ValidationError

from flask import Flask, Response, abort, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException
from werkzeug.http import parse_etags, quote_etag

from femkit import reference, registry
from femkit.core import actions, commandline, eventlog, reading, view
from femkit.core.schema import choices
from femkit.core.markdown import headings
from femkit.core.errors import Busy, PlanStale, Refusal
from femkit.core.operations import (Applying, Context, FileOutcome, Operation, OperationAddress, Plan, PlanAnswer,
                                    SilentObserver, Started, operations_root, upload_field)
from femkit.core.process import TAIL_LINES, reap, tail
from femkit.core.sentence import parsed
from femkit.definitions import catalogue, groups
from femkit.server import health, protocol
from femkit import page as page_declaration
from femkit.server.protocol import HEALTH_ROUTE, STREAM, TICK, Listen
from femkit.web import access, docs

STATIC = Path(__file__).parent / "static"
STREAMS = 8              # open event streams at most, below the thread pool's size (web.md § 5; serving.py)
KEEPALIVE = 5.0          # seconds of quiet after which a stream sends an empty line

REFUSAL_STATUS = HTTPStatus.CONFLICT   # a refusal's answer (api.md § 4.3)
DOWNLOAD_FOR = 300.0         # seconds a download's address is good for, once
TAGS = 512                   # reads' tags whose times and sizes the server keeps, the oldest dropped first
NONCE = (8, 128)             # the length of a health route's nonce, at least and at most


class _Downloads:
    """The files outcomes are, each by a one-time token made for that outcome alone: good once, and
    for `DOWNLOAD_FOR` seconds, so the session's token never stands in an address a browser may keep
    or log (web.md § 1). Each is held as its operation and its outcome — names and sizes, never
    bytes — and made as it is sent."""

    def __init__(self, addresses: page_declaration.Addresses) -> None:
        self.held: dict[str, tuple[Operation, FileOutcome, float]] = {}
        self.lock = threading.Lock()
        self.addresses = addresses

    def give(self, op: Operation, outcome: FileOutcome) -> FileOutcome:
        """``outcome`` with its download's address, where it is done."""
        if not outcome.ok():
            return outcome
        token = secrets.token_urlsafe(protocol.TOKEN_BYTES)
        with self.lock:
            now = time.monotonic()
            self.held = {t: h for t, h in self.held.items() if h[2] > now}
            self.held[token] = (op, outcome, now + DOWNLOAD_FOR)
        return outcome.model_copy(update={"address": self.addresses.route("download", token=token)})

    def take(self, token: str) -> tuple[Operation, FileOutcome] | None:
        """The file ``token`` gives, once; none for a token not given, taken already, or too old."""
        with self.lock:
            held = self.held.pop(token, None)
        if held is None or held[2] <= time.monotonic():
            return None
        return held[:2]


class _Tags:
    """What each tag a read's answer carried stands for (web.md § 1): what that read rested on, its
    files and folders with their times and sizes and its moments, kept in memory and shared by the
    server's threads — never an answer, nothing read, and never read in place of a file: it only says
    whether to read again. At most `TAGS` are kept, the oldest dropped first; a tag no longer kept, or
    one from before a restart, costs one full read."""

    def __init__(self) -> None:
        self.held: OrderedDict[str, reading.RestsOn] = OrderedDict()
        self.lock = threading.Lock()

    def keep(self, rests: reading.RestsOn, operation: str, request_: dict) -> str | None:
        """The tag of the answer a read of ``operation`` for ``request_`` gave, kept with what it
        rested on; none for a read no tag vouches for — one that started a process (api.md § 2.4)."""
        tag = rests.tag(operation, request_)
        if tag is not None:
            with self.lock:
                self.held[tag] = rests
                self.held.move_to_end(tag)
                while len(self.held) > TAGS:
                    self.held.popitem(last=False)
        return tag

    def stands(self, tag: str, operation: str, request_: dict) -> bool:
        """Whether ``tag`` is one kept for ``operation`` and ``request_``, and all its read rested on
        still stands — by times and sizes and the clock, no file opened (api.md § 2.4)."""
        with self.lock:
            rests = self.held.get(tag)
        return rests is not None and rests.tag(operation, request_) == tag and rests.still()


def _sent_tags() -> set[str]:
    """The tags a read was sent with to be checked, in the header the grammar names (web.md §§ 1, 8.1);
    none for a read sent whole."""
    sent = request.headers.get(protocol.CHECK)
    return parse_etags(sent).as_set(include_weak=True) if sent else set()


def _tagged(response: Response, tag: str | None) -> Response:
    """A read's answer with its tag, weak, in the header the grammar names; none where it carries none
    (web.md § 1)."""
    if tag is not None:
        response.headers[protocol.TAG] = quote_etag(tag, weak=True)
    return response


def _json(model) -> Response:
    """A route's answer: one of the vocabulary's models (web.md § 7), as JSON."""
    return jsonify(model.model_dump(mode="json", by_alias=True))


def _line(model) -> str:
    """One line of a streamed answer."""
    return model.model_dump_json(by_alias=True) + "\n"


def _rule(addresses: page_declaration.Addresses, name: str) -> str:
    """The route ``name`` as flask writes a rule: each part the declaration writes `{name}` as
    `<name>`, and `{name:path}`, which may hold a `/`, as `<path:name>`."""
    route, out, at = addresses.route(name), [], 0
    for p in parsed(route):
        out += [route[at:p.span[0]], f"<{p.argument}:{p.name}>" if p.argument else f"<{p.name}>"]
        at = p.span[1]
    return "".join(out) + route[at:]


def _started(observer: "_Started") -> Iterator[str]:
    """A line for each run that started since the last asked: its operation directory and its steps."""
    while not observer.started.empty():
        yield _line(observer.started.get())


def _ended(kind: str, value) -> str:
    """The last line of an apply's answer: how it ended — its outcome, a refusal, or a defect, said
    in the log as every defect is (web.md § 1)."""
    if kind == "outcome":
        return _line(view.Ended(ok=value.ok(), outcome=value.model_dump(mode="json")))
    if isinstance(value, Refusal):
        return _line(view.RefusalAnswer.of(value))
    _told(value)
    return _line(view.DefectAnswer.of(value))


def _told(exc: BaseException) -> None:
    """A defect's traceback, into the server's log, as every line of it is written (web.md § 4)."""
    protocol.told("defect", "".join(traceback.format_exception(exc)))


def _defect(exc: BaseException) -> Response:
    """A defect: the reason and the operation's log, never a stack trace (web.md § 5); its traceback in
    the server's log."""
    _told(exc)
    response = _json(view.DefectAnswer.of(exc))
    response.status_code = HTTPStatus.INTERNAL_SERVER_ERROR
    return response


def _body(door: dict[str, str]) -> dict:
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise _BadBody(door["body"])
    return data


class _BadBody(Exception):
    """A body the route cannot take: refused at the door, code `body` (web.md § 5)."""


class _Started(SilentObserver):
    """Tells the route each run as it starts — its operation directory, and the steps it runs as its
    own plan states them: an operation over several subjects runs once per subject (core.md § 6),
    each run's steps named as its event log names them (web.md § 1)."""

    def __init__(self) -> None:
        self.started: queue.Queue[Started] = queue.Queue()

    def operation_start(self, plan: Plan, where: Path) -> None:
        self.started.put(Started.of(plan, where))


def _operation_dir(subject: str, at: str) -> Path:
    address = OperationAddress.parse(subject, at)
    if address is None:
        abort(HTTPStatus.NOT_FOUND)
    root, where = operations_root().resolve(), address.folder().resolve()
    if root not in where.parents or not (where / eventlog.FILE).is_file():
        abort(HTTPStatus.NOT_FOUND)
    return where


def create_app(token: str, listen: Listen, *, operations: dict[str, Operation], checkout: Path) -> Flask:
    """The application serving ``operations`` and the documents of ``checkout``, the repository the
    viewer shows (web.md §§ 1, 2) — each handed by its caller, the server's child handing the
    registry's and the checkout femkit runs from, never a default only a test overrides (testing.md
    § 2.1). Each request's context is the process's (api.md § 2.4)."""
    app = Flask(__name__, static_folder=None)
    app.url_map.merge_slashes = False  # a path is taken as written, never rewritten into another
    app.json.sort_keys = False         # an answer keeps its model's order: the declaration's groups in the person's (web.md § 8.1)
    ops = registry.offered(operations, "page")
    begun = Context.from_process()
    declared = page_declaration.load(ops, begun.definitions)
    door, addresses = declared.door, declared.addresses
    access.install(app, token, listen, declared,
                   uploads={addresses.served(name, op.changes)["apply"] for name, op in ops.items()
                            if op.changes and upload_field(op.request) is not None})
    downloads = _Downloads(addresses)
    tags = _Tags()
    documents, document_limit = checkout, catalogue.units(begun).megabytes(docs.LIMIT_MB)
    # The digest of the declaration and the schemas this server serves, as its own code gives them: a page
    # built from others — femkit updated under a running server — says the server is older (web.md § 9.1).
    served = page_declaration.digest(declared, reference.page_schemas())
    # The line that restarts this server, its own port or socket named: what such a page shows (§ 9.1).
    restarting = page_declaration.restart(declared, listen).command
    streams = threading.BoundedSemaphore(STREAMS)
    stopping = threading.Event()  # set when the server stops: every event stream ends
    app.extensions["femkit.stopping"] = stopping

    def lookup(words: str) -> Operation:
        op = ops.get(addresses.named(words))
        if op is None:
            abort(HTTPStatus.NOT_FOUND)
        return op

    @app.errorhandler(Refusal)
    def refused(exc: Refusal):
        return access.answer(exc, REFUSAL_STATUS)

    @app.errorhandler(_BadBody)
    def bad_body(exc: _BadBody):
        return access.refusal(HTTPStatus.BAD_REQUEST, "body", request.path, access.said_by(str(exc)))

    @app.errorhandler(Exception)
    def defect(exc: Exception):
        """Whatever else a route meets, answered in JSON, never as an HTML page (web.md § 5): an
        HTTP error the door has a code for is refused with it, anything else is a defect."""
        if isinstance(exc, HTTPException) and exc.code in access.HTTP_ERRORS:
            code, message = access.http_error(declared, exc.code)
            return access.refusal(exc.code, code, request.path, message)
        return _defect(exc)

    # ------------------------------------------------------------ the routes

    @app.get(HEALTH_ROUTE)
    def health_route():
        nonce = request.args.get("nonce", "")
        least, most = NONCE
        if not least <= len(nonce) <= most:
            return access.refusal(HTTPStatus.BAD_REQUEST, "nonce", "nonce",
                                  access.said_by(door["nonce"], least=least, most=most))
        return _json(view.Proof(proof=health.proof(token, nonce)))

    @app.get(_rule(addresses, "operations"))
    def list_operations():
        ctx = Context.from_process()
        return jsonify([view.OperationInfo(name=op.name, description=op.doc, effect=op.verb.effect,
                                           group=groups.group_name(op.name),
                                           words=commandline.words(op.name, op.request, {}),
                                           routes=addresses.served(op.name, op.changes),
                                           fills=[actions.Fill.of(op.request, n) for n in op.request.model_fields],
                                           request=op.request.model_json_schema(),
                                           result=op.result.model_json_schema(mode="serialization"),
                                           choices={name: held[1] for name, field in op.request.model_fields.items()
                                                    if (held := choices(field, ctx)) is not None}
                                           ).model_dump(mode="json") for op in ops.values()])

    @app.get(_rule(addresses, "page"))
    def declaration_route():
        response = _json(declared)
        response.headers[protocol.TAG] = quote_etag(served)
        response.headers[page_declaration.RESTART_HEADER] = restarting
        return response

    @app.post(_rule(addresses, "plan"))
    def plan_route(words: str):
        op = lookup(words)
        if not op.changes:
            abort(HTTPStatus.NOT_FOUND)
        ctx = Context.from_process()
        req = op.request_from(_body(door), ctx)  # a refusal of the body is the client's, never a defect
        plan = op.plan(req, ctx)
        return _json(PlanAnswer.of(plan))

    def outcome_of(op: Operation, value):
        """An apply's outcome as the route answers it: one naming a file carrying its one-time
        download address (web.md § 1)."""
        return downloads.give(op, value) if isinstance(value, FileOutcome) else value

    @app.post(_rule(addresses, "apply"))
    def apply_route(words: str):
        op = lookup(words)
        if not op.changes:
            abort(HTTPStatus.NOT_FOUND)
        upload = upload_field(op.request) is not None
        # the body is the file itself, its request and digest in the query, by their names (web.md § 1)
        body = request.args.to_dict() if upload else _body(door)
        try:
            applying = Applying.model_validate(body)
        except ValidationError:
            raise _BadBody(door["body-upload" if upload else "body-apply"]) from None
        ctx = Context.from_process()
        req = op.request_from(applying.request, ctx)
        plan = op.plan(req, ctx)
        if plan.digest() != applying.digest:   # the same request planned again, its next step (api.md § 3)
            raise PlanStale(access.said_by(door["plan-differs"]),
                            (actions.command(op.verb, **req.model_dump(mode="json", exclude_defaults=True)),),
                            code="plan-differs", subject=op.name)
        observer, done = _Started(), queue.Queue(maxsize=1)

        def work(stream=None) -> None:  # runs to its end whether or not the page still reads (web.md § 1)
            try:
                applied = op.apply(plan, ctx, observer, upload=stream) if upload else op.apply(plan, ctx, observer)
                done.put(("outcome", outcome_of(op, applied)))
            except BaseException as exc:  # noqa: BLE001 — handed to the route
                done.put(("error", exc))

        if upload:   # the body read here, in the request's own thread, before the answer begins
            work(request.stream)
            kind, value = done.get()
            if kind == "error" and isinstance(value, Refusal) and observer.started.empty():
                return access.answer(value, REFUSAL_STATUS)
            return Response("".join([*_started(observer), _ended(kind, value)]), mimetype=STREAM)
        threading.Thread(target=work, name=f"apply {op.name}", daemon=True).start()
        while True:  # until the run starts, or ends before starting (a refusal, a held lock)
            try:
                first = observer.started.get(timeout=TICK)
                break
            except queue.Empty:
                if not done.empty():
                    kind, value = done.get()
                    if kind == "outcome":
                        return _json(view.Ended(ok=value.ok(), outcome=value.model_dump(mode="json")))
                    if isinstance(value, Refusal):
                        return access.answer(value, REFUSAL_STATUS)
                    return _defect(value)

        def answer() -> Iterator[str]:
            yield _line(first)
            while True:  # each later run's directory as it starts, until the apply ends
                try:
                    kind, value = done.get(timeout=TICK)
                    break
                except queue.Empty:
                    yield from _started(observer)
            yield from _started(observer)
            yield _ended(kind, value)

        return Response(answer(), mimetype=STREAM)

    @app.post(_rule(addresses, "run"))
    def run_route(words: str):
        op = lookup(words)
        if op.changes:
            served = addresses.served(op.name, op.changes)
            return access.refusal(HTTPStatus.METHOD_NOT_ALLOWED, "method", request.path, access.said_by(
                door["changes"], operation=op.name, plan=served["plan"], apply=served["apply"]))
        body = _body(door)
        reap()                          # a process this server started and that ended: gone before a check
        for sent in _sent_tags():       # a check: its tag still stands, so the answer held stands (web.md § 1)
            if tags.stands(sent, op.name, body):
                return _tagged(Response(status=protocol.UNCHANGED), sent)
        ctx = Context.from_process()
        try:
            with reading.recorded() as rests:          # what the read rests on, as it reads (api.md § 2.4)
                req = op.request_from(body, ctx)
                result = op.run(req, ctx)
                answer = _json(view.RunAnswer(ok=result.ok(), result=result.model_dump(mode="json")))
        except Refusal as exc:                         # a refusal carries its tag too; a defect none
            return _tagged(access.answer(exc, REFUSAL_STATUS), tags.keep(rests, op.name, body))
        return _tagged(answer, tags.keep(rests, op.name, body))

    @app.get(_rule(addresses, "download"))
    def download_route(token: str):
        """The file an outcome is, made as it is sent — its operation's stream — and written nowhere
        here, its exact length its `Content-Length`, under its name: its token good once and for a
        short while; a source shorter than it was measured, or a cut connection, ends it short, and one
        longer is sent cut at its measured size, named in the operation's log (web.md § 1)."""
        held = downloads.take(token)
        if held is None:
            abort(HTTPStatus.NOT_FOUND)
        op, outcome = held
        response = Response(op.stream(outcome),
                            mimetype=mimetypes.guess_type(outcome.name)[0] or "application/octet-stream")
        response.headers["Content-Length"] = str(outcome.size)
        response.headers["Content-Disposition"] = f'attachment; filename="{outcome.name}"'
        return response

    @app.get(_rule(addresses, "events"))
    def events_route(subject: str, at: str):
        where, path = _operation_dir(subject, at), request.path

        def stream() -> Iterator[str]:
            # The slot is taken here, when the stream is read, so a response never read (HEAD)
            # holds none; a client that went away is found by the next keep-alive line.
            if not streams.acquire(blocking=False):
                yield _line(view.RefusalAnswer.of(Busy(access.said_by(door["streams"], count=STREAMS), code="streams",
                                                       subject=path)))
                return
            try:
                sent, quiet = None, 0.0
                while not stopping.is_set():
                    folded = eventlog.fold(eventlog.EventLog.of(where).events())
                    if folded != sent:          # the log's fold, each time it changes (core.md § 6)
                        yield _line(folded)
                        sent, quiet = folded, 0.0
                    if folded.ended or folded.interrupted:
                        return
                    if quiet >= KEEPALIVE:
                        yield "\n"
                        quiet = 0.0
                    stopping.wait(TICK)
                    quiet += TICK
            finally:
                streams.release()

        return Response(stream(), mimetype=STREAM)

    @app.get(_rule(addresses, "tail"))
    def tail_route(subject: str, at: str, step: str):
        where = _operation_dir(subject, at)
        found = next((s for s in eventlog.fold(eventlog.EventLog.of(where).events()).steps if s.id == step), None)
        if found is None:
            abort(HTTPStatus.NOT_FOUND)                   # a step the operation's log does not name
        if found.log is None:
            return _json(view.Lines())
        path = Path(found.log).resolve()
        if where not in path.parents or not path.is_file():
            abort(HTTPStatus.NOT_FOUND)
        return _json(view.Lines(lines=tail(path, TAIL_LINES)))

    # ------------------------------------------------------------ the documents

    @app.get(_rule(addresses, "docs"))
    def docs_list():
        return _json(view.Documents(files=[p for p in docs.listing(documents) if p.endswith(docs.MARKDOWN)]))

    @app.get(_rule(addresses, "doc"))
    def docs_file(path: str):
        found = docs.read(documents, path, document_limit)
        if found is None:
            abort(HTTPStatus.NOT_FOUND)
        kind, data = found
        if kind == "markdown":
            text = data.decode("utf-8", errors="replace")
            return _json(view.Document(path=path, text=text, headings=[
                view.DocumentHeading(level=h.level, text=h.text, anchor=h.anchor) for h in headings(text)]))
        return _json(view.Image(path=path, type=kind, data=base64.b64encode(data).decode("ascii")))

    # ------------------------------------------------------------ the page

    @app.get("/")
    def page():
        if not (STATIC / "index.html").is_file():
            return Response(door["not-built"] + "\n", mimetype="text/plain")
        return send_from_directory(STATIC, "index.html")

    def static_file(name: str):
        return send_from_directory(STATIC, name)

    # The document viewer and the bundle's files, at the addresses the declaration gives (web.md §§ 1, 8.1).
    app.add_url_rule(addresses.documents, "docs_page", page, methods=["GET"])
    app.add_url_rule(addresses.bundle + "<path:name>", "static_file", static_file, methods=["GET"])

    return app
