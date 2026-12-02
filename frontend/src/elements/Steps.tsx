import type { ReactNode } from "react";
import { beneath } from "../kernel/steps";
import "./Steps.css";

// Steps under their headings (web.md § 9.2; api.md § 3), the one way the page shows a list of steps —
// a plan's and a run's alike: each heading said once, above the steps after it that share it, the
// steps numbered on across headings. The caller gives its list's look and each step's line.

export function Steps<T>({ steps, under, list, item }: {
  steps: T[];
  under: (step: T) => string | null | undefined;
  list: string;
  item: (step: T) => ReactNode;
}) {
  return (
    <>
      {beneath(steps, under).map((group) => (
        <section key={group.first} className="steps">
          {group.under && <p className="steps__under">{group.under}</p>}
          <ol className={list} start={group.first}>{group.steps.map((s) => item(s))}</ol>
        </section>
      ))}
    </>
  );
}
