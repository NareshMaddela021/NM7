// nm7 Courses, Excel for data analysts: the recorder actions chapters 5 to 8 add (E2), registered with registerAction()
// so recorder.js stays as it is. Plain module (explicit .js imports) for the node script; lib/excel/steps.js loads it.
//   dropdown  { dropdown: cell, list: range | [items], pick?: value, typed?: text }
//             a drop-down list (Data validation) opens under the cell; pick puts a value from the list in the cell,
//             typed tries a value that is not in the list and is stopped (the cell keeps what it had).
//             The list is drawn by the "list" view (pages/me/courses/ExcelListView.jsx).
//   dedupe    { dedupe: range with its header row, by?: [column letters] (default every column) }
//             Remove duplicates: rows that repeat an earlier row (case does not matter) are marked, then removed and the
//             rows under them move up, the first one is kept.
//   split     { split: range of one column (no header), by: delimiter, into?: column letter (default the same) }
//             Text to columns: each cell is cut at the delimiter into the cells to its right; number-like parts become
//             numbers.
//   erase     { erase: range }  the cells are emptied (Delete), in one moment.
//   insertCol { insertCol: column letter, header?: text, values?: [values from row 2] }
//             Insert a column: every cell from that column on moves one column right and every formula's references
//             move with it ($ or not, like Excel), but a number typed inside a formula (VLOOKUP's 4) stays as it was.
import { registerAction, snap } from './recorder.js';
import { tokenize } from './formula.js';
import { addr, cellsIn, colIndex, colName, parseRange, parseRef, refText } from './refs.js';

const listItems = (st, list) => (Array.isArray(list) ? list.map(String) : cellsIn(list).map((c) => st.sheet.text(c)).filter((t) => t !== ''));
const withoutLists = (st) => (st.ov.views || []).filter((v) => v.kind !== 'list');

function dropdown(st, a, out) {
  const cell = a.dropdown;
  if (!parseRef(cell)) throw new Error(`bad cell ${cell}`);
  const items = listItems(st, a.list);
  if (!items.length) throw new Error(`the list for ${cell} is empty`);
  const fx = st.sheet.formula(cell);
  st.ov.sel = cell;
  st.ov.bar = { cell, text: fx ?? st.sheet.text(cell) };
  st.ov.arrows = [];
  const base = withoutLists(st);
  const view = { kind: 'list', cell, items };
  if (!Array.isArray(a.list)) view.from = a.list;
  st.ov.views = [...base, view];
  out.push(snap(st));
  if (a.typed !== undefined) {
    st.ov.bar = { cell, text: String(a.typed), typing: true };
    st.ov.views = [...base, { ...view, bad: String(a.typed) }];
    out.push(snap(st));
    st.ov.bar = { cell, text: fx ?? st.sheet.text(cell) };
    st.ov.marks = { ...(st.ov.marks || {}), [cell]: 'bad' };
    out.push(snap(st));
    return;
  }
  if (a.pick === undefined) return;
  const at = items.findIndex((x) => x.toLowerCase() === String(a.pick).toLowerCase());
  if (at < 0) throw new Error(`${a.pick} is not in the list for ${cell}`);
  st.ov.views = [...base, { ...view, at }];
  out.push(snap(st, { ms: 600 }));
  const before = snap(st);
  st.sheet.put(cell, a.pick);
  st.ov.views = base;
  st.ov.bar = { cell, text: st.sheet.text(cell) };
  const after = snap(st);
  const flash = [];
  after.g.forEach((row, r) => row.forEach((t, c) => { if ((before.g[r]?.[c] ?? '') !== t) flash.push(addr(c, r)); }));
  out.push({ ...after, flash });
}

function dedupe(st, a, out) {
  const g = parseRange(a.dedupe);
  if (!g) throw new Error(`bad range ${a.dedupe}`);
  const cols = a.by ? a.by.map(colIndex) : Array.from({ length: g.c2 - g.c1 + 1 }, (_, j) => g.c1 + j);
  st.ov.sel = a.dedupe; st.ov.bar = null; st.ov.arrows = [];
  st.ov.marks = {};
  out.push(snap(st));
  const keyOf = (r) => JSON.stringify(cols.map((c) => { const v = st.sheet.value(addr(c, r)); return typeof v === 'string' ? v.toLowerCase() : v ?? null; }));
  const seen = new Set();
  const drop = [];
  for (let r = g.r1 + 1; r <= g.r2; r += 1) { const k = keyOf(r); if (seen.has(k)) drop.push(r); else seen.add(k); }
  const rowCells = (r) => Array.from({ length: g.c2 - g.c1 + 1 }, (_, j) => addr(g.c1 + j, r));
  for (const r of drop) { for (const c of rowCells(r)) st.ov.marks[c] = 'bad'; out.push(snap(st, { ms: 600 })); }
  if (!drop.length) return;
  const keep = [];
  for (let r = g.r1 + 1; r <= g.r2; r += 1) if (!drop.includes(r)) keep.push(rowCells(r).map((c) => st.sheet.input(c)));
  for (let r = g.r1 + 1; r <= g.r2; r += 1) {
    const vals = keep[r - g.r1 - 1];
    rowCells(r).forEach((c, j) => st.sheet.put(c, vals ? vals[j] ?? null : null));
  }
  st.ov.marks = {};
  st.ov.sel = rangeOf(g.c1, g.r1, g.c2, g.r1 + keep.length);
  out.push(snap(st));
}
const rangeOf = (c1, r1, c2, r2) => `${addr(c1, r1)}:${addr(c2, r2)}`;

function split(st, a, out) {
  const g = parseRange(a.split);
  if (!g || g.c1 !== g.c2) throw new Error(`split needs one column, not ${a.split}`);
  if (!a.by) throw new Error('split needs a delimiter (by)');
  const into = a.into ? colIndex(a.into) : g.c1;
  st.ov.sel = a.split; st.ov.bar = null; st.ov.arrows = [];
  out.push(snap(st));
  for (const cell of cellsIn(g)) {
    const r = parseRef(cell).row;
    const parts = String(st.sheet.text(cell)).split(a.by);
    const changed = [];
    parts.forEach((p, j) => {
      const t = p.trim();
      const to = addr(into + j, r);
      st.sheet.put(to, t !== '' && Number.isFinite(Number(t)) ? Number(t) : t);
      changed.push(to);
    });
    st.ov.sel = cell;
    out.push(snap(st, { flash: changed, ms: 550 }));
  }
  st.ov.sel = rangeOf(into, g.r1, into + 1, g.r2);
  out.push(snap(st));
}

/** A formula with every reference at or right of column `at` moved one column right. */
function shiftCols(f, at) {
  let out = f;
  for (const t of tokenize(f).reverse()) {
    let text = null;
    if (t.t === 'ref' && t.ref.col >= at) text = refText({ ...t.ref, col: t.ref.col + 1 });
    if (t.t === 'cols') {
      const c = (x) => `${x.abs ? '$' : ''}${colName(x.col >= at ? x.col + 1 : x.col)}`;
      text = `${c(t.a)}:${c(t.b)}`;
    }
    if (text !== null) out = out.slice(0, t.s) + text + out.slice(t.e);
  }
  return out;
}

function insertCol(st, a, out) {
  const at = colIndex(a.insertCol);
  const { rows, cols } = st.sheet.size();
  st.ov.sel = `${a.insertCol}1:${a.insertCol}${Math.max(rows, 1)}`; st.ov.bar = null; st.ov.arrows = []; st.ov.trk = null;
  out.push(snap(st));
  for (let c = cols - 1; c >= 0; c -= 1) {
    for (let r = 0; r < rows; r += 1) {
      const from = addr(c, r);
      const v = st.sheet.input(from);
      const f = st.sheet.fmt.get(from);
      const moved = typeof v === 'string' && v.startsWith('=') ? shiftCols(v, at) : v;
      if (c >= at) {
        const to = addr(c + 1, r);
        st.sheet.put(to, typeof moved === 'string' && !moved.startsWith('=') ? `'${moved}` : moved ?? null);
        if (f) st.sheet.fmt.set(to, f); else st.sheet.fmt.delete(to);
        st.sheet.put(from, null);
        st.sheet.fmt.delete(from);
      } else if (moved !== v) st.sheet.put(from, moved);
    }
  }
  const added = [];
  if (a.header !== undefined) { st.sheet.put(addr(at, 0), a.header); added.push(addr(at, 0)); }
  (a.values || []).forEach((v, k) => { st.sheet.put(addr(at, k + 1), v); added.push(addr(at, k + 1)); });
  out.push(snap(st, { flash: added }));
}

function erase(st, a, out) {
  const cells = cellsIn(a.erase);
  st.ov.sel = a.erase; st.ov.bar = null; st.ov.arrows = []; st.ov.trk = null;
  for (const c of cells) st.sheet.put(c, null);
  out.push(snap(st, { flash: cells }));
}

registerAction('dropdown', dropdown);
registerAction('erase', erase);
registerAction('insertCol', insertCol);
registerAction('dedupe', dedupe);
registerAction('split', split);
