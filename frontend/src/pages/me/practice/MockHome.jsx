// Mock company tests (/me/practice/mock): the tests (sections, questions and time), the rules before starting, my
// running test (Continue) and my past attempts (each opens its report), with the best score and a small trend per test
// and a filter by test. Free; signed in only, like all of Practice.
// Company pattern-style tests carry the not-affiliated note and a "Not included yet" line for the rounds nm7 does not
// run. Text names only: no company logos or branding.
// PR D1: Mock company tests moved into Company prep: /me/prep shows these tests and my attempts (MockTests) under the
// company packs (each pack also shows its own mocks), and /me/practice/mock opens it there.
import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcClock } from '../../../components/icons';
import { affiliationNote, historyByTest, minutes, notIncludedLine, sectionRows, sectionSize, testKinds, trendWord } from '../../../lib/mock';
import { listTests, mockAvailable, startAttempt } from '../../../lib/mock/api';
import { NotAvailable } from './MockAttempt';
import '../../../styles/practice.css';

const day = (ms) => { try { return new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }); } catch { return ''; } };

/** The last few scores of a test as small bars (oldest first), with the same numbers for screen readers. */
export function Trend({ trend, testid }) {
  if (!trend?.length) return null;
  const word = trendWord(trend);
  return (
    <span className="mk-trend" role="img" aria-label={`Last ${trend.length} ${trend.length === 1 ? 'score' : 'scores'}, oldest first: ${trend.map((p) => `${p}%`).join(', ')}${word ? `; ${word}` : ''}`} data-testid={testid}>
      {trend.map((p, k) => <span key={k} className="mk-trend-bar" style={{ height: `${Math.max(8, p)}%` }} data-pct={p} />)}
    </span>
  );
}

/** Best score and trend per test (finished attempts only). */
export function BestPerTest({ attempts }) {
  const groups = useMemo(() => historyByTest(attempts), [attempts]);
  if (!groups.length) return null;
  return (
    <ul className="px-list mk-best" data-testid="mk-best">
      {groups.map((g) => (
        <li key={g.testId} className="px-row mk-best-row" data-testid={`mk-best-${g.testId}`}>
          <span style={{ minWidth: 0 }}><strong>{g.name}</strong><span className="xs muted"> · {g.count} {g.count === 1 ? 'attempt' : 'attempts'}</span></span>
          <Link className="small" to={`/me/practice/mock/report/${g.best.id}`} data-testid={`mk-best-score-${g.testId}`}>Best {g.best.score}/{g.best.max} ({g.best.pct}%)</Link>
          <Trend trend={g.trend} testid={`mk-trend-${g.testId}`} />
        </li>
      ))}
    </ul>
  );
}

/** My attempts, newest first: a finished one opens its report, the running one its test. Above them: the best score
 *  and a small trend per test, and a filter by test. */
export function History({ attempts, here }) {
  const [only, setOnly] = useState('all');
  const tests = useMemo(() => {
    const seen = new Map();
    for (const a of attempts || []) if (!seen.has(a.testId || a.name)) seen.set(a.testId || a.name, a.name);
    return [...seen.entries()];
  }, [attempts]);
  if (!attempts?.length) return <p className="small muted" data-testid="mk-history-empty">No attempts yet. Your past tests and their reports will show here.</p>;
  const shown = only === 'all' ? attempts : attempts.filter((a) => (a.testId || a.name) === only);
  return (
    <div className="stack g8">
      <BestPerTest attempts={attempts} />
      {tests.length > 1 && (
        <label className="row g8 small mk-filter">
          <span>Show</span>
          <select className="input" value={only} onChange={(e) => setOnly(e.target.value)} data-testid="mk-history-filter">
            <option value="all">All tests</option>
            {tests.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
          </select>
        </label>
      )}
      <ul className="px-list" data-testid="mk-history">
        {shown.map((a) => (
          <li key={a.id}>
            <Link className="px-row mk-hist" to={a.status === 'running' ? `/me/practice/mock/attempt/${a.id}` : `/me/practice/mock/report/${a.id}`} aria-current={a.id === here ? 'page' : undefined} data-testid={`mk-hist-${a.id}`}>
              <span className="px-id">{day(a.at)}</span>
              <span style={{ minWidth: 0 }}>{a.name}</span>
              {a.status === 'running' ? <span className="px-tag px-tag-live">In progress</span> : <strong>{a.score}/{a.max}</strong>}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** "Numerical (25 min), Cognitive and technical: Verbal, Reasoning (90 min shared), Coding (45 min)". */
function rulesOrder(test) {
  return sectionRows(test).filter((s) => s.first).map((s) => (s.blockName
    ? `${s.blockName}: ${test.sections.filter((x) => x.block === s.block).map((x) => x.name).join(', ')} (${minutes(s.seconds)} shared)`
    : `${s.name} (${minutes(s.seconds)})`)).join(', ');
}

function Rules({ test, onStart, onCancel, busy }) {
  return (
    <div className="pp-confirm mk-rules" role="dialog" aria-label={`Start ${test.name}?`} data-testid="mk-rules">
      <strong>Before you start</strong>
      <ul className="small mk-rule-list">
        <li>The sections come in this order, each with its own timer: {rulesOrder(test)}.</li>
        {test.blocks?.length > 0 && test.blocks.map((b) => <li key={b.id}>{b.name} is one timer of {minutes(b.seconds)} for {test.sections.filter((s) => s.block === b.id).map((s) => s.name).join(', ')}: move between them as you like until it ends.</li>)}
        <li>When a section’s time is up, the next one starts by itself and your answers are kept. You cannot go back to a finished section.</li>
        <li>Every answer is saved as you go. If the page reloads or the connection drops, open the test again and carry on; the timer keeps running.</li>
        <li>Full screen is best. Leaving the tab or full screen is counted and shown on your report; it never ends your test.</li>
        <li>There are no minus marks. Practice results are only for you and never count as a verified score.</li>
      </ul>
      <div className="px-actions">
        <button type="button" className="btn btn-signal" onClick={onStart} disabled={busy} data-testid="mk-start-yes">{busy ? 'Starting...' : `Start: ${minutes(test.seconds)}`}<IcArrowRight size={16} /></button>
        <button type="button" className="btn btn-outline" onClick={onCancel}>Not now</button>
      </div>
    </div>
  );
}

export default function MockHome() {
  return (
    <div className="stack g16">
      <Link className="px-back" to="/me/prep"><IcArrowLeft size={16} />Company prep</Link>
      <MeHead title="Mock company tests" sub="Full timed tests in the pattern companies use for campus hiring, with a report after. Free." />
      <MockTests />
    </div>
  );
}

/** The tests, the running one and my attempts (on Company prep). */
export function MockTests() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [err, setErr] = useState('');
  const [ask, setAsk] = useState(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    if (!mockAvailable()) return undefined;
    let on = true;
    listTests().then((r) => on && setData(r), (e) => on && setErr(e.message || 'The tests did not load.'));
    return () => { on = false; };
  }, []);
  const start = async (t) => {
    setBusy(true); setErr('');
    try {
      const a = await startAttempt(t.id);
      navigate(`/me/practice/mock/attempt/${encodeURIComponent(a.id)}`);
    } catch (e) { setErr(e.message || 'The test did not start. Try again.'); } finally { setBusy(false); }
  };
  return (
    <div className="stack g16" data-testid="mk-tests">
      {!mockAvailable() ? <NotAvailable /> : (
        <>
          {err && <p className="px-note bad" role="alert">{err}</p>}
          {!data && !err && <p className="muted" role="status">Loading the tests...</p>}
          {data?.running && (
            <section className="px-card stack g8" data-testid="mk-running">
              <strong className="px-card-title">Your {data.running.name} is in progress</strong>
              <span className="small muted">The timer keeps running. Carry on where you left off.</span>
              <Link className="btn btn-signal px-go" style={{ alignSelf: 'flex-start' }} to={`/me/practice/mock/attempt/${data.running.id}`} data-testid="mk-continue">Continue the test<IcArrowRight size={16} /></Link>
            </section>
          )}
          {data && (
            <ul className="px-grid mk-tests">
              {data.tests.map((t) => (
                <li key={t.id}>
                  <section className="px-card stack g12" data-testid={`mk-test-${t.id}`}>
                    <strong className="px-card-title">{t.name}</strong>
                    {t.company && <span className="xs mk-note" data-testid={`mk-note-${t.id}`}>{affiliationNote(t.company)}</span>}
                    {t.line && <span className="small muted">{t.line}</span>}
                    <span className="row g8 small"><IcClock size={16} />{t.questions} questions · {minutes(t.seconds)}</span>
                    <div className="ap-table-wrap">
                      <table className="ap-table mk-table">
                        <caption className="sr-only">Sections of {t.name}</caption>
                        <thead><tr><th scope="col">Section</th><th scope="col">Questions</th><th scope="col">Time</th></tr></thead>
                        <tbody>
                          {sectionRows(t).map((s) => (
                            <tr key={s.id} data-block={s.block || undefined}>
                              <th scope="row">{s.name}</th>
                              <td>{sectionSize(s)}</td>
                              {s.first && <td rowSpan={s.span}>{minutes(s.seconds)}{s.blockName ? <span className="xs muted mk-shared"> shared: {s.blockName}</span> : null}</td>}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                    <span className="xs muted">{testKinds(t.sections).join(', ')}</span>
                    {t.notIncluded?.length > 0 && <span className="xs muted" data-testid={`mk-missing-${t.id}`}>{notIncludedLine(t.notIncluded)}</span>}
                    {ask === t.id
                      ? <Rules test={t} busy={busy} onStart={() => start(t)} onCancel={() => setAsk(null)} />
                      : !(data.running && data.running.testId === t.id) && <button type="button" className="btn btn-signal px-go" style={{ alignSelf: 'flex-start' }} disabled={!!data.running} onClick={() => setAsk(t.id)} data-testid={`mk-start-${t.id}`}>Start the test<IcArrowRight size={16} /></button>}
                  </section>
                </li>
              ))}
            </ul>
          )}
          {data && (
            <section className="stack g8" aria-labelledby="mk-h-history">
              <h2 className="mcard-title" id="mk-h-history">Your attempts</h2>
              <History attempts={data.attempts} />
            </section>
          )}
        </>
      )}
    </div>
  );
}
