"""The server domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code (web.md § 7.2)."""

from __future__ import annotations

from femkit.core.view import Verb

from femkit.core.commandline import contradicting
from femkit.core.schema import Model
from pydantic import Field, model_validator


DEFAULT_PORT = 8000


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
SERVE_SECTION = "1-install.md#the-web-page--serve"
RELOCK_SECTION = "1-install.md#commands-for-changing-femkit-itself"


class ServeRequest(Model):
    """Where the server listens, and how its log is kept."""

    port: int | None = Field(None, ge=1, le=65535,
                             description=f"the port to listen on, at 127.0.0.1; default: {DEFAULT_PORT}")
    socket: bool = Field(False, description="listen on a Unix socket only you can open; the default on a "
                                            "cluster's login node")
    tcp: bool = Field(False, description="listen on TCP, even on a cluster's login node")
    log_max_mb: int = Field(20, ge=1, description="the log's size in MB past which it is compressed and a new one "
                                                  "started")
    log_keep: int = Field(5, ge=0, description="how many compressed logs are kept")

    @model_validator(mode="after")
    def _one_way(self) -> "ServeRequest":
        if self.socket and self.tcp:
            raise ValueError(contradicting(type(self), "socket", "tcp"))
        return self


def _one_server(req):
    """`--socket` names the server on the Unix socket, `--port` one on TCP: a request naming both
    is refused by its schema, never one of them dropped (web.md § 4)."""
    if req.socket and req.port is not None:
        raise ValueError(contradicting(type(req), "socket", "port"))
    return req


class TargetRequest(Model):
    """Which server."""

    port: int | None = Field(None, ge=1, le=65535, description=f"the server on this port; default: {DEFAULT_PORT}")
    socket: bool = Field(False, description="the server on the Unix socket")
    force: bool = Field(False, description="even while a command started from the page runs; that command stops too")
    _one = model_validator(mode="after")(_one_server)


class StatusRequest(Model):
    """Every server of this account, or the one named."""

    port: int | None = Field(None, ge=1, le=65535, description="only the server on this TCP port",
                             json_schema_extra={"manual": SERVE_SECTION})
    socket: bool = Field(False, description="only the server on the Unix socket",
                         json_schema_extra={"manual": SERVE_SECTION})
    _one = model_validator(mode="after")(_one_server)


class BuildRequest(Model):
    """How to build the page."""

    relock: bool = Field(False, description="first solve frontend/package-lock.json again from package.json",
                         json_schema_extra={"manual": RELOCK_SECTION})


# ------------------------------------------------------------------ the operations these requests are for

SERVE_FOREGROUND = Verb("serve.foreground", ServeRequest, on_machine=True, effect="changes", manual="1-install.md")
SERVE_RESTART = Verb("serve.restart", TargetRequest, on_machine=True, effect="changes", manual="1-install.md")
SERVE_START = Verb("serve.start", ServeRequest, on_machine=True, effect="changes", manual="1-install.md")
SERVE_STATUS = Verb("serve.status", StatusRequest, on_machine=True, effect="reads", manual="1-install.md")
SERVE_STOP = Verb("serve.stop", TargetRequest, on_machine=True, effect="changes", manual="1-install.md")
WEB_BUILD = Verb("web.build", BuildRequest, on_machine=True, effect="changes", manual="1-install.md")
