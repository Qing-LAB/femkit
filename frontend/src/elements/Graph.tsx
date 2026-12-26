import {
  createContext, useContext, useEffect, useMemo, useRef, useState, type CSSProperties, type KeyboardEvent,
  type MouseEvent, type Ref,
} from "react";
import {
  Background, BackgroundVariant, BaseEdge, Handle, MiniMap, Position, ReactFlow, ReactFlowProvider,
  getBezierPath, useNodesInitialized, useNodesState, useReactFlow, useUpdateNodeInternals, type Edge, type EdgeProps, type Node,
  type NodeProps, type Viewport, type XYPosition,
} from "@xyflow/react";
import ELK, { type ElkNode } from "elkjs/lib/elk-api.js";
import worker from "elkjs/lib/elk-worker.min.js?url";
import "@xyflow/react/dist/style.css";
import type * as schemas from "../generated/schemas";
import {
  carried, carrying, iconOf, kindOf, lookOf, said, sectionLook, sentence, useControl, useDeclared, type Look,
} from "../kernel/declared";
import { useCommand, useKeyed } from "../kernel/keys";
import { measure } from "../kernel/tokens";
import { Badge } from "./Badge";
import { attach, type Ends, type Placed } from "./attach";
import { Button } from "./Button";
import { Fact } from "./Fact";
import { Icon } from "./Icon";
import { Sentence } from "./Sentence";
import "./Graph.css";

// The canvas (web.md §§ 2.2, 2.4, 9.2): every diagram drawn from its `Graph` as free-standing cards —
// one for each part, or each stage, and a small one for each object of a type the declaration draws on
// its own (`canvas.cards`, the definitions) — and no frame, band or box round any, nor a card inside
// another. The node the graph names as its head (`heads`, the project's master list) is no
// card, nor is any wire to or from it: the side column lists it (`Parts`), and the canvas's banner,
// fixed at its top-left while it pans and zooms, shows it — its name, its note, its facts, and how
// many cards each section holds — a fit leaving its room, folded to its name. Every wire runs as the
// data says, from what is named to what names it — a study into the observables part that reads it.
// A card takes its section's colour and shape — a part's own, a stage's the one its kind is made from —
// and its kind's icon, its state's word in its badge, its facts, and the person's note under its name,
// one line, whole on hover — every word its node's, the page adding none (web.md § 7.6); a grouping
// folder the graph gives is a tag on the cards it holds, a job none. The person may
// put down copies of a card — the same node, its file one, kept in the page alone — and each wire
// attaches to one card at each end (`attach`): a card carries more than one of its node's wires only
// when its node has fewer cards than wires ("multiple connection is only needed when we have a short of
// one side", the person, 2026-11-29), and among the assignments that hold to that, the one whose wires
// are shortest in all, chosen again as cards move; every card of a node lights together, each saying it
// is one of so many. Where its family's card has rows (`ports`), every named slot shows as a row: a
// part's ports, each by its label and names, then its objects, each by its label and its facts' values.
// Where it has none — a stage's, whose ports have no words — every wire of a side meets at one
// connector of the card's, its title's, drawn where a wire reaches it, the card holding its words
// alone. Each slot is a dot in the colour of what it carries, on the edge that faces the cards its
// wires come from or go to — the side most of them stand on, read again as cards move; where none is
// either side, inputs on the left and outputs on the right. A port whose names are no node of the
// graph — its types no kind of node the declaration knows, and nothing a wire carries — is no slot, as
// nothing ever reaches it: each name it holds is a chip on the card's kind line. A card folds to its
// title, its wires reaching it there. The wires joining the same two slots are one smooth curve,
// coloured by what they carry — plain where they carry several kinds, as one between two stages may —
// an input's triangle its direction, a click saying each.
// Where a card first stands is ELK's proposal (`elkjs`): the graph's columns in its sections' order,
// places alone. The person drags any card anywhere and the wires follow; a refresh, or coming back to
// the diagram while the page is open, keeps where it stands, ELK proposing only for cards the graph
// adds; Reset layout returns to ELK's proposal. Clicking a wire, selecting a card or a row, or
// reaching a card by the keyboard lights it, its wires and their ends, and dims the rest; the wires
// clicked are said in the declaration's sentences. The pointer passing over lights nothing (the
// person, 2026-11-27: highlight only what is clicked, as a card is). The canvas changes nothing: it selects.

/** What the canvas is given beside its graph: the node selected, those related to it, and how a
 *  node is selected — the view's, from the page state — and, where the view shows the graph as a
 *  document it reads again, that document's request and the box it draws: where the person's
 *  arrangement of this drawing is kept (web.md § 2.2). */
export interface Selecting {
  selected?: string;
  marked?: Set<string>;
  select?: (address?: string) => void;
  place?: string;
  sought?: Sought;
}

/** A node the person asked to find — from the list beside the canvas — and the how-many-th ask it is,
 *  so asking for the same node again brings its card into view again. */
export interface Sought { address: string; n: number }

const elk = new ELK({ workerUrl: worker });     // ELK in a worker of its own, a file the bundle ships
const IN = "in", OUT = "out";
const OF = "|";                                 // an object's slot: its address, then its side and port
const FACES = "#";                              // a slot of a card: the card, then the slot's handle

type Side = typeof IN | typeof OUT;
type Size = { width: number; height: number };
type Tone = "lit" | "dim" | undefined;

/** What the canvas reads of the project layout, as the declaration gives it: the kinds of a node inside
 *  a part each drawn as a small card of its own (web.md § 8.1). */
type Reading = { cards: string[] };

/** The canvas's reading of the declaration ``page``. */
export function reading(page: schemas.Page): Reading {
  return { cards: page.canvas.cards };
}

/** The cards of a graph — its parts and stages, but the node heading it (`heads`), and each object of a
 *  type drawn on its own — and the objects each part shows as its rows, in the graph's order; the card
 *  an address is drawn on, none for what is listed and not drawn; the node heading it itself. */
export interface Scene {
  cards: schemas.GraphNode[];
  objects: Map<string, schemas.GraphNode[]>;
  byAddress: Map<string, schemas.GraphNode>;
  cardOf: (address: string) => string | undefined;
  listed?: schemas.GraphNode;
}

export function scene(graph: schemas.Graph, reading: Reading): Scene {
  const byAddress = new Map(graph.nodes.map((n) => [n.address, n]));
  const alone = (n: schemas.GraphNode) => !!n.part && reading.cards.includes(n.kind);   // inside a part, drawn on its own
  const listed = (n: schemas.GraphNode) => n.address === graph.heads;
  const objects = new Map<string, schemas.GraphNode[]>();
  for (const n of graph.nodes) if (n.part && !alone(n)) objects.set(n.part, [...(objects.get(n.part) ?? []), n]);
  const cards = graph.nodes.filter((n) => (!n.part || alone(n)) && !listed(n));
  const drawn = new Set(cards.map((c) => c.address));
  const cardOf = (address: string) => {
    const n = byAddress.get(address), card = n && (alone(n) ? n.address : n.part ?? n.address);
    return card !== undefined && drawn.has(card) ? card : undefined;
  };
  return { cards, objects, byAddress, cardOf, listed: graph.nodes.find(listed) };
}

/** A curve as the canvas draws it: the cards it runs between, the slot of each it plugs into — the
 *  port it names, on its card or its object's row; the object's row itself; else the card's title,
 *  where the card is folded or its family's card meets every wire of a side at one connector — every
 *  wire of the graph joining those two slots, keyed by the first, and the key of what they carry, its
 *  colour: none where they carry several kinds (web.md § 2.2). */
interface Line {
  key: string;
  wires: schemas.Wire[];
  source: string;
  target: string;
  sourceHandle: string;
  targetHandle: string;
  carries?: string;
}

function lines(s: Scene, wires: schemas.Wire[], whole: (card: string) => boolean,
               carriedBy: (type: string) => string | undefined): Line[] {
  // A slot as drawn: a port the node declares on that side, or the card's title, or its object's row.
  const slot = (address: string, card: string, side: Side, port: string | null): string => {
    if (whole(card)) return side;
    const has = !!port && !!s.byAddress.get(address)?.ports.some((p) => p.name === port && p.side === side);
    if (address === card) return has ? `${side}:${port}` : side;
    return has ? `${address}${OF}${side}:${port}` : `${address}${OF}${side}`;
  };
  const joined = new Map<string, Line>();
  for (const w of wires) {
    const source = s.cardOf(w.source), target = s.cardOf(w.target);
    if (source === undefined || target === undefined || source === target) continue;
    const sourceHandle = slot(w.source, source, OUT, w.source_port), targetHandle = slot(w.target, target, IN, w.target_port);
    const ends = [source, sourceHandle, target, targetHandle].join("\n"), carries = carriedBy(w.type), was = joined.get(ends);
    if (was) {
      was.wires.push(w);
      if (was.carries !== carries) was.carries = undefined;
      continue;
    }
    const key = [w.source, w.source_port ?? "", w.target, w.target_port ?? "", w.address ?? ""].join(">");
    joined.set(ends, { key, wires: [w], source, target, sourceHandle, targetHandle, carries });
  }
  return [...joined.values()];
}

/** ELK's proposal of where each card first stands: a layered arrangement read left to right by the wires
 *  that run forward in the graph's reading order — what is named before what names it — so the cards a
 *  wire joins stand near each other and the whole fits in few columns; the cards' measured sizes,
 *  places alone. A section is told by its look, not its own column. */
function proposal(s: Scene, drawn: Line[], sizes: Map<string, Size>): ElkNode {
  const order = new Map(s.cards.map((c, i) => [c.address, i]));
  const forward = [...new Set(drawn.filter((l) => order.get(l.source)! < order.get(l.target)!)
    .map((l) => `${l.source}\n${l.target}`))].map((p) => p.split("\n"));
  return {
    id: "",
    layoutOptions: {
      "elk.algorithm": "layered",
      "elk.direction": "RIGHT",
      "elk.spacing.nodeNode": String(measure("layout-graph-node-gap")),
      "elk.layered.spacing.nodeNodeBetweenLayers": String(measure("layout-graph-layer-gap")),
      "elk.layered.crossingMinimization.forceNodeModelOrder": "true",
      "elk.separateConnectedComponents": "false",
      "elk.padding": `[top=${measure("layout-graph-pad")},left=${measure("layout-graph-pad")}]`,
      // The columns stand from the top, in the graph's order, so the first view holds content.
      "elk.layered.nodePlacement.strategy": "INTERACTIVE",
    },
    children: s.cards.map((c) => ({ id: c.address, ...sizes.get(c.address) })),
    edges: forward.map(([a, b], i) => ({ id: `e${i}`, sources: [a], targets: [b] })),
  };
}

interface WireData extends Record<string, unknown> {
  carries?: string;
}

/** A wire: a smooth curve from slot to slot, in the colour of what it carries; the input's own
 *  triangle, inside its card, says which way it runs. */
function WireEdge({ sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, data, id }: EdgeProps<Edge<WireData>>) {
  const [path] = getBezierPath({ sourceX, sourceY, sourcePosition, targetX, targetY, targetPosition });
  return (
    <g data-wire={data?.carries}>
      <BaseEdge id={id} path={path} />
    </g>
  );
}

/** A slot as a row shows it: its handle, its side, what it carries, and whether it is lit. */
interface Slot { id: string; side: Side; carries?: string; lit: boolean }

/** One slot of a card, as a row: a port of the card's own, by its label and its names; or a slot of an
 *  object inside it — a port of the object's, or the object itself where a wire reaches it whole — named
 *  by the object, with its facts' values. Its words, its dot on its edge, the findings of the object it
 *  belongs to, and the object a press selects. */
interface Row {
  key: string;
  slots: Slot[];
  label?: string;
  words?: string;
  facts?: schemas.Fact[];
  title?: string;
  object?: schemas.GraphNode;
  count: number;
  severity?: string;
  selected: boolean;
  marked: boolean;
  lit: boolean;
}

interface CardData extends Record<string, unknown> {
  node: schemas.GraphNode;
  small: boolean;              // an object drawn on its own: its name, its value, its one slot
  look: Look;                  // its section's colour and shape, and its kind's icon
  copy: boolean;               // a copy the person put on the canvas, not the first card of its node
  copies: string;              // what each of its node's cards says when there are several; else nothing
  chips: string[];             // what its ports name that is no node
  count: number;
  severity?: string;
  tags: { label: string; tag: number }[];
  ends: Slot[];                // the title's own slots: the card named, or giving, whole
  rows: Row[];
  alone: boolean;              // its words alone, no rows: every wire of a side meets at its title's slot
  folded: boolean;
  selected: boolean;
  marked: boolean;
  tone: Tone;
  fold: (address: string) => void;
  duplicate: (id: string) => void;
  remove: (id: string) => void;
  select?: (address?: string) => void;
  focus: (address?: string) => void;
}

/** The worst severity among findings, in the order the declaration lists the severities. */
export function worstOf(severities: object, issues: { severity: string }[]): string | undefined {
  const order = Object.keys(severities);
  return issues.map((i) => i.severity).sort((a, b) => order.indexOf(a) - order.indexOf(b))[0];
}

/** How many findings, in the colour of the worst. */
export function Count({ count, severity }: { count: number; severity?: string }) {
  return <span className="graph__count" data-severity={severity}>{count}</span>;
}

/** A look in little — its section's shape and colour, and an icon — as the legend, the banner's counts
 *  and the list beside the canvas show it: a node's, or a section's own. */
export function Swatch({ look }: { look: Look }) {
  return (
    <span className="graph__swatch" data-shape={look.shape} data-section={look.section}><Icon name={look.icon} size="xs" /></span>
  );
}

/** The edge each slot of each card faces, by the card's id and the slot's — `card#slot` — for the slots
 *  whose wires' other ends stand more on one side than the other; any other slot keeps its own side. */
const Facing = createContext(new Map<string, Position>());
const own = (slot: Slot) => (slot.side === IN ? Position.Left : Position.Right);

/** The dots of one row, or of a title, each on the edge it faces: where several stand on one edge, each
 *  after the first a step further in, so none hides another. */
function SlotDots({ slots, at }: { slots: Slot[]; at: (slot: Slot) => Position }) {
  const count = new Map<Position, number>();
  return slots.map((slot) => {
    const edge = at(slot), step = count.get(edge) ?? 0;
    count.set(edge, step + 1);
    return <Handle key={slot.id} id={slot.id} type={slot.side === IN ? "target" : "source"} isConnectable={false}
                   position={edge} data-wire={slot.carries}
                   style={step ? { "--graph-slot-step": step } as CSSProperties : undefined}
                   className={["graph__slot", slot.lit && "graph__slot--lit"].filter(Boolean).join(" ")} />;
  });
}

/** The person's note on a node (web.md § 2.2): one line after the declaration's pencil, cut short where
 *  it outruns its card, the whole on hover. */
function NoteLine({ note }: { note: string }) {
  const mark = useControl("note"), labelled = useDeclared().page.says.labelled;
  return (
    <p className="graph__note" title={note} aria-label={said(labelled, { label: mark.label, value: note })}>
      <Icon name={mark.icon} size="xs" /><span className="graph__note-text">{note}</span>
    </p>
  );
}

/** The project's banner (web.md § 2.2): the node the graph names as its head — the master list's head — as a
 *  quiet panel at the canvas's top-left, over the canvas and still while it pans and zooms: its icon and
 *  name, its note, its facts, and how many cards each section holds, each by its section's swatch; folded,
 *  its name alone. */
function ListedBanner({ s, folded, fold, at }: { s: Scene; folded: boolean; fold: () => void; at: Ref<HTMLElement> }) {
  const { page } = useDeclared();
  const n = s.listed!;
  const toggle = useControl(folded ? "banner-open" : "banner-fold");
  const counted = Object.keys(page.sections).map((name) => ({ name, count: s.cards.filter((c) => c.section === name).length }))
    .filter((x) => x.count > 0);
  return (
    <section ref={at} className={`graph__banner ${folded ? "graph__banner--folded" : ""}`} aria-label={n.label}
             data-section={n.section ?? undefined}>
      <header className="graph__banner-head">
        <span className="graph__icon"><Icon name={iconOf(page, n)} size="sm" /></span>
        <h3 className="graph__banner-name">{n.label}</h3>
        <Button bare small icon={toggle.icon} aria-label={toggle.label} title={toggle.help} aria-expanded={!folded}
                onClick={fold} />
      </header>
      {!folded && (
        <>
          {n.note && <NoteLine note={n.note} />}
          {n.facts.length > 0 && <dl className="graph__banner-facts">{n.facts.map((f) => <Fact key={f.label} fact={f} />)}</dl>}
          <ul className="graph__banner-counts">
            {counted.map((x) => (
              <li key={x.name} className="graph__banner-count" title={x.name}>
                <Swatch look={sectionLook(page, x.name)} /><span className="graph__banner-number">{x.count}</span>{x.name}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

function CardRow({ row, at, select }: { row: Row; at: (slot: Slot) => Position; select?: (address?: string) => void }) {
  // A row whose every dot stands on the right edge reads from there.
  const right = row.slots.length > 0 && row.slots.every((s) => at(s) === Position.Right);
  const classes = ["graph__row", right && "graph__row--right", row.object && "graph__row--object",
                   row.selected && "graph__row--selected", row.marked && "graph__row--marked",
                   row.lit && "graph__row--lit"].filter(Boolean).join(" ");
  const press = row.object ? (e: MouseEvent) => { e.stopPropagation(); select?.(row.object!.address); } : undefined;
  return (
    <li className={classes} title={row.title} onClick={press}>
      <SlotDots slots={row.slots} at={at} />
      {row.object && <span className="graph__object">{row.object.label}</span>}
      {row.label && <span className="graph__object">{row.label}</span>}
      {row.words && <span className="graph__words">{row.words}</span>}
      {row.facts?.map((f) => <span key={f.label} className="graph__words" title={f.label}><Sentence text={f.value} /></span>)}
      {row.count > 0 && <Count count={row.count} severity={row.severity} />}
    </li>
  );
}

function Card({ id, data }: NodeProps<Node<CardData>>) {
  const { node, small, look, copy, copies, chips, count, severity, tags, ends, rows, alone, folded, selected, marked,
          tone, fold, duplicate, remove, select, focus } = data;
  const { page } = useDeclared();
  const words = useControl(folded ? "open" : "fold"), twin = useControl("duplicate"), drop = useControl("remove-copy");
  const named = (control: { label: string }) => said(page.says.labelled, { label: control.label, value: node.label });
  // Each slot on the edge it faces; when one turns, React Flow measures the card's slots again, so its
  // wires reach them where they now stand.
  const facing = useContext(Facing), update = useUpdateNodeInternals();
  const at = (slot: Slot) => facing.get(`${id}${FACES}${slot.id}`) ?? own(slot);
  const turned = [...ends, ...rows.flatMap((r) => r.slots)].map(at).join(" ");
  useEffect(() => update(id), [id, turned]);
  const keyed = useKeyed({ select: () => select?.(node.address) });   // the keys the declaration binds to it
  const key = (e: KeyboardEvent) => { if (e.target === e.currentTarget) keyed(e); };
  const classes = ["graph__card", small && "graph__card--small", alone && "graph__card--alone",
                   selected && "graph__card--selected", marked && "graph__card--marked",
                   tone && `graph__card--${tone}`].filter(Boolean).join(" ");
  const press = (act: (id: string) => void) => (e: MouseEvent) => { e.stopPropagation(); act(id); };
  return (
    <div className={classes} data-section={look.section} data-shape={look.shape}
         data-shows={node.shows ?? undefined} role="button" tabIndex={0} aria-pressed={selected} aria-expanded={!folded}
         onKeyDown={key} onBlur={() => focus(undefined)}
         onFocus={(e) => { if (e.target === e.currentTarget && e.currentTarget.matches(":focus-visible")) focus(node.address); }}>
      <header className="graph__title">
        <SlotDots slots={ends} at={at} />
        <div className="graph__name-line">
          <span className="graph__icon"><Icon name={look.icon} size="sm" /></span>
          <span className="graph__name" title={node.label}>{node.label}</span>
          {count > 0 && <Count count={count} severity={severity} />}
          <span className="graph__controls nodrag">
            <Button bare small icon={twin.icon} aria-label={named(twin)} title={twin.help}
                    onClick={press(duplicate)} />
            {copy && <Button bare small icon={drop.icon} aria-label={named(drop)} title={drop.help}
                             onClick={press(remove)} />}
            {rows.length > 0 && (
              <Button bare small icon={words.icon} aria-label={named(words)} title={words.help}
                      onClick={(e) => { e.stopPropagation(); fold(node.address); }} />
            )}
          </span>
        </div>
        {node.note && <NoteLine note={node.note} />}
        {small ? (
          <div className="graph__kind-line">
            {node.facts.map((f) => <span key={f.label} className="graph__value" title={f.label}><Sentence text={f.value} /></span>)}
            {copies && <span className="graph__copies">{copies}</span>}
          </div>
        ) : (
          <div className="graph__kind-line">
            <span className="graph__kind">{kindOf(page, node)}</span>
            {node.shows && <Badge toned>{node.shows}</Badge>}
            {chips.map((c) => <span key={c} className="graph__chip">{c}</span>)}
            {tags.map((t) => <span key={t.label} className="graph__tag" data-tag={t.tag}>{t.label}</span>)}
            {copies && <span className="graph__copies">{copies}</span>}
          </div>
        )}
        {!small && node.facts.length > 0 && (
          <dl className="graph__facts">
            {node.facts.map((f) => (
              <div key={f.label} className="graph__fact"><dt>{f.label}</dt><dd><Sentence text={f.value} /></dd></div>
            ))}
          </dl>
        )}
      </header>
      {!folded && rows.length > 0 && (
        <ul className="graph__rows">{rows.map((r) => <CardRow key={r.key} row={r} at={at} select={select} />)}</ul>
      )}
    </div>
  );
}

const TYPES = { card: Card };
const EDGES = { wire: WireEdge };

/** Why the canvas is laid out: its first graph, the person's reset, or the same graph read again. */
type Why = "first" | "reset" | "refresh";
type Laid = "measure" | "laying" | "placed";

/** Where the person left a diagram — the cards folded, the copies they put down, where each card stood,
 *  the view, the banner folded or not — kept while the page is open, by the document's request the view
 *  names (`place`), so coming back to it is the same graph read again; held in memory alone, never on the server or in a
 *  file. */
interface Left {
  folded: Set<string>; copies: Map<string, string[]>; held: Map<string, XYPosition>; viewport: Viewport; banner: boolean;
}
const COPY = "~";               // a copy's card: its node's address, then its number
const left = new Map<string, Left>();

/** Each text a model holds — a list said as its items, ``and`` between two — for a sentence's placeholders. */
function texts(model: object, and: string): Record<string, string | undefined> {
  return Object.fromEntries(Object.entries(model).map(([k, v]) => [k,
    typeof v === "string" ? v : Array.isArray(v) && v.length && v.every((x) => typeof x === "string") ? v.join(and) : undefined]));
}

function Canvas({ graph, selected, marked, select, place, sought }: { graph: schemas.Graph } & Selecting) {
  const { page } = useDeclared();
  const flow = useReactFlow();
  const controls = { fit: useControl("fit"), in: useControl("zoom-in"), out: useControl("zoom-out"),
                     reset: useControl("reset-layout"), twin: useControl("duplicate"), drop: useControl("remove-copy"),
                     legend: useControl("legend") };
  const [legend, setLegend] = useState(false);          // the legend, opened from the toolbar, over no card at first
  const [back] = useState(() => (place === undefined ? undefined : left.get(place)));   // where the person left it
  const [folded, setFolded] = useState<Set<string>>(back?.folded ?? new Set());
  const [bannered, setBannered] = useState(back?.banner ?? false);   // the banner folded to its name
  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [laid, setLaid] = useState<Laid>("measure");
  const [epoch, setEpoch] = useState(0);                 // each reset asks ELK for its proposal afresh
  const [picked, setPicked] = useState<string[]>([]);    // the wires clicked, by their keys: all under the click
  const [focused, setFocused] = useState<string>();     // the card the keyboard is on
  const [copies, setCopies] = useState<Map<string, string[]>>(back?.copies ?? new Map());   // each node's copies
  const [menu, setMenu] = useState<{ id: string; at: XYPosition; x: number; y: number }>();   // a card's own menu
  // A card being dragged is React Flow's until it is dropped: no card is redrawn meanwhile, or the drag
  // would lose its way; what changed is drawn once it is dropped, and the card dropped stands on top.
  const dragging = useRef(false);
  const [dropped, setDropped] = useState(0);
  const raised = useRef(new Map<string, number>()), top = useRef(0);
  const initialized = useNodesInitialized();
  const run = useRef(0);     // each layout's number: one a newer graph began meanwhile is dropped
  const why = useRef<Why>(back ? "refresh" : "first");
  const last = useRef<{ epoch: number; graph?: schemas.Graph }>({ epoch: 0 });
  const held = useRef(back?.held ?? new Map<string, XYPosition>());   // where each card stands now
  const area = useRef<HTMLDivElement>(null);
  const tip = useRef<HTMLDivElement>(null);
  const banner = useRef<HTMLElement>(null);
  const restored = useRef(false);
  const fitting = useRef(false);                         // a fit waits on the placed cards' measures
  const [least, setLeast] = useState<number | undefined>(undefined);

  // The whole diagram in view, with the theme's padding — never drawn larger than it is, never so small
  // that its smallest words fall under the readable size: past that, it is drawn at that size, its
  // start in view, and the person pans.
  const fit = () => {
    const box = area.current?.getBoundingClientRect();
    const all = flow.getNodes();
    if (!box || !all.length) return;
    const drawn = flow.getNodesBounds(all.map((n) => n.id));
    if (!drawn.width || !drawn.height) return;
    const pad = measure("layout-graph-pad"), readable = measure("size-readable") / measure("type-size-2xs");
    // The banner at the top-left keeps its room: the whole stands below it, so it covers no card.
    const above = banner.current ? banner.current.offsetTop + banner.current.offsetHeight : 0, high = box.height - above;
    const whole = Math.min((box.width - 2 * pad) / drawn.width, (high - 2 * pad) / drawn.height, 1);
    const zoom = Math.max(whole, readable);
    const x = zoom * drawn.width + 2 * pad <= box.width ? (box.width - zoom * drawn.width) / 2 : pad;
    const y = above + (zoom * drawn.height + 2 * pad <= high ? (high - zoom * drawn.height) / 2 : pad);
    setLeast(Math.min(whole, zoom));
    void flow.setViewport({ x: x - zoom * drawn.x, y: y - zoom * drawn.y, zoom });
  };
  // On leaving, where the person left it: what is drawn, once placed.
  const now = useRef({ folded, nodes, laid, copies, bannered });
  now.current = { folded, nodes, laid, copies, bannered };
  useEffect(() => () => {
    const { folded: closed, nodes: drawn, laid: placed, copies: copied, bannered: shut } = now.current;
    if (placed !== "placed" || place === undefined) return;
    left.set(place, { folded: closed, copies: copied, held: new Map(drawn.map((n) => [n.id, n.position])),
                      viewport: flow.getViewport(), banner: shut });
  }, []);

  const s = useMemo(() => scene(graph, reading(page)), [graph, page]);
  const forms = graph.forms;
  const carriedBy = (type: string) => carried(page, type, forms);
  // A node whose family's card has no rows: every wire of a side meets at one connector (web.md § 2.2).
  const sided = (n?: schemas.GraphNode) => !!n && page.families[n.family as keyof schemas.Page["families"]]?.ports === "sides";
  const drawn = useMemo(() => lines(s, graph.wires, (c) => folded.has(c) || sided(s.byAddress.get(c)), carriedBy),
                        [s, graph, folded, page]);
  // Each node's cards: its first, and each copy the person put down — the same node, its file one.
  const instances = (address: string) => [address, ...(copies.get(address) ?? [])];
  const addressOf = (id: string) => (s.byAddress.has(id) ? id : id.slice(0, id.lastIndexOf(COPY)));
  // A copy of a card, where the person asks — by its menu, where they pressed; else beside the card —
  // numbered by the first number none of its node's copies holds, read from the copies themselves, so a
  // canvas drawn again with its copies kept never gives one number twice.
  const duplicate = (id: string, at?: XYPosition) => {
    const address = addressOf(id), from = flow.getNode(id)?.position ?? { x: 0, y: 0 }, gap = measure("layout-graph-node-gap");
    const taken = new Set(now.current.copies.get(address) ?? []);
    let n = 1;
    while (taken.has(`${address}${COPY}${n}`)) n += 1;
    const made = `${address}${COPY}${n}`;
    held.current.set(made, at ?? { x: from.x + gap, y: from.y + gap });
    raised.current.set(made, (top.current += 1));
    setCopies((c) => new Map(c).set(address, [...(c.get(address) ?? []), made]));
    setMenu(undefined);
  };
  const remove = (id: string) => {
    const address = addressOf(id);
    held.current.delete(id);
    setCopies((c) => {
      const left = (c.get(address) ?? []).filter((x) => x !== id), n = new Map(c);
      if (left.length) n.set(address, left); else n.delete(address);
      return n;
    });
    setMenu(undefined);
  };
  const fold = (address: string) => setFolded((f) => {
    const n = new Set(f);
    if (n.has(address)) n.delete(address); else n.add(address);
    return n;
  });

  // The wires clicked, every one under the click — where curves cross or leave one slot together.
  const pickedLines = useMemo(() => drawn.filter((l) => picked.includes(l.key)), [picked, drawn]);

  // What is lit: the wires clicked and their ends; else the card the keyboard is on, or the
  // card or row selected, with what is related to it, its wires and their other ends. The rest is
  // dimmed while anything is lit.
  const lit = useMemo(() => {
    const wires = new Set<string>(), cards = new Set<string>(), slots = new Set<string>();
    const light = (l: Line) => {
      wires.add(l.key);
      cards.add(l.source).add(l.target);
      slots.add(`${l.source}${FACES}${l.sourceHandle}`).add(`${l.target}${FACES}${l.targetHandle}`);
    };
    if (pickedLines.length) {
      pickedLines.forEach(light);
      return { on: true, wires, cards, slots };
    }
    const at = focused ?? selected, card = at === undefined ? undefined : s.cardOf(at);
    if (at === undefined || card === undefined) return { on: false, wires, cards, slots };
    cards.add(card);
    marked?.forEach((m) => { const c = s.cardOf(m); if (c !== undefined) cards.add(c); });
    for (const l of drawn) {
      if (at === card ? l.source === at || l.target === at : l.wires.some((w) => w.source === at || w.target === at)) light(l);
    }
    return { on: true, wires, cards, slots };
  }, [pickedLines, focused, selected, marked, drawn, s]);

  const worst = (issues: { severity: string }[]) => worstOf(page.severities, issues);

  // The slots each card's wires use, with what they carry — none where curves of several kinds meet: a
  // whole one is drawn where a wire uses it.
  const used = useMemo(() => {
    const out = new Map<string, Map<string, string | undefined>>();
    const use = (card: string, handle: string, carries?: string) => {
      const m = out.get(card) ?? new Map<string, string | undefined>();
      m.set(handle, m.has(handle) && m.get(handle) !== carries ? undefined : carries);
      out.set(card, m);
    };
    for (const l of drawn) { use(l.source, l.sourceHandle, l.carries); use(l.target, l.targetHandle, l.carries); }
    return out;
  }, [drawn]);

  // A wire in words: the first of the declaration's sentences it fills — its source the node named or
  // giving, its target the part that names, or the node that takes; a file it carries by the words its
  // file type is declared with (web.md § 8.1), a form a translator of the project's gives by the words
  // the graph's `forms` hold (web.md § 7.6), a part kind or an object type by its own name.
  const label = (address: string) => s.byAddress.get(address)?.label ?? address;
  const say = (w: schemas.Wire) => sentence(page.sentences.wire, {
    ...texts(w, page.says.and), source: label(w.source), target: label(s.cardOf(w.target) ?? w.target),
    type: page.file_types[w.type] ?? forms[w.type] ?? w.type,
  });

  // A port whose names are no node of the graph: none of its types is a kind of node the declaration knows,
  // nor anything a wire carries; no wire ever reaches it.
  const nodeless = (p: schemas.GraphPort) => p.accepts.length > 0 && p.accepts.every((type) =>
    !Object.values(page.kinds).some((kinds) => type in kinds) && carried(page, type, forms) === undefined);

  const card = (n: schemas.GraphNode, id = n.address): Node<CardData> => {
    const mine = used.get(n.address) ?? new Map<string, string | undefined>();
    const slot = (id: string, side: Side, carries?: string): Slot =>
      ({ id, side, carries: mine.has(id) ? mine.get(id) : carries, lit: lit.slots.has(`${n.address}${FACES}${id}`) });
    const whole = (id: string, side: Side) => (mine.has(id) ? [slot(id, side)] : []);
    // Its slots: its own ports; then each object of a part's that has one — a port of its own, or a wire
    // reaching it whole — named by the object, the object's findings counted there. An object with no
    // slot is read in the inspector, its findings counted on the card's title. A port's slot stands on
    // its own side.
    const portSlots = (p: schemas.GraphPort, id: (side: Side) => string): Slot[] =>
      [slot(id(p.side as Side), p.side as Side, carried(page, p.accepts[0] ?? "", forms))];
    // A port of the card's own: its label, and the names its field holds where they say more than it.
    const named = (p: schemas.GraphPort) => p.names.filter((x) => x !== p.label).join(page.says.and) || undefined;
    // Its own ports: rows, each with its words; or, where its family's card has none, no slot of their
    // own: every wire of a side meets at its title's (web.md § 2.2).
    const alone = sided(n), reached = alone ? [] : n.ports.filter((p) => !nodeless(p));
    const rows: Row[] = reached.map((p) => {
      const slots = portSlots(p, (side) => `${side}:${p.name}`);
      return { key: `${p.side}:${p.name}`, slots, label: p.label || undefined, words: named(p), title: p.label || undefined,
               count: 0, selected: false, marked: false, lit: slots.some((x) => x.lit) };
    });
    const unslotted: schemas.GraphNode[] = [];
    for (const o of s.objects.get(n.address) ?? []) {
      const ends = [...whole(`${o.address}${OF}${IN}`, IN), ...whole(`${o.address}${OF}${OUT}`, OUT)];
      const ports = o.ports.filter((p) => !nodeless(p)).map((p) => ({ p, id: `${o.address}${OF}${p.side}:${p.name}`,
                                          slots: portSlots(p, (side) => `${o.address}${OF}${side}:${p.name}`) }));
      if (!ends.length && !ports.length) { unslotted.push(o); continue; }
      // An object's row: named by the object — its group — and saying what stands on it, its facts.
      const row = (key: string, slots: Slot[], first: boolean): Row => ({
        key, slots, object: o, facts: first ? o.facts : undefined, title: o.label,
        count: first ? o.issues.length : 0, severity: first ? worst(o.issues) : undefined,
        selected: o.address === selected, marked: !!marked?.has(o.address),
        lit: slots.some((x) => x.lit) || o.address === (focused ?? selected),
      });
      if (!ports.length) rows.push(row(o.address, ends, true));
      ports.forEach(({ id, slots }, i) => rows.push(row(id, [...(i ? [] : ends), ...slots], i === 0)));
    }
    const closed = folded.has(n.address);
    const titled = [n, ...(closed ? s.objects.get(n.address) ?? [] : unslotted)].flatMap((x) => x.issues);
    const tag = (address: string) => graph.boxes.findIndex((b) => b.address === address) % page.tags.length;
    const many = instances(n.address).length;
    return {
      id, type: "card", position: held.current.get(id) ?? { x: 0, y: 0 }, selectable: false, draggable: true,
      zIndex: raised.current.get(id),
      data: {
        node: n, small: !!n.part, look: lookOf(page, n), copy: id !== n.address,
        copies: many > 1 ? said(page.says.copies, { count: many }) : "",
        chips: [...new Set([n, ...(s.objects.get(n.address) ?? [])].flatMap((x) => x.ports).filter(nodeless).flatMap((p) => p.names))],
        duplicate, remove, count: titled.length, severity: worst(titled),
        tags: graph.boxes.filter((b) => b.members.includes(n.address)).map((b) => ({ label: b.label, tag: tag(b.address) })),
        ends: [...whole(IN, IN), ...whole(OUT, OUT)], rows, alone, folded: closed,
        selected: n.address === selected, marked: [n.address, ...(s.objects.get(n.address) ?? []).map((o) => o.address)]
          .some((a) => marked?.has(a)),
        tone: lit.on ? (lit.cards.has(n.address) ? "lit" : "dim") : undefined, fold, select, focus: setFocused,
      },
    };
  };

  // A new graph: read again with no card added, every card stays where it stands, its words updated in
  // place, and ELK proposes nothing; else each card is drawn unseen, so ELK is given its size.
  useEffect(() => {
    const before = last.current;
    const reason: Why = before.graph === undefined ? why.current : epoch !== before.epoch ? "reset" : "refresh";
    last.current = { graph, epoch };
    if (laid === "placed") held.current = new Map(nodes.map((n) => [n.id, n.position]));
    if (reason === "refresh" && laid === "placed" && s.cards.every((c) => held.current.has(c.address))) {
      setNodes(everyCard());
      return;
    }
    if (reason === "reset") {
      held.current.clear();
      setCopies(new Map());
    }
    why.current = reason;
    run.current += 1;
    setLaid("measure");
    setNodes(s.cards.map((c) => ({ ...card(c), className: "graph__unplaced" })));
  }, [s, epoch]);

  // Every card of every node in the graph — a node's first, then its copies — each where it stands.
  function everyCard(): Node[] {
    return s.cards.flatMap((c) => instances(c.address).filter((id) => held.current.has(id))
      .map((id) => ({ ...card(c, id), position: held.current.get(id)! })));
  }

  // Place, once every card is measured: a card already standing stays where it stands; ELK proposes
  // where each other one first stands.
  useEffect(() => {
    if (laid !== "measure" || !initialized) return;
    const sizes = new Map(nodes.map((n) => [n.id, { width: n.measured?.width ?? 0, height: n.measured?.height ?? 0 }]));
    if (sizes.size !== s.cards.length || [...sizes.values()].some((z) => !z.width || !z.height)) return;
    setLaid("laying");
    const mine = run.current, reason = why.current;
    const asked = proposal(s, drawn, sizes);
    void elk.layout(asked).catch(() => elk.layout({ ...asked, edges: [] })).then((root) => {
      if (mine !== run.current) return;
      const proposed = new Map((root.children ?? []).map((c) => [c.id, { x: c.x ?? 0, y: c.y ?? 0 }]));
      for (const c of s.cards) if (!held.current.has(c.address)) held.current.set(c.address, proposed.get(c.address)!);
      const placed = everyCard();
      held.current = new Map(placed.map((n) => [n.id, n.position]));
      setNodes(placed);
      setLaid("placed");
      if (reason !== "refresh") fitting.current = true;
      else if (back && !restored.current) {
        restored.current = true;
        void flow.setViewport(back.viewport);
      }
    });
  }, [laid, initialized, s, nodes]);

  // The whole in view once every card ELK placed is measured where it stands.
  useEffect(() => {
    if (laid !== "placed" || !fitting.current || !nodes.every((n) => n.measured?.width && n.measured?.height)) return;
    fitting.current = false;
    fit();
  }, [laid, nodes]);

  // A node the person asked to find: its card — the first of its copies, or the card it is a row of —
  // brought to the middle of the view, at the zoom the person left.
  useEffect(() => {
    const card = sought && laid === "placed" ? s.cardOf(sought.address) : undefined;
    const n = card === undefined ? undefined : flow.getNode(card);
    if (!n) return;
    void flow.setCenter(n.position.x + (n.measured?.width ?? 0) / 2, n.position.y + (n.measured?.height ?? 0) / 2,
                        { zoom: flow.getZoom(), duration: measure("motion-base") });
  }, [sought?.n]);

  // Selection, focus, hover, folds and marks move no card: each card's data, updated where it stands.
  useEffect(() => {
    if (laid !== "placed" || dragging.current) return;
    setNodes((now) => now.map((n) => ({ ...n, zIndex: raised.current.get(n.id),
                                        data: card(s.byAddress.get(addressOf(n.id))!, n.id).data })));
  }, [selected, marked, lit, folded, used, dropped]);

  // A copy put down or taken away: every card of every node, each where it stands.
  useEffect(() => {
    if (laid !== "placed") return;
    held.current = new Map([...held.current, ...nodes.map((n) => [n.id, n.position] as const)]);
    setNodes(everyCard());
  }, [copies]);

  // Each wire attaches to one card at each end, by the person's rule (web.md § 2.2; `attach`): a card
  // carries more than one of its node's wires only when its node has fewer cards than wires, and among
  // the assignments that hold to that, the one whose wires are shortest in all — measured slot to slot,
  // overlap counted none — chosen again as cards move.
  const joined = useMemo(() => {
    const at = new Map<string, Line & Ends>();
    if (laid !== "placed") return at;
    const byId = new Map(nodes.map((n) => [n.id, n]));
    // A card where it stands, with the height of each slot React Flow measured on it.
    const placed = (id: string): Placed | undefined => {
      const n = byId.get(id);
      if (!n) return undefined;
      const bounds = flow.getInternalNode(id)?.internals.handleBounds;
      const slots = new Map([...(bounds?.source ?? []), ...(bounds?.target ?? [])]
        .filter((h) => !!h.id).map((h) => [h.id!, n.position.y + h.y + h.height / 2] as const));
      return { x: n.position.x, y: n.position.y, width: n.measured?.width ?? 0, height: n.measured?.height ?? 0, slots };
    };
    const ends = attach(drawn, instances, placed);
    for (const l of drawn) at.set(l.key, { ...l, ...ends.get(l.key)! });
    return at;
  }, [drawn, laid, nodes, copies]);

  // The edge each slot faces: the side of its card most of its wires' other ends stand on, by their
  // middles; where as many stand on each side, or none beside it, the slot keeps its own side. A new
  // answer only when a slot turns, so a card is redrawn while dragged only then.
  const turns = useMemo(() => {
    const middle = new Map(nodes.map((n) => [n.id, n.position.x + (n.measured?.width ?? 0) / 2]));
    const votes = new Map<string, number>();
    const vote = (id: string, handle: string, other: string) => {
      const d = middle.get(other)! - middle.get(id)!, k = `${id}${FACES}${handle}`;
      if (d) votes.set(k, (votes.get(k) ?? 0) + Math.sign(d));
    };
    for (const { a, b, sourceHandle, targetHandle } of joined.values()) {
      if (!middle.has(a) || !middle.has(b)) continue;
      vote(a, sourceHandle, b);
      vote(b, targetHandle, a);
    }
    return JSON.stringify([...votes].filter(([, v]) => v).map(([k, v]) => [k, v > 0 ? Position.Right : Position.Left]).sort());
  }, [joined, nodes]);
  const facing = useMemo(() => new Map<string, Position>(JSON.parse(turns)), [turns]);

  const edges: Edge<WireData>[] = useMemo(() => {
    return [...joined.values()].map((l) => {
      const t = lit.on ? (lit.wires.has(l.key) ? "lit" : "dim") : undefined;
      return {
        id: l.key, source: l.a, target: l.b, sourceHandle: l.sourceHandle, targetHandle: l.targetHandle,
        type: "wire", focusable: false, ariaLabel: l.wires.map(say).join(page.says.and), data: { carries: l.carries },
        className: ["graph__wire", t && `graph__wire--${t}`].filter(Boolean).join(" "),
      };
    });
  }, [joined, lit]);

  // A click on a wire picks every wire under it, a second click on the same ones lets them go; their
  // sentences stand by the click, in the canvas's own measure whatever the zoom, opening toward the
  // side of the canvas with the more room. The wires under it are those React Flow draws there, by id.
  const pick = (e: MouseEvent) => {
    const under = [...new Set(document.elementsFromPoint(e.clientX, e.clientY)
      .map((el) => el.closest(".react-flow__edge")?.getAttribute("data-id")).filter((id): id is string => !!id))];
    setPicked((was) => (was.join("\n") === under.join("\n") ? [] : under));
    const box = area.current?.getBoundingClientRect();
    if (!box || !tip.current) return;
    const x = e.clientX - box.left, y = e.clientY - box.top;
    tip.current.style.setProperty("--graph-tip-x", `${x}px`);
    tip.current.style.setProperty("--graph-tip-y", `${y}px`);
    tip.current.dataset.below = String(y < box.height / 2);
    tip.current.dataset.before = String(x > box.width / 2);
  };

  // The legend, in the declaration's words: each group the cards are told apart by, as each family's
  // facts say — a section, its shape, colour and own icon; or a kind, its section's look and its kind's
  // icon — and what the wires carry, each by its colour, and the plain colour where a curve carries
  // several kinds.
  const groups = new Map<string, { look: Look; says: string }>();
  for (const c of s.cards) {
    const byKind = page.families[c.family as keyof schemas.Page["families"]]?.legend === "kind";
    const key = byKind ? `${c.family} ${c.kind}` : `${c.section}`;
    if (!groups.has(key)) groups.set(key, byKind ? { look: lookOf(page, c), says: c.kind }
                                                 : { look: sectionLook(page, c.section ?? ""), says: c.section ?? "" });
  }
  const kinds = new Map<string, { carries: string; says: string }>();
  for (const k of new Set(drawn.map((l) => l.carries).filter((k): k is string => !!k))) {
    const says = carrying(page, k, forms).says;
    if (![...kinds.values()].some((e) => e.says === says
                                         && carrying(page, e.carries, forms).colour === carrying(page, k, forms).colour)) {
      kinds.set(k, { carries: k, says });
    }
  }
  const several = drawn.some((l) => l.wires.length > 1 && l.carries === undefined);
  useCommand("cancel", () => setLegend(false), legend);
  useCommand("cancel", () => setMenu(undefined), !!menu);

  return (
    <div className={`graph graph--${laid}`}>
      <div className="graph__toolbar">
        <Button small bare icon={controls.legend.icon} aria-label={controls.legend.label} title={controls.legend.help}
                aria-expanded={legend} onClick={() => setLegend((o) => !o)} />
        <Button small bare icon={controls.reset.icon} aria-label={controls.reset.label} title={controls.reset.help}
                onClick={() => setEpoch((e) => e + 1)} />
        <Button small bare icon={controls.fit.icon} aria-label={controls.fit.label} title={controls.fit.help} onClick={fit} />
        <Button small bare icon={controls.in.icon} aria-label={controls.in.label} title={controls.in.help}
                onClick={() => void flow.zoomIn()} />
        <Button small bare icon={controls.out.icon} aria-label={controls.out.label} title={controls.out.help}
                onClick={() => void flow.zoomOut()} />
      </div>
      <div className="graph__area" ref={area}>
        <Facing.Provider value={facing}>
        <ReactFlow nodes={nodes} edges={edges} nodeTypes={TYPES} edgeTypes={EDGES} onNodesChange={onNodesChange} minZoom={least}
                   onNodeClick={(_, n) => { setMenu(undefined); setPicked([]); select?.(addressOf(n.id)); }}
                   onPaneClick={() => { setMenu(undefined); setPicked([]); select?.(undefined); }}
                   onNodeDragStart={() => { dragging.current = true; setMenu(undefined); }}
                   onNodeDragStop={(_, n) => {
                     dragging.current = false;
                     raised.current.set(n.id, (top.current += 1));
                     setDropped((d) => d + 1);
                   }}
                   onNodeContextMenu={(e, n) => {
                     e.preventDefault();
                     const box = area.current?.getBoundingClientRect();
                     setMenu({ id: n.id, at: flow.screenToFlowPosition({ x: e.clientX, y: e.clientY }),
                               x: e.clientX - (box?.left ?? 0), y: e.clientY - (box?.top ?? 0) });
                   }}
                   onMoveStart={() => setMenu(undefined)}
                   onEdgeClick={(e) => { setMenu(undefined); pick(e); }}
                   nodesConnectable={false} nodesDraggable nodesFocusable={false} edgesFocusable={false}
                   elementsSelectable={false} deleteKeyCode={null} proOptions={{ hideAttribution: true }}>
          <Background variant={BackgroundVariant.Dots} gap={measure("space-5")} size={measure("size-rule")}
                      color="var(--color-dots)" className="graph__ground" />
          <MiniMap pannable zoomable className="graph__minimap" nodeClassName="graph__mini" />
        </ReactFlow>
        </Facing.Provider>
        {s.listed && <ListedBanner s={s} folded={bannered} fold={() => setBannered((f) => !f)} at={banner} />}
        {legend && (
          <div className="graph__legend" role="dialog" aria-label={controls.legend.label}>
            <span className="graph__legend-group">
              {[...groups].map(([key, g]) => (
                <span key={key} className="graph__legend-entry"><Swatch look={g.look} />{g.says}</span>
              ))}
            </span>
            {drawn.length > 0 && (
              <span className="graph__legend-group">
                {[...kinds.values()].map((k) => (
                  <span key={k.carries} className="graph__legend-entry">
                    <span className="graph__legend-line" data-wire={k.carries} />{k.says}
                  </span>
                ))}
                {several && <span className="graph__legend-entry"><span className="graph__legend-line" />{page.says.several}</span>}
              </span>
            )}
          </div>
        )}
        <div ref={tip} className={`graph__tip ${pickedLines.length ? "graph__tip--shown" : ""}`} role="status">
          {pickedLines.flatMap((l) => l.wires.map((w, i) => <p key={`${l.key}>${i}`} className="graph__tip-line">{say(w)}</p>))}
        </div>
        {menu && (
          <div className="graph__menu" role="menu"
               ref={(el) => { el?.style.setProperty("--graph-menu-x", `${menu.x}px`); el?.style.setProperty("--graph-menu-y", `${menu.y}px`); }}>
            <Button small bare icon={controls.twin.icon} title={controls.twin.help} role="menuitem" autoFocus
                    onClick={() => duplicate(menu.id, menu.at)}>{controls.twin.label}</Button>
            {menu.id !== addressOf(menu.id) && (
              <Button small bare icon={controls.drop.icon} title={controls.drop.help} role="menuitem"
                      onClick={() => remove(menu.id)}>{controls.drop.label}</Button>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export function Graph({ graph, ...selecting }: { graph: schemas.Graph } & Selecting) {
  return <ReactFlowProvider><Canvas graph={graph} {...selecting} /></ReactFlowProvider>;
}

/** ``graph`` cut to one of its boxes (web.md §§ 2.4, 7.6: "its members alone are drawn"): its
 *  members, and once each node that feeds one of them — a stage of another job it reads, drawn at the
 *  input it feeds. The box is the drawing, chosen in the header, and no card shows it: it is no tag. */
export function oneBox(graph: schemas.Graph, box: schemas.Box): schemas.Graph {
  const own = new Set(box.members);
  const fed = new Set(graph.wires.filter((w) => own.has(w.target)).map((w) => w.source));
  return { ...graph, nodes: graph.nodes.filter((n) => own.has(n.address) || fed.has(n.address)),
           wires: graph.wires.filter((w) => own.has(w.target)), boxes: [] };
}

/** The nodes related to ``selected`` by the one relation between the diagrams (web.md § 2.4): a
 *  stage's `record`, both ways — what it is made from, and what is made from it. */
export function related(graph: schemas.Graph, selected?: string): Set<string> {
  const out = new Set<string>();
  if (!selected) return out;
  for (const n of graph.nodes) {
    if (n.address === selected) n.record.forEach((m) => out.add(m.address));
    if (n.record.some((m) => m.address === selected)) out.add(n.address);
  }
  return out;
}
