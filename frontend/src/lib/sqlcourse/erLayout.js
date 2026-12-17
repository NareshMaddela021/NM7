// SQL course: where each table box and each link line goes in a database's diagram (DatabaseBox draws it as SVG).
// Two columns, so the drawing stays readable when it shrinks to a phone's width. Tables that only get pointed at (the
// "one" side) come first, tables that point at others after them. Pure, so it is tested without a browser.
import { tableLinks } from './db';

const HEAD = 26;
const ROW = 18;
const MAX_KEYS = 4;

/** Key columns of a table, as shown in its box: primary keys, then foreign keys (at most 4, then "+ N more"). */
export function boxKeys(table) {
  const keys = table.columns.filter((c) => c.pk || c.fk).map((c) => ({ name: c.name, tag: c.pk ? 'PK' : 'FK', fk: c.fk || null }));
  const shown = keys.slice(0, MAX_KEYS);
  return { keys: shown, more: table.columns.length - shown.length };
}

/** Tables in drawing order: by depth (a table pointing at a table is drawn below it), then as in the meta. */
export function drawOrder(meta) {
  const names = meta.tables.map((t) => t.name);
  const parents = new Map(names.map((n) => [n, []]));
  for (const l of tableLinks(meta)) if (!l.self) parents.get(l.from)?.push(l.to);
  const depth = new Map();
  const depthOf = (n, seen = new Set()) => {
    if (depth.has(n)) return depth.get(n);
    if (seen.has(n)) return 0;
    seen.add(n);
    const d = Math.max(-1, ...parents.get(n).map((p) => depthOf(p, seen))) + 1;
    depth.set(n, d);
    return d;
  };
  return [...names].sort((a, b) => depthOf(a) - depthOf(b) || names.indexOf(a) - names.indexOf(b));
}

// The point where the line from the centre of box b towards (tx, ty) leaves the box.
function edge(b, tx, ty) {
  const cx = b.x + b.w / 2; const cy = b.y + b.h / 2;
  const dx = tx - cx; const dy = ty - cy;
  if (!dx && !dy) return { x: cx, y: cy };
  const t = Math.min(dx ? (b.w / 2) / Math.abs(dx) : Infinity, dy ? (b.h / 2) / Math.abs(dy) : Infinity);
  return { x: cx + dx * t, y: cy + dy * t };
}

const round = (p) => ({ x: Math.round(p.x * 10) / 10, y: Math.round(p.y * 10) / 10 });

// Where to write a cardinality next to the end p of a line heading towards q: just off the box, beside the line, and
// anchored away from the box so the words never sit on its border.
function label(p, q) {
  const dx = q.x - p.x; const dy = q.y - p.y;
  const len = Math.hypot(dx, dy) || 1;
  const ux = dx / len; const uy = dy / len;
  if (Math.abs(ux) >= Math.abs(uy)) return { ...round({ x: p.x + ux * 6, y: p.y + uy * 6 - 4 }), anchor: ux > 0 ? 'start' : 'end' };
  return { ...round({ x: p.x + ux * 14 + 5, y: p.y + uy * 14 + 4 }), anchor: 'start' };
}

/** -> { width, height, boxes:[{ name, x, y, w, h, keys, more }], lines:[{ from, to, cols, self, path, one, many }] }.
 *  one / many: where to write "1" (next to the table pointed at) and "many" (next to the table with the key), as
 *  { x, y, anchor } (an SVG text-anchor). */
export function erLayout(meta, { cols = 2, boxW = 172, gapX = 64, gapY = 48, pad = 22 } = {}) {
  const order = drawOrder(meta);
  const byName = new Map(meta.tables.map((t) => [t.name, t]));
  const n = order.length;
  const perRow = Math.max(1, Math.min(cols, n));
  const boxes = order.map((name) => ({ name, ...boxKeys(byName.get(name)) }));
  boxes.forEach((b) => { b.w = boxW; b.h = HEAD + (b.keys.length + (b.more > 0 ? 1 : 0)) * ROW + 8; });
  let y = pad;
  for (let r = 0; r * perRow < n; r += 1) {
    const row = boxes.slice(r * perRow, r * perRow + perRow);
    const h = Math.max(...row.map((b) => b.h));
    const rowW = row.length * boxW + (row.length - 1) * gapX;
    const full = perRow * boxW + (perRow - 1) * gapX;
    row.forEach((b, k) => { b.x = pad + (full - rowW) / 2 + k * (boxW + gapX); b.y = y; });
    y += h + gapY;
  }
  const loop = tableLinks(meta).some((l) => l.self) ? 30 : 0; // room for a link from a table to itself
  const width = pad * 2 + perRow * boxW + (perRow - 1) * gapX + loop;
  const height = y - gapY + pad;
  const at = new Map(boxes.map((b) => [b.name, b]));
  const lines = tableLinks(meta).map((l) => {
    const a = at.get(l.from); const b = at.get(l.to);
    if (l.self) {
      const x = a.x + a.w; const y1 = a.y + 10; const y2 = a.y + a.h - 10;
      return { ...l, path: `M${x} ${y1} C${x + 34} ${y1} ${x + 34} ${y2} ${x} ${y2}`, one: { x: x + 6, y: y1 - 4, anchor: 'start' }, many: { x: x + 6, y: y2 + 14, anchor: 'start' } };
    }
    const p = edge(a, b.x + b.w / 2, b.y + b.h / 2);
    const q = edge(b, a.x + a.w / 2, a.y + a.h / 2);
    return { ...l, path: `M${round(p).x} ${round(p).y} L${round(q).x} ${round(q).y}`, many: label(p, q), one: label(q, p) };
  });
  return { width, height, boxes, lines, head: HEAD, row: ROW };
}
