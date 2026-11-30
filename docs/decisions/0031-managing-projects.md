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
[`web.md`](../contracts/web.md) §§ 1, 2.2, 5, 8.1, 8.6, 9.4, 11,
[`core.md`](../contracts/core.md) §§ 2, 4, 7,
[`workflow.md`](../contracts/workflow.md) § 5 and
[`jobs.md`](../contracts/jobs.md) §§ 1.1, 5.4 own the rules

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
On 2026-11-30, asked whether a removed project is brought back by femkit
too, they said yes.

## Decision

The shapes are the person's earlier tool's, copied where it already solved
the concern — its download asked first with its size, the archive stored
uncompressed so its length is exact, the links that cannot travel counted,
the `rsync` line for a folder too large, the address that carries a
one-time token, the upload asked again before it replaces a file — and the
departures are below, each with its reason.

1. **A breadcrumb, `Projects > <project> > <workspace>`**, in the workspace
   bar, shown with a project only in a project's workspaces; its first step
   returns to the projects list from anywhere, its third the workspace's
   title as the declaration gives it (the mockup's `Parts`), its words the
   page declaration's.
2. **`project rename NEW`**: the project — named as every project command
   names one, `--project` or the folder it runs in — moved in one rename,
   through plan and apply; nothing inside rewritten, since every path inside
   a project is relative and a run's shares are relative links; a launch
   folder's next steps found from its own place, so its jobs follow it.
3. **`project remove`**: the project moved whole to `.trash/<name>-<moment>/`
   at the projects root, never deleted by femkit.
4. **`project restore --trashed ENTRY [--as NEW]`** — the person's yes,
   2026-11-30 — brings one back, under its name or a new one; `project list
   --trash` lists the trash.
5. **A project folder's actions from one declared table**: `held` while a
   job runs in it — rename, remove and upload refused, archive leaving the
   run out; a demo's own states; otherwise `free`. Its rows' actions reach
   the page on each project's row, built by the server.
6. **Copy on the page**: `project new --from <project>`, one of a project's
   actions.
7. **`project archive --to FILE [--with-runs]`**: a changing operation — its
   plan the contents, the exact size, what is left out, the links that
   cannot travel and the `rsync` line; on the person's yes the zip written,
   stored, into its operation folder under the project's lock held shared;
   the command line copying it to the `--to` it requires, the page
   downloading it through a one-time address. Every file of the project goes
   in but femkit's and a run's folders, which `--with-runs` adds, and
   `.femkit/`; a running run is left out whole, named.
8. **Uploads into a folder the person picks**: `project upload`, the page's
   alone, into any folder the layout declares as the person's; its plan made
   from the file's description, its apply taking the streamed body,
   replacing a file only on the person's confirmation, and a part's own file
   only through `project save`'s impact plan. `.femkit/uploads/` and `PUT
   /api/upload` are withdrawn. Built with F, in token mode as the page runs
   today; sign-in and TLS stay M7's remainder.

## Departures from the earlier tool

- **The archive is written before it is sent.** The earlier tool streams the
  zip as it reads the files and writes none. femkit's archive is one
  operation for both surfaces, planned and applied as any: the command line
  needs a file to copy to `--to`, and an apply that ends with a file the
  outcome names is what both surfaces can take; the zip, stored, costs a
  copy's disk, written in femkit's own operation folder, which the person may
  empty.
- **A download address from the outcome, not from a second call.** The
  earlier tool's page asks `zip_prepare` and then opens the address with its
  token; femkit's plan is its `zip_prepare` and its apply's outcome carries
  the address, so the one plan-and-apply of every changing operation serves
  it.
- **The trash, where the earlier tool deletes after a typed name**: the
  person chose "Moved to a trash folder".

## Alternatives not chosen

- **Deleting a removed project**: a removal the person could not undo; the
  person chose the trash.
- **Uploads into a fixed area, `.femkit/uploads/`**, named later: a file the
  person could not see where they put it, and a second step no part reads;
  the person chose a folder they pick.
- **Upload and download as routes of their own**, beside the operations:
  two ways to do one thing; an operation's request may take an upload and its
  outcome may be a file, every surface serving that one shape.
- **A project's rename rewriting what refers to it**: nothing inside a
  project names its own folder, and a launch folder's maker finds its project
  from its own place.
- **An archive refused while a job runs**: the rest stays useful; the
  running run is left out and said so, never half written.
- **An archive compressed**: a calculation's large files are binary and
  barely compress, and compressing costs minutes per gigabyte; stored, its
  length is exact before it is written, and a cut download reads as failed.

## Consequences

- `projects` gains `project rename`, `project remove`, `project restore`,
  `project archive` and `project upload`, and `project list --trash`; the
  layout declares `.trash`; `femkit/data/states/project.toml` declares a
  project folder's states and actions.
- `persist` gains one move with a parameter, the zip writer and a streaming
  read; `clock` one moment for a name; `projects` one flattened name; the
  jobs domain one containment test and one relocation of job addresses.
- An operation's request may declare an upload, and its outcome may be a
  file (`api.md` § 2.3); the web adapter serves both through the apply route
  and the one-time download address.
- `maker.json` holds each action without its project.
- `.femkit/` holds no uploads; `web.upload_max_mb`, a file's size limit, is
  built with F.
