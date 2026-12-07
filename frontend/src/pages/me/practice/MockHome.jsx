// Mock company tests (/me/practice/mock): the tests (sections, questions and time), the rules before starting, my
// running test (Continue) and my past attempts (each opens its report). Free; signed in only, like all of Practice.
import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { MeHead } from '../MeLayout';
import { IcArrowLeft, IcArrowRight, IcClock } from '../../../components/icons';
import { KIND_NAME, minutes } from '../../../lib/mock';
import { listTests, mockAvailable, startAttempt } from '../../../lib/mock/api';
import { NotAvailable } from './MockAttempt';
import '../../../styles/practice.css';

const day = (ms) => { try { return new Date(ms).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }); } catch { return ''; } };

/** My attempts, newest first: a finished one opens its report, the running one its test. */
export function History({ attempts, here }) {
  if (!attempts?.length) return <p className="small muted" data-testid="mk-history-empty">No attempts yet. Your past tests and their reports will show here.</p>;
  return (
    <ul className="px-list" data-testid="mk-history">
      {attempts.map((a) => (
        <li key={a.id}>
          <Link className="px-row mk-hist" to={a.status === 'running' ? `/me/practice/mock/attempt/${a.id}` : `/me/practice/mock/report/${a.id}`} aria-current={a.id === here ? 'page' : undefined} data-testid={`mk-hist-${a.id}`}>
            <span className="px-id">{day(a.at)}</span>
            <span style={{ minWidth: 0 }}>{a.name}</span>
            {a.status === 'running' ? <span className="px-tag px-tag-live">In progress</span> : <strong>{a.score}/{a.max}</strong>}
          </Link>
        </li>
      ))}
    </ul>
  );
}

function Rules({ test, onStart, onCancel, busy }) {
  return (
    <div className="pp-confirm mk-rules" role="dialog" aria-label={`Start ${test.name}?`} data-testid="mk-rules">
      <strong>Before you start</strong>
      <ul className="small mk-rule-list">
        <li>The sections come in this order, each with its own timer: {test.sections.map((s) => `${s.name} (${minutes(s.seconds)})`).join(', ')}.</li>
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
    <div className="stack g16">
      <Link className="px-back" to="/me/practice"><IcArrowLeft size={16} />Practice</Link>
      <MeHead title="Mock company tests" sub="Full timed tests in the pattern companies use for campus hiring, with a report after. Free." />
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
                    {t.line && <span className="small muted">{t.line}</span>}
                    <span className="row g8 small"><IcClock size={16} />{t.questions} questions · {minutes(t.seconds)}</span>
                    <div className="ap-table-wrap">
                      <table className="ap-table mk-table">
                        <caption className="sr-only">Sections of {t.name}</caption>
                        <thead><tr><th scope="col">Section</th><th scope="col">Questions</th><th scope="col">Time</th></tr></thead>
                        <tbody>
                          {t.sections.map((s) => (
                            <tr key={s.id}><th scope="row">{s.name}</th><td>{s.kind === 'coding' ? `${s.count} problems` : s.count}</td><td>{minutes(s.seconds)}</td></tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                    <span className="xs muted">{[...new Set(t.sections.map((s) => KIND_NAME[s.kind]))].join(', ')}</span>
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
