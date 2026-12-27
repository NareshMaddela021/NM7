// nm7 spreadsheet engine: a sheet. It holds what was typed in each cell (a number, text, or a formula starting with =)
// and works out every value, recalculating when something changes, the way Excel does: a formula that gives a block
// spills into the cells beside and under it (#SPILL! when they are not empty), a formula that refers to itself is a
// circle (#CYCLE!), an empty result shows 0. fill() is the fill handle: copy the first cell's formula over a range,
// moving the references without $.
// A sheet in lesson and task files (content/courses/README.md, Excel section):
//   { "rows": [["Item", "Price"], ["Mouse", 450]], "cells": {"E1": "=B2"}, "fmt": {"B2:B5": "₹#,##0"}, "today": "2026-04-15" }
// rows start at A1; text that looks like an ISO date ("2026-04-15") becomes a date like typing it in Excel; text
// starting with ' stays text ("'900" is the text 900).
// Chapter 12: "names": { "Rate": "$F$1", "Prices": "B2:B9", "GST": "=LAMBDA(amt, amt*18%)" } are names from the Name
// Manager (a named range, a constant or a LAMBDA); "tables": { "Sales": "A1:D9" } are Excel Tables (Ctrl+T), the
// header row first. A table grows down by itself when the row under it gets a value in its first column, like typing
// under a table in Excel. Formulas read them as Rate, Sales[Amount], Sales[@Qty] (formula.js, evaluate.js).
import { FormulaError, parse, isFormula, normalize, shiftFormula, refsOf } from './formula.js';
import { evalNode } from './evaluate.js';
import { ERR, Arr, formatValue, isArr, isErr, isLambda, isoSerial, serial, tidy } from './values.js';
import { addr, cellsIn, colName, parseRange, parseRef } from './refs.js';

const DEFAULT_TODAY = '2026-04-15';

/** A typed value as the sheet stores it: dates become serial numbers (with a date format). */
function input(raw) {
  if (typeof raw === 'string' && !isFormula(raw)) {
    if (raw.startsWith("'")) return { value: raw.slice(1) };
    const d = isoSerial(raw);
    if (d !== null) return { value: d, date: true };
  }
  return { value: raw };
}

export class Sheet {
  constructor(spec = {}) {
    this.raw = new Map();
    this.fmt = new Map();
    this.today = isoSerial(spec.today || DEFAULT_TODAY) ?? serial(2026, 4, 15);
    (spec.rows || []).forEach((row, r) => row.forEach((v, c) => { if (v !== null && v !== undefined && v !== '') this.put(addr(c, r), v); }));
    for (const [a, v] of Object.entries(spec.cells || {})) this.put(a, v);
    for (const [range, f] of Object.entries(spec.fmt || {})) for (const a of cellsIn(range)) this.fmt.set(a, f);
    this.names = new Map(Object.entries(spec.names || {}).map(([k, v]) => [k.toUpperCase(), String(v)]));
    this.tables = new Map(Object.entries(spec.tables || {}).map(([k, v]) => {
      const g = parseRange(v);
      if (!g) throw new Error(`table ${k}: bad range ${v}`);
      return [k.toUpperCase(), g];
    }));
    this.naming = new Set();
    this.dirty = true;
  }

  /** The value of a name the sheet defines (undefined when it has none): a range, a constant or a LAMBDA. */
  nameValue(name) {
    const text = this.names.get(name);
    if (text === undefined) return undefined;
    if (this.naming.has(name)) return ERR['#CYCLE!'];
    this.naming.add(name);
    try {
      const tree = parse(text.startsWith('=') ? text : `=${text}`);
      return evalNode(tree, this.ctxAt(0, 0));
    } catch (e) {
      if (e instanceof FormulaError) return ERR['#NAME?'];
      throw e;
    } finally { this.naming.delete(name); }
  }

  /** An Excel Table's range now: { c1, r1 (the header row), c2, r2 }, grown down over new rows typed under it. */
  tableRange(name) {
    const g = this.tables.get(name);
    if (!g) return null;
    let r2 = g.r2;
    const filled = (c, r) => { const v = this.raw.get(addr(c, r)); return v !== undefined && v !== null && v !== ''; };
    while (r2 - g.r1 < 1000 && filled(g.c1, r2 + 1)) r2 += 1;
    return { c1: g.c1, r1: g.r1, c2: g.c2, r2 };
  }

  /** What a formula typed in (col, row) works with: the cells, today, the sheet's names and tables. */
  ctxAt(col, row) {
    return {
      get: (c, rr) => this.at(c, rr), col, row, maxRow: this.maxRow, today: this.today,
      name: (n) => this.nameValue(n),
      table: (n) => this.tableRange(n),
      // the table whose data rows hold row r: the one that also covers column c when two sit side by side (as Excel
      // reads a bare [@Qty] in the table of the formula's own cell), else the first on that row
      tableAt: (r, c) => {
        const on = [...this.tables.keys()].map((n) => this.tableRange(n)).filter((t) => r > t.r1 && r <= t.r2);
        return on.find((t) => c >= t.c1 && c <= t.c2) || on[0] || null;
      },
    };
  }

  /** Put what was typed into a cell (null or '' empties it). Formulas are stored as Excel writes them back. */
  put(a, v) {
    const key = addr(parseRef(a).col, parseRef(a).row);
    if (v === null || v === undefined || v === '') this.raw.delete(key);
    else {
      const { value, date } = input(v);
      this.raw.set(key, isFormula(value) ? normalize(value) : value);
      if (date && !this.fmt.has(key)) this.fmt.set(key, 'dd-mm-yyyy');
    }
    this.dirty = true;
    return this;
  }

  setFormat(range, f) { for (const a of cellsIn(range)) { if (f) this.fmt.set(a, f); else this.fmt.delete(a); } }

  /** What was typed in a cell (formula text for a formula), undefined when empty. */
  input(a) { const r = parseRef(a); return r ? this.raw.get(addr(r.col, r.row)) : undefined; }
  formula(a) { const v = this.input(a); return isFormula(v) ? v : null; }

  /** The used size: { rows, cols } (1 more than the last used row and column, spills included). */
  size() {
    this.calc();
    let rows = 0; let cols = 0;
    for (const a of [...this.raw.keys(), ...this.spilled.keys()]) { const r = parseRef(a); rows = Math.max(rows, r.row + 1); cols = Math.max(cols, r.col + 1); }
    return { rows, cols };
  }

  calc() {
    if (!this.dirty) return;
    // two passes: the first finds which cells a block spills into, the second works everything out knowing them
    this.spilled = new Map();
    for (let pass = 0; pass < 2; pass += 1) {
      this.values = new Map();
      this.computing = new Set();
      this.spillNext = new Map();
      let maxRow = 0;
      for (const a of this.raw.keys()) maxRow = Math.max(maxRow, parseRef(a).row);
      this.maxRow = maxRow;
      for (const a of this.raw.keys()) this.cell(a);
      this.spilled = this.spillNext;
    }
    this.dirty = false;
  }

  /** The value of a cell (number, text, boolean, null when empty, or an XlError). */
  value(a) {
    this.calc();
    const r = parseRef(a);
    return r ? this.at(r.col, r.row) : null;
  }

  at(col, row) {
    const key = addr(col, row);
    if (this.raw.has(key)) return this.cell(key);
    const sp = this.spilled.get(key);
    if (sp) { this.cell(sp.from); return sp.value; }
    return null;
  }

  cell(key) {
    if (this.values.has(key)) return this.values.get(key);
    const raw = this.raw.get(key);
    if (!isFormula(raw)) { this.values.set(key, raw ?? null); return raw ?? null; }
    if (this.computing.has(key)) return ERR['#CYCLE!'];
    this.computing.add(key);
    const r = parseRef(key);
    let tree = null;
    try { tree = parse(raw); } catch (e) { if (!(e instanceof FormulaError)) throw e; }
    let v = tree ? evalNode(tree, this.ctxAt(r.col, r.row)) : ERR['#NAME?'];
    this.computing.delete(key);
    if (isLambda(v)) v = ERR['#CALC!'];
    if (isArr(v)) v = this.spill(key, r, v);
    if (v === null || v === undefined) v = 0;
    if (typeof v === 'number') v = Number.isFinite(v) ? v : ERR['#NUM!'];
    this.values.set(key, v);
    return v;
  }

  spill(key, r, arr) {
    if (arr.h === 1 && arr.w === 1) return arr.rows[0][0];
    for (let i = 0; i < arr.h; i += 1) {
      for (let j = 0; j < arr.w; j += 1) {
        if ((i || j) && this.raw.has(addr(r.col + j, r.row + i))) return ERR['#SPILL!'];
      }
    }
    for (let i = 0; i < arr.h; i += 1) {
      for (let j = 0; j < arr.w; j += 1) {
        if (i || j) this.spillNext.set(addr(r.col + j, r.row + i), { from: key, value: arr.rows[i][j] ?? 0 });
      }
    }
    return arr.rows[0][0] ?? 0;
  }

  /** The cell as people see it: its value in its number format. */
  text(a) {
    const v = this.value(a);
    const r = parseRef(a);
    return formatValue(typeof v === 'number' ? tidy(v) : v, this.fmt.get(addr(r.col, r.row)));
  }

  /** 'n' number, 't' text, 'b' TRUE/FALSE, 'e' error, '' empty (numbers sit right, text left, like Excel). */
  kind(a) {
    const v = this.value(a);
    if (v === null || v === undefined) return '';
    if (typeof v === 'number') return 'n';
    if (typeof v === 'boolean') return 'b';
    if (isErr(v)) return 'e';
    return 't';
  }

  /** The cell is part of a block another cell spilled (its value is not typed in it). */
  spillOf(a) { this.calc(); return this.spilled.get(a)?.from || null; }

  /** The fill handle: the first cell of `range` copied into the rest of it (down, right, or both), references without
   *  $ moving with each step. Returns the cells filled, in order. */
  fill(range) {
    const g = parseRange(range);
    const src = addr(g.c1, g.r1);
    const raw = this.raw.get(src);
    const f = this.fmt.get(src);
    const done = [];
    for (const a of cellsIn(g)) {
      if (a === src) continue;
      const r = parseRef(a);
      this.put(a, isFormula(raw) ? shiftFormula(raw, r.row - g.r1, r.col - g.c1) : raw);
      if (f) this.fmt.set(a, f);
      done.push(a);
    }
    return done;
  }

  /** The cells a cell's formula reads, as written (B2, $F$1, B2:B5), with their plain ranges. */
  precedents(a) {
    const f = this.formula(a);
    return f ? refsOf(f).map((x) => ({ text: x.text, range: x.cols ? `${colName(x.a.col)}1:${colName(x.b.col)}${Math.max(1, this.maxRow + 1)}` : `${addr(x.a.col, x.a.row)}${x.a.col === x.b.col && x.a.row === x.b.row ? '' : `:${addr(x.b.col, x.b.row)}`}` })) : [];
  }

  /** Everything typed, as { address: raw }. */
  inputs() { return Object.fromEntries(this.raw); }

  /** A copy with the same inputs, formats and today. */
  clone() {
    const s = new Sheet({ today: null });
    s.raw = new Map(this.raw);
    s.fmt = new Map(this.fmt);
    s.today = this.today;
    s.names = new Map(this.names);
    s.tables = new Map(this.tables);
    s.dirty = true;
    return s;
  }
}

export const makeSheet = (spec) => new Sheet(spec);

/** Work out one formula on a sheet without putting it anywhere (as if typed in `at`). */
export function evaluateIn(sheet, formula, at = 'A1') {
  sheet.calc();
  const r = parseRef(at);
  const v = evalNode(parse(formula), sheet.ctxAt(r.col, r.row));
  return isLambda(v) ? ERR['#CALC!'] : v;
}

export { Arr };
