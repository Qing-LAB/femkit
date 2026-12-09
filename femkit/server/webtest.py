"""`web test`: the page's tests, the web tier, run by femkit's test runner inside the `web`
environment (testing.md § 4.1).

The runner, as `programs.toml` declares it, starts through the one door into that environment
(envs.md § 5), where its state allows its use (§ 2.2), in the checkout's root, which it runs from.
It never enters an environment itself; this puts it inside `web`, so the environment's activation
and the hook the browser step left apply to the tests. Its result is what the runner itself says
of its log at its end (testing.md § 4, rule 5): nothing here reads a test's outcome.
"""

from __future__ import annotations

from pydantic import Field

from femkit.core import dirs, text, view
from femkit.core.commandline import declared
from femkit.core.operations import Context, Outcome, Plan, Step, operation, run_steps
from femkit.envs import inside, layout
from femkit.envs.state import observe, usable
from femkit.server.requests import WEB_TEST, PageTestsRequest

RUNNER = "testrun"      # the test runner, by its name in programs.toml (testing.md § 4.1)
TIER = "web"            # the runner's tier for the page's tests
CLOSING = "[testrun] what the log says"   # the runner's last words begin here: its reading of its log


def runner_words(req: PageTestsRequest) -> list[str]:
    """What the runner is asked: `run`, then the web tier — again where asked — or the tests named."""
    return ["run", *(req.tests or [TIER]), *(["--again"] if req.again else [])]


def closing(said: str) -> list[str]:
    """The runner's last words as a run printed them: from its reading of its log on, or, where it
    printed none — it refused before running — all it printed."""
    lines = said.splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith(CLOSING)]
    return lines[starts[-1]:] if starts else lines


class PageTestsOutcome(Outcome):
    said: list[str] = Field(default_factory=list, description="what the runner said at its end: its reading of "
                                                              "its log, or why it did not run")

    @property
    def report(self) -> view.Report:
        blocks = [view.Text(text=line) for line in self.said]
        if self.status != "done":
            blocks.append(view.Text(text=text.said(declared().words.log, path=text.path(self.log))))
        return view.Report(blocks=blocks)


@operation(WEB_TEST, result=PageTestsOutcome, subject=lambda req: ["web-test"])
class WebTest:
    """Run the page's tests, in the web environment. Its browser tests need its developer tools:
    femkit env install web --with-dev-tools."""

    def plan(self, req: PageTestsRequest, ctx: Context) -> Plan:
        runner = inside.program(ctx, RUNNER)
        usable(ctx, runner.environment, "web test")
        words = " ".join(runner_words(req))
        return Plan(shared=(layout.subject(runner.environment),),   # the environment the tests run in, in use
                    steps=(Step(id="run", describe=f"run the page's tests in the {runner.environment} environment: "
                                                   f"python tools/testrun.py {words}"),))

    def observe(self, req: PageTestsRequest, ctx: Context) -> dict:
        """The state of the environment the tests run in."""
        environment = inside.program(ctx, RUNNER).environment
        return {environment: observe(ctx, environment)[1].value}

    def apply(self, plan: Plan, ctx: Context, observer) -> PageTestsOutcome:
        req, runner = PageTestsRequest.model_validate(plan.request), inside.program(ctx, RUNNER)
        tests = inside.entered(ctx, runner.environment)
        said: list[str] = []

        def do(step: Step, where):
            log = where / f"{step.id}.log"
            observer.step_log(log)
            result = tests.run(tests.program(runner, *runner_words(req)), declared=runner,
                               cwd=dirs.checkout(), log=log)
            said.extend(closing(result.stdout))
            return ("done" if result.ok else "failed"), log

        status, where = run_steps(plan, ctx, observer, do)
        return PageTestsOutcome(plan=plan, status=status, log=str(where), said=said)
