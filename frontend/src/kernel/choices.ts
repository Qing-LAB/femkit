// A context's choices (web.md § 8.1): the read-only operation the declaration names, run for the
// context chosen so far, its rows read by the keys the declaration gives — the value each row holds
// and what a person reads; or, for a context `within` another, the list the row chosen there holds
// under `rows`, so its choices follow that choice — the engines that can solve the study chosen. A row
// whose key the declaration names (`opens`) holds false opens nothing — a demo not placed yet: it is
// offered by no chooser, and its card offers its row's actions alone.

import type { ContextPart } from "../generated/schemas";
import { useDeclared } from "./declared";
import { useDocument } from "./document";
import type { PageState } from "./state";

export interface Choice { value: string; label: string; row: Record<string, unknown>; opens: boolean }

/** Each item of ``listed`` as a choice of ``part``: its value and its words by the keys it declares. */
function choicesOf(listed: unknown, part: ContextPart): Choice[] {
  return (Array.isArray(listed) ? listed : []).map((held) => {
    const row = (typeof held === "object" && held !== null ? held : {}) as Record<string, unknown>;
    const value = String(part.value_key ? row[part.value_key] : held);
    return { value, label: part.label_key ? String(row[part.label_key]) : value, row,
             opens: part.opens ? row[part.opens] === true : true };
  });
}

export function useChoices(part: ContextPart, state: PageState): Choice[] | null {
  const { page, operations } = useDeclared();
  const source = part.within ? page.context.find((c) => c.key === part.within) : part;   // whose operation lists them
  const read = useDocument(source?.choices ? operations.get(source.choices) : undefined, state, source?.depends);
  if (read.kind !== "ok" || !source) return null;
  const listed = (read.value.result as Record<string, unknown>)[source.rows];
  if (source === part) return choicesOf(listed, part);
  const chosen = choicesOf(listed, source).find((c) => c.value === state[source.key]);
  return choicesOf(chosen?.row[part.rows], part);
}

/** The contexts a workspace shows a chooser for (web.md § 8.1): those it needs, and those its
 *  document's request takes — by each field's `context` annotation — in the declaration's order. */
export function contextsOf(needs: string[], request: { properties?: Record<string, { context?: string }> } | undefined,
                           context: ContextPart[]): ContextPart[] {
  const taken = new Set<string>([...needs, ...Object.values(request?.properties ?? {}).flatMap((p) => (p.context ? [p.context] : []))]);
  return context.filter((c) => taken.has(c.key));
}
