"""The server domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code (web.md § 7.2)."""

from __future__ import annotations

from femkit.core.actions import Verb
from femkit.core.commandline import ARGUMENT

from femkit.core.schema import Model
from pydantic import Field


DEFAULT_PORT = 8000


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
SERVE_SECTION = "1-install.md#the-web-page--serve"
CHANGING_SECTION = "1-install.md#commands-for-changing-femkit-itself"


class ServeRequest(Model):
    """Where the server listens, and how its log is kept."""

    port: int | None = Field(None, ge=1, le=65535,
                             description=f"the port to listen on, at 127.0.0.1; default: {DEFAULT_PORT}",
                             json_schema_extra={"manual": SERVE_SECTION})
    socket: bool = Field(False, description="listen on a Unix socket only you can open; the default on a "
                                            "cluster's login node",
                         json_schema_extra={"manual": SERVE_SECTION, "contradicts": ["port", "tcp"]})
    tcp: bool = Field(False, description="listen on TCP, even on a cluster's login node",
                      json_schema_extra={"manual": SERVE_SECTION})
    log_max_mb: int = Field(20, ge=1, description="the log's size in MB past which it is compressed and a new one "
                                                  "started")
    log_keep: int = Field(5, ge=0, description="how many compressed logs are kept")


class TargetRequest(Model):
    """Which server."""

    port: int | None = Field(None, ge=1, le=65535, description=f"the server on this port; default: {DEFAULT_PORT}, "
                                                              "or the socket on a cluster's login node",
                             json_schema_extra={"manual": SERVE_SECTION})
    socket: bool = Field(False, description="the server on the Unix socket",
                         json_schema_extra={"manual": SERVE_SECTION, "contradicts": "port"})
    force: bool = Field(False, description="even while a command started from the page runs; that command stops too")


class ServeStatusRequest(Model):
    """Every server of this account, or the one named."""

    port: int | None = Field(None, ge=1, le=65535, description="only the server on this TCP port",
                             json_schema_extra={"manual": SERVE_SECTION})
    socket: bool = Field(False, description="only the server on the Unix socket",
                         json_schema_extra={"manual": SERVE_SECTION, "contradicts": "port"})


class BuildRequest(Model):
    """How to build the page."""

    relock: bool = Field(False, description="first solve frontend/package-lock.json again from package.json",
                         json_schema_extra={"manual": CHANGING_SECTION})


class PageTestsRequest(Model):
    """Which of the page's tests to run."""

    tests: list[str] = Field(default_factory=list, description="test files or tests under tests/web, each as pytest "
                             "names it; default: every one",
                             json_schema_extra={**ARGUMENT, "manual": CHANGING_SECTION})
    again: bool = Field(False, description="run every test again on code they already ran on, after the "
                                           "machine or an environment changed",
                        json_schema_extra={"manual": CHANGING_SECTION, "contradicts": "tests"})


# ------------------------------------------------------------------ the operations these requests are for

SERVE_FOREGROUND = Verb("serve.foreground", ServeRequest, on_machine=True, effect="changes", manual="1-install.md")
SERVE_RESTART = Verb("serve.restart", TargetRequest, on_machine=True, effect="changes", manual="1-install.md")
SERVE_START = Verb("serve.start", ServeRequest, on_machine=True, effect="changes", manual="1-install.md")
SERVE_STATUS = Verb("serve.status", ServeStatusRequest, on_machine=True, effect="reads", manual="1-install.md")
SERVE_STOP = Verb("serve.stop", TargetRequest, on_machine=True, effect="changes", manual="1-install.md")
WEB_BUILD = Verb("web.build", BuildRequest, on_machine=True, effect="changes", manual="1-install.md")
WEB_TEST = Verb("web.test", PageTestsRequest, on_machine=True, effect="changes", manual="1-install.md")
