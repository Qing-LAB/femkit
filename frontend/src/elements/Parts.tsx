import type { Graph as GraphPart, GraphNode } from "../generated/schemas";
import { lookOf, useDeclared } from "../kernel/declared";
import { Badge } from "./Badge";
import { Entry } from "./Entry";
import { Sentence } from "./Sentence";
import { Count, reading, scene, Swatch, worstOf } from "./Graph";
import "./Parts.css";

// The master list (web.md § 2.2): the project's parts beside the canvas, read from the canvas's own
// graph — the part kind the declaration lists (`canvas.listed`) at its head, then every node the
// canvas draws as a card, by its section in the layout's order, under Definitions each definition and
// each material — each in its category's shape and colour with its kind's icon, with its state, or its value, and its
// findings counted: its own and those of the objects its card shows as rows. A press selects the
// node and brings its card into view; the list changes nothing.

export function Parts({ graph, selected, find }: {
  graph: GraphPart; selected?: string; find: (address: string) => void;
}) {
  const { page } = useDeclared();
  const s = scene(graph, reading(page));
  const entry = (n: GraphNode) => {
    const issues = [n, ...(s.objects.get(n.address) ?? [])].flatMap((x) => x.issues);
    return (
      <li key={n.address}>
        <Entry data-shows={n.shows ?? undefined} current={n.address === selected} title={n.address}
               onClick={() => find(n.address)}>
          <Swatch look={lookOf(page, n)} />
          <span className="parts__name">{n.label}</span>
          {n.state ? <Badge toned={!!n.shows}>{n.state}</Badge>
                   : n.facts.map((f) => <span key={f.label} className="parts__value" title={f.label}><Sentence text={f.value} /></span>)}
          {issues.length > 0 && <Count count={issues.length} severity={worstOf(page.severities, issues)} />}
        </Entry>
      </li>
    );
  };
  const sections = Object.keys(page.sections).map((name) => ({ name, cards: s.cards.filter((c) => c.section === name) }))
    .filter((g) => g.cards.length > 0);
  return (
    <nav className="parts" aria-label={s.listed?.label}>
      {s.listed && <ul className="parts__list parts__list--head">{entry(s.listed)}</ul>}
      {sections.map((g) => (
        <section key={g.name} className="parts__section" aria-label={g.name}>
          <h3 className="parts__heading">{g.name}</h3>
          <ul className="parts__list">{g.cards.map(entry)}</ul>
        </section>
      ))}
    </nav>
  );
}
