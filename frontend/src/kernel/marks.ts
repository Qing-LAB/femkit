// What a plan shown marks on the diagrams (web.md § 2.4: a save's impact "marked on both
// diagrams"): the addresses its findings are about, and the findings themselves, for as long as the
// plan is shown — whichever workspace is in view.

import type { Issue } from "../generated/schemas";
import { store } from "./store";

export interface Marks { by: number; addresses: ReadonlySet<string>; issues: Issue[] }

const NONE: Marks = { by: 0, addresses: new Set(), issues: [] };
const marks = store(NONE);
let next = 1;

/** Mark what ``issues`` are about; what it gives back clears them again, and nothing a later mark set. */
export function mark(issues: Issue[]): () => void {
  const by = next++;
  marks.set({ by, addresses: new Set(issues.map((i) => i.subject)), issues });
  return () => {
    if (marks.get().by === by) marks.set(NONE);
  };
}

export function useMarks(): Marks {
  return marks.use();
}
