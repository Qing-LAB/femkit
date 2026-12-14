"""`web test`: the page's tests, the web tier, run by femkit's test runner inside the `web`
environment (testing.md § 4.1).

The runner, as `programs.toml` declares it, starts through the one door into that environment
(envs.md § 5), where its state allows its use (§ 2.2), in the checkout's root, which it runs from.
It never enters an environment itself; this puts it inside `web`, so the environment's activation
and the hook the browser step left apply to the tests. Its plan brings the page up to date first, in
a step of its own that holds `web build`'s or `schema docs`' plan (`build.ahead`), run in femkit's own
process before the tier's tripwires stand: the tier runs on the page as its sources give it, with its
generated inputs as the control environment's `schema docs` writes them (web.md § 3). Its result is
what the runner itself says of its log at its end (testing.md § 4, rule 5), said as every step's log's
last lines are: nothing here reads a test's outcome, nor writes a line of the runner's.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import Field

from femkit.core import dirs, text, view
from femkit.core.commandline import declared
from femkit.core.operations import Context, Outcome, Plan, Step, operation, run_steps
from femkit.core.sentence import say
from femkit.definitions import catalogue
from femkit.envs import inside, layout
from femkit.envs.state import observe, usable
from femkit.server import build
from femkit.server.requests import WEB_TEST, PageTestsRequest

RUNNER = "testrun"      # the test runner, by its name in programs.toml (testing.md § 4.1)
TIER = "web"            # the runner's tier for the page's tests


def runner_words(req: PageTestsRequest) -> list[str]:
    """What the runner is asked: `run`, then the web tier — again where asked — or the tests named."""
    return ["run", *(req.tests or [TIER]), *(["--again"] if req.again else [])]


class PageTestsOutcome(Outcome):
    said: list[str] = Field(default_factory=list, description="the runner's last lines: its reading of its log, "
                                                              "or why it did not run")

    @property
    def report(self) -> view.Report:
        blocks = [view.Text(text=line) for line in self.said]
        if self.status != "done":
            blocks.append(view.Text(text=str(say(declared().words.log, path=Path(self.log)))))
        return view.Report(blocks=blocks)


@operation(WEB_TEST, result=PageTestsOutcome, subject=lambda req: ["web-test"])
class WebTest:
    """Run the page's tests, in the web environment. Its browser tests need its developer tools:
    femkit env install web --with-dev-tools."""

    def plan(self, req: PageTestsRequest, ctx: Context) -> Plan:
        environment = catalogue.program_environment(ctx, RUNNER)
        usable(ctx, environment, "web test")
        words = " ".join(runner_words(req))
        held, bringing = build.ahead(ctx)                  # the page first, where it is not up to date
        run = Step(id="run", describe=f"run the page's tests in the {environment} environment: "
                                      f"python tools/testrun.py {words}")
        return Plan(shared=(layout.subject(environment),),   # the environment the tests run in, in use
                    holds=held, steps=(*bringing, run))

    def observe(self, req: PageTestsRequest, ctx: Context) -> dict:
        """The state of the environment the tests run in."""
        environment = catalogue.program_environment(ctx, RUNNER)
        return {environment: observe(ctx, environment)[1].value}

    def apply(self, plan: Plan, ctx: Context, observer) -> PageTestsOutcome:
        req, runner = PageTestsRequest.model_validate(plan.request), inside.program(ctx, RUNNER)
        tests = inside.entered(ctx, catalogue.program_environment(ctx, RUNNER))
        said: list[str] = []
        brought: list[Outcome] = []

        def do(step: Step, where):
            if build.brings(step):   # in femkit's own process, before the tier's tripwires; failed, no test runs
                return build.bring(step, plan, ctx, observer, brought)
            log = where / f"{step.id}.log"
            observer.step_log(log)
            result = tests.run(tests.program(runner, *runner_words(req)), declared=runner,
                               cwd=dirs.checkout(), log=log)
            said.extend(result.stdout.splitlines())   # its log's last lines, as every step's are shown
            return ("done" if result.ok else "failed"), log

        status, where = run_steps(plan, ctx, observer, do)
        if brought and not brought[0].ok():   # the page not brought up to date: that step's log, and what it found
            return PageTestsOutcome(plan=plan, status="failed", log=brought[0].log, issues=brought[0].issues)
        return PageTestsOutcome(plan=plan, status=status, log=str(where), said=said)
