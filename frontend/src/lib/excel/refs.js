// nm7 spreadsheet engine: cell addresses. Columns and rows are 0-based inside the engine (A1 is col 0, row 0); people
// see letters and 1-based rows. A reference keeps its $ signs: absCol ($A1), absRow (A$1), both ($A$1) or none (A1).
// Plain module (explicit .js imports elsewhere) so the node lesson script can import it too.

export const MAX_COLS = 702; // A to ZZ
export const MAX_ROWS = 100000;

/** 0 -> A, 25 -> Z, 26 -> AA. */
export function colName(c) {
  let s = '';
  let n = c + 1;
  while (n > 0) {
    const m = (n - 1) % 26;
    s = String.fromCharCode(65 + m) + s;
    n = Math.floor((n - 1) / 26);
  }
  return s;
}

/** A -> 0, Z -> 25, AA -> 26. */
export const colIndex = (name) => [...String(name).toUpperCase()].reduce((n, ch) => n * 26 + ch.charCodeAt(0) - 64, 0) - 1;

const REF = /^(\$?)([A-Za-z]{1,3})(\$?)([0-9]{1,6})$/;

/** 'B$2' -> { col: 1, row: 1, absCol: false, absRow: true } (null when it is not a cell address). */
export function parseRef(text) {
  const m = REF.exec(String(text || '').trim());
  if (!m) return null;
  const col = colIndex(m[2]);
  const row = Number(m[4]) - 1;
  if (col < 0 || col >= MAX_COLS || row < 0 || row >= MAX_ROWS) return null;
  return { col, row, absCol: m[1] === '$', absRow: m[3] === '$' };
}

export const refText = (r) => `${r.absCol ? '$' : ''}${colName(r.col)}${r.absRow ? '$' : ''}${r.row + 1}`;
/** The plain address of a cell: (1, 1) -> 'B2'. */
export const addr = (col, row) => `${colName(col)}${row + 1}`;
/** 'B$2' -> 'B2'. */
export const plain = (text) => { const r = parseRef(text); return r ? addr(r.col, r.row) : null; };

/** 'A1:C3' or 'B2' -> { c1, r1, c2, r2 } (sorted corners), null when not a range. */
export function parseRange(text) {
  const parts = String(text || '').split(':');
  if (parts.length > 2) return null;
  const a = parseRef(parts[0]);
  const b = parts.length === 2 ? parseRef(parts[1]) : a;
  if (!a || !b) return null;
  return { c1: Math.min(a.col, b.col), r1: Math.min(a.row, b.row), c2: Math.max(a.col, b.col), r2: Math.max(a.row, b.row) };
}

export const rangeText = (g) => (g.c1 === g.c2 && g.r1 === g.r2 ? addr(g.c1, g.r1) : `${addr(g.c1, g.r1)}:${addr(g.c2, g.r2)}`);

/** Every cell address of a range, row by row. */
export function cellsIn(text) {
  const g = typeof text === 'string' ? parseRange(text) : text;
  if (!g) return [];
  const out = [];
  for (let r = g.r1; r <= g.r2; r += 1) for (let c = g.c1; c <= g.c2; c += 1) out.push(addr(c, r));
  return out;
}

export const inRange = (g, col, row) => col >= g.c1 && col <= g.c2 && row >= g.r1 && row <= g.r2;

/** A reference moved by (dRow, dCol) the way copying or filling moves it: only the parts without $ move. Null when it
 *  would leave the sheet (Excel then writes #REF!). */
export function shiftRef(r, dRow, dCol) {
  const col = r.absCol ? r.col : r.col + dCol;
  const row = r.absRow ? r.row : r.row + dRow;
  if (col < 0 || row < 0 || col >= MAX_COLS || row >= MAX_ROWS) return null;
  return { ...r, col, row };
}

/** F4 on a reference: A1 -> $A$1 -> A$1 -> $A1 -> A1. */
export function cycleRef(r) {
  if (!r.absCol && !r.absRow) return { ...r, absCol: true, absRow: true };
  if (r.absCol && r.absRow) return { ...r, absCol: false, absRow: true };
  if (!r.absCol && r.absRow) return { ...r, absCol: true, absRow: false };
  return { ...r, absCol: false, absRow: false };
}

/** What a reference's $ signs lock: 'full', 'row', 'col' or '' (nothing). */
export const lockOf = (r) => (r.absCol && r.absRow ? 'full' : r.absRow ? 'row' : r.absCol ? 'col' : '');
