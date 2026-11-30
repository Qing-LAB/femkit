# ADR 0031: managing projects — back to the list, rename, the trash, copy, upload into a folder, download as a zip

**Role:** ADR

**Status:** accepted (2026-11-29), the person's; built with plan § 4, F —
the upload among it, in token mode as the page runs today, sign-in and TLS
staying M7's remainder. It widens
[ADR 0015](0015-the-persons-files.md) decisions 1 and 2: a file the person
uploads into a folder they pick is a new file they ask for, replacing one
there only on their confirmation; and a project is moved whole on their
command, its files never edited

**Authority:** the reasons and the alternatives only;
[`projects.md`](../contracts/projects.md) § 7,
[`models.md`](../contracts/models.md) § 11.1,
[`api.md`](../contracts/api.md) §§ 2, 2.3,
[`web.md`](../contracts/web.md) §§ 1, 2.2, 5, 8.1, 8.6, 9.4, 11 and
[`core.md`](../contracts/core.md) § 4 own the rules

## Context

On the page a project, once opened, had no way back to the list of projects;
a project could be made, from a template or a copy, but not renamed, removed,
filled with a file from the person's own computer, or taken away whole. An
upload landed in `<project>/.femkit/uploads/<sha256>`, a local folder no part
reads, to be named later by an operation not yet designed.

The person, 2026-11-29: "there is no way to go back to project list, and/or
manage projects (rename, delete, etc) or upload files to a project - we
somehow need a way to do this"; and, asked, approved a breadcrumb in the
workspace bar —

```
femkit   Projects > square > Parts      [Scheme]
+---------------------------------------------+
| square                                      |
|  (flowchart)                                |
+---------------------------------------------+
```

— chose "Moved to a trash folder" for a removal and "A folder you pick" for
an upload; and added "and of course, zip and download of the project dir".

## Decision

1. **A breadcrumb, `Projects > <project> > <workspace>`**, in the workspace
   bar; its first step returns to the projects list from anywhere, its words
   the page declaration's.
2. **`project rename OLD NEW`**: the project's folder moved in one rename,
   through plan and apply; nothing inside rewritten, since every path inside
   a project is relative and a run's shares are relative links; the new name
   held to the name rule and refused onto a name taken, a library's folder
   or `demos/`; refused while a job of it runs, naming `job cancel`.
3. **`project remove NAME`**: the project's folder moved whole to
   `<projects>/.trash/<name>-<moment>/`, never deleted by femkit; the person
   restores it by moving it back; refused while a job of it runs;
   `project list` never lists `.trash/`.
4. **A demo is neither renamed nor removed** by these: its one command is
   `project demos`.
5. **Copy on the page**: `project new --from <project>` offered from a
   project's card.
6. **`project archive NAME [--to FILE] [--with-runs]`**: the project as one
   zip, changing nothing in it — its own files by default, what `project
   new` copies; its cases, computed values, runs and results with
   `--with-runs`; never `.femkit/` or `.trash/`. Its plan lists what goes in
   and the size; a run still going is left out whole, named, never written
   half. Its outcome is a file: on the command line written where `--to`
   names, on the page a download — streamed, never held whole.
7. **Uploads into a folder the person picks**: `project upload`, an operation
   of the page alone, its request naming the folder, the file, its size and
   its SHA-256, its apply's body the file, streamed; its plan says what it
   writes and whether it replaces a file, which it does only on the person's
   confirmation. `.femkit/uploads/` and the route `PUT /api/upload` are
   withdrawn.

## Alternatives not chosen

- **Deleting a removed project**: a removal the person could not undo; the
  person chose the trash.
- **Uploads into a fixed area, `.femkit/uploads/`**, named later: a file the
  person could not see where they put it, and a second step no part reads;
  the person chose a folder they pick.
- **Upload and download as routes of their own**, beside the operations:
  two ways to do one thing; an operation's request may take a file and its
  outcome may be one, every surface serving that one shape.
- **A project's rename rewriting what refers to it**: nothing inside a
  project names its own folder, so nothing needs rewriting.
- **An archive refused while a job runs**: a read-only archive of the rest
  stays useful; the running run is left out and said so, never half written.

## Consequences

- `projects` gains `project rename`, `project remove`, `project archive` and
  `project upload`; `persist` gains a folder move that never replaces.
- An operation's request may declare a file, and its outcome may be one
  (`api.md` § 2.3); the web adapter serves both through the apply route.
- The page's landing cards carry their actions from the declaration; the
  shell carries the breadcrumb.
- `.femkit/` holds no uploads; `web.upload_max_mb` limits an upload into a
  folder.
