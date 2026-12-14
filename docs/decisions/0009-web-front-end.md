# ADR 0009: the web front end is a React application, built from its source where it is served

**Role:** ADR

**Status:** accepted (2026-11-22); decision 2 amended 2026-11-23, decision 3
amended 2026-12-14 (below)

**Authority:** the reasons and the alternatives only;
[`web.md`](../contracts/web.md) owns the rules

## Context

A model is a graph: regions refer to shapes, conditions to regions, materials to
domains, observables to quantities the formulation derives
([`models.md`](../contracts/models.md) § 11.2). People read such structure
fastest as nodes and wires, the way node editors for image pipelines present
theirs, and they want to build and change it the same way, with the engine's
limitations marked on it. flask serves femkit's operations as JSON; a fluent
node editor is a program that runs in the browser, and femkit has none.

## Decision

1. **A React application, its graph view built on React Flow** (the xyflow
   project, MIT-licensed), in a top-level `frontend/` folder.
2. **Served and built from one `web` environment**, installed by
   `env install web` where a machine serves the page or a person changes it:
   femkit's own libraries, taken from the control environment's list, flask to
   serve, and Node.js from conda-forge to build. The control environment holds
   neither: it is femkit's command and installer, made first on every machine,
   and a machine that never serves the page carries no web stack. *Amended
   2026-11-23:* first decided as a Node.js of the developer's own and flask in
   the control environment; once the web became a surface of its own, with a
   runtime and a build, both moved into one environment, so the web's needs
   are in one place and installed only where they are used.
3. **The bundle is built where the page is served, and never kept in git.**
   `web build` writes it into `femkit/web/static/`, after `schema docs` has
   written the page's generated inputs. The commands that serve or test the
   page build it first wherever it is missing or older than its sources
   ([`web.md`](../contracts/web.md) § 3). So a server starts with a page
   built from the source it runs. Installing
   femkit still needs no Node.js: the `web` environment holds it, and
   serving needs that environment anyway. *Amended 2026-12-14:* first decided as a bundle shipped
   in the package, kept in git and checked against its sources' hash, so
   that opening the page needed neither Node.js nor the network. The
   person: "we have one model: bootstrap with install script that will have
   all env correct, and our source will build/run everything from there.
   there is no point saving things that will always change and has no
   reason for persistent storage".
4. **Generic, as the command line is**: forms from the JSON schemas, the graph
   from `project graph`, every change through plan and apply.

## Alternatives not chosen

- **Rete.js.** Framework-neutral and extensible, but its current version also
  wants a bundler, so it saves no toolchain, and React Flow is the more
  widely used and better documented of the two.
- **litegraph.js**, the canvas library early node-editor tools for image
  pipelines used. Fast for very large graphs, but a canvas draws its own
  widgets: forms, text selection and keyboard access would be rebuilt by hand,
  where React Flow's nodes are ordinary page elements.
- **No build step** (a small library loaded as plain files, pages written by
  hand). Simpler to set up, but a graph editor of this size is then hand-made
  in every part React Flow already provides — panning, zoom, connection rules,
  selection, minimap — and would look and behave the less polished for it.
- **Server-rendered pages** (flask templates with small scripts). Good for
  forms and tables, not for a live graph editor.
- **A desktop program** (Qt, for example). It would not reach a cluster's
  login node through a browser and an SSH tunnel, and it would duplicate the
  surfaces femkit already generates from the registry.

## Consequences

- femkit gains a JavaScript toolchain, in the `web` environment. It builds
  the page on each machine that serves it: once at the first `serve start`,
  and again whenever the page's sources have changed since.
- A build takes the page's packages from npm's registry, as the lock file
  names them. So a machine that serves the page reaches that registry when
  it builds, as it reached conda's channels to install the `web`
  environment.
- Once built, the page works offline and on a cluster through an SSH
  tunnel, served only locally — on the loopback address, or on a cluster
  login node on a Unix socket (`web.md` § 4) — by the machine that holds
  the calculation folders.
- Nothing about a model's meaning lives in the front end: a new field,
  operation or node kind reaches the page through the schemas and the graph
  document.
