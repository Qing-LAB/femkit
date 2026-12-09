# Contributing

**Role:** guide
**Status:** current
**Authority:** where a contributor starts; the rules are in the documents it
names

femkit is designed contract first: every change starts at the architecture and
the framework, settles its contract, and reaches the code last. Read, in this
order:

1. [`PROJECT_CONTRACT.md`](PROJECT_CONTRACT.md) — which document wins, and
   where each file belongs.
2. [`docs/process/conventions.md`](docs/process/conventions.md) — the order of
   work, design discipline, rules for code, and the checklist a change passes
   before it lands.
3. [`docs/README.md`](docs/README.md) — every document, and how documents are
   written.
4. [`docs/contracts/framework.md`](docs/contracts/framework.md) — the layers,
   and which contract governs the part you are changing.

## Working in the checkout

femkit runs from its checkout and is never installed.
`bash scripts/install-env.sh bootstrap` creates its control environment
([`envs.md`](docs/contracts/envs.md) § 8). The tests run from the repository
root inside that environment — entered as you enter any of yours, with conda
`conda activate femkit` — through the runner:

```bash
python tools/testrun.py run basic                           # the basic tier, over the cores
python tools/testrun.py run tests/basic/test_x.py::test_y   # one file or one test
python tools/testrun.py run tests/basic -- -k words         # pytest's own options after `--`
python tools/testrun.py status --fails                      # what the run supports saying
```

The web tier runs inside the web environment, once that environment has
its developer tools — `femkit env install web --with-dev-tools`
([manual chapter 1](docs/manual/1-install.md)): `femkit web test` starts the
runner there ([`testing.md`](docs/contracts/testing.md) § 4.1).

The suite runs only through the runner: `pytest` started any other way is
refused, and says which runner command does what it was asked. Every run's
log is kept under `.test-progress/`. The discipline of running tests — the
run that fits the moment, results read from the log, one run at a time per
checkout — is [`testing.md`](docs/contracts/testing.md) § 4; what earns a
test is § 3.

## Reporting a problem

Open an issue with the command, its output, and the log it names. Report a
security problem privately, as [`SECURITY.md`](SECURITY.md) says.
