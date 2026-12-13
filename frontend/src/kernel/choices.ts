// A context's choices (web.md § 8.1): the read-only operation the declaration names, run for the
// context chosen so far, its rows read by the keys the declaration gives — the value each row holds,
// what a person reads, and the words it says beside it (`tag`), as a job its state's; or, for a context
// `within` another, the list the row chosen there holds under `rows`, so its choices follow that
// choice — the engines that can solve the study chosen. A row whose key the declaration names
// (`opens`) holds false opens nothing — a demo not placed yet: it is offered by no chooser, and its
// card offers its row's actions alone.
//
// A context whose choices the workspace's own document lists — Runs' job, one of `study flow`'s boxes,
// chosen by its address (web.md §§ 2.4, 8.1) — is found by the declaration alone (`ownContext`): the
// workspace draws the box chosen (`chosenOf`) by the graph element's cut (`oneBox`), its next step is
// that box's own (`nextIn`), and a card of another box pressed chooses that box (`choiceOf`).

import type {
  Box, CardTag, ContextPart, Graph, Next, Workspace,
} from "../generated/schemas";
import { sentence, useDeclared } from "./declared";
import { useDocument } from "./document";
import type { PageState } from "./state";

export interface Choice { value: string; label: string; row: Record<string, unknown>; opens: boolean }

/** A row as the page reads it: its keys, or none where it is no record. */
function rowOf(held: unknown): Record<string, unknown> {
  return (typeof held === "object" && held !== null ? held : {}) as Record<string, unknown>;
}

/** The value a row holds as a choice of ``part``: the key the declaration gives, or the row itself. */
export function valueOf(held: unknown, part: ContextPart): string {
  return String(part.value_key ? rowOf(held)[part.value_key] : held);
}

/** The words ``tag`` says of ``row`` (web.md §§ 8.1, 8.6): its template, `{value}` the word the row
 *  holds under its key, each other placeholder another key of the row; none where the row holds no
 *  word under its key, or under a key its template names. */
export function tagged(tag: CardTag | null | undefined, row: Record<string, unknown>): string | undefined {
  const word = tag ? row[tag.key] : undefined;
  if (!tag || typeof word !== "string") return undefined;
  const words = Object.fromEntries(Object.entries(row).filter(([, v]) => typeof v === "string")) as Record<string, string>;
  return sentence([tag.says], { ...words, value: word });
}

/** Each item of ``listed`` as a choice of ``part``: its value, and its words by the keys it declares —
 *  its name, then what its tag says, joined by the declaration's word between two values. */
function choicesOf(listed: unknown, part: ContextPart, between: string): Choice[] {
  return (Array.isArray(listed) ? listed : []).map((held) => {
    const row = rowOf(held);
    const value = valueOf(held, part);
    const named = part.label_key ? String(row[part.label_key]) : value;
    const said = tagged(part.tag, row);
    return { value, label: said === undefined ? named : [named, said].join(between), row,
             opens: part.opens ? row[part.opens] === true : true };
  });
}

export function useChoices(part: ContextPart, state: PageState): Choice[] | null {
  const { page, operations } = useDeclared();
  const source = part.within ? page.context.find((c) => c.key === part.within) : part;   // whose operation lists them
  const read = useDocument(source?.choices ? operations.get(source.choices) : undefined, state, source?.depends);
  if (read.kind !== "ok" || !source) return null;
  // the options' field in the result, by the dotted path the declaration gives
  const listed = source.rows.split(".").reduce<unknown>((held, key) =>
    (typeof held === "object" && held !== null ? (held as Record<string, unknown>)[key] : undefined), read.value.result);
  const between = page.says.between;
  if (source === part) return choicesOf(listed, part, between);
  const chosen = choicesOf(listed, source, between).find((c) => c.value === state[source.key]);
  return choicesOf(chosen?.row[part.rows], part, between);
}

/** The contexts a workspace shows a chooser for (web.md § 8.1): those it needs, and those its
 *  document's request takes — by each field's `context` annotation — in the declaration's order. */
export function contextsOf(needs: string[], request: { properties?: Record<string, { context?: string }> } | undefined,
                           context: ContextPart[]): ContextPart[] {
  const taken = new Set<string>([...needs, ...Object.values(request?.properties ?? {}).flatMap((p) => (p.context ? [p.context] : []))]);
  return context.filter((c) => taken.has(c.key));
}

/** Of ``parts``, the context whose choices the workspace's own document lists, by the declaration
 *  alone — its `choices` that document, as the declaration is checked at load (web.md § 8.1): Runs'
 *  job, one of `study flow`'s boxes; none for a workspace with no such context. */
export function ownContext(workspace: Workspace, parts: ContextPart[]): ContextPart | undefined {
  return workspace.document ? parts.find((p) => p.choices === workspace.document) : undefined;
}

/** Of ``rows``, the one chosen of ``part``: the row whose value is the page state's; none while none
 *  is chosen. */
export function chosenOf<T>(rows: T[], part: ContextPart, state: PageState): T | undefined {
  return rows.find((r) => valueOf(r, part) === state[part.key]);
}

/** The choice of ``part`` a card pressed at ``address`` makes, in a drawing of the box ``box`` of
 *  ``graph`` (web.md § 2.4: "Pressing it chooses that job"): the box of ``graph`` that holds it, where
 *  the box drawn does not; none where it lies in the box drawn, in no box, or no box is drawn. */
export function choiceOf(graph: Graph, box: Box | undefined, part: ContextPart, address: string): string | undefined {
  if (!box || box.members.includes(address)) return undefined;
  const holder = graph.boxes.find((b) => b.members.includes(address));
  return holder ? valueOf(holder, part) : undefined;
}

/** The next step of a drawing of one box (web.md §§ 2.2, 7.6): the box's own actions — its job's next
 *  steps, as the server gives them, the line it ends with among them once every stage finished — under
 *  the document's heading; the document's own where no box is drawn, or the box offers none. */
export function nextIn(next: Next | undefined, box: Box | undefined): Next | undefined {
  if (!next || !box || box.actions.length === 0) return next;
  return { ...next, actions: box.actions };
}
