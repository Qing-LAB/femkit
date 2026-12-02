import { Icon } from "./Icon";
import "./Search.css";

// The one search field (web.md § 9.2), a primitive: its icon, its words — what it searches, its
// placeholder and its name — its help, and what is typed in it. Its frame takes the page's one focus ring.

export function Search({ icon, label, help, value, onChange }: {
  icon?: string | null; label: string; help: string; value: string; onChange: (value: string) => void;
}) {
  return (
    <label className="search" data-focus="frame">
      <Icon name={icon} size="sm" />
      <input type="search" className="search__input" placeholder={label} title={help} aria-label={label} value={value}
             onChange={(e) => onChange(e.target.value)} />
    </label>
  );
}
