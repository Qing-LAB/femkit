// The runs going on now (web.md § 2.1, progress): each apply's operation directory as it starts,
// with the steps it runs as its start line names them (web.md § 1) — what the progress panel shows,
// from the events and tail routes. The page keeps them while it is open; nothing is written.

import type { Step } from "../generated/schemas";
import { store } from "./store";

export interface Run { address: string; label: string; steps: Step[] }

const runs = store<Run[]>([]);

/** A run started by an apply: its operation directory, what started it, the steps it runs. */
export function started(run: Run): void {
  runs.set([run, ...runs.get().filter((r) => r.address !== run.address)]);
}

export function useRuns(): Run[] {
  return runs.use();
}
