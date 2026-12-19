// DSA course mode (PLAN DSA-BEGINNER), screen e): one course problem (a practice problem, the assignment or a
// chapter's grand assignment) in the course workspace, laid out like the SQL one (Workspace.jsx's classes):
//   left tabs    Description (number, title, level, Solved, the problem, exactly 3 examples with Input, Output and
//                Why), Hints (3 steps, one at a time: the idea, the approach, the outline; then the full answer: the
//                tutorial's steps, why, and the answer in the language picked), My submissions
//   right        the language switch (Python | JavaScript | Java | C++; chapter 1: Python only, no switch), the editor,
//                Reset, Run (the examples) and Submit (every test), and the result of each test
// Python and JavaScript run in this browser (lib/coding/run.js: the same engines as Practice). Java and C++ are shown
// (the starter and the answer) but do not run yet: Run and Submit say they will run on the code runner later; nothing
// is sent to any runner and nothing is spent. A pass is kept in this browser (localStore.js) and sent to the server
// (lib/dsacourse/api.js), which completes Coding practice and the Assignment. The code is kept per problem and
// language in this browser.
import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { IcArrowLeft, IcArrowRight, IcCheck, IcPlay, IcStop } from '../../../../../components/icons';
import { allPassed, runCases } from '../../../../../lib/coding/run';
import { engineCases, engineProblem, exampleTests, runsHere, starterCode } from '../../../../../lib/dsacourse/run';
import { langLabel } from '../../../../../lib/dsacourse/lang';
import PracticeEditor from '../../../practice/problem/PracticeEditor';
import { storeOf } from '../localStore';
import { LangSwitch } from './shared';

const STORE = storeOf('dsa');
const TABS = [['desc', 'Description'], ['hints', 'Hints'], ['subs', 'My submissions']];
const STATUS = { timeout: 'Your code took longer than 10 seconds and was stopped.', loadfail: 'The engine did not load. Check your connection and try again.', stopped: 'Stopped.' };
const HINT_NAMES = [['idea', 'Step 1: the idea'], ['approach', 'Step 2: the approach'], ['outline', 'Step 3: the outline']];
export const LATER = 'Java and C++ will run on the code runner later. Your code is kept. To run it now, switch to Python or JavaScript.';
const FILE = { python: 'main.py', javascript: 'main.js', java: 'Main.java', cpp: 'main.cpp' };

const show = (q, v) => (q.type === 'program' ? String(v) : JSON.stringify(v));

/** One example: its input, output and why. */
function Example({ q, e, k }) {
  const t = q.tests[e.test];
  const input = q.type === 'program' ? t.in : q.params.map((p, j) => `${p.name} = ${JSON.stringify(t[0][j])}`).join('\n');
  return (
    <div className="cm-example" data-testid={`cm-example-${k + 1}`}>
      <b className="cm-ex-h">Example {k + 1}</b>
      {(q.type !== 'program' || input) && <><div className="cm-mut cm-small">Input</div><pre>{input || '(nothing typed)'}</pre></>}
      <div className="cm-mut cm-small">Output</div><pre>{show(q, q.type === 'program' ? t.out : t[1])}</pre>
      {e.why && <p className="cm-mut cm-why"><b>Why:</b> {e.why}</p>}
    </div>
  );
}

/** The 3 hint steps, one at a time, then the full answer. */
function Hints({ q, lang }) {
  const [open, setOpen] = useState(0); // steps shown; 4: the answer too
  const answer = q.solution?.[lang] || q.solution?.python || '';
  return (
    <div data-testid="cm-hints">
      {HINT_NAMES.slice(0, open).map(([k, name]) => <div key={k} className="cm-example" data-testid={`cm-hint-${k}`}><b className="cm-ex-h">{name}</b><p>{q.hints[k]}</p></div>)}
      {open < 3 && <button type="button" className="cm-btn cm-btn-sm" onClick={() => setOpen(open + 1)} data-testid="cm-hint-more">{open === 0 ? 'Show the first hint' : 'Show the next hint'}</button>}
      {open === 3 && answer && <button type="button" className="cm-btn cm-btn-sm" onClick={() => setOpen(4)} data-testid="cm-hint-answer">Show the full answer</button>}
      {open === 4 && (
        <div className="cm-example" data-testid="cm-answer">
          <b className="cm-ex-h">The full answer</b>
          <ol>{(q.tutorial?.steps || []).map((s) => <li key={s}>{s}</li>)}</ol>
          {q.tutorial?.why && <p className="cm-mut"><b>Why:</b> {q.tutorial.why}</p>}
          <div className="cm-mut cm-small">In {langLabel(q.solution?.[lang] ? lang : 'python')}</div>
          <pre data-testid="cm-answer-code">{answer}</pre>
          {q.mistake && <p className="cm-mut"><b>A common mistake:</b> {q.mistake.text} {q.mistake.why}</p>}
        </div>
      )}
    </div>
  );
}

function ResultBody({ res, q }) {
  if (!res) return <p className="cm-mut" data-testid="cm-res-empty">Run your code to see the result here.</p>;
  if (res.status === 'running') return <p className="cm-mut" role="status" data-testid="cm-res-running">Running...</p>;
  if (res.status === 'later') return <p className="cm-mut" role="status" data-testid="cm-res-later">{LATER}</p>;
  if (res.status === 'error') return <pre className="cm-no" data-testid="cm-res-error">{res.error}</pre>;
  if (res.status !== 'ok') return <p className="cm-no" data-testid="cm-res-status">{STATUS[res.status] || 'It did not run. Please try again.'}</p>;
  return (
    <ol className="cm-tests" data-testid="cm-res-tests">
      {res.cases.map((c, k) => (
        <li key={k} className={c.ok ? 'cm-ok' : 'cm-no'} data-testid={`cm-test-${k + 1}`}>
          <b>Test {k + 1}: {c.ok ? 'passed' : 'not passed'}</b>
          {!c.ok && (
            <div className="cm-small">
              {q.type !== 'program' && <pre>{c.input}</pre>}
              <div>Expected: <code>{c.expected}</code></div>
              <div>Your answer: <code>{c.error ? c.error : c.got || '(nothing)'}</code></div>
            </div>
          )}
        </li>
      ))}
    </ol>
  );
}

/**
 * q: the problem; langs: the languages offered; lang / setLang: the student's language; back: { path, title } (the
 * coding list; null: no top bar, the grand assignment); prev / next: paths or null; onResult({ lang, passed, passedTests, totalTests }) -> Promise (the
 * server's answer, or null); solved: already solved on the account.
 */
export default function DsaWorkspace({ q, langs, lang, setLang, back, prev, next, onResult, solved = false }) {
  const local = STORE.useLocalCourse();
  const st = local.q[q.id] || {};
  const [tab, setTab] = useState('desc');
  const [docV, setDocV] = useState(0);
  const saved = st.code && typeof st.code === 'object' ? st.code[lang] : null;
  const [code, setCode] = useState(() => saved ?? starterCode(q, lang));
  const [res, setRes] = useState(null);
  const [solvedNow, setSolvedNow] = useState(null);
  const job = useRef(null);
  // a new problem or language: its own saved code (or its starter)
  useEffect(() => {
    const s = STORE.localCourse().q[q.id]?.code;
    setCode((s && typeof s === 'object' ? s[lang] : null) ?? starterCode(q, lang));
    setDocV((v) => v + 1); setRes(null); setSolvedNow(null);
  }, [q, lang]);
  useEffect(() => () => job.current?.stop?.(), []);
  const edit = (text) => {
    setCode(text);
    const s = STORE.localCourse();
    const was = s.q[q.id]?.code;
    STORE.saveCode(q.id, { ...(was && typeof was === 'object' ? was : {}), [lang]: text });
  };
  const running = res?.status === 'running';
  const go = async (mode) => {
    if (!runsHere(lang)) { setRes({ status: 'later' }); return; }
    const cases = engineCases(q, mode === 'run' ? exampleTests(q) : null);
    setRes({ status: 'running' }); setSolvedNow(null);
    job.current = runCases({ lang, code, p: engineProblem(q), cases });
    const r = await job.current.done;
    job.current = null;
    setRes(r);
    if (mode !== 'submit' || r.status === 'stopped') return;
    const passed = allPassed(r);
    const passedTests = r.status === 'ok' ? r.cases.filter((c) => c.ok === true).length : 0;
    STORE.saveSubmit(q.id, { checks: passed ? 3 : 0, score: Math.round((passedTests / Math.max(1, cases.length)) * 10), verdict: passed ? 'accepted' : 'wrong', solved: passed, lang, passedTests, totalTests: cases.length });
    setSolvedNow(passed);
    await onResult?.({ lang, passed, passedTests, totalTests: cases.length });
  };
  const isSolved = solved || !!st.solved || solvedNow === true;
  const examples = q.examples || [];
  return (
    <div className="cm-wsroot" data-testid="cm-workspace">
      {back && (
      <nav className="cm-pqtop" aria-label="Problems">
        <Link className="cm-pqback" to={back.path} data-testid="cm-ws-back"><IcArrowLeft size={15} />{back.title}</Link>
        <span className="cm-pqnav">
          {prev ? <Link className="cm-btn cm-btn-sm" to={prev} data-testid="cm-ws-prev"><IcArrowLeft size={13} />Previous</Link> : <button type="button" className="cm-btn cm-btn-sm" disabled><IcArrowLeft size={13} />Previous</button>}
          {next ? <Link className="cm-btn cm-btn-sm" to={next} data-testid="cm-ws-next">Next<IcArrowRight size={13} /></Link> : <Link className="cm-btn cm-btn-sm" to={back.path} data-testid="cm-ws-list">Back</Link>}
        </span>
      </nav>
      )}
      <div className="cm-pqws">
        <div className="cm-pqgrid">
          <section className="cm-panel cm-pqq" aria-label="Problem">
            <div className="cm-tabs" role="tablist" aria-label="Problem" data-testid="cm-qtabs">
              {TABS.map(([k, l]) => <button key={k} type="button" role="tab" aria-selected={tab === k} className="cm-tab" onClick={() => setTab(k)} data-testid={`cm-tab-${k}`}>{l}</button>)}
            </div>
            <div className="cm-desc">
              {tab === 'desc' && (
                <>
                  <h2 className="cm-qtitle" data-testid="cm-q-title">{q.display}. {q.title}</h2>
                  <div className="cm-qmeta">
                    <span className={`cm-lv cm-lv-${String(q.level || 'easy').toLowerCase()}`} data-testid="cm-q-level">{q.level}</span>
                    {isSolved && <span className="cm-solved" data-testid="cm-q-solved"><IcCheck size={12} />Solved</span>}
                  </div>
                  <p className="cm-qtext" data-testid="cm-q-prompt">{q.prompt}</p>
                  {examples.map((e, k) => <Example key={e.test} q={q} e={e} k={k} />)}
                </>
              )}
              {tab === 'hints' && <Hints q={q} lang={lang} />}
              {tab === 'subs' && (
                <ol className="cm-subs" data-testid="cm-subs">
                  {(st.subs || []).slice().reverse().map((s) => <li key={s.at}>{new Date(s.at).toLocaleString('en-GB')}: {s.verdict === 'accepted' ? 'Accepted' : 'Not yet'} ({langLabel(s.lang || 'python')}, {s.passedTests ?? 0} of {s.totalTests ?? 0} tests)</li>)}
                  {!(st.subs || []).length && <li className="cm-mut">No submissions yet.</li>}
                </ol>
              )}
            </div>
          </section>
          <div className="cm-pqr">
            <section className="cm-panel cm-pqed" aria-label="Your answer">
              <div className="cm-pqtools" role="toolbar" aria-label="Answer tools">
                <LangSwitch langs={langs} value={lang} onChange={setLang} />
                <span className="cm-pqtools-r">
                  <button type="button" className="cm-ibtn" onClick={() => { edit(starterCode(q, lang)); setDocV((v) => v + 1); }} data-testid="cm-reset">Reset</button>
                </span>
              </div>
              <div className="cm-pqbody">
                {!runsHere(lang) && <p className="cm-flash" role="status" data-testid="cm-later-note">{LATER}</p>}
                <div className="cm-ed cm-pqeditor">
                  <PracticeEditor toolsLabel="Answer tools" darkEditor file={FILE[lang]} text={code} docKey={`${q.id}:${lang}:${docV}`} onChange={edit} tabSize={4} label={`${langLabel(lang)} for ${q.title}`} plain={{ testid: 'cm-code' }} />
                </div>
              </div>
              <div className="cm-pqact">
                {running
                  ? <button type="button" className="cm-btn" onClick={() => { job.current?.stop(); }}><IcStop size={14} />Stop</button>
                  : <button type="button" className="cm-btn" onClick={() => go('run')} data-testid="cm-run"><IcPlay size={14} />Run</button>}
                <button type="button" className="cm-btn cm-btn-sig" onClick={() => go('submit')} disabled={running} data-testid="cm-submit">Submit</button>
              </div>
            </section>
            <section className="cm-panel cm-pqres" aria-label="Result" data-testid="cm-result-pane">
              <div className="cm-pqres-body">
                <ResultBody res={res} q={q} />
                {solvedNow === true && <div className="cm-ok cm-resmsg" data-testid="cm-accepted"><IcCheck size={14} />Accepted. Every test passed.</div>}
                {solvedNow === false && <div className="cm-no cm-resmsg" data-testid="cm-wrong">Not yet. Look at the tests that did not pass.</div>}
              </div>
            </section>
          </div>
        </div>
      </div>
    </div>
  );
}

