// nm7 spreadsheet engine: working out a formula tree. evalNode(node, ctx) gives a value (values.js); ctx knows the
// sheet: get(col, row) for a cell's value, the current cell (col, row), the used size (maxRow, maxCol) for whole
// columns like A:A, and today's serial for TODAY(). Operators work on single values or, like Excel 365, on whole blocks
// at once (B2:B5*C2:C5 gives 4 answers that spill). Errors travel: the first error met is the answer.
import { ERR, Arr, compare, isArr, isErr, toNum, toStr } from './values.js';
import { FUNCTIONS } from './functions.js';

/** One item of a block for broadcasting: a single row or column stretches; outside the block is #N/A. */
export function pick(a, r, c) {
  const rr = a.h === 1 ? 0 : r;
  const cc = a.w === 1 ? 0 : c;
  return rr < a.h && cc < a.w ? a.rows[rr][cc] : ERR['#N/A'];
}

/** f applied item by item when a or b is a block (the bigger size wins), else once. */
export function lift2(a, b, f) {
  if (!isArr(a) && !isArr(b)) return f(a, b);
  const A = isArr(a) ? a : new Arr([[a]]);
  const B = isArr(b) ? b : new Arr([[b]]);
  const h = Math.max(A.h, B.h);
  const w = Math.max(A.w, B.w);
  const rows = [];
  for (let r = 0; r < h; r += 1) {
    const row = [];
    for (let c = 0; c < w; c += 1) row.push(f(pick(A, r, c), pick(B, r, c)));
    rows.push(row);
  }
  return new Arr(rows);
}

const lift1 = (a, f) => (isArr(a) ? new Arr(a.rows.map((row) => row.map(f))) : f(a));

function arith(op, x, y) {
  if (isErr(x)) return x;
  if (isErr(y)) return y;
  const a = toNum(x);
  if (isErr(a)) return a;
  const b = toNum(y);
  if (isErr(b)) return b;
  switch (op) {
    case '+': return a + b;
    case '-': return a - b;
    case '*': return a * b;
    case '/': return b === 0 ? ERR['#DIV/0!'] : a / b;
    case '^': {
      if (a === 0 && b === 0) return ERR['#NUM!'];
      const v = a ** b;
      return Number.isFinite(v) ? v : ERR['#NUM!'];
    }
    default: return ERR['#VALUE!'];
  }
}

const empty = (v) => v === null || v === undefined;

export function binary(op, x, y) {
  return lift2(x, y, (a, b) => {
    if (isErr(a)) return a;
    if (isErr(b)) return b;
    if (op === '&') return toStr(a) + toStr(b);
    if (['=', '<>', '<', '>', '<=', '>='].includes(op)) {
      const c = compare(empty(a) ? null : a, empty(b) ? null : b);
      return { '=': c === 0, '<>': c !== 0, '<': c < 0, '>': c > 0, '<=': c <= 0, '>=': c >= 0 }[op];
    }
    return arith(op, a, b);
  });
}

/** The value of a range on the sheet, as a block that remembers where it came from. */
export function rangeValue(ctx, c1, r1, c2, r2) {
  const rows = [];
  for (let r = Math.min(r1, r2); r <= Math.max(r1, r2); r += 1) {
    const row = [];
    for (let c = Math.min(c1, c2); c <= Math.max(c1, c2); c += 1) row.push(ctx.get(c, r));
    rows.push(row);
  }
  return new Arr(rows, { c1: Math.min(c1, c2), r1: Math.min(r1, r2), c2: Math.max(c1, c2), r2: Math.max(r1, r2) });
}

export function evalNode(n, ctx) {
  switch (n.k) {
    case 'num': case 'str': case 'bool': return n.v;
    case 'err': return ERR[n.v] || ERR['#VALUE!'];
    case 'val': return n.v;
    case 'name': return ERR['#NAME?'];
    case 'missing': return null;
    case 'ref': return ctx.get(n.ref.col, n.ref.row);
    case 'range': return rangeValue(ctx, n.a.col, n.a.row, n.b.col, n.b.row);
    case 'cols': return rangeValue(ctx, n.a.col, 0, n.b.col, Math.max(0, ctx.maxRow ?? 0));
    case 'paren': return evalNode(n.x, ctx);
    case 'neg': return lift1(evalNode(n.x, ctx), (v) => { const a = toNum(v); return isErr(a) ? a : -a; });
    case 'plus': return evalNode(n.x, ctx);
    case 'pct': return lift1(evalNode(n.x, ctx), (v) => { const a = toNum(v); return isErr(a) ? a : a / 100; });
    case 'bin': return binary(n.op, evalNode(n.l, ctx), evalNode(n.r, ctx));
    case 'arr': return new Arr(n.rows.map((row) => row.map((x) => evalNode(x, ctx))));
    case 'fn': {
      const f = FUNCTIONS[n.name];
      if (!f) return ERR['#NAME?'];
      if (f.min !== undefined && n.args.length < f.min) return ERR['#VALUE!'];
      if (f.max !== undefined && n.args.length > f.max) return ERR['#VALUE!'];
      const thunks = n.args.map((a) => () => evalNode(a, ctx));
      try {
        return f.lazy ? f.fn(thunks, ctx, n.args) : f.fn(thunks.map((t) => t()), ctx, n.args);
      } catch (e) {
        if (isErr(e)) return e;
        throw e;
      }
    }
    default: return ERR['#VALUE!'];
  }
}
