// SQL course mode (PR CM1): the SQL playground beside a Video, with Notes and Discuss tabs. Playground: the SQL
// practice editor (PracticeEditor, as everywhere SQL is written on nm7) on the lesson's tables or a sample database,
// run in SQLite in this browser (lib/sql/run.js, a fresh database each run: nothing is kept). Notes: My notes on the
// lesson (LessonNotes.jsx, saved to the account as on the lesson page). Discuss: coming soon.
import { useEffect, useRef, useState } from 'react';
import { IcPlay, IcStop } from '../../../../components/icons';
import { runSql } from '../../../../lib/sql/run';
import PracticeEditor from '../../practice/problem/PracticeEditor';
import CodeEditor from '../../../playground/CodeEditor';
import { ResultTable, TRY_DATABASES } from '../ResultTable';
import LessonNotes from '../LessonNotes';

const STATUS = { timeout: 'Your query took longer than 10 seconds and was stopped.', loadfail: 'SQLite did not load. Check your connection and try again.', stopped: 'Stopped.' };
const TABS = [['play', 'Playground'], ['notes', 'Notes'], ['discuss', 'Discuss']];

export function SqlRunner({ setup, starter, docKey, t, Editor = CodeEditor, run = runSql }) {
  const [code, setCode] = useState(starter);
  const [version, setVersion] = useState(0);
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
    <div className="stack g12 cm-runner" data-testid="cm-playground">
      <div className="pp-pane cx-try-editor">
        <PracticeEditor toolsLabel="Playground tools" picker={{ label: 'Database', value: 'sqlite', options: TRY_DATABASES, onChange: () => {}, testid: 'cm-pg-db' }}
          onReset={() => { setCode(starter); setVersion((n) => n + 1); setRes(null); }} resetTestid="cm-pg-reset" file="playground.sql" text={code} docKey={`${docKey}:${version}`}
          onChange={setCode} tabSize={2} label="Your SQL" plain={{ testid: 'cm-pg-code' }} Editor={Editor} />
      </div>
      <div className="cx-controls">
        {running
          ? <button type="button" className="btn btn-ink" onClick={() => { job.current?.stop(); setRunning(false); }}><IcStop size={16} />Stop</button>
          : <button type="button" className="btn btn-ink" onClick={go} data-testid="cm-pg-run"><IcPlay size={16} />Run</button>}
      </div>
      <div aria-live="polite">
        {res?.error && <pre className="cx-error" data-testid="cm-pg-error">{res.error}</pre>}
        {res?.got ? <ResultTable r={res.got} label="Result" testid="cm-pg-result" t={t} /> : !res && <p className="small muted">Press Run to see the rows.</p>}
      </div>
    </div>
  );
}

export default function ModePlayground({ setup, starter, docKey, lessonId, note, onNote, t, Editor }) {
  const [tab, setTab] = useState('play');
  return (
    <section className="cm-pg" aria-label="SQL playground" data-testid="cm-pg">
      <div className="pp-tabs" role="tablist" aria-label="Playground">
        {TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} className="pp-tab" onClick={() => setTab(k)} data-testid={`cm-pg-tab-${k}`}>{l}</button>)}
      </div>
      <div className="cm-pg-body">
        {tab === 'play' && <SqlRunner setup={setup} starter={starter} docKey={docKey} t={t} Editor={Editor} />}
        {tab === 'notes' && (lessonId
          ? <LessonNotes lessonId={lessonId} note={note} t={t} onSaved={onNote} />
          : <p className="small muted" data-testid="cm-notes-none">Notes are kept on each lesson. Open a lesson's Video to write your notes there.</p>)}
        {tab === 'discuss' && <p className="small muted" data-testid="cm-discuss">Discussion is coming soon. Until then, ask your doubts in your college group or at Help.</p>}
      </div>
    </section>
  );
}
