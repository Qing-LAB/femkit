import { Icon } from "./Icon";
import "./Switch.css";

// One of a few choices, each an icon (web.md § 9.2), a primitive: one radio group in a pill, the chosen
// one raised; its words and each choice's its owner's.

export interface Option { key: string; icon: string; label: string }

export function Switch({ label, help, options, chosen, choose }: {
  label: string; help: string; options: Option[]; chosen: string; choose: (key: string) => void;
}) {
  return (
    <div className="switch" role="radiogroup" aria-label={label} title={help}>
      {options.map((o) => (
        <button key={o.key} type="button" role="radio" aria-checked={chosen === o.key} aria-label={o.label} title={o.label}
                className="switch__choice" onClick={() => choose(o.key)}>
          <Icon name={o.icon} size="sm" />
        </button>
      ))}
    </div>
  );
}
