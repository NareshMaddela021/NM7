// nm7 Courses and Practice, Excel: the live sheet (a lesson's Try it and every Excel practice task). The task's small
// sheet runs on nm7's own spreadsheet engine in the browser. I type a formula in the formula bar for the task's cell
// (the references light up on the sheet in their colours), press Enter to put it in, Fill down (or right) like the
// fill handle, and Check: every result cell is compared with the right answer (lib/excel/judge.js) and marked right or
// wrong, with the hint for the classic mistake. A typed number or a formula that reads no cell is never right.
// Clicking any other cell shows what is in it (read only). Hint any time; after 2 wrong checks, Show the answer puts
// the right formula in the bar (it still has to be entered, filled and checked). Download this sheet saves it as .xlsx.
import { useMemo, useState } from 'react';
import { IcCheckCircle, IcEye, IcHelp, IcPlay, IcUndo, IcArrowDown, IcArrowRight, IcX } from '../../../components/icons';
import { makeSheet } from '../../../lib/excel/sheet';
import { snap } from '../../../lib/excel/recorder';
import { cellsText, fillRange, fillWay, judge, readable } from '../../../lib/excel/judge';
import { isFormula, normalize } from '../../../lib/excel/formula';
import { FormulaBar, FormulaText, SheetGrid } from './ExcelGrid';
import { DownloadSheet, SheetsNote } from './ExcelScene';

const MESSAGE = { empty: 'xl.empty', notFormula: 'xl.notFormula', norefs: 'xl.norefs', unreadable: 'xl.unreadable' };

export default function LiveSheet({ task, t, onRight, solved, file, rightKey = 'xl.correct', testid = 'xl-live' }) {
  const [text, setText] = useState(task.starter || '');
  const [committed, setCommitted] = useState(task.starter || null);
  const [filled, setFilled] = useState(false);
  const [sel, setSel] = useState(task.cell);
  const [res, setRes] = useState(null); // judge() result, or { reason: 'fillFirst' | 'stale' }
  const [wrong, setWrong] = useState(0);
  const [hint, setHint] = useState(false);
  const [stale, setStale] = useState(false);
  const way = fillWay(task);
  const sheet = useMemo(() => {
    const s = makeSheet(task.sheet);
    if (committed) s.put(task.cell, committed);
    if (filled && task.fill) s.fill(fillRange(task));
    return s;
  }, [task, committed, filled]);
  const editing = sel === task.cell;
  const marks = {};
  if (res?.cells?.length) for (const c of res.cells) marks[c.cell] = c.ok ? 'good' : 'bad';
  const barText = editing ? text : sheet.formula(sel) ?? sheet.text(sel);
  const picture = snap({ sheet, ov: { sel, bar: { cell: sel, text: barText }, marks, arrows: [] } });
  const commit = () => {
    const f = text.trim();
    setRes(null);
    if (!f) { setCommitted(null); setFilled(false); return null; }
    const v = isFormula(f) && !readable(f) ? normalize(f) : f;
    if (v !== committed) { if (filled) setStale(true); setFilled(false); }
    setCommitted(v);
    setText(v);
    return v;
  };
  const fill = () => {
    const v = commit();
    if (!v) { setRes({ reason: 'empty' }); return; }
    setFilled(true);
    setStale(false);
  };
  const check = () => {
    const before = committed;
    const v = commit();
    const changed = v !== before;
    if (!v) { setRes({ reason: 'empty' }); return; }
    const r = judge(task, v);
    const notYet = ['notFormula', 'norefs', 'unreadable'].includes(r.reason);
    if (!notYet && task.fill && (!filled || changed)) { setRes({ reason: (filled && changed) || stale ? 'stale' : 'fillFirst' }); return; }
    setRes(r);
    if (r.ok) onRight?.(wrong, v);
    else setWrong((n) => n + 1);
  };
  const reset = () => { setText(task.starter || ''); setCommitted(task.starter || null); setFilled(false); setRes(null); setSel(task.cell); setStale(false); };
  const msg = res && !res.ok && (res.reason === 'fillFirst' ? t('xl.fillFirst', { c: task.fill })
    : res.reason === 'stale' ? t('xl.stale')
      : res.reason === 'needs' ? t('xl.needs', { f: (res.missing || []).join(', ') })
        : res.reason === 'wrong' ? t('xl.cellsRight', { d: res.cells.filter((c) => c.ok).length, n: res.cells.length })
          : t(MESSAGE[res.reason] || 'xl.notFormula'));
  return (
    <div className="xl-live stack g12" data-testid={testid}>
      <FormulaBar bar={{ cell: sel }} t={t}>
        {editing
          ? <input className="xl-input" value={text} onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); commit(); } }}
              aria-label={t('xl.yourFormula', { c: task.cell })} spellCheck={false} autoCapitalize="off" autoComplete="off" placeholder="=" data-testid="xl-input" />
          : <span className="xl-bartext xl-ro" data-testid="xl-bartext"><FormulaText text={barText} /></span>}
      </FormulaBar>
      {!editing && <p className="xs muted" data-testid="xl-readonly">{t('xl.readOnly', { c: sel, t: task.cell })}</p>}
      <SheetGrid snap={picture} t={t} onCell={setSel} testid="xl-livegrid" />
      <div className="cx-controls">
        <button type="button" className="btn btn-outline" onClick={() => { setSel(task.cell); commit(); }} data-testid="xl-enter">{t('xl.enter')}</button>
        {task.fill && (
          <button type="button" className="btn btn-outline" onClick={fill} data-testid="xl-fill">
            {way === 'right' ? <IcArrowRight size={16} /> : <IcArrowDown size={16} />}{t(way === 'right' ? 'xl.fillRight' : way === 'both' ? 'xl.fillBoth' : 'xl.fillDown', { c: task.fill })}
          </button>
        )}
        <button type="button" className="btn btn-ink" onClick={check} data-testid="xl-check"><IcPlay size={16} />{t('xl.check')}</button>
        <button type="button" className="btn btn-ghost" onClick={() => setHint((h) => !h)} aria-expanded={hint} data-testid="xl-hint"><IcHelp size={16} />{t('xl.hint')}</button>
        <button type="button" className="btn btn-ghost" onClick={reset} data-testid="xl-reset"><IcUndo size={16} />{t('xl.reset')}</button>
        {wrong >= 2 && !res?.ok && <button type="button" className="btn btn-ghost" onClick={() => { setSel(task.cell); setText(task.solution); }} data-testid="xl-answer"><IcEye size={16} />{t('xl.showAnswer')}</button>}
      </div>
      <p className="xs muted">{t('xl.checked', { c: cellsText(task) })}</p>
      {hint && <p className="cx-hint small" data-testid="xl-hinttext"><IcHelp size={16} /><span>{task.hint}</span></p>}
      {(res?.ok || (solved && !res)) && (
        <p className="cx-feedback cx-feedback-right" role="status" data-testid="xl-result" data-ok="yes">
          <IcCheckCircle size={18} /><span>{t(rightKey)}</span>
        </p>
      )}
      {msg && (
        <div className="cx-feedback cx-feedback-wrong" role="status" data-testid="xl-result" data-ok="no">
          <IcX size={18} />
          <div className="stack g8">
            <span>{msg}</span>
            {res.hint && <span data-testid="xl-mistake">{res.hint}</span>}
            {res.reason === 'wrong' && (
              <ul className="xl-diff" data-testid="xl-diff">
                {res.cells.filter((c) => !c.ok).slice(0, 4).map((c) => <li key={c.cell}><strong>{c.cell}</strong> {t('xl.yours')}: {c.text || '0'} · {t('xl.expected')}: {c.wantText}</li>)}
              </ul>
            )}
          </div>
        </div>
      )}
      <div className="row g8 wrap">
        <DownloadSheet spec={task.sheet} file={file || task.id || 'nm7-sheet'} t={t} />
      </div>
      <p className="xs muted">{t('xl.downloadNote')}</p>
      <SheetsNote text={task.sheets} t={t} />
    </div>
  );
}
