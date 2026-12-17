// SQL course: where each table box, link line and verb diamond goes in a database's diagram (DatabaseBox draws it as
// SVG, in the approved mock's style: small rounded boxes with just the table name, a line per link with a filled
// diamond in the middle holding a short verb, and "1" / "n" at the line ends). Each meta has a layout ({ table:
// [column, row] }), chosen so most links run straight across or straight down. Pure, so it is tested without a browser.
import { tableLinks } from './db';

export const BOX_H = 30;
const MIN_W = 100;
const CHAR_W = 7; // a 12 px table name, roughly
const GAP_X = 100; // room between two boxes for "1", the diamond and "n" (as in the mock)
const GAP_Y = 55;
const PAD = 12;
const LOOP_H = 44; // room above a row for a table's link to itself
/** The drawing is shown at this scale of its own size, like the mock (its 520-wide drawing shows about 427 wide). */
export const SHOW_SCALE = 0.82;

/** A box's width: wide enough for its name. */
export const boxWidth = (name) => Math.max(MIN_W, Math.ceil(String(name).length * CHAR_W + 22));
/** A diamond's half width: wide enough for its verb. */
export const diamondHalf = (verb) => Math.max(20, Math.ceil(String(verb || '').length * 3.2 + 9));

/** Tables in drawing order (row by row, then left to right), from the meta's layout; a table missing from the layout
 *  goes on a row of its own below. */
export function drawOrder(meta) {
  const lay = meta.layout || {};
  const last = Math.max(-1, ...Object.values(lay).map((p) => p[1]));
  const pos = (n, k) => lay[n] || [k, last + 1];
  return meta.tables.map((t, k) => ({ name: t.name, at: pos(t.name, k) }))
    .sort((a, b) => a.at[1] - b.at[1] || a.at[0] - b.at[0]).map((x) => x.name);
}

// The point where the line from the centre of box b towards (tx, ty) leaves the box.
function edge(b, tx, ty) {
  const cx = b.x + b.w / 2; const cy = b.y + b.h / 2;
  const dx = tx - cx; const dy = ty - cy;
  if (!dx && !dy) return { x: cx, y: cy };
  const t = Math.min(dx ? (b.w / 2) / Math.abs(dx) : Infinity, dy ? (b.h / 2) / Math.abs(dy) : Infinity);
  return { x: cx + dx * t, y: cy + dy * t };
}

const r1 = (v) => Math.round(v * 10) / 10;
const round = (p) => ({ x: r1(p.x), y: r1(p.y) });

// Where to write "1" or "n" at the end p of a line heading to q: beside the line, just off the box (as in the mock:
// above a line that runs across, to the right of a line that runs down).
function label(p, q) {
  const dx = q.x - p.x; const dy = q.y - p.y;
  const len = Math.hypot(dx, dy) || 1;
  const ux = dx / len; const uy = dy / len;
  if (Math.abs(ux) >= Math.abs(uy)) { // across: above the line, or below it when the line leaves the box's bottom edge
    const below = uy > 0.2;
    return { ...round({ x: p.x + ux * (below ? 14 : 8), y: p.y + uy * 8 + (below ? 11 : -5) }), anchor: ux > 0 ? 'start' : 'end' };
  }
  return { ...round({ x: p.x + ux * 12 + 5, y: p.y + (uy > 0 ? 12 : -5) }), anchor: 'start' };
}

/** -> { width, height, boxes:[{ name, x, y, w, h }], lines:[{ from, to, cols, self, verb, path, mid, half, one, many }] }.
 *  mid: the diamond's centre, half: its half width; one / many: where to write "1" (next to the table pointed at)
 *  and "n" (next to the table holding the key), as { x, y, anchor } (an SVG text-anchor). */
export function erLayout(meta) {
  const links = tableLinks(meta);
  const verbs = new Map((meta.links || []).map((l) => [l.from, l.verb]));
  const order = drawOrder(meta);
  const lay = meta.layout || {};
  const last = Math.max(-1, ...Object.values(lay).map((p) => p[1]));
  const at = new Map(order.map((n, k) => [n, lay[n] || [k, last + 1]]));
  const cols = Math.max(...[...at.values()].map((p) => p[0])) + 1;
  const rows = Math.max(...[...at.values()].map((p) => p[1])) + 1;
  const colW = Array.from({ length: cols }, (_, c) => Math.max(MIN_W, ...order.filter((n) => at.get(n)[0] === c).map(boxWidth)));
  const colX = colW.map((_, c) => PAD + colW.slice(0, c).reduce((a, w) => a + w + GAP_X, 0));
  const loopRows = new Set(links.filter((l) => l.self).map((l) => at.get(l.from)[1]));
  const rowY = [];
  let y = PAD;
  for (let r = 0; r < rows; r += 1) { if (loopRows.has(r)) y += LOOP_H; rowY.push(y); y += BOX_H + GAP_Y; }
  const boxes = order.map((name) => {
    const [c, r] = at.get(name);
    const w = boxWidth(name);
    return { name, x: colX[c] + (colW[c] - w) / 2, y: rowY[r], w, h: BOX_H };
  });
  const width = colX[cols - 1] + colW[cols - 1] + PAD;
  const height = y - GAP_Y + PAD;
  const box = new Map(boxes.map((b) => [b.name, b]));
  const lines = links.map((l) => {
    const verb = verbs.get(`${l.from}.${l.cols[0][0]}`) || '';
    const half = diamondHalf(verb);
    const a = box.get(l.from); const b = box.get(l.to);
    if (l.self) { // a loop over the top of the box, the diamond at its peak
      const x1 = a.x + a.w / 2 - 28; const x2 = a.x + a.w / 2 + 28; const top = a.y - LOOP_H * 0.95;
      return { ...l, verb, half, path: `M${r1(x1)} ${a.y} C${r1(x1)} ${r1(top)} ${r1(x2)} ${r1(top)} ${r1(x2)} ${a.y}`,
        mid: round({ x: a.x + a.w / 2, y: a.y - LOOP_H * 0.71 }), many: { ...round({ x: x1 - 4, y: a.y - 4 }), anchor: 'end' }, one: { ...round({ x: x2 + 4, y: a.y - 4 }), anchor: 'start' } };
    }
    const p = edge(a, b.x + b.w / 2, b.y + b.h / 2);
    const q = edge(b, a.x + a.w / 2, a.y + a.h / 2);
    return { ...l, verb, half, path: `M${r1(p.x)} ${r1(p.y)} L${r1(q.x)} ${r1(q.y)}`, mid: round({ x: (p.x + q.x) / 2, y: (p.y + q.y) / 2 }), many: label(p, q), one: label(q, p) };
  });
  return { width, height, boxes, lines };
}
