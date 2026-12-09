// nm7 Courses, Try it: a tiny query in the SQL practice editor (practice/problem/PracticeEditor, the same editor as
// SQL practice: database picker, Format, Reset, Dark, font size, Full screen, Layouts, Focus mode, line numbers) and
// runner (lib/sql/run.js: sql.js in a worker, the same SQLite the tests check every lesson with), on the lesson's own
// tables. Run shows the rows my query returns ("Your result"); Submit checks them against the solution's (the practice
// judge's rule) and, when they differ, shows the hint for the common mistake (lib/lessons hintFor) and the expected rows
// next to mine (they wrap under each other only when there is no room). Hint shows the lesson's hint any time. Right
// opens Practise. After 2 wrong Submits, Show the answer puts the solution in the editor (it still has to be submitted).
// Lessons run on SQLite: the other databases show as coming soon, as on a SQL practice topic without them.
import { useEffect, useRef, useState } from 'react';
import { IcCheckCircle, IcEye, IcHelp, IcInfo, IcPlay, IcStop, IcUpload } from '../../../components/icons';
import { runSql } from '../../../lib/sql/run';
import { formatSql } from '../../../lib/sql/formatSql';
import { DIALECTS } from '../../../lib/sql/dialectList';
import { setupSql } from '../../../lib/lessons/engine';
import { hintFor, tryItRight } from '../../../lib/lessons';
import CodeEditor from '../../playground/CodeEditor';
import PracticeEditor from '../practice/problem/PracticeEditor';
import { useTryView } from './useTryView';

const STATUS_KEY = { timeout: 'cx.timeout', loadfail: 'cx.loadfail', stopped: 'cx.stopped' };

export function ResultTable({ r, label, testid, t }) {
  if (!r) return null;
  if (r.error) return <pre className="cx-error" data-testid={testid}>{r.error}</pre>;
  return (
    <div className="cx-table cx-res cx-plain" role="table" aria-label={label} data-testid={testid}>
      <div className="cx-thead"><span className="cx-tname">{label}</span><span className="cx-count">{t ? (r.rows.length === 1 ? t('cx.row1') : t('cx.rows', { n: r.rows.length })) : `${r.rows.length} ${r.rows.length === 1 ? 'row' : 'rows'}`}</span></div>
      <div className="cx-tgrid" style={{ '--cols': r.columns.length }}>
        <div role="row" className="cx-row cx-head">{r.columns.map((c, j) => <span role="columnheader" className="cx-cell" key={c + j}>{c}</span>)}</div>
        {r.rows.map((row, k) => (
          <div role="row" className="cx-row" key={k}>{row.map((v, j) => <span role="cell" className="cx-cell" key={j}>{v === null ? <span className="cx-null">NULL</span> : String(v)}</span>)}</div>
        ))}
      </div>
    </div>
  );
}

const asTable = (x) => ({ columns: x.columns.map((c) => c[0]), rows: x.rows });

/** The database picker's list: SQLite, the others coming soon (lesson answers are SQLite). */
export const TRY_DATABASES = DIALECTS.map((d) => ({ id: d.id, label: d.id === 'sqlite' ? d.label : `${d.label} (coming soon)`, disabled: d.id !== 'sqlite' }));

export default function TryIt({ lesson, t, onSolved, solved, Editor = CodeEditor }) {
  const tr = lesson.tryIt;
  const [code, setCode] = useState(tr.starter);
  const [version, setVersion] = useState(0);
  const [res, setRes] = useState(null); // { kind: 'run' | 'submit', got, expected, right, hint } | { status, error }
  const [running, setRunning] = useState(false);
  const [wrong, setWrong] = useState(0);
  const [hint, setHint] = useState(false);
  const job = useRef(null);
  const editor = useRef(null);
  const v = useTryView(t);
  useEffect(() => () => job.current?.stop(), []);
  const go = async (kind) => {
    job.current?.stop();
    setRunning(true);
    const r = runSql({ mode: 'check', setups: [setupSql(lesson)], answer: tr.solution, user: code });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    setRunning(false);
    if (out.status !== 'ok') { setRes({ kind, status: out.status, error: STATUS_KEY[out.status] ? t(STATUS_KEY[out.status]) : out.error || t('cx.oops') }); return; }
    const { expected, got } = out.runs[0];
    if (kind === 'run') { setRes({ kind, got, expected }); return; } // Run: my rows only, nothing judged
    const right = tryItRight(tr, got, expected);
    setRes({ kind, got, expected, right, hint: right ? '' : hintFor(tr, code, got, expected) });
    if (right) onSolved?.(wrong);
    else setWrong((n) => n + 1);
  };
  const showAnswer = () => { setCode(tr.solution); setVersion((n) => n + 1); };
  const reset = () => { setCode(tr.starter); setVersion((n) => n + 1); setRes(null); };
  const format = () => {
    const tidy = formatSql(code);
    if (tidy === code || tidy.trim() === code.trim()) { v.say(t('cx.tidySql')); return; }
    if (!editor.current?.replaceAll?.(tidy)) { setCode(tidy); setVersion((n) => n + 1); }
    v.say(t('cx.formattedSql'));
  };
  const judged = res?.kind === 'submit' && res.got;
  const tables = lesson.tables.map((x) => <ResultTable key={x.name} r={asTable(x)} label={`${t('cx.lessonTable')}: ${x.name}`} testid={`cx-table-${x.name}`} t={t} />);
  return (
    <section ref={v.root} className={`mcard cx-try ${v.full ? 'cx-full' : ''}`} aria-labelledby="cx-try-h" data-layout={v.layout} data-focus={v.focus ? '1' : undefined} data-testid="cx-try">
      <h2 className="mcard-title" id="cx-try-h">{t('cx.try')}</h2>
      <p className="cx-narration">{tr.task}</p>
      <div className="cx-try-grid">
        {!v.focus && <div className="stack g12 cx-try-tables" data-testid="cx-try-tables">{tables}</div>}
        <div className="stack g12 cx-try-left">
          <div className="pp-pane cx-try-editor" data-testid="cx-editor">
            <PracticeEditor toolsLabel={t('cx.tools')} picker={{ label: t('cx.database'), value: 'sqlite', options: TRY_DATABASES, onChange: () => {}, testid: 'cx-db' }}
              onFormat={format} formatTestid="cx-format" formatLabel={t('cx.format')} onReset={reset} resetTestid="cx-reset" resetLabel={t('cx.reset')} view={v.view} more
              editorRef={editor} file="query.sql" text={code} docKey={`${lesson.id}:${version}`} onChange={setCode} tabSize={2} label={t('cx.yourSql')}
              loadingText={t('cx.editorLoading')} failedText={t('cx.editorFailed')} plain={{ testid: 'cx-code' }} Editor={Editor}>
              {v.note && <p className="px-note pp-flash" role="status" data-testid="cx-note">{v.note}</p>}
            </PracticeEditor>
          </div>
          <div className="cx-controls">
            {running
              ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); setRunning(false); }}><IcStop size={16} />{t('cx.stop')}</button>
              : <button type="button" className="btn btn-outline" onClick={() => go('run')} data-testid="cx-run"><IcPlay size={16} />{t('cx.runOnly')}</button>}
            <button type="button" className="btn btn-signal" onClick={() => go('submit')} disabled={running} data-testid="cx-submit"><IcUpload size={16} />{t('cx.submit')}</button>
            <button type="button" className="btn btn-outline" aria-expanded={hint} onClick={() => setHint((h) => !h)} data-testid="cx-hint"><IcHelp size={16} />{hint ? t('cx.hideHint') : t('cx.hint')}</button>
            {wrong >= 2 && !res?.right && <button type="button" className="btn btn-ghost" onClick={showAnswer} data-testid="cx-show-answer"><IcEye size={16} />{t('cx.showAnswer')}</button>}
          </div>
          <p className="xs muted" data-testid="cx-run-help">{t('cx.runHelp')}</p>
          {hint && <p className="cx-feedback cx-feedback-hint" data-testid="cx-hint-text"><IcInfo size={18} /><span>{tr.hint}</span></p>}
          {res?.status && <p className="cx-feedback cx-feedback-wrong" role="alert">{res.error}</p>}
          <div aria-live="polite">
            {judged && !res.right && <p className="cx-feedback cx-feedback-hint" data-testid="cx-try-hint"><IcInfo size={18} /><span>{res.hint}</span></p>}
            {(res?.right || (solved && !judged)) && <p className="cx-feedback cx-feedback-right" data-testid="cx-try-right"><IcCheckCircle size={18} /><span><strong>{t('cx.correct')}</strong></span></p>}
          </div>
        </div>
        <div className="cx-results" data-testid="cx-results">
          {res?.got
            ? <ResultTable r={res.got} label={t('cx.yours')} testid="cx-got" t={t} />
            : (
              <div className="cx-table cx-res cx-plain" data-testid="cx-got-empty">
                <div className="cx-thead"><span className="cx-tname">{t('cx.yours')}</span></div>
                <p className="small muted cx-empty">{t('cx.resultEmpty')}</p>
              </div>
            )}
          {judged && !res.right && <ResultTable r={res.expected} label={t('cx.expected')} testid="cx-expected" t={t} />}
        </div>
      </div>
    </section>
  );
}
