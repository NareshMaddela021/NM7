// nm7 spreadsheet engine: working out a formula tree. evalNode(node, ctx) gives a value (values.js); ctx knows the
// sheet: get(col, row) for a cell's value, the current cell (col, row), the used size (maxRow, maxCol) for whole
// columns like A:A, and today's serial for TODAY(). Operators work on single values or, like Excel 365, on whole blocks
// at once (B2:B5*C2:C5 gives 4 answers that spill). Errors travel: the first error met is the answer.
import { ERR, Arr, compare, isArr, isErr, isLambda, toNum, toStr } from './values.js';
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

/** A name's value: a LET or LAMBDA name in scope, then a name the sheet defines (a named range or a named LAMBDA,
 *  ctx.name), then an Excel Table's data (ctx.table); else #NAME?. */
export function nameValue(v, ctx) {
  if (ctx.scope && v in ctx.scope) return ctx.scope[v];
  const named = ctx.name?.(v);
  if (named !== undefined) return named;
  const t = ctx.table?.(v);
  if (t) return rangeValue(ctx, t.c1, t.r1 + 1, t.c2, t.r2);
  return ERR['#NAME?'];
}

/** A structured reference (lesson 12.2): Sales[Amount] the column's data, Sales[@Amount] the cell on this row,
 *  Sales[#All] / [#Data] / [#Headers], Sales[[Qty]:[Amount]]. [@Amount] with no table name reads the table whose data
 *  rows hold this cell's row, the one the cell sits in when two tables share the row. A table or column that is not
 *  there is #REF!. */
export function tableRefValue(n, ctx) {
  const t = n.table ? ctx.table?.(n.table) : ctx.tableAt?.(ctx.row, ctx.col);
  const s = n.spec || {};
  if (!t || s.bad) return ERR['#REF!'];
  if (s.part === 'all') return rangeValue(ctx, t.c1, t.r1, t.c2, t.r2);
  if (s.part === 'data') return rangeValue(ctx, t.c1, t.r1 + 1, t.c2, t.r2);
  if (s.part === 'headers') return rangeValue(ctx, t.c1, t.r1, t.c2, t.r1);
  const colOf = (name) => {
    for (let c = t.c1; c <= t.c2; c += 1) if (String(ctx.get(c, t.r1) ?? '').trim().toUpperCase() === name) return c;
    return -1;
  };
  const c = colOf(s.col);
  if (c < 0) return ERR['#REF!'];
  if (s.at) return ctx.row > t.r1 && ctx.row <= t.r2 ? ctx.get(c, ctx.row) : ERR['#VALUE!'];
  const c2 = s.col2 ? colOf(s.col2) : c;
  if (c2 < 0) return ERR['#REF!'];
  return rangeValue(ctx, c, t.r1 + 1, c2, t.r2);
}

export function evalNode(n, ctx) {
  switch (n.k) {
    case 'num': case 'str': case 'bool': return n.v;
    case 'err': return ERR[n.v] || ERR['#VALUE!'];
    case 'val': return n.v;
    case 'name': return nameValue(n.v, ctx);
    case 'sref': return tableRefValue(n, ctx);
    case 'call': {
      const f = evalNode(n.f, ctx);
      if (isErr(f)) return f;
      if (!isLambda(f)) return ERR['#VALUE!'];
      return f.call(n.args.map((a) => evalNode(a, ctx)));
    }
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
      if (!f) {
        // a LAMBDA by name: a LET name or a name the sheet defines, like GST(B2) (lesson 14.2)
        const own = ctx.scope && n.name in ctx.scope ? ctx.scope[n.name] : ctx.name?.(n.name);
        return isLambda(own) ? own.call(n.args.map((a) => evalNode(a, ctx))) : ERR['#NAME?'];
      }
      if (f.min !== undefined && n.args.length < f.min) return ERR['#VALUE!'];
      if (f.max !== undefined && n.args.length > f.max) return ERR['#VALUE!'];
      const thunks = n.args.map((a) => () => evalNode(a, ctx));
      try {
        return f.lazy ? f.fn(thunks, ctx, n.args, evalNode) : f.fn(thunks.map((t) => t()), ctx, n.args);
      } catch (e) {
        if (isErr(e)) return e;
        throw e;
      }
    }
    default: return ERR['#VALUE!'];
  }
}
