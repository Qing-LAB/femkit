// The keys (web.md §§ 8.1, 9.1, 11): each shortcut the declaration gives bound to the page's command it
// runs, for whatever element is open — an element says what it does on a command while it is open,
// never which key it answers.

import { useEffect, useRef } from "react";
import type { Page } from "../generated/schemas";
import { useDeclared } from "./declared";

export type Command = Page["shortcuts"][number]["command"];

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
