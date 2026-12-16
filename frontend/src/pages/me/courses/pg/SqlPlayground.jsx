// nm7 Courses, the side playground for SQL lessons (PR L2): the SQL practice editor (PracticeEditor, as in Try it and
// SQL practice) on this lesson's own tables, run in the same SQLite (lib/sql/run.js, a fresh database each run, so
// nothing is kept). Run shows the rows; nothing is checked or saved. The lesson's tables sit above, folded.
import { useEffect, useRef, useState } from 'react';
import { IcPlay, IcStop } from '../../../../components/icons';
import { runSql } from '../../../../lib/sql/run';
import { setupSql } from '../../../../lib/lessons/engine';
import PracticeEditor from '../../practice/problem/PracticeEditor';
import CodeEditor from '../../../playground/CodeEditor';
import { ResultTable, TRY_DATABASES } from '../ResultTable';

const STATUS_KEY = { timeout: 'cx.timeout', loadfail: 'cx.loadfail', stopped: 'cx.stopped' };
const asTable = (x) => ({ columns: x.columns.map((c) => c[0]), rows: x.rows });
export const startSql = (lesson) => lesson.tryIt?.starter || (lesson.tables?.[0] ? `SELECT *\nFROM ${lesson.tables[0].name};` : 'SELECT 1;');

export default function SqlPlayground({ lesson, t, Editor = CodeEditor, run = runSql }) {
  const [code, setCode] = useState(() => startSql(lesson));
  const [version, setVersion] = useState(0);
  const [res, setRes] = useState(null); // { got } | { error }
  const [running, setRunning] = useState(false);
  const job = useRef(null);
  useEffect(() => () => job.current?.stop(), []);
  const go = async () => {
    job.current?.stop();
    setRunning(true);
    const r = run({ mode: 'check', setups: [setupSql(lesson)], answer: 'SELECT 1;', user: code });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    setRunning(false);
    if (out.status !== 'ok') { setRes({ error: STATUS_KEY[out.status] ? t(STATUS_KEY[out.status]) : out.error || t('cx.oops') }); return; }
    setRes({ got: out.runs[0].got });
  };
  const reset = () => { setCode(startSql(lesson)); setVersion((n) => n + 1); setRes(null); };
  return (
    <div className="stack g12 pg-sql" data-testid="pg-sql">
      {lesson.tables?.length > 0 && (
        <details className="pg-tables">
          <summary className="small">{t('pg.tables')}</summary>
          <div className="stack g8">{lesson.tables.map((x) => <ResultTable key={x.name} r={asTable(x)} label={x.name} testid={`pg-table-${x.name}`} t={t} />)}</div>
        </details>
      )}
      <div className="pp-pane cx-try-editor">
        <PracticeEditor toolsLabel={t('cx.tools')} picker={{ label: t('cx.database'), value: 'sqlite', options: TRY_DATABASES, onChange: () => {}, testid: 'pg-db' }}
          onReset={reset} resetTestid="pg-reset" resetLabel={t('pg.reset')} file="playground.sql" text={code} docKey={`pg:${lesson.id}:${version}`}
          onChange={setCode} tabSize={2} label={t('cx.yourSql')} loadingText={t('cx.editorLoading')} failedText={t('cx.editorFailed')} plain={{ testid: 'pg-code' }} Editor={Editor} />
      </div>
      <div className="cx-controls">
        {running
          ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); setRunning(false); }} data-testid="pg-stop"><IcStop size={16} />{t('cx.stop')}</button>
          : <button type="button" className="btn btn-ink" onClick={go} data-testid="pg-run"><IcPlay size={16} />{t('pg.run')}</button>}
      </div>
      <div aria-live="polite">
        {res?.error && <pre className="cx-error" data-testid="pg-error">{res.error}</pre>}
        {res?.got
          ? <ResultTable r={res.got} label={t('pg.result')} testid="pg-result" t={t} />
          : !res && <p className="small muted" data-testid="pg-empty">{t('pg.resultEmpty')}</p>}
      </div>
    </div>
  );
}
