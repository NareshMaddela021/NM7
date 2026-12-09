// nm7 Courses, Excel for data analysts (E3): the recorder actions of chapters 9 to 11, added with registerAction()
// (lib/excel/recorder.js). They work on the same engine sheet and put extra pictures into the snapshot
// (snapshot.views: [{ kind, ... }], drawn under the sheet by the views in pages/me/courses/excelViews.js):
//   pivot      { pivot: "A1:D13", rows, cols?, values, agg: sum | count | average, at: "G1", filter?, group?, show?,
//                fmt?, drop: true }   the source rows drop into one bucket per row label one by one, then the pivot
//                table is written into the sheet at `at` (values, like a real pivot table) with its Grand Total
//   pivotSet   { pivotSet: { filter?, slicer?, group?, show?, cols?, rows?, values?, agg? } }   change the pivot and
//                lay it out again (a slicer, % of grand total, grouping dates)
//   pivotRefresh  true   lay the pivot out again from the data as it is now (a pivot does not follow its data until
//                refreshed, which is the lesson's trap)
//   chart      { chart: "A1:C7", type: column | bar | line | pie | combo, title, id?, line?: [series], right?: true }
//                the chart draws itself point by point from the range (first column labels, first row series names)
//   redraw     true   every chart, KPI card and sparkline reads its range again (charts follow their data)
//   spark      { spark: "B2:E5", in: "F2:F5", type?: line | column, by?: col }   one small chart per row (or per
//                column with by: col)
//   kpi        { kpi: [{ label, cell }], id? }   dashboard number cards that show what a cell shows
//   goalSeek   { goalSeek: "B6", to: 0, by: "B2", digits?: 0 }   Goal Seek: tries values in `by` until `goalSeek`
//                shows `to`; every try is a frame
//   unview     true | kind | id   take views away
// Everything a view shows is worked out here from the engine, so the lesson test (excelLessons.test.js) checks it.
import { registerAction, snap } from './recorder.js';
import { addr, cellsIn, parseRange, parseRef, rangeText } from './refs.js';
import { MONTHS, formatValue, fromSerial, isErr, roundHalf, tidy } from './values.js';

const MONTH3 = MONTHS.map((m) => m.slice(0, 3));
const AGG_NAME = { sum: 'Sum', count: 'Count', average: 'Average' };
const lower = (v) => (typeof v === 'string' ? v.toLowerCase() : v);
const num = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);

/* ---------- pivot tables ---------- */

/** The source table: { g, head: [names], cols: [sheet column], rows: [sheet row index] } (empty rows left out). */
function source(sheet, range) {
  const g = parseRange(range);
  if (!g) throw new Error(`pivot: bad range ${range}`);
  const head = [];
  const cols = [];
  for (let c = g.c1; c <= g.c2; c += 1) { head.push(String(sheet.value(addr(c, g.r1)) ?? '')); cols.push(c); }
  const rows = [];
  for (let r = g.r1 + 1; r <= g.r2; r += 1) if (cols.some((c) => sheet.value(addr(c, r)) !== null && sheet.value(addr(c, r)) !== undefined)) rows.push(r);
  return { g, head, cols, rows };
}

function fieldCol(src, name) {
  const k = src.head.findIndex((h) => h.toLowerCase() === String(name).toLowerCase());
  if (k < 0) throw new Error(`pivot: no field ${name} in ${src.head.join(', ')}`);
  return src.cols[k];
}

/** A row's label for a field, grouped by month, quarter or year when asked (dates are serial numbers). */
function labelOf(v, group) {
  if (!group || typeof v !== 'number') return v ?? '(blank)';
  const d = fromSerial(v);
  if (group === 'month') return MONTH3[d.m - 1];
  if (group === 'quarter') return `Qtr${Math.ceil(d.m / 3)}`;
  if (group === 'year') return d.y;
  throw new Error(`pivot: unknown group ${group}`);
}

/** Row labels in a pivot's order: months and quarters in calendar order, numbers up, text A to Z. */
function orderKeys(keys, group) {
  const rank = (k) => (group === 'month' ? MONTH3.indexOf(k) : null);
  return [...keys].sort((a, b) => {
    if (group === 'month') return rank(a) - rank(b);
    if (typeof a === 'number' && typeof b === 'number') return a - b;
    if (typeof a === 'number') return -1;
    if (typeof b === 'number') return 1;
    return String(a).toLowerCase().localeCompare(String(b).toLowerCase());
  });
}

const aggregate = (list, agg) => {
  if (agg === 'count') return list.length;
  const nums = list.map(num).filter((x) => x !== null);
  const sum = tidy(nums.reduce((a, b) => a + b, 0));
  if (agg === 'average') return nums.length ? tidy(sum / nums.length) : 0;
  return sum;
};

/** Which source rows a pivot keeps (its filter or slicer). */
function kept(sheet, src, spec) {
  if (!spec.filter) return src.rows;
  const col = fieldCol(src, spec.filter.field);
  const keep = new Set(spec.filter.keep.map(lower));
  return src.rows.filter((r) => keep.has(lower(sheet.value(addr(col, r)))));
}

/** The pivot worked out: { rowKeys, colKeys, cell(rowKey, colKey), total, rowTotal(k), colTotal(k), label }. */
function compute(sheet, spec) {
  const src = source(sheet, spec.pivot);
  const agg = spec.agg || 'sum';
  if (!AGG_NAME[agg]) throw new Error(`pivot: unknown agg ${agg}`);
  const rc = fieldCol(src, spec.rows);
  const cc = spec.cols ? fieldCol(src, spec.cols) : null;
  const vc = fieldCol(src, spec.values);
  const rows = kept(sheet, src, spec);
  const by = new Map();
  const add = (key, v) => { if (!by.has(key)) by.set(key, []); by.get(key).push(v); };
  const rk = new Set(); const ck = new Set();
  const key = (r) => ({ r: labelOf(sheet.value(addr(rc, r)), spec.group), c: cc === null ? null : labelOf(sheet.value(addr(cc, r)), spec.colGroup) });
  for (const r of rows) {
    const k = key(r);
    const v = sheet.value(addr(vc, r));
    rk.add(k.r); if (cc !== null) ck.add(k.c);
    add(JSON.stringify([k.r, k.c]), v); add(JSON.stringify([k.r, '*']), v); add(JSON.stringify(['*', k.c]), v); add('all', v);
  }
  const val = (id) => aggregate(by.get(id) || [], agg);
  return {
    src, rc, rows, key, agg,
    rowKeys: orderKeys(rk, spec.group),
    colKeys: cc === null ? [] : orderKeys(ck, spec.colGroup),
    cell: (r, c) => val(JSON.stringify([r, c])),
    has: (r, c) => by.has(JSON.stringify([r, c])),
    rowTotal: (r) => val(JSON.stringify([r, '*'])),
    colTotal: (c) => val(JSON.stringify(['*', c])),
    total: val('all'),
    label: `${AGG_NAME[agg]} of ${spec.values}`,
  };
}

/** The view's field wells (what sits in Filters, Rows, Columns and Values). */
function wells(spec) {
  const group = { month: 'Months', quarter: 'Quarters', year: 'Years' }[spec.group];
  return {
    filter: spec.filter && !spec.slicer ? `${spec.filter.field}: ${spec.filter.keep.join(', ')}` : null,
    rows: group ? `${spec.rows} (${group})` : spec.rows,
    cols: spec.cols || null,
    values: `${AGG_NAME[spec.agg || 'sum']} of ${spec.values}${spec.show === 'pct' ? ' (% of Grand Total)' : ''}`,
  };
}

/** The slicer buttons: every item of the field in the source, on when kept. */
function slicerOf(sheet, spec) {
  if (!spec.slicer || !spec.filter) return null;
  const src = source(sheet, spec.pivot);
  const col = fieldCol(src, spec.filter.field);
  const items = orderKeys(new Set(src.rows.map((r) => sheet.value(addr(col, r)))));
  const keep = new Set(spec.filter.keep.map(lower));
  return { field: spec.filter.field, items: items.map((t) => ({ t: String(t), on: keep.has(lower(t)) })) };
}

/** Empty the cells the pivot filled last time (values, formats and styles). */
function wipe(st) {
  const out = st.ov.pivot?.out;
  if (!out) return;
  for (const c of cellsIn(out)) { st.sheet.put(c, null); st.sheet.setFormat(c, null); if (st.ov.st) delete st.ov.st[c]; }
}

/** Write the pivot table into the sheet at spec.at: header, one row per label, Grand Total. */
function layOut(st, spec) {
  const p = compute(st.sheet, spec);
  wipe(st);
  const at = parseRef(spec.at);
  if (!at) throw new Error(`pivot: bad cell ${spec.at}`);
  const pct = spec.show === 'pct';
  const fmt = pct ? '0.0%' : spec.fmt || null;
  const show = (v) => (pct ? (p.total ? tidy(v / p.total) : 0) : v);
  const put = (c, r, v, f) => { const a = addr(at.col + c, at.row + r); st.sheet.put(a, v); if (f) st.sheet.setFormat(a, f); };
  const labelFmt = st.sheet.fmt.get(addr(p.rc, p.src.g.r1 + 1)) || null; // dates keep their date format
  const head = [spec.group ? `${spec.rows} (${{ month: 'Months', quarter: 'Quarters', year: 'Years' }[spec.group]})` : spec.rows];
  if (p.colKeys.length) head.push(...p.colKeys.map(String), 'Grand Total'); else head.push(p.label);
  head.forEach((h, c) => put(c, 0, String(h)));
  p.rowKeys.forEach((k, i) => {
    put(0, i + 1, typeof k === 'number' ? k : String(k), spec.group ? null : labelFmt);
    if (p.colKeys.length) {
      p.colKeys.forEach((ck, j) => put(j + 1, i + 1, p.has(k, ck) ? show(p.cell(k, ck)) : null, fmt)); // an empty pair stays blank
      put(p.colKeys.length + 1, i + 1, show(p.rowTotal(k)), fmt);
    } else put(1, i + 1, show(p.rowTotal(k)), fmt);
  });
  const last = p.rowKeys.length + 1;
  put(0, last, 'Grand Total');
  if (p.colKeys.length) {
    p.colKeys.forEach((ck, j) => put(j + 1, last, show(p.colTotal(ck)), fmt));
    put(p.colKeys.length + 1, last, show(p.total), fmt);
  } else put(1, last, show(p.total), fmt);
  const w = head.length;
  st.ov.st = st.ov.st || {};
  for (let c = 0; c < w; c += 1) { st.ov.st[addr(at.col + c, at.row)] = 'head'; st.ov.st[addr(at.col + c, at.row + last)] = 'bold'; }
  const out = rangeText({ c1: at.col, r1: at.row, c2: at.col + w - 1, r2: at.row + last });
  st.ov.pivot = { spec, out };
  return { p, out };
}

const pivotView = (st, extra = {}) => {
  const spec = st.ov.pivot.spec;
  const v = { kind: 'pivot', id: 'pivot', src: spec.pivot, at: spec.at, wells: wells(spec), ...extra };
  const s = slicerOf(st.sheet, spec);
  if (s) v.slicer = s;
  return v;
};

function setView(st, v) {
  const id = v.id || v.kind;
  const list = (st.ov.views || []).filter((x) => (x.id || x.kind) !== id);
  st.ov.views = [...list, v];
}

const changed = (before, after) => {
  const out = [];
  for (let r = 0; r < after.g.length; r += 1) for (let c = 0; c < after.g[r].length; c += 1) if ((before.g[r]?.[c] ?? '') !== after.g[r][c]) out.push(addr(c, r));
  return out;
};

/** A bucket's running value as the pivot will show it, and a bucket's label (dates in their date format). */
const valueText = (spec, v) => formatValue(spec.agg === 'average' && !spec.fmt ? roundHalf(v, 2) : tidy(v), spec.fmt || null);
const keyText = (sheet, p, spec, k) => (typeof k === 'number' && !spec.group ? formatValue(k, sheet.fmt.get(addr(p.rc, p.src.g.r1 + 1)) || null) : String(k));

registerAction('pivot', (st, a, out) => {
  const spec = { ...a, agg: a.agg || 'sum' };
  delete spec.drop;
  st.ov.sel = null; st.ov.bar = null; st.ov.arrows = []; st.ov.trk = null;
  st.ov.pivot = { spec, out: st.ov.pivot?.out };
  const p = compute(st.sheet, spec);
  const srcCells = cellsIn(rangeText({ c1: p.src.g.c1, r1: p.src.g.r1 + 1, c2: p.src.g.c2, r2: p.src.g.r2 }));
  const marks = { ...st.ov.marks };
  // the field list: Rows, Values (and Filters, Columns) filled in, the buckets still empty
  const buckets = p.rowKeys.map((k) => ({ k: keyText(st.sheet, p, spec, k), n: 0, v: valueText(spec, 0) }));
  setView(st, pivotView(st, { buckets }));
  st.ov.marks = { ...marks, ...Object.fromEntries(srcCells.map((c) => [c, 'dim'])) };
  const keep = new Set(p.rows);
  for (const r of p.src.rows) if (keep.has(r)) for (let c = p.src.g.c1; c <= p.src.g.c2; c += 1) delete st.ov.marks[addr(c, r)];
  out.push(snap(st));
  if (a.drop !== false) {
    const vc = fieldCol(p.src, spec.values);
    const lists = new Map(p.rowKeys.map((k) => [keyText(st.sheet, p, spec, k), []]));
    for (const r of p.rows) {
      const k = keyText(st.sheet, p, spec, p.key(r).r);
      lists.get(k).push(st.sheet.value(addr(vc, r)));
      for (let c = p.src.g.c1; c <= p.src.g.c2; c += 1) st.ov.marks[addr(c, r)] = 'scan';
      const now = buckets.map((b) => (b.k === k ? { ...b, n: lists.get(k).length, v: valueText(spec, aggregate(lists.get(k), p.agg)) } : b));
      buckets.splice(0, buckets.length, ...now);
      setView(st, pivotView(st, { buckets: buckets.map((b) => ({ ...b })), drop: { row: r + 1, k } }));
      out.push(snap(st, { ms: 600 }));
      for (let c = p.src.g.c1; c <= p.src.g.c2; c += 1) st.ov.marks[addr(c, r)] = 'dim';
    }
  }
  st.ov.marks = marks;
  const before = snap(st);
  layOut(st, spec);
  const fin = p.rowKeys.map((k) => ({ k: keyText(st.sheet, p, spec, k), n: p.rows.filter((r) => p.key(r).r === k).length, v: valueText(spec, p.rowTotal(k)) }));
  setView(st, pivotView(st, { buckets: fin, done: true }));
  const after = snap(st);
  out.push({ ...after, flash: changed(before, after) });
});

function rePivot(st, out, patch) {
  if (!st.ov.pivot?.spec) throw new Error('make a pivot first');
  const spec = { ...st.ov.pivot.spec, ...patch };
  for (const k of Object.keys(patch)) if (patch[k] === null) delete spec[k];
  if (spec.filter && !Array.isArray(spec.filter.keep)) throw new Error('filter needs { field, keep: [...] }');
  st.ov.sel = null; st.ov.bar = null;
  const before = snap(st);
  layOut(st, spec);
  setView(st, pivotView(st));
  const after = snap(st);
  out.push({ ...after, flash: changed(before, after) });
}

registerAction('pivotSet', (st, a, out) => rePivot(st, out, a.pivotSet || {}));
registerAction('pivotRefresh', (st, a, out) => rePivot(st, out, {}));

/* ---------- charts, sparklines and dashboard cards ---------- */

/** A chart's data from its range: labels (first column), series (first row names, numbers below). */
function chartData(sheet, range, type) {
  const g = parseRange(range);
  if (!g || g.c2 <= g.c1) throw new Error(`chart: ${range} needs a label column and at least one number column`);
  const labels = [];
  for (let r = g.r1 + 1; r <= g.r2; r += 1) labels.push(sheet.text(addr(g.c1, r)));
  const series = [];
  for (let c = g.c1 + 1; c <= g.c2; c += 1) {
    const values = [];
    const texts = [];
    for (let r = g.r1 + 1; r <= g.r2; r += 1) {
      const v = sheet.value(addr(c, r));
      if (isErr(v)) throw new Error(`chart: ${addr(c, r)} is an error`);
      values.push(num(v) ?? 0);
      texts.push(sheet.text(addr(c, r)));
    }
    series.push({ name: sheet.text(addr(c, g.r1)), values, texts });
  }
  if (type === 'pie' && series[0].values.some((v) => v < 0)) throw new Error('chart: a pie cannot show negative numbers');
  return { labels, series };
}

function chartView(sheet, a, drawn) {
  const { labels, series } = chartData(sheet, a.range, a.type);
  const line = new Set((a.line || []).map((x) => String(x).toLowerCase()));
  const s = series.map((x, k) => ({ ...x, as: a.type === 'combo' ? (line.has(x.name.toLowerCase()) ? 'line' : 'column') : a.type, axis: a.type === 'combo' && a.right && line.has(x.name.toLowerCase()) ? 'right' : 'left', c: k }));
  return { kind: 'chart', id: a.id, type: a.type, title: a.title, range: a.range, ...(a.line ? { line: a.line } : {}), ...(a.right ? { right: true } : {}), labels, series: a.type === 'pie' ? s.slice(0, 1) : s, drawn: Math.min(drawn, labels.length) };
}

const CHART_TYPES = ['column', 'bar', 'line', 'pie', 'combo'];

registerAction('chart', (st, a, out) => {
  const type = a.type || 'column';
  if (!CHART_TYPES.includes(type)) throw new Error(`chart: unknown type ${type}`);
  const spec = { range: a.chart, type, title: a.title || '', id: a.id || 'chart', line: a.line, right: !!a.right };
  st.ov.sel = a.chart; st.ov.bar = null; st.ov.arrows = []; st.ov.trk = null;
  const n = chartView(st.sheet, spec, 0).labels.length;
  if (a.draw === false) { setView(st, chartView(st.sheet, spec, n)); out.push(snap(st)); return; }
  setView(st, chartView(st.sheet, spec, 0));
  out.push(snap(st));
  for (let k = 1; k <= n; k += 1) { setView(st, chartView(st.sheet, spec, k)); out.push(snap(st, { ms: 400 })); }
});

function sparkView(sheet, a) {
  const g = parseRange(a.range);
  const to = cellsIn(a.in);
  const byCol = a.by === 'col';
  const rows = [];
  const count = byCol ? g.c2 - g.c1 + 1 : g.r2 - g.r1 + 1;
  for (let k = 0; k < count; k += 1) {
    const values = [];
    if (byCol) for (let r = g.r1; r <= g.r2; r += 1) values.push(num(sheet.value(addr(g.c1 + k, r))) ?? 0);
    else for (let c = g.c1; c <= g.c2; c += 1) values.push(num(sheet.value(addr(c, g.r1 + k))) ?? 0);
    // the row's name from column A, or the column's name from the row above the range
    const label = byCol ? (g.r1 > 0 ? sheet.text(addr(g.c1 + k, g.r1 - 1)) : '') : (g.c1 > 0 ? sheet.text(addr(0, g.r1 + k)) : '');
    rows.push({ cell: to[k], label, values, hi: values.indexOf(Math.max(...values)), lo: values.indexOf(Math.min(...values)) });
  }
  return { kind: 'spark', id: a.id, type: a.type, range: a.range, in: a.in, ...(byCol ? { by: 'col' } : {}), rows };
}

registerAction('spark', (st, a, out) => {
  const g = parseRange(a.spark);
  const need = a.by === 'col' ? g?.c2 - g?.c1 + 1 : g?.r2 - g?.r1 + 1;
  if (!g || cellsIn(a.in).length !== need) throw new Error(`spark: ${a.in} needs one cell per ${a.by === 'col' ? 'column' : 'row'} of ${a.spark}`);
  const spec = { range: a.spark, in: a.in, type: a.type || 'line', id: a.id || 'spark', by: a.by };
  st.ov.sel = a.in; st.ov.bar = null;
  const full = sparkView(st.sheet, spec);
  for (let k = 1; k <= full.rows.length; k += 1) { setView(st, { ...full, rows: full.rows.slice(0, k) }); out.push(snap(st, { ms: 450 })); }
});

const kpiView = (sheet, a) => ({ kind: 'kpi', id: a.id, cards: a.cards.map((c) => ({ label: c.label, cell: c.cell, v: sheet.text(c.cell) })) });

registerAction('kpi', (st, a, out) => {
  const spec = { id: a.id || 'kpi', cards: a.kpi };
  for (const c of a.kpi) if (!parseRef(c.cell) || !c.label) throw new Error('kpi: each card needs { label, cell }');
  st.ov.sel = null; st.ov.bar = null;
  const full = kpiView(st.sheet, spec);
  for (let k = 1; k <= full.cards.length; k += 1) { setView(st, { ...full, cards: full.cards.slice(0, k) }); out.push(snap(st, { ms: 500 })); }
});

registerAction('redraw', (st, a, out) => {
  st.ov.views = (st.ov.views || []).map((v) => {
    if (v.kind === 'chart') return chartView(st.sheet, v, v.labels.length + 99);
    if (v.kind === 'spark') return sparkView(st.sheet, v);
    if (v.kind === 'kpi') return kpiView(st.sheet, v);
    return v;
  });
  out.push(snap(st));
});

/* ---------- Goal Seek ---------- */

registerAction('goalSeek', (st, a, out) => {
  const set = a.goalSeek; const by = a.by; const to = Number(a.to);
  if (!st.sheet.formula(set)) throw new Error(`goalSeek: ${set} needs a formula`);
  if (st.sheet.formula(by) || num(st.sheet.value(by)) === null) throw new Error(`goalSeek: ${by} must be a typed number`);
  const digits = a.digits ?? 2;
  const f = (x) => { st.sheet.put(by, x); const v = st.sheet.value(set); if (num(v) === null) throw new Error(`goalSeek: ${set} gives ${v?.code || v}`); return v - to; };
  const tries = [];
  const view = (done) => ({ kind: 'goal', id: 'goal', set, to: String(a.to), by, tries: tries.map((t) => ({ ...t })), ...(done ? { done: true } : {}) });
  st.ov.sel = by; st.ov.bar = null; st.ov.arrows = []; st.ov.marks = { ...st.ov.marks, [set]: 'lit' };
  setView(st, view(false));
  out.push(snap(st));
  // secant steps from the value there now (Excel's Goal Seek also tries values and gets closer each time)
  let x0 = st.sheet.value(by); let y0 = f(x0);
  let x1 = x0 === 0 ? 1 : x0 * 1.5; let y1 = f(x1);
  for (let i = 0; i < 60 && Math.abs(y1) > 1e-9; i += 1) {
    if (tries.length < 3) { tries.push({ x: String(roundHalf(x1, digits)), y: st.sheet.text(set) }); setView(st, view(false)); out.push(snap(st, { flash: [by, set], ms: 700 })); }
    if (y1 === y0) throw new Error('goalSeek: the formula does not change with the input');
    const x2 = x1 - (y1 * (x1 - x0)) / (y1 - y0);
    x0 = x1; y0 = y1; x1 = x2; y1 = f(x1);
  }
  const best = roundHalf(x1, digits);
  f(best);
  tries.push({ x: String(best), y: st.sheet.text(set) });
  setView(st, view(true));
  st.ov.marks = { ...st.ov.marks, [set]: 'good' };
  out.push(snap(st, { flash: [by, set] }));
});

registerAction('unview', (st, a, out) => {
  st.ov.views = a.unview === true ? [] : (st.ov.views || []).filter((v) => v.kind !== a.unview && v.id !== a.unview);
  out.push(snap(st));
});
