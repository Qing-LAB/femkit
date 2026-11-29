// Which card of each of its ends every wire attaches to, where a node stands as several cards — its
// copies (web.md § 2.2; the person, 2026-11-29: "multiple connection is only needed when we have a
// short of one side"):
//
// 1. every wire attaches to exactly one card at each end;
// 2. a card carries more than one of its node's wires only when its node has fewer cards than wires —
//    then every card carries at least one before any card takes a second; with enough cards, one wire
//    per card;
// 3. among the assignments that hold to 1 and 2, the one whose wires are shortest in all — each wire's
//    length the gap between the edges its two cards turn to each other, none where they overlap, and
//    the rise between its two slots — chosen again as cards move.
//
// One node's wires are assigned together, as one minimum-cost assignment (the Hungarian method): with
// enough cards, each wire its own card; with fewer cards than wires, one column per card that must
// carry a wire, and one free column for each wire past them, costing that wire its nearest card. Where
// both ends of a wire stand as several cards, each node's assignment is made in turn with the others
// held, round after round, until a round shortens the wires no further: each round's total is never
// longer than the last's, so it ends. A pure function of where the cards stand and of the wires.

/** A card as the assignment reads it: where it stands and its size, and the height of each of its
 *  slots, by the slot's handle, on the canvas. */
export interface Placed { x: number; y: number; width: number; height: number; slots: Map<string, number> }

/** A wire as the assignment reads it: its key, the node at each end, and the slot it plugs into at
 *  each end — the same slot on every card of that node. */
export interface Joining { key: string; source: string; target: string; sourceHandle: string; targetHandle: string }

/** The cards a wire runs between: `a` of its source's, `b` of its target's. */
export interface Ends { a: string; b: string }

/** How long a wire runs between card ``p``'s slot ``pSlot`` and card ``q``'s slot ``qSlot``: the gap
 *  between the edges the two cards turn to each other, none where they overlap, and the rise between
 *  the two slots — a slot not measured yet at its card's middle. */
export function apart(p: Placed, pSlot: string, q: Placed, qSlot: string): number {
  const [l, r] = p.x + p.width / 2 <= q.x + q.width / 2 ? [p, q] : [q, p];
  const at = (c: Placed, slot: string) => c.slots.get(slot) ?? c.y + c.height / 2;
  return Math.hypot(Math.max(r.x - (l.x + l.width), 0), at(p, pSlot) - at(q, qSlot));
}

/** The column each row takes in a minimum-cost assignment of ``cost``'s rows to its columns, no more
 *  rows than columns, each column taken once at most: the Hungarian method, with its potentials. */
export function assignment(cost: number[][]): number[] {
  const rows = cost.length, columns = rows ? cost[0].length : 0;
  // Index 0 of the potentials and of the columns' owners stands for "none", as the method keeps them.
  const u = new Array<number>(rows + 1).fill(0), v = new Array<number>(columns + 1).fill(0);
  const owner = new Array<number>(columns + 1).fill(0), way = new Array<number>(columns + 1).fill(0);
  for (let row = 1; row <= rows; row++) {
    owner[0] = row;
    let column = 0;
    const least = new Array<number>(columns + 1).fill(Infinity), used = new Array<boolean>(columns + 1).fill(false);
    do {
      used[column] = true;
      const held = owner[column];
      let delta = Infinity, next = 0;
      for (let j = 1; j <= columns; j++) {
        if (used[j]) continue;
        const reduced = cost[held - 1][j - 1] - u[held] - v[j];
        if (reduced < least[j]) { least[j] = reduced; way[j] = column; }
        if (least[j] < delta) { delta = least[j]; next = j; }
      }
      for (let j = 0; j <= columns; j++) {
        if (used[j]) { u[owner[j]] += delta; v[j] -= delta; } else least[j] -= delta;
      }
      column = next;
    } while (owner[column] !== 0);
    do { const back = way[column]; owner[column] = owner[back]; column = back; } while (column !== 0);
  }
  const taken = new Array<number>(rows).fill(-1);
  for (let j = 1; j <= columns; j++) if (owner[j]) taken[owner[j] - 1] = j - 1;
  return taken;
}

/** For each of ``count`` wires, the card it takes of ``cards`` cards, ``cost(wire, card)`` its length:
 *  the shortest assignment that holds to the rule — with enough cards, each wire its own; with fewer,
 *  every card at least one, each wire past them its nearest. */
export function shared(count: number, cards: number, cost: (wire: number, card: number) => number): number[] {
  const wires = [...Array(count).keys()], each = [...Array(cards).keys()];
  if (count <= cards) return assignment(wires.map((w) => each.map((c) => cost(w, c))));
  const nearest = wires.map((w) => each.reduce((best, c) => (cost(w, c) < cost(w, best) ? c : best), 0));
  const free = count - cards;
  const taken = assignment(wires.map((w) => [...each.map((c) => cost(w, c)),
                                             ...Array<number>(free).fill(cost(w, nearest[w]))]));
  return taken.map((column, w) => (column < cards ? column : nearest[w]));
}

/** The cards every wire runs between: each wire's two ends by the rule above, ``cards(node)`` the
 *  cards a node stands as — its first, then its copies — ``placing(card)`` where one stands, none where
 *  it is not measured yet; a node none of whose cards is placed keeps its first. */
export function attach(wires: Joining[], cards: (node: string) => string[], placing: (card: string) => Placed | undefined):
    Map<string, Ends> {
  const at = new Map<string, Ends>(wires.map((w): [string, Ends] => [w.key, { a: w.source, b: w.target }]));
  const read = new Map<string, Placed | undefined>();          // each card read once
  const placed = (card: string) => {
    if (!read.has(card)) read.set(card, placing(card));
    return read.get(card);
  };
  const standing = (node: string) => cards(node).filter((c) => placed(c) !== undefined);
  // Each node standing as several cards, with each wire it is an end of and at which end.
  const several = new Map<string, { wire: Joining; source: boolean }[]>();
  for (const w of wires) {
    for (const [node, source] of [[w.source, true], [w.target, false]] as const) {
      if (standing(node).length > 1) several.set(node, [...(several.get(node) ?? []), { wire: w, source }]);
    }
  }
  const length = (w: Joining, ends: Ends) => {
    const p = placed(ends.a), q = placed(ends.b);
    return p && q ? apart(p, w.sourceHandle, q, w.targetHandle) : 0;
  };
  const total = () => wires.reduce((sum, w) => sum + length(w, at.get(w.key)!), 0);
  // One node's wires assigned together, every other end held where it stands now.
  const assign = (node: string, ends: { wire: Joining; source: boolean }[]) => {
    const own = standing(node);
    const option = (i: number, card: string): Ends => {
      const held = at.get(ends[i].wire.key)!;
      return ends[i].source ? { a: card, b: held.b } : { a: held.a, b: card };
    };
    const taken = shared(ends.length, own.length, (i, c) => length(ends[i].wire, option(i, own[c])));
    taken.forEach((c, i) => at.set(ends[i].wire.key, option(i, own[c])));
  };
  // Round after round, each node in turn, while a round shortens the wires — a round's assignment is never
  // longer than the last's, so the walk ends — and never more rounds than there are wires.
  let before = Infinity;
  for (let round = 0; round < Math.max(wires.length, 1) && several.size > 0; round++) {
    several.forEach((ends, node) => assign(node, ends));
    const now = total();
    if (!(now < before)) break;
    before = now;
  }
  return at;
}
