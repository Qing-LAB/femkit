import { Fragment } from "react";
import { Press } from "./Press";
import "./Trail.css";

// A trail of steps (web.md §§ 2.2, 9.2), a primitive — the breadcrumb's: each step that leads somewhere a
// press back there, each other where the page stands, the last the page itself; the separator between
// two. Its words are its owner's.

export interface Step { key: string; label: string; title?: string; go?: () => void }

export function Trail({ label, separator, steps }: { label: string; separator: string; steps: Step[] }) {
  return (
    <nav className="trail" aria-label={label}>
      {steps.map((s, i) => (
        <Fragment key={s.key}>
          {i > 0 && <span className="trail__separator" aria-hidden="true">{separator}</span>}
          {s.go ? <Press look="step" title={s.title} onClick={s.go}>{s.label}</Press>
                : <span className="trail__here" aria-current={i === steps.length - 1 ? "page" : undefined}>{s.label}</span>}
        </Fragment>
      ))}
    </nav>
  );
}
