# ADR 0030: test tooling is opt-in records of the environment the tests run in

**Role:** ADR

**Status:** accepted (2026-11-29), the person's, its shape copied from the
person's earlier tool; built with plan § 4, F

**Authority:** the reasons and the alternatives only;
[`definitions.md`](../contracts/definitions.md) § 4.1,
[`envs.md`](../contracts/envs.md) §§ 1, 4.1, 6, 7 and
[`testing.md`](../contracts/testing.md) § 1 own the rules

## Context

The page's diagrams are checked by hand in a browser; the web tier's tests
reach the server and never the page as a person sees it. Driving the built
page needs a browser and its driver, which nobody needs to use femkit.

The person, 2026-11-29: "can we make this as "[dev]" option such that for
normal user we don't need them?", pointing to their earlier tool's install
options; then, of a first draft that declared a separate group of conda
packages — Firefox, its driver and Selenium — "rewrite it with playwright
like …" — the earlier tool — "conda playwright does not work. you will need to install
playwright into the conda env manually", and "stop reinventing wheels".

The earlier tool's shape, copied whole: a fact about one package lives on
that package, so `opt_in` — the reason a plain install leaves it out — is a
field of each record, a conda package's, a pip package's or a step's, never a
second list; its test tooling lives in the environment its tests run in;
`install <env> --with-dev-tools` takes it; Playwright and pytest-playwright
are pip packages installed by the environment's own pip, and a step puts
chromium inside the prefix, pointing `PLAYWRIGHT_BROWSERS_PATH` there and
writing the activation hook with a literal `$CONDA_PREFIX`; `playwright
install-deps` is never run and nothing needs elevated privilege, a missing
system library being a host prerequisite; doctor's `opt-in:` row says what
is absent and the command, never failing the health check; a test that needs
the tooling skips, naming that command; a rebuild leaves the tooling out and
says which flag puts it back.

## Decision

1. **Opt-in records, on any record kind.** A record of an environment's
   definition — a conda package, a pip package or a step — may carry
   `opt_in`, its reason, as the earlier tool's records do. An opt-in conda
   package is never in the create's solve: it is delivered after the create
   by the manager's own `install`, as the earlier tool delivers its conda
   set, so the saved lock and the install fingerprint stay the plain
   install's. The `web` environment, which the web tier runs in, declares
   `playwright` and `pytest-playwright` as opt-in pip packages and the
   chromium step as an opt-in step. "femkit installs nothing with pip" gains
   the one exception: an opt-in record may be a pip package, installed by
   the environment's own pip inside the prefix.
2. **Taken only when asked.** `env install NAME --with-dev-tools` — and
   `--all --with-dev-tools`, for each environment that declares some — and
   `env bootstrap --with-dev-tools` take them, one request field, as a
   declared task of the environment's table, run only where an opt-in item
   is absent, before the manifest; the install script forwards the flag. A
   plain install never does, and a rebuild without the flag leaves them out,
   its plan naming the flag that puts them back. Asking for them of an
   environment that declares none is refused.
3. **`env bootstrap --with-dev-tools` also installs the web environment** —
   the person's yes, 2026-11-30, asked whether bootstrap should, since
   femkit's web environment, unlike the earlier tool's host environment, is
   no default one.
4. **Inside the prefix, no elevated privilege.** The browser lies in the
   prefix's `share/ms-playwright`, removed with the environment; the
   activation hook keeps Playwright pointed there; what every step inside a
   prefix runs with — its temporary folder, pip's cache, npm's — is
   declared once, for every step, as the earlier tool's one environment for
   a step is.
5. **Said, never required.** Whether each opt-in package is in the prefix
   is read off disk, as the earlier tool's audit reads it — a conda
   package's record in `conda-meta/`, a pip package's `*.dist-info` — and
   never recorded in the manifest; doctor's `opt-in:` row and `env list` say
   which are absent and the command; their absence never makes an
   environment or the machine less than ready.
6. **The web tier runs through the web environment's own activation** —
   the manager's own `run` of the runner, as the earlier tool runs its tests
   — so the hook sets the browser's place and the tests set nothing; the
   runner itself enters no environment.
7. **A browser test skips, naming what to do**: the command where the
   tooling or the browser is absent; the launch's error, a host
   prerequisite, where a browser cannot start for want of the system's
   libraries — the developer tools are for a workstation.

## Departures

- **The step and its hook are data without a shell string**: the earlier
  tool's step is one `bash -c` line writing its own hook; femkit declares
  the step's words and the hook's variables, and its code writes the hook
  where the manager kind says, since femkit keeps no shell string in data.

## Alternatives not chosen

- **A separate group of conda packages** — Firefox, geckodriver and Selenium,
  the first draft: a second list beside the packages, and a wheel the earlier
  tool had already built.
- **Playwright from conda**: it does not work there (the person).
- **An environment of the tooling's own**: the browser tests start the real
  server, so the process running them needs femkit's imports and flask, the
  `web` environment's.
- **`playwright install` left to its default**: it writes the browser into the
  person's home, outside every environment, kept after the environment is
  removed.
- **The opt-in items recorded in the manifest**: a second answer to whether
  they are there, beside the disk that already holds it.

## Consequences

- An environment definition's package entries — conda's and pip's — may be
  records with `opt_in`; `[[steps]]` joins the schema, each its `argv` and
  its `hook`; the manager kinds gain where hooks go; `process.toml` the
  variables every step inside a prefix runs with; the environment table
  gains the `dev-tools` task; § 3.1's facts gain `opt_in_present`.
- doctor gains the `opt-in:` row; `env list` its column.
- `tests/web/test_canvas.py` joins the web tier, run by the manager's own
  `run` of the runner.
