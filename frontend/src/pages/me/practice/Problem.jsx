// One coding problem (/me/practice/coding/:id): the statement, example, constraints and a hint on the left; a Python
// code box on the right (Tab = 4 spaces) with Run tests, Reset, Previous / Next. The tests run in this browser
// (lib/coding/run.js: Python in WebAssembly, loaded on the first run). All tests pass = solved, saved to the account.
import { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcCheck, IcPlay, IcRefresh, IcStop, IcX } from '../../../components/icons';
import { neighbours, problemById, starter, topicById } from '../../../lib/coding';
import { useProblem } from '../../../lib/codingStore';
import { runTests } from '../../../lib/coding/run';
import { Level } from './PracticeHome';
import '../../../styles/practice.css';

let pythonReady = false; // after the first run in this tab, Python comes from the browser's cache

const MESSAGES = {
  timeout: 'Your code took longer than 10 seconds and was stopped. Look for a loop that never ends, or a slow step inside a loop.',
  loadfail: 'Python did not load. Check your internet connection and try again.',
  stopped: 'Stopped.',
};

/** Tab puts 4 spaces in (Shift+Tab takes up to 4 away at the start of the line); Esc lets Tab leave the box. */
export function onCodeKey(e, setValue) {
  if (e.key !== 'Tab' || e.currentTarget.dataset.escaped) { if (e.key === 'Escape') e.currentTarget.dataset.escaped = '1'; return; }
  e.preventDefault();
  const el = e.currentTarget;
  const { selectionStart: a, selectionEnd: b, value } = el;
  if (e.shiftKey) {
    const start = value.lastIndexOf('\n', a - 1) + 1;
    const cut = (value.slice(start).match(/^ {1,4}/) || [''])[0].length;
    if (!cut) return;
    const next = value.slice(0, start) + value.slice(start + cut);
    setValue(next);
    requestAnimationFrame(() => { el.selectionStart = Math.max(start, a - cut); el.selectionEnd = Math.max(start, b - cut); });
    return;
  }
  const next = `${value.slice(0, a)}    ${value.slice(b)}`;
  setValue(next);
  requestAnimationFrame(() => { el.selectionStart = el.selectionEnd = a + 4; });
}

function Results({ res }) {
  if (!res) return null;
  if (res.status === 'running') return <p className="px-note" role="status">{res.loading ? 'Loading Python (first time only)...' : 'Running tests...'}</p>;
  if (res.status !== 'ok') return <p className="px-note bad" role="alert" data-testid="px-error">{res.error || MESSAGES[res.status] || 'Something went wrong.'}</p>;
  const passed = res.tests.filter((t) => t.ok).length;
  const all = passed === res.tests.length && passed > 0;
  return (
    <div className="stack g8" data-testid="px-results">
      <p className={`px-note ${all ? 'ok' : ''}`} role="status">{all ? `All ${res.tests.length} tests passed. Solved.` : `${passed} of ${res.tests.length} tests passed.`}</p>
      <ul className="px-tests">
        {res.tests.map((t, i) => (
          <li key={i} className={`px-test ${t.ok ? 'ok' : 'bad'}`}>
            <strong className="row g4">{t.ok ? <IcCheck size={14} /> : <IcX size={14} />}Test {i + 1}: {t.ok ? 'passed' : 'failed'}</strong>
            <span>Input: <code>{t.args}</code></span>
            <span>Expected: <code>{t.expected}</code></span>
            {t.error ? <span>Error: <code>{t.error}</code></span> : <span>Got: <code>{t.got}</code></span>}
            {t.out && <span>Printed: <code>{t.out}</code></span>}
          </li>
        ))}
      </ul>
    </div>
  );
}

function Editor({ p }) {
  const { saved, setCode, passed, saving, error } = useProblem(p.id);
  const [code, setLocal] = useState(null);
  const [res, setRes] = useState(null);
  const [hint, setHint] = useState(false);
  const run = useRef(null);
  useEffect(() => () => run.current?.stop(), []);
  const value = code ?? (saved ? saved.code || starter(p) : '');
  const change = (v) => { setLocal(v); setCode(v); };
  const go = async () => {
    run.current?.stop();
    setRes({ status: 'running', loading: !pythonReady });
    const r = runTests({ code: value, fn: p.fn, tests: p.tests }, { onReady: () => { pythonReady = true; setRes({ status: 'running', loading: false }); } });
    run.current = r;
    const out = await r.done;
    if (run.current !== r) return;
    run.current = null;
    setRes(out);
    if (out.status === 'ok' && out.tests.length && out.tests.every((t) => t.ok)) passed(value);
  };
  const reset = () => { if (window.confirm('Start again from the empty function? Your code for this problem will be replaced.')) change(starter(p)); };
  const running = res?.status === 'running';
  return (
    <div className="px-problem">
      <section className="stack g12" aria-labelledby="px-h-problem">
        <div className="row g8"><Level level={p.level} />{saved?.solved && <span className="px-solved" data-testid="px-solved"><IcCheck size={14} />Solved</span>}</div>
        <h2 className="mcard-title" id="px-h-problem" style={{ fontSize: 22 }}>{p.title}</h2>
        <p className="px-text">{p.text}</p>
        {p.example && <div className="stack g4"><strong className="small">Example</strong><pre className="px-pre">{p.example}</pre></div>}
        {p.constraints && <div className="stack g4"><strong className="small">Constraints</strong><pre className="px-pre">{p.constraints}</pre></div>}
        {p.hint && (hint
          ? <p className="px-note" data-testid="px-hint"><strong>Hint: </strong>{p.hint}</p>
          : <button type="button" className="btn btn-outline" style={{ alignSelf: 'flex-start', minHeight: 44 }} onClick={() => setHint(true)}>Show hint</button>)}
      </section>
      <section className="stack g12" aria-label="Your code">
        <label className="stack g4">
          <span className="small muted">Python · Tab adds 4 spaces · press Esc, then Tab, to leave the box{saving ? ' · Saving...' : ''}</span>
          <textarea className="px-code" value={value} disabled={!saved} spellCheck={false} autoCapitalize="off" autoComplete="off" autoCorrect="off"
            onChange={(e) => change(e.target.value)} onKeyDown={(e) => onCodeKey(e, change)} onFocus={(e) => { delete e.currentTarget.dataset.escaped; }} aria-label={`Python code for ${p.title}`} data-testid="px-code" />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <div className="px-actions">
          {running
            ? <button type="button" className="btn btn-ink" onClick={() => run.current?.stop()}><IcStop size={16} />Stop</button>
            : <button type="button" className="btn btn-signal" onClick={go} disabled={!saved} data-testid="px-run"><IcPlay size={16} />Run tests</button>}
          <button type="button" className="btn btn-outline" onClick={reset} disabled={running || !saved}><IcRefresh size={16} />Reset</button>
        </div>
        <Results res={res} />
      </section>
    </div>
  );
}

export default function Problem() {
  const { id } = useParams();
  const p = problemById(id);
  if (!p) {
    return (
      <div className="stack g16">
        <Link className="px-back" to="/me/practice/coding"><IcArrowLeft size={16} />Coding practice</Link>
        <MeHead title="Problem not found" sub="This problem isn't here. Pick one from the list." />
      </div>
    );
  }
  const t = topicById(p.topic);
  const { prev, next } = neighbours(p.id);
  return (
    <div className="stack g16">
      <Link className="px-back" to={`/me/practice/coding?topic=${t.id}`}><IcArrowLeft size={16} />{t.name}</Link>
      <Editor key={p.id} p={p} />
      <nav className="px-nav" aria-label="Other problems">
        {prev ? <Link className="btn btn-outline" to={`/me/practice/coding/${prev.id}`} data-testid="px-prev"><IcArrowLeft size={16} />Previous</Link> : <span />}
        {next ? <Link className="btn btn-outline" to={`/me/practice/coding/${next.id}`} data-testid="px-next">Next<IcArrowRight size={16} /></Link> : <span />}
      </nav>
    </div>
  );
}
