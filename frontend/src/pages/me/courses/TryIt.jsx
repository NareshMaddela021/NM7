// nm7 Courses, Try it: a tiny query in the SQL practice editor (playground/CodeEditor) and runner (lib/sql/run.js:
// sql.js in a worker, the same SQLite the tests check every lesson with), on the lesson's own tables. Run compares my
// rows with the solution's (the practice judge's rule) and, when they differ, shows the hint for the common mistake
// (lib/lessons hintFor) and the expected rows. Right finishes the lesson. After 2 wrong runs, Show the answer puts the
// solution in the editor (it still has to be run).
import { useEffect, useRef, useState } from 'react';
import { IcArrowRight, IcCheckCircle, IcEye, IcInfo, IcPlay, IcStop } from '../../../components/icons';
import { runSql } from '../../../lib/sql/run';
import { setupSql } from '../../../lib/lessons/engine';
import { hintFor, tryItRight } from '../../../lib/lessons';
import CodeEditor from '../../playground/CodeEditor';

const STATUS_TEXT = { timeout: 'Your query took longer than 10 seconds and was stopped.', loadfail: 'SQLite did not load. Check your connection and try again.', stopped: 'Stopped.' };

export function ResultTable({ r, label, testid }) {
  if (!r) return null;
  if (r.error) return <pre className="cx-error" data-testid={testid}>{r.error}</pre>;
  return (
    <div className="cx-table cx-res cx-plain" role="table" aria-label={label} data-testid={testid}>
      <div className="cx-thead"><span className="cx-tname">{label}</span><span className="cx-count">{r.rows.length} {r.rows.length === 1 ? 'row' : 'rows'}</span></div>
      <div className="cx-tgrid" style={{ '--cols': r.columns.length }}>
        <div role="row" className="cx-row cx-head">{r.columns.map((c, j) => <span role="columnheader" className="cx-cell" key={c + j}>{c}</span>)}</div>
        {r.rows.map((row, k) => (
          <div role="row" className="cx-row" key={k}>{row.map((v, j) => <span role="cell" className="cx-cell" key={j}>{v === null ? <span className="cx-null">NULL</span> : String(v)}</span>)}</div>
        ))}
      </div>
    </div>
  );
}

export default function TryIt({ lesson, t, onSolved, solved, onNext, Editor = CodeEditor }) {
  const tr = lesson.tryIt;
  const [code, setCode] = useState(tr.starter);
  const [version, setVersion] = useState(0);
  const [editorState, setEditorState] = useState('loading');
  const [res, setRes] = useState(null); // { got, expected, right, hint } | { status, error }
  const [running, setRunning] = useState(false);
  const [wrong, setWrong] = useState(0);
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
    if (out.status !== 'ok') { setRes({ status: out.status, error: STATUS_TEXT[out.status] || out.error || 'Something went wrong.' }); return; }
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
      <p className="xs muted">Tables: {lesson.tables.map((x) => `${x.name} (${x.columns.map((c) => c[0]).join(', ')})`).join('; ')}</p>
      <div className="cx-editor">
        {editorState === 'failed'
          ? <textarea className="px-code cx-plain-code" value={code} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off" onChange={(e) => setCode(e.target.value)} aria-label="Your SQL" data-testid="cx-code" />
          : <Editor key={version} files={[{ name: 'query.sql', text: code }]} active="query.sql" docKey={`${lesson.id}:${version}`} onChange={(_, text) => setCode(text)} fontSize={14} tabSize={2}
              label="Your SQL" loadingText="Loading the editor..." failedText="The editor did not load." onState={setEditorState} />}
      </div>
      <div className="cx-controls">
        {running
          ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); }}><IcStop size={16} />Stop</button>
          : <button type="button" className="btn btn-ink" onClick={run} data-testid="cx-run"><IcPlay size={16} />{t('cx.run')}</button>}
        {wrong >= 2 && !res?.right && <button type="button" className="btn btn-ghost" onClick={showAnswer} data-testid="cx-show-answer"><IcEye size={16} />{t('cx.showAnswer')}</button>}
      </div>
      {res?.status && <p className="cx-feedback cx-feedback-wrong" role="alert">{res.error}</p>}
      {res?.got && (
        <div className="stack g12" aria-live="polite">
          {res.right
            ? <p className="cx-feedback cx-feedback-right" data-testid="cx-try-right"><IcCheckCircle size={18} /><span><strong>{t('cx.correct')}</strong></span></p>
            : <p className="cx-feedback cx-feedback-hint" data-testid="cx-try-hint"><IcInfo size={18} /><span>{res.hint}</span></p>}
          <div className="cx-pair">
            <ResultTable r={res.got} label={t('cx.yours')} testid="cx-got" />
            {!res.right && <ResultTable r={res.expected} label={t('cx.expected')} testid="cx-expected" />}
          </div>
        </div>
      )}
      {(solved || res?.right) && <button type="button" className="btn btn-outline cx-self" onClick={onNext} data-testid="cx-to-practise">{t('cx.toPractise')}<IcArrowRight size={16} /></button>}
    </section>
  );
}
