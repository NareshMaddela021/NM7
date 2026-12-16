// nm7 Courses, step 6 Assignment (PR L1): 1 task from the lesson's extras, auto-checked. SQL: the practice editor (as
// in Try it), Check my work runs my query and the reference solution in the same SQLite worker (lib/sql/run.js) on the
// lesson's tables (or the assignment's own), and every check is shown with Passed or Not yet
// (lib/lessons/extras/sqlChecks.js). The page saves the results; the step is done when every check passed.
import { useEffect, useRef, useState } from 'react';
import { IcCheckCircle, IcInfo, IcPlay, IcUndo, IcX } from '../../../components/icons';
import { runSql } from '../../../lib/sql/run';
import { setupSql } from '../../../lib/lessons/engine';
import { runSqlChecks } from '../../../lib/lessons/extras/sqlChecks';
import CodeEditor from '../../playground/CodeEditor';
import PracticeEditor from '../practice/problem/PracticeEditor';
import { ResultTable, TRY_DATABASES } from './ResultTable';

const STATUS_KEY = { timeout: 'cx.timeout', loadfail: 'cx.loadfail', stopped: 'cx.stopped' };
const asTable = (x) => ({ columns: x.columns.map((c) => c[0]), rows: x.rows });

export default function Assignment({ lesson, task, t, onChecked, passed, lastResults, Editor = CodeEditor }) {
  const [code, setCode] = useState(task.starter);
  const [version, setVersion] = useState(0);
  const [busy, setBusy] = useState(false);
  const [res, setRes] = useState(null); // { checks: [{ label, pass }], got } | { error }
  const job = useRef(null);
  useEffect(() => () => job.current?.stop(), []);
  const tables = task.tables || lesson.tables || [];
  const check = async () => {
    job.current?.stop();
    setBusy(true);
    const r = runSql({ mode: 'check', setups: [setupSql({ tables })], answer: task.solution, user: code });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    setBusy(false);
    if (out.status !== 'ok') { setRes({ error: STATUS_KEY[out.status] ? t(STATUS_KEY[out.status]) : out.error || t('cx.oops') }); return; }
    const { expected, got } = out.runs[0];
    const checks = runSqlChecks(task.checks, { sql: code, got, expected });
    setRes({ checks, got });
    onChecked?.(checks.map((c) => c.pass));
  };
  const reset = () => { setCode(task.starter); setVersion((n) => n + 1); setRes(null); };
  // before a check this visit: the saved results (or none)
  const shown = res?.checks || (Array.isArray(lastResults) && lastResults.length === task.checks.length
    ? task.checks.map((c, k) => ({ label: c.label, pass: !!lastResults[k] })) : null);
  const ok = shown ? shown.filter((c) => c.pass).length : 0;
  return (
    <section className="mcard ls-asg" aria-labelledby="ls-asg-h" data-testid="ls-asg">
      <h2 className="mcard-title" id="ls-asg-h">{t('ls.asgH')}</h2>
      <p className="cx-narration" data-testid="ls-asg-prompt">{task.prompt}</p>
      <div className="stack g12 cx-try-tables">{tables.map((x) => <ResultTable key={x.name} r={asTable(x)} label={`${t('cx.lessonTable')}: ${x.name}`} testid={`ls-table-${x.name}`} t={t} />)}</div>
      <div className="pp-pane cx-try-editor" data-testid="ls-editor">
        <PracticeEditor toolsLabel={t('cx.tools')} picker={{ label: t('cx.database'), value: 'sqlite', options: TRY_DATABASES, onChange: () => {}, testid: 'ls-db' }}
          file="assignment.sql" text={code}
          docKey={`${lesson.id}:asg:${version}`} onChange={setCode} tabSize={2} label={t('cx.yourSql')}
          loadingText={t('cx.editorLoading')} failedText={t('cx.editorFailed')} plain={{ testid: 'ls-code' }} Editor={Editor} />
      </div>
      <div className="cx-controls">
        <button type="button" className="btn btn-signal" onClick={check} disabled={busy} data-testid="ls-asg-check"><IcPlay size={16} />{busy ? t('ls.asgChecking') : t('ls.asgCheck')}</button>
        <button type="button" className="btn btn-outline" onClick={reset} data-testid="ls-asg-reset"><IcUndo size={16} />{t('ls.asgReset')}</button>
      </div>
      {res?.error && <p className="cx-feedback cx-feedback-wrong" role="alert">{res.error}</p>}
      <section aria-labelledby="ls-asg-checks-h">
        <h3 className="dx-h" id="ls-asg-checks-h">{t('ls.asgChecks')}</h3>
        <ul className="ls-checks" data-testid="ls-checks">
          {task.checks.map((c, k) => {
            const st = shown ? (shown[k].pass ? 'pass' : 'fail') : 'none';
            return (
              <li key={c.label} data-state={st} data-testid={`ls-check-${k}`}>
                {st === 'pass' ? <IcCheckCircle size={18} /> : st === 'fail' ? <IcX size={18} /> : <IcInfo size={18} />}
                <span className="ls-check-l">{c.label}</span>
                <span className="ls-check-s">{st === 'pass' ? t('ls.asgPass') : st === 'fail' ? t('ls.asgFail') : t('ls.asgNotRun')}</span>
              </li>
            );
          })}
        </ul>
      </section>
      <div aria-live="polite">
        {shown && (ok === task.checks.length || passed)
          ? <p className="cx-feedback cx-feedback-right" data-testid="ls-asg-done"><IcCheckCircle size={18} /><span><strong>{t('ls.asgAll')}</strong></span></p>
          : shown && <p className="cx-feedback cx-feedback-hint" data-testid="ls-asg-some"><IcInfo size={18} /><span>{t('ls.asgSome', { d: ok, n: task.checks.length })}</span></p>}
      </div>
      {res?.got && !res.got.error && <ResultTable r={res.got} label={t('cx.yours')} testid="ls-got" t={t} />}
      {res?.got?.error && <pre className="cx-error" data-testid="ls-got">{res.got.error}</pre>}
    </section>
  );
}
