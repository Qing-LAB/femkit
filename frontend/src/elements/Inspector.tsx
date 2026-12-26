import { lazy, Suspense, useState, type ReactNode } from "react";
import type { Graph, GraphNode, Issue } from "../generated/schemas";
import { carried, carrying, iconOf, kindOf, useDeclared } from "../kernel/declared";
import { Actions } from "./ActionButton";
import { Badge } from "./Badge";
import { Fact } from "./Fact";
import { Icon } from "./Icon";
import { Issues, OpenIssue } from "./Issue";
import { Press } from "./Press";
import { Sentence } from "./Sentence";
import { Tabs } from "./Tabs";
import "./Inspector.css";

// The selected node (web.md §§ 2.2, 9.2): its kind, its name, its state's word with its state's name
// beside it — the name's one place on the page (api.md § 4.4) — and never its address; the person's
// note on it, whole; its next steps; its findings — a part's with its objects'; its facts; a stage's run
// part and the line that opens its folder; its files' text in the text editor, each finding at its
// line — an object's its part's, the node its `part` names — its own file with the help of every key
// it may hold, a script with the names under `defs` it can read, its file's own keys; its ports, each
// by its label and names — a stage's by what its file type is called — a stage's outputs with the
// lines that open them; and what it is made from, each by what a person calls it, leading there.
// Every word is the node's or the declaration's.

// The text editor and its library, read when a node's text is first shown, not with the page.
const TextEditor = lazy(() => import("./TextEditor").then((m) => ({ default: m.TextEditor })));

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="inspector__section">
      <h4 className="inspector__heading">{title}</h4>
      {children}
    </section>
  );
}

export function Inspector({ node, graph, lead }: { node: GraphNode; graph: Graph; lead?: (address: string) => void }) {
  const { page } = useDeclared();
  const says = page.says;
  const part = node.part ? graph.nodes.find((n) => n.address === node.part) : undefined;
  const owner = part ?? node;
  const files = owner.files.filter((f) => f.text !== null);
  const issues = node.part ? node.issues : graph.nodes.filter((n) => n.address === node.address || n.part === node.address)
    .flatMap((n) => n.issues);
  const [file, setFile] = useState<string | undefined>(undefined);
  const [line, setLine] = useState<number | null>(null);
  const shown = files.find((f) => f.address === file) ?? files[0];
  const open = (issue: Issue) => {          // a finding opened here: its file shown, at its line
    const at = files.find((f) => f.path === issue.file);
    if (at) { setFile(at.address); setLine(issue.line); }
  };
  return (
    <div className="inspector" data-shows={node.shows ?? undefined}>
      <header className="inspector__head">
        <span className="inspector__icon"><Icon name={iconOf(page, node)} size="lg" /></span>
        <div className="inspector__words">
          <span className="inspector__kind">{kindOf(page, node)}</span>
          <h3 className="inspector__label">{node.label}</h3>
        </div>
        {node.shows && <Badge toned>{node.shows}</Badge>}
        {node.state && <span className="inspector__state">{node.state}</span>}
      </header>
      {node.note && <Section title={page.controls.note.label}><p className="inspector__note">{node.note}</p></Section>}
      {node.actions.length > 0 && <Section title={says.actions}><Actions actions={node.actions} /></Section>}
      {issues.length > 0 && (
        <Section title={says.issues}><OpenIssue.Provider value={open}><Issues issues={issues} /></OpenIssue.Provider></Section>
      )}
      {node.facts.length > 0 && (
        <Section title={says.facts}>
          <dl className="inspector__facts">{node.facts.map((f) => <Fact key={f.label} fact={f} />)}</dl>
        </Section>
      )}
      {(node.run.length > 0 || node.opens) && (
        <Section title={says.run}>
          {node.run.length > 0 && <dl className="inspector__facts">{node.run.map((f) => <Fact key={f.label} fact={f} />)}</dl>}
          {node.opens && <Actions actions={[node.opens]} />}
        </Section>
      )}
      {shown && (
        <Section title={says.files}>
          {files.length > 1 && (
            <Tabs quiet label={says.files} chosen={shown.address} choose={setFile}
                  tabs={files.map((f) => ({ key: f.address, label: f.path.split("/").pop() ?? f.path, title: f.path }))} />
          )}
          <Suspense fallback={<p className="inspector__loading">{says.loading}</p>}>
            <TextEditor key={shown.address} file={shown} keys={shown.address === owner.address ? owner.keys : shown.keys}
                        issues={issues} line={line} />
          </Suspense>
        </Section>
      )}
      {node.ports.length > 0 && (
        <Section title={says.ports}>
          <ul className="inspector__ports">
            {node.ports.map((p) => (
              <li key={`${p.side}:${p.name}`} className={`inspector__port inspector__port--${p.side}`}>
                <span className="inspector__port-name">
                  {p.label || p.accepts.map((t) => {
                    const k = carried(page, t, graph.forms);
                    return k ? carrying(page, k, graph.forms).says : t;
                  })
                    .join(says.either)}
                </span>
                {p.names.length > 0 && <span className="inspector__port-names">{p.names.join(says.and)}</span>}
                {p.file && <code className="inspector__port-file">{p.file}</code>}
                {p.actions.length > 0 && <Actions actions={p.actions} />}
              </li>
            ))}
          </ul>
        </Section>
      )}
      {node.record.length > 0 && (
        <Section title={says["made-from"]}>
          <ul className="inspector__made">
            {node.record.map((m) => (
              <li key={m.address}>
                {lead ? <Press look="link" onClick={() => lead(m.address)}><Sentence text={m.label} /></Press>
                      : <Sentence text={m.label} />}
              </li>
            ))}
          </ul>
        </Section>
      )}
    </div>
  );
}
