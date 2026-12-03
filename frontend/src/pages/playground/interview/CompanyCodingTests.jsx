// Code playground STEP D: Hire now > Coding tests (loaded lazily from CompanyHire.jsx; Verified companies only, the
// server checks). Make a test (problem, languages, time limit), send it to people you shortlisted (they get the usual
// invite email and see it in My coding tests; their timer starts when they press Start), and see each score (hidden
// tests on Nm7's server). The final code and the editor replay show only when the person chose to share them with
// your company for this test. English only, like the other company-side Trust cards.
import { Suspense, lazy, useEffect, useState } from 'react';
import { rq } from '../../../lib/company';
import { lazyRetry } from '../../../lib/chunks';
import '../../../styles/rounds.css';

const CodeReplay = lazy(lazyRetry(() => import('../../me/trust/CodeReplay')));
const Challenges = lazy(lazyRetry(() => import('./CompanyChallenges'))); // pg-hij: the company's own challenges
const enc = encodeURIComponent;
const STATE = { not_started: 'Not started', started: 'In progress', over: 'Time is up', queued: 'Being checked', running: 'Being checked', review: 'Nm7 will check it', done: 'Done' };

function Person({ base, tid, row }) {
  const [d, setD] = useState(null);
  const [watch, setWatch] = useState(false);
  useEffect(() => { rq(`${base}/${enc(tid)}/results/${enc(row.key)}`).then(setD, () => setD({})); }, [base, tid, row.key]);
  if (!d) return <span className="small muted">Loading…</span>;
  if (!d.shared) return <span className="xs muted" data-testid="ct-no-code">The candidate hasn’t chosen to share their code and replay with you. You see the score only.</span>;
  return (
    <div className="stack g8" data-testid="ct-code">
      {d.source && <pre className="pg-out">{d.source}</pre>}
      {d.replay && (watch
        ? <Suspense fallback={<span className="small muted">Loading the replay…</span>}><CodeReplay replay={d.replay} /></Suspense>
        : <div><button type="button" className="btn btn-outline btn-sm" onClick={() => setWatch(true)}>Watch how the code was written</button></div>)}
    </div>
  );
}

function Test({ base, test }) {
  const [people, setPeople] = useState(null);
  const [res, setRes] = useState(null);
  const [pick, setPick] = useState([]);
  const [open, setOpen] = useState('');
  const [msg, setMsg] = useState('');
  const load = () => {
    rq(`${base}/${enc(test.id)}/people`).then(setPeople, () => setPeople([]));
    rq(`${base}/${enc(test.id)}/results`).then(setRes, () => setRes([]));
  };
  useEffect(load, [base, test.id]);
  const send = async () => {
    try { const r = await rq(`${base}/${enc(test.id)}/send`, { method: 'POST', body: { people: pick } }); setMsg(`Sent to ${r.sent}.`); setPick([]); load(); } catch (e) { setMsg(e.message); }
  };
  const notSent = (people || []).filter((p) => !p.sent);
  return (
    <div className="stack g8">
      {notSent.length > 0 && (
        <fieldset className="stack g4"><legend className="label">Send to people you shortlisted</legend>
          {notSent.map((p) => <label key={p.key} className="small row g4"><input type="checkbox" checked={pick.includes(p.key)} onChange={() => setPick(pick.includes(p.key) ? pick.filter((x) => x !== p.key) : [...pick, p.key])} />{p.name} · {p.role}</label>)}
          <div className="row g8"><button type="button" className="btn btn-signal btn-sm" disabled={!pick.length} onClick={send} data-testid="ct-send">Send the test</button><span className="small" aria-live="polite">{msg}</span></div>
        </fieldset>
      )}
      {people && !people.length && <span className="small muted">Shortlist people for a job first; then you can send them this test.</span>}
      {res?.length > 0 && (
        <ul className="rd-list" data-testid="ct-results">
          {res.map((r) => (
            <li key={r.key} className="pg-pane stack g4">
              <button type="button" className="btn btn-ghost" onClick={() => setOpen(open === r.key ? '' : r.key)}>
                <strong>{r.name}</strong> · {STATE[r.status] || r.status}{r.status === 'done' ? ` · ${r.passed} of ${r.total} hidden tests passed (${r.score}/100)` : ''}{r.timedOut ? ' · time ran out' : ''}
              </button>
              {open === r.key && r.status === 'done' && <Person base={base} tid={test.id} row={r} />}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export default function CompanyCodingTests({ c }) {
  const base = `/api/company/${enc(c.id)}/playground/tests`;
  const [tests, setTests] = useState(null);
  const [problems, setProblems] = useState([]);
  const [f, setF] = useState({ title: '', problem: '', languages: [], minutes: 45 });
  const [open, setOpen] = useState('');
  const [msg, setMsg] = useState('');
  const [own, setOwn] = useState([]);
  const load = () => rq(base).then(setTests, () => setTests(null));
  const loadProblems = () => rq(`${base}/problems`).then((r) => { setProblems(r.problems); setOwn(r.challenges || []); setF((x) => ({ ...x, problem: x.problem || r.problems[0]?.id || '' })); }, () => {});
  useEffect(() => {
    load();
    loadProblems();
  }, [base]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!tests) return null; // not a Verified company (or the server said no): nothing shows
  const prob = [...problems, ...own].find((p) => p.id === f.problem);
  const make = async (e) => {
    e.preventDefault(); setMsg('');
    try { const t = await rq(base, { method: 'POST', body: { ...f, minutes: Number(f.minutes) } }); setOpen(t.id); setF({ ...f, title: '' }); load(); } catch (x) { setMsg(x.message); }
  };
  return (
    <section className="mcard stack g12" aria-label="Coding tests" data-testid="co-coding-tests">
      <strong className="mcard-title">Coding tests</strong>
      <span className="small muted">Choose a problem, the language and a time limit, and send it to people you shortlisted. Nm7’s server runs hidden tests for the score. You see a person’s code and replay only if they choose to share them with you.</span>
      <form className="row g8 pg-actions" onSubmit={make}>
        <label className="pg-field small">Name<input className="input" required maxLength={80} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} /></label>
        <label className="pg-field small">Problem
          <select className="input" value={f.problem} onChange={(e) => setF({ ...f, problem: e.target.value, languages: [] })}>
            {own.length > 0 ? <optgroup label="Nm7 problems">{problems.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</optgroup> : problems.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
            {own.length > 0 && <optgroup label="Your approved challenges">{own.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}</optgroup>}
          </select>
        </label>
        <label className="pg-field small">Language
          <select className="input" value={f.languages[0] || ''} onChange={(e) => setF({ ...f, languages: e.target.value ? [e.target.value] : [] })}>
            <option value="">Any offered</option>
            {(prob?.languages || []).map((l) => <option key={l.key} value={l.key}>{l.label}</option>)}
          </select>
        </label>
        <label className="pg-field small">Minutes<input className="input" type="number" min={5} max={180} value={f.minutes} onChange={(e) => setF({ ...f, minutes: e.target.value })} /></label>
        <button type="submit" className="btn btn-signal" disabled={!f.problem} data-testid="ct-make">Make the test</button>
        {msg && <span className="small" role="alert">{msg}</span>}
      </form>
      <Suspense fallback={null}><Challenges c={c} onChange={loadProblems} /></Suspense>
      <ul className="rd-list">
        {tests.map((t) => (
          <li key={t.id} className="pg-pane stack g8">
            <button type="button" className="btn btn-ghost" onClick={() => setOpen(open === t.id ? '' : t.id)}><strong>{t.title}</strong> · {t.problem} · {t.languages.join(', ')} · {t.minutes} min · sent to {t.sent}</button>
            {open === t.id && <Test base={base} test={t} />}
          </li>
        ))}
      </ul>
    </section>
  );
}
