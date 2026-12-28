// nm7 spreadsheet engine: values and how they turn into each other, the way Excel does it.
// A value is a number, a string, a boolean, null (an empty cell), an XlError (#N/A, #DIV/0! ...) or an Arr (a block of
// values: a range like B2:B5, or an array a formula worked out, like B2:B5*2). Dates are numbers (serial days from
// 1 Jan 1900, with Excel's famous 29 Feb 1900 so serials match Excel exactly). Formatting follows Excel's number
// format codes for the ones the course uses (0, 0.00, #,##0, 0%, ₹#,##0, dd-mm-yyyy, mmm, dddd ...).

export class XlError {
  constructor(code) { this.code = code; }
  toString() { return this.code; }
}
export const ERR = Object.fromEntries(['#N/A', '#DIV/0!', '#VALUE!', '#REF!', '#NAME?', '#NUM!', '#NULL!', '#SPILL!', '#CALC!', '#CYCLE!']
  .map((c) => [c, new XlError(c)]));
export const ERROR_CODES = Object.keys(ERR);
export const isErr = (v) => v instanceof XlError;

/** A LAMBDA (lesson 14.2): its parameter names, its body and the names it can see where it was written. Called with
 *  values, it works out its body with each parameter set. In a cell on its own it is #CALC!, like Excel. */
export class Lambda {
  constructor(params, body, ctx, ev) { this.params = params; this.body = body; this.ctx = ctx; this.ev = ev; }
  call(values) {
    if (values.length !== this.params.length) return ERR['#VALUE!'];
    const scope = Object.create(this.ctx.scope || null);
    this.params.forEach((p, k) => { scope[p] = values[k] ?? null; });
    const depth = (this.ctx.depth || 0) + 1;
    if (depth > 200) return ERR['#NUM!'];
    return this.ev(this.body, { ...this.ctx, scope, depth });
  }
}
export const isLambda = (v) => v instanceof Lambda;

/** A block of values, rows of columns. `ref` is set when it came from a range on the sheet. */
export class Arr {
  constructor(rows, ref = null) { this.rows = rows; this.ref = ref; }
  get h() { return this.rows.length; }
  get w() { return this.rows[0]?.length || 0; }
  flat() { return this.rows.flat(); }
  at(r, c) { return this.rows[r]?.[c]; }
}
export const isArr = (v) => v instanceof Arr;

/* ---------- numbers as text ---------- */

/** Excel's 15 significant digits: 0.1 + 0.2 is 0.3. */
export const tidy = (n) => (Number.isFinite(n) ? (Object.is(n, -0) ? 0 : Number(n.toPrecision(15))) : n);

/** A number the way Excel turns it into text (=A1&"", General): up to 15 significant digits, no exponent for
 *  ordinary sizes. */
export function generalText(n, digits = 15) {
  if (!Number.isFinite(n)) return String(n);
  const v = Object.is(n, -0) ? 0 : Number(n.toPrecision(digits));
  if (v !== 0 && (Math.abs(v) >= 1e15 || Math.abs(v) < 1e-9)) return v.toExponential().replace('e+', 'E+').replace('e-', 'E-');
  return String(v);
}

const NUM_TEXT = /^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$/;
const ISO_DATE = /^(\d{4})-(\d{1,2})-(\d{1,2})$/;

/** Text that Excel reads as a number in arithmetic ("12", " 1,200 ", "18%", "2026-04-15"), else null. */
export function numberFromText(s) {
  const t = String(s).trim().replace(/,/g, '');
  if (!t) return null;
  if (NUM_TEXT.test(t)) return Number(t);
  if (t.endsWith('%') && NUM_TEXT.test(t.slice(0, -1))) return Number(t.slice(0, -1)) / 100;
  const d = ISO_DATE.exec(t);
  if (d) return serial(Number(d[1]), Number(d[2]), Number(d[3]));
  return null;
}

/* ---------- coercion ---------- */

/** The first value of a block (Excel uses the top-left one where one value is needed). */
export const one = (v) => (isArr(v) ? (v.rows[0]?.[0] ?? null) : v);

/** A value as a number for arithmetic: empty is 0, TRUE is 1, number-like text counts, other text is #VALUE!. */
export function toNum(v) {
  v = one(v);
  if (typeof v === 'number') return v;
  if (v === null || v === undefined) return 0;
  if (typeof v === 'boolean') return v ? 1 : 0;
  if (isErr(v)) return v;
  const n = numberFromText(v);
  return n === null ? ERR['#VALUE!'] : n;
}

/** A value as text: numbers in General format, TRUE and FALSE in capitals, empty is "". */
export function toStr(v) {
  v = one(v);
  if (v === null || v === undefined) return '';
  if (typeof v === 'number') return generalText(v);
  if (typeof v === 'boolean') return v ? 'TRUE' : 'FALSE';
  if (isErr(v)) return v;
  return String(v);
}

/** A value as TRUE or FALSE: numbers are TRUE unless 0, empty is FALSE, "TRUE"/"FALSE" text counts, other text is
 *  #VALUE!. */
export function toBool(v) {
  v = one(v);
  if (typeof v === 'boolean') return v;
  if (v === null || v === undefined) return false;
  if (typeof v === 'number') return v !== 0;
  if (isErr(v)) return v;
  const u = String(v).toUpperCase();
  if (u === 'TRUE') return true;
  if (u === 'FALSE') return false;
  return ERR['#VALUE!'];
}

const rank = (v) => (typeof v === 'number' ? 0 : typeof v === 'string' ? 1 : 2);
/** Excel's comparison: numbers < text < TRUE/FALSE; text ignores case; an empty cell is 0, "" or FALSE next to the
 *  other side. Returns -1, 0 or 1. */
export function compare(a, b) {
  a = one(a); b = one(b);
  if (a === null || a === undefined) a = typeof b === 'string' ? '' : typeof b === 'boolean' ? false : 0;
  if (b === null || b === undefined) b = typeof a === 'string' ? '' : typeof a === 'boolean' ? false : 0;
  const ra = rank(a);
  const rb = rank(b);
  if (ra !== rb) return ra < rb ? -1 : 1;
  if (ra === 1) {
    const x = a.toLowerCase();
    const y = b.toLowerCase();
    return x < y ? -1 : x > y ? 1 : 0;
  }
  const x = Number(a);
  const y = Number(b);
  if (ra === 0 && Math.abs(x - y) <= 1e-12 * Math.max(1, Math.abs(x), Math.abs(y))) return 0;
  return x < y ? -1 : x > y ? 1 : 0;
}

/* ---------- dates ---------- */

const BASE = Date.UTC(1899, 11, 30);
const DAY = 86400000;

/** The serial number of a date (Excel's 1900 system, 29 Feb 1900 included like Excel). Month and day may overflow:
 *  (2026, 13, 1) is 1 Jan 2027, (2026, 3, 0) is 28 Feb 2026. */
export function serial(y, m, d) {
  let yy = Math.trunc(y);
  if (yy >= 0 && yy < 1900) yy += 1900;
  const s = Math.round((Date.UTC(yy, Math.trunc(m) - 1, Math.trunc(d)) - BASE) / DAY);
  return s < 61 ? s - 1 : s;
}

/** { y, m, d } of a serial number (60 is 29 Feb 1900, Excel's day that never was). */
export function fromSerial(n) {
  const s = Math.floor(n);
  if (s === 60) return { y: 1900, m: 2, d: 29 };
  const t = new Date(BASE + (s < 60 ? s + 1 : s) * DAY);
  return { y: t.getUTCFullYear(), m: t.getUTCMonth() + 1, d: t.getUTCDate() };
}

/** The serial of an ISO date text ('2026-04-15'), else null. */
export function isoSerial(text) {
  const d = ISO_DATE.exec(String(text || '').trim());
  return d ? serial(Number(d[1]), Number(d[2]), Number(d[3])) : null;
}

export const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
export const DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
/** 1 (Sunday) to 7 (Saturday), Excel's WEEKDAY(date, 1). */
export const weekday1 = (n) => ((((Math.floor(n) - 1) % 7) + 7) % 7) + 1;

/* ---------- number formats (cells and TEXT) ---------- */

/** Half away from zero at `d` decimals, on the 15-digit value (ROUND(2.675, 2) is 2.68 like Excel). */
export function roundHalf(x, d = 0) {
  const f = 10 ** d;
  const v = Number((Math.abs(x) * f).toPrecision(15));
  return (Math.sign(x) * Math.round(v)) / f;
}

const group = (intText) => intText.replace(/\B(?=(\d{3})+(?!\d))/g, ',');

function splitSections(fmt) {
  const out = [];
  let cur = '';
  let q = false;
  for (const ch of fmt) {
    if (ch === '"') q = !q;
    if (ch === ';' && !q) { out.push(cur); cur = ''; } else cur += ch;
  }
  out.push(cur);
  return out;
}

const isDateFormat = (f) => /(^|[^"\\])(d|m|y|yy|yyyy)/i.test(f.replace(/"[^"]*"/g, '')) && !/[0#]/.test(f.replace(/"[^"]*"/g, ''));

function dateText(n, f) {
  const { y, m, d } = fromSerial(n);
  const wd = weekday1(n) - 1;
  let out = '';
  let i = 0;
  const pad = (x) => String(x).padStart(2, '0');
  while (i < f.length) {
    const rest = f.slice(i);
    const q = /^"([^"]*)"/.exec(rest);
    if (q) { out += q[1]; i += q[0].length; continue; }
    if (rest[0] === '\\') { out += rest[1] || ''; i += 2; continue; }
    const tok = /^(yyyy|yy|mmmmm|mmmm|mmm|mm|m|dddd|ddd|dd|d)/i.exec(rest);
    if (tok) {
      const t = tok[1].toLowerCase();
      out += {
        yyyy: String(y), yy: pad(y % 100), mmmmm: MONTHS[m - 1][0], mmmm: MONTHS[m - 1], mmm: MONTHS[m - 1].slice(0, 3), mm: pad(m), m: String(m),
        dddd: DAYS[wd], ddd: DAYS[wd].slice(0, 3), dd: pad(d), d: String(d),
      }[t];
      i += tok[0].length;
      continue;
    }
    out += rest[0];
    i += 1;
  }
  return out;
}

// Splits a number format section into literal text before the digits, the digits pattern (0 # , .) and literal
// text after; quoted text and \x are literal. % outside quotes means "times 100".
function numberParts(f) {
  const toks = [];
  for (let i = 0; i < f.length;) {
    if (f[i] === '"') { const j = f.indexOf('"', i + 1); const e = j < 0 ? f.length : j; toks.push({ lit: f.slice(i + 1, e) }); i = e + 1; continue; }
    if (f[i] === '\\') { toks.push({ lit: f[i + 1] || '' }); i += 2; continue; }
    if (f[i] === '_' || f[i] === '*') { i += 2; continue; }
    toks.push({ ch: f[i] }); i += 1;
  }
  const digit = (t) => t.ch && /[0#]/.test(t.ch);
  const a = toks.findIndex(digit);
  if (a < 0) return null;
  let b = toks.length - 1;
  while (!digit(toks[b])) b -= 1;
  const text = (ts) => ts.map((t) => (t.lit !== undefined ? t.lit : t.ch)).join('');
  return { pre: text(toks.slice(0, a)), pattern: toks.slice(a, b + 1).map((t) => t.ch || '').join(''), post: text(toks.slice(b + 1)),
    pct: toks.some((t) => t.ch === '%') };
}

function numberText(n, f) {
  const p = numberParts(f);
  if (!p) return f.replace(/"([^"]*)"/g, '$1');
  const [ip, dp = ''] = p.pattern.split('.');
  const decimals = (dp.match(/[0#]/g) || []).length;
  const minDec = (dp.match(/0/g) || []).length;
  const minInt = (ip.match(/0/g) || []).length;
  const v = roundHalf(Math.abs(p.pct ? n * 100 : n), decimals);
  let [i, d = ''] = v.toFixed(decimals).split('.');
  if (decimals > minDec) d = d.replace(/0+$/, '').padEnd(minDec, '0');
  i = i.replace(/^0+/, '').padStart(minInt, '0');
  if (ip.includes(',')) i = group(i);
  return p.pre + i + (d ? `.${d}` : '') + p.post;
}

/** A value shown with a number format code. Empty and errors as they are; text through a text section or as it is. */
export function formatValue(v, fmt) {
  if (v === null || v === undefined) return '';
  if (isErr(v)) return v.code;
  if (typeof v === 'boolean') return v ? 'TRUE' : 'FALSE';
  if (typeof v === 'string') {
    const secs = fmt ? splitSections(fmt) : [];
    return secs.length === 4 ? secs[3].replace(/"([^"]*)"/g, '$1').replace('@', v) : v;
  }
  if (!fmt || /^general$/i.test(fmt)) return generalText(v, 10);
  if (fmt === '@') return generalText(v);
  const secs = splitSections(fmt);
  let f = secs[0];
  let neg = v < 0;
  if (v < 0 && secs.length > 1 && secs[1]) { f = secs[1]; neg = false; } else if (v === 0 && secs.length > 2 && secs[2]) f = secs[2];
  if (isDateFormat(f)) return dateText(v, f);
  const t = numberText(v, f);
  return neg && /[1-9]/.test(t) ? `-${t}` : t;
}
