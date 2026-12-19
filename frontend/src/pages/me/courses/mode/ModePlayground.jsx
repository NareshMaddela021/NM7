// SQL course mode (PR CM1): the SQL playground beside a Video: the SQL practice editor (PracticeEditor, as everywhere
// SQL is written on nm7) on the lesson's tables or a sample database, run in SQLite in this browser (lib/sql/run.js, a
// fresh database each run). The SQL typed there follows the student to other devices (codeStore.js, per lesson; the
// Start here video's in this browser only). Plan SQL-COURSE-FIX C9: the Notes and Discuss tabs are gone until they
// work (Notes had no box to write in, Discuss only a placeholder).
import { useEffect, useRef, useState } from 'react';
import { PLAYGROUND, flushCode, keepCode, loadCode, localCode } from './codeStore';
import { IcPlay, IcStop } from '../../../../components/icons';
import { runSql } from '../../../../lib/sql/run';
import PracticeEditor from '../../practice/problem/PracticeEditor';
import CodeEditor from '../../../playground/CodeEditor';
import { ResultTable } from '../ResultTable';

const STATUS = { timeout: 'Your query took longer than 10 seconds and was stopped.', loadfail: 'SQLite did not load. Check your connection and try again.', stopped: 'Stopped.' };

export function SqlRunner({ setup, starter, docKey, t, tables = '', empty = 'Press Run to see your first result.', Editor = CodeEditor, run = runSql, keep = false, lessonId = null }) {
  const [code, setCode] = useState(() => (keep && localCode(lessonId, PLAYGROUND)?.sql) || starter);
  const [docV, setDocV] = useState(0);
  const typed = useRef(false);
  const shown = useRef(code);
  shown.current = code;
  const edit = (text) => { typed.current = true; setCode(text); if (keep) keepCode(lessonId, PLAYGROUND, text); };
  useEffect(() => { // the newer of the account's copy and this browser's, unless the student already typed
    if (!keep) return undefined;
    let on = true;
    loadCode(lessonId, PLAYGROUND).then((c) => {
      if (!on || typed.current || !c?.sql || c.sql === shown.current) return;
      setCode(c.sql); setDocV((v) => v + 1);
    });
    return () => { on = false; flushCode(); };
  }, [keep, lessonId]);
  const [res, setRes] = useState(null);
  const [running, setRunning] = useState(false);
  const job = useRef(null);
  useEffect(() => () => job.current?.stop(), []);
  const go = async () => {
    job.current?.stop();
    setRunning(true);
    const r = run({ mode: 'check', setups: [setup || ''], answer: 'SELECT 1;', user: code });
    job.current = r;
    const out = await r.done;
    if (job.current !== r) return;
    job.current = null;
    setRunning(false);
    setRes(out.status === 'ok' ? { got: out.runs[0].got } : { error: STATUS[out.status] || out.error || 'Something went wrong.' });
  };
  return (
    <div className="cm-edwrap" data-testid="cm-playground">
      <div className="cm-edh"><span>SQLite</span><span className="cm-mut">{tables}</span></div>
      <div className="cm-ed">
        <PracticeEditor toolsLabel="Playground tools" darkEditor file="playground.sql" text={code} docKey={`${docKey}:${docV}`}
          onChange={edit} tabSize={2} label="Your SQL" plain={{ testid: 'cm-pg-code' }} Editor={Editor} />
      </div>
      <div className="cm-edrun">
        {running
          ? <button type="button" className="cm-btn cm-btn-p" onClick={() => { job.current?.stop(); setRunning(false); }}><IcStop size={15} />Stop</button>
          : <button type="button" className="cm-btn cm-btn-p" onClick={go} data-testid="cm-pg-run"><IcPlay size={15} />Run</button>}
      </div>
      <div className="cm-res" aria-live="polite">
        {res?.error && <pre className="cx-error" data-testid="cm-pg-error">{res.error}</pre>}
        {res?.got ? <ResultTable r={res.got} label="Result" testid="cm-pg-result" t={t} /> : !res && empty && <span className="cm-mut">{empty}</span>}
      </div>
    </div>
  );
}

export default function ModePlayground({ setup, starter, docKey, lessonId, t, Editor, tables, empty }) {
  return (
    <section className="cm-panel cm-pg" aria-labelledby="cm-pg-h" data-testid="cm-pg">
      <div className="cm-tabs"><h3 className="cm-tab cm-pg-h" id="cm-pg-h" aria-current="true">SQL playground</h3></div>
      <SqlRunner setup={setup} starter={starter} docKey={docKey} t={t} Editor={Editor} tables={tables} empty={empty} keep lessonId={lessonId} />
    </section>
  );
}
