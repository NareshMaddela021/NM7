// nm7 Courses, the side playground for Excel lessons (PR L2): this lesson's sheet on nm7's own spreadsheet engine
// (lib/excel/sheet.js, the live sheet's), with a spare row and column. Click any cell, type a value or a formula in the
// formula bar (the references light up in their colours) and press Enter: the sheet works it out and the next cell
// down is selected. Nothing is checked or saved; Start again puts the lesson's sheet back; Download this sheet saves it
// with my changes as .xlsx.
import { useMemo, useState } from 'react';
import { IcUndo } from '../../../../components/icons';
import { makeSheet } from '../../../../lib/excel/sheet';
import { coloured } from '../../../../lib/excel/colour';
import { addr, parseRef } from '../../../../lib/excel/refs';
import { FormulaBar, SheetGrid } from '../ExcelGrid';
import { DownloadSheet } from '../ExcelScene'; // also keeps the sheet engine in the Excel lessons' own chunk
import '../../../../styles/excel.css';

/** The sheet the playground starts from: the Try it's sheet, else the lesson's. */
export const startSheet = (lesson) => lesson.tryIt?.sheet || lesson.sheet || { rows: [] };
/** The grid's picture of the sheet now (the shape lib/excel/recorder.js snap gives; written here so this playground
 *  does not pull the lesson recorder into its own chunk): values, kinds, formulas, the selected cell and the typed
 *  formula's references in their colours. */
export function picture(sheet, sel, text) {
  const { rows, cols } = sheet.size();
  const g = []; const k = []; const f = {};
  for (let r = 0; r < rows; r += 1) {
    const row = []; let kinds = '';
    for (let c = 0; c < cols; c += 1) {
      const a = addr(c, r);
      row.push(sheet.text(a));
      kinds += sheet.kind(a) || '-';
      const fx = sheet.formula(a);
      if (fx) f[a] = fx;
    }
    g.push(row); k.push(kinds);
  }
  const s = { g, k, f, sel, bar: { cell: sel, text } };
  if (String(text || '').startsWith('=')) {
    const refs = [];
    for (const r of coloured(text)) if (!refs.some(([x]) => x === r.range)) refs.push([r.range, r.colour]);
    if (refs.length) s.refs = refs;
  }
  return s;
}
const below = (a) => { const r = parseRef(a); return r ? addr(r.col, r.row + 1) : a; };

export default function ExcelPlayground({ lesson, t }) {
  const spec = useMemo(() => startSheet(lesson), [lesson]);
  const [puts, setPuts] = useState([]); // [[cell, what was typed]] in order
  const [sel, setSel] = useState('A1');
  const sheet = useMemo(() => {
    const s = makeSheet(spec);
    for (const [a, v] of puts) s.put(a, v);
    return s;
  }, [spec, puts]);
  const [text, setText] = useState(() => sheet.input('A1') ?? '');
  const pick = (a) => { setSel(a); setText(String(sheet.input(a) ?? '')); };
  const enter = () => {
    const next = [...puts, [sel, text.trim()]];
    setPuts(next);
    const s = makeSheet(spec);
    for (const [a, v] of next) s.put(a, v);
    const b = below(sel);
    setSel(b);
    setText(String(s.input(b) ?? ''));
  };
  const reset = () => { setPuts([]); setSel('A1'); setText(String(makeSheet(spec).input('A1') ?? '')); };
  const pic = picture(sheet, sel, text);
  const view = { rows: pic.g.length + 2, cols: Math.max(1, ...pic.g.map((r) => r.length)) + 1 };
  return (
    <div className="xl-live stack g12 pg-excel" data-testid="pg-excel">
      <FormulaBar bar={{ cell: sel }} t={t}>
        <input className="xl-input" value={text} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); enter(); } }}
          aria-label={t('pg.value', { c: sel })} spellCheck={false} autoCapitalize="off" autoComplete="off" placeholder="=" data-testid="pg-xl-input" />
      </FormulaBar>
      <div className="pg-sheet-scroll">
        <SheetGrid snap={pic} view={view} t={t} onCell={pick} testid="pg-xl-grid" />
      </div>
      <div className="cx-controls">
        <button type="button" className="btn btn-ink" onClick={enter} data-testid="pg-xl-enter">{t('pg.enter')}</button>
        <button type="button" className="btn btn-ghost" onClick={reset} data-testid="pg-reset"><IcUndo size={16} />{t('pg.reset')}</button>
      </div>
      <div className="row g8 wrap">
        <DownloadSheet spec={{ ...spec, cells: { ...(spec.cells || {}), ...Object.fromEntries(puts) } }} file={`${lesson.id}-playground`} t={t} testid="pg-xl-download" />
      </div>
    </div>
  );
}
