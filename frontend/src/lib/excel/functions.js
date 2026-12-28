// nm7 spreadsheet engine: the functions the Excel course uses, each written to give what Excel gives (engine.test.js
// checks them against results taken from Excel). A function gets its arguments already worked out (a block for a
// range) unless it is lazy (IF, IFERROR, IFS, CHOOSE, SWITCH: only the branch that is needed is worked out). Inside, a
// bad argument throws its error (#VALUE!, #N/A ...) and the evaluator returns it as the answer.
// Functions on single values (LEFT, ROUND, YEAR ...) also take blocks and answer item by item, like Excel 365.
import {
  ERR, Arr, Lambda, DAYS, MONTHS, compare, formatValue, fromSerial, isArr, isErr, numberFromText, one, roundHalf, serial, tidy,
  toBool, toNum, toStr, weekday1,
} from './values.js';

export const FUNCTIONS = {};

/* ---------- helpers ---------- */

const N = (v) => { const n = toNum(v); if (isErr(n)) throw n; return n; };
const S = (v) => { const s = toStr(v); if (isErr(s)) throw s; return s; };
const B = (v) => { const b = toBool(v); if (isErr(b)) throw b; return b; };
const I = (v) => Math.trunc(N(v));
const noErr = (v) => { if (isErr(v)) throw v; return v; };
const given = (vals, k) => vals.length > k && vals[k] !== null && vals[k] !== undefined;
const asArr = (v) => (isArr(v) ? v : new Arr([[v]]));
const blank = (v) => v === null || v === undefined;

function pick(a, r, c) {
  const rr = a.h === 1 ? 0 : r;
  const cc = a.w === 1 ? 0 : c;
  return rr < a.h && cc < a.w ? a.rows[rr][cc] : ERR['#N/A'];
}

/** Item by item over blocks (single values stay single). */
function broadcast(vals, f) {
  const arrs = vals.filter((v) => isArr(v) && (v.h > 1 || v.w > 1));
  if (!arrs.length) return f(vals.map(one));
  const h = Math.max(...arrs.map((a) => a.h));
  const w = Math.max(...arrs.map((a) => a.w));
  const rows = [];
  for (let r = 0; r < h; r += 1) {
    const row = [];
    for (let c = 0; c < w; c += 1) {
      try { row.push(f(vals.map((v) => (isArr(v) ? pick(v, r, c) : v)))); } catch (e) { if (isErr(e)) row.push(e); else throw e; }
    }
    rows.push(row);
  }
  return new Arr(rows);
}

/** Register: def('LEFT', fn, { min, max, lift, lazy }). lift: answer item by item when given blocks. */
function def(names, fn, o = {}) {
  for (const name of [].concat(names)) FUNCTIONS[name] = { min: o.min, max: o.max, lazy: !!o.lazy, fn: o.lift ? (vals, ctx, nodes) => broadcast(vals, (v) => fn(v, ctx, nodes)) : fn };
}

/** The numbers of an aggregate's arguments, Excel's way: inside a range or block only real numbers count (text,
 *  TRUE/FALSE and empty cells are skipped); typed straight in, TRUE counts 1 and number-like text counts. Errors
 *  anywhere are the answer. */
function numbers(vals) {
  const out = [];
  for (const v of vals) {
    if (isArr(v)) {
      for (const x of v.flat()) { if (isErr(x)) throw x; if (typeof x === 'number') out.push(x); }
    } else if (!blank(v)) out.push(N(v));
  }
  return out;
}

const flatAll = (vals) => vals.flatMap((v) => (isArr(v) ? v.flat() : [v]));

/* ---------- maths and statistics ---------- */

def('SUM', (vals) => numbers(vals).reduce((a, b) => a + b, 0), { min: 1 });
def('PRODUCT', (vals) => numbers(vals).reduce((a, b) => a * b, 1), { min: 1 });
def('AVERAGE', (vals) => { const n = numbers(vals); if (!n.length) throw ERR['#DIV/0!']; return n.reduce((a, b) => a + b, 0) / n.length; }, { min: 1 });
def('MIN', (vals) => { const n = numbers(vals); return n.length ? Math.min(...n) : 0; }, { min: 1 });
def('MAX', (vals) => { const n = numbers(vals); return n.length ? Math.max(...n) : 0; }, { min: 1 });
def('MEDIAN', (vals) => {
  const n = numbers(vals).sort((a, b) => a - b);
  if (!n.length) throw ERR['#NUM!'];
  const m = n.length >> 1;
  return n.length % 2 ? n[m] : (n[m - 1] + n[m]) / 2;
}, { min: 1 });
def('COUNT', (vals) => vals.reduce((k, v) => k + (isArr(v) ? v.flat().filter((x) => typeof x === 'number').length
  : (typeof v === 'number' || typeof v === 'boolean' || (typeof v === 'string' && numberFromText(v) !== null) ? 1 : 0)), 0), { min: 1 });
def('COUNTA', (vals) => vals.reduce((k, v) => k + (isArr(v) ? v.flat().filter((x) => !blank(x)).length : blank(v) ? 0 : 1), 0), { min: 1 });
def('COUNTBLANK', (vals) => asArr(vals[0]).flat().filter((x) => blank(x) || x === '').length, { min: 1, max: 1 });
function kth(vals, big) {
  const n = numbers([vals[0]]).sort((a, b) => (big ? b - a : a - b));
  const k = I(vals[1]);
  if (k < 1 || k > n.length) throw ERR['#NUM!'];
  return n[k - 1];
}
def('LARGE', (vals) => kth(vals, true), { min: 2, max: 2 });
def('SMALL', (vals) => kth(vals, false), { min: 2, max: 2 });
def(['RANK', 'RANK.EQ'], (vals) => {
  const x = N(vals[0]);
  const n = numbers([asArr(vals[1])]);
  const asc = given(vals, 2) && N(vals[2]) !== 0;
  if (!n.some((v) => compare(v, x) === 0)) throw ERR['#N/A'];
  return 1 + n.filter((v) => (asc ? v < x : v > x) && compare(v, x) !== 0).length;
}, { min: 2, max: 3 });
def('SUMPRODUCT', (vals) => {
  const arrs = vals.map(asArr);
  const { h, w } = arrs[0];
  if (arrs.some((a) => a.h !== h || a.w !== w)) throw ERR['#VALUE!'];
  let total = 0;
  for (let r = 0; r < h; r += 1) {
    for (let c = 0; c < w; c += 1) {
      let p = 1;
      for (const a of arrs) { const x = a.rows[r][c]; if (isErr(x)) throw x; p *= typeof x === 'number' ? x : typeof x === 'boolean' && !a.ref ? Number(x) : 0; }
      total += p;
    }
  }
  return total;
}, { min: 1 });

def('ROUND', ([x, d]) => roundHalf(N(x), I(d ?? 0)), { min: 2, max: 2, lift: true });
def('ROUNDUP', ([x, d]) => { const f = 10 ** I(d ?? 0); const v = Number((Math.abs(N(x)) * f).toPrecision(15)); return (Math.sign(N(x)) * Math.ceil(v)) / f; }, { min: 2, max: 2, lift: true });
def('ROUNDDOWN', ([x, d]) => { const f = 10 ** I(d ?? 0); const v = Number((Math.abs(N(x)) * f).toPrecision(15)); return (Math.sign(N(x)) * Math.floor(v)) / f; }, { min: 2, max: 2, lift: true });
def('TRUNC', ([x, d]) => { const f = 10 ** I(d ?? 0); return Math.trunc(Number((N(x) * f).toPrecision(15))) / f; }, { min: 1, max: 2, lift: true });
def('INT', ([x]) => Math.floor(N(x)), { min: 1, max: 1, lift: true });
def('ABS', ([x]) => Math.abs(N(x)), { min: 1, max: 1, lift: true });
def('SIGN', ([x]) => Math.sign(N(x)), { min: 1, max: 1, lift: true });
def('MOD', ([x, d]) => { const a = N(x); const b = N(d); if (b === 0) throw ERR['#DIV/0!']; return tidy(a - b * Math.floor(a / b)); }, { min: 2, max: 2, lift: true });
def('POWER', ([x, y]) => { const v = N(x) ** N(y); if (!Number.isFinite(v)) throw ERR['#NUM!']; return v; }, { min: 2, max: 2, lift: true });
def('SQRT', ([x]) => { const a = N(x); if (a < 0) throw ERR['#NUM!']; return Math.sqrt(a); }, { min: 1, max: 1, lift: true });
def('CEILING', ([x, s]) => { const a = N(x); const b = given([x, s], 1) ? N(s) : 1; if (b === 0) return 0; return Math.ceil(tidy(a / b)) * b; }, { min: 1, max: 2, lift: true });
def('FLOOR', ([x, s]) => { const a = N(x); const b = given([x, s], 1) ? N(s) : 1; if (b === 0) throw ERR['#DIV/0!']; return Math.floor(tidy(a / b)) * b; }, { min: 1, max: 2, lift: true });

/* ---------- logic ---------- */

function logicals(vals) {
  const out = [];
  for (const v of vals) {
    if (isArr(v)) {
      for (const x of v.flat()) { if (isErr(x)) throw x; if (typeof x === 'boolean' || typeof x === 'number') out.push(B(x)); }
    } else if (!blank(v)) out.push(B(v));
  }
  if (!out.length) throw ERR['#VALUE!'];
  return out;
}
def('AND', (vals) => logicals(vals).every(Boolean), { min: 1 });
def('OR', (vals) => logicals(vals).some(Boolean), { min: 1 });
def('XOR', (vals) => logicals(vals).filter(Boolean).length % 2 === 1, { min: 1 });
def('NOT', ([x]) => !B(x), { min: 1, max: 1, lift: true });
def('TRUE', () => true, { max: 0 });
def('FALSE', () => false, { max: 0 });

const nil = (nodes, k) => !nodes[k] || nodes[k].k === 'missing';
def('IF', (args, ctx, nodes) => {
  const c = args[0]();
  const yes = () => (nil(nodes, 1) ? 0 : args[1]());
  const no = () => (nodes.length < 3 ? false : nil(nodes, 2) ? 0 : args[2]());
  if (isArr(c) && (c.h > 1 || c.w > 1)) {
    const y = yes(); const n = no();
    return broadcast([c, y, n], ([cc, yy, nn]) => (B(noErr(cc)) ? yy : nn));
  }
  return B(noErr(one(c))) ? yes() : no();
}, { min: 1, max: 3, lazy: true });
def('IFS', (args) => {
  for (let k = 0; k + 1 < args.length; k += 2) if (B(noErr(one(args[k]())))) return args[k + 1]();
  throw ERR['#N/A'];
}, { min: 2, lazy: true });
const catching = (test) => (args) => {
  const v = args[0]();
  if (isArr(v)) { let alt; return new Arr(v.rows.map((row) => row.map((x) => (test(x) ? (alt ??= one(args[1]())) : x)))); }
  return test(v) ? args[1]() : v;
};
def('IFERROR', catching(isErr), { min: 2, max: 2, lazy: true });
def('IFNA', catching((v) => isErr(v) && v.code === '#N/A'), { min: 2, max: 2, lazy: true });
def('SWITCH', (args) => {
  const x = noErr(one(args[0]()));
  let k = 1;
  for (; k + 1 < args.length; k += 2) if (compare(x, noErr(one(args[k]()))) === 0 && typeof x === typeof one(args[k]())) return args[k + 1]();
  if (k < args.length) return args[k]();
  throw ERR['#N/A'];
}, { min: 3, lazy: true });
def('CHOOSE', (args) => {
  const k = I(one(args[0]()));
  if (k < 1 || k >= args.length) throw ERR['#VALUE!'];
  return args[k]();
}, { min: 2, lazy: true });

/* ---------- information ---------- */

def('ISBLANK', ([v]) => blank(v), { min: 1, max: 1, lift: true });
def('ISNUMBER', ([v]) => typeof v === 'number', { min: 1, max: 1, lift: true });
def('ISTEXT', ([v]) => typeof v === 'string', { min: 1, max: 1, lift: true });
def('ISLOGICAL', ([v]) => typeof v === 'boolean', { min: 1, max: 1, lift: true });
def('ISERROR', ([v]) => isErr(v), { min: 1, max: 1, lift: true });
def('ISERR', ([v]) => isErr(v) && v.code !== '#N/A', { min: 1, max: 1, lift: true });
def('ISNA', ([v]) => isErr(v) && v.code === '#N/A', { min: 1, max: 1, lift: true });
def('NA', () => { throw ERR['#N/A']; }, { max: 0 });

/* ---------- text ---------- */

def('LEN', ([t]) => S(t).length, { min: 1, max: 1, lift: true });
def('LEFT', ([t, n]) => { const k = n === undefined ? 1 : I(n); if (k < 0) throw ERR['#VALUE!']; return S(t).slice(0, k); }, { min: 1, max: 2, lift: true });
def('RIGHT', ([t, n]) => { const k = n === undefined ? 1 : I(n); if (k < 0) throw ERR['#VALUE!']; const s = S(t); return k ? s.slice(-k) : ''; }, { min: 1, max: 2, lift: true });
def('MID', ([t, a, n]) => { const s = I(a); const k = I(n); if (s < 1 || k < 0) throw ERR['#VALUE!']; return S(t).slice(s - 1, s - 1 + k); }, { min: 3, max: 3, lift: true });
def('TRIM', ([t]) => S(t).split(' ').filter(Boolean).join(' '), { min: 1, max: 1, lift: true });
def('UPPER', ([t]) => S(t).toUpperCase(), { min: 1, max: 1, lift: true });
def('LOWER', ([t]) => S(t).toLowerCase(), { min: 1, max: 1, lift: true });
def('PROPER', ([t]) => S(t).toLowerCase().replace(/(^|[^a-z])([a-z])/g, (m, a, b) => a + b.toUpperCase()), { min: 1, max: 1, lift: true });
def('REPT', ([t, n]) => { const k = I(n); if (k < 0) throw ERR['#VALUE!']; return S(t).repeat(k); }, { min: 2, max: 2, lift: true });
def('EXACT', ([a, b]) => S(a) === S(b), { min: 2, max: 2, lift: true });
def('CONCATENATE', (vals) => vals.map(S).join(''), { min: 1, lift: true });
def('CONCAT', (vals) => flatAll(vals).map(S).join(''), { min: 1 });
def('TEXTJOIN', (vals) => {
  const d = S(vals[0]);
  const skip = B(vals[1]);
  return flatAll(vals.slice(2)).map(S).filter((s) => !skip || s !== '').join(d);
}, { min: 3 });
def('FIND', ([f, w, st]) => {
  const s = st === undefined ? 1 : I(st); const text = S(w);
  if (s < 1 || s > text.length + 1) throw ERR['#VALUE!'];
  const k = text.indexOf(S(f), s - 1);
  if (k < 0) throw ERR['#VALUE!'];
  return k + 1;
}, { min: 2, max: 3, lift: true });
export function wildcard(pattern) {
  let re = '';
  for (let k = 0; k < pattern.length; k += 1) {
    const ch = pattern[k];
    if (ch === '~' && k + 1 < pattern.length) { re += pattern[k + 1].replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); k += 1; } else if (ch === '*') re += '.*';
    else if (ch === '?') re += '.';
    else re += ch.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  }
  return re;
}
def('SEARCH', ([f, w, st]) => {
  const s = st === undefined ? 1 : I(st); const text = S(w);
  if (s < 1 || s > text.length + 1) throw ERR['#VALUE!'];
  const m = new RegExp(wildcard(S(f)), 'i').exec(text.slice(s - 1));
  if (!m) throw ERR['#VALUE!'];
  return m.index + s;
}, { min: 2, max: 3, lift: true });
def('SUBSTITUTE', ([t, o, n, k]) => {
  const s = S(t); const old = S(o); const rep = S(n);
  if (!old) return s;
  if (k === undefined) return s.split(old).join(rep);
  const which = I(k);
  if (which < 1) throw ERR['#VALUE!'];
  let at = -1;
  for (let j = 0; j < which; j += 1) { at = s.indexOf(old, at + 1); if (at < 0) return s; }
  return s.slice(0, at) + rep + s.slice(at + old.length);
}, { min: 3, max: 4, lift: true });
def('REPLACE', ([t, a, n, rep]) => { const s = S(t); const st = I(a); const k = I(n); if (st < 1 || k < 0) throw ERR['#VALUE!']; return s.slice(0, st - 1) + S(rep) + s.slice(st - 1 + k); }, { min: 4, max: 4, lift: true });
def('VALUE', ([t]) => { if (typeof t === 'number') return t; const n = numberFromText(S(t)); if (n === null) throw ERR['#VALUE!']; return n; }, { min: 1, max: 1, lift: true });
def('TEXT', ([v, f]) => {
  let x = noErr(v);
  if (typeof x === 'string') { const n = numberFromText(x); if (n !== null) x = n; }
  if (typeof x === 'boolean') return x ? 'TRUE' : 'FALSE';
  return formatValue(x ?? 0, S(f));
}, { min: 2, max: 2, lift: true });
/** Where the nth delimiter starts: n counts from the left, a minus n from the right (-1 is the last); 0 is #VALUE!. */
function nthDelim(s, del, n) {
  if (n === 0) throw ERR['#VALUE!'];
  let at = n > 0 ? -1 : s.length + 1;
  for (let j = 0; j < Math.abs(n); j += 1) {
    at = n > 0 ? s.indexOf(del, at + 1) : (at - 1 < 0 ? -1 : s.lastIndexOf(del, at - 1));
    if (at < 0) throw ERR['#N/A'];
  }
  return at;
}
def('TEXTBEFORE', ([t, d, k]) => { const s = S(t); return s.slice(0, nthDelim(s, S(d), k === undefined ? 1 : I(k))); }, { min: 2, max: 3, lift: true });
def('TEXTAFTER', ([t, d, k]) => { const s = S(t); const del = S(d); return s.slice(nthDelim(s, del, k === undefined ? 1 : I(k)) + del.length); }, { min: 2, max: 3, lift: true });
def('TEXTSPLIT', (vals) => {
  const s = S(vals[0]); const d = S(vals[1]);
  if (!d) throw ERR['#VALUE!'];
  return new Arr([s.split(d)]);
}, { min: 2, max: 2 });

/* ---------- dates ---------- */

const D = (v) => { const n = N(v); if (n < 0) throw ERR['#NUM!']; return Math.floor(n); };
def('DATE', ([y, m, d]) => { const s = serial(I(y), I(m), I(d)); if (s < 0) throw ERR['#NUM!']; return s; }, { min: 3, max: 3, lift: true });
def('TODAY', (vals, ctx) => ctx.today, { max: 0 });
def('YEAR', ([d]) => fromSerial(D(d)).y, { min: 1, max: 1, lift: true });
def('MONTH', ([d]) => fromSerial(D(d)).m, { min: 1, max: 1, lift: true });
def('DAY', ([d]) => fromSerial(D(d)).d, { min: 1, max: 1, lift: true });
def('DAYS', ([e, s]) => D(e) - D(s), { min: 2, max: 2, lift: true });
def('WEEKDAY', ([d, t]) => {
  const n = D(d); const type = t === undefined ? 1 : I(t);
  const w = weekday1(n); // 1 Sunday .. 7 Saturday
  if (type === 1) return w;
  if (type === 2) return ((w + 5) % 7) + 1;
  if (type === 3) return (w + 5) % 7;
  throw ERR['#NUM!'];
}, { min: 1, max: 2, lift: true });
def('EOMONTH', ([d, m]) => { const { y, m: mm } = fromSerial(D(d)); return serial(y, mm + I(m) + 1, 0); }, { min: 2, max: 2, lift: true });
def('EDATE', ([d, m]) => {
  const { y, m: mm, d: dd } = fromSerial(D(d));
  const last = fromSerial(serial(y, mm + I(m) + 1, 0)).d;
  return serial(y, mm + I(m), Math.min(dd, last));
}, { min: 2, max: 2, lift: true });
def('DATEDIF', ([a, b, u]) => {
  const s = D(a); const e = D(b);
  if (s > e) throw ERR['#NUM!'];
  const x = fromSerial(s); const y = fromSerial(e);
  const months = (y.y - x.y) * 12 + (y.m - x.m) - (y.d < x.d ? 1 : 0);
  switch (S(u).toUpperCase()) {
    case 'Y': return Math.floor(months / 12);
    case 'M': return months;
    case 'D': return e - s;
    case 'YM': return months % 12;
    case 'MD': return y.d >= x.d ? y.d - x.d : fromSerial(serial(y.y, y.m, 0)).d - x.d + y.d;
    case 'YD': {
      let start = serial(y.y, x.m, x.d);
      if (start > e) start = serial(y.y - 1, x.m, x.d);
      return e - start;
    }
    default: throw ERR['#NUM!'];
  }
}, { min: 3, max: 3, lift: true });
def('NETWORKDAYS', (vals) => {
  const s = D(one(vals[0])); const e = D(one(vals[1]));
  const off = new Set(given(vals, 2) ? numbers([asArr(vals[2])]).map(Math.floor) : []);
  const [lo, hi] = s <= e ? [s, e] : [e, s];
  let k = 0;
  for (let d = lo; d <= hi; d += 1) { const w = weekday1(d); if (w !== 1 && w !== 7 && !off.has(d)) k += 1; }
  return s <= e ? k : -k;
}, { min: 2, max: 3 });
const MON = MONTHS.map((m) => m.slice(0, 3).toLowerCase());
def('DATEVALUE', ([t]) => {
  const s = S(t).trim();
  let m = /^(\d{4})-(\d{1,2})-(\d{1,2})$/.exec(s);
  if (m) return serial(+m[1], +m[2], +m[3]);
  m = /^(\d{1,2})[-/ ]([A-Za-z]{3,9})[-/ ](\d{4})$/.exec(s);
  if (m && MON.includes(m[2].slice(0, 3).toLowerCase())) return serial(+m[3], MON.indexOf(m[2].slice(0, 3).toLowerCase()) + 1, +m[1]);
  throw ERR['#VALUE!'];
}, { min: 1, max: 1, lift: true });
export const DAY_NAMES = DAYS;

/* ---------- lookups ---------- */

/** Exact match of a lookup value: text ignores case and allows * ? ~ wildcards when `wild`. */
function same(cell, x, wild) {
  if (typeof x === 'string' && typeof cell === 'string') {
    return wild && /[*?~]/.test(x) ? new RegExp(`^${wildcard(x)}$`, 'i').test(cell) : cell.toLowerCase() === x.toLowerCase();
  }
  if (typeof x !== typeof cell) return false;
  return compare(cell, x) === 0;
}
/** Excel's approximate match on a sorted list: the last item <= x (binary search, as Excel does it). -1 when none. */
function approx(list, x) {
  let lo = 0; let hi = list.length - 1; let ans = -1;
  while (lo <= hi) {
    const mid = (lo + hi) >> 1;
    const v = list[mid];
    if (blank(v) || typeof v !== typeof x) { hi = mid - 1; continue; }
    if (compare(v, x) <= 0) { ans = mid; lo = mid + 1; } else hi = mid - 1;
  }
  return ans;
}
const vector = (a) => (a.h === 1 ? a.rows[0] : a.rows.map((r) => r[0]));

def('VLOOKUP', (vals) => {
  const x = noErr(one(vals[0])); const t = asArr(vals[1]); const col = I(one(vals[2]));
  const exact = given(vals, 3) ? !B(one(vals[3])) : false;
  if (col < 1) throw ERR['#VALUE!'];
  if (col > t.w) throw ERR['#REF!'];
  const first = t.rows.map((r) => r[0]);
  const k = exact ? first.findIndex((v) => same(v, x, true)) : approx(first, x);
  if (k < 0) throw ERR['#N/A'];
  return t.rows[k][col - 1];
}, { min: 3, max: 4 });
def('HLOOKUP', (vals) => {
  const x = noErr(one(vals[0])); const t = asArr(vals[1]); const row = I(one(vals[2]));
  const exact = given(vals, 3) ? !B(one(vals[3])) : false;
  if (row < 1) throw ERR['#VALUE!'];
  if (row > t.h) throw ERR['#REF!'];
  const k = exact ? t.rows[0].findIndex((v) => same(v, x, true)) : approx(t.rows[0], x);
  if (k < 0) throw ERR['#N/A'];
  return t.rows[row - 1][k];
}, { min: 3, max: 4 });
def('MATCH', (vals) => {
  const x = noErr(one(vals[0])); const a = asArr(vals[1]);
  if (a.h > 1 && a.w > 1) throw ERR['#N/A'];
  const list = vector(a);
  const type = given(vals, 2) ? I(one(vals[2])) : 1;
  let k = -1;
  if (type === 0) k = list.findIndex((v) => same(v, x, true));
  else if (type > 0) k = approx(list, x);
  else { for (let j = 0; j < list.length && !blank(list[j]) && compare(list[j], x) >= 0; j += 1) k = j; }
  if (k < 0) throw ERR['#N/A'];
  return k + 1;
}, { min: 2, max: 3 });
def('INDEX', (vals) => {
  const a = asArr(vals[0]);
  let r = given(vals, 1) ? I(one(vals[1])) : 0;
  let c = given(vals, 2) ? I(one(vals[2])) : 0;
  if (!given(vals, 2) && a.h === 1 && a.w > 1) { c = r; r = 1; }
  if (r < 0 || c < 0 || r > a.h || c > a.w) throw ERR['#REF!'];
  if (r === 0 && c === 0) return a;
  if (r === 0) return new Arr(a.rows.map((row) => [row[c - 1]]));
  if (c === 0) return a.w === 1 ? a.rows[r - 1][0] : new Arr([a.rows[r - 1]]);
  return a.rows[r - 1][c - 1];
}, { min: 2, max: 3 });
def('XLOOKUP', (vals) => {
  const x = noErr(one(vals[0])); const look = asArr(vals[1]); const ret = asArr(vals[2]);
  const vertical = look.w === 1;
  if (look.h > 1 && look.w > 1) throw ERR['#VALUE!'];
  if ((vertical ? ret.h : ret.w) !== (vertical ? look.h : look.w)) throw ERR['#VALUE!'];
  const mode = given(vals, 4) ? I(one(vals[4])) : 0;
  const search = given(vals, 5) ? I(one(vals[5])) : 1;
  const list = vector(look);
  const order = list.map((_, j) => j);
  if (search < 0) order.reverse();
  let k = order.find((j) => same(list[j], x, mode === 2));
  if (k === undefined && (mode === -1 || mode === 1)) {
    let best = -1;
    for (const j of order) {
      const v = list[j];
      if (blank(v) || typeof v !== typeof x) continue;
      const c = compare(v, x);
      if (mode === -1 && c < 0 && (best < 0 || compare(v, list[best]) > 0)) best = j;
      if (mode === 1 && c > 0 && (best < 0 || compare(v, list[best]) < 0)) best = j;
    }
    if (best >= 0) k = best;
  }
  if (k === undefined) { if (given(vals, 3)) return vals[3]; throw ERR['#N/A']; }
  if (vertical) return ret.w === 1 ? ret.rows[k][0] : new Arr([ret.rows[k]]);
  return ret.h === 1 ? ret.rows[0][k] : new Arr(ret.rows.map((row) => [row[k]]));
}, { min: 3, max: 6 });
def('ROW', (vals, ctx, nodes) => {
  const n = nodes[0];
  if (!n) return ctx.row + 1;
  if (n.k === 'ref') return n.ref.row + 1;
  if (n.k === 'range') return Math.min(n.a.row, n.b.row) + 1;
  throw ERR['#VALUE!'];
}, { max: 1 });
def('COLUMN', (vals, ctx, nodes) => {
  const n = nodes[0];
  if (!n) return ctx.col + 1;
  if (n.k === 'ref') return n.ref.col + 1;
  if (n.k === 'range') return Math.min(n.a.col, n.b.col) + 1;
  throw ERR['#VALUE!'];
}, { max: 1 });
def('ROWS', ([a]) => asArr(a).h, { min: 1, max: 1 });
def('COLUMNS', ([a]) => asArr(a).w, { min: 1, max: 1 });

/* ---------- with conditions (COUNTIF family) ---------- */

/** The test a COUNTIF criterion stands for: 5, ">=50", "<>Pune", "Pu*", "", "<>" ... (text ignores case). */
export function criterion(c) {
  c = one(c);
  if (isErr(c)) throw c;
  if (typeof c === 'number') return (v) => (typeof v === 'number' && compare(v, c) === 0) || (typeof v === 'string' && numberFromText(v) === c);
  if (typeof c === 'boolean') return (v) => v === c;
  const m = /^(<=|>=|<>|<|>|=)?([\s\S]*)$/.exec(blank(c) ? '' : String(c));
  const op = m[1] || '=';
  const rest = m[2];
  const n = rest.trim() === '' ? null : numberFromText(rest);
  const boolText = /^(true|false)$/i.test(rest) ? rest.toUpperCase() === 'TRUE' : null;
  const isBlank = (v) => blank(v) || v === '';
  const eq = (v) => {
    if (rest === '') return isBlank(v);
    if (n !== null) return typeof v === 'number' ? compare(v, n) === 0 : typeof v === 'string' && numberFromText(v) === n && !/^\s*$/.test(v);
    if (boolText !== null) return v === boolText;
    return typeof v === 'string' && new RegExp(`^${wildcard(rest)}$`, 'i').test(v);
  };
  if (op === '=') return eq;
  if (op === '<>') return (v) => !eq(v);
  const test = { '<': (k) => k < 0, '>': (k) => k > 0, '<=': (k) => k <= 0, '>=': (k) => k >= 0 }[op];
  if (n !== null) return (v) => typeof v === 'number' && test(compare(v, n));
  return (v) => typeof v === 'string' && test(compare(v, rest));
}

/** Which items of the first range pass every (range, criterion) pair. */
function passing(pairs) {
  const ranges = pairs.map(([r]) => asArr(r));
  const { h, w } = ranges[0];
  if (ranges.some((r) => r.h !== h || r.w !== w)) throw ERR['#VALUE!'];
  const tests = pairs.map(([, c]) => criterion(c));
  const out = [];
  for (let r = 0; r < h; r += 1) for (let c = 0; c < w; c += 1) out.push(ranges.every((rg, k) => tests[k](rg.rows[r][c])));
  return { ok: out, h, w };
}
const pairsOf = (vals, from) => { const p = []; for (let k = from; k + 1 < vals.length; k += 2) p.push([vals[k], vals[k + 1]]); if ((vals.length - from) % 2) throw ERR['#VALUE!']; return p; };
/** The numbers of `target` (same shape as the tested range) where ok is true. The *IFS functions (strict) need the
 *  same shape, else #VALUE! like Excel; SUMIF and AVERAGEIF do not. */
function chosen(target, ok, h, w, strict = false) {
  const t = asArr(target);
  if (strict && (t.h !== h || t.w !== w)) throw ERR['#VALUE!'];
  const out = [];
  for (let r = 0; r < h; r += 1) {
    for (let c = 0; c < w; c += 1) {
      if (!ok[r * w + c]) continue;
      const v = t.rows[r]?.[c];
      if (isErr(v)) throw v;
      if (typeof v === 'number') out.push(v);
    }
  }
  return out;
}
def('COUNTIF', (vals) => passing([[vals[0], vals[1]]]).ok.filter(Boolean).length, { min: 2, max: 2 });
def('COUNTIFS', (vals) => passing(pairsOf(vals, 0)).ok.filter(Boolean).length, { min: 2 });
def('SUMIF', (vals) => { const { ok, h, w } = passing([[vals[0], vals[1]]]); return chosen(given(vals, 2) ? vals[2] : vals[0], ok, h, w).reduce((a, b) => a + b, 0); }, { min: 2, max: 3 });
def('SUMIFS', (vals) => { const { ok, h, w } = passing(pairsOf(vals, 1)); return chosen(vals[0], ok, h, w, true).reduce((a, b) => a + b, 0); }, { min: 3 });
const avg = (n) => { if (!n.length) throw ERR['#DIV/0!']; return n.reduce((a, b) => a + b, 0) / n.length; };
def('AVERAGEIF', (vals) => { const { ok, h, w } = passing([[vals[0], vals[1]]]); return avg(chosen(given(vals, 2) ? vals[2] : vals[0], ok, h, w)); }, { min: 2, max: 3 });
def('AVERAGEIFS', (vals) => { const { ok, h, w } = passing(pairsOf(vals, 1)); return avg(chosen(vals[0], ok, h, w, true)); }, { min: 3 });
def('MAXIFS', (vals) => { const { ok, h, w } = passing(pairsOf(vals, 1)); const n = chosen(vals[0], ok, h, w, true); return n.length ? Math.max(...n) : 0; }, { min: 3 });
def('MINIFS', (vals) => { const { ok, h, w } = passing(pairsOf(vals, 1)); const n = chosen(vals[0], ok, h, w, true); return n.length ? Math.min(...n) : 0; }, { min: 3 });

/* ---------- dynamic arrays (they spill) ---------- */

def('FILTER', (vals) => {
  const a = asArr(vals[0]); const inc = asArr(vals[1]);
  const byRow = inc.w === 1 && inc.h === a.h;
  const byCol = !byRow && inc.h === 1 && inc.w === a.w;
  if (!byRow && !byCol) throw ERR['#VALUE!'];
  const keep = vector(inc).map((v) => { if (isErr(v)) throw v; return B(v ?? false); });
  const rows = byRow ? a.rows.filter((_, k) => keep[k]) : a.rows.map((r) => r.filter((_, k) => keep[k]));
  if (!rows.length || !rows[0].length) { if (given(vals, 2)) return vals[2]; throw ERR['#CALC!']; }
  return new Arr(rows);
}, { min: 2, max: 3 });
def('SORT', (vals) => {
  const a = asArr(vals[0]);
  const idx = given(vals, 1) ? I(one(vals[1])) : 1;
  const ord = given(vals, 2) ? I(one(vals[2])) : 1;
  if (idx < 1 || idx > a.w || (ord !== 1 && ord !== -1)) throw ERR['#VALUE!'];
  const rows = a.rows.map((r, k) => [r, k]).sort((x, y) => (ord * compare(x[0][idx - 1], y[0][idx - 1])) || x[1] - y[1]).map(([r]) => r);
  return new Arr(rows);
}, { min: 1, max: 4 });
def('SORTBY', (vals) => {
  const a = asArr(vals[0]); const by = vector(asArr(vals[1]));
  const ord = given(vals, 2) ? I(one(vals[2])) : 1;
  if (by.length !== a.h) throw ERR['#VALUE!'];
  return new Arr(a.rows.map((r, k) => [r, k]).sort((x, y) => (ord * compare(by[x[1]], by[y[1]])) || x[1] - y[1]).map(([r]) => r));
}, { min: 2, max: 3 });
def('UNIQUE', (vals) => {
  // E3: by_col (2nd argument) compares columns instead of rows; exactly_once (3rd) keeps only the items that appear once
  const byCol = given(vals, 1) ? B(one(vals[1])) : false;
  const once = given(vals, 2) ? B(one(vals[2])) : false;
  const a0 = asArr(vals[0]);
  const a = byCol ? new Arr(Array.from({ length: a0.w }, (_, c) => a0.rows.map((r) => r[c]))) : a0;
  const seen = new Map();
  for (const r of a.rows) {
    const key = JSON.stringify(r.map((v) => (typeof v === 'string' ? v.toLowerCase() : v)));
    if (!seen.has(key)) seen.set(key, { r, n: 0 });
    seen.get(key).n += 1;
  }
  const rows = [...seen.values()].filter((x) => !once || x.n === 1).map((x) => x.r);
  if (!rows.length) throw ERR['#CALC!'];
  return byCol ? new Arr(Array.from({ length: rows[0].length }, (_, k) => rows.map((r) => r[k]))) : new Arr(rows);
}, { min: 1, max: 3 });
def('SEQUENCE', (vals) => {
  const h = I(one(vals[0])); const w = given(vals, 1) ? I(one(vals[1])) : 1;
  const start = given(vals, 2) ? N(one(vals[2])) : 1; const step = given(vals, 3) ? N(one(vals[3])) : 1;
  if (h < 1 || w < 1) throw ERR['#CALC!'];
  return new Arr(Array.from({ length: h }, (_, r) => Array.from({ length: w }, (__, c) => start + (r * w + c) * step)));
}, { min: 1, max: 4 });

/* ---------- E2: dates, lookups and cleaning (chapters 5 to 8) ---------- */

def('WEEKNUM', ([d, t]) => {
  const n = D(d); const type = t === undefined ? 1 : I(t);
  if (type !== 1 && type !== 2) throw ERR['#NUM!'];
  const jan1 = serial(fromSerial(n).y, 1, 1);
  const back = type === 1 ? weekday1(jan1) - 1 : (weekday1(jan1) + 5) % 7; // days back to the week's first day
  return Math.floor((n - (jan1 - back)) / 7) + 1;
}, { min: 1, max: 2, lift: true });
def('WORKDAY', (vals) => {
  let d = D(one(vals[0])); let left = I(one(vals[1]));
  const off = new Set(given(vals, 2) ? numbers([asArr(vals[2])]).map(Math.floor) : []);
  const step = left < 0 ? -1 : 1;
  while (left !== 0) {
    d += step;
    const w = weekday1(d);
    if (w !== 1 && w !== 7 && !off.has(d)) left -= step;
  }
  return d;
}, { min: 2, max: 3 });
def('XMATCH', (vals) => {
  const x = noErr(one(vals[0])); const a = asArr(vals[1]);
  if (a.h > 1 && a.w > 1) throw ERR['#VALUE!'];
  const mode = given(vals, 2) ? I(one(vals[2])) : 0;
  const search = given(vals, 3) ? I(one(vals[3])) : 1;
  if (![0, -1, 1, 2].includes(mode) || ![1, -1].includes(search)) throw ERR['#VALUE!'];
  const list = vector(a);
  const order = list.map((_, j) => j);
  if (search < 0) order.reverse();
  let k = order.find((j) => same(list[j], x, mode === 2));
  if (k === undefined && mode !== 0 && mode !== 2) {
    let best = -1;
    for (const j of order) {
      const v = list[j];
      if (blank(v) || typeof v !== typeof x) continue;
      const c = compare(v, x);
      if (mode === -1 && c < 0 && (best < 0 || compare(v, list[best]) > 0)) best = j;
      if (mode === 1 && c > 0 && (best < 0 || compare(v, list[best]) < 0)) best = j;
    }
    if (best >= 0) k = best;
  }
  if (k === undefined) throw ERR['#N/A'];
  return k + 1;
}, { min: 2, max: 4 });
// eslint-disable-next-line no-control-regex
def('CLEAN', ([t]) => S(t).replace(/[\x00-\x1f]/g, ''), { min: 1, max: 1, lift: true });
def('CHAR', ([n]) => { const k = I(n); if (k < 1 || k > 255) throw ERR['#VALUE!']; return String.fromCharCode(k); }, { min: 1, max: 1, lift: true });
def('CODE', ([t]) => { const s = S(t); if (!s) throw ERR['#VALUE!']; return s.charCodeAt(0); }, { min: 1, max: 1, lift: true });

/* ---------- E3: the analyst toolkit (chapter 11) ---------- */

// PMT(rate, nper, pv, [fv], [type]): the payment per period of a loan (Goal Seek and what-if). Money paid out is
// negative, like Excel: PMT(1%, 12, 10000) is -888.49.
def('PMT', (vals) => {
  const rate = N(one(vals[0])); const n = N(one(vals[1])); const pv = N(one(vals[2]));
  const fv = given(vals, 3) ? N(one(vals[3])) : 0; const type = given(vals, 4) && N(one(vals[4])) ? 1 : 0;
  if (n === 0) throw ERR['#NUM!'];
  if (rate === 0) return -(pv + fv) / n;
  const g = (1 + rate) ** n;
  return -(rate * (pv * g + fv)) / ((1 + rate * type) * (g - 1));
}, { min: 3, max: 5 });
// TAKE(array, rows, [columns]): the first rows (or the last ones, with a minus) of a block, like the top 3 of a SORT.
def('TAKE', (vals) => {
  const a = asArr(vals[0]);
  const cut = (list, k) => { if (k === 0) throw ERR['#CALC!']; return k > 0 ? list.slice(0, k) : list.slice(Math.max(0, list.length + k)); };
  let rows = a.rows;
  if (given(vals, 1)) rows = cut(rows, I(one(vals[1])));
  if (given(vals, 2)) { const c = I(one(vals[2])); rows = rows.map((r) => cut(r, c)); }
  return new Arr(rows);
}, { min: 2, max: 3 });

/* ---------- Excel course chapters 12 to 18 ---------- */

// LET(name1, value1, [name2, value2, ...], calculation) (lesson 14.1): each name is worked out once, in order (a later
// value may use an earlier name), then the calculation with them. LET(x, 5, SUM(x, 1)) is 6.
def('LET', (args, ctx, nodes, ev) => {
  if (nodes.length < 3 || nodes.length % 2 === 0) throw ERR['#VALUE!'];
  const scope = Object.create(ctx.scope || null);
  const inner = { ...ctx, scope };
  for (let k = 0; k + 1 < nodes.length; k += 2) {
    if (nodes[k].k !== 'name') throw ERR['#NAME?'];
    scope[nodes[k].v] = ev(nodes[k + 1], inner);
  }
  return ev(nodes[nodes.length - 1], inner);
}, { min: 3, lazy: true });
// LAMBDA(param1, [param2, ...], calculation) (lesson 14.2): a function of your own. Called in place,
// =LAMBDA(x, x*2)(A2), by a LET name, or by a name the sheet defines (Name Manager: GST = LAMBDA(amt, amt*18%)).
// Left in a cell uncalled it is #CALC!.
def('LAMBDA', (args, ctx, nodes, ev) => {
  const params = nodes.slice(0, -1);
  if (!params.every((x) => x.k === 'name') || new Set(params.map((x) => x.v)).size !== params.length) throw ERR['#VALUE!'];
  return new Lambda(params.map((x) => x.v), nodes[nodes.length - 1], ctx, ev);
}, { min: 1, max: 254, lazy: true });

// PERCENTILE.INC(range, k) (lesson 14.4): the value below which k of the data lies, 0 <= k <= 1, worked out between
// the two nearest values like Excel: PERCENTILE({1,2,3,4}, 0.3) is 1.9. QUARTILE.INC(range, q) is PERCENTILE at q/4.
function percentile(vals, k) {
  const n = numbers([asArr(vals[0])]).sort((a, b) => a - b);
  if (!n.length || k < 0 || k > 1) throw ERR['#NUM!'];
  const pos = k * (n.length - 1);
  const lo = Math.floor(pos);
  return lo + 1 < n.length ? n[lo] + (pos - lo) * (n[lo + 1] - n[lo]) : n[lo];
}
def(['PERCENTILE', 'PERCENTILE.INC'], (vals) => percentile(vals, N(one(vals[1]))), { min: 2, max: 2 });
def(['QUARTILE', 'QUARTILE.INC'], (vals) => {
  const q = I(one(vals[1]));
  if (q < 0 || q > 4) throw ERR['#NUM!'];
  return percentile(vals, q / 4);
}, { min: 2, max: 2 });

// NPV(rate, value1, ...) (lesson 16.3): today's worth of money that comes at the end of each period, the first one
// period away. Inside ranges only numbers count. NPV(10%, -10000, 3000, 4200, 6800) is 1188.44.
def('NPV', (vals) => {
  const r = N(one(vals[0]));
  if (r === -1) throw ERR['#DIV/0!'];
  return numbers(vals.slice(1)).reduce((s, v, k) => s + v / (1 + r) ** (k + 1), 0);
}, { min: 2 });
// IRR(values, [guess]) (lesson 16.3): the rate at which the NPV of the cash flows (the first one today) is 0. Needs a
// money-out and a money-in value, else #NUM!. IRR({-70000,12000,15000,18000,21000,26000}) is 8.66%.
def('IRR', (vals) => {
  const cf = numbers([asArr(vals[0])]);
  if (!cf.some((v) => v < 0) || !cf.some((v) => v > 0)) throw ERR['#NUM!'];
  const npv = (r) => cf.reduce((s, v, k) => s + v / (1 + r) ** k, 0);
  const d = (r) => cf.reduce((s, v, k) => s - (k * v) / (1 + r) ** (k + 1), 0);
  let r = given(vals, 1) ? N(one(vals[1])) : 0.1;
  for (let k = 0; k < 100; k += 1) {
    const f = npv(r); const g = d(r);
    if (!Number.isFinite(f) || !Number.isFinite(g) || g === 0 || r <= -1) break;
    const next = r - f / g;
    if (Math.abs(next - r) < 1e-12) return next;
    r = next;
  }
  // Newton did not settle: halve an interval where the NPV changes sign
  let lo = -0.9999; let hi = 10;
  if (Math.sign(npv(lo)) === Math.sign(npv(hi))) throw ERR['#NUM!'];
  for (let k = 0; k < 200; k += 1) {
    const mid = (lo + hi) / 2;
    if (Math.sign(npv(mid)) === Math.sign(npv(lo))) lo = mid; else hi = mid;
  }
  return (lo + hi) / 2;
}, { min: 1, max: 2 });

// FORECAST.LINEAR(x, known_ys, known_xs) (lesson 15.4): the y on the straight line that fits the known points, at x.
// FORECAST(30, {6,7,9,15,21}, {20,28,31,38,40}) is 10.607253.
def(['FORECAST', 'FORECAST.LINEAR'], (vals) => {
  const x = N(one(vals[0]));
  const ys = asArr(vals[1]).flat(); const xs = asArr(vals[2]).flat();
  if (ys.length !== xs.length) throw ERR['#N/A'];
  const pts = ys.map((y, k) => [xs[k], y]).filter(([a, b]) => typeof a === 'number' && typeof b === 'number');
  for (const v of [...ys, ...xs]) if (isErr(v)) throw v;
  if (!pts.length) throw ERR['#DIV/0!'];
  const mx = pts.reduce((s, p) => s + p[0], 0) / pts.length;
  const my = pts.reduce((s, p) => s + p[1], 0) / pts.length;
  const sxx = pts.reduce((s, p) => s + (p[0] - mx) ** 2, 0);
  if (sxx === 0) throw ERR['#DIV/0!'];
  const b = pts.reduce((s, p) => s + (p[0] - mx) * (p[1] - my), 0) / sxx;
  return my + b * (x - mx);
}, { min: 3, max: 3 });

export const FUNCTION_NAMES = Object.keys(FUNCTIONS).sort();
