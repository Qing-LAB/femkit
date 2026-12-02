// The actions open in dialogs (web.md § 9.1): each held here, apart from the press that opened it, so
// its outcome — its report and next steps — stays until the person closes it, though the change it made
// redraws, or removes, the press. Drawn once, by the shell — in a dialog, or docked beside the
// workspaces, so a plan's marks are seen on every diagram while it is shown (a save's impact, § 2.4).

import type { Act, Given } from "./action";
import { store } from "./store";

/** An action open: the values its holder gave it, whether it is docked, and what its holder is told
 *  of how it ended. */
export interface Opened {
  id: number;
  act: Act;
  values?: Given;
  docked?: boolean;
  done?: (ok: boolean) => void;
}

const opened = store<Opened[]>([]);
let next = 1;

/** Open ``act`` in a dialog of its own, or docked. */
export function open(act: Act, how: Omit<Opened, "id" | "act"> = {}): void {
  opened.set([...opened.get(), { id: next++, act, ...how }]);
}

/** The dialog ``id`` closed by the person. */
export function close(id: number): void {
  opened.set(opened.get().filter((o) => o.id !== id));
}

export function useOpened(): Opened[] {
  return opened.use();
}
