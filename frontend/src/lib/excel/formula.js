// nm7 spreadsheet engine: reading a formula. tokenize() splits "=B2*C2*$F$1" into tokens with their positions (the
// formula bar colours each reference with them), parse() builds the tree the evaluator walks, print() writes a tree
// back as formula text (the "How Excel works it out" tracker prints each step with it), and shiftFormula() is copy,
// fill down and fill right: every reference without $ moves by the same rows and columns.
// Excel's order: ranges (:), negation (-), percent (%), ^, * and /, + and -, & (join text), then = <> < > <= >=.
import { ERROR_CODES, generalText } from './values.js';
import { MAX_COLS, MAX_ROWS, colIndex, colName, parseRef, refText, shiftRef } from './refs.js';

const FN = /^[A-Za-z_][A-Za-z0-9_.]*(?=\s*\()/;
const REF = /^\$?[A-Za-z]{1,3}\$?[0-9]{1,6}(?![A-Za-z0-9_(])/;
const COLS = /^(\$?)([A-Za-z]{1,3}):(\$?)([A-Za-z]{1,3})(?![A-Za-z0-9_(])/;
const NAME = /^[A-Za-z_][A-Za-z0-9_.]*/;
const NUM = /^(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?/;
const TABLE = /^([A-Za-z_][A-Za-z0-9_.]*)?\[/;
const OPS = ['<>', '<=', '>=', '+', '-', '*', '/', '^', '&', '=', '<', '>', '%', ',', ';', '(', ')', '{', '}', ':'];

export class FormulaError extends Error {}

/** What is inside a structured reference's brackets (Excel Tables, lesson 12.2): Sales[Amount] is { col: 'AMOUNT' },
 *  Sales[@Amount] and Sales[@[Unit Price]] are { col, at: true } (this row), Sales[#All] / [#Data] / [#Headers] are
 *  { part }, Sales[[Qty]:[Amount]] is { col, col2 }. Anything else is { bad: true } (it gives #REF!). */
function tableSpec(inner) {
  const s = inner.trim();
  const plain = (x) => x.trim().replace(/^\[(.*)\]$/, '$1').trim().toUpperCase();
  let m;
  if ((m = /^@\s*(.+)$/.exec(s)) && !/[[\]]/.test(plain(m[1]))) return { col: plain(m[1]), at: true };
  if ((m = /^#(all|data|headers)$/i.exec(s))) return { part: m[1].toLowerCase() };
  if ((m = /^\[([^[\]]+)\]\s*:\s*\[([^[\]]+)\]$/.exec(s))) return { col: plain(m[1]), col2: plain(m[2]) };
  if (s && !/[[\]]/.test(plain(s)) && !s.startsWith('#')) return { col: plain(s) };
  return { bad: true };
}

/** Tokens of a formula (with or without its leading =): { t, text, s, e, ... }. t: num, str, bool, err, ref, cols,
 *  fn, name, sref (a table reference: Sales[Amount], [@Qty]), op, ws. Never throws: an unknown character is an op token
 *  the parser refuses. */
export function tokenize(src) {
  const text = String(src || '');
  const out = [];
  let i = text.startsWith('=') ? 1 : 0;
  while (i < text.length) {
    const rest = text.slice(i);
    let m;
    const push = (tok, len) => { out.push({ ...tok, text: text.slice(i, i + len), s: i, e: i + len }); i += len; };
    if ((m = /^\s+/.exec(rest))) { push({ t: 'ws' }, m[0].length); continue; }
    if (rest[0] === '"') {
      let j = 1;
      let v = '';
      while (j < rest.length) {
        if (rest[j] === '"') { if (rest[j + 1] === '"') { v += '"'; j += 2; continue; } break; }
        v += rest[j]; j += 1;
      }
      push({ t: 'str', v, open: j >= rest.length }, Math.min(j + 1, rest.length));
      continue;
    }
    if (rest[0] === '#') {
      const code = ERROR_CODES.find((c) => rest.toUpperCase().startsWith(c));
      if (code) { push({ t: 'err', v: code }, code.length); continue; }
    }
    if ((m = NUM.exec(rest))) { push({ t: 'num', v: Number(m[0]) }, m[0].length); continue; }
    if ((m = TABLE.exec(rest))) {
      let depth = 0;
      let j = m[0].length - 1;
      for (; j < rest.length; j += 1) { if (rest[j] === '[') depth += 1; if (rest[j] === ']') { depth -= 1; if (depth === 0) break; } }
      if (depth === 0) {
        const start = m[0].length;
        push({ t: 'sref', table: m[1] ? m[1].toUpperCase() : null, spec: tableSpec(rest.slice(start, j)) }, j + 1);
        continue;
      }
    }
    if ((m = FN.exec(rest))) { push({ t: 'fn', name: m[0].toUpperCase() }, m[0].length); continue; }
    if ((m = COLS.exec(rest))) {
      const a = colIndex(m[2]); const b = colIndex(m[4]);
      push({ t: 'cols', a: { col: a, abs: m[1] === '$' }, b: { col: b, abs: m[3] === '$' } }, m[0].length);
      continue;
    }
    if ((m = REF.exec(rest)) && parseRef(m[0])) { push({ t: 'ref', ref: parseRef(m[0]) }, m[0].length); continue; }
    if ((m = NAME.exec(rest))) {
      const u = m[0].toUpperCase();
      push(u === 'TRUE' || u === 'FALSE' ? { t: 'bool', v: u === 'TRUE' } : { t: 'name', v: u }, m[0].length);
      continue;
    }
    const op = OPS.find((o) => rest.startsWith(o));
    push({ t: 'op', v: op || rest[0] }, op ? op.length : 1);
  }
  return out;
}

/** The tree of a formula. Nodes: num, str, bool, err {v}; ref {ref}; range {a, b} (refs); cols {a, b}; fn {name,
 *  args}; bin {op, l, r}; neg {x}; plus {x}; pct {x}; paren {x}; arr {rows}; missing; name {v}. Throws FormulaError
 *  when the formula cannot be read. */
export function parse(src) {
  const toks = tokenize(src).filter((t) => t.t !== 'ws');
  let k = 0;
  const peek = () => toks[k];
  const isOp = (v) => peek()?.t === 'op' && peek().v === v;
  const take = () => toks[k++];
  const expect = (v) => { if (!isOp(v)) throw new FormulaError(`Expected ${v}`); take(); };
  const binary = (next, ops) => () => {
    let l = next();
    while (peek()?.t === 'op' && ops.includes(peek().v)) { const op = take().v; l = { k: 'bin', op, l, r: next() }; }
    return l;
  };
  const primary = () => {
    const t = take();
    if (!t) throw new FormulaError('The formula ends too soon');
    if (t.t === 'num') return { k: 'num', v: t.v };
    if (t.t === 'str') { if (t.open) throw new FormulaError('A text in quotes is not closed'); return { k: 'str', v: t.v }; }
    if (t.t === 'bool') return { k: 'bool', v: t.v };
    if (t.t === 'err') return { k: 'err', v: t.v };
    if (t.t === 'name') return { k: 'name', v: t.v };
    if (t.t === 'sref') return { k: 'sref', table: t.table, spec: t.spec, text: t.text };
    if (t.t === 'cols') return { k: 'cols', a: t.a, b: t.b };
    if (t.t === 'ref') {
      if (isOp(':') && toks[k + 1]?.t === 'ref') { take(); const b = take().ref; return { k: 'range', a: t.ref, b }; }
      return { k: 'ref', ref: t.ref };
    }
    if (t.t === 'fn') {
      expect('(');
      const args = [];
      if (isOp(')')) { take(); return { k: 'fn', name: t.name, args }; }
      for (;;) {
        if (isOp(',') || isOp(')')) args.push({ k: 'missing' }); else args.push(comparison());
        if (isOp(',')) { take(); continue; }
        expect(')');
        return { k: 'fn', name: t.name, args };
      }
    }
    if (t.t === 'op' && t.v === '(') { const x = comparison(); expect(')'); return { k: 'paren', x }; }
    if (t.t === 'op' && t.v === '{') {
      const rows = [[]];
      for (;;) {
        const neg = isOp('-') ? (take(), true) : false;
        const c = take();
        if (!c || !['num', 'str', 'bool', 'err'].includes(c.t)) throw new FormulaError('Arrays in { } hold only values');
        rows[rows.length - 1].push(c.t === 'num' && neg ? { k: 'num', v: -c.v } : { k: c.t, v: c.v });
        if (isOp(',')) { take(); continue; }
        if (isOp(';')) { take(); rows.push([]); continue; }
        expect('}');
        return { k: 'arr', rows };
      }
    }
    throw new FormulaError(`Unexpected ${t.text}`);
  };
  const args = () => {
    expect('(');
    const out = [];
    if (isOp(')')) { take(); return out; }
    for (;;) {
      if (isOp(',') || isOp(')')) out.push({ k: 'missing' }); else out.push(comparison());
      if (isOp(',')) { take(); continue; }
      expect(')');
      return out;
    }
  };
  // a call of a LAMBDA written in place: =LAMBDA(x, x*2)(A2) (lesson 14.2)
  const callable = (x) => (x.k === 'fn' && x.name === 'LAMBDA') || x.k === 'call' || x.k === 'paren' || x.k === 'name';
  const postfix = () => {
    let x = primary();
    while (isOp('(') && callable(x)) x = { k: 'call', f: x, args: args() };
    while (isOp('%')) { take(); x = { k: 'pct', x }; }
    return x;
  };
  const unary = () => {
    if (isOp('-')) { take(); return { k: 'neg', x: unary() }; }
    if (isOp('+')) { take(); return { k: 'plus', x: unary() }; }
    return postfix();
  };
  const power = binary(unary, ['^']);
  const mult = binary(power, ['*', '/']);
  const add = binary(mult, ['+', '-']);
  const concat = binary(add, ['&']);
  const comparison = binary(concat, ['=', '<>', '<', '>', '<=', '>=']);
  if (!toks.length) throw new FormulaError('The formula is empty');
  const tree = comparison();
  if (k < toks.length) throw new FormulaError(`Unexpected ${toks[k].text}`);
  return tree;
}

/** Is this text a formula (starts with =)? */
export const isFormula = (raw) => typeof raw === 'string' && raw.startsWith('=') && raw.length > 1;

const quote = (s) => `"${String(s).replace(/"/g, '""')}"`;
const colRef = (c) => `${c.abs ? '$' : ''}${colName(c.col)}`;

/** Formula text of a tree (no leading =). `show(v)` prints a worked-out value node ({k: 'val'}). */
export function print(n, show = String) {
  const p = (x) => print(x, show);
  switch (n.k) {
    case 'num': return generalText(n.v);
    case 'str': return quote(n.v);
    case 'bool': return n.v ? 'TRUE' : 'FALSE';
    case 'err': return n.v;
    case 'name': return n.v;
    case 'sref': return n.text;
    case 'call': return `${p(n.f)}(${n.args.map(p).join(',')})`;
    case 'missing': return '';
    case 'ref': return refText(n.ref);
    case 'range': return `${refText(n.a)}:${refText(n.b)}`;
    case 'cols': return `${colRef(n.a)}:${colRef(n.b)}`;
    case 'fn': return `${n.name}(${n.args.map(p).join(',')})`;
    case 'bin': return `${p(n.l)}${n.op}${p(n.r)}`;
    case 'neg': return `-${p(n.x)}`;
    case 'plus': return `+${p(n.x)}`;
    case 'pct': return `${p(n.x)}%`;
    case 'paren': return `(${p(n.x)})`;
    case 'arr': return `{${n.rows.map((r) => r.map(p).join(',')).join(';')}}`;
    case 'val': return show(n.v);
    default: throw new FormulaError(`Unknown node ${n.k}`);
  }
}

/** Every reference of a formula in order of appearance: [{ text, ref | range, s, e }] (a range A1:B3 is one item). */
export function refsOf(src) {
  const toks = tokenize(src);
  const out = [];
  for (let k = 0; k < toks.length; k += 1) {
    const t = toks[k];
    if (t.t === 'ref') {
      const colon = toks[k + 1];
      const b = toks[k + 2];
      if (colon?.t === 'op' && colon.v === ':' && b?.t === 'ref') {
        out.push({ text: `${t.text}:${b.text}`, a: t.ref, b: b.ref, s: t.s, e: b.e });
        k += 2;
      } else out.push({ text: t.text, a: t.ref, b: t.ref, s: t.s, e: t.e });
    } else if (t.t === 'cols') out.push({ text: t.text, cols: true, a: { col: t.a.col, row: 0 }, b: { col: t.b.col, row: MAX_ROWS - 1 }, s: t.s, e: t.e });
  }
  return out;
}

/** The formula copied (dRow, dCol) away: references without $ move, references with $ stay. A reference pushed off
 *  the sheet becomes #REF!. Everything else (spaces, case of text) is kept as typed. */
export function shiftFormula(src, dRow, dCol) {
  if (!isFormula(src)) return src;
  let out = '';
  let at = 0;
  for (const t of tokenize(src)) {
    let rep = null;
    if (t.t === 'ref') { const r = shiftRef(t.ref, dRow, dCol); rep = r ? refText(r) : '#REF!'; }
    if (t.t === 'cols') {
      const mv = (c) => (c.abs ? c.col : c.col + dCol);
      const a = mv(t.a); const b = mv(t.b);
      rep = a < 0 || b < 0 || a >= MAX_COLS || b >= MAX_COLS ? '#REF!' : `${colRef({ ...t.a, col: a })}:${colRef({ ...t.b, col: b })}`;
    }
    if (rep !== null) { out += src.slice(at, t.s) + rep; at = t.e; }
  }
  return out + src.slice(at);
}

/** The formula with one reference's $ signs changed (F4): the reference token starting at `pos` gets `next(ref)`. */
export function replaceRefAt(src, pos, next) {
  const t = tokenize(src).find((x) => x.t === 'ref' && x.s === pos);
  if (!t) return src;
  return src.slice(0, t.s) + refText(next(t.ref)) + src.slice(t.e);
}

/** Does the formula read the sheet: a cell or range, a table reference, or a name the sheet defines (`known`: the
 *  sheet's names and tables in capitals)? A typed number, or LET names alone, do not. */
export function readsCells(src, known = []) {
  const k = new Set([...known].map((x) => String(x).toUpperCase()));
  return tokenize(src).some((t) => ['ref', 'cols', 'sref'].includes(t.t) || (t.t === 'name' && k.has(t.v)));
}

/** Function names a formula uses, in capitals. */
export const functionsOf = (src) => [...new Set(tokenize(src).filter((t) => t.t === 'fn').map((t) => t.name))];

/** The formula as Excel writes it back after Enter: function names and references in capitals (text in quotes kept). */
export function normalize(src) {
  if (!isFormula(src)) return src;
  let out = '';
  let at = 0;
  for (const t of tokenize(src)) {
    if (['fn', 'ref', 'cols', 'bool', 'err'].includes(t.t)) { out += src.slice(at, t.s) + t.text.toUpperCase(); at = t.e; }
  }
  return out + src.slice(at);
}
