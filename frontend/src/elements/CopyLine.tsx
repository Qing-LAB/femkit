import { Button } from "./Button";
import "./CopyLine.css";

// A line to copy (web.md §§ 7.2, 9.1–9.2), a primitive: the line as code, and its Copy control — its words
// given by its owner, the declaration's (`controls.copy`), or the bundle's where the page draws before
// any declaration it trusts (a page newer than its server).

export function CopyLine({ line, copy, title }: {
  line: string; copy: { label: string; icon?: string | null; help: string }; title?: string;
}) {
  return (
    <span className="copy" title={title}>
      <code className="copy__line">{line}</code>
      <Button bare small icon={copy.icon} aria-label={copy.label} title={copy.help}
              onClick={() => void navigator.clipboard?.writeText(line)} />
    </span>
  );
}
