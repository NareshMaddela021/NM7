// nm7 spreadsheet engine: "How Excel works it out", the tracker under every Step through. Like pressing F9 on each part
// of a formula: first every reference is replaced by what is in the cell (a range by its values in { }), then the
// innermost part is worked out, one piece at a time, until only the answer is left.
//   =B2*C2*$F$1  ->  =900*2*0.18  ->  =1800*0.18  ->  =324
// IF, IFS and IFERROR pick their branch as soon as the test is known (the branch not taken is never worked out).
import { parse, print } from './formula.js';
import { evalNode, rangeValue } from './evaluate.js';
import { Arr, generalText, isArr, isErr, tidy } from './values.js';

const MAX_STEPS = 24;
const MAX_CELLS = 12; // a bigger range stays as its address

/** A worked-out value as formula text: 324, "Pune", TRUE, #N/A, {1,2;3,4}. */
export function showVal(v) {
  if (v === null || v === undefined) return '0';
  if (typeof v === 'number') return generalText(tidy(v));
  if (typeof v === 'boolean') return v ? 'TRUE' : 'FALSE';
  if (isErr(v)) return v.code;
  if (isArr(v)) return `{${v.rows.map((r) => r.map((x) => (x === null || x === undefined ? '0' : typeof x === 'string' ? `"${x.replace(/"/g, '""')}"` : showVal(x))).join(',')).join(';')}}`;
  return `"${String(v).replace(/"/g, '""')}"`;
}

const isValue = (n) => ['num', 'str', 'bool', 'err', 'val'].includes(n.k);
const val = (v) => ({ k: 'val', v });

/** One step: the first node (left to right, inside first) whose parts are all values is worked out. Returns the new
 *  tree, or null when there is nothing left to do. */
function reduce(n, ctx) {
  if (isValue(n)) return null;
  switch (n.k) {
    case 'paren': {
      if (isValue(n.x)) return n.x;
      const x = reduce(n.x, ctx);
      if (!x) return null;
      return isValue(x) ? x : { ...n, x };
    }
    case 'neg': case 'plus': case 'pct': {
      if (isValue(n.x)) return val(evalNode(n, ctx));
      const x = reduce(n.x, ctx);
      return x && { ...n, x };
    }
    case 'bin': {
      if (!isValue(n.l)) { const l = reduce(n.l, ctx); return l && { ...n, l }; }
      if (!isValue(n.r)) { const r = reduce(n.r, ctx); return r && { ...n, r }; }
      return val(evalNode(n, ctx));
    }
    case 'fn': {
      const a = n.args;
      // LET and LAMBDA work with names: shown worked out in one go
      if (['LET', 'LAMBDA'].includes(n.name)) return val(evalNode(n, ctx));
      if (['IF', 'IFERROR', 'IFNA'].includes(n.name) && a.length >= 2) {
        if (!isValue(a[0])) { const x = reduce(a[0], ctx); return x && { ...n, args: [x, ...a.slice(1)] }; }
        const first = evalNode(a[0], ctx);
        if (n.name === 'IF' && !isArr(first) && !isErr(first)) {
          const yes = evalNode({ k: 'fn', name: 'AND', args: [a[0]] }, ctx);
          if (isErr(yes)) return val(yes);
          const branch = yes ? a[1] : a[2];
          return !branch ? val(false) : branch.k === 'missing' ? val(0) : branch;
        }
        if (n.name !== 'IF' && !isArr(first)) {
          const caught = n.name === 'IFERROR' ? isErr(first) : isErr(first) && first.code === '#N/A';
          return caught ? a[1] : a[0];
        }
      }
      if (n.name === 'IFS' && a.length >= 2) {
        if (!isValue(a[0])) { const x = reduce(a[0], ctx); return x && { ...n, args: [x, ...a.slice(1)] }; }
        const yes = evalNode({ k: 'fn', name: 'AND', args: [a[0]] }, ctx);
        if (isErr(yes)) return val(yes);
        if (yes) return a[1];
        return a.length > 2 ? { ...n, args: a.slice(2) } : val(evalNode({ k: 'fn', name: 'NA', args: [] }, ctx));
      }
      for (let k = 0; k < a.length; k += 1) {
        if (a[k].k === 'missing' || isValue(a[k]) || a[k].k === 'range' || a[k].k === 'cols' || a[k].k === 'arr') continue;
        const x = reduce(a[k], ctx);
        if (x) return { ...n, args: a.map((y, j) => (j === k ? x : y)) };
      }
      return val(evalNode(n, ctx));
    }
    case 'arr': return val(evalNode(n, ctx));
    default: return val(evalNode(n, ctx));
  }
}

/** Replace references by their values (ranges up to 12 cells by their values in { }; ROW and COLUMN keep theirs). */
function substitute(n, ctx) {
  if (n.k === 'ref') return val(ctx.get(n.ref.col, n.ref.row) ?? 0);
  if (n.k === 'range') {
    const v = rangeValue(ctx, n.a.col, n.a.row, n.b.col, n.b.row);
    return v.h * v.w <= MAX_CELLS ? val(new Arr(v.rows)) : n;
  }
  if (n.k === 'fn') return ['ROW', 'COLUMN'].includes(n.name) ? val(evalNode(n, ctx)) : { ...n, args: n.args.map((a) => substitute(a, ctx)) };
  if (n.k === 'bin') return { ...n, l: substitute(n.l, ctx), r: substitute(n.r, ctx) };
  if (n.x) return { ...n, x: substitute(n.x, ctx) };
  return n;
}

/** The steps of working out a formula typed in `at` on `sheet`: ['=B2*C2*$F$1', '=900*2*0.18', '=1800*0.18', '=324'].
 *  The last line is the answer as a value (formula text style); the cell may show it formatted (18%). */
export function explain(sheet, formula, at) {
  sheet.calc();
  const m = /^([A-Z]+)(\d+)$/.exec(at || 'A1');
  const col = m ? [...m[1]].reduce((x, ch) => x * 26 + ch.charCodeAt(0) - 64, 0) - 1 : 0;
  const row = m ? Number(m[2]) - 1 : 0;
  const ctx = sheet.ctxAt(col, row);
  let tree = parse(formula);
  const lines = [`=${print(tree, showVal)}`];
  const add = (t) => { const s = `=${print(t, showVal)}`; if (s !== lines[lines.length - 1]) lines.push(s); };
  tree = substitute(tree, ctx);
  add(tree);
  for (let k = 0; k < MAX_STEPS && !isValue(tree); k += 1) {
    const next = reduce(tree, ctx);
    if (!next) break;
    tree = next;
    add(tree);
  }
  if (!isValue(tree)) add(val(evalNode(tree, ctx)));
  return lines;
}
