import { contextsOf } from "../kernel/choices";
import { useDeclared } from "../kernel/declared";
import { go, usePage, WORKSPACE } from "../kernel/state";
import { Trail, type Step } from "../elements/Trail";

// The breadcrumb (web.md §§ 2.2, 9.4; ADR 0031): `Projects > <project> > <workspace>` at the head of the
// workspace bar, its words, the context it shows and the workspace it leads back to the declaration's
// (`breadcrumb`). Its first step returns to the projects list from anywhere — that workspace, its
// context's choice cleared, and with it what depends on it; its second, the choice of that context,
// shown only in a workspace that takes it, leads to that workspace; its third is the word the
// declaration gives the workspace in view (`titles`), else its title, where it is not that list. Every
// step moves the page through its one state.

/** The way back to the projects list (the breadcrumb's first step): the mark beside it leads there too. */
export function useBack(): () => void {
  const { page } = useDeclared();
  const crumb = page.breadcrumb;
  return () => go({ [WORKSPACE]: crumb.workspace, [crumb.context]: "" }, page.context);
}

export function Breadcrumb() {
  const { page, operations } = useDeclared();
  const state = usePage();
  const back = useBack();
  const crumb = page.breadcrumb;
  const home = page.workspaces.find((w) => w.key === crumb.workspace);
  const workspace = page.workspaces.find((w) => w.key === state[WORKSPACE]) ?? page.workspaces[0];
  if (!home) return null;                                       // the declaration's load holds it there
  const shown = workspace.document ? operations.get(workspace.document) : undefined;
  const takes = contextsOf(workspace.context, shown?.request as never, page.context).some((c) => c.key === crumb.context);
  const chosen = takes ? state[crumb.context] : undefined;
  const listing = workspace.key === home.key && !chosen;         // the projects list itself
  const steps: Step[] = [{ key: "first", label: crumb.first, title: crumb.help, go: listing ? undefined : back }];
  if (chosen) {
    steps.push({ key: "chosen", label: chosen, title: home.tagline,
                 go: workspace.key === home.key ? undefined : () => go({ [WORKSPACE]: home.key }, page.context) });
  }
  if (!listing) steps.push({ key: "here", label: crumb.titles[workspace.key] ?? workspace.title });
  return <Trail label={crumb.first} separator={crumb.separator} steps={steps} />;
}
