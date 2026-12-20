"""The projects domain's request models: every input its operations take, apart from the code
that runs them, so a next step can name one without importing that code (web.md § 7.2)."""

from __future__ import annotations

from pydantic import Field

from femkit.core.actions import Verb
from femkit.core.commandline import ARGUMENT
from femkit.core.operations import UPLOAD, Upload
from femkit.core.schema import SHA256, Model, matching


# Where the manual explains this module's fields: a chapter's file and section (core.md § 2, `manual`).
NAMES_SECTION = "2-start-a-project.md#names"
PROJECT_SECTION = "1-install.md#every-day"     # where the manual explains naming a project, or the one you are in
TEMPLATES_SECTION = "2-start-a-project.md#the-templates"
DEMOS_SECTION = "2-start-a-project.md#femkits-demos"
TRASH_SECTION = "2-start-a-project.md#rename-remove-restore"
ARCHIVE_SECTION = "2-start-a-project.md#a-project-as-one-zip"
UPLOAD_SECTION = "2-start-a-project.md#a-file-from-the-web-page"


class ProjectListRequest(Model):
    """The projects under the root — or, with `--trash`, the trash's entries (projects.md § 7)."""

    trash: bool = Field(default=False, description="list the trash's entries instead of the projects",
                        json_schema_extra={"doc": "projects.md § 7", "manual": TRASH_SECTION})


class ProjectRequest(Model):
    """Which project (projects.md § 1): by its path from the projects root, or the one the
    command runs in — the one request every command on a project takes, declared here, with the
    door that finds it."""

    project: str | None = Field(default=None, description="the project, by its path under the projects root; "
                                                          "default: the project you are in",
                                json_schema_extra={"context": "project", "manual": PROJECT_SECTION})


class NewRequest(Model):
    """A new project under the projects root: a copy of one of femkit's templates, or of one of
    your projects (projects.md § 7)."""

    name: str = Field(description="the new project's name: its path under the projects root",
                      json_schema_extra={**ARGUMENT, "manual": NAMES_SECTION})
    source: str | None = Field(default=None, title="template or project",
                               description="what to copy: a template, by its name, or one of your projects, by its path",
                               json_schema_extra={"cli": "--from", "choices": "templates", "manual": TEMPLATES_SECTION})


class DemosRequest(Model):
    """femkit's demos placed in the projects root, or replaced (projects.md § 7)."""

    names: list[str] = Field(default_factory=list, title="demo",
                             description="the demos to place or replace, by name; default: each missing demo, and each "
                                         "out-of-date one you have not changed",
                             json_schema_extra={**ARGUMENT, "choices": "templates", "manual": DEMOS_SECTION})


class RenameRequest(ProjectRequest):
    """A project moved to a new name under the projects root (projects.md § 7)."""

    new: str = Field(description="its new name: its path under the projects root",
                     json_schema_extra={**ARGUMENT, "manual": NAMES_SECTION})


class RestoreRequest(Model):
    """One entry of the trash moved back under the projects root (projects.md § 7)."""

    trashed: str = Field(description="the trash entry, as `project list --trash` shows it",
                         json_schema_extra={"manual": TRASH_SECTION})
    name: str | None = Field(default=None, title="the name it comes back under",
                             description="the name it comes back under; default: the name it had",
                             json_schema_extra={"cli": "--as", "manual": TRASH_SECTION})


class ArchiveRequest(ProjectRequest):
    """A project as one zip, stored, made as it is read: into the command line's `--to`, or the
    page's download (projects.md § 7)."""

    with_runs: bool = Field(default=False, description="also take what femkit and the runs wrote: cases, computed "
                                                       "values, runs and results",
                            json_schema_extra={"manual": ARCHIVE_SECTION})


class UploadRequest(ProjectRequest):
    """One file sent from the page into a folder of the project (projects.md § 7)."""

    folder: str = Field(description="the project's folder it goes into, by its path; `.` for the "
                                    "project's top folder",
                        json_schema_extra={"manual": UPLOAD_SECTION})
    file: Upload = Field(description="the file to send: its name, size and SHA-256",
                         json_schema_extra={UPLOAD: True, "doc": "api.md § 2.3", "manual": UPLOAD_SECTION})


# ------------------------------------------------------------------ the operations these requests are for

PROJECT_LIST = Verb("project.list", ProjectListRequest, on_machine=False, effect="reads", manual="2-start-a-project.md")
class SaveRequest(ProjectRequest):
    """A file of the project saved exactly as the person typed it in the page's text editor
    (projects.md § 7): the request is the text they typed, so the page alone offers it (api.md § 2)."""

    address: str = Field(description="the file to save: a part, `physics:heat`, or a file of a "
                                     "part's folder, `component:bowtie@geometry.py`",
                         json_schema_extra={**ARGUMENT, "doc": "projects.md § 5"})
    text: str = Field(description="the file's new text, saved exactly as typed")
    sha256: str = matching(SHA256, description="the file's SHA-256 when the page opened it; a file changed "
                                               "since is not saved over",
                           json_schema_extra={"doc": "projects.md § 7"})


# `project check`, implemented by the models domain beside `project graph` (models.md § 11.1), is
# declared here, beside the request it takes, so `project new` and `material import` name it.
PROJECT_CHECK = Verb("project.check", ProjectRequest, on_machine=False, effect="reads", manual="4-check-it.md")
# `project save`, implemented by the workflow — the lowest layer that reads every comparison of a
# change's impact (projects.md § 7; workflow.md § 10) — is declared here, beside its request, so the
# door gives each file it reads the action that saves it (web.md § 7.6, `NodeFile.save`).
PROJECT_SAVE = Verb("project.save", SaveRequest, on_machine=False, effect="changes", manual="4-check-it.md")
PROJECT_NEW = Verb("project.new", NewRequest, on_machine=False, effect="changes", manual="2-start-a-project.md")
PROJECT_DEMOS = Verb("project.demos", DemosRequest, on_machine=False, effect="changes", manual="2-start-a-project.md")
PROJECT_RENAME = Verb("project.rename", RenameRequest, on_machine=False, effect="changes",
                      manual="2-start-a-project.md")
PROJECT_REMOVE = Verb("project.remove", ProjectRequest, on_machine=False, effect="removes",
                      manual="2-start-a-project.md")
PROJECT_RESTORE = Verb("project.restore", RestoreRequest, on_machine=False, effect="changes",
                       manual="2-start-a-project.md")
PROJECT_ARCHIVE = Verb("project.archive", ArchiveRequest, on_machine=False, effect="changes",
                       manual="2-start-a-project.md")
PROJECT_UPLOAD = Verb("project.upload", UploadRequest, on_machine=False, effect="changes",
                      manual="2-start-a-project.md")
