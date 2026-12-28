// Aptitude course (part 2): figures as data. One small JSON format draws every picture the course needs (geometry
// and mensuration diagrams, clocks, seating plans, Venn diagrams, non-verbal reasoning figures, cubes and dice nets)
// in step-throughs, questions, options and solutions, and the same data lets a script check answers: a mirror image is
// worked out by flipping the question's figure and finding the one option that is exactly that picture, and the
// triangles in a figure are counted from its lines. WRITING.md ("Figures") has the format for writers.
//
//   { "w": 100, "h": 100, "items": [ ... ], "caption": "optional" }      (w and h: the drawing's size, y goes down)
// An item is one shape:
//   { "line": [x1, y1, x2, y2] }        { "path": [x1, y1, x2, y2, ...] } (open)    { "poly": [x1, y1, ...] } (closed)
//   { "rect": [x, y, w, h] }            { "circle": [cx, cy, r] }                  { "dot": [x, y] }
//   { "arc": [cx, cy, r, from, to] }    (degrees clockwise from 3 o'clock, drawn clockwise from `from` to `to`)
//   { "text": "A", "at": [x, y] }       (centred on the point; up to 16 characters)
//   { "clock": [cx, cy, r], "time": "3:40" }  (a clock face; the hands are worked out from the time)
//   { "g": [ ...items ] }               (a group, to move or flip several shapes together)
// and may have a style: "fill": "none" | "black" | "grey" | "white" | "hatch" | "tint1" | "tint2" | "tint3",
// "dash": true, "bold": true, "arrow": true (an arrowhead at the end of a line or path), "size": 6 to 24 (text),
// and a change "t": { "flip": "lr" | "tb", "turn": degrees clockwise, "scale": k, "move": [dx, dy], "about": [x, y] }
// applied in that order (flip, turn and scale about `about`, the drawing's centre by default). "lr" is a mirror
// image (left and right swap), "tb" a water image (top and bottom swap). Text is flipped and turned too, as a real
// mirror would show it.
// Plain module (no imports) so node scripts and the tests can use it.

export const FILLS = ['none', 'black', 'grey', 'white', 'hatch', 'tint1', 'tint2', 'tint3'];
const SHAPES = ['line', 'path', 'poly', 'rect', 'circle', 'dot', 'arc', 'text', 'clock', 'g'];
const STYLE = ['fill', 'dash', 'bold', 'arrow', 'size'];
const ITEM_KEYS = [...SHAPES, ...STYLE, 'at', 'time', 't'];
const T_KEYS = ['flip', 'turn', 'scale', 'move', 'about'];
const POINTS = { line: [4, 4], path: [4, 40], poly: [6, 40], rect: [4, 4], circle: [3, 3], dot: [2, 2], arc: [5, 5], clock: [3, 3] };
const finite = (a) => Array.isArray(a) && a.every((x) => typeof x === 'number' && Number.isFinite(x));

/** Everything wrong with a figure (empty when it is fine). */
export function figProblems(fig, where = 'figure') {
  const bad = [];
  if (!fig || typeof fig !== 'object') return [`${where}: a figure object`];
  for (const k of Object.keys(fig)) if (!['w', 'h', 'items', 'caption', 't'].includes(k)) bad.push(`${where}: unknown key ${k}`);
  const w = fig.w ?? 100;
  const h = fig.h ?? 100;
  if (!(w >= 20 && w <= 400 && h >= 20 && h <= 400)) bad.push(`${where}: w and h 20 to 400`);
  if (fig.caption !== undefined && !(typeof fig.caption === 'string' && fig.caption.length <= 200)) bad.push(`${where}.caption: up to 200 characters`);
  if (fig.t) bad.push(...tProblems(fig.t, `${where}.t`));
  if (!Array.isArray(fig.items) || !fig.items.length) return [...bad, `${where}.items: 1 or more shapes`];
  let count = 0;
  const walk = (items, at, depth) => {
    if (depth > 4) { bad.push(`${at}: groups nest 4 deep at most`); return; }
    items.forEach((it, k) => {
      const p = `${at}.${k}`;
      count += 1;
      if (!it || typeof it !== 'object') { bad.push(`${p}: a shape object`); return; }
      for (const key of Object.keys(it)) if (!ITEM_KEYS.includes(key)) bad.push(`${p}: unknown key ${key}`);
      const kinds = SHAPES.filter((s) => it[s] !== undefined);
      if (kinds.length !== 1) { bad.push(`${p}: exactly one shape (${SHAPES.join(', ')})`); return; }
      const s = kinds[0];
      if (s === 'g') { if (!Array.isArray(it.g) || !it.g.length) bad.push(`${p}.g: a list of shapes`); else walk(it.g, `${p}.g`, depth + 1); }
      else if (s === 'text') {
        if (typeof it.text !== 'string' || !it.text.length || it.text.length > 16) bad.push(`${p}.text: 1 to 16 characters`);
        if (!finite(it.at) || it.at.length !== 2) bad.push(`${p}.at: [x, y]`);
      } else {
        const [lo, hi] = POINTS[s];
        const a = it[s];
        const even = !['arc', 'circle', 'clock'].includes(s);
        if (!finite(a) || a.length < lo || a.length > hi || (even && a.length % 2)) bad.push(`${p}.${s}: ${lo === hi ? lo : `${lo} to ${hi}`} numbers`);
        if ((s === 'circle' || s === 'clock') && !(a?.[2] > 0)) bad.push(`${p}.${s}: a radius above 0`);
        if (s === 'rect' && !(a?.[2] > 0 && a?.[3] > 0)) bad.push(`${p}.rect: width and height above 0`);
        if (s === 'clock' && !/^(1[0-2]|[1-9]):[0-5]\d$/.test(String(it.time))) bad.push(`${p}.time: like 3:40 (hours 1 to 12)`);
      }
      if (it.fill !== undefined && !FILLS.includes(it.fill)) bad.push(`${p}.fill: one of ${FILLS.join(', ')}`);
      for (const b of ['dash', 'bold', 'arrow']) if (it[b] !== undefined && it[b] !== true) bad.push(`${p}.${b}: true or left out`);
      if (it.size !== undefined && !(it.size >= 6 && it.size <= 24)) bad.push(`${p}.size: 6 to 24`);
      if (it.t) bad.push(...tProblems(it.t, `${p}.t`));
    });
  };
  walk(fig.items, `${where}.items`, 1);
  if (count > 300) bad.push(`${where}: 300 shapes at most`);
  return bad;
}

function tProblems(t, where) {
  const bad = [];
  for (const k of Object.keys(t)) if (!T_KEYS.includes(k)) bad.push(`${where}: unknown change ${k}`);
  if (t.flip !== undefined && !['lr', 'tb'].includes(t.flip)) bad.push(`${where}.flip: lr or tb`);
  if (t.turn !== undefined && !(typeof t.turn === 'number' && Number.isFinite(t.turn))) bad.push(`${where}.turn: degrees`);
  if (t.scale !== undefined && !(t.scale > 0)) bad.push(`${where}.scale: above 0`);
  for (const k of ['move', 'about']) if (t[k] !== undefined && (!finite(t[k]) || t[k].length !== 2)) bad.push(`${where}.${k}: [x, y]`);
  return bad;
}

/* ---------- changes as matrices: [a, b, c, d, e, f] maps (x, y) to (a x + c y + e, b x + d y + f), as in SVG ---------- */
const ID = [1, 0, 0, 1, 0, 0];
const mul = (m, n) => [ // m after n
  m[0] * n[0] + m[2] * n[1], m[1] * n[0] + m[3] * n[1],
  m[0] * n[2] + m[2] * n[3], m[1] * n[2] + m[3] * n[3],
  m[0] * n[4] + m[2] * n[5] + m[4], m[1] * n[4] + m[3] * n[5] + m[5],
];
const about = ([x, y], m) => mul([1, 0, 0, 1, x, y], mul(m, [1, 0, 0, 1, -x, -y]));
const r9 = (x) => { const r = Math.round(x * 1e9) / 1e9; return Object.is(r, -0) ? 0 : r; };

/** The matrix of a change { flip, turn, scale, move, about } in a drawing of size w by h. */
export function matrixOf(t, w = 100, h = 100) {
  if (!t) return ID;
  const c = t.about || [w / 2, h / 2];
  let m = ID;
  if (t.flip === 'lr') m = mul(about(c, [-1, 0, 0, 1, 0, 0]), m);
  if (t.flip === 'tb') m = mul(about(c, [1, 0, 0, -1, 0, 0]), m);
  if (t.turn) { const a = (t.turn * Math.PI) / 180; m = mul(about(c, [Math.cos(a), Math.sin(a), -Math.sin(a), Math.cos(a), 0, 0].map(r9)), m); }
  if (t.scale) m = mul(about(c, [t.scale, 0, 0, t.scale, 0, 0]), m);
  if (t.move) m = mul([1, 0, 0, 1, t.move[0], t.move[1]], m);
  return m;
}
const ap = (m, x, y) => [m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5]];
const pairs = (a) => { const out = []; for (let k = 0; k + 1 < a.length; k += 2) out.push([a[k], a[k + 1]]); return out; };

/** The hands of a clock at a time: [hour hand angle, minute hand angle] in degrees clockwise from 12. */
export function clockHands(time) {
  const [h, m] = String(time).split(':').map(Number);
  return [((h % 12) * 30 + m / 2) % 360, m * 6];
}

/** A figure as plain shapes in the drawing's own coordinates, every group and change applied (what is drawn, and what
 *  is compared): [{ shape: 'line' | 'path' | 'poly' | 'circle' | 'dot' | 'arc' | 'text', pts, r?, c?, text?, m?,
 *  style }]. An arc keeps its start, middle and end points (so a flipped arc is still the right arc); a text keeps
 *  the matrix its letters are drawn with. `extra` is one more change applied to the whole figure. */
export function flatten(fig, extra = null) {
  const w = fig.w ?? 100;
  const h = fig.h ?? 100;
  const out = [];
  const style = (it) => Object.fromEntries(STYLE.filter((k) => it[k] !== undefined).map((k) => [k, it[k]]));
  const walk = (items, m) => {
    for (const it of items) {
      const mm = it.t ? mul(m, matrixOf(it.t, w, h)) : m;
      const st = style(it);
      const scale = Math.sqrt(Math.abs(mm[0] * mm[3] - mm[1] * mm[2]));
      if (it.g) walk(it.g, mm);
      else if (it.text !== undefined) out.push({ shape: 'text', text: it.text, pts: [ap(mm, ...it.at)], m: mm.slice(0, 4), style: st });
      else if (it.line) out.push({ shape: 'line', pts: pairs(it.line).map((p) => ap(mm, ...p)), style: st });
      else if (it.path) out.push({ shape: 'path', pts: pairs(it.path).map((p) => ap(mm, ...p)), style: st });
      else if (it.poly) out.push({ shape: 'poly', pts: pairs(it.poly).map((p) => ap(mm, ...p)), style: st });
      else if (it.rect) { const [x, y, rw, rh] = it.rect; out.push({ shape: 'poly', pts: [[x, y], [x + rw, y], [x + rw, y + rh], [x, y + rh]].map((p) => ap(mm, ...p)), style: st }); }
      else if (it.circle) out.push({ shape: 'circle', pts: [ap(mm, it.circle[0], it.circle[1])], r: it.circle[2] * scale, style: st });
      else if (it.dot) out.push({ shape: 'dot', pts: [ap(mm, ...it.dot)], style: st });
      else if (it.arc) {
        const [cx, cy, r, a1, a2] = it.arc;
        let to = a2;
        while (to <= a1) to += 360;
        const at = (deg) => { const a = (deg * Math.PI) / 180; return ap(mm, cx + r * Math.cos(a), cy + r * Math.sin(a)); };
        out.push({ shape: 'arc', pts: [at(a1), at((a1 + to) / 2), at(to)], c: ap(mm, cx, cy), r: r * scale, style: st });
      } else if (it.clock) {
        const [cx, cy, r] = it.clock;
        const [hh, mh] = clockHands(it.time);
        const hand = (deg, len) => { const a = ((deg - 90) * Math.PI) / 180; return [ap(mm, cx, cy), ap(mm, cx + len * Math.cos(a), cy + len * Math.sin(a))]; };
        out.push({ shape: 'circle', pts: [ap(mm, cx, cy)], r: r * scale, style: { ...st, fill: st.fill || 'white' } });
        for (let k = 0; k < 12; k += 1) {
          const a = (k * 30 * Math.PI) / 180;
          const inner = k % 3 === 0 ? 0.8 : 0.88;
          out.push({ shape: 'line', pts: [ap(mm, cx + inner * r * Math.sin(a), cy - inner * r * Math.cos(a)), ap(mm, cx + r * Math.sin(a), cy - r * Math.cos(a))], style: k % 3 === 0 ? { bold: true } : {} });
        }
        out.push({ shape: 'line', pts: hand(hh, 0.5 * r), style: { bold: true, hand: 'hour' } });
        out.push({ shape: 'line', pts: hand(mh, 0.78 * r), style: { hand: 'minute' } });
        out.push({ shape: 'dot', pts: [ap(mm, cx, cy)], style: {} });
      }
    }
  };
  let top = fig.t ? matrixOf(fig.t, w, h) : ID;
  if (extra) top = mul(matrixOf(extra, w, h), top);
  walk(fig.items, top);
  return out;
}

/* ---------- comparing figures ---------- */
const R = (x) => { const r = Math.round(x * 100) / 100; return Object.is(r, -0) ? 0 : r; };
const P = (p) => `${R(p[0])},${R(p[1])}`;
const lexMin = (list) => list.reduce((a, b) => (b < a ? b : a));

/** One plain shape as a string that is the same for the same picture (a line drawn from either end, a polygon from
 *  any corner, either way round). The hour and minute hands of a clock are told apart. */
export function shapeKey(s) {
  const st = Object.entries(s.style || {}).filter(([k, v]) => v !== undefined && !(k === 'fill' && v === 'none')).sort().map(([k, v]) => `${k}=${v}`).join(';');
  let g;
  if (s.shape === 'line' || s.shape === 'path') {
    const f = s.pts.map(P).join(' ');
    g = `path ${s.style?.arrow || s.style?.hand ? f : lexMin([f, [...s.pts].reverse().map(P).join(' ')])}`;
  } else if (s.shape === 'poly') {
    const ps = s.pts.map(P);
    const rots = [];
    for (const seq of [ps, [...ps].reverse()]) for (let k = 0; k < seq.length; k += 1) rots.push([...seq.slice(k), ...seq.slice(0, k)].join(' '));
    g = `poly ${lexMin(rots)}`;
  } else if (s.shape === 'circle') g = `circle ${P(s.pts[0])} ${R(s.r)}`;
  else if (s.shape === 'dot') g = `dot ${P(s.pts[0])}`;
  else if (s.shape === 'arc') g = `arc ${P(s.c)} ${R(s.r)} ${lexMin([[s.pts[0], s.pts[2]].map(P).join(' '), [s.pts[2], s.pts[0]].map(P).join(' ')])} ${P(s.pts[1])}`;
  else g = `text ${s.text} ${P(s.pts[0])} ${s.m.map(R).join(',')}`;
  return `${g}${st ? ` [${st}]` : ''}`;
}

/** A figure (with an extra change applied, or not) as a sorted list of shape keys: two figures are the same picture
 *  exactly when their keys are equal. */
export const figKey = (fig, extra = null) => flatten(fig, extra).map(shapeKey).sort();
export const sameFigure = (a, b, extra = null) => JSON.stringify(figKey(a, extra)) === JSON.stringify(figKey(b));

/* ---------- counting shapes made by lines ---------- */
const EPS = 1e-6;
const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);

/** Every straight piece of a figure (lines, path pieces, polygon and rectangle sides), joined where pieces of one line
 *  overlap or touch: [[p, q]]. */
export function segmentsOf(fig) {
  const raw = [];
  for (const s of flatten(fig)) {
    if (s.shape === 'line' || s.shape === 'path') for (let k = 0; k + 1 < s.pts.length; k += 1) raw.push([s.pts[k], s.pts[k + 1]]);
    if (s.shape === 'poly') s.pts.forEach((p, k) => raw.push([p, s.pts[(k + 1) % s.pts.length]]));
  }
  const groups = [];
  for (const [p, q] of raw) {
    if (Math.hypot(q[0] - p[0], q[1] - p[1]) < EPS) continue;
    const g = groups.find((x) => Math.abs(cross(x.p, x.q, p)) < 1e-4 * Math.hypot(x.q[0] - x.p[0], x.q[1] - x.p[1]) && Math.abs(cross(x.p, x.q, q)) < 1e-4 * Math.hypot(x.q[0] - x.p[0], x.q[1] - x.p[1]));
    if (g) g.parts.push([p, q]); else groups.push({ p, q, parts: [[p, q]] });
  }
  const out = [];
  for (const g of groups) {
    const d = [g.q[0] - g.p[0], g.q[1] - g.p[1]];
    const len = Math.hypot(...d);
    const u = [d[0] / len, d[1] / len];
    const t = (pt) => (pt[0] - g.p[0]) * u[0] + (pt[1] - g.p[1]) * u[1];
    const ivs = g.parts.map(([a, b]) => [Math.min(t(a), t(b)), Math.max(t(a), t(b))]).sort((a, b) => a[0] - b[0]);
    const merged = [];
    for (const iv of ivs) { const last = merged[merged.length - 1]; if (last && iv[0] <= last[1] + EPS) last[1] = Math.max(last[1], iv[1]); else merged.push([...iv]); }
    for (const [a, b] of merged) out.push([[g.p[0] + a * u[0], g.p[1] + a * u[1]], [g.p[0] + b * u[0], g.p[1] + b * u[1]]]);
  }
  return out;
}

function onSeg(pt, [p, q]) {
  const len = Math.hypot(q[0] - p[0], q[1] - p[1]);
  if (Math.abs(cross(p, q, pt)) > 1e-4 * len) return false;
  const dot = (pt[0] - p[0]) * (q[0] - p[0]) + (pt[1] - p[1]) * (q[1] - p[1]);
  return dot >= -1e-4 * len && dot <= len * len + 1e-4 * len;
}
function meet([p, q], [r, s]) {
  const d = (q[0] - p[0]) * (s[1] - r[1]) - (q[1] - p[1]) * (s[0] - r[0]);
  if (Math.abs(d) < EPS) return null;
  const t = ((r[0] - p[0]) * (s[1] - r[1]) - (r[1] - p[1]) * (s[0] - r[0])) / d;
  const pt = [p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])];
  return onSeg(pt, [p, q]) && onSeg(pt, [r, s]) ? pt : null;
}

/** The corners of a figure (every end and every crossing of its straight pieces) and the pieces. */
export function cornersOf(fig) {
  const segs = segmentsOf(fig);
  const pts = [];
  const add = (pt) => { if (!pts.some((x) => Math.hypot(x[0] - pt[0], x[1] - pt[1]) < 1e-4)) pts.push(pt); };
  segs.forEach(([p, q]) => { add(p); add(q); });
  for (let i = 0; i < segs.length; i += 1) for (let j = i + 1; j < segs.length; j += 1) { const m = meet(segs[i], segs[j]); if (m) add(m); }
  return { pts, segs };
}

/** How many triangles, rectangles (squares included, sides along the drawing's edges) or squares a figure's lines
 *  make: the count a "counting figures" question asks for. */
export function countShapes(fig, shape) {
  const { pts, segs } = cornersOf(fig);
  const joined = (a, b) => segs.some((s) => onSeg(a, s) && onSeg(b, s));
  let n = 0;
  if (shape === 'triangle') {
    for (let i = 0; i < pts.length; i += 1) for (let j = i + 1; j < pts.length; j += 1) {
      if (!joined(pts[i], pts[j])) continue;
      for (let k = j + 1; k < pts.length; k += 1) {
        if (Math.abs(cross(pts[i], pts[j], pts[k])) < 1e-4) continue;
        if (joined(pts[j], pts[k]) && joined(pts[i], pts[k])) n += 1;
      }
    }
    return n;
  }
  if (shape === 'rectangle' || shape === 'square') {
    const near = (a, b) => Math.abs(a - b) < 1e-4;
    for (const a of pts) for (const b of pts) {
      if (!(b[0] > a[0] + 1e-4 && b[1] > a[1] + 1e-4)) continue;
      if (shape === 'square' && !near(b[0] - a[0], b[1] - a[1])) continue;
      const c = [b[0], a[1]];
      const d = [a[0], b[1]];
      if (joined(a, c) && joined(c, b) && joined(b, d) && joined(d, a)) n += 1;
    }
    return n;
  }
  throw new Error(`cannot count ${shape}: triangle, rectangle or square`);
}
