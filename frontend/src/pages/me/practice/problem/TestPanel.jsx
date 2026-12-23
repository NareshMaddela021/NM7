// The bottom panel: Testcase (Case 1..3, editable, "+ Add case" up to 6) and Test result (pass / fail per case,
// Input, Expected, Your output). Also the shared result messages and the Debug panel.
import { useState } from 'react';
import { IcCheck, IcPlus, IcX } from '../../../../components/icons';
import { MAX_CASES } from '../../../../lib/coding/cases';
import { signature } from '../../../../lib/coding/langs';
import { SOON } from '../../../../lib/coding/runner';

export const MESSAGES = {
  timeout: 'Your code took longer than 10 seconds and was stopped. Look for a loop that never ends, or a slow step inside a loop.',
  loadfail: 'Python did not load. Check your internet connection and try again.',
  stopped: 'Stopped.',
  soon: SOON,
};

/** "Accepted", "Wrong answer", "3 of 3 passed" ... for a run or a submit. */
export function headline(res) {
  if (!res || res.status === 'running') return '';
  if (res.status !== 'ok') return res.status === 'soon' ? 'Coming soon' : res.status === 'stopped' ? 'Stopped' : res.status === 'timeout' ? 'Time limit exceeded' : 'Error';
  const known = res.cases.filter((c) => c.ok !== null);
  const passed = known.filter((c) => c.ok).length;
  if (res.kind === 'submit') {
    if (passed === known.length && known.length) return 'Accepted';
    const first = res.cases.find((c) => c.ok === false || c.error); // a crash on the first failed test is not a wrong answer
    return first?.error ? 'Runtime error' : 'Wrong answer';
  }
  if (!known.length) return 'Ran';
  return passed === known.length ? 'All passed' : `${passed} of ${known.length} passed`;
}

/** The function gave back nothing (Python None, JavaScript undefined) where the answer is not itself null. */
export const returnedNothing = (c) => !c.stdio && !c.error && (c.got === 'null' || c.got === '') && c.expected !== 'null';

function Nothing() {
  return (
    <div className="stack g4" data-testid="pp-nothing">
      <pre className="px-pre pp-wrong">Nothing (your function didn't return a value)</pre>
      <span className="small muted">Did you forget return?</span>
    </div>
  );
}

const chip = (c) => (c.ok === true ? 'ok' : c.ok === false || c.error ? 'bad' : 'own');

function CaseTabs({ count, active, setActive, label = 'Case', results, onAdd, onRemove }) {
  return (
    <div className="pp-cases" role="tablist" aria-label={`${label}s`}>
      {Array.from({ length: count }, (_, k) => {
        const c = results?.[k];
        return (
          <span key={k} className="pp-case-wrap">
            <button type="button" role="tab" aria-selected={active === k} className={`pp-case ${c ? chip(c) : ''}`} onClick={() => setActive(k)} data-testid={`pp-case-${k}`}>
              {c && (c.ok === true ? <IcCheck size={14} /> : c.ok === false || c.error ? <IcX size={14} /> : null)}{label} {k + 1}
            </button>
            {onRemove && count > 1 && active === k && <button type="button" className="pp-case-x" aria-label={`Remove case ${k + 1}`} onClick={() => onRemove(k)}><IcX size={14} /></button>}
          </span>
        );
      })}
      {onAdd && count < MAX_CASES && <button type="button" className="pp-case pp-add" onClick={onAdd} data-testid="pp-add-case"><IcPlus size={14} />Add case</button>}
    </div>
  );
}

export function Testcase({ p, cases, setCases, lang = 'python' }) {
  const [active, setActive] = useState(0);
  const { params } = signature(p);
  const k = Math.min(active, cases.length - 1);
  const c = cases[k];
  const edit = (j, v) => setCases(cases.map((x, i) => (i === k ? { ...x, args: x.args.map((a, n) => (n === j ? v : a)) } : x)));
  return (
    <div className="stack g12" data-testid="pp-testcase">
      <CaseTabs count={cases.length} active={k} setActive={setActive}
        onAdd={() => { const last = cases[cases.length - 1]; setCases([...cases, { args: [...(last?.args || params.map(() => ''))], ...(last?.fetch ? { fetch: last.fetch } : {}) }]); setActive(cases.length); }}
        onRemove={(i) => { setCases(cases.filter((_, n) => n !== i)); setActive(Math.max(0, i - 1)); }} />
      {c && p.kind === 'stdio' && (
        <label key={`${k}-in`} className="stack g4">
          <span className="small muted">{p.inputLabel || (lang === 'python' ? 'Input (what input() reads, one line each)' : 'Input (what your program reads, one line each)')}</span>
          <textarea className="input pp-arg pb-stdin" rows={Math.min(8, Math.max(2, String(c.args[0] ?? '').split('\n').length))} value={c.args[0] ?? ''} onChange={(e) => edit(0, e.target.value)} spellCheck={false} autoCapitalize="off" autoComplete="off" placeholder="(no input)" data-testid="pp-stdin" />
        </label>
      )}
      {c && p.kind === 'stdio' && c.files && (
        <div className="stack g4" data-testid="pp-files">
          {Object.entries(c.files).map(([name, text]) => <div key={name} className="stack g4"><span className="small muted">File {name} (ready before your program runs)</span><pre className="px-pre">{text || '(empty file)'}</pre></div>)}
        </div>
      )}
      {c && p.kind !== 'stdio' && params.map((x, j) => (
        <label key={`${k}-${j}`} className="stack g4">
          <span className="small muted"><code>{x.name} =</code></span>
          <input className="input pp-arg" value={c.args[j] ?? ''} onChange={(e) => edit(j, e.target.value)} spellCheck={false} autoCapitalize="off" autoComplete="off" data-testid={`pp-arg-${j}`} />
        </label>
      ))}
      <p className="muted small">{p.kind === 'stdio' ? 'Change the input to try your own. Only the problem’s own inputs have an expected output.' : <>Change a value to try your own case. Your own cases show your output; only the problem’s cases have an expected answer.</>}</p>
    </div>
  );
}

function StdioDetail({ c, mistake }) {
  return (
    <div className="stack g8" data-testid="pb-detail">
      <div className="stack g4"><span className="small muted">Input</span><pre className="px-pre">{c.input === '' ? '(no input)' : c.input}</pre></div>
      {c.message && <p className="px-note bad" data-testid="pb-message">{c.message}</p>}
      {c.expected !== '' && <div className="stack g4"><span className="small muted">Expected output</span><pre className="px-pre">{c.expected}</pre></div>}
      <div className="stack g4"><span className="small muted">Your output</span><pre className={`px-pre ${c.ok === false ? 'pp-wrong' : ''}`} data-testid="pb-got">{c.got === '' ? '(nothing printed)' : c.got}</pre></div>
      {c.error && <div className="stack g4"><span className="small muted">Error</span><pre className="px-note bad">{c.error}</pre></div>}
      {mistake && c.ok === false && <div className="pp-mistake" data-testid="pb-mistake"><strong className="small">Common mistake</strong><p>{mistake}</p></div>}
    </div>
  );
}

function Detail({ c, mistake }) {
  if (c.stdio) return <StdioDetail c={c} mistake={mistake} />;
  return (
    <div className="stack g8">
      <div className="stack g4"><span className="small muted">Input</span><pre className="px-pre">{c.input}</pre></div>
      {c.expected !== '' && <div className="stack g4"><span className="small muted">Expected</span><pre className="px-pre">{c.expected}</pre></div>}
      {c.error
        ? <div className="stack g4"><span className="small muted">Error</span><pre className="px-note bad">{c.error}</pre></div>
        : <div className="stack g4"><span className="small muted">Your output</span>{returnedNothing(c) ? <Nothing /> : <pre className={`px-pre ${c.ok === false ? 'pp-wrong' : ''}`}>{c.got || 'null'}</pre>}</div>}
      {c.out && <div className="stack g4"><span className="small muted">Printed</span><pre className="px-pre">{c.out}</pre></div>}
    </div>
  );
}

export function Result({ res, loadingPython, mistake = '' }) {
  const [pick, setPick] = useState(-1);
  if (!res) return <p className="muted" data-testid="pp-result">Run your code to see the results here.</p>;
  if (res.status === 'running') return <p className="px-note" role="status" data-testid="pp-result">{loadingPython ? 'Loading Python (first time only)...' : res.kind === 'submit' ? 'Checking every test...' : 'Running...'}</p>;
  if (res.status !== 'ok') {
    return (
      <div className="stack g8" data-testid="pp-result">
        <strong className={`pp-head ${res.status === 'soon' ? '' : 'bad'}`}>{headline(res)}</strong>
        <p className={`px-note ${res.status === 'soon' ? '' : 'bad'}`} role="alert" data-testid="px-error">{res.error || MESSAGES[res.status] || 'Something went wrong.'}</p>
      </div>
    );
  }
  const h = headline(res);
  const good = h === 'Accepted' || h === 'All passed';
  const firstBad = res.cases.findIndex((c) => c.ok === false || c.error);
  const k = pick >= 0 && pick < res.cases.length ? pick : res.kind === 'submit' ? Math.max(0, firstBad) : 0;
  const known = res.cases.filter((c) => c.ok !== null);
  return (
    <div className="stack g12" data-testid="pp-result">
      <p className="row g8 wrap">
        <strong className={`pp-head ${good ? 'ok' : h === 'Ran' ? '' : 'bad'}`} role="status">{h}</strong>
        {res.kind === 'submit' && <span className="muted small">{known.filter((c) => c.ok).length} / {known.length} tests passed</span>}
      </p>
      {res.kind === 'submit'
        ? (firstBad >= 0 && <><span className="small muted">First failed test</span><Detail c={res.cases[firstBad]} mistake={mistake} /></>)
        : <><CaseTabs count={res.cases.length} active={k} setActive={setPick} results={res.cases} /><Detail c={res.cases[k]} mistake={mistake} /></>}
    </div>
  );
}

export default function TestPanel({ p, tab, setTab, cases, setCases, res, loadingPython, lang = 'python' }) {
  return (
    <section className="pp-pane pp-tests" aria-label="Tests">
      <div className="pp-tabs" role="tablist" aria-label="Tests">
        <button type="button" role="tab" aria-selected={tab === 'cases'} className="pp-tab" onClick={() => setTab('cases')} data-testid="pp-tab-cases">Testcase</button>
        <button type="button" role="tab" aria-selected={tab === 'result'} className="pp-tab" onClick={() => setTab('result')} data-testid="pp-tab-result">Test result</button>
      </div>
      <div className="pp-body">
        {tab === 'cases' ? <Testcase p={p} cases={cases} setCases={setCases} lang={lang} /> : <Result key={res?.at || 0} res={res} loadingPython={loadingPython} mistake={p.kind === 'stdio' ? p.mistake : ''} />}
      </div>
    </section>
  );
}

/** Debug: per case passed / failed, everything printed, and the error with its line number. */
export function DebugPanel({ res, loadingPython }) {
  return (
    <section className="pp-pane pp-debug" aria-label="Debug" data-testid="pp-debug">
      <div className="pp-tabs"><span className="pp-tab" aria-selected="true">Debug</span></div>
      <div className="pp-body"><DebugBody res={res} loadingPython={loadingPython} /></div>
    </section>
  );
}

/** The Debug output on its own (the coding layout shows it in Test result after Debug). */
export function DebugBody({ res, loadingPython }) {
  let body;
  if (!res) body = <p className="muted">Press Debug or Run to see what your code prints for each case.</p>;
  else if (res.status === 'running') body = <p className="px-note" role="status">{loadingPython ? 'Loading Python (first time only)...' : 'Running...'}</p>;
  else if (res.status !== 'ok') {
    body = (
      <div className="stack g8">
        {res.printed && <div className="stack g4"><span className="small muted">Printed before the tests</span><pre className="px-pre">{res.printed}</pre></div>}
        <pre className={`px-note ${res.status === 'soon' ? '' : 'bad'}`} role="alert">{res.error || MESSAGES[res.status] || 'Something went wrong.'}</pre>
      </div>
    );
  } else {
    body = (
      <div className="stack g12">
        {res.printed && <div className="stack g4"><span className="small muted">Printed before the tests</span><pre className="px-pre">{res.printed}</pre></div>}
        {res.cases.map((c, k) => (
          <div key={k} className={`pp-dbg ${chip(c)}`}>
            <strong className="row g4">{c.ok === true ? <IcCheck size={14} /> : c.ok === false || c.error ? <IcX size={14} /> : null}Case {k + 1}: {c.ok === true ? 'passed' : c.ok === false ? 'failed' : c.error ? 'error' : 'your case'}</strong>
            <pre className="px-pre">{c.out || '(nothing printed)'}</pre>
            {c.error && <pre className="px-note bad">{c.error}</pre>}
            {returnedNothing(c) && <Nothing />}
          </div>
        ))}
      </div>
    );
  }
  return <div data-testid="pp-debug-body">{body}</div>;
}

export function NotesPanel({ notes, setNotes, saving, where = 'Saved to your account' }) {
  return (
    <section className="pp-pane pp-notes" aria-label="Notes" data-testid="pp-notes">
      <div className="pp-tabs"><span className="pp-tab" aria-selected="true">Notes</span><span className="muted small pp-right-note">{saving ? 'Saving...' : where}</span></div>
      <div className="pp-body">
        <textarea className="input pp-notes-box" value={notes} onChange={(e) => setNotes(e.target.value)} maxLength={5000} placeholder="Your notes for this problem: the idea, edge cases, what to remember." aria-label="Your notes for this problem" />
      </div>
    </section>
  );
}
