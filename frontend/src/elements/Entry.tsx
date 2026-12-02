import type { ButtonHTMLAttributes, ReactNode } from "react";
import type { Tone } from "./Button";
import "./Entry.css";

// One entry of a list to press (web.md § 9.2), a primitive: what it holds, side by side; the one
// chosen marked (`current`); and, where it says what pressing it leads to, a mark in the tone of a
// press that does it (`mark`, its tone and its words) — the tone the one rule gives (`kernel/action`).

export function Entry({ current, mark, children, ...rest }: {
  current?: boolean; mark?: { tone: Tone; says: string }; children: ReactNode;
} & ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button type="button" className="entry" aria-current={current || undefined} {...rest}>
      {children}
      {mark && <span className={`entry__mark entry__mark--${mark.tone}`} role="img" aria-label={mark.says} title={mark.says} />}
    </button>
  );
}
