// The keys (web.md §§ 8.1, 9.1, 11): each shortcut the declaration gives bound to the page's command it
// runs, for whatever element is open, or has the keyboard's focus — a tab strip's arrows, a card's
// Enter and Space — an element says what it does on a command, never which key it answers.

import { useEffect, useRef, type KeyboardEvent as ReactKeyboardEvent } from "react";
import type { Page } from "../generated/schemas";
import { useDeclared } from "./declared";

export type Command = Page["shortcuts"][number]["command"];

/** What an element does on each of the page's commands while it has the keyboard's focus: a handler of
 *  its keys, each key the declaration binds to a command it does running that — the key's own default
 *  then prevented — and any other key left alone. */
export function useKeyed(acts: Partial<Record<Command, () => void>>): (e: ReactKeyboardEvent) => void {
  const { page } = useDeclared();
  return (e) => {
    const bound = page.shortcuts.find((s) => s.key === e.key && acts[s.command]);
    if (!bound) return;
    e.preventDefault();
    acts[bound.command]!();
  };
}

/** ``act`` done on ``command`` — each key the declaration binds to it — while ``open``. */
export function useCommand(command: Command, act: () => void, open: boolean): void {
  const { page } = useDeclared();
  const doing = useRef(act);
  doing.current = act;
  useEffect(() => {
    if (!open) return;
    const keys = page.shortcuts.filter((s) => s.command === command).map((s) => s.key);
    const on = (e: KeyboardEvent) => { if (keys.includes(e.key)) doing.current(); };
    document.addEventListener("keydown", on);
    return () => document.removeEventListener("keydown", on);
  }, [command, open, page]);
}
