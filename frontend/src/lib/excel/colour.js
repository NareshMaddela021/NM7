// nm7 spreadsheet engine: the colours of a formula's references (formula bar text and the matching cell outlines), in
// order of first appearance like Excel; the same reference twice keeps one colour. Small: the lesson page's scene uses it
// without the rest of the engine.
import { refsOf } from './formula.js';
import { addr, colName } from './refs.js';

export const COLOURS = 6;

const ranged = (x) => (x.a.col === x.b.col && x.a.row === x.b.row ? addr(x.a.col, x.a.row) : `${addr(x.a.col, x.a.row)}:${addr(x.b.col, x.b.row)}`);

/** [{ text, range, colour, s, e, a, b, cols }] for every reference of the formula text. */
export function coloured(text, maxRow = 30) {
  const seen = new Map();
  const out = [];
  for (const r of refsOf(text)) {
    const range = r.cols ? `${colName(r.a.col)}1:${colName(r.b.col)}${maxRow}` : ranged(r);
    if (!seen.has(range)) seen.set(range, seen.size % COLOURS);
    out.push({ ...r, range, colour: seen.get(range) });
  }
  return out;
}

/** The formula text cut into pieces for the formula bar: [{ text, colour? }] (colour on references only). */
export function pieces(text) {
  const s = String(text ?? '');
  if (!s.startsWith('=')) return [{ text: s }];
  const out = [];
  let at = 0;
  for (const r of coloured(s)) {
    if (r.s > at) out.push({ text: s.slice(at, r.s) });
    out.push({ text: s.slice(r.s, r.e), colour: r.colour });
    at = r.e;
  }
  if (at < s.length) out.push({ text: s.slice(at) });
  return out;
}
