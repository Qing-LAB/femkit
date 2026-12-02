"""The HTTP server the child runs (web.md § 4): on the socket its supervisor opened, with
a bounded pool of threads and a time limit for reading a request, so a slow or silent
client can neither stall nor exhaust it. No debugger or reloader is ever served."""

from __future__ import annotations

import os
import socket
import struct
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from werkzeug.serving import BaseWSGIServer, WSGIRequestHandler

from femkit.server.protocol import HEALTH_ROUTE, LOOPBACK, Listen, event_line
from femkit.web.app import STREAMS

THREADS = 16          # the server's threads: above the app's cap on event streams, checked when it starts
READ_TIMEOUT = 15.0   # seconds a connection may take to send a request, and stay idle


class _Handler(WSGIRequestHandler):
    """One line per request on stdout, which the supervisor writes to the log: method, path
    without its query, status, time — never a header, a token or a body (web.md § 4). The
    health route answered is not a line: `status` writes nothing, not even there."""

    server_version = "femkit"  # no version string reaches a response (web.md § 5)
    sys_version = ""

    def version_string(self) -> str:
        return "femkit"

    def log_request(self, code="-", size="-") -> None:
        status = getattr(code, "value", code)
        path = (getattr(self, "path", "") or "").split("?", 1)[0]
        if path == HEALTH_ROUTE and status == 200:
            return
        path = path.encode("unicode_escape").decode("ascii")
        elapsed = (time.monotonic() - getattr(self, "_began", time.monotonic())) * 1000
        print(event_line("request", f"{getattr(self, 'command', None) or '-'} {path or '-'} "
                                    f"{status} {elapsed:.0f} ms"), end="", flush=True)

    def log_error(self, format: str, *args) -> None:
        print(event_line("error", format % args), end="", flush=True)

    def log_message(self, format: str, *args) -> None:
        pass  # werkzeug's own lines would carry the full request line

    def handle_one_request(self) -> None:
        """A request's line and headers must all arrive within the server's read limit, not each
        read: a client sending one byte at a time would otherwise hold a thread for ever."""
        self._began = time.monotonic()
        self._deadline = threading.Timer(self.server.read_timeout, self._expire)
        self._deadline.daemon = True
        self._deadline.start()
        try:
            super().handle_one_request()
        finally:
            self._deadline.cancel()

    def parse_request(self) -> bool:
        parsed = super().parse_request()
        self._deadline.cancel()  # the headers are in: the body and the answer have their own limits
        return parsed

    def _expire(self) -> None:
        try:
            self.connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


class BoundedServer(BaseWSGIServer):
    multithread = True  # HTTP/1.1, as werkzeug enables for a threaded server

    def __init__(self, listen: Listen, app, fd: int, *, threads: int, read_timeout: float) -> None:
        """The server on ``fd``, its configuration ``threads`` serving requests and ``read_timeout``,
        the seconds a connection may take to send a request and stay idle (web.md §§ 4, 5) — each
        handed by its caller, the server's child handing `THREADS` and `READ_TIMEOUT` (testing.md
        § 2.1)."""
        if STREAMS >= threads:  # each open stream holds a thread: requests would find none free (web.md § 5)
            raise RuntimeError(f"the cap on event streams, {STREAMS}, is not below the {threads} threads "
                               "that serve requests")
        self.listen_on, self.read_timeout = listen, read_timeout
        self.pool = ThreadPoolExecutor(max_workers=threads, thread_name_prefix="request")
        host = f"unix://{listen.socket}" if listen.socket else LOOPBACK
        super().__init__(host, listen.port or 0, app, handler=_Handler, fd=fd)

    def verify_request(self, request, client_address) -> bool:
        """On a Unix socket, only its owner's processes are served (`SO_PEERCRED`)."""
        if self.listen_on.socket:
            creds = request.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i"))
            _, uid, _ = struct.unpack("3i", creds)
            if uid != os.getuid():
                print(event_line("error", f"a connection from uid {uid} refused"), end="", flush=True)
                return False
        return True

    def process_request(self, request, client_address) -> None:
        request.settimeout(self.read_timeout)
        self.pool.submit(self._serve, request, client_address)

    def _serve(self, request, client_address) -> None:
        try:
            self.finish_request(request, client_address)
        except Exception:  # noqa: BLE001 — one connection's failure never ends the server
            self.handle_error(request, client_address)
        finally:
            self.shutdown_request(request)

    def handle_error(self, request, client_address) -> None:
        print(event_line("error", repr(sys.exc_info()[1])), end="", flush=True)

    def close(self) -> None:
        """After `serve_forever` returns: no new request starts; those running are left to end."""
        self.pool.shutdown(wait=False, cancel_futures=True)
        self.server_close()
