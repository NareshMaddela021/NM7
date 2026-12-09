// nm7 Courses, Try it: a tiny query in the SQL practice editor (playground/CodeEditor) and runner (lib/sql/run.js:
// sql.js in a worker, the same SQLite the tests check every lesson with), on the lesson's own tables. The editor is on
// the left; on the right the lesson's table(s) and "Your result", the rows my query returned (phones: stacked). Run and
// check compares my rows with the solution's (the practice judge's rule) and, when they differ, shows the hint for the
// common mistake (lib/lessons hintFor) and the expected rows; Hint shows the lesson's hint any time. Right opens
// Practise. After 2 wrong runs, Show the answer puts the solution in the editor (it still has to be run).
import { useEffect, useRef, useState } from 'react';
import { IcCheckCircle, IcEye, IcHelp, IcInfo, IcPlay, IcStop } from '../../../components/icons';
import { runSql } from '../../../lib/sql/run';
import { setupSql } from '../../../lib/lessons/engine';
import { hintFor, tryItRight } from '../../../lib/lessons';
import CodeEditor from '../../playground/CodeEditor';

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

export default function TryIt({ lesson, t, onSolved, solved, Editor = CodeEditor }) {
  const tr = lesson.tryIt;
  const [code, setCode] = useState(tr.starter);
  const [version, setVersion] = useState(0);
  const [editorState, setEditorState] = useState('loading');
  const [res, setRes] = useState(null); // { got, expected, right, hint } | { status, error }
  const [running, setRunning] = useState(false);
  const [wrong, setWrong] = useState(0);
  const [hint, setHint] = useState(false);
  const job = useRef(null);
  useEffect(() => () => job.current?.stop(), []);
  const run = async () => {
    job.current?.stop();
    setRunning(true);
    const r = runSql({ mode: 'check', setups: [setupSql(lesson)], answer: tr.solution, user: code });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    setRunning(false);
    if (out.status !== 'ok') { setRes({ status: out.status, error: STATUS_KEY[out.status] ? t(STATUS_KEY[out.status]) : out.error || t('cx.oops') }); return; }
    const { expected, got } = out.runs[0];
    const right = tryItRight(tr, got, expected);
    setRes({ got, expected, right, hint: right ? '' : hintFor(tr, code, got, expected) });
    if (right) onSolved?.(wrong);
    else setWrong((n) => n + 1);
  };
  const showAnswer = () => { setCode(tr.solution); setVersion((v) => v + 1); };
  return (
    <section className="mcard cx-try" aria-labelledby="cx-try-h">
      <h2 className="mcard-title" id="cx-try-h">{t('cx.try')}</h2>
      <p className="cx-narration">{tr.task}</p>
      <div className="cx-try-grid">
        <div className="stack g12 cx-try-left">
          <div className="cx-editor">
            {editorState === 'failed'
              ? <textarea className="px-code cx-plain-code" value={code} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" onChange={(e) => setCode(e.target.value)} aria-label={t('cx.yourSql')} data-testid="cx-code" />
              : <Editor key={version} files={[{ name: 'query.sql', text: code }]} active="query.sql" docKey={`${lesson.id}:${version}`} onChange={(_, text) => setCode(text)} fontSize={14} tabSize={2}
                  label={t('cx.yourSql')} loadingText={t('cx.editorLoading')} failedText={t('cx.editorFailed')} onState={setEditorState} />}
          </div>
          <div className="cx-controls">
            {running
              ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); }}><IcStop size={16} />{t('cx.stop')}</button>
              : <button type="button" className="btn btn-ink" onClick={run} data-testid="cx-run"><IcPlay size={16} />{t('cx.run')}</button>}
            <button type="button" className="btn btn-outline" aria-expanded={hint} onClick={() => setHint((h) => !h)} data-testid="cx-hint"><IcHelp size={16} />{hint ? t('cx.hideHint') : t('cx.hint')}</button>
            {wrong >= 2 && !res?.right && <button type="button" className="btn btn-ghost" onClick={showAnswer} data-testid="cx-show-answer"><IcEye size={16} />{t('cx.showAnswer')}</button>}
          </div>
          {hint && <p className="cx-feedback cx-feedback-hint" data-testid="cx-hint-text"><IcInfo size={18} /><span>{tr.hint}</span></p>}
          {res?.status && <p className="cx-feedback cx-feedback-wrong" role="alert">{res.error}</p>}
          <div aria-live="polite">
            {res?.got && !res.right && <p className="cx-feedback cx-feedback-hint" data-testid="cx-try-hint"><IcInfo size={18} /><span>{res.hint}</span></p>}
            {(res?.right || (solved && !res?.got)) && <p className="cx-feedback cx-feedback-right" data-testid="cx-try-right"><IcCheckCircle size={18} /><span><strong>{t('cx.correct')}</strong></span></p>}
          </div>
        </div>
        <div className="stack g12 cx-try-right">
          {lesson.tables.map((x) => <ResultTable key={x.name} r={asTable(x)} label={`${t('cx.lessonTable')}: ${x.name}`} testid={`cx-table-${x.name}`} t={t} />)}
          {res?.got
            ? <ResultTable r={res.got} label={t('cx.yours')} testid="cx-got" t={t} />
            : (
              <div className="cx-table cx-res cx-plain" data-testid="cx-got-empty">
                <div className="cx-thead"><span className="cx-tname">{t('cx.yours')}</span></div>
                <p className="small muted cx-empty">{t('cx.resultEmpty')}</p>
              </div>
            )}
          {res?.got && !res.right && <ResultTable r={res.expected} label={t('cx.expected')} testid="cx-expected" t={t} />}
        </div>
      </div>
    </section>
  );
}
