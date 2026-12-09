// nm7 Courses, Excel for data analysts: the scene recorder (the generator approach, like DSA's recorders). A lesson's
// steps list actions ("type a formula", "fill down", "press F4" ...); record() plays them on a real engine sheet
// (lib/excel/sheet.js) and takes a snapshot of the whole picture after each moment that matters: every cell's text,
// the formula bar, coloured references, arrows, the fill box, padlocks, marks, the "How Excel works it out" tracker.
// So a number on screen is always what the engine worked out. lib/excel/steps.js stores the snapshots in the lesson
// file; the browser only plays them (lib/excel/play.js), never this file.
// A snapshot: { g: rows of cell text, k: rows of kinds ('n' number, 't' text, 'b', 'e', '-' empty), f: {cell: formula},
//   sel, bar: {cell, text}, refs: [[range, colour]], arrows: [[from range, to cell, colour]], fill, locks: [[cell, kind]],
//   marks: {cell: as}, cf: {cell: as}, hide: [row numbers], freeze, top, head: {range, col}, trk: {cell, lines, at},
//   key, flash: [cells], st: {cell: style}, views: [...], ms }. Empty parts are left out.
// E3 adds pivot and chart actions with registerAction() (they put views in the snapshot).
import { makeSheet, evaluateIn } from './sheet.js';
import { parse, print, replaceRefAt, shiftFormula, tokenize, isFormula } from './formula.js';
import { explain } from './explain.js';
import { addr, cellsIn, colIndex, colName, cycleRef, lockOf, parseRange, parseRef, rangeText } from './refs.js';
import { criterion } from './functions.js';
import { coloured } from './colour.js';

export { coloured };
import { isArr, isErr, toBool } from './values.js';

export const TYPE_MS = 260; // one typed piece of a formula
export const DEFAULT_MS = 800;

function grid(sheet) {
  const { rows, cols } = sheet.size();
  const g = []; const k = []; const f = {};
  for (let r = 0; r < rows; r += 1) {
    const row = []; let kinds = '';
    for (let c = 0; c < cols; c += 1) {
      const a = addr(c, r);
      row.push(sheet.text(a));
      kinds += sheet.kind(a) || '-';
      const fx = sheet.formula(a);
      if (fx) f[a] = fx;
    }
    g.push(row); k.push(kinds);
  }
  return { g, k, f };
}

/** The whole picture now. */
export function snap(st, extra = {}) {
  const { g, k, f } = grid(st.sheet);
  const o = st.ov;
  const s = { g, k };
  if (Object.keys(f).length) s.f = f;
  if (o.sel) s.sel = o.sel;
  if (o.bar) {
    s.bar = { ...o.bar };
    const refs = isFormula(o.bar.text) || o.bar.text?.startsWith('=') ? coloured(o.bar.text) : [];
    if (refs.length && o.refs !== false) {
      const uniq = [];
      for (const r of refs) if (!uniq.some(([x]) => x === r.range)) uniq.push([r.range, r.colour]);
      s.refs = uniq;
      const locks = refs.filter((r) => !r.cols && lockOf(r.a)).map((r) => [r.range, lockOf(r.a)]);
      if (locks.length) s.locks = locks;
    }
  }
  if (o.arrows?.length) s.arrows = o.arrows;
  if (o.fill) s.fill = o.fill;
  if (o.marks && Object.keys(o.marks).length) s.marks = { ...o.marks };
  if (o.cf && Object.keys(o.cf).length) s.cf = { ...o.cf };
  if (o.hide?.length) s.hide = [...o.hide];
  if (o.freeze) s.freeze = o.freeze;
  if (o.top) s.top = o.top;
  if (o.head) s.head = { ...o.head };
  if (o.trk) s.trk = { ...o.trk };
  if (o.key) s.key = o.key;
  if (o.st && Object.keys(o.st).length) s.st = { ...o.st };
  if (o.views?.length) s.views = o.views.map((v) => ({ ...v }));
  return { ...s, ...extra };
}

/** Select a cell or range: the formula bar shows the first cell's formula or text. */
function select(st, range) {
  const first = range.split(':')[0];
  st.ov.sel = range;
  const fx = st.sheet.formula(first);
  st.ov.bar = { cell: first, text: fx ?? st.sheet.text(first) };
}

const precedentArrows = (st, cell) => coloured(st.sheet.formula(cell) || '').filter((r) => !r.cols)
  .filter((r, i, all) => all.findIndex((x) => x.range === r.range) === i).map((r) => [r.range, cell, r.colour]);

/** The typing frames of a formula: one per token (merged so a long formula takes at most 10 frames). */
function typingPieces(text) {
  if (!text.startsWith('=')) return [text];
  const ends = tokenize(text).filter((t) => t.t !== 'ws').map((t) => t.e);
  const step = Math.max(1, Math.ceil(ends.length / 9));
  const out = ['='];
  for (let i = step - 1; i < ends.length; i += step) out.push(text.slice(0, ends[i]));
  if (out[out.length - 1] !== text) out.push(text);
  return out;
}

function changedCells(before, after) {
  const out = [];
  for (let r = 0; r < after.g.length; r += 1) {
    for (let c = 0; c < after.g[r].length; c += 1) if ((before.g[r]?.[c] ?? '') !== after.g[r][c]) out.push(addr(c, r));
  }
  return out;
}

/** The first lookup call in a formula: { name, x (lookup value), range (searched cells), ret (returned cells) }. */
function lookupCall(sheet, cell) {
  const f = sheet.formula(cell);
  if (!f) throw new Error(`lookup: ${cell} has no formula`);
  let found = null;
  const walk = (n) => {
    if (!n || found) return;
    if (n.k === 'fn' && ['VLOOKUP', 'XLOOKUP', 'MATCH', 'HLOOKUP'].includes(n.name)) { found = n; return; }
    for (const x of [n.l, n.r, n.x, ...(n.args || [])]) walk(x);
  };
  walk(parse(f));
  if (!found) throw new Error(`lookup: ${cell} has no VLOOKUP, XLOOKUP or MATCH`);
  const rng = (n) => {
    if (n?.k === 'range') return { c1: Math.min(n.a.col, n.b.col), r1: Math.min(n.a.row, n.b.row), c2: Math.max(n.a.col, n.b.col), r2: Math.max(n.a.row, n.b.row) };
    if (n?.k === 'ref') return { c1: n.ref.col, r1: n.ref.row, c2: n.ref.col, r2: n.ref.row };
    if (n?.k === 'cols') { const r2 = sheet.size().rows - 1; return { c1: n.a.col, r1: 0, c2: n.b.col, r2 }; }
    throw new Error(`lookup: ${cell} needs a range in its lookup`);
  };
  const x = evaluateIn(sheet, `=${print(found.args[0])}`, cell);
  const t = rng(found.args[1]);
  const exact = found.name === 'XLOOKUP' ? true : found.name === 'MATCH' ? found.args[2] && print(found.args[2]) === '0'
    : found.args[3] && !toBool(evaluateIn(sheet, `=${print(found.args[3])}`, cell));
  const vertical = found.name === 'HLOOKUP' ? false : found.name === 'VLOOKUP' ? true : t.c1 === t.c2;
  const list = vertical ? Array.from({ length: t.r2 - t.r1 + 1 }, (_, i) => addr(t.c1, t.r1 + i)) : Array.from({ length: t.c2 - t.c1 + 1 }, (_, i) => addr(t.c1 + i, t.r1));
  let ret = null;
  if (found.name === 'VLOOKUP' || found.name === 'HLOOKUP') ret = { t, k: Number(evaluateIn(sheet, `=${print(found.args[2])}`, cell)) };
  if (found.name === 'XLOOKUP') ret = { r: rng(found.args[2]) };
  return { name: found.name, x, list, exact, vertical, ret };
}

/** The recorder's actions. Each changes the state and pushes snapshots into out. */
export const ACTIONS = {
  select(st, a, out) { select(st, a.select); out.push(snap(st)); },
  type(st, a, out) {
    const cell = a.in;
    if (!parseRef(cell)) throw new Error(`type: bad cell ${cell}`);
    st.ov.sel = cell;
    st.ov.arrows = [];
    st.ov.trk = null;
    const pieces = typingPieces(String(a.type));
    for (const p of pieces) { st.ov.bar = { cell, text: p, typing: true }; out.push(snap(st, { ms: TYPE_MS })); }
    const before = snap(st);
    st.sheet.put(cell, a.type);
    select(st, cell);
    if (a.arrows !== false) st.ov.arrows = precedentArrows(st, cell);
    const after = snap(st);
    const flash = changedCells(before, after);
    out.push(flash.length ? { ...after, flash } : after);
  },
  fill(st, a, out) {
    const g = parseRange(a.fill);
    if (!g) throw new Error(`fill: bad range ${a.fill}`);
    const src = addr(g.c1, g.r1);
    const raw = st.sheet.input(src);
    st.ov.arrows = [];
    st.ov.trk = null;
    select(st, src);
    out.push(snap(st));
    for (const cell of cellsIn(g).slice(1)) {
      const r = parseRef(cell);
      st.sheet.put(cell, isFormula(raw) ? shiftFormula(raw, r.row - g.r1, r.col - g.c1) : raw);
      const f = st.sheet.fmt.get(src);
      if (f) st.sheet.fmt.set(cell, f);
      st.ov.fill = `${src}:${cell}`;
      out.push(snap(st, { flash: [cell], ms: 550 }));
    }
    st.ov.fill = null;
    select(st, a.fill);
    out.push(snap(st));
  },
  f4(st, a, out) {
    const cell = a.f4;
    const want = parseRef(a.ref);
    select(st, cell);
    for (let k = 0; k < (a.presses || 1); k += 1) {
      const f = st.sheet.formula(cell);
      const tok = tokenize(f).find((t) => t.t === 'ref' && t.ref.col === want.col && t.ref.row === want.row);
      if (!tok) throw new Error(`f4: ${a.ref} is not in ${cell}'s formula ${f}`);
      st.sheet.put(cell, replaceRefAt(f, tok.s, cycleRef));
      select(st, cell);
      st.ov.key = 'F4';
      out.push(snap(st));
    }
    st.ov.key = null;
  },
  arrows(st, a, out) { select(st, a.arrows); st.ov.arrows = precedentArrows(st, a.arrows); out.push(snap(st)); },
  explain(st, a, out) {
    const cell = a.explain;
    const f = st.sheet.formula(cell);
    if (!f) throw new Error(`explain: ${cell} has no formula`);
    select(st, cell);
    const lines = explain(st.sheet, f, cell);
    const shown = st.sheet.text(cell);
    const last = lines[lines.length - 1];
    const result = `=${shown}` !== last && `="${shown}"` !== last ? shown : null;
    for (let at = 0; at < lines.length; at += 1) { st.ov.trk = { cell, lines, at, ...(result ? { shows: result } : {}) }; out.push(snap(st, { ms: 1000 })); }
  },
  set(st, a, out) {
    const before = snap(st);
    st.sheet.put(a.set, a.value);
    select(st, a.set);
    const after = snap(st);
    out.push({ ...after, flash: changedCells(before, after) });
  },
  mark(st, a, out) {
    st.ov.marks = st.ov.marks || {};
    for (const c of cellsIn(a.mark)) { if (a.as) st.ov.marks[c] = a.as; else delete st.ov.marks[c]; }
    if (a.oneByOne) {
      // marks appear one cell at a time
      const cells = cellsIn(a.mark);
      for (const c of cells) delete st.ov.marks[c];
      for (const c of cells) { st.ov.marks[c] = a.as; out.push(snap(st, { ms: 450 })); }
    } else out.push(snap(st));
  },
  clear(st, a, out) {
    const what = a.clear === true ? ['arrows', 'marks', 'trk', 'sel', 'bar', 'fill', 'head', 'key', 'cf'] : [].concat(a.clear);
    for (const w of what) st.ov[w] = ['marks', 'cf'].includes(w) ? {} : w === 'arrows' ? [] : null;
    out.push(snap(st));
  },
  sort(st, a, out) {
    const g = parseRange(a.sort);
    const by = colIndex(a.by);
    st.ov.sel = rangeText({ c1: by, r1: g.r1, c2: by, r2: g.r2 });
    st.ov.bar = null;
    out.push(snap(st));
    const rows = [];
    for (let r = g.r1; r <= g.r2; r += 1) rows.push({ r, key: st.sheet.value(addr(by, r)), cells: Array.from({ length: g.c2 - g.c1 + 1 }, (_, j) => st.sheet.input(addr(g.c1 + j, r))) });
    const sorted = [...rows].sort((x, y) => {
      const xa = x.key === null || x.key === undefined; const ya = y.key === null || y.key === undefined;
      if (xa || ya) return xa - ya || x.r - y.r; // empty cells always go last
      const c = typeof x.key === typeof y.key ? (x.key < y.key ? -1 : x.key > y.key ? 1 : 0) : (typeof x.key === 'number' ? -1 : 1);
      const lc = typeof x.key === 'string' && typeof y.key === 'string' ? x.key.toLowerCase().localeCompare(y.key.toLowerCase()) : c;
      return (a.desc ? -lc : lc) || x.r - y.r;
    });
    const moved = [];
    sorted.forEach((row, i) => {
      const to = g.r1 + i;
      row.cells.forEach((v, j) => st.sheet.put(addr(g.c1 + j, to), isFormula(v) ? shiftFormula(v, to - row.r, 0) : v ?? null));
      if (row.r !== to) moved.push(...Array.from({ length: g.c2 - g.c1 + 1 }, (_, j) => addr(g.c1 + j, to)));
    });
    out.push(snap(st, { flash: moved }));
  },
  filter(st, a, out) {
    const g = parseRange(a.filter);
    const col = colIndex(a.col);
    st.ov.head = { range: rangeText({ c1: g.c1, r1: g.r1, c2: g.c2, r2: g.r1 }), col: colName(col) };
    st.ov.sel = null; st.ov.bar = null;
    out.push(snap(st));
    const test = criterion(a.rule);
    st.ov.hide = [];
    for (let r = g.r1 + 1; r <= g.r2; r += 1) if (!test(st.sheet.value(addr(col, r)))) st.ov.hide.push(r + 1);
    out.push(snap(st));
  },
  unfilter(st, a, out) { st.ov.hide = []; st.ov.head = null; out.push(snap(st)); },
  freeze(st, a, out) { st.ov.freeze = a.freeze; out.push(snap(st)); },
  scroll(st, a, out) { st.ov.top = a.scroll; out.push(snap(st)); },
  format(st, a, out) {
    const before = snap(st);
    st.sheet.setFormat(a.format, a.fmt);
    st.ov.sel = a.format; st.ov.bar = null;
    const after = snap(st);
    out.push({ ...after, flash: changedCells(before, after) });
  },
  style(st, a, out) {
    st.ov.st = st.ov.st || {};
    for (const c of cellsIn(a.style)) { if (a.as) st.ov.st[c] = a.as; else delete st.ov.st[c]; }
    out.push(snap(st));
  },
  cf(st, a, out) {
    const g = parseRange(a.cf);
    st.ov.cf = st.ov.cf || {};
    st.ov.sel = a.cf; st.ov.bar = null;
    out.push(snap(st));
    const test = a.rule !== undefined ? criterion(a.rule) : null;
    for (const cell of cellsIn(g)) {
      const r = parseRef(cell);
      let hit;
      if (test) hit = test(st.sheet.value(cell));
      else {
        const v = evaluateIn(st.sheet, shiftFormula(a.formula, r.row - g.r1, r.col - g.c1), cell);
        hit = !isErr(v) && !isArr(v) && toBool(v) === true;
      }
      if (hit) { st.ov.cf[cell] = a.as || 'good'; out.push(snap(st, { ms: 450 })); }
    }
  },
  lookup(st, a, out) {
    const cell = a.lookup;
    const L = lookupCall(st.sheet, cell);
    select(st, cell);
    st.ov.arrows = [];
    st.ov.marks = {};
    out.push(snap(st));
    const value = st.sheet.value(cell);
    const vals = L.list.map((c) => st.sheet.value(c));
    const same = (v) => (typeof v === 'string' && typeof L.x === 'string' ? v.toLowerCase() === L.x.toLowerCase() : v === L.x);
    let hit = L.exact ? vals.findIndex(same) : -1;
    if (!L.exact) vals.forEach((v, i) => { if (typeof v === typeof L.x && v <= L.x) hit = i; });
    const last = hit >= 0 ? (L.exact ? hit : Math.min(hit + 1, L.list.length - 1)) : L.list.length - 1;
    for (let i = 0; i <= last; i += 1) {
      st.ov.marks = Object.fromEntries(L.list.slice(0, i).map((c) => [c, 'dim']));
      st.ov.marks[L.list[i]] = 'scan';
      out.push(snap(st, { ms: 500 }));
    }
    if (hit < 0 || isErr(value)) {
      st.ov.marks = Object.fromEntries(L.list.map((c) => [c, 'miss']));
      out.push(snap(st));
      return;
    }
    st.ov.marks = { [L.list[hit]]: 'match' };
    let from = null;
    if (L.ret?.t) from = L.vertical ? addr(L.ret.t.c1 + L.ret.k - 1, parseRef(L.list[hit]).row) : addr(parseRef(L.list[hit]).col, L.ret.t.r1 + L.ret.k - 1);
    if (L.ret?.r) from = L.vertical ? addr(L.ret.r.c1, L.ret.r.r1 + hit) : addr(L.ret.r.c1 + hit, L.ret.r.r1);
    if (from) { st.ov.marks[from] = 'lit'; st.ov.arrows = [[from, cell, 0]]; }
    out.push(snap(st));
  },
  key(st, a, out) { st.ov.key = a.key; out.push(snap(st)); },
  wait(st, a, out) { out.push(snap(st, { ms: a.wait * 1000 })); },
};

/** E3 (pivot tables, charts) adds its own actions here. */
export function registerAction(name, fn) { ACTIONS[name] = fn; }

/** Which action an action object is: the first of its keys that is an action name. */
export function actionOf(a) {
  const k = Object.keys(a).find((x) => ACTIONS[x]);
  if (!k) throw new Error(`unknown action ${JSON.stringify(a)}`);
  return k;
}

/** A fresh recording state on the lesson's sheet. */
export const startState = (spec) => ({ sheet: makeSheet(spec), ov: { marks: {}, cf: {}, arrows: [] } });

/** Play actions on the state; returns their snapshots. */
export function play(st, actions, where = 'actions') {
  const out = [];
  for (const a of actions || []) {
    const k = actionOf(a);
    try { ACTIONS[k](st, a, out); } catch (e) { throw new Error(`${where}: ${k}: ${e.message}`); }
  }
  return out;
}
